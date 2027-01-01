# 04. 문서 정정 부록 — v2.2.1 보고·시험 자산 표기 차이 (원본 무수정)

- 작성: 2026-12-26 · D-03 v2.2.2 격리 보완 구현
- 원칙: 아래 대상 파일은 **1바이트도 수정하지 않았다**(v2.2.1 `MANIFEST.md` 495/495 일치, `FINAL-MANIFEST-V221.md` 53/53 일치 —
  `results/immutability-check.json`). 차이를 여기 기록만 한다.

## E-01. 적대 케이스 건수 표기 — `36건` / `37건` / 최종 `38건`

| 위치 | 적힌 표기 | 실제 |
|---|---|---|
| `tests/indrev-v221-adv/adv-cases.mjs` 상단 주석 L2 | "독립 신규 반례 **36건** (indrev-v221-adv)" | 케이스 `IND-01`~`IND-38` **38건** (`id: "IND-"` 38개) |
| `tests/indrev-v221-adv/adv-cases.mjs` 상단 주석 L6·L8 | "IND-36 만 저장소 골든 픽스처 문서(실문서)를 쓴다" | 실문서(`fixtureZip`)는 **IND-37**(`/workspace/dart/tests/fixtures/parse/docs/20260513000874.zip`)이고, **IND-36 은 합성 서식**이다 |
| `tests/indrev-v221-adv/README.md` L9 | "37건 1차 실행 후 38건(IND-38 추가) 최종" | 최종 38건 — 일치(경과 설명) |
| `tests/indrev-v221-adv/README.md` L14 | "합성 서식 37건 + 저장소 골든 픽스처 실문서 1건 IND-37" | 일치 |
| `tests/indrev-v221-adv/README.md` L18 | "v2.2.1 35/38 PASS (FAIL 3: IND-02, IND-20, IND-36)" | v2.2.1 실측 35/38 — 일치 |
| `tests/indrev-v221-adv/results/commands.txt` L48 | "독립 반례 **37건**" | 최종 38건 |
| `tests/indrev-v221-adv/results/commands.txt` L57 | "v2.2.1 **34/37** (FAIL IND-02·IND-20·IND-36) · v2.2 17/37 · v2.1 16/37" | 최종 38건 기준 35/38 · 17/38 · 16/38 (37건 1차 실행 때의 기록이 갱신되지 않음) |
| `tests/indrev-v221-adv/README.md` L13 | "독립 신규 적대 반례 38건(IND-01~IND-38)" | 일치 |
| `tests/README.md` §4 제목 | "독립 반례 37건" | 38건 |

- 정본 수치(v2.2.2 재실행, 원본 평가기): v2.2.1 35/38 · v2.2.2 **38/38** → `results/adv-indrev-v222.json`.
- v2.2.1 `11-D03-V221-INDEPENDENT-REVIEW.md` 의 "38건" 표기가 정본이며 위 요약 표기들이 1차(37건)·초안(36건) 시점 값 그대로 남아 있다.

## E-02. `03-TRANSITION-TABLE-v21-v22-v221.md` 내부 충돌 — `issueRound` 변화 "0" vs 표의 `3회→null` 행

- 같은 파일 §1.1/§1.2 끝 줄: "v2.2 → v2.2.1 코호트 `fundingAmount`·`shares`·`conversionPrice`·`issueRound`(요약 계약값) 변화 **0**".
- 같은 파일 §1.2 표 3행: `20201014000275 | issueRound | 3회 | null | J7 정합…`.
- `00-D03-V221-IMPL-REPORT.md` §4.1 에도 "33코호트 `issueRound` 1건: `20201014000275` `3회→null`" 이 적혀 있다.
- **정본**: 최상위 `structured.issueRound` 는 `20201014000275` 에서 `3회→null` **1건 변화**가 있다. "변화 0" 문구는 **틀렸다**
  (핵심 14필드 목록에 `issueRound` 가 포함되지 않아 그쪽에서 이 누락이 생겼다).
- 공개 `issueRound` **형식 계약**(`317회` 요약 표기, 상세 회차는 내부 `detailedRoundKey`)은 판본 내내 불변이다 — 이 문구와 값 null 전이는 별개다.
- v2.2.2 재확인: `issueRound` 1건은 §02 §3.6 대로 v2.2.2 에서도 그대로 `null`(변화 0 vs v2.2.1).

## E-03. 필드 계수 단위 — "부수 필드 19건" vs 개별 51필드

- `00-D03-V221-IMPL-REPORT.md` L21·§4.1 "부수 필드 19건", `03-TRANSITION-TABLE` §1.2 "변화 19건".
- 실제 diff(`cohort-structured-diff.jsonl`·`cohort-structured-diff-summary.json`)는 **18문서 51필드**.
- 19 = (callOption 12문서를 문서당 1건으로 계수: −12) + currency 3 + exchangeRate 3 + issueRound 1.
- 51 = 19 + 12(문서당 2필드 분리) + 20(`treasuryBondAcquisition.issueRound` 11 + `.bondName` 7 + `withdrawalTarget.recipient` 2 — v2.2.1 보고에 미열거).
- 상세·문서별 분류는 `02-COHORT-51FIELD-GROUND-TRUTH.md` §1.

## E-04. 경로 차이 — 임시 작업 폴더 경로 vs 보존 결과 경로

- `tests/indrev-v221-adv/results/commands.txt`·`README.md`·`00-D03-V221-IMPL-REPORT.md` 의 실행 명령이 가리키는
  `/workspace/.tmp/d03_v221_indrev/…` 경로(임시 격리 트리, `.tmp` 정리)는 현재 **존재하지 않는다**.
- 실제 보존된 결과는 `downloads/dart-main-d03-v221-impl-20261225/tests/indrev-v221-adv/results/` 에 있다
  (`adv-indrev-v21.json`·`adv-indrev-v22.json`·`adv-indrev-v221.json`·`harness-v221-run.json`·`full-node-test-v221.log` 등).
- v2.2.2 재현에 쓴 격리 트리도 `/workspace/.tmp/d03_v222_impl/`(임시)이며, 보존 결과는
  `downloads/dart-main-d03-v222-impl-20261226/{logs,results}/` 및 `tests/v222-enhanced-eval/results/` 에 있다.
- `results/harness-v221-run.json`·`adv-indrev-v221.json` 의 `distPath` 필드는 당시 임시 사본 경로로 기록돼 있다(해시는 동일).

## E-05. v2.2.1 보고의 `00`·`03` 외 수치(재검산 일치)

- v2.2.1 `dist` sha256 `822f2757d088bfb2b322983ce3d415e800912b337243c4cc97a93790c54c7621` — 재빌드로 재현 일치.
- harness-v41 116행 · evidenceValid true — 동일.
- 골든 스냅샷 불일치 8필드 — 동일.
- 전체 시험 1264/1206/56/2 · 실패 이름 집합 동일 — 일치(차집합 0).
- 양성 대조군 realPass true · 변형 11/11 FAIL, CE-14 6/6 — 일치.
- `EXPECTATIONS.v41.json` sha256 `418df5a7…0a563` — 일치.
