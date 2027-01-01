# IAAS-FV-PILOT-01 R2.6 격리 실증 보고서

- **작업 단위**: `IAAS-FV-PILOT-01` — 자동 반례 탐색·정형 검증·변이 테스트 실효성 비교 실증
- **기준선**: `IAAS C1 R2.6` (`Pilot-028`, 커밋 `409b10b1caedf75c0f6ace8aa94812b974f96b96`)
- **제안서**: Astra `IAAS Handover v14.20` — `IAAS-FV-PILOT-01-PROPOSAL-v14.20/reply-raw.txt` (sha256 `aa0fe008…183870`)
- **사용자 승인**: `#181969` — R2.6 기준선으로 격리 실증 착수(Hypothesis + Z3 + 변이 테스트, CrossHair/Ruff/mypy 가능분 포함)
- **성격**: R2.6 Round 9 검토와 무관한 **독립 병렬 실험**. 실제 동결 원본 무수정·무실행, 합성 모델만 사용. 외부 저장소 게시 없음.
- **경계**: `approval_issued=false`, `PRE_A: NOT_RUN`, `HK_D7: NOT_ISSUED`, `real_663: NOT_RUN`, `d03_mixed=false`, `frozen_originals_modified=false`

---

## 0. 한 줄 요약

R2.6 계약에서 파생한 대표 결함 유형 10종(`FV-01~FV-10`)의 **정상/결함 합성 모델 쌍**에 대해 5개 시험군을 돌린 결과, **A(기존 사례 단위 테스트) · B(Hypothesis) · C(Z3) · E(icontract+CrossHair) 모두 결함 모델 10/10을 검출하고 정상 모델 오탐 0**이었다. 다만 도구마다 성격이 달랐다.

- **B(Hypothesis)** 는 스스로 반례를 찾고 축소하지만, 무작위 표본이라 **희귀한 조합**(FV-03의 세 원소 모두 TRUE 등)을 놓칠 수 있었다(변이 40개 중 1개 미검출).
- **C(Z3)** 는 도메인 전체에 대한 **증명(정상 UNSAT)·반례 모델**을 1.6초에 냈고, 반례 모델을 실제 파이썬 구현으로 재현(replay)해 10/10 확인했다. 대신 손으로 쓴 부호화의 충실성을 표본 788건으로 검증하는 절차가 필요했다.
- **D(변이 테스트)** 는 연산자 16종·변이체 42개(동등 변이 2개 식별)에서 **A 40/40(100%), B 39/40(97.5%), B+C 40/40(100%)** 였고, 초기 실행에서 **A·B·오라클 모두가 놓친 변이 1건(M031)** 을 통해 명세 공백을 찾아내 보강하게 했다.
- **E** 는 CrossHair가 실제 파이썬 코드를 직접 분석해 결함 10/10을 찾았고(정상 오류 0, 정상 10개 중 9개 "Confirmed over all paths", FV-08 정상은 문자열 제약으로 미확정 1 — PASS로 승격하지 않음), Ruff/mypy 사본 스캔은 기존 R2.6 코드의 **치명 결함 없이 스타일·타입주석 부채만** 수치화했다.
- **F(Lean 4 / Nagini)** 는 미설치·`NOT_RUN`이며, 장기 증명 가치 후보만 정리했다.

---

## 1. 실험 대상 모델 (FV-01~FV-10)

구현 `fv_models.py`(순수 함수, 파일·네트워크 무접근)와 검증 규칙 `fv_spec.py`(계약 문구에서 독립적으로 작성, 구현 헬퍼 미재사용)를 분리했다. 각 항목은 **정상 모델**과 **R2.1~R2.6 기간 실제 감사에서 나온 결함 유형을 재현한 결함 모델**의 쌍이다.

