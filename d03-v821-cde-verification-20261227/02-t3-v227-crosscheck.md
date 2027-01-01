# 02 — EXT-V227-10 교정 T3 키트로 v226↔v227 교차 실행 · 변이 19개 재실행 보고서

- 작성: 2026-12-27 KST · D-03 v8.21 §17 트랙 D (T3 v227 교차 실행 · 변이 19)
- 승인: `#173058`
- 성격: **격리 검수 검증**. 제품·동결 산출물·교정 T3 키트·`/workspace/dart` 무수정. 운영 DB·외부 API·실발송·Gemini 호출·GitHub 쓰기·Codex 호출 없음.
- 산출: `02-t3-v227-crosscheck.json`(요약) · `03-mutation19-v227.json`(변이 19 상세) · `evidence/`(교차 실행 증거 5파일 + 키트 selftest 2파일) · `scripts/`(실행 스크립트·선동결)
- 사전 고정: `scripts/v821-t3-crosscheck-precommit.json` sha256 `49e4d18c79573fa6d15070ee8e1210a596883061136759ca85ddc773da3935a8`

---

## 1. 핵심 결과

| 항목 | 결과 |
|---|---|
| 지문 고정 | v226 기준선 `249bc7328d75b91c71e9c6a818aa2301be2eda74160a80ec5d9b6b50757bfcb7` (703,481B) · v227 후보 `aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608` (735,201B) — 실행 전·후 대조 OK |
| 지문 게이트 | 핀 로더 v226·v227 통과, 변조 사본(v227 + 66B) `BASELINE_SHA_MISMATCH(3)` 거부, 종료 후 `verifyFingerprint` v226·v227 OK. 키트 자체 `loadFrozenParser`(v225 전용 상수 `fdcbc73c…`)는 v226·v227 모두 `BASELINE_SHA_MISMATCH(3)` — 정상(상수 무수정) |
| 합성 84단언 | v226 **84/84 PASS** · v227 **84/84 PASS** — 양쪽 `executionGate 0 · PASS · formalAcceptance true · completeTargetCoverage true`(그룹 6/6, 목표 단언 84/84) |
| 음성 대조 7종 | 누락·중복·미등록·미실행(baselineMatch:false)·필수 그룹 누락·목표 FAIL·collectionOnly — **7/7 사전 기대 사유로 검출** |
| TG-00~15 | 교정 키트 재실행 **16/16 PASS** (TG-00 대조군 PASS, TG-01~15 전부 PASS). 키트 selftest `82 PASS / 0 FAIL / 1 SKIP`(--dist 없음), `--dist=dist-v225` `87 PASS / 0 FAIL / 0 SKIP` |
| 골든 63건 v226→v227 | 변경 **1문서 / 38항목** — `removed 29 · modified 9 · added 0` (하이퍼코퍼레이션 `20260513000874` 1건만 변경), 나머지 62문서 0. 동결 비교기 집계(1/38) 재현 일치. 최상위 키 집합·순서·타입 위반 0, 배열 hole 0·원소 kind 위반 0 |
| 8분류기 (교정 키트) | 63문서·38변경 전건 분류 — primary: `pending_policy` 38(`PENDING-V227A-TABLE-ROLE-RECIPIENT-SUBSCRIBER`), 교차: `downstream_impact` 38(`DOWNSTREAM-RECIPIENT-ALLOCATION-TO-API`), sameCause `V227A-TABLE-ROLE-BOUNDARY` 1문서 38건. 그 외 분류 primary 0(컨테이너 5·실질 리프 7는 비-primary). JSON 경로키 38개·`String(path)` 충돌 0 |
| 변이 19개 v227 재실행 | **19/19 killed** — applicable 17 · **relocated 2(M11·M15)** · unmapped/obsolete/survived/buildFailed/error 0. 무변이 baseline 19/19 픽스처 PASS. 원복 SHA256 19/19 일치, 원복 후 재빌드 dist = 동결 v227 지문(`aadce063…`) |
| 원본 무수정 | v227 T3 키트·v227 impl·v226 impl `sha256sum -c` 전건 OK(rc 0), `/workspace/dart` HEAD `2d06f523…` 무변경 |

