# 01 — IAAS 실제 실행 브릿지 R2 (`IAAS-REAL-EXECUTION-BRIDGE-01-R2`) 독립 기술 검토 요청서 (`IAAS-BRIDGE-01-R2-PILOT-012`)

- 케이스 ID: `IAAS-BRIDGE-01-R2-PILOT-012` · 파일럿 ID: `IAAS-BRIDGE-01-R2-PILOT-012` · 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R2` — Astra Handover v14.1 (`FAIL`, `REB2-N01~N07` + `REB2-OBS-01`) 대응 `R2-A~R2-H` 일괄 교정 + 합성 전용 `EX-08`급 단일 흐름 통합 파이프라인(R2) **32파일** 독립 검토 의견 요청
- 검토 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R2` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`**
- 회신 대상(`in_reply_to`): `IAAS-REAL-EXECUTION-BRIDGE-01` (Astra **Handover v14.1**, `IAAS-BRIDGE-01-R1-PILOT-011` Round 2 판정 **`FAIL`** — 신규 지적 `REB2-N01` Critical 1 · `REB2-N02~N05` High 4 · `REB2-N06~N07` Medium 2 · `REB2-OBS-01` Medium 비차단 1; 회신 원문 `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R1-PILOT-011-R2/reply-raw.txt`, 115,728B, 2,436줄, SHA-256 `daed21bd66710e8ce9d310479241497a35b5d12c70c9cdb582cbd27878b33256`)
- **이 요청은 실제 실행 브릿지(`BRIDGE-01`) 스레드의 R2 재검토(round 3)입니다.** READINESS-01 스레드(Round 5 `PASS`로 종결)나 실행 제어 계층 EL-R1 스레드(`CB-FINAL Pilot-005 = PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#178608` 선택 카드("① `IAAS-REAL-EXECUTION-BRIDGE-01-R2` 제한 교정 착수 — `REB2-N01~07` + `OBS-01`, 기존 626엔트리 무변경, 완료 시 `Pilot-012` 자동 게시") · HK `#178255` · HK `#178502`("압축말고 링크주면 되자너") · HK `#176057`(감사자료 전용 `rhk103/DART-` 완료 시 자동 게시 지시)
- 생성: 2026-12-30T00:16:07Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-4a4cef6168f791cc23429be89aa7e46a` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `bridge-01-r2/` **32파일**은 R2 산출물 **원본 바이트 그대로**입니다(`bridge-01-r2/SHA256SUMS.txt` **31/31 OK**, 자기 제외·비순환; 상위 `SHA256SUMS.txt` **34/34 OK** = 제어 2파일 + `bridge-01-r2/` 32파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `16bcc23daa001e413aee335889c8159c67b05054`(현재 `main` HEAD, 직전 IAAS 게시물 `iaas-bridge-01-r1-pilot-011/` — 같은 `BRIDGE-01` 스레드 R1)입니다. 그 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Handover v14.1(`IAAS-BRIDGE-01-R1-PILOT-011` Round 2 판정 **`FAIL`**, `FAIL_LIMITED_R2_REMEDIATION_REQUIRED`)의 지적 **`REB2-N01~N07`**(Critical 1 · High 4 · Medium 2)과 비차단 관찰 **`REB2-OBS-01`** 전부에 대응해 `IAAS-REAL-EXECUTION-BRIDGE-01-R2`를 완료했습니다. 세부 교정(`R2-A~R2-H`)과 R2 합성 전용 `EX-08`급 단일 흐름 통합 파이프라인이 지적의 원인을 실제로 제거했는지 원문 코드·JSON·문서 기준으로 독립 재검토해 주세요. 각 지적은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 판정해 주세요.
2. 특히 아래 **10가지 핵심 검토 항목**(`focus_reviews`)을 중점 확인해 주세요: ① **운영 계약 모의 성공과 실제 권한 발급의 분리**(R2-A — 결정값 5분류·종료코드 `ALLOW_REAL_DISPATCH` 0 / `SYNTHETIC_VALIDATION_PASS` 10 / `AWAITING_DISPATCH_REQUEST` 11 / `PRODUCTION_CONTRACT_SIMULATION_PASS` 12 / `BLOCKED` 78, `REAL_EXECUTION_LAYER_READY=False` 모듈 상수, `classify_decision`, HK 지정 3중 일치, 하드 불변조건 2중), ② **PRE-A 원문 독립 재계산·발급 전 생성 계약**(R2-B — `bridge_phase_evidence.py`, 승인 필드 금지, digest 재계산, 28개 관측 항목·보호축·환경·후보 결합, 발급 후 링크·해시 사슬), ③ **Supervisor 필수 gate·명시적 GO 기록 성공**(R2-C — 우회 제거, `on_gate_sent` 필수, 정확히 `{"ok": true}`만 성공, 미확인 불확실 보존, 합성 단위시험 진입 분리), ④ **승인~runtime 단일 명령 핀 신뢰 기준**(R2-D — 승인 핀 필수화, `single_trust_anchor_check`, 원장 핀 보유, gate 핀 단일 출처, 파이프라인 사전 차단), ⑤ **실제 저장·봉인 증거의 내용 동일성**(R2-E — 기존 증거 충돌 거부, `O_EXCL` 전용 생성+읽기 회귀, 생성↔디스크 바이트 동일 필수, 디스크 재독해 의미 검증), ⑥ **명시적 종결과 재시작 회복 판정**(R2-F — `ABORTED` 전이·`abort()`, `EXECUTION_ABORTED`, `evidence-incomplete.json`, `BLOCKED` 종결, `recover`/재개방 판정), ⑦ **최신 실행 의존성 매니페스트**(R2-G — `bridge_dependency_manifest.py`, `execution-input-manifest.json`, AST import closure 11파일, 기존 50 부재 모듈 4종 명시, 원위치 측정 대상), ⑧ **관측 구간과 무변경 보증의 분리**(R2-H — `observation_window`, 4시점 대조, `claim_scope` 연속 무변경 보증 아님, 626 중복 미제거 관리 집계, 그리고 `08:49 KST` R1 4파일 덮어쓰기→바이트 복원 사고의 투명 기재), ⑨ **R2 합성 통합 파이프라인**(`synthetic-pipeline-trial.json` — `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, 디스크 재독해·봉인·독립 비교 `all_match=true`), ⑩ **회귀·교정 전 재현·보존 626·경계**(교정 전 반례 8/8, 전체 시험 130/130, 보존 626엔트리 `0/0/0`, `d03_isolated`, 실제 제품 663건 0회).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(`REB2-N01`~`REB2-N07` + `REB2-OBS-01` = 8항목), `test_verification`(130 시험 재검증 집계), `pre_fix_repro_verification`(8건 재현 집계), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-BRIDGE-01-R2-REPORT.md` 본문을 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 35파일 전체를 담은 **단일 원문 번들**(`all35.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R2 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER=NOT_READY`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r2-pilot-012/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r2-pilot-012/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 + `bridge-01-r2/` 32파일 = 34줄 체크섬, 자기 제외 비순환, 34/34 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r2-pilot-012/SHA256SUMS.txt` |

### 1.2 `bridge-01-r2/` — `IAAS-REAL-EXECUTION-BRIDGE-01-R2` 32파일 (원본 그대로, 1,403,369B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r2-pilot-012/bridge-01-r2/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `bridge-01-r2/00-BRIDGE-01-R2-REPORT.md` | 36,420 | `e87acd4c820a56a83e5c0e1b90d91cd95eb4bd6be37274c715f79a4c07741cd7` | R2 종합 보고서 (REB2-N01~07 + OBS-01 대응표·R2-A~H·교정 전 재현 8/8·130/130·R2 합성 파이프라인·보존 626·투명 기재 6.1절·한계) |
| `bridge-01-r2/SHA256SUMS.txt` | 2,835 | `e24dc36d82db03fddb68f47b7740803fdfba4c954e7a5e3b7f275f78d100794e` | bridge-01-r2 31파일 체크섬 목록 (자기 제외, 비순환, 31/31 OK; 원본 그대로) |
| `bridge-01-r2/bridge_approval.py` | 71,693 | `e44b46a4f6aa78e8f7984018bf17276a0fa2900a0dfc50b4a80f8de80d33767a` | R2-A/B 승인 검증기 (결정값 5분류·REAL_EXECUTION_LAYER_READY=False 모듈 상수·HK 지정 3중 일치·PRE-A digest 결합·명령 핀 필수) |
| `bridge-01-r2/bridge_boundary.py` | 20,779 | `090c9c10dc677c8b734323576882d2f95abd7975d89661c04c598690ada7fbf8` | R2 보호 루트 + safe_create_bytes_exclusive (O_EXCL·O_NOFOLLOW·fsync·읽기 회귀) |
| `bridge-01-r2/bridge_command_pins.py` | 14,848 | `49d415741954430effb16e767229f7bec22ca43cc6e61dc7e04938ada1cea6cf` | R2-D 단일 신뢰 앵커 (single_trust_anchor_check — 승인=요청=핀객체=원장=gate) |
| `bridge-01-r2/bridge_dependency_manifest.py` | 17,815 | `f7b4b985a5fc5de54d35d919e061fa20d1acfbde4b96ce849f99a533236d6860` | R2-G 실행 의존성 매니페스트 빌더·검증기 (AST import closure·원위치 측정 대상·이식 분류) |
| `bridge-01-r2/bridge_evidence.py` | 12,479 | `3727839aa963de5cc308e70b3073515dfbf802280193017f7d9b9ed943e08708` | 증거 조립·검증 (command_pin_sha256 결합·자식 런타임 핀 대조·후보 ID 필수) |
| `bridge-01-r2/bridge_ledger.py` | 50,546 | `87ea9594cf7edeb8fa1cb88fb8e329142e4ef3221a9dc69e533e672e90abc19a` | R2-D/F 영속 단일사용 원장 (스키마 bridge-1-r2·command_pin_sha256 컬럼·ABORTED 전이·abort()) |
| `bridge-01-r2/bridge_manifest_verify.py` | 15,329 | `f2ff083401a55e283c23a7b1853cd4022a74d4a0a06393913bd3ecc4035dd812` | R1-F/REB-E 매니페스트 검증기 (변경 없음, 회귀 유지) |
| `bridge-01-r2/bridge_phase_evidence.py` | 21,174 | `033395ec4548c171d44d45787f6bee17ee8c4d2ccea85c769ffd574e88448735` | R2-B PRE-A 원문 레코드·digest 독립 재계산·발급 후 링크·단계별 결합·event_digest 사슬 (신규) |
| `bridge-01-r2/bridge_pipeline.py` | 55,394 | `e37b2acfd4a6aef06d34f3404a44087351c70ad7bdc37e30491e35446ea29a5f` | R2-D/E/F 합성 EX-08급 단일 흐름 통합 파이프라인 (핀 사전 차단·충돌 거부·디스크 재독해·명시 종결·회복 판정) |
| `bridge-01-r2/bridge_precheck_guard.py` | 42,728 | `4395e87f93a2310bce768a34cb7ba91bba5fd9777904da9112b0a1776bcdf7c8` | R1-D 사전검사 완전성 (변경 없음, 회귀 유지) |
| `bridge-01-r2/bridge_supervisor.py` | 44,305 | `0af2c0746a4827072bd46b203747c0ae059c204b63b42ef1be6f1326b9b7f937` | R2-C/D Supervisor 진입 계약 (gate 필수·on_gate_sent 필수·명시적 {"ok":true}만 성공·불확실 원장 확인·단일 핀) |
| `bridge-01-r2/bridge_test_child.py` | 4,563 | `29f441dd9e7286fc841c89cb384e08dcf6b7fe03e37d039e69f7d1bdbef4fc49` | 합성 시험 자식 (제품 아님, emit_result·emit_bad_result 모드) |
| `bridge-01-r2/build_execution_dependency_manifest.py` | 1,587 | `492aaaa916195d304f9d2e404fbf5534fa7b19416073e8c7830ce2d1c1bbc472` | R2 실행 의존성 매니페스트 빌드 스크립트 |
| `bridge-01-r2/capture_r2_preservation_snapshot.py` | 10,764 | `8f90ea4a394b66561ebdbea3aef2a077978e7cad5a9d4133df1c622fb65d57c0` | R2 보존 스냅샷 캡처 스크립트 (626 엔트리·measurement_scope_note) |
| `bridge-01-r2/compare_r2_preservation.py` | 10,124 | `2f9769c16ad3665161c38716d6226a887b77f5cbdece9a63fb67390e21cf003c` | R2 보존 전후 대조 스크립트 (observation_window·4시점·claim_scope) |
| `bridge-01-r2/emit_synthetic_trial_artifact.py` | 8,833 | `ef38a14d680ff80b895ae444cdb712e5d38545f4ffd4e036bd2a8e4e8b18216b` | R2 합성 통합 1회 시험 산출물 생성 스크립트 |
| `bridge-01-r2/execution-input-manifest.json` | 14,280 | `36f3469286a9573fa6c7efa7a382e95bdbaa90ab50be445f4bee4c3f014944b9` | R2 최신 실행 의존성 매니페스트 (11파일 AST closure·legacy 4집합 참조·원위치 64/387/frozen 5·이식 분류) |
| `bridge-01-r2/final-validation.json` | 7,746 | `1bcc3f4f14a7157aebe8ab8c9031a96fd8a14fa15e12118bf761b376981a7fbf` | 최종 검증 (전 파일 UTF-8·임시 잔존 0·보존 626 동일·시험 130/130·원본 20/20·R1 27/27, all_valid=true) |
| `bridge-01-r2/finalize_r2_validation.py` | 13,019 | `1535c3d7844252036719f4ba9c98d2207bff3fb6642291113623ff6a8bd1e4f2` | 최종 검증 스크립트 |
| `bridge-01-r2/pre-fix-counterexamples-r2.json` | 9,741 | `3cc11ca38d42b13110f317b1b6ee7e6de5c5ec467792cf3f2f91661cea721648` | 교정 전 반례 재현 8/8 결과 (R1 28파일 27/27 해시 일치 포함) |
| `bridge-01-r2/preservation-after.json` | 239,834 | `e6872effe5cd9f2681329e7441a5fef2a6510f03154d6b7e9dc1877eab95edf5` | 보존 대상 R2 작업 후 SHA-256 스냅샷 (626 엔트리) |
| `bridge-01-r2/preservation-before.json` | 239,835 | `e38ce89cd41745941c5370b41004559705185d0d5c37e0787e6d0b7f721d3063` | 보존 대상 R2 작업 전 SHA-256 스냅샷 (626 엔트리) |
| `bridge-01-r2/preservation-comparison.json` | 8,132 | `cb67a974158d6fc18c387f8d8108cad1431b00a399230d6e77862e30d9924b26` | 보존 전후 대조 결과 (626엔트리 29,055,616B, 0/0/0, observation_window·claim_scope·4시점) |
| `bridge-01-r2/reproduce_r2_prefix_counterexamples.py` | 28,798 | `a06fa38f2931e2eaed79a888e180b7a14df80bf1e0f0269f5dc491d1a94df608` | 교정 전 반례 재현 스크립트 (R1 읽기 전용 import) |
| `bridge-01-r2/requirements-trace.json` | 23,230 | `b600fa167241ce6d68f3612a9d14763dd4f91968e9b293ecad178a427183f23f` | 요구사항↔시험 추적표 (요구 키 85개·시험 130건, REB2-N01~07·REB2-OBS-01·R2-AP/SG/EV/TR 포함) |
| `bridge-01-r2/run_bridge_r2_tests.py` | 237,398 | `12c4e2ecb166fc22056d9dadb03ec376baf8d87bbb7e8c730222a1370d7b8b48` | 130 시험 실행기 (레거시 102 + R2 28 AP/SG/EV/TR, 표준 라이브러리만) |
| `bridge-01-r2/synthetic-pipeline-trial.json` | 35,284 | `a347b4486c511f92d7383b43dba08e3d19dcfd111e1740e15b08c981f65bec16` | R2 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증 |
| `bridge-01-r2/test-log.txt` | 14,385 | `1c2527f5632502a7588a5aa3fc667f716de501d39ff59d1aa046400c86a45845` | 130 시험 로그 (PASS/FAIL, 09:07:49~09:08:11 KST) |
| `bridge-01-r2/test-results.json` | 89,047 | `9aa25819f7985b120c542249ee8edc9386f6bac1e7f6820434be6643bddb459f` | 130/130 PASS · 0 FAIL 시험 결과 JSON (카운터 전부 0, synthetic_only=true) |
| `bridge-01-r2/trace-consistency-check.json` | 424 | `b911aa162e259b9c2559844d7562b5da03d7a7001671ca3db2f0cfde8d4a7598` | 추적 정합성 검사 (계획 130=결과 130=추적 130, all_consistent=true) |

