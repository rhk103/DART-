# D-03 P2-R6-A — ZE-01~18 반례 계약 · 교정 전후 실측 매핑

- 기준선: 제품 HEAD `2d06f523` + `cumulative-r5-from-head.patch`(`9dd8e96f…`) = R5-G (격리 트리 커밋 `680ffc8`)
- 시험 파일: `artifacts/api-server/test/d03-r6a-finance-identity-ze.test.mjs` (신규, 18 테스트)
- 사전 재현: `results/pre-fix-ze.json`, `logs/pre-fix-ze.tap` — R5-G 트리에서 동일 시험 파일 실행 **3 PASS / 15 FAIL**
- 사후 검증: `results/post-fix-ze.json`, `logs/post-fix-ze.tap` — **18/18 PASS**
- 외부 감사 근거: `downloads/d03-v836-audit-reply-20261229.txt` §5.2~§5.5(EXT-R5-02~05), §6.3(ZE-01~18)

교정 전 기준선(R5-G) 실패는 모두 실제 제품 판독기 `parseReportDocumentHtml`/`analyzeDocumentSemantics`의
구조화 값 또는 귀속 기록에서 직접 관찰한 값이다(시험 하네스 조작 없음).

| ID | 입력(불변 반례) | 교정 전 실측(R5-G) | 교정 후 기대·실측 | 방어선(코드) |
|---|---|---|---|---|
| ZE-01 | 두 정정표·**동일 표 내부 좌표 r1c3**·보통주 1,000,000 / 우선주 300,000·같은 납입일 | `newShares=1,000,000`(우선주 300,000 소실, `cellRef` 단독 중복 제거) / 물리 신원 필드 없음 | `newShares=1,300,000`, 두 셀 모두 `documentRef\|tableRef\|anchorRow=1\|anchorColumn=3` 로 구분 | `table-event-attribution.ts` L341~356(신원 필드), `financial-fact-identity.ts` L42 `physicalCellKey`·L147 `aggregateNewShares`(물리 중복 제거→주식 종류별 합산) |
| ZE-02 | ZE-01 표 순서 교환 | `newShares=1,000,000`(순서 따라 값 달라짐) | 전후 동일 `1,300,000`·판정·종류별 근거 집합 동일 | 위와 같음(정렬 없는 집합 합산) |
| ZE-03 | 같은 사건(같은 납입일)·같은 주식 종류·같은 값 1,000,000을 **다른 좌표(r1c3·r2c3)** 에 반복 | `newShares=2,000,000`(중복 합산) | `newShares=1,000,000`, 두 셀 모두 보존·1건 `REPEATED_EVIDENCE`·1건 `COMPONENT` | `aggregateNewShares` L147~196(주식 종류 키 그룹·동일 값 반복 통합), `annotateAggregationRoles` L267 |
| ZE-04 | 정정표 복제 + **빈 행** 추가(좌표 이동) | 빈 행 없는 복제표와 결과 불일치(2,000,000 vs 1,000,000) | 세 경우 모두 `1,000,000`·두 표 CURRENT_EVENT·CONFIRMED | `correctionEventFacts` 빈 행 skip(기존) + ZE-03 업무 사실 단위 통합(좌표 이동 무영향) |
| ZE-05 | 같은 사건의 서로 다른 정상 구성요소(보통주 1,000,000 + 우선주 300,000, **상이한 좌표**) | `aggregationRole`/`eventGroupRef` 근거 없음(합산 자체는 1,300,000) | `1,300,000`, 두 셀 `COMPONENT`·같은 `eventGroupRef` | `shareClassOf` L72, `aggregateNewShares`(종류별 독립 구성요소 합산) |
| ZE-06 | 독립 사건 A/B(다른 납입일·다른 절 3./4.) **동일 좌표** | `newShares=1,000,000`(B 소실·혼입), `fundingAmount=2,000,000,000`(A만), 사건 그룹 참조 없음 | 귀속 2건 모두 보존(1,000,000 / 2,000,000), `newShares·issuePrice·fundingAmount` 모두 null(문서 단위 보류). **같은 값이어도 다른 납입일이면 보류** | `eventGroupRef`(table-event-attribution L319·1387·1425), `aggregateNewShares`·`aggregateFunding` 다중 사건 그룹 보류, `structured-assemble.ts` L120~139 가격 게이트 |
| ZE-07 | 독립 사건 A/B **상이한 좌표** | `newShares=3,000,000`(전역 합산), `fundingAmount=8,000,000,000` | `newShares=null`, `fundingAmount=null`, 사건별 근거 보존 | 위와 같음 |
| ZE-08 | `C1C2-01` 정확한 입력(절 3./4. 각 정상 표)의 **실제 최종 필드** | `newShares=1,000,000`, `fundingAmount=2,000,000,000`(첫 표만), `issuePrice=null` | 두 표 CURRENT_EVENT·CONFIRMED·사건 그룹 분리, 각 절 정정 후 근거 보존, `newShares·issuePrice·fundingAmount` 모두 null(보류) | 위와 같음 — 복수 확정 사건의 문서 단위 단일 필드 선택 불가 시 보류 계약 |
| ZE-09 | 한 표만 산술 정합(1,000,000×2,000=2,000,000,000)·다른 표는 주식수 1,000,000 하나 일치 | 두 표 모두 CURRENT_EVENT·CONFIRMED, `newShares=1,000,000` | 두 표 모두 UNATTRIBUTED·EXCLUDED·`numeric-only-identity-unproven`, 값 모두 null | `compareEventIdentity` L897~900(단일 수치=`COMPATIBLE_BUT_UNPROVEN`, `corroboratedShares` 미사용), L1002 클러스터 포함·L1044 미입증 사유 |
| ZE-10 | 주식 수·가격 동일, 납입일 충돌(2026-03-15 vs 2026-09-15) | **PASS(교정 전 이미 차단)** — 두 표 UNATTRIBUTED·`contradiction-inside-event-group` | PASS 유지 | 기존 방어선: `compareEventIdentity` 충돌 우선(`DIFFERENT_EVENT_PROVEN`) + C1 충돌 쌍 `c1GroupDecision`(L1395~1400). 예방 코드 추가 없음 |
| ZE-11 | 같은 표·같은 용도 라벨 `운영자금(원)` 상충 금액 2,000,000,000 / 6,000,000,000 | `fundingAmount=2,000,000,000`(첫 값 자동 선택) | `fundingAmount=null`(보류), 두 근거 셀·`componentRef` 보존·`aggregationRole=UNKNOWN` | `financial-fact-identity.ts` L197 `aggregateFunding`(용도·통화 키 값 집합 >1 → held-conflict), `funding.ts` L224~236·L321 보류 시 텍스트 폴백 차단 |
| ZE-12 | 서로 다른 용도(운영자금·시설자금)에 같은 금액 1,000,000,000 | **PASS(교정 전 이미 2,000,000,000)** | PASS 유지(2,000,000,000) | 기존 방어선: 라벨이 다르면 별도 키(기존 `byLabel`, 새 `fundingComponentKey`=`용도\|통화` L82). 예방 코드 추가 없음 |
| ZE-13 | 직접 총액(`자금조달 총액(원)` 3,000,000,000)과 세부(1B+2B) 동시 | **PASS(교정 전 이미 3,000,000,000)** | PASS 유지(총액 1회, 6B 이중 합산 없음), 총액 `FUNDING_AMOUNT`·세부 `USE_OF_FUNDS_AMOUNT` 분리 보존 | 기존 방어선: 총액 우선(`totalEvidence`→새 `aggregateFunding` totals 분기 L213~231, 구성요소 미합산) |
| ZE-14 | `운영자금(원)` 1,000,000,000 + `운영자금(USD)` 1,000,000,000 | `fundingAmount=1,000,000,000`(첫 통화만 선택, 통화 혼합) | `fundingAmount=null`(보류), KRW·USD 셀 모두 보존·`componentRef` 분리 | `aggregateFunding` 통화 집합 >1 → `held-other-currency` |
| ZE-15 | `운영자금(백만원)` 2,000 + `시설자금(천원)` 1,000,000 (+ `총액(천원)` 3,000,000) | `fundingAmount=1,002,000`(단위 미환산 + 정렬 단계 덮어쓰기) | `fundingAmount=3,000,000,000`·원문 `rawValue`·`unit` 보존·총액 천원도 3B | `fundingUnitFactor` L90·`normalizedFundingValue`, `structured-assemble.ts` L879 집계 잠금(`markFinancialAggregationLock`), `structured-align.ts` L439~444 잠금 시 텍스트 보정 금지 |
| ZE-16 | 정정 후 공란이 `-`인 표 A + 같은 사건 표 B의 유효값(주식수·발행가·운영자금) | `newShares=1,000,000`, `issuePrice=2,000`(B 값으로 공란 보완), `fundingAmount=null` | `newShares·issuePrice·fundingAmount` 모두 null, A의 `afterMissing` 3건·B의 근거 보존 | `aggregateNewShares` L152~163(같은 주식 종류 공란-유효값 충돌 보류), `structured-assemble.ts` L131 ISSUE_PRICE 같은 종류 공란 게이트, `aggregateFunding` 공란 보류 |
| ZE-17 | 가격 전용 후보 표(PRICE_CONFLICT_ONLY)의 **비고 9,999** — 앵커 정상 가격 2,000 | `issuePrice=null`(비고 9,999 가 가격 후보로 경합 → 부당 보류) | `issuePrice=2,000`(정상 가격 유지), 비고 9,999 는 금융 셀 근거 아님 | `price-evidence.ts` L256 `REMARK_HEADER_RE`·L352·L377~393 비고 열 제외(귀속 계층과 동일 규칙) |
| ZE-18 | 저장→재수집→정정(보통주 1,000,000 + 우선주 300,000 두 표·같은 납입일)→메시지 | `newShares=900,000`(정렬 단계 텍스트 보정이 우선주 합산값을 1표 값으로 덮음) | 저장·재수집 `newShares=1,300,000`·`issuePrice=1,500`·`fundingAmount=1,950,000,000`·근거 귀속 5셀 동일 유지, 요약/메시지 정정 후 값만 노출 | 집계 잠금(`structured-align.ts` L439~444), 사건 그룹·물리 신원 유지, `conversion.ts` L494~496 확정 셀 있으면 텍스트 폴백 금지 |

