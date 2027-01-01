# 00 — IAAS C1 설계 보완 R2-C 통합 보고: 입력 manifest 경로·의존성·PRE-A 안전 경로 (`C1R1-N06` · `C1R1-N09`)

| 구분 | 내용 |
|---|---|
| 문서 성격 | **R2-C 보완 설계·검증 초안 — HK·Astra 검토용**. 승인 기록·환경 지정서·실행 권한 아님 |
| 차기 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2` 중 R2-C (권고 disposition `RETURN_FOR_TARGETED_REMEDIATION_R2` 응답) |
| 회신 대상 | `IAAS-C1-REMEDIATION-DESIGN-R1-PILOT-021-R2` Round 2 독립 검토 (`reply-raw.txt` 146,725 B · 3,439줄 · sha256 `d5b11459eaf0ec70b0b11b3d63b8e426f694265731e0a9e3ee1efd19d24c9bbb`, Handover v14.12) — 판정 `FAIL` |
| 대상 지적 | **C1R1-N06 (High)**, **C1R1-N09 (High)** |
| 선행 제출 | `IAAS-C1-REMEDIATION-DESIGN-01-R1` (Pilot-021 게시 커밋 `ff4d7826…`, R1 manifest sha256 `69a08f22…`) — **원본 무변경**(읽기 전용 참조) |
| 산출물 디렉터리 | `/workspace/downloads/iaas-c1-r2-c-manifest-prea-20261231/` (R2-C 독점 쓰기, 905 기준선 밖 신규 산출물) |
| 현재 상태 | `approval_issued=false` · `PRE_A=NOT_RUN` · `REAL_663=NOT_RUN` · `REAL_EXECUTION_LAYER_READY=false` · `EXECUTION=BLOCKED` · `HK_D7=NOT_ISSUED` · `D-03` 완전 분리 |
| 경계 | 외부 접속·GitHub API·push·설치·권한 변경·Actions·프로브·PRE-A 실측·제품 실행 **0회** · `rhk103/dart`·`D-03` 미접촉 · 보존 905엔트리 / 44,750,230 B 작업 전후 `0/0/0` |

---

## 0. 핵심 결론 — §21.4 필수 산출물 10개 대응표

| §21.4 # | Astra 요구 산출물 | 이 패키지 산출물 | 결과 |
|---:|---|---|---|
| 1 | 445개 목적지 절대경로 전수 정정·검증 | `execution-input-manifest.json` · `evidence/manifest-r2c-validation-result.json` · `scripts/validate_manifest_r2c.py` | **445/445 정정·검증**, 실패 0 |
| 2 | 신규 C1 의존성 파일 목록 | `c1-new-dependency-manifest.json` `new_c1_entries` (14종) | **14종 선언**(13종 est+ub, 1종 실측) |
| 3 | `bridge_phase_evidence.py` 및 필수 동결 모듈 반입 계획 | `c1-new-dependency-manifest.json` `frozen_module_entries`(6종) · `frozen_module_transport_plan` · `evidence/frozen-module-static-import-result.json` | **6종 폐쇄 계산·import 스모크 통과** |
| 4 | 126 최소안의 실행 동등성 주장 제거 또는 별도 보류 | `126-minimal-deferred-spec.json` | **철회·보류** (`DEFERRED_NOT_APPROVED_EQUIVALENCE_RETRACTED`) |
| 5 | 기존 361+26 및 112+30 검증 가능성 확인 | `verifiability-361-26-112-30.json` | 445 기본안 **가능** / 126 최소안 **불가** |
| 6 | PRE-A JSON #01 신규 래퍼 경유 수정 | `01-PRE-A-28-CHECKLIST-R2.json` · `01-PRE-A-28-CHECKLIST-R2.md` | **#01 수정 완료**(직접 호출 제거) |
| 7 | 승인 결과 슬롯 직접 legacy 호출 0건 기계 검사 + 결과 | `scripts/check_no_direct_legacy_precheck_call.py` · `evidence/pre-a-direct-legacy-call-check-result.json` | **0건**, R1 양성 대조 9검출 |
| 8 | 체크리스트 28개 의미상 정합성 검사 + 결과 | `scripts/check_checklist_semantic_integrity.py` · `pre-a-semantic-consistency-results.json` | **35/35 통과** |
| 9 | 신규 어댑터·의존성 포함 예상 총 예산 | `evidence/budget-recalculation-r2c.json` | **465엔트리 · 24,739,206 B(상한) ≤ 500 / 30,000,000** |
| 10 | 실제 제품 미실행 상태 정적 폐쇄성 확인 범위 | `static-closure-scope-r2c.json` | 확인 가능 12항목 · 불가 6항목 · DG-4 이월 |
| (통합) | R2-MR-03 `input-path-and-dependency-consistency-results` | `input-path-and-dependency-consistency-results.json` | `all_passed=true` |
| (변경) | R2-MR-05 변경 차이표(R2-C 부분) | `DIFF-SUMMARY-R2C-C1R1-N06-N09.md` | — |

**한 줄 요약**: R1 445 manifest의 `destination_absolute_path` 445건 전부가 `/downloads/...`로 생성된 결함(C1R1-N06)을 `/workspace/downloads/...`로 445/445 정정하고 전수 검증했다. 동시에 새 검증기 의존성(`bridge_phase_evidence.py` 포함 동결 6종 + 신규 C1 14종)을 **기존 445와 구분되는 별도 의존성 manifest**로 정리하고 예산을 재계산했으며, 126 최소안의 "동일 검증" 주장은 철회·보류했다. PRE-A #01에 남아 있던 legacy 직접 호출(C1R1-N09)은 `c1_precheck_runner.py` 경유·일회성 scratch·`c1_output_guard.py` 독점 생성 경계로 교체했고, 기계 검사로 0건을 확인했다. **승인·실행은 없다.**

---

## 1. C1R1-N06 — 입력 manifest 경로 정합성·의존성

### 1.1 결함과 원인

Astra §5.2: R1 manifest의 모든 `destination_absolute_path`가 `/` + `source_path`(= `/downloads/...`)로 생성돼 실행 계약이 요구하는 `/workspace/downloads/...`와 불일치. "원본 상대경로(`downloads/...`) · 실행 루트(`/workspace`) · 실행 대상 절대경로(`/workspace/downloads/...`) 세 개념의 혼합"이 원인이며, 문자열 결합으로 묵시적으로 해결하면 안 된다. §5.4: 신규 `c1_pre_a_verifier.py`가 사용하는 동결 `bridge_phase_evidence.py`가 manifest에 없고(정확 문자열 검색 0), 신규 C1 의존성 트리가 미제출. §5.3: 126 최소안이 RV-15의 445 전수 검증과 충돌.

### 1.2 445 목적지 절대경로 전수 정정

| 구분 | R1 (결함) | R2-C (정정) |
|---|---:|---:|
| 엔트리 | 445 | 445 |
| 목적지 루트 분포 | `/downloads` 445 | `/workspace/downloads` 445 |
| 변경 필드 | — | `destination_absolute_path` **445건만** |
| logical_id·순서·bytes·sha256·집합·역할 | — | **동일**(불변) |

- 정정 규칙: `destination_absolute_path == canonical_execution_root("/workspace") + "/" + validated_relative_path(source_path)`
- 생성기: `scripts/generate_manifest_r2c.py` (R1 manifest는 읽기 전용, 산출은 이 패키지에만)
- 정정 manifest: `execution-input-manifest.json` 540,559 B · sha256 `194cb339aaeabe1cf0a832f3da53a1ffce7958bc45b03012a67377c452b34110` (R1 `supersedes.sha256` = `69a08f22…` 그대로 기록, R1 원본 무변경)
- 예시: `downloads/iaas-runtime-build-v0284/runtime_build_tests.py` → R1 `/downloads/...` → R2-C `/workspace/downloads/iaas-runtime-build-v0284/runtime_build_tests.py`

### 1.3 경로 계약 전수 검증 결과 (`scripts/validate_manifest_r2c.py` → `evidence/manifest-r2c-validation-result.json`)

| 검사 (Astra §5.2 요구) | 결과 |
|---|---|
| 허용된 실행 루트(`/workspace`) 아래 절대경로, 정규화, 승인되지 않은 루트 거부 | 445/445 통과 · 위반 0 |
| 상대경로 ↔ 절대경로 1:1 대응(양방향 유일) | 445/445 bijection complete |
| 중복 목적지 0 (정확·대소문자 무시) · 중복 logical_id 0 · 중복 source_path 0 | 0 / 0 / 0 / 0 |
| 파일/디렉터리 경로 타입 충돌(접두) | 0 |
| 실물 존재·regular file·비심볼릭(경로 구성요소 포함) | 445/445 존재 · 심볼릭 0 |
| bytes 일치 · sha256 재산출 일치 | 불일치 0 · 0 |
| 동일 물리 객체 중복·alias(dev/ino, nlink>1) | alias 0 · nlink>1 0 |
| 후보 argv 입력 참조 존재 | 14건 중 미커버 0 (파일 exact 4 + expected-id 2 exact + 디렉터리 커버 8) |
| wrapper `--expected-ids-file` 2종 존재 | 2/2 manifest exact 엔트리 (`mailbox_130_expected_ids.json`, `expected-test-ids.json`) |
| 기존 보호 루트 ↔ 신규 결과 루트 분리 | 결과/scratch 참조 14건 ↔ manifest 겹침 0 · 결과 루트 존재 0 |
| manifest 생성 후 전체 445개 전수 재검증 | 완료 (`all_passed=true`, `failures=[]`) |
| 음성 시험(승인 밖 루트·`..`·상대경로·이중 슬래시·대소문자 충돌 등) | 12/12 거부 확인 |
| 445 예산 산술 | 445 / 23,371,529 B · 잔여 55 / 6,628,471 B (89.0% / 77.91%) OK |
| R1 대비 변경 필드 | `{destination_absolute_path: 445}` 뿐 |

### 1.4 신규 C1 의존성 파일 목록 (`c1-new-dependency-manifest.json` `new_c1_entries`, 14종)

신규 C1 코드 루트 제안: **`/workspace/c1/`** (HK-D2 경로 레이아웃 승인 대상; 445 입력 `/workspace/downloads/...`·결과 슬롯 `/workspace/downloads/iaas-real-exec-02/...`·scratch `/workspace/.tmp/iaas_real_exec_02/...`와 분리된 신규 루트).

| ID | 파일 | 분류 | 목적 | 직접 동결 import | est B | 상한 B | bytes 상태 |
|---|---|---|---|---|---:|---:|---|
| C1DEP-01 | `c1_pre_a_verifier.py` | 검증 어댑터 | `bridge_phase_evidence` 공용 함수·상수 import, `verification_paths=` 명시 전달 | bridge_phase_evidence | 30,000 | 55,000 | ESTIMATE |
| C1DEP-02 | `c1_github_ledger.py` | 원장 어댑터 | CAS 커밋·12상태·final_acceptance·EXECUTION_PLAN_V1 | bridge_ledger | 60,000 | 100,000 | ESTIMATE |
| C1DEP-03 | `c1_supervisor_adapter.py` | supervisor 어댑터 | 동결 supervisor·command_pins write profile·pin 검증 재사용 | bridge_supervisor, bridge_command_pins | 30,000 | 50,000 | ESTIMATE |
| C1DEP-04 | `c1_output_guard.py` | 출력 가드 | O_CREAT\|O_EXCL\|O_NOFOLLOW + FD 재검증 독점 생성, 0/2/78 | — (독립 신규) | 25,000 | 45,000 | ESTIMATE |
| C1DEP-05 | `c1_precheck_runner.py` | precheck 래퍼 | `readonly_precheck.py` subprocess 호출(직접 호출 금지), 일회성 scratch, guard 위임 | — (subprocess 경유) | 30,000 | 50,000 | ESTIMATE |
| C1DEP-06 | `c1_env_revalidation.py` | 환경 재검증 | 실행 VM 재검증 계층 실행기(R2-A 시점 계약) | — | 35,000 | 60,000 | ESTIMATE |
| C1DEP-07 | `c1_prepare_workspace.py` | prepare | 정정 manifest 순서 복원·bytes·sha256 대조·경로/예산 검사·exit 78 | — | 25,000 | 45,000 | ESTIMATE |
| C1DEP-08 | `c1_evidence_exporter.py` | 증거 반출 | 동결 `bridge_evidence` 판정 함수 재사용·raw/최종 해시 기록 | bridge_evidence | 20,000 | 35,000 | ESTIMATE |
| C1DEP-09 | `c1-execution.workflow.yml` | 워크플로 | Phase-1 소비/Phase-2 실행 job, `permissions:{}`, 전역 concurrency | — | 8,000 | 12,000 | ESTIMATE |
| C1DEP-10 | `execution-input-manifest.json` | manifest 본체 | 정정 445 manifest(prepare 입력) — 이 패키지 파일과 동일 | — | 540,559 | 545,000 | **ACTUAL** `194cb339…` |
| C1DEP-11 | `c1_read_measurement_verification_registry.json` | 검증 레지스트리 | 독립 검증 레코드 레지스트리(초기 빈) | — | 2,000 | 8,000 | ESTIMATE |
| C1DEP-12 | `c1_execution_plan.json` | 계획 스키마 | 4후보 순서·핀·슬롯·자원 한도 | — | 12,000 | 25,000 | ESTIMATE |
| C1DEP-13 | `c1_approval_and_authority_boundary.json` | 승인 스키마 | 승인 19필드·자격 권한표·job 구조 | — | 12,000 | 20,000 | ESTIMATE |
| C1DEP-14 | `c1-ledger-state-and-recovery-contract.json` | 원장 스키마 | 12상태·22전이·final_acceptance·recover | — | 17,000 | 25,000 | ESTIMATE |

- 13종은 DG-4 빌드 전이라 `sha256=null`, `bytes_status=ESTIMATE_PENDING_DG4_BUILD` (정직 표기). C1DEP-10만 실측.
- §5.4의 "의존성 트리" 대상 10개 항목 1:1 매핑은 `c1-new-dependency-manifest.json` `dependency_tree_by_astra_5_4_target`에 있다.

### 1.5 필수 동결 모듈 반입 계획 (`frozen_module_entries` 6종)

동결 모듈은 신규 C1 파일의 선언된 직접 import에서 출발해 R8.1 `bridge_*.py` AST import 그래프(최상위 + 함수 내부 lazy import)의 전이 폐쇄로 계산했다.

| ID | 모듈 | bytes | sha256 앞 12 | 직접 import하는 신규 파일 | 전이 포함 | R1 445에 존재 | 905 기준선 |
|---|---|---:|---|---|---|---|---|
| C1FRZ-01 | `bridge_approval.py` | 78,122 | `d54f6ea960da` | (transitive) | supervisor_adapter | **없음** | OK |
| C1FRZ-02 | `bridge_command_pins.py` | 14,848 | `49d415741954` | supervisor_adapter | supervisor_adapter | **없음** | OK |
| C1FRZ-03 | `bridge_evidence.py` | 12,479 | `3727839aa963` | evidence_exporter | evidence_exporter | **없음** | OK |
| C1FRZ-04 | `bridge_ledger.py` | 102,133 | `71134749f186` | github_ledger | github_ledger | **없음** | OK |
| C1FRZ-05 | `bridge_phase_evidence.py` | 35,017 | `23a1e0b53d1c` | pre_a_verifier | pre_a_verifier·supervisor_adapter | **없음** | OK |
| C1FRZ-06 | `bridge_supervisor.py` | 50,078 | `e9625e6e6bad` | supervisor_adapter | supervisor_adapter | **없음** | OK |

- 합계 **6종 / 292,677 B**(실측). 모두 `/workspace/downloads/iaas-real-execution-bridge-01-r8-1/<name>.py`로 905 기준선과 **같은 절대경로**에 바이트 동일 복사(동결 무수정). R1 445 manifest에는 6종 전부 없음(누락 확인).
- `bridge_phase_evidence.py`는 AST 확인 결과 stdlib(`hashlib`·`json`·`datetime`·`typing`·`re`)만 import — 참조하는 동결 모듈 0.
- 호출 시점 파일 의존: `bridge_approval.py`의 `CB_FINAL_DIR`(`/workspace/downloads/iaas-execution-layer-cb-final-01`)에서 `ex01_approval_contract.py`(18,806 B · `60d712a8…`)와 `approval-record-v1.1.schema.json`(6,035 B · `fb03e161…`)을 읽는다. 이 2종은 **R1 445 manifest에 이미 있으나 `transport_required=false`**(126 최소안에서는 누락, 445 전체 반입에서만 존재).
- 정적 import 스모크: 격리 파이썬(`python3 -I -B -S`, bytecode 0, empty cwd)으로 6종 top-level import → **6/6 OK · non-stdlib 0** (`evidence/frozen-module-static-import-result.json`).
- 반입 계획 6단계(`frozen_module_transport_plan`): ① DG-4 APPLY 승인 범위에 신규 14종+동결 6종 포함(현재 미승인) ② `iaas-sim` 고정 커밋 `c1-inputs/`에 바이트 동일 복사(동결 무수정) ③ prepare가 같은 절대경로로 복원 ④ bytes·sha256 대조(동결 6종 실제값 핀, 신규 14종은 DG-4 빌드 후 핀) ⑤ DG-4 BUILD-OFFLINE에서 `-I -B -S` + import 관찰로 동적 폐쇄 실증(manifest 밖 참조 0) ⑥ 누락 시 잔여 예산 내 추가 → 새 커밋.

### 1.6 126 최소안 — 동등성 주장 철회·보류 (`126-minimal-deferred-spec.json`)

- 상태: **`DEFERRED_NOT_APPROVED_EQUIVALENCE_RETRACTED`** — R1 설계 L313·폐쇄성 분석 §3의 "126건만 반입해도 동일 manifest·동일 검증 가능" 문장은 **철회**.
- 기본안 고정: **`ALL_445`** (445 전체 / 23,371,529 B). `transport_required_in_execution_vm` 플래그는 분류 메타데이터로만 보존(기본 반입 필터로 사용 안 함).
- 부적합 근거(실측): 126건에는 preserved_361 90/361 · legacy_26 9/26 · FROZEN_112 90/112 · V100_30 0/30만 포함. 누락 271/17/22/30(누락 바이트 11,172,610 / 1,385,793 / 3,774,194 / 533,408). CB-FINAL ex01 validator·schema 2종도 126에는 없다.
- 재검토 전제조건: HK 별도 승인 · 126 전용 manifest · RV-15/16/17·PRE-A #01·#20 대체 계약 사전 고정 · 제공 가능한 검증 범위 선언 · Astra 재검토 통과 전 승인 패키지 선택지로 표기 금지.

### 1.7 기존 361+26 · 112+30 검증 가능성 확인표 (`verifiability-361-26-112-30.json`)

기준선 핀 재산출(로컬 기준선 파일, 읽기 전용): 361 `fddf421e…` · 26 `e9591cc2…` · 112 `708d637b…` · 30 `773f7a6f…` — **4/4 일치**.

| 검증 | 필요 파일 | 445 전체 반입(기본안) | 126 최소안 |
|---|---:|---|---|
| RV-15 445 해시 전수 | 445 | **가능** (445/445) | 불가 (126/445, 319 누락) |
| RV-16 361+26 aggregate | 387 | **가능** (387/387) | 불가 (99/387, 288 누락) |
| RV-17 112+30 aggregate | 142 | **가능** (142/142) | 불가 (90/142, 52 누락) |
| PRE-A #01 `readonly_precheck.py` 361+26 전수 재해시 | 387 | **가능** | 불가 (99/387)·`readonly_precheck.py` 자체는 126에 있으나 재산출 대상 누락으로 missing 판정 |
| PRE-A #20 112+30 독립 재산출 | 142 | **가능** | 불가 (90/142) |
| RV-14 workspace layout | 445 | **가능** | 불가 |
| 4후보 argv 입력·expected-id 존재 | 14참조 | **가능** (미커버 0) | 미검증 |

### 1.8 예산 재계산 (`evidence/budget-recalculation-r2c.json`)

| 구분 | 엔트리 | 바이트 |
|---|---:|---:|
| 기존 445 | 445 | 23,371,529 |
| 신규 C1 파일 14종 (추정 / 상한) | 14 | 846,559 / 1,075,000 |
| 동결 모듈 6종 (실측) | 6 | 292,677 |
| **신규 의존성 합계 (추정 / 상한)** | **20** | **1,139,236 / 1,367,677** |
| **총계 (추정 / 상한)** | **465** | **24,510,765 / 24,739,206** |
| 예산 한도 | 500 | 30,000,000 |
| **잔여 (추정 / 상한)** | **35** | **5,489,235 / 5,260,794** |
| 사용률 (엔트리 / 바이트 추정 / 바이트 상한) | 93.00% | 81.70% / 82.46% |

산술 방정식 9개(EQ-1~EQ-9) 전건 `ok=true`. **상한값으로도 예산 내**다.

### 1.9 실제 제품 미실행 상태 정적 폐쇄성 확인 범위 (`static-closure-scope-r2c.json`)

- **지금 확인 가능(확정 12항목)**: manifest 경로 계약·실물 해시·argv 커버리지·expected-id·결과 루트 분리·동결 모듈 AST import 그래프·동결 6종 격리 import 스모크·`bridge_phase_evidence` stdlib only·CB-FINAL 파일 의존 2종 존재·aggregate 4종 핀·동결 sha 905 일치·신규 14종 선언 import 표.
- **실행 없이 불가(6항목)**: 신규 14종의 실제 동적 import/데이터 열기(NC-01), 후보 4종 실행 중 파일 열기(NC-02), prepare 후 배치 상태 import(NC-03), uid 강하·readonly 강제(NC-04), 환경 재검증 30항목(NC-05), 실행 VM RV-15/16/17 실측(NC-06).
- **DG-4 이월**: `-I -B -S` + audit/import 관찰로 manifest 밖 참조 0 입증. 현재 `NOT_RUN`(승인 미발급).
- 주장 경계: `dynamic_import_closure = NOT_VERIFIED_PENDING_DG4`, `product_executed = 0`.

---

## 2. C1R1-N09 — PRE-A #01 안전 호출 경로

### 2.1 R1 #01의 문제와 수정

R1은 설계·DG-5에서는 `readonly_precheck.py` 직접 호출을 금지하면서도 **PRE-A JSON #01 `measurement_method`가 승인 결과 슬롯을 `--out`으로 넘겨 기존 CLI를 직접 호출**하도록 기술하고 있었다(JSON↔MD 둘 다). 실행 계획 생성기의 입력으로 쓰이면 제거하려던 위험 경로가 재생성된다.

R2-C에서 #01(`ELR1-F07-G1-PR-01`)의 `check`·`measurement_method`·`expected_value_or_meaning`·`stop_if_unmet`·`rollback_or_recovery`·`c1_remediation_note`를 **`c1_precheck_runner.py` 경유 경계**로 교체했다(JSON·MD 동시 반영). 동결 `readonly_precheck.py`(16,851 B · `5b853875…`)는 무수정이며 runner **내부에서만** 서브프로세스로 호출된다. `--out`·`--probe-dir`는 전용 일회성 scratch(`/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json`, `.../probe`)로만 향한다. 최종 결과는 `c1_output_guard.py`가 승인 결과 슬롯에 `O_CREAT|O_EXCL|O_NOFOLLOW` + FD 재검증으로 독점 생성한다.

### 2.2 단계별 호출 경계 (Astra §10.2 표 그대로)

| 단계 | 수행 주체 |
|---|---|
| 승인된 측정 시작 | C1 precheck runner (`c1_precheck_runner.py`) |
| 기존 동결 precheck 호출 | runner 내부 한정 (subprocess `python3.12 -I -B -S`) |
| 기존 `--out` | 전용 일회성 scratch `/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json` |
| 기존 `--probe-dir` | 전용 disposable probe `/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/probe` |
| 원본 361+26 재계산 | 기존 동결 검증 기능 (`readonly_precheck.py` 무수정) |
| 결과 형식·내용 검증 | C1 precheck runner |
| 최종 결과 생성 | C1 output guard (`c1_output_guard.py`) — 승인 결과 슬롯 독점 생성 |
| 원자료 및 최종 결과 해시 | C1 evidence record |

### 2.3 의미 불변조건 (Astra §10.2 추가 요구)

```text
PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER = true
DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT = false
RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH = true
FINAL_RESULT_CREATOR_IS_C1_GUARD = true
```

JSON #01 `semantic_invariants`·top-level `semantic_invariants`·`precheck_safe_call_path_contract.semantic_invariants`·MD 3곳에 동일 값으로 존재.

### 2.4 직접 legacy 호출 0건 기계 검사 (`scripts/check_no_direct_legacy_precheck_call.py` → `evidence/pre-a-direct-legacy-call-check-result.json`)

- 검사 대상: R2-C 패키지 텍스트 산출물 전부(JSON 문자열 leaf 단위 + MD/스크립트 행 단위), 자기 스크립트와 결과 JSON만 제외.
- 금지 규칙: L1 `--out`/`--probe-dir` 대상이 승인 결과 슬롯·승인 probe 슬롯 placeholder / L2 플래그 뒤 첫 절대경로가 scratch 밖 / L3 레거시 CLI 호출 형태(동결 스크립트를 실행 파일로 직접 부르는 명령 모양)에 일회성 scratch 경로 부재 / L4 `readonly_precheck.py`와 후보 결과 루트(results) 공존.
- 결과: **금지 패턴 0건** · 양성 대조(R1 JSON·MD 같은 규칙) **9검출** (R1 #01의 approval placeholder 2건 + 직접 실행 명령 1건 등, JSON·MD 양쪽) → 검사기 민감도 입증.
- 긍정 요구: #01 `measurement_method`에 `c1_precheck_runner.py`·전용 scratch 경로·`c1_output_guard.py`·`O_CREAT|O_EXCL|O_NOFOLLOW`·`runner 내부에서만`·`raw_exit_code` 존재, 불변조건 정확 일치, MD 반영 확인 → 전건 OK. `all_passed=true`.

### 2.5 체크리스트 28개 의미상 정합성 (`scripts/check_checklist_semantic_integrity.py` → `pre-a-semantic-consistency-results.json`)

- 구조·정체성: 28항목 · ID·순서 = 동결 `bridge_phase_evidence.PRE_A_ITEMS` 28/28 일치 · PRE-B 2개 제외 · metric = 동결 `PRE_A_ITEM_OBSERVATION_CONTRACTS.expected_metric` 28/28 · gate_id 접두 일치 · ID 유일.
- 상태 의미: `VERIFIED_READONLY 4` · `NOT_RUN 24` · `SATISFIED 0` · summary 일치 · `pre_a_status=NOT_RUN` · `approval_issued=false` · `execution=BLOCKED` · 전 항목 `blocks_dispatch`·`blocks_final_acceptance` true · `VERIFIED_READONLY` 4항목 status_evidence 비어 있지 않음.
- 담당·HK 참조: 실행자 17 / HK 7 / Astra 4 · HK-D1~D6만(HK-D7 0) · 합계 23 · summary 분포 일치.
- 내용 의미: 필수 필드 28항목 공백 0 · `verification_method=STATIC_OR_MEASURED` 28/28 · #25 Mailbox 경로·#26 MBL-04/05/06·v0.13 복원 · #01 불변조건 4종·경계·금지 호출 부재 · #06 precheck scratch 추가 · #16/#17/#20 기준선 핀 존재 · 8단계 경계표.
- MD 미러: 상세 헤딩 28 · 요약표 28행 · ID 순서 일치 · 불변조건·runner·scratch·guard 존재 · #01 금지 패턴 없음.
- R1 대비: **변경 항목은 #01·#06 두 개뿐**(나머지 26개 항목 동일) · ID·순서 불변.
- 결과: **35/35 통과** (`all_passed=true`).

---

## 3. 변경하지 않은 것 · 경계

- 28개 PRE-A ID·순서·상태 집계(4/24/0)·담당(17/7/4)·HK 결정 참조 분포(23, HK-D7 0)·`all_blocks_dispatch=true` — R1 유지(#01·#06 외 26항목 동일).
- R2-A 소관(C1R1-N01·N03·N07), R2-B 소관(C1R1-N02·N04·N05·N08)은 **이 패키지에서 수정하지 않음**. 실행 VM 재검증 시점·후보별 aggregate·자격 권한표·비순환 승인 등은 R2-A/R2-B 산출물에서 다룬다.
- R1 원본(`/workspace/downloads/iaas-c1-remediation-design-r1-20261231/`, sha256 그대로), Pilot-021 게시 원문, 905 보존 기준선 — **무변경**.
- 상태값: `approval_issued=false`, `PRE_A=NOT_RUN`, `REAL_663=NOT_RUN`, `REAL_EXECUTION_LAYER_READY=false`, `EXECUTION=BLOCKED`, `HK_D7=NOT_ISSUED`, `D03_ISOLATED=true`, `D03_MIXED=false`, `automatic_rerun_allowed=false`, `automatic_resume_allowed=false`.
- 승인·구현·프로브·저장소 변경·PRE-A 실측·실제 663건 실행은 **일체 수행하지 않았다**(외부 쓰기 0).

## 4. 검증 범위·한계

- **직접 수행(읽기 전용)**: reply 원문 정독, R1 산출물 열람, 905 보존 전후 전수 해시 비교(스캔), 445 목적지 경로 계약 검증·445 실물 재해시, 후보 argv 경로 대조, 동결 모듈 AST import 그래프·격리 import 스모크, aggregate 4종 재산출, 체크리스트·의미 검사·legacy 호출 검사·예산 산술·SHA256SUMS 검증.
- **수행하지 않은 것**: 외부 접속·네트워크·GitHub API·push·Actions·자격·저장소 변경 **0회** · DG-3 프로브 0 · PRE-A 실측 0 · 제품 663건 0 · 원장 초기화 0 · 승인 발급 0 · 비용 `$0`.
- **한계**: 신규 C1 파일 14종은 미빌드(추정 바이트) · 동적 import 폐쇄는 DG-4 이월 · 905 보존 스캔은 두 시점 스냅샷 비교이며 연속 무변경 보증이 아님 · aggregate 4종은 로컬 기준선 파일 기준(실행 VM 실측 아님).

## 5. 산출물 목록

| 파일 | 내용 |
|---|---|
| `00-R2C-INPUT-MANIFEST-AND-PRE-A-SAFE-PATH.md` | 이 보고서 |
| `execution-input-manifest.json` | 정정 445 manifest (540,559 B · `194cb339…`) |
| `c1-new-dependency-manifest.json` | 신규 C1 의존성 14종 + 동결 모듈 6종 + 반입 계획 + import 그래프 |
| `input-path-and-dependency-consistency-results.json` | R2-MR-03 통합 정합성 결과 |
| `126-minimal-deferred-spec.json` | 126 최소안 철회·보류 명세 |
| `verifiability-361-26-112-30.json` | 361+26 / 112+30 검증 가능성 확인표 |
| `01-PRE-A-28-CHECKLIST-R2.json` · `.md` | PRE-A 28 체크리스트 R2-C (#01·#06 수정) |
| `pre-a-semantic-consistency-results.json` | 체크리스트 의미상 정합성 검사 결과(35/35) |
| `static-closure-scope-r2c.json` | 제품 미실행 상태 정적 폐쇄성 확인 범위 |
| `DIFF-SUMMARY-R2C-C1R1-N06-N09.md` | R1 → R2-C 변경 차이표(R2-C 부분) |
| `evidence/` | manifest 검증·frozen import·legacy 호출 검사·예산·905 보존 before/after/comparison·민감정보 스캔 |
| `scripts/` | 생성기·검증기 11종 + `verify_all_r2c.sh` 일괄 검증(모두 읽기 전용 실행, 산출은 이 패키지에만) |
| `SHA256SUMS.txt` | 패키지 전체 파일 체크섬(자기 제외) |

최종 상태 블록:

```text
CASE = IAAS-C1-REMEDIATION-DESIGN-PILOT-021 (Round 2) → R2-C response
WORK_UNIT = IAAS-C1-REMEDIATION-DESIGN-01-R2 / R2-C
FINDINGS_ADDRESSED = C1R1-N06, C1R1-N09
R2C_STATUS = DRAFT_FOR_HK_AND_ASTRA_REVIEW
APPROVAL_ISSUED = false
IMPLEMENTATION = NOT_IMPLEMENTED (DG-4 승인 대상)
PRE_A = NOT_RUN
PRE_A_TOTAL = 28 / VERIFIED_READONLY = 4 / NOT_RUN = 24 / PRE_A_SATISFIED = 0
REAL_663 = NOT_RUN
HK_D7 = NOT_ISSUED
EXECUTION = BLOCKED
MANIFEST_445_DEST_CORRECTED = 445/445
NEW_DEPENDENCIES = 14 new + 6 frozen
BUDGET_TOTAL_UPPER = 465 entries / 24,739,206 B (limit 500 / 30,000,000)
MINIMAL_126 = DEFERRED_NOT_APPROVED_EQUIVALENCE_RETRACTED
DIRECT_LEGACY_CALL_HITS = 0
PRESERVATION_905 = 905 / 44,750,230 B / changed 0 / missing 0 / added 0
D03_ISOLATED = true / D03_MIXED = false
```
