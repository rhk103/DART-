# P2-C 정책 권고안 — 관리자 FIND-07 A안 · 필드별 오류 안내 · 텔레그램/요약 B안 (격리 시안)

> 이 문서와 `policy/` 산출물은 **격리 시안**이다. 제품 트리·기존 동결 골든·공개 API 계약은 수정하지 않았다.
> 격리 사본 `/workspace/.tmp/d03_p2c/policy-iso` 에서만 코드를 적용해 `tsc --noEmit`·빌드·캡처를 수행하고, 그 diff 를 `policy/` 패치로 보관했다(작업 종료 시 격리 사본 정리).

## 1. FIND-07 A안 — 관리자 인스펙터의 금액 상태 5구분

### 문제(현행)
- `artifacts/dart-admin/src/lib/inspector-model.ts` `recipientGroupsOf`·`recipientAmount` 는:
  - `HELD`·`CONFLICT`·미기재(금액 없음)를 모두 금액 `null` → `—` 로 표시한다.
  - `amountText(0)` 은 `value <= 0 → "—"` 라 **원문에 명시된 0원**과 **미기재**를 구분하지 못한다.
  - 합계 줄은 `합계 {금액}, {missing}곳 미기재` — `missing` 은 `amount === null` 인 행 수라 **금액 보류·충돌 행을 "미기재"로 센다**. 보류된 행이 있는데 합계가 전체 조달액처럼 읽힌다.
- 격리 시안(`policy/p2c-policy-find07-admin-isolated.patch`, 관리자 `tsc --noEmit` 통과, 관리자 단위시험 347/348 — 기준선의 기존 1건 실패 유지):
  - `RecipientGroup` 에 `amountStatus?: "HELD" | "CONFLICT" | null`, `amountZero?: boolean`, `amountAbsent?: boolean` 추가.
  - 행 표시: **정상 금액 / `0원 (명시)` / `미기재` / `금액 보류`(HELD, amber) / `금액 충돌`(CONFLICT, red)** 다섯 상태를 구분.
  - 합계 줄: `확인된 금액 {합계} (금액 보류 N건·금액 충돌 M건 제외), K곳 미기재` — 보류·충돌을 "미기재"로 세지 않는다.
  - 같은 이름 합산 행은 상태를 `CONFLICT > HELD > 정상` 우선으로 합치고 금액을 `null` 로 둔다.
- 시안 이미지: `policy/find07-admin-preview.png` (HTML 원본 `policy/find07-preview.html`, 렌더 스크립트 `policy/render_find07_preview.py`).

### 필드별 오류 안내(같은 A안의 2부)
- 현행: 관리자 정정 `POST /api/admin/reports/:id/extraction-corrections` 가 400 `{error, amountStatusIssues:[...]}` 를 돌려주지만, UI `showError` 는 토스트 한 줄로만 띄운다(어느 행·어느 필드인지 찾기 어렵다).
- 격리 시안(`detail.tsx`): 400 `amountStatusIssues` 를 편집기 안 `role="alert"` 목록(`status-extracted-field-issues`)으로 표시하고, 안내 문구(HELD/CONFLICT 행은 `investmentAmount:null` + 같은 상태 `amountCandidates`, `allocationRowKey` 있으면 키 일치 행에만 연결)를 붙인다. 입력을 고치면 목록을 지운다.
- 2단계 제안: 서버가 `amountStatusIssueDetails[{path, field, rowIndex, name, code, message}]` 를 **추가 전용**으로 함께 돌려주면 UI가 해당 행을 바로 짚을 수 있다(`policy/openapi-amount-status-proposal.md` §2.2).

## 2. 텔레그램·요약 B안 — 상태 라벨·제외 명시, 조건부 부분합

### 제안 규칙
1. 보류·충돌 행은 금액을 비우는 대신 상태 라벨을 붙인다:
   - `• 보류투자조합 (금액 보류 · 회사와의 관계: 계열회사)`
   - `• 충돌투자조합 (금액 충돌 · 회사와의 관계: 계열회사)`
   - 상태 라벨이 붙은 행은 금액·비율(`투자 … 원`)을 표시하지 않는다.
