# 02-SCRIPTS-PATCHED — `IAAS-FIELD-EGRESS-AND-PILOT-READY-01` (`G-FIELD-01` 국소 안전 보완)

> 기준선: `iaas-env-boundary-01-os-val-r6r9-20270102/02-SCRIPTS-R6R9-PATCHED/` (`175/175 PASS`, `ARTIFACT-MANIFEST.sha256` sha256 `566e4082…`).
> 이번 패치는 Astra Handover v14.47 §5.1~§5.3(승계 안전 조건 3건의 잔여)과 §12 ①의 **국소 보완**만 담는다. 변경 3파일(`rollback.sh`, `apply-option-b.sh`, `verify-boundary-negatives.sh`) + `ARTIFACT-MANIFEST.sha256`·README. 나머지 7종 설치 파일은 바이트 동일.

## FIELD-EGRESS·PILOT-READY `G-FIELD-01` 보완 (2027-01-02, v14.47 §5.1~§5.3·§12 ①)

| ID | 지적(v14.47) | 보완 내용 | 반례·검증 |
|---|---|---|---|
| **AP-S01 잔여** `rollback.sh` | 검증된 아카이브 기반 **전체 디렉터리 제거 경로**에 마커 신원 확인이 없었고, 마커 생성이 배타적이지 않았다(`touch`+`tee`). | ① 마커를 `os.open(O_WRONLY|O_CREAT|O_EXCL, 0600)`로 **배타적 생성**(동시 출현 시 rc17 → `MARKER_COLLISION` rc30, 기존 항목 무변경·보존). 생성 직후 `marker_own_check`(정규 파일·비링크·root:root 소유·내용 == 이번 토큰 1줄)로 신원 확인. ② **모든 제거 분기**에서 동일한 `marker_own_check` 적용: 빈 디렉터리 `rmdir` 경로 + **검증된 아카이브 재귀 제거 경로**(`rm -rf` 직전). 불일치/부재/미확인 → `PRESERVATION_UNVERIFIED`, 트리 보존, `directory_listing_verified=false` → rc32. | `test_n15::marker_exclusive_create_race_is_collision` / `marker_identity_checked_in_verified_archive_recursive_branch` / `marker_created_is_exact_root_token_file` · 기존 `test_n14` 충돌·input 동일명 보존 유지 |
| **AP-S02 잔여** `rollback.sh` | 일반 프로세스 조회 `audit_procs()`가 `pgrep … 2>/dev/null | grep -c . || true`로 **조회 오류를 0개로 처리**. | 3상태 관측 `audit_procs_state()` → `ABSENT_CONFIRMED`(pgrep rc1, 정상 완료·0개) / `PRESENT:<n>`(rc0) / `UNVERIFIED:<reason>`(pgrep rc≥2·UID 미식별·계정 조회 오류·권한 오류). `UNVERIFIED`는 절대 0으로 보지 않으며 원본 삭제·보호 해제 없이 rc30 `PROCESS_OBSERVATION_UNVERIFIED`로 중단. 관측 UID는 **설치기가 prestate 매니페스트에 기록한 created user uid**(없으면 rollback 시작 시 `getent passwd iaas-audit` 1회)를 고정해 **계정 제거 전후 모두 숫자 `pgrep -u <uid>`**로 일관 관측. | `test_n15::process_lookup_error_is_never_zero` / `account_lookup_error_without_manifest_uid_is_never_zero` / `process_observation_uses_captured_uid_after_userdel` · 기존 `PROCESSES_REMAIN` rc30 유지 |
| **AP-S03 잔여** `rollback.sh`, `apply-option-b.sh` | 적용기는 `observation_complete=true`를 요구하나 롤백 검증 함수는 동일 확인이 없었음. | 롤백 `watchdog_event_check()`에 `observation_complete=true`, `observation_errors==0`(bool 아님), `targets_observed == len(targets)` 검증 추가(기존 schema·triggered·시각 순서·대상별 종료/신호/확인시각·전체 플래그 유지). 적용기 `watchdog_termination_state()`도 `observation_errors==0`·`targets_observed==len(targets)`·`term_sent|kill_sent`를 동일하게 요구해 **하나의 종료 확인 계약**으로 정렬. 미충족 → `UNCONFIRMED`, 원본·보호·증거 보존 rc32. | `test_n15::watchdog_observation_contract_mismatch_fails_closed` · 기존 `test_n14`·`test_n12` watchdog 반례 PASS 유지 |
| **보호 경로 관측 오류** `verify-boundary-negatives.sh` | `host_access()`가 `stat` 실패를 전부 `ABSENT`로 반환 → `host_audit_denied_*`·`host_original_auth_unreadable`이 **관측 오류를 PASS(접근 차단 성공)로 승격**. | `host_access()`를 4상태 `ALLOW / DENY / ABSENT / ERROR:<detail>`로 변경(rc 127·도구 오류 → `ERROR:stat_tool_missing`, "Permission denied" → 커널 거부 `DENY`, "No such file or directory" → `ABSENT`, 출력 이상 → `ERROR:stat_output_malformed`, 진단 없는 rc1은 실제 `os.stat`로 FileNotFound/NotADirectory=ABSENT·PermissionError=DENY·기타 OSError=ERROR). 세 보호 검사는 `DENY|ABSENT`만 PASS, `ERROR:*`는 **`PROBE_ERROR`**(overall INCOMPLETE, PASS 불가). | `test_n15::host_access_observation_error_not_promoted_to_blocked` / `host_access_observation_error_sudoers_and_auth` · 기존 `test_n04` 권한 매트릭스 PASS 유지 |

