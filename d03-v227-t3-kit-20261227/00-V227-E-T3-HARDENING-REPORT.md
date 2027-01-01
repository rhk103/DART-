# 00 — D-03 v2.2.7 V227-E T3 검수기 교정·독립 시험(TG-01~15) 보고서

- 작성: 2026-12-27 KST · 담당: 피클(서브에이전트) · 승인 `#172659`
- 근거: 외부 독립 기술감사 v8.20 §8~11·§15[6] (`attachments/2026-12-27/Pasted text-7d9ae3559c884561b149946b700e4cd4.txt`)
- 성격: **교정본 키트·독립 시험·증거 패키징**. 동결 v2.2.6 T3 키트·v2.2.6 구현 산출물·트랙 E 산출물·`/workspace/dart` 무수정. GitHub 쓰기·운영 DB·외부 수집·Codex 호출 없음.
- 폴더: `/workspace/downloads/d03-v227-t3-kit-20261227/` (동결 v2.2.6 키트를 복사한 별도 교정본)

---

## 1. 결론 요약

| 항목 | 결과 |
|---|---|
| 별도 교정본 생성 | 동결 v2.2.6 키트 8파일 복사본, 복사 직후 파일별 SHA256 8/8 일치 확인 |
| 선동결 | `tests/tg-01-15-precommit.json` sha256 `1a3938fbe68bd5229d99a8c6e0df987d5a2269cc8593a88cef23ab2c36fb82dd` (구현 전 작성·고정, 수정 전후 실행 모두 같은 해시) |
| 수정 전 재현(동결 v2.2.6 키트) | **TG-01~15 전부 15/15 FAIL 재현**, TG-00 대조군만 PASS. 그중 TG-01·02·03·04·05·07·08·09·10은 구 키트가 `formalAcceptance:true`로 **정식 수락**(실제 PASS 우회). TG-06은 수락은 막았으나 INVALID(게이트 2)가 아닌 INCOMPLETE. TG-11·12 silent null, TG-13 String(path) 충돌 2쌍, TG-14 fallback/절삭, TG-15 충돌 플래그를 INCOMPLETE로만 처리. |
| 교정 후 검증(교정 키트) | **TG-00~15 16/16 PASS**. 자체시험 82 PASS/0 FAIL/1 SKIP(`--dist` 없음), `--dist=dist-v225` 87 PASS/0 FAIL/0 SKIP. |
| 기존 합성 84 + 음성 7 재검증 | 합성 84단언 v225·v226 각각 **84/84 PASS**, `executionGate 0 · PASS · formalAcceptance true · completeTargetCoverage true`. 음성 대조 7종 전부 기대 사유로 검출. 지문 게이트·변조 사본 거부(`BASELINE_SHA_MISMATCH(3)`)·시험 후 지문 재확인 유지. |
| 골든 63건 8분류 자동 요약기 | `scripts/classify-golden-diff.mjs` 작성·v2.2.6 기준선 실행 → `evidence/golden63-v226-8way-summary.json`. 63문서 / 변경 43문서 / **290건**(added 103·removed 23·modified 164) 전건 분류, 주분류 분할 합 290 일치. |
| 변이 19개 의미 확인 | 트랙 E 결과(`03-mutation-19-results.json` sha256 `798a6709…`)를 의미 확인해 `evidence/mutation19-meaning-check.json` 기록. M15=relocated, M9C=재구성 입력 별도 원본으로 명시 구분. (변이 재실행은 이 트랙 범위 아님.) |
| 원본 무변경 | 동결 3폴더 + 골든 63 픽스처 **131파일 SHA256 목록 수정 전·후 완전 동일**(목록 파일 sha256 `3a1c56a6…`). `sha256sum -c` 8/8·45/45·9/9 OK. |

---

## 2. 근거·경계

- **승인 범위**: D-03 v8.20 §15[6] V227-E — 기존 T3 키트 동결 보존, 별도 교정본·독립 시험 생성, EXT-08 changeKind→kind 명시 변환, EXT-V226-10~13 수정 전 재현·교정, invalidCount·collection-only 검증, TG-01~15 추가, 실행 성공/정확성 분리·전체 변화/목표 단언 분리·지문 검증 유지.
- **절대 금지 준수**: 동결 폴더(`d03-v226-t3-kit-20261227/`, `d03-v226-impl-20261227/`, `d03-v819-track-e-20261227/`)·`/workspace/dart` 수정 없음. GitHub 쓰기·운영 DB·외부 신규 수집·Codex 호출 없음. 사후 기대 변경 없음(선동결 파일 해시가 before·after 두 실행에서 동일).
- **대상 산출물 참조(읽기 전용)**: v225 기준선 `/workspace/.tmp/d03_v225_impl/dist-v225.mjs` (`fdcbc73c…`, 662,382B), v226 후보 `/workspace/downloads/d03-v226-impl-20261227/dist-v226.mjs` (`249bc732…`, 703,481B), 골든 63 픽스처 `/workspace/dart/tests/fixtures/parse`(manifest sha256 `6fc1c91e…`, 63문서, 수정 없음).

