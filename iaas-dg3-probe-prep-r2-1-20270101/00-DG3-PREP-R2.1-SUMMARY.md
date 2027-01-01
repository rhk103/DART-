# 00 — IAAS DG-3 PREP R2.1 국소 보완 종합 보고 (`IAAS-DG3-PROBE-PREP-20270101-R2.1`)

| 항목 | 내용 |
|---|---|
| 케이스 | `IAAS-DG3-PROBE-PREP-20270101-R2.1` |
| 회신 대상 | Astra **Handover v14.28** (`IAAS-DG3-PROBE-PREP-20270101-R2` Round 2, **CONDITIONAL** — `DG3P-N01`·`DG3P-N03` PARTIAL / 4건 CLOSED / 실제 실행 BLOCKED) |
| 입력 원문 | `/workspace/iaas-interop/inbox/IAAS-DG3-PROBE-PREP-20270101-R2/reply-raw.txt` (`1,764줄`, sha256 `43008394c2a03e58b3135ef3437182dca020f7ed71fe6ac15e5b8bf26cc64808`) |
| 선행 R2 패키지 | `/workspace/downloads/iaas-dg3-probe-prep-r2-20270101/` — **무수정 유지**(R2 `SHA256SUMS.txt` 14/14 재검증 OK, 시험 `F08`) |
| 상태 | **로컬 준비 후보 R2.1 / NOT AUTHORIZED / NOT EXECUTED** |
| 외부 동작 | GitHub 쓰기 **0회** · 워크플로 등록 **0회** · `workflow_dispatch` **0회** · 게시 **0회** |
| 경계 | `approval_issued: false` · `dg3_authorized: false` · `dg4/5/6: false` · `PRE_A: NOT_RUN` · `EXECUTION: BLOCKED` · `d03_mixed: false` · `iaas_only: true` |

---

## 1. 결론 요약

Astra v14.28이 남긴 **잔여 PARTIAL 2건(`DG3P-N01` High / `DG3P-N03` Medium)** 만 `R2.1_MINIMAL_DELTA` 권고대로 국소 보완하고, 오프라인 회귀·음성 대조 시험 **189/189 PASS (0 FAIL)** 로 재시험했습니다. R2의 **158/158은 전부 유지**했고, 표적 시험 **31건**을 추가했습니다. 이미 CLOSED된 4건(`DG3P-N02`, `M01`, `M02`, `M03`)과 `01-PROBE-WORKFLOW.yml`(`f6b8a609…`)·`02-PROBE-SCRIPT.py`(`e98e6351…`)는 **R2 바이트 그대로 무수정**입니다.

| ID | R2 판정 | R2.1 처리 결과 | 산출물·증거 |
|---|---|---|---|
| `DG3P-N01` | PARTIAL (High) | **잔여 보완 완료** — ① `mark-requested`가 승인 ID 전용 영속 소비 표식(`O_EXCL`+`flock`+fsync+재읽기)과 레코드 원자적 영속·재읽기 후에만 성공 반환 ② 소비 시점에 `pre_dispatch_check` 전체 GO 재검증 ③ 이전 사본·동시 호출·저장 실패·손상 표식 fail-closed ④ 미해결 종료 시 결론·미해결 여부 보존(`CLOSED_UNRESOLVED`) | `03-ONE-SHOT-DISPATCH-CONTROL.md`, `tests/one_shot_dispatch_control.py`, 시험 `E12·E13·E17·E23·E27` 유지 + `E29~E42` 14건 신규 |
| `DG3P-N03` | PARTIAL (Medium) | **잔여 보완 완료** — `require_stdout_object` fail-closed 중첩 stdout 파싱(JSON `null`·누락·비객체 거부), canonical 바이트 자료형 엄격 비교(bool/int 혼동 거부), immutable `clear_rc` 정확한 int 0, 정식 `NOT_INSTALLED` 분기 유지, 스키마 `mandatory_success.required: truncated` | `04-RESULT-VALIDATOR.py`, `tests/dg3-capability-result.schema.json`, 시험 `D00~D55` 유지 + `D56~D68` 14건 신규 |
| `DG3P-N02`·`M01`·`M02`·`M03` | CLOSED | **무수정 유지** — 템플릿·스크립트 바이트 동일, 스캔 매니페스트·표준 문구·diff 체계 R2.1에 재적용 | `F04`·`F08`·`F09`, `05-R2-TO-R2.1.diff`, `07-FINAL-SENSITIVE-SCAN.json` |
| 비차단 보강 | 권고 | 렌더러 `fullmatch`·검토 템플릿 SHA 확인·4개 핀 위치 외 변경 0줄 확인 | `tests/render_final_candidate.py` |

