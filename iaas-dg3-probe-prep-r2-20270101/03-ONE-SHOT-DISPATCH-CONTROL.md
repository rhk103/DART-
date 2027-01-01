# 03 — DG-3 1회성 dispatch 통제 절차·상태머신 (DG3P-N01)

- 대응 지적: **DG3P-N01 (High / dispatch 차단)** — "단일 실행 통제가 동시성 통제에 머무름"
- 적용 대상: `IAAS-DG3-CAPABILITY-PROBE-01` / `probe_id = DG3-PROBE-001` / workflow `iaas-c1-capability-probe.yml`의 **HK 수동 `workflow_dispatch` 1회**
- 상태: **PREP CANDIDATE R2 / NOT AUTHORIZED / NOT EXECUTED** — GitHub 쓰기·워크플로 등록·dispatch·실행 0회
- 검증기: `tests/one_shot_dispatch_control.py` (stdlib 전용, 오프라인, 네트워크 0회)

> **경계 선언:** 이 통제는 **HK 단독 수동 절차 통제**이며 **서버 측 원자적 exactly-once 보장이 아닙니다**(not server-side exactly-once).
> `concurrency:` 는 동시 실행 수 제한이고, `github.run_attempt == 1` 은 같은 run의 재실행 제한이며, 고정 `probe_id` 는 입력값 제한입니다. 셋 다 **별개의 수동 dispatch 요청이 각각 최초 시도가 되는 것**을 막지 못합니다. 따라서 별도 DB·제품 실행 원장·외부 서비스 없이, **요청 전에 승인 레코드를 소비(REQUEST_ATTEMPTED)** 하는 로컬 JSON 레코드 + 절차 + 검증기로 1회성을 통제합니다.

---

## 1. 통제 원칙 (Astra v14.27 §DG3P-N01 최소 수정 요구 1~10 대응)

| # | 요구사항 | 이 패키지의 구현 |
|---:|---|---|
| 1 | HK만 유일한 dispatch 권한자임을 확인 | `pre_dispatch_check` evidence `hk_exclusive_dispatch_authority_confirmed` + People/권한 재확인(HK-E02) |
| 2 | 다른 쓰기 권한자·설치 App·자동 실행 경로 점검 | evidence `other_writers_or_installed_apps_absent` (collaborators·설치 App·다른 workflow 트리거·예약 실행 0) |
| 3 | `DG3-PROBE-001` 과거 사용 기록 및 현재 대기 실행 0건 확인 | evidence `prior_use_history == []` 및 `pending_or_running_runs == []` (비어 있지 않으면 BLOCKED) |
| 4 | HK 관리 승인 기록에 단일 요청 상태를 남김 | 로컬 승인 레코드(`control_version: iaas.dg3.one_shot_control.1`) + `events[]`에 `APPROVAL_RECORDED` |
| 5 | dispatch 요청 직전에 `REQUEST_ATTEMPTED` 상태로 전환 | `mark-requested` 명령으로 **요청 전송 전에** 상태 전이·`attempted: true`·`REQUEST_ATTEMPTED` 이벤트 기록 |
| 6 | 요청 전송 이후 성공·실패·응답 불명과 무관하게 자동 재요청 금지 | `REQUEST_ATTEMPTED` 이후 `APPROVED_NOT_ATTEMPTED`로 되돌리는 전이 없음. 재요청 전이는 상태머신에 정의되지 않음. `mark-requested` 재호출은 항상 거부. **자동 재요청 금지** |
| 7 | 반환된 실제 run ID를 승인 기록에 결속 | `reconcile`이 정확히 1개의 신규 일치 run을 관찰했을 때만 `RUN_BOUND` + `run_id` 기록 |
| 8 | 새로 생성된 run 및 pending 실행을 즉시 재조회 | dispatch 직후 관찰(observation)을 `reconcile`에 전달해 재조회 결과를 기록 |
| 9 | 중복 발견 시 추가 실행 차단·취소 및 사고 기록 | 신규 run 2건 이상 또는 불일치 run → `INCIDENT_BLOCKED` + `incidents[]`(`required_action: BLOCK_AND_CANCEL_ADDITIONAL_RUNS_AND_RECORD_INCIDENT`) |
| 10 | 종료 후 승인 권한을 재사용하지 않음 | `close` → `CLOSED`(terminal) — 재무장·재사용 전이 없음. 같은 `approval_id` 재사용 거부 |

---

## 2. 상태머신

### 2.1 상태 표

