# D-03 v2.2.8-RC1 검수기 신뢰성 · 기대 충돌 분리 · `v223eval` 집계 규명

- 작성: 2026-12-27 KST · 승인 `#173561` (`D-03 v8.23 §20`) · 범위: `EXT-V228-07~10` + 기대 충돌 분리 선동결 스펙
- 성격: **검수기·스펙·진단 전용** 격리 산출물. 제품 구현 파일·동결 산출물·기존 v228 패키지·`/workspace/dart` 무수정.
- 기준선: `dist-v228.mjs` sha256 `d6f54899723abaf9cd2fb802f7ab48ce5f519d5afe3a4216f54aead1b6436ea5`
  · `dist-v228-internal.mjs` `0ae476d62032fd49d87a248c19573d05523244f1337521820cc46ed047027d0f`
  · `dist-v227.mjs` `aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608`
  · `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` (무변경 확인: `evidence/protected-originals-sha256.json`)
- 원본 보존: `d03-v228-impl-20261227`(38파일, aggregate `6635ef35…`) · `d03-v228-spec-and-verifier-20261227`(18파일, aggregate `e7212297…`) 작업 종료 시점 지문 실측 기록.

## 1. 산출물

| 파일 | 역할 |
|---|---|
| `v223eval-adv222-audit.json` | **EXT-V228-10** — `v223eval` 176건 중 미분류 1건 규명(`IND222-41` DEFERRED_FAIL) + adv222 41건 ID별 전수 대조 + 상태 보존식 검증(8/8) |
| `downstream_verifier_v228rc1.mjs` | **EXT-V228-08** — 하류 검수기 교정판: 재노출 판정을 소비 경로별 독립 OR 5채널(`apiConfirmed`·`webConfirmed`·`webRecomputed`·`summaryConfirmed`·`outboundConfirmed`)로 분리, 관측 성공/업무 PASS 분리, 정식 게이트 종료 코드(0 PASS / 1 업무 FAIL / 2 실행 실패·미완료), `--mode=collect` 수집 전용 |
| `tests/downstream_verifier_v228rc1.selftest.mjs` | 검수기 자체 시험 43건 — v228 22건 유지 + 채널 OR·음성 대조 4종(EX-01~08) + 게이트 코드(AC-01~05) + 실제 번들(v228·v227) + **CLI 종료 코드 0/1/2 실측**(CLI-01~05). 결과 `evidence/downstream_verifier_v228rc1_selftest.json` **43/43 PASS** |
| `run-mutations-v228rc1.mjs` · `mutations-v228rc1.mjs` | **EXT-V228-07** — 변이 실행기 교정판: `M228-12`(제품 빈 청크 계약 변이)와 **검수기 의미 변이 `M228-12S`**(`chunks.length > 0` 성공 오인) 구분·추가 검증, `--resume` 결속 지문(기준선 dist·제품 소스·시험 정의·변이 목록·환경 계약·검수기) 불일치 거부(exit 6), 변이 ID 누락·중복·미등록 검출(exit 2/7), 보조 번들(public projection·inspector model) 변이 전후·복구 지문 검증 |
| `tests/mutation_runner_v228rc1.selftest.mjs` | 변이 실행기 자체 시험 40건 + `M228-12S` 실제 적용 증거(변이 시 오류 문자열·빈 요약 `success=true` 오인 → 단언 FAIL=killed, 검수기 원본 sha 불변) + `--resume` 거부 CLI 실측(exit 6) + ID 거부 CLI 실측(exit 2) + 보조 번들 2회 재빌드 지문 동일. 결과 `evidence/mutation_runner_v228rc1_selftest.json` **40/40 PASS** |
| `golden-diff-v228rc1.mjs` | **EXT-V228-09** — 골든 비교기 결속판: `.progress.jsonl` 첫 줄 `__meta__` binding(기준선/후보 dist·fixture manifest·fixture 문서 지문·검수기 키트+비교기 지문·접수번호 집합 지문), 불일치/legacy 재사용 거부(exit 2), 접수번호 집합 완전 일치 검증(불완전 exit 3), `--reset`(.bak 보존) |
| `tests/golden_diff_v228rc1.selftest.mjs` | 골든 비교기 자체 시험 18건(실제 3문서 fixture 부분집합 E2E — 신규·재개·거부 5종·충돌/동일 중복·시간분할·reset·집합 대조). 결과 `evidence/golden_diff_v228rc1_selftest.json` **18/18 PASS** |
| `evidence/golden-diff-v227-v228-rc1.json` (+ `.progress.jsonl`) | RC1 결속 비교기로 **실제 63문서 전체 재관측**: 63/63 완료 · 접수번호 집합 완전 일치 · 변경 1문서 하이퍼코퍼레이션 **76경로(원본 `golden63-diff-v227-v228.json` 과 항목 단위 완전 동일)** |
| `golden-76-classification.md` · `.json` | **76변경 경로별 업무 의미 분류 초안**(컨테이너 9 vs 리프 67 등) + `recipientTableRejected` 의미 분석 + v228 회귀 요약 기재 정정. 검증 10/10 |
| `specs/frozen-v228rc1-separation-spec.json` | **분리 선동결 13시험** — `CONT-06A/B/C`(3) + `AL-04/05/06/07/09` 각 `-U`/`-P`(10). 원본 `frozen-v821-spec.json`·`frozen-spec-v2.json` 무수정 보존 |
| `specs/frozen-v228rc1-external-reference-spec.json` | **신규 선동결 26시험** — `REP-01~10` · `LINK-01~04` · `CONT-X01~02` · `API-X01~04` · `EVT-X01~06` + 기존 동등/관련 시험 **연결표**(동등 3 · 관련-비중복 15) |
| `evidence/v228rc1-separation-spec-v228-baseline.json` | 분리 스펙 13시험을 동결 v228 내부 번들로 관측한 기준선 — **13/13 PASS**(RC1 구현 전 기대 고정 · v228 현황) |
| `scripts/` | 생성기 `make_v223eval_audit.py` · `make_rc1_specs.py` · `make_golden76_classification.py` · 기준선 관측기 `observe_separation_spec_v228.mjs` (원본 읽기 전용) |
| `evidence/protected-originals-sha256.json` | 보호 원본 패키지·핵심 산출물 지문 + `/workspace/dart` HEAD 무변경 실측 |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외) — `sha256sum -c SHA256SUMS.txt` |

