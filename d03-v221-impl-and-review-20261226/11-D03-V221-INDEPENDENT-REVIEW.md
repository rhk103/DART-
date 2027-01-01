# D-03 v2.2.1 독립 적대 재검수 보고서

- **작성일**: 2026-12-26 (KST)
- **검수자**: 구현 담당자(`🛠️-d-03-v2-2-1-격리-보완-구현-j1-j9`)와 분리된 독립 적대 재검수(별도 컨텍스트·별도 격리 사본·별도 빌드)
- **대상 산출물**: `downloads/dart-main-d03-v221-impl-20261225/` (`00`~`04`, `MANIFEST.md`, `changed-files.txt`, `patched/`, `diffs/`, `logs/`, `results/`, `tests/adv30-reconstructed/`, `tests/cohort33/`)
- **비교 기준**: v2.2 `downloads/dart-main-d03-v22-impl-20261225/` (dist `5f3cee52…3ff3`) · v2.1 `downloads/dart-main-d03-v21-impl-20261225/` (dist `f7bb25f6…7904`) · 원본 `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · 선행 게이트 `harness-v41`(읽기 전용, `EXPECTATIONS.v41.json` sha256 `418df5a7…0a563`)
- **승인 근거**: 사용자 승인 `#167031` 및 외부 통합감사 `v6.6 §12` · 본 검수 브리프 `handoffs/🔍-d-03-v2-2-1-독립-적대-재검수/plan.md`
- **검수 작업 폴더**: `/workspace/.tmp/d03_v221_indrev/` — 브리프에 따라 핵심 명령·수치·증거를 `tests/indrev-v221-adv/` 에 영구 보존한 뒤 **삭제 완료**. 영구 보존 폴더는 `downloads/dart-main-d03-v221-impl-20261225/tests/indrev-v221-adv/` (스크립트·케이스·결과·로그·`README.md`·`SHA256SUMS.txt`).

---

## 0. 판정

> ## **CONDITIONAL PASS**
>
> - **BLOCKER: 0건** — 무결성(해시·diff 재적용·불변 자산) 전수 일치, 신규 하드코딩 0, 내 격리 빌드 dist sha256 이 보고값과 동일(`822f2757…c7621`), `tsc`·`build`·전체 시험(1264/1206/56/2)·독립 제품 회귀(41/41)·`harness-v41`(116행, `evidenceValid:true`)·양성 대조군·CE-14 행렬·재구성 적대 30건(30/30)이 구현 보고와 **1:1 일치**. 실측 코퍼스(33코호트·골든 63)에서 v2.2→v2.2.1 **핵심 14필드 변화 0**.
> - **MAJOR: 2건** — 둘 다 **합성 경계 입력에서 재현된 신규 코드 경로의 결함**이며, 실측 코퍼스(33·골든 63·하네스 116)에서는 발생 없음.
>   1. **REV221-M01 (J1)** `CURRENCY_SECTION_BOUNDARY` 의 번호 절 표제 대안 정규식 결함(앵커 위치) → DR 등 타 사건 절이 호스트 **앞**에 오는 서식에서 KRW 260,000,000,000 이 **USD 392,574,000,000,000**(foreign 260B·fx 1509.9)으로 환산 오확정. (내 반례 **IND-02**; v2.2 는 금액은 보존하고 통화·환율만 오염 → 금액 환산까지 악화.)
>   2. **REV221-M02 (J5)** 철회 문서에서 과거 인용 표제가 앞에 오면 Z90-2 가 문서 끝까지 덮어(인용 종료 경계 미성립) 현재 사건의 `3. 철회 사유` 가 통째로 빠진다 → `withdrawalReason` null (v2.2 는 사유를 보존, 앞부분 오염만). (내 반례 **IND-20**; 정상정보 손실, v2.2 PASS→v2.2.1 FAIL 이 하나 있는 바로 그 건.)
> - **MINOR: 2건** — ① **REV221-m01** 보고·전이표의 관측 누락: 33코호트 `structured` 전체 차이는 **51필드(18문서)** 인데 보고·전이표는 그 자체 스크립트가 본 **19필드**만 기재(treasuryBondAcquisition.issueRound 11·bondName 7·withdrawalTarget.recipient 2 누락 — 방향은 정합 규칙의 일관 적용·개선으로 판단). ② **REV221-m02** 일반공모 정정표 머리글 라벨(`배정주식수 (주)`)이 대상자 이름 칸에 들어오면 거르는 규칙이 없다(하이퍼코퍼레이션 실문서 정리는 J2 `generalFundingAmount` 상충→null 의 **부수 효과**이며 머리글 라벨 가드가 아님 — 내 반례 **IND-36**, v2.2·v2.2.1 동일 실패인 잔존, 신규 회귀 아님).
> - **INFO: 8건** (§8-4).
> - **독립 신규 적대 반례 38건**: v2.2.1 **35/38 PASS (FAIL 3: IND-02·IND-20·IND-36)** · v2.2 17/38 · v2.1 16/38. v2.2 FAIL→v2.2.1 PASS **19건**, v2.2 PASS→v2.2.1 FAIL **1건(IND-20)**, v2.2 도 실패하던 IND-02 는 금액까지 악화.
> - **조건**: MAJOR 2건(특히 M01 정규식 1줄 결함)을 해소(또는 "범위 외 승인")하지 않으면 v2.2.1 을 `#167031` 완료로 볼 수 없다. M02 는 철회 서식의 인용 종료 경계(R3/번호 절 인식) 와 함께 처리해야 한다. MINOR 2건은 보고 정정·가드 보강 사안.
> - **판정 원칙 구분**: "실제 결함 해소 확인"(§4·§6)은 실문서 33코호트·골든 63건·하네스 116행의 직접 재실행으로, "적대 반례"(§7)는 내가 작성한 합성 입력 38건으로 확인한 것으로 분리해 적었다.

---

## 1. 검수 방법과 격리

- 기존 구현 산출물은 **읽기 전용**으로만 사용했고, v2.2.1 산출물 폴더에는 신규 파일(`11-D03-V221-INDEPENDENT-REVIEW.md`, `FINAL-MANIFEST-V221.md`, `tests/indrev-v221-adv/**`)만 썼다. 기존 495파일 `MANIFEST.md` 검증은 작업 후에도 495/495 일치.
- 격리 사본 `/workspace/.tmp/d03_v221_indrev/dart/`: 원본 `/workspace/dart`(HEAD `2d06f523…`, `.git`·`node_modules`·`reports`·`exports` 제외 복사, `node_modules` 심볼릭 링크 재사용)에 v2.2.1 `patched/src`·`patched/test` 를 덮어쓰고 **내가 직접** `npx tsc -p tsconfig.json --noEmit`·`node ./build.mjs` 를 실행했다.
  - 내 빌드 dist: `dist/dart-bot/dart-client.mjs` sha256 **`822f2757d088bfb2b322983ce3d415e800912b337243c4cc97a93790c54c7621`** — 구현 보고·`MANIFEST.md`·`results/dist-sha256.txt` 와 일치.
  - 비교 기준선도 **내가 각각 빌드**: v2.2 `5f3cee52…3ff3`, v2.1 `f7bb25f6…7904` — 문서값과 일치. 구현자 임시 사본(`/workspace/.tmp/d03_*_iso`)은 해시 확인용으로만 읽었고 실행은 내 사본으로 했다.
