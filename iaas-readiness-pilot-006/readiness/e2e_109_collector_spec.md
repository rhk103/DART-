# READY-05 — E2E v0.1.2 상세 109개 ID 수집 계약 사양 (`ELR1-F07-G3`, EL-08A)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01` (READY-05)
- 대상 원본: `/workspace/downloads/iaas-offline-e2e-integration-01-v012/` (동결, 무수정)
  - `e2e_integration_tests.py` — 259,367 B, SHA-256 `783184f92a0216a597610941bcc72c0a8508da1951831e989136094e14a77d03`
  - `e2e_child_runner.py` — 31,514 B, SHA-256 `bc8033fd2cb4ed82623b3f24ab344ba902b3429e997fabaaae46ce997cbb7966`
  - `e2e_integrator.py` — 189,787 B, SHA-256 `b64d21436b3663aafcad355fb9a810076103e7b1a12584af9cb6b73a9ce6c15e`
  - `e2e_integration_policy.json` — 12,748 B, SHA-256 `d442cac9561b1cb16403b58cf090189e1bda6a9ddb46be171b5e8fa5664a4d6e`
- 상태: **수집 계약 사양 + 래퍼 초안 완성. 래퍼 기계장치는 합성 더미 픽스처로 검증 완료. 제품 E2E 109건 실행은 0회(NOT_RUN) — `ELR1-F07-G3` 확정은 hk 승인 + 실제 실행 후.**
- D-03 완전 분리. 실제 제품 663건 미실행.

## 1. 문제 정의 (정적 분석 재확인)

`e2e_integration_tests.py`의 `main()`(L3837~4123)에서 확인한 사실(직접 열람):

1. **`--no-out` 은 요약 카운트만 출력**(L4043~4051): `{"checks": summary["total"] 정수, "pass", "fail", "exit_code", "integrity_ok", "regression_24", "new_counterexamples", "recovery_final", "fault_points_all_match", "recovery_matrix_all_match", "simulated_fail_present"}` — 개별 109행 `checks[]` 배열·`artifact_readback` 없음.
2. **상세 4파일은 `--no-out` 없이 실행할 때만 `HERE`(동결 폴더) 안에 기록**: `HERE/test-results.json`(checks[] 109행), `HERE/e2e-trace.json`, `HERE/fault-point-results.json`, `HERE/recovery-invariant-results.json` (L4053~4078).
3. **임시 루트는 정책 JSON 하드코딩**: `TEMP_ROOT = Path(POLICY["temp_area"]["root"]).resolve()`(L47) = `/workspace/.tmp/iaas_offline_e2e_01`(이전 트랙 경로). CLI로 치환 불가.
4. **CLI 인수는 `--simulate-fail`, `--no-out` 2개뿐** — 출력·임시 경로를 바꿀 인수 없음.
5. **정책 temp 루트 검증 조건**(`e2e_integrator.py` L241): `str(ta).startswith("/workspace/.tmp/") and ta.name == "iaas_offline_e2e_01"`.
6. **감사 훅 분류**(`e2e_integration_tests.py` L219~241): 쓰기 open 경로 문자열이 `TEMP_ROOT/` → temp, `HERE/` → deliverables, 그 외 → external. `SUITE-03`은 실행 전 분류에서 `external_write_events == 0`·`deliverables_write_events` 침범 0을 요구. 자식(`e2e_child_runner.py` L34~54)은 `realpath(temp_root)` 밖 쓰기를 PermissionError로 차단.
7. **SUITE-02 중첩 자식**: `python -I -B -S <frozen script> --simulate-fail --no-out`를 `cwd=HERE`로 실행(L3885~3888). 이 자식도 정책의 이전 temp 루트를 읽으므로 부모만 치환하면 자식이 이전 트랙 temp에 쓰게 됨.
8. **readback**: `artifact_readback` 블록(L4079~4091) → 파일 재기록 → 최종 재읽기 재검증(L4099~4104), `readback_ok` false면 exit 1.

## 2. 해법 후보 비교

| 후보 | 내용 | 이 컨테이너 실측 | 판정 |
|---|---|---|---|
| **A** OS mount-namespace remap (`unshare -m` + bind) | 동결 원본 무수정, 별도 namespace에서 출력 4경로·이전 temp 경로만 bind-mount | **불가**: `unshare -m` EPERM, `unshare -Ur -m` EPERM, `max_user_namespaces=0`, `CapEff=0`, `NoNewPrivs=1`, `Seccomp=2`, `/dev/fuse` 없음, bwrap/proot 미설치 | 실행자 호스트가 CAP_SYS_ADMIN/userns를 허용하면 **최우선 채택**. PRE_EXEC에서 실측 후 가능/불가를 `UNSUPPORTED_MEASURED` 또는 성공 증거로 기록 |
| **B** 승인 경로치환 래퍼(동결 원본 무수정) | 래퍼가 동결 `e2e_integration_tests.py` **원문 바이트를 수정 없이** 컴파일·실행하되 제어된 전역·프록시만 치환 | **가능** — 합성 더미 픽스처로 기계장치 검증 완료(§4) | **이 환경에서 채택되는 경로** (래퍼 코드·해시는 hk 별도 승인 대상) |
| C | `--no-out` 요약만 수용 | 109 개별 ID·상세 없음 → 독립 비교 입력 부적격 | 기각(기존 판정 유지) |

