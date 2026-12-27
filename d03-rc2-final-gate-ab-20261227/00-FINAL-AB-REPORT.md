# D-03 v2.2.8-RC2 FINAL-A/B 9건 최종 수락 검증 보고 (EXT-RC2-01 · EXT-RC2-02)

- 근거: `D-03 외부 독립 기술감사 v8.25` §6~§7·§16·§17 최종 수락 검증 승인문(2026-12-27 23:45 KST, hk 승인).
- 고정 기준선(RC2 동결): 감사저장소 `2fb7c2750b56aa88949c392951b9eaa8f8bf24e5` · RC2 패키지 `/workspace/downloads/d03-v228-rc2-impl-20261227/` (`sha256sum -c SHA256SUMS.txt` 66/66 OK, 재확인) · `dist-v228-rc2.mjs` `d87a322daeeca4069e451b1db2379527a12b53388514ab81b362766702b08ec7` · `dist-v228-rc2-service.mjs` `127480f351182eacbc3dfcd7157c9359deb12a6e4b6021d3fcb1002fb048009e`.
- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경(작업 전 존재하던 미추적 `BLOCKED.md`·`reports/` 만 존재). RC2 패키지·원본 감사문서 무변경.
- 신규 산출물 폴더: `/workspace/downloads/d03-rc2-final-gate-ab-20261227/` (이 보고서·`results/`·`scripts/`·`minimal-delta/`·`SHA256SUMS.txt`). 임시 폴더 `/workspace/.tmp/d03_rc2_final_ab/` 는 종료 시 삭제.
- 수행하지 않은 것: 운영 DB 접속·쓰기, 외부 신규 수집, 실제 viewer/HTTP 요청, GitHub/CI, 실발송, Gemini/Codex, 병합/배포. 하네스에서는 `globalThis.fetch` 를 즉시 거부로 막았고(차단 시도 39회 전부 즉시 실패·외부 응답 0), `@workspace/db` 는 mock(첫 행 조회 1회만 fixture 반환, 쓰기 호출 시 예외), 모든 관측은 `dryRun:true`.

---

## 0. 결론 요약

| 구분 | 결과 |
|---|---|
| RC2 무변경 기준선 실측(9건) | 기준 충족 1 / 중대 결함 재현 8 (FINAL-A01·A03·A04·B01~B05) |
| 최소 델타 후 실측(9건) | 기준 충족 7 / 메커니즘 재현 2 (FINAL-A01·A03 — **문서당 주된 사건 하나 명시 계약으로 안전 판단, 코드 미변경**) |
| 최소 델타 | **`artifacts/api-server/src/dart-bot/service.ts` 1개 파일만 수정**(+첨부 패치 247줄, 다른 파일 변경 0). `minimal-delta/rc2-to-rc2-delta.patch` → RC2 트리에 `git apply --check` OK |
| 신규 지문 | delta `dart-client` dist = RC2 와 **바이트 동일** `d87a322d…`(파서 무변경) · delta `service` dist `c09fe84930f21a28d57d074550051db26cfcbb42a4414c7aeaa1bc3f29ef39a7` (3,008,783 B) |
| 영향 회귀 | 전체 `node --test` 1,289(~1228P/59F/2skip, 실패 59건 RC2와 **완전 동일 집합·신규 0**) · RC2 안전성 16/16 · RC1 동결 39/39 · v228 suite RC2와 동일 · 골든63 0변화 · 코호트33 33/33 동일 · T3 기존 증거 성립(dist 바이트 동일) · 변이 49/49 KILLED·원복 일치 |

**판정(권고)**: EXT-RC2-02(FINAL-B)는 **실제 중대 결함이 재현**되어 최소 델타를 적용했다(보류 시 다른 사건 금융 필드 혼입 / 교체 초기화로 인한 기존 금융정보 소실). EXT-RC2-01(FINAL-A01/A03)은 `PRIMARY_EVENT_REPROJECTION` 이 기계적으로 REPLACE 되는 것은 재현되나, ① 제품 저장 모델이 **문서당 주된 사건 하나**(문서 1행 = `extracted` 1객체 = `extractedEventId` 1개)이고 ② 기존 동결 기대 **REP-05**(같은 문서·다른 사건 완전 추출 → event isolation REPLACE, 기존 회차 행 혼합 금지)가 그 교체를 명시하며 ③ **주된 사건 결정 근거**(scope-identity 회차 = 문서 제목·ACODE SEQ_NO 정본, event-attribution ②과거/③증권역할·④다른 회차 표는 `current:false`)가 코드에 존재하므로, 감사문 §6.2의 "기존 명시 계약으로 안전" 조건을 충족한다고 판단해 **A 경로는 코드 변경 없음**. 다만 이 판단은 승인 기준에 대한 해석이므로 감사자·hk 최종 판단 대상으로 명시한다(§2·§3 참조).

