# 🚀 D-03 PHASE-B B-3 — 단독 수신 실가동 ON 전환 (완료)

- **실행 시각**: 2027-01-02T03:09:16Z ~ 03:26:16Z (KST 12:09 ~ 12:26)
- **승인 근거**: HK `#187076` — **`① 잘 왔어요! B-3(단독 수신 실가동 ON 유지) 바로 켜기 (추천)`** (텔레그램 테스트 메시지 1건 실수신 본인 확인 완료)
- **감사 기준**: v8.68 §11.3 TG-02 (최종 발송 경계 단일 수신 allowlist 하드 차단) — allowlist 가드는 전 단계 유지
- **결론**: **B-3 전체 PASS** — `dart_delivery_policy id=1 suppress_telegram=false`(03:10:00Z) 전환 + suppression 기동 가드 env 1→0 + 통제 재기동 완료. 새 MainPID **1336344**, healthz 200, **allowlist 기동 가드 로그 1회**(`allowlistSize:1, singleOnly:true`). 재기동 후 realtime-poll 2회차까지 정상 완료(발송 0·실패 0), 차단/오류/level 50 로그 0건. **chat_id 원문 출력 0회**, `rhk103/dart`·`rhk103/DART-` 쓰기 0, `iaas-osval-01` 접촉 0.

## 0. 한눈에 보는 결과

| 항목 | 결과 |
|---|---|
| 1 사전검사(읽기 전용, 03:09:16Z) | **PASS** — active/running MainPID 1329901 · healthz 200 `20270102-1131 / d03-tg02-r1` · `suppress_telegram=true`(02:56:24) · `zz-b1-cutover-guard.conf` mode 644 sha `ab23691d…`(env=1) · `zz-b2-allowlist.conf` mode 600 root:root 344B(키 3종, `SINGLE_ONLY`·`REQUIRE_ALLOWLIST=1`·chat 1명) · 이그레스 allow 6항목 sha16 `97f6c663dcb07f52` · **chunks 2,762 / max id 3,416 / attempts 2,790**(`resolved:51,sent:2711`) · disclosures 17,702 · events 47,966(max 2,339,136) |
| 2 가드 드롭인 백업·전환(03:09:50Z) | **PASS** — VM 증거 디렉터리 `$HOME/d03-b3-evidence-20270102T030950Z`(0700)에 원본 보존(sha `ab23691d…`, cmp 일치) · `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` 라인 정확히 1개 확인 후 `=0`으로 치환 · 새 sha `348b8ae1…` mode 644 root:root 333B · `daemon-reload` rc 0 · 유효 env `=0` 1개·`=1` 0개·`REQUIRE_ALLOWLIST=1` 1개·`SINGLE_ONLY` 1개·allowlist 항목 1개 · **allowlist 드롭인 무변경**(600 root:root 344B) · 유닛 sha 불변(`96c9017e…`) |
| 3 정책 전환(03:10:00Z) | **PASS** — owner `dart_app` · 행 수 1 확인 · `BEGIN; UPDATE public.dart_delivery_policy SET suppress_telegram=false, updated_at=now() WHERE id=1; COMMIT;` → **UPDATE 1** · `id=1,suppress=false,updated=2027-01-02 03:10:00` · `suppress=false` 1행 / `suppress=true` 0행 |
| 4 통제 재기동(03:10:20Z) | **PASS** — restart rc 0 · **active/running** · **새 MainPID 1336344** · ExecMainStart 2027-01-02 03:10:21 GMT · NRestarts 0 · healthz **200** `{"status":"ok","version":"20270102-1131","commit":"d03-tg02-r1","buildTime":"2027-01-02T11:31:51+09:00"}` · 릴리스 `75b90adb-tg02-allowlist-20270102` · **저널 가드 로그**: `Limited cutover startup: Telegram chat allowlist verified` ×1 (`allowlistSize:1, singleOnly:true`) · suppression verified 0(가드 비활성) · startup blocked 0 · 롤백 미발동 |
| 5 사후 확인(T+1분 03:10:56Z · T+15분 03:26:04Z · 최종 03:26:15Z) | **PASS** — active/running/enabled · MainPID 1336344 · NRestarts 0 · healthz 200 · 관리자 무인증 401 · SPA 200 · 리스너 3000 1 · `suppress_telegram=false` 유지 · **chunks 2,762 / max id 3,416 / attempts 2,790 불변(신규 0)** · disclosures 17,702 불변 · events 47,966→47,967(+1: 03:16:11 `capital_ledger_batch`, Telegram 발송 아님) · **realtime-poll 2 cycles 완료**(03:10:52Z, 03:25:52Z — responseCount 0, sent 0, failed 0) · **allowlist 차단 0 · polling 실패 0 · level 50 0 · level 60 0** · chunk sent 0 · chunk send failed 0 |
| 민감정보 스캔 | **PASS_0_HITS** (산출물 0건 + VM 내 실제 chat_id·봇토큰·세션시크릿 등 10종 원문 대조 0건, 스캔 사본 삭제 확인) |

