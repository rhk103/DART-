# D-03 최종 안전 종결·구버전 리허설 — v8.63 후속 검증 보고서

- 작성 기준: 2027-01-01 (KST)
- 선행 감사: `v8.63-FINAL-COMBINED-INDEPENDENT-AUDIT` (게시 커밋 `bb17835549d6fc5096d216c4b36efb6c7156bf81`)
- 기준 제품 HEAD: `2d06f5234018261301610ca72474a69fda299223` (`/workspace/dart` **원본 무수정**, tree `95eee996c889d0c798efe51148efaf2d13bf49b8`)
- 선행 결합 후보: commit `d71a30e6e7e05a05c6d43bd59b505bea0c4f2f4e` · tree `8654dcd2ade646de3bda4ac76db704edacbc6213`
  - 격리 사본에서 동일 트리를 **정확히 재현**했다: 기준 base 체크아웃에 R17-G 패치(`sha256 48682700…`) 적용 → tree `d98fa61f…` 일치, Track D DELTA2 패치 3-way 결합 + 수동 충돌 2파일(`routes/admin/reports.ts`·`routes/public.ts`) 복원 → `git write-tree` = `8654dcd2ade646de3bda4ac76db704edacbc6213` 일치.
- **최종 후보**: commit `d31d46f80d2ab035832d70c2e80e3c824916aed3` · **tree `f1c8c5c1596b2bb69f206cdb880cf3e992f2a50a`** · 추적 1,514파일
- base 대비 변경: **142파일 (`A 75 / M 67 / D 0`)**, +42,613 / −1,308 라인 (선행 결합 141파일 + FC-01 신규 회귀시험 1파일)
- 비공개 원본 누적 패치(로컬 전용, 검증 후 삭제): 2,958,152 B · sha256 `ccc586176279d75a15c4c41667131cb9f317d0841ae333efd9bcb87d46c49342`
- 공개 마스킹 패치 `02-CLOSEOUT-PATCH.diff`: 2,958,221 B · sha256 `31e0503145e26f0f4c72fb977260dff93a1f63ade4548ea1d187d6b667b7397a` (실 식별자 마스킹 118/2/94회, 34파일 — `02b-PATCH-REDACTION-NOTE.json`)
- 범위·경계: `d03_only: true`, `iaas_mixed: false`, `approval_issued: false`, `operationalCutoverReady: false`. 운영 반영·배포 0, 텔레그램 실발송 0, 운영 DB 무접촉, `rhk103/dart` 쓰기 0, 실 외부 수집 0.

---

## 1. 한눈에 보는 결과

| 항목 | 결과 | 핵심 수치 | 증거 |
|---|---|---|---|
| **EXT-FC-01** 화면 모순 입력·금액 폴백 방어 | **PASS** | FC-U01~U08(+U01b) **9/9** · 기존 M01/TrackA 포함 UI 단위 **20/20** · 실제 빌드 Chromium 11상태(정상5 + 모순6) × 공개/관리자/패리티 **112/112 체크 PASS**, console error 0 | `03`·`04`·`05` |
| **EXT-FC-02** 경제 신원(8그룹, 기존 제외 930.1억) | **미확정(정직 보고, MAJOR 유지)** | 기존 제외 합 **930.1억 정확 일치** · 양수 동시 소비 합 **1,661.64억** · 그러나 로컬 근거로 독립 채무 확정 **0/8** · 원문 XML 로컬 보존 `none 6 / partial 2` · 메타 평가: 비발행결정 공시 유래 3 / 정정표기 4 / 공시 레코드 부재 1 | `06` |
| **EXT-FC-03** DB 생성·폐기 신원 결속 | **PASS 16/16** | 실행별 전용 폐기 클러스터(동적 자유 포트) + `atomic mkdir`/`O_EXCL` lock, 신원(runId·clusterUuid·PG system identifier·port·pgdata·postmaster pid) seal. 불일치·타 클러스터·stale manifest 폐기 무접촉 거부. 동시 8획득→1승자/7거부, 타 실행·미등록·합성 충돌 DB DROP 거부·데이터 무손실 | `07` |
| **EXT-FC-04** 실제 구버전(`2d06f523`) 호환 롤백 리허설 | **PASS 11/11 (FC-R01~R09)** | 실제 구버전 빌드(dist 164파일, stamp `2d06f52`) 기동·재기동, 신규 마이그레이션 스키마에서 HTTP 조회 4×200·오류 0. 하네스 egress guard가 구버전의 Telegram 발송 시도 **18회** 차단(외부 차단 총 22회, 실발송 0). 기존 전달 증거 지문 불변. 신규 후보 재전환 시 발송 시도 **0** | `08` |
| **EXT-FC-N01** 최종 게시물 익명화 | **PASS_0_HITS** | 최종 게시 파일 집합 기준 식별자 집합 스캔 0 · 전체 PII 패턴 스캔 0 · 자체 생성 3파일 2차 재스캔 0 (상세 §6·`11-ANONYMIZATION-SCAN.json`) | `11` |
| 영향 회귀 | **전건 PASS** | Admin 전체 63파일 **378/378** · API 표적 28파일 **233/233** · R17-G 지정 27파일 **417/417** · golden63 **63/63 문서, changedDocs 0, changedFields 0** | `09`·`10` |
| 빌드 | **rc 0** | API dist 198파일 manifest `b254402a…` · stamp `commit=d31d46f` · Admin dist 104파일 manifest `84ed9627…` · tsc 3종 rc 0 | `09` |