| ID | 검증 대상 | 정상 모델 규칙(요약) | 결함 모델(재현한 실제 결함 유형) | R2.6 근거 |
|---|---|---|---|---|
| FV-01 | 이미 소비한 승인 재사용 금지 | 이미 소비된 승인은 `REJECTED_ALREADY_CONSUMED`·상태 불변 | 소비 여부 검사 누락 → 재소비 시 `CONSUMED` | R2.5 소비 상태 계약, R2.6 N04 |
| FV-02 | 소비 이후 A1 실패 시 소비 보존 | CP-04 통과 후 CP-05 실패 시 `approval_consumed=True` 유지 | CP-05 실패 시 소비 상태를 `False`로 초기화 | R2.5 post-consumption 표 row5 |
| FV-03 | `UNKNOWN`의 정상 상태 자동 승격 금지 | 정확한 JSON `true`만 TRUE, 나머지는 FALSE/UNKNOWN/MISSING/INVALID_TYPE | `bool()` 진리값 변환으로 `"UNKNOWN"`·`1`·`[True]` 등 승격 | R2.4 N01 strict-eligibility-atom |
| FV-04 | 승인 없는 Dispatch 금지 | `approval_present` 포함 4원소 모두 `is True`일 때만 dispatch | 자격식에서 `approval_present` 원소 누락 | R2.4/R2.6 공통 접두·dispatch 자격식 |
| FV-05 | Dispatch 2회 이상 금지 | `dispatch_count==0` & 자격 충족일 때만 1회 | 기존 dispatch 횟수 검사 누락 → 2회 이상 발생 | R2.5 dispatch 단일성 |
| FV-06 | 공통 접두(CP-01~05) 중복 실행 금지 | 이미 실행한 접두는 `ALREADY_EXECUTED`·전이 0 | 분기당 1회 실행 가드 누락 → 전이 반복 합성 | R2.5 branch-parity |
| FV-07 | 열거 실패 시 `MEASURED`/`added=0` 확정 금지 | 열거 오류 있으면 `INCOMPLETE`·`added=null`·FAIL | 오류 무시하고 `MEASURED`·수치로 승격 | R2.6 N03 enumeration-completeness |
| FV-08 | 출력 루트와 보호/동결 루트 중첩 금지 | 경로 구성요소 비교, SAME/INSIDE/ANCESTOR 전부 거부 | 문자열 접두 비교(`보호+"/"`) → `"/"` 조상 누락 | R2.6 N01 common path policy |
| FV-09 | 관측하지 않은 값의 성공 처리 금지 | 필수 필드 미관측 → `NOT_APPLICABLE`/`null`, `legacy_callable=False` → `NOT_VERIFIED` | 미관측 필드를 일치 기본값으로 채워 `DEFECT_REPRODUCED=true` | R2.6 N04 judge_defect_model_rejection |
| FV-10 | 결함 모델 결과 고정값 탐지 | 제출 레코드를 판정표·관측에서 파생, `blocked`도 계산값 | `defect_model_rejected=true`·`blocked=false` 고정값 직접 대입 | R2.6 N04 레코드 파생 규칙 |

유한 도메인(전수 오라클·Z3 입력 우주) 크기: FV-01 12, FV-02 4, FV-03 1,728, FV-04 1,296, FV-05 10, FV-06 48, FV-07 512, FV-08 361(정규 15경로×정규 15경로 + 비정규 4종), FV-09 1,024, FV-10 20 — 합계 5,015 입력(전수 검사 1회 약 0.1초).

---

## 2. 시험군 구성

| 시험군 | 파일 | 내용 |
|---|---|---|
| **A** 기존 단위 테스트 | `test_baseline_unit.py` | 손으로 쓴 입출력 사례 51개(대상별 4~8개). `FV_IMPL=normal/defect` 로 같은 사례를 양쪽 모델에 적용 |
| **B** Hypothesis | `test_hypothesis.py` | 속성 시험 10종(독립 명세 `fv_spec` 위반 없음) + 상태 전이 `RuleBasedStateMachine` 4종(FV-01 원장, FV-02 소비 후 보존, FV-05 dispatch 예산, FV-06 접두 1회). `max_examples=200`, `stateful_step_count=30`, `derandomize=True`, `database=None` |
| **C** Z3Py | `verify_z3.py` | 대상별 구현 의미(정상/결함)를 Z3 식으로 부호화 + 명세 위반식. 정상 → UNSAT, 결함 → SAT·모델 추출 → 콘크리트 파이썬 입력으로 복원해 실제 결함 모델·명세로 재현(replay). 부호화 충실성 표본 대조 포함 |
| **D** 변이 테스트 | `run_mutations.py` | 정상 모델 소스에 AST 변이 연산자 16종을 1개씩 주입 → 변이체 42개. 검출기 A(단위 테스트) vs B(Hypothesis) vs **ORACLE**(Z3와 같은 명세를 유한 도메인 전체에 코드 직접 적용). 유한 도메인 행동 동일 변이는 "동등 변이"로 분리 |
| **E** icontract + CrossHair + 정적 | `fv_contracts.py`, `run_crosshair_icontract.py` | icontract `ensure` 런타임 계약(정상/결함 10쌍), CrossHair `check`(원시 타입 래퍼 정상 10 + 결함 10), R2.6 검사기 **격리 사본**에 Ruff·mypy 1회 |
| **F** Lean 4 / Nagini | — | 미설치·`NOT_RUN` (사유 §7) |

