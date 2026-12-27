# 01 — EXT-V226-08 T3 비교기 호환성·검수용 교차 실행 검증 보고서

- 작성: 2026-12-27 KST · 트랙 E (`🧪 D-03 v8.19 변이 19개·T3 비교기 검증`)
- 승인: `#172450` (2026-12-27 14:10 KST), 외부 기술감사 v8.19 §11·§14 E
- 성격: **검수 도구 점검·검수용 교차 실행 증거**. 제품 코드·공개 계약·동결 산출물·`/workspace/dart` 무수정.
- 실행 스크립트: `scripts/v819_t3_ext08_crosscheck.mjs`
- 사전 고정 기대값(실행 전 작성·해시 고정): `scripts/v819-t3-ext08-precommit.json` (`sha256 cfc060413d127247eda90709d699a9a740ecbb7dac02f478bb3040b08cee9910`)
- 증거 파일(분리 저장):
  - `evidence/t3-ext08-fingerprints-compat.json` — 지문 게이트·비교기 호환성·계약 검사
  - `evidence/t3-ext08-full-snapshot-diff.json` — 전체 스냅샷 차이 채널(합성 상세 + 골든 63건 집계)
  - `evidence/t3-ext08-atomic-assertions.json` — 14경로 원자 관측값·사전 기대 단언·게이트 요약·음성 대조

---

## 1. 핵심 결과

| 항목 | 판정 | 근거 |
|---|---|---|
| `kind` / `changeKind` 필드 호환성 | 🔴 **비호환** | 키트 `diffSnapshots`는 변경 항목을 `{path, changeKind, before, after}`로 반환(실측). `verification/t3-diff-golden.mjs`는 `c.kind ?? c.change ?? c.type ?? null`을 읽어 `changeKind`를 한 번도 읽지 않음 → 저장 JSON `verification/t3-diff-golden.json`의 변경 **290건 전부 `kind: null`** |
| 지문 검증(제거 안 함) | 🟢 통과 | v225 기준선 `fdcbc73c…`(662,382B)·v226 후보 `249bc732…`(703,481B) 역할·지문 사전 고정. 키트 `loadFrozenParser`는 v225 통과·v226은 `BASELINE_SHA_MISMATCH(3)` 거부(키트 상수 무수정). 핀 로더는 양쪽 통과, 변조 사본은 거부(3), 시험 종료 후 재확인 OK |
| 전체 스냅샷 차이 재현 | 🟢 재현 | 골든 63건: 변경 **43문서 / 290건** (`added 103 · removed 23 · modified 164`), 동결 비교기 집계(43/290)와 일치. 변경 경로 134개(해시 기준) |
| 최상위 키(집합)·순서·타입 계약 | 🟢 위반 0 | 63/63문서 최상위 키 집합·순서 동일(64/64키 60문서, 65/65키 3문서), 최상위 키별 kind 불일치 0. 합성 6픽스처 전부 64키·동일 순서·동일 타입 |
| 중첩 객체 계약 | 🟡 변화 2문서(분류 보존) | `20260402002912`(자기사채 `corporateEntities` 키 5→0 정리), `20260513000874`(하이퍼코퍼레이션 `recipientDetails` 0→10 객체 추가). 키 순서 위반 0. 나머지 61문서 동일 |
| 배열 원소 계약 | 🟢 위반 0 | 배열 hole 0(v225·v226), `recipientDetails` 원소 전부 객체, `subscribers` 원소 전부 문자열. 길이 변화는 `20260513000874` 1문서(`recipientDetails` 0→10, `subscribers` 0→6) |
| 14경로 원자 관측값·사전 기대 단언 | 🟢 84/84 PASS (v225·v226 각각) | 합성 6픽스처 × 14경로 원자값 + 배열 길이 + 계약 검사 = 목표 단언 84개 사전 고정, 양 빌드 전부 PASS |
| 필수 그룹·목표 assertion ID 누락·중복·미실행 검사 | 🟢 검출 확인 | `summarizeReviewGate`: 양 빌드 `executionGate 0 · PASS · formalAcceptance true · completeTargetCoverage true`(84/84, 그룹 6/6). 음성 대조 7종(누락·중복·미등록·미실행·그룹 누락·목표 FAIL·collectionOnly) 전부 해당 사유로 검출 |