---

## 2. EXT-FC-01 — 화면 모순 입력 / 금액 폴백 안전 경계

### 원인 (감사 §8)
`inspector-model.ts`에서 `ledgerBalanceConfirmed`는 `ledgerBalanceConfirmed !== false`를 봤지만, 실제 과거 `extracted` 폴백 허용 조건은 `ledgerStatus === "complete"`만 봤다. 그래서 `ledgerBalanceStatus="complete"` + `ledgerBalanceConfirmed=false` 같은 모순 입력에서 확정되지 않았다고 판단하면서도 과거 extracted 100억을 현재 잔액처럼 폴백할 수 있었고 안내도 표시되지 않았다.

### 최소 충분 교정 (`artifacts/dart-admin/src/lib/inspector-model.ts`)
- **공통 실질 확정 판정** `ledgerBalanceConfirmed = status==="complete" && confirmed!==false && !unavailable && !held && unknownCount===0 && !unknownStatus`.
- **`ledgerExtractedFallbackAllowed = ledgerBalanceConfirmed && ledgerBonds.length===0`** — 실질 확정이 아니면 extracted 금액 폴백 금지. 원장 회차가 하나라도 있으면(실제 0원·NULL 포함) extracted 로 폴백하지 않는다.
- **모순 입력 강등**: `complete + confirmed=false` → `unconfirmed`, `complete + unavailable=true` → `unavailable` 우선, `complete + held>0` → `held`/`partial`/`unconfirmed`, `complete + 미확정 잔액(NULL)>0` → `partial`/`unconfirmed`. 모순 상태에서는 원장 합산 오버행도 표시하지 않는다(`overhang=null`).
- **알 수 없는 상태 문자열**은 `complete`로 승격하지 않고 `unconfirmed`로 보수 처리(안내 문구 별도).
- **NULL vs 실제 0원 구분**: 서버가 센 미확정 수가 0이어도 `ledgerBonds` 안의 NULL 잔액 행을 미확정으로 합산. 실제 `0`은 0으로 보존하고 extracted 100억으로 바꾸지 않는다.
- **정상 계약 보존**: 정상 `complete + 원장 없음`은 기존 extracted 폴백을 유지(과잉 차단 금지). 정상 공시 정보(조달 금액 등) 삭제 없음.
- 공개(`/portal?d=`)·관리자(`/reports`)는 같은 `buildInspectorModel`·`DisclosureInspector`를 공유하므로 동일 방어 결과를 낸다.

### 표적 시험 (신규 `artifacts/dart-admin/test/d03-fc01-contradictory-fallback-guard.test.ts`)
| ID | 반례 | 기대 | 결과 |
|---|---|---|---|
| FC-U01 | complete + confirmed=false | 과거 extracted 폴백 금지(원장 없음/원장 있음 모두) | PASS |
| FC-U02 | complete + unavailable=true | 조회 불가 우선 | PASS |
| FC-U03 | complete + heldCount>0 | 전체 확정 금지 | PASS |
| FC-U04 | complete + 미확정(NULL) 잔액 | 전체 확정 금지(NULL 행 자체로도 차단) | PASS |
| FC-U05 | 알 수 없는 상태 문자열 | complete 승격 금지 | PASS |
| FC-U06 | 정상 complete + 실제 0원 | 0원 보존(오버행 없음, NULL 아님) | PASS |
| FC-U07 | 정상 complete + 원장 없음 | 기존 extracted 허용 계약 보존 | PASS |
| FC-U08 | 공개·관리자 동일 모순 입력 6벡터 | 동일 방어 결과(모델 JSON 동일) | PASS |

