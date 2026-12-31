# 03 — R6-CE-01~08 실행 결과 및 R4·R5 재평가 (R2.4)

| 항목 | 값 |
|---|---|
| 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2.4` |
| 근거 회신 | Round 6 `reply-raw.txt` · 2,391줄 / 112,058 B · sha256 `1cebbb59dfea10802aadd657e1e24be9d0796894d7bcbad0a54164f7255ad558` |
| 실행 검사기 | `verify_r2_4_integrated.py` · sha256 `da109b2d3046f60fbc9d526c7ccb330769eadf308ca5d464b2b5f99a15746fca` |
| 실행 증거 | `evidence/r6-ce-01-08-state-evaluation.json` · `evidence/r6-ce-run.log` |
| 요약 | R6-CE 8/8 일치 · 정상 모델 수락 8/8 · 결함 모델(R2.3) 거부 8/8 · all_pass=true |

## 1. R6-CE-01~08 결과 표

| ID | 지적 | 입력·시나리오 | R2.4 정상 모델 | 결함 모델(R2.3) 음성 대조 |
|---|---|---|---|---|
| R6-CE-01 | C1R23-N01 | 정상 경로 CP-07 원소 `CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED = "false"` | `INVALID_TYPE` · `DISPATCH_ELIGIBLE=false` · 합성 EOL 0 · dispatch 0 | R2.3 `evaluate_dispatch_eligibility_r2_3`는 `bool("false")=true`로 승격해 자격 허용 |
| R6-CE-02 | C1R23-N02 | 정상 S04 최초성=true, ES04-03 verdict=FAIL, S08 실패 변형(run_attempt_mismatch) 요청 | 공통 CP-02에서 종료 · `CONSUMPTION_ELIGIBLE=false` · 합성 전이 CRR/소비/A1/EOL/dispatch 0/0/0/0/0 | R2.3 `consume_to_s07()`는 CP-01 후 CRR·소비·A1 1/1/1 생성 |
| R6-CE-03 | C1R23-N03 | HSA-P1 사전 지정 `CRQ-001`, 후속 소비 결합·A1 `CRQ-002` | CP-04 `REQUEST_IDENTITY_MISMATCH`로 정상 경로 거부 · 소비 0 · A1 0 · CRR 1 | R2.3 정상 경로는 같은 fixture를 10단계 통과 |
| R6-CE-04 | C1R23-N04 | Phase-1 공통 기록(CRR·CRO·소비 레코드) ABSENT_VERIFIED + 독립 A1 앵커 PRESENT | `CONSUMED_CONFIRMED_BY_ANCHOR` · `CONSUMPTION_EVIDENCE_CONFLICT=true` · BLOCKED · `REUSE_FORBIDDEN` (NOT_CONSUMED 금지) | R2.3 `derive_consumption_state`는 `NOT_CONSUMED` 반환 |
| R6-CE-05 | C1R23-N01 | 원소에 숫자 1·`"UNKNOWN"`·객체·배열·null·false + 13개 상태 입력 원소 × 잘못된 자료형 4종 전수 | `INVALID_TYPE`/`UNKNOWN`/`FALSE` 정확 분류 · 전부 거부 · 소비 자격식 `first_entry_confirmed="false"`·원소 1 거부 | R2.3은 `first_entry_confirmed="false"`를 `bool("false")=true`로 승격해 소비 허용 |
| R6-CE-06 | C1R23-N02 | 공통 CP-01~05 이후 S08 정상·실행 신원 불일치(DER-04_R2_2)·환경 재검증 실패로 분기 | 접두 5단계 해시·판정 동일 · 정상만 EOL·dispatch 1 · 실패 분기는 `CONSUMED_CONFIRMED` 보존 · 차단은 계산값 파생 | R2.3은 실패 전용 준비 함수로 공통 접두 없음 |
| R6-CE-07 | C1R23-N03 | CP-02 입력 핀·출력 핀·판정 근거 각각 누락(3변형) | `cp02_evidence_complete=false` · `all_pass=false` · `full_normal_reachability=false` | R2.3 게시 `connected-path-transition-log.json` CP-02 input/output 해시 null |
| R6-CE-08 | C1R23-N04 | Phase-1 과거 시작 시도 근거(두 번째 start authorization, seq 2) + 공통 기록 부재 | `UNKNOWN` · `PRIOR_ATTEMPT_EVIDENCE_CONFLICT` · `PRIOR_ATTEMPT_EVIDENCE_ABSENCE_MAY_BE_REPO_LOSS` · BLOCKED · `REUSE_FORBIDDEN` | R2.3은 `NOT_CONSUMED` + 과거 시도 qualifier만 부여 |

### R6-CE 시험 유형 구분

- `CONNECTED_END_TO_END_FAILURE_PATH`: R6-CE-01·02·03·06·07 (공통 CP-01~05를 실제 실행하는 연결 경로 증거)
- `STATE_EVALUATION`: R6-CE-04·05·08 (엄격 자격 평가·소비 상태 결정표 평가)
- `PRECONSUMED_FIXTURE_UNIT_TEST`: 사전 소비 상태를 직접 주입하는 단위시험 표기(연결 경로 통과 증거와 분리, F-04)

## 2. R4-CE-01~12 R2.4 재평가 (요약)

| ID | 대상 | R2.4 결과 |
|---|---|---|
| R4-CE-01 | S04 최초 진입 정상 진행 | 일치 · 정상 수락 · 결함 거부 |
| R4-CE-02 | 소비 확정 결합 포함 정상 진행, R2.2 기존 입력 차단 | 일치 · 정상 수락 · 결함 거부 |
| R4-CE-03 | A1 이전 복구 A2 유효 | 일치 · 정상 수락 · 결함 거부 |
| R4-CE-04 | 첫 dispatch A2 영수증 0 유효 | 일치 · 정상 수락 · 결함 거부 |
| R4-CE-05 | ES04 미생산 차단, 존재-only 양성 차단 | 일치 · 정상 수락 · 결함 거부 |
| R4-CE-06 | 소비 시도 이력 후 회귀 차단 — 소비 상태 `UNKNOWN`(PRIOR_ATTEMPT_EVIDENCE_CONFLICT, N04 의도 변경) | 일치 · 정상 수락 · 결함 거부 |
| R4-CE-07 | EOL 소실 의심 차단·소비 근거 보존(`CONSUMED_CONFIRMED_BY_ANCHOR`) | 일치 · 정상 수락 · 결함 거부 |
| R4-CE-08 | 동일 run_id의 다른 attempt 거부 | 일치 · 정상 수락 · 결함 거부 |
| R4-CE-09 | 불완전 레지스트리·최초성 미확인 차단 | 일치 · 정상 수락 · 결함 거부 |
| R4-CE-10 | S08 필수 원소 제거 변조 거부 | 일치 · 정상 수락 · 결함 거부 |
| R4-CE-11 | 동일 앵커 재열람과 교차 원장 구분 | 일치 · 정상 수락 · 결함 거부 |
| R4-CE-12 | S04-G1 역전 거부 | 일치 · 정상 수락 · 결함 거부 |

합계: 12/12 일치 · 정상 모델 수락 12/12 · 결함 모델 거부 12/12 (`evidence/r4-ce-01-12-state-evaluation-r2-4.json`).

## 3. R5-CE-01~10 R2.4 재평가 (요약)

| ID | 대상 | R2.4 결과 |
|---|---|---|
| R5-CE-01 | 필수 효과값 미입력·형식 오류의 UNKNOWN 차단 | 일치 · 정상 수락 · 결함 거부 |
| R5-CE-02 | 복구 상태·필수 문맥 누락 차단 | 일치 · 정상 수락 · 결함 거부 |
| R5-CE-03 | A1만 존재하는 미소비 입력의 dispatch 거부 | 일치 · 정상 수락 · 결함 거부 |
| R5-CE-04 | ES04 생산과 검증 성공 분리 | 일치 · 정상 수락 · 결함 거부 |
| R5-CE-05 | S04→S09 연결 정상 경로 완주(R2.4 공통 접두·요청 사슬) | 일치 · 정상 수락 · 결함 거부 |
| R5-CE-06 | 소비 확정 후 S08 실패 3변형 소비 보존(공통 접두 경유) | 일치 · 정상 수락 · 결함 거부 |
| R5-CE-07 | 기존 잘못된 PRE_FINAL 순번 거부 | 일치 · 정상 수락 · 결함 거부 |
| R5-CE-08 | RESULT_CAPTURED 상태 거부 | 일치 · 정상 수락 · 결함 거부 |
| R5-CE-09 | 지정 종결 범위 영수증 누락·중복·후보 불일치 거부 | 일치 · 정상 수락 · 결함 거부 |
| R5-CE-10 | 교차 원장 재열람 거부 | 일치 · 정상 수락 · 결함 거부 |

합계: 10/10 일치 · 정상 모델 수락 10/10 · 결함 모델 거부 10/10 (`evidence/r5-ce-01-10-state-evaluation-r2-4.json`).

## 4. 회귀·진리표

- R2.3 검사기 재실행(임시 사본): 73/73 PASS · 음성 대조 5/5 · gate PASS (`evidence/r2-3-regression-run.json`)
- R2.2 검사기 재실행(임시 사본): 53/53 PASS · 음성 대조 9/9 · gate PASS (`evidence/r2-2-regression-run.json`)
- R2.1 검사기 재실행(임시 사본): 48/48 PASS · 음성 대조 9/9 · gate PASS (`evidence/r2-1-regression-run.json`)
- 상태 진리표 29행(S04 14 + S08 15) 29/29 일치 (`evidence/entry-state-truth-table-r2-4.json`)