**판정:** 현재 `verification/t3-diff-golden.mjs`는 **차이 증거 수집 도구로서만 유효**하며 독립 정확성 합격 게이트가 아니다(외부 감사 v8.19 §11 판단과 일치). 아래 7절의 검수 도구 보완 항목을 권고한다(제품 코드 변경 아님).

---

## 2. 근거 자료와 지문

| 대상 | 경로 | SHA256 | 바이트 | 역할 |
|---|---|---|---:|---|
| v225 기준선 | `/workspace/.tmp/d03_v225_impl/dist-v225.mjs` | `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` | 662,382 | `baseline` — 변경 전 비교 기준 |
| v226 후보 | `/workspace/downloads/d03-v226-impl-20261227/dist-v226.mjs` | `249bc7328d75b91c71e9c6a818aa2301be2eda74160a80ec5d9b6b50757bfcb7` | 703,481 | `candidate` — 검증 대상(변경 후) |

- T3 키트 `/workspace/downloads/d03-v226-t3-kit-20261227/`: `sha256sum -c SHA256SUMS.txt` **8/8 OK** (실행 전 검증, 무수정).
- v226 구현 산출물 `/workspace/downloads/d03-v226-impl-20261227/`: `sha256sum -c SHA256SUMS.txt` **45/45 OK** (실행 전 검증, 무수정).
- 골든 63건 픽스처: 격리 복사본 `/workspace/.tmp/v819_track_e/dart/tests/fixtures/parse`(동결 v225 트리의 같은 디렉터리와 `diff -rq` 동일, manifest 63건 — 실행 시 임시 경로이며 종료 후 삭제).
- 사전 고정 기대값 파일은 실행 전에 작성해 해시(`cfc06041…`)를 고정했고, 스크립트가 그 해시를 산출 JSON에 기록한다.

---

## 3. EXT-V226-08 점검 — `t3-diff-golden.mjs` vs T3 키트

### 3.1 `kind` vs `changeKind` (실측)

| 검사 | 결과 |
|---|---|
| 키트 `observation/diff-snapshot.mjs` 변경 항목 키 | `["path", "changeKind", "before", "after"]` (`changeKind: "added" \| "removed" \| "modified"`) |
| 비교기 `verification/t3-diff-golden.mjs`가 읽는 필드 | `c.kind ?? c.change ?? c.type ?? null` — `changeKind` 미참조 |
| 비교기 저장 JSON `verification/t3-diff-golden.json` | 변경 290건 중 `kind: null` **290건**, 비null 0건 |
| 표본: 키트 `diffSnapshots` 반환 1건 | `changeKind: "modified"`, `before.kind: "number"`, `after.kind: "number"` → 비교기 식 평가 결과 `null` |

- 비교기 `path: c.path ?? …`는 정상적으로 키트의 `path` 배열을 가져간다.
- 비교기 `before: c.before ?? …`, `after: c.after ?? …`는 키트의 스냅샷 항목(`{path, kind, value}` 등)을 그대로 저장한다 — 즉 `before.kind`/`after.kind`는 스냅샷 **항목 종류**(string/null/object…)이고, 변경 분류(added/removed/modified)는 `kind: null`로 유실된다.
- 저장 JSON의 `changedPaths` 키는 `String(c.path)`(배열 → 쉼표 결합 문자열, 예 `treasuryBondSale,bondName`)라 경로 구분이 손실된다(134개 키).

### 3.2 그 밖의 비교기 동작 한계(코드 확인)

