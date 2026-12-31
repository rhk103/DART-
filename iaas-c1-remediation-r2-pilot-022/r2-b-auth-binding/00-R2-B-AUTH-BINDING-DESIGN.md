# 00 — IAAS C1 R2-B 권한·승인 바인딩 통합 설계 (`C1R1-N02`·`N04`·`N05`·`N08`)

| 구분 | 내용 |
|---|---|
| 문서 성격 | **R2-B 통합 보완 설계 — HK·Astra R3 검토용**. 승인 기록·자격 발급·실행 허가 아님 |
| 작업 단위 | `IAAS-C1-REMEDIATION-DESIGN-01-R2` / **R2-B (권한 및 승인 바인딩)** |
| 회신 대상 | Pilot-021 Round 2 독립 검토 (`Handover v14.12`, `reply-raw.txt` 146,725 B, sha256 `d5b11459eaf0ec70b0b11b3d63b8e426f694265731e0a9e3ee1efd19d24c9bbb`) §4.3·§4.6·§4.7·§9.1·§18·§21.3 |
| 대상 지적 | **C1R1-N02 (High), C1R1-N04 (High), C1R1-N05 (High), C1R1-N08 (Medium)** |
| 이전 기준선 | `downloads/iaas-c1-remediation-design-r1-20261231/` — **읽기 전용 참조, 무변경** |
| 1차 원문 | `downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json` 78,727 B, sha256 `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f` |
| 현재 상태 | `R2B_AUTH_BINDING_DESIGN = DRAFT_FOR_ASTRA_R3_AND_HK_REVIEW` · `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=false` · `PRE_A=NOT_RUN` · `HK_D7=NOT_ISSUED` · `EXECUTION=BLOCKED` · 실제 663건 `NOT_RUN` · `D-03` 완전 분리 |
| 경계 | 외부 저장소·기존 R1/Pilot-021/원본 파일·905엔트리 **무변경**, 승인·자격·저장소 생성·커밋·push·프로브·PRE-A 실측·제품 실행 **0회**. 공개 문서(OIDC discovery·GitHub Docs) **읽기 전용 조회만** 수행 |

---

## 0. 핵심 결론

| 지적 | R1 결함 | R2-B 해소 설계 |
|---|---|---|
| **C1R1-N02** (High) | `candidate_aggregate_sha256` 자리에 Runtime **단일** 후보 aggregate `3a349c05…`를 4후보 상위 핀으로 오용 | R4 원문에서 후보 4개의 aggregate를 **별도 필드**로 보존. 단일 스칼라 `candidate_aggregate_sha256` 폐기. 순서가 반영된 `candidate_roster_sha256` 정의·계산. R4 후보 ID↔C1 논리 ID 1:1 대응. 상위 `execution_plan_sha256`은 ID 미부여 상태이므로 `null`/`NOT_COMPUTED` |
| **C1R1-N04** (High) | 단일 자격이 `iaas-evidence` write + `iaas-approvals`/`iaas-anchors` read를 동시에 가진다는 비현실 전제 | **자격을 권한 경계별로 분리**: ① `GITHUB_TOKEN`(iaas-sim read) ② `CRED-EVIDENCE-WRITER`(iaas-evidence 만 read+write) ③ `CRED-HK-READER`(approvals+anchors read-only) ④ 후보 프로세스 자격 0. 토큰 하나에 저장소별 상이 권한을 주지 않음. 발급 주체(HK)와 실행 주체 분리·유효 권한 검증·만료/회수 명시 |
| **C1R1-N05** (High) | 승인/앵커 원본이 자기 파일 해시·자기 커밋 SHA를 담는 순환 참조 | **비순환 3객체**(Approval Payload → Publication Receipt → Link) + **비순환 앵커 2객체**(Anchor Payload → Publication Receipt). 19개 의미상 바인딩 전부 유지하되 물리적 단일 파일 전제 제거. 단방향 DAG·금지 자기참조 목록·PRE-B 재계산 절차 명시 |
| **C1R1-N08** (Medium) | `triggering_actor`를 필수 OIDC claim으로 가정 | 공식 discovery `claims_supported` **36개** 목록 확인(문서 sha256 `c3fba014…`), `triggering_actor` 미포함 확인. 필수 OIDC claim을 **14개**로 정정. `triggering_actor`는 **workflow runs REST API 메타데이터**에서만 취득. OIDC/API/HK승인/원장 4출처 분리 |

---

## 1. 필수 산출물 10개 대응표 (§21.3)

| # | 산출물 | 이 문서 절 | 계약·증거 파일 |
|---:|---|---|---|
| 1 | 기존 후보별 aggregate 4개 핀 | §2.1~2.2 | `contracts/c1-four-candidate-execution-plan-contract.json` → `candidate_aggregate_sha256_by_candidate`, `candidate_roster[]`<br>`evidence/candidate-aggregate-pins-verification.json` |
| 2 | 상위 실행 계획(Execution Plan) digest 정의 | §2.4~2.5 | 같은 계약 → `canonicalization`, `plan_record_template`, `execution_plan_sha256_definition`, `candidate_roster_sha256` |
| 3 | R4 후보 ID ↔ C1 논리 ID 1:1 대응 | §2.3 | 같은 계약 → `candidate_identity_mapping` |
| 4 | 비순환 승인 원본·게시 영수증·링크 계약 | §4.1~4.3 | `contracts/c1-approval-publication-and-identity-contract.json` → `approval_publication` |
| 5 | 비순환 앵커 원본·게시 근거 계약 | §4.4~4.5 | `contracts/c1-anchor-publication-contract.json` |
| 6 | 구현 가능한 실제 자격별 권한표 | §3.1~3.3 | `contracts/c1-approval-and-authority-boundary.json` → `credential_permission_matrix`, `credential_definitions` |
| 7 | 자격 발급 주체와 실행 주체 분리 규칙 | §3.4~3.5 | 같은 계약 → `issuer_execution_separation`, `effective_permission_verification` |
| 8 | GitHub Actions 공식 지원 OIDC claim 목록 | §5.1 | `contracts/c1-approval-publication-and-identity-contract.json` → `run_identity`<br>`evidence/oidc-discovery-20261231.json` |
| 9 | 별도 실행 메타데이터 출처 분리 | §5.2~5.3 | 같은 계약 → `metadata_source_separation`, `value_to_source_binding` |
| 10 | 서명 없는 승인 수락 조건 및 신뢰 한계 | §6 | 같은 계약 → `signature_and_unsigned_acceptance` |

