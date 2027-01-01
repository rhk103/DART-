# 01 — 다음 실제 독립 실행 승인 패키지 초안 R1 (EX-10 갱신)

- 생성: 2026-12-28T16:22:32.766950Z · IAAS-EXECUTION-LAYER-CONSUMER-BOUNDARY v1.3.0-consumer-boundary
- **상태: `NOT_READY` / `BLOCKED` — 실제 승인 기록 아님, 실행 권한 없음**
- 제안 승인 단위: `IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1` · 고정 회귀 **663건** · 후보 순차 실행(동시 1후보)
- 고정 회귀: Runtime 296 (292P/0F/4NA) + Adapter 128 + Mailbox 130 + E2E 109 = 663. 실제 독립 실행 `NOT_RUN`.
- 이 문서는 v1.0.0 초안(`ex10-next-real-execution-approval-draft.json`, 보존)을 R1 교정(EL-08)으로 갱신한 초안을 ELR1-F07 거점(집중 교정)으로 다시 갱신한 후속본이다.

## 0. 실제 실행 준비 게이트 (ELR1-F07) — 5조건 모두 확정 전까지 `NOT_READY / BLOCKED` 유지

- 판정 상태: `real_execution_readiness=NOT_READY` · `real_execution_status=BLOCKED`
- 승격 규칙: `ALL_FIVE_READINESS_GATES_CONFIRMED_REQUIRED` · 자동 승격 `False` · 확정 `0/5`
- 동결 원본 무변경·전용 출력 위치·109개 ID 전수 확보·readback 검증 보존·이전 의존성 고정 — 5조건이 모두 확정되기 전까지 이 초안은 NOT_READY / BLOCKED 를 유지하며 어떤 자동 승격·실행 권한도 부여하지 않는다.
| Gate | 요구 조건 | 현재 상태 | 아직 확정되지 않은 것 |
|---|---|---|---|
| `ELR1-F07-G1` | 동결 원본 무변경 (`frozen_original_immutable`) | `UNCONFIRMED` | UNCONFIRMED (현 계층은 allowlist+RLIMIT_FSIZE=0+전후 스냅샷만, OS 읽기 전용 강제 미입증) |
| `ELR1-F07-G2` | 전용 출력 위치 확정 (`dedicated_output_location`) | `UNCONFIRMED` | UNCONFIRMED (adapter/e2e 기본 출력이 동결 폴더 내부, mailbox/e2e 임시 루트가 이전 트랙 경로, 원장 영속 위치 미승인) |
| `ELR1-F07-G3` | 109개 ID 전수 확보 (`detail_109_ids_complete`) | `UNCONFIRMED` | UNCONFIRMED (--no-out 은 counts only, 상세 수집 계약 미검증 — EX10-OPEN-08) |
| `ELR1-F07-G4` | readback 검증 보존 (`readback_validation_preserved`) | `UNCONFIRMED` | UNCONFIRMED (해당 계약·wrapper 미확정으로 readback 보존 검증 불가) |
| `ELR1-F07-G5` | 이전 의존성 고정 (`legacy_dependency_pins`) | `UNCONFIRMED` | UNCONFIRMED (목록·SHA-256 인벤토리만 작성, 보호 범위 승인 없음 — EX10-OPEN-09) |

- `ELR1-F07-G1` 확정 조건: 실행 전·중·후 동결 112파일(+ v1.0.0 30파일·R1/Track A 원본) SHA-256 전수 재산출과 변화 0 입증, OS 수준 읽기 전용 강제 입증
- `ELR1-F07-G2` 확정 조건: 동결 원본 폴더가 아닌 승인된 전용 출력 디렉터리(원장 영속 위치 포함)로 전 후보 결과가 ONLY 쓰이고, 기본 경로가 동결 원본을 침범하지 않음이 확정
- `ELR1-F07-G3` 확정 조건: E2E v0.1.2 상세 결과 109개 시험 ID/상태가 전수 수집(누락 0)되고 고정 기대 목록과 대조 가능함이 승인된 계약(namespace remap 또는 승인 wrapper, 모두 미검증)으로 확정
- `ELR1-F07-G4` 확정 조건: 변경되는 수집 경로에 대해서도 결과 영속 직후 readback·재검증·해시 일치 검증이 원형 그대로 보존(우회 0)됨이 승인 wrapper/remap 설계에 명시되어 확인됨
- `ELR1-F07-G5` 확정 조건: 이전 버전 읽기 의존성 26파일(Adapter v0.1.0 / Mailbox v0.10·v0.11·v0.12)의 해시 고정 목록이 실제 실행 스냅샷 보호 범위로 승인되고 실행 전·후 무변경 대조에 포함됨

