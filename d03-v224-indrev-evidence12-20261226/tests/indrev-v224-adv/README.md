# D-03 v2.2.4 독립 적대 재검수 — 신규 독립 적대 반례 35건 (`indrev-v224-adv`)

- 작성: 2026-12-26 (Asia/Seoul) · 구현 담당자와 분리된 독립 검수(별도 컨텍스트·별도 격리 사본·별도 빌드)
- 위치: `downloads/dart-main-d03-v224-impl-20261226/tests/indrev-v224-adv/` — **v2.2.4 폴더 내 별도 신규 디렉터리**, 기존 파일 무수정
- 대상: v2.2.4 격리 구현 dist `7469136d3d00d0d50abc47a798199fda52b64b23addb216d2c96ced33a734f52` vs v2.2.3 동결 dist `b4cd459b8579b59d8654e930444022b39a5c1a6763c26fa63b6588cc2dfb3d4f`
- 기대값은 구현 보고가 아니라 승인 범위 계약(참조 패키지 §01 불변조건·§03 변경지도·§06 반례·§08 OQ)에서 도출했다. v2.2.4 가 새로 만든 결함·남은 미구현 경로는 기대대로 FAIL 로 남긴다.

## 파일

| 파일 | 설명 |
|---|---|
| `adv-v224-cases.mjs` | 독립 반례 35건 (`IND224-01`~`IND224-35`) — 합성 서식, 실제 회사명·접수번호·실제 금액 전용 하드코딩 없음 |
| `adv-v224-evaluate.mjs` | 독립 관측기·대조기 (`parseReportDocumentHtml`·`analyzeDocumentSemantics` 두 공개 진입점만 사용) |
| `run-adv-v224.mjs` | 실행기 (`node run-adv-v224.mjs <dist> <out.json> [label]`) |
| `results/adv-indrev-v224.json` · `.log` | v2.2.4 실행 결과 — **35건 중 28 PASS / 7 FAIL / 0 invalid** |
| `results/adv-indrev-v223.json` · `.log` | v2.2.3 비교 실행 — **10 PASS / 25 FAIL / 0 invalid** |
| `results/transitions-v223-v224-indrev.json` | 전이표 (fail→pass 20 · pass→fail 2 · fail→fail 5 · pass→pass 8) |
| `results/mutation-recheck-indrev.json` | 미검출 변이 4종(M1·M5·M9·M10) 독립 픽스처 재검증 — 4종 모두 검출 |
| `results/mutation-result-implementer-script-in-my-copy.json` · `mutation-run-my-copy.log` | 구현자 변이 스크립트 10종을 내 임시 사본에서 재실행 — 6/10 검출(보고와 일치) |
| `results/ref-probe-results.txt` | 참조 구현 자체에 대한 적대 프로브(R1~R15) 결과 |
| `results/e224-on-v224.json` · `e224-on-v223.json` · `.log` | E224 40건 독립 재실행 (v2.2.4 39P/1F, v2.2.3 26P/14F) |
| `results/v223eval-on-v224.json` · `.log` | 기존 강화 평가기 176건 독립 재실행 (167P/3F/5관측/0무효) |
| `results/product-115.log` | d03 제품 회귀시험 115건 (112P/3F) |
| `results/full-node-test-v224.log` | 전체 `node --test` (1264 tests · 1206P · 56F · 2skip) |
| `results/golden14.log` · `golden-corpus-v224.log` | 골든 14건(14/14) · 실공시 63건(스냅샷 불일치 8필드 = v2.2.3 과 동일) |
| `results/harness-v224-run.json` | harness-v41 116행 (evidenceValid true, 구현 보고와 행 0 diff) |
| `results/cohort33-v224-indrev.jsonl` | 33코호트 독립 재파싱 (`408fd34a…` = 구현·v2.2.3 과 바이트 동일) |
| `results/legacy38-on-v224.json` · `adv41-on-v224.json` · `adv30-on-v224.json` · `enhanced222-on-v224.json` | 기존 평가 자산 재실행 (38/38 · 40P/1F(IND222-41) · 30/30 · 42/42) |
| `results/ref-compare120.json` · `ref-test.log` · `tsc-ref.log` | 참조 패키지 독립 재실행 (tsc 0 · 44/44 · 120 대조 mismatch 0) |

