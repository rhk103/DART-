# 03 — v2.1 → v2.2 전이표 (harness · 시험 · 골든 · 33코호트)

기준 실행: `results/harness-v21-baseline-run.json` (v2.1 dist, 같은 harness-v41·같은 기대 파일) ↔ `results/harness-v22-run.json` (v2.2 dist `5f3cee52…3ff3`).

## A. harness-v41 상태 전이 — 33건 (99행 기준)

### A-1. FAIL → PASS (오확정·오탐 해소) — 17건

| suite/case | v2.1 | v2.2 | 해소된 결함 |
|---|---|---|---|
| indrev28/IR-01 | FAIL | PASS | 표제 꼬리 `(정정)` 미처리 |
| indrev28/IR-02 | FAIL | PASS | 표 행 표제(셀 분리) 미인식 |
| indrev28/IR-04 | FAIL | PASS | 표제 뒤 `공시일` 라벨 |
| indrev28/IR-05 | FAIL | PASS | 인용 내부 짧은 결정형 소절 조기 종료 |
| indrev28/IR-06 | FAIL | PASS | 다른 사건(`전환사채 발행 결정`) 동반표제 |
| indrev28/IR-09 | FAIL | PASS | 표지 회차 앞 회사명 토큰 |
| indrev28/IR-10 | FAIL | PASS | `증자전 발행주식총수` 를 현재 구조로 오인 |
| indrev28/IR-12 | FAIL | PASS | 정정 행 한정어 `전환사채 할인율` 20자 창 밖 |
| indrev28/IR-13 | FAIL | PASS | 문장 한정어 `교환사채 … 할인율` |
| indrev28/IR-14 | FAIL | PASS | 약어 한정어 `BW 할인율` |
| indrev28/IR-17 | FAIL | PASS | 0% + 단위생략 0 불완전 중복 |
| indrev28/IR-23 | FAIL | PASS | 인용 구역 표지·주식수가 현재 표지 덮음 |
| indrev28/IR-24 | FAIL | PASS | `합병 결정` 과거 첨부 표제 미분류 |
| indrev28/IR-25 | FAIL | PASS | 상동 |
| indrev28/IR-28 | FAIL | PASS | 상동 |
| x06-regression/X06-SYN-1 | FAIL | PASS | 절 표제 없는 `합병 후 조정 전환가액` 문구·폴백 |
| x06-regression/X06-SYN-2 | FAIL | PASS | 상동 |

(IR-03·IR-11·IR-16 등 이미 PASS 는 유지. IR-26 은 v2.2 최종 PASS 유지.)

### A-2. CONDITIONAL_FAIL → CONDITIONAL_PASS — 10건

DESIGN-N01a · DESIGN-N01b · DESIGN-IR-27 (신규 계약 3/3) · CE-02 · CE-05 · CE-06 · CE-12 · CE-13 · CE-13-HOSTGENUINE · CE-V2-01 · CE-V2-02 · CE-V2-06 · CE-V2-07 · CE-V2-09

### A-3. PASS → FAIL (설계 v2 규칙에 따른 의도된 전이) — 2건 + indrev FAIL 유지 1건

| suite/case | v2.1 | v2.2 | 이유 |
|---|---|---|---|
| adv34/N01a | PASS(conflict) | FAIL(undetermined) | M02 동반 블록 미입증 → 동반 −20 undetermined 가 호스트 −10 confirmed 와 경쟁 → undetermined. **DESIGN-N01a CONDITIONAL_PASS** |
| adv34/N01b | PASS(confirmed −10) | FAIL(undetermined) | M02 동반 블록 −10 무표지 → companion_event_unproven → undetermined. **DESIGN-N01b CONDITIONAL_PASS** |
| indrev28/IR-27 | FAIL(confirmed −30·rejected −10) | FAIL(undetermined·rejected −10) | M03 2,000줄 상한 → Z90-U, −30 undetermined. **DESIGN-IR-27 CONDITIONAL_PASS**. v2.1 실측은 설계와 반대(approved 기대는 −10/−30 상호배타) |

### A-4. 값 개선(상태 유지) — x06 REAL 3건

| case | v2.1 | v2.2 |
|---|---|---|
| X06-REAL-20201014000275 | shares 2 · conv 32 · postMerger(32/2/115694/60000000000) · 4 invariant FAIL | values null · postMerger null · `treasuryBondAcquisition_components_consistent`·`issueRound_exactName_consistent`·`forbidden_values` 해소 · **잔여: product_invariants_nonempty 1** |
| X06-REAL-20211215000387 | shares 228985 · conv 3625 · withdrawalReason 오염 · 3 invariant FAIL | values null · withdrawalReason null · `forbidden_values`·`withdrawal_state_reason_consistent` 해소 · **잔여: product_invariants_nonempty 1** |
| X06-REAL-20211224000411 | 상동 | 상동 |

