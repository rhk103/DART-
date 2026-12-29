# 01 — IAAS 실제 독립 실행 준비 R2 일괄 교정 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2`) 독립 기술 검토 요청서 (`IAAS-READINESS-R2-PILOT-008`)

- 케이스 ID: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2` · 파일럿 ID: `IAAS-READINESS-R2-PILOT-008` · 단계: **Phase 6 / READINESS-01 검토 스레드 round 3 (R2 교정 재검토)** — R2-A~R2-G + RR-01~60 41파일 독립 검토 의견 요청
- 검토 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`d03_isolated: true`** · **`real_regression_663_executed: 0`**
- 회신 대상(`in_reply_to`): `IAAS-READINESS-R1-PILOT-007` (round 2 · 커밋 `a68621f77485da7b9b8771192baa481d6dad4807` · 경로 `iaas-readiness-r1-pilot-007/` · 39파일 · 판정 **`FAIL — REMEDIATION REQUIRED`** · 회신 원문 95,104B SHA-256 `ba132f955d0e9602f73ced4112cad96e2659554a1c5acfc787a407dc296141af`)
- **이 요청은 READINESS-01 스레드의 R2 교정 재검토(round 3)입니다.** 실행 제어 계층 재감사 스레드(round 1~5, round 5 `IAAS-EL-R1-CB-FINAL-PILOT-005` = `PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#176057`(완료 시 자동 게시 지시) · HK 입력 카드 응답(2026-12-29 18:38:32 KST — ① `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2` 일괄 교정 착수, R2-A~G + RR-01~60 → 완료 시 자동 게시 + 단일 번들 ZIP 전달)
- 생성: 2026-12-29T10:07:54Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-a35881997830844ccd4d820cd776784f` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `readiness-01-r2/` **41파일**은 R2 산출물 **원본 바이트 그대로**입니다(`readiness-01-r2/SHA256SUMS.txt` **40/40 OK**, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`).
- 이 폴더를 추가하는 커밋의 부모는 `a68621f77485da7b9b8771192baa481d6dad4807`(현재 `main` HEAD, 직전 IAAS 게시물 `iaas-readiness-r1-pilot-007/` 커밋)입니다. 직전 IAAS 게시물 `iaas-readiness-r1-pilot-007/`과 그 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra `IAAS-READINESS-R1-PILOT-007` Round 2 판정(`FAIL — REMEDIATION REQUIRED`, Handover v13.3)의 **신규 결함 7건**(`RDR2-N01`~`N07`: Critical 1 · High 4 · Medium 2)과 **Round 1 잔여 PARTIAL 6건**(`RDR1-N04`·`N05`·`N06`·`N07`·`N10`·`RDR1-OBS-07`)에 대응해 `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2` 일괄 교정(R2-A~R2-G)을 완료했습니다. 이 R2 산출물이 결함을 실제로 해소했는지 원문 코드·JSON·문서 기준으로 독립 재검토해 주세요.
2. 특히 아래 **7가지 핵심 검토 항목**을 중점 확인해 주세요: ① **Mailbox 130-ID 래퍼 `0.2.0-r2`**(R2-A/C/D/E — 실제 동결 ID `Z-04`/`SUITE-02` 교정·PRE 정적 상호 대조), ② **E2E 109-ID 래퍼 `0.3.0-r2`**(R2-C/D/E), ③ **실제품 계약 동등성**(R2-B — 합성 fixture 실제 ID 전환·동결 결과 읽기 전용 대조), ④ **구조 오류 실패 증거 보존**(R2-D), ⑤ **기존 영역 관측 범위 분리·최종 봉인 영수증**(R2-E), ⑥ **보존 검증기 실측 진단**(R2-F — `hash_verify.py`·`hash-verification-r2.json`), ⑦ **게이트·승인 후보 R2 + RR-01~60/교정 전 재현 6/6**(R2-G).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(RDR2-N01~N07 7건 + Round 1 잔여 PARTIAL 6건 = 13항목), `rr_verification`(RR-01~60 재검증 집계), `focus_reviews`(7개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-READINESS-01-R2-REPORT.md` 본문을 GitHub raw URL 로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 44파일 전체를 담은 **단일 원문 번들**(`all44.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R2 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `ELR1-F07-G1~G5`·`TR-GATE-01~05`는 전부 `UNCONFIRMED`(0/5), `EXEC-02-R1` 승인 후보 R2는 `NOT_READY / BLOCKED` 초안입니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r2-pilot-008/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r2-pilot-008/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 체크섬, 자기 제외 비순환, 2/2 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r2-pilot-008/SHA256SUMS.txt` |

### 1.2 `readiness-01-r2/` — `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2` 41파일 (원본 그대로, 956,373B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r2-pilot-008/readiness-01-r2/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `readiness-01-r2/00-READINESS-01-R2-REPORT.md` | 22,167 | `029e13ae9e8c7921461cd970818a260ad0d75a060e173e878b1df235326d3e47` | R2 일괄 교정 보고서 (R2-A~G 요약·RDR2-N01~N07 해소표·교정 전 재현 6/6·RR-01~60 60/60·실제품 계약 동등성·무변경 실측·미확인·claim boundary) |
| `readiness-01-r2/SHA256SUMS.txt` | 4,019 | `6e6416029337f9b3040ec94465162fd2412399da537aa84cfe9ad757ec1ace50` | readiness-01-r2 40파일 체크섬 목록 (자기 제외, 비순환, 40/40 OK; 원본 그대로) |
| `readiness-01-r2/build_candidate_r2.py` | 47,381 | `f2b19cab9618707b68b424c6ee244328951458a5a6b1330aa76cdb4de37fbb05` | R2 승인 후보(real-execution-approval-candidate.r2.json) 생성기 (실제 파일 해시 계산) |
| `readiness-01-r2/candidate_validator.py` | 26,093 | `62827183a7bccc435d5ea44ccccf67ecbe267713335c60f8990286a4a0544bd3` | 승인 후보·게이트·역할 ID 계약·최종 봉인 계약 기계 검증기 |
| `readiness-01-r2/e2e_109_collector_spec-r2.md` | 3,863 | `fcdf7502a72e27d1dbe422d049dd2e89c51f5a889b819f77242ceeef6b9aaa62` | READY-04/05/06-R2: E2E v0.1.2 109-ID 상세 수집 래퍼 0.3.0-r2 계약 사양 |
| `readiness-01-r2/e2e_109_collector_wrapper.py` | 101,483 | `a2604f7b858d22c6b445b3e82c1b31ea60504b903f73e98f1cda8914d697419c` | E2E 109-ID 수집 래퍼 0.3.0-r2 (R2-C/D/E, 101,483B, sha256 a2604f7b…) |
| `readiness-01-r2/evidence/e2e-collector-final-receipt.synthetic-normal.json` | 1,902 | `f78e8ab910997f325912194b291d6650fa3a7aad73bad7bbe3ed67ac0f7f093e` | E2E 합성 정상 실행 최종 봉인 영수증 (process_exit_code 0, final_consistent true) |
| `readiness-01-r2/evidence/e2e-collector-manifest.synthetic-normal.json` | 28,277 | `eb5f71c213eb20b1adea5cc959994c22c451b5fa9c91ef209769578d5974bd6a` | E2E 합성 정상 실행 잠정 수집 매니페스트 (PROVISIONAL_COLLECTOR_MANIFEST) |
| `readiness-01-r2/evidence/hash-before-snapshot.json` | 151,558 | `105abc8f5d4eb3e4f44d060d48539619ebe7880e7db05b483ecf68a9452f22ad` | 보존 대상(361/26/19) 작업 전 SHA-256 스냅샷 |
| `readiness-01-r2/evidence/mailbox-collector-final-receipt.synthetic-normal.json` | 1,805 | `db046044d5addfc5bc3c92887c039f69ee5d8f2e416fe9ef1058d53a69be9099` | Mailbox 합성 정상 실행 최종 봉인 영수증 (process_exit_code 0, final_consistent true) |
| `readiness-01-r2/evidence/mailbox-collector-manifest.synthetic-normal.json` | 33,373 | `fc16a0827c1b628c86d2a94e60e024b86da2f94a46cbf7af4bb7a3e7726f13d9` | Mailbox 합성 정상 실행 잠정 수집 매니페스트 (PROVISIONAL_COLLECTOR_MANIFEST) |
| `readiness-01-r2/evidence/pin-set.synthetic.e2e.normal.json` | 2,836 | `8bb5803b47718bead314bbe7abe20b3d42b4e82c601e683e7406f881db67192e` | E2E 합성 전용 pin-set (실제 제품 경로 아님) |
| `readiness-01-r2/evidence/pin-set.synthetic.mailbox.normal.json` | 2,663 | `5bc39659563863b923bb50b00d6dcb151722146f6a298d639e2678c83a1aa1b5` | Mailbox 합성 전용 pin-set (실제 제품 경로 아님) |
| `readiness-01-r2/evidence/pre-fix-repro-r1-preserved.json` | 7,393 | `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137` | R1 교정 전 실패 재현 7건 byte 동일 보존 사본 (7,393B, sha256 117e349c…) |
| `readiness-01-r2/evidence/synthetic-validation-r2.json` | 2,713 | `0d51406dc9e4cf0e0399fb3be85ca0b2868483213a4b96f22212ac39e8200e4f` | 합성 정상 실행 요약 (E2E 109 / Mailbox 130 실제 ID, product_execution_count=0) |
| `readiness-01-r2/fixtures/synth_e2e/e2e_child_runner.py` | 199 | `06ceac1283d113c91ad1256cb083259f8e2f0c944fed8c299850870d5612d25f` | E2E 합성 fixture 중첩 자식 러너 (제품 코드 아님) |
| `readiness-01-r2/fixtures/synth_e2e/e2e_integration_policy.json` | 308 | `b302f10b7c3ef66c1dd7fb4a2bd3e9c45d1fd7333a6074302eeed4869d9c1c18` | E2E 합성 fixture 정책 (temp_area 1필드 치환 대상, 제품 코드 아님) |
| `readiness-01-r2/fixtures/synth_e2e/e2e_integration_tests.py` | 30,942 | `99a910c32647816030eab53edecc74a9b5f2ab035fb9704082eb22252e2ce24c` | E2E 합성 fixture 테스트 드라이버 (실제 동결 v0.1.2 ID 109개·23그룹, 제품 코드 아님) |
| `readiness-01-r2/fixtures/synth_e2e/e2e_integrator.py` | 428 | `3a90316ddb3098ba304aa021e4b84bf976155aafb077235774dcba77867436da` | E2E 합성 fixture integrator 대역 (제품 코드 아님) |
| `readiness-01-r2/fixtures/synth_mailbox/durable_mailbox.py` | 3,650 | `817351389155d1284ccf1dcb787b2e7c75569c929eae1bac970459489d51212a` | Mailbox 합성 fixture 대역 (동결 durable_mailbox v0.13 아님) |
| `readiness-01-r2/fixtures/synth_mailbox/e2e-demo-trace.json` | 279 | `317f1ff02a1117b5438cc8623b56b878a6bb69f75ae73fa1c1b5635a1ba86e1e` | Mailbox 합성 기존 trace 대역 (동결 trace 아님) |
| `readiness-01-r2/fixtures/synth_mailbox/mailbox_tests.py` | 24,212 | `70ffece59f0683f230ca0db9a9d0c0da9045efa3cfb64bd9ce758909ae80127b` | Mailbox 합성 fixture 테스트 드라이버 (실제 동결 v0.13 ID 130개·18그룹, 제품 코드 아님) |
| `readiness-01-r2/hash-verification-r2.json` | 4,107 | `57cd85c7039a76b368e9976ef61cdfe3df5e4474a18eaef4006a4f4f1fbfcf8c` | 361/26/19 전후 실측 SHA-256 대조 + 파일별 changed/missing/added 진단 (all_identical=true) |
| `readiness-01-r2/hash_verify.py` | 12,064 | `5b2696fbd88d30832de366148b4fc4eaf35dc4a7dfa15f0cc0abbb8c4e1dd3b9` | 361/26/19 전후 실측 SHA-256 대조기 R2 (expected/pre/post 분리, diagnose_maps) |
| `readiness-01-r2/mailbox_130_collector_spec-r2.md` | 6,444 | `5ad72735bce34b7bba8628fafaa16ffd458e82389821b985ececc740855dcf34` | READY-04/05/06-R2: Durable Mailbox v0.13 130-ID 전용 수집 래퍼 0.2.0-r2 계약 사양 |
| `readiness-01-r2/mailbox_130_collector_wrapper.py` | 102,505 | `21852f2fe24fcab431d14aa674f30919298c3b6d21e1e8fe546e6df1556749fe` | Mailbox 130-ID 전용 수집 래퍼 0.2.0-r2 (R2-A/C/D/E, 실제 ID Z-04/SUITE-02, 102,505B, sha256 21852f2f…) |
| `readiness-01-r2/mailbox_130_expected_ids.json` | 1,640 | `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f` | Mailbox 130 기대 ID 핀 (동결 test-results.json checks[] 에서 생성, 1,640B, R1 과 byte 동일) |
| `readiness-01-r2/pre-fix-repro-r2.json` | 7,719 | `7d283c0267e5138a8fcc343d19e2eef3d3d5c0939bf41530256b54c2b34d9901` | 교정 전 실패 재현 6/6 (PRE-R2-01~06: RDR2-N01/02/03/05/04/06) |
| `readiness-01-r2/product-contract-parity-results.json` | 3,860 | `58b995fc4a4192a880e1be934b404969bc77017a74066964c0909b10fd6d90a4` | 실제품 계약 동등성 읽기 전용 대조 결과 (ok=true, mailbox/e2e ok, product_executed=false) |
| `readiness-01-r2/product_contract_parity.py` | 10,677 | `e53bc0d9e868815c3ad6f11f5d705c0c0e7d98ce26c742106beeca2982810659` | 실제품 계약 동등성 읽기 전용 대조기 (R2-B) |
| `readiness-01-r2/r2_harness.py` | 11,023 | `8b498ec13d14f79aebcc5f9f19218a631d90e11a29f1847bb540bb26db1601b0` | R2 합성 시나리오·pin-set 하네스 (실제품 ID 기대 목록) |
| `readiness-01-r2/ready-01-10-matrix-r2.json` | 8,121 | `a916fe00b3af03072dd4f8dbfc68534bb1bc7d6f1e1ca06ebdfefaed639ef3e5` | READY-01~10 R2 상태 매트릭스 (R1 상태 + R2 부록) |
| `readiness-01-r2/ready-03-readonly-protection-r2.md` | 4,996 | `d26b5bb6cba0d12fd0c69c76b2043aea9adb6e4f0535db84e5d6cf2ab01b4424` | READY-03-R2: 기존 영역 관측 범위 분리·UNCONFIRMED 정직 표기 (R2-E) |
| `readiness-01-r2/ready-04-dedicated-paths-r2.md` | 7,141 | `90112e07bd70b375c82d41934e775be7db646f40d83cd4e5e3af24a8235671e2` | READY-04-R2: 전용 경로·최종 봉인 영수증·디렉터리 허용 목록 (R2-E) |
| `readiness-01-r2/ready-06-readback-preservation-r2.md` | 5,372 | `350341107d96a9c99a069e0f184e29c24e38af22899eaa80d40db3b2b3d81d2a` | READY-06-R2: readback 보존 계약·구조 오류 증거·상세 의미 대조 (R2-C/D/E) |
| `readiness-01-r2/ready-09-gate-phasing-r2.md` | 5,349 | `e57a1d763493674e52b1729cf6716411c03e3d77c31cece2de21c791d3a86c51` | READY-09-R2: 게이트 단계 분리·승인 후보 계약 유지 (R2-G) |
| `readiness-01-r2/real-execution-approval-candidate.r2.json` | 72,085 | `c7ef18f4bf9de7f30dad092262ba0191fc8b3d8d95b7f223d808cb4f2035288e` | R2 승인 후보 재생성 (미발급, NOT_READY/BLOCKED, 72,085B, sha256 c7ef18f4…) |
| `readiness-01-r2/rr-01-60-results.json` | 57,794 | `3707ed4d9c55858b3283afc108f120239ba16e5587adc50f888a43e0aeb8030c` | RR-01~60 검증 결과 (60/60 PASS, 0 FAIL, product_execution_count=0) |
| `readiness-01-r2/rr-traceability.json` | 17,193 | `37e8e8f0f376508a6411b658f6055bb1f90485c8f968fe1b887f461cc77e93a4` | RR↔요구사항·결함·테스트 함수 추적표 (60행) |
| `readiness-01-r2/run_pre_fix_repro.py` | 20,230 | `2b53ec2fde9141b06c64423207d9474382d236c0ecb7006ff59d1a6d1d21ace6` | 교정 전 실패 재현기 (pre-fix-repro-r2.json 생성) |
| `readiness-01-r2/run_rr_tests.py` | 100,509 | `dd6264b6002bffcb0be5eaf9466b562a1f23ebb7e8385266ea8fe56cf10aedb2` | RR-01~60 필수 합성·정적 검증 매트릭스 실행기 |

### 1.3 먼저 읽을 순서 (권장)

1. `readiness-01-r2/00-READINESS-01-R2-REPORT.md` — R2 일괄 교정 보고서 (R2-A~G 요약·RDR2-N01~N07 해소표·교정 전 재현 6/6·RR-01~60 60/60·무변경 실측·미확인·claim boundary; 이 요청서 §5에 원문 그대로 수록)
2. `readiness-01-r2/rr-01-60-results.json` · `readiness-01-r2/rr-traceability.json` · `readiness-01-r2/pre-fix-repro-r2.json` — RR-01~60 결과·추적표·교정 전 실패 재현 6건(+ R1 7건 보존 메타)
3. `readiness-01-r2/product-contract-parity-results.json` · `readiness-01-r2/product_contract_parity.py` — 실제품 ID 계약 동등성 읽기 전용 대조 (R2-B)
4. `readiness-01-r2/mailbox_130_collector_wrapper.py` · `readiness-01-r2/mailbox_130_collector_spec-r2.md` · `readiness-01-r2/mailbox_130_expected_ids.json` — Mailbox 130-ID 래퍼 `0.2.0-r2` (R2-A/C/D/E)
5. `readiness-01-r2/e2e_109_collector_wrapper.py` · `readiness-01-r2/e2e_109_collector_spec-r2.md` — E2E 109-ID 래퍼 `0.3.0-r2` (R2-C/D/E)
6. `readiness-01-r2/hash-verification-r2.json` · `readiness-01-r2/hash_verify.py` — 361/26/19 전후 실측 SHA-256 대조·파일별 changed/missing/added 진단 (R2-F)
7. `readiness-01-r2/real-execution-approval-candidate.r2.json` · `readiness-01-r2/candidate_validator.py` · `readiness-01-r2/ready-01-10-matrix-r2.json` — 승인 후보 R2·검증기·READY 매트릭스 (R2-G)
8. `readiness-01-r2/ready-03-readonly-protection-r2.md` · `ready-04-dedicated-paths-r2.md` · `ready-06-readback-preservation-r2.md` · `ready-09-gate-phasing-r2.md` — READY 문서 R2 교정본
9. `readiness-01-r2/evidence/` · `readiness-01-r2/fixtures/` — 합성 정상 실행 매니페스트·최종 봉인 영수증·pin-set·합성 fixture 소스 (제품 코드 아님)

> 참고: R2 가 수정하지 않은 기존 산출물 — READINESS-01 원본 19파일은 `iaas-readiness-pilot-006/readiness/`(`571b5a50…`)에, READINESS-01-R1 36파일은 `iaas-readiness-r1-pilot-007/readiness-01-r1/`(`a68621f7…`)에 그대로 보존되어 있습니다. R2 폴더에는 R2 산출물 41파일만 있습니다. 361 기준선 원본 파일·이전 의존성 26파일 원본은 공개 게시하지 않았습니다(해시 증명·인벤토리 JSON만 제출).

## 2. 재검토 체크리스트 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2`)

