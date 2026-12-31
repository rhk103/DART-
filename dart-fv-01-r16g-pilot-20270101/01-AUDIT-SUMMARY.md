# DART-FV-01 격리 실증 요약 — fast-check + 독립 완전열거 + Z3 (R16-G 기준)

- **트랙**: `DART-FV-01` (형식 검증·자동 반례 탐색 격리 실증, 제안서 `v8.46-FV-PROPOSAL` 기반)
- **게시 폴더**: `rhk103/DART-` / `dart-fv-01-r16g-pilot-20270101/`
- **게시 승인**: `hk` `#181844` — ① 지금 `rhk103/DART-` 별도 폴더로 게시하고 `raw` 링크 1줄 받기
- **부모 커밋(직전 `main` HEAD)**: `409b10b1caedf75c0f6ace8aa94812b974f96b96` (`IAAS Pilot-028`, 이 커밋은 IAAS 폴더 무변경)
- **`parent_d03_commit`**: `24be68aa0914f90c99944504d94d284655b35e29` (`D-03 P2-R16`)
- **분류·경계**: `d03_fv_only: true` · `iaas_mixed: false` · `approval_issued: false` · `operationalCutoverReady: false`
  — 본 폴더는 **격리 실증 결과물**이며 제품 반영·운영 전환 승인이 아닙니다. 실증 과정에서 제품 저장소(`/workspace/dart`), `rhk103/dart`, `IAAS`, 운영 DB는 수정·접촉 0건입니다.

---

## 1. 결론 요약

1. **R16-G 신규 수치·판정 반례: 0건.**
   fast-check **400,027건**(seed 20270101 `240,013` + seed 777001 `160,014`) + 사전 정의 유한 공간 **346,176건 100% 완전열거** + 안전 정수 경계 **10,000건** + Z3 3자 대조 **355건**에서 최소·최대 금액, `EXACT`/`PROVEN_INFEASIBLE`/`PROVEN_FEASIBLE`, `DEFINITE_EXCESS`/`WITHIN` 판정, 비율 라벨이 독립 오라클·Z3와 1원 오차 없이 일치했습니다. 명시 회귀 6건도 전건 기대 충족(`allExpectationsMet=true`).
2. **R15-G 버그 자동 발견·축소: 성공.**
   같은 속성·생성기를 `R15-G` (`shared.ts df9e909a…`)에 돌리자 fast-check가 **5회 실행 만에 `EXT-R15-01`급 최소 반례**를, **3회 실행 만에 `EXT-R15-02`급 최소 반례**를 자동 발견·축소했습니다(각각 9회·6회 축소). 완전열거에서도 `R15-G`는 `346,176건` 중 **11,764건(3.40%)** 불일치(전부 `EXT-R15-01` 계열 최대 과소 계산)인 반면 `R16-G`는 0건입니다.
3. **신규 관찰 1건(`FV01-NEW-01`, 경미·수치/판정 영향 없음).**
   행 순서를 셔플하면 최대 증거(`feasibleMaximumProof.assignmentByRow`)의 자유 행 가상 단위키 `unconstrained-max:<금액>#<index>` 배정 `#index`가 입력 행 순서에 따라 뒤바뀝니다. 금액·상태·판정·비율은 모두 불변입니다(`findings/FV01-NEW-01.json`).

---

## 2. 기준선과 지문

