# 00 — IAAS DG-3 HK-E01~E03 확정 증빙 + 최종 후보 렌더링 종합 보고 (`IAAS-DG3-FINAL-CANDIDATE-HK-E01-E03-20270101`)

| 항목 | 내용 |
|---|---|
| 케이스 | `IAAS-DG3-FINAL-CANDIDATE-HK-E01-E03-20270101` |
| 회신 대상 | Astra **Handover v14.30** (`IAAS-DG3-PROBE-PREP-20270101-R2.2` Round 2.2, **PASS — 오프라인 사전 준비 팩 기술검토 종료**, `6/6 CLOSED`, 잔여 기술 차단 `0건`, 검토 커밋 `238788db5768eeec553516168f7ea488b8d3200b`) |
| 선행 기준선 | `IAAS DG-3 PREP R2.2` 봉인 패키지(`01-PROBE-WORKFLOW.yml` `f6b8a609…`, `tests/render_final_candidate.py` `2d888b14…`, 바이트 무수정) |
| 상태 | **HK-E01~E03 증빙 확정 + 최종 후보 렌더링 완료 / NOT AUTHORIZED / NOT EXECUTED** |
| 외부 동작 | `rhk103-iaas-lab/iaas-sim` 쓰기 **0회** · 워크플로 등록 **0회** · `workflow_dispatch` **0회** · `rhk103/dart` 쓰기 **0회** · 기존 R2.2 폴더 수정 **0회** |
| 경계 | `approval_issued: false` · `dg3_authorized: false` · `ab20_authorized: false` · `dg4/5/6: false` · `PRE_A: NOT_RUN` · `EXECUTION: BLOCKED` · `d03_mixed: false` · `iaas_only: true` |

---

## 1. 결론 요약

1. **HK-E01 ~ HK-E03이 100% 확정**됐습니다. HK가 GitHub 화면에서 직접 확인한 UI 증빙과 GitHub API 읽기 전용 조회를 대조해 `02-HK-E01-E03-EVIDENCE.json`으로 기록했습니다(원본 스크린샷 이미지는 게시하지 않고, 확정된 값만 JSON 그대로 수록 — `raw_screenshots_published: false`).
   - 숫자 핀 4종: `hk_numeric_id = 348796223`, `org_numeric_id = 373910632`, `repo_numeric_id = 1512639701`, `default_branch = main`.
   - 원본 4개 파일의 목록·바이트·git blob SHA·SHA-256 핀 확보, 실행 이력 **0건**, 비용 **$0 / $12.00 included**, 정책상 Actions 비활성(조직 관리자 차단)·수동 실행 1회 전제 유지.
   - `remaining_for_final_candidate_render: []`, `ready_to_render_final_candidate: true`.
2. **최종 후보 렌더링 완료**: R2.2의 승인된 렌더러 `tests/render_final_candidate.py`(`iaas.dg3.render_final_candidate.2`)로 템플릿 `01-PROBE-WORKFLOW.yml`(R2.2, `f6b8a609…`)에서 `01-PROBE-WORKFLOW-FINAL-CANDIDATE.yml`을 생성했습니다.
   - 렌더 결과 **`sha256 2931be02f79f6f057ba39515e30c7b564bb30ed52661cc94f02b3cdaec39f7a1`** · `24,004 B` · `675줄`.
   - 템플릿 대비 변경은 **정확히 4줄(48·49·79·80행, 핀 자리 4곳)** 뿐이며, 나머지 바이트는 무변경(역치환 시 템플릿과 바이트 일치)입니다. 자리표시자 잔여 `0`.
3. **실제 등록·실행은 하지 않았습니다.** `expected_sha`(등록될 DG-3 workflow commit SHA)·HK-E04(등록 후 정책·비용 유효성 재조회)·HK 승인 ② + AB-20 유효 창은 아직 미발급이며, `EXECUTION: BLOCKED`를 유지합니다.
4. Astra에는 **HK-E01~E03 증빙 판정 + 최종 후보 핀·바이트 확인 + 기존 `IAAS-DG3-CAPABILITY-PROBE-01` 승인 카드에 R2.2 최종 단일 실행 절차를 병합한 HK 승인 ②·AB-20 결정용 단일 패키지 준비**를 요청합니다(`05-REVIEW-REQUEST.md`).

