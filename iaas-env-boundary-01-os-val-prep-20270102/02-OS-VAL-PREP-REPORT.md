# 02 — 오프라인 교정·OS 검증 준비 보고 (`IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01`)

- 작업 성격: `OFFLINE_REMEDIATION / OS_VALIDATION_PREPARATION / NO_PRODUCTION_MUTATION / NOT_AN_EXECUTION_APPROVAL`
- 기준 패키지: `iaas-env-boundary-01-apply-prep-01-20270101` (커밋 `e3b7f6086310ef8bb293d82427a2031336b169d3`) — 기준 폴더는 읽기 전용, 수정 0 (`sha256sum -c` OK).
- 요구사항 출처: Astra `Handover v14.44` AP-S01·AP-S02·AP-S03 (`iaas-interop/inbox/IAAS-FIELD-ENV-BOUNDARY-01-APPLY-PREP-01/reply-raw.txt` §§6–9, §16.6, tail JSON).
- 결과 요약: **AP-S01·AP-S02·AP-S03 오프라인 마감 · 회귀 155/155 PASS(보존 147 + 신규 8) · 실제 OS 시험 NOT_RUN(절차 정정 완료) · 실제 실행 0회**
- 상태: `approval_issued=false`, `approval_consumed=false`, `field_pilot_authorized=false`, `real_execution=BLOCKED`, `authoring_state=LOCAL_PACKAGE_READY`, `publication_state=NOT_PUBLISHED_LOCAL_ONLY`

---

## 1. AP-S01 (Critical) — 롤백 데이터 보존·삭제 안전 경계

### 기준 코드의 결함 (APPLY-PREP-01 `rollback.sh`)
1. **순회 오류 무시** — `archive_verification_manifest()`(기준 466–491행)와 `archive_fsync()`(493–518행)가 `onerror` 없는 `os.walk()`를 사용했다. Python `os.walk`는 디렉터리 조회 오류를 기본적으로 무시하므로, 일부 디렉터리를 나열하지 못한 상태에서도 "나머지 순회 완료"를 정상 완료로 반환했다. 일반 파일 외 특수 항목(FIFO 등)은 `open()` 시도로 이어져 블록·실패 위험이 있었다.
2. **목록 오류를 빈 디렉터리로 처리 → 재귀 삭제** — 8단계 `run/input` 처리에서 검증된 아카이브가 없을 때 `sudo ls -A "$target" 2>/dev/null | grep -v ... || true`로 빈 디렉터리를 판정했다. `ls` 실패(권한/I/O)도 빈 출력으로 뭉개져 `sudo rm -rf -- "$target"` 경로에 도달할 수 있었다. 같은 패턴이 rmdir 실패 후 내용 확인과 소비 원장 파일 수 집계에도 있었다.
3. **경로 존재를 내용 보존으로 과대 표시** — `archive_failure_stop()`(기준 557–574행)은 다시 산출한 manifest를 판정에 쓰지 않고 `src`가 `DIR`이면 `originals_preserved_on_archive_failure=true`로 기록했다(경로 존재 ≠ 내용 검증).
4. **승인 카드 불일치** — 기준 `04-REVISED-HK-APPLY-CARD.md`는 디렉터리 제거가 빈 디렉터리 전용인 것처럼 서술했으나 실제 롤백은 검증된 아카이브가 있는 `run/input`에 `rm -rf`를 사용했다.

