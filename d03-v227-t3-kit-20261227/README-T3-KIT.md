# D-03 v2.2.6 T3 RC1-A + RC1-B 통합 독립 검증 키트 (U-R4b) — **v2.2.7 V227-E 교정판**

- 작성: 2026-12-27 KST · U-R4b 트랙 (원본 동결분) / 2026-12-27 KST V227-E 교정(승인 `#172659`, 별도 폴더 `d03-v227-t3-kit-20261227`)
- ⚠ 이 폴더는 동결 v2.2.6 키트(`/workspace/downloads/d03-v226-t3-kit-20261227/`)의 **별도 교정본**이다. 동결 원본은 수정하지 않았다. 교정 내역은 §8 을 따른다(§4·§8 충돌 시 §8 우선).
- 성격: **참조 검증 모듈 + 자체시험 키트**. 제품 코드·공개 계약·기존 기대값·동결 dist·T1·T2 증거는 수정하지 않았다.
- 기반 원문:
  - 외부 기술감사 v8.16 §13 `RC1-A` — `adapters/public-observer.mjs`, `observation/snapshot.mjs`, §13.3 자체시험 초안
  - 외부 기술감사 v8.18 §7 `RC1-B` — `observation/full-snapshot.mjs`, `observation/diff-snapshot.mjs` 참조 코드
  - 설계 패키지 `03-t3-rc1a-compatibility-review.md` §4 — `EXT-AUDIT-004` 실행 게이트/정확성 판정 분리
  - 외부 기술감사 v8.18 §8 — 필수 목표 단언 ID 집합 완전성 검사
- 실행 환경: Node.js v22.14.0 (`/workspace/.tools/node22/bin/node`) · ESM(`.mjs`) · 외부 의존성 0 (내장 모듈만)

---

## 1. 구성

| 경로 | 역할 | 원문 대비 보강 |
|---|---|---|
| `adapters/public-observer.mjs` | 동결 파서 로딩·지문 게이트·공개 `parse` 래퍼 | 모든 오류에 `error.code`·`error.gateExitCode` 부여(ENOENT→`DIST_FILE_MISSING(3)`, SHA 불일치→`BASELINE_SHA_MISMATCH(3)`, export/root/HTML 오류→2). **`verifyFingerprint()`** 헬퍼·인스턴스 메서드 추가(시험 종료 후 지문 재확인) |
| `observation/snapshot.mjs` | 공개 필드 원자 관측(§13.2 14경로 + 대상자 4필드 + subscribers) | 모든 오류에 `error.code`·`gateExitCode=2`·`detail`. `snapshotPublicFields` 첫머리 `STRUCTURED_ROOT_MISSING` 보호. **`arrayStates` 길이 단언 헬퍼** `findArrayState`·`evaluateArrayLength`·`assertArrayLength` 추가(빈 배열/누락/undefined/null 구분) |
| `observation/full-snapshot.mjs` | 반환 `structured` 전체 재귀 스냅샷(v8.18 §7.1 참조 구현) | 원문 동작·메시지 그대로 + `error.code`·`gateExitCode=2` 부착 |
| `observation/diff-snapshot.mjs` | 두 전체 스냅샷의 전 경로 added/removed/modified 비교(v8.18 §7.2 참조 구현) | 원문 동작 그대로 + `error.code`·`gateExitCode=2` + 입력 스냅샷 형태 검증(`SNAPSHOT_INVALID`·`SNAPSHOT_ENTRY_INVALID`) |
| `evaluator/gate-summary.mjs` | `EXT-AUDIT-004` + v8.18 §8 — 실행 게이트(0..3)와 정확성 판정(PASS/BLOCK/INCOMPLETE) 분리, 필수 그룹 + **필수 목표 단언 ID** 완전성 검사 | 신규 구현(03 §4.1·§4.2 규칙 1~9 + v8.18 §8 `missingRequiredAssertionIds`·`duplicateAssertionIds`·`unknownAssertionIds`·`executedTargetCount === expectedTargetCount`) |
| `tests/selftest.mjs` | 5개 모듈 `node --check` + 단위 자체시험 + (선택) 동결 dist 통합 검사 | 누락/undefined/null/0/-0/배열 hole/순환참조/비유한 숫자/HELD 100%/필수 단언 ID 누락·중복·미등록/`--no-gate` 등 |
| `normal-controls-recheck.md` | `v8.18` 조건 ④ 정상 대조군 후보(취득 4·매도 11) 원문 재확인 보고서 | 15문서 전부 `contaminated-not-event` 판정 |
| `SHA256SUMS.txt` | 비순환 체크섬(이 파일 자신 제외) | `sha256sum -c SHA256SUMS.txt` |