| 항목 | 실제 동작 |
|---|---|
| 14경로 원자 관측 함수 호출 | 양쪽 빌드에 `snapshotPublicFields()`를 호출하지만 **반환값을 저장·비교·기대 대조하지 않음** — "호출 여부"만 존재하고 업무 기대 단언 수행은 없음 |
| 최상위 키 순서 불일치 | `keyOrderSame` 불리언을 JSON에 적기만 하고 **실패 종료(비0 종료코드) 없음** |
| 타입 계약 | 최상위·중첩 객체·배열 원소 타입 계약 검사 없음 |
| 지문 검사 | `dist`를 경로로 직접 `import` — SHA256/바이트 지문 검증 없음 |
| 필수 그룹·목표 assertion ID | 사전 동결 `assertion-map`·`gate-summary` 미사용 → 누락·중복·미실행 검사 없음 |
| 종료 코드 | 모든 문서 처리 후 항상 정상 종료(외부 감사 §11 지적과 일치) |

---

## 4. 검수용 교차 실행 검증기 구성

스크립트: `scripts/v819_t3_ext08_crosscheck.mjs` (키트 모듈 `adapters/public-observer.mjs`·`observation/*`·`evaluator/gate-summary.mjs`를 읽기 전용 import).

### 4.1 지문 게이트 — 제거하지 않고 역할·지문 명시

| 검사 | 결과 |
|---|---|
| 키트 `loadFrozenParser(dist-v225)` | 통과 (`distSha256 fdcbc73c…`, 662,382B) |
| 키트 `loadFrozenParser(dist-v226)` | 거부 — `BASELINE_SHA_MISMATCH`, `gateExitCode 3` (키트 상수는 v225 전용; 상수 무수정) |
| 키트 `verifyFingerprint(dist-v225)` / `(dist-v226)` | 통과 / `BASELINE_SHA_MISMATCH(3)` |
| 핀 로더 `v225` (role=`baseline`, 고정 SHA·바이트 대조) | 통과 |
| 핀 로더 `v226` (role=`candidate`, 고정 SHA·바이트 대조) | 통과 |
| 변조 사본(동결 v226 사본 + 61B 추가) 로드 | 거부 — `BASELINE_SHA_MISMATCH`, `gateExitCode 3` (`actualSha256 9b4da0ff…`) |
| 시험 종료 후 `verifyFingerprint()` 재확인 | v225 OK · v226 OK |

- 로딩 절차: 파일 읽기 → SHA256·바이트를 역할별 사전 고정값과 비교 → 불일치 시 `BASELINE_SHA_MISMATCH(gateExitCode 3)` → 통과 시에만 동적 import → `parseReportDocumentHtml` export 및 `structured` 루트 확인.

### 4.2 채널 분리 저장

| 채널 | 파일 | 내용 |
|---|---|---|
| 전체 스냅샷 차이 | `evidence/t3-ext08-full-snapshot-diff.json` | 키트 `captureFullSnapshot`+`diffSnapshots` 결과. 합성 6픽스처 상세(값 포함), 골든 63건은 경로·changeKind·건수·kind 집계만(원시 업무값 미저장 — README §5.5 공개 제한) |
| 원자 관측·기대 단언 | `evidence/t3-ext08-atomic-assertions.json` | `snapshotPublicFields` 14경로(+대상자 4필드·subscribers) 관측값, 사전 고정 기대 84단언, 빌드별 결과, `summarizeReviewGate` 요약, 음성 대조 7종 |
| 지문·호환성·계약 | `evidence/t3-ext08-fingerprints-compat.json` | 핀·지문 게이트 증거, 비교기 호환성, 합성·골든 계약 검사(최상위 키/타입/순서/중첩/배열) |

### 4.3 계약 검사 구분 (합성 픽스처 S1~S6 전부)

| 계약 | 검사 내용 | 결과 |
|---|---|---|
| 최상위 키 집합 (KEY-SET) | v225↔v226 `Object.keys(structured)` 집합 동일 | 6/6 PASS |
| 최상위 키 순서 (KEY-ORDER) | 배열 순서까지 동일 | 6/6 PASS |
| 최상위 타입 (TYPE-TOP) | 키별 스냅샷 kind 동일 + 이 빌드에서 10개 스칼라 경로는 원자값(null·string·number·boolean), 4개 treasury 하위 경로는 string·null | 6/6 PASS (위반 0) |
| 중첩 객체 순서 (ORDER-NESTED) | 공통 키의 상대 순서 동일 | 6/6 PASS |
| 중첩 객체 키 집합 (NESTED-KEYS) | 중첩 객체 `keys` 배열 집합·순서 동일 | 6/6 PASS |
| 배열 길이 (ARRAY-LEN) | `recipientDetails`·`subscribers` 길이 동일 | 6/6 PASS |
| 배열 원소 (ARRAY-ELEM) | hole 0, `recipientDetails[i]` 객체, `subscribers[i]` 문자열 | 6/6 PASS |

