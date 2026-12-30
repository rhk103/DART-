# 01 — IAAS 실제 실행 브릿지 R3 (`IAAS-REAL-EXECUTION-BRIDGE-01-R3`) 독립 기술 검토 요청서 (`IAAS-BRIDGE-01-R3-PILOT-013`)

- 케이스 ID: `IAAS-BRIDGE-01-R3-PILOT-013` · 파일럿 ID: `IAAS-BRIDGE-01-R3-PILOT-013` · 작업 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R3` — Astra Handover v14.2 (`FAIL — LIMITED R3 REMEDIATION REQUIRED`, `REB3-N01~N07` + `REB3-OBS-01~02`) 대응 `R3-A~R3-H` 일괄 교정 + 합성 전용 `EX-08`급 단일 흐름 통합 파이프라인(R3) **35파일** 독립 검토 의견 요청
- 검토 단위: `IAAS-REAL-EXECUTION-BRIDGE-01-R3` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`d03_isolated: true`** · **`d03_mixed: false`** · **`iaas_only: true`** · **`execution_count: 0`** · **`real_regression_663_executed: 0`**
- 회신 대상(`in_reply_to`): `IAAS-REAL-EXECUTION-BRIDGE-01` (Astra **Handover v14.2**, `IAAS-BRIDGE-01-R3-PILOT-013` 이전 라운드 = `IAAS-BRIDGE-01-R2-PILOT-012` Round 3 판정 **`FAIL — LIMITED R3 REMEDIATION REQUIRED`** — 신규 High 4건 `REB3-N01`·`N03`·`N04`·`N07` · Medium 3건 `REB3-N02`·`N05`·`N06` · 비차단 관찰 2건 `REB3-OBS-01`·`REB3-OBS-02` · 신규 Critical 0건; 회신 원문 `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R2-PILOT-012-R3/reply-raw.txt`, 108,124B, 2,465줄, SHA-256 `497f38a7bb060ee479b93a4d7529c54603bc879b142b7d300ff14fca87f91b2e`)
- **이 요청은 실제 실행 브릿지(`BRIDGE-01`) 스레드의 R3 재검토(round 4)입니다.** READINESS-01 스레드(Round 5 `PASS`로 종결)나 실행 제어 계층 EL-R1 스레드(`CB-FINAL Pilot-005 = PASS`로 종결)의 연장 라운드가 아니며, `D-03` 감사와도 무관합니다.
- 승인 참조: HK `#178946`(선택 카드 응답 — "① `IAAS-REAL-EXECUTION-BRIDGE-01-R3` 제한 교정 착수 (`REB3-N01~07` + `OBS-01~02`, 기존 658엔트리 쓰기 차단·보호, 완료 시 `Pilot-013` 자동 게시)", 카드 `#178936`) · HK `#178608` · HK `#178255` · HK `#178502`("압축말고 링크주면 되자너") · HK `#176057`(감사자료 전용 `rhk103/DART-` 완료 시 자동 게시 지시)
- 생성: 2026-12-30T04:08:35Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-51a3ec2f71d81efc3fb066a6ecbf60a3` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `bridge-01-r3/` **35파일**은 R3 산출물 **원본 바이트 그대로**입니다(`bridge-01-r3/SHA256SUMS.txt` **34/34 OK**, 자기 제외·비순환; 상위 `SHA256SUMS.txt` **37/37 OK** = 제어 2파일 + `bridge-01-r3/` 35파일, 자기 제외·비순환). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`, `d03_mixed: false`).
- 이 폴더를 추가하는 커밋의 부모는 `f37c342b85a4f0f3902c66ce9f41900fbcc72709`(현재 `main` HEAD)이고, 직전 IAAS 게시물은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`, 같은 `BRIDGE-01` 스레드 R2)입니다. 그 사이 `main`에 추가된 `d03-*` 폴더(무접촉) 이외의 이전 `iaas-*`·`d03-*` 폴더들은 수정·삭제하지 않습니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 화면(`tree`) 링크는 쓰지 않습니다).

## 0. 목적과 회신 요청 (요약)

1. Astra Handover v14.2(`IAAS-BRIDGE-01-R2-PILOT-012` Round 3 판정 **`FAIL — LIMITED R3 REMEDIATION REQUIRED`**)의 지적 **`REB3-N01~N07`**(High 4 · Medium 3)과 비차단 관찰 **`REB3-OBS-01~02`** 전부에 대응해 `IAAS-REAL-EXECUTION-BRIDGE-01-R3`를 완료했습니다. 세부 교정(`R3-A~R3-H`)과 R3 합성 전용 `EX-08`급 단일 흐름 통합 파이프라인이 지적의 원인을 실제로 제거했는지 원문 코드·JSON·문서 기준으로 독립 재검토해 주세요. 각 지적은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 판정해 주세요.
2. 특히 아래 **10가지 핵심 검토 항목**(`focus_reviews`)을 중점 확인해 주세요: ① **보호 출력 경로 강제·사고 기록**(R3-A — 신규 `bridge_output_guard.py`, 허용 루트 2곳 외 전부 exit 78 hard-fail, 보호 경로·prefix 혼동·심볼릭 이탈·쓰기 전 재검사, 08:49 KST R2 사고 기록 보존, R3 신규 사고 0건), ② **PRE-A 관측 payload 의미 검증**(R3-B — `OBSERVATION_REQUIRED_FIELDS` 5필드, 빈 객체·필수 필드 누락·미관측 sentinel·타입 거부, 결론과 원시 관측 분리, 합성/실측 출처 혼합 차단, digest 일치해도 의미 불충분 거부), ③ **HK-D7 발급·연결·검증 사건 시각 계약**(R3-C — PRE-A(T)→HK-D7(T+15)→연결(T+30)→PRE-B(T+45)→DISPATCH(T+60), `PRE_A_LINK_NOT_BEFORE_HK_D7`로 역전 거부, 사건 역할 분리), ④ **GO 영속 사건 결합 확인**(R3-D — 콜백 긍정 응답만으로 성공 금지, 원장 재조회로 `RUNNING`+`child_pid`+`dispatch_token`+`GO_SENT` detail 일치 확인, 불확실 기록 실패 별도 상태), ⑤ **원장 COMPLETED와 최종 수용 일치**(R3-E — `VERIFIED` 후 최종 사전검증(원장 무결성·원장 재조회·증거/결과/봉인 파일 재해시 대조) 통과 시에만 `complete()`, 실패 시 `VERIFIED` 유지·`FINAL_VERIFICATION_FAILED`, `complete()` 이후 최종 검증 실패 시 `FINAL_ACCEPTANCE_UNCONFIRMED` 재개방·승인 재소비/재dispatch 금지), ⑥ **실행 후 중간 상태 회복 분류**(R3-F — `RESULT_CAPTURED`/`VERIFIED`/`FINAL_ACCEPTANCE_UNCONFIRMED` 전용 분류·자동 재실행 금지·상태 불변), ⑦ **CB-FINAL 5핀 집합 정의·AST/관리 의존 집합 매핑**(R3-G — `CB_FINAL_TRUST_BASELINE_5`·`CB_FINAL_RUNTIME_MEASURE_5`·`CB_FINAL_UNION_REFERENCE_6`, AST import closure 9 + 명시 비-AST 3 = 관리 12파일 / 390,793B), ⑧ **관측 시점 분리와 카운터 출처 4분류**(R3-H — 시험 단계 관측과 별도 `post_validate_r3.py`→`post-validation.json` 658 최종 사후 대조, `counter_provenance` `MEASURED`/`CODE_PATH_BLOCKED`/`DECLARED`/`UNOBSERVED`), ⑨ **R3 합성 통합 파이프라인**(`synthetic-pipeline-trial.json` — `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, 봉인·독립 비교 `all_match=true`), ⑩ **회귀·교정 전 재현·보존 658·경계**(교정 전 반례 9/9, 전체 시험 164/164(기존 130 ID 전원 보존 + R3 신규 34), 보존 658엔트리 `0/0/0`, `d03_isolated`, 실제 제품 663건 0회).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `finding_reassessment`(`REB3-N01`~`REB3-N07` + `REB3-OBS-01` + `REB3-OBS-02` = 9항목), `test_verification`(164 시험 재검증 집계), `pre_fix_repro_verification`(9건 재현 집계), `focus_reviews`(10개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.
4. **GitHub 본문 접근 차단 시 병행 전달**: 이 문서나 `00-BRIDGE-01-R3-REPORT.md` 본문을 GitHub raw URL로 읽지 못하는 상황이면(`BLOCK`), HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달할 수 있습니다. GitHub 접근이 가능하면 이 문서의 커밋 고정 raw URL을 기준으로 검토해 주세요.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. R3 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `approval_issued=false`, `REAL_EXECUTION_LAYER=NOT_READY`, `PRE_A=NOT_RUN`, `EXECUTION=BLOCKED` 상태를 유지합니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r3-pilot-013/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r3-pilot-013/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (제어 2파일 + `bridge-01-r3/` 35파일 = 37줄 체크섬, 자기 제외 비순환, 37/37 OK) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r3-pilot-013/SHA256SUMS.txt` |

### 1.2 `bridge-01-r3/` — `IAAS-REAL-EXECUTION-BRIDGE-01-R3` 35파일 (원본 그대로, 1,616,811B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-bridge-01-r3-pilot-013/bridge-01-r3/<경로>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `bridge-01-r3/00-BRIDGE-01-R3-REPORT.md` | 25,624 | `22a67520b8e05174343c05ca1a513225a62c1a4c05a6478f68cb0ec2534872db` | R3 종합 보고서 (REB3-N01~07 + OBS-01~02 대응표·R3-A~H·교정 전 재현 9/9·164/164·R3 합성 파이프라인·보존 658 0/0/0·사후 대조·한계) |
| `bridge-01-r3/SHA256SUMS.txt` | 3,097 | `ede48481890a62ad3e45b50f5ae617cb9bedf6dcf6f27c345cf28213efd8a232` | bridge-01-r3 34파일 체크섬 목록 (자기 제외, 비순환, 34/34 OK; 원본 그대로) |
| `bridge-01-r3/bridge_approval.py` | 72,257 | `044562b7f98da587e44b9920a56538c94b60e14e1c57cb6a8db1efbe97843551` | R3-C 승인 검증기 (PRE_A_LINK_NOT_BEFORE_HK_D7·PRE_A_LINK_TIME_FIELD_SEMANTICS·PRE_A_LINK_REQUIRES_HK_D7_ISSUED) |
| `bridge-01-r3/bridge_boundary.py` | 20,785 | `1558c3437465d9592149a867d478be4f182c672a5552852f75af620700a4e861` | R3 출력/임시 루트·보호 목록 갱신 (R2 임시 루트 포함) |
| `bridge-01-r3/bridge_command_pins.py` | 14,848 | `49d415741954430effb16e767229f7bec22ca43cc6e61dc7e04938ada1cea6cf` | R2-D 단일 신뢰 앵커 (변경 없음, 회귀 유지) |
| `bridge-01-r3/bridge_dependency_manifest.py` | 24,115 | `b59bb69b7d613a43f356be2683c14bfbc2f9ff51fc17f8599765bcb4bc5ab88c` | R3-G CB-FINAL 3집합·AST import closure 9/관리 의존 집합 12 매핑 |
| `bridge-01-r3/bridge_evidence.py` | 12,479 | `3727839aa963de5cc308e70b3073515dfbf802280193017f7d9b9ed943e08708` | 증거 조립·검증 (R2 코드 유지, 회귀 기준) |
| `bridge-01-r3/bridge_ledger.py` | 56,718 | `1611b9346e7964ad5c221c65550f4d23a8d093338eab40c29fddda27330b5611` | R3-E/F 원장 (스키마 bridge-1-r3·FINAL_ACCEPTANCE_UNCONFIRMED·reopen_final_acceptance·complete 핀 검증·recover 전용 분류) |
| `bridge-01-r3/bridge_manifest_verify.py` | 15,329 | `f2ff083401a55e283c23a7b1853cd4022a74d4a0a06393913bd3ecc4035dd812` | R1-F 매니페스트 검증기 (변경 없음, 회귀 유지) |
| `bridge-01-r3/bridge_output_guard.py` | 11,663 | `01bc5bcf7a12b757f40aabc5627e48c6794a8ddeeedf88dc68ee1865cd5f01df` | **신규** REB3-N07 출력 루트 강제 가드·R2 사고 기록 (rc 78 hard-fail·check_output_root·guarded_write_text) |
| `bridge-01-r3/bridge_phase_evidence.py` | 27,448 | `a7f4276e89f9746875d625e4d6f362033585451e7e8bb926f335efa7de47b245` | R3-B/C PRE-A 관측 payload 의미 검증·승인·연결·검증 사건 시각 분리 (fit·5단계 순서·stage_order_contract) |
| `bridge-01-r3/bridge_pipeline.py` | 63,200 | `bc7709dbec29d7d88591779f44418fde7306deb9fec45e3d76a7869d9d650450` | R3-D/E GO_SENT 결합·불확실 기록 구분, 최종 사전검증→COMPLETED→사후 재검증/재개방 |
| `bridge-01-r3/bridge_precheck_guard.py` | 42,728 | `4395e87f93a2310bce768a34cb7ba91bba5fd9777904da9112b0a1776bcdf7c8` | R1-D 사전검사 완전성 (변경 없음, 회귀 유지) |
| `bridge-01-r3/bridge_supervisor.py` | 48,775 | `3dadc3f2223435dffd8f2f48c34078f3f3cef08a281e211ecc2467372a3b7a4f` | R3-D Supervisor 영속 RUNNING+GO_SENT 재조회 검증 (_verify_persistent_go_record) |
| `bridge-01-r3/bridge_test_child.py` | 4,563 | `29f441dd9e7286fc841c89cb384e08dcf6b7fe03e37d039e69f7d1bdbef4fc49` | 합성 시험 자식 (제품 아님, 변경 없음) |
| `bridge-01-r3/build_execution_dependency_manifest.py` | 1,933 | `b4726af9f16cc0d35539c6680ed102843d9e5858dd45596656fdf45319f0c3f5` | R3 의존성 매니페스트 빌더·자기검증 |
| `bridge-01-r3/capture_r3_preservation_snapshot.py` | 11,306 | `291bd1a40cda75c30ec247eed05d426a9703d97403de100e00d08df1d40ccbdd` | R3 보존 스냅샷 캡처 스크립트 (658 엔트리) |
| `bridge-01-r3/compare_r3_preservation.py` | 8,922 | `5b43e88bb6ae87bd40c81b539d1984d6428b1d18dc3157cb93ce311c4eec6580` | R3 보존 전후 대조 스크립트 (시험 구간 관측·observation_stage_separation·claim_scope) |
| `bridge-01-r3/emit_synthetic_trial_artifact.py` | 9,262 | `00167e70fb192b5699863c43f7933ddafa6d900da1a343f536dbb267dfaa981a` | R3 합성 통합 1회 시험 산출물 생성 스크립트 |
| `bridge-01-r3/execution-input-manifest.json` | 25,029 | `9d26d0e225ccb8d8abe3e1ad7e422396ea3eb239bccd45776acad6c0ab4755a8` | R3 최신 실행 의존성 매니페스트 (AST 9 + 명시 3 = 12파일/390,793B, CB-FINAL 3집합) |
| `bridge-01-r3/final-validation.json` | 9,093 | `2b3014fa501e022f9355c07b08d83129ee69931de7ba1225d47900553152831a` | 최종 검증 (전 파일 UTF-8·임시 잔존 0·보존 658 동일·시험 164/164·원본 20/20·R1 27/27·R2 31/31, all_valid=true) |
| `bridge-01-r3/finalize_r3_validation.py` | 14,079 | `0d002eba62465b8884092c5dec4201b999e6c2fb98420d119e8bb0598edd7742` | 최종 검증 스크립트 |
| `bridge-01-r3/post-validation.json` | 5,086 | `6d82740ede96aa24ba548230867686f2be621f0fcce7f5f9bf5c96dc7bda3ee2` | REB3-OBS-01 최종 658엔트리 사후 대조 (시험 단계와 분리된 별도 산출물, 0/0/0, all_identical=true) |
| `bridge-01-r3/post_validate_r3.py` | 7,233 | `f7c5712ac52bb939440e984e9048998d045311b155514a94bd2cfae24cb8dc33` | 최종 658 사후 대조 스크립트 (별도 단계) |
| `bridge-01-r3/pre-fix-counterexamples-r3.json` | 8,895 | `9bccc0737f1be2d362d97dbb72832960606f824fefa8f0d08b57c36669b7cb8d` | 교정 전 반례 재현 9/9 결과 (R2 32파일 31/31·R1 27/27 해시 일치 포함) |
| `bridge-01-r3/preservation-after.json` | 250,114 | `291b917dd851deade9994ccfaa16ad6594c675c49e154d6a5b20b981bedf58d7` | 보존 대상 R3 작업 후 SHA-256 스냅샷 (658 엔트리) |
| `bridge-01-r3/preservation-before.json` | 250,114 | `2e3abb4fd178e351687c42db774200e18a92fe108cb1d00a3530ef3abbd4258b` | 보존 대상 R3 작업 전 SHA-256 스냅샷 (658 엔트리) |
| `bridge-01-r3/preservation-comparison.json` | 8,520 | `b05f844b61bd22cfdbd46455b893c464424acc469a9c00712873d9d19aa43572` | 보존 전후 대조 결과 (658엔트리 30,458,985B, 0/0/0, observation_window·claim_scope·stage separation) |
| `bridge-01-r3/reproduce_r3_prefix_counterexamples.py` | 32,092 | `b66e29f4973e353c895620412f01c35049c14e5b429d1fddbcb838140bfc0642` | 교정 전 반례 재현 스크립트 (R2 읽기 전용 import) |
| `bridge-01-r3/requirements-trace.json` | 30,195 | `aca38f4579c83471442bc7d713f0b2fdb31cc432bedfe7f1c47fe5edee0ff1ce` | 요구사항↔시험 추적표 (요구 키 128개·시험 164건, REB3-N01~07·REB3-OBS-01~02·R3-OUT/PA/TS/GO/FT/REC/DEP/POST 포함) |
| `bridge-01-r3/run_bridge_r3_tests.py` | 305,147 | `900765f948397c64ea939690640cbb2a5519b90ed8bbe2261f0d1dbe0e67eade` | 164 시험 실행기 (기존 130 + R3 34 OUT/PA/TS/GO/FT/REC/DEP/POST, --output-root 가드, 감사 훅, 카운터 출처) |
| `bridge-01-r3/synthetic-pipeline-trial.json` | 43,020 | `ca938b881a75f74368b5a8b75d820bdc8cad0bf4f595a14ee317d8a6101b8209` | R3 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증 |
| `bridge-01-r3/test-log.txt` | 18,596 | `d7203addceff2aaf56e37a0f55e45584016e31e0cd6a8de642d356a61038fcae` | 164 시험 로그 (PASS/FAIL, 13:01:11~13:02:09 KST) |
| `bridge-01-r3/test-results.json` | 134,086 | `f4b00d8653e8809b67629cc80d5b7d5b5db55f7ab75cbe047a63693da58d492b` | 164/164 PASS · 0 FAIL 시험 결과 JSON (카운터 전부 0, counter_provenance 4분류, synthetic_only=true) |
| `bridge-01-r3/trace-consistency-check.json` | 460 | `b4d9365019e5212f2cf40204814fe6fb4d500df85769769577d8940b093d97f2` | 추적 정합성 검사 (계획 164=결과 164=추적 164, preserved_130_ids_present, all_consistent=true) |

### 1.3 먼저 읽을 순서 (권장)

1. `bridge-01-r3/00-BRIDGE-01-R3-REPORT.md` — R3 종합 보고서 (`REB3-N01~N07`+`OBS-01~02` 대응표·R3-A~R3-H·교정 전 반례 9/9·164/164·R3 합성 파이프라인·보존 658 0/0/0·사후 대조·한계; 이 요청서 §5에 원문 그대로 수록)
2. `bridge-01-r3/pre-fix-counterexamples-r3.json` · `bridge-01-r3/synthetic-pipeline-trial.json` — 교정 전 반례 재현 9/9(R2 32파일 31/31·R1 27/27 해시 일치) · R3 합성 통합 파이프라인 1회 시험 요약·합성 증거·봉인 영수증
3. `bridge-01-r3/test-results.json` · `bridge-01-r3/test-log.txt` · `bridge-01-r3/requirements-trace.json` · `bridge-01-r3/trace-consistency-check.json` — 164/164 시험 결과·로그·추적표(요구 키 128개)·정합성 검사
4. `bridge-01-r3/bridge_output_guard.py` — **신규** R3-A 출력 루트 강제 가드·R2 08:49 KST 사고 기록(`R2_WRITE_INCIDENT_RECORD`)·`require_cli_output_root()`(rc 78)·`check_output_root`·`assert_write_target`/`guarded_write_text`
5. `bridge-01-r3/bridge_phase_evidence.py` · `bridge-01-r3/bridge_approval.py` — R3-B/C PRE-A 관측 payload 의미 검증(`validate_observation_payload`)·`build_phase_after_approval` 5단계 시각 순서·`PRE_A_LINK_NOT_BEFORE_HK_D7` 시간식
6. `bridge-01-r3/bridge_supervisor.py` · `bridge-01-r3/bridge_pipeline.py` — R3-D/E `_verify_persistent_go_record()` 영속 RUNNING+GO_SENT 재조회·GO_SENT detail 결합·불확실 기록 구분·최종 사전검증→`complete()`→사후 재검증/재개방
7. `bridge-01-r3/bridge_ledger.py` — R3-E/F 원장(스키마 `bridge-1-r3`, `FINAL_ACCEPTANCE_UNCONFIRMED` 상태·`reopen_final_acceptance`·`complete()` 결과·봉인 핀 재검증·`recover()` 전용 분류)
8. `bridge-01-r3/bridge_dependency_manifest.py` · `bridge-01-r3/execution-input-manifest.json` — R3-G CB-FINAL 3집합·AST 9 / 관리 12 매핑·원위치 측정 대상
9. `bridge-01-r3/capture_r3_preservation_snapshot.py` · `bridge-01-r3/compare_r3_preservation.py` · `bridge-01-r3/post_validate_r3.py` · `bridge-01-r3/preservation-before.json` · `bridge-01-r3/preservation-after.json` · `bridge-01-r3/preservation-comparison.json` · `bridge-01-r3/post-validation.json` — R3-H 658 스냅샷·시험 구간 전후 대조·별도 단계 최종 사후 대조
10. `bridge-01-r3/reproduce_r3_prefix_counterexamples.py` · `bridge-01-r3/run_bridge_r3_tests.py` · `bridge-01-r3/emit_synthetic_trial_artifact.py` · `bridge-01-r3/build_execution_dependency_manifest.py` · `bridge-01-r3/finalize_r3_validation.py` · `bridge-01-r3/final-validation.json` · `bridge-01-r3/SHA256SUMS.txt` — 교정 전 반례 재현기·164 시험 실행기·산출물 빌더·최종 검증·원본 체크섬(34/34 OK)
11. `bridge-01-r3/bridge_boundary.py` · `bridge-01-r3/bridge_command_pins.py` · `bridge-01-r3/bridge_evidence.py` · `bridge-01-r3/bridge_manifest_verify.py` · `bridge-01-r3/bridge_precheck_guard.py` · `bridge-01-r3/bridge_test_child.py` — R2 코드 유지(회귀 기준)

> 참고: R2 기준선 32파일은 직전 게시물 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)의 `bridge-01-r2/`에, R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)의 `bridge-01-r1/`에 원본 그대로 공개되어 있습니다(raw URL 템플릿 `https://raw.githubusercontent.com/rhk103/DART-/<해당 커밋>/<폴더>/bridge-01-r{k}/<경로>`). 원본 `IAAS-REAL-EXECUTION-BRIDGE-01`(21파일)은 공개 게시되어 있지 않으며 직전 검토는 첨부 번들로 제출됐습니다. R3 폴더에는 R3 산출물 35파일만 있습니다. 이전 `iaas-*` 폴더는 무수정 보존입니다.

## 2. 재검토 체크리스트 (`IAAS-REAL-EXECUTION-BRIDGE-01-R3`)

아래 각 지적에 대해 **R3 교정이 결함 원인을 실제로 제거했는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `CLOSED` / `PARTIAL` / `OPEN` / `NOT_VERIFIED` 중 하나로 주세요.

### 2.1 Handover v14.2 신규 결함·관찰 9건 해소 확인 (`REB3-N01`~`REB3-N07` + `REB3-OBS-01`~`02`)

| ID | 심각도 | v14.2 지적(요지) | R3 교정 위치 | 확인 포인트 (시험) |
|---|---|---|---|---|
| **REB3-N01** | High | PRE-A 관측 payload의 객체 타입·상태 검증만으로 실제 관측 근거 충분성 보증 불가(빈 객체·필수 측정값 누락·미관측 값의 의미 검증 필요) | R3-B · `bridge_phase_evidence.py` | `OBSERVATION_REQUIRED_FIELDS = (measurement_source, synthetic_measurement, metric, measured_value, raw_evidence_sha256)` 스키마를 `validate_observation_payload()`로 강제. 빈 객체(`PAYLOAD_EMPTY_OBJECT`), 필수 필드 누락(`PAYLOAD_MISSING_REQUIRED_FIELDS`), 미관측 sentinel(`null/None/UNOBSERVED/UNKNOWN/N/A/TBD` → `MEASURED_VALUE_NULL_UNOBSERVED`·`MEASURED_VALUE_UNOBSERVED_SENTINEL`), 잘못된 타입 거부. 결론(`status=SATISFIED`)과 원시 관측(`observed`) 분리 — 원시 관측 스키마 미통과 시 `CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE`. 합성/실측 출처 `measurement_source∈{SYNTHETIC_TEST, REAL_IN_PLACE_MEASUREMENT}` + `synthetic_measurement` 일치, 한 레코드 혼합 시 `OBSERVATION_SOURCE_MIXING_SYNTHETIC_AND_REAL_FORBIDDEN`, `observation_source_summary` 저장·재대조. digest 일치(`digest_match=true`)해도 의미 불충분이면 거부(PA-04). 시험 PA-01~05 |
| REB3-N02 | Medium | 발급 후 연결 레코드 사건이 HK-D7 발급 시각보다 먼저 생성되는 시간 순서 — 실제 발급과 내부 연결·검증 사건 의미 분리 및 시간 조건 일치 필요 | R3-C · `bridge_phase_evidence.py`, `bridge_approval.py` | `build_phase_after_approval()` 기본 순서 PRE-A(T) → HK-D7 발급(T+15) → 내부 연결 레코드(T+30) → PRE-B(T+45) → DISPATCH(T+60) 고정. `stage_order_contract`에 `hk_d7_role=ACTUAL_APPROVAL_ISSUANCE`·`pre_a_approval_link_role=INTERNAL_BINDING_RECORD_CREATED_AFTER_HK_D7_ISSUANCE` 명시. `check_phase_order()` 시간식 교체 — 기존 `HK_D7_NOT_BEFORE_LINK`(link ≤ HK-D7) → **`PRE_A_LINK_NOT_BEFORE_HK_D7`(link ≥ HK-D7)**, `PRE_A_LINK_TIME_FIELD_SEMANTICS`·`PRE_A_LINK_REQUIRES_HK_D7_ISSUED` 추가, `order_proven` 반영. TS-01 5시각 엄격 증가, TS-02/03 link·PRE-B·DISPATCH·HK-D7 역전 각각 BLOCKED. 시험 TS-01~03 |
| **REB3-N03** | High | Supervisor GO 기록 성공이 콜백 긍정 응답에 의존 — 실제 RUNNING 상태·실행 ID·자식 PID·dispatch 소유권에 결합된 영속 `GO_SENT` 사건 확인 필요 | R3-D · `bridge_supervisor.py`, `bridge_pipeline.py` | `_run_child_core()`: 콜백 `{"ok": true}`만으로 성공 처리하지 않고 원장 재조회 `_verify_persistent_go_record()` 수행 — `state == RUNNING`, `child_pid == 실제 자식 pid`, `dispatch_token == owner_token`, 해당 `execution_id`의 `GO_SENT` 이벤트 존재, 이벤트 detail의 `execution_id`·`child_pid`·`owner_token` 일치. 실패 시 `gate_event_record_ok=false`·`execution_uncertain=true`·`auto_rerun_allowed=false`·`mark_uncertain`+재조회, `go_persistent_verification` 기록. `bridge_pipeline.on_gate_sent()`의 `GO_SENT` detail에 `execution_id`·`child_pid`·`owner_token`·`approval_sha256`·`command_pin_sha256` 결합. 불확실 기록 자체 실패 → `uncertainty_confirmed_in_ledger` 참일 때만 `explicitly_terminated=true`, 실패 시 `ledger_uncertainty_record_state=UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER`(GO-05). 기존 SG-03은 성공 케이스에 실제 원장 기록 콜백 사용으로 기대값 갱신(콜백-only는 GO-01). 시험 GO-01~05, SG-03 |
| **REB3-N04** | High | 원장 `COMPLETED` 전이가 최종 원장 무결성·결과·봉인 영수증 최종 재검증보다 앞섬 — 최종 검사 실패 시 반환은 미완료인데 영속 원장과 재시작 회복은 완료로 남을 수 있음 | R3-E · `bridge_pipeline.py`, `bridge_ledger.py` | `VERIFIED` 전이 후 **9b 최종 사전검증**(원장 무결성, 원장 재조회 `state=VERIFIED`, 증거·결과·봉인 파일 해시 재계산과 원장 값 일치, command pin/approval/candidate 일치) 통과 시에만 **9c `complete()`**(결과·봉인 파일 핀을 함께 넘겨 원장 내부에서도 재검증) → **9d 사후 재조회·재검증**. `bridge_ledger.complete()`에 `result_path/result_sha256/sealed_receipt_path/sealed_receipt_sha256` 선택 인자 추가·전이 전 파일 무결성 이중 확인. 사전검증 실패 → 원장 `VERIFIED` 유지, `FINAL_VERIFICATION_FAILED` 사건, `recover()`=`POST_EXECUTION_VERIFIED_FINAL_ACCEPTANCE_UNCONFIRMED`(FT-01 결과 파일 변조, FT-02 봉인 영수증 변조). `complete()` 이후 최종 읽기/일관성 실패 → 신규 상태 **`FINAL_ACCEPTANCE_UNCONFIRMED`** 재개방(`reopen_final_acceptance`, `COMPLETED→FINAL_ACCEPTANCE_UNCONFIRMED`, append-only 사건 유지), `recover()`=`FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`·`completion_accepted=false`(FT-03~05), 재개방 후에도 승인 재소비·재dispatch·자동 실행 불가(FT-06). 원장 스키마 `bridge-1-r3`, 상태 CHECK 제약에 `FINAL_ACCEPTANCE_UNCONFIRMED` 추가. 시험 FT-01~06 |
| REB3-N05 | Medium | 재시작 `recover`에서 `RESULT_CAPTURED`·`VERIFIED`를 실행 후 중간 상태로 전용 분류하지 않음 — 증거 재검증·자동 재실행 금지 명시 필요 | R3-F · `bridge_ledger.py` | `BridgeLedger.recover()` 전용 분기: `RESULT_CAPTURED` → `POST_EXECUTION_RESULT_CAPTURED_EVIDENCE_REVERIFICATION_ONLY`(`state_class=POST_EXECUTION_INTERMEDIATE`, `execution_occurred=true`, `result_captured=true`, `verified=false`, `evidence_reverification_required=true`, `auto_resume_allowed=false`, `auto_rerun_allowed=false`); `VERIFIED` → `POST_EXECUTION_VERIFIED_FINAL_ACCEPTANCE_UNCONFIRMED`(`state_class=POST_EXECUTION_INTERMEDIATE`, `verified=true`, `completion_accepted=false`, `final_acceptance_reverification_required=true`, 자동 재실행 금지); `FINAL_ACCEPTANCE_UNCONFIRMED` → `FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`(`state_class=POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED`, `completion_accepted=false`, `approval_reuse_allowed=false`). 시험 REC-01~04 |
| REB3-N06 | Medium | A-01 CB-FINAL 5핀과 원위치 측정 5핀은 공통 4 + 서로 다른 1 — 각 집합 역할 명시 및 AST closure 9와 관리 의존 집합 11의 관계 구분 필요 | R3-G · `bridge_dependency_manifest.py`, `execution-input-manifest.json` | `execution-input-manifest.json`(schema `reb.r3.execution-input-manifest.1`)에 `cb_final_pin_sets` 신설 — `CB_FINAL_TRUST_BASELINE_5`(ex01, iaas_exec_common, ex04, ex06 + `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md`), `CB_FINAL_RUNTIME_MEASURE_5`(ex01, iaas_exec_common, ex04, ex06 + `approval-record-v1.1.schema.json`), `CB_FINAL_UNION_REFERENCE_6`(합집합 참조, `new_frozen_scope_approved=false`). 의존 집합: R3 `bridge_pipeline.py` AST import closure **9파일** + 명시 비-AST **3파일**(`bridge_manifest_verify.py`·`bridge_output_guard.py`·`bridge_test_child.py`) = 관리 **12파일 / 390,793B**, `managed_set_equals_ast_closure_plus_explicit=true`, `explicit_non_ast_members` 기계 매핑, R2 관계(AST 9 + 명시 2 = 11) `r2_dependency_relationship` 기록. 시험 DEP-01~03, TR-04 |
| **REB3-N07** | High | 2026-12-30 08:49 KST R2 초기 시험 실행기가 R1 보호 대상 4파일 덮어쓰기 — 바이트 복원은 인정되나 수정 금지 위반은 소멸하지 않음. 신규 출력 루트 강제·보호 대상 쓰기 전 차단·사고 상태 기록 필요 | R3-A · `bridge_output_guard.py`(신규) + 전 실행기·시험 스크립트, `bridge_boundary.py` | 신규 `bridge_output_guard.py`: `R3_ALLOWED_ROOTS = (/workspace/downloads/iaas-real-execution-bridge-01-r3, /workspace/.tmp/iaas_bridge_01_r3)`만 허용(realpath + 구분자 경계 prefix). `require_cli_output_root()`가 모든 실행기·시험 스크립트의 **첫 쓰기 전** `--output-root` 파싱·검증, 실패 시 JSON 출력 후 **exit 78**. `check_output_root`: 누락(`OUTPUT_ROOT_REQUIRED`)·상대경로(`OUTPUT_ROOT_NOT_ABSOLUTE`)·보호 경로(`OUTPUT_ROOT_IS_PROTECTED`)·허용 밖(`OUTPUT_ROOT_NOT_ALLOWED`)·prefix 혼동(`OUTPUT_ROOT_PREFIX_CONFUSION`)·심볼릭 이탈(realpath 기준). `assert_write_target`/`guarded_write_text` — 개별 쓰기 대상도 보호 경로·output_root 밖·traversal이면 open 전 거부. `R2_WRITE_INCIDENT_RECORD`에 08:49 KST R1 4파일(`test-results.json`·`test-log.txt`·`requirements-trace.json`·`trace-consistency-check.json`) 덮어쓰기 사고 보존(`original_write_prohibition_complied=false`, `incident_disclosed=true`, `byte_restore_reported=true`, `affected_count=4`). `bridge_boundary.BRIDGE_OUT_DIR`/`BRIDGE_TMP_ROOT` R3 경로 교체·보호 목록에 R2·R2 임시 루트 포함. OUT-01~06: 유효 루트 허용, 더미 보호 디렉터리 OUTPUT_ROOT/쓰기 거부, R1/R2//workspace/dart 실경로 가드 거부(검사만), prefix 혼동 거부, 심볼릭 이탈 거부, `--output-root` 누락·상대·traversal 거부, 가드 쓰기 거부 후 더미 sentinel·R1 파일 불변·사고 기록 보존, 스냅샷 스크립트 보호 경로 subprocess **rc 78** 확인. R3 작업 중 보호 대상 쓰기 0건 |
| REB3-OBS-01 | Medium(비차단) | TR-03은 최종 after 이전 단계 시험 — 최종 4시점·626 대조 검증은 별도 사후검사로 구분 필요 | R3-H · `run_bridge_r3_tests.py` 단계 선언, `post_validate_r3.py`(신규), `post-validation.json` | `STAGE_SYNTHETIC_TEST_RUN_ONLY`·`observation_stage_separation`에 "TR-03/R-05 등은 R2/R1 세대 626 관측이며 최종 658 사후 대조가 아님 / 최종 대조는 별도 `post_validate_r3.py` 산출물" 명시. `compare_r3_preservation.py` 시험 구간 관측에 `observation_stage_separation` 필드. `post_validate_r3.py`가 시험 종료 후 658엔트리 새로 캡처·before와 파일별 SHA-256 대조, `post-validation.json`(`IAAS_REAL_EXECUTION_BRIDGE_01_R3_FINAL_658_POST_VALIDATION`) 별도 산출물 — `658/658`, `0/0/0`, `all_identical=true`. `proven_whole_period_no_change_warranty=false` 유지. 시험 POST-01 |
| REB3-OBS-02 | Medium(비차단) | 일부 실제 활동 0 카운터는 직접 부여된 선언값 — 측정·코드 경로 차단·선언·미관측 구분 필요 | R3-H · `run_bridge_r3_tests.py` 감사 훅·`counter_provenance` | `test-results.json` `counter_provenance` 4분류 enum(`MEASURED`/`CODE_PATH_BLOCKED`/`DECLARED`/`UNOBSERVED`): `real_approval_issued`·`real_product_execution_count`·`real_pre_a_measurement_count`·`l3_applied_count`=0 `CODE_PATH_BLOCKED`; `original_chmod_count`=0 `MEASURED`(`sys.addaudithook` `os.chmod` 보호 루트 계측); `network_calls`=0 `MEASURED`(`socket.connect/connect_ex`); `network_calls_in_child_process`=0 `DECLARED`; `synthetic_temp_root_cleanup_remaining`=0 `MEASURED`; `independent_host_measurement`=null `UNOBSERVED`; `real_dispatch_allow_results_process_stat`=0 `MEASURED`. 시험 POST-02 |

### 2.2 R3-A~R3-H 트랙 대응

| 트랙 | 범위 | 구현/교정 파일 | 종료 조건 충족 근거 |
|---|---|---|---|
| R3-A | 보호 출력 경로 및 사고 기록 (`REB3-N07`) | `bridge_output_guard.py`(신규) + 전 실행기·시험 스크립트, `bridge_boundary.py` | 허용 루트 2곳 강제·첫 쓰기 전 rc 78·쓰기 대상 재검사·08:49 사고 기록 보존·R3 사고 0건, OUT-01~06 |
| R3-B | PRE-A 의미 검증 (`REB3-N01`) | `bridge_phase_evidence.py` | 관측 5필드 스키마·빈 객체/누락/미관측 sentinel/타입 거부·결론-원시 분리·출처 혼합 차단·digest 일치해도 의미 거부, PA-01~05 |
| R3-C | HK-D7 시각 계약 (`REB3-N02`) | `bridge_phase_evidence.py`, `bridge_approval.py` | 5단계 시각 순서 고정·`PRE_A_LINK_NOT_BEFORE_HK_D7`·사건 역할 분리, TS-01~03 |
| R3-D | GO 영속 사건 확인 (`REB3-N03`) | `bridge_supervisor.py`, `bridge_pipeline.py` | 원장 재조회 영속 RUNNING+GO_SENT 확인·detail 결합·불확실 기록 실패 별도 상태, GO-01~05, SG-03 |
| R3-E | 완료 확정 및 불확실 상태 (`REB3-N04`) | `bridge_pipeline.py`, `bridge_ledger.py` | 최종 사전검증→`complete()`→사후 재검증·`FINAL_ACCEPTANCE_UNCONFIRMED` 재개방·`recover()` 판정·자동 실행 금지, FT-01~06 |
| R3-F | 실행 후 중간 상태 회복 (`REB3-N05`) | `bridge_ledger.py` | `RESULT_CAPTURED`/`VERIFIED`/`FINAL_ACCEPTANCE_UNCONFIRMED` 전용 분류·상태 불변·승인 재소비/재dispatch 거부, REC-01~04 |
| R3-G | 동결 핀·의존 집합 명시 (`REB3-N06`) | `bridge_dependency_manifest.py`, `execution-input-manifest.json` | CB-FINAL 3집합·AST 9/관리 12 매핑·디스크 해시·재생성 동일성·변조 탐지, DEP-01~03, TR-04 |
| R3-H | 최종 검사 및 카운터 증거 분류 (`REB3-OBS-01~02`) | `run_bridge_r3_tests.py`, `post_validate_r3.py`(신규), `post-validation.json` | 시험 단계/최종 658 사후 대조 분리·`counter_provenance` 4분류, POST-01~02 |

### 2.3 교정 전(pre-fix) 반례 재현 확인 (`pre-fix-counterexamples-r3.json`)

R2 기준선 `/workspace/downloads/iaas-real-execution-bridge-01-r2/`(32파일, `SHA256SUMS.txt` **31/31 일치**·읽기 전용 import, 1바이트도 변경 없음)와 R1 기준선(`27/27 일치`)에서 9건 전부 재현(`counterexample_count=9`, `defect_reproduced_count=9`, `all_defects_reproduced=true`, `prefix_temp_root_residue=0`):

| ID | 심각도 | 관측값(R2 코드·산출물) |
|---|---|---|
| REB3-N01 | High | 빈 `observed={}` + digest 재스탬프 → R2 `verify_pre_a_evidence` **ok=true**; R2 기본 observed 키는 `synthetic_measurement,value`뿐(측정 스키마 없음) |
| REB3-N02 | Medium | `linked_at_utc`(T+15) < `hk_d7.issued_at_utc`(T+30), 15초 역전인데 R2 `check_phase_order` **ok=true**·`HK_D7_NOT_BEFORE_LINK=true` |
| REB3-N03 | High | 콜백 `{"ok": true}`만으로 `gate_event_record_ok=true`, `execution_uncertain=false`인데 원장 상태 `DISPATCH_MARKED`, `GO_SENT` 이벤트 0 |
| REB3-N04 | High | R2 파이프라인 최종 원장 읽기 실패 → 반환 `completed=false`인데 영속 원장 `COMPLETED`, 재시작 recover `ALREADY_COMPLETED_REFUSE_RERUN`; R2 소스에서 `complete()`가 최종 get/파일 재해시보다 앞(인덱스로 확인) |
| REB3-N05 | Medium | R2 `recover()`가 `RESULT_CAPTURED`/`VERIFIED`를 `PRE_DISPATCH_STATE:*`로 분류 |
| REB3-N06 | Medium | A-01 5핀과 R2 원위치 5핀은 공통 4 + 각 1 차이(trust 문서 vs approval-record 스키마)인데 R2 매니페스트에 집합 ID 없음; AST closure 9 vs 관리 11의 비-AST 2파일 매핑 없음 |
| REB3-N07 | High | R2 실행기에 `--output-root`/argparse/가드 모듈 없음, 출력 쓰기가 `BRIDGE_R2_DIR` 상수에 하드코딩, R2 보고서에 08:49 R1 4파일 덮어쓰기 공개 기록 존재 |
| REB3-OBS-01 | Medium(비차단) | R2 TR-03은 R2 before만 읽고 R2 after는 읽지 않음, R2 폴더에 post-validation 산출물 없음, `observation_stage_separation` 필드 없음 |
| REB3-OBS-02 | Medium(비차단) | R2 러너에 0 리터럴 6개(`real_approval_issued` 등), R2 `test-results.json`에 `counter_provenance` 없음 |

교정 후 동일 입력은 `test-results.json`의 OUT-01~06·PA-01~05·TS-01~03·GO-01~05·FT-01~06·REC-01~04·DEP-01~03·POST-01~02에서 전부 차단·거부·명시 상태로 뒤집힘을 확인해 주세요.

### 2.4 합성 전용 EX-08급 통합 파이프라인 확인 (R3)

단일 흐름: **PRE-A 원문(승인 전) → 승인 원문(PRE-A digest) → 사전검사 17 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→소비→dispatch) → Supervisor gate(PRE_GO_GATES_VERIFIED → SPAWN_GATE_CONFIRMED → GO → mark_running+GO_SENT → 원장 재조회 영속 검증) → 합성 자식 → 결과 캡처 → 증거 생성·디스크 재독해·재검증 → 독립 비교 → 봉인 영수증 → VERIFIED → 최종 사전검증 → COMPLETED → 사후 재검증**.