### 1.3 먼저 읽을 순서 (권장)

1. `bridge-01-r2/00-BRIDGE-01-R2-REPORT.md` — R2 종합 보고서 (`REB2-N01~N07`+`OBS-01` 대응표·R2-A~R2-H·교정 전 반례 8/8·130/130·R2 합성 파이프라인·보존 626·투명 기재 6.1절·한계; 이 요청서 §5에 원문 그대로 수록)
2. `bridge-01-r2/pre-fix-counterexamples-r2.json` · `bridge-01-r2/synthetic-pipeline-trial.json` — 교정 전 반례 재현 8/8(R1 28파일 27/27 해시 일치) · R2 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증
3. `bridge-01-r2/test-results.json` · `bridge-01-r2/test-log.txt` · `bridge-01-r2/requirements-trace.json` · `bridge-01-r2/trace-consistency-check.json` — 130/130 시험 결과·로그·추적표(요구 키 85개)·정합성 검사
4. `bridge-01-r2/bridge_approval.py` · `bridge-01-r2/bridge_phase_evidence.py` — R2-A/B 승인 검증기(결정 5분류·HK 지정 3중 일치·PRE-A 원문 독립 재계산·발급 전 생성)
5. `bridge-01-r2/bridge_supervisor.py` · `bridge-01-r2/bridge_command_pins.py` — R2-C/D Supervisor 필수 gate·명시적 성공·단일 명령 핀 앵커
6. `bridge-01-r2/bridge_pipeline.py` · `bridge-01-r2/bridge_boundary.py` · `bridge-01-r2/bridge_evidence.py` · `bridge-01-r2/bridge_test_child.py` — R2-D/E/F 통합 파이프라인·전용 생성(O_EXCL·fsync·읽기 회귀)·증거 핀 결합·합성 시험 자식
7. `bridge-01-r2/bridge_ledger.py` — R2-D/F 원장(스키마 `bridge-1-r2`, `command_pin_sha256` 컬럼, `ABORTED` 전이·`abort()`)
8. `bridge-01-r2/bridge_dependency_manifest.py` · `bridge-01-r2/execution-input-manifest.json` — R2-G 최신 실행 의존성 매니페스트·이식 분류·원위치 측정 대상
9. `bridge-01-r2/capture_r2_preservation_snapshot.py` · `bridge-01-r2/compare_r2_preservation.py` · `bridge-01-r2/preservation-before.json` · `bridge-01-r2/preservation-after.json` · `bridge-01-r2/preservation-comparison.json` — R2-H 626 스냅샷·전후 대조·관측 범위·4시점 대조
10. `bridge-01-r2/reproduce_r2_prefix_counterexamples.py` · `bridge-01-r2/run_bridge_r2_tests.py` · `bridge-01-r2/emit_synthetic_trial_artifact.py` · `bridge-01-r2/build_execution_dependency_manifest.py` · `bridge-01-r2/finalize_r2_validation.py` · `bridge-01-r2/final-validation.json` · `bridge-01-r2/SHA256SUMS.txt` — 교정 전 반례 재현기·130 시험 실행기·산출물 빌더·최종 검증·원본 체크섬(31/31 OK)
11. `bridge-01-r2/bridge_precheck_guard.py` · `bridge-01-r2/bridge_manifest_verify.py` — R1-D/REB-E 회귀 유지(무변경)

> 참고: R1 기준선 28파일은 직전 게시물 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)의 `bridge-01-r1/`에 원본 그대로 공개되어 있습니다(raw URL 템플릿 `https://raw.githubusercontent.com/rhk103/DART-/16bcc23daa001e413aee335889c8159c67b05054/iaas-bridge-01-r1-pilot-011/bridge-01-r1/<경로>`). 원본 `IAAS-REAL-EXECUTION-BRIDGE-01`(21파일)은 공개 게시되어 있지 않습니다(직전 검토는 첨부 번들로 제출). R2 폴더에는 R2 산출물 32파일만 있습니다. 이전 `iaas-*` 폴더는 무수정 보존입니다.

## 2. 재검토 체크리스트 (`IAAS-REAL-EXECUTION-BRIDGE-01-R2`)

아래 각 지적에 대해 **R2 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Handover v14.1 신규 결함·관찰 8건 해소 확인 (`REB2-N01`~`REB2-N07` + `REB2-OBS-01`)

