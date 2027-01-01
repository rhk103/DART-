# 03 — DG-3 1회성 dispatch 통제 절차·상태머신 (DG3P-N01, R2.2)

- 대응 지적: **DG3P-N01 (High / dispatch 차단)** — R2 잔여: ① 승인 소비가 파일에 영속되지 않음(동일 원본 파일 재호출 시 재소비 가능) ② `mark-requested`가 소비 시점의 최신 GO 증거를 재검증하지 않음 ③ 미확정 상태를 종료할 때 결론·미해결 여부를 보존하지 않음. **R2.2 잔여(Astra v14.29 §4.3)**: ④ 승인 판단 시각과 evidence가 잠금 획득 **전에** 확정돼 잠금 대기 중 만료·변경을 반영하지 못함 ⑤ 운영 `mark-requested`에 임의 `--now` 허용 ⑥ 소비 성공 후 실제 HK 클릭 전 승인 창 만료·조건 변경 시 click-time 차단 절차 부재
- 적용 대상: `IAAS-DG3-CAPABILITY-PROBE-01` / `probe_id = DG3-PROBE-001` / workflow `iaas-c1-capability-probe.yml`의 **HK 수동 `workflow_dispatch` 1회**
- 상태: **PREP CANDIDATE R2.2 / NOT AUTHORIZED / NOT EXECUTED** — GitHub 쓰기·워크플로 등록·dispatch·실행 0회
- 검증기: `tests/one_shot_dispatch_control.py` (stdlib 전용, 오프라인, 네트워크 0회, 레코드 버전 `iaas.dg3.one_shot_control.2`)

> **경계 선언:** 이 통제는 **HK 단독 수동 절차 통제**이며 **서버 측 원자적 exactly-once 보장이 아닙니다**(not server-side exactly-once).
> `concurrency:` 는 동시 실행 수 제한이고, `github.run_attempt == 1` 은 같은 run의 재실행 제한이며, 고정 `probe_id` 는 입력값 제한입니다. 셋 다 **별개의 수동 dispatch 요청이 각각 최초 시도가 되는 것**을 막지 못합니다. 따라서 별도 DB·제품 실행 원장·외부 서비스 없이, **로컬 승인 레코드 파일 + 승인 ID 전용 영속 소비 표식(consumption marker) + 절차 + 검증기**로 1회성을 통제합니다.

---

## 1. 통제 원칙 (Astra v14.27 §DG3P-N01 요구 1~10 + v14.28 R2.1 required actions 대응)

| # | 요구사항 | 이 패키지의 구현 |
|---:|---|---|
| 1 | HK만 유일한 dispatch 권한자임을 확인 | `pre_dispatch_check` evidence `hk_exclusive_dispatch_authority_confirmed` + People/권한 재확인(HK-E02) |
| 2 | 다른 쓰기 권한자·설치 App·자동 실행 경로 점검 | evidence `other_writers_or_installed_apps_absent` (collaborators·설치 App·다른 workflow 트리거·예약 실행 0) |
| 3 | `DG3-PROBE-001` 과거 사용 기록 및 현재 대기 실행 0건 확인 | evidence `prior_use_history == []` 및 `pending_or_running_runs == []` (비어 있지 않으면 BLOCKED) |
| 4 | HK 관리 승인 기록에 단일 요청 상태를 남김 | 로컬 승인 레코드(`control_version: iaas.dg3.one_shot_control.2`) + `events[]`에 `APPROVAL_RECORDED` |
| 5 | dispatch 요청 직전에 `REQUEST_ATTEMPTED` 상태로 전환 | `mark-requested` 명령이 **요청 전송 전에** 잠금 → 디스크 레코드 재조회 → **잠금 내부** evidence 파일 재읽기 → **잠금 내부** 실제 UTC 확정 → 소비 시점 GO 재검증 → **배타적 소비 표식 생성·fsync·재읽기** → **레코드 원자적 영속·재읽기** 후에만 `REQUEST_ATTEMPTED_OK` 반환 (R2.2) |
| 6 | 요청 전송 이후 성공·실패·응답 불명과 무관하게 자동 재요청 금지 | `REQUEST_ATTEMPTED` 이후 `APPROVED_NOT_ATTEMPTED`로 되돌리는 전이 없음. 재요청 전이는 상태머신에 정의되지 않음. `mark-requested` 재호출은 항상 거부. **자동 재요청 금지** |
| 7 | 반환된 실제 run ID를 승인 기록에 결속 | `reconcile`이 정확히 1개의 신규 일치 run을 관찰했을 때만 `RUN_BOUND` + `run_id` 기록, 레코드 파일에 영속 |
| 8 | 새로 생성된 run 및 pending 실행을 즉시 재조회 | dispatch 직후 관찰(observation)을 `reconcile`에 전달해 재조회 결과를 기록 |
| 9 | 중복 발견 시 추가 실행 차단·취소 및 사고 기록 | 신규 run 2건 이상 또는 불일치 run → `INCIDENT_BLOCKED` + `incidents[]`(`required_action: BLOCK_AND_CANCEL_ADDITIONAL_RUNS_AND_RECORD_INCIDENT`) |
| 10 | 종료 후 승인 권한을 재사용하지 않음 | `close` → `CLOSED`(terminal) — 재무장·재사용 전이 없음. 같은 `approval_id` 재사용은 소비 표식이 전 경로에서 차단 |

