# DART-FV-02 격리 실증 요약 — 검증기 신뢰성 강화 및 업무 판정 확장 (R16-G · P01~P24 · M01~M28)

- **트랙**: `DART-FV-02` (외부 감사 `DART-FV-01-EXT-AUDIT-001` `v8.47-FV01-AUDIT` §11~12 요구사항 구현)
- **게시 폴더**: `rhk103/DART-` / `dart-fv-02-r16g-pilot-20270101/`
- **승인**: `#182069` — `① DART-FV-02 격리 실증 바로 착수 (MAJOR 6·MODERATE 3, P01~24·변이 M01~28) — 완료 시 rhk103/DART- 자동 게시 (추천)`
- **분류·경계**: `d03_fv_only: true` · `iaas_mixed: false` · `approval_issued: false` · `product_integration_approved: false` · `operationalCutoverReady: false`
- **무접촉 경계**: 제품 저장소(`/workspace/dart`, `rhk103/dart`), 제품 의존성/lockfile/CI, 운영 DB, `IAAS`, 기존 `DART-FV-01` 원본은 수정·접촉 0건. 모든 실행은 `env -i` + 격리 lab(`/workspace/.tmp/dart_fv02_lab`)에서만 수행했다.

> **핵심 결론**: 감사 §11~12의 필수 교정 9건(`EXT-FV01-01~09`)을 전부 구현·검증했고, 신규 속성 **FV02-P01~P24**(24/24 PASS, 실패 0), 검증기 변이 **FV-M01~M28**(28/28 KILLED, 생존 0), 완전열거 2층(ENUM-A 346,176건 + ENUM-B 조달금액 경계 1,874,745회 평가) 불일치 0, Z3 3자 대조 355건(Python 재도출 모델로 계산) 불일치·UNKNOWN·모델불일치 0, R15-G 기존 결함 검출 유지(RP1/RP5 동일 입력 재현 `EXPECTED_FAILURE_VERIFIED`, 완전열거 불일치 11,764건 동일 재현)을 확인했다. **R16-G에서 새 제품 수치·판정 결함은 발견되지 않았다**(이 결과는 사전 정의 유한 공간·생성 분포에서의 반례 부재이며 전칭 증명이 아니다).

---

## 1. 기준선과 지문 (실행 전 실제 SHA-256 결박, EXT-FV01-07)

| 항목 | 값 | 확인 |
|---|---|---|
| 감사 보고서 | `dart-fv-01-audit-reply-20270101.txt`, 1,643줄 | sha256 `1fbdbf54e41eb41189be0a0c75c34c7ee4a2ccc2f283a1ff89cbf91e4ad88eb4` 일치 |
| 제품 HEAD | `2d06f5234018261301610ca72474a69fda299223` | tree `95eee996c889d0c798efe51148efaf2d13bf49b8`, tracked/staged diff clean |
| R16-G 패치 | `cumulative-r16-from-head.patch` | sha256 `2bdcb5d51d49cca461617186887d6a313e94865dc468cf3e9c1c3c25dbcb6c43` 일치 |
| **R16-G 적용 tree** | `64f14524400ff3767cf0bda38ff7e7c264e79baa` | `git archive HEAD` → 패치 → `git write-tree` 결과 일치 |
| R16-G `shared.ts` | `035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f` | 일치 |
| R16-G 평가 번들 `build/shared_r16g.mjs` | sha256 `b8d3a126e7692a4836f67ba3d7d340b6d6de5a6322d9c0497cd2ebc45ce8c60b` | 경로 정규화 시 FV-01 기준 번들 `b8928ea2…`와 **바이트 동일** |
| R15-G 패치 | `cumulative-r15-from-head.patch` | sha256 `06d7e806f19b24255574464a77ec599444c1529539e3b54bd215cfffa250ccc4` 일치 |
| R15-G 적용 tree | `47270803319b5a5cdd2db4f98a2edac759aa18a8` | 신규 기록(FV-01은 미기록) |
| R15-G `shared.ts` | `df9e909a79fcb247652a2d4800da25c912d0989103553e5ea0d72df3e1007e1c` | 일치 |
| R15-G 평가 번들 | sha256 `18fe6b0a22310d5a089e1c1ac89e30b6c5b91b2ef28a81a58b2daba5b152af21` | 경로 정규화 시 FV-01 기준 번들 `1c875739…`와 **바이트 동일** |
| 도구 | Node `v22.14.0` · esbuild `0.25.12`(격리 도구 복사본) · fast-check `5.0.1`(동봉 vendor) · z3-solver `5.5.0` · Python `3.12.16` | |

