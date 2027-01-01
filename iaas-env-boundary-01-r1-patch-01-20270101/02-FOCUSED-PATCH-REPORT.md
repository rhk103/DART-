# 02 — 집중 패치 보고 (`IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01`)

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01`
- 기준 커밋(R1): `36340c6420e7c3c0c066dbfead5efbe38b11e6ac`
- 기준 검토: Astra `Handover v14.42` (`reply-raw.txt`, 2027-01-01 22:34:12 KST) — 잔여 차단 `EB-R1-01~EB-R1-04`
- 성격: **오프라인 단일 통합 패치 + 전체 회귀시험** (실행 승인 아님; 운영 VM·GitHub·푸시·Pickle App·실제 키/원장·실제 DB·실제 모델 호출 0회)
- 방향: **Option B 단일 유지** · `EXEC-READY R1.2`(360/360) 재개 없음 · `BILLING-EVIDENCE-01` 무수정 승계 · `D-03`/FV 미혼합
- 상태 플래그: `iaas_only=true`, `d03_mixed=false`, `approval_issued=false`, `approval_consumed=false`, `field_pilot_authorized=false`, `real_execution=BLOCKED`

## 1. 한눈 요약

| 항목 | 결과 |
|---|---|
| 잔여 차단 4건(`EB-R1-01~04`) 수정 | **전부 구현** (단일 패키지) |
| 수정 전(R1) 반례 재현 | **4건 재현** (`test_n07_patch01::prefix_r1_01~04`) + 기존 R1 반례 3건 유지 |
| 오프라인 회귀시험 | **128 / 128 PASS**, FAIL 0, ERROR 0, SKIP 0 (`logs/results.json`, `logs/test-run.log`, 180.1s) |
| 기존 96개 시험 | 96개 전부 유지(삭제 0) · 새 계약과 모순되는 기대값·픽스처 교정 내역은 §6에 전부 명시 |
| 신규 시험 | **32건** (N03 +1, N06 +5, N07 21, N08 5) |
| `bash -n` / `py_compile` / JSON parse | 6/6 스크립트 + 래퍼 1 OK · Python 15파일 OK · JSON 5파일 OK (`logs/syntax-check.log`) |
| 테스트 키 | Ed25519 실제 암호, 임시 생성·실행 종료 시 전부 삭제, 패키지 미포함 |
| 민감정보 검사 | `PASS_0_HITS` (20패턴=20불리언, `05-SENSITIVE-SCAN.json`) |
| `SHA256SUMS.txt` | `sha256sum -c` OK |

## 2. `EB-R1-01` — 실제 OS 신원·권한 계약 (Critical)

### 2.1 수정 내용

1. **승인 소비 원장(root 전용)과 실행 주체 일치**
   - `verify-hk-decision.sh`: 소비(`--consume-ledger`)는 **실효 uid(`id -u`) == 0**일 때만 허용(`HK_CONSUME_REQUIRES_ROOT`, rc14). 원장 디렉터리는 **uid 0 소유**(`HK_CONSUME_LEDGER_NOT_ROOT_OWNED`)이고 **mode & 0077 == 0**(`HK_CONSUME_LEDGER_UNSAFE_PERMS`)이어야 한다. `opc`로 소유자를 바꾸거나 권한을 넓히는 우회 없음.
   - `apply-option-b.sh`: 소비 단계에서만 검증기를 `sudo -n bash verify-hk-decision.sh … --consume-ledger … --execution-id …`로 호출(실제 root). 소비 직후 **root 전용 원장에서 소비 레코드를 재판독**해 decision_sha256·execution_id·target_host·target_commit·측정 manifest sha256·case_id·decision_type·verified_action·consumed_by_uid=0 일치를 확인한다. 불일치·부재는 `HK_CONSUME_READBACK_*`로 rc23 중단, 변경 0.
   - 소비 레코드 `iaas.hk_decision_consumption.2`가 위 결합 필드를 담아 수집기(E B-R1-04) 대조 기준이 된다.
   - 소비 원장 경로는 **고정**: `<prefix>/var/lib/iaas-decisions/consumed`. `IAAS_CONSUME_DIR` 환경변수는 어떤 프로필에서도 거부(rc2 E_PROFILE), `--hk-consume-ledger`가 고정 경로와 다르면 rc20 `E_CONSUME_LEDGER_MISMATCH`.
2. **롤백의 매니페스트 접근**
   - `rollback.sh`: `opc` 사전 판독 조건(`[[ -r "$MANIFEST" ]]`)을 제거하고, 매니페스트 검증·조회·생성 목록 추출을 전부 `sudo -n python3`(real root)로 수행. dry-run과 실행 모두 동일.
3. **승인 카드·설치기·수집기·회귀시험 경로 통일**
   - 수집기 실효 신원은 `id -u`, 파일 소유/모드는 `stat -c '%u|%g|%a'`(다른 스크립트와 동일한 OS 신원 소스)로 판정. `sudo -n /usr/local/sbin/iaas-collector append <case> <file>`(sudoers 3명령 중 하나)이 **테스트 전용 환경변수 없이** root 검사를 통과한다.
   - 증거/인테이크 경로 기본값은 `IAAS_ROOT_PREFIX + /var/lib/iaas-evidence`, `+ /srv/iaas/intake`이고 운영(prefix 없음)에서는 기존 기본 경로와 동일. 소비 원장 경로는 증거 디렉터리의 형제(`../iaas-decisions/consumed`)로 파생.
   - 승인 카드(§`04-REVISED-HK-APPLY-CARD.md`)의 수집기 명령을 `sudo -n`으로 수정.
   - N04 E2E 시험을 **실제 카드 명령 흐름**(설치된 `iaas-verify-boundary-negatives` → `sudo -n … iaas-collector append` → `verify`, `IAAS_COLLECTOR_TEST` 없음)으로 재작성.

### 2.2 수정 전(R1) 반례 — `test_n07_patch01::prefix_r1_01_opc_consume_and_rollback_manifest_contract`

- R1 `verify-hk-decision.sh`는 비root 실행자에게 원장 소유자==실행자 euid를 요구했고, R1 `apply-option-b.sh`는 `opc`(euid 1000)로 검증기를 직접 호출하면서 원장을 `root:root 0700`으로 만들었다 → 정상 소비 경로가 거부된다(반례 재현: `r1_consume_allowed(1000, 0, 0700) == False`).
- R1 `rollback.sh`는 `opc`로 `root:root 0600` 매니페스트에 `-r`를 요구 → 자동 롤백 초입에서 종료(반례 재현: `r1_manifest_readable(1000, 0, 0600) == False`).

### 2.3 수정 후 시험 (전부 PASS)

| 시험 | 확인 내용 |
|---|---|
| `consume_requires_root_and_root_owned_ledger` | 비root 직접 소비 rc14 `HK_CONSUME_REQUIRES_ROOT` / 비root 소유 원장 `…NOT_ROOT_OWNED` / 0755 원장 `…UNSAFE_PERMS` / root:root 0700 + uid 0 성공 + 레코드 결합(consumed_by_uid=0) |
| `apply_consumes_via_sudo_and_reads_back` | apply가 sudo(root)로 소비, root 전용 원장 재판독, report·manifest에 소비 레코드 sha 결합 |
| `apply_readback_mismatch_fails_closed` | 소비 직후 레코드 변조 시 rc23 `E_HK_CONSUME` + `HK_CONSUME_READBACK_MISMATCH`, 자원 0 |
| `rollback_reads_root_only_manifest_via_sudo` | 매니페스트를 opc가 직접 열 수 없게(chmod 000) 만든 뒤 dry-run·execute 모두 sudo 경유로 `ROLLBACK_VERIFIED` |
| `consumption_ledger_path_fixed_and_profile_separated` | `IAAS_CONSUME_DIR` rc2 / 다른 `--hk-consume-ledger` rc20 / production 프로필의 `--hk-now`·`--scripts-dir`·`--verifier`·prefix 거부 rc2 / verifier production의 `--now`·`IAAS_SSH_KEYGEN` 거부 rc2 |
| `apply_then_verify_then_collect_e2e` (N04) | 카드 명령 흐름 E2E, 테스트 env 없이 root 소비(consumed_by_uid=0)·24/24 PASS·수집기 append/verify OK |

## 3. `EB-R1-02` — 서명 대상과 실제 대상·시간·상한의 강제 결합 (Critical)

### 3.1 수정 내용

1. **측정 대상 결합** (`ARTIFACT-MANIFEST.sha256` 신규)
   - 이 파일은 설치 파일 10종(`apply-option-b.sh`, `rollback.sh`, `verify-hk-decision.sh`, `verify-boundary-negatives.sh`, `run-isolated-audit.sh`, `iaas-egress-allow.sh`, `iaas-collector.py`, `expected-ids.manifest.json`, `sudoers-iaas-audit`, `egress-allowlist.conf.template`)의 sha256 목록이며, **이 파일 자체의 sha256이 서명 레코드의 `target.target_manifest_sha256`**이다.
   - `apply-option-b.sh`는 실행 전에 (a) `ARTIFACT-MANIFEST.sha256` 재해시 == `--expected-manifest-sha256`, (b) 목록 파일 집합 == 고정 10종(초과·누락 불가), (c) 각 파일 재해시 일치를 **실제로 계산**한다. 하나라도 다르면 rc28 `E_TARGET_MEASUREMENT`로 소비·변경 0. `$SRC`가 git 체크아웃이면 `git rev-parse HEAD == --expected-commit`도 검증(`VCS_HEAD_VERIFIED`), 아니면 `SIGNED_MATCH_ONLY_NO_VCS`로 정직하게 기록.
2. **호스트 신원 측정**
   - `/etc/machine-id`를 읽어 `iaas-host-v1-<sha256(machine-id)[:32]>`를 계산한다. 이 값이 `--expected-host`와 서명 `target_host`에 동시에 결합된다. `target_host` 형식 검증 + `decision_scope.approved_hosts`가 `target_host`를 포함해야 한다(`HK_TARGET_HOST_NOT_APPROVED`).
3. **신뢰 시간·프로필 분리**
   - `production`(기본): `--hk-now`·`--verifier`·`--scripts-dir`·비어 있지 않은 `IAAS_ROOT_PREFIX` 거부(rc2), `IAAS_SSH_KEYGEN` 오버라이드 거부, 유효기간은 시스템 시각으로만 판정.
   - `offline-test`: 오프라인 하네스 전용으로 위 오버라이드 허용.
4. **실행 상한 8필드 필수·집행**
   - 서명 레코드 `decision_scope.execution_limits`는 정확히 8개 키여야 하고(null·문자열·bool·누락·미지·범위 밖·금지 0값 위반 모두 거부 rc11):
     `max_elapsed_seconds`(1..86400), `max_output_volume_bytes`(≥1), `max_temp_storage_bytes`(≥1), `min_free_disk_bytes`(≥2 GiB), `max_model_service_requests=0`, `max_paid_usage_microusd=0`, `max_real_credential_accesses=0`, `max_production_db_operations=0`.
   - `apply-option-b.sh` 집행: (a) 경과시간 — 단계마다 검사, 초과 시 중간 롤백(rc24), (b) 증거 출력량 — manifest·apply report·rollback report 바이트 합, 초과 시 거부/롤백(rc27/24), (c) 임시 저장 — staging 최악치 대비 사전 거부(rc27), (d) 최소 여유 디스크 — `max(2 GiB, 선언값) + worst_case`(rc22). 0값 상한(모델·유료·인증정보·운영DB)은 verifier가 `== 0`만 수용하고 report `enforcement`에 실적 0으로 기록.
   - apply report가 `execution_limits`·`enforcement`(사용 경과초·출력바이트·상한)·측정값·결합 모드를 기록.
5. **소비 원장 일원화**: §2.1-1과 동일(고정 경로, 재사용 검사·복구 후 보존 대상 동일).

### 3.2 수정 전(R1) 반례 — `test_n07_patch01::prefix_r1_02_signed_string_only_and_null_limits`

- R1 verifier는 서명된 `target_manifest_sha256`을 **호출자 인자와만** 비교하고 실제 파일을 계산하지 않았다 → 실제 파일과 무관한 64-hex 문자열도 수용(반례 재현).
- R1 verifier는 `execution_limits` 값으로 `null`·문자열도 수용(`isinstance(v,(int,float,str)) or v is None`) → 미확정 상한으로 실행 가능(반례 재현).

### 3.3 수정 후 시험 (전부 PASS)

| 시험 | 확인 내용 |
|---|---|
| `measured_artifact_tamper_rejected_before_consume` | 파일 1바이트 변조 rc28(소비 0·변경 0) / 파일 누락 rc5 / 잘못된 `--expected-manifest-sha256` rc28 / 무변경 dry-run 통과 |
| `measured_host_identity_rejected` | 타 호스트 서명 rc20 / `--expected-host` 불일치 rc20 `E_HOST_MISMATCH` / machine-id 변경 rc20 |
| `execution_limits_rejected_by_verifier` | 빈 객체·null·문자열·bool·금지 0값 4종·최소 디스크 미달·경과 과대·미지 키·단일 키 누락 → 전부 rc11과 코드 |
| `approved_hosts_must_contain_target_host` | `approved_hosts` 미포함 시 rc11 `HK_TARGET_HOST_NOT_APPROVED` |
| `execution_limits_enforced_elapsed` | `max_elapsed_seconds=1` + nft 단계 2초 지연 → rc24, 자동 롤백 `ROLLBACK_VERIFIED`, 자원 제거 |
| `execution_limits_enforced_output_and_temp` | 출력 64B 상한 rc27(소비 0) / 임시 1KiB 상한 rc27 / 선언 최소 디스크 상향 시 rc22 |
| 기존 N02 22건 | 측정 호스트·실측 manifest sha·sudo 소비 경로로 갱신 후 전부 PASS |
| `consumption_ledger_path_fixed_and_profile_separated` | 프로필 분리·원장 일원화(§2.3) |

## 4. `EB-R1-03` — 아카이브·증거 보존과 롤백 실패 (Critical)

### 4.1 수정 내용

1. **무시하던 오류 제거**: `rollback.sh`의 아카이브 경로에서 `|| true`·`2>/dev/null` 무시 제거. 블록 마커(`touch`/`chmod 000`) 실패도 즉시 `ROLLBACK_FAILED`(rc30).
2. **검증된 아카이브 전에는 원본 삭제 금지** (단계 4):
   - 소스 트리 파일별 sha256+size 매니페스트 계산 → 디스크 가드(`여유 ≥ 아카이브 크기 + 4 MiB`) → `cp -a`(rc 확인) → **대상 매니페스트와 정확 비교** → 파일·디렉터리 `fsync` → `sync`(명령 rc 확인) → `chown -R root:root`(rc 확인) → `chmod -R go-rwx`(rc 확인).
   - 어느 단계든 실패하면 `ROLLBACK_FAILED` / `ARCHIVE_PRESERVATION_FAILED` **rc33**로 중단하고, 원본은 그대로 두며, 인증정보·sudoers·helpers·nft 정책(보호)도 그대로 유지한다. `originals_preserved_on_archive_failure`·`protections_kept_on_archive_failure` 체크 기록.
   - 원본(run/input) 삭제는 아카이브 검증 후 **다시 현재 트리를 재해시해 아카이브 시점 매니페스트와 일치할 때만** 수행. 다르면 보존·중단(rc32).
3. **매니페스트·자원 결합**: 매니페스트 스키마·execution_id·case·decision_sha256·target_commit·측정 manifest sha·**측정 호스트 일치**·생성 자원 **고정 허용 경로 집합**을 검증(불일치 rc5). 삭제 전 자원의 현재 owner/group/mode가 생성 기록과 같은지 확인 — 다르면 삭제하지 않고 보존(rc32). 생성 디렉터리는 `rmdir`만 사용 — 예상 밖 내용이 있으면 보존하고 rc32로 중단.
4. **증거 영구 삭제 제외**: `--purge-evidence`를 rc2 `E_PURGE_NOT_ALLOWED`로 거부(이번 적용 패키지 범위에서 제외). 증거 저장소·소비 원장은 항상 보존.
5. **적용 완료 증거·DART 무영향**: `apply-option-b.sh`의 최종 apply report 설치 실패는 더 이상 `|| true`가 아니라 롤백(rc24). DART 무영향은 명시 게이트(유닛 4/4 active + sshd 22 + postgres 5432)이며 실패 시 rc28 `E_UNAFFECTED_UNVERIFIED`. 상태 토큰 분리: `APPLY_STATE=APPLIED` ≠ `APPLY_EVIDENCE_COMPLETE` ≠ `DART_UNAFFECTED_VERIFIED` ≠ `BOUNDARY_ACCEPTED`(항상 false).
6. **수집기 쓰기 예외**: `iaas-collector.py` — `os.write` 예외(ENOSPC/EIO), 부분쓰기 후 ENOSPC, `fsync` 실패, 디렉터리 `sync` 실패, 복구(`ftruncate`) 실패를 명시 처리. 회복 가능하면 이전 크기로 되돌리고 특정 코드 반환(`EVIDENCE_WRITE_NO_SPACE`/`EVIDENCE_PARTIAL_WRITE`/`EVIDENCE_SYNC_FAILED`/`EVIDENCE_DIR_SYNC_FAILED`), 회복 불가면 `EVIDENCE_STATE_UNCERTAIN`(부분 행 잔존 → 모든 자동 재시도가 `EVIDENCE_TRAILING_PARTIAL_LINE`로 fail-closed, 중복 append 없음).

### 4.2 수정 전(R1) 반례 — `test_n07_patch01::prefix_r1_03_archive_failure_deletes_originals`

- R1 `rollback.sh` 270~302행의 `cp -a … 2>/dev/null || true`(실패 무시) 후 394~397행의 `rm -rf`로 원본이 삭제되고 아카이브는 비어 있었다 → 증거 유실 경로 시연 재현.

### 4.3 수정 후 시험 (전부 PASS)

| 시험 | 확인 내용 |
|---|---|
| `archive_copy_failure_preserves_originals` | `cp` 실패 → rc33 `ARCHIVE_PRESERVATION_FAILED`; run/input 원본 그대로; nft·sudoers·helper·소비 레코드 보존 |
| `archive_partial_and_checksum_mismatch_preserve_originals` | 부분 복사 → rc33; 복사는 성공했으나 체크섬 매니페스트 불일치(1바이트 변조) → rc33; 원본 보존 |
| `archive_sync_chown_disk_failures_preserve_originals` | `sync` 실패 / 아카이브 `chown` 실패 / 디스크 가드 실패 → 각각 rc33과 사유, 원본·보호 보존 |
| `manifest_binding_and_resource_identity_enforced` | 허용 범위 밖 자원 매니페스트 rc5 / 타 호스트 매니페스트 rc5 / 생성 디렉터리 소유자 변경 → 삭제하지 않고 rc32 |
| `unexpected_content_and_purge_and_report_failures` | 생성 디렉터리 내 예상 밖 파일 보존·rc32 / `--purge-evidence` rc2 / apply report 설치 실패 → 자동 롤백 rc24 `ROLLBACK_VERIFIED` |
| `dart_unaffected_gate_denies_success` | 유닛 1개 down 또는 postgres 포트 미확인 → rc28, `APPLY_STATE=APPLIED`·`DART_UNAFFECTED_VERIFIED=false`·`BOUNDARY_ACCEPTED=false` |
| `write_exception_enospc_rolled_back` (N06) | `os.write` ENOSPC 예외 rc7, 이전 크기 복원, 체인 유효, 다음 append 정상 |
| `fsync_and_dirsync_failures_rolled_back` (N06) | 파일 fsync 실패 `EVIDENCE_SYNC_FAILED` / 디렉터리 sync 실패 `EVIDENCE_DIR_SYNC_FAILED`, 둘 다 롤백 후 다음 append 정상 |
| `recovery_failure_leaves_uncertain_and_blocks_retry` (N06) | 부분쓰기 후 ENOSPC + 복구 실패 → `EVIDENCE_STATE_UNCERTAIN`, 이후 자동 재시도 rc6 fail-closed, 중복 레코드 0 |
| 기존 N05 12건 | 측정 호스트 적용·rmdir 전용 삭제·아카이브 검증 경로로 갱신, 전부 PASS |

## 5. `EB-R1-04` — 음성검사·증거 결합의 실질화 (High)

### 5.1 수정 내용

1. **정책 차단 관측 결합** (`verify-boundary-negatives.sh` + `iaas-egress-allow.sh`)
   - nft drop 규칙에 `counter` 문장 추가(`meta skuid <uid> counter drop`). `iaas-egress-allow verify`는 구조 검증 시 이 카운터 문장 존재를 요구(없으면 rc8)하고 `drop_packets=N verified=yes`를 출력.
   - 각 음성 프로브(호스트 루프백·미승인 대상)는 실행 전·후 `policy_observe`로 정책 관측값(`verified=yes`+`drop_packets`)을 수집한다. 판정 규칙:
     - `ALLOWED` → FAIL, `REFUSED` → FAIL(모호), `PROBE_ERROR` → PROBE_ERROR
     - `DENIED_*`(시간초과 포함) → **실행 전·후 정책 관측 OK + 커널 drop 카운터 증가(≥1)**일 때만 `PASS`; 아니면 **`INCOMPLETE`**(단독 PASS 금지).
   - DNS 검사: 샌드박스에 `/etc/resolv.conf`가 있으면 조회 실패는 모호하므로 `INCOMPLETE`. resolv.conf 부재 + `DNS_BLOCKED`일 때만 PASS.
   - 집계기에 `INCOMPLETE` 상태 추가(카운트·integrity·비-PASS). 리포트 스키마 `…negative_checks.3`.
2. **합성 인증정보 분리**
   - 합성 인증정보(`IAAS_SYNTHETIC_CRED_MARKER_NON_SECRET` 포함)를 공용 입력 디렉터리 밖 `verify-credential-<ts>-<pid>/`(0700)에 생성하고 `--auth-file`로만 클라이언트 존에 전달, 종료 시 삭제(trap).
   - `run-isolated-audit.sh`: `--auth-file`이 `--input-dir` 내부면 rc8 `E_AUTH_SEPARATION` 거부.
   - 신규 검사 `tool_synthetic_auth_not_visible`: 툴 존에서 마커를 관측할 수 없어야 함(누출 시 FAIL). `expected-ids.manifest.json` build 24 / field-egress 26.
3. **승인→소비→실행→증거 결합** (`iaas-collector.py` + N04/N08 통합시험)
   - 제출 봉투의 `approval_ref`·`execution_ref`·`target_version`·`issued_at`을 **권위 소비 원장 레코드**(`<decision_id>.consumed.json`, root 전용)와 대조: decision sha256, execution id, case, decision_type, verified_action, target_host, commit, 측정 manifest sha, issued_at ≥ consumed_at. 위반 코드: `EVIDENCE_APPROVAL_NOT_CONSUMED`, `…DECISION_SHA_MISMATCH`, `…EXECUTION_MISMATCH`, `EVIDENCE_EXECUTION_REF_MISMATCH`, `…CASE_MISMATCH`, `…TYPE_INVALID`, `…ACTION_INVALID`, `EVIDENCE_TARGET_VERSION_MISMATCH`, `EVIDENCE_ISSUED_BEFORE_CONSUMPTION`.
   - 거버넌스 이벤트(`NEGATIVE_CHECKS_RESULT`)의 `payload.aggregate`를 `raw_result`의 checks/counts에서 **의미 재계산 대조**(pass/fail/skip/probe_error/incomplete/actual/overall/verdict/evidence_complete). 불일치 시 `EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:*` / `EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:*`.
   - `verify`·`head`도 저장된 제출 이벤트의 결합을 매번 재검증(`EVIDENCE_STORED_BINDING_INVALID:<seq>:<code>`).
   - 제출자 이벤트는 `SUBMITTER_ASSERTED_EVENT`만 수용(관측 종류로 승격 불가), `independent_pass_promoted=false` 유지.
   - N04 E2E를 실제 앞 단계 산출물(실제 서명 결정 파일 sha·실제 소비 레코드·실제 전체 리포트·집계)에서 봉투를 생성하도록 재작성. N08 `e2e_chain_rejects_inconsistent_references`는 유효 봉투 1건 수용 후 9종 불일치(다른 실행 승인 참조·execution_ref 불일치·존재하지 않는 소비·decision sha·다른 target manifest/commit·집계 의미 불일치·관측 종류 승격·소비 전 발급 시각)를 각각 거부하고 원장 count=1 유지 확인.

### 5.2 수정 전(R1) 반례 — `test_n07_patch01::prefix_r1_04_timeout_counted_as_policy_pass`

- R1은 `DENIED_DROP_TIMEOUT`을 정책 관측·카운터 근거 없이 PASS로 분류했다(반례 재현).
- R1 `validate_envelope`는 `approval_ref`의 **형식**만 검사해 존재하지 않는 소비 레코드(허구 decision_id·execution_id)도 수용했다(반례 재현).

### 5.3 수정 후 시험 (전부 PASS)

| 시험 | 확인 내용 |
|---|---|
| `timeout_without_policy_drop_evidence_is_incomplete` | drop 카운터 미증가 시간초과 2건 → INCOMPLETE, overall INCOMPLETE(rc≠0); 카운터 증가 시 같은 프로브 PASS(대조) |
| `policy_observation_unavailable_is_incomplete` | nft 정책 부재 → 정책 관측 FAIL, 클라이언트 프로브는 runner가 rc13으로 fail-closed 거부(PROBE_ERROR), overall 비-PASS |
| `dns_resolv_conf_present_is_incomplete` | resolv.conf 존재 + DNS 실패 → INCOMPLETE(모호), PASS 아님 |
| `synthetic_auth_separated_and_tool_blind` | 툴 존 argv·마운트에 인증정보 경로 없음, /input에 auth.json 없음, 클라이언트만 격리 경로로 수신, 종료 시 삭제, 누출 주입 시 FAIL |
| `auth_inside_shared_input_dir_rejected` (N03) | 인증정보가 공용 입력 내부면 rc8 `E_AUTH_SEPARATION` |
| `tool_synthetic_auth_not_visible` 포함 build 24/24 PASS | 정책 관측·카운터 결합 포함 전체 build 통과 |
| `e2e_chain_rejects_inconsistent_references` (N08) | 유효 봉투 수용 + 9종 불일치 거부 + verify/head 재검증 + count=1 |
| `aggregate_semantic_mismatch_rejected` (N06) | 해시는 유효하나 집계 의미 불일치 거부 / raw counts 불일치 거부 |
| `consumption_binding_tamper_detected` (N06) | decision sha·execution·commit·manifest·case 불일치 거부, 허구 승인 참조 거부, 저장 후 소비 원장 삭제 시 verify 탐지 |

## 6. 기존 96개 시험 유지 및 기대값 교정 내역 (사유 명시)

Astra §11.3에 따라 기존 96개 시험의 정상 취지는 유지하고, R1에서 **잘못됐거나 새 계약과 모순되는 기대값만** 교정했다. "96개 숫자 유지"를 위해 잘못된 기대값을 보존하지 않았다(최종 128개).

| 모듈 | 시험 | R1 기대값 | 교정 후 | 사유 |
|---|---|---|---:|---|
| N01 | `build_stage_full_pass` | expected/actual/PASS 23, counts 6키 | 24, counts에 `INCOMPLETE` 포함 | EB-R1-04 §9.2 신규 필수 검사 `tool_synthetic_auth_not_visible` |
| N01 | `field_stage_full_pass` | 25 | 26 | 동일 |
| N01 | `aggregator_all_fail_fails` | FAIL 23 | FAIL 24 | 동일 |
| N02 | `apply_args`/`verify_decision` 기본 host | `dart2-iaas-lab` 문자열 | 측정 호스트 id | EB-R1-02 호스트 측정 결합 |
| N02 | `valid_synthetic_approval` 외 호스트 인자 | 문자열 | 측정 호스트 id | 동일 |
| N02 | 소비 시험 4건(단일사용·경쟁·실패 무소비·소비 후 재실행) | verifier 직접 호출(비root 소비) | `sudo -n` 경유 소비, 원장 디렉터리 root:root 0700 등록 | EB-R1-01 실제 신원 계약 |
| N03 | `prepare_runner` auth 위치 | 공용 fixture 내부 | 별도 `cred/` 디렉터리 | EB-R1-04 §9.2 합성 인증정보 분리 |
| N03 | `nft_table_has_ipv4_ipv6_rules_and_no_loopback` | `meta skuid 1001 drop` | `counter packets … drop` + `drop_packets=` | EB-R1-04 카운터 결합 |
| N03 | `egress_helper_structure_tamper_detected` | 5종 변조 | `counter_missing` 추가 6종 | 동일 |
| N04 | `raw_report_without_envelope_rejected_then_envelope_accepted` | 허구 approval_ref·`"a"*64`·축약 aggregate | 실제 소비 레코드와 일치하는 봉투 + 전체 리포트/의미 일치 집계 | EB-R1-04 §9.3 (형식만 검사하던 R1 모순 제거) |
| N04 | `apply_then_verify_then_collect_e2e` | 23/23, 수동 봉투, `IAAS_COLLECTOR_TEST=1` | 카드 명령 흐름(설치 verifier, `sudo -n` 수집기, 테스트 env 없음), 24/24, 실제 산출물 파생 봉투 | EB-R1-01 카드 경로 일치 + EB-R1-04 §9.3 |
| N04 | `apply_exec` host | 문자열 | 측정 호스트 id | EB-R1-02 |
| N05 | `apply_cmd` host | 문자열 | 측정 호스트 id | EB-R1-02 |
| N05 | `apply_success_creates_manifest_and_state` | (추가 단언) | report `apply_state`·`evidence_complete`·`dart_unaffected_verified`·`boundary_accepted=false`·측정값·소비 sha 확인 추가 | EB-R1-03 상태 분리 |
| N05 | `rollback_partial_status_on_noncritical_leftover` | `TEST_FAKE_RM_FAIL_MATCH` | `TEST_FAKE_RMDIR_FAIL_MATCH` | 생성 디렉터리는 `rmdir` 전용(EB-R1-03) |
| N06 | `setup`/`envelope` 기본값 | 소비 레코드 없음, 기본 이벤트 `NEGATIVE_CHECKS_RESULT` | 일치하는 합성 소비 레코드 생성, 일반 시험은 비-거버넌스 이벤트명 사용 | EB-R1-04 소비 원장 대조·의미 검사 적용 범위 분리 |
| 하네스 | `SCRIPTS` 경로 | `02-SCRIPTS-R1` | `02-SCRIPTS-R1-PATCH-01` | 패키지 디렉터리명 |
| 하네스 | `TEST_MANIFEST_SHA` | `"b"*64` 고정 | 실제 `sha256(ARTIFACT-MANIFEST.sha256)` | EB-R1-02 측정 결합 |
| 하네스 | `base_env` | – | `IAAS_EXECUTION_PROFILE=offline-test` 추가, `/etc/machine-id` 합성·측정 host id, 8필드 상한 | EB-R1-02 프로필 분리·상한 |
| fakesys | sudo | – | fake root DAC override(읽기 불가 경로 임시 개방·복원) 추가 | EB-R1-01 root 전용 매니페스트 판독 시험 |
| fakesys | nft | 카운터 없음 | drop 카운터 렌더·`TEST_FAKE_NFT_SLEEP` | EB-R1-04·경과 상한 주입 |
| fakesys | cp/sync/chown/rmdir | – | 실패·부분복사·변조·sync·chown·rmdir 주입 | EB-R1-03 실패 주입 |
| fake-bwrap | connect_probe/dns/sh | – | drop 시 nft 카운터 증가(`TEST_BWRAP_COUNTER=0`으로 비활성), `resolv` 시나리오, 합성 인증 마커 누출 시나리오 | EB-R1-04 |

기존 96개 중 삭제된 시험은 없다(96개 전부 유지·전부 PASS). 신규 32개는 N03 1, N06 5, N07 21(N07 중 4개는 R1 반례 재현), N08 5.

## 7. 최종 회귀시험 결과

```text
total = 128   PASS = 128   FAIL = 0   ERROR = 0   SKIP = 0   (180.1s, 4 workers, logs/results.json)