---

## 1. 산출물과 지문

| 파일 | sha256 | 비고 |
|---|---|---|
| `00-FINAL-AB-REPORT.md` | (SHA256SUMS.txt 참조) | 이 보고서 |
| `results/final-ab-observation.json` | `results/` 지문 참조 | **delta 후보 9건 실측**(관측기 출력 원문) |
| `results/final-ab-observation-baseline.json` | 〃 | **RC2 무변경 기준선 9건 실측** |
| `results/final-ab-before-after.json` | 〃 | 9건 수정 전/후 대조표(변형별 패스·실패 체크·저장 후 필드) |
| `results/regression-summary-delta.json` | 〃 | 회귀 요약 |
| `scripts/observe-final-ab.mjs` | 〃 | 관측기(§6 재현 명령) |
| `scripts/harness/{entry.ts,mock-db.ts,mock-dart-client.ts}` · `scripts/build-harness.mjs` | 〃 | 격리 하네스(소스 무수정, 번들 단계에서 `@workspace/db`·`dart-client` 조회만 mock 치환) |
| `minimal-delta/rc2-to-rc2-delta.patch` | 〃 | RC2→delta 소스 패치(service.ts 1파일, 247줄) |
| `minimal-delta/delta-fingerprints.json` | 〃 | 기준선·델타 지문 전량 |
| `minimal-delta/dist-delta-service.mjs` | 〃 | delta `service.mjs` 빌드 산출물 |
| `minimal-delta/harness-rc2-{rc2-baseline,delta}-mock.mjs` | 〃 | 기준선/델타 관측 하네스 번들 |
| `results/{rc2-safety-16-delta,rc1-39-on-delta,v228-suite-delta}.json` | 〃 | 스펙 회귀 |
| `results/full-node-test-delta.log` · `golden63-delta.{json,log}` · `cohort33-delta.jsonl` · `mutations-*-delta.{json,log}` | 〃 | 회귀·변이 증거 |

지문(핵심):
- RC2 재구성 트리 검증: v226 작업트리 사본에 `v226-to-v227` → `v227-to-v228` → `v228-to-v228-rc1` → `rc1-to-v228-rc2` 패치를 `git apply`. `tsc --noEmit` 0. `node ./build.mjs` 후 `dist/dart-bot/dart-client.mjs` = **`d87a322d…`**(동결 RC2와 바이트 동일), `service.mjs` 도 빌드 산출 경로 문자열 1곳(길이 1B) 외 전체 바이트 동일 → 트리 충실도 입증.
- delta 후보: 소스 변경 `service.ts` 1파일(`7ea2f92002b97dee71b73d2adeec161fdfd538f73f8393bdb266a700bde19558`, RC2 원본은 `tree/` 사본 보존) · delta `dart-client` dist `d87a322d…`(동일) · delta `service` dist **`c09fe84930f21a28d57d074550051db26cfcbb42a4414c7aeaa1bc3f29ef39a7`** · 내부 프로브 `218106ca…` · service 번들 `7f3c1a3d…` · downstream `7e558cf9…` · public-projection `48ba70c8…` · inspector `cdfee961…` · delta 하네스 `bd9e641c…` · 기준선 하네스 `08427203…`. (전체 값은 `minimal-delta/delta-fingerprints.json`)

---

## 2. FINAL-A01~A04 — `PRIMARY_EVENT_REPROJECTION` 권한 검증

