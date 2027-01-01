# D-03 v2.2.2 독립 적대 재검수 보고서

- **작성일**: 2026-12-26 (KST)
- **검수자**: 구현 담당자(`🛠️-d-03-v2-2-2-격리-보완-구현`)와 분리된 독립 적대 재검수(별도 컨텍스트 · 별도 격리 사본 · 별도 빌드)
- **대상 산출물**: `downloads/dart-main-d03-v222-impl-20261226/` (`00`~`04`, `MANIFEST.md` 508파일, `changed-files.txt`, `patched/`, `diffs/`, `logs/`, `results/`, `tests/v222-enhanced-eval/`)
- **비교 기준**(불변, 내가 직접 재계산):
  - v2.2.1 `downloads/dart-main-d03-v221-impl-20261225/` — dist `822f2757…c7621`, `MANIFEST.md` 495/495, `FINAL-MANIFEST-V221.md` 53/53
  - v2.2 `downloads/dart-main-d03-v22-impl-20261225/` — `MANIFEST.md` 27/27
  - `harness-v41` `results/EXPECTATIONS.v41.json` `418df5a7…0a563` · `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`
- **승인 근거**: `#167232` (`v7.0` §16 K1~K5 + `v7.1` §15 `EXT-V221-01~16`) · 본 검수 브리프 `handoffs/🔍-d-03-v2-2-2-독립-적대-재검수/plan.md`
- **검수 작업 폴더**: `/workspace/.tmp/d03_v222_indrev/` — 브리프에 따라 핵심 명령·수치·증거를 `tests/indrev-v222-adv/` 에 영구 보존한 뒤 **삭제 완료**. 영구 보존 폴더는 `downloads/dart-main-d03-v222-impl-20261226/tests/indrev-v222-adv/` (스크립트·케이스·결과·로그·`README.md`·`SHA256SUMS.txt`).

---

## 0. 판정

> ## **CONDITIONAL PASS**
>
> - **BLOCKER: 0건** — 무결성 508/508 SHA256 일치, diff 재적용 바이트 일치(8 src + 1 test), 불변 기준선 4종 일치, 하드코딩 코드줄 0,
>   내 격리 빌드 dist `c9a3fc81…27c5` 재현, `tsc`·`build` exit 0, 제품 회귀 37/37·41/41, 원본 독립 38건 38/38(v2.2.1 35/38),
>   강화 평가기 v2.2.2 exit 0 · v2.2.1 음성 대조 exit 1, 전체 시험 1264/1206/56/2(실패 이름 집합 차집합 0), 심층 감사·재실행이 구현 보고와 1:1 일치.
>   실측 코퍼스(33코호트 · harness 116행 · 골든 63)에서 v2.2.1→v2.2.2 **변화 0**.
> - **MAJOR: 7건** — 모두 **합성 경계 입력에서 재현된 K1~K4 코드 경로의 결함**이며, 실측 코퍼스(33 · 116 · 63)에서는 발생 없음.
>   1. **REV222-M01 (K1)** 유상증자 `purposeSectionAt` 이 `documentText.search` **첫 문구**를 위치로 삼아, 앞선 타 사건 절(DR)에 `자금조달의 목적` 문구가 있으면 그 절의 USD·환율이 KRW 조달금액에 결합 → **5,000,000,000 → 7,549,500,000,000 (×1,509.9) 오환산** (IND222-01, v2.2.1 대비 **악화** — 금액은 보존되던 것이 환산으로 바뀜).
>   2. **REV222-M02 (K1)** `bondFundingOriginIndex` 의 `chosen = matches.find(...)` 가 **같은 금액이 앞선 타 사건 절에도 있을 때 첫 매치**(DR 절의 `교환대상 사채의 권면총액 (원)`)를 원문 위치로 잡아 **260,000,000,000 → 392,574,000,000,000** (IND222-02; REV221-M01 계열 잔존 — 절 경계는 고쳐졌으나 위치 선택이 남음).
>   3. **REV222-M03 (K1)** 새 `CURRENCY_SECTION_BOUNDARY` 의 번호 절 대안이 **표의 번호 붙은 데이터 행**(`1. 사채의 권면총액 (원) | 1,500,000,000`)을 절 경계로 오인 → 같은 절의 USD 선언·환율이 끊겨 **정상 환산 2,264,850,000,000 → 1,500,000,000(KRW)** (IND222-05, v2.2.1 PASS→v2.2.2 FAIL 회귀).
>   4. **REV222-M04 (K1)** 통화 선언이 번호 절 안에 있고 기준환율 표가 표지(문서 머리)에 있으면, 596행 `bindingTexts` 가 **origin 절만** 읽어 환율 후보 0 → 같은 정상 환산이 **2,264,850,000,000 → 1,500,000,000** (IND222-07, 회귀).
>   5. **REV222-M05 (K4)** 새 열형(columnar) 전환가액 판독(conversion.ts:148-188)이 **행의 회차·문서 회차를 확인하지 않고** role 헤더 표의 가격 열을 모으며, 후보가 둘 이상이면 산술 불일치 시 **첫 값 채택** → 미상환 표의 과거 회차 5,000 이 본문 현재가 12,000 을 덮고(IND222-28, 회귀), 상충 두 행(제1회 5,000 / 제2회 10,000, 문서 제2회)에서 **제1회 5,000 확정**(IND222-29, 회귀).
>   6. **REV222-M06 (K2)** 철회 대상이 **사채**(전환사채·교환사채 발행 결정 철회)인 서식은 `findOwnTitle`(document-attribution.ts:304-317)이 문서 표제를 자신의 표제로 잡지 못해 → `withdrawalTargetEventType` null → `hostEventType "unknown"` → 382행 경계 조건(`hostEventType !== "unknown"`) 불성립 → 앞선 과거 인용 뒤 `3. 철회 사유` 가 통째로 인용에 덮여 **withdrawalReason null** (IND222-15 · IND222-16; 유상증자 철회에서는 해소된 REV221-M02 가 사채 철회에서 잔존).
>   7. **REV222-M07 (K2)** 호스트 철회 사유 절이 같은 줄 콜론 형식(`3. 철회 사유 : 시장 상황 악화`)이고 그 앞에 Numbered 호스트 표 행이 없으면, `numberedSectionLabel`(416-425)이 `철회사유:시장상황악화` 를 만들어 `WITHDRAWAL_SECTION_RE`(432) 불일치 → 경계 미성립 → **withdrawalReason null** (IND222-19; 사유가 다음 줄에 따로 있으면 IND222-17 PASS, 표 행이면 IND222-18 · 20 PASS).
> - **MINOR: 4건** — ① **REV222-m01** 합병보정 경합 미적용 시 공개 `mergerAdjustment.rows` 가 적용되지 않은 유효 행을 그대로 노출하고, 원장 경로 `extractCorporateAction`(capital-actions.ts:199)은 범위 가드만 걸어 그 행으로 200 을 계속 채택 → structured(conv 10,000) 와 원장 리플레이(200) 불일치(IND222-41 · IND222-33). ② **REV222-m02** 강화 평가기 하네스 결함(§7). ③ **REV222-m03** `02-COHORT-51FIELD-GROUND-TRUTH.md` §3.1 의 `20261105000517` 근거 문구 오기(원문에 없는 문장 인용 — 실제 50% 출처는 `지분율이 50%를 초과하지 않지만`). ④ **REV222-m04** v2.2.2 폴더에 빈 잔여 디렉터리 `{logs,results,diffs,tests}` (brace-expansion 사고, 빈 폴더, MANIFEST 밖).
> - **INFO: 9건** (§8-4).
> - **신규 독립 적대 반례 41건**: v2.2.2 **31 PASS / 10 FAIL** · v2.2.1 **23 PASS / 18 FAIL**. 개선(v2.2.1 FAIL→v2.2.2 PASS) 12건 · **회귀(v2.2.1 PASS→v2.2.2 FAIL) 4건** · 양쪽 FAIL 6건 · 양쪽 PASS 19건.
> - **조건**: MAJOR 7건(특히 M01·M02 금액 오환산, M03·M04 정상 환산 소실, M05 전환가액 오확정 — 회귀 4건 포함)을 해소하거나 범위 외로 승인하지 않으면 v2.2.2 를 `#167232` 완료로 볼 수 없다. M06·M07 은 K2 경계 인식을 함께 손봐야 한다(호스트 사건 유형 파생을 표제 파싱에 기대지 말 것 + 콜론 이하를 라벨에서 분리).
> - **판정 원칙 구분**: 실문서 경로 확인(§3-5 · §4)은 33코호트·골든 63건·하네스 116행의 직접 재실행으로, 적대 반례(§5)는 내가 작성한 합성 입력 41건으로 확인한 것을 분리해 적었다.