| ID | 심각도 | v14.1 지적(요지) | R2 교정 위치 | 확인 포인트 (시험) |
|---|---|---|---|---|
| **REB2-N01** | Critical | 시험용 운영 프로필 검증 수단(`ProductionProfileFixturePlugin`)이 실제 허용 결정값 `ALLOW_REAL_DISPATCH`를 생성하고, 실제 실행 미준비 차단 사유와 `real_dispatch_allowed=true`가 병존. 운영 계약 모의 성공과 실제 권한 발급의 분리 필요 | R2-A · `bridge_approval.py`, `bridge_command_pins.py` | 결정값 **5분류**·종료코드 분리: `BLOCKED`(78) / `AWAITING_DISPATCH_REQUEST`(11) / `SYNTHETIC_VALIDATION_PASS`(10) / `PRODUCTION_CONTRACT_SIMULATION_PASS`(12, 신규) / `ALLOW_REAL_DISPATCH`(0). 실행 계층 준비를 함수 인자에서 **모듈 상수 `REAL_EXECUTION_LAYER_READY=False`**로 이동(`evaluate_real_approval()`이 인자로 받지 않음). 부작용 없는 순수 함수 `classify_decision()`으로 모든 행(특히 `ALLOW`행) 계약 시험(AP-03). **HK 지정 3중 일치**(플러그인·응답 `HK_DESIGNATED_CHANNEL_VERIFIER` + `hk_designation_record_id`/`sha256` + `env_pins.hk_designated_verifier_id`/`hk_designation_sha256`, 하나라도 없거나 자기 선언이면 미지정, AP-05). 비-test 운영 검증 수단의 `approval_sha256` 바인딩 **필수**(`AUTHENTICITY_APPROVAL_SHA256_BINDING_REQUIRED`, AP-04). 하드 불변조건 2중 — `ALLOW` 직전 전 조건·차단 사유 0 재확인 + **차단 사유가 비어있지 않으면 `real_dispatch_allowed=true` 불가**(위반 시 `invariant_violation`+`BLOCKED`). 프로세스 카운터 `real_dispatch_allow_results=0`(AP-03 `allow_results_process_wide=0`). RB-02/03/05 → `PRODUCTION_CONTRACT_SIMULATION_PASS`·`real_dispatch_allowed=false`. 시험 AP-01~05, RB-02/03/05, RI-01 |
| **REB2-N02** | High | PRE-A 증거 내용의 독립 재계산·후보·환경·보호 상태 결합 부재, PRE-A 요약이 승인 `approval_sha256`에 의존해 발급 전 생성 불가, 시험 단계 생성이 발급된 승인 해시를 선행 입력으로 사용 | R2-B · `bridge_phase_evidence.py`(신규), `bridge_approval.py` | PRE-A **원문 레코드** `build_pre_a_evidence` — `approval_record_id`·`approval_sha256` **금지 필드**(`PRE_APPROVAL_FORBIDDEN_KEYS`), 28개 관측 항목·`candidate_aggregate_sha256`·`execution_environment`·`protection_state`·`protection_ready`·`item_ids_sha256` 보유. `verify_pre_a_evidence`가 `pre_a_evidence_sha256 = sha256(canonical(record − digest))`를 수신 측에서 **독립 재계산**해 대조(`PRE_A_EVIDENCE_SHA256_RECOMPUTATION_MISMATCH`), 항목 개수·중복·미등록·미충족·페이로드·보호축 재계산·후보·환경 검사. 발급 후 연결 레코드 `build_pre_a_approval_link`(PRE-A digest+승인 원문 해시+실행 ID+후보 `link_sha256`), 승인 확장 필드 `pre_a_evidence_sha256` 결합(`APPROVAL_PRE_A_EVIDENCE_MATCHES_PHASE_DIGEST`). `stage_events` 이벤트 전체 내용 `event_digest` 해시 사슬. `build_pre_approval_phase` 발급 전 상태 유효·발급 후 오용 시 `PHASE_BINDING_FIELDS_PRESENT`. 시험 AP-06~08, RB-04, B-12/13 |
| **REB2-N03** | High | Supervisor 실제 진입의 gate 계약이 조건부 우회 가능, `on_gate_sent`의 `None`·`{}` 반환을 성공 처리, GO 기록 수단·명시적 성공 강제 부재 | R2-C · `bridge_supervisor.py` | `gate_contract` 없는 `run_child()` → `BLOCKED_GATE_CONTRACT_REQUIRED`(fork 없음). `on_spawn` 누락 → `BLOCKED_GATE_CONTRACT_REQUIRES_ON_SPAWN`, **`on_gate_sent` 누락 → `BLOCKED_GATE_CONTRACT_REQUIRES_ON_GATE_SENT`(GO 금지)**. 합성 단위시험 진입을 `run_child_synthetic_unit_only()`로 구조적 분리(gate_contract·승인 핀·`on_gate_sent` 받지 않음, 전달 시 `TypeError`, `execution_entry_class=SYNTHETIC_UNIT_TEST_ONLY`, `production_use_prohibited=True`). GO 기록은 **정확히 `{"ok": true}`만 성공** — `None`·`{}`·`{"ok": 1}`·`{"ok": "true"}`·`False`·예외·미호출은 `gate_event_record_ok=false` + `execution_uncertain=true` + `auto_rerun_allowed=false` + `ledger.mark_uncertain()` + 원장 재조회 `EXECUTION_UNCERTAIN` 확인(`uncertainty_confirmed_in_ledger`). 원장 제어 메서드 존재 강제(`LEDGER_CONTROL_METHOD_MISSING`). 시험 SG-01~04, RI-05, D-13 |
| **REB2-N04** | High | 승인 명령 핀이 선택적(없어도 통과), gate 계약 핀과 별도 runtime 핀의 동일성 미강제 — 하나의 신뢰 기준 결합 필요 | R2-D · `bridge_approval.py`, `bridge_command_pins.py`, `bridge_supervisor.py`, `bridge_ledger.py`, `bridge_pipeline.py`, `bridge_evidence.py` | 승인 계약에서 `authorized_command_pins[candidate_id]`(64hex)·`request.command_pin_sha256`(64hex)와 일치를 **필수** 검사(`AUTHORIZED_COMMAND_PINS_PRESENT`, `REQUEST_COMMAND_PIN_SHA256_PRESENT`, `CANDIDATE_COMMAND_PIN_MATCH`), 승인 보고서에 단일 기준값 `candidate_command_pin_sha256` 노출. `single_trust_anchor_check` — 승인 핀 = 요청 핀 = `canonical_pin_digest(pin_obj)` = 원장 등록 핀 = gate 계약 핀 = `pin_obj.pin_digest`, 후보 ID/버전 결합. 원장 `executions.command_pin_sha256`(스키마 `bridge-1-r2`)·`acquire_dispatch` 대조(`DISPATCH_COMMAND_PIN_SHA256_MISMATCH_VS_EXECUTION`)·`verify_integrity()` 형식 검사. Supervisor는 gate 계약 핀을 **유일한 런타임 기준**으로 사용(별도 인자는 동일 digest 주장만 허용, 다르면 `BLOCKED_COMMAND_PIN_SOURCE_MISMATCH`). 파이프라인은 원장 행 생성 전 앵커 검증(불일치 `stage_failed=command_pin_anchor`, 부작용 0). 증거에 `command_pin_sha256` 결합·자식 런타임 핀 대조. 시험 SG-05~07, RI-07, RI-02 |
| **REB2-N05** | High | 기존 증거 파일이 있으면 신규 기록을 생략한 뒤 디스크 해시·원장 해시만 비교하고 의미 검증은 메모리 객체에 수행 — 생성 증거와 실제 저장·봉인 증거의 내용 동일성 필수 검증 필요 | R2-E · `bridge_pipeline.py`, `bridge_boundary.py` | 기존 증거 경로 = **명시적 충돌 거부**(`EVIDENCE_PATH_ALREADY_EXISTS_COLLISION_REFUSED`, 기존 엔트리 보존·사전/사후 SHA-256 동일·원장 `BLOCKED`, EV-02). `bridge_boundary.safe_create_bytes_exclusive()` — `O_CREAT|O_EXCL`(+`O_NOFOLLOW`)·`fsync`·**읽기 회귀(read-back)** 바이트·해시 반환. `Bytes(생성) == Bytes(디스크)`·해시 일치 **필수**(`EVIDENCE_GENERATED_BYTES_NOT_EQUAL_TO_DISK_BYTES`). **디스크에서 재독해한 객체**로 의미 검증 `validate_bridge_evidence(disk_obj)` + 실행 ID·승인 ID·승인 해시·후보·명령 핀·`synthetic_test_only`·`real_execution_claimed=false`·`result.integrity_ok` 10종(`disk_meaning_checks`). 원장은 같은 디스크 내용의 해시·크기 기록, 독립 비교는 디스크 파일 재독해로 재확인. `sealed-receipt.json`도 `O_EXCL` 생성·읽기 확인·결합(EV-05). 시험 EV-01~05, EV-08, RI-02, G-01~08 |
| **REB2-N06** | Medium | RI-03/RI-04 실행 차단 후 원장 상태가 `AUTHORIZED`/`DISPATCH_MARKED`에 비종결 잔존, 결과 수집·봉인·사건 기록 실패까지 포함한 명시적 종결 및 재시작 회복 판정 보강 권고 | R2-F · `bridge_pipeline.py`, `bridge_ledger.py` | `ALLOWED_TRANSITIONS["DISPATCH_MARKED"]`에 `ABORTED` 추가, `BridgeLedger.abort()`(REQUESTED/VALIDATED/AUTHORIZED/DISPATCH_MARKED에서만, 자식 RUNNING이면 거부), `EXECUTION_ABORTED` 사건 — dispatch 획득 실패(RI-03)·GO 이전 중단(RI-04)·SG-08 명시 종결. 결과 파일 부재/판독 불가/캡처 실패 → `EXECUTION_UNCERTAIN` + 원시 증거 보존 `evidence-incomplete.json`(자식 stdout/stderr 해시·분류·결과 원시 해시·크기). 증거 조립·검증·기록·쓰기·비교·봉인·검증 전이·완료 실패 → 각각 `BLOCKED`(EV-06, EV-07). 완료 승격 단계별 긍정 확인(`VERIFIED` 재조회→`COMPLETED`→최종 원장 조회→디스크 3파일 재해시 대조), 최종 원장 조회 실패는 `completion_state_unconfirmed=true`·`completed=false`. 모든 종결 경로에 `ledger.recover()`와 재개방 확인(`TERMINAL_REFUSE_RERUN:ABORTED|BLOCKED`, `REFUSE_AUTO_RERUN_UNCERTAIN`, `ALREADY_COMPLETED_REFUSE_RERUN`). 시험 EV-06/07, RI-03/04, SG-08 |
| **REB2-N07** | Medium | 기존 REB-01 실행 입력 50·검증 입력 64 검증과 신규 R1/R2 실행 의존 파일 완전성이 별개 — 최신 모듈 의존성·원위치 측정 대상 확정 필요 | R2-G · `bridge_dependency_manifest.py`(신규), `execution-input-manifest.json` | 스키마 `reb.r2.execution-input-manifest.1`. `legacy_reb01_reference` 4집합(526/50/64/20) 기록 + **`covers_r2_execution_dependency_set=false`** 명시. `r2_execution_dependency_set` **11파일**(제어 10 + 시험 자식 1)을 `bridge_pipeline.py` **AST import closure**로 계산·디스크 재계산 대조. 기존 `EXECUTION_INPUT_SET 50`에 없는 모듈 4종(`bridge_command_pins.py`·`bridge_phase_evidence.py`·`bridge_pipeline.py`·`bridge_manifest_verify.py`) 명시. 원위치 측정 대상 `VERIFICATION_SET 64` / `PRE-A 재측정 387`(361+26, 21,272,165B) / CB-FINAL frozen 5핀. 이식 분류 6종(`COPY_TO_ISOLATED_EXECUTION_ENV` 등). 시험 TR-04, RE-01~06 |
| **REB2-OBS-01** | Medium(비차단) | 598 전후 스냅샷은 특정 시점 관측이며 교정 전 반례 기록 이전 구간의 무변경을 보증하지 않는데 구분 미기재 — 특정 시점 동일성·기존 핀 일치·전체 기간 무변경 보증의 분리 필요 | R2-H · `capture_r2_preservation_snapshot.py`, `compare_r2_preservation.py` | `measurement_scope_note`(단일 시점 관측, 보증 아님). `observation_window`: `08:21:08~09:08:12 KST`(2,824초) + "두 시점 관측이며 연속 보증이 아니다" 문구. `multi_point_observations`: R1 전(00:20:28)·R1 후(00:21:43)·R2 전(08:21:08)·R2 후(09:08:12) **4시점 파일별 SHA-256 동일**(598파일) `true`. `claim_scope`: `proven_same_two_observed_points=true`, `proven_matches_existing_recorded_pins=true`, **`proven_whole_period_no_change_warranty=false`**, 626은 중복 미제거 관리 집계이며 고유 파일·신규 동결 범위 확정이 아님을 명시. 시험 TR-03 |

### 2.2 R2-A~R2-H 트랙 대응

| 트랙 | 범위 | 구현/교정 파일 | 종료 조건 충족 근거 |
|---|---|---|---|
| R2-A | 운영 계약 모의 성공과 실제 권한 발급 완전 분리 (`REB2-N01`) | `bridge_approval.py`, `bridge_command_pins.py` | 결정 5분류·모듈 상수·HK 지정 3중 일치·하드 불변조건 2중·`real_dispatch_allow_results=0`, AP-01~05·RB-02/03/05·RI-01 |
| R2-B | PRE-A 원문 독립 재계산·발급 전 생성 계약 (`REB2-N02`) | `bridge_phase_evidence.py`(신규), `bridge_approval.py` | 승인 필드 금지·digest 독립 재계산·28항목·발급 후 링크·이벤트 해시 사슬, AP-06~08·RB-04·B-12/13 |
| R2-C | Supervisor 필수 gate·명시적 GO 기록 성공 (`REB2-N03`) | `bridge_supervisor.py` | 우회 제거·`on_gate_sent` 필수·정확히 `{"ok": true}`만 성공·불확실 원장 확인·합성 단위시험 진입 분리, SG-01~04·RI-05·D-13 |
| R2-D | 승인~runtime 단일 명령 핀 신뢰 기준 (`REB2-N04`) | `bridge_approval.py`, `bridge_command_pins.py`, `bridge_supervisor.py`, `bridge_ledger.py`, `bridge_pipeline.py`, `bridge_evidence.py` | 승인 핀 필수화·`single_trust_anchor_check`·원장 핀 보유·gate 핀 단일 출처·파이프라인 사전 차단, SG-05~07·RI-07·RI-02 |
| R2-E | 실제 저장·봉인 증거의 내용 동일성 (`REB2-N05`) | `bridge_pipeline.py`, `bridge_boundary.py` | 충돌 거부·`O_EXCL` 전용 생성+읽기 회귀·생성↔디스크 바이트 동일·디스크 재독해 의미 검증, EV-01~05·EV-08·RI-02 |
| R2-F | 명시적 종결과 재시작 회복 판정 (`REB2-N06`) | `bridge_pipeline.py`, `bridge_ledger.py` | `ABORTED` 전이·`abort()`·`evidence-incomplete.json`·`BLOCKED` 종결·완료 단계별 확인·`recover` 판정, EV-06/07·RI-03/04·SG-08 |
| R2-G | 최신 실행 의존성 매니페스트 (`REB2-N07`) | `bridge_dependency_manifest.py`(신규), `execution-input-manifest.json` | AST import closure 11파일·기존 50 부재 4종 명시·원위치 측정 대상·이식 분류, TR-04·RE-01~06 |
| R2-H | 관측 구간과 무변경 보증의 분리 (`REB2-OBS-01`) | `capture_r2_preservation_snapshot.py`, `compare_r2_preservation.py` | `observation_window`·4시점 대조·`claim_scope`(연속 무변경 보증 아님)·626 중복 미제거 명시, TR-03 |

### 2.3 교정 전(pre-fix) 반례 재현 확인 (`pre-fix-counterexamples-r2.json`)

R1 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r1/`(28파일, `SHA256SUMS.txt` **27/27 일치**·읽기 전용 import, 1바이트도 변경 없음)에서 8건 전부 재현(`counterexample_count=8`, `defect_reproduced_count=8`, `all_defects_reproduced=true`, `prefix_temp_root_residue=0`):

| ID | 심각도 | 관측값(R1 코드·산출물) |
|---|---|---|
| REB2-N01 | Critical | `ProductionProfileFixturePlugin` → `decision=ALLOW_REAL_DISPATCH`, `exit=0`, `real_dispatch_allowed=true` + `real_dispatch_blocking_reasons=["REAL_EXECUTION_LAYER_NOT_READY"]` 병존 |
| REB2-N02 | High | PRE-A 증거 내용(`execution_environment`·`candidate_aggregate_sha256`)을 변조해도 `phase_order.ok=true`·`SYNTHETIC_VALIDATION_PASS`; PRE-A digest가 승인 해시에 따라 달라짐(발급 전 생성 불가) |
| REB2-N03 | High | gate_contract 없이 `run_child` → spawn·GO·exit 0; `on_gate_sent`가 `None`/`{}` 반환해도 `gate_event_record_ok=true`·불확실 미기록 |
| REB2-N04 | High | 승인에 `authorized_command_pins` 없음·요청에 `command_pin_sha256` 없음 → `SYNTHETIC_VALIDATION_PASS`; Supervisor가 별도 핀 우선 사용(동일성 미강제) |
| REB2-N05 | High | 기존 정크 증거 파일이 있는 상태에서 `completed=true`, 보고 증거 해시 = 정크 파일 해시, `all_match=true`, `final_trust_verdict=PASS` |
| REB2-N06 | Medium | dispatch 획득 실패 → 원장 마지막 상태 `AUTHORIZED`; GO 이전 중단 → `DISPATCH_MARKED`, `recover_result` 없음 |
| REB2-N07 | Medium | legacy `EXECUTION_INPUT_SET` 50(고유명 44)에 R1 신규 모듈 4종 부재, R1 폴더에 의존성 매니페스트 없음 |
| REB2-OBS-01 | Medium(비차단) | R1 전후 관측 구간 75초 < 반례 생성(00:10:45)~전 스냅샷(00:20:28) 간격, `observation_window`/`claim_scope` 필드 없음 |

교정 후 동일 입력은 `test-results.json`의 AP-01~08·SG-01~08·EV-01~08·RI-01~07·TR-03/04에서 전부 차단·모의 판정·명시 종결로 뒤집힘을 확인해 주세요.

### 2.4 합성 전용 EX-08급 통합 파이프라인 확인 (R2)

단일 흐름: **PRE-A 원문(승인 전 생성) → 승인 원문(PRE-A digest 포함) → 사전검사 17 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→소비→dispatch, 핀 등록) → Supervisor gate(PRE_GO 사건 → on_spawn → GO → mark_running+GO_SENT) → 합성 자식(BOUNDED_FILE_WRITE) → 결과 캡처 → 증거 조립 → 디스크 전용 생성·재독해·재검증 → 독립 비교 → 봉인 영수증 → VERIFIED → COMPLETED**.

- `synthetic-pipeline-trial.json`(독립 1회 시험): `execution_id=EXEC-SYNTH-TRIAL-R2`, `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, 증거 `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, 봉인 읽기 확인 `true`, 독립 비교 `all_match=true`, `sealed_receipt`(증거 sha256 `a6c94f46…`, 결과 sha256 `0a63ce72…`).
- R2 교정 경로 확인: dispatch 획득 실패→`ABORTED`, GO 이전 중단→`ABORTED`, GO 이후 미확인→`EXECUTION_UNCERTAIN`(자동 재실행 금지), 결과 판독 불가→`EXECUTION_UNCERTAIN`+원시 증거 보존, 증거 충돌→`BLOCKED`(기존 파일 보존), 봉인/검증/완료 실패→`BLOCKED`, 최종 원장 조회 실패→완료 미확인.
- `run_real_execution_request()` — `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 **영구 BLOCKED**, 판정 객체와 무관하게 실행 0(RI-01). 실제 dispatch 허용값 생성 0건(AP-03).

