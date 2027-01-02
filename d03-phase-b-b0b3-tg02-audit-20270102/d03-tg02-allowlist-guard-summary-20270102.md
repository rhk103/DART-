# 🛡️ D-03 TG-02 단일 수신 allowlist 최종 발송 경계 가드 — 구현·검증 결과 (로컬 격리, 운영 변경 0)

- **작성 시각**: 2027-01-02T02:45:00Z (KST 11:45)
- **승인 근거**: HK `#186912` — "`3은 바로 하자`" (`B-2` 시험 발송 1건 → `B-3` 단독 수신 ON 준비)
- **감사 근거**: `v8.68 §11.3 TG-02` (실제 최종 발송 경계에서 비허용 수신자 하드 차단)
- **경계**: 운영 VM 변경·재기동 **0** · Telegram 실발송 **0** · `rhk103/dart`·`rhk103/DART-` 푸시 **0** · `/workspace/dart`·정본 후보(`d03-candidate-dist-ready`) 무수정

## 0. 결론

| 항목 | 결과 |
|---|---|
| allowlist SSOT 가드 (`isChatIdAllowedByAllowlist`·`assertTelegramChatAllowed`) | **구현 PASS** — `telegram.ts` 실제 전송 직전 1곳 + 사이클·재시도·추적·다이제스트·CLI 경계 |
| 최종 발송 경계 1 (수집 사이클 `service.ts:11501~`) | **PASS** — 비허용 chat_id → `chatId=null` 하드 차단, 감사 로그, DB `skip_reason/event = DELIVERY_BLOCKED_ALLOWLIST` |
| 최종 발송 경계 2 (재시도 `retryTelegramChunk`, `service.ts:1619~`) | **PASS** — 조각 기록 `chat_id`를 `isChatIdAllowedByAllowlist`로 검증, 차단 시 선점 원복·`failed` 유지·전송 0회 |
| 기동 가드 `DART_CUTOVER_REQUIRE_ALLOWLIST=1` | **PASS** — 미설정/빈 목록/0개 또는 `SINGLE_ONLY`에서 ≠1 → `CutoverTelegramAllowlistError` → `index.ts`가 `exit 1`(fail-closed) |
| 기존 `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` 동작 | **100% 보존** — 독립 실행, `suppress_telegram=true`가 allowlist보다 먼저 차단(시험 TG02-15) |
| 신규 시험 | **16/16 PASS** (`d03-pcs-tg02-allowlist-guard.test.mjs`) |
| 핵심 회귀 | **PCS-B01(E01~E08) 8/8 · PCS-OP01 2/2 · track-c 7/7** · API 표적 33파일 **279/279** · R17-G 지정 27파일 **417/417** |
| 타입체크 | libs `rc=0` · API `rc=0` · Admin `rc=0` |
| 새 API dist | **198파일 · manifest `612053b8bbd2cd7718d3931e3d6bbaa82945ce7c8051e16b9728d40c332dc05d`** (구 정본 `85e149e9…`와 구분) |

## 1. 수정 파일·차분 요약

| 파일 | 차분 | 내용 |
|---|---|---|
| `artifacts/api-server/src/dart-bot/telegram.ts` | `+158 -0` | allowlist SSOT 일체: 환경변수 파싱·판정·차단 오류(`DELIVERY_BLOCKED_ALLOWLIST`)·감사 로그·기동 전 단언. `sendSingleTelegramChunk`에서 **모의 전송자·`fetch` 직전** `assertTelegramChatAllowed(chatId, "telegram_chunk_transport")` |
| `artifacts/api-server/src/dart-bot/service.ts` | `+49 -3` | **경계 1**(`runDartCycle`, ~11501): `resolvedChatId` 해석 후 판정 → 차단 시 `chatId=null`·감사 로그·스킵 사유(`SKIP_REASON_DELIVERY_BLOCKED_ALLOWLIST`) 이벤트/상태 2곳. **경계 2**(`retryTelegramChunk`, ~1619): `destination` 검증 → `releaseClaim()` 후 차단. 사전 차단: `sendTrackedTelegramMessage`(의도 행 저장 전)·`assertDispatchable`(`chat_not_in_allowlist`)·`sendDailyDisclosureSummary`(`blocked-allowlist`) |
| `artifacts/api-server/src/dart-bot/disclosure-dispatch.ts` | `+5 -0` | `SKIP_REASON_DELIVERY_BLOCKED_ALLOWLIST = "DELIVERY_BLOCKED_ALLOWLIST"` 상수 |
| `artifacts/api-server/src/dart-bot/cli-collector.ts` | `+3 -0` | CLI 직접 발송 진입 `assertTelegramChatAllowed(chatId, "cli_direct")` |
| `artifacts/api-server/src/index.ts` | `+18 -0` | 기동 가드: `DART_CUTOVER_REQUIRE_ALLOWLIST=1` → `assertCutoverTelegramAllowlistConfigured()` 통과 로그 또는 `process.exit(1)` |
| `artifacts/api-server/test/d03-pcs-tg02-allowlist-guard.test.mjs` | `+566 -0` (신규) | TG-02 시험 16건 |

