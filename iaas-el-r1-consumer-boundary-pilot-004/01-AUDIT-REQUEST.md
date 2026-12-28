# 01 — IAAS 실행 계층 R1 Consumer Boundary Closure 01 (`TCLOS-F01~03`, `CB-01~10`) 재감사 요청서 (`IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004`)

- 케이스 ID: `IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004` · 단계: **Phase 4 / 재감사(round 4)** — Consumer Boundary Closure 01(`TCLOS-F01~03` 교정 + `CB-01~10` 신규 시험) 45파일 독립 재감사 의견 요청
- 승인 단위: `IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`**
- 부모 케이스/커밋: `IAAS-EL-R1-TRUST-CLOSURE-PILOT-003` / `b5aa7983703e9d47f204ca32f420afd889edc62e` · 직전 라운드(round 3) 판정 **`FAIL`**, 잔여 지적 `TCLOS-F01~03`(Critical 1 · High 1 · Medium 1), `REMED-F02~07` 6건 PASS · `REMED-F01` FAIL(→ `TCLOS-F01`로 재분류), `approval_issued: false`
- prior rounds: ① `IAAS-EL-R1-PILOT-001`(커밋 `c28c1b90a4b494a183ea96e5a6d31477c380ae9d`, FAIL, `ELR1-F01~07`) ② `IAAS-EL-R1-REMED-PILOT-002`(커밋 `ff4fe9c09da35ada219318d850ec91be70d46f88`, FAIL, `REMED-F01~07`) ③ `IAAS-EL-R1-TRUST-CLOSURE-PILOT-003`(커밋 `b5aa7983703e9d47f204ca32f420afd889edc62e`, FAIL, `TCLOS-F01~03`)
- 승인 참조: HK `#176057`(완료 시 자동 게시 지시) · `#176379`(`IAAS-EL-R1-CONSUMER-BOUNDARY-CLOSURE-01` 착수 승인)
- 생성: 2026-12-28T16:30:34Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-2cf125138e2f7c5107680aea58b75f3e` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `consumer-boundary/` 45파일은 **바이트 그대로의 원본(동결)** 입니다. 승인 발급은 하지 않으며, **감사 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합).

## 0. 목적과 회신 요청 (요약)

1. round 3에서 지적하신 **`TCLOS-F01~03` 3개 항목**이 이번 `IAAS-EL-R1-CONSUMER-BOUNDARY-CLOSURE-01`(`IAAS-EXECUTION-LAYER-CONSUMER-BOUNDARY` v1.3.0-consumer-boundary)에서 실제로 해소되었는지, 원문 코드·시험 결과·교정 전 반례 재현 결과·동결 265파일 증명을 기준으로 독립 재감사해 주세요.
2. round 3 §20.3에서 요구하신 **`CB-01~10`** 10개 검증 조건의 제출 시험 기록과 **명시적 계약 변경 2건**(`CONS-10`, `ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN`)이 요구대로 투명하게 기록·검증되었는지, 기존 `206` 시험 의미가 보존되었는지, 그리고 교정 과정에서 새 결함이 생기지 않았는지도 함께 확인해 주세요.
3. **회신 형식**: 기존처럼 상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `tclos_assessment`(`TCLOS-F01~03` 3항목), `cb_verification`(`CB-01~10`), `contract_change_review`(`CONS-10`·`ELR1-F06` 명시적 계약 변경 2건 검토)을 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.

이 요청은 **독립 감사 의견 수집**용입니다. 승인 발급, 실제 제품 663건 회귀 실행, 운영 권한 확대는 요청 범위가 아닙니다. 이 산출물은 합성(fixture_only=true) 기계시험이며 실제 독립 검증 완료가 아닙니다. `TR-GATE-01~05`는 **0/5**, EX-10 후속 초안은 **`NOT_READY / BLOCKED`**입니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-consumer-boundary-pilot-004/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-consumer-boundary-pilot-004/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (전체 47파일 체크섬, 자기 제외 비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-consumer-boundary-pilot-004/SHA256SUMS.txt` |