### 수정 (`02-SCRIPTS-OS-VAL-PREP/rollback.sh`)
- **엄격 순회 manifest** (`archive_verification_manifest`): `os.scandir` 재귀 순회로 교체. 기저 디렉터리 `lstat`, 각 디렉터리 `scandir`, 각 항목 `lstat`, 심볼릭 링크 `readlink`, 일반 파일 읽기/해시 어느 단계의 오류도 `{"error":"LIST_FAIL|LSTAT_FAIL|READLINK_FAIL|READ_FAIL:..."}` + 비정상 종료(1)로 즉시 실패. 일반 파일·심볼릭 링크·디렉터리 외 항목은 명시 규칙 없이 `UNSUPPORTED_ENTRY_TYPE:<rel>`로 **열지 않고** 보존·중단. 디렉터리 항목도 manifest에 `{"type":"dir"}`로 기록해 빈 하위 디렉터리 변화도 감지. `.ROLLBACK_IN_PROGRESS`(롤백 소유 마커)만 run 루트에서 제외.
- **엄격 fsync** (`archive_fsync`): 같은 `os.scandir` 순회. 조회/lstat/열기/fsync 오류 즉시 `FSYNC_FAIL`로 실패, 특수 항목 실패, 심볼릭 링크는 부모 디렉터리 fsync로 커버.
- **아카이브 실패 시 내용 검증 분리** (`archive_one` + `archive_failure_stop`): manifest 성공 직후 사전 baseline(`orig-<sub>.json`, etc-iaas는 sha256)을 기록. 실패 보고에서
  - `originals_preserved_on_archive_failure` = 경로 존재(`ORIGINAL_PATH_PRESENT=true|false`),
  - `originals_content_verified_on_archive_failure` = `PRESERVATION_STATE=ORIGINAL_CONTENT_VERIFIED`(재순회 manifest/sha가 baseline과 정확히 일치) 또는 `PRESERVATION_STATE=PRESERVATION_UNVERIFIED`(baseline 없음·재순회 실패·불일치)로 분리.
  - stderr도 `original_path_present=... preservation_state=...`만 보고하며, 내용 미확인 상태에서 "originals intact"라고 주장하지 않는다. `protections_kept_on_archive_failure` 문구도 삭제 중단 사실만으로 정정.
- **`run/input` 삭제 경계** (8단계):
  - `dir_listing_state(dir, allow_marker)` — `sudo -n python3 --iaas-dir-listing`으로 `os.scandir` 수행, `EMPTY[:marker]` / `CONTENT:<n>` / `ERROR:<detail>`만 반환. 실패를 절대 EMPTY로 바꾸지 않는다.
  - **검증된 아카이브 없음** → `EMPTY`일 때만 rollback 소유 `.ROLLBACK_IN_PROGRESS`(run 루트)를 `sudo rm -f --`로 명시 제거한 뒤 `sudo rmdir --`(비재귀). 내용 존재(`CONTENT`)는 보존 + `unexpected_content_preserved=false`. 조회 오류(`ERROR`)는 보존 + `directory_listing_verified=false`(critical → `ROLLBACK_FAILED` rc32). **이 경로에서 `rm -rf`는 코드에 존재하지 않는다.**
  - **검증된 아카이브 있음**(`archived-<sub>.json`) → 엄격 재순회 manifest가 성공하고 아카이브 manifest와 문자열까지 동일하며 신원(owner/group/mode) 일치일 때만 그 검증된 트리를 `rm -rf`로 제거. 재순회 실패는 보존 + `directory_listing_verified=false`.
  - 일반 생성 디렉터리의 rmdir 실패 후 확인과 `CONSUME_DIR` 소비 파일 수 집계도 같은 엄격 조회(`consumed_files_count`)로 교체(실패 시 `consumption_ledger_preserved=false`, critical).
- 전체 `rollback.sh` 내 `rm -rf`는 `$WORK` 임시 정리 trap과 **검증된 아카이브 경로 전용 1곳**뿐임을 grep으로 확인.
- `04-REVISED-HK-APPLY-CARD.md` §1-7·§4-4의 삭제 범위 문구를 위 구현과 정확히 일치시켰다.

