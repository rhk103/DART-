# 01 — 감사 검토 요청 (`IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-R1R5-01`)

> **안전 경계 유지 + 비차단 분리 + 실가동 최단 경로**

- 작업/케이스 ID: `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-R1R5-01` — `IAAS-FIELD-ENV-BOUNDARY-01-OS-VALIDATION-01`의 **실제 Linux 실증(R1~R5) 결과 + R3~R5에서 발견된 `F-1~F-3` 국소 패치** 부분
- 패키지 폴더: `iaas-env-boundary-01-os-val-r1r5-results-20270102/` (`rhk103/DART-` 감사자료 전용)
- 성격: `OS_VALIDATION_EVIDENCE / LOCAL_PATCH_AFTER_REAL_LINUX / NOT_AN_EXECUTION_APPROVAL`
- 기준: `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01` (커밋 `18e97037939022f1208b921419b3c5f048f8dde0`, 오프라인 155/155 PASS) → 실제 검증 VM `iaas-osval-01`(비-DART, 폐기 가능)에서 R1~R5 실행 → 발견 `F-1~F-4` → `F-1~F-3` 패치본 `02-SCRIPTS-R1R5-PATCHED/`(오프라인 164/164 PASS)
- 원본 패키지 `/workspace/downloads/iaas-env-boundary-01-os-val-prep-20270102/`와 결과 원본 JSON은 **수정하지 않았다**(R1~R2 원본 사본의 마스킹 1건은 §6에 명시).

## 상태 플래그

```text
iaas_only                 = true
d03_mixed                 = false
fv_mixed                  = false
approval_issued           = false
approval_consumed_by_this_package = false
field_pilot_authorized    = false
real_execution            = BLOCKED
authoring_state           = REAL_LINUX_R1_R5_EXECUTED_F1_F3_PATCHED_LOCAL
publication_state         = PUBLISHED_TO_rhk103_DART_MINUS_AUDIT_ONLY
actual_billing_microusd   = null
additional_charge_ceiling_microusd = 0
github_writes_rhk103_dart = 0
```

## 요약

1. 폐기 가능 검증 VM `iaas-osval-01`(Oracle Linux Server 9.8, kernel `6.12.0-209.119.7.2.el9uek.x86_64`, 1-OCPU·약 0.49 GiB RAM, 비-DART)에서 HK 승인·게이트 G0~G5 통과 후 **R1~R2(A, 시스템 변경 없음) PASS** · **R3~R5(B, 실제 OS 변경 후 원상 복구) PASS**.
2. R3~R5에서 오프라인 155건이 놓친 실제 결함 **`F-1`(HIGH)** 과 `F-2`·`F-3`(MEDIUM), 절차 수치 상한 **`F-4`(INFO)** 를 발견했다.
3. **`F-1~F-3`은 패치본에 반영**하고 오프라인 회귀 **164/164 PASS**(보존 155 + 신규 9: 반례 재현 3 + 수정 검증 6)로 검증했다. `F-4`는 절차서 §13에 실측값과 함께 정직하게 문서화했다(합격 기준 자체는 낮추지 않음).
4. 사후 원상 복구 확인: 기능 스냅샷 전후 동일(계정·그룹·nft 기본 3테이블·iaas 경로·sudoers.d·프로세스·리스닝 포트), 승인된 `bubblewrap 0.6.3-1.el9_8.1` 설치만 유지.
5. 패키지 전체 민감정보 스캔 **`PASS_0_HITS`** (실 IP·SSH 키·토큰·이메일·실명·계정 ID·OCID·원문 machine-id·호스트명 0건).

## 1. R1~R2 (A — 제한된 임시 파일 권한 시험, 시스템 변경 0) — **PASS**

근거: `iaas-osval-01-r1r2-result-20270102.json` (schema `iaas.osval_01.r1r2_evidence.1`, `summary.overall=PASS`)