---

## 2. 실행 방법

```sh
# (선택) 개별 구문 검사
node --check adapters/public-observer.mjs
node --check observation/snapshot.mjs
node --check observation/full-snapshot.mjs
node --check observation/diff-snapshot.mjs
node --check evaluator/gate-summary.mjs

# 단위 자체시험(동결 dist 불필요)
node tests/selftest.mjs

# 동결 dist-v225 통합 검사 포함
node tests/selftest.mjs --dist=/workspace/.tmp/d03_v225_impl/dist-v225.mjs
```

- `tests/selftest.mjs`는 키트 루트를 `import.meta.url` 기준으로 계산하므로 cwd 무관하다.
- 종료 코드: 실패 0건 → `0`, 하나라도 실패 → `1`. 결과는 그룹별 PASS/FAIL/SKIP 요약으로 출력한다.
- `--dist` 미지정 시 dist 통합 검사 1건은 `SKIP`으로 기록되고 나머지 단위시험은 그대로 실행된다.

### 2026-12-27 실행 기록

| 조건 | 결과 |
|---|---|
| `node tests/selftest.mjs` (`--dist` 없음) | syntax 5 PASS · public-observer 6 PASS · snapshot 18 PASS · full-snapshot 11 PASS · diff-snapshot 7 PASS · gate-summary 19 PASS · dist 통합 1 SKIP → **TOTAL PASS 66 / FAIL 0 / SKIP 1 (exit 0)** |
| `node tests/selftest.mjs --dist=/workspace/.tmp/d03_v225_impl/dist-v225.mjs` | 위 + dist 통합 5 PASS → **TOTAL PASS 71 / FAIL 0 / SKIP 0 (exit 0)** |

- 동결 dist: 662,382 B · SHA256 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` (시험 후 지문 재확인 OK, 무수정).
- dist 통합 검사가 확인한 것: 로딩·지문 일치, 최소 합성 문서(`<DOCUMENT><P>안내</P></DOCUMENT>`)의 `structured` 64키·`snapshotPublicFields` 14필드/arrayStates 2, `captureFullSnapshot` 루트 keys 64, 자기 스냅샷 `diffSnapshots` 0건, 빈 HTML `INVALID_HTML_FIXTURE(2)`, 시험 종료 후 `verifyFingerprint()` OK.

---

## 3. 사용 예

```js
import { loadFrozenParser } from "./adapters/public-observer.mjs";
import { snapshotPublicFields, assertArrayLength } from "./observation/snapshot.mjs";
import { captureFullSnapshot } from "./observation/full-snapshot.mjs";
import { diffSnapshots } from "./observation/diff-snapshot.mjs";
import { summarizeReviewGate } from "./evaluator/gate-summary.mjs";

