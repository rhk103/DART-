# 01 — IAAS 실제 독립 실행 준비 R1 일괄 교정 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1`) 독립 기술 검토 요청서 (`IAAS-READINESS-R1-PILOT-007`)

- 케이스 ID: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` · 파일럿 ID: `IAAS-READINESS-R1-PILOT-007` · 단계: **Phase 6 / READINESS-01 검토 스레드 round 2 (R1 교정 재검토)** — R1-A~R1-G + RR-01~44 36파일 독립 검토 의견 요청
- 검토 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`d03_isolated: true`** · **`real_regression_663_executed: 0`**
- 회신 대상(`in_reply_to`): `IAAS-READINESS-PILOT-006` (round 1 · 커밋 `571b5a509ba71243adc9fb2ec987e1565a45053b` · 경로 `iaas-readiness-pilot-006/` · 22파일 · 판정 **`FAIL — REMEDIATION REQUIRED`** · 회신 원문 107,980B SHA-256 `a98c97886885de4b49c5d4a823aa86e19da8d7320f652b0bada1d00f64a14149`)
- **이 요청은 READINESS-01 스레드의 R1 교정 재검토(round 2)입니다.** 실행 제어 계층 재감사 스레드(round 1~5, round 5 `IAAS-EL-R1-CB-FINAL-PILOT-005` = `PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#176057`(완료 시 자동 게시 지시) · HK 입력 카드 응답(2026-12-29 15:34:36 KST — `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` 일괄 교정 착수, 완료 시 자동 게시 + 분할 ZIP 전달)
- 생성: 2026-12-29T07:08:11Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-e2f23d99778d89495efb2c85e3a061a7` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `readiness-01-r1/` **36파일**은 R1 산출물 **원본 바이트 그대로**입니다(`readiness-01-r1/SHA256SUMS.txt` **35/35 OK**, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`).
- 이 폴더를 추가하는 커밋의 부모는 `e201034f55e234be59231a491c1a14ed2a05b355`(현재 `main` HEAD, D-03 P2-R4 게시 커밋)입니다. 직전 IAAS 게시물 `iaas-readiness-pilot-006/`(`571b5a50…`)과 `iaas-*`·`d03-*` 이전 폴더들은 수정·삭제하지 않습니다.

## 0. 목적과 회신 요청 (요약)

