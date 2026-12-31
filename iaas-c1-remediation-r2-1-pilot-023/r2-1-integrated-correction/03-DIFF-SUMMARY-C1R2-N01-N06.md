# 03 — R2 원본 대비 변경 차이표 (R2.1 / DIFF-SUMMARY-C1R2-N01-N06)

- 기준: `Pilot-022` 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 R2 원본 78파일(로컬 `downloads/iaas-c1-r2-*-20261231/`).
- **R2 원본 파일은 하나도 수정하지 않았다**(78/78 재해시 일치·추가 0, 검사기 `A-01`). 아래 "적용 뷰"는 R2.1 패치 op를 R2 원본 사본에 적용한 결과의 `json.dumps(indent=1)+\n` 바이트 해시다(검사기 `A-07`이 매 실행 재계산 대조).
- 공통: `json_replace_pointer` op는 `expected_old_canonical_sha256`(적용 전 값의 canonical JSON sha256)으로 대상 값을 고정한다.

## 1. JSON 패치 (적용 뷰 해시)

| 패치 | 대상 R2 원본 | 원본 sha256 | 원본 B | 적용 뷰 sha256 | 적용 뷰 B | 지적 |
|---|---|---|---|---:|---|---:|---|
| `PATCH-01` | `01-PRE-A-28-CHECKLIST-R2.json` | `e22b0358ec999ed609a86ef1a60707ca1edd8200e1579e4de63d0be0325c2a65` | 83305 | `379e1bd9ad70f152022c7d9032f0886501043068bad47ec3d94d3158bf4c45e1` | 84984 | C1R2-N06 |
| `PATCH-02` | `execution-input-manifest.json` | `194cb339aaeabe1cf0a832f3da53a1ffce7958bc45b03012a67377c452b34110` | 540559 | `e339ebc3d0cb7a7d8f20e4684043b19feb9ae89fae88f02891006c9930816884` | 544643 | C1R2-N06 |
| `PATCH-03` | `c1-r2a-anchor-cadence-contract.json` | `fd5f2e2e6fd8e1a1dfdaf4b0ea2ca16f1aa5a1dbfc7f0b46bc8fd753fa5d83e5` | 14820 | `59c05e0a95f264a76f258bba42340cef06989ededc70383da2098a256bd84fe7` | 19293 | C1R2-N03, C1R2-N01 |
| `PATCH-04` | `c1-r2a-eligibility-separation-contract.json` | `bdae48b859a629ca351a1d800f75f0ac9edf14079323ebf7b8adde9519f5f785` | 14714 | `9ce4eb1ff45ecb17e8ef5993756ba6e2cfa0d8a3d632cbb7b7934bbbe1ede5d6` | 20829 | C1R2-N02, C1R2-N01, C1R2-N05 |
| `PATCH-05` | `c1-r2a-candidate-go-and-parent-invariants-contract.json` | `3e0f28d4d169fdd50faad260a69b28231a1e5c0187c54a15e0661a808fda7716` | 16269 | `194b83fba48f7c831fa9afba3c7ee7399d91d888a9ab5c06539924f480a068a9` | 20617 | C1R2-N02 |
| `PATCH-06` | `c1-r2a-single-execution-sequence.json` | `058130817395c73a53671c916aa3a215c04bf04a9912914f7af18ce02d3d31fb` | 27775 | `ef6017b7fe54e242a3c130dceb3741a7c1e91f2020779fa4454c17f0ab700260` | 30042 | C1R2-N02, C1R2-N01, C1R2-N05 |
| `PATCH-07` | `c1-approval-and-authority-boundary.json` | `5e0227bd143bd4b744c33a779a47443efc2d8a9374fd88708d7bae5746306adf` | 25213 | `73a71a8b65672fdf3280a20f456989bbab3c233500d75aa651743de952ab21d9` | 28022 | C1R2-N04, C1R2-N05 |

변경 포인터 상세:

| 패치 | 변경 포인터 |
|---|---|
| PATCH-01 | `/c1_execution_environment_revalidation` (L1272-1294 객체 전체 교체), `/semantic_invariants` (기존 4 + N06 6 = 10키), `/r2_1_correction` 추가 |
| PATCH-02 | `/entries[*].measurement_phase` 445건 값 교체(L166..L11452, 엔트리당 1줄), `/measurement_phase_contract_r2_1` 추가. 다른 엔트리 필드 변경 0 |
| PATCH-03 | `/anchor_chain_rules`(AC-02/03 개정, AC-08~10 추가), `/anchors/A1`·`/anchors/A2`·`/anchors/A3`(`anchor_seq` 고정 정수 제거 → `anchor_seq_assignment`), `/anchors/A2/precondition`·`optional_timing`(사유별·S09 dispatch 기록), `/mandatory_anchor_sequence_per_execution`, `/a2_optional_points`, `/freshness_scope/NOT_guaranteed`(L-A2), `/anchor_seq_rule_r2_1`·`/selective_checkpoints_r2_1`·`/r2_1_correction` 추가 |
| PATCH-04 | `/three_gates/PRODUCT_START_ALLOWED`(L48-54), `/CONSUMPTION_ELIGIBLE`(+HSA-P1·공통 최신성·POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED), `/DISPATCH_ELIGIBLE`(+HSA-P2·공통 최신성), `/PRODUCT_START_ALLOWED`(L140-158: GO_INVARIANTS_VERIFIED 제거·forbidden_atoms), `/atoms`(+11 원소, GO_INVARIANTS_VERIFIED 사후화), `/GO_RELEASE_ALLOWED`·`/GO_RECORD_ACCEPTED`·`/r2_1_correction` 추가, `/verification_checks`(+CHK-SEP-03) |
| PATCH-05 | `/candidate_stages`(Eligibility S09 1회, Dispatch S09 단일 지점, Running gate_sequence 8단계), `/common_go_conditions`(+CG-11·CG-12), `/candidate_1_additional`, `/parent_state_invariants`(+INV-P11·P12), `/verification_checks`(+CHK-CG-09~11), `/r2_1_correction` 추가 |
| PATCH-06 | `/single_sequence_rules`(+SR-09·SR-10), `/stages/3`(S04 entry_gate·actions), `/stages/4`(S05 CRR=HSA-P1 request_id), `/stages/8`(S09 후보 1 Eligibility·Dispatch까지, PRODUCT_START_ALLOWED 평가 제거), `/stages/9`(S10 후보 1 Running부터, 재평가·재영속 금지), `/r2_1_correction` 추가 |
| PATCH-07 | `/credential_definitions`(scope_group_id·균일 권한 집합), `/design_principle_ko`·`/repository_scope_groups`·`/credential_lifecycle_r2_1`·`/r2_1_correction` 추가 |