---

## 2. C1R1-N02 — 후보별 aggregate 4개 핀·상위 계획 digest·ID 대응

### 2.1 R4 원문에서 확인한 후보별 aggregate 4개 핀

출처: `downloads/iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json` (`targets[]`와 `approval_record_skeleton_not_issued.authorized_candidates[]` 두 곳에서 동일값 확인).

| 순서 | C1 논리 ID | R4 `candidate_id` | `frozen_candidate_id` | 기대 건수 | `aggregate_sha256_pin` (R4 원문) | R4 줄 |
|---:|---|---|---|---:|---|---|
| 1 | `runtime` | `runtime` | `runtime_v0284` | 296 | `3a349c05df097313f7d4b7a0c8b932b5f2e1c7f269f206f17c5a864e492d4182` | L1263 / L1948 |
| 2 | `exec_adapter` | `adapter` | `exec_adapter_v011` | 128 | `654e28823ae372e4d06e0b2e6d436fb0252dc45c4c96231785a91ca962c889ff` | L1315 / L1953 |
| 3 | `durable_mailbox` | `mailbox` | `durable_mailbox_v013` | 130 | `5c7603bcd9449af97719dfffb5c9092fb6b0217191595de2c966a027c3d435c2` | L1383 / L1958 |
| 4 | `e2e_integration` | `e2e` | `e2e_integration_v012` | 109 | `9fc7e2ec9f8bea71a8fb440caab392bf703ac8990901908bb2662ea3c3340a39` | L1510 / L1963 |

- **`3a349c05…`의 정체**: R4 `targets[0]`(Runtime)의 단일 후보 aggregate다. R2-B에서 이 값은 `runtime` 항목에만 존재하며, **어떤 상위 계획 aggregate 필드에도 쓰지 않는다**.
- **오용 필드 폐기**: R1의 단일 스칼라 `plan_fields.candidate_aggregate_sha256`는 폐기(retired)했다. 대신 `candidate_aggregate_sha256_by_candidate`(4개 별도 필드)와 `candidate_roster_sha256`(순서 반영 전체 계획 aggregate)을 둔다.
- 각 후보의 `expected_id_list_sha256`·`source_results_sha256`·`command_pin_sha256`·`command_argv`·`exact_slot_keys`·`write_policy`도 roster 항목에 함께 묶었다(계약 `candidate_roster[]`).

| 순서 | `expected_id_list_sha256` | `source_results_sha256` | `command_pin_sha256`(canonical argv) |
|---:|---|---|---|
| 1 | `9b11c8db48defc79b39a71e765a023165e38ff8c1b31bdb261b5c95e7d582572` | `f5add676ccad7f3497ff6afe805ffb85de88ef4c3d092eef524d78f5b2623bf7` | `306285b4edc8e7983a7becd27ffc6f13b7f4aee89793fa3d79b396292ba856d4` |
| 2 | `113b067b1599e4ffc69585c8ca6011dc1bf2b86962c8e6cfbafda613beb0f3df` | `67072c88cec7b228e9ed4616fe21a5d90c478591829d1930f0b92a8b7a5baafe` | `1001640ebaf002adef3ea777774063502eeb07ea7147867e0a387e9370e815b9` |
| 3 | `6a14509b1a196f8321961eb3737f13861e582e8c42074c4762bebf4693746426` | `6d9202b765950de1d18fb51d601fb0fbdb0d1d3ed7373d68bccf925b99a17035` | `af03a7efb60cef05ec5a54bf9acc30bd7c68711b69f0f7bbb3c27fe8bdb38479` |
| 4 | `046e48f57655a9c1976062b45f02cb48c16e3cafde9024011c608c71cc0aa289` | `56f4f99f3d305c7b6633dde8925f30e9a76fcb9fe64e006988d0e714dd669658` | `bf5e07f88cb1c546aee6427b4a1c4d3d41b84eab1db7eb42a487911a15745b5f` |

- 4개 `command_argv`는 R4 `result_capture.command_draft`와 바이트 동일이며 R1 계약 `candidate_commands_and_slots[].command`과도 동일함을 기계 대조했다.
- `exact_slots` 12개는 R4 `approved_paths_proposed.exact_slots` 및 R1 계약과 동일함을 대조했다.

### 2.2 해시·ID 검증 근거

- R4 파일 자체 sha256 `9a96c147…222d7f`(78,727 B)와 R1 계약 sha256 `435abe49…1883d`를 실제 파일에서 재산출해 일치 확인.
- 4개 핀 각각이 R4 `targets[]`의 해당 후보 객체 안에 정확히 있고, `approval_record_skeleton_not_issued.authorized_candidates[]`의 동일 후보 핀과 일치함을 확인 → `evidence/candidate-aggregate-pins-verification.json`.

### 2.3 R4 후보 ID ↔ C1 논리 ID 1:1 대응