- `synthetic-pipeline-trial.json`(독립 1회 시험): `execution_id=EXEC-SYNTH-TRIAL-R3`, `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `supervisor_result.go_persistent_verification.ok=true`, 증거 `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, 독립 비교 `all_match=true`, 증거 sha256 `b016d50bd7968bb84f7a5a157e2376e5c197d15c641d0fad79c8fcda56b42eba`(11,091B), 봉인 영수증 sha256 `ce4b1934f20ef8354fc019f08e920445faf6e781ce2727a38cdf0762057f4ca1`(1,754B, `readback_confirmed=true`).
- R3 교정 경로 확인: 최종 사전검증 실패→원장 `VERIFIED` 유지·`FINAL_VERIFICATION_FAILED`, `complete()` 이후 최종 검증 실패→`FINAL_ACCEPTANCE_UNCONFIRMED` 재개방·`completion_accepted=false`, 재개방 후 승인 재소비·재dispatch·자동 실행 불가, `RESULT_CAPTURED`/`VERIFIED` 재시작 → 실행 후 중간 상태 전용 분류, 콜백-only GO 성공 → `gate_event_record_ok=false`·`execution_uncertain=true`, 보호 경로 쓰기 → open 전 거부(rc 78).
- `run_real_execution_request()` — `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 **영구 BLOCKED**, 실제 실행 0(RI-01). 실제 dispatch 허용값 생성 0건.

### 2.5 핵심 검토 항목 10가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 **10개 키**로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `output_guard_and_incident_record_review` | R3-A · `REB3-N07` | `bridge_output_guard.py` 허용 루트 2곳·`require_cli_output_root()` 첫 쓰기 전 rc 78·`check_output_root` 6종 거부 코드·`assert_write_target`/`guarded_write_text` open 전 거부·`R2_WRITE_INCIDENT_RECORD` 08:49 KST 사고 기록 보존(삭제·축소 없음)·R3 보호 대상 쓰기 0건(0/0/0)·OUT-01~06(더미 보호 디렉터리 검사·실경로 가드 거부·prefix 혼동·심볼릭 이탈·보호 경로 subprocess rc 78) |
| `pre_a_observation_semantics_review` | R3-B · `REB3-N01` | `bridge_phase_evidence.py` `OBSERVATION_REQUIRED_FIELDS` 5필드 스키마·`validate_observation_payload()`·빈 객체/누락/미관측 sentinel/타입 거부 코드·결론-원시 분리(`CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE`)·출처 혼합 차단(`OBSERVATION_SOURCE_MIXING_SYNTHETIC_AND_REAL_FORBIDDEN`)·`observation_source_summary` 재대조·PA-01~05(PA-04 digest_match=true에도 거부) |
| `approval_link_time_contract_review` | R3-C · `REB3-N02` | `build_phase_after_approval()` T/T+15/T+30/T+45/T+60 순서·`stage_order_contract` 역할(`ACTUAL_APPROVAL_ISSUANCE` vs `INTERNAL_BINDING_RECORD_CREATED_AFTER_HK_D7_ISSUANCE`)·`bridge_approval.check_phase_order()` `PRE_A_LINK_NOT_BEFORE_HK_D7`(link ≥ HK-D7)·`PRE_A_LINK_TIME_FIELD_SEMANTICS`·`PRE_A_LINK_REQUIRES_HK_D7_ISSUED`·`order_proven` 반영·TS-01~03 |
| `go_persistent_record_review` | R3-D · `REB3-N03` | `bridge_supervisor._run_child_core()` `_verify_persistent_go_record()` — `state==RUNNING`·`child_pid`·`dispatch_token==owner_token`·해당 `execution_id` `GO_SENT` 이벤트·detail 3필드 일치·`go_persistent_verification` 기록·실패 시 `gate_event_record_ok=false`·`execution_uncertain=true`·`auto_rerun_allowed=false`·`mark_uncertain` 재조회·`bridge_pipeline.on_gate_sent()` `GO_SENT` detail 5필드 결합·불확실 기록 실패 `ledger_uncertainty_record_state`·GO-01~05·SG-03 |
| `completion_final_acceptance_review` | R3-E · `REB3-N04` | `bridge_pipeline.py` 9b 최종 사전검증(원장 무결성·재조회 `state=VERIFIED`·증거/결과/봉인 파일 재해시·핀 일치)→9c `complete()`(결과·봉인 핀 인자·원장 내부 이중 확인)→9d 사후 재조회·재검증·실패 시 `VERIFIED` 유지·`FINAL_VERIFICATION_FAILED`·`FINAL_ACCEPTANCE_UNCONFIRMED` 재개방(`reopen_final_acceptance`)·`bridge_ledger.py` 스키마 `bridge-1-r3`·CHECK 제약·`recover()` 결과·FT-01~06(재개방 후 승인 재소비·재dispatch·자동 실행 금지) |
| `post_execution_recovery_review` | R3-F · `REB3-N05` | `bridge_ledger.BridgeLedger.recover()` — `RESULT_CAPTURED`→`POST_EXECUTION_RESULT_CAPTURED_EVIDENCE_REVERIFICATION_ONLY`·`VERIFIED`→`POST_EXECUTION_VERIFIED_FINAL_ACCEPTANCE_UNCONFIRMED`·`FINAL_ACCEPTANCE_UNCONFIRMED`→`FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`·`state_class`·`auto_resume_allowed=false`·`auto_rerun_allowed=false`·`completion_accepted=false`·`approval_reuse_allowed=false`·상태 불변·REC-01~04 |
| `frozen_pins_dependency_set_review` | R3-G · `REB3-N06` | `execution-input-manifest.json` schema `reb.r3.execution-input-manifest.1`·`cb_final_pin_sets` 3집합(`CB_FINAL_TRUST_BASELINE_5`·`CB_FINAL_RUNTIME_MEASURE_5`·`CB_FINAL_UNION_REFERENCE_6`, `new_frozen_scope_approved=false`)·AST import closure 9 + 명시 비-AST 3 = 관리 12파일 / 390,793B·`managed_set_equals_ast_closure_plus_explicit=true`·`explicit_non_ast_members` 매핑·`r2_dependency_relationship`(AST 9 + 명시 2 = 11)·DEP-01~03·TR-04 |
| `observation_stage_and_counter_provenance_review` | R3-H · `REB3-OBS-01~02` | `test-results.json` `observation_stage_separation`·`compare_r3_preservation.py` 시험 구간 관측·별도 `post_validate_r3.py`→`post-validation.json` 658 최종 사후 대조(`0/0/0`, `all_identical=true`, `before`/`after` 시각)·`claim_scope.proven_whole_period_no_change_warranty=false`·`counter_provenance` 4분류(`MEASURED`/`CODE_PATH_BLOCKED`/`DECLARED`/`UNOBSERVED`)·`audit_measured`(`sys.addaudithook`)·POST-01~02 |
| `synthetic_pipeline_r3_review` | R3 · `RI-01~10` · `synthetic-pipeline-trial.json` | R3 교정 경로 단일 흐름(PRE-A 원문→승인→사전검사 17→합성 원장→Supervisor gate+영속 GO 검증→합성 자식→결과 캡처→디스크 재독해 증거→독립 비교→봉인→`VERIFIED`→최종 사전검증→`COMPLETED`→사후 재검증), `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, `comparison.all_match=true`, `synthetic_only=true`·`real_execution=false`·`approval_issued=false`, 실제 진입 영구 차단 |
| `preservation_and_boundaries_review` | 658 보존·경계 | `preservation-comparison.json` 관리상 합계 658엔트리/30,458,985B `changed/missing/added=0/0/0`(기존 598·R1 28·R2 32 각각 identical), `post-validation.json` 658/658 `0/0/0`, `final-validation.json` `all_valid=true`·`issues=[]`, 원본 bridge-01 `SHA256SUMS` 20/20, R1 27/27, R2 31/31, 08:49 KST R1 4파일 덮어쓰기 사고 기록 보존·R3 신규 사고 0건, `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 추가 비용 `$0` |

### 2.6 시험 매트릭스 확인 포인트 (164/164)

- `test-results.json`: **총 164 / PASS 164 / FAIL 0**, `all_pass=true`, `legacy_66_ids_preserved=true`, `legacy_102_ids_preserved=true`, `preserved_130_ids_preserved=true`, `registered_ids_match_plan=true`, 실행 시각 `2026-12-30T13:01:11~13:02:09+09:00`, `output_root_guard.required_arg="--output-root"`·`guard_runs_before_first_write=true`.
- 레거시 66개 식별자 유지: `A-01~06` 6건 · `B-01~13` 13건 · `C-01~12` 12건 · `D-01~14` 14건 · `F-01~07` 7건 · `G-01~08` 8건 · `R-01~05` 5건 · `Z-01` 1건.
- R1 신규 36개(레거시 102 ID 전원 유지): RE-01~06(6) · RB-01~06(6) · RC-01~06(6) · RF-01~08(8) · RI-01~10(10).
- R2 신규 28개: AP-01~08(8) · SG-01~08(8) · EV-01~08(8) · TR-01~04(4).
- **R3 신규 34개**: OUT-01~06(6) · PA-01~05(5) · TS-01~03(3) · GO-01~05(5) · FT-01~06(6) · REC-01~04(4) · DEP-01~03(3) · POST-01~02(2).
- 기존 130개 ID 중 기대값만 갱신한 시험(보고): SG-03(성공 콜백에 실제 원장 기록 요구, 콜백-only는 GO-01), TR-02(계획 총수 130→164), RE-05/RI-09(계획 총수 130→164), TR-04(R3 매니페스트 검증 키). 레거시 ID·의미는 보존.
- 시험 카운터: `real_approval_issued=0`, `real_product_execution_count=0`, `real_pre_a_measurement_count=0`, `l3_applied_count=0`, `original_chmod_count=0`, `network_calls=0`, `synthetic_only=true`, `synthetic_temp_root_cleanup_remaining=0`; 각 카운터 출처는 `counter_provenance`(4분류)와 `audit_measured`(`socket_connect_calls=0`, `chmod_calls=0`, `chmod_protected_calls=0`)에 기재.
- `trace-consistency-check.json`: `plan_equals_results=true`, `results_equals_trace=true`, `expected_total=164`, `results_total=164`, `legacy_66_ids_present=true`, `legacy_102_ids_present=true`, `preserved_130_ids_present=true`, `required_requirement_keys_present=true`, `missing_requirement_keys=[]`, `result_failed_ids=[]`, `all_consistent=true`.
- `requirements-trace.json`: 요구 키 **128개** (`REB3-N01~07`·`REB3-OBS-01~02`·`R3-OUT01~06`·`R3-PA01~05`·`R3-TS01~03`·`R3-GO01~05`·`R3-FT01~06`·`R3-REC01~04`·`R3-DEP01~03`·`R3-POST01~02`·`REB2-*`·`R2-*` 등), 시험 164건 전원 매핑·`all_pass=true`.
- `test-log.txt`: 시험별 PASS/FAIL 로그(18,596B).

### 2.7 경계·미확인·정직 표기 확인

- `approval_issued: false` / `REAL_EXECUTION_LAYER=NOT_READY` / `PRE_A=NOT_RUN` / `EXECUTION=BLOCKED` — 어떤 R3 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- 실제 제품 `663건` = **`NOT_RUN`(0회)**, `ELR1-F07-G1~G5`·`TR-GATE-01~05` = `UNCONFIRMED`(0/5) 상태가 유지되는지 확인해 주세요.
- 운영용 HK 승인 채널 진본성 검증 수단 미연결(`UnconnectedAuthenticityPlugin` 기본 fail-closed) — `ALLOW_REAL_DISPATCH` 생성 0건·`approval_issued=false`가 유지되는지 확인해 주세요.
- `d03_isolated: true`, `d03_mixed: false`, `/workspace/dart` 무변경, 실제 제품 실행 0, 외부 발송·AI 호출 0건, 추가 비용 `$0`.
- **투명 기재 ①(08:49 KST 사고 이력 유지)**: 2026-12-30 08:49 KST R2 초기 시험 실행기가 R1 폴더 4파일을 덮어쓴 사고를 삭제·축소하지 않고 `bridge_output_guard.R2_WRITE_INCIDENT_RECORD`·R3 보고서 §6·이 요청서에 유지했습니다. R1 복원 후 `SHA256SUMS` 27/27 OK, R2 `SHA256SUMS` 31/31 OK, R1·R2·기존 598 모두 전후 동일입니다. **R3 작업 중 보호 대상 쓰기는 0건**(`changed/missing/added=0/0/0`)이며, 가드 시험은 임시 더미 디렉터리와 검사 전용 경로만 사용했습니다(OUT-01~06, subprocess rc 78 확인).
- **투명 기재 ②(658 관측 구간)**: `preservation-comparison.json`의 대조는 `12:58:19~13:02:32 KST`(253초) 시험 구간 전후 두 시점 관측이며, `post-validation.json`은 시험 종료 후 별도 단계(`13:02:33 KST`)의 최종 658 사후 대조입니다. 둘 다 `proven_whole_period_no_change_warranty=false` — 전 작업 기간 연속 무변경 보증이 아닙니다. 658엔트리/30,458,985B는 중복 미제거 관리 집계입니다.
- **투명 기재 ③(시험 기대값 갱신 5건)**: 기존 130개 시험 ID 중 기대값만 갱신 5건(SG-03, TR-02, RE-05, RI-09, TR-04)을 보고서 §4에 명시했습니다. 레거시 ID·의미는 보존합니다.
- **투명 기재 ④(카운터 출처)**: 0 카운터는 일괄 선언값이 아니라 4분류(`MEASURED`/`CODE_PATH_BLOCKED`/`DECLARED`/`UNOBSERVED`)로 출처를 표기했습니다(§2.1 REB3-OBS-02 표).

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 R3 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **교정 범위(R3-A~R3-H)**: R3-A 보호 출력 경로·사고 기록(`REB3-N07`) / R3-B PRE-A 의미 검증(`REB3-N01`) / R3-C HK-D7 시각 계약(`REB3-N02`) / R3-D GO 영속 사건 확인(`REB3-N03`) / R3-E 완료 확정·불확실 상태(`REB3-N04`) / R3-F 실행 후 중간 상태 회복(`REB3-N05`) / R3-G 동결 핀·의존 집합 명시(`REB3-N06`) / R3-H 최종 검사·카운터 증거 분류(`REB3-OBS-01~02`).
- **교정 전 반례 재현**: **9/9 재현** (`pre-fix-counterexamples-r3.json`, 8,895B; R2 32파일 `SHA256SUMS.txt` 31/31 일치·무변경, R1 27/27 일치, `prefix_temp_root_residue=0`).
- **교정 후 전체 시험**: **164/164 PASS · 0 FAIL** (`test-results.json`, 134,086B; `test-log.txt`, 18,596B), 기존 130 ID 전원 보존 + R3 신규 34, 시험 카운터 전부 0(출처 4분류), `synthetic_only=true`.
- **요구 추적**: `requirements-trace.json`(30,195B) 요구 키 128개, 시험 164건 전원 `all_pass=true`; `trace-consistency-check.json`(460B) `all_consistent=true`(계획 164 = 결과 164 = 추적 164, 레거시 102·보존 130 ID 전원, `REB3-N01~07`·`REB3-OBS-01~02`·`R3-OUT/PA/TS/GO/FT/REC/DEP/POST` 요구 키 전원).
- **합성 통합 파이프라인 1회 시험**: `synthetic-pipeline-trial.json`(43,020B) — `mode=SYNTHETIC_TEST`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`, `execution_id=EXEC-SYNTH-TRIAL-R3`, `decision=SYNTHETIC_VALIDATION_PASS`, `completed=true`, `final_state=COMPLETED`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`, 증거 `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, 독립 비교 `all_match=true`, `sealed_receipt`(증거 sha256 `b016d50bd7968bb84f7a5a157e2376e5c197d15c641d0fad79c8fcda56b42eba`, 결과 sha256 `28352c4d6af86f554b3d53c09eac18e4a0c5355ca482b6bfc727ddff873dba6e`, 봉인 영수증 sha256 `ce4b1934f20ef8354fc019f08e920445faf6e781ce2727a38cdf0762057f4ca1`), 샌드박스 종료 후 삭제.
- **보존 검증(658엔트리)**: `preservation-comparison.json`(8,520B) — 기존 598(27,956,627B: 관리상 526 / 역사 51 / 원본 bridge-01 21) + R1 28(1,098,989B) + R2 32(1,403,369B) = **관리상 합계 658엔트리 / 30,458,985B**(중복 미제거), `total_changed=0`·`total_missing=0`·`total_added=0`·`all_identical=true`; `observation_window` 12:58:19~13:02:32 KST(253초), `claim_scope.proven_whole_period_no_change_warranty=false`; `post-validation.json`(5,086B) 별도 단계 최종 658 사후 대조 `658/658`, `0/0/0`, `all_identical=true`(12:58:19~13:02:33 KST); 원본 bridge-01 `SHA256SUMS.txt` 20/20 OK·파일 수 21 유지, R1 `27/27`·파일 수 28 유지, R2 `31/31`·파일 수 32 유지.
- **출력 루트 강제 가드**: 신규 `bridge_output_guard.py`(11,663B) — `--output-root` 필수, 허용 루트 2곳 외 rc 78 hard-fail, `R2_WRITE_INCIDENT_RECORD` 보존.
- **실행 의존성 매니페스트**: `execution-input-manifest.json`(25,029B) — schema `reb.r3.execution-input-manifest.1`, `cb_final_pin_sets` 3집합, R3 AST import closure 9 + 명시 비-AST 3 = 관리 **12파일 / 390,793B**, legacy 4집합 참조 + `covers_r3_execution_dependency_set=false`, 원위치 측정 대상 VERIFICATION_SET 64 / PRE-A 387(21,272,165B) / CB-FINAL `CB_FINAL_TRUST_BASELINE_5`·`CB_FINAL_RUNTIME_MEASURE_5`.
- **최종 검증**: `final-validation.json`(9,093B) — `all_valid=true`, `issues=[]`, 전 파일 UTF-8 텍스트, 임시 잔존 0, 시험 164/164, 원본 20/20, R1 27/27, R2 31/31, 보존 658 동일.
- **원본 체크섬**: `bridge-01-r3/SHA256SUMS.txt`(3,097B) 34항목 `sha256sum -c` **34/34 OK**, 자기 제외 비순환.
- **경계**: `d03_isolated=true`, `d03_mixed=false`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출 0건, 추가 비용 `$0`.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **실제 제품 663건(및 일부) 실행 0회**: R3의 모든 시험은 **합성 검증 + 정적 검증**이며 실제 제품 경로·실 사용자 데이터·실 도메인에 접촉하지 않았습니다.
- **실제 실행 경로 영구 차단**: `run_real_execution_request()`는 `REAL_EXECUTION_LAYER_READY=False` 모듈 상수로 `REAL_EXECUTION_LAYER_NOT_READY` 차단합니다. 운영용 HK 승인 채널 진본성 검증 수단은 아직 HK가 지정·연결하지 않았습니다.
- **실제 경로 승인 미완(`PENDING_HK`)**: EXEC-PRE-R1 제안 경로와 브릿지 승인 슬롯 루트는 승인 전이며 아무것도 생성되지 않았습니다.
- **실제 후보 4종의 `BOUNDED_FILE_WRITE` 상한**: HK가 승인 리소스 한도에서 확정해야 하며 현재는 합성 시험 값(64KiB)만 사용했습니다.
- **교정 전 반례 9건과 164개 시험은 제출자(합성·정적) 실행 기록**이며 Astra 독립 재실행 결과가 아닙니다.
- **보존 검증 범위**: 관측 시점(12:58:19~13:02:32 KST 시험 구간 및 13:02:33 KST 별도 사후 대조) 파일별 SHA-256 동일성과 기존 기록 핀 일치이며, 전 작업 기간 연속 무변경 보증은 아닙니다. 658엔트리/30,458,985B는 중복 미제거 관리 집계입니다.
- **08:49 KST 사고 기록 보존**: R1 폴더 4파일 덮어쓰기 이력과 즉시 바이트 복원, 입증 근거(R1 `SHA256SUMS` 27/27 OK·전후 동일·`pre-fix-counterexamples-r3.json` R1/R2 해시 전건 일치 재확인)를 `R2_WRITE_INCIDENT_RECORD`·보고서 §6·매니페스트·이 요청서에 그대로 유지했습니다. R3 신규 사고 0건입니다.
- **원본 bridge-01 21파일 참조**: 원본 `IAAS-REAL-EXECUTION-BRIDGE-01` 21파일은 공개 게시되어 있지 않습니다. R1 기준선 28파일은 `iaas-bridge-01-r1-pilot-011/`(커밋 `16bcc23daa001e413aee335889c8159c67b05054`)에, R2 기준선 32파일은 `iaas-bridge-01-r2-pilot-012/`(커밋 `344143b46c63f3def206c5ed190008d0cd5a9b26`)에 공개되어 있습니다. 원본이 필요하면 `additional_material_requests`로 요청해 주세요.
- **GitHub 본문 접근 차단 시**: 이 문서·보고서 본문을 raw URL로 읽지 못하면 HK가 게시본 38파일 전체를 담은 **단일 원문 번들**(`all38.zip`, 게시 파일과 바이트 동일)로 병행 전달합니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `d03_mixed: false`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`bridge-01-r3/00-BRIDGE-01-R3-REPORT.md` 바이트 그대로)

