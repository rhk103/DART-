# 🖥️ D-03 P2-R1-D — F1 기동·동시성·롤백 실검증 · FIND-07 A안 격리 통합·로컬 브라우저 종단검증 · 텔레그램 B안 시안 · F2~F8 영향도 분류 보고서

- 작성: 2026-12-28 (Asia/Seoul)
- 승인 근거: 사용자 승인 `#175469` · 외부 독립 기술감사 `v8.31` (`R1-D`)
- 기준선: 제품 저장소 `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` — **영구 읽기 전용, 무변경**(작업 전후 HEAD·status 동일)
- 격리 작업 사본(검증 후 삭제): `/workspace/.tmp/d03_r1d/dart` = 제품 HEAD + `cumulative-from-product-head.patch`(66파일) → 로컬 커밋 `77f803c` → `r1a-from-p2g.patch`(3파일) → `b705f4d` → `p2c-policy-find07-admin-isolated.patch`(3파일) → `4526c61`
- 산출물: `/workspace/downloads/d03-p2r1-d-e2e-browser-20261228/` (자기 제외 비순환 `SHA256SUMS.txt`)
- 샌드박스: 실 PostgreSQL **18.7** (`Debian 18.7-1.pgdg13+5`, PGDG·Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개, `127.0.0.1:55438`), 로컬 HTTP(실 `dist/app.mjs`/`dist/index.mjs`), 로컬 Chromium(Playwright 1.49.1 `chromium_headless_shell-1148`), 비루프백 egress 차단.

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| **F1 — 6개 시나리오** | **전부 PASS** — S1 `9/9` · S2 `11/11` · S3 `14/14` · S4 `15/15` · S5 `9/9` + S5b `6/6` · S6 `12/12` (**단언 76/76 PASS**). `statement_timeout` 증가 0(15초 유지 실증) · DDL 예외 무시 0 · PG 57014/교착 0(의도한 timeout probe 1건만 예외로 표시) |
| **FIND-07 A안 격리 통합 + 실제 로컬 브라우저 종단** | **24/24 PASS** — 정상 정정 200 · 잘못된 정정 400(필드별 오류 3건 편집기 표시) · 재조회 일치 · 정상 금액 / 실제 `0원 (명시)` / `미기재` / `금액 보류(HELD)` / `금액 충돌(CONFLICT)` 5상태 표시·색조 구분 확인. 스크린샷 7장 |
| **텔레그램 B안 시안 (기존 골든 무수정)** | 격리 트리(`dart-b`, `7a9530c`)에서 현행 vs 제안 캡처·차이 문서·비교 PNG 제출. **기존 골든 14/14 diff 0**(R1D·B안 트리 모두), 정상만 대조군 S6 `renderDisclosure` **바이트 동일** |
| **F2~F5·F7~F8 읽기 전용 영향도 분류** | `02-f2-f8-impact-triage.md` — 코드 수정 0. 직접 금융정보 지속성 영향 0(단 F4 파서 경로는 조건부 잠재), 신원 영향 F3·F7, 업무 의미 F2·F3·F4·F7·F8 |
| **분리 패치** | `r1d-from-p2g.patch`(6파일, 31,257 B, sha256 `f1414aab…`) · `r1d-find07-from-r1a.patch`(3파일, 14,491 B, sha256 `3c28e8cd…`) — 깨끗한 P2G/R1A worktree `git apply --check` **OK**, 적용 후 파일 해시 **6/6·3/3 일치** |
| **정적·빌드·회귀** | api `tsc --noEmit` exit 0(0B) · admin `tsc --noEmit` exit 0(0B) · `node build.mjs` exit 0(dist 184파일) · admin vite build exit 0(104파일) · DB 비의존 단위 **68/68 PASS** · 렌더 골든 **14/14 diff 0** · admin 단위 **347/348**(기존 `DATABASE_URL` 미설정 1건, 기준선 동일) · **F6 회귀 51/51 PASS** |
| **경계·정리** | `/workspace/dart` HEAD·status 무변경 · 동결 증거 8폴더 `sha256sum -c` **368/368 OK** · PG 종료 rc 0·`postmaster.pid` 없음·포트 **55438 FREE** · `/workspace/.tmp/d03_r1d` 삭제 확인 · 비루프백 egress 성공 0 |

---

## 1. 격리 트리·패치 계보·빌드 지문

### 1.1 패치 계보 (`/workspace/.tmp/d03_r1d/dart`, 로컬 커밋)

