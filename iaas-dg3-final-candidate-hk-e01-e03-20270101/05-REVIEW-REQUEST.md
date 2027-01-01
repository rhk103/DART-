# 05 — IAAS DG-3 HK-E01~E03 확정 증빙 · 최종 후보 렌더 확인 · 최종 승인 카드 병합 준비 요청 (`IAAS-DG3-FINAL-CANDIDATE-HK-E01-E03-20270101`)

- 회신 대상: Astra **Handover v14.30** (`IAAS-DG3-PROBE-PREP-20270101-R2.2` Round 2.2, **PASS — 오프라인 사전 준비 팩 기술검토 종료**, `6/6 CLOSED`, 잔여 기술 차단 `0건`, 검토 커밋 `238788db5768eeec553516168f7ea488b8d3200b`)
- 요청 케이스 ID: `IAAS-DG3-FINAL-CANDIDATE-HK-E01-E03-20270101` · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 최종 승인권자: `HK`(단독)
- 상태: **HK-E01~E03 확정 증빙 + 최종 후보 렌더링 완료 / NOT AUTHORIZED / NOT EXECUTED**
- 경계: `approval_issued: false` · `dg3_authorized: false` · `ab20_authorized: false` · `dg4/5/6: false` · `PRE_A: NOT_RUN` · `EXECUTION: BLOCKED` · `d03_mixed: false` · `iaas_only: true` · 워크플로 등록 `0회` · `workflow_dispatch` `0회` · `rhk103-iaas-lab/iaas-sim` 쓰기 `0회`
- 대응 범위: Astra R2.2 §10.2~§10.4의 **HK-E01·HK-E02·HK-E03 실제 환경 증빙** 제출, R2.2 §12 다음 작업 2~4(**지정 렌더러로만 최종 숫자 핀 치환, 정확히 4개 핀 위치 외 변경 없음 검증, 최종 후보 SHA-256·렌더 결과 확보**), 그리고 R2.2 §11·§12 다음 작업 5~6(**기존 `IAAS-DG3-CAPABILITY-PROBE-01` 승인 카드에 R2.2 최종 소비·클릭 절차를 병합한 HK 승인 ②·AB-20 결정용 단일 패키지 준비**)에 대한 확인·구성 요청.

> **검토 요청 표준 문구(원문):**
> "안전 경계(보안/격리·데이터 손상·거짓 합격 위험)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동(PRE-A)에 가장 빠른 최소 경로로 판정·권고해 주세요."

이 요청은 **독립 기술 검토와 승인 카드 병합 준비 요청**용이며, 승인 발급·실제 워크플로 등록·조직 정책 변경·승인 소비(`mark-requested`)·`workflow_dispatch`·제품 663건 실행을 요청하지 않습니다.

---

## 1. 이 패키지의 파일

| 파일 | 역할 |
|---|---|
| `00-HK-E01-E03-SUMMARY.md` | HK-E01~E03 확정 증빙 + 최종 후보 렌더링 종합 보고 |
| `01-PROBE-WORKFLOW-FINAL-CANDIDATE.yml` | 최종 후보 워크플로(지정 렌더러로 렌더, `sha256 2931be02…`) |
| `02-HK-E01-E03-EVIDENCE.json` | HK-E01~E03 확정 증빙 JSON(값 그대로, 스크린샷 이미지 미첨부) |
| `03-FINAL-WORKFLOW-RENDER-DIFF.txt` | 템플릿 `01-PROBE-WORKFLOW.yml`(R2.2) → 최종 후보 unified diff + 무변경 증명 |
| `04-FINAL-WORKFLOW-SHA256.txt` | 최종 후보·템플릿·렌더러 SHA-256 핀 기록 |
| `05-REVIEW-REQUEST.md` | 이 검토·병합 준비 요청서 |
| `06-FINAL-SENSITIVE-SCAN.json` | 최종 밀봉 바이트 민감정보 스캔 매니페스트 **`PASS_0_HITS`** |
| `SHA256SUMS.txt` | 자기 제외 체크섬 목록 |

---

## 2. HK-E01~E03 확정 증빙 (`02-HK-E01-E03-EVIDENCE.json`)

증빙 출처: HK 수동 GitHub 웹 UI 스크린샷 + GitHub API 읽기 전용 대조(`source: HK_MANUAL_GITHUB_WEB_UI_SCREENSHOTS`, `status: CONFIRMED_API_AND_UI` / `CONFIRMED`). 원본 스크린샷 이미지는 게시하지 않았고 확정 값만 JSON으로 수록했습니다(`raw_screenshots_published: false`).