### 1.2 `consumer-boundary/` — Consumer Boundary Closure 01 45파일 (원본 그대로, 1,538,698B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-consumer-boundary-pilot-004/consumer-boundary/<파일명>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `consumer-boundary/00-CONSUMER-BOUNDARY-01-REPORT.md` | 31,150 | `3938259574744d21dd9a5db6d48d90a131de689b27ed2e5942218604f8dc39b5` | 상세 검증 보고서 (TCLOS-F01~03 교정 전→후, 224/224 PASS, CB-01~10, 명시적 계약 변경 2건, 동결 265파일 증명, 정직 고지) |
| `consumer-boundary/01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` | 25,084 | `0587d017d8acd2d631ead067bc9edf0ba47ca5b3f624d68e5f9adad198e5657c` | EX-10 후속 초안 문서 (NOT_READY/BLOCKED, ELR1-F07 준비 게이트 5조건 UNCONFIRMED, TR-GATE 0/5; layer_version 1.3.0-consumer-boundary로 재생성) |
| `consumer-boundary/SHA256SUMS.txt` | 4,191 | `5de8b01d5064f8914c8ebb3997355608d0f8aaa635081d4fad322ab9842c3f92` | consumer-boundary 44파일 체크섬 목록 (자기 제외, 비순환, 44/44 OK) |
| `consumer-boundary/additional-registry-v1.1.schema.json` | 3,574 | `8ec41763a4d83ff91897b563edd01d79b73e9e73f11b36de5ef00e487a736ff8` | 추가 반례 등록부 v1.1 스키마 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/approval-record-v1.1.schema.json` | 6,035 | `fb03e161b283c20b625d6e3279690cf1fd6b20521c2258c8759a821741e322f6` | 승인 레코드 v1.1 스키마 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/consumer-boundary-contract-change-log.json` | 10,733 | `78f08409d05c89d0b2a5769970a5c2cf1590a0958d15f93379a176bdb0b3f86a` | 명시적 계약 변경 로그 2건 (CONS-10 · ELR1-F06-NORMAL..., 전후 SHA-256·1행 diff·근거) |
| `consumer-boundary/consumer_boundary_harness.py` | 43,883 | `47e754df976f4477dea7811a9e4edefac845cf0e29d70e2aa3df239911070f89` | 신규: CB-01~10 소비 경계 시험 하니스 (10건) |
| `consumer-boundary/consumer_boundary_pre_fix_repro.py` | 19,377 | `b3d053d714cca7f76b47bea676dccb9952d6d34d7e6052c11811e6e1852f20ef` | 신규: 교정 전 반례 재현기 (trust-closure-01 사본에서 TCLOS-F01~03 재현) |
| `consumer-boundary/el08-readonly-analysis.json` | 14,348 | `dcb6977962cd6a6cf7713f08b05b84a7527e8ed5977cf83234d7085f212d635b` | EL-08 읽기 전용 분석 (재생성) |
| `consumer-boundary/elr1_remed_harness.py` | 57,146 | `3c03043397b3de3fa2069c22d8b9750b8f04ab64248b24414d516bd971598b59` | 1행 계약 변경 (823행 ledger_path 추가; ELR1-F06), 나머지 단언 동일 (r1-remed 원본 sha 802030af…→3c030433…) |
| `consumer-boundary/evidence-record-v1.schema.json` | 1,803 | `fa0ee56c8c3223bd9416f72ea329025d4bfb063fe4cdd54c6f80999fab988c56` | 증거 레코드 v1 스키마 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/evidence-sample-execution-uncertain.json` | 22,644 | `9c696a556b15b7b44694c9f9eb3384e8b3ebe90b8a222f975db6b4fdea63e91e` | 실행 불확실 증거 샘플 (교정 후 7단 판정·재검증 블록 포함; 재생성) |
| `consumer-boundary/evidence-sample-fixture-normal.json` | 33,766 | `5d8fb58cc80a527b37fea98abcf3e2f2fac33ec51e6133cd965e3a6c7870d46b` | 정상 픽스처 증거 샘플 (교정 후 소비 계약 V3 필드 포함; 재생성) |
| `consumer-boundary/ex01_approval_contract.py` | 18,806 | `60d712a83d01ef3d0dd2954a1f64d9dfa4756eccbab7e076bfe851f255c64780` | 승인 검증기 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/ex02_baseline_authorization.py` | 23,610 | `a2518e0a08e5b3e3b7fa7e0325eb923c4eb63080f86017d582cf6a5e8b58be99` | 동결 기준선·승인 연결 레코드 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/ex03_additional_registry.py` | 15,855 | `24035139abc15b34c0d08afdaa1b7ec93aa3cd9388914d984bf587c99249231c` | 추가 반례 등록부 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/ex04_execution_ledger.py` | 36,649 | `bd8a96844a736af1afa3b0fa2501bbfd42bce594de1ff339fa0d86254164a9ef` | 실행 원장 (trust-closure-01 원본과 바이트 동일, 무수정) |
| `consumer-boundary/ex05_boundary_check.py` | 10,745 | `e297a41cbf8293a5a2f5e1ddfb2fab0a5993436bf3e48a4c9502d1b0ed2f2d6e` | 실행 전 경계·allowlist·자기감사 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/ex06_supervisor.py` | 26,859 | `d93993516baa5186845f8bd7a0557a858c2c38ec6d748f50ffd8550069fac218` | GO 게이트 슈퍼바이저 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/ex07_evidence.py` | 77,341 | `a5b1a2d0b1e3ce8b37c563bd3205462dc6157d6f8a35536c9bc7161986817ab7` | 교정 핵심: TCLOS-F01 내장 스냅샷/독립 원장 분리(소비 계약 V3), TCLOS-F02 순수 읽기 전용 원장 재조회, TCLOS-F03 구조화 읽기 오류 |
| `consumer-boundary/ex08-fault-matrix-results.json` | 43,896 | `d2870c4609310743760cc192f8ff86b0ae5a44b4a9fffb5d8be756d464a18d56` | 장애 12경계·자식 시나리오·승인 게이트·원장 실패·동시성 결과 (재생성) |
| `consumer-boundary/ex08_fault_harness.py` | 37,878 | `58267dd3a4bbcbff9bcff44c1cb5799dd1ecfd823d79776b1e52b565b978b86c` | 12개 장애 경계(SIGKILL) 매트릭스 하네스 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/ex08_pipeline.py` | 124,777 | `3c69e8b20161bc6489a6cd8ac4d5b26900cc137b012608f2a3e05337ea528293` | 교정(출력 계약만): 결과 JSON에 ledger_audit_binding_scope·audit_pass_requires_independent_ledger_read·binding_role 추가 — 판정 로직 무변경 |
| `consumer-boundary/ex09-track-bc-bridge-results.json` | 20,792 | `54a5b3a3cab628928a32aab2e5ff31fa0cbbee9e08a318d772add9b6c69a325b` | Track C-R1 비교기·Track B-R1 검증기 교량 결과 (재생성) |
| `consumer-boundary/ex09_track_bc_bridge.py` | 24,116 | `8874bb8ba227a8bdd2a522711dfb3a867a6cbbee6ce50dab588f5007035babfe` | Track C-R1·Track B-R1 읽기 전용 연동 교량 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/ex10-next-real-execution-approval-draft-trust-closure.json` | 50,279 | `bf78a1df8ba5d985ad307c3a9630b48d74185ad42307f4bb86050158362f7d01` | EX-10 후속 초안 기계 판독본 (NOT_READY/BLOCKED, 5게이트 UNCONFIRMED, TR-GATE 0/5; 재생성) |
| `consumer-boundary/ex10_approval_package.py` | 51,642 | `dea0e26708d43958c313140f6d2a564a43101cf7fbda5c0c23b3d26acfa3be26` | EX-10 다음 실제 독립 실행 승인 패키지 초안 생성기 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/execution-authorization-v1.schema.json` | 5,992 | `e93cdfb7b8a3c01cc45e3003102b9a29efe2ebbf6ff5b3bf145d5382fb96a48e` | 실행 권한 v1 스키마 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/execution-layer-display-v1.schema.json` | 2,758 | `09923150450a4053a15e0fde915f681134a10419288a393e2d254bf6d96e40ed` | 표시 레이어 v1 스키마 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/fixture_synthetic_child.py` | 6,621 | `6eee771c8f5edc5cc1bcbca3e19a60bac2e798e54c4b5a2d377ffcef43157184` | 합성 fixture 자식 프로그램 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/frozen-265-unchanged-proof.json` | 5,347 | `a7cccc61d5ef192181653ef000c6e94d78edaf7d5eb1bb33108d934af3856e7b` | 신규: 동결 265파일(224 + trust-closure 41) 전/후 SHA-256 비교 증명 (aggregate e06030d2…, identical=true) |
| `consumer-boundary/frozen-baseline-142-sha256.json` | 67,886 | `13f65a62ba138d482d631a483160519ff7ad34e5ea658b699e14a5252750d149` | 동결 142파일(112 + v1.0.0 30) 전후 비교 기준선 (러너 산출; 재생성) |
| `consumer-boundary/frozen_186_snapshot.py` | 7,927 | `fc613c78c7c27c42b9fad60d54a51ed2ac04db06f87632910d94932131f390f1` | 동결 186파일 전/후 스냅샷·비교 도구 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/frozen_224_snapshot.py` | 9,670 | `f53d58e5db07fc75cbf0050066973116082e474e554b04ccf7e2eaa06802a180` | 동결 224파일 전/후 스냅샷·비교 도구 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/frozen_265_snapshot.py` | 12,177 | `bb15b90c7308d3890f71508bec4477ca99fe82c8ed6be11485a6d29d0b989d93` | 신규: 동결 265파일 전/후 스냅샷·비교 도구 |
| `consumer-boundary/iaas_exec_common.py` | 32,216 | `fc45d29064f1e31435f26b869b7c3917b556ab745ab3fba2927288ec83225a43` | 계층 ID/버전/OUT_DIR/TMP_ROOT 상수만 consumer-boundary 폴더로 적응 (결함 교정 아님) |
| `consumer-boundary/observation-metrics.json` | 5,438 | `b7ae8dbaeb94e7cd085124b1c17ff033fa0a2e903c54a439ae8583f06aa2cfae` | EL-05 구조화 관측 레코드 (미관측 항목 null 명시; 재생성) |
| `consumer-boundary/pre-fix-consumer-boundary-repro.json` | 5,365 | `50c496d609709cd5f246825df1b038b32f48576f0c67b7a9bc14fd70e5dc0893` | 신규: 교정 전 TCLOS-F01~03 재현 결과 (3/3 reproduced=true) |
| `consumer-boundary/r1_compound_harness.py` | 78,588 | `05734ad7adf38bd04dcfea427c987f93d838cd9ceeb8d2f4ac89bfc68f5710b3` | R1 복합 반례 43건(TCR-01~08) 하네스 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/r1_remed_pre_fix_repro.py` | 19,412 | `b7cc113d4df8845e2fb82a84791150d039674f5fc13b1ee363279f56724cfad0` | ELR1-F01~07 교정 전 재현기 (trust-closure-01 원본과 바이트 동일) |
| `consumer-boundary/resource-usage.json` | 5,134 | `6c05052353acece1487a17d02f2c70b285e22fdc3b4154f4a2d76d96a0f17ec8` | EL-05 자원·쓰기 관측 레코드 (피크 21파일/616,456B, 정리 후 0; 재생성) |
| `consumer-boundary/run_all_tests.py` | 69,970 | `2c5bd59b136fd47bb2602d93c60395e9589715a5b53b71810fedeaf0da17f0f3` | 배선: consumer_boundary_harness·frozen_265_snapshot 연동 (전체 224 시험 러너) |
| `consumer-boundary/test-results.json` | 231,334 | `81ed27645639efdd66c85065500cf744b355cf6ac3687d466af83b813f7ef577` | 224건 시험 결과 (기존 206 회귀 + CONSUMER-BOUNDARY 10 + GLOBAL 20 중 신규 8, 224/224 PASS · 0 FAIL) |
| `consumer-boundary/trust_closure_harness.py` | 102,594 | `68c87b180939052407792f9ba90bc5e36c6212c747216c5965eba69726853d27` | 교정: CONS-10 기대값 계약 변경(V3) + TC-12 elr1_remed_harness 1파일 예외 검증 (1행 diff) |
| `consumer-boundary/trust_closure_pre_fix_repro.py` | 33,290 | `b00cd3c65e5d08c044a0a19b73ff8b3d975daa4c3b9caf850b9ae7437d5e2e6c` | REMED 교정 전 재현기 (r1-remed 사본 실행; trust-closure-01 원본과 바이트 동일) |

### 1.3 먼저 읽을 순서 (권장)

1. `consumer-boundary/00-CONSUMER-BOUNDARY-01-REPORT.md` — `TCLOS-F01~03` 교정 전→후, `CB-01~10`, 계약 변경 2건, 시험 결과, 동결 265파일 검증, 제한사항 (이 요청서 부록에 원문 그대로 수록)
2. `consumer-boundary/pre-fix-consumer-boundary-repro.json` — 교정 전 코드(`trust-closure-01` 사본)에서 `TCLOS-F01~03` 3/3이 실제 재현(`reproduced=true`)되었다는 반례 재현 기록
3. `consumer-boundary/consumer-boundary-contract-change-log.json` — `CONS-10`·`ELR1-F06-NORMAL...` 명시적 계약 변경 2건의 전후 기대값·전후 SHA-256·1행 diff·근거
4. `consumer-boundary/test-results.json` — 224건 시험 ID·판정·상세 (`summary`: 224/224 PASS · 0 FAIL, 그룹별 `CONSUMER-BOUNDARY` 10/10·`TRUST-CLOSURE` 45/45·`ELR1-REMED` 31/31·`R1-COMPOUND` 43/43·`GLOBAL` 20/20)
5. 핵심 교정 코드: `consumer-boundary/ex07_evidence.py`, `consumer-boundary/ex08_pipeline.py`, `consumer-boundary/consumer_boundary_harness.py`, `consumer-boundary/trust_closure_harness.py`, `consumer-boundary/elr1_remed_harness.py`
6. `consumer-boundary/frozen-265-unchanged-proof.json`, `consumer-boundary/ex10-next-real-execution-approval-draft-trust-closure.json`

## 2. `TCLOS-F01~03` 재감사 체크리스트 (+ `CB-01~10` · 명시적 계약 변경 2건)

아래 3개 항목 각각에 대해 **round 3 지적이 교정되었는지**를 원문 코드·시험 결과 기준으로 독립 확인해 주세요. 각 항목 판정은 `PASS` / `CONDITIONAL` / `FAIL` / `NOT_VERIFIED` 중 하나로 주세요. 교정 전 반례 재현(`pre-fix-consumer-boundary-repro.json`)과 교정 후 시험(`test-results.json`), 계약 변경 로그를 함께 대조해 주세요.

| ID | 심각도(round 3) | round 3 지적(요지) | Consumer Boundary 교정 요약 | 핵심 확인 파일 | 대표 교정 후 시험 |
|---|---|---|---|---|---|
| **TCLOS-F01** | Critical | 최종 소비 함수 `consume_audit_verdict()`가 실제 원장 DB 재조회 없이 결과 내장 `ledger_audit_binding` 스냅샷만으로 `audit_pass=True`를 반환 — CONS-10에서 내장 스냅샷 경로와 DB 경로가 모두 `audit_pass=true`; 실제 원장 행을 바꿔 스냅샷과 불일치시켜도 내장 단독은 `audit_pass=true` 유지(DB 미조회) | 소비 계약 V3(`IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3`): `evidence_claimed_pass` · `evidence_self_valid` · `snapshot_consistent` · `ledger_independently_verified` · `audit_pass` 5개념을 분리(`_consume_eval()` 단일 평가기). 내장 스냅샷 단독(`RESULT_EMBEDDED_LEDGER_SNAPSHOT`)은 `snapshot_consistent=True` 가능하나 `ledger_independently_verified=False`·`audit_pass=False` 강제(`LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED`). `ledger_path` 지정 시 읽기 전용 독립 재조회(`LEDGER_DB_READ`)로 원장 완료·전이·증거/결과 SHA·식별 결속이 모두 일치할 때만 `audit_pass=True`. `ledger_path`가 함께 주어지면 내장 스냅샷 12개 원장 필드를 DB 재조회 값과 교차 확인(불일치 시 `RESULT_EMBEDDED_SNAPSHOT_DIFFERS_FROM_INDEPENDENT_LEDGER` 차단). `ex08_pipeline.py`는 출력 계약 필드만 추가(`ledger_audit_binding_scope` 등) — 판정 로직 무변경 | consumer-boundary/ex07_evidence.py, consumer-boundary/ex08_pipeline.py | CB-01 · CB-02 · CB-03 · CB-10, CONS-10(명시적 계약 변경) |
| **TCLOS-F02** | High | `read_ledger_audit_binding()`이 일반 `ExecutionLedger` 쓰기 가능 생성자 호출 — 쓰기 경로 요구, 일반 SQLite 연결, `journal_mode=WAL`, 스키마·트리거 생성, 메타데이터 `INSERT OR IGNORE`. 누락 구조가 조회 중 자동 보정되거나 `0444`/`0555` 읽기 전용 저장소의 정상 원장 조회 실패 | `ExecutionLedger` 호출 완전 제거, `sqlite3` 직접 연결로 재작성. URI `file:<path>?mode=ro&immutable=1` + `PRAGMA query_only=ON`(`READ_ONLY_URI_MODE_RO_IMMUTABLE_1`); 비어 있지 않은 `-wal`이 있으면 자체 임시 루트 안 섀도 사본을 만들어 `mode=ro`로 읽고 즉시 삭제(`READ_ONLY_SHADOW_COPY_WITH_WAL`, CB-07 보충 시험 `-wal` 8,272B 실측). 스키마 생성·마이그레이션·`journal_mode` 변경·트리거 생성·메타데이터 `INSERT` 전무, 실행 SQL은 `PRAGMA query_only/integrity_check/table_info`와 `SELECT`뿐. 필수 구조(테이블 5·트리거 4·필수 컬럼·`schema_version == "2"`)를 읽기 전용 검사해 누락/불일치는 자동 수리 없이 `LEDGER_REQUIRED_STRUCTURE_MISSING` 차단. 조회 전후 db/`-wal`/`-shm` SHA-256 비교(`ledger_files_unchanged`), 변경 감지 시 `LEDGER_CHANGED_DURING_AUDIT_READ`. 미존재·읽기 불가·손상·미발견 모두 구조화 오류 + `found=False` fail-closed | consumer-boundary/ex07_evidence.py | CB-05 · CB-06 · CB-07 |
| **TCLOS-F03** | Medium | `consume_audit_verdict()`의 증거·결과 파일 존재 확인 후 `read_bytes()` 구간에 파일 접근 오류 예외 처리가 없어 `PermissionError` 등이 상위로 전파(구조화된 차단 결과 없음) | `OSError`(하위 `PermissionError` 포함) `try/except`로 감싸 예외를 상위로 던지지 않음: `audit_pass=False`, `ledger_independently_verified=False`, `blocking_reasons`에 `EVIDENCE_READ_ERROR:<ExcType>` / `RESULT_READ_ERROR:<ExcType>`, 출력 필드 `evidence_read_error`/`result_read_error`에 `"<ExcType>:<메시지>"`. 원장 읽기 실패도 F02의 구조화 오류 + `LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND`로 반환 | consumer-boundary/ex07_evidence.py | CB-08 · CB-09 · CB-10 |

참고: 전체 시험 결과는 `consumer-boundary/test-results.json`(224건), `consumer-boundary/ex08-fault-matrix-results.json`, `consumer-boundary/ex09-track-bc-bridge-results.json`, `consumer-boundary/pre-fix-consumer-boundary-repro.json`(교정 전 3/3 재현), `consumer-boundary/frozen-265-unchanged-proof.json`(동결 265파일 전/후 동일)에 있습니다.

### 2.1 신규 시험 `CB-01~10` (round 3 §20.3 요구 조건, 제출 결과: 전건 PASS)

| ID | 검증 조건 (round 3 §20.3 요구 결과) | 제출 실측 요지 | 판정 |
|---|---|---|---|
| CB-01 | 정상 내장 스냅샷만 존재 → 일관성 확인 가능, 독립 감사 PASS 금지 | `consume(p, ev)` → `snapshot_consistent=true`, `ledger_independently_verified=false`, `audit_pass=false`, `ledger_source=RESULT_EMBEDDED_LEDGER_SNAPSHOT`, `blocking_reasons=["LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED"]`, `evidence_claimed_pass=true`, `evidence_self_valid=true`, 결과 JSON `ledger_audit_binding_scope` 확인 | PASS |
| CB-02 | 신뢰 가능한 실제 원장 + 전체 결속 일치 → 정상 감사 PASS | `consume(p, ev, ledger_path)` → `audit_pass=true`, `ledger_independently_verified=true`, `snapshot_consistent=true`, `ledger_source=LEDGER_DB_READ`, `ledger_read_strategy=READ_ONLY_URI_MODE_RO_IMMUTABLE_1`, `ledger_integrity_ok=true`, `ledger_structure_ok=true`, `ledger_files_unchanged=true`, `blocking_reasons=[]`; `evidence_obj` 생략 호출도 `audit_pass=true` | PASS |
| CB-03 | 전달 스냅샷과 독립 원장 상태 불일치 → non-PASS | (a) 원장 사본의 `evidence_sha256` 변경 → `audit_pass=false`, `ledger_independently_verified=false`, `snapshot_consistent=true`, blocking `EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER`+`RESULT_EMBEDDED_SNAPSHOT_DIFFERS_FROM_INDEPENDENT_LEDGER`; (b) 전달 스냅샷을 `VERIFIED`로 변조 → `audit_pass=false`, `snapshot_consistent=false`, cross-check 차단; 정상 대조군 `audit_pass=true` | PASS |
| CB-04 | 원장 확인 불가·미제공 → 독립 감사 non-PASS | (a) DB 미존재 → `audit_pass=false`, `ledger_independently_verified=false`, `snapshot_consistent=true`, `ledger_error=LEDGER_DB_MISSING`; (b) `EXECUTION_NOT_FOUND`; (c) 스냅샷·원장 모두 없음(`LEDGER_COMPLETION_BINDING_MISSING`, `snapshot_consistent=false`); (d) DB `chmod 000` → `LEDGER_DB_UNREADABLE` — 모두 예외 없이 non-PASS | PASS |
| CB-05 | 실제 읽기 전용 저장소의 정상 원장 → 정상 조회 및 원본 무변경 | 비-WAL(`journal_mode=DELETE`, 헤더 `0101`) 및 WAL 헤더(`0202`) 사본 모두 `0555` 디렉터리·`0444` 파일에서 `found=true`, `integrity_ok=true`, `structure_ok=true`, `ledger_state=COMPLETED`, `ledger_files_unchanged=true`, `read_strategy=READ_ONLY_URI_MODE_RO_IMMUTABLE_1`; `consume(...)` `audit_pass=true`; 전후 파일 목록·SHA-256 동일(`-wal`/`-shm` 생성 0) | PASS |
| CB-06 | 필수 원장 구조 또는 메타데이터 누락 → 자동 생성·수리 없이 차단 | 4케이스 모두 차단: `MISSING_TRIGGER:ledger_events_no_delete`, `MISSING_TABLE:approval_consumption`, `MISSING_METADATA:schema_version`, `SCHEMA_VERSION_MISMATCH:3` → `structure_ok=false`, `found=false`, `audit_pass=false`, `ledger_independently_verified=false`, blocking `LEDGER_REQUIRED_STRUCTURE_MISSING`; 조회·소비 전후 DB 바이트·SHA·schema·내용 완전 동일(자동 복구 0) | PASS |
| CB-07 | 조회 전후 원장 내용·필수 구조 비교 → 감사 조회에 따른 변경 없음 | `consume`+`read` 전후 DB SHA-256 `0d4e7f00…e8fd` 동일, 파일 목록 `["ledger.db"]` 동일, 구조/내용 스냅샷 SHA 동일, sidecar before/after 모두 없음; 보충: 라이브 WAL(`-wal` 8,272B + `-shm`)에서 `READ_ONLY_SHADOW_COPY_WITH_WAL`/`shadow_copy_used=true` 정상 조회, 원본 db/`-wal`/`-shm` 무변경, 임시 섀도 잔여 0 | PASS |
| CB-08 | 증거 파일 읽기 실패 → 구조화된 non-PASS | `evidence.json` `chmod 000` → 예외 없이 `audit_pass=false`, `ledger_independently_verified=false`, `evidence_read_error=PermissionError:…`, `blocking_reasons=["EVIDENCE_READ_ERROR:PermissionError"]`; `read_bytes`에 `OSError(EIO)` 주입 → `EVIDENCE_READ_ERROR:OSError`; 권한 복구 후 대조군 `audit_pass=true` | PASS |
| CB-09 | 결과 파일 읽기 실패 → 구조화된 non-PASS | `result.json` `chmod 000` → `audit_pass=false`, `ledger_independently_verified=false`, `result_read_error=PermissionError:…`, `blocking_reasons=["RESULT_READ_ERROR:PermissionError"]`; `OSError(EIO)` 주입 → `RESULT_READ_ERROR:OSError`; 복구 후 대조군 `audit_pass=true` | PASS |
| CB-10 | 기존 정상·거부·미확인 소비 경로 → 기존 보장 유지 | 정상 독립 PASS `audit_pass=true`; 내장 단독 false(일관성 true); 증거 단독 false(`evidence_claimed_pass=true`, `evidence_self_valid=true`); `chain=false/null` false; 승인 ID 불일치·교차 실행·최종 판정 FAIL 모두 false; 원장 기록 전(`VERIFIED`, evidence SHA null) non-PASS(`LEDGER_NOT_COMPLETED`); `EXECUTION_UNCERTAIN` 1차 재개 `EXECUTION_UNCERTAIN/UNCONFIRMED` → 2차 재개 `RESUME_REFUSED`/`reverification.ok=true`/`UNCONFIRMED`, 소비 `audit_pass=false`, `ledger_state=EXECUTION_UNCERTAIN` | PASS |

### 2.2 명시적 계약 변경 2건 (`consumer-boundary-contract-change-log.json`)

`TCLOS-F01`에 따라 내장 스냅샷 단독 소비는 독립 감사 PASS가 아니게 되었고, 이와 직접 충돌하는 기존 기대값 **2건만** 명시적으로 변경했습니다(나머지 204건은 시험 ID·기대값 무수정). 제출자 기록상 승인: main agent steering — "추천안 그대로 확정 승인한다" (2026-12-29). `TCLOS-F01` / `CB-01` 핵심 불변조건은 완화하지 않았습니다.

| 시험 ID | 파일 | 종류 | 변경 전 (V2) | 변경 후 (V3) |
|---|---|---|---|---|
| `CONS-10` | `trust_closure_harness.py` | 기대값 변경 | `valid_embed = consume_audit_verdict(p, ev)`(ledger_path 없음) → `audit_pass is True`, `ledger_source == RESULT_EMBEDDED_LEDGER_SNAPSHOT` | `valid_embed` → `snapshot_consistent=True`, `ledger_independently_verified=False`, `audit_pass=False`(+`LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED`); `valid_ledger`(ledger_path) → `audit_pass=True`, `ledger_independently_verified=True`, `snapshot_consistent=True` |
| `ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN` | `elr1_remed_harness.py` | 시험 호출 1행 변경 | 823행 `good = EX07.consume_audit_verdict(p, ev)` (내장 스냅샷 → `audit_pass True` 기대) | 823행 `good = EX07.consume_audit_verdict(p, ev, ledger_path=wd / "ledger.db")` (독립 원장 대조 → `audit_pass True` 기대). 시험 ID·목적·나머지 단언 모두 동일 |

| 시험 ID | 파일 | 전후 SHA-256 · diff |
|---|---|---|
| `ELR1-F06-NORMAL...` | `elr1_remed_harness.py` | 전 `802030af6f38513b6f905fb8574ac2c594838e1e1ea2adfb6bc5c7948d0865f0` (r1-remed 원본) → 후 `3c03043397b3de3fa2069c22d8b9750b8f04ab64248b24414d516bd971598b59`; 823행 1행 변경(`diff_line_count=1`, 동일 줄 수) |

- **TC-12 처리**: r1-remed 원본과 바이트 동일 검사 7개 중 `elr1_remed_harness.py` 1건만 예외 분리했고, TC-12가 `diff_line_count == 1`, 동일 줄 수, 정확한 변경 문구, 전후 SHA-256 차이를 기계 검증합니다. 나머지 6개(`r1_compound_harness.py`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `ex04_execution_ledger.py`, `ex02_baseline_authorization.py`, `ex05_boundary_check.py`)는 r1-remed 원본과 **바이트 동일 true**입니다.
- **근거(왜 ELR1-F06도 계약 변경인가)**: 이 시험은 `ledger_path` 없이 내장 스냅샷 경로로 `audit_pass=True`를 기대하는 유일한 레거시 시험이었고(코드 전수 확인), `TCLOS-F01`을 엄격 적용하면 기대값이 성립하지 않습니다. 시험 목적("정상 PASS는 검증된 COMPLETED 증거 + chain strict True를 요구")은 독립 원장 대조 경로로 그대로 보존했습니다.
- **관련 GLOBAL 검사(제출 결과 전건 PASS)**: `GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-CONS10`, `GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-ELR1-F06`, `GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-LOG-WRITTEN`, `GLOBAL-LEGACY-206-REGRESSION-IDS-PRESENT-AND-PASS`

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **시험**: `test-results.json` — **224/224 PASS · 0 FAIL** (`summary.all_passed=true`, `failed_test_ids=[]`)
  - 그룹별: EX-01 7 · EX-02 5 · EX-03 5 · EX-04 7 · EX-05 2 · EX-06 7 · EX-07 2 · EX-08 18 · EX-09 18 · EX-10 4 · R1-COMPOUND 43 · ELR1-REMED 31 · TRUST-CLOSURE 45 · **CONSUMER-BOUNDARY 10(신규 `CB-01~10`)** · GLOBAL 20 — 전건 PASS
  - 기존 `206건` 회귀: `GLOBAL-LEGACY-206-REGRESSION-IDS-PRESENT-AND-PASS` — 레거시 206 ID 전부 존재·PASS(기대값 변경은 아래 계약 변경 2건뿐)
  - 기존 `157`(r1-remed)/`74`(v1.0.0) 핀: `GLOBAL-LEGACY-157-REGRESSION-IDS-PRESENT-AND-PASS` · `GLOBAL-V100-74-REGRESSION-IDS-PRESENT-AND-PASS` — PASS
  - Trust-Closure `CONS-01~10`·`TC-01~12`: `GLOBAL-TRUST-CLOSURE-CONS-TC-PRESENT-AND-PASS` · `GLOBAL-TRUST-CLOSURE-CONS-TC-ALL-PASS` — 22/22 PASS (`CONS-10`·`TC-12`는 위 2.2 계약 변경 반영)
  - 신규 `CONSUMER-BOUNDARY` 10건: `GLOBAL-CONSUMER-BOUNDARY-CB-PRESENT-AND-PASS` · `GLOBAL-CONSUMER-BOUNDARY-CB-ALL-PASS` — 10/10 PASS
- **교정 전 반례 재현 → 교정 후 PASS**: `pre-fix-consumer-boundary-repro.json` — `TCLOS-F01~03` 전건 **`pre-fix reproduced=true`** (3/3, `all_reproduced=true`), `trust-closure-01` 41파일 사본 실행 중 소스 SHA 불변(`copy_source_unchanged_during_repro=true`), `trust-closure-01` 원본 41파일 전후 해시 불변(`trust_closure_41_originals_unchanged=true`)
  - F01(교정 전): 내장 스냅샷 단독 `audit_pass=true`, `ledger_source=RESULT_EMBEDDED_LEDGER_SNAPSHOT`, 신규 분리 필드 부재; 실제 원장 `evidence_sha256`를 바꿔 스냅샷과 불일치시켜도 내장 단독 `audit_pass=true` 유지(DB 미조회), 같은 시점 `ledger_path` 소비는 `false`
  - F02(교정 전): `read_ledger_audit_binding()`이 `EX04.ExecutionLedger(db)` 호출; 누락 트리거(`ledger_events_no_delete`) 자동 재생성(전 파일 SHA 변경), 누락 `ledger_meta.schema_version` 자동 재삽입; `0444/0555` 읽기 전용 저장소의 정상 비-WAL 원장 조회는 `LedgerFailClosedError:…attempt to write a readonly database`로 실패
  - F03(교정 전): `evidence.json` `chmod 000` 시 `consume_audit_verdict()`가 미처리 `PermissionError`를 상위로 던짐; `result.json` `chmod 000`도 동일
- **동결 265파일 전/후 불변**: `frozen-265-unchanged-proof.json` — FROZEN_112 112 + V100_30 30 + R1_35 35 + TRACK_A_9 9 + R1_REMED_38 38 + **TRUST_CLOSURE_41 41** = 265파일 / 16,200,290B, aggregate SHA-256 `e06030d2618404a33cc9c61637eb65e3d1b9ddb1367c89881e9ac2ccbd73ea52` before = after, `changed=[]`·`missing=[]`·`added=[]`, `identical=true`; 동결 224 aggregate `52630a24fc2406cb343d14256bb4f037c673a5221cde9632d12dab885626b3b0`·동결 186 aggregate `6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066`·Trust-Closure 41 aggregate `2e187f1fd02b3c93d81161191c0177da50e1137e25eae62b175f80f2c7f97960` 모두 before==after==기존 핀
- **경계·자원**: `fixture_only=true`, `independent_execution=false`, `real_candidate_executed=false`; 실제 제품 `663건` 실행 0(`NOT_RUN`); 외부 쓰기/네트워크/설치 0; 추가 비용 정책 `$0`(계측 `UNOBSERVED(null)`으로 정직 표기); 전용 임시 루트 피크 `21파일 / 616,456B`(한도 30 / 50MB, 샘플러 12,083회), 완료 후 잔여 `0파일 / 0B`; 허용 루트 쓰기 474회 / 1,772,052B(`tmp_root` 466, `out_dir` 8), 거부된 허용 외 쓰기 시도 3회; 시험 시간 `62.15초`; 자동 재시도 0; `__pycache__`/`*.pyc` 0
- **EX-10 후속 초안**: `ex10-next-real-execution-approval-draft-trust-closure.json` — `draft_status=NOT_READY`, `overall_status=BLOCKED`, `no_execution_authorized=true`, `layer_version=1.3.0-consumer-boundary`, ELR1-F07 준비 게이트 5개 전부 `UNCONFIRMED`, `tr_gates_confirmed=0/5`, 고정 회귀 663건 `NOT_RUN` (승인 기록 아님)
- **직전 제출 대비 차이**: round 3의 `trust-closure/` 41파일은 커밋 `b5aa7983703e9d47f204ca32f420afd889edc62e`에 그대로 보존되어 있고, 이번 폴더에는 Consumer Boundary Closure 01 산출물 45파일만 새로 공개 게시합니다. `trust-closure-01` 원본과 바이트 동일한 20파일(스키마 5, `ex01`~`ex06`, `ex08_fault_harness`·`ex09_track_bc_bridge`·`ex10_approval_package`·`fixture_synthetic_child`·`r1_compound_harness`·`frozen_186_snapshot`·`frozen_224_snapshot`·`r1_remed_pre_fix_repro`·`trust_closure_pre_fix_repro`)도 포함되어 있으며, 신규 7파일(`00-CONSUMER-BOUNDARY-01-REPORT.md`, `consumer-boundary-contract-change-log.json`, `consumer_boundary_harness.py`, `consumer_boundary_pre_fix_repro.py`, `frozen-265-unchanged-proof.json`, `frozen_265_snapshot.py`, `pre-fix-consumer-boundary-repro.json`)이 추가되었습니다. 이전 라운드 산출물 3건(`00-TRUST-CLOSURE-01-REPORT.md`, `pre-fix-trust-closure-repro.json`, `frozen-224-unchanged-proof.json`)은 신규 폴더에서만 빠졌고 원본 `trust-closure-01` 폴더는 41파일 그대로 무수정입니다.

### 3.1 동결 265파일 무변경 증명 요약 (보고서 §6)

- 방법: 교정 착수 전 `frozen_265_snapshot.py --before`로 265파일 전체의 경로별 SHA-256 스냅샷을 임시 루트에 저장하고, 전체 시험 실행 직후 `run_all_tests.py` 안에서 `--after`(재산출) 대조(임시 스냅샷은 정리 단계에서 삭제, 증명 JSON만 보존).
- 전체 aggregate SHA-256: `e06030d2618404a33cc9c61637eb65e3d1b9ddb1367c89881e9ac2ccbd73ea52` (before == after), `identical=true`, `changed=[]`, `missing=[]`, `added=[]`, before/after 모두 265파일.
- 그룹: FROZEN_112 `112` · V100_30 `30` · R1_35 `35` · TRACK_A_9 `9` · R1_REMED_38 `38` · TRUST_CLOSURE_41 `41` = **265**. sub pin: 동결 224 `52630a24…6b3b0` · 동결 186 `6902d04b…8066` · Trust-Closure 41 `2e187f1f…7960` 모두 before==after==기존 핀.
- `/workspace/downloads/iaas-execution-layer-consumer-boundary-01/SHA256SUMS.txt` 재검증 `44/44 OK`, `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경.

