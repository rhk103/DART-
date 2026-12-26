# 04 — EXT-V225-08A·09A (변이 시험) · 평가기 메타시험 10개 추가 검증

- 기준: `results/v225-mutation-run.json`(sha `7f0439c3…`), `tests/v225-mutation/{fixtures,mutations-v225,run-mutations}.mjs`, `tests/v225-enhanced-eval/{evaluate-v225,run-v225,selftest-evaluator}.mjs`, 동결 dist-v225 `fdcbc73c…`.
- 원자료: `probe-results.json` › `probes.ext09a_mutation`, `probes.eval_meta`, `eval_runs`.

## 1. EXT-V225-09A — 변이 19종의 목표 필드·관측값 전수 보존 및 목표 단언별 PASS/FAIL

### 1.1 기존 원시 JSON의 요약 필드 누락 (확인)
- `run-mutations.mjs`의 `summarize(s)`는 `fundingAmount, currency, exchangeRate, conversionPrice, newShares, issuePrice, issueRound, exactIssuanceName, recipientDetails[{name, investmentAmount, investmentRatio}]` 9개 키만 기록한다.
- **기록되지 않는 관측 필드**: `recipientDetails[].shares`, `foreignAmount`, `recipientTableRejected`, `subscribers` 등. 따라서 기존 `v225-mutation-run.json`만으로는 M6·M7·M11·M18의 대상자 `shares` 변화와 M10 `foreignAmount` 변화를 확인할 수 없다.
- 본 검증은 동결 dist로 19개 픽스처의 **baseline 전체 관측값**을 다시 얻어(아래 표의 `기록 누락 필드(기준선 실측)`), 기록 요약과의 일치(불일치 0)를 확인했다. 변이본은 기록된 요약값 + 누락 필드는 `UNRECORDED`로 표기한다.

### 1.2 변이 19종 — 목표 관측 변화·기록 누락 필드
| 변이 | 픽스처 | baseline→mutated 기록 필드 변화(요약) | 기록 누락 필드(기준선 실측) | 변이본 값(누락 필드) |
|---|---|---|---|---|
| M1 | M1 | fundingAmount 3019800000000→2000000000 | foreignAmount=2000000000 | foreignAmount=UNRECORDED |
| M2 | M2 | fundingAmount None→260000000000 | (없음) | — |
| M3 | M3 | fundingAmount 1500000000→2264850000000; currency KRW→USD; exchangeRate None→1509.9 | (없음) | — |
| M4 | M4 | newShares None→2000000 | (없음) | — |
| M5 | M5 | conversionPrice None→5000; newShares None→4000000 | (없음) | — |
| M6 | M6 | recipientDetails [{'name': '가상투자조합', 'investmentAmount': 2000000000, 'investmentRatio': None}]→[{'name': '가상투자조합', 'investmentAmount': None, 'investmentRatio': None}] | recipientDetails[].shares=[1000000] | recipientDetails[].shares=UNRECORDED |
| M7 | M7 | fundingAmount 4000000000→8000000000 | recipientDetails[].shares=[2000000, 2000000] | recipientDetails[].shares=UNRECORDED |
| M8 | M8 | newShares None→2000000 | (없음) | — |
| M9 | M9 | conversionPrice None→10000; newShares None→1000000; issuePrice None→10000 | (없음) | — |
| M9C | M9C | conversionPrice None→10000; newShares None→1000000; issuePrice None→10000 | (없음) | — |
| M10 | M10 | currency KRW→USD | (없음) | — |
| M11 | M11 | recipientDetails [{'name': '가상투자조합', 'investmentAmount': 1000000000, 'investmentRatio': None}]→[{'name': '가상투자조합', 'investmentAmount': None, 'investmentRatio': None}] | recipientDetails[].shares=[1000000] | recipientDetails[].shares=UNRECORDED |
| M12 | M12 | fundingAmount 2000000000→1500000000 | (없음) | — |
| M13 | M13 | fundingAmount 1500000000→2000000000 | (없음) | — |
| M14 | M14 | fundingAmount 1500000000→2000000000 | (없음) | — |
| M15 | M15 | newShares None→1000000; issuePrice None→100000 | (없음) | — |
| M16 | M16 | conversionPrice None→5000; newShares None→4000000 | (없음) | — |
| M17 | M17 | recipientDetails [{'name': '가상투자조합', 'investmentAmount': None, 'investmentRatio': None}]→[{'name': '가상투자조합', 'investmentAmount': 1000000000, 'investmentRatio': 100}] | (없음) | — |
| M18 | M18 | fundingAmount 2000000000→1000000000 | recipientDetails[].shares=[1000000] | recipientDetails[].shares=UNRECORDED |