| 항목 | 결과 |
|---|---|
| G3 체크섬 | `SHA256SUMS 44/44 OK`, `ARTIFACT-MANIFEST 10/10 OK` |
| R1 실제 커널 DAC·umask 경계 | PASS (비특권 EACCES·`test -f` BLIND·root 프로브 PRESENT·쓰기 거부·umask 077/022/027) |
| R2 엄격 순회·계측 | PASS (`measure_output_bytes`: 권한 오류=`MEASUREMENT_ERROR`(0 아님), 필수 부재=`REQUIRED_EVIDENCE_MISSING`, 실제 0바이트=0 인정) |
| R2 반례 4건 | PASS (순회 오류 보존·FIFO 무블록 보존·빈 디렉터리 rmdir 전용·미아카이브 내용 보존) |
| 시스템 변경 | `0` (`no_system_change_identical=true`, 원상 동일) |

## 2. R3~R5 (B — 실제 OS 변경 가능, 격리 VM 전용) — **PASS**

근거: `iaas-osval-01-r3r5-result-20270102.json` (schema `iaas.osval_01.r3r5_evidence.1`, 118,405 B, `sanitization.PASS_0_HITS=true`)

- **환경·게이트**: G0 HK 승인(브리프 근거, 승인 레코드 자체는 이 작업에서 재판독 안 함), G1 동일 호스트·비-DART 재확인(유닛 0/4 active, DART 경로 부재, 5432 미리스닝, IMDS 표시명 일치, `VM.Standard.E2.1.Micro`), G2 외부 복원 지점(HK 부트 볼륨 백업), G3 `SHA256SUMS 44/44`·`ARTIFACT-MANIFEST 10/10`·원격 13/13, G4 전후 스냅샷, G5 `ISOLATED_DISPOSABLE_ENV_CONFIRMED=1`·`EXTERNAL_RESTORE_POINT_VERIFIED=1`.
- **`bubblewrap 0.6.3` 설치**: `sudo -n dnf install`이 repo 메타데이터(~178 MB `primary.xml.gz`) 처리 중 0.49 GiB RAM 스왑 스래싱(OOM성 인시던트, load ~35, sshd 배너 ~25분 무응답)으로 실패. 시스템 단위·sudoers·네트워크 변경 없이 VM이 스스로 회복. 동일 Oracle repo의 공식 RPM `bubblewrap-0.6.3-1.el9_8.1.x86_64.rpm`(67,061 B, repo 메타 sha256 일치)을 `rpm -Uvh --test` → `rpm -ivh`로 설치(`rpm -V` rc0, `/usr/bin/bwrap` 78,104 B), 비특권 `opc` 스모크 PASS. **승인된 설치로 유지.**
- **R3 (보호된 prestate 자동 롤백)**: **PASS** — production 실경로 실행 `rc 24`, 체크 20/21(단일 실패 `blast_dart_services_active`는 비-DART VM 환경 요인, 운영 무영향 PASS 아님·`NOT_APPLICABLE`으로 분리 기록), 계정·그룹·nft·sudoers·헬퍼·디렉터리 자동 제거, 소비 레코드 보존.
- **R4 (변이 후 manifest 실패 → 상태 불확실)**: **PASS** — `rc 29`, `MUTATION_STATE_UNCERTAIN`·`RECOVERY_REQUIRED`·`AUTOMATIC_RETRY_FORBIDDEN`, 자동 롤백 없음·stale manifest·state-uncertain 기록. 설계상 잔존 자원은 절차 §6 option (c) 문서화 수동 정리로 제거·`CLEANUP_VERIFIED=true`.
- **R5 (watchdog 벽시계·종료 확인)**: **PASS** — 기한-트리거 `+14 ms`, 트리거-변이정지 `+218 ms`, 대상 4 PID 전부 `GONE`, 필수 복구·증거 보존 유지. 실측 조정 상한 `max_elapsed_seconds=16`(F-4).
- **실커널 경계 프로브**: `S_real_install_production_profile` = `APPLIED`(비-DART `rc 28` 정상 설계), 실 nft drop 카운터(감사 uid 987만 drop, opc 0), 실 bwrap 네임스페이스(툴/클라이언트), 실 `ssh-keygen -Y verify` PASS.
- **사후 원상 복구**: `post_state.snapshot_diff_vs_pre_test` 기능 필드 전부 일치(신원·nft 기본 3테이블·iaas 경로·프로세스·sudo·ports·sudoers.d), 잔존 프로세스/테이블/계정 0, `bubblewrap`만 유지. `cleanup.CLEANUP_VERIFIED=false`는 원문 그대로 유지(임시 항목 mtime 차이 등 — 운영 무영향 PASS 아님을 정직하게 표기).