- 단위: `05-FC01-UNIT-TEST-RESULTS.json` — 신규 9 + 기존 M01 8 + Track A 3 = **20/20 PASS**.
- 실제 빌드 Chromium headless 실측: `04-UI-CONTRACT-VERIFY.json`, 요약 `03-FC01-UI-CONTRACT-VERIFY.md` — 정상 5상태 + FC-01 모순 6상태 × (공개 `/portal?d=` · 관리자 `/reports` · 안내문 패리티) **11/11 상태 PASS, 112/112 체크, console error 0**.

---

## 3. EXT-FC-02 — 경제 신원 8그룹 (로컬 근거만, 정직 보고)

- 방법: 로컬 보존 운영 덤프 사본(`dart-prod-readonly-20270101.dump`, sha256 `01268e67…`)을 **임시 폐기 PG 18.7 클러스터에 읽기 전용으로 복원**(schema-only + data-only: `company_bond_tranches` 3,492 · `dart_disclosures` 17,702 · `dart_raw_documents` 1,996 · `company_capital_events` 32,822 · `dart_disclosure_extraction_corrections`) 후, a01 스크립트와 동일한 모집단·그룹 순서로 8개 우선 그룹을 재계산했다. 제품 코드 변경·그룹 번호 하드코딩·외부 수집 **0**.
- 산출물은 전부 지문(fingerprint)만 기록: `06-FC02-ECONOMIC-IDENTITY-PRIORITY8.json`.

### 정량 결과
- **기존 규칙 제외액 합계 = 930.1억원 (`93,010,000,000`)** — 감사 v8.63 수치와 정확히 일치.
- **새 규칙 양수 동시 소비 합계 = 1,661.64억원 (`166,164,000,000`)** — 8그룹 16행 모두 `outstanding_amount > 0`이고 새 규칙에서 두 행이 모두 적격으로 동시 소비된다.
- 8그룹 16행의 지문은 선행 `11-M01-FC04-A01-ECONOMIC-IDENTITY.json`의 지문과 일치.

### 그룹별 내역과 판정 (모두 정직하게 미확정)

| 그룹 | 기존 제외 | 동시 소비 합 | 로컬 메타 판정 | 원문 XML 보존 | 독립 채무 확정 |
|---|---:|---:|---|---|---|
| G05 | 150.1억 | 250.10억 | `AMBIGUOUS_NON_ISSUANCE_DISCLOSURE` | none | **미확정** |
| G06 | 110.0억 | 220.00억 | `AMBIGUOUS_DISCLOSURE_RECORD_MISSING` | none | **미확정** |
| G08 | 100.0억 | 150.01억 | `AMBIGUOUS_CORRECTION_MARKED_TITLE` | none | **미확정** |
| G09 | 100.0억 | 150.01억 | `AMBIGUOUS_CORRECTION_MARKED_TITLE` | none | **미확정** |
| G13 | 90.0억 | 180.00억 | `AMBIGUOUS_CORRECTION_MARKED_TITLE` | none | **미확정** |
| G14 | 110.0억 | 220.00억 | `AMBIGUOUS_CORRECTION_MARKED_TITLE` | none | **미확정** |
| G15 | 90.0억 | 131.52억 | `AMBIGUOUS_NON_ISSUANCE_DISCLOSURE` | partial | **미확정** |
| G21 | 180.0억 | 360.00억 | `AMBIGUOUS_NON_ISSUANCE_DISCLOSURE` | partial | **미확정** |