관측 방법: 동결 RC2 내부 번들(`dist-v228-rc2-internal.mjs`)의 `classifySourceRelation`·`deriveProjectionAuthorityMode`로 순수 판정을 기록하고, 같은 RC2 소스 트리에서 `@workspace/db`·`dart-client` 조회만 mock 으로 바꾼 격리 하네스로 **실제 상위 경로** `refreshStoredDisclosureFromSource(id,{replace:true,dryRun:true})` 와 제품 진입점 `applyParsedStructuredToExtracted(extracted, structured, "zip", {recordLifecycle:"EXISTING_RECORD", storedIdentity})` 를 실행해 최종 저장 예정 객체를 실측했다.
fixture: 저장 사건 A = 제1회차 CB(정상투자조합A/B/C, 조달 180억, 발행가 1,000원, 신주 1,800,000주, 전환가 1,000원) · 신규 사건 B = 제2회차 CB(투자자B, 조달 200억, 발행가 2,000원, 신주 2,000,000주, 전환가 2,000원). 사이드카 DB 행은 `dartDisclosures` 1행 fixture.

| ID | 변형 | 순수 판정(relation · authorityMode) | 결론 결정 · replaced | RC2 기준선 실측 | delta 후 실측 | 판정 |
|---|---|---|---|---|---|---|
| **FINAL-A01** | 같은 문서 CURRENT A(저장) vs CURRENT B(신규), 양쪽 정상 완전 추출 | `SAME_DOCUMENT_OTHER_EVENT` · `PRIMARY_EVENT_REPROJECTION` · sameEventProven=false | `REPLACE`(primary-event-reprojection-current-complete) · true | A 3행 → B 1행 교체, 금융필드 전부 B. 기준 "별도 권한 없이 A 삭제 금지" **미충족(재현)** | **동일(변경 없음)** | **재현·계약 안전 판단**(아래 계약 분석) |
| **FINAL-A02** | 잘못 투영된 HISTORICAL A(제1회차) vs 원문상 올바른 CURRENT B(제2회차) | 위와 동일(재투영) | `REPLACE` · true | B로 교정됨(최종 대상자 [투자자B]·사건ID·금액=200억) — **교정 가능 ✓** | 동일 | **기준 충족** |
| 〃 | HISTORICAL 같은 회차 vs CURRENT 같은 회차 | `SAME_DOCUMENT_SAME_EVENT` · `SAME_EVENT_REFRESH` · true | `REPLACE` · true | 같은 사건 갱신으로 교정 ✓ | 동일 | 기준 충족 |
| **FINAL-A03** | 같은 문서 1회차 CURRENT(저장) vs 2회차 CURRENT(신규) | `SAME_DOCUMENT_OTHER_EVENT` · `PRIMARY_EVENT_REPROJECTION` | `REPLACE` · true | 회차1 3행 → 회차2 1행 교체(독립 보존 안 됨). 기준 "독립 사건 보존" **미충족(재현)** | **동일(변경 없음)** | **재현·계약 안전 판단** |
| **FINAL-A04** | A04a 저장 `extractedEventId`·역할 `undefined` + CURRENT B | `UNIDENTIFIED`(same-document-stored-event-id-missing) · `UNRESOLVED_HOLD` | `HOLD` · false | 대상자 A 3행 보존 ✓ 이나 **금융필드 B 혼입**(조달 200억·발행가 2,000·신주 2,000,000·기간 B) ✗ | 대상자·금융필드 **전부 A 보존** ✓ | **기준 충족**(델타로 혼입 제거) |
| 〃 | A04b 저장 사건가족 동일·역할 토큰 `UNKNOWN` vs CURRENT(같은 가족) | `SAME_DOCUMENT_SAME_EVENT`(가족 동일) · `SAME_EVENT_REFRESH` · true | `REPLACE` | 같은 사건의 역할 확정 갱신(다른 사건 삭제 아님) | 동일 | 관찰(결함 아님) |
| 〃 | A04c 저장 회차 `unknown-round`(CURRENT) vs CURRENT 2회차 | `SAME_DOCUMENT_OTHER_EVENT` · `PRIMARY_EVENT_REPROJECTION` | `REPLACE` | B로 교체 | 동일 | 관찰 — A01/A02와 같은 재투영 계약 질문 |

### 2.1 문서당 주된 사건 선택 계약 (코드·원문·기존 테스트 근거)

