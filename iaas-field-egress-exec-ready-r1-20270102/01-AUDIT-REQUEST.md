# 01 — 감사 검토 요청: `IAAS-FIELD-EGRESS-EXEC-READY-R1` (Astra v14.48 GF-R01~07 국소 보완)

**표준 문구: 안전 경계 유지 + 비차단 분리 + 실가동 최단 경로**

- 요청 대상: Astra (Handover v14.48 `IAAS-FIELD-EGRESS-AND-PILOT-READY-01` 회신의 국소 보완 7건 검토)
- 근거: `/workspace/iaas-interop/inbox/IAAS-FIELD-EGRESS-AND-PILOT-READY-01/reply-raw.txt` (v14.48) · HK 결정 `[#187418]` ①번(`chatgpt.com:443`만 최소 허용, 모델 호출 0회)
- 작업 성격: **오프라인 전용 · 무호출 · `$0`**. 실 VM(`iaas-osval-01`/`dart2`) 접속·변경 **0회**, 외부 AI/DNS/HTTP 호출 **0회**, 추가 과금 **`0 microusd`**, GitHub/공개 저장소 게시 **0회**(로컬 패키지 조립까지만).
- 원본 패키지 `iaas-field-egress-pilot-ready-01-20270102/` **무수정**. 기존 `R1~R9` 전체 재실행·`EXEC-READY` 재개방 없음(국소 변경 + 기존 189건 회귀 보존 + 신규 18건).

## 1. 결과 요약

| 게이트 | 결과 |
|---|---|
| GF-R01~07 반례(또는 명시적 음성검사) → 수정 후 PASS | **7/7 구현 · 18/18 신규 테스트 PASS** |
| 기존 회귀 보존 | **189/189 PASS** (0 FAIL / 0 ERROR / 0 SKIP) — 3분할 실행·모듈 순서 합산(`logs/results.json` `part_runs`·상호배타·중복 0) |
| 전체 회귀 | **207/207 PASS** (`logs/results.json`, `logs/test-run.log`) |
| `bash -n` / `py_compile` / JSON parse / `ARTIFACT-MANIFEST.sha256` 10/10 | **ALL_SYNTAX_OK** (`logs/syntax-check.log`) |
| 민감정보 스캔(20 패턴 + 8 custom) | **`PASS_0_HITS`**, `total_hits=0` (`05-SENSITIVE-SCAN.json`) |
| `SHA256SUMS.txt` | 전건 `sha256sum -c` **OK** |

- 패키지: `/workspace/downloads/iaas-field-egress-exec-ready-r1-20270102/`
- 설치 산출물 manifest(`02-SCRIPTS-PATCHED/ARTIFACT-MANIFEST.sha256`) sha256: **`6c56cd88da90cbdd178d758369863a8ab7c82c891d09dec3bade3ce51e0c2fe0`** (10개 파일, 변경 5파일: `apply-option-b.sh`, `rollback.sh`, `verify-boundary-negatives.sh`, `verify-hk-decision.sh`, `iaas-collector.py`)
- `04-GOVERNED-LEDGER-BINDING/iaas-governed-bind.py` sha256: `7db50f5e8639ded1f1a1bfb273c8cb9c1503d23e3716dd8499bffa5351422d17`
- `02-SCRIPTS-PATCHED/hk-decision.schema.json` sha256: `2a4f985b544054ad08352472e2888c689a6d53394d70cd2c4b4ea5db77b21e5a` (`$schema` `iaas.hk_decision.schema.4`)

## 2. GF-R01~07 보완 내역 (메커니즘 · 반례→PASS)

