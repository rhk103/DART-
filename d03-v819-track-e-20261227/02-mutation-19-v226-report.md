# 02 — 기존 변이 19개 v2.2.6 호환성 매핑·재실행 보고서

- 작성: 2026-12-27 KST · 트랙 E (`🧪 D-03 v8.19 변이 19개·T3 비교기 검증`)
- 승인: `#172450` (2026-12-27 14:10 KST), 외부 기술감사 v8.19 §13·§14 E
- 성격: **격리 검수 복사본 한정 변이 매핑·재실행**. 동결 v226 산출물·v225 산출물·T3 키트·`/workspace/dart` 무수정.
- 실행 스크립트: `scripts/v819_mutation19_v226_runner.mjs`
- 결과 JSON: `03-mutation-19-results.json` (19건 전체 상세·지문·복구 증거)
- 격리 복사본: `/workspace/.tmp/v819_track_e/` (실행 후 종료 시 삭제, 원복 확인 후)

---

## 1. 핵심 결과

| 집계 | 값 |
|---|---:|
| 대상 변이 | 19 (`M1`~`M10`, `M9C`, `M11`~`M18` — v2.2.5 영구 변이 18종 + M9C 별도 입력 원본) |
| 매핑 `applicable` (v225 find 문자열이 v226에 정확히 1회 존재, 원문 그대로 적용) | **18** |
| 매핑 `relocated` (v226 구조 변경으로 원문 부재, 같은 목표 결함을 v226 지점에 재배치) | **1** (`M15`) |
| 매핑 `obsolete` (v226에서 결함 구조 자체가 소멸) | 0 |
| 매핑 `blocked` / `unmapped` | 0 / 0 |
| 무변이 기준선: 19개 v225 픽스처 기존 단언 PASS | **19/19 PASS** (v226에서도 전부 PASS) |
| 변이 후 목표 실패(kill) | **19/19 killed** |
| survive / baseline 실패 / 빌드 실패 / 오류 | 0 / 0 / 0 / 0 |
| 원복 후 파일 SHA256 일치 (`restoreOk`) | 19/19 true |
| 원복 후 재빌드 지문 = 동결 v226 | **일치** (`249bc732…`, 703,481B) |

---

## 2. 실행 방법과 경계

1. **동결 v226 소스 확인**: `/workspace/downloads/d03-v226-impl-20261227/patched/src`의 변경 19파일(수정 13·추가 6) SHA256이 `changed-files.txt` 기재값과 전부 일치함을 확인.
2. **격리 복사본 생성**: v226 빌드 트리(`/workspace/.tmp/d03_v226_impl/dart`, `dist` 제외)를 `/workspace/.tmp/v819_track_e/dart`로 복사(53MB, `node_modules` 심볼릭 링크는 `/workspace/dart/node_modules` 읽기 전용 참조). 복사본 `src` 19파일 해시가 동결 `patched/src`와 일치 확인.
3. **무변이 기준선 빌드**: `node ./build.mjs` → `dist/dart-bot/dart-client.mjs` SHA256 `249bc7328d75b91c71e9c6a818aa2301be2eda74160a80ec5d9b6b50757bfcb7`(703,481B) = 동결 `dist-v226.mjs`와 정확히 일치.
4. **변이 정의·픽스처**: 동결 v225 변이시험 `tests/v225-mutation/mutations-v225.mjs`(19항목)·`fixtures.mjs`(합성 픽스처)를 읽기 전용 import.
5. **변이별 절차**(복사본에서만, `try/finally` 원복):
   - 원문 `find` 일치 횟수 확인(정확히 1회) → 치환 → `node ./build.mjs` → 변이 dist 동적 import → 해당 변이의 v225 픽스처 `assert` 평가 → 관측 요약 기록 → 원문 파일 되돌림 → 원문 SHA256 일치 확인.
   - `baselineAssertPass=true`(무변이 v226에서 기존 단언 PASS)이고 `mutatedAssertPass=false`이면 `killed`(= 검출)로 판정.
