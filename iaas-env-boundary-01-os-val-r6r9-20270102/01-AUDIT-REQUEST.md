# 01 — 감사 검토 요청 (`IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-R6R9-01`)

> **안전 경계 유지 + 비차단 분리 + 실가동 최단 경로**

- 작업/케이스 ID: `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-R6R9-01` — v14.46이 요구한 **F-3 삭제 실패 처리 보완 + v14.45 승계 안전 조건 + `iaas-osval-01` 정상 APPLY·패치본 재검증·R6~R9 통합 실증**
- 패키지 폴더: `iaas-env-boundary-01-os-val-r6r9-20270102/` (로컬 산출물. **`rhk103/DART-` 푸시는 지시에 따라 보류**)
- 성격: `OS_VALIDATION_EVIDENCE / LOCAL_PATCH / NOT_AN_EXECUTION_APPROVAL`
- 기준: 승인 근거 **HK #187012 선택 ①**, 기준 문서 **Astra Handover v14.46**(`b591bae0`), 직전 기준 패키지 `iaas-env-boundary-01-os-val-r1r5-results-20270102/`
- 대상: 검증 전용 폐기 가능 VM `iaas-osval-01` 하나만. 운영 `dart2`·운영 DB·외부 AI·유료 서비스·GitHub App 변경 **0회**, `dnf` **0회**(0.49GiB RAM 주의).

## 상태 플래그

```text
iaas_only                 = true
d03_mixed                 = false
fv_mixed                  = false
approval_issued           = false        (이 패키지는 승인을 발급하지 않음)
approval_consumed_by_this_package = false (HK 결정 소비는 검증 VM 내부 합성 결정에 한함)
field_pilot_authorized    = false
real_execution            = BLOCKED      (FIELD-PILOT·REAL_663·운영 APPLY는 별도 승인 유지)
actual_billing_microusd   = null
additional_charge_ceiling_microusd = 0
github_writes             = 0
```

## 요약

1. **F-3 완료 보완**: `iaas-egress-allow.sh init`이 테이블 생성 직후 소유 지문(counter 정규화 listing sha256)을 기록하고, 생성 후 실패 시 ① 지문 대조 소유 확인 ② `nft delete` rc 기록 ③ 엄격 3상태 재조회(`ABSENT`/`PRESENT`/`QUERY_ERROR`) ④ 삭제 rc0 **및** 재조회 `ABSENT`일 때만 제거 확인(rc8 `E_TABLE_VERIFY`) — 그 외는 구조화 `EGRESS_INIT_CLEANUP` JSON과 `E_CLEANUP_RECOVERY_REQUIRED` **rc12**(residual/recovery_required)로 기록하며 부재 확인 전 "removed"를 주장하지 않는다. `verify`/`refresh`도 상태 조회 오류를 부재로 처리하지 않는다(`E_TABLE_STATE_UNVERIFIED` rc8).
2. **v14.45 승계 안전 조건 3건 보완**: ① `rollback.sh` — 기존 `.ROLLBACK_IN_PROGRESS`는 **충돌**로 분류해 내용 보존·무변경·삭제 중단(rc30 `MARKER_COLLISION`/`MARKER_STATE_UNVERIFIED`), 마커는 토큰+root 신원 확인 후에만 제거, `input`의 동일명 파일은 원본으로 아카이브·보존 ② 상태 조회 오류를 부재로 처리하지 않음(롤백 nft 3상태) ③ watchdog `/proc` 관측 오류·빈 대상·개별/flags/시각 불일치를 `termination_confirmed=false`로 fail-closed, 종료 미확정 시 원본·보호·증거를 보존하고 파괴적 복구를 중단(rc32).
3. **오프라인 회귀 175/175 PASS**: R1~R5 164건 보존 + `test_n14_osval_r6r9_safety.py` 신규 11건. 승계 규칙 반영으로 기대값 2건을 정직하게 수정(재시도 마커 충돌 rc30 후 운영자 확인 제거→VERIFIED; 미확정 watchdog는 보존 쪽으로 기대값 변경) — `04-TESTS-DIFF.patch`.
4. **실제 VM 통합 실증** (`iaas-osval-01`, production 프로필, 합성 HK 결정): 정상 APPLY rc28(`APPLY_STATE=APPLIED`, 비-DART 정상 설계) → **F-2 PASS**(rc2 `E_OFFLINE_SUDO_BOUNDARY`, 소비 0), **F-1 PASS**(빌드 24건 중 22 PASS, `client_dart_paths_absent` PASS, FAIL 2건은 비-DART 환경 `NOT_APPLICABLE`), **F-3 실커널 PASS**(invalid allowlist rc9/9/11 후 `inet iaas_egress` 0개, 재init `verified=yes`, 충돌 rc8), **R6·R7·R8 PASS**, **R9 기술 프로브 PASS**(FIELD-EGRESS만 승인 목적지 부재로 `NOT_RUN`).
5. 원상 복구·사후 대조 완료: rollback rc32(비-DART 항목 + intake 보존 2건), 증거 추출 후 수동 정리, 사전↔사후 스냅샷·preflight 동일(`bubblewrap 0.6.3` 승인 유지분만). 패키지 민감정보 스캔 **`PASS_0_HITS`**.