## 1. 실행 대상 4종 (고정 회귀 663건)

| 순서 | 후보 | 버전 | 기대 시험 | aggregate 핀 | 파일/바이트 | 상세 결과 수집 | 기존 임시 최대 (성격) |
|---:|---|---|---:|---|---|---|---|---|
| 1 | `runtime_v0284` | 0.28.4 | 296 | `3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182` | 12 / 931,447 | 가능 | 14파일 / 1,046,046B (BUILD_WORK_RECORD_NOT_TEST_RUN_MAX) |
| 2 | `exec_adapter_v011` | 0.1.1 | 128 | `654e28823ae372e4d06e0b2e6d436fb0252dc45c4c96231785a91ca962c889ff` | 7 / 398,366 | 가능 | 7파일 / 103,525B (TEST_RUN_OBSERVED) |
| 3 | `durable_mailbox_v013` | v0.13-offline | 130 | `5c7603bcd9449af97719dfffb5c9092fb6b0217191595de2c966a027c3d435c2` | 7 / 746,014 | 가능 | 10파일 / 18,227B (TEST_RUN_OBSERVED) |
| 4 | `e2e_integration_v012` | 0.1.2 | 109 | `9fc7e2ec9f8bea71a8fb440caab392bf703ac8990901908bb2662ea3c3340a39` | 16 / 3,699,061 | **BLOCKED** (--no-out counts only) | 14파일 / 82,209B (TEST_RUN_OBSERVED) |

읽기 전용 참조 3종: `env_v_baseline_v0202` 0.20.2, `e2e_integration_v010` 0.1.0, `e2e_integration_v011` 0.1.1

## 2. 후보별 명령 초안·인수·예상 결과 파일·자원

### 1. `runtime` (runtime_v0284 0.28.4)

```text
/usr/local/bin/python3.12 -I -B -S /workspace/downloads/iaas-runtime-build-v0284/runtime_build_tests.py /workspace/downloads/iaas-runtime-build-v0284
```
- 인수 허용: 위치 인수 [candidate_dir] 1개만 허용. --f3-only 등 필터 옵션은 663 고정 회귀 완전 실행이 아니므로 금지.
- 예상 결과 파일: stdout JSON 문서(파일 쓰기 없음 — 원시 stdout 캡처 후 실행 계층이 별도 경로에 영속; stdout 에 checks 배열 포함)
- 상세 결과 수집: stdout JSON 'checks' 배열 (Runtime 시험은 E2E 와 달리 상세 배열 출력)
- 출력 경로 위험: 없음(관측: 스크립트가 파일을 쓰지 않고 stdout으로 JSON 출력)
- 임시 루트 위험: 없음(관측: 자체 임시 파일 미사용)
- 이전 버전 읽기 의존성: 없음
- 기존 자원 실측/기록: 14파일 / 1,046,046B — BUILD_WORK_RECORD_NOT_TEST_RUN_MAX
- 미관측 항목: test_run_temp_stats (test-results.json 에 temp_stats 없음), test_run_peak_rss, test_run_cpu_time

### 2. `adapter` (exec_adapter_v011 0.1.1)