1. **저장 모델 — 문서 1건이 주된 사건 1개**: 공시 행(`dartDisclosures`, 수집 1행 = 접수번호 1문서)의 `extracted` JSON 은 `extractedDocumentId`·`extractedEventId`·`extractedTemporalRole` 을 **단수 필드**로 하나만 갖는다(`service.ts` `applyStructuredFields` REP-08/09 주석: "내부 정체성·증거 키를 새 판독 결과의 것으로 일관 초기화 — 이전 사건 잔존 금지"). 한 레코드에 두 사건의 `recipientDetails` 를 나란히 저장하는 필드·채널이 없다. → 문서가 정상적으로 두 개의 CURRENT 사건을 따로 저장하는 구조가 없다.
2. **동결 기대 REP-05 (v2.2.8-RC1 외부참조 스펙, `tests/spec/frozen-v228rc1-external-reference-spec.json`)** — "같은 문서·다른 사건(eventId 상이)의 필드 혼합 금지": 기대 `eventIsolationRequired=true`, `finalRecipientNamesIfReplace=["신규투자조합D"]`, `finalEventId="ev-2"`, 금지항목 "doc-1 ev-1 대상자와 ev-2 대상자 한 `recipientDetails` 혼합 / documentId 가 같다는 이유로 같은 사건으로 간주". RC2 관측기(`observe-rc1-specs-on-rc2.mjs` REP-05)는 `!mixed && names == newNames` 를 단언한다 = **같은 문서·다른 사건 완전 추출은 REPLACE(event isolation)가 기존 명시 계약**. 델타 후에도 39/39 PASS.
3. **주된 사건 결정 근거**:
   - `parse/scope-identity.ts`·`parse/event-identity.ts`: `eventId = event:<documentId>:<businessEvent>:<instrument>:<roundState>:<temporalRole>[:form][:section]`. 회차의 정본은 **문서 자신의 회차** — `structured-context.ts` 주석 "회차는 **문서 자신의 회차**(제목·ACODE SEQ_NO)가 정본이다(2026-12-03 R6, 루멘스바이오스: SEQ_NO 7회인데 표 첫 행 4회로 저장)". `deriveRoundState` 우선순위 `detailedRoundKey > issueRound > distinctRoundCandidates(MIXED) > UNKNOWN`.
   - `parse/event-attribution.ts` `classifyAllocationEventAttribution`: 같은 문서 안의 다른 표는 ①명시 다른 사건 문구 → `SEPARATE_EVENT` ②과거·이력 표제 → `HISTORICAL` ③증권 역할 충돌 → `OTHER_SECURITY` ④문서의 현재 회차(KNOWN)와 표제 회차 앵커 불일치 → `OTHER_ROUND`(모두 `current:false` — 현재 사건 대상자에서 제외). 관측기 실측(동결 내부 번들): 문서 현재 회차 2회 문맥에서 "제1회차 전환사채 배정 내역" → `OTHER_ROUND`(current:false), "제2회차 전환사채 배정 내역" → `PRIMARY`(current:true), "현재까지의 변동내역" → `HISTORICAL`(current:false).
   - 따라서 한 문서의 recipients 는 그 문서의 **주된 사건(문서 제목·SEQ_NO 회차, 현재 증권)** 하나의 대상자만 담는다. 저장 사건가족과 신규 판독 가족이 다르다는 것은 같은 문서 원문을 이전에 다른(틀린·미확정) 귀속으로 투영했거나 파서 귀속 규칙이 교정됐다는 뜻이며, 저널에 둘을 동시에 저장할 자리가 없다. 새 판독이 CURRENT·완전 추출이면 그 문서의 주된 사건이 B 로 확정된 것이므로 REP-05 계약대로 event isolation 교체가 성립한다.
4. **남는 한계(감사자 판단 포인트)**: 감사문의 참조 계약 `canReproject = incomingIsPrimaryEventProven && previousProjectionErrorProven && …` 중 `previousProjectionErrorProven` 에 해당하는 **명시적 사전 증거 필드**는 제품에 없다(RC2 는 incoming 사실만으로 재투영). 위 1~3의 계약 근거로 이를 대체했다. 만약 감사자가 "기존 귀속 오류의 별도 증거 없이는 교체 금지"를 고수하면, 저장 사건가족이 CURRENT·해소된 토큰인 경우(`PRIMARY_EVENT_REPROJECTION`)를 `UNRESOLVED_HOLD` 로 내리는 추가 델타가 필요하다 — 다만 그러면 동결 기대 **REP-05 가 FAIL** 로 바뀌므로(기대 충돌), §16의 "동결 기대 충돌 근거·지위 분리" 절차가 선행돼야 한다. 이번 델타에서는 그 변경을 하지 않았다.

