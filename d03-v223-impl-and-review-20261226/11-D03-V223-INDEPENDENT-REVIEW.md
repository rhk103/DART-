# D-03 v2.2.3 독립 적대 재검수 보고서

- **작성일**: 2026-12-26 (KST)
- **검수자**: 구현 담당자(`🛠️-d-03-v2-2-3-격리-보완-구현`)와 분리된 독립 적대 재검수(별도 컨텍스트 · 별도 격리 사본 · 별도 빌드)
- **대상 산출물**: `downloads/dart-main-d03-v223-impl-20261226/` (`00`~`04`, `MANIFEST.md` 524파일, `SHA256SUMS.txt`, `changed-files.txt`, `patched/`, `diffs/`, `logs/`, `results/`, `tests/v223-enhanced-eval/`)
- **비교 기준**(불변, 내가 직접 재계산):
  - v2.2.2 `downloads/dart-main-d03-v222-impl-20261226/` — dist `c9a3fc81…27c5`, `MANIFEST.md` 508/508, `FINAL-MANIFEST-V222.md` 55/55
  - v2.2.1 `downloads/dart-main-d03-v221-impl-20261225/` — dist `822f2757…7621`, `MANIFEST.md` 495/495
  - v2.2 `downloads/dart-main-d03-v22-impl-20261225/` — `MANIFEST.md` 27/27
  - `harness-v41` `results/EXPECTATIONS.v41.json` `418df5a7…0a563` · `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`
- **승인 근거**: `#167938` (v2.2.3 격리 구조 교정 L1~L5) · 본 검수 브리프 `handoffs/🔍-d-03-v2-2-3-독립-적대-재검수/plan.md`
- **검수 작업 폴더**: `/workspace/.tmp/d03_v223_indrev/` — 브리프에 따라 핵심 명령·수치·증거를 `tests/indrev-v223-adv/` 에 영구 보존한 뒤 **삭제 완료**. 영구 보존 폴더는 `downloads/dart-main-d03-v223-impl-20261226/tests/indrev-v223-adv/`.

---

## 0. 판정

> ## **CONDITIONAL PASS**
>
> - **BLOCKER: 0건** — 무결성 524/524 SHA256 일치, diff 재적용 바이트 일치(8 src +503/−194 · test +344), 불변 기준선 4종 일치,
>   하드코딩 코드줄 0, 내 격리 빌드 dist `b4cd459b…b3d4f` 재현, `tsc`·`build` exit 0, 제품 회귀 37/37·37/37·41/41·골든 14/14,
>   전체 시험 1264/1206/56/2(실패 이름 집합 차집합 0), 골든 스냅샷 불일치 8필드 동일, 2×2 교차검증 대각 PASS·비대각 FAIL,
>   원본 독립 38(38/38)·적대 41(40P/1F, 남은 1건 IND222-41 지연)·adv30(30/30)·강화 42(42/42), harness 116행 0 diff,
>   양성 대조군·CE-14·33코호트(`408fd34a…` 바이트 동일)·변이 6/6 검출 — 구현 보고와 1:1 일치. 실측 코퍼스(33·116·63)에서 v2.2.2→v2.2.3 **변화 0**.
> - **MAJOR: 3건** — 모두 **합성 경계 입력에서 재현된 L1 코드 경로의 결함**이며, 실측 코퍼스(33·116·63)에서는 발생 없음.
>   1. **REV223-M01 (IND223-06, 신규 회귀)** 정정 후 금액의 원문 위치를 `currencyScopeText.indexOf(afterText)` **첫 매치**로 찾는다 —
>      같은 금액 문자열이 앞선 타 사건(DR) 절에 USD·환율과 함께 있으면 그 절로 재결합해 **2,000,000,000,000 → 3,019,800,000,000,000 (×1,509.9)**.
>      **v2.2.2 PASS(금액 보존)→v2.2.3 FAIL(금액 오환산)**. EXT-V222-02 교정이 새 위치 선택 결함을 만들었다.
>   2. **REV223-M02 (IND223-05, 잔존 우회)** `isForeignEventSectionHeading` 이 표제 **어미**(`…발행 결정`·`…결정`·`…투자 등`)에만 걸린다 —
>      `2. 증권예탁증권(DR) 발행`(결정 없음) 절은 타 사건으로 인식되지 않고, 같은 역할 라벨(`사채의 권면총액 (원)`)·같은 금액이 DR 절과 호스트 절에
>      함께 있으면 `attributed.find(value===distinct[0])` 이 **문서 첫 매치(DR 절)** 를 원천으로 골라 **260,000,000,000 → 392,574,000,000,000**. v2.2.1·v2.2.2·v2.2.3 모두 FAIL.
>   3. **REV223-M03 (IND223-08, 신규 코드)** IND-09 독립 보강 정규식이 `교환대상 사채의 권면총액 (원)` 같은 **타 사건 절 라벨을 부분 매치**로 보강으로 인정해,
>      정정 표식 없는 표지 금액 경합(260B·250B)을 null 대신 **260,000,000,000 으로 확정**한다(타 사건 출처 검증 없음).
> - **MINOR: 6건** —
>   ① **REV223-m01 (IND223-18)** M05 잔존: 문서 회차(`issueRound`)가 없으면 `roundMatchesDocument` 가 null(적격)을 돌려 미상환 표 제1회 5,000 이
>      본 사채 평문 12,000 을 덮는다(v2.2.1 PASS→v2.2.2 FAIL→v2.2.3 **미해소**).
>   ② **REV223-m02 (IND223-22·23)** 회차 라벨 없는 두 적격 행이 `roundKey=null` 로 "같은 회차 중복" 처리되어 **행 순서 의존**(1,000,000 ↔ 2,000,000). v2.2.1~ 동일(신규 아님).
>   ③ **REV223-m03** 구현 저장본 `results/v223eval-on-v222.json`·`v223eval-on-v221.json`·`transitions-*.json`·`03` 문서 수치가 **최종 V223-31 케이스 이전 실행본**이다
>      (FAIL 26/67 vs 재실행 27/68 · PASS→PASS 96/144 vs 95/143 · FAIL→FAIL 17 vs 18). 결론 방향 불변.
>   ④ **REV223-m04** 강화 평가기 `V223-46/47` 의 대상자 객체 기대 `investmentAmount 990,000,000` 이 문서 기재 `99,000,000,000` 과 다르다
>      (합성 문서 조달금액이 10억으로 파싱돼 단가 재계산 휴리스틱이 명시 납입금액을 덮음) — EXT-V222-08 객체 검증이 문서 금액 보존은 실제로 검증하지 못한다.
>   ⑤ **REV223-m05** `04-ERRATA` #4 수치 일부 부정확: v2.2.2 제품 시험 실행 K1 **17**건(문서 14) · 정적 `test(` **35**개(문서 34). 37건·K2 5·K3 4·K4 11 은 맞음.
>   ⑥ **REV223-m06** 표지 환율과 절 환율이 서로 다른 서식에서 v2.2.2 는 절 환율(1,400)로 환산(2.1T)했으나 v2.2.3 은 표지∪절 **환율 경합**으로 미환산(1.5B USD·fx null).
>      문서화된 규칙대로이나(IND223-14) 표지에 타 통화 환율을 병기하는 서식에서 정상 환산 손실 가능.
> - **INFO: 13건** (§8).
> - **신규 독립 적대 반례 40건**(`tests/indrev-v223-adv/`): v2.2.3 **34 PASS / 6 FAIL** · v2.2.2 **19 PASS / 21 FAIL** · v2.2.1 **14 PASS / 26 FAIL**.
>   전이(221→222→223): P→P→P 10 · F→F→P 13 · F→P→P 8 · P→F→P 3 · **P→F→F 1(IND223-18)** · **F→P→F 1(IND223-06, 신규 회귀)** · F→F→F 4(05·08·22·23).
> - **조건**: MAJOR 3건(특히 **M01 금액 1,509.9배 오환산 회귀**, M02·M03 잘못된 통화/금액 확정)을 해소하거나 범위 외로 승인하지 않으면 v2.2.3 을 `#167938` 완료로 볼 수 없다.
>   M01 은 "정정 후 금액의 원문 위치를 문서에서 다시 찾지 말 것(정정표 셀 위치 또는 동일 위치 재결합)"이 핵심이다.
> - **판정 원칙 구분**: 실문서 경로 확인(§3 · §4)은 33코호트·골든 63건·하네스 116행의 직접 재실행으로, 적대 반례(§5)는 내가 작성한 합성 입력 40건으로 확인한 것을 분리해 적었다.

