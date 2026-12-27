# 공개 `amountStatus` 최소 계약 — 계약 영향표 (D-03 v2.2.8-RC1 격리 후보)

- 상태: **격리 후보안만 구현·관측.** 실제 공개 API·DB·이메일·텔레그램·웹 배포에는 적용하지 않았다(hk님 결정 사항).
- 관측 근거: `results/amountstatus-contract.json`(9케이스 + 저장 파이프라인 1건) · `results/rc1-specs-observation.json` 의 `API-X01~04` · `results/v228suite-on-rc1.json` 의 `PRF-04`·`PRF-05A`·`PRF-10B`.

## 1. 계약 정의(v8.23 §15 권고안 그대로)

```ts
// 공개 행 (PublicRecipientDetails)
interface PublicRecipientDetails {
  name: string;
  investmentAmount: number | null;
  amountStatus?: "HELD" | "CONFLICT"; // 키 부재 = 확정 금액(정상 개인 금액)
}

// 내부 금액 근거 (InternalAmountEvidence — 공개 아님, 저장 객체의 amountCandidates 에만)
interface InternalAmountEvidence {
  ownership: "INDIVIDUAL" | "GROUP_TOTAL" | "EVENT_TOTAL" | "UNKNOWN";
  sourceCellId: string | null;
  candidateAmount: number | null;
  reasonCodes: readonly string[];
  // RC1 내부 추가: index·name·amountStatus·allocationRowKey·disposition
}
```

## 2. v228 의 4상태와 RC1 최소 계약의 차이

| v228 행 `amountStatus`(공개 노출) | 실제 의미 축(v8.23 §15) | RC1 행 `amountStatus`(공개) | RC1 내부 보존 |
|---|---|---|---|
| `CONFLICT` | 확정 지위 | **`CONFLICT`** | `amountCandidates[].amountStatus="CONFLICT"` + `ownership` |
| `HELD` | 확정 지위 | **`HELD`** | 동일 |
| `GROUP_TOTAL` | **금액 소유 범위**(지위 아님) | **`HELD`**(개인에게 배분할 수 없는 그룹 총액) | `amountCandidates[].ownership="GROUP_TOTAL"` |
| `EVENT_TOTAL` | **금액 소유 범위**(지위 아님) | **`HELD`**(사건 전체 총액) | `amountCandidates[].ownership="EVENT_TOTAL"` |

- 하나의 필드에 두 축이 섞이던 v228 의 문제를 분리했다: **공개 필드 = 지위(HELD|CONFLICT)만**, 소유 범위는 내부 별도 필드(`ownership`)로 보존.
- 복합 상태(그룹 총액 + 충돌)는 공개 `CONFLICT` 우선(지위가 더 강한 충돌), 내부에는 `ownership=GROUP_TOTAL`·`amountStatus=CONFLICT`·`candidateAmount`·`reasonCodes`·`sourceCellId`·`allocationRowKey` 가 함께 남는다.
- 저장 객체에 남아 있는 구 4상태(`GROUP_TOTAL`/`EVENT_TOTAL`)는 공개 변환(`toPublicExtracted`)에서 `HELD` 로 **호환 투영**된다(기존 저장 객체·과거 버전 키 호환).

## 3. 케이스별 실측 (`results/amountstatus-contract.json` 케이스 9 + 파이프라인)

| 상황 | 저장 행(입력) | 공개 행(investmentAmount / amountStatus) | 키 존재 | 웹 표시 금액·total·missing | 비고 |
|---|---|---|---|---|---|
| 정상 개인 금액 | `1500000000` | `1500000000` / **키 없음** | 없음 | `1500000000` · total 1500000000 · missing 0 | 정상 확정 금액 표현 불변 |
| **실제 0원** | `0` | `0` / **키 없음** | 없음 | **`0`** · total 0 · missing 0 | v228 웹은 null 로 잃었음(API-X04); RC1 은 0 보존 |
| 개인 금액 미확정(명시 null) | `null`, `amountStatus:"HELD"` | `null` / `HELD` | 있음 | `null` · missing 1 | shares×발행가 재산출 차단 |
| 금액 충돌 | `null`, `amountStatus:"CONFLICT"`, `amountCandidates:[…]` | `null` / `CONFLICT` | 있음 | `null` · missing 1 | 공개에 `amountCandidates` 없음 |
| 실제 금액 미기재(키 부재) · 파생 가능 | 키 부재, `shares:1000000`(+issuePrice 1000) | 키 부재(investmentAmount 키 없음) | 없음 | `1000000000`(기존 파생 계약 유지) | 키 부재만 파생 허용 |
| 실제 금액 미기재(키 부재) · 파생 불가 | 키 부재, `shares:null` | 키 부재 | 없음 | `null` · missing 1 | 0원을 만들어 내지 않음 |
| 과거 저장 객체 `GROUP_TOTAL` | `null`, `amountStatus:"GROUP_TOTAL"` | `null` / **`HELD`** | 있음 | `null` · missing 1 | 호환 투영(v228 은 GROUP_TOTAL 그대로 노출) |
| 과거 저장 객체 `EVENT_TOTAL` | `null`, `amountStatus:"EVENT_TOTAL"` | `null` / **`HELD`** | 있음 | `null` · missing 1 | 동일 |
| **복합 상태**(그룹 총액+충돌) | `null`, `amountStatus:"CONFLICT"`, `amountCandidates:[{ownership:"GROUP_TOTAL", candidateAmount:500000000}]` | `null` / **`CONFLICT`** | 있음 | `null` · missing 1 | ownership 은 내부만(공개 비노출) |
| 저장 파이프라인: 그룹 총액(rowspan) 문서 | 5행 모두 `investmentAmount:null`, `amountStatus:"HELD"` | 5행 `null` / `HELD` | 있음 | amount `null` ×5 · total null · missing 5 | 내부 `amountCandidates` 전행 `ownership:"GROUP_TOTAL"`, `reasonCodes:["identity-proven","amount-group-total-not-individual","identity-kept-group-amount-separate"]`, 공개 객체에 `amountCandidates` 없음 |

