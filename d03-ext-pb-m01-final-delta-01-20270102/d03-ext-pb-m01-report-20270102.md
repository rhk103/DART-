# 🛡️ D-03 v8.69 EXT-PB-M01 — 단독 수신 경계 fail-closed 표적 교정·검증 결과 (로컬 격리, 운영 변경 0)

- **작성 시각**: 2027-01-02 KST
- **승인 근거**: HK `#187481` ①번 — EXT-PB-M01 fail-closed 표적 교정·검증 (로컬 격리)
- **감사 근거**: `/workspace/downloads/d03-v869-phase-b-audit-reply-20270102.txt` §5~§6 (`EXT-PB-M01`, §6.3 최소 충분 교정·필수 표적 시험 `PB-G01~G06`), §7 (`EXT-PB-M02`)
- **작업장**: `/workspace/.tmp/d03-pb-m01-20270102/repo` (기준 `/workspace/.tmp/d03-parser-c1c3-20270102/repo` C-1~C-4 트리의 별도 복제본)
- **경계**: 운영 `dart2`·운영 DB·텔레그램 실제 API·`rhk103/dart`·`rhk103/DART-`·`/workspace/dart` 접촉 **0회**. 시험 실행 외부 네트워크 요청 **0회**. 원본 작업장(C-1~C-4 트리) 무수정. 하드코딩(특정 `chat_id`·회사명) **0건**. 게시 보류(로컬 저장만).

## 0. 결론

| 항목 | 결과 |
|---|---|
| `EXT-PB-M01` fail-closed 교정 | **구현 PASS** — 단독 수신 요구를 수신자 목록과 독립된 출처(신규 env·별도 정책 파일)에서 읽고, 활성이면 `모드 확인 → 목록 존재 → 정확히 1개 → 목적지 일치` 전부 성립할 때만 전송 |
| 무제한 폴백 제거 | **PASS** — 목록 env 미설정·빈 값·파싱 오류·모드 누락·복수 목록·정책 파일 손상 모두 기동 또는 발송에서 차단(전송 0건) |
| 최종 전송 지점 재검증 | **PASS** — `sendSingleTelegramChunk` 안에서 body 구성 전 1차 + 모의 전송자/`callTelegram` 직전 2차(목적지 일치 포함) |
| 별도 CLI fail-closed | **PASS** — `cli-collector.ts main()` 최상단 기동 가드 + `cli_direct` 경계 + 공통 `dispatchStoredDisclosure` + transport 경계 |
| 신규 표적 시험 `PB-G01~G06` | **7/7 PASS** (`PB-GUARD` + `PB-G01~G06`, rc 0) |
| 기존 TG-02 시험 | **16/16 PASS** (rc 0) |
| `d03-parser-c1c3-regression` | **18/18 PASS** (rc 0) |
| API 표적 스위트 전체 | **35파일 304/304 PASS** (rc 0) — 기존 34파일 297 + 신규 7 |
| `R17-G` 27파일 | **417/417 PASS** (rc 0) |
| `tsc` 3종 (libs·API·Admin) | **rc 0 / rc 0 / rc 0** (로그 0바이트) |
| API 클린 빌드 | **rc 0** · 198파일 · manifest SHA-256 `5e260840d7084e5ffc21a149e539bfe38fce321f9ce50681390a8070922d7ea2` (version `20270102-1703`, commit `d03-pbm01-r1`) |
| `EXT-PB-M02` 재발 방지 | **PASS** — 신규 시험 파일 맨 위 고정 전역 fetch 가드(외부 호스트 즉시 throw·카운트) + 자식 프로세스 preload 가드, 외부 요청 0회 |
| 민감정보 스캔 | **PASS_0_HITS** |

## 1. 변경 파일·차분