| 항목 | 값 |
|---|---|
| 제품 HEAD (`product_head`) | `2d06f5234018261301610ca72474a69fda299223` |
| 제품 HEAD tree | `95eee996c889d0c798efe51148efaf2d13bf49d8` |
| `/workspace/dart` 상태 | `?? BLOCKED.md` · `?? reports/`만, tracked/staged diff 빈 값 (`results/boundary_check.json`) |
| **R16-G** 격리 후보 | `HEAD 2d06f523…` + `cumulative-r16-from-head.patch` (sha256 `2bdcb5d51d49cca461617186887d6a313e94865dc468cf3e9c1c3c25dbcb6c43`) → tree `64f14524400ff3767cf0bda38ff7e7c264e79baa` |
| R16-G `shared.ts` sha256 | `035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f` |
| R16-G 평가 번들 `build/shared_r16g.mjs` | sha256 `b8928ea26f30c6d3f751f9218252789efbc661d13804cff4992bd554212be0c4` |
| R16-G 델타 패치 | sha256 `9b558366e6d424558a3bbfac6878452c9497fc71a351a76d7a95dea7f7860d33` |
| **R15-G** 역방향 기준선 | `cumulative-r15-from-head.patch` (sha256 `06d7e806f19b24255574464a77ec599444c1529539e3b54bd215cfffa250ccc4`) |
| R15-G `shared.ts` sha256 | `df9e909a79fcb247652a2d4800da25c912d0989103553e5ea0d72df3e1007e1c` |
| R15-G 평가 번들 `build/shared_r15g.mjs` | sha256 `1c8757399d57f50f2e03b7978da30f0464157dda2fd451597785db7be6a38138` |
| 도구 | Node `v22.14.0` · esbuild `0.25.12` · fast-check `5.0.1` · z3-solver `5.5.0` (Python z3py) · Python `3.12.16` |

---

## 3. 실증 방법 (독립성)

세 구현은 공통 입력 형식과 업무 계약만 공유하고 핵심 계산 로직·후보 선택 함수를 공유하지 않습니다.

| 구분 | 구현 | 위치 | 역할 |
|---|---|---|---|
| A (검증 대상) | R16-G `shared.ts` 전체를 esbuild로 번들한 실제 `assessFinancialConsistency`(+ 서술기) | `build/shared_r16g.mjs` | 제품 판정 |
| B (독립 기준 계산기) | 업무 계약만으로 소유권 모델을 도출하고 모든 합법 배정을 행 수준 완전탐색 | `scripts/lib_fv01.mjs` | 소규모 완전열거 오라클 |
| C (수학적 독립 검증) | 같은 규칙을 Python으로 독립 재구현(Node↔Python 모델 도출 불일치 0) 후 Z3 제약모델로 sat/unsat·최소·최대 계산 | `scripts/z3_verify.py` | Z3 3자 대조 |

- **입력 생성기 5가족**(`run_fastcheck.mjs`): `random`, `bucket-overlap`, `legacy-claim-conflict`, `free-mix`, `free-only`; 금액은 1억 단위 원화 정수(10·20·30·40·50·60·70·90억), 행 키 `ROW-xx` 고유.
- **안전 정수 가족**(`run_safe_integer.mjs`): `MAX_SAFE_INTEGER(9007199254740991)`·4.5e15·5e15·4e15·3e15·2e15·10억 풀, 4개 모드, BigInt 오라클 원 단위 대조.
- **속성 P1~P8**: P1 오라클 일치 · P2 `PROVEN_INFEASIBLE`↔수용 0 · P3 자유 행 포함 · P4 업무 값 순열 불변 · P4b 증거 배정까지 완전 순열 불변 · P4c 합성 `#index` 정규화 후 순열 불변 · P5 `DEFINITE_EXCESS`/`WITHIN`→`PROVEN_FEASIBLE` · P6 예산 중단 안전성 · P7 안전 정수 BigInt 대조 · P8 비율 라벨 의미.
- **완전열거 공간**(`run_exhaustive.mjs`): 행당 24 상태(8역할×3금액), `n=2` 576 · `n=3` 13,824 · `n=4` 331,776 = **346,176건 전수**.
- **Z3 케이스 355건**: 명시 회귀 5건 + 결정적 랜덤 350건(seed 20270101: random 150 · bucket 100 · legacy 60 · free 40).

---

## 4. 결과 (R16-G)

### 4.1 fast-check (시드 2종, 속성별 30,000회 / 20,000회)

