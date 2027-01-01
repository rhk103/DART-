# DART-FV-01 격리 실증 보고서 — fast-check + 독립 완전열거 + Z3 (R16-G 기준)

- **작업**: `DART-FV-01` (형식 검증·자동 반례 탐색 격리 실증) — `#181742` 승인(① R16-G 기준선으로 fast-check + 독립 완전열거 + Z3 격리 실증 바로 착수)
- **패키지**: `/workspace/downloads/dart-fv-01-r16g-pilot-20270101/`
- **실행**: 2027-01-01 01:57 ~ 02:15 KST
- **대상 기준선**: `R16-G` 격리 후보 — `HEAD 2d06f523…` + `cumulative-r16-from-head.patch` (`sha256 2bdcb5d5…`) → tree `64f14524400ff3767cf0bda38ff7e7c264e79baa`, `artifacts/api-server/src/routes/admin/shared.ts` `sha256 035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f`
- **역방향 교정 대상**: `R15-G` — `cumulative-r15-from-head.patch` (`sha256 06d7e806…`) → `shared.ts` `sha256 df9e909a79fcb247652a2d4800da25c912d0989103553e5ea0d72df3e1007e1c`

---

## 0. 결론 (맨 앞 요약)

1. **R16-G 신규 수치·판정 반례: 0건.** fast-check 400,027건(시드 2종) + 사전 정의 유한 공간 346,176건 100% 완전열거 + 안전 정수 경계 10,000건 + Z3 3자 대조 355건에서 최소·최대 금액, `EXACT`/`PROVEN_INFEASIBLE`/`PROVEN_FEASIBLE`, `DEFINITE_EXCESS`/`WITHIN` 판정, 비율 라벨이 독립 오라클·Z3와 1원 오차 없이 일치했습니다.
2. **`R15-G` 버그 자동 재발견: 성공.** 같은 속성/생성기를 `R15-G` (`shared.ts df9e909a…`)에 돌리자 fast-check가 **5회 실행 만에 `EXT-R15-01`급 최소 반례를 자동 발견·축소**했습니다(제약 2행 90억 + 자유 행 90억 구조의 최소형: 제약 2행 10억 + 자유 행 10억 → 오라클 최대 30억 vs R15-G 20억). 예산 중단 상태에서 `DEFINITE_EXCESS`를 내는 **`EXT-R15-02`급 최소 반례도 3회 실행 만에 자동 발견·축소**했습니다(예산 1·조달 1원).
3. **신규 관찰 1건(경미, 수치·판정 영향 없음)**: **`FV01-NEW-01`** — 행 순서를 셔플하면 **최대 증거(`feasibleMaximumProof.assignmentByRow`)의 자유 행 가상 단위키 `unconstrained-max:<금액>#<index>` 배정이 뒤바뀝니다**. 금액·상태·판정은 모두 동일하며, 증거 라벨의 `#index`가 입력 행 순서에 의존하는 순서 의존성입니다(`findings/FV01-NEW-01.json`).

---

## 1. 절대 경계 준수

| 항목 | 결과 | 근거 |
|---|---|---|
| `/workspace/dart` (제품 저장소) | **무변경** — HEAD `2d06f523…` · tree `95eee996…`, status `?? BLOCKED.md` · `?? reports/` 만, tracked/staged diff 빈 값 | `results/boundary_check.json` |
| 제품 `package.json`·lockfile·CI·제품 소스 | 무접촉 (설치·수정 0건) | 동상 |
| `rhk103/dart` 쓰기 · 외부 GitHub 푸시 · `IAAS` 접촉 · 운영 DB 접근 | 0건 | 동상 |
| 격리 설치 | `/workspace/.tmp/dart_fv01_lab/` 내에만 설치 — `fc/`(fast-check 5.0.1·esbuild), `z3node/`, `venv/`(z3-solver 5.5.0) | `results/boundary_check.json` `isolation` |
| R16-G/R15-G 트리 | `/workspace/dart` 의 `git archive HEAD` + 해당 누적 패치 적용, node_modules 는 **하드링크 읽기 전용** | `scripts/build_bundles.sh` |