### 로컬 근거가 말하는 것 (추측 아님, 필드·공시 제목 클래스 근거)
- **양쪽 원문 XML이 모두 로컬 보존된 그룹은 0/8** (none 6, partial 2 → 원문 대조 자체가 불가).
- **G05·G15**: 구성원 한쪽의 `source_receipt_no`가 각각 발행결정 공시가 아니라 **`전환가액의조정` 공시**(G05는 `전환가액의조정 (제4회차)`)에서 유래했다. 별개 채무가 아니라 같은 회차의 가액조정 이벤트로 보이며, 새 규칙의 "독립 의무" 판정 근거(접수번호·발행일 상이)가 성립하지 않을 가능성이 높다.
- **G21**: 한쪽이 **`증권발행결과(자율공시) (제3자배정 유상증자)`**(발행일 NULL)에서 유래 — CB 회차 행이 전환사채 발행결정이 아닌 유상증자 결과 공시와 연결되어 있어 독립 채무 근거로 볼 수 없다.
- **G06**: 구성원 한쪽의 접수번호에 해당하는 **로컬 공시 레코드가 없다**(`dart_disclosures` 0행).
- **G08·G09·G13·G14**: 양쪽 모두 `[기재정정]주요사항보고서(전환사채권발행결정)` — 같은 회차 번호의 정정 표기 공시가 발행일만 다르게 두 건 존재한다. 정정 전·후 관계인지 별개 발행인지는 원문 없이 확정할 수 없다.

### 판정과 남은 결정
- **EXT-FC-02는 종결하지 않는다(MAJOR 유지).** 감사 §9의 "접수번호·발행일 상이 ≠ 별개 채무" 우려가 실제 데이터에서 확인됐다. 기존 제외 930.1억은 "정상 복원"일 수도, "과대계상"일 수도 있으며 로컬 근거만으로 확정할 수 없다.
- 요구사항 준수: 그룹 번호 제품 코드 하드코딩 0 · 근거 없이 독립 의무 임의 삭제 0 · 근거 없이 확정 합산 주장 0.
- **HK 결정 필요(외부 행위는 별도 승인 대상)**: ① 8그룹(16접수)의 DART 원문을 추가 수집해 원문 계약 수준에서 독립 채무를 확인하는 안(HK 별도 승인), 또는 ② 근거 부족 시 해당 금액 확정 합산을 막는 규칙 보완을 별도 승인 단위로 진행하는 안. 본 작업은 두 안 모두 임의로 실행하지 않았다.

---

## 4. EXT-FC-03 — DB 생성·폐기 신원 결속

신규 `scripts/closeout-db-guard.mjs` + `scripts/closeout-db-guard-verify.mjs` (16검사 전건 PASS, `07-FC03-DB-GUARD-VERIFY.json`).

- **실행별 전용 폐기 PG 18.7 클러스터**: `mkdir`(비재귀, EEXIST 거부) + `cluster.lock` `O_EXCL`로 원자적 획득. 기존 디렉터리는 재사용·인수하지 않고 거부(D02, 동시 생성 2→1승자·1거부 D02b).
- **생성 신원 결속**: runId·clusterUuid·PG "Database system identifier"(`pg_controldata`, 라이브 `pg_control_system()`과 일치)·동적 자유 port·pgdata real path·postmaster pid·startedAt을 manifest에 기록하고 `identitySha256`로 seal(D01).
- **폐기 신원 재검증**: `disposeEphemeralCluster`는 seal, 경로 confinement(심링크 거부), `pg_controldata` system id, 살아 있는 postmaster pid/port 일치를 **폐기 직전** 재검증하고 통과할 때만 `pg_ctl -m fast stop` → 정지 확인 → 해당 실행 디렉터리만 삭제 + 폐기 기록(D12). seal 변조·system id 변조·타 클러스터(dir 교체)·다른 실행 디렉터리는 **무접촉 거부**(D08·D09), 폐기 후 stale manifest 재폐기 거부(D13).
- **DB 소유·폐기 결속**: DB 생성 registry(`d03_closeout_db_registry`)와 원자적 singleton 소유 row(`INSERT … ON CONFLICT DO NOTHING RETURNING`, 8동시→1승자/7거부 D03)에 clusterUuid/systemId/port를 함께 결속. `dropRunDatabase`는 registry·owner row·라이브 클러스터 신원이 모두 이번 실행과 일치할 때만 DROP — 타 실행 DB(`owned_by_other_run` D05)·미등록 DB(`unregistered_db_refused` D06)·합성 소유 충돌(D10)은 **거부·데이터 유지**, 자기 등록 DB만 DROP 성공(양성 대조 D07).
- 소유권 가드도 비-run DB·미등록 DB를 거부(D11·D11b). 프로브에는 임의 공유 DB DROP 권한을 주지 않는다.
- 검증 종료 후 모든 전용 클러스터 정지·디렉터리 삭제·포트 반환 확인(D12·D14).