## 2. EXT-V228-10 — `v223eval` 176건 중 미분류 1건 규명

- `v223eval-v228.log` 요약: `total 176 · pass 167 · fail 3 · invalid 0 · observation 5` → 인쇄된 합 **175**, 차이 **1**.
- **누락 1건의 정체: `IND222-41`** (adv222 41번째, area `K4-consistency`, kind `positive`)
  - `results[]`: `status:"fail"`, `deferred:"L4 공개 계약 — 미적용 합병보정 행이 공개 mergerAdjustment.rows 에 남는다. 공개 필드 의미 변경은 별도 승인 후보(v2.2.3 범위 밖)."`, `deferredFail:true`
  - 기록 위치: `suites.adv222.results[40]`, `suites.adv222.deferredFails[0]` — **실종 아님 · 중복 아님 · 제품 결함 아님**
- **원인(집계 표기 누락)**: `run-v223.mjs` L135–137 이 `deferred` 선언 FAIL 을 `countedFails`(=`fail` 집계)에서 제외하고 `deferredFails[]` 에만 보존한다. 그런데 요약·로그(L176 `console.log`, L179 `suites` 요약)는 `total/pass/fail/invalid/observation` 만 출력하고 `deferredFail` 수를 출력하지 않는다 → 176 ≠ 167+3+0+5.
- **상태 보존식 검증(성립)**: `176 = PASS 167 + FAIL 3 + INVALID 0 + HELD 0 + OBSERVATION 5 + SKIPPED 0 + DEFERRED_FAIL 1 + 기타 0`, **중복 0 · ID 중복 0 · 실종 0**.
- 기대 ID 매니페스트(`expected-ids.v223.json`) 176건 = 결과 176건, 4개 스위트(v223 52 / enhanced222 45 / adv222 41 / legacy38 38) 모두 집합·순서 일치.
- adv222 41건 전수: `PASS 40 + DEFERRED_FAIL 1(IND222-41)` — ID별 결과는 `v223eval-adv222-audit.json` 의 `adv222.byResult`·`manifestOrderReconciliation` 참조.
- v227 결과(`v223eval-v227.json`)도 동일하게 175 합·IND222-41 deferred → **v228 신규 회귀 아님**.
- 권고: 요약 JSON·로그·suites 요약에 `deferredFail`(및 ID)을 명시 버킷으로 출력하고, 평가기 집계 테스트에 보존식 단언 추가(런너 원본은 이 트랙에서 수정하지 않음).

