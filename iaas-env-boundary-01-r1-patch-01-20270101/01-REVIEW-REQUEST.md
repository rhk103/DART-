# 01 — 검토 요청 (`IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01`)

> 안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01` (성격: `TARGETED_OFFLINE_PATCH_AND_INTEGRATED_REGRESSION`, **실행 승인 아님**)
- 기준: R1 커밋 `36340c6420e7c3c0c066dbfead5efbe38b11e6ac` + Astra `Handover v14.42` 잔여 차단 **EB-R1-01~EB-R1-04 4건 전부** 수정 (단일 통합 패치)
- 방향: **Option B 단일 유지** (R2 재설계·Option A 재비교 없음) · `EXEC-READY R1.2`(360/360) 재개 없음 · `BILLING-EVIDENCE-01` 스냅샷 무수정 승계
- 범위: 오프라인 패치·회귀시험·로컬 패키지 작성까지. **운영 VM·GitHub·푸시·Pickle App·실제 키/원장·실제 DB·외부 AI 호출 없음.**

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

## 요청 사항

Astra가 이 패치 원문을 독립 대조해 아래 4개 잔여 차단의 종결 여부와 실제 적용 후보(`IAAS-FIELD-ENV-BOUNDARY-01-APPLY`) 승격 가능성을 판정해 주기를 요청한다.

| ID | 등급 | R1 잔여 원인 | 이번 패치의 해소 |
|---|---|---|---|
| EB-R1-01 | Critical | opc 설치기·롤백 신원이 root 전용 소비 원장·prestate 매니페스트와 불일치; 승인 카드 collector 호출과 실제 root 요구 불일치 | 소비를 `sudo -n`(real uid 0)로 수행 후 root 전용 원장 재판독; 원장 소유·권한 유지(완화 금지), 고정 경로; 롤백 매니페스트 sudo 판독; 수집기 `id`/`stat` 신원 소스 통일; 카드 명령 `sudo -n`으로 일치; 실제 카드 흐름 E2E(테스트 env 없음) |
| EB-R1-02 | Critical | 서명 문자열↔호출자 문자열 대조만; 실제 파일·호스트·시간·상한 미결합 | `ARTIFACT-MANIFEST.sha256` 재해시로 설치 파일 10종 측정; `/etc/machine-id` 호스트 측정·approved_hosts; production/offline-test 프로필 분리(신뢰 시각·고정 검증기); 8필드 상한 필수·비null·집행(경과·출력·임시·디스크·0값 4종); 소비 원장 일원화 |
| EB-R1-03 | Critical | 아카이브·sync 오류 무시 후 원본 삭제 가능; 매니페스트·자원 결합 부족; 증거 삭제 옵션; 보고서 저장·DART 무영향 무시; 쓰기 예외 미처리 | 검증된 아카이브(sha256 매니페스트+fsync+sync+chown+chmod) 전에는 삭제 금지, 실패 시 원본·보호 유지 rc33; 자원 신원·고정 허용 범위 검증, rmdir 전용; `--purge-evidence` 거부; apply report 실패 롤백; DART 무영향 게이트 rc28; 수집기 ENOSPC/EIO/fsync/복구 실패 처리·불확실 상태 fail-closed |
| EB-R1-04 | High | 시간초과를 정책 차단 PASS로 오인; 합성 인증정보가 공용 입력에 포함; E2E 봉투가 실제 앞 단계 산출물과 무관; 수집기가 소비 원장·의미 불일치 미대조 | 정책 관측(verified=yes+drop_packets) 전·후 + 커널 drop 카운터 증가(≥1) 결합 시에만 PASS, 모호 시 INCOMPLETE; resolv.conf 부재 확인; 합성 인증정보 분리·종료 삭제·`E_AUTH_SEPARATION`·`tool_synthetic_auth_not_visible`; 수집기가 권위 소비 원장 레코드와 봉투·집계 의미 재계산 대조, verify/head 재검증 |

## 산출물

| 파일 | 내용 |
|---|---|
| `02-FOCUSED-PATCH-REPORT.md` | EB-R1-01~04 매핑, 수정 전 반례 4건, 기대값 교정 내역, 전체 회귀 결과, `NOT_RUN` 목록 |
| `02-SCRIPTS-R1-PATCH-01/` | 패치 스크립트 7종 + `ARTIFACT-MANIFEST.sha256`(측정 SSOT) + `expected-ids.manifest.json` + `hk-decision.schema.json` + sudoers/템플릿 + `README.md` |
| `03-FOCUSED-DIFF.patch` | R1(`36340c64`) 대비 통합 unified diff |
| `tests/` | 오프라인 회귀 하네스 (합성 fixture · 임시 Ed25519 키 · 종료 시 삭제) |
| `logs/` | `results.json`, `test-run.log`, `syntax-check.log` |
| `04-REVISED-HK-APPLY-CARD.md` | 실측 플레이스홀더·상한 확정값·`sudo -n` 수집기 명령 반영 카드 초안 (Suspend 확인란 비움) |
| `05-SENSITIVE-SCAN.json` | 20패턴 = 20불리언, `PASS_0_HITS`, 다른 모든 파일 작성 후 스캔 |
| `06-BILLING-EVIDENCE-01.md/.json` | R1 스냅샷 **무수정** 승계 |
| `00-CASE-MANIFEST.json`, `SHA256SUMS.txt` | 케이스 매니페스트, 체크섬(`sha256sum -c` OK) |

## 검증 요약 (오프라인)

| 항목 | 결과 |
|---|---|
| 오프라인 시험 | **128 / 128 PASS** · FAIL 0 · ERROR 0 · SKIP 0 (180.1s) |
| 모듈별 | N01 25 · N02 22 · N03 20 · N04 6 · N05 12 · N06 17 · N07 21 · N08 5 |
| 기존 96개 | 96개 전부 유지·PASS (기대값 교정 내역은 `02-FOCUSED-PATCH-REPORT.md` §6) |
| 신규 | 32건 (R1 잔여 4건 반례 재현 4 + EB-R1-01~04 수정 시험·통합 시험) |
| `bash -n` | 6/6 스크립트 OK (+ 테스트 래퍼 1) |
| `py_compile` / JSON parse | Python 15파일 OK · JSON 5파일 OK (`logs/syntax-check.log`) |
| 수정 전 반례 | R1 코드 경로 4건 재현 (`prefix_r1_01~04`) + 기존 R1 반례 3건 유지 |
| 민감정보 검사 | `PASS_0_HITS` |

## 명시적 `NOT_RUN` (오프라인에서 증명 불가 — 실제 격리 구축 시험 / 별도 승인 단위)

- 실제 Oracle VM 적용(`apply-option-b.sh --execute`), 실제 `rollback.sh` 복구, 실제 `iaas-audit` OS 사용자 생성·로그인·sudoers 집행
- 실제 root 전용 소비 원장 ACL의 커널 집행(오프라인은 `id`/`stat` 테스트 더블 신원·소유권 모델로 검증)
- 실제 `/etc/machine-id` 호스트 측정(오프라인은 합성), 실제 git HEAD 커밋 결합(`VCS_HEAD_VERIFIED`)
- 실제 `nft` 커널 테이블·drop 카운터 증가·`nft -f` 적용(헬퍼 구조 검증은 테스트 더블 정규 텍스트로만)
- 실제 `bwrap` 네임스페이스(마운트/네트워크/tmpfs)와 `/etc/resolv.conf` 부재 관측
- 실제 `ssh-keygen -Y verify` 바이너리(Ed25519+SSHSIG 테스트 더블로 실제 암호 검증)
- 실제 HK 개인키·실제 결정 원장 등록·소비, 실제 Pickle App 일시중지·복원
- 실제 `codex` 호출·실제 계정 인증정보 미러·721MB CLI 복사(제외·플래그 거부)·운영 DB·실제 감사 입력·외부 AI 호출
- 실제 DART 유닛·sshd·postgres 상태 확인(테스트 더블 `systemctl`/`ss`)
- `FIELD-PILOT`·`REAL_663`·`HK-D7`·`DG-3~DG-6`·`D-03`·FV (모두 별도 승인 단위)
- 추가 비용 0의 기존 독립 관리 환경 존재 여부(미확인 유지)

## 승인 경계 (이 패키지로 승인된 것은 없음)

- 이 패키지는 `IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01` 오프라인 패치 결과물이며, **어떤 실행 승인도 발급·소비하지 않았다.**
- 다음 실제 승인 후보는 `IAAS-FIELD-ENV-BOUNDARY-01-APPLY`(독립 검토 통과 + HK 별도 `EXECUTION_APPROVAL` 서명 후)로 유지한다. 실제 격리 구축·합성 검증은 별도 HK 승인 후보이며 FIELD-PILOT·REAL_663으로 자동 승격하지 않는다.
