# 00. D-03 v2.2.3 격리 구조 교정(L1~L5) — 구현 보고

- 작성: 2026-12-26 (Asia/Seoul) · 승인 **#167938**
- 격리 작업 폴더: `downloads/dart-main-d03-v223-impl-20261226/` (v2.2.2 patched 복제 후 교정)
- 불변 기준 원본 검증: `results/immutability-check.json` **allOk: true**
  (v2.2.2 MANIFEST 508/508 · FINAL-MANIFEST-V222 55/55 · v2.2.1 495/495·53/53 · v2.2 27/27 ·
  dist `c9a3fc81…`/`822f2757…` · `EXPECTATIONS.v41.json` · 골든 기대·스냅샷 · `/workspace/dart` `HEAD 2d06f523…`)
- 기준선 기록: `results/baseline-verification.json` (작업 착수 전), `results/immutability-check.json` (완료 시 재확인)

---

## 1. 결과 요약

| 항목 | 결과 |
|---|---|
| 빌드 | `tsc --noEmit` exit 0 · 번들 생성 성공 · **dist SHA256 `b4cd459b8579b59d8654e930444022b39a5c1a6763c26fa63b6588cc2dfb3d4f`** (`logs/build.log`, `results/dist-sha256.txt`) |
| 제품 변경 | 8파일 (L1 4 · L2 2 · L3 1 · L4 1, `patched/src/dart-bot/**`) + 신규 제품 회귀시험 1파일 (37건) |
| 신규 강화 평가기 `tests/v223-enhanced-eval/` | **exit 0** · 176건 중 **170 PASS / 5 관측 전용 / 1 별도승인 지연 FAIL(IND222-41) / 0 FAIL / 0 INVALID** |
| 같은 평가기 × v2.2.2 dist(사전 고정 반례) | **exit 1** · FAIL 26건 (V223 17 + 독립 41 중 9) — 결함 검출력 입증 |
| 독립 적대 41건 (원본 평가기 무수정) | v2.2.1 23P/18F → v2.2.2 31P/10F → **v2.2.3 40P/1F** (남은 1건 IND222-41 = L4 공개 계약, 별도 승인 후보) |
| v2.2.2 강화 평가기(42+38, 원본 무수정) 재실행 | v2.2.3 dist: **exit 0** · legacy 38/38 · enhanced 42/42 (+관측 3 분리) |
| 독립 38건(v2.2.1 세트) / adv30 재구성 | 38/38 · 30/30 |
| 제품 회귀시험 | `d03-v221` 41/41 · `d03-v222` 37/37 · **`d03-v223` 37/37** · `dart-golden` 14/14 |
| 실공시 골든 63건 | 63건 파싱 기대 일치 · 스냅샷 불일치 **8필드(v2.2.2와 동일 목록·재캡처 없음)** |
| 전체 `node --test test/*.test.mjs` | 1264 tests · 1206 pass · **56 fail(실패 이름 집합 v2.2.2와 차집합 0)** · 2 skip |
| harness-v41 | 116행 · evidenceValid true · **row diff v2.2.2 대비 0** |
| 33코호트 | `cohort33-v223-full.jsonl` sha256 `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` = v2.2.2와 **바이트 동일** · diff 0필드 |
| 변이 시험(목표 분기) | 6/6 검출 · 복구 후 dist SHA256 일치 |
| 평가기 자기시험 | 검출력 23/23 · 종료 코드 주입 7/7 |

- **공개 계약 변경 없음** (invariants · `issuanceResult.status` · 필드 의미 변경 0). 33코호트·harness·골든 불변.
- **원장 소비 경로(`capital-actions.ts:extractCorporateAction`) 변경 없음** — L4 는 파서 내부 판정만 공통화하고,
  원장 경로 차이는 읽기 전용 합성 재현으로 입증해 별도 승인 후보로 보고한다(§4 · `02` 문서).

---

## 2. 구조 원인별 교정 (L1~L4)

### L1 — 금액 후보를 고른 함수가 원천 위치·역할을 함께 전달 (M01~M04, EXT-V222-01~04)

`parse/structured-fields/funding.ts` · `parse/tables.ts` · `parse/structured-align.ts` · `dart-client.ts`