| 파일 | 차분 | 내용 |
|---|---|---|
| `artifacts/api-server/src/dart-bot/telegram.ts` | `+187 -16` | 단독 수신 정책 SSOT: 정책 출처 해석(`resolveTelegramSingleRecipientPolicy`)·정책 파일 판독·설정 오류 분류·`evaluateTelegramAllowlist` fail-closed 순서·`assertCutoverTelegramAllowlistConfigured` 확장·최종 전송 직전 재검증 |
| `artifacts/api-server/src/index.ts` | `+16 -8` | 기동 가드 조건을 `REQUIRE=1` 에서 `isTelegramSingleRecipientPolicyActive()`(어느 출처든 활성)로 확장, 정책 출처 로그 추가, 실패 시 `process.exit(1)` |
| `artifacts/api-server/src/dart-bot/cli-collector.ts` | `+18 -1` | `main()` 최상단에 CLI 기동 fail-closed 가드 추가(목록 환경 없는 별도 CLI 즉시 중지) |
| `artifacts/api-server/test/d03-ext-pb-m01-fail-closed.test.mjs` | `+833 -0` (신규) | `EXT-PB-M02` 전역 fetch 가드 + `PB-GUARD` + `PB-G01~G06` (7건) |

- 점검 후 **무수정** 확인: `service.ts`, `disclosure-dispatch.ts` — 아래 §2 참조(모든 경계가 `telegram.ts` SSOT 판정 함수를 그대로 통과하므로 판정 의미 변경이 자동 적용된다).
- 패치 diff: `/workspace/downloads/d03-ext-pb-m01-patch-20270102.diff` (`c73d5e63d8f5f5768ce790f647abcd7fb916c7d7723c40f6eca3676393ec5468`, 13 hunks, 1,291행) — 기준 트리에 `git apply --check` 통과.

### 1.1 메커니즘 요약

```text
단독 수신 요구 활성 (어느 출처든)
   ↓
정책 파싱 오류 없음 ─────────────── 실패 시 single_recipient_policy_config_error 차단
   ↓
SINGLE_ONLY 모드 확인 ───────────── 실패 시 single_only_mode_missing 차단
   ↓
필수 설정(목록 env) 존재 ────────── 실패 시 allowlist_not_configured 차단
   ↓
목록 비어 있지 않음 ─────────────── 실패 시 allowlist_empty 차단
   ↓
허용 수신자 정확히 1개 ──────────── 실패 시 single_only_violation 차단
   ↓
실제 발송 목적지 일치 ───────────── 실패 시 missing_chat_id / not_in_allowlist 차단
   ↓
전송 허용 (모의 전송자·callTelegram)
```

- **정책 판정은 캐시하지 않는다** — 매 판정마다 env·정책 파일을 다시 읽어 런타임 중 파일 삭제·변경도 즉시 반영한다(파일 삭제는 요구를 끄지 않고, env 로 경로를 명시한 경우 부재 자체를 오류로 차단).
- **감사 채팅 id 원문 비노출 유지** — 차단 로그·오류·판정 결과에는 기존처럼 sha256 앞 12자 지문과 개수·사유 코드만 남기고, 신규로 `policyActive`·`policySource`·`policyConfigError` 를 추가했다.
- **차단 사유 코드**: `allowlist_not_configured` · `single_only_mode_missing` · `single_recipient_policy_config_error` 신규, 기존 `not_in_allowlist` · `allowlist_empty` · `single_only_violation` · `missing_chat_id` 유지. DB 스킵 사유는 기존 `DELIVERY_BLOCKED_ALLOWLIST` 그대로다.

## 2. 경로별 점검 (요청 5파일 + 발송 싱크)