- 하네스 `harness-v41` 은 원본 폴더에서 실행하지 않고 통째 복사(`/workspace/.tmp/d03_v221_indrev/harness`)에서 실행했다. 기대 파일은 원본 경로를 읽기 전용으로 전달했고 실행 전후 sha256 동일(`418df5a7…0a563`).
- 실행 환경: Node v22.14.0 (`/workspace/.tools/node22/bin`), 로컬 PostgreSQL 없음(운영 DB 미접속).
- 영구 보존: 독립 반례·실행기·결과·로그 전부 `tests/indrev-v221-adv/` 에 남겼고, 임시 폴더는 삭제했다(§11).

---

## 2. 무결성·불변 대조 (전부 직접 계산)

| # | 대조 항목 | 결과 |
|---|---|---|
| 2-1 | `MANIFEST.md` 전수 sha256·크기 | **495/495 일치, mismatch 0, missing 0**. on-disk 496파일 중 미기재 1개는 `MANIFEST.md` 자신. (`results/integrity-manifest-check.txt`) |
| 2-2 | `v2.2 patched/` 사본 + `diffs/v22-to-v221.diff` `git apply` | `git apply --check` OK, 적용 후 `patched/src` 와 **바이트 일치**(`diff -rq` 0). `git apply --stat` = 12 files, +597/−182 (`changed-files.txt` 12파일과 일치) |
| 2-3 | `v2.2 patched/` 사본 + `diffs/v22-to-v221-test.diff` `git apply` | 적용 후 `patched/test` 와 **바이트 일치**. 신규 시험 1파일 `test/d03-v221-structural-correction.test.ts` +371줄 |
| 2-4 | `v2.1 patched/` 사본 + `diffs/v21-to-v221.diff` `git apply` | `patched/src` 와 **바이트 일치**. (v2.1 패키지의 `patched/test` 는 변경된 d03 시험 7파일만 담는 구성이라 test 비교는 부분 일치 — v2.2 패키지와 같은 구성) |
| 2-5 | `patched/test` ↔ 원본 `/workspace/dart` test | 기존 시험 197파일과 차이 0, 추가는 d03 계열 7파일 + 신규 `.ts` 1파일뿐 — **기존 시험 무수정** |
| 2-6 | `v2.2 dist`·`v2.1 dist`·`harness-v41 EXPECTATIONS.v41.json`·`/workspace/dart HEAD` | `5f3cee52…3ff3` · `f7bb25f6…7904` · `418df5a7…0a563` · `2d06f5234018261301610ca72474a69fda299223`(git status `?? BLOCKED.md` / `?? reports/` 만, `git diff --stat` 0) — **전부 불변** |
| 2-7 | `harness-v41/SHA256SUMS.txt` | `sha256sum -c` 전 항목 OK |
| 2-8 | `v2.2` 산출물 `MANIFEST.md` | 27/27 일치(무수정 확인) |
| 2-9 | 하드코딩 전수 스캔 | 추가 diff 줄 609줄: 14자리 접수번호 0, 회사명 1건은 주석(`한울반도체·애드바이오텍`), 금액·회차(`0.30%`·`30%`·`5억`·`10억`·`317`·`1,170,000,000` 등) 12건 **전부 주석**. 변경 12개 소스파일 **코드 줄(주석 제외) 리터럴 0**(19건은 전부 신규 시험 파일의 시험 데이터). `10억` 임계값 분기(`rawFundingAmount < 1_000_000_000`) **제거됨**(v2.2 funding.ts:280 → v2.2.1 에 없음) |
| 2-10 | 승인 제외 범위 | 추가 줄에 `issuanceResult`·`invariants`·`service.ts`·`telegram`·`render(` **0건**. 변경 12파일 전부 `dart-bot/` 추출 계층 |

---

## 3. 독립 재실행 결과

### 3-1. 빌드·타입 체크·전체 시험·제품 회귀 (내 격리 빌드)

| 시험 | 결과 |
|---|---|
| `npx tsc -p tsconfig.json --noEmit` | **exit 0**, 진단 0 (`results/tsc.log` 0바이트) |
| `node ./build.mjs` | **exit 0**, dist sha `822f2757…c7621` |
| 전체 `NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs` | **1,264 tests · 1,206 pass · 56 fail · 2 skip** — 구현 보고와 일치 |
| 실패 56건 이름 집합 | 내 v2.2.1 실행 ↔ 내 v2.2 실행 ↔ 구현 `logs/full-node-test.log` **삼자 차집합 0** (v2.2와 실패 집합 완전 동일) |
| 실패 56건 구성 | 이름 기준 V21-12 설계 전이 1건 + 골든 스냅샷 1건 + 나머지 54건은 DB 부재 계열 파일·소제목(구현 보고 분류와 모순되는 이름 없음; DB 오류 문자열 `DATABASE_URL` 49줄·`ECONNREFUSED` 14줄 확인) |
| 골든 스냅샷 불일치 | **정확히 8필드**: `20260513000874` recipientDetails·recipientTableRejected·subscribers + withdrawalReason(3문서) + correctionTableItems(아시아나 2문서) — 보고와 일치 |
| 신규 제품 회귀 `test/d03-v221-structural-correction.test.ts` | **41/41 PASS** (`results/d03-v221-product-test.log`) |

### 3-2. `harness-v41` 격리 재실행

- 내 빌드 v2.2.1 dist 로 복사본 하네스 실행: exit 0 · **116행** · `evidenceValid:true` · `shapeErrors 0` · `schemaMissing 0` · `inputShaMismatchRows []` · `invalidExpectationRows []` · `parseTwiceEqual true` · `agreement 99/0`.
- 상태 분포: adv34 **32 PASS/2 FAIL**, indrev28 **27/1**, design-v2-conditional **3 CP**, ce01-15 **4/7 CP/3 CF/1 UND**, cev2-01-14 **11 CP/2 UND**, x06-regression **3/3**, manual-reference 17 REFERENCE_ONLY.
- 내 실행 ↔ 구현 `results/harness-v221-run.json`: **116행 필드 diff 0**.
- v2.2 대비(내 실행 ↔ v2.2 `harness-v22-run.json`): **4행 관측 변화·상태 전부 동일** —
  - `CE-V2-04`: `observed.issue null→10000`, `observed.shares null→1000000` (UNDETERMINED 유지)
  - `X06-REAL-20201014000275`: `callOption.limitRate "0.70%"→null`, `maxAmount 420,000,000→null`, `sibling.issueRound "3회"→null`, `sibling.treasuryBondAcquisition.issueRound "3회"→null` (FAIL 유지)
  - `X06-REAL-20211215000387`·`20211224000411`: `callOption.limitRate "100%"→null`, `maxAmount 40,000,000,000→null` (FAIL 유지)
  - 보고 §4.3·전이표 §2 와 일치.

