# 03. 트랙 B — 병합 셀(`ROWSPAN`/`COLSPAN`) 논리 표 그리드 구현체 전수 검색 및 최소 설계안

- 작성: 2026-12-27 (KST) · `D-03 v8.21 §17` 트랙 B 읽기 전용 조사 · 승인 `#173058`
- 검색 대상("격리 트리"): v226 격리 트리(`/workspace/.tmp/d03_v226_impl/dart`)에 동결 패치 `v226-to-v227.patch`를 적용해 재구성한 **v227 격리 소스 트리**. 변경 11파일 sha256이 `changed-files.txt`와 **11/11 일치** 확인(테스트 1파일 포함 12/12). `/workspace/dart` HEAD `2d06f523…99223` 무변경.
- 검색 범위: `artifacts/api-server/src` 전체 `*.ts` (`rowspan|colspan` 대소문자 무시 + `<TR` 토큰화 12파일 전수) · `artifacts/api-server/test` · `/workspace/dart/lib` (`disclosure-domain` 등). 외부 수집·제품 수정 0건.

> **한 줄 결론** — 논리 표 그리드(병합 전개) 구현체는 **`parse/tables.ts`의 `expandTableRows()` 한 벌**뿐이고, 이미 `funds.ts`·`structured-fields/treasury-bond.ts`·`capital-ledger-bond-table.ts`가 공통으로 쓴다(재사용 가능). **대상자 리더 `extractTargetRecipients`만 이 공통 그리드를 쓰지 않고 물리 `<TR>` 셀을 그대로 읽어** TR2~5 등 2셀 행을 건너뛰었다. `expandTableRows`는 값 전개는 하지만 **물리 셀 신원(sourceCellId)·상속 여부(inherited)·금액 소유 범위(ownership)를 남기지 않으므로**, 새 그리드를 만들지 말고 이 공통 구현체에 **추가 메타데이터(선택 필드/별도 반환)** 만 얹어 재사용하는 최소 설계가 맞다. 물리 셀 ID는 두 표 번호 체계(리더 `tableId`=222 vs `tableGrids().index`=210)가 다르므로 **문서 오프셋 기반**으로 만들어야 한다.

---

## 1. 전수 인벤토리 — 병합(RowSpan/ColSpan)을 다루는 모든 지점

### 1.1 공통 논리 표 그리드(전개 구현체) — **1벌뿐**

| 파일·위치 | 함수 | 하는 일 | 물리 신원 | 상속 구분 | 소유 범위 |
|---|---|---|---|---|---|
| `parse/tables.ts` **L47–95** | `expandTableRows(tableHtml): TableCell[][]` | `<TR>`마다 셀의 `ROWSPAN`(상한 50)·`COLSPAN`(상한 30)을 읽어 `pending: Map<col,{cell,remaining}>`로 아래 행에 같은 텍스트를 채운 **논리 그리드**. colspan은 같은 텍스트를 여러 열에 복제, rowspan은 `{tag,attrs,text}` 새 래퍼로 채움. 병합을 무시하던 3벌(`dart-client.tableGridOf`, `capital-ledger-bond-table.expandTableRows`, `parse/tables`)을 2026-12-06 P1-2에 이 한 곳으로 합친 SSOT(주석 L43–45) | **없음**(행·열 좌표, 원본 포인터 없음) | **없음**(상속 셀도 원본과 같은 모양; attrs에 원본 `ROWSPAN="5"` 문자열이 복사돼 구분 불가) | **없음**(금액 셀이 여러 행을 덮어도 그냥 같은 텍스트 반복) |
| `parse/tables.ts` L117–119 | `tableGridOf(tableHtml): string[][]` | `expandTableRows().map(cell.text)` — 텍스트만 | 없음 | 없음 | 없음 |
| `parse/tables.ts` L110–115 | `tableRowsOf(html)` | `<TR>`마다 `rowCells()` — **병합 전개 안 함**(물리 행) | — | — | — |
| `parse/tables.ts` L96–108 | `rowCells(rowHtml)` | 한 `<TR>`의 셀 텍스트(물리 셀) | — | — | — |
| `parse/tables.ts` L121–140 | `tableGrids(html): TableGrid[]` | 문서의 `<TABLE>…</TABLE>` 중 행이 있는 표를 **index 0..** 로 번호(문서 1,281개), `context`=표 앞 400자. `findTable`(L142)의 바탕 | index는 `tableGrids` 네임스페이스 | 없음 | 없음 |
| `parse/tables.ts` L189–207 | `cellBeforeLabel(grid, label)` | 논리 그리드에서 라벨 앞 칸(역순 표지) | 없음 | 없음 | 없음 |