---

## 1. 검수 방법과 격리

- 기존 v2.2.2 산출물은 **읽기 전용**으로만 사용했고, v2.2.2 폴더에는 신규 파일(`11-D03-V222-INDEPENDENT-REVIEW.md`, `FINAL-MANIFEST-V222.md`, `tests/indrev-v222-adv/**`)만 썼다. 작업 후 기존 `MANIFEST.md` 재검증은 **508/508 일치**.
- 격리 사본 `/workspace/.tmp/d03_v222_indrev/dart/`: 원본 `/workspace/dart`(HEAD `2d06f523…`, `.git`·`node_modules`·`reports`·`exports` 제외 복사, `node_modules` 심볼릭 링크)에 v2.2.2 `patched/src`·`patched/test` 를 덮어쓰고 **내가 직접** `npx tsc -p tsconfig.json --noEmit`(exit 0, 0바이트 진단) · `node ./build.mjs`(exit 0)를 실행했다.
  - 내 빌드 v2.2.2 dist: `c9a3fc818f4e6b43385a239fa4831b810a7faba8412c4cecf91ad83ec0bd27c5` — 보고·`MANIFEST.md`·`results/dist-sha256.txt` 와 일치.
  - 비교 기준선도 **내가 빌드**: v2.2.1 `822f2757d088bfb2b322983ce3d415e800912b337243c4cc97a93790c54c7621` — 일치.
- 하네스 `harness-v41` 은 원본 폴더에서 실행하지 않고 통째 복사(`/workspace/.tmp/d03_v222_indrev/harness`)에서 실행했다. `EXPECTATIONS.v41.json` 은 원본 경로를 읽기 전용으로 전달했고 실행 전후 sha256 동일(`418df5a7…0a563`).
- 실행 환경: Node v22.14.0 (`/workspace/.tools/node22/bin`), 로컬 PostgreSQL 없음(운영 DB 미접속).
- 영구 보존: 독립 반례·실행기·결과·로그 전부 `tests/indrev-v222-adv/` 에 남겼고, 임시 폴더는 삭제했다(§11).

---

## 2. 무결성·불변 대조 (전부 직접 계산)

| # | 대조 항목 | 결과 |
|---|---|---|
| 2-1 | v2.2.2 `MANIFEST.md` 전수 sha256·크기 | **508/508 일치, mismatch 0, missing 0**. on-disk 509파일 중 미기재 1개는 `MANIFEST.md` 자신. (`results/manifest-check-v222.json`) |
| 2-2 | v2.2.1 `patched/` 사본 + `diffs/v221-to-v222.diff` `git apply` | `git apply --check` OK, 적용 후 `patched/src` 와 **바이트 일치**(`diff -rq` 0). `--stat` = 8 files, +497/−127 (`changed-files.txt` 의 src 8파일과 일치) |
| 2-3 | v2.2.1 `patched/` 사본 + `diffs/v221-to-v222-test.diff` `git apply` | 적용 후 `patched/test` 와 **바이트 일치**. 신규 시험 1파일 `test/d03-v222-structural-correction.test.ts` +354줄 |
| 2-4 | `patched/test` ↔ 원본 `/workspace/dart` test | 기존 시험 파일 무수정(v2.2.1 과 같은 구성 — d03 계열 + 신규 `.ts` 1파일만 차이). diff 가 test 1파일 신규만 담음 |
| 2-5 | v2.2.1 `MANIFEST.md` · `FINAL-MANIFEST-V221.md` · v2.2 `MANIFEST.md` | **495/495** · **53/53** · **27/27** 일치 (mismatch 0, missing 0) |
| 2-6 | `harness-v41 EXPECTATIONS.v41.json` · `dart/tests/fixtures/parse/expectations.json` · `structured-snapshot.json` · `/workspace/dart HEAD` | `418df5a7…0a563` · `b7e1c4ba…ac424` · `a297d768…ba8` · `2d06f5234018261301610ca72474a69fda299223` — **전부 불변**(git status `?? BLOCKED.md` / `?? reports/` 만) |
| 2-7 | 하드코딩 전수 스캔 (추가 diff 줄 497줄 중 비주석 388줄) | 14자리 접수번호 0 · 회사명 0 · 실제 금액 리터럴 0. `배정주식수 (주)` 는 **주석 1건**(`structured-readers.ts:823` — "블랙리스트로 막지 않는다"는 설명)뿐. 코드 숫자 리터럴 15줄은 전부 기존/임계·정규식(`100..5_000_000`, `1..100_000_000_000`, `100_000_000`, `0.005`, `0.01`, `500`, `48` 등) |
| 2-8 | 승인 제외 범위 | 추가 줄에 `issuanceResult`·`invariants`·`service.ts`·`telegram`·`render(` **0건**. 변경 8파일 전부 `dart-bot/` 추출 계층 |
| 2-9 | 잔여 빈 디렉터리 | v2.2.2 루트에 빈 폴더 `{logs,results,diffs,tests}` 1개(파일 0, MANIFEST 밖) — REV222-m04 |

---

## 3. 독립 재실행 결과

### 3-1. 빌드·타입 체크·전체 시험·제품 회귀 (내 격리 빌드)

| 시험 | 결과 |
|---|---|
| `npx tsc -p tsconfig.json --noEmit` | **exit 0**, 진단 0 (`results/tsc.log` 0바이트) |
| `node ./build.mjs` | **exit 0**, dist sha `c9a3fc81…27c5` |
| 전체 `NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs` | **1,264 tests · 1,206 pass · 56 fail · 2 skip** — 구현 보고와 일치 |
| 실패 56건 이름 집합 | 내 실행 ↔ 구현 `logs/full-node-test-v221-reference.log` ↔ 구현 `logs/full-node-test.log` **차집합 0** (mine-ref 0, ref-mine 0, mine-impl 0) |
| 실패 56건 구성 | V21-12 설계 전이 1건 + 골든 스냅샷 1건 + DB 부재 계열 54건(v2.2.1 과 동일 이름 집합) |
| 골든 스냅샷 불일치 | **정확히 8필드** — `20260513000874` recipientDetails·recipientTableRejected·subscribers·withdrawalReason, `20260323001726` withdrawalReason, `20261202000387`·`20261202000394` correctionTableItems, `20261202000349` withdrawalReason. v2.2.1 과 동일(재캡처 없음) |
| 신규 제품 회귀 `test/d03-v222-structural-correction.test.ts` | **37/37 PASS** |
| v2.2.1 제품 회귀 `test/d03-v221-structural-correction.test.ts` | **41/41 PASS** |
| `test/dart-golden.test.mjs` | **14/14 PASS (diff 0)** |

### 3-2. `harness-v41` 격리 재실행

- 내 빌드 v2.2.2 dist 로 복사본 하네스 실행: exit 0 · **116행** · `evidenceValid:true` · `shapeErrors 0` · `schemaMissing 0` · `inputShaMismatchRows []` · `invalidExpectationRows []` · `parseTwiceEqual true` · `agreement 99/0`.
- 상태 분포: adv34 **32 PASS/2 FAIL**, indrev28 **27/1**, design-v2-conditional **3 CP**, ce01-15 **4/7 CP/3 CF/1 UND**, cev2-01-14 **11 CP/2 UND**, x06-regression **3/3**, manual-reference 17 REFERENCE_ONLY.
- 내 실행 ↔ 구현 `results/harness-v222-run.json`: **meta(generatedAt·dist 경로) 외 0 diff**. 내 실행 ↔ v2.2.1 `results/harness-v221-run.json`: **rows·summary 0 diff**(meta 제외) — 구현의 "행 단위 0차이" 주장과 일치.
- `EXPECTATIONS.v41.json` 실행 전후 sha256 동일.

### 3-3. 양성 대조군 · CE-14 대조 행렬 (probe 사본, IMMUTABLE 경로만 내 dist 로 치환)

- 양성 대조군: `realPass:true`(8문서·10행, 직접 4·파생 4), 변형 **11/11 FAIL** — 내 결과 ↔ 구현 `results/v41-positive-controls.json` **내용 동일**(distPath 제외).
- CE-14 행렬: `matrixMatches` 6/6, `matrixFailures []`, `matrixCoverInvariantFailures []`, `invarianceHolds:true`, `invarianceCheckCount 9`, `invarianceChecksPass:false`(v2.2.1 과 동일 의미), `distSha256 c9a3fc81…` — 구현 `results/ext-v2-e02-ce14-contrast-matrix.json` 과 내용 동일.

### 3-4. 원본 독립 38건 · 강화 평가기 · 재구성 적대 30건

