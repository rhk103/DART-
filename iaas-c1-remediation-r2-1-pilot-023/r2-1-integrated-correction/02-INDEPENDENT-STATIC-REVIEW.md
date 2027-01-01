# 02 — 독립 정적 검토 기록 (R2.1 신규 6건)

## 검토 방식

- 작성 관점: 정정본을 생산한 계약 작성 흐름과 **분리된 제2의 읽기**로, ① Astra Round 3 회신의 각 지적 문단(§5.3, §6.2~§6.5, §7.2~§7.3, §8.4~§8.5, §13.1~§13.3)을 원문 그대로 다시 읽고, ② R2 원본 파일의 해당 줄을 직접 열어, ③ R2.1 계약·패치 적용 뷰가 "입력 → 오출력" 반례를 실제로 막는지 필드 값으로 대조했다.
- 검증 층위 구분:
  - **L1 파일·줄 대조**: R2 원본 파일의 실제 행·필드 값(로컬 읽기 전용).
  - **L2 계약 계산 대조**: `verify_r2_1_integrated.py` 실행 결과(48/48 PASS, 음성 대조 9/9 검출)의 개별 actual 값.
  - **L3 미수행**: 실제 GitHub raw 재접속, 실제 조직·자격·PRE-A·제품 실행 — 없음(설계 단계).
- 자기채점 금지: 아래 "해소" 판정은 계약 필드가 반례를 차단한다는 **정적 판정**이며, 구현·실측 합격이 아니다.

---

## C1R2-N02 (Critical) — 제품 시작 자격 순환·첫 dispatch 중복

**원문 근거(R2)**
- `downloads/iaas-c1-r2-a-sequence-ledger-20261231/contracts/c1-r2a-eligibility-separation-contract.json` L140-158: `PRODUCT_START_ALLOWED.all_of`에 `GO_INVARIANTS_VERIFIED`(L152). L94·L157: 그 검증은 GO_SENT 이후.
- `c1-r2a-candidate-go-and-parent-invariants-contract.json` L55-68: CANDIDATE_RUNNING = child fork → RUNNING → GO_SENT → GO 불변조건 8.
- `c1-r2a-single-execution-sequence.json` L277-278(S09 `PRODUCT_START_ALLOWED 평가`), L288-306(S10 후보 1부터 Eligibility).
- `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md` L104("spawn·GO 허용"), L133-141, L147.

**반례(입력 → 오출력)**
- 입력: 정상 경로 1단계(CE-13b) — 소비·A1·RV-30·lease·후보 1 dispatch 모두 완료, child 없음, GO_SENT 없음.
- R2 계산: `PRODUCT_START_ALLOWED = … ∧ GO_INVARIANTS_VERIFIED(false/unknown)` = false/UNKNOWN → **정상 후보 1 미시작**.
- 반대 방향: 정상 실행을 위해 사후 값을 true로 간주하면 측정 전 통과값 생성 → 둘 다 불허.
- 중복 dispatch: S09에서 후보 1 `GO_ALLOWED` 후 S10 Eligibility가 `PENDING`을 요구(L268) → 상태 충돌·재dispatch 해석.

**R2.1 대조 결과**
- L2 `B-01`: R2.1 그래프(52단계 + 3 gate) 순환 0. `B-NEG-01`: R2 원본 모델(`evidence/r2-original-go-cycle-model.json`, 인용 5건)에서 순환 `GO_INVARIANTS_VERIFIED_REVERIFY → GATE:PRODUCT_START_ALLOWED → CHILD_FORK → GO_SENT_PERSISTED → GO_INVARIANTS_VERIFIED_REVERIFY` 검출.
- L2 `B-02`: 12개 gate 평가(4후보×3) × 원소 전부 생산 ordinal < 평가 ordinal, 위반 0.
- L2 `B-04`·`B-06`: `GO_INVARIANTS_VERIFIED`가 사전 자격에 없고 `GO_RECORD_ACCEPTED`(사후)에만; PATCH-04 적용 뷰 `PRODUCT_START_ALLOWED.all_of` = 계약의 `CANDIDATE_PRESTART_ALLOWED.all_of`(10원소)와 집합 동일.
- L2 `B-05`·`B-NEG-02`: 후보별 dispatch 1회·후보 1=S09; 중복 모델은 2회 검출. `B-08`: S09는 후보 1 dispatch까지, `PRODUCT_START_ALLOWED` 평가 없음; S10은 "재평가·재영속하지 않는다".
- **판정: 정적 해소.** 잔여: `GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED`는 구현 시 8.1 `_verify_persistent_go_record()` 호출 지점을 코드로 대조해야 한다(BUILD-OFFLINE).

---

