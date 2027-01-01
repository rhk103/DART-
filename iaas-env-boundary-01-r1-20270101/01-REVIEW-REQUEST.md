# 01 — 검토 요청 (`IAAS-FIELD-ENV-BOUNDARY-01-R1`)

> 안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01-R1` (성격: `OFFLINE_REMEDIATION_AND_REGRESSION`, **실행 승인 아님**)
- 대상: Astra `ENV-BOUNDARY-01` 검토 결과 `Handover v14.41`(`241c8b02` 대비)의 차단 발견 **EB-N01~EB-N06 6건 전부** 수정
- 방향: **Option B 단일** 구현 (A/B 재비교 없음) · `EXEC-READY R1.2`(360/360) 재개 없음 · `BILLING-EVIDENCE-01`은 HK UI 관측 스냅샷 그대로 유지(재요청·유료 크레딧·실제 과금 실험 없음, `additional_charge_ceiling_microusd=0`, `actual_billing_microusd=null`)
- 범위: 오프라인 수정·회귀시험·패키지 제출까지. **운영 VM·GitHub·Pickle App·푸시·실제 키/원장 연결 없음.**

## 상태 플래그

```text
iaas_only                 = true
d03_mixed                 = false
fv_mixed                  = false
approval_issued           = false
approval_consumed         = false
field_pilot_authorized    = false
real_execution            = BLOCKED
actual_billing_microusd   = null
additional_charge_ceiling_microusd = 0
```

## 작성(authoring) 상태와 게시(publication) 상태의 구분 (EB-M01 / EB-M02)

```text
authoring_state   = LOCAL_PACKAGE_READY (이 패키지가 작성 완료되어 로컬에만 존재)
publication_state = NOT_PUBLISHED_LOCAL_ONLY (GitHub 업로드·푸시 0회; push 시점은 메인 세션이 D-03과 조율)
github_writes_this_run = 0
vm_changes_this_run    = 0
```

- 이 매니페스트(`00-CASE-MANIFEST.json`)는 **작성 시점** 상태를 기록하며, 게시 여부와 무관하게 `DRAFT_LOCAL_ONLY`가 아니라 `authoring_state`/`publication_state` 두 필드로 시점을 분리한다.
- 이번 작업에서 `rhk103/DART-` 등 어떤 저장소에도 쓰기·푸시·커밋을 하지 않았다. 패키지 외부 게시는 기존 허용 범위를 넘지 않으며, 게시 시점의 승인·조율은 메인 세션이 판단한다.

## 요청 사항

Astra가 아래 원문을 독립 대조해 **EB-N01~EB-N06 차단 종결 여부**를 판정해 주기를 요청한다. 결과물은 다음 한 묶음이다.

| 파일 | 내용 |
|---|---|
| `02-REMEDIATION-REPORT.md` | EB-N01~06별 원인·수정·수정 전 반례·수정 후 회귀시험 매핑, MINOR EB-M01~M07 처리, `NOT_RUN` 목록 |
| `02-SCRIPTS-R1/` | 수정 스크립트 7종 + `expected-ids.manifest.json` + `hk-decision.schema.json` + sudoers/텀플릿 + `README.md` |
| `03-FOCUSED-DIFF.patch` | 베이스라인 `241c8b02`(`02-SCRIPTS-DRAFT/`) 대비 통합 diff |
| `tests/` | 오프라인 자동 시험 하네스(합성 fixture · 임시 테스트 키 전용) |
| `logs/` | 시험 결과(`results.json`, `test-run.log`), 문법 검사(`syntax-check.log`) |
| `04-REVISED-HK-APPLY-CARD.md` | 수정 완료된 HK 적용 승인 카드(초안 — 아직 어느 승인도 발급되지 않음, `Suspend` 확인란 비움) |
| `05-SENSITIVE-SCAN.json` | 20패턴 = 20불리언, `PASS_0_HITS`, 다른 모든 파일 작성 후 스캔 |
| `06-BILLING-EVIDENCE-01.md/.json` | `241c8b02` 스냅샷 **무수정** 승계 |
| `00-CASE-MANIFEST.json`, `SHA256SUMS.txt` | 케이스 매니페스트 및 체크섬(`sha256sum -c` OK) |

## 검증 요약 (오프라인)

| 항목 | 결과 |
|---|---|
| 오프라인 시험 | **96 / 96 PASS** · FAIL 0 · ERROR 0 · SKIP 0 (`logs/results.json`, 각 시험별 임시 루트 종료 시 삭제) |
| 모듈별 | N01 결과 무결성 25 · N02 승인/권위 22 · N03 격리/통신 19 · N04 권한/수집기 계약 6 · N05 적용/복구 12 · N06 증거 수집 12 |
| `bash -n` | 6/6 스크립트 OK (+ 테스트 더블 래퍼 1) |
| `py_compile` / JSON parse | Python 15파일 OK · JSON 2파일 OK (`logs/syntax-check.log`) |
| 수정 전 반례 | 3건 재현(기준 `241c8b02` 코드 경로 그대로): stdin 충돌 허위 PASS · SKIP의 PASS 승격 · 프로브 예외의 차단 오인 |
| 테스트 키 | Ed25519 실제 암호(임시 생성)로 서명·검증, 시험 종료 시 전부 삭제·패키지 미포함 |

## 명시적 `NOT_RUN` (오프라인에서는 증명 불가 — 실제 `APPLY` 승인 단위에서 수행)

- 실제 Oracle VM 적용(`apply-option-b.sh --execute`), 실제 `iaas-audit` OS 사용자 생성·로그인
- 실제 `nft` 커널 테이블 적재·nft 출력 파싱(헬퍼 구조 검증은 테스트 더블의 정규 텍스트로만 검증)
- 실제 `bwrap` 네임스페이스 마운트/네트워크 격리(인자 구성과 정책 로직만 검증)
- 실제 `ssh-keygen -Y verify` 바이너리(로컬 셸에 없음; Ed25519+SSHSIG 형식 테스트 더블로 실제 암호 검증)
- 실제 HK 개인키·실제 결정 원장 등록·소비, 실제 Pickle App 일시중지·복원
- 실제 `codex` 호출, 실제 계정 인증정보 미러(제외·플래그 거부), 721MB CLI 복사(제외·플래그 거부), 운영 DB·실제 감사 입력
- `FIELD-PILOT`·`REAL_663`·`HK-D7`·`DG-3~DG-6`·`D-03`·FV(모두 별도 승인 단위, 이 패키지 범위 밖)

## 승인 경계 (이 패키지로 승인된 것은 없음)

- 이 패키지는 `IAAS-FIELD-ENV-BOUNDARY-01-R1` 오프라인 수정·시험 결과물이며, **어떤 실행 승인도 발급·소비하지 않았다.**
- 다음 실제 승인 후보는 `IAAS-FIELD-ENV-BOUNDARY-01-APPLY`(수정 패키지에 대한 Astra 독립 대조 통과 + HK 별도 `EXECUTION_APPROVAL` 서명 후)로 유지한다.
- 별도 사실 확인 항목(추가 비용 0의 기존 독립 관리 환경 존재 여부)은 이 패키지에서 조사·변경하지 않았다(미확인 유지).