| C1 논리 ID | R4 후보 ID | 동결 후보 ID | 비고 |
|---|---|---|---|
| `runtime` | `runtime` | `runtime_v0284` | 동일 명칭 |
| `exec_adapter` | `adapter` | `exec_adapter_v011` | R1에서 명칭 차이 지적 → 대응 확정 |
| `durable_mailbox` | `mailbox` | `durable_mailbox_v013` | **R2에서 R4 원문 대응값 확정** |
| `e2e_integration` | `e2e` | `e2e_integration_v012` | **R2에서 R4 원문 대응값 확정** |

- 매핑은 코드에 하드코딩하지 않고 계약 `candidate_identity_mapping`을 단일 원천으로 사용한다. 알 수 없는 ID는 거부한다.

### 2.4 정규화와 상위 실행 계획 digest 정의

- **정규화 규격 `IAAS_C1_CANONICAL_JSON_V1`**: UTF-8(BOM 없음), `json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)` 직렬화 바이트에 SHA-256, 소문자 16진수. 자기 자신을 계산하는 필드는 preimage에서 제외한다. 해시 대상에 부동소수점은 넣지 않는다.
- **후보 roster digest (`candidate_roster_sha256`)**
  - preimage = 계약에 저장된 `candidate_roster` 배열(실행 순서 1→4, 각 원소의 모든 필드 포함).
  - 현재 계산값 = `509d10bbb465be84771da6de7ed0e551ee0711e829fa6c6bb8bcd2e374334c56`
  - 성격: R4 핀에서 바로 계산되는 설계 시점 값(`COMPUTED_DESIGN_VALUE_FROM_R4_PINS`). 순서가 반영된 "전체 계획 aggregate" 역할을 하며, 단일 후보 핀을 재사용하지 않는다.
- **상위 실행 계획 digest (`execution_plan_sha256`)**
  - 정의: `sha256(canonical_json(plan_record − {execution_plan_sha256, execution_plan_sha256_status}))`
  - 포함 범위(`plan_record_template` 18필드): `schema`, `execution_plan_id`, `execution_id`, `ordered_candidate_ids`, `candidate_aggregate_sha256_by_candidate`, `candidate_roster_sha256`, `candidate_command_pins`, `candidate_exact_slots`, `expected_test_ids`, `candidate_resource_limits`, `execution_order`, `failure_policy`, `retry_policy`, `approval_consumption_scope`, `binding_mode` 등.
  - **현재 값 `null`, 상태 `NOT_COMPUTED`**: `execution_plan_id`와 `execution_id`는 HK-D7 승인 발급 시 HK만 부여하므로 설계 단계에서 임의 값을 만들지 않는다.
  - 설계 참조 시험벡터(승인 바인딩 아님, `DESIGN_REFERENCE_ONLY_NOT_APPROVAL_BOUND`): 두 ID를 `null`로 둔 템플릿의 digest = `1998e09472a577a7c2eb59acac48521fcdf40c9a133208099863ca78e20eff5d`.
- **승인 바인딩 V2 (`EXECUTION_PLAN_V2`)**: `c1_binding_sha256 = sha256(canonical_json([approval_record_id, execution_id, approval_record_sha256, execution_plan_sha256, candidate_roster_sha256]))`. R1의 `approval_sha256`·단일 `candidate_aggregate_sha256`은 각각 공개된 Approval Payload 바이트 해시와 `candidate_roster_sha256`으로 대체된다.
- R1의 후보별 GO 상태·소유권·2단계 순서(`C1R1-N01/N03/N07`)는 R2-A 계약이 담당하므로 이 계약에서 재기술하지 않는다(충돌 방지).

---

## 3. C1R1-N04 — 구현 가능한 자격 분리·권한표·발급/실행 분리

### 3.1 GitHub 실제 지원 능력(공개 문서 읽기 전용 확인, 2026-12-31T06:42:24Z)

| 사실 | 내용 | 출처 |
|---|---|---|
| GF-01 | Fine-grained PAT는 **단일 사용자/조직**의 리소스로 한정되고, **특정 저장소로 제한**할 수 있고, **하나의 fine-grained 권한 집합**을 부여받는다 | GitHub Docs 개인 액세스 토큰 관리 (문서 sha256 `9f7c0b0b…e3ded`) |
| GF-02 | GitHub App installation token 생성 시 `repositories`/`repository_ids`로 접근 저장소를, `permissions`로 토큰 권한을 제한한다. 응답은 **그 토큰이 가진 하나의 권한 집합과 접근 저장소 목록**을 돌려주며 토큰은 **1시간** 후 만료 | GitHub Docs installation access token (문서 sha256 `0fe7da80…a1602`) |
| GF-03 | 따라서 **하나의 토큰에 저장소별로 서로 다른 권한 수준을 부여하는 기능은 없다**. `iaas-evidence`에는 write, `iaas-approvals`/`iaas-anchors`에는 read라는 단일 토큰 전제는 구현 불가 → **권한 경계별로 별도 자격**을 발급해야 한다 | GF-01·GF-02 API 형태 및 Astra C1R1-N04 지적 |
| GF-04 | `GITHUB_TOKEN`은 워크플로가 실행되는 저장소에만 유효하고 권한은 워크플로/job `permissions:`로 정해진다 | GitHub Docs workflow syntax (문서 sha256 `d88d5242…aee1`) |

### 3.2 자격별 권한표 (구현 가능)