---

## 3. FINAL-B01~B05 — `refreshStoredDisclosureFromSource` 기존 객체 필드 일관성

관측 방법: 실제 상위 함수 `refreshStoredDisclosureFromSource(1,{replace,dryRun:true})` 를 격리 하네스에서 실행. DB 행 fixture(저장 사건 A: 투자자A 100억, 조달 100억, 발행가 1,000원, 신주 1,000,000주, 전환가 1,000원, 청약 기간 2026.12.01~02 / 12.03~04, `extractedDocumentId`·`extractedEventId`=`…:CB:1:CURRENT:cb`, `amountCandidates` 1건, `recipientProjectionMarker` 1건) + `fetchReportDocument` mock(fixture structured, 내부 판정 부착) + `fetchReportDocumentFromPublicViewer` mock. 같은 조건을 `applyParsedStructuredToExtracted` 로도 호출해 `outcome.decision·reason·authorityMode` 를 함께 기록했다.

### 3.1 수정 전(RC2) 재현된 중대 결함 — 실제 실측값

| ID | 조건(변형) | RC2 실측 — 저장 예정 레코드 | 판정 |
|---|---|---|---|
| **B01** | replace=true + 다른 사건 B(CURRENT) + coverage `UNRESOLVED` → `UNRESOLVED_HOLD` | 대상자 [투자자A] 100억 보존, **조달 200억(B) · 발행가 2,000(B) · 신주 2,000,000(B) · 전환가 2,000(B) · 청약기간 B** 혼입. 사건 근거(EventId)=A | **혼입 재현** |
| 〃 | replace=true + 같은 사건 + coverage `PARTIAL`(유입 금융 스칼라 null) → `HOLD` | 대상자 A 보존, **조달·발행가·신주·전환가·기간 전부 null 소실** | **초기화 소실 재현** |
| 〃 | replace=true + 같은 사건 + `parseFailure(partial-document)` → `HOLD` | 위와 동일(전부 null 소실) | 초기화 소실 재현 |
| 〃 | replace=true + 같은 사건 PARTIAL, 유입 = 같은 사건 값(대조군) | A 보존, 값 동일 | 통과 |
| **B02** | replace=true + 다른 문서·다른 사건 → `SEPARATE_RECORD` | 대상자·구독자·amountCandidates·정체성·marker 보존. **조달·발행가·신주·전환가·기간 전부 null 소실**(교체 기반 객체 초기화, 복원 목록 밖) | **정상값 소실 재현** |
| 〃 | replace=true + 다른 문서 같은 가족·정정 근거 없음 → `SAME_EVENT_FAMILY_UNCONFIRMED` → `SEPARATE_RECORD` | 위와 동일(null 소실) | 소실 재현 |
| **B03** | replace=true + 같은 문서 다른 사건 + `temporalRole AFTER`(정정 문구) → `REVISION_HOLD` | 대상자 보존, **금융 스칼라 5종 null 소실** | **정정 전 정상정보 소실 재현** |
| 〃 | replace=true + 다른 문서 같은 가족 + 정정 근거 → `SAME_EVENT_OTHER_DOCUMENT` → `REVISION_HOLD` | 위와 동일(null 소실) | 소실 재현 |
| **B04** | replace=false + 다른 사건 B + coverage UNRESOLVED → `UNRESOLVED_HOLD` | 대상자 A 보존, **조달 200억·발행가 2,000·신주 2,000,000·기간 B 혼입**(전환가는 only-if-empty 규칙으로 1,000 유지) | **부분 혼합 재현** |
| 〃 | replace=false + 저장 eventId 없음 → `UNIDENTIFIED` → `HOLD` | 동일 혼입 | 부분 혼합 재현 |
| 〃 | replace=false + 같은 사건 PARTIAL(같은 사건 값, 대조군) | 값 동일 | 통과 |
| **B05** | replace=true + stored 완전 + ZIP 보류(UNRESOLVED) → viewer 보강 트리거 | 첫 적용에서 금융 스칼라가 비워져 **viewer 보강이 호출되고**, viewer(other-event B, COMPLETE) 2차 적용이 `PRIMARY_EVENT_REPROJECTION` REPLACE → 최종 **투자자B·200억** (기존 A 삭제) | **보류 후 근거 없는 2차 적용 재현** |
| 〃 | stored 금융값 결측 + ZIP 보류 → viewer(other-event B, UNRESOLVED) | 2차도 HOLD — 그러나 **2차 적용이 B 금융값 혼입** | 혼입 재현 |
| 〃 | stored 결측 + viewer(같은 사건 A, COMPLETE) | 2차 SAME_EVENT_REFRESH REPLACE — 같은 사건 값 | 통과(설계 경로) |
| 〃 | stored 결측 + viewer(other-event B, COMPLETE) | 2차 `PRIMARY_EVENT_REPROJECTION` REPLACE → 투자자B | A 계약 질문과 동일 경로(관찰) |

