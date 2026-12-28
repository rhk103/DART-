# D-03 P1-D — 공개 API·화면 정책 결정 필요 항목 (대안·영향도)

- 작성: 2026-12-28 (Asia/Seoul)
- 근거: `DART 외부 독립 기술감사 v8.29` §6.3 · §11 [4] (2026-12-28 10:35 KST, hk 승인)
- 원칙: 공개 API 계약 변경, 사용자 화면 정책, 부분합 표기 정책, 본문 회차 귀속 업무 규칙은 이번 격리 교정에서 **임의 결정하지 않았다**. 아래는 대안과 영향도만 정리한 것이다.
- 이번 P1-D 에서 기존 내부 계약으로 확정해 구현한 범위는 `00-P1D-STRUCTURAL-FIXES-REPORT.md` 를 본다.

---

## 1. P0D-FIND-07 — UI 금액 상태 라벨 부재 (미구현 · 정책 결정 대기)

### 현상(반례)
- `artifacts/dart-admin/src/lib/inspector-model.ts` `recipientGroupsOf` 는 `amountStatus` 가 HELD/CONFLICT/구 4상태/명시 null 인 행의 `shares × issuePrice` 파생 금액을 차단하지만, `RecipientGroup` 에 금액 상태를 전달하지 않는다.
- `artifacts/dart-admin/src/components/disclosure-inspector.tsx` 의 `recipientAmount` 는 금액이 null 이면 '—' 또는 지분율만 표시한다 — 보류(HELD)와 충돌(CONFLICT)이 화면에서 구분되지 않고, 금액 미기재와도 구분되지 않는다.
- `artifacts/dart-admin/src/lib/portal-instrument.ts` `recipientRows` 는 `investmentAmount` 만 읽고 `amountStatus` 를 무시한다(현재 공개 포털 페이지가 이 함수를 호출하지 않아 잠재 경로).
- `artifacts/dart-admin/src/components/power-map/source-relation-record.ts` 는 금액 null 을 표시하지 않고 상태를 인식하지 않는다.
- `lib/api-spec/openapi.yaml` 은 `PublicDisclosureDetail.extracted`·`ReportDetail.extracted` 를 자유 객체(`additionalProperties: true`)로만 선언해 공개 `recipientDetails[].amountStatus` / `investmentAmount` 계약이 공식 문서화되지 않았다.

### 왜 이번에 구현하지 않았는가
v8.29 §6.3: "공개 API의 계약 변경이나 사용자 화면 정책은 별도 승인이 필요합니다." 승인 [4] 는 `P0D-FIND-07` 을 포함하되 공개 API/화면 정책 결정 항목은 대안·영향도 정리로 제한한다. 공개 포털·OpenAPI·문구 정책은 제품 결정 사항이다.

### 대안
| 대안 | 내용 | 변경 범위 | 장점 | 단점·영향 |
|---|---|---|---|---|
| **A. 관리자 인스펙터만 배지(권장 최소)** | `RecipientGroup.amountStatus?: "HELD" \| "CONFLICT"` 추가, `RecipientList`/`recipientAmount` 에서 `금액 보류`(HELD)·`근거 충돌`(CONFLICT) 배지 표시. 공개 화면·OpenAPI 무변경 | `dart-admin` 내부(관리자 전용) | 운영자가 보류/충돌/미기재를 구분 가능, 공개 계약 무변경 | 공개 포털에서는 여전히 '—' |
| **B. 공개 포털까지 배지 + OpenAPI 문서화** | A + 공개 포털 `portal-instrument.ts` 에 상태 반영, 공개 `amountStatus` 선택 필드·`investmentAmount:null` 의미를 OpenAPI 에 문서화. 응답 필드 추가가 아니라 **이미 S8 후보가 내보내는 필드의 문서화** | 공개 계약 문서 + 공개 UI | 최종 사용자도 상태 구분 | 공개 계약 문서화·화면 정책 별도 승인 필요. 공개 UI 에서 금액 자리에 '금액 보류'/'근거 충돌' 문구 결정 필요 |
| **C. 문구만 최소 변경** | 배지 없이 null 금액 표기만 '미기재(—)' 와 '금액 보류' 로 분리 | UI 문구 | 디자인 변경 없음 | HELD/CONFLICT 구분이 약함 |