2. 보류·충돌 행이 하나라도 있으면 합계를 "전체 조달규모"처럼 표시하지 않는다.
3. 부분합 금액은 **개별 소유권 · 동일 사건 · 중복 없음**이 모두 입증될 때만 숫자로 표시한다:
   - 동일 사건: `extractedEventId` 가 `:CURRENT:<kind>` 로 확정.
   - 중복 없음: 원천 `recipientDetails` 정규화 이름 중복 없음.
   - 개별 소유권: 보류·충돌 행마다 대응 `amountCandidates` 가 있고 그 `ownership` 이 전부 `INDIVIDUAL`(GROUP_TOTAL/EVENT_TOTAL·미상이면 불가), 후보 `sourceCellId` 의 문서 키가 한 문서뿐.
   - 충족: `확인된 금액 120.0억 원 (보류 1건 제외)` / 충돌 포함 `확인된 금액 100.0억 원 (보류 1건(금액 충돌 1건 포함) 제외)`
   - 미충족: 금액 없이 `※ 보류 1건 제외 — 부분합 산출 조건(개별 소유권·동일 사건·중복 없음)이 입증되지 않아 확인된 금액 합계를 표시하지 않습니다.`
   - 확정 금액 행이 하나도 없으면 `※ 보류 1건 제외 — 금액이 확정된 대상자가 없어 합계를 표시하지 않습니다.`
4. 요약(`formatInvestorSummary`)도 보류 행을 빈 값으로 두지 않고 `… · 금액 보류` / `… · 금액 충돌` 라벨을 붙인다.

### 격리 캡처 결과 (`policy/telegram-summary-b-current.json` vs `policy/telegram-summary-b-proposed.json`)
격리 사본에서 `renderers/index.ts`·`renderers/shared.ts` 만 B안으로 고쳐 빌드(`tsc --noEmit` 통과)하고 `svc.renderDisclosure`·`svc.formatInvestorSummary` 실제 출력을 캡처했다(`tools/b-policy-capture.mjs`).

| 시나리오 | 현행(A) | B안(제안) |
|---|---|---|
| S1 정상 A 100억 + C 20억 + B HELD(후보 INDIVIDUAL·동일 문서·중복 없음) | `• 보류투자조합 (회사와의 관계: 계열회사)` | `• 보류투자조합 (금액 보류 · 회사와의 관계: 계열회사)` + `확인된 금액 120.0억 원 (보류 1건 제외)` |
| S2 정상 A 100억 + B CONFLICT | `• 충돌투자조합 (회사와의 관계: 계열회사)` | `• 충돌투자조합 (금액 충돌 · …)` + `확인된 금액 100.0억 원 (보류 1건(금액 충돌 1건 포함) 제외)` |
| S3 그룹 총액 소유권(GROUP_TOTAL) | `• 그룹총액조합 (…)` | `• 그룹총액조합 (금액 보류 · …)` + `※ 보류 1건 제외 — 부분합 산출 조건 … 미충족 …`(금액 미표시) |
| S4 원천 이름 중복 | `• 보류투자조합 (…)` | `• 보류투자조합 (금액 보류 · …)` + `※ 보류 1건 제외 — 부분합 산출 조건 … 미충족 …`(금액 미표시) |
| S5 보류 단독(확정 금액 없음) | `• 보류투자조합 (…)` | `• 보류투자조합 (금액 보류 · …)` + `※ 보류 1건 제외 — 금액이 확정된 대상자가 없어 합계를 표시하지 않습니다.` |
| S6 정상만(대조군) | 변화 없음 | **전체 메시지 바이트 동일**(`renderDisclosure` 완전 일치, 골든 14/14 diff 0) |
| 요약 S1 | `…, 보류투자조합` | `…, 보류투자조합 · 금액 보류` |
| 요약 S2 | `…, 충돌투자조합` | `…, 충돌투자조합 · 금액 충돌` |

### 골든 경계
- 제품 트리의 `renderers/*` 는 손대지 않았다(P2-C 제품 패치에 포함되지 않음). 기존 12대 공시 유형 골든 스냅샷은 제품·격리 B안 양쪽 모두 `14/14 · diff 0`.
- B안을 채택하려면 보류·충돌 표본의 메시지 골든을 **별도 승인과 함께** 갱신해야 한다(동결 골든 무수정 원칙).

## 3. 공개 API·OpenAPI
- `policy/openapi-amount-status-proposal.md` 참조: 런타임이 이미 내보내는 공개 `recipientDetails[].amountStatus`(`HELD|CONFLICT`, 있으면 `investmentAmount:null`)와 관리자 400 `amountStatusIssues` 를 스키마로 문서화하고, 선택 추가 필드 `amountStatusIssueDetails` 를 제안했다. 코드·계약 변경 없음(문서만).

## 4. 승인·다음 단계 요청
1. FIND-07 A안(관리자 5상태 라벨 + 합계 문구 + 필드별 오류 목록) 채택 여부 — 격리 패치를 제품 반영 트랙으로 옮길지 결정.
2. 텔레그램·요약 B안(상태 라벨·조건부 부분합) 채택 여부 — 채택 시 메시지 골든 갱신 승인 필요.
3. OpenAPI 문서화 즉시 반영 여부(파괴 없음) 및 `amountStatusIssueDetails` 추가 시점.
