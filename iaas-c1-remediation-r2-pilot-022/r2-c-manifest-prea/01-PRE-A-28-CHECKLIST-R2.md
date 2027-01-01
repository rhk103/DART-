# 01 — C1 R2-C 보완형 `PRE-A` 28개 전제조건 체크리스트 (R2-C)

| 구분 | 내용 |
|---|---|
| 문서 성격 | **R2-C 설계 체크리스트 초안 — HK·Astra 검토용**. 승인 기록·PRE-A 증거 레코드 아님 |
| 승인 단위(제안) | `IAAS-C1-REMEDIATION-DESIGN-01-R2` (R2-C 범위: C1R1-N06 · C1R1-N09) |
| 기준 시각 | 2026-12-31T15:47:56+09:00 |
| 기준선 | `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS` · `IAAS-C1-REVIEW-V139` C1 `PARTIAL` · Pilot-021 Round 2 `FAIL`(C1R1-N01~N09) · R1 체크리스트에서 R2-C 해당 항목만 수정 |
| 정의 출처 | `EXEC-02-R1` `gates-matrix.json` `PRE-A` 28개 · BRIDGE-01 `bridge_phase_evidence.py` `PRE_A_ITEMS`(28, 35,017 B `23a1e0b5…`)와 ID·순서 완전 일치 |
| 현재 상태 | `PRE_A=NOT_RUN` · `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=false` · `EXECUTION=BLOCKED` · 실제 663건 `NOT_RUN` |
| 요약 | 28항목 = `VERIFIED_READONLY` **4** · `NOT_RUN` **24** · PRE-A `SATISFIED` **0** · 전 항목 `blocks_dispatch=true` · 담당 실행자 17 / HK 7 / Astra 4 |

> **R2-C 변경 핵심**
> - `C1R1-N09`: **#01에서 legacy 직접 호출을 제거**했다. 측정은 `c1_precheck_runner.py`가 시작하고, 동결 `readonly_precheck.py` 호출은 runner 내부에서만 일어나며 `--out`·`--probe-dir`는 전용 일회성 scratch로만 향한다. 최종 결과는 `c1_output_guard.py`가 승인 결과 슬롯에 독점 생성한다.
> - 의미 불변조건 4종: `PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER=true` · `DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT=false` · `RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH=true` · `FINAL_RESULT_CREATOR_IS_C1_GUARD=true`
> - `C1R1-N06`: #06 경로 레이아웃 승인 범위에 precheck 일회성 scratch(`/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/`)를 추가하고, 445 입력 목적지 절대경로를 `/workspace/...`로 전수 정정한 manifest(`execution-input-manifest.json`)를 참조한다.
> - 나머지 26개 항목의 ID·순서·상태·담당·HK 결정 참조는 R1과 동일하다. R2-A/R2-B 소관 변경은 이 문서에 포함하지 않는다.

## 1. 28항목 요약표

