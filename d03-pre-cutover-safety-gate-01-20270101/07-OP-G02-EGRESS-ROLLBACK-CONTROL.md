# OP-G02 — 독립 이그레스 차단 드롭인 · 롤백 쓰기 통제/큐 보존 절차 (설계 + 읽기전용 VM 확인 + 격리 시뮬레이션)

- 작업: `D03-PRE-CUTOVER-SAFETY-GATE-01` — 외부 감사 v8.65(`37914ab6`) §13, `EXT-FSC-OP01`
- 성격: **설계 + 검증만**. 이 호스트/에이전트는 live firewall·systemd·cron 또는 운영 서비스에 아무것도 쓰지 않았다(VM은 읽기전용 SSH 확인만).
- 관련 산출물: `07b-OP-G02-VERIFICATION.json` (읽기전용 VM 사실 + 격리 시뮬레이션 결과)

## 1. 읽기전용 VM 확인 사실 (2027-01-01 실측, 변경 없음)

| 항목 | 값 |
|---|---|
| systemd | systemd 252 (252-67.0.2.el9_8.6) |
| cgroup | `cgroup2fs` (`/sys/fs/cgroup`, controllers: cpuset cpu io memory hugetlb pids rdma misc) |
| 유닛 | `dart-monitor.service` · loaded · active(running) · `Restart=always` · NRestarts 1 |
| 유닛 파일 | `/etc/systemd/system/dart-monitor.service` (WorkingDirectory `/opt/dart-monitor/current`, `EnvironmentFile=-/etc/dart-monitor.env`, ExecStart `/usr/local/bin/node --enable-source-maps artifacts/api-server/dist/index.mjs`, PORT 3000) |
| 현재 드롭인 | `10-postgres.conf`(Wants/After postgresql), `ipv4.conf`(NODE_OPTIONS), `power-map.conf`(POWER_MAP_WARMUP·BACKGROUND_REBUILD) — **IPAddressDeny/Allow 를 세우는 것 없음** |
| 현재 이그레스 정책 | `IPAddressDeny=`(빈 값) · `IPAddressAllow=`(빈 값) → **미구성** |
| cgroup 경로 | `/system.slice/dart-monitor.service` |
| 리스닝 | `127.0.0.1:3000` (node MainPID) — 외부 노출 없음 |
| healthz | `{"status":"ok","version":"20261223-0839","commit":"2d06f5234018",...}` |

→ 새 드롭인 이름은 기존 드롭인보다 뒤에 정렬되도록 **`90-d03-egress-deny.conf`** 로 둔다.

## 2. 드롭인 (독립 이그레스 차단)

파일: `/etc/systemd/system/dart-monitor.service.d/90-d03-egress-deny.conf`

```ini
[Service]
IPAddressDeny=any
IPAddressAllow=localhost
```

근거: systemd 252 + cgroup v2 에서 이 두 지시자는 유닛 cgroup 에 cgroup-BPF 소켓 필터를 부착해, 유닛(및 그 자식 프로세스)의 **비루프백 connect() 를 애플리케이션과 무관하게 커널에서 차단**한다. 루프백(127.0.0.0/8 · ::1 — 앱의 `127.0.0.1:3000` API, 로컬 PG 소켓)은 허용된다. 텔레그램·주가·공휴일 API 등 어떤 발신도 유닛 밖으로 나가지 못한다.

### 적용 (승인된 전환 창에서만)

```bash
# 1) 현재 상태 스냅샷
systemctl show dart-monitor -p ActiveState -p SubState -p MainPID -p IPAddressDeny -p IPAddressAllow -p DropInPaths
# 2) 신규 서비스 중지
sudo systemctl stop dart-monitor && systemctl is-active dart-monitor   # → inactive
# 3) 드롭인 작성 → 4) 재적재
printf '[Service]\nIPAddressDeny=any\nIPAddressAllow=localhost\n' | sudo tee /etc/systemd/system/dart-monitor.service.d/90-d03-egress-deny.conf
sudo systemctl daemon-reload
# 5) 검증(기동 전): DropInPaths 에 …/90-d03-egress-deny.conf 포함, IPAddressDeny=any, IPAddressAllow=localhost
systemctl show dart-monitor -p DropInPaths -p IPAddressDeny -p IPAddressAllow
```

### 되돌리기 (리버설)

```bash
sudo rm /etc/systemd/system/dart-monitor.service.d/90-d03-egress-deny.conf
sudo systemctl daemon-reload
systemctl show dart-monitor -p DropInPaths -p IPAddressDeny -p IPAddressAllow   # 드롭인 사라짐 · 값 빈 문자열
```

(값은 유닛 재시작/re-exec 시점에 반영된다. 드롭인 제거만으로 서비스가 재시작되지는 않는다.)

## 3. 롤백 쓰기 통제 · 큐 보존 절차 (EXT-FSC-OP01)

승인된 창에서만, 아래 순서로 한다.

