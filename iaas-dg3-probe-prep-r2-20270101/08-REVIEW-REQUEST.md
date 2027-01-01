# 08 — IAAS DG-3 PREP R2 소규모 보완 독립 검토 요청서 (`IAAS-DG3-PROBE-PREP-20270101-R2`)

- 회신 대상: Astra **Handover v14.27** (`IAAS-DG3-PROBE-PREP-20270101` Round 1, 판정 **CONDITIONAL** — 사전 준비 팩 조건부 수용 / 실제 실행 BLOCKED; 원문 `/workspace/iaas-interop/inbox/IAAS-DG3-PROBE-PREP-20270101-R1/reply-raw.txt`, `2,119줄`, sha256 `59c89949c8476c06e2773cf6c32f62a2c9cf75164960a8e376b77611177b3348`)
- 요청 케이스 ID: `IAAS-DG3-PROBE-PREP-20270101-R2` · 선행 기준선: `Handover v14.27` · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 최종 승인권자: `HK`(단독)
- 상태: **로컬 준비 후보 R2 / NOT AUTHORIZED / NOT EXECUTED** — GitHub 쓰기 `0회` · 워크플로 등록 `0회` · `workflow_dispatch` `0회` · 게시 `0회`
- 경계: `approval_issued: false` · `dg3_authorized: false` · `dg4/5/6: false` · `PRE_A: NOT_RUN` · `EXECUTION: BLOCKED` · `d03_mixed: false` · `iaas_only: true`
- 대응 범위: **`DG3P-N01` · `DG3P-N02` · `DG3P-N03` (필수 3건)** + **`DG3P-M01` · `DG3P-M02` · `DG3P-M03` (MINOR 3건)** — 새 설계·대규모 재설계 없음. `PROBE-PATCH-01`은 **R1 바이트 그대로 채택·유지**(`02-PROBE-SCRIPT.py` sha256 `e98e6351…` 불변).

> **검토 요청 표준 문구(원문):**
> "안전 경계(보안/격리·데이터 손상·거짓 합격 위험)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동(PRE-A)에 가장 빠른 최소 경로로 판정·권고해 주세요."

이 요청은 **독립 기술 검토 의견 수집**용이며 승인 발급·실제 등록·dispatch·제품 실행을 요청하지 않습니다. 변경분(`DG3P-N01~N03`, `M01~M03`)과 최종 핀(숫자 ID 자리표시자 처리 포함)에 집중해 판정해 주세요.

---

## 1. 이 패키지의 파일 (`/workspace/downloads/iaas-dg3-probe-prep-r2-20270101/`)

| 파일 | 역할 |
|---|---|
| `00-DG3-PREP-R2-SUMMARY.md` | R2 보완 종합 보고(지적별 조치·R1→R2 시험 매핑·잔여 미확인·경계) |
| `01-PROBE-WORKFLOW.yml` | **N02**: v14.26 초안 + `PROBE-PATCH-01` + `PROBE-PATCH-02`(정확 대소문자 Bash 6개 가드). 숫자 핀 2종은 템플릿 자리표시자 |
| `02-PROBE-SCRIPT.py` | R1과 **바이트 동일**(`e98e6351…`). `PROBE-PATCH-01` 유지, 측정 로직 변경 없음 |
| `03-ONE-SHOT-DISPATCH-CONTROL.md` | **N01**: HK 단독 1회성 dispatch 절차·7상태 상태머신·요청 전 소비·응답 불명/중복 처리·한계 |
| `04-RESULT-VALIDATOR.py` | **N03**: 결과 수용 검증기(필수 rc=0·truncated=false·error 거부·중첩 증거 일치·플랫폼 신원 결속) |
| `05-ORIGINAL-V1426-TO-R2.diff` | **M03**: 원본 v14.26 YAML(LF 정규화) ↔ R2 템플릿 unified diff(패치 2건 외 변경 없음) |
| `06-REGRESSION-TEST-LOG.txt` | 전체 재시험 로그(**158/158 PASS**, 0 FAIL) — A/B/C/D/E/F 6계층 |
| `07-FINAL-SENSITIVE-SCAN.json` | **M01**: 최종 밀봉 바이트 전 파일 스캔 매니페스트(별도 파일, **PASS_0_HITS**) |
| `08-REVIEW-REQUEST.md` | 이 검토 요청서 |
| `SHA256SUMS.txt` | 자기 제외 체크섬 목록(전 파일) |
| `tests/dg3-capability-result.schema.json` | 결과 스키마 + `mandatory_success` 제약(exit_code const 0, truncated const false) |
| `tests/r2_regression_harness.py` | A~F 오프라인 회귀·음성 대조 시험 하네스 |
| `tests/one_shot_dispatch_control.py` | **N01** 상태머신·게이트 검증기(CLI + 함수) |
| `tests/render_final_candidate.py` | 숫자 핀 렌더러(숫자만 허용, 자리표시자 0개 확인) |
| `tests/sensitive_scan.py` | 최종 스캔 매니페스트 생성기(자기·체크섬 파일 제외 사유 기록) |