---

## 3. 선동결 (`tests/tg-01-15-precommit.json`)

- 작성 시점: 구현 착수 전(16:30 KST). SHA256 `1a3938fbe68bd5229d99a8c6e0df987d5a2269cc8593a88cef23ab2c36fb82dd`.
- 내용: TG-00(판별력 대조군)과 TG-01~15 각각의 주입 조건·기대·근거·`expectationType:"PRECOMMITTED"`·`required:true`·판정 유형(oracle). 오라클: `CONFLICT_INVALID`(예외 gateExitCode 2 또는 `executionGate 2 · BLOCK · formalAcceptance false · invalidCount≥1`), `STRICT_INPUT_REJECT`(기대 코드 예외·gateExitCode 2), `BASELINE_INCOMPLETE`(`gate 3 · INCOMPLETE · formalAcceptance false · reasons 에 BASELINE_EVIDENCE_MISSING`), `SERIALIZE_REJECT`/`SERIALIZE_OK`, `PATHKEY_DISTINCT`, `MUST_ACCEPT`.
- **기존 음성 대조 7개와 중복 제거·매핑**(선동결 파일 `existingNegative7Mapping`):

| 기존 음성 대조(트랙 E) | 대응 TG | 관계·중복 판단 |
|---|---|---|
| `missing_required_assertion_id` | — | TG-09는 실행 레코드 누락이 아니라 동결 맵 `requiredTargetAssertionIds` 목록의 무단 축소 — 비겹침, 신규 없음 |
| `duplicate_assertion_id` | — | TG-10은 실행 레코드 중복이 아니라 목록 내부 중복 — 비겹침 |
| `unknown_assertion_id` | — | TG-02는 assertionId가 아니라 expectationType 미등록 — 비겹침 |
| `not_executed_baseline_mismatch`(명시적 `false`) | TG-03·04·05 | 기존은 `baselineMatch:false` 명시 불리언, TG는 누락/null/문자열 `"false"` — 입력 비겹침. 둘 다 유지 |
| `missing_required_group` | — | TG-08은 그룹 누락이 아니라 실행 레코드 groupId 권위 충돌 — 비겹침 |
| `target_assertion_failed` | — | TG는 `passed` 조작 없음 — 비겹침 |
| `collection_only`(`collectionOnly:true` 단독) | TG-15 | 기존은 단독 플래그, TG-15는 플래그끼리 충돌 입력 — 비겹침. 둘 다 유지 |

→ 정확히 같은 주입·기대인 중복 시험은 0건이며, 관련 쌍은 모두 입력 조건이 달라 양쪽을 유지했다.

---

## 4. 수정 전 재현 (동결 v2.2.6 키트, 읽기 전용 import)

하네스 `tests/tg-suite.mjs` 를 `--kit=/workspace/downloads/d03-v226-t3-kit-20261227` 로 실행(`tests/run-tg.mjs`, 결과 `tests/tg-01-15-before-after.json` before 절). **TG-00 PASS / TG-01~15 FAIL (1/16 PASS)**.

| ID | 주입 | 수정 전 관측(동결 v2.2.6) | 결과 |
|---|---|---|---|
| TG-00 | 정상 기준 입력 | `gate 0 · PASS · formalAcceptance true` | PASS(대조군) |
| TG-01 | 맵 POLICY_PENDING → 레코드 PRECOMMITTED | `gate 0 · PASS · formalAcceptance true` (**우회 수락**) | FAIL |
| TG-02 | (a) 레코드 미등록 유형 (b) 맵 미등록 유형 | (a) `PASS · formalAcceptance true` (b) `PASS · formalAcceptance true` (**둘 다 우회 수락**) | FAIL |
| TG-03 | baselineMatch 누락 | `PASS · formalAcceptance true` (**우회 수락**) | FAIL |
| TG-04 | baselineMatch `null` | `PASS · formalAcceptance true` (**우회 수락**) | FAIL |
| TG-05 | baselineMatch `"false"` | `PASS · formalAcceptance true` (**우회 수락**) | FAIL |
| TG-06 | 목표 TG-T1 → 보조 단언(레코드 `isTargetAssertion:false`) | `gate 0 · INCOMPLETE`(MISSING_REQUIRED_ASSERTION_IDS) — 수락은 막았으나 INVALID(게이트 2) 아님 | FAIL |
| TG-07 | 보조 TG-A1 → 목표 단언 | `PASS · formalAcceptance true` (**우회 수락**) | FAIL |
| TG-08 | 맵 groupId G3 → 레코드 groupId G1 | `PASS · formalAcceptance true` (**우회 수락**) | FAIL |
| TG-09 | requiredTargetAssertionIds 무단 축소(TG-T3 누락) | `PASS · formalAcceptance true` (**우회 수락**) | FAIL |
| TG-10 | requiredTargetAssertionIds 내부 중복 | 조용히 중복 제거 후 `PASS · formalAcceptance true` (**우회 수락**) | FAIL |
| TG-11 | changeKind 누락·잘못된 path·before/after 누락 | `serializeChange` 부재. 기존 소비자 식 `c.kind ?? c.change ?? c.type ?? null` 결과 **전부 `null`(silent null)**, 정상 항목도 `null` | FAIL |
| TG-12 | changeKind `renamed`·`""`·`null`·`1` | 기존 소비자 식 결과 **전부 `null`** | FAIL |
| TG-13 | 경로 충돌 쌍 2개 | `String(path)` 키: 4경로 → 2키(`a,b,c`·`targets,0`에 각 2경로 합침). 분류기 부재 | FAIL |
| TG-14 | invalidCount `-1`·`1.5`·`"0"`·`null`·`NaN`·`Infinity` | `-1`·`"0"`·`null`·`NaN`·`Infinity` → **PASS·formalAcceptance true**(0 fallback), `1.5` → 절삭 후 `gate 2 BLOCK`(예외 없음) | FAIL |
| TG-15 | (a) `collectionOnly:false + mode:"collection-only"` (b) `collectionOnly:true + noGate:false` (c) `collectionOnly:false + noGate:true` | 셋 다 예외 없이 `INCOMPLETE · COLLECTION_ONLY`로 해소. 대조 (d) PASS, (e) INCOMPLETE | FAIL |

