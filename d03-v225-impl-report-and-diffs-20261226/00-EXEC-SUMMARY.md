# D-03 v2.2.5 격리 잔여 구조 교정 (Q1~Q4) — 실행 요약

- 작성: 2026-12-26 (KST) · 기준: 사용자 승인(#169799, 2026-12-26 18:10) + 추가 지령 v8.9 EXT-V224-12~17 · 변이 4종 영구 편입(#169971)
- 성격: **격리 제품 교정 + 시험 + 참조 패키지 보강 + 보고서**. 제품 확정·운영 반영·GitHub 쓰기·병합·배포 **없음**.
- 최종 빌드 dist: `/workspace/.tmp/d03_v225_impl/dist-v225.mjs` sha256 **`fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f`** (`results/dist-sha256.txt`)
- 변경 소스 **11파일** (기존 9 수정 + 신규 2: `structured-decisions.ts`, `price-evidence.ts`) · 신규 시험 **7파일** (`tests/v225-enhanced-eval/*` 4, `tests/v225-mutation/*` 3)
- 미구현 잔여: **0** (아래 EXT-V224 1:1 추적표 17/17 반영 · 변이 19/19 검출 · 강화 평가 38/38)

## 한 줄 결과
| 항목 | 결과 |
|---|---|
| v8.9 adv 35건 (`indrev-v224-adv`) | v2.2.4 28/35 → **v2.2.5 35/35 PASS** (v2.2.4 FAIL 7건 IND224-04·05·14·28·29·31·33 전부 해소) |
| 강화 평가 (`tests/v225-enhanced-eval`) | **38/38 PASS · invalid 0 · gate exit 0** (v2.2.4 dist: 26/38, 12 FAIL) |
| 평가기 메타테스트 (`selftest-evaluator.mjs`) | **10/10 PASS** (빈 비교 배열·미등록 필드·빈 객체·양측 undefined·0검사 등 무효 통과 차단) |
| 영구 변이 (`tests/v225-mutation`) | **19/19 검출** (무변이 baseline 19/19 PASS → 변이 시 의도한 단언 FAIL), 원복 19/19 OK, 복구 지문 = 기준 dist sha 일치 |
| E224 통합 40건 | v2.2.4 39/40 → v2.2.5 39/40 (실패 1 = E224-P02, 기대 충돌 그대로 보존 — 부록 B) |
| v2.2.3 강화 평가 176건 | v2.2.4와 **동일 실패 집합** (V223-34, V223-46, V223-47 — 기존 기대 충돌) |
| v2.2.3 독립 검수 40건 | v2.2.4와 동일 39/40 (IND223-25 기존 기대 충돌) |
| 제품 회귀 115건 | 111 PASS / 4 FAIL: 기존 #102·#114·#115 + **신규 #70** (v2.2.5 계약으로 기대 갱신 필요 — 부록 B) |
| 골든 14건 | PASS (exit 0) |
| 골든 코퍼스 63건 | 기대값 테스트 PASS, 스냅샷 8필드 불일치 = v2.2.4와 **동일 목록** |
| 전체 `node --test` 1264건 | 1206 PASS / 56 FAIL / 2 skip — **실패 집합 v2.2.4와 동일** (신규 0, 소멸 0) |
| 하네스 116행 (`harness-v225-run.json`) | 요약(v2.2.4 대비) **동일** · evidenceValid true · 행 관측 차이 2건: CE-08(의도된 관측 변화 — 부록 C), X06-REAL-20201014000275(EXT-V224-12 정체성 필드 변화) |
| 코호트 33건 | v2.2.4 대비 변경 **11건 / 31필드** — 전부 정체성(issueRound·exactIssuanceName·treasuryBondAcquisition/Sale bondName·issueRound) 재정합, 금액·수량·자금조달 변경 0 (부록 C · `results/cohort33-diff-v224-v225.json`) |
| 참조 패키지 (`d03-v225-external-reference-20261226`) | REF-V225-01~03 + 시험 45~53 추가 · `tsc` exit 0 · 참조 시험 **53/53 PASS** |

## 산출물 지도
- `01-REF-VERIFY.md` — 참조 패키지 보강(REF-V225-01~03) 및 검증
- `02-DIFF-AND-CHANGE-MAP.md` — 소스 변경 맵(Q1~Q4 · EXT-V224 항목별)
- `03-TEST-MATRIX-AND-REGRESSION.md` — 4-조합(V225-G01) 실행 결과표 · 회귀 기준선 대조
- `04-MUTATION-AND-TRACEABILITY.md` — EXT-V224-01~17 1:1 추적표 · 변이 19종 증거 · 부록(기대 충돌/관측 변화/한계)
- `diffs/v224-to-v225.diff`, `diffs/v225-new-tests.diff`, `logs/tsc.log`, `logs/build.log`, `results/*`