---

## 2. 도구·실행 환경

- Node `v22.14.0`, esbuild 0.25.12(격리 lab), fast-check **5.0.1**(`scripts/vendor/node_modules/` 에 동봉), z3-solver **5.5.0**(Python z3py, 격리 venv), Python 3.12.16
- 평가 대상은 제품 `shared.ts` 전체를 esbuild 로 번들한 실제 `assessFinancialConsistency`(+ 서술기) 함수입니다(`build/shared_r16g.mjs` sha `b8928ea2…`, `build/shared_r15g.mjs` sha `1c875739…`). 번들은 `pino` 류를 external 로 두어 격리 트리의 node_modules 로 해석됩니다(제품 테스트 `d03-r16a-maximum-budget-exactness.test.mjs` 와 같은 방식).
- 평가 시 `DATABASE_URL` 은 더미(`postgres://fv01:fv01@127.0.0.1:5499/fv01`), DB 연결은 발생하지 않습니다(순수 함수만 호출).

---

## 3. 실증 방법 (독립성)

### 3.1 독립 완전열거 기준 계산기 (`scripts/lib_fv01.mjs`)

- `deriveOwnershipModel(extracted)`: 공표된 소유권 규칙(강한 그룹 식별자 `ownershipRef`·`sourceCellId`·`amountCandidates`, 같은 셀 복수 강한 그룹 충돌, 강한 그룹 하나뿐인 셀의 셀 전용 행 귀속, 확정 단위 금액 주장 수집)으로 모델(확정 단위·충돌 단위·미확정 행)을 원시 입력에서 직접 도출합니다.
- `oracleBruteForce(model)`: shared.ts 의 가지치기·희소 히팅집합 탐색을 **복사하지 않고**, 업무 계약(각 미확정 행은 후보 키 정확히 하나에 배정, 한 단위 키는 금액 하나만, 선택 단위와 같은 금액 행은 흡수, 자유 행은 선택/새 단위 금액과 같은 금액이면 흡수·아니면 서로 다른 금액마다 1회(최소)·행마다 1회(최대))으로 **모든 합법 배정을 행 수준 완전탐색**합니다.
- Z3 검증기(`scripts/z3_verify.py`)는 같은 규칙을 Python 으로 **독립 재구현**해 Node 모델과 일치를 확인(modelDerivationMismatchCount 0)한 뒤, 행→키 배정 Bool 변수 `x[r,k]` 와 키 금액 Int 변수로 제약을 세우고 Solver/ Optimize 로 sat·unsat·최소·최대를 계산합니다.

### 3.2 입력 생성기 5가족 (`run_fastcheck.mjs`, fast-check arbitrary)

| 가족 | 내용 |
|---|---|
| `random` | 행 1~6, 그룹 G0~G3, 셀 C0~C2, 역할(강한 그룹·자유·셀전용·약한 이름·후보 충돌), 금액 8종(10~90억) |
| `bucket-overlap` | 같은 셀에 서로 다른 강한 그룹 2~3행(쌍별 겹침·3버킷 불가능 포함) + 자유 행 0~2 |
| `legacy-claim-conflict` | 같은 단위가 서로 다른 금액 주장(충돌 단위) + 자유 행 0~2 |
| `free-mix` | 제약 버킷 0~2 + 자유 행 1~3(`free`/약한 이름) |
| `free-only` | 전부 자유 행 1~5 |

- 금액은 1억 단위 원화 정수(10·20·30·40·50·60·70·90억), 행 키 `ROW-xx` 고유(행 신원 모호성 배제).
- 별도 가족: `run_safe_integer.mjs` — `MAX_SAFE_INTEGER(9007199254740991)`·4.5e15·5e15·4e15·3e15·2e15·10억 풀, 4개 모드(충돌 단위+확정 단위+자유 / 자유 합계 오버플로 / 셀 충돌+자유 / 경계 확정 단위), **BigInt 오라클**로 원 단위 대조.

### 3.3 속성 P1~P8