---

## 2. HK-E01 — 저장소 및 계정 (확정)

`02-HK-E01-E03-EVIDENCE.json → hk_e01` · 상태 **`CONFIRMED_API_AND_UI`** (HK 수동 GitHub 웹 UI 스크린샷 + API 읽기 전용 대조)

| 항목 | 확정값 | 확인 |
|---|---|---|
| 조직 | `rhk103-iaas-lab` | 기존 기준선과 일치 |
| 조직 숫자 ID | `373910632` | 기존 관측 유지 |
| 대상 저장소 | `rhk103-iaas-lab/iaas-sim` | 소유 관계·실재 확인 |
| 저장소 숫자 ID | `1512639701` | `repository_numeric_id_confirmed: true` |
| 공개 범위 | `Private` | — |
| 기본 브랜치 | `main` | `default_branch_confirmed: true` |
| HK 로그인 | `rhk103` | — |
| HK 숫자 ID | `348796223` (후보 → **확정**) | `hk_numeric_id_confirmed: true` |
| 현재 HEAD | `e5fd20756bae9f51f6820419893b0101288249de` (`e5fd207`) | — |
| 기준선 커밋 | `ed9fe80120a7cd0e852579bf1e8e53d5e491afd4`, `e5fd20756bae9f51f6820419893b0101288249de` | — |
| 기여자 | 1명 (`rhk103`) | — |
| stars / watching / forks | `0` / `0` / `0` | — |
| 루트 엔트리 (4개) | `.github/workflows`, `env_policy.json`, `env_verify.py`, `synthetic_fixture.json` | — |
| workflows 디렉터리 (1개) | `.github/workflows/iaas-env-verify.yml` (`ed9fe80`, `chore(iaas): preserve locked ENV-V BUILD-01 v0.20.2 review baseline`) | — |

**원본 4파일 기준선 핀 (`baseline_file_pins`)**

| 경로 | 바이트 | git blob SHA | SHA-256 |
|---|---:|---|---|
| `.github/workflows/iaas-env-verify.yml` | 1,391 | `fd808161235b1a004356b9cb1524a4739c38c218` | `01e356ffc01f94a84e21d87b97e75471d0fff31c32004dfbf20684727b98f36c` |
| `env_policy.json` | 2,510 | `0cf956c417472ca1324ea80a5911df69142500da` | `9777b1431ef030ab802aa397bb444c3c3d0a1215d4d8793341ef2207096ec94b` |
| `env_verify.py` | 95,694 | `58c8ef4ed16a5ed08058f7ad1e7b2556073bb2ca` | `51fe029f931a51b7a3adeabfb90b6a82b51aca6d60e2e78ccbf61eda90cefe70` |
| `synthetic_fixture.json` | 245 | `67ef62bffb725645772b7e701f568a1b294abb31` | `d678ddbe33a3f751356d8b671840429d2312451f8ec1014160f8a408136ccd34` |

---

## 3. HK-E02 — 단독 실행권·runner·workflow (확정)

`02-HK-E01-E03-EVIDENCE.json → hk_e02` · 상태 **`CONFIRMED`**

| 항목 | 확정값 |
|---|---|
| 저장소 Actions 권한 | `Disable actions (disabled by organization administrators)` |
| Actions 탭 | 숨김 (`actions_tab_hidden: true`) |
| 워크플로 실행 가능 여부 | 실행 불가 (`no_workflows_can_run: true`) |
| 보존 기간 | 저장소 90일 · 조직 최대 90일 |
| 포크 PR 워크플로 | 비활성 (`fork_pr_workflows_enabled: false`) |
| 기본 토큰 권한 | `Read repository contents and packages permissions` |
| Actions의 PR 생성/승인 | 불가 (`actions_can_create_or_approve_pr: false`) |
| 교차 저장소 접근 | `Not accessible` |
| self-hosted runner | 조직 관리자에 의해 비활성 (`Disabled by organization admin`) |
| 등록된 workflow 수 | `1` — id `470022997`, name `IAAS ENV-V BUILD REVIEW ONLY`, path `.github/workflows/iaas-env-verify.yml`, state `active` |
| 실행 이력 (runs) | `0` |

