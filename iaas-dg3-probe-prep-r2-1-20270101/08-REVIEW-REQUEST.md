# 08 — IAAS DG-3 PREP R2.1 국소 보완 독립 검토 요청서 (`IAAS-DG3-PROBE-PREP-20270101-R2.1`)

- 회신 대상: Astra **Handover v14.28** (`IAAS-DG3-PROBE-PREP-20270101-R2` Round 2 독립 재검토, 판정 **CONDITIONAL** — `DG3P-N02`·`M01`·`M02`·`M03` CLOSED / `DG3P-N01`·`DG3P-N03` PARTIAL; 원문 `/workspace/iaas-interop/inbox/IAAS-DG3-PROBE-PREP-20270101-R2/reply-raw.txt`, sha256 `43008394c2a03e58b3135ef3437182dca020f7ed71fe6ac15e5b8bf26cc64808`)
- 요청 케이스 ID: `IAAS-DG3-PROBE-PREP-20270101-R2.1` · 선행 기준선: `Handover v14.28` · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 최종 승인권자: `HK`(단독)
- 상태: **로컬 준비 후보 R2.1 / NOT AUTHORIZED / NOT EXECUTED** — GitHub 쓰기 `0회` · 워크플로 등록 `0회` · `workflow_dispatch` `0회` · 게시 `0회`
- 경계: `approval_issued: false` · `dg3_authorized: false` · `dg4/5/6: false` · `PRE_A: NOT_RUN` · `EXECUTION: BLOCKED` · `d03_mixed: false` · `iaas_only: true`
- 대응 범위: **`DG3P-N01` PARTIAL 잔여(영속 승인 소비·소비 시점 GO 결속·미해결 종료 보존)** + **`DG3P-N03` PARTIAL 잔여(중첩 JSON `null`·누락·자료형 엄격 정합성)** — Astra 권고 `R2.1_MINIMAL_DELTA` 그대로. 새 설계·별도 DB·외부 서비스 없음. **CLOSED 4건(`DG3P-N02`, `M01`, `M02`, `M03`)과 `02-PROBE-SCRIPT.py`(`e98e6351…`)·`01-PROBE-WORKFLOW.yml`(`f6b8a609…`)은 R2 바이트 그대로 무수정**입니다.

> **검토 요청 표준 문구(원문):**
> "안전 경계(보안/격리·데이터 손상·거짓 합격 위험)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동(PRE-A)에 가장 빠른 최소 경로로 판정·권고해 주세요."

이 요청은 **독립 기술 검토 의견 수집**용이며 승인 발급·실제 등록·dispatch·제품 실행을 요청하지 않습니다. 변경분(`DG3P-N01`·`DG3P-N03` 잔여 2건)과 변경 파일(`05-R2-TO-R2.1.diff`)에 집중해 판정해 주세요.

---

## 1. 이 패키지의 파일 (`/workspace/downloads/iaas-dg3-probe-prep-r2-1-20270101/`)