**EXT-V226-08 정적 지적의 실측 근거(동결 파일)**: 동결 비교기 `verification/t3-diff-golden.mjs` 는 `c.kind ?? c.change ?? c.type ?? null` 을 읽고 `changeKind` 미참조, 동결 출력 `verification/t3-diff-golden.json` 변경 290건의 `kind` 는 **290/290 `null`**(`changedPaths` 키는 `String(c.path)` 134키). 본 하네스 TG-11·12가 같은 식으로 silent null을 재현했다.

---

## 5. 교정 내역 (교정 키트 한정)

### 5.1 `observation/diff-snapshot.mjs` — EXT-08 (TG-11·12)

- 신규 export: `serializeChange(change)`, `serializeChanges(changes)`, `ALLOWED_CHANGE_KINDS`.
- `{path, changeKind, before, after}` → `{path, kind: changeKind, before, after}` **명시 변환**. `diffSnapshots` 자체 동작은 그대로(경로 JSON 키 정렬·added/removed/modified·DUPLICATE_PATH 등).
- 즉시 예외(모두 `gateExitCode 2`, `error.code` 부여):
  - 항목 비객체 → `INVALID_CHANGE_ENTRY`
  - `path` 비배열·원소 빈 문자열/음수/소수/비문자·비정수·희소 배열 → `INVALID_CHANGE_PATH`
  - `changeKind` 누락·`null`·비문자열·`{added,removed,modified}` 밖 → `INVALID_CHANGE_KIND`
  - `before`/`after` own 속성 누락 또는 `kind` 문자열을 가진 비배열 객체가 아님 → `INCOMPLETE_CHANGE_EVIDENCE`
- silent null 경로 제거: 변환 결과 `kind` 는 항상 허용 집합 중 하나.

### 5.2 `evaluator/gate-summary.mjs` — EXT-V226-10·11·12 + 엄격 검증

