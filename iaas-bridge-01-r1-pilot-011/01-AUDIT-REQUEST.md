# 01 — IAAS 실제 실행 브릿지 R1 (`IAAS-REAL-EXECUTION-BRIDGE-01-R1`) 독립 기술 검토 요청서 (`IAAS-BRIDGE-01-R1-PILOT-011`)

- 케이스 ID: `IAAS-BRIDGE-01-R1-PILOT-011` · 파일럿 ID: `IAAS-BRIDGE-01-R1-PILOT-011` · 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R1` — Astra Handover v14.0 (`FAIL`, `REB1-N01~08`) 대응 `R1-A~R1-H` 일괄 교정 + 합성 전용 `EX-08`급 단일 흐름 통합 파이프라인 **28파일** 독립 검토 의견 요청
- 검토 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R1` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`**
- 회신 대상(`in_reply_to`): `IAAS-REAL-EXECUTION-BRIDGE-01` (Astra **Handover v14.0**, 판정 **`FAIL — 실제 실행 연결 전 승인·원장·사전검사 계약의 필수 하드닝 필요`**, 신규 지적 `REB1-N01` Critical 1 · `REB1-N02~N05` High 4 · `REB1-N06~N08` Medium 3 · 회신 원문 `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-V140/reply-raw.txt`, 58,881B, SHA-256 `130197bf86002a395f759b78f1396d9824755ad79cfd268280b667804ef11d2e`)
- **이 요청은 실제 실행 브릿지(`BRIDGE-01`) 스레드의 R1 재검토(round 2)입니다.** READINESS-01 스레드(Round 5 `PASS`로 종결)나 실행 제어 계층 EL-R1 스레드(`CB-FINAL Pilot-005 = PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#178255` 선택 카드("① `IAAS-REAL-EXECUTION-BRIDGE-01-R1` 착수 — R1-A~H 일괄 교정 + 합성 EX-08급 통합 파이프라인, 기존 원본 무변경, 실제 실행 0회") · HK `#178502`("압축말고 링크주면 되자너" — 완료 산출물을 `rhk103/DART-` 게시 + raw 링크로 전달) · HK `#176057`(감사자료 전용 `rhk103/DART-` 완료 시 자동 게시 지시)
- 생성: 2026-12-29T22:14:57Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-ef28d1a0bbec75940833113640c7cb6e` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `bridge-01-r1/` **28파일**은 R1 산출물 **원본 바이트 그대로**입니다(`bridge-01-r1/SHA256SUMS.txt` **27/27 OK**, 자기 제외·비순환; 상위 `SHA256SUMS.txt` **30/30 OK** = 제어 2파일 + `bridge-01-r1/` 28파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `858a0578039c7975fa79f9ee184ee213e849763d`(현재 `main` HEAD, 직전 게시물은 D-03 P2-R7 커밋)입니다. 직전 IAAS 게시물은 `iaas-readiness-r4-pilot-010/`(커밋 `0558dd58ae411d3f6dd301b270a6093a8d479b4e`, READINESS-01 스레드)이며, 그 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Handover v14.0(`IAAS-REAL-EXECUTION-BRIDGE-01` 판정 **`FAIL`**)의 신규 지적 **`REB1-N01~N08`**(Critical 1 · High 4 · Medium 3) 전부에 대응해 `IAAS-REAL-EXECUTION-BRIDGE-01-R1`을 완료했습니다. 세부 교정(`R1-A~R1-H`)과 합성 전용 `EX-08`급 단일 흐름 통합 파이프라인(`bridge_pipeline.py`)이 지적의 원인을 실제로 제거했는지 원문 코드·JSON·문서 기준으로 독립 재검토해 주세요. 각 지적은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 판정해 주세요.
2. 특히 아래 **10가지 핵심 검토 항목**(`focus_reviews`)을 중점 확인해 주세요: ① **합성/실제 승인 판정 완전 분리**(R1-A — 결정값 4분류 `ALLOW_REAL_DISPATCH`(0)/`SYNTHETIC_VALIDATION_PASS`(10)/`AWAITING_DISPATCH_REQUEST`(11)/`BLOCKED`(78), `test_only`·`production_ready` 정규화, 하드 불변조건), ② **단계 증거 결합**(R1-B — `phase_state` 실행ID·승인원문 결합, PRE-A 28/PRE-B 2 중복·충돌·미등록 거부, 증거 해시 결합, 단조 시각·해시 사슬 저널), ③ **원장 승인 원문 결합**(R1-C — `binding_sha256`, 동일 트랜잭션 해시 대조·불일치 롤백, `acquire_dispatch` 재검증, 6프로세스 경쟁), ④ **사전검사 17개 완전성**(R1-D — `C01 7 + C02 5 + C03 5 = 17` 정확 집합·유일성·verdict/자료형·`protection_ready` 재계산·조건부 NA 근거), ⑤ **Supervisor 진입 계약**(R1-E — `gate_contract` 필수·`on_spawn` 필수, GO 전 `PRE_GO_GATES_VERIFIED`·`PRE_GO_ABORTED`, GO 후 기록 실패 `EXECUTION_UNCERTAIN`·자동 재실행 금지, `run_real_execution_request()` 영구 차단), ⑥ **개별 사전검사 입력 일관성**(`REB1-N06` — 심링크 순수 관측·잔존 수/목록 일치·C02 상태축 모순·HK 대안 수용 결정 원본), ⑦ **후보별 전체 명령 핀**(`REB1-N07` — `bridge_command_pins.py`, 전체 argv·Python·스크립트·작업경로·환경·자원/쓰기 상한·`pin_digest` 결합), ⑧ **매니페스트 검증·추적 정합화**(`REB1-N08` — `bridge_manifest_verify.py` RE-01~06, A-01 핵심 핀 5종 직접 검증, `REB-E` 추적 키 추가), ⑨ **합성 EX-08급 통합 파이프라인**(R1-G — 단일 흐름 `REQUESTED→VALIDATED→AUTHORIZED→DISPATCH_MARKED→RUNNING→RESULT_CAPTURED→VERIFIED→COMPLETED`, RI-01~10), ⑩ **회귀·교정 전 재현·보존·경계**(교정 전 반례 8/8, 전체 시험 102/102, 보존 598엔트리 `0/0/0`, `d03_isolated`, 실제 제품 663건 0회).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(REB1-N01~N08 = 8항목), `test_verification`(102 시험 재검증 집계), `pre_fix_repro_verification`(8건 재현 집계), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-BRIDGE-01-R1-REPORT.md` 본문을 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 31파일 전체를 담은 **단일 원문 번들**(`all31.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R1 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER=NOT_READY`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r1-pilot-011/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r1-pilot-011/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 + `bridge-01-r1/` 28파일 = 30줄 체크섬, 자기 제외 비순환, 30/30 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r1-pilot-011/SHA256SUMS.txt` |

### 1.2 `bridge-01-r1/` — `IAAS-REAL-EXECUTION-BRIDGE-01-R1` 28파일 (원본 그대로, 1,098,989B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r1-pilot-011/bridge-01-r1/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `bridge-01-r1/00-BRIDGE-01-R1-REPORT.md` | 31,407 | `7c591bf7be95254527a66bbd3863887632374a2916c2fdc118a214bfd7c4045e` | R1 종합 보고서 (REB1-N01~08 대응표·R1-A~H·교정 전 재현 8/8·102/102·합성 EX-08 파이프라인·보존 598·한계) |
| `bridge-01-r1/01-prefix-counterexamples.json` | 8,018 | `618511fb76075da960e3f984af073c0aac67b7b29f1b16dc5bf149b1d7b79e42` | 교정 전 반례 재현 8/8 결과 (원본 bridge-01 20/20 해시 일치 포함) |
| `bridge-01-r1/02-synthetic-pipeline-trial.json` | 25,579 | `56962b60553ad6a4a8d6ab05c9db195c1c255f491cb6bd86216469f913582d8b` | 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증 |
| `bridge-01-r1/SHA256SUMS.txt` | 2,446 | `c54e25cca5d3e850d209484dc0706f2745f3e9c37515165787b2f38224b15bf7` | bridge-01-r1 27파일 체크섬 목록 (자기 제외, 비순환, 27/27 OK; 원본 그대로) |
| `bridge-01-r1/bridge_approval.py` | 58,171 | `551356fe10a9e8b59d73a343a653f1ab57ba774bd6b6cabe842e33d02271e371` | R1-A/B 실승인 검증기 (결정값 4분류·종료코드 0/10/11/78·단계 증거 결합·확장 명령 핀) |
| `bridge-01-r1/bridge_boundary.py` | 18,822 | `b832a0d55d0bcb59ae3c3ac28c8199bc189a15cca46a8ecce59aec8b47335c20` | 역할 분리 쓰기 경계 (R1 보호 루트 반영) |
| `bridge-01-r1/bridge_command_pins.py` | 11,749 | `b167d4078382f2d3ee08b884d732ec0440f0a9eb3a7cf37b2de12c292fabc442` | R1-E/N07 후보별 전체 명령 핀 (전체 argv·Python·작업경로·환경·자원/쓰기 상한·pin_digest) |
| `bridge-01-r1/bridge_evidence.py` | 11,713 | `c16963d6721e72fc13c82acdaea14d05a8f0d7bbc41dacd35f3f7d21adc59e3e` | 증거 조립·검증 (R1 출처 분리 — 실제 수집기 실제 실행 맥락 강제) |
| `bridge-01-r1/bridge_ledger.py` | 46,827 | `60078abb91e6cd57288f961f0993931c5fb7af381a6eab85d22abe5475cafedc` | R1-C 영속 단일사용 원장 (승인 원문 결합·binding_sha256·동일 트랜잭션 해시 대조) |
| `bridge-01-r1/bridge_manifest_verify.py` | 15,329 | `f2ff083401a55e283c23a7b1853cd4022a74d4a0a06393913bd3ecc4035dd812` | R1-F/REB-E 매니페스트 검증기 (4집합 무결성·역할 충돌·이식 분류·디스크 대조) |
| `bridge-01-r1/bridge_pipeline.py` | 24,704 | `1689e79f9a85319d195600cb4980b35bc25eddb8e781e8eda66d0a1aef674088` | R1-G 합성 EX-08급 단일 흐름 통합 파이프라인 (+ 실제 진입 영구 차단) |
| `bridge-01-r1/bridge_precheck_guard.py` | 42,728 | `4395e87f93a2310bce768a34cb7ba91bba5fd9777904da9112b0a1776bcdf7c8` | R1-D/N06 사전검사 완전성 (17개 정확 집합·protection_ready 재계산·입력 일관성) |
| `bridge-01-r1/bridge_supervisor.py` | 34,969 | `5c717e0b568c35667f408a245b7194537859ddc2fa5a718a4e8449f65ba97af0` | R1-E Supervisor 진입 계약 (gate_contract 필수·PRE_GO 사건·GO 후 불확실 보존·명령 핀 검증) |
| `bridge-01-r1/bridge_test_child.py` | 3,788 | `9e9a5dbf49a19bb9db87daf1aa88c8d014ceddc00198d74d586860bf90fbab07` | 합성 시험 자식 (제품 아님, emit_result 모드) |
| `bridge-01-r1/capture_r1_preservation_snapshot.py` | 8,483 | `e6a67fa75e6bc7d4fb01b308b6439c0727fbf01ef1d9ee2730cc420aa8d27061` | 보존 전후 스냅샷 캡처 스크립트 (598 엔트리) |
| `bridge-01-r1/compare_r1_preservation.py` | 5,356 | `943d682ba19b0a3eec1c1e16cafc2bbe508a65ab0512e8e92701ccb29219195d` | 보존 전후 대조 스크립트 (파일별 SHA-256) |
| `bridge-01-r1/emit_synthetic_trial_artifact.py` | 7,839 | `09b852c12eac9da7631b2d2c7112e401b8a9747e52d669a53e157f238539bdd7` | 합성 통합 1회 시험 산출물 생성 스크립트 |
| `bridge-01-r1/final-validation.json` | 5,911 | `0075459bb3555feb75aa4a626fb77dd4f880e0a2d9e7f85e825ae889151370fb` | 최종 검증 (전 파일 UTF-8·임시 잔존 0·보존 동일·시험 102/102·원본 20/20, all_valid=true) |
| `bridge-01-r1/finalize_r1_validation.py` | 10,012 | `3ed475382d5e0403a6bc6888f5f5490e31a4c5df38229211d117614e69fc3afb` | 최종 검증 스크립트 |
| `bridge-01-r1/preservation-after.json` | 230,542 | `cee532a7143c82e2ccae478e143a46d82368e85770a415416e89a6ae2c1cafdb` | 보존 대상 R1 작업 후 SHA-256 스냅샷 (598 엔트리) |
| `bridge-01-r1/preservation-before.json` | 230,542 | `21cb399bf8ef8d7f75c9108f51204ebec789abee3d6cc615df54ffc82b50dbfa` | 보존 대상 R1 작업 전 SHA-256 스냅샷 (598 엔트리) |
| `bridge-01-r1/preservation-comparison.json` | 5,725 | `42230dc762cdb8d47f1986ae5b1d5b15f808c4838aecf1088d5be3156ae45abb` | 보존 전후 대조 결과 (598 엔트리 changed/missing/added 0/0/0, all_identical=true) |
| `bridge-01-r1/reproduce_prefix_counterexamples.py` | 22,246 | `e516f08a8d8730019e2ddf8f6166d896a68fcf6750766b79ffc2308d41678143` | 교정 전 반례 재현 스크립트 (원본 bridge-01 읽기 전용 import) |
| `bridge-01-r1/requirements-trace.json` | 17,197 | `0eaf496834cd1c121bf5b06f0ecc9b44fdadb8aa49c56faf870775af4f49216b` | 요구사항↔시험 추적표 (요구 키 49개·시험 102건, REB-E·REB1-N01~08 포함) |
| `bridge-01-r1/run_bridge_r1_tests.py` | 154,002 | `4e1dfc49f993289f2054ff8bbe5656d0235b2606c994d5ab43b8946b219e99e2` | 102 시험 실행기 (레거시 66 + RE/RB/RC/RF/RI 36, 표준 라이브러리만) |
| `bridge-01-r1/test-log.txt` | 10,849 | `84793de937f706e7f997943d84f087f381c70079feb15e7d46d1097df76aed23` | 102 시험 로그 (PASS/FAIL, 00:21:11~00:21:16 KST) |
| `bridge-01-r1/test-results.json` | 53,644 | `46c3d61e8fb07fcea3be3483d1d7e789444290e3f198a56f3d3d073c2ca7ae7d` | 102/102 PASS · 0 FAIL 시험 결과 JSON (카운터 전부 0, synthetic_only=true) |
| `bridge-01-r1/trace-consistency-check.json` | 391 | `ed6da04462f2dede6261af6246382fd95810f98cb667fccc078e42fad602d18f` | 추적 정합성 검사 (계획 102=결과 102=추적 102, all_consistent=true) |

### 1.3 먼저 읽을 순서 (권장)

1. `bridge-01-r1/00-BRIDGE-01-R1-REPORT.md` — R1 종합 보고서 (`REB1-N01~08` 대응표·R1-A~H·교정 전 반례 8/8·102/102·합성 EX-08 파이프라인·보존 598·한계; 이 요청서 §5에 원문 그대로 수록)
2. `bridge-01-r1/01-prefix-counterexamples.json` · `bridge-01-r1/02-synthetic-pipeline-trial.json` — 교정 전 반례 재현 8/8(원본 bridge-01 20/20 해시 일치) · 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증
3. `bridge-01-r1/test-results.json` · `bridge-01-r1/test-log.txt` · `bridge-01-r1/requirements-trace.json` · `bridge-01-r1/trace-consistency-check.json` — 102/102 시험 결과·로그·추적표·정합성 검사
4. `bridge-01-r1/bridge_approval.py` — R1-A/B 승인 검증기(결정 분리·단계 증거 결합·명령 핀 확장)
5. `bridge-01-r1/bridge_ledger.py` — R1-C 영속 단일사용 원장(승인 원문 결합)
6. `bridge-01-r1/bridge_precheck_guard.py` — R1-D/N06 사전검사 완전성·입력 일관성
7. `bridge-01-r1/bridge_supervisor.py` · `bridge-01-r1/bridge_command_pins.py` — R1-E/N07 Supervisor 진입 계약·전체 명령 핀
8. `bridge-01-r1/bridge_pipeline.py` · `bridge-01-r1/bridge_test_child.py` · `bridge-01-r1/bridge_evidence.py` · `bridge-01-r1/bridge_boundary.py` — R1-G 합성 EX-08급 단일 흐름 파이프라인·합성 시험 자식·증거 처리·쓰기 경계
9. `bridge-01-r1/bridge_manifest_verify.py` · `bridge-01-r1/run_bridge_r1_tests.py` · `bridge-01-r1/reproduce_prefix_counterexamples.py` — R1-F/REB-E 매니페스트 검증·102 시험 실행기·교정 전 반례 재현기
10. `bridge-01-r1/preservation-before.json` · `bridge-01-r1/preservation-after.json` · `bridge-01-r1/preservation-comparison.json` · `bridge-01-r1/final-validation.json` · `bridge-01-r1/SHA256SUMS.txt` — 보존 전후 스냅샷·대조(598 엔트리)·최종 검증·원본 체크섬(27/27 OK)

> 참고: R1 이 수정하지 않은 원본 `IAAS-REAL-EXECUTION-BRIDGE-01`(21파일)은 공개 게시되어 있지 않습니다(직전 검토는 `iaas-real-execution-bridge-01-all21.txt` 첨부 번들로 제출). R1 폴더에는 R1 산출물 28파일만 있습니다. 직전 IAAS 게시물 `iaas-readiness-r4-pilot-010/`(커밋 `0558dd58ae411d3f6dd301b270a6093a8d479b4e`)과 그 이전 `iaas-*` 폴더는 무수정 보존입니다.

## 2. 재검토 체크리스트 (`IAAS-REAL-EXECUTION-BRIDGE-01-R1`)

아래 각 지적에 대해 **R1 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Handover v14.0 신규 결함 8건 해소 확인 (`REB1-N01`~`REB1-N08`)

| ID | 심각도 | v14.0 지적(요지) | R1 교정 위치 | 확인 포인트 (시험) |
|---|---|---|---|---|
| **REB1-N01** | Critical | 시험 전용(`test_only=true`, `production_ready=false`) 진본성 플러그인이 실제 허용 결정값 `ALLOW_REAL_DISPATCH`를 생성하고, B-01 제출 결과가 이를 PASS로 인정 | R1-A · `bridge_approval.py` | 결정값·종료코드 4분류(`ALLOW_REAL_DISPATCH` 0 / `SYNTHETIC_VALIDATION_PASS` 10 / `AWAITING_DISPATCH_REQUEST` 11 / `BLOCKED` 78). `production_ready` 정규화(`result AND plugin AND not test_only`). `test_only=True` 플러그인이 `production_ready=True`를 주장해도 무효화. `ALLOW_REAL_DISPATCH` 직전 하드 불변조건(`test_only is False and production_ready is True and evidence_sha256 유효 and dispatch_requested`) 위반 시 `invariant_violation`+`BLOCKED`. `SyntheticOnlyAuthenticityPlugin`은 합성 전용, `evidence_sha256`·`approval_sha256` 바인딩 대조. B-01 기대값 `SYNTHETIC_VALIDATION_PASS`(exit 10)·`real_dispatch_allowed=False` 교정. 시험 B-01, RB-01~03 |
| **REB1-N02** | High | dispatch 요청 여부·실제 단계 이력·실행/승인 ID 결합 부족. 전제 완료인데 dispatch 요청 없어도 `ALLOW_REAL_DISPATCH` 반환 | R1-B · `bridge_approval.py` (`check_phase_order`, `build_phase_state`) | `phase_state` 최상위·단계별 `execution_id`/`approval_record_id`/`approval_sha256` 결합 필수. PRE-A 28 / PRE-B 2 중복(`*_NO_DUPLICATE_ITEMS`)·상충(`*_NO_CONFLICTING_STATES`)·미등록(`*_ITEMS_COMPLETE`/`PRE_B_2_ITEMS_VERIFIED`)·자료형 오류 거부. PRE-A 증거 객체 → HK-D7 `pre_a_evidence_sha256` 및 승인 원문 핀 결합. 단계 시각 단조성(`PRE_A ≤ HK_D7 ≤ PRE_B ≤ DISPATCH`) + 해시 사슬 `stage_events` 저널(`STAGE_EVENT_CHAIN_VALID`, `STAGE_ORDER_EVIDENCE_PROVEN`). `dispatch.requested` 엄격 bool 필수, 미요청 시 `AWAITING_DISPATCH_REQUEST`(11). 시험 B-12·B-13, RB-04~06 |
| **REB1-N03** | High | 원장 등록 `approval_sha256`과 소비 시점 해시 대조 누락(다른 해시로 소비 성공) | R1-C · `bridge_ledger.py` (스키마 `bridge-1-r1`) | `binding_sha256 = sha256({approval_record_id, execution_id, approval_sha256, candidate_id})` 컬럼·등록(64hex 검증). `consume_approval()`이 **동일 BEGIN IMMEDIATE 트랜잭션 안에서** 등록 해시·바인딩과 소비 해시 대조, 불일치 시 전량 ROLLBACK(`APPROVAL_SHA256_MISMATCH_VS_EXECUTION_RECORD`), 소비 레코드·사건·상태 승격 없음. `acquire_dispatch(execution_id, owner_token, *, approval_record_id, approval_sha256)` 재검증(`DISPATCH_APPROVAL_ID_MISMATCH_VS_EXECUTION`/`DISPATCH_APPROVAL_SHA256_MISMATCH_VS_EXECUTION`/`DISPATCH_CONSUMPTION_CONTENT_BINDING_MISMATCH`/`DISPATCH_REQUIRES_CONSUMED_APPROVAL`). `record_event()` append-only, CLI `--dispatch-worker`, `verify_integrity()` 바인딩 검사. 기존 PK·UNIQUE·6프로세스 동시성·재시작·append-only·보호 루트 거부 유지. 시험 C-01~12, RC-01~06 |
| **REB1-N04** | High | `evaluate_precheck()`의 `C01(7)+C02(5)+C03(5)=17` 필수 ID 완전성·유일성·`protection_ready` 재계산 부재(C01 1개·C02 빈 items·표시값 `protection_ready=True`로 `dispatch_allowed=true`) | R1-D · `bridge_precheck_guard.py` (`evaluate_precheck`) | 기대 ID 정확 집합 `C01 7 + C02 5 + C03 5 = 17` — 누락(`missing_ids`)·중복(`duplicate_ids`)·추가(`unknown_ids`)·섹션 오배치(`wrong_section_ids`)·미등록 verdict(`invalid_verdict_items`)·`block_dispatch` 비bool·비객체 항목 거부. `NOT_APPLICABLE`은 명시 허용 조건부 ID(`C03-03`)만 인정(`C03-04`는 `basis="적용 조건 미성립"`·`l1_adopted=False`·PASS 근거 필수, 없으면 `NOT_APPLICABLE_WITHOUT_EXPLICIT_BASIS`), 필수 항목 NA는 `ILLEGAL_NOT_APPLICABLE`. `protection_ready`를 C02 상태축·환경·HK 결정 근거·해당 항목 verdict에서 직접 재계산(`recomputed_protection_ready`)해 표시값과 일치 강제(`PROTECTION_READY_FLAG_MISMATCHES_RECOMPUTATION`). `mandatory_complete` 17개 필수. 시험 F-01~07, RF-01~03·07·08 |
| **REB1-N05** | High | Supervisor `on_spawn` 게이트 선택적(GO·exit 0 가능), GO 이후 기록 실패 예외 무시(`NORMAL_EXIT_0`), 실제 진입 필수 통제 미완 | R1-E · `bridge_supervisor.py` (`gate_contract`, `validate_gate_contract`, `run_child`) | `gate_contract`(REAL/SYNTHETIC) 제공 시 fork 전 강제: `on_spawn` 필수(`BLOCKED_GATE_CONTRACT_REQUIRES_ON_SPAWN`)·정확 bool True만 진행, 승인 보고 결정 검증(REAL `ALLOW_REAL_DISPATCH`&0 / SYNTHETIC `SYNTHETIC_VALIDATION_PASS`, `ALLOW_REAL_DISPATCH` 금지), 사전검사(`dispatch_allowed`·`protection_ready`·재계산 일치·17개 완수) 재검증, 단계 순서·증거 결합·`dispatch_requested` 재검증, 원장 `DISPATCH_MARKED`·`dispatch_token==owner_token`·승인 ID/해시·소비 레코드 일치, 승인 후보 명령 핀 일치, fork 전 `PRE_GO_GATES_VERIFIED` 원장 사건(실패 시 `BLOCKED_PRE_GO_EVENT_RECORD_FAILED`, spawn 0). GO 이전 중단 `PRE_GO_ABORTED` 기록. GO 전송 후 기록 실패(`on_gate_sent` 예외·False) → `execution_uncertain=True`·`auto_rerun_allowed=False`·`EXECUTION_UNCERTAIN`. `bridge_pipeline.run_real_execution_request()`는 `REAL_EXECUTION_LAYER_READY=False`로 영구 차단(`REAL_EXECUTION_LAYER_NOT_READY`). 시험 D-01~14, RI-01·03·04·05·06 |
| **REB1-N06** | Medium | `is_symlink_observed=None`인데 C01-01 PASS, `remaining_count=0`+잔존 경로 존재인데 PASS, `UNSUPPORTED_MEASURED+ENFORCEMENT_CONFIRMED` 모순인데 `protection_ready=true` | R1-D · `bridge_precheck_guard.py` | ① `c01_01_from_observation`: `is_symlink_observed=None`→`UNCONFIRMED`, `True`→`STOP`, `False`+부재 확인→진행, `symlink_components=None`(미관측)→`UNCONFIRMED` vs `[]`→통과 구분, 비bool/비list PASS 불가, `c01_01_output_slot_absent` 동시 확인. ② `c01_06_cleanup`: `remaining_count` 엄격 int(bool·str·float 거부)·음수 거부, `remaining_paths` 문자열 리스트 필수·수/목록 불일치 FAIL·`count=0`인데 목록 비어 있지 않으면 FAIL·목록 None→UNCONFIRMED. ③ `c02_l3_state`: `UNSUPPORTED_MEASURED + ENFORCEMENT_CONFIRMED`·`UNCONFIRMED + ENFORCEMENT_CONFIRMED` 모순 차단(`axis_contradiction`), 측정 환경 ID 필수·기대 환경 일치(`environment_binding_ok`), `ALTERNATIVE_RISK_ACCEPTED`는 HK 결정 원본(`risk_acceptance_decision_record_id`+64hex `risk_acceptance_decision_sha256`) 확보 시에만 성립. 시험 RF-04~06, F-01~06 |
| **REB1-N07** | Medium | `_validate_command`이 첫 5개 인수만 검사해 추가 인수(`--unauthorised-extra x`)도 `ok=true`, 환경·자원 핀 결합 부재 | R1-E · `bridge_command_pins.py`(신규), `bridge_supervisor.py`, `bridge_approval.py` 확장 필드 `authorized_command_pins` | 후보 핀 구성: Python 실제 경로·정확 버전·`-I -B -S`, 스크립트 경로·sha256·바이트, **전체 argv 정확 일치**, 결과 슬롯, 작업 디렉터리, 허용 환경 변수 최소집합(정확 dict 일치), 자원 상한(cpu/memory/timeout/stdout/stderr/write policy cap), `pin_digest` → 승인 `authorized_command_pins[candidate_id]`·요청 `command_pin_sha256` 결합(`CANDIDATE_COMMAND_PIN_MATCH`). `run_child(..., approved_command_pin=...)`가 관측 런타임 전부 대조, 하나라도 다르면 `BLOCKED_COMMAND_PIN_MISMATCH`. v1.1 코어 스키마는 `ex01.validate_schema_subset`로 검증. 시험 RI-07(정확 일치 + 변조 6종·승인 핀 변조·Supervisor 변조 핀 차단), RI-02 |
| **REB1-N08** | Medium | `requirements-trace.json`에 `REB-E` 없음, A-01 핵심 핀 4건 vs 보고 5건 불일치 | R1-F · `bridge_manifest_verify.py`(신규), `run_bridge_r1_tests.py`, `requirements-trace.json` | `REB-E` 전용 시험군 **RE-01~RE-06**: 4집합 실측(526 / 24,682,815B, 50 / 6,184,283B, 64 / 3,138,325B, 20 planned)+산술 정정+디스크 640개 항목 전수 대조(불일치 0·누락 0), 필수 필드·집합 내 중복·역할 충돌 검출, 실행 입력 50·검증 입력 64 누락/핀 변경 검출, CB-FINAL 핵심 핀 **5종 직접 검증**(ex01·common·ex04·ex06 + `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md`), 기대 시험 ID·결과·추적표 완전성, 이식 분류·PRE-A 387(21,272,165B) 재측정 의무 유지. A-01 `t_A01_pins`가 5개 핀 직접 해싱·대조(`core_pin_count_directly_verified=5`), 기존 레거시 66개 시험 식별자 전원 유지. 시험 RE-01~06, RI-08~10, A-01 |

### 2.2 R1-A~R1-H 트랙 대응

| 트랙 | 범위 | 구현/교정 파일 | 종료 조건 충족 근거 |
|---|---|---|---|
| R1-A | 합성/실제 승인 판정 분리 | `bridge_approval.py` | 결정값 4분류·종료코드 분리, 하드 불변조건, RB-01~03·B-01 |
| R1-B | PRE-A/HK-D7/PRE-B 단계 증거 결합 | `bridge_approval.py` | 단계별 실행ID·승인원문·증거 사슬·타임스탬프·해시 사슬 저널, RB-04~06·B-12/13 |
| R1-C | 원장 승인 원문 결합 | `bridge_ledger.py` | 동일 트랜잭션 해시 대조·롤백·dispatch 재검증·6프로세스 경쟁, RC-01~06·C-01~12 |
| R1-D | C01~03 전체 검사 완전성 | `bridge_precheck_guard.py` | 17개 정확 집합·유일성·verdict/자료형·protection_ready 재계산, RF-01~08·F-01~07 |
| R1-E | Supervisor 및 명령 전체 핀 | `bridge_supervisor.py`, `bridge_command_pins.py` | gate_contract 필수화·GO 후 불확실 보존·전체 핀 결합, RI-01~05·RI-07·D-01~14 |
| R1-F | 실행 입력·검증 매니페스트 | `bridge_manifest_verify.py` | 4집합 무결성·이식 분류, RE-01~06·RI-08 |
| R1-G | 합성 통합 EX-08급 연결 | `bridge_pipeline.py` | 단일 흐름 완주 RI-02 + 시험 산출물 `02-synthetic-pipeline-trial.json` |
| R1-H | 교정 전후 반례·전체 회귀·보존 | `reproduce_prefix_counterexamples.py`, `capture_r1_preservation_snapshot.py`, `compare_r1_preservation.py` | 반례 8/8, 102/102, 보존 598 동일, RI-10·Z-01 |

### 2.3 교정 전(pre-fix) 반례 재현 확인 (`01-prefix-counterexamples.json`)

원본 `IAAS-REAL-EXECUTION-BRIDGE-01`(21파일, `SHA256SUMS.txt` 20/20 일치·읽기 전용 import, 1바이트도 변경 없음)에서 8건 전부 재현(`counterexample_count=8`, `defect_reproduced_count=8`, `all_defects_reproduced=true`, `prefix_temp_root_residue=0`):

| ID | 심각도 | 관측값(교정 전 원본) |
|---|---|---|
| REB1-N01 | Critical | B-01 합성 경로: `decision=ALLOW_REAL_DISPATCH`, `exit_code=0`, `test_only=true`, `production_ready=false`, `blocking_reasons=[]` |
| REB1-N02 | High | 전제 완료·`dispatch.requested=false`인데 `ALLOW_REAL_DISPATCH`; 실행 ID·승인 결합 없는 최소 `phase_state`도 통과 |
| REB1-N03 | High | 원장 등록 해시 `a×64`, 소비 입력 `b×64`로 `consume_approval`이 `consumed=true` 반환·소비 레코드에 다른 해시 기록 |
| REB1-N04 | High | C01 1개 + C02 빈 items·`protection_ready=True` 표시값으로 `evaluate_precheck`가 `dispatch_allowed=true` |
| REB1-N05 | High | `on_spawn` 미제공 시 spawn·GO·exit 0; `on_gate_sent` 예외 발생 시 삼키고 exit 0·불확실 필드 없음 |
| REB1-N06 | Medium | `is_symlink_observed=None`인데 C01-01 `PASS`; `remaining_count=0`+잔존 경로 존재인데 `PASS`; `UNSUPPORTED_MEASURED+ENFORCEMENT_CONFIRMED`인데 `protection_ready=true` |
| REB1-N07 | Medium | 승인 핀에 없는 추가 인수(`--unauthorised-extra x`)를 붙여도 `_validate_command` `ok=true` |
| REB1-N08 | Medium | `requirements-trace.json`에 `REB-E` 없음, A-01 핀 4건·결과 checks 4건 |

교정 후 동일 입력은 `test-results.json`의 B-01·RB-01~06·RC-01~06·RF-01~08·RI-01~02·RI-07에서 전부 차단/합성 통과로 뒤집힘을 확인해 주세요.

### 2.4 합성 전용 EX-08급 통합 파이프라인 확인 (`bridge_pipeline.py`, RI-01~10)

단일 흐름: 합성 요청 → 승인 계약 검증(`SyntheticOnlyAuthenticityPlugin` → `SYNTHETIC_VALIDATION_PASS`) → 단계 증거 결합 → 사전검사 17개 → 합성 원장(`REQUESTED→VALIDATED→AUTHORIZED`→승인 소비→dispatch 소유권) → Supervisor gate(`PRE_GO_GATES_VERIFIED`→`on_spawn`→GO→`mark_running`/`GO_SENT`) → 승인된 합성 자식(`BOUNDED_FILE_WRITE` 결과 슬롯) → 결과 캡처 → 증거 조립(`SYNTHETIC_TEST_COLLECTOR`) → 봉인·독립 비교 → `VERIFIED` → `COMPLETED`.

- **RI-02 정상 완주**: `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, 사건 `[APPROVAL_CONSUMED, DISPATCH_OWNERSHIP_ACQUIRED, PRE_GO_GATES_VERIFIED, SPAWN_GATE_CONFIRMED, CHILD_SPAWNED, GO_SENT, RESULT_CAPTURED, EVIDENCE_RECORDED, EVIDENCE_SEALED, EXECUTION_COMPLETED]`, 증거 `final_trust_verdict=PASS`, 독립 비교 `all_match=true`, `decision=SYNTHETIC_VALIDATION_PASS`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`.
- **RI-01 실제 모드**: 기본 미연결 플러그인 `CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED`; production-profile 픽스처가 `ALLOW_REAL_DISPATCH`를 받아도 `REAL_EXECUTION_LAYER_NOT_READY`로 `execution_started=false`·`child_spawned=false`·`execution_count=0`·샌드박스 미생성; test-only 플러그인도 실행 0.
- **RI-03 원장 전이 실패**: `DISPATCH_TRANSITION_FAILED` → `[REQUESTED, VALIDATED, AUTHORIZED]`, spawn 0, beacon 0.
- **RI-04 GO 이전 중단**: `BLOCKED_ON_SPAWN_REJECTED`, `PRE_GO_GATES_VERIFIED`·`PRE_GO_ABORTED` 기록, 상태 `DISPATCH_MARKED`, `GO_SENT` 없음, beacon 0.
- **RI-05 GO 이후 기록 실패**: `execution_uncertain=true`, `auto_rerun_allowed=false`, `uncertainty_recorded=true`, 상태 `EXECUTION_UNCERTAIN`, `recover→REFUSE_AUTO_RERUN_UNCERTAIN`, `auto_resume_allowed=false` (child beacon 1).
- **RI-06 출처 분리**: 합성 파이프라인은 `REAL_EXECUTION_COLLECTOR` 거부; 실제 맥락 없는 `REAL_EXECUTION_COLLECTOR` 증거는 `REAL_COLLECTOR_WITHOUT_REAL_EXECUTION_CONTEXT`로 무효; 합성 증거는 `synthetic_test_only=true`·`real_execution_claimed=false`로만 PASS.
- **RI-07 명령 핀**: 전체 argv·Python·작업경로·환경·자원/쓰기 상한 정확 일치 PASS, 변조 6종·승인 핀 변조·Supervisor 변조 핀 전부 차단.
- **RI-08~10**: 매니페스트 디스크 640항목 불일치 0·누락 0, 계획 산출 20개 미생성 유지; 등록·결과·추적 집합 일치; CB-FINAL·R4·bridge-01 originals 보존 확인.
- 독립 1회 시험 산출물 `02-synthetic-pipeline-trial.json`에 파이프라인 요약·합성 증거·봉인 영수증을 기록(샌드박스 `/workspace/.tmp/iaas_bridge_01_r1_trial/`은 종료 후 삭제).

### 2.5 핵심 검토 항목 10가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **10개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `approval_decision_separation_review` | R1-A · `REB1-N01` | `bridge_approval.py` 결정값 4분류·종료코드(0/10/11/78), `production_ready` 정규화(AND·test_only 무효화), `ALLOW_REAL_DISPATCH` 하드 불변조건·`evidence_sha256`·`approval_sha256` 바인딩, `SyntheticOnlyAuthenticityPlugin` 합성 전용, B-01·RB-01~03 |
| `phase_evidence_binding_review` | R1-B · `REB1-N02` | `phase_state` 최상위·단계별 실행ID·승인ID·승인해시 결합, PRE-A 28/PRE-B 2 정확 집합·중복·상충·미등록·자료형 거부, PRE-A 증거→HK-D7 `pre_a_evidence_sha256` 결합, 시각 단조성·`stage_events` 해시 사슬, `dispatch.requested` 엄격 bool·`AWAITING_DISPATCH_REQUEST`(11), B-12·B-13·RB-04~06 |
| `ledger_approval_binding_review` | R1-C · `REB1-N03` | `binding_sha256` 등록·검증, `consume_approval` 동일 트랜잭션 해시 대조·불일치 전량 ROLLBACK(`APPROVAL_SHA256_MISMATCH_VS_EXECUTION_RECORD`), `acquire_dispatch` 승인 인자 재검증, `record_event` append-only, `verify_integrity`, 6프로세스 경쟁 승자 1·소비 1행·dispatch 토큰 1, RC-01~06·C-01~12 |
| `precheck_completeness_review` | R1-D · `REB1-N04` | `evaluate_precheck` 기대 ID `C01 7+C02 5+C03 5=17` 정확 집합·누락/중복/추가/오배치/미등록 verdict/자료형 거부, 조건부 NA 명시 근거(`C03-03`↔`C03-04`), 필수 NA `ILLEGAL_NOT_APPLICABLE`, `protection_ready` 재계산 일치 강제, `mandatory_complete`, RF-01~03·07·08·F-01~07 |
| `precheck_input_consistency_review` | R1-D · `REB1-N06` | C01-01 심링크 관측 3값(None→UNCONFIRMED/True→STOP/False→진행)·`symlink_components` None vs `[]` 구분, C01-06 `remaining_count` 엄격 int·목록 필수·수/목록 일치·0인데 목록 있으면 FAIL, C02 상태축 모순(`axis_contradiction`)·측정 환경 결합·`ALTERNATIVE_RISK_ACCEPTED` HK 결정 원본 요건, RF-04~06·F-01~06 |
| `supervisor_gate_contract_review` | R1-E · `REB1-N05` | `gate_contract`·`validate_gate_contract`, `on_spawn` 필수·정확 bool True, 승인 보고 결정·사전검사·단계·원장 `DISPATCH_MARKED`·`dispatch_token==owner_token`·명령 핀 재검증, fork 전 `PRE_GO_GATES_VERIFIED`·`PRE_GO_ABORTED`, GO 후 기록 실패 `EXECUTION_UNCERTAIN`·`auto_rerun_allowed=False`, `run_real_execution_request()` `REAL_EXECUTION_LAYER_READY=False` 영구 차단, D-01~14·RI-01·03·04·05·06 |
| `command_pin_review` | R1-E · `REB1-N07` | `bridge_command_pins.py` 후보별 전체 argv·Python 경로/버전·`-I -B -S`·스크립트 경로/sha256/바이트·결과 슬롯·작업 디렉터리·환경 최소집합·자원/쓰기 상한·`pin_digest`, `authorized_command_pins` 결합(`CANDIDATE_COMMAND_PIN_MATCH`), `run_child(approved_command_pin=...)` 정확 대조·불일치 `BLOCKED_COMMAND_PIN_MISMATCH`, `ex01.validate_schema_subset` 호환, RI-07·RI-02 |
| `manifest_and_trace_review` | R1-F · `REB1-N08` | `bridge_manifest_verify.py` RE-01~06(4집합 실측 526/50/64/20·디스크 640항목 대조·중복/역할 충돌·누락/핀 변경·이식 분류), A-01 핵심 핀 5종 직접 검증(`core_pin_count_directly_verified=5`), `requirements-trace.json` `REB-E`·`REB1-N01~08` 키 존재, 계획 102=결과 102=추적 102, 레거시 66 식별자 유지 |
| `synthetic_pipeline_review` | R1-G · `RI-01~10` | `bridge_pipeline.py` 단일 흐름·fault 주입(RI-01~06), 결과 슬롯 `BOUNDED_FILE_WRITE` 합성 자식, 증거 봉인·독립 비교(`all_match=true`, `final_trust_verdict=PASS`), `02-synthetic-pipeline-trial.json` 1회 시험 산출물, `synthetic_only=true`·`real_execution=false`·`approval_issued=false`, 실제 진입 영구 차단 |
| `preservation_and_boundaries_review` | R1-H · 보존·경계 | `preservation-comparison.json` 598엔트리(관리상 526 + 역사 51 + 원본 bridge-01 21) `changed/missing/added=0/0/0`, `preservation-before/after.json`, `final-validation.json` `all_valid=true`, bridge-01 `SHA256SUMS` 20/20 OK, `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 추가 비용 `$0` |

### 2.6 시험 매트릭스 확인 포인트 (102/102)

- `test-results.json`: **총 102 / PASS 102 / FAIL 0**, `all_pass=true`, `legacy_66_ids_preserved=true`, `registered_ids_match_plan=true`, 실행 시각 `2026-12-30T00:21:11~00:21:16+09:00`.
- 레거시 66개 식별자 유지: `A-01~06` 6건 · `B-01~13` 13건 · `C-01~12` 12건 · `D-01~14` 14건 · `F-01~07` 7건 · `G-01~08` 8건 · `R-01~05` 5건 · `Z-01` 1건.
- 신규 36개: RE-01~06(6) · RB-01~06(6) · RC-01~06(6) · RF-01~08(8) · RI-01~10(10).
- 시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`.
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `expected_total=102`, `results_total=102`, `legacy_66_ids_present=true`, `required_requirement_keys_present=true`, `missing_requirement_keys=[]`, `result_failed_ids=[]`, `all_consistent=true`.
- `requirements-trace.json`: 요구 키 49개(`REB-A~H`·`C1-RV-N02/N04`·`REB1-N01~08`·`RB-01~06`·`RC-01~06`·`RF-01~08`·`RI-01~10`), 시험 102건 전원 매핑.
- `test-log.txt`: 시험별 PASS/FAIL 로그(10,849B).

### 2.7 경계·미확인·정직 표기 확인

- `approval_issued: false` / `REAL_EXECUTION_LAYER=NOT_READY` / `PRE_A=NOT_RUN` / `EXECUTION=BLOCKED` — 어떤 R1 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- 실제 제품 `663건` = **`NOT_RUN`(0회)**, `ELR1-F07-G1~G5`·`TR-GATE-01~05` = `UNCONFIRMED`(0/5) 상태가 유지되는지 확인해 주세요.
- 운영용 HK 승인 채널 진본성 검증 수단 미연결(`UnconnectedAuthenticityPlugin` 기본 fail-closed; `production_ready=True` 검증자는 시험용 구조 픽스처뿐) — `approval_issued=false`가 유지되는지 확인해 주세요.
- `d03_isolated: true`, `d03_mixed: false`, `/workspace/dart` 무변경, 실제 제품 실행 0, 외부 발송·AI 호출 0건, 추가 비용 `$0`.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R1 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위(R1-A~R1-H)**: R1-A 합성/실제 승인 판정 분리(`REB1-N01`) / R1-B 단계 증거 결합(`REB1-N02`) / R1-C 원장 승인 원문 결합(`REB1-N03`) / R1-D 사전검사 17개 완전성·N06 입력 일관성(`REB1-N04`·`N06`) / R1-E Supervisor 진입 계약·전체 명령 핀(`REB1-N05`·`N07`) / R1-F 매니페스트 검증·추적 정합화(`REB1-N08`) / R1-G 합성 EX-08급 통합 파이프라인 / R1-H 교정 전 반례·전체 회귀·보존.
- **교정 전 반례 재현**: **8/8 재현** (`01-prefix-counterexamples.json`, 8,018B, sha256 `618511fb76075da960e3f984af073c0aac67b7b29f1b16dc5bf149b1d7b79e42`; 원본 bridge-01 `SHA256SUMS.txt` 20/20 일치·무변경, `prefix_temp_root_residue=0`).
- **교정 후 전체 시험**: **102/102 PASS · 0 FAIL** (`test-results.json`, 53,644B, sha256 `46c3d61e8fb07fcea3be3483d1d7e789444290e3f198a56f3d3d073c2ca7ae7d`; `test-log.txt`, 10,849B, sha256 `84793de937f706e7f997943d84f087f381c70079feb15e7d46d1097df76aed23`), 시험 카운터 전부 0, `synthetic_only=true`.
- **요구 추적**: `requirements-trace.json`(17,197B, sha256 `0eaf496834cd1c121bf5b06f0ecc9b44fdadb8aa49c56faf870775af4f49216b`) 요구 키 49개, 시험 102건 전원 `all_pass=true`; `trace-consistency-check.json`(391B, sha256 `ed6da04462f2dede6261af6246382fd95810f98cb667fccc078e42fad602d18f`) `all_consistent=true`(계획 102 = 결과 102 = 추적 102, 레거시 66 전원, `REB-E`·`REB1-N01~08`·`RB/RC/RF/RI` 요구 키 전원).
- **합성 통합 파이프라인 1회 시험**: `02-synthetic-pipeline-trial.json`(25,579B, sha256 `56962b60553ad6a4a8d6ab05c9db195c1c255f491cb6bd86216469f913582d8b`) — `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `execution_id=EXEC-SYNTH-TRIAL-R1`, `decision=SYNTHETIC_VALIDATION_PASS`, `completed=true`, `final_state=COMPLETED`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, 증거 `final_trust_verdict=PASS`, 독립 비교 `all_match=true`, `sealed_receipt`(증거 sha256 `6c56ad31ab1966810a225939d7bb86375e61191454fab98b1fe0719f91f16a6a`, 결과 sha256 `ee223c71987ee11e1b3d5e8a4470fbaf4e3c06ef6e1fb7e00670890a446d6619`), 샌드박스 종료 후 삭제.
- **보존 검증**: `preservation-comparison.json`(5,725B, sha256 `42230dc762cdb8d47f1986ae5b1d5b15f808c4838aecf1088d5be3156ae45abb`) — 관리상 보존 **526**(24,682,815B) + 역사 **51**(2,183,274B) + 원본 bridge-01 **21**(1,090,538B) = **598엔트리**, `total_changed=0`·`total_missing=0`·`total_added=0`·`all_identical=true`; `preservation-before.json` sha256 `21cb399bf8ef8d7f75c9108f51204ebec789abee3d6cc615df54ffc82b50dbfa`, `preservation-after.json` sha256 `cee532a7143c82e2ccae478e143a46d82368e85770a415416e89a6ae2c1cafdb`; 원본 bridge-01 `SHA256SUMS.txt` 20/20 OK·파일 수 21 유지.
- **최종 검증**: `final-validation.json`(5,911B, sha256 `0075459bb3555feb75aa4a626fb77dd4f880e0a2d9e7f85e825ae889151370fb`) — `all_valid=true`, `issues=[]`, 전 파일 UTF-8 텍스트, 임시 잔존 0, 시험 102/102, 원본 20/20.
- **원본 체크섬**: `bridge-01-r1/SHA256SUMS.txt`(2,446B, sha256 `c54e25cca5d3e850d209484dc0706f2745f3e9c37515165787b2f38224b15bf7`) 27항목 `sha256sum -c` **27/27 OK**, 자기 제외 비순환.
- **경계**: `d03_isolated=true`, `d03_mixed=false`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건(및 일부) 실행 0회**: R1의 모든 시험은 **합성 검증 + 정적 검증**이며 실제 제품 경로·실 사용자 데이터·실 도메인에 접촉하지 않았습니다.
- **실제 실행 경로 영구 차단**: `run_real_execution_request()`는 `REAL_EXECUTION_LAYER_READY=False`로 `REAL_EXECUTION_LAYER_NOT_READY` 차단합니다. 운영용 HK 승인 채널 진본성 검증 수단은 아직 HK가 연결하지 않았습니다.
- **운영용 검증 수단 미연결**: 기본 `UnconnectedAuthenticityPlugin`은 fail-closed이며, `production_ready=True` 검증자는 시험용 구조 픽스처뿐입니다.
- **실제 경로 승인 미완(`PENDING_HK`)**: EXEC-PRE-R1 제안 경로와 브릿지 승인 슬롯 루트는 승인 전이며 아무것도 생성되지 않았습니다. 이식 분류(`transplant_policy`): 실행 입력 50 반입 / 검증 입력 64 원위치 실측 / 보존 526 보존+재측정(PRE-A 387 의무 유지) / 산출 20 실행 시 생성. 114파일을 최종 이식 단위로 자동 확정하지 않습니다.
- **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한**: HK가 승인 리소스 한도에서 확정해야 하며 현재는 합성 시험 값(64KiB)만 사용했습니다.
- **교정 전 반례 8건과 102개 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아닙니다.
- **보존 검증 범위**: 526 관리상 보존 + 51 역사(READINESS R4 39·EXEC-PRE R1 9·C1 3) + 원본 bridge-01 21 = 598엔트리 전 파일별 SHA-256 전후 대조입니다.
- **원본 bridge-01 21파일 참조**: 원본 `IAAS-REAL-EXECUTION-BRIDGE-01` 21파일은 직전 검토 시 `iaas-real-execution-bridge-01-all21.txt` 첨부 번들로 제출되었고, `rhk103/DART-`에 공개 게시되어 있지 않습니다. R1 폴더에는 R1 산출물 28파일만 있습니다. 원본이 필요하면 `additional_material_requests`로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL로 읽지 못하면 HK가 게시본 31파일 전체를 담은 **단일 원문 번들**(`all31.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `d03_mixed: false`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`bridge-01-r1/00-BRIDGE-01-R1-REPORT.md` 바이트 그대로)

# IAAS-REAL-EXECUTION-BRIDGE-01-R1 보고서 — REB1-N01~08 전수 교정 및 합성 전용 EX-08급 통합 파이프라인

| 구분 | 내용 |
|---|---|
| 문서 성격 | 오프라인 교정·합성 검증 보고서 — 실제 실행 승인·승인 레코드·환경 지정서가 **아니다** |
| 작업 단위 | `IAAS-REAL-EXECUTION-BRIDGE-01-R1` (HK 승인 `#178255` ①: R1-A~H 일괄 교정 + 합성 EX-08급 통합 파이프라인, 기존 원본 무변경, 실제 실행 0회) |
| 기준 시각 | 2026-12-30 00:21 KST (시험 실행 00:21:11~00:21:16 KST) |
| 검토 입력 | `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-V140/reply-raw.txt` (Astra Handover v14.0, 1,517행, 58,881B, FAIL) |
| 대상 원본 | `/workspace/downloads/iaas-real-execution-bridge-01/` 21파일 — **1바이트도 변경 없음**(`SHA256SUMS.txt` 20/20 OK, 전후 스냅샷 동일) |
| 신규 출력 | `/workspace/downloads/iaas-real-execution-bridge-01-r1/` (임시 작업 `/workspace/.tmp/iaas_bridge_01_r1/` — 시험 종료 후 삭제, 잔존 0) |
| 경계 | 실제 HK 승인 레코드 발급 **0** · 실제 제품 663건(및 일부) 실행 **0** · 실제 `PRE-A` 실측 **0** · `L3` 적용 **0** · 원본 `chmod` **0** · 네트워크/SSH/GitHub push/Actions/운영/D-03 접촉 **0** · 추가 비용 **$0** |
| 상태 유지 | `approval_issued=false` · `REAL_EXECUTION_LAYER=NOT_READY` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` |

---

## 0. 핵심 결과

| 항목 | 결과 |
|---|---|
| 교정 전 반례 재현(pre-fix) | **8/8 재현** (`01-prefix-counterexamples.json`) — 기존 bridge-01 원본을 읽기 전용 import |
| 교정 후 전체 시험 | **102/102 PASS / 0 FAIL** (`test-results.json`, `test-log.txt`) — 기존 66개 식별자 유지 + 신규 36개(RE-01~06, RB-01~06, RC-01~06, RF-01~08, RI-01~10) |
| 요구 추적 일치 | `trace-consistency-check.json` `all_consistent=true` (계획 102 = 결과 102 = 추적 102, 레거시 66 식별자 전원 존재, `REB-E`·`REB1-N01~08`·`RB/RC/RF/RI` 요구 키 전원 존재) |
| 보존 전후 대조 | **598 엔트리**(관리상 보존 526 + 역사 51 + 원본 bridge-01 21) `changed/missing/added = 0/0/0` (`preservation-comparison.json`) |
| 합성 통합 파이프라인 | RI-02 및 독립 1회 시험(`02-synthetic-pipeline-trial.json`) `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, 증거 `final_trust_verdict=PASS`, 독립 비교 `all_match=true` |
| 실제 실행 경로 | `run_real_execution_request()` 는 `REAL_EXECUTION_LAYER_READY=False` 로 **영구 BLOCKED** — 테스트용 production-profile 픽스처가 `ALLOW_REAL_DISPATCH` 를 받아도 실행 0 (RI-01) |

**한 줄 결론**: Astra Handover v14.0의 `REB1-N01`(Critical)·`N02~N05`(High)·`N06~N08`(Medium) 전부를 계약 수준에서 교정하고, 합성 전용 EX-08급 단일 흐름(승인 구조 검증 → 사전검사 → 합성 원장 소비 → dispatch 소유권 → Supervisor gate → 합성 자식 → 증거 수집 → 독립 대조 → 원장 종료)을 구현·검증했다. 실제 승인·실제 실행·PRE-A·L3는 0회이며 `approval_issued=false` / `EXECUTION=BLOCKED` 상태를 유지한다.

---

## 1. REB1-N01~08 대응표

### 1.1 REB1-N01 (Critical) — 합성/실제 승인 결정 완전 분리 (`R1-A`)

- **교정 위치**: `bridge_approval.py`
- **판정 체계(결정값·종료코드 완전 분리)**:

| 결정값 | 종료코드 | 조건 |
|---|---:|---|
| `ALLOW_REAL_DISPATCH` | 0 | non-`test_only` AND `production_ready=True`(결과 AND 플러그인 양쪽) AND 유효 `evidence_sha256`(64hex) AND 승인 원문 바인딩 일치 AND `dispatch.requested=true` AND 모든 검증 통과 |
| `SYNTHETIC_VALIDATION_PASS` | 10 | 모든 계약 검증 통과 + `test_only=True` 검증 수단 (실행 허용 아님) |
| `AWAITING_DISPATCH_REQUEST` | 11 | 모든 검증 통과 + 전제 완료 + `dispatch.requested=false` |
| `BLOCKED` | 78 | 검증 실패·미연결·비운영 검증 수단·근거 부재 |

- `production_ready` 정규화: `result.production_ready is True AND plugin.production_ready is True AND not test_only`. `test_only=True` 플러그인이 `production_ready=True`를 주장해도 정규화에서 `False`로 무효화.
- 최종 하드 불변조건: `ALLOW_REAL_DISPATCH` 직전 `test_only is False and production_ready is True and evidence_sha256 유효 and dispatch_requested` 재확인(위반 시 `invariant_violation` 기록 + `BLOCKED`).
- 연결된 플러그인인데 `production_ready=False`(test_only 아님)면 `AUTHENTICITY_VERIFIER_NOT_PRODUCTION_READY`로 **BLOCKED**. 운영 검증 수단에 `evidence_sha256` 없음/무효 → `AUTHENTICITY_EVIDENCE_REQUIRED_FOR_REAL_DISPATCH`로 **BLOCKED**. 응답에 `approval_sha256`가 있으면 승인 원문 해시와 대조(불일치 → `AUTHENTICITY_APPROVAL_SHA256_BINDING_MISMATCH`).
- `SyntheticOnlyAuthenticityPlugin`(test_only=True, production_ready=False)을 합성 파이프라인 전용으로 추가. 기본 플러그인 `UnconnectedAuthenticityPlugin`은 fail-closed 유지.
- **B-01 기대값 교정**: 기존 `ALLOW_REAL_DISPATCH` 기대 → `SYNTHETIC_VALIDATION_PASS`(exit 10)·`real_dispatch_allowed=False` 기대. 잘못된 기존 판정은 `01-prefix-counterexamples.json`의 `REB1-N01` 케이스로 교정 전 증거 보존.
- **시험**: B-01, RB-01(합성 정상 → 실제 허용값 생성 불가), RB-02(운영 준비 미확인 수단 불가), RB-03(근거 누락·미확인·바인딩 차단, production-profile 양성 경로는 `ALLOW_REAL_DISPATCH` 도달 가능 확인)

### 1.2 REB1-N02 (High) — dispatch 요청·단계 증거 결합 (`R1-B`)

- **교정 위치**: `bridge_approval.py` (`check_phase_order`, `build_phase_state`)
- `phase_state` 최상위·단계별 `execution_id`/`approval_record_id`/`approval_sha256` 결합 필수.
- PRE-A 28 / PRE-B 2: 중복 목록 항목(`PRE_A_NO_DUPLICATE_ITEMS`, `PRE_B_NO_DUPLICATE_ITEMS`), `satisfied`↔`items` 상충(`*_NO_CONFLICTING_STATES`), 미등록 ID(`*_ITEMS_COMPLETE`/`PRE_B_2_ITEMS_VERIFIED`), 자료형 오류 거부.
- PRE-A 증거 객체(`pre_a_evidence_sha256`·후보 집계·실행환경·보호 상태) → HK-D7 `pre_a_evidence_sha256` 및 승인 원문 핀 결합, PRE-B 동일 승인 ID/원문 핀 검증.
- 단계 시각 단조성(`PRE_A ≤ HK_D7 ≤ PRE_B ≤ DISPATCH`) + **해시 사슬 `stage_events` 저널**(stage·시각·실행ID·승인ID·승인해시·`prev_digest`→`digest`)로 순서 입증(`STAGE_EVENT_CHAIN_VALID`, `STAGE_ORDER_EVIDENCE_PROVEN`).
- `dispatch.requested`는 엄격 bool 필수. 전제 완료인데 요청 없음 → `AWAITING_DISPATCH_REQUEST`(11), 실행 허용/합성 통과와 구분.
- **시험**: B-12, B-13, RB-04(실행 ID·단계 증거 결합 불일치 차단), RB-05(요청 전 상태 구분), RB-06(중복·충돌·미등록 거부)

### 1.3 REB1-N03 (High) — 원장 승인 원문 결합 (`R1-C`)

- **교정 위치**: `bridge_ledger.py` (스키마 `bridge-1-r1`, 테이블에 `binding_sha256` 추가)
- `create_execution`이 `approval_sha256` + `binding_sha256 = sha256({approval_record_id, execution_id, approval_sha256, candidate_id})` 등록(64hex 형식 검증).
- `consume_approval()`: **동일 BEGIN IMMEDIATE 트랜잭션 안에서** 등록된 `execution.approval_sha256`·`binding_sha256`과 소비 해시 대조. 불일치 → 전량 ROLLBACK, 사유 `APPROVAL_SHA256_MISMATCH_VS_EXECUTION_RECORD`, 소비 레코드·사건·상태 승격 없음.
- `acquire_dispatch(execution_id, owner_token, *, approval_record_id, approval_sha256)` — 승인 ID·해시·소비 레코드(동일 ID/실행/해시/바인딩) 재검증 후 CAS. 불일치 사유 `DISPATCH_APPROVAL_ID_MISMATCH_VS_EXECUTION` / `DISPATCH_APPROVAL_SHA256_MISMATCH_VS_EXECUTION` / `DISPATCH_CONSUMPTION_CONTENT_BINDING_MISMATCH` / `DISPATCH_REQUIRES_CONSUMED_APPROVAL`.
- `record_event()` 추가(append-only trigger 적용), CLI `--dispatch-worker`(소비+dispatch 획득 원샷) 추가. `verify_integrity()`가 소비↔실행 해시·바인딩 불일치를 검출.
- 기존 PK·UNIQUE·BEGIN IMMEDIATE·6프로세스 동시성·재시작·append-only·보호 루트 거부 유지.
- **시험**: C-01~C-12, RC-01(내용 일치), RC-02(불일치 전량 롤백), RC-03(dispatch 재확인), RC-04(6프로세스 경쟁: 승자 1·소비 1행·dispatch 토큰 1), RC-05(중단·재시작 후 재사용 금지), RC-06(권한 미확인·기록 실패 시 후속 실행 금지)

### 1.4 REB1-N04 (High) — 사전검사 집계 완전성 (`R1-D`)

- **교정 위치**: `bridge_precheck_guard.py` (`evaluate_precheck`)
- 기대 ID 정확 집합 `C01 7 + C02 5 + C03 5 = 17` — 누락(`missing_ids`)·중복(`duplicate_ids`)·추가/미등록(`unknown_ids`)·섹션 오배치(`wrong_section_ids`)·미등록 verdict(`invalid_verdict_items`)·`block_dispatch` 비bool(`invalid_block_dispatch_items`)·비객체 항목(`structural_errors`) 전부 거부.
- `NOT_APPLICABLE` 은 명시 허용 조건부 ID(`C03-03`)만 인정하고, `C03-04`의 `basis="적용 조건 미성립"`·`l1_adopted=False`·PASS 근거가 없으면 `NOT_APPLICABLE_WITHOUT_EXPLICIT_BASIS`로 거부. 필수 항목의 `NOT_APPLICABLE`은 `ILLEGAL_NOT_APPLICABLE`.
- `protection_ready`는 전달 표시값을 신뢰하지 않고 **C02 상태축·환경·HK 결정 근거·해당 항목 verdict 에서 직접 재계산**(`recomputed_protection_ready`)하여 bool 타입과 일치를 강제(`PROTECTION_READY_FLAG_MISMATCHES_RECOMPUTATION`).
- 전체 17개 필수 항목 존재·유일·PASS·비차단 완수가 성공 필요조건(`mandatory_complete`).
- **시험**: F-01~F-07, RF-01~RF-03, RF-07, RF-08

### 1.5 REB1-N05 (High) — Supervisor 실제 진입 계약 (`R1-E`)

- **교정 위치**: `bridge_supervisor.py` (`gate_contract`, `validate_gate_contract`, `run_child` 개정)
- `gate_contract`(REAL/SYNTHETIC 모드) 제공 시 fork 전에 다음을 강제:
  - `on_spawn` 게이트 콜백 **필수**(없으면 `BLOCKED_GATE_CONTRACT_REQUIRES_ON_SPAWN`), 정확한 bool True만 진행.
  - 승인 보고 결정 검증(REAL: `ALLOW_REAL_DISPATCH` & exit 0; SYNTHETIC: `SYNTHETIC_VALIDATION_PASS`, `ALLOW_REAL_DISPATCH` 금지), 사전검사(`dispatch_allowed`·`protection_ready`·재계산 일치·17개 완수), 단계 순서·증거 결합·`dispatch_requested` 재검증.
  - 원장 상태 `DISPATCH_MARKED`·`dispatch_token == owner_token`·승인 ID/해시·소비 레코드 일치 검증.
  - 승인된 후보 명령 핀(N07) 일치 검증.
  - fork 전 `PRE_GO_GATES_VERIFIED` 원장 사건 기록(실패 시 `BLOCKED_PRE_GO_EVENT_RECORD_FAILED`, spawn 0).
- GO 이전 중단(on_spawn 거부·GO 쓰기 실패)은 `PRE_GO_ABORTED` 사건으로 원장에 기록.
- **GO 전송 후 기록 실패**: `on_gate_sent` 예외·False 응답을 삼키지 않고 `execution_uncertain=True`, `gate_event_record_ok=False`, 원장 `mark_uncertain()` 호출 → `EXECUTION_UNCERTAIN`, `auto_rerun_allowed=False`, `terminal_classification=EXECUTION_UNCERTAIN`.
- `bridge_pipeline.run_real_execution_request()`: `REAL_EXECUTION_LAYER_READY=False` — 어떤 승인 보고도 원장 생성·fork 없이 `REAL_EXECUTION_LAYER_NOT_READY`로 차단.
- **시험**: D-01~D-14, RI-01(실제 모드 검증 수단 부재 시 실행 0), RI-03(원장 전이 실패 → spawn 0), RI-04(GO 이전 중단 `PRE_GO_ABORTED` 기록), RI-05(GO 이후 기록 실패 → `EXECUTION_UNCERTAIN`·자동 재실행 금지), RI-06(수집기 출처 분리)

### 1.6 REB1-N06 (Medium) — 개별 사전검사 입력 일관성

- **교정 위치**: `bridge_precheck_guard.py`
- ① `c01_01_from_observation`: `is_symlink_observed=None`→`UNCONFIRMED`, `True`→`STOP`, `False`+부재 확인→진행. `symlink_components=None`(미관측)→`UNCONFIRMED` vs `[]`(빈 목록)→통과를 엄격 구분. 비bool/비list 입력은 PASS 불가. `c01_01_output_slot_absent`도 `exists_any_entry=False`·`is_symlink=False`·`inside_output_root=True`·`symlink_components=[]` 동시 확인.
- ② `c01_06_cleanup`: `remaining_count`는 **엄격 int**(bool·str·float 거부), 음수 거부, `remaining_paths` 문자열 리스트 필수, 수·목록 불일치 FAIL, `count=0`인데 목록 비어있지 않으면 FAIL, 목록 미관측 None→UNCONFIRMED.
- ③ `c02_l3_state`: `UNSUPPORTED_MEASURED + ENFORCEMENT_CONFIRMED` 및 `UNCONFIRMED + ENFORCEMENT_CONFIRMED` 모순 차단(`axis_contradiction`), 측정 환경 ID 필수·기대 환경 일치(`environment_binding_ok`), `ALTERNATIVE_RISK_ACCEPTED`는 HK 결정 원본(`risk_acceptance_decision_record_id`+64hex `risk_acceptance_decision_sha256`) 확보 시에만 성립.
- **시험**: RF-04(심링크 관측), RF-05(잔존 수·목록·자료형), RF-06(상태축 모순·환경·HK 결정 원본), F-01~F-06

### 1.7 REB1-N07 (Medium) — 후보별 전체 명령 핀 결합

- **교정 위치**: `bridge_command_pins.py`(신규), `bridge_supervisor.py`, `bridge_approval.py` 확장 필드 `authorized_command_pins`(v1.1 코어 스키마는 그대로 `ex01.validate_schema_subset` 로 검증)
- 후보 핀 구성: Python 실제 경로·정확 버전·`-I -B -S` 격리 플래그, 스크립트 경로·sha256·바이트, **전체 argv 정확 일치**, 결과 슬롯(승인 경계 내), 작업 디렉터리, 허용 환경 변수 최소집합(정확 dict 일치), 자원 상한(cpu/memory/timeout/stdout/stderr/write policy cap), 핀 정규 다이제스트(`pin_digest`) → 승인 `authorized_command_pins[candidate_id]` 와 요청 `command_pin_sha256` 결합(`CANDIDATE_COMMAND_PIN_MATCH`).
- `bridge_supervisor.run_child(..., approved_command_pin=...)` 는 관측 런타임(전체 argv·Python·스크립트·작업경로·환경·자원·쓰기 정책)과 핀을 전부 대조, 하나라도 다르면 `BLOCKED_COMMAND_PIN_MISMATCH`.
- **시험**: RI-07(정확 일치 + 여분 argv/Python 버전/작업경로/환경/상한/타임아웃 변조 거부 + 승인 핀 변조 차단 + Supervisor 변조 핀 거부), RI-02(파이프라인에서 핀 적용 실행)

### 1.8 REB1-N08 (Medium) — REB-E 직접 회귀시험 추적 및 A-01 핀 5건 정합화

- **교정 위치**: `bridge_manifest_verify.py`(신규), `run_bridge_r1_tests.py`, `requirements-trace.json`
- `REB-E` 전용 시험군 **RE-01~RE-06** 추가:
  - RE-01: 4집합 실측(526 / 24,682,815B, 50 / 6,184,283B, 64 / 3,138,325B, 20 planned) + 산술 정정 + 디스크 640개 항목 전수 대조(불일치 0·누락 0)
  - RE-02: 필수 필드·집합 내 중복·역할 충돌(출력 슬롯을 입력으로 오용, 동일 역할 중복 등) 검출
  - RE-03: 실행 입력 50·검증 입력 64 누락/핀 변경 검출
  - RE-04: CB-FINAL 핵심 핀 **5종 직접 검증**(ex01·common·ex04·ex06 + `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md`) 및 인벤토리 5건 일치
  - RE-05: 기대 시험 ID·결과·추적표 완전성
  - RE-06: 이식 분류(반입·원위치 실측·보존+재측정·실행 시 생성)와 PRE-A 387(21,272,165B) 재측정 의무 유지 확인
- **A-01 정합화**: `t_A01_pins`가 4개가 아닌 **5개 핵심 핀을 직접 해싱·대조**(결과 detail `core_pin_count_directly_verified=5`). 보고 문구도 5/5 직접 검증으로 정정.
- **기존 66개 시험 식별자 유지**: A-01~06, B-01~13, C-01~12, D-01~14, F-01~07, G-01~08, R-01~05, Z-01 전원 그대로(`legacy_66_ids_preserved=true`).

---

## 2. R1-A~H 트랙 대응

| 트랙 | 범위 | 구현/교정 파일 | 종료 조건 충족 근거 |
|---|---|---|---|
| R1-A | 합성/실제 승인 판정 분리 | `bridge_approval.py` | 결정값 4분류·종료코드 분리, 하드 불변조건, RB-01~03·B-01 |
| R1-B | PRE-A/HK-D7/PRE-B 단계 증거 결합 | `bridge_approval.py` | 단계별 실행ID·승인원문·증거 사슬·타임스탬프·해시 사슬 저널, RB-04~06·B-12/13 |
| R1-C | 원장 승인 원문 결합 | `bridge_ledger.py` | 동일 트랜잭션 해시 대조·롤백·dispatch 재검증·6프로세스 경쟁, RC-01~06·C-01~12 |
| R1-D | C01~03 전체 검사 완전성 | `bridge_precheck_guard.py` | 17개 정확 집합·유일성·verdict/자료형·protection_ready 재계산, RF-01~08·F-01~07 |
| R1-E | Supervisor 및 명령 전체 핀 | `bridge_supervisor.py`, `bridge_command_pins.py` | gate_contract 필수화·GO 후 불확실 보존·전체 핀 결합, RI-01~05·RI-07·D-01~14 |
| R1-F | 실행 입력·검증 매니페스트 | `bridge_manifest_verify.py` | 4집합 무결성·이식 분류, RE-01~06·RI-08 |
| R1-G | 합성 통합 EX-08급 연결 | `bridge_pipeline.py` | 단일 흐름 완주 RI-02 + 시험 산출물 `02-synthetic-pipeline-trial.json` |
| R1-H | 교정 전후 반례·전체 회귀·보존 | `reproduce_prefix_counterexamples.py`, `capture_r1_preservation_snapshot.py`, `compare_r1_preservation.py` | 반례 8/8, 102/102, 보존 598 동일, RI-10·Z-01 |

---

## 3. 교정 전(pre-fix) 반례 재현 — `01-prefix-counterexamples.json`

원본 `/workspace/downloads/iaas-real-execution-bridge-01/` (21파일, `SHA256SUMS` 20/20 일치 확인)을 읽기 전용으로 import해 8건 전부 재현:

| 지적 | 재현 관측값(교정 전 원본) |
|---|---|
| REB1-N01 Critical | B-01 합성 경로: `decision=ALLOW_REAL_DISPATCH`, `exit_code=0`, `test_only=true`, `production_ready=false`, `blocking=[]` |
| REB1-N02 High | 전제 완료·`dispatch.requested` 없음에도 `ALLOW_REAL_DISPATCH` 반환; 실행 ID·승인 결합 없는 최소 `phase_state` 도 통과 |
| REB1-N03 High | 원장 등록 해시 `a×64`, 소비 입력 `b×64` 로 `consume_approval` 이 `consumed=true` 반환·소비 레코드에 다른 해시 기록 |
| REB1-N04 High | C01 1개 + C02 빈 items·`protection_ready=True` 표시값으로 `evaluate_precheck` 가 `dispatch_allowed=true` |
| REB1-N05 High | `on_spawn` 미제공 시 spawn·GO·exit 0; `on_gate_sent` 예외 발생 시 삼키고 exit 0·불확실 필드 없음 |
| REB1-N06 Medium | `is_symlink_observed=None` 인데 C01-01 `PASS`; `remaining_count=0` + 잔존 경로 존재인데 `PASS`; `UNSUPPORTED_MEASURED+ENFORCEMENT_CONFIRMED` 인데 `protection_ready=true` |
| REB1-N07 Medium | 승인 핀에 없는 추가 인수(`--unauthorised-extra x`)를 붙여도 `_validate_command` `ok=true` |
| REB1-N08 Medium | `requirements-trace.json` 에 `REB-E` 없음, A-01 핀 4건·결과 checks 4건 |

교정 후 동일 입력은 `test-results.json`의 B-01·RB-01~06·RC-01~06·RF-01~08·RI-01~02·RI-07 에서 전부 차단/합성 통과로 뒤집힘을 확인했다.

---

## 4. 교정 후 전체 시험 결과 — 102/102 PASS

- 실행: `python3 -I -B -S run_bridge_r1_tests.py` (표준 라이브러리만, 네트워크 0, 샌드박스 `/workspace/.tmp/iaas_bridge_01_r1/` 만 사용 → Z-01 삭제·잔존 0)
- 기간: 2026-12-30 00:21:11 ~ 00:21:16 KST

| 시험군 | 수 | 결과 | 대표 근거 |
|---|---:|---|---|
| 레거시 A-01~06 | 6 | PASS | 핀 5종 직접 일치, ex01 보호 가드 생존, ex04/ex06 경계 |
| 레거시 B-01~13 | 13 | PASS | B-01 `SYNTHETIC_VALIDATION_PASS`(exit 10) 전환, 순서·핀·모의 승인 차단 |
| 레거시 C-01~12 | 12 | PASS | 단일사용·6프로세스·재시작·삭제 트리거·보호 루트 |
| 레거시 D-01~14 | 14 | PASS | 역할 분리 경계·자식 전용 RLIMIT_FSIZE·BOUNDED_FILE_WRITE·timeout |
| 레거시 F-01~07 | 7 | PASS | C01-01 AND 조건·C01-04 null=UNCONFIRMED·C01-06 잔존 0·C02 공식·C03 L1 |
| 레거시 G-01~08 | 8 | PASS | 영수증 대조·원시 증거·미관측 null·합성→실실행 승격 거부 |
| 레거시 R-01~05 | 5 | PASS | CB-FINAL ex01 가드·plan-only·동결 112·v1.0.0 30·보존 598 동일 |
| 레거시 Z-01 | 1 | PASS | 임시 루트 잔존 0 |
| REB-E 직접 RE-01~06 | 6 | PASS | 4집합 실측(디스크 640항목 불일치 0)·구조/중복/역할 충돌·누락/핀 변경·핀 5/5·추적 완전성·이식 분류 |
| 승인 R1 RB-01~06 | 6 | PASS | 합성 플러그인 실제 허용 불가·비운영 검증 수단 차단·근거/바인딩 차단·실행ID/단계 결합·`AWAITING_DISPATCH_REQUEST` 구분·중복/충돌/미등록 거부 |
| 원장 R1 RC-01~06 | 6 | PASS | 내용 일치·불일치 전량 롤백·dispatch 재확인·6프로세스 승자 1(`rcs [0,78,78,78,78,78]`, 소비 1행·dispatch 토큰 1)·재사용 금지·권한/기록 실패 시 후속 금지 |
| 사전검사 R1 RF-01~08 | 8 | PASS | 17개 정확 집합·누락/중복/추가/오배치·verdict/자료형·심링크·잔존 일치·상태축 모순·재계산 일치·조건부 비적용 근거 |
| 통합 R1 RI-01~10 | 10 | PASS | 아래 §5 |
| **합계** | **102** | **102 PASS / 0 FAIL** | |

시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`.

---

## 5. 합성 전용 EX-08급 통합 파이프라인 (`bridge_pipeline.py`)

단일 흐름 구현: 합성 요청 → 승인 계약 검증(`SyntheticOnlyAuthenticityPlugin` → `SYNTHETIC_VALIDATION_PASS`) → 단계 증거 결합 → 사전검사 17개 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→승인 소비→dispatch 소유권) → Supervisor gate(PRE_GO 사건 → on_spawn → GO → mark_running/GO_SENT) → 승인된 합성 자식(BOUNDED_FILE_WRITE 결과 슬롯) → 결과 캡처 → 증거 조립(SYNTHETIC_TEST_COLLECTOR) → 봉인·독립 비교 → VERIFIED → COMPLETED.

- **RI-02 정상 완주**: `ledger_states = [REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, 사건 `[APPROVAL_CONSUMED, DISPATCH_OWNERSHIP_ACQUIRED, PRE_GO_GATES_VERIFIED, SPAWN_GATE_CONFIRMED, CHILD_SPAWNED, GO_SENT, RESULT_CAPTURED, EVIDENCE_RECORDED, EVIDENCE_SEALED, EXECUTION_COMPLETED]`, 증거 `final_trust_verdict=PASS`, 독립 비교 `all_match=true`, `decision=SYNTHETIC_VALIDATION_PASS`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`.
- **RI-01 실제 모드**: 기본 미연결 플러그인 → `CHANNEL_AUTHENTICITY_PLUGIN_NOT_CONNECTED`; production-profile 픽스처가 `ALLOW_REAL_DISPATCH` 를 받아도 `REAL_EXECUTION_LAYER_NOT_READY` 로 `execution_started=false`·`child_spawned=false`·`execution_count=0`·샌드박스 미생성; test-only 플러그인도 실행 0.
- **RI-03 원장 전이 실패**: `DISPATCH_TRANSITION_FAILED` → `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED]`, spawn 0, beacon 0.
- **RI-04 GO 이전 중단**: `BLOCKED_ON_SPAWN_REJECTED`, 사건 `PRE_GO_GATES_VERIFIED`·`PRE_GO_ABORTED` 기록, 상태 `DISPATCH_MARKED`, `GO_SENT` 없음, beacon 0.
- **RI-05 GO 이후 기록 실패**: `execution_uncertain=true`, `auto_rerun_allowed=false`, `uncertainty_recorded=true`, 상태 `EXECUTION_UNCERTAIN`, `recover` → `REFUSE_AUTO_RERUN_UNCERTAIN`, `auto_resume_allowed=false` (child는 GO 후 beacon 1 — 실행 개시 가능성 보존).
- **RI-06 출처 분리**: 합성 파이프라인은 `REAL_EXECUTION_COLLECTOR` 거부; 실제 맥락 없는 `REAL_EXECUTION_COLLECTOR` 증거는 `REAL_COLLECTOR_WITHOUT_REAL_EXECUTION_CONTEXT` 로 무효; 합성 증거는 `synthetic_test_only=true`·`real_execution_claimed=false` 로만 PASS.
- **RI-07 명령 핀**: 전체 argv·Python·작업경로·환경·자원/쓰기 상한 정확 일치 시 PASS, 변조 6종·승인 핀 변조·Supervisor 변조 핀 전부 차단.
- **RI-08~10**: 매니페스트 디스크 640항목 불일치 0·누락 0, 계획 산출 20개 미생성 유지; 등록·결과·추적 집합 일치; CB-FINAL·R4·bridge-01 originals 보존 확인.
- 독립 1회 시험 산출물 `02-synthetic-pipeline-trial.json` 에 파이프라인 요약·합성 증거·봉인 영수증을 기록(샌드박스는 삭제).

---

## 6. 보존 검증

- `preservation-before.json` → `preservation-after.json` 전 파일 per-file SHA-256 대조(`preservation-comparison.json`):
  - 관리상 보존 **526** (361+26+19+36+41+43, 24,682,815B) 동일 (`managed_526_identical=true`)
  - 역사 **51** (R4 39·EXEC-PRE R1 9·C1 3) 동일 (`historical_51_identical=true`)
  - 원본 bridge-01 **21파일** (1,090,538B) 동일 (`bridge01_21_identical=true`)
  - 총 **598 엔트리**, `total_changed=0`, `total_missing=0`, `total_added=0`, `all_identical=true`
- bridge-01 `SHA256SUMS.txt` 20개 항목 `sha256sum -c` 전건 OK, 브리지 폴더 파일 수 21 유지.
- 모든 신규 쓰기는 `/workspace/downloads/iaas-real-execution-bridge-01-r1/` 및 임시 `/workspace/.tmp/iaas_bridge_01_r1/`(삭제)·trial 임시(삭제)에서만 발생.

---

## 7. 변경점 요약 (원본 bridge-01 대비, 원본은 무변경)

| 파일(R1) | 상태 | 주요 변경 |
|---|---|---|
| `bridge_approval.py` | 교정 | 결정값 4분류·종료코드(0/10/11/78)·하드 불변조건·`production_ready` 정규화·증거 요건·승인 원문 바인딩·`authorized_command_pins` 확장·`check_phase_order` 증거 결합/중복/충돌/해시 사슬 저널·`build_phase_state`·`SyntheticOnlyAuthenticityPlugin` |
| `bridge_ledger.py` | 교정 | 스키마 `bridge-1-r1`·`binding_sha256` 컬럼·`consume_approval` 해시 대조 롤백·`acquire_dispatch` 필수 승인 인자 재검증·`record_event`·`verify_integrity` 바인딩 검사·CLI `--dispatch-worker`·보호 루트에 r1 폴더 추가 |
| `bridge_supervisor.py` | 교정 | `gate_contract`/`validate_gate_contract`·`on_spawn` 필수·PRE_GO/PRE_GO_ABORTED 사건·GO 후 기록 실패 불확실 처리·`approved_command_pin` 통합 검증·결과 필드 확장 |
| `bridge_precheck_guard.py` | 교정 | 17개 기대 ID 완전성·유일성·섹션·verdict/자료형·`protection_ready` 재계산·조건부 NA 근거 강제·C01-01 심링크 독립조건·C01-06 int/목록 일치·C02 상태축 모순/환경/HK 결정 증거 |
| `bridge_boundary.py` | 소폭 | 보호 루트에 r1 산출/임시 폴더 추가 (그 외 동일) |
| `bridge_evidence.py` | 소폭 | 실제 수집기 출처에 실제 실행 맥락 강제(`REAL_COLLECTOR_WITHOUT_REAL_EXECUTION_CONTEXT`), 합성 출처 불일치 검사 |
| `bridge_test_child.py` | 확장 | `emit_result` 모드(합성 결과 파일 + 영수증) 추가, `--execution-id` |
| `bridge_command_pins.py` | 신규 | 후보별 전체 명령 핀 생성·구조 검증·런타임 정확 대조·정규 다이제스트 |
| `bridge_pipeline.py` | 신규 | 합성 EX-08급 단일 흐름 파이프라인·fault 주입·실제 진입 영구 차단 |
| `bridge_manifest_verify.py` | 신규 | 4집합 매니페스트 검증(디스크 대조 포함)·역할 충돌·이식 분류 |
| `run_bridge_r1_tests.py` | 신규 | 102 시험 실행기(레거시 66 + RE/RB/RC/RF/RI 36) |
| `reproduce_prefix_counterexamples.py` | 신규 | 교정 전 반례 8건 재현 |
| `capture_r1_preservation_snapshot.py` / `compare_r1_preservation.py` | 신규 | 598 엔트리 전후 스냅샷·대조 |
| `emit_synthetic_trial_artifact.py` | 신규 | 합성 통합 1회 시험 산출물 생성 |

---

## 8. 산출물 목록 (`/workspace/downloads/iaas-real-execution-bridge-01-r1/`)

| 파일 | 역할 |
|---|---|
| `00-BRIDGE-01-R1-REPORT.md` | 본 종합 보고서 |
| `01-prefix-counterexamples.json` | 교정 전 반례 재현 8/8 결과(원본 20/20 해시 일치 포함) |
| `02-synthetic-pipeline-trial.json` | 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증 |
| `bridge_approval.py` | R1-A/B 실승인 검증기(결정 분리·phase 증거 결합) |
| `bridge_ledger.py` | R1-C 영속 단일사용 원장(승인 원문 결합) |
| `bridge_boundary.py` | 역할 분리 쓰기 경계(R1 보호 루트 반영) |
| `bridge_supervisor.py` | R1-E Supervisor 진입 계약·GO 이후 불확실 보존 |
| `bridge_precheck_guard.py` | R1-D 사전검사 완전성·N06 일관성 |
| `bridge_evidence.py` | 증거 조립·검증(R1 출처 분리) |
| `bridge_command_pins.py` | R1-E/N07 후보별 전체 명령 핀 |
| `bridge_pipeline.py` | R1-G 합성 EX-08급 통합 파이프라인(+실제 진입 차단) |
| `bridge_manifest_verify.py` | R1-F/REB-E 매니페스트 검증·이식 분류 |
| `bridge_test_child.py` | 합성 시험 자식(제품 아님) |
| `run_bridge_r1_tests.py` | 102 시험 실행기 |
| `test-results.json` / `test-log.txt` / `requirements-trace.json` / `trace-consistency-check.json` | 시험 원시 결과·로그·추적표·정합성 검사 |
| `reproduce_prefix_counterexamples.py` | 교정 전 반례 재현 스크립트 |
| `emit_synthetic_trial_artifact.py` | 합성 통합 시험 산출물 스크립트 |
| `capture_r1_preservation_snapshot.py` / `compare_r1_preservation.py` | 보존 스냅샷·대조 스크립트 |
| `preservation-before.json` / `preservation-after.json` / `preservation-comparison.json` | 보존 전후 스냅샷·대조 결과(598 엔트리) |
| `final-validation.json` | 최종 검증(전 파일 UTF-8·임시 잔존 0·보존 동일·시험 102/102·원본 20/20) |
| `finalize_r1_validation.py` | 최종 검증 스크립트 |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외 27항목, 총 28파일), `sha256sum -c` 27/27 OK |

---

## 9. 절대 제약 준수 확인

| 제약 | 결과 |
|---|---|
| 기존 bridge-01 21파일 1바이트도 변경 금지 | 준수 — 전후 스냅샷·`SHA256SUMS` 20/20 OK |
| 보존 526 + 역사 51 + CB-FINAL v1.3.1 + R4 + EXEC-PRE R1 무변경 | 준수 — 598 엔트리 changed/missing/added 0/0/0 |
| D-03 프로젝트 완전 분리 | 준수 — 접근·혼합 없음 |
| `/workspace/dart` 수정·외부 GitHub push 금지 | 준수 |
| 실제 제품 663건(일부 포함) 실행 0 | 준수 — `real_product_execution_count=0` |
| 실제 HK 승인 레코드 발급 0 | 준수 — `approval_issued=false`, `approval_record_issued_by_bridge=false` |
| 실제 PRE-A 실측·L3 적용·원본 chmod 0 | 준수 — 각 카운터 0 |
| 네트워크/SSH/Actions/설치/외부 AI/추가 비용 $0 | 준수 — 표준 라이브러리만, 외부 접속 0 |
| 신규 산출물은 R1 폴더에만 | 준수 — 임시 루트 삭제·잔존 0 |

---

## 10. 남은 한계 — 다음 단계 (자동 승격 금지)

1. **실제 HK 승인 채널 진본성 검증 수단 미연결** — `UnconnectedAuthenticityPlugin`(fail-closed)이 기본이며 운영용 검증 수단은 HK가 지정·연결해야 한다. 현재 `production_ready=True` 검증자는 시험용 구조 픽스처뿐이다.
2. **`REAL_EXECUTION_LAYER=NOT_READY` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `approval_issued=false` 유지** — 실제 실행 진입(`run_real_execution_request`)은 하드 차단 상태다.
3. **실제 경로 승인 미완(`PENDING_HK`)** — EXEC-PRE-R1 제안 경로와 브릿지 승인 슬롯 루트는 아직 승인 전이며 아무것도 생성되지 않았다. 이식 분류(`transplant_policy`): 실행 입력 50 반입 / 검증 입력 64 원위치 실측 / 보존 526 보존+재측정(PRE-A 387 의무 유지) / 산출 20 실행 시 생성. 114파일을 최종 이식 단위로 자동 확정하지 않는다.
4. **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한 산정** — 승인 리소스 한도에서 HK가 확정해야 하며 현재는 합성 시험 값(64KiB)만 사용.
5. 실제 663건 실행·실제 PRE-A 실측·L3 실측·`ELR1-F07`/`TR-GATE` 0/5 는 별도 HK 승인·실행자·환경 확정 후에만 진행한다.

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 신규 결함 8건(`REB1-N01`~`REB1-N08`) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ R1-A~R1-H 트랙별 확인 결과, ④ 102개 시험(레거시 66 + 신규 36) 재검증 결과(통과 확인·미흡 항목), ⑤ 교정 전 반례 8/8 재현 타당성 확인, ⑥ 합성 EX-08급 통합 파이프라인·RI-01~10 검토 결과, ⑦ 10개 핵심 검토 항목(`focus_reviews`)별 검토 결과, ⑧ 보존 598엔트리 `0/0/0`·경계(`d03_isolated`, `/workspace/dart` 무변경, 실제 663건 `NOT_RUN`, `approval_issued=false`) 확인, ⑨ 원문 코드·JSON 대조 근거(파일:행 인용), ⑩ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑪ 미확인·경계 표기 검토, ⑫ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-BRIDGE-01-R1-PILOT-011"`
- `pilot_id`: `"IAAS-BRIDGE-01-R1-PILOT-011"`
- `work_unit`: `"IAAS-REAL-EXECUTION-BRIDGE-01-R1"`
- `in_reply_to`: `"IAAS-REAL-EXECUTION-BRIDGE-01"`
- `reply_to_message_id`: `"MSG-ef28d1a0bbec75940833113640c7cb6e"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `2` (BRIDGE-01 스레드 — Handover v14.0 `FAIL` 이후 R1 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R1 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **8개 항목** 배열 — `REB1-N01`~`REB1-N08`. 각 원소: `{"id": "REB1-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `test_verification`: 객체 하나 — `{"total": 102, "verified_pass": <int>, "verified_fail": <int>, "failed_test_ids": [<실패 시험 id>], "legacy_66_preserved": <bool>, "summary": "...", "evidence_ref": "..."}` (102 시험 재검증 집계)
- `pre_fix_repro_verification`: 객체 하나 — `{"total": 8, "verified_reproduced": <int>, "failed_repro_ids": [<재현 안 된 id>], "summary": "...", "evidence_ref": "..."}` (교정 전 반례 8건 재현 확인)
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `approval_decision_separation_review`, `phase_evidence_binding_review`, `ledger_approval_binding_review`, `precheck_completeness_review`, `precheck_input_consistency_review`, `supervisor_gate_contract_review`, `command_pin_review`, `manifest_and_trace_review`, `synthetic_pipeline_review`, `preservation_and_boundaries_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `bridge-01-r1/00-BRIDGE-01-R1-REPORT.md`, `bridge-01-r1/test-results.json`, `bridge-01-r1/bridge_approval.py`, `bridge-01-r1/bridge_ledger.py`, `bridge-01-r1/bridge_precheck_guard.py`, `bridge-01-r1/bridge_supervisor.py`, `bridge-01-r1/bridge_pipeline.py`, `bridge-01-r1/01-prefix-counterexamples.json`, `bridge-01-r1/02-synthetic-pipeline-trial.json`, `bridge-01-r1/preservation-comparison.json` 등). 최소한 `REQUEST`와 `bridge-01-r1/00-BRIDGE-01-R1-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-30T00:30:00Z`)
- (권장, 선택) `track_review`(R1-A~R1-H), `recommended_disposition`, `verification_scope`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-BRIDGE-01-R1-PILOT-011",
  "pilot_id": "IAAS-BRIDGE-01-R1-PILOT-011",
  "work_unit": "IAAS-REAL-EXECUTION-BRIDGE-01-R1",
  "in_reply_to": "IAAS-REAL-EXECUTION-BRIDGE-01",
  "reply_to_message_id": "MSG-ef28d1a0bbec75940833113640c7cb6e",
  "round": 2,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "REB1-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB1-N02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB1-N03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB1-N04", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB1-N05", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB1-N06", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB1-N07", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB1-N08", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "test_verification": {
    "total": 102,
    "verified_pass": 102,
    "verified_fail": 0,
    "failed_test_ids": [],
    "legacy_66_preserved": true,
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
    "approval_decision_separation_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "phase_evidence_binding_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "ledger_approval_binding_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "precheck_completeness_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "precheck_input_consistency_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "supervisor_gate_contract_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "command_pin_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "manifest_and_trace_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "synthetic_pipeline_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_and_boundaries_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "bridge-01-r1/00-BRIDGE-01-R1-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-30T00:30:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK의 단일 원문 번들(`all31.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale`에 어떤 경로로 파일을 수신했는지 적어 주세요.
