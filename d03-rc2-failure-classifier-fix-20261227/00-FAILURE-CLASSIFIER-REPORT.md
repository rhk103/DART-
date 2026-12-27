# 00. D-03 RC2 59실패 다축 비교기 교정 보고 (`EXT-RC2-03`)

- 작성: 2026-12-27 (KST)
- 승인 근거: **`D-03 외부 독립 기술감사 v8.25` §17 [3]~[4] 최종 수락 검증 승인** (2026-12-27 23:45 KST, hk 승인 완료)
- 원문 감사 문서: `/workspace/attachments/2026-12-27/Pasted text-0b9b0f587aa74b448e8ece9c8f33aad3.txt` (§8~§12, §17 [3]~[4])
- 범위: **실패 분류기 교정 및 기존 로그 재분류만.** 제품 코드 변경 **0건**, 전체 시험 재실행 **0회**(기존 실행 로그 사용).
- 산출물 위치: `/workspace/downloads/d03-rc2-failure-classifier-fix-20261227/`

> **한 줄 결론** — 기존 `tests/classify-59-failures.py` 가 구조적으로 반환할 수 없던 분류(신규·기대충돌·실제 미해결·정책미결)와 v228 존재 여부로 대신 계산하던 `newVsRc1` 을 제거한 교정 비교기 `compare_failures_v2.py` 를 작성하고(자체 단위 시험 **20/20 PASS**), v228·RC1·RC2 기존 로그 3종으로 양방향 집합 비교와 다축 독립 분류를 다시 계산했다. 3쌍(v228↔RC1, RC1↔RC2, v228↔RC2) 모두 **new 0 · resolved 0 · changedCause 0 · unchanged 59** 로 동일하다. RC2 59건의 다축 집계는 **baseline EXISTING 59 · NEW 0 · RESOLVED 0 · CHANGED_CAUSE 0 / technicalCause ENVIRONMENT_BLOCKED 54 · ASSERTION_MISMATCH 4 · SNAPSHOT_DRIFT 1 / businessDisposition EXPECTATION_CONFLICT 4 · UNVERIFIED 55 · OUT_OF_SCOPE 0** 이다. DB 미연결 54건은 `OUT_OF_SCOPE` 가 아니라 `ENVIRONMENT_BLOCKED`(검증 미완료·정확성 PASS 아님)로 명칭을 교정했고, `v223eval IND222-41` deferredFail 1건은 **L4 공개 계약 별도 미결**로 보존했다(해소 처리·미해결 0건 자동 표시 금지).

---

## 1. 경계 준수와 입력 지문

| 항목 | 작업 전 | 작업 후 | 판정 |
|---|---|---|---|
| `downloads/d03-v228-impl-20261227` (38파일) 디렉터리 트리 지문 | `368394b640e538e08b0daba72247b68be89f769e07a8d3aef48416a7b2cb6f88` | 동일 | 무변경 |
| `downloads/d03-v228-rc1-impl-20261227` (48파일) 디렉터리 트리 지문 | `c0dcb3ffb51ed12e1c3c53aa5a007d42c3c33d024a82dff24afa29665f7c462a` | 동일 | 무변경 |
| `downloads/d03-v228-rc2-impl-20261227` (67파일) 디렉터리 트리 지문 | `53d35bed970570a519d75cf269a3ab2bec00ab27558a69ea4c0b961921d329da` | 동일 | 무변경 |
| `/workspace/dart` HEAD | `2d06f5234018261301610ca72474a69fda299223` | 동일 (untracked `BLOCKED.md`·`reports/` 2건은 작업 전부터 존재) | 무변경 |
| 운영 DB · 외부 수집 · GitHub · Codex | — | 호출 0건 | 준수 |
| 임시 폴더 `/workspace/.tmp/d03_rc2_cls/` | — | 종료 시 삭제 | 준수 |

주요 입력 파일 지문(작업 전후 동일, 원본 무변경):

| 파일 | sha256 |
|---|---|
| `downloads/d03-v228-rc2-impl-20261227/tests/classify-59-failures.py` | `959d7061cbe846ee2e7051d6257439f88ea24480c87cf8f3b73d888e2ebbc869` |
| `downloads/d03-v228-rc2-impl-20261227/results/59-failures-classification-rc2.md` | `89bcad15a219e808c1fb1b19da43b646a6453f1caf90716f570702d13a23a89f` |
| `downloads/d03-v228-rc2-impl-20261227/results/59-failures-classification-rc2.json` | `308cbb4de0ee6a097ada27f313329c3d1eeece603784d6e1e13a098c8009c98a` |
| `downloads/d03-v228-impl-20261227/results/full-node-test-v228.log` | `4e5aef586be0bd3e40776faf01f0b6d904fd88d9b20ab7297e1d1ea348e9aac1` |
| `downloads/d03-v228-rc1-impl-20261227/results/full-node-test-rc1.log` | `c2642d8160fd50398127aa36ed83800c1343832471d92688232e0e8692f4a20b` |
| `downloads/d03-v228-rc2-impl-20261227/results/full-node-test-rc2.log` | `479347b0736bb04ba159809c5554cbc5211285de4ca875f3224d8aa1a85f12d8` |
| `downloads/d03-v228-rc2-impl-20261227/results/v223eval-rc2.json` | `4d736cc09b5d656ae14c7333d28a3a54cd62f6c1d9ea01f23ea1e9f638e9750b` |