### 3.2 정직 고지·미관측 7항목 (제출 보고서 §9 기준)

1. **읽기 전용 조회 전략의 한계**: `read_ledger_audit_binding()`은 `-wal`이 비어 있으면 `mode=ro&immutable=1`로 원본을 직접 읽는다(정상 완료 원장·시험 환경 경로, CB-05/CB-07 실측). 비어 있지 않은 `-wal`이 동시에 존재하면 자체 임시 루트 안 섀도 사본(`READ_ONLY_SHADOW_COPY_WITH_WAL`, CB-07 보충 시험에서 `-wal` 8,272B 실측)을 읽고 삭제한다. `immutable=1`은 원본을 변경할 수 없다고 선언하는 SQLite 모드이므로, 조회 중 다른 프로세스가 원장을 바꾸는 경우를 대비해 조회 전후 DB·WAL·SHM SHA-256 비교로 변경 감지 시 차단(`LEDGER_CHANGED_DURING_AUDIT_READ`)한다. 다만 OS 수준 파일시스템 잠금/스냅샷은 사용하지 않는다.
2. **계약 변경의 범위**: 내장 스냅샷 경로에서 `audit_pass=True`를 기대하던 기존 시험은 `CONS-10`과 `ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN` 2건뿐임을 코드 전수 확인했다(`consume_audit_verdict` 호출 전수 grep, 기대값 true는 이 2곳). 두 건 모두 `consumer-boundary-contract-change-log.json`에 전후 SHA-256·정확한 1행 diff·근거를 남겼고(`elr1_remed_harness.py` 802030af…→3c030433…, `diff_line_count=1`), `TCLOS-F01`/`CB-01` 불변조건은 완화하지 않았다. `TC-12`는 r1-remed 원본과 바이트 동일 검사 7개 중 `elr1_remed_harness.py` 1건만 예외 분리하고 나머지 6개(`r1_compound_harness.py`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `ex04_execution_ledger.py`, `ex02_baseline_authorization.py`, `ex05_boundary_check.py`)는 바이트 동일 true다.
3. **교정 전 재현의 사본 적응**: `trust-closure-01` 원본을 직접 쓰지 않기 위해 임시 루트 별도 사본에서 경로 상수만 적응해 교정 전 코드를 실행·import했다(`copy_source_unchanged_during_repro=true`, `trust_closure_41_originals_unchanged=true`).
4. **미관측**: OS 수준 전수 파일시스템 쓰기 감사와 실제 청구는 미관측(`null`)이다. 자식 프로세스 쓰기 강제는 `RLIMIT_FSIZE=0` 커널 강제이며 인앱 텔레메트리에 합산되지 않는다. 추가 과금 정책 한도 `$0`, 계측값은 `null (UNOBSERVED)`.
5. **실행 경계**: 합성 fixture 자식(`fixture_synthetic_child.py`)과 오류 주입만 실행했다. 실제 제품 663건은 한 번도 실행하지 않았고 `real_candidate_executed=false`, `independent_execution=false`, `fixture_only=true`다.
6. **EX-10 후속 초안**: `ex10-next-real-execution-approval-draft-trust-closure.json`/`01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md`는 `NOT_READY`/`BLOCKED`, 준비 게이트 5개 전부 `UNCONFIRMED`, `tr_gates_confirmed=0/5`, 고정 회귀 663건 `NOT_RUN`이며 `ex10_approval_package.py`는 무수정, 기존 출력 파일명 그대로 `layer_version=1.3.0-consumer-boundary`로 재생성했다.
7. **제출자 자체 대조에서 발견한 보고서 서술 오기 1건**: `00-CONSUMER-BOUNDARY-01-REPORT.md` §2 "변경 파일 목록"의 "바이트 동일 유지(21파일)" 표기는 실제 파일 바이트 대조 결과 **20파일**이다(스키마 5 + `ex01`~`ex06` 6 + `ex08_fault_harness`·`ex09_track_bc_bridge`·`ex10_approval_package`·`fixture_synthetic_child`·`r1_compound_harness`·`frozen_186_snapshot`·`frozen_224_snapshot`·`r1_remed_pre_fix_repro`·`trust_closure_pre_fix_repro` 9 = 20; 나머지는 소스 수정 6 + 재생성 11 + `SHA256SUMS.txt` + 신규 7 = 45). 동결 산출물 원문 바이트는 수정하지 않았고, 이 요청서에서 서술만 정정한다.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- `consumer-boundary/01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md`·`consumer-boundary/ex10-next-real-execution-approval-draft-trust-closure.json`은 **초안(`NOT_READY / BLOCKED`)** 이며 승인 기록이 아닙니다.
- 동결 265파일(224 + `trust-closure` 41)은 공개 게시하지 않았으며(이 폴더에는 Consumer Boundary 산출물 45파일만), `frozen-265-unchanged-proof.json`의 해시 증명만 제출합니다. 필요 시 `additional_material_requests`로 요청해 주세요.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.