아래 각 결함에 대해 **R2 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Round 2 신규 결함 7건 해소 확인 (`RDR2-N01`~`N07`)

| ID | 심각도 | Round 2 판정(요지) | R2 교정 위치 | 확인 포인트 (RR) |
|---|---|---|---|---|
| **RDR2-N01** | Critical | Mailbox 수집기 필수 성공 조건이 실제 제품 `Z-04`/`SUITE-02` 대신 합성 전용 `MB-Z04`/`MB-SUITE-02`를 검사 → 실제 기대 ID 집합과 최종 manifest 성공 조건이 동시에 충족될 수 없음 | R2-A · `mailbox_130_collector_wrapper.py` **0.2.0-r2** | 필수 핵심 역할 ID 를 실제 동결 Mailbox v0.13 ID **`Z-04`/`SUITE-02`** 로 교정(합성 `MB-` 제거), PRE 에서 래퍼 `REQUIRED_ROLE_IDS` ↔ `mailbox_130_expected_ids.json` 정적 상호 대조 강제(각 1회 존재·`MB-` 혼입 즉시 거부), 불일치 시 `REQUIRED_ROLE_ID_CONTRACT_MISMATCH` exit 78·제품 호출 전 거부·쓰기 0 (RR-45~49, 52, 33) |
| **RDR2-N02** | High | E2E 핵심 실패 주입 행의 `status==PASS` 여부와 일반 detail 존재 외에 중첩 실패 수·주입 실패 존재·종료코드 상세의 직접 의미 대조가 불충분 | R2-C · 래퍼 2종 | Mailbox `SUITE-02`: `child_returncode==1`·`child_exit_code_field==1`·`child_totals.FAIL>=1`·`PASS==0`·`child_fail_ids`(＋`SUITE-INNER-FORCED-FAIL`)·`child_results_removed==true`·`child_results_bytes>=1`; `Z-04`: `trace_written_and_matches==true`·`summary.counterexamples_all_expected_match==true`·`counterexamples_total>=1`; E2E: `simulate_fail_exit_code==1`·`exit_code_nonzero==true`·`nested_summary.checks==110·pass==109·fail==1·exit_code==1·integrity_ok==true·simulated_fail_present==true`·`pass+fail==checks`·자식 rc=1. 모순이면 수집 실패(`core_detail_semantics_ok=false`) (RR-50~52, 09) |
| **RDR2-N03** | High | JSON 문법은 유효하나 내부 자료형이 비정상인 경우 행 검증 이후 집합·정렬·집계에서 예외가 발생해 실패 매니페스트 보존 경로에 도달하지 못할 수 있음 | R2-D · 래퍼 2종 | JSON 문법 검증과 구조 검증(`validate_result_structure`) 분리. `checks` 비배열·비문자열 ID·잘못된 `group`/`status`·`totals`/`groups`/`harness`/`artifact_readback`/`summary`/`integrity`/`exit_code` 자료형 오류를 예외 없이 기록, 정상 집계·재계산 경로 미실행. `FAIL_STRUCTURE_ERROR`/`FAIL_EVIDENCE_INCOMPLETE`, 원본 결과 파일(bytes·sha256) 보존, 실패 매니페스트·영수증, `re_execution_allowed=false`, `automatic_retry=false`. 매니페스트 작성 실패 시 `MANIFEST_WRITE_FAILED`+비-0 (RR-53~55, 21, 44) |
| **RDR2-N04** | Medium | 기존 영역 `untouched` 판정이 E2E 존재 여부·Mailbox 디렉터리 이름 목록 비교 수준이며 내용 무변경·일시적 쓰기 부재까지 증명하지 않음 | R2-E · 래퍼 2종 | `existence_unchanged` / `directory_entries_unchanged` / `content_snapshot_unchanged`(허용된 합성 temp 영역에서만 전 트리 SHA-256) / `content_snapshot_status` 분리. 현장 관측 불가 범위는 `transient_writes_status="UNCONFIRMED"`·`os_readonly_enforcement="UNCONFIRMED"`·`full_untouched_certified=false`. 실제 이전 영역은 무단 스캔하지 않고 `UNCONFIRMED_OUT_OF_APPROVED_OBSERVATION_SCOPE`·`null` (RR-56) |
| **RDR2-N05** | High | 성공 매니페스트 작성 후 추가 출력을 검출하면 저장된 `final_exit_code=0`·PASS 와 실제 반환코드 1이 충돌. 최종 receipt·상위 계층 불일치 거부 계약이 필요 | R2-E · 래퍼 2종 | 매니페스트는 `PROVISIONAL_COLLECTOR_MANIFEST`(잠정), 최종 판정은 최종 봉인 영수증 `*-collector-final-receipt.json`(`manifest.sha256`·`post_manifest_observation`·`final_decision`·`final_consistent`·`process_exit_code`·`acceptance_rule`) + 상위 `verify_final_evidence()` 계약(영수증·manifest sha·호출자 반환코드·디렉터리 허용 목록 일치, conflict 파일 부재). 매니페스트 단독 성공 확정 불가. 영수증 후 추가 출력은 conflict 기록+비-0 (RR-57, 58, 27) |
| **RDR2-N06** | Medium | 보존 검증기에서 361/26 의 changed/missing/added 진단이 기준선 대상 목록 비교에 의존. 실측 전후 목록 차이와 관측 범위를 구분해야 함 | R2-F · `hash_verify.py` | 기대 목록(expected)·실행 전 실측(pre)·실행 후 실측(post) 분리. `changed`(전후 bytes·sha256 쌍)·`missing`(실측 전 존재→후 부재)·`added`(승인 관측 범위=디렉터리 전체 열거에서만)·`unobserved_scope` 표기. 합성 복제 대상 함수(`snapshot_dir_tree`·`diagnose_maps`)로 RR-59/60 검증(실제 361/26/19 변조 0) (RR-59, 60) |
| **RDR2-N07** | High | 합성 시험과 수집기가 동일한 별도 ID 체계를 사용해 실제품 계약 불일치를 탐지하지 못함. 실제품 ID 기반 합성 계약 시험과 수집기 필수 역할 ID 의 정적 상호 대조가 필요 | R2-B · `product_contract_parity.py` · `fixtures/` | `fixtures/synth_mailbox/` 실제 제품 ID 체계 130개·18그룹(`MB-*` 0건), `fixtures/synth_e2e/` 동결 v0.1.2 실제 ID 109개·23그룹(`SYN-*` 0건)으로 전환. `product-contract-parity-results.json`: 동결 Mailbox v0.13·E2E v0.1.2 결과(읽기 전용)와 구조 대조 — 핵심 역할 ID 각 정확히 1건, ID 집합·순서·그룹 일치, 상세 의미 계약 일치, 원본 파일 전후 SHA 무변경 (RR-45, 49, 13, 16) |

