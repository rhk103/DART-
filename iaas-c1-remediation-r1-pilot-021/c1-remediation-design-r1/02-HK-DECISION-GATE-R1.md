# 02 — HK 결정 게이트 R1 (`DG-1~DG-6`·`HK-D1~D7` 갱신)

| 구분 | 내용 |
|---|---|
| 문서 성격 | **R1 결정 게이트 초안 — HK·Astra 검토용**. 승인 기록 아님 |
| 승인 단위(제안) | `IAAS-C1-REMEDIATION-DESIGN-01-R1` |
| 회신 대상 | Pilot-020 Round 1 `FAIL` (`MSG-722cb48138b3ae638409b5a2061419ff`, `reply-raw.txt` sha256 `de9059fc…`) |
| 기준 시각 | 2026-12-31 (KST) |
| 상태 | `approval_issued=false` · `HK_D7_ISSUANCE_AUTHORIZED=false` · `REAL_663_EXECUTION_AUTHORIZED=false` · `REAL_EXECUTION_LAYER_READY=false` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · 추가 비용 상한 `$0` |

> **원칙**: 이 문서의 모든 게이트는 **별도 승인 단위**이며, 어느 항목도 자동 승격·자동 대체되지 않는다. R1은 설계 보완이며 이 문서 자체가 어떤 승인도 발급하지 않는다.

---

## 1. R1에서 달라진 결정 경계 요약

| Gate | Pilot-020 판정 | R1 변경 | R1 판정(제안) |
|---|---|---|---|
| DG-1 | CONDITIONAL | R1에서 원장 최신성·승인/앵커 독립성·4후보 바인딩·실행 VM 재검증·독립 검증 경로·Mailbox #25/#26 정정을 설계로 종결 | **CONDITIONAL — R1 설계 검토 후 HK 확정 판단** |
| DG-2 | PASS(읽기 전용) | R1 설계와 병렬 가능 유지. 추가 확인 항목·4저장소 전제 반영 | **PASS — 정보 수집 한정** |
| DG-3 | CONDITIONAL | AB-20 승인 시점을 **DG-3 이전**으로 정정 · Docker 기존 이미지 inspection only·`--pull=never`·외부 action/설치 0 · `--rm` 한정 | **CONDITIONAL — 범위 수정본으로 별도 승인 대상** |
| DG-4 | FAIL | 내부 4구간(BUILD-OFFLINE/BUILD-REVIEW/APPLY/BACKEND-CONFORMANCE)·실원장↔시험 원장 분리·롤백 조건·신규 저장소 2개·입력 반입 승인 명시 | **CONDITIONAL — 내부 경계 확정 후 별도 승인 대상** |
| DG-5 | FAIL | 측정 주체 분리 표현 정정 · `c1_precheck_runner.py` 경유 · 독립 검증 경로 · 실행 VM 재검증 계층 연결 · #25/#26 Mailbox 복원 | **CONDITIONAL — 별도 승인 대상** |
| DG-6 | FAIL | 승인 발급 권한(`HK_D7_ISSUANCE_AUTHORIZED`)과 실제 실행 권한(`REAL_663_EXECUTION_AUTHORIZED`) 분리(둘 다 false) · 2단계 DISPATCH(소비 후 HK 앵커 A1) · `DISPATCH_ELIGIBLE`/`PRODUCT_START_ALLOWED` 논리곱 | **BLOCKED — 별도 HK 명시 승인 전 실행 0** |

---

## 2. HK-D1~D7 갱신표