---

## 5. EXT-FC-04 — 실제 구버전(`2d06f523`) 호환 롤백 리허설 (FC-R01~R09)

신규 `scripts/closeout-egress-guard.mjs` · `scripts/old-version-worker.mjs` · `scripts/old-version-rollback-rehearsal.mjs` — **11/11 PASS** (`08-FC04-OLD-VERSION-ROLLBACK-REHEARSAL.json`).

- **FC-R01 실제 구버전 빌드 신원**: 기준 base `2d06f523`에서 격리 빌드한 **실제 구버전 API dist** — stamp `commit=2d06f52`, 164파일, manifest `5ea186549e0c74db0dc16547f178e98ddc5817f47649d93be13218d4a09bf967`. 신규 후보 dist(198파일, manifest `b254402a…`, stamp `d31d46f`)와 분명히 다르다. 신규 `service.mjs`로 구버전을 대체하지 않았다.
- **마이그레이션된 격리 PG 18.7 DB**: 운영 덤프 사본에서 schema-only 복원(54테이블, 신규 컬럼 0 확인) → Track C/D 마이그레이션 SQL 적용(신규 컬럼 5, `delivery_identity` 유니크 인덱스 2, `dart_delivery_policy` 테이블) → 46? 아닌 55테이블 상태. `fsync=on`·`synchronous_commit=on` 확인.
- **FC-R02 구버전 기동**: 실제 구버전 서버 프로세스 기동(`/api/healthz` 200, `commit 2d06f52`), 스키마 초기화 완료 후 `/api/public/stats`·`/api/public/disclosures`·`/api/public/disclosures/:id` **전부 200**, 예상 외 오류 **0**(억제된 egress 차단 경고 제외).
- **FC-R03 조회·저장 계약**: 구버전 서비스 워커가 구버전 dist의 `retryTelegramChunk`·`dispatchStoredDisclosure`·`sweepUndeliveredDispatches`를 실행해 신규 스키마에서 정상 동작(실패 청크 attempts 증가·오류 기록, 큐 미발송 유지). 구버전 컬럼만 쓰는 INSERT도 신규 컬럼 기본값으로 정상 저장.
- **FC-R04 상태 존재·실전송 0**: 큐(`queued`)·실패(`failed`/`partial_failed`)·억제(`dart_delivery_policy.suppress_telegram=true`)·청크(`sent`/`failed`/`delivery_unknown`)·다이제스트(`sent`) 상태가 존재하고 **실제 발송 0**(신규 `sent` 0, `sent_at`/`telegram_message_id` 신규 0).
- **FC-R05 실제 구버전 프로세스 재기동**: 서버 #1(pid 60) 정상 종료 → 서버 #2(pid 104) 기동·healthz `2d06f52`·stats 200·오류 0 · 재기동 중 실발송 0.
- **FC-R06 애플리케이션 외부 독립 차단**: 모든 구/신 버전 프로세스를 `node --import closeout-egress-guard.mjs`(하네스 preload)로 실행 — 비루프백 `socket.connect` → `ENETUNREACH`, 비로컬 DNS → `ENOTFOUND`, 시도마다 로그. 구버전은 신규 무발송 환경변수(`DART_TELEGRAM_TRANSPORT`·`DART_TELEGRAM_DELIVERY_POLICY`)를 **모르는 상태**(env 미설정)였고, 그럼에도 Telegram 발송 시도 **18회 전부 하네스에서 차단**(차단 총 22회: `api.telegram.org` 18 · `date.nager.at` 2 · `m.stock.naver.com` 2; 구버전 role에서만 발생, 신버전 role 0회).
- **FC-R07 기존 전달 증거 대조**: 기존 `sent` 청크·다이제스트·전달 완료 공시·억제 정책 row 스냅샷 해시 before/after **동일**(`4a0fd29e…`), 유실·덮어쓰기 0.
- **FC-R08 신규 후보 재전환**: 신규 후보 서버(healthz 200, `commit d31d46f`)를 **억제 정책 ON + 전송차단 env 미설정**으로 기동, 신규 워커 실행 → 발송 시도 **0**(신규 role egress 차단 0회), `retryTelegramChunk`·`dispatchStoredDisclosure` 모두 미발송, 억제분 자동 재발송 0, 실발송 0.
- **FC-R09 예상 외 오류는 PASS로 계산하지 않음**: 판정식은 `BLOCKED_BY_EGRESS`만 통과로 보고 `UNEXPECTED_ERROR`·`REAL_SEND`는 FAIL. 실제 비차단 예외(존재하지 않는 청크 조회: "Telegram 청크를 찾을 수 없습니다.")를 주입해 `UNEXPECTED_ERROR`로 정확히 검출됨을 확인. 차단 판정은 앱 오류 문자열이 아니라 **하네스 egress guard가 기록한 차단 횟수(행동 단위)**와 교차 확인한다(구버전이 오류 원인 코드를 "fetch failed"로 뭉개도 정확히 분류).
- 클러스터 정지·디렉터리 삭제·포트 반환 확인(disposed true, portFree true).