| 순서 | 커밋 | 내용 | 파일 |
|---:|---|---|---:|
| 0 | `b4e96ab` | 제품 HEAD `2d06f523` `git archive` | 1,440 |
| 1 | `77f803c` | P2G `cumulative-from-product-head.patch` (sha256 `517f3972…`) | 66 |
| 2 | `b705f4d` | R1A `r1a-from-p2g.patch` (sha256 `645b34b9…`) — F6 `prepareCorrection` 공통 경계 | 3 |
| 3 | `4526c61` | FIND-07 A안 `p2c-policy-find07-admin-isolated.patch` (sha256 `8c82ec1b…`) | 3 |

- 적용: 전 단계 `git apply --check` OK(경고 1건: P2G 패치 EOF 공백 줄, 내용 무관). 텍스트 충돌 0·수동 병합 0.
- FIND-07 패치는 P2G가 이미 만진 `inspector-model.ts`에도 무충돌 적용됨(컨텍스트 일치).

### 1.2 산출 패치

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | `git apply --check` | 적용 후 해시 |
|---|---|---|---:|---:|---|---|
| `r1d-from-p2g.patch` | `77f803c` → `4526c61` (R1A+FIND-07) | 6 | 31,257 | `f1414aab1aa24671eec8f83e945a56d57913997e8e04cf9f430c1d3ac1abd003` | OK (clean P2G worktree) | **6/6 일치** |
| `r1d-find07-from-r1a.patch` | `b705f4d` → `4526c61` (FIND-07만) | 3 | 14,491 | `3c28e8cdaca5879698436e8565b3e798161a5674e04e5b8b35256975a7b64533` | OK (clean R1A worktree) | **3/3 일치** |

- 변경 파일: `routes/admin/shared.ts`, `routes/admin/reports.ts`, `routes/admin/power-map.ts`(R1A), `dart-admin/src/lib/inspector-model.ts`, `dart-admin/src/components/disclosure-inspector.tsx`, `dart-admin/src/pages/reports/detail.tsx`(FIND-07).

### 1.3 정적·빌드 지문 (트리 `4526c61`)

| 대상 | 결과 |
|---|---|
| `tsc -p tsconfig.json --noEmit` (api-server) | **exit 0, 0B** (`logs/tsc-api.log`) |
| `tsc -p tsconfig.json --noEmit` (dart-admin, FIND-07 포함) | **exit 0, 0B** (`logs/tsc-admin.log`) |
| `node ./build.mjs` (api-server) | **exit 0**, 스탬프 `version=20261228-1901 commit=4526c61 buildTime=2026-12-28T19:01:12+09:00`, dist **184파일** (`logs/dist-files-api.sha256`, sha256 `eab4263a…`) |
| `vite build` (dart-admin) | **exit 0**, `dist/public` **104파일** (`logs/dist-files-admin.sha256`, sha256 `c960111c…`) |
| `dist/app.mjs` / `dist/index.mjs` | `3ff4225a…` / `4a249a7f…` |
| `dist/dart-bot/disclosure-dispatch.mjs` | `0afb3d92…` (F1 대상 모듈) |

### 1.4 PG18.7 샌드박스 무결성

- 6개 `.deb`(`postgresql-18_18.7-1.pgdg13+5`, `libicu76_76.1-4`, `libnss-wrapper_1.1.16-1`, `libnuma1_2.0.19-1`, `liburing2_2.9-1`, `libxslt1.1_1.1.35-1.2+deb13u3`) SHA256 **6/6 공식 인덱스 일치**(`apt.postgresql.org trixie-pgdg Packages.gz` · `deb.debian.org trixie Packages.xz`).
- 서버: `PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5) on x86_64-pc-linux-gnu`; `127.0.0.1:55438`; role/db `r1d_test`; 45테이블 픽스처(`tests/fixtures/local-db-schema.sql`) 리셋; `log_statement='ddl'`, `log_lock_waits=on`, `deadlock_timeout=1s`.
- 앱 풀은 `lib/db` 설정대로 `-c statement_timeout=15000`(DART_TEST_PGLITE 미설정) — **F1 타임아웃 증가 0**.

---

## 2. F1 — 기동·동시성·롤백 실검증 (실 PG18.7 + 실 HTTP)

실행: `scripts/r1d_pg.py run --tag <tag> --script …` (한 실행 = PG 기동→45테이블 리셋→컨트롤러→PG 정지). 결과 JSON은 `results/<tag>/f1-*.json`, HTTP 원문 `http.jsonl`, PG 로그 `postgres-server.log`, 요약 `summary.json`.

### 2.1 6개 시나리오 결과 요약

