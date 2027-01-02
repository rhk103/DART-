# 📲 D-03 PHASE-B B-2 — 가드 배포 + 단일 수신 allowlist + 시험 메시지 1건 실발송 (완료)

- **실행 시각**: 2027-01-02T02:47Z ~ 02:57Z (KST 11:47 ~ 11:57)
- **승인 근거**: HK `#186982` — **`① B-2 실행 — 가드 배포 + allowlist 적용 + 시험 메시지 1건 실발송 (추천)`**
- **감사 기준**: v8.68 §11.3 TG-02 (최종 발송 경계 단일 수신 allowlist 하드 차단)
- **결론**: **B-2 전체 단계 PASS** — 새 API dist(`612053b8…`) 운영 배포, `SINGLE_ONLY` 단일 수신 allowlist 기동 가드·전송 경계 가드 적용, **시험 메시지 정확히 1건 실발송(관리자 테스트 라우트 HTTP 200)**, 발송 직후 **`suppress_telegram=true` 안전 복귀 완료**. **B-3(단독 수신 ON 유지)은 미진입**(별도 승인 대기), 진입 준비는 완료.

## 0. 한눈에 보는 결과

| 항목 | 결과 |
|---|---|
| 사전검사(읽기 전용, 02:47:27Z) | **PASS** — active/running `75b90adb`, healthz 200, `suppress=true`, 드롭인 5종 SHA 일치, 수신자 합집합 **1명**, 대기 Telegram update 0 |
| 통제된 정지 | **PASS** — inactive/dead·MainPID 0·리스너 0·12초 후 재기동 0 |
| 백업 | **PASS** — `dart-20270102T025204Z-b2-precutover.sql.gz` 80,304,005B · gzip OK · sha256 `d93f09ec…88b` · COPY 55테이블 · 기존 드롭인 5종 원본 보존 |
| 새 릴리스 배포 | **PASS** — `/opt/dart-monitor/releases/75b90adb-tg02-allowlist-20270102` (306파일) · **전환 전 VM 재확인** API `612053b8…`(198) · Admin `e4163111…`(104) · mig `24cd9e94…` · build stamp `20270102-1131/d03-tg02-r1` → 원자 전환 rc 0 → 전환 후 재확인 PASS (`75b90adb` 원본 보존) |
| allowlist 드롭인 | **PASS** — `zz-b2-allowlist.conf` **mode 600 root:root 344B** · 키 3종(`DART_TELEGRAM_ALLOWED_CHAT_IDS`(1개)·`DART_TELEGRAM_ALLOWLIST_MODE=SINGLE_ONLY`·`DART_CUTOVER_REQUIRE_ALLOWLIST=1`) · DB 합집합 1건과 일치 |
| 이그레스 허용 추가 | **PASS** — 실행 시점 `api.telegram.org` IPv4 **1개 /32** 추가(허용 토큰 4→5, 유효 항목 5→6, 집합 sha16 `3c089157…`→`97f6c663dcb07f52`) · `IPAddressDeny` `IPv6 전체(::/0)+IPv4 전체(/0)` 유지 |
| 이그레스 실측 검증 v3 | **PASS** — 동일 유효정책 프로브 유닛: DART 2개 36/38ms OK · **Telegram 238ms OK** · 비승인 IPv4 2개 EAGAIN 4,004/4,003ms 차단 · IPv6 ENETUNREACH · 루프백 healthz 200 |
| 1차 기동(정책 true 유지) | **PASS** — `active/running` MainPID **1329901** · NRestarts 0 · healthz 200 `20270102-1131 / d03-tg02-r1` · **두 가드 로그 모두 1회** · 차단·blocked 0 |
| 시험 메시지 1건 실발송 | **PASS** — `POST /api/admin/telegram/test` **HTTP 200** `{"message":"텔레그램 테스트 메시지를 전송했습니다."}` 1,190ms · allowlist 차단 로그 0 · 실패 이벤트 0 |
| 안전 복귀 | **PASS** — `suppress_telegram=true` (02:56:24 UTC) · `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` 유지 |
| 사후 확인 | **PASS** — healthz 200 · active/running · `chunks` **2762/3416/2790 불변** · disclosures 17,702 · events 47,965 불변 · 관리자 무인증 401 · SPA 200 |
| 민감정보 스캔 | **PASS_0_HITS** (산출물 0건, VM 내 chat_id·봇토큰·세션시크릿 원문 대조 포함) |