- 권장: **A 먼저**(관리자 업무 정확도), 공개 노출은 B 별도 승인. 어떤 대안이든 `amountStatus` 키가 없는 과거 저장 행은 종전과 같이 '미기재/—' 로 표시해야 한다.
- 영향도: 공개 조회 소비자 중 `recipientDetails` 를 읽는 쪽은 `/public/disclosures/:id` 상세뿐이고 `extracted` 는 자유 객체라 필드 추가·표기 변경으로 깨지는 타입 소비자는 없다(P0-D 소비자 지도 CT-11~14).

---

## 2. 금액 보류 시 텔레그램·요약·비율 표기 정책 (P0D-FIND-02 후속)

### 이번에 반영한 최소 방어(내부 계약 범위)
- `aggregateRecipients` 가 `amountStatus` 를 보존하고, 대상자 **전원**의 상태를 검사한다(첫 행만 검사하지 않음).
- 보류(HELD/CONFLICT) 행에는 조달총액 폴백·금액 합산·확정 금액 표시를 다시 채우지 않고, **이름·관계는 보존**한다.
- 보류 행이 하나라도 있으면 대상자 금액 합(부분합)으로 `전체 조달규모의 X%` 비율을 만들지 않는다(`renderers/index.ts` · 형제 `formatInvestorSummary`).
- 현재 출력: 보류 행은 금액 없이 `• 보류투자조합 (회사와의 관계: 계열회사)` 처럼 이름·관계만 표시된다.

### 결정이 필요한 정책
v8.29 §6.2: "합계 자체에 대한 업무 계약을 확정해야 합니다." 보류 행이 섞였을 때의 **표시 문구**는 업무 정책이다.

| 대안 | 보류 행 표기 | 부분합 표기 | 장점 | 단점·영향 |
|---|---|---|---|---|
| **A. 현행(이번 반영)** | 금액 없음(이름·관계만) | 비율 미표시 | 오해·재산출 위험 최소, 골든 문구 불변에 가까움 | 정보량이 적어 사용자가 '금액 누락'으로 오해할 수 있음 |
| **B. 상태 라벨 + 제외 명시(권장)** | `• 보류투자조합 (금액 보류 · 회사와의 관계: 계열회사)` / CONFLICT 는 `금액 충돌` | `확인된 금액 120.0억 원 (보류 1건 제외)` 처럼 부분합임을 명시한 별도 줄 | 상태·합계 의미가 투명 | 텔레그램·요약 문구 변경 → 메시지 골든/스냅샷 갱신·문구 검토 필요 |
| **C. 보류 행에 후보금액 노출** | `• 보류투자조합 (후보 100.0억 원 · 확정 전)` | 비율 미표시 | 운영 정보 풍부 | 후보금액이 확정 금액으로 오인될 위험, 공개 메시지에 내부 후보 노출 |

- 권장: **B**(상태 라벨은 짧게, 합계는 부분합임을 명시). 문구 확정 전까지는 A 를 유지한다.
- 영향: `renderers/index.ts`·`summary.ts` 문구 변경은 메시지 회귀(골든) 재캡처가 필요할 수 있다. 공개 API 계약은 변하지 않는다.

---

## 3. 본문 유래 회차의 현재 사건 귀속 기준 (EXT-P0D-01 후속 업무 규칙)

### 이번에 반영한 최소 방어
- `RoundEvidence`·`RoundAuthority` 를 도입해 `body`·출처 미표기·미등록 회차는 신규 레코드의 사건 정체성(`extractedEventId`)·현재 회차(`issueRound`)·발행명칭(`exactIssuanceName`)으로 확정하지 않는다.
- 대신 회차 미확정 정체성(`unknown-round`)으로 저장하고, 읽힌 회차 값·근거·권한은 내부 `recipientProjectionMarker` 에 보존한다. 이후 정본(제목·SEQ_NO·표 등) 회차가 확인되면 `PRIMARY_EVENT_REPROJECTION` 으로 정상 교정된다.
- 회차 값을 파서·공개 `structured` 에서 일괄 삭제하지 않는다(파서 공개 출력은 63건 골든 대조 changedDocs 0). 이 보류는 **신규 저장 경로의 정체성·표시**에만 적용된다.