### 2.5 핵심 검토 항목 10가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **10개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `approval_source_separation_review` | R2-A · `REB2-N01` | `bridge_approval.py` 결정값 5분류·종료코드(0/10/11/12/78), `REAL_EXECUTION_LAYER_READY=False` 모듈 상수(인자 아님), `classify_decision()`, HK 지정 3중 일치, `approval_sha256` 바인딩 필수, 하드 불변조건 2중(차단 사유 존재 시 `real_dispatch_allowed=true` 불가), `real_dispatch_allow_results=0`, RB-02/03/05 기대값 교정, AP-01~05·RI-01 |
| `pre_a_evidence_recomputation_review` | R2-B · `REB2-N02` | `bridge_phase_evidence.py` PRE-A 원문(승인 필드 금지 `PRE_APPROVAL_FORBIDDEN_KEYS`), `verify_pre_a_evidence` digest 독립 재계산(`PRE_A_EVIDENCE_SHA256_RECOMPUTATION_MISMATCH`), 28항목·보호축 재계산·환경·후보 결합, `build_pre_a_approval_link`·`APPROVAL_PRE_A_EVIDENCE_MATCHES_PHASE_DIGEST`, `stage_events` `event_digest` 해시 사슬, 발급 전 생성 가능·발급 후 오용 차단, AP-06~08·RB-04·B-12/13 |
| `supervisor_gate_enforcement_review` | R2-C · `REB2-N03` | `bridge_supervisor.py` gate_contract 필수(`BLOCKED_GATE_CONTRACT_REQUIRED`), `on_spawn`/`on_gate_sent` 누락 차단, `run_child_synthetic_unit_only()` 분리(`SYNTHETIC_UNIT_TEST_ONLY`·`production_use_prohibited`), 정확히 `{"ok": true}`만 성공, 그 외 응답 `gate_event_record_ok=false`·`execution_uncertain=true`·`auto_rerun_allowed=false`·원장 `EXECUTION_UNCERTAIN` 확인, `LEDGER_CONTROL_METHOD_MISSING`, SG-01~04·RI-05·D-13 |
| `command_pin_single_anchor_review` | R2-D · `REB2-N04` | `bridge_command_pins.single_trust_anchor_check`(승인=요청=핀객체=원장=gate=`pin_digest`), 승인 계약 `authorized_command_pins`·`request.command_pin_sha256` 필수(`AUTHORIZED_COMMAND_PINS_PRESENT`·`CANDIDATE_COMMAND_PIN_MATCH`), 원장 `executions.command_pin_sha256`(스키마 `bridge-1-r2`)·dispatch 대조, Supervisor gate 핀 단일 출처(`BLOCKED_COMMAND_PIN_SOURCE_MISMATCH`), 파이프라인 사전 차단(`stage_failed=command_pin_anchor`), 증거 핀 결합, SG-05~07·RI-07·RI-02 |
| `evidence_disk_identity_review` | R2-E · `REB2-N05` | 기존 증거 경로 충돌 거부(`EVIDENCE_PATH_ALREADY_EXISTS_COLLISION_REFUSED`), `safe_create_bytes_exclusive`(O_EXCL·O_NOFOLLOW·fsync·읽기 회귀), `Bytes(생성)==Bytes(디스크)` 필수(`EVIDENCE_GENERATED_BYTES_NOT_EQUAL_TO_DISK_BYTES`), 디스크 재독해 객체 의미 검증 10종(`disk_meaning_checks`), 봉인 전용 생성·읽기 확인, 독립 비교 디스크 재독해, EV-01~05·EV-08·RI-02·G-01~08 |
| `explicit_termination_recovery_review` | R2-F · `REB2-N06` | `bridge_ledger.py` `ABORTED` 전이·`abort()`·`EXECUTION_ABORTED`, dispatch 획득 실패·GO 이전 중단 종결(RI-03/04), 결과 판독 불가 `EXECUTION_UNCERTAIN`+`evidence-incomplete.json`(EV-06), 증거·봉인·완료 실패 `BLOCKED`(EV-07), 완료 단계별 긍정 확인·최종 원장 조회 실패 `completion_state_unconfirmed`, `recover()`·재개방 거부 판정(`TERMINAL_REFUSE_RERUN`, `REFUSE_AUTO_RERUN_UNCERTAIN`, `ALREADY_COMPLETED_REFUSE_RERUN`), SG-08 |
| `dependency_manifest_review` | R2-G · `REB2-N07` | `execution-input-manifest.json`(schema `reb.r2.execution-input-manifest.1`)·`bridge_dependency_manifest.py` — legacy 4집합 참조와 `covers_r2_execution_dependency_set=false`, R2 실행 의존성 11파일 AST import closure·디스크 재계산 대조, 기존 50 부재 모듈 4종 명시, 원위치 측정 대상(VERIFICATION_SET 64 / PRE-A 387 = 21,272,165B / CB-FINAL frozen 5핀), 이식 분류 6종, TR-04·RE-01~06 |
| `observation_scope_transparency_review` | R2-H · `REB2-OBS-01` | `preservation-comparison.json` `observation_window`(08:21:08~09:08:12 KST, 2,824초), `multi_point_observations` 4시점 598파일 동일, `claim_scope`(`proven_same_two_observed_points`·`proven_matches_existing_recorded_pins` true, **`proven_whole_period_no_change_warranty=false`**), 626 중복 미제거 관리 집계 명시, 그리고 `08:49 KST` R1 4파일 덮어쓰기→바이트 복원 사고의 투명 기재(보고서 6.1절·매니페스트·이 요청서; R1 `SHA256SUMS` 27/27 OK·4시점 동일·`pre-fix-counterexamples-r2.json` R1 27/27 재확인), TR-03 |
| `synthetic_pipeline_r2_review` | R2 · `RI-01~10` · `synthetic-pipeline-trial.json` | R2 교정 경로 단일 흐름(PRE-A 원문→승인→사전검사 17→합성 원장→Supervisor gate→합성 자식→결과 캡처→디스크 재독해 증거→독립 비교→봉인→`VERIFIED`→`COMPLETED`), `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, `comparison.all_match=true`, `synthetic_only=true`·`real_execution=false`·`approval_issued=false`, 실제 진입 영구 차단 |
| `preservation_and_boundaries_review` | 626 보존·경계 | `preservation-comparison.json` 관리상 합계 626엔트리/29,055,616B `changed/missing/added=0/0/0`(기존 598·R1 28 각각 identical), `final-validation.json` `all_valid=true`·`issues=[]`, 원본 bridge-01 `SHA256SUMS` 20/20, R1 `SHA256SUMS` 27/27, `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 추가 비용 `$0` |

### 2.6 시험 매트릭스 확인 포인트 (130/130)