| 경로 | 위치(새 트리) | 보호 방식 | 결과 |
|---|---|---|---|
| `telegram.ts` 판정 SSOT | `resolveTelegramSingleRecipientPolicy` 272행, `evaluateTelegramAllowlist` 314행, `assertTelegramChatAllowed` 396행, `assertCutoverTelegramAllowlistConfigured` 407행 | 단독 요구 활성 시 fail-closed 순서 강제. 비활성 환경(정책 출처 자체가 없는 개발·레거시)에서만 기존 `not_configured` 허용 보존 | 수정 |
| `telegram.ts` 최종 전송 | `sendSingleTelegramChunk` 727행 — 741행 `assertTelegramChatAllowed(chatId, "telegram_chunk_transport")`, 763행 `assertTelegramChatAllowed(body.chat_id, "telegram_chunk_transport_final")` + `body.chat_id`·인자 일치 비교 | 모의 전송자·`callTelegram` 어느 쪽으로도 두 관문 뒤에만 도달. `api.telegram.org` fetch 는 `telegram.ts` 1곳뿐 | 수정 |
| `index.ts` 기동 | 478행 `if (isTelegramSingleRecipientPolicyActive())` → `assertCutoverTelegramAllowlistConfigured()` 실패 시 `process.exit(1)` | 정책 오류·목록 미설정·빈 목록·정확히 1개 아님 → 기동 중지. suppress 기동 가드와 독립 | 수정 |
| `cli-collector.ts` | 277행 `main()` 최상단 기동 가드, 228행 `assertTelegramChatAllowed(chatId, "cli_direct")` | 목록 env 없는 별도 CLI 는 정책 파일만으로 기동 즉시 중지(전송 0). 직접 발송·저장 공시 발송·수집 사이클은 각각 `cli_direct`·`dispatchStoredDisclosure`·`runDartCycle` 경계 + transport 경계를 다시 통과 | 수정 |
| `service.ts` | 1254 `tracked_message` · 1621~1631 `chunk_retry` · 3024~3026 `daily_digest` · 9404~9406 `dispatch_precheck` · 11504~11511 `cycle` · 2944/9713 `sendTelegramChunk` | 전부 `evaluateTelegramAllowlist`·`isChatIdAllowedByAllowlist`·`assertTelegramChatAllowed` SSOT 를 쓰므로 새 fail-closed 의미가 그대로 적용된다. 별도 우회 경로 없음(발송 진입 전수 grep 확인) | 무수정(점검 완료) |
| `disclosure-dispatch.ts` | `SKIP_REASON_DELIVERY_BLOCKED_ALLOWLIST`, `setTelegramDeliveryPolicy` | DB `suppress_telegram` 은 "발송 허용 여부" 계층이며 단독 수신 계약을 대체하지 못한다(`suppress=false` 여도 계약 위반 시 전송 0 — PB-G03·PB-G05·PB-G06 에서 확인) | 무수정(점검 완료) |
| 관리자 연결 테스트·인증코드(`routes/admin/operations.ts`·`lib/admin-auth.ts`) | `sendTelegramMessage` 경유 | `sendSingleTelegramChunk` 최종 관문을 그대로 통과 → 같은 차단 | 무수정(점검 완료) |

### 2.1 하위 호환 경계(기존 시험 보존)

- `TG02-1`(목록·정책 모두 미설정 → 기존 동작) · `TG02-2`(목록 2개, 정책 없음 → 목록 기준 허용) · `TG02-4`(SINGLE_ONLY+2개 → 차단, 기동 throw) · `TG02-5`(REQUIRE=1+1개+모드 없음 → 기동 가드 `{checked:true, allowlistSize:1, singleOnly:false}` 보존) 모두 **그대로 통과**했다.
- 단 `REQUIRE=1 + 모드 미확인 + 목록 2개 이상/0개` 는 이제 **기동 가드에서 throw**(PB-G02), `REQUIRE=1 + 모드 미확인 + 목록 1개` 는 기동은 구 계약대로 통과하되 **발송 판정에서 `single_only_mode_missing` 차단**(전송 0)이다.

## 3. 설정·파일 계약 (코드 기본값·env·파일·DB)

