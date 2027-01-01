# 03. 시험 매트릭스 · 2×2 · 회귀 · 변이

- 실행 환경: Node v22.14.0 (`/workspace/.tools/node22/bin`), TypeScript 5.9.3, 로컬 PostgreSQL 없음.
- 빌드 작업 트리: `/workspace/.tmp/d03_v224_impl/dart` (`dart/artifacts/api-server`). 빌드 스크립트: `/workspace/.tmp/d03_v224_impl/build.sh`.
- 동결 기준선 dist: `/workspace/.tmp/d03_v223_impl/dist-v223.mjs` (`b4cd459b8579b59d8654e930444022b39a5c1a6763c26fa63b6588cc2dfb3d4f`).
- v2.2.4 최종 dist: `/workspace/.tmp/d03_v224_impl/dist-v224.mjs` (`7469136d3d00d0d50abc47a798199fda52b64b23addb216d2c96ced33a734f52`).

## 1. 빌드

| 명령 | 결과 |
|---|---|
| `npx tsc -p tsconfig.json --noEmit` (api-server) | **exit 0** · 진단 0 (`logs/tsc.log`) |
| `node ./build.mjs` (esbuild) | 성공 · dist sha `7469136d…` (`results/dist-sha256.txt`) |

## 2. 2×2 교차검증 `(v2.2.3, v2.2.4) × (기존 평가기, 신규 E224 통합 평가기)`

| 제품 | 기존 평가기군 | 신규 E224 통합 40건 |
|---|---|---|
| **v2.2.3** | 강화 176건 `170P/0F/5관측/1지연` exit 0 · 독립 적대 40건 `34P/6F` · d03 제품시험 `115/115` · 전체 node `1264/1206P/56F/2skip` | **26P / 14F** (`results/e224-on-v223.json`) — 결함 검출 |
| **v2.2.4** | 강화 176건 **167P/3F/5관측/0무효** exit 1 · 독립 적대 40건 **39P/1F** · d03 제품시험 **112P/3F** · 전체 node **동일 실패 집합(차집합 0)** | **39P / 1F(`E224-P02`)** (`results/e224-on-v224.json`) |

E224 v2.2.3 실패 14건: F02·F03·F04·F07·B03·B04·B05·B06·R01·R02·R06·R10·P02·P03.
E224 v2.2.4 실패 1건: **P02**(ACODE STK_CNT 우회 차단 미구현).

### 기존 기대 계약 재심 목록(신규 FAIL — 기존 시험·기대값 무수정)

| 시험 | v2.2.3 | v2.2.4 | 원인(구조 교정) |
|---|---|---|---|
| 강화 `V223-46`, `V223-47` | PASS | FAIL (recipientAmountSum 990,000,000 기대 → 99,000,000,000 관측) | P03 명시 금액 덮어쓰기 금지(§06 R01과 동일 계약 충돌) |
| 강화 `V223-34` | PASS | FAIL (conv/shares null, 기대 10,000/1,000,000) | P03 같은 회차 다른 조건 = 경합(마지막 행 선택 제거) |
| 독립 적대 `IND223-25` | PASS | FAIL (같은 원인) | 동일 |
| 제품시험 `d03-v223` #102 | PASS | FAIL | 동일 |
| 제품시험 `d03-v223` #114·#115 (L5/EXT-V222-08) | PASS | FAIL | P03 명시 금액 보존(기대 990M → 관측 99B) |

> 이 6개 시험은 "v2.2.3 기대 계약"과 "v2.2.4 §06 계약"이 정면으로 충돌한다. 기존 파일·기대값은 1바이트도 수정하지 않았으며, 독립 검수에서 계약 재심(기존 기대 정정 승인 여부)을 판정해야 한다.

## 3. 독립 적대 40건 전이 (v2.2.3 → v2.2.4)

- v2.2.3 `34P/6F` → v2.2.4 `39P/1F` — `results/indrev-transitions-v223-v224.json`
- 전이: `pass->pass` 33 · **`fail->pass` 6** · **`pass->fail` 1**
  - fail→pass: IND223-05(DR 표제 `…발행`), IND223-06(정정 후 금액 재검색), IND223-08(DR 보강자), IND223-18(문서 회차 없음+평문 가격), IND223-22·IND223-23(회차 라벨 없는 두 행 순서 반전)
  - pass→fail: IND223-25(같은 회차 두 행 마지막 선택 — 기존 기대 재심)
- fail→fail 악화: 0건 (남은 1건은 위 신규 FAIL이며 v2.2.3 FAIL→FAIL 아님).

## 4. 기준선 회귀 (전부 실행)