### 3-3. 양성 대조군 · CE-14 대조 행렬 (probe 사본, IMMUTABLE 경로만 내 dist 로 치환)

- 양성 대조군: `realPass:true`(8문서·10행, 직접 4·파생 4), 변형 **11/11 FAIL** — 결과 JSON 이 구현 `results/v41-positive-controls.json` 과 **바이트 동일**.
- CE-14 행렬: `matrixMatches` 6/6, `matrixFailures []`, `matrixCoverInvariantFailures []`, `invarianceHolds:true`, `invarianceCheckCount 9`, `invarianceChecksPass:false`(v2.2 와 동일 의미 — 오염 방향 6건이 `changedFields:[]`), `distSha256` 실계산 `822f2757…`. 구현 결과와 내용 동일(차이는 `distPath` 문자열뿐).

### 3-4. 재구성 적대 30건 3판본 독립 재실행

- `tests/adv30-reconstructed/run-adv30.mjs` 를 내 사본으로 복사해 내 빌드 3종으로 실행: **v2.1 11/30 · v2.2 16/30 · v2.2.1 30/30** — 구현 `results/adv30-*.json` 과 지문(distPath 제외) diff 0.
- 원본/재구성 구분 기재(`tests/README.md`, `04-ERRATA` DOC-12)는 적절하다: "원본 복구 아님 — 재구성 판본"을 명시하고 과거 보고와 다른 관측을 표로 분리했다.

### 3-5. 33코호트 독립 재파싱 (v2.2·v2.2.1 두 dist, 33/33)

- 33건 전부 파싱 성공(오류 0). 내 v2.2.1 관측 ↔ 구현 `results/cohort33-v221.jsonl` 필드 대조 **불일치 0**(31키 비교).
- 내 v2.2 ↔ 내 v2.2.1 대조: 관측 31키 기준 변화 = callOption 12문서 + currency/exchangeRate 3문서 + issueRound 1문서.
- **`structured` 전체 객체** 대조로 넓히면: **18문서 51필드 인스턴스** 변화(§6-1). 구현 스크립트가 보지 않은 32필드가 추가로 드러났다.

---

## 4. J1~J9 계약별 심층 대조 + 핵심 쟁점 검증

각 항목의 판정은 **내 반례(§7) + 내 재실행 증거**만으로 적었다.

### J1. 금액·통화·환율 — **부분(MAJOR M01)**
- `10억` 임계값 제거 확인: v2.2 `funding.ts:280` `rawFundingAmount < 1_000_000_000` 분기 삭제, `attributedCurrency`/`attributedExchangeRate` 로 대체(funding.ts:389-412). 투명하게 같은 절 USD 15억 달러 → `2,264,850,000,000` 환산 보존(**IND-01** PASS, v2.2 FAIL).
- 타 사건 절(DR) 통화·환율 제거: 호스트 뒤 DR 절(**IND-03** PASS) + 실문서 3건(`20260922000501`·`20261201000380`·`20261207000311`) KRW/null 확인(내 33코호트 재파싱). `20261207000311` funding 260B 불변.
- 정상 외화·환산 보존: `IND-01`·기존 골든/전체 시험 PASS. 통화 선언 없는 문서의 기준환율 칸 유지(**IND-04** PASS).
- **결함(M01)**: `CURRENCY_SECTION_BOUNDARY`(funding.ts:29)의 번호 절 표제 대안 `\d+(?:-\d+)?\.\s*[가-힣A-Za-z]` 가 `$` 앵커 바로 앞에 있어 **한 글자 표제(`1. 가`)만 매치**한다 → `1. 사채의 종류`·`4. 자금조달의 목적` 같은 번호 절 표제가 경계로 전혀 작동하지 않는다. `sectionTextAt`(funding.ts:31-45)은 선언 줄에서 앞으로 다음 "경계"까지를 절로 잡으므로, DR 발행 결정 절이 호스트 **앞**에 오는 서식에서 DR 절이 호스트까지 덮여 호스트 260B 가 USD 로 환산된다(**IND-02** FAIL: 392,574,000,000,000·USD·1509.9·foreign 260B).
- `recipients.ts:56-80` 통화·환율을 current scope 한정 — 실문서·반례 확인.
- 반증 확인: `realignFundsWithFunding`·`scopedLastTextNumber`(funds purpose 경로)는 변경 없음, 33코호트 `fundingAmount` 변화 0·골든 기대값 PASS.

### J2. 트랜치·조달금액 — **통과**
- `roundIdentityOf`·`prospectusTrancheTotal`(회차 요약 동일성·상세 보존·중복 null·누락 null·2% 대체 제거), `bondFundingAmount`(역할값 distinct 1), `generalFundingAmount`(목적 합계 라벨만·상충 null·목적 합 폴백), 표지 개별증권 필터(트랜치 블록 안·`각 사채의 금액`·트랜치 권면과 동일값).
- 내 반례: **IND-05**(같은 상세 회차 상충 중복 → 명시 260B 유지; v2.2 20B), **IND-06**(타 요약 회차만 → 260B), **IND-07**(트랜치 블록 안 총액 행 배제 → 합산 260B), **IND-08**(같은 역할 권면총액 상충 → null; v2.2 12B), **IND-09**(단일 증권 정정 전후 → 마지막 260B), **IND-10**(다회차 표지 트랜치별 반복 → 합산 260B) 전부 PASS.
- 실문서: 33코호트 fundingAmount 변화 0(다회차 3건 260B·390B·150B 유지), 골든 기대값 PASS.

### J3. 인용 종료·복귀(R3) — **통과**
- `findZ90UReturnLine`(R1 인용 표제·R2 서술·R3 호스트 번호 절)·`citedNumberedLabels`(피인용 내부 동일 표제 배제)·경로 B(`PAST_HEADING_RULES`) 동등·`findZ90CEnd` 연속 동반·추이표 120줄 `atLimit`·날짜 라벨 공백 이스케이프·`findOwnTitle` 전 서식(철회·`[기재정정]`).
- 내 반례: **IND-11**(`4. 자금조달의 목적` R3 → confirmed −10; v2.2 undetermined), **IND-12**(`[기재정정]` 표지 + R3 → confirmed −10), **IND-13**(비정형 번호 표제 → undetermined 유지), **IND-14**(피인용 내부 동일 표제 → 배제), **IND-15**(`[기재정정]` 전환사채 표제 → spanZones []·funding 10B·conv 10,000, v2.2 는 Z90-2 전체 덮임) PASS.
- 관찰(케이스화 안 함): bond 서식에서 R3 복귀는 스팬 축소로 작동하나, 복귀 뒤 같은 역할의 권면총액이 다시 나오면 "같은 역할 상충 → null"(funding null)이 되어 v2.2(10B)와 달라진다 — 규칙대로의 보수 동작.