### A-5. 변화 없음
CE-04(CF)·CE-08(CF)·CE-09(UND)·CE-V2-04(UND)·CE-V2-08(UND)·CE-14(CF, 값은 정상·assert 필드 경로 문제) — v2.1 과 동일.

---

## B. 기존 시험 전이 (`node --test` 1264건)

| 시험 | v2.1 | v2.2 | 분류 |
|---|---|---|---|
| `D03 v2.1 구조 교정 [V21-12]` 무표지 동반 표제 −10 → confirmed −10 | PASS | FAIL(undetermined) | **M02 설계 전이**(approved 기대 ↔ 설계 상호배타) — 시험 기대 무수정 |
| `실공시 63건 구조화 값 스냅샷(필드별 해시)` | PASS | FAIL 5필드 | 의도 변경(아래 표) — 스냅샷 미재캡처 |
| 나머지 1258건 | – | v2.1 동일 | DB 부재 54건 동일 집합, 나머지 PASS |

### 골든 스냅샷 의도 변경 5필드

| 문서 | 필드 | v2.1 → v2.2 | 근거 |
|---|---|---|---|
| 20260513000874 하이퍼코퍼레이션 | withdrawalReason | 오염 문장 → null | V2-E05 게이트 |
| 20260323001726 다보링크 | withdrawalReason | 오염 문장 → null | V2-E05 게이트 |
| 20261202000349 한국금융지주 | withdrawalReason | 오염 문장 → null | V2-E05 게이트 |
| 20261202000387 아시아나항공 | correctionTableItems | `after` 합병후값 덮어쓰기 제거 | EXT-V3-02 |
| 20261202000394 아시아나항공 | correctionTableItems | 상동 | EXT-V3-02 |

(골든 기대값 63건 `expectations.json` 시험은 PASS — conversionPrice 38218/32378·newShares 4578994/9265550·postMergerRatio 0.2736432 유지.)

---

## C. 33코호트 전이 (`results/cohort33-v21-to-v22-{core,extra}.txt`)

### C-1. 핵심 판정 필드 — 33건 중 25건 차이

| 문서 | 차이 | 분류 |
|---|---|---|
| 20201014000275 | shares 2 → null (+ spans 1→3) | **오확정 교정**(X06) |
| 20250714000377 · 20250718000540 · 20250904000385 · 20250912000389 · 20251124000234 · 20251127001280 · 20260130000664 · 20260205000556 · 20260916000291 · 20260916000304 · 20260916000455 · 20260916000467 · 20260916000474 · 20260916000479 · 20260922000501 · 20261023000435 · 20261105000517 · 20261105000520 · 20261106000275 · 20261106000282 · 20261106000434 · 20261106000453 · 20261201000380 · 20261207000311 | `spans`(인용 구역 수)만 증가 · state·value·app·B·C·issue·ref·ddr·shares·funding·recipients **불변** | 구조(구역 세분화) |
| 나머지 8건 | 차이 없음 | — |

### C-2. 추가 필드 — 21건

| 문서 | 차이 |
|---|---|
| 20201014000275 | conv 32 → null · exact 제1회 무기명식 전환사채 → null · postMerger → null (교정) |
| 20250714000377 · 20250718000540 · 20250908000204 · 20251124000234 · 20251127001280 · 20260130000664 · 20260205000556 · 20261127001813 · 20261201000380 · 20261207000311 (11건) | withdrawalReason 오염 → null |
| 20250904000385 · 20250912000389 · 20260916000455 · 20260916000467 · 20260916000479 · 20261105000517 · 20261105000520 · 20261106000275 · 20261106000282 (9건) | spanZones [] → ["Z90-2"] (값 불변) |
| 20260922000501 | spanZones ["Z90-2"] → ["Z90-2","Z90-U"] |
| 그 밖의 필드(issue·ref·ddr·funding·recipients·callOption·currency·exchangeRate·invariants) | 변화 0건 |

### C-3. 정상정보 손실 점검
- 정상 확정값 상실: **0건** (fundingAmount·issuePrice·referencePrice·disclosedDiscountRate·recipients·callOption·currency·exchangeRate 전 문서 불변)
- 정상 상태 상실: **0건** (state 33건 중 32건 동일, 20201014000275 는 오확정 교정)
- 형제 필드 오염 변화: withdrawalReason 11건 제거 외 없음.
