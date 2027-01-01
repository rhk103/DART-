# 05 — 실제 DG-3 실행 전 HK 확인 필요 잔여 항목 (Astra v14.26 검토 반영)

- 기준: Astra `Handover v14.26` (`/workspace/iaas-interop/inbox/IAAS-DG1-PRE-A-READINESS-PACK-20270101-R1/reply-raw.txt`, 3,053줄, sha256 `fee1d4a65a6dfcce1f97ee26b7161a347ccc6484ca3a9bc7beb48e0f0deb7e2d`)
- 작성: 2027-01-01 (KST), Pickle DG-3 실행 패키지 사전 준비(로컬 전용)
- 상태: **DRAFT / NOT AUTHORIZED / NOT EXECUTED** — GitHub 쓰기 0회, 워크플로 등록·실행 0회
- 잔여 항목 수: **22건** (DG3-GAP-01 ~ DG3-GAP-22)
  - 차단 A · 실행 신원·저장소·파일 핀: 8건 (GAP-01~08)
  - 차단 B · 비용·정책: 7건 (GAP-09~15)
  - 실행 전 확인 C · 스크립트·환경·핀: 7건 (GAP-16~22)

> 아래 "확인 불가(403/404)"는 2027-01-01 로컬 `gh api` **읽기 전용 GET** 결과다. 엔드포인트별 상태·응답 요지는 `03-READONLY-REPO-AND-POLICY-CHECK.json`의 `endpoint_evidence`에 모두 기록했다. 모든 항목은 HK가 GitHub 화면에서 확인하거나, 저장소에 Pickle 읽기 권한을 부여해야 해소된다.

---

## A. 차단 — 실행 신원·저장소·파일 핀 (실 dispatch 전 필수)

| ID | 항목 | 현재 상태 | 근거 / 확인 방법 |
|---|---|---|---|
| DG3-GAP-01 | `rhk103-iaas-lab/iaas-sim` 존재·가시성·소유자 | **UNVERIFIED_REQUIRES_HK_CHECK** | `GET /repos/rhk103-iaas-lab/iaas-sim` → HTTP 404. 조직 `rhk103-iaas-lab`은 존재(id `373910632`, 공개 저장소 0, 생성 2026-12-26T14:25:30Z). 404는 "저장소 미생성" 또는 "Private이라 Pickle 연결에 미부여" 둘 다 가능. → HK가 GitHub에서 저장소 존재·Private·조직 소유 확인. 필요 시 저장소를 Pickle GitHub 연결에 읽기 허용(현재 0회 쓰기 원칙 유지). |
| DG3-GAP-02 | `REPOSITORY_NUMERIC_ID` | **TBD_PIN (미확정)** | `01-PROBE-WORKFLOW.yml`의 `github.repository_id == 'REPOSITORY_NUMERIC_ID'`에 남아 있음. 저장소 404로 조회 불가. 저장소 ID(숫자)를 HK가 확인해 치환. |
| DG3-GAP-03 | `HK_NUMERIC_ID` | **TBD_PIN (후보 있음, HK 확인 필요)** | `GET /user` → `rhk103`, id `348796223`(Pickle GitHub 연결 인증 계정). 이 값을 후보로 제공하되, 워크플로 게이트(`github.actor_id`)에 넣기 전 HK 계정 화면/API로 최종 확인 필요. |
| DG3-GAP-04 | 기본 브랜치가 `main`인지 | **TBD_PIN_ASSUMED (미확인)** | 워크플로 게이트 `github.ref == 'refs/heads/main'` 전제. 저장소 404로 `default_branch` 조회 불가. |
| DG3-GAP-05 | 기존 4파일 경로·SHA-256 핀 (DG3-P01) | **UNVERIFIED_REQUIRES_HK_CHECK** | 저장소 404로 기존 4파일·99,840B 상태 등 조회 불가. HK가 핀 제출하거나 읽기 권한 부여 후 재조회. |
| DG3-GAP-06 | 기존 워크플로 이벤트·예약 실행·승인 외 활성 워크플로 0·실행/대기 job 0 (DG3-P02·P03·P10) | **UNVERIFIED_REQUIRES_HK_CHECK** | `.../actions/workflows`, `.../actions/runs` → 404. Actions 활성화 시 다른 워크플로가 자동 실행될 위험 점검 불가. |
| DG3-GAP-07 | 최종 워크플로 커밋 SHA (`expected_sha` 입력값) | **미발급 (승인 후 확정)** | 승인 후 01 YAML을 `main`에 추가 커밋할 때 생성되는 SHA. **DG-1 게시 커밋(`12e5ea8…`)이나 부모 IAAS(`9fe125e…`)를 넣으면 안 됨**(Astra §9.2). 현재 커밋 0회. |
| DG3-GAP-08 | HK 단독 실행권·다른 쓰기 권한자/설치 App/다른 트리거 경로 제거 | **UNVERIFIED_REQUIRES_HK_CHECK** | 조직 membership/installations 조회 403/404. 워크플로 `workflow_dispatch` 제한만으로는 쓰기 권한 보유자의 수동 실행을 막지 못함(Astra §7). HK가 People·collaborators·Actions 활성 상태 확인. |

