# 04 — `IAAS-FIELD-ENV-PRECHECK-01` 사전 환경 점검 (읽기 전용)

- **작업 ID**: `IAAS-FIELD-ENV-PRECHECK-01` (연계 패치: `IAAS-EXEC-READY-R12-PATCH-01`, Astra Handover v14.39 §11.2)
- **실행 시각**: 2027-01-01 21:05 KST (관측 창 20:55~21:05 KST)
- **범위**: **읽기 전용 사실 기록**. 운영 VM(`dart2`) SSH 읽기 전용 명령, 로컬 패키지 파일, GitHub 읽기 전용 API만 사용.
- **경계**: `iaas_only = true` · `d03_mixed = false` · `approval_issued = false` · `real_execution = BLOCKED` · VM 파일 쓰기 0 · 서비스 변경 0 · 사용자/방화벽 변경 0 · GitHub 쓰기/App 변경 0 · 외부 AI 모델 호출 0 · 비밀값 열람·출력 0
- **동시 작업 주의**: 청소 작업자(`handoffs/🧹-오라클-vm-승인-항목-디스크-정리`)가 승인된 임시 파일을 제거 중이므로 `/tmp` 감사 디렉터리 내용·디스크 크기 변동은 무시하고 판정했다.
- **기계 판독 원문**: `04-ENV-PRECHECK-01.json`

## 1. 판정 매트릭스 (총 9항목)

