# 00 — IAAS DG-3 PREP R2.2 N01 최종 국소 보완 종합 보고 (`IAAS-DG3-PROBE-PREP-20270101-R2.2`)

| 항목 | 내용 |
|---|---|
| 케이스 | `IAAS-DG3-PROBE-PREP-20270101-R2.2` |
| 회신 대상 | Astra **Handover v14.29** (`IAAS-DG3-PROBE-PREP-20270101-R2.1` Round 2.1, **CONDITIONAL** — `DG3P-N01` PARTIAL 1건 / CLOSED 5건 / 실제 실행 BLOCKED) |
| 입력 원문 | `/workspace/iaas-interop/inbox/IAAS-DG3-PROBE-PREP-20270101-R2.1/reply-raw.txt` (`1,668줄`, sha256 `a093713d2ea9c6f07803e3494da1bef9fe85627d94ede4f346a2214d603be474`) |
| 선행 R2.1 패키지 | `/workspace/downloads/iaas-dg3-probe-prep-r2-1-20270101/` — **무수정 유지**(R2.1 `SHA256SUMS.txt` 14/14 재검증 OK, 시험 `F11`) |
| 선행 R2·R1 패키지 | 원본 그대로 무수정(`F08`·`F05`) |
| 상태 | **로컬 준비 후보 R2.2 / NOT AUTHORIZED / NOT EXECUTED** |
| 외부 동작 | GitHub 쓰기 **0회** · 워크플로 등록 **0회** · `workflow_dispatch` **0회** · `rhk103-iaas-lab` 쓰기/등록/실행 **0회** · 게시 **0회** |
| 경계 | `approval_issued: false` · `dg3_authorized: false` · `dg4/5/6: false` · `PRE_A: NOT_RUN` · `EXECUTION: BLOCKED` · `d03_mixed: false` · `iaas_only: true` |

---

## 1. 결론 요약

Astra v14.29가 남긴 **최종 잔여 1건(`DG3P-N01`, High / PRE_DISPATCH 차단 — 소비 시점의 실제 시각·최신 증거 결속)** 만 `R2.1_FINAL_TARGETED_DELTA` 권고대로 국소 수정하고, 오프라인 회귀·음성 대조 시험 **197/197 PASS (0 FAIL)** 로 재시험했습니다. **R2.1의 189건은 모두 유지**했고(R2.1→R2.2 인터페이스 변경에 맞춘 적응 외 삭제 0건), 이번 잔여 지적을 직접 재현·차단하는 신규 **8건**(`E43`·`E44`·`E44b`·`E45`·`E46`·`E47`, `F11`·`F12`)을 추가했습니다.

**이미 CLOSED된 5건(`DG3P-N02`·`DG3P-N03`·`M01`·`M02`·`M03`)과 `01-PROBE-WORKFLOW.yml`(`f6b8a609…`)·`02-PROBE-SCRIPT.py`(`e98e6351…`)·`04-RESULT-VALIDATOR.py`(`d1bd87d3…`)·`tests/dg3-capability-result.schema.json`(`e6318823…`)·`tests/render_final_candidate.py`(`2d888b14…`)·`tests/sensitive_scan.py`(`ce35910e…`)는 R2.1 바이트 그대로 무수정**입니다(`F12`).

| ID | R2.1 판정 | R2.2 처리 결과 | 산출물·증거 |
|---|---|---|---|
| `DG3P-N01` | PARTIAL (High) — 잔여: 소비 시점의 실제 시각 결속, 최신 증거 결속, 운영 `--now` 허용, HK 클릭 시점 | **잔여 보완 완료** — ① `mark-requested`가 잠금 획득·표식 확인·권위 레코드 재읽기 뒤 **잠금 내부에서** `--evidence` 파일을 재읽기하고 **잠금 내부에서** 실제 시스템 UTC를 읽어 GO 전체를 재검사 ② 운영 CLI `mark-requested`에서 `--now` **제거**(전달 시 argparse 오류 rc 2) ③ 표식 `consumed_at_utc`·`REQUEST_ATTEMPTED` 이벤트·결과 시각이 모두 같은 잠금 내부 검사 시각 ④ 읽기 전용 `click-check`/`pre_click_check`로 소비 후 실제 클릭 전 승인 창·조건 재확인(만료·변경 시 `CLICK_FORBIDDEN`, 표식 유지·재무장 금지) ⑤ R2.1 영속 표식·레코드 영속 설계 무변경 | `tests/one_shot_dispatch_control.py`, `03-ONE-SHOT-DISPATCH-CONTROL.md`, 시험 `E43`·`E44`·`E44b`·`E45`·`E46`·`E47` 신규 + `E12`·`E29~E42` 유지 |
| `DG3P-N02`·`N03`·`M01`·`M02`·`M03` | CLOSED | **무수정 유지** — 템플릿·스크립트·N03 검증기·스키마·렌더러·스캔 생성기 바이트 동일(`F12`), 스캔 매니페스트·표준 문구·diff 체계 R2.2에 재적용 | `F04`·`F08`·`F09`·`F11`·`F12`, `05-R2.1-TO-R2.2.diff`, `07-FINAL-SENSITIVE-SCAN.json` |
| 비차단 권고 R21-ADV01~03 | 권고(비차단) | R2.2 범위 아님 — 후속 백로그 유지. 실행 코드 변경 없음. R2.2 diff·문서는 행 수 메타데이터를 주장하지 않고 바이트 기준 sha256만 기록 | `05-R2.1-TO-R2.2.diff`, `08-REVIEW-REQUEST.md` |

