# 01 — 검토 요청 (`IAAS-FIELD-ENV-BOUNDARY-01-APPLY-PREP-01`)

> 안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01-APPLY-PREP-01` (성격: `FINAL_APPLY_PATH_CORRECTION / OFFLINE_IMPLEMENTATION_AND_REGRESSION / REAL_OS_TEST_PREPARATION / NO_PRODUCTION_MUTATION / NOT_AN_EXECUTION_APPROVAL`)
- 기준: R1-PATCH-01 커밋 `993bbce97c80ebf2362729b3f869e7ead62fb192` + Astra `Handover v14.43` 잔여 차단 **EB-P01~EB-P03 3건 전부** 마감 (단일 통합 패치). 기존 설계·R1·EXEC-READY 재개 없음, Option A 재비교·신규 대규모 설계서·공개 witness 없음.
- 방향: **Option B 단일 유지** · `BILLING-EVIDENCE-01` 스냅샷 무수정 승계 · 기존 128개 합성 시험 보존(교정 기대값은 근거와 함께 명시).
- 범위: 오프라인 구현·회귀시험·로컬 패키지 작성·실제 Linux 권한 시험 절차 준비까지. **운영 VM·GitHub·푸시·Pickle App·실제 키/원장·실제 DB·외부 AI 호출·실제 계정/sudoers/방화벽 변경 없음.**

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
```

- 이 패키지는 로컬에만 존재하며 어떤 저장소에도 쓰기·푸시·커밋을 하지 않았다. 게시 시점은 메인 세션이 `D-03`과 별도 조율한다.
- 기존 `08`(R1-PATCH-01) 폴더는 읽기 전용으로 두었고 수정하지 않았다.

## 요청 사항

Astra가 이 패치 원문을 독립 대조해 v14.43 잔여 차단 3건(`EB-P01~03`)의 종결 여부와 실제 적용 후보(`IAAS-FIELD-ENV-BOUNDARY-01-APPLY`) 승격 가능성을 판정해 주기를 요청한다. 특히 v14.43 §20.4에서 미확인으로 남긴 핵심 코드(`rollback.sh` 아카이브/삭제 전체 경로, `fakesys.py`, `test_n07_patch01.py`, `test_n08_integrated.py`, `results.json`, `SHA256SUMS.txt`)와 이번 diff를 우선 대조 대상으로 한다.

