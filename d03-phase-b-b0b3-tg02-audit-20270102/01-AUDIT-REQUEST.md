# D-03 PHASE-B B-0~B-3 · TG-02 사후 감사 요청 — 제한 실가동 전환 + 단일 수신 allowlist 가드(최종 발송 경계 하드 차단) + 저장원문 규모·990건 재파싱 diff

- 제출일: 2027-01-02 (KST) · 공개 감사 저장소 `rhk103/DART-` 신규 폴더 `d03-phase-b-b0b3-tg02-audit-20270102/`
- 작업명: `D03-LIMITED-CUTOVER-WINDOW-01 / PHASE-B (B-0~B-3)` + `TG-02` 단일 수신 allowlist 가드 구현·배포 + `DB 저장원문 규모 · 990건 재파싱 diff`
- 선행 기준: 외부 독립 감사 **v8.68 PHASE-A**(패키지 `d03-phase-a-os-results-20270102`, commit `fc002ce1fc6ed32a230780c9d408e234be2154b5`) · 직전 패키지 `d03-cutover-binding-01-20270102`(commit `114f3bb607f425e1e321231a4857b1eb3c466dbe`)
- **승인 근거 (HK)**: `#186687` B-0(정본 회귀+운영 사전검사) · `#186769` B-1(최초 무발송 제한 실가동 전환) · `#186912` TG-02 allowlist 가드 구현 → B-2/B-3 준비 · `#186982` B-2(가드 배포+allowlist+시험 메시지 1건) · `#187076` B-3(단독 수신 실가동 ON 유지) · `#187138` 저장원문 규모·표본 재파싱 · `#187288` **"d03 감사받을것도 그냥 지금 주라"**(사후 감사 패키지 즉시 게시 지시)
- **후보(변동 없음)**: commit **`75b90adb8a389ab85c08e732f7b1f7252b521613`** · tree **`c4c8e9601b77a91383f3beca7366418d99773ecf`** · tracked 1,520파일
- **새 API dist 정본(TG-02 allowlist 가드 포함)**: **`612053b8bbd2cd7718d3931e3d6bbaa82945ce7c8051e16b9728d40c332dc05d`** (198파일, build stamp `20270102-1131 / d03-tg02-r1 / 2027-01-02T11:31:51+09:00`) — PHASE-A 정본 `85e149e9e91e649556bb8ff935a83e50b7084dd2122db662dfbe11527678200e2d`에서 allowlist 가드만 추가된 빌드
- 불변 지문: Admin dist `e4163111cf394a805cdffa1258840ea755448decc4b78c42255ff99f5a104dab`(104파일) · Track C migration `24cd9e945e36e3b3d884d5348254477db8803923b480e0c9e6a5b3e393b8fde7`
- **운영 현행(B-3 종료 시점)**: release `75b90adb-tg02-allowlist-20270102` · `dart-monitor.service` active/running · **MainPID `1336344`** · healthz HTTP 200 `{"status":"ok","version":"20270102-1131","commit":"d03-tg02-r1","buildTime":"2027-01-02T11:31:51+09:00"}` · `dart_delivery_policy id=1 suppress_telegram=false`(03:10:00Z 전환) · allowlist 가드 `SINGLE_ONLY`·`DART_CUTOVER_REQUIRE_ALLOWLIST=1` 유효 · 이그레스 유효 허용 6항목(sha16 `97f6c663dcb07f52`)
- 경계: 제품 저장소 `rhk103/dart` 쓰기 **0** · `iaas-osval-01` 접촉 **0** · 감사자료 전용 `rhk103/DART-` `main` 신규 폴더 `+A / 0 M / 0 D` 게시만 수행 · 민감정보 스캔 **`PASS_0_HITS`**
- `d03_only: true`, `iaas_mixed: false`, `approval_issued: false`, `operationalCutoverReady: false`

## 수록 파일