# IAAS-REAL-EXECUTION-BRIDGE-01-R3 보고서 — REB3-N01~07 + OBS-01~02 전수 교정, 합성 회귀 164/164, 보존 658 0/0/0

| 구분 | 내용 |
|---|---|
| 문서 성격 | 오프라인 교정·합성 검증 보고서 — 실제 실행 승인·승인 레코드·환경 지정서가 **아니다** |
| 작업 단위 | `IAAS-REAL-EXECUTION-BRIDGE-01-R3` (Astra Handover v14.2 / `Pilot-012` R3 FAIL 지적 반영, 기존 원본·R1·R2 무변경, 실제 실행 0회) |
| 검토 입력 | `/workspace/iaas-interop/inbox/IAAS-BRIDGE-01-R2-PILOT-012-R3/reply-raw.txt` (2,465행, sha256 `497f38a7bb060ee479b93a4d7529c54603bc879b142b7d300ff14fca87f91b2e`, 2026-12-30 10:35:22 KST 기준) |
| 기준선(수정 금지) | R2 `/workspace/downloads/iaas-real-execution-bridge-01-r2/` 32파일 — `SHA256SUMS.txt` **31/31 OK** · R1 28파일 — **27/27 OK** · 원본 bridge-01 21파일 — **20/20 OK** |
| 신규 출력 | `/workspace/downloads/iaas-real-execution-bridge-01-r3/` (임시 `/workspace/.tmp/iaas_bridge_01_r3/` — 종료 후 삭제, 잔존 0) |
| 보호 대상 | 관리상 합계 **658엔트리 / 30,458,985 B** (기존 598 + R1 28 + R2 32) 전후 대조 **changed/missing/added = 0/0/0** |
| 경계 | 실제 HK 승인 레코드 발급 **0** · 실제 제품 663건 실행 **0** · 실제 `PRE-A` 실측 **0** · `L3` 적용 **0** · 원본 `chmod` **0** · 네트워크/SSH/GitHub push/Actions/운영/D-03 접촉 **0** · 추가 비용 **$0** |
| 상태 유지 | `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=False` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `D-03` 완전 분리 |