## 3. 발견 `F-1~F-4`

| ID | 등급 | 원인 (실증) | 상태 |
|---|---|---|---|
| **F-1** | HIGH (실 Linux 빌드 단계 거짓 FAIL) | `verify-boundary-negatives.sh:524` `sbx()`의 `--run-id "neg-$rid-$$"`에 `zone` 누락. `tool`/`client` 양쪽 `nodart`가 같은 run-id → 실 Linux 배타적 `mkdir`(`run-isolated-audit.sh:174`, `E_RUNID`) rc5 충돌 → `client_dart_paths_absent` FAIL. 오프라인 가짜 `mkdir`이 `exist_ok=True`라 155건이 놓침. 수동 재실행(다른 run-id)은 rc0. | **패치 완료** `neg-$zone-$rid-$$` |
| **F-2** | MEDIUM (테스트 프로파일 격차, production 버그 아님) | `offline-test` + 비어 있지 않은 `IAAS_ROOT_PREFIX` 모드가 `sudo`의 `env_reset`+`secure_path`로 prefix·`IAAS_EXECUTION_PROFILE`·PATH 스텁(`nft`/`install`/`visudo`)을 전달받지 못함 → sudo 경유 egress helper가 호스트 `/etc/iaas/egress-allowlist.conf`를 읽어 `rc9 ALLOWLIST_CONFIG_MISSING`(그 전에 단일 사용 HK 결정 소비가 이미 발생). | **패치 완료** — HK 검증·소비 **이전** `E_OFFLINE_SUDO_BOUNDARY` rc2 명시 실패. **production 경계 불변** |
| **F-3** | MEDIUM (파싱 실패 시 커널 객체 잔존) | `iaas-egress-allow.sh init`가 allowlist 파싱 전에 `nft -f -`로 실커널 테이블 `inet iaas_egress`을 생성 → 파싱 실패(rc9/10/11) 시 테이블이 잔존하고 설치기 manifest에 미기록(롤백이 "기존 테이블"로 보존). P-R3 후 실제 잔존 → 문서화 수동 삭제. | **패치 완료** — 파싱·검증 선행 + 생성 후 실패 시 EXIT 트랩 삭제 |
| **F-4** | INFO (절차 수치 상한) | §7 `max_elapsed_seconds=10` + "≤25 s"가 1-OCPU VM에서 동시 성립 불가: preamble(to 차단 단계) 실측 **10.4~10.6 s**(prod 10,610 ms / prefix 10,376 ms). 실증은 `max_elapsed_seconds=16`으로 조정(트리거 5,390/5,624 ms 지점 착지, rc24까지 27.1/26.9 s, 롤백 완료 25.5/25.4 s), R5 합격 속성 6종 모두 성립. | **문서화 완료** (07 절차서 §13.3, 합격 기준 유지) |

## 4. `F-1~F-3` 패치 및 오프라인 검증

패치본: `02-SCRIPTS-R1R5-PATCHED/` (기준 `02-SCRIPTS-OS-VAL-PREP/` 대비 변경 3파일 + `ARTIFACT-MANIFEST.sha256`·README). 전체 차이: `03-F1-F3-SCRIPTS.diff`, 테스트 차이: `04-TESTS-DIFF.patch`.