---

## 2. 지적별 조치 요약 (판정 요청 항목)

### 2.1 `DG3P-N01` (High / dispatch 차단) — 1회성 dispatch 통제

- **산출물**: `03-ONE-SHOT-DISPATCH-CONTROL.md`, `tests/one_shot_dispatch_control.py`, 시험 `E01~E28`.
- `concurrency`(동시성)·`run_attempt==1`(동일 run 재실행)·고정 `probe_id`(입력값)와 "단일 승인 소비"가 서로 다른 제약임을 문서에 명시하고, 별도 DB·제품 원장·외부 서비스 없이 **로컬 JSON 승인 레코드 + 절차 + 검증기**로 통제합니다.
- 상태 7종: `APPROVED_NOT_ATTEMPTED` → `REQUEST_ATTEMPTED` → `RUN_BOUND` → `CLOSED`, 분기 `ATTEMPT_UNCERTAIN` / `ATTEMPT_FAILED_CONFIRMED_NO_RUN` / `INCIDENT_BLOCKED`. **dispatch 허용은 `APPROVED_NOT_ATTEMPTED`+시도 증거 0뿐**(`E27`).
- Astra 요구 1~10을 §1 표로 1:1 매핑: HK 단독 권한 확인, 타 쓰기자·설치 App 점검, 사전 사용 이력 0·대기 실행 0, 승인 기록, **요청 전송 전** `mark-requested`로 `REQUEST_ATTEMPTED` 소비, 이후 **자동 재요청 금지**(재요청 전이 없음·`mark-requested` 재호출 거부 `E13`), 실제 run ID 결속(`E18·E19`), 즉시 재조회, 중복(2건 이상)·불일치 run 시 `INCIDENT_BLOCKED`+`BLOCK_AND_CANCEL_ADDITIONAL_RUNS_AND_RECORD_INCIDENT`(`E20·E21·E24`), 종료 후 재사용 불가(`E23`).
- 응답 불명·확정 실패·SUCCESS 0건 이상은 각각 `ATTEMPT_UNCERTAIN`·`ATTEMPT_FAILED_CONFIRMED_NO_RUN`(terminal)·`INCIDENT_BLOCKED`로 남으며 모두 dispatch 불가·재시도 없음(`E16·E17·E22`).
- **경계**: "서버 측 원자적 exactly-once가 아닌 HK 수동 절차 통제(not server-side exactly-once)"라고 문서에 명시하고, YAML만으로 기계적 exactly-once를 자체 강제한다고 주장하지 않습니다. 정책이 기계적 exactly-once를 요구하면 별도 통제 확보 전까지 실행 차단을 유지해야 한다고 기록했습니다.
- 검증: `E01~E11` 사전 점검 GO/BLOCKED 11종, `E12~E15` 소비·재호출 거부·시도 후 차단·변조 레코드 차단, `E16~E25` 응답 불명/실패/결속/중복·불일치/종료·재사용 금지/기존 run/사전 reconcile 거부, `E26` CLI 종료코드, `E27·E28` 상태표 불변식 — **28/28 PASS**.

### 2.2 `DG3P-N02` (High / dispatch 차단) — 정확 대소문자 비교 (`PROBE-PATCH-02`)