| # | 시나리오 | 실행 태그 | 판정 | 핵심 관측 |
|---:|---|---|---|---|
| 1 | **최초 기동 후 첫 관리자 정정** | `f1-s1-startup-first` | **9/9 PASS** | 실 `dist/index.mjs` 첫 기동(dispatch 열·인덱스 사전 삭제 → 기동 prewarm이 생성: 열 6·인덱스 1·`message_type` 1). prewarm 완료 로그 직후 첫 POST → **200 / 72ms**. 정본·사본 2B·`siblingOnlyField` 보존·이력 1. PG 로그: ensure DDL 배치 **1회**, 57014 **0**, deadlock **0**, ERROR **0**, lock wait **0** |
| 2 | **사전 초기화 완료 후 정정** | `f1-s2-preinit` | **11/11 PASS** | 새 프로세스 첫 정정(ensure DDL 1배치 실행 후 tx) **200 / 72ms** → 초기화 완료 뒤 두 번째 정정 **200 / 24ms**, **신규 DDL 0**·이력 2. `statement_timeout` 실증 probe: 별도 superuser tx가 `LOCK TABLE dart_disclosures IN ACCESS EXCLUSIVE MODE` 유지 → 앱 GET이 **15,009ms**에 57014로 취소(HTTP 500, PG에 `canceling statement due to statement timeout` 1건) → **15초 타임아웃 스탠스 유지 확인**(증가·비활성 아님) |
| 3 | **동일 스키마 초기화 함수 중복 호출(멱등성)** | `f1-s3-idempotency` | **14/14 PASS** | 실 `dist/dart-bot/disclosure-dispatch.mjs`의 `ensureDisclosureDispatchSchema` 대상. DDL 9문 전부 `IF NOT EXISTS`. 열 6·인덱스 제거 후 순차 3회: 1회 12ms(DDL 1건) → 2·3회 **0ms·신규 DDL 0**. DDL 텍스트 직접 2회 적용 무오류. **새 모듈 인스턴스에서 동시 4회 호출** → 전부 fulfilled(14ms)·열 6·인덱스 1 완성. 업무 행 스냅샷(정본/사본) 전후 동일, PG ERROR 0 |
| 4 | **두 관리자 정정 동시 실행** | `f1-s4-concurrency` | **15/15 PASS** | 새 프로세스(schemaReady=false)에서: **S4a** 콜드 스타트 동시 정정 2건(서로 다른 보고서) → **[200, 200]** (73/85ms), 양쪽 정본·사본 반영·DDL 동시 실행 무오류. **S4b** 같은 보고서·같은 `previousExtracted`·다른 값 동시 → **[200, 409]** (26/20ms), 이력 1, 승자 값 저장. **S4c** 서로 다른 보고서 · reports+power-map(disclosure) 동시 → **[200, 200]** (26/24ms). **S4d** 같은 접수번호 · reports+power-map 동시 → **[200, 409]** (16/13ms), 이력 1. PG 로그 ERROR **0**·57014 **0**·lock wait **0** |
| 5 | **초기화 실패 시 업무 데이터 미변경** | `f1-s5-initfail` + `f1-s5b-startup-initfail` | **9/9 + 6/6 PASS** | PG event trigger가 앱 역할의 `ALTER TABLE … dart_disclosures`에 42501 예외 → ① app.mjs 경로: 정정 POST **500**(17ms, body `{"error":"서버에서 요청을 처리하지 못했습니다."}`), 정본·사본 전체 행 해시·이력·edges·events·ledger **전부 동일**, 차단 중 재시도도 500·무변경, 차단 해제 후 **같은 프로세스** 재시도 **200**·저장 성공. ② 실 `dist/index.mjs` 기동 경로: 기동 prewarm이 경고 로그 후 서버 유지(`/api/healthz` 200), 첫 정정 **500**(23ms)·업무 데이터 무변경, PG 로그에 시뮬레이션 예외 2회(기동+요청)·57014 0, 차단 해제 후 재시도 **200 / 62ms**·이력 1 |
| 6 | **정정 트랜잭션 실패 시 공시·backfill·이력 원복** | `f1-s6-rollback` | **12/12 PASS** | 테스트 전용 BEFORE UPDATE 트리거가 backfill UPDATE에서 예외(트랜잭션 내 이력 insert·정본 UPDATE 이후 지점). **S6a reports 경로**(51ms)·**S6b power-map(disclosure) 경로**(14ms) 모두 **500**, 정본 전체 행 JSONB 해시·사본 행 해시·이력 0·edges/events/ledger **전부 원복 일치**. 트리거 제거 후 같은 정정 **200 / 32ms**·이력 1·정본·사본 반영 |

> 모든 단언 76개(`9+11+14+15+9+6+12`) PASS. 각 시나리오 종료 후 `pg_ctl -m fast stop` rc 0, `postmaster.pid` 없음, 포트 55438 FREE.