const parser = await loadFrozenParser("/workspace/.tmp/d03_v225_impl/dist-v225.mjs");
try {
  const parsed = parser.parse(html, null);           // 합성 픽스처 HTML 만
  const publicSnap = snapshotPublicFields(parsed);   // 원자 관측 14경로+대상자
  const subLen = assertArrayLength(publicSnap.arrayStates, "structured.subscribers", 0);
  const fullSnap = captureFullSnapshot(parsed.structured); // 전체 경로 스냅샷

  // v225 기준선 스냅샷과 v226 후보 스냅샷 비교
  // const changes = diffSnapshots(baselineFull, candidateFull);

  // 실행 결과(236 R2 §3.4 결과 JSON 형태) + 사전 동결 assertion-map.json
  const gate = summarizeReviewGate({
    assertions,            // AtomicAssertionEvidence[]
    assertionMap,          // 사전 동결 assertion-map.json
    invalidCount: 0,
    baselineMatch: true,
    collectionOnly: false, // --no-gate 여부
    gateExitCode: 0,       // 236 summary.gateExitCode (교차 확인)
  });
  // gate.executionGate / gate.accuracyVerdict / gate.formalAcceptance ...
} finally {
  await parser.verifyFingerprint(); // 시험 종료 후 지문 재확인(BASELINE_SHA_MISMATCH=3)
}
```

### 오류 코드 → 종료 코드 (`error.code` / `error.gateExitCode`)

| 모듈 | 코드 | gateExitCode |
|---|---|---:|
| public-observer | `INVALID_DIST_PATH`, `DIST_FILE_MISSING`, `DIST_READ_FAILED`, `BASELINE_SHA_MISMATCH` | 3 |
| public-observer | `PARSER_IMPORT_FAILED`, `PARSER_EXPORT_MISSING`, `PARSER_RUNTIME_ERROR`, `INVALID_HTML_FIXTURE`, `STRUCTURED_ROOT_MISSING` | 2 |
| snapshot | `INVALID_FIELD_PATH`, `NON_FINITE_OBSERVATION`, `NON_ATOMIC_OBSERVATION`, `UNSUPPORTED_OBSERVATION`, `STRUCTURED_ROOT_MISSING`, `ARRAY_EXPECTED`, `SPARSE_ARRAY`, `INVALID_RECIPIENT`, `ARRAY_STATES_INVALID`, `ARRAY_STATE_MISSING`, `ARRAY_STATE_INVALID`, `INVALID_EXPECTED_LENGTH` | 2 |
| full-snapshot | `NON_FINITE_NUMBER`, `UNSUPPORTED_VALUE`, `CIRCULAR_REFERENCE`, `NON_PLAIN_OBJECT`, `ACCESSOR_NOT_SUPPORTED` | 2 |
| diff-snapshot | `SNAPSHOT_INVALID`, `SNAPSHOT_ENTRY_INVALID`, `DUPLICATE_PATH` | 2 |
| diff-snapshot (v2.2.7) | `INVALID_CHANGE_ENTRY`, `INVALID_CHANGE_PATH`, `INVALID_CHANGE_KIND`, `INCOMPLETE_CHANGE_EVIDENCE` | 2 |
| gate-summary | `GATE_INPUT_INVALID`, `ASSERTION_MAP_MISSING`, `ASSERTION_MAP_INVALID`, `ASSERTIONS_NOT_ARRAY`, `ASSERTION_RECORD_INVALID`, `RUN_RESULT_INVALID` | 2 |

- `error.message`는 원문(v8.16 §13 / v8.18 §7)과 같은 코드 문자열(또는 `CODE:상세`)이며, 기계 판독은 `error.code`·`error.gateExitCode`를 쓴다.

---

## 4. `evaluator/gate-summary.mjs` 계약

### 4.1 입력

```js
summarizeReviewGate({
  assertions,        // Array<AtomicAssertionEvidence 형태 레코드>
  assertionMap,      // 사전 동결 assertion-map.json (필수)
  invalidCount,      // 또는 invalid: Array. 없으면 summary.invalid
  baselineMatch,     // false → 게이트 3 · INCOMPLETE(NOT_EXECUTED, <baselineReason>)
  baselineReason,    // 기본 "BASELINE_SHA_MISMATCH" (예: "DIST_FILE_MISSING")
  collectionOnly,    // --no-gate 로 실행됨(또는 noGate:true / mode:"collection-only")
  gateExitCode,      // 236 summary.gateExitCode. 계산값과 다르면 INVALID·BLOCK
})
```

- 단언 레코드는 `assertionId` 필수. 선택: `groupId`, `isTargetAssertion`(또는 `isTarget`), `expectationType`, `scored`, `passed`.
- `expectationType ∈ {POLICY_PENDING, INSUFFICIENT_EVIDENCE}` → 자동 `scored:false`, `passed:null`(HELD). `scored`가 없는 일반 단언은 `scored:true`.
- `assertionMap`은 236 §6 형식(`assertions[].isTarget`, `groups[].groupId`)을 따르며, 03 부록의 `requiredGroups`(문자열 또는 `{groupId}` 배열)를 지원한다. `requiredGroups`가 없으면 `groups[]` 중 `required!==false`인 그룹을 필수로 본다. `requiredTargetAssertionIds`가 있으면 이를 필수 목표 단언 집합으로 우선한다. 그 외엔 `assertions[]` 중 target인 ID 전부가 필수 목표 단언 ID다.
- `summarizeRunResult(runResult, assertionMap, options)`는 236 결과 JSON(`{ assertions, summary:{invalid, gateExitCode}, baselineMatch, mode }`)을 그대로 넘기는 래퍼다.

### 4.2 결정 규칙(03 §4.2 우선순위, 위에서 먼저 맞는 것)

| 순 | 조건 | `executionGate` | `accuracyVerdict` | `reasons` |
|---:|---|---|---|---|
| 1 | `baselineMatch === false` | 3 | INCOMPLETE | `NOT_EXECUTED`, `<baselineReason>` |
| 2 | INVALID ≥ 1 또는 `gateExitCode` 불일치 | 2 | BLOCK | `INVALID_PRESENT`(+`GATE_EXIT_CODE_MISMATCH`) |
| 3 | 채점 목표 단언 FAIL > 0 | 1 | BLOCK | `TARGET_FAILED` |
| 4 | `collectionOnly` | 0/1 (부가 FAIL 시 1) | INCOMPLETE | `COLLECTION_ONLY` |
| 5 | `totalTargetCount===0` 또는 `scoredTargetCount===0` | 0/1 | INCOMPLETE | `NO_SCORED_TARGETS`(+ HELD 있으면 `HELD_TARGETS_PENDING`) |
| 6 | 필수 그룹 누락 | 0/1 | INCOMPLETE | `MISSING_REQUIRED_GROUPS` |
| 6b | **목표 단언 ID 완전성 실패**(v8.18 §8) | 0/1 | INCOMPLETE | `MISSING_REQUIRED_ASSERTION_IDS`·`DUPLICATE_ASSERTION_IDS`·`UNKNOWN_ASSERTION_IDS`·`EXECUTED_TARGET_COUNT_MISMATCH` 중 해당 |
| 7 | HELD > 0 | 0/1 | INCOMPLETE | `HELD_TARGETS_PENDING` |
| 8 | 부가 단언 FAIL만 존재 | 1 | INCOMPLETE | `ANCILLARY_FAILED_ONLY` |
| 9 | 그 외 | 0 | PASS | `[]` |

- `formalAcceptance`는 `executionGate===0 && accuracyVerdict==="PASS" && collectionOnly===false && invalidCount===0 && failedTargetCount===0 && ancillaryFailCount===0 && heldTargetCount===0 && scoredTargetCount>0 && missingRequiredGroups.length===0 && completeTargetCoverage===true && baselineMatch===true` 일 때만 `true`.
- `completeTargetCoverage = missingRequiredAssertionIds.length===0 && duplicateAssertionIds.length===0 && unknownAssertionIds.length===0 && executedTargetCount===expectedTargetCount` (v8.18 §8).

### 4.3 반환 필드

03 §4.1의 `ReviewGateSummary` 필드: `executionGate`, `accuracyVerdict`, `scoredTargetCount`, `failedTargetCount`, `heldTargetCount`, `missingRequiredGroups`, `collectionOnly`, `totalTargetCount`, `invalidCount`, `ancillaryFailCount`, `reasons`, `formalAcceptance`
+ v8.18 §8·추적 필드: `expectedTargetCount`, `executedTargetCount`, `missingRequiredAssertionIds`, `duplicateAssertionIds`, `unknownAssertionIds`, `completeTargetCoverage`, `requiredGroups`, `executedGroups`, `baselineMatch`, `gateExitCodeProvided`, `gateExitCodeMismatch`

- 참고: 03 §4.2의 예시 (a)(HELD 20건)는 규칙 5와 규칙 7이 동시에 성립한다. 이 구현은 `NO_SCORED_TARGETS`와 `HELD_TARGETS_PENDING`을 모두 `reasons`에 남기고 `accuracyVerdict:"INCOMPLETE"`로 판정한다.

---

## 5. `v225 ↔ v226` 교차 실행 방법

동일한 독립 시험(fixture HTML + 사전 동결 `assertion-map.json` + 기대값)을 두 동결 빌드에 교차 실행하는 절차다.

1. **두 빌드의 SHA를 사전 동결할 때 기록한다.**
   - v225 기준선: `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` (662,382 B).
   - v226 후보: 격리 빌드에서 생성한 dist의 SHA256·바이트 수를 **실행 전에** 기록한다.
   - ⚠ `adapters/public-observer.mjs`의 `V225_DIST_SHA256`은 **동결 v225 전용 상수**다. v226 교차 실행을 위해 이 상수를 고치지 말고, 러너가 v226 동결 SHA로 같은 지문 검증(읽기 → SHA256 비교 → 불일치 시 `BASELINE_SHA_MISMATCH(3)`)을 수행한 뒤 `loadFrozenParser`와 동일한 `parse` 래퍼로 `parseReportDocumentHtml`을 호출한다.
2. **v225 기준 실행**: `loadFrozenParser(distV225)`로 픽스처를 파싱 →
   - `snapshotPublicFields(parsed)` → 원자 관측(19경로+대상자)
   - `captureFullSnapshot(parsed.structured)` → 전체 경로 스냅샷(64키/첨부 66키를 선언 목록 없이 관측)
   - `summarizeReviewGate(...)` → v225 실행 결과의 게이트·정확성 판정·커버리지
3. **v226 후보 실행**: 위와 동일한 픽스처·동일 `assertion-map.json`으로 실행 → 후보 스냅샷·판정.
4. **비교**:
   - `diffSnapshots(baselineFull, candidateFull)` → 전체 경로의 added/removed/modified 목록(예상 밖 형제 필드 변화·키 추가/삭제·null↔missing·0↔-0·배열 길이/순서·대상자 하위 필드·취득/매도 객체 전 필드).
   - `snapshotPublicFields`의 원자 관측을 경로별로 대조(누락·null·값·배열 구분).
   - 각 빌드의 `summarizeReviewGate` 결과(`formalAcceptance`·`completeTargetCoverage`·`missingRequiredAssertionIds`)를 함께 기록.
5. **해석 주의**:
   - `diffSnapshots`는 객체·배열 컨테이너 항목(`object`·`array`)의 변화도 함께 기록하므로 **원시 차이 개수를 업무 필드 변경 건수로 그대로 집계하지 않는다.** 업무 필드 변화는 말단 leaf + 컨테이너 맥락으로 판정한다.
   - `diffSnapshots`는 비교 전용이며 정확성 PASS/FAIL을 만들지 않는다. 정확성 판정은 사전 동결된 기대 단언과 `summarizeReviewGate`만 만든다.
   - 공개 자료 제출 시 원문·회사명·금액·접수번호가 담긴 스냅샷 원본을 그대로 공개하지 않는다(합성 픽스처만 공개 가능).

---

## 6. 미포함(독립 기대값 최종 동결 전 영역)

이 키트는 **관측·비교·요약 모듈과 자체시험**만 포함한다. 다음은 포함하지 않았으며 별도 동결·승인이 필요하다.

- 정식 T3 픽스처(합성 문서 HTML) 및 fixture ID 체계
- 사전 동결 **기대값**·`assertion-map.json`(필수 목표 단언 ID 집합·필수 그룹·expectationType 태그·근거)
- 236 R2 §3.4 러너 CLI(`run-t3.mjs`): `--internal`·`--no-gate`·`--only=<GROUP>` 파싱, 종료 코드 0/1/2/3 처리, 결과 JSON 조립, 출력 파일 쓰기
- 변이 시험 정의·메타데이터(`EXT-V225-08A` `descriptionConsistency` 등)와 변이 실행기
- 정책 미결(P-1 정확명 계약, P-4 수치 임계) 관련 기대와 평가 규칙
- CI 등록(`EXT-CI-001`)·제품 저장소 반영·운영 DB/재처리
- `236 R2`·기존 시험 원본·동결 `dist-v225`·기존 T1·T2 7파일 수정(금지)

---

## 7. 경계·주의

- 제품·시험 원본·기대값·동결 dist·`/workspace/dart`·구현 트랙 산출물(`/workspace/downloads/d03-v226-impl-20261227/`) 무수정.
- GitHub(`rhk103/dart`, `rhk103/DART-`) 쓰기·운영 DB·오라클 SSH·Codex 추가 호출 없음.
- `observation/full-snapshot.mjs`는 일반 JSON 형태의 반환 구조만 대상으로 한다(클래스 인스턴스·accessor·순환 참조·비유한 숫자·symbol/function/bigint는 오류).
- `observation/snapshot.mjs`는 v8.16 §13.2 원래 관측 경로를 유지한다(전체 64/66키 관측은 `full-snapshot.mjs` 담당). `financials` 등 객체 말단을 추가 관측하려면 `inspectField`의 `NON_ATOMIC_OBSERVATION`을 어댑터에서 `INVALID(NON_ATOMIC_OBSERVATION:<path>)`로 기록하거나 별도 경로로 분해해야 한다.
- 모든 자체시험 픽스처는 가상 값·합성 문서이다.

---

## 8. v2.2.7 V227-E 교정 내역 (승인 `#172659`, 외부 기술감사 v8.20 §8~11·§15[6])

