# 01 — 감사 검토 요청: `IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH` (Astra v14.49 통합 보완 5건 + 카드 기반 오프라인 E2E 리허설)

**표준 문구: 안전 경계 유지 + 비차단 분리 + 실가동 최단 경로**

- 요청 대상: Astra (Handover v14.49 `IAAS-FIELD-EGRESS-EXEC-READY-R1` 회신의 통합 경로 보완 5건 및 소형 보완 검토)
- 근거: `/workspace/iaas-interop/inbox/IAAS-FIELD-EGRESS-EXEC-READY-R1/reply-raw.txt` (v14.49) · HK 승인 `[#187697]` ①번
- 작업 성격: **오프라인 전용 · 무호출 · `$0`**. 실 VM(`iaas-osval-01`/`dart2`) 접속·변경 **0회**, 외부 AI/DNS/HTTP 호출 **0회**(실제 `chatgpt.com` 미접속), 추가 과금 **`0 microusd`**, GitHub/공개 저장소 게시 **0회**(로컬 패키지 조립까지만), `approval_issued=false`.
- 기준선 패키지 `iaas-field-egress-exec-ready-r1-20270102/` **무수정**. 같은 폴더에 새 패키지 `iaas-field-egress-exec-ready-r1-patch-20270102/`로 작성.

## 1. 결과 요약

| 게이트 | 결과 |
|---|---|
| 통합 5건(R1-B01~B05) + 소형 2건(R1-M01/M02) 각각 **수정 전 반례 → 수정 후 PASS** | **7/7 구현 · 신규 `test_n18_exec_ready_r1_patch.py` 8/8 PASS** |
| **카드 기반 오프라인 E2E 리허설** (배송된 unsigned 템플릿 A/B 그대로 → 서명 → 소비 → apply → egress 소비 → 단일 시작 claim → 계수 프로브 → 26검사 24P/2F raw FAIL 보존 → scoped PASS → report → binder → 원장 append/verify/head → readback → PROBE_FINISHED, 2회 시작 차단 포함) | **PASS** (`logs/card-driven-offline-e2e-transcript.txt`) |
| 기존 회귀 보존 | **207/207 PASS** (0 FAIL / 0 ERROR / 0 SKIP) |
| 전체 회귀 | **215/215 PASS** (`logs/results.json`, `logs/test-run.log`) — 5분할 실행·모듈 순서 합산, `part_run_integrity`: duplicate_ids=0, union_total=215, mutually_exclusive=true |
| `bash -n` / `py_compile` / JSON parse / `ARTIFACT-MANIFEST.sha256` 10/10 | **ALL_SYNTAX_AND_MANIFEST_OK** (`logs/syntax-check.log`) |
| 민감정보 스캔(20 패턴 + 8 custom) | **`PASS_0_HITS`**, `total_hits=0` (`05-SENSITIVE-SCAN.json`) |
| `SHA256SUMS.txt` | 전건 `sha256sum -c` **OK** |

- 패키지: `/workspace/downloads/iaas-field-egress-exec-ready-r1-patch-20270102/`
- 식별자: **지배 케이스 `case_id=IAAS-FIELD-ENV-BOUNDARY-01`** (카드·결정 템플릿·보고서·수집기·결속기·소비 기록·egress 컨텍스트 전부 동일) / **작업·패키지 `work_id=package_id=IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH`** (보고서 `work_id`/`package_id`, 결정 `target.package`).
- `ARTIFACT-MANIFEST.sha256` sha256: **`dd1024faa3ef633473b95428208ff4826a3b4e17464c7fa9a286837c7c2104b3`** (10개 설치 산출물, 변경 4파일: `verify-hk-decision.sh`, `verify-boundary-negatives.sh`, `iaas-collector.py`, `sudoers-iaas-audit`; 나머지 6파일 기준선과 바이트 동일)
- `04-GOVERNED-LEDGER-BINDING/iaas-governed-bind.py` sha256: `4f51df29552c3af430d8278558fec2a2b4f53361846f0287893f5b18e7eeaa44`
- `02-SCRIPTS-PATCHED/hk-decision.schema.json` sha256: `fd559ec6f592b05f3382a49db5b0e09e88a4a8395bbbce1d473f492fb68ef34a` (`$schema` `iaas.hk_decision.schema.4`)
- `02-SCRIPTS-PATCHED/field-egress-probe-policy.json` sha256: `419649132722c363b8454a435cc25f34c1a980d100ee012d87bbb269aed168ca` (canonical doc sha = `a4d90577628b6a90f30cf2113760c9bbea3cd32653c988febdc3aed42b0fb5dd` = 결정 B 템플릿 `approved_probe_policy_sha256`)
- `06-DECISION-A-APPLY-TEMPLATE.unsigned.json` sha256: `0f478496cf541e034a8e413f80c0ab23ed7bc4a6a5d0096b74c21ce126e8f386`
- `06-DECISION-B-FIELD-EGRESS-TEMPLATE.unsigned.json` sha256: `087a3df66037173068803b6d5fed357c831df69deb29f283729f300f36d2c499`

