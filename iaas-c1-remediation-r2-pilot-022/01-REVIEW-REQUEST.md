# 01 — IAAS C1 설계 보완 R2 (`IAAS-C1-REMEDIATION-DESIGN-01-R2`) 독립 기술 검토 요청서 (`IAAS-C1-REMEDIATION-DESIGN-PILOT-022`)

- 케이스 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-022` · 파일럿 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-022` · 작업 단위: `IAAS-C1-REMEDIATION-DESIGN-01-R2` — **C1 설계 보완 R2 3트랙 통합 패키지(원본 78파일 = R2-A 24 + R2-B 22 + R2-C 32, 3,560,817 B)** 독립 재검토 의견 요청
- 검토 단계: **C1 보완형 설계 스레드(`c1-remediation-design-01`) round 3** — Round 2(`IAAS-C1-REMEDIATION-DESIGN-R1-PILOT-021-R2`, `FAIL · RETURN_FOR_TARGETED_REMEDIATION_R2`)에 대한 R2 통합 보완 응답입니다. `IAAS-BRIDGE-01`(Round 10 `PASS`), `READINESS-01`(종결), `EL-R1`(종결), `D-03`과 별개입니다.
- 선행 제출: `IAAS-C1-REMEDIATION-DESIGN-PILOT-021` — 게시 커밋 `ff4d78260fed0c6e1dadcfec81c8f6629e4a0c62` (`iaas-c1-remediation-r1-pilot-021/`, 26파일, 1,815,926 B) · `message_id` `MSG-e5ed43c6faf6e558b2c4e3ba4b6ba445` — **원본 무변경**. 그 이전 `IAAS-C1-REMEDIATION-DESIGN-PILOT-020`(커밋 `d402459c994001bef6f7fd87c78e717514488c43`)·R1 기준선(`downloads/iaas-c1-remediation-design-r1-20261231/`, 23파일)도 무변경입니다.
- 회신 대상: Astra Round 2 독립 검토 보고서(`IAAS-C1-REMEDIATION-DESIGN-R1-PILOT-021-R2`, `reply-raw.txt` 3,440줄, 146,725 B, sha256 `d5b11459eaf0ec70b0b11b3d63b8e426f694265731e0a9e3ee1efd19d24c9bbb`, Handover v14.12) — 판정 `FAIL`, **기존 18건 재판정 CLOSED 9 · PARTIAL 9 · OPEN 0**, **신규 9건 `C1R1-N01~N09` (Critical 2 · High 6 · Medium 1)**, 추가 자료 요청 `R2-MR-01~05`
- 기준선: `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS`(합성·정적, 커밋 `5773d6b64f75a1cf2f495031ee9e2eba99127dab`) · `C1 = PARTIAL`(`IAAS-C1-REVIEW-V139`) · `C2`(자택 PC/WSL) 제외(2026-12-29 HK 결정) · `C3` 미검토 · `D-03` 완전 분리
- 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=false`** · **`PRE_A=NOT_RUN`** · **`HK_D7=NOT_ISSUED`** · **`EXECUTION=BLOCKED`** · **실제 제품 663건 `NOT_RUN`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`** · `additional_charge_ceiling_microusd: 0` · `actual_billing_microusd: null`
- 생성: 2026-12-31T07:02:56Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-b0e52805c5ecf4fc43979baa99c4f32f` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `r2-a-sequence-ledger/`(24파일) · `r2-b-auth-binding/`(22파일) · `r2-c-manifest-prea/`(32파일) **78파일**은 `/workspace/downloads/` 의 각 R2 산출물 디렉터리 원본 **바이트 그대로**입니다(각 폴더의 원본 `SHA256SUMS.txt` 자기 제외 **23/23 · 20/20 · 31/31 OK**; 상위 `SHA256SUMS.txt` 80항목 = 제어 2파일 + 원본 78파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `92e50ff4b1077b7efd872570ecc4d3a22030c3f5`(현재 `main` HEAD = `D-03 P2-R13` 게시 커밋, `D-03` 테마·이 게시와 무관·무수정)이며, 직전 IAAS 게시물은 `iaas-c1-remediation-r1-pilot-021/`(커밋 `ff4d78260fed0c6e1dadcfec81c8f6629e4a0c62`, `parent_iaas_commit`, round 2 `FAIL`)입니다. 이번 커밋은 새 폴더 `iaas-c1-remediation-r2-pilot-022/`만 추가하고 기존 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Round 2가 지적한 **신규 9건 `C1R1-N01~N09` (Critical 2 · High 6 · Medium 1)** 전건을 **3트랙(R2-A · R2-B · R2-C)** 하나의 통합 R2 설계 보완 패키지로 정리했습니다. 변경점과 직접 관련된 반례를 중심으로 **독립 재검토 의견**을 요청합니다. 전체 재설계 검토나 종결된 BRIDGE-01·READINESS-01·EL-R1의 재개는 요청하지 않습니다.
2. **기존 18건 중 Round 2에서 이미 `CLOSED`로 판정된 9건(`C1D-N01`, `C1D-N04`, `C1D-N09`, `C1D-N12`, `C1D-N14`, `C1D-N15`, `C1D-N16`, `C1D-N17`, `C1D-N18`)과 Round 2 §21.5의 "반복하지 않아도 되는 작업"(CAS 단일화 · 12상태·22전이·122금지 · 독립 검증 경로 기본 구조 · 준비자·후보 권한 강하 원칙 · AB-20 DG-3 이전 · Docker 자동 반입 금지 · 후보별 FSIZE 정책 · #25·26 Mailbox 복원 · 55~65 job-minutes 산술 · 32행 참조 핀 정정)은 재개가 필요 없습니다.** Round 2에서 `PARTIAL`로 남은 9건(`C1D-N02`, `N03`, `N05`, `N06`, `N07`, `N08`, `N10`, `N11`, `N13`)은 이번 신규 9건과 직접 연결된 부분만 해당 트랙에서 다루었습니다.
3. 특히 R2의 구조적 변경점을 중점 확인해 주세요:
   - **R2-A — 실행 순서 및 독립 원장 종결 (`C1R1-N07` Critical · `C1R1-N01` Critical · `C1R1-N03` High)**: Astra §6.3 **방안 A** 채택 — `S01~S14` 단일 2단계 실행 시퀀스(Phase-1 VM-1 소비 → HK A1 → Phase-2 VM-2 재검증 → DURABLE GO → 후보 4종 → A2 → 최종 수락 행 → A3) · 소비 자격 `CONSUMPTION_ELIGIBLE`/실행 자격 `DISPATCH_ELIGIBLE`/제품 시작 자격 `PRODUCT_START_ALLOWED` 3자격 분리 · Phase별 검증 범위 매트릭스(RV-30: VM-1 GATE 8·RECORD 7·불가 9·해당없음 6 / VM-2 25 REQUIRED_GATE+5 RECORD_ONLY, 치환 NEVER, P1-E1~E4) · A0/A1/A2/A3 의미·필수 시점 · 소비 요청 예약 CRR/CRO(별도 orphan 브랜치 `consumption-requests/v1`, in-doubt `IN_DOUBT`, 자동 재소비 0, HK 전용 복구) · 실행 소유권 lease EOL(`execution-ownership/v1` create-only, owner=(run_id,run_attempt), fence_epoch, `OL-07` A0/A1 정합성만으로 재개 금지) · 후보 4단계(Eligibility→Dispatch→Running→Completion)·공통 GO 조건 CG-01~10·상위 불변조건 INV-P1~P10·상위 전이 매핑 16개 · 만료·철회 T1~T4·P-1~P-7 · 반례 17건 CE-01~17 · VM-2 실패 시 소비 승인 보존 FP-01~10·F-01~F-10
   - **R2-B — 권한 및 승인 바인딩 (`C1R1-N02` High · `C1R1-N04` High · `C1R1-N05` High · `C1R1-N08` Medium)**: R4 원문에서 확인한 **후보별 aggregate 4개 핀**(`runtime` `3a349c05…` · `exec_adapter` `654e2882…` · `durable_mailbox` `5c7603bc…` · `e2e_integration` `9fc7e2ec…`, 기대 건수 296/128/130/109=663)과 순서 반영 `candidate_roster_sha256` `509d10bbb465be84771da6de7ed0e551ee0711e829fa6c6bb8bcd2e374334c56` · 단일 스칼라 `candidate_aggregate_sha256` 폐기 · 상위 `execution_plan_sha256` 정의와 현재 값 `null`/`NOT_COMPUTED` · R4↔C1 후보 ID 1:1 대응 · **구현 가능한 자격별 권한표**(`GITHUB_TOKEN` iaas-sim read, `CRED-EVIDENCE-WRITER` iaas-evidence read+write만, `CRED-HK-READER` approvals+anchors read만, 후보 프로세스 자격 0, 토큰 1개=저장소 1개+균일 권한) · 발급 주체 vs 실행 주체 분리 SEP-01~09 · **비순환 승인 3객체**(Approval Payload → Publication Receipt → Link, 19의미 바인딩 19/19, DAG cycle 0) · **비순환 앵커 2객체**(Anchor Payload → Publication Receipt, V1~V7) · 공식 OIDC discovery `claims_supported` 36개 확인·`triggering_actor` 미지원 정정·필수 OIDC claim 14개 · 실행 메타데이터 4출처 분리 · 서명 없는 승인 수락 조건 U01~U10·신뢰 한계 10항목
   - **R2-C — 입력 manifest 및 PRE-A 안전 경로 (`C1R1-N06` High · `C1R1-N09` High)**: 445개 `destination_absolute_path` 전수 정정(`/downloads/...` → `/workspace/downloads/...`, 변경 필드 1개, 445/445 정합·실물 445/445 해시 일치·중복 0·bijection 완전) · 신규 C1 의존성 14종(C1DEP-01~14) + 동결 모듈 6종(292,677 B, `bridge_phase_evidence.py` 35,017 B `23a1e0b5…` 포함) 반입 계획·격리 정적 import 6/6 OK · **126 최소안 동등성 주장 철회·보류**(`DEFERRED_NOT_APPROVED_EQUIVALENCE_RETRACTED`, 기본안 `ALL_445` 고정) · 361+26·112+30 검증 가능성 확인표(445 가능·126 불가) · **PRE-A #01을 `c1_precheck_runner` 경유로 수정**(승인 결과 슬롯 직접 legacy 호출 제거, #06에 precheck 일회성 scratch 추가, 나머지 26항목 R1 동일) · 승인 결과 슬롯 직접 legacy 호출 0건 기계 검사(R1 양성 대조 9검출) · 체크리스트 28개 의미상 정합성 35/35 · 예산 재계산 465엔트리·24,510,765 B(추정)/24,739,206 B(상한) ≤ 500/30,000,000 · 제품 미실행 상태 정적 폐쇄성 확정 12항목·불가 6항목
4. R2가 각 신규 결함의 종결 조건을 실제로 충족하는지, 트랙 간(R2-A↔R2-B↔R2-C) 및 R1 기준선과의 정합성, 설계에 숨은 전제·신규 결함·회귀 위험이 없는지 **원문 문서·수치·해시 핀 기준으로** 독립 검토해 주세요. 각 결함 `C1R1-N01~C1R1-N09`는 `CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED` 중 하나로 판정하고, 추가 자료 요청 `R2-MR-01~R2-MR-05` 각각은 `ACCEPTED`/`PARTIAL`/`MISSING` 중 하나로 판정해 주세요.
5. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 3`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_disposition_review`(C1R1-N01~N09 9키), `r2_mr_review`(R2-MR-01~05 5키), `decision_gate_review`(DG-1~DG-6), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
6. **GitHub 본문 접근 차단 시**: 이 문서나 하위 폴더 문서를 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 81파일 전체(원본 78파일 + 제어 3파일)를 별도 원문 묶음으로 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격, 조직·저장소 설정 변경, 신규 자격 발급은 요청 범위가 아닙니다. 이 설계 패키지는 **승인 기록·환경 지정서·실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 HK가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-pilot-022/00-CASE-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-pilot-022/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (상위 체크섬, 80항목 = 제어 2 + 원본 78, 자기 제외·비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-pilot-022/SHA256SUMS.txt` |