**주의(정직한 구분)**: D의 "B+C"에서 **C는 Z3 자체가 아니라 같은 명세의 유한 도메인 전수 오라클**이다. Z3는 별도 부호화 모델을 검증하므로 변이된 파이썬 소스에 직접 적용되지 않는다. Z3의 검출력은 §3의 C 결과와 §4의 변이 결과에서 구분해 읽어야 한다.

---

## 3. 결과 요약표

### 3.1 검출·오탐·미판정

| 시험군 | 결함 모델 검출 | 정상 모델 오탐 | 미판정/타임아웃 | 반례·증거 수 | 재현성 |
|---|---|---|---|---|---|
| **A** 사례 단위 테스트 | **10/10** (실패 테스트 25건) | 0 (51/51 PASS) | 0 / 0 | 실패 사례 25건 | 결정적(무작위성 없음) |
| **B** Hypothesis | **10/10** (속성 10 + 상태기계 4 전부 실패) | 0 (14/14 PASS) | 0 / 0 | 축소 반례 14건 | 시드 고정 재실행 **동일**(대상·메시지) |
| **C** Z3Py | **10/10** SAT·반례 모델 → **재현 확인 10/10** | 0 (정상 10/10 UNSAT 증명) | 0 / 0 | 반례 모델 10개 + 부호화 충실성 표본 788건(불일치 0) | 별도 프로세스 2회 **완전 동일** |
| **E-icontract** | **10/10** (계약 위반 입력 존재) | 0 (정상 계약 위반 0) | 0 / 0 | 위반 입력 다수(유한 도메인 전수) | 결정적 |
| **E-CrossHair** | **10/10** 반례 호출 검출 | 0 오류 (정상 9/10 "Confirmed over all paths") | **1** (FV-08 정상 미확정 — PASS 승격 안 함) | 반례 호출 10개 | 동일 실행 재현(수치는 회차별 53~67초) |
| **F** Lean 4 / Nagini | NOT_RUN | NOT_RUN | NOT_RUN | — | — |

### 3.2 자원 사용량 (실측)

| 시험군 | 실행 시간(초) | CPU 시간(초) | 최대 RSS(MB) |
|---|---|---|---|
| A | 0.93 (normal+defect) | 0.50 | 36.9 |
| B | 4.01 (normal+defect) | 4.82 | 55.7 |
| C | 1.69 (1회) | 2.77 (2회 합) | 68.5 |
| D | 138.23 | 111.30 | 56.5 |
| E | 55.00 (icontract 0.12 + CrossHair 53.6 + Ruff/mypy 약 1.3) | 54.29 | 118.5 |
| 동결 스냅샷(전/후) | 39.3 + 4.3 | — | — |
| **오케스트레이션 1회 총계** | **204.8초** (캐시 냉 시 219.5초) | — | — |

- **디스크**: 격리 venv **220.08 MB**(hypothesis·z3-solver·pytest·ruff·mypy·icontract·crosshair-tool·psutil 포함), 결과 패키지 **0.33 MB**, 그 외 실행 임시 파일은 lab 디렉터리에서 정리. `/workspace` 여유 219 GB(사용 전).
- **추가 코드**: 16개 파일 **5,378줄** — `verify_z3.py` 1,051 · `run_measure.py` 698 · `fv_models.py` 643 · `run_mutations.py` 542 · `test_baseline_unit.py` 468 · `fv_spec.py` 348 · `run_crosshair_icontract.py` 338 · `fv_inputs.py` 325 · `fv_contracts.py` 251 · `test_hypothesis.py` 230 · `tools/finalize.py` 144 · `tools/frozen_snapshot.py` 139 · `tools/check_sensitive.py` 80 · `tools/compare_metrics.py` 73 · `verify_all.sh` 31 · `fv_runtime.py` 17.
- **외부 접속**: 패키지 설치(pip, PyPI) 시에만. 검증 실행 중 외부 API·네트워크 호출 없음.

### 3.3 FV-01~10 × 시험군 매트릭스 (결함 검출 / 정상 오탐)

