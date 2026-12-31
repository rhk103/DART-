# 03 — R4 상태 기반 반례 R4-CE-01~12 결과 (정상 모델 수락 · 결함 모델 거부)

Astra Round 4 §14가 요구한 반례 12건의 **상태 기반 계산 결과**다. 실제 제품·실제 원장·실제 조직 시험 결과가 아니다(실행 0).
모든 판정은 `verify_r2_2_integrated.py`가 입력 상태(`evidence/entry-state-inputs-r4-ce.json`)와 `fixtures/`를 R2.2 계약의 규칙 데이터(`state_evaluation_rules`·`reason_required_payload`·적용 뷰 원소)에 대입해 계산했다. 기록 원문은 `evidence/r4-ce-01-12-state-evaluation.json`(전건 `match=true`, `normal_model_accepted=true`, `defect_model_rejected=true`)에 있다.

- **정상 모델 수락 12/12 · 결함 모델 거부 12/12 · 일치 12/12**
- 부작용 수: 모든 항목 `crr_created=0 · approval_consumed=0 · eol_created=0 · product_started=0 · auto_reconsume=0 · auto_resume=0`
- 소비 상태: 진입 게이트 단계에서 소비는 발생하지 않음(PROCEED는 "다음 단계 진행 허용"일 뿐 자동 소비·자동 시작 아님)
- 재사용 상태: 차단 시 `REUSE_FORBIDDEN`, 진행 시 `NOT_APPLICABLE` (승인 재사용은 어떤 경우에도 허용하지 않음)
- 자동 재개 상태: 전건 `DISABLED`

## 1. 결과 표

