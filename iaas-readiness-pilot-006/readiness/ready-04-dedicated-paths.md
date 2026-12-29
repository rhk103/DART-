# READY-04 — 전용 임시·출력·증거·원장 경로 레이아웃 확정 (`ELR1-F07-G2`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01` (READY-04)
- 목표: `Adapter`·`E2E`·`Mailbox`의 기존 기본 출력/임시 경로가 361 동결 원본 폴더 또는 이전 트랙 임시 루트와 충돌하지 않도록, 실제 663건 제한 실행(`IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1`)의 전용 경로 레이아웃을 확정한다.
- 상태: **레이아웃 확정(설계) / 경로 승인은 hk**. 실제 실행 전까지 디렉터리는 비어 있고 제품 실행 0건.

## 1. 승인 대상 경로 (최종안)

| 구분 | 경로 | 용도 | 소유·권한(설계) |
|---|---|---|---|
| 전용 임시 루트 | `/workspace/.tmp/iaas_real_exec_02/` | 실행 창 임시(후보별 하위 슬롯), 실행 후 정리 | 실행자 r/w, 실행 종료 후 비움 |
| 전용 출력·증거 루트 | `/workspace/downloads/iaas-real-exec-02/` | 결과 JSON·trace·fault/recovery 표·수집기 manifest·증거 스냅샷·로그 | 실행자 r/w, 개발자 읽기 전용 |
| 영속 원장(권고 A) | `/workspace/iaas-executor-ledger/` | `ledger.db`(WAL)·승인 사본·실행별 스냅샷·증거 인덱스 | 실행자 단독 `0700`, **임시 정리와 무관하게 영속** |
| 승인·명령 핀·래퍼 | `/workspace/downloads/iaas-real-exec-02/control/` (승인 후 배치) | 승인 레코드 사본, 승인 wrapper 사본·해시 핀, remap된 정책 사본 | 실행 전 고정, 실행 중 읽기 전용 |

- 영속 원장 대안(B: `/workspace/downloads/iaas-real-exec-02/ledger/`)은 `ready-02-executor-ledger-boundary.md` §2 참조 — hk가 A를 승인하지 않으면 B 또는 실행자 호스트 로컬 경로로 치환한다.

### 하위 레이아웃

```text
/workspace/.tmp/iaas_real_exec_02/
├─ adapter_sandbox/                       # adapter --sandbox (실행별 비움)
├─ mailbox/track_c/                       # mailbox TRACK_C remap 대상 (종료 시 scripts가 스스로 rmdir)
├─ e2e/iaas_offline_e2e_01/               # e2e temp_area.root remap 대상 (정책 검증: /workspace/.tmp/ + basename 일치)
├─ e2e_config/e2e_integration_policy.remapped.json   # 원본 정책에서 temp_area.root 1개 필드만 치환한 사본
├─ e2e_collector_state/                   # 수집 래퍼 상태·로그
├─ runtime/                               # runtime은 자체 임시 파일 미사용(예비 슬롯)
└─ run_meta/                              # 실행 잠금·시각·pid 기록

/workspace/downloads/iaas-real-exec-02/
├─ results/
│  ├─ runtime/runtime-test-results.json           # stdout JSON 문서 원문 캡처 (296 checks[])
│  ├─ adapter/adapter-test-results.json           # --out 결과 (128 checks[])
│  ├─ mailbox/mailbox-test-results.json           # --results 결과 (130 checks[])
│  ├─ mailbox/mailbox-e2e-demo-trace.json         # --trace 결과
│  └─ e2e/
│     ├─ e2e-test-results.json                    # 래퍼 경유 원형 test-results.json (109 checks[] + artifact_readback)
│     ├─ e2e-trace.json                           # 원형 trace
│     ├─ e2e-fault-point-results.json             # 원형 fault-point-results.json
│     ├─ e2e-recovery-invariant-results.json      # 원형 recovery-invariant-results.json
│     └─ e2e-collector-manifest.json              # 수집 계약: 109 ID 대조·해시·readback 판정·래퍼 핀
├─ evidence/
│  ├─ readonly-precheck-pre.json / readonly-precheck-post.json
│  ├─ hash-361-pre.json / hash-361-post.json
│  ├─ hash-legacy26-pre.json / hash-legacy26-post.json
│  ├─ ledger-snapshot-before.json / ledger-snapshot-after.json   # FCB-OBS-01 절차
│  └─ observed-resources-<candidate>.json                        # TR-GATE-03 실측
├─ logs/
└─ control/                               # 승인 레코드·wrapper 사본·정책 사본·명령 핀
```

## 2. 후보별 경로·CLI 확정표