---

## 2. `DG3P-N01` — 영속 승인 소비·소비 시점 GO 결속·미해결 종료 보존

### 2.1 Astra v14.28 잔여 지적

1. R2 CLI는 새 레코드를 stdout으로만 출력하고 `rec.json`을 변경하지 않아, **같은 원본 파일을 다시 호출하면 승인 소비가 다시 성공**할 수 있음(정적 반례 §3.2).
2. `mark_requested()`가 소비 시점의 최신 유효 창·비용·정책 등 GO 증거를 재검증하지 않음(§3.4).
3. 미확정 상태에서도 `close_record()`가 종료 전이를 허용해, 확정되지 않은 결과를 정상 종료 완료로 오인할 수 있음(§3.5).

### 2.2 R2.1 구현 (방식 A 권고 + 권위 레코드 갱신 결합)

- **영속 소비 표식(consumption marker)**: HK 관리 `--marker-dir`에 `consumed-<sha256(approval_id)[:32]>.json`(파일명은 `approval_id`만으로 결정). 레코드 파일 경로·사본 위치와 무관하게 같은 승인 ID는 항상 같은 표식 위치를 씁니다.
- **`mark-requested` 실행 순서**(모두 성공해야 `REQUEST_ATTEMPTED_OK`, CLI rc 0):
  1. 표식 저장소 잠금 `fcntl.flock(LOCK_EX)` — 저장소 생성/잠금 실패 시 `REFUSED(CONSUMPTION_PERSISTENCE_FAILED / CONSUMPTION_LOCK_FAILED)`.
  2. 표식 존재 확인 — 있으면 `REFUSED(APPROVAL_ALREADY_CONSUMED)`, 손상/타 승인 ID/심링크면 `REFUSED(CONSUMPTION_MARKER_CORRUPT)`.
  3. 디스크의 권위 레코드 파일 재읽기 → 제공 레코드와 불일치면 `REFUSED(RECORD_DISK_MISMATCH)`.
  4. **소비 시점 GO 재검증**: `pre_dispatch_check(record, evidence, now, marker_dir=…)`가 `GO`가 아니면 `REFUSED(PREDISPATCH_NOT_GO_AT_CONSUMPTION)` + blocker 목록.
  5. 표식 배타 생성 `os.open(..., O_WRONLY|O_CREAT|O_EXCL, 0600)` → write → `fsync(fd)` → 디렉터리 `fsync` → 바이트 재읽기 일치. 실패는 `PERSISTENCE_UNCERTAIN`(표식 보존).
  6. `rec.json`을 임시 파일(`.<name>.tmp.<pid>`) + `fsync` + `os.replace` + 디렉터리 `fsync` + 파싱 재읽기 일치로 `REQUEST_ATTEMPTED` 영속. 실패는 `PERSISTENCE_UNCERTAIN(RECORD_PERSIST_FAILED_MARKER_RETAINED)`.
