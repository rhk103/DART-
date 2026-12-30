# 01 — C1 보완형 `PRE-A` 28개 전제조건 체크리스트

| 구분 | 내용 |
|---|---|
| 문서 성격 | **읽기 전용 설계 체크리스트 — HK 검토용**. 승인 기록·PRE-A 증거 레코드 아님 |
| 승인 단위(제안) | `IAAS-C1-REMEDIATION-DESIGN-01` |
| 기준 시각 | 2026-12-31 (KST) |
| 기준선 | `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS`(Handover v14.10) · HK `#180228`(C1 보완형) · `IAAS-C1-REVIEW-V139` C1 `PARTIAL` |
| 정의 출처 | `EXEC-02-R1` `gates-matrix.json`(schema `exec-02-r1.gates.1`) `phase_items.PRE_EXEC` 중 `pre_subphase=PRE-A` 28개 · `pre_subphase_policy.pre_a.item_ids` · BRIDGE-01 `bridge_phase_evidence.py` `PRE_A_ITEMS`(28)와 순서·ID 완전 일치 |
| 현재 상태 | `PRE_A=NOT_RUN` · `approval_issued=false` · `REAL_EXECUTION_LAYER_READY=false` · `EXECUTION=BLOCKED` · 실제 663건 `NOT_RUN` |
| 요약 | 28항목 = `VERIFIED_READONLY` **4** · `NOT_RUN` **24** · PRE-A `SATISFIED` **0** · 전 항목 `blocks_dispatch=true` |

> **상태 표기 규칙**
> - `NOT_RUN`: 아직 측정하지 않았다(PRE-A 실측 0회). C1 runner 실측·HK 결정·Astra 판정이 필요하다.
> - `VERIFIED_READONLY`: 이번 설계 작업에서 로컬 동결 문서/JSON의 **읽기 전용 대조**만으로 기대값 일치를 확인한 항목. **C1 실행 호스트 실측·HK 승인·Astra 최종 판정을 대체하지 않으며 PRE-A `SATISFIED`가 아니다.**
> - 어느 항목도 아직 `SATISFIED`가 아니다. 이 문서는 PRE-A 증거 레코드 자체가 아니다(`approval_record_id`·`approval_sha256` 참조 0).

## 1. 28항목 요약표

