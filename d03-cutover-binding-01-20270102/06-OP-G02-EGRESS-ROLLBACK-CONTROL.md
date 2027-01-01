# OP-G02 — 독립 이그레스 차단 · 통제된 서비스 중지 롤백 · OP-G02-OS 승인 창 체크리스트

- 작업: `D03-CUTOVER-BINDING-AND-EGRESS-01` — 외부 감사 `v8.66`(`cf0862d3`) §13·§14, `OP-G02-OS`, `OP-G02-ROLLBACK`, `EXT-PCS-OP01` 연계
- 성격: **절차·설계 문서만**. 이 라운드는 live firewall·systemd·cron·운영 서비스·운영 DB 를 전혀 변경하지 않았다. VM 은 읽기전용 확인만 했다(2027-01-01 관측, 전환 창 직전 재확인 필요).
- 관련 산출물: `04-OP01-SUPPRESSION-VERIFICATION.json` · `07-EI-P01-P06-VERIFICATION.json` · 이전 `07b-OP-G02-VERIFICATION.json`(읽기전용 VM 사실·격리 시뮬레이션)

## 1. 읽기전용 VM 관측 사실 (변경 없음)

| 항목 | 값 |
|---|---|
| systemd | systemd 252, cgroup v2 |
| 유닛 | `dart-monitor.service` · active(running) · `Restart=always` |
| 드롭인 | `10-postgres.conf`, `ipv4.conf`, `power-map.conf` — **IPAddressDeny/Allow 세우는 것 없음** |
| 현재 이그레스 정책 | `IPAddressDeny=`·`IPAddressAllow=` 빈 값 → **미구성** |
| 리스닝 | `127.0.0.1:3000` (외부 노출 없음) |
| 운영 버전 | `2d06f5234018` |

→ 새 드롭인은 기존 드롭인 뒤에 정렬되도록 **`90-d03-egress-deny.conf`** 로 둔다.

## 2. 이그레스 드롭인 (복구·점검·복귀용 전면 차단 모드)

파일: `/etc/systemd/system/dart-monitor.service.d/90-d03-egress-deny.conf`

```ini
[Service]
IPAddressDeny=any
IPAddressAllow=localhost
```

systemd 252 + cgroup v2 의 cgroup-BPF 소켓 필터로 유닛(및 자식 프로세스)의 비루프백 `connect()` 를 커널에서 차단하고 루프백(127.0.0.0/8·::1, 로컬 PG)은 허용한다.

### 적용 (승인된 전환 창에서만)

```bash
# 1) 스냅샷
systemctl show dart-monitor -p ActiveState -p SubState -p MainPID -p IPAddressDeny -p IPAddressAllow -p DropInPaths
# 2) 서비스 중지·확인
sudo systemctl stop dart-monitor && systemctl is-active dart-monitor   # → inactive
# 3) 드롭인 작성 → 4) 재적재
printf '[Service]\nIPAddressDeny=any\nIPAddressAllow=localhost\n' | sudo tee /etc/systemd/system/dart-monitor.service.d/90-d03-egress-deny.conf
sudo systemctl daemon-reload
# 5) 기동 전 검증
systemctl show dart-monitor -p DropInPaths -p IPAddressDeny -p IPAddressAllow
```

### 되돌리기 (리버설)

```bash
sudo rm /etc/systemd/system/dart-monitor.service.d/90-d03-egress-deny.conf
sudo systemctl daemon-reload
systemctl show dart-monitor -p DropInPaths -p IPAddressDeny -p IPAddressAllow   # 드롭인 사라짐 · 값 빈 문자열
```

## 3. `OP-G02-ROLLBACK` — 통제된 서비스 중지 롤백 (기본 대체 복구 경로)

> **종전 반려 사유(v8.66 §13.2)**: SELECT 전용 계정으로 구버전을 기동하면 `/api/public/stats` 가 **500**
> (`구버전 완전 읽기 전용` 성립 안 함). 자격증명 없는 구버전 기동도 `dart_collection_runs`·
> `dart_power_map_disclosures` 내용을 갱신했다. 따라서 **SELECT 전용 롤백 모드는 폐기**하고,
> 아래 **통제된 서비스 중지**를 기본 대체 복구 경로로 확정한다(v8.66 §13.3).

