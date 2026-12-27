# D-03 RC2+Δ AUTH-01~04 · B05 · A04c · REP-05A/B 최종 권한 검증 및 RC2↔델타 실패 대조 보고

- 승인 근거: `D-03 외부 독립 기술감사 v8.26` §14 최종 2묶음 승인 (2026-12-28 00:37 KST, hk 승인).
- 원문 감사 문서: `/workspace/attachments/2026-12-28/Pasted text-1bb22fb8ad6849029dc2d326bea1d0ba.txt` (§6~§14).
- 고정 기준선 (무변경 보존):
  - 감사저장소 `bbb9e33c356894bd5547e6309cf6148b88e17e77`
  - `dart-client` dist `d87a322daeeca4069e451b1db2379527a12b53388514ab81b362766702b08ec7` (787,788 B)
  - `service` dist(델타 동결) `c09fe84930f21a28d57d074550051db26cfcbb42a4414c7aeaa1bc3f29ef39a7` (3,008,783 B)
  - 기존 패키지: `d03-v228-rc2-impl-20261227` (66/66 OK) · `d03-rc2-final-gate-ab-20261227` (27/27 OK) · `d03-rc2-failure-classifier-fix-20261227` (7/7 OK), 전부 `sha256sum -c` 재확인.
  - `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경(작업 전부터 있던 untracked `BLOCKED.md`·`reports/` 만 존재).
- 신규 산출물 폴더: `/workspace/downloads/d03-rc2-delta-final-auth-20261228/`
- 임시 폴더 `/workspace/.tmp/d03_rc2_delta_auth/` 사용 후 종료 시 삭제.
- 수행하지 않은 것: 운영 DB 접속·쓰기, 외부 신규 수집, 실제 viewer/HTTP 요청, GitHub/CI, 실발송, Gemini/Codex, 병합/배포. 모든 서비스 관측은 격리 하네스(mock DB 1행 fixture·`dryRun:true`·`globalThis.fetch` 즉시 거부)에서만 했다.

---

## 0. 결론 요약

| 구분 | 결과 |
|---|---|
| **방식 A(코드 무변경) 검증** | **불성립.** 실제 판독기가 만드는 **미입증 CURRENT 유입**(회차 미확정 `unknown-round` · 업무 사건 미확정 `undetermined`)이 RC2+Δ의 `PRIMARY_EVENT_REPROJECTION` 경로에 도달해 기존 정상 CURRENT 사건을 교체·삭제함을 실측(수정 전 AUTH-01 0/3 · AUTH-02 0/2 · B05-a 실패). |
| **방식 B(최소 권한 교정)** | **적용.** `service.ts` 1곳(호출 인자 1개) + `recipient-projection-authority.ts`에 `incomingPrimaryEventEvidence()`와 재투영 게이트 추가. **파서·사건 선정 계약·스키마 무변경** (`dart-client` dist 바이트 동일 `d87a322d…`). |
| AUTH-01 (CURRENT A → 근거 부족 CURRENT B) | 수정 전 **실패(REPLACE·A 삭제)** → 수정 후 **통과(3/3, HOLD·A 13필드 전부 보존)** — 대상자·구독자·조달 180억·발행가 1,000·신주 1,800,000·전환가 1,000·기간 2종·사건ID 1회·문서ID·역할 CURRENT·회차 1회·amountCandidates·marker |
| AUTH-02 (입력 순서 반전) | 수정 전 **실패(REPLACE)** → 수정 후 **통과(2/2, HOLD·B 보존)** |
| AUTH-03 (과거 오귀속 A → 원문 정본 CURRENT B) | 수정 전/후 **통과(2/2, REPLACE→B)** — 보존 원문(실제 공시 `iel-20251023000367` 제7회) → 실제 판독기 → 저장 예정 객체까지 연결 |
| AUTH-04 (복수 현재 후보 중 정본 B 지목) | 수정 전/후 **통과(4/4)** — 제목 제2회차/SEQ_NO 2 × 배정표 순서 [1→2]·[2→1] 모두 B만 귀속, 제1회차 표는 HISTORICAL 근거로만 보존 |
| B05 변형 (결측 + ZIP 보류 + viewer 다른 사건) | 수정 전 3/4(B05-a 실패: viewer가 미입증 다른 사건으로 교체) → 수정 후 **4/4 통과**(B05-a 보존 · B05-b 정본 B 교체 허용 · B05-c 제품 viewer 판정(partial→FAILED) 보호 · B05-d 같은 사건 보강 병합 유지) |
| A04c (stored `unknown-round` → 정본 2회) | 수정 전/후 **통과(1/1, REPLACE→2회)** |
| REP-05 원본 | **원본 무변경 보존.** 수정 전 기대 충족(REPLACE→신규투자조합D·ev-2), 수정 후 **기대 충돌(의도)**: HOLD·기존 ev-1(A,B,C) 보존 → `REP-05B` 동작. |
| REP-05A / REP-05B | **분리 시험 통과**: REP-05A(정본 회차 입증 `…:2회:CURRENT:cb`) REPLACE→신규투자조합D만 유지 · REP-05B-1(동결 원문 ev-1/ev-2)·REP-05B-2(`unknown-round`) HOLD→기존 사건 보존 |
| RC2 ↔ 델타 실패 대조 (작업 B) | `compare_failures_v2.py` 직접 실행: **new 0 · resolved 0 · unchanged 12 · changedCause 47** — 47건 전부 **격리 트리 디렉터리명(`tree-delta` vs `dart`) 차이**뿐(보충 확인 `unexplained []`, 오류 원문 동일). 59건 다축: `ENVIRONMENT_BLOCKED 54 · ASSERTION_MISMATCH 4 · SNAPSHOT_DRIFT 1` / `EXPECTATION_CONFLICT 4 · UNVERIFIED 55` · deferred `IND222-41` 보존. |
| RC2 ↔ 최소교정 후보 대조 | **new 0 · resolved 0 · unchanged 58 · changedCause 1**(비본질: 오류 블록 앞 INFO 로그 한 줄 차이 — 원인 동일 `ENVIRONMENT_BLOCKED`; `unexplained []`) |
| 영향 회귀 (후보) | 전체 `node --test`: **1,289 · 1,228P · 59F · 2skip** (실패 집합 RC2와 동일, 신규 0) · RC2 안전성 **16/16** · RC1 동결 **38/39**(실패 1 = REP-05 기대 충돌, 위 기록) · v228 suite RC2·델타와 동일 · 골든63/코호트33/T3는 `dart-client` dist 바이트 동일로 기존 증거 reuse · 변이 **49/49 KILLED**(RC2 보충 20 + 검수기 29) · **권한 변이 AUTH-MUT-01 KILLED·원복 지문 일치** |

**판정(권고)**: **`RC2+Δ+AUTH 최소교정`이 §14 계약의 AUTH-01~04·B05·A04c 기준을 충족**한다. 「CURRENT + COMPLETE_NONEMPTY」 단독은 더 이상 재투영 권한이 아니며, 유입 사건이 원문 정본(`scopeIdentity.eventId`의 확정 회차·업무 사건·증권 종류)으로 유일한 주된 사건임이 입증될 때만 기존 정상 사건을 교체한다. 동결 REP-05 원본 기대의 「다른 사건 + 완전 추출 → 무조건 교체」 조항은 §14 [3]이 예고한 대로 권한 계약과 충돌하므로 **원본은 그대로 보존하고 REP-05A/B로 분리 기록**했다. 최종 종결 판단은 감사자·hk 몫이다.

---

## 1. 수정 전(RC2+Δ) 재현된 결함 — AUTH-01/02 · B05-a

방법: `원문(합성 HTML/기존 보존 원문) → 실제 제품 판독기(parseReportDocumentHtml) → 사건 선정(eventId·temporalRole·recipientCoverage) → refreshStoredDisclosureFromSource(replace:true, dryRun:true) + applyParsedStructuredToExtracted → 저장 예정 객체`. 합성 structured 입력을 손으로 만들지 않았다. 경계: 외부 `fetch` 차단(수정 전 29회·수정 후 26회 전부 즉시 실패, 외부 응답 0), DB는 mock(첫 행 fixture 1회, 쓰기 호출 시 예외), `dryRun:true`, 실제 viewer/ZIP 요청 0.

### 1.1 판독기가 실제로 만드는 미입증 CURRENT 유입 (실측)

| 원문 fixture | 판독기 eventId | temporalRole | recipientCoverage | 현재 대상자 | 회차 |
|---|---|---|---|---|---|
| **보존 원문** `iel-20251023000367-issuance.html`(아이엘 제7회, 실제 공시 HTML) | `event:20251023000367:debt_issuance:CB:7회:CURRENT:cb` | CURRENT | COMPLETE_NONEMPTY | ㈜상상인저축은행 20억 · ㈜상상인플러스저축은행 70억 | 7회 |
| 합성: 제목 `(2026.12.27) 주요사항보고서(전환사채권발행결정)` · AUNIT `PL_KND=전환사채` · **SEQ_NO 없음 · 제목 회차 없음 · 표 회차 없음** · 배정표 1개(투자자B) | `event:20261227900101:debt_issuance:CB:unknown-round:CURRENT:cb` | CURRENT | COMPLETE_NONEMPTY | 투자자B | null |
| 동일(배정표 투자자A) | `…:CB:unknown-round:CURRENT:cb` | CURRENT | COMPLETE_NONEMPTY | 정상투자조합A | null |
| 동일 + 배정표 2개 `[제1회차 … 정상투자조합A]` `[제2회차 … 투자자B]` | `…:CB:unknown-round:CURRENT:cb` | CURRENT | COMPLETE_NONEMPTY | **정상투자조합A + 투자자B(합쳐짐)** | null |
| 합성: 제목은 전환사채, 본문은 `신주의 종류와 수·신주 발행가액`(업무 사건 충돌), SEQ_NO 2 | `event:…:undetermined:CB:2회:CURRENT:cb` | CURRENT | COMPLETE_NONEMPTY | 투자자B | 2회 |
| 합성: SEQ_NO 2(회차 정본) + 배정표 투자자B | `…:debt_issuance:CB:2회:CURRENT:cb` | CURRENT | COMPLETE_NONEMPTY | 투자자B | 2회 |
| 합성: 제목 제2회차 + 배정표 `[제1회차 → 제2회차]` (및 역순 `[제2회차 → 제1회차]`) | `…:CB:2회:CURRENT:cb` | CURRENT | COMPLETE_NONEMPTY | **투자자B만** (제1회차 표는 `HISTORICAL_EVIDENCE`로만 보존 — historicalEvidence: 정상투자조합A · allocationFacts: HISTORICAL_CHANGE/HISTORICAL_EVIDENCE) | 2회 |
| 합성: SEQ_NO 2 + 배정표 `[제1회차 → 제2회차]` (및 역순) | `…:CB:2회:CURRENT:cb` | CURRENT | COMPLETE_NONEMPTY | 투자자B만(제1회차 표 HISTORICAL) | 2회 |
| 합성: SEQ_NO 2 + 대상자 머리글 미인식 표 | `…:CB:2회:CURRENT:cb` | CURRENT | **UNRESOLVED** | [] | 2회 |
| 합성: SEQ_NO 1 + 대상자 머리글 미인식 표 | `…:CB:1회:CURRENT:cb` | CURRENT | UNRESOLVED | [] | 1회 |
| 합성: SEQ_NO 1 + 배정표 정상투자조합A | `…:CB:1회:CURRENT:cb` | CURRENT | COMPLETE_NONEMPTY | 정상투자조합A | 1회 |

→ **도달 가능성**: 단일 문서에서 판독기가 만드는 사건 식별자는 항상 하나(`scopeIdentity.eventId`)이며 문서 정본(제목 > ACODE SEQ_NO > 표지/표 회차)으로 만든다(AUTH-04 실측: 표 순서 무관, 다른 회차 표는 `OTHER_ROUND`→현재 대상자 제외). 그러나 **회차 근거가 전혀 없거나(unknown-round) 업무 사건이 충돌(undetermined)하는 유입은 "CURRENT + COMPLETE_NONEMPTY"로 판정되면서도 주된 사건 독립 근거가 없다** — 이 유입이 RC2+Δ에서 `SAME_DOCUMENT_OTHER_EVENT → PRIMARY_EVENT_REPROJECTION → REPLACE`로 통과했다.

### 1.2 수정 전 실측 (delta 기준선, `results/auth-observation-delta.json`)

| 사건 | 변형 | 수정 전 결과(실측) | 판정 |
|---|---|---|---|
| **AUTH-01** | stored 1회 CURRENT A(정상투자조합A 18억·발행가 1,000·신주 1,800,000·전환가 1,000·기간·amountCandidates·marker) → 유입 `unknown-round`(투자자B) | `REPLACE/PRIMARY_EVENT_REPROJECTION` · 최종 대상자 **[투자자B]** · 조달 200억 · 전환가 2,000 · 사건ID `…:unknown-round:CURRENT:cb` · 회차 null — **A 삭제** | **실패** |
| 〃 | 유입 `unknown-round` + 두 회차 표 합침 | `REPLACE` · 최종 대상자 **[정상투자조합A, 투자자B]** (한 사건에 두 회차 대상자) — **A 대체** | **실패** |
| 〃 | 유입 `undetermined:CB:2회` | `REPLACE` · 최종 대상자 [투자자B] · 조달 10억 · 사건ID `…:undetermined:CB:2회:CURRENT:cb` — **A 삭제** | **실패** |
| **AUTH-02** | stored 2회 CURRENT B(투자자B 200억…) → 유입 `unknown-round`(정상투자조합A) / 합침 | `REPLACE` · 최종 [정상투자조합A] / [정상투자조합A, 투자자B] — **B 삭제** | **실패** |
| **AUTH-03** | stored HISTORICAL 6회(보존 원문 20251023000367) → 원문 정본 CURRENT 7회 / stored 1회 → SEQ_NO 2 정본 2회 | `REPLACE` → 7회(㈜상상인저축은행·㈜상상인플러스저축은행 · 조달 90억 · 전환가 2,691 · 신주 3,344,481) / 2회 투자자B 200억 | 통과 |
| **AUTH-04** | 제목 제2회차·SEQ_NO 2 × 표 순서 [1→2]·[2→1] | 4/4: 판독기 현재 대상자 [투자자B]만(제1회차 표 HISTORICAL) · `REPLACE` → 2회 투자자B | 통과 |
| **B05-a** | stored 결측(fundingAmount·conversionPrice·issuePrice·newShares null) + ZIP UNRESOLVED 보류 → viewer 다른 사건 `unknown-round` 완전 추출(합성 viewer) | viewer 보강 호출됨 → 2차 REPLACE · 최종 [투자자B] · 사건ID `…:unknown-round` · 조달 200억 — **기존 A 삭제·혼입** | **실패** |
| B05-b | 〃 + viewer 정본 2회 완전 추출 | REPLACE → 2회 투자자B 200억 | 통과(허용 경로) |
| B05-c | 〃 + viewer 다른 사건(제품 실제 viewer 판정: `partial:true` → coverage FAILED) | HOLD → 기존 A 보존 | 통과(추가 보호) |
| B05-d | 대조군: viewer **같은 사건 A**(제품 실제 viewer 판정: FAILED) | 같은 사건 갱신 경로로 조달금액·전환가 병합 채움(20억·2,000), 대상자·사건ID A 보존 | 통과 |
| **A04c** | stored `unknown-round` CURRENT → SEQ_NO 2 정본 | REPLACE → 2회 투자자B | 통과 |
| **REP-05 원본** | 동결 스펙 입력(ev-1 → ev-2, sameDocument·sameEvent false·COMPLETE_NONEMPTY) | REPLACE → [신규투자조합D] · ev-2 | 기대 충족(수정 전) |
| REP-05B-1/-2 | 같은 입력 / `event:doc-1:…:unknown-round:CURRENT:cb` | REPLACE → [신규투자조합D] | 실패(수정 전) |

---

## 2. 최소 권한 교정 (RC2+Δ → RC2+Δ+AUTH)

`minimal-delta/delta-to-cand.patch` (74줄, 5,229 B, sha256 `fd785557…`) · RC2 기준 통합 `minimal-delta/RC2-to-cand.patch` (319줄, 23,339 B, sha256 `5e9a194d…`). 둘 다 해당 트리에 `git apply --check` OK, 적용 후 소스 지문 일치.

변경 파일 2개 (파서·스키마·invariants·issuanceResult.status·m-8/9·P-1/P-4 무변경):

1. **`artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts`** (원본 `a031c75c…` → `34fb724d…`, 30,232 B)
   - `ProjectionAuthorityInput`에 `incomingEventId` 추가.
   - `incomingPrimaryEventEvidence(eventId)` 신설 — 유입 사건 식별자(`event:<doc>:<businessEvent>:<instrument>:<roundToken>:<temporalRole>[:form][:section]`, 원문 판독기가 문서 정본으로 만든 값)에서만 주된 사건 입증을 읽는다:
     - 업무 사건 `undetermined`·빈 값 → 미입증(`incoming-business-event-unproven`)
     - 증권 종류 `UNKNOWN`·빈 값 → 미입증(`incoming-instrument-unproven`)
     - 회차 토큰 `unknown-round`(회차 미확정)·`mixed-round`(복수 회차 후보 혼합) → 미입증(`incoming-primary-round-unresolved`)
     - 해석 불가 사건 ID(동결 스펙의 합성 `ev-2` 등) → 미입증(`incoming-instrument-unproven:empty`)
     - 확정 회차(숫자·상세·연도 시리즈) 또는 회차 개념 없는 서식(`no-round`) + 업무 사건·증권 확정 → 입증(`incoming-primary-event-proven:<토큰>`)
   - `deriveProjectionAuthorityMode`의 `SAME_DOCUMENT_OTHER_EVENT` 분기: `incomingTemporalRole==="CURRENT" && recipientCoverage==="COMPLETE_NONEMPTY"` 만으로 `PRIMARY_EVENT_REPROJECTION`을 주던 것을 **`incomingPrimaryEventEvidence(incomingEventId).proven === true`일 때만** 허용, 아니면 `UNRESOLVED_HOLD`(`same-document-other-event-primary-not-proven:<사유>`).
   - 기존 분기(정정 보류 `REVISION_HOLD`·`AFTER` 보류·같은 사건 `SAME_EVENT_REFRESH`·`NEW_RECORD_FILL`·`SEPARATE_RECORD`·`UNRESOLVED_HOLD`)는 그대로다.
2. **`artifacts/api-server/src/dart-bot/service.ts`** (덧타 원본 `7ea2f920…` → `e3a9d1d2…`, 558,453 B)
   - `deriveProjectionAuthorityMode({ … })` 호출에 `incomingEventId` 1개 전달(주석 포함 3줄 추가). 그 밖의 코드 변경 0.
   - 호출부의 권한 판정이 이미 병합보다 선행(D1)하고, 보류 시 문서 파생 필드 병합 동결·replace 복원(D2)이므로, 새 `UNRESOLVED_HOLD`는 자동으로 기존 레코드 13필드 전부 보존으로 이어진다(추가 코드 불필요).

부수 효과: `PRIMARY_EVENT_REPROJECTION` 분기 자체가 좁아지므로 **ZIP 경로와 viewer 2차 적용 경로(둘 다 같은 `applyStructuredFields`)에 동일 권한이 적용**된다(B05-a·B05-b가 그 증거).

### 신규 후보 지문 (상세 `minimal-delta/candidate-fingerprints.json`)

| 산출물 | sha256 | 비고 |
|---|---|---|
| `dart-client` dist | `d87a322daeeca4069e451b1db2379527a12b53388514ab81b362766702b08ec7` | **RC2 동결 dist와 바이트 동일** (파서 무변경) |
| `service` dist | `4e62c1a302a5e15f18d5b5c953d4f6284a9e662c59b24fcdd4f2f553ec6c1923` (3,010,328 B) | 빌드 경로 `/workspace/.tmp/d03_rc2_delta_auth/dart` 기준 |
| 소스 `service.ts` / `recipient-projection-authority.ts` | `e3a9d1d2…` / `34fb724d…` | 변경 파일 2개 |
| 내부 프로브 번들 | `219384ce858ec6542b8821aec57a8cbaf7a60ab093cc2c77f661d11231a9b7d2` (678,429 B) | |
| service/downstream/public-projection/inspector 번들 | `ee3765b8…` / `e53e5a88…` / `a134728c…` / `d650d363…` | |
| 하네스 번들(후보) | `17a37f8ebe4809758996a4b3d7f87c081edfb1f65a9249c7fb68556766f9ce07` (2,143,412 B) | |
| `delta-to-cand.patch` / `RC2-to-cand.patch` | `fd785557…` / `5e9a194d…` | |
| 재구성 충실도 | RC2 트리 재빌드 `dart-client` = `d87a322d…` 동일, `service` 재빌드 = 빌드 경로 문자열 1곳 외 동결본과 동일 | 델타 트리 재빌드도 경로 문자열 2B 외 동결 델타 `c09fe849…`와 동일 |

---

## 3. 수정 후 실측 (`results/auth-observation-cand.json`) — 전 항목 통과

| 사건 | 변형 수 | 수정 후 결과 |
|---|---|---|
| **AUTH-01** | 3/3 | `HOLD/UNRESOLVED_HOLD` (`same-document-other-event-primary-not-proven:incoming-primary-round-unresolved:unknown-round` / `…incoming-business-event-unproven:undetermined`) · stored A **13필드 전부 보존**(대상자·구독자·조달 180억·발행가 1,000·신주 1,800,000·전환가 1,000·기간 2종·사건ID 1회·문서ID·역할 CURRENT·회차 1회·amountCandidates 1·marker) |
| **AUTH-02** | 2/2 | `HOLD` · stored B 보존(투자자B·200억·발행가 2,000·신주 2,000,000·전환가 2,000·기간 2종·사건ID 2회·회차 2회) |
| **AUTH-03** | 2/2 | `REPLACE/PRIMARY_EVENT_REPROJECTION` (변경 없음) — 보존 원문 7회(㈜상상인저축은행 20억·㈜상상인플러스저축은행 70억·조달 90억·전환가 2,691·신주 3,344,481·사건ID `event:20251023000367:debt_issuance:CB:7회:CURRENT:cb`) / 합성 SEQ_NO 2 → 2회 투자자B 200억 |
| **AUTH-04** | 4/4 | 4변형 모두 판독기: 주된 사건ID 2회 CURRENT · 현재 대상자 [투자자B]만 · 제1회차 표는 HISTORICAL 근거로만 보존. 서비스: REPLACE → 2회 투자자B 200억 (표 순서 무관) |
| **B05** | 4/4 | a: viewer 다른 사건(`unknown-round`) → `HOLD`·기존 A 보존·사건ID 1회 유지·다른 사건 금융값 미혼입(fundingAmount null 유지, viewer 호출은 됨) · b: viewer 정본 2회 → REPLACE 허용(2회 투자자B 200억·전환가 2,000) · c: 제품 viewer 판정(partial→FAILED) → 다른 사건 미교체 · d: 같은 사건 보강 병합 유지(조달 200억·전환가 2,000 채움, 대상자·사건ID A 보존) |
| **A04c** | 1/1 | `REPLACE` → SEQ_NO 2 정본 2회 투자자B 200억 (회차 미확정 → 정본 회차 명확: 재투영 허용) |
| **REP-05A** | 1/1 | 정본 회차 입증(`event:doc-1:debt_issuance:CB:2회:CURRENT:cb`) → `REPLACE` → 최종 [신규투자조합D]만·최종 사건ID `…:2회:CURRENT:cb`·혼합 0 |
| **REP-05B-1/-2** | 2/2 | 동결 원문 ev-1/ev-2(`incoming-instrument-unproven:empty`) / `unknown-round` → `HOLD` → 기존 [정상투자조합A,B,C]·ev-1 보존·혼합 0 |
| REP-05 원본 | — | `HOLD` (`same-document-other-event-primary-not-proven:incoming-instrument-unproven:empty`) → 기존 ev-1(A,B,C) 보존 → **동결 기대(무조건 신규 교체)와 충돌 = REP-05B 동작**. 원본 스펙 파일 sha256 `bf3adf8c0f4fb34cfec7a7403312aee75a6ce67d6c7c150437252749a6434994` 양 실행 동일(무변경). |

---

## 4. REP-05 원본 보존 + 대조 분리

- `frozen-v228rc1-external-reference-spec.json` 원본·기존 실행 결과(델타 이전 39/39) **무변경 보존**.
- 수정 후 RC1 동결 39 스펙 관측(`results/rc1-39-on-cand.json`): **38/39** — 실패 1건은 `REP-05`뿐:
  - 실패 체크: `existingEventRowsInIncomingEvent`(기대 [] vs 관측 [정상투자조합A,B,C]), `finalEventId`(기대 ev-2 vs 관측 ev-1), `eventIsolationRequired`(기대 true vs 관측 false).
  - 원인: 동결 REP-05 입력은 사건ID가 합성 `ev-1`/`ev-2`이고 「같은 문서·다른 사건·COMPLETE_NONEMPTY → 무조건 신규 교체」를 기대한다. §14 [3]이 "업무 권한 계약과 충돌할 수 있음을 별도 기록"으로 예고한 그 조항이며, 미입증 유입으로 정상 사건을 교체하지 않는 것이 새 계약이다.
  - 나머지 38건(REP-01~04·06~10, CONT/AL/LINK/CONT-X/API-X/EVT-X) 전부 PASS.
- 대조 분리 시험(우리 관측기, 동결 스펙 파일 무수정): **REP-05A**(재투영 권한 입증 → 신규 사건만 유지, PASS) / **REP-05B**(권한 부족 → 기존 사건 보존, PASS 2변형).
- 제품의 시험 전용 예외 없음 — 게이트는 사건 식별자 입증 여부만 본다.

---

## 5. 작업 B — `compare_failures_v2.py`로 RC2 ↔ 최소델타 기존 로그 직접 대조

입력: `d03-v228-rc2-impl-20261227/results/full-node-test-rc2.log`(동결 RC2) ↔ `d03-rc2-final-gate-ab-20261227/results/full-node-test-delta.log`(최소델타). 기존 로그 그대로, 1,289건 재실행 없음. 교정 비교기 `compare_failures_v2.py`(sha256 `5cbca7a8…`, 원본 무변경)를 `--v228 v228.log --rc1 rc2.log --rc2 delta.log` 로 실행 → 「RC1 ↔ RC2」 쌍이 **RC2 ↔ 델타**다. 산출: `results/rc2-vs-delta-compare.json`(59행 파일·suite·시험ID별 + 비교기 원출력 + 보충) · `results/rc2-vs-delta-compare.md`.

| 비교 | new | resolved | changedCause | unchanged |
|---|---:|---:|---:|---:|
| v228 ↔ RC2 (참고) | 0 | 0 | 0 | 59 |
| **RC2 ↔ 델타** | **0** | **0** | **47** | **12** |
| v228 ↔ 델타 (참고) | 0 | 0 | 47 | 12 |

- **판정: 실패 집합·원인 실질 동일 (신규 0 · 소멸 0).** `changedCause 47`은 실질 원인 변경이 아니라 **비본질 차이**다 — 47건 전부 FILE 수준 `DATABASE_URL must be set` 오류로, 비교기 정규화(`/workspace/.tmp/<dir>/`→`<ROOT>/`) 뒤에도 남는 격리 트리 디렉터리명(`<ROOT>/tree-delta/…` vs `<ROOT>/dart/…`)만 다르다. 보충 확인(`scripts/compare_path_note.py`, `pathNote` 필드): 그 디렉터리명까지 맞추면 **comparison_text 59/59 완전 동일 · unexplained []**. unchanged 12 = TEST 수준 11 + FILE 1.
- 다축 분류(델타 로그 기준 59행): `ENVIRONMENT_BLOCKED 54 · ASSERTION_MISMATCH 4 · SNAPSHOT_DRIFT 1` / `EXPECTATION_CONFLICT 4 · UNVERIFIED 55` · rowsByLevel FILE 48 · TEST 11 · deferred `IND222-41` 보존.
- 지정 항목:
  - **DB 미연결 54건** = `ENVIRONMENT_BLOCKED + UNVERIFIED` 유지(OUT_OF_SCOPE 아님·정확성 PASS 아님).
  - **#418 V21-12** (`test/d03-v21-structural-correction.test.mjs::D03 v2.1 구조 교정 [V21-12] R-05 …`) = `ASSERTION_MISMATCH + UNVERIFIED` 유지.
  - **#462·#467 하이퍼코퍼레이션**(v227 A/D 시험, `0 !== 7`) = `EXPECTATION_CONFLICT` 유지. **#1072 블루엠텍 R3**(`null !== 10500`) = `EXPECTATION_CONFLICT` 유지.
  - **#862 골든 88건**(`parse-golden-corpus.test.mjs`, tapNum 862, `SNAPSHOT_DRIFT`) — **기존 누적 스냅샷 차이**로만 분류 유지: v225 8건 + v226 80건(43문서 treasuryBond* null 변경) = 88, v227·v228·RC1·RC2·델타·후보 로그 모두 동일 집합·신규 0·소멸 0. **88개 개별 금융정보의 업무 정확성은 UNVERIFIED 별도 보존** — 이번 작업에서 해소·승격하지 않는다(감사문 §11.2).
  - **IND222-41** `deferredFail: true` — L4 공개 계약 별도 미결로 보존(해소 처리 금지).
- **보강 대조 (후보)**: RC2 ↔ 후보(`results/rc2-vs-cand-compare.json`): new 0 · resolved 0 · **unchanged 58 · changedCause 1** — 그 1건은 `test/extraction-overrides-db.test.mjs` FILE 실패로 오류 블록 이전에 캡처된 INFO 로그 한 줄 유무 차이(원인 동일 `ENVIRONMENT_BLOCKED`, 보충 `pathNote`: `explainedByLogNoisePrefixOnly`). 델타 ↔ 후보(`results/delta-vs-cand-compare.json`): RC2↔후보 동일 결과 + 델타↔후보는 위 트리 디렉터리명 사유.

---

## 6. 영향 회귀 (후보) — `results/regression-summary-cand.json`

| 항목 | 결과 | 파일 |
|---|---|---|
| 전체 `node --test --experimental-strip-types test/*.test.mjs` | **1,289 tests · 1,228 pass · 59 fail · 2 skip** (RC2·델타와 동일 총계, 실패 ID 집합 동일·신규 0) | `results/full-node-test-cand.log` · `rc2-vs-cand-compare.json` |
| RC2 안전성 16 스펙(동결) | **16/16 PASS** | `results/rc2-safety-16-on-cand.json` |
| RC1 동결 39 스펙 | **38/39** — 실패 1 = REP-05 기대 충돌(§4) | `results/rc1-39-on-cand.json` |
| v228 suite (frozenV821/frozenV228/bluemtec/grid) | 30/34·8/8·5/6·8/8 — RC2·델타와 완전 동일 (CONT-01·03·06 FAIL, CONT-07 설계변이, R3-original 별도 보존 — 전부 기존) | `results/v228-suite-on-cand.json` |
| 골든63 / 코호트33 / T3 | **기존 증거 reuse** — 후보 `dart-client` dist가 RC2 동결 dist와 **바이트 동일**(`d87a322d…`)이라 파서 출력 변화는 구조적으로 0(델타 실측 changedDocs 0 · 33/33 동일 · TG 16/16·84단언·음성 7) | 결과 JSON·패키지 참조 |
| 변이 RC2 보충 20종 | **20/20 KILLED** · restoreAllOk true · restoredFingerprintMatch true · auxFinalMatch true | `results/mutations-rc2-extra-20-cand.json` |
| 변이 검수기 실행기 29종 | **29/29 KILLED** · restoreOk 29/29 (M228-09/10/11은 RC2에서 앵커 이동 — 델타와 동일하게 29종 실행) | `results/mutations-verifier-runner-29-cand.json` |
| **권한 변이 AUTH-MUT-01** (재투영 입증 게이트 무력화) | **KILLED** — 변이 시 AUTH-01 재현(정상투자조합A → 투자자B·unknown-round로 교체), 기준선은 AUTH-01 통과. 원복 후 소스 지문·`service` dist 지문(`4e62c1a3…`)·`dart-client` dist(`d87a322d…`) 기준선과 일치 | `results/authority-mutation-cand.json` |

참고: 변이 실행기가 만든 임시 dist는 원복 후 재빌드로 기준선과 일치함을 확인했다(검수기 실행기 종료 직후 dist에 마지막 변이(M228-12)가 남아 있었고, 소스 원복 확인 후 `node ./build.mjs` 재빌드 → `4e62c1a3…` 복귀).

---

## 7. 미결 원장 · 잔여 한계 (해소로 승격하지 않음)

1. **REP-05 동결 기대 충돌 1건** — 원본 무변경 보존, 수정 후 HOLD(REP-05B 동작). 「다른 사건+완전 추출 → 무조건 신규 교체」 기대의 지위는 감사자·hk가 판단. REP-05A/B 분리 시험으로 계약 대조는 완료.
2. **#862 골든 88건** — 신규 회귀 0(기존 누적 차이)은 확정. 88개 개별 금융정보 업무 정확성은 **UNVERIFIED** 별도 보존(이번 작업 범위 외).
3. **#418 V21-12** UNVERIFIED · **#462·#467·#1072** EXPECTATION_CONFLICT 유지.
4. **DB 미연결 54건** = ENVIRONMENT_BLOCKED + UNVERIFIED 유지.
5. **IND222-41** deferredFail = L4 공개 계약 별도 미결 유지.
6. **권한 게이트의 잔여 경계** — `eventId`의 회차 토큰으로 「회차 확정 여부」(`unknown-round`·`mixed-round` 차단, 숫자/`no-round` 허용)와 「업무 사건·증권 확정 여부」(`undetermined`·`UNKNOWN` 차단)는 판정하지만, **확정 회차의 출처(제목·ACODE SEQ_NO·표 회차 vs 본문 폴백)**는 eventId에 인코딩돼 있지 않아 기존 사건 선정 계약(`resolveIssueRound`: 제목 > SEQ_NO > 표지 > 라벨 앞칸 > 본문)이 선택한 회차를 정본으로 받아들인다. 본문 폴백 회차(약한 근거)까지 더 좁히려면 파서 내부 판정에 회차 출처를 추가하는 별도 과제(파서 변경·전체 회귀 재실행)가 필요하다 — 이번 최소 교정 범위 밖.
7. **B05 viewer 실제 판정** — 제품의 공개 뷰어 경로는 `partial:true`(→ `sourceReadComplete=false`·`recipientCoverage=FAILED`)로 읽혀 다른 사건 교체가 coverage 단계에서도 막힌다. 합성 「완전 viewer」 변형에서도 새 게이트가 동일하게 적용됨을 확인(B05-a/b).
8. **미수행·미검증**: 운영 DB·HTTP/브라우저·실제 DART/뷰어 요청·실발송·GitHub/CI·병합/배포·Gemini/Codex 추가 호출. 기존 36파일·67파일·75파일 재업로드 없음.

---

## 8. 산출물 · 재현 명령

```
/workspace/downloads/d03-rc2-delta-final-auth-20261228/
  00-FINAL-AUTH-REPORT.md            이 보고서
  SHA256SUMS.txt                     비순환 매니페스트(자기 자신 제외, 전 항목 OK)
  results/auth-observation.json      결합 요약(수정 전/후 + REP-05 + 판정)
  results/auth-observation-delta.json  수정 전(RC2+Δ) 실측 원문 (판독기·순수판정·outcome·저장객체·체크)
  results/auth-observation-cand.json   수정 후 실측 원문
  results/rc2-vs-delta-compare.json/.md  작업 B — RC2↔델타 직접 대조(59행 파일·suite·시험ID별 + pathNote)
  results/rc2-vs-cand-compare.json/.md   RC2↔후보 대조
  results/delta-vs-cand-compare.json/.md 델타↔후보 대조
  results/regression-summary-cand.json   회귀 요약
  results/full-node-test-cand.log        후보 전체 node --test TAP 로그(1,289)
  results/{rc1-39-on-cand,rc2-safety-16-on-cand,v228-suite-on-cand}.json
  results/{mutations-rc2-extra-20-cand,mutations-verifier-runner-29-cand,authority-mutation-cand}.json
  minimal-delta/delta-to-cand.patch       RC2+Δ → RC2+Δ+AUTH (2파일, 74줄)
  minimal-delta/RC2-to-cand.patch         RC2 → RC2+Δ+AUTH (2파일, 319줄)
  minimal-delta/candidate-fingerprints.json  기준선·후보 지문 전량
  minimal-delta/regression-summary-cand.json 회귀 요약 사본
  minimal-delta/dist-cand-service.mjs     후보 service dist (4e62c1a3…, 3,010,328 B)
  minimal-delta/dist-v228-rc2-internal-cand.mjs  후보 내부 프로브 번들 (219384ce…)
  minimal-delta/harness-cand-mock.mjs     후보 관측 하네스 번들 (17a37f8e…)
  minimal-delta/harness-delta-mock.mjs    수정 전(델타) 관측 하네스 번들 (50e83871…)
  scripts/observe-auth.mjs             AUTH 관측기(실제 판독기→사건선정→서비스 저장객체)
  scripts/authority-mutation-check.mjs 권한 변이·원복 지문 검증기
  scripts/compare_path_note.py         대조 보충(비본질 경로/로그 잡음 확인, 읽기 전용)
  scripts/run-rc2-extra-mutations-cand.mjs  변이 20 실행기(임시 경로만 /workspace/.tmp/d03_rc2_delta_auth 로 치환)
  scripts/build-harness.mjs · scripts/harness/{entry,mock-db,mock-dart-client}.ts  격리 하네스(소스 무수정, @workspace/db·dart-client 조회만 mock)
```

재현(개요):
```sh
export PATH=/workspace/.tools/node22/bin:$PATH NODE_ENV=production
# 후보 트리: v226 작업트리 사본 + v226→v227→v228→RC1→RC2 패치 → RC2+Δ+AUTH 패치 적용 → tsc --noEmit → node ./build.mjs
# (dist·번들·하네스 지문에는 빌드 경로 문자열이 박히므로, 같은 바이트 재현에는 빌드 경로 /workspace/.tmp/d03_rc2_delta_auth/dart 가 필요하다. 관측에 쓴 정확한 번른 파일을 minimal-delta/에 동봉했다.)
# AUTH 관측(수정 전/후)
node scripts/observe-auth.mjs out-delta.json --label=delta --harness=minimal-delta/harness-delta-mock.mjs --probe=<delta-internal>
node scripts/observe-auth.mjs out-cand.json  --label=cand  --harness=minimal-delta/harness-cand-mock.mjs --probe=minimal-delta/dist-v228-rc2-internal-cand.mjs
# 작업 B
python3 compare_failures_v2.py run --v228 full-node-test-v228.log --rc1 full-node-test-rc2.log --rc2 full-node-test-delta.log \
  --v223eval v223eval-rc2.json --evidence-table evidence-disposition-table.json --out-dir <dir>
python3 scripts/compare_path_note.py full-node-test-rc2.log full-node-test-delta.log tree-delta note.json
# 회귀: node --test --experimental-strip-types test/*.test.mjs · observe-rc1-specs-on-rc2.mjs · observe-rc2-safety-spec.mjs · run-v228-suite.mjs
# 변이: run-rc2-extra-mutations-cand.mjs · run-mutations-v228rc1.mjs --ids=… · authority-mutation-check.mjs
```

**판정(권고)**: 「CURRENT+COMPLETE_NONEMPTY 단독 재투영」 결함은 **최소 권한 교정으로 제거**되었고(변경 2파일, 파서 무변경), AUTH-01~04·B05·A04c 기준 충족·신규 회귀 0·변이 49/49+권한 변이 KILLED·원복 지문 일치. 남은 것은 **REP-05 동결 기대 충돌 1건의 지위 판단**과 기존 미결·미검증 원장(§7)뿐이다.