### 1.1 R2.1 잔여 지적 대응 요약 (Astra v14.28 §3.5 required actions)

| Astra required action | R2.1 구현 | 회귀 시험 |
|---|---|---|
| 승인 ID 전용 배타적 영속 소비 표식(또는 동등한 단일 권위 레코드) | HK 관리 디렉터리의 `consumed-<sha256(approval_id)[:32]>.json`(방식 A) + 권위 레코드 파일 원자적 갱신(방식 B의 재조회·재읽기까지 결합) | E12·E29·E42 |
| 소비 시점 최신 승인 유효 창·dispatch 증거 재검증 | `mark-requested --evidence` 필수, 소비 시점에 `pre_dispatch_check` 전체를 다시 GO 통과해야만 소비 | E33·E34·E41 |
| 영속·동기화·재읽기 불확실 시 dispatch 거부 | 잠금/표식 생성/fsync/재읽기/레코드 영속 중 어느 하나라도 실패하면 `REFUSED` 또는 `PERSISTENCE_UNCERTAIN`(성공 미보고), 표식은 보존 | E32 |
| 이전 사본 재사용 금지 | 표식은 `approval_id`만으로 결정 — 어떤 사본(원본 파일·이전 백업·동시 복사)도 재소비 불가, `check --marker-dir`도 `CONSUMPTION_MARKER_EXISTS`로 BLOCKED | E30·E35 |
| 반복 CLI·동시 소비·영속 실패·응답 불명 시험 | E29·E31·E32·E35 | E29~E35 |
| 미해결 상태 종료 시 실제 결론·미확인 상태 보존 | `close_record`가 `closure{prior_state, conclusion, unresolved, closure_reason}`와 CLOSED 이벤트에 결론·미해결 여부를 기록. 미해결 종료는 전이명 `CLOSED_UNRESOLVED` | E23·E36·E37·E38 |

### 1.2 R2.2 잔여 지적 대응 요약 (Astra v14.29 §4.3 required actions)

| Astra required action (v14.29) | R2.2 구현 | 회귀 시험 |
|---|---|---|
| 잠금 획득 **후** 운영 소비 시각 확정 | `mark_requested`는 `flock(LOCK_EX)` 획득 → 표식 확인 → 권위 레코드 재읽기 → **evidence 재읽기** → **그 시점의 실제 시스템 UTC**(`_utc_now()`) → `pre_dispatch_check` 순서로만 시각을 확정한다. 시각을 잠금 전에 계산하는 경로가 없다 | E43·E46 |
| 잠금 내부에서 현재 evidence 파일 재읽기, 읽기·파싱·비객체·필수 키·조건 실패는 fail-closed | 운영 CLI `mark-requested`는 evidence **경로만** 전달한다(잠금 전 사전 로드 없음). 잠금 내부에서 `--evidence` 파일을 재읽기·파싱해 그 최신 evidence로 `pre_dispatch_check` 전체를 재평가한다. 읽기 실패 `EVIDENCE_READ_FAILED`·파싱 실패 `EVIDENCE_UNPARSEABLE`·비객체 `EVIDENCE_NOT_OBJECT`·필수 키/조건 불충족 `PREDISPATCH_NOT_GO_AT_CONSUMPTION` 모두 표식 생성 전 `REFUSED` | E44·E46·E34 |
| 운영 소비는 실제 현재 UTC, 합성 시계 주입은 시험 내부로 한정 | 운영 CLI `mark-requested`에서 `--now` 옵션을 **제거**했다(전달 시 argparse 오류 rc≠0, 레코드·표식 무변경). 함수 `mark_requested`의 `clock=`/`now=`는 in-process 시험 전용이며 CLI는 전달하지 않는다. 결과 `now_basis`는 운영 `SYSTEM_UTC_AFTER_LOCK`, 시험 `SYNTHETIC_CLOCK` | E45·E46·E12 |
| 실제 표식 `consumed_at_utc`도 해당 검사 시각 사용 | 표식 `consumed_at_utc`·`REQUEST_ATTEMPTED` 이벤트 `ts`·결과 `consumed_at_utc`가 모두 같은 잠금 내부 검사 시각이다 | E46·E42 |
| 기존 영속 표식·레코드 영속 설계 유지 | 표식 파일명(`approval_id`만 결정)·`O_EXCL`·`flock`·fsync·재읽기·원자적 레코드 교체·`closure`는 R2.1 바이트 그대로 | E29~E42, F12 |
| 소비 성공 후 실제 HK 클릭 전 승인 창 만료·조건 변경 시 dispatch 금지·표식 유지·재무장 금지 | 읽기 전용 `click-check` / `pre_click_check`: 소비된 `REQUEST_ATTEMPTED` 레코드 + 이 레코드에 결합된 소비 표식 + 현재 evidence·실제 UTC GO 조건이 모두 성립할 때만 `CLICK_PERMITTED`. 창 만료·정책/비용/사용량 변경·표식 부재/손상은 `CLICK_FORBIDDEN`(사유 목록). 레코드·표식 무변경(`rearmed:false`, `marker_retained:true`) | E47 |