| 순서 | 후보 | 기존 위험(EX-10 관측) | 확정 해법(동결 원본 무수정) | 확정 경로 인수 |
|---:|---|---|---|---|
| 1 | `runtime_v0284` (296) | 없음 — 파일 쓰기 없이 stdout JSON 출력, 자체 임시 파일 미사용 | CLI 무변경. Orchestrator가 stdout 원문 바이트를 `results/runtime/runtime-test-results.json`에 영속 + sha256 기록 | (위치 인수만) `/workspace/downloads/iaas-runtime-build-v0284` |
| 2 | `exec_adapter_v011` (128) | `--out` 기본값 `HERE/test-results.json`(동결 폴더), `--sandbox` 기본값 `/workspace/.tmp/iaas_transition_01/track_b`(이전 트랙) | CLI 인수로 전용 경로 지정(래퍼 불요): `--sandbox`·`--out` 반드시 명시 | `--sandbox /workspace/.tmp/iaas_real_exec_02/adapter_sandbox` · `--out /workspace/downloads/iaas-real-exec-02/results/adapter/adapter-test-results.json` |
| 3 | `durable_mailbox_v013` (130) | `--results`/`--trace` 기본값 동결 폴더; `TRACK_C = /workspace/.tmp/iaas_transition_01/track_c` 하드코딩(CLI 치환 불가) | `--results`/`--trace`로 출력 분리 + **승인 wrapper**(TRACK_C 상수만 전용 경로로 remap, 원본 파일 무수정) | `--results …/results/mailbox/mailbox-test-results.json` · `--trace …/results/mailbox/mailbox-e2e-demo-trace.json` · remap `TRACK_C=/workspace/.tmp/iaas_real_exec_02/mailbox/track_c` |
| 4 | `e2e_integration_v012` (109) | 기본 4출력이 동결 폴더(`HERE/test-results.json` 등), `--no-out`은 counts만, 정책 `temp_area.root=/workspace/.tmp/iaas_offline_e2e_01` 하드코딩 | **승인 wrapper**(E2E 109 수집기, `e2e_109_collector_spec.md`): 출력 4종→`results/e2e/`, temp→`/workspace/.tmp/iaas_real_exec_02/e2e/iaas_offline_e2e_01`, 정책 사본 temp 1필드 치환, 중첩 `--simulate-fail --no-out` 호출도 같은 래퍼로 재진입 | 래퍼 인수로만 지정 (동결 인수 목록 외 옵션 없음) |

- **금지 경로(쓰기 0이어야 함)**: 위 18개 동결 디렉터리 + 이전 의존성 4개 디렉터리, `/workspace/.tmp/iaas_transition_01/`, `/workspace/.tmp/iaas_offline_e2e_01/`, `/workspace/.tmp/iaas_cb_final_01/`, `/workspace/.tmp/iaas_consumer_boundary_01/`, `/workspace/.tmp/iaas_trust_closure_01/`, `/workspace/.tmp/iaas_readiness_01/`(이 작업 후 삭제), `/tmp`, `/workspace/dart`, `/workspace/iaas-interop/`.
- 정책 사본 치환은 `temp_area.root` **1개 필드만** 바꾼다(리뷰어가 원본↔사본 diff로 확인 가능; 원본 정책 SHA-256 `d442cac9561b1cb16403b58cf090189e1bda6a9ddb46be171b5e8fa5664a4d6e` 고정).
- E2E remap temp 경로는 정책 검증 조건 `str(ta).startswith("/workspace/.tmp/") and ta.name == "iaas_offline_e2e_01"`(e2e_integrator.py L241)을 그대로 만족한다: `/workspace/.tmp/iaas_real_exec_02/e2e/iaas_offline_e2e_01`.
- 출력 4종 파일명은 원형과 구분 가능하도록 `e2e-` 접두를 붙인다(내용은 원형 `results` 문서 그대로 — `results["resources"]["temp_area"]` 등 내부 기록도 remap 경로가 자연스럽게 기록됨).

## 3. 게이트 연결

- `ELR1-F07-G2` 확정 조건: "동결 원본 폴더가 아닌 승인된 전용 출력 디렉터리(원장 영속 위치 포함)로 전 후보 결과가 ONLY 쓰이고, 기본 경로가 동결 원본을 침범하지 않음이 확정" — 본 레이아웃이 초안을 확정했고, hk 승인 + PRE_EXEC 실측(기본 경로 미지정 시 차단 확인·전용 경로 쓰기만 발생 확인) 후 `CONFIRMED`.
- 남은 확인: (1) hk가 위 경로를 승인, (2) 실제 실행 전 빈 디렉터리 생성·권한 설정·초기 해시 기록, (3) E2E·Mailbox 래퍼가 PRE_EXEC에서 승인된 코드(해시 핀)로 고정.
