# 00 — IAAS DG-3 PREP R2 소규모 보완 종합 보고 (`IAAS-DG3-PROBE-PREP-20270101-R2`)

| 항목 | 내용 |
|---|---|
| 케이스 | `IAAS-DG3-PROBE-PREP-20270101-R2` |
| 회신 대상 | Astra **Handover v14.27** (`IAAS-DG3-PROBE-PREP-20270101` Round 1, **CONDITIONAL** / 실제 실행 BLOCKED) |
| 입력 원문 | `/workspace/iaas-interop/inbox/IAAS-DG3-PROBE-PREP-20270101-R1/reply-raw.txt` (`2,119줄`, sha256 `59c89949c8476c06e2773cf6c32f62a2c9cf75164960a8e376b77611177b3348`) |
| 원본 초안 출처 | `/workspace/iaas-interop/inbox/IAAS-DG1-PRE-A-READINESS-PACK-20270101-R1/reply-raw.txt` (`3,053줄`, sha256 `fee1d4a65a6dfcce1f97ee26b7161a347ccc6484ca3a9bc7beb48e0f0deb7e2d`) §8.2 YAML 622~1263행 |
| 선행 R1 준비 팩 | `/workspace/downloads/iaas-dg3-probe-prep-20270101/` — **무수정 유지**(R1 `SHA256SUMS.txt` 9/9 재검증 OK, 시험 `F05`) |
| 상태 | **로컬 준비 후보 R2 / NOT AUTHORIZED / NOT EXECUTED** |
| 외부 동작 | GitHub 쓰기 **0회** · 워크플로 등록 **0회** · `workflow_dispatch` **0회** · 게시 **0회** |
| 경계 | `approval_issued: false` · `dg3_authorized: false` · `dg4/5/6: false` · `PRE_A: NOT_RUN` · `EXECUTION: BLOCKED` · `d03_mixed: false` · `iaas_only: true` |

---

## 1. 결론 요약

Astra v14.27의 신규 지적 **3건(High 2, Medium 1)** 과 MINOR 백로그 **3건**을 새 설계 없이 최소 범위로 반영하고, 오프라인 회귀·음성 대조 시험 **158/158 PASS (0 FAIL)** 로 재시험했습니다.

| ID | 등급 | 처리 결과 | 산출물·증거 |
|---|---|---|---|
| `DG3P-N01` | High / dispatch 차단 | **보완 완료** — 7상태 상태머신, 요청 전 소비(`REQUEST_ATTEMPTED`), 자동 재요청 금지, 응답 불명/확정 실패/중복 처리, 종료 후 재사용 금지 | `03-ONE-SHOT-DISPATCH-CONTROL.md`, `tests/one_shot_dispatch_control.py`, 시험 `E01~E28` (28/28 PASS) |
| `DG3P-N02` | High / dispatch 차단 | **보완 완료** — `PROBE-PATCH-02`: Bash 정확 대소문자 가드 6개(event·repository·ref·probe_id·repo numeric pin·actor numeric pin), 렌더러의 자리표시자 0개 강제, 대소문자 변형 음성시험 | `01-PROBE-WORKFLOW.yml`, `tests/render_final_candidate.py`, 시험 `A01·A11·A12·A24·A25`, `B01~B28` (28/28 PASS) |
| `DG3P-N03` | Medium / 결과 수용 차단 | **보완 완료** — `04-RESULT-VALIDATOR.py`: 필수 명령 rc=0/int·truncated=false·error/errno 거부, 중첩 증거 일치, 플랫폼 신원 결속, 캡처 무결성, STOPPED/INCOMPLETE 거부, 선택 기능 미승격 | `04-RESULT-VALIDATOR.py`, `tests/dg3-capability-result.schema.json`(`mandatory_success`), 시험 `D00~D55` (56/56 PASS) |
| `DG3P-M01` | MINOR | **반영 완료** — 최종 밀봉 바이트 전 파일 재스캔, 별도 JSON 매니페스트, `PASS_0_HITS` | `07-FINAL-SENSITIVE-SCAN.json`, `tests/sensitive_scan.py` |
| `DG3P-M02` | MINOR | **반영 완료** — D계층 용어 정정(양성 기준 / 음성 대조 / 검증기 자체시험 분리 집계) | `06-REGRESSION-TEST-LOG.txt` D계층 헤더·`D-CATEGORY-MAP` |
| `DG3P-M03` | MINOR | **반영 완료** — 원본 v14.26 YAML ↔ R2 템플릿 unified diff | `05-ORIGINAL-V1426-TO-R2.diff` (3,271B, 57줄) |

