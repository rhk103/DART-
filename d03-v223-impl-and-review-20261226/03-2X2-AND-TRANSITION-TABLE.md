# 03. 2×2 교차검증 · 판본 전이표 (v2.2.1 → v2.2.2 → v2.2.3)

- 작성: 2026-12-26 · 산출 JSON: `results/v223eval-on-v221.json` · `results/v223eval-on-v222.json` ·
  `results/v223eval-on-v223.json` · `results/transitions-v221-v222-v223.json` · `results/transitions-v221-v223-direct.json` ·
  `results/enhanced222-on-v223.json` · `results/adv222-on-v223.json` · `results/legacy38-on-v223.json`
- dist: v2.2.1 `822f2757…` · v2.2.2 `c9a3fc818f4e6b43385a239fa4831b810a7faba8412c4cecf91ad83ec0bd27c5` ·
  v2.2.3 `b4cd459b8579b59d8654e930444022b39a5c1a6763c26fa63b6588cc2dfb3d4f`

## 1. 2×2 교차검증 — {v2.2.2, v2.2.3 제품} × {기존 강화 평가기(v2.2.2), 신규 강화 평가기(v2.2.3)}

| 제품 \ 평가기 | 기존 강화 평가기(v2.2.2, 원본 무수정)<br>legacy 38 + enhanced 42 (+관측 3) | 신규 강화 평가기(v2.2.3)<br>176건 = V223 52 + enhanced222 45 + adv222 41 + legacy38 38 |
|---|---|---|
| **v2.2.2 dist** (`c9a3fc81…`) | **exit 0 PASS** — legacy 공식 38/38 · 강화 38/38 · enhanced 42/42 · 관측 3 분리 | **exit 1 FAIL** — pass 144 / **fail 26** / obs 5 / invalid 0<br>V223 17 FAIL(01·02·03·04·05·08·16·18·19·20·25·35·36·37·40-1999/2000/2001) · adv222 9 FAIL(01·02·05·07·15·16·19·28·29) |
| **v2.2.3 dist** (`b4cd459b…`) | **exit 0 PASS** — legacy 38/38 · 강화 38/38 · enhanced 42/42 · 관측 3 | **exit 0 PASS** — pass 170 / fail 0 / obs 5 / invalid 0 · **deferredFails 1**(adv222:IND222-41, 별도 승인)<br>V223 50P(관측 2) · enhanced222 42P(관측 3) · adv222 40P · legacy38 38P |

- 대각선(같은 판본끼리)은 둘 다 PASS, 비대각(신규 평가기 × 옛 제품)만 FAIL → **신규 평가기의 26건 FAIL 은 제품 결함 검출이지 평가기 오작동이 아니다**.
- 신규 평가기 176건 종류 분리: 양성 positive PASS 107 · 혼합 mixed PASS 61 · **음성(금지 전용) 2건은 negativeOnlyPass 2 로 분리(양성 PASS 미산입)** · 관측 전용 5(미산입) · deferred 1.
- 참고(다른 평가기 열): 독립 적대 41건(원본 무수정) v2.2.2 **31P/10F** → v2.2.3 **40P/1F(IND222-41)** · 독립 38건(v2.2.1 세트) 38/38 · adv30 재구성 30/30.
- 평가기 자기 검증: `results/fail-injection.json` 7/7(0·1·2 종료 코드) · `results/selftest-detection.json` 23/23 · `results/mutation-check.json` 6/6.

## 2. 전이표 — 신규 강화 평가기 176건 (`compare-transitions.mjs`, FAIL→FAIL 심각도 포함)

| 구간 | PASS→PASS | FAIL→PASS(해소) | PASS→FAIL(회귀) | FAIL→FAIL 동일 | FAIL→FAIL 개선 | FAIL→FAIL **악화** | 관측 |
|---|---:|---:|---:|---:|---:|---:|---:|
| v2.2.1 → v2.2.2 | 96 | 48 | **7** | 17 | 1 | **2** | 5 |
| v2.2.2 → v2.2.3 | 144 | **26** | **0** | 1 (deferred IND222-41) | 0 | **0** | 5 |
| v2.2.1 → v2.2.3 (직접) | 103 | 67 | 0 | 0 | 1 (IND222-41) | 0 | 5 |