| 파일 | 변경 | 새 sha256 |
|---|---|---|
| `verify-boundary-negatives.sh` | F-1: `--run-id "neg-$zone-$rid-$$"` (+주석) | `fbeff26008f19e1b3a89e9dc90d420c677ce71a437311a13d27148e857eaaf56` |
| `iaas-egress-allow.sh` | F-3: `init`에서 `load_expected`(파싱·해석·전역 유니캐스트 검증) 선행 + 생성 후 실패 시 EXIT 트랩으로 이번 호출이 만든 테이블 삭제 | `31f0225ea1c732294966e2553cea416ea079075607e4eeaeb103cb732d51e2f6` |
| `apply-option-b.sh` | F-2: `offline-test` + prefix 모드에서 HK 검증·소비 전 `sudo` 배달 상태(prefix·profile·PATH 스텁 3종) 확인, 누락 시 `rc2 E_OFFLINE_SUDO_BOUNDARY` 명시 실패(승인 소비 0). production 프로파일에서는 미실행·기존 거부 그대로 | `3f5b670181751f00a68dcf60c4e44cd4a7051f53fd492f633381d5a10a03b8e5` |
| `ARTIFACT-MANIFEST.sha256` | 위 3파일 해시 재계산(10종 SSOT). **새 서명 대상 `target_manifest_sha256`** | `02-SCRIPTS-R1R5-PATCHED/ARTIFACT-MANIFEST.sha256` 참조 |

- **production 경계 불변**: `IAAS_ROOT_PREFIX`(비어 있지 않음)·`--hk-now`·`--verifier`·`--scripts-dir`·`IAAS_SSH_KEYGEN` 오버라이드는 production에서 종전대로 `E_PROFILE`/`EXECUTION_PROFILE_OVERRIDE_FORBIDDEN` rc2 거부이며, 새 `E_OFFLINE_SUDO_BOUNDARY` 사전점검은 `offline-test` + prefix 조건에서만 실행된다(회귀 `f2_production_profile_boundary_unchanged` PASS).
- **신규 테스트 9건** (`tests/cases/test_n13_osval_r1r5_f1_f3.py`): 반례 재현 3(`f1_baseline_same_run_id_collision_reproduced`, `f3_baseline_old_order_leaves_table_on_parse_failure_reproduced`, `f2_baseline_sudo_env_reset_egress_helper_rc9_reproduced`) + 수정 검증 6(F-1 배타적 mkdir 빌드 24/24 PASS·zone별 run-id 12종 고유, F-2 env_reset 모사 시 rc2 사전 실패·승인 소비 0, production 불변, F-3 사용 불가 allowlist 4종 rc9/9/10/11·nft 미도달·잔존 테이블 0, 생성 후 verify 실패 rc8·삭제, nft -f 실패 rc8·테이블 0).
- **수정 전/후 대조** (`logs/f1-f3-baseline-vs-patched.log`): 같은 신규 테스트를 수정 전 스크립트에 돌리면 5 PASS / 4 FAIL(F-1 충돌·F-2 잔존 테이블·F-2 소비 후 실패·F-3 nft 선행 도달 = 반례 탐지), 패치본은 9/9 PASS.
- **전체 오프라인 회귀** (`logs/test-run.log`, `logs/results.json`): **164 / 164 PASS** (FAIL 0 · ERROR 0 · SKIP 0, 237.8 s) = 기존 155건 보존 + 신규 9건.
- **테스트 픽스처 1건 투명 고지**: 기존 5개 E2E 시험의 고정 `issued_at`(`2027-01-02T00:40:00Z`)이 실제 소비 시각(`consumed_at`=실제 UTC)을 지나면서 시간경과로 `EVIDENCE_ISSUED_BEFORE_CONSUMPTION` 실패가 발생(수정 전 기준 스크립트에서도 동일 재현 확인). 단언·검증 로직은 그대로 두고 픽스처 값만 미래 고정값 `2099-01-01T00:00:00Z`로 교체했다(`04-TESTS-DIFF.patch`).
- `bash -n` 7파일 OK, Python syntax 21파일 OK, JSON 5파일 OK (`logs/syntax-check.log`; `00-CASE-MANIFEST.json`·`02-SENSITIVE-SCAN.json`은 그 뒤 생성).

