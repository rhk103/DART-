# D-03 P0-D — 잔여 업무 계약 및 하류 소비 경로 통합 원장 보고

- 작성: 2026-12-28 (Asia/Seoul) · 단일 조사 담당 · **읽기 전용 분석·설계**
- 승인 근거: **`DART 외부 독립 기술감사 v8.28` §14 반영** (2026-12-28 08:31 KST, hk 승인 완료)
  - 원문: `attachments/2026-12-28/Pasted text-0494977d34d64dda8d6473df84c47409.txt`
- 기준선(무변경):
  - 제품 저장소 `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`
  - 감사 저장소 `rhk103/DART-` 커밋 `34ef2327b62e02a0cae4f10b11229155a3b33b1b` / `d03-v827-auth-s-final-20261228/`
  - 최종 `dart-client` dist `8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f` (789,446 B)
  - 최종 `service` dist `9549d1edcc058d858efda47c5c7d2f410b6441c02cd7263073496b27d08b0af0` (3,012,430 B)
  - 최종 `AUTH-S` patch `38bbaabfd49197f36152e2b9e8631e44ee0ed3d49d4c83be7842f585c0217f57` (6파일 255줄)
- 금지 경계 준수: 제품 저장소·GitHub/CI 쓰기 0, 운영 DB 접속·쓰기 0, 외부 서비스 호출·실발송 0, Gemini/Codex 호출 0, 기존 동결 패키지 수정·덮어쓰기 0. 분석용 임시 트리는 작업 종료 시 삭제했다.
- 산출물 폴더: `/workspace/downloads/d03-p0d-contracts-downstream-20261228/`
  - `00-P0D-CONTRACTS-DOWNSTREAM-REPORT.md` (본 보고서)
  - `integrated-open-ledger.json` (통합 원장)
  - `amount-status-consumer-map.json` (공개 `amountStatus` 소비자 전수 지도)
  - `reexec-scope-auths.json` (AUTH-S 지문 기준 재실행 범위)
  - `SHA256SUMS.txt` (비순환 — 자기 자신 제외 전 항목)

> 분석에는 S0(v225 패치 스냅샷)에 `d03-p0a-repro-audit-20261228/cumulative-diff.patch`(S0→S8, 39파일)를 적용해 만든 임시 트리를 사용했고, 주요 파일 sha256이 동결 S8과 일치함을 확인했다(`service.ts` `5d7c4dea…`, `recipient-projection-authority.ts` `15beb244…`, `structured-context.ts` `e7ba5b71…`, `dart-client.ts` `bb58d1b3…`). 아래 파일:행 인용의 "S8"은 이 격리 후보 트리 기준이다.

---

## 0. 한눈 결론

1. **통합 원장** — 잔여 항목을 일곱 계층으로 나눠 한 원장에 연결했다. 핵심 구조는 다음 하나뿐이다: **node 시험 실패 59건 = DB-54(54) + #418(1) + #462(1) + #467(1) + #862(1) + #1072(1)**. `골든 88`은 `#862` 시험 1건의 오류 본문에 들어 있는 **필드 해시 차이 항목**이며 실패로 더하지 않는다. `REP-05·CONT-01/03/06/07`은 별도 스펙 하네스 결과, `IND222-41`은 v223eval의 deferredFail, `D03-FU-01~03`은 후속 위험 항목으로 **각기 다른 계층**이다. 건수 단순 합산을 금지하고 포함·같은 뿌리 관계만 링크했다(§2, `integrated-open-ledger.json`).
2. **공개 `amountStatus?: "HELD" | "CONFLICT"` 소비자 전수 조사** — 제품 HEAD(`2d06f52`)에는 `amountStatus`를 쓰거나 읽는 코드가 **0건**이다. 계약은 전적으로 격리 후보(S8)에서 도입됐고(5개 파일), 소비 지점 33곳을 찾아 상태별 동작·호환성을 판정했다(§3). 공개 계약 생산자는 `/public/disclosures/:id` 한 곳이며 공개 목록·체인에는 `recipientDetails`가 없다. 공유 스펙·zod·클라이언트 타입 변경은 필요 없다(OpenAPI는 `extracted`를 `additionalProperties: true`로만 선언).
3. **소비자 조사에서 나온 실제 공백 6건** —
   - **P0D-FIND-02 (dead guard)**: 텔레그램 렌더러의 `amountStatus` 가드는 `aggregateRecipients`가 `amountStatus`를 버린 뒤 평가되어 **항상 빈 문자열**이다. 후보 저장 행에서는 `amountCandidates` 기반 가드가 막고 있지만, `amountStatus`만 있고 `amountCandidates`가 없는 객체에서는 단일 대상자 조달총액 폴백이 보류 행에 확정 금액을 다시 채운다.
   - **P0D-FIND-03**: `[첨부정정]` 상속(`recipientDetails`)이 금액 투영 **이후**에 실행되어 `amountStatus` 투영을 우회한다.
   - **P0D-FIND-04**: 세력지도 백필 병합이 `fresh` 우선으로 행 `investmentAmount·amountStatus`를 덮어쓸 수 있고, 그래프는 금액 null·주식수 null인 보류 대상자 관계를 건너뛴다.
   - **P0D-FIND-05**: 정정 비교가 `amountStatus`를 비교·표시하지 않는다(상태만 다른 정정이 안 보임).
   - **P0D-FIND-06**: 관리자 추출 정정이 `amountStatus·amountCandidates` 일관성을 검증·재계산하지 않는다.
   - **P0D-FIND-07**: 인스펙터·공개 포털 UI에 `amountStatus` 라벨이 없어 보류·충돌이 '—' 또는 '금액 미기재'로만 보인다.
4. **경로별 매트릭스** — `AUTH-S` 회차 출처 게이트는 **기존 레코드의 같은 문서·다른 사건 재투영(PRIMARY_EVENT_REPROJECTION)** 에서만 `roundProvenance === "body"`를 차단한다. 같은 사건 갱신(SAME_EVENT_REFRESH)과 **최초 생성(NEW_RECORD_FILL)** 은 출처를 보지 않는다. 따라서 새 레코드의 최초 저장에서는 본문 유래 회차가 `issueRound·exactIssuanceName·extractedEventId(내부)`로 저장되고 공개 API `extracted.issueRound`·정형 요약·텔레그램 회차 표기로 표현된다(**P0D-FIND-01** — v8.28 §7 "신규 레코드 최초 생성에서의 회차 정확성" 후속 항목). `decisions===null`(직렬화 JSON 입력) 경로는 `amountStatus`를 새로 계산하지 않는다(§4).
5. **AUTH-S 지문 재실행 범위** —
   - **재실행 필요**: ① `T3 합성 84 + 음성 7` — 마지막 실행 핀이 RC2(`d87a322d`)이고 하네스가 핀 불일치를 거부한다. 새 핀 사본(RC2 때처럼 `pins.v226` 슬롯만 `8b21e1b3`으로 교체, 기대 84·7 동일)으로 1회 실행. ② **RC2 기준 변이 49개** — 모두 `baselineDistSha256=d87a322d`·RC2 소스 지문에 바인딩돼 있고, 그중 **14개**가 AUTH-S가 바꾼 파일을 직접 변이 대상으로 하며 원본 파일 sha가 S8과 불일치(재앵커 필수). 나머지 35개도 S8 기준선에서 재확인.
   - **불필요**: `TG16` — TG 스위트는 파서 dist를 전혀 로드하지 않는다(검수기 모듈 자체시험, 키트·분류기 무변경).
   - **이미 S8에서 완료**: `AUTH-S-MUT-01`(KILLED·원복 지문 일치), 전체 node 1,289(59F 동일 집합), RC2 안전성 16/16, RC1 39(REP-05 포함), v228 suite, golden63(changedDocs 0)·cohort33(33/33 동일), AUTH-01~04·REP-05A/B, AUTH-S01~03 12/12.
   - v8.28의 "기존 변이 50" = RC2 기준 49 + AUTH-S-MUT-01(1)로 확인했다(§5, `reexec-scope-auths.json`).

---

## 1. 범위·경계·기준선

### 1.1 수행한 것

- 기존 산출물(분류기·동결 패키지·검수 스펙·T3/변이 결과·P0-A 재현 감사)을 읽어 **잔여 계약 통합 원장**을 구성했다.
- S8 후보 트리를 임시로 재구성해 `amountStatus` 계약의 **생산·저장·공개·소비 경로**를 코드 단위로 추적하고(제품 HEAD 소스 전수 grep 포함), 소비자 지도 JSON을 작성했다.
- **경로별(최초 생성·같은 사건 갱신·다른 사건 재투영·replace·viewer 보강·정정·JSON 왕복) 동작 매트릭스**를 작성하고, 본문 유래 회차가 최초 저장·공개 표현에 미치는 경로를 추적했다.
- 신규 AUTH-S 파서 지문 기준으로 T3 84·음성 7·TG16·변이 50의 **재실행 범위**를 결정했다.