---

## 2. 기존 분류기 결함 → 교정 비교기 대응

기존 `tests/classify-59-failures.py`(107줄, 지문 `959d7061…`)를 직접 확인한 결과와 교정 내용이다.

| # | 기존 `classify-59-failures.py` 결함 | 교정 `compare_failures_v2.py` 대응 | 검증 |
|---:|---|---|---|
| 1 | **분기 미존재** — `classify()`(L49–63)가 반환하는 값은 `범위외`·`기존`·`미분류` 3종뿐. `신규`·`기대충돌`·`실제 미해결`·`정책미결` 을 반환하는 코드가 없어 집계 0은 계산값이 아님 | 세 축 독립 분류(`FailureDisposition`)를 실제 계산. `baseline` 은 양방향 집합 비교, `technicalCause` 는 오류 원문 규칙, `businessDisposition`·`evidenceRef` 는 독립 근거표(`evidence-disposition-table.json`)에서 부여 | 단위 시험 20/20 |
| 2 | **`newVsRc1` 이 RC1을 비교하지 않음** — L82 `sum(1 for r in rows if not r["alsoFailedInV228"] and r["classification"] != "신규")`: v228 존재 여부로 계산하고 신규 분류를 제외 | `compare_failures(before, after)` 양방향 집합 비교를 `v228↔RC1`·`RC1↔RC2`·`v228↔RC2` 3쌍에 대해 실제 계산 (`new`, `resolved`, `changedCause`, `unchanged`) | 3쌍 모두 0/0/0/59 |
| 3 | **고정 출력문·시험 숫자** — L92 `1289 tests · 1228 pass · 59 fail · 2 skip — 실패 ID 집합은 v228·RC1 과 완전 동일(신규 0·소멸 0)`, L94 `전 59건 원인 텍스트 동일` | TAP 하단 총계(`# tests/pass/fail/skipped/suites`)를 파싱해 표시하고, `fail != not ok 줄 수` 또는 `tests != ok+not ok` 이면 예외로 중단. 판정 문구(`pairwise_sentence`)는 실제 계산값이 0일 때만 "동일"을 출력하고, 모든 수치·문구를 계산값으로 삽입 | `TestDynamicOutput.test_pairwise_sentence_uses_computed_numbers`, `TestTapStructure.test_tap_totals_mismatch_raises` |
| 4 | **시험 식별자 충돌** — L46–47 `m1 = {f["name"]: f for f in rc1}` / `m0 = {…}`: 이름 단독 키, 동명 시험은 덮어쓰기. 파일·suite 미구분 | `(relative_file, suite_path, name)` 복합 키 `TestKey`. 중복이면 `DuplicateTestIdentityError` 로 중단. `level` FILE/SUITE/TEST 구분. TAP 들여쓰기로 중첩 suite 경로 파싱 | `test_duplicate_identity_raises`, `test_same_name_in_different_file_is_not_duplicate`, `test_nested_suite_path`, `test_suite_path_separates_same_name` |
| 5 | **오류 절단 비교** — L33 error 블록 join 후 `[:200]`, L36 `detail[:220]`·`cause[:220]`, L74 `rc2Cause[:200]`. 88건 스냅샷 목록처럼 장문 오류의 뒷부분 차이를 놓침 | 절단 없는 `raw_error` 보존 + `normalize_error`(비본질 정보만: 임시 루트·상대경로 접두·빌드 dist 번들 위치·PID·로그 시각·ANSI·줄 앞뒤 공백) 후 **전체 오류 원문** `comparison_text` 비교. 표시용 요약은 `displaySummary` 별도 필드(≤160자) | `test_long_error_tail_difference_detected`, `test_error_not_truncated_in_record`, `test_normalization_strips_noise_but_preserves_values` |
| 6 | **파일 단위 실행 실패와 개별 시험 실패 미구분** — location basename만 `file` 로 기록 | `level` FILE(파일 실행 실패: 이름=파일 경로, location `:1:1`) / SUITE / TEST 구분. FILE 실패는 앞선 stderr 주석 블록(`# Error: …`)을 원문으로 보존해 `DATABASE_URL must be set`·`ECONNREFUSED` 판별에 사용 | `test_file_level_vs_test_level_distinguished` |
| 7 | **역방향(소멸) 검증 부족** — RC2 행만 순회하고 RC1에서 사라진 실패를 대조하지 않음 | `resolved = before − after` 집합과 `new = after − before` 집합을 양방향 계산하고 분할 합 `assert` | `test_new_and_resolved_bidirectional` |
| 8 | **범위외 54** — `범위외` 로 분류 | `ENVIRONMENT_BLOCKED`(technicalCause) + `UNVERIFIED`(businessDisposition). **`OUT_OF_SCOPE` 아님·검증 미완료·정확성 PASS 아님** 명시 | `test_environment_blocked_separation`, `test_environment_blocked_not_out_of_scope_and_not_pass` |
| 9 | **deferredFail·미결 계약 부재** | `v223eval-rc2.json` 의 `deferredFail: true` 항목을 `deferredContracts` 로 추출해 별도 미결로 보존(해소 처리 금지) | 산출 JSON `deferredContracts` |