## 1. 단계별 실측 (B-2 승인 범위 준수)

### 1) 사전검사 (02:47:27Z)
- `dart-monitor.service`: active/running/enabled · MainPID 1313423 · ExecMainStart 2027-01-02 02:07:07 GMT · NRestarts 0 · Restart=always · WorkingDirectory `/opt/dart-monitor/current`
- healthz 200: `{"status":"ok","version":"20270102-0103","commit":"75b90adb","buildTime":"2027-01-02T01:03:33+09:00"}`
- 드롭인 SHA: `10-postgres` 831af6f7… · `ipv4` a2968a75… · `power-map` 728014dd… · `zz-b1-cutover-guard` ab23691d… · `zz-b1-egress-deny` f2c93e58… / 유닛 96c9017e…
- 정책: `dart_delivery_policy id=1 suppress=true` (owner `dart_app`), 갱신 2027-01-02 01:59:55
- **수신자 합집합 = 1** (`dart_bot_settings.chat_id` ∪ `owner_chat_id` ∪ `dart_auth_codes.chat_id`) · 지문 `fp12=11f66e171d7c` · `settings.chat_id == union` true · `dart_auth_codes` 고유 chat 1 · chunks 내 chat_id 값 0(전부 NULL)
- 실행 중 환경: `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1`, allowlist 관련 3변수 모두 부재(직전 릴리스)
- Telegram `getWebhookInfo`: `pending_update_count=0` (B-1 기간 미수신 update 없음)
- 기준값: tables 55 · disclosures 17,702(`quarantined:17,sent:2013,skipped:15672`) · chunks 2,762 / max id 3,416 / attempts 합 2,790(`resolved:51,sent:2711`) · digest `preview:2,sent:62` · recovery `exhausted:312,recovered:185` · collection_runs 9,963 · poll incidents 1,343 / max id 1,364 · events 47,965 · admin_sessions 76(활성 0) · 백업 9개 · 디스크 65% 여유 11.36GB · d03 잔존 0

### 2) 통제된 정지 (02:51:37Z)
- 전제 재확인 후 `systemctl stop` rc 0 → inactive/dead · MainPID 0 · 리스너 3000 0 · 관련 node 프로세스 0 · **12초 후에도 재기동 없음**(inactive/dead, NRestarts 0)

### 3) 최신 백업 + 증거 보존 (02:52:04Z~02:52:40Z)
- `pg_dump -Fp --no-owner --no-privileges dart | gzip -9` rc 0 → `/opt/dart-monitor/backups/dart-20270102T025204Z-b2-precutover.sql.gz` **80,304,005B** · `gzip -t` OK · **sha256 `d93f09ecb297ba978ddd4c810bc1215df6bc5bd5c08393e31668111fd7deb88b`** · COPY 테이블 55개(policy·disclosures·chunks 포함) · 백업 총 10개
- 기존 유닛·드롭인 5종 원본을 VM 증거 디렉터리 `$HOME/d03-b2-evidence-20270102T025204Z`(0700)에 보존 · 구 릴리스 `75b90adb…`는 releases에 그대로 보존