| 파일 | 내용 |
|---|---|
| `01-AUDIT-REQUEST.md` | 이 요청서 |
| `00-CASE-MANIFEST.json` | 케이스·경계·지문·단계별 결과·파일 목록 구조화 매니페스트 |
| `02-TG02-CODE-DIFF.patch` | TG-02 allowlist 가드 코드 차분 — 후보 `75b90adb`(tree `c4c8e960`) → `d03-tg02-r1` 수정 5파일 + 신규 시험 1파일(`git diff --full-index`, `git apply --check` 통과) |
| `03-SENSITIVE-SCAN.json` · `PASS_0_HITS` · `PASS_0_HITS.json` | 패키지 전체 대상 민감정보 2층 스캔(로컬 정규식 + VM 실제 비밀값 원문 대조) 결과 |
| `SHA256SUMS.txt` | 수록 파일 전건 SHA-256 |
| `d03-phase-b-b0-result-20270102.json` · `d03-phase-b-b0-summary-20270102.md` | B-0: EXT-PA-01 정본 회귀 재결속 + 운영 사전검사(운영 변경 0) |
| `d03-phase-b-b0-sensitive-scan-20270102.json` · `-PASS_0_HITS.txt` · `-PASS_0_HITS.json` · `-SHA256SUMS.txt` | B-0 산출물 자체 스캔·체크섬 |
| `d03-phase-b-b1-result-20270102.json` · `d03-phase-b-b1-summary-20270102.md` | B-1: 최초 무발송 제한 실가동 전환(이그레스 차단·Track C·가드 env·배포) |
| `d03-phase-b-b1-sensitive-scan-20270102.json` · `-PASS_0_HITS.txt` · `-PASS_0_HITS.json` · `-SHA256SUMS.txt` | B-1 산출물 자체 스캔·체크섬 |
| `d03-tg02-allowlist-guard-result-20270102.json` · `d03-tg02-allowlist-guard-summary-20270102.md` | TG-02: 단일 수신 allowlist 최종 발송 경계 가드 구현·검증(로컬 격리, 운영 변경 0) |
| `d03-tg02-allowlist-guard-sensitive-scan-20270102.json` · `-PASS_0_HITS.txt` · `-SHA256SUMS.txt` | TG-02 산출물 자체 스캔·체크섬 |
| `d03-phase-b-b2-result-20270102.json` · `d03-phase-b-b2-summary-20270102.md` | B-2: allowlist 가드 배포 + 단일 수신 시험 메시지 1건 실발송(HTTP 200) + `suppress=true` 안전 복귀 |
| `d03-phase-b-b2-sensitive-scan-20270102.json` · `-PASS_0_HITS.txt` · `-PASS_0_HITS.json` · `-SHA256SUMS.txt` | B-2 산출물 자체 스캔·체크섬 |
| `d03-phase-b-b3-result-20270102.json` · `d03-phase-b-b3-summary-20270102.md` | B-3: 단독 수신 실가동 ON 전환 완료(`suppress_telegram=false`, MainPID `1336344`) |
| `d03-phase-b-b3-sensitive-scan-20270102.json` · `-PASS_0_HITS.txt` · `-PASS_0_HITS.json` · `-SHA256SUMS.txt` | B-3 산출물 자체 스캔·체크섬 |
| `d03-db-reparse-sample-diff-20270102.json` · `.md` | DB 저장원문 규모(전수) + 최근 30일 표본 990건 오프라인 재파싱 diff(운영 변경 0, 회귀 의심 7건 포함) |

---

## 1. 이번 라운드 변경 범위 (무엇이 실제로 운영에 반영되었나)

### 1.1 단계 개요

| 단계 | 승인 | 운영 변경 | 결과 |
|---|---|---|---|
| **B-0** | `#186687` | **0** (읽기 전용) | EXT-PA-01 정본 `85e149e9…` 회귀 재결속 PASS · CURRENT-PRODUCTION-PREFLIGHT PASS (B-1 차단 0, `company_bond_tranches` 1행 차이 관찰) |
| **B-1** | `#186769` (+인실행 선택 ① DNS) | **있음** — 통제 정지→백업→이그레스 차단→Track C 마이그레이션→suppress 가드 env→후보 배포→기동 | PASS — release `75b90adb…`, MainPID `1313423`, `suppress_telegram=true`, **Telegram 실발송 0**, 이그레스 실측 PASS |
| **TG-02** | `#186912` | **0** (로컬 격리 구현·빌드·시험) | PASS — allowlist 가드 구현, 신규 시험 16/16, 새 API dist `612053b8…`(198파일) |
| **B-2** | `#186982` | **있음** — 새 릴리스 배포→allowlist 드롭인→이그레스 Telegram 허용→기동→**시험 메시지 1건 실발송**→`suppress=true` 복귀 | PASS — `POST /api/admin/telegram/test` **HTTP 200** 정확히 1건 · 발송 직후 안전 복귀 |
| **B-3** | `#187076` | **있음** — suppression 가드 env `1→0` + 정책 `suppress_telegram=false` + 통제 재기동 | PASS — **MainPID `1336344`**, allowlist 기동 가드 로그 1회, 실가동 ON 유지, 전환 후 신규 매칭 0으로 실발송 0건(정상) |
| **저장원문·재파싱** | `#187138` | **0** (로컬 격리 복원) | 규모 전수 확정 + 표본 990건 재파싱 diff, 재파싱·전환 0건, **회귀 의심 7건** 투명 공개 |

### 1.2 운영 변경 전(2026-12-23 릴리스) → 후(2027-01-02 B-3 종료)