---

## 5. 상세 검증 보고서 본문 원문 (`consumer-boundary/00-CONSUMER-BOUNDARY-01-REPORT.md` 바이트 그대로)

# 00 — IAAS 실행 계층 R1 Consumer Boundary Closure 01 (`TCLOS-F01~03`, `CB-01~10`) 교정 보고서

- 계층: `IAAS-EXECUTION-LAYER-CONSUMER-BOUNDARY` · 버전 `1.3.0-consumer-boundary`
- 산출물 경로: `/workspace/downloads/iaas-execution-layer-consumer-boundary-01/` (신규 폴더)
- 입력: Astra `IAAS-EL-R1-TRUST-CLOSURE-PILOT-003` 독립 재감사 (`Handover v11.8`, 커밋 `b5aa7983703e9d47f204ca32f420afd889edc62e`, 원문 `/workspace/iaas-interop/inbox/IAAS-EL-R1-TRUST-CLOSURE-PILOT-003/reply-raw.txt`)의 `TCLOS-F01~03` + `CB-01~10`
- 기준 사본: `/workspace/downloads/iaas-execution-layer-trust-closure-01/` 41파일 (v1.2.1-trust-closure, 바이트 무수정 · 아래 6절 동결 265 증명)
- 실행 환경: `python3 -I -B -S`(Python 3.12.16), `shell=False`, 임시 루트 `/workspace/.tmp/iaas_consumer_boundary_01/` (종료 시 `0파일 / 0B`), `__pycache__`/`.pyc` 생성 0
- 안전 경계: `fixture_only=true` · `independent_execution=false` · `real_candidate_executed=false` · 실제 제품 663건 독립 실행 `NOT_RUN` · TR-GATE `0/5` · EX-10 준비 게이트 5개 `UNCONFIRMED` · `NOT_READY / BLOCKED` · 비용 `$0`(추가 과금 미관측 `null`) · GitHub 업로드 없음(메인에서 완료 보고 후 자동 게시)