### 2.1 기존 산출 vs 교정 산출 (숫자 대조)

기존 `59-failures-classification-rc2.json` `summary`(무변경 원본):

```json
{"total": 59, "byClassification": {"기존": 5, "신규": 0, "기대충돌": 0, "실제 미해결": 0, "정책미결": 0, "범위외": 54},
 "causeChangedVsRc1": 0, "newVsRc1": 0, "alsoInV228": 59}
```

교정 `59-failures-multi-axis-rc2.json` `summary`:

| 축 | 값 (실제 계산값) |
|---|---|
| 총계 | 59 (FILE 48 · TEST 11 · SUITE 0) |
| **baseline** | EXISTING **59** · NEW **0** · RESOLVED **0** · CHANGED_CAUSE **0** |
| **technicalCause** | ENVIRONMENT_BLOCKED **54** · PRODUCT_BEHAVIOR **0** · SNAPSHOT_DRIFT **1** · ASSERTION_MISMATCH **4** · UNKNOWN **0** |
| **businessDisposition** | EXPECTATION_CONFLICT **4** · PRODUCT_DEFECT **0** · POLICY_PENDING **0** · OUT_OF_SCOPE **0** · UNVERIFIED **55** |
| 양방향 비교 (3쌍 모두) | new 0 · resolved 0 · changedCause 0 · unchanged 59 |

- 기존 단일 분류(`기존 5 / 신규 0 / 기대충돌 0 / 실제 미해결 0 / 정책미결 0 / 범위외 54`)와 달리, 교정 분류는 **"v228 기준선부터 있던 실패(EXISTING)"** 와 **"원문·계약과 충돌하는 기대(EXPECTATION_CONFLICT)"** 를 동시에 표기한다. 실제로 `#462`·`#467`·`#862`·`#1072` 4건이 EXISTING + EXPECTATION_CONFLICT 이다.
- 기존 `기대충돌 0` 은 충돌이 없어서가 아니라 **충돌을 낼 코드 경로가 없어서 0** 이었다. 교정 후 근거표 기반으로 4건이 EXPECTATION_CONFLICT 로 계산됐다.

---

## 3. 양방향 집합 비교 결과 (기존 로그 3종)

### 3.1 TAP 총계 (파서 교차 검증 통과)

| 로그 | tests | pass | fail | skipped | suites | 판정 |
|---|---:|---:|---:|---:|---:|---|
| v228 `full-node-test-v228.log` | 1289 | 1228 | 59 | 2 | 0 | footer `fail` = `not ok` 59줄, `tests` = `ok`+`not ok` 1289줄 |
| RC1 `full-node-test-rc1.log` | 1289 | 1228 | 59 | 2 | 0 | 동일 일치 |
| RC2 `full-node-test-rc2.log` | 1289 | 1228 | 59 | 2 | 0 | 동일 일치 |

### 3.2 양방향 집합 비교 (교정 계산값)

| 비교 | 기준 건수 | 후보 건수 | new | resolved | changedCause | unchanged | 판정 |
|---|---:|---:|---:|---:|---:|---:|---|
| v228 ↔ RC1 | 59 | 59 | 0 | 0 | 0 | 59 | 동일(차이 0) |
| RC1 ↔ RC2 | 59 | 59 | 0 | 0 | 0 | 59 | 동일(차이 0) |
| v228 ↔ RC2 | 59 | 59 | 0 | 0 | 0 | 59 | 동일(차이 0) |

- **정규화 전 전체 원문(`raw_error`)은 세 로그 사이 59건 중 56건이 문자열로 달랐다.** 차이는 전부 비본질 정보다: 격리 트리 루트(`/workspace/.tmp/d03_v228_*_impl/`), 번들 빌드 위치(`dist/app.mjs:64506` 등 줄·열), 상대경로 접두(`../../../../../dart/lib/...` vs `../../lib/...`), 노드/로그 PID, 로그 시각, `RC1` 의 번들 분할(`power-map-backfill.mjs` vs `app.mjs`).
- 비본질 정보만 정규화한 뒤에는 **59건 전부 원인 동일(unchanged 59)** 이다. 정규화 후에도 비본질 스택 프레임 형태만 다른 건이 v228↔RC1 1건·RC1↔RC2 1건(`power-map-backfill-isolation.test.mjs`, RC1 번들 분할), v228↔RC2 0건이며, 이는 `changedCause` 판정에서 제외하고 별도 정보(`normalizedStackTextDiffCount`)로만 기록했다.
- 정규화 규칙(단위 시험으로 보존 검증): 임시 루트→`<ROOT>/`, 상대경로 접두→`<UP>/`, 빌드 dist 번들 참조→`dist/<BUNDLE>.mjs:<LOC>`, PID→`(node:<PID>)`·`(<PID>)`, 로그 시각→`[<TIME>]`, ANSI 색상 제거, 줄 앞뒤 공백. **금액·기대값·실제값·접수번호(예: 20260813001226)·회차·오류 코드(ERR_ASSERTION·ECONNREFUSED)·diff 본문(`+ actual - expected`)은 보존.**