### 2.2 Round 1 잔여 PARTIAL 6건 해소 확인

| ID | Round 2 판정 | R2 교정 위치 | 확인 포인트 |
|---|---|---|---|
| **RDR1-N04** | PARTIAL — 합성 핀 공통 정책 분기는 개선됐으나 실제품 핵심 ID 와 합성 fixture 간 계약 동등성 미확보 | R2-B · `product_contract_parity.py` | 실제 동결 결과와 fixture ID 집합·순서·그룹 동일, 핵심 역할 ID 각 1건(RR-49), 실제 ID 기반 합성 재실행(RR-45) |
| **RDR1-N05** | PARTIAL — config/state 슬롯·출력 허용목록은 개선됐으나 기존 영역 무변경 관측 범위·최종 검사 이후 판정 일관성 잔존 | R2-E · 래퍼 2종 | 관측 범위 분리(존재/항목/내용 스냅샷/UNCONFIRMED 명시) + 최종 봉인 영수증·`verify_final_evidence()` 불일치 거부 (RR-56~58) |
| **RDR1-N06** | PARTIAL — 행 필드·집합·readback·trace 해시·출력·재계산 조건은 추가됐으나 핵심 실패 주입 상세의 독립 의미 검증·구조 오류 처리 미완 | R2-C · R2-D | `SUITE-02`·`Z-04` 상세 필드 독립 의미 대조(상태 PASS 만으로 통과 불가) + 구조 검증 분리·실패 증거 보존 (RR-50~55) |
| **RDR1-N07** | PARTIAL — 기대 ID PRE 핀 검증·JSON 절단 실패 보존은 개선됐으나 파싱 성공 후 비정상 자료형 후처리 예외 경로 보강 필요 | R2-D · 래퍼 2종 | `validate_result_structure` 구조 오류 무예외 기록·원본 보존·재실행 금지 (RR-53~55) |
| **RDR1-N10** | PARTIAL — 전용 Mailbox 래퍼·trace 매핑·정확 출력 재분류·중첩 호출·기존 영역 보호는 개선됐으나 실제품 핵심 ID 와 합성 ID 충돌로 실제 수집 성공이 불가능 | R2-A · `mailbox_130_collector_wrapper.py` 0.2.0-r2 | `Z-04`/`SUITE-02` 실제 ID 교정 + PRE 정적 상호 대조 + 실제 ID 기반 합성 130 정상 수집(RR-45, 49) |
| **RDR1-OBS-07** | PARTIAL — 합성 fixture·실행기·교정 전 재현 자료 제공은 개선됐으나 실제품 ID 계약을 사용한 재현성 검증 불충분 | R2-B · R2-G | 실제 ID 체계 fixture·실제 130 기대 목록 기반 교정 전 반례(PRE-R2-01)·합성 정상 실행·`product-contract-parity-results.json` |