---

## 2. `DG3P-N01` — 잔여: 소비 시점의 실제 시각·최신 증거 결속 (`R2.1_FINAL_TARGETED_DELTA`)

### 2.1 Astra v14.29 잔여 지적 (§4.1~§4.3)

1. `mark_requested()`의 `now_ts`가 **잠금 획득 전**(R2.1 433행)에 확정되어, 잠금/파일 처리 지연으로 승인 창이 지난 뒤에도 이전 시각으로 GO 재검사를 통과할 수 있음.
2. 실제 CLI `mark-requested`가 **`--now` 임의 입력을 허용**하고 운영 문서도 `--now <UTC>`를 전달하도록 안내함.
3. CLI가 evidence를 **잠금 전에 로드**해 전달하므로, 잠금 대기 중 evidence(비용·정책 등)가 바뀌어도 기존 객체로 검사할 수 있음.
4. 소비 성공 후 실제 HK 클릭 전 승인 창이 만료되거나 정책·비용 조건이 바뀌었을 때의 click-time 차단 절차가 없음.

### 2.2 R2.2 구현 (필수사항 A·B·C 매핑)

**필수사항 A — 실제 운영의 시각 지정 분리**

- 운영 CLI `mark-requested`에서 `--now` 옵션을 **제거**했습니다. `--now`를 넘기면 argparse가 `unrecognized arguments`로 거부(종료코드 2)하며 레코드·표식은 변하지 않습니다(`E45`). `mark-requested --help`에도 `--now`가 없습니다.
- 함수 `mark_requested(..., clock=None, now=None)`의 `clock`/`now`는 **in-process 합성 시험 전용**이며 운영 CLI는 전달하지 않습니다. CLI는 실제 시스템 UTC만 사용합니다.
- 시각은 **`flock(LOCK_EX)` 획득 → 표식 확인 → 권위 레코드 재읽기 → evidence 재읽기 뒤**에 확정합니다(`now_basis: SYSTEM_UTC_AFTER_LOCK`). 잠금 전에 시각을 계산하는 경로가 없습니다.
- 표식의 `consumed_at_utc`·`REQUEST_ATTEMPTED` 이벤트 `ts`·결과 `consumed_at_utc`가 모두 그 같은 검사 시각입니다(`E42`·`E46`).

**필수사항 B — 잠금 내부의 증거 확정**

- 운영 CLI는 evidence를 잠금 전에 로드하지 않고 **경로만** 전달합니다: `mark_requested(..., evidence_path=args.evidence)`. 함수는 잠금 안에서 파일을 `read_text` → `json.loads` → dict 확인 후 그 **최신 evidence**로 `pre_dispatch_check` 전체를 다시 평가합니다.
- 실패는 모두 표식 생성 전 `REFUSED`입니다: 읽기 실패 `EVIDENCE_READ_FAILED`, 파싱 실패 `EVIDENCE_UNPARSEABLE`, 비객체 `EVIDENCE_NOT_OBJECT`, 필수 키·조건·승인 창 불충족 `PREDISPATCH_NOT_GO_AT_CONSUMPTION`(+ blocker 목록).
- 잠금 대기 중 evidence가 바뀐 경우: 조건이 false로 바뀌면 거부(`E44` — cost/policy/usage 3종), 바뀌었지만 여전히 유효하면 **최신 evidence를 다시 검사해 1회 소비**하고 결과 `evidence_sha256`이 최신 파일 해시와 일치함을 확인(`E44b`).
- 결과에는 `evidence_source`(`EVIDENCE_FILE_REREAD_IN_LOCK` | `IN_PROCESS_SYNTHETIC`)와 `evidence_sha256`(실제 검사에 쓴 evidence의 canonical SHA-256)이 기록됩니다.

**필수사항 C — 실제 HK 클릭 시점**