- `tests/indrev-v221-adv/run-adv.mjs`(원본 무수정) 을 내 사본으로 복사해 내 빌드 2종으로 실행: **v2.2.2 38/38 PASS · v2.2.1 35/38 FAIL(IND-02·IND-20·IND-36)** — 구현 보고·v2.2.1 기록과 일치.
- `tests/v222-enhanced-eval/run-enhanced.mjs` 를 내 빌드로 실행: **v2.2.2 exit 0**(legacy 공식 38/38 · 강화 38/38 · 신규 42/42 · 관측 3 · 무효 0) / **v2.2.1 exit 1**(legacy 공식 35/38 · 강화 34/38 — IND-24 추가 FAIL · 신규 19/42, FAIL 23) — 구현 로그와 동일한 실패 목록.
- `tests/adv30-reconstructed/run-adv30.mjs` 사본 실행: **v2.2.2 30/30 · v2.2.1 30/30** — 구현 `results/adv30-v222.json`·v2.2.1 결과와 distPath 제외 **동일**.

### 3-5. 33코호트 독립 재파싱 (두 빌드, 33/33)

- 33건 전부 파싱 성공(오류 0). 내 v2.2.1·v2.2.2 산출 모두 `structured`+`attribution`+`resolution` JSONL sha256 **`408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5`** — 두 판본 동일, 구현 `results/cohort33-v222-full.jsonl` 과도 **바이트 동일**.
- 즉 v2.2.1→v2.2.2 실공시 33건 **0필드 변화**(구현 주장 일치). v2.2→v2.2.1 의 51필드 변화 분류(`02`)도 위 지문 기준으로 확인된다.

---

## 4. K1~K5 코드·구조 심층 감사 (내 재실행 + 반례 기준)

### K1 — 통화·환율·금액 귀속 (`funding.ts` · `structured-align.ts`) — **부분(MAJOR M01·M02·M03·M04)**
- 확인된 수정: `CURRENCY_SECTION_BOUNDARY`(35) 각 대안이 자체 줄 끝을 책임져 번호 절·로마숫자(`Ⅰ.`~`Ⅹ.`)·`제N부/편/장/절`·`[]`/`【】`·사건 표제가 경계로 작동(**IND222-09** 로마숫자 경계 v2.2.1 392T→v2.2.2 260B KRW 확인, **10·11** `제1부`·대괄호 경계 PASS). `section.includes(formatted)` 폐기·`numberTokenIndex` 완전 토큰 검사·`currencyDeclarationsIn` 전수 스캔·`exchangeRatesInText`(표 칸 + `<TE>` 인라인, **13** PASS)·`currencyPreambleRange` 문서 머리 규정·이미 원화 환산된 행의 이중 환산 차단(**12** PASS — v2.2.1 은 2.264T를 3.42e15로 이중 환산하던 것을 차단).
- **M01**: `purposeSectionAt = documentText.search(...)`(242)가 **첫 문구 위치**다. `readFundsPurpose` 의 실제 정본 절 선택(`sectionStart`, "5. 증자방식" 이 뒤에 오는 마지막 `4. 자금조달의 목적`)과 다른 위치를 origin 으로 삼는다 → 앞선 절(DR)에 문구가 있으면 그 절의 USD·환율이 결합(IND222-01). 통제군(문구가 문서 머리 또는 4. 절 뒤: IND222-03·04)은 PASS — 결함은 "앞선 절에 문구+USD 선언" 조건에서만.
- **M02**: `bondFundingAmount` 의 원문 위치 선택 `chosen = matches.find(...)`(299)가 distinct 1개일 때 **첫 매치**를 택한다. 같은 금액이 앞선 타 사건 절(DR 절 `교환대상 사채의 권면총액 (원)`)에도 있으면 그 위치가 선택돼 USD/환율이 결합(IND222-02). v2.2.1 도 같은 결과였으나(원인: 경계 결함), 경계 교정 후에도 **위치 우선순위 규칙 부재**로 잔존.
- **M03**: `\d+(?:-\d+)?\.\s*[가-힣A-Za-z]`(35)가 표의 번호 붙은 데이터 행을 절 경계로 오인. 금액 행이 `1. 사채의 권면총액 (원)` 이면 origin 절이 그 행 하나로 잘려 앞선 선언·환율이 비적격 → 정상 USD 환산 소실(IND222-05, 통제군 06 PASS).
- **M04**: `bindingTexts`(590-596)가 "선언이 문서 머리면 머리+origin 절, 아니면 **origin 절만**" — 선언이 번호 절 안(1. 사채의 종류), 기준환율 표가 표지(문서 머리)인 서식에서 환율 후보 0 → 환산 소실(IND222-07). 같은 문서에 기준환율을 절 안에 둔 통제(IND222-06)는 PASS.
- 반증/관찰: 통화 선언이 문서 머리에만 있고 번호 절 금액에 결합되는 규칙은 문서화대로 동작(IND222-08 PASS). v2.2.1 의 과거 결함(`\D`·이중 환산·TE 셀 미인식)은 해소 확인(IND222-12·13).

### K2 — 철회 서식 정상 사유 보존 (`document-attribution.ts`) — **부분(MAJOR M06·M07)**
- 확인된 수정: `withdrawalForm` 분리, `WITHDRAWAL_SECTION_RE`(432), `findCitationSpanEnd` 382-387 철회 전용 경계, `citedIsWithdrawal`(358), `seenNumberedLabels`, `findZ90UReturnLine` 전달. 유상증자 철회 + 표 행 `3. 철회 사유`(IND222-18 · 20), 과거 철회 문서 인용(IND222-21), 인용 없는 교환사채 철회(IND222-22), 서술 문단 경계(IND222-17) 모두 PASS. v2.2.1 FAIL→v2.2.2 PASS 3건(18·20·21).
- **M06**: 철회 대상이 전환사채·교환사채인 표제(`주요사항보고서(전환사채 발행 결정 철회)`)는 `findOwnTitle`(304-317, `hostShareCurrent=true` 로 호출)이 문서 표제로 인정하지 않아 `ownTitleIndex=-1` → `titleText` 는 `headerTitle`(관측: `"과거 사유 : 납입 불이행"`)뿐 → `withdrawalTargetEventType` null(732-738) → `hostEventType "unknown"`(739) → 382행 조건 불성립 → 경계 미성립, `withdrawalReason null`(IND222-15 표 행·IND222-16 문단). 서술 문단이 끼면 `isHostNarration` 이 대신 경계를 서서 PASS(IND222-17).
- **M07**: `numberedSectionLabel`(416-425)은 `|` 로만 첫 칸을 잘라 `3. 철회 사유 : 시장 상황 악화` → `철회사유:시장상황악화` 라벨을 만든다 → `WITHDRAWAL_SECTION_RE`(432) 불일치. 호스트의 다른 번호 표 행(예 `1. 신주의 종류와 수 | …`)이 앞에 있으면 거기서 인용이 끝나 우연히 PASS(V222-19·IND222-20)하지만, 없으면 경계 미성립 → 사유 null(IND222-19).
- `withdrawalReason` 선두 구두점(`": "`·`"· "`)은 추출값에 유지됨(강화 평가기 normalize 로 비교) — 문서화대로. `isWithdrawal` 과 사유는 같은 현재 구역에서 생성됨(확인).

### K3 — 대상자 역할 적격성 (`structured-readers.ts`) — **통과**
- `isRecipientRoleLabel(value, headerCells)` — 같은 표 머리글 칸·역할 어휘+괄호 단위 판정, 데이터 행 단위 건너뜀, 자격 괄호 제거 뒤 재검사, 단일 대상자·subscribers 폴백 적용.
- 내 반례: **IND222-23**(역할 라벨 변형 4종 + 정상 1명 → 정확히 `["가상투자조합"]`; v2.2.1 `["주식수(주)","배정주식수(단위:주)"]`), **24**(`가상관계사` 보존), **26**(전 행 라벨 → `[]`) PASS. **25**(자연인 `김일자`)·**27**(단일 폴백 `배정주식수(주)`) PASS — 오배제 없음.
- 코드리뷰: `RECIPIENT_ROLE_LABEL_RE` 는 한정 접두(배정·발행·…·정정) + 역할 어휘 앵커라 일반 법인·자연인 이름을 잡지 않는다. 블랙리스트 성격 리터럴 없음.

