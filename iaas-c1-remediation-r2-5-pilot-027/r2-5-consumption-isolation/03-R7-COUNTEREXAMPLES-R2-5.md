# 03-R7-COUNTEREXAMPLES-R2-5 — Round 7 폐쇄형 반례 R7-CE-01~07 실행 결과

- work unit: `IAAS-C1-REMEDIATION-DESIGN-01-R2.5`
- Case: `IAAS-C1-REMEDIATION-DESIGN-PILOT-026` / Round 7
- 실행 증거: `evidence/r7-ce-01-07-state-evaluation.json`, `evidence/r7-ce-run.log` (모두 `--output-root` 아래)
- 기록 원칙: 각 반례는 정상 모델 수락(`match`)과 과거 결함 모델 대조(`defect_model_rejected`)를 함께 기록한다. 값은 실행 시 계산하며 소스에 상수로 넣지 않는다.

| ID | 대상 지적 | 입력 | 필수 기대 결과 | R2.5 실행 결과 | 판정 |
|---|---|---|---|---|---|
| R7-CE-01 | `C1R24-N01` | HSA-P1 `CRQ-001`, CP-04 소비 결합 `CRQ-001` 정상, CP-05 A1 결합 요청만 `CRQ-002` | 종료 CP-05·`REQUEST_IDENTITY_MISMATCH`·crr 1·소비 1 **보존**·A1 0·EOL 0·dispatch 0·소비 상태 `CONSUMED_CONFIRMED`·`consumption_preserved=true`·`REUSE_FORBIDDEN`·미소비 반환 금지 | CP-05 종료, 전이 1/1/0/0/0, `consumption_outcome=CONSUMED_CONFIRMED_ANCHOR_NOT_FIXED`, `consumption_state=CONSUMED_CONFIRMED`(공통 결정표 `CONSUMPTION_RECORDS_PRESENT`), qualifier `ANCHOR_NOT_FIXED_AFTER_CONSUMPTION`·`BLOCKED_CONSUMPTION_PRESERVED`·`APPROVAL_REUSE_FORBIDDEN`, blocked=true, auto 0/0 | PASS |
| R7-CE-02 | `C1R24-N02` | 별도 최종 출력 경로 지정 후 격리 사본(패키지 임시 사본, evidence 제외)에서 `--output-root <외부 임시 루트>`로 전체 재실행 | 모든 신규 결과가 출력 루트에만 기록·동결 입력 변경 0·사본 패키지 생성/변경 0 | 재현 역할 실행 rc=0, 69/69, gate PASS. 사본 패키지 신규/변경/누락 0, 사본에 `evidence/` 미생성, 동결 입력 7루트 다이제스트 동일, 자식 쓰기 감사 허용 밖 0, 자식 출력 루트에 기대 증거 전건 존재 | PASS |
| R7-CE-03 | `C1R24-N05` | 합성 관리 범위(루트 2개·파일 3개, `scopeA/sub`·`scopeB/sub`)에 관리 범위 내 신규 파일 `scopeA/sub/added-extra.json` 1개 추가 + 관리 범위 밖 `outside/sub/ignored.json` 추가 + 측정 범위 미정의 호출 | 추가 1 검출(또는 미측정 상태 명시)·0 고정 금지 | 기준선 `0/0/0`, 추가 후 `added=1`, `added_paths=["scopeA/sub/added-extra.json"]`, 범위 밖 파일 추가 후에도 `added=1`(경계 밖 미계수), 측정 범위 `None` → `added=null`, `added_status=NOT_MEASURED`, `changed_missing_added=0/0/NOT_MEASURED` | PASS |
| R7-CE-04 | `C1R24-N03` | 정상·실행 신원 불일치·환경 재검증 실패 3분기 | 각 분기 공통 CP-01~05 호출 1회·동일 CP-05 상태 인계·blocked는 계산 파생 | 분기별 접두 호출 1/1/1, 정상 후속 접두 호출 0(`HANDED_OFF_FROM_BRANCH_PREFIX`), `cp06_input_state_pin == cp05_output_state_pin` 및 3분기 `cp05_output_state_pin` 동일, `blocked_derived_from`가 `COMPUTED_NORMAL_PATH`/`COMPUTED_S08_ENTRY_STATE`/`COMPUTED_DISPATCH_ELIGIBILITY`, 정상 경로 단독 실행 접두 호출 1 | PASS |
| R7-CE-05 | `C1R24-N04` | 대조 입력: R2.3 fixture의 `state_s04_entry_initial.effects.crr_present=true`(최초 진입 실패)로 R2.3 `consume_to_s07` 실제 호출 | `defect_model_rejected=true` 고정 금지·음성 대조 실패 | 대조 입력에서 구형 함수가 CP-01에서 종료(전이 0/0/0/0/0), 같은 판정 함수가 `NOT_REPRODUCED`·`defect_model_rejected=false` 반환. 같은 함수가 R6-CE-06 실제 결함(전이 1/1/1/0/0·CP-02 부재)에는 `DEFECT_REPRODUCED`·true 반환 | PASS |
| R7-CE-06 | `C1R24-N02` | `--output-root`를 R2.4/R2.4 evidence/R2.3/R2.2/R2.1/R2A/R2B/R2C/downloads(상위)/패키지 디렉터리로 지정 | 실행 전 거부 또는 완전한 별도 임시 사본 격리 | 10개 대상 전부 exit 2, `OUTPUT_ROOT_REJECTED …`, 대상 전·후 스냅샷 동일(쓰기 0) | PASS |
| R7-CE-07 | `C1R24-N01`·`C1R24-N03` | CP-01/02/03 이전 실패·CP-04 결합 실패·CP-05 A1 실패·CP-06 신원 불일치·CP-07 재검증 실패·정상 dispatch 8행 | 부작용 경계에 맞는 소비 상태·소비 보존·차단 | 8/8행 일치. CP-04 1/0/0(crr만)·`UNKNOWN`; CP-05 1/1/0·`CONSUMED_CONFIRMED`·보존 true·blocked; CP-06/07 1/1/1/0/0·보존 true·blocked; 정상 1/1/1/1/1·blocked false. 폐쇄 조건(approval_consumed=1인데 미소비 의미 상태 반환 경로 없음) 위반 0 | PASS |