## 3. EXT-V228-08 — 하류 검수기 교정

- **교정 전(v228)**: `reExposedAsConfirmed: apiAmount === 500000000 && webShows500M` (AND) → API만·웹만·자동 재산출·요약/발송 오노출 시 false(거짓 PASS 가능). 종료 코드는 결과와 무관하게 `0`.
- **교정 후(RC1)**:
  - `judgeExposureChannels({apiExtracted, apiProjected, web, summary, outbound, target})` → 5채널 독립 판정: `apiConfirmed` / `webConfirmed`(개인 금액·합계) / `webRecomputed`(주식수×발행가) / `summaryConfirmed` / `outboundConfirmed`. `anyExposure = OR` → `reExposedAsConfirmed`.
  - 음성 대조 4종(단위시험): EX-02 API만 노출, EX-03 웹만 노출, EX-04 자동 재산출(10억), EX-05 요약 오노출, EX-06 발송 오노출 — 각각 단독으로 재노출 true. EX-08 금액 문자열 경계(‘15억’·‘1,500,000,000’은 5억 오탐 아님).
  - `evaluateGate({executionComplete, businessChecks, mode})`: 관측 성공과 업무 PASS 분리. 정식 게이트 `0=PASS / 1=업무 FAIL / 2=실행 실패·미완료`. `--mode=collect` 는 관측 성공이면 업무 FAIL 이어도 exit 0(verdict 보존).
  - `strictSummaryOutcome` 성공 판정 한 줄에 변이 지점 `MUTATION_POINT M228-12S` 명시(제품 변이 M228-12 와 구분).
- **실측**:
  - v228 번들: `PASS`, `gateExitCode 0`, 5채널 전부 false, `consumedAndExcluded true` — exit **0** (`evidence/downstream_verifier_v228rc1_v228.json`)
  - v227 번들: `FAIL`, `gateExitCode 1`, `apiConfirmed true`·`webConfirmed true`, `linkedStatusPresent false` — exit **1** (`evidence/downstream_verifier_v228rc1_v227.json`)
  - 번들 누락: `INCOMPLETE`, `gateExitCode 2`, `observationSucceeded false` — exit **2** (CLI-03)
  - 자체시험 **43/43 PASS** (v228 22 유지 + EX 8 + AC 5 + RV 3 + CLI 5)
- 경계: 실제 HTTP 라우트·운영 DB·실제 브라우저 렌더링·실발송은 미검증(제품 함수 인프로세스 호출까지).

## 4. EXT-V228-07 — 변이 실행기 교정