```text
/usr/local/bin/python3.12 -I -B -S /workspace/downloads/iaas-exec-adapter-v011/exec_adapter_tests.py --target /workspace/downloads/iaas-exec-adapter-v011 --runtime /workspace/downloads/iaas-runtime-build-v0284/candidate --runtime-root /workspace/downloads/iaas-runtime-build-v0284 --v0202 /workspace/downloads/iaas-env-v-build01-v0202 --v010 /workspace/downloads/iaas-exec-adapter-v010 --sandbox <APPROVED_TEMP_ROOT>/adapter_sandbox --out <APPROVED_OUTPUT_DIR>/adapter-test-results.json
```
- 인수 허용: 고정 경로 인수 + --sandbox/--out 만 승인된 실행 계층 임시/출력 경로로 치환. 그 외 옵션 금지.
- 예상 결과 파일: <APPROVED_OUTPUT_DIR>/adapter-test-results.json (128 checks, summary.totals)
- 상세 결과 수집: <APPROVED_OUTPUT_DIR>/adapter-test-results.json checks[] (--out 지정 시)
- 출력 경로 위험: --out 기본값이 동결 원본 폴더(HERE/test-results.json) → 반드시 --out 으로 승인된 출력 경로 지정, 미지정 시 동결 원본 변경 위험
- 임시 루트 위험: --sandbox 기본값 /workspace/.tmp/iaas_transition_01/track_b (이전 트랙 임시 루트) → 반드시 --sandbox 로 승인된 새 임시 루트 하위 지정
- 이전 버전 읽기 의존성: iaas-exec-adapter-v010/exec_adapter.py (V010 default path; load_v010 read-only import for BA-03 exception-injection comparison)
- 기존 자원 실측/기록: 7파일 / 103,525B — TEST_RUN_OBSERVED
- 미관측 항목: test_run_peak_rss, test_run_cpu_time

### 3. `mailbox` (durable_mailbox_v013 v0.13-offline)

```text
/usr/local/bin/python3.12 -I -B -S /workspace/downloads/iaas-mailbox-offline-v013/mailbox_tests.py --results <APPROVED_OUTPUT_DIR>/mailbox-test-results.json --trace <APPROVED_OUTPUT_DIR>/mailbox-e2e-demo-trace.json
```
- 인수 허용: --results/--trace 만 승인된 출력 경로로 지정. --inner-force-fail 등 부정 모드 금지.
- 예상 결과 파일: <APPROVED_OUTPUT_DIR>/mailbox-test-results.json, mailbox-e2e-demo-trace.json (130 checks)
- 상세 결과 수집: <APPROVED_OUTPUT_DIR>/mailbox-test-results.json checks[] (--results 지정 시)
- 출력 경로 위험: --results/--trace 기본값이 동결 원본 폴더(DELIVERABLES) → 반드시 승인 출력 경로 지정
- 임시 루트 위험: BLOCKER: 스크립트 상수 TRACK_C = /workspace/.tmp/iaas_transition_01/track_c 하드코딩(CLI 치환 불가) → 이전 트랙 임시 루트에 쓰게 되어 '다른 트랙 임시 자원 차용 금지' 및 새 전용 루트 한도 위반. 원본 무수정 상태로는 해결 불가 → OS 수준 remap/namespace 또는 승인된 별도 실행 설계 필요(EL-08C).
- 이전 버전 읽기 의존성: iaas-mailbox-offline-v010/durable_mailbox.py, iaas-mailbox-offline-v011/durable_mailbox.py, iaas-mailbox-offline-v012/durable_mailbox.py
- 기존 자원 실측/기록: 10파일 / 18,227B — TEST_RUN_OBSERVED
- 미관측 항목: test_run_peak_rss, test_run_cpu_time, temp_root_remap_feasibility

### 4. `e2e` (e2e_integration_v012 0.1.2)