| 자격 | `iaas-sim` | `iaas-evidence` | `iaas-approvals` | `iaas-anchors` | 보유 주체 |
|---|---|---|---|---|---|
| `GITHUB_TOKEN` (job-scoped) | contents: read, actions: read | 접근 없음 | 접근 없음 | 접근 없음 | Phase-1/Phase-2 job (후보 아님) |
| `CRED-EVIDENCE-WRITER` (fine-grained PAT) | 접근 없음 | **contents: read+write** | 접근 없음 | 접근 없음 | Phase-1 소비 job + Phase-2 root supervisor만 |
| `CRED-HK-READER` (fine-grained PAT) | 접근 없음 | 접근 없음 | **contents: read** | **contents: read** | Phase-1/Phase-2 검증 스텝(root supervisor)만 |
| 후보 프로세스 (`iaas_exec`) | 없음 | 없음 | 없음 | 없음 | 후보 프로세스 |
| HK 대화형 자격 (인간, 기계 자격 아님) | HK admin | HK admin | **HK 전용 write** | **HK 전용 write** | HK 본인 수동 게시만, VM·secret 미탑재 |

- 각 기계 자격은 **하나의 저장소 범위 + 하나의 균일 권한 집합**만 가진다. `CRED-EVIDENCE-WRITER`는 `iaas-evidence` 외 3개 저장소에 **접근 자체가 없다**(404).
- **역할 대응(Astra §4.6 표)**: 실행 코드 읽기=`GITHUB_TOKEN`(iaas-sim R) · 원장·증거 쓰기=`CRED-EVIDENCE-WRITER`(iaas-evidence RW) · 승인·앵커 읽기=`CRED-HK-READER`(approvals/anchors R) · 제품 후보=자격 없음 · HK 승인 주체=`HK_OPERATOR_INTERACTIVE`(HK 전용 write, 인간 대화형 세션만).
- **방침 변경 고지**: R1의 “기계 자격 1개” 방침을 권한 경계별 복수 자격으로 변경한다. 이 방침 변경·신규 자격 발급·저장소 2개 생성·secret 등록은 모두 HK의 명시 결정 사항이다(계약 `prior_policy_change_notice`).
- **만료·회수**: fine-grained PAT `expires_at_utc ≤ min(valid_window.end_utc + 24h, 7일)`, 선호 24시간. HK-D7 승인 발급 후에만 생성. 최종 수락 커밋 또는 차단/중단 직후 HK가 회수하고 회수 기록을 DG-6 종료 증거에 남긴다. `GITHUB_TOKEN`은 job 종료 시 자동 무효.
- **보관**: `CRED-*`는 `iaas-sim` 저장소 secret(HK admin만 생성·수정)으로만 보관, 마스킹, 저장소 파일·원장·증거·승인 원본·로그에 원문 기록 금지. 후보 env에는 토큰·OIDC·Actions 변수를 주입하지 않는다.
- **대안(GitHub App, 별도 HK 결정)**: 반드시 **앱 2개**로 분리(`C1 Evidence Writer App`=iaas-evidence 한정 write / `C1 HK Reader App`=approvals+anchors 한정 read). 앱 private key는 VM·secret에 두지 않고 HK가 외부에서 각 phase용 1시간 토큰을 발급한다. 1시간 창이 2단계 사람 개입 간격을 못 덮으면 기본안(fine-grained PAT)을 사용한다. 단일 앱/토큰에 혼합 권한 금지.

### 3.3 자격 발급 주체와 실행 주체 분리 규칙

| 역할 | 주체 |
|---|---|
| 자격 발급자 | **HK(조직 owner)** — GitHub UI/오프라인 수동만 |
| 자격 보관소 | `iaas-sim` Actions 저장소 secret (HK admin만 기록) |
| 자격 소비자 | Phase-1 job / Phase-2 root supervisor / 검증 스텝 |
| 실행 주체 | 서명된 OIDC claim이 증명하는 워크플로 run 신원 + job; 제품 후보 `iaas_exec` uid(자격 0) |
| 검증 관찰자 | HK/Astra 읽기 전용 독립 검증자 |

- **SEP-01**: 실행 VM은 자격 발급 능력을 갖지 않는다 — org owner 토큰, App private key, `admin:org`, `secrets: write`, `actions: write`, `workflows: write`, classic PAT 모두 0.
- **SEP-02**: `GITHUB_TOKEN`은 GitHub Actions 플랫폼이 발급하며 최대 권한은 pinned workflow SHA의 `permissions:`가 고정한다. job이 자기 토큰 권한을 확장할 수 없다.
- **SEP-03**: `id-token: write`는 run 신원 JWT 요청만 허용하며 저장소 쓰기·자격 발급 능력이 아니다. C1에는 이를 자격으로 교환하는 신뢰 정책이 없다.
- **SEP-04**: `CRED-*`는 HK 수동 생성만 가능. 어떤 스크립트도 생성·조회·반출하지 못하며 원문은 파일·증거·로그에 남지 않는다.
- **SEP-05**: Phase-1은 소비·PRE-B용으로 `CRED-EVIDENCE-WRITER`+`CRED-HK-READER`, Phase-2는 앵커/PRE-B 검증용 `CRED-HK-READER`와 root supervisor 한정 `CRED-EVIDENCE-WRITER`만 보유. 후보에는 어느 것도 전달되지 않는다.
- **SEP-06**: supervisor가 필요 시 root 전용 0600 파일로만 자격을 두고, 후보는 화이트리스트 env로 기동한다(토큰·OIDC·Actions 변수 제거).
- **SEP-07**: job 종료로 일회성 VM이 소멸하며 HK가 PAT 2종을 회수·기록한다. 만료·회수된 토큰 재사용 금지.
- **SEP-08**: 자격·secret·저장소 생성 변경은 전부 HK 결정 사항이며 이 문서는 아무것도 발급하지 않는다.
- **SEP-09**: 기계 자격은 `iaas-approvals`/`iaas-anchors`에 쓸 수 없다. 이것이 `APPROVAL_CHANNEL_ISOLATION`의 기술적 근거다.