- 합성 픽스처 구성: `S1_M9`·`S2_M17`·`S3_M11`·`S4_M12`·`S5_M8`(v225 변이시험 합성 문서), `S6_MIN`(`<DOCUMENT><P>안내</P></DOCUMENT>`). 업무 기대값은 동결 v225 변이시험 픽스처 `assert` 정의에서 가져와 실행 전 고정했다.
- 합성 전체 스냅샷 차이(`diffSnapshots`): `S1_M9`·`S4_M12`에서만 `treasuryBondAcquisition/Sale 의 issueRound·bondName` 4경로 `modified`(string→null) — v226의 자기사채 신원 정리 의도 변화이며, `S2_M17`·`S3_M11`·`S5_M8`·`S6_MIN`은 차이 0.

### 4.4 원자 기대 단언·게이트 요약

| 항목 | v225 (baseline) | v226 (candidate) |
|---|---:|---:|
| 목표 단언 수 (사전 고정) | 84 | 84 |
| 실행/통과 | 84/84 | 84/84 |
| 필수 그룹 | 6/6 (`G-KEY`,`G-TYPE`,`G-ORDER`,`G-NESTED`,`G-ARRAY`,`G-ATOMIC`) | 6/6 |
| `executionGate` | 0 | 0 |
| `accuracyVerdict` | PASS | PASS |
| `completeTargetCoverage` | true | true |
| `formalAcceptance` | true | true |

- 단언 구성: 14경로 원자 기대 34개 + 배열 길이 기대 8개 + 계약 검사 42개(픽스처 6 × 7) = **84개 목표 단언**.
- 게이트(`evaluator/gate-summary.mjs`) 양성 실행은 두 빌드 모두 전 단언 PASS로 `gateExitCode` 계산값 0과 입력 0이 일치했다.

### 4.5 누락·중복·미등록·미실행 음성 대조

| 대조 케이스 | executionGate | accuracyVerdict | 검출 사유 |
|---|---:|---|---|
| 필수 목표 ID 1개 누락(`ATOM-S1-issueRound` 제거) | 0 | INCOMPLETE | `MISSING_REQUIRED_ASSERTION_IDS`, `EXECUTED_TARGET_COUNT_MISMATCH`(83/84) |
| 중복 단언 ID(동일 레코드 복제) | 0 | INCOMPLETE | `DUPLICATE_ASSERTION_IDS` (`ATOM-S1-issueRound`) |
| 미등록(unknown) 단언 ID(`UNREGISTERED-V819-01`) | 0 | INCOMPLETE | `UNKNOWN_ASSERTION_IDS` |
| 미실행(기준선 불일치 `baselineMatch:false`) | 3 | INCOMPLETE | `NOT_EXECUTED`, `BASELINE_SHA_MISMATCH` |
| 필수 그룹 `G-ATOMIC` 전체 누락 | 0 | INCOMPLETE | `MISSING_REQUIRED_GROUPS` |
| 목표 단언 1개 FAIL | 1 | BLOCK | `TARGET_FAILED` |
| `--no-gate`(collectionOnly) | 0 | INCOMPLETE | `COLLECTION_ONLY` |

7종 모두 사전 기대한 사유로 검출됐다(`atomicDoc.summary.negativeCasesVerified` 전부 true).

---

## 5. 골든 63건 교차 실행 — 전체 스냅샷 차이 채널

| 항목 | 값 |
|---|---:|
| 문서 수 | 63 |
| 변경 문서 | 43 |
| 전체 변경 항목 | 290 (added 103 · removed 23 · modified 164) |
| 서로 다른 변경 경로(해시 기준) | 134 |
| 동결 비교기 집계 대조 | 동결 43문서/290건 = 재실행 43문서/290건 — **일치** |

