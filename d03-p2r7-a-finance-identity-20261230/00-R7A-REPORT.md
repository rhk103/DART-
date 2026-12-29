# 🛡️ D-03 P2-R7-A 최종 보고서 — 금융총액·증권/사건 신원 (EXT-R6-04~08, ZF-01~18)

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R7-A
- 범위: 외부 독립 기술감사 의견서 `v8.37`(`/workspace/downloads/d03-v837-audit-reply-20261230.txt`) §7(R6-A 심층 기술감사: EXT-R6-04~08) · §8(ZC-07 독립 의견) · §9(ZF-01~18) · §28 · §29.1
- 기준선: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223` + `cumulative-r6-from-head.patch`(`0d0e2f056e7f463b4e5e62de429b9fa9d80c2d8302e1ec5ee39d718fd81118eb`) = **R6-G**(격리 커밋 `6f3f3d6`, 추적 1,489파일)
- 격리 작업 트리: `/workspace/.tmp/d03_r7a/dart` (R6-G → `r7a` 커밋 `5파일`; 완료 후 삭제)
- 산출물: `/workspace/downloads/d03-p2r7-a-finance-identity-20261230/` (자기 제외 비순환 `SHA256SUMS.txt`)
- 승인 근거: 사용자(hk) `#178312` 선택 카드 "① P2-R7 3트랙 병렬 보완 착수 (R7-A + R7-B + R7-C → 완료 시 R7-G 통합·자동 게시)" 명시 승인

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 산출 패치 | **`r7a-from-r6g.patch`** — **5파일**, 93,021 B, SHA-256 **`7ddaf7e7be894ec199b7c6e55aed3404a6023c448f88b6bb3a8a522e13888d4d`** (+1,048/−164) · 깨끗한 R6-G에 `git apply --check` rc 0 → 적용 후 `diff -rq` 0줄 |
| 변경 파일 | `parse/financial-fact-identity.ts`(+518/−132) · `parse/structured-align.ts`(+24/−9) · `parse/structured-assemble.ts`(+5/−5) · `parse/table-event-attribution.ts`(+56/−18) · **신규 시험** `test/d03-r7a-finance-identity-zf.test.mjs`(+445) — **`parse/*` + 시험 파일만** (R7-B `routes/admin/*` · R7-C `lib/correction-history-snapshot.ts`/`scripts/rollback_guard.mjs` · `dart-client.ts` 무수정, DDL/SQL 0) |
| 교정 전 재현 (`results/pre-fix-zf.json`) | R6-G 기준선에서 ZF-01~18 **1 PASS / 17 FAIL** (ZF-16 만 기존 조기 반환 방어 — 나머지 17건 결함 실제 재현) |
| 교정 후 (`results/post-fix-zf.json`) | **ZF-01~18 18/18 PASS** |
| 기존 지정 회귀 | **ZE 18/18 · ZC 18/18 · R5-A 30/30** · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 1/1 · parse-golden-corpus 3/4(R6-G 기준선과 **동일한 기존 실패 1건**) |
| 골든63 (`results/golden63-compare.json`) | **changedDocs 0 · changedFields 0** (63건 필드별 해시 전건 일치; 로컬 R6-G 재계산은 배포본 `golden63-post.json` 과도 diff 0) |
| 전체 `node --test` (`results/full-node-test-summary.json`) | 214파일 4분할 · **1,508 tests(= R6-G 1,490 + ZF 18) · 1,447 PASS · 59 FAIL · 2 SKIP** · 실패 59건 이름 multiset R6-G와 **diff 0(신규 0·해소 0)** · `--test-force-exit` 미사용 · egress guard preload |
| 정적·빌드 | api `tsc -p tsconfig.json --noEmit` rc 0 (0B) · api `node ./build.mjs` rc 0 · 루트 `tsc --build` rc 0 · 루트 `tsc -p tsconfig.json --noEmit` rc 0 |
| 신규 변이 (`results/mutations-r7a.json`) | **19/19 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 기대 시험 매칭 전건 · 원복 후 5소스 sha256 기준선 동일 · 클린 재빌드 rc 0 · ZF 18/18 재통과 |
| 경계 | `/workspace/dart` HEAD `2d06f523…`·status(`?? BLOCKED.md`, `?? reports/` 기존 2줄) 무변경 · 금지 영역 수정 0 · GitHub push 0 · IAAS 접촉 0 · 운영 DB/발송/수집 0 · 격리 트리 삭제 완료 |

