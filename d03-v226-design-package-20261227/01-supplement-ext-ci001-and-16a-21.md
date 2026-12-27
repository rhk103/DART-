# 01 — D-03 v2.2.6 설계 보완 부록 (EXT-CI-001 · EXT-V225-16A~21 · POL-D03-CORRECTION-01)

- 작성: 2026-12-27 KST · 근거 승인: D-03 v2.2.5 외부 통합 기술감사 v8.16 §16 (hk 승인 `2026-12-27 11:32 KST`, §16 통합 설계 패키지 병렬 착수 — 트랙 A)
- 성격: **설계·조사 부록(읽기 전용)**. 기존 T1·T2 증거 7파일·v2.2.5 제품·시험 원본·기대값·공개 계약 무수정, v2.2.6 코딩 0, CI 변경 0, GitHub 쓰기 0, Codex 호출 0, 운영 DB·SSH 0.
- 기준 지문: v2.2.5 동결 dist `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f`(662,382 B) · `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · 기존 증거 7파일 `sha256sum -c` 6/6 OK(무수정)
- 동반 산출물: `01-cohort31-audit-verdict.json` (31필드 `FieldAuditVerdict` 기계 판독용)
- 소스 독해 기준: v2.2.5 동결 소스 = `downloads/dart-main-d03-v225-impl-20261226/patched/src/dart-bot/` (`.tmp/d03_v225_impl` 트리와 바이트 동일 확인). 아래 줄 번호 `L…`은 이 소스 기준.

---

## 0. 항목별 판정 요약

| 항목 | 판정 | 핵심 근거(요약) | 연결 축 |
|---|---|---|---|
| **EXT-CI-001** | 교정 설계 확정(단계적, CI 변경 없음) | 제품115(.ts 3파일)는 (a) 제품 저장소 HEAD에 미추적(격리 트리에만 존재), (b) `test/*.test.mjs` 글롭 밖, (c) `tests/gate-files.txt`(176, d03 0) 밖, (d) `check-test-protection.mjs` 정규식도 `[^/]*\.test\.mjs$`만 보호(.ts 무보호), (e) CI·deploy 게이트는 test-gate(176)만 실행 | R4 |
| **EXT-V225-16A** | 조건부(계약 분리 필요) — 코드 실경로 확정 | `exactIssuanceName`은 4단 폴백(L192~199) + align의 별도 일반명 덮어쓰기(L401~404, L637). `20201014000275`는 본문 첫 정규식 매치가 과거 채권 `제1회 무기명식 전환사채`(오프셋 36,799)로 잡혀 거부→`제3회 사채` 폴백. 원문엔 「제 3 회 무보증 전환사채」·「제3 회 무기명식 이권부 무보증 전환사채」 존재 | R1 |
| **EXT-V225-16B** | 31필드 1건=1행 판정 완료(JSON 동반) | 전이 축: fixed 1·unverified 1·**regressed 15**·still-incorrect 14. 정확성 축(현재): correct 1·unknown 1·incorrect 29. 15개 후보 전부 v224 null이 올바른 상태였고 v225 값은 신규 오귀속 | R1 |
| **EXT-V225-17** | 공통 원인 확정·최소 변경 설계 — **규칙은 2계층이 아니라 3계층** | readers L1189~1208 / funding L1145~1158 / 저장 직전 `sanitizeRecipients`(extracted-store-guards.ts L51~84, repo HEAD와 동일) — 세 술어가 서로 다름(≥3 vs ≥2, allPresent, 부분기재 예외, 분모 상이) | R2 |
| **EXT-V225-18** | 소비처 0 확정(전수 grep) | `recipientAllocationConflict` 참조는 funding.ts 3곳(L1145·1153·1206)뿐. `Object.assign(state, …)`(structured-extractors.ts L83)로 state에만 존재, 조립·정렬·공개 타입·저장·API·웹·렌더·요약·발송 어디에도 전달 없음 | R2 |
| **EXT-V225-19** | 계약 불일치 확정 | `makeDecision` 호출 8개 전부 conversion.ts(1+7). 공통 함수는 적격·사건·증권 검증 없음(근거 0개 resolved 가능·통과), 호출자 435 resolved 경로에 trace 0건 가능(폴백). `fundingDecision`은 `{status, reason}` 평문 — traces/evidenceIds/eventId/securityId 없음, 소비 2곳(assemble L144~150, align blocksRefinement L170·179·317) | R3 |
| **EXT-V225-20** | 소비처 지도 완성 — 표시용 축약값 업무 판정 역사용 지점 6곳 | `issueRoundLabel`(guards L195~219)이 상세 회차를 상위로 접고(연도형만 예외), 이 값이 구조 판정에 재유입: 컨텍스트 명칭 적격(L134·174~186), conversion docRound.summary(L71)·decisionContext eventId(L101), align 회차 정합(L63~66), align 표지 덮어쓰기(L403), context/align 일반명 폴백(L196~199·L637) | R1 |
| **EXT-V225-21** | 행 단위 보존과 문서 전체 정합성 분리 판정 | #114/#115 입력: 99,000,000주×1,000원=99,000,000,000원(990억) 명시 → 보존이 맞고 기대 990,000,000원은 시험 기대 결함. 별도로 상위 신주수 1,000,000주·대상자 99,000,000주·문장 「모집 총액 : 100,000,000,000」·오염 행(1,000,000주/1,000,000,000원)이 서로 어긋남 — v225 실측 funding 1,000,000,000(1.5배 게이트)·newShares 1,000,000·recipient 99,000,000,000 | R2 |
| **POL-D03-CORRECTION-01** | 원칙 8개 설계 반영 검토 완료(정책·기대 확정은 미승인 유지) | 마지막 행 단독 우선 금지·명시적 정정 관계/독립 근거 필드별 판정·미해소 경합 보존·일괄 null 금지. V223-34·IND223-25·#102 예상 판정과 v2.2.6 판정 함수 설계 제시 | R3·R4 |
| 기대 충돌 9건 | 기대 결함 6건 교정 후보 유지(수정 0) / 정책 미결 3건 별도 | 기존 기대 원본 무수정 | R4 |

---

## 1. EXT-CI-001 — 제품115 기본 시험·CI 누락의 교정 설계 (CI 변경 금지, 설계만)

### 1.1 확인된 현황 (실측, 2026-12-27)

| # | 관찰 | 근거 |
|---:|---|---|
| 1 | 제품 저장소 `/workspace/dart`(HEAD `2d06f523…`) `artifacts/api-server/test/`에는 `.test.mjs` 195개뿐, D-03 시험 파일 **0개**(`.ts` 3파일·D-03 `.mjs` 2파일 모두 미추적 — 격리 트리 `patched/test`에만 존재) | `ls`, `git ls-files` |
| 2 | v2.2.5 격리 트리 `test/*.test.mjs` = 198개(제품 195 + D-03 `d03-discount-contract`·`d03-v2`·`d03-v21`), 그중 `.ts` 3파일(115건)은 글롭 밖 | `patched/test` |
| 3 | api-server `package.json` `test` 스크립트: `node --experimental-strip-types --test test/*.test.mjs` → **`.ts` 미포함**(셸 글롭이 `.mjs`만 확장) | `artifacts/api-server/package.json` |
| 4 | `tests/gate-files.txt` 176행 전부 `test/*.mjs`, `d03` 0건 | `grep -c d03` = 0 |
| 5 | `artifacts/api-server/scripts/test-gate.mjs`는 `gate-files.txt`만 실행(`--experimental-strip-types` 사용 — `.ts` 실행 자체는 기술적으로 가능) | `test-gate.mjs` |
| 6 | `.github/workflows/ci.yml` 단계: check-no-plan-files, check-test-protection, check-golden-recapture, check-memory-index, check-codegen-sync, ast-grep, typecheck, dart-admin test, build, golden render, reset schema, **test-gate** — `pnpm test`(`test/*.test.mjs`)는 CI에 없음 | `ci.yml` |
| 7 | `deploy-oracle.yml`은 `workflow_run`으로 CI `success` 커밋만 배포(테스트 중복 실행 없음) → **배포 게이트 = CI** | `deploy-oracle.yml` L20~25·L66~69 |
| 8 | `scripts/check-test-protection.mjs`: 보호 정규식 `/^artifacts\/api-server\/test\/[^/]*\.test\.mjs$/` — **`.ts` 시험과 `test/` 하위 비시험 파일은 보호 대상 밖**. `gate-files.txt`는 행 삭제만 차단(행 추가는 허용) | `check-test-protection.mjs` |
| 9 | `scripts/test-with-db.mjs`·`pnpm verify`(verify-all.mjs)도 같은 gate-files 또는 `*.test.mjs`만 실행 | 각 파일 |
| 10 | 제품115 실행 실적: 111 PASS / 4 FAIL(#70·#102·#114·#115 — 전부 기대 충돌) | 기존 `results/product115-v225.log` |

**구조 원인**: 시험 **존재·등록·보호**가 서로 다른 세 목록(파일 시스템 글롭 / `gate-files.txt` / `check-test-protection` 정규식)으로 갈라져 있고, "실행돼야 하는 구조 회귀 시험"의 단일 선언이 없다. 그래서 `.ts` 3파일이 기본 시험에 안 들어가고, 들어가더라도 보호·기준선 검증이 없다.

### 1.2 교정 설계 (v8.16 §4.1 권고 6항 대응, 최소 충분 변경)

**공통 원칙**: 미결 기대(현재 4 FAIL)를 그대로 CI에 넣어 정상 제품을 차단하거나, 실패를 허용해 게이트를 무력화하지 않는다. 정확성 계약 확정 후 CI 반영(별도 승인)하고, 그 전까지 **선언·검증 장치의 설계·추가**만 한다.

| 축 | 설계 | 대상(설계안, 신규·변경 후보) |
|---|---|---|
| A. 명시적 등록 | 구조 회귀시험의 단일 선언 파일(예: `tests/d03-structural-tests.txt` 또는 기존 `gate-files.txt`에 D-03 묶음 추가) — 규칙 유도(파일명 패턴 `test/d03-*.test.{ts,mjs}`)를 기준으로 선언과 실제 파일 집합 일치를 검사. `.ts`도 실행 목록에 포함 | `tests/gate-files.txt`(추가만) 또는 신규 선언 파일 |
| B. 누락 시 실패 | 정적 검사 스크립트(신규, CI의 DB 없는 `Check …` 단계): ① 선언된 필수 시험 파일 존재·비어 있지 않음 ② 글롭/러너가 그 파일을 실제로 집는지 ③ `gate-files.txt`·`verify-all`·`test-gate`·`pnpm test`의 실행 집합이 선언을 포함하는지. 누락·불일치 → exit 1 | 신규 `scripts/check-required-tests.mjs`(기존 check-* 5종과 같은 무DB 정적 검사 규약) |
| C. 실행 개수·ID 집합 기준선 | 시험 파일별 시험명 목록(또는 개수) 기준선 JSON을 고정하고, 실행 후 개수·ID 집합이 기준선과 다르면 실패. 시험 삭제·이름 변경·조건부 skip으로 빠지는 것을 차단(스킵은 통과로 세지 않음) | 신규 `tests/test-baselines/*.json` + 러너 후처리(설계) |
| D. 기대 충돌·정책 미결의 독립 표시 | 러너가 `PASS / FAIL / EXPECTED-CONFLICT / POLICY-PENDING / INVALID`를 구분 보고. `EXPECTED-CONFLICT`는 원장(파일·시험명·사유·승인일)과 **정확히 일치할 때만** 차단 면제, 원장에 없으면 FAIL, 원장에 있는데 통과로 바뀌면 게이트가 변경을 알림. 테스트 ID·공시·금액을 코드에 하드코딩하지 않고 원장 데이터로 둔다 | 신규 원장(예: `tests/expected-conflicts.json`) + 러너(설계) |
| E. 기본 시험 ↔ 배포 게이트 연결 | ① `check-required-tests.mjs`가 ci.yml·deploy-oracle.yml의 실행 명령이 선언된 게이트를 부르는지 확인(배포는 CI success만 받으므로 CI 연결이 곧 배포 게이트) ② `pnpm test`(api-server) 글롭에 `.ts` 포함 또는 별도 `test:structural` 스크립트로 분리하되 `pnpm verify`·CI 중 최소 한 곳과 연결. CI 단계 순서는 build → gate(기존) 유지 | `package.json` 스크립트, `ci.yml`(후속 승인) |
| F. 삭제·미등록 방지 | `check-test-protection.mjs` 정규식 확장: `[^/]*\.test\.(mjs|ts)$`. 선언 파일·기준선 JSON 행/ID 삭제 차단(추가만 허용). 시험 파일에서 `test(` 제거·`skip`·`todo` 전환은 ID 집합 감소로 C가 잡음 | `scripts/check-test-protection.mjs`(후속 승인) |

**단계(순서 고정)**:
- **P0(이번 부록 — 설계만, 코드·CI 변경 0)**: A~F 설계·대상 파일·검사 규칙 확정(위 표).
- **P1(정확성 계약·기대 충돌 승인 후, 별도 승인)**: A·B·F 정적 장치 + `.ts` 3파일 등록. 미결 기대는 D 원장으로 `EXPECTED-CONFLICT` 표시.
- **P2**: C 기준선 JSON 고정, `pnpm test`/`pnpm verify`/CI 연결(E).

**비변경 대상**: `v2.2.5` 제품 소스·기존 시험 3파일 내용·기대값·`gate-files.txt` 기존 176행·기존 CI 단계 순서. **금지**: 특정 시험 ID/공시/금액 하드코딩(원장·기준선은 데이터, 코드는 규칙만).

---

## 2. EXT-V225-16A — `exactIssuanceName`의 정확 원문명 vs 표시용 일반명 폴백 계약 분리

### 2.1 실제 코드 경로 (v2.2.5 동결 소스)

`structured-context.ts` `exactIssuanceName` (L188~199):

| 순위 | 조건 | 산출 | 성질 |
|---:|---|---|---|
| 1 | `resolvedRoundDigits && tableKind` | `제{N}회 {tableKind(회차 제거)}` | 표(`사채의 종류`행) 정확 종류 |
| 2 | `currentBodyBondName` (본문 정규식 첫 매치, 회차 일치 시) | 본문 원문 명칭 그대로(공백·개행 미정규화) | 원문 명칭(단, **첫 매치 1건**) |
| 3 | `issueRound && bondFullKind` | `제{N}회 {bondFullKind}` | 종류 있음 |
| 4 | `issueRound && bondType` (ACODE `PL_KND`) | `제{N}회 {bondType}` | 코드 종류 |
| 5 | `issueRound`만 | `제{N}회 사채` | **일반명 폴백(종류 정보 없음)** |

추가로 align 단계에 **별도의 일반명 생성·덮어쓰기 2곳**:
- `structured-align.ts` L401~404 `coverBondMatch`: 표지 `모집 또는 매출 증권의 종류 및 수`에서 `제N회 (수식어)*(전환|신주인수권부|교환)사채`만 캡처 → `제N회 전환사채` 등으로 **수식어(무기명식·이권부·무보증·사모·공모) 탈락** + 상세 회차(`317-1`)의 `-1` 소실(`제\s*(\d+)\s*회`).
- `structured-align.ts` L637 `stripTermsOfNonConvertibleBonds`: 비전환 사채에서 명칭에 전환/신주인수권/교환사채가 있으면 `제{N}회 사채`로 되돌림(제한적 경로).

### 2.2 `20201014000275` 실측 재확인 (동결 dist 읽기 전용 프로브, 2026-12-27)

| 관측 | 값 |
|---|---|
| v225 `issueRound` / `exactIssuanceName` | `3회` / **`제3회 사채`** |
| 본문 정규식 첫 매치 | **`제1회 무기명식 전환사채`** (오프셋 36,799 — 과거 미상환사채 현황 표). 상위 6매치도 전부 과거 회차(제1회·제4회·제5회·제6회 등) |
| 회차 불일치 판정 | 첫 매치 회차 `1` ≠ 문서 회차 `3` → `bodyBondNameRejected=true` → `currentBodyBondName=null` → 최종 폴백 `제3회 사채` |
| 원문에 현행 정확 명칭 존재? | **예** — 표지·인수 「제 3 회 무보증 전환사채」, 공모개요 「제3 회 무기명식 이권부 무보증 전환사채」 |
| 대조군 `20200924000435`(미변경) | 첫 매치가 현행 `제3 회 무기명식 이권부 무보증 전환사채` → `exactIssuanceName` = **`"제3\n회\n무기명식 이권부 무보증 전환사채"`**(원문 개행 그대로) |

→ 원인은 "종류를 못 찾았다"가 아니라 **본문 명칭 후보를 first-match 1건만 보고 과거 회차 매치를 먼저 집는 것** + 폴백 5순위가 정보 없는 일반명인 것 + 공백 미정규화.

### 2.3 소비처 — 정확 명칭이 표시 전용이 아님 (정리 기준)

| 소비처 | 무엇을 하나 | "정확"이 필요한가 |
|---|---|---|
| `dart-client.ts` L426 `resolveAdjustmentCategory` → `reclassifyAdjustmentCategory` | 명칭의 종류 토큰(전환사채/신주인수권/교환사채)으로 BW→CB 등 **분류 교정** | 종류가 없으면(null) 교정 불가 — 일반명 폴백은 안전한 미교정 |
| `service.ts` L2845·L5046 `roundNumber(exactIssuanceName)` | 회차 파싱·미상환 명칭·표 명칭 생성 | 회차만 필요(폴백으로 충분) |
| `service.ts` L5063 `baseName` | `제N회` 제거한 계열명 | 종류 토큰이 있어야 유용 |
| `service.ts` L5579 `correctBondRates` / L5582 `usableIssuanceName` | 사채 여부 판정·이름 사용가능성 | "사채" 포함이면 통과(폴백 가능) |
| `extracted-integrity.ts` L276~278, L307~310 | 주식 공시에 사채명 오염 검사 / 다회차 조정 회차 불일치 검사 | 회차·종류 검사 |
| 화면·텔레그램 표시 (`exactIssuanceName` 공개 필드) | 사용자 표시 | 정확 원문명 표시 의도 |

### 2.4 계약 분리 설계

**계약 질문 확정 전제**: `exactIssuanceName`의 계약은 "**원문이 밝힌 현재 사건 대상 증권의 정확 명칭**(수식어 포함)"으로 고정하고, 일반명 폴백(`제N회 사채`)은 **정확 명칭 근거가 없을 때의 표시용 최소 대체**로 표기상 구분한다(별도 공개 필드 추가는 공개 계약 변경 — 승인 대상, 지금은 내부 표지).

| 구분 | 규칙(설계안) |
|---|---|
| 정확 원문명 후보 수집 | **현재 사건 구역**(attribution 스코프) 안에서, 현재 회차(상세 회차 포함)·상위 회차와 정합하는 명칭 후보 **전부** 수집(첫 매치 금지). 표(`사채의 종류`/`사채 종목`/`회차`행), 표지 `모집 또는 매출 증권의 종류 및 수`, 공모개요 `사채 종목` 행을 후보원으로 둔다 |
| 정규화 | 연속 공백·개행을 1공백으로 접음(대조군의 `\n` 제거 — 표시·비교 오염 방지). 단 `제3 회` ↔ `제3회` 공백 차이는 회차 표기 정규화에서 흡수 |
| 선택 규칙 | 후보가 하나면 그 값(수식어 그대로). 복수면 (1) 현재 회차·상세 회차 정합 (2) 증권 종류 1종으로 수렴 (3) 그래도 갈리면 **경합** → 정확명 미확정(폴백 일반명 + 내부 `exactNameStatus="conflict"`) |
| 일반명 폴백 | 정확 후보가 없을 때만: `제{N}회 {종류}`(종류 근거가 있을 때) → 없으면 `제{N}회 사채`. 일반명 폴백일 때는 종류 기반 업무 판정(`reclassifyAdjustmentCategory` 등)의 근거로 쓰지 않고, **표시용으로만** 쓴다(현재 동작상 종류 토큰 없는 `사채`는 이미 교정 불가 — 계약으로 명문화) |
| 수식어 보존 | `무기명식·기명식·이권부·무이권부·무보증·보증·사모·공모`는 정확명의 일부다 — align L401 `coverBondMatch`가 버리는 수식어를 캡처하거나, **이 덮어쓰기를 없애고 컨텍스트 단일 권위로 통합**(권장: 후자 — 이중 생성원 제거) |
| 상세 회차 | `제317-1회` 같은 상세 회차의 `-1`을 보존(현재 align 표지 정규식이 상위로 접음) — EXT-V225-20과 같은 원인 |
| 내부 상태(공개 아님) | `exactIssuanceNameStatus: "exact" | "generic-fallback" | "conflict" | "absent"`, `exactIssuanceNameEvidenceIds[]` (v8.16 §8.3 `SecurityIdentity` 축과 동일 방향) |

**비변경**: 공개 필드 이름·타입(`structured.exactIssuanceName: string | null`) 유지. 정확명 계약 채택·일반명 폴백 허용 여부는 **업무 계약 확정(승인 대상)** — 이 부록은 어느 계약에서도 깨지는 지점(과거 first-match·수식어 절단·개행)을 설계로 제거하는 것이 핵심.

---

## 3. EXT-V225-16B — 31필드 정확성·버전 전이 분리 판정 (1건=1행)

- 기준: `results/cohort33-diff-v224-v225.json` (sha `1c7b5029…`, 11문서/31필드) · `cohort33-v225.jsonl`(sha `8f6dfcec…`) · `cohort33-v224-full.jsonl`(sha `408fd34a…`) · 원문 대조 `02-cohort31-and-conflicts9.md` §1.
- **15개 후보 별도 재판정(2026-12-27)**: 11문서 원문 zip 재확인 — 자기사채·만기 전 취득·취득/매도/처분 대상 사채 키워드 **전 문서 0건**. `20250908000204`·`20260916000455`의 v225 취득 객체 비신원 필드(`initialIssueAmount` 300억/200억, `acquisitionDate` "출자 목적"/"출자목적")도 원문 「타법인 주식 보유 현황」 표 머리글(최초취득일자/출자 목적/최초취득금액)에서 온 오귀속으로 자기사채 취득 사건이 아님 → **v224 null이 올바른 상태**였다.
- 축 정의(JSON `verdictSchema`): `previousCorrectness`·`currentCorrectness` ∈ {correct, incorrect, unknown}; `transition` ∈ {fixed, regressed, still-incorrect, unchanged, unverified}; `defectType` ∈ {misattribution, information-loss, unsupported-generation, none, unknown}.

### 3.1 31행 (1건=1행)

| # | 접수번호 | 필드 | v224 | v225 | prev | curr | transition | defectType | 집단 |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | 20201014000275 | `issueRound` | null | 3회 | incorrect | correct | **fixed** | none | 최상위 정상 교정 |
| 2 | 20201014000275 | `exactIssuanceName` | null | 제3회 사채 | incorrect | **unknown** | **unverified** | information-loss | 최상위 조건부(16A) |
| 3 | 20201014000275 | `treasuryBondAcquisition.issueRound` | null | 3회 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 4 | 20201014000275 | `treasuryBondAcquisition.bondName` | null | 제3회 사채 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 5 | 20201014000275 | `treasuryBondSale.bondName` | 제1회 무기명식 전환사채 | 제3회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 6 | 20250714000377 | `treasuryBondAcquisition.issueRound` | null | 11회 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 7 | 20250714000377 | `treasuryBondAcquisition.bondName` | null | 제11회 사채 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 8 | 20250714000377 | `treasuryBondSale.bondName` | 제8회 사모 무기명식 무보증 전환사채 | 제11회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 9 | 20250718000540 | `treasuryBondAcquisition.issueRound` | null | 11회 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 10 | 20250718000540 | `treasuryBondAcquisition.bondName` | null | 제11회 사채 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 11 | 20250718000540 | `treasuryBondSale.bondName` | 제8회 사모 무기명식 무보증 전환사채 | 제11회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 12 | 20250908000204 | `treasuryBondAcquisition.issueRound` | null | 154회 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 13 | 20250908000204 | `treasuryBondAcquisition.bondName` | 제 153회 전환사채 | 제154회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 14 | 20250908000204 | `treasuryBondSale.bondName` | 제 153회 전환사채 | 제154회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 15 | 20251124000234 | `treasuryBondAcquisition.issueRound` | null | 317회 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 16 | 20251124000234 | `treasuryBondAcquisition.bondName` | 제1회 무기명식 무보증 교환사채 | 제317회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 17 | 20251127001280 | `treasuryBondAcquisition.issueRound` | null | 317회 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 18 | 20251127001280 | `treasuryBondAcquisition.bondName` | 제1회 무기명식 무보증 교환사채 | 제317회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 19 | 20260130000664 | `treasuryBondAcquisition.issueRound` | null | 12회 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 20 | 20260130000664 | `treasuryBondAcquisition.bondName` | 제8회 사모 무기명식 무보증 전환사채 | 제12회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 21 | 20260130000664 | `treasuryBondSale.bondName` | 제8회 사모 무기명식 무보증 전환사채 | 제12회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 22 | 20260205000556 | `treasuryBondAcquisition.issueRound` | null | 12회 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 23 | 20260205000556 | `treasuryBondAcquisition.bondName` | null | 제12회 사채 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 24 | 20260205000556 | `treasuryBondSale.bondName` | 제8회 사모 무기명식 무보증 전환사채 | 제12회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 25 | 20260916000455 | `treasuryBondAcquisition.issueRound` | null | 155회 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 26 | 20260916000455 | `treasuryBondAcquisition.bondName` | 제153회 전환사채 | 제155회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 27 | 20260916000455 | `treasuryBondSale.bondName` | 제153회 전환사채 | 제155회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 28 | 20261201000380 | `treasuryBondAcquisition.issueRound` | null | 320회 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 29 | 20261201000380 | `treasuryBondAcquisition.bondName` | 제1회 무기명식 무보증 사모 전환사채 | 제320회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |
| 30 | 20261207000311 | `treasuryBondAcquisition.issueRound` | null | 320회 | correct | incorrect | **regressed** | misattribution | null→신규 하위 |
| 31 | 20261207000311 | `treasuryBondAcquisition.bondName` | 제1회 무기명식 무보증 사모 전환사채 | 제320회 사채 | incorrect | incorrect | still-incorrect | misattribution | 기존 오귀속→다른 오귀속 |

### 3.2 집계와 v8.16 보완

| 축 | 값 |
|---|---|
| 전이 | fixed 1 · unverified 1 · **regressed 15** · still-incorrect 14 |
| 현재 정확성 | correct 1 · unknown 1 · incorrect 29 |
| 결함 유형 | none 1 · information-loss 1(조건부) · misattribution 29 (그중 `secondaryDefects: unsupported-generation` 15 = 회귀 15) |
| 제출 분류 대조 | 제출 "정상 교정 2 / 오귀속 29 / 회귀 0"을 대체하지 않음. **#2는 16A 계약 확정 전 unknown**, "회귀 0"은 전이 축에서 보면 **regressed 15건을 포함**한다 — 회귀와 오귀속은 배타 항목이 아니다 |

---

## 4. EXT-V225-17 — 대상자 전체 삭제 규칙의 공통 원인 · 행 단위 보존 · 최소 변경 설계

### 4.1 전수 확인 — 동일 계열 규칙이 **3계층**에 중복 (v8.16 §6.2의 2곳 + 1곳 추가)

| 계층 | 위치 | 조건 | 결과/상태 | 비고 |
|---|---|---|---|---|
| ① 표 추출 | `structured-readers.ts` L1189~1208 (`recipientTableMismatch`) | 금액 있는 행 **≥3** ∧ (`sum < defaultAmount*0.01` ∨ `sum > defaultAmount*3`), `defaultAmount` = `rightsIssueFundingAmount ?? bondFundingAmount ?? generalFundingAmount`(원 후보), ≥1억 | `recipients.length=0; subscribers.length=0` → `rejected:true` | 머리글 라벨 행 존재 시에도 거부 |
| ② 조달금액 확정 | `structured-fields/funding.ts` L1145~1158 | 금액 있는 행 **≥3** ∧ (`sum < resolvedFundingAmount*0.01` ∨ `> *3`), 분모 = `resolvedFundingAmount`(정정·환율·후보 선택 후 확정값) | 배열 비움 + **`recipientAllocationConflict=true`**(내부만) | `recipientTableRejected`는 건드리지 않음 |
| ③ 저장 직전 | `extracted-store-guards.ts` L51~84 `sanitizeRecipients`(REPO HEAD와 동일 파일, v2.2.5 diff 밖) → `extracted-finalize.ts` L58 | 대상자 **≥2** ∧ 전 행 금액 존재 ∧ (`sum < funding*0.01` ∨ `> *3`), 부분기재 서식 예외, 라벨 제거 후 0행이면 거부 | 배열 비움 + `recipientTableRejected=true` | 라벨 필터도 여기서 수행 |
| (별개 규칙) | `structured-fields/recipients.ts` L50~55 | 주주우선공모·일반공모·소액공모 | 배열 비움 + `rejected=true` | 합계 규칙 아님 — 표 대신 시장(대상자별 금액 없음) 판정, 유지 대상 |

**공통 원인 (L1~L4)**:
- L1 현상: 동일 배정표 복제 1~3회 → 행 중복 유지(3회는 합계 12B=3× 경계라 미거부), 4회 → 전체 삭제. 정상 2+오염 1(합계 >3배 또는 <1%) → 정상 2까지 전부 삭제. 동일 투자자 별도 배정 2행은 보존.
- L2 직접 원인: "표가 어긋나면 **배열 전체를 비운다**"는 전표 단위 거부가 추출 3계층에 각각 구현되어 있고, 판정 누적(누가·왜) 없이 결과 배열만 남긴다.
- L3 구조 원인: 행 단위 근거(행별 명시금액·동일 사실 중복 관계·오염 사유)의 판정 객체가 없고, 충돌 상태가 ②에서 비공개 변수(EXT-18)로 끊긴다. 3개 술어가 제각각(≥3 vs ≥2, allPresent, 부분기재 예외, 분모 상이)이어서 계층마다 다른 문서가 거부된다.
- L4 통제 실패: 판정 결과를 공개·저장 관측(감사)으로 남기는 계약이 없고, `recipientTableRejected` 하나만 남아 "왜 비었는지"를 구분할 수 없다.

### 4.2 최소 변경 설계 (v8.16 §6.2 흐름 그대로)

```text
원문 후보 수집(표·행) → 행별 근거 판정(명시 금액·수량, 라벨/머리글 오염)
      → 동일 사실 복제 관계 판정(표 블록 정규화 해시 + 이름·수량·금액 일치)
      → 금액 충돌·합계 경합 판정(분모 = 확정 조달금액 단일)
      → 판정 객체 1개 생성 {rows[], tableVerdict, conflict} — 3계층 공용
      → 유효 행만 공개(행 단위 제외), 경합 상태는 하류 전달
```

| 설계 항목 | 내용 |
|---|---|
| 단일 판정 함수 | `parse/`에 순수 판정 모듈(설계명 예: `recipient-allocation-verdict.ts`): 입력 = 후보 행[], 확정 조달금액, 표 메타. 출력 = `{rows: [{index, verdict:"valid"|"duplicate"|"contaminated"|"conflict", reason, evidence}], tableVerdict:"valid"|"duplicate-table"|"partial-conflict"|"conflict", conflict:boolean}`. **≥N·분모·임계값은 기존 상수 위치에서 주입**(하드코딩 금지) |
| 3계층 소비 변경 | readers ①·funding ②·store guard ③의 배열 전체 비우기 삭제를 **이 판정 결과 소비**로 교체. 같은 판정을 두 번 실행하지 않는다(후처리 우회 제거). store guard는 파싱이 없는 경로(레거시 재파싱·복원) 전용으로만 남김 — 같은 함수 사용 |
| 행 단위 보존 | 오염(라벨·머리글·다른 표) 행만 제외, 정상 행은 금액·수량·근거를 그대로 보존. 복제표(동일 사실)는 **행 복제가 아니라 동일 사실로 통합**(대표 1행 + 근거 목록), 다른 배정(같은 이름·같은 금액이라도 별도 지정 근거)은 보존 |
| 경합 전달 | 합계가 어느 분모에도 안 맞으면 "표 전체 삭제"가 아니라 `tableVerdict="conflict"`로 남겨 하류가 해석(EXT-18). **일괄 `null`·일괄 `[]` 금지** |
| 정상 대조군(필수) | 동일 표 1회=정상 / 2~4회 복제=대표 1행+근거(중복 0) / 동일 투자자 별도 배정 2행=보존 / 정상 2+오염 1=정상 2 보존·오염 1 제외(상한·하한 양방) / 원래 대상자 없음=`[]` ∧ conflict=false — "원래 없음"과 "경합"이 구분돼야 함 |
| 비변경·정책 | 공개 `structured` 스키마(필드 추가)는 별도 승인. 공모(시장) 판정(recipients.ts)은 이 규칙과 무관하게 유지. 임계값(1%·3배·≥3행)의 업무 승인 수치는 EXT-V225-06A 정책 미결 그대로 |

---

## 5. EXT-V225-18 — `recipientAllocationConflict` 실제 소비처 전수 조사

### 5.1 전수 grep 결과 (v2.2.5 동결 소스, `patched/src` 전체)

| 검색어 | 파일:줄 | 성격 |
|---|---|---|
| `recipientAllocationConflict` | `structured-fields/funding.ts` L1145 · L1153 · L1206 | **선언·설정·반환 3곳뿐** — 그 외 0 |
| 전달 경로 | `structured-extractors.ts` L83 `Object.assign(state, extractor(state))` | 반환 객체 전체가 `state`에 합쳐져 `state.recipientAllocationConflict`로만 존재 |
| 조립 | `structured-assemble.ts` — `recipientAllocationConflict` 미구조분해(0), `recipientTableRejected` L59·L307만 전달 | ✗ 미전달 |
| 정렬 | `structured-align.ts` — 참조 0(decisions는 conversionPrice/conversionShares/funding 3종만) | ✗ 미전달 |
| 공개 타입 | `dart-client.ts` `FetchedReportDocument["structured"]` — 필드 없음 | ✗ 공개 안 됨 |
| 저장·파생 | `extracted-field-policy.ts`·`types.ts`·`service.ts`·`extracted-store-guards.ts` — 참조 0 | ✗ |
| API·웹·요약·발송 | `routes/admin/*`, `renderers/*`, 텔레그램 렌더 — 참조 0 | ✗ |
| 디버그·감사 | `DART_PARSE_DEBUG`(align L102~)는 form/funding/shares/price/issuePrice만 출력 | ✗ |

### 5.2 계층별 지도

| 단계 | 전달 여부 | 비고 |
|---|---|---|
| 상류 판정 생성 | ✓ | funding.ts L1145~1158 |
| 조립 판정 전달 | ✗ | 판정 결과가 `structured` 어디에도 없음 |
| 정렬 상태 보존 | ✗ | 전달 자체 없음 |
| 저장·파생 전 최종 소비 | ✗ | `recipientTableRejected`만 소비(service L6862~6865, store guard) |
| 디버그·감사 관측 | ✗ | |
| API·웹·요약·발송 해석 | ✗ | 화면에는 빈 배열만 |

### 5.3 함께 확인된 구조 사실

- 실측 프로브(기존 `03` §3.2): 4회 복제·정상2+오염1(고·저) 케이스에서 `recipientTableRejected=true` — 이는 **① readers 판정이 먼저 거부**한 결과다. ② funding 분기가 단독 발동하면 `recipientTableRejected`가 false로 남아 `[]`가 "원래 대상자 없음"과 구분 불가다.
- ② 단독 발동 가능성: 분모가 `resolvedFundingAmount`(정정 재결합 L1135·후보 선택 L750)이고 ①의 분모는 원 후보(`rightsIssueFundingAmount ?? bondFundingAmount ?? generalFundingAmount`, readers.ts L36)라 **구조적으로는 달라질 수 있다**(정정·후보 출처 차이). 다만 기존 프로브·증거에는 ② 단독 발동 사례가 없다 → **미확인 잔여**(차기 확인 후보).
- 재파싱 복원 차단(service L6862)도 `recipientTableRejected`만 보므로 ② 단독 발동 시 옛 목록이 되살아날 수 있다.

### 5.4 설계 방향 (공개 계약 무단 변경 금지)

1. EXT-17의 단일 판정 객체가 `conflict`를 만들면 **같은 결과를 `recipientTableRejected`(표 거부)와 구분되는 내부 상태**(예: `recipientAllocationConflict`를 `state`에서 `structured` 내부 진단으로 상류→하류 한 줄로 연결)로 전달하고, 조립·정렬이 소비하게 한다.
2. 하류 최소 소비: ① 재파싱 복원 차단(`recipientTableRejected` ∨ conflict) ② 감사·진단(`invariants`·파싱 로그 — 공개 스키마 변경 아님) ③ 렌더러의 "대상자 없음" 문구와 구분되는 "경합" 표시는 **공개 필드 추가 승인 후**.
3. "원래 없음(`[]`, conflict=false)" vs "경합(`[]`, conflict=true)"이 최소한 내부·감사 경로에서 구분되게 한다.

---

## 6. EXT-V225-19 — `makeDecision` 호출자와 별도 `fundingDecision` 구조의 확정 근거 계약 대조

### 6.1 `makeDecision` 호출자 전수 (8개 전부 `conversion.ts`)

| # | 줄 | 필드 | 상태 인자 | traces | 비고(확정 계약) |
|---:|---|---|---|---|---|
| 1 | L323 | `conversionPriceDecision` | `priceStatus==="absent" && resolvedConversionPrice!==null ? "resolved" : priceStatus` | `priceTraces`(ACODE·정정·조정가·열형·표·평문) | resolved 시 값≠null + 해당 값 trace 다수 경로 push(L132·166·180·267·295·301·311) |
| 2 | L422 | `conversionSharesDecision` | `not-applicable`(rights-issue) | [] | |
| 3 | L425 | " | `not-applicable`(stock-prospectus) | shareTraces | |
| 4 | L428 | " | `undetermined`(terms-undetermined) | shareTraces | |
| 5 | L435 | " | `resolved` | shareTraces | **trace 0건 가능**: `distinct.length===0 → return primaryConvertibleShares`(L418) 폴백이면 trace 없이 값 비null → `eligibleTraces=[]`, source/reason `convertible-shares-fallback` → 근거 없는 resolved |
| 6 | L440 | " | `conflict` | shareTraces | |
| 7 | L443 | " | `excluded` | shareTraces | |
| 8 | L445 | " | `absent` | shareTraces | |

`structured-decisions.ts` 실코드: ① `resolved && value===null → undetermined`만 강등 ② `eligible = traces.filter(eligibility==="eligible" && value===value)` ③ `evidenceIds = eligible 있으면 eligible, 없으면 **전체 traces**` ④ `eventId/securityId`는 `ctx` 값만 — trace의 eventId/securityId·eligibility 교차검증 없음 ⑤ `decisionContext(null,null)` → `"current-event"`/`"current-security"` 고정(EXT-V225-02와 동일 지점 — 컨텍스트 미해결). `resolvedValue`·`mayRefineDecision`는 정의만 있고 소비처 0(전수 grep).

기존 프로브(`03` §5.3): P2(빈 traces)·P3(제외만)·P4(값 불일치)·P5(타 사건)·P6(경합 5,000·8,000)·P8(적격+미확정)·P9(빈 ctx) 모두 resolved 유지, P7(null)·P10(conflict)만 방어.

### 6.2 `fundingDecision` (별도 구조)

- 정의 `funding.ts` L1202~1205: **평문 `{ status, reason }`** — `value`(별도 `resolvedFundingAmount`)·`traces`·`evidenceIds`·`eventId`·`securityId`·`source` 없음.
- status 산식: `resolvedFundingAmount!==null → "resolved"` / `bondDealKind → "not-applicable"` / `bondCandidateExcluded → "excluded"` / `bondCandidateConflict → "conflict"` / 그 외 `"absent"`. **근거·적격·사건 귀속 검증 없이 값 존재만으로 resolved**.
- 소비 2곳: `structured-assemble.ts` L144~150(`conflict|excluded|undetermined → fundingAmount null`), `structured-align.ts` L170 `blocksRefinement`(L179·L317 — 미확정·경합·제외면 재정렬 금지). `dart-client.ts` L1881로 `decisions.funding` 전달(타입은 `FieldDecision<unknown> | {status, reason}` — 구조 불일치를 타입이 허용).

### 6.3 계약 대조표

| 항목 | `FieldDecision`(makeDecision) | `fundingDecision` | 판정 |
|---|---|---|---|
| 상태 어휘 | 6상태(resolved/absent/not-applicable/excluded/undetermined/conflict) | 같은 5+1 어휘(문자열) | 어휘만 같음 |
| 값·근거 | value·evidenceIds·traces(출처·역할·적격·사건·증권·사유) | value 없음·근거 없음 | **불일치** |
| 사건·증권 귀속 | ctx(기본 고정값 — 검증은 안 함) | 없음 | 불일치·둘 다 미검증 |
| resolved 최소 불변식 | null 금지(강등) / **적격 일치 근거 0개 허용** | null이면 resolved 아님(값 존재=resolved) / **적격·귀속 무검증** | 둘 다 "적격 근거 필수" 미강제 |
| 하류 소비 가드 | assemble L156(주식수)·L543(전환가) + align blocksRefinement | assemble L144 + align blocksRefinement | 동일 패턴, funding만 타입 별칭 |

**공통 원인**: 공통 판정 타입의 존재 ≠ 모든 금융 업무 판정이 같은 계약을 강제(v8.16 §7.2). 판정 2종(가격·수량: FieldDecision, 조달금액: 평문)이 서로 다른 생성기·다른 근거 구조로 같은 하류 소비 규약(`status==="resolved"`만 소비)을 공유한다.

### 6.4 설계 방향

| 계층 | 설계(최소) |
|---|---|
| 업무별 판정 | 가격·수량·조달금액·대상자·증권 신원 각 리졸버가 후보·적격·역할 판정(UNIQUE 업무 의미는 리졸버 소유) |
| 공통 확정 적합성 검증 | 판정 생성 **단일 경계**에서 최소 불변식 강제: ① resolved ⇒ value≠null ② resolved ⇒ **같은 값·같은 사건·같은 증권의 eligible trace ≥1**(명시·파생 계보 표지 포함) ③ 경합 해소 근거(정정·우선순위 trace) 없이 다른 적격 값 존재 ⇒ conflict ④ P8 정상 대조군 허용: eligible 동일값 존재 + undetermined 동일값 병존 ⇒ resolved 유지(제외 trace만으로 차단 금지) |
| fundingDecision 정렬 | 평문 객체를 공통 `FieldDecision` 계약(최소 status·value·reason·evidenceIds·ctx·traces)으로 변환·채움 — 공개 계약은 불변(내부 타입) |
| 호출자 435 | trace 0건 resolved 경로(폴백 L418)에 파생 계보 trace를 push하거나, 계보 없으면 `undetermined`로 강등 |
| 정책 미결 | P6(적격 5,000·8,000 경합) 해소 근거 계약·P9 고정 eventId(EXT-V225-02 연동)는 별도 정책 — 영향 없는 ①~④·funding 정렬은 선행 가능 |

---

## 7. EXT-V225-20 — 내부 `detailedRoundKey` ↔ 표시용 `issueRoundLabel` 소비처 지도 · 표시 축약값 역사용 지점 전수

### 7.1 정의·생산

| 식별자 | 위치 | 동작 |
|---|---|---|
| `issueRoundLabel(value)` | `guards.ts` L195~219 | 회차 문자열에서 `제?(\d{1,6}(-\d{1,3}){0,2})회` 캡처. **`-` 포함 시 상위만 반환**(`317-2`→`317회`) — `2026-1-1` 연도형만 표기 유지. 다회차(`5,6회`) null |
| `resolveIssueRound` | `guards.ts` L225~248 | 우선순위: 제목(≤60자) > ACODE `SEQ_NO` > 표 회차 > 역순 셀 > 본문. 각 후보를 `issueRoundLabel`로 통과(L246) |
| `issueRound` (공개) | `structured-context.ts` L127 | 위 결과(상위 접힘) — 공개 계약(원장 `parseBondRound`·골든) |
| `detailedRoundKey` (내부) | `structured-context.ts` L141~156 | 후보(`cleanRoundNumber`·`cleanTableRound`·`rawTableRound`·본문·역순)에서 `(\d{1,3})-(\d{1,3})` 추출 → `상위-상세` 정규화. `issueRound`에서 뽑은 `summaryDigits`와 상위 일치하는 후보만, **정확히 1개일 때만** 채택 |
| `resolvedRoundDigits` | `structured-context.ts` L134 | `issueRound`에서 `회` 제거(상위만) |

### 7.2 소비처 지도

**`detailedRoundKey` 소비(3곳)**
| 위치 | 용도 |
|---|---|
| `structured-fields/conversion.ts` L72 | `docRound.detail` — 열형·표 행 회차 적격성 (상세 회차 보유) |
| `dart-client.ts` L1908 → L2877·L2946 → L3015 | 합병보정 행 매칭 `roundIdentity.key`(상세 일치 행만 적용) |
| `structured-context.ts` L150 (`summaryDigits`) | 상위 필터 |

**`issueRoundLabel`·`issueRound`(상위 접힘) 소비 — 표시 외 업무 판정 재유입 지점**
| # | 위치 | 무엇을 하나 | 역사용인가 |
|---:|---|---|---|
| 1 | `structured-context.ts` L134·L174~186 `bodyNameMatchesCurrentRound` | `resolvedRoundDigits`(상위 접힘) vs 본문 명칭 상세 회차 — **상세-상세 불일치 차단 분기(`nameParts>1 && currentParts>1`)가 ACODE 상세 형식에서 도달 불가** → RN02·03·04·07·08(첫 매치 채택, 순서 의존) | **예(핵심)** — `detailedRoundKey`를 쓰지 않고 표시용 상위값 사용 |
| 2 | `structured-context.ts` L196~199 `exactIssuanceName` 폴백 | `제${issueRound} …` | 예(16A 일반명 폴백) |
| 3 | `conversion.ts` L70~73 `docRound = {summary: issueRound의 숫자, detail: detailedRoundKey 상세}` | summary는 표시값, detail은 내부값 — 같은 객체에 두 축 혼재 | 부분 — summary 판정 사용 시 역사용 |
| 4 | `conversion.ts` L101 `decisionContext(issueRound, null)` | 판정 `eventId`로 **표시용 회차 문자열** 사용(상세 소실·`securityId` 고정) | **예** |
| 5 | `structured-align.ts` L63~75 `normalizeRoundConsistency` | `structured.issueRound`(상위) vs `exactIssuanceName`의 `제N회`만 비교(상세 비교 없음) — treasuryBondAcquisition만 reconcile(판매 객체는 대상 아님) | 예 |
| 6 | `structured-align.ts` L401~404 `coverBondMatch` | 표지에서 `제(\d+)회`만 캡처 → `issueRound`·`exactIssuanceName` 덮어쓰기(상세 `-1` 소실·수식어 절단) | **예** |
| 7 | 공개 `issueRound` | 원장 `parseBondRound`·골든 계약 — 공개 표시/집계 | 허용(표시 전용 계약 유지) |

`issueRoundLabel` 자체는 `resolveIssueRound`(L246) 1곳에서만 호출된다. 문제는 **그 결과(상위 접힘)로 만든 `issueRound`가 판정 함수에 다시 들어가는 것**(1·4·5·6).

### 7.3 설계 방향

- 방향 규칙: `원문 업무값 → 내부 정규화값 → 표시용 축약값` 단방향만 허용. 역방향(표시용 → 판정) 금지.
- 최소 변경 후보(v8.16 §8.3 `SecurityIdentity` 축):
  - 명칭 적격(L174~186)은 `resolvedRoundDigits` 대신 `detailedRoundKey`(있으면)로 비교하고, 상세가 없으면 상위 비교. 상세 일치라도 과거/다른 종류/다른 역할은 별도 검증.
  - `decisionContext` eventId는 표시 회차가 아니라 내부 식별자(상세 포함 식별자·추출 사건 ID)를 쓴다.
  - align L401 표지 덮어쓰기의 상세·수식어 보존(또는 컨텍스트 단일 권위로 흡수 — 16A와 동일 변경).
  - `normalizeRoundConsistency`는 상위만 보지 말고 상세 회차가 양쪽에 있으면 상세까지 대조.
  - 공개 `issueRound`는 기존 계약(`317회`) 유지 — 변경 없음.

---

## 8. EXT-V225-21 — #114·#115: 명시 대상자 금액 990억원 보존과 상위 100만주·대상자 9,900만주 충돌의 별도 판정

### 8.1 원본 입력(기존 시험 원본, `d03-v223-structural-correction.test.ts` L334~343)과 v225 실측

| 항목 | 값 |
|---|---|
| 문서 머리 | `1. 신주의 종류와 수` 보통주식 (주) **1,000,000** · `6. 신주 발행가액` 보통주식 (원) **1,000** · 문장 「모집 총액 : **100,000,000,000**」 |
| 대상자 표 | 머리글 `제3자배정 대상자 / 배정주식수(주) / 납입금액(원)` · 오염 행 `배정주식수 (주) / 1,000,000 / 1,000,000,000` · 정상 행 `가상투자조합 / 99,000,000 / 99,000,000,000` (#115는 행 순서 반전) |
| 기존 기대 | `investmentAmount 990,000,000`(shares 99,000,000) |
| v225 실측(동결 dist 프로브) | `fundingAmount 1,000,000,000` · `newShares 1,000,000` · `issuePrice 1,000` · `recipientDetails [{shares 99,000,000, investmentAmount 99,000,000,000}]` · `recipientTableRejected false` |
| 산술 | 99,000,000주 × 1,000원 = **99,000,000,000원(990억)** — 명시 금액과 산술 일치. 기대 990,000,000원은 100배 작음(v2.2.3 구현 산출 박제) |

### 8.2 분리 판정

| 층 | 판정 | 근거 |
|---|---|---|
| 행 단위 명시값 | **990억원 보존이 맞다**(시험 기대 결함 #114·#115 — 기대 결함 6건에 포함) | 원문 명시 + 발행가 1,000원과 산술 일치. 기대 수정은 업무 승인 대상(원본 불변) |
| 문서 전체 정합성 | **"정상 아님" — 별도 대조군 필요** | ① 상위 신주수 1,000,000주 vs 대상자 배정 99,000,000주 불일치(같은 범위 수량이면 상충) ② 「모집 총액 100,000,000,000」(=100,000,000주×1,000원)은 오염 행 1,000,000주 + 정상 99,000,000주 = 100,000,000주와만 맞음 ③ v225는 새로 고른 `fundingAmount 1B`(1.5배 게이트: 파생 1B ≤ 문장 100B×1.5라 문장 미채택)로 상위 신주수×발행가=1B, 대상자 99B — **한 문서 안에 1B·99B·100B 세 액수와 1M·99M·100M 세 수량**이 공존 ④ 오염 행(머리글 라벨 행)이 수량·금액 완결 값을 가짐 |

### 8.3 설계·판정 원칙(행 단위 정상값과 문서 전체 일관성 분리)

- 정상 행의 명시값 990억 보존은 **문서 전체 정상 판정이 아니다**(v8.16 §9.2).
- v2.2.6에 필요한 분리된 판정 결과(설계):
  1. `rowVerdict`: 행별 — 명시 금액·수량 보존, 오염 행 제외, 근거 ID.
  2. `documentConsistency`: 상위 신주수/발행가 ↔ 대상자 수량 합 ↔ 조달금액(채택 근거별) ↔ 문장 총액 대조 결과 `{status: "consistent" | "conflict", conflicts: [{left, right, evidence}]}`. **충돌을 `null`로 덮지 않고 상태로 남긴다**.
  3. 우선순위(상위 신주수 vs 대상자 합, 문장 총액 vs 파생 1.5배 게이트)는 **업무 정책 미결**(별도 승인).
- 기대값 교정 시에도 상위 수량↔대상자 수량 충돌 검사를 별도 대조군 시험으로 유지(하나의 복합 단언으로 합치지 않음 — 목표 단언 분리 원칙).

---

## 9. POL-D03-CORRECTION-01 — 설계 검토 (정책 미결 3건: V223-34 · IND223-25 · #102)

### 9.1 대상 입력(기존 증거 `01` §3.4~3.6, `02` §2.2)

- 같은 입력 3개 시험소: 제10회 표 두 행 `5,000원 / 2,000,000주`(100억) → `10,000원 / 1,000,000주`(100억). **명시적 정정 전·후 표기 없음**, 물리적 순서만 다름. 기존 기대는 뒤 행(10,000 / 1,000,000) 채택. v2.2.4+는 같은 회차 복수 적격 행을 경합(null)으로 처리 → v225 관측 conv null · shares null.
- 원본 입력에 별도 라벨 `전환가액 (원) 10,000`(`cbTerms("10","10,000")`)이 함께 존재.

### 9.2 정책 원칙 ↔ 설계 반영표 (v8.16 §10 8개 행 그대로)

| 상황 | 처리 원칙 | v2.2.6 설계 반영 |
|---|---|---|
| 명시적 정정 전·정후 구분 | 정정 후 조건 채택 | 정정사항 표(`correctionTableItems`)·정정 전/후 열·`(정정)` 표기 탐지 → 같은 항목·같은 회차의 before→after 결합을 **정정 관계 근거**로만 인정 |
| 변경 전후가 명확히 연결된 정정표 | 정정 후 채택 | 위와 동일 근거 ID(`correction:…`)를 후보 trace에 결합 |
| 동일 회차·동일 증권의 동일값 중복 | 동일 사실 통합 + 근거 보존 | 같은 값 행은 하나의 사실로 통합(중복 trace 제거, evidenceIds 병합) |
| 동일 회차·서로 다른 값·정정 관계 미확인 | **경합 상태 유지** | `conflict` 판정 유지(현행 v2.2.4 `lastConsistentBondRowTerms` 방향 유지) |
| 물리적으로 마지막 행 | **단독 우선 근거 금지** | 행 순서를 정렬·우선순위 키로 쓰지 않음(배열 순서 의존 시험 금지) |
| 별도 권위 있는 현재 조건 근거 존재 | **그 근거가 입증하는 필드만** 확정 | 근거의 대상 필드(price/shares) 스코프를 trace에 표기 — 한 필드 확정이 다른 필드로 번지지 않음 |
| 가격만 독립 확인 | 가격 확정 가능, 수량은 연결 근거 별도 | `{price: resolved, shares: conflict/undetermined}` 필드별 판정 |
| 서로 다른 상세 회차 귀속 | 별도 사건 처리 | `detailedRoundKey`(EXT-20) 기준 사건 분리 |

**금지**: 일괄 null 처리(근거 있는 필드까지 비움) · 물리적 위치/총액 산술 일치만으로 현재 조건 확정.

### 9.3 세 시험 예상 판정(정책 적용 시 — 기대 확정 아님, 업무 정책 승인 전제)

| 필드 | 근거 | 정책 적용 결과(예상) |
|---|---|---|
| 전환가액 | 별도 라벨 `전환가액 10,000`이 현재 조건으로 독립 확인될 수 있다면 | 10,000 확정 가능(라벨 근거가 현재 사건·회차에 귀속됨이 입증될 때) — **그 라벨이 가격·수량 연결까지 입증하는지는 별도 검토** |
| 전환가능주식수 | 정정 관계 근거 없음(두 행 동일 회차·다른 값) | 경합 유지(미확정) — 두 행의 물리적 순서로 1,000,000을 고르지 않음 |
| 통합 판정 | | "일괄 null" 아니라 **필드별** 근거에 따른 비대칭 결과가 정책의 정상 산출 — V223-34·IND223-25·#102 기대 숫자의 최종 확정은 업무 정책·기대 승인 대상(원본 불변) |

### 9.4 v2.2.6 판정 함수 설계(최소 변경)

- 대상: 같은 회차 복수 적격 행을 다루는 판정(현행 `lastConsistentBondRowTerms`, conversion.ts) — 결과 반환을 `{price, shares, status, evidence}` 필드별 판정 구조로 확장.
- 유지: 동일값 중복 통합, 다른 상세 회차 분리, 상세 회차 순서 반전 불변성.
- 비변경: 기존 시험 원본·기대값 9건(기대 결함 6건도 수정 0), 공개 계약.

---

## 10. R1~R4 공통 구조 원인 연결

| EXT | 공통 구조 원인(한 줄) | 축 | 차기 조사 후보(범위 밖 분리) |
|---|---|---|---|
| CI-001 | 시험 존재·등록·보호가 3개 목록으로 갈라져 있고 "필수 구조 시험" 단일 선언이 없음 | R4 | — |
| 16A | `exactIssuanceName` 생성원이 2층(context 5단 폴백 + align 덮어쓰기)이고 본문 후보 first-match | R1 | align `stripTermsOfNonConvertibleBonds` 명칭 축약 일반 정책 |
| 16B | 정확성·전이·결함 유형이 한 축으로 집계돼 회귀가 오귀속에 묻힘 | R1 | — |
| 17 | 전표 단위 "배열 전체 삭제" 규칙이 3계층에 술어를 달리해 중복, 행 단위 판정 객체 없음 | R2 | 공모(시장) clearing(recipients.ts) — 다른 규칙, 유지 |
| 18 | 판정 상태가 상류 비공개 변수로 끊기고 공개 계약에 전달 경로 없음 | R2 | funding 단독 발동 실사례 미확인 |
| 19 | 판정 타입 존재 ≠ 모든 리졸버가 같은 확정 불변식을 강제(funding 평문·호출자 폴백 trace 0) | R3 | P6 해소 근거·P9 고정 eventId(EXT-02) 정책 |
| 20 | 표시용 축약값(`issueRound`)이 내부 판정 함수에 재유입 | R1 | align L403 표지 덮어쓰기 수식어 절단 |
| 21 | 행 단위 정상 명시값과 문서 전체 일관성 판정이 한 복합 단언으로 결합 | R2 | 문장 총액 vs 파생 1.5배 게이트 정책 |
| POL-01 | 같은 회차 복수 행 판정이 물리적 순서·산술 일치에 기대고 필드별 근거 스코프가 없음 | R3·R4 | 기대값·정책 확정(업무 승인) |

---

## 11. 실측 재확인 기록 (2026-12-27, 읽기 전용 프로브 · 임시 폴더는 작업 후 삭제)

| 프로브 | 입력 | 관측 |
|---|---|---|
| 16A 경로 | 동결 dist `parseDocumentZip` + 원문 zip | `20201014000275`: exactIssuanceName `제3회 사채`, 본문 정규식 첫 매치 `제1회 무기명식 전환사채`(오프셋 36,799·앞 6매치 전부 과거 회차), `제 3 회 무보증 전환사채` 원문 존재 true. `20200924000435`: 첫 매치 현행 → `제3\n회\n무기명식 이권부 무보증 전환사채` |
| 21 실측 | #114·#115 원본 시험 입력 문자열 | funding 1,000,000,000 · newShares 1,000,000 · issuePrice 1,000 · recipient 99,000,000주/99,000,000,000원 · rejected false (순서 반전 동일) |
| 18 보조 | #114 입력 대상자를 3행(각 33,000,000주/33,000,000,000원)으로 | rejected **true**·n 0 — readers ① 선거부 확인(② 단독 발동 미확인 유지) |
| 16B 원문 | 11문서 + 대조군 1문서 키워드 스캔 | 자기사채·만기 전 취득·취득/매도/처분 대상 사채 **전 문서 0건**; `20250908000204`·`20260916000455`의 취득 비신원 필드는 「타법인 주식 보유 현황」 머리글에서 유래(사건 아님) |

---

## 12. 불변 확인·지문·미확인

| 항목 | 값 |
|---|---|
| 기존 T1·T2 증거 7파일 | `sha256sum -c SHA256SUMS.txt` → 6/6 OK (무수정) |
| v2.2.5 dist | `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` (662,382 B) 불변 |
| `/workspace/dart` HEAD | `2d06f5234018261301610ca72474a69fda299223` 불변(미추적 `BLOCKED.md`·`reports/` 기존) |
| 산출물 | `01-supplement-ext-ci001-and-16a-21.md` · `01-cohort31-audit-verdict.json` (바이트·SHA256은 같은 폴더 `SHA256SUMS.txt`·보고에 기록) |
| 임시 프로브 폴더 | `/workspace/.tmp/d03_v226_supp/` 작업 후 삭제(삭제 확인은 보고) |

**미확인·잔여(정책 미결 포함)**
1. `exactIssuanceName`의 계약 선택(정확 원문명 필수 vs 일반명 폴백 허용) — 업무 계약 승인 전까지 #2 행은 `unknown/unverified`.
2. funding.ts ② 단독 발동(① 미거부) 실사례 — 구조적으로 가능하나 프로브·증거 없음.
3. EXT-17 통합 판정의 임계값(1%·3배·≥3행) 업무 승인 근거 — EXT-V225-06A 정책 미결 승계.
4. EXT-19의 P6(경합 해소 근거)·P9(고정 eventId) 정책, 공개 스키마 필드 추가(경합 표시) 여부.
5. EXT-21의 우선순위 정책(상위 신주수 vs 대상자 합, 문장 총액 vs 1.5배 게이트)과 기대값 갱신 승인.
6. POL-D03-CORRECTION-01 정책 채택·세 시험(V223-34·IND223-25·#102) 기대 숫자 확정 — 업무 승인 대상.
7. CI 변경(P1·P2)은 별도 승인 — 이 부록은 설계만이며 제품·CI·기대값 변경 0.
