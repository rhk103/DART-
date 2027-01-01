# 03 — `HK-E02` 델타 증빙 (`IAAS-CORE-FIELD-PILOT-01-PREP-20270101`)

- **일시**: 2027-01-01 16:57 KST (API 조회 16:53 KST) · **성격**: 읽기 전용 `gh api` 재확인 델타(쓰기 0회 · 신규 실행 0회 · `workflow_dispatch` 0회)
- **대상**: `rhk103-iaas-lab/iaas-sim` (조직 숫자 ID `373910632`, 저장소 숫자 ID `1512639701`, Private, 기본 브랜치 `main`)
- **기준선 대조**: `downloads/iaas-hk-e01-e03-evidence-20270101.json` (`4,155 B` · sha256 `287b088c42c1218b53d0b89b3869bc3db209e5603926a4d3422826f309365b5f` · 기록 시각 2027-01-01 16:04 KST)
- **판정 상태**: `HK_E01 = CLOSED` · `HK_E03 = CLOSED_BASELINE` · **`HK_E02 = DELTA_SUBMITTED_FOR_CLOSURE`**

---

## 1. 변경 0 확인 (기준선과 동일)

| 항목 | 값 | 기준선 대조 |
|---|---|---|
| `main` HEAD | `e5fd20756bae9f51f6820419893b0101288249de` (`e5fd207`, 2026-12-27T07:24:57Z) | 동일 |
| 루트 엔트리 4개 | `.github`(`31700496…`), `env_policy.json`(`0cf956c4…`, 2,510 B), `env_verify.py`(`58c8ef4e…`, 95,694 B), `synthetic_fixture.json`(`67ef62bf…`, 245 B) | blob SHA 전부 동일 |
| 워크플로 파일 | `.github/workflows/iaas-env-verify.yml` · `1,391 B` · blob `fd808161235b1a004356b9cb1524a4739c38c218` | 동일 |
| 워크플로 파일 SHA-256 | `01e356ffc01f94a84e21d87b97e75471d0fff31c32004dfbf20684727b98f36c` | **동일** |
| collaborators | `rhk103`(숫자 ID `348796223`, `admin`) **1명 단독**, 타 계정·봇 **0** | 동일 |
| Actions 워크플로 목록 | `total_count = 1` — id `470022997` `IAAS ENV-V BUILD REVIEW ONLY`, `.github/workflows/iaas-env-verify.yml`, `active` | 동일 |
| Actions 실행 이력 | `total_count = 0` | 동일 |

---

## 2. 잔여 항목별 델타 증빙

### (a) 워크플로 내용 기반 경계 — `.github/workflows/iaas-env-verify.yml`

| 항목 | 확인값 |
|---|---|
| 트리거 | **`on: workflow_dispatch: {}` 전용** (push/pull_request/schedule/기타 0) |
| 최상위 `permissions` | **`{}`** (권한 부여 0) |
| job `environment-check` | `if: ${{ false }}` · `permissions: {}` · `runs-on: ubuntu-24.04` · `timeout-minutes: 10` · step 1개 "Reject unapproved execution" · **`exit 1`** |
| job `evidence-check` | `needs: [environment-check]` · `if: ${{ false }}` · `permissions: {}` · `runs-on: ubuntu-24.04` · `timeout-minutes: 10` · step 1개 "Reject unapproved execution" · **`exit 1`** |
| 건수 | `if: ${{ false }}` **2** · `exit 1` **2** · job **2** · `uses` step **0** · `secrets.` 참조 **0** |
| 헤더 주석 선언 | review-only · 저장소 적용/ Actions 활성화/런타임 실행/외부 연동 **NOT AUTHORIZED** · checkout 없음 · 외부 action 없음 · secret 참조 없음 · 증거 게시 없음 · 비활성 job 은 검증 증거 아님 · 워크플로 성공 결론은 감사 PASS 아님 |
| `concurrency` | `group: iaas-env-v-review-only`, `cancel-in-progress: false` |