## 1. 게이트·사전 정합화

| 항목 | 결과 |
|---|---|
| G1 비-DART | 동일 호스트(SSH host key sha256 prefix `57e2cd9e3522`, hostname hash `cb456fd91673e5f7`, machine-id raw sha prefix `c699e65ef302b69d`), Oracle Linux 9.8, kernel `6.12.0-209.119.7.2.el9uek.x86_64`, DART 유닛 0/4 inactive, DART 경로 6종 부재, 5432 미청취, IMDS displayName `iaas-osval-01`(VM.Standard.E2.1.Micro) |
| 이전 `CLEANUP_VERIFIED=false` 정합화 | 잔존물 아님: 초기 `/tmp` 목록이 `systemd-private-<id> (4 units)`로 뭉쳐 기록돼 상세 이름 목록과 문자열 비교가 성립하지 않았던 형식 불일치. 당시 false는 소급 변경하지 않고 현 상태를 신규 기준 상태로 확정(`/tmp` 8항목, nft 기본 3테이블, sudoers 3파일, iaas 경로 전무). `bubblewrap 0.6.3-1.el9_8.1`(rpm -V rc0) 승인 유지 |
| 자원 | 498MiB RAM·여유 268MiB, disk 24G 여유, load 0.00. 기존 `dnf-makecache.service`·`mcelog.service` failed는 시험 전부터 존재(dnf 미호출) |
| G3 | VM 내 `ARTIFACT-MANIFEST.sha256` 10/10 OK (`566e4082…`) |

## 2. 정상 APPLY 및 패치본 실증

- **정상 APPLY(production)**: `rc 28` = `E_UNAFFECTED_UNVERIFIED`(비-DART 환경의 정상 설계), `APPLY_STATE=APPLIED`, `APPLY_EVIDENCE_COMPLETE=true`, manifest status `APPLIED`, apply report `boundary_accepted=false`(운영 게이트 미삭제), 소비 기록 생성(`HK-DEC-20270102-8601`, `EXEC-OSVAL-R6R9-APPLY-0001`).
- **F-2**: `offline-test` + 비어 있지 않은 `IAAS_ROOT_PREFIX`를 stock sudo로 실행 → `rc2 E_OFFLINE_SUDO_BOUNDARY`(env_reset/secure_path, 누락 `IAAS_ROOT_PREFIX`·`IAAS_EXECUTION_PROFILE`·`PATH_STUB:nft/install/visudo` 명시, 소비 원장 미생성).
- **F-1**: 실 Linux 빌드 네거티브 24건 = **22 PASS / 2 FAIL**. FAIL 2건은 `blast_dart_services_active`(0/4)·`blast_postgres_listening`(5432 없음) = 비-DART 환경 `NOT_APPLICABLE`, overall은 정직하게 `FAIL` 유지. **`client_dart_paths_absent` PASS**, run 디렉터리 `neg-tool-*`/`neg-client-*` 구분 확인.
- **F-3 실커널**: 테이블 삭제 후 설치 헬퍼로 missing `rc9` / malformed `rc9` / unresolved `rc11` → 매회 `inet iaas_egress` 0개(실커널 객체 미생성). 정상 재init `rc0 verified=yes`, 재init 충돌 `rc8 E_TABLE_COLLISION`.
- **F-3 삭제·재조회 실패 반례**(오프라인 fake nft 훅, `test_n14` 5건): delete rc1 → `rc12`, `delete_rc=1`, `recheck=PRESENT`, `residual=true`, 테이블 잔존 / 재조회 실패 → `rc12`, `recheck=QUERY_ERROR`, `residual=UNKNOWN` / 소유 지문 불일치 → `DIFFERENT_OBJECT`, 삭제 미시도·보존 / 조회 오류 → init·verify·refresh `rc8 E_TABLE_STATE_UNVERIFIED` / 성공 시 구조화 기록이 최종 오류보다 먼저 출력. **한계**: 실커널에서의 삭제 실패 주입은 고립된 수단 부재로 미수행(오프라인으로 검증).