## 1. 단계별 실측

### 1) 사전 상태 읽기 전용 확인 (03:09:16Z ~ 03:09:20Z)
- `dart-monitor.service`: active/running/enabled · MainPID 1329901 · ExecMainStart 2027-01-02 02:54:30 GMT · NRestarts 0 · Restart=always · release `75b90adb-tg02-allowlist-20270102`
- healthz 200: `{"status":"ok","version":"20270102-1131","commit":"d03-tg02-r1","buildTime":"2027-01-02T11:31:51+09:00"}`
- 정책: `id=1,suppress=true,updated=2027-01-02 02:56:24` (owner `dart_app`, 행 1)
- 드롭인: `10-postgres.conf` 831af6f7… / `ipv4.conf` a2968a75… / `power-map.conf` 728014dd… / `zz-b1-cutover-guard.conf` ab23691d… mode 644(내용 `Environment=DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1`) / `zz-b1-egress-deny.conf` 6cbb8f07… / `zz-b2-allowlist.conf` mode 600 root:root 344B(키 3종·single_only=1·require_allowlist_1=1·entries=1, 값·해시 미기재)
- 프로세스 env: `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1`, `REQUIRE_ALLOWLIST=1`, `ALLOWLIST_MODE=SINGLE_ONLY`, allowlist 1명(fp12 `11f66e171d7c`), `DART_TELEGRAM_TRANSPORT` 부재
- 이그레스: Deny `IPv6 전체(::/0)+IPv4 전체(/0)` · Allow 6항목 sha16 `97f6c663dcb07f52`
- 스케줄: `{"enabled": true, "summaryTime": "21:00", "weekdaysOnly": false, "summaryEnabled": true, "collectionTimes": ["15:40", "20:10"]}`
- DB 기준값: chunks 2,762 / max id 3,416 / attempts 2,790(`resolved:51,sent:2711`), disclosures 17,702(`quarantined:17,sent:2013,skipped:15672`), events 47,966(max 2,339,136), recovery `exhausted:312,recovered:185`, digest `preview:2,sent:62`, collection_runs 9,963(last 02:03:12), poll incidents 1,343(max 1,364, 최신 회복 02:55:23), admin_sessions 76(활성 0), bot_settings `last_sent_at` 2026-12-31 12:00:01, 백업 10개(최신 `dart-20270102T025204Z-b2-precutover.sql.gz` gzip OK), 디스크 66%(여유 11,047,542,784B), d03 잔존 유닛 0

### 2) `zz-b1-cutover-guard.conf` 백업 후 suppression 기동 가드 1→0 + `daemon-reload` (03:09:50Z ~ 03:09:51Z)
- VM 증거 디렉터리 `$HOME/d03-b3-evidence-20270102T030950Z`(0700 opc) 생성 → `zz-b1-cutover-guard.conf.orig`(sha `ab23691d…`, 원본과 cmp 일치), `dart-monitor.service.orig`(sha `96c9017e…`), 변경 후 `.new` 사본 보존
- `Environment=DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` 라인이 정확히 1개임을 확인 후 `=0`으로 치환(B-3 승인 주석 2줄 추가) · mode 644 root:root · **새 sha `348b8ae1d04cb7bcf83fac57b29b8f13db8fd8e80c374826ce17dbd030a55e6a`** · 333B
- `systemctl daemon-reload` rc 0 → 유효 env `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=0` 1개(=`1` 0개), `DART_CUTOVER_REQUIRE_ALLOWLIST=1` 1개, `DART_TELEGRAM_ALLOWLIST_MODE=SINGLE_ONLY` 1개, `DART_TELEGRAM_ALLOWED_CHAT_IDS` 존재
- `zz-b2-allowlist.conf` 무변경: mode 600 root:root 344B · `SINGLE_ONLY` 1 · `REQUIRE_ALLOWLIST=1` 1 · chat 항목 1
- 유닛 파일 sha 불변 `96c9017e…` · 이 단계에서는 서비스 재시작 없음(active · MainPID 1329901 유지)