- **P1**: 오라클 가능 → `feasibleMinStatus=EXACT & possibleTotalMin=oracle.min` · `feasibleMaximumStatus=EXACT & feasibleMaximum=oracle.max` · `interpretationCountsState=COMPLETE` · `maximumSearchComplete=true`. 오라클 불가능 → `PROVEN_INFEASIBLE` · `CONSERVATIVE_ONLY` · `feasibleMaximum=null` · `UNCONFIRMED`.
- **P2**: `feasibilityState=PROVEN_INFEASIBLE` ↔ 완전열거 수용 해석 0건 (그리고 `interpretationCountsState=COMPLETE` · `acceptedInterpretations=0` · `optimizationState=NOT_RUN`).
- **P3**: 자유 행 포함 — `feasibleMaximum ≥ Σ 자유 행 금액`; 제약/확정 단위가 하나도 없는 free-only 입력에서는 `possibleTotalMin=Σ 서로 다른 자유 금액`, `feasibleMaximum=Σ 모든 자유 행 금액`.
- **P4**: 행·후보 배열 순열 불변성(업무 값·상태·증거 금액). **P4b**: 증거 배정(`assignmentByRow`)까지 포함한 완전 불변성. **P4c**: P4b 에서 자유 행 가상 최대 단위키의 `#index` 접미어만 정규화한 불변성.
- **P5**: `fundingComparison ∈ {DEFINITE_EXCESS, WITHIN}` 는 모든 경고에서 `feasibilityState=PROVEN_FEASIBLE` 일 때만 발행(예산 1~400,000 · 조달 1원~1조 무작위 스트레스).
- **P6**: 예산 중단 안전성 — `EXACT` 는 반드시 `COMPLETE` 이고 오라클과 1원 일치, 최대 `EXACT` 는 최소 `EXACT` + `maximumSearchComplete=true`, `PROVEN_INFEASIBLE` 은 오라클 불가능일 때만, `DEFINITE_EXCESS`/`WITHIN` 은 `PROVEN_FEASIBLE` 일 때만.
- **P7**(`run_safe_integer.mjs`): BigInt 오라클 대비 — `EXACT` 표기 숫자는 BigInt 최소/최대와 원 단위 일치, 안전 정수를 넘는 최소/최대는 `EXACT` 금지·`fundingComparison=UNKNOWN`, 안전 정수 보류 경고에서는 `feasibleMinProof.selectedUnitAmounts` 합이 BigInt 최소와 일치, 숫자 보수 하한은 실제 최소를 넘지 않음, 확정 판정은 `PROVEN_FEASIBLE` 일 때만.
- **P8**: 비율 라벨 의미(EXT-R15-03·EXT-R16-03) — `EXACT` 만 `EXACT_FEASIBLE_MAXIMUM`·"가능한 최대 비율" 표기, `RELAXED_UPPER_BOUND` 는 `RELAXED_UPPER_BOUND_ESTIMATE`·실현 최대 비율 null·"행 합산 상한(완화) 비율" 표기, `UNCONFIRMED` 는 비율 전부 null·"실현 가능한 최대 비율 미확정"만 표기, 각 비율 값 `Math.round(x*10)/10` 일치.

---

## 4. 결과

### 4.1 R16-G fast-check (주 실행: seed 20270101, 속성별 30,000회)

| 속성 | seed | 실행 | 실패 | 축소 | 시간 |
|---|---:|---:|---|---:|---:|
| P1 정확 최소·최대 = 오라클 | 20270101 | 30,000 | **0** | 0 | 1.87s |
| P2 PROVEN_INFEASIBLE ↔ 수용 0 | 20278020 | 30,000 | **0** | 0 | 1.57s |
| P3 자유 행 포함 | 20285939 | 30,000 | **0** | 0 | 1.38s |
| P4 업무 값 순열 불변 | 20293858 | 30,000 | **0** | 0 | 2.14s |
| P4b 증거 배정까지 완전 순열 불변 | 20301777 | 13 | **1** | 5 | 0.005s |
| P4c 합성 `#index` 정규화 후 순열 불변 | 20309696 | 30,000 | **0** | 0 | 2.38s |
| P5 DEFINITE_EXCESS/WITHIN → PROVEN_FEASIBLE | 20317615 | 30,000 | **0** | 0 | 1.12s |
| P6 예산 중단 안전성 | 20325534 | 30,000 | **0** | 0 | 1.05s |
| P8 비율 라벨 의미 | 20333453 | 30,000 | **0** | 0 | 1.05s |