### 1.3 목표 단언별 PASS/FAIL (복합 assert를 단언으로 분해해 개별 평가)
| 변이 | 단언 ID | 구분 | 기준선 | 변이본 |
|---|---|---|---|---|
| M1 | M1.A1 fundingAmount===3,019,800,000,000 | 목표 | True | False |
| M1 | M1.A2 currency==="USD" | 부가 | True | True |
| M1 | M1.A3 exchangeRate===1509.9 | 부가 | True | True |
| M2 | M2.A1 fundingAmount===null | 목표 | True | False |
| M3 | M3.A1 fundingAmount===1,500,000,000 | 목표 | True | False |
| M3 | M3.A2 currency==="KRW" | 목표 | True | False |
| M3 | M3.A3 exchangeRate===null | 목표 | True | False |
| M4 | M4.A1 conversionPrice===null | 목표 | True | True |
| M4 | M4.A2 newShares===null | 목표 | True | False |
| M5 | M5.A1 !(conversionPrice===5,000 && newShares===4,000,000) | 목표 | True | False |
| M5 | M5.A2 newShares===null | 목표 | True | False |
| M6 | M6.A1 recipientDetails[0].investmentAmount===2,000,000,000 | 목표 | True | False |
| M7 | M7.A1 fundingAmount===4,000,000,000 | 목표 | True | False |
| M8 | M8.A1 conversionPrice===null | 목표 | True | True |
| M8 | M8.A2 newShares===null | 목표 | True | False |
| M9 | M9.A1 conversionPrice===null | 목표 | True | False |
| M9 | M9.A2 newShares===null | 목표 | True | False |
| M9 | M9.A3 issueRound==="317회" | 부가 | True | True |
| M9 | M9.A4 exactIssuanceName==="제317회 사채" | 부가 | True | True |
| M9C | M9C.A1 conversionPrice===null | 목표 | True | False |
| M9C | M9C.A2 newShares===null | 목표 | True | False |
| M9C | M9C.A3 issueRound==="317회" | 부가 | True | True |
| M10 | M10.A1 fundingAmount===20,000,000,000 | 부가 | True | True |
| M10 | M10.A2 currency==="KRW" | 목표 | True | False |
| M10 | M10.A3 exchangeRate===null | 목표 | True | True |
| M10 | M10.A4 foreignAmount===null | 목표 | True | UNRECORDED |
| M11 | M11.A1 recipientDetails[0].shares===1,000,000 | 목표 | True | UNRECORDED |
| M11 | M11.A2 recipientDetails[0].investmentAmount===1,000,000,000 | 목표 | True | False |
| M12 | M12.A1 fundingAmount===2,000,000,000 | 목표 | True | False |
| M12 | M12.A2 currency==="KRW" | 부가 | True | True |
| M13 | M13.A1 fundingAmount===1,500,000,000 | 목표 | True | False |
| M14 | M14.A1 fundingAmount===1,500,000,000 | 목표 | True | False |
| M15 | M15.A1 issuePrice===null | 목표 | True | False |
| M15 | M15.A2 newShares===null | 목표 | True | False |
| M16 | M16.A1 newShares===null | 목표 | True | False |
| M16 | M16.A2 !(conversionPrice===5,000 && newShares===4,000,000) | 목표 | True | False |
| M17 | M17.A1 recipientDetails[0].investmentAmount===null | 목표 | True | False |
| M17 | M17.A2 recipientDetails[0].investmentRatio===null | 목표 | True | False |
| M17 | M17.A3 recipientDetails[0].name==="가상투자조합" | 부가 | True | True |
| M18 | M18.A1 fundingAmount===2,000,000,000 | 목표 | True | False |