**실효 권한 검증(읽기 전용, 비파괴)**: 각 자격으로 `GET /repos/{owner}/{repo}`를 호출해 응답의 `permissions` 객체와 상태코드·원문 바이트 해시를 기록한다. 기대값은 `CRED-EVIDENCE-WRITER`: iaas-evidence 200 `push=true`, approvals/anchors/sim 404 · `CRED-HK-READER`: approvals·anchors 200 `push=false`, evidence/sim 404 · `GITHUB_TOKEN`: iaas-sim 200 `push=false`, 나머지 404. 쓰기 프로브는 금지한다. 여기에 발급자 분리·발급 키 미노출·후보 자격 0(후보 컨텍스트 env/파일 접근 관찰)·자격 만료 및 회수 기록 검증을 합쳐 7개 검증 항목을 계약 `effective_permission_verification`에 명시했다.

**HK 결정 대기(이 문서가 승인하지 않음)**: `iaas-approvals`·`iaas-anchors` 저장소 생성, fine-grained PAT 2종(또는 App 2개) 발급, `iaas-sim` secret 등록, Actions 활성화·워크플로 권한 설정. 미승인 시 `APPROVAL_ANCHOR_INDEPENDENCE=NOT_ESTABLISHED`·`EXECUTOR_INDEPENDENCE_VERIFIED=false`·`EXECUTION=BLOCKED`.

---

## 4. C1R1-N05 — 비순환 승인·앵커 게시 구조

### 4.1 승인 3객체와 게시 순서

| 객체 | 저장소/경로 | 담는 것 | 담지 않는 것 |
|---|---|---|---|
| **Approval Payload** `IAAS_C1_APPROVAL_PAYLOAD` | `iaas-approvals/approvals/<id>/payload.json` (HK 전용 write) | 승인 의사·계획 바인딩·범위·유효 창·`pre_a_evidence_sha256`·`approved_by=HK` | 자기 파일 해시, 자기 커밋 SHA, 영수증·링크 참조 |
| **Approval Publication Receipt** `IAAS_C1_APPROVAL_PUBLICATION_RECEIPT` | `iaas-approvals/approvals/<id>/publication-receipt.json` (HK, payload **다음 커밋**) | `approval_record_sha256`(payload 원문 바이트 해시), `approval_record_commit_sha`(payload를 처음 추가한 커밋), `published_by_actor`, `published_at_utc`, `payload_path`, blob OID | 자기 영수증 해시, 자기 커밋 SHA |
| **Approval Link** `IAAS_C1_APPROVAL_LINK` | `iaas-evidence/links/<id>.json` | payload 참조·영수증 참조·`execution_plan_sha256`·`candidate_roster_sha256`·`pre_a_evidence_sha256` | 자기 링크 해시/커밋(권위 없음, PRE-B가 재계산 검증) |

**순서**: ① 계획·PRE-A digest 고정 → ② payload 게시(커밋 `C_p`) → ③ `approval_record_commit_sha=C_p`, `approval_record_sha256=sha256(payload bytes)` 외부 확정 → ④ 영수증 게시(커밋 `C_r`, `C_p`의 자손) → ⑤ link 커밋(`C_l`) → ⑥ PRE-B 독립 검증 → ⑦ 소비 기록이 이미 고정된 link/영수증 digest만 참조.

- **불변 규칙**: 게시된 payload·영수증은 수정하지 않는다. 자기 커밋 SHA를 채우려고 원본을 다시 커밋/amend/force-push 하는 방법을 금지한다. 정정은 새 `approval_record_id`로 대체 발행하며 이전 레코드는 철회 등록부(`revocations/<id>.json`, HK 전용)로 표시한다.
- **DAG**: `plan_digest → payload → {receipt, link}` + `receipt → link → consumption_record`. 역방향 간선 0, cycle 0.

### 4.2 19개 의미상 바인딩 필드의 위치(물리적 단일 파일 전제 제거)

| # | R1 필드 | 소유 객체 | 실제 필드 |
|---:|---|---|---|
| 1 | `approval_record_sha256` | Publication Receipt | `approval_record_sha256` = payload 원문 바이트 sha256 |
| 2 | `approval_record_id` | Payload + Receipt + Link | `approval_record_id` (HK가 게시 전 부여) |
| 3 | `approval_record_commit_sha` | Publication Receipt | `approval_record_commit_sha` = payload를 처음 추가한 커밋 |
| 4 | `approval_status=APPROVED` | Payload | `approval_status` |
| 5 | `fixture_only=false` | Payload | `fixture_only` |
| 6 | `ledger_consumable=true` | Payload | `ledger_consumable` |
| 7 | `execution_plan_sha256` | Payload | `execution_plan_sha256` (§2.4 정의) |
| 8 | `ordered_candidate_ids` | Payload | 4후보 고정 순서 |
| 9 | `candidate_aggregate_sha256` | Payload | **형태 변경**: `candidate_aggregate_sha256_by_candidate`(4핀) + `candidate_roster_sha256` |
| 10 | `candidate_command_pins` | Payload | 후보별 `command_pin_sha256` |
| 11 | `candidate_exact_slots` | Payload | 12 슬롯 |
| 12 | `candidate_resource_limits` | Payload | 자원 한도·후보별 write_policy |
| 13 | `execution_id` | Payload | HK 부여 |
| 14 | `valid_window` | Payload | `starts_at_utc`/`ends_at_utc` |
| 15 | `revocation_status` | Payload | 발급 시점 스냅샷 `NOT_REVOKED_AT_ISSUANCE`; PRE-B·GO 직전 철회 등록부 최신 재확인 |
| 16 | `reuse_prohibited` | Payload | `true` |
| 17 | `authorized_actions` | Payload | `["INDEPENDENT_OFFLINE_EXECUTION"]` |
| 18 | `pre_a_evidence_sha256` | Payload | 독립 검증된 PRE-A 증거 digest |
| 19 | `approved_by` | Payload | `HK` (게시 행위자 신원은 영수증 `published_by_actor`) |

