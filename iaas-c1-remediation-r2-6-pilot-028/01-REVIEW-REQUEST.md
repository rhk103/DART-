# 01 — IAAS C1 출력 보호·측정 무결성 정정 R2.6 (`IAAS-C1-REMEDIATION-DESIGN-01-R2.6`) 독립 기술 검토 요청서 (`IAAS-C1-REMEDIATION-DESIGN-PILOT-028`)

- 케이스 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-028` · 파일럿 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-028` · 작업 단위: `IAAS-C1-REMEDIATION-DESIGN-01-R2.6` — **C1 출력 보호·측정 무결성 정정 R2.6 제한적 정정본(43파일, 1,041,139 B)** 독립 검토 의견 요청
- 검토 단계: **C1 보완형 설계 스레드(`c1-remediation-design-01`) round 9** — Round 8 최종 판정(`IAAS-C1-REMEDIATION-DESIGN-R2-5-PILOT-027-R8`, `FAIL · RETURN_FOR_NARROW_OUTPUT_PROTECTION_AND_MEASUREMENT_INTEGRITY_CORRECTION_R2_6`)에 대한 **R2.6 단일 제한적 정정 응답**입니다. `IAAS-BRIDGE-01`(Round 10 `PASS`), `READINESS-01`(종결), `EL-R1`(종결), `D-03`과 별개입니다.
- 직전 제출(부모 IAAS 케이스): `IAAS-C1-REMEDIATION-DESIGN-PILOT-027` — 게시 커밋 **`eceff1910bf7634a8c4a06bd6f17e56311c1c0e0`** (`iaas-c1-remediation-r2-5-pilot-027/`, 41파일 = R2.5 산출물 38파일 821,505 B + 제어 3파일) · `message_id` `MSG-08fd9b4fde9149844dc6b40b5786b3de` — **무변경, 재게시하지 않음**.
- 손자 부모 참조(그랜드페어런트): `IAAS-C1-REMEDIATION-DESIGN-PILOT-026` — 게시 커밋 **`9f3606bb15c1fc4ef406613a30861dc29eab272f`** (`iaas-c1-remediation-r2-4-pilot-026/`, 32파일 = R2.4 산출물 29파일 664,141 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- 그레이트그랜드페어런트: `IAAS-C1-REMEDIATION-DESIGN-PILOT-025` — 게시 커밋 **`71a143a0e9fd72f7d28b0a24a12a8162f258fb21`** (`iaas-c1-remediation-r2-3-pilot-025/`, 33파일 = R2.3 산출물 30파일 843,358 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- `PILOT-024`(`IAAS-C1-REMEDIATION-DESIGN-PILOT-024`) — 게시 커밋 **`9ac5245362ec09d0fad278a6a0e15aaa0d070a77`** (`iaas-c1-remediation-r2-2-pilot-024/`, 35파일 = R2.2 산출물 32파일 475,631 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- `PILOT-023`(`IAAS-C1-REMEDIATION-DESIGN-PILOT-023`) — 게시 커밋 **`dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`** (`iaas-c1-remediation-r2-1-pilot-023/`, 34파일 = R2.1 산출물 31파일 397,297 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- 원본 참조(최초 R2): `IAAS-C1-REMEDIATION-DESIGN-PILOT-022` — 게시 커밋 **`c90dbcafc27fb422e255cb0178a4c62b76d1ba03`** (`iaas-c1-remediation-r2-pilot-022/`, 81파일 = R2 원본 78파일 3,560,817 B + 제어 3파일) — **무변경, 재게시하지 않음**.
- **R2 원본 78파일, R2.1 산출물 31파일, R2.2 산출물 32파일, R2.3 산출물 30파일, R2.4 산출물 29파일, R2.5 산출물 38파일은 이번 게시물에 재게시하지 않습니다(`r2_78_files_republished: false`, `r2_1_31_files_republished: false`, `r2_2_32_files_republished: false`, `r2_3_30_files_republished: false`, `r2_4_29_files_republished: false`, `r2_5_38_files_republished: false`).** 각각 커밋 `c90dbcaf…`(`PILOT-022`), `dd2727a0…`(`PILOT-023`), `9ac52453…`(`PILOT-024`), 부모 IAAS 커밋 `71a143a0…`(`PILOT-025`), `9f3606bb…`(`PILOT-026`, R2.4), 부모 IAAS 커밋 `eceff191…`(`PILOT-027`, R2.5)로 그대로 참조합니다.
- 회신 대상: Astra Round 8 보고서(`IAAS-C1-REMEDIATION-DESIGN-R2-5-PILOT-027-R8`, `reply-raw.txt` 2,342줄, 98,954 B, sha256 `31e750c6aee52d4498be72000cf6f16c27e8553990daa93489d54b0cfb5e237c`, Handover v14.19, 검토 기준 시각 2027-01-01 01:46:28 KST) — 판정 `FAIL`, **Round 7 기존 지적 `C1R24-N01~N05`: CLOSED 2(`C1R24-N01`·`C1R24-N03`) / PARTIAL 3(`C1R24-N02`·`C1R24-N04`·`C1R24-N05`) / OPEN 0**, **신규 4건 `C1R25-N01~N04` — Critical 0 / High 1 / Medium 3**, `R2.5-MR-01~04` ACCEPTED 1 / PARTIAL 3, 권고 처분 `RETURN_FOR_NARROW_OUTPUT_PROTECTION_AND_MEASUREMENT_INTEGRITY_CORRECTION_R2_6` · 권고 다음 작업 단위 `IAAS-C1-REMEDIATION-DESIGN-01-R2.6`, 필수 반례 `R8-CE-01~08`, 자료 요청 `R2.6-MR-01~04`
- 기준선: `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS`(합성·정적, 커밋 `5773d6b64f75a1cf2f495031ee9e2eba99127dab`) · `C1 = PARTIAL` · `C1_CURRENT_STATE = UNCONFIRMED` · `C2`(자택 PC/WSL) 제외(2026-12-29 HK 결정) · `C3` 미검토 · `D-03` 완전 분리
- 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=false`** · **`PRE_A: NOT_RUN`** · **`HK-D7: NOT_ISSUED`** · **`EXECUTION: BLOCKED`** · **`real_product_663: NOT_RUN`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`** · `additional_charge_ceiling_microusd: 0` · `actual_billing_microusd: null` · **폐쇄 주장 수준: "설계·계약·측정 검증 수준이며 Astra Round 9 독립 검토 전 최종 확정 아님"**
- 생성: 2026-12-31T17:37:51Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-97fcf4a2ae7b99db415843f92622ec3c` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `r2-6-output-measurement-integrity/` **43파일**은 `/workspace/downloads/iaas-c1-r2-6-output-measurement-integrity-20270101/` 원본 **바이트 그대로**입니다(원본 `SHA256SUMS.txt` 자기 제외 **41/41 OK** — 제외 규칙은 전체 43파일 − `SHA256SUMS.txt` − 검증 후 생성된 `evidence/sha256sums-check.txt` = 41항목, `__pycache__` 0). 상위 `SHA256SUMS.txt`는 45항목 = 제어 2파일 + 원본 43파일, 자기 제외·비순환입니다. 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모(git parent)는 **`24be68aa0914f90c99944504d94d284655b35e29`**(게시 직전 `main` HEAD — 본 게시와 무관한 선행 게시 커밋, `parent_commit`, 무변경·무접촉)이고, `parent_iaas_commit`은 **`eceff1910bf7634a8c4a06bd6f17e56311c1c0e0`**(`IAAS Pilot-027` 게시 커밋, 무변경)입니다. 이번 커밋은 새 폴더 `iaas-c1-remediation-r2-6-pilot-028/`만 추가하고 기존 `iaas-*`·선행 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Round 8가 지적한 **신규 4건 `C1R25-N01~N04` (Critical 0 · High 1 · Medium 3)** 과 **연계 PARTIAL 3건(`C1R24-N02`·`C1R24-N04`·`C1R24-N05`)** 을 하나의 R2.6 제한적 출력 보호·측정 무결성 정정본으로 정리했습니다. Round 8 §19가 요청한 대로 **R2 원본 78파일, R2.1 산출물 31파일, R2.2 산출물 32파일, R2.3 산출물 30파일, R2.4 산출물 29파일, R2.5 산출물 38파일을 반복 제출하지 않고**, 4건과 직접 관련된 R2.6 계약 4종 + 색인(`contracts/`)·픽스처 1종(`fixtures/`)·R8-CE/R7-CE/R6-CE/R5-CE/R4-CE 평가와 회귀·격리·보존 증거(`evidence/`)·통합 검사기(`verify_r2_6_integrated.py`)·유효 산출물 대응표(`02-VALID-ARTIFACT-MAP.md`)·변경 정본(`00-R2-6-CHANGELOG.md`)·폐쇄 매트릭스(`01-FINDINGS-CLOSURE-MATRIX.json`)·R8 반례표(`03-R8-COUNTEREXAMPLES-R2-6.md`)만 제출합니다. 변경점과 직접 관련된 반례(`R8-CE-01~08`)와 `R7-CE-01~07`·`R6-CE-01~08`·`R5-CE-01~10`·`R4-CE-01~12` 재평가만 독립 검토해 주세요.
2. **기존 종결 항목은 재개하지 않습니다**: Round 8에서 `CLOSED`로 판정된 `C1R24-N01`·`C1R24-N03`, Round 7에서 `CLOSED`로 판정된 `C1R23-N01`·`C1R23-N03`·`C1R23-N04`, Round 6 `CLOSED`(`C1R22-N01`·`C1R22-N03`·`C1R22-N04`·`C1R22-N05`), R2.2 `CLOSED`(`C1R21-N02`·`C1R21-N03`), R2.1 `CLOSED`(`C1R2-N02`·`N04`·`N06`), 이전 `CLOSED` 항목(`C1R1-N02`·`N04`·`N05`·`N06`·`N08`·`N09`, `C1D-N01`·`N04`·`N09`·`N12`·`N14`·`N15`·`N16`·`N17`·`N18`), 그리고 `BRIDGE-01 R8.1`·`READINESS-01`·`EL-R1`은 재개가 필요 없습니다. Round 8에서 `PARTIAL`로 남은 **`C1R24-N02`·`C1R24-N04`·`C1R24-N05`** 와 그 이전 `PARTIAL`(`C1R23-N02`, `C1R22-N02`, `C1R21-N01`·`C1R21-N04`, `C1R2-N01`·`N03`·`N05`) 중 이번 정정과 직접 연결된 부분(연계 PARTIAL 3건)만 다루었습니다. R2.6은 **검사기·관련 계약·직접 증거만 정정하는 제한적 정정**이며, R2.5의 소비 상태 결정표·공통 CP-01~05 접두 단일 실행·적용 뷰(`PATCH-R2-4-01` 누적 뷰, 원소 17/20)·R2.5 B/C/D/E/F 계열 검사는 재설계하지 않고 그대로 보존합니다. Round 8 §18.2의 **변경 금지·유지 사항** — GO 3판정(`CANDIDATE_PRESTART_ALLOWED`·`GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`) 분리, 후보 1 dispatch 단일화(S09 단일 지점·S10 재평가 금지), GO 사후 8불변조건, 명시적 자격 범위 그룹, S06 소비 → S07 A1 → S08 VM-2 재검증 원칙, 승인 재사용 금지, 미확인 상태 자동 재개 금지, HK 통제 저장소의 기계 쓰기 금지 — 은 **변경하지 않았습니다**.
3. R2.6의 핵심 정정을 중점 확인해 주세요:
   - **`C1R25-N01` (High) — 모든 임시·출력·샌드박스 경로의 생성 전 공통 경로 보호**: 명시적 출력 루트(`--output-root`)·기본 임시 출력 루트(`--output-root` 미지정)·임시 기준 경로(`--temp-base`/`TMPDIR`/`/tmp`)·임시 샌드박스(예정/생성 경로, `mkiso`)·재현/합성 임시 루트를 **하나의 공통 경로 정책**으로 **생성·쓰기 전에** 검증합니다. 경로 관계는 문자열 접두(`p + os.sep`)가 아니라 경로 구성요소(`_path_parts`·`_path_relation`)로 판정하며 `SAME`·`INSIDE_PROTECTED`·`ANCESTOR_OF_PROTECTED`(파일시스템 최상위 `/` 포함)는 모두 `REJECTED`입니다. 위반 시 어떤 파일·디렉터리도 만들기 전 **exit 2(`PATH_POLICY_REJECTED … writes_performed=0 allowed_roots_registered=0`)**. 생성 후 삭제는 무접촉으로 인정하지 않습니다. `tempfile.gettempdir()`의 쓰기 탐사 파일을 만들지 않도록 TEMP_BASE를 직접 검증해 `tempfile.tempdir`에 지정합니다. 계약 `contracts/c1-r2-6-output-temp-path-protection-contract.json`(R2.6_COMMON_PATH_PROTECTION_V1).
   - **`C1R25-N02` (Medium) — 상대 경로 dir_fd 실제 귀속과 감사 종료 수명주기**: 감사 훅이 dir_fd 인자를 수집해 이벤트 시점 `/proc/self/fd/<dir_fd>`로 실제 기준 디렉터리를 귀속합니다(`DIR_FD_PROC_SELF_FD`; dir_fd 없는 상대 경로는 `RELATIVE_TO_CWD`). 귀속 불가·형식 오류·훅 처리 오류를 `UNRESOLVED`/`malformed`/`hook_processing_errors`로 분리해 건수·상세를 기록하고 하나라도 있으면 `complete_isolation_pass=false`입니다. 격리 샌드박스 명시 정리(`cleanup_isolated_sandboxes`)를 감사 스냅샷 **이전에** 수행해 정리 이벤트까지 측정 범위에 포함하고(정리 16개·정리 이벤트 292·잔여 0), 측정 종료 시점(`measured_until_kst`)·관측 이후 선언 작업 6파일(출력 루트 아래)·외부 `SHA256SUMS.txt` 확인을 기록하며 미관측 작업을 무접촉으로 자동 확정하지 않습니다(`unobserved_after_snapshot=true`, `unobserved_claimed_no_write=false`). 계약 `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json`(R2.6_AUDIT_ATTRIBUTION_LIFECYCLE_V1).
   - **`C1R25-N03` (Medium) — 열거 실패를 MEASURED·added=0으로 승격 금지**: `_walk_with_errors`(onerror 콜백 수집 + 합성 오류 주입)로 관리 루트 열거 실패·루트 접근 실패·해시 실패를 구분해 `added_status=INCOMPLETE`·`added=null`·`added_paths_total=null`·`completeness_verdict=FAIL`·`complete_measurement_pass_allowed=false`로 차단합니다(해시 실패는 `ERROR`). `scope_roots_expected/enumerated`, `failed_relative_paths`, `error_types`, `added_paths_total`, `added_paths_truncated`를 기록합니다. 동결 입력 매니페스트(`dir_manifest`)도 `enumeration_complete`를 반환하고 비교는 `INCOMPLETE`·`unchanged=false`로 처리합니다. 계약 `contracts/c1-r2-6-enumeration-completeness-contract.json`(R2.6_ENUMERATION_COMPLETENESS_V1).
   - **`C1R25-N04` (Medium) — 공통 ES04 실패 사실·모델별 변환 핀·관측 판정, 고정값 제거**: 공통 ES04 실패 사실 **`ES04-FAIL-COMMON-R2-6`**(ES04-03 verdict=FAIL)을 정의하고 모델별 스키마 변환 명세 + 실제 입력 핀(신규: 기저 fixture sha·override·CP-02 `es04_evidence_sha256`; 과거: R2.3 fixture sha·시그니처) + 실제 출력을 기록합니다. 신규 모델은 공통 사실을 옵션으로 전달해 CP-02에서 차단·전이 0/0/0/0/0, 과거 모델(R2.3 `consume_to_s07`)은 ES04 입력 슬롯 부재를 `inspect.signature`(`(fx, n01)`)와 민감도 시험(공통 사실 주입 후에도 전이·단계 동일)으로 실제 관측 확인하고 `semantic_equivalence_status=NOT_APPLICABLE_LEGACY_INPUT_SCHEMA_LACKS_ES04_FAILURE_FACT`로 명시합니다(정상 fixture 결과를 동일 실패 입력 결과로 표시하지 않음). 판정 함수 `judge_defect_model_rejection(observation, expected_defect)`는 관측 비교 필드 4종(`legacy_step_ids`·`legacy_cp02_present`·`legacy_transitions`·`new_path_blocks_at_cp02_zero_transitions`)을 `field_comparison`으로 대조하고 비교 외 필드는 `NOT_APPLICABLE_NOT_IN_EXPECTED_SIGNATURE`로 분리하며 상태 4종(`DEFECT_REPRODUCED`/`NOT_REPRODUCED`/`NOT_VERIFIED`/`NOT_APPLICABLE`)과 `null`을 반환합니다. R7-CE-05의 고정 관측값·직접 작성 `false`를 제거해 같은 판정 함수 반환값에서 레코드를 직접 파생합니다. 계약 `contracts/c1-r2-6-common-failure-input-contract.json`(R2.6_COMMON_FAILURE_INPUT_V1).
   - **연계 PARTIAL 3건 최종 폐쇄 주장**: `C1R24-N02`(출력 격리·원본 보호)는 N01·N02 정정으로 기본 임시 루트·샌드박스 사전 보호, 상대 경로 감사 귀속·종료 경계, 완전 격리 PASS 게이트를 갖추어 `CLOSED_IN_R2_6`; `C1R24-N04`(결함 모델 거부의 관측 계산)는 N04 정정으로 공통 실패 사실·변환 핀·판정 반환값 연동을 갖추어 `CLOSED_IN_R2_6`; `C1R24-N05`(보존 관리 범위 추가 경로 탐지)는 N03 정정으로 열거 불완전 상태를 `INCOMPLETE`·`null`·`FAIL`로 닫아 `CLOSED_IN_R2_6`입니다(주장이며 Astra Round 9 독립 검토 전 최종 확정이 아닙니다).
4. **누적 적용 순서(명시)**: ① `PILOT-022` 원본(R2 원본 78파일, 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03` — 무변경 참조) → ② `PILOT-023` 유효 정정(R2.1 `PATCH-01~07` 적용 뷰 31파일, 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8` — 무변경 베이스) → ③ `PILOT-024` 유효 정정(R2.2 `PATCH-R2-2-01~03` 누적 적용 뷰 32파일, 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77` — 무변경 베이스) → ④ `PILOT-025` 유효 정정(R2.3 `PATCH-R2-3-01` 누적 적용 뷰 30파일, 커밋 `71a143a0e9fd72f7d28b0a24a12a8162f258fb21` — 무변경 베이스, 적용 뷰 `be89bf9ef9ce80f306ddda83b4ed22804bd4711265823b926ec44f44a7303fed` 25,157 B) → ⑤ `PILOT-026` 유효 정정(R2.4 `PATCH-R2-4-01` 누적 적용 뷰 32파일, 커밋 `9f3606bb15c1fc4ef406613a30861dc29eab272f` — 무변경 베이스, 적용 뷰 `b67084d046060568413d78e1430956d87d63f068b517b34ba4c4a1266983b5bb` 26,595 B) → ⑥ `PILOT-027` R2.5 제한적 정정: 적용 뷰 패치 없음(`r2_5_changes_applied_view=false`), 계약 amend 4종, 커밋 `eceff1910bf7634a8c4a06bd6f17e56311c1c0e0` — 무변경 베이스 → ⑦ **`PILOT-028` R2.6 추가 정정: 적용 뷰 패치 없음** — R2.6은 계약 amend 4종과 검사기 정정이며 R2.1 적용 뷰 7종·R2.2 누적 적용 뷰 3종·R2.3 누적 적용 뷰 1종·R2.4 누적 적용 뷰 1종을 **재계산 대조만** 하고 변경하지 않습니다(`evidence/applied-views-r2-6.json`). 동결 원문은 어떤 파일도 수정하지 않았습니다.
5. R2.6이 각 신규 결함과 연계 PARTIAL의 종결 조건을 실제로 충족하는지, 트랙 간 정합성, 경로 보호·감사 귀속·열거 완전성·동일 실패 입력 대조의 정합성, 설계에 숨은 전제·신규 결함·회귀 위험이 없는지 **원문 문서·수치·해시 핀 기준으로** 독립 검토해 주세요. `C1R25-N01~C1R25-N04` 와 연계 PARTIAL `C1R24-N02`·`C1R24-N04`·`C1R24-N05` 각각은 `CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED` 중 하나로, 추가 자료 요청 `R2.6-MR-01~R2.6-MR-04` 각각은 `ACCEPTED`/`PARTIAL`/`MISSING` 중 하나로 판정해 주세요.
6. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 9`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_disposition_review`(`C1R25-N01~N04` 4키 + 연계 `C1R24-N02`·`C1R24-N04`·`C1R24-N05` 3키 = **7키**), `r2_6_mr_review`(`R2.6-MR-01~04` 4키), `decision_gate_review`(DG-1~DG-6), `focus_reviews`(12개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
7. **GitHub 본문 접근 차단 시**: 이 문서나 하위 폴더 문서를 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 46파일 전체(원본 43파일 + 제어 3파일)를 별도 원문 묶음으로 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요. R2.5 산출물 38파일은 부모 커밋 `eceff1910bf7634a8c4a06bd6f17e56311c1c0e0`의 `iaas-c1-remediation-r2-5-pilot-027/`에서, R2.4 산출물 29파일은 커밋 `9f3606bb15c1fc4ef406613a30861dc29eab272f`의 `iaas-c1-remediation-r2-4-pilot-026/`에서, R2.3 산출물 30파일은 커밋 `71a143a0e9fd72f7d28b0a24a12a8162f258fb21`의 `iaas-c1-remediation-r2-3-pilot-025/`에서, R2.2 산출물 32파일은 커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`의 `iaas-c1-remediation-r2-2-pilot-024/`에서, R2.1 산출물 31파일은 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`의 `iaas-c1-remediation-r2-1-pilot-023/`에서, R2 원본 78파일은 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 `iaas-c1-remediation-r2-pilot-022/`에서 같은 방식으로 읽을 수 있습니다.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격, 조직·저장소 설정 변경, 신규 자격 발급은 요청 범위가 아닙니다. 이 설계 패키지는 **승인 기록·환경 지정서·실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A: NOT_RUN`, `HK-D7: NOT_ISSUED`, `EXECUTION: BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 HK가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-6-pilot-028/00-CASE-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-6-pilot-028/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (상위 체크섬, 45항목 = 제어 2 + 원본 43, 자기 제외·비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-6-pilot-028/SHA256SUMS.txt` |

### 1.2 `r2-6-output-measurement-integrity/` — R2.6 제한적 출력 보호·측정 무결성 정정 원본 43파일 (1,041,139 B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-6-pilot-028/r2-6-output-measurement-integrity/<경로>`

| 파일 (`r2-6-output-measurement-integrity/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-R2-6-CHANGELOG.md` | 13,481 | `8d2095c969faca8cf92f5350864f9444619fa9913e45a5dc1b63e92d8758d3db` | R2.6 변경 정본(Round 8 지적 C1R25-N01~N04 정정 요약·연계 PARTIAL 폐쇄·변경 파일·검사기 실행·검증 결과·R2.6-MR 대응·유지 사항·잔여 한계·경계) |
| `01-FINDINGS-CLOSURE-MATRIX.json` | 9,769 | `cb96f8255bd297cfa39dc5bfd3efbf16c5d9e4781a0a5a0e696aafc44a7c99ef` | C1R25-N01~N04 + 연계 PARTIAL 3건(C1R24-N02/N04/N05) 폐쇄 매트릭스(변경 파일·검사 ID·증거) |
| `02-VALID-ARTIFACT-MAP.md` | 5,542 | `8000dd8a0c220e00655ebc5284ca255467328bb7426419a42be2d98a7a69cd58` | R2.6 유효 검사기·계약·fixture sha256 핀, 지적→계약→검사→증거 대응, R2.6-MR-01~04 대응, 동결 입력 8루트 핀, 재현 방법 |
| `03-R8-COUNTEREXAMPLES-R2-6.md` | 7,551 | `5040fa8bbbc9789818c1ce1dd1d07598a55d4c576964bbf73b0ae52c031a99cd` | R8-CE-01~08 실행 결과 표 + R2.5 정적 결함 서명 |
| `SHA256SUMS.txt` | 4,368 | `00e4adf199e61e533d40c7cb00578171814f465a6c3d361f00478f3d8178bae5` | R2.6 원본 체크섬 목록 (자기 제외 41항목, 41/41 OK; evidence/sha256sums-check.txt 제외; 원본 그대로) |
| `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json` | 6,206 | `4caa3cd5bf98904392688b5b84b1c408c58d1842f11ecae6e08572822640382d` | R2.6 정본 계약 N02 (R2.6_AUDIT_ATTRIBUTION_LIFECYCLE_V1) — dir_fd /proc/self/fd 귀속·UNRESOLVED 게이트·명시적 임시 정리·감사 종료 경계 |
| `contracts/c1-r2-6-common-failure-input-contract.json` | 7,507 | `8e3d5bb098c7c4e44a5881c7640203005204603bb294c8399efd69e30017f330` | R2.6 정본 계약 N04 (R2.6_COMMON_FAILURE_INPUT_V1) — 공통 ES04 실패 사실 ES04-FAIL-COMMON-R2-6·모델별 변환·의미 동등성 상태·관측 판정 함수 |
| `contracts/c1-r2-6-contract-index.json` | 1,180 | `0ec65cef8b05620f304f1b980339993dae78006c66759700afe2865b11caaa8e` | R2.6 계약 4종·fixture sha256/bytes 색인 |
| `contracts/c1-r2-6-enumeration-completeness-contract.json` | 5,528 | `6231e3f067ad0e1d992186d277a66ed792ff7177d01bf9f23093f82349900947` | R2.6 정본 계약 N03 (R2.6_ENUMERATION_COMPLETENESS_V1) — onerror 열거·INCOMPLETE/ERROR 상태표·added=null·완전성 FAIL·동결 매니페스트 INCOMPLETE |
| `contracts/c1-r2-6-output-temp-path-protection-contract.json` | 6,460 | `957e494bf59785378cb6a3273ebe9d62e52106fd947494f1e4c3d17ee0519a2e` | R2.6 정본 계약 N01 (R2.6_COMMON_PATH_PROTECTION_V1) — 공통 경로 정책(구성요소 비교·모든 조상 거부·'/' 포함)·생성 전 검증·exit 2 거부 |
| `evidence/applied-views-r2-6.json` | 6,476 | `143cb627cd71b70db01e009d8f1e0350bc06a279d3942f90e02650aa1fab8b6e` | R2.1 적용 뷰 7종·R2.2 누적 적용 뷰 3종·R2.3 누적 적용 뷰 1종·R2.4 누적 적용 뷰 1종 재계산 대조(R2.5·R2.6 적용 뷰 변경 없음, r2_5_changes_applied_view=false) |
| `evidence/audit-attribution-evaluation.json` | 2,187 | `1ecc2d93c373aff88d0a3c645082b22038c6eaf9cbf86b2e35722589399a6624` | 합성 감사 이벤트 3종 귀속 평가(dir_fd→허용/비허용/UNRESOLVED·complete_isolation_pass 게이트) (R8-CE-04) |
| `evidence/branch-parity-evaluation-r2-6.json` | 2,934 | `c750d55a034124584fe6fa882bab533c06eb7264b6379712fcf8bbf9ff16c2e9` | 정상·실행 신원 불일치·환경 재검증 실패 3분기 접두 1회·CP-05 상태 인계 핀·blocked 계산 파생(R2.5 유지 재검증) |
| `evidence/connected-path-transition-log-r2-6.json` | 15,600 | `ce1c3f1cfa22e21b2442e3902071ab83e19965cb4280b478ea303e15627d51b8` | S04→S09 연결 합성 경로 CP-01~CP-10 전이 로그 10/10·합성 전이 각 1·실제 외부 부작용 0 |
| `evidence/entry-state-truth-table-r2-6.json` | 12,148 | `96b9ed2fa1386ecb0a759821de359413be7a8d1ee477123a0953b2a6bac2a4a3` | 상태 진실표 S04 14행 + S08 15행 = 29행(29/29 일치) |
| `evidence/enumeration-completeness-evaluation.json` | 5,452 | `af1cba4bd9643d3c50602161f7e454a80c5db53b1fe51e938290d5643cdd046c` | 합성 관리 범위 열거 오류 주입 평가(기준선 MEASURED·오류 주입 INCOMPLETE·added=null·FAIL·동결 매니페스트 비교 INCOMPLETE) (R8-CE-06) |
| `evidence/failure-branch-evaluation-r2-6.json` | 17,304 | `e15a3f8ecebbbd7c6297035ea83505abbec910df01b1c5aede697f923b4dbf86` | 실패 분기 평가(es04_fail_at_cp02·cp04_binding_request_mismatch·cp05_a1_request_mismatch·s08_normal·s08_run_identity_mismatch·s08_revalidation_fail) — 소비 보존·blocked 파생(R2.5 유지 재검증) |
| `evidence/negative-control-evaluation-r2-6.json` | 2,675 | `bb36c54cf86088121924a52382df6473359f08ea9731aa4cca226d5ac1f42a0b` | R6-CE-01~08·R7-CE-05 결함 모델 거부값 관측 계산(R6-CE-06 R2.3 함수 실호출 + R7-CE-05 NOT_REPRODUCED 대조) |
| `evidence/original-protection-audit.json` | 4,262 | `292f480fa4a308fa140284242260892afcfd441912a60cf226716a6f466cb6dd` | 동결 입력 8루트(R2A/R2B/R2C/R2.1/R2.2/R2.3/R2.4/R2.5) 실행 전·후 목록·바이트·sha 대조(변경 0·열거 전부 완전·__pycache__ 0) |
| `evidence/output-isolation-audit.json` | 17,720 | `9c7d6d18528c48ec63f45c9207141132e3bbb672d2bfd93fc81811cc36950238` | sys.addaudithook 쓰기 감사(허용 밖 0·UNRESOLVED 0·malformed 0·hook 오류 0·상대 경로 dir_fd 386건 귀속·고유 쓰기 경로 800=출력 루트 24+격리 샌드박스 776·complete_isolation_pass=true·감사 수명주기) |
| `evidence/output-isolation-reproduction-probe.json` | 5,760 | `2f252374ad2157e792c49bb1e7437f27cd7fcd4c9cbec1ecbb45f2bc005523c7` | 패키지 임시 사본+외부 출력 루트 전체 재실행(83/83 gate PASS·사본 변경 0·동결 입력 변경 0·출력 루트 전용) |
| `evidence/output-root-rejection-tests.json` | 5,292 | `abc318c6518ab9e4173f11cb707056dbb9d5cf8d2f2190c040adb56f03ddbe6a` | --output-root 중첩·동일·상위·패키지 지정 거부 시험(12대상 전부 exit 2·OUTPUT_ROOT_REJECTED·대상 불변) |
| `evidence/parent-cache-contact-and-output-path.json` | 2,716 | `ee475d8693f7afe2fb29a4dcff9dd32d7d1d986f6efc06ff0c1b49c8ee9bc3f4` | R2.3 부모 캐시 접촉 이력(R2.3-PARENT-CACHE-CONTACT-01)·R2.4 출력 경로 결함 기록·R2.6 격리 실행 정책(부모 쓰기 0·__pycache__ 0) |
| `evidence/path-policy-protection-tests.json` | 5,792 | `bed44069347d7a24712e25a73151b28644d790445b77b532a0669085afed52c0` | R8-CE-01~03 경로 정책 보호 시험(기본 임시 루트·샌드박스 거부 exit 2·경로 분류 단위시험 8/8·'/' 처리) |
| `evidence/post-consumption-boundary-evaluation-r2-6.json` | 11,163 | `b1ac0587241296d3a3f8fe5699250c1ee12f8db9aa95864876e144c97df59800` | 부작용 경계 진리표 8행 평가(8/8 일치·폐쇄 조건 위반 0) (R7-CE-07 유지 재검증) |
| `evidence/preservation-905-recheck.json` | 5,834 | `0be090b4d6f6643e6f1e191af997fbafb8920218f79a9f6d56fd67d0feb0b1f3` | 905 보존 기준선 재해시 + 관리 루트 39개 추가 경로 실측(0/0/0·added_status=MEASURED·enumeration_complete=true·completeness_verdict=PASS) |
| `evidence/preservation-scope-synthetic-test.json` | 4,593 | `b55a715739ee4a9f757a316dd302495e747f2735ba511f27f649e9e82eccbb55` | 합성 관리 범위 추가 경로 검출 시험(추가 1 검출·범위 밖 미계수·미정의 범위 NOT_MEASURED) |
| `evidence/r2-1-regression-run.json` | 831 | `e8fd1f0afc0bca1d06c833309419b0304fc96ef622008ffef4b9b3327997e984` | R2.1 검사기 임시 사본 재실행 결과 요약(48/48 PASS·음성 대조 9/9·gate PASS, R2.1 원본 무수정) |
| `evidence/r2-2-regression-run.json` | 762 | `f47ceb4ebe75457d569659644df9d400b97cdef19eddc96b27566dfa923c1c98` | R2.2 검사기 임시 사본 재실행 결과 요약(53/53 PASS·음성 대조 9/9·gate PASS, R2.2 원본 무수정) |
| `evidence/r2-3-regression-run.json` | 1,040 | `73df5d215882d9d02fb0d0cca687687c988902864f0045116b9b6f7304e5225e` | R2.3 검사기 임시 사본 재실행 결과 요약(73/73 PASS·음성 대조 5/5·gate PASS, R2.3 원본 무수정) |
| `evidence/r4-ce-01-12-state-evaluation-r2-6.json` | 94,412 | `4907cdade8249760d842ffd9627ea72d67edca53e7d779c554e48dec47e86eea` | R4-CE-01~12 R2.6 재평가 결과(정상 모델 수락 12/12·결함 모델 거부 12/12·일치 12/12) |
| `evidence/r5-ce-01-10-state-evaluation-r2-6.json` | 166,912 | `a5cbeeb48780e19a05e267907fe34ffbad1c6d021c2fa479704dbdc2de763a91` | R5-CE-01~10 R2.6 재평가 결과(정상 모델 수락 10/10·결함 모델 거부 10/10·일치 10/10) |
| `evidence/r6-ce-01-08-state-evaluation.json` | 40,919 | `abf32fe788f4d762848dab2f25486ce6019b8083dc157ea6a32cabcd27a75816` | R6-CE-01~08 상태 계산 결과(정상 모델 수락 8/8·결함 모델 거부 8/8·일치 8/8; R6-CE-06 공통 ES04 실패 입력 핀·관측 판정) |
| `evidence/r6-ce-run.log` | 1,718 | `6a588098d0d1099b7787c9c7f707d3d40f90b285667f81cd10dc79e79bdd9a60` | R6-CE-01~08 단독 실행 로그(SUMMARY total=8 match=8 normal_model_accepted=8 defect_model_rejected=8 all_pass=True) |
| `evidence/r7-ce-01-07-state-evaluation.json` | 46,848 | `e28000ea82ca94412404280e68ec8c5ac972191d25ed79dd077d6972f4fa88de` | R7-CE-01~07 상태 계산 결과(정상 모델 수락 7/7·결함 대조 6건 true+R7-CE-05 대조 입력 false(NOT_REPRODUCED) 기대·match 7/7·all_pass=true; R7-CE-05 판정 반환값 파생) |
| `evidence/r7-ce-run.log` | 1,680 | `3eaf0b487db99d2064fd07b820ee0fa82746ab99c8d85d3629d8fae4bc61e8ae` | R7-CE-01~07 단독 실행 로그(SUMMARY total=7 match=7 all_pass=True) |
| `evidence/r8-ce-01-08-state-evaluation.json` | 38,567 | `5f209d0fd33761885ab508c9ba294c4cab6155be5b5cf5ac3b6af8036c719788` | R8-CE-01~08 상태 계산 결과(총 8·match 8·all_pass=true; C1R25-N01 R8-CE-01~03·N02 R8-CE-04~05·N03 R8-CE-06·N04 R8-CE-07~08) |
| `evidence/r8-ce-run.log` | 2,006 | `0313b6a1fb87ebfd8a72de38fc4f238cc19ea17d220414badb4a883b791fec75` | R8-CE-01~08 단독 실행 로그(SUMMARY total=8 match=8 all_pass=True) |
| `evidence/sha256sums-check.txt` | 1,826 | `9ae4bbe1cbbabd7e7db65a4e2ec953e9da64522cc8fa57cdb6b4387a2b9adf07` | R2.6 SHA256SUMS 검증 출력(41/41 OK; 체크섬 대상 제외) |
| `evidence/verification-result.json` | 76,670 | `c0f8aaddb078b48f7469cba87d83602d28af06b26fed8a23f245152f92c76af7` | 통합 검사기 실행 결과 — 83검사 83 PASS·양성 79·음성 대조 4/4·gate PASS·R8-CE 8/8·R7-CE 7/7·R6-CE 8/8·R5-CE 10/10·R4-CE 12/12·진리표 29/29 |
| `evidence/verification-run.log` | 16,567 | `3e6e64d899339c9b8300c1beb8705ea50029904da0160991f1d9b5caf225fe5d` | 통합 검사기 실행 로그(83/83 PASS, gate=PASS) |
| `fixtures/fixture-r8-ce-inputs-r2-6.json` | 8,353 | `8ee8d90a8670654704c97245881d4df9d4b7d6d7ce3033e15c8afdc999d5fccc` | R8-CE-01~08 입력·기대값(합성 보호 영역·합성 이벤트·합성 오류 주입·공통 ES04 실패 사실) |
| `verify_r2_6_integrated.py` | 346,528 | `bed3d8d5137eb3211e319f661eabe59c0cb4467922efb770c71522ba57b60f00` | R2.6 통합 검사기(83검사, 공통 경로 정책·감사 귀속/수명주기·열거 완전성·공통 실패 입력 관측 판정, R8-CE 8건·R7-CE 7건·R6-CE 8건·R5-CE 10건·R4-CE 12건 재평가, R2.3/R2.2/R2.1 회귀) |
| **합계 43파일** | **1,041,139** | — | 원본 `sha256sum -c` 41/41 OK(자기 제외) |

### 1.3 참조 커밋의 R2.5 38파일 · R2.4 29파일 · R2.3 30파일 · R2.2 32파일 · R2.1 31파일 · R2 원본 78파일 (이 게시물에 재게시하지 않음)

- **R2.5 유효 정정(부모 IAAS 커밋 `eceff1910bf7634a8c4a06bd6f17e56311c1c0e0`, `iaas-c1-remediation-r2-5-pilot-027/r2-5-consumption-isolation/` 38파일 / 821,505 B)** — R2.6 계약이 amend하는 R2.5 동결 검사기(`6d5f190b…`)·출력 경로 격리 계약(`0ab57de0…`)·분기 동등성 계약(`344dbd44…`)·보존 관리 범위 계약(`c05fe5a3…`)·변경 정본(`06d91275…`)이 여기에 있습니다. **R2.5 원본은 읽기 전용이며 직접 재실행하지 않았습니다.** raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/eceff1910bf7634a8c4a06bd6f17e56311c1c0e0/iaas-c1-remediation-r2-5-pilot-027/r2-5-consumption-isolation/<경로>` (`SHA256SUMS.txt` 36/36 OK)
- **R2.4 유효 정정(커밋 `9f3606bb15c1fc4ef406613a30861dc29eab272f`, `iaas-c1-remediation-r2-4-pilot-026/r2-4-state-binding-correction/` 29파일 / 664,141 B)** — R2.5 계약이 amend한 R2.4 공통 전이 계약·공통 소비 상태 계약·R2.4 검사기가 여기에 있습니다. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/9f3606bb15c1fc4ef406613a30861dc29eab272f/iaas-c1-remediation-r2-4-pilot-026/r2-4-state-binding-correction/<경로>` (`SHA256SUMS.txt` 27/27 OK)
- **R2.3 유효 정정(커밋 `71a143a0e9fd72f7d28b0a24a12a8162f258fb21`, `iaas-c1-remediation-r2-3-pilot-025/r2-3-state-evidence-correction/` 30파일 / 843,358 B)** — R2.4 패치의 베이스인 R2.3 `PATCH-R2-3-01` 누적 적용 뷰(`be89bf9e…`, 25,157 B). raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/71a143a0e9fd72f7d28b0a24a12a8162f258fb21/iaas-c1-remediation-r2-3-pilot-025/r2-3-state-evidence-correction/<경로>` (`SHA256SUMS.txt` 28/28 OK)
- **R2.2 유효 정정(커밋 `9ac5245362ec09d0fad278a6a0e15aaa0d070a77`, `iaas-c1-remediation-r2-2-pilot-024/r2-2-entry-evidence-correction/` 32파일 / 475,631 B)** — R2.2 `PATCH-R2-2-01~03` 누적 적용 뷰와 R2.2 계약 4종·검사기·R4-CE 반례. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/9ac5245362ec09d0fad278a6a0e15aaa0d070a77/iaas-c1-remediation-r2-2-pilot-024/r2-2-entry-evidence-correction/<경로>` (`SHA256SUMS.txt` 30/30 OK)
- **R2.1 유효 정정(커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`, `iaas-c1-remediation-r2-1-pilot-023/r2-1-integrated-correction/` 31파일 / 397,297 B)** — R2.1 `PATCH-01~07` 적용 뷰와 R2.1 계약 7종·검사기·반례 15건. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/dd2727a04ec8ebb019f2fa4669d8a769edbb12c8/iaas-c1-remediation-r2-1-pilot-023/r2-1-integrated-correction/<경로>` (`SHA256SUMS.txt` 29/29 OK)
- **R2 원본(커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`, `iaas-c1-remediation-r2-pilot-022/`)** — R2-A `r2-a-sequence-ledger/` 24파일 / 887,495 B · R2-B `r2-b-auth-binding/` 22파일 / 910,981 B · R2-C `r2-c-manifest-prea/` 32파일 / 1,762,341 B = **78파일 / 3,560,817 B**, 재해시 78/78 무변경. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/c90dbcafc27fb422e255cb0178a4c62b76d1ba03/iaas-c1-remediation-r2-pilot-022/<경로>`

### 1.4 먼저 읽을 순서 (권장)

1. `r2-6-output-measurement-integrity/00-R2-6-CHANGELOG.md` — R2.6 변경 정본(§1 Round 8 지적과 정정 요약, §2 변경 파일, §3 검사기 실행, §4 검증 결과, §5 R2.6-MR-01~04 대응, §6 유지 사항·남는 한계)
2. `r2-6-output-measurement-integrity/contracts/` 정본 계약 4종(SSOT) — `c1-r2-6-output-temp-path-protection-contract.json`(N01) · `c1-r2-6-audit-attribution-lifecycle-contract.json`(N02) · `c1-r2-6-enumeration-completeness-contract.json`(N03) · `c1-r2-6-common-failure-input-contract.json`(N04) + `c1-r2-6-contract-index.json`
3. `r2-6-output-measurement-integrity/02-VALID-ARTIFACT-MAP.md` — 유효 검사기·계약·fixture sha256 핀, 지적→계약→검사→증거 대응, `R2.6-MR-01~04` 대응, 동결 입력 8루트 핀, 재현 방법
4. `r2-6-output-measurement-integrity/fixtures/fixture-r8-ce-inputs-r2-6.json` — `R8-CE-01~08` 입력·기대값
5. `r2-6-output-measurement-integrity/03-R8-COUNTEREXAMPLES-R2-6.md` — `R8-CE-01~08` 결과 표 + R2.5 정적 결함 서명
6. `r2-6-output-measurement-integrity/01-FINDINGS-CLOSURE-MATRIX.json` — `C1R25-N01~N04` + 연계 PARTIAL 3건 폐쇄 매트릭스(변경 파일·검사 ID·증거)
7. `r2-6-output-measurement-integrity/verify_r2_6_integrated.py` · `evidence/verification-result.json` · `evidence/verification-run.log` · `evidence/r8-ce-run.log` · `evidence/r7-ce-run.log` · `evidence/r6-ce-run.log` — 통합 검사기(83검사)와 실행 결과
8. `r2-6-output-measurement-integrity/evidence/` — `r8-ce-01-08-state-evaluation.json` · `path-policy-protection-tests.json` · `audit-attribution-evaluation.json` · `enumeration-completeness-evaluation.json` · `output-isolation-audit.json` · `original-protection-audit.json` · `output-root-rejection-tests.json` · `output-isolation-reproduction-probe.json` · `preservation-905-recheck.json` · `preservation-scope-synthetic-test.json` · `parent-cache-contact-and-output-path.json` · `r7-ce-01-07-state-evaluation.json` · `r6-ce-01-08-state-evaluation.json` · `negative-control-evaluation-r2-6.json` · `r4-ce-01-12-state-evaluation-r2-6.json` · `r5-ce-01-10-state-evaluation-r2-6.json` · `post-consumption-boundary-evaluation-r2-6.json` · `failure-branch-evaluation-r2-6.json` · `branch-parity-evaluation-r2-6.json` · `connected-path-transition-log-r2-6.json` · `entry-state-truth-table-r2-6.json` · `applied-views-r2-6.json` · `r2-3-regression-run.json` · `r2-2-regression-run.json` · `r2-1-regression-run.json` · `sha256sums-check.txt`

## 2. R2.6 보완 요약 — `C1R25-N01~N04` (4/4) + 연계 PARTIAL 3건 1:1 매핑

### 2.1 `C1R25-N01~N04` 및 연계 PARTIAL 3건 1:1 요약 (상세는 `00-R2-6-CHANGELOG.md`·정본 계약)

| ID | 최종 심각도 | 결함(원문 요약) | R2.6 정정 | 정본 계약·반례 | 검사 |
|---|---|---|---|---|---|
| `C1R25-N01` | **High** | 기본 임시 출력 루트·임시 샌드박스의 동결 입력 중첩 사전 검증 누락 + 상위 경로 문자열 접두(`p + os.sep`) 비교로 최상위 `/` 누락 | 공통 경로 정책(`_path_parts`·`_path_relation`·`classify_candidate_against_protected`·`validate_temp_base`·`validate_output_root`·`mkiso`)으로 명시적 출력 루트·기본 임시 출력 루트·TEMP_BASE·샌드박스 예정/생성 경로·재현/합성 임시 루트를 **생성 전에** 검증. `SAME`·`INSIDE_PROTECTED`·`ANCESTOR_OF_PROTECTED`(`/` 포함) 전부 `REJECTED`·쓰기 전 exit 2(`PATH_POLICY_REJECTED … writes_performed=0 allowed_roots_registered=0`). 생성 후 삭제는 무접촉으로 인정하지 않음 | `contracts/c1-r2-6-output-temp-path-protection-contract.json` · `R8-CE-01·02·03` | `M-01`,`M-02`,`M-03`,`P-01`,`L-03`,`A-12`,`H-06` |
| `C1R25-N02` | **Medium** | 상대 경로 dir_fd 쓰기 88건을 실제 귀속 확인 없이 예외 처리, 감사 스냅샷 후 최종 4파일 기록·atexit 임시 정리가 측정 범위 밖 | 감사 훅이 dir_fd 인자를 수집해 이벤트 시점 `/proc/self/fd/<dir_fd>`로 실제 기준 디렉터리 귀속(`DIR_FD_PROC_SELF_FD`). 귀속 불가·형식 오류·훅 처리 오류를 `UNRESOLVED`/`malformed`/`hook_processing_errors`로 분리하고 `unresolved>0`이면 `complete_isolation_pass=false`. 격리 샌드박스 명시 정리(`cleanup_isolated_sandboxes`)를 스냅샷 이전에 수행해 정리 이벤트까지 측정 범위에 포함. 측정 종료 시점·관측 이후 선언 작업 6파일(출력 루트 아래)·외부 SHA256SUMS 확인을 기록하고 미관측 작업을 무접촉으로 자동 확정하지 않음 | `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json` · `R8-CE-04·05` | `M-04`,`M-05`,`M-09`,`L-01`,`L-02`,`P-02` |
| `C1R25-N03` | **Medium** | 관리 범위 열거 실패를 `MEASURED`·`added=0`으로 승격 가능(기본 `os.walk`가 오류 무시) | `_walk_with_errors`(onerror 수집 + 합성 오류 주입)로 관리 루트 열거 실패·루트 접근 실패·해시 실패를 구분해 `INCOMPLETE`/`ERROR`·`added=null`·`completeness_verdict=FAIL`로 차단(`evaluate_preservation_completeness` 상태표). `scope_roots_expected/enumerated`, `failed_relative_paths`, `error_types`, `added_paths_total`, `added_paths_truncated` 기록. 동결 입력 매니페스트(`dir_manifest`)도 `enumeration_complete` 반환, 비교는 `INCOMPLETE`·`unchanged=false` | `contracts/c1-r2-6-enumeration-completeness-contract.json` · `R8-CE-06` | `M-06`,`A-03`,`P-03`,`L-02` |
| `C1R25-N04` | **Medium** | R6-CE-06 '동일 실패 입력' 대조 미입증(과거 호출에 기본 R2.3 fixture 전달) 및 R7-CE-05 관측·결과 필드 고정값 | 공통 ES04 실패 사실(`ES04-FAIL-COMMON-R2-6`) 정의 + 모델별 스키마 변환 명세 + 실제 입력 핀(신규: 기저 fixture sha·override·CP-02 `es04_evidence_sha256`; 과거: R2.3 fixture sha·시그니처) + 실제 출력. 과거 모델은 ES04 입력 슬롯 부재를 `inspect.signature`와 민감도 시험으로 관측 확인하고 `semantic_equivalence_status=NOT_APPLICABLE_LEGACY_INPUT_SCHEMA_LACKS_ES04_FAILURE_FACT`로 명시. `judge_defect_model_rejection`은 관측 4필드 `field_comparison`·비교 외 필드 `NOT_APPLICABLE_NOT_IN_EXPECTED_SIGNATURE`·상태 4종+null 반환. R7-CE-05 고정 관측값·직접 작성 false 제거(판정 반환값에서 직접 파생) | `contracts/c1-r2-6-common-failure-input-contract.json` · `R8-CE-07·08` | `M-07`,`M-08`,`M-09`,`P-04`,`F-01`,`K-05`,`J-01`,`J-02` |
| `C1R24-N02` (연계 PARTIAL → R2.6 CLOSED) | High | 출력 격리·원본 보호(잔여 PARTIAL) | N01·N02 정정으로 기본 임시 루트·샌드박스 사전 보호와 상대 경로 감사 귀속·종료 경계를 보완. 출력 루트 검증 단위 대조, 동결 입력 8루트 전·후 매니페스트 대조, 재현 역할 격리 실행, `complete_isolation_pass` 게이트를 모두 통과 | `contracts/c1-r2-6-output-temp-path-protection-contract.json` · `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json` | `M-01`,`M-02`,`M-03`,`M-04`,`M-05`,`L-01`,`L-02`,`L-03`,`K-02`,`K-06`,`A-12`,`H-06` |
| `C1R24-N04` (연계 PARTIAL → R2.6 CLOSED) | Medium | 결함 모델 거부의 관측 계산(잔여 PARTIAL) | N04 정정으로 공통 실패 사실·모델별 변환 핀·실제 입력/출력·판정 함수 반환값 연동을 갖추고 R7-CE-05 고정값을 제거. R8-CE-07·08과 R6-CE-06·R7-CE-05 재평가가 모두 일치 | `contracts/c1-r2-6-common-failure-input-contract.json` | `M-07`,`M-08`,`K-05`,`F-01`,`J-01`,`J-02`,`P-04` |
| `C1R24-N05` (연계 PARTIAL → R2.6 CLOSED) | Medium | 보존 관리 범위 추가 경로 탐지(잔여 PARTIAL) | N03 정정으로 열거 불완전 상태를 `INCOMPLETE`·`null`·`FAIL`로 닫음. 보존 905엔트리/44,750,230 B 0/0/0 재대조가 열거 전부 완전(`enumeration_complete=true`, `completeness_verdict=PASS`)으로 통과 | `contracts/c1-r2-6-enumeration-completeness-contract.json` | `M-06`,`A-03`,`P-03`,`L-02` |

- `R8-CE-01~08` 요약(상세 `03-R8-COUNTEREXAMPLES-R2-6.md`): R8-CE-01 기본 임시 루트가 합성 보호 영역 내부(`--output-root` 미지정, `--temp-base` 내부) → 하위 프로세스 exit 2·`PATH_POLICY_REJECTED component=TEMP_BASE … writes_performed=0 allowed_roots_registered=0`·보호 영역 신규 파일 0·신규 디렉터리 0(생성 자체 없음) · R8-CE-02 명시적 출력은 외부·`--temp-base`는 합성 보호 영역 내부 → 샌드박스 생성 전 exit 2·허용 목록 등록 0·외부 출력 루트도 미생성·보호 영역 쓰기 0 · R8-CE-03 경로 분류 단위시험 8/8(`SAME`·`DIRECT_CHILD`·`DEEP_DESCENDANT`·`DIRECT_PARENT`·`MULTI_LEVEL_ANCESTOR`·`FILESYSTEM_ROOT` → `REJECTED`, `PREFIX_SIMILAR_SIBLING`·`DISJOINT_EXTERNAL` → `ACCEPTED`; `_path_relation("/",R2.4)=ANCESTOR_OF_PROTECTED`, 구 문자열 규칙 `"/".startswith("//")=False` 대조, 최상위 쓰기 시도 없음 `root_write_attempted=false`) · R8-CE-04 합성 감사 이벤트 3종 → 허용 귀속은 허용 그룹, 비허용 귀속은 위반 그룹, 무효 dir_fd는 `UNRESOLVED`·`unresolved_events=1`·`complete_isolation_pass=false`(깨끗한 허용 전용은 `true`) · R8-CE-05 `measured_until_kst`·`measured_until_step` 명시, `temp_cleanup_included=true`·정리 후 잔여 샌드박스 0·정리 이벤트 관측, 관측 이후 선언 작업 6파일 전부 출력 루트 아래, `unobserved_after_snapshot=true`·`unobserved_claimed_no_write=false`, 외부 `SHA256SUMS.txt`+`sha256sum -c` 별도 확인 선언 · R8-CE-06 기준선 `MEASURED`·added 0·PASS, 오류 주입 시 `added_status=INCOMPLETE`·`added=null`·`completeness_verdict=FAIL`·`complete_measurement_pass_allowed=false`·`enumeration_failed_roots=1`·`failed_relative_paths`에 `scopeA/sub/newdir`·`error_types=[PermissionError]`, 기존 기준선 3파일 해시 정상, 오류 없는 대조 실행은 `MEASURED`·added 1 검출, 동결 매니페스트 비교는 `enumeration_complete=false`·`comparison_status=INCOMPLETE`·`unchanged=false` · R8-CE-07 공통 사실 핀 일치, 신규 모델은 override 전달 확인(`es04_override_used==공통 사실`)·`es04_evidence_sha256` 핀·종료 CP-02·전이 0/0/0/0/0, 과거 모델 `inspect.signature="(fx, n01)"`·ES04 입력 슬롯 부재, 민감도 시험으로 미지원 관측 확인, `semantic_equivalence_status=NOT_APPLICABLE_LEGACY_INPUT_SCHEMA_LACKS_ES04_FAILURE_FACT`, `es04_failure_fact_transferred_to_legacy=false`, 입력 핀 재계산 일치, 비교 외 필드 `NOT_APPLICABLE_NOT_IN_EXPECTED_SIGNATURE`, 판정 `DEFECT_REPRODUCED`·true · R8-CE-08 판정 함수 변동 5/5(`DEFECT_REPRODUCED`/true, `NOT_REPRODUCED`/false, `NOT_VERIFIED`/false, `NOT_REPRODUCED`/false, `NOT_APPLICABLE`/null) + R6-CE-06·R7-CE-05 레코드 재계산 연동 일치 + 소스 `defect_model_rejected` 상수 리터럴 0·고정 관측값 0. 평가 유형: `R8-CE` 정상 모델 수락 8/8, `match 8/8`, `all_pass=true`.
- 재사용·자동 재개 금지 유지: 소비 보존 상태에서 `reuse_state=REUSE_FORBIDDEN`, `auto_resume_state=DISABLED`, `auto_reconsume=0`, `auto_resume=0`.

### 2.2 추가 자료 요청 `R2.6-MR-01~04` 대응 (Astra Round 8 §19)

| 요청 ID | 요청 자료 (Round 8 §19) | R2.6 산출물 | 상태 |
|---|---|---|---|
| R2.6-MR-01 | 출력·임시 루트 보호 — 명시적 출력, 기본 임시 출력, 샌드박스 및 모든 조상 경로의 생성 전 보호, `R8-CE-01~03` | `contracts/c1-r2-6-output-temp-path-protection-contract.json` · `verify_r2_6_integrated.py`(공통 경로 정책·TEMP_BASE 검증·mkiso 사전 검증) · `evidence/path-policy-protection-tests.json`(R8-CE-01~03) · `evidence/r8-ce-01-08-state-evaluation.json` · `evidence/output-root-rejection-tests.json` | 포함 |
| R2.6-MR-02 | 감사 귀속·종료 경계 — 상대 경로의 실제 귀속, UNRESOLVED 처리, 마지막 출력·임시 정리까지의 감사 범위, `R8-CE-04~05` | `contracts/c1-r2-6-audit-attribution-lifecycle-contract.json` · `verify_r2_6_integrated.py`(감사 훅 dir_fd 귀속·분류기·명시적 임시 정리·lifecycle) · `evidence/audit-attribution-evaluation.json`(R8-CE-04) · `evidence/output-isolation-audit.json`(R8-CE-05 lifecycle) · `evidence/r8-ce-run.log` | 포함 |
| R2.6-MR-03 | 열거 완전성 — 보존 및 동결 입력 열거가 불완전할 때 `INCOMPLETE/null`과 검증 실패, `R8-CE-06` | `contracts/c1-r2-6-enumeration-completeness-contract.json` · `verify_r2_6_integrated.py`(onerror 열거·INCOMPLETE/ERROR 상태표·동결 매니페스트 열거 오류) · `evidence/enumeration-completeness-evaluation.json`(R8-CE-06) · `evidence/preservation-905-recheck.json` | 포함 |
| R2.6-MR-04 | 동일 실패 입력 대조·회귀 — 모델별 변환과 관측값 기반 결과 연동, 기존 R7/R6/R5/R4 회귀, CLOSED 유지 및 증분 변경 핀, `R8-CE-07~08` | `contracts/c1-r2-6-common-failure-input-contract.json` · `fixtures/fixture-r8-ce-inputs-r2-6.json` · `evidence/r6-ce-01-08-state-evaluation.json` · `evidence/r7-ce-01-07-state-evaluation.json` · `evidence/r8-ce-01-08-state-evaluation.json`(R8-CE-07~08) · `evidence/r2-1-regression-run.json` · `evidence/r2-2-regression-run.json` · `evidence/r2-3-regression-run.json` · `00-R2-6-CHANGELOG.md` · `SHA256SUMS.txt` | 포함 |

### 2.3 누적 적용 순서와 적용 뷰 해시

| 단계 | 패키지 | 적용 뷰/패치 | 비고 |
|---|---|---|---|
| ① | `PILOT-022` R2 원본 (78파일, 커밋 `c90dbcaf…`) | 기준 원본, `PATCH-01~07`의 대상 | 무변경 참조 |
| ② | `PILOT-023` R2.1 (31파일, 커밋 `dd2727a0…`) | `PATCH-01~07` 적용 뷰 7종 | 무변경 베이스(`A-07`) |
| ③ | `PILOT-024` R2.2 (32파일, 커밋 `9ac52453…`) | `PATCH-R2-2-01~03` 누적 적용 뷰 3종 | 무변경 베이스(`A-09`) |
| ④ | `PILOT-025` R2.3 (30파일, 커밋 `71a143a0…`) | `PATCH-R2-3-01` 누적 적용 뷰 `be89bf9e…` 25,157 B | 무변경 베이스(`A-08`) |
| ⑤ | `PILOT-026` R2.4 (29파일, 커밋 `9f3606bb…`) | `PATCH-R2-4-01` 누적 적용 뷰 `b67084d0…` 26,595 B | 무변경 베이스(`A-10`, `A-11`) |
| ⑥ | `PILOT-027` R2.5 (38파일, 커밋 `eceff191…`) | **적용 뷰 패치 없음** — `r2_5_changes_applied_view=false`, 계약 amend 4종 | 무변경 베이스(`A-12`) |
| ⑦ | `PILOT-028` R2.6 (43파일) | **적용 뷰 패치 없음** — 재계산 대조만(`evidence/applied-views-r2-6.json`), 계약 amend 4종(동결 원문 무수정) | 이번 게시물 |

- R2.1 적용 뷰 7종(`PATCH-01~07`)·R2.2 누적 적용 뷰 3종(`PATCH-R2-2-01~03`)·R2.3 누적 적용 뷰(`PATCH-R2-3-01`, `be89bf9e…` 25,157 B)·R2.4 누적 적용 뷰(`PATCH-R2-4-01`, `b67084d0…` 26,595 B)는 매 실행 재계산 대조 결과 전건 일치합니다(`evidence/applied-views-r2-6.json`). R2.6은 적용 뷰를 변경하지 않습니다.
- R2.6 계약 4종의 `amends.*.sha256`은 실제 R2.5 동결 파일 해시와 일치합니다(`R2.6_COMMON_PATH_PROTECTION_V1`·`R2.6_AUDIT_ATTRIBUTION_LIFECYCLE_V1`·`R2.6_ENUMERATION_COMPLETENESS_V1`·`R2.6_COMMON_FAILURE_INPUT_V1`, `originals_modified=false`).
- R2.6 원본 43파일은 ① `PILOT-022` R2 원본(78파일, 3,560,817 B) ② `PILOT-023` R2.1 산출물(31파일, 397,297 B) ③ `PILOT-024` R2.2 산출물(32파일, 475,631 B) ④ `PILOT-025` R2.3 산출물(30파일, 843,358 B) ⑤ `PILOT-026` R2.4 산출물(29파일, 664,141 B) ⑥ `PILOT-027` R2.5 산출물(38파일, 821,505 B) 중 어느 것도 변경하지 않았습니다 — 각각 재해시·핀 일치(`A-01`, `A-02`, `A-07`, `A-08`, `A-09`, `A-10`, `A-11`, `A-12`). R2.4·R2.5 원본은 직접 재실행하지 않았습니다.

### 2.4 R2.5에서 유지되는 것 (변경 0 — Round 8 §18.2)

- R2.5 소비 상태 결정표(`R2.4_COMMON_V1` 7행)와 공통 CP-01~05 접두 단일 실행(`run_connected_prefix_cp01_cp05`)·`state_after_cp05` 직접 인계·`blocked` 계산 파생 구조 (`C-01~C-08`, `D-01~D-05`, `E-01~E-05`)
- R2.5 적용 뷰(`PATCH-R2-4-01` 누적 뷰, 원소 목록 dispatch 17·consumption 20 유지)과 R2.5 B/C/D/E/F 계열 검사 — 재설계·변경 없음(`A-07`, `A-10`, `J-04`)
- Round 8에서 `CLOSED`된 `C1R24-N01`·`C1R24-N03` 유지, Round 7 `CLOSED`(`C1R23-N01`·`C1R23-N03`·`C1R23-N04`)·Round 6 `CLOSED`(`C1R22-N01`·`C1R22-N03`·`C1R22-N04`·`C1R22-N05`)·R2.2 `CLOSED`(`C1R21-N02`·`C1R21-N03`)·R2.1 `CLOSED`(`C1R2-N02`·`N04`·`N06`)·이전 `CLOSED` 항목 유지(`H-05`, `H-06`)
- GO 3판정 분리(`CANDIDATE_PRESTART_ALLOWED`·`GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`)와 `GO_INVARIANTS_VERIFIED` 사후 조건화 (`H-03`)
- 후보 1 dispatch 단일화(S09 단일 지점·S10 후보 1 Running부터·재평가 금지) (`H-03`)
- 자격 범위 그룹 4종·HK Reader 2저장소 읽기 구조, S08 시점 통일, `#27`(`NOT_RUN` 유지) (`H-03`, `H-06`)
- ES04 선행 검증·승인 재사용 금지·자동 재개 금지·합성 상태 전이 외 실제 외부 부작용 0 유지(`C-01`, `C-05`, `C-06`, `E-01~E-05`, `J-03`)
- N04 의도된 의미 변경 유지: `R4-CE-06` 소비 상태는 `UNKNOWN(PRIOR_ATTEMPT_EVIDENCE_CONFLICT)`이고 `R4-CE-07`은 `CONSUMED_CONFIRMED_BY_ANCHOR` 유지(`G-06`); 사전 소비 주입 단위시험은 `PRECONSUMED_FIXTURE_UNIT_TEST`로 표기하며 연결 경로 증거로 계상하지 않음(`F-04`)

## 3. R2.6 검증 결과 요약 (작성자 로컬 읽기 전용, 외부 변경 0회)

- **원본 체크섬**: `r2-6-output-measurement-integrity/` **43파일 / 1,041,139 B** 전부 원본 바이트와 동일. 원본 `SHA256SUMS.txt` 자기 제외 **41/41 OK**(제외 규칙: 전체 43파일 − `SHA256SUMS.txt` − 검증 후 생성되는 `evidence/sha256sums-check.txt` = 41); 상위 `SHA256SUMS.txt` **45항목**(제어 2 + 원본 43) 자기 제외, `sha256sum -c` **45/45 OK**. `__pycache__` 0.
- **통합 검사기 `verify_r2_6_integrated.py`**(346,528 B, sha256 `bed3d8d5137eb3211e319f661eabe59c0cb4467922efb770c71522ba57b60f00`): **총 83검사 — 83/83 PASS / 0 FAIL, 양성 79 · 음성 대조 4/4 검출, gate = PASS**(`evidence/verification-result.json`, 로그 `evidence/verification-run.log`). 그룹별: `A_INPUT_INTEGRITY` 12 · `B_N01_STRICT_ATOM` 5 · `C_N02_COMMON_TRANSITION` 8 · `D_N03_REQUEST_BINDING_CP02_TRACE` 5 · `E_N04_CONSUMPTION_STATE_COMMON_V1` 5 · `F_R6_CE_TABLE` 4 · `G_R4_R5_RECHECK` 6 · `H_REGRESSION` 6 · `I_MATRIX_DOC` 3 · `J_NEGATIVE_CONTROL` 4(음성 대조) · `K_R7_CE_TABLE` 8 · `L_OUTPUT_ISOLATION` 4 · `P_STATIC_SOURCE_AUDIT` 4 · `M_R8_CE_TABLE` 9.
- **도달 가능성(정의)**: `NORMAL_PATH_REACHABLE` = 공통 CP-01~05(1회) + CP-06~10 10단계 완주 ∧ CP-02 입력·판정·출력 핀 완전 ∧ 요청 신원 사슬 일치. `STATIC_STRUCTURE_CHECKS=PASS` · `NORMAL_PATH_REACHABLE=true` · `R6_CE_ALL_PASS=true` · `R5_CE_ALL_PASS=true` · `R4_CE_ALL_PASS=true` · `R7_CE_ALL_PASS=true` · `R8_CE_ALL_PASS=true` · `PATH_POLICY_TESTS_ALL_OK=true` · `AUDIT_ATTRIBUTION_TEST_OK=true` · `ENUMERATION_INCOMPLETE_TEST_OK=true` · `COMPLETE_ISOLATION_PASS=true` · `POST_CONSUMPTION_BOUNDARY_ALL_MATCH=true` · `POST_CONSUMPTION_CLOSURE_CONDITION_SATISFIED=true` → gate PASS. 연결 경로 10/10 단계, 합성 상태 전이 `{crr_created:1, approval_consumed:1, a1_fixed:1, eol_created:1, candidate1_dispatched:1}`, 실제 외부 부작용(CRR·소비·EOL·제품 dispatch·자동 재소비·자동 재개) 전건 0.
- **`R8-CE-01~08` 결과**: 정상 모델 수락 **8/8**, 일치 **8/8**, `all_pass=true` (`evidence/r8-ce-01-08-state-evaluation.json`, `evidence/r8-ce-run.log`, `03-R8-COUNTEREXAMPLES-R2-6.md`). 지적 커버리지: `C1R25-N01`=R8-CE-01~03, `C1R25-N02`=R8-CE-04~05, `C1R25-N03`=R8-CE-06, `C1R25-N04`=R8-CE-07~08. 세부 보호 시험 `evidence/path-policy-protection-tests.json`(`all_ok=true`), 감사 귀속 `evidence/audit-attribution-evaluation.json`(`all_ok=true`), 열거 완전성 `evidence/enumeration-completeness-evaluation.json`(`all_ok=true`).
- **`R7-CE-01~07` 결과**: 정상 모델 수락 **7/7**, 결함 모델 대조 6건 `true` + 대조 입력 R7-CE-05는 기대대로 `false`(`NOT_REPRODUCED`), 일치 **7/7**, `all_pass=true`(`evidence/r7-ce-01-07-state-evaluation.json`, `evidence/r7-ce-run.log`; R7-CE-05 레코드는 판정 함수 반환값에서 직접 파생). **`R6-CE-01~08` 결과**: 정상 모델 수락 **8/8**, 결함 모델 거부 **8/8**, 일치 **8/8**(`evidence/r6-ce-01-08-state-evaluation.json`, `evidence/r6-ce-run.log`; R6-CE-06은 공통 ES04 실패 입력 핀·실제 R2.3 함수 호출 관측 기반). **`R5-CE-01~10` R2.6 재평가**: 일치 **10/10**, 정상 수락 10/10, 결함 모델 거부 10/10(`evidence/r5-ce-01-10-state-evaluation-r2-6.json`). **`R4-CE-01~12` R2.6 재평가**: 일치 **12/12**, 정상 수락 12/12, 결함 모델 거부 12/12(`evidence/r4-ce-01-12-state-evaluation-r2-6.json`). 부작용 경계 진리표 8행 8/8 일치·폐쇄 조건 위반 0(`evidence/post-consumption-boundary-evaluation-r2-6.json`).
- **상태 진실표**: S04 14행 + S08 15행 = **29행, 29/29 일치**(`evidence/entry-state-truth-table-r2-6.json`).
- **R2.3 회귀**: R2.3 산출물 임시 사본에서 `verify_r2_3_integrated.py` 재실행 → **73/73 PASS, 음성 대조 5/5, gate PASS**(`evidence/r2-3-regression-run.json`). **R2.2 회귀**: 임시 사본 재실행 → **53/53 PASS, 음성 대조 9/9, gate PASS**(`evidence/r2-2-regression-run.json`). **R2.1 회귀**: 임시 사본 재실행 → **48/48 PASS, 음성 대조 9/9, gate PASS**(`evidence/r2-1-regression-run.json`).
- **출력 격리·원본 보호**: `--output-root`는 패키지 `evidence/`로 지정해 생성했고(분류 `R2_6_PACKAGE_EVIDENCE_DIR`), `sys.addaudithook` 쓰기 감사에서 허용 밖 쓰기 **0** · **상대 경로 dir_fd 386건 귀속(`DIR_FD_PROC_SELF_FD`)** · **`UNRESOLVED 0`** · malformed 0 · hook processing error 0 · `complete_isolation_pass=true` · 고유 쓰기 경로 800(출력 루트 24 · 격리 임시 샌드박스 776)·감사 관측 이벤트 232,100건 중 기록 802건·허용 격리 임시 루트 등록 19/잔여 0(`evidence/output-isolation-audit.json`). 감사 수명주기: `measured_until_kst=2027-01-01T02:17:32+09:00`, `temp_cleanup_included=true`·격리 샌드박스 정리 16개·정리 이벤트 292·잔여 0, 관측 이후 선언 작업 6파일(출력 루트 아래)·`unobserved_after_snapshot=true`·`unobserved_claimed_no_write=false`. 실행 전·후 **동결 입력 8루트**(R2A 24·R2B 22·R2C 32 = R2 78 · R2.1 31 · R2.2 32 · R2.3 30 · R2.4 29 · R2.5 38) 매니페스트 다이제스트 동일·변경 0·누락 0·추가 0·열거 전부 완전·`__pycache__` 0(`evidence/original-protection-audit.json`). `--output-root` 중첩 거부 시험 **12대상**(R2.5 동일·R2.5 evidence 내부·R2.4 동일·R2.4 evidence 내부·R2.3·R2.2·R2.1 동일·R2 원본 A/B/C 동일·downloads 상위·패키지 디렉터리) 전부 실행 전 exit 2(`OUTPUT_ROOT_REJECTED`)·대상 전후 불변(`evidence/output-root-rejection-tests.json`). 패키지 임시 사본 + 외부 임시 출력 루트 전체 재현(재현 역할) **83/83 gate PASS**·사본 패키지 신규/변경/누락 0·사본에 `evidence/` 미생성·동결 원본 불변·자식 감사 허용 밖 0·UNRESOLVED 0·상대 경로 dir_fd 341 귀속·격리 샌드박스 715·출력 루트 25·`complete_isolation_pass=true`(`evidence/output-isolation-reproduction-probe.json`).
- **보존 905 기준선**: **905엔트리 / 44,750,230 B · changed 0 · missing 0 · added 0 = `0/0/0`**, 관리 루트 **39개** 실측 열거(39/39, 905파일), `added_status=MEASURED`, `enumeration_complete=true`, `completeness_verdict=PASS`(`evidence/preservation-905-recheck.json`); 합성 관리 범위 시험에서 신규 파일 1개 추가 시 `added=1` 검출·범위 밖 파일 미계수·미정의 범위 `NOT_MEASURED` 확인(`evidence/preservation-scope-synthetic-test.json`).
- **부모 캐시 접촉 0**: 과거 `R2.3-PARENT-CACHE-CONTACT-01` 이력은 운영 이력으로만 보존하고, R2.4 출력 경로 결함(`C1R24-N02`) 기록 후 R2.6은 R2.4·R2.5 폴더에서 재실행하지 않았으며, 과거 검사기(R2.3/R2.2/R2.1)는 `tempfile` 임시 사본으로만 import·실행(`sys.dont_write_bytecode=True`·`PYTHONDONTWRITEBYTECODE=1`)했습니다. 부모 경로 쓰기 0, 부모 `__pycache__` 생성 0, 실행 후 부모 파일 수 R2 78 · R2.1 31 · R2.2 32 · R2.3 30 · R2.4 29 · R2.5 38, `pycache_dirs=[]`(`evidence/parent-cache-contact-and-output-path.json`).
- **재현 방법**: `python3 verify_r2_6_integrated.py --output-root <동결 입력과 겹치지 않는 별도 출력 루트> [--temp-base <임시 기준 경로>]`. `--output-root`가 동결 입력 8루트와 같거나 내부·상위이거나 패키지 비-증거 경로이면 실행 전 exit 2(`OUTPUT_ROOT_REJECTED`)로 거부하고, TEMP_BASE가 보호 영역과 겹치면 `PATH_POLICY_REJECTED … writes_performed=0 allowed_roots_registered=0` exit 2로 거부합니다. `--synthetic-protected-root`는 R8-CE-01~03 합성 보호 영역 시험 전용 인자입니다. 이 R2.6 패키지의 증거는 `--output-root <패키지>/evidence`로 생성했습니다. **동결 R2.4·R2.5 폴더나 R2.6 원본 폴더에서 직접 재실행하지 말고, 먼저 패키지 임시 사본과 별도 출력 루트를 구성해 주세요.**
- **민감정보 스캔(작성자 로컬)**: `PASS_0_HITS`; 게시 전 스테이징 사전 스캔도 `PASS_0_HITS`(46파일 / 1,245,778 B).
- **상태 유지**: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A: NOT_RUN`, `PRE_A_SATISFIED=0`, `HK-D7: NOT_ISSUED`, `EXECUTION: BLOCKED`, `real_product_663: NOT_RUN`, `actual_billing_microusd=null`, `additional_charge_ceiling_microusd=0`, `C1=PARTIAL`, `C1_CURRENT_STATE=UNCONFIRMED`.
- **미확인·잔여 위험**: ① R2.6은 **설계·계약·합성 상태 전이·정적 검사기·측정 검증** 수준만 다룹니다 — 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. ② 연결 경로·요청 신원 사슬(`CRQ-001` 등)·CP-02 핀·소비 상태 입력은 합성 스키마·합성 식별자이며 실제 원장·환경 레코드와의 매핑은 DG-4 구현 단계 과제입니다. ③ 결함 모델 판정 중 R6-CE-06은 실제 R2.3 함수 호출 관측으로, R7-CE-01~04·06·07과 R6-CE-01~05·07·08의 결함 서명은 R2.4·R2.3 동결 검사기 원문의 정적 서명으로 계산합니다(동결 검사기 직접 실행 금지). ④ 감사 스냅샷 이후의 6파일 기록(R8 증거 2 + 최종 4)은 감사 훅 관측 범위 밖임을 명시하며 미관측 작업을 무접촉으로 자동 확정하지 않습니다 — 최종 파일 무결성은 프로세스 밖 `SHA256SUMS.txt` + `sha256sum -c`(`41/41 OK`)로 별도 확인합니다. ⑤ 관리 루트 밖(다운로드의 신규 버전 폴더·임시 출력 등)은 관리 경계 밖이므로 추가로 세지 않습니다. ⑥ 조직 전체 동시 침해, 실제 공통 저장소·레지스트리 판독 구현체의 스키마 강제, VM-2 환경 재검증·RV-30 실제 관측은 미수행입니다. ⑦ 첫 재dispatch 보수적 차단 정책·`/workspace/c1/`·`ownership_epoch` 초기 1·후보 잔여 360초는 DG-1 HK 결정 사안 유지, `execution_plan_sha256=null/NOT_COMPUTED` 유지. ⑧ **폐쇄 주장은 설계·계약·측정 검증 수준이며 Astra Round 9 독립 검토 전 최종 확정이 아닙니다**.

## 4. 이 게시물의 경계·투명 고지

- **게시**: HK 승인 **#181784**(2027-01-01 01:59:26 KST 카드 답변 ① "R2.6 단일 통합 정정 바로 착수 (4건 + R8-CE-01~08, 완료 시 Pilot-028 자동 게시)")에 따라 `rhk103/DART-`(감사자료 전용 비공개 저장소)에 새 폴더 `iaas-c1-remediation-r2-6-pilot-028/`만 추가하는 **단일 비강제 fast-forward 커밋**. 부모 커밋(git parent) = `24be68aa0914f90c99944504d94d284655b35e29`(게시 직전 `main` HEAD — 본 게시와 무관한 선행 게시 커밋, 무변경), `parent_iaas_commit` = `eceff1910bf7634a8c4a06bd6f17e56311c1c0e0`(`Pilot-027`), `grandparent_reference_commit` = `9f3606bb15c1fc4ef406613a30861dc29eab272f`(`Pilot-026`), `PILOT-025` 참조 = `71a143a0e9fd72f7d28b0a24a12a8162f258fb21`, R2 원본 참조 = `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`(`Pilot-022`). 기존 폴더 수정·삭제 0, 강제 푸시 0, `D-03` 미혼합, `rhk103/dart` 무접촉.
- **구성**: 제어 3파일(`00-CASE-MANIFEST.json`, `01-REVIEW-REQUEST.md`, `SHA256SUMS.txt`) + 원본 43파일(`r2-6-output-measurement-integrity/`) = **46파일 / 1,245,778 B**. 아카이브(zip 등) 없음.
- **R2 원본 78파일 · R2.1 산출물 31파일 · R2.2 산출물 32파일 · R2.3 산출물 30파일 · R2.4 산출물 29파일 · R2.5 산출물 38파일 미재게시**: `r2_78_files_republished: false`, `r2_1_31_files_republished: false`, `r2_2_32_files_republished: false`, `r2_3_30_files_republished: false`, `r2_4_29_files_republished: false`, `r2_5_38_files_republished: false`. R2 원본 78파일(3,560,817 B)은 커밋 `c90dbcaf…`의 `iaas-c1-remediation-r2-pilot-022/`를, R2.1 산출물 31파일(397,297 B)은 커밋 `dd2727a0…`의 `iaas-c1-remediation-r2-1-pilot-023/`을, R2.2 산출물 32파일(475,631 B)은 커밋 `9ac52453…`의 `iaas-c1-remediation-r2-2-pilot-024/`를, R2.3 산출물 30파일(843,358 B)은 커밋 `71a143a0…`의 `iaas-c1-remediation-r2-3-pilot-025/`를, R2.4 산출물 29파일(664,141 B)은 커밋 `9f3606bb…`의 `iaas-c1-remediation-r2-4-pilot-026/`을, R2.5 산출물 38파일(821,505 B)은 부모 IAAS 커밋 `eceff191…`의 `iaas-c1-remediation-r2-5-pilot-027/`을 그대로 참조합니다. 동결 원본은 어떤 파일도 수정·재실행하지 않았습니다(재해시·핀 일치).

**투명 고지 (HK 결정·제안값·변경점 — 검토 시 판단 근거로 봐 주세요)**

1. **DG-1 대기**: Round 8 판정에서도 DG-1(설계 확정)은 `CONDITIONAL`입니다. HSA 확장 필드(`bound_run_identity`·`start_authorization_seq`·`prestart_common_repo_ref_snapshot`)의 HK dispatch 수동 동작 포함 채택, 첫 재dispatch 보수적 차단 정책, `S04-G1`·#27 해석 분리, 방안 A, `/workspace/c1/` 제어 루트, ALL_445, 읽기·쓰기 자격 분리, 신규 저장소 2개는 모두 **HK 결정 대상**입니다. R2.6은 이들을 채택·승인으로 선언하지 않으며, 정정본 제출 후 **결정 대기** 상태입니다.
2. **제안값 `/workspace/c1/`**: 신규 C1 코드 루트 **`/workspace/c1/`**은 **미승인 제안값**입니다(HK-D2 경로 레이아웃 승인 대상). `ownership_epoch` 초기 1, 후보 잔여 창 360초도 제안값 그대로입니다.
3. **`execution_plan_sha256 = null` / `EXECUTION_PLAN_SHA256_STATUS=NOT_COMPUTED`**: `execution_plan_id`·`execution_id`는 HK-D7 발급 시 HK가 부여하므로 R2.6에서도 임의 값·digest를 만들지 않았습니다. `candidate_roster_sha256`도 독립 재산출하지 않았습니다.
4. **HSA 기록의 HK 부담**: 소비 시도 1회당 HSA-P1 1건(확장 필드 포함), Phase-2 시작 승인 1건(HSA-P2), 앵커 1건당 RSC 스냅샷 — 모두 HK 기존 수동 commit 흐름에 붙습니다.
5. **검증 성격**: R2.6은 설계·계약·합성 상태 전이·정적 검사기·측정 검증 수준만 다룹니다. 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. 실제 GitHub raw 원문 재접속이나 외부 대조는 하지 않았고 로컬 R2·R2.1·R2.2·R2.3·R2.4·R2.5 원본 폴더(읽기 전용)를 기준으로 했습니다.
6. **원본 고유 인용 유지(투명 고지)**: 동결 원본 `r2-6-output-measurement-integrity/`의 내부 `case_id`는 작성 당시의 부모 IAAS 케이스(`IAAS-C1-REMEDIATION-DESIGN-PILOT-027`)를 가리키고 `source_round`는 이 정정이 응답하는 직전 회차(Round 8)를 가리킵니다. 동결 원본은 바이트 그대로 유지했습니다. 이 게시물의 `case_id`는 `IAAS-C1-REMEDIATION-DESIGN-PILOT-028`(round 9), 부모 IAAS 케이스는 `Pilot-027`입니다.
7. **부모 캐시 접촉 이력과 무접촉 재발 방지**: 과거 R2.3 제작 당시 R2.2 폴더에 생겼다가 제거된 `__pycache__` 이력(`R2.3-PARENT-CACHE-CONTACT-01`)을 소급 승인 없이 운영 이력으로만 보존합니다. R2.6 검사기는 과거 검사기(R2.3/R2.2/R2.1)와 부모 산출물을 `tempfile` 임시 사본으로만 import·실행하며 `sys.dont_write_bytecode=True`·`PYTHONDONTWRITEBYTECODE=1`을 적용합니다. 실행 중 부모 경로 쓰기 0·부모 `__pycache__` 생성 0을 확인했고(`evidence/parent-cache-contact-and-output-path.json`), 부모 파일 수 R2 78·R2.1 31·R2.2 32·R2.3 30·R2.4 29·R2.5 38이 그대로입니다. 독립 재현은 패키지 임시 사본과 `python3 verify_r2_6_integrated.py --output-root <별도 출력 루트>`로만 하고, 동결 입력과 같거나 내부·상위 경로 또는 패키지 비-증거 경로는 실행 전에 거부됩니다(`OUTPUT_ROOT_REJECTED`). TEMP_BASE가 보호 영역과 겹치면 `PATH_POLICY_REJECTED … writes_performed=0 allowed_roots_registered=0`로 거부됩니다. 동결 R2.6 원본 폴더에서 직접 재실행하면 원본 `evidence/`와 `SHA256SUMS.txt` 핀이 바뀌므로 패키지 임시 사본에서 실행해 주세요.
8. **체크섬 제외 규칙**: R2.6 원본 `SHA256SUMS.txt`는 전체 43파일 − `SHA256SUMS.txt` − `evidence/sha256sums-check.txt` = **41항목**(자기 제외, 비순환, 41/41 OK). 상위 `SHA256SUMS.txt`는 **45항목** = 제어 2파일 + 원본 43파일이며 자기 자신을 제외합니다.
9. **원본 경로 문자열**: 원본 문서 안의 샌드박스 경로 문자열(`/workspace/...`)과 `iaas-interop/inbox/...` 인용 경로는 기존 Pilot-001~027과 동일하게 원본 그대로 게시·고지합니다. 개인정보·시크릿·VM IP·전화·이메일은 0건(`PASS_0_HITS`)입니다.
10. **의도된 의미 변경·유지 고지**: R2.6은 R2.5 소비 상태 결정표(`R2.4_COMMON_V1` 7행)·공통 CP-01~05 접두 단일 실행·적용 뷰(`PATCH-R2-4-01` 누적 뷰, 원소 17/20)·R2.5 B/C/D/E/F 계열 검사를 변경하지 않습니다. N04 정정은 `R7-CE-05` 레코드의 고정 관측값·직접 작성 `false`를 판정 함수 반환값 파생으로 바꾸고, `R6-CE-06`은 공통 ES04 실패 사실 핀·과거 모델 입력 미지원 관측으로 대조합니다(정상 fixture 결과를 동일 실패 입력 결과로 표시하지 않음). `R4-CE-06 UNKNOWN(PRIOR_ATTEMPT_EVIDENCE_CONFLICT)`·`R4-CE-07 CONSUMED_CONFIRMED_BY_ANCHOR` 유지, `PRECONSUMED_FIXTURE_UNIT_TEST` 분리 유지.
11. **감사 훅·합성 경계 고지**: `sys.addaudithook` 쓰기 감사는 이번 실행 프로세스 및 재현 역할 자식 프로세스에서 관측된 쓰기 이벤트를 기록한 것입니다. 상대 경로 `dir_fd` 이벤트는 이벤트 시점 `/proc/self/fd/<dir_fd>`로 실제 기준 디렉터리를 귀속했고(`DIR_FD_PROC_SELF_FD`), 귀속 불가 이벤트는 `UNRESOLVED`로 분리합니다(실측 `UNRESOLVED 0`, 귀속 386건). 격리 임시 정리는 감사 스냅샷 이전에 명시적으로 수행했고, 스냅샷 이후 선언된 6파일 기록은 감사 훅 관측 범위 밖으로 명시하며 미관측 작업을 무접촉으로 자동 확정하지 않습니다. R8-CE 시험은 실제 동결 원본이 아닌 합성 보호 영역·합성 감사 이벤트·합성 열거 오류 주입만 사용했고 파일시스템 최상위 `/`에 파일을 생성하지 않았습니다. 모든 상태 전이는 합성이며 실제 외부 부작용은 전건 0입니다.
12. **공개 저장소**: 인터넷 누구나 볼 수 있고 Git 이력은 영구 보존됩니다. **최종 승인권자**: HK 단독. 이 패키지는 승인 기록·환경 지정서·실행 권한이 아니며 어떤 권한도 부여하지 않습니다(`approval_issued=false`).

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 9`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② `C1R25-N01~C1R25-N04` 4건별 R2.6 보완 검토 결과와 근거(문서·행·수치·해시 핀), ③ 연계 PARTIAL `C1R24-N02`·`C1R24-N04`·`C1R24-N05` 3건의 R2.6 최종 폐쇄 검토 결과, ④ `R2.6-MR-01~R2.6-MR-04` 각 자료의 확인 결과, ⑤ `R8-CE-01~08` 결과와 `R7-CE-01~07`·`R6-CE-01~08`·`R4-CE-01~12`·`R5-CE-01~10` R2.6 재평가·음성 대조 검토, ⑥ `DG-1~DG-6` 결정 게이트 R2.6 재검토(특히 DG-1 대기·제안값·`execution_plan_sha256=null`), ⑦ 누적 적용 순서(PILOT-022 → PILOT-023 → PILOT-024 → PILOT-025 → PILOT-026 → PILOT-027 → PILOT-028)·적용 뷰 정합성과 R2.3/R2.2/R2.1 회귀, 출력 격리·원본 보호·재현 경계, 신규 결함·잔여 위험·경계 표기 검토, ⑧ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요.

요약 JSON 필수 필드(`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-C1-REMEDIATION-DESIGN-PILOT-028"`
- `in_reply_to`: `"IAAS-C1-REMEDIATION-DESIGN-01"` (동일 스레드 원 작업 단위)
- `reply_to_message_id`: `"MSG-97fcf4a2ae7b99db415843f92622ec3c"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `9`
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R2.6이 요구를 충족하고 중대한 결함 없음) / `"CONDITIONAL"`(조건·수정 권고 있음) / `"FAIL"`(중대 결함·구조 오류로 추가 수정 필요) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_disposition_review`: 객체 하나에 `C1R25-N01`~`C1R25-N04` **4개 키** + 연계 PARTIAL `C1R24-N02`·`C1R24-N04`·`C1R24-N05` **3개 키** = **7개 키**. 각 값: `{"disposition": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `r2_6_mr_review`: 객체 하나에 `R2.6-MR-01`~`R2.6-MR-04` **4개 키**. 각 값: `{"disposition": "ACCEPTED|PARTIAL|MISSING", "summary": "...", "evidence_ref": "..."}`
- `decision_gate_review`: 객체 하나에 `DG-1`~`DG-6` **6개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}`
- `focus_reviews`: 객체 하나에 아래 **12개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `c1r25_n01_output_temp_path_protection_review`, `c1r25_n02_audit_attribution_and_lifecycle_review`, `c1r25_n03_enumeration_completeness_fail_closed_review`, `c1r25_n04_common_failure_input_and_observed_judgement_review`, `c1r24_n02_linked_partial_output_isolation_final_closure_review`, `c1r24_n04_linked_partial_defect_model_closure_review`, `c1r24_n05_linked_partial_preservation_scope_closure_review`, `r8_ce_01_08_state_evaluation_and_negative_control_review`, `r7_ce_01_07_r6_ce_and_r4_r5_recheck_review`, `cumulative_application_order_and_applied_views_review`, `r2_3_r2_2_r2_1_regression_and_closed_preservation_review`, `non_republished_reference_and_preservation_905_enumeration_zero_touch_internal_consistency_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `r2-6-output-measurement-integrity/00-R2-6-CHANGELOG.md`, `r2-6-output-measurement-integrity/contracts/c1-r2-6-output-temp-path-protection-contract.json` 등). 최소한 `REQUEST`와 R2.6 변경 정본을 포함해 주세요.
- `findings`: 신규로 발견한 사항 배열(없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택), "status": "OPEN|CLOSED|PARTIAL|NOT_VERIFIED"}`
- `additional_material_requests`: 추가 자료 요청 배열(없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2027-01-01T03:30:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover`

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-028",
  "in_reply_to": "IAAS-C1-REMEDIATION-DESIGN-01",
  "reply_to_message_id": "MSG-97fcf4a2ae7b99db415843f92622ec3c",
  "round": 9,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "CONDITIONAL",
  "rationale": "...",
  "finding_disposition_review": {
    "C1R25-N01": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R25-N02": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R25-N03": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R25-N04": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R24-N02": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R24-N04": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R24-N05": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."}
  },
  "r2_6_mr_review": {
    "R2.6-MR-01": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.6-MR-02": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.6-MR-03": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.6-MR-04": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."}
  },
  "decision_gate_review": {
    "DG-1": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "DG-2": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "DG-3": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "DG-4": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "DG-5": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "DG-6": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."}
  },
  "focus_reviews": {
    "c1r25_n01_output_temp_path_protection_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r25_n02_audit_attribution_and_lifecycle_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r25_n03_enumeration_completeness_fail_closed_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r25_n04_common_failure_input_and_observed_judgement_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r24_n02_linked_partial_output_isolation_final_closure_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r24_n04_linked_partial_defect_model_closure_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r24_n05_linked_partial_preservation_scope_closure_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r8_ce_01_08_state_evaluation_and_negative_control_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r7_ce_01_07_r6_ce_and_r4_r5_recheck_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "cumulative_application_order_and_applied_views_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r2_3_r2_2_r2_1_regression_and_closed_preservation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "non_republished_reference_and_preservation_905_enumeration_zero_touch_internal_consistency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "r2-6-output-measurement-integrity/00-R2-6-CHANGELOG.md", "sha256": "<해당 파일 sha256>"},
    {"artifact_id": "r2-6-output-measurement-integrity/contracts/c1-r2-6-output-temp-path-protection-contract.json", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2027-01-01T03:30:00Z"
}
```