- 총 240,013회 실행. **유일한 실패는 P4b 의 신규 관찰 `FV01-NEW-01`**(아래 §5)이며, 수치·판정 반례는 0건입니다.
- **시드 교차 확인(seed 777001, 속성별 20,000회)**: 총 160,014회 실행. P1·P2·P3·P4·P4c·P5·P6·P8 전건 0실패, P4b 만 동일하게 `FV01-NEW-01` 검출(14회 만에 실패·축소) — 시드 우연 아님을 확인(`results/fastcheck_r16g_seed777001.json`).

### 4.2 역방향 교정 — R15-G 에서 fast-check 가 버그를 잡는가 (seed 20270101)

| 역방향 속성 | 실행/실패 | 축소 | 축소 반례(최소형) |
|---|---:|---:|---|
| R-P1 최소·최대 = 오라클 (R15-G) | **5회/실패** | 9회 | 자유 행 10억 + 같은 셀 제약 2행(G0·G1, 10억) → 오라클 최소 10억·최대 **30억**, R15-G 최대 **20억**(과소). R16-G 는 동일 입력에서 최대 30억·EXACT 로 교정 확인 |
| R-P5 DEFINITE_EXCESS/WITHIN → 실행 가능성 입증 (R15-G) | **3회/실패** | 6회 | 같은 셀 제약 2행 10억, `ownershipCoverSearchBudget=1`, 조달 1원 → R15-G `DEFINITE_EXCESS` 인데 `acceptedInterpretations=0`(예산 중단). R16-G 는 `UNKNOWN`·`NOT_ESTABLISHED` 로 강등 확인 |

- **EXT-R15-01 재발견**: 축소 반례 구조(같은 셀 2단위 제약 + 동일 금액 자유 행 → 자유 금액 상수항 미분리로 최대가 자유 금액만큼 과소)는 `FIN-X15-01`(90억·90억 + 자유 90억, 조달 200억: R15 180억/WITHIN → R16 270억/POSSIBLE_EXCESS)과 동일 계열입니다. fast-check 가 자동 생성·축소로 5회 만에 도달했습니다.
- **EXT-R15-02 재발견**: 예산 중단(수용 0) 상태에서 확정 초과 판정을 내는 결함을 3회 만에 검출했습니다.
- 축소 반례 원본: `counterexamples/R15G-RP1-minimal-counterexample.json`, `counterexamples/R15G-RP5-minimal-counterexample.json`.

### 4.3 사전 정의 유한 공간 100% 완전열거 (`run_exhaustive.mjs`, n=2·3·4)

- 도메인: 행당 24 상태(8역할 × 3금액: 강한 G0/G1@공유셀 S, 강한 G0/G1@고유셀, 셀 전용@S, 자유, 약한 이름 G2, 후보 충돌 G0+G1@S × 10억/20억/30억). `n=2` 576 · `n=3` 13,824 · `n=4` 331,776 = **346,176건 전수**.

| 대상 | n=2 (mismatch/cases) | n=3 | n=4 | 합계 | 불일치 |
|---|---|---|---:|---:|---:|
| **R16-G** | 0 / 576 | 0 / 13,824 (가능 13,680·불가능 144) | 0 / 331,776 (가능 318,960·불가능 12,816) | **346,176** | **0** |
| R15-G(비교) | 0 / 576 | 180 / 13,824 | 11,584 / 331,776 | 346,176 | **11,764** |

### 4.4 안전 정수 경계 (`run_safe_integer.mjs`, seed 20270102)