### 1.4 09A 집계·판정
- **19/19 변이**: 기준선 복합 assert PASS·변이본 FAIL·원복 성공·복구 지문 일치(기록 그대로). 분해한 **모든 목표 단언이 기준선 PASS → 변이본 FAIL**(단 M10 `foreignAmount===null`과 M11 `recipientDetails[0].shares===1,000,000` 두 단언은 변이본 값이 요약 누락으로 `UNRECORDED`).
- 19종 모두 *변이본에서 실제로 FAIL로 확인된 목표 단언*이 최소 1개 이상 존재한다(예: M10은 `currency==="KRW"`가 FAIL, M11은 `investmentAmount===1,000,000,000`이 FAIL).
- **단, 자동 검출 게이트는 여전히 복합 boolean 하나**다: `detected = (fixture.assert(s) === false)`. 단언 ID·목표/부가 구분은 기록 구조에 없다 → Codex B07(“목표 assertion 미분리”)은 **구조적으로 미해결**이며, 본 표는 사후 분해(수동)다.
- 추가 표기: M9·M9C는 동일 논리 변이의 별도 입력(입력 차이: 본문 `제316-1회` vs `(제316-1회차)`), M5·M16은 **동일 픽스처·동일 단언**으로 서로 다른 변이 지점(TermLink `!linked` 무력화 vs `linked=true`) — 변이 지점 2개·픽스처 1개.

## 2. EXT-V225-08A — 변이 19종 픽스처 설명 vs 실제 입력·변이 연산 불일치 전수 확인 (별도 정정 추적표)

- 원본(`fixtures.mjs`·`mutations-v225.mjs`·`04-MUTATION-AND-TRACEABILITY.md`)은 **수정하지 않았다**. 아래는 정정 필요 사항의 추적표다.
- 대조 기준: `fixtures.mjs` 각 변이 앞 주석(“설명”) ↔ 실제 `FIXTURES` 입력·`assert` ↔ `mutations-v225.mjs`의 `find/replace` 연산·`note` ↔ `04` 표의 “변이 지점 설명”.