**storedIdentity 미전달 위험(B05)**: viewer 2차 호출은 `{ recordLifecycle: storedLifecycle }` 만 넘기고 `storedIdentity` 를 넘기지 않는다. 실측 결과 — 첫 적용이 보류(replace=true)면 RC2 복원 블록이 `extractedDocumentId/EventId` 를 저장값으로 되돌려 두어, 2차 호출이 `extracted` 에서 유도한 정체성이 첫 호출의 `storedIdentity` 와 **같았다**. 모든 변형에서 `storedIdentity` 미전달 2차 호출과 명시 전달 2차 호출의 `outcome`(decision·replaced·authorityMode·reason)이 **완전 동일**했다. → "기존 객체에 복원된 식별자"는 그 자체로 충분했다(미전달 자체의 판정 왜곡은 0). 다만 위 표처럼 **2차 적용의 내용**(다른 사건 재투영 REPLACE / HOLD 시 금융값 혼입)은 결함이었다.

### 3.2 `outcome.separateRecord` — 진단용 반환 유지(미소비)

delta 소스에서 `separateRecord` 참조는 `applyStructuredFields` 내부 생성 3곳뿐이다. `processReport` 는 반환값을 버리고, `refreshStoredDisclosureFromSource` 는 `.replaced`·`.decision` 만 읽으며 `.separateRecord` 참조 0건(전 소스 grep). → **별개 레코드는 진단용 반환이며 상위 소비·저장 경로가 없다**(신규 독립 사건이 저장됐다고 주장하지 않음).

---

## 4. 최소 델타 (RC2 → RC2+delta) — `service.ts` 1파일

패치: `minimal-delta/rc2-to-rc2-delta.patch` (247줄, RC2 트리에 `git apply --check` OK · 다른 파일 변경 0 · 파서/authority 모듈 무변경).

1. **D1 — 권한 판정을 문서 파생 필드 병합보다 먼저 계산하고, 보류 시 병합 동결**
   - `applyStructuredFields` 안에서 `recipientDecision`/`replaceRecipients` 계산 블록을 문서 파생 필드 병합 블록(원문 라벨·날짜·수치, 객체 병합, `decidedScalars`) **앞으로 이동**(판정은 병합 값에 의존하지 않으므로 의미 동일).
   - `holdPreservesStoredDocumentFields = recordLifecycle==="EXISTING_RECORD" && decisions!==null && !legacyDecisionShape && !replaceRecipients && authority.mode!=="SAME_EVENT_REFRESH" && (storedDocumentId!==null || storedEventId!==null)` 이면 두 병합 블록(스칼라 `merge`·객체 병합·`decidedScalars` 포함)을 **건너뛴다**.
   - 즉 기존 레코드에 교체·기록 권한이 없고(보류) 유입 판독이 같은 사건으로 입증되지 않으면 다른 사건의 금융 값이 기존 레코드로 섞이지 않는다. 같은 사건 입증(`SAME_EVENT_REFRESH`)·판정 없음(`decisions===null`)·구버전 판정 모양·정체성이 전혀 없는 고아/모의 객체(v2.2.6 조건① 저장 모의 — `storedDocumentId/EventId` 둘 다 없음)는 종전 병합 계약 유지.