변경 상위(경로 라벨 기준, 원시 값 미저장):

| 경로 라벨 | changeKind | 건수 |
|---|---|---:|
| `treasuryBondSale.bondName` | modified | 42 |
| `treasuryBondSale.issueRound` | modified | 42 |
| `treasuryBondAcquisition.bondName` | modified | 38 |
| `treasuryBondAcquisition.issueRound` | modified | 38 |
| `treasuryBondSale.corporateEntities.<redacted-key>` | removed | 23 |
| `recipientDetails.*` (배열·원소·필드) | added/modified | 98 (상위 키 합계) |
| `subscribers.*` | added/modified | 7 |

- 최상위 키별 합계: `treasuryBondAcquisition` 76 · `treasuryBondSale` 109 · `recipientDetails` 98 · `subscribers` 7.
- 14경로 원자 관측 kind 집계: 10개 스칼라 경로는 v225↔v226 `actualKind`·값 변화 **0문서**. treasury 4경로는 `issueRound`/`bondName` 각각 kind 변화 38문서(Acquisition)·42문서(Sale) — 모두 value→null. `recipientDetails.length`·`subscribers.length` 길이 변화 1문서(`20260513000874`, 0→10 / 0→6).
- 계약 검사: 최상위 키 집합·순서·타입 위반 0(63/63). 중첩 객체 키 집합 변화 2문서(`20260402002912`: `treasuryBondSale.corporateEntities` 키 5→0 및 하위 객체 5개 제거, `20260513000874`: `recipientDetails` 객체 10개 추가·`subscribers` 6개 추가). 키 순서 위반 0. 배열 원소 위반 0·hole 0.
- 원시 업무값(회사명·금액·수치·이름)은 골든 63건 결과에 저장하지 않았다(합성 픽스처만 값 보존).

---

## 6. 결과가 말하지 않는 것(미확인·경계)

- 이 교차 실행은 **검수 도구(비교기·키트 사용 방식) 점검**이며, v2.2.6 업무 정확성의 최종 T3 합격 판정이 아니다. 정식 T3 픽스처·사전 동결 `assertion-map`(기대값)은 키트 README §6에 따라 아직 동결 전이다. 따라서 여기서 쓴 84개 기대 단언은 검수용 합성 픽스처 범위다.
- 골든 63건의 `nestedObjectKeySetChanges` 2문서·배열 길이 변화 1문서는 계약 "위반"이 아니라 **기록된 사실**이다(전자의 자기사채 정리는 v226 의도 경로, 후자의 하이퍼코퍼레이션 대상자 10행은 외부 감사 EXT-V226-01 조사 대상).
- 지문 검증은 로컬 동결 파일에 대한 SHA256·바이트 대조까지이며, 원격 저장소 커밋과의 독립 대조는 이번 트랙 범위가 아니다.

---

## 7. 검수 도구 보완 권고(제품 코드 변경 아님)

1. `t3-diff-golden.mjs`류 비교기는 변경 분류를 `c.changeKind`로 읽어야 한다(`kind`는 키트 변경 항목에 존재하지 않음).
2. `changedPaths` 키는 `JSON.stringify(c.path)` 같은 무손실 표기를 쓰고, 경로 라벨을 임의 결합하지 않는다.
3. 최상위 키 순서·타입 계약 위반은 기록만 하지 말고 비0 종료(게이트)로 올린다.
4. `snapshotPublicFields()` 반환값을 별도 채널로 저장하고, 사전 동결 기대 단언과 대조해야 한다(호출 여부 ≠ 기대 단언 수행).
5. 지문은 실행 전·후 각각 역할별 허용 지문으로 검증하고, 변조·불일치 시 `BASELINE_SHA_MISMATCH(3)`로 중단한다(키트의 v225 전용 상수는 유지).
6. `evaluator/gate-summary.mjs`의 `summarizeReviewGate`로 필수 그룹·목표 assertion ID 누락·중복·미등록·미실행을 검사하고, 실행 게이트(0..3)와 정확성 판정(PASS/BLOCK/INCOMPLETE)을 분리 보고한다.