| ID | v14.48 지적 요약 | 구현 메커니즘 | 반례(또는 음성검사) → 수정 후 PASS (`test_n17_exec_ready_r1.py`) |
|---|---|---|---|
| **GF-R01** | 매니페스트 UID 확인 불가와 미생성 혼동, 대기 중 관측 오류 소실 | `rollback.sh`: 생성 상태 3값 `CREATED_CONFIRMED / NOT_CREATED_CONFIRMED / CREATION_STATE_UNVERIFIED`. 매니페스트 판독 오류는 미생성 근거로 금지. 부재 확정(`ABSENT_CONFIRMED`)은 `NOT_CREATED_CONFIRMED`+계정 부재일 때만(근거 `account_absent_not_created_by_apply`). UID 미확인은 `UNVERIFIED:uid_unidentified:…`. 관측 오류(`proc_observation_errors.log`)는 `UNVERIFIED:prior_observation_error:…`로 고정되어 후속 정상 관측이 지우지 못함. 상세·조치에 `creation_state=` 기록. | `r01_manifest_read_error_account_absent_never_absent_confirmed`: 구 로직 `ABSENT_CONFIRMED` 재현 → 판독 오류+계정 부재 시 rc30 `PROCESS_OBSERVATION_UNVERIFIED`, `creation_state_unverified`, nft/sudoers/run root 보존·8단계 미진행. `r01_creation_state_not_created_confirmed_and_uid_unrecorded`: `NOT_CREATED_CONFIRMED`+부재 → `ABSENT_CONFIRMED` 허용 / 생성 확인·UID 미기록+부재 → rc30 `CREATED_UID_UNRECORDED`. `r01_wait_observation_error_is_sticky`: pgrep #2 rc3 → 후속 관측이 `ABSENT_CONFIRMED`여도 rc30 유지, 보호 유지. 기존 n15 3건 유지. |
| **GF-R02** | `verify-boundary-negatives.sh` 미러 부재 검사가 관측 오류를 PASS로 승격(허위 PASS 가능) | `host_real_auth_mirror_absent`를 python `os.lstat` 5분류로 교체: `ABSENT`(ENOENT/ENOTDIR)만 PASS, `LINK`/`PRESENT`/`OTHER` FAIL, `PermissionError`/OSError → `ERROR:*` → `PROBE_ERROR`. | `r02_auth_mirror_link_and_present_fail_not_pass`: dangling symlink에 대해 구 `[[ ! -e ]]` 반전 PASS 재현 → 신규 FAIL(상세 `symbolic link`), 일반 파일 FAIL. `r02_auth_mirror_observation_error_is_probe_error`: 상위 디렉터리 chmod 000(구 `exists()==False` 반례) → PROBE_ERROR(`ERROR:access_denied`), overall≠PASS. |
| **GF-R03** | 비-DART 검증 VM에서 26/26 PASS 불가, 합격 계약 불일치 | `verify-boundary-negatives.sh`: 26검사 ID·raw overall/verdict/FAIL **불변 보존**. `field_egress_evidence`(전후 환경 실측, TLS 인증서·SAN·체인·유효기간·no-verify-bypass, 리다이렉트 미추종, 비승인/loopback 차단, DNS 미사용+hosts 고정, 정책 전후 유지)와 `field_egress_technical_result`를 추가. `NON_DART_DISPOSABLE_VALIDATION` 명시 지정 + 전후 실측 동일 + 실패가 정확히 2건(`blast_dart_services_active`,`blast_postgres_listening`) + 나머지 전건 PASS(중복·누락·SKIP·PROBE_ERROR 0) + 통제 증거 전건 검증일 때만 `PASS_REAL_EGRESS_SCOPE_ONLY`, 그 외 `NOT_VERIFIED`. `production_boundary_accepted=false`, `independent_pass_promoted=false`. 스크립트 종료코드는 raw FAIL대로 비0. 수집기·결속기·검증기가 동일 규칙을 재계산(허위 scoped PASS 거부). | `r03_non_dart_raw_fail_preserved_and_scoped_technical_pass`: 비-DART 실측(4유닛 inactive, 22만 열림)에서 24P/2F raw FAIL 보존 + scoped PASS(통제 5종 true, 원본 FAIL 보존, rc≠0, 보고서 교차검증 ok). `r03_controls_or_designation_missing_refuses_scoped_pass`: TLS san_mismatch / DNS resolved 추가 실패 / 등급 미지정 각각 `NOT_VERIFIED`. `r03_forged_scoped_pass_rejected_by_binder`: 증거 없이 scoped PASS 주장 → rc5 `EVIDENCE_SCOPED_TECHNICAL_PASS_REJECTED`, 원장 무변경. |
| **GF-R04** | `iaas-governed-bind.py` 기본 경로 고정·시험/실환경 프로필 분리 | 기본 프로필 `production`(env 미설정 시): 경로 절대 고정(`/var/lib/iaas-evidence`, `/srv/iaas/intake`, `/var/lib/iaas-decisions/consumed`, `/usr/local/lib/iaas/expected-ids.manifest.json`, `/etc/machine-id`, 출력 `/var/lib/iaas-evidence/governed-bind`, 수집기 `sudo -n /usr/local/sbin/iaas-collector`). env/CLI 오버라이드 7종·테스트 env 거부, euid 0 및 실제 사용자명·UID 일치 요구, 모든 사전 점검을 수집기 호출·envelope 작성 전에 완료. 테스트 경로는 `IAAS_EXECUTION_PROFILE=offline-test`(+`IAAS_GOVERNED_TEST=1`/`IAAS_COLLECTOR_TEST=1`)에서만, 지시자 없이 테스트 경로 쓰면 rc2. | `r04_production_profile_fixed_absolute_paths`: 고정 절대경로 7종·기본 프로필 production 단언. `r04_production_refuses_test_overrides_and_non_root`: env 오버라이드·`--evidence-dir`·`--collector-cmd`·`IAAS_ROOT_PREFIX`·비-root 각각 rc2(`PROFILE_OVERRIDE_FORBIDDEN`/`PRODUCTION_REQUIRES_ROOT`), offline-test 무지시 `--prefix` → `OFFLINE_TEST_MODE_REQUIRED`. |
| **GF-R05** | 원본 보고서 생성 실행과 승인 실행(실행 ID·결정 해시·호스트)의 직접 결속 부재 | apply가 `/etc/iaas/execution-context.json` 게시(rollback이 created 파일로 제거). verify가 probe-time `execution_context`(BOUND: case/decision id·sha, execution id, run id, measured host, target commit/manifest, expected manifest sha, destination policy sha, probe script sha, probe 시작/종료, raw results sha, context file sha)를 원자적으로 기록. production은 컨텍스트 필수·고정 경로. `iaas-governed-bind.py`는 각 입력을 **1회 바이트 판독**해 파싱·해시하고 컨텍스트를 소비 기록·apply report·실측 호스트와 대조, `--raw-results` sha·checks 재대조, probe 시간창(소비 이후·issued_at 이전·승인 유효창·max_elapsed) 검사, 동일 실행·동일 raw 재제출 거부(`EVIDENCE_EXECUTION_CONTEXT_DUPLICATE`). 수집기도 governed 이벤트에서 컨텍스트 재검증. | `r05_report_context_binds_decision_execution_host_and_time`: 유효 보고서 `--no-append` rc0 + other-exec/decision/host/commit/manifest(rc5)/early/late probe 각각 rc4·rc5 예상 코드. `r05_raw_results_mismatch_rejected`: sha 불일치·checks 불일치 각각 rc5, 정상 `--raw-results` rc0. `r05_duplicate_execution_and_destination_policy_binding`: 중복 제출 `EVIDENCE_EXECUTION_CONTEXT_DUPLICATE`(원장 1건 유지, `APPEND_NOT_ATTEMPTED`), 목적지 정책 sha·결정 파일 sha 불일치 rc4. 기존 n04 E2E(실제 apply→verify→envelope→collector) 갱신 통과. |
| **GF-R06** | root 실행 환경 증거 출력·보존, 원장 `append` 불확실성 처리 | 모든 결과·추출·envelope를 `O_CREAT|O_EXCL|O_NOFOLLOW`로 생성(기존 파일 절대 덮어쓰지 않음: rc3 `EVIDENCE_OUTPUT_EXISTS`/`ENVELOPE_OUTPUT_EXISTS`, 원본 보존). production 출력은 root 0700 고정 디렉터리 밖 불가. append 결과 3상태 `APPEND_NOT_ATTEMPTED / APPEND_CONFIRMED / APPEND_OUTCOME_UNCERTAIN`: 정의된 사전 거부·원장 불변 확인=NOT_ATTEMPTED(rc6), 응답 유실 시 원장 직접 조회로 봉투 canonical sha 확인=CONFIRMED(recovered_by_ledger_inspection), 원장 상태 확인 불가(부분 쓰기 등)=UNCERTAIN(rc7, `auto_reappend_allowed=false`, 수동 점검). append 후 verify/head/readback 실패=rc7+`APPEND_CONFIRMED`+`auto_reappend_allowed=false`+`recovery=MANUAL_LEDGER_INSPECTION_REQUIRED`, 자동 재append 없음. | `r06_output_preservation_refuses_overwrite`: 기존 결과 파일·intake 봉투 원본 바이트 보존, rc3. `r06_append_confirmed_then_verify_failure_not_reappended`: verify 실패 rc7·`APPEND_CONFIRMED`·원장 1건·재시도 시 중복 거부·count 1 유지·성공 결과 파일 미생성. `r06_append_outcome_recovery_and_uncertainty`: 응답 유실 후 원장 조회 복구 rc0 seq1 / 부분 쓰기 원장 → `APPEND_OUTCOME_UNCERTAIN` rc7. |
| **GF-R07** | `APPLY` 승인과 외부 `FIELD-EGRESS` 승인 집행 범위 혼재 | `hk-decision.schema.json` v4 + `verify-hk-decision.sh`: `decision_type=FIELD_EGRESS_APPROVAL`, `allowed_action=field-egress-probe`, `field_egress_scope` 엄격 스키마(목적지 배열·프로토콜/포트 일치·정책/스크립트 sha·상한·DNS enum·자격증명/모델/유료 0·보존 범위, 미지/누락 키 거부). EXECUTION_APPROVAL은 `field-egress-probe` 거부, FIELD_EGRESS_APPROVAL은 `apply-option-b` 거부(양방향). `approved_hosts`는 실행 호스트 전용(목적지로 대체 불가). 소비 시 `verified_action=field-egress-probe` 기록, `--egress-context-out` 고정 경로(`/etc/iaas/egress-approval-context.json`) 게시(EXECUTION_APPROVAL 요청은 rc2 `ARG_INVALID`). 결속기는 stage별로 다른 결정 유형만 허용하고 field-egress는 `--decision-file`+`installation_ref`(APPLIED apply report)로 설치에 결속. | `r07_field_egress_decision_scope_validation`: 유효 결정 rc0(정책 sha 재계산 일치) + 유형 교차 거부, `allowed_actions` 혼합 `HK_SCOPE_ACTION_SEPARATION_VIOLATION`, scope 누락 `HK_FIELD_EGRESS_SCOPE_MISSING`, `model_requests=1` `HK_FIELD_EGRESS_NONZERO_FORBIDDEN:model_requests`, 목적지를 `approved_hosts`에 넣은 우회 거부. `r07_field_egress_consumption_writes_context_and_no_reuse`: 소비→컨텍스트 게시(scope·정책 sha·소비파일 sha)·재소비 rc14·exec 승인 egress 컨텍스트 rc2. `r05_duplicate_execution_and_destination_policy_binding`의 `EVIDENCE_APPROVAL_TYPE_INVALID`·`EVIDENCE_DECISION_FILE_SHA_MISMATCH` 등. |