### 2.2 F1 세부 증거

- **S1** — `results/f1-s1-startup-first/f1-s1.json`: `boot.prewarmSuccessLineSeen="원문 보관 표·발송 상태 열 확인"`, `columnsAfterBoot=6`, `indexAfterBoot=1`, `firstCorrection={status:200,durationMs:72}`, `pgLogSegment={ensureDdlBatchCount:1,timeout57014Count:0,deadlockCount:0,errorCount:0,lockWaitCount:0}`, `db={normalFunding:2000000000,backfillFunding:2000000000,siblingOnlyField:"keep-sibling",history:1}`. 기동 로그 `results/f1-s1-startup-first/index-server-34100.log`.
- **S2** — `results/f1-s2-preinit/f1-s2.json`: `timeoutProbe={status:500,durationMs:15009,timeout57014Lines:1,durationInRange:true}`. PG 로그에서 `process … still waiting for AccessShareLock … after 1000.079 ms / 9969.551 ms` 후 `ERROR: 57014: canceling statement due to statement timeout`(의도한 probe).
- **S3** — `results/f1-s3-idempotency/f1-s3.json`: `sequential={firstMs:12,secondMs:0,thirdMs:0,ddl0:187,ddl1:188,ddl3:188}`, `concurrent={preconditionMissing:6,fulfilled:4,rejected:[],concMs:14,missingAfter:[],idxAfter:true}`.
- **S4** — `results/f1-s4-concurrency/f1-s4.json`: S4a `[200,200] [73,85]ms`, S4b `[200,409] [26,20]ms`, S4c `[200,200] [26,24]ms`, S4d `[200,409] [16,13]ms`; `pgLog.newErrorLines=[]`.
- **S5/S5b** — `results/f1-s5-initfail/f1-s5.json`(9/9), `results/f1-s5b-startup-initfail/f1-s5b.json`(6/6).
- **S6** — `results/f1-s6-rollback/f1-s6.json`: S6a/S6b `before==after` 해시·ledger 전부 동일, `recovery={status:200,durationMs:32,history:1}`.

### 2.3 F1 범위에서 발견한 기존 관찰(수정·판정 범위 밖, 투명 기록)

1. **S4 첫 실행에서 `dart_disclosure_issues` 동시 `CREATE TABLE IF NOT EXISTS` 레이스(23505) 관측** — 거래 완료 후 비동기 `projectStoredDisclosureIssues`가 프로세스 첫 호출 시 표를 만드는데, 45테이블 픽스처에는 이 런타임 보장 표가 없어 두 동시 정정의 프로젝션이 같은 catalog race를 일으켰다. 운영은 이미 표가 있으므로 재현되지 않는 픽스처 격차다. 조치: S4 픽스처에 운영과 같은 표를 앱 역할 소유로 선행 생성 후 재실행 → **15/15·PG ERROR 0**. 첫 실행 원문은 `results/f1-s4-concurrency-obs-projection-race/`에 보존. (`disclosure-issues.ts`의 `ensureDisclosureIssuesSchema`도 같은 `schemaReady` 캐시 패턴 — 별도 검토 후보.)
2. **첫 기동 히스토리 동기화의 NOT NULL 쿼크** — `index.mjs` 기동의 `ensureDatabaseSchema`는 `dart_disclosures` 행 수 < 1000일 때 `dart_power_map_disclosures`를 `dart_disclosures`로 복사하며 `summary=NULL`을 넣어 `summary NOT NULL`에 걸린다(예외는 내부 catch로 경고). S1/S5b 픽스처는 backfill 행을 기동 후 삽입해 F1 로그를 깨끗하게 유지했다. 운영 DB는 행 수가 많아 이 분기를 타지 않는다.
3. **관리자 정정 UI의 `lowestAdjustmentPrice` 409 관찰** — `GET /admin/reports/:id`는 `normalizeExtractedTerms`로 `lowestAdjustmentPrice`를 항상 채워 응답한다. 저장본에 그 키가 없는 레거시 형태를 시드했을 때 UI의 `previousExtracted`(정규화본)와 저장본이 달라 첫 POST가 **409**를 반환했다. 파서 산출 형태(`lowestAdjustmentPrice: null` 포함)로 시드하면 정상(200)이다. FIND-07 A안·R1D 패치와 무관한 기존 동작이나 레거시 행에서 잠재 이슈 — 기록만 한다.

---

## 3. FIND-07 A안 격리 통합 + 실제 로컬 브라우저 종단검증