## C1R2-N01 (High) — 공통 저장소 회귀

**원문 근거(R2)**
- `00-C1-R2-A-…md` L214-220: 같은 `iaas-evidence`·같은 쓰기 자격·저장소 전체 재작성에는 독립 아님을 고지.
- `c1-r2a-anchor-cadence-contract.json` L184-198: `freshness_scope.NOT_guaranteed` — A1.head 자손 회귀는 CRR/CRO·EOL·A2가 막는다고 하나 셋 다 같은 저장소.
- `c1-r2a-in-doubt-request-and-recovery-contract.json`: "A1 전에는 CRR 브랜치가 유일한 흔적" 한계 명시.

**반례(입력 → 오출력)**
- A(CE-01b): 소비·CRR/CRO가 함께 사라져 이전 정상 상태로 관측 → 두 브랜치 내부 정합성 정상 → R2 계산은 "NOT_REQUESTED" → **같은 승인 재소비(이중 소비)**.
- B(CE-02b): EOL·dispatch·영수증이 사라져 A1 수준으로 관측 → A1은 run_id를 지목하지 않음 → **같은 execution 이중 시작**.

**R2.1 대조 결과**
- L1: 독립 기록 3종(HK_RSC=anchors 안 앵커 `evidence_repo_ref_snapshot`, HSA-P1·HSA-P2=approvals)의 `storage_repo`가 `iaas-evidence`가 아니고 `machine_write=false`, `storage_domain ∈ {HK_APPROVALS, HK_ANCHORS}` (`C-01`, 계산).
- L2 `C-NEG-01`: HSA-P1을 `iaas-evidence`·`machine_write=true`로 바꾼 모델 → 위반 3건 검출.
- L2 `C-02`: `RSC-V1`에 조상·동일 판정과 실패 상태 `COMMON_REPO_REGRESSION_DETECTED`, HSA1-V1에 `CRR.request_id == pre_assigned_consumption_request_id`, HSA2-V1에 run 일치·`SECOND_PHASE2_START_AUTHORIZATION_CONFLICT`.
- L2 `C-03`·`C-04`: DER-01(반례 A)→BLOCKED, DER-03(반례 B)→BLOCKED, DER-04~07, NR-01~05.
- L2 `C-05`: PATCH-04 적용 `CONSUMPTION_ELIGIBLE`에 HSA-P1·공통 최신성 원소, `DISPATCH_ELIGIBLE`에 HSA-P2·공통 최신성 원소; PATCH-06 S04 entry gate에 HSA-P1, S05 CRR이 HSA-P1 request_id 결합, S09 entry gate에 HSA-P2.
- **판정: 정적 해소(범위·조건부).** 잔여: HSA-P1/P2·RSC 스냅샷은 **HK 수동 절차**에 의존한다(HK 결정 DG-1). 조직 전체(HK 계정 포함) 침해는 범위 밖으로 문서에 남겼다. HSA-P1 미실행 취소의 보수적 차단(CE-01d)은 의도된 fail-closed다.

---

## C1R2-N03 (High) — A2 다중 발급·고정 순번

**원문 근거(R2)**
- `c1-r2a-anchor-cadence-contract.json` L65-66(AC-02/03), L96(A1=1), L130-142(A2=2·다중 허용), L156(A3=3), L174-183.
- `00-…md` L205-210: A2 seq 2, 선택 시점 "DURABLE GO 직후 / 후보 1~3 영수증".

**반례(입력 → 오출력)**
- 입력 CE-15b: Runtime 완료 A2(대상 H2) 후 최종 후보 완료 A2(대상 H5) → 두 A2 모두 `anchor_seq=2`, 내용 상이 → AC-03 `ANCHOR_CONFLICT` → **정상 추가 앵커가 충돌로 차단**.
- 입력 S09 직후 선택 A2: 사전조건 L142 "후보 영수증 또는 복구 대상" → S09 시점 후보 영수증 없음 → **증거 미정의**.

**R2.1 대조 결과**
- L2 `D-NEG-02`: R2 원본에서 `A2.anchor_seq=2`(고정)와 A2 발급 지점 수(mandatory 2 + optional 3) > 1이 동시에 참임을 원본 파일에서 계산 확인(결함 재현).
- L2 `D-01`: 정상 시퀀스(0..5)·복구 시퀀스(errors 0). `D-NEG-01`: 고정 seq 두 A2 → `ANCHOR_CONFLICT:seq_2`; 간격·A3 선행·A1 중복·사유 불일치 모두 무효.
- L2 `D-02`: PATCH-03 적용 뷰 — A2에 고정 `anchor_seq` 없음, `anchor_seq_assignment.mode=DYNAMIC_GLOBAL_UNIQUE`, `anchor_seq_rule_r2_1.scope` 전역, `FIRST_DISPATCH_FIXED`는 `candidate receipt`를 요구하지 않음.
- **판정: 정적 해소.** 잔여: `previous_checkpoint_ref`·`previous_receipt_sha256` 실제 값은 앵커 발행(HK) 시 채워진다.