## 3. 산출물 구성

```text
iaas-field-egress-exec-ready-r1-20270102/
  00-CASE-MANIFEST.json            케이스 매니페스트(게이트 결과·해시·한계)
  01-AUDIT-REQUEST.md              이 문서
  02-SCRIPTS-PATCHED/              패치된 설치 산출물 10개 + hk-decision.schema.json + ARTIFACT-MANIFEST.sha256 + README.md
  03-DIFF.patch                    기준선(pilot-ready) 02/05 → 신규 02/04 전체 unified diff (4,460줄)
  04-GOVERNED-LEDGER-BINDING/      GF-R04~07 적용 결속 도구 + README.md
  05-SENSITIVE-SCAN.json           20 패턴 + 8 custom, PASS_0_HITS
  06-HK-FIELD-EGRESS-APPROVAL-CARD.md  chatgpt.com:443 최소 허용·APPLY/FIELD-EGRESS 분리 완성본 초안(approval_issued=false)
  07-TESTS-DIFF.patch              기준선 tests → 신규 tests unified diff
  logs/                            results.json(207, part_runs 3분할 상호배타) · results-partA/B/C.json · partA/B/C-run.log · test-run.log · syntax-check.log
  tests/                           테스트 하네스 17모듈(기존 189 + 신규 n17 18) + tools/sensitive_scan.py
  SHA256SUMS.txt                   패키지 전체 체크섬
```