## 2. 문서(MD) 패치 명세 (적용 뷰 해시 없음 — 교체 문장 명세)

| 패치 | 대상 | 변경 | 지적 |
|---|---|---|---|
| `PATCH-08-r2b-design-wording.md` | `r2-b-auth-binding/00-R2-B-AUTH-BINDING-DESIGN.md` L125 | "하나의 저장소 범위" → "하나의 명시적 저장소 범위 그룹(집합)", HK Reader 2저장소 문장 추가 | N04 |
| `PATCH-09-prea-md-addendum.md` | `r2-c-manifest-prea/01-PRE-A-28-CHECKLIST-R2.md` 끝 | §5 R2.1 활성 시점 부록(S08·불변조건·#27 증거 정의) 추가 | N06·N05 |
| `PATCH-10-r2a-design-md.md` | `r2-a-sequence-ledger/00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md` L104·L133-141·L147·L266-270·A2 행·L214-220 | 3자격 표·PRODUCT_START_ALLOWED 블록·GO_INVARIANTS_VERIFIED 문단·후보 4단계 표·A2 순번·최신성 절 교체 | N02·N03·N01 |

## 3. R2.1 신규 계약 (R2 원본에 대응 파일 없음)

| 파일 | 지적 | 내용 |
|---|---|---|
| `contracts/c1-r2-1-go-release-and-dispatch-contract.json` | N02 | 단일 상태표·3판정·근거 생산 시점·S09/S10 dispatch 유일성·후보 2~4 조건 |
| `contracts/c1-r2-1-ledger-common-rollback-boundary-contract.json` | N01 | L-A1/L-A2·HK_RSC/HSA-P1/HSA-P2·DER/NR |
| `contracts/c1-r2-1-anchor-seq-and-checkpoint-contract.json` | N03 | 전역 고유 anchor_seq·종류 정원·선택 고정점 |
| `contracts/c1-r2-1-credential-scope-group-contract.json` | N04 | 범위 그룹·균일성·HK Reader 2저장소 읽기 |
| `contracts/c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json` | N05 | L1~L4·#27 E27-01~05·S04-G1 ES04-01~05 |
| `contracts/c1-r2-1-s08-timing-unification-contract.json` | N06 | 활성 시점·PRE-A JSON 교체 객체·회귀 불변조건 |
| `contracts/c1-r2-1-measurement-phase-mapping-contract.json` | N06 | 445건 구형→신형 매핑 |
| `contracts/c1-r2-1-contract-index.json` | 전체 | 계약·패치 색인, R2.1-MR-01~04 매핑 |

## 4. 지적별 변경 요약

| 지적 | R2 결함 | R2.1 변경 |
|---|---|---|
| C1R2-N01 | 같은 저장소 3브랜치·같은 쓰기 자격, 저장소 전체 회귀에 독립 근거 없음 | L-A1/L-A2 분리, HK 통제 저장소의 HK_RSC·HSA-P1·HSA-P2, DER-01/03 BLOCKED, 자격 논리곱 편입, 미확인 재개 금지 NR-01~05 |
| C1R2-N02 | PRODUCT_START_ALLOWED에 사후 GO_INVARIANTS_VERIFIED → 순환, S09/S10 후보 1 dispatch 중복 해석 | 사전/GO 전달/사후 3분리, GO_RELEASE_ALLOWED·GO_RECORD_ACCEPTED 신설, S09에서 후보 1 dispatch 단일 완료, S10은 후보 1 Running부터, dispatch 1회 불변식 |
| C1R2-N03 | A2 다중 발급 + anchor_seq=2 고정 → 정상 추가 A2 충돌, S09 직후 A2 사전조건 부재 | anchor_kind와 전역 고유 anchor_seq 분리, 사유별 사전조건(FIRST_DISPATCH_FIXED는 S09 dispatch record), 종류 정원 |
| C1R2-N04 | "토큰 1개당 저장소 1개" 문구와 Reader 2저장소 불일치 | 범위 그룹+균일 권한 정본 문구, repository_scope_groups, HK Reader 2저장소 읽기 구조, L125 문구 정정 |
| C1R2-N05 | HK-D7 후 발급 정책과 #27 실측 요구의 검증 경계 공백 | L1(#27 정책, 발급 전)·L2(S04-G1 실효 권한, 발급 후)·L3(S08/GO)·L4(종료 후) 분리, 순서 모순 차단 규칙 |
| C1R2-N06 | R2-C JSON 재검증 객체·manifest 445건에 소비 전 시점 잔존 | PRE-A JSON 객체 교체(S08 시점·실패 보존 필드), semantic_invariants 6종, measurement_phase 445건 S08 값, MD 부록, 활성 구형 0건 검사 |