- Round 1 필수 결함 중 Round 2 에서 `CLOSED` 로 판정된 6건(`RDR1-N01`·`N02`·`N03`·`N08`·`N09`·`N11`)과 관측 `CLOSED` 4건(`RDR1-OBS-01`·`OBS-03`·`OBS-04`·`OBS-05`)은 R2 에서 변경·퇴행이 없어야 합니다(회귀 확인 RR-01~44 에 포함).
- **잔여 미확정(이번 R2 범위 밖, 기존 상태 유지)**: `RDR1-OBS-02`(스냅샷 안정성 실제 작성자 통제)·`OBS-06`(환경 수치 측정 시점 표기)·`OBS-08`(361 전체 세부 원문 검토 보충) — R2 에서 해소된 것으로 주장하지 않습니다.

### 2.3 Astra Round 2 추가 자료 요청(`RDR2-M01`~`M03`) 대응

| 요청 | Round 2 요청 요지 | R2 제출 대응 |
|---|---|---|
| `RDR2-M01` | 실제 130 ID 합성 정상 입력, 기존 R1 실패 반례, 교정 후 성공 증거(`mailbox_130_collector_wrapper.py`·`mailbox_130_expected_ids.json`·`fixtures/synth_mailbox/`·`product-contract-parity-results.json`) | `fixtures/synth_mailbox/` 실제 ID 130·18그룹, PRE-R2-01(R1 래퍼 실패 반례), `evidence/mailbox-collector-manifest.synthetic-normal.json`·`evidence/mailbox-collector-final-receipt.synthetic-normal.json`, `product-contract-parity-results.json` |
| `RDR2-M02` | 핵심 상세 모순·비정상 자료형 실패 증거 보존·manifest 이후 판정 충돌·기존 영역 관측 범위 신규 회귀시험(RR-45~60 추가) | `rr-01-60-results.json` RR-45~60, `rr-traceability.json`, `pre-fix-repro-r2.json` 6건 |
| `RDR2-M03` | 실측 기반 파일별 진단, 361/26/19 분리, 교정 래퍼 핀과 신규 후보 결합, 미발급 승인 상태(`hash_verify.py`·`hash-verification-r2.json`·`real-execution-approval-candidate.r2.json`·`SHA256SUMS.txt`) | R2-F `hash_verify.py`·`hash-verification-r2.json`, `real-execution-approval-candidate.r2.json`(래퍼 실제 SHA·바이트 핀), `SHA256SUMS.txt` 40/40 OK |

### 2.4 핵심 검토 항목 7가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **7개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `mailbox_130_wrapper_review` | R2-A/C/D/E · Mailbox 130-ID 래퍼 `0.2.0-r2` | 필수 핵심 ID `Z-04`/`SUITE-02` 교정(합성 `MB-` 제거, RDR2-N01), PRE 정적 상호 대조(불일치 exit 78·쓰기 0), `SUITE-02`/`Z-04` 상세 의미 대조, 구조 오류 실패 증거 보존, 관측 범위 분리, 최종 봉인 영수증 |
| `e2e_109_wrapper_review` | R2-C/D/E · E2E 109-ID 래퍼 `0.3.0-r2` | `SUITE-02` 상세 의미 대조(`nested_summary.checks==110·pass==109·fail==1·exit_code==1·integrity_ok==true·simulated_fail_present==true`), 구조 오류 보존, 관측 범위 분리, 최종 봉인 영수증 |
| `product_contract_parity_review` | R2-B · 실제품 ID 계약 동등성 (RDR2-N07, RDR1-N04, OBS-07) | fixture 130/18·109/23 실제 ID 전환(`MB-*`·`SYN-*` 0건), 동결 결과 읽기 전용 대조, 핵심 역할 ID 각 1건, fixture ID 집합·순서·그룹 일치, 동결 원본 전후 SHA 무변경 |
| `structure_error_evidence_review` | R2-D · 구조 오류 실패 증거 보존 (RDR2-N03, RDR1-N07) | JSON 문법/구조 검증 분리, 비정상 자료형에도 예외 없이 `FAIL_STRUCTURE_ERROR`·원본 보존·재실행 금지 |
| `observation_and_final_receipt_review` | R2-E · 관측 범위·최종 봉인 영수증 (RDR2-N04, RDR2-N05, RDR1-N05) | `existence`/`directory_entries`/`content_snapshot` 분리, `UNCONFIRMED` 정직 표기, `PROVISIONAL_COLLECTOR_MANIFEST` vs 최종 봉인 영수증, `verify_final_evidence()` 불일치 거부 |
| `preservation_diagnostics_review` | R2-F · 보존 검증기 실측 진단 (RDR2-N06) | `hash_verify.py` expected/pre/post 분리, `changed`(전후 bytes·sha)·`missing`·`added`·`unobserved_scope`, RR-59/60, 실제 361/26/19/R1 무변경 |
| `candidate_and_gates_review` | R2-G · 게이트·승인 후보 R2 (RDR1-N11·OBS-03/04/05 유지) | 후보 R2 래퍼 핀 일치, `approval_issued=false`, `NOT_READY/BLOCKED`, 0/5, open items 27(dispatch-blocking 16 / final-only 11), `required_role_ids`·`final_receipt_file`·`final_acceptance_requires_receipt=true`, `candidate_validator.py` PASS, RR-01~60 |

### 2.5 RR-01~60 검증 매트릭스 확인 포인트

- `rr-01-60-results.json`: **총 60 / PASS 60 / FAIL 0**, `product_execution_count=0`, `candidate_sha256`·`wrapper_sha256` 2종 핀 일치, 실행 시각 `2026-12-29T10:01:03Z`.
- RR-01~44 는 R1 시험을 유지(실제 ID 체계 fixture 로 재실행), RR-43 에 후보 `required_role_ids` 합성 ID 변형 검출·`final_seal_receipt_contract_declared` 검사 추가. RR-45~60 은 Astra Round 2 §10 회귀 보강 요구(Mailbox 실제품 계약 RR-45~49 / 핵심 상세 증거 RR-50~52 / 실패 증거 보존 RR-53~55 / 경계·최종 판정 RR-56~58 / 보존 검증기 RR-59~60).
- `rr-traceability.json`: RR 60건 각각의 요구사항·테스트 함수(`run_rr_tests.py::rrNN`)·관련 결함(`RDR2-Nxx`/`RDR1-Nxx`) 매핑.
- `pre-fix-repro-r2.json`: 교정 전 실패 재현 **6/6**(`PRE-R2-01`~`06`, 전건 `reproduced=true`·`fixed_in_r2=true`) + 기존 R1 7건은 byte 동일 사본으로 별도 보존(`evidence/pre-fix-repro-r1-preserved.json`, 7,393B, sha256 `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137` = R1 원본과 동일).
- `evidence/synthetic-validation-r2.json`: E2E 109-ID fixture·Mailbox 130-ID fixture 정상 실행 결과(합성 전용, 제품 실행 0) 및 수집 매니페스트 2종·최종 봉인 영수증 2종·합성 pin-set 2종·사전 해시 스냅샷.
- 검증은 **합성 fixture + 정적 검증만**입니다. 실제 제품 663건(runtime 296 · adapter 128 · mailbox 130 · e2e 109)은 실행하지 않았습니다.

### 2.6 경계·미확인·정직 표기 확인

- `approval_issued: false` / `NOT_READY` / `BLOCKED` — 어떤 R2 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED**, `TR-GATE-01~05` = **0/5 UNCONFIRMED**, 실제 제품 `663건` = **`NOT_RUN`(0회)** — 이 상태값이 R2 에서 자동 승격되지 않았는지 확인해 주세요.
- `L0+L1+L2` 를 `L3` 와 동등 인정하지 않았는지, `os_readonly_enforcement` 가 `UNCONFIRMED` 로 유지되는지 확인해 주세요.
- `d03_isolated: true`, `/workspace/dart` 무변경, 추가 비용 `$0`, 외부 발송·AI 호출 0건.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R2 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위(R2-A~R2-G)**: R2-A Mailbox 실제 ID 계약(`RDR2-N01`·`RDR1-N10`) / R2-B 실제품 ID 체계 fixture·계약 동등성(`RDR2-N07`·`RDR1-N04`·`OBS-07`) / R2-C 핵심 상세 의미 대조(`RDR2-N02`·`RDR1-N06`) / R2-D 구조 오류 실패 증거 보존(`RDR2-N03`·`RDR1-N07`) / R2-E 관측 범위·최종 봉인 영수증(`RDR2-N04`·`N05`·`RDR1-N05`) / R2-F 보존 검증기 실측 진단(`RDR2-N06`) / R2-G RR-01~60·교정 전 반례·후보 R2.
- **검증 결과**: RR-01~60 **60/60 PASS · 0 FAIL** (`rr-01-60-results.json`, `rr-traceability.json`), 교정 전 실패 재현 **6/6** (`pre-fix-repro-r2.json`), **`product_execution_count = 0`**.
- **신규 래퍼 2종**:
  - `e2e_109_collector_wrapper.py` **`0.3.0-r2`** — 101,483B, SHA-256 `a2604f7b858d22c6b445b3e82c1b31ea60504b903f73e98f1cda8914d697419c` (R2-C/D/E)
  - `mailbox_130_collector_wrapper.py` **`0.2.0-r2`** — 102,505B, SHA-256 `21852f2fe24fcab431d14aa674f30919298c3b6d21e1e8fe546e6df1556749fe` (R2-A/C/D/E)
  - R1 래퍼(보존·무수정): E2E `0.2.0-r1` `ea6acbe093f0…d5d9f` 75,370B · Mailbox `0.1.0-r1` `5a025a645606…6d07` 68,820B