| ID | 등급 | v14.43 잔여 원인 | 이번 마감의 해소 |
|---|---|---|---|
| EB-P01 | Critical | 자동 롤백 호출부가 일반 opc 권한으로 root 0700 prestate 매니페스트 존재를 검사해 실제 rollback 전에 종료 가능; `output_bytes()`가 보호 파일 접근 오류를 0으로 간주; 자원 생성 후 매니페스트 갱신 실패 시 복구 계약 미흡; 정지 단계의 전체 시간 상한 처리 | `apply-option-b.sh`·`rollback.sh`의 보호 경로 판독·계측을 전부 `sudo -n`으로 통일. manifest 상태를 `PRESENT/ABSENT/ACCESS_DENIED/ERROR/INVALID`로 구분(접근 거부를 변경 없음으로 해석 금지). 출력 계측은 `PRESENT/REQUIRED_EVIDENCE_MISSING/NOT_CREATED_YET/MEASUREMENT_ERROR`로 분류하고 실패를 0으로 바꾸지 않음(변경 전 rc27 `E_EVIDENCE_MEASUREMENT`, 변경 후 자동 롤백 rc24). 최종 적용 보고서는 자기 자신 포함 `output_bytes_used`(고정점)와 설치 후 재계측(`projected_final == final_measured <= limit`) 대조. 자원 생성 후 manifest 갱신 실패·매니페스트 상태 확인 불능은 `MUTATION_STATE_UNCERTAIN / RECOVERY_REQUIRED / AUTOMATIC_RETRY_FORBIDDEN`(rc29) + `state-uncertain-<EXEC>.json`, 소비 기록 보존·자동 재시도 금지. wall-clock 감시자가 `max_elapsed_seconds` 초과 시 정지 중인 단계 자식을 TERM/KILL. `rollback.sh`의 보호 트리 존재·신원·사후 검증도 `sudo -n` 프로브(ABSENT/ACCESS_DENIED 구분, 프로브 실패 fail-closed rc32), 아카이브 디스크 가드는 `sudo -n df` |
| EB-P02 | High | 승인 카드의 collector `verify`는 일반 감사 사용자였는데 `verify/head`가 root 0700 소비 원장을 직접 읽어 충돌; sudoers는 `append`만 허용; 원장 접근 실패와 누락을 구분하지 않음 | 원장 권한(0700 root)은 넓히지 않고, collector를 소비 원장·prestate 증거를 읽는 단일 제한 신뢰 구성요소로 통일. production에서 `verify/head`도 `sudo -n /usr/local/sbin/iaas-collector verify|head IAAS-*`만 허용, 비root 직접 호출은 원장 읽기 전에 rc3 `ROOT_REQUIRED`. sudoers 5명령 제한 조각(와일드카드 `IAAS-*`로 축소, 임의 파일 읽기·범용 명령 없음). `load_consumption()`이 `EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED` / `..._UNAVAILABLE` / `EVIDENCE_APPROVAL_NOT_CONSUMED`를 구분. 출력은 최소 요약 키만 노출(원장 원문 필드 미노출). 승인 카드·sudoers·실제 설치 파일·회귀시험이 같은 호출 경로를 사용 |
| EB-P03 | Critical | `validate_approval_binding`이 `target_host`를 자기 자신과 비교; `semantic_event_reasons`가 `overall/verdict/expected`를 제출 원본에서 가져와 허위 PASS를 수용 가능 | 호스트 3자 독립 결합: collector가 `/etc/machine-id`에서 호스트를 **직접 측정**하고 `소비 원장 target_host == 측정 호스트 == 봉투 target_host == 적용 보고서 host_measured`(root 전용 prestate `apply-report-<EXEC>.json`을 소비 레코드 sha256·execution/decision/commit/manifest/case·apply_state와 결합)를 대조. 거버넌스 이벤트(`NEGATIVE_CHECKS_RESULT`)는 root 소유 설치 매니페스트의 단계별 기대 ID 집합(build 24 / field-egress 26)과 실제 검사 항목으로 `overall/verdict/evidence_complete/counts/integrity/aggregate`를 **독립 재계산**. 누락·중복·빈 결과·예상 외 ID·FAIL·SKIP·PROBE_ERROR·INCOMPLETE의 PASS 주장은 `EVIDENCE_PASS_CLAIM_REJECTED`로 거부. 일관된 FAIL/INCOMPLETE 증거는 보존(`FAIL_EVIDENCE_PRESERVED`/`INCOMPLETE_EVIDENCE_PRESERVED`)하되 PASS 승격 없음(`independent_pass_promoted=false` 유지) |

## 산출물

| 파일 | 내용 |
|---|---|
| `02-APPLY-PREP-REPORT.md` | EB-P01~03 매핑, 수정 전 반례 3건(+기존 7건 유지), 기대값 교정 내역, 전체 회귀 결과, 명시적 `NOT_RUN` 목록 |
| `02-SCRIPTS-APPLY-PREP-01/` | 패치 스크립트(`apply-option-b.sh`, `rollback.sh`, `iaas-collector.py`, `sudoers-iaas-audit`) + 변경 없는 6개 설치 파일 + `ARTIFACT-MANIFEST.sha256`(측정 SSOT) + `README.md` |
| `03-FOCUSED-DIFF.patch` | R1-PATCH-01(`993bbce9`) 대비 집중 unified diff (스크립트·시험·문서) |
| `tests/` | 오프라인 회귀 하네스 147건 (합성 fixture · 임시 Ed25519 키 · 종료 시 삭제) |
| `logs/` | `results.json`, `test-run.log`, `syntax-check.log` |
| `04-REVISED-HK-APPLY-CARD.md` | `sudo -n` verify/head 반영·자기포함 출력 계측·불확실 상태 반영 카드 초안 (Suspend 확인란 비움) |
| `07-REAL-LINUX-PERMISSION-TEST-PROCEDURE.md` | APPLY 승인 후 실행하는 실제 Linux 커널 권한 시험 절차(읽기 전용/ephemeral) |
| `05-SENSITIVE-SCAN.json` | 20패턴 = 20불리언, `PASS_0_HITS`, 다른 모든 파일 작성 후 스캔 |
| `06-BILLING-EVIDENCE-01.md/.json` | R1-PATCH-01 스냅샷 **무수정** 승계 |
| `00-CASE-MANIFEST.json`, `SHA256SUMS.txt` | 케이스 매니페스트, 체크섬(`sha256sum -c` OK) |