### 실패 주입 시험 증명 (`tests/cases/test_n12_os_val_prep_ap_s.py`, 6개 전부 PASS)
| 시험 | 주입/확인 | 결과 |
|---|---|---|
| `prefix_ap_s01_oswalk_and_ls_swallow_listing_errors` | 000 디렉터리에서 `os.walk()`(onerror 없음) → `{}`, 기존 `ls -A 2>/dev/null \|\| true` → `EMPTY`, 이어서 `rm -rf`가 원본 삭제 — 기존 경로 반례 재현 | PASS (반례 재현) |
| `archive_traversal_error_stops_before_deletion` | `input/sealed-dir` 000(비추적) → 아카이브 manifest `LIST_FAIL:sealed-dir` → rc33, `ORIGINAL_PATH_PRESENT=true`·`PRESERVATION_STATE=PRESERVATION_UNVERIFIED`, 삭제 action 0, 원본 내용·nft/sudoers/소비 보존 | PASS |
| `archive_non_regular_entry_fails_closed_without_hang` | `input/pipe.fifo` → manifest가 열지 않고 `UNSUPPORTED_ENTRY_TYPE:pipe.fifo`로 실패, rc33, FIFO 보존, 소요 1.3s(블록 없음) | PASS |
| `archive_copy_failure_reports_original_content_verified` | `cp` 실패 주입(rollback-archive) → rc33, baseline 존재 → `PRESERVATION_STATE=ORIGINAL_CONTENT_VERIFIED`, 원본 내용 일치, 보호 유지 | PASS |
| `empty_unarchived_dirs_removed_with_rmdir_only` | 정상 롤백에서 `rm`/`rmdir` 호출 기록 → run/input에 재귀 `rm` 0회, `rmdir` 호출 존재, rc0 VERIFIED, 소비 보존 | PASS |
| `unverified_archive_listing_failure_preserves_and_fails_closed` | nft delete 시점에 input에 late 파일 주입 + 감시 후 목록 프로브 실패 주입 → 보존 + `directory_listing_verified=false` → rc32 ROLLBACK_FAILED, late 파일 내용 보존 | PASS |

---

## 2. AP-S02 (Critical) — 실제 Linux 시험 절차의 격리 경계 정정

### 기준 문서의 결함 (APPLY-PREP-01 `07-REAL-LINUX-PERMISSION-TEST-PROCEDURE.md`)
- 상단·§2가 시험 전체를 "읽기 전용 + 임시(ephemeral) 자원만"으로 설명했으나, R3~R5는 설치기 실행을 통해 실제 `groupadd/useradd iaas-audit`(기준 `apply-option-b.sh` 1017–1023행), 실제 `nft` 테이블, 실제 계정 제거(기준 `rollback.sh` 814–825행)를 수행할 수 있다. `IAAS_ROOT_PREFIX`는 **파일 경로만** 바꾸며 OS 사용자 DB·커널 nft를 격리하지 않는다.
- R4는 설계상 자동 롤백 없이 stale manifest와 생성 자원을 남기므로, 패키지 롤백과 독립적인 외부 복원 경계가 필수인데 절차에 없었다.
- R1/R2가 `$T` 안에 만드는 root 소유 0700/0600 자원은 일반 사용자 trap 정리로 항상 제거된다는 보장이 없었다.
- §1 체크섬이 패키지 루트에서 `ARTIFACT-MANIFEST.sha256`을 검사하도록 되어 있었으나 그 10개 항목은 설치 스크립트 디렉터리 기준 파일명이라 정상 패키지에서도 실패할 수 있었다.
- 독립 시험 환경에서 `apply-option-b.sh`의 DART 무영향 게이트(기준 1192–1214행, rc28)와 "독립 환경은 DART 비대상" 서술의 판정 분리가 불명확했다.

