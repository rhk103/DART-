# D-03 v2.2.8 선동결 보완 · 하류 검수기 교정 · 블루엠텍 분리 시험 · GRID/M228 스펙

- 작성: 2026-12-27 KST · 승인 `#173228` (`D-03 v8.22 §16`)
- 성격: **선동결 스펙·검수기·수정 전(v227) 기준선** 격리 산출물. 제품 구현 파일·동결 산출물·기존 시험 원본 무수정.
  운영 DB·외부 API·GitHub 쓰기·실발송·Gemini·Codex 호출 없음.
- 기준선: `v227` `dist-v227.mjs` sha256 `aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608` (735,201 B)
  · 내부 프로브 `dist-v227-internal.mjs` = `probe-v227.mjs` `bc02e862…921516`
  · 기존 `frozen-v821-spec.json` `39951e67a4c6534d7a0e9c994306fd61b33bce65e44ba1f9e5f71c102f68fc4c` (무수정)
  · `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` (무수정)

## 1. 산출물

| 파일 | 역할 |
|---|---|
| `frozen-v228-spec.json` | **EXT-V821-01~03 보완 선동결 8시험** — `PRF-05A`·`PRF-05B`·`PRF-10B`·`CONT-01R`·`CONT-01R2`·`CONT-01N`·`CONT-01D`·`CONT-08B` (구현 전 고정, `PRECOMMITTED`) |
| `EXPECTATION_CONFLICT.md` | 원본 기대 충돌 이력 — `PRF-05`(7행·3항목 정답 고정), `CONT-01`(모양-만 CONTINUE), `PRF-10`(산술 vs 업무 대사), `CONT-03·04`(기존 불일치 보존), `R3-original`(10,500 vs null) |
| `bluemtec-v228-spec.json` | **블루엠텍 분리 시험 6건** — `R3-original`(원본 보존 기록, 실패 이력) + `R3-current-projection`(null)·`R3-historical-cb`(10,692)·`R3-conditional-refixing`(10,500)·`R3-offering-price`(15,000)·`R3-positive-control`(현재 전환권 있는 CB 정상 대조) |
| `grid-and-mutation-v228-spec.json` | **GRID-01~08** (근거 보존 논리 그리드) + **M228-01~12** (신규 구조 변이 12종, 각 대응 업무 단언, 기존 변이 19 중복 매핑 — 중복 0건) |
| `downstream_verifier_v228.mjs` | **EXT-V821-04~05 하류 검수기 교정판** — `hasRootStatus`/`hasAnyRowStatus`/`hasAnyStatus`(OR) 분리 + 투자자·금액에 실제 연결된 `HELD`/`CONFLICT` 소비·합계 제외 판정 + 제품 `toPublicExtracted` 실제 import 호출 |
| `tests/downstream_verifier_v228.selftest.mjs` | 검수기 자체 단위시험 22건 (OR 매트릭스·거짓 음성·연결 소비·자동 재산출·제품 함수 import·요약 strict) |
| `pre-v228-baseline.json` | **v227 수정 전 기준선 실행 결과** — 신규 스펙 v227 실행(실패 근거), 원본 v821 관련 시험 v227 상태, 하류 검수기 v227 5억 충돌 측정, 지문 전후 대조 |
| `bundles/public-projection-v227.mjs` | 제품 `routes/public.ts` 실제 `toPublicExtracted` 격리 번들(원본 소스 `1d97d199…dbf9c7`, 인메모리 export 주입·미사용 import 스텁, **소스 파일 무수정**) |
| `bundles/inspector-model-v227.mjs` | dart-admin `src/lib/inspector-model.ts`(`recipientGroupsOf`) 격리 번들(원본 소스 `eb4620b2…3f60e`) |
| `scripts/` | 생성기(`make_frozen_v228_spec.py`·`make_bluemtec_v228_spec.py`·`make_grid_and_mutation_v228_spec.py`) · 번들 빌더(`build_public_projection_bundle.mjs`) · 기준선 실행기(`run_pre_v228_baseline.mjs`) |
| `evidence/downstream_verifier_v228_selftest.json` | 검수기 자체 단위시험 결과(22/22 PASS) |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외) — `sha256sum -c SHA256SUMS.txt` |

## 2. 선동결 스펙 관측 계약 (v228 구현 트랙이 이 이름으로 노출)

### 2.1 `frozen-v228-spec.json`

