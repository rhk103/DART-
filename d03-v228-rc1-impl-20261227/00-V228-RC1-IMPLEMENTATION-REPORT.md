# D-03 v2.2.8-RC1 최종 집중 교정 — 구현·통합 검증 보고서

- 작성: 2026-12-27 (Asia/Seoul) · 승인 `#173561` (`D-03 v8.23 §20`) · 격리 트랙 `d03-v228-rc1-impl`
- 성격: **격리 후보 구현·검증 산출물.** 공개 API 실제 적용·제품 저장소 변경·GitHub 업로드·운영 DB·CI 는 하지 않았다.
- 기준선(동결): `v228` — `dist-v228.mjs` `d6f54899723abaf9cd2fb802f7ab48ce5f519d5afe3a4216f54aead1b6436ea5`
  · `v227-to-v228.patch` `53328e09…` · `v228` 패키지 `SHA256SUMS.txt` 재검증 전 항목 OK · `v228-rc1-verifier` 패키지 `SHA256SUMS.txt` 전 항목 OK
  · `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경(untracked `BLOCKED.md`·`reports/` 는 기존 것)
- 최종 후보 지문: **`dist-v228-rc1.mjs` `7fcd855efae047c8a52b3d78c4bcca9ae592b57a3ce5964bb33c818c786b4582`**
  · `dist-v228-rc1-internal.mjs` `9d4875000ff5b43bad897ac029bb5027796f1fab886e1422607f56103a37b0d8`
  · `v228-to-v228-rc1.patch` `885a1747771371116022b9cf867a9e230beac692ebde4f2156712f02a0e31dd2` (`git apply --check` OK · v228 트리에 적용 후 RC1 소스와 diff 0)
  · 번들: `downstream` `9efe3701…` · `service` `5e1049fe…` · `public-projection` `09f3bf7a…` · `inspector-model` `ec3290c1…`
- 기준선 재현: `v225` patched 전체 + `v226` delta + `v226-to-v227.patch` + `v227-to-v228.patch` 로 재구성한 v228 트리가 tsc 0·build 0 으로 **`d6f5489…` 를 바이트 동일하게 재현**한 뒤, 그 위에 RC1 변경을 얹어 최종 dist `7fcd855e…` 를 빌드했다. 모든 시험·검수기·변이는 이 최종 dist·최종 번들로 재실행한 결과다.

## 1. 산출물

| 파일 | 역할 |
|---|---|
| `dist-v228-rc1.mjs` (+`dist-v228-rc1-internal.mjs`) | RC1 최종 빌드(dart-client) · 내부 프로브 번들 |
| `v228-to-v228-rc1.patch` | v228→RC1 소스 패치(16수정+3신규, 17파일, 1,713줄) — `git apply --check` OK |
| `bundles/{downstream,service,public-projection,inspector-model}-v228rc1.mjs` | 하류 시험용 번들 |
| `01-V228-RC1-AMOUNTSTATUS-CONTRACT-IMPACT.md` | 공개 `amountStatus` 최소 계약 영향표 |
| `results/rc1-specs-observation.json` | 선동결 스펙 39시험(분리 13 + 외부참조 26) 관측 결과 |
| `results/baseline-v228-risk-repro.json` | 수정 전(v228) 위험 재현 실측 |
| `results/v228suite-on-rc1.json` | v228 스위트(34+8+6+GRID8) RC1 관측 |
| `results/golden63-v228-vs-rc1.json` | 골든63 전체경로 diff(v228↔rc1) |
| `results/cohort33-rc1.jsonl` · `cohort33-diff-v228-vs-rc1.json` | 코호트33 RC1 재파싱·v228 대조 |
| `results/full-node-test-rc1.log` · `product115-rc1.log` · `adv35-rc1.*` · `enhanced38-rc1.*` · `e224-rc1.*` · `v223eval-rc1.*` · `adv-v223-rc1.*` | 회귀 |
| `results/mutations-verifier-runner-29.json` · `mutations-rc1-extra-15.json` | 변이(교정 실행기 29 + RC1 보충 15) |
| `results/t3/` | T3: `tg-00-15-rc1.json`(TG 16), `recheck-existing-84-7-rc1/`(합성84·음성7), RC1 핀 사전고지 사본 |
| `results/amountstatus-contract.json` | `amountStatus` 계약 9케이스·저장 파이프라인 관측 |
| `tests/*.mjs` · `tests/spec/*.json` | RC1 관측기·보충 변이 실행기·계약 관측기·베이스라인 재현기·선동결 스펙 사본(원문 동일 지문) |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외) — `sha256sum -c` OK |

## 2. 구현 변경(집중 교정 범위 — EXT-V228-01~06 + 공개 `amountStatus` 최소 계약)

신규 내부 모듈 3개(공개 계약 아님):
- `src/dart-bot/parse/recipient-projection-authority.ts` — `RecipientCoverage`(COMPLETE_NONEMPTY·CONFIRMED_EMPTY·PARTIAL·UNRESOLVED·FAILED), `deriveRecipientCoverage`, `ProjectionAuthority`, `decideRecipientProjection(Detailed)`(v8.23 §18.1 순서), `classifySourceRelation`/`parseEventId`/`storedDocumentIdOf`(documentId≠eventId), `decideLegacyRecipientProjection`, `linkRowDecision`, `isDisputedAmountStatus`, `toPublicAmountStatus`, `declaresPartialRecipientList`.
- `src/dart-bot/parse/recipient-row-identity.ts` — 행 물리 신원 키(`allocationRowKey`) WeakMap 레지스트리(공개 JSON 불변).
- `src/dart-bot/parse/event-attribution.ts` — 사건 귀속 조합 판정(`classifyAllocationEventAttribution`, `deriveDocumentEventContext`, `extractHeadingDate`, `hasStrongHistoricalTitle`).

기존 파일 수정(요지):
| 파일 | 변경 |
|---|---|
| `service.ts` | ① 정본 교체 권한을 긍정 입증 기반으로 교체(`sourceReadComplete === true` + 커버리지 + 사건 일치 + 식별자). 미완료·미확정·부분·파싱 실패·미확정 관련 표 → HOLD(기존 배열·구독자 보존). 비어 있지 않은 기존 배열만 교체 대상, **기존 0건 → CREATE_FILL(신규 객체 채움)**, 확정 빈 결과 → REPLACE_EMPTY, 추출 실패 빈 결과 → 교체 금지. 구버전(커버리지 없는 v226/v227 판정)은 "완료 명시 + 비어 있지 않은 결과"에 한해 호환 교체. ② `documentId`≠`eventId`: 같은 문서·다른 사건 → 전체 교체로 사건 격리(혼합 금지) · 다른 문서·다른 사건 → 기존 레코드 불변 + **별개 레코드 객체**(`outcome.separateRecord`, emptyExtracted 에서 새로 만들어 과거 키 잔존 0·새 문서 access number 만 사용) · 다른 문서·같은 사건(정정) → `REVISION_HOLD`(명시 처리 전 덮어쓰기 금지). ③ 교체·채움 시 내부 키 일관 초기화(`extractedDocumentId/EventId/TemporalRole`, `amountCandidates`, marker `authoritative-replace|authoritative-replace-empty|new-object-fill`). ④ 금액 보류·충돌 투영은 물리 신원 키 연결(`linkRowDecision`: row-key → index+name → none)만 사용, 근거 연결 실패 + 미연결 보류 판정 존재 시 위치 추정 대신 `HELD`+`row-decision-link-unresolved`. 공개 상태 HELD|CONFLICT 최소 계약, `ownership` 등 내부 근거는 `amountCandidates` 에만 보존. |
| `structured-readers.ts` | `unit-declaration-row` 를 `continuationEvidence` 에서 제거(단위 선언은 금액 해석 근거·연속성 근거 아님, CONTINUE 분기에서 표 자신의 단위 재해석은 유지). SEPARATE 배정표 귀속을 `classifyAllocationEventAttribution` 조합 판정으로 교체(명시 다른 사건·강한 과거/이력 표제·앞선 구획보다 이른 표제 일자·증권 역할 충돌·회차 앵커 충돌 → 과거/별도 범위, 그 밖 명시 범위 전환 문구 있을 때만 재개). 문서 현재 사건 문맥이 없으면(합성·레거시 표) 과거로 내리지 않음(classifyStateHistoryRole 계약 유지). `recipientCoverageSignals`·`confirmedEmptyReason` 반환, identityEvidence 에 `allocationRowKey` 추가. |
| `table-role-boundary.ts` | `EXPLICIT_CONTINUITY_TOKENS` 에서 `unit-declaration-row` 제거. |
| `target-allocation.ts` · `structured-fields/funding.ts` | `declaresPartialRecipientList` 공유, `rowDecisions` 에 `allocationRowKey`/`sourceCellId` 기록, 행 객체에 WeakMap 물리 신원 등록. |
| `structured-fields/recipients.ts` | 공모(주주우선/일반/소액) 지정 대상자 없음 → `confirmedEmptyReason = public-offering-no-designated-recipients`. |
| `dart-client.ts` | 내부 판정에 `recipientCoverageBasis`·`recipientCoverage`/`recipientCoverageReason`·`sourceReadComplete`·`parseFailure` 부착(`RECIPIENT_ALLOCATION_FORMS` 9서식만 applicable; 사채 취득·처분·가액조정 등은 비적용=CONFIRMED_EMPTY 근거). |
| `parse/internal-decisions.ts` | `RecipientCoverageBasis`·커버리지 필드 타입 추가(내부 전용). |
| `types.ts` · `routes/public.ts` | 행 `amountStatus?: "HELD" \| "CONFLICT"` 공개 최소 계약. 공개 변환: 내부 키(`extractedEventId`·`extractedTemporalRole` 추가) 제거, 구 4상태(GROUP_TOTAL/EVENT_TOTAL 등) → HELD 호환 투영, `amountCandidates` 등 내부 근거 비노출. |
| `renderers/index.ts` | 행 `amountStatus` HELD|CONFLICT 단일 대상자 폴백 차단 보강. |
| `extracted-store-guards.ts` | marker mode 3종(`authoritative-replace`, `authoritative-replace-empty`, `new-object-fill`) → `recipients-authoritative-projection` 기록. |
| `dart-admin/src/lib/inspector-model.ts` | 행 금액 파생: 실제 0원 보존(키 존재+숫자 0 → 0), 명시 null·HELD/CONFLICT → 파생 금지(null), 키 부재만 shares×issuePrice 파생. |
| `build.mjs` | 새 모듈 3개를 저장소 단위시험 export 목록에 추가. |

## 3. 수정 전(v228) 위험 재현 → 수정 후(RC1) 실측 (`results/baseline-v228-risk-repro.json`)

| 위험(감사 항목) | v228 실측(동결 번들) | RC1 실측 |
|---|---|---|
| REP-01 `sourceReadComplete` 미제공(undefined) — v228 은 `!== false` 로 완료 간주 | 기존 A·B·C 3행 → **`[신규투자조합D]` 로 교체(정상 3행 소실)** | 기존 `[정상투자조합A,B,C]` 보존 · outcome `HOLD(legacy-source-read-complete-not-true)` |
| REP-02 머리글 미인식 빈 결과(전체 읽기 완료) | 기존 3행 → **`[]` 삭제** | 기존 3행 보존 · `HOLD`(커버리지 FAILED) |
| LINK-01 keptIndexes·최종순서 어긋남 → `rows[finalIndex]` 폴백 | **정상투자조합C 에 CONFLICT 승계**(충돌투자조합은 상태 없음) | 타인 승계 없음: 정상C·충돌투자조합 `HELD`, 정상B 무표시(위치 추정 확정 금지) |
| CONT-X01 단위 선언 행만 있는 둘째 표 | `CONTINUE`(근거 `unit-declaration-row`) → **가상파트너스 승격(2행)** | `UNRESOLVED` → 1행(`가상투자조합`), 가상파트너스 미승격 |
| EVT-X02 과거 사채 `[제2회 사채 발행 배정내역]` | 과거투자조합1·2 **현재 대상자로 승격** | 현재 0행(과거 이력 2행 별도 보존) |
| EVT-X04 더 이른 `납입일 2024.05.15` 표 | 현재투자조합+과거투자조합 2행 | 현재투자조합 1행만 |
| EVT-X05 `기존 투자계약 변경 사항…`(약한 어휘 현재표) | **0행(현재 표 누락)** | 가상투자조합 1행(현재) |
| API-X04 실제 0원 / 구 4상태 공개 호환 | 웹 0원 → **null(0원 소실)** · 공개 `GROUP_TOTAL` 그대로 노출 | 웹 0원 유지 · 공개 `HELD` 호환 투영 |

정상정보 소실 0 동시 확인: 골든63 v228↔rc1 **변경 문서 0/63**(구조 불변) · 코호트33 **33/33 동일** · 전체 `node --test` 실패 집합 v228 과 완전 동일(신규 0).

## 4. RC1 통합 검증 결과 (최종 dist `7fcd855e…`)

### 4.1 선동결 RC1 스펙 39시험 (`results/rc1-specs-observation.json`) — **39/39 PASS**
- 분리 스펙 13: `CONT-06A/B/C` 3/3 · `AL-04~09 -U/-P` 10/10
- 외부참조 스펙 26: `REP-01~10` 10/10 · `LINK-01~04` 4/4 · `CONT-X01~02` 2/2 · `API-X01~04` 4/4 · `EVT-X01~06` 6/6
- 관측 경로(각 시험의 `observationContract` 그대로):
  - `REP-01~04` — RC1 순수 함수 `decideRecipientProjection(Detailed)` 에 `incoming.decision` 을 `ProjectionAuthority` 로 매핑해 판정 + 저장 의미(REPLACE/REPLACE_EMPTY/HOLD) 적용 결과.
  - `REP-05~10` — 제품 저장 진입점 `service.applyParsedStructuredToExtracted` 에 내부 판정 부착 구조화를 넣어 `outcome`(relation·decision·separateRecord)·저장 예정 객체를 관측. REP-08/09 는 다른 문서·다른 사건 경로가 돌려준 **별개 레코드 객체**(`outcome.separateRecord`)를 "저장 예정 객체"로, 기존 객체 불변도 함께 확인.
  - `LINK-01~04` — 제품 `resolveTargetAllocation`(reorderedRows 는 그 순서로) — `sourceCellId` 로 결과 행 연결.
  - `CONT-X01~02`·`EVT-X01~06` — 제품 `extractTargetRecipients`·`parseReportDocumentHtml`.
  - `API-X01~03` — 교정 검수기 `downstream_verifier_v228rc1.mjs` `judgeExposureChannels`+`evaluateGate`(EX-02/03/04 와 동등 표현). `API-X04` — 제품 `toPublicExtracted` → `recipientGroupsOf`.

### 4.2 v228 스위트 RC1 관측 (`results/v228suite-on-rc1.json`)
| 그룹 | 결과 | 비고 |
|---|---|---|
| frozen-v821 34 | **30 P / 3 F / 1 변이설계** | FAIL `CONT-01`·`CONT-06`(v228 과 동일) + **`CONT-03` 신규 충돌**(EXT-V228-05) — §6 |
| frozen-v228 8 | **8/8 PASS** | PRF-05A·05B·10B·CONT-01R/R2/N/D·08B |
| bluemtec 6 | **신규 5/5 + R3-original 보존** | — |
| GRID 8 | **8/8 PASS** | — |

### 4.3 회귀
| 항목 | 결과 | v228 대비 |
|---|---|---|
| 전체 `node --test` (api-server test/*.test.mjs) | **1289 tests · 1228 pass · 59 fail · 2 skip** | 실패 이름 집합 **완전 동일(신규 0·소멸 0)** — `results/full-node-test-rc1.log` |
| product115 (v221/222/223 저장소 시험 .ts) | **111 P / 4 F**(#70·#102·#114·#115) | 동일 실패 ID |
| adv35(적대35) | **35/35 PASS** | 동일 |
| 강화38(v225) | **38/38 PASS** | 동일 |
| e224(40) | **39 P / 1 F(E224-P02)** | 동일 |
| v223eval(176) | **167 P / 3 F(V223-34·46·47) / 5 obs** | 동일 |
| adv-v223(40) | **39 P / 1 F(IND223-25)** | 동일 |
| 골든63 전체경로 diff(v228↔rc1) | **63/63 관측 · 변경 0문서** | 구조 불변(정상정보 소실 0) |
| 코호트33(v228 jsonl 대조) | **33/33 문서 완전 동일** | structured+attribution+resolution |

### 4.4 T3 (감사 §17 — v228 실행 근거 부재 → RC1 에서 실행)
- **TG-00~15: 16/16 PASS** (`results/t3/tg-00-15-rc1.json`, 교정 키트 v227 그대로·기대 선동결 파일 무수정).
- **합성 84 단언 + 음성 대조 7** (`results/t3/recheck-existing-84-7-rc1/`): `assertionCount 84`, `allAssertionsPassed {v225:true, v226(RC1):true}`, 게이트 `executionGate 0 · accuracyVerdict PASS · completeTargetCoverage true`(v225·RC1 양쪽), 음성 7종(missing·duplicate·unknown·notExecuted·missingGroup·targetFailed·collectionOnly) 전부 검증 true.
  - 실행 방법: v227 교정 키트의 `v227e_recheck_ext08_crosscheck.mjs` 사본에서 **사전동결 JSON 의 `pins.v226` 후보 핀만** `dist-v228-rc1.mjs`(sha/bytes)로 바꿔 실행했다(`results/t3/v819-t3-ext08-precommit-rc1.json`, `rc1-t3-ext08-crosscheck.mjs`). 84 단언·7 음성 기대값·v225 기준선 핀은 원문 그대로(사후 기대 변경 없음). 참고로 이 스크립트의 골든 계약 비교는 v225↔RC1 누적 차이(과거 v226~v228 교정분)를 observe-only 로 기록한다(계약 단언 topLevelKeySet·type·arrayLength·elementKind 전부 PASS).

### 4.5 변이 (총 44회 — 전부 killed · 원복 지문 OK)
- 교정 실행기 `run-mutations-v228rc1.mjs`(검수기 트랙 제공) **29종 = 기존 19 + M228-01~08·12 + M228-12S** (M228-09/10/11 은 앵커 이동으로 FIND_ERROR 가 나므로 아래 보충): **29/29 KILLED(business-assertion FAIL) · restore 29/29 · auxRestore(public·inspector) OK** — `results/mutations-verifier-runner-29.json`.
- RC1 보충 `run-rc1-extra-mutations.mjs` **15종 = 이동 앵커 3(M228-09R/10R/11R, 같은 의도) + EXT-V228 대응 신규 12(MRC-01~12)**: **15/15 KILLED · restore 15/15 · 재빌드 dist 지문 = 기준선 일치 · aux(public·inspector) 변이 전/후/복구 지문 일치** — `results/mutations-rc1-extra-15.json`.
  - MRC-01 sourceReadComplete 누락→REPLACE / MRC-02 PARTIAL 교체 / MRC-03 CONFIRMED_EMPTY→HOLD / MRC-04 단위선언·모양만 CONTINUE / MRC-05 사건 귀속 판정 무력화 / MRC-06 linkRowDecision 위치 폴백 / MRC-07 공개 변환 amountCandidates 누출 / MRC-08 구 4상태 공개 노출 / MRC-09 0원 소실 / MRC-10 별개 레코드 과거 내부 키 잔존 / MRC-11 접수번호 혼합 / MRC-12 이른 일자 과거 구획 판정 무력화.
- 동결 v228 변이 목록(`mutations-v228.mjs`)·교정 실행기·검수기 원본은 무수정(검수기 패키지 `SHA256SUMS.txt` OK).

## 5. 공개 `amountStatus` 최소 계약 (격리 후보만)
- `01-V228-RC1-AMOUNTSTATUS-CONTRACT-IMPACT.md` 및 `results/amountstatus-contract.json`(9케이스 + 저장 파이프라인 관측).
- 요지: 공개 행 `amountStatus?: "HELD" | "CONFLICT"`(키 부재 = 확정 금액), 소유 범위(`ownership`: GROUP_TOTAL/EVENT_TOTAL)는 내부 `amountCandidates` 에만 보존 · 공개 변환은 구 4상태를 HELD 로 호환 투영 · 실제 0원·null·키 부재 구분 유지 · **실제 API·DB 적용 없음**.

## 6. EXPECTATION_CONFLICT (원본 기대·시험 무수정 보존)
| 원본 시험 | 원본 기대 | RC1 실측 | 근거 |
|---|---|---|---|
| `frozen-v821` CONT-01 | 모양-만 CONTINUE · 2행 | UNRESOLVED · 1행 | v228 과 동일(v821 선동결 ↔ EXT-V821-03 충돌) |
| `frozen-v821` CONT-06 | 동일 | UNRESOLVED · 1행 | v228 과 동일 |
| `frozen-v821` **CONT-03** (v228 에서는 PASS 였음) | 둘째 표의 `(단위: 백만원)` 행 단독 근거 CONTINUE · `[1e9, 2e7]` | **UNRESOLVED · 1행** | **EXT-V228-05 신규 충돌**: "단위 선언은 금액 해석 근거일 뿐 연속성 단독 근거 아님" — 같은 입력의 음성 대조 `CONT-X01` 이 UNRESOLVED·1행을 선동결. CONT-X02(명시 연속 표제+새 단위)는 CONTINUE·단위 재해석(20,000,000)로 PASS 유지 |
| `frozen-v228` PRF-06 | v227 판정으로 다른 문서·다른 사건 입력을 기존 레코드 통째 교체 | **PASS(호환 경로)** | v227 판정에는 문서·사건 정체성 메타가 없어 `decideLegacyRecipientProjection`(완료 명시 + 비어 있지 않은 결과)로 교체된다. RC1 파서 판정(정체성 포함)에서는 같은 입력이 `SEPARATE_RECORD`(기존 레코드 보존·별개 레코드 객체)로 간다 — REP-07/08/09 |

- RC1 개발 중 발견된 저장소 시험 3건(`v227 C 복제표 정규화`, `V228-G 멱등·오염 교체`, `발행결정 인수인 표 사채 권면액`)은 기대를 바꾸지 않고 **구현 쪽 문맥 게이트**(문서 현재 사건 문맥이 없으면 과거로 내리지 않음 · SEPARATE 뒤에는 명시 범위 전환 문구가 있을 때만 재개)로 해결해 v228 과 동일 통과로 되돌렸다(신규 회귀 0). 시험·기대값 무수정.

## 7. 재현
```sh
export PATH=/workspace/.tools/node22/bin:$PATH
PK=/workspace/downloads/d03-v228-rc1-impl-20261227
# 선동결 RC1 스펙 39 (RC1 번들·검수기 필요)
#   RC1_DIR=<임시작업루트> node $PK/tests/observe-rc1-specs.mjs <out.json>
#   (기본 경로는 RC1_DIR 의 dist-v228-rc1-internal.mjs · bundle-*-v228rc1.mjs · verifier 패키지)
node $PK/tests/baseline-v228-risk-repro.mjs <out.json>            # v228 위험 재현 대조
node $PK/tests/amountstatus-contract.mjs <out.json>               # amountStatus 계약 관측
NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs   # 전체 회귀(1289)
node $PK/tests/ref-golden-diff-v228.mjs <v228> <rc1> <out.json>
node $PK/../d03-v228-rc1-verifier-20261227/run-mutations-v228rc1.mjs <api-server-tree> <rc1-dist> <out.json> --ids=<29종>
node $PK/tests/run-rc1-extra-mutations.mjs <api-server-tree> <rc1-dist> <out.json>
```

## 8. 미검증·범위 밖 (명시)
- 실제 HTTP 라우트 응답·운영 DB 쓰기·실제 브라우저 렌더링·실발송은 검증하지 않았다(제품 함수 인프로세스 호출까지). 공개 API 실제 적용·DB 스키마·`invariants`·`issuanceResult.status`·`m-8/9`·`P-1/P-4` 변경 없음.
- Gemini·Codex·GitHub·외부 API 미접촉. 실발송 없음.
- `REP-01~04` 는 RC1 순수 판정 함수 경유로 관측했다(제품 저장 경로는 문서 식별자 없는 합성 입력에서 보수적으로 HOLD — 실제 파서 출력은 항상 문서 지문 documentId 를 갖는다).
- T3 합성84·음성7 은 v227 키트 사본에서 후보 핀만 RC1 로 교체해 실행했다(§4.4).
- 임시 작업 폴더 `/workspace/.tmp/d03_v228_rc1_impl` 은 패키징 후 삭제했다.