---

## 1. 필수 교정 항목별 구현

### 1.1 `EXT-R6-04` (BLOCKER) — 직접 조달총액 계약 분리·키 정합화
- **이전 결함**: `aggregateFunding()` 이 직접 총액(`FUNDING_AMOUNT`)에도 `fundingComponentKey(cell)`(라벨|통화)를 적용해 라벨이 다르면 서로 다른 구성요소로 **합산**했다(30억+30억→60억, 30억+35억→65억). `annotateAggregationRoles()` 는 반대로 직접 총액을 사건 그룹+역할 하나로 묶어 모두 `TOTAL` 로 표시해 표시와 계산의 기준이 불일치했다.
- **교정** (`financial-fact-identity.ts`):
  - 직접 총액은 라벨을 무시하고 **값 집합**으로만 판정한다 — 물리 중복 제거 → 통화 집합 검사 → 원화 환산(`resolveFundingAmountValue`) → `values.size > 1` 이면 `held-conflict`/`direct-total-values-conflict`(근거 보존·`conflicts` 코드), 동일 값이면 1회 인정하고 나머지 셀을 `repeatedEvidence` 로 보존한다.
  - 직접 총액이 있으면 총액을 우선하고, 용도 구성요소 합계는 `crossCheck { kind:"direct-total-vs-components", total, componentSum, matched, evidence }` 로만 보존한다(불일치여도 총액을 바꾸지 않고 `conflicts:["direct-total-component-mismatch"]` 기록; 구성요소가 보류면 그 사유를 `conflicts` 에 보존).
  - `annotateAggregationRoles()` 키를 `${eventGroup}|FUNDING_AMOUNT` 로 정합화 — 동일 값 첫 셀 `TOTAL`·나머지 `REPEATED_EVIDENCE`, 다른 값/환산 불가는 전부 `UNKNOWN`.
  - `table-event-attribution.ts:componentRefOf` 의 직접 총액 `componentRef` 를 라벨 제거한 `FUNDING_AMOUNT|CCY` 로 통일.

### 1.2 `EXT-R6-05` (MAJOR) — 주식 종류 분류와 발행 증권 신원 분리
- **이전 결함**: `aggregateNewShares()` 가 `shareClassOf(label)`(보통주식/우선주식/기타주식/종류주식)로만 묶어 `제1종 우선주식`·`제2종 우선주식` 같은 독립 증권을 같은 종류로 축약했다(동일 수량 300,000+300,000→300,000, 다른 수량→충돌 보류). 반대로 `기타주식`(포괄 구분)과 `전환우선주`(세부 설명)는 다른 종류로 분류돼 중복 합산(600,000)됐다.
- **교정**:
  - `shareSecurityIdentityOf(label)` — 세부 증권 신원(정규화 라벨, 예: `제1종우선주식`·`전환우선주`), `shareClassOf` 는 일반 분류로 유지.
  - `shareSecurityRelationOf(a,b)` — `SAME`(같은 세부 증권: 반복 1회·다른 값 충돌) / `OVERLAP`(입도만 다른 관계: 세부 없는 기본 분류 라벨과 같은 종류의 세부 증권, `기타주식`·`종류주식` 포괄 구분과 보통주 외 세부 증권) / `DISTINCT`(독립 증권: 합산).
  - `aggregateNewShares()`: 세부 증권 내부 상충(`same-security-values-conflict`) → 입도 겹침 연결 요소(`canonicalShareLabelMap`)는 합산하지 않는다 — 같은 값이면 1회(나머지 `repeatedEvidence`), 다른 값이면 `held-conflict`/`share-granularity-overlap-unproven`. 서로 다른 세부 증권은 수량이 같아도 합산한다.
  - `annotateAggregationRoles()` 의 `NEW_SHARES`·`ISSUE_PRICE` 키도 입도 겹침 대표 라벨 기준으로 정합화.