---

## 2. 실행 방법·경계

1. **교정 T3 키트**: `/workspace/downloads/d03-v227-t3-kit-20261227` (V227-E 교정판, `sha256sum -c SHA256SUMS.txt` 8/8 OK). 모듈(public-observer·snapshot·full-snapshot·diff-snapshot·gate-summary)을 읽기 전용 import.
2. **사전 고정**: `scripts/v821-t3-crosscheck-precommit.json` 작성·해시 고정 — v226·v227 지문, 골든 기대(1문서/38항목, 동결 비교기 산출 기준), 합성 6픽스처(S1_M9·S2_M17·S3_M11·S4_M12·S5_M8·S6_MIN) 14경로 원자 기대 34 + 배열 길이 8 + 계약 검사 42 = **84 목표 단언**. 기대값은 v8.19 precommit 과 동일(입력 동일), v227 관측에 맞춰 변경하지 않았다.
3. **교차 실행기**: `scripts/v821_t3_v227_crosscheck.mjs` → `evidence/t3-ext08-fingerprints-compat.json` · `t3-ext08-full-snapshot-diff.json` · `t3-ext08-atomic-assertions.json`.
   - 지문은 제거하지 않고 역할별(기준선 v226·후보 v227) 핀 로더로 SHA256·바이트 대조 후에만 import. 변조 사본 거부 시험 포함.
   - 합성 84단언·음성 7종은 교정 `gate-summary.mjs` 로 게이트/정확성 분리 평가. 전체 스냅샷 차이(`diffSnapshots`)는 별도 채널(원시 업무값 미저장 — 골든 63건은 경로·종류·건수만).
4. **8분류**: 교정 키트 `scripts/classify-golden-diff.mjs` 를 v226↔v227 로 직접 실행(`--expect-baseline-sha`·`--expect-candidate-sha` 고정) → `evidence/golden63-v227-8way-summary.json`.
5. **TG 재실행**: 교정 키트 `tests/run-tg.mjs --kit=<교정 키트>` → `evidence/tg-v227-rerun.json`. 키트 자체 `tests/selftest.mjs` 2회 실행 → `evidence/selftest-v227-kit*.txt`.
6. **변이 19**: `scripts/v821_mutation19_v227_runner.mjs` — 고정 v226 트리 + 동결 patch 로 만든 격리 v227 트리(`/workspace/.tmp/d03_v821_cde/v227/dart`, 변경 12파일 SHA = `changed-files.txt` 일치, 무변이 빌드 = 동결 v227 지문)에서만 변이 적용·`node ./build.mjs`·격리 dist 실행·단언 평가·원복. v225 원본 `mutations-v225.mjs`·`fixtures.mjs` 는 읽기 전용 import.

---

## 3. 합성 84단언 · 음성 대조 7 (교정 `evaluator/gate-summary.mjs`)

| 항목 | v226 (baseline) | v227 (candidate) |
|---|---:|---:|
| 목표 단언 수(사전 고정) | 84 | 84 |
| 실행/통과 | 84/84 | 84/84 |
| 필수 그룹 | 6/6 (`G-KEY`,`G-TYPE`,`G-ORDER`,`G-NESTED`,`G-ARRAY`,`G-ATOMIC`) | 6/6 |
| `executionGate` | 0 | 0 |
| `accuracyVerdict` | PASS | PASS |
| `completeTargetCoverage` | true | true |
| `formalAcceptance` | true | true |

음성 대조 7종(모두 사전 기대 사유 검출):