---

## 1. 검수 방법과 격리

- 기존 v2.2.3 산출물은 **읽기 전용**으로만 사용했고, v2.2.3 폴더에는 신규 파일(`11-D03-V223-INDEPENDENT-REVIEW.md`, `FINAL-MANIFEST-V223.md`, `tests/indrev-v223-adv/**`)만 썼다. 작업 후 기존 `MANIFEST.md` 재검증은 **524/524 일치**.
- 격리 사본 `/workspace/.tmp/d03_v223_indrev/`: 원본 `/workspace/dart`(HEAD `2d06f523…`, `.git`·`node_modules`·`reports`·`exports` 제외 복사, `node_modules` 심볼릭 링크)에 각 판본의 `patched/src`·`patched/test` 를 덮어쓰고(`dart`=v2.2.3, `dart-v222`=v2.2.2, `dart-v221`=v2.2.1) **내가 직접** `npx tsc -p tsconfig.json --noEmit`(3판본 모두 exit 0, 0바이트 진단) · `node ./build.mjs`(exit 0)를 실행했다.
  - 내 빌드 dist: v2.2.3 `b4cd459b8579b59d8654e930444022b39a5c1a6763c26fa63b6588cc2dfb3d4f` · v2.2.2 `c9a3fc818f4e6b43385a239fa4831b810a7faba8412c4cecf91ad83ec0bd27c5` · v2.2.1 `822f2757d088bfb2b322983ce3d415e800912b337243c4cc97a93790c54c7621` — 보고·`MANIFEST.md`·`results/dist-sha256.txt` 와 모두 일치.
- 하네스 `harness-v41` 은 원본 폴더에서 실행하지 않고 통째 복사(`/workspace/.tmp/d03_v223_indrev/harness`)에서 실행했다. `EXPECTATIONS.v41.json` 은 원본 경로를 읽기 전용으로 전달했고 실행 전후 sha256 동일(`418df5a7…0a563`). 거기서 복사한 probe 2종(`v41-positive-controls`·`v2-e02-ce14-contrast-matrix`)은 IMMUTABLE dist 경로만 내 v2.2.3 빌드로 치환해 실행했다.
- 변이 시험은 **원본 폴더를 건드리지 않고** 내 임시 사본에서만 변이·빌드·복구했다(구현자의 `mutation-check.mjs` 는 `/workspace/downloads/.../patched/src` 를 직접 변이·복원하도록 작성돼 있어 그대로 실행하지 않았다 — INFO i11).
- 실행 환경: Node v22.14.0 (`/workspace/.tools/node22/bin`), 로컬 PostgreSQL 없음(운영 DB 미접속).
- 영구 보존: 독립 반례·실행기·결과·로그·도구 전부 `tests/indrev-v223-adv/` 에 남겼고, 임시 폴더는 삭제했다(§10).

---

## 2. 무결성·불변 대조 (전부 직접 계산)

| # | 대조 항목 | 결과 |
|---|---|---|
| 2-1 | v2.2.3 `MANIFEST.md` 전수 sha256·크기 | **524/524 일치, mismatch 0, missing 0**. on-disk 526파일 중 미기재 1개는 `SHA256SUMS.txt`. `sha256sum -c SHA256SUMS.txt` exit 0(524행). (`results/manifest-check-v223.json`) |
| 2-2 | v2.2.2 `patched/` 사본 + `diffs/v222-to-v223.diff` `git apply` | `--check` OK, 적용 후 `patched/src` 와 **바이트 일치**(`diff -rq` exit 0). `--stat` = 8 files, +503/−194 |
| 2-3 | v2.2.2 `patched/` 사본 + `diffs/v222-to-v223-test.diff` `git apply` | 적용 후 `patched/test` 와 **바이트 일치**. 신규 시험 1파일 `test/d03-v223-structural-correction.test.ts` +344줄 |
| 2-4 | v2.2.2 `MANIFEST.md` · v2.2.1 `MANIFEST.md` · v2.2 `MANIFEST.md` · `FINAL-MANIFEST-V222.md` | **508/508 · 495/495 · 27/27 · 55/55** 일치 (mismatch 0, missing 0) |
| 2-5 | `EXPECTATIONS.v41.json` · 골든 기대 `expectations.json` · `structured-snapshot.json` · `/workspace/dart HEAD` | `418df5a7…0a563` · `b7e1c4ba…ac424` · `a297d768…ba8` · `2d06f5234018261301610ca72474a69fda299223` — **전부 불변**(git status `?? BLOCKED.md` / `?? reports/` 만) |
| 2-6 | 하드코딩 전수 스캔 (추가 diff 줄) | src 추가 503줄(비주석 코드 383줄): 14자리 접수번호 0 · 회사명 0 · 큰 금액 리터럴 0. 숫자 리터럴은 임계·정규식만(`100..5_000_000`, `0.01`, `0.005`, 4자리 회차 판별 `length===4`). test 추가 344줄: 14자리 접수번호 0 |
| 2-7 | 승인 제외 범위 / 공개 표면 | 추가 줄에 `issuanceResult`·`invariants`·`service.ts`·`telegram`·`render(` **0건**. 변경 8파일 전부 `dart-bot/` 추출 계층. 공개 export 표면 v2.2.2·v2.2.3 모두 **75개 동일**(`resolveMergerAdjustment` 는 dist export 아님). `capital-actions.ts:extractCorporateAction`(원장 소비 경로) 변경 0 |
| 2-8 | 빌드 산출물 | 내 격리 빌드 3판본 dist sha256 이 문서값과 **모두 일치**, `tsc` 3판본 exit 0(0바이트), build exit 0 |

---

## 3. 독립 재실행 결과

### 3-1. 빌드·전체 시험·제품 회귀 (내 격리 빌드 v2.2.3)

| 시험 | 결과 |
|---|---|
| `npx tsc -p tsconfig.json --noEmit` | **exit 0**, 진단 0 (`results/tsc-dart.log` 0바이트) |
| `node ./build.mjs` | **exit 0**, dist sha `b4cd459b…b3d4f` |
| 전체 `NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs` | **1,264 tests · 1,206 pass · 56 fail · 2 skip** — 구현 보고와 일치 |
| 실패 56건 이름 집합 | 내 실행 ↔ 구현 `logs/full-node-test.log` ↔ v2.2.2 구현 로그 **차집합 0**(`results/fails-mine.json`) |
| 골든 스냅샷 불일치 | **정확히 8필드**(v2.2.2·구현 로그와 동일 목록): `20260513000874` recipientDetails·recipientTableRejected·subscribers·withdrawalReason, `20260323001726` withdrawalReason, `20261202000387`·`20261202000394` correctionTableItems, `20261202000349` withdrawalReason. 재캡처 없음 |
| 신규 제품 회귀 `test/d03-v223-structural-correction.test.ts` | **37/37 PASS** |
| v2.2.2 제품 회귀 `test/d03-v222-structural-correction.test.ts` | **37/37 PASS** |
| v2.2.1 제품 회귀 `test/d03-v221-structural-correction.test.ts` | **41/41 PASS** |
| `test/dart-golden.test.mjs` | **14/14 PASS (diff 0)** |

### 3-2. 2×2 교차검증 — {v2.2.2, v2.2.3 제품} × {기존 강화 평가기(v2.2.2), 신규 강화 평가기(v2.2.3)}

| 제품 \ 평가기 | 기존 강화 평가기(v2.2.2, 원본 무수정) | 신규 강화 평가기(v2.2.3) |
|---|---|---|
| **v2.2.2 dist** (`c9a3fc81…`) | **exit 0 PASS** — legacy 38/38 · 강화 38/38 · enhanced 42/42 · 관측 3 | **exit 1 FAIL** — pass **143** / **fail 27** / obs 5 / invalid 0 · deferred 1(IND222-41) |
| **v2.2.3 dist** (`b4cd459b…`) | **exit 0 PASS** — legacy 38/38 · 강화 38/38 · enhanced 42/42 · 관측 3 | **exit 0 PASS** — pass 170 / fail 0 / obs 5 / invalid 0 · **deferred 1**(IND222-41, 별도 승인) |

