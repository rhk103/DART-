# D-03 v2.2.8-RC2 집중 안전성 교정 — 구현·검증 보고 (EXT-RC1-01~08, 외부 기술감사 v8.24 §16 조건부 승인문)

- 기준선: 고정 `rhk103/DART-` 커밋 `419a057ef24e50f21ec6bd0930c65dde452edd0d` · RC1 dist `7fcd855efae047c8a52b3d78c4bcca9ae592b57a3ce5964bb33c818c786b4582` · RC1 internal `9d4875000ff5b43bad897ac029bb5027796f1fab886e1422607f56103a37b0d8`
- 상태: **격리 후보(RC2)만 구현·관측.** 제품 GitHub·CI·운영 DB·공개 API 운영 적용·실제 발송·Gemini·Codex·병합·배포 없음.
- RC1·v228 동결 패키지·증거 원본 무수정(`sha256sum -c SHA256SUMS.txt` RC1 impl / RC1 verifier / v228 impl 전 항목 OK). `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경(작업 트리 파일 무변경, 기존 미추적 `BLOCKED.md`·`reports/` 는 착수 전부터 존재).
- 임시 작업 폴더 `/workspace/.tmp/d03_v228_rc2_impl/` 는 종료 시 완전 삭제함.

## 1. 산출물과 지문 (SHA-256)

| 파일 | sha256 | 바이트 / 줄 |
|---|---|---|
| `dist-v228-rc2.mjs` (dart-client 번들, `node ./build.mjs` 산출 `dist/dart-bot/dart-client.mjs`) | `d87a322daeeca4069e451b1db2379527a12b53388514ab81b362766702b08ec7` | 787,788 B |
| `dist-v228-rc2-service.mjs` (`dist/dart-bot/service.mjs`, RC2 변경이 반영된 서버 서비스 번들) | `127480f351182eacbc3dfcd7157c9359deb12a6e4b6021d3fcb1002fb048009e` | 3,008,294 B |
| `dist-v228-rc2-internal.mjs` (내부 관측 프로브 번들) | `7175e7dcd290c7c60a270681d1f0897fa015d358e60e54edd5caf1c03ec93fba` | 676,030 B |
| `rc1-to-v228-rc2.patch` (RC1→RC2 소스 패치) | `8f33b3dbc95027c2db90b66cf703048f3e8be80da69df1437a3f2006b0a971d9` | 65,898 B / 1,018줄 |
| `bundles/service-v228rc2.mjs` | `4c0c2d1f5b7620ce1f0a1adc5d2892eb019ad3bd39ae20f140f5dd7f26027bc7` | 1,754,131 B |
| `bundles/downstream-v228rc2.mjs` | `26605318f7ed4bf83bd8549ef8da7f8165fd07ff68e37f74e800f1b8b9f3a844` | 746,883 B |
| `bundles/public-projection-v228rc2.mjs` (routes/public.ts 스텁 격리 번들) | `ec7ac80fb6ef8881fd3c14a8a1d67cdad0345d5aa992f27e01f1fb08822317ae` | 38,572 B |
| `bundles/inspector-model-v228rc2.mjs` | `02c2504ca8ed125531bb5bd0c5875ecbc902487f034311656179954f57a2ebce` | 109,062 B |
| `tests/spec/frozen-v228rc2-safety-spec.json` (구현 전 선동결) | `d130fa6f412fa29db92bd7b2b19687a94673df1b8ce12d79ba4572b71f2c95f2` | 64,516 B |

- 패키지: 파일 **66개**(보고서 포함) + 비순환 `SHA256SUMS.txt`(자기 자신 제외 66항목). `sha256sum -c SHA256SUMS.txt` → **66/66 OK**.
- 재현성: `tests/rebuild-all.sh`(tsc api-server·dart-admin 0 → `node ./build.mjs` → dist·internal·bundles 5종)을 연속 2회 실행해 전 산출물 해시 동일 확인. 빌드는 `buildTime` 을 `dart-client` 번들 밖(스탬프 모듈)에 주입하므로 `dist-v228-rc2.mjs` 는 빌드 시각과 무관하게 동일하다.
- `rc1-to-v228-rc2.patch` 는 RC1 재구성 트리(v226 + `v226-to-v227` + `v227-to-v228` + `v228-to-v228-rc1`)에 `git apply --check` OK → 적용 후 5파일 `cmp -s` 바이트 동일.

## 2. 구현 요지 (EXT-RC1-01~08)

변경 파일 5개(전부 수정, 신규·삭제 0): `artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts`(+188/−25) · `…/parse/recipient-row-identity.ts`(+26/−1) · `…/dart-bot/service.ts`(+331/−122) · `…/routes/public.ts`(+18/−8) · `artifacts/dart-admin/src/lib/inspector-model.ts`(+10/−7). (DB 스키마·invariants·`issuanceResult.status`·m-8/9·P-1/P-4 무변경.)

1. **EXT-RC1-01 사건 동일성 호출부 우회 제거** — `classifySourceRelation()` → `SourceRelationVerdict{relation, reason, sameEventProven, correctionProven}`. `deriveProjectionAuthorityMode()`(권한 모드: `NEW_RECORD_FILL` · `ANONYMOUS_RECORD_FILL` · `SAME_EVENT_REFRESH` · `PRIMARY_EVENT_REPROJECTION` · `REVISION_HOLD` · `SEPARATE_RECORD` · `UNRESOLVED_HOLD`)가 유일한 입증 소비 지점이고, `sameEventProven` 은 `relationVerdict.sameEventProven === true` 로만 들어간다(그 값이 true 인 정상 관계는 `SAME_DOCUMENT_SAME_EVENT` 뿐). 같은 문서·다른 사건(`SAME_DOCUMENT_OTHER_EVENT`)은 `sameEventProven=false` 유지 — 명시 정정 근거(correction/correctionReason/originalDisclosureDate/AFTER)면 `REVISION_HOLD`, 아니면 `incomingTemporalRole=CURRENT` + 커버리지 `COMPLETE_NONEMPTY` + 읽기 완료일 때만 `PRIMARY_EVENT_REPROJECTION`(기존 REP-05 유지, 빈 결과 `CONFIRMED_EMPTY` 로 타 사건 정상정보 삭제 차단).
2. **EXT-RC1-02 미확정 ID·사건 가족 정정 오판 차단** — 문서 또는 `eventId` 가 양쪽·한쪽이라도 미확정이면 `UNIDENTIFIED`(`sameEventProven:false`) → `UNRESOLVED_HOLD`. 같은 사건 가족(`eventFamily`)만 같고 문서가 다르면 명시 정정 근거가 있을 때만 `SAME_EVENT_OTHER_DOCUMENT→REVISION_HOLD(correctionProven:true)`, 없으면 `SAME_EVENT_FAMILY_UNCONFIRMED→SEPARATE_RECORD`(별개 발행을 무기한 보류로 소실하지 않는다). `replace` 재파싱에서 권한이 없으면(HOLD·REVISION_HOLD·BLOCKED_RELATION·SEPARATE_RECORD) 교체 객체가 비운 기존 recipientDetails·subscribers·amountCandidates·정체성·marker 를 저장 레코드 것으로 복원한다.
3. **EXT-RC1-03 CREATE_FILL 완전성 우회 제거** — `existingRecipientCount===0` 동일시 제거. 상위 호출 문맥 `StructuredProjectionContext{recordLifecycle, storedIdentity}` 로 `NEW_RECORD`/`EXISTING_RECORD` 구분(`processReport`=NEW_RECORD, `refreshStoredDisclosureFromSource`=stored 유무·storedIdentity). NEW_RECORD 는 `COMPLETE_NONEMPTY|CONFIRMED_EMPTY` 만 채우고 `PARTIAL|UNRESOLVED|FAILED` 는 초안 행 비움 + `new-object-incomplete-hold` marker. `sourceReadComplete`·`recipientCoverage` 는 신규·교체 양쪽에서 소비. 문맥 없는 외부 모의 진입점(`applyParsedStructuredToExtracted`)만 "저장 흔적이 전혀 없는 빈 레코드(대상자·구독자·정체성·근거·표식·접수번호 모두 없음)"일 때 NEW_RECORD 로 기본값을 정하고, 구버전(v2.2.6/7) 판정 모양(커버리지·정체성 메타 없음)만 RC1 호환 `decideLegacyRecipientProjection` 계약을 유지한다.
4. **EXT-RC1-04 별개 레코드 공통 금액 투영기 통합** — `projectRecipientAmountStatus()` 신설 후 일반 저장 경로와 `buildSeparateRecordFromSource()` 가 **같은 함수**를 통과(코드 복제 없음). 결과: 5억원 충돌 `null/CONFLICT`·개인 보류 `null`·그룹 총액·사건 총액·부분 추출·근거 미연결 모두 `investmentAmount:null` + `amountCandidates`(후보금액·ownership·reasonCodes) 보존. 불완전 입력은 `separate-record-incomplete-hold`(행 []·marker mode includes `incomplete`).
5. **EXT-RC1-05 물리 행 신원 키 fallback 차단** — `linkRowDecision`: 행 키가 있으면 물리 키 일치만(`physical-key` / 불일치 `physical-key-mismatch` / 복수 일치 `ambiguous-physical-key`), 키 없는 구버전 경로 `linkLegacyOnly`(동명이인 `ambiguous-name`, 판정에 키 있는데 행 무키 `decision-keyed-row-unkeyed`, index 불일치 `index-mismatch`, 유일+같은 index 만 `index-name`). 참고로 행 키 레지스트리에 `Symbol.for('pickle.dart-bot.recipientRowKey.v228rc2')` 비열거 속성 전달 채널을 추가했다(별도 번들 `dart-client.mjs ↔ service.mjs` 경계에서 키가 사라져 옛 index+name 폴백으로 떨어지던 구멍을 막는다; JSON·Object.keys·spread·열거 심볼 비교에 비노출).
6. **EXT-RC1-06~07 공개 `amountStatus` 경계 완결** — (웹) `inspector-model.ts recipientGroupsOf`: `HELD/CONFLICT`(구 `GROUP_TOTAL/EVENT_TOTAL` 포함)이면 `investmentAmount` 키 존재 여부와 무관하게 `shares×issuePrice` 산출 금지(기존 `hasAmountKey &&` 종속 제거), 실제 0원·명시 null·키 부재 구분 유지. (공개) `routes/public.ts`: 행 `amountStatus` 키가 있으면 어떤 값이든 공개 상태는 `CONFLICT` 또는 `HELD`, 공개 `investmentAmount` 는 `null` 강제(원본 불변 사본). 행 내부키 denylist `INTERNAL_RECIPIENT_ROW_KEYS`(후보금액·ownership·sourceCellId·allocationRowKey·disposition·reasonCodes·extracted*·recipientProjectionMarker·gateIssues·fieldSources·각종 Evidence 등) + 최상위 denylist — 최상위·행 모두 내부 후보금액·근거 키 비노출, 내부에는 보존. 계약 정리는 `01-V228-RC2-CONTRACT-ERRATA.md`.
7. **CONT-03 기대 충돌 정리** — 기존 동결 CONT-03 원본·실패는 무수정 보존(아래 §5). `CONT-03A~D` 대조 5/5 계약 일치. **EXT-RC1-08** 정정 부록은 `02-EXT-RC1-08-FILECOUNT-ERRATA.md`(실제 `git diff --name-status`: RC1 17파일=14 M+3 A, RC2 5파일=5 M; RC1 보고 "16수정+3신규=17" 산술 오류 정정), 59실패 ID별 분류표는 `results/59-failures-classification-rc2.md`.

## 3. 수정 전(RC1) 재현 → 수정 후(RC2) 차단 결과표 — 선동결 반례 16건

스펙 `tests/spec/frozen-v228rc2-safety-spec.json`(sha256 `d130fa6f…`, 코드 수정 전 동결). 관측기 `tests/observe-rc2-safety-spec.mjs` — RC1 관측 `results/rc2-safety-spec-on-rc1.json` **0/16 PASS(16 FAIL)** → RC2 `results/rc2-safety-spec-on-rc2.json` **16/16 PASS**.

| ID | EXT | 반례 | RC1(수정 전) 실측 | RC2(수정 후) 실측 |
|---|---|---|---|---|
| RC1-A01 | 01·02 | 같은 문서·사건 ID 양쪽 없음 | `SAME_DOCUMENT_SAME_EVENT`·sameEventProven=true → REPLACE, 정상 3행→`[신규투자조합D]` 교체 | `UNIDENTIFIED`·false·HOLD, 정상 3행 보존 |
| RC1-A02 | 01·02 | 같은 문서·한쪽 사건 ID 없음(양방향 2변형) | 2변형 모두 SAME + true → REPLACE(3행 소실) | 2변형 모두 `UNIDENTIFIED`·false·HOLD, 3행 보존 |
| RC1-A03 | 02 | 같은 사건 가족의 독립 신규 발행(정정 근거 없음) + 명시 정정 대조군 | 독립발행을 `SAME_EVENT_OTHER_DOCUMENT`·correctionConfirmed=true → REVISION_HOLD(별개 레코드 없음) | 독립발행 `SAME_EVENT_FAMILY_UNCONFIRMED`→`SEPARATE_RECORD`(신규 D 레코드·기존 보존), 대조군(명시 정정)은 `SAME_EVENT_OTHER_DOCUMENT`→`REVISION_HOLD` |
| RC1-A04 | 01 | 다른 사건 + CONFIRMED_EMPTY + sameEventProven 전달 | 같은 문서·다른 사건인데 REPLACE_EMPTY → 정상 3행 삭제 | `SAME_DOCUMENT_OTHER_EVENT`·incoming/outcome sameEventProven=false·HOLD, 3행 보존 |
| RC1-B01 | 03 | 기존 recipient 0·정상 subscribers 2 + PARTIAL 입력 | CREATE_FILL → 부분투자자D로 subscribers 덮음 | HOLD, recipients [ ]·subscribers 2 보존 |
| RC1-B02 | 03 | 신규 객체·PARTIAL | CREATE_FILL 로 부분 1행 저장 | HOLD·marker `new-object-incomplete-hold`·행 0 |
| RC1-B03 | 03 | 신규 객체·파싱 실패(FAILED) | CREATE_FILL 로 실패투자조합·500M 저장 | HOLD, 행 0, 500M 확정 금액 부재 |
| RC1-B04 | 04 | 별개 레코드 생성 7변형(5억 충돌·개인 보류·그룹 총액·사건 총액·부분 추출·근거 미연결·정상 개인 보존) | 7변형 25개 체크 실패 — 금액 그대로 저장·보류 상태 없음 | 7변형 전부 통과: 충돌 `null/CONFLICT`·개인 보류 `null/HELD`·그룹/사건 총액 `null/HELD`·부분 추출 `separate-record-incomplete-hold`(행 0)·근거 미연결 `null/HELD`+`row-decision-link-unresolved`·정상 개인 금액 보존 |
| RC1-C01 | 05 | 물리 키 불일치·동일 이름·동일 위치 | `index-name` 연결로 타인 CONFLICT 승계(행0 CONFLICT) | decided null·`physical-key-mismatch`, rowStatuses `[HELD, CONFLICT]`, `row-decision-link-unresolved` |
| RC1-C02 | 05 | 동일 물리 키 결정 2개 | 첫 행 자동 채택(`row-key`) | decided null·`ambiguous-physical-key`, HELD |
| RC1-C03 | 05 | 키 없는 동명이인·순서 반전·중간 행 제거·판정키/행무키 | 동명이인 연결·판정키/행무키 승계(index-name) | 동명이인 `ambiguous-name`·반전/중간제거 `index-mismatch`·`decision-keyed-row-unkeyed` 전부 null(유일+같은 index 대조군만 `index-name`) |
| RC1-D01 | 06 | HELD + 금액 키 없음 + 주식수 | 공개 행 금액 키 부재·웹 10억 자동 산출 | 공개 `null/HELD`(키 있음), 웹 amount null·total null |
| RC1-D02 | 06 | CONFLICT + 금액 키 없음 | 웹 10억 자동 산출 | 공개 `null/CONFLICT`, 웹 amount null·total null |
| RC1-D03 | 06·07 | CONFLICT + 실제 숫자 500M | 공개 행 500M 그대로 | 공개 `null/CONFLICT`·웹 null·입력 원본 불변(500M 보존) |
| RC1-D04 | 07 | 구 `GROUP_TOTAL`·`EVENT_TOTAL`·미등록 상태 + 실제 숫자 | 공개 금액 37억 등 그대로 | 공개 `null/HELD`(3변형), 웹 null, 원본 불변 |
| RC1-D05 | 07 | 행 내부 후보금액·근거 키 공개 노출 | 행에 `candidateAmount`·`ownership`·`sourceCellId`… 및 500000000 문자열 노출 | 최상위·행 내부키 0·금액·근거 문자열 공개 JSON 에 없음, 공개 `null/CONFLICT`, 내부 후보 500M 보존 |

관측기 배선 메모(스펙 원문 불변): A03 대조군의 명시 정정 근거(`incoming.decision.correction`/`temporalRole`)를 `classifySourceRelation` 입력에도 전달하도록 관측기에서 연결했다.

## 4. 회귀·기준선 재검증

| 항목 | RC2 결과 | 비고 / 파일 |
|---|---|---|
| 기존 RC1 동결 39스펙 | **39/39 PASS** | `results/rc1-39-specs-on-rc2.json` — 관측기 사본 `tests/observe-rc1-specs-on-rc2.mjs` 는 `correction/temporalRole` 배선만 추가(스펙·기대 원문 무수정, 원본 관측기 `tests/observe-rc1-specs.mjs` 동봉) |
| v228 suite frozen-v821 34 | **30 P / 3 F / 1 설계(CONT-07)** | 실패 `CONT-01`·`CONT-03`·`CONT-06` — v228·RC1 과 동일한 기대 충돌(원본 기대 무수정) — `results/v228suite-on-rc2.json` |
| v228 suite frozen-v228 8 | **8/8 PASS** | PRF-05A·05B·10B·CONT-01R/R2/N/D·CONT-08B |
| bluemtec | **5/5 PASS + R3-original 보존** | `otherIds:["R3-original"]` |
| GRID 8 | **8/8 PASS** | — |
| 전체 `node --test` (api-server `test/*.test.mjs`) | **1289 tests · 1228 pass · 59 fail · 2 skip** | 실패 ID·원인 v228·RC1 과 완전 동일(신규 0·소멸 0) — `results/full-node-test-rc2.log` · 분류표 §6 |
| product115 (v221/222/223 `.ts`) | **111 P / 4 F** | `#70`·`#102`·`#114`·`#115` — RC1 과 동일 실패 ID — `results/product115-rc2.log` |
| adv35 (적대35) | **35/35 PASS** | `results/adv35-rc2.json` |
| 강화38 (v225) | **38/38 PASS** | `results/enhanced38-rc2.json` |
| e224 (40) | **39 P / 1 F(E224-P02)** | RC1 과 동일 — `results/e224-rc2.json` |
| v223eval (176) | **167 P / 3 F(V223-34·46·47) / 5 obs** | RC1 과 동일 — `results/v223eval-rc2.json` |
| adv-v223 (40) | **39 P / 1 F(IND223-25)** | RC1 과 동일 — `results/adv-v223-rc2.json` |
| 골든63 전체경로 diff(v228↔RC2) | **63/63 관측 · 변경 0문서** · keyOrderSame true | 정상정보 소실 0 — `results/golden63-v228-vs-rc2.json` |
| 코호트33(v228·RC1 대조) | **33/33 문서 동일 · 0필드 변화** | `results/cohort33-rc2.jsonl` · `cohort33-diff-v228-vs-rc2.json` · `cohort33-diff-rc1-vs-rc2.json` |
| 코호트31 감시 필드 전이 | **31/31 unchanged**(v228=RC1=RC2) | `results/cohort31-transition-v228-rc1-rc2.json` |
| T3 TG-00~15 | **16/16 PASS** | `results/t3/tg-00-15-rc2.json` (교정 키트 v227 무수정, 선동결 precommit sha 불변) |
| T3 합성 84 단언 + 음성 대조 7 | **assertionCount 84 · allAssertionsPassed {v225:true, v226(RC2):true} · 게이트 executionGate 0 / accuracyVerdict PASS / completeTargetCoverage true · 음성 7종 전부 true** | `results/t3/recheck-existing-84-7-rc2/` — RC1 실행 결과와 precommit·시각 제외 완전 동일. `pins.v226` 자리만 RC2 dist(sha/bytes)로 교체(`results/t3/v819-t3-ext08-precommit-rc2.json`, 스크립트 사본 `rc2-t3-ext08-crosscheck.mjs`) |

### 4.1 변이 시험 (총 49회 실행 — 전부 KILLED · 원복 지문 일치)

- **기존 검수기 실행기 29종**(M1~M18·M9C·M228-01~08·M228-12·M228-12S) — RC1 과 같은 ID 목록(`--ids`)으로 RC2 트리 재실행: **29/29 KILLED · restore 29/29** — `results/mutations-verifier-runner-29-rc2.json`.
- **RC2 보충 실행기 `tests/run-rc2-extra-mutations.mjs` 20종** = RC1 extra 15종 중 **앵커 재배치 14종**(M228-09R·10R·11R, MRC-01~05·07~12 — 같은 의도·같은 업무 단언을 RC2 소스 지점에 재고정) + **신규 의미 변이 6종 MRC2-01~06**: **20/20 KILLED · restore 20/20 · 재빌드 dist 지문 = 기준선 일치 · aux(public·inspector) 변이 전/후/복구 지문 일치** — `results/mutations-rc2-extra-20.json`.
  - RC1 `MRC-06`(물리 신원 키 연결을 위치 판정 승계로 되돌림)은 RC2 에서 **MRC2-04 와 같은 앵커·같은 의도·같은 단언**이므로 중복 실행하지 않고 MRC2-04 로 통합(동등성 근거: 앵커 `if (matched.length === 0) return { decided: null, basis: "physical-key-mismatch" };`, 단언 `linkRowDecision(0,"동일투자조합","K2",…) === {decided:null, basis:"physical-key-mismatch"}`).
  - 기존 44(29+15) 중 43종 그대로 재실행 + 1종(MRC-06) MRC2-04 로 대체·통합, 신규 6종 추가 → 실행 49회(중복 제외 고유 49).
- **신규 MRC2-01~06 (전부 KILLED)**

| ID | 의미 변이(주입) | 대상 | 검출 단언(변이 시 FAIL) |
|---|---|---|---|
| MRC2-01 | 호출부 `sameEventProven: relationVerdict.sameEventProven === true` → `true` (미확정 관계를 강제 입증) | `service.ts` authority 호출 | 같은 문서·eventId null → REPLACE 되면 FAIL (RC1-A01/A02/A04 계열) |
| MRC2-02 | `if (replaceRecipients \|\| (decisions!==null && existingRecipientCount===0))` — 기존 recipient 0을 신규 객체로 동일시(CREATE_FILL 우회) | `service.ts` 교체 분기 | 기존 recipient 0·subscribers 2 + PARTIAL → subscribers 보존·행 0 이어야 통과 |
| MRC2-03 | 별개 레코드에서 `projectRecipientAmountStatus(...)` 호출 제거 | `service.ts` `buildSeparateRecordFromSource` | 5억원 충돌 별개 레코드 행 `null/CONFLICT` + 후보 500M 이어야 통과 |
| MRC2-04 | 물리 키 불일치(`matched.length===0`) 후 index+name fallback 연결 | `recipient-projection-authority.ts` `linkRowDecision` | `linkRowDecision(0,"동일투자조합","K2",decisions)` → `{decided:null, basis:"physical-key-mismatch"}` |
| MRC2-05 | `amountExplicitlyHeld = hasAmountKey && (disputedStatus \|\| explicitNull)` — HELD 상태를 금액 키 존재에 종속 | `inspector-model.ts` | `{amountStatus:"HELD", shares:1,000,000}` + issuePrice 1000 → 웹 amount·total null |
| MRC2-06 | 공개 변환의 `output.investmentAmount = null;` 강제 제거 | `routes/public.ts` | `{investmentAmount:500000000, amountStatus:"CONFLICT"}` 공개 행 → `null` 이어야 통과 |

## 5. CONT-03 기대 충돌 대조 (`results/cont03-abcd-observation.json`, 5/5 계약 일치)

| 케이스 | 입력·연결 | 관측(secondTableDecision · count · names · amounts · rowStatus) | 원본 기대 |
|---|---|---|---|
| CONT-03-original (동결 원본, 무수정) | `frozen-v821-spec.json` CONT-03 그대로 — 둘째 표 `(단위: 백만원)` 행 단독 | `UNRESOLVED` · 1행 · `[가상투자조합]` · `[1000000000]` · CONFIRMED | 원본 기대 CONTINUE·2행·`[1e9, 2e7]` → **기대 충돌(원본 기대·실패 보존, 변경 금지)** |
| CONT-03A (명시 연속 근거 없음 → 자동 연속 금지) | = 선동결 `CONT-X01` 과 동등 | `UNRESOLVED` · 1행 | 통과 |
| CONT-03B (명시 연속 + 자체 단위 → 연속·새 단위 반영) | = 선동결 `CONT-X02` 와 동등 | `CONTINUE` · 2행 · `[1e9, 2e7]` | 통과 |
| CONT-03C (다른 사건 표제 + 단위 선언 → 분리) | 신규 반례(`[제15회차 사채 발행 배정 내역]` + `(단위: 백만원)`) | `SEPARATE` · 1행 · `[가상투자조합]` | 통과 |
| CONT-03D (정상 연속 + 상충 단위 → 보류) | = 선동결 `CONT-06B` 와 동등 | `CONTINUE` · 2행 · `[1e9, null]` · 둘째 행 `HELD` | 통과 |

동결 원본 지문: `frozen-v821-spec.json` `39951e67a4c6534d7a0e9c994306fd61b33bce65e44ba1f9e5f71c102f68fc4c` · `frozen-v228rc1-separation-spec.json` `f91ff76aee41bec271b36817c276c721cae4bb4d2f169c139f397482f3e33ff7` · `frozen-v228-spec.json` `970bf7dcba5fa2492641101afd53a20b72d5c71bcef474a2d176a5791d8ecb17` (변경 없음).

## 6. 전체 `node --test` 실패 59건 ID별 분류 (`results/59-failures-classification-rc2.md` · `.json`)

- 집계: **기존 5 · 신규 0 · 기대충돌 0 · 실제 미해결 0 · 정책미결 0 · 범위외 54** (1건=1행, 59행). RC1 대비 실패 원인 변화 **0건**; 59건 전부 v228 에서도 동일 실패.
- 범위외 54 = 운영 DB 미연결: `DATABASE_URL must be set`(dist/app.mjs db 모듈 로드 실패) 47 · `ECONNREFUSED 127.0.0.1:5432` 6 · `127.0.0.1:5499` 1.
- 기존 5 = v228 기준선부터 있던 실패(값 동일): `parse-golden-corpus` 스냅샷 88건 불일치 1 · `d03-v21` V21-12 1 · `d03-v227` A/D 2 · `repro-corpus` R3 블루엠텍 1.
- 생성기 `tests/classify-59-failures.py` 가 RC1·v228·RC2 실패 로그 3종을 파싱해 자동 산출.

## 7. `outcome.separateRecord` 상위 소비 여부 확인

- 생산: `applyStructuredFields()` 반환(`RecipientProjectionOutcome.separateRecord`) — SEPARATE_RECORD 권한 모드에서만 `buildSeparateRecordFromSource()` 결과가 실린다.
- 소비처 조사(프로덕션 호출부 2곳 + 외부 진입점 1곳):
  1. `processReport`(service.ts:5959) — `applyStructuredFields(...)` 반환값을 **버림**(무시).
  2. `refreshStoredDisclosureFromSource`(service.ts:7349) — `const storedApplyOutcome = …` 로 받지만 `.replaced` 와 `.decision`(HOLD/REVISION_HOLD/BLOCKED_RELATION/SEPARATE_RECORD 시 정상정보 복원 분기)만 읽고 **`.separateRecord` 는 읽지 않음**. `storedApplyOutcome.separateRecord` 참조 0건(전 소스 grep).
  3. `applyParsedStructuredToExtracted`(export, service.ts:5495) — 시험·모의용 진입점, 반환값 그대로 노출.
- 결론: **`outcome.separateRecord` 는 현재 진단용으로만 존재하며, 별개 레코드를 저장·전파하는 상위 소비는 없다**(SEPARATE_RECORD 여도 상태 변화 없음 — 기존 레코드 보존, 별개 레코드는 반환값으로만 관찰 가능). 별개 레코드 영속화는 이번 범위(구현·교정 EXT-RC1-01~08) 밖이며, 상위 소비 구현은 하지 않았다.

## 8. 변경 결정 기록 (근거)

- **같은 문서·다른 사건의 전체 교체**: `sameEventProven` 은 false 로 유지하되 `PRIMARY_EVENT_REPROJECTION` 모드로 분리(REP-05 유지, A04 의 CONFIRMED_EMPTY 삭제 차단).
- **다른 문서·같은 사건 가족**: 명시 정정 근거가 있을 때만 정정 체인(`REVISION_HOLD`), 없으면 `SEPARATE_RECORD`(독립 발행 정보가 무기한 보류로 소실되지 않게). 가족이 다른 정정 체인도 `SEPARATE_RECORD`.
- **구버전 판정 호환**(`legacyDecisionShape` = decisions 존재 + coverage 없음 + 문서/사건 정체성 없음, v2.2.6/7 판정 모양): RC1 호환 계약 유지(EXISTING→`decideLegacyRecipientProjection`, NEW→읽기 완료·비어 있지 않을 때만 CREATE_FILL). v228 repository 시험 PRF-05/05A/06 의 v227 동결 출력 머지, M228-11R 변이가 이 경로를 검증.
- **정체성 없는 고아 레코드**(`ANONYMOUS_RECORD_FILL`): 저장 레코드에 문서·사건 정체성이 **전혀 없고**(extractedDocumentId·receiptNo·extractedEventId 모두 없음) 원문이 CURRENT + 읽기 완료 + 파싱 실패 없음 + 미확정 관련 표 0 + `COMPLETE_NONEMPTY` + 비어 있지 않을 때만 첫 정체성으로 기록. 같은 문서인데 eventId 만 미확정(A01·A02)은 이 경로에 오지 않는다(UNRESOLVED_HOLD). 운영 레코드는 접수번호를 항상 가지므로 이 경로는 레거시·모의 객체용이다(v228 repository 시험 V228-G 가 이 경로).
- **교차 번들 행 키 채널**: `recipient-row-identity` 에 `Symbol.for` 비열거 속성 추가 — 별도 번들 경계에서 키 소실로 옛 index+name 폴백에 떨어지던 구멍을 제거(외부 JSON 계약 불변).

## 9. 미검증 (수행하지 않음)

- 실제 HTTP 응답·브라우저 화면·운영 DB 쓰기·공개 API 운영 적용·실제 이메일/텔레그램 발송·Gemini 호출·GitHub/CI·병합/배포 — 모두 **미검증·미수행**. 모든 관측은 격리 번들 인프로세스·격리 소스 트리에서만 했다.
- v223eval 의 3F·product115 의 4F·노드 테스트 59F(기존 5·범위외 54)는 RC2 변경 이전부터 있던 실패로 이번 범위에서 해결하지 않았다(원본 시험·기대 무수정).

## 10. 재현 방법 요약

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
PKG=/workspace/downloads/d03-v228-rc2-impl-20261227
# 1) 선동결 반례 16 (RC2 번들)
RC2_BUNDLE_DIR=$PKG RC2_SPEC=$PKG/tests/spec/frozen-v228rc2-safety-spec.json \
  node $PKG/tests/observe-rc2-safety-spec.mjs /tmp/out.json --label=rc2
# 2) 기존 RC1 39스펙
NODE_ENV=production RC1_PROBE=$PKG/dist-v228-rc2-internal.mjs RC1_SERVICE=$PKG/bundles/service-v228rc2.mjs \
  RC1_PUBLIC=$PKG/bundles/public-projection-v228rc2.mjs RC1_INSPECTOR=$PKG/bundles/inspector-model-v228rc2.mjs \
  node $PKG/tests/observe-rc1-specs-on-rc2.mjs /tmp/spec39.json
# 3) v228 suite (D03_PROBE_BUNDLE/D03_PURE_BUNDLE/D03_SERVICE_BUNDLE/D03_PUBLIC_BUNDLE/D03_INSPECTOR_BUNDLE 를 위 번들로)
node /workspace/downloads/d03-v228-impl-20261227/tests/run-v228-suite.mjs --out /tmp/suite.json --label rc2
# 4) CONT-03 대조 · amountstatus 계약
RC2_BUNDLE_DIR=$PKG node $PKG/tests/cont03-abcd.mjs /tmp/cont03.json
RC2_BUNDLE_DIR=$PKG node $PKG/tests/amountstatus-contract-rc2.mjs /tmp/amountstatus.json
```

(소스 트리 재현: `rc1-to-v228-rc2.patch` 를 RC1 재구성 트리에 `git apply` → `tests/rebuild-all.sh` 의 단계로 tsc·build·번들 생성. 변이 실행기는 트리를 복사해 쓰는 것을 권장 — 각 변이마다 소스 1곳을 바꿨다가 원문으로 복원한다.)
