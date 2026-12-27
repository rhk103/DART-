# 공개 `amountStatus`·`investmentAmount` 계약 정리 (D-03 v2.2.8-RC2 · EXT-RC1-06~07 부록)

- 상태: **격리 후보안만 구현·관측.** 실제 공개 API·DB·이메일·텔레그램·웹 배포에는 적용하지 않았다.
- 동결 원본: RC1 `01-V228-RC1-AMOUNTSTATUS-CONTRACT-IMPACT.md` 는 **무수정 보존**(이 문서는 그 위에 얹는 정정 부록이며 원본 파일을 대체하지 않는다).
- 관측 근거: `results/amountstatus-contract-rc2.json`(9케이스 + 저장 파이프라인) · `results/rc2-safety-spec-on-rc2.json` 의 `RC1-D01~D05` · `results/rc1-39-specs-on-rc2.json` 의 `API-X01~04` · `results/v228suite-on-rc2.json` 의 `PRF-04`·`PRF-05A`·`PRF-10B`.

## 1. RC1 문서의 불일치 두 곳

| # | RC1 문서 기재 | 실제 계약·구현 | 불일치 성격 |
|---|---|---|---|
| 1 | §1 인터페이스가 `investmentAmount: number \| null;` (**필수**) 로 선언 | 행 금액이 원문에 아예 없을 때(키 부재) 공개·저장 객체에 `investmentAmount` **키가 없다**(선택 키). 웹은 키 부재일 때만 `shares × issuePrice` 로 파생한다(§3 표 "키 부재" 행) | 선언(필수) ↔ 실제(키 부재 호환) 계약 불일치 |
| 2 | §3 표 "키 부재 = 확정 아님, 파생만 허용" | `amountStatus` 키 **부재**는 "보류 표식 없음"이지 "금액 확정"을 뜻하지 않는다 — 그러나 §1 주석은 `amountStatus?: "HELD"\|"CONFLICT"; // 키 부재 = 확정 금액` 으로 적어 확정 금액과 동치로 읽힌다 | 주석 ↔ 실제 의미 불일치 |

## 2. RC2 정리 (계약 문안)

```ts
// 공개 행 (PublicRecipientDetails)
interface PublicRecipientDetails {
  name: string;
  investmentAmount?: number | null;     // 선택 키 — 네 상태를 아래 §3 으로 구분한다
  amountStatus?: "HELD" | "CONFLICT";   // 키 부재 = 보류 표식 없음(금액 확정을 뜻하지 않는다)
}
```

- **`investmentAmount` 는 선택 키다.** 키 부재는 "금액 미기재(원문에 개인 금액 없음)"의 호환 표현이며 금액 확정이 아니다.
- **`amountStatus` 키 부재는 "보류·충돌 지위 표식이 없음"** 이며 금액 확정의 증거가 아니다. 금액 확정 여부는 `investmentAmount` 의 실제 값(숫자)으로만 판정한다.

### §3 네 상태 (공개 계약)

| 상황 | 공개 행 `investmentAmount` | 공개 행 `amountStatus` | 웹 표시 금액 | 비고 |
|---|---|---|---|---|
| ① 확정 금액(실제 **0원 포함**) | 숫자 `0` 이상 | 키 없음 | 그 숫자 그대로(`0` 보존) | 실제 0원을 누락·파생으로 오인하지 않는다 |
| ② 명시적 미확정(null) | `null`(키 있음) | `HELD` 또는 `CONFLICT` | `null`(missing 1) | `shares × issuePrice` 자동 산출 금지 |
| ③ 금액 미기재(키 부재) | **키 없음** | 키 없음 | 키 부재일 때만 `shares × issuePrice` 파생(파생 불가면 `null`) | 0원을 만들어 내지 않는다 |
| ④ 보류·충돌 지위(`HELD`/`CONFLICT`) | **키 존재 여부와 무관하게 `null` 강제**(공개 변환) · 웹은 산출 금지 | `HELD` 또는 `CONFLICT` | `null`(missing 1) | 구 `GROUP_TOTAL`·`EVENT_TOTAL`·미등록 상태는 공개 투영에서 `HELD` 로 호환, 소유 범위는 내부 `amountCandidates[].ownership` 에만 보존 |

### §4 RC2 가 강제하는 경계 (EXT-RC1-06~07)

1. **웹 표시 모델(`artifacts/dart-admin/src/lib/inspector-model.ts` `recipientGroupsOf`)**
   - `amountStatus ∈ {"HELD","CONFLICT"}`(저장 객체의 구 `GROUP_TOTAL`/`EVENT_TOTAL` 포함)이면 **`investmentAmount` 키 존재 여부와 무관하게** `shares × issuePrice` 자동 산출 금지(`amountStatus` 보류가 금액 키보다 우선).
   - 수정 전(RC1): `hasAmountKey && (rawExplicit === null || status HELD/CONFLICT)` 구조여서 **금액 키가 없으면 HELD/CONFLICT 를 무시하고 자동 산출**했다(RC1-D01·D02 재현: 10억 생성) → RC2: `null`.
2. **공개 변환(`artifacts/api-server/src/routes/public.ts` `toPublicRecipientRow`)**
   - 행에 `amountStatus` 키가 있으면 값이 무엇이든(`HELD`/`CONFLICT`/구 `GROUP_TOTAL`/`EVENT_TOTAL`/미등록 문자열/숫자 등) 공개 `amountStatus` 는 `CONFLICT` 또는 `HELD` 로만 나가고, **공개 `investmentAmount` 는 `null` 로 강제 투영**한다. 원본 객체는 불변(사본에서만 변환).
   - 원문 후보금액·내부 근거 키는 공개 비노출: 최상위 denylist(`amountCandidates` 등 기존 목록) + **행 내부 denylist `INTERNAL_RECIPIENT_ROW_KEYS`**(`amountCandidates`, `candidateAmount`, `ownership`, `amountOwnership`, `sourceCellId`, `allocationRowKey`, `disposition`, `reasonCodes`, `extractedDocumentId`, `extractedEventId`, `extractedTemporalRole`, `recipientProjectionMarker`, `gateIssues`, `fieldSources`, `rowEvidence`, `identityEvidence`, `allocationEvidence`, `identityProof`, `identityBasis`, `ownershipEvidence`, `allocationFacts`) — 내부 근거는 저장 객체 내부에만 보존된다.
3. **보존 확인** — 실제 0원(`0`), 명시적 null(`null`+`HELD`/`CONFLICT`), 키 부재, 정상 숫자 금액은 `results/amountstatus-contract-rc2.json` 9케이스 + 저장 파이프라인(rowspan 그룹 총액 5행 모두 `null`/`HELD`, 내부 `ownership:"GROUP_TOTAL"`)에서 그대로 보존된다.

## 5. 미검증

- 실제 HTTP 응답·브라우저 화면·운영 DB·공개 API 운영 적용은 수행하지 않았다(격리 번들 인프로세스 관측만).