- **실제품 계약 동등성 대조** (`product-contract-parity-results.json`): `ok=true` · mailbox `ok=true` · e2e `ok=true` · `read_only_static_check=true` · `product_executed=false`. Mailbox 동결 v0.13 130행·고유 130·18그룹, `Z-04` 1건·`SUITE-02` 1건; E2E 동결 v0.1.2 109행·고유 109·23그룹; fixture ID 집합·순서·그룹 = 실제 제품과 동일, 합성 `MB-`·`SYN-*` 역할 ID 0건; 동결 원본 전후 SHA 무변경.
- **보존 대상 무변경 전후 SHA-256** (`hash-verification-r2.json`, `all_identical=true`):
  - 361 보존 후보: 361파일 / 19,449,397B, aggregate `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3`, changed/missing/added `0/0/0`
  - 26 이전 의존성: 26파일 / 1,822,768B, aggregate `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319`, changed/missing/added `0/0/0`
  - 기존 READINESS-01 19파일: 19파일 / 369,197B, aggregate `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca`, changed/missing/added `0/0/0`
  - 기존 READINESS-01-R1 36파일: `sha256sum -c` **35/35 OK**, `SHA256SUMS.txt` 자체 sha256 `91054462c10bfc5b99982c56d0fb99c784b87fefc382f3ea2cba53b30513dccb` — 무수정
  - 관측 범위: 361·26 = 기대 목록 파일 실측 비교(디렉터리 added 미관측 명시), 19 = 디렉터리 전체 열거(added 관측 포함).
- **합성 정상 실행** (`evidence/synthetic-validation-r2.json`, 합성 fixture 전용):
  - E2E 109-ID: `manifest_ok=true`, collector `PASS`, 원본 rc 0, collected 109, 중첩 자식 rc `[1]`, `core_detail_semantics_ok=true`, 승인 출력 감사 approved 4, 최종 봉인 영수증 존재(`process_exit_code 0`, `final_consistent true`)
  - Mailbox 130-ID: `manifest_ok=true`, collector `PASS`, 원본 rc 0, collected 130, 중첩 자식 rc `[1]`, `trace_z04_row_pass=true`, `core_detail_semantics_ok=true`, `fixture_ids_are_real_product_ids=true`, 동결 trace 무변경, 최종 봉인 영수증 존재