## 3. 후보 B 래퍼 계약 (`e2e_109_collector_wrapper.draft.py`)

### 3.1 입력·출력 경로(READY-04 레이아웃)
- `--frozen-dir` `/workspace/downloads/iaas-offline-e2e-integration-01-v012` (읽기 전용)
- `--out-dir` `/workspace/downloads/iaas-real-exec-02/results/e2e`
- `--temp-root` `/workspace/.tmp/iaas_real_exec_02/e2e/iaas_offline_e2e_01` (정책 검증 조건 충족: `/workspace/.tmp/` 하위 + basename `iaas_offline_e2e_01`)
- `--config-dir` `/workspace/.tmp/iaas_real_exec_02/e2e_config` (치환 정책 사본)
- `--state-dir` `/workspace/.tmp/iaas_real_exec_02/e2e_collector_state`
- `--expected-ids-file` `/workspace/downloads/iaas-verify-prep-track-c-independent-prep/expected-test-ids.json` (핀 SHA-256 `11aeed55…76c3`, 66,614 B)
- 산출 파일: `<out-dir>/e2e-test-results.json` · `e2e-trace.json` · `e2e-fault-point-results.json` · `e2e-recovery-invariant-results.json` · `e2e-collector-manifest.json`

### 3.2 치환 대상(원본 파일 수정 0)
1. **원본 핀 대조**: 위 4파일 SHA-256·바이트를 핀과 비교, 불일치 시 실행 전 즉시 실패(exit 78).
2. **정책 사본**: 원본 정책 JSON에서 `temp_area.root` **1개 필드만** 전용 temp 경로로 치환 → `--config-dir/e2e_integration_policy.remapped.json`. `only_temp_area_root_changed == true`를 manifest에 기록.
3. **전역 네임스페이스 치환**(동결 소스를 `compile()`→`exec()`로 제어된 ns에서 실행):
   - `POLICY_PATH`→정책 사본, `POLICY`→사본 내용, `TEMP_ROOT`→전용 temp
   - `DEFAULT_RESULTS`→`<out>/e2e-test-results.json`, `DEFAULT_TRACE`→`<out>/e2e-trace.json`
   - `HERE`→프록시: `HERE / "fault-point-results.json"`→`<out>/e2e-fault-point-results.json`, `HERE / "recovery-invariant-results.json"`→`<out>/e2e-recovery-invariant-results.json`, 그 외(`e2e_integrator.py` 읽기, `str(HERE)`, `HERE.resolve()`)는 동결 폴더 그대로.
4. **`subprocess.run` 프록시**: SUITE-02의 중첩 `[python, -I, -B, -S, <frozen script>, --simulate-fail, --no-out]` 호출만 같은 래퍼 재진입(argv 치환)으로 보내 그 자식도 remap된 temp·정책을 쓰게 한다. 이 자식은 `--no-out`이라 요약 JSON 한 줄만 stdout에 출력(부모가 마지막 줄 파싱) — 래퍼는 stdout에 아무것도 쓰지 않고 stderr·state 로그만 쓴다.
5. **`classify_audit_writes` 래핑**: 원본 분류 결과를 받아 `<out-dir>` 밖 쓰기만 external로 남기고, `<out-dir>` 쓰기는 `approved_output_write_events`로 분리(원본 `raw_original_external_write_events` 보존). `deliverables_write_events`(동결 폴더 쓰기)는 0이어야 한다.
6. **L2 쓰기 거부 가드**(PEP 578 `sys.addaudithook`): 동결 폴더 내부로의 쓰기 open은 `PermissionError(WRAPPER_FROZEN_WRITE_DENIED)`로 차단·기록.
7. **동결 폴더 스냅샷**: 실행 전·후 동결 폴더 전체 SHA-256 대조(`frozen_dir_unchanged`).