| 결정 | 내용 | Pilot-020 | R1 갱신 사항 | 현재 |
|---|---|---|---|---|
| **HK-D1** | 361파일 보존 후보·기준선(112+30 포함) | 미결 | 유지. 112+30 기준선 핀(`708d637b…`/`773f7a6f…`)과 R1 체크리스트 #20(`TR-GATE-01-PR-03`) 연결 | 미결 |
| **HK-D2** | 전용 경로 레이아웃(exact_slots 12) | 미결 | 유지 + R1 경로 계약: 승인 슬롯·precheck 전용 일회성 scratch(`…/c1_precheck/<run_nonce>/`), 원장은 여전히 GitHub `ledger/v1`(로컬 경로 아님). `mailbox_track_c`·`mailbox_state_dir` 포함 | 미결 |
| **HK-D3** | OBS-01 — L3 채택 또는 L0+L1+L2 대안 위험 수용 | 미결(실측 후) | 유지. 자동 승격 금지·현 VM 실제 강제 재검증(§3.2 계층) 연결. DG-3 실측 전 결정 금지 | 미결 |
| **HK-D4** | R4 래퍼 2종·기대 ID 핀·Adapter readback 계약 승인 | 미결 | 유지 + `ELR1-F07-G4-PR-02`(HK 주담당·참조 공백)를 HK-D4에 명시 연결. 래퍼 핀 E2E `3f5ba558…`(130,842 B)·Mailbox `e4319d90…`(139,209 B) | 미결 |
| **HK-D5** | Legacy 26 보호 범위 승인 | 미결 | 유지(26파일/1,822,768 B aggregate `e9591cc2…`) | 미결 |
| **HK-D6** | 독립 실행자 지정·독립성 증빙·원장 영속 위치 | 미결 | **개정**: 실행자 = HK 트리거 `workflow_dispatch`(2단계 Phase-1/Phase-2 job, `permissions:{}`+최소 job 권한, 전역 concurrency 그룹) · 원장 = `iaas-evidence` `ledger/v1` · **승인·앵커 = HK 전용 `iaas-approvals`·`iaas-anchors`** · 독립성 증빙 = org/run identity/OIDC claims | 미결 |
| **HK-D7** | 실제 승인 레코드 발급 | **미발급** | **R1**: 발급 절차 권한(`HK_D7_ISSUANCE_AUTHORIZED`)과 실제 663건 실행 권한(`REAL_663_EXECUTION_AUTHORIZED`)을 분리. 19필드 승인 레코드 + `pre_a_evidence_sha256` + 유효 창·철회·재사용 금지. **둘 다 현재 false** | **미발급** |

### HK-D7 승인 레코드 필수 바인딩 (요약)

`approval_record_sha256`, `approval_record_id`, `approval_record_commit_sha`(불변 커밋 SHA), `approval_status=APPROVED`, `fixture_only=false`, `ledger_consumable=true`, `execution_plan_sha256`, `ordered_candidate_ids`, `candidate_aggregate_sha256`, `candidate_command_pins`, `candidate_exact_slots`, `candidate_resource_limits`, `execution_id`, `valid_window`, `revocation_status`, `reuse_prohibited`, `authorized_actions=["INDEPENDENT_OFFLINE_EXECUTION"]`, `pre_a_evidence_sha256`, `approved_by=HK`.

- 발급 전 PRE-A 레코드에는 `approval_record_id`·`approval_sha256`이 **재귀 검사로 금지**된다.
- 승인 원본은 `iaas-approvals`(HK 전용 저장소)에 커밋으로 존재해야 하며, 실행자 기계 자격은 read-only다.

---

## 3. DG-1 — 설계 확정

**판정(제안): CONDITIONAL — R1 검토 후 HK 판단.**

### 유지
- HK-D2 경로 계약 개정, HK-D6 실행자·원장 위치 개정, HK-D1·D4·D5 기존 계약 유지 검토, HK-D3는 프로브 후 별도 결정, 실제 변경 없는 문서 결정 단계.
- L-A 우선 후보 유지 · **L-B 자동 강등 금지**(L-A 미승인 시 L-B로 넘어가지 않음).

### R1에서 선 종결한 것 (DG-1 확정 전제)
1. 원장 최신성·복구 구조 — 독립 `iaas-anchors` 체크포인트 + 소비 후 A1 2단계 + ancestry/seq/제네시스 검증.
2. 독립 승인·앵커 보호 — 저장소 단위 권한 분리(`iaas-approvals`·`iaas-anchors` HK 전용).
3. 후보 4종과 단일사용 승인 계약 — `EXECUTION_PLAN_V1`·후보 서브레코드·`STOP_ON_FIRST_FAILURE`.
4. 서로 다른 VM 사이의 환경 재검증 — `C1_EXECUTION_ENVIRONMENT_REVALIDATION` 30항목.
5. 실제 PRE-A 독립 검증 경로 — 검증자 분리·검증 레코드·무패치 명시 인자·C1 검증 어댑터.
6. Mailbox 검증 대상 정정 — #25·#26 복원.