1. Astra `IAAS-READINESS-PILOT-006` Round 1 판정(`FAIL — REMEDIATION REQUIRED`, Handover v13.0)의 **필수 결함 11건**(`RDR1-N01`~`N11`: P0 5 · P1 6)과 **관측 5건**(`RDR1-OBS-01`·`OBS-03`·`OBS-04`·`OBS-05`·`OBS-07`)에 대응해 `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` 일괄 교정(R1-A~R1-G)을 완료했습니다. 이 R1 산출물이 결함을 실제로 해소했는지 원문 코드·JSON·문서 기준으로 독립 재검토해 주세요.
2. 특히 아래 **7가지 핵심 검토 항목**을 중점 확인해 주세요: ① **361파일 / 26파일 / 기존 READINESS-01 19파일** 전후 SHA-256 무변경 실측(READY-01·07), ② **보호 계층 `L0+L1+L2` vs `L3`** — OBS-01 에 따른 판정 기준 명확화와 `UNCONFIRMED` 유지·자동 동등 인정 금지(READY-03), ③ **E2E 109-ID 래퍼 `0.2.0-r1`**(R1-A/B/C: 중첩 재진입 구조적 분리·3단 종료·경로 경계·`manifest_ok` 직접 조건), ④ **신규 Mailbox 130-ID 래퍼 `0.1.0-r1`**(R1-E: TRACK_C 전용 슬롯·Z-04 신규 trace·T-05 분류·중첩 자식 재진입·삭제 방지·exit 5), ⑤ **Runtime candidate·Adapter `results[]`** 계약 교정(R1-D), ⑥ **게이트 기계 매핑·순환 제거**와 `EXEC-02-R1` 승인 후보 R1 재생성(R1-F), ⑦ **RR-01~44 44/44 PASS · 교정 전 실패 재현 7/7 · 합성 fixture 기반 검증의 재현 자료**(R1-G).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(필수 결함 11건 + 관측 5건 = 16항목), `rr_verification`(RR-01~44 재검증 집계), `focus_reviews`(7개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-READINESS-01-R1-REPORT.md` 본문을 GitHub raw URL 로 읽지 못하는 상황이면(`BLOCK`), HK가 동일 내용을 **평탄 분할 ZIP 4개**로 병행 전달할 수 있습니다. 36개 readiness 파일을 디렉터리 구조 없이(평탄하게) 알파벳순 9개씩 4분할하며, 제어 3파일(`00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md`·`SHA256SUMS.txt`)은 별도 동봉합니다. 분할 ZIP은 GitHub 접근 불가 시의 전달 경로 대체용이며 게시 파일과 바이트 동일합니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R1 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `ELR1-F07-G1~G5`·`TR-GATE-01~05`는 전부 `UNCONFIRMED`(0/5), `EXEC-02-R1` 승인 후보는 `NOT_READY / BLOCKED` 초안입니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r1-pilot-007/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r1-pilot-007/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 체크섬, 자기 제외 비순환, 2/2 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r1-pilot-007/SHA256SUMS.txt` |

### 1.2 `readiness-01-r1/` — `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` 36파일 (원본 그대로, 760,757B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r1-pilot-007/readiness-01-r1/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `readiness-01-r1/00-READINESS-01-R1-REPORT.md` | 21,786 | `098bb54ef7693c3f4db65a28ace5153606f68513c1883432bb596c0b16ebdf96` | R1 일괄 교정 보고서 (R1-A~G 요약·RDR1-N01~11 해소표·교정 전 재현 7/7·RR-01~44 44/44·무변경 실측·미확인·claim boundary) |
| `readiness-01-r1/SHA256SUMS.txt` | 3,459 | `91054462c10bfc5b99982c56d0fb99c784b87fefc382f3ea2cba53b30513dccb` | readiness-01-r1 35파일 체크섬 목록 (자기 제외, 비순환, 35/35 OK; 원본 그대로) |
| `readiness-01-r1/build_candidate_r1.py` | 44,628 | `effe1c599ee784fcf6ee2577b8f284474fddb5c1cb7aa51a9866911bc1943600` | R1 승인 후보(real-execution-approval-candidate.r1.json) 생성기 (실제 파일 해시 계산) |
| `readiness-01-r1/candidate_validator.py` | 21,296 | `e3ca145872a101e45b335f3bb9a21da9b369c1e84e1e9a83a4e5c22c1ab076e4` | 승인 후보·게이트 기계 계약 검증기 (RR-29~32, 37~43) |
| `readiness-01-r1/e2e_109_collector_spec-r1.md` | 8,779 | `d875e8b8d71dc8fcd53c13dd7d656a743aba78ef606be2e008cf00666405575c` | READY-05-R1: E2E v0.1.2 109-ID 수집 래퍼 0.2.0-r1 계약 사양 |
| `readiness-01-r1/e2e_109_collector_wrapper.py` | 75,370 | `ea6acbe093f02037350f8094444bfb6a89a47c5cc35261d4fedaf0a441cd5d9f` | E2E 109-ID 수집 래퍼 0.2.0-r1 (R1-A/B/C, 75,370B, sha256 ea6acbe0…) |
| `readiness-01-r1/evidence/e2e-collector-manifest.synthetic-normal.json` | 18,765 | `f7370763305798461d41ffd491a77efb10a604ce855f974044ec76c36bf197ef` | E2E 합성 109-ID 정상 실행 수집 매니페스트 |
| `readiness-01-r1/evidence/hash-before-snapshot.json` | 160,916 | `ce6e6b95481fdd343703065e8cee3a2a5f3b565620fcd92deb0a6239d8bcbb3f` | 보존 대상(361/26/19) 작업 전 SHA-256 스냅샷 |
| `readiness-01-r1/evidence/mailbox-collector-manifest.synthetic-normal.json` | 28,448 | `ee65a7730ce919f6016650a13d69f0f34da58d11188dcc99af6c96d293c0efc6` | Mailbox 합성 130-ID 정상 실행 수집 매니페스트 |
| `readiness-01-r1/evidence/pin-set.synthetic.e2e.normal.json` | 2,792 | `2e96d64839e244bf9ceb427b4746200c6d04347c0ebea00947a8c075cf52e874` | E2E 합성 전용 pin-set (실제 제품 경로 아님) |
| `readiness-01-r1/evidence/pin-set.synthetic.mailbox.normal.json` | 2,619 | `c106f0db3d55c42846af33e67b8c116ab2dd20f3689736de9f180d5e6ab9de0e` | Mailbox 합성 전용 pin-set (실제 제품 경로 아님) |
| `readiness-01-r1/evidence/synthetic-validation-r1.json` | 1,669 | `f05f8b963843e2644606cd09d9e31ae702b234392988c269dd3d2fd06ae6f3a1` | 합성 정상 실행 요약 (E2E 109 / Mailbox 130, product_execution_count=0) |
| `readiness-01-r1/fixtures/synth_e2e/e2e_child_runner.py` | 199 | `06ceac1283d113c91ad1256cb083259f8e2f0c944fed8c299850870d5612d25f` | E2E 합성 fixture 중첩 자식 러너 (제품 코드 아님) |
| `readiness-01-r1/fixtures/synth_e2e/e2e_integration_policy.json` | 308 | `b302f10b7c3ef66c1dd7fb4a2bd3e9c45d1fd7333a6074302eeed4869d9c1c18` | E2E 합성 fixture 정책 (temp_area 1필드 치환 대상) |
| `readiness-01-r1/fixtures/synth_e2e/e2e_integration_tests.py` | 21,724 | `f3d7e4b0fbd1a371df96bbf0ec86dc9d31e4409fff12c9a7adf0e114178958d3` | E2E 합성 fixture 테스트 드라이버 (109 synthetic IDs) |
| `readiness-01-r1/fixtures/synth_e2e/e2e_integrator.py` | 428 | `3a90316ddb3098ba304aa021e4b84bf976155aafb077235774dcba77867436da` | E2E 합성 fixture integrator 대역 |
| `readiness-01-r1/fixtures/synth_mailbox/durable_mailbox.py` | 3,650 | `817351389155d1284ccf1dcb787b2e7c75569c929eae1bac970459489d51212a` | Mailbox 합성 fixture 대역 (동결 durable_mailbox v0.13 아님) |
| `readiness-01-r1/fixtures/synth_mailbox/e2e-demo-trace.json` | 279 | `317f1ff02a1117b5438cc8623b56b878a6bb69f75ae73fa1c1b5635a1ba86e1e` | Mailbox 합성 기존 trace 대역 (동결 trace 아님) |
| `readiness-01-r1/fixtures/synth_mailbox/mailbox_tests.py` | 18,353 | `89ea4068dbb9931565ffeb5f59b3ea12243ff0ddbb82653b816f075bcb71a8a0` | Mailbox 합성 fixture 테스트 드라이버 (130 synthetic IDs) |
| `readiness-01-r1/hash-verification-r1.json` | 1,877 | `2d93f7cec4ba40fb3cd8a713bf07551ec7c2c9080851f75ab8fa2d865fcbcafa` | 361/26/19 전후 SHA-256 대조 결과 (all_identical=true) |
| `readiness-01-r1/hash_verify.py` | 7,001 | `a8e8cc97e03f4f8be9e02c9a6cc7e47955c4681623efb8d386018bfa5325071a` | 361/26/19 전후 SHA-256 대조기 |
| `readiness-01-r1/mailbox_130_collector_spec-r1.md` | 7,062 | `23a6cd2d08f9e19949b3b2ea8bd39950a05aacd56b3fb1e526b7eb91eb5c34fb` | READY-04/05/06-R1: Durable Mailbox v0.13 130-ID 전용 수집 래퍼 0.1.0-r1 계약 사양 |
| `readiness-01-r1/mailbox_130_collector_wrapper.py` | 68,820 | `5a025a64560686b775a44170cae1cc402494509ea79b8dd51a956ff5b2b36d07` | Mailbox 130-ID 전용 수집 래퍼 0.1.0-r1 (R1-E, 신규, 68,820B, sha256 5a025a64…) |
| `readiness-01-r1/mailbox_130_expected_ids.json` | 1,640 | `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f` | Mailbox 130 기대 ID 핀 (동결 test-results.json checks[] 에서 생성, 1,640B) |
| `readiness-01-r1/pre-fix-repro.json` | 7,393 | `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137` | 교정 전 실패 재현 7/7 (RDR1-N01/02/03/08/09/10/11) |
| `readiness-01-r1/r1_harness.py` | 10,147 | `9c47e8e8d299d56de4c6263426df8740682773967bc6121273bf6db22a2666f4` | 합성 시나리오·pin-set 하네스 |
| `readiness-01-r1/ready-01-10-matrix-r1.json` | 7,284 | `dc4f0789851a18db2b8368d00cbe920815c530519954f60b5ac8bebbc1f5254f` | READY-01~10 R1 상태 매트릭스 |
| `readiness-01-r1/ready-03-readonly-protection-r1.md` | 3,727 | `960e1e431ebea8bcfb18ce66cc450b2df0e3b84e6552aeb98ed335ddc17254bf` | READY-03-R1: 보호 계층·OBS-01 해소 (L3=UNCONFIRMED, L0+L1+L2 defense-in-depth) |
| `readiness-01-r1/ready-04-dedicated-paths-r1.md` | 5,970 | `5f7d3e58a81cedd1a459de891989c92205adb48f68a1946966a8d06d3232fbd8` | READY-04-R1: 전용 경로·후보별 계약 교정 (Runtime candidate·Adapter results[]·Mailbox 전용 슬롯) |
| `readiness-01-r1/ready-06-readback-preservation-r1.md` | 4,200 | `d2bd239e35e9ab57e615e1cae891f35cec9875f43df4572ae9a675c1bf76edb2` | READY-06-R1: readback 보존 계약·후보별 최종 독립 성공 조건 |
| `readiness-01-r1/ready-09-gate-phasing-r1.md` | 4,588 | `4f668b7290efbb8562cd1d81a4424c961bb72cb9ae8c38947583ad6e0c37e71c` | READY-09-R1: 게이트 기계 매핑·순환 제거 (15개 phase_split 배열 실항목) |
| `readiness-01-r1/real-execution-approval-candidate.r1.json` | 69,334 | `c816229779cbd02330e3f4c9543d4366cba5556c10b41244df37f59b8ef27878` | R1 승인 후보 재생성 (미발급, NOT_READY/BLOCKED, 69,334B, sha256 c8162297…) |
| `readiness-01-r1/rr-01-44-results.json` | 35,424 | `16596029cbf4aac030925ba5534b367e8b0a971d696b926a15ce924cb11e9628` | RR-01~44 검증 결과 (44/44 PASS, 0 FAIL, product_execution_count=0) |
| `readiness-01-r1/rr-traceability.json` | 11,784 | `d394849e01af8fd9311ad3466f9e754e84f202d84484b545a2b1588854ea4233` | RR↔요구사항·결함·테스트 함수 추적표 (44행) |
| `readiness-01-r1/run_pre_fix_repro.py` | 15,207 | `05dedb8f433e63a8d1e7c4292a3ddb792fb9400de06409609f0c74982cab3536` | 교정 전 실패 재현기 (pre-fix-repro.json 생성) |
| `readiness-01-r1/run_rr_tests.py` | 63,831 | `d99fd187f060501c1f0c07f3fa9625ff27710aeba1a0b65cbc541fc4ee79d0e2` | RR-01~44 필수 합성·정적 검증 매트릭스 실행기 |

### 1.3 먼저 읽을 순서 (권장)

1. `readiness-01-r1/00-READINESS-01-R1-REPORT.md` — R1 일괄 교정 보고서 (R1-A~G 요약·RDR1-N01~11 해소표·교정 전 재현 7/7·RR-01~44 44/44·무변경 실측·미확인·claim boundary; 이 요청서 §5에 원문 그대로 수록)
2. `readiness-01-r1/rr-01-44-results.json` · `readiness-01-r1/rr-traceability.json` · `readiness-01-r1/pre-fix-repro.json` — RR-01~44 결과·추적표·교정 전 실패 재현 7건
3. `readiness-01-r1/hash-verification-r1.json` — 361/26/19 전후 SHA-256 대조 (`all_identical=true`)
4. `readiness-01-r1/e2e_109_collector_wrapper.py` · `readiness-01-r1/e2e_109_collector_spec-r1.md` — E2E 109-ID 래퍼 `0.2.0-r1` (R1-A/B/C)
5. `readiness-01-r1/mailbox_130_collector_wrapper.py` · `readiness-01-r1/mailbox_130_collector_spec-r1.md` · `readiness-01-r1/mailbox_130_expected_ids.json` — Mailbox 130-ID 래퍼 `0.1.0-r1` (R1-E)
6. `readiness-01-r1/real-execution-approval-candidate.r1.json` · `readiness-01-r1/candidate_validator.py` · `readiness-01-r1/ready-01-10-matrix-r1.json` — 승인 후보 R1·검증기·READY 매트릭스 (R1-F)
7. `readiness-01-r1/ready-03-readonly-protection-r1.md` · `ready-04-dedicated-paths-r1.md` · `ready-06-readback-preservation-r1.md` · `ready-09-gate-phasing-r1.md` — READY 문서 R1 교정본
8. `readiness-01-r1/evidence/` · `readiness-01-r1/fixtures/` — 합성 정상 실행 매니페스트·pin-set·합성 fixture 소스 (제품 코드 아님)

> 참고: R1 이 수정하지 않은 원본 19파일(기존 READINESS-01 산출물: `e2e_109_expected_ids.json`, `preserved-361-baseline.json`, `legacy-26-dependencies.json`, `readonly_precheck.py` 등)은 직전 IAAS 게시물 `iaas-readiness-pilot-006/readiness/`(`571b5a50…`)에 그대로 보존되어 있습니다. R1 폴더에는 R1 산출물 36파일만 있습니다. 361 기준선 원본 파일·이전 의존성 26파일 원본은 공개 게시하지 않았습니다(해시 증명·인벤토리 JSON만 제출).

## 2. 재검토 체크리스트 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1`)

아래 각 결함·관측에 대해 **R1 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 필수 결함 11건 해소 확인

| ID | 심각도/우선 | Round 1 판정(요지) | R1 교정 위치 | 확인 포인트 (RR) |
|---|---|---|---|---|
| **RDR1-N01** | HIGH/P0 | 실제 모드에서 SUITE-02 중첩 자식을 스스로 차단(rc 64 vs 요구 rc 1) | R1-A · `e2e_109_collector_wrapper.py` 0.2.0-r1 | 최상위/내부 재진입을 구조적 토큰 계약으로 분리(1회용 토큰·계약 레코드·ppid·정확 인수 조합); 최상위 `--no-out`·`--simulate-fail` 은 항상 64, 내부는 정확 조합만 허용·소비; 최상위 정상 요청 성공; 자식 종료코드 1 관측 (RR-02~06) |
| **RDR1-N02** | HIGH/P0 | 중첩 프로세스 예외 시 원본 미치환 명령 자동 fallback | R1-A | 프록시 판별/실행 분리·예외 fallback 0·`EXECUTION_UNCERTAIN` 보존·자식 PID/종료 상태 기록; timeout·spawn 오류 시 원본 추가 실행 0 (RR-07,08) |
| **RDR1-N03** | HIGH/P0 | `manifest_ok=false` 와 원본 rc=0 동시 발생 시 래퍼가 0 반환 | R1-B | 원본 rc / 수집 검증 상태 / 최종 rc 3단 분리 — `manifest_ok=false` 면 원본 rc 0 이어도 최종 비-0; 보조 산출물 누락·동결 더미 변경 시 실패 (RR-10,22,23) |
| **RDR1-N04** | HIGH/P1 | 합성 검증이 실제 모드 핵심 제어 분기 우회 | R1-A | 합성 전용 pin-set 으로 실제 핀 검사·금지 인수·경로 경계 분기를 동일 통과; 실제 제품 경로 pin-set 은 거부(rc 64); 미핀 우회 옵션(`--allow-unpinned-source-for-synthetic-validation`) 제거 (RR-01,02,06) |
| **RDR1-N05** | HIGH/P1 | config/state 경로 봉쇄·승인 출력 분류 불완전 | R1-C · 래퍼 2종 | `config_dir`·`state_dir` 포함 모든 쓰기 경로 완전 일치 강제, 타 후보 슬롯·이전 트랙 침범 금지, 기존 파일 덮어쓰기 금지(`O_EXCL`), 승인 출력 정확 파일명 허용목록 재분류 + 예상 밖 출력 별도 위반 (RR-24~28) |
| **RDR1-N06** | HIGH/P1 | 수집 증거가 완전한 성공 조건 강제 없이 기록 | R1-B | `manifest_ok` 직접 조건 확장(행 스키마·독립 readback 재계산·trace 최초↔최종 해시 동일성·중첩 횟수·temp 정리·remap 1필드·승인 출력 정확 목록·truncated 반영) (RR-13~20,22) |
| **RDR1-N07** | MEDIUM/P1 | 기대 ID 핀 검증이 실행 후·실패 증거 보존 불완전 | R1-B | 기대 ID 핀 PRE 검증(미존재·불일치 시 exit 78·쓰기 0), 사후 변경 대조, 관측 순서 원형 보존+차이 기록(판정은 집합 기준), 불완전 증거 보존·재실행 금지 (RR-11,12,16,21,44) |
| **RDR1-N08** | HIGH/P0 | Runtime 명령이 candidate 가 아닌 루트 디렉터리 사용 | R1-D | 위치 인자 `/workspace/downloads/iaas-runtime-build-v0284/candidate` 로 정정 + `env_verify.py`·`runtime_build.py` 존재·SHA 정적 확인 결합 (RR-29,30,43) |
| **RDR1-N09** | HIGH/P1 | Adapter 원시 결과 배열 키가 `checks` 가 아닌 `results` | R1-D | Adapter 원시 키 `results[]`(128행) 정정 + 최종 성공 계약(stdout `artifact_readback_ok=true`·results 128·artifact_bytes·무결성 재계산·stdout/디스크 불일치 0); readback=false·rc=0 차단 (RR-31,32,43) |
| **RDR1-N10** | HIGH/P0 | Mailbox TRACK_C 단독 치환으로 Z-04 trace 정체성·T-05 분류·중첩 경계 보존 불가 | R1-E · `mailbox_130_collector_wrapper.py` 0.1.0-r1 (신규) | TRACK_C 전용 슬롯, Z-04 재독해 대상을 신규 trace 로 일치, T-05 정확 파일명 허용목록(raw 보존), SUITE-02 `--inner-force-fail` 중첩 자식 구조적 재진입(이전 경로 차단·fallback 0), 기존 영역 삭제 방지, `/tmp` 사전조건, 최종 readback·exit 5 보존, 130건+신규 trace 결합, 동결 trace 미사용·무변경, 예상 밖 출력 검출 (RR-33~36) |
| **RDR1-N11** | HIGH/P1 | G1~G5 기계 판독형 `phase_split` 15개 배열 전부 공란 | R1-F · `real-execution-approval-candidate.r1.json` | G1~G5 `phase_split` 15개 배열 실항목(공란 0), `blocks_dispatch`/`blocks_final_acceptance` 분리(순환 0, `post_items_blocking_dispatch=0`), 미확인 게이트 자동 PASS 차단, 템플릿 `approved_by=null`·`required_approver="HK"`, 래퍼 정규 식별자 2종·실제 SHA 결합, 후보별 확정 argv·파일명·결과 키 (RR-37~39,41~43) |

### 2.2 관측 5건 확인 (및 잔여 미확정)

| 관측 | R1 처리 | 확인 포인트 |
|---|---|---|
| **RDR1-OBS-01** | R1-C · `ready-03-readonly-protection-r1.md` | OS 강제(L3) 미실측 `UNCONFIRMED` 유지, `L0+L1+L2` 는 defense-in-depth 이며 L3 와 자동 동등 인정하지 않음, hk 위험 수용과 기술 PASS 엄격 분리 (RR-40) |
| **RDR1-OBS-03** | R1-F · `real-execution-approval-candidate.r1.json` | `blocks_dispatch` vs `blocks_final_acceptance` 분리 — open items 27개(dispatch-blocking 16 / final-acceptance-only 11), `post_items_blocking_dispatch=0`, 순환 제거 (RR-38) |
| **RDR1-OBS-04** | R1-F | 승인 템플릿 `approved_by=null`, `required_approver="HK"`, `ledger_consumable=false` (RR-41) |
| **RDR1-OBS-05** | R1-F | 래퍼 정규 식별자 2종(`e2e_109_collector_wrapper.py` 0.2.0-r1 · `mailbox_130_collector_wrapper.py` 0.1.0-r1)만 사용, 실제 파일 SHA·바이트 결합, 변경 래퍼+기존 후보 결합 거부 (RR-42,43) |
| **RDR1-OBS-07** | R1-G | 합성 fixture 소스(`fixtures/synth_e2e/`·`fixtures/synth_mailbox/`)·`run_rr_tests.py`·`pre-fix-repro.json` 재현 자료 포함 (전체 RR) |

- **잔여 미확정(이번 R1 범위 밖, 기존 상태 유지)**: `RDR1-OBS-02`(스냅샷 안정성 실제 작성자 통제)·`OBS-06`(환경 수치 측정 시점 표기)·`OBS-08`(361 전체 세부 원문 검토 보충). 이 항목이 R1 에서 해소된 것으로 주장하지 않습니다.

### 2.3 핵심 검토 항목 7가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **7개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `preservation_361_review` | READY-01 · 361파일 보존 기준선 | 361파일/19,449,397B aggregate `fddf421e…` 전후 동일(`hash-verification-r1.json` `all_identical=true`, changed/missing/added 0/0/0), 동결 기대 목록 일치(`matches_frozen_expected_list=true`). |
| `legacy_26_review` | READY-07 · 이전 의존성 26파일 | 26파일/1,822,768B aggregate `e9591cc2…` 전후 동일, 동결 기대 목록 일치, 보호 범위는 여전히 hk 승인 대기. |
| `protection_layer_review` | READY-03 · 보호 계층 `L0+L1+L2` vs `L3` (OBS-01) | L3 불가 실측 유지·`UNCONFIRMED`, L0+L1+L2 defense-in-depth 한계 명시, 자동 동등 인정 거부, hk 위험 수용≠기술 PASS 분리, RR-40. |
| `e2e_109_wrapper_review` | READY-05 · E2E 109-ID 래퍼 `0.2.0-r1` (R1-A/B/C) | 중첩 재진입 구조적 계약·최상위 금지 인수 차단·fallback 0·3단 종료 분리·`manifest_ok` 직접 조건·PRE 핀 검증·경로 완전 일치·합성 109-ID 정상 실행(manifest_ok=true, collected 109, child rc [1], approved 4 / external 0)과 제품 E2E 109건 `NOT_RUN`. |
| `mailbox_130_wrapper_review` | READY-05/06 · Mailbox 130-ID 래퍼 `0.1.0-r1` (R1-E, 신규) | TRACK_C 전용 슬롯·Z-04 신규 trace 일치·T-05 분류 보존·중첩 자식 재진입·영역 삭제 방지·`/tmp` 사전조건·exit 5 보존·130+신규 trace 결합·동결 trace 미사용·무변경, 합성 130-ID 정상 실행(collected 130, approved 1 / external 0)과 제품 Mailbox 130건 `NOT_RUN`. |
| `gate_phasing_review` | READY-09 · 게이트 기계 매핑·순환 제거 (RDR1-N11, OBS-03) | G1~G5 `phase_split` 15개 배열 실항목(공란 0), `blocks_dispatch`/`blocks_final_acceptance` 분리, 순환 0·`post_items_blocking_dispatch=0`, 미확인 게이트 자동 승격 0, 게이트 상태 0/5 UNCONFIRMED 유지. |
| `approval_candidate_review` | READY-10 · `EXEC-02-R1` 승인 후보 R1 | `IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1` 초안이 승인 기록이 아님(`approval_issued=false`, `NOT_READY/BLOCKED`), 래퍼 핀 일치·후보별 명령/파일명/결과 키 정본·Runtime candidate·Adapter `results[]` 반영·open items 27·hk 결정 7건·승인 템플릿 미발급 분리. |

### 2.4 RR-01~44 검증 매트릭스 확인 포인트

- `rr-01-44-results.json`: **총 44 / PASS 44 / FAIL 0**, `product_execution_count=0`, `candidate_sha256`·`wrapper_sha256` 2종 핀 일치, 실행 시각 `2026-12-29T06:59:14Z`.
- `rr-traceability.json`: RR 44건 각각의 요구사항·테스트 함수(`run_rr_tests.py::rrNN`)·관련 결함(`RDR1-Nxx`) 매핑.
- `pre-fix-repro.json`: 교정 전 실패 재현 **7/7**(`RDR1-N01`·`N02`·`N03`·`N08`·`N09`·`N10`·`N11`) — 기존 초안·동결 원본 읽기 전용, 제품 실행 0.
- `evidence/synthetic-validation-r1.json`: E2E 109-ID fixture·Mailbox 130-ID fixture 정상 실행 결과(합성 전용, 제품 실행 0) 및 수집 매니페스트 2종·합성 pin-set 2종·사전 해시 스냅샷.
- 검증은 **합성 fixture + 정적 검증만**입니다. 실제 제품 663건(runtime 296 · adapter 128 · mailbox 130 · e2e 109)은 실행하지 않았습니다.

### 2.5 경계·미확인·정직 표기 확인

- `approval_issued: false` / `NOT_READY` / `BLOCKED` — 어떤 R1 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED**, `TR-GATE-01~05` = **0/5 UNCONFIRMED**, 실제 제품 `663건` = **`NOT_RUN`(0회)** — 이 상태값이 R1 에서 자동 승격되지 않았는지 확인해 주세요.
- `L0+L1+L2` 를 `L3` 와 동등 인정하지 않았는지, `os_readonly_enforcement` 가 `UNCONFIRMED` 로 유지되는지 확인해 주세요.
- `d03_isolated: true`, `/workspace/dart` 무변경, 추가 비용 `$0`, 외부 발송·AI 호출 0건.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R1 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위(R1-A~R1-G)**: R1-A 중첩 제어·재진입(`RDR1-N01`·`N02`·`N04`) / R1-B 수집 실패·증거(`N03`·`N06`·`N07`) / R1-C 경로·보호 경계(`N05`·`OBS-01`) / R1-D Runtime·Adapter 계약(`N08`·`N09`) / R1-E Mailbox 래퍼(`N10`) / R1-F 게이트 매핑·승인 후보(`N11`·`OBS-03`~`05`) / R1-G 합성 회귀·재현성(`RR-01~44`·`OBS-07`).
- **검증 결과**: RR-01~44 **44/44 PASS · 0 FAIL** (`rr-01-44-results.json`, `rr-traceability.json`), 교정 전 실패 재현 **7/7** (`pre-fix-repro.json`), **`product_execution_count = 0`**.
- **신규 래퍼 2종**:
  - `e2e_109_collector_wrapper.py` **`0.2.0-r1`** — 75,370B, SHA-256 `ea6acbe093f02037350f8094444bfb6a89a47c5cc35261d4fedaf0a441cd5d9f` (R1-A/B/C)
  - `mailbox_130_collector_wrapper.py` **`0.1.0-r1`** — 68,820B, SHA-256 `5a025a64560686b775a44170cae1cc402494509ea79b8dd51a956ff5b2b36d07` (R1-E, 신규)
- **보존 대상 무변경 전후 SHA-256** (`hash-verification-r1.json`, `all_identical=true`):
  - 361 보존 후보: 361파일 / 19,449,397B, aggregate `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3`, changed/missing/added `0/0/0`
  - 26 이전 의존성: 26파일 / 1,822,768B, aggregate `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319`, changed/missing/added `0/0/0`
  - 기존 READINESS-01 19파일: 19파일 / 369,197B, aggregate `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca`, changed/missing/added `0/0/0`
  - 각 세트 모두 동결 기대 목록과 일치(`matches_frozen_expected_list=true`)
- **합성 정상 실행** (`evidence/synthetic-validation-r1.json`, 합성 fixture 전용):
  - E2E 109-ID: `manifest_ok=true`, collector `PASS`, 원본 rc 0 / 최종 rc 0, collected 109 / set_equal true / all_pass true, 중첩 자식 rc `[1]`, 승인 출력 감사 approved 4 / raw external 4 / external 0
  - Mailbox 130-ID: `manifest_ok=true`, collector `PASS`, 원본 rc 0 / 최종 rc 0, collected 130, 중첩 자식 rc `[1]`, Z-04 신규 trace 재독해 true, 동결 trace unchanged true·used_as_z04_target false, 승인 출력 approved 1 / raw external 1 / external 0
- **Mailbox 130 기대 ID 핀**: `mailbox_130_expected_ids.json` 130 IDs / 1,640B, SHA-256 `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f` (동결 `test-results.json` `checks[]` 130행에서 생성, 목록 SHA-256 `6a14509b1a196f8321961eb3737f13861e582e8c42074c4762bebf4693746426`). 합성 fixture 는 별도 130 synthetic IDs 사용.
- **E2E 109 기대 ID 핀**: 기존 19파일의 `e2e_109_expected_ids.json`(SHA-256 `5d19a8f0…`)·동결 기대 목록 SHA-256 `046e48f57655a9c1976062b45f02cb48c16e3cafde9024011c608c71cc0aa289` — 기존 값 유지(변경 없음).
- **승인 후보 R1** (`real-execution-approval-candidate.r1.json`): 69,334B, SHA-256 `c816229779cbd02330e3f4c9543d4366cba5556c10b41244df37f59b8ef27878`. `approval_unit_proposed=IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1`, `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `approval_authority=HK_SOLE_APPROVER`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `real_execution_count=0`, `independent_execution=NOT_RUN`, `auto_promotion_allowed=false`, `d03_isolated=true`. `candidate_validator.py` 전 항목 PASS(phase 배열 공란 0·순환 제거·자동 PASS 차단·L3 자동 동등 거부·미발급 후보 실행 거부·래퍼 핀 일치·후보 계약 일관). open items **27개**(dispatch-blocking 16 / final-acceptance-only 11 / POST·IN blocking dispatch 0), hk 결정 요청 7건, 템플릿 `approved_by=null`·`required_approver="HK"`·`ledger_consumable=false`.
- **READY-01~10 R1 상태 매트릭스** (`ready-01-10-matrix-r1.json`): READY-01 `REVERIFIED_UNCHANGED` · READY-02 `CARRIED_FORWARD_PENDING_HK` · READY-03 `R1_CORRECTED_PENDING_HK` · READY-04 `R1_CORRECTED_PENDING_HK` · READY-05 `R1_SYNTHETIC_109_VALIDATED_PENDING_APPROVAL` · READY-06 `R1_CONTRACT_COMPLETE_PENDING_RUN` · READY-07 `REVERIFIED_UNCHANGED_PENDING_HK` · READY-08 `CARRIED_FORWARD` · READY-09 `R1_MACHINE_CONTRACT_COMPLETE` · READY-10 `R1_DRAFT_COMPLETED_NOT_ISSUED`.
- **경계**: `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`. `/tmp` 항목 0 유지(R1 작업 동안).

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued` 는 항상 `false` 입니다. `00-CASE-MANIFEST.json` 의 `approval_issued` 도 `false` 이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건 실행 0회**: R1 의 모든 실행 검증은 **합성 fixture**(제품 코드 아님: `fixtures/synth_e2e/`·`fixtures/synth_mailbox/`)와 정적 검증입니다. 실제 E2E 109·Mailbox 130·Adapter 128·Runtime 296 결과는 `NOT_RUN`(`independent_pass/fail/na = null`)입니다.
- **게이트 상태 유지**: `ELR1-F07-G1~G5` = 0/5 UNCONFIRMED, `TR-GATE-01~05` = 0/5 UNCONFIRMED. PRE_EXEC 승인·실측·CONTROLLED RUN 전에는 어떤 게이트도 승격되지 않습니다.
- **OS 수준 읽기 전용 강제(L3) 미실측**: 이 컨테이너는 `unshare -m` EPERM·`max_user_namespaces=0`·`CapEff=0` 으로 L3 불가이며, 실행자 호스트 PRE_EXEC 실측 전까지 `os_readonly_enforcement.status = UNCONFIRMED` 입니다. `L0+L1+L2` 는 defense-in-depth 이며 L3 와 자동 동등 인정하지 않습니다. hk 위험 수용 결정은 기술 PASS 와 별개입니다(`OBS-01`).
- **미확정 잔여**: `RDR1-OBS-02`·`OBS-06`·`OBS-08` 은 이번 R1 교정 범위 밖으로 기존 상태(미확인)를 유지합니다.
- **원본 19파일 참조**: R1 이 수정하지 않은 기존 READINESS-01 원본 19파일은 직전 게시물 `iaas-readiness-pilot-006/readiness/`(`571b5a50…`)에 그대로 있습니다. 361 기준선 파일·이전 의존성 26파일 원본은 공개 게시하지 않았습니다(해시 증명·인벤토리 JSON만 제출). 필요 시 `additional_material_requests` 로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL 로 읽지 못하면 HK 가 **평탄 분할 ZIP 4개**(36개 readiness 파일 알파벳순 9개씩 4분할 + 제어 3파일 동봉)로 병행 전달합니다. 분할 ZIP 내용은 게시 파일과 바이트 동일합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`readiness-01-r1/00-READINESS-01-R1-REPORT.md` 바이트 그대로)