2. **D2 — replace 재파싱에서 교체 권한이 없으면 문서 파생 필드 전체를 저장 레코드로 보존**
   - `refreshStoredDisclosureFromSource` 의 replace+HOLD 복원 블록을 확대: 종전에는 `recipientDetails·subscribers·amountCandidates·정체성 3키·marker` 만 되돌렸으나, 이제 `mergeStoredExtracted(stored)` 스냅샷(깊은 복사)으로 **문서 파생 필드 전체**를 되돌린다(조달금액·발행가·신주수·전환가·청약 기간·객체 병합·fieldSources 포함). 교체 초기화(`buildReplacedExtracted`)로 정상값이 null 로 소실되는 것을 막는다.
   - 부수 효과(기대): stored 값이 온전하므로 ZIP 보류 직후 `fundingAmount===null || conversionPrice===null` 트리거가 불필요하게 켜지지 않아 viewer 2차 적용도 사라진다(B05 변형 1).
3. 델타는 `PRIMARY_EVENT_REPROJECTION`/`SAME_EVENT_REFRESH`/`NEW_RECORD_FILL` 등 **기록 권한이 있는 경로의 판정 로직을 바꾸지 않는다**(FINAL-A02 교정 유지, A01/A03 판정 불변).

---

## 5. 수정 전/후 9건 대조표 (요약) 및 필드 일관성 매트릭스

| ID | 기준선(RC2) | delta 후 | 핵심 변화 |
|---|---|---|---|
| FINAL-A01 | 재현(REPLACE) | 재현(REPLACE) — **변경 없음**, 계약 안전 판단 | — |
| FINAL-A02 | 교정 가능 ✓ | 교정 가능 ✓ | — |
| FINAL-A03 | 재현(REPLACE) | 재현(REPLACE) — **변경 없음**, 계약 안전 판단 | — |
| FINAL-A04 | A04a 보존 ✓·**금융필드 B 혼입** ✗ / A04b·c 관찰 | **A04a 전부 보존 ✓**(A04b·c 동일) | 기준 충족 |
| FINAL-B01 | 혼입(4변형 중 3 실패) | **4/4 저장 A 일관** | 대상자 A·조달 100억·발행가 1,000·신주 1,000,000·전환가 1,000·기간 A·정체성 A·candidates·marker 전부 보존 |
| FINAL-B02 | 소실(2/2 실패) | **2/2 저장 A 일관** | null 소실 → A 값 보존 |
| FINAL-B03 | 소실(2/2 실패) | **2/2 저장 A 일관** | null 소실 → A 값 보존 |
| FINAL-B04 | 혼입(3 중 2 실패) | **3/3 일관** | B 혼입 → A 보존 |
| FINAL-B05 | 2차 적용·혼입(4 중 2 실패) | **4/4 기준 충족** | stored 완전 시 viewer 미호출·레코드 불변 / viewer 보류 시 B 미혼입 / storedIdentity 미전달=명시 동일 |

필드 일관성 매트릭스(delta 후, 전 변형): `recipientNames`·`subscribers`·`fundingAmount`·`issuePrice`·`newShares`·`conversionPrice`·`shareholderSubscriptionPeriod`·`publicSubscriptionPeriod`·`extractedDocumentId`·`extractedEventId`·`extractedTemporalRole`·`amountCandidates`·`recipientProjectionMarker` — 보류(B01·B02·B03·B04·B05 보류 변형) 전 변형에서 **저장 A 값과 13필드 전부 일치**(혼입 0·소실 0). 값 원문은 `results/final-ab-before-after.json` 및 `results/final-ab-observation.json` 의 `fieldMatrix`.

---

## 6. 영향 회귀 (delta 후보)