### HK가 별도로 승인해야 하는 신규 전제(자동 승인 아님)
- [ ] `iaas-approvals` 저장소 생성(HK 전용) · `iaas-anchors` 저장소 생성(HK 전용)
- [ ] fine-grained 기계 자격 scope: `iaas-evidence` contents write + `iaas-approvals`/`iaas-anchors` contents read (단기 만료·회수 절차)
- [ ] `iaas-sim` `c1-inputs/` 445파일 반입 커밋 + C1 신규 코드/워크플로 커밋(DG-4 APPLY)
- [ ] 소비 후 HK 앵커(A1) 수행 절차 — 2단계 DISPATCH의 사람 개입 지점

### 중단 조건
- 위 전제 중 하나라도 미승인이면 `APPROVAL_ANCHOR_INDEPENDENCE` 또는 `LEDGER_DURABILITY` 미확립 → `DISPATCH_ELIGIBLE=false`·`EXECUTION=BLOCKED`.

---

## 4. DG-2 — C1 상태 읽기 전용 확인

**판정(제안): PASS — 정보 수집 한정(실제 작업 승인 아님).**

### 7값(원문 유지)
1. 조직 플랜(실제 현재 플랜)
2. 조직 Actions 정책(현재 저장 상태)
3. hosted runner 정책(화면 표시와 유효 설정 구분)
4. `iaas-sim` HEAD·4파일·크기·기존 workflow 트리거
5. `iaas-evidence` Empty 여부·기존 브랜치
6. self-hosted runner 수
7. 사용량·예산(포함량 잔여·초과 비용 차단)

### 추가 읽기 전용 확인(원문 권고 반영)
People·조직 역할 · collaborators · GitHub App 설치 목록 · repository visibility(Free private 전제) · 기존 secrets 메타데이터(비밀값 자체 제외) · 기존 4파일 SHA-256(REPO-D02) · 기존 workflow 트리거(Actions 허용 시 자동 실행 위험) · 실제 branch protection/ruleset 제공 상태 · 조직·저장소 권한 상속 · **신규 저장소 2개(`iaas-approvals`·`iaas-anchors`) 생성 가능 여부·이름 충돌** · **포함량 잔여가 R1 누적 상한(55~65 job-minutes) 이상인지**.

- DG-2는 R1 설계와 기술적으로 병렬 가능하며, 수행 여부는 HK가 결정한다. 비밀값·토큰·키 본문은 제출하지 않는다.

---

## 5. DG-3 — 최소 capability probe

**판정(제안): CONDITIONAL — 범위 수정본으로 별도 승인.**

### 유지 제한
`iaas-sim` 한정 · `workflow_dispatch`만 · 외부 action 0 · secret 사용 0 · 1 job · 최대 10분(600 s) · 실제 제품 실행 0 · PRE-A 실측 0.