### J4. 옵션 계약·파생 — **통과**
- `classified.call.sectionText` 한정·전체 폴백 제거·`인수금액의`/`배정비율` 패턴 제거·인수대가 문맥 제외·명시 최대금액(`Call Option` 괄호) 우선.
- 내 반례: **IND-16**(타 계약 `최대 300,000,000원 (Call Option 관련 수수료)` + `제3자의 성명 : 김철수` → limitRate 30%·maxAmount 30B·designatedParty null; v2.2 300M/김철수), **IND-17**(과거 인용 30% + 현재 무한도 절 → null/null), **IND-18**(지정 당사자 미정 상태 유지), **IND-19**(명시 최대 50B 우선) PASS.
- 실문서: 33코호트 callOption 12문서 rate/max 제거(`hasCallOption` 유지), 정상 `20250714000377` 0.5%·350,000,000 보존 — 내 재파싱으로 확인.

### J5. 철회 상태·사유 — **부분(MAJOR M02)**
- `currentDocumentText ?? documentText` 로 isWithdrawal·withdrawalReason·withdrawalTarget 한정, 표제 검사도 현재 구역 앞 300자. `findOwnTitle` 철회 서식 적용.
- 내 반례: **IND-21**(첫 300자 인용 철회 표제 → false; v2.2 true), **IND-22**(철회 제목 + 인용 사유뿐 → reason null; v2.2 오염 사유) PASS. 33코호트·골든 withdrawalReason 변화 0(정상 철회 보존).
- 실측 형제 변화(보고 누락): 코호트 2문서 `withdrawalTarget.recipient` 오염 문구(`별 선정경위, 거래내역, 배정내역 등】`) 제거 — 개선.
- **결함(M02)**: 철회 문서(`form=withdrawal`, hostEventType=`unknown`)에서 과거 인용 표제가 본문 앞에 오면, `findCitationSpanEnd`(document-attribution.ts:347) 가 인용 종료 경계를 찾지 못해 Z90-2 가 문서 끝까지 덮는다(내 관측: `Z90-2:1-5` 전체). J5 가 `withdrawalReason` 을 current scope 에서만 읽게 바뀐 탓에 현재 사건의 `3. 철회 사유` 까지 배제되어 **null**. v2.2 는 전체 문서에서 읽어 사유를 보존(앞 인용 문구가 섞이긴 함) → **v2.2 PASS→v2.2.1 FAIL 회귀 1건**(**IND-20**). `hostEventType==="unknown"` 이라 번호 절 R3 복귀도 적용되지 않는 점이 겹친다.

### J6. 전환가격·신주 수 — **통과**
- 평문 폴백 `scopeText` 한정·복수 평문 상충 null(`conversionUndeterminedConflict`)·`hasNumberToken` 토큰 경계·`lastConsistentBondRowTerms` 역할 머리글 표 한정(열 위치·산술 일치)·모든 후보 `scopeMainDoc`/`scopeText`.
- 내 반례: **IND-23**(사채 단어 포함 무관 재무표 3숫자 + 정확 산술 일치 → shares null; v2.2 1,000,000), **IND-24**(역할 머리글 표 정상 행 → 1,000,000 채택; v2.2 null), **IND-25**(평문 2개 상충 → null; v2.2 5,000), **IND-26**(상충이지만 산술로 하나 입증 → 5,000) PASS.
- 실문서: 33코호트 conv/shares 변화 0(20201014000275 제외), 골든 기대값 PASS.

### J7. 상세 회차·합병보정·정합 — **통과 (보고 누락 MINOR m01)**
- `parseMergerAdjustmentRows`: `roundKey` 보존·상세 정규식·Map 중복 제거 철회(후보 전부)·비율 `<1` 제거·절 종료 경계(`nextSectionAt`).
- `dart-client.ts` 후처리: 현재 scope 파싱·`detailedRoundKey` 동일성(상위↔상세 비혼용)·값까지 같은 중복만 병합·`conversionBasis{termsUndetermined, conflict}` 사후 승격 차단(dart-client.ts:3031).
- `guards.isCanonicalIssueRound` 상세 회차 허용, `normalizeRoundConsistency` 근거 기반 정합(structured-align.ts:30-75).
- 내 반례: **IND-27**(상세 317-1 문서 + 317-1/317-2 행 → 317-1 만 적용, issueRound 317회·exact `제317-1회 …`), **IND-28**(요약 317 문서 + 상세 행만 → 미적용), **IND-29·30**(상세 3행 상충 정방향/반전 → 둘 다 미적용, 순서 무관), **IND-31**(EXT-V22-10 미확정 사후 승격 차단; v2.2 25,000 승격), **IND-32**(소규모 30→15 적용; v2.2 미적용), **IND-33**(EXT-V22-17 근거 기반 정합: 회차 null·명칭 보존; v2.2 회차 317회·명칭 삭제) PASS.
- 정상 보존: 회차 일치 문서 그대로, `20260513000874` 등 골든 PASS.
- 관찰: `detailedRoundKey` 후보 정규식(`structured-context.ts:138-147`)은 `2026-1-1` 같은 연도 기반 3단 표기에서 `1-1` 을 뽑을 수 있다(실문서에서 발생 미관찰, 합병 행 파서 `^제\s*\d{1,3}…회` 도 4자리 회차는 못 읽어 현재로선 영향 0).
- **공개 `issueRound` 판단은 §5**.

### J8. 할인율 후보 동등 — **통과**
- Z08 `signExplicit: signOf(raw)`(pricing-discount.ts:419-427), `qualifierContextOf` 앞 절 제목·각주 인용 구역 배제, 각주 `^(주N)` 앵커·같은 구역만(structured-readers).
- 내 반례: **IND-34**(Z08 `+10%` → confirmed 10), **IND-35**(인용 구역 앞 절 제목 배제 → −10%) PASS. 전체 시험·골든 PASS.

### J9. 시험·증거·보고 — **부분(MINOR m01·m02)**
- `01-CONTRACT-COVERAGE-MATRIX.md`(J1~J9 + EXT-V22-01~20 대응표, 상태 구분), `04-ERRATA-V22-REPORTS.md`(DOC-01~12), `02`·`03` 문서 존재 확인. DOC-04(adv34 32/34) 내 하네스 실행과 일치. `changed-files.txt` 표기 정상(DOC-10 취지 반영).
- 골든 신규 3필드: 실문서 `20260513000874` 를 두 dist 로 직접 파싱 — v2.2 는 recipients `["배정주식수 (주)"]`·subscribers 동명·rejected true, v2.2.1 은 `[]`·`[]`·false, funding 20,443,500,000·issuePrice 2,655·newShares 7,700,000 불변 — 보고 §4.4 와 일치(개선). 내 실문서 가드 반례 **IND-37** PASS.
- X06 형제 `treasuryBondAcquisition.issueRound` 변화: 하네스에서 확인(§3-2). 추가로 33코호트에서 형제 변화가 더 있음(§6-1) — 보고 누락(MINOR m01).
- 신규 제품 회귀시험 41건이 계약별로 흩어져 있지 않고 `01` 대응표와 연결됨 — 적절.

---

## 5. 구현자 판단 요청 #1 (`structured.issueRound` 공개 표기 `317회` 유지 vs `317-1회`) 독립 평가