## 2. 통합 5건 + 소형 보완 — 메커니즘 · 반례→PASS (`tests/cases/test_n18_exec_ready_r1_patch.py`)

| ID | v14.49 지적 요약 | 구현 메커니즘 | 반례(수정 전 동작 재현) → 수정 후 PASS |
|---|---|---|---|
| **R1-B01** | 승인 카드 `governed_case_id` ↔ 보고서·결속기·수집기 `case_id` 불일치 | 지배 케이스 ID `IAAS-FIELD-ENV-BOUNDARY-01` 하나로 통일: `06-DECISION-A/B` 템플릿 `case_id`, 템플릿→서명→소비→보고서(`case_id`)→egress 컨텍스트→수집기 소비 레코드→결속기 기본 `--case-id`→수집기 `probe-claim` 검증. 작업·패키지 ID는 별도(`target.package`, 보고서 `work_id`/`package_id`). verify `--case-id`가 컨텍스트와 다르면 **연결 전** rc4 `E_CASE_ID_MISMATCH`(프로브 호출 0, claim 파일 없음). 결속기는 보고서 case_id ≠ 대상이면 rc3 `EVIDENCE_RAW_CASE_MISMATCH`. 두 unsigned 템플릿이 schema v4를 그대로 통과하고 `target_manifest_sha256`/`approved_probe_script_sha256`/`approved_probe_policy_sha256`이 패키지 실측 해시와 일치. | `b01_case_id_split_refused_and_unsigned_templates_schema_valid`: 구 카드 케이스 `IAAS-FIELD-EGRESS-EXEC-READY-R1`로 보고서 → rc3 `EVIDENCE_RAW_CASE_MISMATCH` / 같은 케이스로 verify → rc4 `E_CASE_ID_MISMATCH`·프로브 0회. 통일된 케이스로는 E2E에서 보고서·소비·원장까지 PASS. |
| **R1-B02** | DNS·정책 유지 증거가 고정 성공값 | 고정 성공 필드 삭제(`sandbox_resolv_conf_present`, `hosts_pinned`, `verified_before/after`, `policy_lost` 등). `dns_scope`: `hosts_probe_observation`(HOSTS_PINNED/NOT_PINNED/UNKNOWN), `dns_probe_observation`(DNS_BLOCKED/DNS_RESOLVED/UNKNOWN), `resolv_conf_observation`({present: True/False/None, source}), 관측 조합으로만 `dns_observation_status=OBSERVED_PINNED_ONLY`·`dns_scope=PINNED_HOSTS_ONLY`. `tls_identity.observed_peer_ip`·`peer_ip_in_approved_pin_set`·`approved_pin_set_sha256`, `dns_scope`도 같은 peer/pin sha로 교차 일치. `policy_maintenance`: 실행 전/후 `verify`+`status` 관측 이미지 정규화 sha(`policy_before_sha256==policy_after_sha256`), 관측 불가 시 `POLICY_OBSERVATION_UNAVAILABLE`(`policy_lost_observed=null`), `continuous_policy_monitoring=CONTINUOUS_POLICY_MONITORING_NOT_VERIFIED` 고정. 기술 결과에 `probe_limits_verified`, `dns_observation_status`, `policy_maintenance_basis`, `continuous_policy_monitoring_verified=false` 추가, 수집기·결속기 동일 재계산. | `b02_dns_observation_counterexample_and_evidence_tamper_refused`: `TEST_BWRAP_DNS=resolved` 실 run → `dns_probe_observation=DNS_RESOLVED`, `resolv_conf_observation.present=null`, `dns_observation_status=NOT_VERIFIED`, `dns_scope_verified=false`, `DNS_SCOPE_NOT_VERIFIED` (고정 성공값이면 불가능). 이어서 검증된 증거를 변조(정책 변경/관측 불가/피어 미핀/pin sha 불일치)해 재계산 → 4종 모두 `NOT_VERIFIED`. |
| **R1-B03** | 상한이 문서·정책 해시에만 있고 코드 미집행 | ① `max_connection_attempts`: 승인 목적지 연결 시도 누적 카운터(도달성 1 + 계수 프로브 1 ≤ 6), 초과 시 연결 시도 **전** 중단(`LIMIT_EXCEEDED:max_connection_attempts`). ② `max_transfer_bytes`: 계수 프로브(`field_egress_probe.py`, verify 스크립트 내장)가 connect 후 socketpair 릴레이로 **모든 TCP 페이로드 바이트 양방향**(TLS 핸드셰이크+HTTP)을 중계·계수, 초과 즉시 중단(`TRANSFER_LIMIT_EXCEEDED`). ③ `max_elapsed_seconds`: 남은 기한을 프로브에 전달하고 프로브·오케스트레이터 모두 기한 준수, 초과 시 `ELAPSED_LIMIT_EXCEEDED`. ④ `max_http_requests=1`·`automatic_retry_count=0`: 스키마·검증기(rc11 `HK_FIELD_EGRESS_NONZERO_FORBIDDEN:automatic_retry_count`)·정책 문서·프로브가 `GET /` 1회·재시도 0 강제. 연결 전 스크립트 자기 파일 sha 실측(`E_PROBE_SCRIPT_SHA_MISMATCH` rc15)과 canonical 정책 sha 실측(`E_EGRESS_CONTEXT_POLICY_SHA_MISMATCH` rc4)을 승인값과 대조. 보고서 `limits.limit_enforcement != ENFORCED_AND_OBSERVED`이면 overall=FAIL·기술판정 NOT_VERIFIED(원 26검사 상태는 불변, `probe_limit_gate` 기록). | `b03_connection_attempt_limit_refuses_before_connect`: scope `max_connection_attempts=1` → 연결 1회만 사용, 두 번째 시도 **전에** 중단(계수 프로브 호출 0), `LIMIT_EXCEEDED:max_connection_attempts`, raw overall FAIL, 기술 NOT_VERIFIED, state `PROBE_ABORTED_LIMIT_EXCEEDED`. `b03_transfer_and_elapsed_limit_counterexamples`: 전송 300000>262144 → `LIMIT_EXCEEDED:max_transfer_bytes`; 경과 999>600 → `LIMIT_EXCEEDED:max_elapsed_seconds`, 각각 NOT_VERIFIED. `b03_real_counted_probe_enforces_limits_and_peer_pin`: **패키지 실물 계수 프로브**를 로컬 합성 TLS 서버에 대해 실행 — 정상 TLS+`GET /` 1회·요청 1건 PASS, 302 응답 **관측·미추종**(서버 요청 1건), 400KB 응답 → 4096 B 상한에서 `TRANSFER_LIMIT_EXCEEDED`(bytes_read<400000), 무응답 서버 → 1s 기한에 `ELAPSED_LIMIT_EXCEEDED`(dt<3s), pin 밖 피어 → `TLS_FAILED/peer_ip_not_in_approved_pin_set`, 정책 밖 목적지 → **소켓 0회** 거부. |
| **R1-B04** | 소비된 결정 B로 프로브 재실행 가능 | 수집기 신규 하위명령 `probe-claim <case> <claim.json>` / `probe-finish <case> <finish.json>` / `probe-state <case> <exec>` (sudoers `IAAS-*` 제한). `probe-claim`: root 전용 소비 레코드(`FIELD_EGRESS_APPROVAL`/`verified_action=field-egress-probe`/case/exec/decision sha/호스트)·고정 경로 egress 컨텍스트(sha 일치·소비파일 sha 일치·호스트 일치)·유효창을 재검증 → `flock`+`O_EXCL`로 `<evidence>/probe-executions/<egress_exec>.state.json`을 `PROBE_STARTED` 1회만 생성(재시작 rc8 `EVIDENCE_PROBE_ALREADY_STARTED`, verify rc15 `E_PROBE_SINGLE_EXECUTION`, 연결 0회). 미완료 `PROBE_STARTED`는 불확실 상태로 보존되어 새 시작 차단. `probe-finish`는 `PROBE_STARTED→PROBE_FINISHED` 단일 전이(outcome·한도 사유·report sha). verify는 claim **전** 창 만료(`E_PROBE_APPROVAL_WINDOW_EXPIRED` rc15; 수집기 rc9 `PROBE_CLAIM_APPROVAL_WINDOW_EXPIRED`) 거부. 결속기는 field-egress stage에서 probe 상태 파일이 있으면 결속+`PROBE_FINISHED` 요구(production은 부재도 거부). 수집기 중복 키: field-egress는 `(stage, case_id, execution_id, egress_execution_id)`로 보고서 바이트 제외 → 같은 실행의 **다른 관측 보고서**도 `EVIDENCE_EXECUTION_CONTEXT_DUPLICATE` rc9. | `b04_single_start_claim_parallel_expired_and_mismatch_refused`: 동일 claim 4중 병렬 → 정확히 1명 `PROBE_STARTED`, 3명 `EVIDENCE_PROBE_ALREADY_STARTED`, 미완료 상태 보존·재시도 차단. 만료 창 → verify rc15 `E_PROBE_APPROVAL_WINDOW_EXPIRED`·프로브 0회·claim 0회, collector rc9 `PROBE_CLAIM_APPROVAL_WINDOW_EXPIRED`. 스크립트 sha 불일치 → rc15 `E_PROBE_SCRIPT_SHA_MISMATCH`·프로브 0회. 정책 sha 불일치 → rc4 `E_EGRESS_CONTEXT_POLICY_SHA_MISMATCH`·프로브 0회. 소비 레코드 부재 → rc9 `PROBE_CLAIM_CONSUMPTION_RECORD_UNAVAILABLE`. E2E에서 같은 결정 B로 재실행 → rc15·`EVIDENCE_PROBE_ALREADY_STARTED`·계수 프로브 호출 1→1·상태 `PROBE_FINISHED` 보존. |
| **R1-B05** | append 미시도/실행 후 미기록/동기화 불확실 의미 구분 | 결속기 결과·오류에 항상 `append_invoked`, `append_commit_state`(NOT_COMMITTED/CONFIRMED/UNKNOWN), `append_recovery_basis`, `record_observed`, `ledger_chain_verified`, `durability_verified`, `recovery_required`, `original_append_error`, `auto_reappend_allowed=false` 기록. ① 수집기 사전 거부(rc2/3/4/6/8/9) → `APPEND_NOT_ATTEMPTED`/`NOT_COMMITTED`/`COLLECTOR_DEFINITIVE_PREWRITE_REJECTION` ② collector 호출 후 응답 불명확 + 원장이 **읽히고 체인 유효·부분행 없음·count/head 불변** → `APPEND_NOT_COMMITTED_AFTER_INVOCATION`/`NOT_COMMITTED`(rc6, `LEDGER_UNCHANGED_STABLE_NOT_COMMITTED`) ③ 동기화 오류 보고지만 원장에서 봉투 관측 → `APPEND_CONFIRMED`/`CONFIRMED`+`durability_verified=false`+`recovery_required=true`+원 오류 보존(이어서 verify/head/readback 수행) ④ 원장 판독 불가/부분 기록 → `APPEND_OUTCOME_UNCERTAIN`/`UNKNOWN`(rc7). 자동 재append 없음. | `b05_append_invocation_commit_durability_and_duplicate_report`: (a) 응답 rc7·원장 무변경 → rc6 `APPEND_NOT_COMMITTED_AFTER_INVOCATION`, `append_invoked=true`, `commit=NOT_COMMITTED`, `recovery_required=false` (b) 원장 기록 후 `EVIDENCE_DIR_SYNC_FAILED` rc7 → rc0 `APPEND_CONFIRMED`, `commit=CONFIRMED`, `record_observed=true`, `ledger_chain_verified=true`, `durability_verified=false`, `recovery_required=true`, `original_append_error={rc:7, EVIDENCE_DIR_SYNC_FAILED}`, seq1, `auto_reappend_allowed=false` (c) 부분행 원장 → rc7 `APPEND_OUTCOME_UNCERTAIN`/`UNKNOWN`/`LEDGER_UNREADABLE_OR_UNSTABLE` (d) 같은 field-egress 실행의 다른 보고서 → rc6 `EVIDENCE_EXECUTION_CONTEXT_DUPLICATE`(원장 1건 유지, `APPEND_NOT_ATTEMPTED`). 기존 n16/n17 append 시험 유지. |
| **R1-M01** | `ENOTDIR`을 미러 부재(ABSENT)로 처리 | 미러 부재 검사 `os.lstat` 분류에 `NotADirectoryError → PATH_STRUCTURE_INVALID:ENOTDIR → PROBE_ERROR`(부재 아님). ENOENT만 `ABSENT` PASS. | 기존 `test_n17 r02_auth_mirror_*` 회귀 전건 PASS 유지, b01·b04에서 컨텍스트 거부 전 연결 0회 확인. |
| **R1-M02** | 2xx에서 3xx 리다이렉트 런타임 분기 미관측 | `redirect_control`: `redirect_observed`, `redirect_3xx_runtime_branch`(`EXERCISED_3XX_NOT_FOLLOWED`/`NOT_EXERCISED`), `redirect_follow_disabled=true`, `http_requests_issued` — 계수 프로브가 실제 302 응답 시 302 관측·`Location` 미추종·요청 1회로 기록(재계산 규칙이 분기 값·요청 수 검증, `limits.http_requests_used == redirect_control.http_requests_issued`). | `b03_real_counted_probe_enforces_limits_and_peer_pin`(합성 TLS 서버 302 → `redirect_observed=true`, `EXERCISED_3XX_NOT_FOLLOWED`, `auto_redirect_followed=false`, 서버 수신 요청 1건), E2E(200 → `NOT_EXERCISED`). |