| 파일 | 역할 | R2 대비 |
|---|---|---|
| `00-DG3-PREP-R2.1-SUMMARY.md` | R2.1 보완 종합 보고(잔여 2건 조치·시험 매핑·잔여 미확인·경계) | 재작성(R2.1) |
| `01-PROBE-WORKFLOW.yml` | R2 `PROBE-PATCH-02` 템플릿(정확 대소문자 Bash 6개 가드, 숫자 핀 자리표시자) | **무수정** (`f6b8a609…`) |
| `02-PROBE-SCRIPT.py` | R1/R2와 바이트 동일(`e98e6351…`). `PROBE-PATCH-01` 유지, 측정 로직 변경 없음 | **무수정** |
| `03-ONE-SHOT-DISPATCH-CONTROL.md` | **N01**: 절차·7상태·**영속 소비 표식(§2.4)**·소비 시점 GO 재검증·미해결 종료 보존(§4.4) | 수정 |
| `04-RESULT-VALIDATOR.py` | **N03**: `require_stdout_object` fail-closed 중첩 증거 파싱, canonical 바이트 자료형 엄격 비교, `clear_rc` 정확한 int 0 | 수정 |
| `05-R2-TO-R2.1.diff` | **R2 → R2.1 변경 파일 unified diff** (변경 7파일 + 무변경 2파일 핀 기록) | 신규 |
| `06-REGRESSION-TEST-LOG.txt` | 전체 재시험 로그(**189/189 PASS**, 0 FAIL) — A/B/C/D/E/F 6계층 | 재생성 |
| `07-FINAL-SENSITIVE-SCAN.json` | 최종 밀봉 바이트 전 파일 스캔 매니페스트(별도 파일, **PASS_0_HITS**) | 재생성 |
| `08-REVIEW-REQUEST.md` | 이 검토 요청서 | 재작성(R2.1) |
| `SHA256SUMS.txt` | 자기 제외 체크섬 목록(전 파일) | 재생성 |
| `tests/dg3-capability-result.schema.json` | `$defs.mandatory_success`에 `required: ["truncated"]` 추가 | 수정 |
| `tests/r2_regression_harness.py` | A~F 오프라인 회귀·음성 대조 시험 하네스(R2.1 표적 시험 추가) | 수정 |
| `tests/one_shot_dispatch_control.py` | **N01** 상태머신·게이트 검증기(레코드 `.2`, 표식 저장소·원자적 영속·closure) | 수정 |
| `tests/render_final_candidate.py` | 숫자 핀 렌더러(`fullmatch`, 검토 템플릿 SHA 확인, 4개 핀 위치 외 변경 0줄 확인) | 수정(비차단 보강) |
| `tests/sensitive_scan.py` | 최종 스캔 매니페스트 생성기(자기·체크섬 파일 제외 사유 기록) | 문서 문자열만 수정 |

---

## 2. 잔여 지적별 조치 (판정 요청 항목)

### 2.1 `DG3P-N01` PARTIAL — 영속 승인 소비·소비 시점 GO 결속·미해결 종료 보존

Astra v14.28 §3.2~§3.5의 잔여 지적과 required actions를 그대로 반영했습니다(방식 A 권고 = 승인 ID 전용 배타적 영속 소비 표식 + 권위 레코드 파일 원자적 갱신·재읽기 결합).

