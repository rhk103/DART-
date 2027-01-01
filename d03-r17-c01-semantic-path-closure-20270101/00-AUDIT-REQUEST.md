# D-03 P2-R17 C01 의미 경로 마무리·하네스 격리 — 외부 독립 재검토 요청서 (`EXT-R17-C01` · `EXT-TF-01` · `EXT-TF-02`)

- **case_id**: `D03-R17-C01-CLOSURE-001`
- **대상 감사 의견**: `v8.54-R17-TARGETED-REAUDIT` (`D03-R17-TARGETED-FIX-001` · `/workspace/downloads/d03-v854-r17-targeted-reaudit-reply-20270101.txt` · 2,894줄 · sha256 `aee6de576816a2d08f5d675644857473d457a4a11f43938af38813bce73fca43` · 기준 시각 2027-01-01 13:53:09 KST · 대상 커밋 `da2174d87b5ae304aea4c9ce5cda9729d6a20292`)
- **선행 감사 결론**: `CONDITIONAL` — `EXT-R17-B01`·`EXT-R17-C02` 핵심 종결 권고, `EXT-R17-C01` 은 좁은 잔여 보완(`EXT-TF-01`) + 검증 하네스 격리(`EXT-TF-02`) 후 종결 권고. 대형 `P2-R18`·`FV-03`·신규 검증 플랫폼 비권고.
- **작성**: 2027-01-01 (Asia/Seoul)
- **상태**: **`approval_issued: false`** · **`operationalCutoverReady: false`** — 이 문서는 **감사 의견 요청서**이며 어떤 승인서·합격 판정도 아니다. 기술 승인·제품 반영·운영 배포의 승인 권한은 사용자 `HK` 단독이다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — `D-03` 전용, `IAAS` 무접촉.
- **제품 기준선(무수정)**: R17-G 격리 후보 tree **`d98fa61f623b9381c7f5689dc76ec7eb84b0a403`** · 누적 패치 `48682700aeca4226e72cfc690c335f51786daf369c2dbeb34bdc1c680559d076` · `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` (전후 동일) · **제품 코드 diff 0.**
- **게시 위치**: `rhk103/DART-` `main` · `d03-r17-c01-semantic-path-closure-20270101/` (커밋 고정 `raw` 링크는 게시 보고에 기재)
- **선행 D-03 커밋**: `da2174d87b5ae304aea4c9ce5cda9729d6a20292` (`d03-r17-targeted-fix-b01-c01-c02-20270101/`)

---

## 0. 자기완결 안내

이 패키지 하나로 v8.54 가 요구한 최소 후속 2묶음(`EXT-TF-01` C01 의미 경로 · `EXT-TF-02` 하네스 격리)과 기존 매트릭스 연결을 확인할 수 있습니다.

1. `SHA256SUMS.txt`(자기 제외) 검증: `cd d03-r17-c01-semantic-path-closure-20270101 && sha256sum -c SHA256SUMS.txt`
2. 요청 산출물 6종:
   - `01-C01-SOURCE-PATH-DELTA.md` — 원래 업무 객체 → 관측 경로 대조, **79요구 전수 정정표**(v3 수정 전 ↔ v4 수정 후)
   - `02-C01-SEMANTIC-RECHECK.json` — `original_semantic_path_mismatches: 0` · `unmapped: 0` · `duplicate: 0` · 요구 `158/158` · 관계 `4/4` · 관측 `24/24` · 추가 표적 케이스 `10/10`
   - `03-HARNESS-ISOLATION-PROOF.json` — 하네스 스크래치 경로 격리 11/11 (사전 존재 중단 · 병렬 충돌 · 기존 증거 보존 · 격리 전체 재실행)
   - `04-LEGACY-MATRIX-LINK.json` — 기존 R17-G 매트릭스 연결 `3,348/3,348` · `36/36` · `324/324` · `40/40` · 오류 0
   - `05-TARGETED-DELTA.patch` — 검증 자산만 변경한 delta (`git apply` 로 이전 패키지 복사본에 적용)
   - `SHA256SUMS.txt` — 자기 제외 전 파일 지문