### 개정 (`07-REAL-LINUX-PERMISSION-TEST-PROCEDURE.md`)
- **시험 분류 명시**(§0): A. 제한된 임시 파일 권한 시험(시스템 계정/방화벽/서비스 변경 없음) = R1~R2 / B. **실제 OS 변경 가능(HOST-MUTATING)** = R3~R5 / C. 실제 설치 후 권한·커널 시험 = R6~R9. R3~R5를 읽기 전용으로 취급하지 않음을 명문화.
- **운영 DART Oracle VM 결함 주입 절대 금지** 명시. R3~R5는 HK가 별도 승인한 **독립·폐기·복원 가능 Linux 환경**에서만 수행.
- **사전 중단 게이트**(§1): G0 별도 HK 명시 승인(대상 환경·변경 범위·복원 경계·실행 상한·시간창·서명) 없으면 STOP / G1 운영 DART VM 아님 확인(유닛·러너, DART 경로, 운영 호스트 ID 비교, 5432 리스닝 검토; 하나라도 해당 시 ABORT) / G2 외부 스냅샷·재구성 등 **패키지 롤백과 무관한 독립 복원 경계**(R4 복원은 패키지 롤백 비의존) / G3 체크섬 기준 분리(`SHA256SUMS.txt`는 패키지 루트, `ARTIFACT-MANIFEST.sha256`은 `02-SCRIPTS-OS-VAL-PREP`로 `cd` 후 검증, 둘 다 OK 기록) / G4 시험 전후 상태 스냅샷·임시 키 전용·실제 인증정보 금지 / G5 R3~R5 전용 환경 게이트(`ISOLATED_DISPOSABLE_ENV_CONFIRMED=1`, `EXTERNAL_RESTORE_POINT_VERIFIED=1` 미설정 시 R3~R5 명령 진입 금지).
- **정리·검증**(§11): root 소유 임시 자원 정리(`sudo -n chmod -R u+rwX "$T"; sudo -n rm -rf -- "$T"`), 임시 키 잔존 0, 사용자/그룹·nft·sudoers·경로·유닛·수신 포트 전후 diff, 외부 복원 방법 기록을 모두 만족해야 `CLEANUP_VERIFIED`; 미확인 시 PASS 금지.
- **판정 분리**(§9.3): 독립 환경 DART 4종은 비설치 사실 입증 시에만 비대상(독립 환경 설치기는 rc28 + `DART_UNAFFECTED_VERIFIED=false`가 정상 설계이며 운영 무영향 PASS가 아님), 운영 VM DART 4종+sshd+postgres는 필수 게이트 유지, 독립 환경 결과의 운영 승격 금지.
- R5 합격 기준을 AP-S03 산출물(`timing` 분리 시각 순서·`watchdog_targets` PID 종료·`watchdog_termination_confirmed=true`·기한 초과에도 복구/증거 보존)에 맞춰 갱신.

---

## 3. AP-S03 (High) — `10.3s` vs `19.05s` 정확한 원인과 수정 후 wall-clock·PID 종료 증거

### 3.1 원인 규명 (기준 패키지 원문 대조)

| 근거 (기준 `APPLY-PREP-01`) | 실제 기록 |
|---|---:|
| `02-APPLY-PREP-REPORT.md:82` (N09 10번 항목) | "watchdog이 단계를 끊고 **10.3초 내** rc24 롤백 VERIFIED" |
| `logs/test-run.log:279` | `[PASS ] 138 ... watchdog_enforces_wall_clock_on_blocked_step (19.05s)` |
| `logs/test-run.log:280` | 테스트가 반환한 상세: "rc24 rollback VERIFIED **in 19.1s**" |
| `logs/results.json:869` | `duration_s: 19.05` |
| 기준 `tests/cases/test_n09_apply_prep01_eb_p01.py:273-287` | `t0 = time.time()` → `do_apply(...)` → `elapsed = time.time() - t0`; 합격 조건 `elapsed < 25` |

- **`10.3s`는 어떤 로그·results·테스트 출력에도 없는 미측정 서술이다.** 기준 보고서 작성 시 "적용 기한 10초"에 가까운 값(10.3초 부근에 정지, 나머지 약 9초를 복구에 사용했을 가능성)을 측정값처럼 기재했으나, 그 시점을 분리한 원시 기록은 존재하지 않는다.
- **`19.05s`는 "감시자 정지 시간"이 아니라 테스트 함수 전체의 벽시계다.** `t0`가 `do_apply()` 호출 전에 찍혀 키 생성(`h.gen_key()`, Ed25519 키·allowed_signers)·결정 서명·철회 원장 생성 + 설치기 preflight + 기한 대기 + 감시자 TERM→1초 sleep→KILL + 롤백(아카이브 점검·자원 제거·사후 검증) 전체가 한 숫자에 합산됐다. `run_tests.py`의 `duration_s`도 같은 함수 벽시계다.
- **기준 감시자의 추가 결함**: ① 정수 초 비교 `elapsed > limit`라 실행 시작 후 **11.0초 이후**에야 트리거(기한 대비 최대 +1초 이상 지연), ② 종료 신호 전송 실패를 `|| true`로 무시, ③ 신호 후 대상 PID 종료를 확인하지 않음, ④ 자식은 모두 같은 uid(테스트 더블)라 실제 `sudo`로 권한 상승한 root 자손 종료는 미검증, ⑤ 시각 분리 필드·이벤트 기록 없음.