---

## 4. RC2 59건 다축 집계

| technicalCause | 건수 | 대상 | 비고 |
|---|---:|---|---|
| ENVIRONMENT_BLOCKED | 54 | DB 미연결 파일 실행 실패 48(FILE) + 개별 시험 6(TEST) | 운영 DB 미연결로 정상 실행 미검증. `OUT_OF_SCOPE` 아님·정확성 PASS 아님 (businessDisposition UNVERIFIED) |
| ASSERTION_MISMATCH | 4 | `#418` V21-12 · `#462` v227 A · `#467` v227 D · `#1072` 블루엠텍 R3 | ERR_ASSERTION. 업무 지위는 별도 축(UNVERIFIED 1 · EXPECTATION_CONFLICT 3) |
| SNAPSHOT_DRIFT | 1 | `#862` 골든 스냅샷 88건 불일치 | 동결 스냅샷 미갱신(누적 88, 신규 회귀 0) — EXPECTATION_CONFLICT |
| PRODUCT_BEHAVIOR | 0 | — | 자동 추정하지 않음(근거표로만 부여) |
| UNKNOWN | 0 | — | |
| **합계** | **59** | | |

### 4.1 ENVIRONMENT_BLOCKED 54건 사유별 내역

| 사유(원문 오류) | 건수 | 구분 | 근거 |
|---|---:|---|---|
| `DATABASE_URL must be set. Did you forget to provision a database?` (`dist/app.mjs` db 모듈 로드 실패) | 47 | FILE | 각 행 `evidenceRef` = `full-node-test-rc2.log:<줄> (#<TAP>)` |
| `ECONNREFUSED 127.0.0.1:5432` (개별 시험: `disclosure-issues` ×4, `p0-wiring` ×1, `sanity-invariant-gate` ×1) | 6 | TEST | 〃 |
| `ECONNREFUSED 127.0.0.1:5499` (`value-domain-persist.test.mjs` 파일 실행 실패) | 1 | FILE | 〃 |
| **합계** | **54** | | 외부 감사 v8.25 §11 표(47·6·1)와 일치 |

- 이 54건에는 자본 원장·공시 저장 경로·희석률·발송 경로·DB 왕복 무결성 등 업무적으로 중요한 시험이 포함된다. 업무적으로 배제된 것이 아니라 **현재 환경에서 정상 실행을 검증하지 못한 것**이므로 `ENVIRONMENT_BLOCKED`(technicalCause) + `UNVERIFIED`(businessDisposition)로 기록했고, `OUT_OF_SCOPE` 및 PASS 표기는 제거했다.
- 운영 DB를 연결해 해소하지 않는다(외부 감사 §11 반려 권고). 향후 승인된 격리 DB 또는 mock 환경에서 별도 검증 과제로 남긴다.

### 4.2 businessDisposition 55건 UNVERIFIED의 구성

- ENVIRONMENT_BLOCKED 54건(검증 미완료) + `#418` V21-12 1건(기존 실패·업무 의미 미확정, §5.1) = **55건**.

---

## 5. 기존 5건 상세 (근거 기반 개별 정리)

모든 5건의 `baseline` 은 **EXISTING** — v228 기준선·RC1·RC2 세 로그에서 실패 식별자와 정규화 오류 원인이 동일하다(정규화 후 unchanged 59). 단, `#462`·`#467` 은 v227 실행 로그에서는 PASS(`ok 462`, `ok 467`)였고 v228 계약 변경(현재 사건 0행·과거 이력 분리) 이후 0 !== 7 로 실패 전환됐다 — "v228 기준선부터 있던 실패"라는 위치와 일치한다.

### 5.1 `#418` V21-12 (`test/d03-v21-structural-correction.test.mjs`)

| 축 | 값 |
|---|---|
| testKey | `test/d03-v21-structural-correction.test.mjs::D03 v2.1 구조 교정 [V21-12] R-05 날짜 인용 -30 뒤 무표지 동반 표제 -10 → 현재 값 -10 복귀` |
| baseline | EXISTING |
| technicalCause | ASSERTION_MISMATCH (`expected 'confirmed'/−10` vs `actual 'undetermined'/null`, ERR_ASSERTION, deepStrictEqual) |
| businessDisposition | **UNVERIFIED** (`#418` 은 기존 실패·업무 의미 미확정 — 외부 감사 v8.25 §9) |
| evidenceRef | `downloads/d03-v228-rc2-impl-20261227/results/full-node-test-rc2.log:2624 (#418); downloads/dart-main-d03-v22-impl-20261225/00-D03-V22-IMPL-REPORT.md:124; downloads/dart-main-d03-v22-impl-20261225/03-TRANSITION-TABLE-v21-v22.md:60; downloads/dart-main-d03-v22-impl-20261225/11-D03-V22-INDEPENDENT-REVIEW.md:203; attachments/2026-12-27/Pasted text-0b9b0f587aa74b448e8ece9c8f33aad3.txt §9` |