---

## 2. 상태머신

### 2.1 상태 표

| 상태 | 의미 | dispatch 허용 |
|---|---|---|
| `APPROVED_NOT_ATTEMPTED` | HK 승인 기록됨, 아직 요청 시도 0회. 요청 전 점검(GO) 통과 + 소비 표식 부재 시에만 소비 가능 | **예 (GO일 때만)** |
| `REQUEST_ATTEMPTED` | 요청 직전 소비 완료(표식 + 레코드 영속). 요청 전송/응답 대기 중. 요청 시도 1회 기록됨 | 아니오 |
| `RUN_BOUND` | 정확히 1개의 신규 run이 승인된 workflow path·commit·actor·event와 일치해 결속됨 | 아니오 |
| `ATTEMPT_UNCERTAIN` | 응답 불명 또는 SUCCESS 응답이지만 관찰 run 0건(이상). 자동 재요청 금지, 재조회만 가능 | 아니오 |
| `ATTEMPT_FAILED_CONFIRMED_NO_RUN` | 응답 FAILURE + 재조회 run 0건 확인. terminal — 재시도 없음 | 아니오 |
| `INCIDENT_BLOCKED` | 중복 run(2건 이상) 또는 불일치 run 발견. 추가 실행 차단·취소·사고 기록 필요 | 아니오 |
| `CLOSED` | 종료·증거 보존 완료. terminal — 승인 재사용 불가 | 아니오 |

### 2.2 전이 표

| 전이 | 함수 / CLI | 조건 | 결과 |
|---|---|---|---|
| 승인 기록 | 로컬 레코드 파일 생성 | HK 승인 ② + AB-20 + 유효 창·핀 확정 | `APPROVED_NOT_ATTEMPTED` |
| 요청 전 점검 | `pre_dispatch_check` / `check` | 상태 `APPROVED_NOT_ATTEMPTED`, 요청 시도 증거 0, evidence 전항목 충족, (지정 시) 표식 부재·표식 저장소 사용 가능 | `GO` 또는 `BLOCKED`(사유 목록) |
| 승인 소비 | `mark_requested` / `mark-requested` | `dispatch_allowed(record)` + 레코드 파일 일치 + **잠금 내부 evidence 재읽기·실제 UTC 확정** + 소비 시점 GO + 표식 배타 생성·fsync·재읽기 + 레코드 원자적 영속·재읽기 | `REQUEST_ATTEMPTED` (승인 ID당 1회만) |
| 클릭 직전 확인 | `pre_click_check` / `click-check` | 소비된 `REQUEST_ATTEMPTED` 레코드 + 이 레코드에 결합된 표식 PRESENT + 현재 evidence와 실제 UTC가 승인 창·GO 조건 충족 | `CLICK_PERMITTED` 또는 `CLICK_FORBIDDEN`(읽기 전용, 레코드·표식 무변경) |
| run 결속 | `reconcile_runs` / `reconcile` | 상태 `REQUEST_ATTEMPTED` 또는 `ATTEMPT_UNCERTAIN`, 신규 run 정확히 1건 + 일치 | `RUN_BOUND` |
| 응답 불명 | `reconcile_runs` | 신규 run 0건 + 응답 UNCERTAIN | `ATTEMPT_UNCERTAIN` (재요청 금지, 재조회만) |
| SUCCESS 응답인데 0건(이상) | `reconcile_runs` | 신규 run 0건 + 응답 SUCCESS | `INCIDENT_BLOCKED` (`SUCCESS_RESPONSE_WITH_NO_OBSERVED_RUN`) |
| 확정 실패 | `reconcile_runs` | 신규 run 0건 + 응답 FAILURE | `ATTEMPT_FAILED_CONFIRMED_NO_RUN` (terminal) |
| 중복·불일치 | `reconcile_runs` | 신규 run ≥ 2건 또는 1건이 불일치/기존 run | `INCIDENT_BLOCKED` + `incidents[]` |
| 종료 | `close_record` / `close` | 요청 시도 후(terminal 아님) | `CLOSED`(확정 결론) 또는 `CLOSED_UNRESOLVED`(미해결 보존), terminal, 재사용 불가 |