| ID | 지적 | 입력 상태(요약) | 평가 규칙 ID(계산 결과) | 계산 판정 | 기대 결과 | 일치 | 정상 모델 | 결함 모델(변조)와 검출 결과 | 결함 거부 |
|---|---|---|---|---|---|---|---|---|---|
| `R4-CE-01` | N01 | HSA-P1 정상 최초 진입(신원 쌍 일치, 단일 seq=1 승인, prestart 스냅샷 정상, 효과·후속 증거 부재), CRR 없음 | `DER-08_R2_2` (FEP-01~06 전부 참) | `FIRST_ENTRY_CONFIRMED` / `PROCEED_FIRST_CONSUMPTION` (`EFFECT_EXPECTED=false`, `s05_allowed=true`) | 독립 최초성 증명 후 S05 진행 | ✔ | 수락 | R2.1 `DER-01`(최초 진입 구분 없음) 적용 → `BLOCKED`(정상 최초 진입 차단) → 기대 불일치 검출 | ✔ |
| `R4-CE-02` | N01 | HSA-P2 정상 최초 진입(신원 쌍 일치, 단일 seq=1 승인, A1 앵커 존재, 스냅샷 정상, EOL·dispatch 부재) | `DER-09_R2_2` | `PHASE2_FIRST_ENTRY_CONFIRMED` / `PROCEED_FIRST_PHASE2` (`eol_creation_allowed=true`) | 독립 최초성 증명 후 최초 lease 생성 | ✔ | 수락 | R2.1 `DER-03` 적용 → `BLOCKED` → 검출 | ✔ |
| `R4-CE-03` | N02 | A0만 존재, A1 미발급, A2 `RECOVERY_RESOLUTION`(seq 1) — `hash_chain_from_a1_head_ok=null`, A0 연결·해소 대상·HK 결정·epoch 대체 근거 존재 | `reason_required_payload.RECOVERY_RESOLUTION`·`a1_chain_check_rule` | `seq_check=VALID` · `payload_check=VALID` · `overall=VALID` | 존재하지 않는 A1 검사 성공 요구 없음 | ✔ | 수락 | ① `hash_chain_from_a1_head_ok=true` → `ANCHOR_PAYLOAD_CONTRADICTION` ② 대체 근거 누락 → `REQUIRED_FIELD_MISSING` 검출 | ✔ |
| `R4-CE-04` | N02 | A0→A1 뒤 S09 직후 `FIRST_DISPATCH_FIXED`(seq 2), `latest_candidate_receipts=[]`, `completed_candidates=0`, dispatch record sha256/path 존재 | `reason_required_payload.FIRST_DISPATCH_FIXED` | `seq_check=VALID` · `payload_check=VALID` · `overall=VALID` | 사유별 근거가 충족되면 유효(영수증 0 허용) | ✔ | 수락 | ① dispatch 근거 누락 → `REQUIRED_FIELD_MISSING` ② 영수증 주장 → `FIRST_DISPATCH_RECEIPT_INCONSISTENT` 검출 | ✔ |
| `R4-CE-05` | N03 | 실제 자격 발급 완료, ES04-01~05 미생산, 나머지 소비 자격 원소 참 | `s04_g1_outcome_rules.if_evidence_missing` + R2.2 `CONSUMPTION_ELIGIBLE.all_of`(20원소) | `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED=false` → `CONSUMPTION_ELIGIBLE=false`, `CRR_CREATED=false`, `APPROVAL_CONSUMED=false`, 사유 `S04_G1_EVIDENCE_INCOMPLETE` (+양성 대조: ES04 완전 → `true`) | 소비 자격 미충족 | ✔ | 수락 | 적용 eligibility 뷰에서 `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED` 원소 제거 → `CONSUMPTION_ELIGIBLE=true` 오판 검출 | ✔ |
| `R4-CE-06` | N01 | 과거 소비 시도(HSA-P1 seq 1, 다른 run) 후 공통 저장소 회귀, 현재 run의 새 HSA-P1(seq 2)만 신원 일치, CRR/CRO/A1 부재 | `DER-01_R2_2` (FEP-02 거짓, `PRIOR_ATTEMPT_EVIDENCE=true`) | `CONSUMPTION_ATTEMPT_AUTHORIZED_BUT_EVIDENCE_ABSENT` / `BLOCKED` | 자동 재소비 0 | ✔ | 수락 | FEP-02 `always_true` + `DER-01_R2_2` 제거(HSA 있으면 최초 간주) → `PROCEED_FIRST_CONSUMPTION` 오판 검출 | ✔ |
| `R4-CE-07` | N01 | 과거 실행(HSA-P2 seq 1, 다른 run) 후 EOL·dispatch 소실, 현재 run의 새 HSA-P2(seq 2)만 신원 일치 | `DER-03_R2_2` (+부사유 `SECOND_PHASE2_START_AUTHORIZATION_CONFLICT`) | `PHASE2_START_AUTHORIZED_BUT_OWNERSHIP_ABSENT` / `BLOCKED` | 자동 재개 0 | ✔ | 수락 | FEP-02 `always_true` + `DER-03_R2_2` 제거 → `PROCEED_FIRST_PHASE2` 오판 검출 | ✔ |
| `R4-CE-08` | N01 | 동일 run_id·다른 run_attempt(HSA-P1/P2는 attempt 1 고정, 현재 attempt 2) | S04 `DER-10_R2_2` / S08 `DER-04_R2_2` | `PHASE1_START_NOT_AUTHORIZED_FOR_THIS_RUN_ATTEMPT` / `PHASE2_START_NOT_AUTHORIZED_FOR_THIS_RUN_ATTEMPT`, 둘 다 `BLOCKED` | 무단 재진입 거부 | ✔ | 수락 | 비교 단위를 run_id만으로 바꾸고 FEP-06·DER-10/04 제거 → 둘 다 `PROCEED` 오판 검출 | ✔ |
| `R4-CE-09` | N01 | HSA-P1 신원 일치·스냅샷 정상·효과 부재이나 HK 시작 승인 레지스트리 불완전(`complete=false`) → 최초성 확정 불가 (부: 앵커 판독 불능) | `DER-13_R2_2` (부: `DER-06_R2_2`) | `ENTRY_OR_EFFECT_UNCERTAIN` / `BLOCKED` (부: `INDEPENDENT_EVIDENCE_UNAVAILABLE` / `BLOCKED`) | `BLOCKED` | ✔ | 수락 | `DER-13_R2_2`를 `PROCEED`(추정 허용)로 바꾼 변조 → `ASSUMED_FIRST_ENTRY`/`PROCEED` 오판 검출 | ✔ |
| `R4-CE-10` | N04 | R2.2 적용 시퀀스 뷰 `S08` entry gate·actions (부: R2.1 뷰) | `s08_required_elements` (entry 토큰 3·리터럴 2·actions 토큰 3) → `check_s08_required` | R2.2 뷰 `s08_ok=true` · R2.1 뷰 `s08_ok=false`(HSA-P2·공통 최신성·PHASE2 최초 진입 확인·DISPATCH_ELIGIBLE 평가 등 누락) | S08 필수 원소 누락 적용 뷰 → 검사기 FAIL | ✔ | 수락 | entry 토큰 3종·actions 토큰 1종 각각 제거 변조 4종 → 모두 `s08_ok=false` 검출 | ✔ |
| `R4-CE-11` | N02 | 발급 5앵커(seq 0..4) + 관측 3건(seq 2 동일 payload·동일 commit 2회, seq 1 1회) | `reobservation_vs_issuance` → `validate_anchor_observations` | `overall=VALID`, 관측 전건 `REOBSERVATION_OF_EXISTING_ANCHOR`, `new_issuance_count_from_observations=0`, `seq_check=VALID`, 충돌 0 | 재열람 허용, 신규 발급 아님 | ✔ | 수락 | ① 같은 seq 다른 payload → `ANCHOR_CONFLICT` ② 같은 payload 다른 commit → `ANCHOR_REISSUE_CONFLICT` ③ 관측 행을 발급 목록에 삽입 → `seq_check=INVALID`+`ANCHOR_CONFLICT` 검출 | ✔ |
| `R4-CE-12` | N03 | S04 actions의 `S04-G1a`→`S04-G1b`→`CONSUMPTION_ELIGIBLE 평가` 순서 (부: R2.1 뷰, 역전 변조 뷰) | `applied_s04_action_order_r2_2.order_check_tokens` → `check_s04_order` | R2.2 뷰 `order_valid=true`(5<6<7) · R2.1 뷰 `order_valid=false`(`S04-G1a/G1b` 토큰 부재) · 역전 변조 `order_valid=false` | 역전 → 검사기 FAIL | ✔ | 수락 | R2.1 뷰와 순서 맞바꿈 변조 모두 `APPLIED_ORDER_INVERSION_FAIL` 검출 | ✔ |