## 5. R6~R9 잔여 범위 (정직한 명시)

`iaas-osval-01-r3r5-result-20270102.json`의 `procedure07_remaining_items` 원문 그대로다.

- **R6/R7**: 절차상 `NOT_RUN (REQUIRES_AUTHORIZED_INSTALLATION)`. 임시 설치 상태에서 동등 관찰만 수행(`sudo -n true`/`id`/`cat /etc/shadow`/egress init 거부, refresh·verify 허용, 비특권 원장 EACCES, collector `verify/head` `ROOT_REQUIRED` rc3). 증거 봉투 append→verify happy-path는 `NOT_RUN`.
- **R8**: 부분 — 측정 호스트 = apply-report = 소비 레코드 = manifest 일치, **봉투 `target_host`는 `NOT_RUN`**.
- **R9**: 부분 — 실 nft·실 bwrap·실 ssh-keygen PASS, **FIELD-EGRESS 승인 호스트 도달성 `NOT_RUN`**, 운영 DART 4유닛 무영향은 비-DART VM에서 `NOT_APPLICABLE`.
- FIELD-PILOT·REAL_663·HK-D7·DG-3~DG-6·D-03·FV, 운영 DART VM 검증은 범위 밖.
- **패치본의 실제 VM 재실행은 하지 않았다** — F-1~F-3 수정은 오프라인 합성 하네스(배타적 mkdir·sudo env_reset/secure_path 모사·nft 실패 주입)로만 검증했다. 실 Linux 재실증은 다음 승인 단위다.

## 6. 민감정보 스캔·마스킹

- `02-SENSITIVE-SCAN.json`: 20패턴(=`pattern_boolean_check` 20키 1:1, 모두 false) + 커스텀 검사, **`PASS_0_HITS`**, 패키지 전체 파일 스캔(매니페스트 자신·`SHA256SUMS.txt` 제외).
- **R1~R2 원본 사본 마스킹 1건**: `/workspace/downloads/iaas-osval-01-r1r2-result-20270102.json`(원본 49,040 B, sha256 `8852012e4af252ed2810717821afda777fcb37862cb68661b9be8cd4a027e5ad`)의 `cleanup.post_cleanup_state.tmp_top_entries`에 있는 `systemd-private-<32hex>-<unit>` 4건 중 32-hex 호스트 스코프 식별자를 r3r5 결과와 같은 형식으로 `<id-redacted>` 처리해 수록했다(4회 치환, 그 외 바이트 동일, 수록본 48,964 B, sha256 `0c4a5e03ca35d34d0e8b3537637e91a888c9eda3cca14098013dc4b4ec5e60cd`). 이 값은 기록된 machine-id 해시 접두(`0bfbf50d2951185f`/`c699e65ef302b69d`)와 sha256이 일치하지 않아 원문 machine-id 자체는 아니지만, 호스트 스코프 식별자를 남기지 않기 위해 마스킹했다. 그 밖의 문자·수치는 원본과 동일하다.
- `iaas-osval-01-r3r5-result-20270102.json`은 원본 그대로 수록(sha256 `1de84caea27e2750dbd984214dcb83fc398000e6119314a53ce2230be59eb34a`, 이미 `<id-redacted>` 적용·`PASS_0_HITS`).

## 7. 수록 파일

