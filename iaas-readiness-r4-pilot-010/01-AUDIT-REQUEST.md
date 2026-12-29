# 01 — IAAS 실제 독립 실행 준비 R4 최종 수락 하드닝 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4`) 독립 기술 검토 요청서 (`IAAS-READINESS-R4-PILOT-010`)

- 케이스 ID: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4` · 파일럿 ID: `IAAS-READINESS-R4-PILOT-010` · 단계: **Phase 6 / READINESS-01 검토 스레드 round 5 (R4 최종 수락 하드닝 재검토)** — R4-A~R4-D + RR-01~76 39파일 독립 검토 의견 요청
- 검토 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`d03_isolated: true`** · **`real_regression_663_executed: 0`**
- 회신 대상(`in_reply_to`): `IAAS-READINESS-R3-PILOT-009` (round 4 · 커밋 `b49b93d71b4f42fc482025cfb566de6a1c2d3b1e` · 경로 `iaas-readiness-r3-pilot-009/` · 46파일 · 판정 **`FAIL — FINAL ACCEPTANCE HARDENING REQUIRED`** (Handover v13.5) · 회신 원문 97,051B SHA-256 `6656e04749c779d9242aa88b935a7124a45eac3525b90f0c589fc037966af592`)
- **이 요청은 READINESS-01 스레드의 R4 최종 수락 하드닝 재검토(round 5)입니다.** 실행 제어 계층 재감사 스레드(round 1~5, round 5 `IAAS-EL-R1-CB-FINAL-PILOT-005` = `PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#176057`(완료 시 자동 게시 지시) · HK 입력 카드 응답(2026-12-29 21:17:16 KST — ① `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4` 착수, RDR4-N01·N02 + OBS-01, RR-01~76 → 완료 시 자동 게시 + 단일 ZIP)
- 생성: 2026-12-29T12:34:39Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-c9939edf617a5ed9f999067748a8e19d` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `readiness-01-r4/` **39파일**은 R4 산출물 **원본 바이트 그대로**입니다(`readiness-01-r4/SHA256SUMS.txt` **38/38 OK**, 자기 제외·비순환; 상위 `SHA256SUMS.txt` **41/41 OK** = 제어 2파일 + `readiness-01-r4/` 39파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`).
- 이 폴더를 추가하는 커밋의 부모는 `bdd530d84b324cddebd07823caf50126a14a0f9d`(현재 `main` HEAD, 직전 게시물은 D-03 P2-R5 커밋)입니다. 직전 IAAS 게시물 `iaas-readiness-r3-pilot-009/`(커밋 `b49b93d71b4f42fc482025cfb566de6a1c2d3b1e`)과 그 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra `IAAS-READINESS-R3-PILOT-009` Round 4 판정(`FAIL — FINAL ACCEPTANCE HARDENING REQUIRED`, Handover v13.5)의 **신규 필수 결함 2건**(`RDR4-N01`·`RDR4-N02`: High / P0 2)과 **비차단 권고 1건**(`RDR4-OBS-01`: Medium)에 대응해 `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4` 최종 수락 하드닝(R4-A~R4-D)을 완료했습니다. 이 R4 산출물이 결함을 실제로 해소했는지 원문 코드·JSON·문서 기준으로 독립 재검토해 주세요.
   - Round 4 잔여 PARTIAL 2건(`RDR3-N01`·`RDR2-N05`)의 재판정을 요청합니다 — RDR4-N01·RDR4-N02 교정이 두 PARTIAL 의 원인(디렉터리 측정 오류 통과·호출자 목록에 의한 필수 집합 대체)을 직접 종결하는지 확인해 주세요.
   - Round 4 추가 자료 요청(`RDR4-M01`~`M03`)과 종료 기준(`EX-C01`~`EX-C10`)에도 대응 산출물을 제출했습니다(§2.3, §3).
   - Round 4 에서 `CLOSED` 로 판정된 9건(`RDR3-N02`·`N03`·`N04`·`N05`·`RDR2-N03`·`RDR2-N07`·`RDR1-N06`·`RDR1-N07`·`RDR1-N10`)과 직전 `CLOSED` 유지 7건(`RDR2-N01`·`N02`·`N04`·`N06`·`RDR1-N04`·`N05`·`RDR1-OBS-07`)은 R4 에서 변경·퇴행이 없어야 합니다(RR-01~72 유지 회귀).