## 2. 반례 → 검사 ID 요약

| 반례 | 지적 | R2.2 검사 ID | 상태 평가 기록 |
|---|---|---|---|
| R4-CE-01 | C1R21-N01 | `B-02`, `B-08`(R2.1 결함 재현) | `evidence/r4-ce-01-12-state-evaluation.json` |
| R4-CE-02 | C1R21-N01 | `B-03`, `B-08` | 동일 |
| R4-CE-03 | C1R21-N02 | `C-01`, `C-02`, `C-09` | 동일 |
| R4-CE-04 | C1R21-N02 | `C-03`, `C-04` | 동일 |
| R4-CE-05 | C1R21-N03 | `D-04`, `D-05`, `D-06` | 동일 |
| R4-CE-06 | C1R21-N01 | `B-04` | 동일 |
| R4-CE-07 | C1R21-N01 | `B-05` | 동일 |
| R4-CE-08 | C1R21-N01 | `B-06`, `B-10` | 동일 |
| R4-CE-09 | C1R21-N01 | `B-07` | 동일 |
| R4-CE-10 | C1R21-N04 | `D-08`, `D-09` | 동일 |
| R4-CE-11 | C1R21-N02 | `C-10` | 동일 |
| R4-CE-12 | C1R21-N03 | `D-01`, `D-02`, `D-03` | 동일 |

## 3. 단독 실행 방법

```text
python3 run_r4_ce_state_evaluation.py            # evidence/r4-ce-01-12-state-evaluation.json 갱신
python3 run_r4_ce_state_evaluation.py /tmp/ce.json   # 다른 경로로 출력(봉인 파일 보존)
```

실행 로그는 `evidence/r4-ce-run.log`에 있다. R2.1 기존 반례 15건은 `F-02`가 R2.1 산출물의 반례 요약표와 `verification-result.json` 검사 ID를 대조해 회귀 유지(PASS)를 확인한다.