- 내 v2.2.3-on-v2.2.3 결과 ↔ 구현 저장본 `results/v223eval-on-v223.json`: **176건 상태 전부 동일(0 diff)** — 50 V223(관측 2) + enhanced222 42(관측 3) + adv222 40 + legacy38 38 = 170 PASS. kind 분리: positivePass 107 · mixedPass 61 · negativeOnlyPass 2(양성 미산입) · 관측 5 · deferred 1.
- **구현 저장본의 v2.2.2·v2.2.1 결과와 차이 1건**: 내가 같은 평가기(`v223-cases.mjs` 최종본)·같은 dist 로 재실행하면 v2.2.2-on-v2.2.2 가 **FAIL 27**(V223 18 FAIL), v2.2.1 이 **FAIL 68** 이다. 구현 저장본은 26/67 이며 두 파일의 V223-31 레코드 `goal` 문구가 최종 케이스 파일과 다르다(구 케이스 시점 실행본). 최종 케이스로 재실행하면 V223-31 은 v2.2.2·v2.2.1 에서도 FAIL(새 EXT-V222-17 검출) — **결론 방향 불변**, 문서·저장 수치만 1건 stale(`results/producer-discrepancy.json`, REV223-m03).
- 평가기 자기 검증: `selftest-detection.mjs` **23/23 ALL OK** · `fail-injection.mjs` **7/7 ALL OK**(종료 코드 0/1/2 · 빈 스위트 2 · ID 누락 2 · 잘못된 dist 2).
- v2.2.3 기준 전이(내 재실행): v2.2.2→v2.2.3 PASS→PASS 143 · **FAIL→PASS 27** · PASS→FAIL **0** · 관측 5 · FAIL→FAIL(deferred) 1(IND222-41). v2.2.1→v2.2.2: PASS→FAIL 회귀 7(`IND222-05·07·28·29`, `V223-03·04·19`) — v2.2.3 에서 모두 해소. (`results/transitions-mine.json`)

### 3-3. 원본 독립 38건 · 적대 41건 · adv30 · 강화 42건 (원본 무수정)

| 세트 | v2.2.3 | v2.2.2 | v2.2.1 | 구현 결과 파일과 대조 |
|---|---|---|---|---|
| 원본 독립 38건(`indrev-v221-adv`) | **38/38** | — | 35/38(IND-02·20·36) | 상태 일치 |
| 원본 적대 41건(`indrev-v222-adv`) | **40P/1F**(IND222-41) | 31P/10F | 23P/18F | 상태·fails **동일** |
| 재구성 적대 30건(`adv30-reconstructed`) | **30/30** | — | — | 내용 동일 |
| v2.2.2 강화 평가기(42+38, 원본 수정 없음) on v2.2.3 | **exit 0** — legacy 38/38 · enhanced 42/42 · 관측 3 | — | — | 일치 |

### 3-4. `harness-v41` · 양성 대조군 · CE-14 (내 격리 사본)

- harness: exit 0 · **116행** · `evidenceValid:true` · `shapeErrors 0` · `inputShaMismatchRows []` · `parseTwiceEqual true`. 내 실행 ↔ 구현 `results/harness-v223-run.json` **행 0 diff** ↔ v2.2.2 실행 116행 **행 0 diff**. `EXPECTATIONS.v41.json` 실행 전후 해시 동일.
- 양성 대조군: `realPass:true`(8문서 10행) · 변형 **11/11 FAIL** — 구현 `results/pos-controls-v223.json` 과 내용 동일(distPath 제외).
- CE-14 행렬: `matrixMatches` 6/6 · `matrixFailures []` · `invarianceHolds:true` · `invarianceChecksPass:false`(플래그 의미는 `04` §6 — 모순 아님, `invarianceCheckCount 9`) — 구현 결과와 동일.

### 3-5. 33코호트 독립 재파싱 (v2.2.3 빌드, 33/33 오류 0)

- 내 v2.2.3 재파싱 산출 `cohort-mine-v223.jsonl` sha256 **`408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5`** — 구현 `results/cohort33-v223-full.jsonl` 과 **바이트 동일**, v2.2.2 산출과도 동일 → v2.2.2→v2.2.3 **0필드 변화**.

### 3-6. 변이 시험 6/6 독립 재확인(내 임시 사본에서만 변이)

| 변이 | 무력화 지점 | 기대 FAIL | 내 재확인 |
|---|---|---|---|
| M1 | 열형 회차 적격성 + 첫 값 자동 확정 | V223-19·20 | **검출**(19·20, +25) |
| M2 | 병합 속성 없이 칸 수만으로 병합 추정 | V223-31 | **검출**(31) |
| M3 | 철회 호스트 사건 유형(ownTitle) | V223-35·36 | **검출**(35·36, +40-1999·2000·2001) |
| M4 | 표 데이터 행을 번호 절 경계로 오인 | V223-03 | **검출**(03) |
| M5 | 권면총액 역할·사건 귀속 제거 | V223-02 | **검출**(02) |
| M6 | 정정 후 FX 재검증 생략 | V223-08 | **검출**(08) |

복구 후 내 빌드 dist sha `b4cd459b…` 일치. 구현 `results/mutation-check.json`(6/6 · restored sha 일치)와 같은 결과. (`results/mutation-recheck.json` · `mut-*.json`)

---

## 4. L1~L5 코드·구조 심층 감사 (내 재실행 + 반례 기준)

### L1 — 금액 후보·원천 위치·통화·환율 (`funding.ts` · `tables.ts` · `structured-align.ts` · `dart-client.ts`) — **부분(MAJOR M01·M02·M03)**

- **확인된 교정(내 반례로 검증)**:
  - M01 `rightsIssuePurpose` 후보에 실제 원천 index·role 동반(`funding.ts:214-268`) → IND223-01 PASS(v2.2.1·v2.2.2 FAIL→v2.2.3 PASS). 앞선 DR 절 문구가 원화 목적표 금액을 환산하지 않는다.
  - M02 `roleHead`·`foreignEvent` (`funding.ts:360-391`) — `교환대상 사채의 권면총액` 같은 수식형 라벨(역할 머리 아님) 배제 + `2. 증권예탁증권(DR) 발행 결정` 절(어미 `…결정`)을 타 사건으로 인식 → IND223-02 PASS(F→P). **그러나 아래 M02 우회 잔존**.
  - M03 `isSectionBoundaryLine`(`funding.ts:63-69`) — 셀이 2개 이상인 표 데이터 행은 경계 아님 → IND223-03 PASS(v2.2.2 회귀→v2.2.3 해소).
  - M04 `bindFundingCurrency`(`funding.ts:667-780`) — 호스트 사건 절의 통화 선언에 표지(preamble) 기준환율 결합(`!originSection.foreignEvent` 일 때만) → IND223-04 PASS(v2.2.2 회귀→해소).
  - EXT-V222-01 `acodeValueEntries`(`tables.ts:247-260`) + `acodeOriginIndex`(`funding.ts:626-656`) → IND223-11 PASS(F→P); 정상 환산 IND223-12 PASS vs v2.2.1.
  - EXT-V222-02 정정 후 재결합(`funding.ts:815-830`) — 대조군 IND223-07 PASS(v2.2.2 FAIL→PASS, USD·1509.9·외화원금 잔존 해소). **그러나 아래 M01 신규 회귀**.
  - EXT-V222-03 `structured-align.ts:296-306` — `currencyBinding.note === "bound" && !conflict` 일 때만 `boundForeignFunding` 보호. 코드 경로상 non-bound 상태는 exchangeRate·foreignAmount 가 null 이라 제거 전후 관측 차이는 없음(하드닝). `alignStructuredFields` 호출부는 단일(`dart-client.ts:1867`)이며 `currencyBinding` 을 항상 넘긴다.
  - EXT-V222-18 단위 변수 분리·원화 환산 중복 방지: IND223-13 PASS · IND223-15 PASS.
  - IND-09 순서 의존 제거(`funding.ts:474-492`): 보강 없음 IND223-10 PASS(null) · 호스트 보강 IND223-09 PASS(260B). **그러나 아래 M03**.