---

## 1. 결과 요약

| 필수 게이트 | 결과 | 증거 |
|---|---|---|
| 교정 전 사본(`trust-closure-01` 41파일)에서 `TCLOS-F01~03` 재현 | **3/3 재현** (`all_reproduced=true`) | `pre-fix-consumer-boundary-repro.json` |
| 신규 `CB-01~10` | **10/10 PASS, 0 FAIL** | `test-results.json` → `CONSUMER-BOUNDARY` 10/10, `GLOBAL-CONSUMER-BOUNDARY-CB-ALL-PASS` |
| 기존 206건 회귀 | **206/206 ID 존재·PASS, 누락 0·실패 0** | `GLOBAL-LEGACY-206-REGRESSION-IDS-PRESENT-AND-PASS` |
| 기존 157(r1-remed) 회귀 / v1.0.0 74건 핀 | **157/157 PASS / 74/74 PASS** | `GLOBAL-LEGACY-157-...`, `GLOBAL-V100-74-...` |
| 기존 Trust-Closure `CONS-01~10`·`TC-01~12` | **22/22 PASS** (`CONS-10`는 명시적 계약 변경, 아래 3절) | `GLOBAL-TRUST-CLOSURE-CONS-TC-ALL-PASS` |
| 전체 기계시험 | **224/224 PASS, 0 FAIL** (`all_passed=true`) | `test-results.json` `summary` |
| 명시적 계약 변경 기록 | **2건**(`CONS-10`, `ELR1-F06-NORMAL...`) — 전후 SHA-256·1행 diff·근거 | `consumer-boundary-contract-change-log.json` |
| 동결 **265파일**(224 + 41) 전후 무변경 | **before == after, changed/missing/added 0/0/0** | `frozen-265-unchanged-proof.json` (`GLOBAL-FROZEN-265-UNCHANGED`) |
| 동결 224 서브 aggregate 기존 핀 일치 | `52630a24fc2406cb343d14256bb4f037c673a5221cde9632d12dab885626b3b0` | `GLOBAL-FROZEN-224-UNCHANGED` |
| 동결 186 서브 aggregate 기존 핀 일치 | `6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066` | `GLOBAL-FROZEN-186-UNCHANGED` |
| Trust-Closure 41 aggregate | `2e187f1fd02b3c93d81161191c0177da50e1137e25eae62b175f80f2c7f97960` (전후 동일) | `GLOBAL-FROZEN-TRUST-CLOSURE-41-UNCHANGED` |
| `/workspace/dart` HEAD 무변경 | `2d06f5234018261301610ca72474a69fda299223` (`D-03` 무관) | `git rev-parse HEAD` |
| 임시 루트 정리 | **0파일 / 0B** | `resource-usage.json` `cleanup_remaining`, `GLOBAL-TEMP-CLEANUP-ZERO` |
| 임시 피크 한도(30파일 / 50MB) | **21파일 / 616,456B** (한도 이내, 12,083회 샘플링) | `resource-usage.json` `peak_observed`, `GLOBAL-TEMP-PEAK-LIMITS` |
| 실행 시간(한도 300s) | **62.15s** | `GLOBAL-DURATION-300S` |
| 자기 제외 비순환 `SHA256SUMS.txt` | **44파일 전건 `OK`** (`sha256sum -c`) | `SHA256SUMS.txt` |

### 시험 그룹별 집계 (`test-results.json`)

| 그룹 | 총계 / PASS | 비고 |
|---|---|---|
| EX-01 / 02 / 03 / 04 / 05 / 06 / 07 / 08 / 09 / 10 | 7 / 5 / 5 / 7 / 2 / 7 / 2 / 18 / 18 / 4 — 전건 PASS | v1.0.0·R1 기존 계보 유지 |
| R1-COMPOUND | 43 / 43 | 동결 원문 그대로 |
| ELR1-REMED | 31 / 31 | `elr1_remed_harness.py` 1행 계약 변경(3절) 외 원문 그대로 |
| TRUST-CLOSURE | 45 / 45 | `CONS-01~10`, `TC-01~12`, `REMED-F01~F07-*` (`CONS-10`·`TC-12`는 3절 계약 변경) |
| **CONSUMER-BOUNDARY (신규)** | **10 / 10** | `CB-01~10` |
| GLOBAL | 20 / 20 | 기존 12건 유지 + 신규 8건(265/41 동결, CB 존재·전건 PASS, 206 회귀, 계약 변경 3건) |

---

## 2. `TCLOS-F01~03` 교정 내역 (최소 변경 원칙)

### `TCLOS-F01` (Critical) — 내장 원장 스냅샷과 독립 원장 검증의 엄격한 분리 (`ex07_evidence.py`, `ex08_pipeline.py`)
- 계약 ID를 `IAAS-VERDICT-CONSUMPTION-CONTRACT-TRUST-CLOSURE-V2` → **`IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3`**로 올리고 `concepts`에 5개 의미를 명시했다:
  - `evidence_claimed_pass`: 증거 객체가 자기 `verdicts.final_trust_verdict == 'PASS'` 주장
  - `evidence_self_valid`: 증거 객체가 전용 검증기(attestation 포함)를 지금 통과
  - `snapshot_consistent`: 결과에 **내장된** `ledger_audit_binding` 스냅샷 기준으로 결과·증거·식별·SHA·판정이 상호 일치(내부 일관성)
  - `ledger_independently_verified`: **읽기 전용 별도 원장 DB 독립 재조회(`LEDGER_DB_READ`)**로 원장 완료·전이·증거/결과 SHA·식별 결속이 모두 일치
  - `audit_pass`: `ledger_independently_verified` AND 증거 영속·검증 AND `evidence_chain_valid` strict bool True AND 최종 판정 일치 PASS
- `consume_audit_verdict()`를 단일 평가기 `_consume_eval()` 기반으로 재구성해, 같은 결속 검사(원장 필수 필드·증거 파일 단일 읽기 SHA·증거 자가 검증·chain strict bool·ID 일치·결과 파일 SHA·7단 판정 일치)를 ① 내장 스냅샷과 ② DB 재조회 원장 각각에 대해 독립 수행한다.
  - `ledger_path` **미지정(내장 스냅샷 전용, `RESULT_EMBEDDED_LEDGER_SNAPSHOT`)**: `snapshot_consistent=True` 가능하나 **`ledger_independently_verified=False`, `audit_pass=False` 강제**. `blocking_reasons`에 `LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED` 추가.
  - `ledger_path` **지정(`LEDGER_DB_READ`)**: 읽기 전용 독립 재조회가 성공(발견·무결성·필수 구조·파일 무변경)하고 모든 결속이 일치할 때만 `ledger_independently_verified=True`; 전체 차단 사유가 없을 때만 `audit_pass=True`.
  - 내장 스냅샷은 `snapshot_consistent` 계산에만 쓰고, `ledger_path`가 함께 주어지면 내장 스냅샷의 12개 원장 필드를 DB 재조회 값과 교차 확인해 불일치 시 `RESULT_EMBEDDED_SNAPSHOT_DIFFERS_FROM_INDEPENDENT_LEDGER`로 차단(CB-03).