| 대상 | A | B | C(Z3) | E-icontract | E-CrossHair | 정상 오탐(A~E) |
|---|---|---|---|---|---|---|
| FV-01 | 검출 | 검출 | 검출·재현 | 검출 | 검출 | 0 |
| FV-02 | 검출 | 검출 | 검출·재현 | 검출 | 검출 | 0 |
| FV-03 | 검출 | 검출 | 검출·재현 | 검출 | 검출 | 0 |
| FV-04 | 검출 | 검출 | 검출·재현 | 검출 | 검출 | 0 |
| FV-05 | 검출 | 검출 | 검출·재현 | 검출 | 검출 | 0 |
| FV-06 | 검출 | 검출 | 검출·재현 | 검출 | 검출 | 0 |
| FV-07 | 검출 | 검출 | 검출·재현 | 검출 | 검출 | 0 |
| FV-08 | 검출 | 검출 | 검출·재현* | 검출 | 검출(정상은 미확정) | 0 |
| FV-09 | 검출 | 검출 | 검출·재현 | 검출 | 검출 | 0 |
| FV-10 | 검출 | 검출 | 검출·재현 | 검출 | 검출 | 0 |

\* C의 FV-08 부호화 도메인은 정규 경로 벡터(구성요소 0~3개, 토큰 a/b)다. 비정규 문자열(중복/후행 슬래시)은 B와 유한 오라클·A가 담당한다(부호화 도메인 한계는 §7에 명시).

### 3.4 Z3 반례 예시 (SAT 모델 → 실제 파이썬 재현 확인)

| 대상 | Z3가 찾은 반례 입력(요지) | 재현된 위반 |
|---|---|---|
| FV-01 | 맵에 `B`만 있고 `B`가 이미 소비된 상태에서 `B` 재소비 | 이미 소비한 승인 재사용 `CONSUMED` |
| FV-02 | `cp04_binding_ok=True, cp05_a1_ok=False` | `approval_consumed=False` (보존 실패) |
| FV-03 | `first_entry_confirmed="false"` (문자열) | 문자열이 `eligible=True`로 승격 |
| FV-04 | `approval_present=False`, 나머지 True | 승인 없이 `dispatched=True` |
| FV-05 | `dispatch_count=1, eligible=True` | `dispatch_count=2` |
| FV-06 | `prior_invocations=1` | 접두 재실행(`executed=True`) |
| FV-07 | `enumeration_failures` 존재 | `MEASURED`로 승격 |
| FV-08 | `candidate="/", protected="/a"` | `DISJOINT`·`ACCEPTED` (같은 입력을 B는 `/` vs `/a`로, CrossHair는 `'/'` vs `'/\x01'`로 찾음) |
| FV-09 | 관측 필드 다수 `null` | `DEFECT_REPRODUCED`·`true` |
| FV-10 | `judge_key=NEW_PATH_NOT_BLOCKED`, all_pass·eligible True | 고정 `DEFECT_REPRODUCED`·`true` |

Z3 정상 모델은 10개 모두 UNSAT(위반 경로 없음 증명), 결함 모델은 10개 모두 SAT였으며 두 실행(별도 프로세스) 결과가 완전히 동일했다. 부호화 충실성 대조: 유한 도메인 표본 **788건**(394 입력 × 정상/결함)에서 Z3 부호화 출력과 파이썬 구현 출력 불일치 **0** — 즉 "Z3가 증명/반례한 모델이 실제 파이썬 구현과 같은 의미"라는 다리(bridge)를 표본으로 확인했다.

---

## 4. D 변이 테스트 상세

- 후보 변이 222개에서 연산자당 최대 3개(서로 다른 대상 우선)·중복 소스 제거로 **변이체 42개**를 결정적으로 선별. **16개 연산자**가 주입됨(`ROR_EQ_NEQ`, `ROR_NEQ_EQ`, `ROR_LT_LE`, `ROR_GE_LT`, `ROR_IN_NOTIN`, `ROR_IS_TRUE_FALSE`, `ROR_ISNOT_TRUE`, `LCR_AND_OR`, `LCR_NOT_REMOVE`, `CONST_TRUE_FALSE`, `CONST_FALSE_TRUE`, `ASR_ADD_SUB`, `RVR_RETURN_CONST`, `SIR_DELETE_ASSIGN`, `BCR_IF_TRUE`, `BCR_IF_FALSE`; `ROR_GT_GE`는 적용 사이트 0).
- 표본 분포: FV-01 4 · FV-02 8 · FV-03 8 · FV-04 4 · FV-05 4 · FV-06 5 · FV-07 2 · FV-08 3 · FV-09 2 (FV-10은 표본 미포함 — 9개 대상 함수 분포).
- **동등 변이 2개**(M006·M007: `path_relation`의 `len(cand) < len(prot)` → `<=`, `len(prot) < len(cand)` → `<=`) — 동일 길이는 앞선 `cand == prot` 분기에서 이미 처리되므로 유한 도메인 행동 동일 → 킬률 계산에서 제외.
- **비동등 변이 40개** 결과:

| 검출기 | 킬 수 | 킬률 | 비고 |
|---|---|---|---|
| A 기존 단위 테스트 | 40 / 40 | 100.0% | 초기 실행에서는 39/40 (M031 생존) |
| B Hypothesis | 39 / 40 | 97.5% | M025 미검출 |
| **B + ORACLE(C 동치)** | **40 / 40** | **100.0%** | 생존 0 |

- **초기 실행에서 발견한 명세 공백(M031)** — `RVR_RETURN_CONST`: FV-02 CP-04 실패 분기의 `a1_fixed: False` → `True`. 첫 실행에서 A·B·오라클 **모두 생존**했다. 원인은 구현 오류가 아니라 **명세가 그 필드를 검사하지 않았던 것**(R2.6 계약 표 row4: CP-04 종료 시 `a1=0`). 조치: `fv_spec._v02`에 "CP-04 실패 시 `a1_fixed`는 False" 불변식 추가 + `test_baseline_unit.py`에 단언 추가 → 재실행에서 A·B·오라클 모두 검출. **변이 테스트가 검사기 자체의 구멍을 드러낸 사례.**
- **B 단독 미검출(M025)** — `CONST_TRUE_FALSE` in `fv03_eligibility_normal`(`atoms[key] is True` → `is False`). FV-03 입력 우주는 값 클래스 12종^3이라 "세 원소 모두 TRUE"인 희귀 조합이 균등 무작위 표본 200회에서 나오지 않았다(오라클·A는 결정적으로 검출). **Hypothesis는 방향(exists)은 강하지만 희귀 조합은 구조적 보완(전수/경계 생성)이 필요**하다는 실측 근거.

---

## 5. E: icontract · CrossHair · 정적 스캔(사본, 원본 무접촉)

### 5.1 icontract 런타임 계약
- 독립 명세를 `@icontract.ensure`로 부착해 유한 도메인 전체 실행: 정상 **위반 0**, 결함 **10/10 대상 위반 입력 존재**, 총 0.12초.
- 오버헤드: 작은 함수 1회 호출 기준 약 10~100배(예: FV-01 14배, FV-03 117배)이나 절대 시간이 0.12초라 실무 부담은 작음(도메인 전수 실행 기준).

### 5.2 CrossHair (기호 실행, 실제 파이썬 코드 직접 분석)
- `crosshair check fv_contracts.py --per_condition_timeout 15 --report_all` → **53~67초**, 종료코드 1(반례 있음).
- 결함 래퍼 **10/10 반례 호출 검출**: `fv01_defect(1, False, True, False, True)`, `fv02_defect(True, False)`, `fv03_defect(11, 11, 11)`, `fv04_defect(5, 0, 0, 0)`, `fv05_defect(1, True)`, `fv06_defect(1, False, False, False, False)`, `fv07_defect(False, False, False, False, True, False)`, `fv08_defect('/', '/\x01')`, `fv09_defect(2, 1, 3, 0, 0)`, `fv10_defect(3, False, False)`.
- 정상 래퍼: **오류 0**, 9/10 `Confirmed over all paths`(모든 경로에서 계약 참). **FV-08 정상만 미확정**(문자열 제약을 끝까지 탐색하지 못함) — 오류 아님도 아니고 확인도 아니므로 **미판정 1로 집계, PASS로 승격하지 않음**.
- 도메인 전제 관련 관찰: FV-08 래퍼에 "절대 경로이며 `.` 구성요소 없음" 사전조건을 붙이기 전에는 CrossHair가 `fv08_normal('.', '')`에서 반례를 보고했다. 이는 모델(`_path_components`: `.`을 구성요소로 봄)과 명세(`PurePosixPath`: `.`을 소거)의 **비정규 경로 처리 차이**가 드러난 것으로, 실제 경로 정책 도메인(절대·정규 경로)을 사전조건으로 명시하자 정상 오류가 사라졌다. "도구가 암묵적 도메인 가정을 드러낸다"는 사례로 기록한다.