### 4.3 PRE-B 재계산 순서(요약)

1. payload·영수증·link를 **pin된 커밋 SHA**에서 읽는다(브랜치 HEAD만 보지 않음). 영수증 커밋이 payload 커밋의 자손이고 각 파일을 처음 추가한 커밋인지 확인.
2. payload 바이트 해시·커밋이 영수증 값과 일치하는지 재계산.
3. payload 필수값(4~6, 16, 17, 19)과 계획 digest·roster digest 재계산 일치 확인.
4. 유효 창·철회 등록부 부재·미소비(원장·앵커) 확인.
5. 서명/무서명 규칙(§6) 적용 후 PRE-B 결과 레코드(원문 응답 해시 포함) 기록. 불일치·미확인은 `BLOCKED`.

### 4.4 비순환 앵커: Payload → Publication Receipt

| 객체 | 경로(`iaas-anchors`, HK 전용 write) | 내용 |
|---|---|---|
| **Anchor Payload** `IAAS_C1_INDEPENDENT_CHECKPOINT` | `checkpoints/<ledger_instance_id>/<seq>-<anchor_id>.json` | `anchor_id`, `anchor_seq`, `anchor_kind`, 10개 의미 필드(`ledger_instance_id`·`genesis_commit_oid`·`ledger_epoch`·`last_trusted_head_oid`·`last_trusted_event_seq`·`latest_consumption_receipt` 객체·`approval_consumption_digest`·`independent_checkpoint_ref`·`recovery_authority`·`recovery_status`), `previous_checkpoint_ref`, `issued_by_actor`, `issued_at_utc` |
| **Anchor Publication Receipt** `IAAS_C1_ANCHOR_PUBLICATION_RECEIPT` | `checkpoints/<ledger_instance_id>/<anchor_id>.publication-receipt.json` | `anchor_payload_path`, `anchor_payload_sha256`, `anchor_payload_bytes`, `anchor_payload_git_blob_oid`, `anchor_payload_commit_sha`, `published_by_actor`, `published_at_utc`, `previous_receipt_sha256`, `receipt_sequence` |

- **R1 자기참조 정정**: R1에서 anchor 레코드 안에 있던 `checkpoint_commit_sha`를 payload에서 제거하고 영수증의 `anchor_payload_commit_sha`로 옮겼다. `independent_checkpoint_ref`는 `iaas-anchors://checkpoints/<ledger_instance_id>/<anchor_id>`라는 **논리 URI(해시 아님)**로 정의했고, 이전 체크포인트 참조는 별도 `previous_checkpoint_ref`(이전 영수증의 이미 고정된 해시·커밋)로 분리했다. `latest_consumption_receipt`는 이미 고정된 소비 영수증 참조 객체다.
- Anchor payload 금지 필드: `checkpoint_commit_sha`, `anchor_payload_sha256`, `anchor_payload_commit_sha`, `publication_receipt_sha256`, `receipt_commit_sha`, `next_checkpoint_ref`, `self_commit_sha`. 영수증 금지 필드: `receipt_sha256`, `receipt_commit_sha`, `own_commit_sha`.
- 소비자 검증 V1~V7: 영수증에서 `anchor_seq` 최신을 찾고 pin된 커밋에서 payload/영수증을 읽어 자손 관계·최초 추가 커밋·바이트 해시·메타 일치·`anchor_seq` 단조·이전 참조 일치를 확인한 뒤 R1의 R3~R5·G1~G3 검증을 수행한다. 실패 시 `ROLLBACK_SUSPECTED`/`INTEGRITY_FAILURE` → 차단, HK 전용 복구.
- A0(genesis, seq 0)·A1(소비 후, 필수)·A2(후보 영수증 후)·A3(최종)의 정확한 시점·소유권 연결은 R2-A 계약 담당이며, 이 계약은 비순환 게시 구조만 고정한다.
- 서명은 선택(별도 `.sig` 파일, 원문 바이트 대상). 무효 서명은 `BLOCKED`. 없는 서명은 승인과 동일한 HK 전용 채널 격리 근거가 있을 때만 허용한다.

---

## 5. C1R1-N08 — OIDC 공식 지원 claim과 실행 메타데이터 출처 분리

### 5.1 GitHub Actions 공식 지원 OIDC claim 목록

출처: `https://token.actions.githubusercontent.com/.well-known/openid-configuration` 읽기 전용 조회(2026-12-31T06:42:24Z), 원문 보관 `evidence/oidc-discovery-20261231.json` (1,217 B, sha256 `c3fba014c6fc3be9f3950c3ce883ceb2670d586dd2efbfec9342d49bef33516b`). `issuer=https://token.actions.githubusercontent.com`, `RS256`.

`claims_supported` **36개**:
`sub, aud, exp, iat, iss, jti, nbf, ref, sha, repository, repository_id, repository_owner, repository_owner_id, enterprise, enterprise_id, run_id, run_number, run_attempt, actor, actor_id, workflow, workflow_ref, workflow_sha, head_ref, base_ref, event_name, ref_type, ref_protected, environment, environment_node_id, job_workflow_ref, job_workflow_sha, repository_visibility, runner_environment, issuer_scope, check_run_id`

| R1 필수 15 claim | 공식 목록 | R2-B 처리 |
|---|---|---|
| `iss, aud, repository, repository_id, repository_owner_id, workflow_ref, workflow_sha, ref, run_id, run_attempt, actor, event_name, iat, exp` (14개) | 확인 | **필수 OIDC claim 14개로 유지** |
| `triggering_actor` | **없음** | **필수 OIDC claim에서 제거**. workflow run REST API 메타데이터에서만 취득. 없으면 `UNKNOWN/null`, 절대 지어내지 않음 |