1. **영속 승인 소비 (N01-a)**: `mark-requested`는 이제 레코드를 stdout으로만 출력하지 않습니다. ① 표식 저장소 잠금(`fcntl.flock(LOCK_EX)`) → ② `approval_id` 전용 표식(`consumed-<sha256(approval_id)[:32]>.json`) 존재 확인(있으면 `REFUSED: APPROVAL_ALREADY_CONSUMED`) → ③ 디스크의 권위 레코드 파일 재읽기·제공 레코드와 일치 확인 → ④ **소비 시점에 `pre_dispatch_check` 전체를 다시 평가**(GO가 아니면 `PREDISPATCH_NOT_GO_AT_CONSUMPTION`) → ⑤ `O_WRONLY|O_CREAT|O_EXCL`로 표식 **배타 생성** + `fsync` + 디렉터리 `fsync` + 바이트 재읽기 일치 → ⑥ 임시 파일+`fsync`+`os.replace`+디렉터리 `fsync`로 `rec.json`을 `REQUEST_ATTEMPTED`로 **원자적 영속** + 재읽기 일치. 이 전부가 끝난 뒤에만 `REQUEST_ATTEMPTED_OK`를 반환합니다. 어느 단계든 실패하면 `REFUSED`/`PERSISTENCE_UNCERTAIN`(성공 미보고)이며 표식은 보존됩니다.
2. **동일 원본 재호출·이전 사본 차단**: 표식 파일명은 `approval_id`만으로 결정됩니다. 같은 `rec.json`을 다시 호출하든, 소비 전 사본을 되살려 호출하든, 동시에 8개 프로세스가 각자 사본으로 호출하든 **최대 1회만 성공**합니다(`E29`·`E30`·`E31`). `check --marker-dir`도 표식이 있으면 `BLOCKED(CONSUMPTION_MARKER_EXISTS)`이며, 손상/타 승인 ID 표식은 `CONSUMPTION_MARKER_CORRUPT`로 fail-closed입니다(`E30`·`E39`).
3. **소비 시점 GO 결속 (N01-b)**: `--evidence`가 필수 인자가 되고, 소비 시점의 `now`로 승인 유효 창 경과(`E33`)·비용/정책/포함 사용량 미충족(`E34`)을 다시 검사해 GO가 아니면 소비하지 않습니다.
4. **저장 실패 시 안전 중단**: 표식 저장소가 쓰기 불가이면 `REFUSED(CONSUMPTION_PERSISTENCE_FAILED)` + `check`는 `CONSUMPTION_STORE_UNUSABLE`로 BLOCKED. 표식은 생겼는데 레코드 영속이 실패하면 `PERSISTENCE_UNCERTAIN(RECORD_PERSIST_FAILED_MARKER_RETAINED)`이며, 남은 표식 때문에 이후 `check`는 `CONSUMPTION_MARKER_EXISTS`, 재시도는 `APPROVAL_ALREADY_CONSUMED`로 차단됩니다(`E32`).
5. **응답 불명·중단 후 재무장 불가**: 소비 후 `reconcile`이 `ATTEMPT_UNCERTAIN`을 영속하고, 소비 전 사본을 되살려도 표식이 재무장을 막습니다(`E35`).
6. **미해결 종료 보존**: `close_record`는 이제 `closure{prior_state, conclusion, unresolved, closure_reason, approval_reusable:false}`와 `CLOSED` 이벤트에 결론·미해결 여부를 남깁니다. `REQUEST_ATTEMPTED`·`ATTEMPT_UNCERTAIN`·`INCIDENT_BLOCKED(OPEN)`에서 종료하면 전이명이 **`CLOSED_UNRESOLVED`**, `unresolved: true`이며, `RUN_BOUND`·`ATTEMPT_FAILED_CONFIRMED_NO_RUN`만 `CLOSED`/`unresolved: false`입니다(`E23`·`E36`·`E37`). `record_errors`는 `CLOSED`에 closure 블록을 요구하고 미해결 상태의 `unresolved: false` 다운그레이드·비-CLOSED 레코드의 closure를 거부합니다(`E38`).
7. **CLI 영속 연계**: `reconcile`·`close`도 `--record` 파일에 원자적 영속(재읽기 확인)합니다. `mark-requested` → `reconcile` → `close`를 실제 CLI로 이어 돌린 단일 레코드 파일의 상태 전이가 `E36`에서 확인됩니다.

### 2.2 `DG3P-N03` PARTIAL — 중첩 JSON `null`·누락·자료형 정합성

Astra §5.4~§5.6의 반례 1~3과 최소 수정안(`require_stdout_object`)을 그대로 반영했습니다.

