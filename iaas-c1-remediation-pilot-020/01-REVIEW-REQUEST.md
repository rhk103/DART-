# 01 — IAAS C1 보완형 환경·PRE-A 설계 (`IAAS-C1-REMEDIATION-DESIGN-01`) 독립 기술 검토 요청서 (`IAAS-C1-REMEDIATION-DESIGN-PILOT-020`)

- 케이스 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-020` · 파일럿 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-020` · 작업 단위(제안): `IAAS-C1-REMEDIATION-DESIGN-01` — **C1 보완형(`rhk103-iaas-lab`) 환경·PRE-A 28개 전제조건 설계 4문서(원본 5파일, 181,824 B)** 독립 설계 검토 의견 요청
- 검토 단계: **C1 보완형 설계 스레드 round 1** — `IAAS-BRIDGE-01` 실행 브릿지 스레드(Round 10 `PASS`로 종결)의 연장 라운드가 아니며, `READINESS-01`·`EL-R1`·`D-03`과도 별개입니다.
- 기준선: `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 **`PASS`**(Handover v14.10, 2026-12-30 23:03:48 KST; 회신 원문 110,494 B, sha256 `1dda2dff91af8a03f4d3a42f33978871409d1a8a08505ba9074cd534442fe15f`) · C1 판정 **`C1 = PARTIAL`**(`IAAS-C1-REVIEW-V139`, Handover v13.9; 회신 원문 48,230 B, sha256 `2006dfbe092d1fbfca7f5fa94565b6f76d7a9651cc100a7db62e8aeb622711b7`) · HK 직접 승인 **`#180228`**(2026-12-31 00:01:37 KST — "① C1 보완형(rhk103-iaas-lab) 환경·PRE-A 전제조건 설계 착수") · HK **`#180280`**(2026-12-31 00:16:49 KST — "① rhk103/DART-에 IAAS Pilot-020으로 게시해 Astra 설계 검토 받기")
- 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=False`** · **`PRE_A=NOT_RUN`** · **`EXECUTION=BLOCKED`** · **실제 제품 663건 `NOT_RUN`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`**
- 생성: 2026-12-30T15:36:27Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-722cb48138b3ae638409b5a2061419ff` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `c1-remediation-design/` **5파일**(설계 문서 4 + 원본 `SHA256SUMS.txt`)은 `/workspace/downloads/iaas-c1-remediation-design-20261231/` 원본 **바이트 그대로**입니다(원본 `c1-remediation-design/SHA256SUMS.txt` 4/4 OK·자기 제외; 상위 `SHA256SUMS.txt` 7/7 OK = 제어 2파일 + `c1-remediation-design/` 5파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `c042f4596c84daa2f94558a6fa722a8d587bede3`(현재 `main` HEAD = `D-03 P2-R11` 게시 커밋, `D-03` 테마·이 게시와 무관·무수정)이며, 직전 IAAS 게시물은 `iaas-bridge-01-r8-1-pilot-019/`(커밋 `5773d6b64f75a1cf2f495031ee9e2eba99127dab`, `parent_iaas_commit`, `IAAS-BRIDGE-01-R8.1-PILOT-019` round 10 `PASS`)입니다. 이번 커밋은 새 폴더 `iaas-c1-remediation-pilot-020/`만 추가하고 기존 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. HK `#180228`(C1 보완형 설계 착수)과 HK `#180280`(Pilot-020 게시)에 따라, `C1 = PARTIAL`이 지적한 **5대 미충족 항목**의 보완 설계, **`PRE-A` 28개 전제조건 체크리스트**, **`HK-D1~D7` 결정 게이트(제안 `DG-1~DG-6`)**를 담은 설계 패키지의 **독립 기술 검토 의견**을 요청합니다. 이 요청은 승인 발급·실제 제품 실행·게이트 승격을 요청하지 않습니다.
2. 특히 아래 **10가지 핵심 검토 항목**(`focus_reviews`)을 중점 확인해 주세요: ① **영속 원장 설계**(`persistent_ledger_cas_design_review` — 일회성 GitHub-hosted VM과 함께 소멸하는 C1에서 `rhk103-iaas-lab/iaas-evidence` `ledger/v1` orphan 브랜치 + `expectedHeadOid` CAS 커밋으로 단일사용·원자성·영속성을 확보한다는 권고안 L-A가 BRIDGE-01 R8.1 `bridge_ledger.py`(102,133 B, `71134749…`)의 계약(영속 위치 비임시 강제·`approval_record_id` PK 단일사용·`approval_sha256`/`binding_sha256` 바인딩·append-only 트리거·재초기화 거부·fail-closed·`recover()` 무자동재개·별도 `final_acceptance` 행)을 실제로 만족할 수 있는지, `approvals/<approval_record_id>.json` 1회용 파일 + `events.jsonl` 해시 체인 + `createCommitOnBranch`/`PATCH refs force=false` CAS가 동시 소비 1명만 성공시킨다는 주장의 허점, 실패·응답 유실 시 fail-closed가 충분한지, 권고 L-A vs 차선 L-B(`iaas-sim` 원장 브랜치 + `GITHUB_TOKEN`) vs 제외 L-C/L-D 비교가 타당한지), ② **`/workspace` 재현·4집합 분리**(`workspace_reproduction_and_4set_review` — 코드·래퍼·후보·슬롯·핀을 1바이트도 수정하지 않고 `runs-on: ubuntu-24.04` 고정 일회성 runner의 prepare 단계(`c1_prepare_workspace.py`)로 `/workspace` 레이아웃을 **동일 절대경로 문자열**로 재현한다는 원칙의 실현 가능성과 함정(기본 runner `/tmp` 비어 있지 않음 → `unshare -m` + 빈 tmpfs `/tmp` 필요, runner uid 1001 vs 원본 `owner_uid 1000`, `/usr/local/bin/python3.12` 준비, 소유자·`st_mode`·L1/L3), `PRESERVATION_SET`(526엔트리/24,682,815 B 보존만) · `EXECUTION_INPUT_SET` · `VERIFICATION_SET` · `EVIDENCE_OUTPUT_SET` 4집합 분리, 로컬 읽기 전용 합집합 **445엔트리 / 23,371,529 B**, `transplant_classification` 8클래스, ENV-V 30파일/50MB 예산과 제품 실행 예산 초안 ≤500엔트리/≤30,000,000 B의 타당성), ③ **권한 독립성**(`permission_independence_review` — HK 단독 org·`workflow_dispatch`만·최상위 `permissions: {}`·`iaas-evidence` `contents: write` 한정 fine-grained App/PAT 1개(단기 만료)·`concurrency` 단일·run identity/OIDC 증빙·증거 분리·개발자(Pickle) org 접근 0의 실제 분리 메커니즘과 1인(HK) 구조·토큰 유출·GitHub 의존 잔여 위험 표기의 정직성), ④ **HK 통제 증거 보관·`HK-D7` 게이트**(`hk_evidence_and_hk_d7_flow_review` — `iaas-evidence`의 `approvals/`·`evidence/<execution_id>/<run_id>-<run_attempt>/`·`anchors/` 구조, `evidence-record-v1`과 미관측 필드 `null` 유지, `HK-D1~D7` 현재 상태표와 C1 개정(HK-D2·HK-D6), `PRE_A → HK_D7_ISSUANCE → PRE_A_APPROVAL_LINK → PRE_B → DISPATCH` 단계 순서·`PRE_APPROVAL_FORBIDDEN_KEYS`·`REAL_IN_PLACE_MEASUREMENT` 독립 검증 경로 공백·PRE-B 2항목·`DISPATCH` 논리곱·취소/만료/재사용 금지가 BRIDGE-01 `bridge_phase_evidence.py` 계약과 정합적인지), ⑤ **L3 보호·격리·네트워크·자원**(`l3_isolation_network_resource_review` — L0~L3 스택과 L3 5상태 모델(`support_possibility`·`actual_enforcement`·`risk_acceptance`)·자동 승격 금지 불변조건, capability probe 후보(`sudo mount --bind -o ro`·`unshare -m`·`chattr +i`·Docker `:ro`), R8.1 `bridge_output_guard.py`(62,897 B, `d74bc715…`) 무수정 원칙과 C1 전용 신규 `c1_output_guard.py` 불변조건 매핑(허용 루트 `/workspace/downloads/iaas-real-exec-02`·`/workspace/.tmp/iaas_real_exec_02`, 보호 루트 하드 거부, `O_CREAT|O_EXCL|O_NOFOLLOW` + 개방 FD 재검증, 자동 삭제 포기 fail-safe, exit 0/2/78), 격리(`ubuntu-24.04` 일회성 VM·후보 4종 순차·`/tmp` 빈 tmpfs·Python `-I -B -S`), 네트워크 경계(`unshare -n` 또는 Docker `--network none` + AB-20 예외 승인), 자원 한도 템플릿 기준선과 `RLIMIT_FSIZE=0` 호환성 미해결 `C1-RV-N04`), ⑥ **`PRE-A` 28개 체크리스트 정합성**(`pre_a_28_checklist_alignment_review` — `EXEC-02-R1 gates-matrix.json`(schema `exec-02-r1.gates.1`, `2dbd14be…`)의 `pre_subphase=PRE-A` 28개와 `bridge_phase_evidence.py` `PRE_A_ITEMS` 28개의 ID·순서 일치, `PRE-B` 2개(`TR-GATE-02-PR-01`·`TR-GATE-05-PR-01`) 제외, 상태 집계 **`VERIFIED_READONLY` 4 · `NOT_RUN` 24 · PRE-A `SATISFIED` 0**·`all_blocks_dispatch=true`·C1 호스트 실측 필요 14·주담당 실행자 17/HK 7/Astra 4, `VERIFIED_READONLY` 4항목이 PRE-A `SATISFIED`가 아님을 명확히 한정한 표기의 적절성, BRIDGE-01 관측 계약 5필드·`pre_a_item_01..28_measurement`·미관측 sentinel 금지·`PRE_APPROVAL_FORBIDDEN_KEYS` 정렬), ⑦ **HK 결정 게이트 `DG-1~DG-6`**(`hk_decision_gates_review` — 6개 별도 승인 단위 분리, 각 게이트의 변경 범위·비용 `$0` 전제·롤백·중단 조건·선행 조건, 이 패키지가 승인을 요청하지 않는 것(663건·C2/C3·`rhk103/dart`·`D-03`·동결 수정·유료 자원)과 공통 중단·롤백 규칙의 충분성), ⑧ **`C2` 제외 근거·비용 `$0` 전제와 한계**(`c2_exclusion_cost_zero_review` — `C2`(자택 PC/WSL)가 2026-12-29 HK 결정("컴을 24시간 켜 둘 수 없음")으로 제외됐고 `C3` 신규 호스트는 미검토라는 범위 한정, 영속 원장 L-C/외부 호스트 제외의 논리적 연결, `$0` 근거(기존 Free 조직·GitHub-hosted standard runner 1 job ≤10분·실행 1회·matrix 0·자동 재시도 0·Git 저장소 커밋 보관·유료 API 0·`additional_charge_microusd=0`)가 **전제**이며 실제 과금 관측 불가(`actual_billing_microusd=null` 유지)·Actions/runner 정책/포함량 `UNCONFIRMED`·HK UI 재확인 전제·포함량 초과/정책 변경 시 과금 가능·HK 수작업 시간 불포함 한계가 충분히 표기됐는지), ⑨ **보존 905·경계**(`preservation_905_and_boundary_review` — `905엔트리 / 44,750,230 B` = 보존 870엔트리/42,368,874 B + R8.1 산출물 35파일/2,381,356 B, `changed 0 · missing 0 · added 0`, 설계 패키지 디렉터리는 905 기준선 밖 신규 산출물, 읽기 전용 설계로 외부 접속·SSH·GitHub API·push·설치·chmod·삭제 0회, `rhk103/dart`·`D-03` 미접촉, 실제 663건 `NOT_RUN`, `approval_issued=false`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED`), ⑩ **내부 정합성·해시 핀·수치 산술**(`internal_consistency_and_hash_pin_review` — `00-C1-ASSESSMENT-AND-DESIGN.md`·`01-PRE-A-28-CHECKLIST.{json,md}`·`02-HK-DECISION-GATE.md` 4문서 간 수치·ID·상태·해시 핀의 일관성(28항목=4+24, 905=870+35, 44,750,230=42,368,874+2,381,356, 445엔트리/23,371,529 B, HK 결정 참조 분포, 원문 핀 30행의 SHA-256, reply-raw 2종 핀, 래퍼 2종 핀 `3f5ba558…`/`e4319d90…`, R8.1 핵심 파일 핀), 미확인(`UNCONFIRMED`) 10항목 목록의 완전성과 과거 기록 인용을 현재 실측으로 오표기하지 않았는지).
3. 설계가 C1의 구조적 미충족을 실제로 메우는지, 숨은 전제·위험·결함·누락이 있는지 **원문 문서·수치·해시 핀 기준으로** 독립 검토해 주세요. 각 지적은 `CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED` 중 하나로 판정하고, 설계 영역별 판정은 `PASS`/`CONDITIONAL`/`FAIL`/`NOT_VERIFIED` 중 하나로 주세요.
4. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `design_assessment`(5대 보완 설계), `pre_a_checklist_review`, `decision_gate_review`, `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
5. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `c1-remediation-design/` 문서를 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 8파일 전체를 담은 **단일 원문 번들**(`all8.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격, 조직·저장소 설정 변경, 신규 자격 발급은 요청 범위가 아닙니다. 이 설계 패키지는 **승인 기록·환경 지정서·실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=False`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 HK가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-pilot-020/00-CASE-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-pilot-020/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (상위 체크섬, 7항목 = 제어 2 + `c1-remediation-design/` 5, 자기 제외·비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-pilot-020/SHA256SUMS.txt` |

### 1.2 `c1-remediation-design/` — C1 보완형 환경·PRE-A 설계 5파일 (원본 그대로, 181,824 B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-pilot-020/c1-remediation-design/<파일명>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `c1-remediation-design/00-C1-ASSESSMENT-AND-DESIGN.md` | 48,388 | `6d1d92db4d4592fead0be89e6b300b1a3fc4fae057578a44998593b28675ba93` | C1 보완형 설계 종합 문서 (5대 보완 항목 설계 §2·$0 근거·한계 §3·Phase 1~3 §4·UNCONFIRMED 목록 §5·보존 905 §6·참조 원문 핀 §7·검증 범위·한계 §8) |
| `c1-remediation-design/01-PRE-A-28-CHECKLIST.json` | 63,065 | `2d6ede1eaa787d83d17ba5ebb5347db677096136c629f58def7225868f29b0e9` | PRE-A 28개 체크리스트 기계용 JSON (record_type IAAS_C1_REMEDIATION_PRE_A_28_CHECKLIST·schema iaas-c1-pre-a-checklist.1·상태 집계 VERIFIED_READONLY 4/NOT_RUN 24·BRIDGE 관측 계약 정렬·28항목 상세) |
| `c1-remediation-design/01-PRE-A-28-CHECKLIST.md` | 52,178 | `0ecade0a9311179d63251868790427e9cd424c60e764a3efb17104043fc7ec72` | PRE-A 28개 체크리스트 사람용 MD (28항목 요약표·항목별 측정 방법·기대 값·중단 조건·롤백·C1 보완 사항·상태 집계·계약 정렬) |
| `c1-remediation-design/02-HK-DECISION-GATE.md` | 17,823 | `ade25c342501076a0abcc6da239b9511e370b5b929351d229861a76028520b39` | HK 결정 게이트 DG-1~DG-6 (승인 단위(제안)·변경 범위·롤백·중단 조건·HK-D1~D7 연결표·승인 요청하지 않는 것·공통 중단·롤백 규칙) |
| `c1-remediation-design/SHA256SUMS.txt` | 370 | `de144674831e72b4f53605ca6e454a79c20ada1eae72589f083b0358c4fe3bce` | c1-remediation-design 원본 4문서 체크섬 목록 (자기 제외, 비순환, 4/4 OK; 원본 그대로) |

### 1.3 먼저 읽을 순서 (권장)

1. `c1-remediation-design/00-C1-ASSESSMENT-AND-DESIGN.md` — C1 보완형 설계 종합 문서(5대 보완 항목 설계 §2, `$0` 근거·한계 §3, Phase 1~3 §4, `UNCONFIRMED` 목록 §5, 보존 905 §6, 참조 원문 핀 §7, 검증 범위·한계 §8)
2. `c1-remediation-design/01-PRE-A-28-CHECKLIST.md` + `01-PRE-A-28-CHECKLIST.json` — PRE-A 28개 전제조건 체크리스트(상태 집계, 항목별 측정 방법·기대 값·중단 조건·롤백·C1 보완 사항·BRIDGE 관측 계약)
3. `c1-remediation-design/02-HK-DECISION-GATE.md` — HK 결정 게이트 `DG-1~DG-6`(승인 단위·변경·롤백·중단 조건·HK-D1~D7 연결표·승인 요청하지 않는 것)
4. `c1-remediation-design/SHA256SUMS.txt` — 원본 4문서의 체크섬(자기 제외, 4/4 OK; 원본 그대로)

## 2. 설계 요약 — C1 보완형 5대 보완 설계

- **전제**: `C1 = PARTIAL`(조건부 재사용 후보, 현 상태로는 실행 불가). HK `#180228` 결정으로 **`C2`(자택 PC/WSL)는 제외**됐고, 이 설계는 **C1 보완형**만을 다룹니다. `C3` 신규 호스트는 미검토입니다.
- **C1 구조적 장점**: 전용 Free 조직 `rhk103-iaas-lab`(HK 단독 관리) · 일회성 GitHub-hosted VM · 추가 비용 `$0` 후보 · `D-03`과 분리.
- **현재 상태**: `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=false` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `real_product_execution_count=0` · 실제 663건 `NOT_RUN` · `C1_CURRENT_STATE=UNCONFIRMED`.
- **C1 기록 상태는 전부 `UNCONFIRMED`**: 이번 설계 작업은 외부 접속·GitHub API·SSH **0회**로, 12-26~27 화면·문서 기록 인용일 뿐 현재 실측이 아닙니다(§8).

| # | 미충족 항목 | 현 상태(C1) | 보완 설계(한 줄) |
|---:|---|---|---|
| ① | **영속 원장(Persistent Ledger)** | 일회성 runner VM과 함께 로컬 sqlite 원장 소멸 · runner 밖 영속 백엔드 없음 | **GitHub-native 영속 원장**: `rhk103-iaas-lab/iaas-evidence` 저장소의 orphan 브랜치 `ledger/v1`에 CAS 커밋 기반 단일사용 원장·해시 체인·HK 앵커 |
| ② | **`/workspace` 절대경로 의존** | 래퍼 2종 `/workspace` 참조 35·42회, `readonly_precheck.py` `WORKSPACE=/workspace`, 슬롯 12개 절대경로 | **코드·동결 자산 무수정**: C1 runner의 prepare 단계로 `/workspace` 레이아웃을 동일 문자열로 재현·격리하고 4집합 분리 반입 |
| ③ | **권한 독립성** | HK 단독 org·Pickle 앱 미공유 기록뿐 실제 증빙 0 | HK 단독 소유 org · HK 트리거 `workflow_dispatch` · 최소 권한 토큰 · 증거 저장소 분리 · run identity/OIDC 증빙 |
| ④ | **HK 통제 증거 보관** | `iaas-evidence` 비어 있음 · 자동 수신 0 · HK-D1~D7 미결 | `iaas-evidence` 커밋 기반 증거(`evidence-record-v1` + SHA256SUMS)·HK 앵커·`HK-D7` 승인 레코드 발급/연결(`PRE_A → HK_D7 → PRE_A_APPROVAL_LINK → PRE_B → DISPATCH`) |
| ⑤ | **L3 보호 전제조건** | L3 실측 0(`UNCONFIRMED`) · 네트워크 경계 미승인 · 자원 경계 미실측 | capability probe로 L3 가능성 실측 → 채택 또는 HK-D3 대안 위험 수용 · 신규 C1 output guard · 일회성 VM 격리(tmpfs `/tmp`·network namespace·자원 한도) |

- **최소 변경 묶음**: ⓐ 조직 설정 변경 1회(`iaas-sim` 한정 Actions 허용·hosted runner 정책 확인) ⓑ 신규 자격 1개(`iaas-evidence` `contents: write` 한정 fine-grained App/PAT, 실행 job에만 주입) ⓒ `iaas-sim`에 C1 워크플로·prepare/guard/ledger 어댑터 파일 추가(신규 커밋, 동결 R8.1 파일 무수정). 모두 HK 별도 승인 대상입니다.
- **작업 단계 Phase 1~3, 예상 왕복 5~8회**(Astra 정적 검토 라운드 기준; HK 승인·자원 대기 별도).

### 2.1 ① 영속 원장(Persistent Ledger) — 저장소·원자적 기록·백업/복구

**요구 계약(변경 금지 기준선 — BRIDGE-01 R8.1 `bridge_ledger.py`, 102,133 B, `71134749f1868173e8fc2046f1615f4fc81814d94213b9d2e8a8145c7ed3ecef`)**

- 원장은 실행별 임시 디렉터리·`/tmp`·보호 루트 **밖**의 실제 영속 저장소에 있어야 함(`NON_DURABLE_LEDGER_INSIDE_EXECUTION_TEMP_ROOT`·`NON_DURABLE_LEDGER_UNDER_TMP` 거부).
- 승인 1건 최대 1회 소비(PK `approval_record_id`) · 동시 소비 시 정확히 1명만 성공(`BEGIN IMMEDIATE` + PK) · 소비 기록은 프로세스 재시작·호스트 소멸을 넘어 생존.
- 무결성: 승인 내용 바인딩(`approval_sha256` + `binding_sha256` of `approval_record_id`/`execution_id`/`approval_sha256`/`candidate_id`) 불일치 시 롤백.
- append-only: `state_transitions`·`ledger_events`·`approval_consumption` UPDATE/DELETE 금지 트리거, `executions` DELETE 금지, `final_acceptance` UPDATE/DELETE 금지.
- 재초기화 금지(`LEDGER_ALREADY_EXISTS_REFUSING_REINIT`) · 누락·손상 시 `LedgerFailClosedError`(fail-closed) · 중단·불확실 실행은 `EXECUTION_UNCERTAIN`로만 분류하고 자동 재개·자동 재소비 0(`recover()`는 재dispatch 안 함).
- 11상태 상태 머신 + R8의 **별도 `final_acceptance` 확정 행 필수** 계약 유지. 확인된 합성 시험 `C-01`~`C-12`·`RC-01`~`RC-06` 전부 PASS(R8.1 합성 시험 244/244의 일부).

**C1 구조 충돌과 옵션 비교**

| 옵션 | 방식 | 판정 |
|---|---|---|
| **L-A(권고)** | `iaas-evidence`(비공개·HK 단독) `ledger/v1` 브랜치에 CAS 커밋으로 원장 기록. 실행 job은 `iaas-evidence` `contents: write` 한정 fine-grained App/PAT(단기 만료)로만 씀 | **권고** — 증거 저장소와 같은 HK 통제 영역 · 개발자 접근 0 · CAS 원자성 · Git 이력 영구 백업 · `$0`. 신규 기계 자격 1개 필요(현 금지 경계 → HK 승인) · Free private repo branch protection 지원 `UNCONFIRMED` · GitHub API 의존 |
| L-B(차선) | `iaas-sim` 저장소에 원장 브랜치를 워크플로 `GITHUB_TOKEN`(`contents: write`)으로 갱신 | 신규 자격 0이나 실행 워크플로가 코드 저장소에 쓰기 권한 → 코드·워크플로 변조 표면 증가·원장↔코드 분리 약함. HK가 신규 자격 불허 시 차선 |
| L-C(제외) | 외부 영속 호스트/DB(C2·C3·외부 서비스) | C2 제외 · 신규 네트워크·자격·비용 · C1 전제 붕괴 → 제외 |
| L-D(제외) | Artifact / cache | 비트랜잭션·90일 만료·삭제 가능(AB-21) → 단일사용 소비 영속 불성립 → 제외 |

**권고 설계(L-A) 요지**

- 저장소·브랜치: `rhk103-iaas-lab/iaas-evidence`(Private, HK 단독 관리)의 orphan 브랜치 `ledger/v1`. 브랜치 보호/ruleset 가능하면 force-push·삭제 금지(가능 여부 `UNCONFIRMED`).
- 레이아웃: `meta.json`(schema·genesis_sha256·created_at_utc) · `approvals/<approval_record_id>.json`(소비 기록, 파일 존재=소비됨) · `executions/<execution_id>.json`(state·approval_sha256·binding_sha256·candidate_id·consumer_run_identity·owner_token) · `events.jsonl`(append-only 해시 체인 `seq`·`prev_hash`·`event_hash`) · `transitions.jsonl` · `final_acceptance/<execution_id>.json`(별도 확정 행 필수).
- 소비 레코드 필수 필드 예시: `record_type: IAAS_C1_LEDGER_APPROVAL_CONSUMPTION`, `approval_record_id`, `execution_id`, `approval_sha256`, `binding_sha256`, `candidate_id ∈ {runtime|exec_adapter|durable_mailbox|e2e_integration}`, `consumed_at_utc`, `consumer_run_identity{repository, workflow_ref@commit_sha, run_id, run_attempt, triggering_actor_id, runner_name}`, `prev_event_hash`, `event_hash`.
- **원자적 단일사용 소비 프로토콜 1~6**: ① 현재 head `H`·트리 읽기 ② `approvals/<id>.json` 존재 시 `APPROVAL_ALREADY_CONSUMED`로 거부(실행 0) ③ 소비 레코드 + `events.jsonl` append + `executions/<id>` 상태 전이(AUTHORIZED)를 하나의 커밋으로 준비 ④ `createCommitOnBranch`(또는 Git Data API + `PATCH refs force=false`)를 **`expectedHeadOid = H`** 로 제출 → GitHub ref/commit CAS가 원자적 단일 승자 보장 ⑤ 성공 시 커밋 SHA `C` readback 검증(head==C, 파일 존재·내용·해시 체인); conflict 시 head 재조회, 소비 파일 있으면 거부, 없으면 **fail-closed `LEDGER_CAS_CONFLICT`(자동 재시도 0·실행 0)** ⑥ 응답 유실 등 모호 실패 시 head 재조회로 소비 여부 판정 — 소비 확인 시 소비된 것으로 취급(재실행 금지), 미확인/미소비 시 fail-closed 보고(자동 재시도 금지).
- 동시성: `N` 프로세스가 같은 승인을 동시 소비 시도해도 `expectedHeadOid` CAS를 만족하는 커밋은 최대 1개, 소비 파일 경로가 1회용 PK 역할(이중 확인). 6프로세스 경쟁·재시작 시험은 Phase 2 합성 시험에서 재현.
- 백업·복구: Git 이력 자체가 영구 백업 · HK 미러(수동 clone/mirror, 미러 HEAD SHA 기록) · HK-D7 승인 레코드에 `pre_a_evidence_sha256`과 원장 초기 유효 head SHA 기록 · 실행 후 `anchors/<execution_id>.json`(HK 계정 커밋) · 복구는 임의 커밋 clone → 해시 체인·소비 파일·executions 정합 검증 → 통과 시 그 head로 재개(재실행은 별도 HK 결정) · 실패 시 fail-closed(자동 재초기화·삭제·재실행 금지, HK·Astra 보고) · 영구 보존, 자동 삭제 0.
- 한계·잔여 위험: GitHub Free **private** 저장소 branch protection/ruleset 지원 `UNCONFIRMED`(불가 시 **HK 앵커 + HK 미러 + 해시 체인**으로 **변조 탐지**만 보장·차단 아님, org admin(HK) 1인 구조 잔여 위험) · 신규 기계 자격(App/PAT)은 HK 승인·최소 scope·단기 만료·즉시 회수 절차 · API rate limit/네트워크/토큰 만료 모두 fail-closed(실행 0) · 커밋 작성자 신원은 GitHub 토큰 계정 기반(서명 검증은 선택 강화).
- 신규 어댑터 가칭 `c1_github_ledger.py` — `bridge_ledger.py`의 상태 머신·오류 코드·불변조건을 동일 의미로 구현하고 저장 백엔드만 GitHub CAS로 교체. `bridge_ledger.py`(R8.1)는 **수정하지 않음**(905 보존).

### 2.2 ② `/workspace` 절대경로 의존 제거·독립 실행 디렉터리 매핑

- **로컬 원문 대조 실측**: E2E 래퍼 `0.5.0-r4` 130,842 B `3f5ba558a491d77b5b36f08b7d1a2fb28dafa48de8f95f73b915f351246ce21e` `/workspace` 참조 35회 · Mailbox 래퍼 `0.4.0-r4` 139,209 B `e4319d90a8810a9e3530f935d2969288e2df9ca1a94d996cd129668f5e2a8e86` 42회 · `readonly_precheck.py` 16,851 B `5b853875…` `WORKSPACE = Path("/workspace")`·361/26 디렉터리 목록 하드코딩 · 후보 4종 argv 전부 `/workspace/downloads/...`·`/workspace/.tmp/...` 절대경로·`/usr/local/bin/python3.12` · 승인 슬롯 12개 `exact_slots` 전부 `/workspace/...`(래퍼 `resolve()` 완전 일치 강제, 불일치 exit 64) · 기대 ID 핀 `mailbox_130_expected_ids.json` 1,640 B `481368b0…` / `expected-test-ids.json` 66,614 B `11aeed55…`.
- **원칙**: "의존 제거"는 코드 수정이 아니라 **경로 계약의 재현·격리** — 래퍼·후보·`readonly_precheck.py`는 **1바이트도 수정하지 않는다**(핀 보존, RR-42). C1에서는 `runs-on: ubuntu-24.04` 고정 일회성 VM에 prepare 단계(`c1_prepare_workspace.py`)로 `/workspace` 레이아웃을 **동일 절대경로 문자열**로 재현하고, 영속이 필요한 원장만 호스트 밖(`ledger/v1`)으로 이동.
- **4집합 분리**: `PRESERVATION_SET`(526엔트리 / 24,682,815 B 관리상 집계 — **보존만**, 전부 runner 반입 안 함) · `EXECUTION_INPUT_SET`(실제 663건 실행 입력, 해시 핀 대조 반입) · `VERIFICATION_SET`(독립 검증기가 읽는 계약·핀·기대값) · `EVIDENCE_OUTPUT_SET`(실행 후 결과·증거 → `iaas-evidence` 반출 → VM과 함께 소멸). **로컬 읽기 전용 실측(중복 제거 합집합)**: `preserved_361` + `legacy_26` + `readiness01_19` + `readiness_r4_39` = **445엔트리 / 23,371,529 B**(로컬 파일 존재·누락 0, 2026-12-31). 정확한 실행 입력 집합은 Phase 2 `execution-input-manifest` 작성 시 확정.
- BRIDGE-01 `transplant_classification` 8클래스(`COPY_TO_ISOLATED_EXECUTION_ENV` · `FROZEN_MEASURE_IN_PLACE` · `FROZEN_TRUST_BASELINE_IN_PLACE` · `MEASURE_IN_PLACE_BY_INDEPENDENT_VERIFIER` · `PRESERVE_IN_PLACE_REMEASURE_AT_PRE_A` · `PRESERVE_IN_PLACE_READ_ONLY_REFERENCE` · `CREATE_AT_REAL_EXECUTION_PENDING_HK` · `TOOL_NOT_EXECUTION_INPUT`)을 제품 실행 입력에 동일 적용.
- **예산**: ENV-V 30파일·50MB 예산은 환경 검증 전용(Astra §7.3) → 제품 실행 입력 예산을 따로 신설해야 함 — **초안 ≤500엔트리 / ≤30,000,000 B**(445/23.37MB + C1 어댑터·워크플로·manifest 여유). 최종값은 Phase 2 manifest로 HK 확정.
- **prepare 1~5**: ① `/workspace` 루트 생성(sudo 가능 여부는 capability probe) ② 고정 커밋/번들에서 445엔트리를 정확한 절대경로 문자열로 복원 → 파일별 SHA-256 핀 대조(불일치 시 exit 78·실행 0) ③ `/usr/local/bin/python3.12` 준비 → `-I -B -S` stdlib(`sqlite3`·`resource`·`fcntl`) import 확인 ④ 소유자·`st_mode` 기록, L1/L3 적용 ⑤ manifest·해시·환경 사실 기록(증거).
- **경로 매핑표**: 전용 임시 루트 `/workspace/.tmp/iaas_real_exec_02/`(임시) · 전용 출력 루트 `/workspace/downloads/iaas-real-exec-02/`(실행 후 반출·VM 소멸) · 동결 입력 `/workspace/downloads/<동결 디렉터리들>`(읽기 전용) · 원장 runner에 생성 안 함 → `iaas-evidence` `ledger/v1` · Python `/usr/local/bin/python3.12` · `/tmp` 빈 tmpfs(마운트 네임스페이스).
- **남은 함정(반드시 실측)**: 기본 runner `/tmp`는 비어 있지 않아 Mailbox 래퍼 `/tmp` 항목 0 요구에 → `unshare -m` + 빈 tmpfs `/tmp` 마운트(권한 필요) 없으면 실행 전 차단(삭제 0 원칙) · runner 계정 uid 1001 가능성 vs 원본 `owner_uid 1000` 전제 재측정 · temp root basename 규칙(`iaas_offline_e2e_01`, `track_c`)과 `/workspace/.tmp/` 하위 강제 · runner 이미지 python 마이너 버전 변동 · 대안(비권고) 래퍼·후보 경로 재작성(새 버전·새 핀·RR-42 재승인) 또는 Docker 이미지.

### 2.3 ③ 권한 독립성 (실행자·검증자·HK 통제 증거 분리)

- **역할 모델**: 최종 승인자 HK(단독, org 소유자·admin, 승인 레코드 발급·앵커 기록) · 실행자 = HK가 트리거한 GitHub Actions 워크플로(GitHub-hosted `ubuntu-24.04` 일회성 VM, 승인 범위에서만 실행·결과 생성·원장 소비·증거 커밋) · 개발자 = Pickle(org·저장소 접근 **0**, GitHub App 미설치 기록, 로컬 보존 자산만 읽기) · 검증자 = Astra(HK 게시 증거 번들 읽기 전용 정적 검토) · 증거 보관자 = HK(`iaas-evidence` admin).
- **실제 분리 메커니즘 1~7**: ① 조직 접근: `rhk103-iaas-lab` 멤버 HK 1명·collaborator 0·Pickle GitHub App 미설치(기록, HK UI 재확인 필요) ② 트리거: `on: workflow_dispatch`만, 워크플로는 고정 커밋 SHA 파일, write/admin 권한 HK 계정뿐 ③ 권한 최소화: 최상위 `permissions: {}`, checkout job `contents: read`, 원장/증거 커밋 job만 `iaas-evidence` `contents: write` 한정 fine-grained App 설치 토큰(1시간 만료, job 종료 시 폐기) ④ `concurrency: group: iaas-real-exec-<execution_id>`, `cancel-in-progress: false` ⑤ 실행자 신원 증빙: `repository`, `workflow_ref@commit`, `run_id`, `run_attempt`, `event_name=workflow_dispatch`, `actor`/`triggering_actor`, `runner_name`, OIDC claims(`repository`, `job_workflow_ref`, `run_id`) ⑥ 증거 분리: 증거·원장은 `iaas-evidence`(HK admin)에만, 워크플로는 신규 경로에만 쓰기(덮어쓰기 0), 삭제 API 호출 0 ⑦ 증빙 제출물(HK): org People 화면·repo collaborators/settings·App installations 0·워크플로 diff·run 로그·승인·증거 커밋 SHA. **"표에 역할을 적어두었다는 사실과 실제로 권한이 분리된 사실을 구분"**한다.
- **잔여 위험**: 1인(HK) 구조(승인자·org admin·증거 보관자 겸임, EV-D 잔여 위험 유지·자동 해소 불가) · GitHub 자체 신뢰(Actions·API·저장소) 의존 · App/PAT 토큰 유출 시 원장·증거 쓰기 가능(최소 scope·단기 만료·secret 주입·즉시 회수 절차로 완화) · `iaas-sim` 워크플로·코드 변경 권한 HK(변경 감지 수단은 커밋 이력).

### 2.4 ④ HK 통제 증거 보관 (`HK-D1~D7`, 특히 `HK-D7` 승인 게이트 흐름)

- **저장 구조 `iaas-evidence`(Private · HK admin)**: `approvals/<execution_id>.json`(HK 발급 승인 레코드, HK 계정 커밋만) · `evidence/<execution_id>/<run_id>-<run_attempt>/`(`manifest.json`·`SHA256SUMS.txt`·`results/{runtime,adapter,mailbox,e2e}/…`·`receipts/…`·`environment-facts.json`·`ledger-receipts.json`) · `anchors/<execution_id>.json`(HK 기록: approval commit·consumption commit·evidence commit).
- 증거 레코드는 `evidence-record-v1` 계열 + BRIDGE-01의 미관측 필드(`actual_billing_microusd`·`os_wide_external_writes`·`l3_actual_enforcement`)는 **`null` 유지**(0 대체 금지). **영구 보존·자동 삭제 0** · 워크플로에 삭제 호출 0 · Artifact는 보조(90일·AB-21)로만. 무결성: SHA256SUMS + 커밋 SHA + HK 앵커. 사후 독립 검증은 Astra(게시 번들).
- **HK-D1~D7 현재 상태와 C1 보완 관련 사항**:

| 결정 | 내용 | 현재 | C1에서 필요한 것/개정 |
|---|---|---|---|
| `HK-D1` | 361파일 보존 후보 확정(526 신규 동결 여부) | 미결 | 유지(기준선 재확인) |
| `HK-D2` | 전용 경로 레이아웃 승인(`/workspace/.tmp/iaas_real_exec_02/`·`/workspace/downloads/iaas-real-exec-02/`·원장 위치·exact_slots 12) | 미결 | **C1 개정**: runner `/workspace` 재현 레이아웃 + 원장 위치는 `/workspace/iaas-executor-ledger/`가 아니라 `iaas-evidence` `ledger/v1` |
| `HK-D3` | OBS-01 — L3 채택 또는 L0+L1+L2 대안 위험 수용 | 미결(실측 후) | capability probe 실측(`UNSUPPORTED_MEASURED` 가능) 후 결정 |
| `HK-D4` | R4 래퍼 2종 승인 + SHA-256 핀 고정 | 미결 | 유지(핀 동일) |
| `HK-D5` | Legacy 26 보호 범위 승인 | 미결 | 유지 |
| `HK-D6` | 독립 실행자 지정·독립성 증빙·원장 영속 위치 | 미결 | **C1 개정**: 실행자 = HK 트리거 GitHub-hosted workflow(`rhk103-iaas-lab/iaas-sim`), 원장 = GitHub `ledger/v1`, 독립성 증빙 = org/run identity |
| `HK-D7` | 실제 승인 레코드 발급 여부 | **미발급** | §2.4.3 흐름으로 발급 판단 |

- **HK-D7 승인 게이트 흐름(BRIDGE-01 `bridge_phase_evidence.py`(35,017 B, `23a1e0b5…`) 계약 준수)** — 단계 순서 `PRE_A → HK_D7_ISSUANCE → PRE_A_APPROVAL_LINK → PRE_B → DISPATCH`(`PRE_A_STAGE_ORDER`, 동일 시각 허용·동률은 검증된 `stage_events` 배열 위치):
  1. `PRE_A`: 28개 관측 원자료 → `IAAS_BRIDGE_R2_PRE_A_EVIDENCE`(`reb.r2.pre-a-evidence.1`) — 28개 observation entry, 각 `observed` 5필드(`measurement_source ∈ {SYNTHETIC_TEST, REAL_IN_PLACE_MEASUREMENT}`, `synthetic_measurement` bool, `metric=pre_a_item_XX_measurement`, `measured_value`(미관측 sentinel 금지), `raw_evidence_sha256` 64hex) · `pre_a_evidence_sha256`(canonical digest) · protection state 재계산 · `execution_id`·`candidate_id`·`candidate_aggregate_sha256`·`execution_environment`·`completed_at_utc`. **`PRE_APPROVAL_FORBIDDEN_KEYS`(`approval_record_id`·`approval_sha256`) 포함 금지**(발급 전 기록). `REAL_IN_PLACE_MEASUREMENT`는 독립 검증 경로 레코드(`independently_verified=true`, `independence_attestation_sha256 == raw_evidence_sha256`)가 있어야 SATISFIED 승격 가능(BRIDGE-01 레지스트리는 비어 있음 → C1 PRE-A 실측 검증 경로를 별도로 세워야 함).
  2. `HK_D7`: PRE-A 28 전원 충족·실행 대상·경로·보호 수준·실행자·원장·비용·유효 창 확정 → HK 발급 승인 레코드 `approvals/<execution_id>.json`(`approval_status=APPROVED`, `fixture_only=false`, `ledger_consumable=true`, `execution_id`, `approved_by`, `approved_at_kst`, `expires_at_kst`, `authorized_actions=["INDEPENDENT_OFFLINE_EXECUTION"]`, `authorized_candidates`, `authorized_paths`, `authorized_command_pins`, `resource_limits`(최종값), `pre_a_evidence_sha256`). HK 계정 커밋(작성자 신원)·레코드 필드 구조 검증 · 유효 창 1회·단일 실행 ID · 승인 재사용 금지.
  3. `PRE_A_APPROVAL_LINK`: `IAAS_BRIDGE_R2_PRE_A_APPROVAL_LINK`(`reb.r2.pre-a-approval-link.1`) — `link_sha256`이 (pre_a digest, approval_record_id, approval_sha256, execution_id, candidate_id/aggregate, linked_at_utc)를 덮음. 순서 `PRE_A ≤ HK_D7_ISSUANCE ≤ PRE_A_APPROVAL_LINK ≤ PRE_B ≤ DISPATCH`.
  4. `PRE_B`(2항목): `TR-GATE-02-PR-01`·`TR-GATE-05-PR-01` — 승인 채널 진본성(approval 커밋 작성자=HK 계정·커밋 서명 검증(가능 시)·`workflow_dispatch` actor=HK·repo/org 일치) + 범위·유효성(execution_id·유효 창·승인 후보·핀·경로·자원 한도 일치). 미검증 시 dispatch 0.
  5. `DISPATCH`: 원장 소비 → GO 게이트 → 후보 4종 순차 실행 → 증거 커밋 → 사후 검증 → 별도 `final_acceptance` 행 → 최종 원장 전이. `DISPATCH = (PRE-A 28 SATISFIED) AND (HK-D7 ISSUED) AND (PRE-B 2 VERIFIED) AND (INV-D03=TRUE)` · 승인 단일사용(원장 CAS) · 자동 재시도 0 · 자동 재실행·승인 재사용 금지.
- 발급된 승인은 `authorized_actions=["INDEPENDENT_OFFLINE_EXECUTION"]` 외의 권한을 부여하지 않는다. 실패 시 `EXIT_BLOCKED(78)`·실행 0·사유 기록. 승인이 발급됐더라도 PRE-B 미통과면 dispatch 0(승인 소비 전 잔존은 만료·기록).

### 2.5 ⑤ L3 보호 전제조건 (`bridge_output_guard`, 격리 환경, 네트워크/자원 경계)

- **보호 계층 스택(L0~L3)**: L0 전후 SHA-256 전수 대조(361+26, 112+30) · L1 `chmod a-w`(실행 창, 원래 `st_mode` 스냅샷·원복, 조건부 채택) · L2 래퍼 audit-hook 쓰기 거부 + C1 output guard · L3 OS read-only bind-mount(커널 강제, `UNCONFIRMED` 초기).
- **L3 5상태 모델(별도 축)**: `support_possibility`(`UNCONFIRMED`→`SUPPORTED_MEASURED`/`UNSUPPORTED_MEASURED`) · `actual_enforcement`(`UNCONFIRMED`→`ENFORCEMENT_CONFIRMED`) · `risk_acceptance`(`NOT_DECIDED`→`ALTERNATIVE_RISK_ACCEPTED`). 불변조건: `l0_l1_l2_equivalent_to_l3=false` · `l0_l1_l2_defense_in_depth_only=true` · 가능성 실측→강제 입증 승격 금지 · 불가 실측→자동 대안 승인 금지 · 위험 수용→L3 달성 승격 금지 · 미실측 상태 dispatch 금지. **L3 후보 수단(capability probe)**: `sudo mount --bind -o ro` · `unshare -m`+mount namespace · `chattr +i` · Docker `-v …:ro`.
- **`bridge_output_guard`의 C1 적용**: 현 R8.1 `bridge_output_guard.py`(62,897 B, `d74bc715b850c21defd0db2048c0ad037107d33a6419bbe1273af4642d085961`)는 R8.1 작업 단위 active anchor와 고정 출력 루트에 묶여 C1에서 수정 없이 재사용 불가·수정 금지(905 보존) → C1용 신규 guard 가칭 `c1_output_guard.py`(새 파일·새 핀)로 동일 불변조건을 C1 경로에 매핑: 필수 `--output-root`; 허용 루트 `/workspace/downloads/iaas-real-exec-02`(output)와 `/workspace/.tmp/iaas_real_exec_02`(scratch) 및 하위만; 보호 루트(동결 입력·`/workspace/dart`·`/workspace/iaas-interop`·`/tmp` 등)·승인 밖 경로·prefix 혼동·심볼릭 탈출은 mkdir/open/delete 이전 하드 거부; 신규 쓰기는 `O_CREAT|O_EXCL|O_NOFOLLOW` 독점 생성 + 개방 FD 재검증(dev/ino, `/proc/self/fd`); 실패 정리는 자동 삭제 포기(보존·보고, fail-safe); exit 0/2/78 계약. 래퍼 자체 exact-slot guard(불일치 exit 64·쓰기 0)와 L2 audit-hook(핀 보존)은 그대로.
- **격리 환경**: GitHub-hosted `ubuntu-24.04` 일회성 VM · job당 1 VM · matrix 0 · self-hosted 0 · `concurrency` 단일 · 후보 4종 **순차 실행**(`SEQUENTIAL_SINGLE_CANDIDATE_AT_A_TIME`) · prepare가 만든 `/workspace`만 사용 · `/tmp`는 마운트 네임스페이스 안 빈 tmpfs(Mailbox `/tmp` 0 항목 요구 충족, 실패 시 차단) · Python `-I -B -S` 격리.
- **네트워크 경계**: GitHub-hosted runner는 기본 인터넷 egress 허용 → 후보 프로세스를 **network namespace 없음(`unshare -n`, loopback only)** 또는 **Docker `--network none`** 안에서 실행(가능 여부는 capability probe 실측, 불가하면 해당 후보 차단). 인프라 제어 통신(runner↔GitHub, 원장·증거 커밋)은 별도 채널 → **AB-20 예외**(합성 프로그램 외부 통신 0 vs 검증 인프라 제어·결과 전달 통신 분리) **명시 승인 필요**. 관측: child 네트워크 시도 0 기록(EV-T06 등).
- **자원 경계(템플릿 기준선 초안 — 최종값 HK-D7)**: `synthetic_seconds 300` · `job_seconds 600`(`timeout-minutes: 10`) · `cpu_millicores 1,000` · `memory_bytes 536,870,912`(512 MiB) · `processes 64` · `automatic_retries 0` · `additional_charge_microusd 0` · `temp_files_limit 30` · `temp_bytes_limit 50,000,000`. supervisor 계약 기준선: wall timeout→SIGKILL · stdout/stderr 바이트 상한→SIGKILL · `RLIMIT_CORE=0` · `PR_SET_PDEATHSIG=SIGKILL` · 정상/비정상/시그널/타임아웃(`TIMEOUT_KILLED`) 분리 기록. **미해결 확인**: `RLIMIT_FSIZE=0`이 실제 수집기 결과 파일 쓰기와 충돌할 가능성(`C1-RV-N04` Medium) → Phase 1 capability probe 실측·조정(HK 승인).

## 3. `PRE-A` 28개 체크리스트 요약 (`c1-remediation-design/01-PRE-A-28-CHECKLIST.json`·`.md`)

- **구성**: `EXEC-02-R1 gates-matrix.json`(schema `exec-02-r1.gates.1`, `2dbd14be32281df619832303867388cd5e39fc6a9a4357b559f380421e350bb7`)의 `pre_subphase=PRE-A` 28개(상위 `PRE-B` 2개 `TR-GATE-02-PR-01`·`TR-GATE-05-PR-01` 제외) — BRIDGE-01 `bridge_phase_evidence.py`의 `PRE_A_ITEMS` 28개와 ID·순서 완전 일치.
- **상태 집계**: 전체 28 · **`VERIFIED_READONLY` 4** · **`NOT_RUN` 24** · **PRE-A `SATISFIED` 0** · `all_blocks_dispatch=true` · `blocks_final_acceptance=true` · **C1 실행 호스트 실측 필요 14** · `counts_as_pre_a_satisfied=0`.
- **주담당 분포**: 실행자 17 · HK 7 · Astra 4. **HK 결정 참조 분포**: HK-D1 2 · HK-D2 3 · HK-D3 2 · HK-D4 2 · HK-D5 2 · HK-D6 4.
- **`VERIFIED_READONLY` 4항목**(이번 설계 작업에서 로컬 동결 문서/JSON 읽기 전용 대조로 기대값 일치 확인 — **C1 실행 호스트 실측·HK 승인·Astra 최종 판정을 대체하지 않으며 PRE-A `SATISFIED`가 아님**): `ELR1-F07-G1-PR-05`(L3 자동 승격 금지 플래그) · `ELR1-F07-G4-PR-03`(Runtime stdout 원문 바이트 캡처·재검증 계약) · `TR-GATE-02-PR-03`(BRIDGE-01 R8.1 합성 원장 시험 C-01~C-12·RC-01~RC-06 PASS) · `TR-GATE-03-PR-01`(자원 한도 템플릿 기준선).
- **28항목 요약표**:

| # | item_id | 요약 | 상태 | 주담당 | HK ref |
|---:|---|---|---|---|---|
| 01 | `ELR1-F07-G1-PR-01` | readonly_precheck.py로 361+26 전수 SHA-256 재산출 대조(기준선 `fddf421e…`/`e9591cc2…`) | `NOT_RUN` | 실행자 | HK-D1 |
| 02 | `ELR1-F07-G1-PR-02` | 실행자 호스트 L3(read-only bind-mount) 가능성 실측(불가 시 `UNSUPPORTED_MEASURED`) | `NOT_RUN` | 실행자 | HK-D3 |
| 03 | `ELR1-F07-G1-PR-03` | L1 채택 시 원래 모드(`st_mode`) 스냅샷 후 `chmod a-w`·write 비트 0 확인 | `NOT_RUN` | 실행자 | — |
| 04 | `ELR1-F07-G1-PR-04` | 래퍼 L2 audit-hook 쓰기 거부 활성 확인(E2E·Mailbox `frozen_write_violations=0`) | `NOT_RUN` | 실행자 | HK-D4 |
| 05 | `ELR1-F07-G1-PR-05` | OBS-01: L0+L1+L2를 L3 동등으로 자동 인정하지 않음·OS 강제 미실측 `UNCONFIRMED` 유지 | `VERIFIED_READONLY` | Astra | HK-D3 |
| 06 | `ELR1-F07-G2-PR-01` | HK가 경로 레이아웃 승인(`/workspace/.tmp/iaas_real_exec_02/`·`/workspace/downloads/iaas-real-exec-02/`·원장 위치) | `NOT_RUN` | HK | HK-D2 |
| 07 | `ELR1-F07-G2-PR-02` | 빈 디렉터리·권한 초기화 및 기존 파일 덮어쓰기 금지 확인 | `NOT_RUN` | 실행자 | — |
| 08 | `ELR1-F07-G2-PR-03` | 후보별 확정 argv가 전용 경로만 가리킴 확인(Runtime·Adapter·Mailbox 래퍼·E2E 래퍼 4경로) | `NOT_RUN` | 실행자 | HK-D2 |
| 09 | `ELR1-F07-G2-PR-04` | 기본 경로 미지정 차단 확인(래퍼 pre-refusal EXIT 64) | `NOT_RUN` | 실행자 | — |
| 10 | `ELR1-F07-G3-PR-01` | HK가 E2E 래퍼 0.5.0-r4·Mailbox 래퍼 0.4.0-r4 승인 + SHA-256 핀 고정 | `NOT_RUN` | HK | HK-D4 |
| 11 | `ELR1-F07-G3-PR-02` | 동결 소스 핀(E2E 4파일·Mailbox 2파일)과 기대 ID 109·130 핀 대조(PRE 검증, 실패 시 exit 78) | `NOT_RUN` | 실행자 | — |
| 12 | `ELR1-F07-G3-PR-03` | 정책 remap 1필드(`temp_area.root`) 사본 계약·합성 RR-01~44 검증 완료 확인 | `NOT_RUN` | 실행자 | — |
| 13 | `ELR1-F07-G4-PR-01` | 래퍼·경로가 readback 코드 경로를 우회하지 않음 정적 확인(R1) | `NOT_RUN` | Astra | — |
| 14 | `ELR1-F07-G4-PR-02` | `--no-out` 금지 계약 및 Adapter 최종 성공 계약 승인 | `NOT_RUN` | HK | — |
| 15 | `ELR1-F07-G4-PR-03` | Runtime stdout 원문 바이트 캡처·재검증 계약 확인 | `VERIFIED_READONLY` | 실행자 | — |
| 16 | `ELR1-F07-G5-PR-01` | HK가 26파일 보호 범위 승인(26/1,822,768 B, aggregate `e9591cc2…`) | `NOT_RUN` | HK | HK-D1, HK-D5 |
| 17 | `ELR1-F07-G5-PR-02` | PRE_EXEC 26파일 SHA-256 대조 일치 | `NOT_RUN` | 실행자 | HK-D5 |
| 18 | `TR-GATE-01-PR-01` | 실행자 신원·독립성 증빙 | `NOT_RUN` | HK | HK-D6 |
| 19 | `TR-GATE-01-PR-02` | 실행 호스트·권한 경계 확인 | `NOT_RUN` | 실행자 | HK-D6 |
| 20 | `TR-GATE-01-PR-03` | 실행 전 112+30파일 SHA-256 독립 재산출 | `NOT_RUN` | 실행자 | — |
| 21 | `TR-GATE-02-PR-02` | 원장 영속 위치(비임시) 승인 | `NOT_RUN` | HK | HK-D2, HK-D6 |
| 22 | `TR-GATE-02-PR-03` | 합성 원장 시험 결과 대조 | `VERIFIED_READONLY` | Astra | — |
| 23 | `TR-GATE-03-PR-01` | 관측 기능·자원 한도 집행 설정 확인 | `VERIFIED_READONLY` | 실행자 | — |
| 24 | `TR-GATE-03-PR-02` | 합성 관측으로 계측기 검증 | `NOT_RUN` | 실행자 | — |
| 25 | `TR-GATE-04-PR-01` | 내구성 시험 설계·저장소 위치 확인 | `NOT_RUN` | 실행자 | — |
| 26 | `TR-GATE-04-PR-02` | 합성 내구성 시험 범위 확인 | `NOT_RUN` | Astra | — |
| 27 | `TR-GATE-05-PR-02` | 실제 인증·권한 경계 독립 확인 | `NOT_RUN` | 실행자 | — |
| 28 | `TR-GATE-05-PR-03` | 개발자/실행자 권한 분리 | `NOT_RUN` | HK | HK-D6 |

- 각 항목에는 측정 방법·기대 값/의미·중단 조건·롤백·C1 보완 사항·BRIDGE 관측 metric(`pre_a_item_01_measurement`~`pre_a_item_28_measurement`)이 JSON·MD에 들어 있습니다.
- **BRIDGE-01 `PRE-A` 관측 계약 정렬**: 레코드 `IAAS_BRIDGE_R2_PRE_A_EVIDENCE`(`reb.r2.pre-a-evidence.1`) · 관측 5필드 · 미관측 sentinel 금지 · `PRE_APPROVAL_FORBIDDEN_KEYS` · `PRE_A → HK_D7_ISSUANCE → PRE_A_APPROVAL_LINK → PRE_B → DISPATCH` · `REAL_IN_PLACE_MEASUREMENT` 독립 검증 경로. 이 체크리스트는 설계용 28항목 목록이며 PRE-A 증거 레코드 자체가 아니다(approval_record_id/approval_sha256 참조 0).
- **읽기 전용 예비 관찰**(C1 실측 아님, 별도 표기): 361 `fddf421e…`·26 `e9591cc2…`·112 `708d637b…`·30 `773f7a6f…` 로컬 재산출 일치 · R4 RR-01~76 pass 76/fail 0 · BRIDGE-01 R8.1 합성 원장 시험 C-01~C-12·RC-01~RC-06 ok=true.

## 4. `DG-1~DG-6` HK 결정 게이트 요약 (`c1-remediation-design/02-HK-DECISION-GATE.md`)

각 게이트는 **별도 승인 단위**로 분리합니다(한 번에 묶지 않음).

| 게이트 | 승인 단위(제안) | 승인 내용(한 줄) | 변경 | 비용 | 롤백 | 선행 조건 |
|---|---|---|---|---|---|---|
| **DG-1** | `IAAS-C1-REMEDIATION-DESIGN-01` | 이 보완 설계 확정 + **HK-D2·HK-D6 C1 개정**(경로 레이아웃·원장 위치·실행자 정의) + `HK-D1·D3·D4·D5` 방향 확인 | 변경 0(문서 결정 기록만) | `$0` | 불필요(기록) | — |
| **DG-2** | `IAAS-C1-STATUS-READONLY-01` | HK가 GitHub UI에서 C1 현 상태 **7값 읽기 전용 확인·제출** | 변경 0 | `$0` | 불필요 | — |
| **DG-3** | `IAAS-C1-CAPABILITY-PILOT-01` | `iaas-sim` 한정 Actions 허용 + standard hosted runner 유효 정책 확인 + **최소 프로브 1 job(≤10분)** 실행 | 조직 설정 1회 + 워크플로 커밋 1개 | `$0`(전제) | Actions 다시 Disabled · 워크플로 커밋 revert/삭제 | DG-1·DG-2 |
| **DG-4** | `IAAS-C1-REMEDIATION-BUILD-01` | C1 어댑터·prepare·guard·워크플로·원장/증거 저장 구조 구현 반영 + fine-grained App/PAT 1개(최소 scope) | `iaas-sim` 신규 파일·커밋 · `iaas-evidence` `ledger/v1` 브랜치 생성 · 자격 1개 | `$0`(전제) | 자격 폐기 · 브랜치/커밋 제거(HK) | DG-3 결과 |
| **DG-5** | `IAAS-C1-PRE-A-01` | **PRE-A 28개 실측 착수**(읽기 전용 측정·승인 슬롯에만 기록) | runner에서 준비된 측정 실행 · PRE-A 증거 레코드 커밋 | `$0`(전제) | 측정 산출물 보존(삭제 0)·자동 재실행 0·승인 전이 0 | DG-4 + HK-D1~D6 결정 |
| **DG-6** | `HK-D7`(승인 레코드 발급) | PRE-A 28 전원 충족 후 **실제 승인 레코드 발급** + `PRE_A_APPROVAL_LINK` + PRE-B 2 검증 + DISPATCH | `approvals/<execution_id>.json` 커밋 · 워크플로 dispatch | `$0`(전제) | 발급 전 취소=기록만 · 발급 후 dispatch 전 중단 시 만료·기록(재사용 금지) | DG-5 결과(Astra PRE-A 검토) |
| **(미승인·별도)** | 실제 663건 실행 | DG-6의 PRE-B 2 통과 후에만 DISPATCH. **이 문서는 663건 실행을 승인하지 않는다** | — | — | — | DG-6 + PRE-B 2 |

- **이미 결정된 사항(다시 묻지 않음)**: HK `#180228`(2026-12-31 00:01:37 KST — C1 보완형 환경·PRE-A 전제조건 설계 착수) · `C2`(자택 PC/WSL) 제외(2026-12-29 HK 결정) · `D-03` 완전 분리 · 보존 기준선 905엔트리/44,750,230 B 무변경.
- **DG-2 7값**: ① 조직 플랜 ② 조직 Actions 정책 ③ standard hosted runner 유효값(저장 오류 이력 OPEN) ④ `iaas-sim` HEAD·파일(4파일/99,840 B/`iaas-env-verify.yml` 존재) ⑤ `iaas-evidence` 상태(비어 있음) ⑥ 등록 runner 수(self-hosted 0) ⑦ 예산·사용량(SKU별 `$0.00`·`Usage blocked`·당월 분). 추가 확인 권장: People 1명·collaborators 0·Pickle GitHub App 미설치·`iaas-sim` 원격 4파일 SHA-256(REPO-D02 잠존 확인).
- **DG-3 프로브**: `.github/workflows/iaas-c1-capability-probe.yml`(신규 커밋, 기존 4파일 무수정) · `on: workflow_dispatch`만·`permissions: {}`·`runs-on: ubuntu-24.04`·`timeout-minutes: 10`·`concurrency` 단일·외부 action 0·secret 참조 0. 측정: 호스트·계정, Python 3.12 경로·버전·stdlib, sudo, `/workspace` 생성, L3 가능성(`unshare -m`·`mount --bind -o ro`·`chattr +i`), 네트워크 격리(`unshare -n`·Docker `--network none`), `/tmp` 0항목·tmpfs 마운트, 자원 한도·`RLIMIT_FSIZE=0`, 사용량. 쓰기는 runner VM 일회성 더미만. 롤백: Actions Disabled 복귀·워크플로 revert/삭제.
- **DG-4 변경 목록**: `iaas-sim` 신규 파일(`c1_prepare_workspace.py`·`c1_github_ledger.py`·`c1_output_guard.py`·evidence exporter·실행 워크플로 YAML·`execution-input-manifest.json`·합성 시험) · `iaas-evidence` orphan 브랜치 `ledger/v1`(초기화는 HK 계정 커밋) · fine-grained App/PAT 1개(`iaas-evidence` 한정 `Contents: Read and write`, 그 외 0, 단기 만료, secret 예 `IAAS_C1_EVIDENCE_TOKEN`) · (가능 시) branch protection/ruleset으로 `ledger/v1`·`main` force-push·삭제 차단(`UNCONFIRMED`) · 선택 환경 보호 규칙(`required reviewers=HK`).
- **DG-5 대표 명령(설계안)**: `c1_prepare_workspace.py --input-manifest execution-input-manifest.json --verify-pins` → `readonly_precheck.py --out /workspace/downloads/iaas-real-exec-02/pre-a/readonly-precheck-pre-a.json --probe-dir /workspace/.tmp/iaas_real_exec_02/pre-a/probe` → capability 실측 항목은 DG-3 결과 재사용·기록. PRE-A 증거 레코드를 `iaas-evidence` `evidence/<execution_id>/pre-a/`에 커밋.
- **DG-6 절차**: HK 계정 커밋으로 `approvals/<execution_id>.json` 발급(필드·선택 커밋 서명 검증) → `PRE_A_APPROVAL_LINK` → HK가 `workflow_dispatch` 트리거(inputs: `execution_id`, `approval_commit_sha`, `approval_sha256`, `run_nonce`) → PRE-B 2 + 범위·유효성 검증 → 통과 시에만 DISPATCH. 취소: `approvals/<execution_id>.revoked.json` 커밋(사유·시각), 소비 전 만료, 소비 후 되돌리지 않음(재실행 금지·실패 기록·HK 보고).
- **이 패키지가 승인을 요청하지 않는 것**: 실제 제품 663건 실행 · 실제 PRE-A 증거를 넘는 실행 · 승인 레코드 자동 발급 · `C2`(자택 PC/WSL)·`C3` 신규 호스트·운영 서버·`rhk103/dart`·`D-03` 접촉 · 추가 비용·유료 자원·새 VM·Docker 유료 이미지 · 동결 원본 수정·chmod·삭제·905 기준선 변경.
- **공통 중단·롤백 규칙(8)**: ① 동결 원본·금지 루트 쓰기 ≥1 → 즉시 SIGKILL·산출물 격리·실패 확정 ② 승인 슬롯 밖 쓰기·예상 밖 출력 ≥1 → 즉시 중단·격리 ③ 슬롯 비어 있지 않음·기존 엔트리 존재·argv 불일치 → 실행 전 차단(쓰기 0·삭제 0) ④ 한도 초과 → supervisor SIGKILL·중단 ⑤ 승인 단일사용 위반 가능성 → 즉시 중단 ⑥ 권한 경계 이탈 관측 → 즉시 중단·HK·Astra 보고 ⑦ 실패 후 자동 재실행 0·게이트 자동 승격 0·산출물 삭제 0(격리·보존) ⑧ 롤백: L1 원복(스냅샷 `st_mode`) → 재해시 동일 확인 · 자격 회수·브랜치/커밋 revert(HK) · 실패 기록 보존.

## 5. `C2` 제외 근거와 범위 밖 후보

- **`C2`(자택 PC/WSL) 제외**: 2026-12-29 HK가 "애초에 컴을 24시간 켜둘 수 없음"이라며 제외했고, 설계 문서는 이를 "2026-12-29 HK 결정"으로 기록합니다. 따라서 이 설계의 후보는 **C1 보완형**만이며, `C2`를 전제로 한 영속 원장(L-C)이나 실행 호스트 대안은 범위 밖입니다.
- **`C3` 신규 호스트**: 미검토(이 설계 범위 밖). **`rhk103/dart`·운영 서버·`D-03`**: 무접촉·완전 분리.
- 설계 문서 §1·§2.1.3은 "C1 밖 영속 호스트(C2/C3/외부 DB)는 제외 결정(C2) 또는 신규 네트워크·비용(C3/외부 DB) 대상 → 본 설계 범위 밖"이라고 연결합니다. 이 연결과 C1 내부 `$0` 영속 수단으로서 GitHub 저장소 `ledger/v1` 선택이 타당한지 검토해 주세요.

## 6. 비용 `$0` 전제와 한계

| 항목 | 근거 | 상태 |
|---|---|---|
| 호스팅 | 기존 `rhk103-iaas-lab` GitHub Free 조직 · GitHub-hosted standard runner(추가 실행기 구매 0) | `UNCONFIRMED`(현재 플랜·정책) |
| 실행량 | 1 job ≤10분 · 실행 1회 · matrix 0 · 자동 재시도 0 | 계획값 |
| 포함량 기록 | 12-27 화면: 예산 4 SKU `$0.00` · `Usage blocked` · Free 조직 포함 Compute `$12`/월·Artifact `500MB`(EF-01~08 공식 문서 인용) · ENV-V 계획 2 job `$0.120`·전체 `$0.260`(포함량 2.17%) — **계획값, 실측 아님** | 기록 인용 |
| 저장 | 원장·증거를 **Git 저장소 커밋**으로 보관(Artifact 저장 과금 회피) | 설계 |
| 네트워크·API | 유료 API·외부 서비스·신규 VM 0 · `$0` 상한(`additional_charge_microusd=0`) | 설계 |

**한계(반드시 유지)**: 실제 과금 관측 불가 → `actual_billing_microusd=null` 유지(0 대체 금지, `TR-GATE-03-PO-02`) · 청구 API 토큰·UI 확인 필요 · Actions 정책·standard hosted runner 유효값·포함량 잔여분 `UNCONFIRMED` → HK GitHub UI 읽기 전용 확인 전제 · 포함량 초과·정책 변경 시 과금 가능 → 조직 budget/spending limit `$0`·`Usage blocked` 재확인 선행 · GitHub 약관·가격·러너 이미지 변동 위험 · HK의 수작업 시간(UI 확인·승인·앵커 기록·미러)은 `$0`에 포함되지 않음.

## 7. 보존 검증 — `905엔트리 / 44,750,230 B` 무변경(`0/0/0`)

- **구성**: 보존 870엔트리 / 42,368,874 B(`preservation-after.json` 전 집합 파일별 SHA-256) + R8.1 산출물 35파일 / 2,381,356 B(`/workspace/downloads/iaas-real-execution-bridge-01-r8-1/`, `SHA256SUMS.txt` 34/34 OK) = **905엔트리 / 44,750,230 B**.
- **검증**: 870파일 전수 SHA-256 재산출 → 불일치 0·누락 0·총 42,368,874 B; R8.1 35파일 `SHA256SUMS` 34/34 OK·총 2,381,356 B. 작업 전·후 동일 — `changed 0 · missing 0 · added 0`(JSON `preservation`).
- 이 설계 패키지 디렉터리 `/workspace/downloads/iaas-c1-remediation-design-20261231/`는 905 기준선 밖의 신규 산출물입니다(보존 집합에 포함되지 않음).

## 8. 미확인(`UNCONFIRMED`) 목록 (10)

1. `rhk103-iaas-lab` 7값: 플랜 · 조직 Actions 정책 · standard hosted runner 유효값(저장 오류) · `iaas-sim` HEAD/4파일/99,840 B · `iaas-evidence` Empty · 등록 runner 0 · 예산·사용량.
2. Pickle GitHub 앱의 org 접근 미공유(현재).
3. GitHub-hosted `ubuntu-24.04` runner: python3.12 경로·마이너 버전, `-I -B -S` stdlib(`sqlite3`·`resource`·`fcntl`), sudo 가능 여부, `/workspace` 생성 권한, uid(`runner`=1001?), `/tmp` 내용.
4. `unshare -m`/`unshare -n`·`mount --bind -o ro`·`chattr +i`·Docker `--network none` 가능 여부 = L3·네트워크 강제 가능성.
5. `RLIMIT_FSIZE=0`과 수집기 결과 쓰기 호환성(`C1-RV-N04`).
6. Git 저장소 원장 CAS(`createCommitOnBranch`/ref update) 동작·API rate limit·Private Free branch protection/ruleset 지원.
7. GitHub Actions·과금 실제 관측(`ACTUAL_BILLING`), 포함량.
8. 실제 HK 승인 채널 진본성 수단(커밋 서명 채택 여부).
9. `iaas-sim` 원격 4파일 SHA-256 독립 검증(REPO-D02).
10. 커밋·워크플로·이미지 등 러너 환경의 시간적 변동.

> 위 표·목록은 과거 세션의 화면·문서 기록 인용이며 이번 작업의 실측이 아닙니다. 이번 설계 작업은 외부 접속·GitHub API·SSH **0회**입니다.

## 9. 경계·투명 고지

- **직접 수행(설계 작업, 읽기 전용)**: 로컬 원문·코드·JSON 열람, 파일 존재·바이트·SHA-256 재산출(905 보존 대조·361/26/112/30 aggregate·래퍼/기대 ID 핀·R4 후보/RR 결과), 445엔트리 합집합 산출. 어떤 파일도 수정·chmod·삭제하지 않았습니다.
- **수행하지 않은 것(설계 작업)**: 외부 접속·네트워크·SSH·GitHub API·push **0회** · C1 실측 0회 · PRE-A 실측 **0회** · 실제 제품 663건 **0회** · 승인 레코드 발급 0 · 게이트 승격 0 · 비용 `$0`.
- **이 게시 작업**: HK `#180280` 승인에 따라 `rhk103/DART-`(감사자료 전용 공개 저장소)에 이 폴더만 추가하는 단일 비강제 fast-forward 커밋. `rhk103/dart` 무접촉 · 기존 폴더 무수정 · `D-03` 미혼합 · 사전 안전 스캔 `PASS_0_HITS`(PII/시크릿 0건·`D-03` 혼합 0건) · 원본 5파일 바이트 동일 · 공개 저장소이므로 인터넷 누구나 볼 수 있고 Git 이력은 영구 보존됩니다.
- **현재 상태 요약**: `C1=PARTIAL / C1_REMEDIATION_DESIGN=DRAFT_FOR_HK_REVIEW / C1_CURRENT_STATE=UNCONFIRMED / PRE_A=NOT_RUN / HK_D7=NOT_ISSUED / REAL_EXECUTION_LAYER_READY=false / EXECUTION=BLOCKED / APPROVAL_ISSUED=false / 실제 제품 663건 NOT_RUN`.
- **최종 승인권자**: HK 단독. 설계 문서의 `가칭`·`설계안` 표시가 있는 명령·경로·스키마 이름은 Phase 2 구현 핀·HK 승인으로 확정됩니다. 현재 어떤 권한도 부여되지 않습니다(`approval_issued=false`).

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 5대 보완 설계(영속 원장·`/workspace` 재현·권한 독립성·HK 통제 증거/`HK-D7`·L3 보호)별 검토 결과와 근거(문서·행·수치·해시 핀), ③ `PRE-A` 28개 체크리스트 정합성 검토(항목별 문제·누락·상태 집계), ④ `DG-1~DG-6` 결정 게이트 검토(권한·변경 범위·롤백·중단 조건·비용), ⑤ `C2` 제외 근거·비용 `$0` 전제와 한계·보존 905·경계 표기 검토, ⑥ 잔여·신규 결함 목록(ID·심각도·요약·근거 — 없으면 없음 명시), ⑦ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드(`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-C1-REMEDIATION-DESIGN-PILOT-020"`
- `reply_to_message_id`: `"MSG-722cb48138b3ae638409b5a2061419ff"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `1` (C1 보완형 설계 스레드의 첫 라운드 — BRIDGE-01 round 1~10과 별개)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(설계가 요구를 충족하고 중대한 결함 없음) / `"CONDITIONAL"`(조건·수정 권고 있음) / `"FAIL"`(중대 결함·구조 오류로 설계 수정 필요) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `design_assessment`: **5개 항목** 배열. 각 원소: `{"id": "D1_PERSISTENT_LEDGER|D2_WORKSPACE_PATH_REPRODUCTION|D3_PERMISSION_INDEPENDENCE|D4_HK_CONTROLLED_EVIDENCE_AND_D7|D5_L3_PROTECTION_AND_ISOLATION", "verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `pre_a_checklist_review`: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "total_items": 28, "verified_readonly_count_acked": 4, "not_run_count_acked": 24, "pre_a_satisfied_count_acked": 0, "summary": "...", "evidence_ref": "..."}`
- `decision_gate_review`: 객체 하나에 `DG-1`~`DG-6` **6개 키** (`DG-1`, `DG-2`, `DG-3`, `DG-4`, `DG-5`, `DG-6`). 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}`
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `persistent_ledger_cas_design_review`, `workspace_reproduction_and_4set_review`, `permission_independence_review`, `hk_evidence_and_hk_d7_flow_review`, `l3_isolation_network_resource_review`, `pre_a_28_checklist_alignment_review`, `hk_decision_gates_review`, `c2_exclusion_cost_zero_review`, `preservation_905_and_boundary_review`, `internal_consistency_and_hash_pin_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `c1-remediation-design/00-C1-ASSESSMENT-AND-DESIGN.md`, `c1-remediation-design/01-PRE-A-28-CHECKLIST.json`, `c1-remediation-design/02-HK-DECISION-GATE.md` 등). 최소한 `REQUEST`와 `c1-remediation-design/00-C1-ASSESSMENT-AND-DESIGN.md`를 포함해 주세요.
- `findings`: 발견 사항 배열(없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택), "status": "OPEN|CLOSED|PARTIAL|NOT_VERIFIED"}`
- `additional_material_requests`: 추가 자료 요청 배열(없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-31T01:00:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover`

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-020",
  "reply_to_message_id": "MSG-722cb48138b3ae638409b5a2061419ff",
  "round": 1,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "CONDITIONAL",
  "rationale": "...",
  "design_assessment": [
    {"id": "D1_PERSISTENT_LEDGER", "verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    {"id": "D2_WORKSPACE_PATH_REPRODUCTION", "verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    {"id": "D3_PERMISSION_INDEPENDENCE", "verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    {"id": "D4_HK_CONTROLLED_EVIDENCE_AND_D7", "verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    {"id": "D5_L3_PROTECTION_AND_ISOLATION", "verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  ],
  "pre_a_checklist_review": {"verdict": "PASS", "total_items": 28, "verified_readonly_count_acked": 4, "not_run_count_acked": 24, "pre_a_satisfied_count_acked": 0, "summary": "...", "evidence_ref": "..."},
  "decision_gate_review": {
    "DG-1": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "DG-2": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "DG-3": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "DG-4": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "DG-5": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "DG-6": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "focus_reviews": {
    "persistent_ledger_cas_design_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "workspace_reproduction_and_4set_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "permission_independence_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "hk_evidence_and_hk_d7_flow_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "l3_isolation_network_resource_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "pre_a_28_checklist_alignment_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "hk_decision_gates_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c2_exclusion_cost_zero_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_905_and_boundary_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "internal_consistency_and_hash_pin_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "c1-remediation-design/00-C1-ASSESSMENT-AND-DESIGN.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-31T01:00:00Z"
}
```