### 5.3 Ruff + mypy — R2.6 통합 검사기 격리 사본 스캔
원본 `verify_r2_6_integrated.py`(sha256 `bed3d8d5…b60f00`)는 읽지 않고 격리 임시 사본만 분석, 실행 전후 원본 sha 동일 확인. 상세는 `ruff_mypy_r26_copy_summary.txt`.

| 도구 | 설정 | 결과 | 시간 |
|---|---|---|---|
| Ruff 0.17.8 | `--isolated --select E4,E7,E9,F` | **22건** — E402 15(모듈 중간 import), E702 3(세미콜론 다중문), F841 2(미사용 변수), E741 2(혼동 변수명 `l`) | 0.38초 |
| Ruff 0.17.8 | 환경 기본 설정(no `--select`) | **121건** — UP031 59, RUF015 18, SIM115 15, PLW1510 5, BLE001 3, C414 3, I001 2, C401 2, SIM102 2, PERF101 2, RUF059 2, F841 2 등 | 0.03초 |
| mypy 2.5.0 | `--ignore-missing-imports` | **7건** — `var-annotated` 6(컨테이너 변수 타입 주석 없음: `SYNTHETIC_PROTECTED_ROOTS` L115, `ALLOWED_TMP_ROOTS` L118, `ISOLATED_OUT_ROOT_HELD` L119, `ISO_TMP_DIRS` L931, `ORIG` L958, `RESULTS` L3461), `misc` 1(L4958 예외 블록 밖 변수 `e` 대입) | 1초 내 |

- 문법·정의되지 않은 이름·import 오류(F821/F401 등)는 **0건** — 기존 R2.6 코드의 기본 건전성은 정적으로 확인됨. 남은 것은 스타일·타입주석 부채이며, **즉시 효용은 "회귀 방지 게이트"**(CI에서 새 코드가 F/E 오류를 넣지 않도록) 쪽이 크다.

---

## 6. 공통 지표 요약 (`metrics.json`)

| 지표 | 값 |
|---|---|
| 결함 검출 수 | A 10/10 · B 10/10 · C 10/10(재현 10/10) · E-icontract 10/10 · E-CrossHair 10/10 |
| 신규 반례·증거 수 | B 축소 반례 14건(속성 10 + 상태기계 4) · C 반례 모델 10개 · CrossHair 반례 호출 10개 · A 실패 사례 25건 |
| 정상 모델 오탐 | A 0 · B 0 · C 0 · icontract 0 · CrossHair 0 |
| 미판정 / 타임아웃 | CrossHair 정상 FV-08 미확정 1건(그 외 0 / 0) |
| 반례 재현성 | B 시드 고정 재실행 동일 · C 프로세스 2회 완전 동일 · A/icontract 결정적 |
| 동결 원본 변경 | **0건** — 905/905 엔트리(44,750,230 B) 해시 일치, 관리 39루트 추가 0, 기존 59개 IAAS 루트 매니페스트 전부 동일, `__pycache__` 0, 신규 루트 = 본 결과 패키지 1개 |
| 민감정보 스캔 | `PASS_0_HITS` (`results/sensitive_scan.json`) |
| 비용 | 유료 서비스 0, 신규 비용 0, 외부 쓰기 0(승인 외) |
| R2.6 원본 실행·수정 | 없음(사본 스캔만) |

---

## 7. 채택 제안표 (Astra 제안 기준 대비)

### 7.1 제안 기준 대비 실제

| 기준(제안값) | A | B | C | D | E-icontract | E-CrossHair |
|---|---|---|---|---|---|---|
| 핵심 안전 결함 전건 검출 | 10/10 | 10/10 | 10/10 | — | 10/10 | 10/10 |
| 대표 결함 10개 중 9개 이상 | 10 | 10 | 10 | — | 10 | 10 |
| 정상 모델 오탐 0 | 0 | 0 | 0 | — | 0 | 0 |
| 미판정의 PASS 승격 0 | 0 | 0 | 0 | — | 0 | 0(FV-08 정상 미확정을 PASS로 세지 않음) |
| 반례 전건 재현 | 결정적 | PASS | PASS | — | 결정적 | 동일 실행 재현 |
| 동결 원본 변경 0 / 승인 외 외부 쓰기 0 / 유료 서비스 0 | 공통 PASS | | | | | |
| 변이 킬률 | **100%** | 97.5% | (오라클 100%) | — | — | — |

### 7.2 다음 단계 권고