| # | Item ID | Gate | 측정 방법(요약) | 기대 값/의미 | 실패 시 중단 조건 | 주담당 | HK 결정 | 현재 상태 |
|---:|---|---|---|---|---|---|---|---|
| 1 | `ELR1-F07-G1-PR-01` | `ELR1-F07-G1` 동결 원본 무변경 | C1 precheck runner(c1_precheck_runner.py)가 승인된 PRE-A 측정을 시작한다. (1) runner가 새 실행 단위의 일회성 scratch를 만들고 기존 동결 precheck의 `--out`을 전용 일회성 scratch /workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json 로, `--probe-dir`를 전용 disposable probe /workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/probe 로 지정한다. 두 경로는 사전 비어 있고 승인 결과 슬롯·보호 원본과 분리된다. (2) 동결 /workspace/downloads/iaas-independent-execution-readiness-01/readonly_precheck.py 호출은 runner 내부에서만(서브프로세스) 일어난다. readonly_precheck.py는 수정하지 않는다(16,851 B 5b853875…). 승인 결과 슬롯으로 향하는 직접 호출은 금지한다(0건). (3) 원본 361+26 재계산은 기존 동결 검증 기능을 그대로 쓴다. runner가 raw JSON을 읽어 expected/measured aggregate 2종·changed/missing/size_mismatch/added_in_watched_dirs 계약을 검증한다. (4) 최종 결과 JSON은 C1 output guard(c1_output_guard.py)가 승인 결과 슬롯에 O_CREAT\|O_EXCL\|O_NOFOLLOW + FD 재검증으로 독점 생성한다. (5) 원자료(raw) 파일 해시와 최종 결과 파일 해시를 C1 evidence record로 기록한다. 측정 시각·hostname(runner)·python 버전·argv·raw_exit_code를 기록한다. 의미 불변조건: PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER=true · DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT=false · RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH=true · FINAL_RESULT_CREATOR_IS_C1_GUARD=true. | 361 aggregate = fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3 · 26 aggregate = e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319 · changed/missing/added = 0 · raw는 전용 일회성 scratch에만 생성 · 최종 결과는 C1 output guard가 승인 결과 슬롯에 독점 생성 · raw/최종 파일 해시·측정 메타데이터 기록 완비. 의미 불변조건 4종 참. | 불일치 또는 측정 불가 상태이면 dispatch 중단(실행 0)하고 차이 목록을 HK·Astra 에 보고. 승인 결과 슬롯에 대한 legacy 직접 호출, scratch 밖 쓰기, C1 output guard 외의 최종 결과 생성이 확인되면 즉시 중단. | 실행자 | HK-D1 | **NOT_RUN** |
| 2 | `ELR1-F07-G1-PR-02` | `ELR1-F07-G1` 동결 원본 무변경 | C1 runner(ubuntu-24.04) capability probe(승인된 최소 1 job ≤10분): `id`·`uname -a`·`sudo -n true`·`unshare -m true`·`sudo mount --bind -o ro <더미> <더미마운트>`·`unshare -n true`·`chattr +i`·`docker --version`·`/tmp` 마운트 상태를 명령·출력·오류와 함께 기록. 결과를 `support_possibility` 축에 `SUPPORTED_MEASURED` 또는 `UNSUPPORTED_MEASURED`로만 기록(강제 입증 아님). | 실행자 호스트에서 L3(read-only bind-mount) 가능 여부의 명령·출력·오류 실측 기록. 가능 → L3 채택 계획 / 불가 → `UNSUPPORTED_MEASURED`(HK-D3 위험 수용 근거, 0·PASS 승격 금지). | 실측 자체를 하지 않으면 G1 PRE 미충족으로 dispatch 중단. `UNSUPPORTED_MEASURED` 는 중단 사유가 아니라 HK 결정 ③(위험 수용 여부)로 넘기는 근거. | 실행자 | HK-D3 | **NOT_RUN** |
| 3 | `ELR1-F07-G1-PR-03` | `ELR1-F07-G1` 동결 원본 무변경 | L1 채택 시에만: 361+26 파일의 원래 `st_mode`(및 소유자 uid) 스냅샷 JSON 기록 → `chmod a-w` → write 비트 0 확인 → 실행 창 종료/중단 시 원래 모드 원복 → 재해시 동일 확인. 미채택 시 `NOT_APPLICABLE_CONDITION_NOT_MET` 근거 기록. | 스냅샷 기록 후 `chmod a-w` 적용·write 비트 0 실측·원복 후 재해시 동일. 스냅샷 없는 chmod 금지. | 스냅샷 미기록 상태에서 chmod 를 시도하면 즉시 중단. 원복 실패 시 실행 중단·즉시 복구 절차·HK 보고. | 실행자 | HK-D3 | **NOT_RUN** |
| 4 | `ELR1-F07-G1-PR-04` | `ELR1-F07-G1` 동결 원본 무변경 | 래퍼 2종 SHA-256 재산출(E2E `3f5ba558…` 130,842 B / Mailbox `e4319d90…` 139,209 B)과 L2 audit-hook 쓰기 거부 자기시험/로그 확인. | 래퍼 2종 SHA가 핀과 일치하고 L2 audit-hook 쓰기 거부가 활성임을 자기시험/로그로 확인. | 핀 불일치(RR-42 계약) 또는 hook 비활성 확인 시 dispatch 중단(기존 승인 후보 사용 불가). | 실행자 | HK-D4 | **NOT_RUN** |
| 5 | `ELR1-F07-G1-PR-05` | `ELR1-F07-G1` 동결 원본 무변경 | 정적 기록 대조: `gates-matrix.json`의 `exec_pre_n03_l3_states`·`os_readonly_enforcement` 및 R4 후보 `os_readonly_enforcement`에서 `l0_l1_l2_equivalent_to_l3=false`, `l0_l1_l2_defense_in_depth_only=true`, 초기 3축(`support_possibility=UNCONFIRMED`·`actual_enforcement=UNCONFIRMED`·`risk_acceptance=NOT_DECIDED`) 확인. 자동 승격 기록 0 확인. | L0+L1+L2를 L3로 자동 승격한 곳 0. `l0_l1_l2_equivalent_to_l3=false`, `l0_l1_l2_defense_in_depth_only=true` 유지. `os_readonly_enforcement`는 5상태 모델의 별도 축으로만 전이하며 초기 상태는 UNCONFIRMED. | 자동 승격 또는 근거 없는 OS 강제 PASS 표시가 보이면 `OS_ENFORCEMENT_CLAIM_BLOCKED` 로 판정 무효·중단. | Astra | HK-D3 | **VERIFIED_READONLY** |
| 6 | `ELR1-F07-G2-PR-01` | `ELR1-F07-G2` 전용 출력 위치 확정 | HK 승인 기록(HK-D2 결정) 확인: 승인 카드/레코드 참조에 C1 경로 레이아웃(§2.2 매핑표 — runner `/workspace` 재현, 원장 위치는 GitHub `ledger/v1`로 대체) 명시. 또한 C1 precheck 일회성 scratch(`/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json` 및 `.../probe`)를 승인 경로 레이아웃에 포함하고, 445 입력 목적지 절대경로는 정정 manifest(`execution-input-manifest.json`, destination=`/workspace/...`)를 따른다. | HK의 경로 레이아웃 승인 기록 존재: `/workspace/.tmp/iaas_real_exec_02/`, `/workspace/downloads/iaas-real-exec-02/`, 원장 위치(권고 `/workspace/iaas-executor-ledger/` — C1은 GitHub `ledger/v1`로 개정). · C1 precheck 일회성 scratch `/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/` | 미승인 상태이면 dispatch 차단. 승인 없이 경로를 만들거나 쓰지 않음. | HK | HK-D2 | **NOT_RUN** |
| 7 | `ELR1-F07-G2-PR-02` | `ELR1-F07-G2` 전용 출력 위치 확정 | C1 runner prepare 후 승인 슬롯이 비어 있음(또는 미존재)·권한 초기화 완료·기존 파일 0 확인. prepare가 슬롯을 만들지 않았음을 기록. | 승인 슬롯 비어 있음·권한 확인 완료·기존 파일 0(덮어쓰기 금지 O_EXCL). | 슬롯이 비어 있지 않거나 기존 파일이 있으면 실행 전 차단(삭제 0). | 실행자 | HK-D2 | **NOT_RUN** |
| 8 | `ELR1-F07-G2-PR-03` | `ELR1-F07-G2` 전용 출력 위치 확정 | 4후보 확정 argv를 R4 후보 `approved_paths_proposed.exact_slots`와 `resolve()` 기준 완전 일치 대조(타 후보 슬롯·이전 트랙·금지 루트 0). | 4후보 확정 argv가 exact_slots와 완전 일치(불일치 exit 64·쓰기 0). | 하나라도 다르면 exit 64·쓰기 0 으로 차단, 실행 중단. | 실행자 | HK-D2 | **NOT_RUN** |
| 9 | `ELR1-F07-G2-PR-04` | `ELR1-F07-G2` 전용 출력 위치 확정 | 래퍼 2종 pre-refusal 자기시험: 기본 경로 미지정 또는 승인 밖 경로 지정 시 exit 64·쓰기 0 확인. | 기본 경로 미지정·승인 밖 경로 지정 시 래퍼 pre-refusal EXIT 64·쓰기 0 자기시험 통과. | 차단이 작동하지 않으면 dispatch 중단. | 실행자 | — | **NOT_RUN** |
| 10 | `ELR1-F07-G3-PR-01` | `ELR1-F07-G3` 109개 ID 전수 확보 | HK 승인 기록(HK-D4) 확인: E2E 래퍼 `0.5.0-r4`(130,842 B, `3f5ba558…`)·Mailbox 래퍼 `0.4.0-r4`(139,209 B, `e4319d90…`) 승인 + SHA-256 핀 고정. | HK의 래퍼 2종 승인·핀 고정 기록 존재(미승인·핀 불일치 시 dispatch 차단). | 미승인 또는 핀 불일치 시 dispatch 차단. | HK | HK-D4 | **NOT_RUN** |
| 11 | `ELR1-F07-G3-PR-02` | `ELR1-F07-G3` 109개 ID 전수 확보 | 동결 소스 핀(E2E 4파일·Mailbox 2파일)과 기대 ID 핀(E2E 109 `046e48f5…`·Mailbox 130 `6a14509b…`) 대조 + 래퍼 PRE 검증 exit 78 미발생 확인. | 동결 소스 핀·기대 ID 핀 대조 일치, 래퍼 PRE 검증 exit 78 미발생. | 불일치 시 래퍼 PRE 검증 exit 78 로 dispatch 중단. | 실행자 | HK-D4 | **NOT_RUN** |
| 12 | `ELR1-F07-G3-PR-03` | `ELR1-F07-G3` 109개 ID 전수 확보 | 정책 remap `temp_area.root` 1필드 사본 계약 기록 확인 + 합성 RR-01~76(포함 RR-01~44) 결과 대조. | 정책 remap이 `temp_area.root` 1필드 사본 계약임이 확인되고 합성 RR 검증 완료 기록 대조. | 계약 위반(2필드 이상 변경 등) 확인 시 dispatch 중단. | 실행자 | HK-D4 | **NOT_RUN** |
| 13 | `ELR1-F07-G4-PR-01` | `ELR1-F07-G4` readback 검증 보존 | 래퍼·경로가 readback 코드 경로를 우회하지 않음의 정적 추적(Astra) — 우회 0 기록. | 래퍼·경로가 readback 코드 경로를 우회하지 않음 정적 추적 결과 우회 0. | 우회가 발견되면 dispatch 차단. | Astra | — | **NOT_RUN** |
| 14 | `ELR1-F07-G4-PR-02` | `ELR1-F07-G4` readback 검증 보존 | HK 승인 기록 확인: `--no-out` 금지 계약 및 Adapter 최종 성공 계약(stdout `artifact_readback_ok`·`results[]` 128·`artifact_bytes`·integrity 재계산). | HK가 계약을 승인한 기록 존재(미승인 시 dispatch 차단). | 미승인 시 dispatch 차단. | HK | HK-D4 | **NOT_RUN** |
| 15 | `ELR1-F07-G4-PR-03` | `ELR1-F07-G4` readback 검증 보존 | 기록 대조: R4 후보 `targets[0].result_capture`(mode `STDOUT_JSON_CAPTURE`, `raw_result_array_key=checks`, `detail_source=stdout JSON checks[] (296 rows)`, `source_results_sha256=f5add676…`, command `-I -B -S`) 및 EXEC-02-R1 계획 §5.4 Runtime 행 확인. | Runtime stdout 원문 바이트 캡처·재검증 계약이 기록으로 확인됨(실행 시 재검증은 IN_EXEC). | 미확인 시 dispatch 차단. | 실행자 | — | **VERIFIED_READONLY** |
| 16 | `ELR1-F07-G5-PR-01` | `ELR1-F07-G5` 이전 의존성 고정 | HK 승인 기록(HK-D5) 확인: 이전 의존성 26파일 보호 범위 승인(`legacy-26-dependencies.json`, 26파일/1,822,768 B, aggregate `e9591cc2…`). | HK의 26파일 보호 범위 승인 기록 존재(미승인 시 dispatch 차단). | 미승인 시 dispatch 차단. | HK | HK-D1, HK-D5 | **NOT_RUN** |
| 17 | `ELR1-F07-G5-PR-02` | `ELR1-F07-G5` 이전 의존성 고정 | C1 runner prepare 후 26파일 SHA-256 재산출 → aggregate `e9591cc2…` 대조. | PRE_EXEC 26파일 SHA-256 대조 aggregate `e9591cc2…` 일치. | 불일치 시 dispatch 중단. | 실행자 | HK-D5 | **NOT_RUN** |
| 18 | `TR-GATE-01-PR-01` | `TR-GATE-01` 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 | HK-D6 결정 기록 + 실행자 독립성 증빙: org People(HK 1)·collaborator 0·Pickle App 미설치(재확인)·워크플로 트리거 주체(HK)·run identity(`run_id`·`run_attempt`·`workflow_ref@commit`·`triggering_actor`)·OIDC claims를 기록. | 개발자와 분리된 실행자(주체·호스트·계정)가 지정·증빙 기록됨. | 미지정·미증빙 시 dispatch 차단. | HK | HK-D6 | **NOT_RUN** |
| 19 | `TR-GATE-01-PR-02` | `TR-GATE-01` 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 | C1 runner capability probe에서 hostname·uname·uid·sudo 가능 여부·마운트/네임스페이스·권한 경계 실측 기록. | 실행 호스트·계정·권한 경계 실측 기록. | 경계가 불명확하면 dispatch 차단. | 실행자 | HK-D6 | **NOT_RUN** |
| 20 | `TR-GATE-01-PR-03` | `TR-GATE-01` 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 | C1 runner prepare 후 112+30파일 SHA-256 독립 재산출(대응 aggregate 대조). | 실행 전 112+30파일 SHA-256 재산출 값이 기준선 핀과 일치(112=`708d637b…`, 30=`773f7a6f…`). | 불일치 시 dispatch 차단. | 실행자 | HK-D1 | **NOT_RUN** |
| 21 | `TR-GATE-02-PR-02` | `TR-GATE-02` 승인 단일사용·영속성·다중 실행자 원자성 | HK 승인 기록 확인(원장 영속 위치). | 원장 영속 위치(비임시)를 승인한 기록 존재(권고 `/workspace/iaas-executor-ledger/` — C1은 GitHub `ledger/v1`로 개정). | 미승인 시 dispatch 차단. | HK | HK-D2, HK-D6 | **NOT_RUN** |
| 22 | `TR-GATE-02-PR-03` | `TR-GATE-02` 승인 단일사용·영속성·다중 실행자 원자성 | 합성 원장 시험 결과 대조: BRIDGE-01 R8.1 `test-results.json` 244/244 PASS 중 원장 시험(C-01~C-12, RC-01~RC-06) 항목 확인 + R4 RR-01~76 결과. | 합성 원장 시험(단일사용·동시 1승자·재시작 생존·fail-closed·재초기화 거부·트리거 차단·6프로세스 경쟁) 결과 대조·기록. | 불일치·미확인 시 dispatch 차단. | Astra | HK-D6 | **VERIFIED_READONLY** |
| 23 | `TR-GATE-03-PR-01` | `TR-GATE-03` 실제 시간·CPU·메모리·비용 관측 | 템플릿 기준선·설정 확인: `exec-02-r1-approval-package.json` `resource_and_cost_ceiling.template_resource_limits` 값 대조 및 R4 후보 한도 기록 확인. C1 runner의 supervisor/워크플로 timeout·자원 한도 집행 설정 실측은 별도. | 관측 기능·자원 한도 집행 설정 확인(템플릿 기준선: synthetic 300s·job 600s·cpu 1000m·mem 536,870,912 B·processes 64·temp 30파일/50,000,000 B·자동 재시도 0·additional_charge 0). 최종 한도 값은 HK-D7 발급 레코드에서 확정. | 설정 미확인 시 dispatch 차단. | 실행자 | — | **VERIFIED_READONLY** |
| 24 | `TR-GATE-03-PR-02` | `TR-GATE-03` 실제 시간·CPU·메모리·비용 관측 | 합성 관측으로 계측기(wall/CPU/RSS/임시 용량) 검증 기록 확인. | 합성 관측으로 계측기 검증 기록 존재(미검증 시 dispatch 차단). | 미검증 시 dispatch 차단. | 실행자 | — | **NOT_RUN** |
| 25 | `TR-GATE-04-PR-01` | `TR-GATE-04` 실제 Mailbox 저장소 내구성·원자성 | PRE-A 정적·설계 확인(실행 전): (1) 실제 Mailbox 후보가 사용할 저장 경로 — R4 `approved_paths_proposed.exact_slots`의 `mailbox_track_c`=`/workspace/.tmp/iaas_real_exec_02/mailbox/track_c`(저널·증거 슬롯) 및 `mailbox_state_dir`=`/workspace/.tmp/iaas_real_exec_02/mailbox_collector_state`; 결과 슬롯 `mailbox_results`·`mailbox_trace`·`mailbox_manifest`는 `/workspace/downloads/iaas-real-exec-02/results/mailbox/`. (2) 시험용 격리 파일시스템·데이터베이스 — Mailbox v0.13은 로컬 JSONL 저널 + 증거 슬롯(별도 DB 없음, 운영 PostgreSQL 범위 밖)이며, C1에서는 VM 내 동일 호스트 파일시스템의 실행별 1회용 `track_c` 슬롯만 사용하고 이전 실행·타 후보 슬롯을 재사용하지 않는다. (3) 원자성 시험 조건 — 기존 정상 증거 V1 보존, V2 별도 임시 슬롯(`.next`) `flush+fsync+read-back` 후 `os.replace()`, 갱신 중단·가드 거부·부분 쓰기·torn tail·`recovery_id` addendum 멱등. (4) 재시작 조건 — 같은 VM 안에서 자식 프로세스 SIGKILL 후 재오픈·복구 1회 적용·동일 재오픈 3회 무변경. (5) ENOSPC 시험 대상·안전 범위 — C1 전용 격리 scratch(`/workspace/.tmp/iaas_real_exec_02/mailbox/track_c` 등)만 대상; 보호 원본·`/workspace/downloads`·`/tmp`·타 후보 슬롯 대상 0; 실제 디스크 고갈 유발이 불가·금지이면 `fault_inject` 예외 주입과 제한 용량 더미로 대체하고 '실제 ENOSPC 미실측'을 명시. (6) 실제 후보와 합성 fixture의 차이 — R4 `fixtures/synth_mailbox/durable_mailbox.py` 3,650 B는 collector 자기시험용 최소 fixture이고, 실제 후보는 `iaas-mailbox-offline-v013/durable_mailbox.py` 120,432 B(`834fbcba…`)이다; 합성 fixture 결과를 실제 후보 내구성 충족으로 대체하지 않는다. (7) VM 소실과 프로세스 재시작의 차이 — 프로세스 재시작은 동일 VM 디스크의 저널로 복구 가능하나, GitHub-hosted VM 소실 시 VM 내부 `track_c`·저널·증거 슬롯은 함께 소멸한다; C1의 Mailbox 내구성 범위는 '동일 VM 프로세스 재시작'이며 'VM 소실을 넘는 Mailbox 상태 영속'은 C1 범위 밖(미제공)으로 명시한다. | 다음 7개 항목이 기록으로 확인됨: ① 실제 Mailbox 저장 경로 2종 + 출력 슬롯 3종(exact_slots 일치) ② 격리 파일시스템(실행별 1회용 track_c, DB 없음·JSONL) ③ 원자성 시험 조건(V1 보존·V2 임시 슬롯·fsync·read-back·os.replace·torn tail·addendum 멱등) ④ 재시작 조건(SIGKILL 후 재오픈·복구 1회) ⑤ ENOSPC 시험 대상·안전 범위(격리 scratch 한정, 실제 ENOSPC 미실측이면 명시) ⑥ 실제 후보(v0.13 120,432 B `834fbcba…`)와 합성 fixture(3,650 B) 구분 ⑦ VM 소실≠프로세스 재시작 구분(VM 소실 시 Mailbox 상태 소멸, C1 범위 밖). GitHub 승인 원장(`iaas-evidence` `ledger/v1`) 시험은 이 항목의 검증 대상이 아니다. | 설계·위치 중 하나라도 미확인이거나 GitHub 승인 원장 시험으로 대체된 경우 dispatch 차단(실행 0). | 실행자 | — | **NOT_RUN** |
| 26 | `TR-GATE-04-PR-02` | `TR-GATE-04` 실제 Mailbox 저장소 내구성·원자성 | PRE-A 범위 확인(Astra 주담당, 실행자 병행): (1) 기존 Mailbox v0.13의 합성 내구성 검증 범위 — `iaas-mailbox-offline-v013/00-MAILBOX-OFFLINE-REPORT.md` §⑪·§⑬의 B1-01~06(기존 증거 보존·원자 교체·손상+tail 개방 거부·addendum 멱등·반복 재오픈) 및 v0.12 회귀 시험 결과 대조. (2) 기존 MBL 잔여 항목 — MBL-04(ENOSPC·flush/fsync 실패 등 OS 수준 장애, 디렉터리 fsync 미검증), MBL-05(`ACKED` 상태와 실제 HK 승인 권한의 분리, 정책 문서 단계), MBL-06(원문 라벨 'MBL-04~06 잔여'에만 존재; 로컬 문서에서 세부 정의 미확인 → 미확인 유지). (3) 실제 C1에서 재현할 내구성 반례 — 갱신 도중 SIGKILL(V1 또는 완성 V2 보존), 손상 증거+복구 가능 tail 동시 존재 시 개방 거부(`RECOVERY_EVIDENCE_CORRUPT`), 동일 `recovery_id` 재개 addendum 중복 0, 정상 복구 후 3회 재오픈 무변경, 가드 거부 시 기존 증거 바이트 불변. (4) 기존 Track B 한계 — Track B-R1은 읽기 전용 재판정으로 실제 저장소 내구성을 대체할 수 없다. (5) 합성 시험이 실제 저장소 검증을 대체하지 못하는 이유 — 합성은 `fault_inject` 예외·SIGKILL 모사이며 실제 디스크 고갈·실제 fsync 실패·전원 손실을 재현하지 않는다; 실제 C1 IN_EXEC(TR-GATE-04-IN-01)에서 실제 후보 저장 경로 대상 계측이 별도로 필요하다. (6) GitHub 승인 원장 CAS·재초기화·모호 실패 시험은 이 항목 대상이 아니며 #21·#22 및 C1 원장 사전 계약(LC-01~15)으로 이동. | 다음이 기록으로 확인됨: ① Mailbox v0.13 합성 내구성 검증 범위(B1-01~06·v0.12 회귀, 제출 보고 기준 PASS) ② 잔여 한계 MBL-04(실 ENOSPC/fsync 미검증)·MBL-05(ACKED↔HK 승인권한 분리 정책 단계)·MBL-06(세부 미확인) ③ C1 IN_EXEC에서 재현할 내구성 반례 목록 ④ Track B-R1 읽기 전용 재판정 대체 불가 ⑤ 합성 시험≠실제 저장소 검증 구분 ⑥ GitHub 승인 원장 시험 분리 확인. '합성 PASS'를 '실제 Mailbox 저장소 내구성 충족'으로 승격하지 않는다. | 범위·한계 미확인, 합성→실제 승격, 또는 GitHub 원장 시험으로 대체된 경우 dispatch 차단(실행 0). | Astra | — | **NOT_RUN** |
| 27 | `TR-GATE-05-PR-02` | `TR-GATE-05` 실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성 | 실제 인증·권한 경계 독립 확인: 워크플로 토큰 scope·org/repo 권한·secret 접근 범위·App 설치 권한 실측 기록. | 실제 인증·권한 경계 독립 확인 기록. | 미확인 시 dispatch 차단. | 실행자 | HK-D6 | **NOT_RUN** |
| 28 | `TR-GATE-05-PR-03` | `TR-GATE-05` 실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성 | 개발자/실행자 권한 분리 확인·기록(HK-D6): org 멤버십·collaborator·App 설치·저장소 권한·워크플로 트리거 권한. | 개발자/실행자 권한 분리가 확인·기록됨(분리 미확인 시 dispatch 차단). | 분리 미확인 시 dispatch 차단. | HK | HK-D6 | **NOT_RUN** |