2. 특히 아래 **6가지 핵심 검토 항목**을 중점 확인해 주세요: ① **결과 디렉터리 상태 측정 오류 전건 거부·재측정 완료 결합**(R4-A — 두 래퍼 `verify_final_evidence()`: `_evidence_file_kind()` 반환값이 `"dir"` 이 아닌 모든 경우 `FAIL_RESULTS_DIR_INVALID` + 구체 사유, `raw_remeasurement_completed`·`remeasured_output_names` 를 `accepted=true` AND 조건에 결합), ② **고정 필수 출력 집합**(R4-B — `REQUIRED_OUTPUT_NAMES` E2E 4개/Mailbox 2개 상수화, `allowed_output_names` 정확 일치만 허용·그 외 `FAIL_ALLOWED_OUTPUT_SET_MISMATCH`, 재측정 완료 집합 == 고정 집합), ③ **RR 실행기 집합 완전성·동등성 오류 실패 상태**(R4-C — `EXPECTED_RR_IDS` RR-01~76 상수, 유일성·등록==기대·결과==등록·추적표==결과·필수 6그룹 존재, `evaluate_suite_integrity()`, `PARITY_GENERATION_ERROR`/`PARITY_RESULT_NOT_OK`, 위반 시 `rc != 0`), ④ **RR-01~76·교정 전 재현·최종 증거 수락 부정/양성 시험**(R4-D — RR-01~72 유지 + RR-73~76 신규 4묶음, `pre-fix-repro-r4.json` 2/2 → 2/2, `final-evidence-acceptance-negative-results.json` 9그룹), ⑤ **보존·경계**(361/26/19/R1 36/R2 41/R3 43 전건 무변경, `d03_isolated`, `/workspace/dart` 무변경, 실제 제품 663건 0회), ⑥ **승인 후보 R4·게이트**(래퍼 실측 SHA·바이트 핀, `approval_issued=false`, `NOT_READY/BLOCKED`, 0/5).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(RDR4-N01·N02·OBS-01 + RDR3-N01·RDR2-N05 = 5항목), `rr_verification`(RR-01~76 재검증 집계), `focus_reviews`(6개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-READINESS-01-R4-REPORT.md` 본문을 GitHub raw URL 로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 42파일 전체를 담은 **단일 원문 번들**(`all42.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R4 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `ELR1-F07-G1~G5`·`TR-GATE-01~05`는 전부 `UNCONFIRMED`(0/5), `EXEC-02-R1` 승인 후보 R4는 `NOT_READY / BLOCKED` 초안입니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r4-pilot-010/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r4-pilot-010/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 + `readiness-01-r4/` 39파일 = 41줄 체크섬, 자기 제외 비순환, 41/41 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r4-pilot-010/SHA256SUMS.txt` |

### 1.2 `readiness-01-r4/` — `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4` 39파일 (원본 그대로, 1,730,167B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r4-pilot-010/readiness-01-r4/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `readiness-01-r4/00-READINESS-01-R4-REPORT.md` | 15,833 | `e34f93c1e0182a3957ad69a74426429707fe67abdcb6a3ca31023fec4dd6960b` | R4 최종 수락 하드닝 보고서 (R4-A~D 요약·RDR4-N01·N02·OBS-01 해소표·교정 전 재현 2/2·RR-01~76 76/76·실제품 계약 동등성·무변경 실측·미확인·claim boundary) |
| `readiness-01-r4/SHA256SUMS.txt` | 3,865 | `7ce40e495e39ada521c42a86c44d8ce0b8fdd994deceb914373d7c6c194ef740` | readiness-01-r4 38파일 체크섬 목록 (자기 제외, 비순환, 38/38 OK; 원본 그대로) |
| `readiness-01-r4/build_candidate_r4.py` | 54,983 | `287bf07c17c8f5ce73926fb29a9a14b4dfd01aca87b427f5e3ff29903234f2d4` | R4 승인 후보(real-execution-approval-candidate.r4.json) 생성기 (실제 파일 해시 계산) |
| `readiness-01-r4/candidate_validator.py` | 31,185 | `9bbcc60a6b7b8ce407b4d63d5bc25b27451da1607b394ec149abdbf9a881f2e6` | 승인 후보·게이트·역할 ID 계약·최종 봉인·R4 최종 증거 검증기 계약 기계 검증기 |
| `readiness-01-r4/e2e_109_collector_spec-r4.md` | 8,691 | `8d63cba291b1ba80d44cdf872ec6dd8a885de17129a74f75579b4877842c9d81` | READY-04/05/06-R4: E2E v0.1.2 109-ID 상세 수집 래퍼 0.5.0-r4 계약 사양 (R4-A/B 절) |
| `readiness-01-r4/e2e_109_collector_wrapper.py` | 130,842 | `3f5ba558a491d77b5b36f08b7d1a2fb28dafa48de8f95f73b915f351246ce21e` | E2E 109-ID 수집 래퍼 0.5.0-r4 (R4-A/B, 130,842B, sha256 3f5ba558…) |
| `readiness-01-r4/evidence/e2e-collector-final-receipt.synthetic-normal.json` | 4,222 | `e1023949fc69290d6b1b383a8f921b19bcdc61ee1703291e6376c994545ec265` | E2E 합성 정상 실행 최종 봉인 영수증 (process_exit_code 0, final_consistent true) |
| `readiness-01-r4/evidence/e2e-collector-manifest.synthetic-normal.json` | 30,330 | `997a32f7a6a383cfcca93a80f0754b7c9edf81863995feacfb3408d1fd36e4e1` | E2E 합성 정상 실행 잠정 수집 매니페스트 (PROVISIONAL_COLLECTOR_MANIFEST) |
| `readiness-01-r4/evidence/hash-before-snapshot-r4.json` | 172,060 | `a70a2a656d78edc0d955880404acc07e88529a0942a4b15b50d6567ea9714842` | 보존 대상(361/26/19/R1/R2/R3) R4 작업 전 SHA-256 스냅샷 |
| `readiness-01-r4/evidence/mailbox-collector-final-receipt.synthetic-normal.json` | 3,137 | `ee9a68bc380561b8c10cd02754a53db7b7f7c53ba7a1d422a1249252b40f543f` | Mailbox 합성 정상 실행 최종 봉인 영수증 (process_exit_code 0, final_consistent true) |
| `readiness-01-r4/evidence/mailbox-collector-manifest.synthetic-normal.json` | 36,203 | `b0111fb8bb194462899fa2fc68e36580da97a28b76b8a3b04febb53340b18e98` | Mailbox 합성 정상 실행 잠정 수집 매니페스트 (PROVISIONAL_COLLECTOR_MANIFEST) |
| `readiness-01-r4/evidence/pin-set.synthetic.e2e.normal.json` | 2,875 | `12976368be88d21ef9c29d41e733288b55f4608c19b23656855af4e06edcee43` | E2E 합성 전용 pin-set (실제 제품 경로 아님) |
| `readiness-01-r4/evidence/pin-set.synthetic.mailbox.normal.json` | 2,702 | `0cb2c6279fe101f3867624ae8d65e56ece932a613bd01707c981e8708404ecbb` | Mailbox 합성 전용 pin-set (실제 제품 경로 아님) |
| `readiness-01-r4/evidence/pre-fix-repro-r1-preserved.json` | 7,393 | `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137` | R1 교정 전 실패 재현 7건 byte 동일 보존 사본 (7,393B, sha256 117e349c…) |
| `readiness-01-r4/evidence/pre-fix-repro-r2-preserved.json` | 7,719 | `7d283c0267e5138a8fcc343d19e2eef3d3d5c0939bf41530256b54c2b34d9901` | R2 교정 전 실패 재현 6건 byte 동일 보존 사본 (7,719B, sha256 7d283c02…) |
| `readiness-01-r4/evidence/pre-fix-repro-r3-preserved.json` | 10,416 | `79bd1367dacc8d50846956e9d69f212efe0796dc262a025e97946f18fbb53e27` | R3 교정 전 실패 재현 5건 byte 동일 보존 사본 (10,416B, sha256 79bd1367…) |
| `readiness-01-r4/evidence/synthetic-validation-r4.json` | 2,997 | `56a4817490cc26d7bd7fc7e10b348ee6713371c0ab0de5114a0ef4b93d946563` | 합성 정상 실행 요약 (E2E 109 / Mailbox 130 실제 ID, trace 4단계 17/15/14/6·83건, product_execution_count=0) |
| `readiness-01-r4/final-evidence-acceptance-negative-results.json` | 271,538 | `8fcdb2637aaed8088fbcdcdd88f3daa45b156477d5607f3be3936c30a5360485` | R4 최종 증거 수락 부정·양성 시험 관측 (RR-61~65·72~75 9그룹, 파일별 재측정 bytes·sha256·match, pre_fix_repro 교정 전후) |
| `readiness-01-r4/fixtures/synth_e2e/e2e_child_runner.py` | 199 | `06ceac1283d113c91ad1256cb083259f8e2f0c944fed8c299850870d5612d25f` | E2E 합성 fixture 중첩 자식 러너 (제품 코드 아님) |
| `readiness-01-r4/fixtures/synth_e2e/e2e_integration_policy.json` | 308 | `b302f10b7c3ef66c1dd7fb4a2bd3e9c45d1fd7333a6074302eeed4869d9c1c18` | E2E 합성 fixture 정책 (temp_area 1필드 치환 대상, 제품 코드 아님) |
| `readiness-01-r4/fixtures/synth_e2e/e2e_integration_tests.py` | 32,886 | `7ac72fb3632c2df2ef80a74362336009c68cac81dc334ccf7a1d8c2f23b33917` | E2E 합성 fixture 테스트 드라이버 (실제 동결 v0.1.2 ID 109개·23그룹, 제품 코드 아님) |
| `readiness-01-r4/fixtures/synth_e2e/e2e_integrator.py` | 428 | `3a90316ddb3098ba304aa021e4b84bf976155aafb077235774dcba77867436da` | E2E 합성 fixture integrator 대역 (제품 코드 아님) |
| `readiness-01-r4/fixtures/synth_mailbox/durable_mailbox.py` | 3,650 | `817351389155d1284ccf1dcb787b2e7c75569c929eae1bac970459489d51212a` | Mailbox 합성 fixture 대역 (동결 durable_mailbox v0.13 아님) |
| `readiness-01-r4/fixtures/synth_mailbox/e2e-demo-trace.json` | 279 | `317f1ff02a1117b5438cc8623b56b878a6bb69f75ae73fa1c1b5635a1ba86e1e` | Mailbox 합성 trace (실제 동결 trace 동등 구조: 최상위 12키·4단계 steps 17/15/14/6·counterexamples 83건·summary 6필드, 값은 합성) |
| `readiness-01-r4/fixtures/synth_mailbox/mailbox_tests.py` | 32,442 | `86be2ae359282759a40bf725f8c750c86dbb29b7a615019ee612f9d556d8fbf3` | Mailbox 합성 fixture 테스트 드라이버 (실제 동결 v0.13 ID 130개·18그룹, 제품 코드 아님) |
| `readiness-01-r4/hash-verification-r4.json` | 7,388 | `336123d531db661f784c4777ac828c3e1f26acc811994860d753e699b17afa8f` | 361/26/19 + R1 36/R2 41/R3 43 전후 실측 SHA-256 대조 + 파일별 changed/missing/added 진단 (all_identical=true) |
| `readiness-01-r4/hash_verify_r4.py` | 17,292 | `172ca9f948704ad416132273fb4771f56a17f5ab58e6190c736ab4f571bc0392` | 361/26/19 + R1/R2/R3 전후 실측 SHA-256 대조기 R4 (expected/pre/post 분리, diagnose_maps) |
| `readiness-01-r4/mailbox_130_collector_spec-r4.md` | 10,302 | `cc24be3ff109e693a267a4959505784507c34c11c8b61a8e26dada9d931654eb` | READY-04/05/06-R4: Durable Mailbox v0.13 130-ID 전용 수집 래퍼 0.4.0-r4 계약 사양 (R4-A/B 절) |
| `readiness-01-r4/mailbox_130_collector_wrapper.py` | 139,209 | `e4319d90a8810a9e3530f935d2969288e2df9ca1a94d996cd129668f5e2a8e86` | Mailbox 130-ID 전용 수집 래퍼 0.4.0-r4 (R4-A/B, 실제 ID Z-04/SUITE-02, trace 독립 검증, 139,209B, sha256 e4319d90…) |
| `readiness-01-r4/mailbox_130_expected_ids.json` | 1,640 | `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f` | Mailbox 130 기대 ID 핀 (동결 v0.13 실측, 1,640B, R1·R2·R3 와 byte 동일) |
| `readiness-01-r4/pre-fix-repro-r4.json` | 11,871 | `8b2a8cc52e6a423f206c8a44436a54c187e050bbb0c5f56ab6a0e1e505fb9641` | 교정 전 실패 재현 2/2 (PRE-R4-01·02: RDR4-N01·N02, R1 7·R2 6·R3 5 보존 메타 포함) |
| `readiness-01-r4/product-contract-parity-results.json` | 15,083 | `2501cfc783de3281fd5bff61b4a01740bb88288522aea1bf790b8d4026a517c3` | 실제품 계약 동등성 읽기 전용 대조 결과 (ok=true, trace_parity.ok=true, product_executed=false) |
| `readiness-01-r4/product_contract_parity.py` | 17,921 | `d689c8b3e354cdc1bef41cb770a125ffc98000d5713b07317dce2d985c853d3c` | 실제품 계약 동등성 읽기 전용 대조기 (trace parity 포함) |
| `readiness-01-r4/r4_harness.py` | 11,071 | `4c53d3f8a665d2d17af7cbdee25999abacc4eb96fad1a568f1ceb12cf3f48352` | R4 합성 시나리오·pin-set 하네스 (실제품 ID 기대 목록) |
| `readiness-01-r4/real-execution-approval-candidate.r4.json` | 78,727 | `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f` | R4 승인 후보 재생성 (미발급, NOT_READY/BLOCKED, 78,727B, sha256 9a96c147…, 래퍼 R4 실측 핀 결합) |
| `readiness-01-r4/rr-01-76-results.json` | 344,883 | `97d60c9492f2df980842fe892b5b796f68f38aef6da1d7eb84fd1fb8d769e756` | RR-01~76 검증 결과 (76/76 PASS, 0 FAIL, RR-01~72 유지 + RR-73~76 신규, parity PASS, suite_integrity ok) |
| `readiness-01-r4/rr-traceability.json` | 23,983 | `0fe52cdac53c52a6d5184c244e0ec7d1ece6acf749228d63778b09d3004b25d1` | RR↔요구사항·결함·테스트 함수·EX-C 추적표 (76행) |
| `readiness-01-r4/run_pre_fix_repro.py` | 15,919 | `2048b882bf37ccccdb07ba85a3bf81d50c9fece72d833a4b0ba9d5660fdab9ac` | 교정 전 실패 재현기 (pre-fix-repro-r4.json 생성, R1·R2·R3 보존 사본 포함) |
| `readiness-01-r4/run_rr_tests.py` | 167,695 | `2c6fedcd5b58999580b85c7a8635de0f1a61fc846ade527bb35ee75e6d97f645` | RR-01~76 필수 합성·정적 검증 매트릭스 실행기 (R4-C EXPECTED_RR_IDS·evaluate_suite_integrity 결합) |

### 1.3 먼저 읽을 순서 (권장)

1. `readiness-01-r4/00-READINESS-01-R4-REPORT.md` — R4 최종 수락 하드닝 보고서 (R4-A~D 요약·RDR4-N01·N02·OBS-01 해소표·교정 전 재현 2/2·RR-01~76 76/76·실제품 계약 동등성·무변경 실측·미확인·claim boundary; 이 요청서 §5에 원문 그대로 수록)
2. `readiness-01-r4/rr-01-76-results.json` · `readiness-01-r4/rr-traceability.json` · `readiness-01-r4/pre-fix-repro-r4.json` · `readiness-01-r4/final-evidence-acceptance-negative-results.json` — RR-01~76 결과·추적표·교정 전 실패 재현 2건(+ R1 7·R2 6·R3 5 보존 메타)·최종 증거 수락 부정·양성 시험 관측(9그룹: RR-61~65·72~75)
3. `readiness-01-r4/e2e_109_collector_wrapper.py` · `readiness-01-r4/e2e_109_collector_spec-r4.md` — E2E 109-ID 래퍼 `0.5.0-r4` (R4-A/B)
4. `readiness-01-r4/mailbox_130_collector_wrapper.py` · `readiness-01-r4/mailbox_130_collector_spec-r4.md` · `readiness-01-r4/mailbox_130_expected_ids.json` — Mailbox 130-ID 래퍼 `0.4.0-r4` (R4-A/B)
5. `readiness-01-r4/product-contract-parity-results.json` · `readiness-01-r4/product_contract_parity.py` — 실제품 계약 동등성 읽기 전용 대조 (R4-C trace parity 포함)
6. `readiness-01-r4/hash-verification-r4.json` · `readiness-01-r4/hash_verify_r4.py` — 361/26/19 + R1 36/R2 41/R3 43 전후 실측 SHA-256 대조·파일별 changed/missing/added 진단 (R4-D)
7. `readiness-01-r4/real-execution-approval-candidate.r4.json` · `readiness-01-r4/candidate_validator.py` — 승인 후보 R4·검증기 (R4-D)
8. `readiness-01-r4/run_rr_tests.py` · `readiness-01-r4/run_pre_fix_repro.py` · `readiness-01-r4/r4_harness.py` — R4 검증 실행기·재현기·하네스
9. `readiness-01-r4/evidence/` · `readiness-01-r4/fixtures/` — 합성 정상 실행 매니페스트·최종 봉인 영수증·pin-set·합성 fixture 소스 (제품 코드 아님)

> 참고: R4 가 수정하지 않은 기존 산출물 — READINESS-01 원본 19파일은 `iaas-readiness-pilot-006/readiness/`(`571b5a50…`)에, READINESS-01-R1 36파일은 `iaas-readiness-r1-pilot-007/readiness-01-r1/`(`a68621f7…`)에, READINESS-01-R2 41파일은 `iaas-readiness-r2-pilot-008/readiness-01-r2/`(`c10474c1…`)에, READINESS-01-R3 43파일은 `iaas-readiness-r3-pilot-009/readiness-01-r3/`(`b49b93d7…`)에 그대로 보존되어 있습니다. R4 폴더에는 R4 산출물 39파일만 있습니다. 361 기준선 원본 파일·이전 의존성 26파일 원본은 공개 게시하지 않았습니다(해시 증명·인벤토리 JSON만 제출).

## 2. 재검토 체크리스트 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4`)