### 3.2 수정 (`02-SCRIPTS-OS-VAL-PREP/apply-option-b.sh`, `rollback.sh`)
- **정확한 기한 트리거**: `START_EPOCH_MS`(ms)·`START_ISO_UTC` 기록 후 감시자는 `deadline = start + max_elapsed_seconds*1000`에서 `now >= deadline`이면 즉시 트리거(0.2초 폴링 → 기한 후 수십 ms 내). `enforce_limits` 경과 검사도 ms 기준 `>= limit`로 정렬.
- **구조화 이벤트**: 감시자(Python)가 `iaas.env_boundary.watchdog_event.1`을 원자적으로 기록: `apply_started_at_utc/epoch_ms`, `deadline_at_*`, `watchdog_triggered_at_*`, `mutation_stopped_at_*`(모든 자손 종료 확인 시각), `all_terminated`, `termination_confirmed`, `targets`(PID별 uid·신호 방식/rc·`exited`/`terminated`·확인 시각), `termination_grace_ms`, `kill_confirm_wait_ms`. 트리거 즉시 `watchdog-triggered` 마커를 남기고, 설치기는 트리거 시 감시자를 죽이지 않고 완료를 기다린다.
- **자손 종료·확인**: `/proc`에서 설치기(`$$`) 자손 전체(감시자 자신·자기 자손 제외)를 스냅샷 → TERM → 1초 유예 동안 0.05초 폴링(신규 자손 포함 재스캔) → 생존자 KILL → 2초까지 확인. 직접 `os.kill`이 `PermissionError`면 `sudo -n kill -s TERM|KILL <pid>`로 폴백(권한 상승 자손용). 종료 판정은 `/proc/<pid>` 부재 또는 zombie(`Z`, 실행 중 아님). 하나라도 살아 있으면 `all_terminated=false`, `mutation_stopped_at_epoch_ms=null` → fail-closed.
- **복구와 기한 분리**: 기한 트리거 후에도 `rollback_on_failure`가 필수 롤백·증거 보존을 그대로 수행하고 `rollback.sh`에 `--watchdog-event`를 전달. `rollback_on_failure`는 종료 미확인 시 `failure_reason`에 `WATCHDOG_TERMINATION_UNCONFIRMED`를 추가하고, 정지 단계 반환 직후(rc 무관) 감시자 마커를 확인해 기한 원인으로 롤백한다.
- **롤백 보고서(`rollback_report.3`)**: `timing` 블록에 `rollback_started_at_*`, `rollback_completed_at_*`, `rollback_duration_ms`와 감시자 이벤트의 `apply_started_at/deadline_at/watchdog_triggered_at/mutation_stopped_at`, `execution_deadline_exceeded`, `termination_confirmed`, `watchdog_targets`, `mutation_phase_ms`, `recovery_after_mutation_stop_ms`, `total_elapsed_to_rollback_complete_ms`, `timing_note`를 기록. 체크 `watchdog_event_valid`·`watchdog_termination_confirmed` 추가 — 이벤트 누락/손상/미확인은 critical → `ROLLBACK_FAILED` rc32(성공·VERIFIED 주장 금지), 복구·증거 보존은 계속 수행.

### 3.3 수정 후 실측 (제출 `logs/results.json`·`logs/test-run.log` 기준)