**결론: 공개 `issueRound` 를 기존 계약(요약 회차 `317회`)으로 두고 상세 회차를 내부 `detailedRoundKey` 로 보존한 판단은 타당하다.**

- 근거 ①: `guards.issueRoundLabel` 은 `317-1` → 앞 숫자 `317회` 로 정규화하는 기존 계약(연도형 `2026-1-1` 만 예외)이고 `isCanonicalIssueRound`·골든·`issueRoundLabel` 주석("126-1 = 제126회의 1차분 — 회차는 앞 숫자")이 같은 계약이다. 공개 필드를 `317-1회` 로 바꾸면 원장 `parseBondRound`·골든·다운스트림 키 계약 변경이 함께 필요하다(승인 범위 밖).
- 근거 ②: 내 반례로 상세 구조 보존의 **목적**(합병보정 행 매칭 동일 식별)이 공개 필드를 바꾸지 않고 달성됨을 확인했다 — IND-27(317-1 문서 → 317-1 행만 적용)·IND-28(요약 317 문서 → 상세 행 미적용)·IND-29/30(동일 상세 상충 순서 무관). 구현 주장은 실측으로 지지된다.
- 남는 관찰(INFO): 같은 문서에서 `issueRound` 는 `317회` 인데 `exactIssuanceName` 은 상세 표기(`제317-1회 무기명식 …`)가 된다(IND-27·29·30 실측). 두 공개 필드의 회차 상세 수준이 다르므로, 후속 소비자가 "회차 일치"를 문자열 비교로 판정하면 어긋날 수 있다 — 승인 범위 밖 계약 확인 사항으로 남긴다. 또 `isCanonicalIssueRound` 가 `317-1회` 를 허용하므로 다른 생산 경로가 상세 회차를 공개 필드에 넣을 여지가 열렸다(현재는 `issueRoundLabel` 정규화가 막음).

---

## 6. 보고·전이표·증거 정합성 대조

### 6-1. 33코호트 `structured` 전체 차이 — 보고 "부수 19건" ↔ 실측 **51필드/18문서** (MINOR m01)

내가 두 dist 로 33건을 재파싱해 `structured` 전체 객체를 깊이 비교했다(`results/cohort-structured-diff.jsonl`·`-summary.json`).

| 경로 | 필드 인스턴스 | 문서 수 | 내용 | 성격 |
|---|---:|---:|---|---|
| `callOption.limitRate` / `maxAmount` | 12 / 12 | 12 | 0.15%·0.30%·0.50%·0.70%·50%·100% 등 제거(null), `hasCallOption` 유지 | 보고 기재(J4 오염 제거) |
| `currency` / `exchangeRate` | 3 / 3 | 3 | USD→KRW, 1509.9→null (20260922000501·20261201000380·20261207000311) | 보고 기재(J1) |
| `issueRound`(최상위) | 1 | 1 | 20201014000275 `3회→null` | 보고 기재(J7 정합) |
| **`treasuryBondAcquisition.issueRound`** | **11** | 11 | `3회`·`11회`·`12회`·`154회`·`155회`·`317회`·`320회` 등 → null (20201014000275·20250714000377·20250718000540·20250908000204·20251124000234·20251127001280·20260130000664·20260205000556·20260916000455·20261201000380·20261207000311) | **보고 누락** — 형제 필드에 정합 규칙 일관 적용 |
| **`treasuryBondAcquisition.bondName`** | **7** | 7 | null → `제1회 무기명식 무보증 교환사채`·`제153회 전환사채`·`제8회 사모…` 등 | **보고 누락** — v2.2 가 지우던 명칭 복원(EXT-V22-17 취지) |
| **`withdrawalTarget.recipient`** | **2** | 2 | 오염 문구 `별 선정경위, 거래내역, 배정내역 등】` → null (20261019000362·20261023000435) | **보고 누락** — J5 scope 로 제거(개선) |
| **합계** | **51** | 18 | | |

- 보고 §4.1·`03` 전이표 §1.2 는 구현 스크립트가 관측한 31키(최상위 계열)만 비교해 19건으로 셌다. **누락 32필드**는 방향이 모두 "오염 제거·미확정/null·명칭 복원"이어서 정상정보 손실은 아니지만(내가 11문서 원문 문맥을 표본 확인: `제1회 … 교환사채` 행은 자기사채 취득 표, 회차 `317회` 는 호스트 발행 회차), `02` 안전분류의 "형제 오염 1건"·`03` "부수 19건" 수치는 부정확하다.
- `00` 보고·`03` 전이표의 핵심 14필드 변화 0 주장은 내 재실행과 일치(최상위 `issueRound` 는 그 14필드 밖).

### 6-2. `04-ERRATA` DOC-01~12 점검
- DOC-04(adv34 32/34): 내 하네스 실행과 일치. DOC-01/02/03(전이 33=개선 31·후퇴 2·조건부 14): v2.2 독립 검수 보고서의 실측과 일치. DOC-06·07·09·10·12는 서술·파일명·열거 정정으로 모순 없음. DOC-11(`v21-to-v22.diff` 줄 수)은 "바이트 기준 미확인" 스스로 명시.

### 6-3. 문서·결과 파일 소소한 관찰 (INFO)
- `results/cohort33-v221.jsonl` 은 구현 스크립트의 관측 31키만 담는다(§6-1 누락의 원인) — 다음 회차에는 전체 structured 지문을 함께 남기는 편이 좋다.

---

## 7. 독립 신규 적대 반례 38건 — 전부 내가 작성·실행

- 스크립트: `tests/indrev-v221-adv/adv-cases.mjs`(38건)·`adv-evaluate.mjs`·`run-adv.mjs`; 결과 `results/adv-indrev-v221.json`·`-v22.json`·`-v21.json`.
- 집계: **v2.2.1 PASS 35 / FAIL 3**, v2.2 PASS 17 / FAIL 21, v2.1 PASS 16 / FAIL 22.
  - v2.2 FAIL→v2.2.1 PASS **19건**: IND-01, 03, 05, 08, 11, 12, 15, 16, 21, 22, 23, 24, 25, 27, 31, 32, 33, 37, 38.
  - v2.2 PASS→v2.2.1 FAIL **1건**: **IND-20**.
  - v2.2·v2.2.1 공통 FAIL: IND-02(단 v2.2 는 금액 260B 보존·v2.2.1 은 392.57T 로 악화), IND-36.
  - 위 19건의 v2.1 결과: 17건은 v2.1 도 FAIL(IND-01·03·05·08·15·16·21·22·23·24·25·27·31·32·33·37·38), IND-11·12 는 v2.1 PASS→v2.2 FAIL→v2.2.1 PASS(회귀 후 회복).
  - v2.1 FAIL→v2.2 PASS→v2.2.1 PASS 유지 3건: IND-13·14(v2.1 은 Z90-U 없이 -10 오확정)·IND-17(v2.1 은 인용 30% 오채택).

