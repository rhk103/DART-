# 02 — A+C 통합 충돌·계약 차이 해소 내역

- **기준**: `/workspace/dart` HEAD `2d06f523` (무수정)
- **방식**: 격리 사본에 Track A 패치 적용 → 작업 커밋(`a7279a6`, 사본 전용) → Track C 패치 `git apply --3way`
- **결과**: 23파일 중 **22파일 자동 병합**(또는 C 단독 추가), **1파일 충돌**(`disclosure-eligibility.ts` — 두 트랙이 같은 경로에 새 파일을 각자 만듦)
- **최종 패치**: `01-INTEGRATED-PATCH.diff` — 23파일 **+3,362 / −224**, sha256 `ee69e5704235acc21a9e0ab75cc202fdc2dc4a62acb770d1c740be30a2e2bf9`
  - 클린 HEAD worktree(`git worktree add --detach 2d06f523`)에서 **`git apply --check` 통과**

## 1. 파일별 병합 상태 (`git apply --numstat`)

| 파일 | 추가 | 삭제 | 출처·처리 |
|---|---:|---:|---|
| `artifacts/api-server/src/dart-bot/disclosure-eligibility.ts` | 758 | 0 | **A+C 통합 재작성**(신규) — §2 |
| `artifacts/api-server/src/dart-bot/idempotency.ts` | 192 | 0 | Track C 신규(`logical_key` 정본) — 그대로 |
| `artifacts/api-server/src/dart-bot/service.ts` | 933 | 146 | A·C 변경 영역이 서로 달라 **자동 병합** + 상단 import 중복 1건 병합(§3-7) |
| `artifacts/api-server/src/dart-bot/telegram.ts` | 165 | 14 | Track C |
| `artifacts/api-server/src/dart-bot/disclosure-dispatch.ts` | 42 | 2 | Track C |
| `artifacts/api-server/src/dart-bot/cli-collector.ts` | 42 | 13 | Track C |
| `artifacts/api-server/src/dart-bot/dispatch-state.ts` | 25 | 0 | Track C |
| `artifacts/api-server/src/dart-bot/telegram-retry.ts` | 3 | 1 | Track C |
| `artifacts/api-server/src/dart-bot/capital-ledger-store.ts` | 98 | 19 | Track A |
| `artifacts/api-server/src/dart-bot/capital-ledger-apply.ts` | 23 | 5 | Track A |
| `artifacts/api-server/src/dart-bot/capital-ledger-extract.ts` | 21 | 1 | Track A |
| `artifacts/api-server/src/routes/public.ts` | 38 | 10 | Track A |
| `artifacts/api-server/src/routes/admin/reports.ts` | 13 | 6 | A(원장 `ledgerBondsHeld`) + C(정리 대상 `sending` 제외) 서로 다른 영역 → **자동 병합** |
| `artifacts/api-server/build.mjs` | 5 | 0 | A·C 모두 엔트리 추가 → `disclosure-eligibility.ts` **중복 엔트리 1회로 정리** + `idempotency.ts` 유지 |
| `artifacts/dart-admin/src/lib/inspector-model.ts` | 20 | 7 | Track A |
| `artifacts/dart-admin/src/pages/public/portal.tsx` | 1 | 0 | Track A |
| `artifacts/dart-admin/src/pages/reports/inspector.tsx` | 1 | 0 | Track A |
| `artifacts/api-server/test/disclosure-eligibility.test.mjs` | 221 | 0 | Track A 신규(15 tests) — **무수정** |
| `artifacts/api-server/test/track-a-eligibility-api.test.mjs` | 162 | 0 | Track A 신규(2 tests) — **무수정** |
| `artifacts/api-server/test/track-c-idempotency.test.mjs` | 527 | 0 | Track C 신규(7 tests) — **1줄 적응**(§3-6) |
| `artifacts/dart-admin/test/track-a-ledger-hold-fallback.test.ts` | 56 | 0 | Track A 신규(3 tests) |
| `lib/db/src/schema/dart-bot.ts` | 13 | 0 | Track C |
| `tests/gate-files.txt` | 3 | 0 | Track A 2줄 + Track C 신규 테스트 1줄 **추가만**(삭제 0 — test-protection 규칙 준수) |

## 2. `disclosure-eligibility.ts` — 두 구현·계약 차이와 단일화

### 2.1 두 초안의 차이