## 4. 검증 로그 요약

- 실행: `python3 tests/run_tests.py <module filters>` (offline-test 프로필, 4 workers, 각 테스트 독립 임시 root·임시 키·fake 시스템 유틸). 300초 셸 호출 상한 때문에 3분할: Part A `n01~n08` 128건 282.9s, Part B `n09~n16` 61건 149.9s, Part C `n17` 18건 127.7s → 모듈 순서로 합산. `part_run_integrity`: `duplicate_ids=0`, `id_sets_disjoint=true`, `union_total=207==expected_total`.
- 신규 `test_n17_exec_ready_r1.py` 18건 목록(모두 PASS):
  1. `r01_manifest_read_error_account_absent_never_absent_confirmed`
  2. `r01_creation_state_not_created_confirmed_and_uid_unrecorded`
  3. `r01_wait_observation_error_is_sticky`
  4. `r02_auth_mirror_link_and_present_fail_not_pass`
  5. `r02_auth_mirror_observation_error_is_probe_error`
  6. `r03_non_dart_raw_fail_preserved_and_scoped_technical_pass`
  7. `r03_controls_or_designation_missing_refuses_scoped_pass`
  8. `r03_forged_scoped_pass_rejected_by_binder`
  9. `r04_production_profile_fixed_absolute_paths`
  10. `r04_production_refuses_test_overrides_and_non_root`
  11. `r05_report_context_binds_decision_execution_host_and_time`
  12. `r05_raw_results_mismatch_rejected`
  13. `r05_duplicate_execution_and_destination_policy_binding`
  14. `r06_output_preservation_refuses_overwrite`
  15. `r06_append_confirmed_then_verify_failure_not_reappended`
  16. `r06_append_outcome_recovery_and_uncertainty`
  17. `r07_field_egress_decision_scope_validation`
  18. `r07_field_egress_consumption_writes_context_and_no_reuse`
