# 05 — R2-B 변경 차이표 (`C1R1-N02`·`N04`·`N05`·`N08`)

| 구분 | 내용 |
|---|---|
| 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2-B` |
| 기준선 | `downloads/iaas-c1-remediation-design-r1-20261231/` (무변경) |
| 대상 지적 | C1R1-N02, C1R1-N04, C1R1-N05, C1R1-N08 |
| 상태 | 설계 초안 · `approval_issued=false` · PRE-A `NOT_RUN` · 실제 663건 `NOT_RUN` · D-03 완전 분리 |

## 1. 파일별 변경 요약

| R2-B 산출물 | 대응 R1 요소 | 변경 |
|---|---|---|
| `contracts/c1-four-candidate-execution-plan-contract.json` (`schema .2`, R2-B) | R1 `c1-four-candidate-execution-plan-contract.json` (`435abe49…`) | `plan_fields.candidate_aggregate_sha256`(Runtime 단일 핀 오용) **폐기**. `candidate_aggregate_sha256_by_candidate` 4개 별도 핀, `candidate_identity_mapping` 4행(동결 ID 포함), `candidate_roster[]`(argv·핀·해시·슬롯·write_policy 묶음), `candidate_roster_sha256`(계산값 `509d10bb…`), `canonicalization`, `plan_record_template`, `execution_plan_sha256_definition`(`null`/`NOT_COMPUTED` + 설계 시험벡터), `approval_binding_v2`(EXECUTION_PLAN_V2). R1 `candidate_go_conditions`(C1R1-N03)는 재기술하지 않고 R2-A로 위임 |
| `contracts/c1-approval-and-authority-boundary.json` (`schema .2`, R2-B) | R1 `c1-approval-and-authority-boundary.json` (`0c44154a…`) | `n06_enforcement.credential_required`(단일 토큰에 저장소별 상이 권한) 폐기. `credential_permission_matrix`·`credential_definitions`(GITHUB_TOKEN / CRED-EVIDENCE-WRITER / CRED-HK-READER / 후보 0), `github_capability_facts`(공식 문서 근거), `workflow_permissions_v2`, `issuer_execution_separation`(SEP-01~09), `effective_permission_verification`(7항목), `alternative_github_app_option`(앱 2개·별도 HK 결정). R1 `authority_table` 10행과 `dispatch_logic`은 원문 그대로 보존. OIDC claim 목록은 신원 계약으로 이동 |
| `contracts/c1-approval-publication-and-identity-contract.json` (신규) | R1 승인 19필드 단일 레코드·OIDC 15 claim 목록 | Approval Payload / Publication Receipt / Link 3객체 비순환 계약, 19의미 매핑, PRE-B 절차, 서명/무서명 규칙(U01~U10)·신뢰 한계, OIDC 공식 claim 36개 목록·R1 15 claim 분류(14 유지 + `triggering_actor` 제외), `metadata_source_separation` 4출처·`value_to_source_binding` |
| `contracts/c1-anchor-publication-contract.json` (신규) | R1 ledger 계약 `freshness_anchor_contract.anchor_record_schema`(`91af643b…`) | Anchor Payload / Anchor Publication Receipt 2객체 비순환 계약. payload에서 `checkpoint_commit_sha` 제거 → 영수증 `anchor_payload_commit_sha`로 이동. `independent_checkpoint_ref` 논리 URI 정의 + `previous_checkpoint_ref` 분리. 소비자 검증 V1~V7. A0~A3 시점은 R2-A 위임 |

## 2. 폐기·대체된 R1 표현(재사용 금지)

| R1 표현 | R2-B 처분 |
|---|---|
| `plan_fields.candidate_aggregate_sha256 = "3a349c05…"` (4후보 전체 핀 서술) | **폐기**. `3a349c05…`는 Runtime 단일 후보 핀으로만 사용 |
| 단일 토큰: `iaas-evidence` Contents write + `iaas-approvals`/`iaas-anchors` Contents read | **폐기**. 권한 경계별 별도 자격 2종 + `GITHUB_TOKEN` |
| 승인 레코드 한 파일에 `approval_record_sha256`·`approval_record_commit_sha` 포함 | **폐기**. Payload(비참조) + Publication Receipt(참조) + Link 분리 |
| 앵커 레코드 한 파일에 `checkpoint_commit_sha` 포함 | **폐기**. Anchor Payload + Publication Receipt 분리 |
| OIDC 필수 15 claim에 `triggering_actor` 포함 | **폐기**. 필수 OIDC 14 claim + `triggering_actor`는 workflow run API 메타데이터 |

## 3. 변경하지 않은 것(R1 유지)

- `authority_table` 10영역, `dispatch_logic` 논리곱, `HK_D7_ISSUANCE_AUTHORIZED=false`·`REAL_663_EXECUTION_AUTHORIZED=false` 이중 권한 분리.
- 1승인·4후보 순차 실행·`STOP_ON_FIRST_FAILURE`·자동 재시도 0·계획 단위 1회 소비.
- 12상태·22전이·122금지(C1D-N04 CLOSED), CAS `expectedHeadOid` 단일화(C1D-N01 CLOSED), 905 보존 기준선.
- R1 기준선 파일·Pilot-021 게시물·원본 905엔트리·`rhk103/dart`·`D-03` 무변경.