### L2 — 전환가격·주식수·회차 적격성 (`conversion.ts` · `structured-readers.ts`) — **부분(MINOR m01·m02)**

- M05: 열형 후보 `{value, round}` + `roundMatchesDocument` 필터(`conversion.ts:155-198`), 복수 적격은 미채택 → IND223-16(12,000 보존) PASS(v2.2.2 회귀→해소) · IND223-17(제2회 10,000) PASS(F→P). **그러나 문서 회차 미상(MINOR m01)**.
- EXT-V222-06/17: `lastConsistentBondRowTerms`(`structured-readers.ts:1980-2082`) — `matched` 수집 · docRound 불일치 행 탈락 · 실제 ROWSPAN/COLSPAN 속성(+앞 행 ROWSPAN 잔량)으로만 병합 판정 · 같은 회차 중복은 마지막 행. 내 반례: IND223-19(속성 없는 셀 태그 누락 → null) · 20(ROWSPAN 유일 쌍 → 1,000,000) · 21(COLSPAN → 1,000,000) · 24(다른 회차 행 탈락) · 25(같은 회차 정정 전·후 → 뒤 행) 모두 PASS. **그러나 라벨 없는 행 순서 의존(MINOR m02)**.
- `resolveRoundIdentity` 의 4자리 연도 배제·상세 회차 보존 확인. `pendingRowspan` 은 표(`</TABLE>`)마다 초기화됨을 코드로 확인.

### L3 — 철회 서식·대상 사건 분리·인용 복귀 계약 (`document-attribution.ts`) — **통과**

- `findOwnTitle(lines, hostEventType)`(`:304-322`) 호출부(`:755`)가 `withdrawalForm ? "mixed" : debtFormDeclared ? "bond" : "share"` — 철회 대상 사건 파생이 사채·신주인수권부사채·교환사채 전부 `bond` 로 이어짐(IND223-26 BW 철회 PASS, v2.2.2 FAIL→PASS).
- `numberedSectionLabel` 콜론 분리(`:426`) — 전각 콜론 `：` 포함 IND223-27 PASS · 라벨과 사유가 다른 줄인 IND223-28 PASS(둘 다 v2.2.2 FAIL→PASS).
- `citationReturnSectionLabel`(`:463-476`) 로 `findCitationSpanEnd` 와 `findZ90UReturnLine` 이 같은 복귀 계약 — 인용 2,001행 상한 뒤 같은 줄 콜론 문단 IND223-30 PASS(v2.2.2 FAIL→PASS). 피인용 문서가 철회 문서인 경우 IND223-29 PASS(R3 비활성·현재 사유만). 인용 안 번호 절 뒤 호스트 사유 IND223-31 PASS(v2.2.1 FAIL→PASS).
- `citedIsWithdrawal` 이 호출부에서 `/(?:철회|취소)/.test(lines[i].text)`(인용 표제 줄)로 넘어가 `findCitationSpanEnd` 의 `citedTitleText` 판정과 같은 입력임을 코드로 확인.

### L4 — 합병보정 판정 (`capital-actions.ts` · `dart-client.ts`) — **통과(경계 외 별도 승인 후보 유지)**

- `resolveMergerAdjustment(rows, roundKey)`(`capital-actions.ts:159-180`) 로 파서 내부 판정 단일화 — 같은 후보 집합 → 같은 판정. `dart-client.ts:3014-3025` 호출 교체. 내 반례: 경합 90/200 IND223-32·33(순서 반전 포함) → postMerger null·conv 10,000 PASS; 상세 회차 317-1 IND223-34(20,001 적용) · 318-1 IND223-35(30,001 적용) PASS; 동일 중복 IND223-36(200 적용) PASS; 하한 미달 IND223-37(미적용) PASS.
- 공개 `mergerAdjustment.rows`·원장 `extractCorporateAction` 변경 0(§2-7). `results/l4-merger-reproduction.json` 의 원장 경로 격리 재현은 구현자 실행본이며 나는 다시 돌리지 않았다(§8-4). IND222-41(미적용인데 공개 rows 1행)은 지연 FAIL 로 남아 있음(정직하게 분리 표시, 종료 코드 미포함).

### L5 — 코호트·문서 정정 부록·대상자 객체

- **원문 재확인(내 독립 스크립트, 로컬 zip cp949 디코드 — `results/l5-verify-mine.json`)**:
  - `bondName` 7문서: 자기사채 취득 라벨 5종(`취득 대상 사채`·`만기전 취득`·`취득 후 사채의 권면`·`매각 대상 사채`·`만기전취득사유`) **각 0건** ✓ (명칭 실재·취득 절 부재 → "원문 명칭 존재 · 객체 귀속 미확정" 재분류 타당).
  - `20261105000517`: 94,187행 · `지급보증`+`%` 같은 줄 **0** · `50% 이내` **0** · `50%` 16행 · 패턴 `(\d+)%\s*(?:를|을)?\s*초과하지\s*않` **2행**(1-indexed 32,553·55,532 = 0-indexed 32,552·55,531, `지분율이 50%를 초과하지 않지만 …`) ✓ → `04` §7 근거 정정이 정확.
  - `20201014000275`: `합병 전 제1회, 제2회, 제3회차 … 합병 후 제4회, 제5회, 제6회차로 회차가 변경` 6행 · `제3회차 무기명 무보증 공모 전환사채 발행의 건` 5행(정정 2행 포함) · 표제 `증권신고서(채무증권)` ✓ → 역할 대조 타당.
  - `treasury-bond.ts:109` `treasuryBondAcquisition = { issueRound, bondName: exactIssuanceName, … }` · `:786-801` 게이트 닫힘 시 `issueRound`·`bondName` 은 남기는 유령 객체 ✓.
- **EXT-V222-08 대상자 객체**: 독립 IND223-38/39/40(일관 문서: 조달 100,000,000,000 · 대상자 99,000,000주/99,000,000,000원) PASS — 문서의 이름·주식수·납입금액 객체 보존 확인. 다만 구현자 V223-46/47 기대 금액은 990,000,000 으로 문서 기재와 다르다(REV223-m04).
- **`04-ERRATA-V222-REPORTS.md` 9항목 대조**: #1 ✓(`README L35 MAJOR 6` vs 리뷰 M01~M07·FINAL L91 `MAJOR 7`) · #2 ✓(`indrev-v222-adv/SHA256SUMS.txt` 39행) · #3 ✓(ID 대소문자 혼용) · **#4 부분**(실행 37건·K2 5·K3 4·K4 11 은 맞으나 K1 실행 **17**건·정적 `test(` **35**개) · #5 ✓(v2.2 MANIFEST 27레코드) · #6 ✓(probe L156~157 플래그 정의) · #7 ✓ · #8 ✓ · #9 ✓.

---

## 5. 독립 신규 적대 반례 40건 — 전부 내가 작성·실행 (`tests/indrev-v223-adv/`)

- 스크립트: `adv-v223-cases.mjs`(40건) · `adv-v223-evaluate.mjs` · `run-adv-v223.mjs`; 결과 `results/adv-indrev-v223.json` · `adv-indrev-v222.json` · `adv-indrev-v221.json`.
- 집계: **v2.2.3 34 PASS / 6 FAIL / 0 invalid** · **v2.2.2 19 PASS / 21 FAIL** · **v2.2.1 14 PASS / 26 FAIL**.
  - 전이(221→222→223): P→P→P **10**(12·20·21·24·25·29·34·35·36·37) · F→F→P **13**(01·02·07·09·10·11·14·17·19·26·27·28·30) ·
    F→P→P **8**(13·15·31·32·33·38·39·40) · P→F→P **3**(03·04·16) · **P→F→F 1**(18) · **F→P→F 1**(06, 신규 회귀) · **F→F→F 4**(05·08·22·23).