### 1.2 `r2-a-sequence-ledger/` — R2-A 실행 순서·독립 원장 종결 원본 24파일 (887,495 B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-pilot-022/r2-a-sequence-ledger/<경로>`

| 파일 (`r2-a-sequence-ledger/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md` | 34,541 | `c2310fb170b5d885aac61c5704f6cc37bfcdae7df485d4d14a6b0294a1a0b798` | R2-A 통합 설계 본문 (C1R1-N01·N03·N07: 단일 2단계 시퀀스 S01~S14·3자격 분리·Phase별 검증 매트릭스·A0~A3·CRR/CRO in-doubt·EOL lease·후보 4단계 GO·만료/철회·반례 17건·VM-2 실패 소비 보존·§1.3 HK DG-1 변경점) |
| `01-COUNTEREXAMPLES-ROLLBACK-AND-PARTIAL-LOSS.md` | 17,433 | `b7db06974a4b98fc975140e004cfc6c64608cbf1f74bb5a467dc82f5b7f6b36e` | R2-A 반례 시나리오 17건(CE-01~17) — 원장 회귀(rollback/stale head)·부분 실행 소실 |
| `02-R1-TO-R2A-DIFF-AND-TRACEABILITY.md` | 14,985 | `1305a85ef3c7644d29203f7e4df869a045a07b1c69bdfc2eed006bffd3d70cd7` | R1 → R2-A 변경 차이표 및 지적별 추적표 (R1 대체 문구 14건 포함) |
| `SHA256SUMS.txt` | 2,525 | `7ea196436cd93f39eb9eaf6baa249e3e3db270c88e1d054ecef549ff5f5a81f2` | R2-A 원본 체크섬 목록 (자기 제외 23항목, 23/23 OK; 원본 그대로) |
| `contracts/c1-r2a-anchor-cadence-contract.json` | 14,820 | `fd5f2e2e6fd8e1a1dfdaf4b0ea2ca16f1aa5a1dbfc7f0b46bc8fd753fa5d83e5` | R2-A 정본 계약 — A0(genesis)/A1(소비+실행자 계약+ownership_epoch)/A2/A3 앵커 의미·필수 시점·최신성 한계 |
| `contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json` | 16,269 | `3e0f28d4d169fdd50faad260a69b28231a1e5c0187c54a15e0661a808fda7716` | R2-A 정본 계약 — 후보 4단계(Eligibility→Dispatch→Running→Completion)·공통 GO 조건 CG-01~10·상위 불변조건 INV-P1~P10·전이 매핑 16개 |
| `contracts/c1-r2a-counterexample-scenarios.json` | 16,201 | `d3e62fe3f411fef103a293f811c8a49b169c0238059661b553679011c58a5355` | R2-A 반례 시나리오 17건 기계 판독 JSON (CE-01~CE-17) |
| `contracts/c1-r2a-eligibility-separation-contract.json` | 14,714 | `bdae48b859a629ca351a1d800f75f0ac9edf14079323ebf7b8adde9519f5f785` | R2-A 정본 계약 — 소비 자격 CONSUMPTION_ELIGIBLE / 실행 자격 DISPATCH_ELIGIBLE / 제품 시작 자격 PRODUCT_START_ALLOWED 3자격 분리 |
| `contracts/c1-r2a-execution-ownership-lease-contract.json` | 7,692 | `d86f9d31d679be310e947065d593bf8ca1f637aeabd065b87b15687d16bd11e3` | R2-A 정본 계약 — 실행 소유권 lease/fence EOL(execution-ownership/v1 create-only·owner=(run_id,run_attempt)·fence_epoch·OL-01~08·자동 재시작 금지) |
| `contracts/c1-r2a-expiry-revocation-contract.json` | 7,241 | `4371a9418793c9b4627043ce20925e93a7d4e7be61ea39718e09aad40b7cdb71` | R2-A 정본 계약 — 실행 중 승인 만료·철회 처리 T1~T4·P-1~P-7(소비 후에도 재사용 금지) |
| `contracts/c1-r2a-failure-preservation-contract.json` | 8,366 | `ce330cda91b75ecb3863bd70bcce06da5c65b903d734b932886941000cc765b6` | R2-A 정본 계약 — VM-2 실패 시 이미 소비된 승인 보존 불변식·FP-01~FP-10·실패 케이스 F-01~F-10 |
| `contracts/c1-r2a-finding-closure-traceability.json` | 13,246 | `5916ceb67cd5811124832820df96e6e8176620acdc08da83ecf23f9ba4ba8b82` | R2-A 지적별(C1R1-N01·N03·N07) 요구사항 ↔ 계약 ↔ 검사 추적표 |
| `contracts/c1-r2a-in-doubt-request-and-recovery-contract.json` | 11,101 | `f2ce73d69566ecd7641e6fdd566a2e1080f35f871170314b6c3c0537d4ce419d` | R2-A 정본 계약 — 소비 요청 예약 CRR/CRO(별도 orphan 브랜치 consumption-requests/v1)·파생 소비 상태 9단계·IN_DOUBT·HK 전용 복구 |
| `contracts/c1-r2a-phase-verification-scope-matrix.json` | 12,093 | `c51b0533139db31da3a7c5bd34ade5031bf626332d48282f1593a9555afda6f0` | R2-A 정본 계약 — Phase별 검증 범위 매트릭스 (VM-1 GATE 8·RECORD 7·불가 9·해당없음 6 / VM-2 25 REQUIRED_GATE+5 RECORD_ONLY·치환 NEVER·P1-E1~E4) |
| `contracts/c1-r2a-single-execution-sequence.json` | 27,775 | `058130817395c73a53671c916aa3a215c04bf04a9912914f7af18ce02d3d31fb` | R2-A 정본 계약 — 단일 2단계 실행 시퀀스 C1-R2A-SEQ-1(S01~S14)·R1 superseded_statements 14건 |
| `evidence/preservation-905-after.json` | 307,348 | `bdd50312a19a33394954ba8b2b4ff5b6a599a183ebffdb30930241724d5108e9` | 905 보존 기준선 작업 후 전수 스캔 스냅샷 (905엔트리 / 44,750,230 B) |
| `evidence/preservation-905-before.json` | 307,348 | `8984e4463476b69b8d6993cebfac6165de34544f426aab33bf48369c456e6b5f` | 905 보존 기준선 작업 전 전수 스캔 스냅샷 (905엔트리 / 44,750,230 B) |
| `evidence/preservation-905-comparison.json` | 1,260 | `7404ed9e6795d6b8838fe73794e19599290a404816449ffcfc8630055715a68d` | 905 보존 전·후 비교 (changed 0 · missing 0 · added 0 = 0/0/0) |
| `evidence/selfcheck-result.json` | 12,036 | `6fc9569c0472dc60801b98a88d10985a8a1dc3c07c0988c057d08173844aea32` | R2-A 자체검사 결과 (98/98 PASS, FAIL 0) |
| `evidence/sensitive-scan-result.json` | 536 | `012bfe933fedd5c58fa14a84ec21efbe4c4eaa3518e8ea6f67550f95a98705af` | R2-A 민감정보 스캔 결과 (21객체, PASS_0_HITS) |
| `evidence/source-reference-pins.json` | 3,343 | `da2020336880b2e1401b942413e35f315a15760f3714a497b1c0fe0e576e0f46` | R2-A 참조 원문 핀 15건 (Round 2 reply-raw.txt d5b11459…·R1 기준선 파일 등) |
| `tools/preservation_scan.py` | 5,437 | `7529303ea3273c4ff66ef6a0723109e0b69f7a0f74afeaa6bc52aced810fcfd5` | 905 보존 기준선 전수 스캐너 (읽기 전용) |
| `tools/selfcheck_r2a.py` | 28,756 | `c8296fe9c65e5a1f065156a089772ab0041093c683ce2d629815529c53063c34` | R2-A 자체검사 스크립트 |
| `tools/sensitive_scan.py` | 2,429 | `61567924338be1ec3f9b7c23e0050c5a792e247957b8cc97fc372b40ff0806b8` | R2-A 민감정보 패턴 스캐너 |
| **합계 24파일** | **887,495** | — | 원본 `sha256sum -c` OK(자기 제외) |

### 1.3 `r2-b-auth-binding/` — R2-B 권한·승인 바인딩 원본 22파일 (910,981 B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-pilot-022/r2-b-auth-binding/<경로>`

| 파일 (`r2-b-auth-binding/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-R2-B-AUTH-BINDING-DESIGN.md` | 36,526 | `8d3f56d0942f519a364a15e25ec4a0a135eb606d062a5edf83962c4eeba4f7c9` | R2-B 통합 설계 본문 (C1R1-N02 후보별 aggregate 4핀·상위 계획 digest / N04 자격별 권한표·발급/실행 분리 / N05 비순환 승인·앵커 / N08 OIDC claim 36개·triggering_actor 미지원 정정·메타데이터 4출처·서명 없는 승인 수락) |
| `05-DIFF-SUMMARY-R2-B.md` | 4,203 | `0ee96e3cdc498d0d6005fc1e25514474f54d5cd463262b0be4d5977b1032df80` | R2-B 변경 차이표 (R1 → R2-B, C1R1-N02·N04·N05·N08) |
| `06-R2-B-TRACEABILITY.json` | 9,050 | `794646cc56aab4385614c5fd5a5784648efcc9f964bd0cc697c729a8840cd020` | R2-B 산출물 10개·검증·경계 추적 JSON |
| `SHA256SUMS.txt` | 2,068 | `f8ee647c31635e26fac142efe44e1b509a942adf0565b24eb066eb1ff3428da2` | R2-B 원본 체크섬 목록 (자기 제외 20항목, 20/20 OK; 원본 그대로) |
| `contracts/c1-anchor-publication-contract.json` | 12,013 | `2a9b82ea54c06e2c1209bb12cbc7681fab5df74def47210c9c8b8d218a188d0e` | R2-B 정본 계약 — 비순환 앵커 게시(Anchor Payload→Publication Receipt·checkpoint_commit_sha를 영수증 anchor_payload_commit_sha로 이동·소비자 검증 V1~V7·DAG cycle 0) |
| `contracts/c1-approval-and-authority-boundary.json` | 25,213 | `5e0227bd143bd4b744c33a779a47443efc2d8a9374fd88708d7bae5746306adf` | R2-B 정본 계약 — 승인·권한 경계: 구현 가능한 자격별 권한표(토큰 1개=저장소 1개+균일 권한)·발급 주체 vs 실행 주체 분리 SEP-01~09·실효 권한 검증 7항목·만료/회수 |
| `contracts/c1-approval-publication-and-identity-contract.json` | 36,695 | `52317edd3af1d536febec102e2cfef6649f233fddb75c74929847a2a4a413aec` | R2-B 정본 계약 — 비순환 승인 게시(Approval Payload→Publication Receipt→Link·19의미 바인딩 19/19·DAG cycle 0)·OIDC claim 14필수·실행 메타데이터 4출처·서명 없는 승인 수락 U01~U10·신뢰 한계 10항목 |
| `contracts/c1-four-candidate-execution-plan-contract.json` | 25,269 | `9fbd5e5700f0615a34da01fe884c20da563e43fb1b6d83fb7e07a38581b3f0cd` | R2-B 정본 계약 — 4후보 실행 계획 V2: 후보별 aggregate 4핀(runtime/exec_adapter/durable_mailbox/e2e_integration)·candidate_roster_sha256 509d10bb…·execution_plan_sha256 정의(null/NOT_COMPUTED)·EXECUTION_PLAN_V2 바인딩·R4↔C1 ID 대응 |
| `evidence/candidate-aggregate-pins-verification.json` | 5,283 | `48720eb8146de06285e4cc92a79fad9737912caff3446e7b06e16d51c9320752` | R4 원문 후보별 aggregate 4핀·expected counts·roster 검증 결과 (R4 78,727 B 9a96c147… 원문 재해시 일치) |
| `evidence/oidc-discovery-20261231.json` | 1,217 | `c3fba014c6fc3be9f3950c3ce883ceb2670d586dd2efbfec9342d49bef33516b` | GitHub Actions OIDC discovery 원문 (claims_supported 36개·triggering_actor 없음, 1,217 B c3fba014…) |
| `evidence/preservation-905-after.json` | 307,123 | `2cd43d1f113b8455b656df5a09461a9c667abce62b3855d1735d941976419055` | 905 보존 기준선 작업 후 전수 스캔 스냅샷 (905엔트리 / 44,750,230 B) |
| `evidence/preservation-905-before.json` | 307,123 | `d616b1de5f3a5847b7e1772e80f875859de30ca7065fed8a9852b54503ab0111` | 905 보존 기준선 작업 전 전수 스캔 스냅샷 (905엔트리 / 44,750,230 B) |
| `evidence/preservation-905-comparison.json` | 1,081 | `7039268af770b66500883861a83088b8b6ac85ee1188541381aedb8bfce953c5` | 905 보존 전·후 비교 (changed 0 · missing 0 · added 0 = 0/0/0) |
| `evidence/r2b-selfcheck-results.json` | 9,854 | `9be46b55280da5771d707d3e490eb5912c05e064c603fbbb3f46b7092353f78a` | R2-B 자체검사 결과 (82/82 PASS, FAIL 0) |
| `evidence/sensitive-scan-result.json` | 390 | `c5a4042984ee9609d57f6937178c3deda511f23ea8d71197e2c28a4e2b12d0cf` | R2-B 민감정보 스캔 결과 (20파일, PASS_0_HITS) |
| `evidence/sha256sums-check.txt` | 828 | `c487068697ed5d089058f46523b7dd5a07fe28418e8f396e0f5a2249374d1c0f` | R2-B SHA256SUMS 검증 출력 (20/20 OK) |
| `tools/build_anchor_contract.py` | 13,537 | `f445542147db165343064ebbaf4f52c1a5565d5eba90bb3129e3c261fd687b51` | R2-B 앵커 게시 계약 생성 스크립트 |
| `tools/build_authority_contract.py` | 23,983 | `1067bde5fd5f0b9dce36abffbf4b5068f87fc565596392d5f8aad802a796c0db` | R2-B 승인·권한 경계 계약 생성 스크립트 |
| `tools/build_identity_contract.py` | 36,503 | `5a4b414cc0c5e790b272d6cc3f934e66f8d0de92273a209e7dbe9af450f6e5b7` | R2-B 승인 게시·신원 계약 생성 스크립트 |
| `tools/build_plan_contract.py` | 18,642 | `0fe7e7805336d595310b55946c093f6a58254cdfe648084c1a5688115518c670` | R2-B 4후보 실행 계획 계약 생성 스크립트 |
| `tools/preservation_scan.py` | 3,916 | `f9d8221e38263eaa8d930d5a1e4bdc03ecbd8c6c27fc8bcd548ec3993ef336ed` | 905 보존 기준선 전수 스캐너 (읽기 전용) |
| `tools/verify_r2b.py` | 30,464 | `1a73891a14ef27630476a9812e0a5ec52571cee782c92cb80c049d85d3844fe9` | R2-B 자체검증 스크립트 (82 checks) |
| **합계 22파일** | **910,981** | — | 원본 `sha256sum -c` OK(자기 제외) |

### 1.4 `r2-c-manifest-prea/` — R2-C 입력 manifest·PRE-A 안전 경로 원본 32파일 (1,762,341 B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r2-pilot-022/r2-c-manifest-prea/<경로>`

| 파일 (`r2-c-manifest-prea/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-R2C-INPUT-MANIFEST-AND-PRE-A-SAFE-PATH.md` | 26,496 | `ddac69a45d00f0a2ddb12796c733a391fa327a344de9403971717101c70328e0` | R2-C 통합 보고 (C1R1-N06 입력 manifest 경로·의존성 / C1R1-N09 PRE-A #01 안전 경로·§21.4 10개 산출물 대응표·검증 결과·한계) |
| `01-PRE-A-28-CHECKLIST-R2.json` | 83,305 | `e22b0358ec999ed609a86ef1a60707ca1edd8200e1579e4de63d0be0325c2a65` | PRE-A 28개 체크리스트 R2 기계용 JSON (#01을 c1_precheck_runner 경유로 수정·#06에 precheck scratch 추가, 나머지 26항목 R1 동일, 상태 4/24/0·담당 17/7/4) |
| `01-PRE-A-28-CHECKLIST-R2.md` | 66,743 | `fdd66efa532ee9ceb7d98f1e04315ecd5f07af58431e6da2d8b54970e28b1c21` | PRE-A 28개 체크리스트 R2 사람용 MD (JSON과 동일 내용) |
| `126-minimal-deferred-spec.json` | 2,582 | `78b3e624e4bb4ea8ca6f37fc7f6dd86f9fb14b677a466f1c265c1a5eed89f98f` | 126 최소안 보류 명세 (동등성 주장 철회 DEFERRED_NOT_APPROVED_EQUIVALENCE_RETRACTED·기본안 ALL_445 고정·부적합 근거) |
| `DIFF-SUMMARY-R2C-C1R1-N06-N09.md` | 5,284 | `6dc1c67f921575a8780072817947ceaffc2272a99867dbc2828a45deaf41a666` | R2-C 변경 차이표 (R1 → R2-C, C1R1-N06·N09) |
| `SHA256SUMS.txt` | 3,232 | `7e4690e4ea67833e8d3d945cc8c0ef543bbf2eec3835a0fff8a2e86a900003e4` | R2-C 원본 체크섬 목록 (자기 제외 31항목, 31/31 OK; 원본 그대로) |
| `c1-new-dependency-manifest.json` | 25,540 | `7a0ae3f021fef1c48a764a669b911a78800c5d851814602fe120868904cca24a` | 신규 C1 의존성 14종(C1DEP-01~14)·동결 모듈 6종(292,677 B) 반입 계획·정적 import 그래프·제안 코드 루트 /workspace/c1 |
| `evidence/budget-recalculation-r2c.json` | 4,165 | `356d20c1fd9f66bcb191c535a65139b7c0612f450e4b7d06b404fadd30f7bd26` | 예산 재계산 — 445(23,371,529 B)+신규 14+동결 6 = 465엔트리·24,510,765 B(추정)/24,739,206 B(상한) ≤ 500/30,000,000, 산술식 all_arithmetic_ok |
| `evidence/frozen-module-static-import-result.json` | 1,313 | `55b72f026f935394e46191e017225585408860d5f043ca83717cdac94e7ca4ad` | 동결 모듈 6종 격리 파이썬(-I -B -S) 정적 import 결과 (6/6 OK·non-stdlib 0) |
| `evidence/manifest-r2c-validation-result.json` | 8,309 | `d9fd9febcdce67367275c5a88b0878bd72b971143b779819a86dde70f55ee1c1` | 445 경로 계약 전수 검증 결과 (경로 위반 0·중복 0·실물 445/445 bytes·sha256 일치·all_passed=true) |
| `evidence/pre-a-direct-legacy-call-check-result.json` | 4,271 | `a661ce6097be00681599bf62a8cd7feb81ca491cb5438a749bb5db02d706e730` | 승인 결과 슬롯 직접 legacy 호출 0건 검사 결과 (forbidden_hits 0, R1 양성 대조 9검출) |
| `evidence/preservation-905-r2c-after.json` | 414,081 | `9f3ab13fef72e693da691e949758c6a51135aa82379ab870eecb8436f19b7813` | 905 보존 기준선 작업 후 스냅샷 (R2-C, 905엔트리 / 44,750,230 B) |
| `evidence/preservation-905-r2c-before.json` | 414,081 | `1b96bc5f08b4becdc2c3dd303cdd60b40213499a0893fa4d32c6de7071dbaa45` | 905 보존 기준선 작업 전 스냅샷 (R2-C, 905엔트리 / 44,750,230 B) |
| `evidence/preservation-905-r2c-comparison.json` | 1,428 | `4557e03ee01001ad2497a1d92d5de72932cfed07b6dfa27b0756e43ad4456f03` | 905 보존 전·후 비교 (R2-C, 0/0/0) |
| `evidence/sensitive-scan-result.json` | 548 | `0a1112d365dbdbec32fa4e9271d394ab68bf7b4d5921b23ed67e3ffca36318c0` | R2-C 민감정보 스캔 결과 (26객체, PASS_0_HITS) |
| `execution-input-manifest.json` | 540,559 | `194cb339aaeabe1cf0a832f3da53a1ffce7958bc45b03012a67377c452b34110` | 445엔트리 실행 입력 manifest R2 (540,559 B 194cb339…, destination_absolute_path 445건 /workspace/downloads/… 정정, R1 manifest 69a08f22… 대체) |
| `input-path-and-dependency-consistency-results.json` | 4,199 | `565f8027ca0ea0c6a3a98f3c16b2a5d412111b8c2bd401152509691f2b038115` | 경로·의존성 정합성 종합 결과 (445/445 정정·all_passed=true·argv 입력 참조 14건 미커버 0·음성시험 12/12) |
| `pre-a-semantic-consistency-results.json` | 5,859 | `f8d66c1bb0032213557276a9e7a1af46470d690e98b078660fa5cc897e53b5b3` | PRE-A 28개 의미상 정합성 검사 결과 (35/35 통과) |
| `scripts/build_126spec_and_verifiability_r2c.py` | 13,717 | `ce6b7d58e61c0bef965c4790fb793e0db6b5a9de0947cfb18714b9e3b36fe5d2` | 126 보류 명세·검증 가능성 확인표 생성 스크립트 |
| `scripts/build_budget_and_closure_r2c.py` | 18,082 | `4fab5a16a09303c6b93305c4b37377b72a223e2ea75f29aa5858da3d52176b7e` | 예산 재계산·정적 폐쇄성 범위 생성 스크립트 |
| `scripts/build_checklist_r2c.py` | 17,973 | `82b9cac99ebbba95b77f6c2d1ff3d49d27b08344991259cc66c659cd01b566ac` | PRE-A 28 체크리스트 R2 JSON/MD 생성 스크립트 |
| `scripts/build_dependency_manifest_r2c.py` | 23,862 | `01fb488d94cd8c61f0fa8c83c4de3d9dc3b26cbbc47f6c0906daf9fb787ce0ea` | 신규 C1 의존성·동결 모듈 manifest 생성 스크립트 |
| `scripts/build_preservation_comparison_r2c.py` | 3,253 | `796ef996c5b6c1551e39957a644b923d6b67c33fcdd82426f1b79cd7ea5e32a5` | 905 보존 전·후 비교 생성 스크립트 |
| `scripts/check_checklist_semantic_integrity.py` | 13,398 | `a782dabd57a7bd5dd13fc5863ed6aea3a3f7f751568cd75cc53b27a86b38ce58` | 체크리스트 28개 의미상 정합성 검사 스크립트 (35 checks) |
| `scripts/check_no_direct_legacy_precheck_call.py` | 9,267 | `9621ebc7497d67ce1619ec548eb96c6c1082be8deadc7a428aca0f056feca22a` | 승인 결과 슬롯 직접 legacy precheck 호출 0건 검사 스크립트 |
| `scripts/generate_manifest_r2c.py` | 8,951 | `fcd2b969061e502ae9a802b34c77d881d01f44dc2ac768114ff75022c3e9edf7` | 445 입력 manifest 경로 정정 생성 스크립트 |
| `scripts/preservation_scan_r2c.py` | 5,558 | `8cae70088ee26b833a948be66ccfc7eedb251c1bb6e8b64d50b8204c50045a5c` | 905 보존 스캐너 (R2-C) |
| `scripts/sensitive_scan_r2c.py` | 2,839 | `2e58be42daae6dba40afae4af93817c970a6d3be329e57e2a96449627774c8d0` | R2-C 민감정보 스캐너 |
| `scripts/validate_manifest_r2c.py` | 20,389 | `b9c1dfb905e138db7cd161f0288ffeb42301852623423a5d46342d1b4f1cecdb` | 445 경로 계약 전수 검증 스크립트 |
| `scripts/verify_all_r2c.sh` | 897 | `49523557b180b55abbd3444a357cb0ba32454f938929866ea96bcf63f7f6cd4d` | R2-C 일괄 검증 스크립트 (5단계, ALL_CHECKS_OK, 결과는 /tmp에만 기록) |
| `static-closure-scope-r2c.json` | 5,983 | `b05615766802855a3cd03fa00fc4bc1caf102525e2282bb33cf7d90fb7f20c81` | 제품 미실행 상태 정적 폐쇄성 확인 범위 (확정 가능 12항목·불가 6항목·DG-4 이월) |
| `verifiability-361-26-112-30.json` | 6,177 | `654453d290d02901a3e762ac1ec046cbcb90c734ceea75ff6baa6e78d4f6c5fd` | 361+26·112+30 검증 가능성 확인표 (445 기본안 가능·126 최소안 불가) |
| **합계 32파일** | **1,762,341** | — | 원본 `sha256sum -c` OK(자기 제외) |

### 1.5 먼저 읽을 순서 (권장)

1. `r2-a-sequence-ledger/00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md` — R2-A 통합 설계 본문(§1 단일 시퀀스 S01~S14, §1.3 Round 1 요구 변경 사실, §2 3자격, §3 Phase별 검증 매트릭스, §4 A0~A3, §5 in-doubt CRR/CRO, §6 EOL lease, §7 후보 4단계 GO, §8 만료·철회, §9 반례 17건, §10 VM-2 실패 소비 보존)
2. `r2-b-auth-binding/00-R2-B-AUTH-BINDING-DESIGN.md` — R2-B 통합 설계 본문(§2 C1R1-N02, §3 C1R1-N04, §4 C1R1-N05, §5 C1R1-N08, §6 서명 없는 승인 수락·신뢰 한계)
3. `r2-c-manifest-prea/00-R2C-INPUT-MANIFEST-AND-PRE-A-SAFE-PATH.md` — R2-C 통합 보고(§1 C1R1-N06, §2 C1R1-N09)
4. 각 트랙 `contracts/` 계약 JSON(SSOT)과 `evidence/` 자체검사·검증 결과
5. `r2-a-sequence-ledger/01-COUNTEREXAMPLES-ROLLBACK-AND-PARTIAL-LOSS.md` · `02-R1-TO-R2A-DIFF-AND-TRACEABILITY.md` · `r2-b-auth-binding/05-DIFF-SUMMARY-R2-B.md` · `r2-c-manifest-prea/DIFF-SUMMARY-R2C-C1R1-N06-N09.md` — 변경 차이표·반례
6. 각 폴더의 `SHA256SUMS.txt` — 원본 체크섬(자기 제외 **23/23 · 20/20 · 31/31 OK**, 원본 그대로)

## 2. R2 보완 요약 — `C1R1-N01~N09` (9/9) 1:1 매핑

### 2.1 `C1R1-N01~N09` 1:1 요약 (상세는 각 트랙 통합 설계 본문)

| ID | 심각도 | 결함(원문 요약) | R2 보완 설계 | 정본 계약·증거 파일 | 트랙 |
|---|---|---|---|---|---|
| C1R1-N01 | Critical | A1 전후 최신성 및 실행 소유권 공백 (연결 `C1D-N02`·`C1D-N11`) | 별도 orphan 브랜치 `consumption-requests/v1`의 소비 요청 예약 **CRR** + 소비 영수증 **CRO**(A1 이전 공백을 `ledger/v1` 롤백과 분리 영속화, 미확인 `IN_DOUBT`, 자동 재소비 0, HK 전용 복구 CR-IND-1·CR-IND-2) · `A1_CONSUMPTION_OWNERSHIP`에 `bound_approval_record_id`·`bound_execution_plan_sha256`·`bound_execution_id`·`bound_consumption_request_id`·`consumption_commit_oid`·`designated_phase2_executor_contract`·`ownership_epoch` 바인딩 · **EOL lease/fence**(`execution-ownership/v1` create-only, owner=(run_id,run_attempt), fence_epoch, OL-01~08, `OL-07` A0/A1·HEAD 정합성만으로 재개 금지) · A2 필수/선택 시점 명시 · `freshness_scope` 정직 표기 | `contracts/c1-r2a-in-doubt-request-and-recovery-contract.json` · `c1-r2a-execution-ownership-lease-contract.json` · `c1-r2a-anchor-cadence-contract.json` · `c1-r2a-single-execution-sequence.json` | R2-A |
| C1R1-N02 | High | Runtime 단일 aggregate를 4후보 바인딩 필드에 사용 (연결 `C1D-N03`) | R4 원문(`real-execution-approval-candidate.r4.json` 78,727 B `9a96c147…`)에서 후보별 aggregate **4개 핀**을 별도 필드로 보존(`runtime` `3a349c05…` 296 · `exec_adapter` `654e2882…` 128 · `durable_mailbox` `5c7603bc…` 130 · `e2e_integration` `9fc7e2ec…` 109) · 단일 스칼라 `candidate_aggregate_sha256` 폐기 · 순서 반영 `candidate_roster_sha256` `509d10bb…` · `execution_plan_sha256` 정의(`sha256(canonical_json(plan_record − {execution_plan_sha256, execution_plan_sha256_status}))`)·현재 값 `null`/`NOT_COMPUTED` · `EXECUTION_PLAN_V2` 바인딩 · R4↔C1 후보 ID 1:1 대응(`durable_mailbox`↔`mailbox`, `e2e_integration`↔`e2e`) | `contracts/c1-four-candidate-execution-plan-contract.json` · `evidence/candidate-aggregate-pins-verification.json` | R2-B |
| C1R1-N03 | High | 상위 상태와 GO 불변조건 시점 충돌 (연결 `C1D-N03`) | 후보 **4단계**(Eligibility→Dispatch→Running→Completion) · `plan_state ∈ {AUTHORIZED, DISPATCH_MARKED}`는 Eligibility/Dispatch 허용 상태, `state_is_running`(R8.1 GO 불변조건 8)은 Running에서 `DISPATCH_MARKED→RUNNING` 영속 후에만 검증 · 공통 GO 조건 CG-01~10을 후보 1~4 모두에 매번 재평가 · 상위 불변조건 INV-P1~P10 · 상위 전이 매핑 16개를 R1 22허용 전이표와 기계 대조(CAND-05) | `contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json` | R2-A |
| C1R1-N04 | High | 단일 자격의 저장소별 상이한 권한 전제 (연결 `C1D-N06`) | **자격별 권한표**: `GITHUB_TOKEN`(iaas-sim contents read + actions read, 메타데이터 스텝 한정) · `CRED-EVIDENCE-WRITER`(fine-grained PAT, iaas-evidence contents read+write만) · `CRED-HK-READER`(iaas-approvals·iaas-anchors contents read만) · 후보 프로세스 `iaas_exec` 자격 0 · HK 대화형 자격(인간). **토큰 1개=저장소 1개+균일 권한 1집합**(저장소별 상이 권한 혼합 금지) · 발급 주체(HK) vs 실행 주체 분리 SEP-01~09 · 실효 권한 검증 7항목 · 만료 ≤ min(valid_window.end+24h, 7일) · 만료·회수 기록. GitHub App 대안은 앱 2개 분리(별도 HK 결정) | `contracts/c1-approval-and-authority-boundary.json` | R2-B |
| C1R1-N05 | High | 승인·체크포인트 자기참조 규칙 미정 (연결 `C1D-N10`) | **비순환 승인 3객체**: `Approval Payload`(`approvals/<id>/payload.json`, HK 전용 repo) → `Approval Publication Receipt`(`approval_record_sha256`·`approval_record_commit_sha` 보유, payload 다음 커밋) → `Approval Link`(iaas-evidence, 권위 없는 포인터). 19개 의미 바인딩 19/19를 객체별로 매핑, 자기 해시·자기 커밋 필드를 원본에서 금지, DAG cycle 0, 정정은 새 `approval_record_id`로만. **비순환 앵커 2객체**: `Anchor Payload` → `Anchor Publication Receipt`(`checkpoint_commit_sha`를 payload에서 제거해 영수증 `anchor_payload_commit_sha`로 이동, `independent_checkpoint_ref`는 논리 URI, 이전 앵커는 `previous_checkpoint_ref`), 소비자 검증 V1~V7 | `contracts/c1-approval-publication-and-identity-contract.json` · `contracts/c1-anchor-publication-contract.json` | R2-B |
| C1R1-N06 | High | manifest 절대경로·126/445·모듈 의존성 충돌 (연결 `C1D-N05`) | 445개 `destination_absolute_path` **445/445 정정**(`/downloads/...` → `/workspace/downloads/...`, 변경 필드 1개뿐, 무중복·bijection 완전·실물 445/445 해시 일치, R1 manifest `69a08f22…` 무변경) · 신규 C1 의존성 **14종**(C1DEP-01~14, 13종 추정+상한·sha256 null, `execution-input-manifest.json`만 실측 540,559 B) · 동결 모듈 **6종**(292,677 B: `bridge_phase_evidence.py` 35,017 B `23a1e0b5…`·`bridge_supervisor.py`·`bridge_command_pins.py`·`bridge_approval.py`·`bridge_ledger.py`·`bridge_evidence.py`) 반입 계획, 격리 파이썬 `-I -B -S` 정적 import 6/6 OK·non-stdlib 0 · **126 최소안 동등성 주장 철회·보류**(`DEFERRED_NOT_APPROVED_EQUIVALENCE_RETRACTED`, 기본안 `ALL_445` 고정) · 361+26·112+30 검증 가능성 확인표(445 가능·126 불가) · 예산 재계산 **465엔트리·24,510,765 B(추정)/24,739,206 B(상한)** ≤ 500/30,000,000 · 정적 폐쇄성 확정 12·불가 6 | `execution-input-manifest.json` · `c1-new-dependency-manifest.json` · `126-minimal-deferred-spec.json` · `verifiability-361-26-112-30.json` · `evidence/manifest-r2c-validation-result.json` · `evidence/budget-recalculation-r2c.json` · `evidence/frozen-module-static-import-result.json` · `static-closure-scope-r2c.json` | R2-C |
| C1R1-N07 | Critical | Phase-1 소비와 Phase-2 실제 VM 사전검증 모순 (연결 `C1D-N08`) | Astra §6.3 **방안 A** 채택 · 단일 2단계 시퀀스 `C1-R2A-SEQ-1` S01~S14(소비 자격 S04 → CRR S05 → 1회 소비+CRO S06 → HK A1 S07 → **VM-2 RV-30 재검증 S08** → DURABLE GO S09 → 후보 4종 S10 → 정리 S11 → A2 S12 → 최종 수락 행 S13 → A3 S14) · 3자격 분리(`CONSUMPTION_ELIGIBLE`/`DISPATCH_ELIGIBLE`/`PRODUCT_START_ALLOWED`) · Phase별 검증 매트릭스(VM-1 GATE 8·RECORD 7·불가 9·해당없음 6 / VM-2 25 REQUIRED_GATE+5 RECORD_ONLY, 치환 NEVER, P1-E1~E4) · Round 1 충돌 문구 14건 대체(`superseded_statements`) · VM-2 실패 시 소비 승인 보존(재사용 절대 금지, 새 HK-D7 승인 필요) | `contracts/c1-r2a-single-execution-sequence.json` · `c1-r2a-eligibility-separation-contract.json` · `c1-r2a-phase-verification-scope-matrix.json` · `c1-r2a-failure-preservation-contract.json` | R2-A |
| C1R1-N08 | Medium | `triggering_actor`를 필수 OIDC claim으로 가정 (연결 `C1D-N07`) | 공개 OIDC discovery 원문(`evidence/oidc-discovery-20261231.json` 1,217 B `c3fba014…`)의 `claims_supported` **36개** 확인·`triggering_actor` 없음 → R1 15 claim 중 **14개만** 필수 OIDC claim으로 유지 · 실행 메타데이터 4출처 분리(`SRC-OIDC` 서명 JWT / `SRC-WF-API` workflow runs REST API에서만 `triggering_actor` / `SRC-HK-APPROVAL` / `SRC-LEDGER-EXEC`)와 값별 출처 바인딩·교차확인, 미가용 시 `UNKNOWN/null` | `contracts/c1-approval-publication-and-identity-contract.json` · `evidence/oidc-discovery-20261231.json` | R2-B |
| C1R1-N09 | High | PRE-A #01 직접 legacy 호출 잔존 (연결 `C1D-N13`) | PRE-A #01 `measurement_method`를 **`c1_precheck_runner.py` 경유**로 수정(`readonly_precheck.py` 16,851 B `5b853875…` 무수정, runner 내부에서만 호출, `--out`/`--probe-dir`는 일회성 scratch, 최종 승인 결과 슬롯은 `c1_output_guard.py`가 `O_CREAT\|O_EXCL\|O_NOFOLLOW`+FD 재검증 독점 생성) · #06에 precheck scratch 경로 추가, 나머지 26항목 R1 동일 · 승인 결과 슬롯 직접 legacy 호출 **0건** 기계 검사(R1 양성 대조 9검출) · 체크리스트 28개 의미상 정합성 **35/35** · 의미 불변조건 4종(`PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER=true`, `DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT=false`, `RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH=true`, `FINAL_RESULT_CREATOR_IS_C1_GUARD=true`) | `01-PRE-A-28-CHECKLIST-R2.json` · `.md` · `scripts/check_no_direct_legacy_precheck_call.py` · `evidence/pre-a-direct-legacy-call-check-result.json` · `pre-a-semantic-consistency-results.json` · `scripts/check_checklist_semantic_integrity.py` | R2-C |

> Round 2 §18.1의 `Critical 2 / High 5 / Medium 2` 표기는 같은 보고서 §18.2 말미의 **최종 유효 집계 `Critical 2 / High 6 / Medium 1`**로 정정되어 있습니다(`C1R1-N09` High). 이 문서는 최종 유효 집계를 씁니다.

### 2.2 추가 자료 요청 `R2-MR-01~05` 대응 (Astra Round 2 §22)

| 요청 ID | 요청 자료 | R2 산출물 | 상태 |
|---|---|---|---|
| R2-MR-01 | 실행 시퀀스·상태·소유권·앵커 계약 | `r2-a-sequence-ledger/contracts/c1-r2a-single-execution-sequence.json` · `c1-r2a-eligibility-separation-contract.json` · `c1-r2a-anchor-cadence-contract.json` · `c1-r2a-in-doubt-request-and-recovery-contract.json` · `c1-r2a-execution-ownership-lease-contract.json` · `c1-r2a-candidate-go-and-parent-invariants-contract.json` · `c1-r2a-expiry-revocation-contract.json` · `c1-r2a-failure-preservation-contract.json` (+ 설계 본문·반례 17건·추적표) | 포함 |
| R2-MR-02 | 수정된 4후보·승인·권한 계약 | `r2-b-auth-binding/contracts/c1-four-candidate-execution-plan-contract.json` · `c1-approval-and-authority-boundary.json` · `c1-approval-publication-and-identity-contract.json` · `c1-anchor-publication-contract.json` (+ 설계 본문·핀 검증·OIDC discovery) | 포함 |
| R2-MR-03 | 수정 입력 manifest 및 경로·의존성 검증표 | `r2-c-manifest-prea/execution-input-manifest.json`(445엔트리, 540,559 B, `194cb339…`) · `input-path-and-dependency-consistency-results.json` · `c1-new-dependency-manifest.json` · `evidence/manifest-r2c-validation-result.json` · `evidence/frozen-module-static-import-result.json` · `evidence/budget-recalculation-r2c.json` · `verifiability-361-26-112-30.json` · `126-minimal-deferred-spec.json` · `static-closure-scope-r2c.json` | 포함 |
| R2-MR-04 | PRE-A JSON/MD 및 의미상 정합성 결과 | `r2-c-manifest-prea/01-PRE-A-28-CHECKLIST-R2.json`(83,305 B) · `.md`(66,743 B) · `pre-a-semantic-consistency-results.json`(35/35) · `evidence/pre-a-direct-legacy-call-check-result.json`(0건, 양성 대조 9) · `scripts/check_no_direct_legacy_precheck_call.py` · `scripts/check_checklist_semantic_integrity.py` | 포함 |
| R2-MR-05 | 신규 9개 수정 차이표·반례 매핑·체크섬 | `r2-a-sequence-ledger/02-R1-TO-R2A-DIFF-AND-TRACEABILITY.md` · `01-COUNTEREXAMPLES-ROLLBACK-AND-PARTIAL-LOSS.md` · `contracts/c1-r2a-counterexample-scenarios.json` · `c1-r2a-finding-closure-traceability.json` · `r2-b-auth-binding/05-DIFF-SUMMARY-R2-B.md` · `06-R2-B-TRACEABILITY.json` · `r2-c-manifest-prea/DIFF-SUMMARY-R2C-C1R1-N06-N09.md` · 각 폴더 `SHA256SUMS.txt`(23/23·20/20·31/31 OK) · 상위 `SHA256SUMS.txt`(80항목 OK) | 포함 |

## 3. R2 검증 결과 요약 (작성자 로컬 읽기 전용, 외부 변경 0회)

- **원본 체크섬**: `r2-a-sequence-ledger/` 24파일·`r2-b-auth-binding/` 22파일·`r2-c-manifest-prea/` 32파일 = **78파일 / 3,560,817 B** 전부 원본 바이트와 동일. 각 원본 `SHA256SUMS.txt` 자기 제외 **23/23 OK · 20/20 OK · 31/31 OK**; 상위 `SHA256SUMS.txt` 80항목(제어 2 + 원본 78) 자기 제외, `sha256sum -c` **80/80 OK**.
- **R2-A 자체검사**: `r2-a-sequence-ledger/evidence/selfcheck-result.json` — **98/98 PASS, FAIL 0**(JSON 문법·중복키, 경계값 일관, 검사 ID 참조 무결성, 시퀀스·자격·매트릭스·앵커·CRR·lease·후보 4단계·만료·실패·반례·추적·MD↔JSON 일치, R1 기준선 무변경).
- **R2-B 자체검사**: `r2-b-auth-binding/evidence/r2b-selfcheck-results.json` — **82/82 PASS, FAIL 0**(R4 원문·R1 계약·reply 해시 핀, 4후보 핀 4개 서로 구별·roster 일치·단일 스칼라 오용 0, 승인·앵커 비순환 DAG cycle 0, 자격 권한표 구현 가능성, OIDC claim 36/14, 19의미 바인딩 19/19 등).
- **R2-C 일괄 검증**: `scripts/verify_all_r2c.sh` 5단계 `ALL_CHECKS_OK` — ① manifest 445 경로 계약 `all_passed=true`(445/445 정정, 경로 위반 0, 중복 0, 실물 445/445 bytes·sha256 일치, argv 입력 참조 14건 미커버 0, 음성시험 12/12 거부) ② 승인 결과 슬롯 직접 legacy 호출 **0건**(R1 양성 대조 9검출) ③ 체크리스트 의미상 정합성 **35/35** ④ 민감정보 스캔 `PASS_0_HITS` ⑤ `sha256sum -c` OK. 예산 재계산 산술식 `all_arithmetic_ok=true`, 동결 모듈 정적 import 6/6 OK.
- **보존 905 기준선**: 세 트랙 각각 작업 전·후 전수 SHA-256 재산출 비교 — **905엔트리 / 44,750,230 B · changed 0 · missing 0 · added 0** = `0/0/0`(R2-A `15:46:37/15:47:26 KST`, R2-B `15:40:18/15:50:08 KST`, R2-C `15:41:02/15:53:34 KST`; 단일 시점 스냅샷 두 개의 비교이며 연속 무변경·독립 전수 재해시 보증 아님).
- **민감정보 스캔(작성자 로컬)**: R2-A 21객체 0 hits · R2-B 20파일 0 hits · R2-C 26객체 0 hits — 전부 `PASS_0_HITS`; 게시 전 스테이징 사전 스캔도 `PASS_0_HITS`(81파일 / 3,695,985 B).
- **통합 정합성(3트랙 공통 핀)**: 세 트랙 모두 같은 Round 2 회신 원문 핀(`reply-raw.txt` 146,725 B `d5b11459…`)과 같은 905 기준선(905 / 44,750,230 B)을 참조하고, 후보 기대 건수 296/128/130/109=663이 R2-A·R2-B에서 일치합니다. R2-A의 A1 `bound_execution_plan_sha256`은 HK-D7(S03)에서 `execution_plan_id`·`execution_id` 부여 후 계산되는 값이고, R2-B의 `execution_plan_sha256=null`/`NOT_COMPUTED`는 **설계 단계 현재 값**입니다(모순 아님 — §4 투명 고지 3).
- **상태 유지**: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `PRE_A_SATISFIED=0`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`, `actual_billing_microusd=null`, `additional_charge_ceiling_microusd=0`.
- **미확인·잔여 위험**: 각 트랙 문서의 한계 절 참조 — CRR/lease 브랜치는 `ledger/v1` 롤백에는 독립이나 같은 저장소 쓰기 자격의 저장소 전체 재작성에는 독립 아님(앵커 A1/A2 탐지 대상, 예방 아님) · 앵커는 탐지·차단이며 예방은 `NOT_ESTABLISHED` · 신규 C1 14종 중 13종 미빌드(바이트 추정·sha256 null) · 동적 import 폐쇄·uid 강하·L3·RV-30 실측은 DG-4 이후 · GitHub 계정·저장소·자격(HK 결정 대기) · 1인 HK 구조·서명 없음의 신뢰 한계.
- **경계**: R2는 설계 보완이며 구현·프로브·PRE-A 실측·실제 제품 663건 실행은 별도 HK 승인 대상입니다(작업 중 외부 쓰기 0회; R2-B는 공개 OIDC discovery·GitHub Docs 페이지만 읽기 전용 조회).

## 4. 이 게시물의 경계·투명 고지

- **게시**: HK 승인(#180751, 2026-12-31 15:36 KST 선택지 ① "완료 시 Pilot-022 자동 게시")에 따라 `rhk103/DART-`(감사자료 전용 공개 저장소)에 새 폴더 `iaas-c1-remediation-r2-pilot-022/`만 추가하는 **단일 비강제 fast-forward 커밋**. 부모 커밋 `92e50ff4b1077b7efd872570ecc4d3a22030c3f5`(D-03 P2-R13 게시 커밋, 무관·무수정), 직전 IAAS 게시 커밋 `ff4d78260fed0c6e1dadcfec81c8f6629e4a0c62`(Pilot-021). 기존 폴더 수정·삭제 0, 강제 푸시 0, `D-03` 미혼합, `rhk103/dart` 무접촉.
- **구성**: 제어 3파일(`00-CASE-MANIFEST.json`, `01-REVIEW-REQUEST.md`, `SHA256SUMS.txt`) + 원본 78파일(`r2-a-sequence-ledger/` 24 · `r2-b-auth-binding/` 22 · `r2-c-manifest-prea/` 32) = **81파일 / 3,695,985 B**. 이 게시물에는 아카이브(zip 등)가 없습니다(Pilot-021의 `all8.zip`과 달리 R2 원본은 전부 평문 파일).
- **파일명 차이**: Pilot-020은 `00-CASE-MANIFEST.json`, Pilot-021은 `00-CONTROL-MANIFEST.json`을 썼고, 이번 Pilot-022는 지시대로 **`00-CASE-MANIFEST.json`**을 사용합니다.

**투명 고지 (HK 결정·제안값·변경점 — 검토 시 판단 근거로 봐 주세요)**

1. **HK DG-1 변경점 (R2-A §1.3, `C1R1-N07` 해소 — Astra 방안 A 채택)**: Round 1의 "실제 실행 VM 재검증(RV-30)을 원장 소비 **이전**에 수행"이라는 요구를 **의도적으로 변경**했습니다. 이유는 VM-2가 Phase-1 소비·A1 이후에만 생성되므로 그 요구와 2단계 구조가 동시에 성립하지 않기 때문입니다(C1R1-N07). 변경 결론: ① RV-30은 소비·A1 이후, 제품 시작 이전(**S08**, VM-2)에 수행, ② 소비 이전 환경 검증은 Phase-1 VM-1 자체의 환경 계약(**P1-E1~E4**)으로 한정, ③ S08 실패 시 **이미 소비된 승인은 보존되고 재사용할 수 없으며** 새 시도는 새 HK-D7 승인이 필요. Round 1 충돌 문구 14건은 `superseded_statements`로 대체 기록했습니다. **이 변경 수용 여부는 HK DG-1 판단 대상**으로 문서에 명시되어 있습니다(R2-A는 승인·확정하지 않음).
2. **R2-C 제안값 `/workspace/c1/`**: 신규 C1 코드 루트를 **`/workspace/c1/`**으로 **제안**했습니다(HK-D2 경로 레이아웃 승인 대상; 445 입력 `/workspace/downloads/...`·결과 슬롯 `/workspace/downloads/iaas-real-exec-02/...`·scratch `/workspace/.tmp/iaas_real_exec_02/...`와 분리된 신규 루트). 확정값이 아닙니다. 아울러 PRE-A #06에 precheck 일회성 scratch 경로(`/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/...`)를 경로 레이아웃 승인 범위로 추가했습니다.
3. **`execution_plan_sha256 = null` / `NOT_COMPUTED` (R2-B)**: 상위 실행 계획 digest는 정의(`sha256(canonical_json(plan_record − {execution_plan_sha256, execution_plan_sha256_status}))`)만 확정하고 **현재 값은 `null`/`NOT_COMPUTED`**입니다. `execution_plan_id`·`execution_id`는 **HK-D7 승인 발급 시 HK만 부여**하므로 설계 단계에서 임의 값을 만들지 않았습니다. 문서에 실린 ID 없는 설계 참조 시험벡터 `1998e094…`는 승인 바인딩용 값이 아닙니다. R2-A의 A1 `bound_execution_plan_sha256`은 HK-D7(S03) 이후 S06 소비·S07 A1 시점에 존재하는 값으로 바인딩됩니다.
4. **R2-B 자격 모델 변경(R1 "기계 자격 1개" 방침 변경)**: 자격을 권한 경계별로 분리하고 **토큰 1개에 저장소별 상이 권한을 주지 않습니다**. HK 결정 대기(문서는 승인·발급하지 않음): `iaas-approvals`·`iaas-anchors` 저장소 생성, fine-grained PAT 2종(`CRED-EVIDENCE-WRITER`·`CRED-HK-READER`) 또는 GitHub App 2개 발급, `iaas-sim` secret 등록, Actions·워크플로 권한 설정. 미승인 시 `APPROVAL_ANCHOR_INDEPENDENCE=NOT_ESTABLISHED`·`EXECUTOR_INDEPENDENCE_VERIFIED=false`·`EXECUTION=BLOCKED`.
5. **R2-A 제안값(확정 필요)**: 후보 GO 시점 최소 잔여 창 **≥ 360초**(후보 timeout 300 + 여유 60), `ownership_epoch` 초기값 **1**.
6. **R2-C 126 최소안 보류**: 126 최소안의 445 실행 동등성 주장을 **철회·보류**했습니다(`DEFERRED_NOT_APPROVED_EQUIVALENCE_RETRACTED`). 126건에는 preserved_361 90/361 · legacy_26 9/26 · FROZEN_112 90/112 · V100_30 0/30만 포함되어 RV-15(445)·RV-16·RV-17·PRE-A #01 재해시 등이 성립하지 않으므로 기본안 **`ALL_445`**를 고정합니다.
7. **Round 2 심각도 집계 정정**: Round 2 보고서 §18.1의 `High 5 / Medium 2`는 §18.2 말미에서 `High 6 / Medium 1`로 정정되었습니다(개별 항목·최종 JSON 우선). 이 문서는 9건을 Critical 2 · High 6 · Medium 1로 셉니다.
8. **원본 경로 문자열**: 원본 문서 안의 샌드박스 경로 문자열(`/workspace/...`)은 기존 Pilot-001~021과 동일하게 원본 그대로 게시·고지합니다. 개인정보·시크릿·VM IP·전화·이메일은 0건(`PASS_0_HITS`)입니다.
9. **공개 저장소**: 인터넷 누구나 볼 수 있고 Git 이력은 영구 보존됩니다. **최종 승인권자**: HK 단독. 이 패키지는 승인 기록·환경 지정서·실행 권한이 아니며 어떤 권한도 부여하지 않습니다(`approval_issued=false`).

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 3`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② `C1R1-N01~C1R1-N09` 9건별 R2 보완 검토 결과와 근거(문서·행·수치·해시 핀), ③ `R2-MR-01~R2-MR-05` 각 자료의 확인 결과, ④ `DG-1~DG-6` 결정 게이트 R2 재검토(특히 HK DG-1 변경점 §4-1), ⑤ 트랙 간 정합성(R2-A↔R2-B↔R2-C), 신규 결함·잔여 위험·경계 표기 검토, ⑥ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요.

요약 JSON 필수 필드(`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-C1-REMEDIATION-DESIGN-PILOT-022"`
- `in_reply_to`: `"IAAS-C1-REMEDIATION-DESIGN-01"` (동일 스레드 원 작업 단위)
- `reply_to_message_id`: `"MSG-b0e52805c5ecf4fc43979baa99c4f32f"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `3`
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R2가 요구를 충족하고 중대한 결함 없음) / `"CONDITIONAL"`(조건·수정 권고 있음) / `"FAIL"`(중대 결함·구조 오류로 추가 수정 필요) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_disposition_review`: 객체 하나에 `C1R1-N01`~`C1R1-N09` **9개 키**. 각 값: `{"disposition": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `r2_mr_review`: 객체 하나에 `R2-MR-01`~`R2-MR-05` **5개 키**. 각 값: `{"disposition": "ACCEPTED|PARTIAL|MISSING", "summary": "...", "evidence_ref": "..."}`
- `decision_gate_review`: 객체 하나에 `DG-1`~`DG-6` **6개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}`
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `r2_a_single_sequence_and_ledger_closure_review`(R2-A: C1R1-N01·N03·N07), `r2_b_authority_and_approval_binding_review`(R2-B: C1R1-N02·N04·N05·N08), `r2_c_input_manifest_and_pre_a_safe_path_review`(R2-C: C1R1-N06·N09), `cross_track_integration_consistency_review`, `hk_decision_gate_r2_review`, `preservation_905_and_boundary_review`, `round_3_targeted_scope_review`, `closed_9_items_non_reopening_review`, `new_findings_and_residual_risk_review`, `internal_consistency_and_hash_pin_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `r2-a-sequence-ledger/00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md`, `r2-b-auth-binding/00-R2-B-AUTH-BINDING-DESIGN.md`, `r2-c-manifest-prea/00-R2C-INPUT-MANIFEST-AND-PRE-A-SAFE-PATH.md` 등). 최소한 `REQUEST`와 세 트랙 통합 문서 3개를 포함해 주세요.
- `findings`: 신규로 발견한 사항 배열(없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택), "status": "OPEN|CLOSED|PARTIAL|NOT_VERIFIED"}`
- `additional_material_requests`: 추가 자료 요청 배열(없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-31T07:00:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover`

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-022",
  "in_reply_to": "IAAS-C1-REMEDIATION-DESIGN-01",
  "reply_to_message_id": "MSG-b0e52805c5ecf4fc43979baa99c4f32f",
  "round": 3,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "CONDITIONAL",
  "rationale": "...",
  "finding_disposition_review": {
    "C1R1-N01": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R1-N02": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R1-N03": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R1-N04": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R1-N05": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R1-N06": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R1-N07": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R1-N08": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1R1-N09": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."}
  },
  "r2_mr_review": {
    "R2-MR-01": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2-MR-02": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2-MR-03": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2-MR-04": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "R2-MR-05": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."}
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
    "r2_a_single_sequence_and_ledger_closure_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r2_b_authority_and_approval_binding_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "r2_c_input_manifest_and_pre_a_safe_path_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "cross_track_integration_consistency_review": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "hk_decision_gate_r2_review": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "preservation_905_and_boundary_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "round_3_targeted_scope_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "closed_9_items_non_reopening_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "new_findings_and_residual_risk_review": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "internal_consistency_and_hash_pin_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "r2-a-sequence-ledger/00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md", "sha256": "<해당 파일 sha256>"},
    {"artifact_id": "r2-b-auth-binding/00-R2-B-AUTH-BINDING-DESIGN.md", "sha256": "<해당 파일 sha256>"},
    {"artifact_id": "r2-c-manifest-prea/00-R2C-INPUT-MANIFEST-AND-PRE-A-SAFE-PATH.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-31T07:00:00Z"
}
```