아래 각 결함에 대해 **R4 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Round 4 신규 결함 3건 해소 확인 (`RDR4-N01`·`RDR4-N02`·`RDR4-OBS-01`)

| ID | 심각도 | Round 4 판정(요지) | R4 교정 위치 | 확인 포인트 (RR) |
|---|---|---|---|---|
| **RDR4-N01** | High / P0 | 두 최종 증거 검증기의 `_evidence_file_kind()` 는 일반 측정 오류를 `error:<Type>` 으로 반환하지만 `results_dir` 상태 검사에 해당 오류를 거부하는 분기가 없어, `rd_kind` 가 `dir` 이 아니면 필수 원시 파일 재측정·경로 검증·목록 및 conflict 검사가 모두 생략되고 다른 문서 조건이 정상이면 `accepted=true` 가 가능 | R4-A · 래퍼 2종 **`0.5.0-r4`/`0.4.0-r4`** `verify_final_evidence()` | `results_dir` 의 `_evidence_file_kind()` 반환값이 **`"dir"` 이 아닌 모든 경우**(`error:<Type>`, `missing`, `symlink`, `regular`, `other`)에 `FAIL_RESULTS_DIR_INVALID` + 구체 사유(`error:<Type>` 는 `RESULTS_DIR_STATE_UNVERIFIABLE:<kind>`)를 기록하고 재측정 단계를 수행하지 않는다. `directory_state_verified`·`directory_boundary_verified`·`listing_verified`·`raw_remeasurement_completed`(bool)·`remeasured_output_names` 를 기록하고, `accepted=true` 는 `acceptance_conditions` 전부의 AND 로만 성립한다 (RR-73, RR-75, PRE-R4-01) |
| **RDR4-N02** | High / P0 | `allowed_output_names` 가 기본 후보별 필수 원시 출력 집합을 대체해 파일 재측정 범위와 누락 탐지 기준을 동시에 축소할 수 있음 | R4-B · 래퍼 2종 | 고정 필수 원시 출력 집합 `REQUIRED_OUTPUT_NAMES`(E2E 4개 / Mailbox 2개)를 상수화하고 실제 검증 대상은 항상 이 고정 집합이다. `allowed_output_names` 는 기본값 `None` 이거나 고정 집합과 **정확히 일치**(문자열 `list`, 중복 0)할 때만 허용; 축소·초과·중복·오타·비목록 자료형은 `FAIL_ALLOWED_OUTPUT_SET_MISMATCH`(+`_DETAIL:*`)로 명시 거부한다. 실제 재측정 완료 집합이 고정 집합과 정확히 일치하는지 `accepted=true` 조건에 직접 결합했다 (RR-74, RR-75, PRE-R4-02) |
| **RDR4-OBS-01** | Medium / 권고 | 현재 RR 집계는 등록 시험의 실패 수 및 결과 맵에 존재하는 최종 증거 그룹에 의존한다. 기대 RR ID와 등록·결과·추적표의 정확한 집합 일치, 중복 0 및 필수 6그룹 존재 검사를 실행기 자체의 필수 조건으로 권고 | R4-C · `run_rr_tests.py` | 기대 RR ID 집합 `EXPECTED_RR_IDS`(RR-01~76, 76개)를 상수화. 시험 ID 유일성·등록==기대·결과==등록·추적표==결과·부정 시험 필수 6그룹(`RR-61~65·72`) 존재를 검사하는 `evaluate_suite_integrity()` 를 실행기 자체에 결합해 누락·중복·불일치 시 `rc != 0`. 제품 계약 동등성 생성 오류도 `PARITY_GENERATION_ERROR:<Type>`/`PARITY_RESULT_NOT_OK` 별도 실패 상태로 명시하고 `rc != 0` 조건에 포함 (RR-76) |

### 2.2 Round 4 잔여 PARTIAL 2건 재판정

| ID | Round 4 판정 | R4 교정 위치 | 확인 포인트 |
|---|---|---|---|
| **RDR3-N01** | PARTIAL — 기본 경로 교정, 디렉터리 측정 오류 및 필수 집합 대체 문제 잔존 | R4-A/B · 래퍼 2종 | `results_dir` 비-dir 상태 전건 거부 + 재측정 완료 AND 결합, `REQUIRED_OUTPUT_NAMES` 고정 + `allowed_output_names` 정확 일치만 허용 (RR-73~75, PRE-R4-01/02) |
| **RDR2-N05** | PARTIAL — 최종 원시 증거 재검증의 수행 강제 미완 | R4-A · 래퍼 2종 | `raw_remeasurement_completed`·`remeasured_output_names` 를 `accepted=true` AND 조건에 직접 결합, 결과 디렉터리 측정 오류 시 재측정 생략이 성공으로 연결되지 않음 (RR-73, RR-75) |

- Round 4 에서 `CLOSED` 로 판정된 9건(`RDR3-N02`·`N03`·`N04`·`N05`·`RDR2-N03`·`RDR2-N07`·`RDR1-N06`·`RDR1-N07`·`RDR1-N10`)과 직전 `CLOSED` 유지 7건(`RDR2-N01`·`N02`·`N04`·`N06`·`RDR1-N04`·`N05`·`RDR1-OBS-07`)은 R4 에서 변경·퇴행이 없어야 합니다(회귀 확인 RR-01~72 유지).
- **잔여 미확정(이번 R4 범위 밖, 기존 상태 유지)**: `RDR1-OBS-02`·`OBS-06`·`OBS-08` — R4 에서 해소된 것으로 주장하지 않습니다.

