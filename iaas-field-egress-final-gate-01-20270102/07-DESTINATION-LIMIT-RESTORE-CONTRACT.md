# 07 — 목적지 준비 · 상한 계측 · 복원 계약 (작업 `IAAS-FIELD-EGRESS-FINAL-GATE-01`)

> 지배 사건 `IAAS-FIELD-ENV-BOUNDARY-01` · 기준선 `IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH` (`a9f89f6d093cfcb1079cdd5ed9a028112a3b9f1b`) · Astra v14.50 `PATCH-G01` 반영.
> 이 문서는 실제 실행(승인 후) 전에 고정되는 **승인 집행 순서 · 목적지 준비 · 상한 계측 범위 · 복원 계약**이다. 오프라인 합성 하네스에서 반례→수정 후 거부/성공으로 검증했으며, 실제 VM·DNS·nft·네트워크 호출은 0회다.

## 1. 단일 승인 집행 순서 (실제 카드 = 합성 E2E 동일)

```text
결정 A 적용 (apply-option-b: 헬퍼·빈 allowlist 템플릿·기본 차단 nft 테이블 init·sudoers·execution-context 게시)
→ 기본 외부 통신 차단 상태 확인 (allowlist 호스트 0, approved4/6 빈 집합, helper verify verified=yes hosts=0)
→ 결정 B 검증·단일 소비 (verify-hk-decision --decision-type FIELD_EGRESS_APPROVAL --action-required field-egress-probe --consume → 고정 egress-approval-context.json)
→ 승인된 범위에 따른 목적지 준비 (iaas-egress-allow prepare — 소비된 결정 B 컨텍스트의 approved_egress_destinations 호스트만)
→ 정책 적용·검증 (prepare 내부: nft set flush+add, 구조·집합 내용 verify, 준비 증거 fsync)
→ 단일 프로브 시작 (probe-claim → PROBE_STARTED)
→ 보고서 생성·종료 결속 (aggregator → 보고서 → probe-finish: PROBE_FINISHED·report_sha256·계수 기록)
→ 원장 기록 (iaas-governed-bind: 보호 종료 상태↔보고서 원본 대조 → collector append/verify/head/readback)
→ 승인 범위에 따른 차단 상태 복원 및 증거 보존 (iaas-egress-allow restore: 집합 flush·빈 allowlist·구조 검증·복원 증거 fsync)
```

### 1-1. 결정 A만으로 외부 허용 정책을 준비할 수 없음 (PATCH-G01-1)

| 단계 | 허용/거부 | 메커니즘 |
|---|---|---|
| 결정 A `apply-option-b` | 기본 차단만 | 설치 산출물 중 `egress-allowlist.conf.template`은 **주석만 있는 빈 목록**이고 `iaas-egress-allow init`은 호스트 0개로 `inet iaas_egress`(approved4/6 빈 집합, `meta skuid iaas-audit ip daddr @approved4 tcp dport 443 accept` 2룰 + `counter drop`)를 만든다. 외부 허용 주소 없음. |
| 결정 B 소비 이전 `refresh`/`verify`/`init` 호스트 설정 | **거부 rc13 `E_ALLOWLIST_NOT_APPROVED_BY_DECISION_B`** | 설정에 호스트가 하나라도 있으면 `gate_hosts_decision_b match`가 소비된 `FIELD_EGRESS_APPROVAL` 결정 B의 고정 컨텍스트와 소비 기록을 확인한다. 컨텍스트/소비 기록 없음(`DECISION_B_EGRESS_CONTEXT_MISSING` 등), 호스트 집합 불일치(`HOST_SET_MISMATCH`) 거부. 정책·테이블·설정 무변경. |
| 결정 B 소비 이전 `prepare` | **거부 rc13** | `gate_hosts_decision_b fromctx`가 컨텍스트 부재로 거부. 호스트 해석·설정 쓰기·nft 변경 전에 중단. |

### 1-2. 목적지 준비 `prepare`의 검증 사슬 (PATCH-G01-2/3)

`sudo -n /usr/local/sbin/iaas-egress-allow prepare` (인자 없음, 고정 경로만):

1. 테이블 존재·구조 검증(없거나 변조 → rc8 FAIL_CLOSED, 기본 차단 유지).
2. 고정 egress 승인 컨텍스트 `<prefix>/etc/iaas/egress-approval-context.json`(심링크 거부, production은 root 소유·group/other 쓰기 불가) 파싱:
   `schema=iaas.egress_approval_context.1`, `decision_type=FIELD_EGRESS_APPROVAL`, `verified_action=field-egress-probe`.