3. 보조 자료:
   - `patched-package/` — delta 적용 후의 검증 자산 사본(코드·계약·시험 스크립트). `05-TARGETED-DELTA.patch` 적용 결과와 파일별 동일함을 확인.
   - `evidence/c01-counterexample-verification-v4.json` — C01 반례 21케이스(기존 11 + 추가 표적 10) 전건 결과
   - `evidence/c01-h27-h30-evaluation-v4.json` — 저장 관측 재평가(158/158 · 4/4 · 24/24 · 위반 0)
   - `evidence/b01-isolated-run-verification.json` · `evidence/c02-isolated-run-verification.json` — 격리 작업장에서의 전체 재실행 결과(23/23 · 18/18)
   - `evidence/product-unchanged-proof.json` — 제품 무변경 확인(제품 추적 파일 수정 0 · `/workspace/dart` HEAD/tree/status 전후 동일)
   - `evidence/sensitive-scan.json` — 민감정보 사전 스캔 `PASS_0_HITS`
   - `evidence/logs/` — 각 검증 실행 로그

---

## 1. 이번 요청 범위 — v8.54 최소 후속 2묶음만

v8.54 는 **제품 금융 알고리즘 변경이나 전체 HTTP 스위트 재구축을 요구하지 않았고**, 다음 두 묶음만 권고했습니다.

| 묶음 | 원 감사 ID | 요청 내용 |
|---|---|---|
| A | `EXT-TF-01` (MAJOR) | C01 금융 관측의 원래 업무 객체·필드 경로 차이(최소 8요구) 교정 + **기존 저장 관측 재평가**(HTTP 재실행 불필요) |
| B | `EXT-TF-02` (MAJOR) | B01/C02 검증 하네스의 고정 스크래치 경로 덮어쓰기·삭제 위험 제거(전용 격리 또는 명시적 중단) |

- **재실행 범위**: C01 관측은 **기존 저장 관측값(이전 커밋 `da2174d8` 패키지 `c01-http-observation/results/rerun/` 6파일)만 재사용**했습니다. HTTP·Node·DB54·Chromium 스위트를 다시 돌리지 않았습니다(`httpRerun: false`).
- **변경 범위**: `rhk103/dart` 추적 파일 0 · 운영 DB 접촉 0 · 실제 텔레그램 발송 0 · `IAAS` 미혼합.
- **v8.54 비차단 MINOR**는 아래 §5와 같이 후속 백로그로 분리했으며, 이번 범위에서 안전 경계·판정 기준을 낮춘 항목은 없습니다.

---

## 2. `EXT-TF-01` — C01 관측 의미 경로 교정 (v8.54 §5·§16.2-A)

### 2.1 결함 확인

v3 계약 생성기(`build_h27_h30_observation_contract.py`)의 전역 `FIELD_MAP` 이 `st`·`fState`·`oState` 를 원래 시험 조건의 업무 객체와 다른 계층으로 매핑했습니다.

| 구분 | 원래 R17-C v2 조건 | v3 판정 경로(수정 전) | v4 판정 경로(수정 후) |
|---|---|---|---|
| FIN-H27 C1·C2 `st` | `w?.feasibleMinStatus` (warning 최상위) | `financial.fields.feasibleMinProof.feasibleMinStatus` (내부 proof) | `financial.fields.feasibleMinStatus` |
| FIN-H28 C0 `fState`·`oState` | `proof?.feasibilityState` · `proof?.optimizationState` | `financial.fields.feasibilityState` · `financial.fields.optimizationState` (최상위) | `financial.fields.feasibleMinProof.feasibilityState` · `...optimizationState` |
| FIN-H29 C0 `fState`·`oState` | 동일 | 동일 | 동일(교정) |
| FIN-H30 C0 `fState`·`oState` | 동일 | 동일 | 동일(교정) |

- 직접 확인된 경로 차이는 **8요구**로 v8.54 §5.3·§5.4 와 일치합니다.
- 나머지 **71요구**는 원래 조건의 업무 객체·필드 경로와 v3 매핑이 동등함을 전수 대조로 확인했습니다.