## 2. 항목별 상세

### 01. `ELR1-F07-G1-PR-01` — C1 precheck runner(c1_precheck_runner.py) 경유로 361+26 전수 SHA-256 재산출 대조(기준선 fddf421e…/e9591cc2…) — legacy 직접 호출 금지

- **Gate**: `ELR1-F07-G1` 동결 원본 무변경 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: HK-D1
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: C1 precheck runner(c1_precheck_runner.py)가 승인된 PRE-A 측정을 시작한다. (1) runner가 새 실행 단위의 일회성 scratch를 만들고 기존 동결 precheck의 `--out`을 전용 일회성 scratch /workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json 로, `--probe-dir`를 전용 disposable probe /workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/probe 로 지정한다. 두 경로는 사전 비어 있고 승인 결과 슬롯·보호 원본과 분리된다. (2) 동결 /workspace/downloads/iaas-independent-execution-readiness-01/readonly_precheck.py 호출은 runner 내부에서만(서브프로세스) 일어난다. readonly_precheck.py는 수정하지 않는다(16,851 B 5b853875…). 승인 결과 슬롯으로 향하는 직접 호출은 금지한다(0건). (3) 원본 361+26 재계산은 기존 동결 검증 기능을 그대로 쓴다. runner가 raw JSON을 읽어 expected/measured aggregate 2종·changed/missing/size_mismatch/added_in_watched_dirs 계약을 검증한다. (4) 최종 결과 JSON은 C1 output guard(c1_output_guard.py)가 승인 결과 슬롯에 O_CREAT|O_EXCL|O_NOFOLLOW + FD 재검증으로 독점 생성한다. (5) 원자료(raw) 파일 해시와 최종 결과 파일 해시를 C1 evidence record로 기록한다. 측정 시각·hostname(runner)·python 버전·argv·raw_exit_code를 기록한다. 의미 불변조건: PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER=true · DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT=false · RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH=true · FINAL_RESULT_CREATOR_IS_C1_GUARD=true.
- **기대 값/의미**: 361 aggregate = fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3 · 26 aggregate = e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319 · changed/missing/added = 0 · raw는 전용 일회성 scratch에만 생성 · 최종 결과는 C1 output guard가 승인 결과 슬롯에 독점 생성 · raw/최종 파일 해시·측정 메타데이터 기록 완비. 의미 불변조건 4종 참.
- **실패 시 중단 조건**: 불일치 또는 측정 불가 상태이면 dispatch 중단(실행 0)하고 차이 목록을 HK·Astra 에 보고. 승인 결과 슬롯에 대한 legacy 직접 호출, scratch 밖 쓰기, C1 output guard 외의 최종 결과 생성이 확인되면 즉시 중단.
- **롤백·복구**: 해당 없음(읽기 전용 관측). 단, 일회성 scratch 정리 상태는 runner가 관찰·기록(probe_dir_cleanup_observed)하며, 정리 미확인 상태에서 추가 삭제를 하지 않고 승인 슬롯·보호 원본은 자동 삭제하지 않는다.
- **C1 보완 관련**: R2-C(C1R1-N09): R1 #01 measurement_method에 남아 있던 legacy direct 호출(승인 슬롯을 --out으로 전달)을 제거했다. c1_precheck_runner.py 경유 · 일회성 scratch · C1 output guard 독점 생성 경계로 교체. 동결 readonly_precheck.py 무수정(5b853875…). 로컬 예비 재산출은 일치하나 이는 C1 PRE-A 실측 기록이 아니다.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_01_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`
- **읽기 전용 예비 관찰(2026-12-31, C1 실측 아님)**: 2026-12-31 로컬 읽기 전용 재산출(전용 스크립트, 파일 쓰기 0): 361/361 일치 changed 0 missing 0 aggregate=fddf421e… / 26/26 일치 changed 0 missing 0 aggregate=e9591cc2…
- **의미 불변조건**: `PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER=true` · `DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT=false` · `RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH=true` · `FINAL_RESULT_CREATOR_IS_C1_GUARD=true`
- **단계별 호출 경계**:
  1. 승인된 측정 시작 — C1 precheck runner (c1_precheck_runner.py)
  2. 기존 동결 precheck 호출 — runner 내부 한정 (subprocess python3.12 -I -B -S)
  3. 기존 --out — 전용 일회성 scratch /workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json
  4. 기존 --probe-dir — 전용 disposable probe /workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/probe
  5. 원본 361+26 재계산 — 기존 동결 검증 기능 (readonly_precheck.py 무수정)
  6. 결과 형식·내용 검증 — C1 precheck runner
  7. 최종 결과 생성 — C1 output guard (c1_output_guard.py) 승인 결과 슬롯 독점 생성
  8. 원자료 및 최종 결과 해시 — C1 evidence record