- 근거: v2.2 M02 설계 전이(v2.1 기대 confirmed −10 → v2.2 undetermined/null, 동반 블록 미입증 Z90-C). v2.2 보고는 **시험 기대를 무수정 유지**하고 설계 전이를 수용(컨트롤러 판단 4건 — 외부 감사 v8.23 §10 "조건부 승인 권고: 정상 정본 보호·R3 보완 후 재확인"). 업무 의미의 최종 확정은 없으므로 UNVERIFIED 로 두고, 기대 무수정·기대 완화 금지.

### 5.2 `#462` v227 A (`test/d03-v227-structural-correction.test.mjs`) — 하이퍼코퍼레이션 원문 이력 7행 vs 현재 사건 0행

| 축 | 값 |
|---|---|
| testKey | `test/d03-v227-structural-correction.test.mjs::v227 A — 하이퍼코퍼레이션 20260513000874: 정상 7행 보존·오염 3행 배제·subscribers 3항목·억원 환산` |
| baseline | EXISTING |
| technicalCause | ASSERTION_MISMATCH (`0 !== 7`, expected 7, actual 0) |
| businessDisposition | **EXPECTATION_CONFLICT** |
| evidenceRef | `downloads/d03-v228-rc2-impl-20261227/results/full-node-test-rc2.log:2885 (#462); downloads/d03-v228-spec-and-verifier-20261227/EXPECTATION_CONFLICT.md §1 (PRF-05·PRF-05B); downloads/d03-v819-focused-verification-20261227/02-hypercorp-recipients-audit.md §2~§4; downloads/d03-v228-rc1-verifier-20261227/golden-76-classification.md §1~§2; attachments/2026-12-27/Pasted text-0b9b0f587aa74b448e8ece9c8f33aad3.txt §9` |

- **원문 이력 7행 vs 현재 사건 0행 기대 충돌.** 원문 `20260513000874.zip` 내부 표222 `[제3자배정 유상증자 신주배정 대상자 변동내역]`(2025-06-27 결정의 **과거 사건**, 18행 이력)에서 유입된 7행·3항목(금액 370·370·350·296·296·150·150억; GROUP_TOTAL 3 · INDIVIDUAL 4)을 v227 시험이 "현재 공모 정상 7행"으로 기대한다.
- 원문 업무 계약: 현재 공모는 보통주 7,700,000주 × 2,655원 = **20,443,500,000원** 이고, 현재 사건의 대상자 기여는 **0행·subscribers 0** 이며, 표222 18행 이력은 내부 근거(`recipientEvidence.historicalEvidence`)로 별도 보존된다(v228 부터 제품 동작). 따라서 `0 !== 7` 은 제품 회귀가 아니라 기대 충돌이다.
- v227 로그에서는 `ok 462`(PASS)였다(v227 제품이 7행 보존 동작). v228 에서 현재 0행·이력 분리 계약으로 바뀌며 실패로 전환. 동결 기대·시험 원본 무수정(기대 변경·재캡처 금지).

### 5.3 `#467` v227 D (`test/d03-v227-structural-correction.test.mjs`) — 하이퍼코퍼레이션 저장 병합 결과 7행·3항목 기대

| 축 | 값 |
|---|---|
| testKey | `test/d03-v227-structural-correction.test.mjs::v227 D — 하이퍼코퍼레이션 저장 병합 결과: 오염 3행 없는 7행·3항목이 저장 예정 객체에 들어간다` |
| baseline | EXISTING |
| technicalCause | ASSERTION_MISMATCH (`0 !== 7`, expected 7, actual 0) |
| businessDisposition | **EXPECTATION_CONFLICT** |
| evidenceRef | `downloads/d03-v228-rc2-impl-20261227/results/full-node-test-rc2.log:2930 (#467); downloads/d03-v228-spec-and-verifier-20261227/EXPECTATION_CONFLICT.md §1 (PRF-05·PRF-05A·PRF-05B); downloads/d03-v819-focused-verification-20261227/02-hypercorp-recipients-audit.md §2~§4; attachments/2026-12-27/Pasted text-0b9b0f587aa74b448e8ece9c8f33aad3.txt §9` |

- `#462` 과 같은 하이퍼코퍼레이션 원문 이력 7행 vs 현재 사건 0행 기대 충돌이며, 저장 병합 결과 객체에 7행·3항목이 들어간다고 기대하는 시험이다. v227 로그에서는 `ok 467`(PASS), v228 계약 변경 후 0 !== 7 실패. 기대 무수정.

### 5.4 `#862` 골든 스냅샷 88건 (`test/parse-golden-corpus.test.mjs`) — 누적 차이 88, RC2 신규 회귀 0

