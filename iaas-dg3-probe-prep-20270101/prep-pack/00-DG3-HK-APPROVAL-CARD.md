# [HK 승인 요청 ②] IAAS-DG3-CAPABILITY-PROBE-01 — 최종 승인 카드

**상태: DRAFT / 미승인 / 미실행** · 작성 2027-01-01 (KST) · 기준 Astra Handover `v14.26` (DG-1 = PASS, 21/21) · 승인권자 HK 단독
**이 카드 작성·기술 검토 자체는 실행 권한이 아닙니다. GitHub 쓰기·워크플로 등록·실행은 현재 0회이며, HK 승인 ② 전까지 수행하지 않습니다.**

## 1. 승인 단위

| 항목 | 값 |
|---|---|
| 작업 단위 | `IAAS-DG3-CAPABILITY-PROBE-01` |
| 목적 | 실제 C1 실행 환경의 L3 보호·권한·경로 지원 가능성 측정 (PRE-A #2·#19 실측 근거) |
| 대상 조직 | `rhk103-iaas-lab` (존재 확인: id `373910632`) |
| 유일한 대상 저장소 | `iaas-sim` — **읽기 전용 확인 결과 404: 저장소 미확인 → HK 확인 필요(DG3-GAP-01)** |
| 실행 방식 | HK 수동 `workflow_dispatch` (1회만) |
| Runner / Job / 상한 | GitHub-hosted standard `ubuntu-24.04` / 최대 1 job / 600초(10분) |
| 계획 사용량 / 추가 과금 상한 | 최대 10 job-minutes (포함 사용량 약 $0.06 상당 예시) / **$0** |
| 추가 커밋 | 워크플로 1파일 + 준비 커밋 1개 (기존 4파일·동결 워크플로 무수정) |
| 제품 시험 / 승인 소비 / 자동 재시도·재개 | 0건 / 0회 / 0회 |

## 2. 승인 전 확인값

| 확인값 | 현재 값 | 상태 |
|---|---|---|
| 프로브 ID | `DG3-PROBE-001` | 확정 |
| 신규 워크플로 경로 | `.github/workflows/iaas-c1-capability-probe.yml` | 확정 |
| 초안 YAML sha256 | `ab719d6aeebe4a885478aa34590f9207253342a2750806246c8eb22553919965` | 초안 핀 (치환 후 재산출) |
| 내장 스크립트 sha256 | `e98e63511bb7b499b8e009b5ad9b3809b1bf69fb591d5c56b26332a94058fe61` | 초안 핀 |
| 결과 스키마 sha256 | `483d69407599552909842a063b4bc7d10871446ce7b088dc027f5abbe73ecfeb` | 초안 핀 |
| 실행자 GitHub 계정 ID (`HK_NUMERIC_ID`) | 후보 `348796223` (`rhk103`, 읽기 전용 `GET /user`) | **HK 최종 확인 필요 (DG3-GAP-03)** |
| 저장소 ID (`REPOSITORY_NUMERIC_ID`) | **미확정 (TBD_PIN)** | **HK 확인 필요 (DG3-GAP-02)** |
| 기본 브랜치 | `main` 가정 | **미확인 (DG3-GAP-04)** |
| 기존 4파일 기준선 핀 | **미확인 (저장소 404)** | **HK 확인 필요 (DG3-GAP-05)** |
| 최종 워크플로 커밋 SHA (`expected_sha`) | 커밋 전 `null` | 승인 후 커밋 시 확정 (DG-1/PILOT 커밋 사용 금지) |
| 승인 유효기간 | **[HK 지정]** | 미지정 |
| 포함 사용량 잔여 (≥65 표준 Linux 분 상당) | **미확인** | **HK 확인 필요 (DG3-GAP-12)** |
| 추가 과금 차단 증거 | **미확인** | **HK 확인 필요 (DG3-GAP-13)** |
| 기존 Actions 설정 스냅샷 | **미확인 (403/404)** | **HK 확인 필요 (DG3-GAP-09~11, 14)** |

## 3. 승인을 요청하는 변경 범위 (5+1)

1. 조직 Actions를 `iaas-sim` 한정으로 임시 허용한다.
2. Standard hosted runner 유효 상태를 확인하고 필요한 범위에서만 재저장한다.
3. 기존 파일을 변경하지 않고 검토 완료된 프로브 워크플로 1개를 추가 커밋한다.
4. HK가 확인한 해당 커밋에서 수동으로 1 job, 1회, 최대 600초 실행한다.
5. AB-20의 GitHub 서비스 제어 및 해당 실행 결과 로그 전달 통신만 예외로 허용한다(아래 문안은 실제 활성화·실행보다 먼저 효력 성립).
6. 측정 종료 직후 Actions 설정을 기존 상태로 원복하고 신규 워크플로만 HK가 revert/삭제 커밋한다.

**AB-20 예외 문안(요지):** DG-3 capability probe에 한하여 GitHub-hosted runner의 작업 할당·실행 상태 보고·취소 신호 처리·플랫폼 운영에 필요한 GitHub 서비스 제어 및 승인된 프로브 결과의 Actions 로그 전달을 허용한다. 프로브의 임의 외부 HTTP 요청·외부 저장소 접근·패키지 설치·이미지 다운로드·외부 AI 호출·임의 원격 결과 전송은 허용하지 않는다. 프로브는 제품 후보·승인 원문·동결 입력·비밀정보를 반입하지 않는다. 본 예외는 DG-3 단일 실행 한정이며 DG-4·DG-5·DG-6으로 전용할 수 없다.

## 4. 측정 항목 (DG3-M01 ~ M22)

- **신원·실행:** M01 저장소·실행자 신원 / M02 run_id·run_attempt=1 / M03 실행 커밋=workflow SHA
- **호스트:** M04 OS·커널·아키텍처 / M05 UID·GID·그룹 / M06 CPU / M07 메모리 / M08 Python 3.12 경로·버전 / M09 비대화형 sudo / M17 `/tmp` 유형·권한·여유 / M18 FD·프로세스 한도
- **경로·격리(핵심):** M10 `/workspace` 존재·생성 가능성 / M11 `/workspace/c1/` 충돌 여부 / M12 마운트 namespace / **M13 더미 read-only bind(마운트·읽기 동일·쓰기 EROFS)** / M14 신규 더미 immutable 지원·원복 / M15 네트워크 namespace / M16 Docker CLI 여부(이미지 미실행) / M19 더미 정리
- **HK UI 별도 관측(스크립트 자가 확정 불가):** M20 실제 runner 사용량 / M21 추가 청구 / M22 실행 정책 원복

합격 결과는 `probe_state=MEASURED_REVIEW_REQUIRED`, `support_possibility=SUPPORTED_MEASURED`이며 그 외에는 `STOPPED`/`INCOMPLETE`로 남습니다. **어떤 실패·미확인도 자동으로 성공으로 승격하지 않습니다.** `actual_billing_microusd=null`, `additional_charge_ceiling_microusd=0`, `pre_a_satisfied=false`, `product_execution_authorized=false`, `l0_l1_l2_equivalent_to_l3=false` 고정.

## 5. 비용 $0 전제 (실행 전 필수 확인)

- DG-3: 1 job · 최대 600초(10분) · 추가 과금 상한 **$0**. 공식 문서 예시 요율 기준 표준 Linux 10분 ≈ 포함 사용량 $0.06 상당(실제 추가 청구액 아님, 확인 전까지 `actual_billing_microusd=null`).
- `COST_CEILING_CONFIRMED = false` (현재). 다음이 HK 확인 전까지 실제 dispatch 보류: 조직 플랜(Free), 포함 사용량 65 표준 Linux 분 상당 이상 잔여, **실제 유효한 초과 지출 차단**, `iaas-sim` 한정 Actions·standard hosted runner 유효 정책, 승인 외 워크플로·self-hosted/유료 runner 경로 없음. (DG3-GAP-09~15)

## 6. 안전 경계

- 실제 제품·테스트 코드 실행 0건 / 기존 동결 입력 접근·변경 0 / 외부 패키지 설치 0 / 이미지 다운로드 0 / 신규 secret·외부 자격 발급 0
- 승인 소비·원장 생성·실제 Dispatch 0 / 자동 재시도·자동 재개 0 / 추가 과금 상한 $0 / 실패·미확인 상태는 성공으로 승격하지 않음
- 신규 생성한 전용 더미 경로(`/workspace/.dg3-probe-*`, `/tmp/dg3-l3-*`, `/tmp/dg3-attr-*`) 외 기존 파일 삭제·변경 금지. `/workspace/c1`은 존재 확인만, 생성 금지
- `D-03` 완전 분리(`d03_mixed=false`), `rhk103/dart`·`rhk103/DART-` 게시·변경 0, 운영 VM·자택 PC 미사용
- 워크플로: `permissions: {}`, 외부 Action 0, checkout 0, secret 참조 0, 단일 concurrency, `run_attempt=1` 제한, 내부 420초 타임아웃

## 7. 중단 조건

- **실행 전:** DG-3 승인 기록 부재 / AB-20 미승인 / HK 신원·저장소 ID 미확인 / 기존 4파일 변경 / 워크플로 해시 불일치 / 기본 브랜치 불일치 / 승인 외 워크플로 활성 가능성 / 비용 상한·포함량 미확인 / self-hosted·유료 경로 개입 / 이전 `probe_id` 사용 이력 발견 → **dispatch 안 함**
- **실행 중:** Python 3.12 부재·신원 불일치·sudo 불가·`/workspace` 충돌·`/workspace/c1` 기존 존재·비정상 권한/파일 유형·더미 정리 실패·미승인 외부 통신/자원 → `STOPPED` 및 HK 보고. 시간 초과·취소·결과 누락 → `INCOMPLETE`(정리 완료 선언 금지, 성공 결과 임의 복원 금지)

## 8. 롤백 순서 (실행 후)

1) 실제 run 종료 확인 → 2) 대기·중복 실행 확인 → 3) 조직 Actions를 기존 Disabled 상태로 복구 → 4) 표준 hosted runner 설정 원복 → 5) 복구된 유효 정책 재조회 → 6) run 로그·결과 SHA 보존 → 7) HK가 신규 워크플로 추가 커밋만 revert/제거 → 8) 기존 4파일 해시 재대조 → 9) 사용량·비용 재확인 → 10) 성공/실패 기록 후 HK 보고. (원본 파일 삭제·전체 저장소 초기화는 롤백 수단으로 사용하지 않음. 이미 발생한 사용량·실행 기록은 되돌릴 수 없음.)