| ID | 영역 | 겨냥 | 221→222→**223** | v2.2.3 실측 (FAIL 은 기대 대비) |
|---|---|---|---|---|
| IND223-01 | L1-purpose-origin | 앞선 DR 절 '자금조달의 목적' 문구+USD → 원화 목적표 | F→F→**P** | 5,000,000,000 KRW |
| IND223-02 | L1-bond-role | DR 절 `교환대상 사채의 권면총액`+USD, 호스트 동일 금액 | F→F→**P** | 260,000,000,000 KRW |
| IND223-03 | L1-section-boundary | 번호 붙은 금액 행이 절 경계로 오인(회귀) | P→F→**P** | 2,264,850,000,000 USD·1509.9 |
| IND223-04 | L1-cover-rate | 표지 환율 + 절 안 통화 선언(회귀) | P→F→**P** | 2,264,850,000,000 USD·1509.9 |
| IND223-05 | L1-foreign-heading-bypass | **타 사건 표제 `…(DR) 발행`(결정 없음) 우회** | F→F→**F** | **392,574,000,000,000 USD·1509.9** (기대 260B KRW) — M02 |
| IND223-06 | L1-correction-first-match | **정정 재결합 `indexOf` 첫 매치 = 앞선 DR 절** | F→P→**F** | **3,019,800,000,000,000 USD·1509.9** (기대 2T KRW) — **회귀** M01 |
| IND223-07 | L1-correction-first-match | 대조군(06): DR 절 없음 | F→F→**P** | 2,000,000,000,000 KRW (외화 속성 해제) |
| IND223-08 | L1-ind09-corroborator | **IND-09 보강이 타 사건 `교환대상 사채의 권면총액` 부분 매치** | F→F→**F** | **260,000,000,000** (기대 null) — M03 |
| IND223-09 | L1-ind09-corroborator | 대조군(08): 호스트 권면총액 보강 | F→F→**P** | 260,000,000,000 KRW |
| IND223-10 | L1-ind09 | 보강 없는 두 표지 금액 → 경합 null | F→F→**P** | funding null |
| IND223-11 | L1-acode-origin | ACODE DNM_SUM + 앞선 DR 절 동일 금액 USD | F→F→**P** | 149,000,000,000 KRW |
| IND223-12 | L1-acode-origin | ACODE 정상 USD 환산(양성) | P→P→**P** | 2,264,850,000,000 USD |
| IND223-13 | L1-converted | `(원화 환산)`+외화금액 — 중복 환산 금지 | F→P→**P** | 2,264,850,000,000 USD·외화 1.5B |
| IND223-14 | L1-rate-conflict | 표지 1,509.90 + 절 1,400.00 서로 다름 | F→F→**P** | 1,500,000,000 USD·fx null(경합→미환산) — m06 |
| IND223-15 | L1-declaration-conflict | USD+KRW 선언 경합 | F→P→**P** | 1,500,000,000 KRW |
| IND223-16 | L2-columnar-round | 미상환 표 제1회 5,000 vs 평문 12,000(제10회) | P→F→**P** | conv 12,000 |
| IND223-17 | L2-columnar-round | 두 회차 상충, 문서 제2회 | F→F→**P** | conv 10,000 |
| IND223-18 | L2-columnar-round | **문서 회차 없음 → 과거 표가 평문 덮음** | P→F→**F** | **conv 5,000** (기대 12,000) — m01 |
| IND223-19 | L2-merge-attr | 속성 없는 셀 태그 누락 → 병합 추정 금지 | F→F→**P** | conv 10,000 · shares null |
| IND223-20 | L2-merge-attr | ROWSPAN 유일 쌍(양성) | P→P→**P** | shares 1,000,000 |
| IND223-21 | L2-merge-attr | COLSPAN 밀림(양성) | P→P→**P** | shares 1,000,000 |
| IND223-22 | L2-unlabeled-round | **회차 라벨 없는 두 행 → 마지막 행 채택** | F→F→**F** | **shares 1,000,000** (기대 null) — m02 |
| IND223-23 | L2-unlabeled-round | **IND223-22 행 순서 반전** | F→F→**F** | **shares 2,000,000** (기대 null · 순서 의존) — m02 |
| IND223-24 | L2-bond-row-round | 문서 제10회, 제11회 행 탈락 | P→P→**P** | conv 10,000 · shares 1,000,000 |
| IND223-25 | L2-bond-row-round | 같은 회차 정정 전·후 → 뒤 행 | P→P→**P** | conv 10,000 · shares 1,000,000 |
| IND223-26 | L3-withdrawal | 신주인수권부사채 철회 + 표 행 `3. 철회 사유` | F→F→**P** | 사유 보존(과거 사유 배제) |
| IND223-27 | L3-withdrawal | 전각 콜론 `3. 철회 사유 ： 사유` | F→F→**P** | 사유 보존 |
| IND223-28 | L3-withdrawal | 라벨 줄 + 다음 줄 사유 | F→F→**P** | 사유 보존 |
| IND223-29 | L3-withdrawal | 피인용 문서도 철회 문서 | P→P→**P** | 현재 사유만 |
| IND223-30 | L3-citation-length | 인용 2,001행 + 콜론 문단 | F→F→**P** | 사유 보존 |
| IND223-31 | L3-withdrawal | 과거 인용 안 번호 절 뒤 호스트 사유 | F→P→**P** | 사유 보존 |
| IND223-32 | L4-merger | 같은 회차 경합 90 vs 200 | F→P→**P** | postMerger null · conv 10,000 |
| IND223-33 | L4-merger | 경합 순서 반전 | F→P→**P** | postMerger null · conv 10,000 |
| IND223-34 | L4-merger-detail | 상세 회차 317-1 | P→P→**P** | priceAfter 20,001 · conv 20,001 |
| IND223-35 | L4-merger-detail | 상세 회차 318-1 | P→P→**P** | priceAfter 30,001 · conv 30,001 |
| IND223-36 | L4-merger | 동일 중복 행 200 두 번 | P→P→**P** | priceAfter 200 · conv 200 |
| IND223-37 | L4-merger | priceBefore 99 하한 미달 | P→P→**P** | postMerger null |
| IND223-38 | L5-recipient-object | 오염 라벨 행 + 정상 행(문서 금액 99B) | F→P→**P** | `{가상투자조합, 99,000,000주, 99,000,000,000원}` |
| IND223-39 | L5-recipient-object | IND223-38 행 순서 반전 | F→P→**P** | 동일 객체 |
| IND223-40 | L5-recipient-object | 전 행 역할 라벨 → 대상자 0 | F→P→**P** | recipients [] |

---

## 6. 발견 사항 (재현 입력 → 실제 → 기대 → 파일:줄)

### BLOCKER — 없음

### MAJOR

#### REV223-M01 · L1 정정 FX 재결합이 정정 후 금액의 원문 위치를 `indexOf` 첫 매치로 찾아 앞선 타 사건(DR) 절의 USD·환율을 결합 — v2.2.2 대비 금액 오환산 회귀
- **위치**: `patched/src/dart-bot/parse/structured-fields/funding.ts:815-824` — `correctedOriginIndex = (() => { const afterText = correctedIssue?.afterText ?? ""; if (afterText.length >= 6) { const at = currencyScopeText.indexOf(afterText); if (at >= 0) return at; } return numberTokenIndex(currencyScopeText, correctedIssueAmount); })()` → `bindFundingCurrency(correctedOriginIndex, correctedIssueAmount)`.
- **입력/실제(v2.2.3)** — 내 반례 **IND223-06**: `[기재정정] 주요사항보고서(전환사채 발행 결정)` + 정정표 `사채의 권면총액 정정 전 1,500,000,000 → 정정 후 2,000,000,000,000` + 앞선 `2. 증권예탁증권(DR) 발행 결정` 절(`통화 : USD : US Dollar`, `기준환율등 1,509.90`, `참고금액 2,000,000,000,000`) + 호스트 `1. 사채의 종류`·`4. 자금조달의 목적`(2T).
  → `fundingAmount 3,019,800,000,000,000`, `currency "USD"`, `exchangeRate 1509.9`, `foreignAmount 2,000,000,000,000`.
  (v2.2.2: `fundingAmount 2,000,000,000,000` 보존, currency USD·fx 1509.9·foreign 1.5B 잔존 — 금액은 맞았음.)