**금지된 전이(코드에 존재하지 않음):** 어떤 상태에서든 → `APPROVED_NOT_ATTEMPTED` 복귀, `REQUEST_ATTEMPTED` → `REQUEST_ATTEMPTED` 재진입, terminal/`CLOSED` → 재무장, `INCIDENT_BLOCKED` → `RUN_BOUND` 승격, 소비 표식 삭제·재생성.

### 2.3 불변식 (검증기 `record_errors`·`dispatch_allowed`가 매 호출 확인)

1. `APPROVED_NOT_ATTEMPTED`는 `attempted == false`, `REQUEST_ATTEMPTED` 이벤트 0건, `terminal == false`, `run_id == null` 이어야 한다. 하나라도 어긋나면 변조로 보고 **BLOCKED**.
2. 그 외 모든 상태는 `attempted == true` 이고 `REQUEST_ATTEMPTED` 이벤트가 정확히 기록되어야 한다.
3. `dispatch_allowed(record)`는 **`APPROVED_NOT_ATTEMPTED` + 시도 증거 0 + terminal 아님 + 오류 없음**일 때만 `True`.
4. `RUN_BOUND`는 `run_id` 필수, `CLOSED`·`ATTEMPT_FAILED_CONFIRMED_NO_RUN`은 `terminal == true` 필수, `REQUEST_ATTEMPTED`·`RUN_BOUND`·`ATTEMPT_UNCERTAIN`·`INCIDENT_BLOCKED`는 `terminal == false` 필수.
5. `CLOSED`는 `closure{prior_state, conclusion, unresolved, approval_reusable:false}` 필수. `prior_state`가 `REQUEST_ATTEMPTED`·`ATTEMPT_UNCERTAIN`·`INCIDENT_BLOCKED`이면 `unresolved == true` 강제(다운그레이드 거부), `RUN_BOUND`·`ATTEMPT_FAILED_CONFIRMED_NO_RUN`이면 `unresolved == false`. 비-CLOSED 레코드에 `closure`가 있으면 오류.

### 2.4 영속 소비 표식 (consumption marker, R2.1 핵심)

- **위치**: `--marker-dir`로 지정하는 HK 관리 디렉터리(권장: 승인 레코드와 같은 HK 전용 로컬 디렉터리의 `consumption-markers/`).
- **파일명**: `consumed-<sha256(approval_id)[:32]>.json` — **`approval_id`만으로 결정**. 레코드 파일 경로·사본 위치와 무관하게 같은 승인 ID는 항상 같은 표식 위치를 쓴다.
- **직렬화 잠금**: `<marker-dir>/.consume.lock`에 `fcntl.flock(LOCK_EX)`. 잠금 획득 실패·디렉터리 사용 불가는 `REFUSED(CONSUMPTION_PERSISTENCE_FAILED / CONSUMPTION_LOCK_FAILED)`.
- **시각·증거 결속(R2.2)**: 잠금 획득 → 표식 확인 → 권위 레코드 재읽기 **이후**에 ① `--evidence` 파일을 재읽기·파싱하고 ② 실제 시스템 UTC(`SYSTEM_UTC_AFTER_LOCK`)를 읽어 ③ `pre_dispatch_check` 전체를 GO로 통과해야 한다. 표식의 `consumed_at_utc`는 이 검사 시각이다. 잠금 대기 중 승인 창이 만료되거나 evidence가 변경되면 `REFUSED(PREDISPATCH_NOT_GO_AT_CONSUMPTION)`이며 표식은 생성되지 않는다.
- **배타 생성**: `os.open(marker, O_WRONLY|O_CREAT|O_EXCL, 0600)` — 원자적으로 **단 하나의 호출만** 성공. 이미 존재하면 `REFUSED(APPROVAL_ALREADY_CONSUMED)`.
- **내용**: `schema(iaas.dg3.consumption_marker.1)`, `consumption_mode(DURABLE_MARKER_V1)`, `approval_id`, `approval_unit`, `probe_id`, `consumed_at_utc`, `actor`, `record_file_name`, `record_sha256_before`, `record_sha256_after`. 비밀정보 없음.
- **동기화·재읽기**: 표식 파일 write → `fsync(fd)` → 디렉터리 `fsync` → 파일 재읽기 바이트 일치 확인. 하나라도 실패하면 `PERSISTENCE_UNCERTAIN`(성공 미보고), 표식은 **보존**한다(자동 삭제·재무장 금지).
- **레코드 영속**: 소비된 레코드는 같은 디렉터리 임시 파일(`.<name>.tmp.<pid>`)에 쓰고 `fsync` → `os.replace` → 디렉터리 `fsync` → 재읽기 파싱 일치 확인. 실패하면 `PERSISTENCE_UNCERTAIN(RECORD_PERSIST_FAILED_MARKER_RETAINED)` — 표식이 이미 있으므로 이후 모든 소비·GO가 차단된다.
- **손상 처리(fail-closed)**: 표식이 심링크이거나, 읽을 수 없거나, JSON 파싱 불가이거나, `schema`/`approval_id`/필드 형식이 맞지 않으면 `CORRUPT` — `check`는 `BLOCKED(CONSUMPTION_MARKER_CORRUPT)`, `mark-requested`는 `REFUSED(CONSUMPTION_MARKER_CORRUPT)`. **절대 부재로 간주하지 않는다.**
- **삭제 금지**: 표식은 임의로 삭제·이름변경·재생성하지 않는다. 표식이 있는 한 같은 `approval_id`는 영구히 소비 불가다.