신규 `test_n12_os_val_prep_ap_s::watchdog_deadline_child_exit_proof` (제한 10초, 정지 주입 30초, 파이프라인 6-worker 병렬 실행 1회):
- **분리 시각** (`timing`, apply_started 기준):
  - `deadline - apply_started = 10,000 ms` (정확)
  - `watchdog_triggered = +10.05s` (기한 +0.05s; 0.2s 폴링)
  - `mutation_stopped = +10.06s` (트리거 +0.01s; TERM 후 즉시 전 자손 종료 확인, KILL 불필요)
  - `rollback_started = +10.12s`, `rollback_completed = +14.29s` (복구 4.17s)
  - `mutation_phase_ms ≈ 10.06s`, `recovery_after_mutation_stop_ms ≈ 4.23s`, `total_elapsed_to_rollback_complete_ms ≈ 14.29s`
  - 적용 실행 전체 벽시계 **15.71s** (< 25s 합격 상한, 30초 주입 정지보다 14초 이상 이전 종료). 2회 전체 회귀에서 15.09–15.72s 범위.
- **자식 PID 종료 증명**: 정지 단계(nft)가 시작 시 PID 파일에 `pid=1104, sleep_s=30.0, started_epoch` 기록. 시험 시점에
  - PID 1104는 `/proc/1104/stat` 상태 `Z`(zombie, 실행 중 아님) — ALIVE 아님,
  - PID 파일 `.completed` 마커 **부재** → 30초 sleep이 자연 완료되지 않음,
  - 검증 시각 < `started_epoch + 30` (30초 자연 완료 전에 종료 확인),
  - `timing.watchdog_targets`에 PID 1104가 포함되고 `term_sent=true`, `terminated=true`, `exited=true`, `confirmed_at_epoch_ms == mutation_stopped_at_epoch_ms`, `signals`에 `SIGTERM` 기록,
  - `checks.watchdog_termination_confirmed=true`, `watchdog_event_valid=true`, `rollback_status=ROLLBACK_VERIFIED`, rc24.
- **미확인 종료 fail-closed 시험**(`rollback_watchdog_termination_unconfirmed_fails_closed`): 합성 이벤트 `all_terminated=false`로 롤백 실행 → rc32 `ROLLBACK_FAILED`, `watchdog_termination_confirmed=false`(fail-closed), `srv/iaas` 제거·소비 기록 보존(필수 복구/증거는 기한 초과와 무관하게 수행됨); 대조군 `all_terminated=true` → rc0 `ROLLBACK_VERIFIED` + 분리 시각 그대로 보고.
- **보존 시험 재확인**: `test_n09::watchdog_enforces_wall_clock_on_blocked_step` PASS(테스트 함수 전체 벽시계 18.68s — 키 생성·fixture·10초 기한·종료 확인·복구 포함), `test_n07::execution_limits_enforced_elapsed` PASS(적용 실행만 18.37s, 합격 조건 <20 유지). 상세 문자열도 "전체 테스트 벽시계이며 단계별 시각은 롤백 보고서 `timing`에 기록"으로 정정.
- **정직한 한계**: 오프라인 하네스의 자식은 모두 같은 uid라 `sudo -n kill` 폴백(서로 다른 root 소유 자손)의 실제 커널 집행은 **NOT_RUN**이다(합성 이벤트로 계약만 검증). R5 실제 OS 시험(§7 절차)에서 확인한다.

---

## 4. 회귀 시험 전체 결과 (오프라인, 실제 VM 실행 0회)

- 실행: `IAAS_TEST_WORKERS=6 python3 tests/run_tests.py` → **total=155 PASS=155 FAIL=0 ERROR=0 SKIP=0** (211.24s), 테스트별 임시 루트·임시 Ed25519 키 종료 시 삭제.
- 로그: `logs/results.json`, `logs/test-run.log`, `logs/syntax-check.log`.