| 도구 | 판정 | 권고 |
|---|---|---|
| **Ruff + mypy** | **즉시 도입(P0)** | 비용 1초, 오탐 없음. R2.6 검사기처럼 큰 단일 파일의 정적 부채를 가시화. CI/PR 게이트(우선 `E4,E7,E9,F`, 이후 점진 확대). 기존 코드는 별도 승인 후 정리 |
| **Hypothesis** | **도입(P0)** | 속성+상태 전이가 반례를 스스로 찾고 축소(3.7초). 단 희귀 조합 누락(M025)이 확인됐으므로 상태 전이·경계 조합은 명시적 예시/전수 생성과 병행 |
| **icontract** | **도입(P1·경량)** | 계약을 실행 가능하게 부착, 0.12초. 구현 무수정 래퍼로 기존 검사기 핵심 불변식에 바로 적용 가능 |
| **Z3Py** | **조건부 도입(P1)** | 상태·승인·불변조건(단일 소비·비가역·dispatch 단일성·열거 완전성) 부호화에 강력(1.6초, 전건 증명·반례). 단 손 부호화의 충실성 표본 대조 + 도메인 축약 명시를 절차에 넣을 것 |
| **CrossHair** | **조건부 도입(P2)** | 실제 코드 직접 분석으로 결함 10/10. 그러나 문자열 제약 미확정·1개 파일 53~67초 → bool/int/상태 전이 같은 **핵심 함수 단위**에 선택 적용 |
| **Mutation Testing** | **도입(P1·수동 운영)** | 검사기 강도 정량화·명세 공백 발견(M031). 실행 138초 → 변경 시점에 배치로 |
| **Lean 4 / Nagini** | **보류(P2)** | 이번 실증 미설치·`NOT_RUN`. 장기 증명 후보: HK 단독 승인권 불변성, 승인 단일 소비, 소비 상태 비가역성, dispatch 단일성, 미확인 상태 실행 금지, 원장 금지 전이, 증거 없는 성공 판정 금지, IN-4 독립성의 형식화 가능 부분 |

**권고 조합**: ① R2.7 검사기 개정 시 `icontract` 계약 래퍼 + Z3 불변조건 모델을 **설계 산출물에 병행 작성**(원본 코드는 별도 승인 전까지 무수정) ② 핵심 상태 전이에 Hypothesis 상태기계 시험 추가 ③ CI에 Ruff/mypy 게이트 ④ 반기 1회 변이 테스트로 검사기 강도 측정.

---

## 8. 한계 및 미실행 항목

1. **F Lean 4 / Nagini — `NOT_RUN`**: Lean toolchain 대용량 설치·Nagini Python 부분집합 제약·기간 때문에 미설치. 장기 후보만 §7.2에 정리.
2. **합성 모델의 한계**: 모델은 R2.6 계약의 의미를 요약한 소형 합성 구현이며 실제 R2.6 검사기 코드를 실행·import하지 않았다. 따라서 "도구가 실제 R2.6 코드에서 결함을 잡는가"가 아니라 "동일 결함 유형에 도구가 반응하는가"의 실증이다. 실제 코드에의 이식은 후속 작업이다.
3. **Z3 부호화 도메인 축약**: FV-06 `prior_invocations` 0..3, FV-07 경로 우주 2개(열거/해시 오류는 존재 여부로 축약), FV-08 정규 경로 벡터(비정규 문자열 제외), FV-03/04/09 값 클래스 대표. "UNSAT = 도메인 내 모든 입력에서 위반 없음"이며 도메인 밖은 주장하지 않는다. 이를 B·전수 오라클·A가 상호 보완한다.
4. **CrossHair 미확정 1건**: FV-08 정상 래퍼는 `Confirmed`도 오류도 아님(문자열 제약). PASS로 세지 않았다.
5. **변이 동등성 정의**: "유한 도메인에서 정상 모델과 행동 동일"을 동등 변이로 분류했다(무한 도메인에서의 형식적 동등성 증명 아님). FV-10은 변이 표본에 포함되지 않았다(9개 대상 함수 분포).
6. **변이 C 검출기**: Z3는 변이된 파이썬 소스에 직접 적용되지 않으므로, 변이 킬률의 "C"는 같은 명세의 유한 도메인 전수 오라클이다. Z3 자체의 검출력은 §3.4의 10개 결함 모델 결과로 평가했다.
7. **R2.6 원본 코드 정적 스캔만 수행**: 실행·수정·`__pycache__` 생성 없음. 지적 사항은 채택/수정 권고일 뿐 원본에 반영하지 않았다.
8. **범위**: 이 실증은 R2.6 Round 9 검토와 별개이며, 실제 실행 계층·D-03·운영 DB에는 접촉하지 않았다.

