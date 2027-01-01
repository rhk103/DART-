# 01 — IAAS 실제 독립 실행 준비 R3 제한 교정 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3`) 독립 기술 검토 요청서 (`IAAS-READINESS-R3-PILOT-009`)

- 케이스 ID: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3` · 파일럿 ID: `IAAS-READINESS-R3-PILOT-009` · 단계: **Phase 6 / READINESS-01 검토 스레드 round 4 (R3 제한 교정 재검토)** — R3-A~R3-D + RR-01~72 43파일 독립 검토 의견 요청
- 검토 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`d03_isolated: true`** · **`real_regression_663_executed: 0`**
- 회신 대상(`in_reply_to`): `IAAS-READINESS-R2-PILOT-008` (round 3 · 커밋 `c10474c11e8a743ed71facf76f7bdb60a372681a` · 경로 `iaas-readiness-r2-pilot-008/` · 44파일 · 판정 **`FAIL — LIMITED REMEDIATION REQUIRED`** (Handover v13.4) · 회신 원문 88,991B SHA-256 `43428c06f4c1d7eba23d3c70d9df4d2050bb94f0955adc489832b8b879a0ad21`)
- **이 요청은 READINESS-01 스레드의 R3 제한 교정 재검토(round 4)입니다.** 실행 제어 계층 재감사 스레드(round 1~5, round 5 `IAAS-EL-R1-CB-FINAL-PILOT-005` = `PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#176057`(완료 시 자동 게시 지시) · HK 입력 카드 응답(2026-12-29 19:33:34 KST — ① `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3` 제한 교정 착수, R3-A~D + RR-01~72 → 완료 시 자동 게시 + 단일 번들 ZIP 전달)
- 생성: 2026-12-29T11:02:15Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-df4b0959926dc496ec86fdab303a5b2f` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `readiness-01-r3/` **43파일**은 R3 산출물 **원본 바이트 그대로**입니다(`readiness-01-r3/SHA256SUMS.txt` **42/42 OK**, 자기 제외·비순환; 상위 `SHA256SUMS.txt` **45/45 OK** = 제어 2파일 + `readiness-01-r3/` 43파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`).
- 이 폴더를 추가하는 커밋의 부모는 `c10474c11e8a743ed71facf76f7bdb60a372681a`(현재 `main` HEAD, 직전 IAAS 게시물 `iaas-readiness-r2-pilot-008/` 커밋)입니다. 직전 IAAS 게시물 `iaas-readiness-r2-pilot-008/`과 그 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra `IAAS-READINESS-R2-PILOT-008` Round 3 판정(`FAIL — LIMITED REMEDIATION REQUIRED`, Handover v13.4)의 **신규 결함 5건**(`RDR3-N01`~`N05`: High 4 · Medium 1)과 **Round 3 잔여 PARTIAL 6건**(`RDR2-N03`·`RDR2-N05`·`RDR2-N07`·`RDR1-N06`·`RDR1-N07`·`RDR1-N10`)에 대응해 `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3` 제한 교정(R3-A~R3-D)을 완료했습니다. 이 R3 산출물이 결함을 실제로 해소했는지 원문 코드·JSON·문서 기준으로 독립 재검토해 주세요.
   - Round 3 추가 자료 요청(`RDR3-M01`~`M03`)과 종료 기준(`EX-C01`~`EX-C10`)에도 대응 산출물을 제출했습니다(§2.3, §3).
   - Round 3 에서 `CLOSED` 로 판정된 7건(`RDR2-N01`·`N02`·`N04`·`N06`·`RDR1-N04`·`N05`·`RDR1-OBS-07`)은 R3 에서 변경·퇴행이 없어야 합니다(RR-01~60 유지 회귀).
