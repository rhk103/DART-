# inputs/ — C1 실행 입력 폐쇄성·전달 경로 분석 (MR-04)

| 구분 | 내용 |
|---|---|
| 대상 | `execution-input-manifest.json` (445엔트리 / 23,371,529 B 반입 후보 합집합) |
| 근거 | Pilot-020 설계 §2.2.3 4집합(361+26+19+39=445) · Astra Round 1 `C1D-N05`(D2) |
| 성격 | R1 설계 분석·정적 manifest — 최종 반입·커밋·승인은 DG-4 APPLY(HK) |

## 1. 4집합·예산

| 집합 | 엔트리 | 바이트 | 출처 |
|---|---:|---:|---|
| preserved_361 | 361 | 19,449,397 | `preserved-361-baseline.json` `files_361` |
| legacy_26 | 26 | 1,822,768 | `legacy-26-dependencies.json` `files` |
| readiness01_19 | 19 | 369,197 | `downloads/iaas-independent-execution-readiness-01/` (19파일) |
| readiness_r4_39 | 39 | 1,730,167 | `downloads/iaas-independent-execution-readiness-01-r4/` (39파일) |
| **합계** | **445** | **23,371,529** | 경로 중복 0 · 불일치 0 · 누락 0 · 심볼릭 0 |

| 예산 | 한도 | 사용 | 잔여 |
|---|---:|---:|---:|
| 엔트리(제품 실행 입력) | 500 | 445 (89.00%) | **55 (11.00%)** |
| 바이트(제품 실행 입력) | 30,000,000 | 23,371,529 (77.91%) | **6,628,471 (22.09%)** |

- ENV-V 반입 예산(30파일/50 MB, 환경 검증 전용), 실행 중 임시 산출물 예산(30파일/50,000,000 B)과 **별개**다.
- C1 신규 어댑터·워크플로·manifest(≤25엔트리 예약)를 포함해도 잔여 55엔트리·6.63 MB 내에 들어온다.

## 2. 파일별 역할·분류 (manifest 필드 전건)

각 엔트리는 `logical_id`, `source_artifact_id`, `source_commit_or_bundle`, `source_path`, `destination_absolute_path`, `bytes`, `sha256`, `roles`, `transplant_classification`, `owner_policy`, `mode_policy`, `required_by`, `allow_write`, `measurement_phase`, `approval_scope_ref` + `set_membership`, `transport_required_in_execution_vm`를 가진다.

- `roles`: `PRESERVATION_SET`(전건) + `EXECUTION_INPUT_SET`(후보·래퍼가 실행 중 사용) + `VERIFICATION_SET`(검증기·기대값·기준선). 복수 역할 허용(동일 파일이 보존·검증 등), 단 **신규 쓰기 대상과 보호 원본은 실체로 연결되지 않음**(`allow_write=false` 전건).
- `transplant_classification`(8분류 중 사용 4종): `COPY_TO_ISOLATED_EXECUTION_ENV` 98 · `PRESERVE_IN_PLACE_REMEASURE_AT_PRE_A` 283 · `FROZEN_TRUST_BASELINE_IN_PLACE` 13 · `PRESERVE_IN_PLACE_READ_ONLY_REFERENCE` 51.
- `required_by` 분포: runtime 12 · exec_adapter 13(+runtime 공용 4) · durable_mailbox 11(+verifier 1) · e2e_integration 17(+verifier 10) · pre_a+verifier 3 · verifier 55 · reference_only 319.
- `transport_required_in_execution_vm=true` **126엔트리 / 9,824,714 B**, `reference_only` 319엔트리(보고서·이전 버전·빌드 도구 등 실행 중 미사용 — 보존·검증 참고용).

### 소스 디렉터리별 요약

| 소스( downloads/ ) | 엔트리 | 바이트 | 반입 필수 |
|---|---:|---:|---:|
| `iaas-offline-e2e-integration-01-v012` | 16 | 3,699,061 | 16 |
| `iaas-offline-e2e-integration-01-v011` | 14 | 2,994,107 | 0 |
| `iaas-independent-execution-readiness-01-r4` | 39 | 1,730,167 | 8 |
| `iaas-execution-layer-cb-final-01` | 51 | 1,710,409 | 0 |
| `iaas-execution-layer-consumer-boundary-01` | 45 | 1,538,698 | 0 |
| `iaas-execution-layer-trust-closure-01` | 41 | 1,385,387 | 0 |
| `iaas-execution-layer-r1-remed` | 38 | 1,119,025 | 0 |
| `iaas-execution-layer-r1` | 35 | 982,029 | 0 |
| `iaas-runtime-build-v0284` | 12 | 931,447 | 12 |
| `iaas-offline-e2e-integration-01` | 8 | 780,087 | 0 |
| `iaas-verify-prep-track-b-evidence-check` | 10 | 773,299 | 10 |
| `iaas-verify-prep-track-b-r1` | 10 | 760,918 | 10 |
| `iaas-mailbox-offline-v013` | 7 | 746,014 | 7 |
| `iaas-mailbox-offline-v012` | 7 | 726,048 | 1 |
| `iaas-mailbox-offline-v011` | 7 | 622,360 | 1 |
| `iaas-verify-prep-track-c-r1` | 14 | 585,328 | 14 |
| `iaas-execution-layer-01` | 30 | 533,408 | 0 |
| `iaas-exec-adapter-v011` | 7 | 398,366 | 7 |
| `iaas-independent-execution-readiness-01` | 19 | 369,197 | 19 |
| `iaas-mailbox-offline-v010` | 6 | 290,911 | 1 |
| `iaas-verify-prep-track-c-independent-prep` | 10 | 282,514 | 10 |
| `iaas-exec-adapter-v010` | 6 | 183,449 | 6 |
| `iaas-track-a-early-interop-20261228` | 9 | 129,460 | 0 |
| `iaas-env-v-build01-v0202` | 4 | 99,840 | 4 |