**이 공통 그리드를 쓰는 소비자(전부 재사용 중, 변경 불필요)**
- `parse/funds.ts` L18 import → L374·L436·L762 `tableGridOf(table)` (자금사용 목적 표)
- `parse/structured-fields/treasury-bond.ts` L18 import → **L581** `expandTableRows(table[1])` (미상환 사채 표; L607 "셀은 병합(rowspan/colspan)을 편 그리드다" 주석)
- `capital-ledger-bond-table.ts` L19 import → **L592** `expandTableRows(tableHtml)` (원장 미상환 사채 표; L137 "병합셀 전개는 parse/tables가 SSOT")
- `parse/tables.ts` `findTable`/`tableGrids` → `parse/structured-context.ts`(L23 import)의 ACODE·회차 표 탐색 등
- 기존 시험: `test/capital-ledger-bond-round.test.mjs` L60 — `expandTableRows("<TABLE><TR><TD ROWSPAN=\"2\">A</TD><TD>B</TD></TR><TR><TD>C</TD></TR></TABLE>")` → `[["A","B"],["A","C"]]` (rowspan 전개 계약 고정)

### 1.2 공통 그리드를 쓰지 않는 행 단위 판독기(병합 취약/부분 처리)

| 파일·위치 | 방식 | 병합 처리 수준 | 이번 사건과의 관계 |
|---|---|---|---|
| **`parse/structured-readers.ts` L1008–1065 `extractTargetRecipients` 표 토크나이저** | `<TABLE>`·`<TR>` 토큰을 한 번에 훑어 행마다 `<TD|TH>` **물리 셀만** `stripMarkup` 텍스트로 저장(`tables[].rows`). `ROWSPAN`/`COLSPAN` **전개 안 함**. `tableId` = `<TABLE>` 여는 토큰 문서 순서(문서 1,294개) | **없음** | **직접 원인**: TR0 머리글 계약(nameCol=2, sharesCol=3, amtCol=4)을 물리 셀에 적용 → 물리 2셀인 TR2~5·7~10·12~14를 `r.length <= nameCol`(L1217)로 `continue` → 대상자 11행 누락. 금액 셀 `r1c4 ROWSPAN=5`도 TR2~5 행에 상속되지 않음 |
| `parse/structured-readers.ts` L2337–2400 `lastConsistentBondRowTerms` | 표를 `</TABLE>`로 자른 뒤 `<TR>` 물리 셀 파싱 + **`pendingRowspan` 카운터**(L2383–2396, `ROWSPAN`/`COLSPAN` 속성 문자열 존재 여부만) | 부분(병합으로 밀린 행에서만 숫자쌍 산술 일치 탐색) | 별건(전환가액·주식수 폴백). 그리드 아님 |
| `parse/structured-readers.ts` L389·L474·L527 | `shift = cells.length - dataCells.length` 만큼 왼쪽으로 당겨 읽기 | 부분(휴리스틱) | 가액조정 표 등 별건 |
| `parse/structured-readers.ts` L2894 | "라벨만 있는 행은 값이 다음 행에 있다(ROWSPAN 서식)" → `rows[index+1][0]` | 부분(휴리스틱) | 별건 |
| `parse/correction-table.ts` L291 `<TR>` 물리 셀 + L328–363 `carriedReason` | 셀 수가 머리글보다 적으면 오른쪽 끝 두 칸을 `정정 후`·`정정 전`으로 보고, 사유는 윗행에서 승계 | 부분(정정표 전용 휴리스틱) | 별건(정정사항 표). v2.2.8 범위 밖 제안 |
| `parse/structured-fields/conversion.ts` L264 | 열형 전환가액 표에서 `compact.length !== headerLen` 행은 **건너뜀** | 없음(병합 행 회피) | 별건 |
| `service.ts` L874 import `rowCells, tableRowsOf` → L2592·L3394·L3464·L3515·L3702·L3949·L4321·L4343 등 | `<TR>` 물리 셀 텍스트 | 없음 | 메시지 빌드 보조 스캔(별건) |
| `parse/structured-fields/issuance.ts` L139·181·211, `parse/structured-assemble.ts` L375·743, `parse/structured-context.ts` L79·443, `parse/treasury-bond-event.ts` L54 | `<TR>` 물리 행에서 라벨/ACODE/문구 매칭 | 없음(라벨 스캔) | 표 머리글"사채의 종류/회차" 스캔(구조-context L79)이 `EQUITY:15회` 오염원(02 §10) |
| `parse/funds.ts` L320·L339 | 표 머리글 후보에서만 물리 `<TR>` 사용(단위 행 탐지), 데이터는 `tableGridOf` | 부분 | 데이터 판독은 공통 그리드 사용 중 |
| `parse/document-attribution.ts` L1043·L1070 | 과거 인용 구역 `<TR>` 제거용 정규식 | 해당 없음 | 표 데이터 판독 아님 |