| 상태 | 의미 | dispatch 허용 |
|---|---|---|
| `APPROVED_NOT_ATTEMPTED` | HK 승인 기록됨, 아직 요청 시도 0회. 요청 전 점검(GO) 통과 시에만 사용 가능 | **예 (GO일 때만)** |
| `REQUEST_ATTEMPTED` | 요청 직전 소비 완료. 요청 전송/응답 대기 중. 요청 시도 1회 기록됨 | 아니오 |
| `RUN_BOUND` | 정확히 1개의 신규 run이 승인된 workflow path·commit·actor·event와 일치해 결속됨 | 아니오 |
| `ATTEMPT_UNCERTAIN` | 응답 불명 또는 SUCCESS 응답이지만 관찰 run 0건(이상). 자동 재요청 금지, 재조회만 가능 | 아니오 |
| `ATTEMPT_FAILED_CONFIRMED_NO_RUN` | 응답 FAILURE + 재조회 run 0건 확인. terminal — 재시도 없음 | 아니오 |
| `INCIDENT_BLOCKED` | 중복 run(2건 이상) 또는 불일치 run 발견. 추가 실행 차단·취소·사고 기록 필요 | 아니오 |
| `CLOSED` | 종료·증거 보존 완료. terminal — 승인 재사용 불가 | 아니오 |

### 2.2 전이 표

| 전이 | 함수 / CLI | 조건 | 결과 |
|---|---|---|---|
| 승인 기록 | 로컬 레코드 생성 | HK 승인 ② + AB-20 + 유효 창·핀 확정 | `APPROVED_NOT_ATTEMPTED` |
| 요청 전 점검 | `pre_dispatch_check` / `check` | 상태 `APPROVED_NOT_ATTEMPTED`, 요청 시도 증거 0, evidence 전항목 충족 | `GO` 또는 `BLOCKED`(사유 목록) |
| 승인 소비 | `mark_requested` / `mark-requested` | `dispatch_allowed(record) == True` | `REQUEST_ATTEMPTED` (1회만) |
| run 결속 | `reconcile_runs` / `reconcile` | 상태 `REQUEST_ATTEMPTED` 또는 `ATTEMPT_UNCERTAIN`, 신규 run 정확히 1건 + 일치 | `RUN_BOUND` |
| 응답 불명 | `reconcile_runs` | 신규 run 0건 + 응답 UNCERTAIN | `ATTEMPT_UNCERTAIN` (재요청 금지, 재조회만) |
| SUCCESS 응답인데 0건(이상) | `reconcile_runs` | 신규 run 0건 + 응답 SUCCESS | `INCIDENT_BLOCKED` (`SUCCESS_RESPONSE_WITH_NO_OBSERVED_RUN`) |
| 확정 실패 | `reconcile_runs` | 신규 run 0건 + 응답 FAILURE | `ATTEMPT_FAILED_CONFIRMED_NO_RUN` (terminal) |
| 중복·불일치 | `reconcile_runs` | 신규 run ≥ 2건 또는 1건이 불일치/기존 run | `INCIDENT_BLOCKED` + `incidents[]` |
| 종료 | `close_record` / `close` | 요청 시도 후(terminal 아님) | `CLOSED` (terminal, 재사용 불가) |

**금지된 전이(코드에 존재하지 않음):** 어떤 상태에서든 → `APPROVED_NOT_ATTEMPTED` 복귀, `REQUEST_ATTEMPTED` → `REQUEST_ATTEMPTED` 재진입, terminal/`CLOSED` → 재무장, `INCIDENT_BLOCKED` → `RUN_BOUND` 승격.

### 2.3 불변식 (검증기 `record_errors`·`dispatch_allowed`가 매 호출 확인)

1. `APPROVED_NOT_ATTEMPTED`는 `attempted == false`, `REQUEST_ATTEMPTED` 이벤트 0건, `terminal == false`, `run_id == null` 이어야 한다. 하나라도 어긋나면 변조로 보고 **BLOCKED**.
2. 그 외 모든 상태는 `attempted == true` 이고 `REQUEST_ATTEMPTED` 이벤트가 정확히 기록되어야 한다.
3. `dispatch_allowed(record)`는 **`APPROVED_NOT_ATTEMPTED` + 시도 증거 0 + terminal 아님**일 때만 `True`.
4. `RUN_BOUND`는 `run_id` 필수, `CLOSED`·`ATTEMPT_FAILED_CONFIRMED_NO_RUN`은 `terminal == true` 필수.

---

## 3. 요청 전 점검(`check`) evidence 계약

`pre_dispatch_check(record, evidence, now)`는 아래 중 하나라도 어긋나면 `BLOCKED`를 반환합니다(모두 HK-E01~E04 · 실제 조회 결과에서 채움).