### 02. `ELR1-F07-G1-PR-02` — 실행자 호스트 L3(read-only bind-mount) 가능성 실측(불가 시 UNSUPPORTED_MEASURED 로 기록)

- **Gate**: `ELR1-F07-G1` 동결 원본 무변경 · **주담당**: 실행자 · **병행**: Astra, HK(결정 ③) · **HK 결정**: HK-D3
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: C1 runner(ubuntu-24.04) capability probe(승인된 최소 1 job ≤10분): `id`·`uname -a`·`sudo -n true`·`unshare -m true`·`sudo mount --bind -o ro <더미> <더미마운트>`·`unshare -n true`·`chattr +i`·`docker --version`·`/tmp` 마운트 상태를 명령·출력·오류와 함께 기록. 결과를 `support_possibility` 축에 `SUPPORTED_MEASURED` 또는 `UNSUPPORTED_MEASURED`로만 기록(강제 입증 아님).
- **기대 값/의미**: 실행자 호스트에서 L3(read-only bind-mount) 가능 여부의 명령·출력·오류 실측 기록. 가능 → L3 채택 계획 / 불가 → `UNSUPPORTED_MEASURED`(HK-D3 위험 수용 근거, 0·PASS 승격 금지).
- **실패 시 중단 조건**: 실측 자체를 하지 않으면 G1 PRE 미충족으로 dispatch 중단. `UNSUPPORTED_MEASURED` 는 중단 사유가 아니라 HK 결정 ③(위험 수용 여부)로 넘기는 근거.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 = GitHub-hosted `ubuntu-24.04` runner. 후보 수단: `sudo mount --bind -o ro`, `unshare -m` 마운트 네임스페이스, `chattr +i`, Docker `-v :ro`. 모두 미실측(`UNCONFIRMED`).
- **BRIDGE-01 관측 계약**: metric `pre_a_item_02_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 03. `ELR1-F07-G1-PR-03` — L1 채택 시 원래 모드(st_mode) 스냅샷 기록 후 chmod a-w 적용·write 비트 0 확인

- **Gate**: `ELR1-F07-G1` 동결 원본 무변경 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: HK-D3
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: L1 채택 시에만: 361+26 파일의 원래 `st_mode`(및 소유자 uid) 스냅샷 JSON 기록 → `chmod a-w` → write 비트 0 확인 → 실행 창 종료/중단 시 원래 모드 원복 → 재해시 동일 확인. 미채택 시 `NOT_APPLICABLE_CONDITION_NOT_MET` 근거 기록.
- **기대 값/의미**: 스냅샷 기록 후 `chmod a-w` 적용·write 비트 0 실측·원복 후 재해시 동일. 스냅샷 없는 chmod 금지.
- **실패 시 중단 조건**: 스냅샷 미기록 상태에서 chmod 를 시도하면 즉시 중단. 원복 실패 시 실행 중단·즉시 복구 절차·HK 보고.
- **롤백·복구**: 실행 창 종료 시 또는 중단 시 원래 st_mode 로 원복하고 재해시 동일 확인(G1-PO-02).
- **C1 보완 관련**: C1 runner의 파일 소유자는 runner 계정(uid 1000이 아닐 가능성) — 스냅샷·소유자 uid 재측정 포함.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_03_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 04. `ELR1-F07-G1-PR-04` — 래퍼 L2 audit-hook 쓰기 거부 활성 확인(E2E·Mailbox 래퍼 frozen_write_violations=0 설계)

- **Gate**: `ELR1-F07-G1` 동결 원본 무변경 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: HK-D4
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 래퍼 2종 SHA-256 재산출(E2E `3f5ba558…` 130,842 B / Mailbox `e4319d90…` 139,209 B)과 L2 audit-hook 쓰기 거부 자기시험/로그 확인.
- **기대 값/의미**: 래퍼 2종 SHA가 핀과 일치하고 L2 audit-hook 쓰기 거부가 활성임을 자기시험/로그로 확인.
- **실패 시 중단 조건**: 핀 불일치(RR-42 계약) 또는 hook 비활성 확인 시 dispatch 중단(기존 승인 후보 사용 불가).
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 runner prepare 후 래퍼 해시 재확인 + L2 자기시험 실행. 로컬 해시는 핀과 일치 확인(읽기 전용).
- **BRIDGE-01 관측 계약**: metric `pre_a_item_04_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`
- **읽기 전용 예비 관찰(2026-12-31, C1 실측 아님)**: 2026-12-31 로컬 sha256sum: E2E 3f5ba558a491d77b5b36f08b7d1a2fb28dafa48de8f95f73b915f351246ce21e(130,842 B) 일치 / Mailbox e4319d90a8810a9e3530f935d2969288e2df9ca1a94d996cd129668f5e2a8e86(139,209 B) 일치. L2 자기시험 미실행.

### 05. `ELR1-F07-G1-PR-05` — OBS-01: L0+L1+L2 를 L3 동등으로 자동 인정하지 않음 · OS 강제 미실측은 UNCONFIRMED 유지

- **Gate**: `ELR1-F07-G1` 동결 원본 무변경 · **주담당**: Astra · **병행**: HK · **HK 결정**: HK-D3
- **현재 상태**: **VERIFIED_READONLY** (로컬 동결 문서·JSON 정적 기록 대조만(호스트 실측 아님). 최종 판정 권위는 Astra·HK.)
- **측정 방법**: 정적 기록 대조: `gates-matrix.json`의 `exec_pre_n03_l3_states`·`os_readonly_enforcement` 및 R4 후보 `os_readonly_enforcement`에서 `l0_l1_l2_equivalent_to_l3=false`, `l0_l1_l2_defense_in_depth_only=true`, 초기 3축(`support_possibility=UNCONFIRMED`·`actual_enforcement=UNCONFIRMED`·`risk_acceptance=NOT_DECIDED`) 확인. 자동 승격 기록 0 확인.
- **기대 값/의미**: L0+L1+L2를 L3로 자동 승격한 곳 0. `l0_l1_l2_equivalent_to_l3=false`, `l0_l1_l2_defense_in_depth_only=true` 유지. `os_readonly_enforcement`는 5상태 모델의 별도 축으로만 전이하며 초기 상태는 UNCONFIRMED.
- **실패 시 중단 조건**: 자동 승격 또는 근거 없는 OS 강제 PASS 표시가 보이면 `OS_ENFORCEMENT_CLAIM_BLOCKED` 로 판정 무효·중단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1에서도 동일 불변조건 유지. C1 부록 L3 5상태 기록은 같은 축(`support_possibility`/`actual_enforcement`/`risk_acceptance`)을 쓴다.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_05_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 06. `ELR1-F07-G2-PR-01` — hk 가 경로 레이아웃 승인(/workspace/.tmp/iaas_real_exec_02/, /workspace/downloads/iaas-real-exec-02/, 원장 위치)

- **Gate**: `ELR1-F07-G2` 전용 출력 위치 확정 · **주담당**: HK · **병행**: Astra · **HK 결정**: HK-D2
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: HK 승인 기록(HK-D2 결정) 확인: 승인 카드/레코드 참조에 C1 경로 레이아웃(§2.2 매핑표 — runner `/workspace` 재현, 원장 위치는 GitHub `ledger/v1`로 대체) 명시. 또한 C1 precheck 일회성 scratch(`/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json` 및 `.../probe`)를 승인 경로 레이아웃에 포함하고, 445 입력 목적지 절대경로는 정정 manifest(`execution-input-manifest.json`, destination=`/workspace/...`)를 따른다.
- **기대 값/의미**: HK의 경로 레이아웃 승인 기록 존재: `/workspace/.tmp/iaas_real_exec_02/`, `/workspace/downloads/iaas-real-exec-02/`, 원장 위치(권고 `/workspace/iaas-executor-ledger/` — C1은 GitHub `ledger/v1`로 개정). · C1 precheck 일회성 scratch `/workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/`
- **실패 시 중단 조건**: 미승인 상태이면 dispatch 차단. 승인 없이 경로를 만들거나 쓰지 않음.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 보완형은 원장을 runner 밖 `iaas-evidence` `ledger/v1`로 옮기므로 HK-D2 결정의 C1 개정이 필요하다(§2.1·§2.2·02-HK-DECISION-GATE). R2-C(C1R1-N06·N09): precheck 일회성 scratch 경로를 경로 레이아웃 승인 범위에 추가하고, 445 입력 목적지 절대경로를 `/workspace/...`로 전수 정정한 manifest를 참조한다.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_06_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 07. `ELR1-F07-G2-PR-02` — 빈 디렉터리·권한 초기화 및 기존 파일 덮어쓰기 금지 확인

- **Gate**: `ELR1-F07-G2` 전용 출력 위치 확정 · **주담당**: 실행자 · **병행**: — · **HK 결정**: HK-D2
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: C1 runner prepare 후 승인 슬롯이 비어 있음(또는 미존재)·권한 초기화 완료·기존 파일 0 확인. prepare가 슬롯을 만들지 않았음을 기록.
- **기대 값/의미**: 승인 슬롯 비어 있음·권한 확인 완료·기존 파일 0(덮어쓰기 금지 O_EXCL).
- **실패 시 중단 조건**: 슬롯이 비어 있지 않거나 기존 파일이 있으면 실행 전 차단(삭제 0).
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: 일회성 runner VM은 새 VM이라 슬롯이 신규이나, prepare 단계가 슬롯을 미리 만들지 않음을 확인한다.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_07_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 08. `ELR1-F07-G2-PR-03` — 후보별 확정 argv 가 전용 경로만 가리킴 확인(Runtime candidate 위치 인자·Adapter --out/--sandbox·Mailbox 래퍼 --results/--trace/--track-c·E2E 래퍼 4경로)

- **Gate**: `ELR1-F07-G2` 전용 출력 위치 확정 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: HK-D2
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 4후보 확정 argv를 R4 후보 `approved_paths_proposed.exact_slots`와 `resolve()` 기준 완전 일치 대조(타 후보 슬롯·이전 트랙·금지 루트 0).
- **기대 값/의미**: 4후보 확정 argv가 exact_slots와 완전 일치(불일치 exit 64·쓰기 0).
- **실패 시 중단 조건**: 하나라도 다르면 exit 64·쓰기 0 으로 차단, 실행 중단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 runner에서도 동일 절대경로 문자열을 재현하므로 argv 변경 0. runner 전용 추가 경로 없음(원장만 호스트 밖).
- **BRIDGE-01 관측 계약**: metric `pre_a_item_08_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`
- **읽기 전용 예비 관찰(2026-12-31, C1 실측 아님)**: EXEC-02-R1 계획 §6의 4후보 argv가 R4 후보 exact_slots와 문자열상 일치함을 문서 대조 확인(명령 실제 조립·실행 대조는 미수행).

### 09. `ELR1-F07-G2-PR-04` — 기본 경로 미지정 차단 확인(래퍼 pre-refusal EXIT 64)

- **Gate**: `ELR1-F07-G2` 전용 출력 위치 확정 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: —
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 래퍼 2종 pre-refusal 자기시험: 기본 경로 미지정 또는 승인 밖 경로 지정 시 exit 64·쓰기 0 확인.
- **기대 값/의미**: 기본 경로 미지정·승인 밖 경로 지정 시 래퍼 pre-refusal EXIT 64·쓰기 0 자기시험 통과.
- **실패 시 중단 조건**: 차단이 작동하지 않으면 dispatch 중단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 runner prepare 후 동일 자기시험.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_09_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 10. `ELR1-F07-G3-PR-01` — hk 가 E2E 래퍼 0.5.0-r4·Mailbox 래퍼 0.4.0-r4 승인 + SHA-256 핀 고정

- **Gate**: `ELR1-F07-G3` 109개 ID 전수 확보 · **주담당**: HK · **병행**: Astra · **HK 결정**: HK-D4
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: HK 승인 기록(HK-D4) 확인: E2E 래퍼 `0.5.0-r4`(130,842 B, `3f5ba558…`)·Mailbox 래퍼 `0.4.0-r4`(139,209 B, `e4319d90…`) 승인 + SHA-256 핀 고정.
- **기대 값/의미**: HK의 래퍼 2종 승인·핀 고정 기록 존재(미승인·핀 불일치 시 dispatch 차단).
- **실패 시 중단 조건**: 미승인 또는 핀 불일치 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1에서도 래퍼 바이트 무수정(핀 동일).
- **BRIDGE-01 관측 계약**: metric `pre_a_item_10_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 11. `ELR1-F07-G3-PR-02` — 동결 소스 핀(E2E 4파일·Mailbox 2파일)과 기대 ID 109·130 핀 대조(PRE 검증, 실패 시 exit 78)