- **동결 맵 권위 레지스트리** `EXPECTATION_TYPE_REGISTRY`(POLICY_PENDING·INSUFFICIENT_EVIDENCE=HELD, PRECOMMITTED·INDEPENDENT_RECONCILIATION=SCORED).
- 맵 검증: 각 단언 `expectationType` 이 등록 유형이어야 함(누락·미등록 → `ASSERTION_MAP_INVALID(2)`). 맵의 `scored` 가 있으면 유형 파생값과 일치해야 함. `isTarget`·`isTargetAssertion` 동시 제공 시 일치해야 함. `groupId` 는 비어있지 않은 문자열 또는 부재.
- 실행 레코드 권위 검사(맵에 있는 assertionId만): `expectationType`·`isTargetAssertion`·`isTarget`·`groupId`·`scored` 를 제출하면 맵 값과 **같아야** 함. 다르면 `recordConflicts` 에 `{assertionId, conflicts:[{field,mapValue,recordValue}]}` 로 기록 → `invalidCount` 증가, `executionGate 2 · BLOCK`, reasons `INVALID_PRESENT` + (`EXPECTATION_TYPE_CONFLICT`) + `RECORD_AUTHORITY_CONFLICT`, `formalAcceptance false`. 채점 지위(`scored`·`held`)와 목표 지위(`isTarget`·`groupId`)는 맵 값이 정한다.
- 맵에 없는(unknown) assertionId 레코드는 기존처럼 커버리지 위반(`UNKNOWN_ASSERTION_IDS`)으로 검출(기존 음성 시험 의미 유지).
- `requiredTargetAssertionIds`: 비배열·비문자열·미존재/비목표 ID → `ASSERTION_MAP_INVALID`. **중복 → `ASSERTION_MAP_INVALID`(`…_duplicate:<id>`)**. isTarget 단언 중 목록에서 빠진 ID가 있으면 `targetSubsetDeclaration:{declared:true, rationale:<비공백>}` 이 있을 때만 허용, 없으면 `ASSERTION_MAP_INVALID`(`…_shrink:<ids>`). 선언된 부분집합은 `expectedTargetCount = 목록 길이` 로 정상 평가.
- `baselineMatch`(EXT-V226-11): `typeof !== "boolean"`(누락·null·문자열·숫자·객체) → `executionGate 3 · INCOMPLETE · formalAcceptance false`, reasons `BASELINE_EVIDENCE_MISSING`(+ 게이트 코드 불일치 시 `GATE_EXIT_CODE_MISMATCH`). `false` → `gate 3 · INCOMPLETE`, reasons `NOT_EXECUTED` + `baselineReason`(기본 `BASELINE_MISMATCH`). `true` 만 정식 수락 근거.
- `invalidCount`: `input.invalidCount`(또는 `invalid`)가 배열이면 길이, 아니면 **유한 정수 ≥ 0, `-0` 불허**만 허용. 음수·소수·문자열·null·NaN·Infinity·객체 → `GATE_INPUT_INVALID(2)`(`detail:"invalidCount"`). fallback·절삭 제거.
- collection-only: `collectionOnly`·`noGate`(불리언만), `mode`(`"gate"`|`"collection-only"`만) 타입 검증. 명시 플래그가 서로 다른 결론이면 `GATE_INPUT_INVALID(2)`(`collectionOnlyConflict:…`). 일치 조합만 `collectionOnly` 로 평가.
- 반환 추가 필드: `invalidCountInput`, `recordConflictCount`, `recordConflicts`, `baselineEvidenceMissing`. `invalidCount`(반환)=입력 invalidCount+레코드 충돌 수+게이트코드 불일치 수(기존 계약 유지).
- 유지: 실행 게이트(0..3)/정확성 판정(PASS·BLOCK·INCOMPLETE) 분리, HELD 100% INCOMPLETE, `--no-gate` INCOMPLETE, 필수 그룹·목표 ID 누락·중복·미등록·실행수 불일치, `formalAcceptance` 조건.
- `summarizeRunResult`: 결과 JSON의 `mode`·`collectionOnly`·`noGate` 를 그대로 넘겨 충돌을 잡고, `baselineMatch` 미제공 시 undefined(증거 없음)로 평가.

### 5.3 `scripts/classify-golden-diff.mjs` — EXT-V226-13 신규

- CLI 인자화: `--dist=<후보 dist>`(필수), `--baseline-dist`(기본 v225), `--fixtures`(기본 `/workspace/dart/tests/fixtures/parse`), `--out`, `--label`, `--expect-baseline-sha`, `--expect-candidate-sha` → v2.2.7 완성본 통합 단계에서 `--dist` 만 바꿔 재사용.
- 경로 키: `pathKey(path)=JSON.stringify(path)`(경로 원소 검증 포함). `String(path)` 충돌은 `findNaivePathCollisions` 로 **별도 보고만** 함. `aggregateChangesByPath` 도 JSON 키 사용.
- 변경 수집: 두 dist로 63문서 파싱 → `captureFullSnapshot` → `diffSnapshots` → **`serializeChanges`**(EXT-08 명시 변환) → 분류.
- 8분류표(경로 패턴 기반 고정 레지스트리, 특정 회사·공시·접수번호 하드코딩 없음):
  1. 컨테이너 변경 — before/after kind object·array 노드
  2. 실질 리프값 변경 — 리프가 구체값(string·number·boolean)을 얻거나 구체값으로 변경
  3. 예상된 구조 교정 — `EXPECTED_CORRECTION_RULES`: `U-R1a-P7-TREASURY-IDENTITY-NULL`(자기사채 취득·매도 하위 구체값→null, P-7), `U-R1a-TREASURY-CORP-ENTITIES-CLEARED`(corporateEntities 제거·빈 객체화)
  4. 예상하지 못한 값 변경 — 리프 변경 중 예상 교정·미결 정책·정상값 소실 어디에도 해당 안 됨
  5. 정상값 소실 — 구체값→null/missing/undefined 이고 예상 교정·미결 정책 외
  6. 미결 정책 관련 — `PENDING_POLICY_RULES`: recipientDetails·subscribers 변경(V227-A/EXT-V226-01 표 역할 경계 미결)
  7. 동일 원인 반복 — 같은 `causeId`(없으면 경로 라벨+변경 서명)가 2문서 이상
  8. 하류 영향 — `DOWNSTREAM_IMPACT_RULES`: recipientDetails·subscribers(배정→파생→저장→요약·API·웹·발송 예정 표현 전파)
- 중복 허용(교차 분류) + `primaryPartition`(우선순위: 예상 교정 > 미결 정책 > 정상값 소실 > 예상 외 > 컨테이너 > 실질 리프)으로 중복 없는 분할 합 검증.
- 원시 업무값 미저장: 경로 패턴 라벨(`corporateEntities.<redacted-key>`, `recipientDetails[*].name` 등)·changeKind·건수·분류만. 정확성 PASS/FAIL 판정 없음.