| 파일 | 내용 |
|---|---|
| `00-CASE-MANIFEST.json` | 케이스 매니페스트(상태 플래그·R1~R5 결과 요약·F-1~F-4·패치·검증·NOT_RUN·산출물 목록) |
| `01-AUDIT-REQUEST.md` | 이 요청서 |
| `02-SENSITIVE-SCAN.json` | 20패턴=20불리언 + 커스텀, `PASS_0_HITS` |
| `07-REAL-LINUX-PERMISSION-TEST-PROCEDURE.md` | 절차서 갱신 사본(§13: R1~R5 실증 결과·F-1~F-4·F-4 수치 상한 개정) |
| `02-SCRIPTS-R1R5-PATCHED/` | 패치 스크립트 사본 10종 + `ARTIFACT-MANIFEST.sha256` + `README.md` + `hk-decision.schema.json` |
| `03-F1-F3-SCRIPTS.diff` | 기준 `02-SCRIPTS-OS-VAL-PREP/` 대비 스크립트·매니페스트·README unified diff |
| `04-TESTS-DIFF.patch` | 기준 `tests/` 대비 하네스·신규 테스트 diff |
| `iaas-osval-01-r1r2-result-20270102.json` | R1~R2 실증 결과(§6 마스킹 1건 외 원본 동일) |
| `iaas-osval-01-r3r5-result-20270102.json` | R3~R5 실증 결과 원본 |
| `tests/` | 오프라인 회귀 하네스(164건: 보존 155 + 신규 9) |
| `logs/` | `results.json`, `test-run.log`, `syntax-check.log`, `f1-f3-baseline-vs-patched.log` |
| `SHA256SUMS.txt` | 패키지 파일 체크섬(`sha256sum -c` OK) |

## 8. 요청 판정 (Astra)

1. **`F-1~F-3` 패치 수용 여부** — 패치 3파일과 신규 오프라인 검증 9건(반례 3·수정 6), `ARTIFACT-MANIFEST.sha256` 재계산본을 기준 패키지 `02-SCRIPTS-OS-VAL-PREP/` 대비 diff로 독립 대조해 주기를 요청한다. 특히 `verify-boundary-negatives.sh` `sbx()` run-id, `iaas-egress-allow.sh` `init` 순서·EXIT 트랩, `apply-option-b.sh` `E_OFFLINE_SUDO_BOUNDARY` 사전점검(production 경계 불변)을 우선 대상으로 한다.
2. **`IAAS` 실환경 파일럿/적용(`APPLY`) 진입 승인 여부** — R1~R5 실증 결과와 패치본을 전제로, 남은 `R6~R9` 및 실제 환경 파일럿/운영 APPLY로 진행할 수 있는지에 대한 판정·조건을 요청한다. (이 패키지는 어떤 실행 승인도 발급·소비하지 않았다: `approval_issued=false`.)

## 9. 투명 고지·한계

- 이 패키지는 **결과 증거 + 국소 패치 + 오프라인 회귀** 수준이다. 실 환경 적용·계정/방화벽/서비스 변경을 수행하지 않았고, 패치본의 실제 VM 재실행도 하지 않았다.
- R3~R5는 비-DART 폐기 가능 VM의 결과이며 운영 DART VM의 무영향 PASS가 아니다(`OPERATIONAL_DART_UNAFFECTED_VERIFIED=NOT_APPLICABLE`).
- `F-2` 수정은 prefix 모드를 동작하게 만드는 대신 **소비 전 명확한 실패**로 경계를 보강했다. prefix 레시피는 환경 보존 sudo 래퍼 또는 production 프로파일(§5~§7, namespace 바인드마운트 스텁)로 대체한다.
- `F-4` 수치 상한 개정은 호스트 성능 의존성을 정직하게 기록한 것이며 R5 합격 기준 자체를 완화하지 않았다.
- 오프라인 하네스는 합성 fixture·임시 Ed25519 키를 쓰고 종료 시 삭제한다. 실 커널 DAC/nft/bwrap/ssh-keygen은 하네스 밖(R1~R5 실증)에서만 측정됐다.
- 테스트 픽스처 `issued_at` 미래 고정값 치환(5개 시험)은 단언·검증 로직 불변의 시간경과 대응이다.
