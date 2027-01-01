# 01. 블루엠텍 R3 신규 실패(`EXT-V226-06`) 증거 조사 — 시험 정의·원문 위치·10,500원 업무 역할·v225↔v226 trace

- 작성: D-03 v8.19 집중 독립 검증 (2026-12-27 KST) · 격리 검증, 제품/기존시험 무수정
- 근거: v8.19 §9·§14 B · 대상 동결본 `dist-v226.mjs` sha256 `249bc7328d75b91c71e9c6a818aa2301be2eda74160a80ec5d9b6b50757bfcb7`, `verification/dist-v226-internal.mjs` sha256 `8d3703e4c60580fc1e9d2379f0c93b5cc3603aa6fb344159b3f30f050ce111b7`, v225 `dist-v225.mjs` sha256 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f`
- 제품 기준선 `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` (무변경 확인)

> **한 줄 결론** — 10,500원은 원문상 **"공모희망가액 하단(15,000원)을 기준으로 리픽싱을 반영한 전환가액"**이다(15,000×0.7=10,500). 공모 희망가·공모가·최저 조정가액이 아니라 **사채(전환권)의 전환가액**이며, v226은 후보 자체(표 칸 `전환가액 (원) | 10,500`)는 적격으로 찾았지만 문서 귀속 판정이 `currentBusinessEvent=undetermined`·`targetSecurity=undetermined`라 `makeDecision`이 `scope-unproven:event+security`로 `resolved`를 거부해 `null`이 됐다. **v225는 같은 후보를 스코프 검증 없이(`current-event`/`current-security`) `resolved 10500`으로 냈다.** 실제 원문(20231013000344 DART XML 전체)은 로컬에 보존돼 있지 않으며, 있는 것은 2026-12-07 최소 재현 fixture(795 B)와 manifest의 원문 인용 한 줄뿐이다 → **원문 근거 확정 전 스코프 완화·기대값 변경 모두 금지(동결 유지)**.

---

## 1. 시험 정의(R3)와 사용 fixture

### 1.1 시험 정의 — `artifacts/api-server/test/repro-corpus.test.mjs` L115–L120 (sha256 `a09fd8af…94610`, /workspace/dart 및 v226 트리 동일 지문)

```js
115  test("R3 블루엠텍: 공모희망가 하단 `최저가액`을 최저 조정가액으로 읽지 않는다", () => {
116    const item = manifest.parseCases.find((entry) => entry.id === "R3-blueemtech-ipo-floor");
117    const parsed = parseDocument(item.document).structured;
118    assert.equal(parsed.conversionPrice, item.expected.conversionPrice);
119    assert.equal(parsed.lowestAdjustmentPrice, item.expected.lowestAdjustmentPrice);
120  });
```

| 단언 | 위치 | 기대 | 시험 목적과의 관계 |
|---|---|---|---|
| `parsed.lowestAdjustmentPrice == null` | L119 | `null` | **원래 시험 목적** — 공모희망가 하단 `최저가액 15,000원`을 최저 조정가액으로 읽지 않는다(R3 결함, P0-3 2026-12-07 수정) |
| `parsed.conversionPrice == 10500` | L118 | `10500` | **부수 기대 필드** — v8.19 §9.1이 지적한 "원래 시험 목적과 부수 기대 필드의 업무 의미가 다를 수 있음" 구조 |

실패 로그(`logs/final-full-node-test.log` L6550–L6567): `not ok 1054 … location: …/test/repro-corpus.test.mjs:115:1` · `repro-corpus.test.mjs:118:10` · `null !== 10500` (L118 실패, L119는 도달 전).

### 1.2 manifest 항목 — `dart/tests/fixtures/repro/manifest.json` L44–L57 (sha256 `be9145ec…e1f78`)

```json
"id": "R3-blueemtech-ipo-floor", "defect": "R3",
"receiptNo": "20231013000344", "corpName": "블루엠텍", "title": "증권신고서(지분증권)",
"document": "r3-blueemtech-ipo-floor.xml",
"originalEvidence": "`공모희망가액 하단(15,000원) 기준 리픽싱 반영 전환가액 10,500원` — 15,000원은 최저 조정가액이 아니다.",
"expected": { "fundingAmount": 15000000000, "conversionPrice": 10500, "lowestAdjustmentPrice": null }
```

### 1.3 fixture 원문 구조 — `dart/tests/fixtures/repro/r3-blueemtech-ipo-floor.xml` (795 B, sha256 `88772328…5516c`)

| XML 행 | 위치(절·표·행·열) | 내용 |
|---:|---|---|
| L3 | `DOCUMENT > TITLE` | `증권신고서(지분증권)` |
| L4–L5 | `SECTION-1 > P[1]` | `공모 개요` |
| L6–L11 | `SECTION-1 > TABLE-GROUP[1] > TABLE[1]` | L8 `공모희망가액` ‖ **`최저가액 15,000원 ~ 최고가액 18,000원`**(1행 2열) · L9 `공모주식수` ‖ `1,000,000주` · L10 `모집총액` ‖ `15,000,000,000원` |
| **L13** | `SECTION-1 > P[2]` (**표 밖 문단**) | **`전환 조건 — 공모희망가액 하단(15,000원)을 기준으로 리픽싱을 반영한 전환가액은 10,500원입니다.`** |
| **L14–L19** | `SECTION-1 > TABLE-GROUP[2] > TABLE[2]` | **L16 `전환가액 (원)` ‖ `10,500`**(1행 2열, 라벨-값 칸) · L17 `전환가능주식수 (주)` ‖ `952,380` |

**10,500원의 원문 위치는 두 곳**(둘 다 `SECTION-1`):
1. **표 칸** — `TABLE[2]` 1행: 1열 라벨 `전환가액 (원)`, 2열 값 `10,500`
2. **문단 문장** — `P[2]`: `…리픽싱을 반영한 전환가액은 10,500원입니다.`

> **원문 확보 한계(중요)** — 20231013000344의 실제 DART XML 전문은 워크스페이스에 보존돼 있지 않다(다운로드·fixture·보고서 전수 검색: `r3-blueemtech-ipo-floor.xml`과 manifest의 `originalEvidence` 인용 외 없음). 이 fixture는 `repro-corpus.test.mjs` 머리주석대로 **"주석 없는 최소 재현이며 값·라벨·열 순서는 원문과 같다"**인 795 B 합성 재현본이다. 따라서 **실제 원문의 절 제목·표 제목·전체 문맥(이 전환가가 기존 전환사채의 것인지, 이 신고서의 현재 사건인지)은 미확인**이다. 아래 판정은 fixture와 manifest 인용 문장 범위 안에서만 성립한다.

---

## 2. 10,500원의 업무 역할 판정 (v8.19 §9.2 여섯 범주 대조)

| 범주(v8.19 §9.2) | 판정 | 근거 |
|---|---|---|
| ① 공모희망가 하단 | **아님** | 하단은 **15,000원**(L8 `최저가액 15,000원`). 10,500원은 하단을 *기준*으로 산정된 별개 값(L13) |
| ② 확정 공모가 | **아님** | 문서에 `공모희망가액` 밴드(15,000~18,000원)만 있고 확정 공모가 없음. 10,500원은 밴드 밖(≥15,000) 값 |
| ③ 기존 전환사채의 전환가액 | **정합(추정)** | 서식 `증권신고서(지분증권)`(IPO 공모 문서)의 `전환 조건` 절. 10,500원 × 전환가능주식수 952,380주 = **9,999,990,000원(≈100억)** — 전환사채 권면 100억과 산술 정합(추정). 단 "기존"인지 "이 신고서 현재 사건"인지는 fixture에 사채 발행 조건 표가 없어 **미확인** |
| ④ 과거 참고 전환가액 | **아님(현재형 조건 서술)** | L13이 "…전환가액은 10,500원입니다" 현재형으로 현재 조건을 서술. 과거 표지(기발행·과거·잔액 등) 없음(최소 재현 한계 있음) |
| ⑤ 현재 사건의 독립적으로 입증된 전환가액 | **미입증(문서 귀속)** | fixture에는 `신주의 종류와 수`·`신주 발행가액`·`기준주가`(신주 발행 구조)도, `사채의 종류`·`사채의 권면총액`(사채 발행 구조)도 없음 → v226 귀속 판정으로는 사건·증권 모두 미입증(§4) |
| ⑥ 근거 불충분 | **해당(원문 전문 없음)** | 실제 원문 전문 미보존 → ③·⑤ 최종 구분 불가 |

**종합 업무 역할**: 10,500원은 **"공모희망가액 하단(15,000원)을 기준(×70%)으로 리픽싱을 반영한 전환가액"** — 즉 **공모 주식의 발행가(공모가)가 아니라 사채(전환권)의 전환가액**이고, **최저 조정가액(리픽싱 하한)과도 다른 개념**이다. 따라서 "지분증권 공시"라는 이유만으로 문서 전체의 전환가액 스코프를 완화할 근거가 이 자료에는 없다.

---

## 3. 개별 관측값 (v225 vs v226, 동일 fixture·동일 입력)

실행: `parseReportDocumentHtml(readFileSync(r3-blueemtech-ipo-floor.xml))` — `repro-corpus.test.mjs`의 `parseDocument`와 동일 경로.

| 필드 | v225 (`dist-v225.mjs`) | v226 (`dist-v226.mjs`) | 비고 |
|---|---:|---:|---|
| `conversionPrice` | **10500** | **null** | 신규 실패 단언 |
| `lowestAdjustmentPrice` | null | null | R3 원래 목적 — 양쪽 정상 |
| `fundingAmount` | 15000000000 | 15000000000 | v226 내부 판정: resolved, source `prospectus:cover-total` (document 스코프) |
| `issuePrice` / `newShares` / `conversionShares` | null / null / null | null / null / null | v226 `conversionShares` 판정: `not-applicable`(reason `rights-issue-document`) |
| `invariants` | [] | [] | 공개 불변식 동일 |

### 3.1 후보 선택·제외 trace — 후보는 표 칸 하나뿐(양쪽 공통 추출, 판정만 다름)

| 단계 | v225 | v226 | 실측 확인 |
|---|---|---|---|
| ① 표 라벨-값 칸 `전환가액 (원) | 10,500` → `tableCells=[10500]` → `candidates=[10500]` | 동일 | 동일 | T3(문단 문장만 제거, 표 유지): **v225 10500 / v226 null(undetermined, trace 1개)** |
| ② 표 밖 문단 `…전환가액은 10,500원입니다` 평문 후보 | **제외** — 문맥에 `리픽싱`이 있어 `looseValues` 필터가 거른다(`conversion.ts` v226 L316–L322) | 동일 | T2(표만 제거, 문단 유지): **v225 null / v226 null(`absent`, `no-conversion-price-candidate`, trace 0)** — 평문만으로는 후보 없음 |
| ③ 판정 컨텍스트 | `decisionContext(issueRound=null, null)` → `eventId="current-event"`, `securityId="current-security"` (v225 `structured-decisions.ts` L58–L61, `conversion.ts` L101) | `deriveScopeIdentity` → `eventId="event:undetermined:no-round:equity_prospectus"`, `securityId="security:undetermined:no-round"`, `eventProven=false`, `securityProven=false` (`scope-identity.ts` L48–L54) | v226 internal 번들 실측 |
| ④ `makeDecision` | v225 `structured-decisions.ts` L64–L100: `resolved`·값≠null이면 그대로 반환 → **resolved 10500** | v226 `structured-decisions.ts` L129–L141 `verifyResolvedEligibility`: policy `{roles:["conversion-price"], requiredScope:"security"}`(`conversion.ts` L113, L341–L349) → `scopeProven(ctx,"security") = eventProven ∧ securityProven = false` → 강등 `{status:"undetermined", reason:"scope-unproven:event+security", source:"scope"}` | v226 internal 번들 실측 |

### 3.2 v226 내부 판정 실측 (`dist-v226-internal.mjs`, `internalDecisionsOf(parsed.structured).conversionPrice`)

```json
{
  "status": "undetermined", "value": null,
  "reason": "scope-unproven:event+security", "source": "scope",
  "eventId": "event:undetermined:no-round:equity_prospectus",
  "securityId": "security:undetermined:no-round",
  "traces": [{
    "source": "table", "role": "conversion-price", "value": 10500,
    "eligibility": "eligible", "evidenceId": "table:conversion-price",
    "reason": "table-candidate", "precedence": 2
  }]
}
```

- 후보는 **적격(eligible)·precedence 2(표 라벨-값 = 명시 현재 조건)**으로 보존됐고, **거부 사유는 오직 스코프 미입증**이다(경합·역할·값 문제 아님).
- v8.19 §3.2(P8 정상 대조군 유지)와 같은 구조 — 근거는 남기고 확정만 차단.

### 3.3 문서 귀속 판정 실측 (`analyzeDocumentSemantics`, v225·v226 동일)

```
declaredForm=equity_prospectus · currentBusinessEvent=undetermined · targetSecurity=undetermined · applicability=undetermined
reasons=["no_current_event_or_security_evidence:equity_prospectus"]
coverSecuritiesText=null · hasCurrentBondStructure=false · hasCurrentDebtStructure=false
hasCurrentRightsIssueStructure=false · currentShareIssuanceBlock=false · forbiddenSpans=0 · isCurrentRightsIssue=true
```

- 원인 코드 경로(`document-attribution.ts`): `bodyShareEvidence`(L861–L862)는 `hasCurrentExactRightsStructure || currentShareIssuanceBlock || (shareForm && currentSharePricingEvidence)` — 이 fixture에는 `신주의 종류와 수`·`신주 발행가액`·`기준주가`(L847–L851)가 모두 없어 false, `bodyDebtEvidence`(L863)도 사채 라벨이 없어 false, 표지 증권 종류 텍스트 없음(coverShare/coverBond false, L842–L843) → 마지막 `else`(L931–L935)에서 사건·증권 undetermined.
- 즉 **v226 실패의 직접 원인은 "최소 재현 fixture에 귀속 근거(표지 `모집 또는 매출 증권의 종류 및 수` 또는 본문 신주/사채 발행 조건 구조)가 없다"는 점**이다. 같은 빌드에서 실문서 63건 골든의 증권신고서(지분증권)(예: 하이퍼코퍼레이션 20260513000874)는 `event:share_issuance:15:equity_prospectus`·`security:share:15`로 귀속됐다(§02 문서).
- **추정(미확인)**: 실제 20231013000344 원문 전체에 표지·본문 구조가 있으면(하이퍼코퍼레이션과 같은 서식) 귀속이 `share_issuance/share`로 입증되어 10,500원이 유지될 수 있다. 원문 전문이 없으므로 **검증 불가**.

---

## 4. 판정 요약과 최소 교정 방향(권고)

| 질문 | 답 |
|---|---|
| 10,500원은 무엇인가 | 공모희망가액 하단(15,000원) 기준 리픽싱 반영 **전환가액**(사채 전환권) — 공모가·최저 조정가액 아님 |
| v225가 왜 10500을 냈나 | `decisionContext(null,null)` 고정 ID(`current-event`/`current-security`) + `makeDecision`의 스코프 검증 부재 → 같은 후보를 무검증 확정 |
| v226이 왜 null인가 | 후보는 적격(precedence 2)으로 보존, `verifyResolvedEligibility`가 `scope-unproven:event+security`로 강등(최소 재현 fixture의 귀속 미입증) |
| 기존 기대값(10500)을 바꿔야 하나 | **아니오(보류)** — 원문 전문 미확보. 시험의 원래 목적(`lowestAdjustmentPrice == null`)은 양쪽 모두 PASS |
| 지분증권 스코프 완화? | **금지** — 10,500원은 지분증권 공모가가 아니라 전환가액이고, 자료에는 문서 귀속 근거도 없다 |
| 다음에 필요한 것 | ① 20231013000344 **원문 XML 전체** 확보(기존 자료 추가 수집은 별도 승인 범위) ② 원문에서 `전환 조건` 절 위치·전환사채 귀속·(기존/현재) 확인 ③ 원문 귀속이 입증되면 fixture를 원문 구조에 맞춰 보강할지, 아니면 시험 기대를 어떻게 관리할지 **정책 결정(P-1과 같은 트랙)** |

**v8.19 (c) 권고 준수 확인**: 원문 근거 확정 전 지분증권 스코프 완화·기대값 갱신·시험 수정 **0건**(본 검증에서 제품·시험·동결 번들 무변경).

---

## 5. 재현 명령 (증거)

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
V=/workspace/.tmp/d03_v819_verify   # 종료 시 삭제된 임시 검증 폴더
# v225 / v226 / v226 internal 판정
node bm-probe.mjs /workspace/.tmp/d03_v225_impl/dist-v225.mjs out225.json /workspace/dart/tests/fixtures/repro/r3-blueemtech-ipo-floor.xml
node bm-probe.mjs /workspace/downloads/d03-v226-impl-20261227/dist-v226.mjs out226.json  /workspace/dart/tests/fixtures/repro/r3-blueemtech-ipo-floor.xml
node bm-probe.mjs /workspace/downloads/d03-v226-impl-20261227/verification/dist-v226-internal.mjs out226i.json …/r3-blueemtech-ipo-floor.xml
# 변형 fixture(T2 표 제거·T3 문단 제거)로 후보 출처 분리
```

- 동결 지문: `dist-v226.mjs` `249bc732…7bfcb7`, `dist-v226-internal.mjs` `8d3703e4…e111b7`, `dist-v225.mjs` `fdcbc73c…d0595f`, fixture `88772328…5516c`, `repro-corpus.test.mjs` `a09fd8af…94610`, manifest `be9145ec…e1f78`.
- 본 문서의 모든 실측은 격리 임시 폴더에서 실행했고 종료 시 삭제했다. `/workspace/dart`·동결 번들 무변경.