### 1.3 요약
- **논리 그리드 전개 구현체: `parse/tables.ts expandTableRows` 1벌.** 다른 파일에 복제된 ROWSPAN/COLSPAN 전개 코드는 **0건**(2026-12-06 P1-2 통합 이후). `lib` 쪽(disclosure-domain)에도 0건.
- 병합을 "전개"하는 곳은 그 1벌뿐이고, 나머지 7개 파일은 **부분 휴리스틱**이거나 병합을 **회피·무시**한다. 대상자 리더(`extractTargetRecipients`)는 후자다.

---

## 2. 공통 구현체 재사용 가능 여부

**결론: 재사용 가능(전면 재작성 금지). 단, 아래 5개 공백은 메타데이터 추가로 메워야 한다.**

| # | 공백(현재 `expandTableRows`) | 이번 결함에서의 결과 | 최소 보완 |
|---|---|---|---|
| G1 | **물리 셀 신원 없음** — 논리 셀에 원본(physicalRow, physicalCellIndex) 또는 문서 오프셋 없음 | 금액 셀이 어느 물리 셀에서 왔는지·같은 셀인지 추적 불가 → 증거 ID 불가 | `sourceCellId`(문서 오프셋 기반) + `originPhysicalRow/Col` |
| G2 | **상속 여부 없음** — 상속 셀도 일반 셀과 같은 `{tag,attrs,text}`(attrs에 원본 `ROWSPAN="5"`·`ACODE` 복사) | "원문에 그 행에 금액이 적혀 있었다"와 "위 셀이 덮었다"가 구별 안 됨 → 5명에게 금액 복사 vs 1명에게만 귀속 판단 불가 | `inherited: boolean`, `rowSpan/colSpan`, `anchorSourceCellId` |
| G3 | **금액 소유 범위 개념 없음** — 행 병합 셀을 텍스트로만 반복 | GROUP_TOTAL을 INDIVIDUAL처럼 읽음(EXT-V227-02) | `AllocationFact.amountOwnership`(INDIVIDUAL·GROUP_TOTAL·EVENT_TOTAL·UNKNOWN) + `amountSource` |
| G4 | **표 번호 네임스페이스 2개** — 리더 `tableId`(토큰 순서, 이 표 **222**) ≠ `tableGrids().index`(행 있는 표만, 이 표 **210**) | 같은 표를 222/210으로 부르면 증거 ID 불일치 | 표 식별은 `<TABLE>` **문서 오프셋**(`t<xmlStart>`)으로. `tableId`에 의존하지 않음 |
| G5 | **중첩 표 안전성 없음** — `expandTableRows`는 정규식 `<TR>…</TR>`을 전 표 HTML에 걸어 안쪽 표 행도 잡을 수 있음(`correction-table.flattenNestedTables`만 별도 처리) | 중첩 표가 있는 서식에서 행 수·열 위치 오염 가능 | 표 경계는 깊이 계산(문서 오프셋)으로 자르거나 사전 평탄화. 이번 fixture(표222)에는 중첩 표 0건(실측) |