- **Gate**: `ELR1-F07-G3` 109개 ID 전수 확보 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: HK-D4
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 동결 소스 핀(E2E 4파일·Mailbox 2파일)과 기대 ID 핀(E2E 109 `046e48f5…`·Mailbox 130 `6a14509b…`) 대조 + 래퍼 PRE 검증 exit 78 미발생 확인.
- **기대 값/의미**: 동결 소스 핀·기대 ID 핀 대조 일치, 래퍼 PRE 검증 exit 78 미발생.
- **실패 시 중단 조건**: 불일치 시 래퍼 PRE 검증 exit 78 로 dispatch 중단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 runner prepare 후 래퍼 PRE 검증 실행. 로컬 기대 ID 파일 해시는 일치 확인.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_11_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`
- **읽기 전용 예비 관찰(2026-12-31, C1 실측 아님)**: 2026-12-31 로컬: mailbox_130_expected_ids.json sha256 481368b0…(1,640 B)·expected-test-ids.json sha256 11aeed55…(66,614 B) 일치. 래퍼 PRE 검증 exit 78 시험은 미실행.

### 12. `ELR1-F07-G3-PR-03` — 정책 remap 1필드(temp_area.root) 사본 계약·합성 RR-01~44 검증 완료 확인

- **Gate**: `ELR1-F07-G3` 109개 ID 전수 확보 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: HK-D4
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 정책 remap `temp_area.root` 1필드 사본 계약 기록 확인 + 합성 RR-01~76(포함 RR-01~44) 결과 대조.
- **기대 값/의미**: 정책 remap이 `temp_area.root` 1필드 사본 계약임이 확인되고 합성 RR 검증 완료 기록 대조.
- **실패 시 중단 조건**: 계약 위반(2필드 이상 변경 등) 확인 시 dispatch 중단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 runner는 기존 경로 재현이므로 remap 계약 변경 없음. 로컬 RR 결과 76/76 PASS 확인. remap 1필드 계약 문서는 별도 확인 필요.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_12_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`
- **읽기 전용 예비 관찰(2026-12-31, C1 실측 아님)**: rr-01-76-results.json summary: total 76 · pass 76 · fail 0 · parity_status PASS (로컬 읽기 전용 확인).