### K4 — 추가 표적 교정 (`structured-readers.ts` · `structured-context.ts` · `capital-actions.ts` · `dart-client.ts` · `conversion.ts`) — **부분(MAJOR M05 · MINOR m01)**
- `lastConsistentBondRowTerms`: `</TABLE>` 마다 초기화, 단순 누락 행 산술 대체 금지, 실제 병합 행(칸 수<머리글 또는 rowspan/colspan) 유일 쌍만. 내 반례 **IND222-39**(shares `-`, 행 길이=머리글 + 다른 칸 1,000,000 → shares null; v2.2.1 1,000,000) PASS · **36**(머리글 행 colspan, 데이터 정렬 → 보존) PASS · **40**(ROWSPAN 병합 유일 쌍 → 보존) PASS.
- `detailedRoundKey`: 한 단위 토큰 판독 + 상충 시 요약 상위 관계 유일 후보. **IND222-32**(`2026-10-1` → 10-1 오독 차단; v2.2.1 20,001 적용) · **37**(317-1 선택) · **38**(317-1 vs 318-1 → 317-1) PASS.
- 합병보정 임계값: 후보 수집 단계 가드 제거, 채택 단일 후보에만 `isPlausibleMergerRow`(capital-actions.ts:79). **IND222-33**(sharesAfter 0 vs 2,000,000 경합 → 미적용; v2.2.1 200) · **34**(priceBefore 99 단독 → 미적용) · **35**(priceAfter 100 하한 유효 → 적용) PASS.
- **M05(열형 전환가)**: `conversion.ts:148-188` 의 `columnarPrices` 는 scopeMainDoc 의 모든 표에서 `전환가액(원)` role 헤더 열 값을 모은다. ① 행의 회차가 현재 회차(issueRound/detailedRoundKey)인지 보지 않는다(예: `[미상환 사채 현황]` 과거 회차 표) ② 후보가 여럿이고 산술 일치가 없거나 둘 이상이면 `columnarPrices[0]` 을 그대로 채택한다 ③ 이 후보는 `candidates` 배열에서 표 라벨-값(`tableCells`) 다음, 평문 폴백(`looseValues`)보다 앞이므로 평문보다 우선한다. 결과: IND222-28(문서는 제10회·평문 12,000, 미상환 표 제1회 5,000 → v2.2.2 5,000; v2.2.1 12,000), IND222-29(제1회 5,000/제2회 10,000, 문서 제2회 → v2.2.2 5,000; v2.2.1 null). 통제(IND222-30 라벨-값 행 8,000 우선, IND222-31 두 표 산술 일치 유일 → 10,000)는 PASS.
- **m01**: 경합으로 `postMergerAdjustment` 를 적용하지 않았을 때(IND222-41·33) 공개 `mergerAdjustment.rows`(structured-context.ts:244 — 경과 가드만 걸고 충돌 판정 전 행 목록)는 유효 행 200 을 그대로 노출하고, `extractCorporateAction`(capital-actions.ts:199-202)은 같은 가드 뒤 `rows.find(round)` 로 200 을 반환해 원장 리플레이까지 200 을 쓴다. structured `conversionPrice=10,000`·`postMergerAdjustment=null` 와 불일치.

### K5 — 관측·부록·강화 평가기·회귀·증거 (`02`·`04`·`v222-enhanced-eval`·제품 시험)
- `02` 원문 교차 검증(내가 로컬 원문 zip 을 cp949 로 직접 디코드해 확인):
  - 우선 3문서: `20261102000262` `사채 전자등록총액의 100.0%`(1)·`270,000,000,000`(15)·`어떠한 약정도 하고 있지 않습니다`(2) ✓; `20261106000434` `사채 전자등록총액의 100.0%`(3)·`300,000,000,000`(30) ✓; `20261105000517` 은 `각 사채 전자등록 총액의 100%로 합니다` ✓ 이나 **인용한 재무약정 문구 `자기자본의 50% 이내 유지` 는 원문에 없음**(MINOR m03 — 실제 50% 출처는 `지분율이 50%를 초과하지 않지만` 지분 공시 문장으로, v2.2 의 패턴 1 `X%를 초과하지 않` 이 문서 전체 폴백에서 잡았을 것; 오염 제거 분류 자체는 타당).
  - `bondName` 7문서: `제 153회 전환사채`(6)·`제1회 무기명식 무보증 교환사채`(3·3)·`제8회 사모 무기명식 무보증 전환사채`(2)·`제153회 전환사채`(11)·`제1회 무기명식 무보증 사모 전환사채`(3·3) — 02 표의 건수와 **정확히 일치** ✓. 7문서 모두 취득 절 표기(`취득 대상 사채`·`만기전 취득`) 0건 ✓.
  - `issueRound` 7문서: 오염 회차(`제154회`·`제317회`·`제12회`·`제155회`·`제320회`) 원문 0건, 올바른 회차 명칭 실재 ✓.
  - `20201014000275`: `합병 후 제4회`(6)·`제4회, 제5회, 제6회`(6)·`제3회차`(11) 및 `합병 전 제1회, 제2회, 제3회차 … 합병 후 제4회, 제5회, 제6회차로 회차가 변경되었습니다` 문장 실재 ✓ (null 유지 타당).
- `04-ERRATA`: E-01(적대 자산 표기 36/37/38)은 `adv-cases.mjs` 상단 주석·`commands.txt` 실제 내용과 일치 확인. E-02(`issueRound 3회→null` 1건)은 내 33코호트 재파싱에서도 `20201014000275` `issueRound=null` 확인. E-03(51필드)은 51필드 분류 문서(`02`)와 합산 일치. E-04 경로는 보존 결과 위치·임시 경로 부재 확인. E-05 수치(빌드·시험·하네스·골든·양성·CE-14·EXPECTATIONS)는 내 재실행과 모두 일치.
- 강화 평가기 실행·자체 감사는 §7.

---

## 5. 독립 신규 적대 반례 41건 — 전부 내가 작성·실행 (`tests/indrev-v222-adv/`)

- 스크립트: `adv-v222-cases.mjs`(41건) · `adv-v222-evaluate.mjs` · `run-adv-v222.mjs`; 결과 `results/adv-indrev-v222.json` · `adv-indrev-v221.json`.
- 집계: **v2.2.2 PASS 31 / FAIL 10 / invalid 0** · **v2.2.1 PASS 23 / FAIL 18 / invalid 0**.
  - v2.2.1 FAIL→v2.2.2 PASS **12건**: IND222-09, 12, 13, 18, 20, 23, 24, 26, 31, 32, 33, 39.
  - **v2.2.1 PASS→v2.2.2 FAIL (회귀) 4건**: IND222-05, 07, 28, 29.
  - 양쪽 FAIL **6건**: IND222-01(v2.2.2 금액 환산으로 악화), 02, 15, 16, 19, 41.
  - 양쪽 PASS **19건**: IND222-03, 04, 06, 08, 10, 11, 14, 17, 21, 22, 25, 27, 30, 34, 35, 36, 37, 38, 40.