### 4) 새 릴리스 배포 (02:53:40Z~02:53:42Z)
- 로컬 릴리스 트리: B-1 릴리스 트리에 **API dist만 TG-02 allowlist 빌드(`612053b8…`, 198파일, stamp `20270102-1131 / d03-tg02-r1 / 2027-01-02T11:31:51+09:00`)** 로 교체. Admin dist `e4163111…`(104)·Track C 마이그레이션 `24cd9e94…` 무변경.
- tar.gz sha256 `e530d946…103`(49,783,230B) VM 전송 후 VM에서 해시 일치 확인 → `/opt/dart-monitor/releases/75b90adb-tg02-allowlist-20270102` 전개(**306파일, 246,062,730B**)
- **전환 전 VM 재확인**: API `612053b8…` **198파일 OK** · Admin `e4163111…` 104 OK · migration `24cd9e94…` OK · build stamp 일치 · 가드 문자열 파일 수(dist 전체) 12/12/8/21/22 · 구 릴리스 `85e149e9…` 불변
- `current` 원자 전환 rc 0 → **전환 후 current 경유 재확인 PASS** → 스테이징 tar 삭제

### 5) `zz-b2-allowlist.conf` 작성 (02:53:57Z)
- 경로: `/etc/systemd/system/dart-monitor.service.d/zz-b2-allowlist.conf` · **mode 600 · root:root · 344B**
- 내용 키 3종:
  - `Environment="DART_TELEGRAM_ALLOWED_CHAT_IDS=<VM psql에서 읽은 단일 값>"`
  - `Environment="DART_TELEGRAM_ALLOWLIST_MODE=SINGLE_ONLY"`
  - `Environment="DART_CUTOVER_REQUIRE_ALLOWLIST=1"`
- 값은 VM 내부에서 `dart_bot_settings.chat_id` == 합집합(1건) 검증 후 직접 파일에 기록 — **stdout·저널·JSON·산출물 어디에도 원문 미출력**(지문 `fp12=11f66e171d7c`만 기록). 드롭인 파일 SHA는 chat_id 저엔트로피 대입 추론 여지를 피하기 위해 산출물에 기재하지 않음.

### 6) 이그레스 허용 추가 (02:54:13Z)
- 실행 시점 `api.telegram.org` IPv4 **1개** 해석(집합 sha16 `67882a90a88e49d8`) → `zz-b1-egress-deny.conf`의 `IPAddressAllow`에 `/32` 1개 추가
  - 허용 토큰 4→5 · 설정 집합 sha16 `99baebb337c5f3b4`→`2124f8bb3823050f` · 드롭인 sha `f2c93e58…`→`6cbb8f07…`
- `daemon-reload` rc 0 → 유효 정책: `IPAddressDeny` IPv6 전체(::/0)+IPv4 전체(/0) 유지 · `IPAddressAllow` **유효 6항목**(루프백 2 + DART IPv4 2 + DNS 1 + **Telegram IPv4 1**), 집합 sha16 **`97f6c663dcb07f52`** · system.slice 규칙 0

### 6b) 이그레스 실측 검증 v3 (02:55:48Z~02:55:58Z) — PASS
- 방법: 같은 시각 (a) 정책 없는 대조군 vs (b) 운영과 **동일한 유효 IP 정책**의 일시 프로브 유닛(`systemd-run --wait --collect`, 종료 후 잔존 0)
- 제한 유닛: DART-1 36ms OK · DART-2 38ms OK · **Telegram 238ms OK** · 비승인 IPv4-1 EAGAIN 4,004ms · IPv4-2 EAGAIN 4,003ms · IPv6 ENETUNREACH · 루프백 healthz 200(새 빌드 확인)
- 대조군: DART·Telegram·비승인 IPv4 모두 OK, IPv6 ENETUNREACH → 정책이 Telegram만 새로 열고 비승인 외부는 그대로 차단함을 확인

### 7) 1차 기동(정책 `true` 유지) + 두 가드 로그 (02:54:29Z~02:54:36Z)
- `systemctl start` rc 0 → active/running · MainPID **1329901** · ExecMainStart 2027-01-02 02:54:30 GMT · NRestarts 0 · cwd `…/releases/75b90adb-tg02-allowlist-20270102`
- healthz **200**: `{"status":"ok","version":"20270102-1131","commit":"d03-tg02-r1","buildTime":"2027-01-02T11:31:51+09:00"}`
- 저널 가드 로그:
  - `"Limited cutover startup: Telegram suppression verified (suppress_telegram=true)"` ×1
  - `"Limited cutover startup: Telegram chat allowlist verified"` ×1 — `allowlistSize:1, singleOnly:true`
  - `Limited cutover startup blocked` 0 · allowlist hard-block 0