---

## 0. 핵심 결과

| 항목 | 결과 |
|---|---|
| 기존 130개 시험 ID 보존·통과 | **130/130 PASS** (레거시 66 + R1 36 + R2 28 — ID 전원 유지) |
| R3 신규 시험 | **34/34 PASS** — OUT 6 · PA 5 · TS 3 · GO 5 · FT 6 · REC 4 · DEP 3 · POST 2 |
| 전체 합성 시험 | **164/164 PASS / 0 FAIL** (`test-results.json`, `test-log.txt`, `trace-consistency-check.json` `all_consistent=true`) |
| 교정 전 반례 재현(pre-fix) | **9/9 재현** (`pre-fix-counterexamples-r3.json`) — R2 폴더를 읽기 전용 import/열람, R2 31/31·R1 27/27 해시 일치 |
| 보존 전후 대조(시험 구간) | **658엔트리 / 30,458,985 B** `0/0/0`, 기존 598·R1 28·R2 32 각각 동일 (`preservation-comparison.json`, 관측 12:58:19~13:02:32 KST, 253초) |
| 최종 사후 대조(OBS-01 별도 단계) | `post_validate_r3.py` → `post-validation.json` **658엔트리 `0/0/0`** (시험 단계와 분리된 별도 산출물) |
| 합성 통합 파이프라인 | `synthetic-pipeline-trial.json` `final_state=COMPLETED`, `decision=SYNTHETIC_VALIDATION_PASS`, 증거 `PASS`, `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true` |
| 출력 루트 강제 가드 | 신규 `bridge_output_guard.py` — `--output-root` 필수, 보호 경로·비허용 경로·심볼릭 이탈·prefix 혼동·쓰기 대상 재검사 시 **rc 78 hard-fail**, R2 08:49 사고 기록 보존 |
| 의존성 매니페스트 | `execution-input-manifest.json` — R3 AST closure **9** + 명시 비-AST **3** = 관리 **12파일 / 390,793 B**, CB-FINAL 3집합 분리 |

