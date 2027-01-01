# READY-04/05/06-R1 — Durable Mailbox v0.13 130-ID 전용 수집 래퍼 계약 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` (R1-E, `RDR1-N10`)
- 구현: `mailbox_130_collector_wrapper.py` — 버전 **`0.1.0-r1`** (신규, 동결 Mailbox v0.13 원본 무수정)
- 기대 ID 핀: `mailbox_130_expected_ids.json` (130 IDs, bytes 1,640, sha256 `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f`, 목록 sha `6a14509b…46426`)
- 상태: **R1 후보 · 미승인**. 제품 Mailbox 실행 횟수 = **0**.

## 1. 왜 TRACK_C 단독 치환으로는 부족한가 (RDR1-N10)

동결 `mailbox_tests.py` 정적 확인 결과:

1. **Z-04 는 `args.trace` 가 아니라 고정 경로** `(DELIVERABLES / "e2e-demo-trace.json")` 을 다시 읽는다 → 새 trace 경로(`--trace`)를 써도 Z-04 는 기존 동결 파일을 읽는다.
2. **T-05 는 `DELIVERABLES`/`TRACK_C` 기준으로 쓰기를 분류**한다. 새 출력 경로 쓰기는 external 로 판정되어 `external_write_events == 0` 이 깨진다.
3. **SUITE-02 는 중첩 자식** `[python, -I, -B, -S, <frozen script>, --inner-force-fail, --no-cleanup, --no-wipe, --results, <track_c>/neg_results.json]` 을 새 프로세스로 실행한다 → 부모 네임스페이스의 `TRACK_C` 치환이 자식에 전달되지 않는다.
4. **cleanup** 이 `TRACK_C` 내용을 지우고 `rmdir` 한다 → 전용 슬롯 소유권·비어 있음이 보장되어야 한다.
5. **`/tmp` 사전조건**: T-03/T-05/T-06 이 `sorted(os.listdir("/tmp")) == []` 를 요구한다. 파일시스템 여유 바이트만으로는 디렉터리 항목이 빈다는 것을 증명하지 못한다.

## 2. 래퍼 구성 (MB-R01 ~ MB-R10)

| ID | 구현 |
|---|---|
| MB-R01 | 동결 `mailbox_tests.py` 원문 바이트를 compile/exec 하고 전역 `TRACK_C` 만 승인 전용 슬롯 `/workspace/.tmp/iaas_real_exec_02/mailbox/track_c` 로 치환. 전용 슬롯은 실행 전 완전 일치 검사(승인 루트 하위·basename `track_c`·`/workspace/.tmp/` 하위)를 통과해야 한다. |
| MB-R02 | `DELIVERABLES` 를 프록시로 치환: `DELIVERABLES / "e2e-demo-trace.json"` 만 승인된 **신규 trace** 경로로 매핑하고 `resolve()`·`str()` 은 동결 폴더를 유지(classify 의미 보존). Z-04 는 신규 trace 를 다시 읽어 일치를 검증한다. |
| MB-R03 | `classify_audit_writes` 래핑: 원본 분류값(`raw_original_external_write_events`) 보존, **정확한 파일명 2종**(`mailbox-test-results.json`·`mailbox-e2e-demo-trace.json`)만 `approved_output` 으로 분리, 그 밖의 쓰기는 external 로 남겨 위반 기록. T-05 는 `external_write_events == 0` 유지. |
| MB-R04 | `sys.modules["subprocess"]` 프록시(동결 코드의 함수 내부 지역 `import subprocess` 도 가로챔). 동결 스크립트 호출 중 **정확한 패턴** `[--inner-force-fail, --no-cleanup, --no-wipe, --results, <track_c>/neg_results.json]` 만 부모의 1회용 토큰 계약으로 같은 래퍼에 재진입. 그 외 동결 스크립트 호출(이전 경로 `--results` 포함)은 실행 없이 차단(`NESTED_INVOCATION_DENIED`). 판별/실행 분리, 예외 시 원본 fallback 0, 자식 PID·종료 상태 기록. |
| MB-R05 | 전용 track_c 슬롯이 비어 있지 않으면 실행 전에 exit 64 로 차단하고 **아무것도 삭제하지 않는다**. 동결 cleanup 은 치환된 전용 슬롯에만 작용한다. 기존 이전 경로 `/workspace/.tmp/iaas_transition_01/track_c` 는 전후 존재 여부만 관측(전후 동일=미접촉). |
| MB-R06 | `/tmp` 디렉터리 항목을 실행 전·후 별도 확인. 비어 있지 않으면 `TMP_DIRECTORY_NOT_EMPTY_PRECONDITION_FAILED` 로 차단(삭제 0). 실행 중 `/tmp` 쓰기는 L2 audit hook 이 거부한다. |
| MB-R07 | 동결 `_final_integrity()`·재기록·재검증 경로를 그대로 실행. 래퍼가 디스크 결과를 다시 읽어 130행·ids/순서·detail/error·truncated 0·totals/groups 를 독립 확인. **원본 종료코드 5(integrity failure)를 그대로 보존**(최종 종료코드 5). |
| MB-R08 | 매니페스트 `collection_contract_130` 에 130행 집합·상태·상세 검증 결과와 신규 trace(경로·해시·파싱·Z-04 행 PASS·results harness 경로 결합)를 결합. |
| MB-R09 | 동결 폴더의 `e2e-demo-trace.json` 해시 전후 대조(`frozen_trace.unchanged`) 및 미사용(`used_as_z04_target=false`, `z04_reread_target=<신규 trace>`). 동결 trace 해시가 신규 trace 해시와 같거나 경로가 동결 trace 면 사용으로 기록. |
| MB-R10 | 결과 디렉터리 목록·감사 분류·상태 디렉터리 목록에서 허용 목록 밖 파일을 위반으로 기록(`unexpected_output_files`, `unexpected_from_audit`, `unexpected_state_files`). |