| 축 | 값 |
|---|---|
| testKey | `test/parse-golden-corpus.test.mjs::실공시 63건 구조화 값 스냅샷(필드별 해시)과 일치한다` |
| baseline | EXISTING |
| technicalCause | **SNAPSHOT_DRIFT** |
| businessDisposition | **EXPECTATION_CONFLICT** (동결 스냅샷 기대가 현재 계약과 어긋남 — 재캡처·기대 갱신은 별도 정책 승인 전 금지) |
| evidenceRef | `downloads/d03-v228-rc2-impl-20261227/results/full-node-test-rc2.log:5276 (#862); downloads/dart-main-d03-v225-impl-20261226/results/full-node-test-v225.log:5117 (8건); downloads/d03-v226-impl-20261227/verification/t3-diff-golden.json; downloads/d03-v226-impl-20261227/00-V226-IMPLEMENTATION-REPORT.md:128; downloads/dart-main-d03-v221-impl-20261225/00-D03-V221-IMPL-REPORT.md:170; downloads/dart-main-d03-v22-impl-20261225/00-D03-V22-IMPL-REPORT.md §3.3; downloads/d03-v227-impl-20261227/00-V227-IMPLEMENTATION-REPORT.md:158; downloads/d03-v228-impl-20261227/00-V228-IMPLEMENTATION-REPORT.md:82` |

**"신규 회귀" vs "누적 차이" 구분** — 88건은 RC2 신규 회귀가 아니라 기존 누적 차이다.

| 구분 | 필드 수 | 문서 | 도입 시점 | 근거 |
|---|---:|---:|---|---|
| ① `withdrawalReason` 3 (`20260513000874` 하이퍼코퍼레이션 · `20260323001726` 다보링크 · `20261202000349` 한국금융지주) + `correctionTableItems` 2 (`20261202000387`·`20261202000394` 아시아나항공) | 5 | 5 | v2.2 (의도 변경, 재캡처 안 함) | v2.2 보고 §3.3 |
| ② `20260513000874` `recipientDetails`·`recipientTableRejected`·`subscribers` | 3 | 1 | v2.2.1 (의도 변경, 재캡처 안 함) | v2.2.1 보고 §4.4 (L170) |
| ①+② = v225 로그의 `스냅샷 불일치 8건` | 8 | 5 | v2.2.5 기준선 | `full-node-test-v225.log:5117` |
| ③ 43문서 `treasuryBondAcquisition` 38 + `treasuryBondSale` 42 | 80 | 43 | v226 (판정 미해결 시 treasuryBond* 비움 — 의도 경로) | v226 `t3-diff-golden.json`: 43문서, `treasuryBondAcquisition.bondName/issueRound` 38·`treasuryBondSale.bondName/issueRound` 42 변경(38+42=80 필드 해시 변경과 정확히 일치) |
| **누적 합계** | **88** | 43 | v225(8) → v227·v228·RC1·RC2(88 동일 집합) | v227 L5197, v228 L82, RC1·RC2 로그 |

- v227·v228·RC1·RC2 로그의 88건 목록은 **완전 동일 집합(신규 0·소멸 0)** 이다. RC2 변경 기인 신규 회귀는 0건.
- 동결 기대·골든 원본 자동 변경 및 재캡처는 하지 않았다(별도 승인 전 금지).

### 5.5 `#1072` 블루엠텍 R3 (`test/repro-corpus.test.mjs`) — 현재 공모 vs 과거 CB 역할 구분

| 축 | 값 |
|---|---|
| testKey | `test/repro-corpus.test.mjs::R3 블루엠텍: 공모희망가 하단 `최저가액`을 최저 조정가액으로 읽지 않는다` |
| baseline | EXISTING |
| technicalCause | ASSERTION_MISMATCH (`null !== 10500`, expected 10500, actual null) |
| businessDisposition | **EXPECTATION_CONFLICT** |
| evidenceRef | `downloads/d03-v228-rc2-impl-20261227/results/full-node-test-rc2.log:6677 (#1072); downloads/d03-v228-spec-and-verifier-20261227/EXPECTATION_CONFLICT.md §5 (R3-original); downloads/d03-v227-bluemtec-investigation-20261227/01-bluemtec-preserved-evidence-report.md §0·§3.3 (E1 /workspace/tmp/fullscan/s438056.json); downloads/d03-v819-focused-verification-20261227/01-bluemtec-r3-evidence.md; attachments/2026-12-27/Pasted text-0b9b0f587aa74b448e8ece9c8f33aad3.txt §9` |

**역할 구분** — `10,500원` 은 현재 공모의 전환가격이 아니라 **과거 제2회 사모 전환사채의 조건부 리픽싱 반영(조정 후) 전환가액**이다.

| 값 | 원문상 역할 | 근거 |
|---|---|---|
| `10,500원` | **과거 제2회 사모 전환사채**(2022-09-28, 한국산업은행, 권면 30억 원)의 공모희망가액 하단(15,000원) 기준 리픽싱이 반영된(조정 후) 전환가액 — 조건부 시나리오 값. 원문 전체에서 1회만 등장 | 원문 평문 전문 E1 `/workspace/tmp/fullscan/s438056.json`(470,775자) 4335행, bluemtec 조사보고 §3.3 |
| `10,692원` | 과거 제2회 CB **최초** 전환가격 | 〃 |
| `15,000원` | **현재 공모**(지분증권 일반공모) 공모희망가액 하단 | 〃 |
| 현재 공모 | 기명식 보통주 1,400,000주 × 15,000원 기준 = **21,000,000,000원** (전환사채 아님) | 〃 |
| `최저 조정가액` | 원문 전체 **0회** | 〃 |

