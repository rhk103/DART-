# 00 — IAAS C1 R2.2 제한적 통합 정정 (C1R21-N01 ~ C1R21-N04)

| 구분 | 내용 |
|---|---|
| 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2.2` (권고 처분 `RETURN_FOR_NARROW_ENTRY_AND_EVIDENCE_CORRECTION_R2_2` 대응) |
| 지적 범위 | Round 4 재확인 신규 4건 — **Critical 1 / High 2 / Medium 1** (`C1R21-N01~N04`) + 직접 반례 `R4-CE-01~12` |
| 근거 회신 | `iaas-interop/inbox/IAAS-C1-REMEDIATION-DESIGN-R2-1-PILOT-023-R4/reply-raw.txt` · 1,545줄 / 69,836 B · sha256 `f96ebd9a290849abb27b7d9bb8bd48eba59951c6555d9b4104d973f13f998639` · Handover v14.15 · 기준 시각 2026-12-31 19:24:59 KST |
| 게시 기준(부모) | `Pilot-022` 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03` (`rhk103/DART-`, `iaas-c1-remediation-r2-pilot-022/`) — **재게시하지 않음** |
| 유효 정정 베이스 | `Pilot-023` 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8` (`rhk103/DART-`, `iaas-c1-remediation-r2-1-pilot-023/`) — **무변경, 재게시하지 않음** |
| R2 원본 | 3폴더 78파일 / 3,560,817 B — **읽기 전용, 무변경** (재해시 78/78 일치, 추가 0) |
| R2.1 산출물 | 31파일 / 397,297 B — **무변경** (핀 대조 31/31 일치, `SHA256SUMS` 29/29 OK) |
| 보존 기준선 | 905엔트리 / 44,750,230 B — **재해시 905 OK · 변경/누락/추가 0/0/0** (`evidence/preservation-905-recheck.json`) |
| 문서 성격 | R2.2 설계 정정본 — 승인 기록 아님. 구현·실측·자격 발급·조직 변경·게시·제품 실행 0 |
| 상태 | `approval_issued=false` · `real_execution_layer_ready=false` · `pre_a=NOT_RUN` · `hk_d7=NOT_ISSUED` · `real_product_663=NOT_RUN` · `execution=BLOCKED` · `d03_isolated=true` · `d03_mixed=false` · `iaas_only=true` |

> R2.2는 **R2 원본 78파일과 R2.1 31파일을 변경하지 않는다.** R2.2의 JSON 패치는 R2.1 적용 뷰(R2 원본 + R2.1 `PATCH-01~07`을 메모리에서 적용한 결과)를 베이스로 **누적 적용**(완전 교체 아님)된다. 대응 규범은 R2.2 계약 4종이 R2.1 계약의 해당 절을 대체(supersede)한다.

---

## 1. Round 4 재확인 결과와 정정 집계

- Round 4 판정: **FAIL — 제한적 통합 정정 필요**. 기존 `C1R2-N01~N06`은 CLOSED 3(N02·N04·N06) / PARTIAL 3(N01·N03·N05).
- 신규 4건: `C1R21-N01`(Critical) · `C1R21-N02`(High) · `C1R21-N03`(High) · `C1R21-N04`(Medium). 권고 단위 `R2.2`, 자료 요청 `R2.2-MR-01~04`.
- R2.1이 해결한 항목(GO 3판정 분리, 후보 1 dispatch 단일화, 8불변조건, 자격 범위 그룹, S06→S07→S08 원칙)은 **변경하지 않았다**(검사 `F-04~F-06`).

| ID | 심각도 | 결함 | R2.2 정정 계약/패치 | 검증 |
|---|---|---|---|---|
| `C1R21-N01` | **Critical** | HSA 시작 승인 존재와 실제 시작 이력(CRR/EOL)을 동일 취급해 정상 최초 S04·S08/S09 진입이 차단 | `c1-r2-2-first-entry-and-ledger-rollback-contract.json` · `PATCH-R2-2-02` · `PATCH-R2-2-03` | `B-01~B-10`, `R4-CE-01·02·06·07·08·09` |
| `C1R21-N02` | **High** | 복구 선행 A2(A1 이전)와 최초 dispatch A2(영수증 0)의 공통 필수 증거 모순 | `c1-r2-2-anchor-a2-reason-payload-contract.json` · `PATCH-R2-2-01` · `fixtures/*` | `C-01~C-10`, `R4-CE-03·04·11` |
| `C1R21-N03` | **High** | S04-G1 실제 검증 결과(ES04) 생산 순서와 소비 자격 평가 순서 불일치(+ S08 entry gate 포인터 누락) | `c1-r2-2-credential-lifecycle-and-single-execution-sequence-order-contract.json` · `PATCH-R2-2-02` · `PATCH-R2-2-03` | `D-01~D-11`, `R4-CE-05·12` |
| `C1R21-N04` | **Medium** | 구조 검사 통과와 정상 상태 충족 가능성(reachability/satisfiability) 미구분, S08 필수 원소 누락 미검출 | `c1-r2-2-state-verifier-contract.json` · `verify_r2_2_integrated.py` | `E-01~E-06`, `D-08·D-09`, `R4-CE-10` |

폐쇄 매트릭스는 `01-FINDINGS-CLOSURE-MATRIX.json`에 있다.

---

## 2. 정정 요점 (지적별)

### 2.1 C1R21-N01 (Critical) — 시작 승인(START_AUTHORIZED)과 실제 시작 이력(EFFECT)의 분리

- **상태 분리**: `START_AUTHORIZED`(HK가 해당 (run_id, run_attempt) 시도를 허용) / `FIRST_ENTRY_CONFIRMED`(독립 최초성 증명) / `EFFECT_EXPECTED`(효과 기록이 존재해야 하는 경계 통과) / `EFFECT_CONFIRMED`(효과 확인) / `ENTRY_OR_EFFECT_UNCERTAIN`(구별 불능 → BLOCKED).
- **HSA 확장**(`hsa_record_r2_2`): `bound_run_identity {run_id, run_attempt}`(비교 단위를 쌍으로 고정), `start_authorization_seq`(대상별 1부터 단조), `prestart_common_repo_ref_snapshot`(dispatch 시점의 세 ref head + `crr_absent_for_approval`/`a1_absent_for_execution` 또는 `eol_absent_for_execution`/`dispatch_record_absent_for_execution`). HK 통제 저장소 `iaas-approvals` 전용, 기계 쓰기 금지 유지.
- **최초 진입 증명 FEP-01~06**: ① 신원·문맥 일치 ② HK 시작 승인 레지스트리가 해당 subject의 단일 seq=1 승인(해소 승인 없음) ③ prestart 스냅샷 ancestry 정상 + 부재 플래그 참(RSC-PRE-V1) ④ 효과 기록 부재 ⑤ 후속 독립 앵커·해소 기록 부재 ⑥ 비교 단위 = `(run_id, run_attempt)` 쌍. **모두 참일 때만** `FIRST_ENTRY_CONFIRMED`.
- **상태 평가 규칙**(`state_evaluation_rules`, priority 순): `DER-07_R2_2`(복구 대기 차단) → `DER-06_R2_2`(판독 불능 차단) → `DER-10_R2_2`/`DER-04_R2_2`(신원 쌍 불일치 차단) → `DER-05_R2_2`(스냅샷 회귀 차단) → `DER-11_R2_2`/`DER-12_R2_2`(효과 확인 재소비·재진입 차단) → `DER-02_R2_2`(IN_DOUBT) → `DER-01_R2_2`/`DER-03_R2_2`(**HSA 존재 ∧ NOT 최초 진입 ∧ 효과 부재 ∧ 과거 시도 증거 존재**일 때만 차단) → `DER-08_R2_2`/`DER-09_R2_2`(최초 진입이고 효과 부재일 때만 PROCEED, `EFFECT_EXPECTED=false`) → `DER-13_R2_2`(최초성 미확정 → `ENTRY_OR_EFFECT_UNCERTAIN` BLOCKED) → `DER-14_R2_2`(fail-closed 기본 차단).
- **부정 단축 금지**(`forbidden_shortcuts` FS-01~05, 모두 allowed=false): S04에서 DER-01 무조건 생략 / S08에서 DER-03 무조건 생략 / 같은 run_id만으로 최초 간주 / 근거 없이 최초 추정 / HSA 있으면 재진입 허용.
- **자격 논리곱 편입**: `CONSUMPTION_ELIGIBLE` + `CONSUMPTION_FIRST_ENTRY_CONFIRMED`, `DISPATCH_ELIGIBLE` + `PHASE2_FIRST_ENTRY_CONFIRMED`(`PATCH-R2-2-02`). S04·S08 entry gate에 최초 진입 확인 고정(`PATCH-R2-2-03`).
- **검증**: 정상 최초 S04/S08 진입은 PROCEED(`B-02`, `B-03`), 과거 시도 후 회귀(`B-04`), EOL·dispatch 소실(`B-05`), 동일 run_id·다른 attempt(`B-06`), 미확인(`B-07`)은 BLOCKED. R2.1 규칙은 같은 정상 상태를 차단함을 음성 대조로 재현(`B-08`).

### 2.2 C1R21-N02 (High) — A2 사유별 완전 payload와 재열람 구분

- A2 공통 필수의 `hash_chain_from_a1_head_ok: true`를 **조건부**로 변경: A1 존재 시 true 필수, **A1 이전 RECOVERY_RESOLUTION은 적용 제외**(`A1_CHAIN_CHECK_APPLICABILITY=NOT_APPLICABLE_BEFORE_A1`, null 또는 생략; true는 `ANCHOR_PAYLOAD_CONTRADICTION`). 대체 신뢰 근거 `previous_trusted_anchor_basis`·`resolution_of`·`resolution_target_ref`·`hk_resolution_decision_ref`·`ownership_epoch_after` 필수.
- `FIRST_DISPATCH_FIXED`: `dispatch_record_sha256`·`dispatch_record_path`·`completed_candidates=0`·`latest_candidate_receipts=[]` 허용(영수증 요구 없음).
- `CANDIDATE_PROGRESS`: `subject_candidate_order(1..3)` + 해당 후보 receipt 포함. `PRE_FINAL_ACCEPTANCE`: 종결 범위 receipt 전부 + `execution_state_snapshot`.
- **순번 검증(`seq_check`)과 payload 검증(`payload_check`)을 별도 결과로 표시**.
- **재열람 vs 신규 발급**: 같은 `(ledger_instance_id, anchor_seq)`·같은 `payload_sha256`·같은 `anchor_commit_oid` = `REOBSERVATION_OF_EXISTING_ANCHOR`(허용, 신규 발급 아님, 순번 소비 0, 정원 영향 0). 다른 payload → `ANCHOR_CONFLICT`, 같은 payload·다른 commit → `ANCHOR_REISSUE_CONFLICT`. 발급 순서 목록과 관측 목록을 분리한다.
- **검증**: `R4-CE-03`(A1 이전 복구 A2 VALID + hash=true 결함 거부, `C-01·C-02`), `R4-CE-04`(영수증 0 VALID + dispatch 근거 누락·영수증 주장 결함 거부, `C-03·C-04`), `C-05·C-06`, `C-07`(분리 결과), `C-08`(적용 뷰), `C-09`(R2.1 모순 재현), `C-10`(`R4-CE-11` 재열람).

### 2.3 C1R21-N03 (High) — S04-G1↔소비 자격 평가 순서 정합화 + S08 entry gate 고정

- **S04 적용 순서 9단계**(`PATCH-R2-2-03` `/stages/3`, `contracts/…credential-lifecycle…json`): … `FIRST_ENTRY_GATE_P1` → 실행 신원 확인(OIDC (run_id, run_attempt) == HSA-P1.bound_run_identity) → **S04-G1a**(실제 자격 발급 확인·ES04-01~05 검증) → **S04-G1b**(`POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED` 생산) → **`CONSUMPTION_ELIGIBLE` 평가** → (S05에서만 CRR 생성).
- **순서 사슬**: `credential_issued < effective_permission_evidence_produced < effective_permission_verified < consumption_eligibility_evaluated < crr_created`. 순서 역전은 검사기 FAIL(`APPLIED_ORDER_INVERSION_FAIL`).
- **ES04 미생산 결과**(`R4-CE-05`): 실제 자격이 발급됐어도 ES04-01~05가 완전하지 않으면 `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED=false`, `CONSUMPTION_ELIGIBLE=false`, `CRR_CREATED=false`, `APPROVAL_CONSUMED=false`, 사유 `S04_G1_EVIDENCE_INCOMPLETE`.
- **S08 entry gate 고정**(`PATCH-R2-2-03` `/stages/7` — R2.1 변경 포인터 누락분): `A1 존재`, `HK workflow_dispatch 1회 (Phase-2)`, `HK_PHASE2_START_AUTHORIZATION_MATCHES`, `COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED`, `PHASE2_FIRST_ENTRY_GATE` + actions `PHASE2_FIRST_ENTRY_GATE 평가`, RV-30, `DISPATCH_ELIGIBLE 평가`(S08 종료 시 재확인).
- VM-1의 S04-G1 구조 검증과 VM-2의 실제 후보 격리 관측(RV-19/20·CG-12)을 구분한다(`vm1_observes_candidate_isolation=false`).
- **검증**: `D-01`(R2.2 순서 PASS), `D-02`(R2.1 뷰 FAIL 재현), `D-03`(역전 변조 FAIL), `D-04~D-06`(자격성 평가), `D-07`, `D-08~D-09`(S08), `D-10`, `D-11`.

### 2.4 C1R21-N04 (Medium) — 상태 기반 검사기 강화

- `verify_r2_2_integrated.py`가 `STATIC_STRUCTURE_CHECKS`와 `NORMAL_FIRST_ENTRY_REACHABLE`/`NORMAL_FIRST_DISPATCH_REACHABLE`를 **별도 산출**하고, gate는 `구조 PASS ∧ 정상 경로 도달 가능 ∧ R4-CE 전건 통과`일 때만 PASS.
- R2.1 모델에서 `STATIC_STRUCTURE_CHECKS=PASS`·`NORMAL_FIRST_ENTRY_REACHABLE=false`·`gate=FAIL` 동시 성립을 음성 대조로 재현(`E-01`) — R4 §10.2 지적 그대로. R2.2 모델은 둘 다 참(`E-02`).
- 상태 평가기는 계약의 `state_evaluation_rules`·사유별 payload 제약·적용 뷰 원소를 **데이터로 읽어** 계산한다(하드코딩 결과 없음; 규칙 변조 민감도 `E-03`).
- **S08 필수 원소 누락 적용 뷰 검출**: entry gate 토큰 3 + 리터럴 2 + actions 토큰 3을 적용 뷰에서 직접 검사; 각각 제거한 변조 4종 전부 FAIL(`D-09`, `R4-CE-10`).
- **상태 진실표** `evidence/entry-state-truth-table.json`: S04 12행 + S08 12행 = 24행, 24/24 일치.
- **R2.1 회귀**: `verify_r2_1_integrated.py`를 R2.1 산출물 임시 사본에서 재실행 → **48/48 PASS, 음성 대조 9/9, gate PASS**(`F-01`, `evidence/r2-1-regression-run.json`); 기존 반례 15건 표·참조 검사 ID 전건 PASS(`F-02`); R2.1 산출물 무변경(`F-03`).

---

## 3. 적용 순서 (명시)

```text
1) PILOT-022 부모 원본 (commit c90dbcafc27fb422e255cb0178a4c62b76d1ba03, R2 원본 78파일 — 무변경 참조)
2) PILOT-023 유효 정정 (commit dd2727a04ec8ebb019f2fa4669d8a769edbb12c8, R2.1 PATCH-01~07 적용 뷰 — 무변경 참조)
3) R2.2 추가 정정 (PILOT-024 게시): PATCH-R2-2-01~03을 2)의 적용 뷰 사본 위에 누적 적용 (완전 교체 아님)
4) 최종 유효 적용 뷰 (cumulative_applied_view)
```

| R2.2 패치 | 베이스(R2.1 패치·적용 뷰) | 대상 R2 원본 | R2.2 적용 뷰 sha256 (앞16) | R2.2 적용 뷰 B |
|---|---|---|---|---:|
| `PATCH-R2-2-01` | `PATCH-03` · `59c05e0a95f264a7…` | `c1-r2a-anchor-cadence-contract.json` | `d53c94d01fd9a0f2…` | 22,641 |
| `PATCH-R2-2-02` | `PATCH-04` · `9ce4eb1ff45ecb17…` | `c1-r2a-eligibility-separation-contract.json` | `567f317d8b3a1516…` | 23,167 |
| `PATCH-R2-2-03` | `PATCH-06` · `ef6017b7fe54e242…` | `c1-r2a-single-execution-sequence.json` | `1ec521216f8461fa…` | 32,675 |

- 같은 객체를 R2.1과 R2.2가 모두 변경하는 경우: **R2.1 적용 뷰 위 누적 적용**(R2.2 패치의 `base_view.r2_1_applied_view_sha256`이 그 베이스 뷰다). 전체 해시·바이트는 `evidence/applied-views-r2-2.json`과 `02-DIFF-SUMMARY-R2-2.md`에 있다.
- R2.2 계약 4종의 `supersedes.r2_1_contract.sha256`은 실제 R2.1 계약 파일 해시와 일치한다(`A-10`). 변경 대상이 아닌 R2.1 계약(go-release·credential-scope-group·s08-timing·measurement-phase-mapping)과 R2.1 패치 PATCH-01/02/05/07/08/09/10은 그대로 유효하다.

---

## 4. 산출물 구성

| 경로 | 역할 |
|---|---|
| `00-R2-2-CHANGELOG.md` | 본 변경 정본 |
| `01-FINDINGS-CLOSURE-MATRIX.json` | `C1R21-N01~N04` 폐쇄 매트릭스(변경 파일·패치·검사·R4-CE·잔여 한계·R2.1 CLOSED 보존) |
| `02-DIFF-SUMMARY-R2-2.md` | R2.1 적용 뷰 대비 R2.2 적용 뷰 차이표(패치별 포인터·해시) |
| `03-R4-COUNTEREXAMPLES-R2-2.md` | `R4-CE-01~12` 상태 기반 결과 표(정상 모델 수락·결함 모델 거부·부작용·재사용·자동재개) |
| `contracts/c1-r2-2-first-entry-and-ledger-rollback-contract.json` | N01 정본(상태 분리·FEP-01~06·DER-01_R2_2~14_R2_2·HSA 확장·금지 단축) |
| `contracts/c1-r2-2-anchor-a2-reason-payload-contract.json` | N02 정본(사유별 A2 payload·A1 조건부 체크·재열람 vs 발급) |
| `contracts/c1-r2-2-credential-lifecycle-and-single-execution-sequence-order-contract.json` | N03 정본(S04 9단계 순서·strict 순서 사슬·결과 규칙·S08 gate) |
| `contracts/c1-r2-2-state-verifier-contract.json` | N04 정본(검사기 요구 의미·S08 필수 원소·R4-CE 커버리지) |
| `contracts/c1-r2-2-contract-index.json` | 계약·패치·픽스처 색인, `R2.2-MR-01~04` 매핑, 적용 순서 |
| `patches/PATCH-R2-2-01.json` | N02 누적 패치(anchor cadence) |
| `patches/PATCH-R2-2-02.json` | N01·N03 누적 패치(eligibility separation) |
| `patches/PATCH-R2-2-03.json` | N01·N03·N04 누적 패치(single execution sequence) |
| `patches/PATCH-INDEX.md` | 패치 색인 |
| `fixtures/fixture-recovery-resolution-pre-a1.json` | `R4-CE-03` 픽스처(A1 이전 복구 A2, 결함 변형 포함) |
| `fixtures/fixture-first-dispatch-zero-receipts.json` | `R4-CE-04` 픽스처(영수증 0 최초 dispatch, 결함 변형 포함) |
| `fixtures/fixture-candidate-progress.json` | CANDIDATE_PROGRESS 정상/결함 |
| `fixtures/fixture-pre-final-acceptance.json` | PRE_FINAL_ACCEPTANCE 정상/결함 |
| `fixtures/fixture-anchor-reobservation.json` | `R4-CE-11` 재열람/충돌 픽스처 |
| `verify_r2_2_integrated.py` | R2.2 통합 검사기(53검사·음성 9/9·상태 진실표·R4-CE·R2.1 회귀) |
| `run_r4_ce_state_evaluation.py` | `R4-CE-01~12` 상태 평가 단독 실행 스크립트 |
| `evidence/entry-state-inputs-r4-ce.json` | `R4-CE-01~12` 입력 상태·fixture 참조(R2.2-MR-01) |
| `evidence/entry-state-truth-table.json` | S04/S08 entry 상태 진실표 24행(계약 규칙 계산) |
| `evidence/r4-ce-01-12-state-evaluation.json` | `R4-CE-01~12` 상태 계산 결과(정상 모델 수락·결함 모델 거부·부작용 등) |
| `evidence/applied-views-r2-2.json` | R2.1·R2.2 적용 뷰 해시·바이트 기록(R2.2-MR-03) |
| `evidence/verification-result.json` | 통합 검사기 실행 결과 |
| `evidence/verification-run.log` | 통합 검사기 실행 로그 |
| `evidence/r4-ce-run.log` | `R4-CE-01~12` 단독 실행 로그 |
| `evidence/r2-1-baseline-pin.json` | R2.1 산출물 31파일 핀(무변경 대조 기준) |
| `evidence/r2-1-regression-run.json` | R2.1 검사기 재실행 결과 요약 |
| `evidence/preservation-905-recheck.json` | 보존 905엔트리/44,750,230B 재해시 결과 |
| `evidence/sha256sums-check.txt` | `sha256sum -c SHA256SUMS.txt` 결과(체크섬 대상 제외) |
| `SHA256SUMS.txt` | 자기 제외 전 파일 체크섬(검증 후 생성 결과 파일 제외 규칙 포함) |

---

## 5. 검증 결과 요약

- **R2.2 통합 검사**: 총 **53검사 — 53 PASS / 0 FAIL**, 양성 대조 44, **음성 대조 9/9 검출**, **gate = PASS**(`evidence/verification-result.json`).
  - `A_INPUT_INTEGRITY` 10 — R2 원본 78·R2.1 31파일 무변경, R2.1·R2.2 적용 뷰 재계산 일치, 905엔트리/44,750,230 B 0/0/0, 경계 플래그, 민감정보 스캔 `PASS_0_HITS`, 색인·supersedes 핀.
  - `B_N01_FIRST_ENTRY` 10(음성 1) — 상태 분리·FEP·DER 규칙·금지 단축, `R4-CE-01·02·06·07·08·09`, R2.1 결함 재현, 자격 원소 편입, 신원 단위 쌍.
  - `C_N02_ANCHOR_A2` 10(음성 2) — 사유별 payload 4종 정상/결함, 순번·payload 분리 결과, 적용 뷰, R2.1 모순 재현, `R4-CE-11` 재열람.
  - `D_N03_ORDER_AND_S08` 11(음성 4) — S04 순서(정상·R2.1 재현·역전 변조), `R4-CE-05` 정상/결함·양성, 9단계 계약↔뷰 정합, S08 gate(정상·원소 제거 변조 4종), VM 분리, SR-11~13.
  - `E_N04_VERIFIER_STRENGTH` 6(음성 1) — 구조/도달 가능성 분리( R2.1 모델 재현·R2.2 모델 PASS), 규칙 민감도, 진실표 24/24, `R4-CE` 12건 기록 완전성, 폐쇄 매트릭스 정합.
  - `F_R2_1_REGRESSION` 6 — R2.1 검사기 재실행 48/48·음성 9/9·gate PASS, 기존 반례 15건 PASS, R2.1 핀 31파일·SHA256SUMS 29/29, GO 3판정·S09/S10 단일 dispatch·CLOSED 항목 불변.
- **도달 가능성(분리 산출)**: `STATIC_STRUCTURE_CHECKS=PASS` · `NORMAL_FIRST_ENTRY_REACHABLE=true` · `NORMAL_FIRST_DISPATCH_REACHABLE=true` · `NORMAL_PATH_REACHABLE=true` · `R4_CE_ALL_PASS=true` → gate PASS.
- **R4-CE-01~12**: 정상 모델 수락 **12/12**, 결함 모델 거부 **12/12**, 일치 **12/12**, 부작용(CRR·소비·EOL·제품 시작·자동 재소비·자동 재개) 전건 0.
- **재실행 안내**: `verify_r2_2_integrated.py`를 기본 경로로 다시 실행하면 `evidence/verification-result.json`·`preservation-905-recheck.json`의 시각이 바뀌어 `SHA256SUMS`가 달라진다. 재검증 시에는 `--out /tmp/…`처럼 다른 출력 경로를 주거나, 재실행 후 `SHA256SUMS.txt`를 다시 생성하라. `R2.1 회귀(F-01)`는 R2.1 산출물을 임시 사본으로 복사해 실행하므로 R2.1 원본을 건드리지 않는다.

---

## 6. HK 결정 게이트 DG-1 ~ DG-6 (R4 기준, R2.2가 바꾸지 않음)

| Gate | Round 4 판정 | R2.2 상태 | HK 결정·확인 필요 |
|---|---|---|---|
| **DG-1** 설계 확정 | CONDITIONAL | **R2.2 정정 제출 완료, 결정 대기** | HSA-P1/P2 확장 필드(bound_run_identity·start_authorization_seq·prestart 스냅샷)의 HK dispatch 수동 동작 포함 채택, 첫 재dispatch 보수적 차단 정책(CE-01d), S04-G1·#27 해석(HK-D6), 방안 A, `/workspace/c1/`, ALL_445, 신규 저장소 2개 |
| **DG-2** 읽기 전용 상태 조사 | PASS(설계) | 변경 없음 | iaas-approvals 시작 승인 레지스트리 판독 가능성 확인(선행 조건) |
| **DG-3** capability probe | CONDITIONAL | 변경 없음 | 별도 승인 전 실행 0 |
| **DG-4** 구현·반영 | CONDITIONAL | BUILD-OFFLINE 후보(구현 0) | 상태 평가기·합성 fixture·진리표는 오프라인 분리 가능; 실제 backend·승인 소비·자격 발급 보류 |
| **DG-5** 실제 PRE-A | FAIL | **실측 0** | PRE-A 28 = VERIFIED_READONLY 4 / NOT_RUN 24 / SATISFIED 0, #27 NOT_RUN 유지 |
| **DG-6** 실제 승인·실행 | FAIL | **차단 유지** | HK-D7 NOT_ISSUED, REAL_663 NOT_RUN, EXECUTION=BLOCKED |

---

## 7. 투명 고지 (미확정·제안값·잔여 한계)

- **폐쇄는 설계·계약·상태 계산 수준의 주장**이며 Astra Round 5 독립 검토 전까지 최종 확정이 아니다. 실제 구현·조직 관측·자격 발급·PRE-A·제품 663건 실행은 0이다.
- **잔여 한계**: ① 조직 전체(iaas-approvals·iaas-anchors·HK 계정) 동시 침해는 범위 밖. ② 동일 `(run_id, run_attempt)`의 살아있는 단일 job 내부 단계 역행은 SR-06이 차단하며, 실행 시작 이후의 모든 재시도는 새 HK dispatch(FEP-02 차단)를 요구한다. ③ HSA 기록은 HK 수동 dispatch 동작에 포함되는 절차 통제이며, 첫 재dispatch부터 HK 해소 레코드 없이 차단되는 보수적 정책은 HK 결정 사항이다. ④ HK_RSC·FEP는 탐지·차단이며 예방이 아니다(AC-06 유지).
- **제안값 유지**: `execution_plan_sha256=null` / `NOT_COMPUTED`, `ownership_epoch` 초기 1, 후보 잔여 창 360초, `/workspace/c1/` 미승인 제안.
- **역사적 경계 유지**: 905엔트리는 잠정 기준선이며 독립 재해시 완료·최종 동결 승인을 선언하지 않는다. `original_write_prohibition_complied=false` 미변경. 비용 미관측값을 0으로 기록하지 않는다.
- **검증 성격**: 설계·정적·상태 계산 검사만 수행. 외부 GitHub 접속·푸시·OS(실행 VM) 쓰기·자격 발급·조직 변경·제품 실행 0. 로컬 `downloads/` 기준이며 R2 원본 78파일·R2.1 31파일은 읽기 전용으로만 사용했다.

---

## 8. 다음 단계 — `Pilot-024` 게시 참조 (게시는 본 패키지 작업 이후 별도 실행)

- 게시 폴더(권고): `iaas-c1-remediation-r2-2-pilot-024/` (`rhk103/DART-` `main`, 부모 커밋 = `Pilot-023` `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`, 단일 비강제 fast-forward).
- **재게시 금지(미재게시 대상)**: ① R2 원본 78파일(부모 `c90dbcaf…` 참조), ② R2.1 산출물 31파일(`Pilot-023` 커밋 참조) — 게시물에는 R2.2 delta(본 폴더 전체)만 올린다.
- 게시 파일 수: 본 폴더 전체(문서 4 + 계약 5 + 패치 4 + 픽스처 5 + 검증기·실행 스크립트 2 + 증거 11 + `SHA256SUMS.txt`) — **`SHA256SUMS.txt` 검증 대상은 자기 자신과 `evidence/sha256sums-check.txt`를 제외**한다.
- 게시 전 사전 안전 스캔 `PASS_0_HITS` 재확인, 게시 후 커밋 고정 raw URL 바이트·SHA-256 대조. R2.1 `SHA256SUMS.txt`(29/29)와 R2.1 31파일 핀(`evidence/r2-1-baseline-pin.json`)이 게시 전후 불변인지 확인.
- `00-CASE-MANIFEST.json`에는 `parent_iaas_commit=dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`, `grandparent_reference_commit=c90dbcafc27fb422e255cb0178a4c62b76d1ba03`, `r2_78_files_republished=false`, `r2_1_31_files_republished=false`, `approval_issued=false`, `d03_isolated=true`, `d03_mixed=false`, `iaas_only=true`를 명시한다.
- 재실행으로 증거 파일 시각이 바뀌지 않도록 **게시 전에는 검사기를 기본 경로로 다시 실행하지 말 것**(재실행 시 `SHA256SUMS.txt` 재생성 필요).
