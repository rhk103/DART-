# D-03 v2.2.1 독립 적대 재검수 — 증거 폴더 (`tests/indrev-v221-adv/`)

- 작성: 2026-12-26 (KST) · 독립 검수자(구현자와 분리). 구현 산출물(`00`~`04`, `MANIFEST.md`, `patched/`, `diffs/`, `logs/`, `results/`,
  `tests/adv30-reconstructed/`, `tests/cohort33/`)은 **수정하지 않았다**.
- 최종 보고서: `../../11-D03-V221-INDEPENDENT-REVIEW.md`
- 실행 환경: 별도 격리 사본 `/workspace/.tmp/d03_v221_indrev/` (원본 `/workspace/dart` HEAD `2d06f52…` 사본에 v2.2.1 `patched/src`·`patched/test`
  덮어쓰기 + 같은 방식으로 v2.2·v2.1 을 각각 별도 빌드), Node v22.14.0, 로컬 PostgreSQL 없음. 작업 후 임시 사본은 삭제했다.
- 재현 명령: `results/commands.txt`
- 결과 JSON·로그는 37건 1차 실행 후 38건(IND-38 추가) 최종 실행으로 갱신했다. 최종 결과의 `distSha256` 은 내 격리 빌드와 동일한 `822f2757…`(v2.2.1) · `5f3cee52…`(v2.2) · `f7bb25f6…`(v2.1) 이며, 실행에 쓴 dist 파일 경로(`distPath`)는 해시가 같은 사본 경로다.

## 파일

- `adv-cases.mjs` — **독립 신규 적대 반례 38건**(IND-01~IND-38). 구현자의 재구성 30건·제품 시험 41건과 겹치지 않게 새로 작성한
  우회·경계·형제 오염·정상 보존 반례(합성 서식 37건 + 저장소 골든 픽스처 실문서 1건 IND-37).
- `adv-evaluate.mjs` — 관측기(`parseReportDocumentHtml` + `analyzeDocumentSemantics` 두 호출)와 기대 대조기(독립 작성).
- `run-adv.mjs` — `<dist dart-client.mjs> <out.json> [label]` 실행기.
- `results/adv-indrev-v221.json` · `adv-indrev-v22.json` · `adv-indrev-v21.json` (+ `.log`) — 3판본 결과.
  - **v2.2.1 35/38 PASS (FAIL 3: IND-02, IND-20, IND-36)** · v2.2 17/38 (FAIL 21) · v2.1 16/38 (FAIL 22).
- `results/cohort-mine.jsonl` — 33코호트 33건을 내가 v2.2·v2.2.1 두 dist 로 각각 재파싱한 관측(오류 0, 구현 v2.2.1 결과와 필드 불일치 0).
- `results/cohort-structured-diff.jsonl` · `cohort-structured-diff-summary.json` — 33코호트 `structured` **전체 객체**의 v2.2→v2.2.1 차이.
  **18문서 51필드 인스턴스**(callOption 24, currency/fx 6, issueRound 1, treasuryBondAcquisition.issueRound 11,
  treasuryBondAcquisition.bondName 7, withdrawalTarget.recipient 2). 구현 전이표의 "부수 19건"은 그 스크립트가 본 필드만 센 값이다.
- `results/integrity-manifest-check.txt` — v2.2.1 `MANIFEST.md` 495/495 일치(미기재 파일은 `MANIFEST.md` 자신 1개).
- `results/tsc.log` · `build-v221.log` · `build-v22.log` · `build-v21.log` — 내 격리 빌드.
  dist sha256 재현: v2.2.1 `822f2757…c7621` · v2.2 `5f3cee52…3ff3` · v2.1 `f7bb25f6…7904`.
- `results/full-node-test-v221.log` · `full-node-test-v22.log` · `fails-v221.json` · `fails-v22.json` · `fails-v221-impl-log.json`
  — 전체 `node --test` 독립 재실행(1264 / 1206 pass / 56 fail / 2 skip, 실패 이름 집합 v2.2·구현 로그와 차집합 0).
- `results/d03-v221-product-test.log` — 신규 제품 회귀시험 `test/d03-v221-structural-correction.test.ts` **41/41 PASS**.
- `results/harness-v221-run.json` · `harness-run.log` — `harness-v41` 격리 사본 재실행(116행, `evidenceValid:true`, 구현 결과와 행 diff 0,
  v2.2 대비 4행 관측 변화·상태 동일).
- `results/pos-controls.json` · `ce14-matrix.json` (+ `.log`) — 양성 대조군(8문서·10행 realPass true, 변형 11/11 FAIL),
  CE-14 행렬 6/6 `invarianceHolds:true`(구현 결과와 내용 동일, distPath 문자열만 다름).
- `results/adv30-mine-v21/v22/v221.json` (+ `.log`) — 구현 재구성 30건의 3판본 독립 재실행(11/16/30, 구현 결과와 diff 0).
- `SHA256SUMS.txt` — 이 폴더 결과물 해시(이 파일 자신 제외).

## 주요 판정 요약

- 내 반례 38건 중 v2.2.1 FAIL 3건: **IND-02**(J1 통화 경계 정규식 결함), **IND-20**(J5 인용 선행 시 철회 사유 소실),
  **IND-36**(일반공모 표 머리글 라벨이 대상자 이름으로 잔존 — v2.2 에서도 실패한 잔존).
- v2.2 대비 교정 확인(내 반례, v2.2 FAIL→v2.2.1 PASS): IND-01·03·05·08·11·12·15·16·21·22·23·24·25·27·31·32·33·37·38 (19건).
- 자세한 재현 입력→실제→기대→파일:줄은 `../../11-D03-V221-INDEPENDENT-REVIEW.md` §8 참조.