| 영역 | 명령/파일 | v2.2.4 결과 | 증거 |
|---|---|---|---|
| 독립 원본 38건 | `run-v223.mjs … --suite` 포함(legacy38) | **38/38 PASS** | `results/v223eval-on-v224.json` suites.legacy38 |
| 기존 적대 41건 | adv222 | **40 PASS / 0 FAIL** (IND222-41 지연 유지) | 동 suites.adv222 |
| 강화 222 45건 | enhanced222 | 42 PASS / 0 FAIL / 3 관측 | 동 suites.enhanced222 |
| 강화 223 52건 | v223 | 47 PASS / 3 FAIL / 2 관측 | 동 suites.v223 |
| 독립 적대 40건 | `run-adv-v223.mjs` | 39 PASS / 1 FAIL | `results/adv-indrev-v224.json` |
| 제품 회귀시험 d03-v221/222/223 | `node --experimental-strip-types --test test/d03-v22{1,2,3}-*.test.ts` | 115건 중 **112 PASS / 3 FAIL** | `results/d03-product-tests-v224.log` |
| 전체 `node --test` | `NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs` | 1264 tests · 1206P · 56F · 2skip · **실패 집합 v2.2.3과 차집합 0** | `results/full-node-test-v224.log`, `full-node-test-faildiff.json` |
| 33코호트 | `cohort_full_one.mjs` × 33 → `diff_cohort.mjs` | **changed docs 0 · field instances 0** · jsonl sha `408fd34a…` = v2.2.3 바이트 동일 | `results/cohort33-v224-full.jsonl`, `cohort33-diff-v223-v224.json` |
| 골든 14건 | `test/dart-golden.test.mjs` | 1 test · 14/14 골든 · diff 0 | `results/golden-14-v224.log` |
| 실공시 63건 골든 | `test/parse-golden-corpus.test.mjs` | 4건 중 3 PASS 1 FAIL = 스냅샷 불일치 **8필드(v2.2.3과 동일 8필드, 차집합 0)** | `results/golden-corpus-v224.log` |
| 116행 하네스 | `run-harness.mjs --run …` | 116행 · evidenceValid true · **row diff 0** | `results/harness-v224-run.json` |

## 5. 격리 변이 시험 10종 (§7.3)

- 위치: `/workspace/.tmp/d03_v224_mutation/` (별도 사본. `patched/src`·v2.2.3 원본 직접 변이 0). 실행기: `tests/v224-mutation/mutation-check.mjs`.
- 기준 빌드 dist `7469136d…` = 최종 dist 일치. 각 변이 후 원본 복원 + 마지막 복구 빌드 = `7469136d…`, `patched` 집계 sha `3ec661b0…` = 원본.

| 변이 | 기대 검출 | 결과 | 검출된 FAIL |
|---|---|---|---|
| M1 첫 동일 금액 위치 재검색 허용 | F01~F03 | **MISSED** | (없음) — foreignEvent 절 통화 비결합 가드가 먼저 막아 재검색 위치와 무관하게 KRW |
| M2 타 사건 후보 폴백 허용 | F07·P03 | **DETECTED** | F07, P03 |
| M3 동일 금액 정정 재검증 생략 | F04 | **DETECTED** | F04 |
| M4 마지막 가격·수량 선택 | B04·B05 | **DETECTED** | B04, B05 |
| M5 가격·수량 교차 조합 복구 | B06 | **MISSED** | — B06 픽스처가 v2.2.4 에서는 비전환 가드로 먼저 차단돼 TermLink 루프에 도달하지 않음 |
| M6 명시 대상자 금액 덮어쓰기 복구 | R01 | **DETECTED** | R01(·R02) |
| M7 대상자 파생합계 보강 허용 | R08 | **DETECTED(R09)** — §7.3 명세의 R08 은 픽스처가 보강 경로를 타지 않아 미검출 | R09 |
| M8 비적용 상태를 absent 로 변경 | B11·P04 | **DETECTED** | B11, P04 |
| M9 상세 회차 첫 숫자 비교 | B01·B02 | **MISSED** | — B01 이 변이에서도 conv null(픽스처 미분기) |
| M10 표지 금액만 단독 교체 | F09 | **MISSED** | — F09 픽스처가 표지 교체+Fx 경로를 타지 않음(v2.2.3 에서도 PASS) |

- 요약: **검출 6 / 미검출 4 / 빌드 실패 0**. 미검출 4종은 모두 "시험 픽스처가 그 분기를 실제로 타지 않는다"는 뜻이며, 구현 부재가 아니라 **E224 픽스처 보강 필요** 사항이다(독립 검수 확인 대상).

## 6. 재현 명령(요약)

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
# 참조
cd downloads/d03-v224-external-reference-20261226
/workspace/dart/node_modules/.bin/tsc -p tsconfig.json
node --test build/tests/reference.test.js
node tests/compare-indrev.mjs /workspace/downloads/dart-main-d03-v223-impl-20261226/tests/indrev-v223-adv > results/independent-120-comparison.json
# v2.2.4 빌드
cd /workspace/.tmp/d03_v224_impl && ./build.sh
# E224 40건
cd /workspace/downloads/dart-main-d03-v224-impl-20261226/tests/e224-integration
node run-e224.mjs /workspace/.tmp/d03_v224_impl/dist-v224.mjs ../results/e224-on-v224.json v224
# 기존 평가기
cd /workspace/downloads/dart-main-d03-v223-impl-20261226/tests/v223-enhanced-eval && node run-v223.mjs <dist> <out> v224
cd ../indrev-v223-adv && node run-adv-v223.mjs <dist> <out> v224
# 변이(격리 사본)
cd downloads/dart-main-d03-v224-impl-20261226/tests/v224-mutation && node mutation-check.mjs /workspace/.tmp/d03_v224_mutation ../results/mutation-v224.json
```