- 공개 `conversionPrice` 는 scope `"security"`(현재 사건·대상 증권)이므로, 현재 보통주 공모에서 과거 CB 의 조건부 전환가액을 투영하는 것은 계약 위반이다. 제품은 `null` 을 반환(actual null)하고, 기존 동결 시험 기대 `10500` 이 충돌한다 → `null !== 10500`.
- 기대 변경·재캡처는 별도 정책 승인 전 금지. 분리 시험 5건(`R3-current-projection` 등)은 `bluemtec-v228-spec.json` 에 선동결돼 있다(EXPECTATION_CONFLICT §5).

---

## 6. `v223eval IND222-41` deferredFail — L4 공개 계약 별도 미결 보존

| 항목 | 값 |
|---|---|
| ID | `IND222-41` |
| 출처 | `downloads/d03-v228-rc2-impl-20261227/results/v223eval-rc2.json` `$.suites.adv222.results[40]` / `$.suites.adv222.deferredFails[0]` |
| 영역 | `K4-consistency` |
| status | `fail` |
| deferredFail | `true` |
| fails | `consistency: postMergerAdjustment 미적용(MISSING)인데 공개 mergerAdjustment 가 1행 노출` |
| deferred 메모 | `L4 공개 계약 — 미적용 합병보정 행이 공개 mergerAdjustment.rows 에 남는다. 공개 필드 의미 변경은 별도 승인 후보(v2.2.3 범위 밖).` |
| 지위 | **L4 공개 계약 별도 미결 — 보존.** 해소 처리·미해결 0건 자동 표시 금지 |

- v223eval RC2 문맥(원본 JSON 필드 그대로): `total 176 · pass 167 · fail 3 · invalid 0 · observation 5`, suite별 deferredFails `adv222=1`(나머지 0).
- 이번 작업은 제품 코드를 변경하지 않았으므로 `IND222-41` 을 해소로 처리하지 않는다. 감사 v8.25 §12·§17 [4] 에 따라 D-03 기존 미결 과제 목록에서 삭제하지 않고 별도 미결로 보존한다.

---

## 7. 비교기 자체 단위 시험 결과 (합성 입력)

- 실행: `python3 test_compare_failures_v2.py --json selftest-results.json` → **20/20 PASS** (`failed 0 · errors 0 · skipped 0`, `selftest-results.json`).

| 요구 항목 | 시험(메서드) | 결과 |
|---|---|---|
| 신규 추가·소멸 양방향 | `TestBidirectionalSetComparison.test_new_and_resolved_bidirectional` | PASS |
| 동일 입력 차이 0 | `TestBidirectionalSetComparison.test_identical_logs_no_change` | PASS |
| 원인 변경(expected 값 변화) | `TestCauseChangeAndTruncation.test_changed_cause_on_expected_value` | PASS |
| **장문 오류 뒷부분 차이**(400자 초과 공통 접두, 끝 금액만 다름) | `TestCauseChangeAndTruncation.test_long_error_tail_difference_detected` | PASS |
| 오류 원문 절단 없음·표시 요약 분리 | `TestCauseChangeAndTruncation.test_error_not_truncated_in_record` | PASS |
| **중복 ID 예외** | `TestDuplicateIdentity.test_duplicate_identity_raises` | PASS |
| 같은 이름·다른 파일은 중복 아님 | `TestDuplicateIdentity.test_same_name_in_different_file_is_not_duplicate` | PASS |
| 같은 이름·같은 suite 중복 예외 | `TestDuplicateIdentity.test_same_name_twice_in_same_file_is_duplicate` | PASS |
| **ENVIRONMENT_BLOCKED 분리**(OUT_OF_SCOPE·PASS 아님) | `TestTechnicalCauseAndDisposition.test_environment_blocked_separation` | PASS |
| ENVIRONMENT_BLOCKED 정책 적용·자동 EXPECTATION_CONFLICT 금지 | `TestTechnicalCauseAndDisposition.test_environment_blocked_not_out_of_scope_and_not_pass` | PASS |
| 근거표가 업무 지위 부여·baseline 교차검증(불일치 예외) | `TestTechnicalCauseAndDisposition.test_evidence_table_overrides_business_and_crosschecks_baseline` | PASS |
| 정규화: 비본질 제거·금액/접수번호/코드 보존 | `TestNormalization.test_normalization_strips_noise_but_preserves_values` | PASS |
| 정규화: 포트·ECONNREFUSED 코드 보존 | `TestNormalization.test_normalization_keeps_port_and_error_code` | PASS |
| 파일 단위(FILE)/개별 시험(TEST) 구분 | `TestTapStructure.test_file_level_vs_test_level_distinguished` | PASS |
| 중첩 suite_path 파싱·SUITE 구분 | `TestTapStructure.test_nested_suite_path` | PASS |
| 같은 이름·다른 suite_path 는 별개 키 | `TestTapStructure.test_suite_path_separates_same_name` | PASS |
| TAP 총계 불일치 시 예외 | `TestTapStructure.test_tap_totals_mismatch_raises` | PASS |
| 판정 문구 동적 생성(계산값 반영) | `TestDynamicOutput.test_pairwise_sentence_uses_computed_numbers` | PASS |
| 축별 집계 계산 | `TestDynamicOutput.test_axis_counts_match_rows` | PASS |
| 진단 스칼라 따옴표 처리·블록 보존 | `TestDynamicOutput.test_clean_diagnostic_unquotes_scalars_only` | PASS |