| ID | 영역 | 겨냥 | v2.2.1 | **v2.2.2** | v2.2.1 실측 | v2.2.2 실측 |
|---|---|---|---|---|---|---|
| IND222-01 | K1 | DR 절 안 문구 + USD → 유상증자 목적금액 | F | **F** | fund 5,000,000,000·USD·1,509.9 | **fund 7,549,500,000,000**·USD·1,509.9 (M01) |
| IND222-02 | K1 | DR 절 같은 금액 `교환대상 사채의 권면총액` + USD | F | **F** | fund 392,574,000,000,000·USD | fund 392,574,000,000,000·USD (M02) |
| IND222-03 | K1 | 대조군: 문구가 문서 머리에만(USD 없음) | P | **P** | 5,000,000,000 KRW | 5,000,000,000 KRW |
| IND222-04 | K1 | 대조군: 문구가 4. 절 뒤 DR 절 | P | **P** | 5,000,000,000 KRW | 5,000,000,000 KRW |
| IND222-05 | K1 | 번호 붙은 금액 행이 절 경계로 오인 | P | **F** | 2,264,850,000,000 USD·1,509.9 | **1,500,000,000 KRW** (M03, 회귀) |
| IND222-06 | K1 | 대조군(05): 번호 없는 금액 행 | P | **P** | 2,264,850,000,000 USD | 2,264,850,000,000 USD |
| IND222-07 | K1 | 표지 환율 + 절 안 통화 선언 | P | **F** | 2,264,850,000,000 USD·1,509.9 | **1,500,000,000 USD·fx null** (M04, 회귀) |
| IND222-08 | K1 | 문서 머리 USD 선언 → 절 금액 결합 | P | **P** | 2,264,850,000,000 USD | 2,264,850,000,000 USD |
| IND222-09 | K1 | 로마숫자 절 경계(Ⅰ./Ⅱ.) | F | **P** | 392,574,000,000,000 USD | 260,000,000,000 KRW |
| IND222-10 | K1 | 제1부/제2부 경계 | P | **P** | 260,000,000,000 KRW | 260,000,000,000 KRW |
| IND222-11 | K1 | [ ] 대괄호 표제 경계 | P | **P** | 260,000,000,000 KRW | 260,000,000,000 KRW |
| IND222-12 | K1 | 원화 환산 행 + 외화금액 산술 불일치 | F | **P** | 3,419,697,015,000,000 (이중 환산) | 2,264,850,000,000 USD·foreign null |
| IND222-13 | K1 | `<TE>` 인라인 기준환율 | F | **P** | 1,500,000,000·fx null | 2,264,850,000,000 USD·1,509.9 |
| IND222-14 | K1 | 기준환율 칸 `1,509.90원` | P | **P** | 2,264,850,000,000 USD | 2,264,850,000,000 USD |
| IND222-15 | K2 | 전환사채 철회 + 표 행 `3. 철회 사유` | F | **F** | reason null | **reason null** (M06) |
| IND222-16 | K2 | 전환사채 철회 + 문단 `3. 철회 사유 : …` | F | **F** | reason null | **reason null** (M06) |
| IND222-17 | K2 | 대조군: 과거 인용 뒤 서술 문단 | P | **P** | 사유 보존 | 사유 보존 |
| IND222-18 | K2 | 유상증자 철회 + 표 행(앞 표 없음) | F | **P** | null | `· 시장 상황 악화로 인한 발행 취소` |
| IND222-19 | K2 | 유상증자 철회 + 같은 줄 콜론 문단 | F | **F** | null | **null** (M07) |
| IND222-20 | K2 | 유상증자 철회 + 번호 표 행 + 사유 표 행 | F | **P** | null | 사유 보존 |
| IND222-21 | K2 | 과거 철회 문서 인용 + 현재 사유 | P | **P** | 현재 사유만 | 현재 사유만 |
| IND222-22 | K2 | 인용 없는 교환사채 철회 | P | **P** | 사유 보존 | 사유 보존 |
| IND222-23 | K3 | 역할 라벨 변형 4종 + 정상 1명 | F | **P** | `["주식수(주)","배정주식수(단위:주)"]` | `["가상투자조합"]` |
| IND222-24 | K3 | `가상관계사` 보존 + 라벨 배제 | F | **P** | `["가상관계사","배정주식수(주)"]` | `["가상관계사"]` |
| IND222-25 | K3 | 자연인 `김일자` 오배제 없음 | P | **P** | `["김일자","가상투자조합"]` | 동일 |
| IND222-26 | K3 | 전 행 라벨 → 대상자 0 | F | **P** | `["배정주식수 (주)","납입금액(원)"]` | `[]` |
| IND222-27 | K3 | 단일 폴백 `배정주식수(주)` | P | **P** | `[]` | `[]` |
| IND222-28 | K4 | 미상환 표 과거 회차 5,000 vs 평문 12,000 | P | **F** | conv 12,000 | **conv 5,000** (M05, 회귀) |
| IND222-29 | K4 | 열형 표 두 회차 상충(문서 제2회) | P | **F** | conv null | **conv 5,000** (M05, 회귀) |
| IND222-30 | K4 | 열형 표 + 라벨-값 행 8,000 | P | **P** | conv 8,000 | conv 8,000 |
| IND222-31 | K4 | 열형 표 두 개, 산술 유일 | F | **P** | conv null | conv 10,000·shares 1,000,000 |
| IND222-32 | K4 | 연도형 `2026-10-1` 부분 매칭 | F | **P** | pm 20,001·conv 20,001 | pm null·conv 10,000 |
| IND222-33 | K4 | sharesAfter 0 vs 2,000,000 경합 | F | **P** | conv 200·shares 2,000,000 | conv 10,000·shares null |
| IND222-34 | K4 | priceBefore 99 단독 | P | **P** | 미적용 | 미적용 |
| IND222-35 | K4 | priceAfter 100 하한 경계 | P | **P** | conv 100 적용 | conv 100 적용 |
| IND222-36 | K4 | 머리글 colspan + 정렬된 데이터 | P | **P** | shares 1,000,000 | shares 1,000,000 |
| IND222-37 | K4 | 요약 317 + 사채명 317-1 → 317-1 행 | P | **P** | pm 20,001 | pm 20,001 |
| IND222-38 | K4 | SEQ 317-1 vs 사채명 318-1 | P | **P** | pm 20,001 | pm 20,001 |
| IND222-39 | K4 | shares `-`(병합 아님) + 비고 1,000,000 | F | **P** | shares 1,000,000 | shares null |
| IND222-40 | K4 | ROWSPAN 병합 유일 쌍 | P | **P** | shares 1,000,000 | shares 1,000,000 |
| IND222-41 | K4 | 90/200 경합 + 공개 mergerAdjustment 정합 | F | **F** | conv 200 (적용) | conv 10,000·postMerger null·**공개 rows 1** (m01) |

---

## 6. 발견 사항 (재현 입력 → 실제 → 기대 → 파일:줄)

### BLOCKER — 없음

### MAJOR

#### REV222-M01 · K1 유상증자 조달금액 원문 위치를 `search` 첫 문구로 잡아 앞선 DR 절의 USD·환율이 KRW 금액을 환산
- **위치**: `patched/src/dart-bot/parse/structured-fields/funding.ts:242` `purposeSectionAt = documentText.search(/(?:4\.\s*)?자금\s*조달의\s*목적|자금의\s*사용\s*목적/)`, `:257-259` `rightsIssueFundingOriginIndex = purposeSectionAt`, `:523` `rawFundingOriginIndex = rightsIssueFundingOriginIndex`, `:546-556` 결합 판정.
- **입력/실제(v2.2.2)** — 내 반례 **IND222-01** (`tests/indrev-v222-adv/adv-v222-cases.mjs`): 유상증자결정 + `2. 증권예탁증권(DR) 발행 결정` 절(`통화 : USD`, `기준환율등 1,509.90`) 안에 문장 `본 DR 발행의 자금조달의 목적은 해외 투자자 확보다.` + `4. 자금조달의 목적`(운영자금 5,000,000,000, 합계 5,000,000,000) + `5. 증자방식`.
  → `fundingAmount 7,549,500,000,000`, `currency "USD"`, `exchangeRate 1509.9`, `foreignAmount 5,000,000,000`. (v2.2.1: `fundingAmount 5,000,000,000` 보존, 통화·환율만 오염.)
- **기대**: `fundingAmount 5,000,000,000`, `currency "KRW"`, `exchangeRate null`, `foreignAmount null`.
- **원인**: 정본 절 선택(`readFundsPurpose` 의 `sectionStart` — `5. 증자방식` 이 뒤에 오는 마지막 `4. 자금조달의 목적`)과 origin 위치 계산이 따로 놀아, 문구가 앞에 한 번 더 나오면 위치가 그 절을 가리킨다. `rightsIssueFundingAmount` 가 목적표 합계에서 나온 값이어도 위치는 문구 첫 매치다.
- **영향**: 합성 경계 입력. 실측 33코호트(유상증자 3문서 포함)·골든·하네스에서는 미발생. **v2.2.2 가 새로 만든 금액 오환산(악화)**.

#### REV222-M02 · K1 권면총액 원문 위치가 "같은 금액의 첫 매치"라 앞선 타 사건 절의 USD·환율을 결합
- **위치**: `funding.ts:299-302` `const chosen = matches.find((match) => (face.length === 0 || Boolean(match[1])) && Number(match[4]) === distinct[0]); bondFundingOriginIndex = chosen?.index ?? null;` — distinct 값이 1개로 모이면 위치가 여럿이어도 **첫 매치**를 쓴다.
- **입력/실제(v2.2.2)** — **IND222-02**: 전환사채 결정 + 앞선 `2. 증권예탁증권(DR) 발행 결정` 절에 `통화 : USD : US Dollar` · `기준환율등 1,509.90` · `교환대상 사채의 권면총액 (원) 260,000,000,000` + 호스트 `1. 사채의 종류` 절 `사채의 권면총액 (원) 260,000,000,000`.
  → `fundingAmount 392,574,000,000,000`, `currency "USD"`, `exchangeRate 1509.9`, `foreignAmount 260,000,000,000`. (v2.2.1 동일 — REV221-M01 계열 잔존.)
- **기대**: `260,000,000,000` · `KRW` · `null` · `null`(호스트 사건 절의 권면총액이 정본).
- **원인**: 후보 위치가 하나로 모이지 않을 때 "호스트 사건 절(현재 서식의 발행 조건 절)에 있는 매치"를 우선하는 규칙이 없다. `교환대상 사채의 권면총액` 처럼 접두어가 붙어도 정규식이 `사채의 권면총액 (원)` 을 부분 매치한다.
- **영향**: 합성 경계 입력. 실측 33코호트·골든·하네스 미발생.