- **기대**: `fundingAmount 2,000,000,000,000`, `currency "KRW"`, `exchangeRate null`, `foreignAmount null` — 대조군 **IND223-07**(DR 절 제거)은 v2.2.3 이 정확히 이 값.
- **원인**: 정정 후 금액의 위치를 문서 전문에서 **다시** 찾는다(첫 `indexOf`). 같은 숫자 문자열이 앞선 타 사건 절에 있으면 그 절이 원천이 되어 그 절의 통화 선언·환율로 재결합한다. v2.2.3 이 M02 에서 제거한 "같은 금액 첫 매치" 패턴이 정정 경로에 다시 들어왔다.
- **영향**: 합성 경계 입력. 실측 33코호트·골든·하네스 0변화. **v2.2.2→v2.2.3 회귀**(정정 문서에서 금액 1,509.9배).

#### REV223-M02 · L1 타 사건 절 판정이 표제 어미(`…결정`)에만 걸려, `…(DR) 발행` 절이 호스트로 오인되고 같은 역할·같은 금액이면 첫 매치(DR)를 원천으로 고른다
- **위치**: `funding.ts:75-82` `isForeignEventSectionHeading` (반환 정규식 `/(?:(?:발행|취득|처분|합병|분할|감자|증자)\s*결정|결정|투자\s*등)$/`) · `funding.ts:384-389` `hostOnly = headed.filter(c => !c.foreignEvent)` → `bondFundingOriginIndex = attributed.find(c => c.value === distinct[0])?.index ?? null`.
- **입력/실제(v2.2.3)** — **IND223-05**: `<P>주요사항보고서(전환사채 발행 결정)</P>` + `<P>2. 증권예탁증권(DR) 발행</P>`(어미 `발행` — `결정` 없음) + `통화 : USD : US Dollar` + `기준환율등 1,509.90` + `사채의 권면총액 (원) 260,000,000,000` + 호스트 `1. 사채의 종류` 절 `사채의 권면총액 (원) 260,000,000,000`.
  → `fundingAmount 392,574,000,000,000`, `currency "USD"`, `exchangeRate 1509.9`, `foreignAmount 260,000,000,000`. (v2.2.1·v2.2.2 도 동일 — 신규 회귀는 아님.)
- **기대**: `260,000,000,000 · KRW · null · null`. (같은 절 이름이 `…발행 결정` 이면 v2.2.3 이 정확히 이 값을 낸다 — IND223-02 PASS.)
- **원인**: ① `foreignEvent` 가 표제 **어미 어휘**에만 의존한다. ② 후보가 여럿이고 값이 하나로 모이면 어느 후보의 위치를 쓸지 `attributed.find(value===distinct[0])` 이 **문서 첫 매치**로 정한다(호스트 사건 후보가 있는데도 타 사건 후보가 앞이면 그 위치). `hostOnly` 필터는 어미 판정이 맞을 때만 작동한다.
- **영향**: 합성 경계 입력. 실측 33코호트 0변화. REV222-M02 계열의 잔존 우회.

#### REV223-M03 · L1 IND-09 독립 보강이 타 사건 절의 `교환대상 사채의 권면총액 (원)` 을 부분 매치로 인정해 경합을 확정한다
- **위치**: `funding.ts:481-488` `pick()` 안 `corroborators = [...text.matchAll(/사채의\s*(?:권면(?:\(전자등록\))?|전자등록|권면)?\s*총액\s*\(원\)[\s|:：]*([\d,]+)/g)]` — `text` 전체(사건 귀속 검사 없음, `교환대상 사채의 …` 의 부분 문자열을 매치).
- **입력/실제(v2.2.3)** — **IND223-08**: 증권신고서(채무증권) 표지 `모집 또는 매출총액 : 260,000,000,000` + `모집 또는 매출총액 : 250,000,000,000`(정정 표식 없음) + `2. 증권예탁증권(DR) 발행 결정` 절 `통화 : USD` + `교환대상 사채의 권면총액 (원) 260,000,000,000`.
  → `fundingAmount 260,000,000,000` (보강으로 확정). (v2.2.2 는 순서 의존으로 250B.)
- **기대**: `fundingAmount null` — 호스트 사건의 독립 보강이 없으므로 경합 미확정(대조군 **IND223-09**(호스트 권면총액 보강)은 260B 가 정답이고 PASS, **IND223-10**(보강 없음)은 null PASS).
- **원인**: `bondFundingAmount` 경로는 `roleHead`·`foreignEvent` 로 사건 귀속을 걸지만, IND-09 보강(`pick` 안 `corroborators`)에는 그 필터가 없다.
- **영향**: 합성 경계 입력. 실측 33코호트 0변화. v2.2.3 신규 코드(IND-09 교정)의 결함.

### MINOR

#### REV223-m01 · L2 문서 회차를 모르면 열형 회차 필터가 통과시켜 과거 회차 표가 본 사채 평문을 덮는다 (M05 잔존)
- **위치**: `structured-readers.ts:1936-1944` `roundMatchesDocument` — `if (!candidate || !doc || !doc.summary) return null;` · `conversion.ts:195` `eligibleColumnar = columnarCandidates.filter(c => roundMatchesDocument(c.round, docRound) !== false)`.
- **입력/실제** — **IND223-18**: `주요사항보고서(전환사채 발행 결정)` + 권면총액 10B + 평문 `본 사채의 전환가액은 12,000원입니다.` + `[미상환 사채 현황]` 표 단일 행 `제1회 | 5,000 | 3,000,000` (문서에 회차 표기 없음 → `issueRound null`).
  → `conversionPrice 5,000`. (v2.2.1 은 12,000, v2.2.2 에서 회귀, v2.2.3 미해소.)
- **기대**: `12,000` — 문서 회차를 모를 때 다른 회차 표 단일 행이 본 사채 평문을 덮지 않는다(또는 적격성 판정 불가로 미채택).
- **원인**: `docRound.summary === null` 이면 필터가 `null`(판정 보류 = 적격)로 통과한다. M05 교정은 문서 회차가 있는 경우(issueRound 표기)에만 작동한다.
- **영향**: 합성 입력. 실측 33코호트 0변화.

#### REV223-m02 · L2 회차 라벨 없는 두 적격 행이 `roundKey=null` 로 "같은 회차 중복" 처리되어 행 순서에 따라 값이 갈린다
- **위치**: `structured-readers.ts:2075-2080` `const rounds = new Set(distinct.map(e => e.roundKey)); if (rounds.size === 1) { return rowMatches.at(-1) ... }`.
- **입력/실제** — **IND223-22** 표 `증권|전환가액(원)|전환가능주식수(주)` 행 `전환사채 5,000 2,000,000` · `전환사채 10,000 1,000,000`(회차 열 없음·문서 회차 없음) → `shares 1,000,000`. **IND223-23** 같은 두 행 순서 반전 → `shares 2,000,000`.
- **기대**: 두 경우 모두 `null`(서로 다른 값의 적격 행 둘 — 어느 것이 문서 조건인지 입증 불가).
- **원인**: roundKey 가 둘 다 `null` 이면 Set 크기 1("같은 회차")으로 보아 마지막 행을 택한다. 회차 라벨이 있을 때의 "같은 회차 정정 전·후는 마지막 행" 규칙이 회차 미상 행에도 적용된다.
- **영향**: 합성 입력. v2.2.1~ 동일(신규 아님). 실측 33코호트 0변화.

