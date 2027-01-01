# 01 — 검토 요청 (`IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01`)

> 안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01` — `IAAS-FIELD-ENV-BOUNDARY-01-OS-VALIDATION-01`의 **오프라인 교정·실제 OS 검증 준비** 부분 (성격: `OFFLINE_REMEDIATION / OS_VALIDATION_PREPARATION / NO_PRODUCTION_MUTATION / NOT_AN_EXECUTION_APPROVAL`)
- 기준: `APPLY-PREP-01` 패키지(커밋 `e3b7f6086310ef8bb293d82427a2031336b169d3`) + Astra `Handover v14.44` 지적 **AP-S01·AP-S02·AP-S03** 오프라인 마감. 기준 폴더는 읽기 전용으로 두었고 수정하지 않았다(`sha256sum -c` OK).
- 방향: **Option B 단일 유지** · 기존 147/147 회귀시험 보존(테스트 ID 불변) + AP-S01/AP-S03 신규 8개 · `06-BILLING-EVIDENCE-01.md/.json` 무수정 승계 · 추가 설계 라운드·Option A 재비교·공개 witness 없음.
- 범위: 오프라인 코드 교정·회귀시험·`07` 실제 Linux 절차 정정·HK 적용 카드 개정·로컬 패키지 작성까지. **운영 VM·실제 DART VM 결함 주입·GitHub 쓰기/푸시·Pickle App·실제 인증정보/DB·외부 AI 호출·실제 계정/sudoers/방화벽 변경 없음.** 이 패키지는 아직 어떤 곳에도 게시·푸시되지 않았다.

## 상태 플래그

```text
iaas_only                 = true
d03_mixed                 = false
fv_mixed                  = false
approval_issued           = false
approval_consumed         = false
field_pilot_authorized    = false
real_execution            = BLOCKED
authoring_state           = LOCAL_PACKAGE_READY
publication_state         = NOT_PUBLISHED_LOCAL_ONLY
actual_billing_microusd   = null
additional_charge_ceiling_microusd = 0
github_writes_this_run    = 0
vm_changes_this_run       = 0
push_this_run             = false
```

- 이 패키지는 로컬에만 존재하며 어떤 저장소에도 쓰기·푸시·커밋을 하지 않았다. 게시 시점은 메인 세션이 `D-03`과 별도 조율한다.
- 기준 `APPLY-PREP-01` 폴더(`iaas-env-boundary-01-apply-prep-01-20270101`)는 읽기 전용이며 수정하지 않았다.

## 요청 사항

Astra가 이 패치 원문(집중 diff·스크립트·시험·문서·로그)을 독립 대조해 `Handover v14.44`의 **AP-S01(Critical)·AP-S02(Critical)·AP-S03(High)** 종결 여부와 실제 OS 검증 단계(`IAAS-FIELD-ENV-BOUNDARY-01-OS-VALIDATION-01`)로의 진행 가능성을 판정해 주기를 요청한다. 특히 `rollback.sh`의 아카이브 순회·삭제 경계 전체 경로, `apply-option-b.sh` 감시자·이벤트, `tests/cases/test_n12_os_val_prep_ap_s.py`, `07-REAL-LINUX-PERMISSION-TEST-PROCEDURE.md`, `logs/test-run.log`(N09/N12 감시자 시험), `logs/results.json`을 우선 대조 대상으로 한다.

| ID | 등급 | v14.44 지적 원인 | 이번 마감 |
|---|---|---|---|
| AP-S01 | Critical | `rollback.sh`의 `os.walk` 기반 아카이브 manifest/fsync가 디렉터리 순회 오류를 무시하고, 아카이브 미확인 `run/input`의 목록 조회 실패(`ls -A 2>/dev/null \|\| true`)를 빈 디렉터리로 처리한 뒤 재귀 삭제(`rm -rf`)에 도달할 수 있었다. 실패 보고는 경로 존재를 내용 보존으로 과대 표시했다. | `rollback.sh`: ① manifest/fsync를 `os.scandir` 엄격 순회로 교체(조회·lstat·읽기·fsync 오류 즉시 실패, 특수 항목 `UNSUPPORTED_ENTRY_TYPE` 보존·중단, 디렉터리 항목 포함). ② `archive_failure_stop`이 `ORIGINAL_PATH_PRESENT` / `ORIGINAL_CONTENT_VERIFIED` / `PRESERVATION_UNVERIFIED`를 분리 보고. ③ `run/input`은 검증된 아카이브(manifest 정확 일치 + 신원 일치)가 있을 때만 재귀 제거; 없으면 엄격 목록 조회로 빈 디렉터리 확인 시 `.ROLLBACK_IN_PROGRESS` 명시 제거 + `rmdir`만, 내용 존재는 보존, 조회 오류는 보존 + `directory_listing_verified=false`(critical, rc32). ④ 소비 원장 목록·rmdir 실패 후 목록 확인도 엄격 조회로 전환. ⑤ HK 적용 카드의 삭제 범위 문구를 구현과 정확히 일치시킴. 신규 실패 주입 시험 6개(반례 재현·순회 오류·FIFO 무블록 중단·복사 실패 내용 검증·빈 디렉터리 rmdir 전용·목록 실패 보존). |
| AP-S02 | Critical | `07` 절차서가 전체를 읽기 전용·임시 자원으로 설명했으나 R3~R5는 실제 `groupadd/useradd/nft` 등 OS 변경을 수행할 수 있고, R4는 자동 복구 없이 자원을 남기며, 체크섬 기준 디렉터리도 불일치했다. | `07-REAL-LINUX-PERMISSION-TEST-PROCEDURE.md` 전면 개정: 시험을 A(제한된 임시 파일 권한, 시스템 변경 없음: R1~R2) / B(실제 OS 변경 가능: R3~R5) / C(설치 후 실제 권한·커널: R6~R9)로 분류. **운영 DART Oracle VM 결함 주입 절대 금지**, R3~R5는 HK가 별도 승인한 독립·폐기·복원 가능 환경에서만. 사전 중단 게이트 G0(별도 HK 승인)·G1(운영 DART VM 아님 확인)·G2(외부 복원 경계, R4는 패키지 롤백 비의존)·G3(패키지 루트/설치 디렉터리 체크섬 분리)·G4(전후 상태 스냅샷·임시 키)·G5(R3~R5 전용 환경 게이트). root 소유 임시 자원·임시 키 정리와 전후 대조 `CLEANUP_VERIFIED` 기준 추가. 독립 환경 DART 비대상 입증과 운영 VM DART 필수 게이트 분리(자동 PASS·승격 금지). |
| AP-S03 | High | 보고서의 `10.3초`는 어떤 원시 측정값에도 근거하지 않은 수치였고, 유일한 원시 기록은 개별 시험 로그 `19.05s`(전체 테스트 함수 벽시계)였다. 시험은 준비·기한·종료·복구를 한 숫자로 뭉갰고, 감시자는 종료 신호 실패를 무시하고 자식 종료를 확인하지 않았으며 실제 권한 상승 자손 종료는 미입증이었다. | 원인 규명(§2 보고서): `02-APPLY-PREP-REPORT.md:67`의 `10.3초 내`는 `logs/test-run.log:138`(`19.05s`)·`logs/results.json`(`duration_s 19.05`, 상세 `in 19.1s`)과 불일치하는 미측정 서술이며, `19.05s`는 `t0`→`do_apply` 전체(키 생성·서명·철회 원장 준비 + 10s 기한 + TERM/KILL 1초 + 롤백 + 아카이브) 벽시계다. 수정: `apply-option-b.sh` 감시자를 정확한 기한(`apply_started_ms + limit`) 트리거·구조화 이벤트(`watchdog_event.1`)·`sudo -n kill` 폴백·PID별 종료 확인으로 교체, `rollback.sh` 보고서에 `timing` 분리 시각과 `watchdog_termination_confirmed` fail-closed 체크 추가, 기한 초과에도 필수 복구·증거 보존 유지. 신규 시험 2개(실제 PID 종료 증명·미확인 종료 fail-closed). |

## 산출물

| 파일 | 내용 |
|---|---|
| `02-OS-VAL-PREP-REPORT.md` | AP-S01~S03 원인→수정→시험 매핑, `10.3s` vs `19.05s` 정확한 원인, 수정 후 분리 시각·PID 종료 증거, 전체 회귀 결과, `NOT_RUN` 목록 |
| `02-SCRIPTS-OS-VAL-PREP/` | 패치 스크립트(`apply-option-b.sh`, `rollback.sh`) + 변경 없는 8개 설치 파일·schema + `ARTIFACT-MANIFEST.sha256`(10종, 측정 SSOT) + `README.md` |
| `03-FOCUSED-DIFF.patch` | `APPLY-PREP-01`(`e3b7f608`) 대비 집중 unified diff (스크립트·시험·문서) |
| `tests/` | 오프라인 회귀 하네스 **155건** = 보존 147 + 신규 8 (`test_n12_os_val_prep_ap_s.py`), 합성 fixture·임시 Ed25519 키·종료 시 삭제 |
| `logs/` | `results.json`, `test-run.log`, `syntax-check.log` |
| `04-REVISED-HK-APPLY-CARD.md` | AP-S01 삭제 범위·AP-S03 시각/종료 확인 반영 HK 적용 카드 초안 (Suspend 확인란 비움) |
| `07-REAL-LINUX-PERMISSION-TEST-PROCEDURE.md` | AP-S02 격리 경계·사전 중단 게이트·정리 검증 반영 실제 Linux 시험 절차 |
| `05-SENSITIVE-SCAN.json` | 20패턴 = 20불리언, `PASS_0_HITS`, 다른 모든 파일 작성 후 스캔 |
| `06-BILLING-EVIDENCE-01.md/.json` | `APPLY-PREP-01` 스냅샷 **무수정** 승계 |
| `00-CASE-MANIFEST.json`, `SHA256SUMS.txt` | 케이스 매니페스트, 체크섬(`sha256sum -c` OK) |

## 검증 요약 (오프라인)

| 항목 | 결과 |
|---|---|
| 오프라인 시험 | **155 / 155 PASS** · FAIL 0 · ERROR 0 · SKIP 0 |
| 모듈별 | N01 25 · N02 22 · N03 20 · N04 6 · N05 12 · N06 17 · N07 21 · N08 5 · N09 10 · N10 5 · N11 4 (= 보존 147) · **N12(AP-S01/S03) 8** |
| `bash -n` | 6/6 스크립트 OK (+ 테스트 래퍼 1) |
| `py_compile` / JSON parse | Python 19파일 OK · JSON 4파일 OK (`logs/syntax-check.log`; `00-CASE-MANIFEST.json`·`05-SENSITIVE-SCAN.json`은 그 뒤 생성) |
| 민감정보 검사 | `PASS_0_HITS` |
| 실제 OS 권한 시험 | **NOT_RUN** — 절차서 `07` 개정 준비 완료, 별도 HK 승인 필요 |

## 명시적 `NOT_RUN` (오프라인에서 증명 불가 — 별도 승인 단위 / 실제 격리 환경 시험)

- 실제 Linux 커널 권한 시험 R1~R9 전부(`07` 절차서 준비만; 실행 0회). 특히 R3~R5는 독립·폐기 가능 환경과 HK 별도 승인 없이는 실행 금지.
- 실제 Oracle VM/DART VM 적용(`apply-option-b.sh --execute`), 실제 `rollback.sh` 복구, 실제 `iaas-audit` OS 사용자 생성·로그인·sudoers 집행.
- 실제 커널 DAC 집행(0700/0600 보호 경로 EACCES, `sudo -n` 실제 상승), 실제 `nft`/`bwrap`/`ssh-keygen -Y verify`, 실제 `/etc/machine-id` 호스트 결합.
- 실제 권한 상승(root) 하위 프로세스에 대한 감시자 종료 강제·`sudo -n kill` 폴백의 실제 커널 집행(오프라인은 같은 uid 자식 종료 확인 + 합성 이벤트로 fail-closed 계약 검증).
- 실제 HK 개인키·실제 결정 원장 등록·소비, 실제 Pickle App 일시중지·복원(TRACK A), 실제 DART 유닛/sshd/postgres 상태, 실제 코드/인증정보/운영 DB/외부 AI 호출.
- `FIELD-PILOT`·`REAL_663`·`HK-D7`·`DG-3~DG-6`·`D-03`·FV.
- 추가 비용 0의 기존 독립 관리 Linux 환경 존재·복원성(UNVERIFIED 유지 — HK 확인 사항).

## 승인 경계 (이 패키지로 승인된 것은 없음)

- 이 패키지는 `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01` 오프라인 교정·검증 준비 결과물이며, **어떤 실행 승인도 발급·소비하지 않았다.**
- 실제 서명 대상은 수정 완료본의 **신규 게시 커밋과 수정된 설치 매니페스트(`02-SCRIPTS-OS-VAL-PREP/ARTIFACT-MANIFEST.sha256`)** 이며, `APPLY-PREP-01`(`e3b7f608`)·`R1-PATCH-01`(`993bbce9`) 커밋을 승인 대상으로 재사용하지 않는다. 실제 검토 통과 + 별도 HK 승인 후에만 다음 단계(격리 환경 실제 OS 시험 또는 운영 APPLY)로 진행한다.