#### REV222-M03 · K1 `CURRENCY_SECTION_BOUNDARY` 가 표의 번호 붙은 데이터 행을 절 경계로 오인 → 정상 USD 환산 소실
- **위치**: `funding.ts:35` 번호 절 대안 `\d+(?:-\d+)?\.\s*[가-힣A-Za-z]` (줄 시작 `^` + 선택적 `|`), `:49-80` `currencySectionAt`(앞뒤 경계 탐색).
- **입력/실제(v2.2.2)** — **IND222-05**: 증권신고서(채무증권) `<P>1. 사채의 종류</P><P>통화단위 : USD</P>` + `기준환율등 1,509.90` + 금액 행 `1. 사채의 권면총액 (원) | 1,500,000,000`.
  → `fundingAmount 1,500,000,000`, `currency "KRW"`, `exchangeRate null`, `foreignAmount null`. (v2.2.1: 2,264,850,000,000 USD·1,509.9·1.5B.)
- **기대**: `2,264,850,000,000` · `USD` · `1509.9` · `1,500,000,000`. 통제(IND222-06: 금액 행에서 번호만 제거)는 PASS.
- **원인**: 번호 절 대안이 "절 표제"와 "번호 붙은 데이터 행"을 구분하지 않는다(행에 `|` 가 있거나 값 칸이 숫자인 경우 등). 경계가 금액 행 자체에 서면 origin 절이 그 행 하나로 잘려 선언·환율이 비적격이 된다.
- **영향**: 합성 입력. 실측 33코호트 0변화. 금액이 1,509배 축소된 KRW 로 표시(정상 환산 소실).

#### REV222-M04 · K1 통화 선언이 절 안이면 표지의 기준환율을 읽지 않아 정상 환산 소실
- **위치**: `funding.ts:551-556` `declarationFromPreamble`·`:590-596` `bindingTexts` — 선언이 문서 머리(preamble)에 있을 때만 preamble+origin 절을 함께 읽고, 아니면 **origin 절만** 읽는다.
- **입력/실제(v2.2.2)** — **IND222-07**: 증권신고서(채무증권) 표지에 `기준환율등 | 1,509.90`, `1. 사채의 종류` 절에 `사채의 권면총액 (원) 1,500,000,000` + `통화단위 : USD`.
  → `fundingAmount 1,500,000,000`, `currency "USD"`, `exchangeRate null`, `foreignAmount null`. (v2.2.1: 2,264,850,000,000 USD·1,509.9·1.5B.)
- **기대**: `2,264,850,000,000` · `USD` · `1509.9` · `1,500,000,000`. 통제(IND222-06: 환율을 절 안에 둔 동일 문서)는 PASS.
- **원인**: 환율 후보를 "선언이 속한 결합 절"로만 제한한 결과, **표지(문서 머리)의 기준환율**이 같은 문서·같은 통화 선언과 연결되지 않는다.
- **영향**: 합성 입력. 실측 33코호트 0변화. 정상 외화 환산 소실.

#### REV222-M05 · K4 열형 전환가액 판독이 회차·경합을 보지 않아 과거 회차 표가 현재가를 덮거나 첫 행을 확정
- **위치**: `conversion.ts:148-188` `columnarPrices`(scopeMainDoc 의 모든 `<TABLE>` 에서 `전환가액(원)` role 헤더 열 값을 수집) · `:180-186` `chosenColumnar`(후보 ≥2 이고 산술 일치 정확히 1개가 아니면 `columnarPrices[0]`) · `:188` `candidates.push(chosenColumnar)` — `candidates` 는 `tableCells`(2100) 다음, `looseValues`(205)보다 앞.
- **입력/실제(v2.2.2)** —
  - **IND222-28**: 제10회 전환사채, 본문 `본 사채의 전환가액은 12,000원입니다.`, `[미상환 사채 현황]` 표 `회차|전환가액(원)|전환가능주식수(주)` / `제1회|5,000|3,000,000`(×3,000,000=15B≠조달 10B).
    → `conversionPrice 5,000`. (v2.2.1: 12,000.)
  - **IND222-29**: 제2회 전환사채, 열형 표 두 행 `제1회|5,000|2,000,000`, `제2회|10,000|1,000,000`, 조달금액 없음.
    → `conversionPrice 5,000`. (v2.2.1: null.)
- **기대**: 28 → `12,000` / 29 → `null` 또는 `10,000`(문서 회차 제2회) — 최소한 제1회 5,000 은 아니다.
- **원인**: ① 새 열형 판독이 표의 행 라벨(회차)과 문서 회차(`issueRound`/`detailedRoundKey`)를 대조하지 않아 미상환·과거 표를 현재 발행 조건처럼 읽는다. ② 후보 상충 시 "상충이면 미확정" 원칙 대신 `columnarPrices[0]`(표 등장 순서 첫 값)을 채택한다. ③ 이 후보가 평문 폴백보다 강한 우선순위라 기존에 읽히던 평문이 가려진다.
- **영향**: 합성 입력 2건(회귀 2건). 실측 33코호트 0변화(합병보정 표 제외 규칙과 라벨-값 우선 규칙 덕에 기존 문서 영향 없음).

#### REV222-M06 · K2 철회 대상이 사채(전환사채·교환사채)인 철회 서식은 호스트 사건 유형 파생 실패로 `3. 철회 사유` 경계가 서지 않아 사유 소실
- **위치**: `document-attribution.ts:304-317` `findOwnTitle`(모든 줄에 `parseHeadingUnit(lines, i, true, false)` — `hostShareCurrent=true` 고정) · `:730-739` `withdrawalTargetEventType`(`ownTitleIndex>=0 ? lines[ownTitleIndex].text : ""` + `headerTitle`) · `:382-387` `if (withdrawalForm && !citedIsWithdrawal && hostEventType !== "unknown")`.
- **입력/실제(v2.2.2)** —
  - **IND222-15**: `<P>주요사항보고서(전환사채 발행 결정 철회)</P>` + `'주요사항보고서(전환사채 발행 결정)' (2023.05.08)` + `과거 사유 : 납입 불이행` + 표 `3. 철회 사유 | 시장 상황 악화로 인한 발행 취소`.
    → `isWithdrawal true`, **`withdrawalReason null`**, `forbiddenSpans Z90-2:1-3`(문서 끝까지). attribution `headerTitle "과거 사유 : 납입 불이행"`.
  - **IND222-16**: 같은 구조에서 사유를 문단 `3. 철회 사유 : 시장 상황 악화로 인한 발행 취소` 로 → 같은 결과(사유 null, Z90-2:1-3).
  - 대조군 **IND222-17**(과거 인용 뒤 `한편 당사는 …` 서술 문단) → 사유 보존 PASS. 유상증자 철회는 IND222-18·20 PASS.
- **기대**: `isWithdrawal true`, `withdrawalReason` 에 `시장 상황 악화로 인한 발행 취소` 포함(과거 사유 `납입 불이행` 배제).
- **원인**: `findOwnTitle` 이 `hostShareCurrent=true` 로 표제 단위를 판정하므로 사채 대상 철회 표제는 문서 자신의 표제(`index 0`)로 잡히지 않는다(`ownTitleIndex -1`). 그러자 `titleText` 는 `documentHeaderTitle` 이 고른 본문 줄(`과거 사유 : 납입 불이행`)만 남아 `전환사채`/`교환사채` 어휘가 없고 `withdrawalTargetEventType null` → `hostEventType "unknown"` → 번호 절 경계 조건 불성립 → Z90-2 가 문서 끝까지 덮어 현재 사유 소실.
- **영향**: 합성 입력(사유 소실). v2.2.1 도 실패했고(v2.2 는 전체 문서에서 읽어 보존), REV221-M02 해소가 유상증자 철회에만 적용됐다. 실측 33코호트·골든 withdrawalReason 변화 0.

#### REV222-M07 · K2 같은 줄 콜론 형식 호스트 절(`3. 철회 사유 : 사유`)은 번호 절 라벨로 인정되지 않아 사유 소실
- **위치**: `document-attribution.ts:416-425` `numberedSectionLabel`(`rest.split("|")[0].trim().replace(/\s+/g,"")` — `:` 이후 본문을 자르지 않음) · `:432` `WITHDRAWAL_SECTION_RE`(라벨 전체 앵커 `$`) · `:382-387`.
- **입력/실제(v2.2.2)** — **IND222-19**: `<P>주요사항보고서(유상증자 결정 철회)</P>` + `'주요사항보고서(유상증자 결정)' (2023.05.08)` + `과거 사유 : 납입 불이행` + 번호 없는 표(`신주의 종류와 수 …`) + `<P>3. 철회 사유 : 시장 상황 악화로 인한 발행 취소</P>`.
  → `isWithdrawal true`, **`withdrawalReason null`**.
  대조(모두 PASS): 문단이지만 그 앞에 `1. 신주의 종류와 수 | …` 표 행이 있는 V222-19 형(IND222-20), 표 행 `3. 철회 사유 | 사유`(IND222-18), 사유가 다음 줄에 따로 있는 IND222-17.