## B. 차단 — 비용·정책 (Actions 활성화·실행 전 필수)

| ID | 항목 | 현재 상태 | 근거 / 확인 방법 |
|---|---|---|---|
| DG3-GAP-09 | 과금 대상 조직 및 플랜 (승인된 Free) | **UNVERIFIED_REQUIRES_HK_CHECK** | 조직 존재는 확인. 플랜·과금 주체 API 조회 불가. 참고: `/orgs/.../actions/hosted-runners`(larger hosted runners) → 404 "not supported for this organization" — Free 조직과 모순되지 않는 소견일 뿐 플랜 증명 아님. |
| DG3-GAP-10 | 조직 Actions 정책 (선택 저장소 `iaas-sim` 한정) | **UNVERIFIED_REQUIRES_HK_CHECK** | `GET /orgs/rhk103-iaas-lab/actions/permissions` → 403 `Resource not accessible by integration`. `/permissions/repositories`, `/selected-actions`, `/workflow` 모두 403. |
| DG3-GAP-11 | standard hosted runner 유효 정책 | **UNVERIFIED_REQUIRES_HK_CHECK** | 위 조직 Actions 정책 403. 과거 hosted runner 정책 저장 오류 이력이 있으므로 화면 선택값만으로 인정 불가(Astra §5.2). 유효 상태 재조회 필요. |
| DG3-GAP-12 | 결제 주기 포함 사용량 잔여 ≥ 65 표준 Linux 분 상당 | **UNVERIFIED_REQUIRES_HK_CHECK** | `GET /orgs/.../settings/billing/actions` → 404. 공식 문서상 월 포함 컴퓨팅 사용량에서 차감(DG-3 10분 ≈ $0.06 상당 예시, 실제 청구액 아님). 잔여량 화면 확인 필요. |
| DG3-GAP-13 | 실제 유효한 초과 지출 차단 | **UNVERIFIED_REQUIRES_HK_CHECK** | API 조회 불가. 과거 `$0` 예산 미저장 이력 있음(Astra §6.2). 실제 강제 수단 확인 필요. |
| DG3-GAP-14 | self-hosted 또는 유료 runner 사용 경로 없음 (DG3-P06) | **UNVERIFIED_REQUIRES_HK_CHECK** | `GET /orgs/.../actions/runners` → 403; 저장소 runners 404. |
| DG3-GAP-15 | 기존 과금·유료 자원·동시 사용 없음 | **UNVERIFIED_REQUIRES_HK_CHECK** | billing API 404. 확인 필요. |

## C. 실행 전 확인 — 스크립트·환경·핀 (등록·실행 전)