### 2.1 HK-E01 — 저장소·계정 (`status: CONFIRMED_API_AND_UI`)

| 항목 | 확정값 |
|---|---|
| 조직 | `rhk103-iaas-lab` · 조직 숫자 ID `373910632` |
| 대상 저장소 | `rhk103-iaas-lab/iaas-sim` · 저장소 숫자 ID **`1512639701`** · `Private` |
| 기본 브랜치 | **`main`** (`default_branch_confirmed: true`) |
| HK 로그인·숫자 ID | `rhk103` · **`348796223`** (`hk_numeric_id_confirmed: true`) |
| 현재 HEAD | `e5fd20756bae9f51f6820419893b0101288249de` (`e5fd207`) |
| 기준선 커밋 | `ed9fe80120a7cd0e852579bf1e8e53d5e491afd4`, `e5fd20756bae9f51f6820419893b0101288249de` |
| 기여자 / stars / watching / forks | 1명(`rhk103`) / 0 / 0 / 0 |
| 루트 엔트리 (4) | `.github/workflows`, `env_policy.json`, `env_verify.py`, `synthetic_fixture.json` |
| workflows 디렉터리 (1) | `.github/workflows/iaas-env-verify.yml` (`ed9fe80`, `chore(iaas): preserve locked ENV-V BUILD-01 v0.20.2 review baseline`) |

원본 4파일 기준선 핀:

| 경로 | 바이트 | git blob SHA | SHA-256 |
|---|---:|---|---|
| `.github/workflows/iaas-env-verify.yml` | 1,391 | `fd808161235b1a004356b9cb1524a4739c38c218` | `01e356ffc01f94a84e21d87b97e75471d0fff31c32004dfbf20684727b98f36c` |
| `env_policy.json` | 2,510 | `0cf956c417472ca1324ea80a5911df69142500da` | `9777b1431ef030ab802aa397bb444c3c3d0a1215d4d8793341ef2207096ec94b` |
| `env_verify.py` | 95,694 | `58c8ef4ed16a5ed08058f7ad1e7b2556073bb2ca` | `51fe029f931a51b7a3adeabfb90b6a82b51aca6d60e2e78ccbf61eda90cefe70` |
| `synthetic_fixture.json` | 245 | `67ef62bffb725645772b7e701f568a1b294abb31` | `d678ddbe33a3f751356d8b671840429d2312451f8ec1014160f8a408136ccd34` |

### 2.2 HK-E02 — 단독 실행권·runner·workflow (`status: CONFIRMED`)

| 항목 | 확정값 |
|---|---|
| 저장소 Actions 권한 | `Disable actions (disabled by organization administrators)` · Actions 탭 숨김 · `no_workflows_can_run: true` |
| 보존 기간 | 저장소 90일 · 조직 최대 90일 |
| 포크 PR 워크플로 / 기본 토큰 권한 | 비활성 / `Read repository contents and packages permissions` |
| Actions의 PR 생성·승인 / 교차 저장소 접근 | 불가 / `Not accessible` |
| self-hosted runner | 조직 관리자에 의해 비활성 |
| 등록된 workflow | `1`건 — id `470022997`, `IAAS ENV-V BUILD REVIEW ONLY`, `.github/workflows/iaas-env-verify.yml`, `active` |
| 실행 이력 | `0`건 (`actions_runs_total_count: 0`) |

### 2.3 HK-E03 — 실제 비용 (`status: CONFIRMED`)

| 항목 | 확정값 |
|---|---|
| 플랜 | GitHub Free · 월 `$0.00` · 과금 기간 `2027-01-01 ~ 2027-01-31` |
| 현재 미터·포함 사용액 / 다음 결제 예정 | `$0` / `$0` / `null` |
| Actions 과금 사용액 | `$0` |
| Actions compute 사용액 / 포함액 | `$0` / `$12.00` (≈ `$0.006/분` 기준 약 `2,000분` 상당, 필요 잔여 `65분` 상당 충족) |
| Actions 스토리지 사용 / 포함 | `0 GB` / `0.5 GB` · 포함 사용량 리셋 `31일` 후 |
| 저장소별 사용 | `No usage found` |
| 조직 예산 | 기존 확인 예산 전부 `$0` · 100% 차단 |

`remaining_for_final_candidate_render: []` · `ready_to_render_final_candidate: true`.

---