3. 고정 소비 기록 `<prefix>/var/lib/iaas-decisions/consumed/<decision_id>.consumed.json`의 **바이트 sha256 == 컨텍스트 `consumption_file_sha256`**, 레코드의 `decision_id/decision_type/verified_action/decision_sha256/case_id/execution_id/target_host`가 컨텍스트와 일치, `target_host == measure(/etc/machine-id)` 와 일치.
4. 승인 목적지 검증: 각 항목 키가 정확히 `{host, protocol, port}`, 호스트는 소문자 FQDN, `protocol=tcp`, `port=443`(nft 정책이 TCP 443만 허용). 하나라도 어긋나면 `DECISION_B_DESTINATION_NOT_PREPARABLE` rc13.
5. **호스트는 컨텍스트의 승인 목적지 집합에서만 파생**한다. 설정 파일에 임의 호스트를 추가하면 `refresh`가 `HOST_SET_MISMATCH` rc13로 거부한다(목적지 확대 금지).
6. 해석 단계는 host 측 `getent ahostsv4/6`을 승인 호스트에만 사용하고, 반환 주소는 global unicast만 허용(비-global rc10 `E_ALLOWLIST_NON_GLOBAL`, 미해석 rc11 `E_ALLOWLIST_UNRESOLVED`). 어느 실패도 설정 파일을 쓰기 전에 중단하거나, 쓰기 후 `nft -f`/사후 검증 실패 시 이전(빈) 설정으로 **되돌리고** rc14 `E_DESTINATION_PREPARE_FAILED`로 종료 → 기본 차단 유지.
7. 성공 시 root 소유 allowlist 설정(0640 root:iaas-audit)을 원자적으로 쓰고, nft 집합 flush+add 후 구조·집합 내용을 재검증하고, `prepared` 증거를 `<evidence>/egress-preparation/prepare-<EXEC>-<UTC>.json`에 fsync로 남긴다(파일 fsync + 디렉터리 fsync 실패 시 이전 설정 복원·rc14).

`verify-boundary-negatives.sh --stage field-egress`는 컨텍스트·스크립트 sha·정책 canonical sha·시간창 검증 뒤, **probe-claim 이전에** `sudo -n iaas-egress-allow prepare`를 호출한다. prepare 실패 시 rc16 `E_DESTINATION_PREPARE_FAILED`로 연결 0회 종료하고, 준비된 정책이 적용됐는데 claim 또는 그 이전 단계에서 중단되면 EXIT 정리에서 `restore`로 기본 차단으로 되돌린다.

### 1-3. 호스트 측 주소 확보 vs sandbox DNS 차단 구분 (PATCH-G01-3)

| 범위 | 관측/동작 | 증거에서의 표기 |
|---|---|---|
| sandbox (client zone) DNS | resolver 미제공·`/etc/resolv.conf` 미바인딩·`/etc/hosts` 핀 | `dns_scope.hosts_probe_observation=HOSTS_PINNED`, `dns_probe_observation=DNS_BLOCKED`, `resolv_conf_observation.present=false`, `dns_observation_status=OBSERVED_PINNED_ONLY`, `dns_scope=PINNED_HOSTS_ONLY` |
| host 측 정책 준비 주소 확보 | 소비된 결정 B의 승인 호스트에 한정해 host resolver `getent` 사용(호스트 로컬 캐시·resolver 정책에 따름) | `host_address_acquisition.source=HOST_SIDE_RESOLVER_GETENT_APPROVED_HOSTS_ONLY`, `approved_hosts`, `resolved_v4_count`, `resolved_v6_count`, `preparation_evidence_sha256` |
| 외부 DNS 요청 수 | **측정하지 않으며 0이라고 주장하지 않는다** | `host_side_external_dns_request_count=NOT_MEASURED_AND_NOT_CLAIMED`, `distinction=SANDBOX_DNS_BLOCKED_DOES_NOT_IMPLY_HOST_SIDE_DNS_REQUEST_COUNT_ZERO` |

- `PINNED_HOSTS_ONLY` 경계는 그대로 승계한다. 승인 목적지는 결정 B `approved_egress_destinations`(`chatgpt.com:443` tcp 1개)뿐이며, 미승인 호스트에 대한 DNS 조회나 정책 확대는 위 게이트가 차단한다.
- 준비 실패 시 확대 허용 없이 기본 차단 유지·중단한다.

## 2. 상한 계측·집행 범위 계약 (PATCH-G01-5)