- **번들 해시 차이의 원인**: esbuild는 번들 주석에 cwd 기준 경로(랩 디렉터리명 포함)를 새긴다. FV-01 기준 번들은 `…dart_fv01_lab…` 경로로 빌드됐고 FV-02는 `…dart_fv02_lab…` 경로로 빌드돼 바이트는 다르지만, **lab 경로 문자열만 정규화하면 sha256이 기준선 `b8928ea2…`/`1c875739…`와 정확히 일치**한다(`results/fingerprint_verification.json`, `logs/build_isolated_lab.log`). 제품 동봉 esbuild는 0.28.2였으므로 기준 번들 재현을 위해 FV-01이 쓴 0.25.12를 lab 도구 디렉터리에 독립 복사해 사용했다(기록: `esbuildToolVersion: 0.25.12`).
- **실행 전 지문 결박**: `verify_fingerprints_fv02.mjs`가 제품 HEAD·패치·shared.ts·번들(build 사본과 실제 import 사본)을 매 실행 전 대조하고 다르면 **exit 3(차단)**. 속성 러너·열거·회귀·변이 러너도 import 직전 실제 번들 파일의 SHA-256을 지문 파일과 대조한다(불일치 시 종료). 변이 FV-M25/M26에서 실제 차단(exit 3)을 재현했다.
- **격리(EXT-FV01-08)**: `git archive` → 독립 추출, `node_modules`는 **`cp -a` 독립 복사(하드링크 금지)** 후 `chmod -R a-w`. `verify_no_hardlinks.mjs`로 제품 42,583파일 ↔ lab 82,919파일, `tree_r16g` ↔ `tree_r15g`의 `(dev,inode)` 교차 **0건** 확인(`results/isolation_inode_check.json`). 실행은 `env -i`(PATH/HOME/FV02_*만 전달), DB/시크릿 env 미상속, `DATABASE_URL`은 러너가 `postgres://fv02:fv02@127.0.0.1:5499/fv02` 더미로 강제 덮어씀(`sensitiveEnvKeysPresent: []`).

---

## 2. `EXT-FV01-01~09` 교정 전후