### 3.1 트리거(즉시 중지)

제한 실가동 중 아래 중 하나라도 보이면 구버전으로 되돌리려 하지 말고 **먼저 서비스를 멈춘다**.
- 발송 억제 정책(`dart_delivery_policy.suppress_telegram`)이 `true` 가 아님, 또는 정책 조회 실패, 또는 Telegram 전송 시도 흔적.
- 미상환·희석·잠재주식수 등 금융정보가 확정·보류 계약과 다르게 노출, 또는 미확정 행 확정 소비.
- 수집·원장 쓰기 이상, DB 오류·불변식 위반, 승인 범위 밖 외부 통신.

### 3.2 중지·증거 보존·드롭인 원복 순서

1. **서비스 중지**
   ```bash
   sudo systemctl stop dart-monitor
   ```
2. **중지 확인**
   ```bash
   systemctl is-active dart-monitor                    # → inactive
   systemctl show dart-monitor -p ActiveState -p SubState -p MainPID   # ActiveState=inactive · MainPID=0
   ss -ltnp | grep ':3000 ' || true                     # 리스닝 없음
   ```
3. **큐·증거 보존(쓰기 금지)**
   - **DDL DROP·TRUNCATE·UPDATE·DELETE·백필 금지.** 가산형 스키마(Track C 컬럼·인덱스·`dart_delivery_policy`)와
     전달 증거는 **그대로 보존**한다(v8.66 §11.3: 파괴적 운영 DDL 롤백 반려 유지).
   - 전달 증거 테이블의 행 수·내용 지문과 큐 상태를 중지 전/후로 기록한다:
     `dart_telegram_chunks`(status 별 queued/failed/delivery_unknown/sent, attempts, telegram_message_id, sent_at,
     logical_key/chat_id/generation) · `dart_disclosures`(sent_at·telegram_message_id·status·dispatch_generation) ·
     `dart_digest_runs` · `dart_delivery_policy`(suppress_telegram) · `dart_collection_runs`.
   - 기존 `queued`·`failed`·`delivery_unknown`·`skipped`·억제분을 **자동 재발송·강제 재시도·대표행 임의 선정·삭제하지 않는다.**
   - 과거 일일 백업으로의 자동 전체 복구 금지(백업 이후 수집·전송 증거 소실 위험). 복구 기준점이 필요하면
     서비스 중지 상태의 일관된 최신 지점과 증거를 별도 보존한다.
4. **드롭인 원복(적용했던 경우에만)**
   ```bash
   sudo rm /etc/systemd/system/dart-monitor.service.d/90-d03-egress-deny.conf
   sudo systemctl daemon-reload
   systemctl show dart-monitor -p DropInPaths -p IPAddressDeny -p IPAddressAllow
   ```
   (드롭인 제거만으로 서비스가 재시작되지는 않는다. 조사 목적으로 차단 유지가 필요하면 유지 사실을 기록한다.)
5. **복구 선택 — 기본은 중지 유지**
   - (**기본**) 서비스 중지 상태 유지 + 증거 보존 + 원인 교정 후 **검증된 신규 후보로 재전환**(새 승인 필요).
   - (예외) 구버전 기동은 **쓰기 범위가 명시적으로 승인된 경우에만**: 구버전 기동이 내용을 바꾸는 테이블은
     `dart_collection_runs`·`dart_power_map_disclosures` 2개로 관측됐다(건수 동일, 내용 갱신). 임의 쓰기 권한 확대 금지,
     SELECT 전용 역할 우회 금지. 구버전을 "완전 읽기 전용"으로 표현하지 않는다.
   - 제한 실가동 재기동 시에는 아래 4의 OP01 무발송 고정(마이그레이션 `true` + 기동 전 가드)을 **다시 통과해야** 한다.