- 프로세스 유효 환경: `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` · `DART_CUTOVER_REQUIRE_ALLOWLIST=1` · `DART_TELEGRAM_ALLOWLIST_MODE=SINGLE_ONLY` · `DART_TELEGRAM_ALLOWED_CHAT_IDS` **1개**(fp12 `11f66e171d7c`) · `DART_TELEGRAM_TRANSPORT` 부재
- 기동 후 동작: 02:55:01Z realtime-poll 1 cycle 완료(responseCount 0·sent 0·failed 0) · **Telegram getUpdates 폴링 회복**(incident #1364 `recovered_at 2027-01-02T02:55:23.316Z`, 기동 후 polling 실패 0)
- 부팅 비치명 경고(기존과 동일): 백업 테이블 `dart_disclosures_backup_20261129_merger` RLS 소유권 42501 경고, 승인 외 호스트(`m.stock.naver.com`) ConnectTimeout — egress 정책의 정상 동작, Telegram/가드와 무관

### 8) 시험 메시지 정확히 1건 실발송 (02:56:22Z~02:56:24Z) — B-2 핵심
- 절차(모두 한 스크립트, `finally`로 정책 원복 보장):
  1. 정책 `suppress=true` 확인 → `UPDATE public.dart_delivery_policy SET suppress_telegram=false, updated_at=now() WHERE id=1` (1행)
  2. 승인된 **관리자 라우트 `POST /api/admin/telegram/test`** 호출 — `requireAdmin`·`requireCsrf` 통과를 위해 **10분 만료 임시 admin 세션 1행(id 4116)** 을 DB에 발급해 쿠키·CSRF로 사용, 호출 직후 **삭제**(잔존 0 확인, 전체 세션 76 불변·활성 0)
  3. 응답: **HTTP 200** `{"message":"텔레그램 테스트 메시지를 전송했습니다."}` · 소요 **1,190ms** · 저널 `POST /api/admin/telegram/test → 200 responseTime 1186ms`
  4. **정책 즉시 원복**: `UPDATE … SET suppress_telegram=true, updated_at=now() WHERE id=1` (1행, 02:56:24) → `suppress=true` 확인
- 발송 건수: **정확히 1건**(테스트 메시지는 1청크, `sendMessage` 1회). allowlist 차단 로그 0 · 실패 이벤트 0(events 47,965 불변) · 같은 시간대 level 50 로그 0 · polling 실패 0
- **Telegram HTTP 200 / message_id 존재 근거(정직 기록)**: 라우트의 200 성공 응답은 `sendSingleTelegramChunk`가 Telegram Bot API `sendMessage` 응답(`ok:true`)의 `result.message_id`를 받아 반환하고 `sendTelegramMessage`가 예외 없이 끝났을 때만 나옵니다. 실패하면 502 + `dart_events` 실패 행이 남습니다(변동 0). 다만 앱이 `message_id` 숫자를 로그로 남기지 않아 **숫자 자체는 산출물에 기재하지 않았습니다**. 텔레그램 수신 화면에서 메시지 1건이 도착했는지가 최종 사용자 확인 지점입니다.
- 참고: 사후 확인용 무인증 `POST /api/admin/telegram/test` 1회는 **401**로 핸들러 진입 전 거부(발송 0). 저널 `test_route_requests=2` 중 1건이 이 확인용입니다.

### 9) 사후 확인 (02:57:01Z)
- `active/running/enabled` · MainPID 1329901 · NRestarts 0 · healthz 200 `20270102-1131 / d03-tg02-r1` · 관리자 무인증 401 · SPA 200 · 리스너 3000 1
- 정책: `id=1 suppress_telegram=true updated=2027-01-02 02:56:24`
- **DB 불변(전→후 동일)**: `dart_telegram_chunks` **2,762행 · max id 3,416 · attempts 합 2,790 · `resolved:51,sent:2711`** · `dart_disclosures` 17,702(`quarantined:17,sent:2013,skipped:15672`) · `dart_events` 47,965(max id 2,339,135) · recovery `exhausted:312,recovered:185` · digest `preview:2,sent:62` · collection_runs 9,963(last 02:03:12) · poll incidents 1,343(max 1,364, 최신 회복 02:55:23Z) · admin_sessions 76(활성 0·검증용 잔존 0) · bot_settings `last_sent_at` 2026-12-31 12:00:01
- 드롭인 최종: `10-postgres` 831af6f7… · `ipv4` a2968a75… · `power-map` 728014dd… · `zz-b1-cutover-guard` ab23691d… · `zz-b1-egress-deny` **6cbb8f07…** · `zz-b2-allowlist` **600 root:root 344B**(키 3종)
- 이그레스 유효: Deny `IPv6 전체(::/0)+IPv4 전체(/0)` · Allow 6항목 sha16 `97f6c663dcb07f52` · 백업 10개 · releases 5개(구·기존·신규 모두 보존) · d03 잔존 0 · 디스크 66%(여유 11.03GB)
- 저널 누적(기동 02:54:20Z 이후): suppression verified 1 · allowlist verified 1 · startup blocked 0 · **allowlist hard-block 0** · poll failed 0 · level 50 0 · cycle complete 1

## 2. B-2 종료 상태와 B-3 진입 준비

- **현재 상태(B-2 종료)**: `suppress_telegram=true`로 **안전 복귀 완료**. allowlist 가드(`SINGLE_ONLY`, 단일 chat_id, `DART_CUTOVER_REQUIRE_ALLOWLIST=1`)와 이그레스 Telegram IPv4 허용은 **유지**. 서비스 정상 가동 중. → **B-3(단독 수신 실가동 ON 유지)는 승인 전이므로 열어 두지 않았습니다.**
- **B-3 진입 준비: 완료(ready=true)**. 승인 시 필요한 작업은 다음 3가지뿐입니다:
  1. `zz-b1-cutover-guard.conf`의 `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM`을 `0`(또는 키 제거)으로 바꾸고 `daemon-reload` — 정책 `false` 상태에서 재기동해도 suppression 가드로 exit 1 되지 않게.
  2. `UPDATE public.dart_delivery_policy SET suppress_telegram=false, updated_at=now() WHERE id=1` (owner `dart_app`)
  3. 재기동 후 allowlist 가드 통과 로그 재확인 + 영업일 첫 실발송(단일 수신자) 관찰
- **주의/리스크**:
  - `api.telegram.org` IPv4 `/32`는 2027-01-02T02:54Z 해석 시점 스냅샷입니다. Telegram DNS IP가 바뀌면 차단(fail-closed)으로 드러나므로 그때 재해석·드롭인 갱신이 필요합니다.
  - 봇 스케줄이 `weekdaysOnly=false`라 토요일에도 15:40/20:10 KST 정기 수집·21:00 요약·15분 realtime-poll이 돕니다. **B-3 전환 즉시 새 공시가 조건에 맞으면 실발송이 발생**할 수 있으니 전환 시점을 인지해야 합니다.

## 3. 산출물 (모두 `/workspace/downloads/`)
- `d03-phase-b-b2-result-20270102.json` — 전체 실측·단계별 PASS·경계·B-3 준비
- `d03-phase-b-b2-summary-20270102.md` — 이 보고서
- `d03-phase-b-b2-sensitive-scan-20270102.json` · `d03-phase-b-b2-PASS_0_HITS.txt` / `.json` — **PASS_0_HITS (0 hits)** (로컬 정규식 스캔 + VM 내 실제 chat_id·봇토큰·세션시크릿 원문 대조)
- `d03-phase-b-b2-SHA256SUMS.txt`
- 작업장(보존): `/workspace/.tmp/d03-phase-b-b2-20270102/` (스크립트·로그·릴리스 스테이지) · VM 증거 `/home/opc/d03-b2-evidence-20270102T025204Z`(0700)
