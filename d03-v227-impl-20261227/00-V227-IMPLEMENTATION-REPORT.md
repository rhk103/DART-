# D-03 v2.2.7 구조 교정(V227-A~D) + V227-G 통합검증 격리 구현 보고서

- 작성: 2026-12-27 KST · 격리 작업본 `/workspace/.tmp/d03_v227_impl/dart`(작업 종료 후 삭제) · 단일 통합 담당
- 근거: `D-03 외부 독립 기술감사 v8.20 §15` 조건부 승인(`#172659`) · `§3~6`, `§12~13`, `§15`
- 기준선: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`(무변경) · `dist-v226.mjs` sha256 `249bc7328d75b91c71e9c6a818aa2301be2eda74160a80ec5d9b6b50757bfcb7`(무변경)
- 산출 dist: **`dist-v227.mjs` sha256 `aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608`**
- 내부 번들: **`dist-v227-internal.mjs` sha256 `bc02e862e790a96d7f58eaa6899984e4c745bab1f175a52a4e2ab0c859921516`**
- 변경: 소스 8파일 수정 + 3모듈 신규 + 신규 시험 1파일 — `changed-files.txt` · `v226-to-v227.patch`(2,411줄, `git apply --check` 통과)
- 기존 동결 산출물(`d03-v226-impl-20261227/`, `d03-v226-t3-kit-20261227/`, `d03-v819-*`, `dist-v225/v226`) 무수정 · 운영 DB 쓰기 0 · 외부 수집 0 · 발송 0 · Codex 호출 0

---

## 1. 결론 요약

| 축 | 결과 |
|---|---|
| 선동결 시험 | 구현 전 45건(`AMT-01~12`·`AL-01~12`·`TBL-01~08`·`EV-01~08`·`CPY-01~05`) 동결 — 1차 `frozen-spec.json`(`642ca691…`) → 하네스 결함 3건만 고친 2차 `frozen-spec-v2.json`(`21a22f64…`). 기대 내용은 동일, 사후 기대 변경 0 |
| 수정 전(v2.2.6) 재현 | 2차 정의: **통제군 PASS 10 / 위험 재현 FAIL 34 / API_UNAVAILABLE 1**(`decideBoundary` 신규) — EXT-V226-01·02~05·07·09와 내부 판정 소실이 전부 재현됨 |
| 수정 후(v2.2.7) | 2차 정의 **45/45 PASS** |
| 하이퍼코퍼레이션 `20260513000874` | 정상 7행 보존 · 오염 3행(7·8·9) 배제 · `subscribers` 3항목 · 정상 7행 금액 억원→원 환산(370/350/296/150억 → 37/35/29.6/15B) |
| 기존 회귀 | 전체 시험 **1280건(기존 1271 + 신규 9): PASS 1221 · FAIL 57 · skip 2** — 기준선(v226 1271: 1212/57/2)과 **실패 집합 완전 동일(신규 실패 0 · 해소 0)** · product115 111/4(동일 4건) · 적대35 35/35 · 강화38 38/38 · v223eval 176 167/3/5(동일) · e224 39/40(E224-P02 동일) · adv-v223 39/40(IND223-25 동일) |
| 공개 `structured` 계약 | 키 순서·개수(64, 선택 키 65) v226↔v227 동일 · `invariants`·`issuanceResult.status`·`m-8/9` 변경 0 · 새 공개 필드 0 |
| 골든63 | 변경 문서 **1건**(하이퍼코퍼레이션, 38변경 — 전부 의도 경로) · 나머지 62건 변경 0 |
| 코호트33 | v226↔v227 변경 0문서 |
| 하류 추적(G) | 원문→리더→사건→배정→조립→정책→저장 게이트→저장 예정 객체→요약→발송 청크까지 격리 관측 — 하이퍼코퍼레이션 오염 이름이 요약·발송 예정 표현까지 0건. 운영 DB·실제 API 응답·실제 발송·LLM 요약은 **미검증** |

---

## 2. V227-A 표 역할·표 경계 (EXT-V226-01)

### 2.1 구조
- 신규 `parse/table-role-boundary.ts` — `TableRole`(ALLOCATION·ALLOCATION_CONTINUATION·RECIPIENT_DETAIL·OWNERSHIP·CORRECTION·FUNDING·OTHER·UNKNOWN), `BoundaryDecision`(START_NEW·CONTINUE·SEPARATE·UNRESOLVED), `TableEvidence`(tableId·role·sectionId·eventId·columnRoles·explicitHeader·continuationEvidence·conflictingEvidence)와 `decideBoundary(previous, next)`(v8.20 §3.2 참조 구현 그대로: 충돌→SEPARATE, 사건 앵커 다름→SEPARATE, 명시 머리글→ALLOCATION 이면 START_NEW 아니면 SEPARATE, 직전 비대상자→SEPARATE, 연속 후보 아님→UNRESOLVED, 연속 근거 없음→UNRESOLVED, 그 밖 CONTINUE).
- `structured-readers.ts` `extractTargetRecipients` 재작성 — 표 단위 토큰화(표마다 행·블록 서명·앞선 제목 글·단위 선언 행). **"다른 역할임이 밝혀지지 않으면 승계" 폐지**:
  - 머리글 표 = 표 자신의 열 계약(이름·관계·주식수·금액 열)으로 읽는다.
  - 이후 표는 `decideBoundary` 로만 판정한다. `CONTINUE` 는 연속성 긍정 근거(같은 구획·열 역할 모양 일치·열 수 일치)가 있을 때만. `START_NEW` 는 표 자신의 명시 머리글로 새 계약. `UNRESOLVED`(명시 머리글 없는 다른 모양 표·부기 표)는 행을 승격하지 않고 **건너뛰며 계속 탐색**. `SEPARATE`(정정표·상세표·다른 사건 제목 표)에서 구획을 닫는다.
  - 정정표(`정정 전/후·사유·항목`)로 시작하는 표는 머리글 후보에서도 배제한다.
  - 제목만 담은 표(`【…】`·`[…]`)는 다음 표의 구획 제목으로 이어진다.
- **동등 표 경계 처리 구현체 전수 확인**: `<TABLE>` 단위 순회 지점 전수 확인 —
  - `structured-readers.ts:extractTargetRecipients` — 열 계약을 표 경계 너머로 승계하던 유일 경로(교정).
  - `structured-fields/treasury-bond.ts`(매수자·취득·매도 표) — 표별 루프, 승계 없음(변경 없음).
  - `funds.ts`(자금사용 목적) — 표별 `tableGridOf`, 승계 없음(변경 없음).
  - `structured-fields/funding.ts:1103`(복제표 후보 탐지)·`correction-table.ts`(정정표 파서) — 표 머리글 계약 승계 없음(변경 없음).

### 2.2 결과(하이퍼코퍼레이션 `20260513000874`)
- 표 222(`[제3자배정 유상증자 신주배정 대상자 변동내역]`) 7행만 채택. 표 223(부기, 제목 없음) → UNRESOLVED로 건너뜀, 표 224(`…내역]` 제목) → 사건 앵커 다름 SEPARATE로 구획 종료. 표 225(인수인 5열)·228(조합 기본정보 8열)의 행은 읽지 않는다.
- 정상 7행: FANATIC×3·씨사이드×2·제이케이×2 / `subscribers` = 3항목(FANATIC, 씨사이드투자조합, 제이케이(JK)신기술투자조합제12호) / 오염 이름(`13,335,216주`·`대표이사(대표조합원)`·`(주)제이케이벤처스`) 0건.
- 특정 회사·표·문자열 하드코딩 없음(역할 어휘·열 구성·제목 앵커만 사용).

---

## 3. V227-B 금액 단위·산출 근거 (EXT-V226-09)

### 3.1 구조
- 신규 `parse/amount-evidence.ts` — `AmountEvidence{rawText, unit(KRW·THOUSAND_KRW·MILLION_KRW·HUNDRED_MILLION_KRW·UNKNOWN), unitSource(CELL·COLUMN_HEADER·TABLE_HEADER·SECTION·UNKNOWN), normalizedKRW(bigint), safeNumber, origin(EXPLICIT·SHARES_X_PRICE·UNRESOLVED), conflicting, precisionLoss, reason}`.
  - 단위 판정: 셀 끝/괄호 표기 → 열 머리글 → 표 `(단위: …)` 행 → 구획 제목 순으로 **하나만** 적용. 서로 다른 단위가 함께 주장되면 `unit-conflict`(임의 선택 없음). 지원하지 않는 단위(만원·조만 등)는 `unsupported-unit`, 근거 없음은 `unit-evidence-insufficient` → 모두 **금액 미확정(null)**.
  - 정확 환산: 소수를 `bigint` 로 `digits × 배수 ÷ 10^scale`, 나머지가 있으면 `non-integer-krw` 보류. 안전 정수(2^53-1) 초과는 `precision-exceeded` 보류(공개 숫자 null, 내부 bigint 근거 유지).
  - 주식수(`…주`)·비율(`…%`)은 금액으로 채택하지 않는다(AMT-09).
  - 산출 금액: `derivedAmountEvidence(shares, unitPrice)` — 출처 `SHARES_X_PRICE` 로 명시 금액과 분리. `amountsDisagree(explicit, derived)` 1% 대조로 `amountConflict`.
- `structured-readers.ts` 대상자 금액 칸 판독을 `parseAmountCell` 로 교체(열 머리글·표 단위 행·구획 제목 문맥 전달, 연속 표에는 CONTINUE 로 입증된 경우에만 단위 승계 — AMT-12).
- 하류 합계 경로: `structured-fields/funding.ts` 가 행별 `rowEvidence`(명시/산출·충돌·보류 상태)를 배정 판정기에 그대로 전달. 대상자 합계·`allocationCoversFunding`·`weakMeetsFunding` 은 환산된 원화 값으로 계산된다.
- 동등 금액 필드 점검: 자금사용(`funds.ts`)·조달금액(`structured-fields/funding.ts`)·자기사채(`treasury-bond.ts`)는 이미 `parseAmount/unitFactorFromText` 또는 문서 단위 배수 경로를 쓰고 있어 대상자 금액 칸과 같은 "단위 무시" 결함이 없음을 확인(변경 없음).
- 공개 숫자형(`number | null`)·API 계약 변경 0.

### 3.2 결과
- 하이퍼코퍼레이션 정상 7행 금액: `370.0억원`→37,000,000,000 등(7행 전부 원화). 이전 `370`(억원 미환산) 제거.
- AMT-01~12 검증: 단위 4종·소수·셀/표 상충·근거 부족·주식수 문자열·정밀도 초과·명시 vs 산출 충돌·페이지 분할 승계 모두 합격.

---

## 4. V227-C 배정 증거·중복·대사 판정 (EXT-V226-02~05)

### 4.1 구조 (`parse/target-allocation.ts` 재작성)
- 생성 증거 소비: 입력 행의 `identityProof`·`amountOrigin`(EXPLICIT / SHARES_X_PRICE / FUNDING_DERIVED)·`amountConflict`·`amountHeld`·`allocationProven`·`derivedAmount` 를 판정에 실제로 사용. 행마다 **신원 지위**(VALID·CONTAMINATED·UNPROVEN)와 **금액 지위**(CONFIRMED·DERIVED·CONFLICT·HELD·ABSENT)를 분리 기록.
- 처분: `valid` · `duplicate`(같은 사실 복제 비대표 행) · `contaminated`(신원 배제) · `hold`(신원 미입증) · `hold-duplicate`(중복 관계 미확정 — 보존, 합계 근거로 안 씀) · `keep-identity-hold-amount`(신원 보존·금액 보류).
- **제거된 것**: ① 합계 일치 최대 부분집합(`provenSubset`) 선택·그로 인한 `conflict-excluded`, ② 16행 상한, ③ 합계 비율(1%·3배)로 행을 지우는 판정, ④ 80자 창 구획 문자열.
- **대사는 진단**: `reconciliation`(match/mismatch/not-computable/not-attempted)과 `conflictKind`(`aggregate-sum`/`duplicate-table`)만 남긴다. 행을 지우거나 승격하지 않는다. 조달금액 미확정이면 `not-computable`.
- 복제표: 행 서명은 정렬(행 순서 무관), 표 블록 서명도 `<TR>` 정렬로 정규화, 구획·사건은 표 제목 식별자(`section`·`eventId`) — 79·80·81자 거리와 무관.

### 4.2 결과
- AL-01(정상 10억 vs 오염 6억+4억) — 정상 A 유지, 오염 3행 배제. v226은 B+C를 선택하고 A를 `conflict-excluded` 했다(재현 확인).
- AL-02(15·16·17행) — 세 입력 모두 `keptIndexes=[0]`, 정상 행 지위 동일. v226은 세 경우 모두 전원 valid.
- AL-03(79·80·81자) — 세 변형 모두 최종 2행·금액 동일(같은 각괄호 제목 복제표 1벌 정규화). v226은 4행(미정규화) 재현.
- AL-04(행 순서 역전) — 순서 무관 서명으로 복제표 1벌 정규화.
- AL-05(표 순서 변경) — 처분·대사 불변.
- AL-06/07/08(별도 배정 보존·진짜 복제 제거·펀드별 같은 수탁자 보존), AL-09(산출 금액 출처 DERIVED 소비), AL-10(정상 투자자·금액 오류 → 신원 보존·금액 별도 보류), AL-11(조달금액 미확정 → 배정 증거 유효), AL-12(복수 조합 → 임의 확정 없음, 불일치는 진단만) 합격.

---

## 5. V227-D 사건·회차·시점·근거 보존 (EXT-V226-07, INT-02)

### 5.1 구조
- 신규 `parse/event-identity.ts` — `EventIdentity{documentId, instrument(CB·BW·EB·EQUITY·OTHER·UNKNOWN), round(KNOWN(value)·NOT_APPLICABLE·UNKNOWN·MIXED), temporalRole(CURRENT·BEFORE·AFTER·HISTORICAL·UNKNOWN), sectionId, eventAnchor}`. `documentId` = 접수번호, 없으면 원문 sha256(앞 16자). `instrumentComponentOf` 로 `mixed` 의 성분(`bond+share`·`bond`·`share`·`mixed-unknown`)을 구분.
- `parse/scope-identity.ts` — `ScopeIdentity` 에 `documentId·documentProven·instrument·instrumentComponent·roundState·temporalRole·allocationId` 추가. `eventId = event:<docId>:<업무사건>:<증권>:<회차상태>:<시점>[:<서식>][:<구획>]`, `securityId = security:<docId>:<대상증권>:<성분>:<회차상태>:<시점>[:<구획>]`. 회차 상태 토큰은 `no-round`(NOT_APPLICABLE)·`unknown-round`(UNKNOWN)·`mixed-round`(MIXED)·값(KNOWN)으로 구분. `scopeProven("document")` 는 문서 식별자가 있을 때만 참, `scopeProven("allocation")` 은 `allocationId` 가 있어야 참(배정 스코프 판정은 trace evidenceId 가 배정 식별자를 포함해야 적격).
- `parse/structured-context.ts` + `dart-client.ts` — 접수번호·원문 지문·서로 다른 회차 후보 수·정정 문서 시점(AFTER/CURRENT)·발행명을 스코프 식별자에 전달. `structured-decisions.ts` 의 컨텍스트에 `documentProven`·`allocationId` 를 넣고 `verifyResolvedEligibility` 에 `scope-unproven:document|allocation` 강등과 배정 식별자 일치 검사를 추가.
- **근거 보존(얕은 복사·map·재조립·저장 전 변환)** — `parse/internal-decisions.ts`: 판정을 WeakMap 에 더해 `Symbol.for` 속성으로도 붙인다.
  - 최상위 `structured`: **열거 가능 심볼** — `{...structured}`·`Object.assign`·`map` 내부 전개가 함께 복사. `JSON.stringify`·`Object.keys`·공개 64키에는 보이지 않는다.
  - 중첩 캐리어(`invariants`·`recipientDetails`·`subscribers` 배열): **비열거 심볼** — `Object.fromEntries(Object.entries(s))` 재조립이 참조를 그대로 넘길 때 이어받되 `assert.deepStrictEqual` 의 엄격 비교에는 보이지 않는다(초기 열거 심볼 부착이 배열 deepStrictEqual 을 깨는 것을 TBL-01 관측에서 확인해 비열거로 교정).
  - `JSON.parse(JSON.stringify(x))` 는 심볼이 빠져 종전 문서화 계약("직렬화된 구조화 JSON = 판정 없음 → 종전 병합") 유지(기존 v226 저장 시험 통과).

### 5.2 결과
- EV-01~08: 회차 3상태 구분·mixed 성분·시점 BEFORE/AFTER·문서 식별자·`scope-unproven:document`·시점 다른 근거 거부·allocation 식별자 강제·CB/BW 구분 모두 합격(수정 전 재현 확인).
- CPY-01~05: 얕은 복사·map·Object.assign·Object.entries 재조립에서 판정 유지(저장 병합까지 확인), JSON 직렬화는 종전 계약, 공개 키 64·직렬화 불변.

---

## 6. V227-G 통합 회귀·계약·하류 추적

### 6.1 선동결 시험 결과 (`tests/results-*.json`)

| 정의 | 수정 전 probe-v226 | 수정 후 probe-v227 |
|---|---|---|
| 1차 `frozen-spec.json` | PASS 9 · FAIL 35 · API_UNAVAILABLE 1 | PASS 43 · FAIL 2 (AL-03·AL-05 = 하네스 결함, `tests/README.md` §3) |
| 2차 `frozen-spec-v2.json` | **PASS 10 · FAIL 34 · API_UNAVAILABLE 1** | **PASS 45 · FAIL 0** |

- 1차 정의의 AL-03(관측 계층 오류)·AL-05(인덱스 순서 기대)·AMT-10(관측기에 `amount` 키 누락)은 구현 결과가 아니라 **시험 하네스 결함**이라 판단해 정의를 고치지 않고 기대 내용을 유지한 2차 정의를 추가 동결했다(원본·결과 모두 보존·문서화). 사후에 기대를 구현에 맞춘 항목은 0이다.
- 관측 항목별 상세: `tests/results-frozen-spec-v2-v226-probe.json`, `tests/results-frozen-spec-v2-v227-probe.json`.

### 6.2 기존 시험 교차 비교 (`results/regression-summary.json`)

| 시험 | v2.2.6 기준선 | v2.2.7 | 차이 |
|---|---|---|---|
| 전체 node 시험(`test/*.test.mjs`) | 1271건: 1212P/57F/2skip | **1280건: 1221P/57F/2skip**(신규 시험 9건 전부 PASS) | 신규 실패 0 · 해소 0 — 실패 57건 제목 집합 동일 |
| product115 | 111P/4F(#70·#102·#114·#115) | 111P/4F — 같은 4건 | 동일 |
| 적대35(`indrev-v224-adv`) | 35/35 | 35/35 | 동일 |
| 강화38(`v225-enhanced-eval`) | 38/38 | 38/38(내부 번들 `--internal` 동반) | 동일 |
| v223eval 176 | 167P/3F/5obs | 167P/3F/5obs | 동일(V223-34·46·47) |
| e224 통합40 | 39/1(E224-P02) | 39/1(E224-P02) | 동일 |
| adv-v223 40 | 39/1(IND223-25) | 39/1(IND223-25) | 동일 |
| 코호트33 | — | 33문서 중 **0문서 변경** | v226 대비 |
| 골든63(T3 관측 모듈 전체 경로 diff) | v226: 43문서 변경(v225→v226) | **1문서 변경**(하이퍼코퍼레이션 20260513000874) · 키 순서 같음 · 키 수 64/65 유지 | 변경 38항목 전부 의도 경로 |

- 골든63 변경 38항목: `recipientDetails[0..6].investmentAmount` 7건(억원 환산) + `recipientDetails[7..9]` 제거(오염 3행) + 컨테이너 길이(`recipientDetails` 10→7, `subscribers` 6→3) + `subscribers[3..5]` 제거. 예상 밖 값 변경 0 · 정상값 소실 0.
- 기존 실패 57건은 기준선과 동일하며 이번 교정으로 바뀐 것은 없다(정당 실패 일괄 승인 아님 — 각 건 지위는 v226 보고서 §8.2 유지).
- 전체 시험 로그: `results/full-node-test-v227.log`, 외부 시험 원자료: `results/*-v227.json|log`.

### 6.3 공개 계약
- 골든63 전 문서 `Object.keys` 순서·개수(64, 선택 키 65) v226↔v227 동일. `invariants`·`issuanceResult.status` 변경 0, 신규 공개 필드 0(내부 판정은 비공개 WeakMap/심볼·내부 모듈 반환에만 존재).

### 6.4 하류 영향 추적 (`tests/downstream-trace-result.json`)
경로: 보존 원문 → structured reader → 사건 정체성 → 배정 판정 → assembly → field policy → storage guard → 저장 예정 객체 → 요약 예정 객체 → 발송 예정 표현(격리 — DB 쓰기 0·발송 0).

| 사례 | 리더/저장 예정 | 사건 식별자 | 배정 판정 | 요약·발송 예정 |
|---|---|---|---|---|
| 하이퍼코퍼레이션 `20260513000874`(반례) | 리더 7행 → 저장 7행(오염 이름 0) · 금액 37/35/29.6/15B | `event:20260513000874:share_issuance:EQUITY:15회:CURRENT:equity_prospectus` | status `conflict`·reconciliation `mismatch`(진단) · kept [0..6] · 금액 CONFIRMED | 정형 요약 1청크(136자)·오염 이름 0 · 버튼 렌더 OK |
| 정상 대조군 `20260102000446`(스피어) | 리더 1행 → 저장 1행(25,000,000,000) | `event:20260102000446:debt_issuance:CB:5회:CURRENT:cb` | `resolved`·reconciliation `match` | 요약 1청크(199자) · 오염 0 |
| 금액 충돌 합성(명시 5억 vs 주식수×발행가 10억) | 저장 1행 신원 보존·금액 500,000,000(명시 보존) | `event:sha256:983e786a…:share_issuance:EQUITY:no-round:CURRENT:rights_issue` | `held` · `keep-identity-hold-amount` · 금액 `CONFLICT` | 요약 정상 생성(10.0억 조달) |
| 얕은 복사 경로(전환사채 판정) | `{...structured}` 복사본으로 저장 병합 → `conversionPrice=5000` 유지(판정 소실 없음) | `event:sha256:0dd58a57…:debt_issuance:CB:10회:CURRENT:cb` | 배정 없음 | 요약 정상(전환가액 5,000원) |

- 정책(`EXTRACTED_FIELD_POLICY`) `recipientDetails` composite·`subscribers` only-if-empty-array 확인, 저장 게이트(`applyExtractedStoreGuards`) 적용 결과 applied 0·clearedRecipients false(리더·판정기에서 이미 오염이 배제돼 게이트가 지울 것이 없다).
- **미검증(명시)**: 운영 DB 저장, 실제 API 응답·웹 화면 렌더, 실제 텔레그램 발송(네트워크), Gemini 요약 생성 경로 — 범위 밖·금지로 접근하지 않았다. 격리 객체·fixture 로 대리 관측한 결과다.

---

## 7. 잔여 위험·보류·정책 미결

1. **정책 미결(변경하지 않음)**: 임계값 레지스트리 `POLICY_PENDING`(P-4), `exactIssuanceName` 정확명/표시명(P-1), 블루엠텍류 지분증권 문서 스코프(EXT-06, 원문 미보존), `recipientTableRejected` 저장 정책 — 승인 범위 밖으로 유지.
2. **하이퍼코퍼레이션 `reconciliation: mismatch`**: 이 문서의 대상자 표는 *변동내역(이력)* 이라 같은 투자자가 회차별로 반복(7행 합 198.2억 ≠ 조달 204.4억). 대사 불일치는 이제 진단으로만 남고 행을 지우지 않는다. 이력 행의 중복 집계 여부는 별도 업무 정책(현재 7행 보존).
3. **골든63 변경 1문서**는 의도된 교정이다. 골든 기대 스냅샷(`tests/fixtures/parse/structured-snapshot.json`·`expectations.json`)은 이번 범위에서 갱신하지 않았다(기존 스냅샷 시험은 기준선부터 실패 상태).
4. **`Object.entries` 기반 재조립**은 중첩 캐리어 배열 참조를 유지하는 형태만 판정을 이어받는다(값을 깊게 복제하거나 JSON 을 거치면 종전처럼 판정이 빠진다 — 문서화된 경계).
5. **내부 심볼**은 열거 가능(최상위)이다 — `structured` 객체 전체를 `assert.deepStrictEqual` 로 비교하는 외부 시험 코드가 있으면 심볼이 보인다(제품 소스·기존 시험에는 이런 비교 0건 확인).
6. **TBL-07·TBL-03·AL-06·AL-07·AL-08·EV-08·CPY-04** 등 통제군은 수정 전에도 통과했다(회귀 방지용).
7. 기존 `parse/structured-readers.ts` 의 다른 독자(발행가·전환가 등)는 이번 교정 범위 밖이며 변경하지 않았다.

---

## 8. 재현·검증 명령

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
D=/workspace/.tmp/d03_v227_impl; OUT=/workspace/downloads/d03-v227-impl-20261227
# 빌드(격리 트리, 빌드 후 스크립트 종료 시 삭제됨): sh $D/build.sh → tsc --noEmit + build.mjs
# 선동결 시험(수정 전/후)
node $OUT/tests/run-frozen-v227.mjs $OUT/tests/bundles/probe-v226.mjs $OUT/tests/frozen-spec-v2.json /tmp/pre.json pre
node $OUT/tests/run-frozen-v227.mjs $OUT/tests/bundles/probe-v227.mjs $OUT/tests/frozen-spec-v2.json /tmp/post.json post
# 전체 시험(격리 트리)
cd $D/dart/artifacts/api-server && NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs
# 하류 추적
DATABASE_URL="postgres://golden:golden@127.0.0.1:5432/golden" node $OUT/tests/downstream-trace-v227.mjs \
  $OUT/tests/bundles/downstream-v227.mjs $OUT/tests/bundles/service-v227.mjs /tmp/downstream.json
# 체크섬(비순환 — SHA256SUMS.txt 자신 제외)
cd $OUT && sha256sum -c SHA256SUMS.txt
```

## 9. 종료 상태
- `/workspace/.tmp/d03_v227_impl/` 삭제 완료(아래 §10 확인).
- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경 · 동결 산출물(`d03-v226-impl-20261227/`·`d03-v226-t3-kit-20261227/`·`d03-v819-*`·`dist-v225`·`dist-v226`) 해시 무변경.

## 10. 종료 확인(실측)

- `/workspace/.tmp/d03_v227_impl/` 삭제 완료(`ls /workspace/.tmp | grep d03_v227` → 0건).
- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경 · `git status --porcelain` 은 기존 untracked `BLOCKED.md`·`reports/` 뿐.
- 동결 산출물 체크섬 재검증: `d03-v226-impl-20261227/SHA256SUMS.txt` 전건 OK · `d03-v819-focused-verification-20261227/SHA256SUMS.txt` OK · `d03-v226-t3-kit-20261227/SHA256SUMS.txt` OK. `dist-v226.mjs` sha256 `249bc732…7bfcb7` 유지.
- 이 패키지 `SHA256SUMS.txt`(비순환, 34파일) `sha256sum -c` 전건 OK.