### R1 수정 사항 (C1D-N14)
| 항목 | R1 요구 |
|---|---|
| AB-20 승인 시점 | **DG-3 이전**. Actions 활성화·runner 기동 시점부터 GitHub 제어 통신이 발생하므로 DG-3에 필요한 인프라 통신 예외(GitHub 제어 채널·저장소 read·(사용 시) OIDC)를 DG-3 승인에 포함한다 |
| Docker | 기존 설치 상태·기능만 확인. `docker image ls --digests`·`docker version`. 실제 컨테이너 시험은 **사전 존재하는 승인 이미지 ID(`sha256:…`)에 한해 `docker run --rm --pull=never --network none <image_id> true`**. 이미지 미존재 → `DOCKER_IMAGE_NOT_PRESENT`, `UNSUPPORTED_MEASURED`. **이미지 pull·추가 설치·외부 action 0** |
| `--rm` | DG-3의 일회성 승인 프로브 컨테이너 정리에만 한정(보호 증거·승인 슬롯 자동 삭제 금지) |
| Actions 설정 | 기존 workflow 이벤트 트리거 사전 확인 · 스냅샷 기록 · 프로브 후 정확 복원(재저장도 설정 변경으로 기록). DG-4·5·6 재활성화 필요 여부 명시 |
| `/workspace`·L3 | 기존 경로 상태 기록 후 승인된 더미 범위·일회성 namespace에서만 시험(동결 원본 직접 쓰기 시도 금지) |
| 네트워크 | 인프라 통신과 후보 격리 시험 구분. `NETWORK_ATTEMPTS`/`NETWORK_SUCCESS`/`NETWORK_ENFORCEMENT_CONFIRMED`/`null` 4상태 구분 |
| `RLIMIT_FSIZE` | 결과 계약별 더미 시험(§4.5 후보별 write profile 모사) |
| 자원 강제 | 실제 적용 가능한 자원 집행 수단(cgroup 가능 여부·rlimit) 확인, `ENFORCED`/`BEST_EFFORT` 라벨 |
| 증거 | 프로브 결과 보존 + 미확인 항목 기록. 결과는 **가능성(`support_possibility`) 축에만** 기록(강제 입증 자동 승격 금지) |

### 중단 조건
- 승인된 통신 예외 밖의 외부 요청, 이미지 pull, 추가 설치·외부 action, 보호 경로 쓰기 시도가 1건이라도 발생하면 즉시 중단·롤백·HK 보고.

---

## 6. DG-4 — C1 구현 반영

**판정(제안): CONDITIONAL — 내부 경계를 명시한 별도 승인 단위.**

### 내부 4구간(원문 요구)
| 내부 구간 | 허용 작업 | 금지 |
|---|---|---|
| `BUILD-OFFLINE` | 신규 코드·어댑터·더미·모의 실패 시험·정적 폐쇄성 시험(실제 원장·자격 접근 금지) | 실제 원장·자격·저장소 반영 |
| `BUILD-REVIEW` | 신규 핀·회귀·반례 검토 | 실서비스 반영 |
| `APPLY` | HK가 확정한 파일·저장소·설정 변경만 | 범위 밖 변경 |
| `BACKEND-CONFORMANCE` | 승인된 **분리 시험 원장**으로 C1 Git 원장 적합성 확인(실승인 소비·제품 실행 금지) | 실원장(`ledger/v1`) 오염·실승인 소비·제품 663건 |

### 실원장과 시험 원장 분리(원문 강제)
- 합성 시험은 별도 fixture 원장에서만: 실제 승인 ID·실제 genesis·실제 원장 이력·실제 증거 경로 사용 금지, 실제 HK 승인으로 전환 금지, 테스트 기록 합성 표시.
- `ledger/v1`을 먼저 만들고 동일 원장에 소비·재초기화·손상 시험을 하지 않는다.

### APPLY 범위(제안 — HK 승인 대상)
- `iaas-sim`: C1 신규 코드·워크플로·`c1-inputs/` 445파일 반입 커밋(신규 커밋, 기존 동결 파일 무수정).
- `iaas-evidence`: `ledger/v1` 제네시스 초기화(A0 앵커는 HK).
- `iaas-approvals`·`iaas-anchors`: 저장소 생성(HK 전용).
- 신규 기계 자격: `iaas-evidence` contents write + `iaas-approvals`/`iaas-anchors` contents read.
- 보호 정책 변경(가능한 경우에만)은 별도 기록.

### 롤백 정정(원문 강제)
초기 원장 삭제는 다음이 **독립 확인**된 경우에만 검토: 소비 기록 없음 · 실승인 없음 · 실행 기록 없음 · 미확인 요청 없음 · 사용자 증거 없음 · 삭제 대상이 보호 계보에 없음 · HK 명시 삭제 권한. 상태가 불확실하면 **삭제하지 않고 보존·차단**. 자동 재초기화·자동 삭제 금지.

### 중단 조건
범위 밖 저장소·파일 변경, 실원장에 합성 시험 흔적, 기존 동결 파일 해시 변경(905 보존 0/0/0 위반), 자격 과다 scope → 즉시 중단·보고.

---