- 공식 OIDC 참조 문서(`.../actions/reference/security/oidc`, 문서 sha256 `1e3e52b6…6fc18`)에도 `triggering_actor`가 없고, workflow runs REST 문서(`.../rest/actions/workflow-runs`, 문서 sha256 `53c31dbb…37fda`)의 run 객체에 `triggering_actor`가 있음을 확인했다.
- `aud`는 워크플로가 지정하는 audience(기본은 저장소 owner URL)로 DG-2에서 읽기 전용으로 확정해 고정한다. `repository_id`·`repository_owner_id`도 DG-2 값으로 고정한다. (실제 값은 아직 미관측)

### 5.2 실행 메타데이터 출처 분리

| 출처 | 운반체 | 서명 주체 | 신뢰 등급 | 사용 값 |
|---|---|---|---|---|
| `SRC-OIDC` | Actions OIDC JWT (`id-token: write`), issuer JWKS로 RS256 서명 검증 | GitHub OIDC issuer | 서명된 플랫폼 토큰 | 14개 run 신원 claim. 원문 토큰 장기 보관 금지(claim 요약·해시만) |
| `SRC-WF-API` | `GET /repos/{owner}/{repo}/actions/runs/{run_id}` (job `GITHUB_TOKEN` `actions: read` 또는 독립 검증자 읽기) | GitHub 플랫폼 API(TLS), **OIDC 서명 아님** | 플랫폼 API 메타데이터 | `triggering_actor`, `actor` 교차확인, `event`, `path`, `head_sha`, `head_branch`, `run_started_at`, `status`, `conclusion` |
| `SRC-HK-APPROVAL` | Approval Payload·Publication Receipt·철회 등록부 | HK 전용 채널(선택 서명) | HK 채널 증거 | `approved_by`, 범위, 유효 창, 계획 바인딩 |
| `SRC-LEDGER-EXEC` | 실행자가 기록한 원장 행·영수증 | 실행자 쓰기 자격(자기 기록) | 실행자 자기 기록 | `execution_id`, 소비 커밋, Phase-1/2 run identity — OIDC/API와 교차확인 없이는 신원 증명 아님 |

- **교차확인 예**: `run_id`·`run_attempt`는 OIDC claim = API 응답 = 원장 기록 3자 일치해야 한다. `actor`는 OIDC와 API가 일치해야 한다. `triggering_actor`는 API에만 존재하므로 **인증 근거가 아니라 실행 문맥**으로만 기록한다. API에서 값을 못 얻으면 `UNKNOWN/null`과 실패 사유를 기록한다.
- API 응답은 원문 바이트·sha256·`retrieved_at`·ETag를 저장하고, 실행 후 HK/Astra가 독립 재조회해 비교한다.
- 다른 출처의 값이 OIDC 서명에 포함됐다고 간주하지 않는다. API 메타데이터를 OIDC 서명 claim으로 표기하지 않는다.

---

## 6. 서명 없는 승인 수락 조건 및 신뢰 한계

### 6.1 PRE-B 판정 규칙

| 상태 | PRE-B 결과 |
|---|---|
| 서명 있고 유효 | `approval_signature_status=VERIFIED` |
| **서명 없음** | `approval_signature_status=SIGNATURE_NOT_VERIFIED`; 아래 U01~U08 전부 충족 시에만 `authenticity_decision=ACCEPT_UNSIGNED_WITH_CHANNEL_ISOLATION`, 하나라도 미충족/미확인이면 `BLOCKED` |
| 서명 있으나 무효 | `BLOCKED` |
| 서명 상태 불명 | `NOT_VERIFIED` → `BLOCKED` |

### 6.2 서명 없는 승인 수락 조건 (전부 충족 + 독립 확인 기록 필수)

| ID | 조건 | 증거 | 미충족 시 |
|---|---|---|---|
| U01 | `iaas-approvals`는 HK 전용 write: HK 외 협업자 0, write 팀 0, deploy key 0, Contents write 권한 App 설치 0 | 읽기 전용 API 스냅샷(응답 해시) + 독립 검증 기록 | BLOCKED |
| U02 | 어떤 기계 자격도 `iaas-approvals`에 쓰지 못함(R2-B 자격표의 실효 권한 검증: writer는 404, reader는 push=false, write PAT/App 인벤토리 없음) | 실효 권한 검증표 | BLOCKED |
| U03 | payload 커밋 author·committer가 HK 계정이고 수동 대화형 게시 채널(워크플로·봇 아님) | commits API 원문 + receipt | BLOCKED |
| U04 | 게시 무결성: 영수증 해시·커밋이 payload 바이트·커밋과 일치, 영수증 커밋이 payload 커밋의 자손, payload 이후 무변경 | PRE-B P1~P3 재계산 | BLOCKED |
| U05 | 시간 정합: 커밋 시각이 `valid_window` 안, PRE-A 독립 검증 시각 이후, 소비 전·만료 전 | GitHub 커밋 시각·PRE-A 검증 시각·소비 시각 | BLOCKED |
| U06 | payload 의미 완전성(§4.2 19의미) 및 계획·roster digest 재계산 일치 | PRE-B P4~P6 | BLOCKED |
| U07 | 철회 없음·미소비(철회 등록부 부재, 원장 소비 경로 부재, 앵커 소비 영수증에 동일 승인 없음) | 원장·앵커 읽기 결과 해시 | BLOCKED |
| U08 | `APPROVAL_CHANNEL_ISOLATION_VERIFIED=true`가 U01~U04 근거 해시를 인용하는 독립 검증자 레코드이고 소비 전 시각이다. 커밋 귀속만으로 추론하지 않는다 | 채널 격리 검증 레코드 | BLOCKED |
| U09 | 결과 매핑: 무서명 + U01~U08 참 → `SIGNATURE_NOT_VERIFIED` + `ACCEPT_UNSIGNED_WITH_CHANNEL_ISOLATION`; 아니면 BLOCKED | PRE-B 결과 레코드 | BLOCKED |
| U10 | 자동 승격 금지: 채널 격리가 `VERIFIED`로 승격하지 않는다 | 원장 상태 필드 | BLOCKED |