- `01-PROBE-WORKFLOW.yml`의 Bash 사전 검사에 **6개 정확 대소문자 `test` 가드**를 추가했습니다(`if:` 게이트는 유지, 이중화):
  - `test "$GITHUB_EVENT_NAME" = "workflow_dispatch"`
  - `test "$GITHUB_REPOSITORY" = "rhk103-iaas-lab/iaas-sim"`
  - `test "$GITHUB_REF" = "refs/heads/main"`
  - `test "$DG3_PROBE_ID" = "DG3-PROBE-001"`
  - `test "$DG3_REPO_ID" = "<repo numeric pin>"` (rendered 숫자 비교)
  - `test "$DG3_ACTOR_ID" = "<HK actor numeric pin>"` (rendered 숫자 비교)
- 숫자 핀 2종은 아직 HK-E01 확정 전이므로 템플릿에는 기존과 같은 자리표시자가 **비주석 정확히 4곳**(`if:` 2 + Bash 2)에만 있습니다(`A01·A25`). `tests/render_final_candidate.py`만이 HK 확정 숫자로 치환하며, **숫자 형식만 허용**하고 **치환 후 자리표시자 0개**가 아니면 실패합니다(`A11`). 미치환 템플릿을 숫자 환경에서 실행하면 Bash 가드가 차단합니다(`B28`).
- GitHub 식 문자열 비교가 대소문자를 무시한다는 문서 사양을 하네스의 `if:` 평가 모델에도 반영해, **대소문자 변형이 `if:` 표현식은 통과하지만 Bash 가드에서 차단됨**을 대조 시험으로 확인했습니다: `B11·B12`(표현식 통과 모델), `B22~B25`(probe_id·ref·repository·event 변형 Bash 차단), `B26·B27`(repo ID·actor ID 불일치 차단), `B13`(정상 통과), `B14~B21`(기존 SHA·attempt·runner·timeout·python 부재 회귀 유지).
- 치환 완료 후보에 대한 정확 비교·합성 회귀는 렌더러 출력(합성 시험 핀 `900000123` / `348796223` — 테스트 전용, 실제 확정 아님)으로 `A·B` 전 층에서 수행했습니다. **실제 숫자 핀은 여전히 HK-E01 확인 대기**입니다.

### 2.3 `DG3P-N03` (Medium / 결과 수용 차단) — 결과 검증기 보강

- `04-RESULT-VALIDATOR.py` + 스키마 보강 + `tests/r2_regression_harness.py` D계층(`D00~D55`, 56건).
- **필수 명령 성공 결속**: `MANDATORY_SUCCESS`(id, uname, nproc, free, tmp_mount, sudo_noninteractive, workspace_dummy, network_namespace_privileged, private_mount_dummy)에 대해 `exit_code`가 **int 0**(null·bool·1 거부), `truncated`가 **정확히 False**(누락·True 거부), `error`/`errno` 키 존재 거부(`D18~D24`, `D55`; 스키마에도 `mandatory_success` const 제약 추가). Astra가 든 모순 예(`network_namespace_creation=SUPPORTED_MEASURED` + `checks.network_namespace_privileged.exit_code=1`)를 `D18`에서 정확히 거부합니다.
- **중첩 증거 일관성**: `private_mount_dummy.stdout` 파싱 결과 == `mount_detail` 동등 비교(`D25`), workspace stdout ↔ 상위 `workspace`(`dummy_created_and_removed`·`c1_created`·`created_root == not root_preexisting`) 일치(`D27~D29`), immutable `set_rc==0` → `clear_rc==0`·`cleanup=COMPLETED`(`D30·D31`).
- **플랫폼 신원 확인 후에만 수용**: HK·ASTRA가 플랫폼 증거에서 채운 acceptance context(probe_id, repository, repository_id, actor_id, run_id, run_attempt=1, 승인 커밋 SHA, event_name, ref, workflow_path)를 필수 입력으로 받아 결과 필드와 정확 일치해야 수용합니다. 자리표시자·비숫자·행사명 불일치는 context 단계에서 거부(`D34~D38`, `D47`, `D52`).
- **캡처 무결성**: `DG3_RESULT=`·`DG3_RESULT_SHA256=` 각각 정확히 1줄, 중복(동일·모순) 거부, 중복 JSON 키 거부, canonical 재직렬화 불일치 거부, digest 불일치·누락·추가 거부, 절단 JSON 거부(`D15·D16·D39~D44·D49`).
- **STOPPED/INCOMPLETE**: 최상위 `STOPPED`의 성공 선언(`SUPPORTED_MEASURED`) 거부, abort_reason 누락 거부, `INCOMPLETE` 수용 거부(`D12·D45·D46`). 유효한 STOPPED는 수용이 아니라 `VALID_ABORT`(CLI rc 2)로 분류(`D50·D51`).
- **선택 기능 미승격**: 비승격 namespace 실패·Docker 부재·immutable 미지원은 관측값으로 기록하되 필수 성공으로 승격하지 않습니다(`D32·D33·D54`).
- 판정: `ACCEPTED_FOR_REVIEW`(MEASURED_REVIEW_REQUIRED + 전 검사 통과, rc 0) / `VALID_ABORT`(rc 2) / `REJECTED`(rc 1). 어느 경우에도 PASS·PRE-A 승격을 하지 않습니다.