- `ex08_pipeline.py` 최소 변경(출력 계약만): 결과 JSON에 `ledger_audit_binding_scope = "RESULT_EMBEDDED_SNAPSHOT_CONSISTENCY_ONLY_NOT_INDEPENDENT_AUDIT_VERIFICATION"`, `audit_pass_requires_independent_ledger_read = true`, 내장 `ledger_audit_binding.binding_role = "RESULT_EMBEDDED_SNAPSHOT_CONSISTENCY_ONLY_NOT_INDEPENDENT_LEDGER_READ"`를 추가하고 `result_contract_compact()`에 `audit_pass_requires`/`embedded_snapshot_only_yields`를 명시. 결과 JSON 생성·판정 로직 자체는 변경 없음.
- `CONS-10` 기대값 변경은 숨기지 않고 `consumer-boundary-contract-change-log.json`에 명시 기록(3절).

### `TCLOS-F02` (High) — 순수 읽기 전용 원장 재조회 (`ex07_evidence.py`)
- `read_ledger_audit_binding()`에서 `ex04_execution_ledger.ExecutionLedger`(쓰기 가능 생성자) 호출을 **완전히 제거**하고 `sqlite3` 직접 연결로 재작성했다.
  - URI `file:<path>?mode=ro&immutable=1` + `PRAGMA query_only=ON`. `-wal` 사이드카가 없거나 0바이트이면 이 경로를 쓴다(⇒ SQLite가 원장 옆에 `-shm`/`-wal`을 만들지 않고, `0444` 파일/`0555` 디렉터리에서도 정상 조회). 비어 있지 않은 `-wal`이 있는 라이브 WAL 상황에서는 원본 디렉터리를 건드리지 않도록 자체 임시 루트 안에 db+wal **섀도 사본**을 만들어 `mode=ro`로 읽고 즉시 삭제한다(`READ_ONLY_SHADOW_COPY_WITH_WAL`, CB-07 보충 시험에서 `-wal` 8,272B 상태로 실측).
  - 스키마 생성·마이그레이션·`journal_mode` 변경·트리거 생성·메타데이터 `INSERT OR IGNORE` **전무**. 실행하는 SQL은 `PRAGMA query_only/integrity_check/table_info`와 `SELECT`뿐.
  - 필수 구조를 읽기 전용으로 검사: 테이블 5개(`ledger_meta`, `executions`, `approval_consumption`, `state_transitions`, `ledger_events`), 트리거 4개(`state_transitions_no_update/no_delete`, `ledger_events_no_update/no_delete`), 필수 컬럼, `ledger_meta.schema_version == "2"`. 누락/불일치는 자동 수리 없이 `LEDGER_REQUIRED_STRUCTURE_MISSING:<상세>` + `structure_issues`로 반환.
  - 조회 전후 원장 파일(db 및 `-wal`/`-shm` 존재·바이트·SHA-256)을 비교해 `db_sha256_before/after`, `db_file_unchanged`, `sidecar_files_unchanged`, `ledger_files_unchanged` 기록. 조회 중 변경 감지 시 `LEDGER_CHANGED_DURING_AUDIT_READ` 차단.
  - 원장 DB 미존재/읽기 불가/손상/실행 미발견은 모두 예외 없이 구조화된 `error`(`LEDGER_DB_MISSING`, `LEDGER_DB_UNREADABLE`, `LEDGER_INTEGRITY_CHECK_FAILED`, `EXECUTION_NOT_FOUND`, …)와 함께 `found=False`로 fail-closed.

### `TCLOS-F03` (Medium) — 증거·결과 파일 읽기 실패의 구조화 차단 (`ex07_evidence.py`)
- `consume_audit_verdict()`의 증거 파일·결과 파일 `is_file()`/`read_bytes()` 구간을 `OSError`(하위 `PermissionError` 포함) `try/except`로 감싸 **예외를 상위로 던지지 않는다**.
- 실패 시 `audit_pass=False`, `ledger_independently_verified=False`, `blocking_reasons`에 `EVIDENCE_READ_ERROR:<ExcType>` 또는 `RESULT_READ_ERROR:<ExcType>`, 출력 필드 `evidence_read_error`/`result_read_error`에 `"<ExcType>:<메시지>"` 기록. 원장 읽기 실패도 위 F02의 구조화 오류 + `LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND`로 반환한다.

### 변경 파일 목록 (신규 폴더 기준, 기준 사본 `trust-closure-01` 대비)
- **소스 수정(6파일)**: `iaas_exec_common.py`(계층 ID/버전/OUT_DIR/TMP_ROOT), `ex07_evidence.py`(F01·F02·F03 핵심), `ex08_pipeline.py`(출력 계약 필드만), `trust_closure_harness.py`(CONS-10 계약 변경 + TC-12 1파일 예외 검증), `elr1_remed_harness.py`(1행: 823행 `ledger_path=wd / "ledger.db"`만 추가), `run_all_tests.py`(CB 그룹·206 회귀·265 동결·계약 변경 검사/로그).
- **신규 추가(7파일)**: `consumer_boundary_harness.py`(CB-01~10), `consumer_boundary_pre_fix_repro.py`, `frozen_265_snapshot.py`, `00-CONSUMER-BOUNDARY-01-REPORT.md`, `pre-fix-consumer-boundary-repro.json`, `frozen-265-unchanged-proof.json`, `consumer-boundary-contract-change-log.json`
- **실행으로 재생성(11파일)**: `test-results.json`, `resource-usage.json`, `observation-metrics.json`, `frozen-baseline-142-sha256.json`, `el08-readonly-analysis.json`, `ex08-fault-matrix-results.json`, `ex09-track-bc-bridge-results.json`, `evidence-sample-fixture-normal.json`, `evidence-sample-execution-uncertain.json`, `ex10-next-real-execution-approval-draft-trust-closure.json`, `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` (EX-10 도구 `ex10_approval_package.py`는 무수정이며 기존 출력 파일명 그대로 `layer_version=1.3.0-consumer-boundary`로 재생성, `NOT_READY/BLOCKED` 유지).
- **바이트 동일 유지(21파일)**: 스키마 5종, `ex01`~`ex06`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `ex10_approval_package.py`, `fixture_synthetic_child.py`, `r1_compound_harness.py`, `frozen_186_snapshot.py`, `frozen_224_snapshot.py`, `r1_remed_pre_fix_repro.py`, `trust_closure_pre_fix_repro.py` 등.
- **신규 폴더에서만 제거한 전 라운드 산출물(3파일)**: `00-TRUST-CLOSURE-01-REPORT.md`, `pre-fix-trust-closure-repro.json`, `frozen-224-unchanged-proof.json` (원본 `trust-closure-01` 폴더는 41파일 그대로 무수정).
- 신규 대규모 계층 없음: `ex06_supervisor.py`, Runtime, Adapter, Durable Mailbox, E2E, Track B/C, `ex04_execution_ledger.py` 등 기존 동결/보존 도구 무수정.

---

## 3. 명시적 계약 변경 기록 (`consumer-boundary-contract-change-log.json`)

`TCLOS-F01`에 따라 내장 스냅샷 단독 소비는 독립 감사 PASS가 아니게 되었고, 이와 직접 충돌하는 기존 기대값 **2건만** 명시적으로 변경했다(나머지 204건은 시험 ID·기대값 무수정). 승인: main agent steering — "추천안 그대로 확정 승인한다" (2026-12-29). `TCLOS-F01` / `CB-01` 핵심 불변조건은 완화하지 않았다.

| 시험 ID | 파일 | 종류 | 변경 전(V2) | 변경 후(V3) |
|---|---|---|---|---|
| `CONS-10` | `trust_closure_harness.py` | 기대값 변경 | `valid_embed = consume_audit_verdict(p, ev)`(ledger_path 없음) → `audit_pass is True`, `ledger_source == RESULT_EMBEDDED_LEDGER_SNAPSHOT` | `valid_embed` → `snapshot_consistent=True, ledger_independently_verified=False, audit_pass=False`(+`LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED`); `valid_ledger`(ledger_path) → `audit_pass=True, ledger_independently_verified=True, snapshot_consistent=True` |
| `ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN` | `elr1_remed_harness.py` | 시험 호출 1행 변경 | 823행 `good = EX07.consume_audit_verdict(p, ev)` (내장 스냅샷 → `audit_pass True` 기대) | 823행 `good = EX07.consume_audit_verdict(p, ev, ledger_path=wd / "ledger.db")` (독립 원장 대조 → `audit_pass True` 기대). 시험 ID·목적·나머지 단언 모두 동일 |
| — 전후 SHA-256 | `elr1_remed_harness.py` | — | `802030af6f38513b6f905fb8574ac2c594838e1e1ea2adfb6bc5c7948d0865f0` (r1-remed 원본) | `3c03043397b3de3fa2069c22d8b9750b8f04ab64248b24414d516bd971598b59` |
| — 정확한 diff | — | — | 823행 원본: `good = EX07.consume_audit_verdict(p, ev)` | 823행 현재: `good = EX07.consume_audit_verdict(p, ev, ledger_path=wd / "ledger.db")` (`diff_line_count=1`, 동일 줄 수) |

- **TC-12 처리**: r1-remed 원본과 바이트 동일 검사 7개 중 `elr1_remed_harness.py` 1건만 예외 분리했고, TC-12가 `diff_line_count == 1`, 동일 줄 수, 정확한 변경 문구, 전후 SHA-256 차이를 기계 검증한다. 나머지 6개(`r1_compound_harness.py`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `ex04_execution_ledger.py`, `ex02_baseline_authorization.py`, `ex05_boundary_check.py`)는 r1-remed 원본과 **바이트 동일 true**.
- 근거(왜 ELR1-F06도 계약 변경인가): 이 시험은 `ledger_path` 없이 내장 스냅샷 경로로 `audit_pass=True`를 기대하는 유일한 레거시 시험이었고(코드 전수 확인), `TCLOS-F01`을 엄격 적용하면 기대값이 성립하지 않는다. 시험 목적("정상 PASS는 검증된 COMPLETED 증거 + chain strict True를 요구")은 독립 원장 대조 경로로 그대로 보존했다.
- 관련 GLOBAL 검사(전건 PASS): `GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-CONS10`, `GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-ELR1-F06`, `GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-LOG-WRITTEN`, `GLOBAL-LEGACY-206-REGRESSION-IDS-PRESENT-AND-PASS`.

---

## 4. 신규 시험 `CB-01~10` (10/10 PASS)