| 항목 | Track A 초안 | Track C 초안 | 통합 정본 |
|---|---|---|---|
| 반환 모양 | `{eligible, reasonCodes, statusBucket}` | 동일(키 셋) | 동일 |
| `statusBucket` 값 | `ELIGIBLE` / `HOLD_PENDING_REVIEW` · `HOLD_UNVERIFIED` · `HOLD_ANOMALY_DATE` · `HOLD_EXTREME_VALUE` · `HOLD_DUPLICATE_GROUP` | `eligible` / `hold_not_eligible` | **대문자 버킷(A)** |
| 차단 표지 코드 | (없음) | `reasonCodes[0] = HOLD_NOT_ELIGIBLE` | **항상 `HOLD_NOT_ELIGIBLE` 첫 코드** |
| 사유 코드 | `PENDING_REVIEW` · `FUTURE_DATE_ANOMALY` · `UNSAFE_INTEGER` · `EXTREME_SHARES/AMOUNT` · `DUPLICATE_GROUP_NON_REPRESENTATIVE` … | `PENDING_REVIEW` · `FUTURE_EVENT_DATE` · `AMOUNT_SAFE_INTEGER_OVERFLOW` · `C01_SHARE_CANCELLATION_OVERPARSE` · `DUPLICATE_EVENT` · `STATUS_BUCKET_NOT_ELIGIBLE` | **두 이름을 함께 방출**(같은 규칙은 별칭) — 아래 표 |
| 입력 | 값 행 `EligibilityRow`(검증상태·날짜·수치·중복 대표) + `options {today, futureToleranceDays}` | 저장 공시 행 `DisclosureEligibilityRow`(`extracted` 포함) + `context {today, duplicateLogicalKeys}` | `EligibilityInput = EligibilityRow \| DisclosureEligibilityRow`, `options` 에 `duplicateLogicalKeys` 추가. `extracted` 속성 유무로 분기(단일 진입점) |
| 규칙 | 검증 상태 fail-closed, 날짜 오늘+1일 초과/1900 이전/비실재, BigInt 정밀 극단값(1억주·10억주·10조·2^53), 중복 그룹 대표 | 보류 표시(행 상태·extracted 전역), 미래 사건일, 안전정수 초과, C-01 과대 소각, 중복 logical_key | **전부 하나의 `evaluateDisclosureEligibility`** |

### 2.2 사유 코드 단일 표 (한 규칙 → 방출 코드)

| 규칙 | 버킷 | 방출 코드 |
|---|---|---|
| `verification_status='pending_review'`(값 행) / `extracted` 보류 표시 / 행 상태 `pending_review` | `HOLD_PENDING_REVIEW` | `PENDING_REVIEW` (+ 행 상태인 경우 `STATUS_BUCKET_NOT_ELIGIBLE`) |
| 검증 상태 없음·허용값 밖 (값 행) | `HOLD_UNVERIFIED` | `UNVERIFIED_STATUS` / `UNVERIFIED_FLAG` |
| 사건·발행일 오늘+허용치(1일) 초과 | `HOLD_ANOMALY_DATE` | `FUTURE_DATE_ANOMALY` + `FUTURE_EVENT_DATE` |
| 1900-01-01 이전·비실재 날짜 | `HOLD_ANOMALY_DATE` | `PAST_DATE_ANOMALY` / `INVALID_DATE` |
| JS 안전정수(2^53−1) 초과 | `HOLD_EXTREME_VALUE` | `UNSAFE_INTEGER` + `AMOUNT_SAFE_INTEGER_OVERFLOW` |
| 극단 주식수(1억주+ / 전환가능주식수 10억주+) | `HOLD_EXTREME_VALUE` | `EXTREME_SHARES` |
| 극단 금액(10조 원+) | `HOLD_EXTREME_VALUE` | `EXTREME_AMOUNT` |
| 수치 파싱 실패·`numericOverflow` | `HOLD_EXTREME_VALUE` | `VALUE_PARSE_FAILED` / `NUMERIC_OVERFLOW_FLAG` |
| C-01 소각 주식수 > 소각 전 발행주식총수 | `HOLD_EXTREME_VALUE` | `C01_SHARE_CANCELLATION_OVERPARSE` |
| 중복 그룹 비대표 행(C-07) | `HOLD_DUPLICATE_GROUP` | `DUPLICATE_GROUP_NON_REPRESENTATIVE` |
| 같은 `logical_key` 발송·발송 중 문맥(명시 식별자 있는 행만 호출부가 전달) | `HOLD_DUPLICATE_GROUP` | `DUPLICATE_EVENT` |

- `eligible !== true` 이면 `reasonCodes = ["HOLD_NOT_ELIGIBLE", ...버킷 우선순위 순 사유]` (중복 제거).
- `eligible === true` 이면 `{ eligible: true, reasonCodes: [], statusBucket: "ELIGIBLE" }` (Track A 계약 테스트의 `deepEqual` 그대로 성립).