### 6.3 신뢰 한계(정직 표기)

1. **서명 없는 승인은 HK가 직접 승인 의사를 형성했다는 암호학적 증명이 아니다.** GitHub 계정 보안(MFA), 저장소 권한 강제, TLS/API 무결성, 독립 채널 격리 기록에 의존한다.
2. **HK 계정 탈취·오용** 시 무서명 payload는 진본과 구분할 수 없다. 부인·철회로 사후 인지할 뿐 부인방지(non-repudiation)는 없다.
3. Git author/committer 메타데이터는 위조 가능한 메타데이터이며 GitHub 검증 배지는 이메일 도메인/키만 증명하고 승인 행위 자체를 증명하지 못한다.
4. Free private 플랜에서는 브랜치 보호/ruleset을 가정하지 않는다. `iaas-approvals` 안의 이력 재작성은 HK write 자격 보유자에 한해 **탐지**되며 **예방**은 확립되지 않는다(PRE-B 결과·link·원장에 고정된 해시로 사후 탐지).
5. **1인(HK) 역할**: 승인자·조직 관리자·증거 보관자 겸임 → 인간 사이의 직무 분리는 없다. 분리는 기계 자격과 인간 채널 사이에서만 강제된다.
6. 서명은 선택적 강화이며, 무서명 수락이 신뢰 등급을 `VERIFIED`로 올리지 않는다(`SIGNATURE_NOT_VERIFIED` 영속).
7. GitHub 플랫폼 정확성(OIDC 발급자·Actions secret·RBAC·감사)을 가정한다. 플랫폼 침해·내부자는 이 계약의 보호 범위 밖이다.
8. 신뢰 시각은 GitHub 커밋 메타데이터/API·OIDC `iat/exp`이며 VM 로컬 시계는 보조 자료다.
9. OIDC 서명 claim은 run 신원만 증명한다. `triggering_actor` 등 workflow run API 메타데이터는 플랫폼 보고값일 뿐 OIDC 서명 claim과 동등 취급하지 않는다.
10. 이 계약은 승인·자격·저장소·실행 권한을 발급하지 않는다(`approval_issued=false`).

---

## 7. 검증 결과·경계·한계

| 검증 | 결과 |
|---|---|
| 4후보 aggregate·expected ID 목록 해시·source results 해시·argv·슬롯을 R4 원문 바이트와 대조 | 일치(자체 검사 스크립트 `tools/verify_r2b.py` → `evidence/r2b-selfcheck-results.json`) |
| R1 계약과 동일 항목(argv·12슬롯·19필드 목록) 대조 | 일치 |
| `3a349c05…`가 상위 계획 aggregate로 쓰인 곳 | 0건(Runtime 항목에만 존재) |
| 자체 재계산: `candidate_roster_sha256`, `command_pin_sha256`, 템플릿 시험벡터 | 일치 |
| OIDC discovery `claims_supported` 36개에 `triggering_actor` 부재 | 확인(로컬 보관 원문으로 재확인) |
| 비순환 구조: 금지 자기참조 필드 0, DAG cycle 0 | 통과 |
| 19개 의미 바인딩 매핑이 R1 19필드 전부 포함 | 19/19 |
| 자격표: approvals/anchors write 자격 0, 후보 자격 0, 단일 토큰 저장소별 상이 권한 0 | 통과 |
| 905엔트리 보존 before/after | 905엔트리 / 44,750,230 B, changed/missing/added 0/0/0 |
| `SHA256SUMS.txt` + `sha256sum -c` | OK |
| 민감정보 스캔 | `PASS_0_HITS` |

**R2-B 범위 밖(다른 작업 단위)**: R2-A(C1R1-N01·N03·N07 — 실행 순서·원장 종결·후보 GO·소유권), R2-C(C1R1-N06·N09 — 입력 manifest 경로·PRE-A 안전 경로). R2-B 산출물은 두 작업의 계약 파일을 대체·수정하지 않는다.

**수행하지 않은 것**: 외부 저장소 변경·커밋·push·자격 발급·저장소 생성·secret 등록·Actions 활성화·프로브·PRE-A 실측·제품 실행 **0회**. 공개 OIDC discovery/GitHub Docs 읽기 전용 조회만 수행(변경 0). 실제 조직 권한 상태·실제 PAT/App·실제 OIDC 토큰은 미관측이며 DG-2/PRE-B에서 확인할 사항이다.

```text
CASE = IAAS-C1-REMEDIATION-DESIGN-PILOT-021
WORK_UNIT = IAAS-C1-REMEDIATION-DESIGN-01-R2-B

APPROVAL_ISSUED = false
HK_D7_ISSUANCE_AUTHORIZED = false
REAL_663_EXECUTION_AUTHORIZED = false
REAL_EXECUTION_LAYER_READY = false
PRE_A = NOT_RUN
REAL_663 = NOT_RUN
EXECUTION = BLOCKED
D03_ISOLATED = true
D03_MIXED = false
```

**산출물 목록**: 이 문서 · `contracts/` 4종 · `evidence/candidate-aggregate-pins-verification.json` · `evidence/oidc-discovery-20261231.json` · `evidence/r2b-selfcheck-results.json` · `evidence/preservation-905-{before,after,comparison}.json` · `evidence/sensitive-scan-result.json` · `06-R2-B-TRACEABILITY.json` · `tools/` · `SHA256SUMS.txt`
