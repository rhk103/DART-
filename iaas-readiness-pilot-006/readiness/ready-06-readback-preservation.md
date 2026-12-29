# READY-06 — 기존 `readback` 검증 절차 유지 확인 (`ELR1-F07-G4`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01` (READY-06)
- 대상: 실제 663건 후보 4종의 결과 저장·재검증(`readback`) 절차가 전용 출력 경로(READY-04) 및 경로치환 래퍼(READY-05)에서도 **원형 그대로 보존(우회 0)**되는지 정적 추적.
- 상태: **정적 추적·보존 계약 완료. 실제 실행 실측은 CONTROLLED RUN 대기(UNCONFIRMED 유지).**

## 1. 후보별 readback 절차 (동결 원본 정적 분석)

| 후보 | 원본 위치 | readback 방식(코드 근거) | `--no-out`/경로 변경 시 영향 | 전용 경로에서 보존 여부 |
|---|---|---|---|---|
| **runtime_v0284** | `iaas-runtime-build-v0284/runtime_build_tests.py` | 파일 미기록. stdout으로 JSON 문서(checks[] 포함) 출력. | 파일 없음 → 파일 readback 대상 아님. Orchestrator가 **stdout 원문 바이트를 그대로 캡처·영속**(`results/runtime/runtime-test-results.json`) 후 sha256·바이트·JSON 파싱·`totals` 재계산(292P/0F/4NA)·checks 296 ID 집합 대조로 재검증. | 유지(오히려 캡처 재검증을 추가) |
| **exec_adapter_v011** | `exec_adapter_tests.py` L2445~2481 | `--out`에 문서 기록 → 같은 파일을 다시 읽어 `len(results)`·`summary.totals`·`integrity.ok` 대조 → `artifact_bytes` 안정화까지 최대 4회 재기록 → 최종 재읽기로 `build_integrity` 재계산==`integrity`==on-disk 일치 확인 → `summary.artifact_readback_ok` 기록. | `--no-out`이면 `artifact_readback_ok = None`(readback 상실). `--out` 기본값은 동결 폴더. | **`--out <전용경로>` 지정(≥ no-out 금지) 시 원형 readback 그대로 수행.** 경로 인수만 치환 |
| **durable_mailbox_v013** | `mailbox_tests.py` L5849~5881 | 기록 → `_final_integrity()`가 디스크에서 다시 읽어 on_disk_checks 수·ids/순서·detail/error 존재·truncated 0·totals·groups 대조 → 결과에 `final_results_integrity` 부기 재기록 → 재검증, `on_disk != written` 또는 fi 불일치면 exit 5. | 기록 위치는 `--results`/`--trace`로 분리 가능(원형 유지). temp `TRACK_C`는 하드코딩 → 래퍼로 temp만 치환. | **`--results/--trace <전용경로>` + temp 래퍼 치환 시 원형 readback 그대로 수행.** |
| **e2e_integration_v012** | `e2e_integration_tests.py` L4053~4116 | 4파일 기록 → `test-results.json`을 다시 읽어 `build_integrity`·`summarize` 재계산·`artifact_readback` 블록 추가(첫 기록 바이트·sha256 포함) → 재기록 → 최종 재읽기 재검증, `readback_ok` false면 exit 1. `e2e-trace.json`은 해시 후 재기록하지 않아 디스크 해시==첫 기록 해시. | `--no-out`이면 readback 없음. 기본 출력은 동결 폴더. | **래퍼는 경로만 치환하고 readback 코드 경로는 그대로 실행.** 래퍼가 디스크 문서를 동결 함수로 한 번 더 재계산하고 `artifact_readback.ok`·`integrity_ok_after_readback`를 manifest에 기록. |

## 2. 보존 계약(우회 0 요구사항)

1. **`--no-out` 금지**: E2E·Adapter는 `--no-out`을 실제 수집 실행에 사용하지 않는다(상세·readback 상실). E2E의 `--no-out`은 SUITE-02 중첩 실패주입 자식에만 원래 코드가 사용한다(요약만 필요·래퍼가 재진입 치환).
2. **치환 범위 한정**: 경로치환 래퍼는 (a) 출력·임시 경로, (b) 정책 사본 `temp_area.root`, (c) 감사 분류의 `approved_output` 재분류, (d) 중첩 자식 재진입만 바꾼다. **결과 문서 작성·재기록·재검증 함수와 값(`build_integrity`, `summarize`, `artifact_readback`, `_final_integrity`, adapter `build_integrity`)은 수정하지 않는다.**
3. **래퍼 자체의 2차 재검증**: 래퍼는 실행 후 디스크 문서를 읽어 동결 함수로 `build_integrity`·`summarize`를 재계산해 문서 내 `integrity`·`summary`·`artifact_readback.ok`와 대조한다(합성 검증에서 `recomputed_integrity_ok=true`, `recomputed_summary_matches=true` 확인).
4. **해시 결속 기록**: 결과 파일별 `bytes`·`sha256`, `artifact_readback.first_write_results_sha256` / `first_write_trace_sha256`, (E2E) `e2e-trace.json` 디스크 sha256 == first_write_trace_sha256 검증 가능.
5. **독립 검증자 후행 재검증**: 실행 종료 후 독립 검증자가 결과 파일 sha256·`artifact_readback`·`summary`·체크 ID 109(128·130·296) 집합을 다시 계산한다. 결과 파일을 수정·덮어쓰지 않는다(과거 원시 실행 자료 덮어쓰기 재발 방지, FCB-OBS-03 원칙).

## 3. 검증 결과

- 정적 추적: 위 4후보 모두 readback/재검증 코드 경로가 동결 원본에 존재하며, 전용 경로(READY-04)와 래퍼(READY-05) 설정에서 이를 우회하는 인수·경로가 없음을 코드 열람으로 확인.
- 합성 픽스처 검증(제품 아님): 래퍼 경유 시 readback 블록 생성·재기록·최종 재검증이 remap 경로에서 그대로 동작(`readback.ok=true`, `integrity_ok_after_readback=true`, `recomputed_integrity_ok=true`).
- 미확인: 실제 제품 4후보의 전용 경로 실행 실측은 CONTROLLED RUN(별도 hk 승인) 대기 → `ELR1-F07-G4 UNCONFIRMED` 유지.