## 7. DG-5 — PRE-A 실제 측정

**판정(제안): CONDITIONAL — 별도 승인.**

### 역할 표현 정정(원문)
- 잘못된 표현: "runner가 PRE-A 28개를 전부 실측한다."
- 정확한 표현: **"실행자 측정, HK 선행 결정 근거, Astra 독립 검토 근거를 항목별로 취합하여 PRE-A 28개 증거를 구성한다."**
- HK 결정은 runner가 할 수 없고, Astra 독립 판정도 runner가 직접 생성할 수 없다 → 28개 증거의 생성 주체와 검증 주체를 분리한다.

### R1 반영 사항
| 항목 | R1 요구 |
|---|---|
| DG-3 결과 재사용 | 성공·가능성 결과만 참고. **동일 runner 조건 재사용 금지** — 항목별 실측은 DG-5 VM에서 수행 |
| 기존 precheck | **직접 호출 금지**. `c1_precheck_runner.py` 경유, `--out`/`--probe-dir`는 일회성 C1 scratch, 최종 승인 슬롯은 C1 output guard가 독점 생성(§4.3) |
| 독립 검증 경로 | `REAL_IN_PLACE_MEASUREMENT`는 측정자와 분리된 독립 검증자 레코드로만 SATISFIED 승격(§3.3) |
| 승인 슬롯 vs 실행 슬롯 | PRE-A 증거 슬롯과 실제 실행 결과 슬롯을 분리. PRE-A 레코드에 `approval_record_id`·`approval_sha256` 금지(재귀 검사) |
| Mailbox #25·#26 | 실제 Mailbox 저장소 내구성·원자성 대상으로 복원(§3.4) |
| 실행 VM 연결 | DG-5 VM과 DG-6 VM은 다른 VM. **DG-6 실제 실행 VM에서 소비 전 재검증 계층**으로 환경 계약 재확인(§3.2) |
| L1 적용/미적용 | 승인과 측정을 분리 — 미채택 시 `NOT_APPLICABLE_CONDITION_NOT_MET` 근거 기록 |

### 중단 조건
- PRE-A 28개 중 하나라도 미측정·미검증·합성/실측 혼합·금지 키 포함 → `PRE_A_SATISFIED=0` 유지·DISPATCH 차단. 실패 시 자동 재실행 금지.

---

## 8. DG-6 — HK-D7 및 실제 실행 권한

**판정(제안): BLOCKED — 별도 HK 명시 승인 전 실행 0.**

### 두 권한 분리(원문 강제)
| 권한 | 의미 | 현재 |
|---|---|---|
| `HK_D7_ISSUANCE_AUTHORIZED` | 실승인 레코드 발급 절차 승인 | **false** |
| `REAL_663_EXECUTION_AUTHORIZED` | 실제 4후보·663건 실행 권한 | **false** |

하나의 승인에서 명시되지 않은 권한을 자동 유추하지 않는다.

### R1 실행 흐름(2단계 + HK 앵커)
```text
DG-6 사전: PRE-A 28 충족 · 독립 검증 · HK-D7 발급(HK) · PRE_A_APPROVAL_LINK · DISPATCH_ELIGIBLE 논리곱
Phase-1 (VM-1, consume job): PRE-B 2 → 승인 소비(expectedHeadOid CAS) → 소비 영수증·영속 → 종료(제품 0)
HK ANCHOR A1 (iaas-anchors): 소비 커밋 C_consume·approval_consumption_digest 고정
Phase-2 (VM-2, execute job): C1_EXECUTION_ENVIRONMENT_REVALIDATION(30항목) → PRE-B 재확인 → 앵커 A1 ancestry 검증
        → DURABLE GO → 후보 1~4 순차 실행(Candidate GO 조건·STOP_ON_FIRST_FAILURE)
        → 후보별 영수증 커밋 → 증거 반출·manifest → 별도 final_acceptance 행
HK ANCHOR A3: 최종 head·수락 커밋 고정
```