`PROBE-PATCH-01`(DG3-GAP-19)은 **R1 바이트 그대로 채택·유지**했습니다: `02-PROBE-SCRIPT.py` sha256 `e98e63511bb7b499b8e009b5ad9b3809b1bf69fb591d5c56b26332a94058fe61` (R1과 동일, 시험 `F04`). 측정 로직 변경은 없습니다.

---

## 2. `DG3P-N01` — 1회성 dispatch 통제 (`03` + `tests/one_shot_dispatch_control.py`)

- **문제 인식**: `concurrency`(동시 실행 수 제한)·`run_attempt == 1`(같은 run 재실행 제한)·고정 `probe_id`(입력값 제한)는 서로 다른 제약이며, 별개의 수동 dispatch 요청이 각각 최초 시도가 되는 것을 막지 못한다. 별도 DB·제품 원장·외부 서비스는 만들지 않는다.
- **상태 7종**: `APPROVED_NOT_ATTEMPTED` → `REQUEST_ATTEMPTED` → `RUN_BOUND` → `CLOSED`; 분기 `ATTEMPT_UNCERTAIN`, `ATTEMPT_FAILED_CONFIRMED_NO_RUN`, `INCIDENT_BLOCKED`.
- **핵심 불변식**:
  - dispatch 허용은 `APPROVED_NOT_ATTEMPTED` + `attempted=false` + `REQUEST_ATTEMPTED` 이벤트 0 + `terminal=false`일 때만(`dispatch_allowed`, 시험 `E27`).
  - `mark_requested`는 **요청 전송 직전** 승인을 소비하며 정확히 한 번만 성공한다. 두 번째 호출은 레코드 무변경으로 거부(`E12·E13`).
  - 시도 후에는 `APPROVED_NOT_ATTEMPTED`로 돌아가는 전이·재요청 전이가 상태머신에 없다. 변조 레코드(상태는 승인됨인데 시도 이벤트 존재)도 차단(`E15`).
  - 정확히 1건의 신규 run이 승인된 workflow path·commit·actor·event와 일치할 때만 `RUN_BOUND`로 결속(`E18·E19`); 2건 이상·불일치·기존 run은 `INCIDENT_BLOCKED`와 취소·사고 기록 요구(`E20·E21·E24`).
  - 응답 불명·SUCCESS 0건 이상·확정 실패는 모두 dispatch 불가·재시도 없음(`E16·E17·E22`). 종료(`CLOSED`) 레코드는 재사용 불가(`E23`).
- **사전 점검 evidence**(`E01~E11`): HK 단독 권한 확인, 타 쓰기자·설치 App 부재, 과거 사용 이력 `[]`, 대기·실행 run `[]`, 승인 유효 창(`start <= now < end`), 유효 정책 재확인, 비용 상한 확인, 포함 사용량 잔여 `>= 65`분, 승인·프로브·커밋 일치.
- **경계**: "HK 단독 수동 절차 통제이며 **not server-side exactly-once**"라고 문서 머리말·§6에 명시했다. YAML만으로 기계적 exactly-once를 자체 강제한다고 주장하지 않으며, 정책이 기계적 exactly-once를 요구하면 별도 통제 확보 전까지 실행 차단을 유지해야 한다고 기록했다. 최종 HK 승인 카드 문안은 HK 승인 단계에서 이 문서 §4 절차를 참조해 반영해야 한다(이 패키지에 카드 파일은 포함하지 않음).

## 3. `DG3P-N02` — 정확 대소문자 비교 (`PROBE-PATCH-02`)

- `01-PROBE-WORKFLOW.yml`의 `set -euo pipefail`·`umask 077` 바로 뒤에 Bash 정확 비교 6줄 추가(기존 `if:` 게이트 유지):
  1. `test "$GITHUB_EVENT_NAME" = "workflow_dispatch"`
  2. `test "$GITHUB_REPOSITORY" = "rhk103-iaas-lab/iaas-sim"`
  3. `test "$GITHUB_REF" = "refs/heads/main"`
  4. `test "$DG3_PROBE_ID" = "DG3-PROBE-001"`
  5. `test "$DG3_REPO_ID" = "REPOSITORY_NUMERIC_ID"` (렌더 시 HK 확정 숫자)
  6. `test "$DG3_ACTOR_ID" = "HK_NUMERIC_ID"` (렌더 시 HK 확정 숫자)