### 2.2 최소 교정 (`patched-package/c01-http-observation/`, `05-TARGETED-DELTA.patch`)

- `build_h27_h30_observation_contract.py`:
  - v8.54 §5.6 권장 구조대로 `STATE_SOURCE_PATHS` (`warning` / `minimum_proof`)를 도입하고, 원래 `condition` 에서 업무 객체 접근 토큰(`w?.` · `pairW.` · `proof?.` · `w?.feasibleMinProof?.`)을 읽어 관측 경로를 정합니다.
  - 79요구 전부에 `sourceScope` · `sourceOperand` 를 기록하고, **도출 경로와 매핑 필드가 다르면 생성 단계에서 즉시 중단**(`SOURCE_PATH_MISMATCH`)합니다. 시나리오별 정답 하드코딩 없이 원래 조건의 의미를 선언적으로 해석합니다.
  - 기대값·연산자·타입은 R17-C v2 원래 업무 기대를 그대로 승계했습니다. v3 대비 **바뀐 것은 8건의 `field` 경로뿐**입니다(전수 diff 확인: 기대값·연산자·타입·관계 변경 0).
  - `fullText` 는 원문 전체 저장 불변식(`FULL_TEXT_NOT_TRUNCATED`)을 유지했습니다.
- `r17fix-http-observation-contract-v4-h27-h30.json`: `checks` 12 · 요구 79 · 관계 2 · `mapped1to1: true` · `remapDisclosure` 79행(원래 조건·sourceScope·sourceOperand·v3 경로·v4 경로 포함).
- `eval_h27_h30.py`: v4 계약으로 저장 관측을 재평가, 요구·관계를 **개별 단언(assertion) 단위**로 집계해 필드명 집합 축소를 제거했습니다(EXT-TF-M06 회계 항목).
- `verify_c01.py`: 기존 11케이스 유지 + v8.54 §5.7 추가 표적 10건(`TF-C01-01`~`10`).
- `recheck_c01_semantic_paths.py`: 생성기와 별개 구현으로 원래 `condition` 의 의미 경로를 79요구 전수 재대조하고 `02-C01-SEMANTIC-RECHECK.json` 을 생성합니다.

### 2.3 검증 결과 (`02-C01-SEMANTIC-RECHECK.json`, `evidence/c01-counterexample-verification-v4.json`)

| 항목 | 값 |
|---|---:|
| 원래 의미 경로 불일치(수정 후) | **`original_semantic_path_mismatches: 0`** |
| 미매핑 | **`unmapped: 0`** |
| 중복 매핑 | **`duplicate: 0`** |
| 원래 R17-C 요구 | `79` (post/fs × = `158`) |
| 요구 평가 | **`158/158`** |
| 관계 평가 | **`4/4`** (H27 C4 `MAX_LE_TARGET` · H28 C2 `EQ_NUM`, 각 post/fs) |
| 관측 인스턴스 | **`24/24`** (12검사 × post/fs, 결손 0) |
| v3 에서 틀렸던 요구(수정 전 불일치) | `8` (v4 에서 0) |
| 신규 추가 관계(별도 분모) | `0/0` — 원래 79요구에 최상위↔proof 일치 조건이 없어 추가하지 않음 |
| 최상위↔proof 상태값 참고 교차 확인 | `54/54` 일치(관측 18건 × 상태 3필드, 0 불일치) — 계약 분모 미포함 |

**추가 표적 반례 10건 (`TF-C01-01`~`10`) — 10/10 PASS**

| ID | 변조(단일 계층) | v3 계약 | v4 계약 |
|---|---|---|---|
| TF-C01-01~06 | FIN-H28/H29/H30 C0 `proof.feasibilityState` 또는 `proof.optimizationState` 만 변조(최상위 값 유지) | **수용(미검출)** | **거부** `financial.fields.feasibleMinProof.*` |
| TF-C01-07~08 | FIN-H27 C1·C2 최상위 `feasibleMinStatus` 만 변조(proof 유지) | **수용(미검출)** | **거부** `financial.fields.feasibleMinStatus` |
| TF-C01-09 | FIN-H28 원래 요구 대상 `proof.feasibilityState` 삭제(최상위 값 유지) | **수용(미검출)** | **거부** `HTTP_OBSERVATION_FIELD_MISSING` |
| TF-C01-10 | 정상 대조 원본 post/fs(무변조) | 통과 | **통과** `158/158` · `4/4` 유지 |