| ID | 관측 경로 (v228 내부 프로브 번들) | 기대 핵심 |
|---|---|---|
| `PRF-05A` | `downstream-v228.mjs`·`service-v228.mjs`: `applyParsedStructuredToExtracted(오염객체, v227출력) → applyExtractedStoreGuards` | 병합 7행·3항목, 오염 잔존 0, 옛 금액 교체, `clearedRecipients===true`/`applied` 표식/`contaminationResidual` 등 **병합 결과 명시** |
| `PRF-05B` | `parseDocumentZip`→`parseReportDocumentHtml`→`internalDecisionsOf(structured)`; 과거 이력 컨테이너 `historicalEvidence`(또는 `historicalAllocations`·`recipientAllocation.historicalEvidence`): `{ rows:[{recipientName,shares,amountKRW,ownership,sourceCellId,temporalRole,eventId}], rowCount, uniqueRecipients, physicalAmountCells, ownershipCounts }` | 현재 20,443,500,000·2,655·7,700,000 유지; 표222 현재 기여 0; 이력 18행·고유 7·물리 금액 7·GROUP_TOTAL 3/INDIVIDUAL 4; 회차 `NOT_APPLICABLE`(no-round) |
| `PRF-10B` | `resolveTargetAllocation({rows, tables, fundingAmount, documentText, fundingEventId, fundingTemporalRole})` | `reconciliation` ∈ `not-comparable`/`NOT_COMPARABLE` 류(≠ match/mismatch) + 비교 불가 원인 코드 + 비율 미확정 |
| `CONT-01R` | `extractTargetRecipients(html).tableBoundaryLog[1]` | CONTINUE·2행 `[1e9,2e9]` · `continuationEvidence` 에 `same-section` 류 명시 연속 토큰 |
| `CONT-01R2` | 동 | `(계속)` 페이지 연속 표제 → CONTINUE·2행 · `page-continuation` 류 토큰 |
| `CONT-01N` | 동 | 연속 신호 없는 동일 모양 → `UNRESOLVED`/`SEPARATE`·1행(승격 금지) |
| `CONT-01D` | 동 | 다른 사건 표제 → `SEPARATE`/`UNRESOLVED`·1행·eventId 상이 |
| `CONT-08B` | 동 | `구분` 대신 데이터형 이름이어도 근거 없으면 `UNRESOLVED`/`SEPARATE`·1행 |

### 2.2 `bluemtec-v228-spec.json`

| ID | 입력 | 기대 |
|---|---|---|
| `R3-original` | 기존 manifest R3 기대(10,500)·795 B fixture·repro 시험 | **무수정 보존 기록** · v227 실패 이력 유지(합격 기준 아님) |
| `R3-current-projection` | 795 B fixture | `conversionPrice: null`, `lowestAdjustmentPrice: null`, 결정 value null |
| `R3-historical-cb` | 보존 원문 사실의 합성 재현(표지 28~31행 `1,400,000` 단위 없음·기발행 CB 현황·미상환 전환사채 표 2회차) | `conversionPrice: null` · 현재 `issueRound` 이 `2회` 아님 · `10692 → PRIOR_CB_INITIAL_CONVERSION_PRICE` 역할 증거 · 과거 CB(10,692·2회차·280,583주) 분리 보존 |
| `R3-conditional-refixing` | + 4335 문단(`15,000원 기준 리픽싱 반영 전환가액 10,500원`) | `conversionPrice: null`·`lowestAdjustmentPrice: null` · `10500 → CONDITIONAL_REFIXING_CONVERSION_PRICE` · 최저조정가액 승격 금지 |
| `R3-offering-price` | 공모개황 표 + 공모희망가액 `15,000원 ~ 19,000원` 문장 | `fundingAmount 21,000,000,000` · `conversionPrice/lowestAdjustmentPrice null` · `15000 → OFFER_PRICE_RANGE_LOW` |
| `R3-positive-control` | 현재 증권이 제3회 전환사채(전환권 있음)인 합성 문서 | `conversionPrice 8,500`·`lowestAdjustmentPrice 7,650`·`issueRound "3회"`·`fundingAmount 5,000,000,000`·결정 `resolved` |

### 2.3 `grid-and-mutation-v228-spec.json` (GRID)

- 관측 API: v228 내부 프로브가 `expandTableRowsWithEvidence(tableHtml, { documentKey, tableStartOffset }, options?)` 를 export.
  반환은 `TableEvidenceCell[][]`(근거 부착 셀 행렬) 또는 `{rows, evidence}` 모두 허용(러너가 정규화).