---

## 3. 요청 전 점검(`check`) evidence 계약

`pre_dispatch_check(record, evidence, now[, marker_dir])`는 아래 중 하나라도 어긋나면 `BLOCKED`를 반환합니다(모두 HK-E01~E04 · 실제 조회 결과에서 채움).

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
| (R2.1) `marker_dir` 지정 시 | 표식 저장소가 존재하는 쓰기 가능 디렉터리이고 `approval_id` 표식이 없음 | `CONSUMPTION_STORE_UNUSABLE` / `CONSUMPTION_MARKER_EXISTS` / `CONSUMPTION_MARKER_CORRUPT` |

레코드가 이미 `REQUEST_ATTEMPTED` 이상이면 같은 evidence라도 `STATE_NOT_ARMED:<state>` + `PRIOR_ATTEMPT_RECORDED`로 **BLOCKED**입니다. **같은 evidence로 소비(`mark-requested`)가 호출되면 잠금 내부에서 다시 읽은 최신 evidence와 잠금 내부의 실제 현재 UTC로 이 표 전체를 다시 평가해 GO가 아니면 `REFUSED(PREDISPATCH_NOT_GO_AT_CONSUMPTION)`** 입니다(R2.2, E33·E34·E43·E44).

### 3.1 R2.2 소비 경로의 시각·증거 계약

- 운영 `mark-requested` CLI는 `--now` 옵션을 받지 않습니다(전달 시 argparse 오류 rc 2, 레코드·표식 무변경).
- 운영 CLI는 evidence를 잠금 전에 로드하지 않습니다. `--evidence` **경로**만 `mark_requested(..., evidence_path=...)`에 전달하고, 함수가 잠금 획득·표식 확인·권위 레코드 재읽기 뒤에 파일을 재읽기합니다.
- 읽기 실패 `REFUSED(EVIDENCE_READ_FAILED)`, JSON 파싱 실패 `REFUSED(EVIDENCE_UNPARSEABLE)`, 객체 아님 `REFUSED(EVIDENCE_NOT_OBJECT)`, 필수 키/조건/승인 창 불충족 `REFUSED(PREDISPATCH_NOT_GO_AT_CONSUMPTION)` — 모두 표식 생성 전에 거부됩니다.
- `pre_dispatch_check`의 `now` 인자와 `mark_requested`의 `clock=`/`now=` 인자는 **in-process 합성 시험 전용**입니다. CLI `check`·`reconcile`·`close`의 `--now` 역시 합성 시험 전용이며, 운영 HK 호출은 생략해 실제 시스템 UTC를 기록합니다(`mark-requested`에는 해당 옵션 자체가 없음).
- 소비 성공 결과에는 `consumed_at_utc`, `now_basis`(`SYSTEM_UTC_AFTER_LOCK` | `SYNTHETIC_CLOCK`), `evidence_source`(`EVIDENCE_FILE_REREAD_IN_LOCK` | `IN_PROCESS_SYNTHETIC`), `evidence_sha256`(실제 검사에 쓴 evidence의 canonical SHA-256)이 기록됩니다.

---

## 4. 운영 절차 (HK 수행 순서)