### 1.3 `EXT-R6-06` (MAJOR) — 통화·단위 계약
- **이전 결함**: `fundingUnitFactor()` 기본값 1(미지원 단위도 원으로 승격), 통화 집합 크기 1이면 KRW 가 아닌 단일 외화(USD 등)도 원화 금액으로 확정했다.
- **교정**: `resolveFundingAmountValue(cell)` — KRW 지원 단위(`원·천원·백만원·억원·십억원`)만 환산(계수 표 고정), 단일 외화→`held-other-currency`/`foreign-currency-unconverted`, 미지원 단위→`held-unsupported-unit`/`unsupported-unit`, 통화·단위 누락→`held-unsupported-unit`/`missing-unit-currency`, 안전 정수 초과→`unsafe-integer`. 통화 KRW 명시·단위 생략은 원 단위(원)로 본다. 직접 총액·구성요소 두 경로 모두 이 함수만 쓴다. 새 상태 `held-unsupported-unit` 추가(내부 타입).

### 1.4 `EXT-R6-07` (MAJOR) — 보완표 권한 경계
- **이전 결함**: `isSubordinateSupplement()` 가 (①) 정체성 집합이 같아도(진부분집합 확인 없음) (②) 보완표의 새 가격 사실을 보지 않고도 같은 사건 종속(`SAME_EVENT_PROVEN`)으로 승격했다.
- **교정** (`table-event-attribution.ts`): `supplementAuthorityOf(anchor, supplement)` →
  - `REPEAT_ONLY`: 같은 증권 역할, 보완표 정체성 비어 있지 않음, 모든 정체성 키·값이 기준 표에 포함되고 **진부분집합**(`supplement.identity.size < anchor.identity.size`),가격 사실도 모두 기준 표와 같은 값 → 같은 사건 종속(근거 보강만).
  - `CONFLICT_ONLY`: 정체성 부분집합은 성립하되 공유 가격 키의 값이 충돌 → 같은 사건 클러스터에 붙되 `analyzeEventGroups` 의 `conflictOnlyMembers` 로 `priceCandidate:true` → 결정 `CURRENT_EVENT` + 권한 `PRICE_CONFLICT_ONLY`(충돌 검출만·금융 공급 금지). 가격 정상성은 기존 PR-Conflict 계약이 별도 보류 판정.
  - `UNATTRIBUTED`: 같은 정체성 집합·새 가격 사실 존재·정체성 없음 → 종속 승격 금지.
  - `analyzeEventGroups` 의 `subordinatePairs` 를 `Set` → `Map<key,{kind,supplement}>` 로 바꿔 C1 절 그룹에 적용.

