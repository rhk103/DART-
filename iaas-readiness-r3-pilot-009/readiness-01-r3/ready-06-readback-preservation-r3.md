# READY-06-R1 — readback 보존 계약과 최종 성공 조건 (`R1-B`, `R1-D`, `R1-E`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1`
- 기존 `ready-06-readback-preservation.md`(19파일, 무수정)의 R1 교정본. 정적 추적 결과는 유지하고, 후보별 **최종 독립 성공 조건**과 해시 의미를 명확히 한다.

## 1. 후보별 readback 과 최종 성공 조건

| 후보 | readback 방식(동결 코드, 무수정) | 최종 독립 성공 조건 |
|---|---|---|
| Runtime | 파일 없음 — stdout JSON 문서 | **원본 rc==0** + stdout 원문 바이트 캡처·sha256 + JSON 파싱 + `checks[]` 296행 + `totals` 재계산(292P/0F/4NA) + 기대 ID 296 집합 대조 |
| Adapter | `--out` 기록 → 재독해 → `artifact_bytes` 안정화(최대 4회) → 최종 재독해 무결성 재계산 | **원본 rc==0** + 최종 stdout `summary.artifact_readback_ok == true` + 실제 파일 `results[]` **128행** + `summary.artifact_bytes == 실제 파일 바이트` + 디스크 `build_integrity(results)` 재계산 == `integrity`(ok=true) == stdout `integrity` + stdout/디스크 totals 불일치 0 |
| Mailbox | 기록 → `_final_integrity()` 디스크 재독해 → `harness.final_results_integrity` 부기 재기록 → 재검증, 불일치 시 **exit 5** | **원본 rc==0**(5 는 5 로 보존) + `checks[]` 130행 + `final_results_integrity` 전 항목 true + `exit_code` 필드 일관 + 신규 trace 존재·파싱·Z-04 일치 + `manifest_ok` |
| E2E | 4파일 기록 → `test-results.json` 재독해 → `artifact_readback` 부기 → 재기록 → 최종 재검증, `readback_ok` false 면 exit 1 | **원본 rc==0** + `artifact_readback.ok == true` + `integrity_ok_after_readback == true` + `checks[]` 109행 집합·상태·상세 + `build_integrity`/`summarize` 독립 재계산 일치 + trace 최초↔최종 해시 동일 + 4출력 존재 + `manifest_ok` |

## 2. 해시 의미 구분 (RDR1-N06)

- **`e2e-trace.json`**: 최초 기록 후 재기록되지 않는다 → `artifact_readback.first_write_trace_sha256 == 디스크 최종 sha256` 이어야 한다. 래퍼는 실제로 이 **동일성**을 검사해 `manifest_ok` 직접 조건에 넣는다(RR-20).
- **`e2e-test-results.json`**: readback 블록을 덧붙여 **재기록**된다 → 최초 기록 해시(`first_write_results_sha256`)와 최종 디스크 해시는 다른 것이 정상이다. 래퍼는 두 값을 모두 기록하고 `final_equals_first=false` 를 정상으로 기록한다. 최종 성공은 디스크 문서의 `artifact_readback.ok`·재계산 일치·행 검증으로 판정한다.
- Mailbox 결과 파일도 `final_results_integrity` 부기로 재기록된다 → 최종 디스크 문서의 행·totals·groups·final_results_integrity 로 판정한다.

## 3. 래퍼의 2차 독립 재검증

- E2E 래퍼: 디스크 `test-results.json` 을 읽어 동결 함수(`build_integrity(checks, False)`·`summarize(checks)`)로 재계산 → 문서 `integrity`·`summary` 와 대조. `artifact_readback.ok=true` 인데 재계산이 불일치하면 `recomputed_summary_matches=false` 로 검출(RR-19).
- Mailbox 래퍼: 디스크 결과를 다시 읽어 행 스키마·집합·중복·누락·totals·groups·`final_results_integrity` 를 독립 확인하고 신규 trace 와 결합.
- Adapter: 승인 후보의 `final_success_contract`·`evaluate_adapter_final_success`(candidate_validator.py)로 검증(RR-32).

## 4. 실패·불확실 보존 (RDR1-N07 / ROOT-02)

- 결과 JSON 파싱 실패·잘림: 원시 파일을 수정하지 않고 그대로 보존, 매니페스트에 `parse_error`·`evidence_complete=false`·`collector_validation_status=FAIL_EVIDENCE_INCOMPLETE`·`re_execution_allowed=false`·`automatic_retry=false` 기록, 최종 종료코드 비-0 (RR-21, RR-44).
- 중첩 자식 timeout·spawn 오류·통신 오류: `EXECUTION_UNCERTAIN` 기록, 원본 명령 fallback 0, 최종 비-0 (RR-07, RR-08).
- 원본 비-0 종료코드(예: Mailbox 5)는 최종 종료코드로 보존.

## 5. 상태

- `ELR1-F07-G4`: **UNCONFIRMED** 유지. R1 은 정적 추적·합성 검증·계약 완성까지이며 실제 제품 readback 실측은 CONTROLLED RUN 대기.


---

## R2 추가 교정 (RDR2-N03, RDR2-N05, R2-D/R2-E) — readback 이후 실패 증거의 최종 일관성

- 동결 readback 경로(`_final_integrity()`·`artifact_readback`·재기록·재검증·exit 5)는 R1 그대로 무수정 실행한다.
- 그 뒤 래퍼의 수집·검증 계층에서 발생하는 실패가 증거 보존을 우회하지 않도록 보강했다.
  - JSON 문법 검증과 구조 검증(`validate_result_structure`)을 분리하고, 구조 오류 시 정상 집계·독립 재계산 경로를 실행하지 않으며 `FAIL_STRUCTURE_ERROR` 실패 매니페스트·영수증·원본 파일(바이트·SHA)을 보존한다.
  - 매니페스트는 잠정 기록(`PROVISIONAL_COLLECTOR_MANIFEST`)이고 최종 봉인 영수증(`*-collector-final-receipt.json`)이 최종 판정을 담는다. 성공 매니페스트 기록 이후 추가 출력·반환코드 충돌이 발견되면 영수증 `final_consistent=false`·`process_exit_code!=0` + conflict 기록, 상위 `verify_final_evidence()` 수락 거부.
  - `re_execution_allowed=false`, `automatic_retry=false` 유지.

R2 검증: RR-21 · RR-44 유지, RR-53~55 · RR-57 · RR-58 신규 PASS.

---

## R3 부록 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3`)

- R3-A 는 봉인 후 현재 디스크의 4(E2E)/2(Mailbox) 원시 출력 파일의 바이트·SHA-256 을 `manifest.outputs` 와 재대조하고(동일 크기 내용 변경 검출), manifest 기록 후 receipt 작성 전 재측정까지 수행한다.
- R3-B 는 E2E 원시 결과 문서의 `exit_code`==외부 관측 rc, `integrity.ok`==true, 원시 `integrity`==독립 재계산 `integrity` 를 `manifest_ok` 에 직접 결합한다(첫 results SHA 와 최종 results SHA 의 차이 정책은 유지).
- R3-C 는 Mailbox 최종 trace 파일의 4단계 구조·83건 counterexamples·summary 를 Z-04 행 detail 과 독립 대조한다.