### 결정이 필요한 업무 규칙
v8.29 §6.1: "본문이라도 현재 사건을 입증하는 독립적인 근거가 존재할 수 있으므로 업무 의미를 먼저 확정해야 합니다."

| 대안 | 규칙 | 영향 |
|---|---|---|
| **A. 현행(보수적)** | 제목·SEQ_NO·발행조건 표·표지·가액조정 표(정본 출처)만 현재 회차 확정. 본문 서술 문맥("이번/금번 발행" 등)은 현재 문맥 표지가 있어도 확정 근거로 쓰지 않음 | 제목·SEQ_NO·표가 없는 신규 문서는 `issueRound` null·회차 미확정으로 저장. 오확정 위험 0, 일부 정상 회차가 표시되지 않을 수 있음 |
| **B. 문맥 입증 규칙 추가** | `RoundEvidence.eventScope/confidence` 를 파서 문맥 판정(현재 문맥 표지 + 단일 후보 + 과거 인용/타증권 절 아님)으로 승격 | 일부 본문 회차를 정상 표시. 파서 판정 확장·오탐 검증(합성 변이·골든 재검증) 별도 필요 |
| **C. 본문 회차를 참고 표기로 분리** | 공개 `issueRound` 는 null 유지, 별도 표시(예: 출처 배지 '본문 서술') | 공개 계약/UI 변경 필요 |

- 권장: **A 유지**, B 는 별도 파서 판정 설계 승인 후. A 로 인해 회차가 비는 문서 유형 통계는 필요 시 별도 조사.

---

## 4. 공개 API `amountStatus` 계약 문서화 (공백)

- 현황: `lib/api-spec/openapi.yaml` 의 `PublicDisclosureDetail.extracted`·`ReportDetail.extracted` 는 자유 객체 선언뿐이라 공개 `recipientDetails[].amountStatus?: "HELD" | "CONFLICT"` 와 그때의 `investmentAmount: null` 의미가 공식 문서화되지 않았다(제품 HEAD 에 이 키를 쓰는 코드 0, 후보 S8 에서 도입).
- 이번 범위: 공개 API 계약 변경 금지 — 미변경.
- 결정 필요: 최종 제품 적용 시 OpenAPI 에 선택 필드·상태 의미·`investmentAmount` 가 선택 키라는 점을 문서화할지, 문서화 문구·버전 정책.

---

## 5. 관리자 추출 정정 400 응답 형식(내부 관리자 API)

- 이번 반영: `POST /admin/reports/:id/extraction-corrections` 가 `validateAmountStatusConsistency` 위반 시 400 `{ error: "금액 상태 일관성 오류: …", amountStatusIssues: string[] }` 을 반환한다(공개 API 아님).
- 결정 필요: 관리자 UI 에서 `amountStatusIssues` 를 필드별 안내로 표시할지, `error` 문자열만 쓸지.

---

## 참고(정책 결정 아님 — 내부 시험 자산 영향)

- 사전 단계 보조 관측 `REP-05A`(합성 decision 에 `roundProvenance` 없이 `event:doc-1:…:2회` 를 넣어 재투영 REPLACE 를 기대)는 **D03-FU-01 / v8.29 §6.1**("출처가 미상이라는 이유만으로 적극적인 사건 정체성 교체 권한을 부여해서도 안 된다")에 따라 새 `RoundAuthority` 계약에서 `UNRESOLVED_HOLD` 로 바뀐다. `REP-05` 원본은 이미 `EXPECTATION_CONFLICT`, `REP-05B1/B2` 는 계속 통과한다. 동결 제품 시험 기대값은 수정하지 않았다.
