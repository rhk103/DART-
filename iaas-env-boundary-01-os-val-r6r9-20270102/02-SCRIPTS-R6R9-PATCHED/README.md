# 02-SCRIPTS-R6R9-PATCHED — `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-R6R9-01` (R1~R5 패치본 + F-3 삭제 실패 처리 완료 + v14.45 승계 안전 조건 3건)

> 이 디렉터리는 `02-SCRIPTS-R1R5-PATCHED/`(커밋 `b591bae0`)의 사본에 v14.46 요구 **F-3 삭제·재확인 실패 처리**와 v14.45 승계 안전 조건(롤백 마커 보존·관측 오류 부재 오판 금지·프로세스 종료 미확정 시 허위 성공/파괴적 복구 금지)을 국소 보완한 것이다. 변경 3파일(`iaas-egress-allow.sh`, `rollback.sh`, `apply-option-b.sh`) + `ARTIFACT-MANIFEST.sha256`·README; 나머지 7종 설치 파일은 바이트 동일.

## R6R9 로컬 마감 (2027-01-02, v14.46 §4.3·§12·§14.6)

| 항목 | 보완 내용 |
|---|---|
| **F-3 삭제 실패 처리** (`iaas-egress-allow.sh`) | `init`이 테이블 생성 직후 **소유 지문**(counter 정규화 listing sha256)을 기록. 생성 후 실패 시 ① 지문 대조로 이번 호출이 만든 객체인지 확인(불일치 `DIFFERENT_OBJECT`는 삭제 금지) ② `nft delete` rc를 기록(무시 금지) ③ `table_state_strict` 3상태 재조회(ABSENT/PRESENT/QUERY_ERROR — 조회 실패를 부재로 보지 않음) ④ 삭제 rc0 **및** 재조회 ABSENT일 때만 제거 확인·`E_TABLE_VERIFY` rc8, 그 외는 `EGRESS_INIT_CLEANUP` 구조화 JSON + `E_CLEANUP_RECOVERY_REQUIRED` **rc12**(residual/recovery_required=true)로 별도 기록, 부재 확인 전 "removed" 주장 없음. `verify`/`refresh`도 테이블 상태 조회 오류를 부재로 처리하지 않고 `E_TABLE_STATE_UNVERIFIED` rc8 |
| **롤백 마커 보존** (`rollback.sh`) | 사전 존재하는 `.ROLLBACK_IN_PROGRESS`(파일·링크·기타·상태 불명)는 **충돌**로 분류해 기존 내용 보존·무변경·삭제 중단(rc30 `MARKER_COLLISION`/`MARKER_STATE_UNVERIFIED`). 마커는 이번 롤백만의 토큰(내용+root 소유)을 기록해 생성하고 제거 직전 신원 재확인. 아카이브 매니페스트는 run 루트 top-level 마커만 제외하며 `input` 동일명 파일은 원본으로 아카이브·보존 |
| **관측 오류 ≠ 부재** (`rollback.sh`, `apply-option-b.sh`) | 롤백 nft 상태 조회를 3상태로 전환(`PRESENT/ABSENT/ERROR`), 조회 오류는 `nft_table_absent=false`로 critical. watchdog는 `/proc` 관측 오류·빈 대상 목록·개별/flags/시각 불일치를 `termination_confirmed=false`로 fail-closed(허위 성공 금지) |
| **종료 미확정 시 보호 유지** (`rollback.sh`) | `--watchdog-event`가 유효하나 종료 미확정/불일치면 아카이브·삭제·보호 해제를 수행하지 않고 증거·원본·nft/sudoers/헬퍼를 그대로 보존한 채 rc32 `ROLLBACK_FAILED`로 중단 |

오프라인 회귀: **175/175 PASS** = R1~R5 164건 보존(승계 규칙 반영으로 기대값 2건 수정: 재시도 마커 충돌 rc30·미확정 watchdog 보존) + `tests/cases/test_n14_osval_r6r9_safety.py` 신규 11건.

---

# (R1~R5 기록) 02-SCRIPTS-R1R5-PATCHED

> 이 디렉터리는 `02-SCRIPTS-OS-VAL-PREP/`(OS-VAL-PREP-01, 커밋 `18e97037`)의 사본에 R3~R5 실제 Linux 실증에서 발견된 **F-1~F-3**을 국소 패치한 것이다. 패치 파일 3종(`verify-boundary-negatives.sh`, `iaas-egress-allow.sh`, `apply-option-b.sh`)과 그에 따른 `ARTIFACT-MANIFEST.sha256`·이 README만 바뀌었고 나머지 8종은 바이트 동일하다.

## R1~R5 실증 후 F-1~F-3 패치 (2027-01-02)

