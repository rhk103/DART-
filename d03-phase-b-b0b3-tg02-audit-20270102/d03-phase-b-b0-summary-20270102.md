# 🏁 D-03 PHASE-B B-0 — 정본 회귀 재결속·운영 사전검사 결과 (운영 변경 0)

- **작성 시각**: 2027-01-02T01:40:50Z (UTC) · 관측 시각 2027-01-02T01:28:28Z
- **승인**: HK `#186687` — `① B-0 (정본 85e149e9 회귀 + 운영 사전검사, 변경 0) 지금 바로 병렬 출발`
- **근거 감사**: `v8.68-PHASE-A-OS-INDEPENDENT-AUDIT` (sha256 `c32593fc7e57fcb0723fed00f2cb5cb8352e54f8a8d8ce865d2d3ed9add15531`) — 필수 조건 `EXT-PA-01-CANONICAL-API-FINANCIAL-REGRESSION` + `CURRENT-PRODUCTION-PREFLIGHT`
- **경계**: 운영 서비스 재기동 0 · 설정 변경 0 · DB 쓰기 0 · VM 파일 쓰기 0 · 외부 수집 0 · Telegram 발송 0 · `rhk103/dart` 쓰기 0 · `rhk103/DART-` 푸시 0. VM 접근은 SSH 읽기 전용(`systemctl show`·`SELECT`·파일 읽기)만.

## 0. 결론

| 항목 | 결과 |
|---|---|
| **EXT-PA-01 정본 회귀 재결속** | **PASS** — 클린 정본 `85e149e9…`(198파일) 대상으로 전 회귀 재실행·통과, 시험 전후 지문 동일 |
| **CURRENT-PRODUCTION-PREFLIGHT** | **PASS (관찰 있음 · B-1 차단 0)** — 서비스·백업·DB·큐·네트워크·단일 수신 현황 실측 |
| **B-1 진입 가능 여부** | **READY** — B-0 차단 요인 0. `EFFECTIVE-PRODUCTION-EGRESS-VERIFICATION`·`EXT-PA-02`·HK의 B-1 명시 승인은 B-1 실행 시점 몫 |
| **B-2 / B-3 단독 수신 강제** | **HOLD** — 현재 수신자는 1명뿐이나, 후보 제품은 최종 발송 경계에서 단일 수신자를 **강제(allowlist)하는 장치가 없음**(근거 아래 §5) |

## 1. 정본 지문 대조 (fail-closed)

| 지문 | 기대값 | 관측(전/후) | 판정 |
|---|---|---|---|
| 후보 commit | `75b90adb…` | 로컬 재빌드 repo HEAD `0121622d…` (tree 동일, 타임스탬프만 차이) | 트리 일치 |
| 후보 tree | `c4c8e9601b77a91383f3beca7366418d99773ecf` | 동일 · 추적 1,520파일 · ls-tree sha `866a1cab…` 일치 · 작업트리 clean | **PASS** |
| API dist 정본 | `85e149e9…200e2d` (198파일) | 전 `85e149e91e649556…` / 후 `85e149e91e649556…` (198파일) | **PASS** |
| Admin dist 정본 | `e4163111…104dab` (104파일) | 전후 동일 (104파일) | **PASS** |
| Track C 마이그레이션 | `24cd9e94…8fde7` | 전후 동일 | **PASS** |
| 가드 환경변수 문자열 | API dist 내 존재 | 22개 파일 | **PASS** |

- 폐기된 구 API `00f469f8…` 산출물은 사용하지 않았다.
- 정본 재빌드 절차 자체는 B-0에서 다시 돌리지 않았고(기록된 정본 경로의 바이트를 전후 해시로 확인), 재빌드 출처는 보존된 `d03-candidate-rebuild-manifest-20270102.json`이다.

## 2. EXT-PA-01 — 정본 `85e149e9…` 금융 회귀 재실행 결과

모든 시험은 이번 B-0에서 **새로 실행**했고(이전 `00f469f8…` 결과 승계 아님), 매 실행 전후 API dist manifest를 다시 해시해 동일함을 확인했다.