---

## 4. HK-E03 — 실제 비용 (확정)

`02-HK-E01-E03-EVIDENCE.json → hk_e03` · 상태 **`CONFIRMED`**

| 항목 | 확정값 |
|---|---|
| 플랜 | GitHub Free · 월 `$0.00` |
| 과금 기간 | `2027-01-01 ~ 2027-01-31` |
| 현재 미터 사용액 / 포함 사용액 | `$0` / `$0` |
| 다음 결제 예정 | `null` (없음) |
| Actions 과금 사용액 | `$0` |
| Actions compute 사용액 / 포함액 | `$0` / `$12.00` |
| 포함 사용량 환산(분) | `$0.006/분` 기준 약 `2,000분` 상당 |
| 필요 잔여량 기준 | `65분` 상당 이상 (충족) |
| Actions 스토리지 사용 / 포함 | `0 GB` / `0.5 GB` |
| 포함 사용량 리셋 | `31일` 후 |
| 저장소별 사용 | `No usage found` |
| 조직 예산 | 기존 확인된 조직 예산 전부 `$0` · 100% 차단 (`prior_confirmed_org_budgets_all_0_usd_100pct_blocked: true`) |

---

## 5. 최종 후보 워크플로 렌더링 (`01-PROBE-WORKFLOW-FINAL-CANDIDATE.yml`)

| 항목 | 값 |
|---|---|
| 템플릿 | `01-PROBE-WORKFLOW.yml` (IAAS DG-3 PREP R2.2, 커밋 `238788db…`) · `f6b8a60945cbb6af20023607f6e1aeb45841e965ef5dd947a651e06e37511f6b` · `24,034 B` |
| 렌더러 | `tests/render_final_candidate.py` (R2.2 바이트 동일, `2d888b146ff3e1d5b047b003e89901a6919b1dfa3a8e5d6725e40db5812ee6ae`, `iaas.dg3.render_final_candidate.2`) |
| 렌더 입력 | `--repo-id 1512639701` · `--actor-id 348796223` · `--expected-template-sha256 f6b8a609…` |
| 출력 | `01-PROBE-WORKFLOW-FINAL-CANDIDATE.yml` · **`24,004 B`** · **675줄** · **`sha256 2931be02f79f6f057ba39515e30c7b564bb30ed52661cc94f02b3cdaec39f7a1`** |
| 확정 핀 4종 | `hk_numeric_id = 348796223` · `org_numeric_id = 373910632` · `repo_numeric_id = 1512639701` · `default_branch = main` |
| 치환 자리 | **4곳 = 4줄**: 48행 `github.repository_id == '1512639701'` · 49행 `github.actor_id == '348796223'` · 79행 `test "$DG3_REPO_ID" = "1512639701"` · 80행 `test "$DG3_ACTOR_ID" = "348796223"` |
| 자리표시자 | 치환 전 `REPOSITORY_NUMERIC_ID` 2 · `HK_NUMERIC_ID` 2 → 치환 후 **0 / 0** |
| 무변경 증명 | 줄 수 675 동일, 변경 4줄 외 **671줄 바이트 동일**. 핀 값을 토큰으로 역치환하면 템플릿 바이트와 **완전 일치**. 바이트 변화 `24,034 → 24,004 (−30 B)` = 치환 길이 차이뿐 |
| YAML 구문 | `yaml.safe_load` 정상 파싱 (job 1개 `capability-probe`, step 1개, `runs-on: ubuntu-24.04`, `workflow_dispatch` 입력 `probe_id`·`expected_sha`) |
| `org_numeric_id` | 워크플로 YAML 안에는 참조되지 않음(확정 핀 값으로 증빙·승인 카드에만 사용) |
| `default_branch` | 템플릿에 이미 리터럴 `main`(`refs/heads/main`)으로 존재 → 치환 불요, 무변경 |
| 템플릿 헤더 주석 | 16행 주석의 `HK-E01 confirmation pending` 문구는 **템플릿 동결 바이트**로 그대로 남김(렌더러는 핀 4줄 외 변경 금지). 확정된 기본 브랜치는 `main` |
| `expected_sha` 입력 | `workflow_dispatch` 입력값 — 승인 후 등록 커밋 SHA로 확정(HK-E04). **현재 미정의·미등록** |