| 항목 | PHASE-A/B-0 시점 | B-3 종료 (현재) |
|---|---|---|
| 릴리스(current) | `2d06f5234018` (`20261223-0839`) | **`75b90adb-tg02-allowlist-20270102`** (`20270102-1131 / d03-tg02-r1`) — 구 릴리스 전부 보존 |
| API dist | (구) | **`612053b8…`** 198파일 (B-1 `85e149e9…` → B-2 `612053b8…`) |
| Admin dist / migration | `e4163111…` / `24cd9e94…` | 동일 (변경 없음) |
| MainPID | `1722439` | **`1336344`** (B-3 통제 재기동 03:10:21Z) |
| 서비스 | active/running | active/running · NRestarts 0 · healthz 200 |
| `dart_delivery_policy` | 테이블 없음 | `id=1 suppress_telegram=false` (owner `dart_app`, `updated_at 2027-01-02 03:10:00`) |
| Track C 스키마 | 없음 | 컬럼 5개(`dart_disclosures.dispatch_generation`, `dart_telegram_chunks.chat_id/generation/logical_key`, `dart_digest_runs.generation`) · 인덱스 4개 · 백필 0(logical_key/chat_id NULL 유지) |
| 유닛 이그레스 정책 | 없음(빈 값) | `IPAddressDeny=any`(유효 IPv6 전체 `::/0` + IPv4 전체 `/0`) · `IPAddressAllow` 유효 **6항목** = 루프백 2 + 승인 DART IPv4 `/32` 2 + VCN 내부 DNS 리졸버 `/32` 1 + Telegram API IPv4 `/32` 1 (IP 원문 미기재, 집합 sha16 `97f6c663dcb07f52`) |
| 드롭인 | 기존 3종(`10-postgres` `831af6f7…`, `ipv4` `a2968a75…`, `power-map` `728014dd…`) | 기존 3종 불변 + 신규 3종: `zz-b1-cutover-guard.conf` `348b8ae1…`(=`DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=0`, B-3에서 1→0) · `zz-b1-egress-deny.conf` `6cbb8f07…` · `zz-b2-allowlist.conf` (mode 600 root:root 344B, 키 3종 — 값·해시는 산출물 미기재) |
| allowlist 가드 | 없음 | `DART_TELEGRAM_ALLOWLIST_MODE=SINGLE_ONLY` · `DART_CUTOVER_REQUIRE_ALLOWLIST=1` · `DART_TELEGRAM_ALLOWED_CHAT_IDS` 1명(fp12 `11f66e171d7c`) — 값 원문 출력 0회 |
| Telegram 실발송 | 0 | **누적 1건**(B-2 시험 메시지, 사용자 수신 확인) · B-3 전환 후 신규 매칭 0으로 발송 0건 · `dart_telegram_chunks` 2,762 / max id 3,416 / attempts 합 2,790 전 기간 불변(시험 메시지는 청크 이력 미기록) |
| 백업 | 8개 | 10개 (B-1 `dart-20270102T015838Z-b1-precutover.sql.gz` `1fd59a55…` · B-2 `dart-20270102T025204Z-b2-precutover.sql.gz` `d93f09ec…`) — 기존 백업 불변 |

---

## 2. TG-02 — 단일 수신 allowlist 최종 발송 경계 가드 (`02-TG02-CODE-DIFF.patch`)

### 2.1 설계 (환경변수 계약)

| 변수 | 의미 |
|---|---|
| `DART_TELEGRAM_ALLOWED_CHAT_IDS` | 콤마 구분 chat_id 집합. **정의돼 있으면** 집합 밖 발송 하드 차단(빈 값이면 전면 차단 = fail-closed). **미정의**면 기존 동작 유지 |
| `DART_TELEGRAM_ALLOWLIST_MODE=SINGLE_ONLY` | 목록이 정확히 1개일 때만 유효. 0개·2개 이상은 전면 차단 + 기동 가드 위반 |
| `DART_CUTOVER_REQUIRE_ALLOWLIST=1` | 기동 시 허용 목록 미설정/0개/SINGLE_ONLY 위반이면 `CutoverTelegramAllowlistError` → `exit 1`(fail-closed) |

### 2.2 코드 차분 (5파일 수정 + 1파일 신규 = +814 / −3)

| 파일 | 차분 | 내용 |
|---|---|---|
| `artifacts/api-server/src/dart-bot/telegram.ts` | `+158` | allowlist SSOT(`isChatIdAllowedByAllowlist`·`assertTelegramChatAllowed`·환경변수 파싱·`DELIVERY_BLOCKED_ALLOWLIST`·감사 로그·기동 전 단언). `sendSingleTelegramChunk`에서 **모의 전송자·`fetch` 직전** `assertTelegramChatAllowed(chatId, "telegram_chunk_transport")` |
| `artifacts/api-server/src/dart-bot/service.ts` | `+49 −3` | **경계 1**(`runDartCycle`): `resolvedChatId` 해석 후 판정 → 차단 시 `chatId=null`·감사 로그·스킵 사유(`DELIVERY_BLOCKED_ALLOWLIST`) 이벤트/상태. **경계 2**(`retryTelegramChunk`): 조각 기록 `destination` 검증 → `releaseClaim()` 후 차단. 사전 차단: `sendTrackedTelegramMessage`·`assertDispatchable`(`chat_not_in_allowlist`)·`sendDailyDisclosureSummary`(`blocked-allowlist`) |
| `artifacts/api-server/src/dart-bot/disclosure-dispatch.ts` | `+5` | `SKIP_REASON_DELIVERY_BLOCKED_ALLOWLIST = "DELIVERY_BLOCKED_ALLOWLIST"` 상수 |
| `artifacts/api-server/src/dart-bot/cli-collector.ts` | `+3` | CLI 직접 발송 진입 `assertTelegramChatAllowed(chatId, "cli_direct")` |
| `artifacts/api-server/src/index.ts` | `+18` | 기동 가드: `DART_CUTOVER_REQUIRE_ALLOWLIST=1` → `assertCutoverTelegramAllowlistConfigured()` 통과 로그 또는 `process.exit(1)` |
| `artifacts/api-server/test/d03-pcs-tg02-allowlist-guard.test.mjs` | `+581` (신규) | TG-02 시험 16건 |