## 3. 카드 기반 오프라인 E2E 리허설 (배송 템플릿 그대로 1회 종단 간 PASS)

실행: `logs/card-driven-offline-e2e-transcript.txt` (테스트 하네스 임시 root·임시 Ed25519 키, 종료 시 삭제). 배송된 `06-DECISION-A-APPLY-TEMPLATE.unsigned.json`·`06-DECISION-B-FIELD-EGRESS-TEMPLATE.unsigned.json`을 **파일에서 그대로 읽어** schema v4 검증 → 자리표시자만 합성값(결정 id, 서명 시각/유효창, 실측 호스트 id, 합성 커밋)으로 채워 실제 Ed25519 서명 → 아래 순서를 통과했다:

1. 결정 A 서명 → `apply-option-b --execute` 성공. root 소비 레코드(`EXECUTION_APPROVAL`, case=`IAAS-FIELD-ENV-BOUNDARY-01`, exec=`EXEC-20270103-A002`), `/etc/iaas/execution-context.json` 게시.
2. 결정 B 서명 → 검증기 소비(`verified_action=field-egress-probe`) → 고정 경로 `/etc/iaas/egress-approval-context.json` 게시(`approved_probe_policy_sha256=a4d90577…`, `approved_probe_script_sha256=caf12dac…`, `valid_from/valid_until`, `max_http_requests=1`, `automatic_retry_count=0`).
3. allowlist에 결정 B 목적지 `chatgpt.com`만 반영·refresh 후 `verify-boundary-negatives.sh --stage field-egress --approved-host chatgpt.com --approved-port 443 --environment-class NON_DART_DISPOSABLE_VALIDATION` 실행: claim(`PROBE_STARTED`, `window_check=APPROVAL_WINDOW_VERIFIED`) → 계수 프로브 1회(`connection_attempts_used=2`, `probe_connection_attempts=1`, `http_requests_used=1`, `limit_enforcement=ENFORCED_AND_OBSERVED`) → **26검사 24P/2F raw FAIL 보존**(overall=FAIL, verdict=FAIL, 종료코드 비0) + `field_egress_technical_result=PASS_REAL_EGRESS_SCOPE_ONLY`(`tls/redirect/unauthorized/dns/policy/probe_limits` 전부 true, `dns_observation_status=OBSERVED_PINNED_ONLY`, `policy_maintenance_basis=POLICY_VERIFIED_BEFORE_AND_AFTER`, `continuous_policy_monitoring_verified=false`, `production_boundary_accepted=false`, `independent_pass_promoted=false`). 보고서 `case_id=IAAS-FIELD-ENV-BOUNDARY-01`, `work_id=package_id=IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH`. probe 상태 `PROBE_FINISHED`/`PROBE_COMPLETED_REPORT_GENERATED`.
4. 같은 환경에서 **두 번째 시작** → rc15 `E_PROBE_SINGLE_EXECUTION`(`EVIDENCE_PROBE_ALREADY_STARTED`), 계수 프로브 호출 1→1(추가 연결 0), 상태 `PROBE_FINISHED` 보존.
5. `iaas-governed-bind.py` → 수집기 `append` → seq 1, `append_state=APPEND_CONFIRMED`, `append_commit_state=CONFIRMED`, `append_invoked=true`, `durability_verified=true`, `record_observed=true`, `ledger_chain_verified=true`, `governed_result_classification=FAIL_EVIDENCE_PRESERVED`, `scoped_technical_classification=NON_DART_EGRESS_SCOPE_VERIFIED_RAW_FAIL_PRESERVED`; `verify.ok=true`, `head.head_sha256==ledger_head_sha256_after`; 원장 readback 기록 == 생성 보고서(`raw_result` 완전 일치), `approval_ref.decision_id=HK-DEC-20270103-B001`, `installation_ref.apply_decision_id=HK-DEC-20270103-A001`; 제한된 감사자 sudo `collector verify`·`probe-state` HEAD 일치·`PROBE_FINISHED`.
6. 최종: `CARD_DRIVEN_OFFLINE_E2E_PASS`.