- **`check --marker-dir`**: 표식 존재 시 `CONSUMPTION_MARKER_EXISTS`, 손상 시 `CONSUMPTION_MARKER_CORRUPT`, 저장소 미사용 시 `CONSUMPTION_STORE_UNUSABLE`으로 `BLOCKED`.
- **`reconcile`·`close` 영속**: 두 CLI도 `--record` 파일에 원자적 영속(재읽기 확인)합니다. `mark-requested → reconcile → close`를 실제 CLI로 이은 단일 레코드 파일 전이가 `E36`에서 확인됩니다.
- **미해결 종료 보존**: `close_record`가 `closure{ts, prior_state, conclusion, unresolved, closure_reason, approval_reusable:false}`와 `CLOSED` 이벤트(`conclusion`, `unresolved`)를 기록합니다.
  - `REQUEST_ATTEMPTED` → `CLOSED_UNRESOLVED` / `ATTEMPT_OUTCOME_UNRESOLVED` / `unresolved: true`
  - `ATTEMPT_UNCERTAIN` → `CLOSED_UNRESOLVED` / `ATTEMPT_UNCERTAIN_UNRESOLVED` / `unresolved: true`
  - `INCIDENT_BLOCKED`(OPEN 사고) → `CLOSED_UNRESOLVED` / `INCIDENT_BLOCKED_UNRESOLVED` / `unresolved: true`
  - `RUN_BOUND` → `CLOSED` / `RUN_BOUND_CLOSED_FOR_REVIEW` / `unresolved: false`
  - `ATTEMPT_FAILED_CONFIRMED_NO_RUN` → `CLOSED` / `CONFIRMED_NO_RUN_CLOSED` / `unresolved: false`
  - `record_errors`가 `CLOSED`에 closure 블록을 요구하고, 미해결 상태의 `unresolved: false` 다운그레이드·결론 불일치·비-CLOSED 레코드의 closure를 거부합니다.
- **레코드 버전** `iaas.dg3.one_shot_control.2`(closure 블록 포함). `not server-side exactly-once` 경계와 HK 단독 수동 절차 한계는 문서 머리말·§6에 그대로 유지.

### 2.3 R2.1 신규 E 시험 (14건, 42/42 PASS)

| 시험 | 확인 내용 |
|---|---|
| `E29` | 동일 승인 파일에 CLI 소비 두 번 → 두 번째 거부(rc≠0), 파일·이벤트 불변, 표식 1개 |
| `E30` | 동일 승인 ID의 이전 사본 재사용 → `APPROVAL_ALREADY_CONSUMED`, 그 사본에 대한 `check`는 `CONSUMPTION_MARKER_EXISTS`로 BLOCKED |
| `E31` | 동일 승인 8개 동시 소비(각자 사본) → 정확히 1건만 `REQUEST_ATTEMPTED_OK`, 표식 1개, 소비된 레코드 1개 |
| `E32` | (a) 표식 저장소 쓰기 불가 → `CONSUMPTION_PERSISTENCE_FAILED`·`check` `CONSUMPTION_STORE_UNUSABLE` (b) 표식 생성 후 레코드 영속 실패 → `PERSISTENCE_UNCERTAIN`·표식 보존·`check` BLOCKED·재시도 `APPROVAL_ALREADY_CONSUMED` |
| `E33` | 소비 시점에 승인 유효 창 경과 → `REFUSED` + `NOW_OUTSIDE_APPROVAL_WINDOW`(NOW에서는 GO였음) |
| `E34` | 소비 시점에 비용·정책·포함 사용량 미충족 → 각각 거부(표식 미생성) |
| `E35` | 소비 후 응답 불명(`ATTEMPT_UNCERTAIN` 영속) → 재소비·사본 재무장·GO 전부 불가 |
| `E36` | CLI `mark-requested → reconcile(RUN_BOUND) → close` 링크, `closure` 영속, 이후 `check` BLOCKED |
| `E37` | 미해결 상태 close는 `CLOSED_UNRESOLVED`+`unresolved:true`+`closure_reason` 보존, `RUN_BOUND`/확정 실패만 `CLOSED`+`unresolved:false` |
| `E38` | `CLOSED` closure 블록 누락·미해결 다운그레이드·결론 불일치·비-CLOSED closure를 `record_errors`가 거부 |
| `E39` | 손상(절단 JSON)·타 승인 ID 표식 → `check` `CONSUMPTION_MARKER_CORRUPT`·`mark-requested` `CONSUMPTION_MARKER_CORRUPT` (부재로 간주하지 않음) |
| `E40` | 표식 경로가 `approval_id`만으로 결정(레코드 경로·사본 무관), 다른 승인 ID는 다른 파일명 |
| `E41` | CLI `mark-requested`에서 `--evidence`/`--marker-dir` 누락 → 실패(rc≠0), 레코드·표식 무변경 |
| `E42` | CLI 출력 레코드 == 디스크 레코드, 임시 파일 잔여 0, 표식 내용·전후 레코드 다이제스트·표식 sha256 일치 |