---

## C1R2-N04 (Medium) — 자격 1개당 저장소 1개 표현

**원문 근거(R2)**
- `downloads/iaas-c1-r2-b-auth-binding-20261231/00-R2-B-AUTH-BINDING-DESIGN.md` L125: "하나의 저장소 범위 + 하나의 균일 권한 집합".
- `c1-approval-and-authority-boundary.json` L56(design_principle은 이미 정확), L75-79·L117-123·L207-210: `CRED-HK-READER` = approvals·anchors에 `contents: read`.

**반례(입력 → 오출력)**
- 입력: CRED-HK-READER 2저장소 읽기. 문서 문구를 기계적으로 적용하면 "토큰 1개·저장소 1개" 원칙 위반으로 읽히고, 반대로 요약용 문구를 계약처럼 쓰면 Reader를 둘로 쪼개는 불필요한 변경을 부른다 → **정책·문서 불일치**.

**R2.1 대조 결과**
- L2 `E-01`: R2-B 원본 권한 행렬에서 기계 자격별 권한 집합 크기 ≤1(GITHUB_TOKEN `contents: read; actions: read`, EVIDENCE-WRITER `contents: read+write`, HK-READER `contents: read`, CANDIDATE 빈 집합). `E-02`: HK-READER 행·정의 모두 정확히 두 저장소 `contents: read`, 나머지 no access.
- L2 `E-03`: 범위 그룹 계약 위반 0, HK-READER 그룹 2저장소·균일 read, Phase-1/Phase-2 읽기 구조 존재. `E-NEG-01`: 한 자격에 저장소별 상이 권한 모델 → `non_uniform_permissions` 검출.
- L2 `E-04`: R2.1 활성 계약 문구 금지 표현 0건(r2_defect 인용 제외). `E-05`: PATCH-07 적용 뷰 그룹 4종·HK 그룹 일치·`design_principle_ko`.
- **판정: 정적 해소.** 잔여: R2 원본 문서(L125)는 수정하지 않으므로 `PATCH-08` 문구 교체 명세를 R2.1과 함께 게시해야 소비자 문서가 정합해진다.

---

## C1R2-N05 (High) — 자격 발급 시점과 PRE-A #27 공백

**원문 근거(R2)**
- `00-R2-B-AUTH-BINDING-DESIGN.md` L128: "HK-D7 승인 발급 후에만 생성", L152-154.
- `c1-approval-and-authority-boundary.json` L187, L344-394: 실효 권한 검증은 발급된 자격으로 GET. L171-199: created only after HK-D7.
- `downloads/iaas-c1-r2-c-manifest-prea-20261231/01-PRE-A-28-CHECKLIST-R2.json` L1164-1195: #27 `TR-GATE-05-PR-02` "워크플로 토큰 scope·org/repo 권한·secret 접근 범위·App 설치 권한 실측 기록", `current_status=NOT_RUN`.

**반례(입력 → 오출력)**
- 입력: PRE-A(DG-5)는 HK-D7 이전. #27이 실제 토큰 실효 권한을 요구.
- 계산: `#27 충족 → PRE-A 28 → HK-D7 → 자격 발급 → 실효 권한` 순서에서 #27의 증거가 HK-D7 이전에 존재 불가 → **#27 영구 미충족** 또는 **없는 권한을 PASS로 기록**(Astra §8.5).

**R2.1 대조 결과**
- L2 `F-01`: L1 `requires_actual_issued_credential=false`·`explicitly_excludes`에 실제 발급 토큰 실효 권한; L2(`S04-G1`) `true`·증거 5건; L3·L4 존재.
- L2 `F-02`: lifecycle_order 지수 `L1 < S03 HK-D7 < 자격 발급 < S04-G1 < S04..S06 < L3(S08) < S10 < L4`.
- L2 `F-NEG-01`: L1 `requires=true`로 바꾼 모델 → `before_or_at_issuance` 모순 검출; 본 계약 위반 0.
- L2 `F-03`: #27 증거 5종·`all_required=true`·`not_satisfied_by`에 실효 권한·`NOT_RUN` 유지. `F-04`: S04-G1 증거 6요소. `F-05`: PATCH-04 `CONSUMPTION_ELIGIBLE`에 `POST_ISSUANCE_EFFECTIVE_PERMISSION_VERIFIED`, PATCH-07 `credential_lifecycle_r2_1` S04-G1.
- **판정: 정적 해소.** 잔여: #27 문언 유지+증거 한정 해석은 HK-D6 결정 사항(hk_decision_items에 등재). 실제 자격 발급·실효 권한 측정은 DG-6 전 미수행.