→ `workflow_dispatch` 로 누가 수동 실행하더라도 두 job 모두 `if: ${{ false }}` 로 건너뛰어지고, 실행된다 해도 `exit 1` 로 거부되도록 이중 고정되어 있습니다. 파일 SHA-256 이 기준선 핀과 바이트 동일함도 확인했습니다.

### (b) 단독 권한 — collaborators

`GET /repos/rhk103-iaas-lab/iaas-sim/collaborators` → HTTP **200**

| login | numeric_id | role_name |
|---|---|---:|
| `rhk103` | `348796223` | `admin` |

- 협업자 **총 1명, admin 단독**. 타 계정·봇·조직 서비스 계정 없음. 숫자 ID `348796223` 은 기준선의 HK 확정 숫자 ID 와 일치합니다.

### (c) Actions 권한·runner 경계 — API 접근 범위

| 엔드포인트 | HTTP | 기록값 |
|---|---:|---|
| `GET /repos/…/actions/permissions` | **403** | `UNVERIFIED_403` (`Resource not accessible by integration`) |
| `GET /repos/…/actions/permissions/workflow` | **403** | `UNVERIFIED_403` |
| `GET /repos/…/actions/permissions/access` | **403** | `UNVERIFIED_403` |
| `GET /repos/…/actions/permissions/selected-actions` | **403** | `UNVERIFIED_403` |
| `GET /repos/…/actions/runners` | **403** | `UNVERIFIED_403` |
| `GET /repos/…/branches/main/protection` | **403** | `UNVERIFIED_403` |
| `GET /repos/…/actions/workflows` | 200 | `total_count = 1` |
| `GET /repos/…/actions/workflows/470022997` | 200 | id `470022997`, `active` |
| `GET /repos/…/actions/runs` | 200 | `total_count = 0` |

- 위 403 들은 **있는 그대로 `UNVERIFIED_403`** 으로 기록합니다(변경 여부 자체는 이 연결로 재확인 불가).
- 기준선(2027-01-01 16:04 KST HK 수동 웹 UI 스크린샷 + API 대조)의 확정값은 그대로 유지합니다: 저장소 Actions `Disable actions (disabled by organization administrators)` · Actions 탭 숨김 · `no_workflows_can_run: true` · self-hosted runner 조직 관리자 비활성 · fork PR 워크플로 비활성 · 기본 토큰 권한 `Read repository contents and packages permissions` · PR 생성/승인 불가 · 교차 저장소 접근 불가.
- API 응답의 `permissions` 필드가 이 연결에 `admin: true` 로 보고되나, 이는 **연결 통합의 저장소 접근 수준**이며 저장소 Actions 활성화 여부와는 별개 필드입니다.

---

## 3. 기준선 대조 및 판정 상태

| 항목 | 상태 | 근거 |
|---|---|---|
| `HK-E01` 저장소·계정 | **`CLOSED`** | 기준선 `CONFIRMED_API_AND_UI` 유지, 이번 재조회에서 HEAD·루트 4파일 blob·기본 브랜치 동일 |
| `HK-E03` 포함 사용량·비용 | **`CLOSED_BASELINE`** | 기준선 확정값 유지(이번 재조회 범위 외, 변경 주장 없음) |
| `HK-E02` workflow·runner·권한 | **`DELTA_SUBMITTED_FOR_CLOSURE`** | 잔여 3항목 중 (a) 워크플로 경계·(b) 단독 권한은 API 원문으로 확정, (c) Actions/runner 권한은 `UNVERIFIED_403`(기준선 UI 확정값 유지) |

- `approval_issued = false` · `dg3_authorized = false` · `field_pilot_authorized = false` · `d03_mixed = false` · `iaas_only = true`
- 조회는 전부 **GET(읽기 전용)** 이며 저장소·조직·워크플로·정책 변경은 **0회**입니다.
