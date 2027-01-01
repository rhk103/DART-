# TD-20 — R17-G + Track D DELTA2 교집합 6파일 의미 결합 매트릭스

- 기준선(base): 제품 HEAD `2d06f5234018261301610ca72474a69fda299223` (tree `95eee996c889d0c798efe51148efaf2d13bf49b8`, `/workspace/dart` 무수정)
- R17-G 측: `R17-G` 누적 패치 113파일 적용 트리 `d98fa61f623b9381c7f5689dc76ec7eb84b0a403` (격리 스테이지 커밋 `38eae48b6921f5adffcd32f0fea9b63962aa2e0a`; R17-G 원 격리 커밋 `d563cd8ae6e8af06040020ccff9ed9da396bb09e`, Option A `912b5c9d…`)
- Track D 측: `Track D DELTA2` 누적 32파일 트리 `afe2404dbdfe5342511da0fe4233c513cb15ff82` (DELTA2 로컬 후보 커밋 `514c646c93047d2cf87d01ac4000b69d5131e69d`, 게시 DELTA1 `96a37645…`)
- 결합 후보: 격리 커밋 `d71a30e6e7e05a05c6d43bd59b505bea0c4f2f4e` · tree `8654dcd2ade646de3bda4ac76db704edacbc6213` (추적 1,514파일)
- 결합 방식: 격리 사본(제품 HEAD 복사)에서 ① R17-G 누적 패치 113파일 그대로 적용(R17-G 측 의미·앵커 보존) → ② Track D DELTA2 누적 패치 32파일을 `git apply --3way --index`로 3자 결합(base=HEAD, ours=R17-G, theirs=Track D). 교집합 6파일 중 4파일은 기계적 3-way 무충돌(의미 검증은 타입검사·회귀·골든으로 확인), 2파일(`routes/admin/reports.ts`, `routes/public.ts`)은 충돌을 수동 의미 병합했다. 어느 파일도 한쪽 버전으로 일괄 선택하지 않았다.

## 1. 교집합 6파일 해시 (SHA-256 실바이트)

| 파일 | base(2d06f523) | R17-G(tree d98fa61f) | Track D(tree afe2404d) | 결합(combined 8654dcd2) |
|---|---|---|---|---|
| `artifacts/api-server/build.mjs` | `b01036a295459cd25847d81f3b78239246df64c321379fb78042a1ccd5e8df24` | `6298619778ff14355278bd3f516398bd76cc4d76126da9dc7e93fa5ae1361864` | `08a7536f924409fdb2a7d5c678ec6e08813f8910c90aa397c8f6752c74f4e713` | `a6adc231404fc3b61ba6840c25558a061cc31f0cd845d03c2f2ecd73da789ea1` |
| `artifacts/api-server/src/dart-bot/service.ts` | `e48b64d32000254bcecb438d4a63fbad45113847ed45d3bb66fecdff2d45803d` | `a673ea667e368027ecd8131a3199995ed91fda68147538ea7e4109df24ea7fbe` | `1789e139ea90ba74de31a1b48d49728d71672919055a2e5551918852048cff41` | `d46bbe6a8312b2657845696169db40d4a922717476befe32a2aab941b0393410` |
| `artifacts/api-server/src/routes/admin/reports.ts` | `92f26e3677374837b4b67a6569501c3060b160db80e27249705aef2317e2a195` | `3eba29b303d23d964bade48cbc6e28614b5ce3edf9be7881f651319abb5f9028` | `0430a4442f2741cfc8c281fa56fcdb599d1a67225c50be09ac553f2dacfcc30a` | `e0777d47999754a295a0829e7761f4b757113a0eb565736e7c6c839f5cf94d0b` |
| `artifacts/api-server/src/routes/public.ts` | `1d97d199f287465cfda01c2b23331f1b6580145e0bf7f3b3fcc55ae5d2dbf9c7` | `68888ddf7a2bbfe733328876e04bc595926a5afd61091a9a133a0398df734d74` | `c3f2c992eb9541dbc5895683bab6870d5ae20b0d5e1a0204c89161f8525d5466` | `a90d9f7aabc66a5deb293f4c3ded48982693dca597a5e4b3205c5b8b1b06e5ba` |
| `artifacts/dart-admin/src/components/disclosure-inspector.tsx` | `5457dfc9bc1e6ce428ef98bff1de404a98ce28647b59bbd779c2529ca2261d27` | `c6aa0cb6e3ce8decda52dd59778d3fabfe031daa7cf8a0350a9333b9e5f57d42` | `198763fc49b1c17a5f3763ec5bc5d49cad39f52cc8948086039b0f5acb859a12` | `6430e0d0002259e6131944da0e6a458dfb72f06861e58f27ef77483a20ad3cde` |
| `artifacts/dart-admin/src/lib/inspector-model.ts` | `eb4620b24766d42d3d0155aa34f312a02a022dd3c7d28ad5f2e10d90d023f60e` | `8ac5533a86b6ca52312a5dbc72527e04b9c61bebedfc4b91d91e606624843258` | `3fdd55e9d21f176849114f1364f68382cdc4ede539f6c3c1930f0c280265c0df` | `36092b4a0618783865f4dbd47d7a139eec6ee2eb68b92dc01d8cb7806fb3f4d1` |