---

## 1. REB3-N01~07 + OBS-01~02 대응표

| 지적 | 심각도 | 교정 트랙 | 교정 위치 | 신규 시험 |
|---|---|---|---|---|
| REB3-N01 | High | R3-B | `bridge_phase_evidence.py` | PA-01~05 |
| REB3-N02 | Medium | R3-C | `bridge_phase_evidence.py`, `bridge_approval.py` | TS-01~03 |
| REB3-N03 | High | R3-D | `bridge_supervisor.py`, `bridge_pipeline.py` | GO-01~05 |
| REB3-N04 | High | R3-E | `bridge_pipeline.py`, `bridge_ledger.py` | FT-01~06 |
| REB3-N05 | Medium | R3-F | `bridge_ledger.py` | REC-01~04 |
| REB3-N06 | Medium | R3-G | `bridge_dependency_manifest.py`, `execution-input-manifest.json` | DEP-01~03, TR-04 |
| REB3-N07 | High | R3-A | `bridge_output_guard.py`(신규) + 전 실행기·시험 스크립트 | OUT-01~06 |
| REB3-OBS-01 | Medium·비차단 | R3-H | `run_bridge_r3_tests.py` 단계 선언, `post_validate_r3.py`(신규), `post-validation.json` | POST-01 |
| REB3-OBS-02 | Medium·비차단 | R3-H | `run_bridge_r3_tests.py` 감사 훅·`counter_provenance` | POST-02 |

