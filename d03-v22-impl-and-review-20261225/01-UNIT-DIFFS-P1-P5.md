# 01 — 단위별 변경(diff)과 근거 (P1~P5)

기준: `v2.1 iso src` → `v2.2 iso src` (`diffs/v21-to-v22.diff`, +379 / −117줄)

## 파일별 변경 규모

| 파일 | +/− | 단위 |
|---|---|---|
| `parse/document-attribution.ts` | +133 / −33 | P1 |
| `parse/pricing-discount.ts` | +75 / −4 | P1·P2 |
| `dart-client.ts` | +37 / −24 | P4 |
| `parse/structured-align.ts` | +33 / −5 | P1(CE-14)·P4 |
| `capital-actions.ts` | +28 / −22 | P2·P4 |
| `parse/structured-fields/funding.ts` | +28 / −11 | P3 |
| `parse/structured-assemble.ts` | +14 / −9 | P3·P4 |
| `parse/structured-fields/issuance.ts` | +11 / −3 | P3 |
| `parse/structured-readers.ts` | +11 / −3 | P2·P3 |
| `parse/structured-fields/conversion.ts` | +9 / −3 | P3 |

---

## P1 — 문서·금융사건 귀속 / 후보 적격성

### `document-attribution.ts`
- `AttributionZone` 에 `"Z90-U"`, `"Z90-C"` 추가.
- `HEADING_TOKEN_RE` 확장: `증권신고서(…)`, `(유상|무상|유무상)증자 결정`, `합병/분할/타법인주식/영업양수도/주식교환/감자/출자/신주발행 결정`.
- 신규 `headingEventType()`, `isFullDocumentTitleForm()`, `FULL_DOCUMENT_TITLE_RE`.
- `parseHeadingUnit(lines, index, hostShareCurrent, ownTitle, hostEventType)`:
  - 표 행 표제 인식(첫 셀 표제 + 날짜 셀), 꼬리 `(정정)`·`(참고)`, 날짜 앞 라벨.
  - 표제 유형 ≠ 호스트 사건(unknown·mixed 제외) → `other_event_disclosure_title`(인용).
- `findCitationSpanEnd` → `{endLine, atLimit, companionAt}` 반환. 내부 짧은 결정형 소제목은 종료 아님(IR-05). 전체 문서명형 동반표제는 종료 + `companionAt` 기록.
- `detectForbiddenSpans`: `atLimit` 이면 복귀 근거(R1 새 인용 표제 / R2 호스트 서술) 전까지 `Z90-U`, `companionAt` 이면 경계까지 `Z90-C` 스팬 생성. `hostEventType` 전달(혼재 표지 2차 패스는 `mixed`).
- `isExcludedLine()` 신설 → `lineInSpan(…, "Z90-2")` 소비처 전부 대체(Z90-2·Z90-U·Z90-C 제외). `citationLineIndexes`·`buildCurrentScopeHtml` 도 3구역 제외.
- `coverSecuritiesCore`: 회차 앞 회사명 한 토큰 제거(IR-09).
- `hasCurrentExactRightsStructure` 에서 `증자전 발행주식총수` 제거(IR-10).

### `pricing-discount.ts`
- `rejectionOf`: `Z90-U` / `Z90-C` → undetermined 사유 반환.
- Z08 `pushValue`·Z03 표 행·Z02 문장: 위 두 구역이면 `kind: "undetermined"` 후보로(값 null, zone Z90-U/Z90-C, `signExplicit: signOf(raw)`).
- `isIncompleteDuplicateOf`: common 라벨 + 명시 부호 같은 값 중복 인정(IR-26), 0% 단위 생략 중복 인정(IR-17), magnitude 절댓값 버그 수정.
- `qualifierContextOf()` 신설: 같은 절 + 앞 번호 절 제목(표 행 제외) + 각주 참조. `OTHER_SECURITY_ABBREV`(CB·BW·EB·RCPS·CPS). → IR-12·13·14, CE-05·06.