| 계층 | 이름 | 값/의미 |
|---|---|---|
| env (기존) | `DART_TELEGRAM_ALLOWED_CHAT_IDS` | 허용 chat_id 목록. 단독 수신 요구 활성 시 미설정=차단(fail-closed), 정확히 1개만 유효 |
| env (기존) | `DART_TELEGRAM_ALLOWLIST_MODE` | `SINGLE_ONLY` 만 유효. 그 외 비어 있지 않은 값은 `mode_invalid` 설정 오류로 차단 |
| env (기존) | `DART_CUTOVER_REQUIRE_ALLOWLIST` | `1`=단독 수신 요구 활성(기동 가드 포함), `0`=명시 해제, 그 외 비어 있지 않은 값은 `require_invalid` 오류로 차단 |
| env (신규) | `DART_TELEGRAM_SINGLE_RECIPIENT_POLICY` | `SINGLE_ONLY` — 목록 드롭인(예: `zz-b2-allowlist.conf`)과 **다른** 드롭인에 둘 수 있는 독립 정책 스위치. 그 외 값은 `policy_env_invalid` 차단 |
| env (신규) | `DART_TELEGRAM_SINGLE_RECIPIENT_POLICY_FILE` | 정책 파일 경로 재지정(선택). 경로를 명시했는데 파일이 없으면 `policy_file_invalid` 로 차단(정책 상실을 조용히 비활성으로 해석하지 않는다) |
| 파일 (신규, 코드 기본값) | `/etc/dart/telegram-single-recipient.policy` | 코멘트(`#`)·빈 줄 제거 후 정확히 `SINGLE_ONLY` 한 토큰. **파일 존재 자체가 단독 수신 요구 활성 표지**. 존재하나 비었거나 다른 토큰이거나 읽을 수 없으면 `policy_file_invalid` 로 전면 차단. 기본 경로 부재(ENOENT)면 이 출처는 비활성 |
| DB | `dart_delivery_policy.suppress_telegram` | "발송 허용 여부(suppress)" 계층. 단독 수신 계약은 이와 독립이며 `suppress=false` 여도 계약 위반 시 0건 전송 |

- **활성 판정은 OR**: 위 env·파일 중 하나라도 활성이면 단독 수신 요구가 활성이다. 대표 출처(`policySource`)는 파일 > 신규 env > 기존 MODE > REQUIRE 순으로 기록한다.
- **분리 취지**: 단독 수신 요구 자체가 수신자 목록 드롭인의 유실만으로 사라지지 않게 한다. 정책 파일은 systemd 서비스 환경변수가 전파되지 않는 **별도 CLI 프로세스에도 그대로 읽힌다**.
- **하드코딩 없음**: 특정 `chat_id`·회사명·접수번호는 코드·시험·산출물 어디에도 없다. 시험 상수는 전부 `pbm01-fixture-*` 가짜 값이다.

## 4. 필수 표적 시험 `PB-G01~G06` 결과

시험 파일: `artifacts/api-server/test/d03-ext-pb-m01-fail-closed.test.mjs` — **7/7 PASS**, rc 0, 외부 fetch 0회.