## 4. 산출물 구성

```text
iaas-field-egress-exec-ready-r1-patch-20270102/
  00-CASE-MANIFEST.json            케이스 매니페스트(게이트 결과·해시·기존 테스트 조정 내역·한계)
  01-AUDIT-REQUEST.md              이 문서
  02-SCRIPTS-PATCHED/              설치 산출물 10개(변경 4) + hk-decision.schema.json + field-egress-probe-policy.json + ARTIFACT-MANIFEST.sha256 + README.md
  03-DIFF.patch                    기준선(exec-ready-r1) 02/04 → 이 패키지 02/04 unified diff (2,609줄)
  04-GOVERNED-LEDGER-BINDING/      R1-B01~B05 반영 결속기 + README.md
  05-SENSITIVE-SCAN.json           20 패턴 + 8 custom, PASS_0_HITS
  06-HK-FIELD-EGRESS-APPROVAL-CARD.md   승인 카드(approval_issued=false, 템플릿 참조)
  06-DECISION-A-APPLY-TEMPLATE.unsigned.json        결정 A 서명 템플릿(서명 전, schema v4 통과)
  06-DECISION-B-FIELD-EGRESS-TEMPLATE.unsigned.json 결정 B 서명 템플릿(서명 전, schema v4 통과)
  07-TESTS-DIFF.patch              기준선 tests → 이 패키지 tests unified diff (1,372줄)
  logs/                            results.json(215, 5 part_runs) · results-partA1/A2/B/C/D.json · part*-run.log · test-run.log · syntax-check.log · card-driven-offline-e2e-transcript.txt
  tests/                           테스트 하네스 18모듈(기존 207 + 신규 n18 8) + tools/sensitive_scan.py
  SHA256SUMS.txt                   패키지 전체 체크섬
```

