# 01 — IAAS C1 설계 보완 R2.2 (`IAAS-C1-REMEDIATION-DESIGN-01-R2.2`) 독립 기술 검토 요청서 (`IAAS-C1-REMEDIATION-DESIGN-PILOT-024`)

- 케이스 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-024` · 파일럿 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-024` · 작업 단위: `IAAS-C1-REMEDIATION-DESIGN-01-R2.2` — **C1 설계 보완 R2.2 제한적 통합 정정본(32파일, 475,631 B)** 독립 검토 의견 요청
- 검토 단계: **C1 보완형 설계 스레드(`c1-remediation-design-01`) round 5** — Round 4 재확인(`IAAS-C1-REMEDIATION-DESIGN-R2-1-PILOT-023-R4`, `FAIL · RETURN_FOR_NARROW_ENTRY_AND_EVIDENCE_CORRECTION_R2_2`)에 대한 **R2.2 단일 제한적 통합 정정 응답**입니다. `IAAS-BRIDGE-01`(Round 10 `PASS`), `READINESS-01`(종결), `EL-R1`(종결), `D-03`과 별개입니다.
- 직전 제출(부모 IAAS 케이스): `IAAS-C1-REMEDIATION-DESIGN-PILOT-023` — 게시 커밋 **`dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`** (`iaas-c1-remediation-r2-1-pilot-023/`, 34파일 = R2.1 산출물 31파일 397,297 B + 제어 3파일) · `message_id` `MSG-6864f72d85b56426d934a9a4056040e8` — **무변경**.
- 손자 부모 참조(그랜드페어런트): `IAAS-C1-REMEDIATION-DESIGN-PILOT-022` — 게시 커밋 **`c90dbcafc27fb422e255cb0178a4c62b76d1ba03`** (`iaas-c1-remediation-r2-pilot-022/`, 81파일 = R2 원본 78파일 3,560,817 B + 제어 3파일) — **무변경**.
- **전체 R2 원본 78파일과 R2.1 산출물 31파일은 이번 게시물에 재게시하지 않습니다(`r2_78_files_republished: false`, `r2_1_31_files_republished: false`).** R2 원본은 손자 부모 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 `iaas-c1-remediation-r2-pilot-022/`(R2-A `r2-a-sequence-ledger/` 24 · R2-B `r2-b-auth-binding/` 22 · R2-C `r2-c-manifest-prea/` 32)로, R2.1 유효 정정은 부모 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`의 `iaas-c1-remediation-r2-1-pilot-023/`(R2.1 산출물 31파일 — R2.1 `PATCH-01~07` 적용 뷰의 베이스)로 그대로 참조합니다.
- 회신 대상: Astra Round 4 재확인 보고서(`IAAS-C1-REMEDIATION-DESIGN-R2-1-PILOT-023-R4`, `reply-raw.txt` 1,545줄, 69,836 B, sha256 `f96ebd9a290849abb27b7d9bb8bd48eba59951c6555d9b4104d973f13f998639`, Handover v14.15, 검토 기준 시각 2026-12-31 19:24:59 KST) — 판정 `FAIL`, **기존 `C1R2-N01~N06` CLOSED 3(`C1R2-N02`·`N04`·`N06`) / PARTIAL 3(`C1R2-N01`·`N03`·`N05`) / OPEN 0**, **신규 4건 `C1R21-N01~N04` — Critical 1 / High 2 / Medium 1**, `R2.1-MR-01~04` ACCEPTED 2 / PARTIAL 2, 권고 처분 `RETURN_FOR_NARROW_ENTRY_AND_EVIDENCE_CORRECTION_R2_2` · 권고 다음 작업 단위 `IAAS-C1-REMEDIATION-DESIGN-01-R2.2`, 필수 반례 `R4-CE-01~12`, 자료 요청 `R2.2-MR-01~04`
- 기준선: `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS`(합성·정적, 커밋 `5773d6b64f75a1cf2f495031ee9e2eba99127dab`) · `C1 = PARTIAL` · `C1_CURRENT_STATE = UNCONFIRMED` · `C2`(자택 PC/WSL) 제외(2026-12-29 HK 결정) · `C3` 미검토 · `D-03` 완전 분리
- 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=false`** · **`PRE_A=NOT_RUN`** · **`HK_D7=NOT_ISSUED`** · **`EXECUTION=BLOCKED`** · **실제 제품 663건 `NOT_RUN`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`** · `additional_charge_ceiling_microusd: 0` · `actual_billing_microusd: null` · **폐쇄 주장 수준: "설계·계약·상태 계산 수준이며 Astra Round 5 독립 검토 전 최종 확정 아님"**
- 생성: 2026-12-31T12:06:24Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-a842c2fda556fc9e86166c71ee8013e0` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `r2-2-entry-evidence-correction/` **32파일**은 `/workspace/downloads/iaas-c1-r2-2-entry-evidence-correction-20261231/` 원본 **바이트 그대로**입니다(원본 `SHA256SUMS.txt` 자기 제외 **30/30 OK** — R2-B 체크섬 제외 규칙과 동일하게 `SHA256SUMS.txt`와 검증 후 생성된 `evidence/sha256sums-check.txt`를 제외한 30항목). 상위 `SHA256SUMS.txt`는 34항목 = 제어 2파일 + 원본 32파일, 자기 제외·비순환입니다. 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모(git parent)는 **`5a5cfe71c056d1726b9c9f23351c74a60e9a9245`**(현재 `main` HEAD = `D-03 P2-R14` 게시 커밋, `parent_commit`)입니다. 이번 커밋은 새 폴더 `iaas-c1-remediation-r2-2-pilot-024/`만 추가하고 기존 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Round 4가 지적한 **신규 4건 `C1R21-N01~N04` (Critical 1 · High 2 · Medium 1)** 을 하나의 R2.2 제한적 통합 정정본으로 정리했습니다. Round 4 §17.3이 요청한 대로 **R2 원본 78파일과 R2.1 산출물 31파일을 반복 제출하지 않고**, 4건과 직접 관련된 계약 4종(`contracts/`)·누적 패치 3종(`patches/`)·픽스처 5종(`fixtures/`)·상태 진실표/R4-CE 결과(`evidence/`)·통합 검사기(`verify_r2_2_integrated.py`)·차이표만 제출합니다. 변경점과 직접 관련된 반례(`R4-CE-01~12`)만 독립 검토해 주세요.
2. **기존 종결 항목은 재개하지 않습니다**: R2.1에서 `CLOSED`로 판정된 `C1R2-N02`, `C1R2-N04`, `C1R2-N06`, 이전 `CLOSED` 항목(`C1R1-N02`·`N04`·`N05`·`N06`·`N08`·`N09`, `C1D-N01`·`N04`·`N09`·`N12`·`N14`·`N15`·`N16`·`N17`·`N18`), 그리고 `BRIDGE-01 R8.1`·`READINESS-01`·`EL-R1`은 재개가 필요 없습니다. R2.1에서 `PARTIAL`로 남은 `C1R2-N01`·`C1R2-N03`·`C1R2-N05`는 이번 신규 4건(`C1R21-N01`·`N03`과 직접 연결)과 직접 관련된 부분만 다루었습니다. Round 4 §17.2의 **변경 금지·유지 사항** — GO 3판정(`CANDIDATE_PRESTART_ALLOWED`·`GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`) 분리, 후보 1 dispatch 단일화(S09 단일 지점·S10 재평가 금지), GO 사후 8불변조건, 명시적 자격 범위 그룹, S06 소비 → S07 A1 → S08 VM-2 재검증 원칙, 승인 재사용 금지, 미확인 상태 자동 재개 금지, HK 통제 저장소의 기계 쓰기 금지 — 은 **변경하지 않았습니다**(검사 `F-04`~`F-06`).
3. R2.2의 핵심 정정을 중점 확인해 주세요:
   - **`C1R21-N01` (Critical) — 시작 승인(`START_AUTHORIZED`)과 실제 시작 이력(`EFFECT`)의 분리**: `START_AUTHORIZED`(HK가 해당 `(run_id, run_attempt)` 시도를 허용) / `FIRST_ENTRY_CONFIRMED`(독립 최초성 증명) / `EFFECT_EXPECTED`(효과 기록이 존재해야 하는 경계 통과) / `EFFECT_CONFIRMED`(효과 확인) / `ENTRY_OR_EFFECT_UNCERTAIN`(구별 불능 → BLOCKED) 상태를 분리. HSA 확장(`hsa_record_r2_2`): `bound_run_identity{run_id, run_attempt}`(비교 단위를 쌍으로 고정)·`start_authorization_seq`(대상별 1부터 단조)·`prestart_common_repo_ref_snapshot`(dispatch 시점의 세 ref head + `crr_absent_for_approval`/`a1_absent_for_execution` 또는 `eol_absent_for_execution`/`dispatch_record_absent_for_execution`), HK 통제 저장소 `iaas-approvals` 전용·기계 쓰기 금지 유지. 최초 진입 증명 **FEP-01~06**(신원·문맥 일치 / HK 시작 승인 레지스트리 단일 seq=1 승인·해소 승인 없음 / prestart 스냅샷 ancestry 정상 + 부재 플래그 참 / 효과 기록 부재 / 후속 독립 앵커·해소 기록 부재 / 비교 단위 `(run_id, run_attempt)` 쌍) **모두 참일 때만** `FIRST_ENTRY_CONFIRMED`. 상태 평가 규칙(`state_evaluation_rules`, priority 순): `DER-07_R2_2` → `DER-06_R2_2` → `DER-10_R2_2`/`DER-04_R2_2`(신원 쌍 불일치) → `DER-05_R2_2`(스냅샷 회귀) → `DER-11_R2_2`/`DER-12_R2_2`(효과 확인 재소비·재진입) → `DER-02_R2_2`(IN_DOUBT) → `DER-01_R2_2`/`DER-03_R2_2`(**HSA 존재 ∧ NOT 최초 진입 ∧ 효과 부재 ∧ 과거 시도 증거 존재**일 때만 차단) → `DER-08_R2_2`/`DER-09_R2_2`(최초 진입이고 효과 부재일 때만 PROCEED, `EFFECT_EXPECTED=false`) → `DER-13_R2_2`(최초성 미확정 → `ENTRY_OR_EFFECT_UNCERTAIN` BLOCKED) → `DER-14_R2_2`(fail-closed). 부정 단축 금지 FS-01~05(allowed=false). 자격 논리곱 편입: `CONSUMPTION_ELIGIBLE` + `CONSUMPTION_FIRST_ENTRY_CONFIRMED`, `DISPATCH_ELIGIBLE` + `PHASE2_FIRST_ENTRY_CONFIRMED`(`PATCH-R2-2-02`), S04·S08 entry gate에 최초 진입 확인 고정(`PATCH-R2-2-03`).
   - **`C1R21-N02` (High) — A2 사유별 완전 payload와 재열람 구분**: A2 공통 필수의 `hash_chain_from_a1_head_ok: true`를 **조건부**로 변경(A1 존재 시 true 필수, **A1 이전 `RECOVERY_RESOLUTION`은 적용 제외** `A1_CHAIN_CHECK_APPLICABILITY=NOT_APPLICABLE_BEFORE_A1` — null 또는 생략, true는 `ANCHOR_PAYLOAD_CONTRADICTION`; 대체 신뢰 근거 `previous_trusted_anchor_basis`·`resolution_of`·`resolution_target_ref`·`hk_resolution_decision_ref`·`ownership_epoch_after` 필수). `FIRST_DISPATCH_FIXED`: `dispatch_record_sha256`·`dispatch_record_path`·`completed_candidates=0`·`latest_candidate_receipts=[]` 허용(후보 영수증 요구 없음). `CANDIDATE_PROGRESS`: `subject_candidate_order(1..3)` + 해당 후보 receipt. `PRE_FINAL_ACCEPTANCE`: 종결 범위 receipt 전부 + `execution_state_snapshot`. 순번 검증(`seq_check`)과 payload 검증(`payload_check`)을 **별도 결과**로 표시. 재열람 vs 신규 발급: 같은 `(ledger_instance_id, anchor_seq)`·같은 `payload_sha256`·같은 `anchor_commit_oid` = `REOBSERVATION_OF_EXISTING_ANCHOR`(허용, 신규 발급 아님, 순번 소비 0·정원 영향 0), 다른 payload → `ANCHOR_CONFLICT`, 같은 payload·다른 commit → `ANCHOR_REISSUE_CONFLICT`; 발급 순서 목록과 관측 목록 분리.
   - **`C1R21-N03` (High) — S04-G1↔소비 자격 평가 순서 정합화 + S08 entry gate 고정**: S04 적용 순서 9단계(`PATCH-R2-2-03` `/stages/3`) — `… FIRST_ENTRY_GATE_P1 → 실행 신원 확인(OIDC (run_id, run_attempt) == HSA-P1.bound_run_identity) → S04-G1a(실제 자격 발급 확인·ES04-01~05 검증) → S04-G1b(POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED 생산) → CONSUMPTION_ELIGIBLE 평가 → (S05에서만 CRR 생성)`. 순서 사슬 `credential_issued < effective_permission_evidence_produced < effective_permission_verified < consumption_eligibility_evaluated < crr_created`; 역전은 검사기 FAIL(`APPLIED_ORDER_INVERSION_FAIL`). 실제 자격이 발급됐어도 ES04-01~05가 완전하지 않으면 `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED=false`, `CONSUMPTION_ELIGIBLE=false`, `CRR_CREATED=false`, `APPROVAL_CONSUMED=false`(사유 `S04_G1_EVIDENCE_INCOMPLETE`). **S08 entry gate 고정**(`PATCH-R2-2-03` `/stages/7`, R2.1 변경 포인터 누락분): `A1 존재`·`HK workflow_dispatch 1회 (Phase-2)`·`HK_PHASE2_START_AUTHORIZATION_MATCHES`·`COMMON_REPO_INDEPENDENT_FRESHNESS_CONFIRMED`·`PHASE2_FIRST_ENTRY_GATE` + actions `PHASE2_FIRST_ENTRY_GATE 평가`·RV-30·`DISPATCH_ELIGIBLE 평가(S08 종료 시 재확인)`. VM-1 구조 검증과 VM-2 실제 후보 격리 관측(RV-19/20·CG-12) 구분 유지(`vm1_observes_candidate_isolation=false`).
   - **`C1R21-N04` (Medium) — 상태 기반 검사기 강화**: `verify_r2_2_integrated.py`가 `STATIC_STRUCTURE_CHECKS`와 `NORMAL_FIRST_ENTRY_REACHABLE`/`NORMAL_FIRST_DISPATCH_REACHABLE`를 **별도 산출**하고, gate는 `구조 PASS ∧ 정상 경로 도달 가능 ∧ R4-CE 전건 통과`일 때만 PASS. R2.1 모델에서 `STATIC_STRUCTURE_CHECKS=PASS`·`NORMAL_FIRST_ENTRY_REACHABLE=false`·`gate=FAIL` 동시 성립을 음성 대조로 재현(`E-01`), R2.2 모델은 둘 다 참(`E-02`). 상태 평가기는 계약의 `state_evaluation_rules`·사유별 payload 제약·적용 뷰 원소를 **데이터로 읽어** 계산(하드코딩 결과 없음; 규칙 변조 민감도 `E-03`). S08 필수 원소(entry gate 토큰 3 + 리터럴 2 + actions 토큰 3) 누락 검출 — 각각 제거한 변조 4종 전부 FAIL(`D-09`, `R4-CE-10`). 상태 진실표 `evidence/entry-state-truth-table.json` S04 12행 + S08 12행 = 24행, 24/24 일치. R2.1 회귀: `verify_r2_1_integrated.py`를 R2.1 산출물 임시 사본에서 재실행 → **48/48 PASS, 음성 대조 9/9, gate PASS**(`F-01`, `evidence/r2-1-regression-run.json`), 기존 반례 15건 표·참조 검사 ID 전건 PASS(`F-02`), R2.1 산출물 무변경(`F-03`).
