# 01. `EXT-V227-01` 합계 10배 오류 분리 확인 — 정정 부록

- 작성: 2026-12-27 (KST) · `D-03 v8.21 §17` 트랙 A+B+F 읽기 전용 조사 · 승인 `#173058`
- 기준선(동결, 무변경): 감사저장소 `rhk103/DART-` `87496dc4acac3ec9608415cfba0e8409b2ca7d00` · `/workspace/downloads/d03-v227-impl-20261227/dist-v227.mjs` `aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608` · `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`
- 경계: **기존 보고서·원본 수정 0건**(이 문서는 정정 부록만) · 외부 신규 수집 0건 · 제품·CI·DB·기대값 변경 0건 · Codex 호출 0건

> **한 줄 결론** — `198.2억원`은 **v2.2.7 구현 보고서 §7-2 한 줄의 단위 변환 오기**다. 실제 7행 합은 `198,200,000,000원 = 1,982억원`(보고서 값의 10배)이고, 조달금액은 `20,443,500,000원 = 204.435억원`이다. **제품 내부 `totalAmount`는 `198,200,000,000원`으로 정확**하며(동결 내부 번들 실측), 비율 계산·금액 표시 경로에도 같은 10배 오류는 **없다**. 다만 그 합계는 "개별 대상자 금액의 합"이 아니라 블록 총액과 단일 대상자 금액이 섞인 값이고(02 문서), 대사 대상 자체가 현재 공모가 아닌 과거 사건이다(EXT-V227-02~04).

---

## 1. 정정 부록 (기존 보고서 원문은 그대로 두고 이 부록만 append)

### 1.1 원문(수정 금지) — `/workspace/downloads/d03-v227-impl-20261227/00-V227-IMPLEMENTATION-REPORT.md` L157 (§7 잔여 위험·보류·정책 미결, 항목 2)

```text
2. **하이퍼코퍼레이션 `reconciliation: mismatch`**: 이 문서의 대상자 표는 *변동내역(이력)* 이라 같은 투자자가 회차별로 반복(7행 합 198.2억 ≠ 조달 204.4억). 대사 불일치는 이제 진단으로만 남고 행을 지우지 않는다. 이력 행의 중복 집계 여부는 별도 업무 정책(현재 7행 보존).
```

### 1.2 정정 문구 (append용)

```text
[정정 부록 — EXT-V227-01, 2026-12-27]
위 §7 항목 2의 "7행 합 198.2억"은 단위 변환 오기다. 올바른 값은 1,982억원(198,200,000,000원)이다.
  · 7행 단순합: 37,000,000,000 + 37,000,000,000 + 35,000,000,000 + 29,600,000,000
               + 29,600,000,000 + 15,000,000,000 + 15,000,000,000 = 198,200,000,000원 = 1,982억원
  · 조달금액(fundingAmount): 20,443,500,000원 = 204.435억원
  · 차이: +177,756,500,000원(+1,777.565억원 초과), 비율 969.5%(9.695배)
"약 97%(198.2/204.4), 약 6.2억 부족"은 위 오기에서 파생된 값이므로 함께 철회한다.
제품 내부 totalAmount는 198,200,000,000원으로 정상이다(동결 v227 내부 번들 실측).
단, 이 7행 합은 개별 투자자 귀속 금액의 합이 아니라 GROUP_TOTAL(TR1·TR6·TR11)과
INDIVIDUAL(TR15~TR18)의 혼합이며(02 문서), 비교 대상은 현재 공모(204.435억원)와
다른 과거 사건(제3자배정 변동내역)이다.
```

---

## 2. 직접 재계산 (동결 산출물 대조)

### 2.1 7행 금액의 출처 — 골든 diff 실측값

`downloads/d03-v227-impl-20261227/tests/golden63-diff-v226-v227.json` (sha256 `ef356869…5a78813`)의 유일한 변경 문서 `20260513000874`(하이퍼코퍼레이션, 변경 38항목) 중 금액 7항목:

| index | `path` | 변경 전(v226) | 변경 후(v227) |
|---:|---|---:|---:|
| 0 | `recipientDetails[0].investmentAmount` | 370 | 37,000,000,000 |
| 1 | `recipientDetails[1].investmentAmount` | 370 | 37,000,000,000 |
| 2 | `recipientDetails[2].investmentAmount` | 350 | 35,000,000,000 |
| 3 | `recipientDetails[3].investmentAmount` | 296 | 29,600,000,000 |
| 4 | `recipientDetails[4].investmentAmount` | 296 | 29,600,000,000 |
| 5 | `recipientDetails[5].investmentAmount` | 150 | 15,000,000,000 |
| 6 | `recipientDetails[6].investmentAmount` | 150 | 15,000,000,000 |

- 7행 합 = **198,200,000,000원**. `198,200,000,000 ÷ 100,000,000 = 1,982.0억원`.
- `20,443,500,000원` → `204.435억원`. `20,443,500,000 ÷ 100,000,000 = 204.435`.