## 3. CLI (승인 후보 R1 확정 argv)

```text
python3 -I -B -S /workspace/downloads/iaas-independent-execution-readiness-01-r1/mailbox_130_collector_wrapper.py \
  --frozen-dir /workspace/downloads/iaas-mailbox-offline-v013 \
  --track-c /workspace/.tmp/iaas_real_exec_02/mailbox/track_c \
  --results /workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-test-results.json \
  --trace   /workspace/downloads/iaas-real-exec-02/results/mailbox/mailbox-e2e-demo-trace.json \
  --state-dir /workspace/.tmp/iaas_real_exec_02/mailbox_collector_state \
  --expected-ids-file /workspace/downloads/iaas-independent-execution-readiness-01-r1/mailbox_130_expected_ids.json
```

- 최상위 frozen args 는 비어 있어야 한다(`--inner-force-fail` 등 차단, exit 64).
- 합성 fixture 검증 전용 `--pin-set` 은 실제 승인 명령에 포함하지 않는다.
- 종료코드: 0(원본 0 & manifest_ok) / 64(정책 거부) / 78(핀 거부) / 원본 비-0(예: 5) 보존 / 1(원본 0 & 수집 실패).

## 4. 매니페스트 (`<results dir>/mailbox-collector-manifest.json`)

`outcome`(3단 분리 + `exit_5_preserved`), `frozen_pins`(mailbox_tests.py·durable_mailbox.py·real 모드 legacy 읽기 의존성 3모듈), `expected_ids_pre/post`, `collection_contract_130`, `readback_contract`, `audit_classification`, `write_guard`, `approved_output_policy`, `frozen_trace`, `nested_invocations`, `reentry_contract`, `track_c_cleaned_after`, `old_track_c`, `tmp_observation`, `frozen_dir_unchanged`, `manifest_ok`, `manifest_ok_conditions`.

## 5. 합성 fixture 검증 (제품 코드 아님)

- fixture: `fixtures/synth_mailbox/` (`mailbox_tests.py`·`durable_mailbox.py`·`e2e-demo-trace.json`) — 130 체크(`MB-001..MB-117`, `MB-Z04`, `MB-SUITE-01/02`, `MB-T01..MB-T10`), 고정 재독해 Z-04, audit hook+classify, SUITE-02 중첩 `--inner-force-fail`, final readback+exit 5, cleanup, `/tmp` 확인.
- 정상 합성 실행: `manifest_ok=true`, `collected=130`, `set_equal=true`, `all_pass=true`, 신규 trace Z-04 PASS, 동결 trace 무변경·미사용, `audit external_write_events=0`(raw 1 → approved 1), `nested child rc=1`, `tmp` 전후 `[]`.
- 음성·사전 거부(RR-33~RR-36, RR-44)는 `rr-01-44-results.json` 참조.