- **숫자 핀**: 저장소 숫자 ID는 현재 읽기 권한 404로 미확인, HK 계정 숫자 ID는 후보 `348796223`(R1 기록)로 미확정이므로, 템플릿에는 두 자리표시자를 **비주석 4곳**(`if:` 2 + Bash 2)에만 둔다(주석 0곳, `A01`). `tests/render_final_candidate.py`만이 양의 정수 문자열만 받아 치환하고, 치환 후 **자리표시자 0개**·핀 4개 위치 일치를 강제한다(`A11·A25`). 미치환 템플릿은 숫자 환경에서 Bash 가드가 차단한다(`B28`).
- **회귀·음성시험**: 하네스의 GitHub `if:` 표현식 모델은 문서 사양대로 문자열 `==`를 대소문자 무시로 평가한다. 그래서 대소문자 변형은 `if:`를 통과하지만(`B11·B12`) Bash 가드가 차단한다(`B22~B25`: probe_id `DG3-probe-001`, ref `refs/heads/Main`, repository `rhk103-iaas-lab/IAAS-SIM`, event `Workflow_Dispatch`). 숫자 핀 불일치(`B26·B27`), 정상 통과(`B13`), 기존 SHA·attempt·workflow SHA·runner 환경·OS·arch·timeout·python 부재 회귀(`B14~B21`)도 확인했다.
- **렌더 시험 핀**: 하네스는 렌더러 검증용으로 합성 시험 핀 `900000123`(저장소) / `348796223`(계정, R1 후보값을 시험 픽스처로만 사용)을 사용한다. 실제 HK 확정 핀은 여전히 HK-E01 대기이며, 이 값들은 확정된 실제 ID가 아니다.

## 4. `DG3P-N03` — 결과 검증기 보강 (`04-RESULT-VALIDATOR.py`)

- **CLI**: `python3 04-RESULT-VALIDATOR.py --input <captured-stdout.txt> --context <acceptance-context.json> [--schema ...]`; 종료코드 `0 = ACCEPTED_FOR_REVIEW`(MEASURED_REVIEW_REQUIRED + 전 검사 통과) / `2 = VALID_ABORT`(유효한 STOPPED, 측정 아님) / `1 = REJECTED`. PASS·PRE-A 승격은 하지 않는다.
- **필수 명령 성공 결속**(Astra 제시 최소안 반영 + 강화): `MANDATORY_SUCCESS = (id, uname, nproc, free, tmp_mount, sudo_noninteractive, workspace_dummy, network_namespace_privileged, private_mount_dummy)`. 각각에 대해 `exit_code`가 **int 0**(null·bool·비0 거부), `truncated`가 **정확히 False**(누락·True 거부), `error`/`errno` 키 존재 거부. 스키마에도 `$defs.mandatory_success`(exit_code const 0, truncated const false)를 추가해 이중화했다.
- **중첩 증거 일관성**: `checks.private_mount_dummy.stdout` 파싱 JSON == `mount_detail` 동등 비교; `workspace_dummy.stdout`의 `dummy_created_and_removed=true`·`c1_created=false`·`created_root == not workspace.root_preexisting`; immutable `set_rc==0`이면 `clear_rc==0`·`cleanup=COMPLETED`.
- **플랫폼 신원 결속**: context의 `probe_id`·`repository`·`repository_id`·`actor_id`·`run_id`·`run_attempt=1`·`expected_commit_sha`·`event_name`·`ref`·`workflow_path`가 승인 상수와 정확히 일치하고 결과 필드와 일치해야만 수용한다. context의 자리표시자·비숫자·행사명 불일치는 `CONTEXT_INVALID`.
- **캡처 무결성**: `DG3_RESULT=`·`DG3_RESULT_SHA256=` 각 정확히 1줄, 동일·모순 중복 거부, 중복 JSON 키 거부, canonical 재직렬화 불일치 거부, digest 불일치·누락·추가 거부, 절단 JSON 거부, 타임스탬프 역전 거부.
- **STOPPED/INCOMPLETE**: STOPPED의 `SUPPORTED_MEASURED` 선언 거부, `abort_reason` 누락 거부, `INCOMPLETE` 수용 거부. 유효 STOPPED는 `VALID_ABORT`로만 통과.
- **선택 기능 미승격**: 비승격 namespace 실패·Docker 부재·immutable 미지원은 관측값으로 남기고 성공으로 승격하지 않는다(`D32·D33·D54`).
- **D계층 56건**: 양성 대조 5(`D00·D32·D33·D50·D54`) / 음성 대조 49 / 자체시험 2(`D17·D51`).

## 5. `DG3P-M01~M03`