- 재사용 판단: `expandTableRows`는 이미 3개 소비자(자금사용·미상환 사채·원장 미상환)와 회귀시험(1건)이 붙어 있다. 이 반환형을 깨지 않고 **선택 필드(옵션) 또는 추가 함수**로 G1–G2를 얹고, G3은 판정 계층(`parse/target-allocation.ts`·내부 판정)에 둔다. 새 그리드 구현체를 만들지 않는다.

---

## 3. 최소 설계안 — 물리 셀 ID · 상속값 · 소유 금액 분리

> 원칙(v8.21 §14): 병합 셀의 금액을 읽는 것 → **필요** / 모든 대상자에게 복사 → **금지** / 첫 대상자에게만 귀속 → **금지** / 원문 총액 삭제 → **금지**.

### 3.1 물리 셀 신원(문서 오프셋 기반, 표 번호 체계 무관)

```ts
type SourceCellEvidence = {
  documentId: string;        // 접수번호(예: 20260513000874)
  tableOffset: number;       // 문서 내 '<TABLE' 시작 오프셋 (이 fixture 표222 = 435700)
  physicalRow: number;       // 표 안 0-based 물리 TR (TR1 → 1)
  physicalCellIndex: number; // 그 TR 안 0-based 셀 순서 (TR1 금액 → 4)
  rowSpan: number;           // 원문 ROWSPAN (없음=1)
  colSpan: number;           // 원문 COLSPAN (없음=1)
  sourceCellId: string;      // `doc:<documentId>:t<tableOffset>:r<physicalRow>:c<physicalCellIndex>`
};
// 예: 370.0억원 셀 = doc:20260513000874:t435700:r1:c4 (이 셀 하나가 TR1~TR5를 덮음)
```

- `expandTableRows` 확장(비파괴 · 제안):
  ```ts
  type TableCellEvidence = TableCell & {
    sourceCellId: string; originPhysicalRow: number; originPhysicalCol: number; // anchor(colSpan 누적열)
    anchorPhysicalRow: number; anchorPhysicalCol: number;   // ROWSPAN 원본 위치
    rowSpan: number; colSpan: number; inherited: boolean;   // inherited = 이 행의 물리 셀이 아니라 위 행 ROWSPAN이 덮은 자리
  };
  export function expandTableRowsWithEvidence(tableHtml: string, origin: { documentId: string; tableOffset: number }): TableCellEvidence[][]
  // 기존 expandTableRows(): TableCell[][] 는 그대로 유지(= expandTableRowsWithEvidence(...).map(기존 형태로 투영)
  ```
- 표 번호(`tableId`/`gridIndex`)는 증거 ID에 쓰지 않는다. 기존 `tableId`(222)는 내부 로그·`tableMeta` 호환용으로만 남긴다(G4).

### 3.2 상속값과 소유 금액의 분리 — 내부 사실 모델(공개 JSON 아님)