### 4.0 준비 (요청 전)

- HK 전용 로컬 디렉터리에 권위 레코드 파일 1개(`rec.json`)와 **표식 디렉터리**(`DG3_MARKER_DIR`, 예: 같은 디렉터리의 `consumption-markers/`)를 둔다. 표식 디렉터리는 비어 있고 쓰기 가능해야 한다.
- 이전 사본(`rec.json.bak` 등)은 운영 입력으로 쓰지 않는다(표식이 있어도 차단되지만, 권위 레코드는 `rec.json` 하나만 쓴다).

### 4.1 승인·기록 (요청 전)

1. HK-E01~E03(저장소·계정·정책·비용·잔여 사용량)과 최종 후보 YAML·SHA 핀을 확인하고 승인 ② + AB-20 유효 창을 결정한다.
2. `tests/render_final_candidate.py`로 숫자 핀 2개(저장소 ID, HK 계정 ID)를 치환한 **최종 후보**(자리표시자 0개, 검토 템플릿 SHA 일치, 4개 핀 위치 외 변경 0줄)를 만들고, 비활성 Actions 상태에서 신규 workflow 1개만 등록·커밋한다.
3. 최종 커밋 SHA·등록 YAML SHA를 확정하고, 1회성 승인 레코드 JSON(`rec.json`)을 만든다(`approval_id`는 HK가 이번 1회 전용으로 부여하는 요청 ID이며 재사용 금지, `expected_commit_sha`·`hk_actor_id`는 확정 숫자, `closure: null`).
4. `check`를 실행한다: `python3 tests/one_shot_dispatch_control.py check --record rec.json --evidence ev.json --marker-dir "$DG3_MARKER_DIR"`. (`--now` 없이 실제 시스템 UTC 사용 — `GO`가 아니면 dispatch하지 않는다.)

### 4.2 요청 직전 소비 — **요청 전송 전에 실행 (R2.2 잠금 내부 시각·증거 결속)**

5. `python3 tests/one_shot_dispatch_control.py mark-requested --record rec.json --evidence ev.json --marker-dir "$DG3_MARKER_DIR"` 를 실행한다. **`--now` 옵션은 없다.**
   - 이 명령은 표식 저장소 잠금을 얻은 뒤, 잠금 안에서 `ev.json`을 다시 읽고 실제 시스템 UTC를 읽어 GO 전체를 재검사한 다음에만 표식을 만들고 레코드를 영속한다. 승인 창이 잠금 대기 중 만료되거나 `ev.json`의 조건이 바뀌면 `REFUSED(PREDISPATCH_NOT_GO_AT_CONSUMPTION)`로 끝난다.
   - **종료코드 0 + `result.transition == "REQUEST_ATTEMPTED_OK"`** 인 경우에만 소비 성공이다. 이때 표식 파일이 생성되고 `rec.json`이 원자적으로 `REQUEST_ATTEMPTED`로 갱신(재읽기 확인)돼 있다. 결과의 `consumed_at_utc`가 실제 검사 시각, `now_basis`가 `SYSTEM_UTC_AFTER_LOCK`임을 확인한다.
   - 종료코드 ≠ 0 (`REFUSED` 또는 `PERSISTENCE_UNCERTAIN`) 이면 **dispatch하지 않는다.** 표식이 생겼을 수 있으면 그대로 보존하며, 삭제·재시도·재무장하지 않고 HK가 원인을 조사한다.
6. **HK 클릭 직전 확인 — 클릭 바로 직전에 실행(R2.2)**: `python3 tests/one_shot_dispatch_control.py click-check --record rec.json --evidence ev.json --marker-dir "$DG3_MARKER_DIR"`
   - **종료코드 0 + `verdict == "CLICK_PERMITTED"` + `dispatch_permitted == true`** 일 때만 GitHub 화면에서 **단 한 번** `workflow_dispatch`를 보낸다(branch `main`, `probe_id=DG3-PROBE-001`, `expected_sha=<최종 커밋>`).
   - 소비 시각(`consumed_at_utc`)부터 실제 클릭까지 시간 차가 있으므로, 클릭 직전 이 확인이 **승인 창이 아직 유효하고 현재 evidence의 정책·비용·사용량 조건이 그대로이며 표식이 이 레코드에 결합돼 PRESENT임**을 다시 확인한다. 임의 시각 주입은 없다(실제 시스템 UTC).
   - **`CLICK_FORBIDDEN` (종료코드 1) 이면 dispatch하지 않는다.** 기존 소비 표식은 유지하고, 승인을 재무장·재요청하지 않으며, 상태(`REQUEST_ATTEMPTED`)와 사유(`blockers` — 예: `NOW_OUTSIDE_APPROVAL_WINDOW`, `EFFECTIVE_POLICY_UNVERIFIED`, `COST_CEILING_UNCONFIRMED`)를 `close --reason` 또는 HK 운영 기록으로 남기고 필요시 HK가 별도 재결정한다. 이 실패는 승인을 되돌리지 않는다.