## 9. 로컬 사전 준비·검증 결과 (2027-01-01)

- `01-PROBE-WORKFLOW.yml`·`02-PROBE-SCRIPT.py` 추출 완료(Astra v14.26 §8.2). `yaml.safe_load`·`bash -n`·`compile()` 통과, 내장 스크립트=파일 바이트 일치.
- 합성 안전시험 **74/74 PASS** (`04-SYNTHETIC-SAFETY-TEST-LOG.txt`): 게이트 19건, 샌드박스 시나리오 14건(정상/마운트 실패/쓰기 허용/정리 실패/`c1` 충돌/심링크/위험 권한/immutable/netns/Docker·chattr 부재/run_attempt=2), 스키마 음성 대조 15건 등.
- **PROBE-PATCH-01 적용(1개 문장 순서 교체):** 원본 초안은 netns 실패로 `STOPPED`가 될 때 `support_possibility`가 `SUPPORTED_MEASURED`로 남는 모순 결과를 만들 수 있음을 합성 재현 → require 성공 뒤 설정하도록 교체. **Astra 확인 필요(DG3-GAP-19)**. 그 외 원문 변경 없음.
- 읽기 전용 GitHub 확인: `rhk103`(id `348796223`), 조직 `rhk103-iaas-lab`(id `373910632`) 존재 확인. `iaas-sim` 404, 조직 Actions 정책·runner 403, billing 404 → **모두 미확인으로 분류**(`03-READONLY-REPO-AND-POLICY-CHECK.json`).
- **GitHub 쓰기·저장소 생성·커밋/푸시·워크플로 등록/실행·`rhk103/DART-` 게시 0회.** 산출물은 로컬 `/workspace/downloads/iaas-dg3-probe-prep-20270101/`에만 존재.