---

## C1R2-N06 (High) — R2-C 구형 시점 잔존

**원문 근거(R2)**
- `downloads/iaas-c1-r2-c-manifest-prea-20261231/01-PRE-A-28-CHECKLIST-R2.json` L1272-1294: `position`("실제 실행 VM 생성 → … → 원장 승인 소비 → DURABLE GO"), `purpose`("… 원장 소비 전에 재검증한다"), `on_mismatch[0]`("원장 소비 전 차단(exit 78)"). 파일 전체 `S08` 문자열 0건.
- `execution-input-manifest.json` L166..L11452 `measurement_phase` 445건 `PRE-A + EXECUTION_PRE_CONSUME + POST`.
- 대조: R2-A `SR-02`(S08 소비·A1 이후), `S08` on_failure(제품 0·소비 보존), `c1-r2a-failure-preservation-contract.json` F-01.

**반례(입력 → 오출력)**
- 입력 EC-12c: 실행기가 R2-C 활성 JSON을 읽음. `on_mismatch` 지시대로면 VM-2 재검증을 원장 소비 이전에 요구 → **이미 소비된 뒤의 방안 A와 충돌**, 또는 VM-1에서 제품 입력 445건 검증 지시(EC-12b) → VM-1이 제품 입력 접촉.

**R2.1 대조 결과**
- L2 `G-NEG-01`: 원본에서 구형 서명 2건 + `S08` 0건 검출(검출기 정상). `G-NEG-02`: 원본 445건 검출.
- L2 `G-01`: PATCH-01 적용 뷰 — 구형 활성 0건, `position`에 S08, `revalidation_stage=S08`, `pre_consumption_revalidation_required=false`, `vm1_product_input_access_required=false`, on_mismatch 5요소, 교체 객체 = 계약 `pre_a_json_replacement_object` 완전 일치.
- L2 `G-02`: PATCH-02 적용 뷰 — 445/445 새 값, 다른 엔트리 필드 변경 0, 최상위 추가는 `measurement_phase_contract_r2_1`뿐, 구형 0건.
- L2 `G-03`: R2.1 계약 7종 활성 문구 구형 0건. `G-04`: S08 실패 필드 = R2-A F-01·불변식 일치. `G-05`: PATCH-09 MD 부록 문구 일치. `G-06`: semantic_invariants 6종 값 일치·기존 N09 4종 유지. `G-07`: 매핑 계약·원본 해시 일치.
- **판정: 정적 해소.** 잔여: R2-C 원본 JSON·manifest는 수정하지 않으므로 게시 시 PATCH-01/02 적용 뷰(또는 적용된 R2.1 산출물)를 소비자가 참조해야 한다.

---

## 종합 판정 (독립 정적 검토)

| ID | 심각도 | R2 원본 반례 재현 | R2.1 차단 계산 | 정적 판정 | 잔여(구현·HK 결정) |
|---|---|---|---|---|---|
| C1R2-N01 | High | 예(모델·원본 문장) | DER-01/03 → BLOCKED | 해소(조건부) | HSA-P1/P2·RSC HK 절차(DG-1), 조직 전체 침해 범위 밖 |
| C1R2-N02 | Critical | 예(순환·중복) | 순환 0·위반 0·dispatch 1 | 해소 | 구현 시 `_verify_persistent_go_record()` 연결 |
| C1R2-N03 | High | 예(원본 seq=2 계산) | 정상 수락·충돌만 거부 | 해소 | 앵커 실값 발행(HK) |
| C1R2-N04 | Medium | 예(L125 문구) | 균일성 4자격 통과 | 해소 | PATCH-08 문구 게시 |
| C1R2-N05 | High | 예(순서 모순) | 모순 0·단계 분리 | 해소 | HK-D6 결정, 실제 발급·측정 |
| C1R2-N06 | High | 예(원본 2+445건) | 패치 뷰 0건 | 해소 | 패치 적용 뷰 참조 게시 |

- 검토자 관점의 미해결·주의 사항: ① HSA 기록은 HK 수동 절차이며 누락 시 fail-closed로만 막는다(자동 생성 없음). ② R2.1은 계약·패치 명세이며, R2 원본 파일은 수정하지 않으므로 소비자는 반드시 R2.1(`contracts/`·`patches/` 적용 뷰)을 활성 계약으로 읽어야 한다. ③ 실제 실효 권한·PRE-A·663건은 아무것도 측정하지 않았다.