```ts
type TemporalRole = "CURRENT" | "HISTORICAL" | "BEFORE" | "AFTER" | "CONDITIONAL" | "UNKNOWN";
type AmountOwnership = "INDIVIDUAL" | "GROUP_TOTAL" | "EVENT_TOTAL" | "UNKNOWN";

interface AllocationFact {
  documentId: string;
  eventId: string | null;
  temporalRole: TemporalRole;      // 표222·현재 공모: HISTORICAL
  recipientName: string | null;    // 대상자 행의 이름(문리 셀 자신의 값)
  shares: number | null;           // 물리 셀 자신의 값(TR2~5는 2열 행의 값)
  amountKRW: bigint | null;
  amountOwnership: AmountOwnership;
  amountSource: SourceCellEvidence | null; // 금액 셀의 물리 신원(상속돼도 원본 셀 하나)
  valueInheritance: { date: SourceCellEvidence | null; reason: SourceCellEvidence | null }; // 날짜·사유는 상속값으로 승계
  identityProven: boolean; allocationProven: boolean;
}
```

**소유 범위 판정 규칙(근거 기반, 특정 회사·표 하드코딩 없음)**
1. 금액 셀의 `rowSpan`(또는 논리 그리드에서 그 `sourceCellId`가 덮는 **서로 다른 대상자 행 수 N**)을 센다.
2. N = 1 → `INDIVIDUAL` (그 대상자 한 명의 금액; 단일 대상자 블록의 총액이기도 함 — 표222 TR15~18).
3. N ≥ 2 → `GROUP_TOTAL` (같은 변경 블록 대상자 N명의 합계; 표222 TR1~5·TR6~10 N=5, TR11~14 N=4). **금액 사실은 1개만 보존**하고 대상자 행에는 금액을 복제하지 않는다.
4. 금액 셀이 대상자 행이 아니라 **`합계`/`총액` 행 또는 사건 제목·표 전체를 덮는 셀**이면 `EVENT_TOTAL`.
5. 금액 열이 비어 있고 주식수×발행가로만 만든 금액이면 `amountOwnership: UNKNOWN` + `allocationProven:false`(추정 귀속 금지).

**금액 값 산출(내부)**
```ts
function individualAmount(fact: AllocationFact): bigint | null {
  if (!fact.identityProven || !fact.allocationProven) return null;
  if (fact.amountOwnership !== "INDIVIDUAL") return null; // GROUP_TOTAL·EVENT_TOTAL은 개인 금액 아님
  return fact.amountKRW;                                    // 원문 총액 자체는 별도 보존·삭제 금지
}
```

### 3.3 리더 최소 변경(제안 — 이번 조사에서 미구현)

- `parse/structured-readers.ts extractTargetRecipients`: 표별 물리 `<TR>` 토크나이저 대신 **`expandTableRowsWithEvidence`(공통 그리드)** 로 논리 행을 만든다.
  - 머리글 행(물리 TR0)의 열 계약(nameCol·sharesCol·amtCol)은 논리 열 인덱스로 그대로 사용(표222는 COLSPAN 없음 → 물리=논리 5열; 표228은 COLSPAN=2 → 논리 8열로 맞아 TR1의 6셀 밀림이 해소).
  - 대상자 행 판독: `inherited === true`인 이름 칸은 머리글 반복·상속으로 보아 건너뛰되, **이름·주식수는 물리 셀 자신의 값**(TR2~5의 0열 이름, 1열 주식수)을 읽는다 → 18행 확보.
  - 금액: `amountSource.sourceCellId`로 묶어 **한 번만** 금액 사실 생성. `rowSpan`이 덮는 대상자 행 수로 `INDIVIDUAL`/`GROUP_TOTAL` 판정(§3.2). 같은 `sourceCellId` 금액을 행마다 복제하지 않는다.
  - 날짜·변경사유: `inherited` 값 승계(대상자 행의 문서 문맥으로만 보존).
- `parse/target-allocation.ts`: 기존 `AllocationInputRow`에 `amountOwnership`·`amountSourceCellId`를 더해 판정·trace evidenceId에 쓴다(현재 `recipient:N:table:222` → `recipient:<...>:cell:<sourceCellId>`).
- **공개 `structured` 계약·저장 정책은 이번 설계 범위 밖**(공개 필드 변경은 별도 승인). GROUP_TOTAL 금액을 공개 `recipientDetails[].investmentAmount`에 어떻게 둘지는 미결 정책 P-C(02 문서 §11).