## 3. 반입 매체·승인 범위 (확정안)

1. **매체**: `iaas-sim` 저장소의 고정 커밋에 `c1-inputs/` 디렉터리로 445파일을 바이트 동일 복사해 커밋(신규 커밋, 기존 동결 파일 무수정). C1 workflow는 그 커밋 SHA로 checkout/fetch 후 `c1_prepare_workspace.py`가 manifest 순서대로 `/workspace/<destination_absolute_path>`에 복원한다.
2. **검증**: prepare는 각 파일의 `bytes`·`sha256`을 manifest와 대조, 불일치 시 exit 78·실행 0.
3. **승인 범위**: `iaas-sim`의 `c1-inputs/` 반입 커밋 + C1 신규 코드·워크플로는 **DG-4 APPLY** 승인 대상. 기존 동결 원본·905 보존 대상 무변경.
4. **최소 반입 대안**: HK가 더 좁은 반입을 원하면 `transport_required_in_execution_vm=true` 126건(9,824,714 B)만 반입해도 동일 manifest로 검증 가능.
5. **외부 서비스·추가 비용 0**: 외부 아티팩트 저장소·유료 API·이미지 다운로드 없음.

## 4. 입력 폐쇄성 (closure) 절차

- **정적 계층(현재 완료)**: 445파일 실재·바이트·SHA-256 재산출 일치, 경로 중복 0, 대소문자/경로 충돌 0, 심볼릭 0. 4후보 확정 argv가 참조하는 경로(exact_slots·frozen dirs·--v0202·--v010·expected-ids-file 등)가 manifest 안에 존재함을 경로 대조로 확인.
- **동적 계층(DG-4 BUILD-OFFLINE 실증 예정)**: 각 후보·래퍼를 격리(`-I -B -S`) 실행해 실제 import·열기 경로를 추적(audit/import 관찰)하여 manifest에 없는 파일 참조 0을 입증한다. 누락 발견 시 manifest에 추가(잔여 55엔트리·6.63 MB 내) → 새 커밋으로 반입. **현재 상태: `STATIC_CANDIDATE_MANIFEST_COMPLETE; DYNAMIC_IMPORT_CLOSURE_PENDING_DG-4_OFFLINE_BUILD`.**
- 정적 폐쇄성 미결 항목(원문 지적): 후보·래퍼의 동적 import 의존성, 추가 JSON 경로. 위 절차로 DG-4에서 확정한다.

## 5. 원문 필수 시험 12건 — 차단 위치·기대

| # | 반례 | 기대 결과(제품 호출 이전) |
|---:|---|---|
| 1 | 필수 입력 1개 누락 | prepare exit 78·실행 0 |
| 2 | 동일 경로의 상이한 해시 | manifest/실물 불일치 차단 |
| 3 | 동일 논리 ID 중복 | manifest 파싱 단계 거부 |
| 4 | 승인되지 않은 추가 파일 | manifest 밖 파일 존재 → 차단 |
| 5 | 반입 디렉터리 외부로 탈출하는 경로 | `..`/절대경로 정규화 후 승인 루트 밖 → 거부 |
| 6 | 후보가 참조하는 누락 의존성 | 폐쇄성 시험·prepare 경로 대조 실패 → 차단 |
| 7 | 검증기 기대값 파일 교체 | 기대 ID·해시 핀 불일치 → 차단 |
| 8 | 파일과 디렉터리 경로 충돌 | 경로 타입 검사 → 차단 |
| 9 | 500엔트리 초과 | 예산 검사 실패 → 차단 |
| 10 | 30,000,000 B 초과 | 예산 검사 실패 → 차단 |
| 11 | 디렉터리 내 예상 밖 심볼릭 링크 | nofollow·realpath 검사 → 차단 |
| 12 | 신규 출력 위치와 입력 위치의 실체 중복 | realpath+dev/ino 비교 → 차단 |

## 6. 잔여 한계

- 445는 **반입 후보 합집합**이며 최종 실행 입력 집합은 DG-4 APPLY에서 확정된다(참조 전용 319건은 실행 중 미사용으로 분류했으나 보존은 유지).
- 동적 import 폐쇄는 구현 단계 실증 대상이다.
- manifest의 `source_commit_or_bundle`은 로컬 스냅샷(커밋 없음, 기준선 manifest sha로 고정)이다. `iaas-sim` `c1-inputs/` 커밋이 생기면 그 커밋 SHA가 최종 반입 고정점이 된다.