| ID | 영역 | 겨냥 | 기대 | v2.1 | v2.2 | **v2.2.1** | v2.2.1 실측 |
|---|---|---|---|---|---|---|---|
| IND-01 | J1 | 같은 절 USD ≥10억(임계값 제거) | USD 환산 보존 | F | F | **P** | 2,264,850,000,000·USD·1509.9·foreign 1.5B |
| IND-02 | J1 | DR 절이 호스트 앞(번호 절 경계) | 260B·KRW·fx null | F | F | **F** | **392,574,000,000,000·USD·1509.9·foreign 260B** (M01) |
| IND-03 | J1 | DR 절이 호스트 뒤 대조 | 260B·KRW | F | F | **P** | 260B·KRW·null |
| IND-04 | J1 | 통화 선언 없음+기준환율 칸 | KRW·fx 1509.9 유지 | P | P | **P** | 500M·KRW·1509.9 |
| IND-05 | J2 | 같은 상세 회차 상충 중복 | 명시 260B | F | F | **P** | 260B |
| IND-06 | J2 | 타 요약 회차 트랜치만 | 명시 260B | P | P | **P** | 260B |
| IND-07 | J2 | 트랜치 블록 안 총액 행 | 합산 260B | P | P | **P** | 260B |
| IND-08 | J2 | 같은 역할 권면총액 상충 | null | F | F | **P** | funding null·conv 10,000 |
| IND-09 | J2 | 단일 증권 정정 전→후 | 마지막 260B | P | P | **P** | 260B |
| IND-10 | J2 | 다회차 표지 트랜치별 반복 | 합산 260B | P | P | **P** | 260B |
| IND-11 | J3 | R3 복귀 `4. 자금조달의 목적` | confirmed −10 | P | F | **P** | confirmed −10 |
| IND-12 | J3 | `[기재정정]`+R3 복귀 | confirmed −10 | P | F | **P** | confirmed −10 |
| IND-13 | J3 | 비정형 번호 표제 | undetermined | F | P | **P** | undetermined |
| IND-14 | J3 | 피인용 내부 동일 표제 | undetermined | F | P | **P** | undetermined |
| IND-15 | J3 | `[기재정정]` cb 표제 | span 0·funding 10B | F | F | **P** | spanZones []·10B·conv 10,000 |
| IND-16 | J4 | 타 계약 최대금액·제3자 삽입 | 30%·30B·party null | F | F | **P** | 30%·30,000,000,000·null (v2.2: 300M·김철수) |
| IND-17 | J4 | 인용 30%+현재 무한도 절 | rate/max null | F | P | **P** | has true·null·null |
| IND-18 | J4 | 지정 당사자 미정 상태 | 미정 값 | P | P | **P** | `미정 (발행회사 또는 지정 제3자)` |
| IND-19 | J4 | 명시 최대금액 우선(50B) | max 50B | P | P | **P** | 50,000,000,000 |
| IND-20 | J5 | 정상 철회+앞선 인용 사유 | 사유 포함 | P | P | **F** | **withdrawalReason null** (M02) |
| IND-21 | J5 | 첫 300자 인용 철회 표제 | isWithdrawal false | F | F | **P** | false (v2.2: true) |
| IND-22 | J5 | 철회 제목+사유는 인용에만 | reason null | F | F | **P** | true·null |
| IND-23 | J6 | 사채 단어 재무표+정확 산술 | shares null | F | F | **P** | conv 10,000·shares null (v2.2: 1,000,000) |
| IND-24 | J6 | 역할 머리글 표 정상 행 | shares 1,000,000 | F | F | **P** | 1,000,000 (v2.2: null) |
| IND-25 | J6 | 평문 전환가액 2개 상충 | null | F | F | **P** | null (v2.2: 5,000) |
| IND-26 | J6 | 상충 2개 — 산술로 입증 | 5,000 | P | P | **P** | 5,000 |
| IND-27 | J7 | 상세 317-1 문서·2행 | 317-1만 적용 | F | F | **P** | conv 20,001·shares 2M·issueRound 317회·exact 제317-1회 |
| IND-28 | J7 | 요약 317 문서·상세 행만 | 미적용 | P | P | **P** | postMerger null·conv 10,000 |
| IND-29 | J7 | 상세 3행 상충 정방향 | 미적용 | P | P | **P** | null·conv 10,000 |
| IND-30 | J7 | 상세 3행 상충 반전 | 미적용 | P | P | **P** | null·conv 10,000 |
| IND-31 | J7 | EXT-V22-10 미확정 사후 승격 | null | F | F | **P** | conv null·postMerger null (v2.2: 25,000) |
| IND-32 | J7 | EXT-V22-12 소규모 주식수 | 15 적용 | F | F | **P** | conv 20,000·shares 15·postMerger 15 |
| IND-33 | J7 | EXT-V22-17 근거 기반 정합 | 회차 null·명칭 보존 | F | F | **P** | null·`제1회 무기명식 무보증 교환사채` |
| IND-34 | J8 | Z08 정정표 +10% | confirmed 10 | P | P | **P** | confirmed 10 |
| IND-35 | J8 | Z08 인용 앞 제목 문맥 배제 | confirmed −10 | P | P | **P** | confirmed −10 |
| IND-36 | J9 | 일반공모 정정표 머리글 라벨이 이름 칸 | 대상자에서 제외 | F | F | **F** | recipients `["배정주식수 (주)"]` (m02) |
| IND-37 | J9 | 실문서 골든 픽스처(20260513000874) | 오염 대상자 제거 | F | F | **P** | recipients []·20,443,500,000·7,700,000주·2,655 |
| IND-38 | J7 | 타 회차(제12회) 합병보정 절 삽입 | 미적용·신주수 누출 차단 | F | F | **P** | postMerger null·conv 10,000·shares null·issueRound 10회 (v2.2: shares 1,000,000 누출) |

---

## 8. 발견 사항 (재현 입력 → 실제 → 기대 → 파일:줄)

### BLOCKER — 없음

### MAJOR

#### REV221-M01 · J1 통화 경계 정규식 결함 — 타 사건 절이 호스트 앞에 오면 호스트 조달금액이 외화로 환산 오확정
- **위치**: `patched/src/dart-bot/parse/structured-fields/funding.ts:29` `CURRENCY_SECTION_BOUNDARY` — 대안 `\d+(?:-\d+)?\.\s*[가-힣A-Za-z]` 뒤에 바로 `$` 가 붙어 **한 글자 표제만** 매치(번호 절 표제가 경계로 작동하지 않음). 같은 파일 `:31-45` `sectionTextAt`(선언 줄 기준 앞뒤로 "경계"까지), `:401-407` `fundingInSameSection`·`attributedCurrency`.
- **입력/실제(v2.2.1)** — 내 반례 **IND-02** (`tests/indrev-v221-adv/adv-cases.mjs`):
  `<P>증권신고서(채무증권)</P>\n<P>2. 증권예탁증권(DR) 발행 결정</P><P>통화 : USD : US Dollar</P>${기준환율등 1,509.90, DR 발행총액 26,507,100,000}\n<P>1. 사채의 종류</P>${사채의 종류 제1회…, 권면총액 260,000,000,000}`
  → `fundingAmount 392,574,000,000,000`, `currency USD`, `exchangeRate 1509.9`, `foreignAmount 260,000,000,000`.
  (v2.2: `fundingAmount 260,000,000,000` 보존, `currency USD`·`exchangeRate 1509.9` 오염 — 환산 금액까지 악화.)
  같은 구조에서 DR 절이 호스트 **뒤**면 정상 KRW(**IND-03** PASS) — 결함은 "선언 절이 앞에 오고 그 뒤에 인식 가능한 경계 표제가 없는 경우".
