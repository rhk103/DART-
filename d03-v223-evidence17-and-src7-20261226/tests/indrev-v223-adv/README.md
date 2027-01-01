# D-03 v2.2.3 독립 적대 재검수 — 증거 폴더 (`tests/indrev-v223-adv/`)

- 작성: 2026-12-26 (KST) · 독립 검수자(구현자와 분리된 별도 컨텍스트·별도 격리 사본·별도 빌드)
- 최종 보고서: `../../11-D03-V223-INDEPENDENT-REVIEW.md` · 통합 지문: `../../FINAL-MANIFEST-V223.md`
- 실행 환경: `/workspace/.tmp/d03_v223_indrev/` (원본 `/workspace/dart` HEAD `2d06f52…` 사본에 v2.2.3 `patched/src`·`patched/test`
  덮어쓰기 + 같은 방법으로 v2.2.2·v2.2.1 기준선 별도 빌드), Node v22.14.0, 로컬 PostgreSQL 없음. 작업 후 임시 사본 삭제.
- 기존 v2.2.3 산출물(`00`~`04`, `MANIFEST.md` 524파일, `patched/`, `diffs/`, `logs/`, `results/`, `tests/v223-enhanced-eval/`)은
  **1바이트도 수정하지 않았다**(작업 후 `MANIFEST.md` 524/524 일치). 이 폴더와 `11-…`, `FINAL-MANIFEST-V223.md` 만 신규다.
- 재현 명령: `results/commands.txt` · 무결성 전수 기록: `results/integrity-checks.txt`

## 파일

- `adv-v223-cases.mjs` — **신규 독립 적대 반례 40건**(IND223-01~IND223-40). 구현자 자산(`v223-cases.mjs` 52+2, 제품 시험 37,
  `indrev-v222-adv` 41, `indrev-v221-adv` 38)을 베끼지 않고 새로 고른 우회·경계·정상 보존 반례(전부 합성 서식).
  L1(금액·통화·환율) 15건 · L2(전환가·주식수·병합) 10건 · L3(철회·인용 경계) 6건 · L4(합병보정) 6건 · L5(대상자 객체) 3건.
- `adv-v223-evaluate.mjs` — 독립 관측기(`parseReportDocumentHtml` + `analyzeDocumentSemantics` 두 호출만)·대조기.
  객체 기대는 부분 일치, `reasonIncludes/Excludes`, `recipientsExact`(객체 배열), `convIn`, `consistency`, 빈 기대는 무효.
- `run-adv-v223.mjs` — `<dist dart-client.mjs> <out.json> [label]` 실행기.
- `results/adv-indrev-v223.json` · `adv-indrev-v222.json` · `adv-indrev-v221.json` (+ `.log`) —
  **v2.2.3 34 PASS / 6 FAIL / 0 invalid · v2.2.2 19 PASS / 21 FAIL · v2.2.1 14 PASS / 26 FAIL**.
  - 전이(221→222→223): P→P→P 10 · F→F→P 13 · F→P→P 8 · P→F→P 3 · **P→F→F 1(IND223-18)** · **F→P→F 1(IND223-06, v2.2.3 신규 회귀)** · F→F→F 4(IND223-05·08·22·23).
  - v2.2.3 FAIL 6: **IND223-05**(타 사건 표제 어휘 우회, 392,574,000,000,000 USD) · **IND223-06**(정정 FX 재결합 첫 매치, 3,019,800,000,000,000 USD, 회귀) ·
    **IND223-08**(IND-09 보강이 타 사건 라벨을 인정, 260B 확정) · **IND223-18**(문서 회차 미상 → 과거 회차 표가 평문 덮음, 5,000) ·
    **IND223-22·23**(회차 라벨 없는 두 행 → 순서 의존 1,000,000↔2,000,000).
- `results/manifest-check-v223/v222/v221/v22.json` · `final-check-v222.json` — MANIFEST 524/524 · 508/508 · 495/495 · 27/27 · FINAL-V222 55/55.
- `results/tsc-dart*.log` · `build-dart*.log` — 내 격리 빌드 3판본(dist sha256 재현: `b4cd459b…`·`c9a3fc81…`·`822f2757…`).
- `results/product-*.log` — 제품 회귀 d03-v223 37/37 · d03-v222 37/37 · d03-v221 41/41 · dart-golden 14/14.
- `results/full-node-test.log` · `fails-mine.json` — 전체 `node --test` 1264/1206/56/2, 실패 이름 집합 구현·v2.2.2 로그와 차집합 0.
- `results/v223eval-on-v223/v222/v221.json` (+ `.log`) — 강화 평가기 176건 재실행(내 v223-on-v223 ↔ 구현 저장본 0 diff).
  **v2.2.2·v2.2.1 저장본은 V223-31 구 케이스 시점의 stale(26/67)** → `results/producer-discrepancy.json` 참조.
- `results/selftest-detection.json` (23/23) · `fail-injection.json` (7/7) · `transitions-mine.json` (내 재실행 기준 전이표).
- `results/legacy38-on-v223/v221.json` (38/38 · 35/38) · `adv41-on-v223/v222/v221.json` (40P/1F · 31P/10F · 23P/18F) ·
  `adv30-on-v223.json` (30/30) · `enhanced222-on-v223.json` (exit 0 · 42/42).
- `results/harness-v223-run.json` (116행 · evidenceValid true · 구현·v2.2.2 대비 행 0 diff) ·
  `pos-controls-v223.json` (realPass true · 변형 11/11 FAIL) · `ce14-matrix-v223.json` (6/6 · invarianceHolds true).
- `results/cohort-mine-v223.jsonl` — 33코호트 재파싱(sha256 `408fd34a…` = 구현 파일·v2.2.2 와 바이트 동일).
- `results/mutation-recheck.json` · `mut-*.json` — 변이 6종 독립 재확인(6/6 검출 · 복구 sha `b4cd459b…` 일치, 원본 폴더 무수정).
- `results/l5-verify-mine.json` — L5 원문(zip) 독립 재확인.
- `results/exports-v222.json` · `exports-v223.json` — 공개 export 75개 동일.
- `results/tools/` — `manifest_check.mjs` · `final_manifest_check.mjs` · `cohort_one.mjs` · `l5_verify.py` · `mutation-recheck.mjs` · `exports.mjs`.
- `SHA256SUMS.txt` — 이 폴더 파일 해시(자신 제외).

## 판정 요약 (상세는 `../../11-D03-V223-INDEPENDENT-REVIEW.md`)

- **CONDITIONAL PASS** — BLOCKER 0 · MAJOR 3 · MINOR 6 · INFO 13.
- 신규 40건: **v2.2.3 34 PASS / 6 FAIL · v2.2.2 19 PASS / 21 FAIL · v2.2.1 14 PASS / 26 FAIL**. v2.2.3 신규 회귀 1건(IND223-06).
- 무결성 524/524 · 빌드·시험·하네스·코호트·골든 재현 일치 · 원본·기준선 무수정.