- **M228-12 vs M228-12S 구분** (`mutations-v228rc1.mjs` `M228_12_CLASSIFICATION`):
  - `M228-12` = `product-chunk-contract`: 제품 `telegram.ts messageChunks("")` → `[]` (빈 문자열 청크 계약 변이, 대상=제품)
  - `M228-12S` = `verifier-success-gate`: 검수기 `strictSummaryOutcome` 성공 판정을 `chunks.length > 0` 로 → 오류 문자열·빈 요약을 정상 성공으로 오인(대상=검수기, v8.23 §11.1 의 의미 변이)
  - 중복 아님(대상·의도·검출 단언 상이). `M228-12S` 실제 적용 실측: 기준선 PASS → 변이 후 `SUMMARY_ERROR`·빈 문자열 모두 `success:true` 오인 → 단언 **FAIL = killed(detected true)**, 검수기 원본 파일 sha 변이 전후 동일(`restoreOk true`, 임시 복사본만 변이·삭제).
- **`--resume` 결속**: 결과 JSON 에 `binding` 기록 — `baselineDistSha256` · `productSourceFingerprint`(api-server/src + dart-admin/src 전 파일 지문) · `testDefinitionFingerprint`(실행기·변이 목록·fixture·참조 스펙) · `mutationListFingerprint`(ID·치환 문자열·단언 함수 원문) · `envContract`(node·platform·NODE_ENV·build 명령/스크립트·보조 빌더·청크 계약) · `verifierTargetSha256`. 하나라도 다르면 또는 binding 없는 구 결과면 `RESUME_REFUSED` exit **6**, 결과 파일 무수정. (BD-01~12 · CLI-M03/M04 실측)
- **ID 검증**: 레지스트리 중복(exit 2) · `--ids` 중복(exit 2) · 미등록 `--ids`(exit 2, tree 접근 전) · 완료 커버리지 누락/중복/미등록(exit 7). 레지스트리 32종 = 기존 19 + M228-01~12 + M228-12S. (TR-01~03 · ID-01~08 · CLI-M01/M02)
- **보조 번들 복구 지문**: `auxFingerprintOf`(public projection sha · inspector model sha), 변이별 `auxMutatedFingerprint`/`auxRestoredFingerprint`/`auxRestoreOk`, 종료 시 `aux.baseline` vs `aux.final` 일치 검증(불일치 시 실패). 실제 2회 재빌드 지문 동일 실측(AUX-04/05).
- 자체시험 **40/40 PASS** (`evidence/mutation_runner_v228rc1_selftest.json`).
- **미실행(명시)**: 본 트랙은 검수기·runner 교정·단위/CLI 검증까지 수행했고, 제품 트리 대상 31+1 변이 전체 재실행은 RC1 구현 트랙(`d03-v228-rc1-impl`) 소관이다(격리 v228 제품 트리는 이미 삭제됨). runner 는 RC1 트리에서 그대로 실행 가능하다.

## 5. EXT-V228-09 — 골든 비교기 결속 & 76변경 분류

- **결속 재개**: 진행파일 첫 줄 `{"__meta__":true,"schema":"d03-golden-diff-progress-v2","binding":{…}}`.
  - 재개 시 `distBeforeSha256`·`distAfterSha256`·`fixtureManifestSha256`·`fixtureReceiptSetSha256`·`fixtureDocsDigest`(63 zip sha)·`verifierFingerprint`(관측 키트 3모듈+비교기) 불일치 → exit 2 거부(진행파일·결과 무수정).
  - binding 없는 v228 형식 legacy 진행파일 → `unbound-legacy-progress` 거부, `--reset` 시 `.bak-<ts>` 로 원본 보존 후 새 시작.
  - 접수번호 집합: 진행파일 내 manifest 밖 접수번호 → 즉시 거부, 같은 접수번호 충돌 중복 → 거부, 동일 중복 → 1회 계산. 완료 시 누락/추가 0 이 아니면 exit 3(incomplete). 시간 분할(`--max-ms`) 중단도 exit 3 후 재개 가능.