| ID | 사례 | 합격 기준 | 결과 | 검증한 반례 |
|---|---|---|---|---|
| PB-GUARD | 전역 fetch 가드 자체 검증 | 외부 호스트 요청 즉시 throw·카운트 | **PASS** | `api.telegram.org` 호출이 `EXT-PB-M02 fetch guard blocked outbound host: api.telegram.org` 로 throw, 외부 카운터 +1 확인 후 원복. 기본 정책 파일 경로 부재 확인 |
| PB-G01 | 목록 미설정·SINGLE_ONLY 유지 | 최종 전송 0 | **PASS** | ① MODE=SINGLE_ONLY 만 → `allowlist_not_configured`, 모의 전송자 0, 기동 `not set` throw ② 신규 env POLICY 만 → 동일 ③ 정책 파일만 → 동일 ④ MODE+빈 목록 → `allowlist_empty`, 0 |
| PB-G02 | REQUIRE=1·모드 없음·복수 목록 | 기동 또는 발송 차단 | **PASS** | ① REQUIRE=1+모드 없음+목록 2개 → 기동 throw `exactly 1`, 판정 `single_only_mode_missing`, 두 수신자 모두 0 ② 모드 오타 `SINGLE-ONLY` → `mode_invalid` 기동 throw·전송 0 ③ REQUIRE=1+모드 없음+목록 1개 → 기동 구 계약 보존하되 발송 `single_only_mode_missing` 차단 ④ +신규 POLICY env+목록 2개 → `single_only_violation`, throw, 0 ⑤ REQUIRE 값 오타 `yes` → `require_invalid` 0 |
| PB-G03 | 운영 allowlist 드롭인 누락 시뮬레이션 | 무제한 발송 불가(차단) | **PASS** | ① 목록·MODE·REQUIRE 전부 부재 + 정책 파일만 → `policySource=policy_file`, `allowlist_not_configured`, 기동 `not set` throw, 직접 전송 0 ② 같은 상태 DB `dispatchStoredDisclosure` → `blocked`·`chat_not_in_allowlist`·`queued`·시도 0 ③ 부분 유실(목록 2개만 남음)+정책 파일 → `single_only_violation` 0 ④ 정책 파일 빈 파일·모르는 토큰 → `policy_file_invalid` 0 ⑤ env 명시 경로 파일 부재 → `policy_file_invalid` 0 |
| PB-G04 | 별도 CLI 실행·목록 환경 없음 | 실제 전송 0 | **PASS** | ① 실제 `dist/dart-bot/cli-collector.mjs` 자식 프로세스(정책 파일만, 목록·MODE·REQUIRE env 없음, preload fetch 가드) → **rc 1**, `Telegram single-recipient guard blocked CLI startup (fail-closed)`·`DART_TELEGRAM_ALLOWED_CHAT_IDS is not set`, 전송 성공 로그 없음, 자식 fetch 시도 로그 파일 부재 ② `cli_direct` 경계 자식 스크립트 → `DELIVERY_BLOCKED_ALLOWLIST:...allowlist_not_configured`, rc 7, 0회 ③ 소스 계약: `main()` 최상단 가드가 `inputVal` 보다 먼저, `cli_direct` 가 `sendTrackedTelegramMessage` 보다 먼저 ④ dist 번들에 신규 env 문자열 포함 |
| PB-G05 | 단독 운영 중 허용 대상 임의 변경 | 승인되지 않은 목적지 전송 0 | **PASS** | ① 정상 단독 설정에서 목적지 변경 → `not_in_allowlist`, 직접 전송 0 ② DB 설정 `chat_id` 변경 → `dispatchStoredDisclosure` `blocked`·`chat_not_in_allowlist`, `assertDispatchable ok=false`, `queued`·시도 0 ③ 추적 발송 비허용 → 의도 행 저장 전 차단(청크 0행) ④ 재시도 조각 비허용 → `DELIVERY_BLOCKED_ALLOWLIST`, 청크 `failed` 유지·`attempts` 원복·0 ⑤ 목록에 비허용 대상 추가(복수 확장) → 두 수신자 모두 `single_only_violation` 0 |
| PB-G06 | 기존 정상 단독 설정 | 정상 1인 전송 유지 (mock) | **PASS** | ① 목록 1개+MODE=SINGLE_ONLY+REQUIRE=1+정책 파일 → 기동 `{checked:true, allowlistSize:1, singleOnly:true}`, 허용 수신자 `allowed`, 두 번째 수신자 차단, `sendTelegramMessage` 1회+`sendTelegramChunk` 1회=모의 2회 ② 같은 설정 DB `dispatchStoredDisclosure` → `outcome=sent`, 모의 1회 ③ 구 방식(정책 파일 없이 MODE+REQUIRE+목록 1개) → 정상 전송 유지 ④ 소스 계약: `api.telegram.org` 호출 지점 `telegram.ts` 1곳, transport 1차(741행)·최종(763행) 재검증 |

## 5. 회귀 게이트·새 API dist

| 게이트 | 결과 | 로그 |
|---|---|---|
| 신규 `d03-ext-pb-m01-fail-closed` | **7/7** rc 0 | `logs/single-d03-ext-pb-m01-fail-closed.json` |
| 기존 `d03-pcs-tg02-allowlist-guard` | **16/16** rc 0 | `logs/single-d03-pcs-tg02-allowlist-guard.json` |
| 기존 `d03-parser-c1c3-regression` | **18/18** rc 0 | `logs/single-d03-parser-c1c3-regression.json` |
| API 표적 스위트 전체 (35파일) | **304/304** rc 0 | `logs/final-api.json` |
| `R17-G` 지정 27파일 | **417/417** rc 0 | `logs/final-r17.json` |
| `tsc` libs / API / Admin | **rc 0 / rc 0 / rc 0** (로그 0바이트) | `logs/tsc-libs.log`, `logs/tsc-api.log`, `logs/tsc-admin.log` |
| API 클린 빌드 | **rc 0** · 198파일 | `logs/api-build-final.log` |

