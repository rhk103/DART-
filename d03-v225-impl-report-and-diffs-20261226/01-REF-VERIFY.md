# 참조 패키지 보강 및 검증 — `d03-v225-external-reference-20261226`

## 보강 내용(외부 감사 v8.6 EXT-V224-01~17 중 참조 패키지 해당분)
| ID | 파일 | 내용 |
|---|---|---|
| REF-V225-01 | `reference/identity.ts` | 상위 회차 미확정(`confirmedMain === null`)인데 상세 후보가 있으면 `undetermined "parent-round-not-proven"` — 상세 회차 단독 채택 금지(EXT-V224-12). |
| REF-V225-02 | `reference/funding.ts` | 이미 원화 환산된 금액(`already-converted`): 단위 미입증 → `undetermined "domestic-unit-not-proven"`, 단위≠KRW → `conflict "currency-evidence-disagrees"`; 외화원금(`foreign-principal`): 통화 미입증 → `undetermined "currency-not-proven"`, KRW·환율 불일치 → `conflict`. |
| REF-V225-03 | `reference/funding.ts` | `FundingBundle.supportingForeign {currency, principal, rate, sourceIds}` — 환산액 + 외화 근거 보존(EXT-V224-09). 외화 원금 유효 + 통화≠KRW 일 때만 생성, 그 외 `null`. |

## 검증
- `tsc -p tsconfig.json` → **exit 0**
- `node --test build/tests/reference.test.js` → **53/53 PASS** (기존 1~44 + 신규 45~53: REF-V225-01~03 및 양성 대조)
- 로그: `results/reference-test-v225.log`
- 무결성: 패키지 내 `SHA256SUMS.txt` 는 **자기 자신(SHA256SUMS.txt)을 제외**한 12개 파일만 해시한다(현재 `sha256sum -c` 12/12 OK). 루트 `build/`·`node_modules/` 는 해시 대상에서 제외(컴파일 산물·의존성). v2.2.4 시점 패키지(`d03-v224-external-reference-20261226`, 44/44)는 **미변경**.
