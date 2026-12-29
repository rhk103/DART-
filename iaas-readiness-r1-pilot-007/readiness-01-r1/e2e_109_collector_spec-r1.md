# READY-05-R1 — E2E v0.1.2 109-ID 수집 래퍼 계약 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` (R1-A / R1-B / R1-C)
- 구현: `e2e_109_collector_wrapper.py` — 버전 **`0.2.0-r1`** (기존 `e2e_109_collector_wrapper.draft.py` 0.1.0-draft 와 구분, 동결 원본 무수정)
- 상태: **R1 후보 · 미승인**. 제품 E2E v0.1.2 실행 횟수 = **0** (`product_execution_count = 0`).
- 대응 결함: `RDR1-N01`, `N02`, `N03`, `N04`, `N05`, `N06`, `N07` (및 `OBS-07` 재현 자료)

## 1. 기존 초안(0.1.0-draft) 대비 교정 사항

| 결함 | 교정 내용 |
|---|---|
| `RDR1-N01` 최상위 vs 내부 재진입 | 최상위 요청은 `--no-out` · `--simulate-fail` 을 항상 차단(exit 64). 내부 SUITE-02 재진입은 **구조적 계약**으로만 허용: (a) 부모가 만든 1회용 256-bit 토큰 환경변수 `IAAS_E2E_INTERNAL_REENTRY=1`·`IAAS_E2E_INTERNAL_REENTRY_TOKEN`, (b) 상태 dir 의 `e2e_reentry_contract.json`(token_sha256·parent_pid·허용 인수 조합·경로·pin-set 식별자), (c) `os.getppid() == parent_pid`, (d) frozen args **정확히** `["--simulate-fail","--no-out"]`, (e) 1회용 소비 파일 `e2e_reentry_consumed.json` O_EXCL. 합성 검증 옵션 `--allow-unpinned-source-for-synthetic-validation` **제거**. |
| `RDR1-N02` 예외 fallback | `_SubprocessProxy.run()` 을 **판별 단계(`_determine`, 순수)** 와 **실행 단계**로 분리. 승인된 재진입 명령으로 전달된 뒤의 예외(timeout·spawn 오류·통신 오류·run 예외)에서 원본 미치환 명령으로 **절대 fallback 하지 않음**(코드상 `_run_original_fallback` 은 어떤 경로에서도 호출되지 않으며 `fallback_original_execution_count` 로 0 을 기록). timeout 은 자식 kill 후 `TimeoutExpired` 재던짐(상태 `EXECUTION_UNCERTAIN`), spawn 오류는 그대로 전파(`NOT_STARTED`). 재진입 시도·성공·실패·자식 PID·종료 상태를 `nested_invocations.events` 에 기록. |
| `RDR1-N04` 합성=실제 제어 분리 | 합성 모드에서도 **동일 제어 로직**(핀 검사·금지 인수 검사·경로 완전 일치 검사·기존 파일 덮어쓰기 금지·감사 재분류)을 그대로 통과한다. 다른 것은 **신뢰 앵커(pin-set)** 뿐: `--pin-set <JSON>`(mode=`SYNTHETIC_FIXTURE_PIN_SET`)이 fixture 파일 핀·기대 ID 핀·합성 승인 슬롯·금지 루트를 제공한다. 합성 pin-set 이 real 제품 경로(frozen E2E dir·expected ids·approved root)를 가리키면 `SYNTHETIC_PIN_SET_TARGETS_REAL_PRODUCT_PATH` 로 거부. |
| `RDR1-N03` rc 0 + manifest 실패 | 산출을 `original_exit_code` / `collector_validation_status` / `final_exit_code` 3단 분리. `manifest_ok=false` 이면 원본 rc==0 이어도 최종 종료코드는 **비-0**. 원본이 비-0 이면 그 값을 보존. |
| `RDR1-N05` 경로·출력 재분류 | `out_dir`·`temp_root` 뿐 아니라 `config_dir`·`state_dir` 도 승인 전용 슬롯과 **완전 일치**해야 쓰기 전 진행. 동결 폴더 내부·원장·`control`·타 후보 슬롯·이전 트랙 임시(root)·`/tmp`·`/workspace/dart`·`/workspace/iaas-interop` 침범 금지. 기존 파일 덮어쓰기 금지(O_EXCL; 비어 있지 않은 out/config/state dir 또는 기존 결과 파일이면 exit 64). 승인 출력 재분류는 디렉터리 접두부가 아니라 **정확한 파일명 허용 목록**(`e2e-test-results.json`·`e2e-trace.json`·`e2e-fault-point-results.json`·`e2e-recovery-invariant-results.json`·`e2e-collector-manifest.json`)으로만 판정. 예상 밖 출력 파일은 `unexpected_output_violations` 로 별도 기록. 정책 사본·상태 로그·매니페스트도 관측 목록에 포함. |
| `RDR1-N06` 필수 증거 조건 | `manifest_ok` 직접 조건에 `checks_rows_fields_ok`·`integrity_ok_after_readback`·trace 최초↔최종 해시 동일성·중첩 호출 횟수/자식 rc·`temp_root_cleaned_after`·`only_temp_area_root_changed`·승인 출력 정확 목록·`truncated` 확인을 모두 포함(`manifest_ok_conditions` 맵으로 항목별 기록). 행 검사는 공통 필드(id·group·description·status·elapsed_ms·truncated)를 **모든 행에** 요구하고 `"error" in r` 로 우회하지 않으며, 허용 상태값 `{PASS,FAIL,NA}`, PASS 는 `detail` 필수, FAIL 은 `error` 또는 `detail` 필수, `truncated=true` 금지. trace 최초↔최종 해시는 `artifact_readback.first_write_trace_sha256 == 디스크 sha256` 으로 검증하고, `test-results.json` 은 readback 블록 추가로 재기록되는 것이 정상임을 별도 기록한다. |
| `RDR1-N07` 기대 ID 사전 검증·증거 보존 | 기대 ID 파일 핀 검증(존재·바이트·sha·개수·목록 sha·형식)을 **실행 전(PRE)** 으로 이동, 실행 후 변경 여부도 대조. ID 판정은 집합 1:1·중복·누락·상태·상세 우선이고 **관측 순서 원형을 그대로 보존**하며 순서 차이(위치 수·첫 10개)를 별도 기록. 실행 후 JSON 파싱 실패 등에도 불완전 증거와 `FAIL_EVIDENCE_INCOMPLETE` 매니페스트를 보존하며 자동 재실행하지 않는다(`re_execution_allowed=false`, `automatic_retry=false`). |