| ID | 항목 | 현재 상태 | 근거 / 확인 방법 |
|---|---|---|---|
| DG3-GAP-16 | `mount --bind -o ro`가 ubuntu-24.04(util-linux)에서 단일 호출로 읽기 전용 bind를 만드는지 | **UNVERIFIED_REQUIRES_CHECK (실행 환경)** | 로컬 합성에서는 마운트 셸을 모형화해 시험함(실제 커널 아님). 일부 util-linux에서 `-o ro`가 bind에 즉시 반영되지 않으면 `mount_readonly_flag=false`·`write_errno=0`이 되어 스크립트가 **안전하게 `STOPPED`/`UNCONFIRMED`**(자동 성공 없음)로 끝나지만 L3 측정은 실패한다. 실행 전 문서 확인 또는 필요 시 `mount -o remount,ro,bind` 보완 여부를 HK/Astra가 판단해야 함(현 초안은 명령 변경 없이 보존). |
| DG3-GAP-17 | `/usr/bin/python3.12` 존재 (호스티드 이미지) | **UNVERIFIED_REQUIRES_CHECK (실행 환경)** | 스크립트 `os.path.isfile("/usr/bin/python3.12")` 검사. 로컬에는 `/usr/local/bin/python3.12`만 있음(환경 차이, 결함 아님). 없으면 `DG3_ABORT`/`SYSTEM_PYTHON_312_MISSING`으로 안전 중단(exit 78). |
| DG3-GAP-18 | `/workspace`가 사전에 존재할 경우 root 소유 전제 | **UNVERIFIED_REQUIRES_CHECK** | 승격 실행 코드가 기존 `/workspace`의 uid 0·권한 검사를 함(Astra §9.3). 호스티드 신규 VM은 보통 `/workspace` 부재 → root 생성·원복 경로. 부재 시나리오는 합성 시험 통과(샌드박스 uid 보완 적용). |
| DG3-GAP-19 | **PROBE-PATCH-01** (Astra v14.26 초안 대비 1개 문장 순서 변경) | **Astra 확인 필요** | 아래 "패치 상세" 참조. 원본 초안은 `NETWORK_NAMESPACE_UNCONFIRMED`로 `STOPPED`가 되면서도 `support_possibility`가 `SUPPORTED_MEASURED`로 남는 모순 결과를 만들 수 있음 → 합성 재현(증거: `probe_state=STOPPED`, `support_possibility=SUPPORTED_MEASURED`, semantic_errors 1건). 패치는 `require(good(net), ...)` 성공 **뒤에** `result["support_possibility"] = "SUPPORTED_MEASURED"`를 설정하도록 순서만 교체(2줄 이동). 그 외 초안 코드·YAML·문구·상수 변경 없음. |
| DG3-GAP-20 | BRIDGE-01 R8.1 정식 PRE-A 증거 스키마 필드 타입·허용 enum 최종 대조 | **실행 후·기록 전 필요** | Astra §12.3: 현 템플릿은 증거 대응용 구조이며 정식 레코드 생성 전 대조 필요. #2/#19 원시 관측·참조 레코드 분리(PRE-A #2 `ELR1-F07-G1-PR-02`, #19 `TR-GATE-01-PR-02`). |
| DG3-GAP-21 | 조직 Actions 로그 보존 기간 실제 값 | **UNVERIFIED_REQUIRES_HK_CHECK** | 일률 90일 단정 금지(Astra §16.3). 실행 로그 수집·보존 계획에 필요. |
| DG3-GAP-22 | 최종 파일 핀 (workflow_sha256 / probe_script_sha256 / result_schema_sha256 / workflow_commit_sha) | **현재 초안 핀 기록 완료 · 커밋 후 최종 핀 확정 필요** | 현재: `01-PROBE-WORKFLOW.yml` sha256 `ab719d6aeebe4a885478aa34590f9207253342a2750806246c8eb22553919965` / `02-PROBE-SCRIPT.py` sha256 `e98e63511bb7b499b8e009b5ad9b3809b1bf69fb591d5c56b26332a94058fe61` / 결과 스키마 sha256 `483d69407599552909842a063b4bc7d10871446ce7b088dc027f5abbe73ecfeb` / 원본 Astra v14.26 초안 스크립트 sha256 `2595442574d69989c5e3615577ac393d992aab9d79c101a261b32d2f3724b70a`. `workflow_commit_sha`는 커밋 전이므로 `null`. 핀 치환 시 `workflow_sha256`이 바뀌므로 최종 해시는 치환·커밋 후 재산출. |

