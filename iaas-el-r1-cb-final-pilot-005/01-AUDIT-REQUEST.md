# 01 — IAAS 실행 계층 R1 CB-FINAL-PATCH-01 (`CBOUND-F01~03`, `FCB-01~07`) 재감사 요청서 (`IAAS-EL-R1-CB-FINAL-PILOT-005`)

- 케이스 ID: `IAAS-EL-R1-CB-FINAL-PILOT-005` · 단계: **Phase 5 / 재감사(round 5)** — CB-FINAL-PATCH-01(`CBOUND-F01~03` 교정 + `FCB-01~07` 신규 시험) 51파일 독립 재감사 의견 요청
- 승인 단위: `IAAS-EL-R1-CB-FINAL-PILOT-005` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`d03_isolated: true`**
- 부모 케이스/커밋: `IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004` / `fcdb5a21fae295322be844f087e501d01da14020` · 직전 라운드(round 4) 판정 **`FAIL`**, 잔여 지적 `CBOUND-F01~03`(High 1 · Medium 1 · Low 1), `TCLOS-F01~03` 3/3 PASS(종결 권고), `CB 9 PASS / 1 COND (CB-04)`, `CONS-10` PASS · `ELR1-F06` CONDITIONAL, `approval_issued: false`
- prior rounds: ① `IAAS-EL-R1-PILOT-001`(커밋 `c28c1b90a4b494a183ea96e5a6d31477c380ae9d`, FAIL, `ELR1-F01~07`) ② `IAAS-EL-R1-REMED-PILOT-002`(커밋 `ff4fe9c09da35ada219318d850ec91be70d46f88`, FAIL, `REMED-F01~07`) ③ `IAAS-EL-R1-TRUST-CLOSURE-PILOT-003`(커밋 `b5aa7983703e9d47f204ca32f420afd889edc62e`, FAIL, `TCLOS-F01~03`) ④ `IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004`(커밋 `fcdb5a21fae295322be844f087e501d01da14020`, FAIL, `CBOUND-F01~03`)
- 승인 참조: HK `#176057`(완료 시 자동 게시 지시) · HK 입력 카드 응답(2026-12-29 07:23:22 KST — `IAAS-EL-R1-CB-FINAL-PATCH-01` 착수, 완료 시 `rhk103/DART-` 자동 게시 승인)
- 생성: 2026-12-28T23:11:23Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-f32c4ae5326106c23f7f6ae12f96aac5` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `cb-final/` 51파일은 **바이트 그대로의 원본(동결)** 입니다. 승인 발급은 하지 않으며, **감사 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`).
- 이 폴더를 추가하는 커밋의 부모는 `56b2413e37a17a4b90c1b0f13a533f5b818ae864`(D-03 P2-R3 게시 커밋)이며, 커밋 SHA와 폴더 내용은 IAAS 전용입니다(직전 IAAS 게시 `fcdb5a21fae295322be844f087e501d01da14020`는 이력에 그대로 보존).

## 0. 목적과 회신 요청 (요약)

1. round 4에서 지적하신 **`CBOUND-F01~03` 3개 항목**이 이번 `IAAS-EL-R1-CB-FINAL-PATCH-01`(`IAAS-EXECUTION-LAYER-CB-FINAL` v1.3.1-cb-final-patch)에서 실제로 해소되었는지, 원문 코드·시험 결과·교정 전 반례 재현 결과·동결 310파일 증명을 기준으로 독립 재감사해 주세요.
2. round 4 `recommended_disposition.additional_test_conditions`에서 요구하신 **`FCB-01~07`** 7개 검증 조건의 제출 시험 기록과, 기존 `224` 시험 의미가 보존되었는지(**이번 라운드 계약 변경 없음**), 교정 과정에서 새 결함이 생기지 않았는지를 함께 확인해 주세요.
3. **회신 형식**: 기존처럼 상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `cbound_assessment`(`CBOUND-F01~03` 3항목), `fcb_verification`(`FCB-01~07`), (선택) `citation_correction_review`(해시 인용 정정 `CBOUND-F03`/`FCB-07`)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.