# 00 — IAAS INDEPENDENT EXECUTION READINESS-01-R1 일괄 교정 보고서

| 구분 | 내용 |
|---|---|
| 승인 단위 | `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` (R1-A~R1-G + RR-01~44) |
| 기준 판정 | Astra `IAAS-READINESS-PILOT-006` Round 1 본 판정 `FAIL — REMEDIATION REQUIRED` (Handover v13.0, `iaas-interop/inbox/IAAS-READINESS-PILOT-006-R1/reply-raw.txt`, sha256 `a98c97886885de4b49c5d4a823aa86e19da8d7320f652b0bada1d00f64a14149`) |
| 산출 시각 | 2026-12-29 (KST) |
| 산출물 디렉터리 | `/workspace/downloads/iaas-independent-execution-readiness-01-r1/` |
| 상태 | **R1 초안 완료 · 미승인 · 실제 제품 663건 실행 0** (`product_execution_count = 0`, `real_execution_count = 0`) |
| 게이트 | `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED 유지** · `TR-GATE-01~05` = **0/5 UNCONFIRMED 유지** · `approval_issued = false`, `NOT_READY / BLOCKED` |
| 경계 | D-03 완전 분리(IAAS 전용). 기존 READINESS-01 19파일·361파일·26파일·동결 제품 원본 **무변경**(전후 SHA 실측). `/workspace/dart` 무변경. GitHub 변경·네트워크·외부 계정·추가 비용($0)·미승인 chmod 0건. |

## 1. 한눈 요약 (R1-A ~ R1-G)

| 묶음 | 대상 결함 | 결과 |
|---|---|---|
| R1-A | `RDR1-N01`·`N02`·`N04` | `e2e_109_collector_wrapper.py` **0.2.0-r1**: 최상위/내부 재진입을 구조적 토큰 계약으로 분리(최상위 `--no-out`·`--simulate-fail` always 64, 내부는 정확 조합만 허용·1회용 소비), 프록시 판별/실행 분리·예외 fallback 0·자식 PID/종료 상태 기록, 합성 pin-set 으로 실제와 **동일 제어 로직** 통과(`--allow-unpinned-source-for-synthetic-validation` 제거) |
| R1-B | `RDR1-N03`·`N06`·`N07` | 원본 rc / 수집 검증 상태 / 최종 rc 3단 분리(rc==0 이어도 manifest_ok=false 면 비-0), `manifest_ok` 직접 조건에 행 스키마·readback·trace 해시 동일성·중첩 횟수·temp 정리·remap 1필드·승인 출력 정확 목록·truncated 반영, 기대 ID 핀 검증 PRE 이동·사후 변경 대조·관측 순서 원형 보존+차이 기록·불완전 증거 보존(재실행 금지) |
| R1-C | `RDR1-N05`·`OBS-01` | `config_dir`·`state_dir` 포함 **모든 쓰기 경로 완전 일치** 강제, 원장·control·타 후보 슬롯·이전 트랙 침범 금지, 기존 파일 덮어쓰기 금지(O_EXCL), 승인 출력 **정확 파일명 허용 목록** 재분류 + 예상 밖 출력 별도 위반, 정책 사본·로그·매니페스트 관측 포함. OBS-01: OS 강제(L3)와 L0+L1+L2 자동 동등 인정 안 함·`UNCONFIRMED` 유지·hk 위험 수용과 기술 PASS 엄격 분리 |
| R1-D | `RDR1-N08`·`N09` | Runtime 위치 인자 `…/iaas-runtime-build-v0284/candidate` 정정(env_verify.py·runtime_build.py 존재·SHA 정적 확인 결합). Adapter 원시 키 `checks[]`→**`results[]`**(128행), 최종 성공 계약(stdout `artifact_readback_ok=true`·results[] 128·artifact_bytes·integrity 재계산·stdout/디스크 불일치 0) 명시 |
| R1-E | `RDR1-N10` | `mailbox_130_collector_wrapper.py` **0.1.0-r1** 신규: TRACK_C 전용 슬롯 전환, DELIVERABLES 프록시로 Z-04 재독해 대상을 신규 trace 로 일치, T-05 정확 파일명 허용목록 재분류(raw 보존), SUITE-02 `--inner-force-fail` 중첩 자식 구조적 재진입(이전 경로 차단·fallback 0), 기존 영역 삭제 방지, `/tmp` 사전조건, 최종 readback·exit 5 보존, 130건+신규 trace 결합, 동결 trace 미사용·무변경, 예상 밖 출력 검출 |
| R1-F | `RDR1-N11`·`OBS-03~05` | `real-execution-approval-candidate.r1.json` 재생성: G1~G5 `phase_split` **15개 배열 실항목(공란 0)**, `blocks_dispatch`/`blocks_final_acceptance` 분리(순환 0), 템플릿 `approved_by=null`+`required_approver="HK"`, 래퍼 정규 식별자 2종·실제 SHA 결합, 후보별 확정 argv·결과 키 정본, 0/5·NOT_READY/BLOCKED·0건 유지 |
| R1-G | `RR-01~44`·`OBS-07` | `run_rr_tests.py` + 합성 fixture 소스 포함, **RR-01~44 전건 44/44 PASS**, 교정 전 실패 재현 **7/7**(`pre-fix-repro.json`), 361/26/19 전후 SHA 무변경(`all_identical=true`), `SHA256SUMS.txt` 자체 검증 |

## 2. RDR1-N01~11 해소표

| 결함 | 심각도 | 해소 위치 | 교정 요약 | 검증 RR |
|---|---|---|---|---|
| RDR1-N01 | HIGH/P0 | R1-A · `e2e_109_collector_wrapper.py` 0.2.0-r1 | 최상위/내부 재진입 구조적 분리(토큰+계약 레코드+ppid+정확 인수+1회용) | RR-03,04,05,06 |
| RDR1-N02 | HIGH/P0 | R1-A | 프록시 판별/실행 분리, 예외 fallback 0, EXECUTION_UNCERTAIN, 자식 PID·종료 상태 기록 | RR-07,08 |
| RDR1-N03 | HIGH/P0 | R1-B | 3단 종료 분리, manifest_ok=false → 원본 rc 0 이어도 최종 비-0 | RR-10,22,23 |
| RDR1-N04 | HIGH/P1 | R1-A | 합성 pin-set 으로 실제 제어 분기 동일 통과, 미핀 우회 옵션 제거 | RR-01,02,06 |
| RDR1-N05 | HIGH/P1 | R1-C · 래퍼 2종 | config/state 포함 완전 일치, 덮어쓰기 금지, 정확 파일명 허용목록, 예상 밖 출력 위반 | RR-24,25,26,27,28 |
| RDR1-N06 | HIGH/P1 | R1-B | manifest_ok 직접 조건 확장(행 스키마·readback·trace 해시·중첩·temp·remap·허용목록·truncated) | RR-13~20,22 |
| RDR1-N07 | MEDIUM/P1 | R1-B | 기대 ID 핀 PRE 검증·사후 변경 대조·순서 원형 보존·불완전 증거 보존·재실행 금지 | RR-11,12,16,21,44 |
| RDR1-N08 | HIGH/P0 | R1-D | Runtime 위치 인자 `/workspace/downloads/iaas-runtime-build-v0284/candidate` 정정 + 정적 확인 | RR-29,30,43 |
| RDR1-N09 | HIGH/P1 | R1-D | Adapter 원시 키 `results[]`(128행)·최종 성공 계약 명시 | RR-31,32,43 |
| RDR1-N10 | HIGH/P0 | R1-E · `mailbox_130_collector_wrapper.py` 0.1.0-r1 | TRACK_C 전용 슬롯·Z-04 신규 trace 일치·T-05 분류 보존·중첩 자식 재진입·영역 삭제 방지·/tmp·exit 5·130+신규 trace 결합·동결 trace 미사용 | RR-33,34,35,36 |
| RDR1-N11 | HIGH/P1 | R1-F | G1~G5 `phase_split` 15배열 실항목(공란 0), 순환 제거 기계 계약 | RR-37,38,39,43 |
| OBS-01 | — | R1-C · `ready-03-readonly-protection-r1.md` | OS 강제 미실측 `UNCONFIRMED` 유지, L0+L1+L2 defense-in-depth 명시, 자동 동등 인정 금지, hk 위험 수용≠기술 PASS | RR-40 |
| OBS-03 | — | R1-F | `blocks_dispatch` vs `blocks_final_acceptance` 분리(open items 28개), `post_items_blocking_dispatch=0` | RR-38 |
| OBS-04 | — | R1-F | 템플릿 `approved_by=null`, `required_approver="HK"`, `ledger_consumable=false` | RR-41 |
| OBS-05 | — | R1-F | 래퍼 정규 ID 2종만 사용(초안 별칭 제거), 실제 파일 SHA·바이트 결합 | RR-42,43 |
| OBS-07 | — | R1-G | 합성 fixture 소스(`fixtures/`)·`run_rr_tests.py`·`pre-fix-repro.json` 재현 자료 포함 | 전체 |
| OBS-02/06/08 | — | 잔여(미확정) | 실제 작성자 통제·스냅샷 안정성/환경 측정 시점 표기/361 전체 세부 원문 검토는 이번 R1 범위 밖 — 아래 §7 참조 | — |

## 3. 교정 전 실패 재현 (`pre-fix-repro.json`, 7/7)

| 결함 | 내용 | 재현 방식 | 결과 |
|---|---|---|---|
| RDR1-N01 | 실제 모드에서 SUITE-02 중첩 자식을 스스로 차단 (rc 64 vs 요구 rc 1) | STATIC_CONDITION_REPRO | 재현 |
| RDR1-N02 | 중첩 프로세스 예외 시 원본 미치환 명령 자동 fallback | EXECUTABLE_CODE_REPRO (old draft _SubprocessProxy read-only import) | 재현 |
| RDR1-N03 | manifest_ok=false 와 원본 rc=0 동시 발생 시 래퍼가 0 반환 | STATIC_AST_AND_EXPRESSION_REPRO | 재현 |
| RDR1-N08 | Runtime 실행 위치 인자가 candidate 디렉터리가 아닌 루트 디렉터리 | STATIC_AND_IMPORT_PROBE (no product execution) | 재현 |
| RDR1-N09 | Adapter 원시 결과 배열 키가 checks[] 가 아니라 results[] | STATIC_JSON_CROSS_CHECK | 재현 |
| RDR1-N10 | Mailbox TRACK_C 단독 치환으로 Z-04 고정 trace 재독해·T-05 분류·중첩 자식 경계 해결 불가 | STATIC_SOURCE_CROSS_CHECK | 재현 |
| RDR1-N11 | G1~G5 기계 판독형 phase_split 15개 배열 전부 공란 | STATIC_JSON_COUNT | 재현 |

## 4. RR-01~44 검증 매트릭스 결과 (`rr-01-44-results.json`)

- 집계: **총 44 / PASS 44 / FAIL 0** (제품 실행 0, 합성 fixture + 정적 검증만)
- 추적표: `rr-traceability.json` (RR↔요구사항·결함·테스트 함수)

| RR | 검증 내용 | 기대 결과 | 판정 |
|---|---|---|---|
| RR-01 | 합성 전용 핀을 이용한 실제 정책 분기 | 합성 전용 fixture pin-set 으로 실제 핀 검사·금지 인수·경로 경계 분기를 동일 통과 | **PASS** |
| RR-02 | 정상 최상위 요청 | 허용된 합성 범위에서 최상위 정상 요청이 성공 | **PASS** |
| RR-03 | 최상위 --no-out | 최상위 요청의 --no-out 은 항상 차단 | **PASS** |
| RR-04 | 최상위 --simulate-fail | 최상위 요청의 --simulate-fail 은 항상 차단 | **PASS** |
| RR-05 | 정상 SUITE-02 내부 재진입 | 구조적 토큰 계약으로 내부 재진입이 허용되고 자식 종료코드 1 이 관측됨 | **PASS** |
| RR-06 | 잘못된 내부 재진입 인수 | 허용된 정확 조합이 아니면 내부 재진입 차단(구조적 계약) | **PASS** |
| RR-07 | 중첩 실행 시간 초과 | timeout 시 EXECUTION_UNCERTAIN 보존·원본 추가 실행 0 | **PASS** |
| RR-08 | 프로세스 생성 오류 | 재진입 명령 spawn 오류 시 원본 fallback 0 | **PASS** |
| RR-09 | 중첩 자식 잘못된 실패 수 | 자식이 잘못된 실패 수(fail=0) 보고 시 수집기 성공 불인정 | **PASS** |
| RR-10 | manifest_ok=false, 원본 rc=0 | 원본 종료코드 0 이어도 manifest_ok=false 이면 최종 실패 종료 | **PASS** |
| RR-11 | 기대 ID 파일 미존재 | 기대 ID 파일 미존재 시 실행 전 차단(exit 78, 쓰기 0) | **PASS** |
| RR-12 | 기대 ID 파일 핀 불일치 | 기대 ID 파일 핀 불일치 시 실행 전 차단(exit 78, 쓰기 0) | **PASS** |
| RR-13 | 109개 구조의 합성 ID 정상 수집 | 109개 합성 ID 전수 수집·집합/상태/상세 확인 | **PASS** |
| RR-14 | 개수 유지·중복 ID | 중복 ID(개수 유지) 차단 | **PASS** |
| RR-15 | 누락·예상 밖 ID | 누락 ID / 예상 밖 ID 차단 | **PASS** |
| RR-16 | 순서 차이 | 관측 순서 원형 보존 + 순서 차이 별도 기록(판정은 집합 기준) | **PASS** |
| RR-17 | detail 누락 | PASS 행 detail 누락 차단 | **PASS** |
| RR-18 | truncated=true | 행 truncated=true 차단 | **PASS** |
| RR-19 | 허위 readback 성공 표시 | artifact_readback.ok=true 허위 표시를 독립 재계산으로 검출 | **PASS** |
| RR-20 | 첫 trace 해시와 최종 trace 불일치 | trace 최초↔최종 해시 불일치 차단(test-results.json 과 구분) | **PASS** |
| RR-21 | 결과 JSON 마지막 부분 잘림 | 결과 JSON 잘림 시 불완전 증거·실패 매니페스트 보존(재실행 금지) | **PASS** |
| RR-22 | 보조 산출물 누락 | 보조 산출물 누락 시 실패 종료 | **PASS** |
| RR-23 | 동결 더미 파일 변경 | 동결 더미 파일 변경 시 실패 종료 | **PASS** |
| RR-24 | 승인 외 예상하지 않은 출력 | 승인 외 예상 밖 출력 파일 위반 검출 | **PASS** |
| RR-25 | 승인되지 않은 config 경로 | 승인되지 않은 config 경로는 쓰기 전 차단 | **PASS** |
| RR-26 | 승인되지 않은 state 경로 | 승인되지 않은 state 경로는 쓰기 전 차단 | **PASS** |
| RR-27 | 이미 존재하는 이전 결과 파일 | 기존 결과 파일 덮어쓰기 금지 | **PASS** |
| RR-28 | 서로 다른 후보 슬롯 침범 | 타 후보 슬롯 침범 차단 | **PASS** |
| RR-29 | Runtime 루트 잘못 지정 | Runtime 루트(=/candidate 누락) 지정 시 정적 계약 검증 실패 | **PASS** |
| RR-30 | Runtime candidate 지정 | Runtime candidate 지정 시 정적 계약 검증 통과 | **PASS** |
| RR-31 | Adapter results[] 입력 | Adapter results[] 입력 128개 구조 정상 변환(원시 형식 보존) | **PASS** |
| RR-32 | Adapter readback=false·rc=0 | Adapter readback=false 인데 rc=0 이면 차단 | **PASS** |
| RR-33 | Mailbox 신규 trace 정상 재독해 | Mailbox 신규 trace 정상 재독해·130건 결합 성공 | **PASS** |
| RR-34 | 기존 trace만 존재 | 기존 동결 trace 만 존재하면 신규 증거 불인정 | **PASS** |
| RR-35 | Mailbox 중첩 자식 이전 경로 접근 시도 | 이전 TRACK_C 경로로의 중첩 자식 접근 차단 | **PASS** |
| RR-36 | Mailbox 기존 영역 비어 있지 않음 | 전용 영역(track_c)이 비어 있지 않으면 실행 전 차단(삭제 금지) | **PASS** |
| RR-37 | G1~G5 단계 배열 누락 | G1~G5 phase_split 배열 공란은 기계 계약 검증 실패 | **PASS** |
| RR-38 | POST 증거가 실행 전 필수 완료 조건에 포함 | POST/IN 증거가 dispatch 차단 조건에 포함되면 순환 검출 | **PASS** |
| RR-39 | 미확인 게이트의 자동 PASS | 미확인 게이트를 근거 없이 PASS/CONFIRMED 로 올리면 차단 | **PASS** |
| RR-40 | L0+L1+L2만 존재하고 OS 강제 PASS 표시 | L0+L1+L2 만으로 OS 강제 PASS 표시 거부(OBS-01) | **PASS** |
| RR-41 | 미발급 승인 후보의 실행 요청 | 미발급 승인 후보에 대한 실행 요청 거부 | **PASS** |
| RR-42 | 변경된 래퍼 핀과 기존 승인 후보 결합 | 래퍼 핀 불일치(변경된 래퍼)와 기존 승인 후보 결합 거부 | **PASS** |
| RR-43 | 후보별 명령·파일명·결과 키 불일치 | 후보별 명령·파일명·결과 키 불일치 시 기계 계약 검증 실패 | **PASS** |
| RR-44 | 원장 또는 증거 미완료 상태 | 증거 미완료 상태를 불확실로 보존하고 재실행 금지 | **PASS** |

## 5. 실측·산출물 검증 수치

### 5.1 보존 대상 무변경 (전후 SHA-256, `hash-verification-r1.json`)

| 세트 | 파일 | 바이트 | 전후 aggregate sha256 | identical | changed/missing/added |
|---|---:|---:|---|---|---|
| 361 보존 후보 | 361 | 19,449,397 | `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3` | True | 0/0/0 |
| 26 이전 의존성 | 26 | 1,822,768 | `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319` | True | 0/0/0 |
| 기존 READINESS-01 19파일 | 19 | 369,197 | `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca` | True | 0/0/0 |

- `all_identical = true`. 각 세트는 동결 기대 목록과도 일치(`matches_frozen_expected_list=true`).

### 5.2 신규 래퍼 2종

| 파일 | 버전 | 바이트 | SHA-256 |
|---|---|---:|---|
| `e2e_109_collector_wrapper.py` | 0.2.0-r1 | 75,370 | `ea6acbe093f02037350f8094444bfb6a89a47c5cc35261d4fedaf0a441cd5d9f` |
| `mailbox_130_collector_wrapper.py` | 0.1.0-r1 | 68,820 | `5a025a64560686b775a44170cae1cc402494509ea79b8dd51a956ff5b2b36d07` |

### 5.3 합성 정상 실행 (`evidence/synthetic-validation-r1.json`)

| 항목 | E2E (109-ID fixture) | Mailbox (130-ID fixture) |
|---|---|---|
| `manifest_ok` | True | True |
| collector status / 원본 rc / 최종 rc | PASS / 0 / 0 | PASS / 0 / 0 |
| collected / set_equal / all_pass | 109 / True / True | 130 / True / True |
| 중첩 재진입 자식 rc | [1] | [1] |
| 승인 출력 감사 분류 | approved 4 / raw external 4 / external 0 | approved 1 / raw external 1 / external 0 |
| 동결 폴더 무변경 | True | True |
| 동결 trace | — | unchanged True, used_as_z04_target False |
| Z-04 신규 trace 재독해 | — | True |
| 이전 트랙 temp | `/workspace/.tmp/iaas_offline_e2e_01` untouched True | `/workspace/.tmp/iaas_transition_01/track_c` untouched True |

### 5.4 승인 후보 R1 (`real-execution-approval-candidate.r1.json`)

- sha256 `c816229779cbd02330e3f4c9543d4366cba5556c10b41244df37f59b8ef27878`, 69,334 bytes
- `candidate_validator.py` 전 항목 PASS: `readiness_gates_phase_arrays_complete=true`, `empty_readiness_phase_arrays=0`, `cycle_removed_no_post_item_blocks_dispatch=true`, `post_or_in_items_blocking_dispatch=0`, `unconfirmed_gate_auto_pass_blocked=true`, `os_readonly_not_auto_equivalent_to_l0_l1_l2=true`, `not_issued_candidate_execution_refused=true`(`REFUSED_APPROVAL_NOT_ISSUED`), `approval_template_not_issued_separated=true`, `wrapper_pins_match_actual_files=true`, `candidate_contracts_consistent=true`
- `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `real_execution_count=0`, `independent_execution=NOT_RUN`, `auto_promotion_allowed=false`, `d03_isolated=true`
- 템플릿 `approved_by=null`, `required_approver="HK"`, `ledger_consumable=false`
- `open_items_before_execution`: 27개 (dispatch-blocking 16 / final-acceptance-only 11 / POST·IN blocking dispatch 0)