## 5. 검증 로그 요약

- 실행: `python3 tests/run_tests.py <module filters>` (offline-test, 4 workers, 테스트별 독립 임시 root·임시 키·fake 시스템 유틸). 300초 셸 호출 상한 때문에 5분할: Part A1 `n01~n04` 73건 206.1s, Part A2 `n05~n08` 55건 156.2s, Part B `n09~n16` 61건 186.9s, Part C `n17` 18건 142.5s, Part D `n18` 8건 81.5s → 모듈 순서로 합산(합계 773.2s 성격의 순차 실행, `part_runs`·`part_run_integrity` 상호배타·중복 0·union 215).
- 신규 `test_n18_exec_ready_r1_patch.py` 8건(모두 PASS):
  1. `b01_case_id_split_refused_and_unsigned_templates_schema_valid`
  2. `b02_dns_observation_counterexample_and_evidence_tamper_refused`
  3. `b03_connection_attempt_limit_refuses_before_connect`
  4. `b03_transfer_and_elapsed_limit_counterexamples`
  5. `b03_real_counted_probe_enforces_limits_and_peer_pin`
  6. `b04_single_start_claim_parallel_expired_and_mismatch_refused`
  7. `b05_append_invocation_commit_durability_and_duplicate_report`
  8. `card_driven_offline_e2e_rehearsal`
