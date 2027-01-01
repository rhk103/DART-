# P2-C 정책 제안 — 공개 API·OpenAPI `amountStatus` 계약 문서화 (변경안 · 호환성 분석)

> 상태: **제안 문서만 작성** — 제품 `lib/api-spec/openapi.yaml`·`routes/public.ts`·`routes/admin/reports.ts` 코드는 이번 P2-C에서 수정하지 않았다(공개 API 계약 변경 금지 경계 준수).
> 현재 런타임은 아래 제안의 "문서화" 부분을 **이미 반환**하고 있으나 OpenAPI 스키마에는 자유 객체(`additionalProperties: true`)로만 적혀 있어, 소비자가 금액 상태 계약을 알 수 없다.

## 1. 현재 런타임 계약(코드로 확인한 사실)

### 1.1 공개 API `GET /api/public/disclosures/:id` → `extracted: PublicDisclosureDetail.extracted`
- `artifacts/api-server/src/routes/public.ts` `toPublicExtracted` / `toPublicRecipientRow`:
  - 최상위 제거 키: `gateIssues`, `fieldSources`, `amountCandidates`, `extractedDocumentId`, `extractedEventId`, `extractedTemporalRole`, `recipientProjectionMarker`.
  - `recipientDetails[]` 행 제거 키: `amountCandidates`, `candidateAmount`, `ownership`, `amountOwnership`, `sourceCellId`, `allocationRowKey`, `disposition`, `reasonCodes`, `extractedDocumentId`, `extractedEventId`, `extractedTemporalRole`, `recipientProjectionMarker`, `gateIssues`, `fieldSources`, `rowEvidence`, `identityEvidence`, `allocationEvidence`, `identityProof`, `identityBasis`, `ownershipEvidence`, `allocationFacts`.
  - 행에 `amountStatus` 가 있으면 **`"CONFLICT"` 아니면 전부 `"HELD"`** 로 투영(구 4상태 `GROUP_TOTAL`·`EVENT_TOTAL`·미등록 값 포함)하고 `investmentAmount` 는 `null` 로 강제한다.
  - 즉 공개 행의 금액 상태는 `HELD | CONFLICT` 두 값만 나온다(`v2.2.8-RC2 EXT-RC1-07` 계약).
- `lib/api-spec/openapi.yaml:3624` `PublicDisclosureDetail.extracted` 는 `type: object, additionalProperties: true` (스키마 미정의).

### 1.2 관리자 API `POST /api/admin/reports/:id/extraction-corrections` 400 응답
- `artifacts/api-server/src/routes/admin/reports.ts:735-742`:
  ```json
  { "error": "금액 상태 일관성 오류: ...", "amountStatusIssues": ["recipientDetails[1](이름): ...", "..."] }
  ```
- `amountStatusIssues` 는 P1-D에서 추가됐고 P2-C에서 물리 행 키·소유권·다중 후보 규칙이 확장됐다. OpenAPI의 공통 `ErrorResponse`(`{error: string}`)에는 이 필드가 없다(미문서).

## 2. 제안 변경안 (문서화 + 선택적 추가 필드, 모두 하위 호환)

### 2.1 공개 응답 — `extracted.recipientDetails[]` 공개 계약 명시(런타임 동작 변경 없음)
```yaml
components:
  schemas:
    PublicRecipientAmountStatus:
      type: string
      enum: [HELD, CONFLICT]
      description: >-
        Amount is withheld (HELD) or disputed (CONFLICT). When present,
        investmentAmount is null and must not be rendered as an amount.
        Legacy stored values (GROUP_TOTAL/EVENT_TOTAL/unknown) are projected to HELD.
    PublicDisclosureRecipient:
      type: object
      additionalProperties: true
      properties:
        name:
          type: string
          description: Recipient display name as stored (never a table header).
        investmentAmount:
          type: [number, "null"]
          description: >-
            Confirmed amount in KRW, or null when absent/withheld/disputed.
            0 is a legitimate explicit value (원문에 0원 명시) — null과 구분한다.
        amountStatus:
          $ref: "#/components/schemas/PublicRecipientAmountStatus"
        investmentRatio:
          type: [number, "null"]
        relationship:
          type: [string, "null"]
        representative:
          type: [string, "null"]
        largestShareholder:
          type: [boolean, string, "null"]
        # 아래 내부 키는 공개 응답에 절대 포함되지 않는다(문서화 목적의 명시).
        # amountCandidates, candidateAmount, ownership, allocationRowKey,
        # sourceCellId, disposition, reasonCodes, extractedEventId,
        # recipientProjectionMarker, fieldSources, gateIssues
    PublicDisclosureDetail:
      allOf:
        - $ref: "#/components/schemas/PublicDisclosureSummary"
        - type: object
          properties:
            extracted:
              type: object
              additionalProperties: true
              properties:
                recipientDetails:
                  type: array
                  items:
                    $ref: "#/components/schemas/PublicDisclosureRecipient"
              # amountCandidates / extractedEventId / extractedDocumentId /
              # extractedTemporalRole / recipientProjectionMarker / fieldSources /
              # gateIssues 는 공개 응답에서 제거된다.
```