- **기대**: `withdrawalReason` 에 `시장 상황 악화로 인한 발행 취소` 포함.
- **원인**: 라벨 추출이 `|` 만 분리하므로 `3. 철회 사유 : 시장 상황 악화로 인한 발행 취소` → 라벨 `철회사유:시장상황악화` → 정형 절 정규식 불일치. 경계로 인정받으려면 다른 번호 표 행이 그 앞에 우연히 있어야 한다.
- **영향**: 합성 입력. v2.2.1 도 실패. 실측 33코호트·골든 변화 0.

### MINOR

#### REV222-m01 · K4 합병보정 경합 미적용 시 공개 `mergerAdjustment.rows`·원장 경로가 적용되지 않은 유효 행을 그대로 노출/채택
- **위치**: `structured-context.ts:244-250` (`parseMergerAdjustmentRows(currentDocumentText).filter(isPlausibleMergerRow)` — 충돌 판정 전 행 목록을 공개 `rows`/`ratio` 로) · `capital-actions.ts:199-202` `extractCorporateAction`(같은 가드 후 `rows.find(entry.round===wanted) ?? rows[0]`) · `dart-client.ts:3034`(여기서만 경합 판정 후 `postMergerAdjustment` 미적용).
- **입력/실제(v2.2.2)** — **IND222-41** (90·200 같은 회차 경합): `conversionPrice 10,000`, `postMergerAdjustment null`, 그런데 공개 `mergerAdjustment = { rows: [200 행], ratio 0.5 }`. **IND222-33**(sharesAfter 0·2,000,000 경합)도 같은 형태(공개 rows 1).
- **기대**: 적용되지 않은 행을 공개 합병보정 행/원장 리플레이 근거로 노출하지 않거나, 최소한 structured 결과와 같은 경합 판정을 쓴다.
- **원인**: v2.2.2 는 가드를 "채택 단일 후보"에만 적용하도록 옮겼는데 공개 행 목록(`mergerAdjustment`)·원장(`extractCorporateAction`)은 여전히 "가드 통과 행만 남기고 경합을 다시 보지 않는" 경로다. v2.2.1 에서는 두 경로 모두 필터 뒤 경합이 없어 일치했으나, 경합 도입으로 structured(미적용) ↔ 공개 행·원장(200 채택) 불일치가 생겼다.
- **영향**: 합성 입력. 실측 33코호트 0변화.

#### REV222-m02 · 강화 평가기(`tests/v222-enhanced-eval/`) 하네스의 허술한 점 — 감사 결과
- **위치**: `run-enhanced.mjs:127`(`const obs = observeCaseEnhanced(lib, c);` — `:90` legacy 쪽만 try 없음, v222 쪽도 없음) · `enhanced-eval.mjs:136`(forbid-only 검사 허용) · `:51` `OBS_KEYS` 에 미생산 키 `excessRejected` · `:128` `deepEqual = JSON.stringify` (객체 기대 키 순서 민감) · `:107-118` 대상자 행은 이름만 비교.
- **재현/실제** — ① 평가기 내부에서 파서가 예외를 던지면 `observeCaseEnhanced` 가 잡지 않아 실행기가 JSON 없이 비정상 종료(exit 1, `suite-invalid` 의도 2 위반). ② `evaluateEnhanced({withdrawalReason:null, recipients:[]}, {expect:{}, forbidReasonSubstrings:["abc"]})` → **pass**(금지 부분문자열만 있는 기대는 null/빈 배열에서 자동 통과 — 긍정 앵커 없음). V222-28 이 이 형태(다만 대상 0명 예상이라 결과 타당). ③ 있다고 가정한 `excessRejected` 는 관측기에 없다. ④ `withdrawalTarget` 같은 객체 전체 기대는 키 순서가 다르면 실패할 수 있다. ⑤ 대상자 금액·주식수 필드는 검사하지 않는다(이름만).
- **기대**: 관측 예외는 `invalid`(exit 2)로 잡고, forbid 전용 기대는 금지하거나 긍정 기대를 함께 요구한다.
- **단서**: 빈 기대·모르는 기대 키는 `invalid` 로 차단됨을 직접 확인(`evaluateEnhanced(obs,{expect:{}})` → invalid, `{foo:1}` → invalid). 필수 키 존재성·자료형·null 계약 검사는 v2.2.1 평가기보다 실질적으로 강하다(직접 단위 확인: 키 누락 null 기대 → fail, 문자열 숫자 → type fail).

#### REV222-m03 · K5 `02-COHORT-51FIELD-GROUND-TRUTH.md` §3.1 `20261105000517` 원문 근거 문구 부정확
- **위치**: `02-COHORT-51FIELD-GROUND-TRUTH.md` §3.1 표 `20261105000517` 행 — "재무약정 문구 `사채 발행 이후 지급보증 또는 담보권이 설정되는 채무의 합계액이 직전 회계연도 자기자본의 50% 이내 유지(별도 재무제표 기준)`(반복 행)".
- **실측**: 로컬 원문(`/workspace/.tmp/seq8500/docs/20261105000517.zip`, cp949 디코드)에 `지급보증 또는`·`설정되는 채무`·`이내 유지` **0건**. `50%` 는 58회 나오며 v2.2 패턴 1(`X%를 초과하지 않`)에 걸리는 문장은 `지분율이 50%를 초과하지 않지만, 보유 지분율 및 사실상 대리인 관계를 고려하여 … 종속기업투자에 포함…` (종속회사 지분 공시). 같은 문서 `Call Option` 절은 전부 상환 조건뿐 % 가 없다.
- **기대**: 실제 출처 문장으로 정정(오염 제거 분류 — 50%·390,000,000,000 은 조달금액 780,000,000,000 의 50% 파생 — 자체는 타당).

#### REV222-m04 · v2.2.2 폴더 빈 잔여 디렉터리
- **위치**: `downloads/dart-main-d03-v222-impl-20261226/{logs,results,diffs,tests}` — 빈 폴더 1개(파일 0, `mkdir` brace-expansion 사고 추정). MANIFEST·`FINAL-MANIFEST` 파일 해시와는 무관(빈 디렉터리는 파일이 아님). 정리 권고.

### INFO
- **REV222-i01** 무결성: v2.2.2 MANIFEST 508/508, v2.2.1 495/495·FINAL-MANIFEST-V221 53/53, v2.2 27/27, 불변 해시 3종(`EXPECTATIONS.v41.json`·골든 기대·스냅샷), `/workspace/dart` HEAD 불변, diff 재적용 바이트 일치(src 8·test 1), 하드코딩 코드줄 0.
- **REV222-i02** 내 빌드 dist 2종이 문서값과 동일(`c9a3fc81…`·`822f2757…`), `tsc` exit 0(0바이트), build exit 0.
- **REV222-i03** 전체 시험 1264/1206/56/2 · 실패 이름 집합 3자 차집합 0 · 골든 스냅샷 동일 8필드 · 제품 회귀 37/37·41/41 · dart-golden 14/14.
- **REV222-i04** harness 116행 `evidenceValid:true` · 구현 결과 meta 외 0 diff · v2.2.1 대비 행·summary 0 diff · 양성 대조군(realPass true·변형 11/11 FAIL)·CE-14(6/6) 구현 결과 내용 동일 · adv30 30/30(둘 다).
- **REV222-i05** 33코호트 독립 재파싱: 내 v2.2.1·v2.2.2 산출 sha256 `408fd34a…` 동일, 구현 파일과 바이트 동일 → **0필드 변화**.
- **REV222-i06** K5 원문 교차 검증: 우선 3문서 중 2건 문구 일치 + 1건 m03, `bondName` 7문서·`issueRound` 7문서 건수 정확 일치, `20201014000275` 상충 문장 실재(null 유지 타당).
- **REV222-i07** K2 개선 실증: 유상증자 결정 철회의 표 행·번호 표 뒤 콜론 문단·과거 철회 문서 인용 등 3건이 v2.2.1 FAIL→v2.2.2 PASS(IND222-18·20·21), 사유 선두 `· `·`: ` 구두점은 유지.
- **REV222-i08** K1 개선 실증: 로마숫자 경계(IND222-09), 이중 환산 차단(IND222-12), `<TE>` 인라인 환율(IND222-13) v2.2.1 FAIL→PASS.
- **REV222-i09** `enhanced-eval` 음성 대조(v2.2.1) exit 1 재현: legacy 공식 35/38 · 강화 34/38(IND-24 추가 FAIL) · 신규 19/42(FAIL 23) — 구현 보고와 실패 목록 동일.