### 논리곱(원문 그대로)
```text
DISPATCH_ELIGIBLE =
    PRE_A_28_SATISFIED
AND HK_D7_AUTHENTIC_AND_VALID
AND PRE_A_APPROVAL_LINK_VERIFIED
AND PRE_B_2_VERIFIED
AND REAL_MEASUREMENT_INDEPENDENTLY_VERIFIED
AND CURRENT_EXECUTION_ENVIRONMENT_REVALIDATED
AND PROTECTION_READY
AND NETWORK_BOUNDARY_READY
AND RESOURCE_ENFORCEMENT_READY
AND EXECUTOR_INDEPENDENCE_VERIFIED
AND LEDGER_DURABILITY_VERIFIED
AND COST_CEILING_CONFIRMED
AND ACTUAL_EXECUTION_EXPLICITLY_AUTHORIZED
AND INV_D03
AND NO_OTHER_DISPATCH_BLOCKERS

PRODUCT_START_ALLOWED =
    DISPATCH_ELIGIBLE
AND APPROVAL_CONSUMPTION_DURABLE
AND DISPATCH_MARK_DURABLE
AND GO_INVARIANTS_VERIFIED
AND EXECUTION_OWNERSHIP_VERIFIED
AND NO_REVOCATION_OR_EXPIRY
AND CONSUMPTION_ANCHOR_CONFIRMED
```

### 승인 진본성·서명 정책(원문 모순 해소)
- 승인 발급 주체: HK 전용 신뢰 수단 · 승인 레코드: 불변 커밋 SHA 고정 참조 · 내용: 독립 재해시 · 상태 `APPROVED` · `fixture_only=false` 강제 · `ledger_consumable=true` 강제 · 실행 계획(4후보·순서) 일치 · 명령·슬롯 핀 일치 · 유효 시간(발급·검증·소비·실행 직전 확인) · 철회 최신 확인 · 재실행(이전 소비·run attempt) 확인 · 실제 실행 권한은 별도 HK 명시 승인 · 독립 채널(기계 자격이 HK로 승인 불가).
- 서명: 선택 강화이되 **결정론적 PRE-B 규칙** — 서명 없음 → `SIGNATURE_NOT_VERIFIED`; `APPROVAL_CHANNEL_ISOLATION_VERIFIED=true`(HK 전용 저장소·행위자 HK·기계 쓰기 자격 부재 확인)일 때만 통과, 아니면 `BLOCKED`; 서명 무효 → `BLOCKED`; 불명 → `NOT_VERIFIED`/`BLOCKED` 유지.

### 중단 조건
- 승인 만료·철회·재사용·바인딩 불일치·앵커 불일치·재검증 불일치·GO 불변조건 실패 → 즉시 차단(원장 소비 전이면 소비 0; 소비 후면 `EXECUTION_UNCERTAIN` 보수 처리·자동 재개 0·자동 재실행 0).

---

## 9. 이 회신(R1 패키지)이 승인하지 않는 것

- GitHub 조직·저장소 설정 변경, **신규 저장소 생성**, Actions 활성화, hosted runner 정책 변경
- capability probe(DG-3) 실행, 실제 PRE-A 측정(DG-5)
- 신규 커밋·push, App 설치·PAT 발급, 신규 secret 등록, **신규 기계 자격**
- 실제 원장 생성·초기화·소비 시험, `/workspace` 생성·변경, 동결 원본 chmod·삭제·변경
- 외부 Docker 이미지 반입, 실제 HK-D7 승인 발급, 실제 제품 663건 실행, 신규 비용
- C2·C3 환경 구축, `rhk103/dart` 운영 저장소 접촉, D-03 관련 작업

## 10. 최종 상태

```text
APPROVAL_ISSUED = false
HK_D7 = NOT_ISSUED
HK_D7_ISSUANCE_AUTHORIZED = false
REAL_663_EXECUTION_AUTHORIZED = false
REAL_EXECUTION_LAYER_READY = false
PRE_A = NOT_RUN
PRE_A_SATISFIED = 0
EXECUTION = BLOCKED
REAL_REGRESSION_663 = NOT_RUN
ADDITIONAL_CHARGE_CEILING_MICROUSD = 0
ACTUAL_BILLING_MICROUSD = null
D03_ISOLATED = true
D03_MIXED = false
```