| # | Item ID | Gate | 측정 방법(요약) | 기대 값/의미 | 실패 시 중단 조건 | 주담당 | HK 결정 | 현재 상태 |
|---:|---|---|---|---|---|---|---|---|
| 1 | `ELR1-F07-G1-PR-01` | `ELR1-F07-G1` 동결 원본 무변경 | C1 runner의 prepare 레이아웃에서 `python3.12 -I -B -S /workspace/downloads/iaas-independent-execution-readiness-01/readonly_precheck.py --out <승인 결과 슬롯> --probe-dir <승인 probe 슬롯>` 실행(읽기 전용 재산출). 결과 JSON의 expected/measured aggregate 2종·changed/missing/size_mismatch/added_in_watched_dirs 확인. 측정 시각·hostname(runner)·python 버전·argv를 기록한다. | 361 aggregate = fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3 · 26 aggregate = e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319 · changed/missing/added = 0 · 측정 메타데이터 기록 완비. | 불일치 또는 측정 불가 상태이면 dispatch 중단(실행 0)하고 차이 목록을 HK·Astra 에 보고. | 실행자 | HK-D1 | **NOT_RUN** |
| 2 | `ELR1-F07-G1-PR-02` | `ELR1-F07-G1` 동결 원본 무변경 | C1 runner(ubuntu-24.04) capability probe(승인된 최소 1 job ≤10분): `id`·`uname -a`·`sudo -n true`·`unshare -m true`·`sudo mount --bind -o ro <더미> <더미마운트>`·`unshare -n true`·`chattr +i`·`docker --version`·`/tmp` 마운트 상태를 명령·출력·오류와 함께 기록. 결과를 `support_possibility` 축에 `SUPPORTED_MEASURED` 또는 `UNSUPPORTED_MEASURED`로만 기록(강제 입증 아님). | 실행자 호스트에서 L3(read-only bind-mount) 가능 여부의 명령·출력·오류 실측 기록. 가능 → L3 채택 계획 / 불가 → `UNSUPPORTED_MEASURED`(HK-D3 위험 수용 근거, 0·PASS 승격 금지). | 실측 자체를 하지 않으면 G1 PRE 미충족으로 dispatch 중단. `UNSUPPORTED_MEASURED` 는 중단 사유가 아니라 HK 결정 ③(위험 수용 여부)로 넘기는 근거. | 실행자 | HK-D3 | **NOT_RUN** |
| 3 | `ELR1-F07-G1-PR-03` | `ELR1-F07-G1` 동결 원본 무변경 | L1 채택 시에만: 361+26 파일의 원래 `st_mode`(및 소유자 uid) 스냅샷 JSON 기록 → `chmod a-w` → write 비트 0 확인 → 실행 창 종료/중단 시 원래 모드 원복 → 재해시 동일 확인. 미채택 시 `NOT_APPLICABLE_CONDITION_NOT_MET` 근거 기록. | 스냅샷 기록 후 `chmod a-w` 적용·write 비트 0 실측·원복 후 재해시 동일. 스냅샷 없는 chmod 금지. | 스냅샷 미기록 상태에서 chmod 를 시도하면 즉시 중단. 원복 실패 시 실행 중단·즉시 복구 절차·HK 보고. | 실행자 | — | **NOT_RUN** |
| 4 | `ELR1-F07-G1-PR-04` | `ELR1-F07-G1` 동결 원본 무변경 | 래퍼 2종 SHA-256 재산출(E2E `3f5ba558…` 130,842 B / Mailbox `e4319d90…` 139,209 B)과 L2 audit-hook 쓰기 거부 자기시험/로그 확인. | 래퍼 2종 SHA가 핀과 일치하고 L2 audit-hook 쓰기 거부가 활성임을 자기시험/로그로 확인. | 핀 불일치(RR-42 계약) 또는 hook 비활성 확인 시 dispatch 중단(기존 승인 후보 사용 불가). | 실행자 | HK-D4 | **NOT_RUN** |
| 5 | `ELR1-F07-G1-PR-05` | `ELR1-F07-G1` 동결 원본 무변경 | 정적 기록 대조: `gates-matrix.json`의 `exec_pre_n03_l3_states`·`os_readonly_enforcement` 및 R4 후보 `os_readonly_enforcement`에서 `l0_l1_l2_equivalent_to_l3=false`, `l0_l1_l2_defense_in_depth_only=true`, 초기 3축(`support_possibility=UNCONFIRMED`·`actual_enforcement=UNCONFIRMED`·`risk_acceptance=NOT_DECIDED`) 확인. 자동 승격 기록 0 확인. | L0+L1+L2를 L3로 자동 승격한 곳 0. `l0_l1_l2_equivalent_to_l3=false`, `l0_l1_l2_defense_in_depth_only=true` 유지. `os_readonly_enforcement`는 5상태 모델의 별도 축으로만 전이하며 초기 상태는 UNCONFIRMED. | 자동 승격 또는 근거 없는 OS 강제 PASS 표시가 보이면 `OS_ENFORCEMENT_CLAIM_BLOCKED` 로 판정 무효·중단. | Astra | HK-D3 | **VERIFIED_READONLY** |
| 6 | `ELR1-F07-G2-PR-01` | `ELR1-F07-G2` 전용 출력 위치 확정 | HK 승인 기록(HK-D2 결정) 확인: 승인 카드/레코드 참조에 C1 경로 레이아웃(§2.2 매핑표 — runner `/workspace` 재현, 원장 위치는 GitHub `ledger/v1`로 대체) 명시. | HK의 경로 레이아웃 승인 기록 존재: `/workspace/.tmp/iaas_real_exec_02/`, `/workspace/downloads/iaas-real-exec-02/`, 원장 위치(권고 `/workspace/iaas-executor-ledger/` — C1은 GitHub `ledger/v1`로 개정). | 미승인 상태이면 dispatch 차단. 승인 없이 경로를 만들거나 쓰지 않음. | HK | HK-D2 | **NOT_RUN** |
| 7 | `ELR1-F07-G2-PR-02` | `ELR1-F07-G2` 전용 출력 위치 확정 | C1 runner prepare 후 승인 슬롯이 비어 있음(또는 미존재)·권한 초기화 완료·기존 파일 0 확인. prepare가 슬롯을 만들지 않았음을 기록. | 승인 슬롯 비어 있음·권한 확인 완료·기존 파일 0(덮어쓰기 금지 O_EXCL). | 슬롯이 비어 있지 않거나 기존 파일이 있으면 실행 전 차단(삭제 0). | 실행자 | — | **NOT_RUN** |
| 8 | `ELR1-F07-G2-PR-03` | `ELR1-F07-G2` 전용 출력 위치 확정 | 4후보 확정 argv를 R4 후보 `approved_paths_proposed.exact_slots`와 `resolve()` 기준 완전 일치 대조(타 후보 슬롯·이전 트랙·금지 루트 0). | 4후보 확정 argv가 exact_slots와 완전 일치(불일치 exit 64·쓰기 0). | 하나라도 다르면 exit 64·쓰기 0 으로 차단, 실행 중단. | 실행자 | HK-D2 | **NOT_RUN** |
| 9 | `ELR1-F07-G2-PR-04` | `ELR1-F07-G2` 전용 출력 위치 확정 | 래퍼 2종 pre-refusal 자기시험: 기본 경로 미지정 또는 승인 밖 경로 지정 시 exit 64·쓰기 0 확인. | 기본 경로 미지정·승인 밖 경로 지정 시 래퍼 pre-refusal EXIT 64·쓰기 0 자기시험 통과. | 차단이 작동하지 않으면 dispatch 중단. | 실행자 | — | **NOT_RUN** |
| 10 | `ELR1-F07-G3-PR-01` | `ELR1-F07-G3` 109개 ID 전수 확보 | HK 승인 기록(HK-D4) 확인: E2E 래퍼 `0.5.0-r4`(130,842 B, `3f5ba558…`)·Mailbox 래퍼 `0.4.0-r4`(139,209 B, `e4319d90…`) 승인 + SHA-256 핀 고정. | HK의 래퍼 2종 승인·핀 고정 기록 존재(미승인·핀 불일치 시 dispatch 차단). | 미승인 또는 핀 불일치 시 dispatch 차단. | HK | HK-D4 | **NOT_RUN** |
| 11 | `ELR1-F07-G3-PR-02` | `ELR1-F07-G3` 109개 ID 전수 확보 | 동결 소스 핀(E2E 4파일·Mailbox 2파일)과 기대 ID 핀(E2E 109 `046e48f5…`·Mailbox 130 `6a14509b…`) 대조 + 래퍼 PRE 검증 exit 78 미발생 확인. | 동결 소스 핀·기대 ID 핀 대조 일치, 래퍼 PRE 검증 exit 78 미발생. | 불일치 시 래퍼 PRE 검증 exit 78 로 dispatch 중단. | 실행자 | — | **NOT_RUN** |
| 12 | `ELR1-F07-G3-PR-03` | `ELR1-F07-G3` 109개 ID 전수 확보 | 정책 remap `temp_area.root` 1필드 사본 계약 기록 확인 + 합성 RR-01~76(포함 RR-01~44) 결과 대조. | 정책 remap이 `temp_area.root` 1필드 사본 계약임이 확인되고 합성 RR 검증 완료 기록 대조. | 계약 위반(2필드 이상 변경 등) 확인 시 dispatch 중단. | 실행자 | — | **NOT_RUN** |
| 13 | `ELR1-F07-G4-PR-01` | `ELR1-F07-G4` readback 검증 보존 | 래퍼·경로가 readback 코드 경로를 우회하지 않음의 정적 추적(Astra) — 우회 0 기록. | 래퍼·경로가 readback 코드 경로를 우회하지 않음 정적 추적 결과 우회 0. | 우회가 발견되면 dispatch 차단. | Astra | — | **NOT_RUN** |
| 14 | `ELR1-F07-G4-PR-02` | `ELR1-F07-G4` readback 검증 보존 | HK 승인 기록 확인: `--no-out` 금지 계약 및 Adapter 최종 성공 계약(stdout `artifact_readback_ok`·`results[]` 128·`artifact_bytes`·integrity 재계산). | HK가 계약을 승인한 기록 존재(미승인 시 dispatch 차단). | 미승인 시 dispatch 차단. | HK | — | **NOT_RUN** |
| 15 | `ELR1-F07-G4-PR-03` | `ELR1-F07-G4` readback 검증 보존 | 기록 대조: R4 후보 `targets[0].result_capture`(mode `STDOUT_JSON_CAPTURE`, `raw_result_array_key=checks`, `detail_source=stdout JSON checks[] (296 rows)`, `source_results_sha256=f5add676…`, command `-I -B -S`) 및 EXEC-02-R1 계획 §5.4 Runtime 행 확인. | Runtime stdout 원문 바이트 캡처·재검증 계약이 기록으로 확인됨(실행 시 재검증은 IN_EXEC). | 미확인 시 dispatch 차단. | 실행자 | — | **VERIFIED_READONLY** |
| 16 | `ELR1-F07-G5-PR-01` | `ELR1-F07-G5` 이전 의존성 고정 | HK 승인 기록(HK-D5) 확인: 이전 의존성 26파일 보호 범위 승인(`legacy-26-dependencies.json`, 26파일/1,822,768 B, aggregate `e9591cc2…`). | HK의 26파일 보호 범위 승인 기록 존재(미승인 시 dispatch 차단). | 미승인 시 dispatch 차단. | HK | HK-D1, HK-D5 | **NOT_RUN** |
| 17 | `ELR1-F07-G5-PR-02` | `ELR1-F07-G5` 이전 의존성 고정 | C1 runner prepare 후 26파일 SHA-256 재산출 → aggregate `e9591cc2…` 대조. | PRE_EXEC 26파일 SHA-256 대조 aggregate `e9591cc2…` 일치. | 불일치 시 dispatch 중단. | 실행자 | HK-D5 | **NOT_RUN** |
| 18 | `TR-GATE-01-PR-01` | `TR-GATE-01` 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 | HK-D6 결정 기록 + 실행자 독립성 증빙: org People(HK 1)·collaborator 0·Pickle App 미설치(재확인)·워크플로 트리거 주체(HK)·run identity(`run_id`·`run_attempt`·`workflow_ref@commit`·`triggering_actor`)·OIDC claims를 기록. | 개발자와 분리된 실행자(주체·호스트·계정)가 지정·증빙 기록됨. | 미지정·미증빙 시 dispatch 차단. | HK | HK-D6 | **NOT_RUN** |
| 19 | `TR-GATE-01-PR-02` | `TR-GATE-01` 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 | C1 runner capability probe에서 hostname·uname·uid·sudo 가능 여부·마운트/네임스페이스·권한 경계 실측 기록. | 실행 호스트·계정·권한 경계 실측 기록. | 경계가 불명확하면 dispatch 차단. | 실행자 | HK-D6 | **NOT_RUN** |
| 20 | `TR-GATE-01-PR-03` | `TR-GATE-01` 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 | C1 runner prepare 후 112+30파일 SHA-256 독립 재산출(대응 aggregate 대조). | 실행 전 112+30파일 SHA-256 재산출 값이 기준선 핀과 일치(112=`708d637b…`, 30=`773f7a6f…`). | 불일치 시 dispatch 차단. | 실행자 | — | **NOT_RUN** |
| 21 | `TR-GATE-02-PR-02` | `TR-GATE-02` 승인 단일사용·영속성·다중 실행자 원자성 | HK 승인 기록 확인(원장 영속 위치). | 원장 영속 위치(비임시)를 승인한 기록 존재(권고 `/workspace/iaas-executor-ledger/` — C1은 GitHub `ledger/v1`로 개정). | 미승인 시 dispatch 차단. | HK | HK-D2, HK-D6 | **NOT_RUN** |
| 22 | `TR-GATE-02-PR-03` | `TR-GATE-02` 승인 단일사용·영속성·다중 실행자 원자성 | 합성 원장 시험 결과 대조: BRIDGE-01 R8.1 `test-results.json` 244/244 PASS 중 원장 시험(C-01~C-12, RC-01~RC-06) 항목 확인 + R4 RR-01~76 결과. | 합성 원장 시험(단일사용·동시 1승자·재시작 생존·fail-closed·재초기화 거부·트리거 차단·6프로세스 경쟁) 결과 대조·기록. | 불일치·미확인 시 dispatch 차단. | Astra | — | **VERIFIED_READONLY** |
| 23 | `TR-GATE-03-PR-01` | `TR-GATE-03` 실제 시간·CPU·메모리·비용 관측 | 템플릿 기준선·설정 확인: `exec-02-r1-approval-package.json` `resource_and_cost_ceiling.template_resource_limits` 값 대조 및 R4 후보 한도 기록 확인. C1 runner의 supervisor/워크플로 timeout·자원 한도 집행 설정 실측은 별도. | 관측 기능·자원 한도 집행 설정 확인(템플릿 기준선: synthetic 300s·job 600s·cpu 1000m·mem 536,870,912 B·processes 64·temp 30파일/50,000,000 B·자동 재시도 0·additional_charge 0). 최종 한도 값은 HK-D7 발급 레코드에서 확정. | 설정 미확인 시 dispatch 차단. | 실행자 | — | **VERIFIED_READONLY** |
| 24 | `TR-GATE-03-PR-02` | `TR-GATE-03` 실제 시간·CPU·메모리·비용 관측 | 합성 관측으로 계측기(wall/CPU/RSS/임시 용량) 검증 기록 확인. | 합성 관측으로 계측기 검증 기록 존재(미검증 시 dispatch 차단). | 미검증 시 dispatch 차단. | 실행자 | — | **NOT_RUN** |
| 25 | `TR-GATE-04-PR-01` | `TR-GATE-04` 실제 Mailbox 저장소 내구성·원자성 | 내구성 시험 설계·저장소 위치 확인 기록. | 내구성 시험 설계와 저장소 위치를 확인 기록. | 미확인 시 dispatch 차단. | 실행자 | — | **NOT_RUN** |
| 26 | `TR-GATE-04-PR-02` | `TR-GATE-04` 실제 Mailbox 저장소 내구성·원자성 | 합성 내구성 시험 범위 확인(Astra). | 합성 내구성 시험 범위를 확인 기록. | 미확인 시 dispatch 차단. | Astra | — | **NOT_RUN** |
| 27 | `TR-GATE-05-PR-02` | `TR-GATE-05` 실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성 | 실제 인증·권한 경계 독립 확인: 워크플로 토큰 scope·org/repo 권한·secret 접근 범위·App 설치 권한 실측 기록. | 실제 인증·권한 경계 독립 확인 기록. | 미확인 시 dispatch 차단. | 실행자 | — | **NOT_RUN** |
| 28 | `TR-GATE-05-PR-03` | `TR-GATE-05` 실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성 | 개발자/실행자 권한 분리 확인·기록(HK-D6): org 멤버십·collaborator·App 설치·저장소 권한·워크플로 트리거 권한. | 개발자/실행자 권한 분리가 확인·기록됨(분리 미확인 시 dispatch 차단). | 분리 미확인 시 dispatch 차단. | HK | HK-D6 | **NOT_RUN** |