### 2.4 `DG3P-M01` (MINOR) — 최종 밀봉 바이트 재스캔·별도 매니페스트

- `tests/sensitive_scan.py`가 **최종 봉인 시점의 패키지 전 파일**을 스캔해 **별도 JSON 매니페스트** `07-FINAL-SENSITIVE-SCAN.json`을 생성합니다(검출 패턴: 자격증명 토큰, 개인키 블록, 이메일, IPv4, VM/호스트 표기, 타 감사 수치 혼합).
- 스캔 대상에서 제외한 파일과 사유를 매니페스트에 명시: `07-FINAL-SENSITIVE-SCAN.json`(매니페스트 자기 참조 방지), `SHA256SUMS.txt`(스캔 후 생성되는 체크섬 색인). 나머지 전 파일의 바이트·sha256·hits를 기록하며 결과는 **`PASS_0_HITS`**(total_hits 0)입니다. 스캔 시점 파일 sha256이 봉인 `SHA256SUMS.txt`와 일치함은 별도로 `sha256sum -c`로 확인했습니다.

### 2.5 `DG3P-M02` (MINOR) — 결과 검증 계층 용어 정정

- R1의 "SECTION D — NEGATIVE CONTROLS 18건" 표기를 정정했습니다: R1 D계층 18건은 동일 종류의 음성 변이가 아니라 **양성 기준 1(D00) + 음성 대조 16(D01~D16) + 검증기 자체시험 1(D17)**의 혼합이었습니다.
- R2 로그는 계층 제목·주석에서 이를 명시하고 **양성 대조 / 음성 대조 / 자체시험을 분리 집계**합니다: R2 D계층 56건 = **양성 대조 5**(`D00·D32·D33·D50·D54`) + **음성 대조 49** + **자체시험 2**(`D17·D51`). 전체 시험 수치는 158건으로 R1 74건 기준 회귀를 포함해 유지·확장했습니다(§3).

### 2.6 `DG3P-M03` (MINOR) — 원본 v14.26 대비 unified diff

- `05-ORIGINAL-V1426-TO-R2.diff`: 원본 `reply-raw.txt`(`fee1d4a6…`, 3,053줄) §8.2 fenced YAML(원문 622~1263행, CRLF→LF 정규화 sha256 `9f28c842…`)과 R2 템플릿의 unified diff(3,271B, 57줄).
- diff에는 **PROBE-PATCH-01(2줄 이동)**과 **PROBE-PATCH-02(6개 Bash 가드 + 주석)** 및 준비용 헤더 주석 외의 실행 로직·문구 변경이 없음이 그대로 드러납니다. `PROBE-PATCH-01` 외 원본 대비 변경 없음 여부를 이 diff로 독립 대조해 주세요.

---

## 3. 전체 회귀 시험 결과 요약 (`06-REGRESSION-TEST-LOG.txt`)