```text
/usr/local/bin/python3.12 -I -B -S /workspace/downloads/iaas-offline-e2e-integration-01-v012/e2e_integration_tests.py
```
- 인수 허용: --simulate-fail 금지. --no-out 금지(상세 109건을 출력하지 않음 — EL-08A). 상세 결과 수집 계약 확정 전까지 이 명령은 승인 대상 아님.
- 예상 결과 파일: BLOCKED: --no-out 없이 실행해야 HERE/test-results.json(checks[] 109건)·e2e-trace.json·fault-point-results.json·recovery-invariant-results.json 가 생성되나 HERE 는 동결 원본 폴더이며 temp_area.root 도 이전 트랙 경로 → namespace remap/승인 wrapper 없이는 수집 불가
- 상세 결과 수집: 없음 (--no-out: counts only; 상세는 results JSON 산출물에만 존재)
- 출력 경로 위험: 기본 실행 시 동결 원본 폴더(HERE/test-results.json, e2e-trace.json, fault-point-results.json, recovery-invariant-results.json)에 쓰므로 --no-out 은 상세를 잃고, --no-out 없이는 동결 원본을 쓰게 된다.
- 임시 루트 위험: BLOCKER: e2e_integration_policy.json 의 temp_area.root=/workspace/.tmp/iaas_offline_e2e_01 하드코딩 정책값(이전 트랙 임시 루트) → 새 전용 루트로 CLI 치환 불가. 정책 파일은 동결 원본이라 수정 금지 → OS 수준 remap/namespace 또는 승인된 별도 실행 설계 필요.
- 이전 버전 읽기 의존성: 없음
- 기존 자원 실측/기록: 14파일 / 82,209B — TEST_RUN_OBSERVED
- 미관측 항목: test_run_peak_rss, test_run_cpu_time, temp_root_remap_feasibility, detailed_109_result_collection_mechanism

## 3. EL-08A — E2E v0.1.2 `--no-out` 상세 결과 수집 계약 (차단)

- 원본: `/workspace/downloads/iaas-offline-e2e-integration-01-v012/e2e_integration_tests.py` · SHA-256 `783184f92a0216a597610941bcc72c0a8508da1951831e989136094e14a77d03` · 259,367B
- 정책 temp_area.root: `/workspace/.tmp/iaas_offline_e2e_01` (이전 트랙 임시 루트, 정책 파일 SHA-256 `d442cac9561b1cb16403b58cf090189e1bda6a9ddb46be171b5e8fa5664a4d6e`)
- `--no-out` 출력 블록 (줄 4043~4051): 출력 키 = ['checks', 'pass', 'fail', 'exit_code', 'integrity_ok', 'regression_24', 'new_counterexamples', 'recovery_final', 'fault_points_all_match', 'recovery_matrix_all_match', 'simulated_fail_present']
- `"checks"` 값은 `summary["total"]` 정수(개별 시험 배열 아님): True
- 개별 109건 ID 배열 포함 여부: False · 개별 시험 ID 출력: False
- 상세 산출물(파일 쓰기는 `--no-out` 없이 실행할 때만): {'test-results.json': True, 'e2e-trace.json': True, 'fault-point-results.json': True, 'recovery-invariant-results.json': True}
- 분석: E2E v0.1.2 --no-out 는 summary counts JSON 한 줄만 stdout 으로 출력한다(checks=summary['total'] 정수, 개별 109개 시험 ID 배열·상세 근거·fault point/recovery matrix 전문·E2E trace 전문·산출물 readback 검증 없음). 상세 결과 JSON 은 --no-out 없이 실행해야 HERE/test-results.json·e2e-trace.json·fault-point-results.json·recovery-invariant-results.json 에 쓰이는데, 이 경로는 동결 원본 폴더 내부이고 temp_area.root 도 이전 트랙 임시 루트(/workspace/.tmp/iaas_offline_e2e_01)로 정책 하드코딩되어 있다.
- 해결 방안(모두 **미검증 제안**, 실제 제품 실행 금지라 실측 불가):
  - **A** `OS mount-namespace remap (unshare -m bind)` — 동결 원본 무수정. 별도 namespace 안에서 ONLY E2E 출력 4개 경로(파일 또는 빈 디렉터리)와 /workspace/.tmp/iaas_offline_e2e_01 를 승인된 R1 전용 영역으로 bind-mount 하고 --no-out 없이 실행해 test-results.json(checks[] 109건 상세)과 trace/fault/recovery 결과를 수집한다. / 요건: CAP_SYS_ADMIN/user namespace 허용 여부 확인(현재 UNCONFIRMED); 실행 전 원본 4개 산출물 SHA-256 기록·실행 후 무변경 대조; CONTROLLED RUN 별도 hk 승인 / 검증 상태: `UNCONFIRMED_NOT_TESTED (제품 663건/제품 시험 실행 금지로 실측 불가)`
  - **B** `approved successor wrapper (remapped output paths)` — 동결 e2e_integration_tests.py 원본을 수정하지 않고, 승인된 별도 wrapper가 namespace/경로 치환 계층으로 출력 경로만 remap 해 실행하고 상세 JSON 을 수집한다. wrapper 자체는 별도 설계·승인 대상. / 요건: wrapper 코드 별도 승인; wrapper 해시·실행 명령 핀 고정; CONTROLLED RUN 별도 hk 승인 / 검증 상태: `UNCONFIRMED_NOT_TESTED`
  - **C** `summary-only (--no-out) acceptance` — 109건 개별 ID 비교 입력을 확보할 수 없으므로 독립 감사 비교 입력으로 부적격. 채택하지 않는다. / 요건: 없음 / 검증 상태: `REJECTED_INSUFFICIENT_FOR_INDEPENDENT_COMPARISON`