- 좌표계: **UTF-16 코드 유닛 절대 오프셋**(JS 문자열 인덱스, 원문 문서 문자열 시작 기준, 태그 제거·정규화 전).
  `tableStartOffset` = 원문의 `<TABLE` 시작 인덱스, `cellStartOffset` = 원문 셀 태그 `<TD|TH|TE|TU` 시작 인덱스.
- 필수 셀 근거 필드: `sourceCellId`, `tableStartOffset`, `cellStartOffset`, `physicalRow`, `physicalColumn`, `logicalRow`, `logicalColumn`, `rowSpan`, `colSpan`, `inherited`(권장 `inheritanceDirection`, `anchorSourceCellId`).
- `GRID-08` 상한: 기존 상한 **ROWSPAN 50 · COLSPAN 30 유지(확대 금지)**. 51/31 초과·비정상(0·문자)은 **raw 값 노출 + 이상 표식**(`rawRowSpan`/`rawColSpan`/`rowSpanClamped`/`colSpanClamped`/`spanAnomaly` 또는 동등 별칭) 필수 — 무음 잘림 금지.

### 2.4 M228-01~12 — 각 변이의 대응 업무 단언(빌드 오류 제외)

| 변이 | 대응 업무 단언 |
|---|---|
| `M228-01` 원본 셀 신원 제거 | `GRID-01`·`GRID-02`·`GRID-05` |
| `M228-02` 공유 금액 첫 개인 귀속 | `OWN-01`·`OWN-03`·`PRF-05B` |
| `M228-03` 공유 금액 전 논리 행 복제 | `OWN-01`·`OWN-03`·`PRF-05B`·`GRID-04` |
| `M228-04` 과거 이력 현재 사건 승격 | `EVT-09`·`EVT-10`·`EVT-12`·`PRF-05B` |
| `M228-05` 문서 전체 회차 검색 fallback 복원 | `PRF-05B`·`EVT-11`·`R3-historical-cb` |
| `M228-06` identityProof 미제공 VALID 복원 | `PRF-01` |
| `M228-07` 미확정 사건끼리 동일성 확정 | `PRF-03`·`EVT-16`·`EVT-15` |
| `M228-08` 연속표 판정 근거 제거(모양-만 CONTINUE) | `CONT-01N`·`CONT-08B` |
| `M228-09` HELD 금액 저장 확정 허용 | `PRF-04`·`downstream_verifier_v228` 5억 충돌 |
| `M228-10` 보류 금액 하류 자동 재산출 | `PRF-04`·`downstream_verifier_v228` 5억 충돌 |
| `M228-11` 다른 사건 증분 병합 허용 | `PRF-06`·`PRF-05A` |
| `M228-12` 오류 문자열 청크 정상 성공 처리 | `PRF-07` |

- 기존 변이 19(`M1`~`M18`·`M9C`)와의 동일 변이 **0건** — 각 항목의 `duplicateMapping.related` 에 관련 변이와 "중복 아님" 사유를 기록.
- 검출 기준: 목표 업무 단언 **FAIL(business-assertion)** 만 killed 인정. 빌드 오류·실행 오류·타임아웃은 제외(`buildFailed` 별도 기록). 변이별 원복 파일 sha256·재빌드 dist sha256 대조 필수.

## 3. 하류 검수기 교정 (`downstream_verifier_v228.mjs`)

1. **EXT-V821-04** — `inspectAmountEvidence(root, rows)`:
   `hasRootStatus`, `hasAnyRowStatus`, `hasAnyStatus = hasRootStatus || hasAnyRowStatus`.
   구 `hasAnyAmountStatusField = root && row` 식은 `oldHasAnyAmountStatusField` 로 보존(반례 시험 전용).
   상태 키 정규식 `/status|conflict|held|confidence|amountState/i`.
   별도 판정 `judgeHeldAmountConsumption({apiExtracted, apiProjected, web, summary, target})`:
   - `linkedStatusPresent`: 해당 투자자 행의 상태 값이 `HELD|CONFLICT` 이거나, 최상위 상태가 **투자자 이름·금액을 실제로 가리킬 때만** 연결 인정(임의 최상위 status 는 소비 아님).
   - `survivesApiProjection`: 제품 공개변환 후에도 상태/보류 표식이 살아있는가.
   - `webExcludesDisputedAmount`: 웹 표시 모델(`recipientGroupsOf`)이 보류 금액(예: 5억)도, 주식수×발행가 자동 재산출 금액(10억)도 확정 값으로 노출하지 않는가.
   - `consumedAndExcluded = linkedStatusPresent && survivesApiProjection && webExcludesDisputedAmount`.
