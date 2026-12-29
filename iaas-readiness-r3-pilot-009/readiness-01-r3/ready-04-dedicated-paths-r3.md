# READY-04-R1 — 전용 경로 레이아웃·후보별 계약 교정 (`R1-C`, `R1-D`, `R1-E`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1`
- 기존 `ready-04-dedicated-paths.md`(19파일, 무수정)의 R1 교정본. 레이아웃 원칙은 유지하고 후보별 계약·경로 강제를 교정한다.

## 1. R1 교정 사항

| 결함 | 교정 |
|---|---|
| `RDR1-N08` Runtime 위치 인자 | 마지막 위치 인자를 `/workspace/downloads/iaas-runtime-build-v0284/candidate` 로 정정. 동결 `runtime_build_tests.py` 는 `_POS_ARGS[0]` 을 `sys.path.insert(0, TARGET)` 후 `import env_verify, runtime_build` 한다. `candidate/env_verify.py`(95,694B, `51fe029f…`)·`candidate/runtime_build.py`(160,997B, `56eb4168…`) 존재·SHA 정적 확인 완료, 루트 디렉터리에는 해당 모듈이 없음을 실측(`pre-fix-repro.json` N08). 승인 후보 `static_import_target_verification` 에 결합. |
| `RDR1-N09` Adapter 결과 키 | 원시 결과 배열 키를 `checks[]` → **`results[]`**(128행)로 정정. `detail_source = "results[] (128 rows) + summary.artifact_readback_ok + summary.artifact_bytes"`. 원시 파일은 기존 형식 그대로 보존하고 공통 스키마 변환은 `raw_result_array_key` 매핑으로 수행. |
| `RDR1-N10` Mailbox 경로 | TRACK_C 단독 치환 불가 판정에 따라 `mailbox_130_collector_wrapper.py`(0.1.0-r1) 도입: 전용 `--track-c`, `--results`/`--trace` 전용 출력, `--state-dir`, `--expected-ids-file`. `DELIVERABLES` 프록시로 Z-04 재독해 대상을 신규 trace 로 일치, 정확 파일명 2종만 approved_output 재분류, 중첩 자식은 같은 경계로 재진입. |
| `RDR1-N05` 경로 강제 | `out_dir`·`temp_root` 뿐 아니라 `config_dir`·`state_dir`(Mailbox: `track_c`·`state_dir`)도 **승인 전용 슬롯과 완전 일치**를 쓰기 전에 강제. 동결 폴더·원장·control·타 후보 슬롯·이전 트랙 경로 침범 금지. 기존 파일·비어 있지 않은 슬롯 덮어쓰기 금지(O_EXCL). |

## 2. 확정 경로 슬롯 (승인 후보 R1 `approved_paths_proposed.exact_slots`)

| 구분 | 슬롯 |
|---|---|
| 전용 임시 루트 | `/workspace/.tmp/iaas_real_exec_02/` |
| 전용 출력·증거 루트 | `/workspace/downloads/iaas-real-exec-02/` |
| 원장(권고) | `/workspace/iaas-executor-ledger/` |
| Runtime | 결과 `results/runtime/runtime-test-results.json` (stdout JSON 캡처), CLI: `runtime_build_tests.py /workspace/downloads/iaas-runtime-build-v0284/candidate` |
| Adapter | `--sandbox /workspace/.tmp/iaas_real_exec_02/adapter_sandbox` · `--out /workspace/downloads/iaas-real-exec-02/results/adapter/adapter-test-results.json` · `--runtime /workspace/downloads/iaas-runtime-build-v0284/candidate` · `--runtime-root /workspace/downloads/iaas-runtime-build-v0284` |
| Mailbox | 래퍼 0.1.0-r1: `--frozen-dir /workspace/downloads/iaas-mailbox-offline-v013` · `--track-c /workspace/.tmp/iaas_real_exec_02/mailbox/track_c` · `--results …/results/mailbox/mailbox-test-results.json` · `--trace …/results/mailbox/mailbox-e2e-demo-trace.json` · `--state-dir /workspace/.tmp/iaas_real_exec_02/mailbox_collector_state` · `--expected-ids-file …/iaas-independent-execution-readiness-01-r1/mailbox_130_expected_ids.json` |
| E2E | 래퍼 0.2.0-r1: `--frozen-dir /workspace/downloads/iaas-offline-e2e-integration-01-v012` · `--out-dir …/results/e2e` · `--temp-root /workspace/.tmp/iaas_real_exec_02/e2e/iaas_offline_e2e_01` · `--config-dir /workspace/.tmp/iaas_real_exec_02/e2e_config` · `--state-dir /workspace/.tmp/iaas_real_exec_02/e2e_collector_state` · `--expected-ids-file /workspace/downloads/iaas-verify-prep-track-c-independent-prep/expected-test-ids.json` |