`262,144 B` 상한을 은밀히 축소하지 않는다. 승인 카드의 실제 집행값은 `max_connection_attempts=6`, `max_transfer_bytes=262144`, `max_elapsed_seconds=600`, `max_http_requests=1`, `automatic_retry_count=0` 그대로다. 보고서 `field_egress_evidence.limits`에 범위를 명시한다.

| 상한 | 집행 지점 | 계측 범위 | 범위 밖 |
|---|---|---|---|
| `max_connection_attempts=6` | 승인 목적지 연결 시도 누적 카운터. 초과 시 연결 시도 **전** 중단(`LIMIT_EXCEEDED:max_connection_attempts`) | 승인 목적지에 대한 iaas-audit 연결 시도 2종: ① 최초 TCP 도달성 검사 ② 계수 프로브. 별도 음성 검사(loopback·미승인 IP 차단) 시도는 제외 | 별도 음성 검사 시도, 다른 uid 트래픽 |
| `max_transfer_bytes=262144` | 계수 프로브(`field_egress_probe.py`)가 connect 후 socketpair 릴레이로 **양방향 TCP 페이로드 바이트**(TLS 핸드셰이크 + HTTP)를 중계·계수하고 초과 즉시 중단(`TRANSFER_LIMIT_EXCEEDED`) | `transfer_measurement_scope=TCP_PAYLOAD_BYTES_RELAYED_BOTH_DIRECTIONS_TLS_HANDSHAKE_AND_HTTP_EXCLUDING_IP_TCP_HEADERS`, `enforcement_scope=COUNTED_PROBE_RELAYED_TCP_PAYLOAD_ONLY` | **VM NIC 전체 바이트는 제한·계측 대상이 아님**(`vm_nic_total_bytes_scope=VM_NIC_TOTAL_BYTES_NOT_LIMITED_NOT_MEASURED`): IP/TCP 헤더, 재전송, TLS 기록 오버헤드, 다른 uid·다른 프로세스 트래픽 |
| 최초 TCP 도달성 검사와 계수 프로브의 관계 | 도달성 검사는 연결 시도 #1(연결 시도 상한만 소비, 애플리케이션 페이로드 0, 계수 프로브가 아님). 계수 프로브는 연결 시도 #2(연결 1회·TLS 핸드셰이크·`GET /` 정확히 1회·리다이렉트 미추종·재시도 0) | `probe_connection_attempts=1`, `http_requests_used == redirect_control.http_requests_issued` | 도달성 검사 바이트는 전송량 상한에 산입하지 않음(`reachability_check_scope=FIRST_TCP_CONNECTIVITY_CHECK_COUNTS_TOWARD_MAX_CONNECTION_ATTEMPTS_ONLY_NO_APPLICATION_PAYLOAD_NOT_COUNTED_IN_TRANSFER_BYTES`) |
| `max_elapsed_seconds=600` | `PROBE_STARTED_AT`→`PROBE_COMPLETED_AT` 전체 기한, 남은 기한을 프로브에 전달 | `elapsed_scope=PROBE_STARTED_AT_TO_PROBE_COMPLETED_AT` | — |
| `max_http_requests=1` / `automatic_retry_count=0` | 계수 프로브 `GET /` 1회, `Location` 미추종, 자동 재시도 0 | `http_request_scope=GET_ROOT_ONLY_ONE_CONNECTION_NO_REDIRECT_NO_RETRY` | — |

위 범위 필드가 모두 기록되어 있고 `limit_enforcement=ENFORCED_AND_OBSERVED`일 때만 기술 판정 `PASS_REAL_EGRESS_SCOPE_ONLY`가 가능하다(수집기·결속기가 같은 규칙으로 재계산).

## 3. 종료 후 복원 계약 (PATCH-G01-4)

`sudo -n /usr/local/sbin/iaas-egress-allow restore`(인자 없음 — 권한을 줄이는 방향만 가능):

1. 테이블 존재·구조 검증(없거나 변조 → rc8 FAIL_CLOSED).
2. 기존 설정에서 제거 대상 호스트 목록을 기록(`hosts_removed`).
3. allowlist 설정을 주석만 있는 빈 기본차단 설정으로 원자적 교체(fsync).
4. `nft -f -`로 `approved4`/`approved6` 집합 flush(`flush set ...`) — 외부 허용 주소 0.
5. `verify_table_state "" "" full`로 빈 집합 구조·내용 검증. 실패 시 rc15 `E_EGRESS_RESTORE_FAILED`(성공 보고 없음).
6. `<evidence>/egress-restore/restore-<EXEC>-<UTC>.json`을 fsync로 보존:
   `schema=iaas.egress_restore.1`, `case_id/execution_id/decision_id/decision_sha256/egress_context_sha256`, `hosts_removed`, `allowlist_conf_sha256_after`, `approved_sets_flushed=true`, `default_deny_verified=true`, `nft_structure_verified=true`, `durability_verified=true`, `recovery_required=false`.
   증거 파일/디텍터리 fsync 실패 시 rc12 `E_EGRESS_RESTORE_RECOVERY_REQUIRED`(`durability_verified=false`, `recovery_required=true`).