| 시험 | 파일 | 건수 | 통과 | 실패 | 정본 결속 |
|---|---|---:|---:|---:|---|
| API 표적 263 | 32 | 263 | 263 | 0 | dist 직접 import 시험(PCS-B01·OP01·track-c 등) + 동일 소스 트리 실행 |
| **PCS-E01~E08** | `d03-pcs-b01-event-binding.test.mjs` | 8 | 8 | 0 | **`../dist` 직접 import (정본)** |
| **PCS-OP01** 억제 초기값·기동 가드 | `d03-pcs-op01-suppression-default.test.mjs` | 2 | 2 | 0 | **`../dist` 직접 import (정본)** |
| R17-G 지정 417 | 27 | 417 | 417 | 0 | 동일 소스 트리(부분 esbuild 임시 번들) |
| Admin 전체 378 | 63 | 378 | 378 | 0 | Admin dist 지문 동일, 재실행 |
| **Golden63** | `golden63_hashes.mjs` | 63 docs | 63 | changedDocs 0 · changedFields 0 | 소스 트리 |
| **FIN-DIFF** (보존 덤프 842사) | 정본 dist 모듈 + 소비자 | 2,003행 | 기대 전건 일치 | 0 | **정본 dist 직접 로드** |
| **FIN-RENDER** (기존 13사) | 정본 `dist/index.mjs` API 서버 + 렌더 | 13사·13건 렌더 | apiMismatch 0 · summaryFail 0 · held누출 0 | 0 | **정본 dist 직접 실행** |

### 2.1 FIN-DIFF 실측 (정본 vs 기존 기록 기준선)

| 지표 | 기대(기존 기록) | 정본 실측 | 일치 |
|---|---:|---:|:---:|
| 후보 행 / 법인 | 2,003 / 842 | 2,003 / 842 | ✅ |
| 적격 / 보류 행 | 1,755 / 248 | 1,755 / 248 | ✅ |
| 확정 미상환 합계 | 44,315,070,069,675원 | 44,315,070,069,675원 | ✅ |
| 보류 미상환 합계 | 4,122,734,434,486원 | 4,122,734,434,486원 | ✅ |
| 원장 요약 잔액 / confirmed | 44,315,070,069,675 / 682 | 44,315,070,069,675 / 682 | ✅ |
| 상태 분포 | complete 682 · partial 132 · held 28 | {"complete": 682, "partial": 132, "held": 28} | ✅ |
| per-corp 표 지문 | `3b7a8776…` | `3b7a87761e42fea8…` | ✅ |
| 법인 집합 지문 | `2bf77b29…` | `2bf77b29c24a3ced…` | ✅ |
| 21그룹·42행 중복 | 21 / 42 전건 보류, 보류액 1,532,553,602,144원 | 21 / 42 · allHeld True · 1,532,553,602,144원 | ✅ |
| SQL 이벤트 카운트 차이(구 OR 규칙 대비) | 0행 | 0행 | ✅ |
| 소비자 로드 오류 | 0 | 0 | ✅ |

### 2.2 FIN-RENDER 실측 (13사)
- 기존 FIN-RENDER 기록의 13개 법인 지문 전부 현재 덤프의 법인과 매칭(누락 0).
- 공개/관리자 API 필드 대조: 13/13 일치 · 불일치 0 · 요약 교차검증 실패 0.
- Telegram 최종 렌더 13건: 보류 금액의 원장 블록 전용 노출 0건, 첨부 불가/상태이상 0건, 로드 오류 0.
- 외부 연결: 소비자·API 서버 모두 차단된 외부 연결 시도 0건(성공 0). 격리 PG 클러스터 정상 폐기(disposed=True).

### 2.3 재사용·미실행 (정직 기록)
- **재사용**: A2 기동 가드·A3 통제된 중지(PHASE-A에서 신규 정본으로 이미 실증, 감사 v8.68 §5.3 허용).
- **미실행**: 후보 재빌드 재현(정본 바이트 전후 해시 검증으로 대체), OP-G01/G03·DB54(EXT-PA-01 목록 밖).
- **구분**: `../dist`를 직접 import하는 시험은 정본 번들 자체를, 소스 컴파일 시험은 정본을 만든 동일 소스 트리 `c4c8e960`을 실행했다. API dist manifest는 모든 실행 전후 `85e149e9…`로 동일했다.

## 3. CURRENT-PRODUCTION-PREFLIGHT — 읽기 전용 운영 스냅샷

- **관측 시각**: 2027-01-02T01:28:28Z · 호스트명·IP·OCID 미기재