### 2.2 관리자 400 응답 — 현재 필드 문서화 + v2 구조화 필드(선택 추가)
```yaml
    ExtractionCorrectionViolation:
      type: object
      properties:
        error:
          type: string
        amountStatusIssues:
          type: array
          items:
            type: string
          description: >-
            Human-readable invariant violations in Korean, one per issue
            (existing runtime field, previously undocumented).
        amountStatusIssueDetails:          # P2-C 제안(선택·추가 전용, 아직 미구현)
          type: array
          items:
            type: object
            properties:
              path: { type: string, example: "recipientDetails[1]" }
              field: { type: string, enum: [amountStatus, investmentAmount, amountCandidates, allocationRowKey, ownership] }
              rowIndex: { type: [integer, "null"] }
              name: { type: [string, "null"] }
              code:
                type: string
                enum:
                  - invalid-status
                  - held-with-amount
                  - missing-candidates
                  - candidate-key-not-found
                  - candidate-key-duplicate
                  - candidate-key-name-conflict
                  - keyless-candidate-on-keyed-row
                  - ownership-status-mismatch
                  - status-mismatch
                  - conflicting-candidate-status
              message: { type: string }
```
- `amountStatusIssues`(문자열 배열)는 그대로 유지한다(기존 관리자 UI·시험 호환).
- `amountStatusIssueDetails` 는 **추가 전용** 필드다. 서버가 채우면 관리자 편집기가 `rowIndex`·`field`로 JSON 입력의 해당 행을 바로 짚을 수 있다(FIND-07 A안 2단계).

## 3. 호환성 분석

| 변경 | 종류 | 파괴 가능성 | 근거·완화 |
|---|---|---|---|
| `PublicDisclosureRecipient` 스키마 문서화 | 문서만 | 없음 | 런타임은 이미 `amountStatus`·`investmentAmount:null`을 반환(`toPublicRecipientRow`). 자유 객체였으므로 생성 클라이언트 타입이 좁아지지 않고, 선택 속성 `amountStatus?` 는 기존 응답을 그대로 허용. |
| 공개 행 `investmentAmount: null` + `amountStatus` | 문서만(이미 동작) | 낮음 | `investmentAmount`는 이미 `null`을 포함(미기재 행). 숫자만 기대하는 소비자는 상태 공개 계약 이전에도 `null` 처리가 필요했다. |
| `amountStatusIssueDetails` 추가 | 선택 필드 추가 | 없음 | 400 응답에만 나타나는 추가 속성. 문자열 `amountStatusIssues`·`error` 유지. |
| (비채택) 내부 후보금액 공개 | 제안 안 함 | 높음 | `candidateAmount`·`allocationRowKey`·`ownership` 은 내부 근거다. 노출 금지 경계(`INTERNAL_RECIPIENT_ROW_KEYS`) 유지. |
| (별도 정책) 텔레그램·요약 B안 문구 | 사용자 노출 텍스트 | 중간 | 메시지 스냅샷·골든과 얽힘 → 정책 승인 후 별도 트랙(P2-G/후속). 이번엔 격리 캡처만. |

## 4. 권고 순서
1. **즉시(무해)**: 위 2.1·2.2의 문서화 + `amountStatusIssues` 문서화를 OpenAPI에 반영하고, 생성 클라이언트 재생성 시 공개 타입에 `PublicDisclosureRecipient` 가 추가되도록 한다.
2. **A안 승인 시**: `amountStatusIssueDetails` 를 서버 `validateAmountStatusConsistency` 결과에서 파생(현재 문자열 메시지는 유지, 파서는 메시지 문법의존 금지).
3. **B안 승인 시**: 테스트 골든·메시지 스냅샷 갱신을 같은 커밋에서 승인 근거와 함께 수행(동결 골든 임의 수정 금지 원칙).