---

## 2. 지적별 교정 상세

### 2.1 REB3-N01 (High) — PRE-A 관측 payload 의미 검증

- `OBSERVATION_REQUIRED_FIELDS = (measurement_source, synthetic_measurement, metric, measured_value, raw_evidence_sha256)` 스키마를 `validate_observation_payload()`로 강제.
- 빈 객체(`PAYLOAD_EMPTY_OBJECT`), 필수 필드 누락(`PAYLOAD_MISSING_REQUIRED_FIELDS`), `null/None/UNOBSERVED/UNKNOWN/N/A/TBD` 등 미관측 sentinel(`MEASURED_VALUE_NULL_UNOBSERVED`, `MEASURED_VALUE_UNOBSERVED_SENTINEL`), 잘못된 타입을 거부.
- 결론(`status=SATISFIED`)과 원시 관측(`observed`)을 분리 — 원시 관측이 스키마를 통과하지 못하면 `CONCLUSION_NOT_SUPPORTED_BY_RAW_EVIDENCE`를 추가한다.
- 합성/실측 출처를 `measurement_source∈{SYNTHETIC_TEST, REAL_IN_PLACE_MEASUREMENT}` + `synthetic_measurement` 일치로 묶고, 한 레코드에 합성·실측이 섞이면 `OBSERVATION_SOURCE_MIXING_SYNTHETIC_AND_REAL_FORBIDDEN`. 레코드에 `observation_source_summary`를 저장·재대조한다.
- digest 재계산이 정상 일치해도 의미가 불충분하면 거부(PA-04: digest_match=true, ok=false).

### 2.2 REB3-N02 (Medium) — 승인·연결·검증 사건 시각 분리

- `bridge_phase_evidence.build_phase_after_approval()` 기본 순서를 **PRE-A(T) → HK-D7 발급(T+15) → 내부 연결 레코드(T+30) → PRE-B(T+45) → DISPATCH(T+60)** 로 고정.
- `stage_order_contract`로 `hk_d7_role=ACTUAL_APPROVAL_ISSUANCE`와 `pre_a_approval_link_role=INTERNAL_BINDING_RECORD_CREATED_AFTER_HK_D7_ISSUANCE`를 명시.
- `bridge_approval.check_phase_order()`의 시간식 교체: 기존 `HK_D7_NOT_BEFORE_LINK`(link ≤ HK-D7)를 **`PRE_A_LINK_NOT_BEFORE_HK_D7`(link ≥ HK-D7)** 로 바꾸고, `PRE_A_LINK_TIME_FIELD_SEMANTICS`·`PRE_A_LINK_REQUIRES_HK_D7_ISSUED`를 추가. `order_proven` 계산에도 반영.
- TS-01에서 5개 시각의 엄격 증가를, TS-02/03에서 link 역전·PRE-B 역전·DISPATCH 역전·HK-D7 역전을 각각 BLOCKED로 검증.

### 2.3 REB3-N03 (High) — GO_SENT 영속 사건 결합 확인

- `bridge_supervisor._run_child_core()`: 콜백이 `{"ok": true}`를 반환해도 곧바로 성공으로 보지 않고 **원장을 재조회**하는 `_verify_persistent_go_record()` 수행. 검증 항목: `state == RUNNING`, `child_pid == 실제 자식 pid`, `dispatch_token == owner_token`, 해당 `execution_id`의 `GO_SENT` 이벤트 존재, 이벤트 detail의 `execution_id`·`child_pid`·`owner_token` 일치.
- 실패 시 `gate_event_record_ok=false`, `execution_uncertain=true`, `auto_rerun_allowed=false`, `mark_uncertain` + 재조회 확인, 결과에 `go_persistent_verification` 상세 기록.
- `bridge_pipeline.on_gate_sent()`의 `GO_SENT` detail에 `execution_id`·`child_pid`·`owner_token`·`approval_sha256`·`command_pin_sha256` 결합.
- 5.5(불확실 상태 기록 자체 실패): `uncertainty_confirmed_in_ledger`가 참일 때만 `explicitly_terminated=true`. 기록 실패 시 `explicitly_terminated=false`, `explicitly_terminated_unconfirmed=true`, `ledger_uncertainty_record_state=UNCERTAINTY_RECORD_NOT_CONFIRMED_IN_LEDGER`(GO-05, `FAULT_GO_SENT_AND_UNCERTAIN_RECORD_FAIL`).
- 기존 SG-03은 성공 케이스에 실제 원장 기록 콜백을 사용하도록 기대값을 갱신(콜백만 ok:true는 GO-01에서 차단 확인).

### 2.4 REB3-N04 (High) — 원장 COMPLETED 전이 순서

- `bridge_pipeline`: `VERIFIED` 전이 후 **9b 최종 사전검증**(원장 무결성, 원장 재조회 state=VERIFIED, 증거·결과·봉인 파일 해시 재계산과 원장 값 일치, command pin/approval/candidate 일치) → 통과 시에만 **9c `complete()`**(결과·봉인 파일 핀을 함께 넘겨 원장 내부에서도 재검증) → **9d 사후 재조회·재검증**.
- `bridge_ledger.complete()`에 `result_path/result_sha256/sealed_receipt_path/sealed_receipt_sha256` 선택 인자를 추가해 전이 전 파일 무결성을 이중 확인.
- 사전검증 실패: 원장은 `VERIFIED` 유지(COMPLETED 전이 없음), `FINAL_VERIFICATION_FAILED` 사건 기록, `recover()`는 `POST_EXECUTION_VERIFIED_FINAL_ACCEPTANCE_UNCONFIRMED` 반환(FT-01 결과 파일 변조, FT-02 봉인 영수증 변조).
- `complete()` 이후 최종 읽기/일관성 검증 실패: 신규 원장 상태 **`FINAL_ACCEPTANCE_UNCONFIRMED`** 로 재개방(`reopen_final_acceptance`, `COMPLETED→FINAL_ACCEPTANCE_UNCONFIRMED`, append-only 사건 `FINAL_ACCEPTANCE_UNCONFIRMED` 유지). `recover()`는 `FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`·`completion_accepted=false`를 반환(FT-03~05).
- 재개방 후에도 승인 재소비·재dispatch·자동 실행 불가(FT-06).
- 원장 스키마 버전 `bridge-1-r3`, 상태 CHECK 제약에 `FINAL_ACCEPTANCE_UNCONFIRMED` 추가.

### 2.5 REB3-N05 (Medium) — 재시작 recover 상태 분류

- `BridgeLedger.recover()`에 전용 분기 추가:
  - `RESULT_CAPTURED` → `POST_EXECUTION_RESULT_CAPTURED_EVIDENCE_REVERIFICATION_ONLY`, `state_class=POST_EXECUTION_INTERMEDIATE`, `execution_occurred=true`, `result_captured=true`, `verified=false`, `evidence_reverification_required=true`, `auto_resume_allowed=false`, `auto_rerun_allowed=false`.
  - `VERIFIED` → `POST_EXECUTION_VERIFIED_FINAL_ACCEPTANCE_UNCONFIRMED`, `state_class=POST_EXECUTION_INTERMEDIATE`, `verified=true`, `completion_accepted=false`, `final_acceptance_reverification_required=true`, 자동 재실행 금지.
  - `FINAL_ACCEPTANCE_UNCONFIRMED` → `FINAL_ACCEPTANCE_UNCONFIRMED_REQUIRES_INDEPENDENT_REVERIFICATION`, `state_class=POST_EXECUTION_FINAL_ACCEPTANCE_UNCONFIRMED`, `completion_accepted=false`, `approval_reuse_allowed=false`.
- REC-01~04로 상태별 분류·상태 불변·승인 재소비/재dispatch 거부를 검증.

### 2.6 REB3-N06 (Medium) — CB-FINAL 5핀 집합과 AST/관리 의존 집합 매핑