- 현재 상태: `BLOCKED_NO_DETAILED_RESULTS_WITH_NO_OUT`

## 4. EL-08B — 동결 112파일 밖 이전 버전 읽기 의존성 고정 목록 (읽기 전용, 원본 무수정)

- 동결 112파일 aggregate: `708d637bc22842488423ad32de2ef284cfaa1f115fbf8ffdb366f1d380d00537` (해당 없음 확인)
- 합계: **26파일 / 1,822,768B** (112파일 동결 범위에 미포함)

| 디렉터리 | 파일 수 | 바이트 | aggregate SHA-256 | 112포함 |
|---|---:|---:|---|---|
| `iaas-exec-adapter-v010` | 6 | 183,449 | `e9a1c6f919613915e0609c495031d4af94e072b24291d38b6549a9c395e16704` | False |
| `iaas-mailbox-offline-v010` | 6 | 290,911 | `ae3aab496a3c078d9e2417a03f0c8f8eb785e14f099ac40d41c5ad1ea5e995b8` | False |
| `iaas-mailbox-offline-v011` | 7 | 622,360 | `4f3cd661fdcb70fc49e16c844567035dfa7af70d2b020a3a275d8c19a45d8c4f` | False |
| `iaas-mailbox-offline-v012` | 7 | 726,048 | `9dd0bb382aa501e515fe674e679c80d0a6a44c0385da29e8010279b8119b8af6` | False |

참조 근거(동결 하네스):
- `iaas-exec-adapter-v011/exec_adapter_tests.py` (SHA-256 `c6caa4b0898137b75ae872a529830cf5d190554370172dfb05f9a2cd97d90137`): V010 default /workspace/downloads/iaas-exec-adapter-v010 + load_v010(): os.path.join(V010, 'exec_adapter.py') — 코드 줄 [54, 207, 1803]
- `iaas-mailbox-offline-v013/mailbox_tests.py` (SHA-256 `d1d868168d4d47f559af8eb1b0c997268f43c44870ac74806eca68aea048ee58`): V010_DIR / V011_DIR / V012_DIR constants + durable_mailbox.py module paths (read-only load) — 코드 줄 [57, 59, 62]

파일별 SHA-256 목록은 `el08-readonly-analysis.json`의 `legacy_dependency_inventory.dirs[*].files`에 전문 수록.

## 5. EL-08C — TR-GATE-01~05 확인 시점 분리 초안 (PRE / CONTROLLED RUN / POST)

| 단계 | 목적 | 실제 후보 실행 | 자동 승인 |
|---|---|---|---|
| `PRE` | 독립 실행자·권한·격리·입력·관측 기능 준비 확인 | `FORBIDDEN` | False |
| `CONTROLLED_RUN` | 별도 hk 승인 아래 제한된 실제 계측·검증 | `REQUIRES_SEPARATE_HK_APPROVAL` | False |
| `POST` | 실제 관측 결과·증거·내구성·독립성 최종 판정 | `EVALUATION_ONLY` | False |