| 항목 | 실측 |
|---|---|
| `dart-monitor.service` | **active (running)**, enabled · MainPID 존재 True · `Restart=always` · NRestarts 1 |
| 기동 시각 | `Wed 2026-12-23 11:39:29 GMT` (PHASE-A 스냅샷과 동일 · 재기동 없음) |
| 릴리스 | `2d06f5234018` · healthz 200 `ok` version 20261223-0839 commit 2d06f5234018 · 보관 3개 |
| 드롭인 3종 | 10-postgres.conf `831af6f7737c8a0d…` · ipv4.conf `a2968a754284ac88…` · power-map.conf `728014dd425b76a0…` — **PHASE-A 기록과 동일** |
| 유닛 이그레스 정책(현재) | IPAddressDeny `(빈값)` · IPAddressAllow `(빈값)` · 상위 slice(system.slice) IP 규칙 없음 → **B-1에서 적용 전** |
| IPv6 | 기본 라우트 **0건**, 전역 IPv6 주소 **0개**, disable_ipv6=0 → 외부 IPv6 경로 부재 |
| DNS | DART 공시포털 A 1·AAAA 0 / Open DART A 1·AAAA 0 / Telegram A 1·AAAA 1 (IP 원문 미기재, 집합 해시만 기록) |
| 디스크 `/` | 31.6GB 중 19.7GB 사용 · **여유 11.87GB (63%)** |
| 최신 DB 백업 | `dart-20270101T182001Z.sql.gz` · 82,943,108B · mtime 2027-01-01T18:20:22Z (관측 시 나이 7.14h) · `gzip -t` **OK** · sha256 `16d6e4d1e51b405b…` · 보관 8개 · cron `20 18 * * *` UTC · status ok |
| 운영 DB `dart` | 390 MB · public 기본테이블 54 · 공시 17,702 · 자본이벤트 32,822 · 사채 tranche 3,491 |
| 큐 상태 | chunk `resolved:51,sent:2711` → failed 0 · queued 0 · partial_failed 0 · delivery_unknown 0. recovery_queue `exhausted:312,recovered:185`(과거 이력) |
| 공시 상태 | quarantined 17 · sent 2,013 · skipped 15,672 |
| Track C / 억제 정책 | `dart_delivery_policy` 테이블 **없음** · delivery_identity 인덱스 0 → **미적용(전환 전 상태)** |
| `/etc/dart-monitor.env` | 존재 True · 키 13개(값 미열람) · TELEGRAM_CHAT_ID 키 **없음** · `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM` 유닛/드롭인 0건·env파일 0건 |
| 단독 수신 현황 | 수신자 저장원 3곳(`dart_bot_settings.chat_id`·`owner_chat_id`·`dart_auth_codes.chat_id`) 합집합 **서로 다른 chat id 1개**, 세 곳 동일값 · `dart_telegram_chunks.chat_id` 컬럼 없음 |
| 임시 자원 잔존 | d03 유닛 0 · 유닛파일 0 · `/var/tmp/d03-*` 0 |

### 3.1 관찰 (B-1 차단 아님)
- **`company_bond_tranches` 3,491행** vs 2027-01-01 12:57 읽기전용 덤프 metadata 3,492행 — **1행 차이**. B-0는 DB 쓰기 0이므로 운영 측 프로세스 변화로 추정되나 읽기 전용으로는 원인 미확정. B-1은 어차피 새 일관 백업을 뜨므로 진행에 지장 없음.
- 현재 운영 유닛은 이그레스 차단 전(드롭인 없음)이며 상위 slice에도 IP 규칙 없음 → B-1에서 차단 드롭인 적용·유효 정책 확인 필요.
- IPv6 외부 경로 부재·DART 도메인 AAAA 0건 재확인(감사 §4.2 조건 1).
- 가드 환경변수는 유닛/env 어디에도 아직 없음 → B-1에서 추가 후 `systemctl show`로 유효 환경 확인 필요.

## 4. B-1 전환·롤백 체크리스트 (요약)

- 0) 전환 창 직전 읽기 전용 사전검사 재실행·대조(commit, MainPID, 드롭인 해시, 백업 경과, 디스크, DNS/IPv6). 설명할 수 없는 변경이 있으면 중단.
- 1) HK의 B-1 명시 승인 확보 및 승인 번호 기록.
- 2) 통제된 정지: systemctl stop dart-monitor.service → inactive·MainPID 0·앱 포트 리스닝 없음·자식 프로세스 없음·타이머/감시 프로세스에 의한 재활성화 없음 확인(Restart=always는 stop된 유닛을 재기동하지 않음).
- 3) 변경 전 최신 일관 pg_dump 백업 생성·gzip 무결성 확인·기존 전달 증거 보존(삭제·덮어쓰기 금지).
- 4) dart-monitor.service 이그레스 차단 드롭인 적용: IPAddressDeny=any + IPAddressAllow=localhost + 실행 시점에 해석한 승인 DART 엔드포인트 IPv4만 허용(거부 범위에 ::/0 포함, 승인되지 않은 IPv6 허용 항목 없음) → systemctl show로 유효 정책 직접 확인.
- 5) Track C 마이그레이션 24cd9e94 1회 적용(멱등) → dart_delivery_policy 존재·id=1 suppress_telegram=true 확인·행 손실/충돌 0 확인.
- 6) 유닛 환경에 DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1 추가(/etc/dart-monitor.env가 덮어쓰지 않음 확인) → systemctl show로 유효 환경 확인.
- 7) 정본 후보 릴리스(API 85e149e9…, Admin e4163111…)를 새 릴리스 디렉터리에 배포하고 current 전환 → 기동 전 VM에서 지문 재확인.
- 8) 서비스 기동 → 기동 가드 통과 확인(가드 이후 프로세스 생존, 가드 로그, 정책 행 조회). healthz 200만으로 준비 완료 판정 금지.
- 9) API·공개·관리자·원장·전달 증거 확인(설명 불가 변경 0·전달 증거 보존·Telegram 실발송 0).
- 10) 승인된 DART 수집만 허용(허용 목록은 승인 DART 엔드포인트 IP만, 실행 시 DNS 재확인, IPv6 라우트 재확인).
- 11) 제한 실가동 관찰: EXT-PA-02에 따라 실제 수집→저장→업무판정→API·웹 확인, Telegram 실발송 0 유지.