| ID | 등급 | 원인(실증) | 수정 |
|---|---|---|---|
| F-1 | HIGH | `verify-boundary-negatives.sh` `sbx()`의 `--run-id "neg-$rid-$$"`에 `zone` 누락 — `tool`/`client` 양쪽 `nodart`가 같은 run-id를 써서 실 Linux 배타적 `mkdir`(run-isolated-audit.sh `E_RUNID` rc5)과 충돌, `client_dart_paths_absent` FAIL | `--run-id "neg-$zone-$rid-$$"` (zone 포함) — 빌드 24/24 PASS·충돌 0건 |
| F-2 | MEDIUM | `offline-test` + 비어 있지 않은 `IAAS_ROOT_PREFIX` 모드가 `sudo`의 `env_reset`/`secure_path`로 prefix·프로파일·PATH 스텁을 전달받지 못해 egress helper가 호스트 allowlist를 읽고 rc9 `ALLOWLIST_CONFIG_MISSING`(그 전에 HK 결정 단일 소비가 이미 발생) | `apply-option-b.sh`에 **HK 검증·소비 이전** `E_OFFLINE_SUDO_BOUNDARY`(rc2) 사전점검 추가 — 배달 누락 항목을 명시하고 승인 소비 0. **production 프로파일 경계 불변**(prefix/`--hk-now`/`--verifier`/`--scripts-dir` 거부 유지, 새 점검은 production에서 미실행) |
| F-3 | MEDIUM | `iaas-egress-allow.sh init`가 allowlist 파싱 전에 `nft -f -`로 실커널 테이블 `inet iaas_egress`을 생성 — 파싱 실패(rc9/10/11) 시 테이블이 잔존하고 manifest 미기록으로 롤백이 "기존 테이블"로 보존 | `init`에서 **allowlist 파싱·해석·전역 유니캐스트 검증을 먼저** 수행하고, 테이블 생성 후 실패 시 이번 호출이 만든 테이블을 EXIT 트랩으로 삭제 — 실패 주입 시 잔존 0건 |

오프라인 회귀: **164/164 PASS** = 기존 155건 보존 + `tests/cases/test_n13_osval_r1r5_f1_f3.py` 신규 9건(반례 재현 3 + 수정 검증 6). 기존 5개 E2E 시험의 고정 `issued_at` 픽스처(`2027-01-02T00:40:00Z`)가 실제 소비 시각을 지나면서 시간경과로 실패하던 것은 픽스처를 미래 고정값(`2099-01-01T00:00:00Z`)으로 교체해 해소했다(단언·검증 로직 불변).

---

# (원본 README — AP-S01/S03 당시 기록)