- 형제 발송 경로 전수: `api.telegram.org` 호출은 `telegram.ts`의 `callTelegram` 1곳뿐. `sendDocument`·`sendPhoto`·`sendMediaGroup` 0건. 모든 발송 진입(사이클·재시도·누락 조각 복구·다이제스트·관리자 인증코드·관리자 테스트·CLI)이 `sendSingleTelegramChunk`를 지나며 그 직전 SSOT 가드가 걸림.
- 기존 `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` 동작 100% 보존(독립 실행, `suppress_telegram=true`가 allowlist보다 먼저 차단 — 시험 TG02-15).
- 차분 재현: 후보 소스 트리 `c4c8e960`(로컬 `0121622d`) → TG-02 작업 트리 diff. `git apply --check` **OK**. 비밀값 0(테스트 픽스처 `corpCode "00987701"`은 후보의 기존 시험 `track-c-idempotency.test.mjs`에서 쓰는 동일 픽스처).

### 2.3 시험·빌드 실측

| 시험 | 건수 | 통과 | 실패 |
|---|---:|---:|---:|
| 신규 `d03-pcs-tg02-allowlist-guard` | 16 | **16** | 0 |
| PCS-E01~E08 (`d03-pcs-b01-event-binding`) | 8 | 8 | 0 |
| PCS-OP01 (`d03-pcs-op01-suppression-default`) | 2 | 2 | 0 |
| `track-c-idempotency` | 7 | 7 | 0 |
| API 표적 33파일(B-0 32 + 신규) | 279 | **279** | 0 |
| R17-G 지정 27파일 | 417 | **417** | 0 |

- 타입체크 libs/API/Admin `rc=0`. 격리: 회차별 임시 PostgreSQL 18.7 클러스터(루프백 자유 포트), 시험 후 폐기. 외부 Telegram 호출은 최종 시험에서 fail-fast fetch 가드로 0회.
- **정직 기록**: 중간 시험 1회(모의 전송자 배선 수정 전)에서 서비스 번들 자체 전송자로 더미 토큰(`999999999:…not-real`)이 `api.telegram.org`에 1회 요청되어 Telegram이 `401 Unauthorized`로 거부 — **메시지 전달 0건·실제 chat_id 무관**. 배선 수정 후 최종 시험 16/16은 외부 요청 0회.

---

## 3. B-0 — EXT-PA-01 정본 회귀 재결속 + 운영 사전검사 (운영 변경 0)

- 정본 대조: 추적 1,520파일 · tree `c4c8e960…` 일치 · API `85e149e9…`(198) 전후 동일 · Admin `e4163111…`(104) · migration `24cd9e94…` · 가드 환경변수 문자열 API dist 22파일.
- EXT-PA-01 **신규 재실행** 결과 전부 PASS: API 표적 263/263(32파일) · PCS-E01~E08 8/8 · PCS-OP01 2/2 · R17-G 417/417(27파일) · Admin 378/378(63파일) · Golden63 changedDocs 0·changedFields 0 · **FIN-DIFF** 보존 덤프 842사·2,003행 기대 전건 일치(확정 44,315,070,069,675원 / 보류 4,122,734,434,486원, 21그룹·42행 중복 전건 보류 1,532,553,602,144원) · **FIN-RENDER** 13사 지문 전부 매칭·apiMismatch 0·held누출 0.
- 사전검사(01:28:28Z): active/running · MainPID `1722439` · 기동 `Wed 2026-12-23 11:39:29 GMT` · 릴리스 `2d06f523…` · healthz 200 · 드롭인 3종 SHA PHASE-A 동일 · 이그레스 정책 빈 값(B-1 적용 전) · IPv6 기본라우트 0·전역주소 0 · 디스크 여유 11.87GB(63%) · 최신 백업 `dart-20270101T182001Z.sql.gz` 82,943,108B gzip OK · DB 54테이블 · 공시 17,702 · 자본이벤트 32,822 · 사채 tranche 3,491 · 큐 `resolved:51,sent:2711` failed/queued/partial_failed/delivery_unknown 0 · `dart_delivery_policy` 없음 · `/etc/dart-monitor.env` 키 13개(값 미열람, `TELEGRAM_CHAT_ID` 키 없음) · **수신자 저장원 3곳 합집합 서로 다른 chat id 1개** · d03 잔존 0.
- 관찰(비차단): `company_bond_tranches` 3,491행 vs 전일 읽기전용 덤프 3,492행 1행 차이 → B-1 boot 자본원장 재구성 중 ±1 변동 후 완료 시 3,491 복귀(§4)로 **원인 설명됨**.
- B-0 시점 판정: `B-2`/`B-3` **HOLD** — 후보 `75b90adb`에는 최종 발송 경계 단일 수신 강제 장치가 없음(`allowed_chat`·`SINGLE_RECIPIENT` 등 패턴 후보 src·dist 0건). → 감사 §11.3 TG-02 요구를 충족하려 TG-02 구현(§2)으로 진행.

## 4. B-1 — 최초 무발송 제한 실가동 전환