동결 v2.2.6 키트의 계약을 다음처럼 교정했다. 동결 원본 폴더는 무수정이다.

### 8.1 모듈 교정

| 파일 | 교정 |
|---|---|
| `observation/diff-snapshot.mjs` | **EXT-V226-08 추가**: `serializeChange(c)`·`serializeChanges(changes)` — `{path, changeKind, before, after}` → `{path, kind, before, after}` 명시 변환. `changeKind` 누락·미등록 → `INVALID_CHANGE_KIND`, 잘못된 path(배열 아님·빈 문자열·음수·소수·희소) → `INVALID_CHANGE_PATH`, `before`/`after` 누락 → `INCOMPLETE_CHANGE_EVIDENCE`, 항목 비객체 → `INVALID_CHANGE_ENTRY` (모두 gateExitCode 2, silent null 금지). `diffSnapshots` 자체 동작은 불변. |
| `evaluator/gate-summary.mjs` | **EXT-V226-10**: `expectationType` 권위를 동결 맵에 고정. 맵 미등록·누락 유형 → `ASSERTION_MAP_INVALID(2)`. 실행 레코드가 다른 값을 제출하면 `recordConflicts` 에 등록하고 `invalidCount` 증가 · `executionGate 2 · BLOCK` · `EXPECTATION_TYPE_CONFLICT`/`RECORD_AUTHORITY_CONFLICT` 사유. **EXT-V226-11**: `baselineMatch` 가 `typeof === "boolean"` 이 아니면 `executionGate 3 · INCOMPLETE · BASELINE_EVIDENCE_MISSING`; `false` 면 `NOT_EXECUTED` + `<baselineReason>`(기본 `BASELINE_MISMATCH`). **EXT-V226-12**: `isTarget`·`isTargetAssertion`·`groupId`·`scored` 도 동결 맵 권위(레코드 불일치 → INVALID). `requiredTargetAssertionIds` 중복 → `ASSERTION_MAP_INVALID`, 대상 집합 축소는 `targetSubsetDeclaration:{declared:true, rationale}` 가 있을 때만 허용(없으면 `ASSERTION_MAP_INVALID`). **신규 엄격 검증**: `invalidCount` 음수·소수·비수치(null·문자열·NaN·Infinity·-0) → `GATE_INPUT_INVALID(2)`(`invalid: Array` 는 길이로 허용). collection-only 플래그(`collectionOnly`·`noGate`·`mode`)가 서로 충돌하거나 타입 오류면 → `GATE_INPUT_INVALID(2)`. 반환 필드에 `invalidCountInput`·`recordConflictCount`·`recordConflicts`·`baselineEvidenceMissing` 추가. 실행 게이트/정확성 분리·HELD·커버리지 규칙은 유지. |
| `scripts/classify-golden-diff.mjs` | **EXT-V226-13 신규**: 골든 63건 전체 스냅샷 차이 8분류 자동 요약기. 경로 식별은 `JSON.stringify(path)`(`pathKey`), `String(path)` 키 충돌은 `findNaivePathCollisions` 로 별도 보고. CLI: `--dist=<후보 dist>` `--baseline-dist` `--fixtures` `--out` `--label` `--expect-baseline-sha` `--expect-candidate-sha`. 원시 업무값 미저장. 정확성 PASS/FAIL 을 만들지 않는다(분류·집계 전용). |
| `tests/tg-suite.mjs`·`tests/run-tg.mjs` | 독립 시험 TG-00~15 하네스·실행기. 같은 하네스를 동결 v2.2.6 키트(수정 전)와 교정 키트(수정 후)에 실행한다. |
| `tests/tg-01-15-precommit.json` | TG-00~15 선동결(구현 전 작성·해시 고정). 기존 음성 대조 7개와의 관계·중복 없음 매핑 포함. |
| `tests/tg-01-15-before-after.json` | 수정 전(동결 키트)·수정 후(교정 키트) 실행 결과와 선동결 해시. |
| `scripts/v227e_recheck_ext08_crosscheck.mjs` | 트랙 E 교차 실행 검증기 사본(키트 경로만 교정 키트로). 기존 합성 84 단언 + 음성 대조 7 + 지문 게이트·변조 사본 거부 재검증용. |
| `evidence/golden63-v226-8way-summary.json` | v2.2.6 기준선(v225↔v226) 63문서 290건 8분류표 실행 결과. |
| `evidence/recheck-existing-84-7/` | 기존 합성 84 + 음성 7 + 지문 게이트 재검증 증거 3파일. |
| `evidence/mutation19-meaning-check.json` | 변이 19개 의미 확인(M15 relocated·M9C 재구성 입력 구분 포함). |