## 3. 그 밖의 정리

1. **`logical_key` 정본 일원화**: 정본은 `idempotency.ts` 의 `computeLogicalKey(parts)` — `sha256(JSON["d03-v856-logical-key-v1", corp, eventFamily, YYYYMMDD, signature||"disclosure"])`.
   - `disclosure-eligibility.ts` 의 `computeLogicalKey(input)` 은 Track A 입력명 `rceptDtOrEventDate`·`canonicalTrancheSignature`(별칭 `rceptDate`·`trancheSignature` 도 수용)을 그대로 받아 정본으로 **위임**한다. 자체 해시 구현 제거.
   - `trancheLogicalKey`·`duplicateGroupKeyOfTranche`(Track A 계약 helper)는 유지하되 키 생성은 위임 경로를 탄다.
   - 계약 등가 실측: 탐침 `unifiedContractKeyMatch=true`(A 입력명 해시 == C 입력명 해시), 감사 샘플 `trackAInputEqualsTrackCInput=true`.
2. **`canonicalTrancheSignature` 이름 겹침**: `disclosure-eligibility.ts` 의 회차 서명 helper(`CB:13`/`CB:13#2`)와 `idempotency.ts` 의 일반 서명기(`key=value|…`)는 서로 다른 모듈의 별개 export 로 남겼고, 어느 파일도 두 이름을 함께 import 하지 않는다(충돌 0).
3. **`build.mjs`**: Track A·Track C 가 각각 같은 `disclosure-eligibility.ts` 엔트리를 추가해 중복 → 1회로 정리(주석에 통합 표기), `idempotency.ts` 엔트리는 유지.
4. **`service.ts`**: A/C hunk 가 서로 다른 줄 범위라 자동 병합됨. C 가 아래쪽(1057행)에 따로 추가한 `import { applyTrancheEligibility }` 를 상단 `./disclosure-eligibility` import 블록으로 병합(동작 변화 없음).
5. **`routes/admin/reports.ts`**: A 의 `loadLedgerBondTranchesWithState`+`ledgerBondsHeld` 와 C 의 purge `sending` 제외가 다른 영역 — 둘 다 보존됨을 확인.
6. **Track C 신규 테스트 1줄 적응**: `track-c-idempotency.test.mjs` 의 마지막 계약 확인에서 `statusBucket === "eligible"` → `"ELIGIBLE"`(통합 계약의 대문자 버킷). 그 외 Track A(15+2+3 tests)·Track C(7 tests) 단언은 **무수정**으로 전부 통과한다.
   - Track A 테스트는 `includes()` 로 사유를 확인하므로 `HOLD_NOT_ELIGIBLE` 첫 코드 추가에 영향 없음.
   - 공개 라우트의 `HELD_AMOUNT_REASONS`·`heldExtreme = !eligible` 은 그대로 성립.
7. **`tests/gate-files.txt`**: Track A 2줄(`disclosure-eligibility.test.mjs`, `track-a-eligibility-api.test.mjs`)에 Track C 신규(`track-c-idempotency.test.mjs`) 1줄을 추가(append only — `check-test-protection.mjs` 위반 없음: 신규 파일은 status A, gate 삭제 0).
8. **통합으로 강화된 발송 게이트**: 저장 공시 행 판정이 Track A 극단값 임계(`newShares≥1억주`, `fundingAmount≥10조`)를 함께 보므로, 발송 직전 게이트는 Track C 단독 대비 `EXTREME_SHARES`(실데이터 전수 평가 125행)·`C01`(9행)도 차단한다(소급 격리 없음, 신규 수집·처리 행부터 적용). 탐침 시나리오 ③에 `EXTREME_SHARES` 사례를 추가해 확인했다.

## 4. 통합 후보의 변경 요약(참고)

- **신규 4파일**: `disclosure-eligibility.ts`(통합 758줄) · `idempotency.ts`(192줄) · 테스트 3파일.
- **수정 19파일**: Track A 11(소비 게이트·원장·공개 API·dart-admin·gate) + Track C 11(발송 멱등성·상태기계·텔레그램·CLI·schedule schema·admin purge) 중 겹침 3(`build.mjs`, `service.ts`, `reports.ts`)은 위와 같이 병합.
- 타입·빌드 성공: `tsc --build` rc 0 · api-server `tsc --noEmit` rc 0 · dart-admin `tsc --noEmit` rc 0 · api build rc 0 · dart-admin build rc 0.