- 기존 207건 중 계약 갱신으로 조정한 것(테스트 수·ID 보존, 상세는 `00-CASE-MANIFEST.json` `existing_test_adjustments`):
  - `test_n10::collector_output_minimal_and_no_raw_ledger_exposure`: sudoers 허용 명령 목록 기대값 5 → 9 (R1-B02 `iaas-egress-allow status`, R1-B04 `iaas-collector probe-claim/probe-finish/probe-state IAAS-*` 추가). "정확히 화이트리스트된 제한 명령만" 취지는 유지.
  - `test_n17::write_egress_ctx`: 픽스처가 실제 root 전용 FIELD_EGRESS_APPROVAL 소비 레코드를 쓰고 `consumption_file_sha256`을 그 파일 해시로 결속(R1-B04 claim 검증 때문). 단언 변경 없음.
  - `tests/tools/harness.py`: `make_field_egress_scope`에 `max_http_requests`/`automatic_retry_count`, `approved_probe_policy_sha256`·`approved_probe_script_sha256` 기본값을 실제 계산 해시로.
  - `tests/tools/fake-bwrap.py`: 기준선에 누락된 `import ipaddress`(기준선 r03 NameError) 추가, 계수 프로브 시나리오 `TEST_BWRAP_EGRESS_PROBE`(verified/redirect_302/redirect_followed/san_mismatch/verify_bypass/peer_not_pinned/transfer_limit/elapsed_limit/tls_failed) 추가.
  - `tests/tools/fakesys.py`: sudoers 모사 정규식·`_sudoers_allowed`를 9명령에 맞춤.
  - `tests/run_tests.py`: MODULES에 n18 추가, work/case 메타 갱신. `tests/tools/sensitive_scan.py`: 식별자·문구 갱신(로직 불변).