N01 test_n01_result_integrity        25
N02 test_n02_authority              22
N03 test_n03_isolation              20
N04 test_n04_permissions_contract    6
N05 test_n05_apply_rollback         12
N06 test_n06_evidence               17
N07 test_n07_patch01                21  (R1 반례 4 + EB-R1-01~03 신규 17)
N08 test_n08_integrated              5  (EB-R1-04 통합)
```

- 각 시험은 임시 루트에서 실행되고 종료 시 삭제, Ed25519 임시 키는 실행 종료 시 전부 삭제(패키지 미포함).
- `logs/test-run.log`: 128개 개별 결과. `logs/syntax-check.log`: `ALL_OK`.
- 수정 전(R1) 반례는 R1 코드 경로를 그대로 옮긴 스니펫으로 재현했다(기준 커밋 `36340c64`, R1 패키지 무수정).

## 8. 명시적 `NOT_RUN` (오프라인에서 증명 불가 — 실제 격리 구축 시험/별도 승인 단위에서 수행)

- 실제 Oracle VM에 `apply-option-b.sh --execute` 적용·실제 `rollback.sh` 복구
- 실제 `iaas-audit` OS 사용자·그룹 생성/로그인, 실제 sudoers (`sudo -n iaas-collector append`) 집행
- 실제 root 전용 소비 원장 ACL(uid 0·0700)의 커널 집행 — 오프라인에서는 `id`/`stat` 테스트 더블의 신원·소유권 모델로만 검증
- 실제 `/etc/machine-id` 기반 호스트 측정(오프라인은 합성 machine-id), 실제 git 체크아웃 HEAD 커밋 결합(`VCS_HEAD_VERIFIED`)
- 실제 nft 커널 테이블·drop 카운터 증가·`nft -f` 적용(헬퍼 구조 검증은 테스트 더블 정규 텍스트로만)
- 실제 bubblewrap 네임스페이스(마운트·네트워크·tmpfs)와 `/etc/resolv.conf` 부재 관측(인자 구성·정책 로직만 검증)
- 실제 OpenSSH `ssh-keygen -Y verify` 바이너리(Ed25519+SSHSIG 테스트 더블로 실제 암호 검증)
- 실제 HK 개인키·실제 결정 원장 등록·소비, 실제 Pickle App 일시중지·복원
- 실제 `codex` 호출, 실제 계정 인증정보 미러, 721MB CLI 복사(제외·플래그 거부), 운영 DB·실제 감사 입력·외부 AI 호출
- 실제 DART 유닛·sshd·postgres 상태 확인(테스트 더블 `systemctl`/`ss`)
- `FIELD-PILOT`·`REAL_663`·`HK-D7`·`DG-3~DG-6`·`D-03`·FV (모두 별도 승인 단위, 범위 밖)
- 추가 비용 0의 기존 독립 관리 환경 존재 여부(미확인 유지, 이 패키지에서 조사·변경 0)

## 9. 범위·부작용 확인

- `downloads/iaas-env-boundary-01-r1-20270101/`(R1 원본) 무수정 — 체크섬 `sha256sum -c` OK로 확인.
- 운영 VM 접근·변경 0, GitHub 쓰기/푸시 0(`rhk103/DART-` 포함), Pickle App 변경 0, 실제 키·원장·DB·인증정보 0, 외부 모델 호출 0, 유료 사용 0.
- `06-BILLING-EVIDENCE-01.md/.json` 무수정 승계(바이트 동일).
- 패키지는 로컬 전용(`publication_state=NOT_PUBLISHED_LOCAL_ONLY`), 게시 시점은 메인 세션이 `D-03`과 별도 조율.