### 5.4 `tests/selftest.mjs` — 교정 계약 반영·단위시험 추가

- 기존 gate-summary 단위시험에 `baselineMatch:true`(정식 수락 경로) 및 HELD 시험의 동결 맵 기대 유형을 반영, 기준선 false 기본 사유를 `BASELINE_MISMATCH` 로 정정.
- 추가 단위시험: `diff-snapshot(EXT-08)` 5건(정상 변환·changeKind 누락/미등록·path 오류·before/after 누락·serializeChanges), `classifier(EXT-13)` 3건(pathKey 구분·충돌 보고/별개 집계·8분류표 분할 합), `gate-summary` 신규 7건(EXT-10·11·12, requiredTargetAssertionIds, invalidCount 엄격, collection-only 충돌).
- `scripts/classify-golden-diff.mjs` 를 구문검사 목록(MODULES)에 추가(6모듈).

### 5.5 기타

- `README-T3-KIT.md` §8 교정 내역 추가·오류 코드표 보강·제목에 교정판 표시.
- `scripts/v227e_recheck_ext08_crosscheck.mjs`: 트랙 E 교차 실행 검증기 사본. 변경점은 KIT 경로(교정 키트 루트)·골든 픽스처 경로(`/workspace/dart/tests/fixtures/parse`, 읽기 전용)·변조 사본 임시 경로(`/workspace/.tmp/v227e_work/tampered-v226.mjs`, 디렉터리는 실행 시 생성)뿐이며 사전 기대·단언·음성 7종 로직은 동일. 트랙 E 원본·사전동결 파일 무수정.

---

## 6. 수정 후 검증 (교정 키트)

### 6.1 TG-00~15 — 16/16 PASS

`node tests/run-tg.mjs --kit=/workspace/downloads/d03-v227-t3-kit-20261227 --label=after` → **PASS 16 / FAIL 0**. Before/after 기록은 `tests/tg-01-15-before-after.json`(선동결 sha256 before·after 동일 `1a3938fbe68bd5229d99a8c6e0df987d5a2269cc8593a88cef23ab2c36fb82dd`, 15건 FAIL→PASS 전환).

| ID | 수정 후 관측 | 결과 |
|---|---|---|
| TG-00 | `gate 0 · PASS · formalAcceptance true` | PASS |
| TG-01 | `gate 2 · BLOCK · invalidCount 1 · reasons [INVALID_PRESENT, EXPECTATION_TYPE_CONFLICT, RECORD_AUTHORITY_CONFLICT]` | PASS |
| TG-02 | (a) `gate 2 · BLOCK · invalidCount 1` (b) `ASSERTION_MAP_INVALID:expectationType:TG-T1` 예외(2) | PASS |
| TG-03 | `gate 3 · INCOMPLETE · reasons [BASELINE_EVIDENCE_MISSING, GATE_EXIT_CODE_MISMATCH]` (입력에 gateExitCode:0이 남아 불일치 표시) | PASS |
| TG-04 | `gate 3 · INCOMPLETE · reasons [BASELINE_EVIDENCE_MISSING, GATE_EXIT_CODE_MISMATCH]` | PASS |
| TG-05 | `gate 3 · INCOMPLETE · reasons [BASELINE_EVIDENCE_MISSING, GATE_EXIT_CODE_MISMATCH]` | PASS |
| TG-06 | `gate 2 · BLOCK · invalidCount 1 · RECORD_AUTHORITY_CONFLICT` | PASS |
| TG-07 | `gate 2 · BLOCK · invalidCount 1 · RECORD_AUTHORITY_CONFLICT` | PASS |
| TG-08 | `gate 2 · BLOCK · invalidCount 1 · RECORD_AUTHORITY_CONFLICT` | PASS |
| TG-09 | `ASSERTION_MAP_INVALID:requiredTargetAssertionIds_shrink:TG-T3` 예외(2) | PASS |
| TG-10 | `ASSERTION_MAP_INVALID:requiredTargetAssertionIds_duplicate:TG-T2` 예외(2) | PASS |
| TG-11 | 7개 오류 주입 전부 기대 코드 예외(2) + 정상 항목 `{path,kind:"modified",before,after}` 반환(kind non-null) | PASS |
| TG-12 | `renamed`·`""`·`null`·`1` 전부 `INVALID_CHANGE_KIND(2)` 예외 | PASS |
| TG-13 | JSON pathKey 4개 구분(4키), 폭로된 충돌 쌍 2개 보고, 집계 4키·최대 1건 | PASS |
| TG-14 | `-1`·`1.5`·`"0"`·`null`·`NaN`·`Infinity` 전부 `GATE_INPUT_INVALID:invalidCount` 예외(2) | PASS |
| TG-15 | (a)(b)(c) 전부 `GATE_INPUT_INVALID:collectionOnlyConflict:…` 예외(2), (d) PASS 수락, (e) INCOMPLETE·COLLECTION_ONLY | PASS |