### 1.2 수행하지 않은 것

- 제품 코드·스키마·공개 API·DB 변경, GitHub/CI, 운영 DB 접속·조회·쓰기, 외부 수집·실발송·Gemini/Codex 호출, 기존 오염 교정⑥, 동결 패키지 수정·재업로드.
- 실제 HTTP/브라우저 종단 관측(격리 하네스 결과 인용과 코드 정적 추적만 수행).
- 운영 DB에 `amountStatus`가 없다는 판단은 **코드 근거**(제품 HEAD에 이 키를 쓰는 코드 0건)이며 DB 조회 결과가 아니다.

### 1.3 참고한 병렬 트랙 산출물 (수정하지 않음)

| 트랙 | 산출물 | 이번 작업에서의 사용 |
|---|---|---|
| P0-A | `downloads/d03-p0a-repro-audit-20261228/` (`00-P0A-REPRO-AUDIT-REPORT.md`, `cumulative-diff.patch`, `file-impact-matrix.json`, `patch-chain-manifest.json`) | 패치 체인·누적 diff·파일 영향표·재현 지문 확인, 임시 트리 재구성 |
| P0-B | `downloads/d03-p0b-pollution-design-20261228/` (`pollution-rules.json`, `00-P0B-POLLUTION-SURVEY-DESIGN.md`) | 전방 규칙 K02-R07·K07-R07 교차 참조 |
| P0-C | `downloads/d03-p0c-isolated-db-plan-20261228/` (`db-54-dependency-inventory.json`, `00-P0C-ISOLATED-DB-TEST-PLAN.md`) | DB-54 연결 |

---

## 2. 통합 원장 (`integrated-open-ledger.json`)

### 2.1 계층 모델 — 왜 합산하면 안 되는가