2. **EXT-V821-05** — API 공개변환 규칙 복제 제거. `apiProject(extracted)` 는 `bundles/public-projection-v227.mjs` 의 실제 제품 `toPublicExtracted` 를 호출한다.
   번들은 제품 원본 `src/routes/public.ts`(sha `1d97d199…dbf9c7`)를 **읽기 전용**으로 esbuild 인메모리 빌드하며, export 만 주입한다(파일 무수정, 함수가 쓰지 않는 import 는 스텁).
3. 경계: **실제 HTTP 라우트/DB 응답과 실제 브라우저 렌더링은 미검증** — 제품 함수 인프로세스 호출까지가 증거다(결과 JSON `boundaries`).

실행:
```sh
export PATH=/workspace/.tools/node22/bin:$PATH
cd /workspace/downloads/d03-v228-spec-and-verifier-20261227
node tests/downstream_verifier_v228.selftest.mjs                       # 22/22 PASS
node downstream_verifier_v228.mjs --out evidence/verifier-v227-conflict.json
```

## 4. 재현

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
cd /workspace/downloads/d03-v228-spec-and-verifier-20261227

# 스펙 재생성(동일 바이트 — frozenAt 고정)
python3 scripts/make_frozen_v228_spec.py
python3 scripts/make_bluemtec_v228_spec.py
python3 scripts/make_grid_and_mutation_v228_spec.py

# 격리 번들 재빌드(제품 소스 무수정)
node scripts/build_public_projection_bundle.mjs \
  /workspace/dart/artifacts/api-server/src/routes/public.ts bundles/public-projection-v227.mjs
(cd /workspace/dart/artifacts/dart-admin && \
 /workspace/dart/artifacts/api-server/node_modules/.bin/esbuild src/lib/inspector-model.ts \
   --bundle --format=esm --platform=node --alias:@=./src \
   --outfile=/workspace/downloads/d03-v228-spec-and-verifier-20261227/bundles/inspector-model-v227.mjs)

# v227 수정 전 기준선
node tests/downstream_verifier_v228.selftest.mjs
node scripts/run_pre_v228_baseline.mjs

# v228 후보 재실행 — 번들 경로만 환경변수로 바꾼다(스펙 기대 불변)
# D03_PURE_BUNDLE=... D03_SERVICE_BUNDLE=... D03_PROBE_BUNDLE=... node scripts/run_pre_v228_baseline.mjs out.json
```

## 5. v227 기준선 결과 요약 (`pre-v228-baseline.json`)

- `frozen-v228-spec.json` 8시험: **PASS 2 / FAIL 6** — FAIL `PRF-05A`·`PRF-05B`·`PRF-10B`·`CONT-01R2`·`CONT-01N`·`CONT-08B`; PASS `CONT-01R`·`CONT-01D`(긍정/별도사건 대조).
- `bluemtec-v228-spec.json`: PASS 2 (`R3-current-projection`·`R3-positive-control`) / FAIL 3 (`R3-historical-cb` — v227 `issueRound "2회"` 누출·역할 증거 없음, `R3-conditional-refixing` — 역할 증거 없음, `R3-offering-price` — 역할 증거 없음) / `R3-original` 보존 기록.
- 원본 v821 관련: `PRF-10` PASS(산술), `CONT-01` v227 PASS(원본 기대)·충돌 기록, `CONT-03`·`CONT-04` v227 FAIL(기존 불일치 보존), `CONT-08` PASS, `PRF-05` FAIL, `CONT-07` 변이 설계(미실행).
- `GRID-01~08`: v227 프로브에 `expandTableRowsWithEvidence` 없음 → `API_UNAVAILABLE`(수정 전 구조 부재 근거). `M228-01~12`: 이 트랙 범위 밖(스펙 고정만).
- 하류 검수기 교정판 v227 5억 충돌: 내부 `held/CONFLICT` 판정 → 저장 전 판정 유실 → API `hasAnyStatus false`·`linkedStatusPresent false`·`consumedAndExcluded false` → **재노출 재현 유지**. 자체 단위시험 22/22 PASS.