### `structured-align.ts`
- `alignStructuredFields`: `coverSaysProspectus` 경로에서 `buildCurrentScopeText(attribution)` 을 `alignProspectusBondTerms` 에 전달(CE-14·IR-23).

## P2 — 표 구조·역할·숫자 토큰

- `structured-readers.ts::lastConsistentBondRowTerms`: 사채 조건 라벨 없는 행 배제(10-A-3).
- `capital-actions.ts::parseMergerAdjustmentRows`: 숫자 토큰 업무 자료형 필터(선행 0·%·날짜 제외), 비율 앵커 필수, 사채 종목 표기 필수, 가격/주식수 정수 범위 확인.
- `structured-readers.ts::convertibleShareCandidates`: 라벨 한 칸형 `(전환|행사|교환)에 따라 … 발행할 주식의 수 | 값` 허용(CE-V2-06), 일반 `발행할 주식수` 표 오인 방지.

## P3 — 금융정보 선택·파생·통화·옵션

- `structured-fields/funding.ts`: `readFundsPurpose`·`readFundingCandidates` 가 `state.currentDocumentText ?? documentText` 로 동작(과거 인용 Z90-2 등 제외). `lastTextNumber`(전문 클로저) → 구역 기반 `scopedLastTextNumber`. `bondFundingAmount`은 구역에서 직접 마지막 매치.
- `structured-fields/issuance.ts`: `firstIssueShares` 를 구역 텍스트에서만 읽음(CE-13).
- `structured-fields/conversion.ts`: `documentText.includes(formatted)` → `scopeText.includes(formatted)`(CE-13-HOSTGENUINE 보존). 문장 폴백 `전환/행사/교환가액은 X원` 에서 리픽싱·최대 시나리오 문장 배제(10-A-3).
- `structured-assemble.ts`: `classifyOptionSections`·콜옵션 한도율·최대금액·지정당사자·풋옵션·교환대상 주식수 판정을 `currentDocumentText` 로 한정(EXT-V2-03·CE-V2-01·CE-12).

## P4 — 후처리·미확정 복구·지정 형제

- `capital-actions.ts::parseMergerAdjustmentRows` 전면 교체: 발행회사 자신의 `[합병에 따른 전환조건 …]` 대괄호 절 필수, 각주 컷은 `(?:^|\s)주\d?)`( 법인격 `(주)` 제외), `제N회` 블록 + 사채 종목 + 5숫자(비율 앵커)만.
- `dart-client.ts` 합병보정 후처리: broad 정규식 게이트 제거 → `rows.length>0` 일 때만. 회차 상세 식별자(`317-1`) 보존 비교, 일치 행 **정확히 1개**만 적용, `rows[0]` 폴백 제거. `correctionTableItems[].after` 덮어쓰기 제거.
- `structured-align.ts::normalizeRoundConsistency`: 최종 구조에서 issueRound ↔ exactIssuanceName, treasuryBondAcquisition.issueRound ↔ bondName 정합; 불일치 시 이름만 해제.
- `structured-assemble.ts`: `withdrawalReason` 은 철회 표제·문장이 있을 때만 기록.

## P5 — 검증·산출물
- `results/harness-v22-run.json`, `results/harness-v21-baseline-run.json`
- `results/v41-positive-controls.json`, `results/ext-v2-e02-ce14-contrast-matrix.json`
- `results/cohort33-v22.jsonl`, `results/cohort33-v21extra.jsonl`, `results/cohort33-v21-to-v22-{core,extra}.txt`
- `logs/{build,tsc,full-node-test,d03-targeted-tests,golden-corpus}.log`, `logs/fail-names-v2{1,2}.txt`
- `tests/cohort33_v22_one.mjs|_run.sh`, `tests/cohort33_v21extra_one.mjs|_run.sh`
- `02-SELF-REVIEW-SAFETY-CLASSIFICATION.md`, `03-TRANSITION-TABLE-v21-v22.md`, `MANIFEST.md`