## 10. 미확인 사항 — HK 확인 필요 (총 22건, 상세 `05-ASTRA-REVIEW-GAPS.md`)

**차단 A · 실행 신원·저장소·파일 핀 (8):**
- [ ] GAP-01 `iaas-sim` 존재·Private·조직 소유 확인 (현재 404)
- [ ] GAP-02 `REPOSITORY_NUMERIC_ID` 값 확인·치환
- [ ] GAP-03 `HK_NUMERIC_ID` 최종 확인 (후보 `348796223`)
- [ ] GAP-04 기본 브랜치 `main` 확인
- [ ] GAP-05 기존 4파일 경로·SHA-256 핀 확인
- [ ] GAP-06 기존 워크플로/예약 실행/활성 워크플로·job 0 확인
- [ ] GAP-07 (승인 후) 신규 워크플로 커밋 SHA 확정 — `expected_sha`
- [ ] GAP-08 HK 단독 실행권·다른 쓰기 주체/App/트리거 제거 확인

**차단 B · 비용·정책 (7):**
- [ ] GAP-09 조직 플랜(Free) 확인
- [ ] GAP-10 조직 Actions `iaas-sim` 한정 정책 확인
- [ ] GAP-11 standard hosted runner 유효 정책 확인(재저장 후 재조회)
- [ ] GAP-12 포함 사용량 잔여 ≥65 표준 Linux 분 상당 확인
- [ ] GAP-13 실제 유효 초과 지출 차단 확인
- [ ] GAP-14 self-hosted/유료 runner 경로 없음 확인
- [ ] GAP-15 기존 과금·유료 자원·동시 사용 없음 확인

