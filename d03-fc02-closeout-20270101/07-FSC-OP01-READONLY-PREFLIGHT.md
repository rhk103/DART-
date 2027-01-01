# EXT-FSC-OP01 — 운영 전환 읽기 전용 사전 점검 보고서

- 기준 시각: 2027-01-02 (KST) · 실행자: 피클 (하위 실행)
- 범위: **100% 읽기 전용** — Oracle VM `dart2` 배포본 신원, 서비스·워커/재시도 제어, 운영 DB 스키마 호환성, 디스크, 백업 복구 가능성, 독립 전송 차단 설계 가능성, 큐·전달 증거 상태
- 경계: 쓰기 0 · 재시작/정지 0 · DB 변경 0 · 방화벽/설정 변경 0 · 파일 변경 0 · Telegram 발송 0. 비밀번호·토큰 값은 읽지 않았고(환경 파일은 **키 이름만** 확인), IP 주소·회사명·접수번호는 기록하지 않았다.
- 전체 기계 판독 결과: `06-FSC-OP01-READONLY-PREFLIGHT.json`

## 1. 배포본 신원 (실제 배포 = v8.64 기준선 `2d06f523`)

| 항목 | 실측값 |
|---|---|
| 릴리스 링크 | `/opt/dart-monitor/current -> /opt/dart-monitor/releases/2d06f5234018261301610ca72474a69fda299223` |
| `/api/healthz` | `status=ok` · `version=20261223-0839` · **`commit=2d06f5234018`** · `buildTime=2026-12-23T08:39:00+09:00` |
| API dist | **164파일** · `index.mjs` sha256 `f1f38a94…` (6,741,114 B) · `app.mjs` sha256 `52198241…` |
| dist manifest(읽기 전용 계산) | `b893eace00d28ade46be5c226efd5d7a7f0ba1b49c61cfbf8c5978f27afc4402` |
| 보관 릴리스 | `2d06f523…`(현재), `82d53a25…`, `960d0295…` |
| systemd | `dart-monitor.service` active · 2026-12-23 11:39:29 GMT 기동 · NRestarts 1 · `node --enable-source-maps artifacts/api-server/dist/index.mjs` · `127.0.0.1:3000` |
| 배포 방식 | Oracle VM `dart2` systemd (Render 미사용: `RENDER_*` 환경 키 없음, `APP_BASE_URL`로 공개 HTTPS 주소 설정) |

참고: 샌드박스 리허설용 구버전 빌드(같은 커밋 `2d06f523`, 164파일)의 manifest `5ea18654…`와 VM 실배포 manifest `b893eace…`는 다르다. 원인은 빌드 산출물에 박히는 `buildTime` 문자열 차이(배포 2026-12-23T08:39+09:00 vs 리허설 빌드 2027-01-01)다. 소스 커밋 신원은 릴리스 경로(전체 SHA)·healthz commit·동일 파일 수(164)로 결속한다.

## 2. 서비스 상태 (읽기 전용)

- `dart-monitor` **active**, `dart-collab` active, `dart-collab-ghsync` **inactive**(기존 의도 정지), `codex-watch` active, `postgresql` active(2026-11-25 기동, NRestarts 0), `caddy` active
- 리스닝: `127.0.0.1:3000`(node), `127.0.0.1:5432`(PG), `127.0.0.1:2019`(caddy admin), `0.0.0.0:80/443`(caddy), `0.0.0.0:22`(ssh)
- 오늘 journal: 1,411줄 중 error 4줄 — 전부 Telegram `getUpdates` 일시 오류(Bad Gateway/타임아웃), 직후 주기 수집 계속(60초 간격 `DART cycle complete`)

## 3. 운영 DB 메타데이터·마이그레이션 호환성

| 항목 | 실측값 |
|---|---|
| 서버 | PostgreSQL **18.6** aarch64 · fsync `on` · synchronous_commit `on` · data `/var/lib/pgsql/data` |
| DB | `dart` 398 MB · public 테이블 54 |
| 행 수 | `dart_disclosures` 17,702 · `dart_telegram_chunks` 2,762 · `dart_digest_runs` 64 · `company_bond_tranches` 3,492 |
| 현재 있는 신규 계열 컬럼 | `dart_disclosures.dispatch_started_at` 만 존재 |
| 현재 없는 신규 컬럼/개체 | `dispatch_generation`, `chat_id`, `generation`, `logical_key`, `dart_digest_runs.generation`, `dart_delivery_policy` 테이블, delivery_identity 인덱스(0건) |
| 사전 점검 (감사 §12.1/(b)) | 중복 sent `(receipt_no, chunk_index)` 후보 **67그룹** — 마이그레이션이 `logical_key`를 백필하지 않으므로(`NULL` 유지) 부분 유니크 인덱스와 충돌하지 않음 |