### 6.2 자체시험

| 실행 | 결과 |
|---|---|
| `node tests/selftest.mjs` | syntax 6 · public-observer 6 · snapshot 18 · full-snapshot 11 · diff-snapshot 7 · diff-snapshot(EXT-08) 5 · classifier(EXT-13) 3 · gate-summary 26 PASS, dist 통합 1 SKIP → **TOTAL PASS 82 / FAIL 0 / SKIP 1 (exit 0)** |
| `node tests/selftest.mjs --dist=/workspace/.tmp/d03_v225_impl/dist-v225.mjs` | public-observer(dist) 5 PASS 포함 → **TOTAL PASS 87 / FAIL 0 / SKIP 0 (exit 0)** |

### 6.3 기존 합성 84 + 음성 대조 7 재검증 (`evidence/recheck-existing-84-7/`)

`node scripts/v227e_recheck_ext08_crosscheck.mjs evidence/recheck-existing-84-7` → exit 0.

| 항목 | 결과 |
|---|---|
| 합성 목표 단언(6합성 픽스처×14경로+배열 길이+계약 42 = 84) | v225 84/84 PASS · v226 84/84 PASS |
| 게이트 요약 | v225·v226 모두 `executionGate 0 · accuracyVerdict PASS · formalAcceptance true · completeTargetCoverage true`(그룹 6/6) |
| 음성 대조 7종 | missing → `MISSING_REQUIRED_ASSERTION_IDS`+`EXECUTED_TARGET_COUNT_MISMATCH` · duplicate → `DUPLICATE_ASSERTION_IDS` · unknown → `UNKNOWN_ASSERTION_IDS` · not_executed(baselineMatch:false, baselineReason BASELINE_SHA_MISMATCH) → gate 3 `NOT_EXECUTED`+`BASELINE_SHA_MISMATCH` · missingGroup → `MISSING_REQUIRED_GROUPS` · targetFailed → gate 1 BLOCK `TARGET_FAILED` · collectionOnly → `COLLECTION_ONLY` — 7/7 검증 |
| 지문 게이트(키트 `loadFrozenParser`) | v225 통과 · v226 `BASELINE_SHA_MISMATCH(3)` (V225 전용 상수 유지) |
| 핀 로더 v225/v226 | 통과 · 통과. 변조 사본(v226 사본+61B) → `BASELINE_SHA_MISMATCH(3)` 거부 |
| 시험 후 `verifyFingerprint()` | v225 OK · v226 OK |
| 골든 63 diff 재현 | 43문서 / 290건 — 동결 비교기 집계와 일치. 계약: 최상위 키 집합·순서 위반 0, 타입 위반 0, 배열 hole 0, 중첩 객체 키 변화 2문서(자기사채 정리·recipient 추가), 배열 길이 변화 1문서 |

- 산출: `t3-ext08-atomic-assertions.json`(sha256 `94a661f4…`), `t3-ext08-fingerprints-compat.json`(`35358c0d…`), `t3-ext08-full-snapshot-diff.json`(`6f30bea9…`).
- 사전 기대 파일은 트랙 E `scripts/v819-t3-ext08-precommit.json`(sha256 `cfc06041…`)을 그대로 사용(변경 없음).

### 6.4 골든 63건 8분류 자동 요약 (v2.2.6 기준선)

실행: `node scripts/classify-golden-diff.mjs --dist=/workspace/downloads/d03-v226-impl-20261227/dist-v226.mjs --baseline-dist=/workspace/.tmp/d03_v225_impl/dist-v225.mjs --fixtures=/workspace/dart/tests/fixtures/parse --label=v226 --expect-baseline-sha=fdcbc73c… --expect-candidate-sha=249bc732… --out=evidence/golden63-v226-8way-summary.json`

- 입력: baseline v225 `fdcbc73c…`(662,382B) · candidate v226 `249bc732…`(703,481B) · manifest sha256 `6fc1c91e…`(63문서)
- 총계: 문서 63 · 변경 문서 43 · 불변 20 · **변경 290건**(added 103 · removed 23 · modified 164) · 서로 다른 JSON 경로 키 134
- 8분류표(`evidence/golden63-v226-8way-summary.json`, sha256 `c6904e65…`):

| # | 분류 | 건수 | 주분류 건수 | 해당 규칙 |
|---:|---|---:|---:|---|
| 1 | 컨테이너 변경 | 36 | 0 | — (전부 3·6에 교차) |
| 2 | 실질 리프값 변경 | 43 | 0 | — (전부 6에 교차) |
| 3 | 예상된 구조 교정 | **185** | **185** | U-R1a-P7-TREASURY-IDENTITY-NULL 161 · U-R1a-TREASURY-CORP-ENTITIES-CLEARED 24 (43문서) |
| 4 | 예상하지 못한 값 변경 | **0** | 0 | — |
| 5 | 정상값 소실 | **0** | 0 | — |
| 6 | 미결 정책 관련 변경 | **105** | **105** | PENDING-V227A-TABLE-ROLE-RECIPIENT-SUBSCRIBER (1문서: recipientDetails·subscribers 신규 채움 = V227-A/EXT-V226-01 미결) |
| 7 | 동일 원인 반복 변경 | 185 | (교차) | U-R1a-TREASURY-NONAPPLICABLE-CLEARING 43문서 반복 |
| 8 | 하류 영향이 있는 변경 | 105 | (교차) | DOWNSTREAM-RECIPIENT-ALLOCATION-TO-API (recipientDetails·subscribers) |

