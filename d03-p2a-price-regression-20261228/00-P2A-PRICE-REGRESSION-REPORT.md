# D-03 P2-A — 정상 발행가액 회귀 교정 보고 (`EXT-P1-01`, BLOCKER)

- 작성: 2026-12-28 (Asia/Seoul) · 격리 단일 담당
- 승인 근거: 사용자 승인(`#175215`) · 외부 독립 기술감사 `v8.30` §4 `EXT-P1-01` · §14 `[P2-A]`
- 범위: `EXT-P1-01` 정상 발행가액 회귀(`dart-template.test.mjs:3057, 3258`)의 원인 확정·최소 교정 · `v8.30 PR-01~16` 양방향 회귀 시험
- 제품 저장소 `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** 영구 읽기 전용(변경 0). 감사 저장소 `rhk103/DART-`·기존 `downloads/d03-p1*` 동결 증거 무변경.
- 격리 작업 사본: `/workspace/.tmp/d03_p2a/` (제품 HEAD `git archive` → `cumulative-diff-from-product-head.patch` 53파일 → `p1d-from-auths.patch` 11파일 = P1-D 기준선, 작업 종료 후 삭제).
- 산출물 위치: `/workspace/downloads/d03-p2a-price-regression-20261228/` (비순환 `SHA256SUMS.txt` 검증 완료)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 3기준선 재현 | 제품 HEAD **PASS(1387)** · AUTH-S **FAIL(null≠1387)** · P1-D **FAIL(null≠1387)** — dart-client dist 지문 3기준선 동시 일치 |
| 최초 회귀 유입 단계 | **v225** (`dart-main-d03-v225-impl-20261226`, `REV224-M03·EXT-V224-14`). v225 이전 V1~V224 **전부 PASS**, V225부터 FAIL, S0(=v225 스냅샷)~S8(AUTH-S) 전부 FAIL |
| 근본 원인 | **증거 생산 오류**. v225이 `alignIssuePriceWithFunding`을 “문서 어딘가 동일 숫자 존재” → `supportsIssuePrice(collectPriceEvidence(...))` 게이트로 바꿨는데, `collectPriceEvidence`가 펼친 **텍스트 줄**에서 역할 어휘만 찾아 **정정 비교표의 물리 셀**(`보통주식 (원) | 1,527 | 보통주식 (원) | 1,387`, 상위 절 제목 생략)에서 근거를 **하나도 만들지 못함** → 적격 issue-price 근거 0 → `supportsIssuePrice(1387)=false` |
| 교정 | 물리 표(TR/TD·ROWSPAN/COLSPAN) 격자에서 정정 비교표의 **정정 전/후 열 의미·행·열 제목·주식종류**를 복원해 `PriceEvidence`를 생산(`collectTablePriceEvidence`)하고, 같은 근거를 `supportsIssuePrice`·`alignIssuePriceWithFunding`·조립(원문 보존)·충돌 보류에 공통 투입. 문장형 `1주당 발행가액은 N원` 라벨 복원 및 유상증자 문서의 전환가액→보통주 발행가 승격 차단(PR-08) 포함 |
| 변경 파일 | **6파일** (+976/−11), `p2a-from-p1d.patch` sha256 `733dd7479e8f28a4eaac6ef7d53fb944491fff03c3d38f6bc6734461401d6dd6` (67,189 B), 깨끗한 P1-D 트리 `git apply --check` **OK** |
| `dart-template.test.mjs` | 기존 기대값·시험 파일 **무수정**, 격리 PG18.7에서 **72/72 PASS** (P1-D 기준선 70/72) — 패치 적용 독립 트리에서도 72/72 |
| `PR-01~16` (+경합·대조군) | **18/18 PASS** (P1-D 기준선 1/18 PASS) · 변이 10/10 **KILLED** |
| 정적·빌드·골든 | `tsc --noEmit` exit 0 · `node build.mjs` exit 0 · 실공시 63건 structured 필드 해시 **P1-D↔P2-A diff 0** (changedDocs 0, keyOrder 동일) |
| 경계 | `/workspace/dart` HEAD·tree·status 무변경(`?? BLOCKED.md`, `?? reports/`) · 운영 DB·외부 수집·실발송·AI 호출 0 |

---

## 1. 3기준선 재현 (`dart-template.test.mjs:3038`·`3120` 픽스처, 동일 입력)

시험 입력(정정 유상증자 비교표):
```html
<TABLE>
  <TR><TD>1. 신주의 종류와 수</TD><TD>정정 전</TD><TD>정정 후</TD></TR>
  <TR><TD>보통주식 (주)</TD><TD>1,309,757</TD><TD>보통주식 (주)</TD><TD>1,441,961</TD></TR>
  <TR><TD>운영자금(원)</TD><TD>1,999,998,939</TD><TD>1,999,999,907</TD></TR>
  <TR><TD>보통주식 (원)</TD><TD>1,527</TD><TD>보통주식 (원)</TD><TD>1,387</TD></TR>
  <TR><TD>2. 1주당 액면가액</TD><TD>205</TD></TR>
  <TR><TD>증자전 발행주식총수 (주)</TD><TD>보통주식 (주)</TD><TD>5,276,050</TD></TR>