- 단계 0~10 전부 PASS: 사전검사(B-0 대비 설명 불가 변경 0) → 승인 기록(`#186769`) → 통제 정지(`stop_rc=0`, inactive/dead, MainPID 0, 리스너 0, 12초 재활성화 0) → **백업** `dart-20270102T015838Z-b1-precutover.sql.gz` 80,332,196B gzip OK sha `1fd59a55026b7d01629ba32d2208ef2f34d57952fe9b6ad2326d05b1384ab2a1`(54 COPY 테이블, 기존 증거·구 릴리스 tar 보존) → **이그레스 차단 드롭인 v1** `IPAddressDeny=any` + `IPAddressAllow=localhost + 승인 DART IPv4 /32 2개` → **Track C 마이그레이션 1회**(sha `24cd9e94…` 대조, `dart_delivery_policy` 1행 `suppress_telegram=true`, 행 수 17,702/2,762/64/47,964 불변) → **가드 env** `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` → **후보 릴리스 배포**(API `85e149e9…` 198파일 전환 전·후 VM 재확인) → 기동 가드 통과(`suppress_telegram=true` 확인 로그).
- **B1-INC-01 (해결, fail-closed 실증)**: 1차 기동에서 가드가 `permission denied for table dart_delivery_policy`(42501)로 **설계대로 기동 차단**(exit 1). 원인: Track C 마이그레이션을 `postgres` 롤로 적용해 신규 테이블 소유자가 `postgres` → 앱 롤 `dart_app` SELECT 권한 없음. 즉시 `systemctl stop` → `ALTER TABLE public.dart_delivery_policy OWNER TO dart_app` → `dart_app` 권한·`SET ROLE dart_app` 읽기 확인 → 2차 기동 가드 통과. 데이터 변화 0. 절차 개선 항목: 마이그레이션 후 신규 객체 소유권/권한을 앱 롤과 일치시키는 단계 추가 필요.
- **B1-INC-02 (HK 인실행 선택 ①로 해결)**: v1 허용 목록은 DNS 리졸버가 허용 밖이라 DART 호스트명 조회 실패(`ENOTFOUND`, realtime-poll #11809). HK 선택 ① **OCI VCN 내부 DNS 리졸버 /32 1개만 추가** → 재기동·가드 재통과·프로브 재검증. **Telegram·비승인 IPv4 차단 유지**, DART 정상(DNS v4 1·v6 0).
- **EFFECTIVE-PRODUCTION-EGRESS-VERIFICATION PASS**: 동일 유효 정책 프로브 유닛 vs 정책 없는 대조군 — 승인 DART `36ms/35ms` 성공 · Telegram API `차단(4,003ms 후 EAGAIN)` · 비승인 IPv4 2개 `차단(4,004ms EAGAIN)` · IPv6 `ENETUNREACH` · 루프백 healthz 200 · DNS 조회 성공(v4 1·v6 0). 운영 node의 Telegram API TCP는 SYN-SENT에 머물고 ESTAB 0.
- **Telegram 무발송 증거**: 정책 `suppress_telegram=true` 전 기간 유지 · 가드 로그 2회 · `dart_telegram_chunks` 2,762/3,416/2,790 전후 불변·신규 0 · send 시도 0. (주의: `getUpdates` polling 시도는 남아 있으며 전부 OS 차단 실패(성공 0) — suppress는 발송 경로를 막고 polling 자체는 막지 않는 제품 동작.)
- DB 전후: `dart_collection_runs` 9,962→9,963(DNS 허용 전 ENOTFOUND 1건) · `dart_events` 47,964→47,965(boot 자본원장 재구성 배치) · `dart_power_map_edges` 23,618→23,641 · `dart_telegram_polling_incidents` 1,342→1,343(발송 증거 아님). 핵심 테이블 불변.
- **EXT-PA-02 PARTIAL**: 승인 DART 경로 동작 확인(OpenDART API 130회 성공, realtime-poll 1 cycle 완료 failed 0). **영업일 신규 공시 유입 시 처리 관찰은 미도래**(토요일 신규 공시 0건) — 남음.

## 5. B-2 — allowlist 가드 배포 + 단일 수신 시험 메시지 1건 실발송

- 사전검사(02:47:27Z): active/running `75b90adb` MainPID `1313423` · healthz 200 · `suppress=true` · 드롭인 5종 SHA 일치 · 수신자 합집합 **1명**(fp12 `11f66e171d7c`) · Telegram pending update 0.
- 통제 정지 → **백업** `dart-20270102T025204Z-b2-precutover.sql.gz` 80,304,005B gzip OK sha `d93f09ecb297ba978ddd4c810bc1215df6bc5bd5c08393e31668111fd7deb88b`(55 COPY 테이블).
- **새 릴리스** `/opt/dart-monitor/releases/75b90adb-tg02-allowlist-20270102`(306파일): 전환 전 VM 재확인 API `612053b8…`(198) · Admin `e4163111…` · mig `24cd9e94…` · stamp `20270102-1131/d03-tg02-r1` → 원자 전환 rc 0 → 전환 후 재확인 PASS(구 `75b90adb…` 보존). tar sha `e530d946…103`(49,783,230B).
- **allowlist 드롭인** `zz-b2-allowlist.conf` mode 600 root:root 344B · 키 3종(`DART_TELEGRAM_ALLOWED_CHAT_IDS` 1개 · `SINGLE_ONLY` · `DART_CUTOVER_REQUIRE_ALLOWLIST=1`) · DB 합집합 1건과 일치(chat_id 원문 출력 0회, 지문만 기록).
- **이그레스 허용 추가**: 실행 시점 `api.telegram.org` IPv4 1개 `/32` → 허용 유효 6항목(집합 sha16 `97f6c663dcb07f52`), deny `IPv6 전체 + IPv4 전체` 유지. 실측 v3: DART `36/38ms` OK · **Telegram `238ms` OK** · 비승인 IPv4 2개 EAGAIN 4,004/4,003ms 차단 · IPv6 ENETUNREACH · 루프백 200.
- **1차 기동(정책 true 유지)**: MainPID `1329901` · healthz 200 `20270102-1131 / d03-tg02-r1` · 저널에 **suppression verified + allowlist verified(`allowlistSize:1, singleOnly:true`) 두 가드 로그 모두 1회** · blocked 0.
- **시험 메시지 정확히 1건**: 정책 `suppress_telegram=false`(1행) → 승인된 관리자 라우트 `POST /api/admin/telegram/test` **HTTP 200** `{"message":"텔레그램 테스트 메시지를 전송했습니다."}` 1,190ms(10분 만료 임시 admin 세션 1행 발급·호출 직후 삭제, 전체 세션 76 불변) → **즉시 정책 원복 `suppress_telegram=true`**(02:56:24Z). allowlist 차단 로그 0 · 실패 이벤트 0 · events 47,965 불변 · 같은 시간대 level 50 로그 0 · polling 실패 0.
  - **정직 기록**: 앱이 `message_id` 숫자를 로그로 남기지 않아 숫자 자체는 산출물에 없다. 라우트 200은 `sendMessage` 응답 `ok:true`의 `result.message_id`를 받아 예외 없이 끝났을 때만 나오며 실패 시 502+events 실패 행이 남는다. **수신 화면 도착 1건은 HK가 B-3 승인 카드에서 본인 확인**(`#187076` 문구: "텔레그램 테스트 메시지 1건 실수신 본인 확인 완료")했다. 사후 확인용 무인증 `POST /api/admin/telegram/test` 1회는 401(핸들러 진입 전 거부·발송 0).
- 사후 확인(02:57:01Z): active/running MainPID `1329901` · `suppress=true` 복귀 · chunks 2,762/3,416/2,790 불변 · disclosures 17,702 불변 · 관리자 무인증 401 · SPA 200.

## 6. B-3 — 단독 수신 실가동 ON 전환 완료

- 사전검사(03:09:16Z): MainPID `1329901` · `suppress=true` · 드롭인 상태 확인 · chunks 2,762/3,416/2,790 · events 47,966.
- **가드 드롭인 전환**: `zz-b1-cutover-guard.conf` 원본 보존(sha `ab23691d…`) → `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` 라인 정확히 1개 확인 후 `=0` 치환(sha `348b8ae1d04cb7bcf83fac57b29b8f13db8fd8e80c374826ce17dbd030a55e6a`, mode 644) → `daemon-reload` rc 0 · 유효 env `=0` 1개·`=1` 0개·`REQUIRE_ALLOWLIST=1` 1개·`SINGLE_ONLY` 1개·allowlist 1명 · **allowlist 드롭인 무변경**(600 root:root 344B) · 유닛 sha 불변(`96c9017e…`).
- **정책 전환**: `BEGIN; UPDATE public.dart_delivery_policy SET suppress_telegram=false, updated_at=now() WHERE id=1; COMMIT;` → **UPDATE 1**(03:10:00Z), `suppress=false` 1행 / `true` 0행.
- **통제 재기동**(03:10:20Z): restart rc 0 → **active/running · 새 MainPID `1336344`** · ExecMainStart 03:10:21 GMT · NRestarts 0 · healthz 200 `20270102-1131 / d03-tg02-r1` · **저널 `Limited cutover startup: Telegram chat allowlist verified` ×1 (`allowlistSize:1, singleOnly:true`)** · suppression verified 0(가드 비활성 설계) · `Limited cutover startup blocked` 0 · 롤백 미발동.
- 사후 확인(T+1분 03:10:56Z · T+15분 03:26:04Z · 최종 03:26:15Z): active/running · MainPID `1336344` · NRestarts 0 · healthz 200 · 관리자 무인증 401 · SPA 200 · `suppress_telegram=false` 유지 · **chunks 2,762/3,416/2,790 불변(신규 0)** · disclosures 17,702 불변 · events 47,966→47,967(+1: 03:16:11 `capital_ledger_batch`, 발송 아님) · **realtime-poll 2 cycles 완료**(03:10:52Z, 03:25:52Z — responseCount 0, sent 0, failed 0) · **allowlist 차단 0 · polling 실패 0 · level 50/60 0 · chunk sent 0/failed 0**.
- **첫 실발송 관찰**: 전환 후 신규 매칭 공시 0건으로 **아직 실발송 0건(정상)**. 오늘(토요일) 15:40/20:10 KST 정기 수집 또는 15분 realtime-poll에서 조건에 맞는 새 공시가 나오면 단일 수신자(allowlist 1명)로 자동 발송된다.
- 잔여 리스크: ① Telegram IPv4 `/32`는 02:54Z 해석 스냅샷(회전 시 allowlist가 아니라 이그레스에서 fail-closed 차단 → 재해석 필요) ② `weekdaysOnly=false`라 주말에도 스케줄 동작 ③ suppression 기동 가드를 0으로 둔 상태(정책을 `true`로 되돌릴 때 env도 1로 원복 필요, 원본 VM 보존).

## 7. 저장원문 규모 · 990건 재파싱 diff (`d03-db-reparse-sample-diff-20270102.{json,md}`)

- 격리: `dart-20270102T025204Z-b2-precutover.sql.gz` → 로컬 `127.0.0.1` 임시 PostgreSQL 18.7 복원(55테이블·공시 17,702행·원문 1,996건). 파서 정본 TG-02 dist `612053b8…`의 `parseReportDocumentHtml`. 운영 DB 쓰기 0 · 서비스 재기동 0 · 텔레그램 발송 0 · 외부 호출 0.
- **저장 원문 규모(전수)**: `dart_raw_documents.body` **1,996문서/1,708접수번호 · 247,017,420 B(약 235.6MiB)** (문서당 최대 6.70MB, 16MB 상한 내 누락 0). `dart_disclosures.extracted` 17,702행 110,333,077 B. VM 파일시스템 원문 고유 접수번호 8,523건. **API 0회 오프라인 재파싱 가능 9,761건(55.1%)** vs API 재다운로드 필요 7,941건(44.9%). 최근 7일 100% · 최근 30일 83.4% 오프라인 가능.
- **990건 표본 diff**(2026-12-02~12-31 DB 원문 보유 990건, 64,905,013 B): 파싱 성공 990 · 예외 0 · 외부 fetch 0 · 66.8초. 45측정값 × 990 = 44,550 인스턴스 중 완전 동일 41,705(93.6%) · **값 변경 75건/64행** · **신규 채움 171건/162행** · 저장값 있음→새 파싱 없음 문서귀속 1,897건/715행 · 보강·파생 702건.
- **운영 영향 0**: 공시행 발송 적격성 전환 0(989 ELIGIBLE/1 HOLD_EXTREME_VALUE 동일) · 회차 원장 판정 `applyTrancheEligibility` 기준 인구 2,003행/842사 = 적격 1,755·보류 248(B-0 확정과 일치) · 재파싱 시뮬레이션 회차 키 추가/삭제 0 · 회차 필드 변화 28건 전부 `potentialShares` null→값 · **HOLD_ECONOMIC_IDENTITY/DISTINCT_OBLIGATION 판정 전환 0건**. 재파싱은 **미실행**(별도 승인 대상).
- **회귀 의심 7건 (별도 기재 — 원문 단위 정밀 확인 필요)**:

| # | 기업·접수번호 | 문서 | 필드 | before → after | 비고 |
|---:|---|---|---|---|---|
| R-1 | 하림지주 `20261218900786` | 유상증자결정(자회사의 주요경영사항·주주배정증자) | `fundingAmount` | `20,000,000,000` → ∅ | 원문 "운영자금 20,000,000,000"·신 파서 useOfFundsItems 합 200억과 일치. `newShares` 20,000→∅, `issuePrice` 1,000,000→∅ 동반 소실 |
| R-2 | 하림지주 `20261218900787` | 유상증자결정 계열 | `fundingAmount` | 저장값 있음 → ∅ | 동일 패턴 |
| R-3 | AK홀딩스 `20261222800756` | `fundingAmount` 소실 6건 중 1 | `fundingAmount` | 저장값 있음 → ∅ | 원문 대조 필요 |
| R-4 | 한솔아이원스 `20261210000176` | [기재정정]주요사항보고서(유상증자결정) | `fundingAmount` | `44,210,880,000` → ∅ | 저장값 = 원문 자금사용 항목 합(신 파서 useOfFundsItems 합과 일치) |
| R-5 | 한울소재과학 `20261210000667` | `fundingAmount` 소실 6건 중 1 | `fundingAmount` | 저장값 있음 → ∅ | 원문 대조 필요 |
| R-6 | 코아스템켐온 `20261208000319` | [기재정정]주요사항보고서(전환사채권발행결정) | `fundingAmount` | `35,000,000,000` → ∅ | 저장 당시 issueRound=2026 등 일부 오파싱 포함, 신 파서는 fundingAmount·newShares·conversionPrice 모두 ∅ |
| R-7 | 씨유메디칼 `20261209900431` | [기재정정]전환가액의조정 | `conversionPrice` | `2,500` → `2,317` | 원문 "정정 후 전환가액 2,500원"인데 신 파서가 정정전/산정가액 2,317 채택 |

- 이 7건은 **TG-02 배포 빌드 포함 parser 원문(후보 파서)**의 결과이며, 현재 운영에서 재파싱·데이터 변경은 일어나지 않았다(운영 DB 영향 0). 파서 수정 여부/시점은 감사 판정 후 HK 승인으로 결정한다.
- 참고: 이 보고서의 기업명·접수번호는 **공개 DART 공시 원문 식별자**(공공 기록)로 감사 대상 특정을 위해 의도적으로 포함했다. 개인정보·비밀값은 없다(§8).

## 8. 익명화·민감정보 스캔 (`03-SENSITIVE-SCAN.json` · `PASS_0_HITS.json`)

- **2층 스캔 결과 `PASS_0_HITS`** (0 hits).
  1. **로컬 정규식 전수 스캔**(패키지 본문 34파일 — 자기 스캔 보고·체크섬 메타 제외): IPv4/IPv6 리터럴, 이메일, Telegram 봇토큰, OCID, secret-like(개인키·ghp_·github_pat_·sk-·AIza·eyJ), 전화번호, 주민번호형, 장문 숫자ID, 내부 라벨.
  2. **VM 실제 비밀값 원문 대조**(게시 전 staging 사본을 VM에서 대조 후 사본 삭제): `chat_id` · `owner_chat_id` · `auth_codes_chat_id` · `TELEGRAM_BOT_TOKEN` · `SESSION_SECRET` · `DART_API_KEY` · `GEMINI_API_KEY` · `NVIDIA_API_KEY` · `DATABASE_URL` · `DATABASE_URL_password` — 파일별 hit **0**.
- **허용(화이트리스트) 항목과 근거**: 공개 SHA-256 다이제스트·해시 접두, 지문12(`fp12`), 개수, 공시 규모·금액 집계(감사 명시 수치), 디스크 바이트 합계, 루프백 표기 `127.0.0.1`·`::/0`, 키 **이름**만(값 없음), `zz-b2-allowlist.conf` 파일 SHA·값 미기재(저엔트로피 대입 추론 방지).
- **내부 VM 호스트 라벨(게시 사본 치환)**: 내부 VM 호스트 라벨이 (a) 재파싱 보고서 본문·JSON의 `hostLabel`/메모, (b) B-1~B-3 단계별 `*-sensitive-scan-*.json`의 스캔 규칙 정규식 문자열(`private_hostname_or_vm_ip`)에 들어 있어, 게시 사본에서 중립 표기(`VM` / `<hostname-redacted>`)로 치환했다. 그 결과 바뀐 B-1~B-3 스캔 파일 해시를 참조하는 단계별 `PASS_0_HITS.json`(B-1 `scanSha256`)과 `SHA256SUMS.txt`(B-1~B-3)를 재계산했으며, 원본 측정값·건수·판정은 불변이다. 그 외 VM 호스트명·IP·OCID·이메일·chat_id 원문·토큰·`.env` 값은 패키지 전체에 **0건**이다.
- **공개 공시 데이터**: §7의 기업명·접수번호·금액은 공개 DART 공시(공공 기록)이며 개인정보가 아니다. 감사 대상 특정을 위해 그대로 수록했다.
- 각 단계 산출물 자체의 `*-sensitive-scan-*.json`·`*-PASS_0_HITS.*`를 그대로 포함했고, 패키지 조립 후 전 파일을 다시 스캔했다(자기 스캔 파일 포함 2차 재스캔 0건).

## 9. 요청 판정

1. **TG-02 allowlist 가드 충족 여부**: v8.68 §11.3 "실제 최종 발송 경계에서 비허용 수신자 하드 차단" 요구를 이 가드(SSOT 1곳 + 경계 1·2 + 기동 가드 `REQUIRE_ALLOWLIST=1` / `SINGLE_ONLY`)가 충족하는지 판정해 주세요. 차분 `02-TG02-CODE-DIFF.patch`, 신규 시험 16/16, 새 API dist `612053b8…`로 확인합니다.
2. **B-0~B-3 단계 적격성**: B-0 무변경 사전검사·정본 회귀, B-1 최초 무발송 전환(B1-INC-01 소유권 fail-closed 차단 후 정정·B1-INC-02 DNS 허용 인실행 선택), B-2 시험 메시지 1건(HTTP 200) 후 즉시 `suppress=true` 복귀, B-3 `suppress_telegram=false` 전환·allowlist 가드 유지(MainPID `1336344`)가 승인 범위 내인지 판정해 주세요.
3. **B-2 시험 발송 증거의 충분성**: 앱이 `message_id` 숫자를 로그에 남기지 않아 산출물에 숫자가 없다(라우트 200·1,190ms·이벤트 불변·HK 수신 확인). 이 증거가 "정확히 1건 발송" 입증으로 충분한지, 보완이 필요하면 무엇인지 알려 주세요.
4. **현재 실가동 ON 상태의 판정**: 단독 수신 allowlist 유지 상태의 실가동(정책 false) 현재 상태를 수용/조건부 판정해 주세요. 잔여 리스크(Telegram IPv4 스냅샷, `weekdaysOnly=false`, suppression 기동 가드 env 0)의 비차단 분리 여부도 판정해 주세요. 첫 실발송 관찰(EXT-PA-02 영업일 신규 공시 처리)은 아직 미도래다.
5. **990건 재파싱 diff·회귀 의심 7건**: 운영 영향 0(판정 전환 0)을 확인하고, R-1~R-7(§7 표)을 **차단 사유로 볼지, 비차단 후속 백로그로 분리할지** 판정해 주세요. 재파싱·전수 처리(오프라인 경로 9,761건 + API 7,941건)는 아직 미실행이며 별도 승인 대상입니다.
6. **판정 범례**: 이 패키지는 PHASE-B 실행 증거의 게시이며, B-4 이후(영업일 실발송 관찰, PHASE-C 다중 수신·과거 억제분)는 별도 승인입니다.

## 표준 문구

"안전 경계 유지 + 비차단 분리 + 실가동 최단 경로"

"안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

```json
{"d03_only": true, "iaas_mixed": false, "approval_issued": false, "operationalCutoverReady": false, "phase_b_b0_b3_executed": true, "tg02_allowlist_guard_implemented": true, "tg02_allowlist_guard_deployed": true, "single_recipient_live_delivery_on": true, "test_message_sent_count": 1, "reparse_sample_diff_included": true, "reparse_regression_suspect_count": 7, "production_db_reparse_executed": false, "product_repo_push_authorized": false, "product_repo_push_performed": false, "public_audit_repo_publish_authorized": true, "sensitive_scan_verdict": "PASS_0_HITS"}
```