| 계층 | 내용 | R1 | R2 | PASS | FAIL |
|---|---|---:|---:|---:|---:|
| A — 정적 구조 | 템플릿/렌더 후보/스크립트/스키마, bash -n, py_compile, 정책 스캔 | 23 | 25 | 25 | 0 |
| B — 게이트 | `if:` 표현식 모델 + 정확 대소문자 Bash 가드(대소문자 변형 음성 포함) | 19 | 28 | 28 | 0 |
| C — 프로브 모델 | 격리 샌드박스 14 시나리오(R1과 동일) | 14 | 14 | 14 | 0 |
| D — 결과 검증 | N03 검증기: 양성 5 / 음성 49 / 자체시험 2 | 18 | 56 | 56 | 0 |
| E — 1회성 통제 | N01 상태머신·게이트·CLI | 0 | 28 | 28 | 0 |
| F — 패키지·출처 | 문서·표준 문구·diff·R1/원문 무수정·도구 컴파일 | 0 | 7 | 7 | 0 |
| **합계** | | **74** | **158** | **158** | **0** |

- R1 74건 기준 회귀는 전부 유지·적응했습니다: A11은 Astra §6 지침대로 "자리표시자 존재" 검사에서 "렌더 후보 자리표시자 0개" 검사로 전환하고, 템플릿 자리표시자 형태 검사(`A01`)를 분리했습니다. R1 B18·B19는 `B20·B21`로 재번호화했고, C01~C14 ID는 그대로입니다. 변경된 시험 ID와 이유는 `06` 로그 머리말·`00` 요약의 매핑표에 기록했습니다.
- `tests/r2_regression_harness.py`는 로컬 호스트를 GitHub hosted runner로 간주하지 않으며, 네트워크 호출·GitHub 쓰기·워크플로 등록·dispatch를 전혀 수행하지 않습니다.

---

## 4. 판정 요청 항목

1. `DG3P-N01` — `03`의 상태머신·절차와 `tests/one_shot_dispatch_control.py`·`E01~E28`이 요구 1~10과 종료 기준을 충족하는지, "not server-side exactly-once" 경계가 정확한지.
2. `DG3P-N02` — `PROBE-PATCH-02` 6개 Bash 가드와 렌더러의 자리표시자 0개 강제, 대소문자 변형 음성시험(`B11·B12·B22~B27`), 미치환 템플릿 차단(`B28`)이 충분한지. 실제 숫자 핀 확정은 HK-E01 이후 렌더 단계에서만 가능하다는 처리의 적정성.
3. `DG3P-N03` — `04-RESULT-VALIDATOR.py`·스키마 보강·D계층 56건이 필수 rc/truncated/error, 중첩 증거, 플랫폼 신원, 캡처 무결성, STOPPED/INCOMPLETE, 선택 기능 미승격을 모두 결속하는지.
4. `M01` — 최종 밀봉 바이트 전 파일 스캔과 별도 매니페스트(`07`, `PASS_0_HITS`)의 충분성(제외 2파일 사유 포함).
5. `M02` — D계층 용어·분리 집계 정정의 정확성.
6. `M03` — `05` diff로 원본 v14.26 대비 변경 범위(PATCH-01+PATCH-02+헤더)가 독립 확인되는지.

표준 문구: "안전 경계(보안/격리·데이터 손상·거짓 합격 위험)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동(PRE-A)에 가장 빠른 최소 경로로 판정·권고해 주세요."

---

## 5. 회신 형식 (요청)

- 상세 기술 검토 보고서 본문(판정표·근거·잔여 지적) + 맨 끝 기계 검증용 요약 JSON 블록(`IAAS-ASTRA-REPLY-V1`, `in_reply_to: IAAS-DG3-PROBE-PREP-20270101-R2`, `approval_issued: false`, `dg3_authorized: false`).
- 요약 JSON에는 `DG3P-N01`·`DG3P-N02`·`DG3P-N03`·`DG3P-M01`·`DG3P-M02`·`DG3P-M03` 각각의 재판정(`CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED`)과 사유를 포함해 주세요.
- 실제 실행 승인·등록·dispatch·비용 확정은 이 요청 범위가 아니며, `approval_issued: false`·`EXECUTION: BLOCKED`를 유지합니다.