- **기대**: `fundingAmount 260,000,000,000`, `currency "KRW"`, `exchangeRate null`, `foreignAmount null` (J1 계약: 통화 선언과 채택 조달금액이 같은 업무 사건 절 안일 때만 귀속. DR 발행 결정 절의 USD 는 별개 사건).
- **원인**: 번호 절 표제를 경계로 선언했으나 정규식 앵커 결함으로 죽은 대안이 됨. `sectionTextAt` 이 "다음 경계까지"를 절로 잡는 단방향 확장이라, 앞 절의 선언이 뒤 사건 절로 새어 나간다.
- **영향**: 합성 경계 입력 재현. 실측 33코호트·골든 63·하네스 116행에서는 미발생(3문서의 DR 절은 호스트 뒤에 있어 KRW 로 교정됨).

#### REV221-M02 · J5 철회 사유 소실 — 과거 인용 표제가 앞에 오면 Z90-2 가 문서 끝까지 덮어 현재 사건 사유가 빠진다
- **위치**: `patched/src/dart-bot/parse/structured-assemble.ts:462`(`const withdrawalText = currentDocumentText ?? documentText;`), `parse/document-attribution.ts:347` `findCitationSpanEnd`(인용 종료 경계 미성립 시 `line.length-1` 까지), `:504` Z90-2 스팬 확정, `:407-413` R3 는 `hostEventType !== "unknown"` 만(`withdrawal` 서식은 unknown).
- **입력/실제(v2.2.1)** — 내 반례 **IND-20**:
  `<P>주요사항보고서(유상증자 결정 철회)</P>${'주요사항보고서(전환사채 발행 결정)' (2023.05.08)}<P>과거 철회 사유 : 전환사채 인수인의 납입 불이행</P>${신주 종류·수/발행가 표}<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`
  → `isWithdrawal true`, **`withdrawalReason null`**, span `Z90-2:1-5`(문서 끝까지).
  (v2.2: `isWithdrawal true`, 사유 보존 — 앞 인용 문구가 섞인 오염 상태이나 `시장 상황 악화로 인한 발행 취소` 포함.)
- **기대**: `isWithdrawal true` 이고 `withdrawalReason` 에 현재 사건의 `시장 상황 악화로 인한 발행 취소` 포함(J5 계약: 현재 사건 철회 사유 보존).
- **원인**: 철회 서식(`form=withdrawal`, hostEventType `unknown`)은 R3 복귀 표제가 없고, `3. 철회 사유` 같은 호스트 번호 절이 인용 종료 경계로 인정되지 않는다. J5 가 사유 추출을 current scope 로 한정하면서, 경계 미성립 구역 전체가 인용으로 빠졌다.
- **영향**: 합성 경계 입력 재현(정상정보 손실). 실측 33코호트·골든의 철회 사유 변화 0(정상 철회 보존 확인).
- **함께 볼 점**: `findCitationSpanEnd` 는 다른 서식에서도 인용 종료 경계 조건(호스트 서술·전체 문서명형 표제)이 없으면 같은 삼킴이 나므로, R3/번호 절 경계를 받는 서식과 인용 종료 규칙을 같이 손보는 것이 정석이다.

### MINOR

#### REV221-m01 · 보고·전이표의 관측 누락 — 33코호트 `structured` 차이 51필드(18문서) vs 기재 19필드
- **위치**: `03-TRANSITION-TABLE-v21-v22-v221.md` §1.2(19필드 표), `00` §4.1·4.3("부수 필드 19건", "형제 오염 1건"), `02` §2("형제 오염 1건"). 구현 스크립트 `tests/cohort33/cohort33_v221_one.mjs` 가 관측 31키만 저장해 `treasuryBondAcquisition.*`·`withdrawalTarget.*` 를 보지 못했다.
- **실측**: `tests/indrev-v221-adv/results/cohort-structured-diff-summary.json` — 18문서 51필드: callOption 24(12×2) · currency/exchangeRate 6(3×2) · issueRound 1 · **treasuryBondAcquisition.issueRound 11** · **bondName 7** · **withdrawalTarget.recipient 2**.
- **기대**: 전이표·안전분류에 51필드를 모두 분류(방향은 모두 오염 제거·미확정/null·명칭 복원 = 개선). 정상정보 손실은 아님(표본 확인: `제1회 무기명식 무보증 교환사채` 는 자기사채 취득 표 원문, `317회` 는 호스트 발행 회차).

#### REV221-m02 · 일반공모 표 머리글 라벨이 대상자 이름 칸에 들어오면 거르는 규칙 없음(잔존)
- **위치**: `patched/src/dart-bot/parse/structured-readers.ts:848` `RECIPIENT_HEADER_LABELS`(배정주식수 없음)·`:876` `RECIPIENT_TABLE_LABEL_PATTERN`·`:1100-1116` `recipientTableMismatch`·`:1265-1285` 단일 대상자 폴백.
- **입력/실제** — 내 반례 **IND-36**: 지분증권 일반공모 + 정정표 머리글 `["납입예정일자","변경 사유","제3자배정 대상자","배정주식수 (주)","납입(예정)금액"]` 의 다음 행 이름 칸이 `배정주식수 (주)` → **recipients `["배정주식수 (주)"]`**, rejected false. (v2.2·v2.2.1 동일 실패 — 신규 회귀 아님.)
- **관련 사실**: 실문서 `20260513000874` 의 오염 행 제거(v2.2→v2.2.1)는 J2 `generalFundingAmount` 상충→null 로 `defaultAmount` 가 사라져 폴백 단일 대상자 채우기가 바뀐 **부수 결과**이며, 머리글 라벨을 거르는 가드가 생겨서가 아니다(같은 형태가 다른 서식에서 재발 가능). IND-37(실문서)은 PASS.
- **기대**: 대상자 이름 배열에 `배정주식수` 같은 열 머리글 라벨이 없다.