### 형제 발송 경로 전수 grep 결과
- `api.telegram.org` 호출은 **`artifacts/api-server/src/dart-bot/telegram.ts`의 `callTelegram` 1곳뿐**.
- `sendDocument`·`sendPhoto`·`sendMediaGroup` **0건**. `callTelegram` 호출자: `sendSingleTelegramChunk→sendMessage`(발송), `getTelegramUpdates→getUpdates`(폴링·발송 아님).
- 모든 발송 진입(`sendTelegramMessage`·`sendTelegramChunk`·`sendTrackedTelegramMessage`·누락 조각 복구·재시도·다이제스트·관리자 인증코드·관리자 테스트·CLI)이 `sendSingleTelegramChunk`를 지나며 그 직전 SSOT 가드가 걸림. `settings-store.ts`는 API 호출 없음(환경 chat_id 복사만).
- 실제 `chat_id` 값은 코드·로그·오류·결과물 어디에도 기재하지 않음(로그는 sha256 앞 12자 지문·목록 개수만).

## 2. 환경변수 계약

| 변수 | 의미 |
|---|---|
| `DART_TELEGRAM_ALLOWED_CHAT_IDS` | 콤마 구분 chat_id 집합(trim·빈 항목 제거). **정의돼 있으면** 그 집합 밖 발송 하드 차단(빈 값이면 전면 차단= fail-closed). **미정의**면 기존 동작 유지 |
| `DART_TELEGRAM_ALLOWLIST_MODE=SINGLE_ONLY` | 목록이 정확히 1개일 때만 유효. 0개·2개 이상은 전면 차단 + 기동 가드 위반 |
| `DART_CUTOVER_REQUIRE_ALLOWLIST=1` | 기동 시 허용 목록 미설정/0개/SINGLE_ONLY 위반이면 `exit 1` |

## 3. 새 API dist (구 정본과 구분)

- 경로: `/workspace/.tmp/d03-b23-allowlist-20270102/repo/artifacts/api-server/dist` (**198파일**)
- **manifest SHA-256 `612053b8bbd2cd7718d3931e3d6bbaa82945ce7c8051e16b9728d40c332dc05d`** ← 신규
- 구 정본 manifest `85e149e91e649556bb8ff935a83e50b7084dd2122db662dfbe11527678200e2d` (재확인 결과 불변)
- 빌드 스탬프: `version=20270102-1131 commit=d03-tg02-r1 buildTime=2027-01-02T11:31:51+09:00` (`GIT_COMMIT=d03-tg02-r1 node ./build.mjs`, rc=0)
- 가드 문자열 분포: `DART_TELEGRAM_ALLOWED_CHAT_IDS` 12파일 · `DART_CUTOVER_REQUIRE_ALLOWLIST` 8 · `DELIVERY_BLOCKED_ALLOWLIST` 21 · `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM` 22(기존 보존)
- Admin dist·Track C 마이그레이션은 변경 없음(재빌드 안 함).

## 4. 시험 결과

| 시험 | 건수 | 통과 | 실패 |
|---|---:|---:|---:|
| **신규 `d03-pcs-tg02-allowlist-guard`** | 16 | **16** | 0 |
| PCS-E01~E08 (`d03-pcs-b01-event-binding`) | 8 | 8 | 0 |
| PCS-OP01 (`d03-pcs-op01-suppression-default`) | 2 | 2 | 0 |
| `track-c-idempotency` | 7 | 7 | 0 |
| API 표적 33파일(B-0 32 + 신규) | 279 | **279** | 0 |
| R17-G 지정 27파일 | 417 | **417** | 0 |

- 격리: 회차별 임시 PostgreSQL 18.7 클러스터(루프백 자유 포트·신규 디렉터리·회차 롤), 시험 후 폐기(`disposed=True`). 외부 Telegram 호출은 시험 프로세스에서 fail-fast fetch 가드로 0회 보장.
- **정직 기록**: 중간 시험 1회(TG02-12 모의 전송자 배선 수정 전)에서 서비스 번들 자체 전송자로 더미 토큰(`999999999:…not-real`)이 `api.telegram.org`에 1회 요청되어 Telegram이 `401 Unauthorized`로 거부 — **메시지 전달 0건, 실제 chat_id 무관**. 배선 수정 후 최종 시험은 외부 요청 0회.