| ID | 감사 지적(교정 전) | FV-02 교정(후) | 증거 |
|---|---|---|---|
| **01** | P5가 `DEFINITE_EXCESS/WITHIN → PROVEN_FEASIBLE` 필요조건만 검사. 업무 판정 정답 독립 검증 없음 | 독립 업무 판정기 `exactFundingOracle(min,max,funding)`(감사 참조안 그대로: min>f→DEFINITE_EXCESS, max≤f→WITHIN, 그 외 POSSIBLE_EXCESS) + `boundaryFundingAmounts`(min±1·max±1, 양수만). 속성 P07/P08/P09(판정·basis)·P10(±1 경계) 추가 | P07~P09 각 808/818/826 적용·0 실패, P10 1,135 적용·5,289 단언·0 실패. ENUM-B 경계 조달액 1,874,745회 평가 판정 불일치 0. 변이 M05/M06/M07/M09/M10 검출(우선 경로 P07·P08·P07/P08/P09·P10·P10) |
| **02** | 완전열거가 `fundingAmount=1` 고정, 일부 필드만 단언(실현성·판정·비율·증거·경계 누락) | **ENUM-A**(같은 24상태×2~4행 공간: 최소·최대 + 실현성 상태 + 최적화 상태 + 해석수 완료 + **배정 증거 W01~W12**)와 **ENUM-B**(같은 입력 공간 + 조달금액 경계 변환 → 판정·기준 + BigInt 비율)로 분리. 제품 함수는 조달액별로 별도 평가 | ENUM-A 346,176건(실현 333,216/불가능 12,960) 불일치 0, 증거 검증 666,432회 위반 0. ENUM-B 346,176건 × 경계 조달액 = 1,874,745회 평가, 판정 불일치 0·비율 불일치 0(경고 미발행·WITHIN 일치 139,254건 포함) |
| **03** | P1은 숫자만, P4 계열은 상대 비교만 — 배정 증거의 독립 재구성 없음 | `verifyFinancialWitness()` W01~W12(완전성·중복 배정 금지·선택 단위 존재·허용 후보 외 단위 금지·단위 금액 일치·**witness 합계=확정값**·미사용 단위 금지·원본/선택 금액 분리·가상 키 유일성·산술 실패 EXACT 누수 금지·증거 없는 EXACT 금지). P03/P04가 최소·최대 증거 각각 검증, P19가 원본/선택 금액 분리 | P03 1,178 적용(2,356 단언)·0 실패, P04 1,191 적용·0 실패. ENUM-A 666,432 증거 검증 위반 0. 변이 M04(W09)·M13(W06)·M14(W01)·M15(W04)·M16(W09)·M17(W08)·M20(W11)·M11(W11/W12) 검출 |
| **04** | 결과 미수집 시 `{failed:false,numRuns:0}` 기본값, 속성 실패가 종료 상태에 연결되지 않음 | `gate_fv02.mjs`: 상태 6종(PASS/FAIL/INCOMPLETE/ERROR/UNKNOWN/EXPECTED_FAILURE_VERIFIED), `validateCompletedRun`(누락→`MISSING_TEST_RESULT`, 실패→`PROPERTY_FAILED`, 0건·요청 불일치→`INCOMPLETE_TEST_RUN`, 중단→`INTERRUPTED_TEST_RUN`), 모든 러너가 게이트 실패 시 **exit≠0**, z3는 불일치·UNKNOWN·모델불일치 시 exit 1 | 변이 M22(수집 실패→INCOMPLETE), M23(0건/요청 미달/실패→예외 코드), M27(결과 파일 누락→INCOMPLETE), M28(무관 예외→FAIL) 전건 KILLED. `run_all_fv02.sh` 최종 종합 `RUN_ALL_OVERALL_RC=0`, 게이트 `overallStatus=PASS` |
| **05** | `if(!warning) return true`·경고 빈 배열 통과 등 공허한 합격 경로 | `expectedWarnings()`가 입력에서 **필수 경고 코드를 독립 산출**(개별 초과 건수·총액 경고 필요 조건·소유권 근거 상태·HELD·UNSAFE). P12는 필수 경고 누락, P13은 불필요 경고·정상 대조군(CONSISTENT·경고 0)을 검사. 속성별 `generated/applicable/asserted/skipped/failed`(+cleanControls)를 정확히 집계 | P12 1,200 적용·1,265 단언·0 실패, P13 1,200 적용·정상 대조군 400건·0 실패. 전체 24속성 generated 24,027 / applicable 20,823 / asserted 79,526 / skipped 3,204 / failed 0. 변이 M08(경고 전부 제거)→P12·P13 검출 |
| **06** | Z3 해석은 Python 재도출 모델이 아니라 Node 모델로 계산, 모델 불일치는 기록만 | `z3_verify_fv02.py`: **`solve_case(py_model)`만 사용**(`solvedWith="PYTHON_DERIVED_MODEL"`), Node↔Python 모델 불일치는 별도 필수 실패(`modelDerivationMismatchCount`), Z3 UNKNOWN은 실패(합격 처리 금지), exit 1 | 355건(가능 342/불가능 13) UNKNOWN 0·3자 불일치 0·모델불일치 0·oracle-shared 불일치 0(2.16s). 변이 M24(Z3 UNKNOWN/Node모델/모델불일치를 합격 처리)→게이트 FAIL. P24 7/7 단언 통과, 모델 한 항목 변조 시 불일치 검출 자기시험 포함 |
| **07** | 실행 시 실제 읽은 소스·번들 SHA 산출 없이 사전 정의 SHA 문자열 기록, 오래된 격리 폴더 재사용 위험 | `build_isolated_lab.sh`가 제품 HEAD→패치 sha→적용 tree→shared.ts→esbuild 번들(0.25.12)→정규화 기준선 대조까지 **어느 하나라도 다르면 즉시 중단**. `verify_fingerprints_fv02.mjs`가 매 실행 전 현재 값 재대조, 결과 JSON에 실제 번들 sha256 기록 | `results/fingerprint_verification.json` PASS(8/8 지문 일치). 변이 M25(소스 지문 불일치)·M26(번들 교체)→게이트 `BLOCKED_FINGERPRINT_MISMATCH` + CLI exit 3 |
| **08** | `cp -al` 하드링크 격리, `process.env.DATABASE_URL ||=` 기존 env 상속 | 하드링크 금지·`cp -a` 독립 복사·`chmod -R a-w`·inode 교차 0 검증, `env -i` 실행 + 러너가 더미 `DATABASE_URL` **명시 덮어쓰기**, 시크릿 env 키 0 확인 기록 | `results/isolation_inode_check.json` `hardlinkFree=true`(교차 0), `properties_fv02.json.envIsolation.sensitiveEnvKeysPresent=[]` |
| **09** | 비율 기대값이 `Math.round(v*10)/10` 부동소수점, 제품 최소·최대 필드 재사용 | BigInt 정수 산술 `percentTenthsHalfUp(amount,funding)`(0.1% 단위 사사오입, `r*2>=f`), 제품 비율 필드를 0.1% 정수로 변환해 대조. P11 + ENUM-B | P11 829 적용·8,210 단언·0 실패, ENUM-B 비율 불일치 0(1,874,745회). 변이 M21(반올림 +0.1%p)→P11 검출 |

---

## 3. FV02-P01~P24 결과 (fast-check 5.0.1 시드 20270101, 속성당 1,200 생성 / 결정적 경계 스위트 포함)