- 테스트 전용 훅(프로덕션 코드 비포함): `TEST_BWRAP_EGRESS_PROBE`, `IAAS_PROBE_SELFTEST`/`IAAS_PROBE_TEST_RESOLVE`/`IAAS_PROBE_TEST_PIN_IPS`/`IAAS_PROBE_TEST_CAFILE`(offline-test 프로필에서만 유효 — production에서는 프로브가 selftest 훅을 거부).
- `ARTIFACT-MANIFEST.sha256` 10/10 일치, `bash -n`·`py_compile`·JSON parse 전체 OK (`logs/syntax-check.log`).

## 6. 남는 한계·확인 요청 (Astra)

1. **오프라인 한정**: 모든 PASS는 합성 fake 환경 + 로컬 합성 TLS 서버(루프백, 임시 CA) 기준이다. 실 VM·실 원장·실 소비 기록 결속은 HK 서명 후 실행 단계에서 처음 수행된다. 실제 `chatgpt.com`에는 접속하지 않았다.
2. **텔레메트리 범위**: `continuous_policy_monitoring_verified=false` 고정 — 정책 유지는 실행 전/후 관측(이미지 sha 동일·verify OK)만 증거화하고 실행 중 연속 감시는 주장하지 않는다. `dns_scope_verified`는 `PINNED_HOSTS_ONLY` 관측 조합에 한정된다.
3. **commit 필드**: 템플릿의 `target.target_commit`은 합성 자리표시자(40×`0`)다. 실제 발급 시 실 커밋으로 교체해야 한다(검증기는 실행 컨텍스트와 일치만 요구).
4. **검토 요청 항목**: ① R1-B01~B05 각 구현이 v14.49 요구와 정합한지 ② `probe-claim`/`probe-finish`/`probe-state` 및 `iaas-egress-allow status` sudoers 추가가 최소 권한 원칙에 부합하는지 ③ field-egress 한정 중복 키(보고서 바이트 제외)와 build 단계 기존 규칙 병존이 타당한지 ④ 카드 기반 E2E 리허설 증적이 충분한지 ⑤ 남은 선행조건(FIELD-PILOT `GF-P01~04`).