| 변이 | fixtures.mjs 주석 설명(요지) | 실제 입력·변이 연산 | 일치 | 정정 추적 메모 |
|---|---|---|---|---|
| **M1** | “정정 후 금액과 같은 금액이 앞선 DR(USD) 절에도 존재: 정정 셀 원천으로만 결합(KRW 2T)해야 한다” | 입력에 DR 절·같은 금액의 타 절이 없다. 정정표 1.5B→2B, 사채 권면 1.5B, 통화단위 USD·기준환율 1,509.90, 운영자금 2B. assert: fundingAmount===3,019,800,000,000 && currency==="USD" && exchangeRate===1509.9. 변이: rebinding.fundingValue → correctedIssueAmount(2B) | **불일치(중대)** | 주석이 (a) 없는 선행 DR 절, (b) “KRW 2T”(실제 기대 USD 3조 198억) 둘 다 실제와 다르다. 실제 의미: “정정 셀 원천의 통화 결합(USD 절) 환산값을 유지해야 한다”로 정정. 04 표의 설명(정정 셀 원천 통화 결합)은 정확 |
| **M2** | “타 사건 절(교환대상 사채) 후보만 존재: 호스트 귀속 후보 없음 → 미확정” | CB_HEAD + “2. 증권예탁증권(DR) 발행 결정” + 통화 USD + 기준환율 + 표 [교환대상 사채의 권면총액 (원) 260B]. assert funding null. 변이: hostOnly 없으면 headed 채택 | **일치** | — |
| **M3** | “정정 전후 금액은 같지만 통화 근거가 바뀐 서식: 같은 금액이어도 정정 셀 원천으로 다시 결합” | 정정 1.5B→1.5B, 본문 1.5B, 통화단위 USD·환율. assert 1.5B·KRW·exchangeRate null. 변이: sameAsCurrent 재결합 생략 | **일치** | — |
| **M4** | “회차 없는 두 적격 행 경합: 첫 행 자동 채택 금지(순서 무관 경합)” | 표2(전환가액/전환가능주식수) 두 행 5,000·2,000,000 / 10,000·1,000,000. assert conv null·shares null. 변이: lastConsistentBondRowTerms 첫 행 채택 | **일치(단 “순서 무관” 입력은 1개 순서만 존재)** | 순서 반전 입력 추가 여부는 선택(현재 픽스처엔 없음) |
| **M5** | “서로 다른 가격·수량 교차 조합 금지(B06)” | 문장 “제1회 전환가액 5,000원, 제2회 전환가능주식수 4,000,000주”. assert !(conv 5000 && shares 4M) && shares null. 변이: TermLink `if (!linked) continue;` 무력화 | **일치** | M16과 픽스처 바이트 동일(같은 입력·같은 단언). 변이 지점만 다름 |
| **M6** | “발행가 칸 총액 오기 보정에서도 원문에 명시된 대상자 금액은 파생 재계산으로 덮어쓰지 않는다” | RIGHTS_HEAD(1,000,000주·1,000원·총액 1B) + 대상자 [가상투자조합 1,000,000주 2,000,000,000원]. 발행가 오기 아님(정상). 변이: 1.01배 상한 블록의 `if (!derivedAmountIndexes.has(i)) continue;` 제거 → 명시 2B가 null | **부분 불일치(경미)** | 실제 대상은 “명시 대상자 금액(2B) > 총액×1.01 → 파생 금액 전용 상한 블록”이다. “발행가 칸 총액 오기 보정” 문맥은 픽스처에 없다 — 문안 정정 권고. 04 표 설명은 근사 |
| **M7** | “복제된 대상자 표 두 벌의 합으로 정정 후 금액(8B)을 보강하지 않는다” | RIGHTS_HEAD(2,000,000주·2,000원·4B) + 동일 대상자표 2벌(각 4B) + 정정표 발행금액 4B→8B. assert funding 4B. 변이: duplicatedRecipientTableBlock 시 합산 부활 | **일치** | 기준선 recipientDetails 2행 중복(EXT-11)은 이 픽스처에서도 그대로 관측 |
| **M8** | “비전환 회사채 신고서의 과거 전환사채 표 — 전환 조건 재생성 금지(비적용)” | DEBT_TITLE·비전환 공모사채 10B + “[전환사채 발행 내역]” 표(제1회 5,000·2,000,000). assert conv·shares null. 변이: 비전환 정리 구문 제거 | **일치** | — |
| **M9** | “IND224-19: 상위 317·단일 상세 후보 316-1 자동 채택 금지” | SEQ_NO 317, 본문 “과거 제316-1회…”, 표 317-1(10,000·1,000,000)·317-2(5,000·2,000,000). 변이: consistentKeys 대신 keys[0](=316-1) 채택 → detailedRoundKey 316-1의 상세 “1”이 317-1 행과 맞아 10,000·1,000,000·issue 10,000 관측 | **일치(문구 근사)** | “단일 상세 후보 316-1”은 본문 후보 기준. 표 행 2개가 함께 존재한다는 점은 주석에 없음 |
| **M9C** | “M9와 다른 입력 원본(괄호 회차 표기 (제316-1회차)) — 재구성(원본 미보존)” | 본문 “(제316-1회차) 전환사채”, 나머지 M9 동형. 변이: keys[0] 채택 | **일치(재구성 사실 명시)** | INSUFFICIENT_EVIDENCE: 원본 입력 동일성 미입증 — 재구성임을 유지 |
| **M10** | “표지 금액 교체 시 FX 속성 잔류 금지” | 표지 보통주 2,000,000주·모집총액 20B, 사채 권면 “2,264,850,000,000 (원화 환산)”, 외화 1.5B, 전환가 10,000, 통화 USD·환율. assert funding 20B·KRW·exchangeRate null·foreignAmount null. 변이: 교체 후 currency를 USD로 | **일치** | foreignAmount 기준선·변이본 모두 요약 JSON에 미기록(기준선 null 실측) |
| **M11** | “대소문자 <tr> 정정표에서 원천 위치를 못 찾을 때 offset 0(문서 처음)으로 되돌리는 회귀(M02)” | 정정표·<tr> 없음. RIGHTS_HEAD(2,000,000주·1,000원·2B) + 대상자표 [가상투자조합, “1,000,000주 (1)”, “1,000,000,000원 (1)”]. assert shares 1,000,000·investmentAmount 1,000,000,000. 변이: numericCellValue 괄호 각주 제거 생략(`const stripped = raw;`) → investmentAmount null | **불일치(중대)** | 04 부록 A가 “M11=Q2 숫자 괄호 각주”로 별칭 변경을 적었으나 fixtures.mjs 주석은 구 설계(REV224-M02) 잔재. 변이 note·04 표는 Q2로 정확. 주석 정정 필요. shares 변화는 요약 JSON 미기록(기준선 1,000,000) |
| **M12** | “REV224-M01: `권면총액` 접두 라벨 회귀(권면총액 : 2,000,000,000원 → 1.5B 유지)” | 정정표 [항목=권면총액, 1.5B→2B], 본문 권면총액 1.5B, 운영자금 2B. “권면총액 : 2,000,000,000원” 문장 없음. assert funding 2B(정상)·KRW. 변이: 역할 판정을 정규화 라벨 `n === "사채의권면총액"`만 인정하도록 좁힘 → 정정 항목(“권면총액”) 탈락 → 1.5B | **부분 불일치(경미)** | 주석의 입력 서술(“권면총액 : 2,000,000,000원”)이 픽스처 형식(정정표 행)과 다르다. 실제 변이는 “사채의 없는 라벨(`권면총액`) 허용” 제거다 — 문안 정정 권고 |
| **M13** | “EXT-V224-06: 같은 금액 정정 원천이 호스트 절·DR(USD) 절에 갈리면 경합(첫 후보 자동 선택 금지)” | 정정표 두 행: 권면총액 1.5B→2B, 권면총액 1.5B→3B + 문장 “참고: 정정 후 금액 3,000,000,000원 가능성 문구.” 호스트/DR(USD) 절 없음·같은 금액 아님. assert funding 1.5B. 변이: distinctValues.length>1 경합 분기 무력화 → 첫 값 2B | **불일치(중대)** | 실제 대상은 “같은 항목 정정 후보 값 상충(2B/3B) → 경합 → 정정 미채택”이다. EXT-V224-06의 통화 결합 수렴은 M3·AC Q1 시험이 담당. 변이 note·04 표 설명은 정확 — 주석만 정정 필요 |
| **M14** | “EXT-V224-07: 정제에서 업무 부적격(not_in_source)으로 제외된 정정 항목은 조달금액 근거로 재소비하지 않는다” | 정정표 [교환대상 사채의 권면총액, 1.5B→2B], 본문 권면총액 1.5B, 운영자금 2B. assert 1.5B. 변이: funding.ts issuePrincipalRole 정규식 확대(`/권면.*총액/`) → 교환대상 라벨을 발행 권면으로 인정 → 2B | **불일치(중대)** | 변이·차단 경로는 guards의 sanitize `not_in_source`가 아니라 **funding.ts 역할 라벨 판정**이다(변이 note “Q1(P01) 다른 사건 라벨 재소비”가 정확). 주석 정정 필요 |
| **M15** | “EXT-V224-09: 표지 금액 교체 시 종속 FX 재판정(동일 외화 근거 아님 → KRW·null)” | DEBT_TITLE + 사채 권면총액 100B + 표지 “기명식 보통주식 1,000,000주” + “8. 할인율 : 기준주가로 하여 할인율 5%를 적용합니다.” assert issuePrice null·newShares null. 변이: coverUnitSupported에 `documentText.replace(/[^0-9]/g,"").includes(String(unit))` 추가 → 100,000(100B의 부분 문자열)이 표지 단가로 채택 → 100,000원·1,000,000주. 통화/USD·FX 요소 없음 | **불일치(중대)** | 04 부록 A가 “M15=표지 단가 부분 문자열(REV224-M03)”로 별칭 변경을 적었지만 fixtures.mjs 주석은 구 EXT-V224-09 잔재. 변이 note·04 표 설명은 정확 |
| **M16** | “EXT-V224-08: 같은 줄이라는 물리적 배치만으로 다른 회차의 가격·수량을 연결하지 않는다” | M5와 동일 픽스처(“제1회 전환가액 5,000원, 제2회 전환가능주식수 4,000,000주”). assert shares null && !(conv 5000 && shares 4M). 변이: `linked = sameRound && sameKind && sameStage` → `linked = true` | **일치** | M5·M16 픽스처 동일(같은 입력 1개에 변이 2개) — 논리 변이 수 표기 시 “M5=M16 동일 입력” 주의 |
| **M17** | “REV224-M05/P06: 라벨-값 단독 대상자에게 전체 배정 입증 없이 금액·비율 부여 금지” | RIGHTS_HEAD(1,000,000주·1,000원·1B) + [제3자배정 대상자, 가상투자조합]. assert amount null·ratio null·name 보존. 변이: provenFullAllocation=true | **일치** | — |
| **M18** | “REV224-m01: 복제표 판정은 무관한 표가 아니라 대상자 계보 표 단위다” | RIGHTS_HEAD(2,000,000주·1,000원·1B) + 대상자표(1,000,000주·2B) + “회사의 개요” 표 2벌 복제 + 정정표 발행금액 1B→2B. assert funding 2B. 변이: 복제표 판정에 무관 표 포함 | **일치** | recipientDetails[].shares 변화는 요약 미기록 |