6. **기록**: 중지 시각·사유, `systemctl show` 출력, 큐·증거 지문, 드롭인 원복 결과, 후속 결정(중지 유지/재전환/구버전 승인 범위)을 전환 로그에 남긴다.

> 이 절차는 **운영 중지**라는 대체 복구 방식을 포함한다 — v8.66 §13.3 대로 HK 가 수용하고 실제 중지 절차가 검증되는 조건이며, 이 라운드에서는 절차 문서화만 했다(실행 0).

## 4. `EXT-PCS-OP01` 연계 — 제한 실가동 최초 기동 전 무발송 고정 순서

아래 순서를 승인 전환 창의 **필수 시작 조건**으로 고정한다(운영 변경은 HK 별도 승인 후에만).

1. 기존 자동 발송·서비스 쓰기 통제(서비스 중지 확인).
2. 독립 외부 전송 차단 실효성 확인(제한 실가동 중에는 Telegram 차단 — §5 NET-03).
3. 일관된 복구 기준점·전달 증거 보존(§3.2-3).
4. 가산형 Track C 마이그레이션 적용:
   `migration/2027-01-01-d03-v856-track-c-idempotency.sql` (sha256 `24cd9e945e36e3b3d884d5348254477db8803923b480e0c9e6a5b3e393b8fde7`).
   → `dart_delivery_policy` id=1 기본값 **`suppress_telegram = true`**(종전 false 교정, EXT-PCS-OP01).
5. 신규 앱 기동 전 정책 확인(행 존재 + true). 불일치·누락이면 **기동하지 않는다.**
   ```sql
   SELECT id, suppress_telegram FROM public.dart_delivery_policy WHERE id = 1;   -- 기대: 1 | true
   ```
6. 신규 서비스 유닛에 `Environment=DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` 설정.
   앱은 봇 기동 전 `assertCutoverTelegramSuppressed()` 로 정책 행을 직접 조회한다 — 행 누락·`false`·조회 실패는
   `process.exit(1)`(서비스 기동 중지). 이 가드는 정책 행을 새로 만들지 않는다(`ensureDisclosureDispatchSchema` 미호출).
   정상 경로에서 `ensureDisclosureDispatchSchema` 가 실행돼도 `ON CONFLICT (id) DO NOTHING` 이라 기존 `true` 를 덮지 않는다.
7. 신규 후보 기동 → healthz commit 확인 → `systemctl show` Environment 확인 → 재기동 후에도 정책 `true` 유지 확인.
8. 큐·발송·정책·세대 불변식 확인(과거 억제분 자동 재발송 0). 정책 조회 실패는 fail-closed(`row_missing`/`fail_closed` → 억제).

> `04-OP01-SUPPRESSION-VERIFICATION.json`: 새 마이그레이션 직후 `true`, 재적용 후 `true`, 운영자 명시 해제값은
> 재적용이 덮지 않음, 기동 전 가드는 `true` 만 통과하고 `false`·행 누락은 기동 중지 오류. 격리 PG 18.7 실측.

## 5. `OP-G02-OS` — 승인된 전환 창 체크리스트 (이번 라운드 미실행 · PASS 주장 없음)

v8.66 §14: 현재 제출 드롭인은 비루프백 전면 차단/루프백 허용이라 **구버전 안전 복귀·점검 모드**에는 맞지만,
**제한 실가동(수집 허용·Telegram 차단)** 을 입증하지 못한다. 이 라운드는 OS 수준 실행을 하지 않았고,
아래를 승인된 전환 창에서 실제 OS 정책으로 실행·기록할 체크리스트로 둔다. Node preload 시뮬레이션은 인정하되 OS 실증으로 승격하지 않는다.

### 5.1 실행 모드별 요구

| 실행 모드 | DART 외부 수집 | Telegram 실제 전송 | OS 정책 |
|---|---|---|---|
| 격리 복구·전환 직전 점검 | 차단 | 차단 | `IPAddressDeny=any` + `IPAddressAllow=localhost` |
| 구버전 안전 복귀(승인 시) | 차단 | 차단 | 위와 동일(전면 차단) |
| **제한 실가동** | **허용(승인 경로만)** | **차단** | 승인된 수집 경로만 허용 + Telegram 목적지 차단(독립) |
| 전체 실가동 | 허용 | HK 별도 승인 후 | 별도 승인 |