6. **복구 지문**: 19건 종료 후 무변이 재빌드 → 동결 v226 SHA256·바이트 일치 확인. 이어서 복사본 소스 19파일 해시가 동결 값과 일치함을 재확인.
7. **종료**: 임시 복사본 `/workspace/.tmp/v819_track_e/` 및 임시 탐색 파일 삭제. 원본 키트·v226 구현 산출물·`/workspace/dart`는 무수정(실행 전후 `sha256sum -c` 8/8·45/45 OK).

---

## 3. 변이 19개 전수 매핑·실행 표

> `v226 위치`는 `/workspace/downloads/d03-v226-impl-20261227/patched/src/dart-bot/` 기준 파일:행(함수). `find 일치`는 v225 원문 find 문자열의 v226 소스 내 일치 횟수. 관측 변화는 변이 전(무변이 v226) → 변이 후.

| ID | 픽스처 | v225 파일 | v226 위치 (함수) | find 일치 | 매핑 | 실행 | 변이 후 관측 변화(목표 실패 증거) |
|---|---|---|---|---|---:|---|---|---|
| M1 | M1 | `parse/structured-fields/funding.ts` | `funding.ts:1141` (`resolveFundingAmounts`) | 1 | applicable | **killed** | fundingAmount 3,019,800,000,000 → 2,000,000,000 |
| M2 | M2 | `parse/structured-fields/funding.ts` | `funding.ts:409` (`readFundingCandidates`) | 1 | applicable | **killed** | fundingAmount null → 260,000,000,000 |
| M3 | M3 | `parse/structured-fields/funding.ts` | `funding.ts:1129` (`resolveFundingAmounts`) | 1 | applicable | **killed** | fundingAmount 1,500,000,000 → 2,264,850,000,000 · currency KRW→USD · exchangeRate null→1509.9 |
| M4 | M4 | `parse/structured-readers.ts` | `structured-readers.ts:2221` (`lastConsistentBondRowTerms`) | 1 | applicable | **killed** | newShares null → 2,000,000 |
| M5 | M5 | `parse/structured-align.ts` | `structured-align.ts:574` (`alignProspectusBondTerms`) | 1 | applicable | **killed** | conversionPrice null→5,000 · newShares null→4,000,000 |
| M6 | M6 | `parse/structured-readers.ts` | `structured-readers.ts:1365` (`extractTargetRecipients`) | 1 | applicable | **killed** | recipientDetails[0].investmentAmount 2,000,000,000 → null |
| M7 | M7 | `parse/structured-fields/funding.ts` | `funding.ts:1114` (`resolveFundingAmounts`) | 1 | applicable | **killed** | fundingAmount 4,000,000,000 → 8,000,000,000 |
| M8 | M8 | `parse/structured-align.ts` | `structured-align.ts:641` (`stripTermsOfNonConvertibleBonds`) | 1 | applicable | **killed** | newShares null → 2,000,000 |
| M9 | M9 | `parse/structured-context.ts` | `structured-context.ts:200` (`buildStructuredContext`) | 1 | applicable | **killed** | conversionPrice null→10,000 · newShares null→1,000,000 · issuePrice null→10,000 |
| M9C | M9C | `parse/structured-context.ts` | `structured-context.ts:200` (`buildStructuredContext`) | 1 | applicable | **killed** | conversionPrice null→10,000 · newShares null→1,000,000 · issuePrice null→10,000 (괄호 회차 입력, 재구성) |
| M10 | M10 | `parse/structured-align.ts` | `structured-align.ts:476` (`alignProspectusBondTerms`) | 1 | applicable | **killed** | currency KRW → USD |
| M11 | M11 | `parse/structured-readers.ts` | `structured-readers.ts:1104` (`extractTargetRecipients`) | 1 | applicable | **killed** | recipientDetails[0].investmentAmount 1,000,000,000 → null |
| M12 | M12 | `parse/structured-fields/funding.ts` | `funding.ts:923` (`resolveFundingAmounts`) | 1 | applicable | **killed** | fundingAmount 2,000,000,000 → 1,500,000,000 |
| M13 | M13 | `parse/structured-fields/funding.ts` | `funding.ts:1057` (`resolveFundingAmounts`) | 1 | applicable | **killed** | fundingAmount 1,500,000,000 → 2,000,000,000 |
| M14 | M14 | `parse/structured-fields/funding.ts` | `funding.ts:923` (`resolveFundingAmounts`) | 1 | applicable | **killed** | fundingAmount 1,500,000,000 → 2,000,000,000 |
| M15 | M15 | `parse/structured-align.ts` | `structured-align.ts:459` (`alignProspectusBondTerms`) | 0 → 재배치 1 | **relocated** | **killed** | newShares null→1,000,000 · issuePrice null→100,000 |
| M16 | M16 | `parse/structured-align.ts` | `structured-align.ts:563` (`alignProspectusBondTerms`) | 1 | applicable | **killed** | conversionPrice null→5,000 · newShares null→4,000,000 |
| M17 | M17 | `parse/structured-readers.ts` | `structured-readers.ts:1414` (`extractTargetRecipients`) | 1 | applicable | **killed** | recipientDetails[0].investmentAmount null→1,000,000,000 · investmentRatio null→100 |
| M18 | M18 | `parse/structured-fields/funding.ts` | `funding.ts:1106` (`resolveFundingAmounts`) | 1 | applicable | **killed** | fundingAmount 2,000,000,000 → 1,000,000,000 |