**실행 전 확인 C · 스크립트·환경·핀 (7):**
- [ ] GAP-16 `mount --bind -o ro` 단일 호출 동작(ubuntu-24.04 util-linux) 확인·보완 여부 판단
- [ ] GAP-17 `/usr/bin/python3.12` 존재(호스티드 이미지) 확인
- [ ] GAP-18 기존 `/workspace` 존재 시 root 소유 전제 확인
- [ ] GAP-19 PROBE-PATCH-01 Astra 확인
- [ ] GAP-20 BRIDGE-01 R8.1 정식 PRE-A 스키마 대조(실행 후 기록 전)
- [ ] GAP-21 조직 Actions 로그 보존 기간 실제 값
- [ ] GAP-22 치환·커밋 후 최종 파일 핀 4종 재산출

## 11. 선택지

**① 사전조건(GAP-01~18) 및 최종 파일 핀 확인 후 DG-3 단일 프로브와 AB-20만 승인 — 권고**
② 필수 측정 범위 또는 실행 정책을 수정한 후 결정
③ 보류

> 이 카드에서 확인되지 않은 칸(특히 GAP-01~18)은 실행 전에 실제 값으로 채워야 합니다. HK가 이미 승인한 DG-1(21건)은 다시 승인받지 않습니다. 이번 승인에 DG-4 구현·저장소 생성·자격 발급·DG-5 PRE-A 전체 실측·HK-D3 위험 수용·HK-D7 발급·실제 제품 663건 실행은 포함되지 않습니다.