2. 특히 아래 **6가지 핵심 검토 항목**을 중점 확인해 주세요: ① **최종 증거 수락 검증기 강화**(R3-A — 두 래퍼의 `verify_final_evidence()`: `results_dir` 필수, 필수 원시 파일 실재·일반 파일, 봉인 `manifest.outputs` 대비 현재 디스크 바이트·SHA-256 직접 재측정, 잘린/비객체 manifest·정수 종료코드·record 계약), ② **E2E 중첩 구조 오류·원시 문서 일관성**(R3-B — `resources.parent_audit_*` 내부 자료형 선검증, `doc.exit_code == rc`·기대 종료코드·`integrity.ok`·원시↔재계산 integrity 8필드 결합), ③ **Mailbox 실제 trace 구조·내용 동등성**(R3-C — 4단계 17/15/14/6·counterexamples 83건·summary 6필드, 최종 trace 독립 검증·Z-04 상세 대조, 계약 동등성 대조), ④ **RR-01~72·교정 전 재현·최종 증거 수락 부정/양성 시험**(R3-D — RR-01~60 유지 + RR-61~72 신규 12묶음, `final-evidence-acceptance-negative-results.json`), ⑤ **보존·경계**(361/26/19/R1 36/R2 41 전건 무변경, `d03_isolated`, `/workspace/dart` 무변경, 실제 제품 663건 0회), ⑥ **승인 후보 R3·게이트**(래퍼 실측 SHA·바이트 핀, `approval_issued=false`, `NOT_READY/BLOCKED`, 0/5).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(RDR3-N01~N05 5건 + 잔여 PARTIAL 6건 = 11항목), `rr_verification`(RR-01~72 재검증 집계), `focus_reviews`(6개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-READINESS-01-R3-REPORT.md` 본문을 GitHub raw URL 로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 46파일 전체를 담은 **단일 원문 번들**(`all46.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R3 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `ELR1-F07-G1~G5`·`TR-GATE-01~05`는 전부 `UNCONFIRMED`(0/5), `EXEC-02-R1` 승인 후보 R3는 `NOT_READY / BLOCKED` 초안입니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r3-pilot-009/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r3-pilot-009/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 + `readiness-01-r3/` 43파일 = 45줄 체크섬, 자기 제외 비순환, 45/45 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r3-pilot-009/SHA256SUMS.txt` |

### 1.2 `readiness-01-r3/` — `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3` 43파일 (원본 그대로, 1,324,323B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-r3-pilot-009/readiness-01-r3/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `readiness-01-r3/00-READINESS-01-R3-REPORT.md` | 23,596 | `2a125c8db5a8753177aa69e082dc2a69442627b9f07ed836e273c7785ae2fa4c` | R3 제한 교정 보고서 (R3-A~D 요약·RDR3-N01~N05 및 잔여 PARTIAL 해소표·교정 전 재현 5/5·RR-01~72 72/72·실제품 계약 동등성·무변경 실측·미확인·claim boundary) |
| `readiness-01-r3/SHA256SUMS.txt` | 4,246 | `558159f18d0ea29559275cac6f09c168dd12476d51c6c253d2ad70a04b1af013` | readiness-01-r3 42파일 체크섬 목록 (자기 제외, 비순환, 42/42 OK; 원본 그대로) |
| `readiness-01-r3/build_candidate_r3.py` | 52,059 | `9c4772be9fdffb5db83fc698a669139acb1085abf0024629506f9257484b8b3a` | R3 승인 후보(real-execution-approval-candidate.r3.json) 생성기 (실제 파일 해시 계산) |
| `readiness-01-r3/candidate_validator.py` | 29,926 | `8fd5ae24c2711b131626ca6f57503adf99dd3b0f6e0ef68990e4b0d22d7b21e4` | 승인 후보·게이트·역할 ID 계약·최종 봉인·R3 최종 증거 검증기 계약 기계 검증기 |
| `readiness-01-r3/e2e_109_collector_spec-r3.md` | 6,960 | `4431406a8a0ca9dd5cf9c50e7df7c53283c961d7fe253257afdc5e70da8c703b` | READY-04/05/06-R3: E2E v0.1.2 109-ID 상세 수집 래퍼 0.4.0-r3 계약 사양 (R3-A/B 절 추가) |
| `readiness-01-r3/e2e_109_collector_wrapper.py` | 123,598 | `2fd29122a40d25eb6588b503318933cf0583bdb82a146aaa2e6c791294239252` | E2E 109-ID 수집 래퍼 0.4.0-r3 (R3-A/B, 123,598B, sha256 2fd29122…) |
| `readiness-01-r3/evidence/e2e-collector-final-receipt.synthetic-normal.json` | 4,063 | `7e1202fbb33f9352f60e15d228816e8455597e2f4d2dd5d47832e497fa10610e` | E2E 합성 정상 실행 최종 봉인 영수증 (process_exit_code 0, final_consistent true) |
| `readiness-01-r3/evidence/e2e-collector-manifest.synthetic-normal.json` | 29,806 | `a91eef9703766cb4362dff5d9f2c8dc2532b90c40a359de25113982e5b6d7356` | E2E 합성 정상 실행 잠정 수집 매니페스트 (PROVISIONAL_COLLECTOR_MANIFEST) |
| `readiness-01-r3/evidence/hash-before-snapshot-r3.json` | 164,754 | `dc41b9c59c0d8498e0c1157102fc6ca5bd54ba1b2c6e0e3edfa9417781b7889a` | 보존 대상(361/26/19/R1/R2) R3 작업 전 SHA-256 스냅샷 |
| `readiness-01-r3/evidence/mailbox-collector-final-receipt.synthetic-normal.json` | 2,978 | `dd18f4e9f90aa78b728cba6900fb389534535589011c4f8809999de5b66b3e93` | Mailbox 합성 정상 실행 최종 봉인 영수증 (process_exit_code 0, final_consistent true) |
| `readiness-01-r3/evidence/mailbox-collector-manifest.synthetic-normal.json` | 35,679 | `3a21544d9ed9393264399b5350789f22dd3c04e30128e8d831e8e2c5b2088903` | Mailbox 합성 정상 실행 잠정 수집 매니페스트 (PROVISIONAL_COLLECTOR_MANIFEST) |
| `readiness-01-r3/evidence/pin-set.synthetic.e2e.normal.json` | 2,836 | `9eab7950d8b565959f2e35ee14e4714a4f612e3dfb6771f5cd2725a7b28bb40a` | E2E 합성 전용 pin-set (실제 제품 경로 아님) |
| `readiness-01-r3/evidence/pin-set.synthetic.mailbox.normal.json` | 2,663 | `30f3366b61c55eae58221d7cd13627f98226eebc56d500b2961d096b018d68bb` | Mailbox 합성 전용 pin-set (실제 제품 경로 아님) |
| `readiness-01-r3/evidence/pre-fix-repro-r1-preserved.json` | 7,393 | `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137` | R1 교정 전 실패 재현 7건 byte 동일 보존 사본 (7,393B, sha256 117e349c…) |
| `readiness-01-r3/evidence/pre-fix-repro-r2-preserved.json` | 7,719 | `7d283c0267e5138a8fcc343d19e2eef3d3d5c0939bf41530256b54c2b34d9901` | R2 교정 전 실패 재현 6건 byte 동일 보존 사본 (7,719B, sha256 7d283c02…) |
| `readiness-01-r3/evidence/synthetic-validation-r3.json` | 2,954 | `c1d7d9c3eb6bc0f75529c8f8a5fade0e18d7bff037c7f6b4789966fe52527219` | 합성 정상 실행 요약 (E2E 109 / Mailbox 130 실제 ID, trace 4단계 17/15/14/6·83건, product_execution_count=0) |
| `readiness-01-r3/final-evidence-acceptance-negative-results.json` | 79,643 | `9d9026d43a1bfaf3a0d5f826d28b3516fafe6b0367d3e47b2bafd65a82e04471` | R3-A 최종 증거 수락 부정·양성 시험 관측 (RR-61~65·72, 6사례, 파일별 재측정 bytes·sha256·match) |
| `readiness-01-r3/fixtures/synth_e2e/e2e_child_runner.py` | 199 | `06ceac1283d113c91ad1256cb083259f8e2f0c944fed8c299850870d5612d25f` | E2E 합성 fixture 중첩 자식 러너 (제품 코드 아님) |
| `readiness-01-r3/fixtures/synth_e2e/e2e_integration_policy.json` | 308 | `b302f10b7c3ef66c1dd7fb4a2bd3e9c45d1fd7333a6074302eeed4869d9c1c18` | E2E 합성 fixture 정책 (temp_area 1필드 치환 대상, 제품 코드 아님) |
| `readiness-01-r3/fixtures/synth_e2e/e2e_integration_tests.py` | 32,886 | `7ac72fb3632c2df2ef80a74362336009c68cac81dc334ccf7a1d8c2f23b33917` | E2E 합성 fixture 테스트 드라이버 (실제 동결 v0.1.2 ID 109개·23그룹 + R3-B fault 11종, 제품 코드 아님) |
| `readiness-01-r3/fixtures/synth_e2e/e2e_integrator.py` | 428 | `3a90316ddb3098ba304aa021e4b84bf976155aafb077235774dcba77867436da` | E2E 합성 fixture integrator 대역 (제품 코드 아님) |
| `readiness-01-r3/fixtures/synth_mailbox/durable_mailbox.py` | 3,650 | `817351389155d1284ccf1dcb787b2e7c75569c929eae1bac970459489d51212a` | Mailbox 합성 fixture 대역 (동결 durable_mailbox v0.13 아님) |
| `readiness-01-r3/fixtures/synth_mailbox/e2e-demo-trace.json` | 279 | `317f1ff02a1117b5438cc8623b56b878a6bb69f75ae73fa1c1b5635a1ba86e1e` | Mailbox 합성 trace (실제 동결 trace 동등 구조: 최상위 12키·4단계 steps 17/15/14/6·counterexamples 83건·summary 6필드, 값은 합성) |
| `readiness-01-r3/fixtures/synth_mailbox/mailbox_tests.py` | 32,442 | `86be2ae359282759a40bf725f8c750c86dbb29b7a615019ee612f9d556d8fbf3` | Mailbox 합성 fixture 테스트 드라이버 (실제 동결 v0.13 ID 130개·18그룹 + R3-C fault 2종, 제품 코드 아님) |
| `readiness-01-r3/hash-verification-r3.json` | 6,325 | `b4d20151999c4862ec839456ddb19477a805f3d61a8c6afa9be9e022a2fe9c8a` | 361/26/19 + R1 36/R2 41 전후 실측 SHA-256 대조 + 파일별 changed/missing/added 진단 (all_identical=true) |
| `readiness-01-r3/hash_verify_r3.py` | 17,170 | `4b972c618d67cb2ee0d453d5b6f591b65584b729008a28ba2e38f74701ea83a3` | 361/26/19 + R1/R2 전후 실측 SHA-256 대조기 R3 (expected/pre/post 분리, diagnose_maps) |
| `readiness-01-r3/mailbox_130_collector_spec-r3.md` | 8,869 | `267b067692f7dc5e07295a10f4d8a23778c39bb637890afea14d16d4c3b805a1` | READY-04/05/06-R3: Durable Mailbox v0.13 130-ID 전용 수집 래퍼 0.3.0-r3 계약 사양 (R3-A/C 절 추가) |
| `readiness-01-r3/mailbox_130_collector_wrapper.py` | 131,959 | `8d3695a24b1051061782d226b86702ea34e315ae481c9aeb583d65bc5eeb4210` | Mailbox 130-ID 전용 수집 래퍼 0.3.0-r3 (R3-A/C, 실제 ID Z-04/SUITE-02, trace 독립 검증, 131,959B, sha256 8d3695a2…) |
| `readiness-01-r3/mailbox_130_expected_ids.json` | 1,640 | `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f` | Mailbox 130 기대 ID 핀 (동결 v0.13 실측, 1,640B, R1·R2 와 byte 동일) |
| `readiness-01-r3/pre-fix-repro-r3.json` | 10,416 | `79bd1367dacc8d50846956e9d69f212efe0796dc262a025e97946f18fbb53e27` | 교정 전 실패 재현 5/5 (PRE-R3-01~05: RDR3-N01/02/03/04, R1 7·R2 6 보존 메타 포함) |
| `readiness-01-r3/product-contract-parity-results.json` | 15,083 | `fada8fe03d25f8a81c6e4619ed06e558b88346b8bedb318d7112f2a44752f31d` | 실제품 계약 동등성 읽기 전용 대조 결과 (ok=true, trace_parity.ok=true, product_executed=false) |
| `readiness-01-r3/product_contract_parity.py` | 17,921 | `d689c8b3e354cdc1bef41cb770a125ffc98000d5713b07317dce2d985c853d3c` | 실제품 계약 동등성 읽기 전용 대조기 (R3-C trace parity 포함) |
| `readiness-01-r3/r3_harness.py` | 11,030 | `1f9858b9b989b3c0d10714616c9198d76b3f690a8bfafe43a55f8d02a8fa5753` | R3 합성 시나리오·pin-set 하네스 (실제품 ID 기대 목록) |
| `readiness-01-r3/ready-01-10-matrix-r3.json` | 9,133 | `d2afc3265df9cf1d3490116e879bd4b5bcded95dae7de2ab551b01aeffcbba4b` | READY-01~10 R3 상태 매트릭스 (R1·R2 상태 + r3_addendum) |
| `readiness-01-r3/ready-03-readonly-protection-r3.md` | 5,457 | `210e7721ba4b40780b106e9ef60fa1467f234b229ae31b17a50e7d967a91658b` | READY-03-R3: 동결 원본 보호·G1 판정 기준 (R2 본문 + R3 부록) |
| `readiness-01-r3/ready-04-dedicated-paths-r3.md` | 7,756 | `b681eddb7ba6859b87151b55fc6f33e760b6fa264dc4679d495f10d4d8a34d94` | READY-04-R3: 전용 경로·최종 봉인 영수증·디렉터리 허용 목록 (R2 본문 + R3 부록) |
| `readiness-01-r3/ready-06-readback-preservation-r3.md` | 6,077 | `5e5c4080a95b1322c730fb08df0082a3032928bf4cd582e6bbbae0c57c0c5b6e` | READY-06-R3: readback 보존 계약·구조 오류 증거·최종 증거 재측정 (R2 본문 + R3 부록) |
| `readiness-01-r3/ready-09-gate-phasing-r3.md` | 5,778 | `307b25a2fed5b5d21bdb090d3c20eee78bc3c9221a9ff4471e737df68c035bf7` | READY-09-R3: 게이트 단계 분리·승인 후보 계약 유지 (R2 본문 + R3 부록) |
| `readiness-01-r3/real-execution-approval-candidate.r3.json` | 76,145 | `8c30749d5b1dd979c6ae9205b3f159eddbc82f4f45ad7652ed29a7a7568b8ed2` | R3 승인 후보 재생성 (미발급, NOT_READY/BLOCKED, 76,145B, sha256 8c30749d…, 래퍼 R3 실측 핀 결합) |
| `readiness-01-r3/rr-01-72-results.json` | 157,909 | `cd09da0b7ada308305b4b74e60265cbe635065910dafb88275b4c758e853079d` | RR-01~72 검증 결과 (72/72 PASS, 0 FAIL, RR-01~60 유지 + RR-61~72 신규, product_execution_count=0) |
| `readiness-01-r3/rr-traceability.json` | 22,089 | `1966ba6d1c3a4b892730eeb52f996fccd072915846d8853c7573ad14c9582218` | RR↔요구사항·결함·테스트 함수·R3 묶음·EX-C 추적표 (72행) |
| `readiness-01-r3/run_pre_fix_repro.py` | 22,893 | `f5cf5dfb407afec7ed6084699249226bc55af6a0f33bd298dc13ae613f375319` | 교정 전 실패 재현기 (pre-fix-repro-r3.json 생성, R1·R2 보존 사본 포함) |
| `readiness-01-r3/run_rr_tests.py` | 139,608 | `856ccab41993d9a2659577f0dfd0d1cc054fb2d46b9b3a1914e74de725e8381c` | RR-01~72 필수 합성·정적 검증 매트릭스 실행기 |

### 1.3 먼저 읽을 순서 (권장)

1. `readiness-01-r3/00-READINESS-01-R3-REPORT.md` — R3 제한 교정 보고서 (R3-A~D 요약·RDR3-N01~N05 및 잔여 PARTIAL 해소표·교정 전 재현 5/5·RR-01~72 72/72·실제품 계약 동등성·무변경 실측·미확인·claim boundary; 이 요청서 §5에 원문 그대로 수록)
2. `readiness-01-r3/rr-01-72-results.json` · `readiness-01-r3/rr-traceability.json` · `readiness-01-r3/pre-fix-repro-r3.json` · `readiness-01-r3/final-evidence-acceptance-negative-results.json` — RR-01~72 결과·추적표·교정 전 실패 재현 5건(+ R1 7·R2 6 보존 메타)·최종 증거 수락 부정·양성 시험 관측(RR-61~65, 72)
3. `readiness-01-r3/e2e_109_collector_wrapper.py` · `readiness-01-r3/e2e_109_collector_spec-r3.md` — E2E 109-ID 래퍼 `0.4.0-r3` (R3-A/B)
4. `readiness-01-r3/mailbox_130_collector_wrapper.py` · `readiness-01-r3/mailbox_130_collector_spec-r3.md` · `readiness-01-r3/mailbox_130_expected_ids.json` — Mailbox 130-ID 래퍼 `0.3.0-r3` (R3-A/C)
5. `readiness-01-r3/product-contract-parity-results.json` · `readiness-01-r3/product_contract_parity.py` — 실제품 계약 동등성 읽기 전용 대조 (R3-C trace parity 포함)
6. `readiness-01-r3/hash-verification-r3.json` · `readiness-01-r3/hash_verify_r3.py` — 361/26/19 + R1 36/R2 41 전후 실측 SHA-256 대조·파일별 changed/missing/added 진단 (R3-D)
7. `readiness-01-r3/real-execution-approval-candidate.r3.json` · `readiness-01-r3/candidate_validator.py` · `readiness-01-r3/ready-01-10-matrix-r3.json` — 승인 후보 R3·검증기·READY 매트릭스 (R3-D)
8. `readiness-01-r3/ready-03-readonly-protection-r3.md` · `ready-04-dedicated-paths-r3.md` · `ready-06-readback-preservation-r3.md` · `ready-09-gate-phasing-r3.md` — READY 문서 R3 교정본
9. `readiness-01-r3/evidence/` · `readiness-01-r3/fixtures/` — 합성 정상 실행 매니페스트·최종 봉인 영수증·pin-set·합성 fixture 소스 (제품 코드 아님)

> 참고: R3 가 수정하지 않은 기존 산출물 — READINESS-01 원본 19파일은 `iaas-readiness-pilot-006/readiness/`(`571b5a50…`)에, READINESS-01-R1 36파일은 `iaas-readiness-r1-pilot-007/readiness-01-r1/`(`a68621f7…`)에, READINESS-01-R2 41파일은 `iaas-readiness-r2-pilot-008/readiness-01-r2/`(`c10474c1…`)에 그대로 보존되어 있습니다. R3 폴더에는 R3 산출물 43파일만 있습니다. 361 기준선 원본 파일·이전 의존성 26파일 원본은 공개 게시하지 않았습니다(해시 증명·인벤토리 JSON만 제출).

## 2. 재검토 체크리스트 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3`)