- v2.2.1→v2.2.2 회귀 7: `adv222:IND222-05`, `adv222:IND222-07`, `adv222:IND222-28`, `adv222:IND222-29`, `v223:V223-03`, `v223:V223-04`, `v223:V223-19`
- v2.2.1→v2.2.2 악화 2: `v223:V223-20`, `v223:V223-25` (심각도 2 → 3)
- **v2.2.2→v2.2.3 은 회귀 0 · 악화 0** — 위 회귀 7건과 악화 2건은 모두 해소됐다.

## 3. 독립 적대 41건 — v2.2.1 / v2.2.2 / v2.2.3 비교

| 판본 | PASS | FAIL | 해소(전 판본 대비) | 회귀 | FAIL→FAIL |
|---|---:|---:|---|---|---|
| v2.2.1 | 23 | 18 | — | — | — |
| v2.2.2 | 31 | 10 | 12 | 4 (05·07·28·29) | 6 동일 |
| **v2.2.3** | **40** | **1** | **9** | **0** | 1 (IND222-41) |

- v2.2.1→v2.2.3 직접: 17 FAIL→PASS · 23 PASS→PASS · 1 FAIL→FAIL(IND222-41, 심각도 개선)
- **남은 FAIL 1건 = IND222-41**(L4 공개 계약) — `consistency: postMergerAdjustment null 인데 공개 mergerAdjustment 1행 노출`.
  · v2.2.1 실패는 `postMerger 200 오적용·conv 200`(값 오확정, 심각도 3)
  · v2.2.2·v2.2.3 실패는 파서는 정확하고 **공개 객체 노출만 남은 정합성 위반**(심각도 1) → **FAIL→FAIL 개선** 후 동일.
  · 공개 계약 변경 금지 경계에 따라 교정하지 않고 별도 승인 후보로 보고(`02` §2).

## 4. 변이 시험 — 목표 분기 진입·검출력 (`results/mutation-check.json`)

| 변이 | 무력화한 교정 지점 | 기대 FAIL | 실제 검출 | 변이 시 FAIL 수 |
|---|---|---|---|---:|
| M1 | 열형 회차 적격성 + 첫 값 자동 확정 | V223-19·20 | **V223-19·20** | 3 |
| M2 | 병합 속성 없이 칸 수 부족만으로 병합 추정 | V223-31 | **V223-31** | 1 |
| M3 | 철회 호스트 사건 유형(ownTitle) | V223-35·36 | **V223-35·36** | 5 |
| M4 | 표 데이터 행을 번호 절 경계로 오인 | V223-03 | **V223-03** | 1 |
| M5 | 권면총액 역할·사건 귀속 제거 | V223-02 | **V223-02** | 1 |
| M6 | 정정 후 FX 재검증 생략 | V223-08 | **V223-08** | 1 |

변이 후 원본 복구 · 정상 빌드 dist SHA256 `b4cd459b…` 일치 · 재실행 exit 0(`mutation-restored-check.json`).

## 5. 전체 회귀 (v2.2.3 dist, 원본 자산 무수정)

| 시험 | 결과 |
|---|---|
| `test/d03-v221-structural-correction.test.ts` | 41/41 |
| `test/d03-v222-structural-correction.test.ts` | 37/37 |
| `test/d03-v223-structural-correction.test.ts` | **37/37** |
| `test/dart-golden.test.mjs` | 1 test(14/14 골든 · diff 0) |
| `test/parse-golden-corpus.test.mjs` | 3/4 — 실패 1 = 스냅샷 불일치 **8필드**(v2.2.2 와 동일 목록, 재캡처 금지) |
| `node --test test/*.test.mjs` | 1264 tests · 1206 pass · 56 fail(집합 v2.2.2 와 차집합 0) · 2 skip |
| harness-v41 | 116행 · evidenceValid true · v2.2.2 대비 row diff 0 |
| 33코호트 | 33건 · sha256 동일(v2.2.2) · diff 0필드 |
| 양성 대조군(8문서 10행) | realPass true · 변형 11/11 FAIL |
| CE-14 대조 행렬 | 6/6 일치 · `invarianceHolds:true` · `invarianceChecksPass:false`(플래그 의미는 `04` §6) |
