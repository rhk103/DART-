# READY-02 — 실제 독립 실행자·권한·원장 소유 경계 설계

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01` (READY-02)
- 기준 자료: `IAAS-EL-R1-CB-FINAL-PILOT-005` PASS 회신(§19.2·FCB-OBS-01), `ex10-next-real-execution-approval-draft-trust-closure.json`(`independent_executor_confirmation_items`·`ledger_location_policy`), `ex04_execution_ledger.py`(EL-02), `ex05_boundary_check.py`
- 상태: **설계 완료 / 실행자 미지정·원장 위치 미승인 (hk 결정 대기)** — 설계는 준비되었으나 실제 독립 실행자 지정과 원장 영속 위치 승인은 hk 단독 권한이다.
- D-03 완전 분리. 실제 제품 663건 미실행(`real_regression_663_executed = 0`).

## 1. 실행자 지위·권한 경계

| 항목 | 현황(이 컨테이너 실측) | 실제 독립 실행 요구사항 |
|---|---|---|
| 계정 | 단일 `uid=1000`이 `/workspace/downloads`(동결 원본)·`/workspace/.tmp`·산출물을 모두 소유 | 실행자(독립 검증자)는 개발자(제출자, Pickle)와 **분리된 주체·계정·호스트**여야 함 (`executor_kind=INDEPENDENT_VERIFIER`, `independence_basis` 기록) |
| 권한 | `CapEff=0`, `NoNewPrivs=1`, `Seccomp=2`, `max_user_namespaces=0`, `setpriv --reuid` EPERM, `unshare -m/-Urm` EPERM, `/dev/fuse` 없음 | 동일 uid 내에서는 OS 수준 소유자 분리 불가 → **별도 호스트/계정 위임** 또는 hk가 지정한 격리 실행 환경 필요 |
| 쓰기 경계 | 실행 계층은 `safe_write_bytes` allowlist(임시 루트 + 산출물 루트) + 자식 `RLIMIT_FSIZE=0` + 전후 SHA-256 스냅샷만 존재 | 실제 실행에서는 아래 §2·§3의 경로 정책과 읽기 전용 강제(READY-03)를 추가 적용 |

### 실행자 분리 원칙(설계)

1. **개발자(제출자)와 실행자 분리**: 개발자는 결과·증거를 작성·제출한 주체이며, 실제 663건 독립 실행 및 원장 소유·증거 수집은 별도 주체(독립 검증자)가 수행한다. 실행자는 승인 레코드(`IAAS_APPROVAL_RECORD`)와 함께 `executor_kind=INDEPENDENT_VERIFIER`, `independence_basis`, `executor_id`, `host_id`를 원장 최초 기록으로 남긴다.
2. **읽기 전용 입력 / 쓰기 가능 출력·임시 / 영속 원장의 3분리**:
   - 입력(읽기 전용): 361 보존 후보 + 이전 의존성 26파일 + 참조 3종(`env_v_baseline_v0202`, `e2e_integration_v010`, `e2e_integration_v011`) + 승인 레코드·연결 레코드·명령 핀.
   - 출력·임시(실행 중 쓰기): `/workspace/.tmp/iaas_real_exec_02/`(임시) 및 `/workspace/downloads/iaas-real-exec-02/`(출력·증거) — READY-04 참조.
   - 영속 원장(실행 간 유지, 임시 삭제와 무관): 실행자 소유의 비임시 디렉터리(아래 §3).
3. **개발자 권한 제한**: 실제 실행 중 개발자는 실행자 호스트의 승인·원장·출력 디렉터리에 쓰기 권한을 갖지 않는다(읽기만). 개발자 도구(이 작업 공간)는 실제 실행을 대행하지 않는다.
4. **권한 분리 검증 항목(TR-GATE-01·05, PRE_EXEC)**: 실행자 신원·독립성 증빙, 호스트·계정·권한 경계의 소유자 분리 확인, 승인 채널 진본성(서명/채널 기록), 실행 전후 361+26파일 SHA-256 독립 재산출. — 현재 모두 `UNCONFIRMED`.

## 2. 원장 DB 영속 위치·소유권·읽기/쓰기 권한

근거: `ex04_execution_ledger.py` EL-02 정책 `EXECUTION_LEDGER_MUST_NOT_BE_EPHEMERAL_PER_EXECUTION_TEMP` — 실제 실행 원장(`ledger.db`)은 실행별 임시 폴더·실행 후 삭제되는 temp 영역에 두지 않고, 독립 실행자 소유의 영속 디렉터리(실행 간 공유, 재시작 후에도 유지)에 둔다.

### 원장 위치 후보(택1, hk 승인 대상)

| 후보 | 경로 | 장점 | 단점 |
|---|---|---|---|
| **A (권고)** | `/workspace/iaas-executor-ledger/` | `/workspace/.tmp`·동결 폴더·산출물 트리와 완전 분리, 임시 정리와 무관, 실행자 단독 소유 가능 | 실행자 호스트가 이 컨테이너 밖이면 별도 마운트/전달 필요 |
| B | `/workspace/downloads/iaas-real-exec-02/ledger/` | 산출물 트리 하나로 수거 용이 | "출력·증거" 트리와 같은 곳이라 삭제·정리 실수 위험, 산출물 게시 시 노출 주의 |
| C | 실행자 호스트 로컬 경로(예: `/var/lib/iaas-executor/ledger/`) | 컨테이너 밖 완전 분리 | 증거 인계·검증 시 접근 경로 별도 설계 필요 |

- 본 초안은 **후보 A**(`/workspace/iaas-executor-ledger/`)를 기본값으로 두고, hk가 다른 위치를 지정하면 그 경로로 치환한다.
- 하위 구조(설계):
  - `ledger.db` (sqlite, WAL) — 승인 단일 소비·dispatch 소유권·상태 전이·결과/증거 해시 결속(기존 `ex04` 11상태 계약 그대로).
  - `approvals/` — hk 승인 레코드 원본(읽기 전용 사본 + 해시).
  - `executions/<execution_id>/` — 실행 단위 스냅샷 영속 사본·결과 해시·명령 핀.
  - `evidence-index/` — 증거 레코드 인덱스.
  - `snapshots/` — 실행 전·실행 후 361+26파일 스냅샷 JSON.
- **쓰기 권한**: 실행자 단독(`0700`, 실행자 소유). 개발자는 읽기 전용. 임시 정리(`/workspace/.tmp/iaas_real_exec_02` 삭제) 후에도 원장·스냅샷·증거 색인은 남아야 한다.
- **읽기 권한**: 원장 조회·감사는 읽기 전용. 감사 조회 시 원장 자동 수리 금지(기존 불변조건 유지).
- **원장 위치 승인 상태**: `BLOCKED_UNTIL_DURABLE_LOCATION_APPROVED` → 본 READY에서 경로 레이아웃(READY-04)과 함께 후보를 확정 제시했으며, 실제 승인은 hk.

## 3. FCB-OBS-01 대응 — 시점 일관성·외부 작성자 통제 절차

FCB-OBS-01(Info): 현재 구현은 전후 DB·WAL·SHM 상태를 검사하고 불일치·미관측을 차단하지만, OS 차원의 일관된 파일시스템 스냅샷이나 외부 작성자에 대한 전체 잠금 보장은 합성 시험 범위 밖이다. 실제 실행 환경에서는 **원장 인계 시점과 쓰기 주체의 통제 방식**이 명확해야 한다.

### 통제 절차(실행자 수행, PRE_IN/IN/POST 기록)

1. **단독 쓰기 주체 선언(PRE_EXEC)**: 원장·출력·임시 경로의 쓰기 주체가 실행자 프로세스 단독임을 선언하고, 실행 창 동안 다른 프로세스·계정의 쓰기를 금지한다. 통제 근거(실행자 계정 소유·`0700` 권한·해당 호스트 접근 통제)를 증거로 남긴다.
2. **조용한 상태 확인(PRE_EXEC)**: 실행 전 원장 디렉터리에 대해 `/proc/*/fd` 링크 열거로 해당 경로를 연 fd를 가진 다른 프로세스가 0건임을 기록(이 컨테이너에서는 `/proc` 가용 확인됨 — READY-08). `/proc` 접근 불가한 호스트는 `null`(미관측)로 기록한다.
3. **이중 읽기 안정성 확인(before)**: 원장 DB·WAL·SHM 파일의 `(size, mtime_ns, inode, sha256)`를 짧은 간격으로 2회 읽어 동일함을 확인한 뒤 기준 스냅샷으로 고정한다. 불일치면 실행 중단(BLOCK).
4. **내구 스냅샷(before)**: 원장 디렉터리 전체를 영속 스냅샷 디렉터리로 복사(+각 파일 fsync)하고, 스냅샷의 SHA-256 목록을 원장 `record_snapshot_before`에 불변 기록한다. (이 컨테이너는 LVM/Btrfs/ZFS 스냅샷·`/sys/fs/cgroup` 없음 — 파일 단위 복사+이중 해시가 가용한 최대 수단임을 명시.)
5. **실행 중(IN_EXEC)**: 실행자 프로세스만 원장에 쓰며, 실행 계층의 기존 `ex07_evidence` 전후 관측(WAL 부재/관측 실패 분리, 전후 동일 오류의 무변경 승격 금지, WAL-only 최신 상태 양방향 반영)을 그대로 적용한다. 다른 작성자가 감지되면 `observation_complete=false`·차단.
6. **조용해진 뒤 이중 확인(after)**: 실행 종료 후 원장 DB를 닫고 WAL 체크포인트가 끝난 조용한 상태에서 3번(이중 읽기+해시)을 반복, before 스냅샷과의 파일별 차이·집계 차이를 기록한다.
7. **이탈 판정(POST_EXEC)**: 아래 중 하나라도 참이면 시점 일관성 `UNCONFIRMED` → 최종 PASS 금지.
   - 지연 작성자 감지(`/proc`), 예상 외 파일 추가/삭제, before/after 이중 읽기 불안정.
   - WAL·SHM 관측 실패(`null`) 상태에서 무변경 `true` 주장.
   - 스냅샷 간 집계 불일치 또는 원장 미관측.

## 4. 실행자·경계 확인 항목 (Pilot-005 회신 `independent_executor_confirmation_items` 그대로 유지)

1. 실행자 신원·소속이 개발자(제출자)와 독립임 증빙(`executor_kind=INDEPENDENT_VERIFIER`, `independence_basis`).
2. 실행 호스트·계정·권한 경계(읽기 전용 입력/쓰기 가능 출력/임시)의 소유자 분리.
3. 실행 전후 112파일(+ v1.0.0 30파일 원본) SHA-256 독립 재산출 및 대조 — 본 READY 기준으로는 **361파일 + 26파일** 기준선 사용.
4. 실행 중 메모리 코드-디스크 소스 동일성 관측 가능 여부.
5. 승인 채널 진본성(서명/채널 기록) 확인 가능 여부.
6. 실제 과금 관측 단위(REAL-BILLING) 계측 주체 및 범위.
7. 이전 버전 읽기 의존성 26파일 해시 고정 목록 대조 및 원장 영속 위치 확인.

→ 현재는 **모두 UNCONFIRMED**. 실제 실행자 지정(EX10-OPEN-06)과 원장 위치 승인(EX10-OPEN-10)은 hk 결정 사항이다. READY-02는 결정 전까지 수행 가능한 설계·경로·절차 부분만 완료했다.