## 3. R6~R9 결과

| 항목 | 결과 | 핵심 증거 |
|---|---|---|
| **R6 제한 명령 정책** | **PASS** | sudoers `0440 root:root`, `visudo -c` parsed OK, `sudo -l`에 5명령만(refresh/verify/append */verify IAAS-*/head IAAS-*). iaas-audit(uid 987)의 sudo true/id/cat shadow/egress init·status/임의 bash/비케이스 전부 거부(rc1). 허용 2명령 rc0 `verified=yes`. 비특권 직접 collector head/verify/append rc3 `ROOT_REQUIRED`. DAC: prestate·consumed·sudoers EACCES, egress conf 읽기 936B·쓰기 EACCES, run 쓰기 OK·input/intake EACCES. 계정 `LK`·shadow locked |
| **R7 수집기·원장** | **PASS** | 실제 소비 기록·apply report에 결합된 합성 봉투 `sudo collector append` rc0 seq1 `readback_verified=true`(head `c60b3c63…`), head/verify rc0 count=1 최소 필드만. 호스트 불일치 봉투 → collector rc9 `EVIDENCE_EVENT_TARGET_HOST_MISMATCH`(count 1 유지). 보호 원장 사본 변조 → `EVIDENCE_HASH_MISMATCH:1` rc1, 원본 verify rc0 유지. 원장 최종 perms root root 600. (사본 변조는 원본을 건드리지 않고 `/tmp` prefix 복사본에서 수행) |
| **R8 호스트 결속** | **PASS** | measured = consumption.target_host = apply report host_measured = manifest target_host = envelope target_host 5자 전부 일치(`iaas-host-v1-0bfbf50d295…`), 불일치 봉투 거부 rc9 |
| **R9 기술 프로브** | **PASS(부분)** | 실 nft 구조(skuid 987·drop counter·approved4/6·hook output)+verify `verified=yes`; drop delta — audit→TEST-NET `0xC0000255:443` +2, audit→loopback:22 +2, **opc 둘 다 +0**; 실 bwrap 0.6.3(빌드 검증); 실 ssh-keygen -Y verify 정상 VRC=0·변조 BADVRC=255 |
| **FIELD-EGRESS** | **NOT_RUN** | HK #187012에 승인 목적지·허용 범위 명시 없음(v14.46 §12). 실제 모델 호출·실제 인증정보·유료 0 |

운영 DART 4유닛 무영향은 비-DART VM에서 `NOT_APPLICABLE`로 분리(운영 게이트 삭제·자동 PASS 없음).

## 4. 복구·정리

- `rollback.sh` **rc32** (`ROLLBACK_FAILED`, passed 19 / failed 3):
  - `blast_dart_services_active` — 비-DART 환경 `NOT_APPLICABLE`.
  - `created_dirs_removed`·`unexpected_content_preserved` — R7 시험 봉투 2개가 `/srv/iaas/intake`에 남아 롤백이 **데이터 보존 원칙대로 보존**(삭제 안 함)한 결과. 나머지(계정·그룹·sudoers·헬퍼 5+expected-ids·nft 테이블·etc/iaas·run 아카이브 검증 후 제거·input 빈 디렉터리 rmdir)는 제거 완료.