- 후보마다 **원천 index·역할 머리(roleHead)·사건 귀속(foreignEvent)** 을 함께 반환(`readFundsPurpose → {value,index,role}`,
  `acodeValueEntries`(셀 위치→텍스트 오프셋→현재 구역 좌표), 표지 모집총액, 일반 목적 합계, 권면총액, 정정 교체).
  이후 통화 결합은 **동일 금액 첫 매치 재검색 없이** 그 index 로만 한다.
- **절 경계**: 번호 붙은 표 데이터 행(`1. 사채의 권면총액 (원) | …`)은 경계가 아니다(`isSectionBoundaryLine`).
- **사건 귀속**: DR 발행 결정 절 안의 금액·문구(`foreignEvent`)는 호스트 사건 후보에서 탈락 — 동일 금액이어도 다른 사건.
- **표지 환율↔본문 통화**: 표지 preamble 기준환율은 *호스트 사건 절*의 통화 선언에만 결합(`bindFundingCurrency`).
- **정정 교체**: 정정금액으로 갈아끼울 때 같은 위치 기준으로 통화 결합을 **재실행**, 근거 위치가 없으면 외화 속성 전부 해제.
- **자기검증 제거(EXT-V222-03)**: `structured-align` 의 `원금 × 환율 = 조달금액` 재계산 일치를 적격성의 독립 근거로 쓰지 않고,
  통화 결합 함수가 `bound` 로 판정한 결과(`currencyBinding`)만 전달받아 보호한다.
- **IND-09**: 정정 표식 없는 표지 금액 후보가 둘 이상이면 **문서 순서로 고르지 않는다** — 기재정정 문서이거나
  독립 보강(권면총액 등)이 하나일 때만 채택, 아니면 null(경합 미확정).

### L2 — 전환가격·주식수·회차 적격성 (`parse/structured-fields/conversion.ts` · `parse/structured-readers.ts`)

- 열형 전환가 후보를 `number[]` 가 아니라 `{value, round}` 로 보존, 문서 회차(`issueRound`+상세 회차)와 대조해 적격 행만.
  복수 적격이면 **첫 값 자동 확정 금지**(미채택).
- `lastConsistentBondRowTerms(xml, fundingAmount, docRound)`: 회차 불일치 행 탈락, 서로 다른 회차 복수 적격 → null,
  같은 회차 중복(정정 전·후)은 마지막 행. **`matched` 덮어쓰기 제거**.
- 병합 판정은 **실제 ROWSPAN/COLSPAN 속성(또는 앞 행 ROWSPAN 잔량)** 으로만. 셀 수 부족만으로 병합 추정 금지.
- 본문 가격/표 가격·수량의 적격성 계약을 시험으로 분리(EXT-V222-16).

### L3 — 철회 서식·대상 사건 분리·인용 복귀 계약 (`parse/document-attribution.ts`)

- `findOwnTitle(lines, hostEventType)` — 호출부가 서식·사건 유형(`withdrawalForm ? "mixed" : debtFormDeclared ? "bond" : "share"`)을 넘긴다.
  사채 철회 문서에서 호스트 사건 유형이 `unknown` 이 되지 않아 `3. 철회 사유` 경계가 작동(M06).
- `numberedSectionLabel`: 라벨에서 `[:：]` 앞만 취함 — 같은 줄 콜론(`3. 철회 사유 : 사유`) 인식(M07).
- `citationReturnSectionLabel` 신설: `findCitationSpanEnd` 와 `findZ90UReturnLine` 이 **같은 복귀 계약**
  (`withdrawalForm && !citedIsWithdrawal && hostEventType !== "unknown"`)을 쓴다. 인용 길이 1,999/2,000/2,001행 ·
  추이표 119/120/121행 경계 대조. 전문 폴백 없음.

### L4 — 합병보정 후보 집합의 단일 판정 (`capital-actions.ts` · `dart-client.ts`)

- `resolveMergerAdjustment(rows, roundKey)` 신설 — 같은 후보 집합 → 같은 판정(`candidate`/`conflict`/`unmatched`).
  `dart-client` 의 인라인 `matched → distinctRows` 판정을 이 함수 호출로 교체(행동 동일: 경합이면 미적용, 순서 무관).
- `capital-actions.ts:extractCorporateAction`(원장 경로)과 공개 `mergerAdjustment.rows` 는 **변경하지 않았다**
  → 격리 재현 결과와 승인 후보는 `02-L4-MERGER-AND-COHORT-ANALYSIS.md`.