### 2.1 08A 집계
- 총 19종: **불일치(중대) 5 — M1·M11·M13·M14·M15** / 부분 불일치(경미) 2 — M6·M12 / 일치(또는 근사) 12 — M2·M3·M4·M5·M7·M8·M9·M9C·M10·M16·M17·M18.
- 04 표(`04-MUTATION-AND-TRACEABILITY.md` §1)의 “변이 지점 설명”과 `mutations-v225.mjs`의 `note`는 19종 모두 실제 연산과 일치한다(부록 A의 별칭 변경 메모도 정확). **불일치는 `fixtures.mjs` 각 변이 헤더 주석에만 있다** — M11·M15·M14·M13·M1은 구 설계 시절의 주석이 갱신되지 않은 잔재다.
- 정정 방향(승인 후): `fixtures.mjs` 주석 7곳을 실제 입력·연산에 맞춰 갱신(원본 보존 원칙상 이 작업에서는 미수정). 코드·변이 연산·기대값 변경은 불필요.

## 3. 평가기 메타시험 10개 추가 검증 — 누락 vs null 구분 · 종료 코드 전달

### 3.1 기존 `results/v225-selftest-evaluator.json` 활용
- total=10 pass=10 fail=0 (META-01~10 전부 PASS). 재실행(동결 소스 그대로): total=10 pass=10 fail=0 exit 0.
- META-10 `null-vs-missing-distinguished`는 **평가기 입력(observation 객체)** 수준에서 key 존재 여부를 보는 시험이다(아래 3.2 E1/E2).