## 5. B-2 실행 준비 명령/순서 (초안 — 이번 작업에서 미실행, 실제 값 없이 키 이름만)

> 실제 `chat_id` 값은 실행 시점에 VM 안에서만 읽어 환경변수로 주입한다. 셸 `set -x` 금지, 값 `echo`/로그/증거 기록 금지, 드롭인은 `0600`.

1. **사전검사(읽기 전용)**: 서비스·현재 릴리스·드롭인 SHA·백업 경과·디스크·`dart_delivery_policy`·설정 수신자 **개수 == 1** 확인(값 미출력). 설명 불가 변경이면 중단.
2. **통제된 정지** (`systemctl stop dart-monitor`) → `inactive`·MainPID 0·리스너 0·자동재기동 없음 확인.
3. **최신 `pg_dump` 백업** + `gzip -t` + SHA-256 기록. 기존 릴리스·드롭인 보존.
4. **새 릴리스 배포**: 신규 API dist(`612053b8…`, 198파일)를 새 릴리스 디렉터리로 전개 → **current 전환 전 VM에서 manifest 재확인** → 심볼릭 전환. (Admin dist는 B-1과 동일.)
5. **allowlist 드롭인** `/etc/systemd/system/dart-monitor.service.d/zz-b2-allowlist.conf` (`0600`):
   - `Environment="DART_TELEGRAM_ALLOWED_CHAT_IDS=<HK 본인 chat_id 1개, 호스트에서 psql -tA로 읽은 값>"` — 키/개수만 검증, 전체 Environment 덤프는 증거에 남기지 않음
   - `Environment="DART_TELEGRAM_ALLOWLIST_MODE=SINGLE_ONLY"`
   - `Environment="DART_CUTOVER_REQUIRE_ALLOWLIST=1"`
6. **이그레스 허용에 Telegram API IPv4 추가**(실행 시점 해석) — 나머지는 `IPAddressDeny=any` 유지.
7. **1차 기동(정책 true 유지)**: `daemon-reload` → `start`. 통과 기준: `active`, `healthz 200`, 저널에 **`Limited cutover startup: Telegram suppression verified (suppress_telegram=true)` 와 `Limited cutover startup: Telegram chat allowlist verified` 둘 다** 출력. 하나라도 없거나 exit 1이면 즉시 중지·이전 릴리스 복귀·보고.
8. **전환 전 가드 확인**: 위 로그에서 `allowlistSize=1·singleOnly=true` 확인(값 미출력).
9. **`suppress_telegram=false` 전환 준비**: 저널에 suppression 가드가 남는 재기동 사고를 막기 위해 `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=0`(또는 키 제거) 드롭인 갱신 + `daemon-reload`(이 시점엔 재기동 안 함).
10. **B-2 시험 발송 1건**: `UPDATE public.dart_delivery_policy SET suppress_telegram=false, updated_at=now() WHERE id=1`(소유자 `dart_app` 확인) → 관리자 `POST /admin/telegram/test`(또는 승인된 `/test` 1회)로 **정확히 1건** 발송. 발송 대상은 반드시 유일 허용 chat_id. 저널에 allowlist 차단 로그 0건, 발송 +1건 확인. 차단 로그가 보이거나 실패하면 즉시 `suppress_telegram=true` 복귀·중지.
11. **후확인**: 서비스 정상·healthz 200·정책 false·청크/전달 증거 불변(시험 1건 외 신규 0)·`delivery_unknown`/`failed` 급증 0.
12. **B-3(단독 수신 ON 유지)**: 정책 false 유지, suppression 가드 env는 0 유지, `DART_CUTOVER_REQUIRE_ALLOWLIST=1`+`SINGLE_ONLY`+단일 chat_id만 유지. 재기동 시 allowlist 가드 통과 로그 확인.
13. **롤백**: `systemctl stop` → 정책 `suppress_telegram=true` → 이전 릴리스·드롭인 복원 → `daemon-reload` → 이그레스 차단 유지·보고. 파괴적 DDL 롤백 금지.

## 6. 산출물

- 결과 JSON: `downloads/d03-tg02-allowlist-guard-result-20270102.json`
- 요약: `downloads/d03-tg02-allowlist-guard-summary-20270102.md`
- 민감정보 스캔: `downloads/d03-tg02-allowlist-guard-sensitive-scan-20270102.json` · `downloads/d03-tg02-allowlist-guard-PASS_0_HITS.txt`
- 작업장(보존): `/workspace/.tmp/d03-b23-allowlist-20270102/repo` (새 dist 포함) · 로그 `/workspace/.tmp/d03-b23-allowlist-20270102/logs`
