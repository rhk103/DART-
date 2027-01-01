# D-03 v2.2.2 독립 적대 재검수 — 증거 폴더 (`tests/indrev-v222-adv/`)

- 작성: 2026-12-26 (KST) · 독립 검수자(구현자와 분리된 별도 컨텍스트·별도 격리 사본·별도 빌드)
- 최종 보고서: `../../11-D03-V222-INDEPENDENT-REVIEW.md` · 통합 지문: `../../FINAL-MANIFEST-V222.md`
- 실행 환경: `/workspace/.tmp/d03_v222_indrev/` (원본 `/workspace/dart` HEAD `2d06f52…` 사본에 v2.2.2 `patched/src`·`patched/test`
  덮어쓰기 + 같은 방법으로 v2.2.1 기준선 별도 빌드), Node v22.14.0, 로컬 PostgreSQL 없음. 작업 후 임시 사본 삭제.
- 기존 v2.2.2 산출물(`00`~`04`, `MANIFEST.md`, `patched/`, `diffs/`, `logs/`, `results/`, `tests/v222-enhanced-eval/`)은
  **1바이트도 수정하지 않았다**(작업 후 `MANIFEST.md` 508/508 일치). 이 폴더와 `11-…`, `FINAL-MANIFEST-V222.md` 만 신규다.

## 파일

- `adv-v222-cases.mjs` — **신규 독립 적대 반례 41건**(IND222-01~IND222-41). 구현자 시험(`v222-cases.mjs` 42+3, 제품 시험 37,
  기존 `indrev-v221-adv` 38)을 베끼지 않고 새로 고른 경계·우회·정상 보존 반례(전부 합성 서식).
- `adv-v222-evaluate.mjs` — 독립 관측기(`parseReportDocumentHtml` + `analyzeDocumentSemantics`)·대조기.
  객체 기대는 부분 일치, `convIn`(허용값), `withdrawalReasonIncludes/Excludes`, `recipientsExact/ExcludeContains`,
  `consistency: mergerPublicNotApplied`, 빈 기대는 무효.
- `run-adv-v222.mjs` — `<dist dart-client.mjs> <out.json> [label]` 실행기.
- `results/adv-indrev-v222.json` · `adv-indrev-v221.json` (+ `.log`) — **v2.2.2 31 PASS/10 FAIL/0 invalid · v2.2.1 23 PASS/18 FAIL**.
- `results/integrity-checks.txt` — 무결성·불변·재현 대조 전수 기록(단일 파일 요약).
- `results/manifest-check-v222.json` · `-v221.json` — MANIFEST 508/508 · 495/495.
- `results/tsc.log` · `build.log` · `build-v221.log` — 내 격리 빌드(dist sha256 재현).
- `results/d03-v222-product-test.log`(37/37) · `d03-v221-product-test.log`(41/41).
- `results/legacy38-on-v222.json` · `legacy38-on-v221.json` (+ `.log`) — 원본 38건(평가기 무수정) 재실행 38/38 · 35/38.
- `results/enhanced-eval-on-v222.json`(exit 0) · `enhanced-eval-on-v221.json`(exit 1) (+ `.log`) — 구현 강화 평가기 재실행.
- `results/cohort-mine-v221.jsonl` · `cohort-mine-v222.jsonl` — 내가 두 빌드로 33건 재파싱한 원시 행(둘 다 sha256 `408fd34a…`, 구현 파일과 바이트 동일).
- `results/harness-v222-run.json` · `harness-v222-summary.json` — harness-v41 116행 재실행(evidenceValid true, v2.2.1 대비 0행 차이).
- `results/pos-controls-mine.json` · `ce14-matrix-mine.json` — 양성 대조군(realPass true, 변형 11/11 FAIL) · CE-14(6/6).
- `results/adv30-mine-v222.json` · `adv30-mine-v221.json` — 재구성 적대 30건(30/30 둘 다, 구현 결과와 distPath 제외 동일).
- `results/full-node-test.log` · `fails-mine.json` · `dart-golden-test.log` — 전체 시험 1264/1206/56/2(실패 이름 집합 차집합 0) · 골든 14/14.
- `results/commands.txt` · `results/tools/` — 재현 명령·보조 스크립트(`manifest_check.mjs`·`final_manifest_check.mjs`·`cohort_one.mjs`).
- `SHA256SUMS.txt` — 이 폴더 파일 해시(이 파일과 `results/adv-indrev-*.json/.log` 포함, `SHA256SUMS.txt` 자신 제외).

## 판정 요약(상세는 `../../11-D03-V222-INDEPENDENT-REVIEW.md`)

- **CONDITIONAL PASS** — BLOCKER 0 · MAJOR 6 · MINOR 4 · INFO 9.
- 신규 41건: **v2.2.2 31 PASS/10 FAIL · v2.2.1 23 PASS/18 FAIL**. v2.2.1 FAIL→v2.2.2 PASS 12건, v2.2.1 PASS→v2.2.2 FAIL(회귀) 4건, 양쪽 FAIL 6건, 양쪽 PASS 19건.
- 실측 코퍼스(33코호트·harness 116행·골든 63)에서는 v2.2.1→v2.2.2 변화 **0** · 무결성 508/508 · 빌드·시험 재현 일치.