---

## 7. 강화 평가기 자체 감사 요약(EXT-V221-13)

- 구조: `enhanced-eval.mjs`(관측·대조) + `run-enhanced.mjs`(실행·3층 분리: executionOk/validationOk/allPass, exit 0/1/2) + `v222-cases.mjs`(42 판정 + 3 관측). 기존 38건은 v2.2.1 폴더 원본(`adv-cases.mjs`·`adv-evaluate.mjs`)을 **무수정**으로 불러 공식 판정 + 강화 판정을 병기(직접 확인).
- 강점(단위 시험 직접 확인): 빈 기대 → invalid · 모르는 기대 키 → invalid · 필수 구조 키 누락 vs null 구분 · 자료형 검사 · `exactReason` 정규화 전체 문자열 동등 + `forbid*` 동시 · `recipientsExact` 배열 전체 비교(전체 삭제 우회 차단).
- 약점: REV222-m02(예외 미포착, forbid 전용 기대의 자동 통과, 미생산 키 `excessRejected`, JSON.stringify 기반 키 순서 민감, 대상자 행 이름 외 필드 미검사).
- 실행 재현: v2.2.2 exit 0(allPass) · v2.2.1 exit 1 — 구현 보고와 일치.

---

## 8. 미확인 · 환경 미실행 · 잔존 한계

1. **DB 필요 54건** — 로컬 PostgreSQL 부재로 미실행(v2.2.1 과 동일 조건·동일 54건 이름 집합). PASS 로 처리하지 않는다.
2. 적대 반례 41건은 전부 **합성 입력**이다. M01~M07 의 경로는 실측 33코호트·골든 63·하네스 116행에서 관찰되지 않았다(내 재파싱 0변화·116행 0차이·골든 동일 8필드). 실운영 전수 코퍼스(수천 건)에서의 발생률은 측정하지 않았다.
3. `extractCorporateAction`(원장 경로) 불일치(m01)는 dist 공개 export 가 아니라(공개 export 는 `parseReportDocumentHtml`·`analyzeDocumentSemantics` 포함 75개 중 미수출) **코드 경로 정적 대조**로 확인했다 — 내 반례로 원장 리플레이를 직접 실행해 재현하지는 않았다.
4. `02` 의 다른 10건 callOption 근거 문구는 표본(6문서에서 `0.7%`·`0.30%`·`0.15%`·`인수금액의` 실재)으로 확인했고 전수 문장 단위 대조는 하지 않았다.
5. `04-ERRATA` E-01 의 v2.2.1 시험 자산 표기 정정은 대상 파일 원문(`adv-cases.mjs` 상단 주석·`commands.txt`)만 대조했고, v2.2.1 `11-…INDEPENDENT-REVIEW.md` 서술 전체를 재검증하지는 않았다.
6. `harness-v41` 기대 파일·기존 시험 기대는 무수정 원칙으로 변경하지 않았다(설계 전이 4항목·X06 invariance FAIL 판단은 v2.2 검수 결론 유지).
7. v2.1·구 폴더 트리 지문은 `results/immutability-check.json` 의 구현 기록을 신뢰하지 않고, 브리프가 요구한 v2.2.1·v2.2·harness-v41·`/workspace/dart`·`EXPECTATIONS.v41.json` 만 직접 재계산했다.

---

## 9. 권고 (판정 조건)

1. **REV222-M01**: `rightsIssueFundingOriginIndex` 를 `documentText.search` 첫 문구가 아니라 `readFundsPurpose` 의 `sectionStart`(정본 절 선택)와 같은 위치로 계산할 것. 회귀 반례 IND222-01·03·04 보존.
2. **REV222-M02**: `bondFundingAmount` 의 후보 위치가 여럿이면 **현재 서식의 발행 조건 절(호스트 사건 절)** 안 매치를 우선하거나, 위치가 사건 절 경계 밖이면 귀속하지 말 것. 회귀 반례 IND222-02 보존.
3. **REV222-M03**: 번호 절 경계 대안에서 표 데이터 행(행에 `|` 포함·값 칸 숫자 등)을 제외하거나, 경계 최소 길이·표 행 배제를 추가할 것. 회귀 반례 IND222-05·06 보존.
4. **REV222-M04**: 통화 선언이 origin 절에 있고 기준환율이 문서 머리(표지)에만 있는 경우를 결합 범위에 포함할지 결정(포함 권고). 회귀 반례 IND222-07 보존.
5. **REV222-M05**: 열형 전환가액 후보를 (a) 문서 회차(`issueRound`/`detailedRoundKey`)와 행 회차가 일치하는 행으로 한정, (b) 상충 시 `columnarPrices[0]` 대신 미확정(null), (c) 평문 폴백보다 우선하지 않게 재배치. 회귀 반례 IND222-28·29·30·31 보존.
6. **REV222-M06·M07**: 철회 서식의 호스트 사건 유형을 `findOwnTitle`(hostShareCurrent=true) 결과에 기대지 말고 문서 첫 표제(철회 표제 포함)에서 직접 파생할 것. `numberedSectionLabel` 에서 `:`·`：` 이후 본문을 라벨에서 분리하거나 `WITHDRAWAL_SECTION_RE` 를 접두 매치로 바꿀 것. 반례 IND222-15·16·17·18·19·20·21·22 보존.
7. **REV222-m01**: 경합으로 미적용이면 공개 `mergerAdjustment.rows` 도 비우거나(또는 채택 행만), `extractCorporateAction` 에도 같은 경합 판정을 적용할 것. 반례 IND222-33·41 보존.
8. **REV222-m02·m03·m04**: 평가기 하네스 보완(예외 → invalid, forbid 전용 기대 금지), `02` 문구 정정, 빈 디렉터리 정리.
9. 7건 MAJOR 는 모두 합성 입력이다. 수정 후 전체 시험·하네스·코호트를 다시 돌려 회귀 0 임을 확인한 뒤 `#167232` 완료 처리할 것.

---

## 10. 증거 목록

### 영구 보존 — `downloads/dart-main-d03-v222-impl-20261226/tests/indrev-v222-adv/` (`SHA256SUMS.txt` 검증)
- `README.md` · `adv-v222-cases.mjs`(41건) · `adv-v222-evaluate.mjs` · `run-adv-v222.mjs`
- `results/adv-indrev-v222.json` · `adv-indrev-v221.json` (+ `.log`)
- `results/integrity-checks.txt` · `manifest-check-v222.json` · `manifest-check-v221.json`
- `results/tsc.log` · `build.log` · `build-v221.log` · `d03-v222-product-test.log` · `d03-v221-product-test.log` · `dart-golden-test.log`
- `results/legacy38-on-v222.json` · `legacy38-on-v221.json` (+ `.log`)
- `results/enhanced-eval-on-v222.json` · `enhanced-eval-on-v221.json` (+ `.log`)
- `results/cohort-mine-v221.jsonl` · `cohort-mine-v222.jsonl` (sha256 `408fd34a…`)
- `results/harness-v222-run.json` · `harness-v222-summary.json` · `pos-controls-mine.json` · `ce14-matrix-mine.json`
- `results/adv30-mine-v222.json` · `adv30-mine-v221.json` · `fails-mine.json` · `full-node-test.log`
- `results/commands.txt` · `results/tools/manifest_check.mjs` · `final_manifest_check.mjs` · `cohort_one.mjs`
- `SHA256SUMS.txt` — 이 폴더 결과물 해시(자기 자신 제외)

### 삭제한 임시 폴더 `/workspace/.tmp/d03_v222_indrev/` (브리프에 따라 정리)
- `dart/` · `dart-v221/` — 내 격리 빌드 2종(원본 사본 + 각 판본 patched 덮어쓰기, `tsc`·`build`)
- `applycheck/` — diff 재적용 대조, `harness/` — 하네스 사본(+ probe indrev 사본), `adv30/` — 재구성 30건 사본
- `manifest_check.mjs` · `final_manifest_check.mjs` · `cohort_one.mjs` · `probe.mjs` · `probe*.json` — 보조 스크립트
- 위 폴더 전체 삭제 완료. 영구 보존이 필요한 결과·로그는 삭제 전에 `tests/indrev-v222-adv/results/` 로 복사했다.

### 최종 상위 지문
- `FINAL-MANIFEST-V222.md` — 기존 `MANIFEST.md`(508파일, 무수정) + 신규 `11-D03-V222-INDEPENDENT-REVIEW.md` + `tests/indrev-v222-adv/**` + 기존 `MANIFEST.md` 자체의 SHA256 을 기록.
