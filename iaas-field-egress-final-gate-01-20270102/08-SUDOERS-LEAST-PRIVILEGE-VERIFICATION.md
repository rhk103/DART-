# 08 — sudoers 최소 권한 검증 결과 (Astra v14.50 §6 / `PATCH-G02-6`)

> 작업 `IAAS-FIELD-EGRESS-FINAL-GATE-01` · 지배 사건 `IAAS-FIELD-ENV-BOUNDARY-01`
> 대상: `02-SCRIPTS-PATCHED/sudoers-iaas-audit`(설치 시 `/etc/sudoers.d/90-iaas-collector`, root:root 0440, `visudo -c -f` 검증).
> 이 결과는 **오프라인 정적 검증 + 합성 하네스 시험**이다. 실제 VM의 실제 `sudo`·`nft`·`bubblewrap` 바이너리 실행은 0회이며, 실제 경계 확인은 승인 후 실행 단계에서 수행한다.

## 1. 최종 sudoers 규칙 (iaas-audit에 허용된 제한 명령 11개)

```text
Defaults:iaas-audit !requiretty
iaas-audit ALL=(root) NOPASSWD: /usr/local/sbin/iaas-egress-allow refresh, /usr/local/sbin/iaas-egress-allow verify, /usr/local/sbin/iaas-egress-allow status, /usr/local/sbin/iaas-egress-allow prepare, /usr/local/sbin/iaas-egress-allow restore, /usr/local/sbin/iaas-collector append *, /usr/local/sbin/iaas-collector verify IAAS-*, /usr/local/sbin/iaas-collector head IAAS-*, /usr/local/sbin/iaas-collector probe-claim IAAS-*, /usr/local/sbin/iaas-collector probe-finish IAAS-*, /usr/local/sbin/iaas-collector probe-state IAAS-*
```

- 일반 셸·임의 명령·무제한 관리자 권한(`ALL=(ALL)`, `ALL : ALL`) 없음. `opc`의 기존 sudoers 규칙은 이 패키지가 변경하지 않는다.
- 와일드카드는 `iaas-collector append *`(첨부 경로)와 `iaas-collector verify|head|probe-claim|probe-finish|probe-state IAAS-*`(케이스 ID 제한)에만 있고, 수집기가 `CASE_RE`로 재검증한다.
- `iaas-egress-allow prepare`/`restore`는 **인자 없음**: 고정 경로 컨텍스트·소비 기록·설정만 읽고, 임의 경로·임의 호스트를 전달할 수 없다.

## 2. 역할별 판정 (Astra §6 세 확인 항목)

| 명령 | 역할 | 판정 | 최소 권한 근거 |
|---|---|---|---|
| `iaas-egress-allow refresh` | root 소유 allowlist 설정에서 nft 집합 갱신 | 기존 수용 | 호스트가 있으면 아래 결정 B 게이트가 강제됨(이번 보완). |
| `iaas-egress-allow verify` | nft 테이블 구조·집합 관측(게이트) | 기존 수용 | 읽기 전용. 호스트가 있으면 결정 B 게이트. |
| `iaas-egress-allow status` | 테이블 텍스트·호스트 수 관측 | 기존 수용 | 진단용, 게이트로 미사용. |
| `iaas-egress-allow prepare` | **신규**: 결정 B 소비 후 승인 범위 목적지 준비 | 수용 | 인자 0. root 전용 소비 기록·고정 컨텍스트 검증. 승인 호스트(tcp/443)만. 실패 시 기본 차단 유지. |
| `iaas-egress-allow restore` | **신규**: 기본 차단 복원·증거 | 수용 | 인자 0. 권한 축소 방향(집합 flush·빈 설정)만. 확대 불가. |
| `iaas-collector append *` | 제출 봉투 1건 append | 기존 수용 | `check_intake_file`: 고정 접수 디렉터리 내부, 심링크·비정규·세계 접근·크기·소유자 검증. |
| `iaas-collector verify IAAS-*` | 원장 체인·결속 재검증 최소 요약 | 기존 수용(EB-P02) | 원문 소비 기록 필드 미반환. |
| `iaas-collector head IAAS-*` | 원장 head·count 최소 요약 | 기존 수용(EB-P02) | 상동. |
| `iaas-collector probe-claim IAAS-*` | 단일 프로브 시작 상태 1회 기록 | 수용(R1-B04) | **이번 보완**: 입력 파일 경로·형식 검증(§3), root 전용 소비 기록·고정 컨텍스트·호스트·유효창 재검증, `O_EXCL+flock`, fsync 실패 시 rc13 fail-closed. |
| `iaas-collector probe-finish IAAS-*` | 종료 상태 1회 전이 | 수용(R1-B04) | **이번 보완**: 입력 파일 경로·형식 검증(§3), `PROBE_STARTED→PROBE_FINISHED` 단일 전이, fsync/디렉터리 fsync 실패 시 `durability_verified=false`·`recovery_required=true`·복구 마커·rc13(합격 확정 금지). |
| `iaas-collector probe-state IAAS-*` | 실행 상태 최소 조회 | 조건부→**수용(사용처 확정)** | 실행·복구 절차가 쓰는 최소 필드만 반환(§4). 쓰이지 않는 권한이 아님을 시험으로 고정. |