---

## 3. `DG3P-N03` — 중첩 JSON `null`·누락·자료형 엄격 정합성

- **`require_stdout_object(record, label, add)`**(`04-RESULT-VALIDATOR.py`): `stdout`이 비어 있지 않은 문자열이 아니면 `*_STDOUT_MISSING`, strict JSON 파싱 실패(중복 키 포함)면 `*_STDOUT_UNPARSEABLE`, 파싱 결과가 `type(parsed) is not dict`(유효 JSON `null`→`None` 포함)면 `*_STDOUT_NOT_OBJECT`를 **반드시 오류로 기록**하고 `None`을 반환합니다. `None`을 반환하는 모든 경로에 오류가 이미 기록되므로, 중첩 증거 결손이 정합성 검사를 건너뛰고 측정 성공 검토 대상으로 승격되는 경로가 없습니다.
- **mount 상하위 비교**: `canonical_bytes(parsed_mount) == canonical_bytes(mount_detail)` — Python `==`가 동일시하던 `1`/`true`, `0`/`false`를 구분합니다(변환 불가 시 `MOUNT_CANONICALIZATION_FAILED`).
- **workspace**: 기존 `dummy_created_and_removed is True`·`c1_created is False`·`created_root == not root_preexisting` 검사를 `require_stdout_object` 뒤에 유지.
- **immutable(실행된 경우)**: `exit_code` 정확한 int 0, `cleanup == COMPLETED`, `set_rc == 0`이면 `clear_rc`가 **정확한 int 0**(bool `false`·누락 거부). 정식 `NOT_INSTALLED`(`exit_code: null` + `error: NOT_INSTALLED`) 분기와 `chattr` 미지원 기록은 그대로 허용합니다.
- **스키마**: `$defs.mandatory_success`에 `required: ["truncated"]` 명시(exit_code const 0, truncated const false 유지). Python 의미 검사와 이중화.

### 3.1 R2.1 신규 D 시험 (14건, 70/70 PASS)

| 시험 | 기대 | 확인 |
|---|---|---|
| `D56` | REJECTED | `private_mount_dummy.stdout` JSON `null` → `MOUNT_STDOUT_NOT_OBJECT` |
| `D57` | REJECTED | `workspace_dummy.stdout` JSON `null` → `WORKSPACE_STDOUT_NOT_OBJECT` |
| `D58` | REJECTED | 실행된 `dummy_immutable.stdout` JSON `null` → `IMMUTABLE_STDOUT_NOT_OBJECT` |
| `D59` | REJECTED | `workspace_dummy.stdout` 누락 → `WORKSPACE_STDOUT_MISSING` |
| `D60` | REJECTED | 실행된 `dummy_immutable.stdout` 누락 → `IMMUTABLE_STDOUT_MISSING` |
| `D61`·`D61b` | REJECTED | 중첩 객체 bool→int(`readback_ok: 1`), int→bool(`mount_exit: false`) 자료형 혼동 → `MOUNT_DETAIL_STDOUT_MISMATCH` |
| `D62` | REJECTED | immutable `clear_rc: false`(bool) → `IMMUTABLE_CLEAR_FAILED` |
| `D63` | ACCEPTED | 정상 mount·workspace·실행 immutable(set_rc 0, clear_rc 0) |
| `D64` | ACCEPTED | 정식 `NOT_INSTALLED` 분기 |
| `D65` | REJECTED | `private_mount_dummy.stdout` 누락 → `MOUNT_STDOUT_MISSING` |
| `D66` | REJECTED | immutable stdout JSON 배열 `[1, 2]` → `IMMUTABLE_STDOUT_NOT_OBJECT` |
| `D67` | REJECTED | immutable `clear_rc` 누락 → `IMMUTABLE_CLEAR_FAILED` |
| `D68` | self-test | 스키마 `mandatory_success`가 `truncated` 누락을 거부 |

> 대조 확인: R2 검증기에 같은 변이(`D56~D62`)를 넣으면 7건 모두 `ACCEPTED_FOR_REVIEW`였습니다(정적 반례 실재). R2.1은 전부 `REJECTED`입니다.

---

## 4. 비차단 보강 — `tests/render_final_candidate.py`