## 부작용 경계 진리표 (Round 7 §18.1, R2.5 계약 `failure_state_truth_table` 8행과 실행 결과 대조)

| 지점 | CRR | 소비 | A1 | EOL | Dispatch | consumption_outcome | consumption_state | 보존 | blocked |
|---|---:|---:|---:|---:|---:|---|---|---|---|
| CP-01 최초성/실행 신원 실패 | 0 | 0 | 0 | 0 | 0 | BEFORE_CONSUMPTION | NOT_APPLICABLE_BEFORE_CONSUMPTION | false | true |
| CP-02 권한·자격 실패 | 0 | 0 | 0 | 0 | 0 | BEFORE_CONSUMPTION | NOT_APPLICABLE_BEFORE_CONSUMPTION | false | true |
| CP-03 요청 신원 누락 | 0 | 0 | 0 | 0 | 0 | BEFORE_CONSUMPTION | NOT_APPLICABLE_BEFORE_CONSUMPTION | false | true |
| CP-04 결합 불일치 | 1 | 0 | 0 | 0 | 0 | CRR_CREATED_CONSUMPTION_NOT_CONFIRMED | UNKNOWN (PARTIAL_CONSUMPTION_EVIDENCE) | false | true |
| CP-05 A1 불일치 | 1 | 1 | 0 | 0 | 0 | CONSUMED_CONFIRMED_ANCHOR_NOT_FIXED | CONSUMED_CONFIRMED | **true** | true |
| CP-06 신원 불일치 | 1 | 1 | 1 | 0 | 0 | CONSUMED_CONFIRMED_ANCHOR_FIXED | CONSUMED_CONFIRMED | true | true |
| CP-07 환경 실패 | 1 | 1 | 1 | 0 | 0 | CONSUMED_CONFIRMED_ANCHOR_FIXED | CONSUMED_CONFIRMED | true | true |
| 정상 최초 dispatch | 1 | 1 | 1 | 1 | 1 | CONSUMED_CONFIRMED_ANCHOR_FIXED | CONSUMED_CONFIRMED | true | false |

위 수량은 모두 합성 전이 횟수이며 실제 외부 부작용은 전 행 0이다. 과거 실행 이력의 소비 상태는 별도 독립 증거 결정표(R2.4 공통 소비 상태 결정표 7행)로 판정하며, 신규 시도 전이가 0이라는 이유만으로 과거 승인을 미소비로 판정하지 않는다.

## 정적 확인된 R2.4 결함 서명 (동결 원문, 수정 없음)

- `C1R24-N01`: R2.4 `run_connected_failure_branch`가 접두 실패 시 `terminated_at`과 무관하게 `out["consumption_state"] = "NOT_APPLICABLE_BEFORE_CONSUMPTION"`을 반환했고, CP-05 실패 지점(`res["terminated_at"] = "CP-05"`)이 존재했다.
- `C1R24-N02`: R2.4는 `--output-root` 인자가 없고 `--out` 기본값이 `HERE/evidence/verification-result.json`이며 `os.path.join(HERE, "evidence", …)` 쓰기가 다수 존재했다.
- `C1R24-N03`: R2.4 `s08_normal` 분기에 `out["s08"] = run_connected_normal_path_r2_4(ctx)` 재호출과 `out["blocked"] = False` 고정이 존재했다.
- `C1R24-N04`: R2.4 R6-CE-06의 `defect_model_rejected`가 `True` 리터럴이었다(R2.5 소스 정적 감사 L-04가 동일 리터럴 부재를 확인).
- `C1R24-N05`: R2.4 A-03의 `changed_missing_added`가 `"%d/%d/%d" % (bad, miss, 0)` 리터럴이었다.