- 주분류 분할 합 `185 + 105 = 290` = 총 변경 290 (`matchesTotalChanges:true`). 즉 v2.2.6 기준선 290건은 **예상 교정 185 + 미결 정책 105** 로 전건 설명되고, 예상 외 값 변경·정상값 소실·고아 컨테이너·고아 실질 리프는 0건이다.
- 경로 키 충돌 검사: JSON 경로 키 134, 순진한 `String(path)` 키 134, **실제 데이터 충돌 그룹 0**(충돌 방지 규칙은 TG-13에서 합성 경로로 검증).
- 원시 업무값(회사명·금액·이름) 미저장. 접수번호별 변경 건수·주분류만 저장(예: 1문서 109건 = 미결 105 + 예상 4).

### 6.5 변이 19개 의미 확인 (`evidence/mutation19-meaning-check.json`)

- 원천: 동결 트랙 E `03-mutation-19-results.json` sha256 `798a6709d1b4ac2265b24a91154d4daa330c08a88febb16de5f048ab54f8b575` = 트랙 E `SHA256SUMS.txt` 기재값 일치(무수정). **V227-E는 변이를 재실행하지 않았고 이 파일은 의미 확인 기록이다.**
- 트랙 E 집계: 대상 19 · applicable 18 · relocated 1(M15) · killed 19 · survived 0 · restoreOk 19/19 · `baselineAllFixturesPass:true` · `restoredFingerprintMatch:true`.
- **의미(무엇을 증명하나)**: 등록된 변이 19종이 각각 주입하는 목표 결함을, 무변이 v2.2.6 에서 PASS 이던 기존 v2.2.5 합성 픽스처 단언이 FAIL 로 뒤집어 검출했다는 검출력 증거다.
- **무엇을 증명하지 않나**: "변이 검출 100% ≠ 제품 정확성 100%", "최상위 키·타입·순서 위반 0건 ≠ 금융정보 의미 오류 0건", "전체 변화 관측 성공 ≠ 목표 단언 검증 성공". 미등록 결함·실공시 정확성 증명이 아니다.
- **M15(relocated) 구분**: v225 변이 문자열(`supportsCoverUnitPrice(unit, "current-event", "current-security", …)`)이 v226 `priceScope` 도입으로 0회 일치(find 0)해, 원문 자동 치환 없이 같은 목표 결함(REV224-M03: 문서 부분 문자열 숫자 일치로 표지 단가 채택)을 v226 `coverUnitSupported` 반환식에 재배치 주입했다. 관측 변화 `newShares null→1,000,000 · issuePrice null→100,000`. **원문 그대로 적용한 변이가 아니라 같은 목표의 재배치 변이**다.
- **M9C(재구성 입력) 구분**: M9 와 같은 변이 지점(`structured-context.ts consistentKeys`)을 괄호 회차 표기(`(제316-1회차)`) 입력으로 검출하는 **별도 입력 원본**이며, v2.2.4 재검수 출력 서명 정합용 **재구성 합성 입력**(원본 공시 재현 아님). 관측 변화 `conversionPrice null→10,000 · newShares null→1,000,000 · issuePrice null→10,000`.
- 19개 각각의 주입 결함·매핑 상태·관측 변화·한계는 JSON `mutations[]` 에 기록.

---

## 7. 원본 무변경 확인

| 확인 | 결과 |
|---|---|
| 동결 v226 T3 키트 `sha256sum -c SHA256SUMS.txt` | 8/8 OK |
| 동결 v226 구현 산출물 `sha256sum -c SHA256SUMS.txt` | 45/45 OK |
| 동결 트랙 E `sha256sum -c SHA256SUMS.txt` | 9/9 OK |
| 동결 3폴더 + `/workspace/dart/tests/fixtures/parse` 전 파일(131파일) SHA256 목록 | `evidence/frozen-original-sha256-before.txt` 와 `…-after.txt` **바이트 동일**, 목록 sha256 `3a1c56a6c39517dfb0d015cc91d1f6262c424a4a6ac2273a19f06922100599ec` |
| `/workspace/dart` 쓰기 | 없음(픽스처 읽기만; 위 131파일 목록에 포함되어 전후 해시 일치) |
| 원본 키트 3파일 해시(무수정 대조) | `observation/diff-snapshot.mjs` `ad4219a6…` · `evaluator/gate-summary.mjs` `ac4662e3…` · `tests/selftest.mjs` `e6981f5f…` |

---

## 8. 교정 키트 산출물 (`/workspace/downloads/d03-v227-t3-kit-20261227/`)