| 속성 | seed 20270101 실행/실패 | seed 777001 실행/실패 |
|---|---|---|
| P1 정확 최소·최대 = 오라클 | 30,000 / 0 | 20,000 / 0 |
| P2 PROVEN_INFEASIBLE ↔ 수용 0 | 30,000 / 0 | 20,000 / 0 |
| P3 자유 행 포함(과소 계산 없음) | 30,000 / 0 | 20,000 / 0 |
| P4 업무 값 순열 불변 | 30,000 / 0 | 20,000 / 0 |
| **P4b 증거 배정까지 완전 순열 불변** | **13 / 실패 1** (축소 5) | **14 / 실패 1** (축소 5) |
| P4c 합성 `#index` 정규화 후 순열 불변 | 30,000 / 0 | 20,000 / 0 |
| P5 DEFINITE_EXCESS/WITHIN → PROVEN_FEASIBLE | 30,000 / 0 | 20,000 / 0 |
| P6 예산 중단 안전성 | 30,000 / 0 | 20,000 / 0 |
| P8 비율 라벨 의미 | 30,000 / 0 | 20,000 / 0 |
| **합계** | **240,013회** | **160,014회** |

- 두 시드 모두 유일한 실패는 P4b의 신규 관찰 `FV01-NEW-01`이며, **수치·판정 반례는 0건**입니다.
- 근거: `results/fastcheck_r16g.json`, `results/fastcheck_r16g_seed777001.json`, `logs/fastcheck_r16g*.log`.

### 4.2 완전열거 346,176건 (n=2·3·4)

| 대상 | n=2 | n=3 | n=4 | 합계 | 불일치 |
|---|---|---|---:|---:|---:|
| **R16-G** | 0 / 576 | 0 / 13,824 | 0 / 331,776 | **346,176** | **0** |
| R15-G(비교) | 0 / 576 | 180 / 13,824 | 11,584 / 331,776 | 346,176 | **11,764 (3.40%)** |

- 근거: `results/exhaustive_r16g.json`, `results/exhaustive_r15g.json`.

### 4.3 안전 정수 경계 (`run_safe_integer.mjs`, seed 20270102)

- **10,000회 실행 · 실패 0 · 축소 0** (535 ms). BigInt 오라클 대비 `EXACT` 표기 숫자 원 단위 일치, 안전 정수 초과 최소/최대 `EXACT` 금지·`fundingComparison=UNKNOWN`, 확정 판정은 `PROVEN_FEASIBLE`일 때만.
- 근거: `results/safe_integer_r16g.json`.

### 4.4 Z3 3자 대조 (355건, z3 5.5.0)

- 가능 342 · 불가능 13 · unknown 0 · **3자 불일치 0** · Node↔Python 모델 재도출 불일치 0 (2.01 s).
- 근거: `results/z3_cases.json`, `results/z3_results.json`.

### 4.5 명시 회귀 6건 (`run_regressions.mjs`)

| 반례 | 오라클(완전열거) | R16-G 실측 | R15-G 실측 |
|---|---|---|---|
| FIN-X15-01 (자유 90 + 제약 90×2, 조달 200억) | 90억 / 270억 | 90억 / **270억** EXACT, POSSIBLE_EXCESS | 90억 / **180억**, WITHIN |
| FIN-X15-02 (자유 40+50 + 제약 90×2) | 180억 / 270억 | 180억 / 270억 EXACT, POSSIBLE_EXCESS | 180억 / 180억, WITHIN |
| EXT-R13-02 쌍별 겹침 90억×3셀, 조달 120억 | 180억 / 270억 | 180억 / 270억 EXACT, DEFINITE_EXCESS | 동일 |
| F14-09 3버킷(70/90/110억)×2키 불가능 | 불가능 | `PROVEN_INFEASIBLE`·`CONSERVATIVE_ONLY`·`UNCONFIRMED`·UNKNOWN | UNKNOWN(accept 0) |
| F15-12 legacy G-L{70,90}+자유 90 | 90억 / 180억 | 90억 / 180억 EXACT, WITHIN | 동일 |
| F15-09 혼합 산술 실패(4.5e15·5e15 충돌 + 4.5e15 확정) | min 9e15 / max 9.5e15 | minProof EXACT·accepted 1·arithmetic 1, 최대 `null`·UNCONFIRMED·UNSAFE_INTEGER_SUM, UNKNOWN | 최대 9e15(과다 확정)·UNKNOWN |

- 6건 전건 기대 충족(`allExpectationsMet=true`). 근거: `results/regressions.json`.

---

## 5. 역방향 — R15-G에서 fast-check의 자동 반례 발견 (`reverse_r15g_fastcheck.json`, seed 20270101)