### 3.2 누락(undefined/키 미존재) vs 명시적 null 구분 보존 — 평가기 vs 실제 관측기
| 케이스 | observation | check | 평가기 판정 | 의미 |
|---|---|---|---|---|
| E1-observation-key-missing | `{ funding: 1000 } (conv 키 없음)` | field:conv, expected:null, actual:null | **invalid** ['conv:field_missing_in_observation'] | |
| E2-observation-explicit-null | `{ conv: null, funding: 1000 }` | field:conv, expected:null, actual:null | **pass** [] | |
| E3-check-actual-undefined-vs-null | `{ conv: null }` | field:conv, expected:null, actual:undefined | **invalid** ['conv:undefined_value'] | |
| E4-check-expected-undefined-actual-null | `{ conv: null }` | field:conv, expected:undefined, actual:null | **invalid** ['conv:undefined_value'] | |
| E5-observation-key-missing-but-check-actual-undefined | `{ funding: 1000 }` | field:conv, expected:null, actual:undefined | **invalid** ['conv:undefined_value', 'conv:field_missing_in_observation'] | |
| E6-null-expectation-pass | `{ shares: null }` | field:shares, expected:null, actual:null | **pass** [] | |
| E7-fail | `{ funding: 1000 }` | field:funding, expected:2000, actual:1000 | **fail** [] | |
| E8-invalid-unknown-field | `{ nope: 1 }` | field:nope | **invalid** ['x:unknown_field'] | |
| E9-zero-checks | `{ funding: 1000 }` | checks: [] | **invalid** ['zero_checks'] | |