- PRE 통과 = Gate 완료 아님: `False` · 권한 확대: `False`
- PRE 통과는 실제 Gate 완료를 뜻하지 않으며 실제 실행도 자동 승인되지 않는다. 본 문서는 초안 정리만 수행하고 실제 Gate 승격·권한 확대는 하지 않는다.

| Gate | 검증 대상 | 현재 상태 | PRE | CONTROLLED RUN | POST |
|---|---|---|---|---|---|
| TR-GATE-01 | 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 | `NOT_READY_UNCONFIRMED` — UNCONFIRMED (PARTIAL_PREP_ONLY) | 실행자 신원·독립성 증빙; 실행 호스트·권한 경계 확인; 실행 전 112+30파일 SHA-256 독립 재산출 | 실행 중 메모리 코드-디스크 소스 동일성 관측 | 실행 후 코드/파일 SHA-256 재대조; 증거 독립성 최종 판정 |
| TR-GATE-02 | 승인 단일사용·영속성·다중 실행자 원자성 | `PARTIAL_FIXTURE_ONLY` — UNCONFIRMED (SCHEMA_AND_GUARD_ONLY + R1 합성 sqlite 원장 시험 PASS, 실제 승인 진본성 미확인) | 실제 hk 승인 채널 진본성 확인; 원장 영속 위치(비임시) 승인; 합성 원장 시험 결과 대조 | 실제 승인 레코드에 대한 단일사용·원자적 dispatch 소유권 시험 | 원장·소비 행·자식 생성 관측 최종 대조 |
| TR-GATE-03 | 실제 시간·CPU·메모리·비용 관측 | `NOT_READY_UNCONFIRMED` — UNCONFIRMED (합성 fixture rusage/wall 관측만; 실제 후보 wall·CPU·peak RSS 미관측, OS 자원 제한 집행 미입증, 실제 청구 미관측) | 관측 기능·자원 한도 집행 설정 확인; 합성 관측으로 계측기 검증 | 후보별 wall-clock·CPU·peak RSS·임시 파일/용량 실측; OS 수준 자원 제한 집행 결과 관측 | 실측 분포·한도 준수 최종 판정; 실제 과금 관측 단위 별도 판정(미관측이면 null 유지) |
| TR-GATE-04 | 실제 Mailbox 저장소 내구성·원자성 | `NOT_READY_UNCONFIRMED` — UNCONFIRMED (SCHEMA_ONLY, MBL-04~06 잔여, C 3건 ENOSPC 재확인 생략 제한 유지) | 내구성 시험 설계·저장소 위치 확인; 합성 내구성 시험 범위 확인 | 실제 Mailbox 대상 내구성·재시작 원자성·ENOSPC 조건 계측 | 내구성 관측 증거·제한 사항 최종 판정 |
| TR-GATE-05 | 실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성 | `NOT_READY_UNCONFIRMED` — UNCONFIRMED (STRUCTURAL_ONLY — v1.1 스키마·R1 가드 구조 검증만, 암호학적·채널 진본성 미입증) | hk 승인 채널 진본성(서명/채널 증빙) 확인; 실제 인증·권한 경계 독립 확인; 개발자/실행자 권한 분리 | 제한된 실제 실행 중 권한 경계 유지 관측 | 세션·권한 독립성 최종 판정 |

현재 확인 수량: **0/5** — 모두 미확인. TR-GATE 의 실제 상태 표기는 기존 그대로이며 단계 배치만 초안으로 분리했다.

## 6. EL-02 — 실제 실행 원장 위치 정책