- **Mailbox 130 기대 ID 핀**: `mailbox_130_expected_ids.json` 130 IDs / 1,640B, SHA-256 `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f` (R1 과 byte 동일).
- **승인 후보 R2** (`real-execution-approval-candidate.r2.json`): 72,085B, SHA-256 `c7ef18f4bf9de7f30dad092262ba0191fc8b3d8d95b7f223d808cb4f2035288e`. `approval_unit_proposed=IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1`, `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `approval_authority=HK_SOLE_APPROVER`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `real_execution_count=0`, `independent_execution=NOT_RUN`, `auto_promotion_allowed=false`, `d03_isolated=true`. `wrapper_pins` 가 교정 래퍼 2종의 실제 SHA·바이트와 결합. `supersedes`: `real-execution-approval-candidate.r1.json`(69,334B, `c8162297…`, 원문 무수정 보존). `candidate_validator.py` 전 항목 PASS(게이트 배열 완전성·순환 0·미확인 자동 승격 차단·OS 비동등·미발급 실행 거부·템플릿 분리·`wrapper_pins_match_actual_files=true`·`candidate_contracts_consistent=true`·`required_role_id_contract_consistent=true`·`final_seal_receipt_contract_declared=true`). open items **27개**(dispatch-blocking 16 / final-acceptance-only 11 / POST·IN blocking dispatch 0), hk 결정 요청 7건, 템플릿 `approved_by=null`·`required_approver="HK"`·`ledger_consumable=false`.
- **READY-01~10 R2 상태 매트릭스** (`ready-01-10-matrix-r2.json`): R1 상태 유지 + R2 부록(READY-03/04/05/06/09 R2 문서 갱신, 게이트·승인 상태 자체는 0/5 UNCONFIRMED · NOT_READY/BLOCKED · approval_issued=false 유지).
- **경계**: `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`, `/tmp` 항목 0 유지(R2 작업 동안).

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued` 는 항상 `false` 입니다. `00-CASE-MANIFEST.json` 의 `approval_issued` 도 `false` 이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건 실행 0회**: R2 의 모든 실행 검증은 **합성 fixture**(제품 코드 아님: `fixtures/synth_e2e/`·`fixtures/synth_mailbox/`)와 정적 검증입니다. 실제 E2E 109·Mailbox 130·Adapter 128·Runtime 296 결과는 `NOT_RUN`입니다.
- **게이트 상태 유지**: `ELR1-F07-G1~G5` = 0/5 UNCONFIRMED, `TR-GATE-01~05` = 0/5 UNCONFIRMED. PRE_EXEC 승인·실측·CONTROLLED RUN 전에는 어떤 게이트도 승격되지 않습니다.
- **OS 수준 읽기 전용 강제(L3) 미실측**: 이 컨테이너는 `unshare -m` EPERM·`max_user_namespaces=0`·`CapEff=0` 으로 L3 불가이며, 실행자 호스트 PRE_EXEC 실측 전까지 `os_readonly_enforcement.status = UNCONFIRMED` 입니다. `L0+L1+L2` 는 defense-in-depth 이며 L3 와 자동 동등 인정하지 않습니다. 실행 중 일시 쓰기(transient writes)도 관측 수단이 없어 `UNCONFIRMED` 로 표기합니다.
- **내용 스냅샷 관측 범위**: 실제 이전 트랙 영역(`old_track_temp_root`)은 승인 관측 범위 밖이므로 내용 스냅샷을 수행하지 않고 UNCONFIRMED 로 둡니다. 내용 해시 대조에 의한 내용 변경 검출은 합성 시나리오의 승인 temp 영역에서만 시연합니다(RR-56). 실제 이전 영역의 내용 변경을 입증했다는 뜻이 아닙니다.
- **보존 검증 361·26 의 added 범위**: 기대 목록 밖 디렉터리는 무단 스캔하지 않으므로 added 는 미관측입니다(`added_detection_scope="NOT_OBSERVED_TARGET_LIST_SCOPE_ONLY"`). 19 집합만 디렉터리 전체 열거 범위입니다.
- **미확정 잔여**: `RDR1-OBS-02`·`OBS-06`·`OBS-08` 은 이번 R2 교정 범위 밖으로 기존 상태(미확인)를 유지합니다.
- **원본 19·R1 36 참조**: R2 가 수정하지 않은 기존 READINESS-01 원본 19파일은 `iaas-readiness-pilot-006/readiness/`(`571b5a50…`)에, R1 36파일은 `iaas-readiness-r1-pilot-007/readiness-01-r1/`(`a68621f7…`)에 그대로 있습니다. 361 기준선 파일·이전 의존성 26파일 원본은 공개 게시하지 않았습니다(해시 증명·인벤토리 JSON만 제출). 필요 시 `additional_material_requests` 로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL 로 읽지 못하면 HK 가 게시본 44파일 전체를 담은 **단일 원문 번들**(`all44.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`readiness-01-r2/00-READINESS-01-R2-REPORT.md` 바이트 그대로)

# 00 — IAAS INDEPENDENT EXECUTION READINESS-01-R2 일괄 교정 보고서

| 구분 | 내용 |
|---|---|
| 승인 단위 | `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2` (`R2-A~R2-G`, `RR-01~60`) |
| 기준 판정 | Astra `IAAS-READINESS-R1-PILOT-007` Round 2 본 판정 `FAIL — REMEDIATION REQUIRED` (Handover v13.3, `iaas-interop/inbox/IAAS-READINESS-R1-PILOT-007-R2/reply-raw.txt`, sha256 `ba132f955d0e9602f73ced4112cad96e2659554a1c5acfc787a407dc296141af`, 95,104 bytes) |
| 산출 시각 | 2026-12-29 (KST) |
| 산출물 디렉터리 | `/workspace/downloads/iaas-independent-execution-readiness-01-r2/` |
| 상태 | **R2 초안 완료 · 미승인 · 실제 제품 663건 실행 0** (`product_execution_count = 0`) |
| 게이트 | `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED 유지** · `TR-GATE-01~05` = **0/5 UNCONFIRMED 유지** · `approval_issued = false`, `NOT_READY / BLOCKED` |
| 경계 | D-03 완전 분리(IAAS 전용). 보존 361·Legacy 26·기존 READINESS-01 19·기존 READINESS-01-R1 36파일 **무수정**(전후 SHA 실측). 동결 제품(ENV-V·Runtime v0.28.4·Adapter v0.1.1·Mailbox v0.13·E2E v0.1.2·Track B/C-R1·CB-FINAL v1.3.1) 무수정. `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경. 추가 비용 $0. GitHub push 0. |

## 1. 한눈 요약 (R2-A ~ R2-G)

| 묶음 | 대상 결함 | 결과 |
|---|---|---|
| R2-A | `RDR2-N01` Critical, `RDR1-N10` | `mailbox_130_collector_wrapper.py` **0.2.0-r2**: 필수 핵심 역할 ID 를 합성 전용 `MB-Z04`/`MB-SUITE-02` → **실제 동결 Mailbox v0.13 ID `Z-04`/`SUITE-02`** 로 교정. PRE 에서 래퍼 `REQUIRED_ROLE_IDS` ↔ 기대 ID 목록(`mailbox_130_expected_ids.json`) 정적 상호 대조 강제(각 1회 존재·합성 별칭 `MB-` 혼입 즉시 거부·별칭 자동 허용 금지). 불일치 시 `REQUIRED_ROLE_ID_CONTRACT_MISMATCH` exit 78, 제품 호출 전 거부·결과 디렉터리 쓰기 0 |
| R2-B | `RDR2-N07` High, `RDR1-N04`, `OBS-07` | `fixtures/synth_mailbox/` 를 실제 제품 ID 체계 **130개·18그룹**으로 전환(`MB-*` 제거), `fixtures/synth_e2e/` 도 동결 v0.1.2 실제 ID **109개·23그룹**으로 전환(`SYN-*` 제거). `product-contract-parity-results.json`: 동결 Mailbox v0.13·E2E v0.1.2 결과(읽기 전용)와 구조 대조 — 핵심 역할 ID 각 정확히 1건, ID 집합·순서·그룹 일치, 상세 의미 계약 일치, 원본 파일 전후 SHA 무변경 |
| R2-C | `RDR2-N02` High, `RDR1-N06` | E2E·Mailbox `SUITE-02` 행은 `status==PASS` 만으로 통과하지 않는다. Mailbox: `child_returncode==1`, `child_exit_code_field==1`, `child_totals.FAIL>=1`, `child_totals.PASS==0`, `child_fail_ids`(비어있지 않은 문자열 목록 + `SUITE-INNER-FORCED-FAIL`), `child_results_removed==true`, `child_results_bytes>=1`. Z-04: `trace_written_and_matches==true`, `summary.counterexamples_all_expected_match==true`, `counterexamples_total>=1`. E2E: `simulate_fail_exit_code==1`, `exit_code_nonzero==true`, `nested_summary.checks==110·pass==109·fail==1·exit_code==1·integrity_ok==true·simulated_fail_present==true`, `pass+fail==checks`, 자식 rc=1. 하나라도 모순이면 수집 실패(`core_detail_semantics_ok=false`) |
| R2-D | `RDR2-N03` High, `RDR1-N07` | 래퍼 2종: JSON 문법 검증과 구조 검증(`validate_result_structure`) 분리. `checks` 비배열·비문자열 ID·잘못된 `group`/`status`·`totals`/`groups`/`harness`/`artifact_readback`/`summary`/`integrity`/`exit_code` 자료형 오류를 예외 없이 기록하고 정상 집계·재계산 경로를 실행하지 않음. `FAIL_STRUCTURE_ERROR`(구조 오류)/`FAIL_EVIDENCE_INCOMPLETE`(파싱 실패)로 종료, 원본 결과 파일(bytes·sha256) 보존, 실패 매니페스트·영수증 기록, `re_execution_allowed=false`, `automatic_retry=false`. 매니페스트 작성 실패 시 상위 기록 계약(`MANIFEST_WRITE_FAILED` + 비-0) |
| R2-E | `RDR2-N04` Med, `RDR2-N05` High, `RDR1-N05` | (1) 기존 영역 관측을 `existence_unchanged` / `directory_entries_unchanged` / `content_snapshot_unchanged`(허용된 합성 temp 영역에서만 전 트리 SHA-256) / `content_snapshot_status` 로 분리하고, 현장 관측 불가 범위는 `transient_writes_status="UNCONFIRMED"`, `os_readonly_enforcement="UNCONFIRMED"`, `full_untouched_certified=false` 로 유지(과장 없음). 실제 이전 영역은 무단 스캔하지 않고 `UNCONFIRMED_OUT_OF_APPROVED_OBSERVATION_SCOPE`·`null`. (2) 매니페스트는 `PROVISIONAL_COLLECTOR_MANIFEST`(잠정), 최종 판정은 최종 봉인 영수증 `*-collector-final-receipt.json`(`manifest.sha256`·`post_manifest_observation`·`final_decision`·`final_consistent`·`process_exit_code`·`acceptance_rule`)과 상위 `verify_final_evidence()` 계약(영수증·manifest sha·호출자 반환코드·디렉터리 허용 목록 일치, conflict 파일 부재)으로만 수락. 매니페스트 단독 성공 확정 불가. 영수증 후 추가 출력은 conflict 기록+비-0 |
| R2-F | `RDR2-N06` Med | `hash_verify.py` R2: 기대 목록(expected)·실행 전 실측(pre)·실행 후 실측(post) 분리. `changed`(전후 bytes·sha256 쌍), `missing`(실측 전 존재→후 부재), `added`(승인 관측 범위=디렉터리 전체 열거에서만), `unobserved_scope` 표기. 합성 복제 대상 함수(`snapshot_dir_tree`·`diagnose_maps`)로 RR-59/60 검증(실제 361/26/19 변조 0) |
| R2-G | RR-01~60·교정 전 반례·후보 | **RR-01~60 60/60 PASS**(`rr-01-60-results.json`, `rr-traceability.json`), 교정 전 실패 재현 **6/6**(`pre-fix-repro-r2.json`, 기존 R1 7건 재현은 byte 동일 별도 보존), `real-execution-approval-candidate.r2.json` 재생성(교정 래퍼 SHA·바이트 핀 결합, `approval_issued=false`, `NOT_READY/BLOCKED`, 0/5, 0건), `SHA256SUMS.txt` 비순환 체크섬 전건 OK |

## 2. RDR2-N01~N07 해소표

| 결함 | 심각도 | 해소 위치 | 교정 요약 | 검증 RR |
|---|---|---|---|---|
| RDR2-N01 | Critical | R2-A · R2-B · 래퍼 0.2.0-r2 | 필수 핵심 ID `Z-04`/`SUITE-02` 교정(합성 `MB-Z04`/`MB-SUITE-02` 제거), PRE 역할 ID 정적 상호 대조, 실제 ID 기반 합성 fixture | RR-45, 46, 47, 48, 49, 52, 33 |
| RDR2-N02 | High | R2-C · 래퍼 2종 | `SUITE-02`·`Z-04` 상세 필드 독립 의미 대조(상태 PASS 만으로 통과 불가) | RR-50, 51, 52, 09 |
| RDR2-N03 | High | R2-D · 래퍼 2종 | JSON 문법/구조 검증 분리, 구조 오류에도 실패 매니페스트·원본 보존·재실행 금지 | RR-53, 54, 55, 21, 44 |
| RDR2-N04 | Medium | R2-E · 래퍼 2종 | 기존 영역 관측 범위 분리(존재/항목/내용 스냅샷/UNCONFIRMED 명시) | RR-56 |
| RDR2-N05 | High | R2-E · 래퍼 2종 | 잠정 매니페스트 + 최종 봉인 영수증 + `verify_final_evidence()` 상위 불일치 거부 계약 | RR-57, 58, 27 |
| RDR2-N06 | Medium | R2-F · `hash_verify.py` | 전후 실측 비교 기반 파일별 changed/missing/added 진단·관측 범위 명시 | RR-59, 60 |
| RDR2-N07 | High | R2-B · `product_contract_parity.py` | 합성 fixture 실제품 ID 체계 전환 + 동결 결과(읽기 전용) 구조 대조(역할 ID 각 1건) | RR-45, 49, 13, 16 |

## 3. 교정 전 실패 재현 (`pre-fix-repro-r2.json`, 6/6)

| ID | 결함 | 내용 | 재현 방식(합성·정적 전용) | 재현 | R2 교정 |
|---|---|---|---|---|---|
| PRE-R2-01 | RDR2-N01 | R1 Mailbox 래퍼(0.1.0-r1)에 실제 130 ID 정상 결과를 넣으면 `collected=130·set_equal=true·all_pass=true` 인데도 `trace_z04_row_pass=false`·`nested_suite02_row_pass=false` → `manifest_ok=false`, rc 1(합성 ID 조건 충돌) | R1 래퍼 + R2 실제-ID fixture/기대 목록 | True | True (R2 래퍼 rc 0·manifest_ok true) |
| PRE-R2-02 | RDR2-N02 | E2E `SUITE-02` 행 `status=PASS`, `nested_summary.fail=0` 모순인데 R1 래퍼는 `nested_suite02_row_pass=true`·rc 0·`manifest_ok=true` 로 통과 | fixture fault `suite02_detail_fail0` | True | True (R2 `SUITE02_NESTED_FAIL_NOT_1` 검출) |
| PRE-R2-03 | RDR2-N03 | 유효 JSON 문서에서 `checks` 를 정수 123 으로 바꾸면 R1 래퍼가 `TypeError` 로 중단 → 실패 매니페스트 미기록(증거 보존 우회) | fixture fault `structure_checks_not_list` | True | True (R2 `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존) |
| PRE-R2-04 | RDR2-N05 | 매니페스트 파일 생성 직후 백그라운드 프로세스가 추가 출력을 쓰면 R1 래퍼는 rc 1 을 반환하면서도 저장 manifest 에 `manifest_ok=true`·`collector_validation_status="PASS"`·`final_exit_code=0` 을 남김(최종 봉인 receipt 없음) | fixture fault `extra_after_manifest` | True | True (R2 영수증 `process_exit_code=1`·`FAIL_EXTRA_OUTPUT_AFTER_MANIFEST`·`final_consistent=false`+conflict) |
| PRE-R2-05 | RDR2-N04 | 기존 영역 `evidence.txt` 를 같은 이름·같은 길이로 내용만 변경 → R1 래퍼는 디렉터리 항목 동일만으로 `untouched=true`(실제 내용 SHA 변경) | fixture fault `mutate_old_track`, 합성 old_track | True | True (R2 `content_snapshot_status="MISMATCH"`, `observed_scope_unchanged=false`) |
| PRE-R2-06 | RDR2-N06 | 합성 복제 대상에서 R1 `hash_verify` compare 실행: `identical=false`·aggregate 불일치인데 `changed=[]`·`changed_count=0`(기준선 목록끼리 비교) | R1 hash_verify 를 합성 경로로 제한 실행 | True | True (R2 `diagnose_maps` → `changed=[synthetic-target-file.txt]`+전후 SHA) |