## 재현되지 않은 항목(교정 전 이미 PASS)의 방어 근거

- **ZE-10**: 사건 참조(납입일) 값 불일치는 `compareEventIdentity`의 충돌 분기(`DIFFERENT_EVENT_PROVEN`)가 수치 일치보다 먼저 판정하고,
  같은 절 그룹에서 충돌 쌍은 `c1GroupDecision`이 `contradiction-inside-event-group`으로 양쪽을 UNATTRIBUTED 처리한다(기존 코드 유지).
- **ZE-12**: 용도가 다르면 라벨/업무 키가 달라 같은 금액이라도 각각 구성요소로 세어진다(기존 `byLabel` Map의 서로 다른 키, 새 규칙은 `용도|통화` 키 L82).
- **ZE-13**: `FUNDING_AMOUNT`(직접 총액)가 있으면 `USE_OF_FUNDS_AMOUNT`(세부) 합을 더하지 않고 총액만 확정한다(기존 `totalEvidence` 우선, 새 `aggregateFunding` totals 분기).
  세 항목 모두 예방용 대규모 코드는 추가하지 않았고, 위 기존 방어선을 새 계약(ZE-11·14·15 등)으로 흔들리지 않게 유지하는 데 그쳤다.

## 경계적 판단(보고서 §6과 함께)

- **C1C2-06 유지**: 같은 정정사항 절 안에서 보완표가 기준 표 정체성 사실의 **부분집합을 같은 값으로 반복**하는 경우만
  `isSubordinateSupplement`(L926)로 같은 사건 종속을 인정한다(구역=절 식별자 근거). 새 사실을 더한 표(C1C2-04·R4-04-A)와
  동일 사실만 둘인 무근거 표(R4-04-B)는 승격하지 않는다.
- **ZC-07 두 번째 단언 갱신(사용자 승인 A, 2026-12-29)**: `TITLE` 문맥(정정사항 절 없음)·주식수 하나만 반복인 표 B는
  EXT-R5-04 반례와 구조적으로 동일해 `UNATTRIBUTED·excluded·numeric-only-identity-unproven`으로 기대값을 갱신했다.
  첫 번째 단언(반전 정정 후 물리 열·발행가 1,387·1,441,961)은 그대로 통과한다.