- `applicable` 18건 모두 v226 소스에서 원문 `find`가 정확히 1회 일치해 v225 변이 정의를 글자 그대로 적용했다.
- 모든 변이에서 무변이 v226 기준선 단언은 PASS였고, 변이 후 단언이 FAIL로 뒤집혀 **2단계 증거(baseline PASS → 변이 FAIL)** 가 성립했다.

---

## 4. v226 구조 변경과 매핑 판단 근거

v225→v226에서 변이 대상 4파일에 있었던 구조 변경과 매핑 판단:

| 파일 | v226 주요 변경 | 변이 영향 |
|---|---|---|
| `parse/structured-fields/funding.ts` | U-R2a: 대상자 배정 판정을 단일기 `resolveTargetAllocation`으로 통합(표 전체 삭제 폐지·행별 판정). U-R3a: `fundingDecision`을 `FieldDecision` 계약으로 통일. U-R1d: `priceScope` 사용. 임계값 상수화(`threshold-contracts`) | M1·M3·M7·M12·M13·M14·M18 변이 지점은 그대로이고 변이 후 관측이 목표대로 뒤집혀 **live** 확인. M2(`readFundingCandidates`)도 변이 지점 그대로 |
| `parse/structured-readers.ts` | U-R2a: `rowTableIds`·`tableMeta` 추가, 표 선택 거부(`recipientTableMismatch`)를 리더에서 제거하고 판정기로 이관(`rejected:false`). 임계값 상수화 | M4·M6·M11·M17 변이 지점 그대로. M6·M11·M17은 단일 판정기 도입 후에도 kill — v226의 judge가 이 변이 결과를 제거하지 않는다 |
| `parse/structured-align.ts` | U-R1d: `collectPriceEvidence`/`supportsCoverUnitPrice`/`supportsIssuePrice`에 `priceScope` 도입. U-R3a: `blocksRefinement` 조기 반환을 `alignProspectusBondTerms` 첫머리로 이동. 임계값 상수화 | M5·M8·M10·M16 변이 지점 그대로(live). **M15만 시그니처 변경으로 원문 find 부재 → relocated**(아래 4.1) |
| `parse/structured-context.ts` | U-R1b: 본문 사채 명칭 후보 전수 수집(`bodyBondNameCandidates`)·문맥 거리 판정·`bodyBondSelection` 도입. U-R1d: `scopeIdentity` 산출 | `consistentKeys.length === 1` 반환 지점(M9·M9C)은 그대로. 두 변이 모두 kill |