### 5.5 기대 ID 핀

- E2E 109: `e2e_109_expected_ids.json`(기존 19파일, sha `5d19a8f0…`) ↔ 동결 `expected-test-ids.json`(66,614B, sha `11aeed55…`, 목록 sha `046e48f5…`) — 기존 값 유지
- Mailbox 130: `mailbox_130_expected_ids.json` (실제 130 IDs: bytes 1,640, sha `481368b0…`, 목록 sha `6a14509b…`) — 동결 `test-results.json` checks[] 130행에서 생성(합성 fixture 는 별도 130 synthetic IDs 사용)

## 6. 산출물 목록 (`/workspace/downloads/iaas-independent-execution-readiness-01-r1/`)

| 파일 | 내용 |
|---|---|
| `00-READINESS-01-R1-REPORT.md` | 이 보고서 |
| `e2e_109_collector_wrapper.py` | E2E 109-ID 수집 래퍼 **0.2.0-r1** (R1-A/B/C) |
| `mailbox_130_collector_wrapper.py` | Mailbox 130-ID 수집 래퍼 **0.1.0-r1** (R1-E, 신규) |
| `mailbox_130_expected_ids.json` | Mailbox 130 기대 ID 핀(동결 test-results.json checks[] 에서 생성) |
| `real-execution-approval-candidate.r1.json` | R1 승인 후보 재생성(미발급·NOT_READY/BLOCKED) |
| `candidate_validator.py` | 승인 후보·게이트 기계 계약 검증기(RR-29~32, 37~43) |
| `build_candidate_r1.py` | 승인 후보 R1 생성기(실제 파일 해시 계산) |
| `run_rr_tests.py` | RR-01~44 실행기 → `rr-01-44-results.json`, `rr-traceability.json`, `evidence/*` |
| `run_pre_fix_repro.py` | 교정 전 실패 재현기 → `pre-fix-repro.json` |
| `r1_harness.py` | 합성 시나리오·pin-set 하네스 |
| `hash_verify.py` | 361/26/19 전후 SHA 대조기 → `hash-verification-r1.json` |
| `fixtures/synth_e2e/` | E2E 109-ID 합성 fixture(`e2e_integration_tests.py`·`e2e_integrator.py`·`e2e_child_runner.py`·`e2e_integration_policy.json`) |
| `fixtures/synth_mailbox/` | Mailbox 130-ID 합성 fixture(`mailbox_tests.py`·`durable_mailbox.py`·`e2e-demo-trace.json` 기존 trace 대역) |
| `e2e_109_collector_spec-r1.md` · `mailbox_130_collector_spec-r1.md` | 수집 래퍼 계약 R1 |
| `ready-03-readonly-protection-r1.md` · `ready-04-dedicated-paths-r1.md` · `ready-06-readback-preservation-r1.md` · `ready-09-gate-phasing-r1.md` | READY 문서 R1 교정본 |
| `ready-01-10-matrix-r1.json` | READY-01~10 R1 상태 매트릭스 |
| `rr-01-44-results.json` · `rr-traceability.json` | RR-01~44 결과·추적표 |
| `pre-fix-repro.json` | 교정 전 실패 재현 7건 |
| `hash-verification-r1.json` | 361/26/19 무변경 실측 |
| `evidence/` | 정상 합성 매니페스트 2종·합성 pin-set 2종·`synthetic-validation-r1.json`·사전 해시 스냅샷(`hash-before-snapshot.json`) |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외, `sha256sum -c` OK) |