## 2. 항목별 상세

### 01. `ELR1-F07-G1-PR-01` — readonly_precheck.py 로 361+26 전수 SHA-256 재산출 대조(기준선 fddf421e…/e9591cc2…)

- **Gate**: `ELR1-F07-G1` 동결 원본 무변경 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: HK-D1
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: C1 runner의 prepare 레이아웃에서 `python3.12 -I -B -S /workspace/downloads/iaas-independent-execution-readiness-01/readonly_precheck.py --out <승인 결과 슬롯> --probe-dir <승인 probe 슬롯>` 실행(읽기 전용 재산출). 결과 JSON의 expected/measured aggregate 2종·changed/missing/size_mismatch/added_in_watched_dirs 확인. 측정 시각·hostname(runner)·python 버전·argv를 기록한다.
- **기대 값/의미**: 361 aggregate = fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3 · 26 aggregate = e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319 · changed/missing/added = 0 · 측정 메타데이터 기록 완비.
- **실패 시 중단 조건**: 불일치 또는 측정 불가 상태이면 dispatch 중단(실행 0)하고 차이 목록을 HK·Astra 에 보고.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1은 로컬 워크스페이스가 아니라 GitHub-hosted runner `/workspace` 레이아웃 재현(prepare) 후 측정한다. 로컬 예비 재산출은 일치하나 이는 C1 PRE-A 실측 기록이 아니다.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_01_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`
- **읽기 전용 예비 관찰(2026-12-31, C1 실측 아님)**: 2026-12-31 로컬 읽기 전용 재산출(전용 스크립트, 파일 쓰기 0): 361/361 일치 changed 0 missing 0 aggregate=fddf421e… / 26/26 일치 changed 0 missing 0 aggregate=e9591cc2…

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

- **Gate**: `ELR1-F07-G1` 동결 원본 무변경 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: —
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
- **VERIFIED_READONLY 근거**:
  - gates-matrix.json os_readonly_enforcement: status=UNCONFIRMED, measured=false, l0_l1_l2_defense_in_depth_only=true, l0_l1_l2_equivalent_to_l3=false, hk_risk_acceptance_separate_from_technical_pass=true
  - gates-matrix.json exec_pre_n03_l3_states.current_state={support_possibility:UNCONFIRMED, actual_enforcement:UNCONFIRMED, risk_acceptance:NOT_DECIDED} · invariants 5개 그대로
  - iaas-independent-execution-readiness-01-r4/real-execution-approval-candidate.r4.json os_readonly_enforcement: 동일 flags · status UNCONFIRMED

### 06. `ELR1-F07-G2-PR-01` — hk 가 경로 레이아웃 승인(/workspace/.tmp/iaas_real_exec_02/, /workspace/downloads/iaas-real-exec-02/, 원장 위치)

- **Gate**: `ELR1-F07-G2` 전용 출력 위치 확정 · **주담당**: HK · **병행**: Astra · **HK 결정**: HK-D2
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: HK 승인 기록(HK-D2 결정) 확인: 승인 카드/레코드 참조에 C1 경로 레이아웃(§2.2 매핑표 — runner `/workspace` 재현, 원장 위치는 GitHub `ledger/v1`로 대체) 명시.
- **기대 값/의미**: HK의 경로 레이아웃 승인 기록 존재: `/workspace/.tmp/iaas_real_exec_02/`, `/workspace/downloads/iaas-real-exec-02/`, 원장 위치(권고 `/workspace/iaas-executor-ledger/` — C1은 GitHub `ledger/v1`로 개정).
- **실패 시 중단 조건**: 미승인 상태이면 dispatch 차단. 승인 없이 경로를 만들거나 쓰지 않음.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 보완형은 원장을 runner 밖 `iaas-evidence` `ledger/v1`로 옮기므로 HK-D2 결정의 C1 개정이 필요하다(§2.1·§2.2·02-HK-DECISION-GATE).
- **BRIDGE-01 관측 계약**: metric `pre_a_item_06_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 07. `ELR1-F07-G2-PR-02` — 빈 디렉터리·권한 초기화 및 기존 파일 덮어쓰기 금지 확인