- 기존 189건 중 계약 갱신으로 테스트 픽스처만 조정한 건(테스트 이름·수 보존): `test_n04_permissions_contract::raw_report_without_envelope_rejected_then_envelope_accepted`(보고서를 실제 결속 실행 컨텍스트 안에서 생성), `test_n16_governed_ledger_binding` field-egress 2건(FIELD_EGRESS_APPROVAL 결정·소비·`--decision-file` 사용) + `BIND` 경로 `04-...` + harness 합성 보고서에 `execution_context` 자동 부착. 그 외 189건 단언·ID 변경 없음.
- 테스트 전용 훅(프로덕션 코드 비포함): `fakesys.py`의 `TEST_FAKE_SUDO_FAIL_MANIFEST_PROBE_ONCE`, `TEST_FAKE_PGREP_FAIL_ON_CALL`, `TEST_FAKE_SYSTEMCTL_FAIL`, `TEST_FAKE_GETENT_PASSWD_NOTFOUND`, `fake-bwrap.py`의 `TEST_BWRAP_TLS`, `TEST_BWRAP_REDIRECT`.
- `ARTIFACT-MANIFEST.sha256` 10/10 일치, `bash -n` 11개 스크립트·`py_compile` 전체·JSON parse 전체 OK (`logs/syntax-check.log`).

## 5. 남는 한계·확인 요청 (Astra)

1. **오프라인 한정**: 실 VM·실 원장·실 소비 기록에 대한 결속은 FIELD-EGRESS 승인 후 실행 단계에서 처음 수행된다. 이 패키지의 모든 PASS는 합성 fake 환경 기준이다.
2. **이벤트 성질 불변**: 원장 이벤트는 여전히 `SUBMITTER_ASSERTED_EVENT`·`external_anchor=NOT_CONFIGURED`·`independent_pass_promoted=false`이며 IN-4 자동 충족이 아니다. `PASS_REAL_EGRESS_SCOPE_ONLY`는 수집기·결속기가 증거로 재계산한 **비-DART 범위 한정 기술 판정**이며 원본 raw FAIL을 대체하지 않는다.
3. **승인 카드 초안**: `06-HK-FIELD-EGRESS-APPROVAL-CARD.md`는 `approval_issued=false` 초안이며 실제 서명·발급·소비는 하지 않았다. 후보 해시(probe script sha, 목적지 정책 sha, probe 정책 sha)와 상한값은 HK 확정 시 재계산·서명이 필요하다. `execution_host`는 서명 시점 실측값(`iaas-host-v1-<sha256(machine-id)[:32]>`)으로 고정해야 한다.
4. **검토 요청 항목**: ① GF-R01~07 각 구현이 v14.48 요구와 계약상 정합한지 ② `PASS_REAL_EGRESS_SCOPE_ONLY` 판정 조건·증거 필드가 충분한지 ③ `APPEND_OUTCOME_UNCERTAIN` 분류·복구 절차 ④ `FIELD_EGRESS_APPROVAL` 스키마·검증기 필드와 승인 카드의 서명 가능성 ⑤ 추가로 남은 FIELD-PILOT(`GF-P01~04`) 선행조건.