**실제 관측기(`run-v225.mjs` `observe()`) 경계 프로브** — 가짜 dist 3종을 `/workspace/.tmp/d03_v813_probe/`에 만들어 실행:
| 가짜 dist | structured | run-v225 결과 | 첫 observation |
|---|---|---|---|
| `fake-missing.mjs` | `{}` (모든 키 미존재) | total=38 pass=8 fail=30 invalid=0 gateExitCode=1 | `{"conv": null, "shares": null, "issue": null, "funding": null, "currency": null, "exchangeRate": null, "foreignAmount": null, "round": null, "name": null, "recipientNames": [], "recipientAmounts": [], "recipientShares": [], "recipientRatios": [], "subscribers": [], "alignIdempotent": null}` |
| `fake-null.mjs` | 모든 키 명시적 null/[] | total=38 pass=8 fail=30 invalid=0 gateExitCode=1 | `{"conv": null, "shares": null, "issue": null, "funding": null, "currency": null, "exchangeRate": null, "foreignAmount": null, "round": null, "name": null, "recipientNames": [], "recipientAmounts": [], "recipientShares": [], "recipientRatios": [], "subscribers": [], "alignIdempotent": null}` |
| `fake-throw.mjs` | parseReportDocumentHtml throws | total=38 pass=0 fail=0 invalid=38 gateExitCode=1 | (관측 실패 `observe_error`) |