- 변경 없음 확인: 기본거부 nft 룰·loopback 차단·allowlist 형식·`E_TARGET_MEASUREMENT`·종료 코드 체계·보존 정책·증거 디렉터리·소비 원장 소유권.
- `ARTIFACT-MANIFEST.sha256` 재계산: 새 sha256 파일 값 `b38dc1d2b7178259cd0104899e10e568ca481cb6c69759bf270819deb602ce5b` (변경 3파일: `apply-option-b.sh` `662639b1…`, `rollback.sh` `dbe728e6…`, `verify-boundary-negatives.sh` `d226bd69…`; 나머지 7종 `6996a640…` `c6d54324…` `7ffb0017…` `b019b690…` `493dd37a…` `224c3aa5…` `59c47cc3…` 바이트 동일).
- 오프라인 회귀: **189/189 PASS** = R6R9 175건 전건 보존 + `tests/cases/test_n15_field_egress_safety.py` 신규 9건(G-FIELD-01) + `tests/cases/test_n16_governed_ledger_binding.py` 신규 5건(G-FIELD-03, `05-GOVERNED-LEDGER-BINDING/iaas-governed-bind.py` 대상). 상세는 `logs/results.json`.

---

# (기준선 기록) 02-SCRIPTS-R6R9-PATCHED

> 이 디렉터리는 `02-SCRIPTS-R1R5-PATCHED/`(커밋 `b591bae0`)의 사본에 v14.46 요구 **F-3 삭제·재확인 실패 처리**와 v14.45 승계 안전 조건(롤백 마커 보존·관측 오류 부재 오판 금지·프로세스 종료 미확정 시 허위 성공/파괴적 복구 금지)을 국소 보완한 것이다.

| 항목 | 보완 내용 |
|---|---|
| **F-3 삭제 실패 처리** (`iaas-egress-allow.sh`) | `init`이 테이블 생성 직후 **소유 지문**(counter 정규화 listing sha256)을 기록. 생성 후 실패 시 ① 지문 대조 ② `nft delete` rc 기록 ③ `table_state_strict` 3상태 재조회 ④ 삭제 rc0 **및** 재조회 `ABSENT`일 때만 제거 확인·`E_TABLE_VERIFY` rc8, 그 외는 `EGRESS_INIT_CLEANUP` 구조화 JSON + `E_CLEANUP_RECOVERY_REQUIRED` **rc12**로 별도 기록. `verify`/`refresh`도 조회 오류를 부재로 처리하지 않고 `E_TABLE_STATE_UNVERIFIED` rc8 |
| **롤백 마커 보존** (`rollback.sh`) | 사전 존재 `.ROLLBACK_IN_PROGRESS`는 **충돌** rc30 `MARKER_COLLISION`/`MARKER_STATE_UNVERIFIED`로 기존 내용 보존·무변경·삭제 중단. `input` 동일명 파일은 원본으로 아카이브·보존 |
| **관측 오류 ≠ 부재** (`rollback.sh`, `apply-option-b.sh`) | 롤백 nft 상태 조회 3상태(`PRESENT/ABSENT/ERROR`). watchdog `/proc` 관측 오류·빈 대상·개별/flags/시각 불일치를 `termination_confirmed=false` fail-closed |
| **종료 미확정 시 보호 유지** (`rollback.sh`) | `--watchdog-event` 종료 미확정/불일치면 아카이브·삭제·보호 해제 없이 rc32 `ROLLBACK_FAILED` |

오프라인 회귀(당시): **175/175 PASS** = R1~R5 164건 보존(기대값 2건 수정) + `test_n14_osval_r6r9_safety.py` 신규 11건.

---

# (R1~R5 기록) 02-SCRIPTS-R1R5-PATCHED

- F-1 (`verify-boundary-negatives.sh`): `--run-id "neg-$zone-$rid-$$"`로 zone 포함.
- F-2 (`apply-option-b.sh`): offline-test + 비어 있지 않은 `IAAS_ROOT_PREFIX`의 stock sudo 경계 사전점검 `E_OFFLINE_SUDO_BOUNDARY` rc2(승인 소비 0).
- F-3 (`iaas-egress-allow.sh`): allowlist 파싱 선행 후 테이블 생성.

---

# (원본 기록) 02-SCRIPTS-OS-VAL-PREP

AP-S01/S03 당시 내용(아카이브 manifest 엄격 순회, watchdog 이벤트 기반 종료 증명, timing 블록, 종료 코드, 실행 프로필)은 기준선 README와 동일하다. 요약:

- 실행 프로필: `IAAS_EXECUTION_PROFILE=production`(기본) / `offline-test`(회귀 하네스 전용).
- 종료 코드: apply `2·4·5·20~29` / rollback `30 차단·프로세스 잔존 · 31 PARTIAL · 32 FAILED · 33 아카이브 보존 실패`. 이번 보완으로 추가된 의미: rollback rc30 `PROCESS_OBSERVATION_UNVERIFIED`(프로세스 관측 미확인), rc32 `PRESERVED_UNVERIFIED`(마커 신원 불일치로 보존).
- 절대 하지 않는 것: DART 서비스·opc sudoers·firewalld 존·기존 nft 테이블 수정, 운영 DB·실제 인증정보 접근, 증거 영구 삭제, 검증되지 않은 아카이브 재귀 삭제, 조회/순회 오류를 빈 목록·완료로 처리, 외부 AI 모델 호출, GitHub 쓰기·푸시·App 변경, Pickle App 변경.