- 규칙: `EXECUTION_LEDGER_MUST_NOT_BE_EPHEMERAL_PER_EXECUTION_TEMP` · 실제 실행 상태: `BLOCKED_UNTIL_DURABLE_LOCATION_APPROVED`
- 실제 실행 원장(ledger.db)은 실행별 임시 폴더·실행 후 삭제되는 temp 영역에 두지 않는다.
- 독립 실행자 소유의 영속 디렉터리(실행 간 공유, 재시작 후에도 유지)에 둔다.
- 승인 레코드·연결 레코드·등록부·명령 핀은 원본 저장소(동결 112파일 밖)에서 읽기 전용으로 참조하고, 원장은 그 해시를 최초 기록으로 보관한다.
- 실행별 임시 영역에는 자식 작업공간(child_cwd)·스냅샷 영속 사본·결과·증거만 두며, 원장은 이를 지워도 남아야 한다.
- 합성 시험에서는 승인된 R1 전용 임시 루트 아래에 두지만, 이는 실제 실행의 위치 정책이 아니다(문서화된 설계 제약).
- 합성 실행 현재 위치(참고, 실제 정책 아님): ledger.db under /workspace/.tmp/iaas_trust_closure_01/... (synthetic runs only)

## 7. 실행 전 열린 차단 항목

- `EX10-OPEN-01` TR-GATE-01..05 확인 (0/5) — PRE / CONTROLLED RUN / POST 시점 분리 초안 반영, 실제 확인·승격 없음 **(blocking)**
- `EX10-OPEN-02` OS 읽기 전용 강제·쓰기 경로 제한 실제 집행 입증 **(blocking)**
- `EX10-OPEN-03` Mailbox/E2E 하드코딩 이전 트랙 temp root remap 방안 (동결 원본 무수정 namespace/wrapper) **(blocking)**
- `EX10-OPEN-04` adapter/e2e 동결 폴더 내부 기본 출력 경로 강제 치환 검증 **(blocking)**
- `EX10-OPEN-05` Runtime 테스트 실행 자체 temp/RSS/CPU 재관측 계획 **(blocking)**
- `EX10-OPEN-06` 실제 독립 실행자 지정·독립성 확인 **(blocking)**
- `EX10-OPEN-07` hk 실제 승인 레코드 발급(APPROVED·execution_id·유효 창) **(blocking)**
- `EX10-OPEN-08` EL-08A: E2E v0.1.2 109건 상세 결과 수집 계약 확정 (--no-out counts only; namespace remap/승인 wrapper 미검증) **(blocking)**
- `EX10-OPEN-09` EL-08B: 이전 버전 읽기 의존성 26파일(Adapter v0.1.0 / Mailbox v0.10~0.12) 해시 고정 목록을 실제 실행 스냅샷 보호 범위로 승인 **(blocking)**
- `EX10-OPEN-10` EL-02: 실제 실행 원장 영속 위치(실행별 임시 폴더 비종속) 확정·승인 **(blocking)**
- `EX10-OPEN-11` ELR1-F07-G1: 동결 원본 무변경(실행 전·중·후 SHA-256 + OS 읽기 전용 강제) **(blocking)**
- `EX10-OPEN-12` ELR1-F07-G2: 전용 출력 위치 확정(동결 폴더 밖, 결과·원장 영속 위치) **(blocking)**
- `EX10-OPEN-13` ELR1-F07-G3: E2E 109개 ID 전수 확보 계약 확정 **(blocking)**
- `EX10-OPEN-14` ELR1-F07-G4: 변경 경로에서도 readback 검증 보존 확인 **(blocking)**
- `EX10-OPEN-15` ELR1-F07-G5: 이전 의존성 26파일 해시 고정의 보호 범위 승인 **(blocking)**

## 8. 독립 실행자 확인 항목

- 실행자 신원·소속이 개발자(제출자)와 독립임을 증빙 (executor_kind=INDEPENDENT_VERIFIER, independence_basis)
- 실행 호스트·계정·권한 경계(읽기 전용 입력/쓰기 가능 출력/임시)의 소유자 분리
- 실행 전후 112파일(+ v1.0.0 30파일 원본) SHA-256 독립 재산출 및 대조
- 실행 중 메모리 코드-디스크 소스 동일성 관측 가능 여부
- 승인 채널 진본성(서명/채널 기록) 확인 가능 여부
- 실제 과금 관측 단위(REAL-BILLING) 계측 주체 및 범위
- 이전 버전 읽기 의존성 26파일 해시 고정 목록 대조 및 원장 영속 위치 확인