- 읽기 전용 `pre_click_check` / CLI `click-check --record --evidence --marker-dir`를 추가했습니다. 소비된 `REQUEST_ATTEMPTED` 레코드 + 이 레코드 다이제스트에 결합된 소비 표식 PRESENT + 현재 evidence의 승인 창·비용·정책·사용량 조건이 실제 현재 UTC에서 모두 성립할 때만 `CLICK_PERMITTED`(rc 0, `dispatch_permitted: true`)를 반환합니다.
- 승인 창 만료(`NOW_OUTSIDE_APPROVAL_WINDOW`), 정책/비용/사용량 조건 악화, 표식 부재/손상, 미소비 레코드는 `CLICK_FORBIDDEN`(rc 1, `dispatch_permitted: false`, `rearmed: false`, `marker_retained: true`, `blockers`). 레코드·표식은 **일절 변경하지 않으며** 재무장·재요청을 허용하지 않습니다(`E47`). 운영 문서 §4.2 6항에 `CLICK_FORBIDDEN` 시 금지 행동(dispatch 금지·표식 유지·재무장 금지·사유 기록·HK 별도 재결정)을 명시했습니다.

**설계 무변경 확인**

- 소비 표식 파일명(`approval_id`만 결정)·`O_WRONLY|O_CREAT|O_EXCL`·`flock`·fsync·재읽기·레코드 원자적 교체·`closure` 등 R2.1 영속 설계는 변경하지 않았습니다(시험 `E29~E42`·`E47`, `F12`). 레코드 스키마·`control_version`(`iaas.dg3.one_shot_control.2`)·표식 스키마(`iaas.dg3.consumption_marker.1`)도 동일합니다.
- `pre_dispatch_check`는 내부적으로 evidence 조건 검사만 `_evidence_condition_blockers()`로 분리했으며 동작·blocker 문자열은 R2.1과 동일합니다(`E01~E11` 유지).

### 2.3 R2.2 신규 E 시험 (6건, E계층 48/48 PASS)

| 시험 | 확인 내용 |
|---|---|
| `E43` | 승인 창 내부에서 시작(`GO` at start)했으나 잠금 대기 중 창 만료 → 잠금 획득 후 실제 UTC로 `REFUSED(PREDISPATCH_NOT_GO_AT_CONSUMPTION)` + `NOW_OUTSIDE_APPROVAL_WINDOW`, 레코드 불변, 표식 0개 |
| `E44` | 잠금 대기 중 evidence 파일이 cost false / policy false / usage 64로 변경 → 각각 `REFUSED` + 해당 blocker, 표식 0개·레코드 불변 |
| `E44b` | 잠금 대기 중 evidence가 유효한 값(usage 65→90)으로 변경 → 잠금 내부 재읽기로 최신 evidence를 재검사해 1회 `REQUEST_ATTEMPTED_OK`, `evidence_sha256`이 최신 파일과 일치 |
| `E45` | 운영 `mark-requested`에 `--now` 전달 → argparse 오류 rc 2, 레코드·표식 무변경, `--help`에 `--now` 부재 |
| `E46` | 유효한 최신 증거 + 현재 시각 → 1회만 소비 성공, `now_basis: SYSTEM_UTC_AFTER_LOCK`, `consumed_at_utc`·이벤트 `ts`가 실행 전후 실측 구간 안의 실제 UTC, 2차 호출 거부, 표식 1개 |
| `E47` | click-time guard: (a) 직후 유효 → `CLICK_PERMITTED`·레코드 불변 (b) 소비 후 창 만료 → `CLICK_FORBIDDEN`·`rearmed:false`·`marker_retained:true`, 재소비 거부·`check` BLOCKED·표식 1개 유지 (c) 소비 후 정책 false → `CLICK_FORBIDDEN`+`EFFECTIVE_POLICY_UNVERIFIED` (d) 미소비 레코드·표식 부재·손상 표식 각각 `CLICK_FORBIDDEN`, CLI `--marker-dir` 누락 거부 |

> **R2.1 결함 재현 대조:** 같은 잠금 대기 시나리오(E43: 창 내부에서 시작 → 잠금 대기 중 창 만료)를 R2.1의 `tests/one_shot_dispatch_control.py`에 `--now <시작 시각>`으로 실행하면 `REQUEST_ATTEMPTED_OK`로 소비가 성공합니다(잠금 전 시각 재사용 결함 실재). R2.2의 같은 시나리오는 `REFUSED`입니다. 대조 실행 스크립트는 봉인 패키지 밖 `/workspace/dg3-r2_2-work/smoke_r22.py`에 있습니다.

---

## 3. 재시험 결과와 R2.1→R2.2 매핑 (`06-REGRESSION-TEST-LOG.txt`)

