# D-03 v2.2.6 T3 RC1-A + RC1-B 통합 독립 검증 키트 (U-R4b)

- 작성: 2026-12-27 KST · U-R4b 트랙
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