- **M01**: `tests/sensitive_scan.py`가 봉인 시점 패키지 전 파일을 스캔해 `07-FINAL-SENSITIVE-SCAN.json`(별도 매니페스트)으로 기록했다. 제외 파일은 `07-FINAL-SENSITIVE-SCAN.json`(자기 참조 방지)과 `SHA256SUMS.txt`(스캔 후 생성되는 색인) 두 개뿐이며 사유를 매니페스트에 명시했다. 결과 **`total_hits: 0`, `PASS_0_HITS`**. 매니페스트에 기록된 각 파일 sha256은 `SHA256SUMS.txt`와 일치한다(`sha256sum -c` OK).
- **M02**: R1 D계층 18건의 실제 구성은 양성 기준 1(`D00`) + 음성 대조 16(`D01~D16`) + 검증기 자체시험 1(`D17`)이었다. R2 로그는 "SECTION D — RESULT ACCEPTANCE VALIDATOR" 제목·주석에서 이를 정정하고 `D-CATEGORY-MAP positive_control=5 negative_control=49 self_test=2 total=56`으로 분리 집계한다.
- **M03**: `05-ORIGINAL-V1426-TO-R2.diff` — 원본 v14.26 YAML(CRLF→LF 정규화, sha256 `9f28c842aafb7c99c2fa40fd0f86e159fa6f1de2241a4825748939e5dc6e69b9`; 원문 reply `fee1d4a6…`) 대비 R2 템플릿 sha256 `f6b8a60945cbb6af20023607f6e1aeb45841e965ef5dd947a651e06e37511f6b`의 unified diff. 변경은 준비용 헤더 주석, `PROBE-PATCH-01`(2줄 이동), `PROBE-PATCH-02`(6개 Bash 가드 + 주석)뿐이다.

---

## 6. 재시험 결과와 R1→R2 매핑 (`06-REGRESSION-TEST-LOG.txt`)

| 계층 | R1 | R2 | PASS | FAIL | R1→R2 처리 |
|---|---:|---:|---:|---:|---|
| A 정적 | 23 | 25 | 25 | 0 | R1 A1~A23 전 항목 보존·재배치. A11은 자리표시자 존재 검사 → **렌더 후보 자리표시자 0개** 검사로 전환(지침), 템플릿 형태 검사 `A01` 분리, 가드 존재 `A24`·핀 위치 `A25` 신규 |
| B 게이트 | 19 | 28 | 28 | 0 | R1 B01~B10 동일(`B01~B10`), R1 B11~B17 → `B13~B19`, R1 B18·B19 → `B20·B21`; 신규 `B11·B12`(대소문자 변형 if-expression 통과 모델), `B22~B27`(대소문자·핀 불일치 Bash 차단), `B28`(미치환 템플릿 차단) |
| C 프로브 모델 | 14 | 14 | 14 | 0 | R1 C01~C14 ID·시나리오 그대로 유지 |
| D 결과 검증 | 18 | 56 | 56 | 0 | R1 D00~D17 전 항목 유지(`D00~D17`); N03 신규 `D18~D55` 38건 추가 |
| E 1회성 통제 | 0 | 28 | 28 | 0 | **N01 신규** `E01~E28` |
| F 패키지·출처 | 0 | 7 | 7 | 0 | **신규** `F01~F07` (03 문서, 08 표준 문구 원문, 05 diff, 02=R1 동일, R1 9/9 무수정, 원문 2종 해시, 도구 컴파일) |
| **합계** | **74** | **158** | **158** | **0** | R1 74건 기준 회귀 전부 유지 + 신규 84건 |

## 7. 잔여 미확인·HK 선행 항목 (변경 없음)

- `REPOSITORY_NUMERIC_ID`(저장소 실제 숫자 ID), `HK_NUMERIC_ID`(계정 숫자 ID 확정 — 후보 `348796223`), 기본 브랜치 `main` 확정(HK-E01).
- 최종 workflow 커밋 SHA(`expected_sha`), 등록 YAML SHA — 승인·등록 후 확정.
- HK-E02(권한·다른 쓰기자/설치 App·워크플로 목록·대기/실행 run 0), HK-E03(Free 플랜·포함 사용량 잔여 ≥65분 상당·$0 초과 차단 유효성), HK-E04(승인 후 등록·정책 유효 상태 재조회).
- 최종 HK 승인 카드 문안에 `03` §4(1회성 통제 절차·응답 불명/중복 처리)를 반영하는 일은 HK 승인 단계 문서 작업이다.
- 실제 GitHub hosted `ubuntu-24.04` runner 동작·실제 과금·실제 정책 적용은 여전히 `NOT_RUN`/`BLOCKED`이며, 합성 시험은 호스티드 런타임 검증이 아니다.

## 8. 봉인

- 민감정보 스캔: `07-FINAL-SENSITIVE-SCAN.json` — **`PASS_0_HITS`** (전 파일, 제외 2파일 사유 기록).
- 체크섬: `SHA256SUMS.txt` — 자기 제외, 전 파일, `sha256sum -c` 전 항목 OK.
- 로컬 산출물 폴더: `/workspace/downloads/iaas-dg3-probe-prep-r2-20270101/` — 원본 R1 폴더·원문 reply 파일 무수정, `/workspace/dart`·운영 DB·타 감사 산출물 접촉 0회, 네트워크 호출 0회.