기존 R1 교정 전 재현 7건은 byte 동일 사본으로 별도 보존: `evidence/pre-fix-repro-r1-preserved.json` (7,393B, sha256 `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137` = R1 원본과 동일).

## 4. RR-01~60 검증 결과 (`rr-01-60-results.json`)

- 집계: **총 60 / PASS 60 / FAIL 0** (제품 실행 0, 합성 fixture + 정적 검증만).
- RR-01~44 는 R1 시험을 유지(실제 ID 체계 fixture 로 재실행). RR-43 에는 후보 `required_role_ids` 합성 ID 변형 검출·`final_seal_receipt_contract_declared` 검사를 추가했다.
- 추적표: `rr-traceability.json` (RR ↔ 요구사항 ↔ 결함·묶음 ↔ 테스트 함수).

| RR | 검증 내용 | 판정 |
|---|---|---|
| RR-01~12 | 재진입·사전 거부 (R1 유지, RR-12 기대 ID 변조는 실제 ID 기준) | 전건 PASS |
| RR-13~24 | 결과·증거 검증 (R1 유지, 실제 ID 체계) | 전건 PASS |
| RR-25~32 | 경계·Runtime·Adapter (R1 유지) | 전건 PASS |
| RR-33~36 | Mailbox 신규 trace·이전 경로·영역 보호 (R1 유지, 실제 ID) | 전건 PASS |
| RR-37~44 | 게이트·승인 후보 (RR-43 확장) | 전건 PASS |
| RR-45 | 실제 130 기대 ID 기반 합성 정상 결과 — Z-04/SUITE-02 인식·정상 수집. 동일 입력이 R1 수집기에서는 실패(RDR2-N01 반례) | **PASS** |
| RR-46 | 실제 기대 ID 계약에 `MB-Z04` 혼입 → 사전 계약 검증 실패(exit 78, 제품 호출 0) | **PASS** |
| RR-47 | 실제 기대 ID 계약에 `MB-SUITE-02` 혼입 → 사전 계약 검증 실패 | **PASS** |
| RR-48 | 래퍼 필수 역할 ID와 기대 목록 불일치(중복·부재) → 제품 호출 전 거부 + 후보 계약의 `MB-` 역할 ID 거부 | **PASS** |
| RR-49 | 실제 Mailbox 동결 결과 읽기 전용 구조 대조 — 역할 ID 각 정확히 1건, 상세 의미 계약·ID/그룹 일치, 원본 무변경 | **PASS** |
| RR-50 | E2E `SUITE-02` PASS·`nested fail=0` 모순 → 수집 실패(R1 래퍼는 통과하는 대비 기록) | **PASS** |
| RR-51 | E2E `simulated_fail_present=false`·PASS 모순 → 수집 실패 | **PASS** |
| RR-52 | Mailbox `SUITE-02` PASS 이나 child rc/FAIL/detail/fail_ids/removed 모순(4종) → 수집 실패 | **PASS** |
| RR-53 | `checks` 비배열 유효 JSON → 정상 실패 매니페스트·원본 보존·재실행 금지(E2E·Mailbox) | **PASS** |
| RR-54 | 비문자열 ID·잘못된 `group`/`status` 자료형 → 구조 오류 기록·자동 재실행 금지(4종) | **PASS** |
| RR-55 | `artifact_readback`/`harness.final_results_integrity` 자료형 오류 → 원본·실패 증거 보존 | **PASS** |
| RR-56 | 기존 영역 동일 파일명·내용 변경 합성 → 허용 범위 내용 해시 불일치 검출 + 범위 밖 UNCONFIRMED 정직 표기 | **PASS** |
| RR-57 | 매니페스트 작성 이후 추가 출력 → 잠정 PASS 매니페스트, 영수증 불일치·conflict·상위 수락 거부 | **PASS** |
| RR-58 | 성공 매니페스트와 비정상 반환코드 충돌·manifest 변조 → 최종 수락 거부·불일치 증거 | **PASS** |
| RR-59 | 합성 기준선 파일 내용만 변경 → `changed` 정확 표시(전후 bytes·SHA) | **PASS** |
| RR-60 | 합성 기준선 파일 누락·추가 → `missing`/`added` 정확 구분 | **PASS** |

## 5. 실측·산출물 검증 수치

### 5.1 신규 래퍼 2종

| 파일 | 버전 | 바이트 | SHA-256 |
|---|---|---:|---|
| `e2e_109_collector_wrapper.py` | 0.3.0-r2 | 101,483 | `a2604f7b858d22c6b445b3e82c1b31ea60504b903f73e98f1cda8914d697419c` |
| `mailbox_130_collector_wrapper.py` | 0.2.0-r2 | 102,505 | `21852f2fe24fcab431d14aa674f30919298c3b6d21e1e8fe546e6df1556749fe` |

R1 래퍼(보존): E2E `ea6acbe093f0…d5d9f` 75,370B · Mailbox `5a025a645606…6d07` 68,820B — 무수정.

### 5.2 실제 실행 승인 후보 R2 (`real-execution-approval-candidate.r2.json`)