- **fail-closed 중첩 stdout 헬퍼**: `04-RESULT-VALIDATOR.py`에 `require_stdout_object(record, label, add)` 추가. `stdout`이 비어 있지 않은 문자열이 아니면 `*_STDOUT_MISSING`, strict JSON 파싱 실패(중복 키 포함)면 `*_STDOUT_UNPARSEABLE`, 파싱 결과가 **`type(parsed) is not dict`**(유효 JSON `null` → `None` 포함)이면 `*_STDOUT_NOT_OBJECT`를 **반드시 오류로 기록**한 뒤 `None`을 반환합니다. `None` 반환 시 정합성 검사를 건너뛰는 경로는 이제 오류가 이미 기록돼 있어 결과가 `REJECTED`됩니다.
- **mount**: `MOUNT_STDOUT_NOT_OBJECT`(JSON `null`, `D56`)·`MOUNT_STDOUT_MISSING`(`D65`) 거부. 상하위 비교는 Python `==` 대신 **`canonical_bytes(parsed_mount) == canonical_bytes(mount_detail)`** — `true`와 `1`, `0`과 `false`가 다릅니다(`D61`, `D61b`; 변환 불가 시 `MOUNT_CANONICALIZATION_FAILED`).
- **workspace**: `WORKSPACE_STDOUT_NOT_OBJECT`(JSON `null`, `D57`)·`WORKSPACE_STDOUT_MISSING`(`D59`) 거부. 정상 시 `dummy_created_and_removed is True`·`c1_created is False`·`created_root == not root_preexisting`는 기존 `D27~D29` 유지.
- **immutable(실행된 경우)**: `IMMUTABLE_STDOUT_NOT_OBJECT`(JSON `null` `D58`, 배열 `D66`)·`IMMUTABLE_STDOUT_MISSING`(`D60`) 거부. `exit_code`는 정확한 int 0, `cleanup == COMPLETED`, `set_rc == 0`이면 **`clear_rc`가 정확한 int 0**이어야 합니다 — `false`(bool)는 `IMMUTABLE_CLEAR_FAILED`(`D62`), 누락도 `IMMUTABLE_CLEAR_FAILED`(`D67`). **정식 `NOT_INSTALLED` 분기(`exit_code: null` + `error: NOT_INSTALLED`)는 그대로 허용**(`D64`)하며, `chattr` 미지원 기록(`D32`)도 유지.
- **스키마**: `$defs.mandatory_success`에 `required: ["truncated"]`를 명시(Astra 권고 반영, `D68`). Python 의미 검사(9개 필수 명령 int 0·truncated 정확히 False·error/errno 거부)는 그대로 이중화 유지.
- **양성 대조**: 정상 mount·workspace·실행된 immutable(set_rc 0, clear_rc 0) 측정은 `ACCEPTED_FOR_REVIEW`(`D63`), 미설치 분기는 `ACCEPTED_FOR_REVIEW`(`D64`).

### 2.3 비차단 보강 (Astra §9.4 권고)

- `tests/render_final_candidate.py`: 숫자 정규식을 `re.fullmatch(r"[1-9][0-9]{0,19}", value)`로 강화, 렌더 전 **검토 템플릿 SHA-256**(`f6b8a609…`) 일치 확인, 렌더 후 템플릿 대비 **변경 라인이 정확히 4개 핀 위치뿐**이고 각 라인이 해당 토큰 치환과 일치하는지 확인.

---

## 3. 전체 회귀 시험 결과 요약 (`06-REGRESSION-TEST-LOG.txt`)

| 계층 | 내용 | R1 | R2 | R2.1 | PASS | FAIL |
|---|---|---:|---:|---:|---:|---:|
| A — 정적 구조 | 템플릿/렌더 후보/스크립트/스키마, bash -n, py_compile, 정책 스캔 | 23 | 25 | 25 | 25 | 0 |
| B — 게이트 | `if:` 표현식 모델 + 정확 대소문자 Bash 가드(대소문자 변형 음성 포함) | 19 | 28 | 28 | 28 | 0 |
| C — 프로브 모델 | 격리 샌드박스 14 시나리오(R1과 동일) | 14 | 14 | 14 | 14 | 0 |
| D — 결과 검증 | N03: 양성 7 / 음성 60 / 자체시험 3. R2 `D00~D55` 유지 + `D56~D68` 14건(R2.1 null·누락·자료형) | 18 | 56 | 70 | 70 | 0 |
| E — 1회성 통제 | N01: R2 `E01~E28` 유지 + `E29~E42` 14건(영속 소비·동시성·실패·GO 재검증·미해결 종료) | 0 | 28 | 42 | 42 | 0 |
| F — 패키지·출처 | R2 `F01~F07` 유지 + `F08~F10`(R2 원본 무수정·무변경 산출물 바이트 동일·R2.1 경계 표기) | 0 | 7 | 10 | 10 | 0 |
| **합계** | | **74** | **158** | **189** | **189** | **0** |