- 증거 추출: apply report·prestate manifest·소비 기록·ledger jsonl·rollback-archive(run/neg-*·negative-checks 보고서·etc-iaas)·intake 봉투 2개를 tar(8,323 B, sha256 `1ec6a76e4333f423a99096483e78b1425af7a346bfe0d9ca8be5a2205dcd0bc3`)로 추출 → 패키지 `evidence/vm_evidence/`에 정제 사본 수록(원 tar는 raw에서만 보관).
- 추출 후 수동 정리: `/var/lib/iaas-evidence`·`/var/lib/iaas-decisions`·`/srv/iaas`·`/tmp/iaas-osval-r6r9` 제거 확인.
- 사전↔사후: 계정/그룹 부재, nft 기본 3테이블, 경로 12종 ABSENT, sudoers 기본 3파일, 프로세스 0, 수신 포트 동일, `/tmp` 8항목 동일(시험 전용 `/tmp/iaas-osval-r6r9`는 제거), `bubblewrap 0.6.3`만 유지. preflight 전후 객체 동일.

## 5. 민감정보 스캔·마스킹

- `05-SENSITIVE-SCAN.json`: 기존 20패턴(20불리언 1:1) + 추가 7검사, **`PASS_0_HITS`**.
- 정제: IPv4 리터럴 → `0xC0000255`(합성 TEST-NET-1)·`<loopback-v4>`·`<any-v4>`, systemd-private 32-hex 스코프 ID → `<id-redacted>`, 13자리 epoch-ms 정수 → `<epoch_ms_redacted>`(ISO 보존). 전체 호스트 ID는 요약에서 24자 prefix만, 정제 증거 사본은 host id 전체가 남되 원문 machine-id·IP·키는 0건.

## 6. 수록 파일

| 파일 | 내용 |
|---|---|
| `00-CASE-MANIFEST.json` | 케이스 매니페스트 |
| `01-AUDIT-REQUEST.md` | 이 요청서 |
| `02-SCRIPTS-R6R9-PATCHED/` | 설치 스크립트 10종 + `ARTIFACT-MANIFEST.sha256`(sha256 `566e4082…`) + README + `hk-decision.schema.json` |
| `03-F3-R6R9-SCRIPTS.diff` | R1R5 패치본 대비 스크립트·매니페스트·README diff |
| `04-TESTS-DIFF.patch` | R1R5 tests 대비 diff |
| `05-SENSITIVE-SCAN.json` | 20패턴+7검사 = 0건 |
| `07-REAL-LINUX-PERMISSION-TEST-PROCEDURE.md` | 절차서 §1.2·§1.5·§11 정비 + §14 결과 |
| `logs/` | `results.json`(175), `test-run.log`, `syntax-check.log` |
| `iaas-osval-01-r6r9-result-20270102.json` | 통합 결과 요약(정제) |
| `evidence/` | VM 원시 출력 정제 사본(`*_sanitized.json`) + 증거 사본(`vm_evidence/`) |
| `tests/` | 오프라인 회귀 하네스 175건 |
| `SHA256SUMS.txt` | 패키지 체크섬 |

## 7. 요청 판정 (Astra)

1. F-3 삭제·재확인 실패 처리 보완(rc12 구조화 기록·소유 확인·부재 재확인)과 승계 안전 조건 3건 보완의 독립 검토.
2. `iaas-osval-01` 정상 APPLY·패치본(F-1/F-2/F-3) 재검증·R6~R9 실제 결과 검토.
3. FIELD-EGRESS(`NOT_RUN`)를 포함해 실제 FIELD-PILOT 진입에 남은 조건 판정.

## 8. 투명 고지·한계

- 이 패키지는 어떤 실행 승인도 발급·소비하지 않는다(`approval_issued=false`). FIELD-PILOT·REAL_663·운영 APPLY·HK-D7은 미승인 유지.
- 실커널에서의 F-3 **삭제 실패·재조회 실패 주입**은 고립된 실패 주입 수단이 없어 오프라인 fake nft 훅으로만 검증했다. 실커널에서는 invalid allowlist 무객체·정상 재init·충돌 거부를 검증했다.
- 비-DART 환경의 DART 무영향 검사 2건은 `NOT_APPLICABLE`로 분리했으며 overall FAIL을 PASS로 바꾸지 않았다.
- rollback rc32는 위 실패 3건 때문이며 성공으로 표기하지 않았다.
- `rhk103/DART-` 푸시는 하지 않았다(로컬 산출물). 운영 VM·운영 DB·실제 인증정보·실제 AI 호출·유료 기능 0.
