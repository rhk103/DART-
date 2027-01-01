# 08 — IAAS DG-3 PREP R2.2 N01 최종 국소 보완 독립 검토 요청서 (`IAAS-DG3-PROBE-PREP-20270101-R2.2`)

- 회신 대상: Astra **Handover v14.29** (`IAAS-DG3-PROBE-PREP-20270101-R2.1` Round 2.1 독립 재검토, 판정 **CONDITIONAL** — `DG3P-N01` PARTIAL 1건 / `DG3P-N02`·`DG3P-N03`·`DG3P-M01`·`DG3P-M02`·`DG3P-M03` CLOSED 5건; 원문 `/workspace/iaas-interop/inbox/IAAS-DG3-PROBE-PREP-20270101-R2.1/reply-raw.txt`, sha256 `a093713d2ea9c6f07803e3494da1bef9fe85627d94ede4f346a2214d603be474`)
- 요청 케이스 ID: `IAAS-DG3-PROBE-PREP-20270101-R2.2` · 선행 기준선: `Handover v14.29` · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 최종 승인권자: `HK`(단독)
- 상태: **로컬 준비 후보 R2.2 / NOT AUTHORIZED / NOT EXECUTED** — GitHub 쓰기 `0회` · 워크플로 등록 `0회` · `workflow_dispatch` `0회` · `rhk103-iaas-lab` 쓰기/등록/실행 `0회` · 게시 `0회`
- 경계: `approval_issued: false` · `dg3_authorized: false` · `dg4/5/6: false` · `PRE_A: NOT_RUN` · `EXECUTION: BLOCKED` · `d03_mixed: false` · `iaas_only: true`
- 대응 범위: **`DG3P-N01`의 최종 잔여 1건(소비 시점의 실제 시각 결속·최신 증거 결속·운영 `--now` 분리·HK 클릭 시점 확인)** 만 Astra 권고 `R2.1_FINAL_TARGETED_DELTA` 그대로 국소 보완. 새 설계·별도 DB·외부 서비스 없음. **CLOSED 5건(`DG3P-N02`·`N03`·`M01`·`M02`·`M03`)과 `01-PROBE-WORKFLOW.yml`(`f6b8a609…`)·`02-PROBE-SCRIPT.py`(`e98e6351…`)·`04-RESULT-VALIDATOR.py`(`d1bd87d3…`)·`tests/dg3-capability-result.schema.json`(`e6318823…`)·`tests/render_final_candidate.py`(`2d888b14…`)·`tests/sensitive_scan.py`(`ce35910e…`)는 R2.1 바이트 그대로 무수정**입니다.

> **검토 요청 표준 문구(원문):**
> "안전 경계(보안/격리·데이터 손상·거짓 합격 위험)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동(PRE-A)에 가장 빠른 최소 경로로 판정·권고해 주세요."

이 요청은 **독립 기술 검토 의견 수집**용이며 승인 발급·실제 등록·dispatch·제품 실행을 요청하지 않습니다. 변경분(`DG3P-N01` 잔여 1건)과 변경 파일 3개(`05-R2.1-TO-R2.2.diff`), 표적 시험(`E43`·`E44`·`E44b`·`E45`·`E46`·`E47`)에 집중해 판정해 주세요.

---

## 1. 이 패키지의 파일 (`/workspace/downloads/iaas-dg3-probe-prep-r2-2-20270101/`)