- 숫자 검증: `re.compile(r"[1-9][0-9]{0,19}")` + `fullmatch`(Astra §9.4 권고).
- 렌더 전 **검토 템플릿 SHA-256**(`f6b8a60945cbb6af20023607f6e1aeb45841e965ef5dd947a651e06e37511f6b`, R2와 동일) 일치 확인, 불일치 시 `RENDER_REFUSED`.
- 렌더 후 템플릿과 줄 단위 대조로 **변경 라인이 정확히 4개**(`if:` 2 + Bash 2)이며 각 라인이 해당 토큰 치환과 일치함을 확인(그 외 변경 0).

---

## 5. 재시험 결과와 R2→R2.1 매핑 (`06-REGRESSION-TEST-LOG.txt`)

| 계층 | R1 | R2 | R2.1 | PASS | FAIL | R2→R2.1 처리 |
|---|---:|---:|---:|---:|---:|---|
| A 정적 | 23 | 25 | 25 | 25 | 0 | R2 A01~A25 그대로 |
| B 게이트 | 19 | 28 | 28 | 28 | 0 | R2 B01~B28 그대로 |
| C 프로브 모델 | 14 | 14 | 14 | 14 | 0 | R1/R2 C01~C14 그대로 |
| D 결과 검증 | 18 | 56 | 70 | 70 | 0 | R2 `D00~D55` 유지 + `D56~D61b·D62~D68` 14건 신규(양성 7·음성 60·자체시험 3) |
| E 1회성 통제 | 0 | 28 | 42 | 42 | 0 | R2 `E01~E28` 유지(E12·E13·E17·E23·E27만 영속 소비·closure API에 같은 의미로 적응) + `E29~E42` 14건 신규 |
| F 패키지·출처 | 0 | 7 | 10 | 10 | 0 | R2 `F01~F07` 유지(F01 문서 문구·F03 diff 경로 적응) + `F08`(R2 원본 14/14 무수정)·`F09`(무변경 산출물 바이트 동일)·`F10`(R2.1 경계 표기) |
| **합계** | **74** | **158** | **189** | **189** | **0** | R2 158 전부 유지 + 신규 31건 |

---

## 6. 잔여 미확인·HK 선행 항목 (R2와 동일, 변경 없음)

- `REPOSITORY_NUMERIC_ID`(저장소 실제 숫자 ID), `HK_NUMERIC_ID`(계정 숫자 ID 확정 — 후보 `348796223`), 기본 브랜치 `main` 확정(HK-E01).
- 최종 workflow 커밋 SHA(`expected_sha`), 등록 YAML SHA — 승인·등록 후 확정.
- HK-E02(권한·다른 쓰기자/설치 App·워크플로 목록·대기/실행 run 0), HK-E03(Free 플랜·포함 사용량 잔여 ≥65분 상당·$0 초과 차단 유효성), HK-E04(승인 후 등록·정책 유효 상태 재조회).
- 실제 GitHub hosted `ubuntu-24.04` runner 동작·실제 과금·실제 정책 적용은 여전히 `NOT_RUN`/`BLOCKED`이며, 합성 시험은 호스티드 런타임 검증이 아니다.
- 소비 표식·레코드 영속은 로컬 파일 시스템 원자성에 의존한다. 표식 디렉터리의 임의 삭제·이동·재생성 금지는 운영 규칙이다(문서 §2.4·§6).

## 7. 봉인

- 변경 diff: `05-R2-TO-R2.1.diff` — R2 ↔ R2.1 변경 7파일 unified diff + 무변경 2파일 핀 기록.
- 민감정보 스캔: `07-FINAL-SENSITIVE-SCAN.json` — **`PASS_0_HITS`** (전 파일, 제외 2파일 사유 기록).
- 체크섬: `SHA256SUMS.txt` — 자기 제외, 전 파일, `sha256sum -c` 전 항목 OK.
- 로컬 산출물 폴더: `/workspace/downloads/iaas-dg3-probe-prep-r2-1-20270101/` — 원본 R2·R1 폴더·원문 reply 파일 무수정, `/workspace/dart`·운영 DB·타 감사 산출물 접촉 0회, 네트워크 호출 0회.