- 기존 반례 11케이스(기준선 1 · 관측 변조 9 · 구버전 평가기 비교 1)도 v4 계약에서 **11/11 PASS** — 합계 **21/21 PASS**.
- v8.54 가 지적한 C01 반례 분류를 정정했습니다: **기준선 1 · 실제 관측 변조 9 · 구버전 비교 1** (+ 이번 추가 표적 10건은 별도).
- 저장 관측값 6파일의 경로·바이트·sha256 은 `02-C01-SEMANTIC-RECHECK.json` 의 `reevaluation.savedObservations` 에 기록했습니다.

---

## 3. `EXT-TF-02` — 검증 하네스 스크래치 경로 격리 (v8.54 §12·§16.3-B)

### 3.1 발견 사항과 최소 조치

- 기존 `verify_b01.mjs` 는 고정 원래 R17-G 스크래치 경로(`/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp`)에 receipt 를 복사·덮어쓰고, `verify_c02.py` 는 고정 `WORK`(`/workspace/.tmp/d03_r17fix/c02_work`)를 제거·재생성했습니다.
- 최소 조치(제품 코드 무관, 검증 자산만):
  - `harness-isolation/isolation_guard.mjs` · `isolation_guard.py` — 실행별 전용 작업 공간 필수, 기존 고정 경로 존재 시 **삭제·덮어쓰기 없이 즉시 `ISOLATION_ABORT`(exit 65)**, 같은 고정 경로는 `O_EXCL` 잠금으로 병렬 충돌 시 두 번째 실행 명시적 중단(`LOCK_HELD`), 이 실행이 새로 만든 자산만 정리, `ownership.json` 에 실행 신원·소유·정리 내역 기록.
  - `verify_b01.mjs` — `D03_ISOLATED_RUN_ROOT` 필수(없으면 exit 64), 결과는 실행별 `runRoot/results` 로 기록(게시 패키지 결과 불변), 고정 receipt 경로는 부재 확인 후 이 실행 소유로 생성하고 종료 시 정리.
  - `verify_c02.py` — `D03_ISOLATED_RUN_ROOT` 필수, `WORK` 를 `runRoot/c02_work` 로 이동하고 기존 고정 `WORK` 삭제 코드 제거(고정 경로 미접촉).

### 3.2 격리 시험 (`03-HARNESS-ISOLATION-PROOF.json`) — **11/11 PASS**

| ID | 시험 | 결과 |
|---|---|---|
| ISO-01 | Python 가드: 기존 고정 경로 존재 → 지문 불변·목록 불변으로 중단 (잠금 잔존 0) | PASS |
| ISO-02 | Node 가드: 기존 고정 경로 존재 → 중단·지문 불변 | PASS |
| ISO-03 | 병렬 두 실행: 두 번째 실행 `LOCK_HELD` 명시적 중단, 첫 실행 증거 지문 유지·정리 | PASS |
| ISO-04 | 정상 종료: 이 실행이 만든 고정 경로만 정리·형제 기존 증거 지문 불변·잠금 해제 | PASS |
| ISO-05 | 중간 실패: 예외 시에도 기존 증거 보존·소유 자산만 정리·실패 기록 | PASS |
| ISO-06 | Node 정상 종료: 소유 자산만 정리·잠금 해제 | PASS |
| ISO-07 | 격리 필수: `verify_b01.mjs`·`verify_c02.py` 는 전용 작업 공간 없이 exit 64 거부 | PASS |
| ISO-08 | `verify_b01.mjs` 사전 존재 고정 경로 → 덮어쓰기 전 exit 65 중단·지문 불변 | PASS |
| ISO-09 | `verify_b01` 격리 전체 실행: **23/23 PASS** · 고정 경로 부재→생성→정리 · fixture·기존 결과 지문 불변 | PASS |
| ISO-10 | `verify_c02` 격리 전체 실행: **18/18 PASS** · 고정 `WORK` 사전 부재→사후 부재(미접촉) | PASS |
| ISO-11 | 경계: 이전 게시 D-03 패키지 지문 불변 · `/workspace/dart` HEAD/tree/status 무변경 · 운영 DB 환경변수 미사용 | PASS |