| 케이스 | executionGate | accuracyVerdict | 검출 사유 |
|---|---:|---|---|
| 필수 목표 ID 누락(`ATOM-S1-issueRound`) | 0 | INCOMPLETE | `MISSING_REQUIRED_ASSERTION_IDS`, `EXECUTED_TARGET_COUNT_MISMATCH` |
| 중복 단언 ID | 0 | INCOMPLETE | `DUPLICATE_ASSERTION_IDS` |
| 미등록 ID(`UNREGISTERED-V819-01` — 시험용 표식) | 0 | INCOMPLETE | `UNKNOWN_ASSERTION_IDS` |
| 미실행(`baselineMatch:false`, `BASELINE_SHA_MISMATCH`) | 3 | INCOMPLETE | `NOT_EXECUTED`, `BASELINE_SHA_MISMATCH` |
| 필수 그룹 `G-ATOMIC` 누락 | 0 | INCOMPLETE | `MISSING_REQUIRED_GROUPS` |
| 목표 단언 1개 FAIL | 1 | BLOCK | `TARGET_FAILED` |
| `collectionOnly:true` | 0 | INCOMPLETE | `COLLECTION_ONLY` |

---

## 4. 골든 63건 v226→v227 — 전체 스냅샷 차이 · 8분류

| 항목 | 값 |
|---|---:|
| 문서 | 63 |
| 변경 문서 | **1** (`20260513000874` 하이퍼코퍼레이션) |
| 전체 변경 항목 | **38** (`removed 29 · modified 9 · added 0`) |
| 최상위 키별 | `recipientDetails` 34 · `subscribers` 4 |
| 서로 다른 경로(JSON 키) | 38 |
| 변경 상위 경로 | `recipientDetails[0..6].investmentAmount` modified 7 · `recipientDetails[7..9]`(및 하위 필드) removed 25 · `recipientDetails`(배열 길이) modified 1 · `subscribers[3..5]` removed 3 · `subscribers`(길이) modified 1 · `recipientDetails[*].shares` removed 2 |
| 계약 | 최상위 키 집합·순서·타입 통과, 중첩 키 집합 변경 1문서(`20260513000874`), 순서 위반 0, 배열 길이 변경 1문서, 원소 kind 위반 0, hole 0(v226·v227) |
| 동결 비교기 재현 | 동결 1문서/38 ↔ 재실행 1/38 **일치** |

**8분류기(교정 키트 고정 레지스트리) 결과** — 주분류 분할 합 38 일치:

| # | 분류 | count | primaryCount |
|---:|---|---:|---:|
| 1 | `container_change` | 5 | 0 |
| 2 | `substantive_leaf_change` | 7 | 0 |
| 3 | `expected_correction` | 0 | 0 |
| 4 | `unexpected_value_change` | 0 | 0 |
| 5 | `normal_value_loss` | 0 | 0 |
| 6 | `pending_policy` | 38 | **38** (`PENDING-V227A-TABLE-ROLE-RECIPIENT-SUBSCRIBER`) |
| 7 | `same_cause_repeat` | 0 | 0 |
| 8 | `downstream_impact`(교차) | 38 | 0 (`DOWNSTREAM-RECIPIENT-ALLOCATION-TO-API`) |

- `sameCauseGroups`: `V227A-TABLE-ROLE-BOUNDARY` 1문서 38건. `String(path)` 순진한 키 충돌 0, JSON 경로키 38개.
- 주의: 이 분류표는 키트 분류기의 **고정 레지스트리** 출력이며 정확성 PASS/FAIL 판정이 아니다. v226→v227 38변경은 전부 `pending_policy`(V227-A 표 역할 경계 관련 미결 정책)로 분류됐고, 교차 분류 `downstream_impact` 38건이 붙는다. `expected_correction` 이 0인 것은 이 키트 레지스트리의 기대 교정 규칙이 v226→v227 변경을 별도 규칙으로 등록하지 않았기 때문이다(보고서 §1의 “의도 경로” 평가와 별개로, 분류기 출력 그대로 기록).

---

## 5. 변이 19개 v227 매핑·재실행 (`03-mutation19-v227.json`)