## 검증 요약 (오프라인)

| 항목 | 결과 |
|---|---|
| 오프라인 시험 | **147 / 147 PASS** · FAIL 0 · ERROR 0 · SKIP 0 (237.4s) |
| 모듈별 | N01 25 · N02 22 · N03 20 · N04 6 · N05 12 · N06 17 · N07 21 · N08 5 · **N09(EB-P01) 10 · N10(EB-P02) 5 · N11(EB-P03) 4** |
| 기존 128개 | 128개 전부 유지·PASS (기대값·fixture 교정 6건은 `02-APPLY-PREP-REPORT.md` §5) |
| 신규 19건 | 수정 전 반례 3(EB-P01/02/03) + EB-P01 9 · EB-P02 4 · EB-P03 3 |
| `bash -n` | 6/6 스크립트 OK (+ 테스트 래퍼 1) |
| `py_compile` / JSON parse | Python 18파일 OK · JSON 4파일 OK (`logs/syntax-check.log`; `00-CASE-MANIFEST.json`·`05-SENSITIVE-SCAN.json`은 그 뒤 생성) |
| 민감정보 검사 | `PASS_0_HITS` |
| 실제 OS 권한 시험 | **NOT_RUN** — 절차서 `07-REAL-LINUX-PERMISSION-TEST-PROCEDURE.md` 준비 완료 |

## 명시적 `NOT_RUN` (오프라인에서 증명 불가 — 별도 승인 단위 / 실제 격리 구축 시험)

- 실제 Oracle VM 적용(`apply-option-b.sh --execute`), 실제 `rollback.sh` 복구, 실제 `iaas-audit` OS 사용자 생성·로그인·sudoers 집행
- 실제 커널 DAC 집행(0700/0600 보호 경로 EACCES, `sudo -n` 실제 상승, collector `verify/head` sudoers 5명령 집행) — 오프라인은 `id`/`stat`/`sudo` 테스트 더블·실제 chmod 000 부분 모사로 검증
- 실제 `/etc/machine-id` 호스트 측정(오프라인은 합성), 실제 git HEAD 커밋 결합(`VCS_HEAD_VERIFIED`)
- 실제 `nft` 커널 테이블·drop 카운터 증가·`nft -f` 적용(헬퍼 구조 검증은 테스트 더블 정규 텍스트로만)
- 실제 `bwrap` 네임스페이스와 `/etc/resolv.conf` 부재 관측
- 실제 `ssh-keygen -Y verify` 바이너리(Ed25519+SSHSIG 테스트 더블로 실제 암호 검증)
- 실제 HK 개인키·실제 결정 원장 등록·소비, 실제 Pickle App 일시중지·복원
- 실제 `codex` 호출·실제 계정 인증정보 미러·721MB CLI 복사(제외·플래그 거부)·운영 DB·실제 감사 입력·외부 AI 호출
- 실제 DART 유닛·sshd·postgres 상태 확인(테스트 더블 `systemctl`/`ss`)
- `FIELD-PILOT`·`REAL_663`·`HK-D7`·`DG-3~DG-6`·`D-03`·FV (모두 별도 승인 단위)
- 추가 비용 0의 기존 독립 관리 환경 존재 여부(UNVERIFIED 유지 — HK 확인 사항)

## 승인 경계 (이 패키지로 승인된 것은 없음)

- 이 패키지는 `IAAS-FIELD-ENV-BOUNDARY-01-APPLY-PREP-01` 오프라인 마감 결과물이며, **어떤 실행 승인도 발급·소비하지 않았다.**
- 실제 서명 대상은 수정 완료본의 **신규 게시 커밋과 수정된 설치 매니페스트(`ARTIFACT-MANIFEST.sha256`)** 이며, R1-PATCH-01 커밋을 승인 대상으로 재사용하지 않는다. 실제 검토 통과 + HK `EXECUTION_APPROVAL` 서명 후 별도 승인 단위로 진행한다. FIELD-PILOT·REAL_663으로 자동 승격하지 않는다.