### 3.4 하지 않을 것
- `funds.ts`·`treasury-bond.ts`·`capital-ledger-bond-table.ts`의 기존 `expandTableRows` 사용은 그대로 둔다(무변경).
- `correction-table.ts`의 `carriedReason`, `lastConsistentBondRowTerms`의 `pendingRowspan`은 별개 휴리스틱 — v2.2.8에서 건드리지 않는다(필요 시 후속).
- 특정 회사·공시·표 번호·`370.0억원` 같은 값 하드코딩 금지.

---

## 4. 검증 연결 (v8.21 §15.1 시험과의 대응)

| 시험(v8.21 §15.1) | 이 설계에서 성립하는 근거 |
|---|---|
| OWN-01 (5명, 금액 ROWSPAN 5) | §3.2 규칙 3: N=5 → GROUP_TOTAL 1건, 대상자 5행 보존 |
| OWN-02 (5명, 개별 금액 5개) | N=1 셀 5개 → INDIVIDUAL 5건 |
| OWN-03 (그룹 총액+개별 금액 혼재) | `sourceCellId`가 다른 사실로 분리, 합계 근거에서 GROUP_TOTAL 중복 합산 금지 |
| OWN-04 (날짜 ROWSPAN, 금액 개별) | `valueInheritance.date` 승계 + 금액 N=1 INDIVIDUAL |
| OWN-05 (이름 ROWSPAN, 배정 3회) | 이름 상속 칸에 `inherited:true`를 남겨 각 배정 사실(행)을 유지 |
| OWN-06 (COLSPAN 합계 표기) | `colSpan>1` 셀은 `EVENT_TOTAL` 후보로, 개인 금액으로 오인 금지 |
| OWN-07 (병합 셀 내부 빈칸) | 빈 칸은 금액 `null`(0원 생성 금지) |
| OWN-08 (병합 셀+페이지 분할) | 같은 스키마·같은 `sourceCellId`/표 계약일 때만 승계 |

---

## 5. 근거 파일 지문 (v227 격리 트리)

| 파일 | sha256 | 비고 |
|---|---|---|
| `parse/tables.ts` | `cd5c964162be2ecc7013155e3958d72e4e368201e86cc16c0746a3956c5d72da` | 공통 그리드 SSOT (`/workspace/dart` HEAD와 동일 `c70eb8b9…56897` 아님 — v22x 격리 트리 판본) |
| `parse/structured-readers.ts` | `b28bd6a82e76e035d6b42369055a9c26003e25eb37bab5bdf48af3c9d65aedad` | changed-files.txt 일치 |
| `parse/structured-fields/treasury-bond.ts` | `9bec8650d81437c1be5b114664d33567918f7fcd873d8d104a8984e8099f4217` | 공통 그리드 소비 |
| `capital-ledger-bond-table.ts` | `8d779d5dacce0c42d6bb025895ba6954f4f1161729bee31a4073fb6e57d39e03` | 공통 그리드 소비 |
| `parse/funds.ts` | `d7f559cd0e1691bf86ec2d96d5294c04f12c0d82032942a3acaa02a51555a1b4` | 공통 그리드 소비 |
| `parse/correction-table.ts` | `611e39ccdf3a08e70f9fba57cf88db3f9e4e3e0454d91b67acb27c4ffe49f8b7` | carriedReason 휴리스틱 |
| `parse/structured-fields/conversion.ts` | `02d60dda483ce05705a7f608952235bb94267273e80301c2a2aa5af514755748` | 병합 행 회피(L264) |
| `test/capital-ledger-bond-round.test.mjs` | — | `expandTableRows` ROWSPAN 시험 L60 |

재현: `grep -rn -i 'rowspan\|colspan' /workspace/.tmp/d03_v821_abf/v227tree/artifacts/api-server/src --include='*.ts'`, `grep -rln '<TR\\b' …/src --include='*.ts'` (12파일). 임시 폴더 `/workspace/.tmp/d03_v821_abf/`는 종료 시 삭제한다.