## 2. CLI

```text
python3 -I -B -S e2e_109_collector_wrapper.py \
  --frozen-dir /workspace/downloads/iaas-offline-e2e-integration-01-v012 \
  --out-dir    /workspace/downloads/iaas-real-exec-02/results/e2e \
  --temp-root  /workspace/.tmp/iaas_real_exec_02/e2e/iaas_offline_e2e_01 \
  --config-dir /workspace/.tmp/iaas_real_exec_02/e2e_config \
  --state-dir  /workspace/.tmp/iaas_real_exec_02/e2e_collector_state \
  --expected-ids-file /workspace/downloads/iaas-verify-prep-track-c-independent-prep/expected-test-ids.json
```

- 합성 fixture 검증에서만 `--pin-set <synth_pin_set.json>` 을 추가한다(실제 승인 명령·후보에 포함 금지).
- 최상위 `--` 뒤 frozen args 는 **비어 있어야** 한다. `--no-out`·`--simulate-fail` 은 언제나 exit 64.

## 3. 종료코드

| 코드 | 의미 |
|---:|---|
| 0 | 원본 rc==0 **그리고** `manifest_ok=true` |
| 64 | 정책 거부(금지 인수·경로 경계·슬롯 불일치·기존 파일 덮어쓰기·잘못된 내부 재진입 계약·pin-set 오류) — 쓰기 0 |
| 78 | 핀 거부(동결 소스 핀 불일치·기대 ID 파일 미존재/불일치·손상) — 쓰기 0 |
| 그 외 비-0 | 원본 비-0 종료코드 보존, 또는 원본 rc==0 이지만 수집·검증 실패 → 1 |

## 4. 매니페스트 (`<out-dir>/e2e-collector-manifest.json`)

- `wrapper`(path·sha256·version·`synthetic_validation_mode`·pin_set 식별자), `frozen_pins`, `pins_ok`
- `expected_ids_pre` / `expected_ids_post` / `expected_ids_file_unchanged`
- `remapped_policy`(`temp_area.root` 1개 필드만 치환, `only_temp_area_root_changed`)
- `run`(started/finished/original_exit_code/run_error)
- `outcome`(original_exit_code·collector_validation_status·final_exit_code·manifest_ok·evidence_complete·execution_uncertain·re_execution_allowed=false·automatic_retry=false)
- `outputs`(4파일 bytes·sha256), `collection_contract_109`(집합·중복·누락·상태·`observed_ids` 원형·순서 차이·readback·재계산·trace 해시)
- `audit_classification`(동결 `classify_audit_writes` 래핑: 원본 분류값 `raw_original_external_write_events` 보존 + 정확 허용목록 `approved_output_*` + `unexpected_external_writes`)
- `write_guard`(L2 audit hook 위반 목록), `approved_output_policy`, `state_and_config_observation`
- `nested_invocations`(attempts/spawned/exited/child_pids/child_returncodes/timeouts/spawn_failures/uncertain/denied/fallback_original_execution_count/events)
- `reentry_contract`(token_sha256 만 기록, 원문 토큰 미기록), `temp_root_cleaned_after`, `only_temp_area_root_changed`
- `old_track_temp_root`(전후 존재 여부·미접촉), `frozen_dir_unchanged`, `manifest_ok`, `manifest_ok_conditions`

## 5. 합성 fixture 검증 (제품 코드 아님)

- fixture: `fixtures/synth_e2e/` — 동결 E2E 구조(HERE/DEFAULT_*/POLICY_PATH/POLICY/TEMP_ROOT, audit hook+classify, HERE 산출물 2곳, SUITE-02 중첩 `--simulate-fail --no-out`, readback 재기록, 109 기대 ID: `SYN-001..SYN-107` + `SUITE-01` + `SUITE-02`). 정책 temp 루트는 이전 트랙 경로 `/workspace/.tmp/iaas_offline_e2e_01` 그대로 두어 미접촉을 확인한다.
- 정상 합성 실행: `manifest_ok=true`, `collected=109`, `set_equal=true`, `all_pass=true`, 중첩 재진입 1회(자식 rc=1·PID 기록), `approved_output_write_events=4`, `deliverables_write_events=0`, 동결 fixture 무변경, 이전 트랙 temp 미생성.
- 음성 14종 + 사전 거부 8종은 `run_rr_tests.py` / `rr-01-44-results.json` (RR-01~RR-28) 로 재현한다.