| 모듈 | 건수 | 비고 |
|---|---:|---|
| `test_n01_result_integrity` | 25 | 보존 (변경 없음) |
| `test_n02_authority` | 22 | 보존 |
| `test_n03_isolation` | 20 | 보존 |
| `test_n04_permissions_contract` | 6 | 보존(합성 fixture 패키지명 문자열만 신규 패키지명으로 갱신) |
| `test_n05_apply_rollback` | 12 | 보존 |
| `test_n06_evidence` | 17 | 보존(fixture 패키지명 갱신) |
| `test_n07_patch01` | 21 | 보존 |
| `test_n08_integrated` | 5 | 보존(fixture 패키지명 갱신) |
| `test_n09_apply_prep01_eb_p01` | 10 | 보존(감시자 시험 상세 문구만 정정, 합격 조건 유지) |
| `test_n10_apply_prep01_eb_p02` | 5 | 보존(fixture 패키지명 갱신) |
| `test_n11_apply_prep01_eb_p03` | 4 | 보존(fixture 패키지명 갱신) |
| **보존 합계** | **147** | 기존 테스트 ID·함수명 전부 불변 |
| `test_n12_os_val_prep_ap_s` | **8** | 신규: AP-S01 6 + AP-S03 2 |
| **전체** | **155** | FAIL 0 · ERROR 0 · SKIP 0 |

- 하네스 변경은 테스트 전용 `tests/tools/fakesys.py`에 실패 주입 훅(`TEST_FAKE_RECORD_RM_CALLS`, `TEST_FAKE_NFT_SLEEP_PIDFILE`, `TEST_FAKE_PLANT_FILE`/`TEST_FAKE_PLANT_CHMOD000_DIR`, `TEST_FAKE_SUDO_FAIL_PY_PROBE_MATCH`) 추가와 `tests/tools/harness.py`의 `SCRIPTS` 경로(`02-SCRIPTS-OS-VAL-PREP`)·합성 fixture 패키지명 갱신뿐이다. 프로덕션 스크립트에 테스트 훅은 없다.
- `bash -n` 6/6 + 래퍼 1 OK, `py_compile` 19파일 OK, JSON parse 4파일 OK (`logs/syntax-check.log`).

---

## 5. 명시적 `NOT_RUN` 목록 (이번 패키지에서 실행·증명하지 않음)

- 실제 Linux 커널 권한 시험 **R1~R9 전부** — `07` 절차서만 정정, 실행 0회. R3~R5는 독립·폐기 가능 환경 + HK 별도 승인 없이는 실행 금지.
- 실제 Oracle VM/DART VM에 대한 `apply-option-b.sh --execute`·`rollback.sh` 복구·`iaas-audit` OS 계정 생성/로그인·실제 sudoers 5명령 집행.
- 실제 커널 DAC(0700/0600 보호 경로 EACCES)·실제 `sudo -n` 권한 상승, 실제 `nft` 테이블/drop 카운터·`bwrap` 네임스페이스·`ssh-keygen -Y verify`, 실제 `/etc/machine-id` 호스트 결합.
- 실제 권한 상승(root) 자손 프로세스에 대한 감시자 신호 집행과 `sudo -n kill` 폴백의 실제 커널 동작(오프라인은 동일 uid 자식 종료 확인·합성 이벤트 fail-closed 계약까지).
- 실제 HK 개인키 서명·실제 결정 원장 등록/소비·실제 Pickle App Suspend/복원(TRACK A)·실제 DART 유닛/sshd/postgres 상태·실제 코드/인증정보/운영 DB/외부 AI 모델 호출/유료 서비스.
- `FIELD-PILOT`·`REAL_663`·`HK-D7`·`DG-3~DG-6`·`D-03`·`FV`.
- 추가 비용 0의 기존 독립 관리 Linux 환경 보유·복원성(UNVERIFIED 유지 — HK 제공 사실 확인 필요).

---

## 6. 부작용·경계 확인

- 운영 VM·Oracle VM·DART VM 변경 0, GitHub 쓰기/푸시/커밋 0, Pickle App 변경 0, 실제 인증정보/DB 접근 0, 외부 AI 호출 0, 유료 사용 0.
- 기준 `APPLY-PREP-01` 폴더 수정 0(`sha256sum -c` 재확인 OK). 이 패키지는 로컬에만 존재하며 게시·푸시하지 않았다.
- 실제 이름·이메일·IP·워크스페이스 ID 없음(민감정보 스캔 `PASS_0_HITS`, 20패턴=20불리언). `06-BILLING-EVIDENCE-01.md/.json`은 기준 해시와 동일(무수정 승계).