이 요청은 **독립 감사 의견 수집**용입니다. 승인 발급, 실제 제품 663건 회귀 실행, 운영 권한 확대는 요청 범위가 아닙니다. 이 산출물은 합성(fixture_only=true) 기계시험이며 실제 독립 검증 완료가 아닙니다. `TR-GATE-01~05`는 **0/5**, EX-10 후속 초안은 **`NOT_READY / BLOCKED`**입니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-cb-final-pilot-005/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-cb-final-pilot-005/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (전체 53파일 체크섬, 자기 제외 비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-cb-final-pilot-005/SHA256SUMS.txt` |

### 1.2 `cb-final/` — CB-FINAL-PATCH-01 51파일 (원본 그대로, 1,710,409B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-el-r1-cb-final-pilot-005/cb-final/<파일명>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `cb-final/00-CB-FINAL-01-REPORT.md` | 32,538 | `59588d621b1570d161c262ced407bc01fb8a04ef4b908e03ca47f963473426be` | 상세 검증 보고서 (CBOUND-F01~03 교정 전→후, FCB-01~07 7/7, 238/238 PASS, 계약 변경 없음, 해시 인용 정정, 동결 310파일 증명, 정직 고지) |
| `cb-final/01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` | 25,072 | `ab029337bfb85b73c4896401297eb81d03c22899b92793450dd850bd281e4ee5` | EX-10 후속 초안 문서 (NOT_READY/BLOCKED, 준비 게이트 5개 UNCONFIRMED, TR-GATE 0/5; layer_version 1.3.1-cb-final-patch로 재생성) |
| `cb-final/SHA256SUMS.txt` | 4,718 | `47621a2361628d5e60ddf3a37d07e153e4f75df07b8b84883e319052b1de2337` | cb-final 50파일 체크섬 목록 (자기 제외, 비순환, 50/50 OK) |
| `cb-final/additional-registry-v1.1.schema.json` | 3,574 | `8ec41763a4d83ff91897b563edd01d79b73e9e73f11b36de5ef00e487a736ff8` | 추가 반례 등록부 v1.1 스키마 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/approval-record-v1.1.schema.json` | 6,035 | `fb03e161b283c20b625d6e3279690cf1fd6b20521c2258c8759a821741e322f6` | 승인 레코드 v1.1 스키마 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/cb_final_harness.py` | 61,396 | `73ce74eda7bbb740fd0eac33aa40ea6e2f3f5387f763e02acf8462294d14602b` | 신규: FCB-01~07 시험 하니스 (7건) |
| `cb-final/cb_final_pre_fix_repro.py` | 24,883 | `6b057994d9eb7dcac21aed17607c8aa7c0e03f694f3e91ab059b86b447e5fddd` | 신규: 교정 전 재현 스크립트 (동결 consumer-boundary-01 45 + trust-closure-01 41 바이트 사본에서 CBOUND-F01 3/3 재현 + TCLOS-F02 해시 재실측) |
| `cb-final/consumer-boundary-contract-change-log.json` | 11,681 | `659af12f6042d2a5358f5b9675ec85238fd996cde10bf87d3915b467da55d766` | 직전 라운드 명시적 계약 변경 2건(CONS-10 · ELR1-F06-NORMAL...) 기록 (run_all_tests 재생성; 내용·검증 PASS) |
| `cb-final/consumer_boundary_harness.py` | 43,883 | `47e754df976f4477dea7811a9e4edefac845cf0e29d70e2aa3df239911070f89` | CB-01~10 소비 경계 하니스 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/consumer_boundary_pre_fix_repro.py` | 19,377 | `b3d053d714cca7f76b47bea676dccb9952d6d34d7e6052c11811e6e1852f20ef` | CB 교정 전 반례 재현기 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/el08-readonly-analysis.json` | 14,348 | `2eb2a2c1265af494cbf6c4b5cf1c1e3cebb1c4fa4434eca055d400fd71cb8c0a` | EL-08 읽기 전용 분석 (재생성) |
| `cb-final/elr1_remed_harness.py` | 57,146 | `3c03043397b3de3fa2069c22d8b9750b8f04ab64248b24414d516bd971598b59` | ELR1-F06 1행 계약 변경본 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/evidence-record-v1.schema.json` | 1,803 | `fa0ee56c8c3223bd9416f72ea329025d4bfb063fe4cdd54c6f80999fab988c56` | 증거 레코드 v1 스키마 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/evidence-sample-execution-uncertain.json` | 23,239 | `865366ab68de8616452c5234c3103a21ba52f6cdc3578ab0536e3ccef6ea1bb6` | 실행 불확실 증거 샘플 (재생성) |
| `cb-final/evidence-sample-fixture-normal.json` | 34,279 | `c2006b0ca1fbc597794bfc66a8b84dbbe8717d4ef2b6a2125fdfeb9806df8505` | 정상 픽스처 증거 샘플 (재생성) |
| `cb-final/ex01_approval_contract.py` | 18,806 | `60d712a83d01ef3d0dd2954a1f64d9dfa4756eccbab7e076bfe851f255c64780` | 승인 검증기 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/ex02_baseline_authorization.py` | 23,610 | `a2518e0a08e5b3e3b7fa7e0325eb923c4eb63080f86017d582cf6a5e8b58be99` | 동결 기준선·승인 연결 레코드 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/ex03_additional_registry.py` | 15,855 | `24035139abc15b34c0d08afdaa1b7ec93aa3cd9388914d984bf587c99249231c` | 추가 반례 등록부 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/ex04_execution_ledger.py` | 36,649 | `bd8a96844a736af1afa3b0fa2501bbfd42bce594de1ff339fa0d86254164a9ef` | 실행 원장 (consumer-boundary-01 원본과 바이트 동일, 무수정) |
| `cb-final/ex05_boundary_check.py` | 10,745 | `e297a41cbf8293a5a2f5e1ddfb2fab0a5993436bf3e48a4c9502d1b0ed2f2d6e` | 실행 전 경계·allowlist·자기감사 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/ex06_supervisor.py` | 26,859 | `d93993516baa5186845f8bd7a0557a858c2c38ec6d748f50ffd8550069fac218` | GO 게이트 슈퍼바이저 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/ex07_evidence.py` | 86,654 | `be80000347d9349df1b1abde760ac9cf3546a9fec416bff8d83d4c075e4ce990` | CBOUND-F01 핵심 교정: _ledger_path_state() observed:bool 추가(os.stat), WAL 부재 확인과 접근·읽기 실패 엄격 분리, 전후 동일 관측 오류 무변경 승격 금지(+158/−31행) |
| `cb-final/ex08-fault-matrix-results.json` | 43,896 | `a57664ebca3e9519c63b29bf310287ffe42f827c704c8ff9935ee25e0842a06a` | 장애 12경계·자식 시나리오·승인 게이트·원장 실패·동시성 결과 (재생성) |
| `cb-final/ex08_fault_harness.py` | 37,878 | `58267dd3a4bbcbff9bcff44c1cb5799dd1ecfd823d79776b1e52b565b978b86c` | 12개 장애 경계(SIGKILL) 매트릭스 하네스 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/ex08_pipeline.py` | 124,777 | `3c69e8b20161bc6489a6cd8ac4d5b26900cc137b012608f2a3e05337ea528293` | 파이프라인 (consumer-boundary-01 원본과 바이트 동일, 무수정) |
| `cb-final/ex09-track-bc-bridge-results.json` | 20,792 | `aae8309c6ab347cacaa93931f3b8d264667845e583643781979752e5aa68bbff` | Track C-R1 비교기·Track B-R1 검증기 교량 결과 (재생성) |
| `cb-final/ex09_track_bc_bridge.py` | 24,116 | `8874bb8ba227a8bdd2a522711dfb3a867a6cbbee6ce50dab588f5007035babfe` | Track C-R1·Track B-R1 읽기 전용 연동 교량 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/ex10-next-real-execution-approval-draft-trust-closure.json` | 50,267 | `4d7de9d421ff1f2db82b7ea22f60db0dcddcd89efc5c91f9d6a94bf0996fa7e7` | EX-10 후속 초안 기계 판독본 (NOT_READY/BLOCKED, 5게이트 UNCONFIRMED, TR-GATE 0/5; 재생성) |
| `cb-final/ex10_approval_package.py` | 51,642 | `dea0e26708d43958c313140f6d2a564a43101cf7fbda5c0c23b3d26acfa3be26` | EX-10 다음 실제 독립 실행 승인 패키지 초안 생성기 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/execution-authorization-v1.schema.json` | 5,992 | `e93cdfb7b8a3c01cc45e3003102b9a29efe2ebbf6ff5b3bf145d5382fb96a48e` | 실행 권한 v1 스키마 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/execution-layer-display-v1.schema.json` | 2,758 | `09923150450a4053a15e0fde915f681134a10419288a393e2d254bf6d96e40ed` | 표시 레이어 v1 스키마 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/fixture_synthetic_child.py` | 6,621 | `6eee771c8f5edc5cc1bcbca3e19a60bac2e798e54c4b5a2d377ffcef43157184` | 합성 fixture 자식 프로그램 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/frozen-310-unchanged-proof.json` | 7,192 | `6b9b2ad3b2329358d4444d3591bacd10ad1e6042d23c262d58f0c34824a91bf3` | 신규: 동결 310파일(265 + CB 45) 전/후 SHA-256 비교 증명 (aggregate d8d7673a…40d3, identical=true, changed/missing/added 0/0/0) |
| `cb-final/frozen-baseline-142-sha256.json` | 67,886 | `50353c3d79121c024db7cd9435c6e984383076a02ce085c5d81aea93fd0faa5a` | 동결 142파일(112 + v1.0.0 30) 전후 비교 기준선 (러너 산출; 재생성) |
| `cb-final/frozen_186_snapshot.py` | 7,927 | `fc613c78c7c27c42b9fad60d54a51ed2ac04db06f87632910d94932131f390f1` | 동결 186파일 전/후 스냅샷·비교 도구 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/frozen_224_snapshot.py` | 9,670 | `f53d58e5db07fc75cbf0050066973116082e474e554b04ccf7e2eaa06802a180` | 동결 224파일 전/후 스냅샷·비교 도구 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/frozen_265_snapshot.py` | 12,177 | `bb15b90c7308d3890f71508bec4477ca99fe82c8ed6be11485a6d29d0b989d93` | 동결 265파일 전/후 스냅샷·비교 도구 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/frozen_310_snapshot.py` | 12,572 | `c0acfa30a4587218d181b7f34af4d2d55d4e374351fe0abf9ab410886d8179b6` | 신규: 동결 310파일 전/후 스냅샷·비교 도구 |
| `cb-final/hash-citation-errata.json` | 8,114 | `731deb3f54aa214978857fb09b5678dacc0d2c9ac22025413e470a9bdcc4dee8` | 신규: CBOUND-F03 해시 인용 불일치 2건 원인·분류(DIFFERENT_EXECUTION_CITATION)·이번 라운드 정정값 |
| `cb-final/iaas_exec_common.py` | 32,186 | `ee7b2688c983b84f1e20e21e52c86d3cb64e570c31256e6e72fd60cf01114ad1` | 계층 ID/버전(1.3.1-cb-final-patch)/OUT_DIR/TMP_ROOT 상수 4개 적응 (결함 교정 아님) |
| `cb-final/observation-metrics.json` | 5,438 | `549566564d809527e24de91add3ffa89c60692e0fa3b6947348fc530c3be197b` | EL-05 구조화 관측 레코드 (미관측 항목 null 명시; 재생성) |
| `cb-final/pre-fix-cb-final-repro.json` | 7,263 | `bb466602840424e27930cda50469f17b761e5ea7d739cd1942e49f56cc3c858f` | 신규: 교정 전 CBOUND-F01 재현 결과 (3/3 하위 반례 reproduced=true + TCLOS-F02 해시 재실측) |
| `cb-final/r1_compound_harness.py` | 78,588 | `05734ad7adf38bd04dcfea427c987f93d838cd9ceeb8d2f4ac89bfc68f5710b3` | R1 복합 반례 43건(TCR-01~08) 하네스 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/r1_remed_pre_fix_repro.py` | 19,412 | `b7cc113d4df8845e2fb82a84791150d039674f5fc13b1ee363279f56724cfad0` | ELR1-F01~07 교정 전 재현기 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/report-citation-check.json` | 2,808 | `288598b6ee9dd486b2459b63ce7f7a9f4ab791eddf2012370c6fb43a930fd886` | 신규: 보고서 §5.3 인용값 == 이번 라운드 원시 JSON/errata 기계 검증 결과 (all_match=true) |
| `cb-final/resource-usage.json` | 5,125 | `098c528f25e7e3ffd07436b09ebb26ed2581ce37ddc0b1993ebebbc523dd3edd` | EL-05 자원·쓰기 관측 레코드 (피크 24파일/639,197B, 정리 후 0; 재생성) |
| `cb-final/run_all_tests.py` | 79,835 | `88ffbd43c48e9116ea131fbeb34ded01be1091a8c34a5a908171701e4c43a4e8` | 배선: CB-FINAL(FCB) 그룹·errata·310 동결·신규 GLOBAL 검사 (전체 238 시험 러너) |
| `cb-final/test-results.json` | 258,754 | `710ff8a42610220cbb82214538c4f5d30e357959a02e49093e3d64b994ce23c9` | 238건 시험 결과 (기존 224 회귀 + FCB-01~07 + GLOBAL 27; 238/238 PASS · 0 FAIL) |
| `cb-final/trust_closure_harness.py` | 102,594 | `68c87b180939052407792f9ba90bc5e36c6212c747216c5965eba69726853d27` | CONS-01~10·TC-01~12 하네스 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/trust_closure_pre_fix_repro.py` | 33,290 | `b00cd3c65e5d08c044a0a19b73ff8b3d975daa4c3b9caf850b9ae7437d5e2e6c` | TRUST-CLOSURE 교정 전 재현기 (consumer-boundary-01 원본과 바이트 동일) |
| `cb-final/verify_report_citations.py` | 7,689 | `fdadc2ec62090d3661dcc1bdb1b05c4401680d1a4571d9deeb327980cc6e4476` | 신규: FCB-07 보고서 인용 검증 스크립트 |

### 1.3 먼저 읽을 순서 (권장)

1. `cb-final/00-CB-FINAL-01-REPORT.md` — `CBOUND-F01~03` 교정 전→후, `FCB-01~07`, 시험 결과, 계약 변경 여부, 해시 인용 정정, 동결 310파일 검증, 제한사항 (이 요청서 부록에 원문 그대로 수록)
2. `cb-final/pre-fix-cb-final-repro.json` — 교정 전 코드(동결 `consumer-boundary-01` 45파일 + `trust-closure-01` 41파일 사본)에서 `CBOUND-F01` 3/3 하위 반례가 실제 재현(`reproduced=true`)되었다는 반례 재현 기록 + `TCLOS-F02` 해시 재실측
3. `cb-final/hash-citation-errata.json` — `CBOUND-F03` 해시 인용 불일치 2건의 원인·분류(`DIFFERENT_EXECUTION_CITATION`)·이번 라운드 정정값; `cb-final/report-citation-check.json` — 보고서 §5.3 인용값 == 이번 라운드 원시 JSON/errata 기계 검증(`all_match=true`)
4. `cb-final/test-results.json` — 238건 시험 ID·판정·상세 (`summary`: 238/238 PASS · 0 FAIL, 그룹별 `CB-FINAL` 7/7 · `CONSUMER-BOUNDARY` 10/10 · `TRUST-CLOSURE` 45/45 · `ELR1-REMED` 31/31 · `R1-COMPOUND` 43/43 · `GLOBAL` 27/27)
5. 핵심 교정 코드: `cb-final/ex07_evidence.py`, `cb-final/cb_final_harness.py`, `cb-final/cb_final_pre_fix_repro.py`, `cb-final/run_all_tests.py`, `cb-final/iaas_exec_common.py`
6. `cb-final/frozen-310-unchanged-proof.json`, `cb-final/ex10-next-real-execution-approval-draft-trust-closure.json`, `cb-final/verify_report_citations.py`

## 2. `CBOUND-F01~03` 재감사 체크리스트 (+ `FCB-01~07`)

아래 3개 항목 각각에 대해 **round 4 지적이 교정되었는지**를 원문 코드·시험 결과 기준으로 독립 확인해 주세요. 각 항목 판정은 `PASS` / `CONDITIONAL` / `FAIL` / `NOT_VERIFIED` 중 하나로 주세요. 교정 전 반례 재현(`pre-fix-cb-final-repro.json`)과 교정 후 시험(`test-results.json`), `hash-citation-errata.json`·`report-citation-check.json`을 함께 대조해 주세요.

| ID | 심각도(round 4) | round 4 지적(요지) | CB-FINAL-PATCH-01 교정 요약 | 핵심 확인 파일 | 대표 교정 후 시험 |
|---|---|---|---|---|---|
| **CBOUND-F01** | High | 원장 조회의 `_ledger_path_state`는 WAL 읽기 실패에서 `bytes`·`sha256`을 `null`로 반환하지만 `read_ledger_audit_binding`의 WAL 분기에서 미관측 `bytes`를 0과 같은 방식으로 평가할 수 있다. 전후 동일한 접근 오류 상태도 파일 무변경으로 비교될 가능성이 있다. WAL은 SQLite 영속 상태의 일부이므로 관측 불가 시 명시적인 non-PASS가 필요하다. CB-07 보충 시험은 WAL 섀도 복사와 원본 보존을 확인하지만 WAL에만 반영된 최신 변경의 실제 조회는 직접 단언하지 않는다. 실제 오판 사고 발생은 미확인이다. | `_ledger_path_state()`에 **`observed: bool`** 추가(`os.stat()` 직접 호출 — 기존 `Path.is_file()`이 일부 OSError를 `False`로 삼키던 문제 제거; `FileNotFoundError`만 부재, 그 밖의 OSError·비정규 파일은 `observed=False`+`error=<ExcType>:<메시지>`). WAL이 `observed is not True`면 즉시 차단(`LEDGER_WAL_UNOBSERVED:EXISTS_BUT_UNREADABLE:…` / `LEDGER_WAL_UNOBSERVED:EXISTENCE_UNKNOWN:…`), `found=False`, `read_strategy=None`, `ledger_independently_verified=False`, `audit_pass=False`. `_unchanged_observation(before, after)`는 양쪽 모두 `observed is True`이고 동일할 때만 `True`, 한쪽이라도 관측 실패면 **`None`(미확인)** — `None`을 `True`로 승격 금지. `ledger_independently_verified` 조건에 `observation_complete is True`와 `ledger_files_unchanged is True` 명시. FCB-03은 WAL-only `state=VERIFIED` 및 WAL-only `state=COMPLETED`+COMPLETED 전이 커밋을 섀도 사본 조회로 직접 단언했다. `ex08_pipeline.py`·`ex04_execution_ledger.py`·`ex06_supervisor.py` 무수정, V3 계약 ID·핵심 규칙 유지 | cb-final/ex07_evidence.py, cb-final/iaas_exec_common.py, cb-final/run_all_tests.py | FCB-01 · FCB-02 · FCB-03 · FCB-04 |
| **CBOUND-F02** | Medium | ELR1-F06 정상 대조군에는 `ledger_path`가 추가됐지만 `chain_bad`·`bad_val` 등 일부 부정 대조군은 원장을 제공하지 않고 `audit_pass=false`만 검사한다. V3에서는 원장 미제공 자체가 항상 거부 조건이므로 개별 증거 검증 실패의 검출력이 약해졌다. CB-10에서 정상 원장 기반 연결 실패는 별도 확인되므로 중복 시험을 만들지 말고, 부족한 증거 검증 실패의 차단 사유를 정상 원장 기반으로 확인할 것을 권고한다. | 기존 `ELR1-F06` 1행 변경(`ledger_path` 추가)은 **그대로 보존**했고 기존 시험 자체는 다시 수정하지 않았다(동결 224건 회귀 유지). 후속 합성 반례 `FCB-05`가 **정상 독립 원장(`ledger_path`)을 명시적으로 전달한 상태**에서 (1) 증거 검증 **표시** 실패(`evidence_validation.ok=false`) → `audit_pass=false`, `ledger_independently_verified=true`, `ledger_error=null`, blocking `EVIDENCE_VALIDATION_ATTESTATION_NOT_OK`·`EVIDENCE_SELF_VALIDATION_FAILED`; (2) **실제 검증** 실패(`fixture_only=false`) → blocking `EVIDENCE_SELF_VALIDATION_FAILED`; (3) 증거 판정 불일치(`comparison_status=FAIL`) → `EVIDENCE_SELF_VALIDATION_FAILED`·`RESULT_EVIDENCE_VERDICTS_MISMATCH`·`EVIDENCE_VERDICT_NOT_ALL_PASS_CONSISTENT`를 직접 단언. 어느 경우도 원장 미제공 사유(`LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND` 등) 없음. 대조군 `audit_pass=true`. 연결 false 반례는 기존 `CB-10`이 이미 정상 원장으로 다루므로 중복 개발하지 않았다 | cb-final/cb_final_harness.py, cb-final/ex07_evidence.py | FCB-05 · FCB-06 |
| **CBOUND-F03** | Low | 감사 요청서·보고서 `CB-07`의 DB SHA 축약값 `0d4e7f00…e8fd`와 게시된 `test-results.json`의 `f2bde926…c7fc`가 다르다. 교정 전 `TCLOS-F02` 자동 수리 전후 SHA 축약값도 요청서 `10a8ce…/315827…`와 원시 JSON `d4030335…/d02b04f0…`가 다르다. 원시 결과 자체의 전후 비교 방향은 일치하므로 시험 실패나 조작으로 단정하지 않는다. 최종 원시 실행 기록에 맞춘 정정 또는 각 실행의 별도 식별 근거가 필요하다. | 원인 규명(`DIFFERENT_EXECUTION_CITATION`): 합성 원장 DB·파일은 실행마다 새로 생성되며 `created_at_utc`·`updated_at_utc`·`state_transitions.at_utc`·`ledger_events.at_utc` 등 시각·실행 식별자가 행 내용에 포함되어 바이트(SHA-256)가 매 실행 달라진다. 동결 라운드에서 보고서/요청서가 먼저 완료된 실행의 출력에서 SHA를 인용한 뒤 'before 스냅샷·전체 시험·교정 전 재현'을 재실행하면서 `test-results.json`·`pre-fix-consumer-boundary-repro.json`이 덮어써져 인용값과 동결 원시 JSON이 불일치(그 이전 실행 원시 JSON은 보존되지 않음). 동결 보고서/요청서 원본은 **수정하지 않았다**(310파일 무변경). `hash-citation-errata.json`에 불일치 2건·원인·분류·이번 라운드 정정값 기록. 이번 라운드 원시 JSON 기준 정정값(보고서 §5.3)은 `report-citation-check.json` **`all_match=true`**로 기계 검증. 같은 TCLOS-F02 절차의 새 실측이 또 다른 SHA를 냄을 실증(`947f4f65…038f → a2d970bb…20ac`) | cb-final/hash-citation-errata.json, cb-final/verify_report_citations.py, cb-final/report-citation-check.json, cb-final/00-CB-FINAL-01-REPORT.md §5 | FCB-07 |

참고: 전체 시험 결과는 `cb-final/test-results.json`(238건), `cb-final/ex08-fault-matrix-results.json`, `cb-final/ex09-track-bc-bridge-results.json`, `cb-final/pre-fix-cb-final-repro.json`(교정 전 3/3 재현), `cb-final/frozen-310-unchanged-proof.json`(동결 310파일 전/후 동일), `cb-final/report-citation-check.json`(보고서 인용 기계 검증)에 있습니다.

### 2.1 신규 시험 `FCB-01~07` (round 4 요구 조건, 제출 결과: 전건 PASS)

| ID | 검증 조건 (round 4 §recommended_disposition.additional_test_conditions) | 제출 실측 요지 | 판정 |
|---|---|---|---|
| FCB-01 | DB 정상·WAL 읽기 불가 → 독립 검증 false·감사 false | 정상 완료 실행(대조군 `audit_pass=true`), 원장 사본에 실제 라이브 WAL 4,152B(WAL-only 커밋 `state=VERIFIED`) + `-wal chmod 000`, 메인 DB 단독은 `COMPLETED`. `read_ledger_audit_binding`: `found=false`, `error=LEDGER_WAL_UNOBSERVED:EXISTS_BUT_UNREADABLE:PermissionError:…`, `read_strategy=null`, `observation_complete=false`, `db_observed=true/wal_observed=false/shm_observed=true`, `unobserved_files=["wal:before","wal:after"]`, `ledger_files_unchanged=null`, `wal_state={observed:false, exists:true, bytes:null, sha256:null, error:PermissionError…}`. 소비: `ledger_independently_verified=false`, `audit_pass=false`, blocking `LEDGER_WAL_UNOBSERVED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE`·`LEDGER_FILES_UNCHANGED_UNVERIFIED`·`LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND` | PASS |
| FCB-02 | WAL 조회 전후 동일한 관측 오류 → 무변경 성공 승격 금지 | (a) chmod 000 WAL: before/after가 **동일한 PermissionError 상태**인데도 `ledger_files_unchanged=null`, `sidecar_files_unchanged=null`, `sidecar_unchanged={wal:null, shm:true}`, `audit_pass=false`. (b) 0바이트 WAL(대조군 `audit_pass=true`, `ledger_files_unchanged=true`) + after 상태 읽기에만 `OSError(EIO)` 주입: before `observed=true, bytes=0`, after `observed=false, error=OSError:[Errno 5]…`, `unobserved_files=["wal:after"]`, `ledger_files_unchanged=null`, `audit_pass=false`, blocking `LEDGER_WAL_UNOBSERVED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE`·`LEDGER_FILES_UNCHANGED_UNVERIFIED` | PASS |
| FCB-03 | WAL에만 반영된 최신 상태 확인 → 최신 원장 상태 실제 반영 | (A) WAL-only 커밋 `state=VERIFIED`(메인 DB 단독은 `COMPLETED`): `READ_ONLY_SHADOW_COPY_WITH_WAL`/`shadow_copy_used=true`, `found=true`, `ledger_state=VERIFIED`(최신 상태 반영), `observation_complete=true`, `ledger_files_unchanged=true`, 소비 `audit_pass=false`(`LEDGER_NOT_COMPLETED`), WAL 4,152B, 섀도 잔여 0. (B) 메인 DB를 `VERIFIED`·COMPLETED 전이 제거 상태로 만든 뒤(대조군 `audit_pass=false`) `state=COMPLETED`+COMPLETED 전이를 WAL-only 커밋(12,392B, 메인 DB 단독은 여전히 `VERIFIED`/전이 0): 섀도 조회 `ledger_state=COMPLETED`, `ledger_completed=true`, `ledger_completed_transition_observed=true`, 소비 `audit_pass=true`, `ledger_independently_verified=true`, `snapshot_consistent=true`, blocking `[]`, 조회 중 원본 db/wal/shm 파일 상태 무변경, 섀도 잔여 0 | PASS |
| FCB-04 | 관측할 수 없는 보조 파일의 상태·오류 원인 명시 | (a) WAL 존재·읽기 불가 → `sidecar_before.wal={observed:false, exists:true, bytes:null, sha256:null, error:PermissionError…}`, `observation_errors=[{file:wal, phase:before/after, exists:true, error:…}]`, 소비 `ledger_observation_errors`·`ledger_unobserved_files` 노출. (b) WAL 존재 여부 미관측(`os.stat` PermissionError) → `error=LEDGER_WAL_UNOBSERVED:EXISTENCE_UNKNOWN:PermissionError…`, `exists=null`, `unobserved_files=["wal:before","wal:after"]`. (c) SHM 존재·읽기 불가(대조군 읽기 가능 SHM은 `audit_pass=true`): 조회는 계속(`found=true`, `ledger_state=COMPLETED`)되나 `shm_observed=false`, `observation_complete=false`, `ledger_files_unchanged=null`, `sidecar_unchanged={wal:true, shm:null}`, 소비 `audit_pass=false`, blocking `LEDGER_SHM_UNOBSERVED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE`·`LEDGER_FILES_UNCHANGED_UNVERIFIED`. (d) DB 읽기 불가 → `error=LEDGER_DB_UNREADABLE:PermissionError…`, `db_observed=false`, `unobserved_files=["db:before","db:after"]`, blocking `LEDGER_DB_OBSERVATION_FAILED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE` | PASS |
| FCB-05 | 정상 원장 + 증거 검증 표시 실패 → 증거 검증 사유에 의한 non-PASS | **모든 대조군에 정상 독립 원장 `ledger_path` 전달**, 변조 증거는 원장이 결속한 `evidence.json` 그대로(증거 사본 SHA를 원장 사본·내장 스냅샷에 반영)라 `evidence_file_sha_match=true`. 대조군 `audit_pass=true`. (1) 증거 검증 **표시** 실패(`evidence_validation.ok=false`): `audit_pass=false`, `ledger_independently_verified=true`, `ledger_error=null`, blocking `EVIDENCE_VALIDATION_ATTESTATION_NOT_OK`·`EVIDENCE_SELF_VALIDATION_FAILED`. (2) **실제 검증** 실패(`fixture_only=false` → 검증 이슈 `FIXTURE_ONLY_NOT_TRUE`): `audit_pass=false`, `ledger_independently_verified=true`, `ledger_error=null`, `evidence_validated_completed=true`(attestation 자체는 정상), blocking `EVIDENCE_SELF_VALIDATION_FAILED`만. (3) 증거 판정 불일치(`comparison_status=FAIL`): blocking `EVIDENCE_SELF_VALIDATION_FAILED`·`RESULT_EVIDENCE_VERDICTS_MISMATCH`·`EVIDENCE_VERDICT_NOT_ALL_PASS_CONSISTENT`. 어느 경우도 `LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND`·`LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED` 등 원장 미제공 사유 없음 | PASS |
| FCB-06 | 정상 독립 원장·내장 단독 비교 → 기존 V3 계약 유지 | `contract_id=IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3`. 내장 스냅샷 단독: `snapshot_consistent=true`, `ledger_independently_verified=false`, `audit_pass=false`, `RESULT_EMBEDDED_LEDGER_SNAPSHOT`, `LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED`, `evidence_claimed_pass=true`, `evidence_self_valid=true`. 독립 원장: `audit_pass=true`, `ledger_independently_verified=true`, `snapshot_consistent=true`, `LEDGER_DB_READ`, `READ_ONLY_URI_MODE_RO_IMMUTABLE_1`, `ledger_observation_complete=true`, blocking `[]`; `evidence_obj` 생략 호출도 `audit_pass=true` | PASS |
| FCB-07 | 최종 보고서와 원시 JSON 식별값 → 일치 또는 서로 다른 실행임을 명시 | 동결 보고서/요청서 인용 `0d4e7f00…e8fd`·`10a8ce…/315827…`은 동결 원시 JSON(`f2bde926…c7fc`, `d4030335…8144 → d02b04f0…4df5`)과 불일치 확인. 원인 기록 + 이번 라운드 최종 원시 JSON 기준 정정값 수록(보고서 §5.3). 동일 절차 재실측이 또 다른 SHA를 냄을 실증(`947f4f65…038f → a2d970bb…20ac`) | PASS |

### 2.2 계약 변경 여부 · 기존 224건 보존

- **이번 라운드는 소비 계약 기대값 변경 없음**: `CONS-10`, `ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN`을 포함한 기존 224건 시험 ID·기대값을 모두 유지했다(224/224 PASS). `IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3` ID 유지 — `FCB-06`·`GLOBAL-CB-FINAL-CONTRACT-V3-PRESERVED`로 확인.
- `consumer-boundary-contract-change-log.json`은 직전 라운드의 명시적 계약 변경 2건(`CONS-10`, `ELR1-F06-NORMAL…`) 기록으로, `run_all_tests.py`가 재생성했으며 내용·검증(`GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-*`) 모두 PASS다.
- `ex07_evidence.py` 계약 `rules`/`concepts`에는 `CBOUND-F01` 관측 완전성 문구 1건과 `ledger_independently_verified` 정의 보강만 추가했다(기대값 변경 아님).
- 기존 `224건` 회귀: `GLOBAL-LEGACY-224-REGRESSION-IDS-PRESENT-AND-PASS` — 레거시 224 ID 전부 존재·PASS. 기존 `206`/`157`/`74` 핀(`GLOBAL-LEGACY-206-…`, `GLOBAL-LEGACY-157-…`, `GLOBAL-V100-74-…`)도 PASS.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **시험**: `test-results.json` — **238/238 PASS · 0 FAIL** (`summary.all_passed=true`, `failed_test_ids=[]`)
  - 그룹별: EX-01 7 · EX-02 5 · EX-03 5 · EX-04 7 · EX-05 2 · EX-06 7 · EX-07 2 · EX-08 18 · EX-09 18 · EX-10 4 · R1-COMPOUND 43 · ELR1-REMED 31 · TRUST-CLOSURE 45 · CONSUMER-BOUNDARY 10 · **CB-FINAL 7(신규 `FCB-01~07`)** · GLOBAL 27 — 전건 PASS
  - 구성: 기존 `224건`(직전 라운드 224/224 PASS분, 기대값·ID 무수정) + 신규 `CB-FINAL` 7건 + 신규 `GLOBAL` 7건 = 238건
  - 신규 GLOBAL 검사 7건: `GLOBAL-FROZEN-310-UNCHANGED` · `GLOBAL-FROZEN-CONSUMER-BOUNDARY-45-UNCHANGED` · `GLOBAL-CB-FINAL-FCB-PRESENT-AND-PASS` · `GLOBAL-CB-FINAL-PRE-FIX-REPRO` · `GLOBAL-CB-FINAL-HASH-CITATION-ERRATA-WRITTEN` · `GLOBAL-CB-FINAL-CONTRACT-V3-PRESERVED` · `GLOBAL-LEGACY-224-REGRESSION-IDS-PRESENT-AND-PASS` — 전건 PASS
- **교정 전 반례 재현 → 교정 후 PASS**: `pre-fix-cb-final-repro.json` — `CBOUND-F01` **`reproduced=true`** (하위 3/3), `copy_source_unchanged_during_repro=true`, `consumer_boundary_45_originals_unchanged=true`, `trust_closure_41_originals_unchanged=true`
  - 하위 반례 A(정상 DB `COMPLETED` + 실제 라이브 WAL 4,152B `state=VERIFIED` + `-wal chmod 000`, 교정 전): WAL 상태에 `observed` 키 없음·`bytes=null` → `read_strategy=READ_ONLY_URI_MODE_RO_IMMUTABLE_1`, `found=true`, `ledger_state=COMPLETED`(stale), `ledger_files_unchanged=true`, **`ledger_independently_verified=true`, `audit_pass=true`**
  - 하위 반례 B(0바이트 `-wal` + `read_bytes`가 전후 모두 `OSError(EIO)`, 교정 전): 동일 오류 상태 승격 → `ledger_files_unchanged=true`, `ledger_independently_verified=true`, `audit_pass=true`
  - 하위 반례 C(WAL `Path.is_file()`이 PermissionError → `exists=null`, 교정 전): 동일 미확인 상태 승격 → `ledger_files_unchanged=true`, `audit_pass=true`
  - 부수 재실측: `TCLOS-F02_HASH_REMEASURE` `reproduced=true` — 동결 `trust-closure-01` 41파일 사본에서 누락 트리거(`ledger_events_no_delete`) 자동 재생성, 파일 SHA `947f4f65…038f → a2d970bb…20ac` 변경
- **해시 인용 정정**: `hash-citation-errata.json` — 불일치 2건(`CB-07` DB SHA, 교정 전 `TCLOS-F02` ledger file SHA), 분류 `DIFFERENT_EXECUTION_CITATION`, 이번 라운드 최종 원시 JSON 기준 정정값 수록. `report-citation-check.json` — **`all_match=true`** (10개 검사 전건 true: `report_citations_match_raw_json_exactly`, `errata_corrected_equals_raw_json`, `corrected_values_absent_outside_citation_block` 등). 정정값 3개: `CB-07` `6e4b943b…af901`, `TCLOS-F02` before `947f4f65…3038f`, after `a2d970bb…620ac`
- **동결 310파일 전/후 불변**: `frozen-310-unchanged-proof.json` — FROZEN_112 112 + V100_30 30 + R1_35 35 + TRACK_A_9 9 + R1_REMED_38 38 + TRUST_CLOSURE_41 41 + **CONSUMER_BOUNDARY_45 45** = 310파일 / 17,738,988B, aggregate SHA-256 `d8d7673a6b1e27493dc3cef1a77e30edc12f21937ce57849016f15fe7bd640d3` before == after, `changed=[]`·`missing=[]`·`added=[]`, `identical=true`; 서브 핀 동결 265 `e06030d2618404a33cc9c61637eb65e3d1b9ddb1367c89881e9ac2ccbd73ea52` · 224 `52630a24fc2406cb343d14256bb4f037c673a5221cde9632d12dab885626b3b0` · 186 `6902d04bd80a552c507b3906197f2f6acb56d14e6d738e4e6e1263b583158066` · Trust-Closure 41 `2e187f1fd02b3c93d81161191c0177da50e1137e25eae62b175f80f2c7f97960` · Consumer-Boundary 45 `a5b80d21ab92077a9810b14da7b7a2a365fffba7ad5d045feb9842d6663a4993` 모두 before==after==기존 핀
- **경계·자원**: `fixture_only=true`, `independent_execution=false`, `real_candidate_executed=false`; 실제 제품 `663건` 실행 0(`NOT_RUN`); 외부 쓰기/네트워크/설치 0; 추가 비용 정책 `$0`(계측 `UNOBSERVED(null)`으로 정직 표기); 전용 임시 루트 피크 `24파일 / 639,197B`(한도 30 / 50MB, 샘플러 22,126회), 완료 후 잔여 `0파일 / 0B`; 허용 루트 쓰기 499회 / 1,845,311B(`tmp_root` 490, `out_dir` 9), 거부된 허용 외 쓰기 시도 3회; 시험 시간 `117.3초`; 자동 재시도 0; `__pycache__`/`*.pyc` 0
- **EX-10 후속 초안**: `ex10-next-real-execution-approval-draft-trust-closure.json` — `draft_status=NOT_READY`, `overall_status=BLOCKED`, `no_execution_authorized=true`, `layer_version=1.3.1-cb-final-patch`, ELR1-F07 준비 게이트 5개 전부 `UNCONFIRMED`, `tr_gates_confirmed=0/5`, 고정 회귀 663건 `NOT_RUN` (승인 기록 아님)
- **직전 제출 대비 차이**: round 4의 `consumer-boundary/` 45파일은 커밋 `fcdb5a21fae295322be844f087e501d01da14020`에 그대로 보존되어 있고, 이번 폴더에는 CB-FINAL-PATCH-01 산출물 51파일만 새로 공개 게시합니다. 동결 `consumer-boundary-01` 45파일과의 바이트 비교: **26파일 동일 · 16파일 변경**(소스 수정 3: `ex07_evidence.py`·`iaas_exec_common.py`·`run_all_tests.py`, 재생성 13) · **9파일 신규**(`00-CB-FINAL-01-REPORT.md`, `cb_final_harness.py`, `cb_final_pre_fix_repro.py`, `frozen-310-unchanged-proof.json`, `frozen_310_snapshot.py`, `hash-citation-errata.json`, `pre-fix-cb-final-repro.json`, `report-citation-check.json`, `verify_report_citations.py`) · **3파일 제외**(직전 라운드 산출물 `00-CONSUMER-BOUNDARY-01-REPORT.md`, `pre-fix-consumer-boundary-repro.json`, `frozen-265-unchanged-proof.json`; 원본 폴더 45파일 무수정).

### 3.1 동결 310파일 무변경 증명 요약 (보고서 §8)

- 방법: 교정 착수 전 `frozen_310_snapshot.py --before`로 310파일 전체의 경로별 SHA-256 스냅샷을 임시 루트에 저장하고, 전체 시험 실행 직후 `run_all_tests.py` 안에서 `--after`(재산출) 대조(임시 스냅샷은 정리 단계에서 삭제, 증명 JSON만 보존).
- 전체 aggregate SHA-256: `d8d7673a6b1e27493dc3cef1a77e30edc12f21937ce57849016f15fe7bd640d3` (before == after), `identical=true`, `changed=[]`, `missing=[]`, `added=[]`, before/after 모두 310파일 / 17,738,988B.
- 그룹: FROZEN_112 `112` · V100_30 `30` · R1_35 `35` · TRACK_A_9 `9` · R1_REMED_38 `38` · TRUST_CLOSURE_41 `41` · CONSUMER_BOUNDARY_45 `45` = **310**. sub pin: 동결 265 `e06030d2…ea52` · 동결 224 `52630a24…6b3b0` · 동결 186 `6902d04b…8066` · Trust-Closure 41 `2e187f1f…7960` · Consumer-Boundary 45 `a5b80d21…4993` 모두 before==after==기존 핀.
- `/workspace/downloads/iaas-execution-layer-cb-final-01/SHA256SUMS.txt` 재검증 `50/50 OK`, `/workspace/downloads/iaas-execution-layer-consumer-boundary-01/` 45파일 바이트 무수정, `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경.

### 3.2 정직 고지·미관측 9항목 (제출 보고서 §11 + 게시 절차 기록)

1. **실행 경계**: 합성 fixture 자식(`fixture_synthetic_child.py`)과 오류 주입·파일 권한/통계 오류 주입만 실행했다. 실제 제품 663건은 한 번도 실행하지 않았고 `real_candidate_executed=false`, `independent_execution=false`, `fixture_only=true`다.
2. **EX-10 후속 초안**: `ex10-next-real-execution-approval-draft-trust-closure.json` / `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` — `draft_status=NOT_READY`, `overall_status=BLOCKED`, `fixed_regression_total=663`, 준비 게이트 5개 `UNCONFIRMED`, `tr_gates_confirmed=0/5`, 고정 회귀 663건 `NOT_RUN` (`ex10_approval_package.py` 무수정, 기존 파일명 그대로 `layer_version=1.3.1-cb-final-patch`로 재생성).
3. **관측 한계**: `immutable=1`은 원본 불변 선언 모드이므로 조회 중 외부 변경은 전후 DB·WAL·SHM 관측(SHA 비교)으로만 감지한다(OS 잠금·스냅샷 미사용). 이번 교정으로 **관측 자체가 실패한 경우**는 무변경으로 승격하지 않고 차단한다. WAL이 0보다 큰 바이트로 확인된 경우의 섀도 사본 읽기(`READ_ONLY_SHADOW_COPY_WITH_WAL`)는 FCB-03에서 WAL-only 상태 반영·COMPLETED 커밋 반영을 직접 단언했다.
4. **SHM 처리**: SHM을 WAL과 같은 영속 데이터로 가정하지 않는다. 다만 조회 전후 무변경을 확인하지 못한 SHM은 `shm_observed=false`·`ledger_files_unchanged=null`로 두고 `LEDGER_SHM_UNOBSERVED`로 차단한다(FCB-04(c)).
5. **차단 사유 부수 항목**: WAL 미관측으로 `found=false`가 되면 기존 CB-04(원장 DB 미존재) 경로와 동일하게 `LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND`와 결속 평가의 부수 차단 사유(`EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER` 등)가 함께 붙는다. 이는 원장을 읽지 못한 결과이며 `audit_pass=false`를 유지한다.
6. **해시 인용 정직 고지**: 동결 보고서가 인용한 `0d4e7f00…`·`10a8ce…/315827…`의 원래 실행 원시 JSON은 최종 산출물에 보존돼 있지 않아 재대조가 불가능하다. 확인 가능한 사실은 (i) 동결 원시 JSON과 불일치, (ii) 같은 절차의 새 실행마다 SHA가 달라짐, (iii) 이번 라운드 원시 JSON 기준 정정값과 보고서 인용의 완전 일치(보고서 §5.3, `report-citation-check.json` `all_match=true`)다.
7. **미관측**: OS 수준 전수 파일시스템 쓰기 감사와 실제 청구는 미관측(`null`)이다. 자식 프로세스 쓰기 강제는 `RLIMIT_FSIZE=0` 커널 강제이며 인앱 텔레메트리에 합산되지 않는다.
8. **게시·재실행 경계**: GitHub 게시는 제출자(PICKLE)가 아니라 자동 게시 절차(이 커밋)가 수행했으며, 게시 전 `run_all_tests.py`를 재실행하지 않았다 — 재실행하면 합성 원장 SHA(`CB-07`·`FCB-07`)가 달라져 `report-citation-check.json`이 깨지기 때문이다. 원본 `iaas-execution-layer-cb-final-01/` 51파일은 바이트 그대로 복사했다(`cb-final/SHA256SUMS.txt` 50/50 OK). D-03 자료·코드와 완전 분리(IAAS 전용, `d03_isolated: true`).
9. **제출자 자체 대조에서 발견한 보고서 파일 수 표기 2건**: ① `00-CB-FINAL-01-REPORT.md` §2 '신규 추가(6)'에는 `verify_report_citations.py`가 빠져 있고 `frozen-310-unchanged-proof.json`은 '실행으로 재생성'으로 분류되어 있어, 동결 `consumer-boundary-01` 45파일과의 실제 바이트 비교(**26 동일 · 16 변경[소스 3 + 재생성 13] · 9 신규 · 3 제외**)와 표기가 다르다. 신규 9 = `cb_final_harness.py`, `cb_final_pre_fix_repro.py`, `frozen_310_snapshot.py`, `00-CB-FINAL-01-REPORT.md`, `hash-citation-errata.json`, `pre-fix-cb-final-repro.json`, `report-citation-check.json`, `frozen-310-unchanged-proof.json`, `verify_report_citations.py`. ② §2 '바이트 동일 유지 … 등 27파일'은 실제 **26파일**이다(스키마 5 + `ex01`~`ex06` 6 + `ex08_pipeline`·`ex08_fault_harness`·`ex09_track_bc_bridge`·`ex10_approval_package`·`fixture_synthetic_child`·`elr1_remed_harness`·`consumer_boundary_harness`·`consumer_boundary_pre_fix_repro`·`trust_closure_harness`·`trust_closure_pre_fix_repro`·`r1_compound_harness`·`r1_remed_pre_fix_repro`·`frozen_186_snapshot`·`frozen_224_snapshot`·`frozen_265_snapshot` 15). 제외 3파일은 직전 라운드 산출물(`00-CONSUMER-BOUNDARY-01-REPORT.md`, `pre-fix-consumer-boundary-repro.json`, `frozen-265-unchanged-proof.json`)이며 원본 `consumer-boundary-01` 폴더는 45파일 그대로 무수정이다. 동결 원본 바이트는 수정하지 않았고, 이 요청서에서 서술만 정정한다.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- `cb-final/01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md`·`cb-final/ex10-next-real-execution-approval-draft-trust-closure.json`은 **초안(`NOT_READY / BLOCKED`)** 이며 승인 기록이 아닙니다.
- 동결 310파일(265 + `consumer-boundary` 45)은 이 폴더에 공개 게시하지 않았으며(이 폴더에는 CB-FINAL 산출물 51파일만), `frozen-310-unchanged-proof.json`의 해시 증명만 제출합니다. 필요 시 `additional_material_requests`로 요청해 주세요. 이전 라운드 제출물은 이전 커밋(`iaas-el-r1-consumer-boundary-pilot-004/` = `fcdb5a21…`, `iaas-el-r1-trust-closure-pilot-003/` = `b5aa7983…` 등)에 그대로 보존되어 있습니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 검증 보고서 본문 원문 (`cb-final/00-CB-FINAL-01-REPORT.md` 바이트 그대로)

# 00 — IAAS 실행 계층 R1 CB-FINAL-PATCH-01 (`CBOUND-F01~03` · `FCB-01~07`) 교정 보고서

- 계층: `IAAS-EXECUTION-LAYER-CB-FINAL` · 버전 `1.3.1-cb-final-patch`
- 산출물 경로: `/workspace/downloads/iaas-execution-layer-cb-final-01/` (신규 폴더)
- 입력: Astra `IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004` 독립 재감사 (`Handover v11.9`, 고정 커밋 `fcdb5a21fae295322be844f087e501d01da14020`, 원문 `/workspace/iaas-interop/inbox/IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004/reply-raw.txt`)의 `CBOUND-F01~03` + 종결 확인 조건 `FCB-01~07`
- 기준 사본: `/workspace/downloads/iaas-execution-layer-consumer-boundary-01/` 45파일 (v1.3.0-consumer-boundary, 바이트 무수정 · 아래 8절 동결 310 증명)
- 실행 환경: `python3 -I -B -S`(Python 3.12.16), `shell=False`, 임시 루트 `/workspace/.tmp/iaas_cb_final_01/` (종료 후 디렉터리 제거 · 잔여 `0파일 / 0B`), `__pycache__`/`.pyc` 생성 0
- 안전 경계: `fixture_only=true` · `independent_execution=false` · `real_candidate_executed=false` · 실제 제품 663건 독립 실행 `NOT_RUN` · TR-GATE `0/5` · EX-10 준비 게이트 5개 `UNCONFIRMED` · `NOT_READY / BLOCKED` · 비용 `$0`(추가 과금 미관측 `null`) · GitHub 업로드 없음(메인에서 완료 보고 후 자동 게시)

---

## 1. 결과 요약

| 필수 게이트 | 결과 | 증거 |
|---|---|---|
| 교정 전 사본(`consumer-boundary-01` 45파일)에서 `CBOUND-F01` 재현 | **재현 완료** (`all_reproduced=true`, 3/3 하위 반례) | `pre-fix-cb-final-repro.json` |
| 신규 `FCB-01~07` | **7/7 PASS, 0 FAIL** | `test-results.json` → `CB-FINAL` 7/7, `GLOBAL-CB-FINAL-FCB-ALL-PASS` |
| 기존 **224건** 회귀 (consumer-boundary-01 기준) | **224/224 ID 존재·PASS, 누락 0·실패 0** | `GLOBAL-LEGACY-224-REGRESSION-IDS-PRESENT-AND-PASS` |
| 전체 기계시험 | **238/238 PASS, 0 FAIL** (`all_passed=true`) | `test-results.json` `summary` (224 기존 + 7 FCB + 7 신규 GLOBAL) |
| 동결 **310파일** 전후 aggregate SHA-256 | **before == after** `d8d7673a6b1e27493dc3cef1a77e30edc12f21937ce57849016f15fe7bd640d3`, changed/missing/added `0/0/0`, 310파일/17,738,988B | `frozen-310-unchanged-proof.json` (`GLOBAL-FROZEN-310-UNCHANGED`) |
| 동결 265(기존) / 224 / 186 / Trust-Closure 41 서브 핀 | `e06030d2…ea52` / `52630a24…6b3b0` / `6902d04b…8066` / `2e187f1f…7960` 전후 동일 | `GLOBAL-FROZEN-265/224/186/TRUST-CLOSURE-41-UNCHANGED` |
| 동결 Consumer-Boundary 45 신규 핀 | `a5b80d21ab92077a9810b14da7b7a2a365fffba7ad5d045feb9842d6663a4993` (전후 동일, 45파일/1,538,698B) | `GLOBAL-FROZEN-CONSUMER-BOUNDARY-45-UNCHANGED` |
| 해시 인용 정정 기록 | 2건 불일치 원인·이번 라운드 정정값 수록, 보고서 인용 기계 검증 | `hash-citation-errata.json`, `report-citation-check.json` |
| 임시 루트 정리 | **0파일 / 0B**, 디렉터리 제거 | `resource-usage.json` `cleanup_remaining`, `GLOBAL-TEMP-CLEANUP-ZERO` |
| 임시 피크 한도(30파일 / 50MB) | **24파일 / 639,197B** (22,126회 샘플링) | `resource-usage.json` `peak_observed`, `GLOBAL-TEMP-PEAK-LIMITS` |
| 실행 시간(한도 300s) | **117.3s** | `GLOBAL-DURATION-300S` |
| 자기 제외 비순환 `SHA256SUMS.txt` | 전건 `OK` (`sha256sum -c`) | `SHA256SUMS.txt` |

### 시험 그룹별 집계 (`test-results.json`)

| 그룹 | 총계 / PASS | 비고 |
|---|---|---|
| EX-01 / 02 / 03 / 04 / 05 / 06 / 07 / 08 / 09 / 10 | 7 / 5 / 5 / 7 / 2 / 7 / 2 / 18 / 18 / 4 — 전건 PASS | v1.0.0·R1 기존 계보 유지 |
| R1-COMPOUND | 43 / 43 | 동결 원문 그대로 |
| ELR1-REMED | 31 / 31 | consumer-boundary 라운드의 1행 계약 변경 그대로 |
| TRUST-CLOSURE | 45 / 45 | `CONS-01~10`, `TC-01~12`, `REMED-F01~F07-*` |
| CONSUMER-BOUNDARY | 10 / 10 | `CB-01~10` 그대로 PASS |
| **CB-FINAL (신규)** | **7 / 7** | `FCB-01~07` |
| GLOBAL | 27 / 27 | 기존 20건 유지 + 신규 7건 |

---

## 2. `CBOUND-F01` (High · 필수) — `ex07_evidence.py` 최소 교정

원장 파일(DB·`-wal`·`-shm`) 관측 상태 처리만 교정했다. 새 실행 계층·원장·검증기 없음. `ex08_pipeline.py`, `ex04_execution_ledger.py`, `ex06_supervisor.py`와 기존 계약 V3 핵심은 무수정이다.

### 2.1 관측 성공 여부 명시 (`_ledger_path_state`)
- 각 파일 상태에 **`observed: bool`**을 추가했다(`observed=True` = 존재 확인 완료 AND 부재 또는 정규파일 전체 바이트·SHA-256 독해 성공).
- 기존 `path.is_file()`은 일부 OSError를 `False`로 삼켜 **관측 실패를 "부재"로 오인**할 수 있었다 → `os.stat()` 직접 호출로 바꿔 `FileNotFoundError`만 부재(`observed=True, exists=False`)로, 그 밖의 `OSError`는 `observed=False, exists=None, error=<ExcType>:<메시지>`로 기록한다. 디렉터리 등 비정규 파일도 `observed=False, error=NotARegularFile:…`로 기록한다.
- 상태 필드: `{"observed", "exists", "bytes", "sha256", ["error"]}`. `read_ledger_audit_binding()` 반환에 `db_before/db_after`, `sidecar_before/sidecar_after`(각 wal/shm), `db_observed_before/after`, `wal_observed_before/after`, `shm_observed_before/after`, `db_observed`, `wal_observed`, `shm_observed`, `observation_complete`, `unobserved_files`, `observation_errors`, `sidecar_unchanged`를 추가했다.

### 2.2 WAL 부재 확인과 접근·읽기 실패의 엄격 분리
- WAL 상태가 `observed is not True`이면 **즉시 차단**하고 구조화 오류를 반환한다(기존 `(bytes or 0) > 0`이 `bytes=None`을 0으로 취급해 WAL 없는 `mode=ro&immutable=1` 경로로 빠지던 문제 제거).
  - 존재 확인됨 + 읽기 실패: `error = "LEDGER_WAL_UNOBSERVED:EXISTS_BUT_UNREADABLE:<ExcType>:<메시지>"`
  - 존재 여부 자체 미관측: `error = "LEDGER_WAL_UNOBSERVED:EXISTENCE_UNKNOWN:<ExcType>:<메시지>"`
  - 이때 `found=False`, `read_strategy=None`, `ledger_independently_verified=False`, `audit_pass=False`.
- WAL 부재 확인(`observed=True, exists=False`)과 0바이트 확인(`observed=True, exists=True, bytes=0`)만 기존 `mode=ro&immutable=1` 경로를 허용하고, 0보다 큰 바이트를 확인한 WAL은 기존처럼 `READ_ONLY_SHADOW_COPY_WITH_WAL`(자체 임시 루트 db+wal 섀도 사본)로 읽는다.

### 2.3 전후 동일 관측 오류의 무변경 승격 금지
- `_unchanged_observation(before, after)`는 **양쪽 모두 `observed is True`이고 동일할 때만 `True`**, 어느 한쪽이라도 관측 실패면 **`None`(미확인)**을 반환한다.
- `db_file_unchanged`, `sidecar_unchanged{wal,shm}`, `sidecar_files_unchanged`, `ledger_files_unchanged` 모두 같은 규칙을 쓰며, `None`이면 `True`로 승격되지 않는다.
- `consume_audit_verdict()`의 `ledger_independently_verified` 조건에 `observation_complete is True`와 `ledger_files_unchanged is True`를 명시하고, 차단 사유를 추가했다:
  - `LEDGER_WAL_UNOBSERVED`, `LEDGER_SHM_UNOBSERVED`, `LEDGER_DB_OBSERVATION_FAILED`
  - `LEDGER_FILE_OBSERVATION_INCOMPLETE`, `LEDGER_FILES_UNCHANGED_UNVERIFIED`
  - (양쪽 관측 성공·불일치일 때만 기존 `LEDGER_CHANGED_DURING_AUDIT_READ`)
- 소비 결과에 `ledger_observation_complete`, `ledger_db_observed`, `ledger_wal_observed`, `ledger_shm_observed`, `ledger_unobserved_files`, `ledger_observation_errors`, `ledger_sidecar_unchanged`를 노출했다.
- V3 계약(`IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3`) ID와 내장 스냅샷 단독=`snapshot_consistent`만 / 독립 `ledger_path`=감사 PASS라는 기존 계약은 **유지**하고, 계약 `rules`/`concepts`에 관측 완전성 문구만 추가했다.

### 변경 파일 (신규 폴더 기준, 동결 45파일 대비)
- **소스 수정(3)**: `ex07_evidence.py`(+158/−31행, 2~5절 핵심), `iaas_exec_common.py`(계층 ID/버전 `1.3.1-cb-final-patch`/OUT_DIR/TMP_ROOT 상수 4개), `run_all_tests.py`(FCB 그룹·errata·310 동결·신규 GLOBAL 검사).
- **신규 추가(6)**: `cb_final_harness.py`(FCB-01~07), `cb_final_pre_fix_repro.py`, `frozen_310_snapshot.py`, `00-CB-FINAL-01-REPORT.md`, `hash-citation-errata.json`, `pre-fix-cb-final-repro.json` (+ `report-citation-check.json`).
- **실행으로 재생성**: `test-results.json`, `resource-usage.json`, `observation-metrics.json`, `frozen-310-unchanged-proof.json`, `frozen-baseline-142-sha256.json`, `el08-readonly-analysis.json`, `ex08-fault-matrix-results.json`, `ex09-track-bc-bridge-results.json`, `evidence-sample-*.json` 2종, EX-10 초안 JSON+MD, `consumer-boundary-contract-change-log.json`, `SHA256SUMS.txt`.
- **바이트 동일 유지**: 스키마 5종, `ex01`~`ex06`, `ex08_pipeline.py`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `ex10_approval_package.py`, `fixture_synthetic_child.py`, `elr1_remed_harness.py`, `consumer_boundary_harness.py`, `trust_closure_harness.py`, `r1_compound_harness.py`, `frozen_186/224/265_snapshot.py` 등 27파일(`ex08_pipeline.py`·`ex04`·`ex06` 무수정).
- **신규 폴더에서만 제외한 전 라운드 산출물(3파일)**: `00-CONSUMER-BOUNDARY-01-REPORT.md`, `pre-fix-consumer-boundary-repro.json`, `frozen-265-unchanged-proof.json` (원본 `consumer-boundary-01` 폴더는 45파일 그대로 무수정).

---

## 3. `FCB-01~07` 실측 결과 (7/7 PASS)

| ID | 검증 조건 | 실측 결과 (`test-results.json` detail) | 판정 |
|---|---|---|---|
| FCB-01 | DB 정상·WAL 읽기 불가 → 독립 검증 false·감사 false | 정상 완료 실행(대조군 `audit_pass=true`), 원장 사본에 실제 라이브 WAL 4,152B(WAL-only 커밋 `state=VERIFIED`) + `-wal chmod 000`, 메인 DB 단독은 `COMPLETED`. `read_ledger_audit_binding`: `found=false`, `error=LEDGER_WAL_UNOBSERVED:EXISTS_BUT_UNREADABLE:PermissionError:…`, `read_strategy=null`, `observation_complete=false`, `db_observed=true/wal_observed=false/shm_observed=true`, `unobserved_files=["wal:before","wal:after"]`, `ledger_files_unchanged=null`, `wal_state={observed:false, exists:true, bytes:null, sha256:null, error:PermissionError…}`. 소비: `ledger_independently_verified=false`, `audit_pass=false`, blocking `LEDGER_WAL_UNOBSERVED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE`·`LEDGER_FILES_UNCHANGED_UNVERIFIED`·`LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND` | PASS |
| FCB-02 | WAL 조회 전후 동일한 관측 오류 → 무변경 성공 승격 금지 | (a) chmod 000 WAL: before/after가 **동일한 PermissionError 상태**인데도 `ledger_files_unchanged=null`, `sidecar_files_unchanged=null`, `sidecar_unchanged={wal:null, shm:true}`, `audit_pass=false`. (b) 0바이트 WAL(대조군 `audit_pass=true`, `ledger_files_unchanged=true`) + after 상태 읽기에만 `OSError(EIO)` 주입: before `observed=true, bytes=0`, after `observed=false, error=OSError:[Errno 5]…`, `unobserved_files=["wal:after"]`, `ledger_files_unchanged=null`, `audit_pass=false`, blocking `LEDGER_WAL_UNOBSERVED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE`·`LEDGER_FILES_UNCHANGED_UNVERIFIED` | PASS |
| FCB-03 | WAL에만 반영된 최신 상태 확인 → 최신 원장 상태 실제 반영 | (A) WAL-only 커밋 `state=VERIFIED`(메인 DB 단독은 `COMPLETED`): `READ_ONLY_SHADOW_COPY_WITH_WAL`/`shadow_copy_used=true`, `found=true`, `ledger_state=VERIFIED`(최신 상태 반영), `observation_complete=true`, `ledger_files_unchanged=true`, 소비 `audit_pass=false`(`LEDGER_NOT_COMPLETED`), WAL 4,152B, 섀도 잔여 0. (B) 메인 DB를 `VERIFIED`·COMPLETED 전이 제거 상태로 만든 뒤(대조군 `audit_pass=false`) `state=COMPLETED`+COMPLETED 전이를 WAL-only 커밋(12,392B, 메인 DB 단독은 여전히 `VERIFIED`/전이 0): 섀도 조회 `ledger_state=COMPLETED`, `ledger_completed=true`, `ledger_completed_transition_observed=true`, 소비 `audit_pass=true`, `ledger_independently_verified=true`, `snapshot_consistent=true`, blocking `[]`, 조회 중 원본 db/wal/shm 파일 상태 무변경, 섀도 잔여 0 | PASS |
| FCB-04 | 관측할 수 없는 보조 파일의 상태·오류 원인 명시 | (a) WAL 존재·읽기 불가 → `sidecar_before.wal={observed:false, exists:true, bytes:null, sha256:null, error:PermissionError…}`, `observation_errors=[{file:wal, phase:before/after, exists:true, error:…}]`, 소비 `ledger_observation_errors`·`ledger_unobserved_files` 노출. (b) WAL 존재 여부 미관측(`os.stat` PermissionError) → `error=LEDGER_WAL_UNOBSERVED:EXISTENCE_UNKNOWN:PermissionError…`, `exists=null`, `unobserved_files=["wal:before","wal:after"]`. (c) SHM 존재·읽기 불가(대조군 읽기 가능 SHM은 `audit_pass=true`): 조회는 계속(`found=true`, `ledger_state=COMPLETED`)되나 `shm_observed=false`, `observation_complete=false`, `ledger_files_unchanged=null`, `sidecar_unchanged={wal:true, shm:null}`, 소비 `audit_pass=false`, blocking `LEDGER_SHM_UNOBSERVED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE`·`LEDGER_FILES_UNCHANGED_UNVERIFIED`. (d) DB 읽기 불가 → `error=LEDGER_DB_UNREADABLE:PermissionError…`, `db_observed=false`, `unobserved_files=["db:before","db:after"]`, blocking `LEDGER_DB_OBSERVATION_FAILED`·`LEDGER_FILE_OBSERVATION_INCOMPLETE` | PASS |
| FCB-05 | 정상 원장 + 증거 검증 표시 실패 → 증거 검증 사유에 의한 non-PASS | **모든 대조군에 정상 독립 원장 `ledger_path` 전달**, 변조 증거는 원장이 결속한 `evidence.json` 그대로(증거 사본 SHA를 원장 사본·내장 스냅샷에 반영)라 `evidence_file_sha_match=true`. 대조군 `audit_pass=true`. (1) 증거 검증 **표시** 실패(`evidence_validation.ok=false`): `audit_pass=false`, `ledger_independently_verified=true`, `ledger_error=null`, blocking `EVIDENCE_VALIDATION_ATTESTATION_NOT_OK`·`EVIDENCE_SELF_VALIDATION_FAILED`. (2) **실제 검증** 실패(`fixture_only=false` → 검증 이슈 `FIXTURE_ONLY_NOT_TRUE`): `audit_pass=false`, `ledger_independently_verified=true`, `ledger_error=null`, `evidence_validated_completed=true`(attestation 자체는 정상), blocking `EVIDENCE_SELF_VALIDATION_FAILED`만. (3) 증거 판정 불일치(`comparison_status=FAIL`): blocking `EVIDENCE_SELF_VALIDATION_FAILED`·`RESULT_EVIDENCE_VERDICTS_MISMATCH`·`EVIDENCE_VERDICT_NOT_ALL_PASS_CONSISTENT`. 어느 경우도 `LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND`·`LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED` 등 원장 미제공 사유 없음 | PASS |
| FCB-06 | 정상 독립 원장·내장 단독 비교 → 기존 V3 계약 유지 | `contract_id=IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3`. 내장 스냅샷 단독: `snapshot_consistent=true`, `ledger_independently_verified=false`, `audit_pass=false`, `RESULT_EMBEDDED_LEDGER_SNAPSHOT`, `LEDGER_INDEPENDENT_VERIFICATION_NOT_PERFORMED`, `evidence_claimed_pass=true`, `evidence_self_valid=true`. 독립 원장: `audit_pass=true`, `ledger_independently_verified=true`, `snapshot_consistent=true`, `LEDGER_DB_READ`, `READ_ONLY_URI_MODE_RO_IMMUTABLE_1`, `ledger_observation_complete=true`, blocking `[]`; `evidence_obj` 생략 호출도 `audit_pass=true` | PASS |
| FCB-07 | 최종 보고서와 원시 JSON 식별값 → 일치 또는 서로 다른 실행임을 명시 | 동결 보고서/요청서 인용 `0d4e7f00…e8fd`·`10a8ce…/315827…`은 동결 원시 JSON(`f2bde926…c7fc`, `d4030335…8144 → d02b04f0…4df5`)과 불일치 확인. 원인 기록 + 이번 라운드 최종 원시 JSON 기준 정정값 수록(아래 5절). 동일 절차 재실측이 또 다른 SHA를 냄을 실증(`947f4f65…038f → a2d970bb…20ac`) | PASS |

---

## 4. `CBOUND-F02` (Medium) — 부정 시험 검출력 보완 (`FCB-05`)

- 기존 `ELR1-F06-NORMAL_PASS_REQUIRES_VALIDATED_EVIDENCE_AND_CHAIN`의 1행 변경(`ledger_path` 추가)은 **그대로 보존**했고 기존 시험 자체는 다시 수정하지 않았다(동결 224건 회귀 유지).
- 후속 합성 반례로 **정상 독립 원장을 명시적으로 전달한 상태에서** 증거 검증 표시 실패·실제 검증 실패·판정 불일치 각각이 **원장 미제공이 아니라 해당 증거 검증 차단 사유**로 non-PASS가 됨을 `FCB-05`에서 직접 단언했다(위 표 FCB-05 행). 연결 false 반례는 기존 `CB-10`이 이미 정상 원장으로 다루므로 중복 개발하지 않았다. 정상 대조군 `audit_pass=true` 유지.

---

## 5. `CBOUND-F03` (Low) — 해시 인용 불일치 정정 (`FCB-07`, `hash-citation-errata.json`)

### 5.1 확인된 불일치 (동결 보고서/요청서 vs 동결 원시 JSON)

| 자료 | CB-07 ledger DB SHA-256 | 교정 전 TCLOS-F02 ledger file SHA-256 |
|---|---|---|
| 동결 보고서/요청서 인용 | `0d4e7f00…e8fd` | `10a8ce…` → `315827…` |
| 동결 `test-results.json` CB-07 / `pre-fix-consumer-boundary-repro.json` TCLOS-F02 | `f2bde9267af1e9c45261f9732a72112c194421efdb798fcf0731fb3ee575c7fc` (before==after) | `d403033595d7463d0830d4e082a924ed1977ca88cc12cfcbf99c10e0a1378144` → `d02b04f0176ea3f836beaed6e49da56273a494a01c3bc154d0cd912d13a14df5` |

- 두 인용 축약값은 동결 폴더의 어떤 원시 JSON에도 존재하지 않는다. 동결 원시 JSON 안에서는 CB-07의 before==after 일관성, TCLOS-F02의 자동 수리 방향(파일 변경)이 그대로 성립한다.

### 5.2 원인 (분류: `DIFFERENT_EXECUTION_CITATION` — 서로 다른 실행의 인용)

- 합성 원장 DB/파일은 실행마다 새로 생성되며 `created_at_utc`·`updated_at_utc`·`state_transitions.at_utc`·`ledger_events.at_utc` 등 **현재 시각 문자열이 행 내용에 포함**되어 바이트(SHA-256)가 매 실행 달라진다.
- consumer-boundary 라운드에서 보고서/요청서는 먼저 완료된 실행의 출력에서 SHA를 인용해 작성됐고, 그 뒤 'before 스냅샷·전체 시험·교정 전 재현'을 **다시 실행**하면서 `test-results.json`과 `pre-fix-consumer-boundary-repro.json`이 새 실행 결과로 덮어써졌다(보고서 문구는 갱신되지 않음). 따라서 인용값은 **덮어써져 보존되지 않은 이전 실행**의 값이며, 그때의 원시 JSON은 최종 산출물에 남아 있지 않아 동일 실행 대조로 재확인할 수 없다(정직 고지).
- 실증: 이번 라운드에서 같은 TCLOS-F02 자동 수리 절차를 동결 `trust-closure-01` 41파일 바이트 사본에서 다시 실측한 결과 `947f4f65…038f → a2d970bb…20ac`로, 동결 원시 JSON(`d403…→d02b…`)과도 다르다(`dynamic_hash_evidence.same_procedure_different_execution_different_sha=true`; `pre-fix-cb-final-repro.json`의 `results.TCLOS-F02_HASH_REMEASURE`).
- 동결 보고서/요청서 원본은 수정하지 않았고(310파일 무변경), 후속 정정 기록 `hash-citation-errata.json`으로 연결했다.

### 5.3 이번 라운드 최종 원시 JSON 기준 정정값 (보고서 기재값)

<!-- CURRENT-CITATIONS:BEGIN -->
- CB-07 ledger DB SHA-256: `6e4b943b8afeb90e1eb82ae18d61678b1653a2628ad740f0600aece3e42af901`
- 교정 전 TCLOS-F02 ledger file SHA-256 (before): `947f4f652700543dc80ac6457b76d1fd13898260a86e0fc8303b2fc183c3038f`
- 교정 전 TCLOS-F02 ledger file SHA-256 (after): `a2d970bb67b8f5558910395bb16a9cff862c7577269ad23b9b5028e0dc4620ac`
<!-- CURRENT-CITATIONS:END -->

- 위 3개 값은 `test-results.json`(`tests[id=CB-07].detail.ledger_db_sha256`, `read_binding.db_sha256_before|after`, `consumer.ledger_db_sha256_before|after` 모두 동일값)과 `pre-fix-cb-final-repro.json`(`results.TCLOS-F02_HASH_REMEASURE.missing_trigger.file_sha_before|after`)에서 자동 추출된 값이며, `hash-citation-errata.json`의 `corrected_citation_from_this_round_raw_json`과 동일하다. 사후 기계 검증 결과는 `report-citation-check.json`에 있다.
- 이번 라운드 `test-results.json`은 **최종 실행 1회분**으로 고정했고, 그 이후 재실행하지 않았다(재실행 시 CB-07 SHA가 또 바뀌므로 보고서 인용과 원시 JSON을 분리하지 않기 위함).

---

## 6. 교정 전 재현 (`pre-fix-cb-final-repro.json`)

- 방법: 동결 `consumer-boundary-01` 45파일을 임시 루트 별도 사본(`prefix_copy`)으로 바이트 복사하고 사본의 `iaas_exec_common.py` 경로 상수 2개(`OUT_DIR`, `TMP_ROOT`)와 `fixture_synthetic_child.py` 쓰기 경로 상수 1개만 적응해 교정 전 코드를 실제 실행·import했다(`copy_source_unchanged_during_repro=true`, `consumer_boundary_45_originals_unchanged=true`(45파일 전후 hash 동일), `trust_closure_41_originals_unchanged=true`).
- 결과: **`CBOUND-F01` `reproduced=true`** (하위 3/3)

| 하위 반례 | 교정 전 실측(원문 기록) | 교정 후 대응 |
|---|---|---|
| A. 정상 DB(`COMPLETED`) + 실제 라이브 WAL 4,152B(WAL-only 커밋 `state=VERIFIED`) + `-wal chmod 000` | WAL 상태에 `observed` 키 없음, `bytes=null`·`error=PermissionError…`; before==after 동일 오류 상태 → `read_strategy=READ_ONLY_URI_MODE_RO_IMMUTABLE_1`로 빠져 `found=true`, `ledger_state=COMPLETED`(stale), `sidecar_files_unchanged=true`, `ledger_files_unchanged=true`, **`ledger_independently_verified=true`, `audit_pass=true`** | FCB-01: 즉시 차단(`LEDGER_WAL_UNOBSERVED:EXISTS_BUT_UNREADABLE:…`), `ledger_independently_verified=false`, `audit_pass=false`, `ledger_files_unchanged=null` |
| B. 0바이트 `-wal` + `read_bytes`가 전후 모두 `OSError(EIO)` | 동일 오류 상태 승격 → `ledger_files_unchanged=true`, `ledger_independently_verified=true`, `audit_pass=true` | FCB-02(b): before 관측·after 미관측 → `ledger_files_unchanged=null`, `audit_pass=false` |
| C. WAL `Path.is_file()`이 PermissionError → `exists=null` | 동일 미확인 상태 승격 → `ledger_files_unchanged=true`, `audit_pass=true` | FCB-04(b): `LEDGER_WAL_UNOBSERVED:EXISTENCE_UNKNOWN:…`, `audit_pass=false` |

- 부수 재실측(위 5절): `TCLOS-F02_HASH_REMEASURE` `reproduced=true` — 동결 `trust-closure-01` 41파일 사본에서 누락 트리거(`ledger_events_no_delete`) 자동 재생성(`triggers_after`에 재생성 확인), 파일 SHA `947f4f65…038f → a2d970bb…20ac` 변경.

---

## 7. 계약 변경 여부

- 이번 라운드는 **소비 계약 기대값 변경 없음**: `CONS-10`, `ELR1-F06-NORMAL…`을 포함한 기존 224건 시험 ID·기대값 모두 유지(224/224 PASS). `IAAS-VERDICT-CONSUMPTION-CONTRACT-CONSUMER-BOUNDARY-V3` ID 유지, `FCB-06`·`GLOBAL-CB-FINAL-CONTRACT-V3-PRESERVED`로 확인.
- `consumer-boundary-contract-change-log.json`은 직전 라운드의 명시적 계약 변경 2건(`CONS-10`, `ELR1-F06-NORMAL…`) 기록으로, `run_all_tests.py`가 재생성했으며 내용·검증(`GLOBAL-CONSUMER-BOUNDARY-CONTRACT-CHANGE-*`) 모두 PASS다.
- `ex07_evidence.py` 계약 `rules`/`concepts`에는 CBOUND-F01 관측 완전성 문구 1건과 `ledger_independently_verified` 정의 보강만 추가했다(기대값 변경 아님).

---

## 8. 동결 310파일 무변경 증명 (`frozen-310-unchanged-proof.json`)

- 방법: 교정 착수 전 `frozen_310_snapshot.py --before`로 310파일 전체 경로별 SHA-256 스냅샷을 임시 루트에 저장하고, 전체 시험 실행 직후 `run_all_tests.py` 안에서 `--after`(재산출) 대조. 임시 스냅샷은 정리 단계에서 삭제, 증명 JSON만 보존.
- **전체 aggregate SHA-256: `d8d7673a6b1e27493dc3cef1a77e30edc12f21937ce57849016f15fe7bd640d3` (before == after)**, `identical=true`, `changed=[]`, `missing=[]`, `added=[]`, before/after 모두 310파일 / 17,738,988B.

| 그룹 | 파일 수 | 바이트 | aggregate SHA-256 |
|---|---:|---:|---|
| FROZEN_112 (v1.0.0 초기 동결: 제품 68 + 도구 44) | 112 | 12,050,981 | `708d637bc22842488423ad32de2ef284cfaa1f115fbf8ffdb366f1d380d00537` |
| V100_30 (`iaas-execution-layer-01/`) | 30 | 533,408 | `773f7a6ffa25010a7eacd8a4cbf6d6965f220d9248f6b7a29e76eb6479d956b9` |
| R1_35 (`iaas-execution-layer-r1/`) | 35 | 982,029 | `4648cac97f100d85ddf8e84b1c6db16f6c407d134d4c9284830868b0fbf24e3f` |
| TRACK_A_9 (`iaas-track-a-early-interop-20261228/`) | 9 | 129,460 | `5600169b736e69427b88508e06476977be1be9427cf4ccba03cb10f8407bf56e` |
| R1_REMED_38 (`iaas-execution-layer-r1-remed/`) | 38 | 1,119,025 | `978a19642ae88df6c81a82d4d8b3c4ff5bd13cb2ded3dde6527c4c714b4fc912` |
| TRUST_CLOSURE_41 (`iaas-execution-layer-trust-closure-01/`) | 41 | 1,385,387 | `2e187f1fd02b3c93d81161191c0177da50e1137e25eae62b175f80f2c7f97960` |
| **CONSUMER_BOUNDARY_45 (`iaas-execution-layer-consumer-boundary-01/`)** | **45** | **1,538,698** | `a5b80d21ab92077a9810b14da7b7a2a365fffba7ad5d045feb9842d6663a4993` |
| **합계** | **310** | **17,738,988** | `d8d7673a…40d3` |

- 서브 핀 일치: 동결 265 `e06030d2618404a33cc9c61637eb65e3d1b9ddb1367c89881e9ac2ccbd73ea52`, 224 `52630a24…6b3b0`, 186 `6902d04b…8066`, Trust-Closure 41 `2e187f1f…7960`, Consumer-Boundary 45 `a5b80d21…4993` (before==after). 교정 작업·시험·재현은 전부 신규 폴더와 임시 루트에서만 수행했고 동결 폴더 310파일은 열람(읽기) 외 쓰기는 없었다.

---

## 9. 자원·관측 (`resource-usage.json`, `observation-metrics.json`)

| 항목 | 한도 | 관측값 | 관측 방법 / 한계 |
|---|---|---|---|
| 임시 파일 피크 | 30 | **24** | 인프로세스 샘플러 스레드 5ms 간격 22,126회 샘플링(연속 관측 아님) |
| 임시 바이트 피크 | 50,000,000B | **639,197B** | 동일 샘플러 |
| 정리 후 잔여 | 0 | **0파일 / 0B** | 종료 후 자체 임시 루트 전체 순회(디렉터리도 제거) |
| 실행 시간 | 300s | **117.3s** | 단조 시계 |
| 자동 재시도 | 0 | **0** | 인프로세스 카운터(재시도 코드 경로 없음) |
| 허용 루트 쓰기 | — | 499회 / 1,845,311B (`tmp_root` 490, `out_dir` 9) | 자체 쓰기 래퍼 카운터(프로세스 내부만; 자식 프로세스 쓰기는 RLIMIT_FSIZE=0 커널 강제) |
| 거부된 허용 외 쓰기 시도 | — | 3 | 쓰기 래퍼가 `WriteBoundaryError` 발생시킨 횟수 |
| **OS 수준 허용 외 쓰기 전수 관측** | — | **`null` (UNOBSERVED)** | 오프라인 환경에 OS 전수 파일시스템 감사 없음 — 자체 래퍼 카운터만 존재. 숨기지 않고 미관측으로 표기 |
| **추가 과금** | 0원 | **`null` (UNOBSERVED)** | 오프라인·청구 피드 없음. 비용 `$0`은 정책 한도이며 계측값은 미관측 |

---

## 10. 재현 방법

```
cd /workspace/downloads/iaas-execution-layer-cb-final-01
python3 -I -B -S frozen_310_snapshot.py --before     # 동결 310 전 스냅샷 (임시 루트)
python3 -I -B -S cb_final_pre_fix_repro.py --out pre-fix-cb-final-repro.json   # 교정 전 CBOUND-F01 재현
python3 -I -B -S run_all_tests.py                    # 238 시험 → test-results.json, errata, proof, resource
python3 -I -B -S verify_report_citations.py          # 보고서 인용 == 이번 라운드 원시 JSON 검증
sha256sum -c SHA256SUMS.txt                          # 전 파일 OK
```
- `run_all_tests.py`는 종료 시 임시 루트를 스스로 정리한다(잔여 0). `cb_final_pre_fix_repro.py`도 자신의 사본·작업 디렉터리를 정리한다.
- 재실행 시 `frozen_310_snapshot.py --before`를 먼저 다시 찍어야 `frozen-310-unchanged-proof.json`이 갱신된다. **재실행하면 합성 원장 SHA(FCB-07·CB-07)가 달라지므로** 보고서 인용값·`hash-citation-errata.json`·`report-citation-check.json`도 함께 다시 만들어야 한다(5.2절 원인 그대로).

---

## 11. 안전 경계·정직 고지 / 미관측 항목

- **실행 경계**: 합성 fixture 자식(`fixture_synthetic_child.py`)과 오류 주입·파일 권한/통계 오류 주입만 실행했다. 실제 제품 663건은 한 번도 실행하지 않았고 `real_candidate_executed=false`, `independent_execution=false`, `fixture_only=true`다.
- **EX-10 후속 초안**: `ex10-next-real-execution-approval-draft-trust-closure.json` / `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` — `draft_status=NOT_READY`, `overall_status=BLOCKED`, `fixed_regression_total=663`, 준비 게이트 5개 `UNCONFIRMED`, `tr_gates_confirmed=0/5`, 고정 회귀 663건 `NOT_RUN` (`ex10_approval_package.py` 무수정, 기존 파일명 그대로 `layer_version=1.3.1-cb-final-patch`로 재생성).
- **관측 한계**: `immutable=1`은 원본 불변 선언 모드이므로 조회 중 외부 변경은 전후 DB·WAL·SHM 관측(SHA 비교)으로만 감지한다(OS 잠금·스냅샷 미사용). 이번 교정으로 **관측 자체가 실패한 경우**는 무변경으로 승격하지 않고 차단한다. WAL이 0보다 큰 바이트로 확인된 경우의 섀도 사본 읽기(`READ_ONLY_SHADOW_COPY_WITH_WAL`)는 FCB-03에서 WAL-only 상태 반영·COMPLETED 커밋 반영을 직접 단언했다.
- **SHM 처리**: SHM을 WAL과 같은 영속 데이터로 가정하지 않는다. 다만 조회 전후 무변경을 확인하지 못한 SHM은 `shm_observed=false`·`ledger_files_unchanged=null`로 두고 `LEDGER_SHM_UNOBSERVED`로 차단한다(FCB-04(c)).
- **차단 사유 부수 항목**: WAL 미관측으로 `found=false`가 되면 기존 CB-04(원장 DB 미존재) 경로와 동일하게 `LEDGER_UNAVAILABLE_OR_EXECUTION_NOT_FOUND`와 결속 평가의 부수 차단 사유(`EVIDENCE_FILE_SHA_NOT_BOUND_TO_LEDGER` 등)가 함께 붙는다. 이는 원장을 읽지 못한 결과이며 `audit_pass=false`를 유지한다.
- **해시 인용 정직 고지**: 동결 보고서가 인용한 `0d4e7f00…`·`10a8ce…/315827…`의 원래 실행 원시 JSON은 최종 산출물에 보존돼 있지 않아 재대조가 불가능하다. 확인 가능한 사실은 (i) 동결 원시 JSON과 불일치, (ii) 같은 절차의 새 실행마다 SHA가 달라짐, (iii) 이번 라운드 원시 JSON 기준 정정값과 보고서 인용의 완전 일치(5.3절, `report-citation-check.json`)다.
- **미관측**: OS 수준 전수 파일시스템 쓰기 감사와 실제 청구는 미관측(`null`)이다. 자식 프로세스 쓰기 강제는 `RLIMIT_FSIZE=0` 커널 강제이며 인앱 텔레메트리에 합산되지 않는다.
- **업로드**: GitHub 등 외부 게시는 수행하지 않았다(메인에서 완료 보고 후 자동 게시 예정). `D-03` 자료·코드와 완전 분리(IAAS 전용).

---

## 12. 산출물 (`/workspace/downloads/iaas-execution-layer-cb-final-01/`, 자기 제외 `SHA256SUMS.txt`)

| 파일 | 역할 |
|---|---|
| `00-CB-FINAL-01-REPORT.md` | 이 보고서 |
| `SHA256SUMS.txt` | 자기 제외 비순환 SHA-256 목록 (`sha256sum -c` 전건 OK) |
| `test-results.json` | 전체 238 시험 결과·신규 GLOBAL 7 검사·경계 플래그 (이번 라운드 최종 1회분) |
| `pre-fix-cb-final-repro.json` | 교정 전 `CBOUND-F01` 재현(3/3) + TCLOS-F02 해시 재실측 |
| `hash-citation-errata.json` | `CBOUND-F03` 해시 인용 불일치 2건 원인·분류·이번 라운드 정정값 |
| `report-citation-check.json` | 보고서 5.3절 인용값 == 이번 라운드 원시 JSON/errata 값 기계 검증 결과 |
| `verify_report_citations.py` | 위 검증 스크립트(FCB-07 보고서 인용 검증) |
| `frozen-310-unchanged-proof.json` | 동결 310파일(265 + CB 45) 전후 무변경 증명 |
| `resource-usage.json`, `observation-metrics.json` | 자원·관측 기록(미관측 항목 `null` 명시) |
| `cb_final_harness.py` | 신규 `FCB-01~07` 시험 하니스 |
| `cb_final_pre_fix_repro.py` | 교정 전 재현 스크립트(동결 45 + trust-closure 41 바이트 사본) |
| `frozen_310_snapshot.py` | 동결 310 전후 스냅샷 도구 |
| `ex07_evidence.py` | `CBOUND-F01` 핵심 교정(observed·WAL/부재 분리·전후 관측 실패 승격 금지) |
| `iaas_exec_common.py`, `run_all_tests.py` | 계층 상수(1.3.1-cb-final-patch), 실행기·FCB/errata/310 동결/신규 GLOBAL |
| `consumer_boundary_harness.py`, `consumer_boundary_pre_fix_repro.py`, `frozen_265_snapshot.py` | 직전 라운드 하니스·도구 사본(바이트 동일 보존) |
| `frozen_186/224/265_snapshot.py`, `frozen-baseline-142-sha256.json` | 이전 동결 스냅샷 도구·기준선 |
| `ex01`~`ex06`, `ex08_pipeline.py`, `ex08_fault_harness.py`, `ex09_track_bc_bridge.py`, `ex10_approval_package.py`, `fixture_synthetic_child.py`, `elr1_remed_harness.py`, `trust_closure_harness.py`, `r1_compound_harness.py`, 스키마 5종 | 기존 계보 사본(무수정) |
| `evidence-sample-*.json`, `ex08-fault-matrix-results.json`, `ex09-track-bc-bridge-results.json`, `el08-readonly-analysis.json`, `consumer-boundary-contract-change-log.json`, `ex10-next-real-execution-approval-draft-trust-closure.json`, `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` | 재생성 참조 산출물 |

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 감사 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. round 4 회신처럼 ① 전체 판정과 근거, ② `CBOUND-F01~03` 항목별 판정 표(항목·판정·근거·확인 파일·행·시험 ID), ③ `FCB-01~07` 확인 결과, ④ 계약 변경 여부(이번 라운드 계약 변경 없음·V3 계약 유지) 검토, ⑤ 해시 인용 정정(`CBOUND-F03`/`FCB-07`) 검토, ⑥ 원문 코드 대조 근거(파일:행 인용), ⑦ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑧ 시험 결과·교정 전 반례 재현·동결 310파일 불변 주장에 대한 검토, ⑨ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-EL-R1-CB-FINAL-PILOT-005"`
- `reply_to_message_id`: `"MSG-f32c4ae5326106c23f7f6ae12f96aac5"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `5` (같은 실행 계층 감사 스레드의 5라운드; 1라운드 `IAAS-EL-R1-PILOT-001` FAIL, 2라운드 `IAAS-EL-R1-REMED-PILOT-002` FAIL, 3라운드 `IAAS-EL-R1-TRUST-CLOSURE-PILOT-003` FAIL, 4라운드 `IAAS-EL-R1-CONSUMER-BOUNDARY-PILOT-004` FAIL)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(`CBOUND-F01~03` 교정과 `FCB-01~07`을 모두 확인) / `"FAIL"`(미흡·결함 발견) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `cbound_assessment`: **3개 항목**(`CBOUND-F01`~`CBOUND-F03`) 배열. 각 원소: `{"id": "CBOUND-F01", "verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·시험 ID"}`
- `fcb_verification`: `FCB-01~07` 확인 결과. 예: `{"fcb_01_07": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인 시험 ID·근거", "fcb_items": [{"id": "FCB-01", "verdict": "PASS", "summary": "…", "evidence_ref": "…"}, …]}` (항목별 배열 `fcb_items` 7개를 포함해 주세요)
- `citation_correction_review`: (권장) 해시 인용 정정(`CBOUND-F03`/`FCB-07`) 검토. 예: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "…", "evidence_ref": "…"}`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `cb-final/00-CB-FINAL-01-REPORT.md`, `cb-final/ex07_evidence.py` 등). 최소한 `REQUEST`와 `cb-final/00-CB-FINAL-01-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-29T02:30:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover` — round 4와 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-EL-R1-CB-FINAL-PILOT-005",
  "reply_to_message_id": "MSG-f32c4ae5326106c23f7f6ae12f96aac5",
  "round": 5,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "cbound_assessment": [
    {"id": "CBOUND-F01", "verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  ],
  "fcb_verification": {"fcb_01_07": "PASS", "summary": "...", "evidence_ref": "...", "fcb_items": [{"id": "FCB-01", "verdict": "PASS", "summary": "...", "evidence_ref": "..."}]},
  "citation_correction_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "cb-final/00-CB-FINAL-01-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-29T02:00:00Z"
}
```