- **R2 158건은 전부 유지·통과**했습니다(E12·E13·E17·E23·E27은 R2.1의 영속 소비·closure API에 맞춰 같은 의미로 적응, 06 로그 `R2→R2.1 ID 매핑` 참조). 신규 표적 시험 **31건**(`D56~D68` 14, `E29~E42` 14, `F08~F10` 3)이 추가됐습니다.
- `tests/r2_regression_harness.py`는 로컬 호스트를 GitHub hosted runner로 간주하지 않으며, 네트워크 호출·GitHub 쓰기·워크플로 등록·dispatch를 전혀 수행하지 않습니다.

---

## 4. 판정 요청 항목

1. **`DG3P-N01`** — ① `mark-requested`의 영속 소비(잠금·재조회·배타 표식 `O_EXCL`+fsync+재읽기·레코드 원자 영속·재읽기)가 "동일 승인 파일 재사용 시 항상 재소비 거부"를 실제 CLI 수준에서 보장하는지(`E29~E32`·`E42`), ② 소비 시점 GO 재검증(`E33`·`E34`), ③ 미해결 종료 보존(`E36~E38`), ④ "not server-side exactly-once" 경계가 유지되는지.
2. **`DG3P-N03`** — `require_stdout_object` fail-closed 처리와 canonical 자료형 비교, `clear_rc` 정확한 int 0, 정식 `NOT_INSTALLED` 분기 유지가 Astra 정적 반례 1~3과 type-confusion을 모두 차단하는지(`D56~D68`), 스키마 `mandatory_success.required: truncated` 반영이 적정한지.
3. **기존 CLOSED 4건**(`DG3P-N02`·`M01`·`M02`·`M03`)과 `02-PROBE-SCRIPT.py`·`01-PROBE-WORKFLOW.yml`이 R2 바이트 그대로임을 `05-R2-TO-R2.1.diff`·`F04`·`F08`·`F09`로 확인해 주세요(재개 불필요).
4. **최종 스캔·체크섬** — 최종 밀봉 바이트 `07-FINAL-SENSITIVE-SCAN.json` `PASS_0_HITS`, `SHA256SUMS.txt` 자기 제외 전 항목.
5. **잔여 선행조건** — HK-E01~E04(숫자 핀 2종·기본 브랜치·정책·비용·최종 커밋)는 R2와 동일하게 미확정이며, 최종 렌더는 HK-E01 이후 `tests/render_final_candidate.py`로만 수행합니다.

표준 문구: "안전 경계(보안/격리·데이터 손상·거짓 합격 위험)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동(PRE-A)에 가장 빠른 최소 경로로 판정·권고해 주세요."

---

## 5. 회신 형식 (요청)

- 상세 기술 검토 보고서 본문(판정표·근거·잔여 지적) + 맨 끝 기계 검증용 요약 JSON 블록(`IAAS-ASTRA-REPLY-V1`, `in_reply_to: IAAS-DG3-PROBE-PREP-20270101-R2.1`, `approval_issued: false`, `dg3_authorized: false`).
- 요약 JSON에는 `DG3P-N01`·`DG3P-N03`의 재판정(`CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED`)과 사유, 기존 CLOSED 4건 유지 여부, `d03_mixed: false`·`iaas_only: true`를 포함해 주세요.
- 실제 실행 승인·등록·dispatch·비용 확정은 이 요청 범위가 아니며, `approval_issued: false`·`EXECUTION: BLOCKED`를 유지합니다.