---

## 6. EXT-FC-N01 — 최종 게시물 익명화 스캔·마스킹

- **최종 게시 파일 집합 기준** 스캔(`11-ANONYMIZATION-SCAN.json`, `PASS_0_HITS`). 식별자 집합은 실 접수번호 **17,702** · corp_code **1,667** · 회사명 4자 이상 **1,287**(전체 1,679) · chat_id **1** · admin email 0건이며(로컬 덤프 사본에서 메모리로만 산출), 게시 파일 전수에서 **식별자 집합 히트 0 · PII 패턴 히트 0 · 자체 생성 3파일 2차 재스캔 0**이다.
- **두 층을 구분해 보고**:
  - (A) **식별자 집합 스캔**: 로컬 보존 운영 덤프 사본(`dart_disclosures`·`dart_bot_settings`)에서 메모리로만 산출한 실 식별자 집합 — 접수번호·corp_code·회사명(4자 이상)·chat_id. 원문 값은 출력에 기록하지 않는다.
  - (B) **전체 PII/비밀 패턴 스캔**: `telegram_bot_token`·`openai_sk`·`google_aiza`·`github_pat`·`bearer_token`·`pem_private_key`·`email`·`mobile_phone_kr`·`public_ip` 정규식.
  - 한계 명시: 식별자 집합 0건은 모든 종류의 개인정보 부재를 뜻하지 않는다. 일반 법인·기관 명칭 형태 문자열(`투자조합`·`파트너스` 등)은 식별자 집합 히트가 아니며 실제 식별자라고 단정하지 않되 별도 계수로 기록했다.
- **자체 생성 파일 제외 정책**: `11-ANONYMIZATION-SCAN.json`·`PASS_0_HITS`·`PASS_0_HITS.json`은 스캔이 스스로 만드는 산출물이라 본 패스에서 제외하고, 생성 직후 **2차 재스캔**으로 전수 확인했다(카운트/상태 문자열만 포함). 그 외 모든 게시 파일(00-CASE-MANIFEST.json·SHA256SUMS.txt 포함)은 본 패스에서 스캔한다.
- **공개 패치 마스킹**: 원본 누적 패치에서 실 접수번호 118회·corp_code 2회·회사명 94회(34파일)가 발견되어 공개 `02-CLOSEOUT-PATCH.diff` 본문만 `[REDACTED_RCPT]`·`[REDACTED_CORP]`·`[REDACTED_NAME]`으로 마스킹(마스킹 후 재스캔 0). 공개 패치는 바이트 적용본이 아니며 소스 신원은 커밋 `d31d46f`·tree `f1c8c5c1`·원 패치 sha256 `ccc586176…`·테스트/빌드 지문으로 결속한다(`02b-PATCH-REDACTION-NOTE.json`).

---

## 7. 영향 회귀·빌드 (최종 커밋 클린 빌드 기준)