| 파일 | 역할 | R2.1 대비 |
|---|---|---|
| `00-DG3-PREP-R2.2-SUMMARY.md` | R2.2 보완 종합 보고(잔여 1건 조치·시험 매핑·잔여 미확인·경계) | 재작성(R2.2) |
| `01-PROBE-WORKFLOW.yml` | R2 `PROBE-PATCH-02` 템플릿(정확 대소문자 Bash 6개 가드, 숫자 핀 자리표시자) | **무수정** (`f6b8a609…`) |
| `02-PROBE-SCRIPT.py` | R1/R2/R2.1과 바이트 동일(`e98e6351…`). `PROBE-PATCH-01` 유지, 측정 로직 변경 없음 | **무수정** |
| `03-ONE-SHOT-DISPATCH-CONTROL.md` | **N01**: 잠금 내부 evidence·실제 UTC 확정(§3.1), 운영 `--now` 제거, `click-check` 절차(§4.2 6항), R2.2 종료 기준 대응(§7) | 수정 |
| `04-RESULT-VALIDATOR.py` | **N03**: R2.1 검증기 그대로(바이트 동일) | **무수정** (`d1bd87d3…`) |
| `05-R2.1-TO-R2.2.diff` | **R2.1 → R2.2 변경 파일 unified diff** (변경 3파일 + 무변경 6파일 sha256 핀 기록) | 신규 |
| `06-REGRESSION-TEST-LOG.txt` | 전체 재시험 로그(**197/197 PASS**, 0 FAIL) — A/B/C/D/E/F 6계층 | 재생성 |
| `07-FINAL-SENSITIVE-SCAN.json` | 최종 밀봉 바이트 전 파일 스캔 매니페스트(별도 파일, **PASS_0_HITS**) | 재생성 |
| `08-REVIEW-REQUEST.md` | 이 검토 요청서 | 재작성(R2.2) |
| `SHA256SUMS.txt` | 자기 제외 체크섬 목록(전 파일, 14항목) | 재생성 |
| `tests/dg3-capability-result.schema.json` | R2.1 스키마 그대로(바이트 동일, `mandatory_success.required: truncated`) | **무수정** (`e6318823…`) |
| `tests/r2_regression_harness.py` | A~F 오프라인 회귀·음성 대조 시험 하네스(R2.2 표적 시험 `E43`~`E47`, `F11`·`F12` 추가) | 수정 |
| `tests/one_shot_dispatch_control.py` | **N01** 상태머신·게이트 검증기(잠금 내부 evidence 재읽기·실제 UTC 확정, 운영 `--now` 제거, `pre_click_check`/`click-check` 추가, R2.1 영속 표식·레코드 영속 설계 유지) | 수정 |
| `tests/render_final_candidate.py` | R2.1 렌더러 그대로(바이트 동일) | **무수정** (`2d888b14…`) |
| `tests/sensitive_scan.py` | R2.1 스캔 생성기 그대로(바이트 동일) | **무수정** (`ce35910e…`) |

---

## 2. 잔여 지적별 조치 (판정 요청 항목)

### 2.1 `DG3P-N01` PARTIAL — 소비 시점의 실제 시각·최신 증거 결속 (`R2.1_FINAL_TARGETED_DELTA`)

Astra v14.29 §4.3 필수사항 A·B·C와 §14 전달용 최종 국소 보완 권고 1~6을 그대로 반영했습니다.

1. **필수사항 A — 실제 운영의 시각 지정 분리**
   - 운영 CLI `mark-requested`에서 `--now` 옵션을 **제거**했습니다(전달 시 argparse `unrecognized arguments`, 종료코드 2, 레코드·표식 무변경; `--help`에도 `--now` 없음 — `E45`).
   - 함수 `mark_requested(..., clock=None, now=None)`의 `clock`/`now`는 **in-process 합성 시험 전용**이며 CLI는 전달하지 않습니다.
   - 소비 시각은 `flock(LOCK_EX)` 획득 → 표식 확인 → 권위 레코드 재읽기 → evidence 재읽기 **뒤**에 실제 시스템 UTC로 확정합니다(`now_basis: SYSTEM_UTC_AFTER_LOCK`). 잠금 전에 `now_ts`를 계산하는 경로를 제거했습니다.
   - 표식 `consumed_at_utc`·`REQUEST_ATTEMPTED` 이벤트 `ts`·결과 `consumed_at_utc`에 그 같은 검사 시각을 사용합니다(`E42`·`E46`).

2. **필수사항 B — 잠금 내부의 증거 확정**
   - 운영 CLI는 evidence를 잠금 전에 로드하지 않고 **경로만** 소비 함수에 전달합니다(`mark_requested(..., evidence_path=args.evidence)`). `mark_requested`는 잠금 획득·표식 확인·권위 레코드 재읽기 이후에 `--evidence` 파일을 `read_text` → `json.loads` → dict 확인까지 **잠금 내부에서** 재읽기하고, 그 최신 evidence로 `pre_dispatch_check` 전체를 다시 평가합니다.
   - 실패는 모두 표식 생성 전 `REFUSED`입니다: 읽기 실패 `EVIDENCE_READ_FAILED`, JSON 파싱 실패 `EVIDENCE_UNPARSEABLE`, 비객체 `EVIDENCE_NOT_OBJECT`, 필수 키·조건·승인 창 불충족 `PREDISPATCH_NOT_GO_AT_CONSUMPTION`(+ `blockers`).
   - 잠금 대기 중 evidence가 바뀐 경우: 조건이 false가 되면 `REFUSED`(`E44` — cost/policy/usage 3종), 바뀌었지만 여전히 유효하면 최신 evidence를 전체 재검사해 1회 소비하고 결과 `evidence_sha256`이 최신 파일 해시와 일치합니다(`E44b`).
   - 소비 결과에 `now_basis`, `evidence_source`(`EVIDENCE_FILE_REREAD_IN_LOCK`), `evidence_sha256`을 기록합니다.