---

## PROBE-PATCH-01 상세 (DG3-GAP-19)

원본(Astra v14.26, `reply-raw.txt` §8.2) 해당 구간:

```python
result["support_possibility"] = (
    "SUPPORTED_MEASURED"
)
require(good(net), "NETWORK_NAMESPACE_UNCONFIRMED")
```

패치본(`02-PROBE-SCRIPT.py`, `01-PROBE-WORKFLOW.yml` 내장 동일):

```python
require(good(net), "NETWORK_NAMESPACE_UNCONFIRMED")

result["support_possibility"] = (
    "SUPPORTED_MEASURED"
)
```

- 재현 증거 (원본 스크립트, 샌드박스 합성 시나리오 `net_rc=1`):
  - `rc=78`, `probe_state=STOPPED`, `abort_reason=NETWORK_NAMESPACE_UNCONFIRMED`
  - `support_possibility=SUPPORTED_MEASURED`, `network_namespace_creation=UNCONFIRMED`, `cleanup_status=COMPLETED`
  - 독립 의미 검사: `['non-measured state must not claim SUPPORTED_MEASURED']`
- 패치본 동일 시나리오: `probe_state=STOPPED`, `support_possibility=UNCONFIRMED`, schema/semantic 모두 통과(C10).
- 변경 라인 수: 문장 2개 위치 이동(로직·상수·명령 동일). 최종 파일 sha256은 `SHA256SUMS.txt`와 `03` JSON 참조.

---

## 로컬 검증에서 이미 해소된 것 (참고)

- YAML `yaml.safe_load` 파싱 성공, 단일 job/단일 step/`workflow_dispatch` 전용/`permissions: {}`/외부 Action·checkout·secret·네트워크 호출 0 확인.
- run 블록 `bash -n` 통과, Python `compile()` 통과, 내장 스크립트와 `02-PROBE-SCRIPT.py` 바이트 일치.
- 게이트 조건 19건(if 식 10건 + bash pre-test 9건) 기대대로 차단/통과.
- 샌드박스 합성 시험 14개 시나리오(C01~C14) 전부 기대대로: 정상 측정, 마운트 실패 시 자동 성공 없음, 쓰기 허용 시 STOPPED, umount 실패·정리 실패 STOPPED, `/workspace/c1` 충돌·심링크·위험 권한 STOPPED, immutable 해제 실패 STOPPED, netns 실패 시 SUPPORTED_MEASURED 오표기 없음, Docker/chattr 부재 기록, run_attempt=2 내부 차단.
- 결과 스키마(2020-12 부분집합) 검증기 자체 시험 + 합성 결과 15개 음성 대조(모순 JSON·필수 필드 누락·추가 필드·PRE-A 승격·청구값 non-null·위험 수용·누락 결과 등) 전부 거부.
- 읽기 전용 GitHub 확인: 계정 `rhk103`(id `348796223`), 조직 `rhk103-iaas-lab`(id `373910632`) 존재 확인, `iaas-sim` 404(저장소 미확인), 정책·과금·runner 엔드포인트 403/404 → 위 GAP으로 분류.
- GitHub 쓰기·커밋·푸시·워크플로 등록·`workflow_dispatch`·`rhk103/DART-` 게시 **0회**. `d03_mixed=false`. `/workspace/dart`·운영 DB 무접촉.

전체 시험 로그: `04-SYNTHETIC-SAFETY-TEST-LOG.txt` (74 checks, 전부 PASS, `RESULT=ALL_PASS`).