### 3) 정책 전환 (03:10:00Z)
- owner `dart_app` · 행 수 1 · 전: `id=1,suppress=true,updated=2027-01-02 02:56:24`
- `BEGIN; UPDATE public.dart_delivery_policy SET suppress_telegram=false, updated_at=now() WHERE id=1; COMMIT;` → **UPDATE 1**, rc 0
- 후: `id=1,suppress=false,updated=2027-01-02 03:10:00` · `suppress_telegram=false` 1행 / `true` 0행

### 4) 통제된 재기동 (03:10:20Z ~ 03:10:24Z)
- `systemctl restart dart-monitor` rc 0 → **active/running**, **MainPID 1336344**, ExecMainStart 03:10:21 GMT, **NRestarts 0**, cwd `/opt/dart-monitor/releases/75b90adb-tg02-allowlist-20270102`
- healthz **200**: `{"status":"ok","version":"20270102-1131","commit":"d03-tg02-r1","buildTime":"2027-01-02T11:31:51+09:00"}`, 리스너 3000 1
- **저널 가드 로그 발췌**:
  - `{"level":30,"area":"telegram_allowlist","allowlistSize":1,"singleOnly":true,"msg":"Limited cutover startup: Telegram chat allowlist verified"}` ×1
  - `Limited cutover startup: Telegram suppression verified (suppress_telegram=true)` 0회 — `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=0`으로 이 가드는 설계상 비활성
  - `Limited cutover startup blocked` 0회
- 프로세스 env: `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=0` · `REQUIRE_ALLOWLIST=1` · `ALLOWLIST_MODE=SINGLE_ONLY` · allowlist 1명(fp12 `11f66e171d7c`) · `DART_TELEGRAM_TRANSPORT` 부재
- 이그레스 유효 allow 6항목 sha16 `97f6c663dcb07f52` 유지 · 드롭인 `zz-b1-cutover-guard.conf` sha `348b8ae1…` mode 644 · allowlist 드롭인 600 root:root 344B · 정책 `suppress=false,updated 03:10:00`
- 롤백 조건(healthz≠200·allowlist 로그 0·startup blocked>0) 미발동 → 롤백 미실행

### 5) 사후 확인 (T+1분 03:10:56Z / T+15분 03:26:04Z / 최종 03:26:15Z)
- 서비스: active/running/enabled · MainPID 1336344 · ExecMainStart 03:10:21 GMT · NRestarts 0 · healthz 200 · SPA 200 · 리스너 3000 1 · 관리자 무인증 `POST /api/admin/telegram/test` 401(https Origin) — 핸들러 진입 전 거부, **발송 0** (T+1분 스냅샷에서 기동 직후 부하로 그 curl이 000 타임아웃 1회 있었으나 곧 정상)
- 정책 `id=1,suppress=false,updated=2027-01-02 03:10:00` 유지 · `suppress=false` 1행
- **chunks 전후**: 전 `2,762 / max 3,416 / attempts 2,790 (resolved:51,sent:2711)` → 후 동일, 재기동 후 신규 0 → **불변**
- disclosures 17,702(`quarantined:17,sent:2013,skipped:15672`) 불변 · recovery `exhausted:312,recovered:185` · digest `preview:2,sent:62` · collection_runs 9,963(last 02:03:12) · poll incidents 1,343(max 1,364, 재기동 후 신규 0) · admin_sessions 76(활성 0) · bot_settings `last_sent_at` 2026-12-31 12:00:01 · 백업 10개 · 디스크 66%(여유 11,042,394,112B)
- events: 47,966(max 2,339,136) → 47,967(max 2,339,137) — **+1건은 03:16:11 `capital_ledger_batch/ok`(자금조달 원장 자동 유지보수 배치, Telegram 발송/실패 아님)**. 직전 2,339,136(03:00:21)도 같은 배치 이벤트
- **realtime-poll**: 03:10:41Z `DART 24/7 realtime poller initialized`(`intervalWeekdayMs 60000`, `intervalWeekendMs 900000`) → **1회차 03:10:52Z**, **2회차 03:25:52Z** 모두 `reason=realtime-poll, responseCount=0, found=0, selected=0, deferred=0, processed=0, excluded=0, sent=0, skipped=0, failed=0`
- 저널 누적(재기동 03:10:20Z 이후): allowlist verified **1** · suppression verified 0 · startup blocked **0** · allowlist 하드블록 **0** · Telegram polling failed **0** · **level 50 0 · level 60 0** · chunk sent 0 · chunk send failed 0 · policy suppressed 0 · cycle complete 2
  - level 40 경고 6건은 모두 기존 비치명 경고: `Korean holiday calendar refresh failed` 2건(egress 차단 외부 호스트 타임아웃 — B-1/B-2 동일) + `capital_ledger correction_label_maintenance` 4건(원장 데이터 경고 — B-1 로그 동일). Telegram/가드와 무관