- 환경: `dist/app.mjs` + `DART_ADMIN_DIST_DIR=…/artifacts/dart-admin/dist/public`(실 admin 빌드), 실 PG18.7, 로컬 Chromium(headless shell 1148, viewport 1440×1000), 세션 쿠키 `dart_admin_session`(실 `dart_admin_sessions` 행) 주입, `context.route`로 **비루프백 전부 차단**(외부 폰트 CDN 등 16건 abort 기록, Chromium은 죽은 프록시 `127.0.0.1:1`), DART 원문 ZIP은 로컬 `document.xml` 목(mock)으로만 응답(Node egress guard로 외부 시도 0, `api.stock.naver.com` 2건 차단 기록).
- 스크립트: `scripts/admin_e2e.mjs` · 결과 원문: `results/admin-browser/admin-browser.json` · 네트워크 `http.jsonl`/`admin-browser.json:network` · 스크린샷(산출물 폴더 `results/admin-browser/` 및 `/workspace/downloads/` 양쪽):
  1. `d03-p2r1-d-admin-e2e-01-reports-five-states.png` (+ `01b-inspector-five-states.png` 패널 크롭)
  2. `d03-p2r1-d-admin-e2e-02-normal-correction-200.png`
  3. `d03-p2r1-d-admin-e2e-03-invalid-400-field-errors.png`
  4. `d03-p2r1-d-admin-e2e-04-detail-reload-history.png`
  5. `d03-p2r1-d-admin-e2e-05-reports-after-reload.png` (+ `05b-inspector-after-reload.png`)

### 3.1 결과 — **24/24 PASS**

| 단계 | 단언 | 실제 화면·응답 |
|---|---|---|
| **A. `/reports` 5상태 인스펙터** (FIND-07 A1~A8) | 정상 100억 / `0원 (명시)` / `미기재` / `금액 보류` / `금액 충돌` 각각 표시, 합계 줄 `확인된 금액 100억 (금액 보류 1건·금액 충돌 1건 제외), 1곳 미기재`, 색조 클래스 HELD amber·CONFLICT red·미기재 muted | 패널 텍스트 실측: `정상투자조합A 100억`, `명시영투자조합 0원 (명시)`, `미기재투자조합 미기재`, `보류투자조합 금액 보류`, `충돌투자조합 금액 충돌`; HELD·CONFLICT 행에는 금액 숫자 없음 |
| **B. 정상 정정(200)** (B1~B4) | DART 원문 불러오기(접수번호 표시) → JSON `fundingAmount 12.5B·정상투자자 10.5B` 저장 → **HTTP 200**, 성공 토스트·편집기 닫힘, 새 DB 연결 재조회: 정본·사본 12.5B/10.5B, 0원 그대로 `0`, HELD `null` 유지, 사본 `siblingOnlyField` 보존, 이력 1 | 응답 `extracted.fundingAmount=12500000000`; 화면 이력 카드 `R1-D 관리자 화면 종단검증 정상 정정 — 원문 대조(발행예정금액 12,500,000,000)` · Telegram 미리보기 `조달 규모: 125.0억 원`, `정상투자조합A … 투자 105.0억 원` |
| **C. 잘못된 정정(400 필드별 오류)** (C1~C7) | HELD 행 `investmentAmount:100` + `amountCandidates` 제거 → **HTTP 400** + `amountStatusIssues` 3건(입력 단계 `금액 상태 일관성 오류: …`), 편집기 `role=alert` `저장하지 않았습니다 — 금액 상태 일관성 오류 3건` + 항목 3개 + 안내 문구 표시, DB 무변경(이력 1 유지) | ① `recipientDetails[3](보류투자조합): amountStatus=HELD 행의 investmentAmount는 null이어야 합니다(현재 100)` ② `recipientDetails[3]: amountStatus가 있으나 대응하는 amountCandidates 근거가 없습니다` ③ `recipientDetails[4]: … amountCandidates 근거가 없습니다` — 화면 목록에 3건 모두 노출 |
| **D. 재조회 일치** (D1~D4) | 새로고침 후 상세 이력 카드 1건·사유 표시, `GET /admin/reports/:id.extracted` == 새 DB 연결 저장본(깊은 일치), 이력 API 200·1건·`reason`·`correctedExtracted` 일치, `/reports` 인스펙터 5상태 유지(정상 105억·`확인된 금액 105억 (금액 보류 1건·금액 충돌 1건 제외), 1곳 미기재`) | `historyCards` 1건, `reportsAsideTextAfter`에 `정상투자조합A 105억`, `명시영투자조합 0원 (명시)`, `미기재투자조합 미기재`, `금액 보류`, `금액 충돌` |
| **E. 외부 차단** (E1) | Chromium 비루프백 요청 전부 `context.route` abort(16건 모두 비-127.0.0.1), Node fetch 외부 시도 2건 egress guard 차단, console error 0(차단 리소스 제외) | `blockedExternalRequests`: fonts.googleapis.com·cdn.jsdelivr.net 등 16건 |

