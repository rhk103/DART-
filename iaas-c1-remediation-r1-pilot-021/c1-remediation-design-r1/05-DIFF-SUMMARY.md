# 05 — R1 변경 차이표 (Pilot-020 → R1) — MR-02

| 구분 | 내용 |
|---|---|
| 비교 대상 | Pilot-020 게시 4문서 + `SHA256SUMS.txt` (181,824 B) → R1 산출물 |
| 기준 | Astra Round 1 회신 `C1D-N01~N18`, `MR-02`(수정 차이표·체크섬) |
| 성격 | R1 설계 초안 차이표 — 승인 기록 아님 |

## 1. 문서별 변경 요약

| Pilot-020 문서 (sha256 앞 12) | R1 대응 문서 | 주요 변경 |
|---|---|---|
| `00-C1-ASSESSMENT-AND-DESIGN.md` (`6d1d92db4d45`) | `00-C1-R1-DESIGN-REMEDIATION.md` | 같은 5대 영역을 유지하되 전면 보완: N01 CAS 단일화·N02 독립 앵커/2단계·N03 계획/소비/후보 바인딩·N04 12상태·N05 445 manifest·N06 저장소 단위 분리·N07 2단계 job/OIDC/전역 concurrency·N08 실행 VM 재검증 30항목·N09 독립 검증·N10 진본성/이중 권한·N11 단계별 영수증·N12 권한 강하·N13 precheck 래퍼·N14 DG-3/AB-20·N15 후보별 write profile/자원·N16 #25/#26 복원·N17 누적 비용표·N18 32행 핀. §7 1:1 매핑·39 반례·U11~U20 추가 |
| `01-PRE-A-28-CHECKLIST.json` (`2d6ede1eaa78`) | `01-PRE-A-28-CHECKLIST-R1.json` | record_type/schema R1. 28 ID·순서·상태(4/24/0)·담당(17/7/4) 유지. **#25·#26 Mailbox 대상 복원**(N16). HK 결정 참조 8건 추가(15→23, HK-D7 0 유지)·변경 분포/사유 기록. `c1_execution_environment_revalidation`·`ledger_12_state_alignment`·`related_c1_ledger_tests_relocated` 추가. 보존·핀·445 재검증 기록 |
| `01-PRE-A-28-CHECKLIST.md` (`0ecade0a9311`) | `01-PRE-A-28-CHECKLIST-R1.md` | JSON R1에서 기계 생성(동일 28항목·#25/#26 상세 복원·§3 재검증 계층·§4 12상태·§5 HK 참조 분포·§6 검증 범위) |
| `02-HK-DECISION-GATE.md` (`ade25c342501`) | `02-HK-DECISION-GATE-R1.md` | DG-1~6 갱신 판정·내부 4구간·실원장/시험 원장 분리·롤백 조건·AB-20 DG-3 이전·DG-5 표현 정정·DG-6 이중 권한 분리(둘 다 false)·논리곱 2식·서명 정책·HK-D1~D7 갱신표 |
| `SHA256SUMS.txt` (`de144674831e`) | `SHA256SUMS.txt` | R1 패키지 전체 파일(self-excluded) 체크섬 |

## 2. 결함별 변경점 (Pilot-020 → R1)

| 결함 | Pilot-020 서술 | R1 변경 |
|---|---|---|
| C1D-N01 | `createCommitOnBranch`와 `PATCH refs force=false`를 동일 CAS처럼 기술 | `expectedHeadOid` 단일 방식 확정, `PATCH refs` 자동 fallback 제외, 소비 성공·실행 성공 분리 기록 |
| C1D-N02 | 복구 = 임의 커밋 내부 정합 검증 후 재개 / 앵커는 `iaas-evidence` 내 `anchors/` | HK 전용 `iaas-anchors` + 10필드 체크포인트 + 소비 후 A1 필수 2단계 + ancestry/seq/제네시스 검증 + 롤백 시 차단 + 미승인 시 NOT_ESTABLISHED 표기 |
| C1D-N03 | 단수 `candidate_id` 소비 레코드 ↔ 4후보 순차 실행 | 실행 계획(4후보·순서·핀) ↔ 계획 1회 소비 ↔ 후보 서브레코드/Candidate GO/영수증/최종 수락. `EXECUTION_PLAN_V1` 바인딩. `STOP_ON_FIRST_FAILURE`·자동 재개 0. 10반례 대응 |
| C1D-N04 | 원장 11상태 표기 | **12상태** 정정·22허용 전이·금지 전이 전수 거부·final_acceptance 별도 행·GO 8불변조건 매핑·원격 run identity·owner_token 다이제스트 |
| C1D-N05 | 445/23,371,529 B 산술만, 반입 매체·manifest 미정 | 445 전수 manifest(15필드) 생성·재해시 일치·반입 매체(`iaas-sim` `c1-inputs/` 고정 SHA)·승인 범위·폐쇄성 절차·12 필수 시험 |
| C1D-N06 | `iaas-evidence` `Contents: write` + 경로별 분리 표현 | 저장소 단위 분리(`iaas-approvals`·`iaas-anchors` HK 전용, 실행자는 read-only)·권한표 10행·Free private 보호 브랜치 미가정·미승인 시 차단 |
| C1D-N07 | "checkout job read / 커밋 job write / 전체 1 job" 혼재 | 2단계 job(Phase-1 소비 VM/Phase-2 실행 VM)·`permissions:{}`·OIDC claim 15·전역 concurrency 그룹·단일 VM 격리 입증 조건 |
| C1D-N08 | DG-3/5/6 VM 동일시 | `C1_EXECUTION_ENVIRONMENT_REVALIDATION` 30항목(소비 전)·분류 5종·불일치 시 차단·PRE-A 무수정 |
| C1D-N09 | 실제 독립 검증 경로 "공백" 메모 | 독립 검증자 레코드 계약·역할/시각 규칙·무패치 명시 인자·C1 검증 어댑터(`c1_pre_a_verifier.py`)·혼합 금지·상위 PRE-A 전달 |
| C1D-N10 | 승인=HK 계정 커밋+서명 선택 / DG-6에 실행 포함 모호 | 승인 19필드·저장소 격리+신원+재해시·결정론적 서명 PRE-B 규칙·`HK_D7_ISSUANCE_AUTHORIZED`/`REAL_663_EXECUTION_AUTHORIZED` 분리(둘 다 false) |
| C1D-N11 | 네트워크 오류 시 "실행 0" 일괄 서술 | 8분류 모호 실패표·독립 불리언 7·단계별 영속 영수증 8단계·실행 후 오류 0 기록 금지·영수증 멱등 재시도만 허용 |
| C1D-N12 | L3 스택·격리 서술, 권한 강하 미정 | 준비(root) vs 제품(`iaas_exec`) 분리·권하 절차·관측 9항목·L3 검증 8항목·금지 전이 6 |
| C1D-N13 | DG-5에서 `readonly_precheck.py` 직접 호출 예시 | 무수정 + `c1_precheck_runner.py` 래퍼·일회성 scratch 격리·guard 독점 기록·직접 호출 금지·종료코드 보존 |
| C1D-N14 | DG-3 `docker run --rm --network none alpine true` 예시, AB-20 DG-4 이전 | 기존 이미지 inspection only·`--pull=never`·외부 action/설치 0·`--rm` 한정·AB-20 **DG-3 이전**·네트워크 4상태 |
| C1D-N15 | `RLIMIT_FSIZE=0` 미해결 메모 | 후보별 write profile(runtime NO_FILE_WRITE, 나머지 BOUNDED 8 MiB)·자원 상한 확정표·3예산 구분·계약 모사 합성시험 |
| C1D-N16 | #25/#26을 GitHub 원장 위치·CAS로 대응 | Mailbox 저장소 내구성·원자성으로 복원(경로·격리·원자성·재시작·ENOSPC·fixture 구분·VM 소실 구분)·GitHub 원장 시험은 #21/#22·LC로 이동 |
| C1D-N17 | 1 job·10분 근거만 | DG별 job 수·상한 누적표(최대 55~65 job-minutes)·비용 필드 null 유지·상한 0 |
| C1D-N18 | 참조 핀 30행 기재 | **32행** 정정·분류 7종·32/32 재검증·`bridge_phase_evidence.py` 35,017 B `23a1e0b5…` 전체 핀 추가 |

## 3. 변경하지 않은 것

- 28개 PRE-A ID·순서, PRE-B 2개 분리, 상태 집계 4/24/0, 담당 17/7/4, `all_blocks_dispatch=true`.
- Pilot-020 원본 문서·SHA256SUMS, BRIDGE-01 R8.1·READINESS-01·EL-R1·905 보존 자료.
- 기준선 판정(BRIDGE PASS·C1 PARTIAL·C2 제외)과 모든 미승인 경계(`approval_issued=false` 등).

## 4. R1 산출물 체크섬

R1 패키지 전체 파일 목록·SHA-256은 `SHA256SUMS.txt`(자기 제외) 참조. 자기 검증: 패키지 디렉터리에서 `sha256sum -c SHA256SUMS.txt` 전수 `OK`.