| ID | 속성 | generated | applicable | asserted | skipped | failed |
|---|---|---:|---:|---:|---:|---:|
| FV02-P01 | 정확 최소값 일치 | 1,200 | 1,184 | 1,184 | 16 | **0** |
| FV02-P02 | 정확 최대값 일치 | 1,200 | 1,200 | 1,200 | 0 | **0** |
| FV02-P03 | 최소 증거 실현 가능(독립 재구성) | 1,200 | 1,178 | 2,356 | 22 | **0** |
| FV02-P04 | 최대 증거 실현 가능(독립 재구성) | 1,200 | 1,191 | 2,382 | 9 | **0** |
| FV02-P05 | 실현 불가능 상태(확정 판정 금지) | 1,200 | 847 | 847 | 353 | **0** |
| FV02-P06 | 미입증 상태(확정 판정 금지) | 1,200 | 744 | 4,464 | 456 | **0** |
| FV02-P07 | 최대 이하 판정(WITHIN) | 1,200 | 808 | 1,616 | 392 | **0** |
| FV02-P08 | 최소 초과 판정(DEFINITE_EXCESS) | 1,200 | 818 | 1,636 | 382 | **0** |
| FV02-P09 | 범위 내 조달액(POSSIBLE_EXCESS 계약) | 1,200 | 826 | 1,652 | 374 | **0** |
| FV02-P10 | ±1원 경계(비교 연산 정확) | 1,200 | 1,135 | 5,289 | 65 | **0** |
| FV02-P11 | 비율 계산(정수·유리수 독립 기준 일치) | 1,200 | 829 | 8,210 | 371 | **0** |
| FV02-P12 | 경고 존재 의무(필수 경고 누락 0) | 1,200 | 1,200 | 1,265 | 0 | **0** |
| FV02-P13 | 불필요 경고 방지(정상 대조군 유지) | 1,200 | 1,200 | 1,200 | 0 | **0** (정상 대조군 400) |
| FV02-P14 | HELD 누수 금지(확정값 혼입 0) | 1,200 | 1,123 | 3,570 | 77 | **0** |
| FV02-P15 | 정상값 보존(무관한 정상값 손실 0) | 1,200 | 1,097 | 2,194 | 103 | **0** |
| FV02-P16 | 0원과 미기재 분리(계약 준수) | 1,200 | 1,046 | 4,335 | 154 | **0** |
| FV02-P17 | 개별·공동 혼합(중복·누락 0) | 1,200 | 857 | 2,571 | 343 | **0** |
| FV02-P18 | 행 식별자 충돌(임의 병합 금지) | 6 | 6 | 6 | 0 | **0** |
| FV02-P19 | 원본·선택 금액 분리(증거 필드 정확) | 1,200 | 1,113 | 4,728 | 87 | **0** |
| FV02-P20 | 동일 자유 금액 다중성(가상 키 중복 금지) | 1,200 | 1,200 | 2,400 | 0 | **0** |
| FV02-P21 | 순열 불변(업무 및 증거 계약 충족) | 1,200 | 1,200 | 26,400 | 0 | **0** |
| FV02-P22 | 탐색 예산 경계(미완료 확정 금지) | 11 | 11 | 11 | 0 | **0** |
| FV02-P23 | 대형 해석 조합(안전 강등) | 3 | 3 | 3 | 0 | **0** |
| FV02-P24 | 모델 재도출 독립성(불일치 시 실패) | 7 | 7 | 7 | 0 | **0** |
| **합계** | 24속성 | **24,027** | **20,823** | **79,526** | **3,204** | **0** |