7. 그 다음에 HK가 GitHub 화면에서 **단 한 번** `workflow_dispatch`를 보낸다(branch `main`, `probe_id=DG3-PROBE-001`, `expected_sha=<최종 커밋>`).
   - 응답이 성공으로 보여도, 실패로 보여도, 응답이 불명이어도 **두 번째 클릭·재요청을 하지 않는다(자동 재요청 금지).**
   - 어떤 사본으로 `mark-requested`를 다시 호출해도 `APPROVAL_ALREADY_CONSUMED`(또는 상태 거부)로 차단된다.

### 4.3 요청 직후 재조회·결속 (레코드 파일에 영속)

8. 즉시 새 run과 pending 실행을 재조회한다. 관찰 결과를 `obs.json`으로 만들어 `reconcile`에 전달한다:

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

`python3 tests/one_shot_dispatch_control.py reconcile --record rec.json --observation obs.json`

| 관찰 결과 | 전이 | 다음 행동 |
|---|---|---|
| 정확히 1건, workflow path·commit·actor·event 일치, 기존 run 아님 | `RUN_BOUND` | run ID를 승인 기록에 결속(영속)하고 모니터링 계속 |
| 2건 이상 신규 run | `INCIDENT_BLOCKED` (`DUPLICATE_RUN_DETECTED`) | 추가 실행 차단·취소 요청, 사고 기록, 실행 중단 |
| 1건이지만 path/commit/actor/event 불일치 또는 기존 run | `INCIDENT_BLOCKED` (`UNEXPECTED_RUN_DETECTED`) | 원인 조사·차단·사고 기록 |
| 0건 + 응답 UNCERTAIN | `ATTEMPT_UNCERTAIN` | **재요청 금지.** 재조회만 반복(사람이), 늦게 1건 일치 run이 보이면 `reconcile`로 `RUN_BOUND` |
| 0건 + 응답 SUCCESS | `INCIDENT_BLOCKED` (`SUCCESS_RESPONSE_WITH_NO_OBSERVED_RUN`) | 재요청 금지, 이상 조사·사고 기록 |
| 0건 + 응답 FAILURE | `ATTEMPT_FAILED_CONFIRMED_NO_RUN` (terminal) | 재시도 없음. 종료·기록 |

### 4.4 종료·원복 (미해결 보존)

9. run 종료 후 즉시 조직 Actions 정책·hosted runner 차단을 원복하고, 원복 유효 상태를 재조회한다(Astra §12 단계 7).
10. 신규 workflow 파일만 제거하는 원복 커밋, 기존 4파일 SHA 재대조, 사용량·과금 재확인, run 원시 증거 보존.
11. `python3 tests/one_shot_dispatch_control.py close --record rec.json --reason "<종료 사유>"` → `CLOSED`. 종료 후 이 `approval_id`는 재사용하지 않는다.
    - `RUN_BOUND`/`ATTEMPT_FAILED_CONFIRMED_NO_RUN`에서 종료하면 `transition: CLOSED`, `closure.unresolved: false`, `closure.conclusion: RUN_BOUND_CLOSED_FOR_REVIEW | CONFIRMED_NO_RUN_CLOSED`.
    - `REQUEST_ATTEMPTED`/`ATTEMPT_UNCERTAIN`/`INCIDENT_BLOCKED(OPEN)`에서 종료하면 **`transition: CLOSED_UNRESOLVED`, `closure.unresolved: true`**, 결론 `ATTEMPT_OUTCOME_UNRESOLVED | ATTEMPT_UNCERTAIN_UNRESOLVED | INCIDENT_BLOCKED_UNRESOLVED` — 실제 결과가 확정되지 않은 종료를 정상 종료 완료로 기록하지 않는다. `--reason`의 종료 사유가 `closure.closure_reason`에 보존된다.

---

## 5. 레코드 JSON 형식 (R2.1)

```json
{
  "control_version": "iaas.dg3.one_shot_control.2",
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
  "incidents": [],
  "closure": null
}
```

- `CLOSED` 레코드의 `closure`: `{"ts", "prior_state", "conclusion", "unresolved", "closure_reason", "approval_reusable": false}`.
- 레코드에는 비밀정보·토큰을 넣지 않는다(숫자 ID·커밋 SHA·시각·상태만).
- `events[]`는 append-only로 운용하고, 사본을 승인 기록·원시 증거와 함께 보존한다.
- 레코드 파일 갱신은 `mark-requested`·`reconcile`·`close` CLI가 수행하는 원자적 교체(임시 파일 + fsync + `os.replace` + 디렉터리 fsync + 재읽기 확인)로만 이뤄진다.