## 2. 파일별 결합 내용과 보존 계약

### 1) `artifacts/api-server/build.mjs` — 무충돌 3-way (양측 entryPoint 병합)
- R17-G: 파서·정정이력 스냅샷 등 `src/dart-bot/parse/*`·`src/lib/correction-history-snapshot.ts` 빌드 엔트리 추가.
- Track D: `src/dart-bot/idempotency.ts`·`src/dart-bot/disclosure-eligibility.ts` 엔트리 추가.
- 결합: 두 추가분 모두 존재(중복 없음). 최종 `node ./build.mjs` rc 0, dist 198파일(아래 지문).

### 2) `artifacts/api-server/src/dart-bot/service.ts` — 무충돌 3-way (Track D 변경이 R17-G 위에 전부 적용)
- R17-G 측 금융 추출·정정·발송 안전 변경 보존 위에 Track D의 원장 로더(`loadLedgerBondTranchesWithState` 완전성 상태), 발송 멱등·세대(`logicalKey`/`dispatchGeneration`), 무발송 정책, 누락 청크 차단, 자동 원장 연결 변경이 중첩 충돌 없이 적용됨(R17-G 대비 `+1099 / −154`).
- 확인: `tsc --noEmit` 0, R17-G 지정 회귀 27파일 417/417, Track D API 표적 28파일 233/233, golden63 changedDocs 0.

### 3) `artifacts/api-server/src/routes/admin/reports.ts` — 수동 충돌 해소(2곳 import)
- R17-G: `../../lib/correction-history-snapshot`(정정 이력 봉투·복원) import 추가.
- Track D: `../../dart-bot/capital-ledger-store`의 `deriveLedgerBalanceCompleteness` import 추가, `loadLedgerBondTranchesWithState`로 교체, 관리자 상세에 `ledgerBalanceStatus`·`ledgerBalanceConfirmed`·`ledgerBondsHeldCount`·`ledgerBondsUnknownBalanceCount` 추가, purge 중 `sending` 행 스킵.
- 결합: 충돌한 import 블록은 **양쪽 모두 유지**. 나머지 hunk(정정 이력 복원·표시 기준선·금융 모순 확인 + 원장 완전성 응답)는 자동 병합됨. `tsc` 0, admin 369/369, `disclosure-eligibility`·`track-a-eligibility-api` 등 API 표적 통과.

### 4) `artifacts/api-server/src/routes/public.ts` — 수동 충돌 해소(핵심 정화 함수 1블록)
- R17-G: `INTERNAL_EXTRACTED_KEYS` 확장(`amountCandidates`·`extractedDocumentId`·`extractedEventId`·`extractedTemporalRole`·`recipientProjectionMarker`) + `INTERNAL_RECIPIENT_ROW_KEYS`·`toPublicRecipientRow` + `recipientDetails` 행 투영(EXT-RC1-07: `amountStatus` HELD|CONFLICT, `investmentAmount` null 강제).
- Track D: 보류 판정(`evaluateDisclosureEligibility`)에 따른 깊이 정화 `toPublicExtracted(extracted, {heldShares, heldAmount})`(EXT-D-A02), `sanitizePublicSummary`, 원장 완전성 5필드 응답.
- 결합: R17-G의 확장 내부키 목록·행 투영 함수를 보존하고, Track D의 `hold` 인자 깊이 정화기를 채택하되 정화 결과의 `recipientDetails` 배열에 R17-G의 `toPublicRecipientRow`를 적용하도록 병합했다. 즉 두 보호 계약(내부 근거 비노출·recipient 행 최소 계약 **및** 보류 극단값 마스킹)을 동시에 유지한다. `tsc` 0, API 233/233, FC-02 HTTP 4/4.