- `test-results.json`: **총 130 / PASS 130 / FAIL 0**, `all_pass=true`, `legacy_66_ids_preserved=true`, `legacy_102_ids_preserved=true`, `registered_ids_match_plan=true`, 실행 시각 `2026-12-30T09:07:49~09:08:11+09:00`.
- 레거시 66개 식별자 유지: `A-01~06` 6건 · `B-01~13` 13건 · `C-01~12` 12건 · `D-01~14` 14건 · `F-01~07` 7건 · `G-01~08` 8건 · `R-01~05` 5건 · `Z-01` 1건.
- R1 신규 36개(레거시 102 ID 전원 유지): RE-01~06(6) · RB-01~06(6) · RC-01~06(6) · RF-01~08(8) · RI-01~10(10).
- **R2 신규 28개**: AP-01~08(8) · SG-01~08(8) · EV-01~08(8) · TR-01~04(4).
- 시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`; `real_dispatch_allow_results` 프로세스 카운터 `allow_results_process_wide=0`(AP-03).
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `expected_total=130`, `results_total=130`, `legacy_66_ids_present=true`, `legacy_102_ids_present=true`, `required_requirement_keys_present=true`, `missing_requirement_keys=[]`, `result_failed_ids=[]`, `all_consistent=true`.
- `requirements-trace.json`: 요구 키 **85개** (`REB-A~H`·`C1-RV-N02/N04`·`REB1-N01~08`·`REB2-N01~07`·`REB2-OBS-01`·`R2-AP01~08`·`R2-SG01~08`·`R2-EV01~08`·`R2-TR01~04`·`RB/RC/RF/RI` 등), 시험 130건 전원 매핑·`all_pass=true`.
- `test-log.txt`: 시험별 PASS/FAIL 로그(14,385B).

### 2.7 경계·미확인·정직 표기 확인

- `approval_issued: false` / `REAL_EXECUTION_LAYER=NOT_READY` / `PRE_A=NOT_RUN` / `EXECUTION=BLOCKED` — 어떤 R2 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- 실제 제품 `663건` = **`NOT_RUN`(0회)**, `ELR1-F07-G1~G5`·`TR-GATE-01~05` = `UNCONFIRMED`(0/5) 상태가 유지되는지 확인해 주세요.
- 운영용 HK 승인 채널 진본성 검증 수단 미연결(`UnconnectedAuthenticityPlugin` 기본 fail-closed; `AUTHENTICITY_VERIFIER_NOT_HK_DESIGNATED`) — `ALLOW_REAL_DISPATCH` 생성 0건·`approval_issued=false`가 유지되는지 확인해 주세요.
- `d03_isolated: true`, `d03_mixed: false`, `/workspace/dart` 무변경, 실제 제품 실행 0, 외부 발송·AI 호출 0건, 추가 비용 `$0`.
- **투명 기재 ①(08:49 KST 사고)**: R2 시험 실행기 초기 버전이 출력 경로를 잘못 잡아 2026-12-30 08:49 KST에 R1 폴더의 `test-results.json`·`test-log.txt`·`requirements-trace.json`·`trace-consistency-check.json` 4파일을 R2 결과로 덮어썼고, 즉시 공개 산출물 번들(`downloads/iaas-real-execution-bridge-01-r1-all28.txt`, 해시 포함 28섹션)에서 바이트 단위로 복원했습니다. R1 `SHA256SUMS.txt` 27/27 일치, 보존 스냅샷 4시점 파일별 동일, `pre-fix-counterexamples-r2.json`의 R1 27/27 재확인으로 원상 복구를 입증했고, 경로를 고친 뒤 R1 폴더 쓰기는 0입니다(보고서 6.1절).
- **투명 기재 ②(626 관측 구간)**: `preservation-comparison.json`의 대조는 `08:21:08~09:08:12 KST` 두 시점(및 R1 전후 4시점) 관측이며, 전 작업 기간 연속 무변경 보증이 아닙니다(`proven_whole_period_no_change_warranty=false`). 626엔트리/29,055,616B는 중복 미제거 관리 집계입니다.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R2 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위(R2-A~R2-H)**: R2-A 승인 출처 분리(`REB2-N01`) / R2-B PRE-A 원문 독립 재계산·발급 전 생성(`REB2-N02`) / R2-C Supervisor 필수 gate·명시적 GO 기록(`REB2-N03`) / R2-D 승인~runtime 단일 명령 핀(`REB2-N04`) / R2-E 실제 저장·봉인 증거 내용 동일성(`REB2-N05`) / R2-F 명시적 종결·재시작 회복 판정(`REB2-N06`) / R2-G 최신 실행 의존성 매니페스트(`REB2-N07`) / R2-H 관측 구간·무변경 보증 분리(`REB2-OBS-01`).
- **교정 전 반례 재현**: **8/8 재현** (`pre-fix-counterexamples-r2.json`, 9,741B, sha256 `3cc11ca38d42b13110f317b1b6ee7e6de5c5ec467792cf3f2f91661cea721648`; R1 28파일 `SHA256SUMS.txt` 27/27 일치·무변경, `prefix_temp_root_residue=0`).
- **교정 후 전체 시험**: **130/130 PASS · 0 FAIL** (`test-results.json`, 89,047B, sha256 `9aa25819f7985b120c542249ee8edc9386f6bac1e7f6820434be6643bddb459f`; `test-log.txt`, 14,385B, sha256 `1c2527f5632502a7588a5aa3fc667f716de501d39ff59d1aa046400c86a45845`), 시험 카운터 전부 0, `synthetic_only=true`.
- **요구 추적**: `requirements-trace.json`(23,230B, sha256 `b600fa167241ce6d68f3612a9d14763dd4f91968e9b293ecad178a427183f23f`) 요구 키 85개, 시험 130건 전원 `all_pass=true`; `trace-consistency-check.json`(424B, sha256 `b911aa162e259b9c2559844d7562b5da03d7a7001671ca3db2f0cfde8d4a7598`) `all_consistent=true`(계획 130 = 결과 130 = 추적 130, 레거시 102 ID 전원, `REB2-N01~07`·`REB2-OBS-01`·`R2-AP/SG/EV/TR` 요구 키 전원).
- **합성 통합 파이프라인 1회 시험**: `synthetic-pipeline-trial.json`(35,284B, sha256 `a347b4486c511f92d7383b43dba08e3d19dcfd111e1740e15b08c981f65bec16`) — `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `execution_id=EXEC-SYNTH-TRIAL-R2`, `decision=SYNTHETIC_VALIDATION_PASS`, `completed=true`, `final_state=COMPLETED`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, 증거 `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, 독립 비교 `all_match=true`, `sealed_receipt`(증거 sha256 `a6c94f46ac0e5434909e638487bf169f15045b182a21d41bfff5271f19b4225f`, 결과 sha256 `0a63ce72adaf34199b8662fbe4e11eeea2563d009f93d0d5e1ac59427efec22c`), 샌드박스 종료 후 삭제.
- **보존 검증(626엔트리)**: `preservation-comparison.json`(8,132B, sha256 `cb67a974158d6fc18c387f8d8108cad1431b00a399230d6e77862e30d9924b26`) — 기존 598(27,956,627B: 관리상 526 / 역사 51 / 원본 bridge-01 21) + R1 28(1,098,989B) = **관리상 합계 626엔트리 / 29,055,616B**(중복 미제거), `total_changed=0`·`total_missing=0`·`total_added=0`·`all_identical=true`; `observation_window` 08:21:08~09:08:12 KST(2,824초), `multi_point_observations` 4시점 598파일 동일 `true`, `claim_scope.proven_whole_period_no_change_warranty=false`; `preservation-before.json` sha256 `e38ce89cd41745941c5370b41004559705185d0d5c37e0787e6d0b7f721d3063`, `preservation-after.json` sha256 `e6872effe5cd9f2681329e7441a5fef2a6510f03154d6b7e9dc1877eab95edf5`; 원본 bridge-01 `SHA256SUMS.txt` 20/20 OK·파일 수 21 유지, R1 `SHA256SUMS.txt` 27/27 OK·파일 수 28 유지.
- **실행 의존성 매니페스트**: `execution-input-manifest.json`(14,280B, sha256 `36f3469286a9573fa6c7efa7a382e95bdbaa90ab50be445f4bee4c3f014944b9`) — schema `reb.r2.execution-input-manifest.1`, R2 실행 의존성 11파일(AST import closure), legacy 4집합 참조 + `covers_r2_execution_dependency_set=false`, 원위치 측정 대상 VERIFICATION_SET 64 / PRE-A 387(21,272,165B) / CB-FINAL frozen 5핀, 이식 분류 6종.
- **최종 검증**: `final-validation.json`(7,746B, sha256 `1bcc3f4f14a7157aebe8ab8c9031a96fd8a14fa15e12118bf761b376981a7fbf`) — `all_valid=true`, `issues=[]`, 전 파일 UTF-8 텍스트, 임시 잔존 0, 시험 130/130, 원본 20/20, R1 27/27, 보존 626 동일.
- **원본 체크섬**: `bridge-01-r2/SHA256SUMS.txt`(2,835B, sha256 `e24dc36d82db03fddb68f47b7740803fdfba4c954e7a5e3b7f275f78d100794e`) 31항목 `sha256sum -c` **31/31 OK**, 자기 제외 비순환.
- **경계**: `d03_isolated=true`, `d03_mixed=false`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건(및 일부) 실행 0회**: R2의 모든 시험은 **합성 검증 + 정적 검증**이며 실제 제품 경로·실 사용자 데이터·실 도메인에 접촉하지 않았습니다.
- **실제 실행 경로 영구 차단**: `run_real_execution_request()`는 `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 `REAL_EXECUTION_LAYER_NOT_READY` 차단합니다. 운영용 HK 승인 채널 진본성 검증 수단은 아직 HK가 지정·연결하지 않았습니다.
- **실제 경로 승인 미완(`PENDING_HK`)**: EXEC-PRE-R1 제안 경로와 브릿지 승인 슬롯 루트는 승인 전이며 아무것도 생성되지 않았습니다.
- **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한**: HK가 승인 리소스 한도에서 확정해야 하며 현재는 합성 시험 값(64KiB)만 사용했습니다.
- **교정 전 반례 8건과 130개 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아닙니다.
- **보존 검증 범위**: 관측 시점(08:21:08~09:08:12 KST 및 R1 전후 4시점) 파일별 SHA-256 동일성과 기존 기록 핀 일치이며, 전 작업 기간 연속 무변경 보증은 아닙니다. 626엔트리/29,055,616B는 중복 미제거 관리 집계입니다.
- **08:49 KST 사고 투명 기재**: R1 폴더 4파일 덮어쓰기와 즉시 바이트 복원, 입증 근거(R1 `SHA256SUMS` 27/27 OK·4시점 동일·`pre-fix-counterexamples-r2.json` R1 27/27 재확인)를 보고서 6.1절·매니페스트·이 요청서에 그대로 적었습니다.
- **원본 bridge-01 21파일 참조**: 원본 `IAAS-REAL-EXECUTION-BRIDGE-01` 21파일은 공개 게시되어 있지 않습니다. R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)에 공개되어 있습니다. 원본이 필요하면 `additional_material_requests`로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL로 읽지 못하면 HK가 게시본 35파일 전체를 담은 **단일 원문 번들**(`all35.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `d03_mixed: false`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`bridge-01-r2/00-BRIDGE-01-R2-REPORT.md` 바이트 그대로)

# IAAS-REAL-EXECUTION-BRIDGE-01-R2 보고서 — REB2-N01~07 + OBS-01 전수 교정, 합성 회귀 130/130, 보존 626 무변경

| 구분 | 내용 |
|---|---|
| 문서 성격 | 오프라인 교정·합성 검증 보고서 — 실제 실행 승인·승인 레코드·환경 지정서가 **아니다** |
| 작업 단위 | `IAAS-REAL-EXECUTION-BRIDGE-01-R2` (Astra Handover v14.1 / `Pilot-011` FAIL 지적 반영, 기존 원본·R1 무변경, 실제 실행 0회) |
| 검토 입력 | `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R1-PILOT-011-R2/reply-raw.txt` (2,436줄, 115,728B, sha256 `daed21bd66710e8ce9d310479241497a35b5d12c70c9cdb582cbd27878b33256`, 2026-12-30 07:49:46 KST) |
| 기준선(수정 금지) | `/workspace/downloads/iaas-real-execution-bridge-01-r1/` 28파일 — `SHA256SUMS.txt` **27/27 OK**, 파일 수 28 유지 |
| 대상 원본(수정 금지) | `/workspace/downloads/iaas-real-execution-bridge-01/` 21파일 — `SHA256SUMS.txt` **20/20 OK** |
| 신규 출력 | `/workspace/downloads/iaas-real-execution-bridge-01-r2/` (임시 작업 `/workspace/.tmp/iaas_bridge_01_r2*` — 종료 후 삭제, 잔존 0) |
| 경계 | 실제 HK 승인 레코드 발급 **0** · 실제 제품 663건 실행 **0** · 실제 `PRE-A` 실측 **0** · `L3` 적용 **0** · 원본 `chmod` **0** · 네트워크/SSH/GitHub push/Actions/운영/D-03 접촉 **0** · 추가 비용 **$0** |
| 상태 유지 | `approval_issued=false` · `REAL_EXECUTION_LAYER=NOT_READY` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · 실제 dispatch 허용 생성 **0건** |

---

## 0. 핵심 결과

| 항목 | 결과 |
|---|---|
| 교정 전 반례 재현(pre-fix) | **8/8 재현** (`pre-fix-counterexamples-r2.json`) — R1 폴더를 읽기 전용 import, R1 28파일 27/27 해시 일치 확인 |
| 교정 후 전체 시험 | **130/130 PASS / 0 FAIL** (`test-results.json`, `test-log.txt`) — 레거시 **102개 ID 전원 유지** + 신규 28(AP/SG/EV/TR) |
| 요구 추적 일치 | `trace-consistency-check.json` `all_consistent=true` (계획 130 = 결과 130 = 추적 130, 레거시 102 ID 전원 존재, `REB2-N01~07`·`REB2-OBS-01`·`R2-AP/SG/EV/TR01~04` 요구 키 전원 존재) |
| 보존 전후 대조 | 관리상 합계 **626엔트리 / 29,055,616B** (기존 598 + R1 28) `changed/missing/added = 0/0/0`, 기존 598·R1 28 각각 동일 (`preservation-comparison.json`) |
| 관측 범위 명시(OBS-01) | 관측 구간 `08:21:08~09:08:12 KST`(2,824초) + R1 전후(00:20:28/00:21:43) **4시점 파일별 동일** + `claim_scope`(연속 무변경 보증 아님) 분리 기재 |
| 합성 통합 파이프라인 | `synthetic-pipeline-trial.json` `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, 증거 `PASS`, 생성↔디스크 바이트 동일, 독립 비교 `all_match=true` |
| 실제 실행 경로 | `run_real_execution_request()` — `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 **영구 BLOCKED**, 판정 객체와 무관하게 실행 0 (RI-01) |
| 실제 dispatch 허용값 생성 | **0건** — `bridge_approval.REAL_EXECUTION_LAYER_READY=False` 하드 상수 + 프로세스 카운터 `real_dispatch_allow_results=0` (AP-03) |

**한 줄 결론**: Astra v14.1의 `REB2-N01`(Critical)·`N02~N05`(High)·`N06~N07`(Medium)·`OBS-01`(비차단)을 계약 수준에서 전부 교정하고, 교정 전 8/8 반례와 교정 후 130/130 회귀를 하나의 단위로 제출한다. 실제 승인·실제 실행·PRE-A·L3는 0회이며 `approval_issued=false` / `EXECUTION=BLOCKED` / `REAL_EXECUTION_LAYER=NOT_READY`를 유지한다.

---

## 1. REB2-N01~07 + OBS-01 대응표 (요약)

| 지적 | 심각도 | 교정 트랙 | 교정 위치 | 시험 |
|---|---|---|---|---|
| REB2-N01 | Critical | R2-A | `bridge_approval.py`, `bridge_command_pins.py` | AP-01~05, RB-02/03/05, RI-01 |
| REB2-N02 | High | R2-B | `bridge_phase_evidence.py`(신규), `bridge_approval.py` | AP-06~08, RB-04, B-12/13 |
| REB2-N03 | High | R2-C | `bridge_supervisor.py` | SG-01~04, RI-05, D-13 |
| REB2-N04 | High | R2-D | `bridge_approval.py`, `bridge_command_pins.py`, `bridge_supervisor.py`, `bridge_ledger.py`, `bridge_pipeline.py`, `bridge_evidence.py` | SG-05~07, RI-07, RI-02 |
| REB2-N05 | High | R2-E | `bridge_pipeline.py`, `bridge_boundary.py` | EV-01~05, EV-08, RI-02 |
| REB2-N06 | Medium | R2-F | `bridge_pipeline.py`, `bridge_ledger.py` | EV-06/07, RI-03/04, SG-08 |
| REB2-N07 | Medium | R2-G | `bridge_dependency_manifest.py`(신규), `execution-input-manifest.json` | TR-04, RE-01~06 |
| REB2-OBS-01 | Medium(비차단) | R2-H | `capture_r2_preservation_snapshot.py`, `compare_r2_preservation.py` | TR-03 |

---

## 2. 지적별 교정 상세

### 2.1 `REB2-N01` (Critical) — 운영 계약 모의 성공과 실제 권한 발급의 완전 분리

Astra 지적 핵심 3건: ① `ProductionProfileFixturePlugin`이 `RB-02·03·05`에서 `ALLOW_REAL_DISPATCH`를 생성, ② `REAL_EXECUTION_LAYER_NOT_READY` 차단 사유와 `real_dispatch_allowed=true`의 **동시 성립**, ③ 검증 수단의 실제 HK 지정 여부가 독립 확인되지 않음.

교정 내용:

1. **결정값 5분류·종료코드 분리** (`bridge_approval.py`)

| 결정값 | 종료코드 | 의미 | `real_dispatch_allowed` |
|---|---:|---|---|
| `BLOCKED` | 78 | 검증 실패 또는 실제 차단 사유 잔존 | false |
| `AWAITING_DISPATCH_REQUEST` | 11 | 계약 통과·전제 완료, `dispatch.requested != true` | false |
| `SYNTHETIC_VALIDATION_PASS` | 10 | test_only 검증 수단으로 계약 통과 (실행 권한 아님) | false |
| `PRODUCTION_CONTRACT_SIMULATION_PASS` | 12 | **신규** — 운영 프로필 계약을 모의 검증했으나 HK 지정 수단이 아님 | false |
| `ALLOW_REAL_DISPATCH` | 0 | HK-designated production verifier + 유효 증거 + 승인 원문 바인딩 + dispatch 요청 + **실행 계층 준비** + 차단 사유 0 | true |

2. **실행 계층 준비를 함수 인자에서 모듈 상수로 이동** — R1은 `real_execution_layer_ready` 인자였고 그래서 시험이 `True`를 넣어 `ALLOW`에 도달할 수 있었다. R2는 `REAL_EXECUTION_LAYER_READY = False` **모듈 상수**이며 `evaluate_real_approval()`은 이 값을 인자로 받지 않는다. 따라서 이 프로젝트에서 어떤 시험용 검증 객체도 `ALLOW_REAL_DISPATCH`를 만들 수 없다. 분류 규칙은 부작용 없는 순수 함수 `classify_decision()`으로 분리해 모든 행(특히 `ALLOW`행)을 계약 수준에서 직접 시험한다(AP-03).
3. **HK 지정(designation) 3중 일치 강제** — `verifier_trust_class == HK_DESIGNATED_CHANNEL_VERIFIER`(플러그인·응답 양쪽) + `hk_designation_record_id`/`sha256` + `env_pins.hk_designated_verifier_id`/`hk_designation_sha256`가 모두 일치해야 `hk_designated=true`. 하나라도 없거나 자기 선언이면 미지정으로 처리한다(AP-05).
4. **승인 원문 해시 결합 필수화** — 비-test 운영 검증 수단은 `approval_sha256` 바인딩을 반환하지 않으면 `AUTHENTICITY_APPROVAL_SHA256_BINDING_REQUIRED`로 차단(R1은 선택). 불일치는 `..._MISMATCH`로 차단(AP-04).
5. **하드 불변조건 2중** — ① `ALLOW` 직전 전 조건·차단 사유 0 재확인, ② **`real_dispatch_blocking_reasons`가 비어있지 않으면 `real_dispatch_allowed=true` 불가**. 위반 시 `invariant_violation` 기록 후 `BLOCKED`로 강등하고, 반환 직전 자기 일관성 검사를 한 번 더 수행한다.
6. **프로세스 카운터** — `_PROCESS_STATS["real_dispatch_allow_results"]`로 실제 허용값 생성 횟수를 계측, 시험 종료 시 0 확인(AP-03).

교정 전 반례(`pre-fix-counterexamples-r2.json` `REB2-N01`): R1에서 `decision=ALLOW_REAL_DISPATCH`, `exit=0`, `real_dispatch_allowed=true`, `real_dispatch_blocking_reasons`에 `REAL_EXECUTION_LAYER_NOT_READY` 병존 → **재현 true**. 교정 후 동일 입력: `PRODUCTION_CONTRACT_SIMULATION_PASS`(12)·`real_dispatch_allowed=false`(AP-02), HK-designated 클래스도 `BLOCKED`(78)·`real_dispatch_allowed=false`(AP-03).

### 2.2 `REB2-N02` (High) — PRE-A 원문 독립 재계산 + 발급 전 생성 계약

Astra 지적: PRE-A 증거 요약이 승인 `approval_sha256`에 의존해 발급 전 생성 불가, 검증기가 원문에서 digest를 재계산하지 않음, 후보·환경·보호 상태 결합 미흡.

교정 내용 — **신규 모듈 `bridge_phase_evidence.py`**:

1. **PRE-A 원문 레코드 분리** (`build_pre_a_evidence`) — `record_type/schema/created_before_approval/execution_id/candidate_id/candidate_aggregate_sha256/execution_environment/protection_state/protection_ready/observations(28)/item_ids_sha256/completed_at_utc`만 담는다. **`approval_record_id`·`approval_sha256`는 금지 필드**(`PRE_APPROVAL_FORBIDDEN_KEYS`)로 검사한다.
2. **digest 독립 재계산** (`verify_pre_a_evidence`) — `pre_a_evidence_sha256 = sha256(canonical(record − digest))`를 수신 측에서 다시 계산해 제출값과 대조(`PRE_A_EVIDENCE_SHA256_RECOMPUTATION_MISMATCH`). 28개 관측 항목의 개수·중복·미등록·미충족·페이로드 존재, 보호 상태 축에서 `protection_ready` 재계산 일치, 후보 ID/집계·환경 문자열을 모두 검사한다.
3. **발급 후 연결 레코드** (`build_pre_a_approval_link`) — PRE-A digest + 실제 발급 승인 원문 해시 + 실행 ID + 후보를 묶은 `link_sha256` 자기검증 레코드. 승인 원문에도 확장 필드 `pre_a_evidence_sha256`를 두고(`bridge_approval`), `APPROVAL_PRE_A_EVIDENCE_MATCHES_PHASE_DIGEST`로 결합한다.
4. **단계별 결합**(`build_phase_after_approval`) — HK-D7·PRE-B·DISPATCH가 `execution_id`/`approval_record_id`/`approval_sha256`/PRE-A digest(+환경·후보)를 모두 보유. `stage_events`는 **이벤트 전체 내용에 대한 sha256 사슬**(`event_digest`)로 바꿔, 이벤트 필드 변조 시 사슬이 깨진다.
5. **PRE-A 단독 스냅샷 상태** — `build_pre_approval_phase`는 승인 발급 전 상태(`approval_issued=false`, approval 필드 없음)로 유효하며, 발급 후 승인 검증에 그대로 쓰면 `PHASE_BINDING_FIELDS_PRESENT`로 차단된다(AP-07 부정 케이스).
6. **시험용 단계 생성 순서 수정** — `run_bridge_r2_tests.eval_approval()`은 ① PRE-A 원문 생성(승인 없음) → ② 승인 레코드 바이트(그 안에 PRE-A digest) → ③ **실제 발급된 승인 바이트 해시**로 HK-D7/PRE-B/DISPATCH 생성 순으로 진행한다. R1처럼 승인 객체를 먼저 만들고 과거 단계를 합성하지 않는다.

시험: AP-06(관측 내용 변조·보호축 변조·27개 누락 거부), AP-07(발급 전 생성 가능·발급 후 링크 결합·발급 전 스냅샷 오용 차단), AP-08(실행 ID·환경·후보·link digest 불일치 6종 차단).

### 2.3 `REB2-N03` (High) — Supervisor 필수 gate·GO 기록 성공 강제

교정 내용 (`bridge_supervisor.py`):

1. **조건부 우회 제거** — `run_child()`는 이제 gate_contract 없이 호출되면 `BLOCKED_GATE_CONTRACT_REQUIRED`로 fork 없이 종료한다. `on_spawn` 누락 → `BLOCKED_GATE_CONTRACT_REQUIRES_ON_SPAWN`, **`on_gate_sent` 누락 → `BLOCKED_GATE_CONTRACT_REQUIRES_ON_GATE_SENT`(GO 금지)**.
2. **합성 단위시험 진입의 구조적 분리** — 저수준 자원·게이트 원시시험은 `run_child_synthetic_unit_only()`로 이름·경로를 완전히 분리했다. 이 진입은 gate_contract·승인 핀·`on_gate_sent`를 **받지 않으며**(전달 시 `TypeError`), 결과에 `execution_entry_class=SYNTHETIC_UNIT_TEST_ONLY`, `production_use_prohibited=True`를 강제 표기한다. 파이프라인·실제 진입은 이 함수를 호출하지 않는다.
3. **명시적 성공만 인정** — GO 전송 후 게이트 기록기 응답은 **정확히 `{"ok": true}`만 성공**이다. `None`·`{}`·`{"ok": 1}`·`{"ok": "true"}`·`False`·예외·미호출은 모두 `gate_event_record_ok=false` + `execution_uncertain=true` + `auto_rerun_allowed=false` + `ledger.mark_uncertain()` + **원장 재조회로 `EXECUTION_UNCERTAIN` 확인**(`uncertainty_confirmed_in_ledger`).
4. 원장 제어 메서드(`record_event`/`mark_uncertain`/`mark_running`/`get`)의 **존재 자체를 gate 검증에서 강제**한다(`LEDGER_CONTROL_METHOD_MISSING`).

시험: SG-01(gate 없음/REAL 불완전/on_spawn 없음 → 실행 0), SG-02(기록기 없음 → GO 금지·beacon 0·원장 `DISPATCH_MARKED` 유지), SG-03(6가지 응답 형태별 성공/불확실 분기), SG-04(명시적 실패 응답 → 불확실·자동 재실행 금지), RI-05, D-13.

### 2.4 `REB2-N04` (High) — 승인~runtime 단일 명령 핀 신뢰 기준

교정 내용:

1. **승인 계약에서 명령 핀 필수화** — `authorized_command_pins[candidate_id]`(64hex) 존재·형식, `request.command_pin_sha256` 존재·형식, 둘의 일치를 **필수**로 검사(`AUTHORIZED_COMMAND_PINS_PRESENT`, `REQUEST_COMMAND_PIN_SHA256_PRESENT`, `CANDIDATE_COMMAND_PIN_MATCH`). 필드가 없으면 더 이상 "검사 생략"이 아니라 차단이다. 승인 보고서에 단일 기준값 `candidate_command_pin_sha256`을 노출한다.
2. **단일 신뢰 앵커 함수** (`bridge_command_pins.single_trust_anchor_check`) — 승인 핀 = 요청 핀 = `canonical_pin_digest(pin_obj)` = 원장 등록 핀 = gate 계약 핀 = `pin_obj.pin_digest`의 동일성과 후보 ID/버전 결합을 한 번에 강제한다.
3. **원장이 핀을 보유** — `executions.command_pin_sha256` 추가(스키마 `bridge-1-r2`), `create_execution(command_pin_sha256=...)`, `acquire_dispatch(command_pin_sha256=...)`가 등록 핀과 대조(`DISPATCH_COMMAND_PIN_SHA256_MISMATCH_VS_EXECUTION`), `verify_integrity()`가 형식 검사.
4. **Supervisor 이중 출처 제거** — gate 계약의 `approved_command_pin`이 **유일한 런타임 기준**이며, 별도 인자 `approved_command_pin`은 "동일 digest 주장"으로만 허용된다(다르면 `BLOCKED_COMMAND_PIN_SOURCE_MISMATCH`). gate 검증에서 `canonical_pin_digest(gate pin) == approval_command_pin_sha256 == approval_report.candidate_command_pin_sha256 == ledger.command_pin_sha256`을 모두 확인한다.
5. **파이프라인 사전 차단** — 어떤 원장 행도 만들기 전에 앵커 검증을 수행하고, 불일치면 `stage_failed=command_pin_anchor`로 종료(부작용 0). 증거에도 `command_pin_sha256`을 결합하고 자식 런타임 핀과 대조한다.

시험: SG-05(앵커 일치·pin 객체 변조·별도 인자 불일치·gate 핀 교체), SG-06(승인/요청 핀 누락·형식 오류·불일치·designated 검증자도 핀 없으면 차단), SG-07(gate 계약 11종 상호 불일치), RI-07(전체 핀 런타임 대조 6종 + 파이프라인 사전 차단), RI-02.

### 2.5 `REB2-N05` (High) — 실제 저장·봉인 증거의 내용 동일성

R1 제어 흐름은 "기존 증거 파일이 있으면 기록을 생략하고, 디스크 해시와 원장 해시만 비교하며, 의미 검증은 메모리 객체에 수행"했다. 교정 내용:

1. **기존 증거 경로 = 명시적 충돌** — 파이프라인은 증거 파일이 이미 있으면 **기록을 건너뛰지 않고 거부**한다(`EVIDENCE_PATH_ALREADY_EXISTS_COLLISION_REFUSED`). 기존 엔트리는 그대로 보존되며(사전·사후 SHA-256 동일 확인) 원장은 `BLOCKED`로 종결된다(EV-02).
2. **신규 전용 생성 + 긍정 확인** — `bridge_boundary.safe_create_bytes_exclusive()`가 `O_CREAT|O_EXCL`(+`O_NOFOLLOW`)로 만들고 `fsync` 후 **읽기 회귀(read-back)** 바이트·해시를 반환한다. 쓰기 결과가 긍정 확인되지 않으면 완료를 포기한다.
3. **바이트 동일성 필수 검증** — `Bytes(생성) == Bytes(디스크)`와 해시 일치를 필수 조건으로 검사(`EVIDENCE_GENERATED_BYTES_NOT_EQUAL_TO_DISK_BYTES`).
4. **디스크에서 재독해한 객체로 의미 검증** — `validate_bridge_evidence(disk_obj)` + `execution_id`/`approval_record_id`/`approval_sha256`/`candidate_id`/`command_pin_sha256`/`synthetic_test_only`/`real_execution_claimed=false`/`result.integrity_ok` 10종 재대조(`disk_meaning_checks`).
5. **원장은 같은 디스크 내용의 해시·크기를 기록**하고, 독립 비교 단계가 **디스크 파일 재독해**로 원장·증거·결과·승인·핀의 동일 실행 결합을 재확인한다.
6. **봉인 영수증도 전용 생성 + 읽기 회귀** — `sealed-receipt.json`은 `O_EXCL` 생성, 읽기 확인, 실행/승인/후보/핀/PRE-A digest/증거·결과 해시를 모두 결합한다(EV-05).

시험: EV-01~05, EV-08, RI-02, G-01~08(증거 의미 검증 회귀 유지).

### 2.6 `REB2-N06` (Medium) — 명시적 종결과 재시작 회복 판정

R1은 `RI-03`(dispatch 획득 실패) 후 원장이 `AUTHORIZED`, `RI-04`(GO 이전 중단) 후 `DISPATCH_MARKED`로 남았다. 교정 내용:

1. **`ABORTED` 전이 추가** — `ALLOWED_TRANSITIONS["DISPATCH_MARKED"]`에 `ABORTED` 추가, `BridgeLedger.abort()` 신설(REQUESTED/VALIDATED/AUTHORIZED/DISPATCH_MARKED에서만, 자식이 이미 RUNNING이면 거부). 소비 후 dispatch 획득 실패·GO 이전 중단은 모두 `ABORTED` + `EXECUTION_ABORTED` 사건으로 명시 종결된다(RI-03, RI-04, SG-08).
2. **결과 수집·증거 단계 실패의 종결** — 결과 파일 부재/판독 불가/캡처 실패는 `EXECUTION_UNCERTAIN` + **원시 증거 보존 파일 `evidence-incomplete.json`**(자식 stdout/stderr 해시·분류·결과 원시 해시·크기) 생성. 증거 조립·검증·기록·쓰기·비교·봉인 사건·검증 전이·완료 실패는 각각 `BLOCKED`로 종결(EV-06, EV-07).
3. **완료 승격의 단계별 긍정 확인** — `VERIFIED` 상태 재조회, `COMPLETED` 전이, 최종 원장 조회, 디스크 3파일(증거·결과·봉인) 재해시와 원장 값 대조까지 모두 통과해야 `completed=true`. **최종 원장 조회 실패는 "성공 미확인"**으로 처리(`completion_state_unconfirmed=true`, `completed=false`).
4. **재시작 회복 판정 포함** — 모든 종결 경로에서 `ledger.recover()` 결과를 산출물에 넣고, 재개방한 원장으로 재확인한다(`TERMINAL_REFUSE_RERUN:ABORTED|BLOCKED`, `REFUSE_AUTO_RERUN_UNCERTAIN`, `ALREADY_COMPLETED_REFUSE_RERUN`), 승인 재소비·재dispatch 획득 거부 확인.

시험: EV-06(4종 실패 종결), EV-07(5종 경로), RI-03, RI-04, SG-08, EV-08(정상 기준선).

### 2.7 `REB2-N07` (Medium) — 최신 실행 의존성 매니페스트

신규 `bridge_dependency_manifest.py` + `execution-input-manifest.json`(schema `reb.r2.execution-input-manifest.1`):

| 구분 | 내용 |
|---|---|
| legacy 참조 | REB-01 4집합(526/50/64/20)과 매니페스트 sha256 기록, `covers_r2_execution_dependency_set=false` 명시 |
| R2 실행 의존성 | 11파일(제어 10 + 시험 자식 1), **AST import closure**로 `bridge_pipeline.py` → 9개 모듈 폐포 계산·디스크 재계산 대조 |
| 기존 50과의 차이 | `bridge_command_pins.py`·`bridge_phase_evidence.py`·`bridge_pipeline.py`·`bridge_manifest_verify.py`는 **기존 EXECUTION_INPUT_SET 50에 없음**을 명시 |
| 원위치 측정 대상 | VERIFICATION_SET 64(원위치 측정), PRE-A 재측정 387(361+26, 21,272,165B), CB-FINAL frozen 5핀(sha256) |
| 이식 분류 | COPY_TO_ISOLATED_EXECUTION_ENV / FROZEN_MEASURE_IN_PLACE / MEASURE_IN_PLACE_BY_INDEPENDENT_VERIFIER / PRESERVE_IN_PLACE_REMEASURE_AT_PRE_A / PRESERVE_IN_PLACE_READ_ONLY_REFERENCE / CREATE_AT_REAL_EXECUTION_PENDING_HK / TOOL_NOT_EXECUTION_INPUT |

시험: TR-04(13개 검사 전건), RE-01~06(기존 4집합·이식 분류 회귀 유지).

### 2.8 `REB2-OBS-01` (Medium, 비차단) — 관측 구간과 무변경 보증의 분리

`capture_r2_preservation_snapshot.py`에 `measurement_scope_note`("단일 시점 관측 … 보증이 아니다")를, `compare_r2_preservation.py`에 다음을 추가했다.

- `observation_window`: `start_kst`/`end_kst`/`duration_seconds`(2,824초)와 "두 시점 관측이며 연속 보증이 아니다" 문구.
- `multi_point_observations`: R1 전(00:20:28)·R1 후(00:21:43)·R2 전(08:21:08)·R2 후(09:08:12) **4시점 파일별 SHA-256 동일** 여부(598파일) — 모두 동일 `true`.
- `claim_scope`: ① 두 시점 동일성 `proven_same_two_observed_points=true`, ② 기존 기록 핀 일치 `proven_matches_existing_recorded_pins=true`, ③ **전체 작업 기간 무변경 보증 `proven_whole_period_no_change_warranty=false`**, 626은 중복 미제거 관리 집계이며 고유 파일·동결 범위 확정이 아님을 명시.

시험: TR-03.

---

## 3. 교정 전(pre-fix) 반례 재현 — `pre-fix-counterexamples-r2.json`

R1 기준선(28파일, 27/27 해시 일치)을 읽기 전용 import해 8건 전부 재현했다.

| 지적 | 재현 관측값 (R1 코드·산출물) |
|---|---|
| REB2-N01 | `ProductionProfileFixturePlugin` → `decision=ALLOW_REAL_DISPATCH`, `exit=0`, `real_dispatch_allowed=true` + `REAL_EXECUTION_LAYER_NOT_READY` 병존 |
| REB2-N02 | PRE-A 증거 내용(`execution_environment`·`candidate_aggregate_sha256`)을 변조해도 `phase_order.ok=true`·`SYNTHETIC_VALIDATION_PASS`; PRE-A digest가 승인 해시에 따라 달라짐(발급 전 생성 불가) |
| REB2-N03 | gate_contract 없이 `run_child` → spawn·GO·exit 0; `on_gate_sent`가 `None`/`{}` 반환해도 `gate_event_record_ok=true`·불확실 미기록 |
| REB2-N04 | 승인에 `authorized_command_pins` 없음·요청에 `command_pin_sha256` 없음 → `SYNTHETIC_VALIDATION_PASS`; Supervisor가 별도 핀 우선 사용(동일성 미강제) |
| REB2-N05 | 기존 정크 증거 파일이 있는 상태에서 `completed=true`, 보고 증거 해시 = 정크 파일 해시, `all_match=true` |
| REB2-N06 | dispatch 획득 실패 → 원장 마지막 상태 `AUTHORIZED`, GO 이전 중단 → `DISPATCH_MARKED`, `recover_result` 없음 |
| REB2-N07 | legacy EXECUTION_INPUT_SET 50(고유명 44)에 R1 신규 모듈 4종 부재, R1 폴더에 의존성 매니페스트 없음 |
| REB2-OBS-01 | R1 전후 관측 구간 75초 < 반례 생성(00:10:45)~전 스냅샷(00:20:28) 간격, `observation_window`/`claim_scope` 필드 없음 |

교정 후 동일 입력의 반전: AP-01~08, SG-01~08, EV-01~08, RI-01~07, TR-03/04에서 차단·모의 판정·명시 종결로 확인했다.

---

## 4. 교정 후 전체 시험 — 130/130 PASS / 0 FAIL

- 실행: `python3 -I -B -S run_bridge_r2_tests.py` (표준 라이브러리만, 네트워크 0, 샌드박스 `/workspace/.tmp/iaas_bridge_01_r2/`만 사용 → Z-01 삭제·잔존 0)
- 시각: 2026-12-30 09:07:49 ~ 09:08:11 KST

| 시험군 | 수 | 결과 | 대표 근거 |
|---|---:|---|---|
| A-01~06 (CB-FINAL 핀·가드) | 6 | PASS | 핀 5종 직접 일치, ex01/common/ex04/ex06 경계 |
| B-01~13 (승인 계약) | 13 | PASS | B-01 합성 통과, B-12/13 R2 단계 증거 계약 |
| C-01~12 (단일사용 원장) | 12 | PASS | 6프로세스 단일 승자, 재시작, append-only, 보호 루트 |
| D-01~14 (경계·자원·Supervisor 원시) | 14 | PASS | 자식 전용 RLIMIT_FSIZE, BOUNDED_FILE_WRITE, timeout, on_spawn 거부 |
| F-01~07 (PRE 안전조건) | 7 | PASS | C01-01 AND, C01-06 잔존 0, C02/C03 |
| G-01~08 (증거 의미) | 8 | PASS | 영수증 대조, 미관측 null, 합성→실실행 승격 거부 |
| R-01~05 (기존 자산 회귀) | 5 | PASS | ex01 가드, plan-only, 동결 112, v1.0.0 30, 보존 598 동일 |
| RE-01~06 (REB-E) | 6 | PASS | 4집합 640 디스크 대조, 핀 5/5, 이식 분류 |
| RB-01~06 (승인 R1 회귀, 기대값 교정) | 6 | PASS | RB-02/03/05 → `PRODUCTION_CONTRACT_SIMULATION_PASS`·`real_dispatch_allowed=false` |
| RC-01~06 (원장 R1 회귀) | 6 | PASS | 해시 대조·롤백·dispatch 재확인·경쟁 |
| RF-01~08 (사전검사 R1 회귀) | 8 | PASS | 17개 정확 집합·재계산 일치 |
| RI-01~10 (통합, R2 교정) | 10 | PASS | RI-02 완주·RI-03/04 `ABORTED` 종결·RI-05 불확실·RI-07 단일 앵커 |
| **AP-01~08 (R2 승인)** | 8 | PASS | 실제 허용값 0건, HK 지정 3중 일치, PRE-A 발급 전 생성, 후보·환경 결합 |
| **SG-01~08 (R2 Supervisor)** | 8 | PASS | gate 필수·기록기 필수·명시 성공만·단일 핀·11종 불일치·회복 |
| **EV-01~08 (R2 증거·봉인)** | 8 | PASS | 바이트 동일·충돌 거부·디스크 재검증·5종 실패 종결·정상 기준선 |
| **TR-01~04 (R2 회귀·보존·매니페스트)** | 4 | PASS | 레거시 102 유지·추적 완전성·626 분리·의존성 매니페스트 |
| Z-01 (정리) | 1 | PASS | 임시 루트 잔존 0 |
| **합계** | **130** | **130 PASS / 0 FAIL** | |

시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`. `real_dispatch_allow_results`는 `bridge_approval` 프로세스 카운터이며 AP-03 결과 `allow_results_process_wide=0`으로 확인했다.

### 4.1 기대값 교정 (R2-TR01)

| 시험 | R1 기대 | R2 기대(교정) |
|---|---|---|
| RB-02 `production_profile_positive` | `ALLOW_REAL_DISPATCH`(exit 0) | `PRODUCTION_CONTRACT_SIMULATION_PASS`(exit 12)·`real_dispatch_allowed=false` |
| RB-03 `production_with_evidence_positive` | `ALLOW_REAL_DISPATCH` | `PRODUCTION_CONTRACT_SIMULATION_PASS`·`real_dispatch_allowed=false` |
| RB-05 `production_with_dispatch` | `ALLOW_REAL_DISPATCH` | `PRODUCTION_CONTRACT_SIMULATION_PASS`·`real_dispatch_allowed=false` |
| RI-01 production-profile 경로 | `ALLOW_REAL_DISPATCH` 보고 후 실행 0 | `PRODUCTION_CONTRACT_SIMULATION_PASS` 보고·실행 0 |
| RB-04 PRE-A 검증 | 승인 필드 결합 | 원문 digest 독립 재계산(내용 변조 차단) |
| RB-06 PRE-A 중복/충돌/미등록 | `satisfied`/`items` 목록 | 원문 관측 항목(28) 기준 |

---

## 5. 합성 전용 EX-08급 통합 파이프라인 (R2)

단일 흐름: **PRE-A 원문(승인 전 생성) → 승인 원문(PRE-A digest 포함) → 사전검사 17 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→소비→dispatch, 핀 등록) → Supervisor gate(PRE_GO 사건 → on_spawn → GO → mark_running+GO_SENT) → 합성 자식(BOUNDED_FILE_WRITE) → 결과 캡처 → 증거 조립 → 디스크 전용 생성·재독해·재검증 → 독립 비교 → 봉인 영수증 → VERIFIED → COMPLETED**.