- **10,000회 실행 · 실패 0 · 축소 0** (0.54s). `MAX_SAFE_INTEGER` 경계·합계 오버플로·혼합 산술 실패·보류 경고에서 BigInt 오라클과 원 단위 일치 및 `EXACT` 금지 규칙이 모두 성립했습니다.

### 4.5 Z3 수학적 제약 검증 (`z3_verify.py`, z3 5.5.0)

- 케이스 355건 = 명시 회귀 5건(FIN-X15-01, FIN-X15-02, EXT-R13-02, F14-09 3버킷 불가능, F15-12 legacy) + 결정적 랜덤 350건(seed 20270101: random 150·bucket 100·legacy 60·free 40).
- 결과: 가능 342건 · 불가능 13건 · unknown 0건, **오라클↔Z3↔R16-G 3자 불일치 0건**, Node↔Python 소유권 모델 재도출 불일치 0건, 2.01s.
- 실행 증거: `results/z3_cases.json`(입력·모델·오라클·R16-G 스냅샷), `results/z3_results.json`(3자 대조 전건).

### 4.6 명시 회귀 대조 (`run_regressions.mjs`)

| 반례 | 오라클(완전열거) | R16-G 실측 | R15-G 실측 |
|---|---|---|---|
| FIN-X15-01 (자유 90 + 제약 90×2, 조달 200억) | 90억 / 270억 | 90억 / **270억** EXACT, POSSIBLE_EXCESS | 90억 / **180억**, WITHIN |
| FIN-X15-02 (자유 40+50 + 제약 90×2, 조달 200억) | 180억 / 270억 | 180억 / 270억 EXACT, POSSIBLE_EXCESS | 180억 / 180억, WITHIN |
| EXT-R13-02 쌍별 겹침 90억×3셀, 조달 120억 | 180억 / 270억 | 180억 / 270억 EXACT, DEFINITE_EXCESS | 동일 |
| F14-09 3버킷(70/90/110억)×2키 불가능, 조달 200억 | 불가능 | `PROVEN_INFEASIBLE`·`CONSERVATIVE_ONLY`·`UNCONFIRMED`·UNKNOWN | UNKNOWN(accept 0) |
| F15-12 legacy G-L{70,90}+자유 90, 조달 200억 | 90억 / 180억 | 90억 / 180억 EXACT, WITHIN | 동일 |
| F15-09 혼합 산술 실패(4.5e15·5e15 충돌 + 4.5e15 확정) | min 9e15 / max 9.5e15 | minProof EXACT·accepted 1·arithmetic 1, 최대 `null`·UNCONFIRMED·UNSAFE_INTEGER_SUM, UNKNOWN | 최대 9e15(과다 확정)·UNKNOWN |

- 6건 전건 기대 충족(`allExpectationsMet=true`). `F15-09` 는 R15-G 에서 최대가 숫자 `9e15` 로 남던 EXT-R15-04 계열 결함이 R16-G 에서 `null`·`UNCONFIRMED` 로 교정된 것도 함께 확인했습니다.

### 4.7 검증기 자체 교정 이력 (투명 기록)

- 초기 Z3 모델은 "사용되지 않는 키도 양수 금액을 가질 수 있다"고 두어 최대값을 과대 계산(44건 불일치)했습니다. 행→키 배정 Bool 변수 `x[r,k]`(각 행 정확히 하나의 키) + 비선택 키는 배정된 경우에만 양수가 되도록 제약을 추가해 교정했고, 재실행에서 3자 불일치 0건이 되었습니다(제품 결함이 아니라 실증기 모델 오류였음을 분리 기록).
- 안전 정수 속성 초기 판정은 안전 정수 보류 경고(`UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT`)에서 의도적으로 비워 둔 상위 숫자 필드를 요구해 1건 오탐(28회차)이 있었습니다. 해당 경고에서는 `feasibleMinProof.selectedUnitAmounts` 합으로 BigInt 최소를 대조하도록 속성을 교정했고, 재실행 10,000회 전건 통과했습니다(제품 결함 아님).

---

## 5. 신규 관찰 — `FV01-NEW-01` (경미, 증거 라벨 순서 의존)