### 4.1 M15 재배치(relocated) 상세

- v225 변이 지점: `alignProspectusBondTerms` 안
  `supportsCoverUnitPrice(unit, "current-event", "current-security", priceEvidence, documentText)` 뒤에 `|| documentText.replace(/[^0-9]/g, "").includes(String(unit))`를 붙여 **문서 부분 문자열 숫자 일치로 표지 단가 채택**(목표 결함 REV224-M03).
- v226에서는 `priceScope` 도입으로 호출이 `supportsCoverUnitPrice(unit, priceScope, priceEvidence, documentText)`로 바뀌어 v225 원문 `find`가 0회 일치한다(고정 문자열 무조건 치환 금지 원칙에 따라 자동 치환하지 않음).
- 같은 목표 결함을 v226의 `coverUnitSupported` 반환식에 동일하게 이식한 재배치 변이를 정의했다:
  ```ts
  const coverUnitSupported = (unit: number): boolean =>
    supportsCoverUnitPrice(unit, priceScope, priceEvidence, documentText) || documentText.replace(/[^0-9]/g, "").includes(String(unit));
  ```
- 실행 결과: 무변이 v226에서 M15 픽스처 단언 PASS(issuePrice null·newShares null) → 변이 후 `issuePrice 100,000`·`newShares 1,000,000` → 단언 FAIL = **killed**. 목표 결함이 v226에서도 `coverUnitSupported` 경로에 살아 있음을 확인.

### 4.2 재구성 입력 구분(M9C)

- `M9C`는 M9와 **같은 변이 지점**을 괄호 회차 표기(`(제316-1회차)`) 입력으로 검출하는 별도 픽스처다. v2.2.4 독립 재검수 출력 서명 정합을 위해 재구성된 입력이며, 원본 공시 재현이 아닌 **재구성 입력**이다(동결 v225 픽스처 주석의 표기 그대로 유지). v226에서도 baseline PASS → 변이 FAIL(killed).

---

## 5. 복구·지문·원본 무수정 확인

| 확인 | 결과 |
|---|---|
| 변이별 원문 파일 SHA256 복원 일치 | 19/19 `restoreOk=true` |
| 변이 종료 후 무변이 재빌드 `dist/dart-bot/dart-client.mjs` SHA256·바이트 | `249bc7328d75b91c71e9c6a818aa2301be2eda74160a80ec5d9b6b50757bfcb7` · 703,481B — 동결 `dist-v226.mjs`와 일치 |
| 복사본 소스 19파일 해시 = 동결 `patched/src` | 일치 |
| 원본 T3 키트 `sha256sum -c SHA256SUMS.txt` | 8/8 OK (무수정) |
| 원본 v226 구현 산출물 `sha256sum -c SHA256SUMS.txt` | 45/45 OK (무수정) |
| `/workspace/dart` | 쓰기 없음 (무수정) |
| 임시 복사본 `/workspace/.tmp/v819_track_e/` | 종료 시 삭제 |

---

## 6. 경계·유의

- `killed` 판정은 **동결 v225 변이시험의 기존 합성 픽스처·기존 단언이 변이로 실패했는지**까지의 증거다. T3 정식 기대값(미동결)이나 업무 정확성 최종 판정이 아니다.
- v225 픽스처 기대값은 기존 동결 그대로이며, v226에 맞춰 변경하지 않았다(변경 19개 픽스처 모두 v226 무변이에서도 PASS임을 먼저 확인).
- `M15`는 원문 문자열 적용이 아니라 relocated, `M9C`는 재구성 입력이다 — 원본 재현과 구분해 기록했다.
- 변이별 변이 지점 SHA256·변이 dist SHA256·변이 전후 관측 전체는 `03-mutation-19-results.json`의 `mutations[]`에 있다.
- Codex 신규 호출·GitHub 쓰기·운영 접근 없음.