- 격리 실행 로그·결과: `evidence/b01-isolated-run-verification.json`, `evidence/c02-isolated-run-verification.json`, `evidence/logs/harness-isolation.log`.
- B01·C02 검증 결과 수치(23/23, 18/18)는 이전 커밋의 제출 값과 동일하며, 격리 작업장에서 재실행해도 유지됨을 확인했습니다.

---

## 4. 기존 R17-G 매트릭스 연결 (`04-LEGACY-MATRIX-LINK.json`, EXT-TF-M03)

- R17-G 게시 최종 게이트 스크립트(`make_final_gate_matrix_r17g.py`, sha256 원본 그대로)를 읽기 전용 복사본에서 다시 실행하되, R17-A 관측 스위트가 재실행한 **6개 결과 파일**(`r16a`·`r16a-budget3`·`r16a-budget4` post/fs)만 이번 C01 관측 결과로 치환했습니다.
- 입력 지문(치환 전 게시 파일 sha256 ↔ 치환 파일 sha256)과 결과 지문(재실행 매트릭스 sha256)을 `04-LEGACY-MATRIX-LINK.json` 에 기록했습니다.

| 항목 | 결과 |
|---|---:|
| HTTP 필드 단언 | **3,348/3,348** (실패 0) |
| PAIR 기준선 | **36/36** |
| 관측 요구 | **324/324** |
| 관측 관계 | **40/40** |
| 결손 필드 | 0 (`observationContractSatisfied: true`) |
| failClosed 오류 | 0 (rejected false) |
| HTTP 시간 계약 위반 | 0 |

- 동일 후보 신원: R17-G 격리 커밋 `d563cd8a…` · 후보 tree `d98fa61f…` · 부모 `2d4c6670…` · 보완 패키지 커밋 `da2174d8…`.

---

## 5. 비차단 MINOR 분리 및 투명 고지

v8.54 의 MINOR 6건 중 이번 두 묶음에 포함하지 않은 항목은 다음과 같이 후속 백로그로 분리합니다(안전 경계·판정 기준 완화 없음).

| ID | 처리 |
|---|---|
| `EXT-TF-M01` | `fullText` 완전성 판정이 생략 표시 탐지에 의존 — 후속 백로그(이번 C01 경로 교정과 독립) |
| `EXT-TF-M02` | 실수 시간 배타 상한 `max-1` 변환 — **v3 와 동일 유지**, 후속 백로그 |
| `EXT-TF-M03` | C01 반례 분류 정정(기준선 1·변조 9·구버전 비교 1) 및 기존 매트릭스 기계판독 연결 — **이번 `04-LEGACY-MATRIX-LINK.json` 으로 처리** |
| `EXT-TF-M04` | C02 post/fs 계측 델타 표현 — 후속 백로그(이번 범위 밖) |
| `EXT-TF-M05` | 선행 패키지 의존성·재현 문서 — `00`·`01`·`02` 각 파일에 입력 경로·sha256·실행 순서 고지, 완전 독립 실행 패키지 아님을 명시 |
| `EXT-TF-M06` | 내구성 사유·오류 집계 분류: C01 평가 드라이버는 **요구·관계 개별 단언 단위 집계**로 보완, 나머지 문서 표현은 후속 백로그 |

