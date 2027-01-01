# D-03 P2-R5 트랙 A 최종 보고서 — 금융정보 물리 셀·공급 권한 분리 (`EXT-R4-02~06`, `M1·M18`)

- 일시: 2026-12-29 (Asia/Seoul)
- 기준선: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` + `downloads/d03-p2r4-g-final-integrated-20261229/cumulative-r4-from-head.patch`
- 격리 작업 트리: `/workspace/.tmp/d03_r5a/dart` (baseline git commit `d46af62` = HEAD+cumulative-r4, 최종 `6d05869`) — 완료 후 삭제
- 근거 원문: `downloads/d03-v835-audit-reply-20261229.txt` §6~§11, §20~§21, §28~§30
- 패치: `r5a-from-r4g.patch` — SHA-256 **`ae86b8a69a52f6bc7492b844de5417fe70561873fc289f8d04e096deb63426ca`**, `git apply --check` rc=0 (신선한 R4-G 트리에서 확인), 9파일 +1,342/−155줄

## 1. 결론 요약

| 검증 항목 | 결과 |
|---|---|
| 교정 전 실패 재현 (`results/pre-fix-repro.json`) | 신규 시험 30건 중 **3 PASS / 27 FAIL** — EXT-R4-02~06 감사 관찰값 그대로 재현 |
| 교정 후 신규 시험 (`results/post-fix-repro.json`) | **30/30 PASS** — `ZD-01~12` · `PA-01~08` · `R4-04-A~C` · `C1C2-01~06`(+03b) |
| 기존 지정 회귀 (`results/designated-regressions.json`) | ZC 18/18 · ZB+FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · dart-golden **골든 14/14 · diff 0** · parser-root-cause 17/17 · parse-golden-corpus 3/4(R4-G 동일 기존 실패) |
| 골든63 (`results/golden63-compare.json`) | **changedDocs 0 / changedFields 0** (63건 해시 전건 일치) |
| 전체 `node --test` (`results/full-node-test-summary.json`) | **1,447 tests · 1,386 PASS · 59 FAIL · 2 SKIP** (R4-G 1,417/1,356/59/2 + 신규 30/30). 실패 59건은 R4-G 기준 실패 이름 집합과 **차집합 0(신규 실패 0)**. `--test-force-exit` **미사용**, 4분할 · egress guard 적용 |
| 신규 변이 시험 (`results/mutations-r5a.json`) | **15/15 KILLED, 0 SURVIVED, 0 NOT_APPLIED**. 원복 후 소스 sha256 8파일·dist 매니페스트 기준선과 동일, 원복 뒤 시험·fixture 재통과 |
| `M1·M18·M7` 신규 동등 fixture (`docs/M1-M18-equivalent-fixtures.md`, `results/m1-m18-equivalent-fixtures.json`) | 신규 9종 **9/9 PASS** (M1-CURRENT/OTHER/MUT, M18-CURRENT/REVERSED/REMARK, M7-REACH/DUP/POS). 동결 원본 `fixtures.mjs` 무수정 |
| 경계 (`results/boundary-and-fingerprints.json`) | `/workspace/dart` HEAD `2d06f52…` 무변경, status 는 기존 `?? BLOCKED.md`·`?? reports/` 뿐. 수정 파일은 `parse/*` 8개 + 신규 시험 1개뿐. `routes/admin/*`·`admin/*` 무수정. GitHub/CI/배포/운영 DB/IAAS 접촉 없음 |

## 2. 교정 전 실패 재현 (확정 관찰값)

`results/pre-fix-repro.json` (R4-G 기준선 빌드 / 신규 시험 실행):

- **EXT-R4-02** ZC-07 반전 정정표: `issuePrice=1387`, `newShares=1,309,757`(정정 전), `fundingAmount=1,999,998,939`(정정 전).
- **EXT-R4-02** ZC-08 비고 열: `issuePrice=1387`, `newShares=1,309,757`, `fundingAmount=20`(비고 숫자). 3줄 요약 "샘플바이오가 유상증자를 통해 **20 원** 규모의 자금을 조달합니다."
- **EXT-R4-02** AFTER 공란(ZD-10): `newShares=1,309,757`, `fundingAmount=1,999,998,939`(정정 전 승격).
- **EXT-R4-03** PA-01: 앵커·가격 후보 두 표 모두 `decision=CURRENT_EVENT`, `maySupplyFinancialFields=true`, `financialAuthority` 없음 — 후보가 확정 공급자와 구분되지 않았다.
- **EXT-R4-04** R4-04-A: 운영자금 50억만 공통인 두 표가 모두 `CURRENT_EVENT`(sole-current-event-correction-table).
- **EXT-R4-06** C1C2-01: 서로 다른 정정사항 절(3./4.)의 정상 표 두 개가 전역 `c1Conflict` 로 둘 다 `UNATTRIBUTED`(contradiction-inside-event-group). C1C2-03: 표 머리글의 `정정사항` 문자열만으로 `CURRENT_EVENT`(C1 직접 연결) 승격.
- 교정 전 통과 3건은 PA-02·PA-07·PA-08(기존 방어선 덕에 우연히 통과) 이며, 나머지 27건이 실패했다.

## 3. 항목별 교정 내용 (수정 파일: `artifacts/api-server/src/dart-bot/parse/*` 8개)

### 3.1 EXT-R4-02 (BLOCKER) — 물리 셀 단일 증거 계약
- `table-event-attribution.ts`
  - `expandTableRowsWithEvidence` 의 **논리 좌표·ROWSPAN/COLSPAN 소유권**(anchor 슬롯)으로 정정표를 읽는다.
  - 정정 비교 머리글에서 정정 전/후/비고 열 집합을 구하고, **정정 전/후 열 순서를 반전 허용**. 데이터 열에 라벨이 없고 셀 수가 머리글 폭과 같으면 정렬 경로, 반복 라벨·폭 불일치면 라벨→그룹 진행 순차 경로. 그룹 밖 잔여 셀은 비고로 **제외**.
  - 각 금융 셀을 `FinancialCellEvidence`(eventRef·tableRef·rowRef·cellRef·revisionSide·fieldRole·label·unit·currency·rawValue·numericValue·authority, `afterMissing?`)로 보존. 역할은 `ISSUE_PRICE | NEW_SHARES | FUNDING_AMOUNT | USE_OF_FUNDS_AMOUNT | OTHER`(증자 전 발행주식총수·기준주가·전환가액 등은 OTHER).
  - 정정 후 셀이 공란(`-`)이면 `AFTER_MISSING`(revisionSide `UNRESOLVED`, 값 null) — **정정 전 값 승격 금지**.
  - 모든 귀속 레코드에 `financialAuthority`·`financialCells` 를 부여(장 줄 매핑 실패·기존 인용 표는 EXCLUDED).
- `structured-context.ts`: `financialCellEvidence = financialCellEvidenceOf(attribution)` 를 구조화 상태에 전달.
- `structured-fields/issuance.ts`: `readIssuancePrices` 의 `mainDoc` 을 금융 공급 구역으로. `rightsIssueShares` 는 CONFIRMED `NEW_SHARES` AFTER 물리 셀 합이 정본(증자 전 발행주식총수 제외), AFTER 물리 셀이 공란/없으면 `null`(정정 전 대체 금지).
- `structured-fields/funding.ts`: CONFIRMED `FUNDING_AMOUNT`(총액 행) 우선, 없으면 `USE_OF_FUNDS_AMOUNT` AFTER 물리 셀 라벨별 합. AFTER 공란(`afterMissing`)이면 null, 정정 전 금액으로 승격하지 않는다. `sumOfPurposes` 도 같은 증거를 쓴다.
- `structured-fields/conversion.ts`: CONFIRMED `NEW_SHARES` 물리 셀 증거가 있으면 텍스트 휴리스틱(`보통주식(주) … 보통주식(주) …` 뒤 값=정정 후)으로 뒤집지 않는다(반전 정정표 ZC-07 방어).
- 결과: ZC-07/08 → `{issuePrice:1387, newShares:1,441,961, fundingAmount:1,999,999,907}` (1,441,961×1,387=1,999,999,907 산술 정합), 요약 "20.0억 원". ZD-10 공란 → 전부 null.

### 3.2 EXT-R4-03 (BLOCKER) — 후보 역할과 공급 권한 분리
- `financialAuthority`: `CONFIRMED | PRICE_CONFLICT_ONLY | UNRESOLVED | EXCLUDED`. `maySupplyFinancialFields = (financialAuthority === "CONFIRMED")`.
- 가격 전용 후보(`priceCandidate`)는 유효 앵커 클러스터와 가격 키가 겹치고 충돌이 없을 때만 제한 연결되고 `PRICE_CONFLICT_ONLY` — 사유 `price-candidate-of-anchored-event`, 공급 권한 없음. 앵커가 둘 이상이면 임의 연결 금지(UNATTRIBUTED·EXCLUDED).
- `document-attribution.ts`: `buildFinancialScopeHtml/Text`·`financialBlockedLineIndexes` 는 **CONFIRMED 표만** 공급 구역에 남긴다(후보·역할 미상·미귀속 제외).
- `price-evidence.ts`: `PriceEvidence.authority` 추가. `issuePriceSupportCandidates` 는 기본 CONFIRMED(또는 미지정)만, `resolveTableIssuePriceEvidence` 는 공급 근거=CONFIRMED만 / 충돌 검사 근거=CONFIRMED+PRICE_CONFLICT_ONLY. 후보만 있으면 확정하지 않음. 신규 `collectConflictOnlyTablePriceEvidence` — 귀속 기록의 PRICE_CONFLICT_ONLY 표에서 충돌 검사 전용 근거를 되살린다(PR-Conflict 보류 유지).
- `structured-assemble.ts`: 표 발행가 후보 = 금융 공급 구역 근거 + 충돌 전용 후보 근거.
- `structured-fields/issuance.ts`·`conversion.ts`: 기준주가·전환가액 등 다른 가격 역할 판독도 금융 공급 구역으로 제한(PA-06).

### 3.3 EXT-R4-04 (MAJOR) — 단일 수치 정체성만으로 동일 사건 확정 금지
- `compareEventIdentity`: 역할 불일치/값 불일치 → DIFFERENT 우선. 강한 정체성(납입일·회차·접수/공시 번호) 일치 → SAME. 수치(주식수·운영자금·총액)는 보조 근거: 서로 다른 두 수치가 함께 일치(복합 교차검증)하거나, 주식수 하나만 일치할 때 `주식수×가격=조달금액` 산술이 ±1% 정합하는 표의 교차검증(`corroboratedShares`)이 있을 때만 SAME. 그 외 단일 수치 일치는 `SAME_EVENT_UNPROVEN_NUMERIC`, 가격 키만 겹치면 `COMPATIBLE_BUT_UNPROVEN`.
- `analyzeEventGroups`: SAME/UNPROVEN_NUMERIC 쌍으로 클러스터를 만들되 **클러스터 내부 검증** — DIFFERENT 쌍 있으면 `contradiction-inside-event-group`, 완전 연결이 아니면 `numeric-only-identity-unproven`·`unproven-bridge-member`. 그룹이 2개 이상이면 `ambiguous-multiple-correction-event-groups` 로 어느 표도 확정하지 않는다.

### 3.4 EXT-R4-05 (MAJOR) — 폭 불일치·유일 숫자의 AFTER 자동 승격 차단
- 정정표 머리글 폭과 셀 수가 다르면 순차 라벨-그룹 경로로만 판정하고 그룹 밖 잔여 셀(비고)은 제외. AFTER 열에 유효 숫자가 없으면 AFTER_MISSING(값 null). ZD-03/04/05/10 및 비고 변이(MUT-05)로 확인.

### 3.5 EXT-R4-06 (MAJOR) — C1 절 경계와 C2 그룹 검증 비대칭 해소
- `correctionSectionOf`: 절 제목 줄 번호를 `sectionId`(`heading-line:<i>`)로 보존. 표 내부 `정정사항` 표제는 **첫 정정 전/후 비교 머리글 줄보다 앞줄**이고 그 줄 자체가 비교 머리글이 아닐 때만 `table-internal:<tableId>` 로 인정(데이터 머리글의 `정정사항` 문자열 승격 금지).
- C1 도 C2 와 동일 규칙: **같은 sectionId + 같은 증권 역할** 표끼리만 한 사건 그룹으로 검증(다른 절 과잉 충돌 금지). 명시적 충돌 쌍은 양쪽 UNATTRIBUTED. 절 안 표가 여럿이면 `analyzeEventGroups` 적용(수치 단독·교량·충돌 차단).
- 증권 역할 미상 C1 표는 `CURRENT_EVENT` 이되 `financialAuthority=UNRESOLVED`(공급 불가).

## 4. 신규 시험 30건 (`artifacts/api-server/test/d03-r5a-financial-cell-authority.test.mjs`)

- `ZD-01~12` (12): 반전 정정표 주식수·3값 산술 정합·물리 좌표/단위/권한 근거(ZD-01·02), 비고 10·20·30 미사용·비고 변경 불변(ZD-03·04), 정정 전 변경 불변(ZD-05), 정정 후 변경 반영(ZD-06), 반전 동일(ZD-07), ROWSPAN/COLSPAN 셀 소유권(r5c3·r5c1·r2c4·r4c2, ZD-08), 운영자금·채무상환·시설자금 항목별 분리+총액 6,000,000,000(ZD-09), AFTER 공란 → 전부 null + AFTER_MISSING 3건(ZD-10), 최초 저장→재수집→정정 저장 순서 유지(ZD-11), 요약·메시지에 `1,309,757`·`20 원` 미노출(ZD-12).
- `PA-01~08` (8): 가격 후보 PRICE_CONFLICT_ONLY·공급 불가·보류(PA-01), 앵커 가격 없음 후보 단독 금지(PA-02), 같은 가격 후보 승격 금지·산술 일치여도 미입증(PA-03), 앵커 2개 → 후보 미연결 EXCLUDED·어느 표도 CONFIRMED 아님(PA-04), PR-Conflict 보류 + 같은 사건 CONFIRMED 두 표 가격 충돌 보류(PA-05), 후보 표 기준주가 2,500 미공급(PA-06), 기존 저장본 발행가 2,000 유지(PA-07), 후보 표 물리 순서 이동에도 결과·사유 동일(PA-08).
- `R4-04-A~C` (3): 운영자금 50억 단독 공통 → numeric-only-identity-unproven(UNATTRIBUTED·EXCLUDED·금액 null), 주식수 단독 공통 → 동일, 같은 납입일·주식수 충돌 → 분리 보류.
- `C1C2-01~06` + `C1C2-03b` (7): 별도 절 정상 표 전역 충돌 없음(두 절 각각 CURRENT_EVENT·CONFIRMED), 같은 절 공통 정체성 없음 → ambiguous, 표 머리글 정정사항 문자열 승격 금지 + 비교 머리글 앞줄 내부 표제 대조군, 같은 절 수치 단독 일치 차단, 같은 절 같은 납입일 보완 표 정상 확정, 같은 절 산술 교차검증 주식수 일치 정상 확정.

## 5. 기존 회귀·전체 시험 실측

- 지정 회귀(최종 빌드, `logs/test-*.log`): ZC-01~18 18/18 · ZB-01~16+FB-01~06 22/22 · ZA-01~10 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · dart-golden `# 골든 14/14 · diff 0` · parser-root-cause 17/17 · parse-golden-corpus 3/4(R4-G 기준선과 동일한 기존 88건 불일치 1파일).
- 골든63: 63건 해시 전건 일치 — **changedDocs 0, changedFields 0**.
- 전체 `node --test` (210파일, 4분할, `--test-force-exit` 미사용, 비루프백 egress guard):
  - 테스트 1,447 / PASS 1,386 / FAIL 59 / SKIP 2.
  - R4-G 기준선(1,417 / 1,356 / 59 / 2) 대비 정확히 신규 시험 30건만 추가, **신규 실패 0건**(실패 59개 이름 집합 diff 0 — `logs/full-node-test-fail-names.txt`).
  - 교정 중 발견·해결: 내부 정정사항 `정정 전/후` 토큰 인식이 `정 정 전` 공백 표기를 놓쳐 D-03 v2/v2.1 할인율 양성 시험 3건(X02-1·V21-29·V21-33)이 실패 → `REVISION_ROW_TOKEN_RE` 를 `정\s*정\s*` 허용으로 교정, v2 38/38·v21 44/45(남은 1건 V21-12 는 R4-G 기존 실패) 확인.

## 6. 신규 변이 시험 (15/15 KILLED)

`results/mutations-r5a.json` — 신규 방어선별 변이 15종, 모두 지정 시험이 실패(KILLED), SURVIVED 0·NOT_APPLIED 0. 원복 검증:
- `sourceRestored=true`(소스 8파일 sha256 기준선과 동일), `distRestored=true`(dist 192파일 매니페스트 sha256 `3325d077…` 동일), 원복 뒤 R5A·ZC·P2-A 및 fixture 스크립트 재통과.

| 변이 | 방어선 | 검출 시험(요지) |
|---|---|---|
| MUT-01 | 정정 후 열 왼쪽 반전 표 물리 열 선택 | ZD-01·07, ZC-07 |
| MUT-02 | 물리 셀 정정 전/후 리비전 귀속 | ZD-02·05 |
| MUT-03 | newShares 공급원=물리 셀 증거 | ZD-01·11, ZC-07 |
| MUT-04 | fundingAmount 공급원=물리 셀 증거 | ZD-03·09·10 |
| MUT-05 | 비고 열 AFTER 승격 금지 | ZD-03·04·12, ZC-08, M18-REMARK |
| MUT-06 | 가격 후보=PRICE_CONFLICT_ONLY | PA-01·03·05·06 |
| MUT-07 | 금융 공급 구역 CONFIRMED 만 | PA-06 |
| MUT-08 | 충돌 검사 전용 후보 근거 결합 | PR-Conflict, PA-01·05·07 |
| MUT-09 | 단일 수치 일치 → 미입증 | R4-04-A/B, C1C2-04 |
| MUT-10 | 주식수 단독=산술 교차검증 필요 | C1C2-06 |
| MUT-11 | C1 도 사건 그룹 검증 | C1C2-02·04 |
| MUT-12 | 절 식별자로 같은 절만 그룹 | C1C2-01 |
| MUT-13 | 내부 정정사항=비교 머리글 앞줄만 | C1C2-03 |
| MUT-14 | 반전 표 newShares 텍스트 휴리스틱 금지 | ZD-01·07·11 |
| MUT-15 (M1-MUT) | 통화·원화 환산 근거 연결 | M1-CURRENT·OTHER·MUT |

## 7. `M1·M18·M7` 신규 동등 fixture (§21.1)

- 설계 문서: `docs/M1-M18-equivalent-fixtures.md`, 실행기: `scripts/m1-m18-equivalent-fixtures.mjs`, 결과: `results/m1-m18-equivalent-fixtures.json` — **신규 9/9 PASS**.
- 동결 원본 `downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs` 는 **무수정 보존**(읽기만). 실행 시점 동결 상태 기록: M1 assert false(`fundingAmount=2,264,850,000,000`, 정정 전 1.5B×1,509.90), M18 assert false(`fundingAmount=1,000,000,000`, 정정 전), M7 assert true(`fundingAmount=4,000,000,000`). 기존 기대값을 고쳐 PASS 시키지 않았다.

## 8. 패치·파일·경계

- 패치 파일 목록 9개: `parse/table-event-attribution.ts`, `parse/document-attribution.ts`, `parse/price-evidence.ts`, `parse/structured-context.ts`, `parse/structured-assemble.ts`, `parse/structured-fields/{issuance,funding,conversion}.ts`, 신규 시험 `test/d03-r5a-financial-cell-authority.test.mjs`.
- `routes/admin/*`·`admin/*`·제품 배포·CI·GitHub·운영 DB·IAAS 접촉 없음. `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경·status 기존 2항목만.
- 격리 트리 `/workspace/.tmp/d03_r5a` 는 완료 후 삭제했다.

## 9. 잔여 한계·주의 (투명 고지)

1. **동결본 M1/M18 계약 미복원**: EXT-R4-13 에 따라 동결본은 무수정 보존했으므로 동결 fixture 자체의 assert 는 여전히 M1 false·M18 false(변동 없음). 같은 방어선은 신규 동등 fixture 9종으로 검증했다.
2. **C1C2-01 경계**: 서로 다른 정정사항 절의 정상 표 2개가 같은 문서에 공존하는 인공 반례에서 귀속·권한은 각각 `CURRENT_EVENT·CONFIRMED` 로 정상이나, 공개 `structured` 는 문서 단위 단일 필드 계약이므로 두 표의 동일 역할 셀이 합산될 수 있다(시험은 귀속·권한만 단언). 문서 단위 복수 정상 사건의 최종 필드 선택 규칙은 본 트랙 범위 밖이다.
3. **M7-DUP**: 복제 배정표가 있어도 조달금액 합산은 3,000,000,000(6B 아님)으로 차단되지만, `recipientDetails` 목록 자체에는 동일 수취인이 2회 나열된다(합산 방어선만 검증, 목록 중복 제거는 범위 밖).
4. **기존 실패 59건·parse-golden-corpus 3/4** 는 R4-G 기준선과 동일한 기존 실패이며 신규 실패는 0건이다.
5. **증권신고서 등 기존 63건 골든 문서** 는 diff 0 이나, 물리 셀 증거 우선 규칙(issuance/funding/conversion)은 권리·유상증자 정정표가 있는 문서에만 실제 작동한다(비정정·타 서식은 기존 경로 유지).

## 10. 산출물 목록 (`/workspace/downloads/d03-p2r5-a-finance-auth-20261229/`)

- `00-R5A-REPORT.md` (본 보고서), `r5a-from-r4g.patch`
- `docs/M1-M18-equivalent-fixtures.md`
- `scripts/`: `r5a_repro.mjs`, `run_full_tests.sh`, `r5a_egress_guard.mjs`, `m1-m18-equivalent-fixtures.mjs`, `run_r5a_mutations.py`
- `results/`: `pre-fix-repro.json`, `post-fix-repro.json`, `designated-regressions.json`, `golden63-post.json`, `golden63-compare.json`, `full-node-test-summary.json`, `mutations-r5a.json`, `m1-m18-equivalent-fixtures.json`, `boundary-and-fingerprints.json`
- `logs/`: 지정 회귀 로그 12개, 전체 시험 4분할 로그·meta·실패 이름 목록
- `SHA256SUMS.txt` (비순환 — 자기 자신 제외, `sha256sum -c` 전건 OK)