## `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01` 오프라인 교정 스크립트

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01` (다음 통합 작업 `IAAS-FIELD-ENV-BOUNDARY-01-OS-VALIDATION-01`의 오프라인 교정·실제 OS 검증 준비 부분)
- 성격: `OFFLINE_REMEDIATION / OS_VALIDATION_PREPARATION / NO_PRODUCTION_MUTATION / NOT_AN_EXECUTION_APPROVAL`
- 기준: `APPLY-PREP-01` 패키지(커밋 `e3b7f608`) — 기준 폴더는 수정하지 않았다. Astra `Handover v14.44` AP-S01~AP-S03.
- 방향: **Option B 단일 유지** · `BILLING-EVIDENCE-01` 스냅샷 무수정 승계 · 기존 147개 회귀시험 전부 보존 + AP-S01/AP-S03 신규 8개.
- 검증: 로컬 오프라인 시험 **155/155 PASS**, `bash -n` OK, `py_compile` OK, JSON 파싱 OK (`logs/`). 운영 VM·GitHub·Pickle App·푸시 실행 0회.

## 이번 패치에서 바뀐 것 (AP-S01 / AP-S03)

| 파일 | AP-S01 (롤백 보존·삭제 안전 경계) | AP-S03 (실행 기한·종료 확인·시각 분리) |
|---|---|---|
| `rollback.sh` | ① `archive_verification_manifest`/`archive_fsync`를 `os.scandir` 기반 엄격 순회로 교체: 디렉터리 조회·lstat·readlink·읽기·fsync 오류를 전부 실패로 처리(기존 `os.walk` 오류 무시 없음), 일반 파일·심볼릭 링크·디렉터리 외 특수 항목(FIFO/소켓/장치)은 명시 규칙 없으면 `UNSUPPORTED_ENTRY_TYPE`로 보존·중단(열지 않아 블록 없음). 디렉터리 항목도 manifest에 기록. ② `archive_failure_stop`이 경로 존재(`ORIGINAL_PATH_PRESENT`)와 내용 검증(`ORIGINAL_CONTENT_VERIFIED` / `PRESERVATION_UNVERIFIED`)을 분리 보고(사전 baseline manifest/sha 대조; 실패 전 baseline 없으면 절대 내용 검증 주장 안 함). ③ `run/input` 삭제: **검증된 아카이브가 없으면 재귀 삭제 금지** — 엄격 목록 조회(`dir_listing_state`: `EMPTY`/`CONTENT`/`ERROR`)로 빈 디렉터리 확인 시에만 롤백 소유 `.ROLLBACK_IN_PROGRESS` 명시 제거 + `rmdir`; 내용 존재는 보존, 조회/순회 오류는 보존 + `directory_listing_verified=false`(critical, rc32). 검증된 아카이브가 있으면 엄격 재순회 manifest가 아카이브 manifest와 **정확히 동일**하고 신원 일치일 때만 재귀 제거. ④ 일반 디렉터리 rmdir 실패 후 목록 확인·소비 원장 파일 수 확인도 같은 엄격 조회로 전환(오류를 0/빈 것으로 바꾸지 않음). | ⑤ 롤백 보고서 schema `rollback_report.3`에 `timing` 블록 추가: `rollback_started_at/completed_at`, `--watchdog-event FILE`이 주어지면 `apply_started_at / deadline_at / watchdog_triggered_at / mutation_stopped_at / rollback_started_at / rollback_completed_at`과 `policy_limit_seconds`, `watchdog_targets`, `mutation_phase_ms`, `recovery_after_mutation_stop_ms`, `total_elapsed_to_rollback_complete_ms`를 분리 기록. ⑥ 체크 `watchdog_event_valid` / `watchdog_termination_confirmed` 추가 — 이벤트 누락·손상·종료 미확인은 fail-closed(critical, `ROLLBACK_FAILED` rc32)이며 복구·증거 보존은 그대로 수행. |
| `apply-option-b.sh` | – | ① 감시자를 Python 이벤트 기반으로 교체: `apply_started(ms)` + `limit` = 정확한 `deadline`에 트리거, `/proc` 자손 전체(자신·자기 자손 제외)에게 TERM → 1초 유예 폴링 → KILL, 직접 신호 실패(권한 상승 자손) 시 `sudo -n kill -s` 폴백, 각 PID의 종료(부재 또는 zombie)를 확인해야만 `termination_confirmed=true`. ② 구조화 이벤트 `iaas.env_boundary.watchdog_event.1`(`$WORK/watchdog-event.json`)에 시각·정책 상한·대상 PID별 uid/신호/결과/확인 시각 기록; 트리거 즉시 `watchdog-triggered` 마커. ③ `rollback_on_failure`가 감시자 이벤트를 기다린 뒤(트리거 시 중단하지 않고 완료 대기) `rollback.sh`에 `--watchdog-event` 전달, 종료 미확인 시 `failure_reason`에 `WATCHDOG_TERMINATION_UNCONFIRMED`를 명시(성공·VERIFIED 주장 금지). ④ 기한 초과가 의심되는 정지 단계 반환 직후(rc 무관) 감시자 마커를 확인해 기한 원인으로 자동 롤백. ⑤ 경과시간 검사·보고를 밀리초 시작 기준으로 전환. |
| `ARTIFACT-MANIFEST.sha256` | 설치 파일 10종 측정 SSOT 재계산(이 파일의 sha256이 서명 대상 `target_manifest_sha256`). | |
| `verify-hk-decision.sh`, `verify-boundary-negatives.sh`, `run-isolated-audit.sh`, `iaas-egress-allow.sh`, `iaas-collector.py`, `expected-ids.manifest.json`, `hk-decision.schema.json`, `sudoers-iaas-audit`, `egress-allowlist.conf.template` | 변경 없음 (`APPLY-PREP-01` 그대로; 단 `verify-boundary-negatives.sh`·`iaas-egress-allow.sh`는 상단 F-1/F-3 패치로 변경됨) | |

## 롤백 삭제 범위 (AP-S01, 구현과 일치)

- 일반 생성 디렉터리·파일: 기록된 owner/group/mode 신원이 일치할 때만 제거. 디렉터리는 `rmdir`만(예상 밖 내용 보존).
- `run/input` 트리:
  - **검증된 아카이브 있음** + 엄격 재순회 manifest가 아카이브 manifest와 정확히 동일 + 신원 일치 → 그 검증된 트리만 재귀 제거.
  - **검증된 아카이브 없음** → 재귀 제거 금지. 정상 조회로 빈 디렉터리 확인 시 `.ROLLBACK_IN_PROGRESS`(run 루트) 명시 제거 후 `rmdir`; 내용 존재 → 보존; 조회/순회 오류 → 보존 + 실패(rc32).
- 아카이브 실패 시: 원본 경로 존재와 내용 검증을 분리(`ORIGINAL_PATH_PRESENT` / `ORIGINAL_CONTENT_VERIFIED` / `PRESERVATION_UNVERIFIED`), 삭제는 시작하지 않음(rc33).

## 실행 프로필 (변경 없음)

```text
IAAS_EXECUTION_PROFILE=production  (기본값)
  - --hk-now / --verifier / --scripts-dir / 비어 있지 않은 IAAS_ROOT_PREFIX / IAAS_SSH_KEYGEN 오버라이드 거부
  - 서명 유효기간은 신뢰된 시스템 시각으로만 검사