#### REV223-m03 · 저장 결과·전이표·`03` 문서 수치가 최종 V223-31 케이스 이전 실행본이다
- **위치**: `results/v223eval-on-v222.json` · `results/v223eval-on-v221.json` · `results/transitions-v221-v222-v223.json` · `results/transitions-v221-v223-direct.json` · `03-2X2-AND-TRANSITION-TABLE.md` · `00` §1.
- **재현/실제**: 최종 `v223-cases.mjs`(mtime 09:49)의 V223-31(goal `…병합 속성 없음·셀 태그 하나 누락(칸 수만 부족, 숫자 2개가 밀림)…`)로 같은 dist(c9a3fc81·822f2757)를 재실행하면 v2.2.2 **143 pass/27 fail**(저장본 144/26 · `V223-31 pass`), v2.2.1 **102/68**(저장본 103/67). 저장본의 V223-31 레코드 `goal` 은 구 문구(`…+ 역할 칸이 숫자가 아님…`)다.
- **파급**: `03` 의 2×2 표(v2.2.2 행 `144/26 · V223 17 FAIL`)·전이표(v2.2.2→v2.2.3 `144/26`, v2.2.1→v2.2.3 `103/67`, v2.2.1→v2.2.2 `PASS→PASS 96 · FAIL→FAIL 17`)가 1건씩 어긋난다. 내 재실행 기준: v2.2.2→v2.2.3 FAIL→PASS 27 · PASS→PASS 143 · 회귀 0 · deferred 1; v2.2.1→v2.2.3 68/102; v2.2.1→v2.2.2 PASS→PASS 95 · FAIL→FAIL 동일 18(+개선 1·악화 2).
- **기대**: `v223-cases.mjs` 개정 후 v2.2.2·v2.2.1 결과·전이표·문서 수치를 재생성하거나, 저장본이 왜 구 케이스인지 명시.
- **영향**: 결론 불변(추가 FAIL 은 의도한 EXT-V222-17 검출). (`results/producer-discrepancy.json`)

#### REV223-m04 · 강화 평가기 `V223-46/47` 의 대상자 객체 기대 금액(990,000,000)이 문서 기재(99,000,000,000)와 다르다
- **위치**: `tests/v223-enhanced-eval/v223-cases.mjs:350-370` — `RIGHTS_HEAD` 의 `모집 총액 : 100,000,000,000` 이 조달금액으로 채택되지 않고(`fundingAmount 1,000,000,000`, 주식수×발행가), 표 행 `가상투자조합 | 99,000,000 | 99,000,000,000` 의 납입금액이 `structured-readers.ts:1266-1281` 의 단가 재계산 휴리스틱(`issuePrice*totalShares > defaultAmount*1.5`)으로 `shares × (1e9/99,000,000→10)` = **990,000,000** 으로 덮인다.
- **실제**: 같은 문서를 내 관측기로 읽으면 `{name: "가상투자조합", shares: 99,000,000, investmentAmount: 990,000,000}` — 문서 표의 99,000,000,000 이 아니다. V223-46/47 은 이 990,000,000 을 기대값으로 고정한다.
- **기대**: EXT-V222-08(대상자 객체 단위 보존) 검증은 문서 기재 금액을 검증해야 한다. 일관 문서(신주 100,000,000주·발행가 1,000원·`모집 또는 매출총액 100,000,000,000`)의 내 반례 IND223-38/39 는 `{99,000,000주, 99,000,000,000원}` 보존을 확인한다(PASS).
- **영향**: 제품 결함 아님(기존 단가 재계산 규칙). 평가기 시험의 검증력 결함.

#### REV223-m05 · `04-ERRATA` #4 수치 일부 부정확
- **위치**: `04-ERRATA-V222-REPORTS.md` #4 행 `실제 실행 37건(정적 test( 34개 …). K2 5건(K1 14·K2 5·K3 4·K4 11 = 34 + 생성 3)`.
- **실측**: `d03-v222-structural-correction.test.ts` 정적 `^\s*test\(` **35개**(루프 1개가 3건 생성 → 실행 37건). 실행 37건의 영역별: K1 **17**·K2 5·K3 4·K4 11.
- **기대**: K1 17 · 정적 35 로 정정.

#### REV223-m06 · 표지 환율과 절 환율이 서로 다르면 v2.2.2 는 절 환율로 환산했으나 v2.2.3 은 경합으로 미환산
- **위치**: `funding.ts:721-741` — 호스트 사건 절이면 `bindingTexts = [originSection, preamble]` 로 합친다.
- **입력/실제** — **IND223-14**: 표지 `기준환율등 1,509.90` + 같은 사건 절 `기준환율등 1,400.00` + `통화단위 : USD` + 권면총액 1.5B → v2.2.3 `funding 1,500,000,000 · USD · fx null · foreign null`(경합 → 미환산). v2.2.2 는 2,100,000,000,000(절 환율 1,400).
- **기대/성격**: 계약 문구("환율 후보가 갈리면 환산하지 않는다")대로의 동작. 다만 표지가 타 통화 환율을 병기하거나(복수 `기준환율등` 행) 절과 다른 기준일 환율을 싣는 서식에서는 v2.2.2 가 하던 정상 환산이 사라진다. 통화별 환율 매칭(라벨·통화 결합) 없이 숫자 집합만 대조하는 한계.

### INFO

- **REV223-i01** 무결성: v2.2.3 MANIFEST 524/524 · SHA256SUMS 524행 · v2.2.2 508/508 · v2.2.1 495/495 · v2.2 27/27 · FINAL-V222 55/55 · 불변 해시 3종 · `/workspace/dart` HEAD 불변 · diff 재적용 바이트 일치 · 하드코딩 코드줄 0 · 공개 export 75개 동일.
- **REV223-i02** 내 빌드 dist 3종이 문서값과 동일(`b4cd459b…`·`c9a3fc81…`·`822f2757…`), `tsc` 3판본 exit 0(0바이트), build exit 0.
- **REV223-i03** 전체 시험 1264/1206/56/2 · 실패 이름 집합 차집합 0 · 골든 스냅샷 동일 8필드 · 제품 회귀 37/37·37/37·41/41 · dart-golden 14/14.
- **REV223-i04** harness 116행 `evidenceValid:true` · 구현 결과 0 diff · v2.2.2 대비 0 diff · 양성 대조군(realPass true·변형 11/11 FAIL) · CE-14(6/6) · adv30 30/30 · enhanced222 42/42 — 구현 결과와 내용 동일.
- **REV223-i05** 33코호트 독립 재파싱 sha256 `408fd34a…` — 구현 파일·v2.2.2 와 바이트 동일(0필드 변화).
- **REV223-i06** L5 원문 교차 검증(내 zip 스캔): bondName 7 취득 라벨 0 · `20261105000517` 50% 지분율 각주 2행(32,552·55,531)·`지급보증`+`%` 0·`50% 이내` 0 · `20201014000275` 역할 문장 실재 · treasury-bond 유령 객체 확인.
- **REV223-i07** `04-ERRATA` 9항목 중 8항목 사실 확인, #4 부분(m05).
- **REV223-i08** 변이 6/6 독립 재확인(내 사본) · 복구 dist sha 일치.
- **REV223-i09** L3 개선 실증: IND223-26(BW 철회)·27(전각 콜론)·28(다음 줄 사유)·30(2,001행 상한)·31(번호 절 뒤 사유)이 v2.2.2 FAIL→v2.2.3 PASS.
- **REV223-i10** L4 개선 실증: IND223-32·33(경합·순서 반전 → 미적용) v2.2.1 FAIL→v2.2.3 PASS, 상세 회차 34·35 적용·36 중복·37 하한 미달 PASS.
- **REV223-i11** 과정 주의: 구현자 `tests/v223-enhanced-eval/mutation-check.mjs` 는 변이 대상을 `/workspace/downloads/dart-main-d03-v223-impl-20261226/patched/src`(원본 산출물)로 직접 쓰고 복원한다 — 중단 시 산출물 훼손 위험. 나는 내 임시 사본으로만 변이했다. 작업 후 원본 MANIFEST 524/524 일치로 무손상 확인.
- **REV223-i12** 원장 소비 경로 `capital-actions.ts:extractCorporateAction` 변경 0(diff 확인). `results/l4-merger-reproduction.json` 의 원장 경로 격리 재현은 구현자 실행본이며 나는 재실행하지 않았다(§8-4). 파서 측 L4 판정은 내 반례로 확인.
- **REV223-i13** 2×2 대각/비대각 분리 확인: 신규 평가기 × v2.2.2 exit 1(27 FAIL — 전부 v2.2.3 교정 대상 ID), 기존 평가기 × v2.2.3 exit 0 → 신규 평가기의 FAIL 은 제품 결함 검출.

---

## 7. 강화 평가기·평가 자산 감사 (요약)