- 상세 diff: `03-FINAL-WORKFLOW-RENDER-DIFF.txt` · 해시 핀 기록: `04-FINAL-WORKFLOW-SHA256.txt`.
- 렌더러가 스스로 검사한 것: 템플릿 SHA-256 핀 일치, 숫자 형식(`[1-9][0-9]{0,19}`), `repo_id ≠ actor_id`, 자리표시자 개수(2/2), 치환 후 자리표시자 0, 기대 핀 자리 4곳 존재, **변경 줄 정확히 4줄·핀 자리 외 변경 없음**.

---

## 6. 남은 선행조건 (이번 제출로 확정되지 않은 항목)

- **HK-E04** — HK 승인 ② + AB-20 결정 후 실제 등록(신규 workflow 파일 1개: `iaas-c1-capability-probe.yml`) 및 등록 직후 정책·비용 유효 상태 재조회.
- **`expected_sha`** — 등록된 DG-3 workflow commit SHA(40자리). 등록 후에만 확정 가능.
- **HK 승인 ② + AB-20 유효 창** — HK 단독 결정 사항. 미발급.
- **실제 GitHub hosted `ubuntu-24.04` runner 동작·실제 과금·실제 정책 적용** — `NOT_RUN` / `BLOCKED` (오프라인 합성 시험은 호스티드 런타임 검증이 아님).
- **1회성 승인 레코드·소비 표식·evidence 파일** — 승인 ② 시점에 HK 전용 경로에 생성. 현재 없음.

---

## 7. 패키지 구성·봉인

| 파일 | 내용 |
|---|---|
| `00-HK-E01-E03-SUMMARY.md` | 이 종합 보고 |
| `01-PROBE-WORKFLOW-FINAL-CANDIDATE.yml` | 최종 후보 워크플로(렌더 결과, `2931be02…`) |
| `02-HK-E01-E03-EVIDENCE.json` | HK-E01~E03 확정 증빙 JSON(값 그대로, 스크린샷 이미지 미첨부) |
| `03-FINAL-WORKFLOW-RENDER-DIFF.txt` | 템플릿 → 최종 후보 unified diff + 무변경 증명 |
| `04-FINAL-WORKFLOW-SHA256.txt` | 최종 후보·템플릿·렌더러 SHA-256 핀 기록 |
| `05-REVIEW-REQUEST.md` | Astra 확인·승인 카드 병합 준비 요청서(표준 문구 원문 포함) |
| `06-FINAL-SENSITIVE-SCAN.json` | 최종 밀봉 바이트 민감정보 스캔 매니페스트 **`PASS_0_HITS`** |
| `SHA256SUMS.txt` | 자기 제외 체크섬 목록 |

- 민감정보 스캔: **`PASS_0_HITS`** — 실명·이메일·전화·토큰·개인키·IP·로컬 경로·`D-03` 소재·스크린샷 이미지 `0`.
- 예외 허용 5건(히트 아님): 최종 후보 워크플로 227·228·267·301·308행의 호스티드 러너 샌드박스 경로 리터럴(러너 루트 디렉터리와 그 하위 `c1` 경로) 5건은 R2.2 템플릿과 같은 줄 바이트 그대로인 **GitHub hosted runner 샌드박스 경로**입니다(로컬 개발 경로 아님, 템플릿 동결 바이트라 수정하지 않음). 그 외 로컬 절대경로 패턴은 전부 히트로 처리하며, `06-FINAL-SENSITIVE-SCAN.json`에 허용 근거를 기록했습니다.
- 원본 스크린샷 이미지 미게시(`HK-E01~03` JSON 값만 사용). 기존 R2.2 폴더·타 폴더 무수정, `rhk103/dart` 무접촉.