**호환성 판정: 가산형(additive) 적용 가능 — 승인 전(적용 안 함).**
- forward SQL `2027-01-01-d03-v856-track-c-idempotency.sql`은 `ADD COLUMN IF NOT EXISTS` 5개(상수 기본값), `CREATE TABLE IF NOT EXISTS dart_delivery_policy` + 싱글턴 `ON CONFLICT DO NOTHING`, `DROP INDEX IF EXISTS`(운영에 없는 2개 이름 → no-op), 부분 유니크 인덱스 2개·일반 인덱스 2개(2,762행 소규모)만 수행한다.
- 18.6 ↔ 18.7 차이는 이 가산 DDL에 영향 없음. 구버전(`2d06f523`)은 새 컬럼 기본값으로 계속 저장 가능.
- 남는 위험: 마이그레이션은 증거 보존형·백필 없음. 파괴적 DROP 롤백은 승인 전 금지 유지.

## 4. 디스크·메모리

- `/` 30G 중 **19G 사용 / 12G 여유 / 63%** (bytes: total 31,608,274,944 · used 19,728,273,408 · avail 11,880,001,536) · inode 3%
- 메모리 10,898 MB 중 8,225 MB 가용 · load 0.15 — 일시적으로 여유 확보된 상태(과거 84% → 현재 63%). 백업 파일 8개 합 약 611 MB, DB 398 MB.

## 5. 백업·복구 가능성

- 매일 **03:20 KST**(UTC cron `20 18 * * *`, root) `/opt/dart-monitor/backup/pg-backup.sh` → `/opt/dart-monitor/backups/` · 보관 7일
- 최신: `dart-20261231T182001Z.sql.gz` 80,245,477 B · `status.json` `ok`/`정상` (2026-12-31T18:20:22Z) · 보관 8개(12-24~12-31)
- **정합성 읽기 검사**: `gzip -t` rc 0(2.46s), 덤프 헤더 `PostgreSQL database dump`(pg_dump 18.6, plain SQL)
- **오프사이트 미설정**(`/etc/dart-backup.env` 없음, `DART_BACKUP_OFFSITE` 미설정) → 로컬 디스크 단일 사본
- **복구 드릴 미실시**(읽기 전용 사전 점검이므로 restore 미수행)
- 판정: `LOCAL_BACKUP_INTEGRITY_VERIFIED · OFFSITE_ABSENT · RESTORE_DRILL_NOT_RUN`

## 6. 큐·전달 증거 현 상태 (읽기 전용 SELECT)

| 테이블 | 상태 |
|---|---|
| `dart_telegram_chunks` | sent 2,711 · resolved 51 · **failed 0 · partial_failed 0 · queued 0 · delivery_unknown 0** · max attempts 4 |
| `dart_disclosures` | skipped 15,672(sent_at 37·msgid 1) · sent 2,013(sent_at 2,013·msgid 2,013) · quarantined 17 |
| `dart_digest_runs` | sent 62 · preview 2 |
| 최근 시각 | 마지막 청크 sent_at 2026-12-31 12:00:01Z · 마지막 공시 created_at 2026-12-31 08:18:51Z |

현재 시점에는 보존할 **failed/queued/delivery_unknown 행이 0**이다. 그러나 실시간 수집이 언제든 queued/failed를 만들 수 있으므로 아래 절차는 그대로 필요하다.

## 7. 구버전 워커·자동 재시도 제어 (EXT-FSC-OP01 핵심)