### 3.3 109-ID 수집 계약 (`e2e-collector-manifest.json` → `collection_contract_109`)
- 원천: `<out>/e2e-test-results.json`의 `checks[]` — 109행, 각 행 `{group, id, description, status, detail|error, elapsed_ms, truncated}`.
- 대조 기준: `expected-test-ids.json`의 `candidates[id="e2e"].ids`(109개). 기록 항목:
  - `collected`(행 수=109), `missing`=[], `unexpected`=[], `duplicates`=[]
  - `set_equal`=true (109 집합 1:1)
  - `id_list_sha256` = `sha256(json.dumps(ids, ensure_ascii=False, separators=(',',':')))` — 고정 기대 핀 `046e48f57655a9c1976062b45f02cb48c16e3cafde9024011c608c71cc0aa289`(기대 목록 순서 기준)
  - `order_equal_to_expected` — 참고 기록. **주의(실측)**: 기대 목록 순서(=제출 test-results.json checks[] 순서)는 스크립트의 `EXPECTED_TEST_IDS = REGRESSION+NEW+V012` 상수 순서와 **89개 위치에서 다르다**(SUITE-01이 맨 끝에 추가되는 등 등록 순서 차이). E2E 자체 `build_integrity`도 집합 비교(순서 무관)다. → 계약은 **집합 1:1 + ID별 status/detail 대조**를 판정 근거로 하고, 순서는 참고값으로만 기록한다.
  - `status_counts`(기대 기준선: PASS 109 / FAIL 0 / NA 0), `all_pass`
  - `readback.ok`·`integrity_ok_after_readback`, 그리고 래퍼가 동결 함수 `build_integrity`·`summarize`로 디스크 문서를 **재계산**한 `recomputed_integrity_ok`·`recomputed_summary_matches`
- `manifest_ok` = 위 전부 성립 && 4출력 파일 존재 && 동결 폴더 무변경 && 가드 위반 0 && exit_code 0.

### 3.4 사전 생성된 기대 목록(`e2e_109_expected_ids.json`)
- 동결 스크립트 AST 정적 파싱(실행 아님): `REGRESSION_TEST_IDS` 24 + `NEW_TEST_IDS` 52 + `V012_TEST_IDS` 33 = **109**.
- 기대 목록(`expected-test-ids.json`)과 집합 일치 109/109, 순서는 89개 위치 상이(위 주의).

## 4. 합성 더미 픽스처 기계장치 검증 (제품 코드 아님)

- 픽스처: `.tmp/iaas_readiness_01/synth_fixture/` — 동결 E2E와 같은 모듈 구조(HERE/DEFAULT_RESULTS/DEFAULT_TRACE/POLICY_PATH/POLICY/TEMP_ROOT, 감사 훅+classify, HERE 쓰기 2곳, readback 재기록, SUITE-02 중첩 `--simulate-fail --no-out` 자식)를 갖는 4-ID 미니 픽스처. 정책 temp root는 실제 이전 트랙 경로 `/workspace/.tmp/iaas_offline_e2e_01`로 두어 미접촉을 확인.
- 실행 결과(`e2e_collector_synthetic_validation.json`):
  - 4출력 `e2e-` 접두 파일 생성, `collected=4`, `set_equal=true`, `all_pass=true`, `readback.ok=true`, `recomputed_integrity_ok=true`, `recomputed_summary_matches=true`, `manifest_ok=true`, exit 0
  - 중첩 호출 1회가 래퍼로 재진입(`NESTED_SIMULATE_FAIL_REDIRECTED_TO_WRAPPER`), 자식 rc=1·fail=1 요약 정상
  - 감사 분류(after): `temp_area_write_events=2`, `deliverables_write_events=0`, `external_write_events=0`, `approved_output_write_events=4`(원본 분류값 `raw_original_external_write_events=4` 보존)
  - 동결 픽스처 폴더 before/after 해시 동일, 이전 트랙 temp `/workspace/.tmp/iaas_offline_e2e_01` 실행 전·후 **ABSENT**(생성 0), remap temp 정리 완료
  - 정책 사본 `only_temp_area_root_changed=true`
- 한계: **제품 E2E v0.1.2(109건)는 실행하지 않았다** — 합성 픽스처는 래퍼의 경로 치환·감사 분류·중첩 재진입·readback 기계장치만 검증한다. 제품 실행 실측은 CONTROLLED RUN(별도 hk 승인)에서만 얻을 수 있다.

## 5. `ELR1-F07-G3` 확정 조건과 잔여 미확인

확정에 필요한 것:
1. hk가 본 수집 계약(후보 B 래퍼)을 승인하고 **래퍼 파일 해시를 승인 레코드에 핀 고정**(초안 현재 해시는 `e2e_collector_synthetic_validation.json`·`SHA256SUMS.txt`에 기록).
2. CONTROLLED RUN에서 후보 B로 E2E 109건을 실제 수집(109/109 집합 일치·누락 0·상태 비교 가능·readback ok·동결 폴더 무변경) 확인.
3. (선택) 실행자 호스트가 후보 A(mount namespace)를 지원하면 A로 수집하고 B는 예비로 둔다.

→ 현재 `ELR1-F07-G3` 상태는 여전히 **UNCONFIRMED**(사양·래퍼 초안·합성 검증까지 완료, 제품 실행 실측은 불가·미실행). `EX10-OPEN-08`/`EL-08A`는 "계약 미확정"에서 "계약 초안 확정·승인 대기"로 진전.