### 13. `ELR1-F07-G4-PR-01` — 래퍼·경로가 readback 코드 경로를 우회하지 않음 정적 확인(R1)

- **Gate**: `ELR1-F07-G4` readback 검증 보존 · **주담당**: Astra · **병행**: HK · **HK 결정**: —
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 래퍼·경로가 readback 코드 경로를 우회하지 않음의 정적 추적(Astra) — 우회 0 기록.
- **기대 값/의미**: 래퍼·경로가 readback 코드 경로를 우회하지 않음 정적 추적 결과 우회 0.
- **실패 시 중단 조건**: 우회가 발견되면 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1의 prepare·guard·ledger 어댑터도 동일 정적 추적 대상.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_13_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 14. `ELR1-F07-G4-PR-02` — --no-out 금지 계약 및 Adapter 최종 성공 계약(stdout artifact_readback_ok·results[] 128·artifact_bytes·무결성 재계산) 승인

- **Gate**: `ELR1-F07-G4` readback 검증 보존 · **주담당**: HK · **병행**: — · **HK 결정**: HK-D4
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: HK 승인 기록 확인: `--no-out` 금지 계약 및 Adapter 최종 성공 계약(stdout `artifact_readback_ok`·`results[]` 128·`artifact_bytes`·integrity 재계산).
- **기대 값/의미**: HK가 계약을 승인한 기록 존재(미승인 시 dispatch 차단).
- **실패 시 중단 조건**: 미승인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1에서도 동일 계약(변경 없음).
- **BRIDGE-01 관측 계약**: metric `pre_a_item_14_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 15. `ELR1-F07-G4-PR-03` — Runtime stdout 원문 바이트 캡처·재검증 계약 확인

- **Gate**: `ELR1-F07-G4` readback 검증 보존 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: —
- **현재 상태**: **VERIFIED_READONLY** (로컬 동결 후보 JSON·계획 문서의 계약 기록 대조만. IN_EXEC 재검증은 별도.)
- **측정 방법**: 기록 대조: R4 후보 `targets[0].result_capture`(mode `STDOUT_JSON_CAPTURE`, `raw_result_array_key=checks`, `detail_source=stdout JSON checks[] (296 rows)`, `source_results_sha256=f5add676…`, command `-I -B -S`) 및 EXEC-02-R1 계획 §5.4 Runtime 행 확인.
- **기대 값/의미**: Runtime stdout 원문 바이트 캡처·재검증 계약이 기록으로 확인됨(실행 시 재검증은 IN_EXEC).
- **실패 시 중단 조건**: 미확인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 runner에서도 동일 캡처·재검증 계약 적용(stdout 원문을 `runtime-test-results.json`으로 영속 후 재검증).
- **BRIDGE-01 관측 계약**: metric `pre_a_item_15_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 16. `ELR1-F07-G5-PR-01` — hk 가 26파일 보호 범위 승인(legacy-26-dependencies.json, 26/1,822,768B, aggregate e9591cc2…)

- **Gate**: `ELR1-F07-G5` 이전 의존성 고정 · **주담당**: HK · **병행**: Astra · **HK 결정**: HK-D1, HK-D5
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: HK 승인 기록(HK-D5) 확인: 이전 의존성 26파일 보호 범위 승인(`legacy-26-dependencies.json`, 26파일/1,822,768 B, aggregate `e9591cc2…`).
- **기대 값/의미**: HK의 26파일 보호 범위 승인 기록 존재(미승인 시 dispatch 차단).
- **실패 시 중단 조건**: 미승인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1에서도 변경 없음.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_16_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 17. `ELR1-F07-G5-PR-02` — PRE_EXEC 26파일 SHA-256 대조 일치

- **Gate**: `ELR1-F07-G5` 이전 의존성 고정 · **주담당**: 실행자 · **병행**: — · **HK 결정**: HK-D5
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: C1 runner prepare 후 26파일 SHA-256 재산출 → aggregate `e9591cc2…` 대조.
- **기대 값/의미**: PRE_EXEC 26파일 SHA-256 대조 aggregate `e9591cc2…` 일치.
- **실패 시 중단 조건**: 불일치 시 dispatch 중단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 runner에서 재산출. 로컬 예비 재산출은 일치 확인.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_17_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`
- **읽기 전용 예비 관찰(2026-12-31, C1 실측 아님)**: 2026-12-31 로컬 읽기 전용 재산출: 26/26 일치, changed 0, missing 0, aggregate=e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319 (1,822,768 B).

### 18. `TR-GATE-01-PR-01` — 실행자 신원·독립성 증빙

- **Gate**: `TR-GATE-01` 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 · **주담당**: HK · **병행**: 실행자, Astra · **HK 결정**: HK-D6
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: HK-D6 결정 기록 + 실행자 독립성 증빙: org People(HK 1)·collaborator 0·Pickle App 미설치(재확인)·워크플로 트리거 주체(HK)·run identity(`run_id`·`run_attempt`·`workflow_ref@commit`·`triggering_actor`)·OIDC claims를 기록.
- **기대 값/의미**: 개발자와 분리된 실행자(주체·호스트·계정)가 지정·증빙 기록됨.
- **실패 시 중단 조건**: 미지정·미증빙 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 실행자 = HK 트리거 GitHub Actions workflow on `rhk103-iaas-lab/iaas-sim`, GitHub-hosted `ubuntu-24.04` 일회성 VM. 증빙은 §2.3 참조.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_18_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 19. `TR-GATE-01-PR-02` — 실행 호스트·권한 경계 확인

- **Gate**: `TR-GATE-01` 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: HK-D6
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: C1 runner capability probe에서 hostname·uname·uid·sudo 가능 여부·마운트/네임스페이스·권한 경계 실측 기록.
- **기대 값/의미**: 실행 호스트·계정·권한 경계 실측 기록.
- **실패 시 중단 조건**: 경계가 불명확하면 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 = GitHub-hosted runner. 실측 항목: uid(1001 추정), sudo, `/workspace` 생성 가능 여부, 마운트·네임스페이스.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_19_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 20. `TR-GATE-01-PR-03` — 실행 전 112+30파일 SHA-256 독립 재산출

- **Gate**: `TR-GATE-01` 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: HK-D1
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: C1 runner prepare 후 112+30파일 SHA-256 독립 재산출(대응 aggregate 대조).
- **기대 값/의미**: 실행 전 112+30파일 SHA-256 재산출 값이 기준선 핀과 일치(112=`708d637b…`, 30=`773f7a6f…`).
- **실패 시 중단 조건**: 불일치 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 runner에서 독립 재산출. 로컬 예비 재산출은 일치 확인.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_20_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`
- **읽기 전용 예비 관찰(2026-12-31, C1 실측 아님)**: 2026-12-31 로컬 읽기 전용 재산출: FROZEN_112 112/112 aggregate=708d637b… 일치(12,050,981 B), V100_30 30/30 aggregate=773f7a6f… 일치(533,408 B).