### 1.5 `EXT-R6-08` (MAJOR) — 필드별 금융 권한 독립성·객체 복사 내성
- **이전 결함**: 단일 `FINANCIAL_AGGREGATION_LOCK` 이 "조달금액 확정"일 때만 붙어 신주 수 텍스트 보정까지 차단하고, 신주 수 확정·조달금액 부재/보류일 때는 잠금이 없어 신주 수 정본이 다른 경로로 덮일 수 있었다. Symbol 은 객체 복사에서 사라졌다.
- **교정**:
  - `FinancialFieldAuthority { fundingAmount, newShares, issuePrice: "ABSENT"|"CONFIRMED"|"HELD" }` + `financialFieldAuthorityOf(cells)`(집계 상태·가격 셀 게이트에서 계산) + 비열거 Symbol `FINANCIAL_FIELD_AUTHORITY`(`markFinancialFieldAuthority`/`financialFieldAuthorityOfStructured`).
  - `structured-assemble.ts` 말미: 단일 잠금 표식 제거 → `markFinancialFieldAuthority(structured, financialFieldAuthorityOf(state.financialCellEvidence))`.
  - `alignFundingWithFundsItems(..., fieldAuthority?)`: 유효 권한 = 간선 인자 ?? Symbol. 조달금액 텍스트 항목 합 보정은 `fundingAmount !== "CONFIRMED"` 일 때만, 신주 수 텍스트 보정은 `newShares !== "CONFIRMED"` 일 때만 — 서로 독립. 조달금액 부재·보류 때문에 신주 수 보정 판단이 조기 반환으로 건너뛰지 않는다.
  - **경계 유지**: `dart-client.ts` 는 수정하지 않았다 — 실제 파이프라인은 `assembleStructuredFields(state)` 가 만든 **동일 객체**를 `alignStructuredFields` 가 그대로 받으므로 Symbol 이 유지되고, 복사·재구성 호출자는 간선 인자로 같은 권한을 넘긴다(ZF-18).

---

## 2. 변경 파일 목록 (패치 5파일, +1,048/−164)

1. `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts` (+518/−132) — 직접 총액 계약 분리, 증권 신원·입도 관계, 통화·단위 계약, 필드별 금융 권한, 역할 표시 키 정합화
2. `artifacts/api-server/src/dart-bot/parse/table-event-attribution.ts` (+56/−18) — `componentRefOf` 직접 총액 키, `supplementAuthorityOf`, `conflictOnlyMembers`, C1 `subordinatePairs` Map
3. `artifacts/api-server/src/dart-bot/parse/structured-assemble.ts` (+5/−5) — 단일 잠금 → 필드별 권한 표식
4. `artifacts/api-server/src/dart-bot/parse/structured-align.ts` (+24/−9) — 필드별 독립 텍스트 보정 게이트, 간선 권한 인자
5. `artifacts/api-server/test/d03-r7a-finance-identity-zf.test.mjs` (+445, 신규) — ZF-01~18

## 3. 검증 게이트 실측

| 게이트 | 명령/근거 | 결과 |
|---|---|---|
| 교정 전 ZF | R6-G 트리 빌드 + 동일 ZF 시험 → `results/pre-fix-zf.json`, `logs/zf-prefix.log` | 1 PASS / 17 FAIL |
| 교정 후 ZF | `node --experimental-strip-types --test test/d03-r7a-finance-identity-zf.test.mjs` → `results/post-fix-zf.json`, `logs/zf-post.log` | **18/18 PASS** |
| ZE | `d03-r6a-finance-identity-ze.test.mjs` | 18/18 PASS |
| ZC | `d03-r4a-attribution-zc.test.mjs` (시험 무수정) | 18/18 PASS |
| R5-A | `d03-r5a-financial-cell-authority.test.mjs` | 30/30 PASS |
| 기타 지정 회귀 | `results/designated-regressions.json`, `logs/reg-*.log` | ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · parser-root-cause 17 · dart-golden 1/1 · parse-golden-corpus 3/4(기존 실패 동일 이름) |
| 골든63 | `golden63_hashes.mjs` R6-G·R7-A 각각 계산 → `results/golden63-compare.json` | changedDocs 0 · changedFields 0 |
| 전체 `node --test` | 214파일 4분할(54/54/53/53), `--test-force-exit` 미사용, egress guard → `logs/full-node-test-group_0*.log`, `results/full-node-test-summary.json` | 1,508 tests · 1,447 PASS · 59 FAIL · 2 SKIP · 실패 이름 multiset diff 0 |
| 정적·빌드 | `results/tsc-build.json`, `logs/tsc-*.log`, `logs/build-final.log` | api tsc 0 · api build 0(194파일) · 루트 tsc build 0 · 루트 tsc noEmit 0 |
| 변이 | `results/mutations-r7a.json`, `logs/mutations/MUT-R7A-*.log` | **19/19 KILLED** · 원복 sha 동일 · 클린 재빌드 후 ZF 18/18 |