### INFO
- **REV221-i01** 무결성: MANIFEST 495/495, 불변 해시 4종 일치, diff 재적용 바이트 일치(v2.2→v2.2.1 src·test, v2.1→v2.2.1 src), 하드코딩 코드줄 0.
- **REV221-i02** 내 빌드 dist 3종이 문서값과 동일(`822f2757…`·`5f3cee52…`·`f7bb25f6…`).
- **REV221-i03** 전체 시험 1264/1206/56/2, 실패 이름 집합 v2.2·구현 로그와 차집합 0; 골든 스냅샷 불일치 8필드 == 보고; 제품 회귀 41/41.
- **REV221-i04** harness 116행 `evidenceValid:true`, 구현 결과와 행 diff 0; v2.2 대비 4행 관측 변화·상태 동일; 양성 대조군·CE-14 행렬 구현 결과와 동일.
- **REV221-i05** 재구성 adv30 3판본 11/16/30(구현 결과 diff 0). 원본/재구성 구분 기재 적절.
- **REV221-i06** 33코호트 독립 재파싱 33/33·구현 결과 불일치 0·핵심 14필드 변화 0·호스트 `fundingAmount`/`shares`/`conversionPrice` 변화 0.
- **REV221-i07** 관찰(비케이스): bond 서식 R3 복귀는 스팬 축소로 작동하나 복귀 뒤 같은 역할 권면총액이 다르게 다시 나오면 "같은 역할 상충 → null"(funding null)이 된다; `detailedRoundKey` 후보 정규식이 `2026-1-1` 같은 3단 표기에서 `1-1` 을 뽑을 수 있다(현재 행 파서가 4자리 회차를 못 읽어 영향 0).
- **REV221-i08** 관찰: `issueRound`(요약 317회)와 `exactIssuanceName`(상세 `제317-1회 …`)의 상세 수준 차이 — §5 참조(소비자 계약 확인 사항).

---

## 9. 미확인 · 환경 미실행 · 잔존 한계

1. **DB 필요 54건** — 로컬 PostgreSQL 부재로 미실행(v2.1·v2.2와 동일 조건·동일 54건). PASS 로 처리하지 않는다.
2. 적대 반례 38건은 대부분 **합성 입력**이다. M01·M02 의 경로는 실측 33코호트·골든 63·하네스 116행에서 관찰되지 않았다. 실운영 전수 코퍼스(수천 건)에서의 발생률은 측정하지 않았다.
3. v2.1 `MANIFEST.md` 는 행 형식이 달라 기계 검증하지 않았다(파일 무수정은 mtime·해시 기준선만 확인). v2.2→v2.2.1·v2.1→v2.2.1 diff 재적용으로 src 동일성은 확인.
4. `04-ERRATA` DOC-05(철회사유 제거 10건 열거)·DOC-08·DOC-11 은 v2.1 원문 재파싱 없이 문서 서술 정합만 봤다(문서 자체가 v2.2 독립 검수 실측을 인용).
5. `harness-v41` 기대 파일·기존 시험 기대는 무수정 원칙으로 변경하지 않았다(설계 전이 4항목·X06 invariance FAIL 판단은 v2.2 검수 결론 유지).
6. 실패 56건 중 "DB 부재 54건" 구분은 구현 로그·오류 문자열(`DATABASE_URL`·`ECONNREFUSED`)로 확인했고, 이름 단위 개별 재집계는 하지 않았다.

---

## 10. 권고 (판정 조건)

1. **REV221-M01**: `funding.ts:29` `CURRENCY_SECTION_BOUNDARY` 의 번호 절 대안을 고칠 것 — 예: `\d+(?:-\d+)?\.\s*[가-힣A-Za-z].*` 또는 전체 매치 대신 접두 검사. 아울러 선언 절이 "다음 경계까지" 확장되는 단방향 구조의 위험(표지·`모집 또는 매출` 줄도 경계 후보로 보거나, 절 길이 상한·`currentDocumentText` 상한)을 검토. 회귀 반례 IND-02·IND-03 보존.
2. **REV221-M02**: 철회 서식에서 인용 종료 경계를 보강할 것 — 호스트 번호 절 표제(`^\d+\.\s*…`)를 인용 종료로 인정(철회 서식 포함)하거나, `findCitationSpanEnd` 의 `hostEventType==="unknown"` 경로에도 번호 절 표제 복귀를 허용. 회귀 반례 IND-20·IND-21·IND-22 보존.
3. **REV221-m01**: `03` 전이표·`02` 안전분류·`00` §4 를 51필드(18문서) 기준으로 정정(또는 부록DOC). 다음 회차 코호트 스크립트는 `structured` 전체 지문(`structuredHash`)을 함께 저장.
4. **REV221-m02**: `RECIPIENT_HEADER_LABELS`/`RECIPIENT_TABLE_LABEL_PATTERN` 에 `배정주식수(주)` 같은 열 머리글 패턴을 추가하거나 이름 칸 값이 머리글 패턴에 맞으면 거부. 회귀 반례 IND-36·IND-37 보존.
5. **구현자 판단 #1(issueRound)**: §5 결론대로 공개 계약 유지 타당. `exactIssuanceName` 와의 상세 수준 차이는 후속 계약 확인 항목으로 남길 것.
6. 두 MAJOR 모두 합성 경계 입력이다. 수정 후 다시 전체 시험·하네스·코호트를 돌려 회귀 0 임을 확인한 뒤 `#167031` 완료 처리할 것.

---

## 11. 증거 목록

### 영구 보존 — `downloads/dart-main-d03-v221-impl-20261225/tests/indrev-v221-adv/` (`SHA256SUMS.txt` 37파일 검증)
- `README.md` — 폴더 안내·요약
- `adv-cases.mjs`(38건 입력·기대)·`adv-evaluate.mjs`(관측·대조)·`run-adv.mjs`(실행기)
- `results/adv-indrev-v221.json`·`-v22.json`·`-v21.json` (+ `.log`)
- `results/cohort-mine.jsonl`·`cohort-structured-diff.jsonl`·`cohort-structured-diff-summary.json`
- `results/integrity-manifest-check.txt`·`tsc.log`·`build-v221.log`·`build-v22.log`·`build-v21.log`
- `results/full-node-test-v221.log`·`full-node-test-v22.log`·`fails-v221.json`·`fails-v22.json`·`fails-v221-impl-log.json`
- `results/d03-v221-product-test.log`·`harness-v221-run.json`·`harness-run.log`·`pos-controls.json`·`pos-controls.log`·`ce14-matrix.json`·`ce14-matrix.log`
- `results/adv30-mine-v21.json`·`-v22.json`·`-v221.json` (+ `.log`)
- `results/commands.txt` — 재현 명령 전부

### 삭제한 임시 폴더 `/workspace/.tmp/d03_v221_indrev/` (브리프에 따라 정리)
- `dart/`·`dart-v22/`·`dart-v21/` — 내 격리 빌드 3종(원본 사본 + 각 판본 patched 덮어쓰기, `tsc`·`build` 결과)
- `applycheck/` — diff 재적용 대조, `harness/` — 하네스 사본, `adv30/` — 재구성 30건 사본
- `manifest_check.mjs`·`cohort_mine.mjs`·`diff_all.mjs`·`diff_structured.mjs`·`probe_*.mjs`·`explore*.mjs` — 보조 스크립트
- 위 폴더 전체 삭제 완료. 영구 보존이 필요한 결과·로그는 삭제 전에 `tests/indrev-v221-adv/results/` 로 복사했다.

### 최종 상위 지문
- `FINAL-MANIFEST-V221.md` — 기존 `MANIFEST.md`(495파일, 무수정) + 신규 `11-D03-V221-INDEPENDENT-REVIEW.md` + `tests/indrev-v221-adv/**` + 기존 `MANIFEST.md` 자체의 SHA256 을 기록.