| evidence 필드 | 요구값 | 불충족 blocker |
|---|---|---|
| `approval_id`, `probe_id` | 레코드·`DG3-PROBE-001`과 정확 일치 | `APPROVAL_ID_MISMATCH` / `PROBE_ID_MISMATCH` |
| `workflow_path` | `.github/workflows/iaas-c1-capability-probe.yml` | `WORKFLOW_PATH_MISMATCH` |
| `commit_sha` | 레코드의 `expected_commit_sha`(최종 workflow 커밋 40자리)와 일치 | `COMMIT_SHA_MISMATCH` |
| `hk_exclusive_dispatch_authority_confirmed` | `true` | `EXCLUSIVE_DISPATCH_AUTHORITY_UNCONFIRMED` |
| `other_writers_or_installed_apps_absent` | `true` | `OTHER_WRITER_OR_APP_PRESENT` |
| `prior_use_history` | `[]` (과거 사용 기록 0) | `PRIOR_USE_HISTORY_NONZERO` |
| `pending_or_running_runs` | `[]` (대기·실행 job 0) | `PENDING_OR_RUNNING_RUNS_PRESENT` |
| `effective_policy_verified` | `true` (임시 해제 후 유효 정책 재조회 일치) | `EFFECTIVE_POLICY_UNVERIFIED` |
| `cost_ceiling_confirmed` | `true` | `COST_CEILING_UNCONFIRMED` |
| `included_usage_remaining_minutes` | 정수 `>= 65` | `INCLUDED_USAGE_INSUFFICIENT` |
| `approval_window_start_utc` / `end_utc` + `now` | `start <= now < end` (UTC ISO-8601, timezone 필수) | `APPROVAL_WINDOW_INVALID` / `NOW_OUTSIDE_APPROVAL_WINDOW` |

레코드가 이미 `REQUEST_ATTEMPTED` 이상이면 같은 evidence라도 `STATE_NOT_ARMED:<state>` + `PRIOR_ATTEMPT_RECORDED`로 **BLOCKED**입니다.

---

## 4. 운영 절차 (HK 수행 순서)

### 4.1 승인·기록 (요청 전)

1. HK-E01~E03(저장소·계정·정책·비용·잔여 사용량)과 최종 후보 YAML·SHA 핀을 확인하고 승인 ② + AB-20 유효 창을 결정한다.
2. `tests/render_final_candidate.py`로 숫자 핀 2개(저장소 ID, HK 계정 ID)를 치환한 **최종 후보**(자리표시자 0개)를 만들고, 비활성 Actions 상태에서 신규 workflow 1개만 등록·커밋한다.
3. 최종 커밋 SHA·등록 YAML SHA를 확정하고, 1회성 승인 레코드 JSON을 만든다(`approval_id`는 HK가 이번 1회 전용으로 부여하는 요청 ID이며 재사용 금지, `expected_commit_sha`·`hk_actor_id`는 확정 숫자).
4. `check`를 실행한다: `python3 tests/one_shot_dispatch_control.py check --record rec.json --evidence ev.json --now <UTC>`. **`GO`가 아니면 dispatch하지 않는다.**

### 4.2 요청 직전 소비 — **요청 전송 전에 실행**

5. `python3 tests/one_shot_dispatch_control.py mark-requested --record rec.json --now <UTC>` 실행 → 출력된 레코드(`state: REQUEST_ATTEMPTED`)를 승인 기록으로 보존한다. 이 시점부터 승인은 **소비 완료**다.
6. 그 다음에 HK가 GitHub 화면에서 **단 한 번** `workflow_dispatch`를 보낸다(branch `main`, `probe_id=DG3-PROBE-001`, `expected_sha=<최종 커밋>`).
   - 응답이 성공으로 보여도, 실패로 보여도, 응답이 불명이어도 **두 번째 클릭·재요청을 하지 않는다(자동 재요청 금지).**

### 4.3 요청 직후 재조회·결속

7. 즉시 새 run과 pending 실행을 재조회한다. 관찰 결과를 `reconcile`에 전달한다:

```json
{
  "response_status": "SUCCESS | FAILURE | UNCERTAIN",
  "observed_new_runs": [
    {"run_id": "<숫자>", "event": "workflow_dispatch",
     "workflow_path": ".github/workflows/iaas-c1-capability-probe.yml",
     "head_sha": "<승인 커밋 40자리>", "actor_id": "<HK 숫자 ID>", "status": "queued|in_progress|completed"}
  ],
  "preexisting_run_ids": []
}
```

`python3 tests/one_shot_dispatch_control.py reconcile --record rec.json --observation obs.json --now <UTC>`