1. **스냅샷**: 신규 서비스 중지 상태에서 전달 증거 테이블(`dart_telegram_chunks`, `dart_disclosures`, `dart_digest_runs`, `dart_delivery_policy`) + 전체 공개 테이블 건수/지문 스냅샷.
2. **이그레스 차단**: 위 `90-d03-egress-deny.conf` 적용·`daemon-reload`·`systemctl show` 확인.
3. **자격증명 없는 구버전 기동**: `/etc/dart-monitor.env` 및 환경에서 `TELEGRAM_BOT_TOKEN`·`DART_API_KEY` 를 뺀 채 구 릴리스(`/opt/dart-monitor/current` → `2d06f5234018261301610ca72474a69fda299223`)로 `systemctl start dart-monitor`.
   기동 로그에서 `DART bot disabled: DART_API_KEY or TELEGRAM_BOT_TOKEN is missing…` 확인(봇 비활성).
4. **읽기 전용 계약 확인**:
   - `curl -sS http://127.0.0.1:3000/api/healthz` → 200, `commit: 2d06f5234018`
   - `curl -sS http://127.0.0.1:3000/api/public/stats` → 200
   - `curl -sS 'http://127.0.0.1:3000/api/public/disclosures?page=1&pageSize=10'` → 200
   - `curl -sS http://127.0.0.1:3000/api/public/disclosures/<id>` → 200
   - 이그레스 확인: `ss -tnp | grep node` → 비루프백 ESTABLISHED 없음. `journalctl -u dart-monitor --since '5 min ago' | grep -iE 'EPERM|EACCES|denied'` → 차단된 외부 호출(공휴일 달력 `date.nager.at`, 주가 `m.stock.naver.com`)이 시도 즉시 거부.
   - 정책 의미 확인(일시 유닛): `sudo systemd-run --wait --pipe --unit=d03-egress-probe --property=IPAddressDeny=any --property=IPAddressAllow=localhost /usr/bin/curl -sS -m 5 https://example.com` → 실패해야 정상. 같은 옵션으로 `http://127.0.0.1:3000/api/healthz` → 200.
5. **재대조(쓰기 통제)**: 읽기 창 종료 후 전체 공개 테이블 스냅샷 재대조.
   - 전달 증거 테이블 4개는 **불변**이어야 한다(발송·상태·telegram_message_id·sent_at·generation·logical_key 등).
   - 구버전 기동이 실제로 건드리는 테이블은 격리 시뮬레이션에서 **`dart_collection_runs`(오래된 수집 기록 정리), `dart_power_map_disclosures`(파워맵 갱신)** 2개뿐이었다. 그 외 변화 또는 증거 테이블 변화가 하나라도 있으면 즉시 중지하고 사유를 기록·보고한다.
6. **복귀/종료**: `systemctl stop dart-monitor` → 드롭인 제거(또는 유지) → `daemon-reload` → 승인된 릴리스로 `/opt/dart-monitor/current` 복원 → `systemctl start` → healthz commit·public reads 확인.

### 읽기 전용 DB 역할 대안 — 시도 결과(격리)

SELECT 전용 DB 역할로 구버전을 기동해 보았다: 프로세스는 올라오고 healthz 200 이지만 `/api/public/stats` 가 **500** (기동 시 쓰기/스키마 작업 필요) → **롤백 모드로 부적합**. 감사 v8.65 §13.2 대로 실패를 숨기거나 쓰기 권한을 자동 확대하지 않는다 → 위 수동 게이트 절차, 통제된 서비스 중지, 또는 검증된 신규 후보 재전환 중 선택한다.

### nft 대안(문서화만)

nft cgroup v2 socket 매치(`meta cgroup <유닛 cgroup-id>` + 비루프백 drop)는 대안으로 가능하나, 드롭인이 선언적이고 `daemon-reload` 로 되돌리기 쉬워 우선한다.

## 4. 격리 시뮬레이션 결과 (실 VM 백업 복원 사본, PG 18.7 일회용 클러스터)

스크립트: `scripts/opg02-sim.mjs` · 결과: `07b-OP-G02-VERIFICATION.json`

| 항목 | 결과 |
|---|---|
| 구버전(2d06f52) 자격증명 없음 기동 | healthz 200 · commit `2d06f52` · 1.1 s · 로그 `DART bot disabled` 확인 |
| 읽기 계약 | stats 200, 목록 200(10건), 재기동 후 stats 200 |
| 이그레스 차단(가드) 관찰 | 차단 4회 · 비루프백만(`date.nager.at`, `m.stock.naver.com`) |
| 정책 의미 프로브 | 비루프백 문서화 IPv6 주소 `2001:db8::1`(443) → 차단(ENETUNREACH), 루프백 릴레이 → 연결 성공 |
| 구버전 기동이 바꾼 테이블 | `dart_collection_runs`, `dart_power_map_disclosures` (건수 동일, 내용만 갱신) |
| 전달 증거 테이블 | 4개 전부 **불변** |
| SELECT 전용 역할 기동 | healthz 200 / stats 500 / 목록 200 → 부적합 |
| 클러스터 폐기 | dispose 완료 |

> 정직 고지: 이 작업 호스트에는 systemd·nft·iptables 가 없고 unprivileged user namespace 도 막혀 있어, 드롭인 자체를 여기서 실행·systemd 검증하지 못했다. 드롭인은 위 읽기전용 유닛 사실에 근거해 설계한 것이고, **정책 의미(비루프백 전부 차단·루프백 허용)만** 동일 의미의 Node preload 이그레스 가드로 시뮬레이션 검증했다. OS 수준 실행·검증은 승인된 전환 창에서 수행한다. Node 가드 시뮬레이션은 OS 경계의 증거가 아니다.