## 재현

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
cd downloads/dart-main-d03-v224-impl-20261226/tests/indrev-v224-adv
node run-adv-v224.mjs <v2.2.4 dist/dart-client.mjs> results/adv-indrev-v224.json v224
node run-adv-v224.mjs <v2.2.3 dist/dart-client.mjs> results/adv-indrev-v223.json v223
```

## 35건 요약 (v224 / v223)

| ID | 영역 | v224 | v223 | 비고 |
|---|---|---|---|---|
| IND224-01 | L1 정정 호스트 USD 중복 | PASS | FAIL | REV223-M01 해소 확인 |
| IND224-02 | L1 정정표가 DR 절(자체 USD 선언) 안 | PASS | FAIL | 타 사건 절 통화 비결합 |
| IND224-03 | L1 정정표 DR 절 + 표지 USD 선언 | PASS | FAIL | 보수적 KRW(정책 관찰) |
| IND224-04 | L1 정정표 소문자 `<tr>/<td>` | **FAIL** | FAIL | **신규 발견** — HTML→텍스트 좌표 변환 대소문자 의존(1509.9배) |
| IND224-05 | L1 정정 후 셀 `권면총액 : 2B` | **FAIL** | PASS | **신규 회귀** — 라벨 제거 정규식 `권면` 조기 매치 |
| IND224-06 | L1 정정 후 셀 `모집 또는 매출총액 : 2B` | PASS | PASS | ② 라우트 대조군 |
| IND224-07 | L1 정정 행 두 값 경합 | PASS | FAIL | 첫 항목 채택 금지 |
| IND224-08 | L1 동일 금액 정정 재판정 | PASS | FAIL | F04 |
| IND224-09 | L1 DR 표제(결정 없음) | PASS | FAIL | IND223-05 해소 |
| IND224-10 | L1 IND-09 보강 타 사건 절 | PASS | FAIL | IND223-08 해소 |
| IND224-11 | L1 타 사건 후보만 존재 | PASS | FAIL | F07·P03 |
| IND224-12 | L1 표지 환율 + 절 USD (양성) | PASS | PASS | F08 |
| IND224-13 | L1 정정 셀 주석 숫자 접합 금지 | PASS | PASS | F06 계열 |
| IND224-14 | L1 복제표 휴리스틱 부작용 | **FAIL** | PASS | **회귀(엣지)** — 무관 동일 표 2개로 정정 보강 차단 |
| IND224-15 | L2 문서 회차 미상 + 평문 12,000 | PASS | FAIL | IND223-18 해소 |
| IND224-16 | L2 회차 없는 두 행 A | PASS | FAIL | IND223-22 해소 |
| IND224-17 | L2 회차 없는 두 행 B | PASS | FAIL | IND223-23 해소 |
| IND224-18 | L2 같은 회차 두 조건 + 평문 | PASS | FAIL | B05·P01 |
| IND224-19 | L2 단일 상세 316-1 vs 상위 317 | PASS | FAIL | B01·P04 (M9 픽스처) |
| IND224-20 | L2 라벨-값 행 우선 | PASS | PASS | P05 양성 |
| IND224-21 | L2 같은 줄 TermLink (양성) | PASS | PASS | P08 양성 |
| IND224-22 | L3 명시 99B vs 임시 1B | PASS | FAIL | R01·V223-46/47 재심 |
| IND224-23 | L3 명시 99B vs 확정 1B | PASS | FAIL | R02 |
| IND224-24 | L3 단독 부분 배정 | PASS | FAIL | R06 |
| IND224-25 | L3 단독 + 합계 500M | PASS | FAIL | R06 변형 |
| IND224-26 | L3 단독 + 합계 = 조달 (양성) | PASS | PASS | R07 |
| IND224-27 | L3 주석 셀 (`(주1)`) | PASS | FAIL | R10 |
| IND224-28 | L3 괄호 숫자 주석 `(1)` | **FAIL** | FAIL | 잔여 — 단일 토큰 판정 부작용(null) |
| IND224-29 | L3 라벨-값 단독 대상자 총액 부여 | **FAIL** | FAIL | 잔여 — P06/P07 우회 경로 |
| IND224-30 | L4 전환사채 신고서 교차 조합 | PASS | FAIL | B06 (M5 픽스처) |
| IND224-31 | L4 같은 절 두 가액 + 구간 국소 | **FAIL** | FAIL | 잔여 — 구현이 절 단위 유일성 미검사 |
| IND224-32 | L4 표지 교체 시 FX 해제 | PASS | FAIL | F09 (M10 픽스처) |
| IND224-33 | L4 표지 단가 부분 문자열 근거 | **FAIL** | FAIL | 잔여 — P08 `숫자 부분 문자열` 미구현 |
| IND224-34 | L4 주식 신고서 과거 사채 제거 | PASS | PASS | B12 양성 |
| IND224-35 | L4 비전환 사채 과거 전환사채 표 | PASS | PASS | B11 양성 |

전이: fail→pass **20** · pass→fail **2**(IND224-05·14) · fail→fail **5**(04·28·29·31·33) · pass→pass **8**.