- **발견 경로**: fast-check P4b(`P4b_permutation_invariance_full_proof_assignment`), seed 20301777, 13회 만에 실패·5회 축소. 축소 가족 `legacy-claim-conflict`.
- **최소 재현 입력**(`findings/FV01-NEW-01.json`, `counterexamples` 아님·별도 findings):
  - 단위 G0 행 2개: `investAmount 10억`, `20억`(같은 `ownershipRef: G0`) + 자유 행 2개: 각 `10억` (총 4행).
  - 오라클: 가능, 최소 10억 / 최대 40억 (`G0` 최대 20억 + 자유 10억 + 자유 10억).
  - R16-G 실측: 최소 10억·최대 40억 `EXACT` (행 순서 A·B 동일).
- **차이**: 순서 A(`[ROW-00…ROW-03]`)와 순서 B(역순)에서 상위 필드 중 `feasibleMaximumProof` 와 `components`(행 인덱스 표현)만 다릅니다. `feasibleMaximumProof.assignmentByRow` 에서:
  - A: `ROW-02 → unconstrained-max:1000000000#0`, `ROW-03 → unconstrained-max:1000000000#1`
  - B: `ROW-02 → unconstrained-max:1000000000#1`, `ROW-03 → unconstrained-max:1000000000#0`
  - `feasibleMaximumProof.selectedUnitAmounts`, `feasibleMinProof`, `possibleTotalMin`, `feasibleMaximum`, `feasibleMinStatus`, `feasibleMaximumStatus`, `fundingComparison` 는 전부 동일.
- **원인(코드 근거)**: `shared.ts` `evaluateOwnershipInterpretationMaximum` 에서 자유 행 가상 최대 단위키를 `freeEntries` 순서(`index`)로 `unconstrained-max:${amount}#${index}` 로 부여하는데, 증거 행 `assignmentByRow` 는 이후 `rowRef` 기준 정렬됩니다. 같은 금액 자유 행이 2건 이상이면 `#index` 와 `rowRef` 대응이 입력 행 순서에 따라 뒤바뀝니다.
- **영향 판단**: 금액·상태·판정·비율에는 영향이 없고(업무 값 불변), 증거 라벨의 `#index` 대응만 순서 의존입니다. 제품 코드는 이번 작업에서 일절 수정하지 않았습니다(절대 경계). 향후 R16 후속에서 고친다면 가상 키를 `rowRef` 기반으로 만들거나 정렬 후 부여하는 방식이 후보입니다.

---

## 6. 산출물

```
dart-fv-01-r16g-pilot-20270101/
├─ 00-DART-FV-01-REPORT.md
├─ SHA256SUMS.txt                     (자기 제외 전 파일)
├─ build/shared_r16g.mjs · shared_r15g.mjs   (실제 평가한 esbuild 번들; sha256 b8928ea2… / 1c875739…)
├─ scripts/
│   ├─ lib_fv01.mjs                   (생성 입력 빌더 · 독립 소유권 모델 · 완전열거 오라클 · 스냅샷)
│   ├─ run_fastcheck.mjs              (fast-check P1~P8 · 역방향 R15-G)
│   ├─ run_exhaustive.mjs             (사전 정의 유한 공간 100% 전수 n=2,3,4)
│   ├─ run_safe_integer.mjs           (BigInt 오라클 안전 정수 경계 P7)
│   ├─ make_z3_cases.mjs · z3_verify.py  (Z3 케이스 생성 · 3자 대조)
│   ├─ run_regressions.mjs            (명시 회귀 6건 · FV01-NEW-01 재현)
│   ├─ make_counterexamples.mjs       (축소 반례·관찰 JSON 추출)
│   ├─ build_bundles.sh · run_all.sh  (격리 트리·번들 재현 · 전체 재실행)
│   └─ vendor/node_modules/fast-check(5.0.1) · pure-rand
├─ results/
│   ├─ fastcheck_r16g.json            (seed 20270101, 240,013회)
│   ├─ fastcheck_r16g_seed777001.json (seed 777001, 160,014회)
│   ├─ reverse_r15g_fastcheck.json    (R15-G 역방향, R-P1·R-P5 실패·축소)
│   ├─ exhaustive_r16g.json / exhaustive_r15g.json (346,176건씩)
│   ├─ safe_integer_r16g.json         (10,000회)
│   ├─ z3_cases.json · z3_results.json (355건 3자 대조)
│   ├─ regressions.json               (명시 회귀 + FV01-NEW-01)
│   └─ boundary_check.json            (경계·입력 sha·격리 확인)
├─ counterexamples/
│   ├─ R15G-RP1-minimal-counterexample.json
│   └─ R15G-RP5-minimal-counterexample.json
├─ findings/FV01-NEW-01.json
└─ logs/ (각 실행 stdout/stderr 원본)
```