- **결과 1 (평가기 수준: 보존됨)**: observation에 키가 없으면 `field_missing_in_observation` INVALID(E1), 명시적 null은 정상 PASS(E2), check.expected/actual undefined는 `undefined_value` INVALID(E3·E4).
- **결과 2 (관측기 수준: 소실)**: `run-v225.mjs`의 `observe()`는 모든 필드를 `s.X ?? null`로 접고 15개 등록 키를 **항상** 생성한다. `fake-missing`과 `fake-null`의 38케이스 observation이 **전 케이스 바이트 동일**(probe `identical observations all cases: true`). 즉 “structured에 키가 없는 것”과 “명시적 null”은 관측 JSON에서 구분되지 않는다.
- **결과 3 (실무 영향)**: `fake-missing`(빈 structured)이 8건 PASS — null 기대 단언(예: V225-AC03 `shares-null`)은 필드 자체가 없는 구현에서도 통과한다. 평가기는 관측에 키가 있다고 보기 때문. → `run-v225.mjs` observation에 **키 존재 플래그(hasOwn)** 또는 undefined 보존이 필요. 현재는 “누락 vs null 구분 보존”이 **평가기 이론상만 있고 실제 관측 경로에서는 깨져 있다**.

### 3.3 실패·무효(INVALID)의 최종 종료 코드(non-zero) 전달
| 실행 | 결과 요약 | 프로세스 종료 코드 |
|---|---|---:|
| `run-v225.mjs dist-v225 --internal=dist-internal` (합격) | total 38 pass 38 fail 0 invalid 0 gateExitCode 0 | **0** |
| `run-v225.mjs dist-v225` (--internal 없음 → P08 align-idempotent `unavailable` FAIL 1) | pass 37 fail 1 invalid 0 gateExitCode 1 | **1** |
| `run-v225.mjs dist-v224` 기준선 대조 | pass 25 fail 13 invalid 0 gateExitCode 1 | **1** |
| `run-v225.mjs fake-missing` | pass 8 fail 30 invalid 0 gateExitCode 1 | **1** |
| `run-v225.mjs fake-throw` (관측 예외 → 38건 INVALID) | pass 0 fail 0 invalid 38 gateExitCode 1 | **1** |
| `run-v225.mjs fake-throw --no-gate` | invalid 38, gateExitCode 1(JSON 기록) | **0** (의도적: 증거 수집 모드) |
| `selftest-evaluator.mjs` 정상 | 10/10 PASS | **0** |
| `selftest-evaluator.mjs` 사본(1건 wantStatus 고의 불일치) | FAIL 1건 검출 | **1** |

- `run-v225.mjs` 종료 코드: `fail>0 || invalid>0 || cases.length===0 ? 1 : 0` — FAIL·INVALID·0케이스 모두 non-zero로 전달된다. 인자 누락은 exit 2.
- `--no-gate`는 항상 exit 0(증거 수집 모드)이며 JSON에 `gateExitCode:1`을 기록한다 — CI/자동 게이트에서 `--no-gate`를 쓰면 종료 코드가 성공으로 전달된다는 점에 주의.
- `selftest-evaluator.mjs`는 10건 중 하나라도 실패하면 `process.exit(1)` — 수정 사본 프로브로 확인.
- `evaluate-v225.mjs`의 `evaluateChecks`: checks 비배열 → invalid(`checks_not_array`), 0건 → invalid(`zero_checks`), invalidReason 1개라도 있으면 invalid, 아니면 fail/pass. **unknown_field·empty_*·undefined_value 모두 invalid(무검사 통과 차단) 확인.**

### 3.4 메타 10개 추가 검증 결론
| 검증 항목 | 결과 |
|---|---|
| 평가기 자체(10 메타) | PASS 10/10 (재실행 exit 0) |
| 누락 vs 명시적 null — 평가기 입력 수준 | **보존** (E1 invalid vs E2 pass) |
| 누락 vs 명시적 null — 실제 관측기(`observe()`) 경계 | **보존 안 됨** (`?? null` 정규화로 identical; 빈 structured가 null 기대 8건 PASS) |
| 실패(FAIL) 종료 코드 전달 | non-zero 확인(exit 1) — 단 `--no-gate` 예외 |
| 무효(INVALID) 종료 코드 전달 | non-zero 확인(exit 1, invalid 38) |
| 0케이스/케이스 정의 오류 | gateExitCode 1(코드상), 인자 누락 2 |
| 메타테스트 실패 전파 | exit 1 확인 |
