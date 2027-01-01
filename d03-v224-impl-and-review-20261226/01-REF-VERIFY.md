# 01. 참조 패키지 파일화·자체 검증 (`D03-V224-EXTERNAL-REFERENCE v1.0-RC1`)

- 원문: `attachments/2026-12-26/Pasted text-86b0f9129a644b85b0ffa99d9ead6223.txt` (3,843줄)
- 파일화 위치: `downloads/d03-v224-external-reference-20261226/`
- 파일화 방법: 첨부 문서의 코드 펜스 원문을 토씨 수정 없이 그대로 옮김(python 슬라이스). 파일 수·행 수:

| 파일 | 행 | 비고 |
|---|---:|---|
| `reference/evidence.ts` | 275 | 원문 펜스 162–438 |
| `reference/identity.ts` | 148 | 452–601 |
| `reference/resolution.ts` | 169 | 624–794 |
| `reference/funding.ts` | 256 | 824–1081 |
| `reference/bond-terms.ts` | 219 | 1132–1352 |
| `reference/recipients.ts` | 327 | 1388–1716 |
| `reference/projection.ts` | 166 | 1757–1924 |
| `tests/reference.test.ts` | 692 | 2235–2928 |
| `tests/compare-indrev.mjs` | 319 | 2966–3286 |
| `tsconfig.json` | 18 | 2206–2225 |
| `package.json` | 6 | 2941–2948 |

- `node_modules` 는 `/workspace/dart/node_modules` 로의 심링크(@types/node·typescript 재사용, 외부 설치 0). `tsc` 는 `/workspace/dart/node_modules/.bin/tsc` (TypeScript 5.9.3), Node v22.14.0 (`/workspace/.tools/node22/bin/node`).

## 1. 컴파일

```
cd downloads/d03-v224-external-reference-20261226
/workspace/dart/node_modules/.bin/tsc -p tsconfig.json   → exit 0 (진단 0)
```
- 타입 오류 0건. `build/reference/*.js` 7개·`build/tests/reference.test.js` 생성.
- **참조 구현 자체 오류 수정: 0건** (수정 전후 기록할 사항 없음).

## 2. 참조 계약 시험 44건

```
node --test build/tests/reference.test.js  → exit 0 · tests 44 · pass 44 · fail 0
```
- 로그: `results/reference-test.log`
- 전건 실행·판정 완료. 참조 문서 §04 의 "직접 실행 0건" 상태를 실제 실행으로 해소.

## 3. 독립 원시증거 120건 자동 대조

```
node tests/compare-indrev.mjs /workspace/downloads/dart-main-d03-v223-impl-20261226/tests/indrev-v223-adv \
  > results/independent-120-comparison.json  → exit 0
```
- `mismatches: 0` · 40건 × 3판본 = 120결과 전수 재평가 일치.
- 요약: **v2.2.1 14P/26F · v2.2.2 19P/21F · v2.2.3 34P/6F · invalid 0**.
- 전이: `fail->fail->pass` 13 · `pass->fail->pass` 3 · `fail->fail->fail` 4 · `fail->pass->fail` 1 · `pass->pass->pass` 10 · `fail->pass->pass` 8 · `pass->fail->fail` 1.
- SHA256 지문: cases `5b04f468…` · evaluator `f125a2f9…` · v221 `8071188d…` · v222 `3863b002…` · v223 `d27b26b5…`.
- 이 프로그램은 제출 자료 정합성 검사이며, 제품 독립 재실행이 아니다(문서 §05 한계 그대로).

## 4. 참조 패키지에서 관찰한 한계(제품 통합 시 보완 대상 — 문서 §11)

- `eventId`·`securityId`·`CorrectionLink`·`scopeProof`·`proofId` 는 실제 제품 근거로 생성해야 한다. 제품 구현은 참조 타입을 그대로 이식하지 않고 **기존 모듈·타입에 흡수**했다(근거: `02-DIFF-AND-CHANGE-MAP.md`).
- 참조 `resolveFunding` 의 FX `appliesTo`·`scopeProof` 요구는 제품의 `bindFundingCurrency`(절·preamble·foreignEvent 규칙)로 대응했다.
- 참조 `recipients.ts` 의 2단계 분리는 제품에서 **부분만** 반영(선언/파생 출처 색인 + 전체 배정 입증). `P06`·`P07`·`P09` 미구현.
