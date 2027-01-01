# 02 — R2.1 적용 뷰 대비 R2.2 변경 차이표 (DIFF-SUMMARY-R2-2)

- 기준 베이스: `Pilot-023` 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`의 R2.1 `PATCH-01~07` 적용 뷰(로컬 `downloads/iaas-c1-r2-1-integrated-correction-20261231/` — **무변경**).
- **R2 원본 78파일과 R2.1 산출물 31파일은 하나도 수정하지 않았다**(검사기 `A-01`, `A-07`, `A-08`).
- R2.2 패치는 R2.1 적용 뷰 사본 위에 **누적 적용**(완전 교체 아님)되며, 각 op는 적용 전 값의 canonical JSON sha256으로 대상을 고정한다(`json_replace_pointer`/`json_add_pointer`). 적용 뷰는 `json.dumps(ensure_ascii=False, indent=1)+\n` 바이트 해시다(검사기 `A-09`가 매 실행 재계산 대조).

## 1. JSON 패치 — 적용 뷰 해시

| R2.2 패치 | 베이스(R2.1 패치) | 대상 R2 원본 | R2.1 적용 뷰 sha256 | R2.1 뷰 B | R2.2 적용 뷰 sha256 | R2.2 뷰 B | 지적 |
|---|---|---|---:|---:|---|---:|---|
| `PATCH-R2-2-01` | `PATCH-03` | `c1-r2a-anchor-cadence-contract.json` | `59c05e0a95f264a76f258bba42340cef06989ededc70383da2098a256bd84fe7` | 19,293 | `d53c94d01fd9a0f2d981844bef115a0137c9136def7440159b5513d0bf742f49` | 22,641 | `C1R21-N02` |
| `PATCH-R2-2-02` | `PATCH-04` | `c1-r2a-eligibility-separation-contract.json` | `9ce4eb1ff45ecb17e8ef5993756ba6e2cfa0d8a3d632cbb7b7934bbbe1ede5d6` | 20,829 | `567f317d8b3a1516ef26cd2feb63458529fd9212cd6164e95fa6fc97800a09f7` | 23,167 | `C1R21-N01`, `C1R21-N03` |
| `PATCH-R2-2-03` | `PATCH-06` | `c1-r2a-single-execution-sequence.json` | `ef6017b7fe54e242a3c130dceb3741a7c1e91f2020779fa4454c17f0ab700260` | 30,042 | `1ec521216f8461fab057ee6c4ada9e21f998b2744f03e27941d5a3bf9e0d0206` | 32,675 | `C1R21-N01`, `C1R21-N03`, `C1R21-N04` |

## 2. 패치별 변경 포인터와 내용

### PATCH-R2-2-01 — anchor cadence 계약 (베이스: R2.1 `PATCH-03` 적용 뷰)

| 포인터 | op | 변경 |
|---|---|---|
| `/anchors/A2` | replace | `fields_specific`의 무조건 `hash_chain_from_a1_head_ok: true`·영수증 포함 head 설명을 **사유별 조건부**로 교체(A1 존재 시 true 필수, A1 이전 `RECOVERY_RESOLUTION`은 `NOT_APPLICABLE_BEFORE_A1` null/생략·true 금지·대체 근거 필수). `reason_payload_contract_r2_2` 참조 추가 |
| `/a2_reason_payload_r2_2` | add | 4사유 필수 payload 요약(A1 조건부 체크·FIRST_DISPATCH_FIXED 영수증 0·CANDIDATE_PROGRESS·PRE_FINAL_ACCEPTANCE·RECOVERY_RESOLUTION 대체 근거) + `separate_results: [seq_check, payload_check]` |
| `/reobservation_vs_issuance_r2_2` | add | identity unit `(ledger_instance_id, anchor_seq)`·재열람 규칙(동일 seq·payload·commit)·충돌 규칙(다른 payload → `ANCHOR_CONFLICT`, 다른 commit → `ANCHOR_REISSUE_CONFLICT`)·목록 분리 |
| `/r2_2_correction` | add | R2.2 식별(`base_layer: R2.1_PATCH_03`, `cumulative: true`) |

변경하지 않은 것: `anchor_chain_rules`(AC-02_R2_1·AC-03_R2_1·AC-08~10), `anchors/A1`·`anchors/A3`, `anchor_seq_rule_r2_1`, `selective_checkpoints_r2_1`의 순번·시점 정의(사유별 payload 상세는 R2.2 계약이 대체).

### PATCH-R2-2-02 — eligibility separation 계약 (베이스: R2.1 `PATCH-04` 적용 뷰)

| 포인터 | op | 변경 |
|---|---|---|
| `/CONSUMPTION_ELIGIBLE` | replace | `all_of`에 `CONSUMPTION_FIRST_ENTRY_CONFIRMED` 추가(기존 19원소 유지: HSA-P1 일치·공통 최신성·`POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED` 포함) |
| `/DISPATCH_ELIGIBLE` | replace | `all_of`에 `PHASE2_FIRST_ENTRY_CONFIRMED` 추가(기존 15원소 유지) |
| `/atoms` | replace | `CONSUMPTION_FIRST_ENTRY_CONFIRMED`(FEP-V1)·`PHASE2_FIRST_ENTRY_CONFIRMED`(FEP-V2) 추가, `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED`에 S04-G1 적용 순서 명시, `COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED`를 R2.2 DER 규칙 기준으로 갱신. 나머지 원소 정의 유지 |
| `/r2_2_eligibility_order` | add | `CREDENTIAL_ISSUED → RUN_IDENTITY_VERIFIED → ES04_01_05_EVIDENCE_VERIFIED → POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED_PRODUCED → CONSUMPTION_ELIGIBLE_EVALUATED → CRR_CREATED` 순서·미충족 결과(`S04_G1_EVIDENCE_INCOMPLETE`)·역전 코드(`APPLIED_ORDER_INVERSION_FAIL`) |
| `/r2_2_correction` | add | R2.2 식별(`base_layer: R2.1_PATCH_04`) |

변경하지 않은 것: `GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`·`PRODUCT_START_ALLOWED`(사전 시작 자격) 원소 — `GO_INVARIANTS_VERIFIED` 사후 조건화 유지(`F-04`).

### PATCH-R2-2-03 — single execution sequence (베이스: R2.1 `PATCH-06` 적용 뷰)

| 포인터 | op | 변경 |
|---|---|---|
| `/single_sequence_rules` | replace | SR-01~10 유지 + **SR-11**(HSA 존재와 실제 시작 이력 분리·최초 진입 확인), **SR-12**(S04 적용 순서 사슬·역전 FAIL), **SR-13**(S08 entry gate·종료 DISPATCH_ELIGIBLE 재확인) 추가 |
| `/stages/3` (S04) | replace | entry gate에 `HK_PHASE1_START_AUTHORIZATION_MATCHES(bound_run_identity 쌍 포함)`·`COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED`·`FIRST_ENTRY_GATE_P1(FEP-01~06)` 추가. actions를 9단계로 재고정: `… FIRST_ENTRY_GATE_P1 → 실행 신원 확인 → S04-G1a(자격 발급 확인·ES04-01~05 검증) → S04-G1b(POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED 생산) → CONSUMPTION_ELIGIBLE 평가 → CRR_CREATED는 S05에서만` |
| `/stages/7` (S08) | replace | entry gate에 `HK_PHASE2_START_AUTHORIZATION_MATCHES`·`COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED`·`PHASE2_FIRST_ENTRY_GATE(FEP-V2)` 추가(기존 `A1 존재`·`HK workflow_dispatch 1회 (Phase-2)` 유지). actions에 `PHASE2_FIRST_ENTRY_GATE 평가`·`DISPATCH_ELIGIBLE 평가 (S08 종료 시 재확인)`·RV-30 명시 |
| `/r2_2_correction` | add | R2.2 식별(`base_layer: R2.1_PATCH_06`) |

변경하지 않은 것: `/stages/4`(S05 CRR=HSA-P1 request_id), `/stages/8`(S09 후보 1 Eligibility·Dispatch 단일 지점), `/stages/9`(S10 후보 1 Running부터·재평가 금지) — `F-05` 확인.

## 3. R2.2 신규 계약 (R2.1 대응 계약 대체)

| R2.2 계약 | 대체(R2.1 계약) | R2.1 계약 sha256 | 대체 절 | 유지 절 |
|---|---|---|---|---|
| `c1-r2-2-first-entry-and-ledger-rollback-contract.json` | `c1-r2-1-ledger-common-rollback-boundary-contract.json` | `7d8a4bdc…f279c427` | DER-01/03/04, HSA-P1/P2 content·verification_rule, 최신성 원소 정의 | trust_boundaries, protection_levels, HK_RSC, DER-02/05/06/07(번호 계승), NR-01~05 |
| `c1-r2-2-anchor-a2-reason-payload-contract.json` | `c1-r2-1-anchor-seq-and-checkpoint-contract.json` | `c41bb3f8…82e76b2d` | A2 kind_specific_fields, 선택 고정점 evidence_field | anchor_kind/reason enum, kind_to_allowed_reasons, anchor_seq_rule, 예시 시퀀스, validity_rules |
| `c1-r2-2-credential-lifecycle-and-single-execution-sequence-order-contract.json` | `c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json` | `5fb87ac3…64aa2c9d` | lifecycle_order(S04 내부 순서 세분화), L2 when | L1~L4 증거 정의(E27·ES04·ES08·ESEND), #27 정의, 순서 모순 가드 |
| `c1-r2-2-state-verifier-contract.json` | `verify_r2_1_integrated.py` 검사 의미(C-04·C-05) | `6a521651…130318` | C-04 문자열 검사·C-05 S04/S09/S05 문구 검사 | R2.1 48검사·음성 9/9 회귀 유지 |

## 4. 문서(MD) — R2.1 대비 R2.2 문서

| 파일 | 내용 |
|---|---|
| `00-R2-2-CHANGELOG.md` | R2.2 변경 정본(지적 매핑·적용 순서·산출물·검증 결과·DG·투명 고지·Pilot-024 게시 참조) |
| `02-DIFF-SUMMARY-R2-2.md` | 본 문서 |
| `03-R4-COUNTEREXAMPLES-R2-2.md` | `R4-CE-01~12` 상태 기반 결과 표 |
| `patches/PATCH-INDEX.md` | R2.2 패치 색인 |
