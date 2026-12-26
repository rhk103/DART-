# 시험 매트릭스 및 회귀 대조 (V225-G01 4-조합 · 기준선 대조)

- 최종 dist: `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f`
- 4-조합: ① v2.2.4 dist로 기존 시험(v2.2.4 결과 기준선) ② v2.2.5 dist로 기존 시험 ③ v2.2.4 dist로 v2.2.5 강화 시험 ④ v2.2.5 dist로 v2.2.5 강화 시험+변이

## 1. 평가 시험 4-조합

| 시험 | 행수 | v2.2.4 dist(기준선) | v2.2.5 dist | 파일 |
|---|---:|---|---|---|
| E224 통합 | 40 | 39P / 1F (E224-P02 기대 충돌) | 39P / 1F (동일) | `results/e224-on-v225.json` |
| v8.9 adv (indrev-v224-adv) | 35 | 28P / 7F (IND224-04·05·14·28·29·31·33) | **35P / 0F** | `results/adv35-on-v225.json` |
| v2.2.3 강화 평가 | 176 | 167P / 3F / 5obs / 1 defer | 167P / 3F / 5obs / 1 defer (동일 실패: V223-34, V223-46, V223-47) | `results/v223eval-on-v225.json` |
| v2.2.3 독립 검수 | 40 | 39P / 1F (IND223-25) | 39P / 1F (동일) | `results/adv40-on-v225.json` |
| 제품 회귀 (v221+v222+v223) | 115 | 112P / 3F (#102,#114,#115) | 111P / 4F (#70 **신규 기대 충돌**, #102,#114,#115) | `results/product115-v225.log` |
| 골든 14 | 14 | PASS | PASS (exit 0) | `results/golden14-v225.log` |
| 골든 코퍼스 63 — 기대값 | 63 | PASS | PASS (`ok 2`) | `results/golden63-v225.log` |
| 골든 코퍼스 63 — 스냅샷 필드 | 63 | 불일치 8필드 | 불일치 **8필드 동일 목록** | `results/golden63-v225.log` |
| 전체 `node --test` | 1264 | 1206P / 56F / 2skip | **1206P / 56F / 2skip, 실패 집합 동일(신규 0/소멸 0)** | `results/full-node-test-v225.log` |
| 하네스 116행 | 116 | summary(bySuite) 기록 | summary **동일**, evidenceValid true, 행 관측 차이 2(부록 C) | `results/harness-v225-run.json` |
| **강화 평가 v225** | **38** | **26P / 12F** (AC03, AC05, AC07, AC08, AC12-1, AC13-2, AC14, AC16, AC02-R05-NEG, AC05-P05NEG, Q2-SINGLE-LABEL, Q2-NUMERIC-PAREN) | **38P / 0F / invalid 0, gate exit 0** | `results/v225eval-on-v225.json` |
| 평가기 메타테스트 | 10 | — | **10/10 PASS** | `results/v225-selftest-evaluator.json` |
| 변이 시험 | 19 | — | **19/19 검출 · baseline 19/19 PASS · 원복 19/19 · 복구 지문 일치** | `results/v225-mutation-run.json` |

강화 평가 그룹별(v2.2.5): EXT-V224-01: 8P/0F · EXT-V224-12: 3P/0F · EXT-V224-13: 2P/0F · EXT-V224-14: 1P/0F · EXT-V224-15: 8P/0F · EXT-V224-16: 1P/0F · EXT-V224-02: 2P/0F · EXT-V224-03: 1P/0F · EXT-V224-04: 2P/0F · EXT-V224-05: 5P/0F · Q1: 3P/0F · Q2: 2P/0F

## 2. 강화 평가 케이스 매핑 (tests/v225-enhanced-eval/cases-v225.mjs)
- EXT-V224-01 → `V225-AC01`~`AC08` (P02 ACODE 우회 대조군, 원본 E224-P02 파일은 불변 보존)
- EXT-V224-02 → `V225-AC02-R05-NEG`(오염 산식 666,000×978,000,000=651,348,000,000,000 검출 → 단가 보정 977,688,000 · 조달금액 978,000,000), `V225-AC02-R05-POS`
- EXT-V224-03 → `V225-AC03-R02` (명시 99,000,000,000 원문 보존, 확정 총액 파생 대체 금지)
- EXT-V224-04 → `V225-AC04-R06`, `V225-AC04-R10`
- EXT-V224-05 → `V225-AC05-R08`, `P05NEG`, `P05POS`, `P06`, `P08`(정렬 2회 멱등성 — 내부 정렬기 2회 호출, 동일 원문 재파싱 아님)
- EXT-V224-06·07·09 → `V225-Q1-SAME-AMOUNT-CONFLICT`, `V225-Q1-FX-CLEAR`, `V225-Q1-SAME-AMOUNT-OK`
- EXT-V224-08 → Q1 TermLink 대조군(같은 줄 회차 불일치 — baseline 미채택; 변이 M16으로 검출 고정)
- EXT-V224-12 → `V225-AC12-1`(IND224-19 유형 · 317회/제317회 사채/conv·shares null), `AC12-2`, `AC12-3`(상세 회차 317-1 정상 보존)
- EXT-V224-13 → `V225-AC13-1`, `AC13-2`
- EXT-V224-14 → `V225-AC14` (conv 8,000 · shares 2,000,000 · issue null)
- EXT-V224-15 → `V225-C01`~`C08` (C01·C02 경합 null/null, C03·C04 경합 null/null, C05·C06 수량 채택/가격 null, C07 10,000/1,000,000, C08 수량 null)
- EXT-V224-16 → `V225-AC16` (shares null · conv null — 기존 기대 유지, 정책 관찰 주석)
- EXT-V224-17 → `selftest-evaluator.mjs` META-01~10 (빈 pairEqual[], 미등록 필드, 빈 객체 기대, 양측 undefined, 0검사, 관측에 없는 필드, 실제 pass/fail, null↔누락 구분); 평가기는 케이스가 준 ok 를 신뢰하지 않고 deepEqual 직접 계산
- Q2(IND224-28) → `V225-Q2-NUMERIC-PAREN`; Q2/REV224-M05 → `V225-Q2-SINGLE-LABEL`
- Q1 보존 → `V225-Q1-SAME-AMOUNT-OK`, `V225-Q1-FX-CLEAR`

## 3. 코호트 33건 (접수번호 고정 표본)

- `results/cohort33-v225.jsonl` sha256 `8f6dfcec20d68cee45f40ceeb477fab2c0c4cb671a152c17d260a63a155538f0` · 기준선 v2.2.4 `408fd34a…c672e5`
- 변경 문서 **11건 / 31필드** — 전부 `issueRound`/`exactIssuanceName`/`treasuryBondAcquisition·Sale.(issueRound|bondName)` (EXT-V224-12 효과). 금액·통화·전환가·주식수·대상자 변경 0.
- 최초 실행(v2.2.5 초안)에서 KB금융지주 20261106000434·453 의 `fundingAmount 300,000,000,000 → null` 회귀를 발견해 **수정 후** 최종 수치다(원인: 정정 후 칸이 문단형 `…모집 또는 매출총액 : 300,000,000,000 원`인 서식에서 라벨 판독 실패 → `parseLabeledMoney` ②-b 추가).