| 관찰 결과 | 전이 | 다음 행동 |
|---|---|---|
| 정확히 1건, workflow path·commit·actor·event 일치, 기존 run 아님 | `RUN_BOUND` | run ID를 승인 기록에 결속하고 모니터링 계속 |
| 2건 이상 신규 run | `INCIDENT_BLOCKED` (`DUPLICATE_RUN_DETECTED`) | 추가 실행 차단·취소 요청, 사고 기록, 실행 중단 |
| 1건이지만 path/commit/actor/event 불일치 또는 기존 run | `INCIDENT_BLOCKED` (`UNEXPECTED_RUN_DETECTED`) | 원인 조사·차단·사고 기록 |
| 0건 + 응답 UNCERTAIN | `ATTEMPT_UNCERTAIN` | **재요청 금지.** 재조회만 반복(사람이), 늦게 1건 일치 run이 보이면 `reconcile`로 `RUN_BOUND` |
| 0건 + 응답 SUCCESS | `INCIDENT_BLOCKED` (`SUCCESS_RESPONSE_WITH_NO_OBSERVED_RUN`) | 재요청 금지, 이상 조사·사고 기록 |
| 0건 + 응답 FAILURE | `ATTEMPT_FAILED_CONFIRMED_NO_RUN` (terminal) | 재시도 없음. 종료·기록 |

### 4.4 종료·원복

8. run 종료 후 즉시 조직 Actions 정책·hosted runner 차단을 원복하고, 원복 유효 상태를 재조회한다(Astra §12 단계 7).
9. 신규 workflow 파일만 제거하는 원복 커밋, 기존 4파일 SHA 재대조, 사용량·과금 재확인, run 원시 증거 보존.
10. `python3 tests/one_shot_dispatch_control.py close --record rec.json --now <UTC>` → `CLOSED`. 종료 후 이 `approval_id`는 재사용하지 않는다.

---

## 5. 레코드 JSON 형식

```json
{
  "control_version": "iaas.dg3.one_shot_control.1",
  "approval_unit": "IAAS-DG3-CAPABILITY-PROBE-01",
  "approval_id": "DG3-ONE-SHOT-001",
  "probe_id": "DG3-PROBE-001",
  "state": "APPROVED_NOT_ATTEMPTED",
  "attempted": false,
  "terminal": false,
  "run_id": null,
  "workflow_path": ".github/workflows/iaas-c1-capability-probe.yml",
  "expected_commit_sha": "<승인 커밋 40자리>",
  "hk_actor_id": "<HK 숫자 계정 ID>",
  "events": [{"ts": "<UTC ISO-8601>", "event": "APPROVAL_RECORDED"}],
  "incidents": []
}
```

- 레코드에는 비밀정보·토큰을 넣지 않는다(숫자 ID·커밋 SHA·시각·상태만).
- `events[]`는 append-only로 운용하고, 사본을 승인 기록·원시 증거와 함께 보존한다.

---

## 6. 한계와 잔여 위험 (숨기지 않음)

1. 이 통제는 **절차적 HK 단독 통제**다. 절차를 무시한 제2의 수동 클릭이나 다른 쓰기 권한자의 직접 API 호출을 GitHub 서버가 원자적으로 막아주지는 않는다. 따라서 evidence 항목 1·2(HK 단독 권한·다른 쓰기자/App 부재)와 dispatch 직전 재확인이 필수다.
2. `workflow_dispatch` API 자체는 여러 번 호출될 수 있고, `concurrency:`는 대기(pending) 후 순차 실행될 수 있다. 이 한계는 YAML만으로 제거할 수 없다. **정책이 기계적 exactly-once를 요구한다면 별도 통제가 확보되기 전까지 실행은 차단 상태여야 한다.**
3. 그러므로 이 문서는 "YAML이 1회성을 자체 강제한다"고 주장하지 않는다. YAML의 `run_attempt == 1` 게이트, Python의 `RETRY_FORBIDDEN` 검사, 그리고 이 HK 수동 통제 3층을 합쳐 **중복 실행 가능성을 운영 절차로 차단**한다.

---

## 7. N01 종료 기준 대응

| Astra 종료 기준 | 충족 증거 |
|---|---|
| 승인된 단일 실행 통제 방식이 최종 카드 및 실행 전 증거에 반영 | 이 문서 §1~§4 + `tests/one_shot_dispatch_control.py` + 회귀 시험 `E01~E28` (06 로그) |
| 실패·응답 불명 처리 절차가 실행 전 증거에 함께 반영 | §4.3 표(`ATTEMPT_UNCERTAIN`·`ATTEMPT_FAILED_CONFIRMED_NO_RUN`·`INCIDENT_BLOCKED`) + 시험 E16·E17·E20~E22 |
| 서버 측 exactly-once 보장으로 주장하지 않음 | 문서 머리말·§6 경계 선언 |
| 별도 제품 원장·DB·외부 서비스 생성 금지 | 로컬 JSON 레코드 파일 1개 + 로컬 CLI만 사용(네트워크 0회) |