## 7. 미확인·한계 투명 고지

- **실제 제품 663건 실행 0회.** R1 의 모든 실행 검증은 합성 fixture(제품 코드 아님)와 정적 검증이다. 실제 E2E 109·Mailbox 130·Adapter 128·Runtime 296 결과는 `NOT_RUN` (`independent_pass/fail/na = null`).
- **`ELR1-F07-G1~G5` = 0/5 UNCONFIRMED, `TR-GATE-01~05` = 0/5 UNCONFIRMED 유지.** PRE_EXEC 승인·실측·CONTROLLED RUN 전에는 어떤 게이트도 승격되지 않는다.
- **OS 수준 읽기 전용 강제(L3) 미실측**: 이 컨테이너는 `unshare -m` EPERM·`max_user_namespaces=0`·`CapEff=0` 으로 L3 불가. 실행자 호스트에서 PRE_EXEC 실측 전까지 `os_readonly_enforcement.status = UNCONFIRMED`. **L0+L1+L2 는 defense-in-depth 이며 L3 와 자동 동등 인정하지 않는다.** hk 의 위험 수용 결정은 기술 PASS 와 별개다 (`OBS-01`).
- **실제 readback 실측 미수행**: 래퍼·계약·합성 검증까지이며 제품 문서의 readback 실측은 CONTROLLED RUN 대기(`ELR1-F07-G4 UNCONFIRMED`).
- **보호 범위·경로·실행자·원장·승인 레코드 미승인**: 전부 hk 결정 사항(결정 요청 7건 유지).
- **`RDR1-OBS-02`(스냅샷 안정성 실제 작성자 통제)·`OBS-06`(환경 수치 측정 시점 표기)·`OBS-08`(361 전체 세부 원문 검토 보충)** 은 이번 R1 교정 범위 밖으로 남아 있다(기존 상태 유지·미확인).
- **합성 fixture 한계**: E2E fixture 는 109-ID 구조·분기(중첩 재진입·readback·감사 분류·경로 치환)만 모사하며 제품 E2E v0.1.2의 실제 시나리오 동작을 대체하지 않는다. Mailbox fixture 도 동일(130 체크는 구조 모사용 ID).
- **`runner` 환경 의존**: 실제 래퍼 승인 명령은 `/usr/local/bin/python3.12 -I -B -S` 기준이며 실행자 호스트의 Python 경로·버전은 PRE_EXEC 에서 재확인해야 한다.
- **`/tmp` 사전조건**: R1 작업 동안 `/tmp` 항목 0 유지. Mailbox 실행 전 `/tmp` 가 비어 있지 않으면 래퍼가 차단하며 어떤 파일도 삭제하지 않는다.