### 3.2 FIND-07 A안 잔여 관찰(패치 범위 밖 — 채택 전 처리 권고)

- **하단 보조 캡션 불일치**: 같은 인스펙터 패널 아래 `확인 합계 100억 / 총 120억, 3곳 금액 미기재` 문구(`inspector-model.ts:2210`)는 A안 패치에 포함되지 않아 HELD·CONFLICT 행을 여전히 "3곳 미기재"로 센다(정정 후 `확인 합계 105억 / 총 125억, 3곳 금액 미기재`). A안의 `확인된 금액 … (금액 보류 1건·금액 충돌 1건 제외), 1곳 미기재`와 같은 화면에서 서로 다른 미기재 수를 말한다. **FIND-07 A안을 제품에 채택할 때 이 캡션도 같은 규칙으로 정리해야 한다.**
- 레거시 행 `lowestAdjustmentPrice` 누락 시 409(§2.3-3) — FIND-07 패치와 무관하나 같은 편집기 경로의 잠재 이슈.

---

## 4. 회귀 검증 (최종 통합 트리 `4526c61`)

| 시험 | 결과 | 비고 |
|---|---:|---|
| api-server `tsc --noEmit` / `build.mjs` | exit 0 / exit 0 | dist 184파일 |
| dart-admin `tsc --noEmit` / `vite build` | exit 0 / exit 0 | FIND-07 패치 포함, dist 104파일 |
| `test/d03-p1d-structural-fixes.test.mjs` | **14/14 PASS** | `logs/unit-d03-p1d-structural-fixes.log` |
| `test/d03-p2c-identity-evidence.test.mjs` | **36/36 PASS** | `logs/unit-d03-p2c-identity-evidence.log` |
| `test/d03-p2a-price-regression.test.mjs` | **18/18 PASS** | `logs/unit-d03-p2a-price-regression.log` |
| `test/dart-golden.test.mjs` (12대 공시 유형 렌더 골든) | **14/14 · diff 0** | 골든 무수정 |
| dart-admin 단위 시험 `tsx --test test/*.test.ts` | **347/348** | 실패 1건 `test/power-map-person-context-key.test.ts` = `DATABASE_URL must be set`(DB 접속 없는 import 시점 예외, 기준선과 동일한 기존 실패 · FIND-07 3파일과 무관) (`logs/unit-admin.log`) |
| `f6_regression.mjs` (R1A F6-01~16 + F6-X × 3경로, 실 PG18.7·실 HTTP) | **51/51 PASS** (reports 17/17 · pm-disclosure 17/17 · pm-backfill 17/17) | `results/f6-regression/f6.json` · 61 HTTP 콜 · egress 0 |

---

## 5. 텔레그램 B안 시안 (기존 골든 무수정)

- 문서: **`03-telegram-b-proposal.md`** (전후 차이 전문) · diff: `results/telegram-b/telegram-b-before-after.diff` · 캡처 JSON: `results/telegram-b/current.json` · `proposed.json` · 비교 이미지: `d03-p2r1-d-telegram-b-before-after.png` (산출물 폴더 `results/telegram-b/` 및 `/workspace/downloads/`) · HTML `results/telegram-b/before-after.html`.
- 격리 트리: `/workspace/.tmp/d03_r1d/dart-b` = R1D `4526c61` + `p2c-policy-telegram-b-isolated.patch` 1회(`7a9530c`, `renderers/index.ts`·`shared.ts` 2파일만) → `tsc`(admin) exit 0, `build.mjs` exit 0. **제품/R1D 패치에는 미포함.**
- 상태 라벨 중심 표현 + 조건부 부분합(개별 소유권 `INDIVIDUAL`·동일 사건 `:CURRENT:`·중복 없음 모두 입증 시에만 숫자):