| 계층 | 단위 | 현재 값 | 합산 규칙 |
|---|---|---|---|
| `TEST_NODE_FAILURE` | `node --test` 실패 **시험 행** | 59 (= 54+1+1+1+1+1) | 이 계층 안에서만 합. 59는 시험 행 수이지 결함 수가 아니다 |
| `SNAPSHOT_DIFF_ITEM` | 골든 스냅샷 **필드 해시 차이 항목** | 88 (#862 시험 1건 내부) | `#862`·59에 더하지 않는다 |
| `SPEC_SUITE_RESULT` | 동결 검수 스펙 시험(별도 하네스) | RC1 39·frozenV821 34·frozenV228 8·bluemtec 6·GRID 8·RC2 safety 16 | node 59와 별개. 원본 보존 시험과 분리 계약이 병존 |
| `PUBLIC_CONTRACT_DECISION` | 공개 계약 의미 결정·전방 규칙 | IND222-41(1), 공개 `amountStatus`, P0-B 규칙 2 | 시험 실패 아님 |
| `FOLLOWUP_RISK` | 후속 위험 원장 | v8.28 3건 + P0-D 관찰 7건 | 건수 아님 |
| `OPERATIONAL_GATE` | 운영·교정·종단 미검증 경계 | HTTP-WEB, 교정⑥, 운영 전환 | 건수 아님 |
| `REEXEC_CONTRACT` | 최종 통합검증 검증 자산 | T3 84(+음성7)·TG16·변이 49·AUTH-S-MUT-01 | 자산 단위, 실패 건수 아님 |

**중복·계층 규칙(원장 `dedupeRules`)**

- `NODE-59`(59) = `DB-54`(54) + `#418`(1) + `#462`(1) + `#467`(1) + `#862`(1) + `#1072`(1). 이 합만 허용.
- `GOLDEN-88`(88 필드 해시, 43문서) ⊂ `#862`(시험 1건). "88건 실패"로 세지 않는다.
- 같은 뿌리·다른 하네스(링크만, 합산 금지): `PRF-05-family` ↔ `#462`·`#467`·`GOLDEN-88-A/B`; `#1072` ↔ `R3-original`.
- `REP-05`·`CONT-01/03/06/07`은 스펙 하네스 결과이며 node 59에 포함되지 않는다.
- `IND222-41`은 v223eval deferredFail이며 node 59·v223eval fail 3건(V223-34·46·47)과 별개다.
- `D03-FU-01~03`·`P0D-FIND-*`·`PUB-AMOUNTSTATUS`는 시험 실패가 아니라 위험·계약 항목이다.
- "기존 변이 50" = RC2 기준 49 + AUTH-S-MUT-01(1). 변이는 변이 자산 수다.
- 이 원장은 어떤 항목도 해소·완료로 자동 승격하지 않는다.

### 2.2 node 시험 실패 59건 (`NODE-59` → 6개 하위 항목)

S8(AUTH-S)에서 `node --test --experimental-strip-types test/*.test.mjs` 재실행 결과는 **1,289 · 1,228P · 59F · 2skip**이며 실패 이름 집합은 RC2·RC1·v228과 **59/59 동일**(신규 0·소멸 0)이다(`results/full-node-test-delta.log`, `regression-summary-delta.json`).

| ID | 시험 수 | technicalCause | businessDisposition | 요약 | 근거 |
|---|---:|---|---|---|---|
| `DB-54` | 54 (FILE 48 · TEST 6) | ENVIRONMENT_BLOCKED | UNVERIFIED | `DATABASE_URL must be set` 47(FILE) · `ECONNREFUSED 127.0.0.1:5432` 6(TEST: `disclosure-issues`×4·`p0-wiring`×1·`sanity-invariant-gate`×1) · `ECONNREFUSED 127.0.0.1:5499` 1(FILE `value-domain-persist.test.mjs`). OUT_OF_SCOPE 아님·정확성 PASS 아님. **P0-C 격리 DB 검증 대상** | `59-failures-multi-axis-rc2.json`; P0-C `db-54-dependency-inventory.json` |
| `#418` | 1 | ASSERTION_MISMATCH | UNVERIFIED | `test/d03-v21-structural-correction.test.mjs` V21-12 R-05. 기대 confirmed/−10 vs 실제 undetermined/null. v2.2 M02 설계 전이 설명은 있으나 업무 의미 최종 확정 없음 | `00-FAILURE-CLASSIFIER-REPORT.md` §5.1 |
| `#462` | 1 | ASSERTION_MISMATCH | EXPECTATION_CONFLICT | `test/d03-v227-structural-correction.test.mjs` v227 A. 하이퍼코퍼레이션 과거 표222 이력 7행을 현재 공모 정답으로 고정. 0 !== 7 | §5.2, `EXPECTATION_CONFLICT.md` §1 |
| `#467` | 1 | ASSERTION_MISMATCH | EXPECTATION_CONFLICT | v227 D. 같은 뿌리의 저장 병합 결과 7행·3항목 기대. 0 !== 7 | §5.3 |
| `#862` | 1 | SNAPSHOT_DRIFT | EXPECTATION_CONFLICT | `test/parse-golden-corpus.test.mjs` 1건. 골든 88개 필드 해시 차이(신규 회귀 0). 재캡처는 별도 승인 전 금지 | §5.4 |
| `#1072` | 1 | ASSERTION_MISMATCH | EXPECTATION_CONFLICT | `test/repro-corpus.test.mjs` R3 블루엠텍. null !== 10500. 10,500원은 과거 제2회 CB 조건부 리프릭싱 값 | §5.5 |

### 2.3 골든 스냅샷 차이 88 (`GOLDEN-88` ⊂ `#862`)

- 88개는 **필드 해시 차이 항목**이며 RC2·RC1·v228·S8에서 88건 목록이 완전 동일(신규 0·소멸 0)이다. 43문서.
- `GOLDEN-88-A` = 8항목(5문서, v2.2/v2.2.1 도입): `withdrawalReason` 3(20260513000874·20260323001726·20261202000349) + `correctionTableItems` 2(20261202000387·20261202000394 아시아나항공) = 5, 그리고 20260513000874 `recipientDetails`·`recipientTableRejected`·`subscribers` 3 = 3.
- `GOLDEN-88-B` = 80항목(43문서, v226 도입): `treasuryBondAcquisition.bondName/issueRound` 38 + `treasuryBondSale.bondName/issueRound` 42 (v226 판정 미해결 시 treasuryBond* 비움 — `d03-v226-impl-20261227/verification/t3-diff-golden.json`의 43문서·38+42와 일치).
- 지위: `EXPECTATION_CONFLICT`(동결 스냅샷 미갱신), 개별 정확성은 `UNVERIFIED`. v226/v227/v228/RC1/RC2 어떤 단계도 신규 회귀를 만들지 않았다.

### 2.4 스펙 하네스 결과 (S8 delta 재실행 기준)

| 시험군 | 전체 | PASS | FAIL/기타 | 항목 |
|---|---:|---:|---|---|
| RC1 동결 39 | 39 | 38 | FAIL 1 | `REP-05` (incoming round 회차 미입증 → HOLD 관측, 원 기대는 무조건 교체 `ev-2`) |
| frozenV821 34 | 34 | 30 | FAIL 3 · other 1 | FAIL `CONT-01`·`CONT-03`·`CONT-06`; other(설계 지위) `CONT-07` |
| frozenV228 8 | 8 | 8 | 0 | `PRF-05A`·`PRF-05B`·`PRF-10B`·`CONT-01R`·`CONT-01R2`·`CONT-01N`·`CONT-01D`·`CONT-08B` |
| bluemtec 6 | 6 | 5 | other 1 | `R3-original`은 `PRESERVED_ORIGINAL_RECORD`(합격 기준 아님) |
| GRID 8 | 8 | 8 | 0 | `GRID-01~08` |
| RC2 안전성 16 | 16 | 16 | 0 | RC1-D01~D05 포함 |

- `REP-05`(RC1 동결 스펙): 입력 ev-1/ev-2 합성, 비정본 회차. 원 기대 `finalEventId=ev-2`(무조건 교체). S8 관측: relation `SAME_DOCUMENT_OTHER_EVENT`, decision `HOLD`(사유 `primary-not-proven:incoming-instrument-unproven:empty`), 기존 ev-1 3행 보존, replaced false. v8.27 §4·§12에서 **무조건 교체 기대 반려·원본 보존·REP-05A/B 분리 계약**(A 정본 2회 입증 시 교체 1/1 PASS, B 권한 미입증 보존 2/2 PASS)으로 결정 기록됨. RC1 39는 38/39로 표기하며 39/39 PASS로 적지 않는다.
- `CONT-01/03/06` (frozenV821): S8에서도 FAIL이며 관측은 셋 다 `secondTableDecision: UNRESOLVED`·1행(기대 CONTINUE·2행). `CONT-01`은 원래 "명시 연속 근거 없는 동일 모양 표를 CONTINUE"를 기대한 충돌이므로 원본 무수정 보존하고, 분리 시험 `CONT-01R`(동일 구획)·`CONT-01R2`(페이지 연속)·`CONT-01N`(신호 전무→UNRESOLVED/SEPARATE)·`CONT-01D`(다른 회차→SEPARATE)·`CONT-08B`(라벨 필터 의존 금지) 5건 + `PRF-05A/B`·`PRF-10B`가 frozenV228 8/8 PASS다.
- `CONT-03`: 연속표 자체 단위(백만원) 선언 행에서 행 소실(1행). `CONT-06`: 단위 충돌 보류 기대(2행·둘째 null·HELD)인데 1행. 둘 다 기대 변경 없이 불일치 보존.
- `CONT-07`: mutationKill 유형. S8에서 `DESIGNED_MUTATION`(기준선 CONT-01이 UNRESOLVED이므로 판별력 판정은 별도 변이 트랙 소관).
- `R3-original` / `#1072`: 원 기대 10,500원·795 B fixture·`repro-corpus.test.mjs` 무수정 보존, 분리 시험 5건(`R3-current-projection`·`R3-historical-cb`·`R3-conditional-refixing`·`R3-offering-price`·`R3-positive-control`) PASS.
- `PRF-05-family`: #462·#467·GOLDEN-88-A/B와 같은 뿌리(하이퍼코퍼레이션 표222 과거 18행 이력 → 현재 0행·이력 분리). PRF-05 원본은 보존이며 v828 실행에서 PASS 목록에 있으나, 원 기대 문구의 업무 충돌은 `EXPECTATION_CONFLICT.md` §1에 기록되어 있다.

### 2.5 공개 계약 미결·후속 위험·운영 경계

| ID | 계층 | 상태 | 요지 |
|---|---|---|---|
| `IND222-41` | PUBLIC_CONTRACT_DECISION | **DEFERRED_L4** | v223eval adv222 deferredFail. "합병 행 경합(90 vs 200): postMerger 미적용(conv 10,000)인데 공개 `mergerAdjustment`가 1행 노출". 공개 필드 의미 변경이 필요해 별도 승인 후보(L4). 해소 처리·"미해결 0건" 자동 표시 금지 |
| `PUB-AMOUNTSTATUS` | PUBLIC_CONTRACT_DECISION | **CANDIDATE_ONLY** | RC1 도입·RC2 2상태 정리, S8 후보 구현. 제품 HEAD·공개 API 미적용. 소비자 지도·관찰 6건 연결 |
| `P0B-K02-R07`·`P0B-K07-R07` | PUBLIC_CONTRACT_DECISION | 참조 규칙 | P0-B 전방 규칙(보류 지위와 숫자 금액의 동시 존재) |
| `D03-FU-01` | FOLLOWUP_RISK | OPEN_VERIFY | `roundProvenance` 미제공(undefined/null)·미등록 문자열은 `body` 차단을 우회해 종전 eventId 토큰 계약 유지. 레거시·합성·구버전 저장 객체 접점 확인 필요 |
| `D03-FU-02` | FOLLOWUP_RISK | OPEN_VERIFY | 제목 회차 같은 줄 검사 정규식의 날짜 뒤 `\s*`가 줄바꿈·CRLF까지 소비할 여지. 대표 반례 확정 우회는 아님 |
| `D03-FU-03` | FOLLOWUP_RISK | OPEN_VERIFY | `table`·`previous_cell`·`price_adjustment` 출처가 항상 현재 사건 정본은 아니다(다른 증권 발행조건 표·재무주석 가액조정 표). `detailedRoundKey` 출처 분류는 별도 합성 변이 미작성 |
| `P0D-FIND-01` | FOLLOWUP_RISK | OPEN_VERIFY | 본문 유래 회차가 **최초 생성(NEW_RECORD_FILL)** 에서 무검사로 저장·공개 표현됨 (§4.2) |
| `P0D-FIND-02`~`07` | FOLLOWUP_RISK | OPEN_VERIFY | `amountStatus` 소비자 공백 6건 (§3.5) |
| `HTTP-WEB` | OPERATIONAL_GATE | NOT_VERIFIED | 실제 HTTP·웹 라우트·브라우저 종단 미검증 |
| `LEGACY-DATA-⑥` | OPERATIONAL_GATE | NOT_APPROVED | 기존 오염 데이터 교정⑥ 미실행(P0-B 설계만) |
| `OPS-CUTOVER` | OPERATIONAL_GATE | NOT_APPROVED | 롤백·배포·사후 검증 별도 심사 |

관찰(브리프 열거 밖, 판정하지 않음): `v223eval-rc2.json`의 v223 스위트에 fail 3건(`V223-34`, `V223-46`, `V223-47` — 금액 1000배 등)이 있고 v225 보고서에는 "v2.2.4와 동일 실패 집합 — 기존 기대 충돌"로 기재돼 있다. 59 node 실패·IND222-41과 별개이므로 원장 `outOfBriefObservations`에만 남겼다.

---

## 3. 공개 `amountStatus?: "HELD" | "CONFLICT"` 소비자 전수 지도 (`amount-status-consumer-map.json`)

### 3.1 계약의 생산·저장·공개 위치

| 단계 | 위치 | 동작 |
|---|---|---|
| 타입 | `artifacts/api-server/src/dart-bot/types.ts` (S8 L418) | `ExtractedDisclosure.recipientDetails[]`에 `amountStatus?: "HELD" \| "CONFLICT"` 선택 필드 추가. 제품 HEAD에는 없음 |
| 저장 투영 | `service.ts projectRecipientAmountStatus` (S8 L4771-4817) | 보류·충돌 판정 행을 물리 신원 키(`allocationRowKey`)로 최종 저장 행에 연결해 `amountStatus`(CONFLICT→CONFLICT, 그 외 HELD) 기록, 숫자 `investmentAmount`는 `null`로, 후보금액·소유범위(`ownership`)·근거는 최상위 `record.amountCandidates`에 보존. 연결 안 된 보류 판정이 있으면 모든 미연결 행을 `HELD`로 |
| 공개 변환 | `routes/public.ts toPublicRecipientRow / toPublicExtracted` (S8 L485-521, L643) | 행 사본에서 내부 키 20종 제거 → `amountStatus` 키가 있으면 `CONFLICT`만 CONFLICT·그 외(구 `GROUP_TOTAL`·`EVENT_TOTAL`·미등록 포함)는 `HELD`로 정규화하고 `investmentAmount = null` 강제. 원본 불변·멱등. 최상위 `amountCandidates`·`extractedEventId`·`extractedTemporalRole`·`recipientProjectionMarker` 등도 제거 |
| 공개 노출 범위 | `GET /public/disclosures/:id` 한 곳 | 공개 목록(`toPublicDisclosureItems`)·체인(`/chain`)은 `recipientDetails`를 응답에 넣지 않는다 |
| 관리자 노출 | `GET /admin/reports/:id` → `mapReportDetail` (`routes/admin/shared.ts:1092-1150`) | 공개 변환 없이 내부 키(`amountStatus`·`amountCandidates`·`extractedEventId`)를 포함한 `displayExtracted` 반환(관리자 전용) |
| 계약 문안 | `01-V228-RC1-AMOUNTSTATUS-CONTRACT-IMPACT.md`, `01-V228-RC2-CONTRACT-ERRATA.md` | `amountStatus` 키 부재 ≠ 금액 확정. `investmentAmount`는 선택 키. 네 상태: ① 확정 숫자(0 포함)·키 없음, ② 명시적 null+HELD/CONFLICT, ③ 키 부재(미기재), ④ 보류·충돌(강제 null) |

### 3.2 상태별 소비 매트릭스

| 상태(저장 행) | 공개 상세 API | 관리자 인스펙터 | 텔레그램 | 자본 원장 | 세력지도 | 정정 비교 |
|---|---|---|---|---|---|---|
| ① 확정 숫자(0 포함), 키 없음 | 숫자 그대로 / 상태 없음 | 숫자(0 보존) | 금액 표시(0은 미표시) | 숫자 저장 | 관계+금액 | 숫자 |
| ② `null` + HELD/CONFLICT + `amountCandidates` | `null` / HELD\|CONFLICT | `null`(파생 금지, '—') | 금액 미표시, `amountCandidates` 가드로 폴백 차단 | `null` 금액(조용히) | 주식수 없으면 관계 생략 | `null`(지위 표시 없음) |
| ③ 키 부재, 상태 없음 | 키 없음 | 키 부재일 때만 `shares×issuePrice` 파생 | 단일 대상자면 조달총액 폴백 가능(기존 동작) | `null` | 주식수 있으면 관계 | `null` |
| ④ 숫자 + HELD/CONFLICT(오염·수동) | `null` 강제 / 상태 | `null`(파생 금지) | `amountCandidates` 없으면 행의 숫자를 그대로 표시(GAP) | 숫자 그대로(=오염 이행) | 숫자로 관계 생성(=오염 이행) | 숫자 |
| ⑤ 과거 4상태(GROUP_TOTAL/EVENT_TOTAL) | `null` / HELD | `null`(보류 간주) | `amountCandidates` 없으면 폴백 가능 | `null` | 관계 생략 가능 | `null` |
| ⑥ `amountStatus`만 있고 `amountCandidates` 없음 | `null` / 상태 | `null` | **가드 무력 — 단일 대상자면 조달총액 재기입(CT-17)** | `null` | 관계 생략 가능 | `null` |
| ⑦ 실제 0원 | `0` / 키 없음 | `0` | 금액 0 미표시(>0 아님) | `0` | 금액 0 → 제외 | `0` |

### 3.3 소비자 33곳 요약 (전문은 JSON `consumers[]`)

| 분류 | 지점 | 호환 판정 | 요지 |
|---|---|---|---|
| 공유 타입 | `types.ts`(S8), `lib/db/schema/capital-ledger.ts:77`, `field-labels.ts:56,134` | COMPATIBLE | 선택 필드 추가, 원장 investors 금액 null 허용 |
| 공유 스키마 | `lib/api-spec/openapi.yaml:3629-3635, 4624-4630`, `lib/api-zod`, `lib/api-client-react` | 변경 불필요(공백) | `extracted`는 `additionalProperties: true` 자유 객체. `recipientDetails/amountStatus` 선언 0건 → 깨질 타입 소비자 없음, 공식 계약 문서화도 없음 |
| 공개 API | `routes/public.ts` 상세(생산자)·목록·체인 | COMPATIBLE / UNAFFECTED | 상세만 `recipientDetails` 노출 |
| 관리자 API | `routes/admin/reports.ts:657` + `shared.ts:1092` | COMPATIBLE(내부 키 비제거) | 관리자 상세는 `amountStatus`·`amountCandidates` 포함 |
| 관리자 API | `routes/admin/reports.ts:721` 추출 정정 | **GAP(CT-09)** | `applyGuards:false`로 그대로 저장, 일관성 미검사 |
| 관리자 API | `admin/{consistency,issues,funding-relations,meta,power-map}.ts` | UNAFFECTED | 금액 보류 필드 비소비 |
| 웹 | `dart-admin/src/lib/inspector-model.ts` `recipientGroupsOf` (S8 L954-1018) | COMPATIBLE(금액 차단) / **LABEL GAP(CT-11)** | HELD/CONFLICT·구 4상태·명시 null에서 `shares×issuePrice` 파생 금지. 상태 라벨은 없음 |
| 웹 | `disclosure-inspector.tsx` `RecipientList`/`recipientAmount` | **LABEL GAP(CT-12)** | '—' 또는 지분율만 표시, 보류·충돌 배지 없음 |
| 웹 | `portal-instrument.ts` `recipientRows` | **미사용/잠재 GAP(CT-13)** | `investmentAmount`만 읽고 `amountStatus` 무시. 공개 포털 페이지가 이 함수를 호출하지 않음 |
| 웹 | `power-map/source-relation-record.ts` | MINOR GAP(CT-14) | 레코드 금액 null 미표시, 상태 인식 없음 |
| 정형 요약 | `summary.ts` 전체 | UNAFFECTED(CT-15) | `recipientDetails`·`investmentAmount` 참조 0건. 회차(`issueRound·exactIssuanceName`)는 요약 문장에 쓰임(§4.2) |
| AI 요약/생성 | `gemini.ts` 요약(원문만)·`analyzeDisclosure`·`analyzePowerMapFlows` | UNAFFECTED / WRITER GAP(CT-16) | 요약은 원문 텍스트만. AI 추출 스키마에 `amountStatus` 없음 |
| 텔레그램 | `renderers/index.ts` 발행대상 블록 (S8 L166-278, 가드 200-218) | **DEAD_GUARD + GAP(CT-17)** | `heldAmountNames`는 `extracted.amountCandidates` 기반(유효). `firstRowStatus`는 `aggregateRecipients` 뒤 `recipients[0].amountStatus`를 읽어 항상 빈 값 |
| 텔레그램 | `renderers/shared.ts` `aggregateRecipients`·`formatInvestorSummary` | COMPATIBLE / STATUS LOST(CT-18) | `aggregateRecipients` 반환이 `amountStatus`를 버림(CT-17 원인). 금액 null은 표시 안 함 |
| 텔레그램 | `renderers/acquisition.ts`·`sale.ts`·`adjustment.ts`·`context.ts` | COMPATIBLE(CT-19~21) | null 금액은 이름만 표시, 확정 금액 재산출 없음. 상태 라벨 없음 |
| 텔레그램 | `service.ts` `persistExtracted`·`renderDisclosureWithLedger` | CT-17과 동일(CT-22) | 발송·미리보기·재렌더가 같은 렌더러 경유 |
| 원장/파생 | `capital-ledger-extract.ts` `collectInvestors` | **SILENT NULL(CT-23)** | `investmentAmount` null을 그대로 원장 투자자 초안에 넣음. `amountStatus`·`amountCandidates` 미참조 → 금액이 말 없이 빔 |
| 원장/파생 | `service.ts` `loadLedgerBondTranchesWithState`·관리자 원장 | COMPATIBLE(CT-24) | investors[].amount null 전달·허용 |
| 세력지도 | `power-map-graph.ts` | **GAP(CT-25)** | 금액 null·주식수 null이면 대상자 관계를 continue로 건너뜀. 금액 조회도 investmentAmount만 |
| 세력지도 | `power-map-backfill.ts` | **GAP(CT-26)** | `{...existing, ...fresh}` fresh 우선으로 행 금액·`amountStatus` 덮어쓰기 가능. `hasPowerMapFlow`는 숫자 금액만 흐름으로 봄 |
| 세력지도 | `lib/power-map-edges.ts`·`power-map-corporate-refresh.ts` | COMPATIBLE(CT-27) | `recipientDetails` 통째 복사로 행 `amountStatus` 보존, 최상위 `amountCandidates`는 미복사 |
| 파생 게이트 | `extracted-reconcile.ts` | COMPATIBLE(CT-28) | 금액이 모두 숫자일 때만 합계 대사 → null 하나면 대사 생략(오탐 hold 없음) |
| 파생 게이트 | `extracted-store-guards.ts`·`extracted-field-policy.ts`·`entity-name-normalization.ts`·`consistency-audit.ts`·`disclosure-reparse.ts` | COMPATIBLE(CT-29) | 행 필터·이름 정규화가 스프레드 복사로 `amountStatus` 보존. 정책표 `composite`. 상태 검증 게이트 없음 |
| 저장 호환 | `attachment-inheritance.ts` | **GAP(CT-30)** | 빈 `recipientDetails`를 선행 structured에서 통째 복사(상태 없음). `processReport`(L6002)·refresh(L7482) 모두 투영 이후 |
| 정정 | `correction-comparison.ts` | **GAP(CT-31)** | `{name, investmentAmount}`만 집계 → 상태만 다른 정정이 차이로 안 보임 |
| 저장 호환 | `public.ts` 공개 투영·`service.ts` 저장 투영 | COMPATIBLE(CT-32) | 구 4상태·미등록 → HELD, 숫자 금액 강제 null(멱등). 키 없는 과거 행 불변 |
| 파생 게이트 | `service.ts` `powerMapExtractedHasFlow`·L3150 | COMPATIBLE(CT-33) | 이름 존재(`recipients.length>0`) 기준이라 보류 행도 자동 갱신 대상 |

**공유 타입·스키마 결론**: 추가 타입 변경 0건으로 호환된다. 단, OpenAPI `PublicDisclosureDetail.extracted`·`ReportDetail.extracted`는 자유 객체 선언뿐이라 공개 `recipientDetails[].amountStatus`/`investmentAmount` 계약이 공식 문서화되지 않는다(공백으로 기록).

### 3.4 과거 저장 객체 호환성

| 시나리오 | 동작 | 판정 |
|---|---|---|
| 제품 HEAD가 만든 기존 행(`amountStatus` 키 없음) | 공개 변환·인스펙터·렌더러 모두 종전과 동일(공개는 키 부재 시 행을 통과) | COMPATIBLE |
| 기존 행 `investmentAmount: null`(키 있음), 상태 없음 | 공개 null 유지·상태 미표기, 인스펙터는 명시적 null을 보류로 간주, 텔레그램은 `amountCandidates`·상태 없으면 단일 대상자 폴백이 종전대로 동작 | COMPATIBLE(기존 동작) |
| v228(후보 체인 중간) 4상태 저장 행 | 공개에서 HELD로 호환 투영 + null 강제, 인스펙터는 4상태 모두 보류 | COMPATIBLE |
| S8 후보 저장 행(HELD/CONFLICT + `amountCandidates`) | 공개 정상 투영, 텔레그램 가드 유효, 인스펙터 파생 차단 | COMPATIBLE |
| JSON 왕복(`applyParsedStructuredToExtracted`에 직렬화 JSON 입력 → `decisions===null`) | 내부 판정 WeakMap 부재 → HOLD·only-if-empty/composite 보강만. 상태 미재계산. 빈 배열이면 상태 없는 원본 structured 행 그대로 복사 | GAP(지위 미재계산) |
| `replace` HOLD 복원(`JSON.parse(JSON.stringify(stored))`) | `amountStatus`·`amountCandidates`·`extractedEventId` 깊은 복사 보존 | COMPATIBLE |
| 관리자 추출 정정 | `applyGuards:false`로 그대로 저장, 일관성 미검사 | GAP |

- 제품 HEAD 코드가 `amountStatus`를 쓰는 지점이 0개이므로, 후보 적용 전 운영 DB에 이 키가 존재할 코드 경로는 없다(구조적 판단 — DB 조회 미수행). 구 4상태 호환 투영은 방어적 호환이다.

### 3.5 소비자 관찰 6건 (원장 `P0D-FIND-02`~`07`)

| ID | 내용 | 근거(S8/제품 HEAD) | 권고 |
|---|---|---|---|
| P0D-FIND-02 | 텔레그램 `firstRowStatus` 가드 무력 — `aggregateRecipients`가 `amountStatus`를 버림. 실제 차단은 `amountCandidates` 한 경로뿐 | `renderers/index.ts:166-218`, `renderers/shared.ts:490-548` | `aggregateRecipients`가 `amountStatus`를 보존하거나 필터 전 원본 행에서 상태를 읽도록 교정. `amountCandidates` 없이 상태만 있는 객체 반례 시험 추가 |
| P0D-FIND-03 | 첨부정정 상속이 금액 투영 이후 실행되어 상태 없는 행 주입 | `service.ts:6002, 7482`, `attachment-inheritance.ts:90, 202-245, 272-320` | 상속 후 `projectRecipientAmountStatus` 재적용 또는 상속 행에 상태 계약 적용 |
| P0D-FIND-04 | 세력지도 병합 덮어쓰기·그래프 관계 소실 | `power-map-backfill.ts:525-563`, `power-map-graph.ts:2228-2278, 2966-2971` | 병합 시 보류 행 금액·상태 보호, 그래프에서 금액 null 행 처리 방침 결정 |
| P0D-FIND-05 | 정정 비교가 상태를 버림 | `correction-comparison.ts:79-108, 470-485` | 비교 키에 `amountStatus` 포함·표시 라벨 |
| P0D-FIND-06 | 관리자 추출 정정 무검증 | `routes/admin/reports.ts:721-800` | 정정 저장 시 `amountStatus`↔`investmentAmount`·`amountCandidates` 불변식 검사 |
| P0D-FIND-07 | UI 상태 라벨 부재 | `inspector-model.ts:954-1018, 2180-2184`, `disclosure-inspector.tsx:313-318`, `portal-instrument.ts:118-137` | `RecipientGroup`에 상태 전달·'보류/충돌' 표시, 공개 계약 문서화 |

> 이 6건은 **격리 후보(S8) 내부의 관찰**이며, v8.28에서 수락된 "기존 정상 사건 교체 방지" 계약을 흔드는 항목이 아니다. 후보 반영 전 별도 수정 여부와 공개 API 실적용은 승인 사항이다.

---

## 4. 경로별 매트릭스

권한 판정의 진입점은 `service.ts applyStructuredFields`(S8 L4919)이고, 유일한 호출부는 `processReport`(L5988, 신규), `refreshStoredDisclosureFromSource`의 본 파싱(L7378)과 viewer 보강(L7413), 그리고 테스트·외부용 공개 래퍼 `applyParsedStructuredToExtracted`(L5524)다.

### 4.1 7경로 동작표 (AUTH-S 적용 후 S8 기준)

| 경로 | 진입점·문맥 | 관계·권한 판정 (`recipient-projection-authority.ts`) | `roundProvenance` 처리 | 저장 산출물 | 공개·하류 표현 | 근거 |
|---|---|---|---|---|---|---|
| **① 최초 생성** | `processReport` → `applyStructuredFields(..., {recordLifecycle:"NEW_RECORD"})` (L5988) | 관계·`sameEventProven`을 계산하지 않음. `NEW_RECORD` 분기는 coverage만 봄: `COMPLETE_NONEMPTY`/`CONFIRMED_EMPTY`→`NEW_RECORD_FILL`, 그 외 `UNRESOLVED_HOLD` (L365-372) | **보지 않음** | `CREATE_FILL`(또는 `REPLACE_EMPTY`): `recipientDetails`=incoming 복제 + `projectRecipientAmountStatus`(`amountStatus`·null·`amountCandidates`), `extractedEventId/DocumentId/TemporalRole`=incoming(본문 유래 회차 토큰 포함), 마커 `new-object-fill`. coverage 미확정이면 HOLD: `recipientDetails=[]`·`subscribers=[]`·마커 `new-object-incomplete-hold` | 공개 API는 `extractedEventId` 등 제거, `extracted.issueRound`·`exactIssuanceName`(본문 유래 회차 가능) 노출. 정형 요약·텔레그램 회차 표기 | `service.ts:5988, 5055-5070, 5247-5289`; `authority:365-372` |
| **② 같은 사건 갱신** | `refreshStoredDisclosureFromSource` 본 파싱 (L7378), `recordLifecycle:"EXISTING_RECORD"`, 저장 `extractedDocumentId`/`extractedEventId` 사용 | `classifySourceRelation`이 같은 문서 + 같은 사건 가족(`businessEvent:instrument:roundToken`)이면 `SAME_DOCUMENT_SAME_EVENT`·`sameEventProven=true` → `SAME_EVENT_REFRESH` (L376-379, 232-263). 이 분기는 **출처를 보지 않음** | 출처 검사 없음(가족이 같아야 진입하므로 본문 회차가 우연히 기존 회차와 같을 때는 통과; 다르면 `SAME_DOCUMENT_OTHER_EVENT`로 가서 차단) | `decideRecipientProjectionDetailed`: `sourceReadComplete===true`·`sourceIdentityProven`·coverage `COMPLETE_NONEMPTY`→`REPLACE` / `CONFIRMED_EMPTY`→`REPLACE_EMPTY` / 그 외 `HOLD`. REPLACE 시 `authoritative-replace`·`amountStatus` 재투영·문서 스칼라 병합 | 정상 갱신 결과 공개 | `service.ts:5071-5090, 5247-5289`; `authority:376-379` |
| **③ 다른 사건 재투영** | 같은 문서 + 다른 사건 가족 (`SAME_DOCUMENT_OTHER_EVENT`) | 정정 근거 있으면 `REVISION_HOLD`(L387-389), `incomingTemporalRole==="AFTER"`면 `UNRESOLVED_HOLD`(L390-392), `CURRENT + COMPLETE_NONEMPTY`면 `incomingPrimaryEventEvidence(incomingEventId, incomingRoundProvenance)`(L393-402). `proven`→`PRIMARY_EVENT_REPROJECTION`, 미입증→`UNRESOLVED_HOLD` | **`body`면 미입증**: `incoming-primary-round-body-fallback-unproven:<토큰>` (L334-361, 특히 357-359). `title`·`seq_no`·`table`·`previous_cell`·`price_adjustment`와 **미표기(undefined/null)·미등록 문자열**(D03-FU-01)은 proven | HOLD: `recipientDetails`·`subscribers` 보존, `holdPreservesStoredDocumentFields=true`(EXISTING & 비-replace & 비-`SAME_EVENT_REFRESH` & 저장 정체성 있음)라 **문서 스칼라 병합 전체 생략**(L5120-5128) → 기존 정상정보 전 필드 보존. proven REPLACE: 대상자 교체+`extractedEventId` 새 사건+`amountStatus` 재투영+문서 스칼라 병합 | HOLD는 공개 표현 불변. S01·S02 delta 관측: 기존 A 13필드 보존·소실 0·타사건 혼입 0 | `service.ts:4976-4991, 5102-5117, 5120-5128`; `authority:334-361, 385-404`; `results/auth-s-observation-delta.json` |
| **④ replace** | `refreshStoredDisclosureFromSource(id,{replace:true})` (관리자 재파싱·CLI 복구·L11047) | `buildReplacedExtracted(stored)`로 빈 뼈대에서 시작하되 `storedIdentity`(저장 문서·사건 ID)를 명시 전달 → ②·③과 같은 권한 판정 | ②·③과 같음 | REPLACE/REPLACE_EMPTY면 새 객체가 그대로 저장(대상자·상태 투영·eventId 새 값). HOLD/REVISION_HOLD/SEPARATE_RECORD/BLOCKED_RELATION이면 `JSON.parse(JSON.stringify(stored))`+`mergeStoredExtracted`로 **문서 파생 필드 전체를 저장 스냅샷으로 복원**(L7382-7400) — `amountStatus`·`amountCandidates`·`extractedEventId` 깊은 복사 보존 | S01 delta 관측(`observe-auth-s.mjs`의 저장 예정 객체는 이 replace 경로 `dryRun:true`): body 회차 → HOLD·기존 A 13필드 그대로 | `service.ts:7321-7400, 11047`; `results/auth-s-observation-delta.json` |
| **⑤ viewer 보강** | replace 경로에서 `fundingAmount===null` 또는 사채 전환가 null일 때 `fetchReportDocumentFromPublicViewer` → `applyStructuredFields(extracted, viewer.structured, viewer.documentSource, {recordLifecycle: storedLifecycle})` (L7410-7420) | **`storedIdentity`를 넘기지 않는다** → 저장 쪽 정체성은 `extracted.extractedDocumentId ?? receiptNo`, `extracted.extractedEventId`를 읽는다(직전 단계가 REPLACE면 새 정체성). viewer 판독의 `documentId·eventId·roundProvenance`로 ②·③ 재판정 | viewer 회차가 `body` 유래로 분류되면 다른 사건 가족일 때 `body` 차단 → HOLD. 문서 스칼라 병합은 holdPreserves 조건(저장 정체성 존재 시)에 따라 건너뜀. viewer가 같은 가족이면 `SAME_EVENT_REFRESH`→`REPLACE`로 대상자를 viewer 결과로 덮을 수 있다 | `fieldSources`는 viewer 태그. amountStatus는 viewer 보강 apply의 REPLACE에서 `projectRecipientAmountStatus` 재적용, HOLD면 직전 extracted 유지 | `service.ts:7410-7420, 7413` |
| **⑥ 정정** | (a) 정정 문서(기재정정·첨부정정) 본 파싱: `decisions.correction`·`source.correctionReason`·`originalDisclosureDate`·`temporalRole==="AFTER"` → `hasExplicitCorrectionEvidence`(L265-273) → 같은 문서·다른 사건이면 `REVISION_HOLD`(L387-389), 다른 문서·같은 가족+명시 정정 근거면 `SAME_EVENT_OTHER_DOCUMENT`→`REVISION_HOLD`(L405-406), 다른 문서·같은 가족이되 정정 근거가 없으면 `SAME_EVENT_FAMILY_UNCONFIRMED`→`SEPARATE_RECORD`(L407-408), 다른 문서·다른 사건이면 `SEPARATE_RECORD`(L409-410) — SEPARATE_RECORD는 이 제품 배선에서 저장하지 않고(진단 객체 반환만) replace 시 HOLD 복원으로 저장값 보존 (b) 관리자 수동 정정 `POST /admin/reports/:id/extraction-corrections`: 보낸 extracted를 `applyGuards:false`로 저장, `amountStatus` 일관성 미검사(CT-09) (c) 첨부정정 상속: `inheritAttachmentCorrectionValues`가 빈 배열 복사(CT-30, 투영 후) | 정정 문서는 REVISION_HOLD로 덮어쓰지 않음 | REVISION_HOLD: 기존 저장값 보존(replace 경로면 스냅샷 복원) | 정정 비교(`correction-comparison.ts`)는 `amountStatus`를 비교하지 않음(CT-31) | `authority:232-273, 387-410`; `service.ts:4995-5030, 7382-7400`; `routes/admin/reports.ts:721-800` |
| **⑦ JSON 왕복** | (a) DB JSONB 왕복 (b) `applyParsedStructuredToExtracted(extracted, JSON.parse(JSON.stringify(structured)))`처럼 내부 판정 WeakMap이 없는 직렬화 입력 (c) replace HOLD 복원의 깊은 복사 | `internalDecisionsOf(source)`가 `null` → `decisions===null` → authority `null` → `recipientDecision={HOLD,"no-internal-decisions"}` (L5051-5052) | 판정 자체가 없음 | `decisions===null` 분기(L5291-5317): `subscribers` only-if-empty 병합, `recipientDetails`는 빈 배열일 때만 원본 structured 복사, 비어있지 않으면 `largestShareholder·representative·relationship` composite 보강만. `amountStatus`를 새로 계산하지 않음. 기존 저장 행 상태는 유지(복사·병합이 원본을 변형하지 않음) | 공개 변환은 저장 형태 그대로의 상태만 투영(멱등). 빈 배열 복사 시 상태 없음 | `service.ts:4903-4917, 5051-5052, 5291-5317`; `public.ts:500-521` |

**보충 관찰**
- `SEPARATE_RECORD`(다른 문서·다른 사건, 또는 같은 가족 정정 미입증)는 `buildSeparateRecordFromSource`(L4825-4867)로 상태 투영된 별도 객체까지 만들지만, 제품 호출부(`refreshStoredDisclosureFromSource`)는 이 객체를 저장하지 않고 HOLD처럼 저장값을 보존한다(decision `SEPARATE_RECORD`도 replace 복원 대상 L7384). 즉 현 배선의 실질 효과는 "다른 문서·사건은 기존 레코드를 건드리지 않음"이다.
- `HOLD`에서 신규 레코드(`recordLifecycle==="NEW_RECORD"`)이면 상위 호출부가 초안으로 넣은 `recipientDetails`·`subscribers`를 비우고 `new-object-incomplete-hold` 마커만 남긴다(L5325-5337). 다만 초기 초안의 스칼라 `issueRound` 등은 `holdPreservesStoredDocumentFields` 대상이 아니어서 남는다.

### 4.2 본문(`body`) 유래 회차가 최초 저장과 공개 표현에 미치는 경로 — **P0D-FIND-01**

`roundProvenance`는 AUTH-S가 추가한 **내부 판정 전용** 필드다(`InternalFieldDecisions.roundProvenance`, 공개 `structured` 무변경 — golden63 changedDocs 0·cohort33 33/33 동일). 소비 지점은 `service.ts`가 `decisions.roundProvenance`를 읽어 `deriveProjectionAuthorityMode`에 넘기고(L4942), `incomingPrimaryEventEvidence`가 `roundProvenance==="body"`일 때만 미입증을 돌려주는(L357-359) 한 곳뿐이다.

추적 결과:

1. **기존 레코드 · 다른 사건 가족**: body 회차 → `UNRESOLVED_HOLD` → `outer` 저장값 전 필드 보존(관측 확인: S01 4/4·S02 본문 2/4 통과, 기존 A 13필드 유지).
2. **기존 레코드 · 같은 사건 가족**: `SAME_EVENT_REFRESH`는 출처를 보지 않는다. 본문 회차가 저장된 회차 가족과 같으면 정상 갱신으로 REPLACE된다. 가족이 다르면 1로 간다.
3. **신규 레코드(최초 생성)** *(아래는 코드 정적 추적이며 최초 생성 관측 실행은 하지 않음)*: `deriveProjectionAuthorityMode`의 `NEW_RECORD` 분기(L365-372)는 `relation`·`sameEventProven`·`incomingRoundProvenance`를 **전혀 참조하지 않고** coverage만으로 `NEW_RECORD_FILL`을 돌려준다. 그래서 `processReport`(L5988)로 새 레코드를 만들 때 문서에 회차 정본(제목·SEQ_NO·표)이 없고 본문 서술에만 "제3회 CB"가 있으면:
   - 저장: `extracted.issueRound = "3회"`(초기 초안에서 복사·`merge("issueRound", source.issueRound)`), `exactIssuanceName`(파서가 회차로 만든 이름이면 회차 포함), `extractedEventId = event:<문서>:debt_issuance:CB:3회:CURRENT:cb`(내부 전용), `extractedTemporalRole`, `recipientProjectionMarker.mode="new-object-fill"`.
   - 공개 상세 API: `toPublicExtracted`가 `extractedEventId`·`extractedDocumentId`·`extractedTemporalRole`는 지우지만 `issueRound`·`exactIssuanceName`은 남긴다 → 공개 `structured`에 `"3회"`가 그대로 노출된다. `eventId`는 공개되지 않는다.
   - 정형 요약(`summary.ts`): `defaultSubject`가 `exactIssuanceName`을 쓰고(L262), `roundLabel(ext.issueRound)`가 `withRoundPrefix`·회차 문장에 쓰인다(L314, 355, 392, 405, 450).
   - 텔레그램: `renderers/context.ts`의 `cleanIssueRound = extracted.issueRound`(L176-213)가 제목·회차 표기(`roundBadge` 등 L290-292)와 발행 조건 블록에 쓰인다.
   - 즉 **AUTH-S 게이트는 기존 정상 사건을 지키지만, 처음 저장되는 레코드의 회차 정확성은 보장하지 않는다**. v8.28 §7이 "신규 레코드 최초 생성에서의 회차 정확성 — 별도 통합검증", §14가 "본문 유래 회차가 최초 저장 및 공개 표현에 미치는 영향도 별도 제품 통합검증 대상으로 등록"이라고 남긴 항목이 코드상 그대로 존재한다.
4. **연관 경로**: ③·④·⑤에서 ①의 `NEW_RECORD_FILL`은 쓰이지 않고, ⑤ viewer 보강은 `storedIdentity` 미전달로 대조 기준이 직전 apply 결과가 된다. ⑦ JSON 왕복은 `decisions===null`이라 `roundProvenance` 소비 자체가 없다.
5. **추가 위험(미검증)**: `title` 출처의 같은 줄 검사(`\s*` 줄바꿈 소비, D03-FU-02), `table`·`price_adjustment` 출처의 사건 귀속(D03-FU-03), `detailedRoundKey` 출처 분류의 합성 변이 부재. `roundProvenance`는 내부 판정이므로 저장되지 않고, 재투영 판정 재료로만 쓰인다(저장 객체 `recipientProjectionMarker`에는 reason 문자열에만 간접 흔적 가능).

---

## 5. AUTH-S 파서 지문 기준 재실행 범위 (`reexec-scope-auths.json`)

### 5.1 판단 근거

- AUTH-S 패치(6파일 255줄) 중 `guards.ts`(`resolveIssueRoundWithSource`), `structured-context.ts`(`roundProvenance`), `internal-decisions.ts`, `dart-client.ts`가 파서 번들에 포함되고, `service.ts`·`recipient-projection-authority.ts`가 서비스 번들에 포함된다. → `dart-client` dist 지문 `d87a322d…` → **`8b21e1b3…`**, `service` `4e62c1a3…` → **`9549d1ed…`**.
- S8 delta에서 이미 재실행된 것: 전체 node 1,289(59F 동일 집합) · RC2 안전성 16/16 · RC1 동결 39(38/39, REP-05) · v228 suite(frozenV821 30/34·frozenV228 8/8·bluemtec 5/5+R3-original 보존·GRID 8/8) · golden63(changedDocs 0) · cohort33(33/33) · AUTH-01~04·REP-05A/B(6/6) · AUTH-S01~03(12/12) · AUTH-S-MUT-01(KILLED·원복 지문 일치).

### 5.2 재실행 판정

| 자산 | 마지막 실행 핀 | 파서 dist 의존 | AUTH-S 변경 코드 접촉 | 판정 | 사유·선행조건 |
|---|---|---|---|---|---|
| **T3 합성 84 단언** (6 픽스처 S1_M9·S2_M17·S3_M11·S4_M12·S5_M8·S6_MIN, 6그룹) | **2026-12-27 · RC2 `d87a322d`** (`v819-t3-ext08-precommit-rc2.json`, pins.v226 슬롯) | 예 — `public-observer`가 dist SHA를 precommit 핀과 정확히 대조, 불일치 시 `BASELINE_SHA_MISMATCH`(exit 3) | 예 — 14경로 원자 관측(`structured.issueRound`·`exactIssuanceName` 등 34 + 배열 8 + 계약 42)이 `guards.ts`·`structured-context.ts`가 결정하는 값을 직접 단언 | **REEXEC_REQUIRED** | 핀 불일치로 기존 결과 승계 불가. golden63 0변경은 실공시 63건만 덮어 합성 6픽스처를 대신하지 못함. **새 precommit 사본**을 만들어 `pins.v226` 슬롯의 경로·bytes·sha만 `8b21e1b3…`(789,446 B)으로 바꾸고 **84 단언·6그룹 기대는 한 글자도 바꾸지 않는다**(RC2 때 전례 그대로). 기존 precommit·결과 파일은 무수정, 새 결과 경로에 기록, 종료 시 fingerprint 재확인 |
| **T3 음성 7** | RC2 `d87a322d` | 예(T3 실행기 내장) | 간접(같은 실행기) | **REEXEC_REQUIRED** | T3 84 실행에 포함해 함께 실행. 케이스: `missing_required_assertion_id`·`duplicate_assertion_id`·`unknown_assertion_id`·`not_executed_baseline_mismatch`·`missing_required_group`·`target_assertion_failed`·`collection_only`(7/7 유지 확인) |
| **TG16** (TG-00~15) | 2026-12-27 · RC2 시점이지만 파서 핀 없음 | **아니오** — `tg-suite.mjs`는 `loadFrozenParser`·`verifyFingerprint`·`snapshotPublicFields`를 호출하지 않고 검수기 모듈(public-observer·snapshot·full-snapshot·diff-snapshot·gate-summary)만 합성 입력으로 시험 | 아니오 — AUTH-S는 T3 키트·분류기를 수정하지 않음 | **NOT_REQUIRED** | 파서 지문과 무관. T3 키트·분류기를 바꾸는 경우에만 재실행 |
| **RC2 기준 변이 49** (runner29 + extra20) | 2026-12-27 · `baselineDistSha256=d87a322d`, `productSourceFingerprint=094950…`(377파일) | 예 | **14개 직접**(변경 5파일 대상) + 35개 간접(같은 번들·바인딩) | **REEXEC_REQUIRED** | 모든 변이 기록이 RC2 기준선·소스 지문에 바인딩돼 S8에서 바인딩 검증 불일치. 14개는 `originalFileSha256`이 S8과 불일치 → 앵커 재확인 필수. 35개도 S8 기준선에서 `baselineAssertPass`·KILLED·원복 지문 재확인. 변이 리스트·시험 정의·기대 변경 금지, 새 binding·새 결과 경로 |
| **AUTH-S-MUT-01** | 2026-12-28 · S8 `8b21e1b3`/`9549d1ed` | 예 | 예(신규 게이트) | **DONE_ON_S8** | KILLED·restoreOk true·원복 dist 지문 정확 일치. v8.28 "기존 변이 50"의 50번째 |

**RC2 기준 변이 49의 직접 대상 14개(재앵커 필수)** — `M9`·`M9C`·`M228-05`(`structured-context.ts`), `M228-09R`·`M228-11R`·`MRC-10`·`MRC-11`·`MRC2-01`·`MRC2-02`·`MRC2-03`(`service.ts`), `MRC-01`·`MRC-02`·`MRC-03`·`MRC2-04`(`recipient-projection-authority.ts`). 14개 모두 변이 기록의 `originalFileSha256`(RC2: `structured-context` `6e5ea3db…`, `service` `f5250be9…`, `authority` `a031c75c…`)이 S8 파일 sha(`e7ba5b71…`, `5d7c4dea…`, `15beb244…`)와 다르다. 나머지 35개: `structured-fields/funding.ts` 8, `structured-readers.ts` 6, `structured-align.ts` 5, `inspector-model.ts` 3, `routes/public.ts` 3, `allocation-evidence.ts` 2, `target-allocation.ts` 2, `table-role-boundary.ts` 2, `tables.ts` 1, `event-attribution.ts` 1, `telegram.ts` 1, `downstream_verifier_v228rc1.mjs` 1.

### 5.3 추가 제안(승인 아님, 제안 상태)

- `AUTH-S-MUT-02`(제안): `structured-context.ts` 제목 출처의 같은 줄 검사 제거 — D03-FU-02 줄 경계·title 오분류 판별력.
- `AUTH-S-MUT-03`(제안): `resolveIssueRoundWithSource`의 출처 반환을 body↔title로 교체 — 출처 분류 자체의 변이 판별력(현재 AUTH-S-MUT-01은 소비 게이트만 시험).
- `PATH-MUT-01`(제안): `NEW_RECORD_FILL`에서 body 회차를 보류하도록 바꾼 대조 관측 — P0D-FIND-01 최초 생성 경로의 현재 무검사 동작 고정.
- `SYNTH-REPROJ-PROV`(제안): `table`·`seq_no`·`previous_cell`·`price_adjustment` 출처로 다른 사건 재투영(REPLACE) 정상 대조군 + `body` 대조군 — D03-FU-03.

---

## 6. P0-D 관찰·후속 위험 종합

| ID | 대상 | 상태 | 다음 단계(별도 승인) |
|---|---|---|---|
| P0D-FIND-01 | 최초 생성(NEW_RECORD_FILL)에서 본문 회차 무검사 저장·공개 표현 | OPEN_VERIFY | 제품 통합검증 — 최초 생성 본문 회차 반례 시험·계약 결정 |
| P0D-FIND-02 | 텔레그램 `amountStatus` 가드 무력(aggregateRecipients가 상태를 버림) | OPEN_VERIFY | 후보 반영 전/후 교정 또는 `amountCandidates` 의존 계약 명시 |
| P0D-FIND-03 | 첨부정정 상속이 금액 투영 우회 | OPEN_VERIFY | 상속 후 상태 투영 재적용 검토 |
| P0D-FIND-04 | 세력지도 병합 덮어쓰기·관계 소실 | OPEN_VERIFY | 병합 보호 규칙·그래프 방침 결정 |
| P0D-FIND-05 | 정정 비교가 `amountStatus` 무시 | OPEN_VERIFY | 비교 키·표시 라벨 보강 |
| P0D-FIND-06 | 관리자 추출 정정 무검증 | OPEN_VERIFY | 저장 전 불변식 검사 |
| P0D-FIND-07 | UI 상태 라벨 부재·공개 계약 문서화 공백 | OPEN_VERIFY | 인스펙터·포털 표시, OpenAPI 문서화 |

- 이 7건은 v8.28의 수락 범위를 자동 확대하지 않는다. 독립 감사자·hk의 별도 판단 대상이며, 이 보고서는 사실·근거·재현 경로만 남긴다.
- D03-FU-01~03(§2.5)은 그대로 유지된다. P0D-FIND-01은 v8.28 §7의 최초 생성 회차 후속 항목을 구체화한 것이다.

---

## 7. 산출물·검증·경계 준수

### 7.1 산출물 목록

| 파일 | 내용 | 크기 |
|---|---|---:|
| `00-P0D-CONTRACTS-DOWNSTREAM-REPORT.md` | 본 보고서 | (파일 크기는 `ls -l` 참조) |
| `integrated-open-ledger.json` | 통합 원장 43항목(계층·포함관계·중복규칙·counts·outOfBriefObservations·resolved 계약) | 53,803 B |
| `amount-status-consumer-map.json` | 계약·상태 매트릭스·소비자 33곳·저장 객체 호환·summary | 34,295 B |
| `reexec-scope-auths.json` | AUTH-S 기준 재실행 판정 5자산·변이 49 상세·이미 재실행 목록·추가 제안 | 40,478 B |
| `SHA256SUMS.txt` | 위 4파일 체크섬(비순환, 자기 자신 제외) | — |

### 7.2 자체 점검

- 원장 구조: 모든 항목이 `layer`를 갖고, 포함관계(`NODE-59 = 6항목 합 59`, `GOLDEN-88 = 8+80`)와 같은 뿌리 링크가 JSON과 본 보고서에서 일치한다. 서로 다른 계층의 건수를 더한 숫자는 어디에도 없다.
- 소비자 지도: 소비자 33개 ID(CT-01~CT-33)가 전부 `compatibility`·`finding`·`evidence`를 가지며, 상태 매트릭스 7행이 JSON `stateMatrix.rows`에 있다. 제품 HEAD grep 결과(`amountStatus` 0건)와 후보 S8의 5개 파일 참조를 대조했다.
- 재실행: 자산 5개의 판정·근거·선행조건이 `reexec-scope-auths.json`과 §5에서 일치하며, 변이 49 중 14개의 `originalFileSha256`≠S8 sha를 계산으로 확인했다(`fileShaChangedByAuthS: true` 전건).
- 근거 링크: 보고서의 모든 수치·상태는 `downloads/…`·`attachments/…` 경로의 기존 산출물 또는 S8 소스 파일:행을 인용했다. 기존 동결 패키지·결과 파일 무변경.
- 경계: `/workspace/dart` HEAD `2d06f52`·status 무변경, 외부 호출 0, 임시 트리 삭제 완료(§7.3).

### 7.3 정리

- 임시 재구성 트리 `/workspace/.tmp/d03_p0d_work/` 삭제(작업 종료 시).
- 생성 스크립트 `/workspace/.tmp/build_p0d_json.py` 삭제.
- 제품 저장소 `/workspace/dart` 변경 0(읽기만).
- `SHA256SUMS.txt`는 `00-…REPORT.md`·3개 JSON을 대상으로 자체 검증(`sha256sum -c`)한다.

---

## 8. 참조 근거

- v8.28 감사 원문: `attachments/2026-12-28/Pasted text-0494977d34d64dda8d6473df84c47409.txt`
- 실패 분류기: `downloads/d03-rc2-failure-classifier-fix-20261227/59-failures-multi-axis-rc2.json` · `…/00-FAILURE-CLASSIFIER-REPORT.md` · `…/59-failures-multi-axis-rc2.md`
- AUTH-S 최종: `downloads/d03-v827-auth-s-final-20261228/00-AUTH-S-FINAL-REPORT.md` · `results/regression-summary-delta.json` · `results/auth-s-observation-delta.json` · `results/auth-s-observation-candidate.json` · `results/v228-suite-on-delta.json` · `results/rc1-39-on-delta.json` · `results/authority-mutation-delta.json`
- 기대 충돌·분리 계약: `downloads/d03-v228-spec-and-verifier-20261227/EXPECTATION_CONFLICT.md` · `frozen-v228-spec.json` · `bluemtec-v228-spec.json` · `downloads/d03-v228-rc1-verifier-20261227/specs/frozen-v228rc1-external-reference-spec.json` · `…/frozen-v228rc1-separation-spec.json` · `…/golden-76-classification.md`
- v821 동결 스펙: `downloads/d03-v821-cde-verification-20261227/frozen-v821-spec.json`
- v223eval: `downloads/d03-v228-rc2-impl-20261227/results/v223eval-rc2.json`; v225 보고서 `downloads/dart-main-d03-v225-impl-20261226/00-EXEC-SUMMARY.md`
- amountStatus 계약: `downloads/d03-v228-rc1-impl-20261227/01-V228-RC1-AMOUNTSTATUS-CONTRACT-IMPACT.md` · `downloads/d03-v228-rc2-impl-20261227/01-V228-RC2-CONTRACT-ERRATA.md`
- T3/변이: `downloads/d03-v228-rc2-impl-20261227/results/t3/v819-t3-ext08-precommit-rc2.json` · `…/recheck-existing-84-7-rc2/t3-ext08-atomic-assertions.json` · `…/tg-00-15-rc2.json` · `downloads/d03-v228-rc2-impl-20261227/results/mutations-verifier-runner-29-rc2.json` · `…/mutations-rc2-extra-20.json`
- 재현·체인: `downloads/d03-p0a-repro-audit-20261228/00-P0A-REPRO-AUDIT-REPORT.md` · `cumulative-diff.patch` · `file-impact-matrix.json`
- 병렬: `downloads/d03-p0b-pollution-design-20261228/00-P0B-POLLUTION-SURVEY-DESIGN.md` · `pollution-rules.json`; `downloads/d03-p0c-isolated-db-plan-20261228/db-54-dependency-inventory.json`
- S8 소스 인용(임시 재구성, S8 동결 파일 sha 일치 확인): `artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts`, `…/service.ts`, `…/parse/structured-context.ts`, `…/parse/guards.ts`, `…/dart-client.ts` 등; `artifacts/api-server/src/routes/public.ts`; `artifacts/api-server/src/dart-bot/renderers/{index,shared,acquisition,sale,adjustment,context}.ts`; `artifacts/api-server/src/dart-bot/{summary,gemini,capital-ledger-extract,correction-comparison,extracted-reconcile,extracted-store-guards,attachment-inheritance,power-map-graph,power-map-backfill,entity-name-normalization}.ts`; `artifacts/dart-admin/src/lib/{inspector-model,portal-instrument}.ts`; `artifacts/dart-admin/src/components/{disclosure-inspector.tsx,power-map/source-relation-record.ts}`; `lib/api-spec/openapi.yaml`; `lib/db/src/schema/capital-ledger.ts`.

---

**판정(권고)**: P0-D 범위의 통합 원장·소비자 지도·경로 매트릭스·재실행 범위를 완료했다. 잔여 항목은 자동 해소하지 않고 계층별로 보존했으며, 공개 `amountStatus`의 실제 적용·소비자 공백 교정·최초 생성 회차 계약·재실행(T3 84+7, 변이 49)은 최종 제품 통합검증 단계의 별도 판단 사항으로 남긴다.