| 역방향 속성 | 발견 실행 수 | 축소 | 최소형 반례 요지 | 보존 파일 |
|---|---:|---:|---|---|
| R-P1 최소·최대 = 오라클 (R15-G) | **5회** | 9회 | 자유 행 10억 + 같은 셀 제약 2행(G0·G1, 10억) → 오라클 최소 10억·최대 **30억** vs R15-G 최대 **20억**(과소). R16-G는 동일 입력에서 30억·EXACT | `counterexamples/R15G-RP1-minimal-counterexample.json` |
| R-P5 DEFINITE_EXCESS/WITHIN → PROVEN_FEASIBLE (R15-G) | **3회** | 6회 | 같은 셀 제약 2행 10억, `ownershipCoverSearchBudget=1`, 조달 1원 → R15-G `DEFINITE_EXCESS`인데 `acceptedInterpretations=0`(예산 중단). R16-G는 `UNKNOWN`·`NOT_ESTABLISHED`로 강등 | `counterexamples/R15G-RP5-minimal-counterexample.json` |

- 각 반례 파일에 입력·모델·오라클·R15-G/R16-G 실측·분류가 함께 보존되어 있습니다.

---

## 6. 신규 관찰 — `FV01-NEW-01` (경미, 증거 라벨 순서 의존)

- **발견 경로**: fast-check P4b(`P4b_permutation_invariance_full_proof_assignment`), seed 20301777 13회 만에 실패·5회 축소(seed 777001에서도 14회 만에 동일 검출).
- **최소 재현 입력**(`findings/FV01-NEW-01.json`): G0 행 2개(`investmentAmount` 10억·20억, 같은 `ownershipRef: G0`) + 자유 행 2개(각 10억), 총 4행.
- **차이**: 순서 A와 역순 B에서 상위 필드 중 `feasibleMaximumProof`·`components`만 다릅니다. `feasibleMaximumProof.assignmentByRow`에서 `ROW-02/ROW-03`의 가상 키 `unconstrained-max:1000000000#0`·`#1` 대응이 뒤바뀝니다.
- **원인(코드 근거)**: `shared.ts` `evaluateOwnershipInterpretationMaximum`이 자유 행 가상 최대 단위키를 `freeEntries` 순서(`index`)로 `unconstrained-max:${amount}#${index}`로 부여하고, 증거 행 `assignmentByRow`는 `rowRef` 기준 정렬되면서 같은 금액 자유 행 2건 이상일 때 `#index`↔`rowRef` 대응이 입력 행 순서에 의존합니다.
- **영향 판단**: 금액·상태·판정·비율 불변(`businessValuesEqual=true`). 증거 라벨의 `#index` 대응만 순서 의존인 **MINOR/INFO** 관찰이며, 제품 코드는 이번 작업에서 일절 수정하지 않았습니다(“절대 경계”). 향후 R16 후속에서 고친다면 가상 키를 `rowRef` 기반으로 만들거나 정렬 후 부여하는 방식이 후보입니다.

---

## 7. 고지·한계 (투명 기록)