### 21. `TR-GATE-02-PR-02` — 원장 영속 위치(비임시) 승인

- **Gate**: `TR-GATE-02` 승인 단일사용·영속성·다중 실행자 원자성 · **주담당**: HK · **병행**: — · **HK 결정**: HK-D2, HK-D6
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: HK 승인 기록 확인(원장 영속 위치).
- **기대 값/의미**: 원장 영속 위치(비임시)를 승인한 기록 존재(권고 `/workspace/iaas-executor-ledger/` — C1은 GitHub `ledger/v1`로 개정).
- **실패 시 중단 조건**: 미승인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1은 `/workspace/iaas-executor-ledger/`를 runner에 만들지 않는다. 영속 위치는 `rhk103-iaas-lab/iaas-evidence` `ledger/v1` 브랜치(권장 L-A). HK-D2/D6 개정 결정 필요.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_21_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 22. `TR-GATE-02-PR-03` — 합성 원장 시험 결과 대조

- **Gate**: `TR-GATE-02` 승인 단일사용·영속성·다중 실행자 원자성 · **주담당**: Astra · **병행**: 실행자 · **HK 결정**: HK-D6
- **현재 상태**: **VERIFIED_READONLY** (기존 BRIDGE-01 R8.1 합성 원장 시험 결과(로컬 기록) 대조만. C1 GitHub-native 어댑터 시험은 Phase 2 별도.)
- **측정 방법**: 합성 원장 시험 결과 대조: BRIDGE-01 R8.1 `test-results.json` 244/244 PASS 중 원장 시험(C-01~C-12, RC-01~RC-06) 항목 확인 + R4 RR-01~76 결과.
- **기대 값/의미**: 합성 원장 시험(단일사용·동시 1승자·재시작 생존·fail-closed·재초기화 거부·트리거 차단·6프로세스 경쟁) 결과 대조·기록.
- **실패 시 중단 조건**: 불일치·미확인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 GitHub-native 원장 어댑터도 같은 합성 시험 세트를 Phase 2에서 재수행해야 한다(기존 sqlite 결과만으로 C1 어댑터 통과를 대신하지 않음).
- **BRIDGE-01 관측 계약**: metric `pre_a_item_22_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 23. `TR-GATE-03-PR-01` — 관측 기능·자원 한도 집행 설정 확인

- **Gate**: `TR-GATE-03` 실제 시간·CPU·메모리·비용 관측 · **주담당**: 실행자 · **병행**: HK · **HK 결정**: —
- **현재 상태**: **VERIFIED_READONLY** (템플릿 기준선 값 존재·확인 기록 대조만. C1 runner 집행 설정 실측과 최종 한도 확정(HK-D7)은 별도.)
- **측정 방법**: 템플릿 기준선·설정 확인: `exec-02-r1-approval-package.json` `resource_and_cost_ceiling.template_resource_limits` 값 대조 및 R4 후보 한도 기록 확인. C1 runner의 supervisor/워크플로 timeout·자원 한도 집행 설정 실측은 별도.
- **기대 값/의미**: 관측 기능·자원 한도 집행 설정 확인(템플릿 기준선: synthetic 300s·job 600s·cpu 1000m·mem 536,870,912 B·processes 64·temp 30파일/50,000,000 B·자동 재시도 0·additional_charge 0). 최종 한도 값은 HK-D7 발급 레코드에서 확정.
- **실패 시 중단 조건**: 설정 미확인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1에서 `timeout-minutes: 10`(600 s)·supervisor 한도·`additional_charge_microusd=0`을 설정 실측 확인해야 한다. `RLIMIT_FSIZE=0`과 수집기 쓰기 호환(C1-RV-N04) 확인 필요.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_23_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 24. `TR-GATE-03-PR-02` — 합성 관측으로 계측기 검증

- **Gate**: `TR-GATE-03` 실제 시간·CPU·메모리·비용 관측 · **주담당**: 실행자 · **병행**: — · **HK 결정**: —
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 합성 관측으로 계측기(wall/CPU/RSS/임시 용량) 검증 기록 확인.
- **기대 값/의미**: 합성 관측으로 계측기 검증 기록 존재(미검증 시 dispatch 차단).
- **실패 시 중단 조건**: 미검증 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 runner에서 동일 계측기 검증(또는 C1 실행 계층 합성 시험에 포함).
- **BRIDGE-01 관측 계약**: metric `pre_a_item_24_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 25. `TR-GATE-04-PR-01` — 실제 Mailbox 후보의 내구성 시험 설계·저장소 위치 확인 (Mailbox 저장소 내구성·원자성 대상 — GitHub 승인 원장과 무관)

- **Gate**: `TR-GATE-04` 실제 Mailbox 저장소 내구성·원자성 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: —
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: PRE-A 정적·설계 확인(실행 전): (1) 실제 Mailbox 후보가 사용할 저장 경로 — R4 `approved_paths_proposed.exact_slots`의 `mailbox_track_c`=`/workspace/.tmp/iaas_real_exec_02/mailbox/track_c`(저널·증거 슬롯) 및 `mailbox_state_dir`=`/workspace/.tmp/iaas_real_exec_02/mailbox_collector_state`; 결과 슬롯 `mailbox_results`·`mailbox_trace`·`mailbox_manifest`는 `/workspace/downloads/iaas-real-exec-02/results/mailbox/`. (2) 시험용 격리 파일시스템·데이터베이스 — Mailbox v0.13은 로컬 JSONL 저널 + 증거 슬롯(별도 DB 없음, 운영 PostgreSQL 범위 밖)이며, C1에서는 VM 내 동일 호스트 파일시스템의 실행별 1회용 `track_c` 슬롯만 사용하고 이전 실행·타 후보 슬롯을 재사용하지 않는다. (3) 원자성 시험 조건 — 기존 정상 증거 V1 보존, V2 별도 임시 슬롯(`.next`) `flush+fsync+read-back` 후 `os.replace()`, 갱신 중단·가드 거부·부분 쓰기·torn tail·`recovery_id` addendum 멱등. (4) 재시작 조건 — 같은 VM 안에서 자식 프로세스 SIGKILL 후 재오픈·복구 1회 적용·동일 재오픈 3회 무변경. (5) ENOSPC 시험 대상·안전 범위 — C1 전용 격리 scratch(`/workspace/.tmp/iaas_real_exec_02/mailbox/track_c` 등)만 대상; 보호 원본·`/workspace/downloads`·`/tmp`·타 후보 슬롯 대상 0; 실제 디스크 고갈 유발이 불가·금지이면 `fault_inject` 예외 주입과 제한 용량 더미로 대체하고 '실제 ENOSPC 미실측'을 명시. (6) 실제 후보와 합성 fixture의 차이 — R4 `fixtures/synth_mailbox/durable_mailbox.py` 3,650 B는 collector 자기시험용 최소 fixture이고, 실제 후보는 `iaas-mailbox-offline-v013/durable_mailbox.py` 120,432 B(`834fbcba…`)이다; 합성 fixture 결과를 실제 후보 내구성 충족으로 대체하지 않는다. (7) VM 소실과 프로세스 재시작의 차이 — 프로세스 재시작은 동일 VM 디스크의 저널로 복구 가능하나, GitHub-hosted VM 소실 시 VM 내부 `track_c`·저널·증거 슬롯은 함께 소멸한다; C1의 Mailbox 내구성 범위는 '동일 VM 프로세스 재시작'이며 'VM 소실을 넘는 Mailbox 상태 영속'은 C1 범위 밖(미제공)으로 명시한다.
- **기대 값/의미**: 다음 7개 항목이 기록으로 확인됨: ① 실제 Mailbox 저장 경로 2종 + 출력 슬롯 3종(exact_slots 일치) ② 격리 파일시스템(실행별 1회용 track_c, DB 없음·JSONL) ③ 원자성 시험 조건(V1 보존·V2 임시 슬롯·fsync·read-back·os.replace·torn tail·addendum 멱등) ④ 재시작 조건(SIGKILL 후 재오픈·복구 1회) ⑤ ENOSPC 시험 대상·안전 범위(격리 scratch 한정, 실제 ENOSPC 미실측이면 명시) ⑥ 실제 후보(v0.13 120,432 B `834fbcba…`)와 합성 fixture(3,650 B) 구분 ⑦ VM 소실≠프로세스 재시작 구분(VM 소실 시 Mailbox 상태 소멸, C1 범위 밖). GitHub 승인 원장(`iaas-evidence` `ledger/v1`) 시험은 이 항목의 검증 대상이 아니다.
- **실패 시 중단 조건**: 설계·위치 중 하나라도 미확인이거나 GitHub 승인 원장 시험으로 대체된 경우 dispatch 차단(실행 0).
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: R1(C1D-N16) 복원: Pilot-020은 이 항목을 `iaas-evidence` `ledger/v1` 저장 위치 확인으로 대응시켰으나 원문 TR-GATE-04 대상은 실제 Mailbox 저장소의 내구성·원자성이다. Mailbox 저장소와 승인 원장은 별개 계약이다. GitHub 원장 시험(CAS·재시작·롤백)은 #21·#22와 C1 원장 사전 계약(LC-01~15)으로 이동했다.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_25_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 26. `TR-GATE-04-PR-02` — 실제 Mailbox v0.13 합성 내구성 검증 범위·잔여 한계 확인 (GitHub 승인 원장 CAS 시험 아님)