### 2.3 Astra Round 4 추가 자료 요청(`RDR4-M01`~`M03`) 대응

| 요청 | Round 4 요청 요지 | R4 제출 대응 |
|---|---|---|
| `RDR4-M01` | 후속 승인 범위 내 교정 시 두 수집기에서 디렉터리 측정 오류, 잘못된 필수 출력 목록 및 재측정 미완료를 항상 명시적으로 거부하는 동일 합성 반례의 교정 전후 결과(`e2e_109_collector_wrapper.py`·`mailbox_130_collector_wrapper.py`·`final-evidence-acceptance-negative-results.json`) | R4-A/B 래퍼 2종 `0.5.0-r4`/`0.4.0-r4`, `final-evidence-acceptance-negative-results.json`(RR-61~65·72~75 9그룹 전건 `status=PASS`, `summary.all_pass=true`, `pre_fix_repro` 블록에 `pre-fix-repro-r4.json` 요약·항목별 R3→R4 교정 전후 관측) |
| `RDR4-M02` | 기존 72개 회귀 유지와 RR-73~75 필수 보강 및 RR-76 집계 완전성 권고 일괄 확인(`run_rr_tests.py`·`rr-01-76-results.json`·`rr-traceability.json`·`pre-fix-repro-r4.json`) | R4-D: RR-01~76 **76/76 PASS**(`RR-01~72` 유지 + `RR-73~76` 신규), `suite_integrity.integrity_ok=true`(`integrity_errors=[]`), `parity_status=PASS`, `pre-fix-repro-r4.json` 2/2 → 2/2 |
| `RDR4-M03` | 변경 수집기의 새 핀, 미발급 후보 상태 및 기존 361/26/19/R1/R2/R3 증거의 분리 보존 확인(`real-execution-approval-candidate.r4.json`·`hash-verification-r4.json`·`SHA256SUMS.txt`) | R4-D: `real-execution-approval-candidate.r4.json`(래퍼 R4 실측 SHA·바이트 핀, 미발급 `NOT_READY/BLOCKED`), `hash-verification-r4.json`(361/26/19/R1 36/R2 41/**R3 43** `all_identical=true`), `SHA256SUMS.txt` 38/38 OK(+ 상위 41/41 OK) |

### 2.4 핵심 검토 항목 6가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **6개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `results_dir_state_and_remeasurement_acceptance_review` | R4-A · 결과 디렉터리 상태 측정 오류 거부·재측정 완료 결합 (`RDR4-N01`, `RDR3-N01`, `RDR2-N05`) | 두 래퍼 `verify_final_evidence()`: `_evidence_file_kind()` 가 `"dir"` 이 아닌 모든 반환값(`error:<Type>`·`missing`·`symlink`·`regular`·`other`)에 `FAIL_RESULTS_DIR_INVALID`·`RESULTS_DIR_STATE_UNVERIFIABLE:<kind>` 명시 거부, `directory_state_verified`·`directory_boundary_verified`·`listing_verified`·`raw_remeasurement_completed`·`remeasured_output_names` 기록, 재측정 미완료가 성공으로 연결되지 않음, `accepted=true` == `acceptance_conditions` 전부 AND |
| `fixed_required_output_set_review` | R4-B · 고정 필수 출력 집합 (`RDR4-N02`) | `REQUIRED_OUTPUT_NAMES` 고정(E2E 4 / Mailbox 2), `allowed_output_names` 는 `None` 또는 정확 일치(문자열 list·중복 0)만 허용, 축소·확장·중복·오타·비목록 자료형 전건 `FAIL_ALLOWED_OUTPUT_SET_MISMATCH`, 삭제 파일 누락 탐지 유지(`REQUIRED_OUTPUT_MISSING`), 재측정 완료 집합 == 고정 집합을 `accepted=true` 조건에 결합 |
| `rr_suite_integrity_and_parity_error_review` | R4-C · RR 실행기 집합 완전성·동등성 오류 실패 상태 (`RDR4-OBS-01`) | `EXPECTED_RR_IDS`(RR-01~76) 상수, 유일성·등록==기대·결과==등록·추적표==결과·필수 6그룹(`RR-61~65·72`) 존재 검사 `evaluate_suite_integrity()`, `PARITY_GENERATION_ERROR:<Type>`/`PARITY_RESULT_NOT_OK` 별도 실패 상태, 위반 시 실행기 `rc != 0` (누락·중복·결과 불일치·추적표 불일치·그룹 누락·동등성 오류 CLI 시나리오) |
| `rr_01_76_and_pre_fix_repro_review` | R4-D · RR-01~76·교정 전 재현·최종 증거 수락 시험 | RR-01~76 76/76 PASS(RR-01~72 유지 + RR-73~76 4묶음), `rr-traceability.json`, `pre-fix-repro-r4.json` 2/2 → 2/2(PRE-R4-01·02) + R1 7·R2 6·R3 5 보존, `final-evidence-acceptance-negative-results.json` 9그룹(RR-61~65·72·73·74·75), `product_execution_count=0` |
| `preservation_and_boundaries_review` | R4-D · 보존·경계 | `hash-verification-r4.json`: 361(361파일/19,449,397B)·26(26파일/1,822,768B)·19(19파일/369,197B)·R1 36(SHA256SUMS 35/35)·R2 41(SHA256SUMS 40/40)·**R3 43**(SHA256SUMS 42/42) 전건 `identical=true` changed/missing/added 0; `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 추가 비용 `$0`, 승인 발급 0 |
| `candidate_and_gates_review` | R4-D · 승인 후보 R4·게이트 | `real-execution-approval-candidate.r4.json` 래퍼 실측 SHA·바이트 핀(R4 래퍼 2종 결합), `candidate_validator.py` 전 항목 PASS(게이트 배열 완전성·순환 0·자동 승격 차단·OS 비동등·미발급 실행 거부·템플릿 분리·`wrapper_pins_match_actual_files`·`candidate_contracts_consistent`·`final_evidence_verifier_v4_contract_consistent`), `approval_issued=false`, `NOT_READY/BLOCKED`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, open items 27(dispatch-blocking 16 / final-only 11 / POST·IN 0), `supersedes` R3 후보 원문 보존 |

### 2.5 RR-01~76 검증 매트릭스 확인 포인트

- `rr-01-76-results.json`: **총 76 / PASS 76 / FAIL 0**, `parity_status=PASS`, `suite_integrity.integrity_ok=true`(`integrity_errors=[]`), `product_execution_count=0`, `candidate_sha256`·`wrapper_sha256` 2종 핀 일치(R4 래퍼 2종), 실행 시각 `2026-12-29T12:25:43Z`.
- RR-01~72 는 R3 시험을 그대로 유지(동일 시험 함수, R4 래퍼·fixture 로 재실행)하고 **RR-73~76 4개 묶음**을 신규 추가했습니다: RR-73 `results_dir` 상태 측정 오류·비디렉터리 상태·재측정 미완료 거부 / RR-74 `allowed_output_names` 축소·확장·중복·오타·자료형 오류 거부 / RR-75 실제 재측정 완료 집합(E2E 4·Mailbox 2) 정확 일치 양성·부정 / RR-76 실행기 집합 완전성·동등성 오류 `rc != 0`.
- `rr-traceability.json` (76행): RR 76건 각각의 요구사항·테스트 함수(`run_rr_tests.py::rrNN`)·관련 결함(`RDR4-Nxx`/`RDR3-Nxx`/`RDR2-Nxx`/`RDR1-Nxx`)·EX-C 매핑.
- `pre-fix-repro-r4.json`: 교정 전 실패 재현 **2/2**(`PRE-R4-01` RDR4-N01, `PRE-R4-02` RDR4-N02; 전건 `reproduced=true`·`fixed_in_r4=true`) + 기존 R1 7건(`evidence/pre-fix-repro-r1-preserved.json`, 7,393B, sha256 `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137`)·R2 6건(`evidence/pre-fix-repro-r2-preserved.json`, 7,719B, sha256 `7d283c0267e5138a8fcc343d19e2eef3d3d5c0939bf41530256b54c2b34d9901`)·R3 5건(`evidence/pre-fix-repro-r3-preserved.json`, 10,416B, sha256 `79bd1367dacc8d50846956e9d69f212efe0796dc262a025e97946f18fbb53e27`) byte 동일 별도 보존.
- `final-evidence-acceptance-negative-results.json`: RR-61~65·72(필수 6그룹, 전건 존재) + RR-73·74·75(R4 신규) = **9그룹** 수록(`summary.all_pass=true`, `required_case_groups_present=true`). 각 사례에 `accepted`, `reasons`, `results_dir_kind`, `required_raw_output_files`, `allowed_output_set_verified`, `directory_state_verified`, `directory_boundary_verified`, `listing_verified`, `raw_remeasurement_completed`, `remeasured_output_names`, `acceptance_conditions`, 파일별 `recorded_bytes`·`recorded_sha256`·`measured_kind`·`measured_bytes`·`measured_sha256`·`bytes_match`·`sha256_match` 를 포함. 모든 부정 사례는 독립 실행한 정상 합성 시나리오의 봉인 직후 변형·주입이며(동결 제품·361/26/19/R1/R2/R3 무변경), 양성 기준선(RR-72·RR-75)은 E2E 4파일·Mailbox 2파일 독립 재측정 후 `accepted=true`.
- `evidence/synthetic-validation-r4.json`: E2E 109-ID fixture·Mailbox 130-ID fixture 정상 실행 결과(합성 전용, 제품 실행 0) 및 수집 매니페스트 2종·최종 봉인 영수증 2종·합성 pin-set 2종·사전 해시 스냅샷.
- 검증은 **합성 fixture + 정적 검증만**입니다. 실제 제품 663건(runtime 296 · adapter 128 · mailbox 130 · e2e 109)은 실행하지 않았습니다.

### 2.6 경계·미확인·정직 표기 확인

- `approval_issued: false` / `NOT_READY` / `BLOCKED` — 어떤 R4 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED**, `TR-GATE-01~05` = **0/5 UNCONFIRMED**, 실제 제품 `663건` = **`NOT_RUN`(0회)** — 이 상태값이 R4 에서 자동 승격되지 않았는지 확인해 주세요.
- `L0+L1+L2` 를 `L3` 와 동등 인정하지 않았는지, `os_readonly_enforcement` 가 `UNCONFIRMED` 로 유지되는지 확인해 주세요.
- `d03_isolated: true`, `/workspace/dart` 무변경, 추가 비용 `$0`, 외부 발송·AI 호출 0건.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R4 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위(R4-A~R4-D)**: R4-A 두 수집기의 결과 디렉터리 상태 측정 오류 전건 거부·재측정 완료 결합(`RDR4-N01`·`RDR3-N01`·`RDR2-N05`) / R4-B 고정 필수 원시 출력 집합·`allowed_output_names` 정확 일치(`RDR4-N02`·`RDR3-N01`) / R4-C RR 실행기 집합 완전성·동등성 오류 실패 상태(`RDR4-OBS-01`) / R4-D 교정 전 재현·RR-01~76·후보 R4 재생성·보존.
- **검증 결과**: RR-01~76 **76/76 PASS · 0 FAIL** (`rr-01-76-results.json`, 344,883B, sha256 `97d60c9492f2df980842fe892b5b796f68f38aef6da1d7eb84fd1fb8d769e756`; `rr-traceability.json`, 23,983B, sha256 `0fe52cdac53c52a6d5184c244e0ec7d1ece6acf749228d63778b09d3004b25d1`), `suite_integrity.integrity_ok=true`, `parity_status=PASS`, 교정 전 실패 재현 **2/2 → 2/2** (`pre-fix-repro-r4.json`, 11,871B, sha256 `8b2a8cc52e6a423f206c8a44436a54c187e050bbb0c5f56ab6a0e1e505fb9641`), **`product_execution_count = 0`**.
- **신규 래퍼 2종**:
  - `e2e_109_collector_wrapper.py` **`0.5.0-r4`** — 130,842B, SHA-256 `3f5ba558a491d77b5b36f08b7d1a2fb28dafa48de8f95f73b915f351246ce21e` (R4-A/B)
  - `mailbox_130_collector_wrapper.py` **`0.4.0-r4`** — 139,209B, SHA-256 `e4319d90a8810a9e3530f935d2969288e2df9ca1a94d996cd129668f5e2a8e86` (R4-A/B)
  - R3 래퍼(보존·무수정): E2E `0.4.0-r3` `2fd29122a40d25eb6588b503318933cf0583bdb82a146aaa2e6c791294239252` 123,598B · Mailbox `0.3.0-r3` `8d3695a24b1051061782d226b86702ea34e315ae481c9aeb583d65bc5eeb4210` 131,959B
- **실제품 계약 동등성 대조** (`product-contract-parity-results.json`, 15,083B, sha256 `2501cfc783de3281fd5bff61b4a01740bb88288522aea1bf790b8d4026a517c3`): `ok=true` · mailbox `ok=true` · e2e `ok=true` · `read_only_static_check=true` · `product_executed=false`. Mailbox 동결 v0.13 130행·고유 130·18그룹(`Z-04` 1건·`SUITE-02` 1건); E2E 동결 v0.1.2 109행·고유 109·23그룹(`SUITE-02-FAILURE-INJECTION-EXIT-NONZERO` 1건); `trace_parity.ok=true` — trace_version `IAAS-MB-OFFLINE-E2E-TRACE-4`·최상위 12키·4단계 step 수 17/15/14/6·counterexamples entries 83건·summary 6필드 동일, `validate_trace_document`·`check_trace_z04_consistency` 실제 trace·합성 trace 통과, 동결 결과·trace 전후 SHA 무변경.
- **보존 대상 무변경 전후 SHA-256** (`hash-verification-r4.json`, 7,388B, sha256 `336123d531db661f784c4777ac828c3e1f26acc811994860d753e699b17afa8f`, `all_identical=true`):
  - 361 보존 후보: 361파일 / 19,449,397B, aggregate `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3`, changed/missing/added `0/0/0`
  - 26 이전 의존성: 26파일 / 1,822,768B, aggregate `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319`, changed/missing/added `0/0/0`
  - 기존 READINESS-01 19파일: 19파일 / 369,197B, aggregate `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca`, changed/missing/added `0/0/0`
  - 기존 READINESS-01-R1 36파일: 36파일 / 760,757B, aggregate `3effd1e7e84c5d206eaeb687ee8a3ee65ef92869b12bdeceabcb89cf66cd845d`, `sha256sum -c` **35/35 OK**, `SHA256SUMS.txt` 자체 sha256 `91054462c10bfc5b99982c56d0fb99c784b87fefc382f3ea2cba53b30513dccb` — 무수정
  - 기존 READINESS-01-R2 41파일: 41파일 / 956,373B, aggregate `e5d7169ebfc5a1df482e587e3ad3921bd4dc301c76f9cb3d9743952b5353c7ef`, `sha256sum -c` **40/40 OK**, `SHA256SUMS.txt` 자체 sha256 `6e6416029337f9b3040ec94465162fd2412399da537aa84cfe9ad757ec1ace50` — 무수정
  - 기존 READINESS-01-R3 43파일: 43파일 / 1,324,323B, aggregate `219882653efe78153efc0e31243f7a66695506d09d4c3d877854393fbecb6df0`, `sha256sum -c` **42/42 OK**, `SHA256SUMS.txt` 자체 sha256 `558159f18d0ea29559275cac6f09c168dd12476d51c6c253d2ad70a04b1af013` — 무수정
  - 관측 범위: 361·26 = 기대 목록 파일 실측 비교(디렉터리 added 미관측 명시), 19·R1·R2·R3 = 디렉터리 전체 열거(added 관측 포함) + R1/R2/R3 는 `SHA256SUMS.txt` 전수 대조.
- **합성 정상 실행** (`evidence/synthetic-validation-r4.json`, 2,997B, sha256 `56a4817490cc26d7bd7fc7e10b348ee6713371c0ab0de5114a0ef4b93d946563`, 합성 fixture 전용):
  - E2E 109-ID: `manifest_ok=true`, collector `PASS`, 원본 rc 0, collected 109, 중첩 자식 rc `[1]`, `approved_output_write_events=4`, `core_detail_semantics_ok=true`, 최종 봉인 영수증 존재
  - Mailbox 130-ID: `manifest_ok=true`, collector `PASS`, 원본 rc 0, collected 130, 중첩 자식 rc `[1]`, `trace_z04_row_pass=true`, `trace_schema_valid=true`, `trace_z04_consistency_ok=true`, `trace_section_steps={normal_session:17, crash_and_resume:15, stale_fencing:14, recovery_crash_resume:6}`, `trace_counterexamples_total=83`, `core_detail_semantics_ok=true`, `fixture_ids_are_real_product_ids=true`, `frozen_trace_unchanged=true`, 최종 봉인 영수증 존재
- **최종 증거 수락 부정·양성 시험** (`final-evidence-acceptance-negative-results.json`, 271,538B, sha256 `8fcdb2637aaed8088fbcdcdd88f3daa45b156477d5607f3be3936c30a5360485`): RR-61~65·72·73·74·75 9그룹 전건 `status=PASS`, `summary.all_pass=true`, `required_case_groups_present=true` — RR-73 `results_dir` 측정 오류(`error:PermissionError` 주입)·심볼릭링크·파일 경로·원시 파일 측정 실패 거부, RR-74 `allowed_output_names` 축소·확장·중복·오타·자료형 오류 거부 + 정확 일치 목록 양성, RR-75 정상 양성(`raw_remeasurement_completed=true`, `remeasured_output_names` E2E 4개/Mailbox 2개) + 필수 파일 삭제·디렉터리 교체·추가 파일 부정, `pre_fix_repro` 블록에 R3→R4 교정 전후 관측.
- **Mailbox 130 기대 ID 핀**: `mailbox_130_expected_ids.json` 130 IDs / 1,640B, SHA-256 `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f` (R1·R2·R3 와 byte 동일).
- **승인 후보 R4** (`real-execution-approval-candidate.r4.json`): 78,727B, SHA-256 `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f`. `approval_unit_proposed=IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1`, `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `approval_authority=HK_SOLE_APPROVER`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `execution_metrics.real_execution_count=0`, `independent_execution=NOT_RUN`, `auto_promotion_allowed=false`, `d03_isolated=true`. `wrapper_pins` 가 R4 래퍼 2종의 실제 SHA·바이트와 결합(E2E 0.5.0-r4 130,842B, Mailbox 0.4.0-r4 139,209B). `supersedes`: `real-execution-approval-candidate.r3.json`(76,145B, `8c30749d…`, 원문 무수정 보존). `candidate_validator.py` 전 항목 PASS(게이트 배열 완전성·순환 0·미확인 자동 승격 차단·OS 비동등·미발급 실행 거부·템플릿 분리·`wrapper_pins_match_actual_files=true`·`candidate_contracts_consistent=true`·`required_role_id_contract_consistent=true`·`final_seal_receipt_contract_declared=true`·`final_evidence_verifier_v4_contract_consistent=true`), `verifier_version="r4"`, `fixed_required_output_set=true`, `required_raw_output_count` 2/4, `allowed_output_names_cannot_shrink_or_replace=true`, `results_dir_non_dir_kind_rejected=true`, `raw_remeasurement_completion_is_acceptance_condition=true`, R4 record_type/schema(`*_R4`, `r4.0`). open items **27개**(dispatch-blocking 16 / final-acceptance-only 11 / POST·IN blocking dispatch 0), hk 결정 요청 7건, 템플릿 `approved_by=null`·`required_approver="HK"`·`ledger_consumable=false`.
- **경계**: `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued` 는 항상 `false` 입니다. `00-CASE-MANIFEST.json` 의 `approval_issued` 도 `false` 이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건 실행 0회**: R4 의 모든 실행 검증은 **합성 fixture**(제품 코드 아님: `fixtures/synth_e2e/`·`fixtures/synth_mailbox/`)와 정적 검증입니다. 실제 E2E 109·Mailbox 130·Adapter 128·Runtime 296 결과는 `NOT_RUN`입니다.
- **게이트 상태 유지**: `ELR1-F07-G1~G5` = 0/5 UNCONFIRMED, `TR-GATE-01~05` = 0/5 UNCONFIRMED. PRE_EXEC 승인·실측·CONTROLLED RUN 전에는 어떤 게이트도 승격되지 않습니다.
- **OS 수준 읽기 전용 강제(L3) 미실측**: 이 컨테이너는 `unshare -m` EPERM·`max_user_namespaces=0`·`CapEff=0` 으로 L3 불가이며, 실행자 호스트 PRE_EXEC 실측 전까지 `os_readonly_enforcement.status = UNCONFIRMED` 입니다. `L0+L1+L2` 는 defense-in-depth 이며 L3 와 자동 동등 인정하지 않습니다. 실행 중 일시 쓰기(transient writes)도 관측 수단이 없어 `UNCONFIRMED` 로 표기합니다.
- **내용 스냅샷 관측 범위**: 실제 이전 트랙 영역(`old_track_temp_root`)은 승인 관측 범위 밖이므로 내용 스냅샷을 수행하지 않고 UNCONFIRMED 로 둡니다. 내용 해시 대조에 의한 내용 변경 검출은 합성 시나리오의 승인 temp 영역에서만 시연합니다. 실제 이전 영역의 내용 변경을 입증했다는 뜻이 아닙니다.
- **Mailbox 합성 trace 는 구조 동등**입니다 — 4단계 step action 이름·길이·counterexamples ID/구조·summary 는 실제 동결 trace 와 동일하되, 각 step 의 input/observed 값·entry detail 은 합성 fixture 값입니다(실제 제품 동작 재현이 아님).
- **E2E fixture 상세값**은 실제 ID 행에 합성 값·상세를 붙인 구조/계약 동등성 검증이며 실제 E2E v0.1.2 시나리오 동작을 재현하지 않습니다.
- **보존 검증 361·26 의 added 범위**: 기대 목록 밖 디렉터리는 무단 스캔하지 않으므로 added 는 미관측입니다(`added_detection_scope="NOT_OBSERVED_TARGET_LIST_SCOPE_ONLY"`). 19·R1·R2·R3 집합만 디렉터리 전체 열거 범위입니다.
- **교정 전 재현 2건과 RR 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아닙니다.
- **원본 19·R1 36·R2 41·R3 43 참조**: R4 가 수정하지 않은 기존 READINESS-01 원본 19파일은 `iaas-readiness-pilot-006/readiness/`(`571b5a50…`)에, R1 36파일은 `iaas-readiness-r1-pilot-007/readiness-01-r1/`(`a68621f7…`)에, R2 41파일은 `iaas-readiness-r2-pilot-008/readiness-01-r2/`(`c10474c1…`)에, R3 43파일은 `iaas-readiness-r3-pilot-009/readiness-01-r3/`(`b49b93d7…`)에 그대로 있습니다. 361 기준선 파일·이전 의존성 26파일 원본은 공개 게시하지 않았습니다(해시 증명·인벤토리 JSON만 제출). 필요 시 `additional_material_requests` 로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL 로 읽지 못하면 HK 가 게시본 42파일 전체를 담은 **단일 원문 번들**(`all42.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`readiness-01-r4/00-READINESS-01-R4-REPORT.md` 바이트 그대로)

# 00 — IAAS INDEPENDENT EXECUTION READINESS-01-R4 최종 수락 하드닝 보고서

| 구분 | 내용 |
|---|---|
| 승인 단위 | `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4` (`RDR4-N01·N02 + OBS-01`, `RR-01~76`) |
| 기준 판정 | Astra `IAAS-READINESS-R3-PILOT-009` Round 4 본 판정 `FAIL — FINAL ACCEPTANCE HARDENING REQUIRED` (Handover v13.5, `/workspace/iaas-interop/inbox/IAAS-READINESS-R3-PILOT-009-R4/reply-raw.txt`, 97,051B, sha256 `6656e04749c779d9242aa88b935a7124a45eac3525b90f0c589fc037966af592`) |
| 산출 시각 | 2026-12-29 (KST) |
| 산출물 디렉터리 | `/workspace/downloads/iaas-independent-execution-readiness-01-r4/` |
| 상태 | **R4 초안 완료 · 미승인 · 실제 제품 663건 실행 0** (`product_execution_count = 0`) |
| 게이트 | `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED 유지** · `TR-GATE-01~05` = **0/5 UNCONFIRMED 유지** · `approval_issued = false`, `NOT_READY / BLOCKED` |
| 경계 | D-03 완전 분리(IAAS 전용). 보존 361·Legacy 26·기존 READINESS-01 19·R1 36·R2 41·**R3 43파일** 전건 무수정(전후 SHA 실측). 동결 제품(ENV-V·Runtime v0.28.4·Adapter v0.1.1·Mailbox v0.13·E2E v0.1.2·Track B/C-R1·CB-FINAL v1.3.1) 무수정. `/workspace/dart` 미접촉. 추가 비용 $0. GitHub push 0. |

## 1. 한눈 요약 (R4-A ~ R4-D)

| 묶음 | 대상 결함 | 결과 |
|---|---|---|
| R4-A | `RDR4-N01` High / P0 | 두 래퍼 `verify_final_evidence()`: `results_dir` 의 `_evidence_file_kind()` 반환값이 **`"dir"` 이 아닌 모든 경우**(`error:<Type>`, `missing`, `symlink`, `regular`, `other`)에 `FAIL_RESULTS_DIR_INVALID` + 구체 사유(`error:<Type>` 는 `RESULTS_DIR_STATE_UNVERIFIABLE:<kind>`)를 기록하고 재측정 단계를 수행하지 않는다. `directory_state_verified`·`directory_boundary_verified`·`listing_verified`·`raw_remeasurement_completed`(bool)·`remeasured_output_names` 를 기록하고, `accepted=true` 는 `acceptance_conditions` 전부의 AND 로만 성립한다. |
| R4-B | `RDR4-N02` High / P0 | 고정 필수 원시 출력 집합 `REQUIRED_OUTPUT_NAMES`(E2E 4개 / Mailbox 2개)를 상수화하고 실제 검증 대상은 항상 이 고정 집합이다. `allowed_output_names` 는 기본값 `None` 이거나 고정 집합과 **정확히 일치**(문자열 `list`, 중복 0)할 때만 허용; 축소·초과·중복·오타·비목록 자료형은 `FAIL_ALLOWED_OUTPUT_SET_MISMATCH`(+`_DETAIL:*`)로 명시 거부한다. 실제 재측정 완료 집합이 고정 집합과 정확히 일치하는지 `accepted=true` 조건에 직접 결합했다. |
| R4-C | `RDR4-OBS-01` Medium / 권고 | `run_rr_tests.py`: 기대 RR ID 집합 `EXPECTED_RR_IDS`(RR-01~76, 76개)를 상수화. 시험 ID 유일성·등록==기대·결과==등록·추적표==결과·부정 시험 필수 6그룹(`RR-61~65·72`) 존재를 검사하는 `evaluate_suite_integrity()` 를 실행기 자체에 결합해 누락·중복·불일치 시 `rc != 0`. 제품 계약 동등성 생성 오류도 `PARITY_GENERATION_ERROR:<Type>`/`PARITY_RESULT_NOT_OK` 별도 실패 상태로 명시하고 `rc != 0` 조건에 포함. |
| R4-D | 교정 전 재현·회귀·후보·보존 | **`pre-fix-repro-r4.json` 2/2 재현 → 2/2 교정**(R3 래퍼 원본에서 RDR4-N01·N02 재현, R4 래퍼에서 동일 입력 명시 거부 — E2E·Mailbox 양쪽), **`rr-01-76-results.json` 76/76 PASS**(parity PASS, suite_integrity errors 0), `final-evidence-acceptance-negative-results.json`(R3 6그룹 유지 + RR-73~75 + 교정 전후 비교), `real-execution-approval-candidate.r4.json` 재생성(R3 후보 `8c30749d…` supersede), `hash-verification-r4.json`(361/26/19/R1 36/R2 41/R3 43 전건 무변경, `all_identical=true`), `SHA256SUMS.txt` 비순환 체크섬 전건 OK |

## 2. 신규 결함 RDR4-N01·N02·OBS-01 해소표

| 결함 | 심각도 | 해소 위치 | 핵심 교정 | 검증 RR |
|---|---|---|---|---|
| RDR4-N01 | High / P0 | R4-A · 래퍼 2종 `0.5.0-r4`/`0.4.0-r4` | `results_dir` 상태 단일 허용(`dir`), 그 외 전건 `FAIL_RESULTS_DIR_INVALID`; `raw_remeasurement_completed`·`remeasured_output_names` 를 `accepted=true` AND 조건에 직접 결합 | RR-73, RR-75, PRE-R4-01 |
| RDR4-N02 | High / P0 | R4-B · 래퍼 2종 | `REQUIRED_OUTPUT_NAMES` 고정(4/2), `allowed_output_names` 정확 일치만 허용·그 외 `FAIL_ALLOWED_OUTPUT_SET_MISMATCH`; 재측정 완료 집합 == 고정 집합을 `accepted=true` 조건에 직접 결합 | RR-74, RR-75, PRE-R4-02 |
| RDR4-OBS-01 | Medium / 권고 | R4-C · `run_rr_tests.py` | `EXPECTED_RR_IDS`(76) 상수, 등록·결과·추적표·필수 6그룹·동등성 상태 완전성 검사, 위반 시 실행기 `rc != 0` | RR-76 |

- R3 교정(R3-A~D, RR-01~72)과 선행 CLOSED 9건은 그대로 유지된다(RR-01~72 전건 PASS).
- `RDR3-N01`·`RDR2-N05` PARTIAL 의 원인(디렉터리 측정 오류 통과·호출자 목록에 의한 필수 집합 대체)이 R4-A/B 로 직접 종결된다.

## 3. 교정 전 실패 재현 (`pre-fix-repro-r4.json`, 2/2 → 2/2)

| ID | 결함 | 교정 전(R3 래퍼 0.4.0-r3 / 0.3.0-r3) | 교정 후(R4 래퍼 0.5.0-r4 / 0.4.0-r4) |
|---|---|---|---|
| PRE-R4-01 | RDR4-N01 | 정상 봉인 후 `results_dir` 의 `_evidence_file_kind()` 만 `error:PermissionError` 반환하도록 시험용 주입(파일 무변경) → **E2E·Mailbox 모두 `accepted=true`, `reasons=[]`** (재측정 전체 생략, 재현) | 양쪽 모두 `accepted=false`, `RESULTS_DIR_STATE_UNVERIFIABLE:error:PermissionError` + `FAIL_RESULTS_DIR_INVALID`, `directory_state_verified=false`, `raw_remeasurement_completed=false`, `remeasured_output_names=[]`, `results_dir_kind_is_dir=false` |
| PRE-R4-02 | RDR4-N02 | 필수 원시 파일 1개 삭제 + 축소된 `allowed_output_names`(필수 집합 − 1) 전달 → **E2E·Mailbox 모두 `accepted=true`, `reasons=[]`** (검증 범위·누락 탐지 기준 축소, 재현) | 양쪽 모두 `accepted=false`, `FAIL_ALLOWED_OUTPUT_SET_MISMATCH` + `REQUIRED_OUTPUT_MISSING:<삭제 파일>`, `required_raw_output_files` 는 고정 4/2 유지, `remeasured_output_names` E2E 3개/Mailbox 1개, `raw_remeasurement_completed=false` |

기존 재현 자료 byte 동일 보존 사본(R4 `evidence/`):
- R1 7건 `pre-fix-repro-r1-preserved.json` (7,393B, sha256 `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137`)
- R2 6건 `pre-fix-repro-r2-preserved.json` (7,719B, sha256 `7d283c0267e5138a8fcc343d19e2eef3d3d5c0939bf41530256b54c2b34d9901`)
- R3 5건 `pre-fix-repro-r3-preserved.json` (10,416B, sha256 `79bd1367dacc8d50…`)

## 4. RR-01~76 검증 결과 (`rr-01-76-results.json`)

- 집계: **총 76 / PASS 76 / FAIL 0** (제품 실행 0, 합성 fixture + 정적 검증만), `parity_status=PASS`, `suite_integrity.integrity_ok=true`(`integrity_errors=[]`).
- RR-01~72 는 R3 시험을 그대로 유지(동일 시험 함수, R4 래퍼·fixture 로 재실행)하고 **RR-73~76** 을 신규 추가했다. 추적표 `rr-traceability.json` (RR ↔ 요구사항 ↔ 결함·묶음 ↔ 테스트 함수).

| RR | 입력 및 상황 | 필수 기대 결과 | 판정 |
|---|---|---|---|
| RR-73 | `results_dir` 상태 측정 오류(`error:PermissionError` 주입)·심볼릭 링크·파일 경로, 원시 파일 1개 측정 실패 주입(E2E·Mailbox 양쪽) | 전건 `FAIL_RESULTS_DIR_INVALID` 명시 거부·`accepted=false`·`raw_remeasurement_completed=false`·재측정 완료 집합 누락 확인 | **PASS** |
| RR-74 | `allowed_output_names` 축소(3/1)·확장(5/3)·중복·오타·문자열·정수·dict·혼합 list, 필수 파일 삭제+축소 목록(E2E·Mailbox 양쪽) + 정확 일치 목록 양성 대조 | 불일치·비목록 전건 `FAIL_ALLOWED_OUTPUT_SET_MISMATCH` 거부, `required_raw_output_files` 고정 4/2 유지, 삭제 파일 누락 `REQUIRED_OUTPUT_MISSING` 유지, 정확 일치 목록은 `accepted=true` | **PASS** |
| RR-75 | 정상 증거 양성 + 필수 파일 삭제·디렉터리 교체·추가 파일 부정(E2E·Mailbox 양쪽) | 양성 `accepted=true`, `raw_remeasurement_completed=true`, `remeasured_output_names` == E2E 4개/Mailbox 2개, `acceptance_conditions` 전부 true. 부정은 완료 집합 불일치/`listing_verified=false` 로 `accepted=false` | **PASS** |
| RR-76 | 등록·결과·추적표·필수 6그룹 누락·중복·불일치·동등성 생성 오류 시뮬레이션 + 실행기 CLI 서브프로세스 스펙 7종 | `EXPECTED_RR_IDS`(RR-01~76) 집합 일치·중복 0. CLI: valid `rc=0`, missing/duplicate/result mismatch/trace mismatch/group missing/parity error 전건 `rc=1` | **PASS** |

## 5. 최종 증거 수락 부정·양성 시험 (`final-evidence-acceptance-negative-results.json`)

- 수록 그룹: `RR-61, RR-62, RR-63, RR-64, RR-65, RR-72`(필수 6그룹, **전건 존재**) + `RR-73, RR-74, RR-75`(R4 신규) — `summary.all_pass=true`, `required_case_groups_present=true`.
- 각 사례에 `accepted`, `reasons`, `results_dir_kind`, `required_raw_output_files`, `allowed_output_set_verified`, `directory_state_verified`, `directory_boundary_verified`, `listing_verified`, `raw_remeasurement_completed`, `remeasured_output_names`, `acceptance_conditions`, 파일별 `recorded_bytes`·`recorded_sha256`·`measured_kind`·`measured_bytes`·`measured_sha256`·`bytes_match`·`sha256_match` 를 포함.
- `pre_fix_repro` 블록에 `pre-fix-repro-r4.json` 요약·항목별 관측(R3→R4 동일 반례 교정 전후 비교, E2E·Mailbox 양쪽)을 수록했다.
- 모든 부정 사례는 **독립 실행한 정상 합성 시나리오**에서 그 시나리오의 봉인 직후에 변형·주입을 가한 것(동결 제품·361/26/19/R1/R2/R3 무변경). 양성 기준선(RR-72·RR-75)은 E2E 4파일·Mailbox 2파일을 독립 재측정해 `manifest.outputs`·기록값·현재 디스크 SHA가 모두 일치함을 확인한 뒤 `accepted=true` 를 얻는다.

## 6. 실측·산출물 검증 수치

### 6.1 신규 래퍼 2종 (R4)

| 파일 | 버전 | 바이트 | SHA-256 |
|---|---|---:|---|
| `e2e_109_collector_wrapper.py` | `0.5.0-r4` | 130,842 | `3f5ba558a491d77b5b36f08b7d1a2fb28dafa48de8f95f73b915f351246ce21e` |
| `mailbox_130_collector_wrapper.py` | `0.4.0-r4` | 139,209 | `e4319d90a8810a9e3530f935d2969288e2df9ca1a94d996cd129668f5e2a8e86` |

R3 래퍼(보존, 무수정): E2E `0.4.0-r3` 123,598B `2fd29122a40d25eb…` · Mailbox `0.3.0-r3` 131,959B `8d3695a24b105106…`. `mailbox_130_expected_ids.json` 1,640B `481368b0577c9910…` (R1·R2·R3와 byte 동일).

### 6.2 실제 실행 승인 후보 R4 (`real-execution-approval-candidate.r4.json`)

- 78,727 bytes, sha256 `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f`
- `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `product_execution_count=0`, `execution_metrics.independent_execution=NOT_RUN`, `d03_isolated=true`
- `supersedes`: `real-execution-approval-candidate.r3.json` (76,145B, `8c30749d5b1dd979…`) — R1/R2/R3 원문 무수정 보존 기록
- `candidate_validator.py` 전 항목 PASS: 게이트 배열 완전성·순환 0·미확인 자동 승격 차단·OS 비동등·미발급 실행 거부·템플릿 분리·`wrapper_pins_match_actual_files=true`·`candidate_contracts_consistent=true`·`required_role_id_contract_consistent=true`·`final_seal_receipt_contract_declared=true`·**`final_evidence_verifier_v4_contract_consistent=true`**
- `wrapper_pins` 가 R4 래퍼 2종의 실제 SHA·바이트와 결합(E2E 0.5.0-r4 130,842B, Mailbox 0.4.0-r4 139,209B)
- mailbox/e2e target `final_evidence_verifier_contract`: `verifier_version="r4"`, `fixed_required_output_set=true`, `required_raw_output_count` 2/4, `allowed_output_names_cannot_shrink_or_replace=true`, `results_dir_non_dir_kind_rejected=true`, `raw_remeasurement_completion_is_acceptance_condition=true`, R4 record_type/schema(`*_R4`, `r4.0`)

### 6.3 실제품 계약 동등성 대조 (`product-contract-parity-results.json`)

- 15,083 bytes, sha256 `2501cfc783de3281fd5bff61b4a01740bb88288522aea1bf790b8d4026a517c3`, `ok=true` — R4 래퍼의 `validate_result_structure`·`validate_trace_document`·`check_trace_z04_consistency`·상세 의미 검증 함수를 실제 동결 제품 결과·trace(읽기 전용)에 적용해 통과 확인. 동결 제품 실행 0.

### 6.4 보존 해시 검증 (`hash-verification-r4.json`)

- 7,388 bytes, sha256 `336123d531db661f784c4777ac828c3e1f26acc811994860d753e699b17afa8f`, `all_identical=true`
- 전 세트 전후 실측 `changed/missing/added = 0`
  - `361`: 361파일, aggregate `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3`
  - `26`: 26파일, aggregate `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319`
  - `19`: 19파일, aggregate `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca`
  - `r1_36`: 36파일 760,757B, aggregate `3effd1e7e84c5d206eaeb687ee8a3ee65ef92869b12bdeceabcb89cf66cd845d`, SHA256SUMS 35/35 OK
  - `r2_41`: 41파일 956,373B, aggregate `e5d7169ebfc5a1df482e587e3ad3921bd4dc301c76f9cb3d9743952b5353c7ef`, SHA256SUMS 40/40 OK
  - `r3_43`: 43파일 1,324,323B, aggregate `219882653efe78153efc0e31243f7a66695506d09d4c3d877854393fbecb6df0`, SHA256SUMS 42/42 OK

### 6.5 기타 산출물

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `pre-fix-repro-r4.json` | 11,871 | `8b2a8cc52e6a423f206c8a44436a54c187e050bbb0c5f56ab6a0e1e505fb9641` |
| `rr-01-76-results.json` | 344,883 | `97d60c9492f2df980842fe892b5b796f68f38aef6da1d7eb84fd1fb8d769e756` |
| `rr-traceability.json` | 23,983 | `0fe52cdac53c52a6d5184c244e0ec7d1ece6acf749228d63778b09d3004b25d1` |
| `final-evidence-acceptance-negative-results.json` | 271,538 | `8fcdb2637aaed8088fbcdcdd88f3daa45b156477d5607f3be3936c30a5360485` |
| `hash-verification-r4.json` | 7,388 | `336123d531db661f784c4777ac828c3e1f26acc811994860d753e699b17afa8f` |
| `real-execution-approval-candidate.r4.json` | 78,727 | `9a96c1473ab3dc4283540a69a8fd53eb60f74fa18f644a991e73e6d121722d7f` |

## 7. 게이트·승인 경계·금지 사항

- `approval_issued=false`, `NOT_READY / BLOCKED`, `ledger_consumable=false`.
- `ELR1-F07-G1~G5` = 0/5 UNCONFIRMED, `TR-GATE-01~05` = 0/5 UNCONFIRMED 유지(자동 승격 없음).
- 실제 제품 663건 독립 실행 = `NOT_RUN` (Runtime 296 / Adapter 128 / Mailbox 130 / E2E 109).
- D-03 완전 분리, 운영 PostgreSQL·네트워크·추가 비용 $0, GitHub push 0.
- 실제 실행은 별도 hk 승인 레코드 발급 전 금지.

## 8. 다음 단계 (READINESS-01 Round 5 검토 자료 — RDR4-M01~M03 대응)

1. `RDR4-M01`: `e2e_109_collector_wrapper.py`, `mailbox_130_collector_wrapper.py`, `final-evidence-acceptance-negative-results.json` — 디렉터리 측정 오류·잘못된 필수 출력 목록·재측정 미완료에 대한 동일 합성 반례의 교정 전후 결과 수록.
2. `RDR4-M02`: `run_rr_tests.py`, `rr-01-76-results.json`, `rr-traceability.json`, `pre-fix-repro-r4.json` — RR-01~72 유지 + RR-73~76 및 실행기 집합 완전성 확인.
3. `RDR4-M03`: `real-execution-approval-candidate.r4.json`, `hash-verification-r4.json`, `SHA256SUMS.txt` — 새 핀·미발급 후보·기존 361/26/19/R1/R2/R3 분리 보존 확인.
4. 게시(GitHub push)와 ZIP 전달은 메인 에이전트가 별도 수행한다(이 작업에서 push 미수행).

## 9. 산출물 검증 한계

- 본 보고서의 모든 검증은 합성 fixture 와 정적 대조만 수행했다. 실제 동결 제품 실행·독립 재실행은 0건이며, RR 76/76 은 제출 기준 합성·정적 결과다.
- 보존 해시 검증은 361/26 = 기대 목록 파일 범위, 19 = 디렉터리 전체 열거, R1/R2/R3 = 디렉터리 전체 열거 + SHA256SUMS.txt 전수 대조 범위다.
- 임시 작업 디렉터리(`/workspace/.tmp/iaas_readiness_r4/`)는 완료 후 삭제했고 `__pycache__`/`.pyc` 는 남기지 않았다.

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 신규 결함 3건(`RDR4-N01`·`RDR4-N02`·`RDR4-OBS-01`) + 잔여 PARTIAL 2건(`RDR3-N01`·`RDR2-N05`) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ Round 4 에서 `CLOSED` 로 판정된 9건과 직전 `CLOSED` 유지 7건의 회귀 무변경 확인, ④ RR-01~76 검증 매트릭스 재검증 결과(통과 확인·미흡 항목), ⑤ 6개 핵심 검토 항목별 검토 결과(결과 디렉터리 상태·재측정 완료 결합·고정 필수 출력 집합·RR 실행기 집합 완전성·RR/교정 전 재현·보존/경계·후보/게이트), ⑥ 원문 코드·JSON 대조 근거(파일:행 인용), ⑦ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑧ 미확인·경계 표기 검토, ⑨ 종료 기준(`EX-C01`~`EX-C10`) 충족 여부, ⑩ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4"`
- `pilot_id`: `"IAAS-READINESS-R4-PILOT-010"`
- `in_reply_to`: `"IAAS-READINESS-R3-PILOT-009"`
- `reply_to_message_id`: `"MSG-c9939edf617a5ed9f999067748a8e19d"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `5` (READINESS-01 스레드 round 4 `FAIL — FINAL ACCEPTANCE HARDENING REQUIRED` 이후 R4 최종 수락 하드닝 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R4 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **5개 항목** 배열 — `RDR4-N01`·`RDR4-N02`·`RDR4-OBS-01`(3) + 잔여 PARTIAL 2건(`RDR3-N01`·`RDR2-N05`). 각 원소: `{"id": "RDR4-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `rr_verification`: 객체 하나 — `{"total": 76, "verified_pass": <int>, "verified_fail": <int>, "failed_rr_ids": [<실패 RR id>], "summary": "...", "evidence_ref": "..."}` (RR-01~76 재검증 집계)
- `focus_reviews`: 객체 하나에 아래 **6개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `results_dir_state_and_remeasurement_acceptance_review`, `fixed_required_output_set_review`, `rr_suite_integrity_and_parity_error_review`, `rr_01_76_and_pre_fix_repro_review`, `preservation_and_boundaries_review`, `candidate_and_gates_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `readiness-01-r4/00-READINESS-01-R4-REPORT.md`, `readiness-01-r4/rr-01-76-results.json`, `readiness-01-r4/e2e_109_collector_wrapper.py`, `readiness-01-r4/mailbox_130_collector_wrapper.py`, `readiness-01-r4/real-execution-approval-candidate.r4.json` 등). 최소한 `REQUEST`와 `readiness-01-r4/00-READINESS-01-R4-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-29T23:30:00Z`)
- (권장, 선택) `exit_criteria_assessment`(`EX-C01`~`EX-C10`), `recommended_disposition`, `verification_scope`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-INDEPENDENT-EXECUTION-READINESS-01-R4",
  "pilot_id": "IAAS-READINESS-R4-PILOT-010",
  "in_reply_to": "IAAS-READINESS-R3-PILOT-009",
  "reply_to_message_id": "MSG-c9939edf617a5ed9f999067748a8e19d",
  "round": 5,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "RDR4-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR4-N02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR4-OBS-01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR3-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR2-N05", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "rr_verification": {
    "total": 76,
    "verified_pass": 76,
    "verified_fail": 0,
    "failed_rr_ids": [],
    "summary": "...",
    "evidence_ref": "..."
  },
  "focus_reviews": {
    "results_dir_state_and_remeasurement_acceptance_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "fixed_required_output_set_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "rr_suite_integrity_and_parity_error_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "rr_01_76_and_pre_fix_repro_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_and_boundaries_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "candidate_and_gates_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "readiness-01-r4/00-READINESS-01-R4-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-29T23:30:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK 의 단일 원문 번들(`all42.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale` 에 어떤 경로로 파일을 수신했는지 적어 주세요.