- **새 API dist manifest SHA-256**: `5e260840d7084e5ffc21a149e539bfe38fce321f9ce50681390a8070922d7ea2`
  - 빌드 스탬프: `version=20270102-1703 commit=d03-pbm01-r1 buildTime=2027-01-02T17:03:37+09:00` (`GIT_COMMIT=d03-pbm01-r1 node ./build.mjs`, rc 0)
  - 기준 C-1~C-4 manifest `6800518406e78f42e8d3851a214458561304853c1907dfa5f9f63fe0a0a05b18` (재계산 불변 확인) · 운영 TG-02 manifest `612053b8bbd2cd7718d3931e3d6bbaa82945ce7c8051e16b9728d40c332dc05d` 와 구분
  - manifest 알고리즘: 정렬된 `rel:size:sha256` 줄을 sha256(`scripts/dist-manifest.mjs`). `dist/routes/health.mjs` 에 빌드 시각(version) 문자열이 박혀 같은 소스라도 빌드 시각이 바뀌면 해시가 달라진다 — 위 해시는 `20270102-1703` 빌드 식별자다.
- 참고: C-1~C-4 트리의 원본 소스 575파일 sha256 은 작업 전후 동일하고, 원본 dist manifest 도 `68005184…` 그대로다.

## 6. 외부 요청 0회 증빙 (`EXT-PB-M02` 재발 방지)

1. **신규 시험 파일 맨 위 고정 전역 fetch 가드** — `globalThis.fetch` 를 덮어써 외부 호스트(루프백 외 전부, `api.telegram.org` 포함) 요청 시 `blockedExternalFetchAttempts` 증가 후 즉시 throw. 모든 fetch 호출은 `blockedAnyFetchAttempts` 로 집계. `PB-G01~G06` 각 시험 말미에 두 카운터 **0** 단언(7/7 PASS). `PB-GUARD` 자체 시험만 자기 카운터를 원복한다.
2. **PB-G04 자식 프로세스** — 실제 CLI 번들·`cli_direct` 경계 모두 `--import` preload 전역 fetch 가드로 실행. fetch 가드가 불리면 남기는 로그 파일이 **생성되지 않음**을 단언(외부 요청 0회).
3. **기존 TG-02 시험** — 기존 `networkFetchAttempts` 가드 0 단언 유지(16/16 PASS).
4. **시험 러너** — `scripts/run-tests.mjs` 가 시험 env 에서 `DART_TELEGRAM_ALLOWED_CHAT_IDS`·`DART_TELEGRAM_ALLOWLIST_MODE`·`DART_CUTOVER_REQUIRE_ALLOWLIST`·`DART_TELEGRAM_TRANSPORT`·`DART_TELEGRAM_SINGLE_RECIPIENT_POLICY`·`DART_TELEGRAM_SINGLE_RECIPIENT_POLICY_FILE` 를 모두 제거한 뒤 실행. 시험은 임시 폐기 PostgreSQL 클러스터(회차별 신규)만 쓰고 종료 시 폐기(`disposed=true`).
5. 운영·외부 서비스 호출 없음: OpenDART·운영 DB·운영 서버·GitHub 게시 0회.

## 7. 운영 배포 절차 (별도 HK 승인 후 — 이번 작업에서는 미실행)

> 이번 작업은 로컬 격리 교정·검증만 수행했고 운영 호스트·운영 DB·운영 배포는 건드리지 않았다. 아래는 승인 시의 최소 절차다.

1. **정책 파일 선설치**: 운영 호스트에 `/etc/dart/telegram-single-recipient.policy` 생성, 내용 `SINGLE_ONLY` 한 줄(`root:root`, `0600` 권장, `0644` 허용). 구 빌드는 이 파일을 읽지 않으므로 **배포 전에 만들어도 무해**하다.
   - 이 파일은 기존 `zz-b2-allowlist.conf` 와 **별도**다. 목록 드롭인이 통째로 사라져도 이 파일이 단독 수신 요구를 유지한다.
   - 신규 코드는 이 파일이 있으면 시작 시 `assertCutoverTelegramAllowlistConfigured()` 를 실행하므로, 목록 드롭인이 사라진 상태로 재기동하면 `exit 1`(fail-closed)로 멈춘다.