### 5) `artifacts/dart-admin/src/components/disclosure-inspector.tsx` — 무충돌 3-way + EXT-DD2-M01 후속 교정
- Track D: `model.ledgerNotice` 안내 블록(원장 보류·미확정) 추가 → 3-way 무충돌 반영.
- EXT-DD2-M01: `ledgerNotice`가 오버행 블록 안과 위에 중복 표시되지 않도록 상단 단독 블록은 `model.ledgerNotice && !model.overhang`일 때만 렌더하도록 정리(오버행이 있으면 부분합 안내를 오버행 블록 안에 1회 표시).

### 6) `artifacts/dart-admin/src/lib/inspector-model.ts` — 무충돌 3-way + EXT-DD2-M01 교정
- Track D 자동 병합분: `InspectorModel.ledgerNotice`, `InspectorInput.ledgerBondsHeld`·`ledgerBondsUnknownBalanceCount`, `overhangFromLedger`/`outstandingRowsOf` 방어 필터.
- EXT-DD2-M01 교정(감사 §4.4): 화면이 `held`·미확정 수·배열 길이로 상태를 재조합하던 로직을 제거하고 서버 계약(`ledgerBalanceStatus`, `ledgerBalanceConfirmed`, `ledgerBondsHeldCount`, `ledgerBondsUnavailable`)을 직접 소비한다.
  - `complete`: 기존 동작(원장 오버행, 원장 회차 없을 때 extracted 폴백 유지).
  - `partial`: 확인 가능한 원장 회차만의 부분합만 표시, extracted 폴백 금지, "부분합·전체 잔액 미확정" 안내.
  - `held`·`unconfirmed`·`unavailable`: extracted 오버행·미상환 행 폴백 금지(과거 100억 재사용 0), 0원 확정 아님을 명시. 보류+전부 미확정 혼재는 부분합이 아니라 "확정하지 않았습니다(0원 확정 아님)".
  - 모델 반환에 `ledgerBalanceStatus`·`ledgerBalanceConfirmed`를 노출해 공개·관리자 동일 계약을 검증 가능하게 했다.
- 이 교정을 위해 교집합 밖 2파일을 추가로 수정했다: `artifacts/dart-admin/src/pages/public/portal.tsx`·`portal-parts.tsx`(공개 상세 응답의 완전성 필드 전달), `artifacts/dart-admin/src/pages/reports/inspector.tsx`(관리자 상세 응답 필드 전달), 그리고 회귀 시험 `artifacts/dart-admin/test/d03-m01-ledger-balance-status-contract.test.ts` 신규 추가.

## 3. 최종 변경 집합 규모

- 제품 HEAD(`2d06f523`) 대비 결합 후보 diff: **141파일** (`A 74 / M 67 / D 0`).
  - R17-G 113 + Track D 32 − 교집합 6 = 139 고유 경로
  - + EXT-DD2-M01: `portal-parts.tsx`(기존 파일 수정)·`d03-m01-ledger-balance-status-contract.test.ts`(신규 1) → 141.
- `02-COMBINED-PATCH.diff` 공개본은 실 식별자 마스킹본이다. **원본 결합 패치(로컬 비공개)**: 2,943,866 bytes, sha256 `d7198abb1fff2302c4c55bbb05569879c07d3b6a2193113c21b96a85bd1f8059` (64자) — 깨끗한 base 체크아웃에 `git apply` 후 `git write-tree` = `8654dcd2ade646de3bda4ac76db704edacbc6213` 일치 확인. **공개 `02-COMBINED-PATCH.diff`(마스킹본)**: 2,943,935 bytes, sha256 `7a5c6c79bd281b8e8fa3bbc7d6171359bfa87907e6a8ec82e602b72567392fac` — R17-G 소스 주석·회귀시험 픽스처에 있던 실 접수번호·회사명·corp_code를 공개 증거 패치에서만 `[REDACTED_RCPT]`·`[REDACTED_CORP]`·`[REDACTED_NAME]`로 마스킹했다(34파일, 발생 118/2/94회). 마스킹 때문에 공개 패치는 원본 소스와 바이트 동일하지 않아 그대로 `git apply`할 수 없다 — 사유·범위는 `02b-PATCH-REDACTION-NOTE.json`, 소스 신원은 커밋 `d71a30e`·tree `8654dcd2`·원 패치 sha256·테스트/빌드 지문으로 결속한다.