- **실측**: 자체시험 **18/18 PASS**(3문서 부분집합 E2E).
  - 전체 63문서 재관측(`evidence/golden-diff-v227-v228-rc1.json`): `docsTotal 63 · docsObserved 63 · complete true · receiptSetMatch true · keyOrderSame true`, 변경 문서 1건(하이퍼코퍼레이션 76경로) — **v228 원본 결과와 항목 단위 완전 동일**.
- **76변경 분류 초안**(`golden-76-classification.md`):
  - 76 = removed 74 + modified 2 + added 0.
  - **컨테이너 9** = 최상위 배열 2(`["recipientDetails"]` 7→0, `["subscribers"]` 3→0) + 행 컨테이너 7(`["recipientDetails", i]`); **리프 67** = recipientDetails 필드 리프 64 + subscribers 이름 리프 3.
  - 업무 의미: **76/76 = `PRF-05B` 의도된 변경** — v227 이 과거 표222(2025-06-27 제3자배정 대상자 변동내역)에서 현재 대상자로 승격한 7행·3명 제거. 그룹 총액 3셀(370/370/350억)이 개인 금액으로 복제돼 있던 것 포함. 금액 리프 합 1,982억원은 과거 표222 산술합(현재 조달금액 20,443,500,000원 불변). 예상 밖 변경 **0**.
  - **`recipientTableRejected`**: 76변경에 **없음**(v227=false → v228=false, 값 불변). 골든 스냅샷 기대 해시는 `true`(`b5bea41b…`) — 기존 88건 스냅샷 불일치 목록의 일부(v227 부터 존재). 의미: 가드는 과거 7행 합 1,982억 vs 조달 204.435억(9.7배>3배)으로 표를 거부해 true 기록했고, v227 은 가드를 피해 false+오승격, v228 은 표222 를 과거 이력으로 분리해 **현재 행 0·내부 historicalEvidence 18행(고유 7·물리 금액 7·GROUP_TOTAL 3/INDIVIDUAL 4)** 이지만 표를 '거부'로 표시하지 않아 false 유지. 계약 방향은 별도 결정 사항으로 남김.
  - **v228 회귀 요약 기재 정정**: “74경로 + subscribers/recipientTableRejected 2” → 실제 **recipientDetails 72경로(배열 컨테이너 1 + 행 컨테이너 7 + 필드 리프 64) + subscribers 4경로(배열 컨테이너 1 + 이름 리프 3) = 76**, `recipientTableRejected` 는 76변경에 없음.

## 6. 기대 충돌 분리 선동결 스펙

- **`specs/frozen-v228rc1-separation-spec.json` (13시험, `frozenAt 2026-12-27T11:45:00.000Z`)** — 원본 무수정 보존:
  - `CONT-06A`(명시 연속 근거 없음 → UNRESOLVED/SEPARATE·1행), `CONT-06B`(명시 연속 근거 있음 + 단위 상충 → CONTINUE·둘째 금액 HELD), `CONT-06C`(명시 연속 근거 있음 + 단위 일치 → 정상 20억원 환산 2,000,000,000).
  - `AL-04/05/06/07/09` 각각 `-U`(identityProof 없음 → 행 전원 UNPROVEN·hold·keptIndexes []) · `-P`(identityProof PROVEN 입증 → 원본 AL 본래 계약: keptIndexes·dispositions·duplicateClassifications·DERIVED·match).
  - **v228 기준선 관측 13/13 PASS** (`evidence/v228rc1-separation-spec-v228-baseline.json`).
- **`specs/frozen-v228rc1-external-reference-spec.json` (26시험)**: `REP-01~10` · `LINK-01~04` · `CONT-X01~02` · `API-X01~04` · `EVT-X01~06`. 각 시험에 `input`·`expect`·`observationContract`·`linkage` 수록.
  - 기존 동등/관련 연결: `API-X01~03` ↔ RC1 검수기 자체시험 `EX-02/EX-03/EX-04`(동등 표현), 그 외 `PRF-05A/06/01`, `AL-04/06`, `EVT-09/11/15`, `CONT-03/08B` 등과 관련-비중복으로 연결표에 명시(동등 3 · 관련-비중복 15 · 신규 8).
  - 상태: **구현 전 선동결 완료** — RC1 구현 트랙이 이 입력/기대를 그대로 사용한다(사후 기대 변경 금지).