</TABLE>
```

| 기준선 | dart-client dist sha256 | 시험 | structured.issuePrice |
|---|---|---|---|
| 제품 HEAD `2d06f523` | `692cf83cff2e94cb1c353b5a3ad9bbb170b24989d78f0722b1a97ceecb953f5f` | **PASS** (`ok 1`) | **1387** |
| AUTH-S (HEAD+53파일 누적패치) | `8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f` | **FAIL** (`null !== 1387`) | null |
| P1-D (AUTH-S+`p1d-from-auths.patch`) | `27e42a0d0f2c95ea3ddd2a7e233d4fe35a8a53bcf593681b2e9f1890eed32c7b` | **FAIL** (`null !== 1387`) | null |

- 지문 3/3 = 감사 `v8.30` §3·P1-C/P1-D 보고서 동결값과 일치. 근거: `results/repro-three-baselines.json`, `logs/repro-{head,auths,p1d}.log`.
- P1-D에서 **격리 PG18.7** `dart-template.test.mjs` 72시험 실행: **70 PASS · 2 FAIL** (`not ok 58`, `not ok 60`, `null !== 1387`) — P1-C 로그와 동일 재현(`logs/dt-p1d-pg18.log`).

---

## 2. 패치 계보 비셋 — 최초 회귀 유입 단계 = **v225**

전 단계를 각각 격리 트리로 복원·빌드(`node build.mjs`, exit 0 전 단계)·동일 시험 실행:

### 2.1 v226 이전 계보 (각 패키지 `patched/src` 스냅샷 덮어쓰기 — S0 복원 방식과 동일)

| 단계 | 패키지 | dart-client(앞12) | 결과 |
|---|---|---|---|
| V1 | dart-main-d03-impl-20261224 | 7ba16f43a20a | PASS |
| V2 | dart-main-d03-v2-impl-20261225 | b0c711c1fe3d | PASS |
| V21 | dart-main-d03-v21-impl-20261225 | f7bb25f679de | PASS |
| V22 | dart-main-d03-v22-impl-20261225 | 5f3cee52df9f | PASS |
| V221 | dart-main-d03-v221-impl-20261225 | 822f2757d088 | PASS |
| V222 | dart-main-d03-v222-impl-20261226 | c9a3fc818f4e | PASS |
| V223 | dart-main-d03-v223-impl-20261226 | b4cd459b8579 | PASS |
| V224 | dart-main-d03-v224-impl-20261226 | 7469136d3d00 | PASS |
| **V225** | **dart-main-d03-v225-impl-20261226** | **fdcbc73cdb48** | **FAIL ← 최초 유입** |

### 2.2 v226 이후 체인 (S0~S8, `patch-chain-manifest.json` 순서 그대로)

| 단계 | label | dart-client(앞12) | 결과 |
|---|---|---|---|
| S0 | v225 patched 스냅샷 | fdcbc73cdb48 | FAIL |
| S1 | v226 | 249bc7328d75 | FAIL |
| S2 | v227 | aadce063d3ee | FAIL |
| S3 | v228 | d6f54899723a | FAIL |
| S4 | v228-RC1 | 7fcd855efae0 | FAIL |
| S5 | v228-RC2 | d87a322daeec | FAIL |
| S6 | RC2+Δ | d87a322daeec | FAIL |
| S7 | RC2+Δ+AUTH(cand) | d87a322daeec | FAIL |
| S8 | AUTH-S | 8b21e1b37f40 | FAIL |

- S8 트리는 AUTH-S 복원 트리와 `diff -rq` 완전 일치(src/test/build.mjs 0차이) — 체인 재구성 정합 확인.
- 상세: `results/bisect-lineage.json`, `logs/bisect/*.log`.
- **최초 유입 변경(v225, REV224-M03·EXT-V224-14)**: `parse/structured-align.ts` `alignIssuePriceWithFunding`의
  `haystacks.some((text) => text.includes(formatted) || text.includes(String(unit)))` →
  `supportsIssuePrice(unit, scope, collectPriceEvidence(documentText, scope), documentText)` 로 교체.
  (P1-C 보고서가 “8단계 중 미규명”으로 남긴 지점이 v225로 확정 — v226~AUTH-S/P1-D는 유입 단계가 아니라 이미 깨진 상태를 유지·부분 보강한 단계.)
- v226 이후의 변경(예: U-R1d scopeIdentity 실사건·증권 ID)은 이 문서에서 `eventProven=true·securityProven=true`로 정상 통과 — 추가 탈락 요인이 아니다.

---

## 3. 정확한 탈락 조건 추적 (원문 물리 셀 → … → 저장 메시지)

| 단계 | 관측 | 판정 |
|---|---|---|
| ① 원문 물리 셀 | `<TR><TD>보통주식 (원)</TD><TD>1,527</TD><TD>보통주식 (원)</TD><TD>1,387</TD></TR>` + 머리글 `1. 신주의 종류와 수 | 정정 전 | 정정 후`. 문서 어디에도 `신주 발행가액`·`발행가액` 문구 없음(정정 비교표에서 절 제목 생략, 값 행 라벨 반복 서식) | 셀 값 1,387은 실제로 존재하나 **역할 어휘가 없음** |
| ② 행·열 헤더 | 열 의미 = `정정 전`(1,527) / `정정 후`(1,387). 행 의미 = `보통주식 (원)`(주당 원 단위, 주식수 `(주)` 아님). 같은 문서 `2. 1주당 액면가액 205`로 액면가와 구분 | 정정 후·보통주 가격 후보. 물리 셀에서 이 문맥을 복원하는 리더가 없었음 |
| ③ 정정 전/후 | `1,527`은 정정 전, `1,387`은 정정 후 | 현재 사건 발행가는 1,387 |
| ④ 사건·증권·주식종류 | scopeIdentity `event:20260916000351:share_issuance:EQUITY:unknown-round:CURRENT:other` · `security:…:share:share:unknown-round:CURRENT`, `eventProven=true`·`securityProven=true` · `isRightsIssueDocument=true` · 대상 주식종류 보통주 | 귀속 게이트는 정상(탈락 원인 아님) |
| ⑤ 가격 역할 | v2.2.5 `PriceEvidence.role`: 기존 텍스트 스캐너 `ISSUE_PRICE_LABEL`은 `발행가액·모집가액·공모가(격)·주당 가액·단가`만 인정. `보통주식 (원)`은 역할 어휘가 아니어서 스캔되지 않음 | 역할 판정 이전에 **근거 생산 0건** |
| ⑥ 증거 생산 | `collectPriceEvidence(documentText, scope)` = **`[]`**. `rawDocument` 전문 스캔도 동일(같은 텍스트 형식). `hasNumberOfValue(text,1387)=true`이지만 숫자 존재는 v225부터 근거로 쓰지 않음 | 증거 생산 실패 |
| ⑦ `supportsIssuePrice(1387, scope, [], text)` | `eligible=[]` → false. 폴백 문장 정규식(`발행가액 … 1,387`)도 어휘 부재로 불일치 | 판정 함수는 **받은 근거가 없어** false (정상 동작) |
| ⑧ `alignIssuePriceWithFunding` | `unit = 1,999,999,907 / 1,441,961 = 1,387`(정수·범위 OK), `supportedByConversionTerms=false`(conversionPrice null) → `issuePrice` 미기입(null 유지) | 최종 structured issuePrice **null** |
| ⑨ 최종 structured → 저장 메시지 | `structured.issuePrice=null` → 렌더러 `발행가 : 1,387원` 미출력 → `dart-template` 58(`1,387` 기대) · 60(저장 메시지) FAIL | 회귀 확정 |

**증거 생산 오류 vs 판정 오류 구분**: 판정 함수 `supportsIssuePrice`는 계약대로 동작한다(같은 근거를 주면 `supportsIssuePrice(1387)=true`, 정정 전 1,527은 BEFORE 열 의미로 거절). 문제는 **증거 생산 계층**(`collectPriceEvidence`)이 텍스트 줄만 보고 물리 표의 행·열·주식종류·정정 단계 문맥을 복원하지 못한 것이다. → 교정은 증거 생산(물리 표 리더)에 두고, 판정·게이트는 강화 방향으로만 보완했다(제거·완화 0).

### 3.1 같은 회귀 계열 추가 확인 2건 (테스트 60 두 번째 실패와 연동)

1. **문장형 안내공시 (3,650원 소실)** — `유상증자 발행가액 안내공시` 원문 `1주당 발행가액은 3,650원을 수량의 1단위로 결정했습니다.`
   - HEAD는 `unitPrice`(무라벨 정규식 `([\d,]+)원을? 수량의 1단위`)로 3,650을 읽었지만, D-03 계보에서 `unitPrice`가 “P6 전자등록 수량 단위 금액은 가격이 아니다”로 후보에서 제외됨 → P1-D `null`.
   - 기존 텍스트 스캐너도 `1주당 발행가액은 3,650원`을 놓침(라벨 앞 `1주당`·라벨 뒤 조사 `은`이 패턴 밖).
   - 교정: **역할 어휘가 숫자 바로 앞**인 문장만(`(?:1주당|주당)? 발행가액은 N원`) 근거·원문 값으로 인정. 무라벨 `10,000원을 수량의 1단위` 문장은 종전대로 발행가가 아니다(회귀 방지 — PR-13에서 음성 확인).
2. **PR-08 — 유상증자 문서의 전환가액이 보통주 발행가로 자동 승격** — P1-D에서 `1. 신주의 종류와 수` 구조의 유상증자 문서에 `전환가액 5,000`(조달액÷주식수=5,000)만 있으면 `supportedByConversionTerms`가 `issuePrice=5,000`을 채우고 있었다. 사채(전환사채 등) 서식에서만 유지되어야 하는 기존 계약이므로 **유상증자 문서에는 적용하지 않도록** 차단(사채 63건 골든 영향 0).
3. **PR-11 — ROWSPAN·COLSPAN 머리글 정정표에서 정정 전 1,527 선택** — `6. 신주 발행가액` 절 제목이 ROWSPAN 셀로 다른 행에 붙은 서식에서 상류 추출(`rightsIssuePrice` 평문 폴백)이 정정 전 값 1,527을 먼저 집었다. 물리 표에서 정정 후 1,387이 유일하게 확정되고 추출 raw가 정정 전 후보값과 같으면 정정 후 값으로 바로잡는다(정정 전 후보·정정 후 후보 둘 다 보존 확인).

---

## 4. 최소 충분 교정 내용

### 4.1 `parse/price-evidence.ts` (주 변경)

- `PriceEvidence` 확장(내부 근거, 공개 계약 아님 — 기존 필드 유지):
  - `role`: `"issue-price" | "conversion-price" | "share-count" | "reference" | "par-value"` (`par-value` 추가)
  - `revisionSide?: "AFTER" | "BEFORE" | "NOT_APPLICABLE" | "UNKNOWN"`
  - `shareClass?: "COMMON" | "PREFERRED" | "OTHER" | "UNKNOWN"`
  - `headerPath?: readonly string[]`, `tableId?: string`, `cellId?: string`
- `collectPriceEvidence`(기존 텍스트 스캐너): 기존 근거에 `revisionSide:"NOT_APPLICABLE"`, `shareClass:"UNKNOWN"` 부여. `ISSUE_PRICE_LABEL`에 `(?:1주당|주당)` 허용, 라벨 뒤 조사(`은·는·이·가·을·를·으로·로·의`) 허용 — 문장형 `1주당 발행가액은 3,650원`만 잡기 위한 최소 확장(라벨 없는 숫자·타 역할 숫자는 그대로 배제).
- **신설 `collectTablePriceEvidence(html, scope, { equityRightsIssue? })`**:
  - 최상위 표를 물리 격자로 복원(TR/TD/TH/TE/TU, **ROWSPAN/COLSPAN** 점유 칸 채움, 중첩 표는 안쪽부터 평문화).
  - 같은 머리글 행에 `정정 전`·`정정 후` 머리글이 있어야 정정 비교표로 인정. 열 의미는 **위치가 아니라 머리글 문구**로 매핑(열 순서 반전 허용 — PR-12). 값이 반복 행 라벨 뒤에 놓인 서식(`보통주식 (원) | 1,527 | 보통주식 (원) | 1,387`)은 왼쪽에서 가장 가까운 정정 열 의미를 따르되 사이에 다른 숫자 셀이 있으면 `UNKNOWN`(귀속 미확정 → 비사용).
  - 가격 역할은 **행 라벨(가까운 순) → 절 제목 → 표 머리글(먼 순)** 경로에서 판정: `액면가액`=par-value · `전환/행사/교환가액`=conversion-price · `기준주가·기준가격·시가·유통주식수·발행주식총수`=reference · `신주 발행가액·발행가액·모집가액·공모가·주당 가액·단가`=issue-price. `ROWSPAN` 절 제목(`6. 신주 발행가액`)은 그 셀이 덮는 행에만 보이고 전역 표 제목으로 번지지 않게 제외(PR-11).
  - 유상증자 문서에 한해, 다른 가격 역할 어휘가 없는 **주식종류 `(원)` 행**(`보통주식·기타주식·우선주식 (원)`)을 `신주 발행가액` 하위 행으로 판정(DART 유상증자결정 서식) — `shareClass`=COMMON/PREFERRED/OTHER.
  - `sourceId = table-price:t{표}:r{행}:c{열}`, `cellId`, `headerPath`, `tableId` 보존.
- **신설 `issuePriceSupportCandidates(candidates, scope)`**: `role==="issue-price" && eligibility==="eligible" && revisionSide !== "BEFORE" && revisionSide !== "UNKNOWN"` + 주식종류 분리(보통주 근거가 있으면 보통주만, 없을 때만 기타·우선주).
- `supportsIssuePrice`: `eligible` 산정을 `issuePriceSupportCandidates`로 교체(BEFORE/UNKNOWN·타 역할·타 주식종류 비사용). 폴백 문장 정규식·undetermined 차단은 그대로.
- **신설 `resolveTableIssuePriceEvidence(candidates, scope)`**: 물리 표의 발행가 후보 중 정정 후 적격 값이 **정확히 1개면 `resolved`**, **2개 이상 다르면 `conflict`(보류)**, 없으면 `none`. `beforeValues`(정정 전 후보값)도 반환해 상류가 정정 전 값을 집었는지 판별.

### 4.2 `parse/structured-align.ts`

- `alignStructuredFields` 입력에 `isRightsIssueDocument?: boolean` 추가, `mainDoc`+`attribution.forbiddenSpans`로 **현재 사건 구역 HTML**(`buildCurrentScopeHtml`, 과거 인용 Z90-2 제외)을 만들어 `alignIssuePriceWithFunding` 6번째 인자 `{ scopeHtml, isRightsIssueDocument }`로 전달.
- `alignIssuePriceWithFunding`: `evidence`에 `collectTablePriceEvidence(scopeHtml, scope, { equityRightsIssue })` 추가. 물리 표 후보가 `conflict`면 산술 일치로 하나를 고르지 않고 **보류**(early return). `supportedByConversionTerms`는 `isRightsIssueDocument !== true`일 때만(사채 서식 기존 계약 유지, 유상증자 전환가액 승격 차단 — PR-08).

### 4.3 `parse/structured-assemble.ts`

- `tableIssuePrice = resolveTableIssuePriceEvidence(collectTablePriceEvidence(currentMainDoc, scopeIdentity, {equityRightsIssue:true}), scopeIdentity)` — 유상증자 문서·scopeIdentity 있을 때만.
- `issuePrice` 조립:
  1. `raw`(기존 추출) 또는 `statedIssuePrice`(기존 문장)가 null일 때, 물리 표 정정 후 값이 유일(`resolved`)하면 **원문 값 그대로** 채택(산술 불일치여도 원문 보존 — PR-14. 기존 `checkExtractedIntegrity`가 `issuePrice×newShares` 충돌 근거를 남김).
  2. `raw`가 물리 표의 **정정 전(`beforeValues`)** 값이고 정정 후 `resolved`가 다르면 정정 후 값으로 바로잡음(PR-11).
  3. `statedIssuePrice`에 `(?:1주당|주당)? 발행가액은 N원` 문장형 라벨 추가(3,650원 안내공시 복원, PR-13).

### 4.4 `dart-client.ts`

- `alignStructuredFields({...})` 호출에 `isRightsIssueDocument: state.isRightsIssueDocument === true` 1줄 추가.

### 4.5 `build.mjs`

- `src/dart-bot/parse/price-evidence.ts`를 별도 번들 산출 entry에 추가(회귀 시험이 내부 근거 모듈을 직접 검증). 기존 `dart-client.mjs`·`service.mjs` 번들 내용에는 영향 없음(빌드 후 지문으로 확인).

### 4.6 신설 시험 `test/d03-p2a-price-regression.test.mjs`

- `PR-01`~`PR-16` + `PR-Conflict` + `PR-Control` **18시험**. `parseReportDocumentHtml`(dist)만으로 DB·네트워크 없이 실행. 일부 시험은 `collectTablePriceEvidence`·`supportsIssuePrice`·`resolveTableIssuePriceEvidence`를 직접 호출해 역할·정정 열·주식종류·충돌 보류를 단위 검증.
- 기존 시험 파일·기대값·골든 스냅샷·동결 패키지 **무수정**.

### 4.7 금지 항목 준수 확인

- `1387` 및 개별 공시 예외 하드코딩 **0** — PR-02에서 임의 숫자 조합 3종(2,345,678×1,821 / 987,654×4,321 / 500,000×999) 일관 채택 확인.
- 문서 내 동일 숫자 존재만으로 채택 **없음**(PR-15: 전환가액·기준주가·액면가액 1,387만 있을 때 issuePrice null).
- `조달액÷주식수` 자동 확정 **없음**(PR-10: 산술 1,387 정수여도 원문 가격 근거 0 → null).
- 가격 역할·사건 귀속 방어 게이트 **제거 없음**(오히려 정정 전/UNKNOWN·타 역할·타 주식종류·타 사건 제외 추가).
- 기존 시험 기대값·골든 임의 변경 **0**.

### 4.8 P2-C / P2-G 통합용 변경 소유권·인터페이스

| 파일 | P2-A 변경 | 다른 P2와의 관계 |
|---|---|---|
| `parse/price-evidence.ts` | 위 4.1 신설·확장 | P2-C 계획에 동일 파일 없음. P2-C가 `structured-context.ts`(D03-FU-03 잔여)를 건드려도 파일 겹침 없음 |
| `parse/structured-align.ts` | 입력 필드 `isRightsIssueDocument?: boolean` 추가(옵션), `alignIssuePriceWithFunding` 6번째 옵션 인자 `{ scopeHtml?, isRightsIssueDocument? }`(기존 호출 호환) | P2-C가 문맥 판정을 추가로 넘겨야 하면 `alignStructuredFields` 입력의 `attribution`/`scope`를 그대로 재사용 |
| `parse/structured-assemble.ts` | `tableIssuePrice` 지역 계산 + issuePrice 분기 3곳 | P2-C의 `structured-context.ts` 산출 필드(`currentMainDoc`·`scopeIdentity`·`isRightsIssueDocument`)만 소비, 수정 없음 |
| `dart-client.ts` | `alignStructuredFields` 호출 인자 1줄 | P2-C가 같은 호출부를 수정하면 해당 1줄 병합 주의 |
| `build.mjs` | parse entry 1줄 | P2-C가 새 모듈을 export하면 인접 줄에 추가 |
| `test/d03-p2a-price-regression.test.mjs` | 신설 | 독립 파일 |

---

## 5. 검증 결과

### 5.1 `dart-template.test.mjs` — 기존 기대값·파일 무수정, **72/72 PASS**

- 격리 **PostgreSQL 18.7** (공식 PGDG trixie-pgdg `postgresql-18=18.7-1.pgdg13+5` + Debian trixie lib 5종, Packages 인덱스 SHA256 대조 후 `dpkg-deb -x`로 `.tmp` 전개만, 시스템 설치 0, 127.0.0.1:55432, 종료·삭제) + egress 차단 preload(비루프백 ENETUNREACH)에서 실행.
- **P1-D 기준선**: 72 tests · 70 pass · 2 fail (58·60) — `logs/dt-p1d-pg18.log`
- **P2-A 교정 트리**: **72 tests · 72 pass · 0 fail · 0 skip** — `logs/dt-p2a-pg18-final.log`
- **패치 적용 독립 트리**(깨끗한 P1-D + `p2a-from-p1d.patch`만 적용해 빌드): **72 tests · 72 pass** — `logs/dt-applycheck-pg18.log`
- 참고: PGlite(단일 연결)에서도 실행 가능하나 동시성 시험(14)이 PGlite 특유로 실패해(69/72) 최종 판정은 실 PG18.7만 사용.

### 5.2 `PR-01~16` 양방향 회귀 시험 — 전후 대조

| ID | 입력 | 기대 | P1-D(전) | P2-A(후) |
|---|---|---|---|---|
| PR-01 | 정정 후 발행가 1,387 (공백 유/무·제품 픽스처) | 1,387 | FAIL(종단) | **PASS** |
| PR-02 | 같은 셀 구조, 임의 정상 숫자 조합 3종 | 변경된 가격 | FAIL(종단) | **PASS** |
| PR-03 | 정정 전·후 서로 다른 가격(1,527/1,387, 1,527/2,345) | 정정 후 | FAIL(종단) | **PASS** |
| PR-04 | 정정 전 열에만 1,387 (조달액÷주식수=1,387 일치) | 승격 금지(null) | 종단 PASS · 증거모듈 부재로 FAIL | **PASS** |
| PR-05 | 현재 보통주 1,387 + 과거 인용 CB 5,000 / 현재 가격 없음+과거 CB 5,000(산술 일치) | 현재 보통주 1,387 / null | FAIL(종단) | **PASS** |
| PR-06 | 보통주 1,250·우선주 2,500 동시 / 기타주식만 2,500 | 주식종류 분리(1,250 / 2,500) | FAIL(종단) | **PASS** |
| PR-07 | 액면가만(일반 행 / 정정표 절 제목 `2. 1주당 액면가액`) | 승격 금지(null) | 종단 PASS · 증거모듈 부재로 FAIL | **PASS** |
| PR-08 | 유상증자 문서에 전환가액 5,000만(산술 일치) / CB 서식 대조군(20261012000502) | null / 사채 기존 계약 2,500 유지 | FAIL(종단, 5,000 승격) | **PASS** |
| PR-09 | 과거 인용 표의 1,387이 산술 일치 | 현재 귀속 금지(null) | 종단 PASS · 증거모듈 부재로 FAIL | **PASS** |
| PR-10 | 조달액÷주식수=1,387, 원문 가격 행 없음 | 확정값 생성 금지(null) | 종단 PASS · 증거모듈 부재로 FAIL | **PASS** |
| PR-11 | ROWSPAN/COLSPAN 상위 제목 정정표 | 정정 후 1,387 복원 | FAIL(종단, 1,527) | **PASS** |
| PR-12 | 정정 후·전 열 순서 반전 | 열 의미대로 1,250 | FAIL(종단) | **PASS** |
| PR-13 | AI 실패 경로 저장 메시지(`발행가 : 1,387원`) + 문장형 `1주당 발행가액은 3,650원` + 무라벨 `10,000원을 수량의 1단위` 음성 | 원문 가격 유지(3,650) / 무라벨 null | FAIL(종단) | **PASS** |
| PR-14 | 정정 후 1,387 vs 조달액 2,739,725,900(÷주식수=1,900) | 1,387 보존 + `issuePrice×newShares` 충돌 기록 | FAIL(종단) | **PASS** |
| PR-15 | 1,387이 전환가액·기준주가·액면가액에 반복 / 발행가 행 추가 | 역할별 독립(없으면 null, 있으면 1,387) | FAIL(종단, 1,387 승격) | **PASS** |
| PR-16 | 현재 1,387 + 인용 타 사건 2,500 / 현재 가격 없음 + 타 사건 2,500(산술 일치) | 1,387 / null | FAIL(종단) | **PASS** |
| PR-Conflict | 같은 사건 구역 정정 후 후보 1,387·1,500 | 경합 보류(null) | 종단 PASS · 증거모듈 부재로 FAIL | **PASS** |
| PR-Control | 명시적 `6. 신주 발행가액` 표(기존 정상 경로) | 1,387·기준주가 1,652 | PASS | **PASS** |

- 합계: **전 1/18 PASS (17 FAIL) → 후 18/18 PASS** — `results/pr-tests-before-after.json`, `logs/p1d-pr-tests-final.log`, `logs/p2a-pr-tests-r2.log`.
- “종단 FAIL” 12건(PR-01·02·03·05·06·08·11·12·13·14·15·16)은 P1-D 빌드에서 제품 동작 자체가 기대와 달랐던 회귀. 나머지 5건(PR-04·07·09·10·Conflict)은 P1-D에서도 종단 음성 가드는 유지됐고, 증거모듈(신설 export) 부재로 단위 검증이 실패한 경우다 — 교정 후에는 역할·정정 열·사건 귀속 수준의 양성 증거로 가드를 확인한다.

### 5.3 변이 검증 — 10/10 KILLED (`results/p2a-mutations.json`)

| 변이 | 대상 | 내용 | 결과(실패 시험) |
|---|---|---|---|
| P2A-MUT-01 | price-evidence.ts | 유상증자 정정표 주식종류 `(원)` 행의 발행가 역할 판정 무력화 | **KILLED** (13) |
| P2A-MUT-02 | price-evidence.ts | 정정 전/후 열 의미를 항상 AFTER로 | **KILLED** (13) |
| P2A-MUT-03 | price-evidence.ts | supportsIssuePrice 후보 필터에서 BEFORE 배제 제거 | **KILLED** (14) |
| P2A-MUT-04 | price-evidence.ts | 주식종류(보통주 우선) 분리 제거 | **KILLED** (PR-06) |
| P2A-MUT-05 | price-evidence.ts | 표 머리글 역할 어휘 칸을 전역 표 제목으로 포함 | **KILLED** (PR-11) |
| P2A-MUT-06 | structured-align.ts | 유상증자 문서 supportedByConversionTerms 차단 제거 | **KILLED** (PR-08·PR-15) |
| P2A-MUT-07 | structured-assemble.ts | 정정 전 raw → 정정 후 보정 규칙 제거 | **KILLED** (PR-11) |
| P2A-MUT-08 | structured-assemble.ts | 문장형 `1주당 발행가액은 N원` 복원 제거 | **KILLED** (PR-13) |
| P2A-MUT-09 | price-evidence.ts | 표 후보 충돌 시 첫 값 확정 승격 | **KILLED** (PR-Conflict) |
| P2A-MUT-10 | structured-assemble.ts | 현재 사건 구역 대신 mainDoc 전체에서 표 근거 수집 | **KILLED** (PR-09·PR-16) |

- 전 10건 원복 후 파일 sha256 일치(`restored:true`)·재빌드 dist `ab8fd2a6…`/`cd25f4b6…` 동일·PR 18/18 재확인.

### 5.4 정적·빌드·골든·패치

| 검증 | 결과 | 근거 |
|---|---|---|
| `tsc -p tsconfig.json --noEmit` (P2-A / 패치 적용 트리) | **exit 0** (출력 0B, `lib/db`·`lib/api-zod` 선행 dist 복사 후) | `logs/p2a-tsc2.log` · `logs/applycheck-tsc.log` |
| `node build.mjs` | exit 0 · dart-client `ab8fd2a6f1b2766997a854a01ed833838d5ffc8b7586557701e5c41bf0026d94` (P2-A=패치적용 트리 동일) · service `cd25f4b6…`(P2-A) / `474dd5b9…`(패치적용 트리 — 빌드 스탬프 시각 차이만) | `logs/p2a-build3.log` · `logs/applycheck-build.log` |
| 실공시 63건 structured 필드 해시(P1-D ↔ P2-A) | **diff 0 · changedDocs 0** | `results/golden63-compare.json` |
| `parse-golden-corpus` 스냅샷 시험 | P1-D·P2-A 모두 동일하게 88건 불일치(기준 스냅샷 파일 대비 **선행 존재**, 우리 변경 전 기준 빌드에서도 동일) — P2-A 무관, 스냅샷 무수정 | `logs/p1d-parse-golden.log` · `logs/p2a-parse-golden.log` |
| `p2a-from-p1d.patch` | 6파일 **+976/−11** · 67,189 B · sha256 `733dd7479e8f28a4eaac6ef7d53fb944491fff03c3d38f6bc6734461401d6dd6` · 깨끗한 P1-D 트리 `git apply --check` **exit 0** → 적용 후 6파일 sha256 **6/6 일치** · 빌드·tsc·PR 18/18·dart-template 72/72 | `logs/applycheck-*.log` |

---

## 6. 지문

| 대상 | sha256 |
|---|---|
| 제품 HEAD dart-client dist | `692cf83cff2e94cb1c353b5a3ad9bbb170b24989d78f0722b1a97ceecb953f5f` |
| AUTH-S dart-client dist | `8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f` |
| P1-D dart-client dist | `27e42a0d0f2c95ea3ddd2a7e233d4fe35a8a53bcf593681b2e9f1890eed32c7b` |
| P2-A dart-client dist | `ab8fd2a6f1b2766997a854a01ed833838d5ffc8b7586557701e5c41bf0026d94` |
| P2-A service dist | `cd25f4b6ed9b441c04d4cc2aaa98c4bb15d68fd1a0ab7634e416f4969dbadbd5` |
| `p2a-from-p1d.patch` | `733dd7479e8f28a4eaac6ef7d53fb944491fff03c3d38f6bc6734461401d6dd6` (67,189 B) |
| `parse/price-evidence.ts` | `ffc3d6d102df77b1448b13ca960a1efa13706ef25763000b1253abcc18a6d3f2` |
| `parse/structured-align.ts` | `fc7ada07ff48d174902cc0774d287756e86f1d544c1740457090f5466b6dd33f` |
| `parse/structured-assemble.ts` | `fd7ca0fd79b4f2b45ed640e30d100ec511f9d8127feb79af9f5756eaed6aa168` |
| `dart-client.ts` | `f3654de6984d27d8eafa6903e35a91a766b24e634c97b8eed8e74c5be49e9fab` |
| `build.mjs` | `f2b016c2f7fa4ab4fcd10ca233c2795114214af939a287aa8044d54edb9bafd7` |
| `test/d03-p2a-price-regression.test.mjs` | `ba47068dd308f1d3f8a0dbadc8eeac85dd9ac8b08eeec105b225c12d5dcffcc8` |

전체 목록·산출물 지문은 `SHA256SUMS.txt`(비순환) 참조.

---

## 7. 경계 준수

- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · `git status --porcelain` = `?? BLOCKED.md` · `?? reports/` · 추적 파일 diff 0 (작업 전후 동일). 쓰기·커밋·푸시·PR 0.
- 감사 저장소 `rhk103/DART-` 접촉 0 · 기존 `downloads/d03-p0a*`·`d03-p1*` 동결 패키지 `sha256sum -c` OK(변경 0).
- 운영 DB 접속/조회/쓰기 0 · 외부 수집/뷰어 요청 0 · 실제 텔레그램 발송 0 · AI(Gemini/Codex) 호출 0. 테스트만 127.0.0.1 격리 PG18.7(설치 0, `.deb` 공식 인덱스 SHA256 대조 후 `.tmp` 전개) + egress 차단 preload로 실행.
- 격리 작업 사본 `/workspace/.tmp/d03_p2a/`(트리·PG sysroot/pgdata·로그 원본)는 산출물 복사·검증 후 완전 삭제(포트 55432 FREE).

---

## 8. 미검증·잔여 관찰

- **관찰(수정 안 함, 범위 밖)**: 기존 자금 파서 `readFundsPurpose`의 `purposePattern`이 `운영자금(원) | 1,999,998,939 | 1,999,999,907` 뒤 **다음 줄이 번호 행(`2. 1주당 액면가액`)이면** `\s*`가 줄바꿈을 넘어 `| 2`까지 먹어 조달금액이 2가 되는 기존 결함이 있다(P2-A 변경 전 P1-D·P2-A 모두 동일). PR-10 시험은 행 순서를 조정해 이 별도 결함과 분리했으며, P2-A 범위가 아니므로 손대지 않았다(후속 P2-G/별건 검토 권고).
- **관찰**: `parse-golden-corpus` 구조화 스냅샷 88건 불일치는 **P1-D 기준 빌드에서도 동일**하게 재현된다(우리 변경 전부터 존재, 예: `treasuryBondAcquisition/Sale` 등 — 빌드 시각·환경 의존 가능). P2-A의 P1-D↔P2-A 필드 해시 diff는 0이며 스냅샷 파일은 수정하지 않았다.
- **PR-14 “충돌 근거”**는 새 공개 필드·계약을 만들지 않고 기존 저장 직전 정합성 검사 `checkExtractedIntegrity`의 `issuePrice×newShares` 관측을 그대로 보존한다(공개 API·`invariants` 계약 무변경).
- **미검증**: 실제 HTTP 라우트·운영 DB 실데이터·실공시 재수집·실텔레그램 발송은 이번 범위에서 수행하지 않았다. 모든 관측은 격리 판독기(dist)·격리 PG18.7·합성 원문·동결 실공시 픽스처(63+1건)로 수행.
- `P2-C`와의 문맥 모듈 겹침은 없다(`structured-context.ts` 무수정). 통합 시 `dart-client.ts`의 `alignStructuredFields` 호출부 1줄과 `build.mjs` entry 1줄만 인접 병합에 주의(§4.8).

---

## 9. 산출물 목록

```
downloads/d03-p2a-price-regression-20261228/
  00-P2A-PRICE-REGRESSION-REPORT.md   (본 보고서)
  p2a-from-p1d.patch                   (P1-D 기준·6파일 +976/−11 · git apply --check OK)
  results/
    bisect-lineage.json                (V1~V225·S0~S8 전 단계 지문·시험 결과)
    repro-three-baselines.json         (HEAD/AUTH-S/P1-D 3기준선 재현)
    pr-tests-before-after.json         (PR-01~16+Conflict+Control 전후 결과)
    golden63-compare.json              (실공시 63건 P1-D↔P2-A diff 0)
    fingerprints.json                  (기준선·교정 트리 dist/소스/패치 지문)
    p2a-mutations.json                 (변이 10종 KILLED·원복 일치)
  logs/
    repro-{head,auths,p1d}.log
    bisect/bisect-{V1..V225,S0..S8}-test.log
    dt-p1d-pg18.log · dt-p2a-pg18-final.log · dt-applycheck-pg18.log
    p1d-pr-tests-final.log · p2a-pr-tests-r2.log · applycheck-pr-tests.log
    p2a-tsc2.log · applycheck-tsc.log · applycheck-build.log · p2a-build3.log
    p1d-parse-golden.log · p2a-parse-golden.log
  SHA256SUMS.txt                       (비순환 — 자기 자신 제외 전 항목)
```