2. **(권장) 별도 드롭인 이중화**: `zz-b2-allowlist.conf` 와 다른 이름(예: `zz-b3-single-recipient-policy.conf`)으로 `Environment="DART_TELEGRAM_SINGLE_RECIPIENT_POLICY=SINGLE_ONLY"` 를 추가할 수 있다. 파일·드롭인 중 하나만 남아도 요구가 유지된다.
3. **신규 빌드 배포·재기동**: 새 API dist manifest `5e260840…`(build `20270102-1703` / `d03-pbm01-r1`) 적용 후 재기동. 기동 로그 `Limited cutover startup: Telegram single-recipient allowlist verified` 에서 `policySource=policy_file`(또는 `env_policy`)·`policyFilePresent=true`·`allowlistSize=1`·`singleOnly=true` 확인.
4. **기존 설정 유지**: `zz-b2-allowlist.conf`(단일 목록 1개·`SINGLE_ONLY`·`REQUIRE_ALLOWLIST=1`)는 변경·삭제하지 않는다. `suppress_telegram=false` 유지.
5. **별도 CLI 점검**: systemd env 없이 `cli-collector` 를 실행하는 경로(수동·cron 등)도 정책 파일을 읽어 동일 계약으로 기동·발송이 차단되는지 확인(목록 env 미전파 시 기동 즉시 `exit 1`).

- 배포 후에도 `EXT-PB-M02` 정신에 따라 시험 환경 네트워크 차단을 유지하고, 추가 시험 실발송은 하지 않는다.

## 8. 산출물·로그·증빙 경로

- `/workspace/downloads/d03-ext-pb-m01-patch-20270102.diff` — sha256 `c73d5e63d8f5f5768ce790f647abcd7fb916c7d7723c40f6eca3676393ec5468`
- `/workspace/downloads/d03-ext-pb-m01-report-20270102.md` — 이 문서
- `/workspace/downloads/d03-ext-pb-m01-result-20270102.json`
- 작업장: `/workspace/.tmp/d03-pb-m01-20270102/repo` (새 dist manifest: `data/dist-manifest-after.json`)
- 로그: `/workspace/.tmp/d03-pb-m01-20270102/logs/` — `final-api.json`(304), `final-r17.json`(417), `single-d03-pcs-tg02-allowlist-guard.json`(16), `single-d03-parser-c1c3-regression.json`(18), `single-d03-ext-pb-m01-fail-closed.json`(7), `tsc-*.log`, `api-build-final.log`
- 스캔 증빙: `/workspace/.tmp/d03-pb-m01-20270102/data/sensitive-scan.json`, `data/PASS_0_HITS.txt`

## 9. 잔여 위험·미완 항목

| 항목 | 상태 | 처리/비고 |
|---|---|---|
| 운영 호스트 정책 파일 미설치 | **승인 대기** | 운영 배포는 이번 범위 밖. §7 순서(정책 파일 선설치 → 배포) 준수 필요. 배포 전까지는 기존 `zz-b2-allowlist.conf` 유지가 필수 |
| `REQUIRE=1` + `SINGLE_ONLY` 미확인 + 목록 1개 | 종결 | 기동 가드는 기존 `TG02-5` 회귀 계약을 보존하되 발송 판정이 `single_only_mode_missing` 으로 차단(전송 0건) |
| 허용 목록 env 자체를 다른 단일 값으로 바꾸는 행위 | 범위 밖 | 감사 §6.3 최소 계약은 "허용 목록 정확히 1개 + 발송 목적지 일치". `PB-G05` 는 목적지 변경·목록 복수 확장을 검증했고, env·정책 파일 접근 권한은 운영 통제 영역이다 |
| `EXT-PB-M02` 과거 1회 이력 | 보존 | 중간 시험의 가짜 토큰 외부 요청 401 1회 이력은 삭제하지 않고, 최종 시험 외부 0회와 구분 유지 |