3. **필수사항 C — 실제 HK 클릭 시점**
   - 읽기 전용 `pre_click_check` / CLI `click-check --record --evidence --marker-dir`를 추가했습니다. 소비된 `REQUEST_ATTEMPTED` 레코드 + 이 레코드 다이제스트에 결합된 소비 표식 PRESENT + 현재 evidence의 승인 창·비용·정책·사용량 조건이 실제 현재 UTC에서 모두 성립할 때만 `CLICK_PERMITTED`(rc 0, `dispatch_permitted: true`)를 반환합니다.
   - 승인 창 만료(`NOW_OUTSIDE_APPROVAL_WINDOW`), 정책/비용/사용량 조건 악화, 표식 부재/손상, 미소비 레코드는 `CLICK_FORBIDDEN`(rc 1, `dispatch_permitted: false`, `rearmed: false`, `marker_retained: true`, `blockers`). 레코드·표식은 변경하지 않으며 재무장·재요청을 허용하지 않습니다(`E47`). 운영 문서 §4.2 6항에 `CLICK_FORBIDDEN` 시 금지 행동(dispatch 금지·소비 표식 유지·재무장 금지·상태 및 사유 기록·필요시 HK 별도 재결정)을 명시했습니다.

4. **기존 영속 설계 무변경**
   - 표식 파일명(`approval_id`만 결정)·`O_WRONLY|O_CREAT|O_EXCL`·`flock`·fsync·재읽기·레코드 원자적 교체·`closure`는 R2.1과 동일합니다. `control_version`(`iaas.dg3.one_shot_control.2`)·표식 `schema`(`iaas.dg3.consumption_marker.1`)·레코드 스키마도 동일합니다(`E29~E42`, `E47`, `F12`). `pre_dispatch_check`는 evidence 조건 검사만 `_evidence_condition_blockers()`로 분리했으며 blocker 문자열·동작은 R2.1과 같습니다(`E01~E11` 유지).

---

## 3. 전체 회귀 시험 결과 요약 (`06-REGRESSION-TEST-LOG.txt`)

| 계층 | 내용 | R1 | R2 | R2.1 | R2.2 | PASS | FAIL |
|---|---|---:|---:|---:|---:|---:|---:|
| A — 정적 구조 | 템플릿/렌더 후보/스크립트/스키마, bash -n, py_compile, 정책 스캔 | 23 | 25 | 25 | 25 | 25 | 0 |
| B — 게이트 | `if:` 표현식 모델 + 정확 대소문자 Bash 가드(대소문자 변형 음성 포함) | 19 | 28 | 28 | 28 | 28 | 0 |
| C — 프로브 모델 | 격리 샌드박스 14 시나리오(R1과 동일) | 14 | 14 | 14 | 14 | 14 | 0 |
| D — 결과 검증 | N03: 양성 7 / 음성 60 / 자체시험 3. R2.1 `D00~D68` 그대로 | 18 | 56 | 70 | 70 | 70 | 0 |
| E — 1회성 통제 | N01: R2.1 `E01~E42` 유지 + `E43`·`E44`·`E44b`·`E45`·`E46`·`E47` 6건(잠금 내부 시각·증거 결속, 운영 `--now` 거부, click-time guard) | 0 | 28 | 42 | 48 | 48 | 0 |
| F — 패키지·출처 | R2.1 `F01~F10` 유지 + `F11`(R2.1 원본 무수정)·`F12`(R2.1 CLOSED 산출물 바이트 동일) | 0 | 7 | 10 | 12 | 12 | 0 |
| **합계** | | **74** | **158** | **189** | **197** | **197** | **0** |