- `tests/v223-enhanced-eval/`: `observe-strict.mjs`(5상태 분류·하위 키 합성 금지) · `evaluate.mjs`(기대 키 레지스트리·유효 단언≥1·양성/음성/혼합·대상자 객체 비교·심각도) · `v223-cases.mjs`(52 = V223-01~48 + 경계 6행, 관측 2) · `adapters.mjs`(기존 38·41·42 읽기 전용) · `run-v223.mjs`(종료 코드 0/1/2, 기대 ID 집합·중복·누락·빈 스위트 INVALID, deferred 분리) · `compare-transitions.mjs` · `fail-injection.mjs` · `selftest-detection.mjs` · `mutation-check.mjs`.
- 내 재실행으로 확인: 176건 = V223 52 + enhanced222 45 + adv222 41 + legacy38 38. 기대 ID 매니페스트(`expected-ids.v223.json`)와 스위트 ID 집합 일치. deferred(IND222-41)는 결과 JSON `deferredFails` 에 사유와 함께 남고 종료 코드에서 분리됨(숨김 아님). 음성 전용 2건은 `negativeOnlyPass` 로 따로 셈.
- 약점/한계: ① V223-46/47 기대 금액이 문서 금액과 다름(m04) ② V222-31 기대(10,000×2,000,000=10B) 자체는 불변 유지되고 가격·수량 적격성 계약이 별도 7건(V223-21~27)으로 분리됨 — 방향 타당 ③ `03`·저장본 1건 stale(m03).
- 구현자 `mutation-check.mjs` 가 원본 트리를 직접 변이하는 점(i11).

---

## 8. 미확인 · 환경 미실행 · 잔존 한계

1. **DB 필요 56개 파일 실패** — 로컬 PostgreSQL 부재로 미실행(v2.2.2 와 동일 조건·동일 56건 이름 집합). PASS 로 처리하지 않는다.
2. 적대 반례 40건은 전부 **합성 입력**이다. M01~M03·m01·m02 의 경로는 실측 33코호트·골든 63·하네스 116행에서 관찰되지 않았다(내 재파싱 0변화·116행 0차이·골든 동일 8필드). 실운영 전수 코퍼스(수천 건)에서의 발생률은 측정하지 않았다.
3. `v223-cases.mjs` 의 52건은 구현자 작성 시험이다. 내 독립 40건이 이를 대체하지 않으며, 두 세트가 겹치지 않게 새로 선택했다.
4. `results/l4-merger-reproduction.json`(원장 `extractCorporateAction` 경로 격리 재현)은 구현자 실행본이고, 원장 경로는 변경 금지 경계라 내가 재실행하지 않았다. 파서 측 판정(`resolveMergerAdjustment`)과 공개 rows 노출은 내 반례(IND223-32·33·36 및 V223-45 관측)로 확인했다.
5. `V223-15` `(USD)` 라벨 관측·`V223-23` 가격 역할 열 없는 표 관측은 구현자가 관측 전용으로 분리한 항목이며 계약 미확정 — 나도 판정하지 않았다.
6. `promotion`·운영 DB·배포·GitHub 경로는 건드리지 않았다(금지 경계).

---

## 9. 권고 (판정 조건)

1. **REV223-M01 (필수)**: 정정 후 금액의 원문 위치를 문서 전문 `indexOf`/`numberTokenIndex` 로 다시 찾지 말 것 — 정정표 셀(`정정 후` 칸) 자체의 오프셋을 원천으로 쓰거나, 재결합 위치가 타 사건(`foreignEvent`) 절이면 외화 속성을 해제할 것. 회귀 반례 IND223-06·07 보존, V223-08 유지.
2. **REV223-M02 (필수)**: `attributed` 위치 선택은 값이 하나로 모여도 **호스트 사건 후보(foreignEvent=false)를 우선**하고(그들 중에서 위치 선택), `isForeignEventSectionHeading` 어휘를 보강(`증권예탁증권`·`DR`·`교환대상` 등)하거나 표제 어미에 기대지 말 것. 반례 IND223-02·05 보존.
3. **REV223-M03 (필수)**: IND-09 보강(`corroborators`)에도 `currencySectionAt(...).foreignEvent`·역할 머리 필터를 적용하고, `교환대상 사채의 …` 같은 수식형 라벨을 배제할 것. 반례 IND223-08·09·10 보존.
4. **REV223-m01**: 문서 회차 미상(`docRound.summary === null`)일 때 열형 후보를 자동 적격으로 두지 말 것(미상환이면 미채택 또는 평문 우선). 반례 IND223-16·17·18 보존.
5. **REV223-m02**: `roundKey=null` 인 서로 다른 쌍이 둘 이상이면 경합(null)으로 처리(마지막 행 채택 금지). 반례 IND223-22·23·25 보존.
6. **REV223-m03**: `v223-cases.mjs` 최종본으로 `v223eval-on-v222`·`v223eval-on-v221`·전이표·`03` 수치 재생성.
7. **REV223-m04**: V223-46/47 문서를 일관 조달금액(100B)으로 고치고 기대 금액을 문서 값(99,000,000,000)으로 — 또는 문서 금액 보존을 명시적으로 단언.
8. **REV223-m05·m06**: `04` #4 수치 정정; 표지·절 환율 충돌 시 절 환율 우선 여부를 정책으로 확정.
9. 수정 후 전체 시험·하네스·코호트·2×2 를 다시 돌려 회귀 0 임을 확인한 뒤 `#167938` 완료 처리할 것.

---

## 10. 증거 목록

### 영구 보존 — `downloads/dart-main-d03-v223-impl-20261226/tests/indrev-v223-adv/` (`SHA256SUMS.txt` 검증)
- `README.md` · `adv-v223-cases.mjs`(40건) · `adv-v223-evaluate.mjs` · `run-adv-v223.mjs`
- `results/adv-indrev-v223.json` · `adv-indrev-v222.json` · `adv-indrev-v221.json` (+ `.log`)
- `results/integrity-checks.txt` · `manifest-check-v223/v222/v221/v22.json` · `final-check-v222.json`
- `results/tsc-dart*.log` · `build-dart*.log` · `product-*.log` · `dart-golden` 로그
- `results/v223eval-on-v223/v222/v221.json` (+ `.log`) · `selftest-detection.json` · `fail-injection.json` · `transitions-mine.json` · `producer-discrepancy.json`
- `results/legacy38-on-v223/v221.json` · `adv41-on-v223/v222/v221.json` · `adv30-on-v223.json` · `enhanced222-on-v223.json` (+ `.log`)
- `results/harness-v223-run.json` · `pos-controls-v223.json` · `ce14-matrix-v223.json` (+ `.log`)
- `results/cohort-mine-v223.jsonl` (sha256 `408fd34a…`) · `mutation-recheck.json` · `mut-*.json` · `l5-verify-mine.json`
- `results/exports-v222.json` · `exports-v223.json` · `fails-mine.json` · `full-node-test.log`
- `results/commands.txt` · `results/tools/`(`manifest_check.mjs`·`final_manifest_check.mjs`·`cohort_one.mjs`·`l5_verify.py`·`mutation-recheck.mjs`·`exports.mjs`)
- `SHA256SUMS.txt` — 이 폴더 결과물 해시(자기 자신 제외)

### 삭제한 임시 폴더 `/workspace/.tmp/d03_v223_indrev/` (브리프에 따라 정리)
- `dart/` · `dart-v222/` · `dart-v221/` — 내 격리 빌드 3종
- `applycheck/` — diff 재적용 대조 · `harness/` — 하네스 사본(+ probe indrev 사본) · `tools/` · `probe/` — 보조 스크립트
- 위 폴더 전체 삭제 완료. 영구 보존이 필요한 결과·로그는 삭제 전에 `tests/indrev-v223-adv/results/` 로 복사했다.

### 최종 상위 지문
- `FINAL-MANIFEST-V223.md` — 기존 `MANIFEST.md`(524파일, 무수정) + 신규 `11-D03-V223-INDEPENDENT-REVIEW.md` + `tests/indrev-v223-adv/**` + 기존 `MANIFEST.md`·`SHA256SUMS.txt` 자체의 SHA256 을 기록.