IAAS_EXECUTION_PROFILE=offline-test
  - 오프라인 회귀 하네스 전용: 고정 시각·테스트 ssh-keygen·합성 루트·테스트 원장 허용
```

## CLI 요약

```text
apply-option-b.sh --execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B \
  --hk-decision F --hk-signature F --hk-allowed-signers F \
  --hk-revocations-dir DIR --hk-consume-ledger /var/lib/iaas-decisions/consumed \
  --execution-id EXEC-... --expected-case ID --expected-commit HEX40 \
  --expected-manifest-sha256 <sha256 of ARTIFACT-MANIFEST.sha256> \
  --expected-host <measured host id>

sudo -n /usr/local/sbin/iaas-collector append IAAS-FIELD-ENV-BOUNDARY-01 <봉투.json>
sudo -n /usr/local/sbin/iaas-collector verify IAAS-FIELD-ENV-BOUNDARY-01
sudo -n /usr/local/sbin/iaas-collector head   IAAS-FIELD-ENV-BOUNDARY-01

/usr/local/sbin/iaas-verify-boundary-negatives --mode option-b --stage build \
  --blocked-probe-ip <미승인 주소> --report <리포트 경로>

rollback.sh --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01 \
  --mode option-b --prestate-manifest F [--report FILE] [--watchdog-event FILE]
  (--purge-evidence 거부)
```

## 종료 코드 (신규·기존)

```text
apply: 2 args/profile · 4 confirm/user/sudo · 5 도구/소스 누락 · 20 HK 인자/호스트 · 21 충돌/사전점검
       22 디스크 · 23 승인 소비 · 24 적용 실패/자동 롤백 실행 · 25/26 제외 플래그
       27 서명 상한(경과·출력·임시·디스크) 또는 E_EVIDENCE_MEASUREMENT(계측 불능)
       28 측정 대상 불일치 / DART 무영향 미확인 · 29 MUTATION_STATE_UNCERTAIN(또는 사전 보호 프로브 실패)
rollback: 30 차단/프로세스 잔존 · 31 PARTIAL · 32 FAILED(신원 변경·예상 밖 내용·목록 조회 실패·종료 미확인·보호 프로브 실패) · 33 아카이브 보존 실패
```

## 롤백 보고서 `timing` 블록 (AP-S03)

`--watchdog-event FILE`이 전달되면 아래를 보고서에 기록한다: `apply_started_at_utc/epoch_ms`, `deadline_at_*`, `watchdog_triggered_at_*`, `mutation_stopped_at_*`, `rollback_started_at_*`, `rollback_completed_at_*`, `policy_limit_seconds`, `execution_deadline_exceeded`, `termination_confirmed`, `all_terminated`, `watchdog_targets`(PID별 uid/신호/종료 확인), `mutation_phase_ms`, `recovery_after_mutation_stop_ms`, `total_elapsed_to_rollback_complete_ms`, `timing_note`(실행 기한과 필수 복구 시간은 별도 측정이며 기한 초과에도 복구를 생략하지 않음).

## 절대 하지 않는 것

- DART 서비스(`dart-monitor`·`dart-collab`·`codex-watch`·runner `oracle-dart2`) 시작·중지·재시작·유닛 수정
- `opc` sudoers 변경, firewalld 존, 기존 `ip filter`/`ip6 filter` 테이블 수정
- 운영 DB·`/home/opc/dart*`·실제 인증정보 원본 접근/쓰기, 실제 인증정보 미러, 721MB CLI 복사(플래그 거부)
- 증거 영구 삭제, 소비 원장 소유권·권한 완화(0700 root 유지)
- 검증되지 않은 아카이브 경로의 재귀 삭제, 디렉터리 조회/순회 오류를 빈 목록·완료로 처리
- 외부 AI 모델 호출, GitHub 쓰기·푸시·App 변경, Pickle App 변경