### 재현 명령

```bash
# 격리 lab 준비(이미 존재): /workspace/.tmp/dart_fv01_lab/{tree_r16g,tree_r15g,fc,venv}
bash scripts/build_bundles.sh        # R16-G/R15-G 격리 트리 + shared.ts sha256 확인 + 번들 재생성
bash scripts/run_all.sh 30000        # 전체 재실행 (R16-G 30,000회·역방향 2,000회·완전열거·안전정수·Z3·회귀)
node scripts/run_fastcheck.mjs --target r16g --runs 30000 --seed 20270101 --out results/fastcheck_r16g.json
node scripts/run_fastcheck.mjs --target r15g --runs 2000 --seed 20270101 --out results/reverse_r15g_fastcheck.json
```

- 스크립트는 `FV01_LAB`(기본 `/workspace/.tmp/dart_fv01_lab`), `FV01_BUNDLE_DIR`(기본 `$FV01_LAB/tree_r16g/artifacts/api-server/test`) 환경변수를 사용합니다. 번들은 제품 격리 트리의 `node_modules`(pino external)로 해석되므로 `run_all.sh` 가 해당 디렉터리에서 실행합니다.
- Z3 재실행: `$FV01_LAB/venv/bin/python scripts/z3_verify.py --cases results/z3_cases.json --out results/z3_results.json`

---

## 7. 고지·범위 한계

1. **다루지 않은 범위**: 개별(비공동) 행 합산·이름 대체 신원 중복(`AMBIGUOUS_ROW_IDENTITY`)·`amountStatus=HELD`·0원/미기재 행·`combinationCount>1024`·기본 예산 400,000 초과 대형 탐색·깊이 128 초과는 이번 속성 생성기의 주 대상이 아닙니다(예산 스트레스 P5/P6/P8 에서 소규모 예산 중단 경로는 다룸). 개별 행·중복 이름 등은 기존 R16-A 회귀(F15-10·F15-11)로 참조합니다.
2. **계약 해석**: 오라클·Z3 는 `shared.ts` 주석과 R15/R16 회귀 시험에 명시된 업무 계약(자유 행 흡수 규칙, 최대 자유 행 행당 1회 등)을 구현했습니다. 구현 내부의 정렬·가지치기·희소 히팅집합 로직은 복사하지 않았습니다.
3. **증명 아님**: fast-check 400,027회 + 완전열거 346,176건 + Z3 355건은 사전 정의 유한 공간·생성 분포에서의 반례 부재를 보여 줄 뿐, 모든 입력에 대한 수학적 증명이 아닙니다(제안서 §5 의 한계와 동일).
4. **R15-G 역방향 결과**: `R15-G` 에서 346,176건 중 11,764건(3.40%) 불일치 — 모두 EXT-R15-01 계열 최대 과소 계산입니다. 이는 R15-G 격리 비교용이며 제품 저장소와 무관합니다.
5. **운영·제품 무변경**: 제품 코드·패키지·CI·DB·외부 게시(깃허브 푸시·IAAS)는 수정·접촉 0건입니다.
6. **신규 관찰**: 수치·판정 반례는 0건이고, 증거 라벨 순서 의존 `FV01-NEW-01` 1건은 `findings/FV01-NEW-01.json` 에 입력·차이·재현 명령까지 보존했습니다.