| ID | 검증 조건 | 실측 결과 | 판정 |
|---|---|---|---|
| CB-01 | 정상 내장 스냅샷만 존재 | `consume(p, ev)` → `snapshot_consistent=true`, `ledger_independently_verified=false`, `audit_pass=false`, `ledger_source=RESULT_EMBEDDED_LEDGER_SNAPSHOT`, `blocking_reasons=["LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED"]`, `evidence_claimed_pass=true`, `evidence_self_valid=true`, 결과 JSON `ledger_audit_binding_scope` 확인 | PASS |
| CB-02 | 신뢰 가능한 실제 원장 + 전체 결속 일치 | `consume(p, ev, ledger_path)` → `audit_pass=true`, `ledger_independently_verified=true`, `snapshot_consistent=true`, `ledger_source=LEDGER_DB_READ`, `ledger_read_strategy=READ_ONLY_URI_MODE_RO_IMMUTABLE_1`, `ledger_integrity_ok=true`, `ledger_structure_ok=true`, `ledger_files_unchanged=true`, `blocking_reasons=[]`; `evidence_obj` 생략 호출도 `audit_pass=true` | PASS |
| CB-03 | 전달 스냅샷 vs 독립 원장 불일치 | (a) 원장 사본의 `evidence_sha256` 변경 → `audit_pass=false, ledger_independently_verified=false, snapshot_consistent=true`, blocking `EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER`+`RESULT_EMBEDDED_SNAPSHOT_DIFFERS_FROM_INDEPENDENT_LEDGER`; (b) 전달 스냅샷을 `VERIFIED`로 변조 → `audit_pass=false, snapshot_consistent=false`, cross-check 차단. 정상 대조군 `audit_pass=true` | PASS |
| CB-04 | 원장 확인 불가·미제공 | (a) DB 미존재 → `audit_pass=false, ledger_independently_verified=false, snapshot_consistent=true, ledger_error=LEDGER_DB_MISSING`; (b) 실행 미발견(`EXECUTION_NOT_FOUND`); (c) 스냅샷·원장 모두 없음(`LEDGER_COMPLETION_BINDING_MISSING`, `snapshot_consistent=false`); (d) DB chmod 000 → `LEDGER_DB_UNREADABLE` — 모두 예외 없이 non-PASS | PASS |
| CB-05 | 실제 읽기 전용(`0444`/`0555`) 정상 원장 | 비-WAL(`journal_mode=DELETE`, 헤더 `0101`) 및 WAL 헤더(`0202`) 사본 모두 0555 디렉터리·0444 파일에서 `found=true, integrity_ok=true, structure_ok=true, ledger_state=COMPLETED, ledger_files_unchanged=true, read_strategy=READ_ONLY_URI_MODE_RO_IMMUTABLE_1`; `consume(...)` `audit_pass=true`; 전후 파일 목록·SHA-256 동일(`-wal`/`-shm` 생성 0) | PASS |
| CB-06 | 필수 원장 구조/메타데이터 누락 → 자동 생성·수리 없이 차단 | 4케이스 모두 차단: `MISSING_TRIGGER:ledger_events_no_delete`, `MISSING_TABLE:approval_consumption`, `MISSING_METADATA:schema_version`, `SCHEMA_VERSION_MISMATCH:3` → `structure_ok=false, found=false, audit_pass=false, ledger_independently_verified=false`, blocking `LEDGER_REQUIRED_STRUCTURE_MISSING`; 조회·소비 전후 DB 바이트·SHA·schema·내용 **완전 동일**(자동 복구 0) | PASS |
| CB-07 | 조회 전후 원장 내용·필수 구조·바이트 SHA-256 무변경 | `consume`+`read` 전후 DB SHA-256 `0d4e7f00…e8fd` 동일, 파일 목록 `["ledger.db"]` 동일, 구조/내용 스냅샷 SHA 동일, sidecar before/after 모두 없음. 보충: 라이브 WAL(`-wal` 8,272B + `-shm` 존재) 상태에서 `READ_ONLY_SHADOW_COPY_WITH_WAL`/`shadow_copy_used=true`로 정상 조회, 원본 db/`-wal`/`-shm` 파일 상태 무변경, 임시 섀도 잔여 0 | PASS |
| CB-08 | 증거 파일 읽기 실패 → 구조화 non-PASS | `evidence.json` chmod 000 → 예외 없이 `audit_pass=false, ledger_independently_verified=false, evidence_read_error=PermissionError:…, blocking_reasons=["EVIDENCE_READ_ERROR:PermissionError"]`; `read_bytes`에 `OSError(EIO)` 주입 → `EVIDENCE_READ_ERROR:OSError`; 권한 복구 후 대조군 `audit_pass=true` | PASS |
| CB-09 | 결과 파일 읽기 실패 → 구조화 non-PASS | `result.json` chmod 000 → `audit_pass=false, ledger_independently_verified=false, result_read_error=PermissionError:…, blocking_reasons=["RESULT_READ_ERROR:PermissionError"]`; `OSError(EIO)` 주입 → `RESULT_READ_ERROR:OSError`; 복구 후 대조군 `audit_pass=true` | PASS |
| CB-10 | 기존 정상·거부·미확인 소비 경로 보장 유지 | 정상 독립 PASS `audit_pass=true`; 내장 단독 false(일관성 true); 증거 단독 false(`evidence_claimed_pass=true`, `evidence_self_valid=true`); `chain=false/null` false; 승인 ID 불일치·교차 실행·최종 판정 FAIL 모두 false; 원장 기록 전(`VERIFIED`, evidence SHA null) non-PASS(`LEDGER_NOT_COMPLETED`); `EXECUTION_UNCERTAIN` 1차 재개 `EXECUTION_UNCERTAIN/UNCONFIRMED` → 2차 재개 `RESUME_REFUSED`/`reverification.ok=true`/`UNCONFIRMED`, 소비 `audit_pass=false, ledger_state=EXECUTION_UNCERTAIN` | PASS |

---

## 5. 교정 전 재현 (`pre-fix-consumer-boundary-repro.json`)

- 방법: `trust-closure-01` 41파일을 임시 루트 별도 사본(`prefix_copy`)으로 바이트 복사하고 사본의 `iaas_exec_common.py` 경로 상수 2개(`OUT_DIR`, `TMP_ROOT`)와 `fixture_synthetic_child.py` 쓰기 경로 상수 1개만 적응해 교정 전 코드를 실제 실행·import했다(`copy_source_unchanged_during_repro=true`, `trust_closure_41_originals_unchanged=true`, 원본 41파일 전후 hash 동일).
- 결과: **`TCLOS-F01`~`TCLOS-F03` 전부 `reproduced=true`** (`reproduced_count=3`, `all_reproduced=true`)

| 항목 | 교정 전 실측(원문 기록) | 교정 후 대응 |
|---|---|---|
| TCLOS-F01 | 정상 완료 실행에서 `consume(p, ev)`(내장 스냅샷 단독) `audit_pass=true`, `ledger_source=RESULT_EMBEDDED_LEDGER_SNAPSHOT`; `snapshot_consistent`/`ledger_independently_verified` 필드 부재; 실제 원장 `evidence_sha256`를 바꿔 스냅샷과 불일치시켜도 `audit_pass=true` 유지(DB 미조회), 같은 시점 `ledger_path` 소비는 `false` | CB-01(내장 단독 false·일관성 true), CB-02(독립 원장 true), CB-03(불일치 차단), CONS-10 |
| TCLOS-F02 | `read_ledger_audit_binding()` 소스가 `ledger = EX04.ExecutionLedger(db)` 호출; 누락 트리거(`ledger_events_no_delete`)를 **자동 재생성**(전 파일 SHA 변경 `10a8ce…`→`315827…`), 누락 `ledger_meta.schema_version` **자동 재삽입**; `0444/0555` 읽기 전용 저장소의 정상 비-WAL 원장 조회는 `LedgerFailClosedError:…attempt to write a readonly database`로 실패 | CB-05(0444/0555 정상 조회), CB-06(자동 수리 없이 차단·DB 무변경), CB-07(전후 무변경) |
| TCLOS-F03 | `evidence.json` chmod 000 시 `consume_audit_verdict()`가 **미처리 `PermissionError`를 상위로 던짐**; `result.json` chmod 000 시도 동일하게 **미처리 `PermissionError`** (구조화된 반환 없음) | CB-08/CB-09(구조화된 `audit_pass=false` + `EVIDENCE_READ_ERROR:`/`RESULT_READ_ERROR:`) |

---

## 6. 동결 265파일 무변경 증명 (`frozen-265-unchanged-proof.json`)

- 방법: 교정 착수 전 `frozen_265_snapshot.py --before`로 265파일 전체 경로별 SHA-256 스냅샷을 임시 루트에 저장하고, 전체 시험 실행 직후 `run_all_tests.py` 안에서 `--after`(재산출) 대조. 임시 스냅샷은 정리 단계에서 삭제, 증명 JSON만 보존.
- **전체 aggregate SHA-256: `e06030d2618404a33cc9c61637eb65e3d1b9ddb1367c89881e9ac2ccbd73ea52` (before == after)**, `identical=true`, `changed=[]`, `missing=[]`, `added=[]`, before/after 모두 265파일 / 16,200,290B.

| 그룹 | 파일 수 | 바이트 | aggregate SHA-256 |
|---|---:|---:|---|
| FROZEN_112 (v1.0.0 초기 동결: 제품 68 + 도구 44) | 112 | 12,050,981 | `708d637bc22842488423ad32de2ef284cfaa1f115fbf8ffdb366f1d380d00537` |
| V100_30 (`iaas-execution-layer-01/`) | 30 | 533,408 | `773f7a6ffa25010a7eacd8a4cbf6d6965f220d9248f6b7a29e76eb6479d956b9` |
| R1_35 (`iaas-execution-layer-r1/`) | 35 | 982,029 | `4648cac97f100d85ddf8e84b1c6db16f6c407d134d4c9284830868b0fbf24e3f` |
| TRACK_A_9 (`iaas-track-a-early-interop-20261228/`) | 9 | 129,460 | `5600169b736e69427b88508e06476977be1be9427cf4ccba03cb10f8407bf56e` |
| R1_REMED_38 (`iaas-execution-layer-r1-remed/`) | 38 | 1,119,025 | `978a19642ae88df6c81a82d4d8b3c4ff5bd13cb2ded3dde6527c4c714b4fc912` |
| **TRUST_CLOSURE_41 (`iaas-execution-layer-trust-closure-01/`)** | **41** | **1,385,387** | `2e187f1fd02b3c93d81161191c0177da50e1137e25eae62b175f80f2c7f97960` |
| **합계** | **265** | **16,200,290** | `e06030d2…ea52` |

- 서브 핀 일치: 동결 224 aggregate `52630a24fc2406cb343d14256bb4f037c673a5221cde9632d12dab885626b3b0` (before==after==기존 핀), 동결 186 aggregate `6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066` (before==after==기존 핀), Trust-Closure 41 aggregate `2e187f1f…7960` (before==after==신규 핀).
- 교정 작업·시험·재현은 전부 신규 폴더(`iaas-execution-layer-consumer-boundary-01/`)와 임시 루트에서만 수행했으며, 동결 폴더 265파일은 열람(읽기) 외 어떤 쓰기도 하지 않았다.

---

## 7. 자원·관측 (`resource-usage.json`, `observation-metrics.json`)