- **skipped = not applicable**: 예컨대 P05는 생성 입력이 실제로 실현 불가능일 때만(847/1,200), P24는 Z3 결과 파일 단위 7개 단언이 적용된다. `applicable=0인 속성 없음`(공허한 합격 차단 확인).
- **P22 경계 실측**: 예산 N-1 → `CONSERVATIVE_ONLY`·`PARTIAL_BUDGET_ABORTED`·`SEARCH_BUDGET_EXCEEDED`·비EXACT, N·N+1 → `COMPLETE`·`EXACT`·오라클 일치. 상한 399,999/400,000/400,001/500,000 → `searchBudgetWasCapped`(false/false/true/true)·`searchBudget`(399999/400000/400000/400000). 깊이 127/128/129행 → 깊이 관측 127/128/129, 128 이하는 예산 소진 안전 강등(EXACT 없음), 129는 `RECURSION_DEPTH_EXCEEDED`·`PARTIAL_RECURSION_DEPTH_ABORTED`·모호코드 `OWNERSHIP_COVER_RECURSION_DEPTH_EXCEEDED`.
- **P23 조합 경계**: 1,023·1,024 → `COMPLETE`·`EXACT`·오라클 최소/최대 일치(accepted 1023/1024), 1,025 → `COMBINATION_LIMIT_EXCEEDED`·`NOT_RUN`·`CONSERVATIVE_ONLY`·`RELAXED_UPPER_BOUND`·`NOT_ESTABLISHED`·`UNKNOWN`.
- **P18 충돌 6건**: 중복 물리 키/중복 이름의 미확정 행은 `AMBIGUOUS_ROW_IDENTITY`·`CONSERVATIVE_ONLY`·`UNKNOWN`·`NOT_RUN`으로 강등(임의 병합 금지), 확정 단위·개별 행의 중복 키는 두 주장을 합치지 않고 보존(동일 금액 단위 1회 집계·다른 금액은 충돌 보존·개별 행 합산).
- **P21 순열**: 업무 값·모호 코드 불변 + 두 순서 모두 증거 검증 통과 + `#index` 제거 정규화 배정 동일. **원본 P4b(가상 키 #index 포함 완전 비교)는 삭제하지 않고 기록**: 1,200건 중 1,183건 동일, **17건 순서 의존(FV01-NEW-01 그대로 재현)** — 합격 기준이 아닌 보존 관찰로 분리(`p4bRawObservation`).
- 근거: `results/properties_fv02.json`, `logs/properties_fv02.log`.

---

## 4. 완전열거 2층 (EXT-FV01-02)

| 층 | 대상 | 건수 | 결과 |
|---|---|---:|---|
| ENUM-A n=2 | 24² = 576 | 576 실현 | 불일치 0 · 증거검증 1,152 위반 0 |
| ENUM-A n=3 | 24³ = 13,824 | 실현 13,680 / 불가능 144 | 불일치 0 |
| ENUM-A n=4 | 24⁴ = 331,776 | 실현 318,960 / 불가능 12,816 | 불일치 0 |
| **ENUM-A 합계** | 최소·최대·실현성·최적화 상태·해석수 완료·**증거 W01~W12** | **346,176** | **불일치 0 · 증거 검증 666,432회 위반 0** |
| ENUM-B n=2/3/4 | 같은 입력 공간 + 조달금액 경계 변환(min−1,min,min+1,max−1,max,max+1; 양수만) → 판정·기준·BigInt 비율 | **346,176 입력 · 경계 평가 1,874,745회** | **판정 불일치 0 · 비율 불일치 0** (경고 미발행·WITHIN 일치 139,254건) |

근거: `results/exhaustive_fv02.json`, `logs/exhaustive_fv02.log` (총 65.97초).

---

## 5. Z3 3자 대조 (Python 재도출 모델로 계산)

| 항목 | 값 |
|---|---|
| 도구 | z3-solver 5.5.0(python z3py) · `solvedWith: PYTHON_DERIVED_MODEL` |
| 케이스 | 355건(명시 회귀 5 + 결정적 랜덤 350: random 150·bucket 100·legacy 60·free 40) |
| 결과 | 가능 342 · 불가능 13 · **UNKNOWN 0** · 3자 불일치 0 · oracle↔shared 불일치 0 · **모델 재도출 불일치 0** · 2.16초 |
| 게이트 | `unknownCases>0` 또는 불일치·모델불일치 시 exit 1 (`Z3_GATE=PASS` 확인) |

근거: `results/z3_cases_fv02.json`, `results/z3_results_fv02.json`, `logs/z3_verify_fv02.log`.

---

## 6. 명시 회귀 · R15-G 대조군

| 반례 | 오라클 | R16-G | R15-G |
|---|---|---|---|
| FIN-X15-01 (자유 90 + 제약 90×2, 조달 200억) | 90억 / 270억 | 90억 / **270억** EXACT, POSSIBLE_EXCESS | 90억 / **180억**, WITHIN |
| FIN-X15-02 (자유 40+50 + 제약 90×2) | 180억 / 270억 | 180억 / 270억 EXACT | 180억 / 180억 |
| EXT-R13-02 쌍별 겹침 90억×3셀, 조달 120억 | 180억 / 270억 | DEFINITE_EXCESS | 동일 |
| F14-09 3버킷×2키 불가능 | 불가능 | PROVEN_INFEASIBLE·CONSERVATIVE_ONLY·UNCONFIRMED·UNKNOWN | UNKNOWN(수용 0) |
| F15-12 legacy G-L{70,90}+자유 90 | 90억 / 180억 | EXACT, WITHIN | 동일 |
| F15-09 혼합 산술 실패(4.5e15·5e15 + 4.5e15) | min 9e15 / max 9.5e15 | minProof EXACT·accepted 1·arithmetic 1, 최대 null·UNCONFIRMED·UNSAFE_INTEGER_SUM, UNKNOWN | 최대 9e15 과다확정·UNKNOWN |

- 명시 회귀 6건 전건 기대 충족(`allExpectationsMet=true`).
- **FV-01 최소 반례 2건 동일 입력 재현**(`counterexamples/`의 입력 SHA-256 기록):
  - `R15G-RP1`(자유 10억 + 같은 셀 제약 2행 10억): R15-G 최대 20억(과소·EXACT) vs 오라클 30억 / R16-G 30억 EXACT·증거 검증 통과 → `EXPECTED_FAILURE_VERIFIED`.
  - `R15G-RP5`(같은 셀 2행 10억, 예산 1, 조달 1원): R15-G `DEFINITE_EXCESS`·수용 0 vs R16-G `UNKNOWN`·`NOT_ESTABLISHED`·accepted 0·`SEARCH_BUDGET_EXCEEDED` → `EXPECTED_FAILURE_VERIFIED`.
- **R15-G 완전열거 대조군 재현**: 같은 24상태 공간 n=2/3/4 → 불일치 **0 / 180 / 11,584 = 11,764건**(FV-01 기록 11,764과 정확히 동일) → 기존 결함 검출 유지 확인. R16-G는 0건.
- 근거: `results/regressions_fv02.json`, `logs/regressions_fv02.log`.

---

## 7. 검증기 자체 변이 FV-M01~M28 — 28/28 KILLED · 생존 0

코퍼스: 결정적 20입력(계약 범주 전부: 자유·충돌·0원·미기재·HELD·혼합·안전정수·불가능·행신원 충돌) × 문맥 161(경계 조달액·경고 강제·정상·예산 1/2) + 충돌 6건.
M01~M21은 실제 R16-G 출력을 변이 래퍼로 오염시켜 P01~P21 전 속성을 실행, M22~M28은 게이트 함수에 변이 입력을 넣어 거부를 확인했다. `우선 검출 경로`는 감사 표의 의도된 오류를 정면으로 잡아야 할 속성이며 전건 검출됐다.

| ID | 의도적 오류 | 결과 | 우선 검출 경로 | 함께 검출(Witness 규칙 등) |
|---|---|---|---|---|
| FV-M01 | 최대금액 1원 감소 | KILLED | FV02-P02 ✓ | P01·P04, W06 |
| FV-M02 | 최소금액 1원 증가 | KILLED | FV02-P01 ✓ | P02·P03, W06 |
| FV-M03 | 자유 행 하나 제외 | KILLED | FV02-P02 ✓ | P04, W06 |
| FV-M04 | 동일 금액 자원 중복 사용 | KILLED | FV02-P04 ✓ | W09·W06 |
| FV-M05 | 모든 실현 가능 입력 WITHIN | KILLED | FV02-P07 ✓ | P08·P09·P10 |
| FV-M06 | 모든 실현 가능 입력 DEFINITE_EXCESS | KILLED | FV02-P08 ✓ | P07·P09·P10 |
| FV-M07 | 모든 입력 UNKNOWN | KILLED | FV02-P07/P08/P09 ✓ | P10 |
| FV-M08 | 모든 경고 제거 | KILLED | FV02-P12 ✓ | P13·P18 |
| FV-M09 | 초과 비교 `>`→`>=` | KILLED | FV02-P10 ✓ | P08, P07 |
| FV-M10 | 범위 상한 `<=`→`<` | KILLED | FV02-P10 ✓ | P09 |
| FV-M11 | 탐색 중단 후 확정값 반환 | KILLED | FV02-P06 ✓ | W11·W12·W01 |
| FV-M12 | 미입증 상태 PROVEN_FEASIBLE 승격 | KILLED | FV02-P06 ✓ | P01/P02 |
| FV-M13 | 실제 최대와 증거 합 불일치 | KILLED | FV02-P04 ✓ | W06 |
| FV-M14 | 증거 행 하나 삭제 | KILLED | FV02-P03 ✓ | W01 |
| FV-M15 | 허용되지 않은 단위 배정 | KILLED | FV02-P03 ✓ | W04·W08 |
| FV-M16 | 가상 단위 키 중복 | KILLED | FV02-P04 ✓ | W09·W07 |
| FV-M17 | 원본 주장액을 선택액으로 덮어쓰기 | KILLED | FV02-P19 ✓ | W08 |
| FV-M18 | HELD 금액 확정값 혼입 | KILLED | FV02-P14 ✓ | P01/P02 |
| FV-M19 | 정상 확정값 무조건 삭제 | KILLED | FV02-P15 ✓ | W01·W06·W12 |
| FV-M20 | 안전 정수 초과 EXACT 표시 | KILLED | FV02-P04 ✓ | W11·W12 (적용 문맥 25) |
| FV-M21 | 비율 반올림 오류 | KILLED | FV02-P11 ✓ | — |
| FV-M22 | 결과 수집 실패 | KILLED | GATE `classifyCompletedRun(null/0건)`→INCOMPLETE | — |
| FV-M23 | 시험 실행 0건 | KILLED | GATE `validateCompletedRun`→INCOMPLETE_TEST_RUN/PROPERTY_FAILED | — |
| FV-M24 | Z3 UNKNOWN을 합격 처리 | KILLED | GATE `evaluateZ3Summary`→FAIL(UNKNOWN/Node모델/모델불일치) | — |
| FV-M25 | 소스 지문 불일치 | KILLED | GATE `verifyFingerprints`→BLOCKED + CLI **exit 3** | — |
| FV-M26 | 평가 번들 교체 | KILLED | GATE `verifyFingerprints`→BLOCKED + CLI **exit 3** | — |
| FV-M27 | 필수 시험 결과 파일 누락 | KILLED | GATE `checkRequiredFiles`→INCOMPLETE | — |
| FV-M28 | 기대 실패 대신 무관한 예외 | KILLED | GATE `verifyExpectedFailure`→FAIL(정상 기대 실패만 EXPECTED_FAILURE_VERIFIED) | — |

- 생존 변이 0 → 동등 변이로 설명해야 할 항목 없음. 변이 주입이 한 번도 적용되지 않은 문맥은 없음(모든 OUTPUT 변이 `appliedContexts>0`).
- 근거: `results/mutations_fv02.json`, `logs/mutations_fv02.log`.

---

## 8. `FV01-NEW-01` 조사 (제품 코드 무수정)

- **조사 방법**: R16-G 트리의 `artifacts/api-server/src`·`lib`·`artifacts/dart-admin/src`·`tests`에서 `assignmentByRow`·`selectedUnitAmounts`·`selectedUnitKeys`·`unconstrained*`·`unitAmountClaims` 소비처 전수 grep(테스트·node_modules 제외).
- **결과**: 히트 **35건 전부 `artifacts/api-server/src/routes/admin/shared.ts` 단일 파일**(정의·구성·정렬뿐). **DB 스키마 0·텔레그램 렌더러 0·관리자 UI 0·다른 서버 라우트의 직접 소비 0**. 경고 페이로드(`financialConsistencyConflicts`)를 응답에 싣는 라우트는 `routes/admin/power-map.ts`·`routes/admin/reports.ts` 2개(오류 응답 진단용 JSON 전달이며 증거 필드를 읽거나 저장/식별자로 쓰지 않음). 저장 표지(`buildServerFinancialConsistencyMarker`)는 경고 `identity` 문자열·다이제스트만 보존하며, `identity` 구성에 가상 단위키는 들어가지 않는다.
- **재현**: FV-01 최소 반례 입력 그대로 — 순서 A/B에서 `feasibleMaximumProof.assignmentByRow`의 자유 행 가상 키 `#index` 대응만 뒤바뀜(ROW-02/03: `#0/#1` ↔ `#1/#0`), 금액·상태·판정·비율 동일.
- **정규화 이전 유일성·참조 무결성**: 두 순서 모두 `selectedUnitAmounts` 키 중복 0, 배정 `unitKey` 참조 누락 0, 가상 키 `#index` 유일 → **정규화 전에 먼저 검증하고 그 뒤에만 `#index` 제거 정규화 비교**(P20·P21 내장, W09). 정규화 배정 동일·증거 검증(W01~W12) 두 순서 모두 통과.
- **판정**: 가상 키는 admin API 오류 응답의 진단 증거(JSON)로만 노출되며 영속 식별자·중복 방지 키·변경 감지 키로 사용되지 않는다 → **MINOR 유지**(금액·상태·판정 불변). 제품 교정은 별도 승인 사항.
- **원본 P4b 보존**: P21에서 가상 키 `#index` 포함 완전 비교를 합격 기준과 분리해 계속 기록(1,200건 중 17건 순서 의존 재현 — FV01-NEW-01 그대로).
- 근거: `findings/FV01-NEW-01-investigation.json`, `logs/investigate_new01.log`.

---

## 9. 실행 자원 (시간·메모리·디스크)

| 항목 | 값 |
|---|---|
| 속성 스위트(24속성, fast-check 1,200/속성 + 결정적 경계) | 2.12초 (24,027 생성 · 79,526 단언) |
| 완전열거 ENUM-A + ENUM-B | 65.97초 (ENUM-A 12.7초 + ENUM-B 49.8초) |
| Z3 3자 대조 355건 | 2.16초 |
| R15-G 완전열거 대조 포함 회귀 스위트 | 12.73초 |
| 변이 28건 | 7초 (161 문맥 × 속성 세트 × 21 변이 + 게이트 7) |
| 게스트 메모리 | 총 4,120,363,008 B · 여유 2,909,274,112 B (실행 시점) |
| 디스크 | `/workspace` 여유 232.8 GB |
| 패키지(게시 폴더) | 최종 파일 수·용량은 `00-FV02-MANIFEST.json`의 `fileCount`·`files` 참조(게이트 집계 시점 106파일 · 8,165,527 B, 요약·매니페스트·체크섬 추가 전) |
| 격리 lab(`/workspace/.tmp/dart_fv02_lab`) | 86,390파일 · 910,970,034 B (독립 복사 — 하드링크 0, 제품과 inode 공유 0) |

---

## 10. 투명 고지 · 한계 · 후속 권고

1. **증명 아님**: 완전열거 346,176건×2층 + fast-check 24,027건 + 변이 28건은 사전 정의 유한 공간·생성 분포에서의 반례 부재·검출력 확인이며, 임의 크기 모든 입력의 알고리즘 증명이 아니다(Lean/LemmaScript 도입은 범위 밖 그대로).
2. **계약 해석 공유 위험(잔여)**: 독립 오라클·Z3·witness 검증기는 `shared.ts` 주석·계약 불변식(`validateAmountStatusConsistency`)·R15/R16 회귀에서 문서화된 규칙만 구현하고 구현 내부(가지치기·희소 히팅집합)는 복사하지 않았지만, "무엇을 정답으로 볼지"의 업무 해석은 여전히 제품과 같은 출처에 기댄다. Z3 모델은 Python이 입력에서 독립 재도출해 계산하고 불일치 시 실패하도록 강화했다(EXT-FV01-06 교정). 완전한 계약 출처 독립성(공시 원문→계약 명세)은 후속 과제다.
3. **계약 밖 입력 관찰(제품 결함 아님)**: `amountStatus=HELD` 행에 숫자 `investmentAmount`가 함께 오는 상태는 저장 전 불변식(`validateAmountStatusConsistency` ②: 보류 행의 investmentAmount는 null이어야 함)에서 거부되는 계약 밖 입력이다. 그런 객체를 `assessFinancialConsistency`에 직접 넣으면 숫자 금액이 합계에 반영되고 joint는 `JOINT_UNIT_AMOUNT_HELD` 모호 코드로 표시된다(탐침 확인). FV-02의 HELD 속성(P14/P15)은 계약 형태(HELD + null + amountCandidates 후보)로만 생성·검증했고, 계약 밖 형태는 결함으로 계상하지 않았다.
4. **P05/P06·P22 적용 범위**: P06은 예산 중단 문맥(예산 1·2·3·5·8·13)에서 744건 적용; 깊이 127/128은 깊이 한도(128) 안이지만 최대 탐색이 기본 예산 400,000을 소진해 `SEARCH_BUDGET_EXCEEDED`로 안전 강등됐고(EXACT 없음), 깊이 한도 자체의 경계(129에서 `RECURSION_DEPTH_EXCEEDED`)를 확인했다. 즉 깊이 127/128에서 "정상 완료"를 기대한 것이 아니라 "확정 승격 금지"를 단언했다.
5. **R15-G 역방향 검출**: FV-02에서는 fast-check 무작위 재발견(5회/3회)을 새로 돌리지 않고, FV-01이 보존한 **동일 최소 입력 재현**(`EXPECTED_FAILURE_VERIFIED`)과 **R15-G 완전열거 11,764건 동일 재현**으로 검출 유지 확인을 했다. R15-G 호환 판정기는 누락 상태 필드를 수용 해석 수로 대체하는 별도 판정기라는 감사 지적(§4.2)을 그대로 반영해 R16-G 판정 함수와 동일시하지 않는다.
6. **비율 정책**: BigInt 사사오입(half-up) 기준은 감사 참조안이다. 39,492건 탐침 + ENUM-B 1,874,745회에서 제품의 float 반올림과 불일치 0이었고, 절사·반올림 정책 변경은 제품 계약 사항으로 남긴다.
7. **변이 문맥**: M20(안전 정수 초과 EXACT 표시)은 안전 정수 입력 문맥 25개에서만 주입됐고 그 문맥에서 W11·W12로 검출됐다. 변이 코퍼스는 결정적 20입력으로 제한되므로 "변이 28/28 KILLED = 모든 가능한 코드 변경 검출"을 뜻하지 않는다.
8. **후속 권고**: ① 이 검증기 세트(FV-02)를 D-03 후속 후보(R17+ 신규 기준선)에 대해 별도 기준선 이름으로 재실행(기존 결과와 혼합 금지). ② `FV01-NEW-01` 제품 교정(가상 키를 `rowRef` 안정 식별자 기반으로)은 별도 승인·별도 작번. ③ 계약 출처 독립성(공시 원문→독립 명세 문서화 및 명세↔제품↔오라클 3자 추적표) 강화. ④ API·관리자·웹·Telegram 표현 일치·저장 후 재조회 의미 보존·복수 사건 간 금액 혼입·정정 전후 금액 혼재는 아직 자동 생성 대상이 아니다(감사 §9 우선순위 그대로 후속).

---

## 11. 폴더 구성

```text
dart-fv-02-r16g-pilot-20270101/
├─ 00-FV02-MANIFEST.json        (기계 판독 매니페스트 — 기준선 지문·게이트·결과 요약·파일 목록·경계 깃발)
├─ 01-AUDIT-SUMMARY.md          (이 문서)
├─ SHA256SUMS.txt               (자기 제외 전 파일 체크섬)
├─ build/shared_r16g.mjs · shared_r15g.mjs
├─ scripts/  (build_isolated_lab.sh · verify_no_hardlinks.mjs · lib_fv02_core.mjs · lib_fv02_witness.mjs ·
│             lib_fv02_gen.mjs · lib_fv02_props.mjs · lib_fv02_mutants.mjs · gate_fv02.mjs ·
│             verify_fingerprints_fv02.mjs · run_properties_fv02.mjs · run_exhaustive_fv02.mjs ·
│             make_z3_cases_fv02.mjs · z3_verify_fv02.py · run_regressions_fv02.mjs ·
│             run_mutations_fv02.mjs · investigate_new01_fv02.mjs · scan_safety_fv02.mjs ·
│             make_gate_summary_fv02.mjs · make_manifest_fv02.mjs · run_all_fv02.sh · vendor/…)
├─ results/  (fingerprint_verification · isolation_inode_check · properties_fv02 · exhaustive_fv02 ·
│             z3_cases_fv02 · z3_results_fv02 · regressions_fv02 · mutations_fv02 · safety_scan_fv02 · gate_summary_fv02)
├─ findings/FV01-NEW-01-investigation.json
└─ logs/     (각 단계 stdout/stderr 원문 · build_isolated_lab · run_all_fv02)
```

- **재현 순서**: `bash scripts/build_isolated_lab.sh`(lab 새로 구축·지문 결박) → `bash scripts/run_all_fv02.sh 1200`(지문 검증 → Z3 → 속성 → 완전열거 → 회귀 → 변이 → NEW01 조사 → 안전 스캔 → 게이트 집계). 모든 단계는 `env -i` 환경에서 실행한다.
- **안전 스캔**: `PASS_0_HITS` (실 민감정보 0건; 무해 분류 24건 = 로컬 더미 DSN 13·해시 부분문자열 7·경계 표지 문구(`iaas_mixed: false`·무접촉) 3·`.invalid` 자리표시 이메일 1, 근거는 `results/safety_scan_fv02.json`).