금지 루트(예): `/workspace/iaas-executor-ledger`, `<out_root>/control`, `<out_root>/results/{runtime,adapter,mailbox,e2e}` 교차 침범, `<out_root>/evidence`, `<out_root>/logs`, 이전 트랙 임시(`/workspace/.tmp/iaas_transition_01`, `/workspace/.tmp/iaas_offline_e2e_01`, `iaas_cb_final_01`, `iaas_consumer_boundary_01`, `iaas_trust_closure_01`, `iaas_readiness_01`), `/tmp`, `/workspace/dart`, `/workspace/iaas-interop`.

## 3. 쓰기 전 강제 규칙 (래퍼 2종 공통)

1. 승인 슬롯 **완전 일치**(`resolve()` 기준) — 하나라도 다르면 exit 64, 쓰기 0.
2. 금지 루트·타 후보 슬롯 침범 → exit 64, 쓰기 0.
3. 기존 파일 덮어쓰기 금지: 결과/매니페스트/정책 사본/계약 파일은 O_EXCL(`"xb"`). 비어 있지 않은 출력·상태·전용 슬롯이면 실행 전 차단(삭제 0).
4. `temp_root`(E2E)는 정책 검증 조건(`/workspace/.tmp/` 하위 + basename `iaas_offline_e2e_01`)을 만족해야 하고, 비어 있지 않으면 실행 전 차단.
5. Mailbox `track_c` 는 basename `track_c`, `/workspace/.tmp/` 하위, 비어 있지 않으면 차단(RR-36).
6. `/tmp` 디렉터리 항목 0 사전 확인(Mailbox), 비어 있지 않으면 차단·삭제 0.
7. L2 audit hook: 동결 폴더·금지 루트·승인 밖 경로 쓰기 open 거부 + 위반 기록.

## 4. 승인 출력 정책 (정확 파일명 허용 목록)

- E2E: `e2e-test-results.json`, `e2e-trace.json`, `e2e-fault-point-results.json`, `e2e-recovery-invariant-results.json`, `e2e-collector-manifest.json`.
- Mailbox: `mailbox-test-results.json`, `mailbox-e2e-demo-trace.json`, `mailbox-collector-manifest.json`.
- 감사 분류 `external_writes` 중 **정확히 허용된 경로**만 `approved_output_*` 로 재분류하고 원본 분류값(`raw_original_external_write_events`)을 보존한다. 디렉터리 접두부만 같은 예상 밖 출력은 approved 로 편입하지 않고 `unexpected_output_*` 위반으로 기록한다.
- 정책 사본(E2E `e2e_config/e2e_integration_policy.remapped.json`), 상태 로그(E2E `e2e_collector_state/*`, Mailbox `mailbox_collector_state/*`), 매니페스트도 관측 목록에 포함(`state_and_config_observation`, `approved_output_policy`, `state_observation`).


---

## R2 추가 교정 (RDR2-N05, R2-E) — 최종 봉인 영수증 파일과 디렉터리 허용 목록

- 전용 경로 레이아웃(/workspace/downloads/iaas-real-exec-02/, /workspace/.tmp/iaas_real_exec_02/)과 승인 슬롯 완전 일치는 R1 그대로 유지한다.
- 결과 디렉터리 허용 파일 목록에 래퍼가 작성하는 **최종 봉인 영수증**을 추가했다.
  - Mailbox: `mailbox-test-results.json`, `mailbox-e2e-demo-trace.json`, `mailbox-collector-manifest.json`(잠정), `mailbox-collector-final-receipt.json`(최종), 불일치 시 `mailbox-collector-final-receipt-conflict.json`
  - E2E: `e2e-test-results.json`, `e2e-trace.json`, `e2e-fault-point-results.json`, `e2e-recovery-invariant-results.json`, `e2e-collector-manifest.json`(잠정), `e2e-collector-final-receipt.json`(최종), 불일치 시 `e2e-collector-final-receipt-conflict.json`
- 최종 수락자는 매니페스트 단독으로 성공을 확정할 수 없다. `verify_final_evidence(manifest, receipt, process_returncode, results_dir=...)` 가 영수증·매니페스트 sha·반환코드·디렉터리 목록을 모두 대조한다.

R2 검증: RR-57 · RR-58 PASS.

---

## R3 부록 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3`)

- 경로 레이아웃·전용 슬롯은 R2 와 동일(변경 없음).
- R3-A `verify_final_evidence()` 는 `results_dir` 필수 + 승인 경계 확인: E2E `manifest.paths.out_dir` == `results_dir`, Mailbox `manifest.paths.results_file`·`trace_file` 부모 == `results_dir`, manifest/receipt 실재 위치 == `results_dir`.
- 다른 후보 디렉터리·미제공·부재·파일 경로는 `RESULTS_DIR_REQUIRED`/`RESULTS_DIR_MISSING`/`RESULTS_DIR_NOT_DIRECTORY`/`MANIFEST_OUTSIDE_RESULTS_DIR`/`RESULTS_DIR_NOT_APPROVED_CANDIDATE_DIR` 로 거부.