---

## 8. 산출물 목록

모두 `/workspace/downloads/d03-rc2-failure-classifier-fix-20261227/` 아래에 있다. 지문은 `SHA256SUMS.txt`(자기 자신 미포함·비순환)에 있으며 전 항목 검증 OK.

| 파일 | 크기 | 내용 |
|---|---:|---|
| `00-FAILURE-CLASSIFIER-REPORT.md` | (본 보고서) | 기존 vs 교정 비교기 차이, 양방향 집합 비교 결과, 59건 요약 집계, 기존 5건 상세, `IND222-41` 미결 기록 |
| `compare_failures_v2.py` | 44,654 B | 교정 비교기 본체(TAP 파서·정규화·복합 키 색인·양방향 비교·다축 분류·v223eval deferred 추출·마크다운/JSON 렌더·CLI `run`) |
| `test_compare_failures_v2.py` | 28,266 B | 합성 입력 단위 시험 20건(합성 TAP 생성기 포함) |
| `selftest-results.json` | 2,637 B | 단위 시험 결과 JSON(20/20 PASS) |
| `evidence-disposition-table.json` | 17,858 B | 업무 의미 독립 근거표(기존 5건 + ENVIRONMENT_BLOCKED 정책 + `IND222-41` 미결) |
| `59-failures-multi-axis-rc2.md` | 25,307 B | RC2 59건 다축 분류표(1건=1행, 데이터 59행) |
| `59-failures-multi-axis-rc2.json` | 131,406 B | 59행 전체 데이터 — 로그 지문·TAP 총계·양방향 비교(3쌍)·다축 집계·행별 `testKey`/baseline/technicalCause/businessDisposition/evidenceRef/finding/displaySummary/오류 원문 지문·deferredContracts |
| `SHA256SUMS.txt` | — | 패키지 파일 지문(자기 자신 제외) |

`59-failures-multi-axis-rc2.md`/`.json` 재생성 명령(기존 로그만 사용, 시험 재실행 없음):

```sh
OUT=/workspace/downloads/d03-rc2-failure-classifier-fix-20261227
python3 $OUT/compare_failures_v2.py run \
  --v228 /workspace/downloads/d03-v228-impl-20261227/results/full-node-test-v228.log \
  --rc1  /workspace/downloads/d03-v228-rc1-impl-20261227/results/full-node-test-rc1.log \
  --rc2  /workspace/downloads/d03-v228-rc2-impl-20261227/results/full-node-test-rc2.log \
  --v223eval /workspace/downloads/d03-v228-rc2-impl-20261227/results/v223eval-rc2.json \
  --evidence-table $OUT/evidence-disposition-table.json \
  --out-dir $OUT
```

---

## 9. 미검증·남은 경계

- **시험 재실행 0회** — 이번 산출은 기존 실행 로그 3종의 재분류다. 제품 동작·시험 재실행 결과를 새로 검증한 것이 아니다(승인문 "기존 로그로 우선 재분류, 전체 시험 재실행 불필요").
- **제품 코드·동결 산출물·기존 로그 무변경** — RC2 후보 지문(`dist-v228-rc2.mjs` `d87a322d…`) 및 기존 패키지 3종 트리 지문 전후 동일.
- **업무 지위의 성격** — `businessDisposition` 은 자동 추정이 아니라 `evidence-disposition-table.json` 근거표의 판단이다. 기존 동결 시험 기대 변경·CI 수락 지위 변경·골든 스냅샷 재캡처는 **별도 정책 승인 전 금지**로 두었고, 이번 작업에서 기대값을 하나도 바꾸지 않았다.
- **`#418` V21-12** — 업무 의미는 UNVERIFIED(미확정)로 유지했다. 설계 전이 수용 이력(v2.2 M02, 조건부 승인 권고)은 근거로 기록했으나 최종 업무 확정은 아니다.
- **DB 미연결 54건** — 검증 미완료(`ENVIRONMENT_BLOCKED`/`UNVERIFIED`). 정확성 PASS 아님. 운영 DB 연결·격리 DB 검증은 이번 범위 밖.
- **`IND222-41`** — L4 공개 계약 별도 미결로 보존. 미해결 0건으로 표시하지 않는다.
- **외부 감사 v8.25 §17 의 다른 트랙(FINAL-A/B, CONT-03, amountStatus 등)** 은 이번 작업 범위가 아니므로 다루지 않았다.