| 항목 | 결과 | 파일 |
|---|---|---|
| 전체 `node --test` (api-server `test/*.test.mjs`) | **1289 tests · 1228 pass · 59 fail · 2 skip** — 실패 59건 **RC2와 동일 집합**(신규 0·소멸 0). 59 = 운영 DB 미연결 54 + 기존 5 | `results/full-node-test-delta.log` |
| RC2 안전성 16스펙(동결) | **16/16 PASS** | `results/rc2-safety-16-delta.json` |
| RC1 동결 39스펙 | **39/39 PASS** (REP-05 포함) | `results/rc1-39-on-delta.json` |
| v228 suite | frozenV821 30P/3F(CONT-01·03·06)/1설계(CONT-07) · frozenV228 8/8 · bluemtec 5/5+R3-original · GRID 8/8 — **RC2와 동일** | `results/v228-suite-delta.json` |
| 골든63 전체경로 diff(RC2 ↔ delta) | 63/63 관측 · **changedDocs 0** · keyOrderSame true | `results/golden63-delta.{json,log}` |
| 코호트33(delta dist) | 33/33 · **RC2 `cohort33-rc2.jsonl` 과 문서별 완전 동일(diff 0)** | `results/cohort33-delta.jsonl` |
| T3 (TG-00~15 16/16 · 합성 84 단언 · 음성 7) | **기존 증거 성립 재사용** — T3 핀이 RC2 `dist-v228-rc2.mjs`(`d87a322d…`)이고 delta `dart-client` dist 가 바이트 동일(파서 무변경) | RC2 패키지 `results/t3/` |
| 변이 RC2 보충 20종 | **20/20 KILLED · restoreAllOk true · restoredFingerprintMatch true · auxFinalMatch true** | `results/mutations-rc2-extra-20-delta.{json,log}` |
| 변이 검수기 실행기 29종 | **29/29 KILLED · restoreOk 29/29** | `results/mutations-verifier-runner-29-delta.{json,log}` |
| 원복 확인 | 변이 실행 후 delta `service.ts` sha `7ea2f920…` 유지, 재빌드 delta `service` dist = `c09fe849…` | `minimal-delta/delta-fingerprints.json` |

참고: 골든63·코호트33·T3 는 `dart-client` 번들(파서)을 대상으로 하고, 델타는 `service.ts` 만 바꿨으므로 신규 파서 회귀는 구조적으로 0 이며 실측도 0 이다. 전체 `node --test` 와 변이 49종은 `service.ts` 경로를 직접 실행하는 회귀다.

---

## 7. 미검증 경계

- 운영 DB·HTTP 응답·브라우저 화면·공개 API 운영 적용·실제 DART/뷰어 요청·실발송·Gemini/Codex·GitHub/CI·병합/배포 — 전부 미수행·미검증. 관측은 격리 하네스(인프로세스 mock + `dryRun:true` + fetch 차단)에서만 했다.
- T3 는 스크립트의 사전동결 경로가 이전 임시 폴더(`/workspace/.tmp/d03_v228_rc2_impl/...`)를 가리켜 재실행하지 않았고, dist 바이트 동일로 기존 증거를 재사용했다(재실행이 필요하면 RC2 패키지 `results/t3/` 절차 참조).
- 하네스의 `fetchReportDocument`·`fetchReportDocumentFromPublicViewer` 는 fixture 주입이며, 실제 ZIP 파서·뷰어 응답의 다양한 실패 모드는 다루지 않았다(고정 fixture·격리 mock 범위 — 승인문이 요구한 방식).
- FINAL-A01/A03 의 "기존 명시 계약으로 안전" 판단과 FINAL-A04c(unknown-round → 재투영)의 처리는 감사자 최종 판단 대상이다(§2.1-4).

---

## 8. 재현 명령 (요약)

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
export NODE_ENV=production
# 1) 기준선(RC2 동결 패키지) 9건 관측
node scripts/observe-final-ab.mjs results/final-ab-observation-baseline.json --label=rc2-baseline \
  --harness=minimal-delta/harness-rc2-rc2-baseline-mock.mjs
# 2) 델타 후보 9건 관측
node scripts/observe-final-ab.mjs results/final-ab-observation.json --label=rc2-delta \
  --harness=minimal-delta/harness-rc2-delta-mock.mjs
```
(관측기는 `/workspace/downloads/d03-v228-rc2-impl-20261227/dist-v228-rc2-internal.mjs`(순수 판정)와 하네스 번들을 사용한다. 하네스 번들은 RC2 소스 트리에서 `scripts/build-harness.mjs <out> <treeDir>` 로 재빌드된다 — `scripts/harness/entry.ts` 가 트리 함수를 그대로 쓰고 `@workspace/db`·`dart-client` 조회만 mock 치환한다. 델타 적용은 `git apply minimal-delta/rc2-to-rc2-delta.patch` → `cd artifacts/api-server && npx tsc -p tsconfig.json --noEmit && node ./build.mjs`.)