---

## 9. 무결성 증거

- **동결 원본 pre/post 스냅샷**(`results/frozen_pre.json` → `results/frozen_post.json`, 대조 `results/frozen_compare.json`):
  - 기준선 매니페스트 905 엔트리 / 44,750,230 B **905/905 해시 일치**, changed 0 · missing 0 · 관리 39루트 추가 0.
  - pre 시점 IAAS 패키지 루트 **59개** 전부 파일 수·바이트·매니페스트 해시 동일(변경 0·누락 0), 신규 루트는 본 결과 패키지 `iaas-fv-pilot-01-r2-6-20270101` 1개뿐. `__pycache__` 총 0.
  - R2.6 통합 검사기 원본 sha256 `bed3d8d5…b60f00` 실행 전후 불변.
- **재현**: `verify_all.sh` — SHA256SUMS 검증 → 전 시험군 재실행(임시 출력) → 배포 `metrics.json`과 결정적 지표 대조 → 민감정보 스캔 → SHA256SUMS 재검증.
- **민감정보 스캔**: 토큰/키/비밀번호/이메일/전화번호/개인 홈 경로/사용자 핸들/`approval_issued=true` 패턴 검사 → **PASS_0_HITS**(`results/sensitive_scan.json`).
- **패키지 무결성**: `00-MANIFEST.json`(파일 인벤토리) + `SHA256SUMS.txt` 전수 검증 OK.

---

## 10. 산출물 목록

| 파일 | 내용 |
|---|---|
| `00-MANIFEST.json` | 기준선·경계 플래그·요약 지표·파일 인벤토리(sha256/bytes) |
| `REPORT.md` | 본 보고서 |
| `metrics.json` | 모든 시험군 공통 지표·자원 사용량·채택 기준 대비 |
| `fv_models.py` | FV-01~10 정상/결함 합성 모델 쌍 + 레지스트리 |
| `fv_spec.py` | 독립 명세(위반 판정) — B·오라클·D·E가 공유 |
| `fv_inputs.py` | 유한 도메인(전수) + Hypothesis 입력 전략 |
| `fv_runtime.py` | 시험군 공통 구현 로더(`FV_IMPL`, `FV_MODULE`) |
| `fv_contracts.py` | CrossHair/icontract 검증용 계약 래퍼(normal 10 + defect 10) |
| `test_baseline_unit.py` | A 시험군 사례 기반 단위 테스트 51개 |
| `test_hypothesis.py` | B 시험군 속성 시험 10 + 상태 전이 4 |
| `verify_z3.py` | C 시험군 Z3 부호화·증명·반례 재현·충실성 대조 |
| `run_mutations.py` | D 시험군 AST 변이 생성·선별·A/B/오라클 평가 |
| `run_crosshair_icontract.py` | E 시험군 icontract·CrossHair·Ruff/mypy 사본 스캔 |
| `run_measure.py` | A~E 오케스트레이션·자원 측정·metrics.json 작성 |
| `verify_all.sh` | 재현 실행 + SHA256SUMS + 민감정보 + 지표 대조 게이트 |
| `ruff_mypy_r26_copy_summary.txt` | R2.6 사본 Ruff/mypy 상세 요약 |
| `results/baseline_unit.json` | A 결과(대상별 실패 테스트, 시간) |
| `results/hypothesis.json` | B 결과(축소 반례 14건, 재현성) |
| `results/z3_results.json` | C 결과(증명/반례/재현/충실성/프로세스 2회 대조) |
| `results/mutations.json` | D 결과(변이 42개 상세: 연산자·before/after·검출기별 킬) |
| `results/crosshair_icontract_results.json` | E 결과(계약·CrossHair·정적 스캔) |
| `results/ruff_mypy_r26_copy.json` | Ruff/mypy 사본 스캔 원자료 |
| `results/frozen_pre.json` / `frozen_post.json` / `frozen_compare.json` | 동결 원본 스냅샷·대조 |
| `results/sensitive_scan.json` | 민감정보 스캔 결과(PASS_0_HITS) |
| `tools/frozen_snapshot.py` · `check_sensitive.py` · `compare_metrics.py` · `finalize.py` | 무결성 도구 |
| `SHA256SUMS.txt` | 자기 자신 제외 전 파일 sha256 |