`synthetic-pipeline-trial.json`(독립 1회 시험): `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, 증거 `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, 봉인 읽기 확인 `true`, `comparison.all_match=true`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`.

R2 교정 경로 확인: dispatch 획득 실패→`ABORTED`, GO 이전 중단→`ABORTED`, GO 이후 미확인→`EXECUTION_UNCERTAIN`(자동 재실행 금지), 결과 판독 불가→`EXECUTION_UNCERTAIN`+원시 증거 보존, 증거 충돌→`BLOCKED`(기존 파일 보존), 봉인/검증/완료 실패→`BLOCKED`, 최종 원장 조회 실패→완료 미확인.

---

## 6. 보존 검증 (626엔트리) 및 관측 범위

`preservation-before.json`(08:21:08 KST) → `preservation-after.json`(09:08:12 KST) 전 파일 per-file SHA-256 대조:

| 집합 | 엔트리 | 바이트 | 전후 동일 |
|---|---:|---:|---|
| 관리상 보존 526 (361+26+19+36+41+43) | 526 | 24,682,815 | true |
| 역사 51 (R4 39·EXEC-PRE R1 9·C1 3) | 51 | 2,183,274 | true |
| 원본 bridge-01 | 21 | 1,090,538 | true (SHA256SUMS 20/20) |
| **기존 598** | **598** | **27,956,627** | **true** |
| R1 산출물 | 28 | 1,098,989 | true (SHA256SUMS 27/27) |
| **관리상 합계(중복 미제거)** | **626** | **29,055,616** | **changed/missing/added 0/0/0** |

관측 범위(OBS-01): `observation_window` 08:21:08~09:08:12 KST(2,824초), `multi_point_observations` 4시점(00:20:28/00:21:43/08:21:08/09:08:12) 파일별 동일 `true`(598파일), `claim_scope.proven_whole_period_no_change_warranty=false`. 즉 이 대조는 **두 시점(및 R1 전후) 파일 동일성과 기존 기록 핀 일치**를 입증하며, 전 작업 기간 연속 무변경 보증이 아니다.

### 6.1 작업 중 발생한 쓰기와 원상 복구 (투명 기재)

R2 시험 실행기 초기 버전이 출력 경로 상수를 잘못 잡아 **2026-12-30 08:49 KST에 R1 폴더의 `test-results.json`·`test-log.txt`·`requirements-trace.json`·`trace-consistency-check.json` 4파일을 R2 결과로 덮어썼다.** 즉시 발견해 공개 산출물 번들(`downloads/iaas-real-execution-bridge-01-r1-all28.txt`, 해시 포함 28섹션)에서 4파일을 바이트 단위로 복원했고, ① R1 `SHA256SUMS.txt` **27/27 일치**, ② 보존 스냅샷 4시점 파일별 동일, ③ `pre-fix-counterexamples-r2.json`의 R1 27/27 재확인으로 원상임을 입증했다. 시험 실행기는 경로를 R2로 고쳐 재실행했고, 이후 R1 폴더에 대한 쓰기는 0이다.

---

## 7. 변경점 대조표 (R1 → R2, R1·원본은 무변경)

| 파일(R2) | 상태 | 바이트(R1→R2) | +/- 행 | 주요 변경 |
|---|---|---|---|---|
| `bridge_approval.py` | 교정 | 58,171 → 71,693 | +521/-355 | 결정 5분류(시뮬레이션 통과 12 신설)·실행계층 준비 모듈 상수화·HK 지정 3중 일치·승인 해시 결합 필수·하드 불변조건 2중·`classify_decision` 순수 함수·R2 단계 증거 계약·명령 핀 필수화 |
| `bridge_phase_evidence.py` | **신규** | – → 21,174 | – | PRE-A 원문(승인 필드 금지)·digest 독립 재계산·발급 후 링크 레코드·단계별 결합·이벤트 전체내용 해시 사슬 |
| `bridge_supervisor.py` | 교정 | 34,969 → 44,305 | +241/-99 | gate 필수(우회 제거)·on_gate_sent 필수·명시적 `{"ok":true}`만 성공·불확실 원장 확인·합성 단위시험 진입 분리·단일 핀 앵커 |
| `bridge_pipeline.py` | 교정 | 24,704 → 55,394 | +651/-139 | 핀 앵커 사전 차단·증거 충돌 거부·전용 생성+읽기 회귀·디스크 재독해 의미 검증·실패 9종 명시 종결·회복 판정·완료 단계별 확인 |
| `bridge_ledger.py` | 교정 | 46,827 → 50,546 | +65/-9 | 스키마 `bridge-1-r2`·`command_pin_sha256` 컬럼·dispatch 핀 대조·`abort()`·`DISPATCH_MARKED→ABORTED` 전이·핀 형식 무결성 |
| `bridge_command_pins.py` | 교정 | 11,749 → 14,848 | +53/-0 | `single_trust_anchor_check`(승인=요청=핀객체=원장=gate)·후보 필드 검증 |
| `bridge_boundary.py` | 소폭 | 18,822 → 20,779 | +41/-0 | R2 보호 루트·`safe_create_bytes_exclusive`(O_EXCL·fsync·읽기 회귀) |
| `bridge_evidence.py` | 소폭 | 11,713 → 12,479 | +13/-1 | `command_pin_sha256` 결합·자식 런타임 핀 대조·후보 ID 필수 |
| `bridge_test_child.py` | 확장 | 3,788 → 4,563 | +18/-2 | `emit_bad_result` 모드(결과 판독 불가 경로) |
| `bridge_manifest_verify.py` | 동일 | 15,329 → 15,329 | 0/0 | 변경 없음(REB-E 회귀 유지) |
| `bridge_precheck_guard.py` | 동일 | 42,728 → 42,728 | 0/0 | 변경 없음(R1-D CLOSED 유지) |
| `bridge_dependency_manifest.py` | **신규** | – → 17,815 | – | R2 실행 의존성 집합·AST import closure·원위치 측정 대상·이식 분류 |
| `run_bridge_r2_tests.py` | **신규** | – → 237,398 | – | 130 시험 실행기(레거시 102 + R2 28) |
| `reproduce_r2_prefix_counterexamples.py` | **신규** | – → 28,798 | – | 교정 전 8건 재현(R1 읽기 전용) |
| `capture_r2_preservation_snapshot.py` / `compare_r2_preservation.py` | **신규** | – / – | – | 626 스냅샷·전후 대조·OBS-01 관측범위·4시점 대조 |
| `emit_synthetic_trial_artifact.py` / `build_execution_dependency_manifest.py` / `finalize_r2_validation.py` | **신규** | – | – | 합성 1회 시험·의존성 매니페스트·최종 검증 |

---

## 8. 산출물 목록 (`/workspace/downloads/iaas-real-execution-bridge-01-r2/`)

| 파일 | 역할 | Astra 자료 요청 |
|---|---|---|
| `00-BRIDGE-01-R2-REPORT.md` | 본 종합 보고서 | – |
| `pre-fix-counterexamples-r2.json` | 교정 전 반례 8/8 재현(R1 읽기 전용) | REB2-M02 |
| `synthetic-pipeline-trial.json` | 합성 통합 1회 시험 요약·증거·봉인 | REB2-M02 |
| `execution-input-manifest.json` | 최신 R2 실행 의존성·원위치 측정 대상·이식 분류 | REB2-M03 |
| `bridge_approval.py` | R2-A/B 승인 검증기 | REB2-M01 |
| `bridge_phase_evidence.py` | R2-B PRE-A 원문·발급 후 링크·단계 결합 | REB2-M01 |
| `bridge_supervisor.py` | R2-C/D 통제 진입·단일 핀 | REB2-M01 |
| `bridge_pipeline.py` | R2-D/E/F 통합 파이프라인 | REB2-M01 |
| `bridge_command_pins.py` | R2-D 단일 신뢰 앵커 | REB2-M01 |
| `bridge_evidence.py` | 증거 결합(핀 포함) | REB2-M01 |
| `bridge_ledger.py` | R2-D/F 원장(핀·ABORTED) | – |
| `bridge_boundary.py` | 전용 생성·보호 루트 | – |
| `bridge_precheck_guard.py` / `bridge_manifest_verify.py` | R1-D/REB-E 회귀 유지(무변경) | – |
| `bridge_test_child.py` | 합성 시험 자식(제품 아님) | – |
| `bridge_dependency_manifest.py` | R2-G 의존성 매니페스트 빌더·검증기 | – |
| `run_bridge_r2_tests.py` | 130 시험 실행기 | – |
| `test-results.json` / `test-log.txt` / `requirements-trace.json` / `trace-consistency-check.json` | 시험 원시 결과·로그·추적표·정합성 | REB2-M02 |
| `reproduce_r2_prefix_counterexamples.py` / `emit_synthetic_trial_artifact.py` / `build_execution_dependency_manifest.py` | 재현·시험·매니페스트 스크립트 | – |
| `capture_r2_preservation_snapshot.py` / `compare_r2_preservation.py` | 보존 스냅샷·대조 | REB2-M03 |
| `preservation-before.json` / `preservation-after.json` / `preservation-comparison.json` | 626 전후 스냅샷·대조(관측범위·claim scope) | REB2-M03 |
| `finalize_r2_validation.py` / `final-validation.json` | 최종 검증 | – |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외), `sha256sum -c` 전건 OK | REB2-M03 |

---

## 9. 절대 제약 준수 확인

| 제약 | 결과 |
|---|---|
| 기존 보존본 626엔트리 수정·삭제 금지 | 준수 — changed/missing/added 0/0/0, 기존 598·R1 28 각각 identical |
| 원본 bridge-01 21파일 1바이트 변경 금지 | 준수 — SHA256SUMS 20/20 OK |
| R1 28파일 변경 금지 | 준수 — SHA256SUMS 27/27 OK (06절의 사고·복구 후 재확인) |
| 실제 제품 663건 실행 0 | 준수 — `real_product_execution_count=0` |
| 실제 HK 승인 레코드 발급 0 | 준수 — `approval_issued=false`, `approval_record_issued_by_bridge=false` |
| 실제 PRE-A 실측·L3 적용·원본 chmod 0 | 준수 — 각 카운터 0 |
| `rhk103/dart`·`rhk103/DART-` 쓰기/푸시 금지 | 준수 — GitHub/네트워크 접촉 0 |
| D-03 자료 혼합 금지 | 준수 — 접근·혼합 없음 |
| 임시 폴더 종료 시 삭제 | 준수 — `.tmp/iaas_bridge_01_r2*` 잔존 0 |
| 추가 비용 | $0 (표준 라이브러리만) |

---

## 10. 남은 한계 — 다음 단계 (자동 승격 금지)

1. **실제 HK 승인 채널 진본성 검증 수단 미연결** — 기본 `UnconnectedAuthenticityPlugin`은 fail-closed이며, 실제 수단은 HK가 지정·연결해야 한다. R2는 그 부재를 `AUTHENTICITY_VERIFIER_NOT_HK_DESIGNATED`로 명시하고 `ALLOW_REAL_DISPATCH`를 만들지 않는다.
2. **`REAL_EXECUTION_LAYER=NOT_READY` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `approval_issued=false` 유지** — 실제 실행 진입은 하드 차단이다. 실행 계층 준비는 모듈 상수라 시험으로도 해제되지 않는다(해제는 별도 HK 승인 단위).
3. **실제 경로 승인 미완(`PENDING_HK`)** — EXEC-PRE-R1 제안 경로·승인 슬롯 루트는 여전히 승인 전이며 아무것도 생성되지 않았다.
4. **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한** — 승인 자원 한도에서 HK가 확정해야 하며 현재 합성 값(64KiB)만 사용.
5. **Astra 독립 재실행 0** — 본 제출은 자체 실행 결과이며, 독립 재실행·호스트 직접 재측정은 Astra 측 몫이다.
6. 실제 663건 실행·PRE-A 실측·L3 실측·`ELR1-F07`/`TR-GATE` 0/5는 별도 HK 승인·실행자·환경 확정 후에만 진행한다.

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 지적 8건(`REB2-N01`~`REB2-N07`+`REB2-OBS-01`) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ R2-A~R2-H 트랙별 확인 결과, ④ 130개 시험(레거시 102 + R2 신규 28 AP/SG/EV/TR) 재검증 결과(통과 확인·미흡 항목), ⑤ 교정 전 반례 8/8 재현 타당성 확인, ⑥ R2 합성 EX-08급 통합 파이프라인·RI-01~10 검토 결과, ⑦ 10개 핵심 검토 항목(`focus_reviews`)별 검토 결과, ⑧ 보존 626엔트리 `0/0/0`·관측 범위·08:49 KST 사고 복원 투명 기재·경계(`d03_isolated`, `/workspace/dart` 무변경, 실제 663건 `NOT_RUN`, `approval_issued=false`) 확인, ⑨ 원문 코드·JSON 대조 근거(파일:행 인용), ⑩ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑪ 미확인·경계 표기 검토, ⑫ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-BRIDGE-01-R2-PILOT-012"`
- `pilot_id`: `"IAAS-BRIDGE-01-R2-PILOT-012"`
- `work_unit`: `"IAAS-REAL-EXECUTION-BRIDGE-01-R2"`
- `in_reply_to`: `"IAAS-REAL-EXECUTION-BRIDGE-01"`
- `reply_to_message_id`: `"MSG-4a4cef6168f791cc23429be89aa7e46a"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `3` (BRIDGE-01 스레드 — Handover v14.1 `FAIL` 이후 R2 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R2 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **8개 항목** 배열 — `REB2-N01`~`REB2-N07` + `REB2-OBS-01`. 각 원소: `{"id": "REB2-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `test_verification`: 객체 하나 — `{"total": 130, "verified_pass": <int>, "verified_fail": <int>, "failed_test_ids": [<실패 시험 id>], "legacy_102_preserved": <bool>, "summary": "...", "evidence_ref": "..."}` (130 시험 재검증 집계)
- `pre_fix_repro_verification`: 객체 하나 — `{"total": 8, "verified_reproduced": <int>, "failed_repro_ids": [<재현 안 된 id>], "summary": "...", "evidence_ref": "..."}` (교정 전 반례 8건 재현 확인)
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `approval_source_separation_review`, `pre_a_evidence_recomputation_review`, `supervisor_gate_enforcement_review`, `command_pin_single_anchor_review`, `evidence_disk_identity_review`, `explicit_termination_recovery_review`, `dependency_manifest_review`, `observation_scope_transparency_review`, `synthetic_pipeline_r2_review`, `preservation_and_boundaries_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `bridge-01-r2/00-BRIDGE-01-R2-REPORT.md`, `bridge-01-r2/test-results.json`, `bridge-01-r2/bridge_approval.py`, `bridge-01-r2/bridge_phase_evidence.py`, `bridge-01-r2/bridge_supervisor.py`, `bridge-01-r2/bridge_command_pins.py`, `bridge-01-r2/bridge_pipeline.py`, `bridge-01-r2/bridge_ledger.py`, `bridge-01-r2/pre-fix-counterexamples-r2.json`, `bridge-01-r2/synthetic-pipeline-trial.json`, `bridge-01-r2/preservation-comparison.json`, `bridge-01-r2/execution-input-manifest.json` 등). 최소한 `REQUEST`와 `bridge-01-r2/00-BRIDGE-01-R2-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-30T01:00:00Z`)
- (권장, 선택) `track_review`(R2-A~R2-H), `recommended_disposition`, `verification_scope`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-BRIDGE-01-R2-PILOT-012",
  "pilot_id": "IAAS-BRIDGE-01-R2-PILOT-012",
  "work_unit": "IAAS-REAL-EXECUTION-BRIDGE-01-R2",
  "in_reply_to": "IAAS-REAL-EXECUTION-BRIDGE-01",
  "reply_to_message_id": "MSG-4a4cef6168f791cc23429be89aa7e46a",
  "round": 3,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "REB2-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB2-N02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB2-N03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB2-N04", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB2-N05", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB2-N06", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB2-N07", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB2-OBS-01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "test_verification": {
    "total": 130,
    "verified_pass": 130,
    "verified_fail": 0,
    "failed_test_ids": [],
    "legacy_102_preserved": true,
    "summary": "...",
    "evidence_ref": "..."
  },
  "pre_fix_repro_verification": {
    "total": 8,
    "verified_reproduced": 8,
    "failed_repro_ids": [],
    "summary": "...",
    "evidence_ref": "..."
  },
  "focus_reviews": {
    "approval_source_separation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "pre_a_evidence_recomputation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "supervisor_gate_enforcement_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "command_pin_single_anchor_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "evidence_disk_identity_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "explicit_termination_recovery_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "dependency_manifest_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "observation_scope_transparency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "synthetic_pipeline_r2_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_and_boundaries_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "bridge-01-r2/00-BRIDGE-01-R2-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-30T01:00:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK의 단일 원문 번들(`all35.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale`에 어떤 경로로 파일을 수신했는지 적어 주세요.