- **Gate**: `TR-GATE-04` 실제 Mailbox 저장소 내구성·원자성 · **주담당**: Astra · **병행**: 실행자 · **HK 결정**: —
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: PRE-A 범위 확인(Astra 주담당, 실행자 병행): (1) 기존 Mailbox v0.13의 합성 내구성 검증 범위 — `iaas-mailbox-offline-v013/00-MAILBOX-OFFLINE-REPORT.md` §⑪·§⑬의 B1-01~06(기존 증거 보존·원자 교체·손상+tail 개방 거부·addendum 멱등·반복 재오픈) 및 v0.12 회귀 시험 결과 대조. (2) 기존 MBL 잔여 항목 — MBL-04(ENOSPC·flush/fsync 실패 등 OS 수준 장애, 디렉터리 fsync 미검증), MBL-05(`ACKED` 상태와 실제 HK 승인 권한의 분리, 정책 문서 단계), MBL-06(원문 라벨 'MBL-04~06 잔여'에만 존재; 로컬 문서에서 세부 정의 미확인 → 미확인 유지). (3) 실제 C1에서 재현할 내구성 반례 — 갱신 도중 SIGKILL(V1 또는 완성 V2 보존), 손상 증거+복구 가능 tail 동시 존재 시 개방 거부(`RECOVERY_EVIDENCE_CORRUPT`), 동일 `recovery_id` 재개 addendum 중복 0, 정상 복구 후 3회 재오픈 무변경, 가드 거부 시 기존 증거 바이트 불변. (4) 기존 Track B 한계 — Track B-R1은 읽기 전용 재판정으로 실제 저장소 내구성을 대체할 수 없다. (5) 합성 시험이 실제 저장소 검증을 대체하지 못하는 이유 — 합성은 `fault_inject` 예외·SIGKILL 모사이며 실제 디스크 고갈·실제 fsync 실패·전원 손실을 재현하지 않는다; 실제 C1 IN_EXEC(TR-GATE-04-IN-01)에서 실제 후보 저장 경로 대상 계측이 별도로 필요하다. (6) GitHub 승인 원장 CAS·재초기화·모호 실패 시험은 이 항목 대상이 아니며 #21·#22 및 C1 원장 사전 계약(LC-01~15)으로 이동.
- **기대 값/의미**: 다음이 기록으로 확인됨: ① Mailbox v0.13 합성 내구성 검증 범위(B1-01~06·v0.12 회귀, 제출 보고 기준 PASS) ② 잔여 한계 MBL-04(실 ENOSPC/fsync 미검증)·MBL-05(ACKED↔HK 승인권한 분리 정책 단계)·MBL-06(세부 미확인) ③ C1 IN_EXEC에서 재현할 내구성 반례 목록 ④ Track B-R1 읽기 전용 재판정 대체 불가 ⑤ 합성 시험≠실제 저장소 검증 구분 ⑥ GitHub 승인 원장 시험 분리 확인. '합성 PASS'를 '실제 Mailbox 저장소 내구성 충족'으로 승격하지 않는다.
- **실패 시 중단 조건**: 범위·한계 미확인, 합성→실제 승격, 또는 GitHub 원장 시험으로 대체된 경우 dispatch 차단(실행 0).
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: R1(C1D-N16) 복원: Pilot-020은 이 항목을 GitHub 원장의 CAS 경쟁·모호 실패 복구 검증으로 대응시켰다(오류). 합성 내구성 범위·실제 재현 반례·Track B 한계를 Mailbox 저장소 대상으로 되돌리고, GitHub 원장 시험은 #21·#22 및 신규 C1 원장 사전 계약으로 분리했다.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_26_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 27. `TR-GATE-05-PR-02` — 실제 인증·권한 경계 독립 확인

- **Gate**: `TR-GATE-05` 실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: HK-D6
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 실제 인증·권한 경계 독립 확인: 워크플로 토큰 scope·org/repo 권한·secret 접근 범위·App 설치 권한 실측 기록.
- **기대 값/의미**: 실제 인증·권한 경계 독립 확인 기록.
- **실패 시 중단 조건**: 미확인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1: top-level `permissions: {}`·job별 최소 권한·`iaas-evidence` contents: write 한정 토큰·secret 최소 노출.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_27_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 28. `TR-GATE-05-PR-03` — 개발자/실행자 권한 분리

- **Gate**: `TR-GATE-05` 실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성 · **주담당**: HK · **병행**: 실행자 · **HK 결정**: HK-D6
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 개발자/실행자 권한 분리 확인·기록(HK-D6): org 멤버십·collaborator·App 설치·저장소 권한·워크플로 트리거 권한.
- **기대 값/의미**: 개발자/실행자 권한 분리가 확인·기록됨(분리 미확인 시 dispatch 차단).
- **실패 시 중단 조건**: 분리 미확인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1: 개발자(Pickle) org 미가입·App 미설치(재확인 필요) · 실행자 = HK 트리거 워크플로 · 증거 = HK 통제 저장소.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_28_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

## 3. C1 precheck 안전 호출 경계 (R2-C · C1R1-N09)

| 단계 | 수행 주체 |
|---|---|
| 승인된 측정 시작 | C1 precheck runner (c1_precheck_runner.py) |
| 기존 동결 precheck 호출 | runner 내부 한정 (subprocess python3.12 -I -B -S) |
| 기존 --out | 전용 일회성 scratch /workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/raw-precheck-result.json |
| 기존 --probe-dir | 전용 disposable probe /workspace/.tmp/iaas_real_exec_02/c1_precheck/<run_nonce>/probe |
| 원본 361+26 재계산 | 기존 동결 검증 기능 (readonly_precheck.py 무수정) |
| 결과 형식·내용 검증 | C1 precheck runner |
| 최종 결과 생성 | C1 output guard (c1_output_guard.py) 승인 결과 슬롯 독점 생성 |
| 원자료 및 최종 결과 해시 | C1 evidence record |

- 의미 불변조건: `PRE_A_ITEM_01_USES_C1_PRECHECK_RUNNER=true` · `DIRECT_LEGACY_CLI_TO_APPROVED_RESULT_SLOT=false` · `RAW_PRECHECK_PATH_IS_DISPOSABLE_SCRATCH=true` · `FINAL_RESULT_CREATOR_IS_C1_GUARD=true`
- 금지: 승인 결과 슬롯을 향하는 legacy 직접 호출(0건, `evidence/pre-a-direct-legacy-call-check-result.json`).
- 검증 스크립트: `scripts/check_no_direct_legacy_precheck_call.py` · `scripts/check_checklist_semantic_integrity.py`

## 4. 검증 범위·한계

- 보존: 905엔트리 / 44,750,230 B — R2-C 작업 전후 changed 0 · missing 0 · added 0 (`evidence/preservation-905-r2c-comparison.json`).
- 이 문서는 R2-C 설계 산출물이며 승인 기록·PRE-A 증거 레코드가 아니다. 외부 접속·설치·GitHub 변경·PRE-A 실측·제품 실행 0회.
- 상태 요약: `PRE_A_TOTAL=28` · `VERIFIED_READONLY=4` · `NOT_RUN=24` · `PRE_A_SATISFIED=0` · `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=false` · `EXECUTION=BLOCKED`.