1. **증명 아님**: fast-check 400,027회 + 완전열거 346,176건 + Z3 355건은 사전 정의 유한 공간·생성 분포에서의 반례 부재를 보여 줄 뿐, 모든 입력에 대한 수학적 증명이 아닙니다.
2. **다루지 않은 범위**: 개별(비공동) 행 합산·이름 대체 신원 중복(`AMBIGUOUS_ROW_IDENTITY`)·`amountStatus=HELD`·0원/미기재 행·`combinationCount>1024`·기본 예산 400,000 초과 대형 탐색·깊이 128 초과는 이번 속성 생성기의 주 대상이 아닙니다(개별 행·중복 이름 등은 기존 R16-A 회귀 F15-10·F15-11 참조).
3. **계약 해석**: 오라클·Z3는 `shared.ts` 주석과 R15/R16 회귀 시험에 명시된 업무 계약을 구현했고, 구현 내부의 정렬·가지치기·희소 히팅집합 로직은 복사하지 않았습니다.
4. **검증기 자체 교정 이력**: 초기 Z3 모델의 미사용 키 양수 허용으로 인한 과대 계산(44건) → 행→키 Bool 변수 제약 추가로 교정; 안전 정수 속성의 초기 오탐 1건(28회차) → 보류 경고에서 `feasibleMinProof.selectedUnitAmounts` 합 대조 속성으로 교정. 둘 다 제품 결함이 아닌 실증기 모델 오류로 분리 기록했습니다(상세 보고서 §4.7).
5. **R15-G 역방향 결과**: 격리 비교용이며 제품 저장소와 무관합니다.
6. **동봉 벤더 패키지**: `scripts/vendor/node_modules/`의 `fast-check 5.0.1`·`pure-rand 8.4.2`(MIT 라이선스 파일 포함, 63파일·539,625 B ≈ 0.54 MB)는 재현용으로 원본 그대로 게시했습니다(제외 없음).
7. **운영·제품 무변경**: 실증 중 제품 코드·패키지·CI·DB·외부 게시(깃허브 푸시·IAAS)는 수정·접촉 0건이며, 본 폴더 게시만 `hk #181844` 승인으로 별도 수행된 것입니다.

---

## 8. 폴더 구성과 검증

```text
dart-fv-01-r16g-pilot-20270101/
├─ 00-FV-MANIFEST.json                 (기계 판독 매니페스트 — 기준선 지문·결과 요약·파일 목록)
├─ 01-AUDIT-SUMMARY.md                 (이 문서)
├─ 00-DART-FV-01-REPORT.md             (상세 실증 보고서, 214줄)
├─ SHA256SUMS.txt                      (전수 체크섬 — 원본 99항목 + 제어 2파일 = 101항목, 자기 제외)
├─ build/shared_r16g.mjs · shared_r15g.mjs
├─ scripts/  (lib_fv01·run_*·make_*·z3_verify.py·build_bundles.sh·run_all.sh + vendor/node_modules)
├─ results/  (fastcheck 2종·reverse_r15g·exhaustive 2종·safe_integer·z3 2종·regressions·boundary_check)
├─ counterexamples/  (R15G-RP1 · R15G-RP5 최소 반례 JSON 2건)
├─ findings/FV01-NEW-01.json
└─ logs/  (각 실행 stdout/stderr 원본 10건)
```

- **전수 체크섬**: 폴더의 `SHA256SUMS.txt`는 원본의 99개 항목을 그대로 보존하고 제어 2파일 항목을 덧붙인 **101항목**입니다. 폴더 안에서 `sha256sum -c SHA256SUMS.txt` → **101/101 OK** (게시 폴더 총 102파일 = 체크섬 대상 101 + `SHA256SUMS.txt` 자신).
- **커밋 고정 `raw` URL 형식**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/dart-fv-01-r16g-pilot-20270101/<path>` (실제 `<COMMIT_SHA>`는 게시 커밋 SHA).
- **재현 명령**(상세 보고서 §6): `bash scripts/build_bundles.sh` → `bash scripts/run_all.sh 30000`, 개별 실행은 `node scripts/run_fastcheck.mjs --target r16g --runs 30000 --seed 20270101 --out results/fastcheck_r16g.json` 등. 스크립트는 `FV01_LAB`(기본 `/workspace/.tmp/dart_fv01_lab`)와 `FV01_BUNDLE_DIR` 환경변수를 사용합니다.

---

## 9. 외부 감사자 검토 요청 (의견 전용)

- 오라클(B)·Z3(C)가 구현한 업무 계약 해석이 `R16-G` 계약과 일치하는지, 공허한 통과(모든 입력 `HELD`/거부 등)가 아닌지
- 다루지 않은 범위(§7-2)와 계약 해석의 한계가 충분히 공개되었는지
- `FV01-NEW-01`의 영향 판단(경미 관찰 분류)이 타당한지, R16 후속 교정 후보가 적절한지
- R15-G 역방향 자동 발견 결과가 형식 검증·속성 기반 테스트 도입 판단의 근거로 충분한지

회신 형식은 자유이며, 본 실증은 **승인 요청이 아닌 검토 요청**(`approval_issued: false`, `operationalCutoverReady: false`)입니다.