- `execution-input-manifest.json`(`reb.r3.execution-input-manifest.1`)에 `cb_final_pin_sets` 신설:
  - `CB_FINAL_TRUST_BASELINE_5` = ex01, iaas_exec_common, ex04, ex06 + `01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-TRUST-CLOSURE.md` (A-01 신뢰 기준).
  - `CB_FINAL_RUNTIME_MEASURE_5` = ex01, iaas_exec_common, ex04, ex06 + `approval-record-v1.1.schema.json` (원위치 동결 측정).
  - `CB_FINAL_UNION_REFERENCE_6` = 합집합 참조(공통 4 + 신뢰 기준만 1 + 원위치 측정만 1). `new_frozen_scope_approved=false` 명시.
- 의존 집합: R3 `bridge_pipeline.py` AST import closure **9파일** + 명시 비-AST **3파일**(`bridge_manifest_verify.py`, `bridge_output_guard.py`, `bridge_test_child.py`) = 관리 **12파일 / 390,793 B**. `managed_set_equals_ast_closure_plus_explicit=true`, `explicit_non_ast_members` 기계 매핑, R2 관계(AST 9 + 명시 2 = 11)도 `r2_dependency_relationship`에 기록.
- DEP-01~03, TR-04로 집합 정의·디스크 해시·재생성 동일성·변조 탐지를 검증.

### 2.7 REB3-N07 (High) — 출력 루트 강제·보호 대상 쓰기 전 차단

- 신규 `bridge_output_guard.py`:
  - `R3_ALLOWED_ROOTS = (/workspace/downloads/iaas-real-execution-bridge-01-r3, /workspace/.tmp/iaas_bridge_01_r3)`만 허용(realpath + 구분자 경계 prefix).
  - `require_cli_output_root()`가 모든 실행기·시험 스크립트의 **첫 쓰기 전** `--output-root`를 파싱·검증, 실패 시 JSON 출력 후 **exit 78**.
  - `check_output_root`: 누락(`OUTPUT_ROOT_REQUIRED`)·상대경로(`OUTPUT_ROOT_NOT_ABSOLUTE`)·보호 경로(`OUTPUT_ROOT_IS_PROTECTED`)·허용 밖(`OUTPUT_ROOT_NOT_ALLOWED`)·prefix 혼동(`OUTPUT_ROOT_PREFIX_CONFUSION`)·심볼릭 이탈(realpath 기준 거부)을 차단.
  - `assert_write_target`/`guarded_write_text`: 개별 쓰기 대상도 보호 경로·output_root 밖·traversal이면 open 전에 거부. 테스트 산출물 4종은 모두 이 경로로 기록.
  - `R2_WRITE_INCIDENT_RECORD`에 2026-12-30 08:49 KST R1 4파일(`test-results.json`, `test-log.txt`, `requirements-trace.json`, `trace-consistency-check.json`) 덮어쓰기 사고를 보존(`original_write_prohibition_complied=false`, `incident_disclosed=true`, `byte_restore_reported=true`, `affected_count=4`).
- `bridge_boundary.BRIDGE_OUT_DIR`/`BRIDGE_TMP_ROOT`를 R3 경로로 교체(보호 목록에 R2·R2 임시 루트 포함).
- OUT-01~06: 유효 루트 허용, 더미 보호 디렉터리(임시)에서의 OUTPUT_ROOT/쓰기 거부, R1/R2//workspace/dart 실경로의 가드 거부(검사만 수행, 쓰기 없음), prefix 혼동 거부, 심볼릭 이탈 거부, `--output-root` 누락·상대·traversal 거부, 가드 쓰기 거부 후 더미 sentinel 바이트 불변·R1 파일 불변·사고 기록 보존을 검증. 스냅샷 스크립트에 보호 경로를 `--output-root`로 넘긴 subprocess가 **rc 78**로 종료함도 확인.

### 2.8 REB3-OBS-01 — 관측 시점 구분

- `run_bridge_r3_tests.py`는 `STAGE_SYNTHETIC_TEST_RUN_ONLY` 단계로 선언하고 `observation_stage_separation`에 "TR-03/R-05 등은 R2/R1 세대 626 관측이며 최종 658 사후 대조가 아님 / 최종 대조는 별도 `post_validate_r3.py` 산출물"을 명시.
- `compare_r3_preservation.py`는 시험 구간(before→after) 관측에 `observation_stage_separation` 필드를 둔다.
- `post_validate_r3.py`가 시험 종료 후 658엔트리를 새로 캡처(`capture_r3_preservation_snapshot.capture_snapshot`)해 before와 파일별 SHA-256 대조, `post-validation.json`(`IAAS_REAL_EXECUTION_BRIDGE_01_R3_FINAL_658_POST_VALIDATION`)을 별도 단계 산출물로 생성. 결과 `658/658`, `0/0/0`, `all_identical=true`(관측 12:58:19~13:02:33 KST).
- `preservation-comparison.json`도 `proven_whole_period_no_change_warranty=false`로 연속 무변경 보증이 아님을 유지.

### 2.9 REB3-OBS-02 — 0 카운터 출처 4분류

`test-results.json`의 `counter_provenance`(4분류 enum: `MEASURED` / `CODE_PATH_BLOCKED` / `DECLARED` / `UNOBSERVED`):

| 카운터 | 값 | 분류 | 근거 |
|---|---:|---|---|
| `real_approval_issued` | 0 | CODE_PATH_BLOCKED | `REAL_EXECUTION_LAYER_READY=False` 하드 상수·ALLOW 도달 불가, 발급 API 없음 |
| `real_product_execution_count` | 0 | CODE_PATH_BLOCKED | `run_real_execution_request` 항상 `execution_started=false`·`execution_count=0` |
| `real_pre_a_measurement_count` | 0 | CODE_PATH_BLOCKED | 실제 PRE-A/L3 호스트 측정 함수 없음(합성 fixture만) |
| `l3_applied_count` | 0 | CODE_PATH_BLOCKED | L3 강제 코드 경로 없음 |
| `original_chmod_count` | 0 | MEASURED | `sys.addaudithook` `os.chmod` 이벤트(보호 루트) 계측 = 0 |
| `network_calls` | 0 | MEASURED | `sys.addaudithook` `socket.connect/connect_ex` = 0 |
| `network_calls_in_child_process` | 0 | DECLARED | 자식 `bridge_test_child.py`는 소켓 import 없는 소형 JSON emitter, 자식 계측 없음 |
| `synthetic_temp_root_cleanup_remaining` | 0 | MEASURED | Z-01 파일시스템 존재 확인 = 0 |
| `independent_host_measurement` | null | UNOBSERVED | 독립 실행자 호스트 실측은 이 프로세스에서 관측 불가 |
| `real_dispatch_allow_results_process_stat` | 0 | MEASURED | `bridge_approval._PROCESS_STATS` 프로세스 전역 카운터 |

---

## 3. 교정 전(pre-fix) 반례 재현 — `pre-fix-counterexamples-r3.json`

R2 폴더(32파일, `SHA256SUMS.txt` 31/31)를 읽기 전용 import/열람해 9건 전부 재현(R1 27/27도 전후 일치, prefix 임시 루트 잔존 0):

| 지적 | R2 관측값 (재현) |
|---|---|
| REB3-N01 | 빈 `observed={}` + digest 재스탬프 → R2 `verify_pre_a_evidence` **ok=true**; R2 기본 observed 키는 `synthetic_measurement,value`뿐(측정 스키마 없음) |
| REB3-N02 | `linked_at_utc`(T+15) < `hk_d7.issued_at_utc`(T+30), 15초 역전인데 R2 `check_phase_order` **ok=true**·`HK_D7_NOT_BEFORE_LINK=true` |
| REB3-N03 | 콜백 `{"ok": true}`만으로 `gate_event_record_ok=true`, `execution_uncertain=false`인데 원장 상태 `DISPATCH_MARKED`, `GO_SENT` 이벤트 0 |
| REB3-N04 | R2 파이프라인 최종 원장 읽기 실패 → 반환 `completed=false`인데 영속 원장 `COMPLETED`, 재시작 recover `ALREADY_COMPLETED_REFUSE_RERUN`; R2 소스에서 `complete()`가 최종 get/파일 재해시보다 앞(인덱스로 확인) |
| REB3-N05 | R2 `recover()`가 `RESULT_CAPTURED`/`VERIFIED`를 `PRE_DISPATCH_STATE:*`로 분류 |
| REB3-N06 | A-01 5핀과 R2 원위치 5핀은 공통 4 + 각 1 차이(trust 문서 vs approval-record 스키마)인데 R2 매니페스트에 집합 ID 없음; AST closure 9 vs 관리 11의 비-AST 2파일 매핑 없음 |
| REB3-N07 | R2 실행기에 `--output-root`/argparse/가드 모듈 없음, 출력 쓰기가 `BRIDGE_R2_DIR` 상수에 하드코딩, R2 보고서에 08:49 R1 4파일 덮어쓰기 공개 기록 존재 |
| REB3-OBS-01 | R2 TR-03은 R2 before만 읽고 R2 after는 읽지 않음, R2 폴더에 post-validation 산출물 없음, `observation_stage_separation` 필드 없음 |
| REB3-OBS-02 | R2 러너에 0 리터럴 6개(`real_approval_issued` 등), R2 `test-results.json`에 `counter_provenance` 없음 |

---

## 4. 교정 후 전체 시험 — 164/164 PASS / 0 FAIL

- 실행: `python3 -I -B -S run_bridge_r3_tests.py --output-root /workspace/downloads/iaas-real-execution-bridge-01-r3` (표준 라이브러리만, 네트워크 0, 샌드박스 `/workspace/.tmp/iaas_bridge_01_r3/` → Z-01 삭제·잔존 0)
- 시각: 2026-12-30 13:01:15 ~ 13:02:09 KST

| 시험군 | 수 | 결과 |
|---|---:|---|
| 기존 원본 (A 6 · B 13 · C 12 · D 14 · F 7 · G 8 · R 5 · Z-01) | 66 | 66 PASS |
| R1 추가 (RE 6 · RB 6 · RC 6 · RF 8 · RI 10) | 36 | 36 PASS |
| R2 추가 (AP 8 · SG 8 · EV 8 · TR 4) | 28 | 28 PASS |
| **기존 130 소계** | **130** | **130 PASS** |
| R3 OUT-01~06 (REB3-N07) | 6 | 6 PASS |
| R3 PA-01~05 (REB3-N01) | 5 | 5 PASS |
| R3 TS-01~03 (REB3-N02) | 3 | 3 PASS |
| R3 GO-01~05 (REB3-N03) | 5 | 5 PASS |
| R3 FT-01~06 (REB3-N04) | 6 | 6 PASS |
| R3 REC-01~04 (REB3-N05) | 4 | 4 PASS |
| R3 DEP-01~03 (REB3-N06) | 3 | 3 PASS |
| R3 POST-01~02 (REB3-OBS-01/02) | 2 | 2 PASS |
| **R3 신규 소계** | **34** | **34 PASS** |
| **전체** | **164** | **164 PASS / 0 FAIL** |

기존 130 ID 중 기대값만 갱신한 시험(보고): SG-03(성공 콜백에 실제 원장 기록 요구, 콜백-only는 GO-01), TR-02(계획 총수 130→164), RE-05/RI-09(계획 총수 130→164), TR-04(R3 매니페스트 검증 키). 레거시 ID·의미는 보존.

---

## 5. 합성 전용 EX-08급 통합 파이프라인 (R3)

단일 흐름: PRE-A 원문(승인 전) → 승인 원문(PRE-A digest) → 사전검사 17 → 합성 원장(REQUESTED→VALIDATED→AUTHORIZED→소비→dispatch) → Supervisor gate(PRE_GO_GATES_VERIFIED → SPAWN_GATE_CONFIRMED → GO → mark_running+GO_SENT → 원장 재조회 영속 검증) → 합성 자식 → 결과 캡처 → 증거 생성·디스크 재독해·재검증 → 독립 비교 → 봉인 영수증 → VERIFIED → 최종 사전검증 → COMPLETED → 사후 재검증.

`synthetic-pipeline-trial.json`:
- `final_state=COMPLETED`, `ledger_states=[REQUESTED, VALIDATED, AUTHORIZED, DISPATCH_MARKED, RUNNING, RESULT_CAPTURED, VERIFIED, COMPLETED]`
- `decision=SYNTHETIC_VALIDATION_PASS`, `synthetic_only=true`, `real_execution=false`, `approval_issued=false`
- `pre_completion_verification.confirmed=true`, `final_acceptance_confirmed=true`
- `supervisor_result.go_persistent_verification.ok=true`
- 증거 `final_trust_verdict=PASS`, `generated_bytes_equal_disk_bytes=true`, `disk_object_revalidated=true`, sha256 `b016d50bd7968bb84f7a5a157e2376e5c197d15c641d0fad79c8fcda56b42eba`, 11,091 B
- 봉인 영수증 sha256 `ce4b1934f20ef8354fc019f08e920445faf6e781ce2727a38cdf0762057f4ca1`, 1,754 B, `readback_confirmed=true`

---

## 6. 보존 검증 (658엔트리) 및 관측 범위