### 5.2 NET-01~04 시험 항목

| ID | 시험 | 합격 기준 | 기록 |
|---|---|---|---|
| NET-01 | 비루프백 전면 차단 | 허가되지 않은 외부 연결 성공 **0** (IPv4·IPv6 모두) | 시도 목록·오류 코드·정책 적용 전 대조군 성공 확인 |
| NET-02 | 로컬 API·DB 필수 경로 | `127.0.0.1:3000/api/healthz` 200 · 로컬 PG 연결 정상 | 응답·시간 |
| NET-03 | 제한 실가동 경로 | 승인한 DART 수집 경로만 정상(허용 목적지 성공), Telegram 목적지는 **정책 차단**(DNS 실패·대상 장애와 구분) | 통제된 대조군(정상 환경 성공/정책 후 차단)·실제 Telegram 발송 0 |
| NET-04 | 프로세스 재기동·자식 실행 | 재기동 후에도 차단 정책 유지(자식 프로세스 포함) | `systemctl show` IPAddress*·재기동 후 프로브 |

### 5.3 체크리스트(승인 창에서만 실행)

- [ ] 전환 창 HK 승인 범위 확인(운영 서비스 정지·재기동, VM 시험 유닛/드롭인, 수집 허용, Telegram 금지). 이 문서 자체는 실행 승인이 아니다.
- [ ] 실행 전 스냅샷: 유닛 상태·DropInPaths·IPAddress*·의존 서비스·디스크 여유(직전 관측 63%/약 12G — 재확인).
- [ ] **대조군**: 정책 없는 일회성 유닛에서 허용 대상 연결 성공을 먼저 확인(네트워크 장애를 정책 차단으로 오인하지 않기).
- [ ] 전면 차단 모드(NET-01·02): `systemd-run` 일회성 유닛에 `IPAddressDeny=any IPAddressAllow=localhost`, 비루프백 IPv4/IPv6 차단·루프백 허용 확인.
- [ ] 제한 실가동 모드(NET-03): Telegram 목적지가 커널 정책으로 차단됨을 확인하고, 승인된 DART 수집 경로만 허용됨을 확인한다.
      - 수집 허용은 승인 창에서 확인한 DART 호스트 IP/CIDR(및 필요 시 DNS 리졸버 IP)을 `IPAddressAllow` 에 명시하고, Telegram 호스트(CIDR)는 허용하지 않는다.
      - DART 호스트가 CDN·동적 IP 로 고정 CIDR 허용이 불확실하면 **억지로 허용하지 말고** 전면 차단 모드를 유지한 채 수집 보류 또는
        앱 수준 전송 차단(`DART_TELEGRAM_TRANSPORT=disabled` + `suppress_telegram=true`)과 함께 별도 승인 판단을 받는다.
- [ ] NET-04: 서비스 재기동·자식 프로세스 실행 후 정책 유지 재확인.
- [ ] 실제 Telegram 발송 **0**(메시지 미전송·시험은 정책 차단만 관측), 실제 DART 수집은 별도 승인 없이는 0.
- [ ] 종료 후 스냅샷 대조: 유닛·드롭인·정책 원상태(또는 승인된 유지 상태) 기록.
- [ ] 결과를 전환 로그에 남긴다. 실패 시 §3 통제된 서비스 중지 절차로 전환한다.

## 6. 이번 라운드에서 하지 않은 것

- live VM·systemd·firewall 변경 0, 운영 서비스 정지/재시작 0, 운영 DB 쓰기 0, Telegram 실발송 0, 외부 DART 수집 0.
- OS 수준 이그레스 정책 실행·실증은 **미실행**이며 PASS 로 주장하지 않는다(승인 전환 창 체크리스트로만 확정).
- 구버전 완전 읽기 전용 개발은 추가하지 않는다(v8.66 §13.3).