- 72,085 bytes, sha256 `c7ef18f4bf9de7f30dad092262ba0191fc8b3d8d95b7f223d808cb4f2035288e`
- `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `product_execution_count=0`, `execution_metrics.real_execution_count=0`, `independent_execution=NOT_RUN`, `d03_isolated=true`
- `candidate_validator.py` 전 항목 PASS: 게이트 배열 완전성·순환 0·미확인 자동 승격 차단·OS 비동등·미발급 실행 거부·템플릿 분리·`wrapper_pins_match_actual_files=true`·`candidate_contracts_consistent=true`·`required_role_id_contract_consistent=true`·`final_seal_receipt_contract_declared=true`
- `wrapper_pins` 가 교정 래퍼 2종의 실제 SHA·바이트와 결합(E2E 0.3.0-r2·Mailbox 0.2.0-r2)
- mailbox/e2e target `result_capture` 에 `required_role_ids`(실제 동결 ID), `required_role_detail_semantics`, `final_receipt_file`, `final_acceptance_requires_receipt=true` 추가
- `open_items_before_execution` 27개(dispatch-blocking 16 / final-acceptance-only 11 / POST·IN dispatch 0)
- `approval_record_skeleton_not_issued`: `approved_by=null`, `required_approver="HK"`, `ledger_consumable=false`
- `supersedes`: `real-execution-approval-candidate.r1.json` (sha·bytes 기록, R1 후보 원문 무수정 보존)

### 5.3 실제품 계약 동등성 대조 (`product-contract-parity-results.json`)

- `ok=true` · mailbox `ok=true` · e2e `ok=true` · `read_only_static_check=true` · `product_executed=false`
- Mailbox 동결 v0.13: 130행·고유 130·18그룹, `Z-04` 1건·`SUITE-02` 1건. 래퍼 `check_z04_detail`·`check_suite02_detail` 를 실제 동결 행에 적용 → 둘 다 ok. 실제 SUITE-02 상세(child_returncode 1·child_exit_code_field 1·child_totals FAIL 1/PASS 0·child_fail_ids `["SUITE-INNER-FORCED-FAIL"]`·child_results_bytes 1,592·child_results_removed true)가 래퍼 상수 계약과 일치. fixture ID 집합·순서·그룹 = 실제 제품과 동일, 합성 `MB-` 역할 ID 0건. 동결 원본 전후 sha 무변경.
- E2E 동결 v0.1.2: 109행·고유 109·23그룹, `SUITE-02-FAILURE-INJECTION-EXIT-NONZERO` 1건, 래퍼 `check_suite02_detail` 를 실제 동결 행에 적용 → ok. fixture ID 집합·순서·그룹 일치, `SYN-*` 0건. 동결 원본 전후 sha 무변경.

### 5.4 보존 대상 무변경 (`hash-verification-r2.json`, R2-F 실측 진단)

| 세트 | 파일 | 바이트 | 실행 후 aggregate sha256 | identical | changed/missing/added |
|---|---:|---:|---|---|---|
| 361 보존 후보 | 361 | 19,449,397 | `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3` | True | 0/0/0 |
| 26 이전 의존성 | 26 | 1,822,768 | `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319` | True | 0/0/0 |
| 기존 READINESS-01 19파일 | 19 | 369,197 | `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca` | True | 0/0/0 |

- `all_identical=true`. 관측 범위: 361·26 = 기대 목록 파일 실측 비교(디렉터리 added 미관측 명시), 19 = 디렉터리 전체 열거(added 관측 포함).
- **기존 READINESS-01-R1 36파일 무수정**: `sha256sum -c SHA256SUMS.txt` **35/35 OK** (SHA256SUMS.txt 자체 sha256 `91054462c10bfc5b99982c56d0fb99c784b87fefc382f3ea2cba53b30513dccb`).
- `/tmp` 항목 0 유지. `/workspace/.tmp/iaas_readiness_r2/` 작업 디렉터리는 완료 시 삭제(산출물 외 잔존 0).

### 5.5 합성 정상 실행 (`evidence/synthetic-validation-r2.json`)

| 항목 | E2E (실제 109 ID) | Mailbox (실제 130 ID) |
|---|---|---|
| `manifest_ok` / collector status / 원본 rc | True / PASS / 0 | True / PASS / 0 |
| collected / set_equal / all_pass | 109 / True / True | 130 / True / True |
| 핵심 상세 의미 | `SUITE-02-FAILURE-INJECTION-EXIT-NONZERO` ok | `Z-04`·`SUITE-02` ok, 역할 ID 각 1건 |
| 중첩 재진입 자식 rc | [1] | [1] |
| 최종 봉인 영수증 | `e2e-collector-final-receipt.json` (process_exit_code 0, final_consistent true) | `mailbox-collector-final-receipt.json` (process_exit_code 0, final_consistent true) |
| 기존 영역 관측 | 내용 스냅샷 범위 밖 → `UNCONFIRMED_OUT_OF_APPROVED_OBSERVATION_SCOPE`, transient/L3 `UNCONFIRMED`, `full_untouched_certified=false` | 동일 |
| 동결 폴더·동결 trace 무변경 | True | True / 신규 trace 재독해·동결 trace 미사용 |

## 6. 산출물 목록 (`/workspace/downloads/iaas-independent-execution-readiness-01-r2/`)

| 파일 | 내용 |
|---|---|
| `00-READINESS-01-R2-REPORT.md` | 이 보고서 |
| `e2e_109_collector_wrapper.py` | E2E 109-ID 수집 래퍼 **0.3.0-r2** (R2-B/C/D/E) |
| `mailbox_130_collector_wrapper.py` | Mailbox 130-ID 수집 래퍼 **0.2.0-r2** (R2-A/C/D/E) |
| `mailbox_130_expected_ids.json` | Mailbox 130 기대 ID 핀(실제 동결 v0.13, R1 과 byte 동일) |
| `e2e_109_collector_spec-r2.md` · `mailbox_130_collector_spec-r2.md` | 수집 래퍼 계약 R2 |
| `ready-03-readonly-protection-r2.md` · `ready-04-dedicated-paths-r2.md` · `ready-06-readback-preservation-r2.md` · `ready-09-gate-phasing-r2.md` | READY 문서 R2(R1 본문 + R2 부록) |
| `ready-01-10-matrix-r2.json` | READY-01~10 R2 상태 매트릭스(R1 + R2 부록) |
| `real-execution-approval-candidate.r2.json` | R2 승인 후보 재생성(미발급·NOT_READY/BLOCKED·0/5) |
| `candidate_validator.py` | 승인 후보·게이트·역할 ID 계약·최종 봉인 계약 기계 검증기 |
| `build_candidate_r2.py` | 승인 후보 R2 생성기(실제 파일 해시 계산) |
| `run_rr_tests.py` | RR-01~60 실행기 → `rr-01-60-results.json`, `rr-traceability.json`, `evidence/*` |
| `run_pre_fix_repro.py` | 교정 전 실패 재현기 → `pre-fix-repro-r2.json` (+ R1 7건 byte 보존) |
| `r2_harness.py` | 합성 시나리오·pin-set 하네스(실제품 ID 기대 목록) |
| `product_contract_parity.py` · `product-contract-parity-results.json` | 실제품 계약 동등성 읽기 전용 대조 |
| `hash_verify.py` · `hash-verification-r2.json` | 361/26/19 전후 실측 SHA 대조·파일별 changed/missing/added 진단 |
| `fixtures/synth_e2e/` | E2E 실제 ID 109개 합성 fixture(+ R2 fault 주입) |
| `fixtures/synth_mailbox/` | Mailbox 실제 ID 130개·18그룹 합성 fixture(+ R2 fault 주입) |
| `rr-01-60-results.json` · `rr-traceability.json` | RR-01~60 결과·추적표 |
| `pre-fix-repro-r2.json` | 교정 전 실패 재현 6건(+ R1 7건 보존 메타) |
| `evidence/` | 정상 합성 매니페스트·최종 봉인 영수증 2종, 합성 pin-set 2종, `synthetic-validation-r2.json`, `hash-before-snapshot.json`, `pre-fix-repro-r1-preserved.json` |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외, `sha256sum -c` 전건 OK) |

## 7. 미확인·한계 투명 고지

- **실제 제품 663건 실행 0회.** 모든 검증은 합성 fixture(동결 제품 코드 아님)와 정적 검증이다. 실제 Runtime 296·Adapter 128·Mailbox 130·E2E 109 결과는 `NOT_RUN`.
- **`ELR1-F07-G1~G5` 0/5 UNCONFIRMED, `TR-GATE-01~05` 0/5 UNCONFIRMED 유지.** R2 코드가 게이트를 승격하지 않는다.
- **OS 수준 읽기 전용 강제(L3) 미실측**: `os_readonly_enforcement="UNCONFIRMED"` 유지. L0+L1+L2 는 defense-in-depth 이며 L3 와 자동 동등 인정하지 않는다. 실행 중 일시 쓰기(transient writes)는 관측 수단이 없어 `UNCONFIRMED` 로 표기한다.
- **내용 스냅샷 관측 범위**: 실제 이전 트랙 영역(`old_track_temp_root`)은 승인 관측 범위 밖이므로 내용 스냅샷을 수행하지 않고 UNCONFIRMED 로 둔다. 합성 시나리오의 승인 temp 영역에서만 내용 해시 대조로 내용 변경을 검출한다(RR-56). 이는 실제 이전 영역의 내용 변경을 입증했다는 뜻이 아니다.
- **보존 검증 361·26 의 added 범위**: 기대 목록 밖 디렉터리는 무단 스캔하지 않으므로 added 는 미관측이다(`added_detection_scope="NOT_OBSERVED_TARGET_LIST_SCOPE_ONLY"`). 19 집합만 디렉터리 전체 열거 범위다.
- **교정 전 재현 6건과 RR 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아니다.
- **후보·래퍼는 미승인 초안**이다: `approval_issued=false`, `NOT_READY / BLOCKED`. 실제 실행·원장 소비·게시는 hk 별도 승인 사항이다.
- **R2-B 의 E2E fixture 실제 ID 전환**은 합성 상세 값을 실제 ID 행에 붙인 구조 동등성 검증이며 실제 E2E v0.1.2 시나리오 동작을 재현하지 않는다.

## 8. Claim boundary

본 보고서와 산출물은 `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2` 교정·합성 검증 결과이며 승인 기록·실행 권한이 아니다. `approval_issued=false`, `NOT_READY / BLOCKED`. 실제 663건 실행·운영 적합성 인증·운영 전환·권한 확대·추가 비용·D-03 관련 어떠한 결과도 포함하지 않는다.

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 신규 결함 7건(`RDR2-N01`~`N07`) + Round 1 잔여 PARTIAL 6건(`RDR1-N04`·`N05`·`N06`·`N07`·`N10`·`RDR1-OBS-07`) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ RR-01~60 검증 매트릭스 재검증 결과(통과 확인·미흡 항목), ④ 7개 핵심 검토 항목별 검토 결과(Mailbox 130 래퍼·E2E 109 래퍼·실제품 계약 동등성·구조 오류 증거 보존·관측 범위·최종 봉인 영수증·보존 진단·게이트·승인 후보 R2), ⑤ 원문 코드·JSON 대조 근거(파일:행 인용), ⑥ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑦ 미확인·경계 표기 검토, ⑧ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2"`
- `pilot_id`: `"IAAS-READINESS-R2-PILOT-008"`
- `in_reply_to`: `"IAAS-READINESS-R1-PILOT-007"`
- `reply_to_message_id`: `"MSG-a35881997830844ccd4d820cd776784f"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `3` (READINESS-01 스레드 round 2 `FAIL` 이후 R2 교정 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R2 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **13개 항목** 배열 — `RDR2-N01`~`RDR2-N07`(7) + Round 1 잔여 PARTIAL 6건(`RDR1-N04`·`RDR1-N05`·`RDR1-N06`·`RDR1-N07`·`RDR1-N10`·`RDR1-OBS-07`). 각 원소: `{"id": "RDR2-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `rr_verification`: 객체 하나 — `{"total": 60, "verified_pass": <int>, "verified_fail": <int>, "failed_rr_ids": [<실패 RR id>], "summary": "...", "evidence_ref": "..."}` (RR-01~60 재검증 집계)
- `focus_reviews`: 객체 하나에 아래 **7개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `mailbox_130_wrapper_review`, `e2e_109_wrapper_review`, `product_contract_parity_review`, `structure_error_evidence_review`, `observation_and_final_receipt_review`, `preservation_diagnostics_review`, `candidate_and_gates_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `readiness-01-r2/00-READINESS-01-R2-REPORT.md`, `readiness-01-r2/rr-01-60-results.json`, `readiness-01-r2/e2e_109_collector_wrapper.py`, `readiness-01-r2/mailbox_130_collector_wrapper.py`, `readiness-01-r2/real-execution-approval-candidate.r2.json` 등). 최소한 `REQUEST`와 `readiness-01-r2/00-READINESS-01-R2-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-29T22:30:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-INDEPENDENT-EXECUTION-READINESS-01-R2",
  "pilot_id": "IAAS-READINESS-R2-PILOT-008",
  "in_reply_to": "IAAS-READINESS-R1-PILOT-007",
  "reply_to_message_id": "MSG-a35881997830844ccd4d820cd776784f",
  "round": 3,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "RDR2-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR2-N02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR2-N03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR2-N04", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR2-N05", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR2-N06", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR2-N07", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR1-N04", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR1-N05", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR1-N06", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR1-N07", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR1-N10", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR1-OBS-07", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "rr_verification": {
    "total": 60,
    "verified_pass": 60,
    "verified_fail": 0,
    "failed_rr_ids": [],
    "summary": "...",
    "evidence_ref": "..."
  },
  "focus_reviews": {
    "mailbox_130_wrapper_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "e2e_109_wrapper_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "product_contract_parity_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "structure_error_evidence_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "observation_and_final_receipt_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_diagnostics_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "candidate_and_gates_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "readiness-01-r2/00-READINESS-01-R2-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-29T22:30:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK 의 단일 원문 번들(`all44.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale` 에 어떤 경로로 파일을 수신했는지 적어 주세요.