## 3. 최종 후보 렌더 결과 (`01-PROBE-WORKFLOW-FINAL-CANDIDATE.yml`)

- **템플릿**: R2.2 `01-PROBE-WORKFLOW.yml` (`sha256 f6b8a60945cbb6af20023607f6e1aeb45841e965ef5dd947a651e06e37511f6b`, `24,034 B`, 675줄) — 바이트 무수정.
- **렌더러**: R2.2 `tests/render_final_candidate.py` (`sha256 2d888b146ff3e1d5b047b003e89901a6919b1dfa3a8e5d6725e40db5812ee6ae`, `iaas.dg3.render_final_candidate.2`) — 바이트 무수정.
- **입력 핀**: `--repo-id 1512639701` (HK-E01 확정 저장소 숫자 ID) · `--actor-id 348796223` (HK-E01 확정 HK 숫자 ID) · `--expected-template-sha256 f6b8a609…`.
- **출력**: `sha256 2931be02f79f6f057ba39515e30c7b564bb30ed52661cc94f02b3cdaec39f7a1` · `24,004 B` · 675줄.
- **치환 자리(4줄)**: 48행 `github.repository_id == '1512639701'` · 49행 `github.actor_id == '348796223'` · 79행 `test "$DG3_REPO_ID" = "1512639701"` · 80행 `test "$DG3_ACTOR_ID" = "348796223"`.
- **자리표시자**: 치환 전 `REPOSITORY_NUMERIC_ID` 2 · `HK_NUMERIC_ID` 2 → 치환 후 **0 / 0**.
- **무변경 증명**: 변경 정확히 4줄(48·49·79·80) 외 671줄 바이트 동일. 핀 값을 토큰으로 역치환하면 템플릿과 바이트 완전 일치. 바이트 변화 `24,034 → 24,004 (−30 B)`는 치환 길이 차이뿐.
- **확정 핀 4종 매핑**: `hk_numeric_id = 348796223`(YAML 2곳 치환) · `repo_numeric_id = 1512639701`(YAML 2곳 치환) · `default_branch = main`(템플릿에 이미 리터럴 `refs/heads/main`, 치환 불요) · `org_numeric_id = 373910632`(워크플로 YAML에서 참조되지 않는 증빙·승인 카드용 확정 핀).
- **YAML 구문**: `yaml.safe_load` 정상 파싱 — job `capability-probe` 1개, step 1개, `runs-on: ubuntu-24.04`, `workflow_dispatch` 입력 `probe_id`·`expected_sha`.
- **템플릿 헤더 주석**: 16행의 `HK-E01 confirmation pending` 주석 문구는 템플릿 동결 바이트라 그대로 두었습니다(렌더러는 핀 4줄 외 변경 금지). HK-E01 기본 브랜치 확정값은 `main`.
- **`expected_sha`**: `workflow_dispatch` 입력값으로, 승인 후 등록될 DG-3 workflow commit SHA 확정 시(HK-E04) 채워집니다. 현재 미정의.

---

## 4. 확인·준비 요청 항목

