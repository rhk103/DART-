# 01 — IAAS C1 설계 보완 R1 (`IAAS-C1-REMEDIATION-DESIGN-01-R1`) 독립 기술 검토 요청서 (`IAAS-C1-REMEDIATION-DESIGN-PILOT-021`)

- 케이스 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-021` · 파일럿 ID: `IAAS-C1-REMEDIATION-DESIGN-PILOT-021` · 작업 단위: `IAAS-C1-REMEDIATION-DESIGN-01-R1` — **C1 설계 보완 R1 통합 패키지(원본 23파일 = 문서·계약·증거·입력·과거 회신·all8.zip·원본 `SHA256SUMS.txt`, 1,747,374 B)** 독립 재검토 의견 요청
- 검토 단계: **C1 보완형 설계 스레드(`c1-remediation-design-01`) round 2** — Round 1(`IAAS-C1-REMEDIATION-DESIGN-01`, `FAIL · RETURN_FOR_TARGETED_REMEDIATION_R1`)에 대한 R1 보완 응답입니다. `IAAS-BRIDGE-01`(Round 10 `PASS`), `READINESS-01`(종결), `EL-R1`(종결), `D-03`과 별개입니다.
- 선행 제출: `IAAS-C1-REMEDIATION-DESIGN-PILOT-020` — 게시 커밋 `d402459c994001bef6f7fd87c78e717514488c43` (`iaas-c1-remediation-pilot-020/`, 8파일, 265,597 B) · `message_id` `MSG-722cb48138b3ae638409b5a2061419ff` — **원본 무변경**
- 회신 대상: Astra Round 1 독립 검토 보고서(`IAAS-C1-REMEDIATION-DESIGN-PILOT-020-R1`, `reply-raw.txt` 3,586줄, 147,281 B, sha256 `de9059fc7c757dfbc8f09b0c664ab27539ad9c7d4be283c2261eeee1dbbd5870`, Handover v14.11) — 판정 `FAIL`, 결함 `C1D-N01~N18`(Critical 4 · High 12 · Medium 2) · 추가 자료 요청 `MR-01~07`
- 기준선: `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS`(합성·정적, 커밋 `5773d6b64f75a1cf2f495031ee9e2eba99127dab`) · `C1 = PARTIAL`(`IAAS-C1-REVIEW-V139`) · `C2`(자택 PC/WSL) 제외(2026-12-29 HK 결정) · `C3` 미검토 · `D-03` 완전 분리
- 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`REAL_EXECUTION_LAYER_READY=false`** · **`PRE_A=NOT_RUN`** · **`HK_D7=NOT_ISSUED`** · **`EXECUTION=BLOCKED`** · **실제 제품 663건 `NOT_RUN`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`** · `additional_charge_ceiling_microusd: 0` · `actual_billing_microusd: null`
- 생성: 2026-12-30T23:16:10Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-e5ed43c6faf6e558b2c4e3ba4b6ba445` (`00-CONTROL-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `c1-remediation-design-r1/` **23파일**은 `/workspace/downloads/iaas-c1-remediation-design-r1-20261231/` 원본 **바이트 그대로**입니다(원본 `c1-remediation-design-r1/SHA256SUMS.txt` 22항목 자기 제외 **22/22 OK**; 상위 `SHA256SUMS.txt` 25항목 = 제어 2파일 + `c1-remediation-design-r1/` 23파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `de42a9cb1968565fcc9ddce3344abf0ff867f9d7`(현재 `main` HEAD = `D-03 P2-R12` 게시 커밋, `D-03` 테마·이 게시와 무관·무수정)이며, 직전 IAAS 게시물은 `iaas-c1-remediation-pilot-020/`(커밋 `d402459c994001bef6f7fd87c78e717514488c43`, `parent_iaas_commit`, round 1 `FAIL`)입니다. 이번 커밋은 새 폴더 `iaas-c1-remediation-r1-pilot-021/`만 추가하고 기존 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Round 1이 지적한 **`C1D-N01~N18` (Critical 4 · High 12 · Medium 2) 18건 전건**과 **`MR-01~07` 보완 자료 요청**을 하나의 통합 R1 설계 보완 패키지로 정리했습니다. 변경점과 직접 관련된 반례를 중심으로 **독립 재검토 의견**을 요청합니다. 전체 재설계 검토나 종결된 BRIDGE-01·READINESS-01·EL-R1의 재개는 요청하지 않습니다.
2. 특히 R1의 구조적 변경점을 중점 확인해 주세요:
   - **R1-A 원장·승인 신뢰 모델 (N01·N02·N03·N04·N06·N10·N11)**: `createCommitOnBranch` + `expectedHeadOid` CAS 단일 방식(N01) · HK 전용 `iaas-anchors` 10필드 체크포인트 + 소비 후 앵커 A1 필수 2단계 DISPATCH + ancestry/seq/제네시스/epoch 검증(N02) · 1개 실행 계획(4후보·순서·명령 핀·12슬롯·자원 한도·기대 ID 296/128/130/109=663) 1회 소비 ↔ 후보 서브레코드/Candidate GO/영수증/최종 수락(`EXECUTION_PLAN_V1`, `STOP_ON_FIRST_FAILURE`, 자동 재개 0)(N03) · 원장 **12상태**·22허용 전이·금지 전이 전수 거부·`final_acceptance` 별도 행·`recover()` 무자동재개(N04) · 저장소 단위 권한 분리(`iaas-evidence`만 실행자 write, `iaas-approvals`·`iaas-anchors` HK 전용·실행자 read-only, `iaas-sim` read-only)(N06) · 승인 19필드 결속·서명 정책·`HK_D7_ISSUANCE_AUTHORIZED`/`REAL_663_EXECUTION_AUTHORIZED` 분리(둘 다 false)(N10) · 단계별 영속 영수증 8단계·독립 불리언 7·모호 실패 8분류표(N11)
   - **R1-B C1 실행 환경·실제 관측 (N05·N08·N09·N16)**: 445엔트리/23,371,529 B 전수 manifest 15필드·반입 매체 `iaas-sim` `c1-inputs/`·승인 범위·폐쇄성 절차(N05) · 실제 실행 VM 원장 소비 전 `C1_EXECUTION_ENVIRONMENT_REVALIDATION` 30항목(RV-01~30) 재검증·불일치 시 차단(N08) · `REAL_IN_PLACE_MEASUREMENT` 독립 검증자 레코드·무패치 명시 인자 경로(`verification_paths=`)·신규 `c1_pre_a_verifier.py` 어댑터+합성/실측 혼합 금지(N09) · PRE-A **#25·#26**을 실제 Mailbox 저장소 내구성·원자성으로 복원, GitHub 원장 시험은 #21·#22·`LC-01~15`로 이동(N16)
   - **R1-C 가드·격리·자원·비용 (N07·N12·N13·N14·N15·N17)**: 2단계 job(Phase-1 소비 VM / Phase-2 실행 VM)·`permissions:{}`·job 최소 권한·OIDC claim 15·전역 `concurrency` 그룹(N07) · root 준비 vs 제품 `iaas_exec` uid 강하·관측 9항목·L3 검증 8항목(N12) · `readonly_precheck.py` 무수정 + `c1_precheck_runner.py` 래퍼(일회성 scratch 격리·guard 독점 기록·직접 호출 금지)(N13) · DG-3 기존 이미지 inspection only·`--pull=never`·외부 action/설치 0·`--rm` 한정·**AB-20 승인 시점 DG-3 이전 정정**(N14) · 후보별 write profile(runtime `NO_FILE_WRITE`, 나머지 `BOUNDED_FILE_WRITE` 8 MiB)·자원 상한 확정표·3예산 구분(N15) · DG별 job 수·상한 누적표(최대 55~65 job-minutes)·비용 필드 `null` 유지(N17)
   - **R1-D 정합성·증거 (N18·전체 수치)**: 참조 핀 표 **32행** 정정·분류 7종·32/32 재검증 + `bridge_phase_evidence.py` 35,017 B `23a1e0b5…` 전체 핀 추가(N18) · JSON/MD 체크리스트 일치·12상태·22전이·905 보존 0/0/0·민감정보 스캔 `PASS_0_HITS`
3. R1이 각 결함의 종결 조건을 실제로 충족하는지, 설계에 숨은 전제·신규 결함·회귀 위험이 없는지 **원문 문서·수치·해시 핀 기준으로** 독립 검토해 주세요. 각 결함 `C1D-N01~C1D-N18`은 `CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED` 중 하나로 판정하고, `MR-01~MR-07` 각각은 `ACCEPTED`/`PARTIAL`/`MISSING` 중 하나로 판정해 주세요.
4. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 2`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_disposition_review`(C1D-N01~N18 18키), `mr_review`(MR-01~07 7키), `decision_gate_review`(DG-1~DG-6), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
5. **GitHub 본문 접근 차단 시**: 이 문서나 `c1-remediation-design-r1/` 문서를 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 26파일 전체(`c1-remediation-design-r1/` 23파일 + 제어 3파일)를 별도 원문 묶음으로 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요. `iaas-c1-remediation-pilot-020-all8.zip`은 R1 패키지 원본에 포함된 MR-01 자료(Pilot-020 게시 8파일의 바이트 보존 묶음, 85,121 B)입니다.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격, 조직·저장소 설정 변경, 신규 자격 발급은 요청 범위가 아닙니다. 이 설계 패키지는 **승인 기록·환경 지정서·실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 HK가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CONTROL-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CONTROL-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r1-pilot-021/00-CONTROL-MANIFEST.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r1-pilot-021/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (상위 체크섬, 25항목 = 제어 2 + `c1-remediation-design-r1/` 23, 자기 제외·비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r1-pilot-021/SHA256SUMS.txt` |

### 1.2 `c1-remediation-design-r1/` — R1 보완 설계 패키지 원본 23파일 (원본 그대로, 1,747,374 B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-c1-remediation-r1-pilot-021/c1-remediation-design-r1/<경로>`

| 파일 (`c1-remediation-design-r1/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-C1-R1-DESIGN-REMEDIATION.md` | 80,024 | `2a54c27016dacccd64b18867d8697b12f55c4da8a3bea663ba5403ac00260ab3` | R1 통합 보완 설계서 (C1D-N01~N18 해소 §2~5·반례 39 매핑 §6·1:1 매핑·종결 조건 충족표 §7·미확인·잔여 위험 U1~U20 §8·최종 상태 §9·검증 범위·한계 §10) |
| `01-PRE-A-28-CHECKLIST-R1.json` | 74,790 | `254325dace1dad44e1e02a195898f40d30374afa19a288e94c122d326852d0a2` | PRE-A 28개 체크리스트 R1 기계용 JSON (28 ID·순서 유지·상태 4/24/0·담당 17/7/4·#25/#26 Mailbox 대상 복원·실행 VM 재검증 계층·12상태 정합) |
| `01-PRE-A-28-CHECKLIST-R1.md` | 63,739 | `5ed15856d9a601f311536776bbf5f967e2eaf0e25a0d4e278a5346c339b0e3a3` | PRE-A 28개 체크리스트 R1 사람용 MD (JSON에서 기계 생성·28항목 요약표·§3 재검증 계층·§4 12상태·§5 HK 참조 분포·§6 검증 범위) |
| `02-HK-DECISION-GATE-R1.md` | 18,723 | `ed3f568d256ca6377e1522145bec79ca407e025a55a29182dfd793c79b029a63` | HK 결정 게이트 R1 (DG-1~DG-6 갱신 판정·HK-D1~D7 갱신표·승인 19필드·이중 권한 분리·공통 중단·롤백 규칙) |
| `03-MR-01-TO-07-EVIDENCE.md` | 9,584 | `f1075fb7eb9816b89222989c04216fbd3d5210bca1ca37b183962ea5424e51ad` | MR-01~07 보완 자료 증거 목록 (요청별 파일·바이트·SHA-256·대조표) |
| `04-TRACEABILITY-N01-N18.json` | 26,406 | `f669f8b8ce49390da2fa1aadc9fda06b065a81830904efe3bf4bf7fa62a0569c` | 결함↔설계↔계약↔반례↔산출물 기계 추적 JSON (18 findings·반례 39·MR 7·consistency_checks 19항목 전건 true) |
| `05-DIFF-SUMMARY.md` | 6,674 | `e335efa79941cf6c8739964d99ed4a009b203cf65a8f1046d69751defb7878f9` | Pilot-020 → R1 변경 차이표 (MR-02 DIFF-SUMMARY: 문서별·결함별 변경점) |
| `SHA256SUMS.txt` | 2,326 | `65726bc9cf3fab9ecc622f92d7f8f5498438570233aefaf8e46dc7de7240c0ec` | 원본 패키지 체크섬 목록 (자기 제외 22항목, 22/22 OK; 원본 그대로) |
| `contracts/c1-approval-and-authority-boundary.json` | 9,340 | `0c44154a4b859d4307fb2f64d654c821139f88eb3f0d6c72e1f0ac93544d4077` | MR-03 승인·권한 경계 계약 (권한표 10영역·저장소 단위 분리·승인 19필드·서명 정책·DG-6 이중 권한·2단계 job 구조) |
| `contracts/c1-four-candidate-execution-plan-contract.json` | 10,442 | `435abe494580941f283a533edda9f330856a6274c9be000691bb4f4cb5a1883d` | MR-03 4후보 실행 계획 계약 (EXECUTION_PLAN_V1·후보 명령/슬롯/기대 ID 바인딩·Candidate GO·실패/재시도·자원 한도) |
| `contracts/c1-ledger-state-and-recovery-contract.json` | 15,071 | `91af643bc97838a45e43f5e6c9440b1c61a0dd33dc5952401450c75b9f590982` | MR-03 C1 원장 상태·복구 계약 (12상태·22허용 전이·CAS 단일화·독립 앵커 10필드·2단계 DISPATCH·영속 영수증·모호 실패 8분류) |
| `evidence/c1-execution-environment-revalidation-matrix.json` | 8,948 | `4213440b6d2847d8468b10300085e6d92bcd714dff491705685a2748a63eb917` | MR-05 실행 VM 환경 재검증 매트릭스 30항목 (RV-01~30·분류 5종·불일치 시 차단·PRE-A 무수정) |
| `evidence/c1-real-measurement-verification-contract.json` | 5,018 | `243881f6ebf163a9389cf131ff147ce27cab474e6dc56bb3851e3dee35d20aea` | MR-05 REAL_IN_PLACE_MEASUREMENT 독립 검증 계약 (측정자/독립 검증자 분리·검증 레코드·무패치 명시 인자·혼합 금지) |
| `evidence/preservation-905-after.json` | 307,290 | `a7e96939395f0633851de046fb3be203cf7788495f8964624768cd328a599b30` | MR-06 905 보존 기준선 작업 후 전수 스캔 스냅샷 (905엔트리 / 44,750,230 B) |
| `evidence/preservation-905-before.json` | 307,290 | `f1824834a5a4b825a74bf6656306e694ae279ed21a81635f75902a1dfb0d7ae9` | MR-06 905 보존 기준선 작업 전 전수 스캔 스냅샷 (905엔트리 / 44,750,230 B) |
| `evidence/preservation-905-comparison.json` | 1,250 | `5b3ffa27d4881dbcc7e763d5c8e6985808ccb1ca1d72b47c1a3920376593c89c` | MR-06 905 보존 전·후 비교 (changed 0 · missing 0 · added 0 = 0/0/0) |
| `evidence/sensitive-scan-result.json` | 533 | `1a4a8f83adbc8054aa20f268ab0960ea789cb34145c5b7e48dda4bb83faf9449` | R1 패키지 민감정보 스캔 결과 (27객체, zip 멤버 포함, PASS_0_HITS) |
| `evidence/source-pin-verification-r1.json` | 15,202 | `8c87232a132525dda6f2be711a0a23a1721b04b3f23313b83cd7a000645f076c` | N18 참조 핀 32행 + bridge_phase_evidence.py 전체 핀 재검증 (32/32 OK·분류 7종) |
| `iaas-c1-remediation-pilot-020-all8.zip` | 85,121 | `4741faf7a9e5aa6274981978c2698047065fe64227714bb8612bae64c237cfca` | MR-01 Pilot-020 게시 8파일 원본 바이트 보존 단일 묶음 (85,121 B, 멤버 8/8 일치) |
| `inputs/execution-input-manifest.json` | 533,050 | `69a08f22a528daca06fffef103ddc7485e10b38a180e23f761f5307afe0a49b1` | MR-04 445엔트리 실행 입력 manifest (361+26+19+39 = 445 / 23,371,529 B·15필드·전수 재해시 일치) |
| `inputs/input-closure-and-transport-analysis.md` | 7,829 | `d9d8cb3ff472c46146ff850550d73f040be4ada89042d25dfdfd68a749060c27` | MR-04 입력 폐쇄성·전달 경로 분석 (반입 매체·승인 범위·잔여 예산 55엔트리 / 6,628,471 B) |
| `mr07/IAAS-BRIDGE-01-R8-1-PILOT-019-R10-reply-raw.txt` | 110,494 | `1dda2dff91af8a03f4d3a42f33978871409d1a8a08505ba9074cd534442fe15f` | MR-07 과거 회신 원문 바이트 사본 — BRIDGE-01 R8.1 Round 10 (110,494 B, sha256 1dda2dff…) |
| `mr07/IAAS-C1-REVIEW-V139-reply-raw.txt` | 48,230 | `2006dfbe092d1fbfca7f5fa94565b6f76d7a9651cc100a7db62e8aeb622711b7` | MR-07 과거 회신 원문 바이트 사본 — C1 검토 v13.9 (48,230 B, sha256 2006dfbe…) |
| **합계 23파일** | **1,747,374** | — | 원본 `sha256sum -c` 22/22 OK(자기 제외) |

### 1.3 먼저 읽을 순서 (권장)

1. `c1-remediation-design-r1/00-C1-R1-DESIGN-REMEDIATION.md` — R1 통합 보완 설계서(§0 핵심 결론, §2~5 `C1D-N01~N18` 해소, §6 반례 39개 매핑, §7 1:1 매핑·종결 조건 충족표, §8 미확인·잔여 위험 U1~U20, §9 최종 상태 블록, §10 검증 범위·한계)
2. `c1-remediation-design-r1/04-TRACEABILITY-N01-N18.json` — 결함↔설계↔계약↔반례↔산출물 기계 추적(18 findings, 39 counterexample tests, `consistency_checks`)
3. `c1-remediation-design-r1/01-PRE-A-28-CHECKLIST-R1.md` + `.json` — PRE-A 28개 체크리스트 R1(28 ID·순서 유지, 상태 4/24/0, 담당 17/7/4, #25·#26 Mailbox 대상 복원, 실행 VM 재검증 계층·12상태 정합)
4. `c1-remediation-design-r1/02-HK-DECISION-GATE-R1.md` — HK 결정 게이트 R1(DG-1~DG-6 갱신 판정·HK-D1~D7 갱신표·이중 권한 분리)
5. `c1-remediation-design-r1/contracts/` 3종(MR-03) — 원장 상태·복구 계약 / 승인·권한 경계 계약 / 4후보 실행 계획 계약
6. `c1-remediation-design-r1/03-MR-01-TO-07-EVIDENCE.md` — `MR-01~07` 보완 자료의 경로·바이트·SHA-256·대조표
7. `c1-remediation-design-r1/05-DIFF-SUMMARY.md` — Pilot-020 → R1 변경 차이표(MR-02)
8. `c1-remediation-design-r1/inputs/`(MR-04) · `evidence/`(MR-05·06·N18) · `mr07/`(MR-07) · `iaas-c1-remediation-pilot-020-all8.zip`(MR-01)
9. `c1-remediation-design-r1/SHA256SUMS.txt` — 원본 22파일 체크섬(자기 제외, **22/22 OK**; 원본 그대로)

## 2. R1 보완 요약 — `C1D-N01~N18` (18/18 설계 해소) 및 `MR-01~07` 대응

### 2.1 `C1D-N01~N18` 1:1 요약 (상세는 `00-C1-R1-DESIGN-REMEDIATION.md` §7)

| ID | 심각도 | 결함(원문 요약) | R1 보완 설계 | 계약·증거 파일 | 절 | R1 상태 |
|---|---|---|---|---|---|---|
| C1D-N01 | High | 명시적 HEAD CAS와 fast-forward 동등 취급 | `expectedHeadOid` 단일 방식 확정, `PATCH refs force=false` 자동 fallback 제외, 소비 성공·실행 성공 분리 기록 | `contracts/c1-ledger-state-and-recovery-contract.json` | §2.1 | R1 설계 해소(구현·재검토 대기) |
| C1D-N02 | Critical | 과거 정상 HEAD 회귀·소비 기록 소실 | HK 전용 `iaas-anchors` 10필드 체크포인트 + 소비 후 앵커 A1 필수 2단계 DISPATCH + ancestry/seq/제네시스/epoch 검증 + 롤백 탐지 시 차단 (`ROLLBACK_DETECTED`; 미승인 시 `ROLLBACK_RESISTANCE=NOT_ESTABLISHED`) | 동 계약 `freshness_anchor_contract` · `c1-approval-and-authority-boundary.json` | §2.2 | R1 설계 해소 |
| C1D-N03 | Critical | 1회 승인 ↔ 4후보 순차 실행 단위 불일치 | 실행 계획(4후보·순서·명령 핀·12슬롯·한도·기대 ID 296/128/130/109=663) 1회 소비 ↔ 후보 서브레코드·Candidate GO·영수증·별도 최종 수락, `EXECUTION_PLAN_V1` 바인딩, `STOP_ON_FIRST_FAILURE`, 자동 재개 0 | `contracts/c1-four-candidate-execution-plan-contract.json` | §2.3 | R1 설계 해소 |
| C1D-N04 | High | 원장 11상태 표기·이식 계약 미완성 | 12상태·22허용 전이·금지 전이 전수 거부·`final_acceptance` 별도 행·`recover()` 무자동재개·GO 8불변조건·owner_token 다이제스트 | `contracts/c1-ledger-state-and-recovery-contract.json` · `01-PRE-A-28-CHECKLIST-R1.json` `ledger_12_state_alignment` | §2.4 | R1 설계 해소 |
| C1D-N05 | High | 445개 입력 폐쇄성·전달 경로 미정 | 445 전수 manifest(15필드)·반입 매체 `iaas-sim` 고정 커밋 `c1-inputs/`(DG-4 APPLY 대상)·승인 범위·폐쇄성 절차·필수 12시험 | `inputs/execution-input-manifest.json` · `inputs/input-closure-and-transport-analysis.md` | §3.1 | R1 설계 해소(동적 폐쇄는 DG-4 실증) |
| C1D-N06 | Critical | 실행 측 자격이 승인·앵커 기록에 영향 | 저장소 단위 분리(`iaas-evidence`만 실행자 write, `iaas-approvals`·`iaas-anchors` HK 전용·실행자 read-only, `iaas-sim` read-only)·권한표 10영역·Free private 보호 브랜치 미가정 | `contracts/c1-approval-and-authority-boundary.json` | §2.5 | R1 설계 해소(저장소·자격 HK 승인 대기) |
| C1D-N07 | High | job 수·OIDC·자격·전역 동시성 불명확 | 2단계 job(Phase-1 소비 VM / Phase-2 실행 VM)·`permissions:{}`·job 최소 권한·OIDC claim 15·전역 `concurrency` 그룹·단일 VM 격리 입증 조건 | `contracts/c1-approval-and-authority-boundary.json` `job_structure_n07` | §4.1 | R1 설계 해소(실측 대기) |
| C1D-N08 | Critical | PRE-A VM ↔ 실행 VM 동등성 오류 | `C1_EXECUTION_ENVIRONMENT_REVALIDATION` 30항목(RV-01~30)·분류 5종·원장 소비 전 재검증·불일치 시 차단(exit 78)·자동 재실행 금지·PRE-A 무수정 | `evidence/c1-execution-environment-revalidation-matrix.json` · `01-PRE-A-28-CHECKLIST-R1.json` | §3.2 | R1 설계 해소 |
| C1D-N09 | High | 실제 PRE-A 독립 검증 경로 미구현 | 측정자/독립 검증자 분리·검증 레코드 계약·검증 시각 < 발급·무패치 명시 인자 `verification_paths=` + 신규 `c1_pre_a_verifier.py` 어댑터·합성/실측 혼합 금지 | `evidence/c1-real-measurement-verification-contract.json` | §3.3 | R1 설계 해소(검증기 구현 DG-4) |
| C1D-N10 | High | HK 진본성·실행 권한 모호 | 승인 19필드 결속·저장소 격리+행위자 신원+재해시·서명 정책(PRE-B `SIGNATURE_NOT_VERIFIED`)·DG-6 이중 권한 `HK_D7_ISSUANCE_AUTHORIZED`/`REAL_663_EXECUTION_AUTHORIZED` 분리(둘 다 false)·`DISPATCH_ELIGIBLE`/`PRODUCT_START_ALLOWED` 논리곱 | `contracts/c1-approval-and-authority-boundary.json` | §2.6 | R1 설계 해소 |
| C1D-N11 | High | VM 소실 시 증거·상태 보존 불충분 | 단계별 영속 영수증 8단계·독립 불리언 7·모호 실패 8분류표·실행 후 네트워크 오류를 실행 0으로 기록 금지·영수증 멱등 재시도만 허용 | `contracts/c1-ledger-state-and-recovery-contract.json` | §2.7 | R1 설계 해소 |
| C1D-N12 | High | 준비 권한 ↔ 제품 실행 권한 분리 미확립 | root 준비·제어 vs `iaas_exec` uid 강하(no-new-privs, caps 0, env 소독)·관측 9항목·L3 검증 8항목·금지 전이 6 | 본 문서 §4.2 · `contracts/c1-approval-and-authority-boundary.json` | §4.2 | R1 설계 해소(DG-3 실측 대기) |
| C1D-N13 | High | 기존 precheck 직접 쓰기·삭제 충돌 | `readonly_precheck.py` 무수정·`c1_precheck_runner.py` 래퍼(`--out`/`--probe-dir`를 일회성 scratch에만 격리)·최종 승인 슬롯은 guard 독점 기록·직접 호출 금지·종료코드 보존 | `01-PRE-A-28-CHECKLIST-R1.json` · 본 문서 §4.3 | §4.3 | R1 설계 해소(구현 DG-4) |
| C1D-N14 | High | DG-3 이미지 반입·통신 예외 경계 미정 | DG-3는 기존 이미지 inspection only·`--pull=never`·외부 action/설치 0·`--rm` 한정·**AB-20 승인 시점을 DG-3 이전으로 정정**·네트워크 4상태 구분 | `02-HK-DECISION-GATE-R1.md` DG-3 · 본 문서 §4.4 | §4.4 | R1 설계 해소 |
| C1D-N15 | High | `RLIMIT_FSIZE=0` ↔ 결과 기록 충돌 | 후보별 write profile(runtime `NO_FILE_WRITE`, 나머지 `BOUNDED_FILE_WRITE` 8 MiB)·자원 상한 확정표·3예산 구분·계약 모사 합성시험 | `contracts/c1-four-candidate-execution-plan-contract.json` `candidate_resource_limits` | §4.5 | R1 설계 해소 |
| C1D-N16 | High | PRE-A #25·#26이 Mailbox 대신 Git 원장 검증 | #25·#26을 실제 Mailbox 저장소 내구성·원자성으로 복원(경로·격리·원자성·재시작·ENOSPC·fixture 구분·VM 소실 구분)·GitHub 원장 시험은 #21·#22·`LC-01~15`로 이동 | `01-PRE-A-28-CHECKLIST-R1.json`·`.md` | §3.4 | R1 설계 해소 |
| C1D-N17 | Medium | 1 job 기준 ↔ 전체 누적 예산 불일치 | DG별 job 수·상한 누적표(DG-3 600s·DG-4 600s·DG-5 600s·DG-6 600s+1,500s, 최대 55~65 job-minutes)·비용 필드 `null` 유지·상한 0 | 본 문서 §4.6 · `02-HK-DECISION-GATE-R1.md` | §4.6 | R1 설계 해소 |
| C1D-N18 | Medium | 핀 30행 주장 ↔ 실제 32행, phase evidence 핀 누락 | 32행 정정·분류 7종·32/32 재검증 + `bridge_phase_evidence.py` 35,017 B `23a1e0b53d1c594098ba09a955d12bd5ce3af0c5b6ab06308590623b28c6f807` 전체 핀 추가 | `evidence/source-pin-verification-r1.json` | §5.1 | R1 설계 해소 |

### 2.2 `MR-01~07` 대응 (요청 ID ↔ R1 산출물)

| 요청 ID | 요청 자료 | R1 산출물 | 상태 |
|---|---|---|---|
| MR-01 | Pilot-020 `all8.zip` 또는 원본 바이트 보존 단일 묶음 | `c1-remediation-design-r1/iaas-c1-remediation-pilot-020-all8.zip` — 85,121 B, sha256 `4741faf7a9e5aa6274981978c2698047065fe64227714bb8612bae64c237cfca` (게시 8파일 265,597 B와 멤버 8/8 바이트 일치) | 포함 |
| MR-02 | R1 설계 4문서·수정 차이표·체크섬 | `00-C1-R1-DESIGN-REMEDIATION.md` · `01-PRE-A-28-CHECKLIST-R1.json/.md` · `02-HK-DECISION-GATE-R1.md` · `05-DIFF-SUMMARY.md` · `SHA256SUMS.txt`(22/22 OK) | 포함 |
| MR-03 | C1 원장 상태·권한·복구 계약 | `contracts/c1-ledger-state-and-recovery-contract.json` · `contracts/c1-approval-and-authority-boundary.json` · `contracts/c1-four-candidate-execution-plan-contract.json` | 포함 |
| MR-04 | 445개 입력 manifest 또는 생성 근거 | `inputs/execution-input-manifest.json`(445엔트리 / 23,371,529 B 전수 재해시 일치) · `inputs/input-closure-and-transport-analysis.md` | 포함 |
| MR-05 | C1 실제 관측 검증 계약 및 VM 재검증표 | `evidence/c1-real-measurement-verification-contract.json` · `evidence/c1-execution-environment-revalidation-matrix.json`(30항목) | 포함 |
| MR-06 | 905 보존 대조 원자료 및 집계 근거 | `evidence/preservation-905-before.json` · `evidence/preservation-905-after.json` · `evidence/preservation-905-comparison.json` | 포함 |
| MR-07 | 과거 회신 2종 원문 또는 바이트 보존 묶음 | `mr07/IAAS-BRIDGE-01-R8-1-PILOT-019-R10-reply-raw.txt`(110,494 B, `1dda2dff…`) · `mr07/IAAS-C1-REVIEW-V139-reply-raw.txt`(48,230 B, `2006dfbe…`) | 포함 |

## 3. R1 검증 결과 요약 (작성자 로컬 읽기 전용, 외부 변경 0회)

- **원본 체크섬**: `c1-remediation-design-r1/` 23파일 전부 원본 바이트와 동일, 원본 `SHA256SUMS.txt` 22항목 자기 제외 **22/22 OK**; 상위 `SHA256SUMS.txt` 25항목(제어 2 + 원본 23) 자기 제외, `sha256sum -c` **25/25 OK**.
- **보존 905 기준선**: 작업 전·후 전수 SHA-256 재산출 비교 — **905엔트리 / 44,750,230 B · changed 0 · missing 0 · added 0** = `0/0/0`(870엔트리/42,368,874 B + R8.1 산출물 35파일/2,381,356 B; `evidence/preservation-905-comparison.json`).
- **참조 핀 32행 + 추가 핀**: `evidence/source-pin-verification-r1.json` — 32/32 재검증 OK(분류 7종), `bridge_phase_evidence.py` 35,017 B `23a1e0b5…` OK.
- **445 입력 manifest**: 361+26+19+39 = **445엔트리 / 23,371,529 B**, 재해시 불일치 0·누락 0·중복 경로 0, 예산 잔여 55엔트리 / 6,628,471 B, 필수 15필드 전건.
- **추적성·정합성**: `04-TRACEABILITY-N01-N18.json` — 18개 결함, 반례 39개(`LC-01~15`·`EC-01~12`·`GC-01~12`), `consistency_checks` 19항목 전건 `ok: true`(28항목 ID·순서 일치, 상태 4/24/0, 담당 17/7/4, HK-D7 참조 0, #25/#26 복원, JSON↔MD 일치, 12상태·22전이, 32핀, 445 manifest, 905 0/0/0, 18결함 기재).
- **민감정보 스캔(작성자 로컬)**: 패키지 전체(zip 멤버 포함 27객체) `PASS_0_HITS`(`evidence/sensitive-scan-result.json`); 게시 전 스테이징 사전 스캔도 `PASS_0_HITS`.
- **상태 유지**: `approval_issued=false`, `REAL_EXECUTION_LAYER_READY=false`, `PRE_A=NOT_RUN`, `PRE_A_SATISFIED=0`, `HK_D7=NOT_ISSUED`, `EXECUTION=BLOCKED`, 실제 663건 `NOT_RUN`, `actual_billing_microusd=null`, `additional_charge_ceiling_microusd=0`.
- **미확인·잔여 위험**: `00-C1-R1-DESIGN-REMEDIATION.md` §8 U1~U20 및 잔여 위험(1인 HK 구조, Free private 보호 브랜치 미가정으로 앵커는 탐지·차단이며 예방은 `NOT_ESTABLISHED`, DG-3 실측 전까지 `sudo -n`·uid 강하·cap 0·L3 실제 강제 `UNCONFIRMED`, GitHub 서비스 의존).
- **경계**: R1은 설계 보완이며 구현·프로브·PRE-A 실측·실제 제품 663건 실행은 별도 HK 승인 대상입니다(설계 작업 중 외부 변경 0회).

## 4. 이 게시물의 경계·투명 고지

- **게시**: HK 승인에 따라 `rhk103/DART-`(감사자료 전용 공개 저장소)에 새 폴더 `iaas-c1-remediation-r1-pilot-021/`만 추가하는 **단일 비강제 fast-forward 커밋**. 부모 커밋 `de42a9cb1968565fcc9ddce3344abf0ff867f9d7`(D-03 P2-R12 게시 커밋, 무관·무수정), 직전 IAAS 게시 커밋 `d402459c994001bef6f7fd87c78e717514488c43`(Pilot-020). 기존 폴더 수정·삭제 0, 강제 푸시 0, `D-03` 미혼합, `rhk103/dart` 무접촉.
- **구성**: 제어 3파일(`00-CONTROL-MANIFEST.json`, `01-REVIEW-REQUEST.md`, `SHA256SUMS.txt`) + `c1-remediation-design-r1/` 원본 23파일 = **26파일**. `iaas-c1-remediation-pilot-020-all8.zip` 포함 여부를 체크섬(`SHA256SUMS.txt` 22항목)과 대조해 무누락 게시합니다.
- **공개 저장소**: 인터넷 누구나 볼 수 있고 Git 이력은 영구 보존됩니다. 민감정보(PII·시크릿·VM IP·전화·이메일) 0건 스캔 후 게시하며, 원본 문서 안의 샌드박스 경로 문자열(`/workspace/...`)은 기존 Pilot-001~020과 동일하게 원본 그대로 투명 고지합니다.
- **최종 승인권자**: HK 단독. 이 패키지는 승인 기록·환경 지정서·실행 권한이 아니며 어떤 권한도 부여하지 않습니다(`approval_issued=false`).

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `round: 2`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② `C1D-N01~C1D-N18` 18건별 R1 보완 검토 결과와 근거(문서·행·수치·해시 핀), ③ `MR-01~MR-07` 각 자료의 확인 결과, ④ `DG-1~DG-6` 결정 게이트 R1 재검토, ⑤ 신규 결함·잔여 위험·경계 표기 검토, ⑥ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요.

요약 JSON 필수 필드(`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-C1-REMEDIATION-DESIGN-PILOT-021"`
- `in_reply_to`: `"IAAS-C1-REMEDIATION-DESIGN-01"` (동일 스레드 원 작업 단위)
- `reply_to_message_id`: `"MSG-e5ed43c6faf6e558b2c4e3ba4b6ba445"` (`00-CONTROL-MANIFEST.json`의 `message_id` 값)
- `round`: `2`
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CONTROL-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R1이 요구를 충족하고 중대한 결함 없음) / `"CONDITIONAL"`(조건·수정 권고 있음) / `"FAIL"`(중대 결함·구조 오류로 추가 수정 필요) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_disposition_review`: 객체 하나에 `C1D-N01`~`C1D-N18` **18개 키**. 각 값: `{"disposition": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `mr_review`: 객체 하나에 `MR-01`~`MR-07` **7개 키**. 각 값: `{"disposition": "ACCEPTED|PARTIAL|MISSING", "summary": "...", "evidence_ref": "..."}`
- `decision_gate_review`: 객체 하나에 `DG-1`~`DG-6` **6개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}`
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `ledger_and_approval_trust_model_review`(R1-A: N01·N02·N03·N04·N06·N10·N11), `c1_execution_environment_and_real_observation_review`(R1-B: N05·N08·N09·N16), `guard_isolation_resource_cost_review`(R1-C: N07·N12·N13·N14·N15·N17), `consistency_and_evidence_review`(R1-D: N18·수치·핀), `pre_a_28_checklist_r1_alignment_review`, `hk_decision_gate_r1_review`, `preservation_905_and_boundary_review`, `round_2_targeted_scope_review`, `new_findings_and_residual_risk_review`, `internal_consistency_and_hash_pin_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CONTROL-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `c1-remediation-design-r1/00-C1-R1-DESIGN-REMEDIATION.md`, `c1-remediation-design-r1/04-TRACEABILITY-N01-N18.json` 등). 최소한 `REQUEST`와 `c1-remediation-design-r1/00-C1-R1-DESIGN-REMEDIATION.md`를 포함해 주세요.
- `findings`: 신규로 발견한 사항 배열(없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택), "status": "OPEN|CLOSED|PARTIAL|NOT_VERIFIED"}`
- `additional_material_requests`: 추가 자료 요청 배열(없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-31T01:00:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover`

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-C1-REMEDIATION-DESIGN-PILOT-021",
  "in_reply_to": "IAAS-C1-REMEDIATION-DESIGN-01",
  "reply_to_message_id": "MSG-e5ed43c6faf6e558b2c4e3ba4b6ba445",
  "round": 2,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CONTROL-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "CONDITIONAL",
  "rationale": "...",
  "finding_disposition_review": {
    "C1D-N01": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N02": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N03": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N04": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N05": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N06": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N07": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N08": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N09": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N10": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N11": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N12": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N13": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N14": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N15": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N16": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N17": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."},
    "C1D-N18": {"disposition": "CLOSED", "summary": "...", "evidence_ref": "..."}
  },
  "mr_review": {
    "MR-01": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "MR-02": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "MR-03": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "MR-04": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "MR-05": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "MR-06": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."},
    "MR-07": {"disposition": "ACCEPTED", "summary": "...", "evidence_ref": "..."}
  },
  "decision_gate_review": {
    "DG-1": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "DG-2": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "DG-3": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "DG-4": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "DG-5": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."},
    "DG-6": {"verdict": "CONDITIONAL", "summary": "...", "evidence_ref": "..."}
  },
  "focus_reviews": {
    "ledger_and_approval_trust_model_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "c1_execution_environment_and_real_observation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "guard_isolation_resource_cost_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "consistency_and_evidence_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "pre_a_28_checklist_r1_alignment_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "hk_decision_gate_r1_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_905_and_boundary_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "round_2_targeted_scope_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "new_findings_and_residual_risk_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "internal_consistency_and_hash_pin_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-REVIEW-REQUEST.md의 sha256>"},
    {"artifact_id": "c1-remediation-design-r1/00-C1-R1-DESIGN-REMEDIATION.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-31T01:00:00Z"
}
```