## 3. 상태 입력 파일 범위 (Astra §6-①)

`probe-claim`/`probe-finish` 입력 파일은 `_probe_input_path()`가 다음을 모두 만족할 때만 읽는다(실패 시 rc4, `ok=false`):

| 검사 | 거부 코드 |
|---|---|
| 경로가 비어 있지 않고 존재 | `PROBE_<KIND>_FILE_MISSING` / `PROBE_<KIND>_PATH_NOT_APPROVED` |
| `lstat` 기준 심링크 아님 | `PROBE_<KIND>_PATH_SYMLINK_REFUSED` |
| 정규 파일 | `PROBE_<KIND>_PATH_NOT_REGULAR_FILE` |
| 크기 ≤ 65536 B | `PROBE_<KIND>_FILE_TOO_LARGE` |
| `realpath`가 고정 접수 영역(`<prefix>/srv/iaas/intake`, root:iaas-audit 1730) 내부이고 디렉터리 자신이 아님 | `PROBE_<KIND>_PATH_NOT_APPROVED` |
| world 접근 비트(0007) 없음(verify 스크립트는 0600으로 생성) | `PROBE_<KIND>_FILE_WORLD_ACCESSIBLE` |
| 소유자가 root 또는 `iaas-audit`(production). offline-test 하네스에 한해 실행 테스트 사용자 euid 허용(프로필 분기) | `PROBE_<KIND>_FILE_OWNER_INVALID` |

- verify 스크립트는 claim/finish 입력을 `$INTAKE_DIR/.probe-claim-...json` / `.probe-finish-...json`(0600, `O_CREAT|O_EXCL|O_NOFOLLOW`)로만 생성하고 정리 트랩에서 삭제한다.
- 종료 결과(`probe-finish` 입력)는 **외부에서 제출된 주장**으로 취급된다: 결속기가 보호 종료 상태와 실제 보고서·증거를 직접 대조(§5)하기 전에는 합격 근거가 되지 않는다.

## 4. `probe-state` 최소 반환 필드 (Astra §6-③)

반환 JSON 키는 정확히 다음 10개이며 `state_doc`(원시 상태 문서)과 해시 값은 반환하지 않는다:

```text
ok, case_id, state, execution_id, started_at, finished_at, outcome, window_check,
durability_verified, recovery_required
```

- root 전용(비-root 직접 호출 rc3 `ROOT_REQUIRED`), `case_id`는 `CASE_RE`(아니면 rc2 `CASE_ID_INVALID`), `execution_id`는 `EXEC_REF_RE`(아니면 rc2 `PROBE_STATE_EXECUTION_ID_INVALID`), 상태 문서의 `case_id/execution_id` 불일치는 rc9 `EVIDENCE_PROBE_STATE_BINDING_MISMATCH`.
- `durability_verified=false`는 `recovery_required` 복구 마커가 있을 때, `recovery_required=true`는 마커 존재 또는 `state != PROBE_FINISHED`일 때다.

## 5. 오프라인 검증 증거

| 검증 항목 | 시험 |
|---|---|
| sudoers 정확히 11개 제한 명령, 최소 요약 출력 | `test_n10_apply_prep01_eb_p02.py::collector_output_minimal_and_no_raw_ledger_exposure` (기대값 9→11로 갱신, 취지 유지) |
| `visudo -c -f` 통과(하네스 fake visudo 정규식 11명령 반영) | `tests/tools/fakesys.py::cmd_visudo`, apply-option-b 시험 전건 |
| claim/finish 임의 경로·심링크·세계접근·비권한 호출 거부, 정상 접수 파일 성공 | `test_n19_final_gate_01.py::g02_probe_input_path_least_privilege_and_state_minimal_fields` |
| `probe-state` 최소 10필드·root 전용·case/id 검증 | 동일 시험 |
| claim/finish 내구성 실패 시 fail-closed | `test_n19…::g02_start_state_durability_unverified_blocks_probe_start`, `…::g02_finish_state_durability_unverified_requires_recovery_and_blocks_pass` |

## 6. 미확인·실행 전 잔여

- 실제 VM(`iaas-osval-01`)의 실제 `sudo`(env_reset/secure_path), 실제 `nft`, 실제 `visudo`, 실제 커널 fsync 동작은 오프라인 경계상 실행하지 않았다. 승인 후 실행 단계에서 설치 직후 `visudo -c -f`·`sudo -n -l` 확인과 `prepare`/`restore`/`probe-state` 실측을 수행해야 한다.
- CONDITIONAL 사유였던 ① 입력 범위 ② 종료 상태의 주장 지위 ③ 상태 조회 범위는 이 보완으로 코드·시험·증거에 고정되었다. 다만 최종 최소 권한 판정은 실 VM 배포 후 실측 확인이 필요하다.