## 4. 계약 영향표 (생산자·소비자)

| 지점 | 파일 | 변경 | 호환 영향 |
|---|---|---|---|
| 저장 객체 행 타입 | `artifacts/api-server/src/dart-bot/types.ts` | `amountStatus?: "HELD" \| "CONFLICT"` 추가(선택) | 기존 행(키 없음)·기존 4상태 저장 객체 허용 |
| 저장 투영(판정→행) | `…/dart-bot/service.ts` | 물리 신원 키 연결된 보류·충돌 판정만 행에 적용, 공개 지위는 `toPublicAmountStatus`(CONFLICT→CONFLICT, 그 외 HELD)로만 기록, `investmentAmount=null`, 소유 범위·후보금액·근거는 `amountCandidates` 내부 | 정상 확정 행(키 없음) 표현 불변 |
| 공개 변환 | `artifacts/api-server/src/routes/public.ts` `toPublicExtracted` | ① 내부 키 제거 목록에 `extractedEventId`·`extractedTemporalRole` 추가(기존 `amountCandidates`·`extractedDocumentId`·`recipientProjectionMarker`·`gateIssues`·`fieldSources` 유지) ② 행 `amountStatus` 정규화: `HELD`·`CONFLICT` 만 통과, 그 외 문자열/구 4상태 → `HELD` ③ 내부 후보금액·소유 범위 공개 비노출 | **공개 스키마 선언 없음**: `lib/api-zod`·`api-spec`·`api-client-react` 에 `recipientDetails`/`amountStatus` 스키마 0건(추출 JSON 은 저장 blob 그대로 반환) → 스키마·타입 변경 불필요. 선택 필드라 기존 소비자 무영향 |
| 웹 표시 모델 | `artifacts/dart-admin/src/lib/inspector-model.ts` `recipientGroupsOf` | 실제 0원 보존(`hasAmountKey && typeof number` → 0), 명시 null·`HELD`/`CONFLICT` → 파생 금지(null), 키 부재만 `shares × issuePrice` 파생 | v228 웹 0원 소실 회귀 해소(API-X04) |
| 텔레그램 렌더러 | `…/dart-bot/renderers/index.ts` | 단일 대상자 조달총액 폴백에서 `amountCandidates` 보유 또는 행 `amountStatus ∈ {HELD, CONFLICT}` → 차단 | 폴백 확정 금액 오염 방지(보강) |
| 저장 게이트 | `…/dart-bot/extracted-store-guards.ts` | marker mode 3종(`authoritative-replace`·`authoritative-replace-empty`·`new-object-fill`) → `recipients-authoritative-projection` | 기존 applied 문자열 유지 |
| 스펙·시험 | `spec frozen-v228rc1-external-reference-spec.json` `API-X01~04` | 5채널 독립 OR(재노출)·0원/null/키부재 | 4/4 PASS |

## 5. 승인 선행 조건 대조 (v8.23 §15)

| 선행 조건 | 상태 | 근거 |
|---|---|---|
| 기존 API 응답 스키마 및 타입 대조 | 대조 완료 — 공유 스키마에 해당 필드 선언 0건 | `lib/api-zod`·`api-spec`·`api-client-react` grep 0 |
| 기존 소비자 선택 필드 허용 | 확인 — 웹·렌더러·저장 게이트 모두 키 부재/선택으로 처리, 전체 `node --test` 실패 집합 v228 과 동일 | `results/full-node-test-rc1.log` |
| 신규 필드 없는 과거 저장 객체 호환 | 확인 — 구 4상태 → HELD 투영, 키 없는 행 불변 | 케이스 7·8 |
| `null`, 키 부재, 실제 0원 구분 | 확인 | 케이스 2·3·5·6 |
| 그룹·사건 총액과 충돌 지위 분리 | 확인 — 공개 HELD/CONFLICT, 내부 ownership | 케이스 9 + 파이프라인 |
| 동일 이름 별도 배정 행별 판정 유지 | 확인 — `LINK-02`(같은 이름 두 행 CONFIRMED/CONFLICT 각각) · `allocationRowKey` 연결 | `results/rc1-specs-observation.json` LINK-02 |
| API·웹에서 내부 후보금액 미노출 | 확인 — `amountCandidates` 공개 객체에 없음(9케이스 + 파이프라인 `hasAC:false`) | `results/amountstatus-contract.json` |
| 정상 확정 금액 표현 불변 | 확인 — 키 부재·금액 그대로, PRF-04·PRF-05A·골든63 변경 0 | `results/golden63-v228-vs-rc1.json` |
| **공개 API 실제 적용** | **미적용(격리 후보)** — hk님 별도 결정 필요 | — |