아래 각 결함에 대해 **R3 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Round 3 신규 결함 5건 해소 확인 (`RDR3-N01`~`N05`)

| ID | 심각도 | Round 3 판정(요지) | R3 교정 위치 | 확인 포인트 (RR) |
|---|---|---|---|---|
| **RDR3-N01** | High / P0 | 두 최종 증거 검증기는 추가 출력과 conflict 를 검사하지만 필수 원시 증거 파일 누락 및 봉인 후 동일 파일명 내용 변경을 재측정하지 않음. `results_dir` 생략·부재 시 검증 불충분 | R3-A · 래퍼 2종 **`0.4.0-r3`/`0.3.0-r3`** `verify_final_evidence()` | `results_dir` 필수화(`RESULTS_DIR_REQUIRED`, 부재 `RESULTS_DIR_MISSING`, 파일 `RESULTS_DIR_NOT_DIRECTORY`, 심볼릭 `RESULTS_DIR_SYMLINK_REJECTED`) + 승인 디렉터리 경계(E2E `manifest.paths.out_dir`, Mailbox `paths.results_file`/`trace_file` 부모 == `results_dir`) + 필수 원시 파일 전건 실재·일반 파일(심볼릭 거부) + 봉인 `manifest.outputs` 대비 현재 디스크 파일별 바이트 수·SHA-256 직접 재측정(`REQUIRED_OUTPUT_MISSING:*`/`REQUIRED_OUTPUT_BYTES_MISMATCH:*`/`REQUIRED_OUTPUT_SHA256_MISMATCH:*` — 동일 크기 내용 변경 검출) (RR-61~64, 72) |
| **RDR3-N02** | High / P1 | E2E 자료형 검증이 `resources` 상위 객체만 확인하는 동안 후속 처리에서 `approved_output_unique_paths`·`unexpected_external_writes` 에 `set/sorted/list` 를 적용 → null·잘못된 하위 자료형에서 실패 증거 보존 경로 미도달 | R3-B · E2E 래퍼 `0.4.0-r3` `validate_result_structure()` | `resources.parent_audit_*` 내부 `approved_output_unique_paths`·`deliverables_unique_paths`(문자열 목록), `unexpected_external_writes`·`external_writes`·`approved_output_writes`(객체 목록), 정수/bool 필드, `child_external_write_violations` 를 `set/sorted/list` 전에 검증(null·객체·혼합 자료형 → `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존·영수증, `AUDIT_STRING_LIST_FIELD_NOT_LIST` 등). `main()` 감사 추출도 타입 안전 헬퍼로 차단 (RR-66, 67 · RR-53~55 유지) |
| **RDR3-N03** | High / P1 | E2E 수집기가 원시 문서 `exit_code`·`integrity.ok` 를 기록하지만 외부 관측 종료코드 직접 일치 및 재계산 integrity 와 원시 integrity 동등성을 최종 조건에 결합하지 않음 | R3-B · E2E 래퍼 `0.4.0-r3` | 원시 문서 `exit_code == 외부 관측 rc`, `exit_code == 요약/integrity 기대값`, `integrity.ok is True`, 원시 `integrity` == 독립 재계산 `integrity`(8필드 의미 동등성)을 `manifest_ok` 조건에 직접 결합(`doc_exit_code_matches_original_rc`·`doc_exit_code_consistent_with_summary_integrity`·`doc_integrity_ok_is_true`·`doc_integrity_matches_recomputed`) (RR-68, 69 · RR-13~20 유지) |
| **RDR3-N04** | High / P1 | Mailbox 합성 trace 가 실제 제품의 4단계별 객체·`counterexamples.entries` 를 축약 `steps` 로 대체하고 Z-04 상세 개수를 별도 고정. 수집기 또한 최종 trace 내용·Z-04 필드를 독립 대조하지 않음 | R3-C · `fixtures/synth_mailbox/` · Mailbox 래퍼 `0.3.0-r3` · `product_contract_parity.py` | 합성 trace 를 실제 동결 Mailbox v0.13 trace 와 동등 구조로 보강(최상위 12키, 4단계 `steps` 객체 배열 17/15/14/6, `counterexamples.entries` 83건 = 실제 ID 목록·순서, summary 6필드). Z-04 detail 단계·반례 수를 생성 배열 길이에서 계산. `validate_trace_document()` + `check_trace_z04_consistency()` 가 최종 trace 파일 자체의 스키마·단계 구조·83건·summary 를 독립 검증하고 Z-04 상세와 대조(`trace_schema_valid`·`trace_z04_detail_consistent_with_trace`). `product_contract_parity.py` 가 실제 동결 trace(읽기 전용) ↔ 합성 trace 구조·ID·counterexamples·summary 대조 (RR-70, 71 · RR-45~49 유지) |
| **RDR3-N05** | Medium / P1 | 최종 검증기에서 잘린 manifest 파싱 예외가 명시적 거부로 변환되지 않고, receipt·manifest 종료코드 정확 정수 자료형 검사 부족. `record_type`·`record_role`·중복 성공 필드 일관성 직접 검증 필요 | R3-A · 래퍼 2종 `0.4.0-r3`/`0.3.0-r3` | 잘린/비객체 manifest 예외를 `MANIFEST_UNREADABLE:<Type>`/`MANIFEST_NOT_OBJECT` 명시 거부로 변환. 종료코드 **정확 정수형 검사(`type(x) is int`, bool·float 제외)**. `record_type`·`record_role`(manifest `PROVISIONAL_COLLECTOR_MANIFEST`, receipt `FINAL_SEAL_RECEIPT`)·schema 및 top-level↔outcome `manifest_ok` 중복 성공 필드 일관성 직접 검증. manifest 기록 후 receipt 작성 전 출력 재측정(`FAIL_OUTPUT_CHANGED_AFTER_MANIFEST`) (RR-65, 61) |

### 2.2 Round 3 잔여 PARTIAL 6건 해소 확인

| ID | Round 3 판정 | R3 교정 위치 | 확인 포인트 |
|---|---|---|---|
| **RDR2-N03** | PARTIAL — 주요 구조 오류 보존은 개선, E2E 중첩 감사 경로 배열·예상 밖 쓰기 목록 자료형 공백 잔존 | R3-B · E2E 래퍼 | `resources.parent_audit_*` 내부 배열·객체 목록·정수/bool 필드 선검증 → `FAIL_STRUCTURE_ERROR`·원본 보존·영수증 (RR-66, 67) |
| **RDR2-N05** | PARTIAL — 잠정 manifest·최종 receipt 분리·추가 출력 거부 교정, 최종 수락 시 필수 원시 출력 누락·바이트·내용 변경 검출 공백 잔존 | R3-A · 래퍼 2종 | `verify_final_evidence()` 현재 디스크 파일별 바이트·SHA-256 재측정 + 필수 파일 누락 거부 + `results_dir` 필수·경계 (RR-61~64, 72) |
| **RDR2-N07** | PARTIAL — ID·그룹·핵심 행 대조 개선, Mailbox trace 스키마 차이·최종 내용 결합 미흡 | R3-C · fixture·래퍼·parity | 실제 trace 구조 기반 합성 trace(4단계 17/15/14/6·83건·summary) + 최종 trace 독립 검증·Z-04 결합 + parity trace 대조 (RR-70, 71 · RR-49 유지) |
| **RDR1-N06** | PARTIAL — 다수 조건 결합, E2E 원시 문서 종료·무결성 모순 잔존 | R3-B · E2E 래퍼 | 원시 `exit_code`·`integrity` 자기모순 직접 결합(`doc_exit_code_matches_original_rc`·`doc_integrity_matches_recomputed` 등) (RR-68, 69) |
| **RDR1-N07** | PARTIAL — PRE 핀·주요 오류 보존 개선, 중첩 자료형 및 최종 검증기 예외 잔존 | R3-B · R3-A | 중첩 감사 자료형 선검증 + 최종 검증기 잘린 manifest·비객체 manifest 예외 명시 거부 (RR-65~67) |
| **RDR1-N10** | PARTIAL — 실제 핵심 ID·재진입·신규 trace 개선, 최종 trace 문서 구조·내용 결합 잔존 | R3-C · Mailbox 래퍼·fixture | 최종 trace 문서 실제 구조·단계 수·83건·summary·Z-04 상세 독립 대조 (RR-70, 71) |

- Round 3 에서 `CLOSED` 로 판정된 7건(`RDR2-N01`·`N02`·`N04`·`N06`·`RDR1-N04`·`N05`·`RDR1-OBS-07`)은 R3 에서 변경·퇴행이 없어야 합니다(회귀 확인 RR-01~60 유지).
- **잔여 미확정(이번 R3 범위 밖, 기존 상태 유지)**: `RDR1-OBS-02`·`OBS-06`·`OBS-08` — R3 에서 해소된 것으로 주장하지 않습니다.

### 2.3 Astra Round 3 추가 자료 요청(`RDR3-M01`~`M03`) 대응

| 요청 | Round 3 요청 요지 | R3 제출 대응 |
|---|---|---|
| `RDR3-M01` | 정상 합성 증거 복제본의 필수 파일 누락·동일 크기 내용 변경·결과 디렉터리 부재·비정상 최종 문서 수락 거부와 파일별 재측정 증거(`e2e_109_collector_wrapper.py`·`mailbox_130_collector_wrapper.py`·`final-evidence-acceptance-negative-results.json`) | R3-A 래퍼 2종 `0.4.0-r3`/`0.3.0-r3`, `final-evidence-acceptance-negative-results.json`(RR-61~65·72, 6사례 전건 `status=PASS`, `summary.all_pass=true`; 파일별 `recorded_bytes`·`recorded_sha256`·`measured_bytes`·`measured_sha256`·`measured_kind`·`bytes_match`·`sha256_match`) |
| `RDR3-M02` | E2E 중첩 감사 자료형·exit_code/integrity 모순 검증, Mailbox 실제 trace 주요 객체·배열 구조 및 Z-04 상세 동등성 대조(`fixtures/synth_e2e/`·`fixtures/synth_mailbox/`·`product_contract_parity.py`·`product-contract-parity-results.json`) | R3-B/C fixture·parity: `fixtures/synth_e2e/` 중첩 감사 fault 11종, `fixtures/synth_mailbox/` 실제 trace 구조 4단계·83건 합성 trace(+ R3-C fault 2종), `product-contract-parity-results.json`(`ok=true`, `trace_parity.ok=true`, `product_executed=false`) |
| `RDR3-M03` | 기존 60개 회귀 유지·신규 12개 시험 묶음·교정 전 반례·신규 핀·후보 일치·보존 무변경 일괄 검토(`rr-01-72-results.json`·`rr-traceability.json`·`pre-fix-repro-r3.json`·`real-execution-approval-candidate.r3.json`·`hash-verification-r3.json`·`SHA256SUMS.txt`) | R3-D: RR-01~72 **72/72 PASS**, `pre-fix-repro-r3.json` 5/5, `real-execution-approval-candidate.r3.json`(래퍼 실제 SHA·바이트 핀), `hash-verification-r3.json`(361/26/19/R1 36/R2 41 `all_identical=true`), `SHA256SUMS.txt` 42/42 OK(+ 상위 45/45 OK) |

### 2.4 핵심 검토 항목 6가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **6개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `final_evidence_acceptance_review` | R3-A · 최종 증거 수락 검증기 (`RDR3-N01`, `RDR3-N05`, `RDR2-N05`) | 두 래퍼 `verify_final_evidence()`: `results_dir` 필수·부재·파일·심볼릭 거부, 승인 디렉터리 경계, 필수 원시 파일 실재(일반 파일), 봉인 `manifest.outputs` 대비 현재 디스크 바이트·SHA-256 재측정(동일 크기 변경 검출), 잘린/비객체 manifest 예외 변환, 정확 정수 종료코드, `record_type`/`record_role`·중복 성공 필드 일관성, manifest 후 출력 변경 검출 |
| `e2e_structure_and_document_consistency_review` | R3-B · E2E 중첩 구조·원시 문서 일관성 (`RDR3-N02`, `RDR3-N03`, `RDR2-N03`, `RDR1-N06`, `RDR1-N07`) | `resources.parent_audit_*` 내부 자료형 선검증 → `FAIL_STRUCTURE_ERROR` 보존, 원시 `exit_code == rc`·`exit_code == 기대값`·`integrity.ok is True`·원시↔재계산 integrity 8필드 동등성의 `manifest_ok` 결합, 구조 오류에도 예외 없이 실패 매니페스트·원본 보존·재실행 금지 |
| `mailbox_trace_parity_review` | R3-C · Mailbox trace 구조·내용 동등성 (`RDR3-N04`, `RDR2-N07`, `RDR1-N10`) | 합성 trace 실제 구조(최상위 12키·4단계 17/15/14/6·step 키 5종·counterexamples 83건 ID/순서·summary 6필드), Z-04 detail 생성 길이 기반, `validate_trace_document()`·`check_trace_z04_consistency()` 최종 trace 독립 검증, `product_contract_parity.py` 동결 trace 읽기 전용 대조, 동결 원본·trace 전후 SHA 무변경 |
| `rr_01_72_and_pre_fix_repro_review` | R3-D · RR-01~72·교정 전 재현·최종 증거 수락 시험 | RR-01~72 72/72 PASS(RR-01~60 유지 + RR-61~72 12묶음), `rr-traceability.json`, `pre-fix-repro-r3.json` 5/5(교정 전 재현·교정 후 해소) + R1 7·R2 6 보존, `final-evidence-acceptance-negative-results.json`(RR-61~65·72), `product_execution_count=0` |
| `preservation_and_boundaries_review` | R3-D · 보존·경계 (`EX-C08`, `EX-C10`) | `hash-verification-r3.json`: 361(361파일/19,449,397B)·26(26파일/1,822,768B)·19(19파일/369,197B)·R1 36(SHA256SUMS 35/35)·R2 41(SHA256SUMS 40/40) 전건 `identical=true` changed/missing/added 0; `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 추가 비용 `$0`, 승인 발급 0 |
| `candidate_and_gates_review` | R3-D · 승인 후보 R3·게이트 (`EX-C09`) | `real-execution-approval-candidate.r3.json` 래퍼 실측 SHA·바이트 핀(R3 래퍼 2종 결합), `candidate_validator.py` 전 항목 PASS(게이트 배열 완전성·순환 0·자동 승격 차단·OS 비동등·미발급 실행 거부·`wrapper_pins_match_actual_files`·`candidate_contracts_consistent`·`final_evidence_verifier_v3_contract_consistent`), `approval_issued=false`, `NOT_READY/BLOCKED`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, open items 27(dispatch-blocking 16 / final-only 11 / POST·IN 0), `supersedes` R2 후보 원문 보존 |

### 2.5 RR-01~72 검증 매트릭스 확인 포인트

- `rr-01-72-results.json`: **총 72 / PASS 72 / FAIL 0**, `product_execution_count=0`, `candidate_sha256`·`wrapper_sha256` 2종 핀 일치(R3 래퍼 2종), 실행 시각 `2026-12-29T10:54:25Z`.
- RR-01~60 은 R2 시험을 그대로 유지(동일 시험 함수, R3 래퍼·fixture 로 재실행)하고 **RR-61~72 12개 묶음**을 신규 추가했습니다(Astra Round 3 §10.2 제안 대응: 최종 수락 거부 RR-61~64 / 비정상 최종 문서 RR-65 / E2E 중첩·쓰기 자료형 RR-66~67 / E2E 원시 문서 자기모순 RR-68~69 / Mailbox trace 구조·모순 RR-70~71 / 통합 양성 RR-72).
- `rr-traceability.json`: RR 72건 각각의 요구사항·테스트 함수(`run_rr_tests.py::rrNN`)·관련 결함(`RDR3-Nxx`/`RDR2-Nxx`/`RDR1-Nxx`)·R3 묶음·EX-C 매핑.
- `pre-fix-repro-r3.json`: 교정 전 실패 재현 **5/5**(`PRE-R3-01`~`05`, 전건 `reproduced=true`·`fixed_in_r3=true`) + 기존 R1 7건(`evidence/pre-fix-repro-r1-preserved.json`, 7,393B, sha256 `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137`)·R2 6건(`evidence/pre-fix-repro-r2-preserved.json`, 7,719B, sha256 `7d283c0267e5138a8fcc343d19e2eef3d3d5c0939bf41530256b54c2b34d9901`) byte 동일 별도 보존.
- `final-evidence-acceptance-negative-results.json`: RR-61~65 + RR-72 관측 전건 수록(6사례, `summary.all_pass=true`). 모든 부정 사례는 독립 실행한 정상 합성 시나리오의 봉인 직후 변형이며(동결 제품·361/26/19/R1/R2 무변경), 양성 기준선(RR-72)은 E2E 4파일·Mailbox 2파일 독립 재측정 후 `accepted=true`.
- `evidence/synthetic-validation-r3.json`: E2E 109-ID fixture·Mailbox 130-ID fixture 정상 실행 결과(합성 전용, 제품 실행 0) 및 수집 매니페스트 2종·최종 봉인 영수증 2종·합성 pin-set 2종·사전 해시 스냅샷.
- 검증은 **합성 fixture + 정적 검증만**입니다. 실제 제품 663건(runtime 296 · adapter 128 · mailbox 130 · e2e 109)은 실행하지 않았습니다.

### 2.6 경계·미확인·정직 표기 확인

- `approval_issued: false` / `NOT_READY` / `BLOCKED` — 어떤 R3 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED**, `TR-GATE-01~05` = **0/5 UNCONFIRMED**, 실제 제품 `663건` = **`NOT_RUN`(0회)** — 이 상태값이 R3 에서 자동 승격되지 않았는지 확인해 주세요.
- `L0+L1+L2` 를 `L3` 와 동등 인정하지 않았는지, `os_readonly_enforcement` 가 `UNCONFIRMED` 로 유지되는지 확인해 주세요.
- `d03_isolated: true`, `/workspace/dart` 무변경, 추가 비용 `$0`, 외부 발송·AI 호출 0건.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R3 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위(R3-A~R3-D)**: R3-A 두 수집기의 최종 원시 증거 수락 계약 통합(`RDR3-N01`·`N05`·`RDR2-N05`) / R3-B E2E 중첩 구조 오류·원시 문서 자기모순 검증(`RDR3-N02`·`N03`·`RDR2-N03`·`RDR1-N06`·`N07`) / R3-C Mailbox trace 실제품 구조·내용 대조(`RDR3-N04`·`RDR2-N07`·`RDR1-N10`) / R3-D RR-01~72·교정 전 반례·후보 R3 재생성.
- **검증 결과**: RR-01~72 **72/72 PASS · 0 FAIL** (`rr-01-72-results.json`, `rr-traceability.json`), 교정 전 실패 재현 **5/5** (`pre-fix-repro-r3.json`), **`product_execution_count = 0`**.
- **신규 래퍼 2종**:
  - `e2e_109_collector_wrapper.py` **`0.4.0-r3`** — 123,598B, SHA-256 `2fd29122a40d25eb6588b503318933cf0583bdb82a146aaa2e6c791294239252` (R3-A/B)
  - `mailbox_130_collector_wrapper.py` **`0.3.0-r3`** — 131,959B, SHA-256 `8d3695a24b1051061782d226b86702ea34e315ae481c9aeb583d65bc5eeb4210` (R3-A/C)
  - R2 래퍼(보존·무수정): E2E `0.3.0-r2` `a2604f7b858d22c6b445b3e82c1b31ea60504b903f73e98f1cda8914d697419c` 101,483B · Mailbox `0.2.0-r2` `21852f2fe24fcab431d14aa674f30919298c3b6d21e1e8fe546e6df1556749fe` 102,505B
  - R1 래퍼(보존·무수정): E2E `0.2.0-r1` `ea6acbe093f0…d5d9f` 75,370B · Mailbox `0.1.0-r1` `5a025a645606…6d07` 68,820B
- **실제품 계약 동등성 대조** (`product-contract-parity-results.json`, 15,083B, sha256 `fada8fe03d25f8a81c6e4619ed06e558b88346b8bedb318d7112f2a44752f31d`): `ok=true` · mailbox `ok=true` · e2e `ok=true` · `read_only_static_check=true` · `product_executed=false`. Mailbox 동결 v0.13 130행·고유 130·18그룹(`Z-04` 1건·`SUITE-02` 1건); E2E 동결 v0.1.2 109행·고유 109·23그룹(`SUITE-02-FAILURE-INJECTION-EXIT-NONZERO` 1건); `trace_parity.ok=true` — trace_version `IAAS-MB-OFFLINE-E2E-TRACE-4`·최상위 12키·4단계 `{steps,result}` step 키 5종·단계 수 17/15/14/6·counterexamples entries 83건(실제 ID 목록·순서 동일)·공통 6키·summary 6필드 동일, `validate_trace_document`·`check_trace_z04_consistency` 실제 trace·합성 trace 통과, 동결 결과·trace 전후 SHA 무변경.
- **보존 대상 무변경 전후 SHA-256** (`hash-verification-r3.json`, 6,325B, sha256 `b4d20151999c4862ec839456ddb19477a805f3d61a8c6afa9be9e022a2fe9c8a`, `all_identical=true`):
  - 361 보존 후보: 361파일 / 19,449,397B, aggregate `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3`, changed/missing/added `0/0/0`
  - 26 이전 의존성: 26파일 / 1,822,768B, aggregate `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319`, changed/missing/added `0/0/0`
  - 기존 READINESS-01 19파일: 19파일 / 369,197B, aggregate `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca`, changed/missing/added `0/0/0`
  - 기존 READINESS-01-R1 36파일: 36파일 / 760,757B, aggregate `3effd1e7e84c5d206eaeb687ee8a3ee65ef92869b12bdeceabcb89cf66cd845d`, `sha256sum -c` **35/35 OK**, `SHA256SUMS.txt` 자체 sha256 `91054462c10bfc5b99982c56d0fb99c784b87fefc382f3ea2cba53b30513dccb` — 무수정
  - 기존 READINESS-01-R2 41파일: 41파일 / 956,373B, aggregate `e5d7169ebfc5a1df482e587e3ad3921bd4dc301c76f9cb3d9743952b5353c7ef`, `sha256sum -c` **40/40 OK**, `SHA256SUMS.txt` 자체 sha256 `6e6416029337f9b3040ec94465162fd2412399da537aa84cfe9ad757ec1ace50` — 무수정
  - 관측 범위: 361·26 = 기대 목록 파일 실측 비교(디렉터리 added 미관측 명시), 19·R1·R2 = 디렉터리 전체 열거(added 관측 포함) + R1/R2 는 `SHA256SUMS.txt` 전수 대조.
- **합성 정상 실행** (`evidence/synthetic-validation-r3.json`, 합성 fixture 전용):
  - E2E 109-ID: `manifest_ok=true`, collector `PASS`, 원본 rc 0, collected 109, 중첩 자식 rc `[1]`, `core_detail_semantics_ok=true`, 승인 출력 감사 approved 4, 최종 봉인 영수증 존재(`process_exit_code 0`, `final_consistent true`)
  - Mailbox 130-ID: `manifest_ok=true`, collector `PASS`, 원본 rc 0, collected 130, 중첩 자식 rc `[1]`, `trace_z04_row_pass=true`, `trace_schema_valid=true`, `trace_z04_consistency_ok=true`, `trace_section_steps={normal_session:17, crash_and_resume:15, stale_fencing:14, recovery_crash_resume:6}`, `trace_counterexamples_total=83`, `core_detail_semantics_ok=true`, `fixture_ids_are_real_product_ids=true`, `frozen_trace_unchanged=true`, 최종 봉인 영수증 존재
- **최종 증거 수락 부정·양성 시험** (`final-evidence-acceptance-negative-results.json`, 79,643B, sha256 `9d9026d43a1bfaf3a0d5f826d28b3516fafe6b0367d3e47b2bafd65a82e04471`): RR-61~65·72 6사례 전건 `status=PASS`, `summary.all_pass=true` — 필수 결과 파일 누락·보조 출력 누락·동일 크기 내용 변경(`bytes_match=true`, `sha256_match=false`)·`results_dir` 부재/다른 후보·잘린 manifest/비객체 manifest/종료코드 자료형/record 계약 불일치(각 7사례)·통합 양성(`accepted=true`).
- **Mailbox 130 기대 ID 핀**: `mailbox_130_expected_ids.json` 130 IDs / 1,640B, SHA-256 `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f` (R1·R2 와 byte 동일).
- **승인 후보 R3** (`real-execution-approval-candidate.r3.json`): 76,145B, SHA-256 `8c30749d5b1dd979c6ae9205b3f159eddbc82f4f45ad7652ed29a7a7568b8ed2`. `approval_unit_proposed=IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1`, `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `approval_authority=HK_SOLE_APPROVER`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `execution_metrics.real_execution_count=0`, `independent_execution=NOT_RUN`, `auto_promotion_allowed=false`, `d03_isolated=true`. `wrapper_pins` 가 R3 래퍼 2종의 실제 SHA·바이트와 결합(E2E 0.4.0-r3 123,598B, Mailbox 0.3.0-r3 131,959B). `supersedes`: `real-execution-approval-candidate.r2.json`(72,085B, `c7ef18f4…`, 원문 무수정 보존). `candidate_validator.py` 전 항목 PASS(게이트 배열 완전성·순환 0·미확인 자동 승격 차단·OS 비동등·미발급 실행 거부·템플릿 분리·`wrapper_pins_match_actual_files=true`·`candidate_contracts_consistent=true`·`required_role_id_contract_consistent=true`·`final_seal_receipt_contract_declared=true`·`final_evidence_verifier_v3_contract_consistent=true`). open items **27개**(dispatch-blocking 16 / final-acceptance-only 11 / POST·IN blocking dispatch 0), hk 결정 요청 7건, 템플릿 `approved_by=null`·`required_approver="HK"`·`ledger_consumable=false`, `mailbox`/`e2e` target `result_capture` 에 `final_evidence_verifier_contract`(`verifier_version=r3`, `results_dir_required=true`, `reverify_current_disk_bytes_and_sha256=true`, `exact_integer_exit_code_type=true`, Mailbox trace 계약 17/15/14/6·83) 추가.
- **READY-01~10 R3 상태 매트릭스** (`ready-01-10-matrix-r3.json`, 9,133B, sha256 `d2afc3265df9cf1d3490116e879bd4b5bcded95dae7de2ab551b01aeffcbba4b`): R1·R2 상태 유지 + R3 부록(게이트·승인 상태 자체는 0/5 UNCONFIRMED · NOT_READY/BLOCKED · approval_issued=false 유지).
- **경계**: `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`, `/tmp` 항목 0 유지(R3 작업 동안).

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued` 는 항상 `false` 입니다. `00-CASE-MANIFEST.json` 의 `approval_issued` 도 `false` 이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건 실행 0회**: R3 의 모든 실행 검증은 **합성 fixture**(제품 코드 아님: `fixtures/synth_e2e/`·`fixtures/synth_mailbox/`)와 정적 검증입니다. 실제 E2E 109·Mailbox 130·Adapter 128·Runtime 296 결과는 `NOT_RUN`입니다.
- **게이트 상태 유지**: `ELR1-F07-G1~G5` = 0/5 UNCONFIRMED, `TR-GATE-01~05` = 0/5 UNCONFIRMED. PRE_EXEC 승인·실측·CONTROLLED RUN 전에는 어떤 게이트도 승격되지 않습니다.
- **OS 수준 읽기 전용 강제(L3) 미실측**: 이 컨테이너는 `unshare -m` EPERM·`max_user_namespaces=0`·`CapEff=0` 으로 L3 불가이며, 실행자 호스트 PRE_EXEC 실측 전까지 `os_readonly_enforcement.status = UNCONFIRMED` 입니다. `L0+L1+L2` 는 defense-in-depth 이며 L3 와 자동 동등 인정하지 않습니다. 실행 중 일시 쓰기(transient writes)도 관측 수단이 없어 `UNCONFIRMED` 로 표기합니다.
- **내용 스냅샷 관측 범위**: 실제 이전 트랙 영역(`old_track_temp_root`)은 승인 관측 범위 밖이므로 내용 스냅샷을 수행하지 않고 UNCONFIRMED 로 둡니다. 내용 해시 대조에 의한 내용 변경 검출은 합성 시나리오의 승인 temp 영역에서만 시연합니다(RR-56). 실제 이전 영역의 내용 변경을 입증했다는 뜻이 아닙니다.
- **Mailbox 합성 trace 는 구조 동등**입니다 — 4단계 step action 이름·길이·counterexamples ID/구조·summary 는 실제 동결 trace 와 동일하되, 각 step 의 input/observed 값·entry detail 은 합성 fixture 값입니다(실제 제품 동작 재현이 아님).
- **E2E fixture 상세값**은 실제 ID 행에 합성 값·상세를 붙인 구조/계약 동등성 검증이며 실제 E2E v0.1.2 시나리오 동작을 재현하지 않습니다.
- **보존 검증 361·26 의 added 범위**: 기대 목록 밖 디렉터리는 무단 스캔하지 않으므로 added 는 미관측입니다(`added_detection_scope="NOT_OBSERVED_TARGET_LIST_SCOPE_ONLY"`). 19·R1·R2 집합만 디렉터리 전체 열거 범위입니다.
- **교정 전 재현 5건과 RR 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아닙니다.
- **원본 19·R1 36·R2 41 참조**: R3 가 수정하지 않은 기존 READINESS-01 원본 19파일은 `iaas-readiness-pilot-006/readiness/`(`571b5a50…`)에, R1 36파일은 `iaas-readiness-r1-pilot-007/readiness-01-r1/`(`a68621f7…`)에, R2 41파일은 `iaas-readiness-r2-pilot-008/readiness-01-r2/`(`c10474c1…`)에 그대로 있습니다. 361 기준선 파일·이전 의존성 26파일 원본은 공개 게시하지 않았습니다(해시 증명·인벤토리 JSON만 제출). 필요 시 `additional_material_requests` 로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL 로 읽지 못하면 HK 가 게시본 46파일 전체를 담은 **단일 원문 번들**(`all46.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`readiness-01-r3/00-READINESS-01-R3-REPORT.md` 바이트 그대로)

# 00 — IAAS INDEPENDENT EXECUTION READINESS-01-R3 제한 교정 보고서

| 구분 | 내용 |
|---|---|
| 승인 단위 | `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3` (`R3-A~R3-D`, `RR-01~72`) |
| 기준 판정 | Astra `IAAS-READINESS-R2-PILOT-008` Round 3 본 판정 `FAIL — LIMITED REMEDIATION REQUIRED` (Handover v13.4, `iaas-interop/inbox/IAAS-READINESS-R2-PILOT-008-R3/reply-raw.txt`, 88,991B, sha256 `43428c06f4c1d7eba23d3c70d9df4d2050bb94f0955adc489832b8b879a0ad21`) |
| 산출 시각 | 2026-12-29 (KST) |
| 산출물 디렉터리 | `/workspace/downloads/iaas-independent-execution-readiness-01-r3/` |
| 상태 | **R3 초안 완료 · 미승인 · 실제 제품 663건 실행 0** (`product_execution_count = 0`) |
| 게이트 | `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED 유지** · `TR-GATE-01~05` = **0/5 UNCONFIRMED 유지** · `approval_issued = false`, `NOT_READY / BLOCKED` |
| 경계 | D-03 완전 분리(IAAS 전용). 보존 361·Legacy 26·기존 READINESS-01 19·R1 36·**R2 41파일** 전건 무수정(전후 SHA 실측). 동결 제품(ENV-V·Runtime v0.28.4·Adapter v0.1.1·Mailbox v0.13·E2E v0.1.2·Track B/C-R1·CB-FINAL v1.3.1) 무수정. `/workspace/dart` HEAD 무변경. 추가 비용 $0. GitHub push 0. |

## 1. 한눈 요약 (R3-A ~ R3-D)

| 묶음 | 대상 결함 | 결과 |
|---|---|---|
| R3-A | `RDR3-N01` High, `RDR3-N05` Med, `RDR2-N05` PARTIAL | 두 래퍼 `verify_final_evidence()` 통합 강화. **`results_dir` 필수화**(생략 `RESULTS_DIR_REQUIRED`, 부재 `RESULTS_DIR_MISSING`, 파일 `RESULTS_DIR_NOT_DIRECTORY`, 심볼릭 `RESULTS_DIR_SYMLINK_REJECTED`) + 승인 디렉터리 경계(E2E `manifest.paths.out_dir`, Mailbox `paths.results_file`/`trace_file` 부모 == `results_dir`). **필수 원시 파일 전건 실재·일반 파일(심볼릭 거부)** + **봉인 `manifest.outputs` 대비 현재 디스크 파일별 바이트 수·SHA-256 직접 재측정**(`REQUIRED_OUTPUT_BYTES_MISMATCH:*`/`REQUIRED_OUTPUT_SHA256_MISMATCH:*` — 동일 크기 내용 변경 검출). 잘린/비객체 manifest 파싱 예외를 `MANIFEST_UNREADABLE:<Type>`/`MANIFEST_NOT_OBJECT` 명시 거부로 변환. 종료코드 **정확 정수형 검사(`type(x) is int`, bool·float 제외)**. `record_type`·`record_role`(manifest `PROVISIONAL_COLLECTOR_MANIFEST`, receipt `FINAL_SEAL_RECEIPT`)·schema 및 top-level↔outcome `manifest_ok` 중복 성공 필드 일관성 직접 검증. manifest 기록 후 receipt 작성 전 출력 재측정(`FAIL_OUTPUT_CHANGED_AFTER_MANIFEST`). |
| R3-B | `RDR3-N02` High, `RDR3-N03` High, `RDR1-N06`/`N07` PARTIAL | E2E `validate_result_structure()` 가 `resources.parent_audit_*` 내부 `approved_output_unique_paths`·`deliverables_unique_paths`(문자열 목록), `unexpected_external_writes`·`external_writes`·`approved_output_writes`(객체 목록), 정수/bool 필드, `child_external_write_violations` 를 `set/sorted/list` 전에 검증(null·객체·혼합 자료형 → `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존·영수증). `main()` 의 감사 추출도 타입 안전 헬퍼로 차단. 원시 문서 `exit_code == 외부 관측 rc`, `exit_code == 요약/integrity 기대값`, `integrity.ok is True`, 원시 `integrity` == 독립 재계산 `integrity`(8필드 의미 동등성)을 `manifest_ok` 조건에 직접 결합. |
| R3-C | `RDR3-N04` High, `RDR2-N07` PARTIAL, `RDR1-N10` PARTIAL | `fixtures/synth_mailbox/` 합성 trace 를 실제 동결 Mailbox v0.13 trace 와 동등 구조로 보강(최상위 12키, 4단계 steps 객체 배열 17/15/14/6, `counterexamples.entries` 83건 = 실제 ID 목록·순서, summary 6필드). Z-04 detail 의 단계·반례 수는 생성 배열 길이에서 계산(고정값 제거). 수집기 `validate_trace_document()` + `check_trace_z04_consistency()` 가 최종 trace 파일 자체의 스키마·단계 구조·83건·summary 를 독립 검증하고 Z-04 상세 필드와 대조(`trace_schema_valid`·`trace_z04_detail_consistent_with_trace`). `product_contract_parity.py` 가 실제 동결 trace(읽기 전용) ↔ 합성 trace 구조·ID·counterexamples·summary 와 수집기 검증기를 대조. |
| R3-D | RR·교정 전 반례·후보·보존 검증 | **RR-01~72 72/72 PASS**(`rr-01-72-results.json`, `rr-traceability.json`), **교정 전 재현 5/5 → 교정 후 5/5**(`pre-fix-repro-r3.json`; R1 7건·R2 6건 byte 동일 별도 보존), `final-evidence-acceptance-negative-results.json`(RR-61~65·72), `real-execution-approval-candidate.r3.json` 재생성(래퍼 SHA·바이트 핀 결합, `approval_issued=false`, `NOT_READY/BLOCKED`, 0/5, 0건), `hash-verification-r3.json`(361/26/19/R1 36/R2 41 무변경), `SHA256SUMS.txt` 비순환 체크섬 전건 OK |

## 2. 신규 결함 RDR3-N01~N05 및 잔여 PARTIAL 해소표

| 결함 | 심각도 | 해소 위치 | 핵심 교정 | 검증 RR |
|---|---|---|---|---|
| RDR3-N01 | High / P0 | R3-A · 래퍼 2종 `0.4.0-r3`/`0.3.0-r3` | `verify_final_evidence()` — `results_dir` 필수·승인 경계·필수 원시 파일 실재(일반 파일)·바이트·SHA-256 현재 디스크 재측정·목록 허용/누락/conflict 검사 | RR-61, 62, 63, 64, 72 |
| RDR3-N02 | High / P1 | R3-B · E2E 래퍼 | `resources` 중첩 감사 배열/필드 자료형을 set/sorted/list 전에 검증 → 구조 오류에도 실패 매니페스트·원본 보존 경로 도달 | RR-66, 67 (+53~55 유지) |
| RDR3-N03 | High / P1 | R3-B · E2E 래퍼 | `doc_exit_code == rc`, `doc_exit_code == expected(integrity, summary)`, `doc_integrity_ok`, `doc_integrity == recomputed_integrity` 를 `manifest_ok` 조건에 결합 | RR-68, 69 (+13~20 유지) |
| RDR3-N04 | High / P1 | R3-C · Mailbox fixture·래퍼·parity | 실제 trace 구조(4단계 객체 배열 17/15/14/6 + 83 entries + summary)로 fixture 보강, 수집기 최종 trace 독립 검증·Z-04 상세 대조, 계약 83건 고정 | RR-70, 71 (+45~49 유지) |
| RDR3-N05 | Medium / P1 | R3-A · 래퍼 2종 | 잘린/비객체 manifest 예외 변환, 정확 정수 종료코드(`type(x) is int`), `record_type`/`record_role`·중복 성공 필드 일관성 검증 | RR-65, 61 |
| RDR2-N03 | High(PARTIAL) | R3-B | 중첩 감사 필드 자료형 공백 해소 | RR-66, 67 |
| RDR2-N05 | High(PARTIAL) | R3-A | 최종 수락 시 원시 파일 누락·변경 재검증 | RR-61~64, 72 |
| RDR2-N07 | High(PARTIAL) | R3-C | Mailbox trace 스키마 동등성 + 최종 trace 내용·Z-04 결합 | RR-70, 71, 49 (parity) |
| RDR1-N06 | PARTIAL | R3-B | E2E 원시 종료코드·integrity 자기모순 직접 결합 | RR-68, 69 |
| RDR1-N07 | PARTIAL | R3-B / R3-A | 중첩 자료형 + 최종 검증기 예외 처리 강화 | RR-65~67 |
| RDR1-N10 | PARTIAL | R3-C | 최종 trace 문서 실제 구조·내용 독립 대조 | RR-70, 71 |

*기존 CLOSED(RDR2-N01·N02·N04·N06, RDR1-N04·N05·OBS-07)는 그대로 유지된다(RR-45~60 그대로 PASS, 60/60 유지).*

## 3. 교정 전 실패 재현 (`pre-fix-repro-r3.json`, 5/5 → 5/5)

| ID | 결함 | 교정 전(R2 래퍼 0.3.0-r2 / 0.2.0-r2) | 교정 후(R3 래퍼 0.4.0-r3 / 0.3.0-r3) |
|---|---|---|---|
| PRE-R3-01 | RDR3-N01 | 정상 봉인 후 결과 JSON 삭제해도 E2E·Mailbox 모두 `verify_final_evidence(results_dir=...)` `accepted=true` (재현) | 양쪽 모두 `accepted=false`, `REQUIRED_OUTPUT_MISSING:<결과파일>`·`RESULTS_DIR_REQUIRED_FILES_MISSING` |
| PRE-R3-02 | RDR3-N01 | 동일 파일명·동일 크기(`"fixture": true`→`TRUE`) 내용 변경 후에도 양쪽 `accepted=true` (재현) | 양쪽 모두 `accepted=false`, `REQUIRED_OUTPUT_SHA256_MISMATCH:<결과파일>`, `bytes_match=true`·`sha256_match=false` |
| PRE-R3-03 | RDR3-N02 | E2E `approved_output_unique_paths=null` → `set(None)` TypeError 로 중단, 실패 매니페스트 미기록 (재현) | `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존·영수증 기록, `AUDIT_STRING_LIST_FIELD_NOT_LIST`, `re_execution_allowed=false`, `automatic_retry=false` |
| PRE-R3-04 | RDR3-N03 | E2E 원시 `exit_code=1` 또는 `integrity.ok=false` 모순인데 `manifest_ok=true`·rc 0 (재현, 2종) | 양쪽 모두 `manifest_ok=false`·rc≠0, `doc_exit_code_matches_original_rc`/`doc_integrity_ok_is_true`/`doc_integrity_matches_recomputed` 조건 false |
| PRE-R3-05 | RDR3-N04 | Mailbox Z-04 행 PASS 인데 최종 trace 단계 수 1개 부족 또는 summary/반례 수 82·false 모순 → `manifest_ok=true`·rc 0 (재현, 2종) | 양쪽 모두 `manifest_ok=false`·rc≠0, Z-04 행 PASS 유지하되 `trace_schema_valid=false`·`trace_z04_consistency_ok=false` |

기존 재현 자료 byte 동일 보존: R1 7건 `evidence/pre-fix-repro-r1-preserved.json` (7,393B, sha256 `117e349c818a415d2eb586676e3b0433cf90b63f79d704870aa35b381755d137`), R2 6건 `evidence/pre-fix-repro-r2-preserved.json` (7,719B, sha256 `7d283c0267e5138a8fcc343d19e2eef3d3d5c0939bf41530256b54c2b34d9901`).

## 4. RR-01~72 검증 결과 (`rr-01-72-results.json`)

- 집계: **총 72 / PASS 72 / FAIL 0** (제품 실행 0, 합성 fixture + 정적 검증만).
- RR-01~60 은 R2 시험을 그대로 유지(동일 시험 함수, R3 래퍼·fixture 로 재실행)하고 **RR-61~72 12개 묶음**을 신규 추가했다. 추적표 `rr-traceability.json` (RR ↔ 요구사항 ↔ 결함·묶음 ↔ 테스트 함수).

| RR | 입력 및 상황 | 필수 기대 결과 | 판정 |
|---|---|---|---|
| RR-61 | 정상 봉인 이후 필수 결과 파일 누락 (E2E `e2e-test-results.json`·Mailbox `mailbox-test-results.json`) | 최종 수락 거부 — `REQUIRED_OUTPUT_MISSING:*`, `RESULTS_DIR_REQUIRED_FILES_MISSING` | **PASS** |
| RR-62 | 정상 봉인 이후 trace/보조 출력 누락 (E2E `e2e-trace.json`+`e2e-fault-point-results.json`, Mailbox `mailbox-e2e-demo-trace.json`) | 최종 수락 거부 | **PASS** |
| RR-63 | 정상 봉인 이후 동일 파일명·같은 크기 내용 변경 (`"fixture": true`→`TRUE`) | SHA 불일치 거부 (`bytes_match=true`, `sha256_match=false`) | **PASS** |
| RR-64 | 결과 디렉터리 미제공·부재·다른 후보 디렉터리·파일 경로 | 최종 수락 거부 — `RESULTS_DIR_REQUIRED`/`RESULTS_DIR_MISSING`/`MANIFEST_OUTSIDE_RESULTS_DIR`+`RESULTS_DIR_NOT_APPROVED_CANDIDATE_DIR`/`RESULTS_DIR_NOT_DIRECTORY` | **PASS** |
| RR-65 | 잘린 manifest·비객체 manifest·`process_exit_code=false/0.0`·`outcome.final_exit_code=false`·record_type/record_role 불일치·중복 `manifest_ok` 불일치 (E2E·Mailbox 각 7사례) | 예외 없이 명시적 거부 및 오류 분류 | **PASS** |
| RR-66 | E2E `approved_output_unique_paths` = null / `[{}]` / `["ok",7]` / 문자열 4종 | `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존·영수증·재실행 금지 | **PASS** |
| RR-67 | E2E `unexpected_external_writes` = 정수/null/객체, `child_external_write_violations` = 문자열 | `FAIL_STRUCTURE_ERROR` 매니페스트·원본 보존 | **PASS** |
| RR-68 | E2E 외부 관측 rc=0, 원시 문서 `exit_code=1` | 수집 실패 (`doc_exit_code_matches_original_rc`·`doc_exit_code_consistent_with_summary_integrity` false) | **PASS** |
| RR-69 | E2E 재계산 integrity 정상, 원시 `integrity.ok=false` 또는 세부 필드 모순 | 수집 실패 (`doc_integrity_ok_is_true`/`doc_integrity_matches_recomputed` false) | **PASS** |
| RR-70 | Mailbox 실제 trace 구조 기반 합성 정상 자료 | 단계 17/15/14/6·summary·83건 결합 성공 (`trace_schema_valid`, `z04_trace_consistency_ok`) | **PASS** |
| RR-71 | Mailbox Z-04 행 PASS 이나 최종 trace 단계 수·summary 모순 2종 | 수집 실패 (Z-04 행 PASS 유지, trace 스키마·Z-04 일관성 false) | **PASS** |
| RR-72 | 정상 전체 증거 및 최종 수락 통합 양성 시험 | E2E 4파일·Mailbox 2파일 재측정 후 `verify_final_evidence` `accepted=true` (목록·바이트·SHA·중복 필드 일관) | **PASS** |

## 5. 최종 증거 수락 부정·양성 시험 (`final-evidence-acceptance-negative-results.json`)

- RR-61~65 + RR-72 관측 전건 수록(전건 `status=PASS`, `summary.all_pass=true`). 각 사례에 `accepted=true/false`, 거부 `reasons`, `results_dir`/`required_evidence_files`/`results_dir_missing_files`, 파일별 `recorded_bytes`·`recorded_sha256`·`measured_bytes`·`measured_sha256`·`measured_kind`·`bytes_match`·`sha256_match`, manifest/receipt 종료코드·타입을 포함.
- 모든 부정 사례는 **독립 실행한 정상 합성 시나리오**에서 그 시나리오의 봉인 직후에 변형을 가한 것(동결 제품·361/26/19/R1/R2 무변경). 양성 기준선(RR-72)은 E2E 4파일·Mailbox 2파일을 독립 재측정해 `manifest.outputs`·기록값·현재 디스크 SHA가 모두 일치함을 확인한 뒤 `accepted=true` 를 얻는다.

## 6. 실측·산출물 검증 수치

### 6.1 신규 래퍼 2종 (R3)

| 파일 | 버전 | 바이트 | SHA-256 |
|---|---|---:|---|
| `e2e_109_collector_wrapper.py` | `0.4.0-r3` | 123,598 | `2fd29122a40d25eb6588b503318933cf0583bdb82a146aaa2e6c791294239252` |
| `mailbox_130_collector_wrapper.py` | `0.3.0-r3` | 131,959 | `8d3695a24b1051061782d226b86702ea34e315ae481c9aeb583d65bc5eeb4210` |

R2 래퍼(보존): E2E `0.3.0-r2` 101,483B `a2604f7b…` · Mailbox `0.2.0-r2` 102,505B `21852f2f…` — 무수정. `mailbox_130_expected_ids.json` 1,640B `481368b0577c9910476be0ab1b15604e37f189a757c6e6f51e507f237830561f` (R1·R2와 byte 동일).

### 6.2 실제 실행 승인 후보 R3 (`real-execution-approval-candidate.r3.json`)

- 76,145 bytes, sha256 `8c30749d5b1dd979c6ae9205b3f159eddbc82f4f45ad7652ed29a7a7568b8ed2`
- `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `readiness_gates_confirmed=0/5`, `tr_gates_confirmed=0/5`, `product_execution_count=0`, `execution_metrics.independent_execution=NOT_RUN`, `d03_isolated=true`
- `candidate_validator.py` 전 항목 PASS: 게이트 배열 완전성·순환 0·미확인 자동 승격 차단·OS 비동등·미발급 실행 거부·템플릿 분리·`wrapper_pins_match_actual_files=true`·`candidate_contracts_consistent=true`·`required_role_id_contract_consistent=true`·`final_seal_receipt_contract_declared=true`·**`final_evidence_verifier_v3_contract_consistent=true`**
- `wrapper_pins` 가 R3 래퍼 2종의 실제 SHA·바이트와 결합(E2E 0.4.0-r3 123,598B, Mailbox 0.3.0-r3 131,959B)
- mailbox/e2e target `result_capture` 에 `final_evidence_verifier_contract` 추가(`verifier_version=r3`, `results_dir_required=true`, `required_raw_output_files`, `reverify_current_disk_bytes_and_sha256=true`, `exact_integer_exit_code_type=true`, R3 record_type/record_role, wrapper_version, Mailbox trace 계약 17/15/14/6·83, E2E 중첩 감사·원시 일관성 조건)
- `open_items_before_execution` 27개(dispatch-blocking 16 / final-acceptance-only 11 / POST·IN dispatch 0), `approval_record_skeleton_not_issued.approved_by=null`, `required_approver="HK"`, `ledger_consumable=false`
- `supersedes`: `real-execution-approval-candidate.r2.json` (72,085B, `c7ef18f4…`), `r2_previous_artifact_dir_preserved` 기록 — R1·R2 원문 무수정 보존

### 6.3 실제품 계약 동등성 대조 (`product-contract-parity-results.json`)

- 15,083 bytes, sha256 `fada8fe03d25f8a81c6e4619ed06e558b88346b8bedb318d7112f2a44752f31d`
- `ok=true` · mailbox `ok=true` · e2e `ok=true` · `read_only_static_check=true` · `product_executed=false` · `product_execution_count=0`
- Mailbox 동결 v0.13 결과: 130행·고유 130·18그룹, `Z-04` 1건·`SUITE-02` 1건, 래퍼 상세 검증·구조 대조 통과.
- Mailbox 동결 trace(`e2e-demo-trace.json`): `trace_parity.ok=true` — trace_version·최상위 12키·4단계 `{steps,result}`·step 키 5종·단계 수 17/15/14/6·counterexamples 키·entries 83건(실제 ID 목록·순서 동일)·공통 6키·summary 값 동일, `validate_trace_document(실제 trace)` ok, `check_trace_z04_consistency(실제 trace, 실제 Z-04 detail)` ok, 합성 trace 도 두 검증 통과. 동결 결과·trace 전후 sha·bytes 무변경.
- E2E 동결 v0.1.2 결과: 109행·고유 109·23그룹, `SUITE-02-FAILURE-INJECTION-EXIT-NONZERO` 1건, 강화된 `validate_result_structure(실제 결과)` ok(중첩 감사 포함), 원시 exit_code 일관성 true, fixture ID 집합·순서·그룹 일치.

### 6.4 보존 대상 무변경 (`hash-verification-r3.json`, 실측 전후 진단)

| 세트 | 파일 | 바이트 | 실행 후 aggregate sha256 | identical | changed/missing/added |
|---|---:|---:|---|---|---|
| 361 보존 후보 | 361 | 19,449,397 | `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3` | True | 0/0/0 |
| 26 이전 의존성 | 26 | 1,822,768 | `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319` | True | 0/0/0 |
| 기존 READINESS-01 19파일 | 19 | 369,197 | `e2ecbdea12245c31c8fc9bcb434ede51a18723bf6536f31ac6e122faf51e76ca` | True | 0/0/0 |
| 기존 READINESS-01-R1 36파일 | 36 | 760,757 | `3effd1e7e84c5d206eaeb687ee8a3ee65ef92869b12bdeceabcb89cf66cd845d` | True | 0/0/0 (SHA256SUMS 35/35 OK) |
| 기존 READINESS-01-R2 41파일 | 41 | 956,373 | `e5d7169ebfc5a1df482e587e3ad3921bd4dc301c76f9cb3d9743952b5353c7ef` | True | 0/0/0 (SHA256SUMS 40/40 OK) |

- `all_identical=true`. 관측 범위: 361·26 = 기대 목록 파일 실측 비교(디렉터리 added 미관측 명시), 19·R1·R2 = 디렉터리 전체 열거(added 관측 포함) + R1/R2 는 `SHA256SUMS.txt` 전수 대조.
- `hash-verification-r3.json` 6,325B sha256 `b4d20151999c4862ec839456ddb19477a805f3d61a8c6afa9be9e022a2fe9c8a`.
- `/tmp` 항목 0 유지. `/workspace/.tmp/iaas_readiness_r3/` 작업 디렉터리는 완료 시 삭제(산출물 외 잔존 0).

### 6.5 합성 정상 실행 (`evidence/synthetic-validation-r3.json`)

| 항목 | E2E (실제 109 ID) | Mailbox (실제 130 ID) |
|---|---|---|
| `manifest_ok` / collector status / 원본 rc | True / PASS / 0 | True / PASS / 0 |
| collected / set_equal / all_pass | 109 / True / True | 130 / True / True |
| 핵심 상세 의미 | `SUITE-02-FAILURE-INJECTION-EXIT-NONZERO` ok | `Z-04`·`SUITE-02` ok, 역할 ID 각 1건 |
| 원시 문서 일관성 | doc exit 0==rc, integrity==재계산 ok | doc exit 0 |
| trace 구조 | — | 4단계 17/15/14/6, counterexamples 83, schema ok, Z-04 일관 ok |
| 최종 봉인 영수증 | `e2e-collector-final-receipt.json` (process_exit_code 0, final_consistent true) | `mailbox-collector-final-receipt.json` (process_exit_code 0, final_consistent true) |
| 최종 수락 검증 | `verify_final_evidence(..., results_dir=out_dir)` accepted True | 동일 |
| 기존 영역 관측 | 내용 스냅샷 범위 밖 → `UNCONFIRMED_OUT_OF_APPROVED_OBSERVATION_SCOPE`, transient/L3 `UNCONFIRMED`, `full_untouched_certified=false` | 동일 |
| 동결 폴더·동결 trace 무변경 | True | True / 신규 trace 재독해·동결 trace 미사용 |

## 7. 산출물 목록 (`/workspace/downloads/iaas-independent-execution-readiness-01-r3/`)

| 파일 | 내용 |
|---|---|
| `00-READINESS-01-R3-REPORT.md` | 이 보고서 |
| `e2e_109_collector_wrapper.py` | E2E 109-ID 수집 래퍼 **0.4.0-r3** (R3-A/B) |
| `mailbox_130_collector_wrapper.py` | Mailbox 130-ID 수집 래퍼 **0.3.0-r3** (R3-A/C) |
| `mailbox_130_expected_ids.json` | Mailbox 130 기대 ID 핀(실제 동결 v0.13, R1·R2 와 byte 동일) |
| `e2e_109_collector_spec-r3.md` · `mailbox_130_collector_spec-r3.md` | 수집 래퍼 계약 R3 (R2 계약 + R3-A/B/C 절) |
| `ready-03-readonly-protection-r3.md` · `ready-04-dedicated-paths-r3.md` · `ready-06-readback-preservation-r3.md` · `ready-09-gate-phasing-r3.md` | READY 문서 R3 (R2 본문 + R3 부록) |
| `ready-01-10-matrix-r3.json` | READY-01~10 R3 상태 매트릭스(R2 + `r3_addendum`) |
| `real-execution-approval-candidate.r3.json` | R3 승인 후보 재생성(미발급·NOT_READY/BLOCKED·0/5) |
| `candidate_validator.py` | 승인 후보·게이트·역할 ID·최종 봉인·**R3 최종 증거 검증기 계약** 기계 검증기 |
| `build_candidate_r3.py` | R3 후보 생성기(실제 파일 해시 계산) |
| `run_rr_tests.py` | RR-01~72 실행기 → `rr-01-72-results.json`, `rr-traceability.json`, `final-evidence-acceptance-negative-results.json`, `evidence/*` |
| `run_pre_fix_repro.py` | R3 교정 전/후 재현기 → `pre-fix-repro-r3.json` (+ R1 7·R2 6 byte 보존) |
| `r3_harness.py` | 합성 시나리오·pin-set 하네스 |
| `product_contract_parity.py` · `product-contract-parity-results.json` | 실제품 결과·trace 읽기 전용 계약 동등성 대조(R3-C trace parity 포함) |
| `hash_verify_r3.py` · `hash-verification-r3.json` | 361/26/19 + R1 36/R2 41 전후 실측 SHA 대조·파일별 진단 |
| `fixtures/synth_e2e/` | E2E 실제 ID 109개 합성 fixture(+ R2 fault + R3-B fault 11종) |
| `fixtures/synth_mailbox/` | Mailbox 실제 ID 130개·18그룹 합성 fixture + **실제 trace 구조 4단계·83건 합성 trace**(+ R3-C fault 2종) |
| `final-evidence-acceptance-negative-results.json` | R3-A 최종 증거 수락 부정·양성 시험 관측(RR-61~65·72) |
| `rr-01-72-results.json` · `rr-traceability.json` | RR-01~72 결과·추적표 |
| `pre-fix-repro-r3.json` | 교정 전 실패 재현 5건(+ R1 7·R2 6 보존 메타) |
| `evidence/` | 정상 합성 매니페스트·최종 봉인 영수증 2종, 합성 pin-set 2종, `synthetic-validation-r3.json`, `hash-before-snapshot-r3.json`, `pre-fix-repro-r1-preserved.json`, `pre-fix-repro-r2-preserved.json` |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외, `sha256sum -c` 전건 OK) |

## 8. 미확인·한계 투명 고지

- **실제 제품 663건 실행 0회.** 모든 검증은 합성 fixture(동결 제품 코드 아님)와 정적 검증이다. 실제 Runtime 296·Adapter 128·Mailbox 130·E2E 109 결과는 `NOT_RUN`.
- **`ELR1-F07-G1~G5` 0/5 UNCONFIRMED, `TR-GATE-01~05` 0/5 UNCONFIRMED 유지.** R3 코드가 게이트를 승격하지 않는다.
- **OS 수준 읽기 전용 강제(L3) 미실측**: `os_readonly_enforcement="UNCONFIRMED"` 유지. L0+L1+L2 는 defense-in-depth 이며 L3 와 자동 동등 인정하지 않는다. 실행 중 일시 쓰기도 `UNCONFIRMED`.
- **내용 스냅샷 관측 범위**: 실제 이전 트랙 영역은 승인 관측 범위 밖이라 내용 스냅샷 없이 UNCONFIRMED 유지(합성 승인 temp 영역에서만 내용 해시 대조, RR-56).
- **보존 검증 361·26 의 added 범위**: 기대 목록 밖 디렉터리는 무단 스캔하지 않으므로 added 미관측(`NOT_OBSERVED_TARGET_LIST_SCOPE_ONLY`). 19·R1·R2 만 디렉터리 전체 열거 범위.
- **Mailbox 합성 trace 는 구조 동등**이다 — 4단계 step action 이름·길이·counterexamples ID/구조·summary 는 실제 동결 trace 와 동일하되, 각 step 의 input/observed 값·entry detail 은 합성 fixture 값이다(실제 제품 동작 재현이 아님).
- **E2E fixture 상세값**은 실제 ID 행에 합성 값·상세를 붙인 구조/계약 동등성 검증이며 실제 E2E v0.1.2 시나리오 동작을 재현하지 않는다.
- **교정 전 재현 5건과 RR 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아니다.
- **후보·래퍼는 미승인 초안**이다: `approval_issued=false`, `NOT_READY / BLOCKED`. 실제 실행·원장 소비·게시는 hk 별도 승인 사항이다.

## 9. Claim boundary

본 보고서와 산출물은 `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3` 제한 교정·합성 검증 결과이며 승인 기록·실행 권한이 아니다. `approval_issued=false`, `NOT_READY / BLOCKED`. 실제 663건 실행·운영 적합성 인증·운영 전환·권한 확대·추가 비용·D-03 관련 어떠한 결과도 포함하지 않는다.

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 신규 결함 5건(`RDR3-N01`~`N05`) + 잔여 PARTIAL 6건(`RDR2-N03`·`RDR2-N05`·`RDR2-N07`·`RDR1-N06`·`RDR1-N07`·`RDR1-N10`) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ Round 3 에서 `CLOSED` 로 판정된 7건(`RDR2-N01`·`N02`·`N04`·`N06`·`RDR1-N04`·`N05`·`RDR1-OBS-07`)의 회귀 무변경 확인, ④ RR-01~72 검증 매트릭스 재검증 결과(통과 확인·미흡 항목), ⑤ 6개 핵심 검토 항목별 검토 결과(최종 증거 수락 검증기·E2E 구조/문서 일관성·Mailbox trace 동등성·RR/교정 전 재현·보존/경계·후보/게이트), ⑥ 원문 코드·JSON 대조 근거(파일:행 인용), ⑦ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑧ 미확인·경계 표기 검토, ⑨ 종료 기준(`EX-C01`~`EX-C10`) 충족 여부, ⑩ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3"`
- `pilot_id`: `"IAAS-READINESS-R3-PILOT-009"`
- `in_reply_to`: `"IAAS-READINESS-R2-PILOT-008"`
- `reply_to_message_id`: `"MSG-df4b0959926dc496ec86fdab303a5b2f"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `4` (READINESS-01 스레드 round 3 `FAIL — LIMITED REMEDIATION REQUIRED` 이후 R3 제한 교정 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R3 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **11개 항목** 배열 — `RDR3-N01`~`RDR3-N05`(5) + 잔여 PARTIAL 6건(`RDR2-N03`·`RDR2-N05`·`RDR2-N07`·`RDR1-N06`·`RDR1-N07`·`RDR1-N10`). 각 원소: `{"id": "RDR3-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `rr_verification`: 객체 하나 — `{"total": 72, "verified_pass": <int>, "verified_fail": <int>, "failed_rr_ids": [<실패 RR id>], "summary": "...", "evidence_ref": "..."}` (RR-01~72 재검증 집계)
- `focus_reviews`: 객체 하나에 아래 **6개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `final_evidence_acceptance_review`, `e2e_structure_and_document_consistency_review`, `mailbox_trace_parity_review`, `rr_01_72_and_pre_fix_repro_review`, `preservation_and_boundaries_review`, `candidate_and_gates_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `readiness-01-r3/00-READINESS-01-R3-REPORT.md`, `readiness-01-r3/rr-01-72-results.json`, `readiness-01-r3/e2e_109_collector_wrapper.py`, `readiness-01-r3/mailbox_130_collector_wrapper.py`, `readiness-01-r3/real-execution-approval-candidate.r3.json` 등). 최소한 `REQUEST`와 `readiness-01-r3/00-READINESS-01-R3-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-29T23:30:00Z`)
- (권장, 선택) `exit_criteria_assessment`(`EX-C01`~`EX-C10`), `recommended_disposition`, `verification_scope`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3",
  "pilot_id": "IAAS-READINESS-R3-PILOT-009",
  "in_reply_to": "IAAS-READINESS-R2-PILOT-008",
  "reply_to_message_id": "MSG-df4b0959926dc496ec86fdab303a5b2f",
  "round": 4,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "RDR3-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR3-N02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR3-N03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR3-N04", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR3-N05", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR2-N03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR2-N05", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR2-N07", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR1-N06", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR1-N07", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "RDR1-N10", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "rr_verification": {
    "total": 72,
    "verified_pass": 72,
    "verified_fail": 0,
    "failed_rr_ids": [],
    "summary": "...",
    "evidence_ref": "..."
  },
  "focus_reviews": {
    "final_evidence_acceptance_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "e2e_structure_and_document_consistency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "mailbox_trace_parity_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "rr_01_72_and_pre_fix_repro_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_and_boundaries_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "candidate_and_gates_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "readiness-01-r3/00-READINESS-01-R3-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-29T23:30:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK 의 단일 원문 번들(`all46.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale` 에 어떤 경로로 파일을 수신했는지 적어 주세요.