배포본 `2d06f523` 소스·동작(읽기 전용 확인):
- 진입: `index.ts` → `startDartBot()`. **`DART_API_KEY` 또는 `TELEGRAM_BOT_TOKEN`이 없을 때만 조기 반환**(“DART bot disabled”). **워커만 끄는 별도 환경 스위치는 없다.**
- 켜져 있을 때: Telegram long-poll + 재시도 타이머, 수집 시각 스케줄러·요약 스케줄러·실시간 폴러·catch-up watchdog, `sweepUndeliveredDispatches`·`retryTelegramChunk`·일일 요약 재시도가 모두 같은 프로세스에서 돈다. 현재 journal에 60초 주기 `DART cycle complete`가 찍히므로 **구버전 워커가 실가동 중**이다.
- 키 검사 **이전에** 도는 기동 작업: `pruneTelegramPollingHistory`, `cleanupStaleCollectionRuns`, `resolveStaleFailureEventsAtStartup`(DB 쓰기), `ensureDatabaseSchema`(IF NOT EXISTS DDL), 공휴일 달력 갱신(외부 요청).
- HTTP 트리거: 구버전 관리자 재발송/발송 엔드포인트는 `sendTelegramMessage`/`retryTelegramChunk`를 직접 호출하며, 구버전에는 신규 무발송 정책·억제가 없다.
- 결론: **구버전 발송 워커를 프로세스 안에서 설정으로 분리할 수 없다.** 따라서 운영 롤백은 “구버전 자동 재기동”이 아니라 아래 게이트 절차로만 가능하다(감사 v8.64 §12.1).

### EXT-FSC-OP01 큐 상태 보존 절차 (설계만 — 미실행, HK 승인 후)

1. 신규 서비스 정지(`systemctl stop dart-monitor`) → 신규 워커·재시도 중지.
2. 롤백 유닛에 **OS 수준 egress 차단**(아래 §8 권장안) 적용·확인 — 아직 구버전 기동 안 함.
3. 큐·재시도 **스냅샷**(읽기 전용): `dart_telegram_chunks(status, attempts, sent_at, telegram_message_id)`·`dart_disclosures(status, sent_at, telegram_message_id)`·`dart_digest_runs(status)` 행 지문 sha256 저장.
4. 구버전 릴리스를 **`DART_API_KEY`·`TELEGRAM_BOT_TOKEN` 없이**(임시 EnvironmentFile) 기동 → `startDartBot` disabled 경로. OS egress 차단은 독립 2층으로 유지.
5. 발송 비활성 상태에서 조회 계약만 확인(healthz·public stats/list/detail). **관리자 재발송 엔드포인트 호출 금지.**
6. 스냅샷 재대조 — attempts/sent_at/telegram_message_id/status **변경 0**이면 통과. 차이 1건이라도 있으면 즉시 중지·보고, 재발송 금지.
7. 구버전 정지 → 신규 릴리스로 복귀·기동 → healthz commit·조회 확인. 전달불명·억제분 자동 재발송 금지.

## 8. 독립 전송 차단 설계 점검 (OS/네트워크 수준 vs Node preload)

- 현재: `iptables-nft OUTPUT` 정책 ACCEPT(Oracle BareMetal 체인만 존재), firewalld `public` 존(서비스 dhcpv6-client http https ssh)에 **egress 제한 없음**. 샌드박스 리허설의 `node --import` preload 가드는 **OS 경계가 아니므로** 운영 차단으로 인정할 수 없다.
- 가용성(읽기 전용 확인): `opc` passwordless sudo 가능, firewalld active, `nft`/`iptables` 존재, systemd 252(unified cgroup v2), kernel 6.12.
- 권장 설계(미적용·승인 대상):
  - **systemd drop-in**: `IPAddressDeny=any` + `IPAddressAllow=localhost` — 해당 유닛의 모든 소켓에 커널(cgroup eBPF) 수준으로 비루프백 송·수신 차단. 루프백 PG·caddy 프록시는 유지.
  - 대안: nftables OUTPUT에서 해당 서비스 cgroup/uid 매칭 거부.
  - **자격 증명 층 병행**: 구버전 기동 시 `DART_API_KEY`·`TELEGRAM_BOT_TOKEN` 제거 → `startDartBot` disabled. 두 층이 서로 독립.
- 판정: **OS 수준 독립 차단은 실행 가능하나 아직 미구성** — 실가동 전 HK 승인 후 적용·검증 필요.

## 9. 승인 대기 항목 (사전 점검에서는 미실행)

1. 운영 DB forward 마이그레이션 적용 시점·창
2. OS egress 차단 drop-in 구성·검증
3. 실가동 전환 실행(별도 HK 승인)
4. 오프사이트 백업 구성
5. 폐기 사본에서의 복구 드릴
