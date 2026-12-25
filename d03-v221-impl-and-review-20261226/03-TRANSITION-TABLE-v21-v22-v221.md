# 03. 전이표 — v2.1 → v2.2 → v2.2.1

변화가 **관측된** 행만 적는다. 적지 않은 문서·필드는 세 판본에서 동일하다.
근거: `results/cohort33-v221.jsonl` ↔ v2.2 `results/cohort33-v22.jsonl` ↔ v2.1 `cohort33-v21extra.jsonl`,
`results/harness-v221-run.json` ↔ v2.2 `harness-v22-run.json`, `logs/golden-corpus-test.log`.

## 1. 33코호트 (실공시 33건)

### 1.1 핵심 14필드 (`state·value·app·B·C·form·issue·ref·ddr·shares·conv·fundingAmount·derivedState·derivedValue`)

| 접수번호 | 필드 | v2.1 | v2.2 | v2.2.1 | 분류 |
|---|---|---|---|---|---|
| 20201014000275 | shares | 2 | null | null | v2.2 오염 교정 유지(v2.2.1 변화 0) |
| 그 외 32건 | — | — | — | — | **v2.2 → v2.2.1 변화 0** |

### 1.2 부수 필드 (v2.2 → v2.2.1 변화 19건)

| 접수번호 | 필드 | v2.2 | v2.2.1 | 원인·분류 |
|---|---|---|---|---|
| 20200924000435 | callOption | rate 0.70% / max 420,000,000 | null / null | J4 인수대가·과거 문맥 오염 제거(hasCallOption 유지) |
| 20201014000275 | callOption | rate 0.70% / max 420,000,000 | null / null | J4 |
| 20201014000275 | issueRound | `3회` | null | J7 정합: 같은 구역 `제1회`·`제3회` 명칭 공존 → 상충 미확정(형제) |
| 20250908000204 | callOption | rate 0.15% / max 120,000,000 | null / null | J4 |
| 20251124000234 | callOption | rate 0.30% / max 1,170,000,000 | null / null | J4 |
| 20251127001280 | callOption | rate 0.30% / max 1,170,000,000 | null / null | J4 |
| 20260916000455 | callOption | rate 0.15% / max 73,500,000 | null / null | J4 |
| 20260922000501 | currency / exchangeRate | USD / 1509.9 | KRW / null | J1 타 사건 절(DR 등) 통화·환율 제거 |
| 20260922000501 | callOption | rate 0.30% / max 450,000,000 | null / null | J4 |
| 20261102000262 | callOption | rate 100.0% / max 270,000,000,000 | null / null | J4 |
| 20261105000517 | callOption | rate 50% / max 390,000,000,000 | null / null | J4 |
| 20261106000434 | callOption | rate 100.0% / max 300,000,000,000 | null / null | J4 |
| 20261201000380 | currency / exchangeRate | USD / 1509.9 | KRW / null | J1 |
| 20261201000380 | callOption | rate 0.30% / max 450,000,000 | null / null | J4 |
| 20261207000311 | currency / exchangeRate | USD / 1509.9 | KRW / null | J1 (실문서 검증 대상) |
| 20261207000311 | callOption | rate 0.30% / max 780,000,000 | null / null | J4 |
| 그 외 | — | — | — | **정상정보 손실 0 · 오류 0** |

- 참고(v2.2의 코호트 전이): v2.1 → v2.2 핵심 필드 변화는 `20201014000275 shares 2→null` 1건이었고,
  부수 필드로 `withdrawalReason` 제거·spans 증가 등이 있었다(v2.2 보고서).
- v2.2 → v2.2.1 코호트 `fundingAmount`·`shares`·`conversionPrice`·`issueRound`(요약 계약값) 변화 **0**.

## 2. harness-v41 116행

| caseId | 필드 | v2.2 | v2.2.1 | 상태 |
|---|---|---|---|---|
| CE-V2-04 | observed.issue / observed.shares | null / null | 10000 / 1000000 | UNDETERMINED 유지(J7 상세 회차 매칭으로 관측 채워짐) |
| X06-REAL-20201014000275 | callOption.limitRate / maxAmount | 0.70% / 420,000,000 | null / null | FAIL 유지(J4) |
| X06-REAL-20201014000275 | sibling.issueRound·treasuryBondAcquisition.issueRound | `3회` | null | FAIL 유지(J7 형제) |
| X06-REAL-20211215000387 | callOption.limitRate / maxAmount | 100% / 40,000,000,000 | null / null | FAIL 유지(J4) |
| X06-REAL-20211224000411 | callOption.limitRate / maxAmount | 100% / 40,000,000,000 | null / null | FAIL 유지(J4) |

- 상태 분포 변화 0: adv34 32/2 · indrev28 27/1 · design 3 CP · ce01-15 4/7/3/1 · cexv2 11 CP/2 UND · x06 3/3 · manual 17.
- 기대 파일 sha256 `418df5a7…0a563` 불변. `evidenceValid:true`.

## 3. 골든 코퍼스 63건

- 기대값 시험 PASS(3/4).
- 스냅샷 해시 불일치 8필드(재캡처 안 함):

| 접수번호 | 필드 | v2.2 | v2.2.1 | 분류 |
|---|---|---|---|---|
| 20260513000874 | withdrawalReason | 오염 사유 | 제거 | v2.2 기존 |
| 20260323001726 | withdrawalReason | 오염 사유 | 제거 | v2.2 기존 |
| 20261202000349 | withdrawalReason | 오염 사유 | 제거 | v2.2 기존 |
| 20261202000387 | correctionTableItems | after 덮어쓰기 | 제거 | v2.2 기존 |
| 20261202000394 | correctionTableItems | after 덮어쓰기 | 제거 | v2.2 기존 |
| 20260513000874 | recipientDetails / subscribers / recipientTableRejected | 오염 대상자 행 1건(`배정주식수 (주)`)/[그 이름]/true | [] / [] / false | **v2.2.1 신규** — J2 `generalFundingAmount` 상충→null 로 오염 행 제거 |

## 4. 시험

| 시험 | v2.1 | v2.2 | v2.2.1 |
|---|---|---|---|
| 전체 `node --test` (1264 tests) | 1208 pass / 54 fail / 2 skip | 1206 pass / 56 fail / 2 skip | **1206 / 56 / 2** (실패 집합 동일) |
| DB 부재(환경 미실행) | 54 | 54 | **54** (동일 집합) |
| `d03-v21-structural-correction` V21-12 | PASS | FAIL(설계 전이) | FAIL(동일) |
| 골든 스냅샷 | — | FAIL(5필드) | FAIL(8필드) |
| 적대 30건(재구성 판본) | 11/30 | 16/30 | **30/30** |
| 신규 v2.2.1 제품 회귀시험 | — | — | **41/41 PASS** |