**즉시 중단 기준**: VM에서 정본 지문 불일치; 금융 핵심 회귀 실패; 정책 false 또는 기동 가드 누락 상태로 기동 시도; 승인되지 않은 외부 연결 성공; 설명할 수 없는 금융 잔액·주식수·원장 변경; 기존 전달 증거 삭제·덮어쓰기; 승인되지 않은 수신자를 향한 전송 시도; 과거 억제분·전달불명 자동 재발송; 백업·복구 기준점 불완전; 통제된 중지 실패.

**롤백 규칙**: 즉시 중단 기준 발생 시: 이그레스 차단 유지 + 통제된 중지 유지(전송 차단 상태 보존). / 파괴적 DDL 롤백을 기본 복구 경로로 사용 금지(스키마 유지, 앱은 정지·억제 상태 유지). / 구버전 자동 재기동 금지. / 증거 보존 롤백(Track D 초안)은 기본 경로가 아니며 명시 승인 시에만 사용.

## 5. 단독 수신자 강제 가능 여부 (B-2/B-3 판정)

- **현황**: 현재 DB의 수신자 저장원 3곳 모두 정확히 **1개**의 chat id이고 서로 같다(값 미기재). `/etc/dart-monitor.env`에는 `TELEGRAM_CHAT_ID` 키가 없다(수신자는 DB 설정 `dart_bot_settings.chat_id`에서 옴). `dart_telegram_chunks`에는 `chat_id` 컬럼이 없어(구버전 행 재시도는 제품 코드가 이미 차단) 과거 억제분 자동 재전송 위험은 없다.
- **제품 강제 능력**: 후보 `75b90adb`/`c4c8e960`에는 **최종 발송 경계의 수신자 allowlist/단일 수신 강제 장치가 없다**.
  - `artifacts/api-server/src/dart-bot/service.ts:11467` — `chatId = policySuppressed ? null : (current.chatId || process.env.TELEGRAM_CHAT_ID)` (허용 목록 검사 없음)
  - `service.ts:1603-1607` — 재시도는 조각에 기록된 `chat_id`만 사용, 없는 행 거부
  - `settings-store.ts:173-175`, `cli-collector.ts:216-224` — 설정/환경 폴백 경로
  - 후보 src·dist에서 `allowed_chat`·`SINGLE_RECIPIENT`·`DART_TELEGRAM_RECIPIENT` 등 허용목록 패턴 검색 **0건**
- **판정**: **`B-2`·`B-3` HOLD (`HOLD_PRODUCT_CANNOT_ENFORCE_SINGLE_RECIPIENT`)**. 감사 v8.68 §11.3 TG-02(실제 최종 발송 경계에서 비허용 수신자 차단)를 현재 제품으로는 충족할 수 없음. 감사 지침대로 **B-1은 이 사유로 중단하지 않는다**. B-2/B-3는 수신자 강제 장치(또는 HK가 별도로 수용할 경계)가 준비될 때까지 보류.
- 재기동 시 가드(`suppress_telegram=true`)와 발송 ON의 충돌은 별도 설계 없이는 해소되지 않으므로, 가드를 단순 제거·영구 비활성하는 방식은 금지(감사 §11.3).

## 6. 패키지·익명화
- 결과 JSON: `downloads/d03-phase-b-b0-result-20270102.json`
- 요약 보고서: `downloads/d03-phase-b-b0-summary-20270102.md`
- 민감정보 스캔: `downloads/d03-phase-b-b0-sensitive-scan-20270102.json` · `PASS_0_HITS` (`downloads/d03-phase-b-b0-PASS_0_HITS.txt`)
- 무결성: `downloads/d03-phase-b-b0-SHA256SUMS.txt`
- 익명화: IP·호스트명·OCID·이메일·chat id 원문·DB 원문·비밀값 0건. DNS/수신자 값은 개수·해시만 기록. 키는 이름만 기록.