- `tsc --build` rc 0 · api `tsc --noEmit` rc 0 · admin `tsc --noEmit` rc 0
- API `node ./build.mjs` rc 0 — dist 198파일 · manifest `b254402a78573be17daa1e3eb9f9b08efc98b1b623021cbedfc31d90e764938a` · `app.mjs` `b0470282…`(6,434,082 B) · `dart-bot/service.mjs` `fa52ddf3…`(3,229,377 B) · **stamp `commit=d31d46f buildTime=2027-01-01T21:31:43+09:00`** (커밋과 일치)
- Admin `vite build` rc 0 — dist/public 104파일 · manifest `84ed9627e93edb39d2eed5404365bc0e9f2e03e663c1e40022795dbf669bc888` · `index.html` `bcb40960…`(3,511 B) (관리자 dist는 커밋 스탬프 문자열 없음 — 커밋·tree·manifest로 결속)
- **Admin 전체**: 63파일 **378/378 PASS** (격리 PG 18.7, 클린 스키마 46테이블 + Track C/D 마이그레이션, `SESSION_SECRET`·더미 Telegram env)
- **API 표적 28파일**: **233/233 PASS** (직렬 실행 `--test-concurrency=1`)
- **R17-G 지정 금융·파서 27파일**: **417/417 PASS**
- **golden63**: 63/63 문서 · **changedDocs 0 · changedFields 0** · extra 0 · missing 0 (R17-G 기준선 sha256 `02534ba7…` 대비)
- UI: 단위 20/20 · 브라우저 11상태 112/112 체크·console error 0
- 상세: `09-TEST-RESULTS.md` · `10-REGRESSION-RESULTS.json`

---

## 8. 한계·정직 기록

1. **EXT-FC-02 미확정(MAJOR 유지)** — §3 참조. 로컬 원문 부족으로 8그룹 모두 독립 채무 확정 불가. 외부 원문 수집은 HK 별도 승인 사항이라 하지 않았다.
2. **egress 차단 수준**: 이 샌드박스는 `bwrap`·`unshare`·root 권한이 없어 OS 네트워크 네임스페이스/방화벽 대신 **Node `--import` preload 하네스 가드**(비루프백 socket.connect `ENETUNREACH` + DNS `ENOTFOUND` + 시도 기록)로 애플리케이션 외부에서 차단했다. 앱 코드는 가드를 모르며, 차단된 연결은 실제 패킷이 나가지 않는다.
3. **공개 패치는 마스킹본**이라 그대로 `git apply` 할 수 없다. 원본 sha256·tree·테스트/빌드 지문으로 결속한다. 원본 패치는 로컬에서만 검증 후 삭제한다.
4. **UI 브라우저 실측은 합성 fixture 모의 API 응답**으로 실제 빌드 앱을 Chromium headless에서 구동해 DOM을 검증했다(실데이터 0).
5. **전체 231파일 `node --test` 스위트는 재실행하지 않았다** — 감사 §18의 영향 범위(Admin 전체·Track D 표적·R17-G 지정·golden63)를 최종 빌드에서 재실행했다. 기존 기준선 실패 75건은 별도 기준선 관리 항목.
6. **관리자 dist 빌드 스탬프 부재**, **물리 전원 장애 시험 없음**, **일부 스크립트 절대경로**(감사 비차단 항목 유지).
7. **FC-01 모순 입력은 정적·합성 반례이며 운영에서 실제 발생했다고 확인된 사례가 아니다**(감사 §8.2와 동일 한계).

## 9. 패키지 파일

- `00-REPORT.md` — 본 보고서
- `00-CASE-MANIFEST.json` — 후보 신원·빌드 지문·시험·경계·파일 해시 매니페스트
- `01-AUDIT-REQUEST.md` — 외부 독립 감사 요청(표준 문구 포함)
- `02-CLOSEOUT-PATCH.diff` / `02b-PATCH-REDACTION-NOTE.json` / `02c-CHANGED-FILES.txt` — 공개 마스킹 누적 패치·마스킹 기록·변경 142파일 목록
- `03-FC01-UI-CONTRACT-VERIFY.md` · `04-UI-CONTRACT-VERIFY.json` · `05-FC01-UNIT-TEST-RESULTS.json`
- `06-FC02-ECONOMIC-IDENTITY-PRIORITY8.json`
- `07-FC03-DB-GUARD-VERIFY.json`
- `08-FC04-OLD-VERSION-ROLLBACK-REHEARSAL.json`
- `09-TEST-RESULTS.md` · `10-REGRESSION-RESULTS.json`
- `11-ANONYMIZATION-SCAN.json` · `PASS_0_HITS` · `PASS_0_HITS.json`
- `12-CUTOVER-READINESS-AND-ROLLBACK-PROCEDURE.md` — 제한 실가동 전환 절차·중단·복귀 조건
- `migration/` — Track C/D 마이그레이션·증거 보존 롤백/복원 DRAFT SQL(운영 적용 금지)
- `scripts/` — 재현용 하네스 스크립트 9종
- `SHA256SUMS.txt` — 패키지 무결성