| 항목 | 보고 내용(v8.21 §3.1의 "보고 내용" 열) | 독립 재계산 |
|---|---:|---:|
| 대상자 7행 단순합 | 198.2억 | **1,982억원 (198,200,000,000원)** |
| 조달금액 | 204.4억 | 204.435억원 (20,443,500,000원) |
| 차이 | 약 6.2억 부족 | **1,777.565억원 초과 (177,756,500,000원)** |
| 합계/조달금액 | 약 97% | **969.5% (9.695배)** |

- "약 97%", "약 6.2억 부족"은 `198.2 ÷ 204.435 = 96.95%`, `204.435 − 198.2 = 6.235`에서 나온 **오기 파생값**이다. `00-V227-IMPLEMENTATION-REPORT.md`에는 97%·6.2억이라는 문구 자체가 없다(v8.21 §3.1 표의 "보고 내용" 열에만 있음).
- 오기의 성격: `198,200,000,000원`을 십억 단위 숫자(`198.2`)로 놓고 단위를 `억`으로 적은 **단위 변환 착오**(1,982억 → 198.2억)로 보인다. 단, 기계적으로 198.2e8을 계산한 코드 흔적은 없다(§3).

---

## 3. 제품 내부 경로 — 코드·동결 번들 실행 결과 직접 확인

### 3.1 내부 `totalAmount` — 실측값은 정확하다

동결 내부 번들 `dist-v227-internal.mjs`(= `tests/bundles/probe-v227.mjs`, sha256 `bc02e862…21516`)로 보존 fixture `20260513000874.zip`을 파싱한 실측(`internalDecisionsOf(parsed.structured).recipientAllocation`):

| 키 | 실측값 |
|---|---|
| `status` | `conflict` |
| `reconciliation` | `mismatch` |
| `conflictKind` | `aggregate-sum` |
| **`totalAmount`** | **`198200000000`** (198,200,000,000원 = 1,982억원) |
| `fundingReference` | `20443500000` (20,443,500,000원 = 204.435억원) |
| `keptIndexes` | `[0,1,2,3,4,5,6]` |
| `rowDecisions[0..6].amountStatus` | 전부 `CONFIRMED` / `amountOrigin: EXPLICIT` |

→ **내부 `totalAmount`에 10배 오류 없음.** `198.2억(19,820,000,000원)`을 내는 경로는 없고, 정확히 `198,200,000,000원`을 낸다.

### 3.2 코드 경로 확인 (v227 격리 트리 = v226 격리 트리 + 동결 패치, 변경 11파일 해시 `changed-files.txt` 11/11 일치)

| 단계 | 파일·위치 | 내용 | 10배 오류 |
|---|---|---|---|
| 행 금액 생성 | `parse/amount-evidence.ts` L51, `parseAmountCell` | `HUNDRED_MILLION_KRW = 100_000_000n`. `370.0억원 → 37,000,000,000` (bigint 정확 환산) | 없음 |
| 합계 | `parse/target-allocation.ts` `resolveTargetAllocation` (③ 대사 절) | `totalAmount = reconciledRows.reduce((total, row) => total + (row.amount ?? 0), 0)` — **원화 숫자 합** | 없음 |
| 비율·대사 | 같은 함수 | `reconciliation = Math.abs(totalAmount - funding) / funding <= PRICE_AMOUNT_TOL ? "match" : "mismatch"`. `PRICE_AMOUNT_TOL = 0.01`(`parse/threshold-contracts.ts` L36). 실측 `|198.2B − 20.4435B| / 20.4435B = 8.695 > 0.01` → `mismatch` | 없음(진단용 상대오차, 표시용 % 아님) |
| 표시(금액) | `lib/disclosure-domain/src/format.ts` L20–39 `formatBillionWon` | `value / 100_000_000` → `198,200,000,000 → "1,982.0억"`, `20,443,500,000 → "204.4억"`(1자리 반올림) | 없음 |
| 요약 표시 실측 | `tests/downstream-trace-result.json` `derivedSummary.text` | "확인된 조달 규모는 204.4억 원입니다." (20,443,500,000 기준) | 없음 |
| 하류 소비 | `recipientAllocation.totalAmount`·`reconciliation`를 저장·렌더에서 읽는 코드 | **0건**(내부 판정 전용; 공개 `structured`에 미노출) | 해당 없음 |
| 주식수×발행가 충돌 | `parse/structured-readers.ts` `rowEvidence` (파이프라인 호출 `structured-fields/recipients.ts` L34–45) | 파이프라인은 `issuePrice = firstIssuePrice ?? rightsIssuePrice`(이 문서는 null)로 호출 → 7행 모두 `amountConflict:false`, `amountStatus:"amount-ok"` | 없음 |

> 참고(코드 오해 소지 1건, 무관함 확인): `dart-bot/format.ts` L281–291 `parseKoreanMarketValue`는 **숫자 입력**이 1e9 미만이면 `× 100_000_000`으로 억 단위로 간주한다(`198.2 → 19,820,000,000`). 이 함수의 호출처는 `dart-client.ts` L3533 `marketCap`(시가총액) 한 곳뿐이고 대상자 금액·합계 경로와 무관하다. 7행 합계 경로는 이 함수를 쓰지 않는다.