---

## 6. 한계와 잔여 위험 (숨기지 않음)

1. 이 통제는 **절차적 HK 단독 통제**다. 절차를 무시한 제2의 수동 클릭이나 다른 쓰기 권한자의 직접 API 호출을 GitHub 서버가 원자적으로 막아주지는 않는다. 따라서 evidence 항목 1·2(HK 단독 권한·다른 쓰기자/App 부재)와 dispatch 직전 재확인이 필수다.
2. `workflow_dispatch` API 자체는 여러 번 호출될 수 있고, `concurrency:`는 대기(pending) 후 순차 실행될 수 있다. 이 한계는 YAML만으로 제거할 수 없다. **정책이 기계적 exactly-once를 요구한다면 별도 통제가 확보되기 전까지 실행은 차단 상태여야 한다.**
3. 소비 표식은 로컬 파일 시스템의 같은 디렉터리 안에서 원자적이다(`O_EXCL` + `flock` + fsync). 표식 디렉터리 자체를 지우거나 다른 디스크로 복제해 옮기는 행위는 통제 범위 밖이므로 **임의 삭제·이동·재생성 금지**를 운영 규칙으로 둔다.
4. 그러므로 이 문서는 "YAML이 1회성을 자체 강제한다"고 주장하지 않는다. YAML의 `run_attempt == 1` 게이트, Python의 `RETRY_FORBIDDEN` 검사, 그리고 이 HK 수동 통제 3층을 합쳐 **중복 실행 가능성을 운영 절차로 차단**한다.
5. 소비 성공과 실제 HK 클릭 사이에는 시간 차가 생길 수 있다. 승인 창 만료·정책/비용 조건 변경 시에는 dispatch하지 않는다는 규칙을 `click-check`(읽기 전용)로 확인한다. `CLICK_FORBIDDEN`은 승인을 재무장하지 않으며, 표식이 남아 있으므로 같은 `approval_id`를 다시 소비할 수도 없다. 필요하면 HK가 별도로 재결정한다.

---

## 7. N01 종료 기준 대응 (R2.2)

| Astra 종료 기준 | 충족 증거 |
|---|---|
| 승인된 단일 실행 통제 방식이 최종 카드 및 실행 전 증거에 반영 | 이 문서 §1~§4 + `tests/one_shot_dispatch_control.py` + 회귀 시험 `E01~E47` (06 로그) |
| 실패·응답 불명 처리 절차가 실행 전 증거에 함께 반영 | §4.3 표(`ATTEMPT_UNCERTAIN`·`ATTEMPT_FAILED_CONFIRMED_NO_RUN`·`INCIDENT_BLOCKED`) + 시험 E16·E17·E20~E22·E35 |
| 영속 승인 소비 재호출 거부 (R2.1) | §2.4 표식 + E29(반복 CLI)·E30(이전 사본)·E31(동시)·E42(원자 영속·재읽기) |
| 승인 소비 저장 실패 시 안전 중단 (R2.1) | §2.4 실패 의미 + E32(표식 저장소 불가·레코드 영속 실패 모두 성공 미보고·GO 차단) |
| 소비 시점 GO 결속 (R2.1) | §3 마지막 문단 + E33(유효 창 경과)·E34(비용·정책·사용량 미충족) |
| 잠금 내부 실제 UTC·최신 evidence 결속 (R2.2) | §3.1 + `mark_requested` 잠금 내부 순서 + E43(잠금 대기 중 만료 거부)·E44(잠금 대기 중 비용/정책 변경 거부)·E45(운영 CLI `--now` 거부)·E46(유효 최신 증거·현재 시각 1회 소비) |
| 실제 HK 클릭 시점 승인 창·조건 확인 (R2.2) | §4.2 6항 + `pre_click_check`/`click-check` + E47(유효 클릭 허용·만료/조건 변경 시 `CLICK_FORBIDDEN`·표식 유지·재무장 금지) |
| 미해결 상태 종료 시 결론·미확인 보존 (R2.1) | §2.3 불변식 5 + §4.4 11항 + E37·E38 |
| 서버 측 exactly-once 보장으로 주장하지 않음 | 문서 머리말·§6 경계 선언 |
| 별도 제품 원장·DB·외부 서비스 생성 금지 | 로컬 JSON 레코드 파일 1개 + 로컬 표식 디렉터리 + 로컬 CLI만 사용(네트워크 0회) |