| 계층 | R1 | R2 | R2.1 | R2.2 | PASS | FAIL | R2.1→R2.2 처리 |
|---|---:|---:|---:|---:|---:|---:|---|
| A 정적 | 23 | 25 | 25 | 25 | 25 | 0 | R2.1 A01~A25 그대로 |
| B 게이트 | 19 | 28 | 28 | 28 | 28 | 0 | R2.1 B01~B28 그대로 |
| C 프로브 모델 | 14 | 14 | 14 | 14 | 14 | 0 | R2.1 C01~C14 그대로 |
| D 결과 검증 | 18 | 56 | 70 | 70 | 70 | 0 | R2.1 D00~D68 그대로 |
| E 1회성 통제 | 0 | 28 | 42 | 48 | 48 | 0 | E01~E28 그대로. E29~E42는 R2.2 운영 CLI 계약( `mark-requested` `--now` 없음, 실시간 창 evidence, `check` `--now` 생략)에 맞춰 같은 의미로 적응. `E43`·`E44`·`E44b`·`E45`·`E46`·`E47` 신규 6건 |
| F 패키지·출처 | 0 | 7 | 10 | 12 | 12 | 0 | F01·F02·F04·F05·F07~F09 그대로. F03 = R2.1→R2.2 diff로 적응, F06 = v14.29 원문 핀 추가, F10 = R2.2 경계 표기로 적응. `F11`(R2.1 원본 14/14 무수정)·`F12`(R2.1 CLOSED 산출물 6파일 바이트 동일) 신규 2건 |
| **합계** | **74** | **158** | **189** | **197** | **197** | **0** | R2.1 189건 전부 유지 + 신규 8건 |

- R2.2 신규 **8건** = E 6건(`E43`·`E44`·`E44b`·`E45`·`E46`·`E47`) + F 2건(`F11`·`F12`). `E44b`는 Astra 권고 4건에 포함되지 않은 추가 양성 회귀(최신 evidence 재검사 경로 확인)입니다.
- `tests/r2_regression_harness.py`는 로컬 호스트를 GitHub hosted runner로 간주하지 않으며, 네트워크 호출·GitHub 쓰기·워크플로 등록·dispatch를 전혀 수행하지 않습니다. `E43`·`E44`·`E44b`·`E47`의 잠금 대기·창 만료 시험은 실제 시스템 시계로 진행하며 각 1~3초 대기만 사용합니다.

---

## 4. 잔여 미확인·HK 선행 항목 (R2.1과 동일, 변경 없음)

- `REPOSITORY_NUMERIC_ID`(저장소 실제 숫자 ID), `HK_NUMERIC_ID`(계정 숫자 ID 확정 — 후보 `348796223`), 기본 브랜치 `main` 확정(HK-E01).
- 최종 workflow 커밋 SHA(`expected_sha`), 등록 YAML SHA — 승인·등록 후 확정.
- HK-E02(권한·다른 쓰기자/설치 App·워크플로 목록·대기/실행 run 0), HK-E03(Free 플랜·포함 사용량 잔여 ≥65분 상당·$0 초과 차단 유효성), HK-E04(승인 후 등록·정책 유효 상태 재조회).
- 실제 GitHub hosted `ubuntu-24.04` runner 동작·실제 과금·실제 정책 적용은 여전히 `NOT_RUN`/`BLOCKED`이며, 합성 시험은 호스티드 런타임 검증이 아니다.
- 소비 표식·레코드 영속은 로컬 파일 시스템 원자성에 의존한다. 표식 디렉터리의 임의 삭제·이동·재생성 금지는 운영 규칙이다(문서 §2.4·§6).
- 소비 성공과 HK 클릭 사이의 시간 차는 `click-check` 규칙으로 통제하지만, HK가 그 규칙을 무시하고 클릭하는 것 자체를 로컬 코드가 막지는 못한다(문서 §6-5 — HK 수동 절차 통제 한계).

## 5. 봉인

- 변경 diff: `05-R2.1-TO-R2.2.diff` — R2.1 ↔ R2.2 변경 3파일(`03-ONE-SHOT-DISPATCH-CONTROL.md`, `tests/one_shot_dispatch_control.py`, `tests/r2_regression_harness.py`) unified diff + 무변경 6파일 sha256 핀 기록. 행 수 메타데이터는 주장하지 않음.
- 민감정보 스캔: `07-FINAL-SENSITIVE-SCAN.json` — **`PASS_0_HITS`** (전 파일, 제외 2파일 사유 기록).
- 체크섬: `SHA256SUMS.txt` — 자기 제외, 전 파일(14항목), `sha256sum -c` 전 항목 OK.
- 로컬 산출물 폴더: `/workspace/downloads/iaas-dg3-probe-prep-r2-2-20270101/` — 원본 R2.1·R2·R1 폴더·원문 reply 파일 무수정, `/workspace/dart`·운영 DB·타 감사 산출물 접촉 0회, 네트워크 호출 0회.