### 3.3 표시 경로에서 관측되는 다른 현상(10배 오류 아님 — 별건)

`renderers/index.ts` L209–216은 대상자별로 `calculateRatio(recipient.investmentAmount, totalFundingAmount)`를 계산해 `(전체 조달규모의 N%)`로 표시하고, 그 앞의 `aggregateRecipients`(L499–546)는 같은 이름 행의 금액을 합산한다. 두 값 모두 원화 단위라 10배 오류는 없다. 다만 현재 추출 7행을 그대로 쓰면:

| 대상자(이름 집계) | 합산 금액 | `calculateRatio`(÷ 20,443,500,000) |
|---|---:|---:|
| FANATIC STRATEGIC HOLDINGS PTE. LTD. | 109,000,000,000 (37+37+35B) | 533.2% |
| 씨사이드투자조합 | 59,200,000,000 (29.6+29.6B) | 289.6% |
| 제이케이(JK)신기술투자조합제12호 | 30,000,000,000 (15+15B) | 146.7% |
| 개별 행(370억·350억·296억·150억) | 37.0/35.0/29.6/15.0B | 181.0 / 171.2 / 144.8 / 73.4% |

- 이는 단위 오류가 아니라 **금액 귀속·이력 혼합 결함**(EXT-V227-02~04)이 표시 경로에 드러난 것이다.
- 위 수치는 `renderers/index.ts`·`renderers/shared.ts` 코드 산술이며, v2.2.7-G 하류 추적은 `buildSummaryForDisclosure`(정형 요약)와 버튼만 실행했고 전체 발송문 렌더는 실행하지 않았다(실측 아님, 정적 산출).

---

## 4. v8.21 요청 4분리 판정

| # | 질문 | 판정 | 근거 |
|---|---|---|---|
| 1 | 보고서 작성 과정의 단위 변환 오류인가 | **예** — `00-V227-IMPLEMENTATION-REPORT.md` L157 §7-2 "7행 합 198.2억" 한 곳. 올바른 값 1,982억원 | §1·§2 |
| 2 | 내부 `totalAmount`도 잘못됐는가 | **아니오** — 실측 `198200000000` | §3.1, probe 실행 |
| 3 | 대사 결과의 비율 계산이 올바른가 | **계산은 올바르다** — 상대오차 8.695 > 0.01 → `mismatch`. 단 이 대사는 **다른 사건 간 비교**여서 업무 의미상 `NOT_COMPARABLE`에 해당(02 문서) | §3.2, `02-...json` `historicalVsCurrentEventVerdict` |
| 4 | 동일한 잘못된 단위 변환이 다른 보고서·요약기에 존재하는가 | **없다** — `d03-v227-impl-20261227/` 35파일 전체에서 `198.2`/`1,982`/`97%`/`6.2억` 히트는 보고서 L157 1건뿐. `d03-v227-t3-kit-20261227/`·`d03-v227-bluemtec-investigation-20261227/` 0건. 제품 포맷터(`formatBillionWon`)·금액 증거(`HUNDRED_MILLION_KRW`)는 1e8 일관 | `grep` 전수, §3.2 |

---

## 5. 재현 명령·증거 지문

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
# 1) 보존 fixture 해시·해제(원본 무변경)
sha256sum /workspace/dart/tests/fixtures/parse/docs/20260513000874.zip
#   58a26faefc9ecb0f3366639bd8f2c362eebdc2d1dfec852f8ce23c2d9ddc8a90
#   20260513000874.xml sha256 7b3d1aca0e325eeea8fe40c035b044e2d53edc0ae83f862f74938aab471f5b61 (3,032,161 B)
# 2) 동결 내부 번들 실측(받은 그대로, 임시 폴더에서만 실행)
node /workspace/.tmp/d03_v821_abf/probe_hc.mjs \
  /workspace/downloads/d03-v227-impl-20261227/tests/bundles/probe-v227.mjs \
  /workspace/dart/tests/fixtures/parse/docs/20260513000874.zip 20260513000874 /tmp/probe_hc_out.json
#  → internalDecisions.recipientAllocation.totalAmount = 198200000000,
#    fundingReference = 20443500000, reconciliation = "mismatch"
# 3) 골든 diff·보고서·패키지 전수 grep
grep -rn '198\.2\|97%\|6\.2억\|1,982' /workspace/downloads/d03-v227-impl-20261227
```

- 근거 지문: 보고서 `e9cb0888…79107` · 골든 diff `ef356869…a78813` · 하류 추적 결과 `c96bd6bf…e8cbd` · `dist-v227.mjs` `aadce063…1d3608` · 내부 `bc02e862…921516` · `dist-v226.mjs` `249bc732…7bfcb7`(전 단계 값, 보고서 대조용).
- `/workspace/.tmp/d03_v821_abf/`는 조사 종료 시 삭제한다(산출물은 본 폴더에만).