---

## 3. 신규 강화 평가기 `tests/v223-enhanced-eval/` (EXT-V222-13~18)

| 파일 | 역할 |
|---|---|
| `observe-strict.mjs` | 관측기 — 상태 5분류(MISSING / PRESENT_UNDEFINED / PRESENT_NULL / PRESENT_VALUE / INVALID_TYPE). 제품 객체를 그대로 읽고 **키를 새로 만들지 않는다**(`callOption` 하위 재구성 금지) |
| `evaluate.mjs` | 판정기 — 기대 키 레지스트리(미대체 레거시 키 차단), 유효 단언 0건 INVALID, 양성/음성(금지 전용)/혼합 분류, 대상자 객체 단위 비교, FAIL 심각도 함수 |
| `v223-cases.mjs` | 신규 계약 52건(V223-01~48 + 경계 6행) — L1~L5 |
| `adapters.mjs` | 기존 3자산(적대 38·적대 41·강화 42)을 읽기 전용 import 로 옮김(원본 무수정) |
| `run-v223.mjs` | 실행기 — 종료 코드 0/1/2 분리, 기대 ID 집합 일치·중복 0·누락 0·빈 스위트 INVALID |
| `compare-transitions.mjs` | 판본 전이 분류(FAIL→FAIL 심각도 악화 별도) |
| `fail-injection.mjs` | 종료 코드 주입 시험 7/7 |
| `selftest-detection.mjs` | 평가기 검출력 자기시험 23/23(정상 행 삭제·수량 교환·자료형 불일치·빈 기대·미대체 키 · 병합 분기 무력화) |
| `mutation-check.mjs` | 제품 소스 변이 6종 → 목표 시험 FAIL 검출 |

- **종료 코드 실측**: 정상(v2.2.3) 0 · 실패(v2.2.2) 1 · 단일 실패 주입 1 · 무효 주입 2 · 빈 스위트 2 · ID 누락 2 · 잘못된 dist 경로 2.
- **사전 고정**: 제품 교정 전 v2.2.2 dist 에서 실행 → exit 1(FAIL 26건) 기록(`results/v223eval-on-v222.json`).
- **관측 전용 5건**(V223-15 `(USD)` 라벨 · V223-45 공개 mergerAdjustment · 기존 R01~R03)은 PASS 로 세지 않는다.
- **음성(금지 전용) 2건**은 negativeOnly 로 분리 집계(양성 PASS 아님).

---

## 4. 관찰·미결·승인 후보

| # | 항목 | 상태 |
|---|---|---|
| 1 | **IND222-41 (L4 공개 계약)** — 파서 `postMergerAdjustment=null`(미적용)인데 공개 `mergerAdjustment.rows` 에 자료형 가드를 통과한 200원 행 1개가 남는다 | **별도 승인 후보** — 공개 필드 의미 변경은 금지 경계. 평가기에선 `deferredFails` 로 분리 노출(숨김 아님) |
| 2 | **원장 `extractCorporateAction`** — 회차 숫자 결합(`"317-1회"→3171`), `?? rows[0]` 폴백 | **별도 승인 후보** — 읽기 전용 재현(`results/l4-merger-reproduction.json`): 318-1 문서에서 317-1 행(20,001) 오적용 |
| 3 | `(USD)` 라벨 권면총액 | 관측만(V223-15) — 현재 라벨 규칙에 없어 funding=null. 라벨 확장은 별도 계약 |
| 4 | 가격 역할 열 없는 주식수 단독 표 | 관측만(V223-23) — shares=null 유지(역할 열 짝 계약). 정상정보 손실 후보 |
| 5 | `treasuryBondAcquisition` 유령 객체(취득 사건 없음) · `bondName` 7건 | L5 재분류(원문 명칭 존재 · **객체 귀속 미확정**) — 변경 없음 |
| 6 | `20201014000275` 최상위 `issueRound` `3회→null` | 공모 제3회차와 합병승계 4~6회차 역할 대조 완료 — `null` 유지(별도 승인 후보) |

상세: `01-L1-L5-COVERAGE-AND-FINDINGS.md` · `02-L4-MERGER-AND-COHORT-ANALYSIS.md` ·
`03-2X2-AND-TRANSITION-TABLE.md` · `04-ERRATA-V222-REPORTS.md`.