| 시나리오 | 현행 | B안 제안 |
|---|---|---|
| S1 정상 A·C + HELD B(조건 충족) | `• 보류투자조합 (회사와의 관계: 계열회사)` | `• 보류투자조합 (금액 보류 · 회사와의 관계: 계열회사)` + `확인된 금액 120.0억 원 (보류 1건 제외)`; 요약 `…, 보류투자조합 · 금액 보류` |
| S2 정상 A + CONFLICT B | `• 충돌투자조합 (…)` | `(금액 충돌 · …)` + `확인된 금액 100.0억 원 (보류 1건(금액 충돌 1건 포함) 제외)` |
| S3 GROUP_TOTAL 소유권 | 상태 라벨 없음 | `(금액 보류 · …)` + `※ 보류 1건 제외 — 부분합 산출 조건(개별 소유권·동일 사건·중복 없음)이 입증되지 않아 확인된 금액 합계를 표시하지 않습니다.` |
| S4 원천 이름 중복 | 〃 | `(금액 보류 · …)` + 같은 미충족 사유 문구(금액 미표시) |
| S5 HELD 단독 | 〃 | `(금액 보류 · …)` + `※ 보류 1건 제외 — 금액이 확정된 대상자가 없어 합계를 표시하지 않습니다.` |
| S6 정상만(대조군) | 변화 없음 | **`renderDisclosure` 전체 문자열 바이트 동일** |

- **골든 무수정**: R1D 트리 `# 골든 14/14 · diff 0` · B안 트리 `# 골든 14/14 · diff 0` · B안 패치 diff 파일 목록에 골든 파일 0. B안 채택 시 S1~S5 표본 골든 갱신은 **별도 승인 사항**으로 남긴다.
- 캡처는 P2-C 기존 정책 캡처(`telegram-summary-b-current/proposed.json`)와 시나리오 출력 **완전 일치**(`cur==oldcur True`, `prop==oldprop True`)를 재확인했다.

---

## 6. `F2~F5 · F7~F8` 읽기 전용 영향도 분류 요약

전문: **`02-f2-f8-impact-triage.md`** (코드 수정 0, `r1d-from-p2g.patch` hunk 범위 밖임을 diff로 확인).

| ID | 금융정보 지속성 | 신원 | 업무 의미 | 판정 한 줄 |
|---|---|---|---|---|
| F2 후보 스냅샷 캐시 미저장 | 없음 | 없음 | **중간**(성능·OOM 위험, 캐시 헤더 항상 MISS) | `async` 래핑으로 `inFlight.promise === calculation` 불일치 → 캐시 영구 미저장 |
| F3 `subject-search` 과거 사명 누락 | 없음 | **중간**(개명 기업 검색 완전성) | **중간** | `:3060` 카드 루프에 `oldHistoryRows` 누락 |
| F4 `ACODE` 정규식 닫는 따옴표 | **중간(잠재)** — 코드 표가 위치 fallback으로 파싱, 헤더 없는 코드 표는 누락 가능 | 없음 | **중간** | `:589` `ACODE="CB_"`만 매칭(실제 `CB_KND`) |
| F5 `memoizeGet` 커스텀 헤더 소실 | 없음 | 없음 | **낮음**(계측) | 캐시 히트가 상태·본문만 반환 |
| F7 개요에 수동관계 미노출 | 없음 | **중간(표시)** | **중간** | company 시드+상위 4 이웃+지배체인만 가시 → entity↔entity 수동관계 안 보임(`relationTypeCounts`엔 집계) |
| F8 `만기전사채취득` 라벨 특례 소실 | 없음 | 없음 | **낮음**(표시) | `labelCompanyProfileReports`가 `최초`/`원공시 N`만 반환 |

권고: F2·F4·F3를 우선순위로 별도 작업번호에서 최소 수정 + 회귀(F4 파싱 골든 63건, F2 캐시 헤더 probe, F3 company-name-history-display, F7 admin-power-map-api:334, F8 admin-company-profile-api:529).

---