### 3.1 신규 변이 19건 전원 KILLED

| 변이 | 방어선 | 검출 ZF |
|---|---|---|
| MUT-R7A-01 | 직접 총액 상충 보류 제거 | ZF-02 |
| MUT-R7A-02 | 라벨 다른 반복 직접 총액 합산 | ZF-01·05 |
| MUT-R7A-03 | 총액·구성요소 교차검증 일치 항상 참 | ZF-04 |
| MUT-R7A-04 | 불일치 사유 코드 보존 제거 | ZF-04 |
| MUT-R7A-05 | 총액 우선 대신 구성요소 합계 채택 | ZF-04 |
| MUT-R7A-06 | 상충 직접 총액을 TOTAL 로 표시 | ZF-02 |
| MUT-R7A-07 | 반복 직접 총액을 TOTAL 로 표시 | ZF-01·11 |
| MUT-R7A-08 | 단일 외화 원화 자동 확정 허용 | ZF-06·07 |
| MUT-R7A-09 | 미지원 단위 계수 1 승격 | ZF-08 |
| MUT-R7A-10 | 증권 신원을 일반 주식 종류로 축약 | ZF-09·10 |
| MUT-R7A-11 | 입도 겹침(포괄 구분) 관계 제거 | ZF-11 |
| MUT-R7A-12 | 입도 겹침 상이 수량 보류 제거 | ZF-11 |
| MUT-R7A-13 | 같은 정체성 집합 보완표 승격 허용 | ZF-12 |
| MUT-R7A-14 | 보완표 새 가격 사실 확정 허용 | ZF-14 |
| MUT-R7A-15 | 가격 충돌 보완표를 REPEAT_ONLY 로 승격 | ZF-13 |
| MUT-R7A-16 | 조달액 확정이 신주 수 보정까지 차단 | ZF-17 |
| MUT-R7A-17 | 신주 수 확정 잠금 무시 | ZF-15·16·18 |
| MUT-R7A-18 | 간선 권한 무시(Symbol 만 사용) | ZF-18 |
| MUT-R7A-19 | 필드별 권한 계산에서 신주 수 권한 소실 | ZF-15·16·18 |

원복 검증: 변이 전후 5개 소스 파일 sha256 동일(변이 직후 원복 파일 바이트 비교 완료) → 클린 재빌드 rc 0 → ZF/ZE/ZC/R5-A 재통과.

## 4. ZF-01~18 상세

계약·교정 전후 관찰값 표는 `docs/ZF-01-18-contract.md` 에 별도 정리했다. 핵심 우선 반례:
- **ZF-01/02 (EXT-R6-04 최우선)**: 동일 사건 직접 총액 30억(다른 라벨 반복) → **30억 유지**, 30억+35억 상충 → **보류 + 충돌 근거 두 셀 보존**.
- **ZF-09/10/11 (EXT-R6-05)**: 제1·2종 우선주 300,000씩 → **600,000**(같은 값 축약 금지), 300,000+500,000 → **800,000**, 기타주식·전환우선주 같은 300,000 → **300,000**(중복 합산 금지).
- **ZF-15~18 (EXT-R6-08)**: 신주 수 확정·조달액 부재 → 신주 수 정본 유지, 조달액 확정·신주 수 근거 없음 → 독립 텍스트 보정 허용, 객체 복사·재구성 → 간선 권한으로 유지.

## 5. 경계·정리

- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 유지, status 는 기존 `?? BLOCKED.md`·`?? reports/` 뿐(`results/boundary-check.json`).
- 수정 경로 5개는 모두 `artifacts/api-server/src/dart-bot/parse/*` 4개 + `artifacts/api-server/test/d03-r7a-finance-identity-zf.test.mjs`. `routes/admin/*`(R7-B)·`lib/correction-history-snapshot.ts`·`scripts/rollback_guard.mjs`(R7-C)·`dart-client.ts`·DDL/SQL 변경 0.
- IAAS·GitHub push·운영 DB·발송·수집·외부 네트워크 접촉 0(전체 시험은 egress guard preload 로 실행).
- 임시 격리 트리 `/workspace/.tmp/d03_r7a`(r7a 작업트리·r6g 기준선 빌드·applycheck·변이 로그·소스 백업)는 산출물 반영 후 **삭제 완료**(잔여 0).

## 6. 잔여 한계·투명 기재

1. **기존 실패 59건(전체 `node --test`)·parse-golden-corpus 실패 1건** 은 R6-G 기준선과 동일 이름·동일 건수이며 R7-A 로 인한 신규 실패는 0이다(DB 미설정 환경 기인 등 기존 상태).
2. **기존 변이(R5-D/R5-G/R6-A~C 169건)** 는 이번 라운드에 재실행하지 않았다(R6-G/G 각 라운드 실측 승계). 신규 R7-A 변이 19건만 실행했다.
3. **E2E 도달 범위**: ZF-08 의 통화 KRW·미지원 단위(만원)와 ZF-17·18 은 함수 단위 재현이다. 파서는 미지원 단위 라벨을 `OTHER` 로 분류해 금융 셀 집계에 보내지 않으므로 E2E 에서는 `fundingAmount=null` 로 보류되지만, 계수 1 기본값 결함은 함수 단위에서 방어한다. ZF-01/02 등 나머지 13건은 실제 판독기 종단으로 재현했다.
4. **보완표 종속 규칙(EXT-R6-07)** 은 C1(정정사항 절 문맥) 경로에만 존재하고, C2 경로는 종전부터 이 규칙 없이 `compareEventIdentity` 만 쓴다(변경 없음). 감사 §7.5 의 권한 모델 중 `SUPPLEMENT_PROVEN` 은 독립 증명(날짜·회차·참조 일치 등 `SAME_EVENT_PROVEN`) 경로가 담당한다.
5. **R7-G 통합 미실행**: R7-B·R7-C 패치와의 합본·`cumulative-r7-from-head.patch`·자동 게시는 최종 통합 단계(R7-G)의 몫이다. 본 패치는 R6-G 기준 델타이며 R7-B/C 파일과 겹치지 않는다(5파일 모두 parse/* + 신규 시험).
6. **관리자(admin) 빌드·시험** 은 R7-A 변경 파일이 없어 이번 라운드에서 별도 실행하지 않았다(api-server 대상).

## 7. 산출물 목록

- `r7a-from-r6g.patch` — R6-G → R7-A 델타 패치(5파일)
- `00-R7A-REPORT.md` — 본 보고서
- `docs/ZF-01-18-contract.md` — 계약·교정 전후 실측표
- `results/` — `pre-fix-zf.json`, `post-fix-zf.json`, `mutations-r7a.json`, `golden63-compare.json`, `golden63-r7a.json`, `full-node-test-summary.json`, `full-node-test-fail-names.txt`, `designated-regressions.json`, `patch-verification.json`, `boundary-check.json`, `tsc-build.json`
- `logs/` — `build-final.log`, `build-r6g.log`, `tsc-*.log`, `zf-prefix.log`, `zf-post.log`, `reg-*.log`, `full-node-test-group_0*.log`(+meta), `mutations/MUT-R7A-*.log`
- `scripts/` — `run_r7a_mutations.py`, `run_full_tests.sh`
- `SHA256SUMS.txt` — 비순환 체크섬(자기 제외)
