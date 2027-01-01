# D-03 v2.2.8 (V228-A~H) 격리 구현·통합검증 보고서

- 작성: 2026-12-27 (Asia/Seoul) · 승인 `#173228` (`D-03 v8.22 §16`)
- 기준선: `v227` 동결 산출물 `dist-v227.mjs` sha256 `aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608` (무변경)
- 격리 작업 트리: `/workspace/.tmp/d03_v228_impl/dart` (종료 시 삭제 완료) · 제품 `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경
- 경계: 운영 DB·외부 API·GitHub 쓰기·실발송·Gemini·Codex 호출 0. 동결 v227 산출물·`frozen-v821-spec.json`·`frozen-spec*.json`·R3 원본·선동결 스펙 3종 무수정(지문 전후 동일).

## 1. 산출물 지문

| 파일 | sha256 | 비고 |
|---|---|---|
| `dist-v228.mjs` | `d6f54899723abaf9cd2fb802f7ab48ce5f519d5afe3a4216f54aead1b6436ea5` | 772,883 B · `dart-client.mjs` 빌드 산출 |
| `dist-v228-internal.mjs` | `0ae476d62032fd49d87a248c19573d05523244f1337521820cc46ed047027d0f` | 649,926 B · 내부 프로브(`expandTableRowsWithEvidence`·`internalDecisionsOf`·`resolveTargetAllocation`·`resolveIdentity`·`extractTargetRecipients`·`parseReportDocumentHtml/Zip` 등) |
| `v227-to-v228.patch` | `53328e09d990fe58f643b60d0a72897c7419efa189c08d6366a95578a77f46fc` | 17파일(신규 3: `allocation-evidence.ts`·`price-role-evidence.ts`·`test/d03-v228-structural-correction.test.mjs`, 수정 14) · 재구성 v227 트리에서 `git apply --check` 통과 |
| `bundles/downstream-v228.mjs` · `service-v228.mjs` · `public-projection-v228.mjs` · `inspector-model-v228.mjs` | `SHA256SUMS.txt` 참조 | V228-H 검증용 격리 번들(제품 `toPublicExtracted` 실제 함수 포함) |
| `results/*` | `SHA256SUMS.txt` 참조 | 시험·변이·검수기·회귀 결과 JSON/로그 |

비순환 체크섬: `SHA256SUMS.txt`(자기 자신 제외) — `sha256sum -c SHA256SUMS.txt` 전 항목 OK.

## 2. V228-A~G 구현 요약 (단일 통합자)

### V228-A 공통 그리드 근거 보존 — `artifacts/api-server/src/dart-bot/parse/tables.ts`
- 기존 `expandTableRows()` 재사용(신규 엔진 없음): 같은 코어(`expandTableRowsCore`)를 선택적 `expandTableRowsWithEvidence(tableHtml, {documentKey, tableStartOffset}, options?)` 로 확장. 기존 `expandTableRows` 소비자(`funds`·`treasury-bond`·`capital-ledger` 등) 동작 무변경.
- 셀마다 원본 물리 셀 신원을 부착: `sourceCellId = doc:<documentKey>:t<tableStartOffset>:r<physicalRow>:c<physicalColumn>`(표 번호·grid index 미사용), `documentKey`(원문 sha256 앞 16자), `tableStartOffset`/`cellStartOffset`(원문 UTF-16 코드 유닛 절대 오프셋, `<TD|TH|TE|TU` 태그 시작), `physicalRow/Column`, `logicalRow/Column`, `rowSpan/colSpan`, `inherited`, `inheritanceDirection(SELF/DOWN/RIGHT/DOWN+RIGHT)`, `anchorLogicalRow/Column`, `anchorSourceCellId`.
- GRID-08: 상한 ROWSPAN 50 · COLSPAN 30 유지(확대 금지). 초과·비정상(0·문자)은 무음 보정 없이 `rawRowSpan`/`rawColSpan`/`rowSpanClamped`/`colSpanClamped`/`spanAnomaly` 노출.
- 표 번호(`tableId`=토큰 순서)와 그리드 index(210 vs 222 등)를 직접 비교하지 않으며, 같은 문서 지문·UTF-16 좌표계 일관성을 주석·검증으로 고정.

### V228-B 금액 소유권 & 상태 이력 분리 — `parse/allocation-evidence.ts`(신규) · `parse/structured-readers.ts`
- 소유권 `INDIVIDUAL / GROUP_TOTAL / EVENT_TOTAL / UNKNOWN`: 같은 물리 금액 셀(`sourceCellId`)을 실제로 덮은 대상자 행 수·원본 셀 `rowSpan/colSpan`·열 역할·총액 행을 종합하는 `classifyAmountOwnership()` — `rowSpan > 1` 단독 판정 금지(완전 행 명시 빈칸 상속은 INDIVIDUAL).
- 그룹 총액은 첫 투자자 귀속·전개 행 복제 금지: GROUP_TOTAL/EVENT_TOTAL 덮인 행의 `investmentAmount`는 null, 금액 사실은 물리 셀 1회(`ownershipEvidence`)만 보존, `aggregateEvidenceTotal`은 물리 셀 합.
- 상태 이력 `TRANSACTION / STATE_SNAPSHOT / AMENDMENT / HISTORICAL_CHANGE / CONDITIONAL_SCENARIO / UNKNOWN` + 투영 `CURRENT / HISTORICAL_EVIDENCE / CONDITIONAL_EVIDENCE / UNKNOWN`(`classifyStateHistoryRole`·`projectionOfStateHistoryRole`). 과거 이력·조건부 시나리오는 현재 대상자·합계·대사에서 제외하고 `historicalEvidence`/`conditionalEvidence`로 별도 보존.
- 하이퍼코퍼레이션 20260513000874: 현재 공모 `7,700,000주 × 2,655원 = 20,443,500,000원` 유지. 표222(`제3자배정 유상증자 신주배정 대상자 변동내역`)는 이력 18행·고유 7명·물리 금액 셀 7개(GROUP_TOTAL 3: 370/370/350억 · INDIVIDUAL 4: 296/296/150/150억)로 분리 보존, 현재 대상자·subscribers 기여 0. `1,982억` 합산·대사 금지(개별 물리 셀 합 892억만 관측, 그룹 셀 합산 제외).

### V228-C 사건·증권·회차 범위 제한 — `parse/structured-context.ts` · `parse/price-role-evidence.ts`(신규) · `parse/target-allocation.ts` · `parse/document-attribution.ts`
- 현재 사건이 주식(지분증권·유상증자)만 다루면 사채 회차 표·본문 사채 명칭에서 회차를 끌어오지 않는다(제목·ACODE SEQ_NO 만). 채무증권 단독 문서(`isCurrentDebtOnly`/`targetSecurity=bond`)는 종전 유지 — 기간보고서·CB 문서 회차 회귀 0. 지분증권 일괄 null 금지(제목·SEQ_NO 명시 회차는 유지).
- 현재 공모 회차: 하이퍼코퍼레이션 `eventId …:EQUITY:no-round:CURRENT:…`(NOT_APPLICABLE), 표222 과거 사건 기여 0, `제15회차 CB` 미승계. 과거 제15회차·과거 CB 제2회(10,692원) 현재 승계 0.
- 가격 역할 근거(`extractPriceRoleEvidence`, 내부 전용): `PRIOR_CB_INITIAL_CONVERSION_PRICE`(과거 CB 최초 전환가) · `OFFER_PRICE_RANGE_LOW`(공모희망가 하단) · `CONDITIONAL_REFIXING_CONVERSION_PRICE`(조건부 리픽싱 반영 전환가) + `historicalCb {conversionPrice, round, convertibleShares}`. 문구·표 구조 규칙만 사용(회사·수치 하드코딩 없음). 원문에 `최저 조정가액` 어휘가 없으면 그 역할을 만들지 않는다.
- 대사 비비교: 표 메타 `temporalRole=HISTORICAL`·`fundingTemporalRole=CURRENT`, 표 eventId ≠ `fundingEventId` 인 경우 `reconciliation="not-comparable"`(사유 `historical-vs-current`/`different-event`)·`totalAmount=null`·`conflictKind=null`, 비율 미확정.
- 표제 분류 보강: 맨 첫 줄이 괄호 문서명 전체형 표제(`증권신고서(지분증권)` 등)이고 `[`·따옴표·타주체 표시가 없으면 다음 줄 날짜와 무관하게 문서 자신의 표제(`findOwnTitle`). `현재 공모`류 표제는 TRANSACTION.

### V228-D 신원 판정 생산자·소비자 한 단위 교정 — `structured-readers.ts`(생산)·`parse/structured-fields/funding.ts`(전달)·`parse/target-allocation.ts:resolveIdentity`(소비)
- 리더가 행마다 `identityProof:"PROVEN"` + `identityBasis`(이름 열·비라벨·데이터 행·행 상속 여부, 라벨-값 단독 경로는 `label-value-single-recipient`)를 생산 → `rowEvidence`/`identityEvidence` → `funding.ts` 가 `resolveTargetAllocation` 호출부에 `identityProof/identityBasis`·`ownership/groupSpan/sourceCellId/allocationEvidence`(NONE 시 HELD_OR_UNPROVEN)·`paymentDate` 를 전달 → `resolveIdentity()` 소비. 기본값만 UNPROVEN 으로 바꾸지 않고 정상 파이프라인 행은 근거와 함께 VALID 유지(정상정보 소실 0).
- 근거 없는 VALID: `identityProof` 미제공/미등록 → UNPROVEN·hold·`identity-unproven`(PRF-01), `allocationEvidence:"NONE"` → identity VALID·`HELD_OR_UNPROVEN`·`keep-identity-hold-amount`(PRF-02). `AL-03~09` 의존성 분리: 정상 문서는 리더 생산 근거로 VALID, 판정기 단독 호출은 엄격 기본(구 AL-04~09 기대와는 충돌 — §4).

### V228-E 중복·연속성 — `parse/table-role-boundary.ts` · `structured-readers.ts` · `target-allocation.ts`
- 미확정 사건·구획(빈 문자열·null)끼리 `same-fact` 수렴 금지: 모든 표에 확정 구획·사건 키가 있고 같을 때만 same-fact, 미확정은 `unresolved`(행 보존 `hold-duplicate`, 합계 근거 제외) — EVT-16·PRF-03·EVT-15(제13회차/제14회차 동일 제목 → unresolved·2행). 같은 이름·금액만으로 중복 제거 금지.
- 연속표 CONTINUE 는 **명시 연속 근거**(`same-section`·`page-continuation`·`continued-section`·`original-link`·`unit-declaration-row`)가 있을 때만. 모양 일치(열 수·이름형·숫자형)만으로는 UNRESOLVED(CONT-01N·CONT-08B). 표제 `(계속)`/`계속`/`이어서` 정규화 + `page-continuation`(CONT-01R2). 머리글 없는 표가 자신의 `(단위: …)` 선언 행을 앞에 두면 `unit-declaration-row` 로 CONTINUE(CONT-03 해소, 표 자신의 단위로 환산).
- 미확정 표 경유 시 직전 대상자 구획의 연속 근거를 끊는다(역할만 UNKNOWN, 식별자는 유지) — CONT-04(셋째 표 미승격, SEPARATE). 다른 각괄호 제목·다른 회차는 SEPARATE(CONT-01D·CONT-05).
- 다른 사건 명시 머리글 배정표(`다른 사건` 표제)는 `SEPARATE_EVENT` 범위로만 읽어 현재 대상자·합계에 미혼입(OWN-08). `현재/금번` 표제·회차 앵커가 있는 다른 사건 표는 자기 사건 식별자로 읽음(EVT-09·EVT-12·EVT-15). 그 외 SEPARATE 표(예: 같은 대상을 정식 명칭으로 다시 적은 `발행 대상자명` 표)는 계속 읽지 않음.

### V228-F 저장·공개 투영 & fallback 재산출 차단 — `dart-bot/service.ts` · `dart-bot/extracted-store-guards.ts` · `routes/public.ts` · `dart-bot/renderers/index.ts` · `artifacts/dart-admin/src/lib/inspector-model.ts`
- 내부 `CONFLICT/HELD`(그룹·사건 총액 포함) 금액은 **저장 예정 객체 단계에서** `investmentAmount=null` + 행 `amountStatus`(CONFLICT/HELD/GROUP_TOTAL/EVENT_TOTAL)로 투영, 원문 후보는 내부 키 `amountCandidates`(index·name·candidateAmount·amountStatus·ownership·reasonCodes)에 보존. 신원(이름)·주식수·독립 조달금액(예: 합성 5억 충돌 사례 `fundingAmount 1,000,000,000`)은 보존.
- 공개 변환(`toPublicExtracted`)은 내부 키 `amountCandidates`·`extractedDocumentId`·`recipientProjectionMarker` 만 제거하고 행 `amountStatus` 는 유지(보류 지위의 공개 투영). JSON 왕복 후에도 null+상태 유지.
- fallback 재산출 차단: (a) 텔레그램 렌더러의 단독 대상자 `조달 총액 자동 부여` 는 보류 행(`amountCandidates` 이름)에 적용 금지, (b) 웹 표시 모델 `recipientGroupsOf` 는 `investmentAmount` 키가 **명시적 null** 이면 `shares × issuePrice` 파생을 하지 않음(키 부재일 때만 폴백). 명시 금액 없음(ABSENT)과 충돌 보류(CONFLICT) 구분.
- 합성 5억 충돌 사례(명시 500,000,000 vs 주식수 1,000,000×발행가 1,000): 내부 판정 `held`/`CONFLICT` → 저장 `investmentAmount:null, amountStatus:"CONFLICT"` · `amountCandidates[0].candidateAmount=500,000,000` → JSON 왕복 동일 → 공개 API 동일(null+CONFLICT) → 웹 `amount:null, total:null, missing:1`(5억도 10억 파생도 미노출) → 요약 strict 성공, 요약·청크에 5억·10억 투자금액 미표기. 교정 검수기 판정: `consumedAndExcluded: true`, `reExposedAsConfirmed: false`.
- **공개 계약 영향(보고)**: 보류·충돌 행에만 `amountStatus` 조건부 필드가 `recipientDetails[]` 공개 행에 추가된다(정상 확정 행에는 없음). 저장 객체 내부 키 3종은 공개 API 에서 제거된다. 기존 공개형만으로 `consumedAndExcluded`(연결된 HELD/CONFLICT 소비)를 충족할 수 없어 최소 투영으로 추가했으며, 계약 변경 승인 여부는 별도 결정 사항으로 분리 보고한다(검수기 JC-03 같이 최상위 연결 상태 대안도 가능).

### V228-G 기존 오염 객체 병합 & 멱등성 — `service.ts`
- 내부 판정이 있는 문서(`sourceReadComplete !== false`)는 원문 판독 결과가 저장 대상자 배열의 **정본**: 증분 병합 대신 통째 대체 — 기존 오염 배열(10행·6항목)과 옛 금액이 남지 않음. 병합 결과 표식(`recipientProjectionMarker.mode="authoritative-replace"`) → `applyExtractedStoreGuards` 결과 `applied: ["recipients-authoritative-projection"]`(PRF-05A `mergeResultExplicit`).
- 다른 사건 문서(`extractedDocumentId` 상이)와 교차 병합 금지: 저장 객체를 새 사건 기준으로 전체 교체(이전 사건 배열·금액 미승계, PRF-06). 판정 없는 입력(직렬화 JSON·원문 불완전)은 종전 병합 계약 유지.
- 멱등성: `merge(merge(old, fresh), fresh) ≡ merge(old, fresh)` 실측(저장소 신규 시험 V228-G 항목 + PRF-05A/06).

## 3. V228-H 통합 검증 결과 (최종 dist `d6f5489…`)

| 그룹 | 결과 | 비고 |
|---|---|---|
| 선동결 `frozen-v228-spec` 8 | **8/8 PASS** | PRF-05A·05B·10B, CONT-01R·01R2·01N·01D·08B |
| 선동결 `bluemtec-v228-spec` 6 | **신규 5/5 PASS + R3-original 보존 기록** | 10,692/15,000/10,500 역할 증거·과거 CB 분리·양성 대조(8500/7650/3회) |
| 선동결 `GRID-01~08` | **8/8 PASS** | 원본 셀 신원·UTF-16 오프셋·상한 50/30·이상 표식 |
| `frozen-v821-spec` 34 | **31 PASS / 2 FAIL(문서화 충돌) / CONT-07 변이설계** | FAIL: CONT-01(모양-만 CONTINUE)·CONT-06(동일) — §4 |
| 기존 45시험(`frozen-spec-v2`) | **39 PASS / 6 FAIL(문서화 충돌)** | AL-04·05·06·07·09(PRF-01 엄격 신원)·TBL-01(PRF-05B 과거 표222 분리) |
| 전체 `node --test` | **1289 tests · 1228 pass · 59 fail · 2 skip** | v227 기준선 1280/1221/57/2 + 신규 저장소 시험 9 PASS. 신규 실패 2건 = v227 저장소 시험의 하이퍼코퍼레이션 7행 기대(§4) |
| `product115`(v221/222/223 저장소 시험) | **111P / 4F** — v227 과 동일 실패 집합(#70·#102·#114·#115) | 신규 0 |
| `indrev-v224-adv`(적대35) | **35/35 PASS** | v227 35/35 동일 |
| `v225-enhanced-eval`(강화38, internal 번들) | **38/38 PASS** | v227 38/38 동일 |
| `e224-integration`(40) | **39P / 1F(E224-P02)** | v227 동일 |
| `v223-enhanced-eval`(176) | **167P / 3F(V223-34·46·47) / 5obs** | v227 동일 |
| `indrev-v223-adv`(40) | **39P / 1F(IND223-25)** | v227 동일 |
| 코호트33(접수번호 고정 33문서) | **33/33 문서 · structured diff 0** (v227 대비) | 정상값 소실 0 |
| 코호트31 전이(감시 31항목) | **31/31 v227→v228 불변** | `results/cohort31-transition-v227-v228.json` |
| 골든63 기대값 시험 | **PASS** | v227 PASS 유지 |
| 골든63 스냅샷(필드별 해시) | 불일치 **88건 — v227 과 동일 집합(신규 0·소멸 0)** | 기존 드리프트 그대로 |
| 골든63 전체경로 diff(v227↔v228) | 63/63 관측 · 변경 문서 **1건(하이퍼코퍼레이션 76변경)** | 과거 표222 7행 제거(74 경로) + `subscribers`/`recipientTableRejected`(2) — PRF-05B 의도된 변경, 예상외 변경 0 |
| 하류 검수기 `downstream_verifier_v228.mjs` | `consumedAndExcluded:true` · `reExposedAsConfirmed:false` | 제품 `toPublicExtracted` 실제 import 호출, JSON 왕복·API·웹·요약·청크 |
| 요약 실패 3변형 strict(PRF-07) | 3/3 거부(`SUMMARY_ERROR`/빈 문자열/오류 문자열) + 정상 true | `messageChunks("")=[""]` naive 오인 확인 |
| 변이 31종(기존 19 + M228-01~12) | **31/31 killed(business-assertion FAIL) · 원복 31/31 · 복구 지문 일치** | 기준 dist `d6f5489…` = 최종 빌드 지문 |

- 최종 dist 와 내부 번들: 모든 시험·검수기·변이는 최종 `dist-v228.mjs`(`d6f5489…`)·`dist-v228-internal.mjs`(`0ae476d6…`)·최종 번들로 재실행한 결과다.
- 변이 19종 재배치: M11(`structured-readers.ts` 숫자 괄호 각주 제거)·M15(`structured-align.ts` 표지 단가 부분 문자열) 두 변이만 v2.2.8 소스 문자열 이동으로 같은 변이 의도를 재배치(다른 17종 원문 그대로 1회 일치).
- M228-12 변이 지점은 제품 `messageChunks`(빈 문자열 → `[]`)로 잡았다 — 사양의 "오류 문자열 청크 정상 성공 처리" 의도 중 제품이 소유한 청크 계약("빈 문자열도 길이 1 청크")을 깨는 변이이며, strict 판정 자체는 검수기 소유다(한계로 명시).
- M228-10 은 변이 시 격리 트리의 `dart-admin/src/lib/inspector-model.ts` 와 `routes/public.ts` 번들을 함께 재빌드해 검증했다.

## 4. EXPECTATION_CONFLICT — 원본 기대 무수정 보존(선동결 교정과 충돌)

| 원본 시험 | 원본 기대 | v228 실측 | 근거 |
|---|---|---|---|
| `frozen-v821` CONT-01 | 모양-만 CONTINUE · 2행 | UNRESOLVED · 1행 | EXT-V821-03 ↔ 동일 구조 입력 `CONT-01N`·`CONT-08B` 선동결(UNRESOLVED·1행)과 직접 충돌 |
| `frozen-v821` CONT-06 | CONTINUE · 2행 `[1e9, null]`(HELD) | UNRESOLVED · 1행 | CONT-01 과 같은 모양(머리글 없는 둘째 표, 명시 연속 신호 0) — 동일 규칙 적용. **선동결 `EXPECTATION_CONFLICT.md` 에 미기재 항목**(추가 기록 제안) |
| `frozen-spec-v2` AL-04/05/06/07/09 | identityProof 없는 판정기 입력 → `valid` | `hold`(UNPROVEN) · keptRows 0 | PRF-01 선동결("identityProof 미제공 VALID 승격 금지")과 직접 충돌. 파이프라인 문서는 리더가 PROVEN 생산으로 VALID 유지(정상정보 소실 0) |
| `frozen-spec-v2` TBL-01 | 하이퍼코퍼레이션 7행·금액 7개 | 0행(현재)·이력 18행 별도 | PRF-05B 선동결(표222 현재 기여 0, 과거 이력 분리)과 직접 충돌 |
| 저장소 `d03-v227-structural-correction.test.mjs` v227 A·D | 하이퍼코퍼레이션 7행·3항목 | 0행·이력 분리 | 위 TBL-01 과 같은 원인(2개 시험 실패로 전체 스위트 신규 실패 2건) |
| 해소된 원본 불일치 | CONT-03(단위 행)·CONT-04(미확정 경유) v227 FAIL | **v228 PASS** | `unit-declaration-row` 연속 근거·미확정 경유 시 직전 구간 끊기 |

## 5. 산출물 재현 명령

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
# 격리 트리(삭제됨) 재구성: v226 트리 + v227 patch + v227-to-v228.patch → tsc/build
node --experimental-strip-types --test test/*.test.mjs            # 전체 회귀(1289)
node tests/run-v228-suite.mjs --out results/v228-suite-result.json # 선동결 34+8+6+GRID8
node downstream_verifier_v228.mjs --pure bundles/downstream-v228.mjs --service bundles/service-v228.mjs \
  --public bundles/public-projection-v228.mjs --inspector bundles/inspector-model-v228.mjs --out results/verifier-v228-conflict.json
node tests/run-mutations-v228.mjs <api-server-tree> dist-v228.mjs results/mutations-v228.json
node tests/golden-diff-v228.mjs dist-v227.mjs dist-v228.mjs results/golden63-diff-v227-v228.json
```

## 6. 미검증·범위 밖 (명시)

- 실제 HTTP 라우트 응답·운영 DB 쓰기·실제 브라우저 렌더링·실발송은 검증하지 않았다 — 제품 함수(`toPublicExtracted`·`recipientGroupsOf`·`buildSummaryForDisclosure`) 인프로세스 호출까지가 증거다.
- Gemini·Codex·GitHub·외부 API 미접촉. `/workspace/dart` HEAD 무변경(untracked `BLOCKED.md`·`reports/` 는 기존 것, 이 작업이 만들지 않음).
- 전체 `node --test` 의 골든 코퍼스 파일은 컨테이너 메모리 한도 때문에 `NODE_OPTIONS="--max-old-space-size=1200 --max-semi-space-size=32"` 로 실행했다(기본 힙에서 SIGKILL 1회 발생 — 코드 회귀 아님, 메모리 한도).
- 공개 계약 영향(§2 V228-F) 의 승인 여부는 별도 결정 사항으로 남긴다.
- `EXPECTATION_CONFLICT.md` 에 CONT-06 미기재(§4) — 선동결 스펙 무수정 원칙에 따라 이 보고서에만 기록했다.