## 8. Claim boundary

본 보고서와 산출물은 `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` 교정·합성 검증 결과이며 승인 기록·실행 권한이 아니다. `approval_issued=false`, `NOT_READY / BLOCKED`. 실제 663건 실행·운영 적합성 인증·운영 전환·권한 확대·추가 비용·D-03 관련 어떠한 결과도 포함하지 않는다.

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 필수 결함 11건(`RDR1-N01`~`N11`) + 관측 5건(`RDR1-OBS-01`·`OBS-03`·`OBS-04`·`OBS-05`·`OBS-07`) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ RR-01~44 검증 매트릭스 재검증 결과(통과 확인·미흡 항목), ④ 7개 핵심 검토 항목별 검토 결과(보존 기준선·26파일·보호 계층·E2E 109 래퍼·Mailbox 130 래퍼·게이트 기계 매핑·`EXEC-02-R1` 승인 후보 R1), ⑤ 원문 코드·JSON 대조 근거(파일:행 인용), ⑥ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑦ 미확인·경계 표기 검토, ⑧ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1"`
- `pilot_id`: `"IAAS-READINESS-R1-PILOT-007"`
- `in_reply_to`: `"IAAS-READINESS-PILOT-006"`
- `reply_to_message_id`: `"MSG-e2f23d99778d89495efb2c85e3a061a7"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `2` (READINESS-01 스레드 round 1 `FAIL` 이후 R1 교정 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R1 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **16개 항목** 배열 — `RDR1-N01`~`RDR1-N11`(11) + `RDR1-OBS-01`·`RDR1-OBS-03`·`RDR1-OBS-04`·`RDR1-OBS-05`·`RDR1-OBS-07`(5). 각 원소: `{"id": "RDR1-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `rr_verification`: 객체 하나 — `{"total": 44, "verified_pass": <int>, "verified_fail": <int>, "failed_rr_ids": [<실패 RR id>], "summary": "...", "evidence_ref": "..."}` (RR-01~44 재검증 집계)
- `focus_reviews`: 객체 하나에 아래 **7개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `preservation_361_review`, `legacy_26_review`, `protection_layer_review`, `e2e_109_wrapper_review`, `mailbox_130_wrapper_review`, `gate_phasing_review`, `approval_candidate_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `readiness-01-r1/00-READINESS-01-R1-REPORT.md`, `readiness-01-r1/rr-01-44-results.json`, `readiness-01-r1/e2e_109_collector_wrapper.py`, `readiness-01-r1/mailbox_130_collector_wrapper.py`, `readiness-01-r1/real-execution-approval-candidate.r1.json` 등). 최소한 `REQUEST`와 `readiness-01-r1/00-READINESS-01-R1-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-29T08:30:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1",
  "pilot_id": "IAAS-READINESS-R1-PILOT-007",
  "in_reply_to": "IAAS-READINESS-PILOT-006",
  "reply_to_message_id": "MSG-e2f23d99778d89495efb2c85e3a061a7",
  "round": 2,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "RDR1-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "rr_verification": {
    "total": 44,
    "verified_pass": 44,
    "verified_fail": 0,
    "failed_rr_ids": [],
    "summary": "...",
    "evidence_ref": "..."
  },
  "focus_reviews": {
    "preservation_361_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "legacy_26_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "protection_layer_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "e2e_109_wrapper_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "mailbox_130_wrapper_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "gate_phasing_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "approval_candidate_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "readiness-01-r1/00-READINESS-01-R1-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-29T08:30:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK 의 평탄 분할 ZIP 4개 병행 전달로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale` 에 어떤 경로로 파일을 수신했는지 적어 주세요.