4. **누적 적용 순서(명시)**: ① `PILOT-022` 부모 원본(R2 원본 78파일, 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03` — 무변경 참조) → ② `PILOT-023` 유효 정정(R2.1 `PATCH-01~07` 적용 뷰, 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8` — 무변경 베이스) → ③ **R2.2 추가 정정(`PILOT-024` 게시): `PATCH-R2-2-01~03`을 ②의 적용 뷰 사본 위에 누적 적용(완전 교체 아님)** → ④ 최종 유효 적용 뷰(`cumulative_applied_view`). `PATCH-R2-2-01`(베이스 `PATCH-03` 뷰 `59c05e0a95f264a7…` → `d53c94d01fd9a0f2…`, 22,641 B) · `PATCH-R2-2-02`(베이스 `PATCH-04` 뷰 `9ce4eb1ff45ecb17…` → `567f317d8b3a1516…`, 23,167 B) · `PATCH-R2-2-03`(베이스 `PATCH-06` 뷰 `ef6017b7fe54e242…` → `1ec521216f8461fa…`, 32,675 B). R2.2 계약 4종이 대응 R2.1 계약의 해당 절을 supersede합니다(sha256 핀 일치 `A-10`). 변경 대상이 아닌 R2.1 계약(go-release·credential-scope-group·s08-timing·measurement-phase-mapping)과 R2.1 `PATCH-01/02/05/07/08/09/10`은 그대로 유효합니다.
5. R2.2가 각 신규 결함의 종결 조건을 실제로 충족하는지, 트랙 간 정합성, 공통 회귀·앵커·자격 순서 계약과 적용 뷰의 정합성, 설계에 숨은 전제·신규 결함·회귀 위험이 없는지 **원문 문서·수치·해시 핀 기준으로** 독립 검토해 주세요. 각 결함 `C1R21-N01~C1R21-N04`는 `CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED` 중 하나로, 추가 자료 요청 `R2.2-MR-01~R2.2-MR-04` 각각은 `ACCEPTED`/`PARTIAL`/`MISSING` 중 하나로 판정해 주세요.
6. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 5`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_disposition_review`(`C1R21-N01~N04` 4키), `r2_2_mr_review`(`R2.2-MR-01~04` 4키), `decision_gate_review`(DG-1~DG-6), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
7. **GitHub 본문 접근 차단 시**: 이 문서나 하위 폴더 문서를 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 35파일 전체(원본 32파일 + 제어 3파일)를 별도 원문 묶음으로 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요. R2.1 산출물 31파일은 부모 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`의 `iaas-c1-remediation-r2-1-pilot-023/`에서, R2 원본 78파일은 손자 부모 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`의 `iaas-c1-remediation-r2-pilot-022/`에서 같은 방식으로 읽을 수 있습니다.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격, 조직·저장소 설정 변경, 신규 자격 발급은 요청 범위가 아닙니다. 이 설계 패키지는 **승인 기록·환경 지정서·실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 HK가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-2-pilot-024/00-CASE-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-2-pilot-024/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (상위 체크섬, 34항목 = 제어 2 + 원본 32, 자기 제외·비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-2-pilot-024/SHA256SUMS.txt` |

### 1.2 `r2-2-entry-evidence-correction/` — R2.2 제한적 통합 정정 원본 32파일 (475,631 B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-2-pilot-024/r2-2-entry-evidence-correction/<경로>`

| 파일 (`r2-2-entry-evidence-correction/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-R2-2-CHANGELOG.md` | 22,985 | `a165a57f1f161a8c150d0b93bb49fc70196d6c735e6c8d9116cb268e52dfcf75` | R2.2 변경 정본(지적 매핑·정정 요점·적용 순서·산출물·검증 결과·DG-1~DG-6·투명 고지·Pilot-024 게시 참조) |
| `01-FINDINGS-CLOSURE-MATRIX.json` | 11,347 | `30612547716b6b22e992544f5138e2b3fe27947eb78389ea45356450a694b64a` | C1R21-N01~N04 폐쇄 매트릭스(변경 파일·패치·검사·R4-CE·잔여 한계·R2.1 CLOSED 보존) |
| `02-DIFF-SUMMARY-R2-2.md` | 7,622 | `e109372965670129c7d6e0988d06b765007d5414da5da3930a83d599dc757a1c` | R2.1 적용 뷰 대비 R2.2 변경 차이표(패치별 포인터·적용 뷰 sha256/바이트) |
| `03-R4-COUNTEREXAMPLES-R2-2.md` | 8,546 | `041eb3b69ba5d4b0fb82548df112e683771fddec6daf97690dee830c95766966` | R4-CE-01~12 상태 기반 결과 표(정상 모델 수락·결함 모델 거부·부작용·재사용·자동재개) |
| `SHA256SUMS.txt` | 3,114 | `1e48a6879b3f4c4d011b6ae9b5ffbae74e2925d2c41213a5bb153f5a8554df5b` | R2.2 원본 체크섬 목록 (자기 제외 30항목, 30/30 OK; evidence/sha256sums-check.txt 제외; 원본 그대로) |
| `contracts/c1-r2-2-anchor-a2-reason-payload-contract.json` | 14,655 | `3285c70bb2d32cbbc95d012c5ec5b690356915dad8bb5751891c06ad8cfe5268` | R2.2 정본 계약 N02 — A2 사유별 완전 payload·A1 조건부 체크(NOT_APPLICABLE_BEFORE_A1)·대체 근거·재열람 vs 신규 발급·seq_check/payload_check 분리 |
| `contracts/c1-r2-2-contract-index.json` | 10,154 | `3ecad48b28365abeb5c44c313e04d0f7f78cb2ee935376a5ae29d12f4c2e1707` | R2.2 계약·패치·픽스처·보고 색인 (sha256/bytes, 지적 매핑, R2.2-MR-01~04 매핑, 적용 순서) |
| `contracts/c1-r2-2-credential-lifecycle-and-single-execution-sequence-order-contract.json` | 8,442 | `2cbb4987b0160d0ab2479e2edc1dbc59b7bae507892101fe56de0bf5de68e805` | R2.2 정본 계약 N03 — S04 9단계 순서·strict 순서 사슬·ES04 미생산 결과 규칙·S08 entry gate·DISPATCH_ELIGIBLE 종료 재확인 |
| `contracts/c1-r2-2-first-entry-and-ledger-rollback-contract.json` | 29,085 | `848c5a8261585ecdf407dddae5367370cf166617d491f37a73c15795244ca021` | R2.2 정본 계약 N01 — START_AUTHORIZED/EFFECT 분리·FEP-01~06 최초 진입 증명·DER-01_R2_2~14_R2_2 상태 평가 규칙·HSA 확장·금지 단축 FS-01~05 |
| `contracts/c1-r2-2-state-verifier-contract.json` | 7,065 | `3a1cba7c10bf8a780fcf270db40d7943e016e7e192810e5d825872e325571627` | R2.2 정본 계약 N04 — 상태 기반 검사기 요구 의미(정적 구조·도달 가능성 분리)·S08 필수 원소·R4-CE-01~12 커버리지 |
| `evidence/applied-views-r2-2.json` | 6,088 | `37790436fbed1e8c599e87f375e1a0e178bc2a9b6eb57983368b60f3dc5eff78` | R2.1 적용 뷰 7종·R2.2 누적 적용 뷰 3종 해시·바이트 기록 (재계산 대조) |
| `evidence/entry-state-inputs-r4-ce.json` | 22,319 | `91ef51a5c0c14a599a3aeb222a9fd32877da01dfb8e51132582c978dc063a62a` | R4-CE-01~12 입력 상태·fixture 참조 (R2.2-MR-01) |
| `evidence/entry-state-truth-table.json` | 10,150 | `427707b2b66acb72be04d033f3e3641241d6b1eabbe29f3579e4580a5759e346` | S04/S08 entry 상태 진실표 S04 12행 + S08 12행 = 24행(계약 규칙 계산, 24/24 일치) |
| `evidence/preservation-905-recheck.json` | 278 | `d61267ed0405dcb80a94c23a98b4dd0f56c242fef7a58a1b838a23d4d4f021f2` | 905 보존 기준선 재해시 결과 (905엔트리/44,750,230 B, changed 0·missing 0·added 0 = 0/0/0) |
| `evidence/r2-1-baseline-pin.json` | 5,104 | `acfdd0647e70bad1509f71182bdb6d8b9da3536a4e26c506b910c1ed0bb8eca3` | R2.1 산출물 31파일 핀(무변경 대조 기준) |
| `evidence/r2-1-regression-run.json` | 858 | `b77fd030af64a9232b4bd7eec56e014df7530fc289b839a126dbdc07e7050cb3` | R2.1 검사기 재실행 결과 요약(48/48 PASS·음성 대조 9/9·gate PASS, R2.1 원본 무수정) |
| `evidence/r4-ce-01-12-state-evaluation.json` | 60,723 | `ab28acbf919552b3134e8172062572727082ded971ce826c369d0b6a32968b87` | R4-CE-01~12 상태 계산 결과(정상 모델 수락 12/12·결함 모델 거부 12/12·부작용 0·재사용/자동 재개 상태) |
| `evidence/r4-ce-run.log` | 1,563 | `57cad0efca4b5dc34fde0c4956cbd2d8e216faee53d1852681aa1615379d6c46` | R4-CE-01~12 단독 실행 로그 (SUMMARY total=12 match=12 all_pass=True) |
| `evidence/sha256sums-check.txt` | 1,254 | `71d27d1d3c89d82e3ba8166d996965d43392b813381602a27b4ed26c9ee034fc` | R2.2 SHA256SUMS 검증 출력 (30/30 OK; 체크섬 대상 제외) |
| `evidence/verification-result.json` | 52,493 | `07aaec544587b5a98b86de0583eb62094cd3bd4bbb1aaececbc1da65f4df0720` | 통합 검사기 실행 결과 — 53검사 53 PASS·양성 44·음성 대조 9/9·도달 가능성 분리·진실표 24/24·R4-CE 12/12 |
| `evidence/verification-run.log` | 7,840 | `94bc704e83b44e701e041af6cf0901b592c34662be50286f7cb31c79c2b084a8` | 통합 검사기 실행 로그 (53/53 PASS, gate=PASS) |
| `fixtures/fixture-anchor-reobservation.json` | 2,679 | `e158d749d77bbb36a8ded47a94279c5e4a86406029c5096abc261827687129f0` | R4-CE-11 재열람/충돌 픽스처 (동일 seq·payload·commit 재열람, 다른 payload/commit 충돌) |
| `fixtures/fixture-candidate-progress.json` | 2,703 | `3f19adf9c86dbc7aea40ea5f1392018abb3388700470b6671a0fc3c0f3ef41ea` | CANDIDATE_PROGRESS 정상/결함 픽스처 (subject_candidate_order·receipt) |
| `fixtures/fixture-first-dispatch-zero-receipts.json` | 4,012 | `fcd177b593457bf85db83b89a228ce7df4f2629ad84554c97a8b508451b564f8` | R4-CE-04 픽스처 — 영수증 0 최초 dispatch(FIRST_DISPATCH_FIXED) 정상/결함 변형 |
| `fixtures/fixture-pre-final-acceptance.json` | 3,154 | `df03656aa765d7266e0df895b2a026ae83c47804fc38036681838ff50e395c0c` | PRE_FINAL_ACCEPTANCE 정상/결함 픽스처 (종결 범위 receipt·execution_state_snapshot) |
| `fixtures/fixture-recovery-resolution-pre-a1.json` | 4,596 | `590331fa424a3cc4c93adba03350401ce0dd9be0fe88c7d286308d82a236d47c` | R4-CE-03 픽스처 — A1 이전 RECOVERY_RESOLUTION A2 정상/결함 변형 |
| `patches/PATCH-INDEX.md` | 2,712 | `be4b19c223b43770eda2b29876ee0720b90e06b1b2eaa360c3f3ea0b6f305085` | R2.2 누적 패치 3종 색인 (베이스 R2.1 패치·대상 원본·핵심 delta·적용 뷰 앞 16자·op 형식) |
| `patches/PATCH-R2-2-01.json` | 8,046 | `8d169ab507efb2c4dbd68189c9d5998ace58d8af3322ff284afe61c6f90ba3ec` | 패치 N02 — anchor cadence 계약 누적 패치(베이스 R2.1 PATCH-03 뷰 59c05e0a… → 적용 뷰 d53c94d0… 22,641 B) |
| `patches/PATCH-R2-2-02.json` | 16,844 | `1c0eabf6e3a8df790d945f35b5ade22a0dd2149606619e3255f94a178234b161` | 패치 N01·N03 — eligibility separation 계약 누적 패치(베이스 R2.1 PATCH-04 뷰 9ce4eb1f… → 적용 뷰 567f317d… 23,167 B) |
| `patches/PATCH-R2-2-03.json` | 9,615 | `3b6762842b5aef14eca49b0167d8105be86d6f69c2036e34985518a9771fdf11` | 패치 N01·N03·N04 — single execution sequence 누적 패치(베이스 R2.1 PATCH-06 뷰 ef6017b7… → 적용 뷰 1ec52121… 32,675 B) |
| `run_r4_ce_state_evaluation.py` | 2,076 | `e7fda3f20c03d5cf01522f76e1b5ddc5c723b6f0c4e249d36161eb7ad54a2162` | R4-CE-01~12 상태 평가 단독 실행 스크립트 (검사기 상태 평가 함수 재사용, 다른 출력 경로 지원) |
| `verify_r2_2_integrated.py` | 127,509 | `0c19055f354752adda7a351e99d712572c94b03c75d1d7990cd489ef1bfaff11` | 3트랙 통합 교차 정합성·상태 기반 검사기 (53검사, 양성 44·음성 대조 9, 도달 가능성 분리, 상태 진실표, R4-CE, R2.1 회귀) |
| **합계 32파일** | **475,631** | — | 원본 `sha256sum -c` 30/30 OK(자기 제외) |

### 1.3 참조 커밋의 R2.1 산출물 31파일 · R2 원본 78파일 (이 게시물에 재게시하지 않음)

- **R2.1 유효 정정(부모 커밋 `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`, `iaas-c1-remediation-r2-1-pilot-023/r2-1-integrated-correction/` 31파일 / 397,297 B)** — R2.2 패치의 베이스인 R2.1 `PATCH-01~07` 적용 뷰와 R2.1 계약 7종·검사기·반례 15건이 여기에 있습니다. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/dd2727a04ec8ebb019f2fa4669d8a769edbb12c8/iaas-c1-remediation-r2-1-pilot-023/r2-1-integrated-correction/<경로>` (`SHA256SUMS.txt` 29/29 OK, 핀 `evidence/r2-1-baseline-pin.json` 31/31 일치)
- **R2 원본(손자 부모 커밋 `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`, `iaas-c1-remediation-r2-pilot-022/`)** — R2-A `r2-a-sequence-ledger/` 24파일 / 887,495 B · R2-B `r2-b-auth-binding/` 22파일 / 910,981 B · R2-C `r2-c-manifest-prea/` 32파일 / 1,762,341 B = **78파일 / 3,560,817 B**, 재해시 78/78 무변경. raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/c90dbcafc27fb422e255cb0178a4c62b76d1ba03/iaas-c1-remediation-r2-pilot-022/<경로>`

### 1.4 먼저 읽을 순서 (권장)

1. `r2-2-entry-evidence-correction/00-R2-2-CHANGELOG.md` — R2.2 변경 정본(§1 지적 집계·§2 N01~N04 정정 요점·§3 적용 순서·§4 산출물·§5 검증 결과·§6 DG-1~DG-6·§7 투명 고지·§8 Pilot-024 게시 참조)
2. `r2-2-entry-evidence-correction/contracts/` 정본 계약 4종(SSOT) — `c1-r2-2-first-entry-and-ledger-rollback-contract.json`(N01) · `c1-r2-2-anchor-a2-reason-payload-contract.json`(N02) · `c1-r2-2-credential-lifecycle-and-single-execution-sequence-order-contract.json`(N03) · `c1-r2-2-state-verifier-contract.json`(N04) + `c1-r2-2-contract-index.json`
3. `r2-2-entry-evidence-correction/patches/` — `PATCH-R2-2-01~03`(JSON, 누적 적용·`expected_old_canonical_sha256` 고정·적용 전후 뷰 해시), `PATCH-INDEX.md`
4. `r2-2-entry-evidence-correction/fixtures/` — N02 사유별 픽스처 5종(`fixture-recovery-resolution-pre-a1.json`, `fixture-first-dispatch-zero-receipts.json`, `fixture-candidate-progress.json`, `fixture-pre-final-acceptance.json`, `fixture-anchor-reobservation.json`)
5. `r2-2-entry-evidence-correction/03-R4-COUNTEREXAMPLES-R2-2.md` — `R4-CE-01~12` 상태 기반 결과 표(Astra Round 4 §14 요구 12건)
6. `r2-2-entry-evidence-correction/01-FINDINGS-CLOSURE-MATRIX.json` — `C1R21-N01~N04` 폐쇄 매트릭스·R2.1 CLOSED 보존·R4-CE 매핑
7. `r2-2-entry-evidence-correction/02-DIFF-SUMMARY-R2-2.md` — R2.1 적용 뷰 대비 차이표(패치별 포인터·해시)
8. `r2-2-entry-evidence-correction/verify_r2_2_integrated.py` · `run_r4_ce_state_evaluation.py` · `evidence/verification-result.json` · `evidence/verification-run.log` · `evidence/r4-ce-run.log` — 통합 검사기와 실행 결과(53/53, 음성 대조 9/9)
9. `r2-2-entry-evidence-correction/evidence/entry-state-truth-table.json` · `entry-state-inputs-r4-ce.json` · `r4-ce-01-12-state-evaluation.json` · `applied-views-r2-2.json` · `r2-1-baseline-pin.json` · `r2-1-regression-run.json` · `preservation-905-recheck.json` · `sha256sums-check.txt`

## 2. R2.2 보완 요약 — `C1R21-N01~N04` (4/4) 1:1 매핑

### 2.1 `C1R21-N01~N04` 1:1 요약 (상세는 `00-R2-2-CHANGELOG.md`·정본 계약)

| ID | 최종 심각도 | 결함(원문 요약) | R2.2 정정 | 정본 계약·패치·반례 | 검사 |
|---|---|---|---|---|---|
| `C1R21-N01` | **Critical** | HSA 시작 승인 존재와 실제 시작 이력(CRR/EOL)을 동일 취급해 정상 최초 S04·S08/S09 진입이 공통 저장소 회귀로 차단(DER-01/03) | `START_AUTHORIZED`/`FIRST_ENTRY_CONFIRMED`/`EFFECT_EXPECTED`/`EFFECT_CONFIRMED`/`ENTRY_OR_EFFECT_UNCERTAIN` 분리, FEP-01~06 최초 진입 증명, HSA 확장(`bound_run_identity`·`start_authorization_seq`·`prestart_common_repo_ref_snapshot`), `DER-01_R2_2`~`DER-14_R2_2` 우선순위 규칙(과거 시도 증거 존재일 때만 차단·최초 진입+효과 부재만 PROCEED), 신원 비교 단위 `(run_id, run_attempt)` 쌍, 자격 논리곱에 최초 진입 확인 원소 편입, 부정 단축 금지 FS-01~05 | `contracts/c1-r2-2-first-entry-and-ledger-rollback-contract.json` · `PATCH-R2-2-02` · `PATCH-R2-2-03` · `R4-CE-01·02·06·07·08·09` | `B-01~B-10` |
| `C1R21-N02` | **High** | 복구 선행 A2(A1 이전)와 최초 dispatch A2(영수증 0)의 공통 필수 증거 모순(무조건 `hash_chain_from_a1_head_ok=true`·후보 영수증 요구) | A2 사유별 완전 payload — A1 조건부 체크(`NOT_APPLICABLE_BEFORE_A1`, true는 `ANCHOR_PAYLOAD_CONTRADICTION`·대체 근거 5필드), `FIRST_DISPATCH_FIXED` 영수증 0 허용·`CANDIDATE_PROGRESS`·`PRE_FINAL_ACCEPTANCE`·`RECOVERY_RESOLUTION`, `seq_check`/`payload_check` 분리, 재열람(`REOBSERVATION_OF_EXISTING_ANCHOR`) vs 신규 발급(`ANCHOR_CONFLICT`·`ANCHOR_REISSUE_CONFLICT`), 발급/관측 목록 분리 | `contracts/c1-r2-2-anchor-a2-reason-payload-contract.json` · `PATCH-R2-2-01` · `fixtures/*` · `R4-CE-03·04·11` | `C-01~C-10` |
| `C1R21-N03` | **High** | S04-G1 실제 검증 결과(ES04) 생산 순서와 소비 자격 평가 순서 불일치 + S08 entry gate 포인터 누락 | S04 9단계 재고정(`… FIRST_ENTRY_GATE_P1 → 실행 신원 확인 → S04-G1a(발급 확인·ES04-01~05 검증) → S04-G1b(POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED 생산) → CONSUMPTION_ELIGIBLE 평가 → S05에서만 CRR`), strict 순서 사슬·역전 FAIL(`APPLIED_ORDER_INVERSION_FAIL`), ES04 미생산 시 `S04_G1_EVIDENCE_INCOMPLETE`·소비/CRR/승인소비 전부 false, S08 entry gate 고정(3원소 추가·actions·RV-30·종료 시 `DISPATCH_ELIGIBLE` 재확인), VM-1/VM-2 구분 유지 | `contracts/c1-r2-2-credential-lifecycle-and-single-execution-sequence-order-contract.json` · `PATCH-R2-2-02` · `PATCH-R2-2-03` · `R4-CE-05·10·12` | `D-01~D-11` |
| `C1R21-N04` | **Medium** | 구조 검사 통과와 정상 상태 충족 가능성(reachability/satisfiability) 미구분, S08 필수 원소 누락 미검출 | `verify_r2_2_integrated.py`가 `STATIC_STRUCTURE_CHECKS`와 `NORMAL_FIRST_ENTRY/DISPATCH_REACHABLE` 분리 산출·gate 규칙, 상태 평가기가 계약 규칙 데이터를 읽어 계산(하드코딩 0), S08 필수 원소 8종 검사·제거 변조 4종 FAIL, 진실표 24행(24/24), R2.1 회귀 48/48·음성 9/9·반례 15건 | `contracts/c1-r2-2-state-verifier-contract.json` · `verify_r2_2_integrated.py` · `run_r4_ce_state_evaluation.py` · `R4-CE-10` | `E-01~E-06`, `D-08·D-09` |

### 2.2 추가 자료 요청 `R2.2-MR-01~04` 대응 (Astra Round 4 §17.1)

| 요청 ID | 요청 자료 | R2.2 산출물 | 상태 |
|---|---|---|---|
| R2.2-MR-01 | 최초 진입과 회귀 판정 계약 (정상 최초 진입 허용·과거 회귀 재진입 차단) | `contracts/c1-r2-2-first-entry-and-ledger-rollback-contract.json`(5상태·FEP-01~06·`state_evaluation_rules`·HSA 확장·FS-01~05) · `PATCH-R2-2-03` · `evidence/entry-state-truth-table.json`(24행) · `evidence/entry-state-inputs-r4-ce.json` | 포함 |
| R2.2-MR-02 | A2 사유별 완전 payload (A1 이전 복구·영수증 이전 고정점 모두 유효) | `contracts/c1-r2-2-anchor-a2-reason-payload-contract.json` · `PATCH-R2-2-01` · `fixtures/fixture-recovery-resolution-pre-a1.json` · `fixture-first-dispatch-zero-receipts.json` · `fixture-candidate-progress.json` · `fixture-pre-final-acceptance.json` · `fixture-anchor-reobservation.json` | 포함 |
| R2.2-MR-03 | 단일 적용 실행 시퀀스 (실제 자격 검증 선행·S08 entry gate 정합) | `contracts/c1-r2-2-credential-lifecycle-and-single-execution-sequence-order-contract.json` · `PATCH-R2-2-02` · `PATCH-R2-2-03` · `evidence/applied-views-r2-2.json` · `02-DIFF-SUMMARY-R2-2.md` | 포함 |
| R2.2-MR-04 | 상태 기반 통합 검사 (기존 회귀 방지 + `R4-CE-01~12` 계산 결과) | `verify_r2_2_integrated.py` · `evidence/verification-result.json` · `evidence/verification-run.log` · `evidence/entry-state-truth-table.json` · `evidence/r4-ce-01-12-state-evaluation.json` · `evidence/r4-ce-run.log` · `03-R4-COUNTEREXAMPLES-R2-2.md` · `SHA256SUMS.txt` | 포함 |

### 2.3 누적 적용 순서와 적용 뷰 해시

| R2.2 패치 | 베이스(R2.1 패치·적용 뷰) | 대상 R2 원본 | 지적 | R2.2 적용 뷰 sha256 | R2.2 뷰 B |
|---|---|---|---|---:|---:|
| `PATCH-R2-2-01` | `PATCH-03` · `59c05e0a95f264a7…` | `c1-r2a-anchor-cadence-contract.json` | `C1R21-N02` | `d53c94d01fd9a0f2d981844bef115a0137c9136def7440159b5513d0bf742f49` | 22,641 |
| `PATCH-R2-2-02` | `PATCH-04` · `9ce4eb1ff45ecb17…` | `c1-r2a-eligibility-separation-contract.json` | `C1R21-N01`, `C1R21-N03` | `567f317d8b3a1516ef26cd2feb63458529fd9212cd6164e95fa6fc97800a09f7` | 23,167 |
| `PATCH-R2-2-03` | `PATCH-06` · `ef6017b7fe54e242…` | `c1-r2a-single-execution-sequence.json` | `C1R21-N01`, `C1R21-N03`, `C1R21-N04` | `1ec521216f8461fab057ee6c4ada9e21f998b2744f03e27941d5a3bf9e0d0206` | 32,675 |

- R2.1 적용 뷰 7종(`PATCH-01~07`)도 매 실행 재계산 대조 결과 전건 일치합니다(`evidence/applied-views-r2-2.json`).
- R2.2 계약 4종의 `supersedes.r2_1_contract.sha256`은 실제 R2.1 계약 파일 해시와 일치합니다(`A-10`).

### 2.4 R2.1에서 유지되는 것 (변경 0 — Round 4 §17.2)

- GO 3판정 분리(`CANDIDATE_PRESTART_ALLOWED`·`GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`)와 `GO_INVARIANTS_VERIFIED` 사후 조건화 (`F-04`)
- 후보 1 dispatch 단일화(S09 단일 지점·S10 후보 1 Running부터·재평가 금지) (`F-05`)
- 자격 범위 그룹 4종·HK Reader 2저장소 읽기 구조, S08 시점 통일(`PATCH-01/02/09`), `#27`(`NOT_RUN` 유지) (`F-06`)
- R2.1 `CLOSED` 항목(`C1R2-N02`·`N04`·`N06`) 및 R2.1 원본 31파일·반례 15건 (`F-02`·`F-03`·`F-06`)

## 3. R2.2 검증 결과 요약 (작성자 로컬 읽기 전용, 외부 변경 0회)

- **원본 체크섬**: `r2-2-entry-evidence-correction/` **32파일 / 475,631 B** 전부 원본 바이트와 동일. 원본 `SHA256SUMS.txt` 자기 제외 **30/30 OK**(제외 규칙: 전체 32파일 − `SHA256SUMS.txt` − 검증 후 생성되는 `evidence/sha256sums-check.txt` = 30); 상위 `SHA256SUMS.txt` **34항목**(제어 2 + 원본 32) 자기 제외, `sha256sum -c` **34/34 OK**.
- **통합 검사기 `verify_r2_2_integrated.py`**: **총 53검사 — 53 PASS / 0 FAIL, 양성 44 · 음성 대조 9/9 검출, gate = PASS**(`evidence/verification-result.json`, 로그 `evidence/verification-run.log`). 그룹별: `A_INPUT_INTEGRITY` 10(R2 원본 78파일 재해시 무변경·R2.1 31파일 핀 일치·R2.1/R2.2 적용 뷰 재계산 일치·905 보존 0/0/0·경계 플래그·민감정보 `PASS_0_HITS`·색인·supersedes 핀) · `B_N01_FIRST_ENTRY` 10(음성 1) · `C_N02_ANCHOR_A2` 10(음성 2) · `D_N03_ORDER_AND_S08` 11(음성 4) · `E_N04_VERIFIER_STRENGTH` 6(음성 1) · `F_R2_1_REGRESSION` 6.
- **도달 가능성(분리 산출)**: `STATIC_STRUCTURE_CHECKS=PASS` · `NORMAL_FIRST_ENTRY_REACHABLE=true` · `NORMAL_FIRST_DISPATCH_REACHABLE=true` · `NORMAL_PATH_REACHABLE=true` · `R4_CE_ALL_PASS=true` → gate PASS.
- **`R4-CE-01~12` 상태 기반 결과**: 정상 모델 수락 **12/12**, 결함 모델 거부 **12/12**, 일치 **12/12**, 부작용(`crr_created`·`approval_consumed`·`eol_created`·`product_started`·`auto_reconsume`·`auto_resume`) 전건 0(`evidence/r4-ce-01-12-state-evaluation.json`, `evidence/r4-ce-run.log`, `03-R4-COUNTEREXAMPLES-R2-2.md`).
- **상태 진실표**: S04 12행 + S08 12행 = **24행, 24/24 일치**(`evidence/entry-state-truth-table.json`).
- **R2.1 회귀**: R2.1 산출물 임시 사본에서 `verify_r2_1_integrated.py` 재실행 → **48/48 PASS, 음성 대조 9/9, gate PASS**(`evidence/r2-1-regression-run.json`); 기존 반례 15건 요약표·참조 검사 ID 전건 PASS(`F-02`); R2.1 산출물 31파일 무변경·자체 `SHA256SUMS` 29/29 OK(`F-03`).
- **R2 원본 무변경**: 3폴더 78파일 / 3,560,817 B 재해시 78/78 일치, 추가·누락 0(`A-01`).
- **보존 905 기준선**: **905엔트리 / 44,750,230 B · changed 0 · missing 0 · added 0** = `0/0/0`(`A-03`; `evidence/preservation-905-recheck.json`).
- **민감정보 스캔(작성자 로컬)**: `PASS_0_HITS`(`A-05`); 게시 전 스테이징 사전 스캔도 `PASS_0_HITS`(35파일 / 581,937 B).
- **상태 유지**: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `PRE_A_SATISFIED=0`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`, `actual_billing_microusd=null`, `additional_charge_ceiling_microusd=0`, `C1=PARTIAL`, `C1_CURRENT_STATE=UNCONFIRMED`.
- **미확인·잔여 위험**: ① R2.2는 **설계·계약·상태 계산 검사만** 했습니다 — 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. ② 상태 평가는 합성 상태 모델·계약 데이터에 대한 계산이며 실제 GitHub 저장소·조직 관측이 아닙니다. ③ 조직 전체(`iaas-approvals`·`iaas-anchors`·HK 계정) 동시 침해는 범위 밖입니다. ④ 동일 `(run_id, run_attempt)`의 살아있는 단일 job 내부 단계 역행은 SR-06이 차단하며, 실행 시작 이후의 모든 재시도는 새 HK dispatch(FEP-02 차단)를 요구합니다. ⑤ HSA 기록은 HK 수동 dispatch 동작에 포함되는 절차 통제이며, 첫 재dispatch부터 HK 해소 레코드 없이 차단되는 보수적 정책은 HK 결정 사항입니다. ⑥ HK_RSC·FEP는 탐지·차단이며 예방이 아닙니다(AC-06 유지). ⑦ **폐쇄 주장은 설계·계약·상태 계산 수준이며 Astra Round 5 독립 검토 전 최종 확정이 아닙니다**.

## 4. 이 게시물의 경계·투명 고지

- **게시**: HK 승인 **#181219**(2026-12-31 20:33:27 KST 카드 답변 ① "R2.2 단일 통합 정정 착수 (4건 + R4-CE-01~12, 완료 시 Pilot-024 자동 게시)")에 따라 `rhk103/DART-`(감사자료 전용 비공개 저장소)에 새 폴더 `iaas-c1-remediation-r2-2-pilot-024/`만 추가하는 **단일 비강제 fast-forward 커밋**. 부모 커밋(git parent) = `5a5cfe71c056d1726b9c9f23351c74a60e9a9245`(`D-03 P2-R14` 게시 커밋, 무변경), `parent_iaas_commit` = `dd2727a04ec8ebb019f2fa4669d8a769edbb12c8`(`Pilot-023`), `grandparent_reference_commit` = `c90dbcafc27fb422e255cb0178a4c62b76d1ba03`(`Pilot-022`). 기존 폴더 수정·삭제 0, 강제 푸시 0, `D-03` 미혼합, `rhk103/dart` 무접촉.
- **구성**: 제어 3파일(`00-CASE-MANIFEST.json`, `01-REVIEW-REQUEST.md`, `SHA256SUMS.txt`) + 원본 32파일(`r2-2-entry-evidence-correction/`) = **35파일 / 581,937 B**. 아카이브(zip 등) 없음.
- **R2 원본 78파일 · R2.1 산출물 31파일 미재게시**: `r2_78_files_republished: false`, `r2_1_31_files_republished: false`. R2 원본 78파일(3,560,817 B)은 손자 부모 커밋 `c90dbcaf…`의 `iaas-c1-remediation-r2-pilot-022/`를, R2.1 산출물 31파일(397,297 B)은 부모 커밋 `dd2727a0…`의 `iaas-c1-remediation-r2-1-pilot-023/`을 그대로 참조합니다. R2.2 패치는 R2.1 적용 뷰 사본(메모리)에만 누적 적용한 **적용 뷰**와 델타이며 R2 원본·R2.1 산출물은 어떤 패치에도 수정되지 않습니다(재해시·핀 일치).

**투명 고지 (HK 결정·제안값·변경점 — 검토 시 판단 근거로 봐 주세요)**

1. **DG-1 대기**: Round 4 재확인 판정에서도 DG-1(설계 확정)은 `CONDITIONAL`입니다. HSA 확장 필드(`bound_run_identity`·`start_authorization_seq`·`prestart_common_repo_ref_snapshot`)의 HK dispatch 수동 동작 포함 채택, 첫 재dispatch 보수적 차단 정책(CE-01d), `S04-G1`·#27 해석 분리(HK-D6), 방안 A, `/workspace/c1/` 제어 루트, ALL_445, 읽기·쓰기 자격 분리, 신규 저장소 2개는 모두 **HK 결정 대상**입니다. R2.2는 이들을 채택·승인으로 선언하지 않으며, 정정본 제출 후 **결정 대기** 상태입니다.
2. **제안값 `/workspace/c1/`**: 신규 C1 코드 루트 **`/workspace/c1/`**은 **미승인 제안값**입니다(HK-D2 경로 레이아웃 승인 대상). `ownership_epoch` 초기 1, 후보 잔여 창 360초도 제안값 그대로입니다.
3. **`execution_plan_sha256 = null` / `EXECUTION_PLAN_SHA256_STATUS=NOT_COMPUTED`**: `execution_plan_id`·`execution_id`는 HK-D7 발급 시 HK가 부여하므로 R2.2에서도 임의 값·digest를 만들지 않았습니다. `candidate_roster_sha256`(제출값 `509d10bb…4c56`)도 독립 재산출하지 않았습니다.
4. **HSA 기록의 HK 부담**: 소비 시도 1회당 HSA-P1 1건(확장 필드 `bound_run_identity`·`start_authorization_seq`·prestart 스냅샷 포함), Phase-2 시작 승인 1건(HSA-P2), 앵커 1건당 RSC 스냅샷 — 모두 HK 기존 수동 commit 흐름에 붙습니다. HSA-P1이 있는데 job이 시작되지 않은 정상 취소도 보수적으로 차단되며 HK 해소 레코드로 닫습니다.
5. **검증 성격**: R2.2는 설계·계약·상태 계산 검사만 했습니다. 구현 0, 외부 접속 0, 자격 발급 0, 조직·저장소 변경 0, PRE-A 실측 0, 제품 663건 0. 실제 GitHub raw 원문 재접속이나 외부 대조는 하지 않았고 로컬 R2·R2.1 원본 폴더(읽기 전용)를 기준으로 했습니다.
6. **원본 고유 인용 유지(투명 고지)**: 동결 원본 `r2-2-entry-evidence-correction/`의 내부 `case_id`·`source_round`(예: `IAAS-C1-REMEDIATION-DESIGN-PILOT-023`, `source_round: 4`)는 R2.2 제작 시점의 직전 게시를 가리키는 값이며, 원본 바이트 보존을 위해 수정하지 않았습니다. 이번 게시의 케이스 ID는 `IAAS-C1-REMEDIATION-DESIGN-PILOT-024`(round 5), 부모 IAAS 케이스는 `Pilot-023`입니다. 같은 이유로 원본 문서 안의 `PILOT-024` 언급은 게시 폴더 이름에 대한 예정 표기입니다.
7. **원본 경로 문자열**: 원본 문서 안의 샌드박스 경로 문자열(`/workspace/...`)은 기존 Pilot-001~023과 동일하게 원본 그대로 게시·고지합니다. 개인정보·시크릿·VM IP·전화·이메일은 0건(`PASS_0_HITS`)입니다.
8. **공개 저장소**: 인터넷 누구나 볼 수 있고 Git 이력은 영구 보존됩니다. **최종 승인권자**: HK 단독. 이 패키지는 승인 기록·환경 지정서·실행 권한이 아니며 어떤 권한도 부여하지 않습니다(`approval_issued=false`).

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 5`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② `C1R21-N01~C1R21-N04` 4건별 R2.2 보완 검토 결과와 근거(문서·행·수치·해시 핀), ③ `R2.2-MR-01~R2.2-MR-04` 각 자료의 확인 결과, ④ `R4-CE-01~12` 상태 계산 결과 검토, ⑤ `DG-1~DG-6` 결정 게이트 R2.2 재검토(특히 DG-1 대기·제안값·`execution_plan_sha256=null`), ⑥ 누적 적용 순서(PILOT-022 → PILOT-023 → PILOT-024)·적용 뷰 정합성과 R2.1 회귀, 신규 결함·잔여 위험·경계 표기 검토, ⑦ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요.

요약 JSON 필수 필드(`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-C1-REMEDIATION-DESIGN-PILOT-024"`
- `in_reply_to`: `"IAAS-C1-REMEDIATION-DESIGN-01"` (동일 스레드 원 작업 단위)
- `reply_to_message_id`: `"MSG-a842c2fda556fc9e86166c71ee8013e0"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `5`
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R2.2가 요구를 충족하고 중대한 결함 없음) / `"CONDITIONAL"`(조건·수정 권고 있음) / `"FAIL"`(중대 결함·구조 오류로 추가 수정 필요) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_disposition_review`: 객체 하나에 `C1R21-N01`~`C1R21-N04` **4개 키**. 각 값: `{"disposition": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `r2_2_mr_review`: 객체 하나에 `R2.2-MR-01`~`R2.2-MR-04` **4개 키**. 각 값: `{"disposition": "ACCEPTED|PARTIAL|MISSING", "summary": "...", "evidence_ref": "..."}`
- `decision_gate_review`: 객체 하나에 `DG-1`~`DG-6` **6개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}`
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `c1r21_n01_first_entry_and_rollback_boundary_review`, `c1r21_n02_anchor_a2_reason_payload_review`, `c1r21_n03_s04_g1_order_and_s08_entry_gate_review`, `c1r21_n04_state_verifier_reachability_review`, `r4_ce_01_12_state_evaluation_review`, `cumulative_application_order_and_applied_views_review`, `r2_1_regression_and_closed_preservation_review`, `r2_originals_and_r2_1_non_republished_reference_review`, `preservation_905_and_boundary_review`, `internal_consistency_and_hash_pin_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `r2-2-entry-evidence-correction/00-R2-2-CHANGELOG.md`, `r2-2-entry-evidence-correction/contracts/c1-r2-2-first-entry-and-ledger-rollback-contract.json` 등). 최소한 `REQUEST`와 R2.2 변경 정본을 포함해 주세요.
- `findings`: 신규로 발견한 사항 배열(없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택), "status": "OPEN|CLOSED|PARTIAL|NOT_VERIFIED"}`
- `additional_material_requests`: 추가 자료 요청 배열(없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-31T12:30:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover`

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-024",
  "in_reply_to": "IAAS-C1-REMEDIATION-DESIGN-01",
  "reply_to_message_id": "MSG-a842c2fda556fc9e86166c71ee8013e0",
  "round": 5,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "CONDITIONAL",
  "rationale": "...",
  "finding_disposition_review": {
    "C1R21-N01": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R21-N02": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R21-N03": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R21-N04": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."}
  },
  "r2_2_mr_review": {
    "R2.2-MR-01": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.2-MR-02": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.2-MR-03": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2.2-MR-04": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."}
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
    "c1r21_n01_first_entry_and_rollback_boundary_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r21_n02_anchor_a2_reason_payload_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r21_n03_s04_g1_order_and_s08_entry_gate_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1r21_n04_state_verifier_reachability_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r4_ce_01_12_state_evaluation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "cumulative_application_order_and_applied_views_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r2_1_regression_and_closed_preservation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r2_originals_and_r2_1_non_republished_reference_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_905_and_boundary_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "internal_consistency_and_hash_pin_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "r2-2-entry-evidence-correction/00-R2-2-CHANGELOG.md", "sha256": "<해당 파일 sha256>"},
    {"artifact_id": "r2-2-entry-evidence-correction/contracts/c1-r2-2-first-entry-and-ledger-rollback-contract.json", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-31T12:30:00Z"
}
```
