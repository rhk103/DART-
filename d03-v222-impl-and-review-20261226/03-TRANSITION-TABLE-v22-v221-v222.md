# 03. 전이표 — v2.2 → v2.2.1 → v2.2.2

변화가 **관측된** 행만 적는다. 적지 않은 문서·필드는 판본 간 동일하다.
근거 파일(모두 `downloads/dart-main-d03-v222-impl-20261226/results/` 및 v2.2.1 결과):
- 33코호트: `cohort33-v221-full.jsonl` ↔ `cohort33-v222-full.jsonl` (본 구현 재실행, 33행)
  및 `dart-main-d03-v221-impl-20261225/tests/indrev-v221-adv/results/cohort-structured-diff.jsonl`
- harness: `harness-v222-run.json` ↔ v2.2.1 `results/harness-v221-run.json`
- 골든: `logs/golden-corpus-test.log`, `logs/dart-golden-test.log`
- 독립 반례: `results/adv-indrev-v222.json` ↔ v2.2.1 `adv-indrev-v221.json`

## 1. 33코호트 (실공시 33건 · `structured` 전체 + `attribution` + `resolution`)

### 1.1 v2.2 → v2.2.1 (기존 기록, `02-COHORT-51FIELD-GROUND-TRUTH.md` 참조)

- `structured` 전체 경로: **18문서 51필드**(개별 필드 슬롯 기준 — v2.2.1 보고의 "19건"은 문서·항목 계수 단위, `02` §1).
- 핵심 14필드(`state·value·app·B·C·form·issue·ref·ddr·shares·conv·fundingAmount·derivedState·derivedValue`): 변화 0.
- 변화 51필드 = 입증된 오염 제거 41 · 입증된 정상 복원 7 · 의미 미확정 3.
- 정정: v2.2.1 전이표 말미의 "`issueRound`(요약 계약값) 변화 0" 문구는 같은 표의 `20201014000275 issueRound 3회→null` 행과
  충돌한다(`04-ERRATA-V221-REPORTS.md` E-02). 정본: **최상위 `issueRound` 변화 1건**(공개 형식 `317회` 계약은 불변·값 null 전이 1건).

### 1.2 v2.2.1 → v2.2.2 (**변화 0**)

| 범위 | 결과 |
|---|---|
| `structured` 전체 경로 (33문서) | **0필드 변화** |
| `attribution`(spans·form·B·C) · `resolution`(state·value) | **0필드 변화** |
| 두 실행 파일 SHA256 | 동일 `408fd34af472cdbc536…` (292,154바이트) — `results/cohort33-diff-v221-v222.json` `{total:0, docsChanged:0}` |

## 2. harness-v41 (116행)

| 지표 | v2.2.1 | v2.2.2 |
|---|---|---|
| 총 행 | 116 | 116 |
| evidenceValid | true | true |
| adv34 | 32 PASS / 2 FAIL | 32 PASS / 2 FAIL |
| indrev28 | 27 PASS / 1 FAIL | 27 PASS / 1 FAIL |
| design-v2-conditional | 3 CONDITIONAL_PASS | 3 CONDITIONAL_PASS |
| ce01-15 | 4P / 7CP / 3CF / 1U | 4P / 7CP / 3CF / 1U |
| cev2-01-14 | 11CP / 2U | 11CP / 2U |
| x06-regression | 3P / 3F | 3P / 3F |
| manual-reference | 17 | 17 |
| **행 단위 JSON 차이** | — | **116행 중 0행 차이** (summary 완전 동일) |

- `EXPECTATIONS.v41.json` sha256 `418df5a7cc46641cb1fe9159739d33aae308080d822cf0806554ae2f6cf0a563` 불변.

## 3. 골든 코퍼스 (63건)

| 시험 | v2.2.1 | v2.2.2 |
|---|---|---|
| `parse-golden-corpus` 기대값 63건 (`ok 2`) | PASS | PASS |
| `dart-golden` 12대 유형 렌더 | PASS | PASS |
| 구조화 스냅샷 불일치 필드 | 8필드 | **동일 8필드** (재캡처 안 함) |