| 집계 | 값 |
|---|---:|
| 대상 변이 | 19 (`M1`~`M10`, `M9C`, `M11`~`M18`) |
| applicable (v225 find 문자열이 v227 소스에 정확히 1회) | **17** |
| relocated (같은 목표 결함을 v227 지점에 재배치) | **2** (`M11`, `M15`) |
| obsolete / unmapped / buildFailed / error | 0 / 0 / 0 / 0 |
| baseline 19개 픽스처 (무변이 v227) | **19/19 PASS** |
| 변이 후 목표 실패(killed) | **19/19** |
| survived | 0 |
| 변이별 원복 SHA256 일치 (`restoreOk`) | 19/19 true |
| 원복 후 재빌드 지문 = 동결 v227 | 일치 (`aadce063…`, 735,201B) |

**relocated 2건 근거**

| ID | 파일:행 (v227) | 매핑 | 근거·관측 |
|---|---|---|---|
| **M15** | `parse/structured-align.ts:459` (`coverUnitSupported`) | 기존 relocated 유지 | v226에서 `priceScope` 시그니처 변경으로 이식한 `coverUnitSupported` 반환식 변이가 v227에서도 1회 일치. 무변이 baseline PASS(`issuePrice null·newShares null`) → 변이 후 `issuePrice 100,000·newShares 1,000,000` → FAIL(killed) |
| **M11** | `parse/structured-readers.ts:1210` (`numericCellValueForShares`) | **신규 relocated** | V227-B에서 대상자 금액 판독을 `parseAmountCell` 로, 주식수 판독을 `numericCellValueForShares` 로 분리하면서 v225 원문 find 의 정규식(한글 괄호 그룹 내부 `\s*` 유무)이 1글자 달라져 그대로는 0회 일치. 같은 목표 결함(숫자 괄호 각주 `(1)` 미제거 → 토큰 2개 → 값 유실)이 살아 있는 같은 역할의 코드 줄에 동일하게 이식. 무변이 baseline `shares 1,000,000` PASS → 변이 후 `shares null` FAIL(killed) |

- `M9C`는 M9와 같은 변이 지점(`structured-context.ts:200`)을 **다른 입력(괄호 회차 `(제316-1회차)`)으로 검출**하는 별도 재구성 입력이며 v227에서도 applicable·killed(`conversionPrice 10,000·newShares 1,000,000·issuePrice 10,000`). M9·M9C 양쪽 모두 killed.
- 변이별 원문 파일 SHA256·변이 지점 해시·변이 dist SHA256·전후 관측 요약은 `03-mutation19-v227.json` 의 `mutations[]` 에 있다.

---

## 6. 미확인·한계

1. 사전 고정 84단언은 검수용 합성 6픽스처에 대한 기대이며 정식 T3 `assertion-map`(미동결)이나 업무 정확성 최종 합격 판정이 아니다.
2. 8분류는 키트 분류기의 레지스트리 결과이고 정확성 판정이 아니다(§4 주의).
3. 키트 `loadFrozenParser` 는 동결 v225 전용 상수라 v226·v227 교차 실행에는 쓰이지 않았고, 역할별 고정 지문을 대조하는 핀 로더로 같은 지문 검증을 수행했다(지문 검증 제거 아님).
4. 변이 killed 는 v2.2.5 합성 픽스처의 기존 단언 범위에서의 검출력 증거이며 미등록 결함·실공시 정확성의 증명이 아니다.
5. 컴파일러·빌드는 격리 임시 트리에서만 수행했고(무변이 재빌드 지문 일치), 제품 저장소는 수정하지 않았다.

## 7. 변경·삭제 확인

- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경(git rev-parse).
- v227 T3 키트·v227 impl·v226 impl `sha256sum -c` 전건 OK(실행 전후).
- 임시 `/workspace/.tmp/d03_v821_cde/` 는 제출·검증 후 삭제. 이 폴더 `SHA256SUMS.txt` 는 비순환(자기 자신 제외)·`sha256sum -c` 검증.