7. 실행 위치: **원장 기록(append/verify/head/readback) 이후**. 원장 레코드는 복원 후에도 불변(재검증 head 동일). verify 정리 트랩은 준비 후 claim 실패 시 자동 restore로 허용 잔존을 막는다.
8. 실패·중단(outcome `PROBE_ABORTED_*`)의 경우에도 증거 보존 후 같은 restore 절차를 수행한다(기본 차단 복귀).

## 4. 결정 A/B 보조 행위별 승인 근거 (PATCH-G01-6)

| 행위 | 실행 주체 | 승인 근거 | 범위·한계 |
|---|---|---|---|
| `apply-option-b` (설치·기본 차단 init) | opc (sudo) | **결정 A** `allowed_actions` | 헬퍼 설치, 빈 allowlist 템플릿(0640), `inet iaas_egress` 빈 집합 init, sudoers, `/etc/iaas/execution-context.json`, apply report. 외부 연결 0. `field-egress-probe` 금지. |
| 기본 차단 상태 확인 (`iaas-egress-allow verify/status`) | iaas-audit (sudo) | **결정 A**(설치·검증 보조; 읽기 전용 관측) | 상태 관측만. 정책 변경·외부 연결 없음. `verify`는 호스트 0개(빈 목록)에서 gate 없이 구조·빈 집합 일치만 확인. |
| 결정 B 검증·단일 소비 (`verify-hk-decision --consume`) | opc (sudo) | **결정 B** 발급·소비 절차(단일 사용) | 서명된 FIELD_EGRESS_APPROVAL 검증, root 소비 기록 1회 생성, 고정 egress 컨텍스트 게시. 외부 연결 0. |
| `iaas-egress-allow prepare` (목적지 준비·정책 적용·검증) | iaas-audit (sudo) | **결정 B** `allowed_actions=[field-egress-probe]`의 준비 단계 | 소비된 결정 B 컨텍스트의 승인 호스트(tcp/443)만. 미승인 호스트·확대 불가. 실패 시 기본 차단 유지. |
| `verify-boundary-negatives --stage field-egress` (계수 프로브 1회) | iaas-audit | **결정 B** `field-egress-probe` | 승인 목적지 연결 시도 ≤6(도달성 1 + 계수 프로브 1), 전송 ≤262144 B(계수 페이로드), 경과 ≤600 s, `GET /` 1회, 재시도 0, 자격증명 0, 모델 요청 0. |
| `probe-claim` / `probe-finish` / `probe-state` | iaas-audit → root collector | **결정 B**의 단일 실행·종료 결속 보조 (수집기 보호 상태) | `probe-claim`은 소비 기록·고정 컨텍스트 재검증 후 `PROBE_STARTED` 1회만(재시도·병렬 거부). `probe-finish`는 `PROBE_FINISHED` 1회 전이. `probe-state`는 최소 상태 요약만. 입력 파일은 고정 접수 영역의 정상 0600 파일만. |
| `collector-append` + 결속기 (`iaas-governed-bind.py`) | opc (binder) → sudo collector | **결정 A** `allowed_actions`의 `collector-append` | 원장 이벤트 1건 append·verify·head·readback. 결정 B는 `collector-append`를 금지하므로 원장 기록 권한은 A에서만 유래한다. 자동 재append 없음. |
| `iaas-egress-allow restore` | iaas-audit (sudo) | **결정 B** `rollback_and_preservation_scope=EXISTING_ROLLBACK_AND_EVIDENCE_PRESERVATION_CONTRACT_UNCHANGED` (기존 롤백·증거 보존 계약) + 최소 권한 원칙(권한 축소 방향만) | 외부 허용 집합 제거·빈 설정·구조 검증·복원 증거 보존만. 확대 불가. |
| 기존 rollback/증거 보존 (`rollback.sh`·형식 증거 아카이브) | 기존 계약 | 결정 A·B 공통 기존 계약 무변경 | 기존 롤백·보존 계약은 바이트 무수정(`rollback.sh` 해시 기준선 동일). |