- **Gate**: `ELR1-F07-G2` 전용 출력 위치 확정 · **주담당**: 실행자 · **병행**: — · **HK 결정**: —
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

- **Gate**: `ELR1-F07-G3` 109개 ID 전수 확보 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: —
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 동결 소스 핀(E2E 4파일·Mailbox 2파일)과 기대 ID 핀(E2E 109 `046e48f5…`·Mailbox 130 `6a14509b…`) 대조 + 래퍼 PRE 검증 exit 78 미발생 확인.
- **기대 값/의미**: 동결 소스 핀·기대 ID 핀 대조 일치, 래퍼 PRE 검증 exit 78 미발생.
- **실패 시 중단 조건**: 불일치 시 래퍼 PRE 검증 exit 78 로 dispatch 중단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 runner prepare 후 래퍼 PRE 검증 실행. 로컬 기대 ID 파일 해시는 일치 확인.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_11_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`
- **읽기 전용 예비 관찰(2026-12-31, C1 실측 아님)**: 2026-12-31 로컬: mailbox_130_expected_ids.json sha256 481368b0…(1,640 B)·expected-test-ids.json sha256 11aeed55…(66,614 B) 일치. 래퍼 PRE 검증 exit 78 시험은 미실행.

### 12. `ELR1-F07-G3-PR-03` — 정책 remap 1필드(temp_area.root) 사본 계약·합성 RR-01~44 검증 완료 확인

- **Gate**: `ELR1-F07-G3` 109개 ID 전수 확보 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: —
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

- **Gate**: `ELR1-F07-G4` readback 검증 보존 · **주담당**: HK · **병행**: — · **HK 결정**: —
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
- **VERIFIED_READONLY 근거**:
  - real-execution-approval-candidate.r4.json targets[0].result_capture: mode=STDOUT_JSON_CAPTURE, raw_result_array_key=checks, detail_source='stdout JSON checks[] (296 rows)', source_results_sha256=f5add676ccad7f3497ff6afe805ffb85de88ef4c3d092eef524d78f5b2623bf7
  - 02-EXEC-02-R1-EXECUTION-PLAN-DRAFT.md §5.4 Runtime: 'stdout JSON checks[] 296행 원문 바이트 캡처 → runtime-test-results.json', 'stdout 원문 재검증'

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

- **Gate**: `TR-GATE-01` 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: —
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

- **Gate**: `TR-GATE-02` 승인 단일사용·영속성·다중 실행자 원자성 · **주담당**: Astra · **병행**: 실행자 · **HK 결정**: —
- **현재 상태**: **VERIFIED_READONLY** (기존 BRIDGE-01 R8.1 합성 원장 시험 결과(로컬 기록) 대조만. C1 GitHub-native 어댑터 시험은 Phase 2 별도.)
- **측정 방법**: 합성 원장 시험 결과 대조: BRIDGE-01 R8.1 `test-results.json` 244/244 PASS 중 원장 시험(C-01~C-12, RC-01~RC-06) 항목 확인 + R4 RR-01~76 결과.
- **기대 값/의미**: 합성 원장 시험(단일사용·동시 1승자·재시작 생존·fail-closed·재초기화 거부·트리거 차단·6프로세스 경쟁) 결과 대조·기록.
- **실패 시 중단 조건**: 불일치·미확인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 GitHub-native 원장 어댑터도 같은 합성 시험 세트를 Phase 2에서 재수행해야 한다(기존 sqlite 결과만으로 C1 어댑터 통과를 대신하지 않음).
- **BRIDGE-01 관측 계약**: metric `pre_a_item_22_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`
- **VERIFIED_READONLY 근거**:
  - BRIDGE-01 R8.1 test-results.json: total=244, passed=244, failed=0, all_pass=true
  - C-01 single-use duplicate rejected · C-02 concurrent exactly one winner · C-03 persists across restart · C-04/C-05 fail-closed · C-06 non-persistent refused · C-07 re-init refused · C-08 wipe prevented by triggers · C-09 uncertain no auto-resume · C-11 happy path · C-12 protected root refused — 전부 ok=true
  - RC-01~RC-06 (approval content binding·rollback·dispatch identity·6-process race·restart no reuse·unverified authority) ok=true

### 23. `TR-GATE-03-PR-01` — 관측 기능·자원 한도 집행 설정 확인

- **Gate**: `TR-GATE-03` 실제 시간·CPU·메모리·비용 관측 · **주담당**: 실행자 · **병행**: HK · **HK 결정**: —
- **현재 상태**: **VERIFIED_READONLY** (템플릿 기준선 값 존재·확인 기록 대조만. C1 runner 집행 설정 실측과 최종 한도 확정(HK-D7)은 별도.)
- **측정 방법**: 템플릿 기준선·설정 확인: `exec-02-r1-approval-package.json` `resource_and_cost_ceiling.template_resource_limits` 값 대조 및 R4 후보 한도 기록 확인. C1 runner의 supervisor/워크플로 timeout·자원 한도 집행 설정 실측은 별도.
- **기대 값/의미**: 관측 기능·자원 한도 집행 설정 확인(템플릿 기준선: synthetic 300s·job 600s·cpu 1000m·mem 536,870,912 B·processes 64·temp 30파일/50,000,000 B·자동 재시도 0·additional_charge 0). 최종 한도 값은 HK-D7 발급 레코드에서 확정.
- **실패 시 중단 조건**: 설정 미확인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1에서 `timeout-minutes: 10`(600 s)·supervisor 한도·`additional_charge_microusd=0`을 설정 실측 확인해야 한다. `RLIMIT_FSIZE=0`과 수집기 쓰기 호환(C1-RV-N04) 확인 필요.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_23_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`
- **VERIFIED_READONLY 근거**:
  - exec-02-r1-approval-package.json resource_and_cost_ceiling: status=TEMPLATE_BASELINE_PENDING_HK_FINALIZATION, template_resource_limits={synthetic_seconds:300, job_seconds:600, cpu_millicores:1000, memory_bytes:536870912, processes:64, automatic_retries:0, additional_charge_microusd:0, temp_files_limit:30, temp_bytes_limit:50000000}, cost_ceiling_usd=0