| # | 항목 ID | 상태 | 한 줄 판정 |
|---|---|---|---|
| 1 | `zero_additional_charge_enforcement` | **UNVERIFIED** | ChatGPT Business 결제·추가 과금 차단은 계정 UI 밖에서 검증 불가. CLI에 지출 하드캡 플래그 없음. 같은 계정의 `codex-watch` 활성. |
| 2 | `remaining_usage_and_metering` | **UNVERIFIED** | 실시간 잔여량 조회 명령/API 없음(모델 호출 없이 불가). HK 2027-01-01 진술(블라인드 감사 1회 = 5시간 창 10% · 주간 2%)만 기록. 호출별 토큰 사용량은 `watch.log`에서 관측 가능. |
| 3 | `os_and_watcher_isolation_feasibility` | **CHANGE_REQUIRED** | 단일 계정 `opc` + `sudo (ALL) NOPASSWD:ALL` + 모든 서비스·감시기가 같은 `opc` → OS 경계 미강제. `bwrap 0.6.3`(`--unshare-net`·`--unshare-user`)은 실행 가능. `codex-watch.service` active, 감시 디렉터리 2곳, 마지막 활동 2026-12-26. |
| 4 | `cli_analytics_telemetry_enforcement` | **VERIFIED** | `codex-cli 0.178.0`. `~/.codex/config.toml` 부재 · `/etc/codex` 부재 · 관련 환경변수 0건. 도움말에 analytics/telemetry 플래그 없음. `--ignore-user-config`·`--ephemeral`·`--disable <FEATURE>` 확인. `installation_id` 파일은 존재. |
| 5 | `external_egress_enforcement` | **CHANGE_REQUIRED** | firewalld `public` 존이 http·https·ssh 등 허용, iptables filter 정책 INPUT/FORWARD/**OUTPUT 모두 ACCEPT** → egress 미차단. `bwrap --unshare-net`은 loopback만 보임(rc=0)으로 사용 가능. |
| 6 | `independent_collector_and_evidence_store_feasibility` | **CHANGE_REQUIRED** | VM 앱 디렉터리 전부 `opc` 소유, `opc`는 sudo로 root 승격 가능 → 비-Pickle-writable 경로 없음. 외부 `rhk103-iaas-lab/iaas-evidence`는 비공개·빈 저장소·워크플로 0이지만 Pickle integration에 push 권한 표시. |
| 7 | `actual_hk_decision_authority_resolution` | **CHANGE_REQUIRED** | 실환경 HK 권한 원장 없음(`HK_AUTHORITY_LEDGER = NOT_AVAILABLE_IN_REAL_ENV`), VM 검색 0건. 현재 HK 결정은 채팅 발화 + GitHub `rhk103` 계정 커밋·문서 기록에만 의존. |
| 8 | `real_input_sensitive_scan_readiness` | **UNVERIFIED** | 패키지 스캐너(`src/sensitive_scan.py`, 20종 패턴)는 존재·동작(패키지 메타데이터 한정). VM에는 별도 스캔 스크립트 0건, `sqlite3` CLI 미설치. `/tmp/codex-blind-audit-20270101`은 관측 시 21개 항목만 남고 DB 스냅샷 없음(청소 작업 중). 실제 입력 스캔 미실행. |
| 9 | `track_a_pickle_app_dependency_check` | **VERIFIED** | `rhk103/dart`는 개인 네임스페이스·비공개. 워크플로 3개 모두 self-hosted VM runner, `rhk103-iaas-lab` 참조 0건(파일 grep 0, 코드 검색 0). VM runner `oracle-dart2`도 `rhk103/dart` 등록. 조직 `rhk103-iaas-lab`은 저장소 2개(`iaas-sim`, `iaas-evidence`)뿐. 조직 Actions:Disable 진술은 API 403으로 독립 재확인 불가. |

**집계: VERIFIED 2 · UNVERIFIED 3 · CHANGE_REQUIRED 4 (총 9)**

## 2. 항목별 실측 근거

### 1) `zero_additional_charge_enforcement` — UNVERIFIED
- `codex --help`·`codex exec --help` 전체 명령/옵션 목록에 billing·quota·usage·spend limit 명령·플래그 없음.
- 환경변수 이름 중 `codex|openai|otel|telemetry|analytics|proxy|do_not_track` 계열 **0건**. `~/.codex/config.toml`·`/etc/codex` 없음.
- `codex-watch.service` active, `User=opc`, `~/.codex/auth.json`(600, 내용 미열람) 공유 → 같은 계정 사용 경로가 파일럿 가드 밖에 존재.
- 오프라인 가드의 `additional_charge_ceiling_microusd = 0`·`BUSINESS_REMAINING_USAGE = UNVERIFIED` preflight 차단은 합성 소프트웨어 통제이며 계정 결제 한도의 증명이 아님.
- **다음 단계**: HK가 ChatGPT Business 관리 콘솔의 요금제·추가 과금/상한 화면을 직접 확인해 증빙, 또는 같은 계정 사용원(`codex-watch`) 격리는 별도 승인.

### 2) `remaining_usage_and_metering` — UNVERIFIED
- `codex --help` 명령 목록에 usage/quota/limits 조회 명령 없음.
- `watch.log` 마지막 줄(2026-12-26 14:43:13 GMT, `seq=362 rc=0`): `usage={"input_tokens": 275044, "cached_input_tokens": 220567, "cache_write_input_tokens": 0, "output_tokens": 2584, "reasoning_output_tokens": 645}` → 호출별 토큰 계량은 관측 가능.
- HK 2027-01-01 진술: 블라인드 감사 1회 = 5시간 창 10% · 주간 창 2% (이번 점검에서 독립 재측정 안 함).
- 승인 상한 4종은 전부 `null` 유지, Business usage 단위 등가성 미검증.

### 3) `os_and_watcher_isolation_feasibility` — CHANGE_REQUIRED
- `id`: `uid=1000(opc) gid=1000(opc) groups=1000(opc),4(adm),190(systemd-journal)`. 대화형 계정은 `root`와 `opc`뿐, 별도 감사자 계정 없음.
- `sudo -n -l`: `(ALL) NOPASSWD: ALL`. `/etc/sudoers.d/90-cloud-init-users`: `opc ALL=(ALL) NOPASSWD:ALL`.
- `bwrap`: `/usr/bin/bwrap` · `bubblewrap 0.6.3-1.el9_9.1.aarch64`. `bwrap --unshare-net --ro-bind / / /usr/sbin/ip -br link` → `lo UNKNOWN <LOOPBACK,UP,LOWER_UP>`, rc=0. `bwrap --unshare-user --ro-bind / / /bin/true` rc=0.
- `codex-watch.service`: active·enabled, `MainPID 3644645`, `User=opc`, `WorkingDirectory=/home/opc/codex-collab`, `ExecStart=/usr/bin/python3 /home/opc/codex-collab/watch.py`, 2026-12-18 16:09:14 GMT부터 가동, `NRestarts=0`. systemd 타이머·opc crontab 트리거 0.
- `watch.py` 실행 인자: `codex exec --skip-git-repo-check --sandbox workspace-write --config approval_policy="never" -C /home/opc/dart-collab --add-dir /home/opc/codex-collab --add-dir /home/opc/.codex/skills --add-dir /home/opc/dart -c model_reasoning_effort="high" -c sandbox_workspace_write.network_access=true --json -o <last>`.
- 감시 디렉터리: `/home/opc/dart-collab/to-codex/`, `/home/opc/dart-collab/from-muse/`(최상위 일반 파일만; `status.json` 제외). 마지막 `watch.log` 기록 2026-12-26 14:43:13 GMT, `to-codex` 최신 파일 mtime 2026-12-26 14:42 UTC → 이후 신규 활동 0.
- 다른 서비스(`dart-collab`·`dart-monitor`·`dart-collab-ghsync`·runner `oracle-dart2`)도 모두 `User=opc`. `claude-watch.service`는 inactive(dead).
- **다음 단계(별도 승인)**: 별도 실행 계정 또는 bwrap 래퍼, `opc` sudo 제한, `codex-watch`의 같은 계정·자격증명 공유 분리.

### 4) `cli_analytics_telemetry_enforcement` — VERIFIED (현재 상태 기준)
- `codex --version` → `codex-cli 0.178.0` (npm `@openai/codex` 0.178.0).
- `~/.codex/config.toml` 없음 · `/etc/codex` 없음 · `/etc/environment` 비어 있음 · `/etc/profile`·`profile.d`·`bashrc`·`profile` 내 CODEX/OPENAI/OTEL/TELEMETRY/ANALYTICS/PROXY 환경변수 0건 · 현재 셸 환경변수 이름 0건.
- `codex --help`·`codex exec --help` 전체에서 analytics/telemetry/otel 전용 플래그 없음. 확인된 관련 옵션: `--ignore-user-config`, `--ephemeral`, `--disable <FEATURE>`, `--strict-config`, `-s/--sandbox read-only`, `--skip-git-repo-check`.
- `~/.codex`에 `installation_id`(36B), `state_5.sqlite`, `thread_history_1.sqlite`, `logs_2.sqlite`, `sessions/` 존재(파일명·크기만 확인).
- **한계**: 전용 옵트아웃 플래그는 도움말에 없고 `installation_id`가 존재하므로 "영구 분석 설정 0건" 상태 확인으로 한정. 파일럿은 `env -i` 최소 allowlist + `--ignore-user-config` + `--ephemeral` 조합으로 고정.

### 5) `external_egress_enforcement` — CHANGE_REQUIRED
- `systemctl is-active firewalld` → active, enabled. `firewall-cmd --state` → running, `--list-all`: zone `public (active)`, interface `enp0s6`, services `dhcpv6-client http https ssh`, ports 없음, rich rules 없음.
- `iptables -S` filter: `-P INPUT ACCEPT`, `-P FORWARD ACCEPT`, `-P OUTPUT ACCEPT` + OUTPUT에 OCI BareMetalInstanceServices 메타데이터 서비스 대역 예외 체인만 존재. `nftables` 패키지 설치(테이블 `ip filter`는 iptables-nft 관리).
- `bwrap --unshare-net` → loopback만 표시, rc=0.
- `codex-watch`가 띄우는 codex에는 `sandbox_workspace_write.network_access=true` 명시 → 감시기 경로 네트워크 열림.
- **다음 단계(별도 승인)**: 파일럿 프로세스에 `bwrap --unshare-net` 또는 승인된 전용 egress 통제 적용, `codex-watch` 경로의 network_access 분리.

### 6) `independent_collector_and_evidence_store_feasibility` — CHANGE_REQUIRED
- 권한: `/home/opc` 700 opc:opc, `/home/opc/dart-collab`·`/home/opc/dart`·`/opt/dart-collab`·`/opt/dart-monitor`·`/home/opc/codex-collab` 755 opc:opc, `/srv` root:root 빈 디렉터리, `/var/log` root:root 755. `opc`의 sudo 전체 권한으로 root 소유 경로도 접근 가능.
- 수집기 전용 사용자·디렉터리·권한 원장 파일 검색 0건.
- `rhk103-iaas-lab/iaas-evidence`: private, default branch `main`, 내용 응답 "This repository is empty"(404), 워크플로 0. `permissions` 블록에 `push=true`·`admin=true`(Pickle integration 기준).
- `bwrap --ro-bind / /`로 읽기 전용 뷰는 가능하나 원본 소유자가 `opc`라 샌드박스 밖 `opc` 프로세스는 쓰기 가능.
- **다음 단계(별도 승인)**: 전용 수집 계정·root 소유 append-only 경로 + sudo 제한, 또는 외부 통제 계정이 소유한 증거 저장소.

### 7) `actual_hk_decision_authority_resolution` — CHANGE_REQUIRED
- `06-HK-DECISION-CARD-R1.2.md`: `HK_AUTHORITY_LEDGER = NOT_AVAILABLE_IN_REAL_ENV`(합성 시험 원장만 사용 — 실환경 최종 인수 비활성).
- VM 검색(`/home/opc/dart-collab`, `/home/opc/codex-collab`, `/opt/dart-collab`)에서 실제 권한 원장 파일 0건. `src/budget_guard.py`에는 오프라인 시험 전용 `make_synthetic_hk_authority_entry`(`synthetic_only=True`)만 존재.
- 실제 전이는 신뢰 원장이 없으면 `HK_AUTHORITY_LEDGER_UNAVAILABLE`로 `FAIL_CLOSED`.
- 현재 HK 결정 확인 방식: 채팅 발화 + GitHub `rhk103` 계정 커밋·문서(계정 소유 기반). 서명·독립 보관 원장 없음.
- **다음 단계(별도 승인)**: 실환경 HK 권한 원장(서명·독립 보관) 도입 전까지 실환경 `PILOT_ACCEPTED`는 `FAIL_CLOSED` 유지.

### 8) `real_input_sensitive_scan_readiness` — UNVERIFIED
- 패키지 `src/sensitive_scan.py`: 정규식 20종 패턴(`scan_package`·`scan_text`). `05-SENSITIVE-SCAN.json`은 패키지 파일 전수 스캔 `PASS_0_HITS`(합성·메타데이터 한정).
- VM 검색 `*sensitive*|*scan*|*pii*` 0건. `python3 3.9.25`·`jq` 있음, `sqlite3` CLI 미설치.
- `/tmp/codex-blind-audit-20270101`: 2027-01-01 11:59 UTC 관측 시 21개 항목, 이전 기록의 DB 스냅샷(`dart-ro-*.sqlite`) 없음(청소 작업 진행 중), 소스 스냅샷 디렉터리 mode 555. 내용·행 미열람.
- 패키지 스캐너는 메타데이터용이며 수백 MB 급 실제 DB 스냅샷 스캔 성능·커버리지 미검증.
- **다음 단계**: 실제 입력 사본 보존 여부 HK 결정 후 별도 승인으로 실제 입력 스캔 실행·기록.

### 9) `track_a_pickle_app_dependency_check` — VERIFIED
- `gh repo view rhk103/dart`: private=true, defaultBranchRef=main, nameWithOwner=`rhk103/dart`(개인 네임스페이스).
- 워크플로 3개: `CI`(`.github/workflows/ci.yml`, active), `DART Public Disclosures Collector`(`.github/workflows/dart-collector.yml`, disabled_manually), `Deploy to Oracle Cloud`(`.github/workflows/deploy-oracle.yml`, active). 모두 `runs-on: [self-hosted, linux, arm64]`.
- 3개 워크플로 본문 grep `iaas|lab|pickle` → **0건**. GitHub 코드 검색 `rhk103-iaas-lab repo:rhk103/dart` → `total_count = 0`.
- VM `/opt/actions-runner/.runner`: `agentName: oracle-dart2`, `gitHubUrl: https://github.com/rhk103/dart` → 개인 저장소 러너.
- 조직 `rhk103-iaas-lab` 존재, 저장소 2개: `iaas-sim`(private, `env_policy.json`·`env_verify.py`·`synthetic_fixture.json`), `iaas-evidence`(private, 빈 저장소, 워크플로 0).
- `gh api orgs/rhk103-iaas-lab/actions/permissions` → HTTP 403(`Resource not accessible by integration`) → HK 진술(`Actions: Disable`)은 API 독립 재확인 불가로 기록. `iaas-evidence` 메타데이터 `permissions`의 `push=true`는 HK 진술(Pickle App read/write)과 정합.
- **결론**: `rhk103/dart` 및 활성 워크플로는 `rhk103-iaas-lab`에 의존하지 않음.

## 3. 경계 요약

```text
scope = READ_ONLY_FACTS_ONLY
iaas_only = true
d03_mixed = false
approval_issued = false
real_execution = BLOCKED
vm_changes = 0
vm_service_changes = 0
vm_file_writes = 0
github_writes = 0
external_ai_model_calls = 0
secret_values_printed = 0
status_counts = VERIFIED 2 / UNVERIFIED 3 / CHANGE_REQUIRED 4
```