- Telegram `getWebhookInfo`: `ok=true`, webhook URL 미설정, `pending_update_count=0`, `last_error=none`
- **첫 실발송 관찰**: 전환 후 신규 매칭 공시가 없어 **아직 실발송 0건(정상)**. 오늘(토요일) 15:40/20:10 KST 정기 수집 또는 다음 15분 realtime-poll에서 조건에 맞는 새 공시가 나오면 단일 수신자(allowlist 1명)로 자동 발송된다.

## 2. 스케줄 주의 (`weekdaysOnly=false`)
- DB `schedule` = `{"enabled": true, "summaryTime": "21:00", "weekdaysOnly": false, "summaryEnabled": true, "collectionTimes": ["15:40", "20:10"]}`
- **주말 제외 옵션이 꺼져 있어 오늘(토요일)에도** 15:40/20:10 KST 정기 수집, 21:00 KST 요약, 15분 간격(900,000ms) realtime-poll(평일 60,000ms)이 돈다. 전환 직후부터 새 공시가 조건에 맞으면 실발송이 발생할 수 있으며, 현재까지는 신규 매칭 0건으로 발송 0건이다.

## 3. 전환 후 상태와 남은 리스크
- **현재 상태**: `suppress_telegram=false` 유지 · allowlist 가드(`SINGLE_ONLY`·`REQUIRE_ALLOWLIST=1`·단일 chat_id, 0600) 유효 · 이그레스 Telegram IPv4 `/32` 허용 유지 · suppression 기동 가드 env만 0으로 전환
- 리스크 ① `api.telegram.org` IPv4 `/32`는 2027-01-02T02:54Z 해석 시점 스냅샷 → Telegram DNS IP 회전 시 재해석·드롭인 갱신 필요(현재는 fail-closed 차단으로 드러남)
- 리스크 ② `weekdaysOnly=false`라 오늘 토요일에도 스케줄 동작 · 전환 즉시 실발송 가능
- 리스크 ③ suppression 기동 가드를 0으로 꺼 두었으므로 정책을 다시 `true`로 되돌릴 때는 env도 1로 원복 필요(원본은 VM 증거 디렉터리에 보존)

## 4. 산출물 (모두 `/workspace/downloads/`)
- `d03-phase-b-b3-result-20270102.json` — 전체 실측·단계별 PASS·경계·전환 후 상태
- `d03-phase-b-b3-summary-20270102.md` — 이 보고서
- `d03-phase-b-b3-sensitive-scan-20270102.json` · `d03-phase-b-b3-PASS_0_HITS.txt` / `.json` — **PASS_0_HITS (0 hits)**: 로컬 정규식(IP·호스트명·이메일·토큰·장문숫자) 스캔 0 + VM 내 실제 비밀값 원문 대조(chat_id·owner_chat_id·auth_codes chat_id·봇토큰·SESSION_SECRET·DART/GEMINI/NVIDIA 키·DATABASE_URL+비번, 10종 모두 0) 후 스캔용 업로드 사본 삭제 확인
- `d03-phase-b-b3-SHA256SUMS.txt`
- 작업장(보존): `/workspace/.tmp/d03-phase-b-b3-20270102/` (스크립트·로그) · VM 증거 `/home/opc/d03-b3-evidence-20270102T030950Z`(0700) — `zz-b1-cutover-guard.conf.orig`(ab23691d…), `.new`(348b8ae1…), `dart-monitor.service.orig`(96c9017e…)
- 참고: `zz-b2-allowlist.conf` 파일 해시는 chat_id 저엔트로피 대입 추론 여지가 있어 산출물에 적지 않았습니다(모드·크기·키 이름만 기록).