| 항목 | 한도 | 관측값 | 관측 방법 / 한계 |
|---|---|---|---|
| 임시 파일 피크 | 30 | **21** | 인프로세스 샘플러 스레드 5ms 간격 12,083회 샘플링(연속 관측 아님) |
| 임시 바이트 피크 | 50,000,000B | **616,456B** | 동일 샘플러 |
| 정리 후 잔여 | 0 | **0파일 / 0B** | 종료 후 자체 임시 루트 전체 순회 |
| 실행 시간 | 300s | **62.15s** | 단조 시계 |
| 자동 재시도 | 0 | **0** | 인프로세스 카운터(재시도 코드 경로 없음) |
| 허용 루트 쓰기 | — | 474회 / 1,772,052B (`tmp_root` 466, `out_dir` 8) | 자체 쓰기 래퍼 카운터(프로세스 내부만; 자식 프로세스 쓰기는 RLIMIT_FSIZE=0 커널 강제로 별도) |
| 거부된 허용 외 쓰기 시도 | — | 3 | 쓰기 래퍼가 `WriteBoundaryError` 발생시킨 횟수 (`/tmp/...`, `/workspace/...` 프로브) |
| **OS 수준 허용 외 쓰기 전수 관측** | — | **`null` (UNOBSERVED)** | 오프라인 환경에 OS 전수 파일시스템 감사 없음 — 자체 래퍼 카운터만 존재. 숨기지 않고 미관측으로 표기 |
| **추가 과금** | 0원 | **`null` (UNOBSERVED)** | 오프라인·청구 피드 없음. 비용 `$0`은 정책 한도이며 계측값은 미관측 |

- `resource-usage.json`의 모든 관측 항목은 `policy_limit / observed_value / observation_method / coverage` 4필드를 갖추며 `unobserved_items`에 `additional_charge_microusd`, `outside_allowed_roots_writes(OS_LEVEL_FULL_FS_AUDIT)`를 명시(`GLOBAL-OBSERVATION-STRUCTURED-NULL-UNOBSERVED` PASS).

---

## 8. 재현 방법

```
cd /workspace/downloads/iaas-execution-layer-consumer-boundary-01
python3 -I -B -S frozen_265_snapshot.py --before     # 동결 265 전 스냅샷 (임시 루트)
python3 -I -B -S run_all_tests.py                    # 224 시험 → test-results.json, proof, resource, 계약 변경 로그
python3 -I -B -S consumer_boundary_pre_fix_repro.py --out pre-fix-consumer-boundary-repro.json
sha256sum -c SHA256SUMS.txt                          # 44파일 전건 OK
```
- `run_all_tests.py`는 종료 시 임시 루트를 스스로 정리한다(잔여 0). `consumer_boundary_pre_fix_repro.py`도 자신의 사본·작업 디렉터리를 정리한다.
- 재실행 시 `frozen_265_snapshot.py --before`를 먼저 다시 찍어야 `frozen-265-unchanged-proof.json`이 갱신된다(정리 단계에서 before 스냅샷이 삭제되기 때문).

---

## 9. 안전 경계·정직 고지 / 미관측 항목

- **실행 경계**: 합성 fixture 자식(`fixture_synthetic_child.py`)과 오류 주입만 실행했다. 실제 제품 663건은 한 번도 실행하지 않았고 `real_candidate_executed=false`, `independent_execution=false`, `fixture_only=true`다.
- **EX-10 후속 초안**: `ex10-next-real-execution-approval-draft-trust-closure.json` / `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` — `draft_status=NOT_READY`, `overall_status=BLOCKED`, `fixed_regression_total=663`, 준비 게이트 5개 전부 `UNCONFIRMED`(`not_ready_reasons` 5건), `tr_gates_confirmed=0/5`(TR-GATE-02는 `PARTIAL_FIXTURE_ONLY`, 나머지 4개 `NOT_READY_UNCONFIRMED`), 고정 회귀 663건 `NOT_RUN`. `ex10_approval_package.py`는 무수정이며 기존 출력 파일명 그대로다.
- **읽기 전용 조회 전략의 한계(정직 고지)**: `read_ledger_audit_binding()`은 `-wal`이 비어 있으면 `mode=ro&immutable=1`로 원본을 직접 읽는다(테스트 환경·정상 완료 원장 모두 이 경로, CB-05/CB-07 실측). 비어 있지 않은 `-wal`이 동시에 존재하면 자체 임시 루트 안 섀도 사본(`READ_ONLY_SHADOW_COPY_WITH_WAL`)을 읽는다(CB-07 보충 시험에서 라이브 WAL 8,272B로 실측). `immutable=1`은 원본을 변경할 수 없다고 선언하는 SQLite 모드이므로, 조회 중 다른 프로세스가 원장을 바꾸는 경우를 대비해 조회 전후 DB·WAL·SHM SHA-256 비교로 변경 감지 시 차단(`LEDGER_CHANGED_DURING_AUDIT_READ`)하도록 했다. 다만 OS 수준 파일시스템 잠금/스냅샷은 사용하지 않는다.
- **계약 변경의 범위**: 내장 스냅샷 경로에서 `audit_pass=True`를 기대하던 기존 시험은 `CONS-10`과 `ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN` 2건뿐임을 코드 전수 확인했다(`consume_audit_verdict` 호출 전수 grep, 기대값 true는 이 2곳). 두 건 모두 3절에 전후 SHA-256·1행 diff·근거를 남겼고, `TCLOS-F01`/`CB-01` 불변조건은 완화하지 않았다.
- **교정 전 재현의 사본 적응**: `trust-closure-01` 원본을 직접 쓰지 않기 위해 별도 사본에서 경로 상수만 적응했다. 사본 소스 파일은 실행 중 변하지 않았고(`copy_source_unchanged_during_repro=true`), `trust-closure-01` 41파일은 원본 폴더에서 무수정이다(`trust_closure_41_originals_unchanged=true`).
- **미관측**: OS 수준 전수 파일시스템 쓰기 감사와 실제 청구는 미관측(`null`)이다. 자식 프로세스 쓰기 강제는 `RLIMIT_FSIZE=0` 커널 강제이며 인앱 텔레메트리에 합산되지 않는다.
- **업로드**: GitHub 등 외부 게시는 수행하지 않았다(메인에서 완료 보고 후 자동 게시 예정).

---

## 10. 산출물 (`/workspace/downloads/iaas-execution-layer-consumer-boundary-01/`, 총 44파일 + 자기 제외 `SHA256SUMS.txt`)

| 파일 | 역할 |
|---|---|
| `00-CONSUMER-BOUNDARY-01-REPORT.md` | 이 보고서 |
| `SHA256SUMS.txt` | 자기 제외 비순환 SHA-256 목록(아래 44파일, 정렬 `sha256sum -c` 전건 OK) |
| `test-results.json` | 전체 224 시험 결과·GLOBAL 20 검사·경계 플래그 |
| `consumer-boundary-contract-change-log.json` | 명시적 계약 변경 2건(`CONS-10`, ELR1-F06) 전후 SHA-256·1행 diff·근거 |
| `pre-fix-consumer-boundary-repro.json` | 교정 전 `TCLOS-F01~03` 재현 증거 (3/3) |
| `frozen-265-unchanged-proof.json` | 동결 265파일(224 + 41) 전후 무변경 증명 |
| `resource-usage.json`, `observation-metrics.json` | 자원·관측 기록(미관측 항목 `null` 명시) |
| `consumer_boundary_harness.py` | 신규 `CB-01~10` 시험 하니스 |
| `consumer_boundary_pre_fix_repro.py` | 교정 전 재현 스크립트 |
| `frozen_265_snapshot.py` | 동결 265 전후 스냅샷 도구 |
| `ex07_evidence.py` | `TCLOS-F01~03` 핵심 교정 + 소비 계약 V3 |
| `ex08_pipeline.py` | 결과 JSON 출력 계약 최소 변경(`ledger_audit_binding_scope` 등) |
| `trust_closure_harness.py`, `elr1_remed_harness.py`, `run_all_tests.py`, `iaas_exec_common.py` | CONS-10/TC-12 계약 변경, ELR1-F06 1행 변경, 실행기, 계층 상수 |
| `ex10-next-real-execution-approval-draft-trust-closure.json`, `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` | EX-10 후속 초안(NOT_READY/BLOCKED, 재생성) |
| `ex01~ex06`, `ex09`, `ex08_fault_harness.py`, `ex10_approval_package.py`, `fixture_synthetic_child.py`, `elr1_remed_harness.py` 외 하니스, 스키마 5종 | 기존 계보 사본(무수정 21파일 포함) |
| `evidence-sample-*.json`, `ex08-fault-matrix-results.json`, `ex09-track-bc-bridge-results.json`, `el08-readonly-analysis.json`, `frozen-baseline-142-sha256.json` | 재생성 참조 산출물 |

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 감사 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. round 3 회신처럼 ① 전체 판정과 근거, ② `TCLOS-F01~03` 항목별 판정 표(항목·판정·근거·확인 파일·행·시험 ID), ③ `CB-01~10` 확인 결과, ④ 명시적 계약 변경 2건(`CONS-10`, `ELR1-F06-NORMAL...`) 검토 결과, ⑤ 원문 코드 대조 근거(파일:행 인용), ⑥ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑦ 시험 결과·교정 전 반례 재현·동결 265파일 불변 주장에 대한 검토, ⑧ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004"`
- `reply_to_message_id`: `"MSG-2cf125138e2f7c5107680aea58b75f3e"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `4` (같은 실행 계층 감사 스레드의 4라운드; 1라운드 `IAAS-EL-R1-PILOT-001` FAIL, 2라운드 `IAAS-EL-R1-REMED-PILOT-002` FAIL, 3라운드 `IAAS-EL-R1-TRUST-CLOSURE-PILOT-003` FAIL)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(`TCLOS-F01~03` 교정과 `CB-01~10`·계약 변경을 모두 확인) / `"FAIL"`(미흡·결함 발견) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `tclos_assessment`: **3개 항목**(`TCLOS-F01`~`TCLOS-F03`) 배열. 각 원소: `{"id": "TCLOS-F01", "verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·시험 ID"}`
- `cb_verification`: `CB-01~10` 확인 결과. 예: `{"cb_01_10": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인 시험 ID·근거"}` (항목별 배열 `cb_items`를 추가해도 좋습니다)
- `contract_change_review`: 명시적 계약 변경 2건 검토. 예: `{"cons_10": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "elr1_f06": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "계약 변경 기록의 투명성·범위 적정성 판정", "evidence_ref": "확인 파일·시험 ID"}`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `consumer-boundary/00-CONSUMER-BOUNDARY-01-REPORT.md`, `consumer-boundary/ex07_evidence.py` 등). 최소한 `REQUEST`와 `consumer-boundary/00-CONSUMER-BOUNDARY-01-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-29T02:30:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover` — round 3과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004",
  "reply_to_message_id": "MSG-2cf125138e2f7c5107680aea58b75f3e",
  "round": 4,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "tclos_assessment": [
    {"id": "TCLOS-F01", "verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  ],
  "cb_verification": {"cb_01_10": "PASS", "summary": "...", "evidence_ref": "..."},
  "contract_change_review": {"cons_10": "PASS", "elr1_f06": "PASS", "summary": "...", "evidence_ref": "..."},
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "consumer-boundary/00-CONSUMER-BOUNDARY-01-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-29T02:00:00Z"
}
```