- **R2.1 189건은 전부 유지·통과**했습니다(E29~E42는 R2.2 운영 CLI 계약 — `mark-requested` `--now` 없음·실시간 창 evidence·`check` `--now` 생략 — 에 맞춰 같은 의미로 적응, 06 로그 `R2.1->R2.2 ID mapping` 참조). 신규 표적 시험 **8건**(`E43`·`E44`·`E44b`·`E45`·`E46`·`E47` 6건 + `F11`·`F12` 2건)이 추가됐습니다.
- **R2.1 결함 재현 대조**: 같은 잠금 대기 시나리오(`E43`)를 R2.1 `tests/one_shot_dispatch_control.py`에 `--now <시작 시각>`으로 실행하면 `REQUEST_ATTEMPTED_OK`로 소비가 성공(잠금 전 시각 재사용 결함 실재)하고, R2.2의 같은 시나리오는 `REFUSED`입니다. 대조 스크립트는 봉인 패키지 밖 `/workspace/dg3-r2_2-work/smoke_r22.py`에 있습니다.
- `tests/r2_regression_harness.py`는 로컬 호스트를 GitHub hosted runner로 간주하지 않으며, 네트워크 호출·GitHub 쓰기·워크플로 등록·dispatch를 전혀 수행하지 않습니다.

---

## 4. 판정 요청 항목

1. **`DG3P-N01` 잔여** — ① 잠금 획득 후 실제 시스템 UTC와 잠금 내부 재읽기 evidence로 GO를 재검사하는지(`E43`·`E44`·`E44b`·`E46`), ② 운영 `mark-requested`에 임의 `--now`가 허용되지 않는지(`E45`), ③ 표식 `consumed_at_utc`·이벤트 `ts`가 실제 검사 시각인지(`E42`·`E46`), ④ 소비 후 실제 클릭 전 승인 창 만료·조건 변경 시 `CLICK_FORBIDDEN`·표식 유지·재무장 금지가 성립하는지(`E47`), ⑤ R2.1 영속 표식·레코드 영속 설계가 무변경인지(`E29~E42`·`F12`).
2. **기존 CLOSED 5건**(`DG3P-N02`·`N03`·`M01`·`M02`·`M03`)과 `01-PROBE-WORKFLOW.yml`·`02-PROBE-SCRIPT.py`·`04-RESULT-VALIDATOR.py`·`tests/dg3-capability-result.schema.json`·`tests/render_final_candidate.py`·`tests/sensitive_scan.py`가 R2.1 바이트 그대로임을 `05-R2.1-TO-R2.2.diff`·`F11`·`F12`로 확인해 주세요(재개 불필요).
3. **비차단 권고 R21-ADV01~03** — R2.2는 실행 코드 변경이 없으며, diff·문서는 행 수 메타데이터를 주장하지 않고 바이트 기준 sha256만 기록합니다. 후속 백로그 유지 여부만 확인해 주세요.
4. **최종 스캔·체크섬** — 최종 밀봉 바이트 `07-FINAL-SENSITIVE-SCAN.json` `PASS_0_HITS`, `SHA256SUMS.txt` 자기 제외 14항목.
5. **잔여 선행조건** — HK-E01~E04(숫자 핀 2종·기본 브랜치·정책·비용·최종 커밋)는 R2.1과 동일하게 미확정이며, 최종 렌더는 HK-E01 이후 `tests/render_final_candidate.py`로만 수행합니다.

표준 문구: "안전 경계(보안/격리·데이터 손상·거짓 합격 위험)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동(PRE-A)에 가장 빠른 최소 경로로 판정·권고해 주세요."

---

## 5. 회신 형식 (요청)

- 상세 기술 검토 보고서 본문(판정표·근거·잔여 지적) + 맨 끝 기계 검증용 요약 JSON 블록(`IAAS-ASTRA-REPLY-V1`, `in_reply_to: IAAS-DG3-PROBE-PREP-20270101-R2.2`, `approval_issued: false`, `dg3_authorized: false`).
- 요약 JSON에는 `DG3P-N01`의 재판정(`CLOSED`/`PARTIAL`/`OPEN`/`NOT_VERIFIED`)과 사유, 기존 CLOSED 5건 유지 여부, `d03_mixed: false`·`iaas_only: true`를 포함해 주세요.
- 실제 실행 승인·등록·dispatch·비용 확정은 이 요청 범위가 아니며, `approval_issued: false`·`EXECUTION: BLOCKED`를 유지합니다.