- **투명 고지 1**: 이번 라운드에서는 격리 HTTP/DB 실행을 다시 하지 않았고, C01 관측은 이전 커밋의 저장 관측값을 재사용했습니다. `02` 의 `reruns: {http:false, node:false, db54:false, chromium:false}` 에 명시했습니다.
- **투명 고지 2**: B01·C02 격리 전체 재실행은 이번에 실행했으며 결과 파일을 `evidence/` 에 첨부했습니다.
- **투명 고지 3**: 패치 적용 확인은 이 환경에 `patch` 유틸리티가 없어 `git apply` 로 수행했고, 적용 후 파일이 `patched-package/` 와 바이트 동일함을 `evidence/logs/patch-apply-check.log` 에 기록했습니다.
- **투명 고지 4**: `verify_c01.py` 의 원본 평가기 비교(`C01-00`)는 R17-G 게시 원본 평가기를 참조합니다(읽기 전용).
- **투명 고지 5**: 로컬 작성 후 게시 시점 — 이 패키지는 작성 후 `rhk103/DART-` `main` 에 게시되며, 제품 저장소 병합·운영 적용과는 별개 상태입니다.

---

## 6. 검토 요청 관점

아래 관점에서 독립 검토 의견을 부탁드립니다.

> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동에 가장 빠른 최소 경로로 판정·권고해 주세요."

1. **`EXT-TF-01`**: `01-C01-SOURCE-PATH-DELTA.md` 의 79요구 전수 대조가 타당한지(특히 8건 경로 교정이 원래 R17-C v2 `condition` 의 업무 객체와 일치하는지), `02-C01-SEMANTIC-RECHECK.json` 의 `mismatch 0 · unmapped 0 · duplicate 0 · 158/158 · 4/4 · 24/24` 와 저장 관측 재사용(HTTP 재실행 없음)이 정당한지, `TF-C01-01`~`10` 이 지적한 단일 계층 변조·삭제를 v4 가 모두 거부하는지.
2. **`EXT-TF-02`**: `03-HARNESS-ISOLATION-PROOF.json` 의 격리 설계·11개 시험이 v8.54 §12.3 최소 안전 계약(기존 증거 읽기 전용·실행별 쓰기 공간·사전 존재 시 중단·병렬 충돌 방지·자기 자산만 정리·실패 시 보존)을 충족하는지.
3. **매트릭스 연결**: `04-LEGACY-MATRIX-LINK.json` 의 입력 치환 6파일 신원과 결과 `3,348/3,348 · 36/36 · 324/324 · 40/40 · 오류 0` 이 기존 게이트 무회귀를 기계판독 가능하게 연결하는지.
4. **패치·경계**: `05-TARGETED-DELTA.patch` 가 검증 자산만 변경하고 제품 추적 파일 변경이 0 인지, `R17-G` 후보 tree `d98fa61f…` 와 `/workspace/dart` 가 무변경인지.
5. **MINOR 분리(§5)** 와 고지가 정직하고 충분한지, 남은 결함·위험이 있는지.

**보고서 형식 (요청)**: 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-R17-C01-CLOSURE-001",
  "review_scope": ["EXT-R17-C01", "EXT-TF-01", "EXT-TF-02"],
  "approval_issued": false,
  "operationalCutoverReady": false,
  "opinion": "…",
  "findings": [],
  "infos": []
}
```

---

## 7. 회신 안내 — 의견 전용 (`approval_issued: false`)

- 회신은 **감사 의견(opinion)** 으로만 부탁드립니다. 승인·합격 판정은 요청하지 않았고 AI 는 승인 권한이 없습니다. 승인 권한은 `HK` 단독이며 제품 반영·운영 배포는 별도 승인 절차로 결정됩니다.
- 권장 회신 형식: 항목별 **ID**, **심각도**, **근거**(파일·줄·해시), **재현 방법**, **질문·권고**. 맨 마지막 요약 JSON 의 `approval_issued` 는 반드시 `false` 로 두어 주세요.
- 이 문서 또는 패키지의 어떤 필드도 승인을 뜻하지 않습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt` 는 자기 자신을 제외한 패키지 전 파일을 나열하는 비순환 구성입니다.
- 검증: `cd d03-r17-c01-semantic-path-closure-20270101 && sha256sum -c SHA256SUMS.txt` → 전건 OK.
- 민감정보 사전 스캔: `evidence/sensitive-scan.json` — `verdict: PASS_0_HITS`.