| 집합 | 엔트리 | 바이트 | 전후 동일 |
|---|---:|---:|---|
| 관리상 보존 526 | 526 | 24,682,815 | true |
| 역사 51 (R4 39·EXEC-PRE R1 9·C1 3) | 51 | 2,183,274 | true |
| 원본 bridge-01 | 21 | 1,090,538 | true (SHA256SUMS 20/20) |
| **기존 598** | **598** | **27,956,627** | **true** |
| R1 산출물 | 28 | 1,098,989 | true (27/27) |
| R2 산출물 | 32 | 1,403,369 | true (31/31) |
| **관리상 합계(중복 미제거)** | **658** | **30,458,985** | **changed/missing/added 0/0/0** |

- 시험 구간 관측(`preservation-comparison.json`): 12:58:19~13:02:32 KST(253초), 파일별 SHA-256 동일.
- 최종 사후 대조(`post-validation.json`, OBS-01 별도 단계): 12:58:19~13:02:33 KST, 658엔트리 `0/0/0`, `all_identical=true`.
- `claim_scope.proven_whole_period_no_change_warranty=false` — 두 관측 시점 동일성만 입증.
- R2 08:49 KST R1 4파일 덮어쓰기 사고는 삭제·축소하지 않고 `bridge_output_guard.R2_WRITE_INCIDENT_RECORD`와 본 보고서에 보존. R3 작업 중 보호 대상 쓰기는 0건(0/0/0, 가드 시험은 임시 더미 디렉터리와 검사 전용 경로만 사용).

---

## 7. 산출물 목록 (`/workspace/downloads/iaas-real-execution-bridge-01-r3/`)

| 파일 | 역할 |
|---|---|
| `00-BRIDGE-01-R3-REPORT.md` | 본 보고서 |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외), `sha256sum -c` 전건 OK |
| `bridge_output_guard.py` | **신규** REB3-N07 출력 루트 강제 가드·R2 사고 기록 |
| `bridge_phase_evidence.py` | REB3-N01 관측 스키마·의미 검증, REB3-N02 시간 순서/역할 |
| `bridge_approval.py` | REB3-N02 `PRE_A_LINK_NOT_BEFORE_HK_D7` 시간식·의미 검사 |
| `bridge_supervisor.py` | REB3-N03 영속 RUNNING+GO_SENT 재조회 검증 |
| `bridge_pipeline.py` | REB3-N03 GO_SENT 결합·불확실 기록 구분, REB3-N04 최종 사전검증→COMPLETED→사후재검증/재개방 |
| `bridge_ledger.py` | REB3-N04 `FINAL_ACCEPTANCE_UNCONFIRMED`·`reopen_final_acceptance`·complete 핀 검증, REB3-N05 recover 전용 분류 |
| `bridge_boundary.py` | R3 출력/임시 루트·보호 목록 갱신 |
| `bridge_dependency_manifest.py` | REB3-N06 CB-FINAL 3집합·AST 9/관리 12 매핑 |
| `bridge_evidence.py` · `bridge_command_pins.py` · `bridge_manifest_verify.py` · `bridge_precheck_guard.py` · `bridge_test_child.py` | R2 코드 유지(회귀 기준) |
| `run_bridge_r3_tests.py` | 164 시험 러너(기존 130 + R3 34, `--output-root` 가드, 감사 훅, 카운터 출처) |
| `reproduce_r3_prefix_counterexamples.py` | 교정 전 반례 9건 재현(R2 읽기 전용) |
| `capture_r3_preservation_snapshot.py` / `compare_r3_preservation.py` | 658 스냅샷 캡처·전후 대조 |
| `post_validate_r3.py` | REB3-OBS-01 최종 658 사후 대조(별도 단계) |
| `emit_synthetic_trial_artifact.py` | 합성 통합 1회 시험 산출물 |
| `build_execution_dependency_manifest.py` | 의존성 매니페스트 빌더·자기검증 |
| `finalize_r3_validation.py` | 최종 검증 |
| `execution-input-manifest.json` | R3 의존성 매니페스트 |
| `pre-fix-counterexamples-r3.json` | 교정 전 반례 9/9 |
| `synthetic-pipeline-trial.json` | 합성 통합 시험 |
| `preservation-before.json` / `preservation-after.json` / `preservation-comparison.json` | 658 전후 스냅샷·대조 |
| `post-validation.json` | 최종 658 사후 대조(별도) |
| `test-results.json` / `test-log.txt` / `requirements-trace.json` / `trace-consistency-check.json` | 시험 원시 결과·로그·추적표·정합성 |
| `final-validation.json` | 최종 검증 결과 |

---

## 8. 절대 제약 준수 확인

| 제약 | 결과 |
|---|---|
| 기존 보존본 658엔트리 수정·삭제 금지 | 준수 — changed/missing/added 0/0/0, 기존 598·R1 28·R2 32 각각 identical |
| R1 28파일 / R2 32파일 / 원본 bridge-01 21파일 변경 금지 | 준수 — SHA256SUMS 27/27 · 31/31 · 20/20 OK |
| 실제 제품 663건 실행 0 | 준수 — `real_product_execution_count=0` (CODE_PATH_BLOCKED) |
| 실제 HK 승인 레코드 발급 0 | 준수 — `approval_issued=false`, `real_dispatch_allow_results=0` |
| 실제 PRE-A 실측·L3 적용·원본 chmod 0 | 준수 — 각 카운터 0 (분류·근거는 2.9) |
| `rhk103/dart`·`rhk103/DART-` 쓰기/푸시 금지 | 준수 — GitHub/네트워크 접촉 0 |
| D-03 자료 혼합 금지 | 준수 — 접근·혼합 없음 |
| 임시 폴더 종료 시 삭제 | 준수 — `.tmp/iaas_bridge_01_r3*` 잔존 0 |
| 추가 비용 | $0 (표준 라이브러리만) |
| 출력 루트 강제·보호 대상 쓰기 전 차단 | 준수 — 신규 가드 + 반례 시험 OUT-01~06 |

---

## 9. 남은 한계 — 다음 단계 (자동 승격 금지)

1. 실제 HK 승인 채널 진본성 검증 수단 미연결 — 기본 플러그인 fail-closed, 실제 수단은 HK 지정·연결 필요.
2. `REAL_EXECUTION_LAYER_READY=False` · `PRE_A=NOT_RUN` · `EXECUTION=BLOCKED` · `approval_issued=false` 유지 — 실제 실행 진입 하드 차단.
3. 실제 경로 승인 미완(`PENDING_HK`) — EXEC-PRE-R1 제안 경로·승인 슬롯 루트는 승인 전이며 아무것도 생성되지 않았다.
4. 실제 후보 4종 `BOUNDED_FILE_WRITE` 상한은 HK 확정 필요(현재 합성 64KiB).
5. Astra 독립 재실행 0 — 본 제출은 자체 실행 결과이며 독립 재실행·호스트 재측정은 Astra 몫.
6. 실제 663건 실행·PRE-A 실측·L3 실측은 별도 HK 승인·실행자·환경 확정 후에만 진행한다.
7. 관측 범위는 두 시점(before/after·사후 관측) 파일별 SHA-256 동일성이며 전 작업 기간 연속 무변경 보증이 아니다.

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② 지적 9건(`REB3-N01`~`REB3-N07`+`REB3-OBS-01`+`REB3-OBS-02`) 재판정 표(항목·판정·근거·확인 파일·행·수치), ③ R3-A~R3-H 트랙별 확인 결과, ④ 164개 시험(기존 130 + R3 신규 34 OUT/PA/TS/GO/FT/REC/DEP/POST) 재검증 결과(통과 확인·미흡 항목), ⑤ 교정 전 반례 9/9 재현 타당성 확인, ⑥ R3 합성 EX-08급 통합 파이프라인·RI-01~10 검토 결과, ⑦ 10개 핵심 검토 항목(`focus_reviews`)별 검토 결과, ⑧ 보존 658엔트리 `0/0/0`·관측 범위(시험 구간/별도 사후 대조)·08:49 KST 사고 기록 보존 및 R3 신규 사고 0건·경계(`d03_isolated`, `/workspace/dart` 무변경, 실제 663건 `NOT_RUN`, `approval_issued=false`) 확인, ⑨ 원문 코드·JSON 대조 근거(파일:행 인용), ⑩ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑪ 미확인·경계 표기 검토, ⑫ 권고 조치를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-BRIDGE-01-R3-PILOT-013"`
- `pilot_id`: `"IAAS-BRIDGE-01-R3-PILOT-013"`
- `work_unit`: `"IAAS-REAL-EXECUTION-BRIDGE-01-R3"`
- `in_reply_to`: `"IAAS-REAL-EXECUTION-BRIDGE-01"`
- `reply_to_message_id`: `"MSG-51a3ec2f71d81efc3fb066a6ecbf60a3"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `4` (BRIDGE-01 스레드 — Handover v14.2 `FAIL` 이후 R3 재검토 라운드)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(R3 교정이 요구를 충족·결함 해소) / `"FAIL"`(미흡·결함 잔존) / `"BLOCK"`(파일을 읽지 못함 — GitHub 본문 접근 차단 시)
- `rationale`: 전체 판정 이유 1문장 이상
- `finding_reassessment`: **9개 항목** 배열 — `REB3-N01`~`REB3-N07` + `REB3-OBS-01` + `REB3-OBS-02`. 각 원소: `{"id": "REB3-N01", "verdict": "CLOSED|PARTIAL|OPEN|NOT_VERIFIED", "summary": "재판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `test_verification`: 객체 하나 — `{"total": 164, "verified_pass": <int>, "verified_fail": <int>, "failed_test_ids": [<실패 시험 id>], "preserved_130_ids_preserved": <bool>, "summary": "...", "evidence_ref": "..."}` (164 시험 재검증 집계)
- `pre_fix_repro_verification`: 객체 하나 — `{"total": 9, "verified_reproduced": <int>, "failed_repro_ids": [<재현 안 된 id>], "summary": "...", "evidence_ref": "..."}` (교정 전 반례 9건 재현 확인)
- `focus_reviews`: 객체 하나에 아래 **10개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `output_guard_and_incident_record_review`, `pre_a_observation_semantics_review`, `approval_link_time_contract_review`, `go_persistent_record_review`, `completion_final_acceptance_review`, `post_execution_recovery_review`, `frozen_pins_dependency_set_review`, `observation_stage_and_counter_provenance_review`, `synthetic_pipeline_r3_review`, `preservation_and_boundaries_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `bridge-01-r3/00-BRIDGE-01-R3-REPORT.md`, `bridge-01-r3/test-results.json`, `bridge-01-r3/bridge_output_guard.py`, `bridge-01-r3/bridge_phase_evidence.py`, `bridge-01-r3/bridge_approval.py`, `bridge-01-r3/bridge_supervisor.py`, `bridge-01-r3/bridge_pipeline.py`, `bridge-01-r3/bridge_ledger.py`, `bridge-01-r3/bridge_dependency_manifest.py`, `bridge-01-r3/execution-input-manifest.json`, `bridge-01-r3/pre-fix-counterexamples-r3.json`, `bridge-01-r3/synthetic-pipeline-trial.json`, `bridge-01-r3/preservation-comparison.json`, `bridge-01-r3/post-validation.json` 등). 최소한 `REQUEST`와 `bridge-01-r3/00-BRIDGE-01-R3-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-30T05:00:00Z`)
- (권장, 선택) `track_review`(R3-A~R3-H), `recommended_disposition`, `verification_scope`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-BRIDGE-01-R3-PILOT-013",
  "pilot_id": "IAAS-BRIDGE-01-R3-PILOT-013",
  "work_unit": "IAAS-REAL-EXECUTION-BRIDGE-01-R3",
  "in_reply_to": "IAAS-REAL-EXECUTION-BRIDGE-01",
  "reply_to_message_id": "MSG-51a3ec2f71d81efc3fb066a6ecbf60a3",
  "round": 4,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "finding_reassessment": [
    {"id": "REB3-N01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB3-N02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB3-N03", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB3-N04", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB3-N05", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB3-N06", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB3-N07", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB3-OBS-01", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."},
    {"id": "REB3-OBS-02", "verdict": "CLOSED", "summary": "...", "evidence_ref": "..."}
  ],
  "test_verification": {
    "total": 164,
    "verified_pass": 164,
    "verified_fail": 0,
    "failed_test_ids": [],
    "preserved_130_ids_preserved": true,
    "summary": "...",
    "evidence_ref": "..."
  },
  "pre_fix_repro_verification": {
    "total": 9,
    "verified_reproduced": 9,
    "failed_repro_ids": [],
    "summary": "...",
    "evidence_ref": "..."
  },
  "focus_reviews": {
    "output_guard_and_incident_record_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "pre_a_observation_semantics_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "approval_link_time_contract_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "go_persistent_record_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "completion_final_acceptance_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "post_execution_recovery_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "frozen_pins_dependency_set_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "observation_stage_and_counter_provenance_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "synthetic_pipeline_r3_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "preservation_and_boundaries_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "bridge-01-r3/00-BRIDGE-01-R3-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-30T05:00:00Z"
}
```

> GitHub 본문 접근이 차단되어(`verdict: "BLOCK"`) HK의 단일 원문 번들(`all38.zip` 등) 병행 전달분으로 검토를 진행한 경우에도 같은 형식으로 회신해 주시고, `rationale`에 어떤 경로로 파일을 수신했는지 적어 주세요.