- 8필드: `20260513000874` `recipientDetails`·`recipientTableRejected`·`subscribers`·`withdrawalReason`,
  `20260323001726` `withdrawalReason`, `20261202000387` `correctionTableItems`, `20261202000394` `correctionTableItems`,
  `20261202000349` `withdrawalReason`. v2.2.2 에서 새로 어긋난 필드 **0**.

## 4. 독립 적대 38건 (원본 기대·평가기 무수정)

| 판본 | 공식 PASS | FAIL |
|---|---:|---|
| v2.2.1 | 35/38 | IND-02 · IND-20 · IND-36 |
| **v2.2.2** | **38/38** | — (IND-02 → K1, IND-20 → K2, IND-36 → K3 에서 해소, 기존 정상 사례 유지) |

- 강화 평가기 병기: v2.2.1 강화 34/38(IND-24 추가 FAIL) → v2.2.2 강화 **38/38**.
- 신규 강화 반례 42건(평가 대상): v2.2.1 19 PASS/23 FAIL → v2.2.2 **42/42 PASS**. 음성 대조 결과는
  `results/enhanced-eval-v221-negative-control.json`.

## 5. 재구성 적대 30건 · 양성 대조군 · CE-14

| 자산 | v2.2.1 | v2.2.2 |
|---|---|---|
| adv30 재구성 | 30/30 | **30/30** |
| v41 양성 대조군 (8문서 10행 + 변형 11) | realPass true · 변형 11/11 FAIL | **동일** (`results/v41-positive-controls.json`) |
| CE-14 금액 오염 대조 행렬 (6종) | 6/6 · invarianceHolds true | **6/6 · true** (`results/ext-v2-e02-ce14-contrast-matrix.json`; v2.2.1 과 summary 동일, distSha256 만 상이) |

## 6. 전체 시험 (`node --experimental-strip-types --test test/*.test.mjs`)

| 지표 | v2.2.1 | v2.2.2 |
|---|---|---|
| tests / pass / fail / skip | 1264 / 1206 / 56 / 2 | **1264 / 1206 / 56 / 2** |
| 실패 이름 집합 차이 | — | **차집합 0 (onlyV222 0 · onlyV221 0)** |
| v2.2.1 제품 회귀 41건 | 41/41 | **41/41** |
| v2.2.2 신규 제품 회귀 37건 | — | **37/37** |

## 7. 관측 변화 분류표 (`PASS/FAIL` 외 — v2.2.2 관측 기준)

| 분류 | v2.2.2 에서 새로 관측된 건수 | 비고 |
|---|---:|---|
| 신규 오확정 | **0** | v2.2.1 대비 코호트·harness·골든 관측 변화 0 |
| 심각도 악화 | **0** | 위 동일 |
| 정상 숫자 손실 | **0** | 위 동일 (합성 반례 V222-40/42 의 열형 전환가액은 v2.2.1 에서 손실이었던 것을 v2.2.2 가 회복) |
| 정상 상태·사유 손실 | **0** | 위 동일 (IND-20 사유 회복) |
| 형제 오염 | **0** | 위 동일 |
| 미확정·경합 전이 | **0** | 위 동일 (합성 반례 V222-34/35/37/38/39 의 경합 전이는 의도 교정) |
| 검증기 오류 | **0** | 강화 평가기 `validationOk: true` (무효 케이스 0) |
| 환경 미실행 | **54** | 로컬 PostgreSQL 부재(DB 부재 54건, v2.2.1 과 완전 동일 이름 집합) — PASS 아님 |

- 위 "0" 의 근거는 33코호트 0필드·harness 116행 0차이·골든 동일 8필드이며, v2.2.2 코드 변경은 **합성 대조군(신규 반례 42건·
  제품 시험 37건)에서만** 관측 차이를 만든다.