## 7. 재현

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
cd /workspace/downloads/d03-v228-rc1-verifier-20261227

# 1) v223eval 감사 재생성
python3 scripts/make_v223eval_audit.py

# 2) 검수기 자체시험·번들 실측·CLI 종료 코드
node tests/downstream_verifier_v228rc1.selftest.mjs                    # 43/43 PASS
node downstream_verifier_v228rc1.mjs --out evidence/downstream_verifier_v228rc1_v228.json   # exit 0
node downstream_verifier_v228rc1.mjs --out evidence/downstream_verifier_v228rc1_v227.json \
  --pure /workspace/downloads/d03-v227-impl-20261227/tests/bundles/downstream-v227.mjs \
  --service /workspace/downloads/d03-v227-impl-20261227/tests/bundles/service-v227.mjs \
  --public /workspace/downloads/d03-v228-spec-and-verifier-20261227/bundles/public-projection-v227.mjs \
  --inspector /workspace/downloads/d03-v228-spec-and-verifier-20261227/bundles/inspector-model-v227.mjs  # exit 1

# 3) 변이 실행기 자체시험(M228-12S · resume · ID · aux)
node tests/mutation_runner_v228rc1.selftest.mjs                        # 40/40 PASS
# RC1 제품 트리에서 전체 변이 실행(RC1 구현 트랙):
# node run-mutations-v228rc1.mjs <api-server-tree> <baseline-dist.mjs> out.json [--ids=a,b] [--resume]

# 4) 골든 비교기 자체시험 · 전체 재관측 · 분류 재생성
node tests/golden_diff_v228rc1.selftest.mjs                            # 18/18 PASS
node golden-diff-v228rc1.mjs /workspace/downloads/d03-v227-impl-20261227/dist-v227.mjs \
  /workspace/downloads/d03-v228-impl-20261227/dist-v228.mjs evidence/golden-diff-v227-v228-rc1.json --max-ms=280000
python3 scripts/make_golden76_classification.py

# 5) 선동결 스펙 재생성 · v228 기준선 관측
python3 scripts/make_rc1_specs.py
node scripts/observe_separation_spec_v228.mjs                          # 13/13 PASS

# 6) 체크섬
sha256sum -c SHA256SUMS.txt
```

## 8. 미검증·범위 밖 (명시)

- **RC1 구현 후보(`d03-v228-rc1-impl`)에 대한 실행은 본 트랙에서 하지 않았다** — 구현 트랙이 병렬 수행 중이다. 본 트랙의 검수기·runner·비교기·스펙은 v228 동결 번들/원본에 대해 실측·검증했으며, RC1 후보에 적용하는 것은 RC1 구현·통합 검증 단계의 일이다.
- `run-mutations-v228rc1.mjs` 의 제품 변이 31종 전체 재실행은 격리 제품 트리가 이 트랙에 없어 수행하지 않았다(설계상 RC1 트리에서 바로 실행 가능, M228-12S·resume·ID·aux 는 E2E 검증됨).
- 실제 HTTP 라우트 응답·운영 DB 읽기/쓰기·실제 브라우저 렌더링·실발송·Gemini 호출 없음. 제품 함수 인프로세스 호출까지가 증거다.
- 기존 원본(`frozen-spec.json`·`frozen-spec-v2.json`·`frozen-v821-spec.json`·v228 스펙 3종·R3 원본·골든 스냅샷)은 수정하지 않았다. 골든 스냅샷 재캡처·`recipientTableRejected` 계약 결정은 별도 승인 사항이다.