## 9. 승인 레코드 템플릿 (v1.1 계약 구조, 미발급)

```json
{
  "record_type": "IAAS_APPROVAL_RECORD",
  "approval_unit_id": "IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1 (DRAFT — NOT ISSUED)",
  "approval_record_id": "APPR-REAL-DRAFT-R1-NOT-ISSUED-0001",
  "execution_id": "EXEC-REAL-DRAFT-R1-NOT-ISSUED-0001",
  "approval_status": "REQUESTED",
  "approved_by": "HK",
  "approval_channel": "PENDING_HK_EXPLICIT_APPROVAL_CARD",
  "approval_reference": "#175424 이후 별도 승인 필요 — EX-10 R1 초안, 실제 승인 기록 아님",
  "approved_at_kst": "2026-12-28T00:00:00+09:00",
  "expires_at_kst": "2026-12-28T02:00:00+09:00",
  "manifest_sha256": "2259117ddcd48253eeb6317e0d29a3f1a6da3399b0bf40ee71f8058dcc2ade18",
  "baseline_pins_sha256": "0fc49ce7492e41c7def9a0b503efbe67305f42bedd5c3eaa286c9ed3ae3438fd",
  "expected_ids_sha256": "11aeed55b182f8a57d57b7aadcfc8618f6da0dded6e5e557f2b8ecbf36df76c3",
  "additional_registry_sha256": "c54906749a180004238d2cf689021298b81a4c4e4a5d9810f41aba286331e944",
  "authorized_actions": [
    "INDEPENDENT_OFFLINE_EXECUTION"
  ],
  "prohibited_actions": [
    "FROZEN_ORIGINAL_MODIFICATION",
    "NETWORK_ACCESS",
    "ACTUAL_DEPLOYMENT",
    "AUTOMATIC_RETRY",
    "OTHER_TRACK_TEMP_BORROWING",
    "E2E_V013_DEVELOPMENT",
    "ADDITIONAL_CHARGE"
  ],
  "authorized_candidates": [
    {
      "candidate_id": "runtime_v0284",
      "version": "0.28.4",
      "aggregate_sha256": "3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182"
    },
    {
      "candidate_id": "exec_adapter_v011",
      "version": "0.1.1",
      "aggregate_sha256": "654e28823ae372e4d06e0b2e6d436fb0252dc45c4c96231785a91ca962c889ff"
    },
    {
      "candidate_id": "durable_mailbox_v013",
      "version": "v0.13-offline",
      "aggregate_sha256": "5c7603bcd9449af97719dfffb5c9092fb6b0217191595de2c966a027c3d435c2"
    },
    {
      "candidate_id": "e2e_integration_v012",
      "version": "0.1.2",
      "aggregate_sha256": "9fc7e2ec9f8bea71a8fb440caab392bf703ac8990901908bb2662ea3c3340a39"
    }
  ],
  "resource_limits": {
    "synthetic_seconds": 300,
    "job_seconds": 600,
    "cpu_millicores": 1000,
    "memory_bytes": 536870912,
    "processes": 64,
    "automatic_retries": 0,
    "additional_charge_microusd": 0,
    "temp_files_limit": 30,
    "temp_bytes_limit": 50000000
  },
  "fixture_only": false
}
```
approval_record_template 은 approval-record-v1.1 스키마 구조는 만족하지만 approval_status=REQUESTED·fixture_only=false 이며 이 실행 계층은 비합성 승인을 항상 거부한다(NON_FIXTURE_APPROVAL_ALWAYS_REJECTED_IN_FIXTURE_LAYER). 실제 승인은 hk가 TR-GATE·경계 확인 후 별도로 발급해야 하며, 어떤 자동 승격도 없다.

## 10. 경계

본 문서/JSON은 다음 실제 독립 실행의 승인 입력 초안이며 승인 기록·실행 권한이 아니다. NOT_READY / BLOCKED.