### 8.2 gate-summary 입력/반환 계약 변경 요약

- `baselineMatch` 는 정식 수락 경로에서 **필수 불리언 `true`** 다. 누락·null·문자열 등은 `BASELINE_EVIDENCE_MISSING`.
- 실행 레코드의 `expectationType`·`scored`·`isTargetAssertion`·`isTarget`·`groupId` 는 **제출하면 동결 맵과 같아야 한다**(권위 검사). 다르면 INVALID.
- `requiredTargetAssertionIds` 는 동결 맵 대상의 부분집합이되 **명시 근거 선언이 있어야** 하고 중복은 금지한다.
- `invalidCount`·collection-only 플래그는 엄격 검증한다.
- `summarizeRunResult` 는 결과 JSON 의 `mode`·`collectionOnly`·`noGate` 를 그대로 넘겨 충돌을 잡는다.

### 8.3 실행

```sh
# 단위 자체시험(교정 포함)
node tests/selftest.mjs
node tests/selftest.mjs --dist=/workspace/.tmp/d03_v225_impl/dist-v225.mjs

# TG-00~15 (수정 전 동결 키트 → 수정 후 교정 키트)
node tests/run-tg.mjs --kit=/workspace/downloads/d03-v226-t3-kit-20261227 --out=<before.json> --label=before
node tests/run-tg.mjs --kit=/workspace/downloads/d03-v227-t3-kit-20261227 --out=<after.json> --label=after

# 기존 합성 84 + 음성 7 재검증
node scripts/v227e_recheck_ext08_crosscheck.mjs <evidence-dir>

# 골든 63건 8분류 요약
node scripts/classify-golden-diff.mjs --dist=<후보 dist> --label=v226 --out=evidence/golden63-v226-8way-summary.json
```