> 전체 파일 해시는 `SHA256SUMS.txt`(비순환 — 자신 제외) 참조. 주요 파일:

| 경로 | sha256 | 비고 |
|---|---|---|
| `observation/diff-snapshot.mjs` | `93bea27082943e5c459a0d44ccef7f993ba0450b1170a9123db04122526086aa` | EXT-08 serializeChange 추가 |
| `evaluator/gate-summary.mjs` | `dad84c2300b9d80c3e7e7c620fc6efa93a3b13006f708d954607be65b01b1682` | EXT-10·11·12·엄격 검증 |
| `tests/selftest.mjs` | `f38ec2461f1212d3b952570dc5bb7b06b3c767cc6ff1f49ce8ee93e752d05bfc` | 교정 계약 반영·단위시험 추가 |
| `tests/tg-suite.mjs` | `b4f4fbc0e102660d55df3f8e06e2c4dcf182b2db585b254998dbe17ab5494e99` | TG 하네스 |
| `tests/run-tg.mjs` | `8e94cdb9b392c3bf8b024355d08eeb9d091e165752a22663bdaa78219a58258a` | TG 실행기 |
| `tests/tg-01-15-precommit.json` | `1a3938fbe68bd5229d99a8c6e0df987d5a2269cc8593a88cef23ab2c36fb82dd` | 선동결 |
| `tests/tg-01-15-before-after.json` | `407f7c0b249678befb3c2bdada2b148a49ddebb3a9991a6018d8846b7c3b6569` | before/after |
| `scripts/classify-golden-diff.mjs` | `3a39094577b526043db9ffe889e0c2e53d14b23d00c7e3387c136007feb6ed11` | 8분류 요약기 |
| `scripts/v227e_recheck_ext08_crosscheck.mjs` | `202f685eb9b2ba5c49cfdee633ad9eacea996a9d9ef516935e2f272cd8653347` | 기존 84+7 재검증 (변조 사본 임시 경로 디렉터리는 실행 시 생성) |
| `evidence/golden63-v226-8way-summary.json` | `c6904e651cca4220d6ed3b63bb5bfae516d9f311035d131aa726115a2d8b860c` | 8분류 결과 |
| `evidence/mutation19-meaning-check.json` | `68b60062a588cb8ada88a021904cd0cfbb0b5f96c00a1c46a59a3b5793409547` | 변이 19 의미 |
| `evidence/recheck-existing-84-7/` 3파일 | `94a661f4…` · `35358c0d…` · `6f30bea9…` | 합성 84+음성 7+지문 |
| `evidence/frozen-original-sha256-before.txt` / `-after.txt` | `3a1c56a6…` (동일) | 원본 131파일 전후 해시 |
| `README-T3-KIT.md` | `0e965b0327d1bf66349aa120f35c4f2967d445ba3f7a3ac9a5cea51c0ff7dde3` | §8 교정 내역 |
| `adapters/public-observer.mjs`·`observation/snapshot.mjs`·`observation/full-snapshot.mjs`·`normal-controls-recheck.md` | 동결 v226과 동일(복사) | 변경 없음 |
| `00-V227-E-T3-HARDENING-REPORT.md` | (SHA256SUMS.txt 참조) | 이 보고서 |

---

## 9. 잔여·경계 (미완 아님, 범위 명시)

- **정확성 PASS 판정 아님**: 이 트랙은 T3 검수기 교정·독립 시험이다. 골든 63 8분류·합성 84 PASS 는 정식 T3 업무 정확성 최종 합격이 아니다(정식 T3 픽스처·기대값·assertion-map 은 별도 동결 대상).
- **변이 19**: 의미 확인만 수행. 재실행이 필요하면 별도 격리 빌드 단계(승인 범위)다.
- **분류기 규칙**: `EXPECTED_CORRECTION_RULES`·`PENDING_POLICY_RULES`·`DOWNSTREAM_IMPACT_RULES` 는 v2.2.6 기준선 해석으로 고정했다. v2.2.7 완성본 통합 단계에서 `--dist=<v2.2.7 dist>` 로 재사용하되, 새 교정 규칙이 생기면 규칙 레지스트리를 그 단계에서 갱신해야 한다(사후 기대 변경 금지).
- **골든 픽스처 경로**: 트랙 E 사전동결의 `.tmp/v819_track_e/...` 경로는 세션 종료로 삭제되어, 읽기 전용 `/workspace/dart/tests/fixtures/parse`(manifest sha256 `6fc1c91e…`, 63문서, 동결 트리와 동일)를 사용했다. 재검증 스크립트 사본은 이 경로만 바꿨다.
- **지문 고정 상수**: `adapters/public-observer.mjs` 의 `V225_DIST_SHA256` 은 v225 전용 그대로 유지(v226/v2.2.7 교차 실행은 핀 로더·`--expect-*-sha` 로 별도 지문 검증).
- **중간 보고**: 선동결+수정 전 재현 완료 시 `tell_main` 1회 전송 완료.