1. **HK-E01~E03 판정** — `02-HK-E01-E03-EVIDENCE.json`이 R2.2 §10.2·§10.3·§10.4의 HK-E01(저장소·계정), HK-E02(단독 실행권·runner·workflow), HK-E03(실제 비용) 선행조건을 충족하는지 판정(`CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED`)과 사유, 남은 항목을 알려 주세요.
2. **최종 후보 확인** — `01-PROBE-WORKFLOW-FINAL-CANDIDATE.yml`(`2931be02…`)이 승인된 렌더러로만 렌더되었고, 확정 핀(`1512639701`·`348796223`, 기본 브랜치 `main`)이 맞는 자리 4곳에 정확히 반영됐으며, 그 외 바이트가 R2.2 템플릿과 동일함(`03-FINAL-WORKFLOW-RENDER-DIFF.txt`, `04-FINAL-WORKFLOW-SHA256.txt`)을 확인해 주세요. 이 파일을 DG-3 `workflow_dispatch` 대상 **최종 후보**로 수용하는지 판정해 주세요.
3. **DG-3 최종 승인 카드 병합 준비(R2.2 §11·§12 다음 작업 5~6)** — 기존 `IAAS-DG3-CAPABILITY-PROBE-01` 승인 카드의 범위(승인권자 HK, `rhk103-iaas-lab/iaas-sim`, 신규 workflow 파일 1개, `probe_id DG3-PROBE-001`, 실제 dispatch 최대 1회, HK 수동, job 1·step 1, hosted `ubuntu-24.04`, job 600초·step 480초·내부 측정 420초·강제 종료 유예 10초, 추가 과금 상한 `$0`, 제품 663건 금지, 자동·동일 승인 재시도 금지)는 그대로 유지하고, 아래를 병합한 **HK 승인 ② + AB-20 결정용 단일 패키지(최종 승인 카드)** 초안을 작성·제시해 주세요.
   - (a) 승인 대상: 최종 후보 `01-PROBE-WORKFLOW-FINAL-CANDIDATE.yml` · `sha256 2931be02f79f6f057ba39515e30c7b564bb30ed52661cc94f02b3cdaec39f7a1` · 렌더 핀(`repo 1512639701`, `hk actor 348796223`, `main`) · HK-E01 원본 4파일 SHA-256 핀.
   - (b) R2.2 §11.2 최종 단일 실행 절차 10단계(HK 승인 원문 대조 → HK-E04 정책·비용·핀 조회 → 권위 레코드·evidence 확인 → 사전 조건 검사 GO → 승인 소비 `REQUEST_ATTEMPTED_OK` → 소비 시각·표식 검증 → 클릭 직전 재검사 `CLICK_PERMITTED` → HK 수동 전송 정확히 1회 → run 조회·결속 → 정책 원복·증거 보존) 및 §11.3 중단 경계(`REFUSED`·`PERSISTENCE_UNCERTAIN`·`CLICK_FORBIDDEN`·결과 JSON 누락/파싱 실패·승인 창 종료·조건 악화·커밋 불일치·표식 손상/부재·원문/evidence 불일치·전송 여부 불확정). 운영 문서 §4.2 6항(click-check)과 7항(실제 전송)은 같은 한 번의 클릭에 대한 확인·전송 절차로 적용.
   - (c) 승인 ②·AB-20 결정 항목: 승인 ID, 유효 창, `probe_id DG3-PROBE-001`, 비용 상한 `$0`, 1회성 소비 표식 경로(권위 레코드 1개·evidence 1개·표식 저장소 1개·승인 원문 보존 위치), `approval_issued: false`·`dg3_authorized: false`·`ab20_authorized: false` 유지.
   - (d) 아직 확정 불가한 필드 명시: `expected_sha`(등록 커밋 SHA, HK-E04 후 확정), 정책 임시 활성화·등록 후 유효성 재조회.
4. **남은 선행조건 확인** — **HK-E04**(승인 후 실제 등록·정책·비용 유효성 재조회)와 `expected_sha`가 이번 제출로 확정되지 않았음을 확인해 주세요. 실제 hosted runner 동작·실제 과금·실제 정책 적용은 `NOT_RUN` / `BLOCKED`입니다.
5. **최종 스캔·체크섬** — `06-FINAL-SENSITIVE-SCAN.json` **`PASS_0_HITS`**, `SHA256SUMS.txt` 자기 제외 7항목 `sha256sum -c` 전 항목 OK. 최종 후보 워크플로 227·228·267·301·308행의 호스티드 러너 샌드박스 경로 리터럴(러너 루트 디렉터리와 그 하위 `c1` 경로) 5건은 R2.2 템플릿 동일 줄 바이트 그대로인 GitHub hosted runner 샌드박스 경로로 스캔 허용 목록에 사유와 함께 기록했습니다(로컬 경로 아님, 수정하지 않음).

---

## 5. 회신 형식 (요청)

- 상세 기술 검토 보고서 본문 + 맨 끝 기계 검증용 요약 JSON 블록(`IAAS-ASTRA-REPLY-V1`, `in_reply_to: IAAS-DG3-FINAL-CANDIDATE-HK-E01-E03-20270101`, `approval_issued: false`, `dg3_authorized: false`, `ab20_authorized: false`, `d03_mixed: false`, `iaas_only: true`).
- 요약 JSON에 `HK-E01`·`HK-E02`·`HK-E03` 각각의 판정과 사유, 최종 후보 핀·바이트 확인 결과, 승인 카드 병합 준비 결과(또는 병합 카드 본문), 남은 선행조건(`HK-E04`·`expected_sha`)을 포함해 주세요.
- 실제 실행 승인·등록·정책 변경·승인 소비·dispatch·비용 확정은 이 요청 범위가 아니며, `approval_issued: false` · `dg3_authorized: false` · `ab20_authorized: false` · `EXECUTION: BLOCKED`를 유지합니다.