### 24. `TR-GATE-03-PR-02` — 합성 관측으로 계측기 검증

- **Gate**: `TR-GATE-03` 실제 시간·CPU·메모리·비용 관측 · **주담당**: 실행자 · **병행**: — · **HK 결정**: —
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 합성 관측으로 계측기(wall/CPU/RSS/임시 용량) 검증 기록 확인.
- **기대 값/의미**: 합성 관측으로 계측기 검증 기록 존재(미검증 시 dispatch 차단).
- **실패 시 중단 조건**: 미검증 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 runner에서 동일 계측기 검증(또는 C1 실행 계층 합성 시험에 포함).
- **BRIDGE-01 관측 계약**: metric `pre_a_item_24_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 25. `TR-GATE-04-PR-01` — 내구성 시험 설계·저장소 위치 확인

- **Gate**: `TR-GATE-04` 실제 Mailbox 저장소 내구성·원자성 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: —
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 내구성 시험 설계·저장소 위치 확인 기록.
- **기대 값/의미**: 내구성 시험 설계와 저장소 위치를 확인 기록.
- **실패 시 중단 조건**: 미확인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 저장소 위치 = `iaas-evidence` `ledger/v1`(§2.1). 설계는 본 문서 §2.1.4·Phase 2 합성 시험.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_25_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 26. `TR-GATE-04-PR-02` — 합성 내구성 시험 범위 확인

- **Gate**: `TR-GATE-04` 실제 Mailbox 저장소 내구성·원자성 · **주담당**: Astra · **병행**: 실행자 · **HK 결정**: —
- **현재 상태**: **NOT_RUN** (PRE-A 실측 미수행 — 측정 전 상태)
- **측정 방법**: 합성 내구성 시험 범위 확인(Astra).
- **기대 값/의미**: 합성 내구성 시험 범위를 확인 기록.
- **실패 시 중단 조건**: 미확인 시 dispatch 차단.
- **롤백·복구**: 해당 없음(읽기 전용 관측)
- **C1 보완 관련**: C1 GitHub-native 원장의 내구성 시험 범위(재시작 생존·CAS 경쟁·모호 실패 복구) 제출.
- **BRIDGE-01 관측 계약**: metric `pre_a_item_26_measurement` · `blocks_dispatch=true` · `blocks_final_acceptance=true`

### 27. `TR-GATE-05-PR-02` — 실제 인증·권한 경계 독립 확인

- **Gate**: `TR-GATE-05` 실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성 · **주담당**: 실행자 · **병행**: Astra · **HK 결정**: —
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

## 3. 상태 집계

| 구분 | 값 |
|---|---:|
| 전체 | 28 |
| `VERIFIED_READONLY` | 4 |
| `NOT_RUN` | 24 |
| PRE-A `SATISFIED` | 0 |
| C1 실행 호스트 실측 필요 | 14 |

**주담당별 분포**: 실행자=17 · HK=7 · Astra=4

**HK 결정 참조 분포**: HK-D1=2 · HK-D2=3 · HK-D3=2 · HK-D4=2 · HK-D5=2 · HK-D6=4

**`VERIFIED_READONLY` 4항목**: `ELR1-F07-G1-PR-05`, `ELR1-F07-G4-PR-03`, `TR-GATE-02-PR-03`, `TR-GATE-03-PR-01`

## 4. BRIDGE-01 `PRE-A` 관측 계약 정렬

- PRE-A 레코드 타입 `IAAS_BRIDGE_R2_PRE_A_EVIDENCE` (`reb.r2.pre-a-evidence.1`) — 28개 관측 항목, 각 `observed`는 5필드: `measurement_source`(∈ `SYNTHETIC_TEST`·`REAL_IN_PLACE_MEASUREMENT`), `synthetic_measurement`(bool), `metric`(`pre_a_item_01_measurement`~`pre_a_item_28_measurement`), `measured_value`(미관측 sentinel 금지: `NONE`·`NULL`·`UNOBSERVED`·`UNKNOWN`·`N/A`·`TBD`·`NOT_OBSERVED`·`MISSING` 등), `raw_evidence_sha256`(64 lowercase hex).
- `PRE_APPROVAL_FORBIDDEN_KEYS`: PRE-A 레코드에 `approval_record_id`·`approval_sha256`을 넣을 수 없다(발급 전 기록).
- 단계 순서: `PRE_A → HK_D7_ISSUANCE → PRE_A_APPROVAL_LINK → PRE_B → DISPATCH` (동일 시각 허용, 동률은 검증된 `stage_events` 배열 0-기반 위치로 판정).
- `REAL_IN_PLACE_MEASUREMENT` 관측은 독립 검증 경로 레코드(`independently_verified=true`, `independence_attestation_sha256 == raw_evidence_sha256`)가 있어야 `SATISFIED`로 승격 가능하다. BRIDGE-01 R8.1의 레지스트리는 비어 있으므로 C1 PRE-A 실측의 독립 검증 경로를 별도로 세워야 한다.
- `PRE_B` 2항목은 `TR-GATE-02-PR-01`·`TR-GATE-05-PR-01`(발급된 승인 레코드의 진본성·범위·유효성 검증)이며 이 체크리스트(28)에 포함되지 않는다.

## 5. 검증 범위·한계

- 직접 수행한 것은 로컬 동결 문서·JSON·코드의 읽기 전용 대조와 SHA-256 재산출뿐이다. 외부 접속·C1 실측·PRE-A 실측·실제 제품 663건 실행은 **0회**다.
- 보존 기준선 905엔트리 / 44,750,230 B(= 870 + 35)는 작업 전후 무변경이다.
- 이 문서는 설계용 체크리스트이며, PRE-A 관측 증거·게이트 승격·승인 레코드가 아니다. 최종 판정 권위는 HK·Astra다.