## 7. 경계·자원·정리 확인

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f5234018261301610ca72474a69fda299223`, `git status --porcelain` = `?? BLOCKED.md` · `?? reports/` (작업 전후 동일, 쓰기·커밋·푸시·PR 0).
- **기존 동결 증거 무변경**: `sha256sum -c` — `d03-p0a` 6/6 · `d03-p1d` 16/16 · `d03-p2a` 41/41 · `d03-p2b` 30/30 · `d03-p2c` 26/26 · `d03-p2d` 139/139 · `d03-p2g` 44/44 · `d03-p2r1-a` 66/66 = **368/368 OK**.
- **PG18.7 종료·정리**: 9개 최종 실행 모두 종료 후 `pg_ctl -m fast stop` rc 0·`postmaster.pid` 없음·`portFree: true`; 최종 확인 `127.0.0.1:55438 FREE`. `/workspace/.tmp/d03_r1d`(737M, 트리 2개·pgsetup·pgdata 포함) **삭제 확인**.
- **자원(샘플 35)**: PGDATA 최대 79.3MB(0.074GiB) + sysroot 75.7MB(0.071GiB) + 빌드 트리 279.6MB(0.260GiB) = **434.7MB(0.405GiB)**; 임시 디렉터리 피크 `du` **737M**(두 트리 `dart`+`dart-b` 포함, 1.0GiB 이내) · MemAvailable 최저 **2.759GiB** · 디스크 여유 최저 **224.56GiB**.
- **외부 통신**: Node egress guard 차단 2건(`api.stock.naver.com:443`, admin-browser의 시세 호출) · Chromium 비루프백 16건 `context.route` abort(폰트 CDN) · 성공한 외부 요청 **0** · 운영 DB 접속 0 · 실 텔레그램 발송 0.
- `results/resource-and-cleanup.json` · `results/fingerprints.json` 참조.

---

## 8. 한계·남은 결정

1. **내장 앱 브라우저(원격 Windows Chrome)는 샌드박스 127.0.0.1에 접근할 수 없어**, 이번 "실제 로컬 브라우저 종단검증"은 샌드박스 내 **Playwright Chromium headless shell(1148)** 으로 수행했다(실 admin 빌드·실 HTTP·실 PG18.7·실 Chromium 렌더·실 스크린샷). DOM·네트워크·PG를 모두 실제로 거쳤다.
2. 실 운영 DB·실 DART 수집·실 텔레그램 발송은 수행하지 않았다. DART 원문(원문 불러오기)은 로컬 `document.xml` ZIP 목으로만 응답했다.
3. S2의 timeout probe(15,009ms·57014 1건)는 **의도한 증거**이며 F1 결함이 아니다. F1 시나리오·동시성 실행의 PG 로그에는 57014/교착/ERROR 0건이다(관찰 §2.3-1 첫 실행 23505는 픽스처 격차로 분리 보존).
4. FIND-07 A안 잔여 캡션 불일치(`3곳 금액 미기재`)와 레거시 `lowestAdjustmentPrice` 409 관찰은 패치밖 사항으로, 채택 여부·후속 수정은 사용자/메인 결정 사항이다.
5. F2~F8은 판정만 했고 수정·테스트 갱신은 하지 않았다. RC2 스펙 C01·C02 등 이전 라운드 승인 대기 항목은 이번 범위 밖 그대로다.
6. `r1d-from-p2g.patch`는 P2G 통합 트리 기준이다(제품 HEAD 직접 적용은 P2G `cumulative` + 본 패치 순서). 운영 반영·PR·커밋·배포는 별도 승인 사항이다.

---

## 9. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```
downloads/d03-p2r1-d-e2e-browser-20261228/
  00-P2R1D-REPORT.md                     (본 보고서)
  02-f2-f8-impact-triage.md              (F2~F5·F7~F8 읽기 전용 영향도 분류)
  03-telegram-b-proposal.md              (텔레그램 B안 전후 차이 문서)
  r1d-from-p2g.patch                     (6파일, 31,257 B)
  r1d-find07-from-r1a.patch              (3파일, 14,491 B)
  scripts/
    r1d_pg.py                            (PG18.7 격리 러너, 55438)
    f1_common.mjs · f1_egress_guard.mjs · f1_http_probe.mjs
    f1_s2_preinit.mjs · f1_s3_idempotency.mjs · f1_s4_concurrency.mjs
    f1_s5_initfail.mjs · f1_s6_rollback.mjs
    f1_py_common.py · f1_s1_startup_first.py · f1_s5b_startup_initfail.py
    admin_e2e.mjs                        (로컬 Chromium 브라우저 종단 24단언)
    f6_regression.mjs                    (R1A F6 51케이스 회귀)
    b_policy_capture.mjs · b_make_doc.py · b_render.mjs
  results/
    f1-s1-startup-first/ · f1-s2-preinit/ · f1-s3-idempotency/ · f1-s4-concurrency/
    f1-s4-concurrency-obs-projection-race/ (첫 실행 관찰 원문)
    f1-s5-initfail/ · f1-s5b-startup-initfail/ · f1-s6-rollback/ · f6-regression/
    admin-browser/                       (admin-browser.json, http.jsonl, egress.jsonl, 스크린샷 7장, 로그)
    telegram-b/                          (current.json, proposed.json, diff, html, 비교 PNG)
    fingerprints.json · resource-and-cleanup.json · resource-samples.jsonl
  logs/                                  (tsc·build·단위시험·골든·B 빌드, dist 파일 목록 sha256 2종, initdb.log)
  SHA256SUMS.txt                         (자기 제외)
downloads/d03-p2r1-d-admin-e2e-*.png     (스크린샷 7장 복사본 — 루트 요청 경로)
downloads/d03-p2r1-d-telegram-b-before-after.png (B안 비교 이미지 복사본)
```
