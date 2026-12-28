# 🧭 D-03 P2-R1-B — RC2 분기 복원 · 가격 근거 충돌 보고서

- 작성: 2026-12-28 (Asia/Seoul) · 격리 단일 담당
- 승인 근거: 사용자 승인 `#175469` · 외부 독립 기술감사 `v8.31` `EXT-P2-02` · `EXT-P2-04` (`§11 [R1-B]`)
- 범위: RC2 동결 16건 P1-D vs P2-G 전수 분기 대조 · RC2 파생 의미 시험 신설 · 개별 방어 규칙 변이 4종 · 가격 근거 충돌 반례 `PX-01~04`(재현 시 최소 변경) · `P1D-01a` 기대 변경 대응표
- 기준선: 제품 저장소 `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** (영구 읽기 전용) · P2-G 66파일 누적패치 sha256 `517f3972…` · 동결 RC2 스펙 sha256 `d130fa6f412fa29db92bd7b2b19687a94673df1b8ce12d79ba4572b71f2c95f2` (64,516 B, 무수정)
- 산출물: `/workspace/downloads/d03-p2r1-b-rc2-price-20261228/` (비순환 `SHA256SUMS.txt` 전항목 OK)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| `EXT-P2-02` RC2 16건 분기 대조 | P1-D **16/16 PASS** vs P2-G **14/16 PASS** — 관측 변경 **3건**(`RC1-B01`·`RC1-C01`·`RC1-C02`), 나머지 13건 동일. `B01`은 양쪽 PASS인데도 `authorityMode`·HOLD 사유·도달 분기가 다름(`SAME_EVENT_REFRESH / coverage:PARTIAL` → `UNRESOLVED_HOLD / same-event-round-unproven`) |
| 파생 의미 시험 `test/d03-r1b-rc2-semantic.test.mjs` | 신설 **6/6 PASS** (P2-G 기준선·최종 후보 모두). 실제 판독기 `parseReportDocumentHtml`→`deriveScopeIdentity`→internal `eventId`로 만든 `rights_issue` `no-round` 사건 ID 사용. `B01/C01/C02` 본래 의미 복원 + `RC2-AUTH-NEG`·`RC2-AUTH-POS`·`RC2-COVERAGE` 도달 확인 |
| 개별 방어 규칙 변이 4종 | **4/4 KILLED** — ①PARTIAL ②물리 키 불일치 ③중복 물리 키 ④미입증 회차 HOLD. 각자 담당 시험에서 검출, 앞단 다른 방어에 가려지지 않음. 동결 RC2는 `MUT-04`에서 **16/16 PASS**(가려짐 실증). 원복 후 소스·184파일 dist 지문·RC2 번들 전부 일치 |
| `EXT-P2-04` `PX-01~04` | P2-G 기준선에서 **PX-01·02·04 실패 재현**(1527·1400·2050) → 최소 충분 변경 **`r1b-from-p2g.patch`** 적용 후 **4/4 PASS**(1387·null·1527·2025). PX-03은 기준선부터 PASS(과거 인용 타 사건 표는 Z90-2 귀속 필터에서 제외) |
| `r1b-from-p2g.patch` | sha256 `dda3df1e2004c26cf49cef4b349b042bfc39849cd7a3beef037ec3bacd9578cf` (47,122 B, 5파일 +688/−13) · 깨끗한 P2-G 기준선 아카이브 `git apply --check` OK · 적용 후 5파일 해시 일치 |
| 패치 후 회귀 | 루트·api `tsc --noEmit` exit 0(0B) · `node ./build.mjs` exit 0 · P2-A **18/18** · P2-C **36/36** · P1-D **14/14** · semantic **6/6** · PX **4/4** · dart-golden **14/14 diff 0** · `parse-golden-corpus` 3/4(기존 스냅샷 불일치 88건 동일) · 파싱 관련 11스위트 전후 TAP 동일 |
| `P1D-01a` 기대 변경 대응표 | 기존 원본 `null` → 변경 기대 `"무기명식 이권부 전환사채"`, 정상 증권명 보존 사유·patch hunk·검증 구분 기록 (`results/p1d-01a-expectation-mapping.md`) |
| 무변경 확인 | `/workspace/dart` HEAD·status 무변경(`?? BLOCKED.md`, `?? reports/`) · 동결 증거 6폴더 `sha256sum -c` 전항목 OK · `/workspace/.tmp/d03_r1b/` 삭제 완료 |

---

## 1. 기준선·격리 트리·재현 방법

- 격리 작업 사본: `/workspace/.tmp/d03_r1b/` (완료 후 삭제)
  - `p2g`: 제품 HEAD `2d06f523` 복사 → `downloads/d03-p2g-integrated-20261228/cumulative-from-product-head.patch` 66파일 1회 적용. 변경 18개 소스 파일 해시가 P2-G `results/fingerprints.json:changedSourceHashes`와 **18/18 일치** 확인.
  - `p1d`: 같은 제품 HEAD 복사 → AUTH-S `cumulative-diff-from-product-head.patch`(53) → P1-D `p1d-from-auths.patch`(11) 적용(P1-D 기준선).
  - `p2g_before`: P2-G 기준선 패치 전 비교·전후 재현용 사본.
- RC2 번들: 동결 스크립트 `d03-v228-rc2-impl-20261227/tests/build-rc2-bundles.mjs` + `build-public-projection-bundle.mjs`로 두 기준선 번들 생성.
  - P1-D 번들: probe `d82ab91f63af5461…`(683,188 B) · service `e74e4e358cfc966f…`(1,763,460 B)
  - P2-G 번들: probe `ba3358a8d8afc015…`(701,277 B) · service `3c3ee3a7500504d5…`(1,786,604 B)
  - 동결 관측기(`observe-rc2-safety-spec.mjs`)로 두 기준선을 재실행한 결과, 기존 P2-G 동결 결과 JSON(`rc2-safety-p1d.json`, `rc2-safety-integrated.json`)과 **관측값·상태 완전 일치**(16건 observed 문자열 동일) 확인.
- 동결 RC2 스펙 `frozen-v228rc2-safety-spec.json` 무수정(sha256 `d130fa6f…`, 64,516 B). 기저장 P1/P2 동결 증거·체크섬 무수정.
- 외부 통신·운영 DB·실발송·AI 호출 0. 본 작업은 DB 비의존 시험만 수행(실 PG18·HTTP 회귀는 R1-G 범위).

---

## 2. `EXT-P2-02` — RC2 동결 16건 P1-D vs P2-G 전수 분기 비교표

- 결과: P1-D **16/16 PASS** · P2-G **14/16 PASS** (FAIL `RC1-C01`·`RC1-C02` — 동결 기대값은 그대로 보존).
- 관측 변경: **3건** `RC1-B01`·`RC1-C01`·`RC1-C02` / 관측 동일 13건 `A01 A02 A03 A04 B02 B03 B04 C03 D01 D02 D03 D04 D05`.
- 상세 원문(전 차원 JSON·확장 관측): `results/rc2-16-branch-comparison.{json,md}`, `results/rc2-frozen-{p1d,p2g}.json`, `results/rc2-branch-{p1d,p2g}.json`.

| ID | P1-D | P2-G | authorityMode (P1-D → P2-G) | HOLD 사유 / outcome.reason (P1-D → P2-G) | 도달 분기 (P1-D → P2-G) | 금액 상태 | 행 신원 | 근거 연결 |
|---|---|---|---|---|---|---|---|---|
| RC1-A01 | PASS | PASS | `UNRESOLVED_HOLD` | `source-relation-unidentified` | UNIDENTIFIED → deriveProjectionAuthorityMode UNRESOLVED_HOLD → 기존 3행 보존 (양쪽 동일) | — | — | — |
| RC1-A02 | PASS | PASS | `UNRESOLVED_HOLD` | `source-relation-unidentified` (2변형) | 동일 | — | — | — |
| RC1-A03 | PASS | PASS | `SEPARATE_RECORD` / `REVISION_HOLD` | `same-family-without-correction-evidence-separate-record` / `same-event-other-document-correction-held` | independent: SAME_EVENT_FAMILY_UNCONFIRMED→SEPARATE_RECORD / positiveControl: SAME_EVENT_OTHER_DOCUMENT→REVISION_HOLD (동일) | — | sepNames `[신규투자조합D]` / 기존 3 보존 | — |
| RC1-A04 | PASS | PASS | `UNRESOLVED_HOLD` | `same-document-other-event-no-reprojection-evidence:CONFIRMED_EMPTY` | SAME_DOCUMENT_OTHER_EVENT → UNRESOLVED_HOLD(size) → 기존 3 보존 (동일) | — | — | — |
| **RC1-B01** | PASS | PASS | **`SAME_EVENT_REFRESH` → `UNRESOLVED_HOLD`** | **`coverage:PARTIAL` → `same-event-round-unproven:incoming=missing:UNPROVEN:stored=missing:UNPROVEN`** | **P1-D: authority SAME_EVENT_REFRESH 통과 → decideRecipientProjectionDetailed HOLD(coverage:PARTIAL) ／ P2-G: authority UNRESOLVED_HOLD에서 멈춤 — coverage 분기 미도달** (양쪽 최종 HOLD·subscribers 보존) | recipientDetails `[]` · subscribers `[정상투자자A,정상투자자B]` (양쪽 동일) | names `[]` · marker 없음 (양쪽) | — |
| RC1-B02 | PASS | PASS | `UNRESOLVED_HOLD` | `new-record-coverage-not-confirmed:PARTIAL` | NEW_RECORD → UNRESOLVED_HOLD → `new-object-incomplete-hold` (동일) | recipientDetails `[]` · subscribers `[]` | names `[]` · marker `new-object-incomplete-hold` | — |
| RC1-B03 | PASS | PASS | `UNRESOLVED_HOLD` | `new-record-coverage-not-confirmed:FAILED` | NEW_RECORD → UNRESOLVED_HOLD → `new-object-incomplete-hold` (동일) | recipientDetails `[]` · subscribers `[]` | names `[]` · marker `new-object-incomplete-hold` | — |
| RC1-B04 | PASS | PASS | `SEPARATE_RECORD` (7변형) | `different-document-different-event-separate-record` | SEPARATE_RECORD → buildSeparateRecordFromSource → projectRecipientAmountStatus(공통 투영기) 7변형 (동일) | conflict500m `[CONFLICT]/[null]` · individualHeld `[HELD]/[null]` · groupTotal·eventTotal `[HELD]/[null]` · partial `[]` · unlinked `[HELD]/[null] row-decision-link-unresolved` · normal `[null]/[200M]` | sepRows 각 1행, 기존 3 보존 | 후보 보존(candidateAmount·ownership·sourceCellId·allocationRowKey) |
| **RC1-C01** | **PASS** | **FAIL** | **`SAME_EVENT_REFRESH` → `UNRESOLVED_HOLD`** | **`coverage-complete-nonempty` → `same-event-round-unproven:incoming=missing:UNPROVEN:stored=missing:UNPROVEN`** | **P1-D: authority SAME_EVENT_REFRESH → REPLACE → linkRowDecision `physical-key-mismatch` → projectRecipientAmountStatus `row-decision-link-unresolved` → HELD ／ P2-G: authority UNRESOLVED_HOLD에서 멈춰 REPLACE·링크·금액 투영 미도달** | P1-D rows `(동일투자조합,HELD,null)`·`(정상투자조합X,CONFLICT,null)` · 후보 500M(HELD,unresolved)+2B(CONFLICT,K3) ／ P2-G 기존 3행 보존 `(A,1B)`·`(B,2B)`·`(C,3B)` amountCandidates 없음 | P1-D link basis `physical-key-mismatch`·rows `[동일투자조합, 정상투자조합X]` ／ P2-G link 함수 자체는 같은 basis지만 저장 투영 단계 미도달, rows `[정상투자조합A,B,C]` | P1-D amountCandidates 2건 ／ P2-G `null` |
| **RC1-C02** | **PASS** | **FAIL** | **`SAME_EVENT_REFRESH` → `UNRESOLVED_HOLD`** | **`coverage-complete-nonempty` → `same-event-round-unproven:incoming=missing:UNPROVEN:stored=missing:UNPROVEN`** | **P1-D: authority SAME_EVENT_REFRESH → REPLACE → linkRowDecision `ambiguous-physical-key` → projectRecipientAmountStatus `row-decision-link-unresolved` → HELD ／ P2-G: authority UNRESOLVED_HOLD에서 멈춰 링크·금액 투영 미도달** | P1-D rows `(가상투자조합,HELD,null)`·후보 1B(HELD,unresolved) ／ P2-G 기존 3행 보존·후보 없음 | P1-D link basis `ambiguous-physical-key` ／ P2-G 저장 투영 미도달 | P1-D amountCandidates 1건 ／ P2-G `null` |
| RC1-C03 | PASS | PASS | 해당 없음(링크 함수 직접) | 해당 없음 | linkRowDecision/linkLegacyOnly: `ambiguous-name`·`index-mismatch`×2·`decision-keyed-row-unkeyed`·양성 `index-name` (동일) | — | decided null(양성만 정상투자조합B/CONFLICT) | — |
| RC1-D01 | PASS | PASS | 해당 없음(공개 투영) | 해당 없음 | toPublicExtracted: HELD → investmentAmount null(재산출 금지) (동일) | public HELD/null · web null · input row 불변 | publicRow 보류투자조합 | — |
| RC1-D02 | PASS | PASS | 해당 없음 | 해당 없음 | CONFLICT → null (동일) | public CONFLICT/null · web null | 충돌투자조합 | — |
| RC1-D03 | PASS | PASS | 해당 없음 | 해당 없음 | CONFLICT + 입력 5억 → 공개 null, 원본 입력 불변 (동일) | public CONFLICT/null · input 500,000,000 보존 | 가상투자조합 | — |
| RC1-D04 | PASS | PASS | 해당 없음 | 해당 없음 | GROUP_TOTAL·EVENT_TOTAL·미등록 상태 → 공개 HELD + null (동일) | 3변형 모두 public HELD/null | 가상투자조합 | — |
| RC1-D05 | PASS | PASS | 해당 없음 | 해당 없음 | 내부 키 비노출 + 공개 CONFLICT null (동일) | public CONFLICT/null | publicRowKeys `[name,investmentAmount,amountStatus]` | 내부 후보·식별 키 공개 비노출, 입력 보존 |

### 2.1 핵심 3건 해석

1. **`RC1-B01` (외형 PASS지만 보호 규칙이 다름)**: P1-D는 동일 사건 권한(`SAME_EVENT_REFRESH`) 통과 뒤 커버리지 단계에서 `coverage:PARTIAL`로 막았다. P2-G는 그보다 먼저 `deriveProjectionAuthorityMode`의 P2-C 회차 가드(`same-event-round-unproven`)에서 `UNRESOLVED_HOLD`로 멈춘다. 최종 결과(HOLD·subscribers 보존)만 보면 같지만, **뒷단 PARTIAL 보호 규칙은 실행되지 않았다**.
2. **`RC1-C01`·`RC1-C02` (본래 의미 가려짐 → FAIL)**: 동결 스펙의 합성 eventId `event:doc-c0x:equity-capital-increase:EQUITY:1:CURRENT:rights_issue`가 `rights_issue`(회차 개념 없는 서식)인데 구체 회차 `1`을 사용하고 정본 출처가 없다. P2-G의 P2-C `EXT-P1-05` 가드가 `UNRESOLVED_HOLD`로 먼저 차단해, 원래 검증 대상인 **물리 키 불일치/중복 → `projectRecipientAmountStatus` → HELD/CONFLICT 투영**에 도달하지 못한다(기존 3행 보존). 동결 스펙은 무수정 보존하고, 별도 파생 시험으로 본래 의미를 복원했다.
3. 나머지 13건(A01~A04·B02~B04·C03·D01~D05)은 두 기준선의 `authorityMode`·reason·금액 상태·행 신원·근거 연결이 관측상 완전 동일하다.

---

## 3. 파생 의미 시험 — `test/d03-r1b-rc2-semantic.test.mjs` (6/6 PASS)

파일: `artifacts/api-server/test/d03-r1b-rc2-semantic.test.mjs` (산출물 사본 `tests/d03-r1b-rc2-semantic.test.mjs`)
동결 스펙·입력·기대값 무수정. 시험은 실제 제품 판독기 `parseReportDocumentHtml`가 `deriveScopeIdentity`로 만든 `internalDecisions.eventId`를 사용한다(합성 eventId 하드코딩 금지). 예: `event:D1:share_issuance:EQUITY:no-round:CURRENT:rights_issue`, `event:doc-neg-1:share_issuance:EQUITY:1회:CURRENT:rights_issue`(roundProvenance `body`), `event:doc-pos-1:debt_issuance:CB:3회:CURRENT:cb`(roundProvenance `title`).

| 시험 | 입력(요약) | 실제 관측(단언) | 결과 |
|---|---|---|---|
| `RC2-SEMANTIC-B01` | 실제 `rights_issue no-round` 사건 ID · 기존 recipients 0·subscribers 2 · 유입 PARTIAL | `relation=SAME_DOCUMENT_SAME_EVENT` · **`authorityMode=SAME_EVENT_REFRESH`** · **`reason=coverage:PARTIAL`** · `decision=HOLD` · `replaced=false` · recipientDetails `[]` · subscribers 2 보존 | PASS |
| `RC2-SEMANTIC-C01` | 실제 no-round 사건 ID · 행키 `K2,K3` · 결정 `K1(동일명/동일위치),K3` CONFLICT | `authorityMode=SAME_EVENT_REFRESH` · `reason=coverage-complete-nonempty` · `REPLACE`/`replaced=true` · `linkRowDecision(0,"동일투자조합","K2")` → `decided=null, basis=physical-key-mismatch` · rows `[HELD, CONFLICT]` amounts `[null,null]` · row0 `reasonCodes`에 `row-decision-link-unresolved` | PASS |
| `RC2-SEMANTIC-C02` | 실제 no-round 사건 ID · 결정 2개 모두 `K-dup`(CONFLICT/HELD) | `authorityMode=SAME_EVENT_REFRESH` · `REPLACE` · link `decided=null, basis=ambiguous-physical-key` · rows `[HELD]` amounts `[null]` · candidate `row-decision-link-unresolved` | PASS |
| `RC2-AUTH-NEG` | 변형1 `rights_issue` 1회(body), 변형2 CB 3회(body) — 같은 사건 ID·COMPLETE_NONEMPTY·기존 3행 | **`authorityMode=UNRESOLVED_HOLD`** · **`reason=same-event-round-unproven:incoming=body:UNPROVEN:stored=missing:UNPROVEN`** · `HOLD`/`replaced=false` · 기존 3행·subscribers 보존 | PASS |
| `RC2-AUTH-POS` | ① CB 3회 title(PROVEN) + 저장본 PROVEN ② 저장본 PROVEN + 유입 body(같은 3회) | 두 변형 모두 **`authorityMode=SAME_EVENT_REFRESH`** · `reason=coverage-complete-nonempty` · `REPLACE`/`replaced=true` · 신규 행 저장 | PASS |
| `RC2-COVERAGE` | 실제 no-round · 기존 3행 · 4변형: PARTIAL / FAILED(parseFailure) / FAILED(sourceReadComplete=false) / UNRESOLVED | 모두 **`authorityMode=SAME_EVENT_REFRESH`**(권한 통과) 뒤 `reason=coverage:PARTIAL` / `parse-failure:xml-parse-failed` / `source-read-complete-not-true` / `coverage:UNRESOLVED` · `HOLD`/`replaced=false` · 기존 3행·subscribers 보존. 순수 `decideRecipientProjectionDetailed(PARTIAL)` → `{decision:HOLD, reason:coverage:PARTIAL}` | PASS |

- P2-G 기준선(패치 전) `logs/before-fix-semantic.log` **6/6 PASS**, 최종 후보 `logs/postfix-d03-r1b-rc2-semantic.log` **6/6 PASS** (PX 패치는 RC2 의미 분기에 영향 없음).

---

## 4. 개별 방어 규칙 변이 4종 — 4/4 KILLED + 원복 지문 일치

실행기: `scripts/run-mutations.mjs` · 결과: `results/mutations/mutation-verification.json` · 로그 `logs/mutations/`
대상 파일(한 곳씩만 정확 치환): `artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts`. 변이마다 `node ./build.mjs` 재빌드 → 담당 시험(`d03-r1b-rc2-semantic.test.mjs`) + 동결 RC2 관측기 재실행 → 원복 → 재빌드 → 지문 대조.

| 변이 | 제거한 규칙 | 담당 시험 | 검출된 실패(단언) | 동결 RC2 16건(같은 변이) | 판정 | 원복 확인 |
|---|---|---|---|---|---|---|
| `MUT-01` | `PARTIAL` 보호만 제거(`decideRecipientProjectionDetailed`에서 PARTIAL→REPLACE 허용) | `RC2-COVERAGE` (+`RC2-SEMANTIC-B01`) | expected `coverage:PARTIAL` / actual `coverage-partial-allowed` | 14/16 (C01·C02 FAIL — 기준선과 동일, B01은 PASS 유지 → 가려짐) | **KILLED** | 소스·dist·번들 일치 |
| `MUT-02` | 물리 키 불일치 보호만 제거(`matched.length===0`에서 index·이름 fallback 연결) | `RC2-SEMANTIC-C01` | `linkRowDecision(0,"동일투자조합","K2")`가 `decided=null`이어야 하는데 fallback 결정 반환(단언 실패) | 13/16 (기존 C01·C02 + **B04 추가 FAIL**) | **KILLED** | 소스·dist·번들 일치 |
| `MUT-03` | 중복 물리 키 보호만 제거(`matched.length>1`에서 `matched[0]` 자동 채택) | `RC2-SEMANTIC-C02` | `linkRowDecision(0,"가상투자조합","K-dup")` `decided=null` 기대 실패(첫 결정 자동 채택) | 14/16 (C01·C02 FAIL — 기준선과 동일, 가려짐) | **KILLED** | 소스·dist·번들 일치 |
| `MUT-04` | 미입증 구체 회차 HOLD만 제거(`same-event-round-unproven` 블록 삭제) | `RC2-AUTH-NEG` | expected `UNRESOLVED_HOLD` / actual `SAME_EVENT_REFRESH` | **16/16 PASS** (`failed=[]` — 동결 시험 전부 통과하며 방어 제거를 못 잡음) | **KILLED** | 소스·dist·번들 일치 |

- **가림 실증**: `MUT-04`에서 동결 RC2 16건은 **16/16 PASS**로 전부 초록이 된다(동결 C01·C02조차 round 가드 제거로 SAME_EVENT_REFRESH→REPLACE에 도달해 기대를 만족). 즉 기존 동결 시험만으로는 미입증 회차 방어를 검증할 수 없고, `RC2-AUTH-NEG`가 이를 잡는다. `MUT-01`·`MUT-03`도 동결 시험의 실패 집합이 기준선과 동일해 가려진다.
- **원복 지문**: 기준선(최종 후보 동일 트리 경로) 184파일 정규화 dist 지문 `ee09a10cc3079c5a8b0870d3d02402e55abe2c912f541c63bb2e19634d1febac` — 4개 변이 모두 원복 후 `sourceHashMatch=true · distFingerprintMatch=true · bundleMatch=true`, 원복 후 의미 시험 `6/6 PASS` (`postRestoreSemanticStatus=0`).
- 기준선 번들(동일 최종 후보): probe `d3ae6667b1afd37e…`, service `f81d81eb662ea4c8…`, inspector `b38652df4d10c091…`, publicProjection `a281bb863d30192d…`.

---

## 5. `EXT-P2-04` — 가격 근거 충돌 반례 `PX-01~04`

시험: `artifacts/api-server/test/d03-r1b-price-conflict.test.mjs` (산출물 사본 `tests/d03-r1b-price-conflict.test.mjs`)
결과 원문: `results/px-results.json` · 로그 `logs/before-fix-price-conflict.log`, `logs/postfix-d03-r1b-price-conflict.log`

### 5.1 기준선(패치 전) vs 최소 변경 후

| ID | 입력(요약) | 계약 | P2-G 기준선 | 최종 후보(r1b 적용) |
|---|---|---|---|---|
| `PX-01` | 문장형 과거 1,527원(`정정 전 신주 발행가액: 1,527원` 등 4변형), 정정 후 표 1,387원 | 과거 문장 자동 우선 금지 | **FAIL** — expected `1387` / actual `1527` | **PASS** — `issuePrice=1387`, `newShares=1,441,961`, `fundingAmount=1,999,999,907` |
| `PX-02` | 현재 문장 1,400원(`신주 발행가액: 1,400원`·`1주당 발행가액은 1,400원입니다` 등 4변형), 현재 정정 후 표 1,387원 | 동일 사건 충돌 근거 보존 | **FAIL** — expected `null` / actual `1400` | **PASS** — `issuePrice=null`(보류). 문장형 단독 대조군 1,400·표 단독 대조군 1,387 각각 정상, 같은 문서에서 `collectPriceEvidence`가 1,400, `collectTablePriceEvidence`가 AFTER 1,387·BEFORE 1,527을 모두 보존 확인 |
| `PX-03` | 현재 사건 자기 가격 1,527원 + 과거 인용 타 사건 정정표(정정 전 1,527 / 정정 후 1,387) | 숫자 일치만으로 교체 금지 | **PASS** — `issuePrice=1527` 유지 | **PASS** — `issuePrice=1527`, `newShares=1,000,000`, `fundingAmount=1,527,000,000` 유지 |
| `PX-04` | 현재 가격 2,025원 등 연도 구간 숫자(2,025·2,030) + 문장 2,050·2,026 등 5변형 | 정상 가격의 연도 오인 금지 | **FAIL** — expected `2025` / actual `2050` | **PASS** — `issuePrice=2025`(2,030 변형도 2,030 유지) |

### 5.2 최소 충분 변경 `r1b-from-p2g.patch`

- sha256 **`dda3df1e2004c26cf49cef4b349b042bfc39849cd7a3beef037ec3bacd9578cf`** · 47,122 B · 5파일 +688/−13
- 깨끗한 P2-G 기준선 아카이브에서 `git apply --check` OK → 적용 후 5파일 해시가 최종 후보와 일치.

변경 파일:

| 파일 | 변경 요지 |
|---|---|
| `artifacts/api-server/src/dart-bot/parse/price-evidence.ts` | `markIssuePriceConflictHold`/`isIssuePriceConflictHold`(비열거 Symbol `Symbol.for("pickle.dart-bot.issuePriceConflictHold.v1")` — 공개 structured 계약 불변) · `currentIssuePriceRowValues(html)`(현재 사건의 **비정정** `신주 발행가액` 행 가격 값; 정정 비교표는 제외) |
| `artifacts/api-server/src/dart-bot/parse/structured-assemble.ts` | ① 문장형 발행가 후보에서 과거 문장 스킵(`정정 전·종전·이전·과거·직전` 문맥 또는 정정표 `beforeValues`와 같은 값) ② `raw=null`일 때 정정 후 물리 표가 `conflict`거나 현재 문장형과 다른 값이면 보류(null) ③ `raw`가 정정 후 물리 표와 다른 값일 때 — `beforeValues`에 있으면 PR-11 정정 후 값, 아니면 동일 사건 충돌로 보류(null) ④ 연도 구간 블록은 `ownIssuePriceRowValues`에 raw가 없을 때만 적용 ⑤ 보류 표식 부착 |
| `artifacts/api-server/src/dart-bot/parse/structured-align.ts` | `alignIssuePriceWithFunding` 진입 시 `isIssuePriceConflictHold(structured)`면 조달금액÷주식수 재채움 금지(보류가 정렬 단계에서 사라지지 않게) |
| `artifacts/api-server/test/d03-r1b-rc2-semantic.test.mjs` | RC2 파생 의미 시험 신설(§3) |
| `artifacts/api-server/test/d03-r1b-price-conflict.test.mjs` | PX-01~04 반례 시험 신설(§5.1) |

- 기존 P2-A 계약(PR-01~16·PR-Conflict·PR-Control)은 그대로 통과(18/18)했고, 공개 structured 64키 계약·기존 시험 기대값은 변경하지 않았다. 하드코딩 가격·회사·공시 예외 없음.
- **PX-03 관찰(범위 밖)**: 과거 인용 표제가 **없는** 합성 타 사건 정정표는 기존 Z90-2 귀속 단계에서 현재 사건 표로 취급되어 1,387 및 그 표의 조달금액·주식수가 섞이는 현상이 관찰됐다(기준선·최종 후보 동일). 이는 숫자 일치 분기 이전의 사건 귀속 계층 관찰이며 PX-03 계약(과거 인용 타 사건)은 통과했으므로 이번 최소 패치 범위에 넣지 않았다.

---

## 6. `P1D-01a` 기대 변경 대응표

- 상세: `results/p1d-01a-expectation-mapping.md`
- 기존 원본(P1-D): `assert.equal(draft.exactIssuanceName, null);` — 본문 유래(`body`, 미입증) 회차 `3회`가 이름에 포함되면 **발행명칭 전체 삭제**.
- 변경 기대(P2-C → P2-G `p2g-from-p1d.patch` L1517~1526): `assert.equal(draft.exactIssuanceName, "무기명식 이권부 전환사채");` — 보류 회차와 **같은 회차 표기(`제3회`)만** 분리 제거하고 정상 증권 성격은 보존.
- 보존 사유: 회차 정체성 보류(`issueRound=null`, `extractedEventId → unknown-round`, marker `withheldRoundIdentity="3회"`)는 정상 확인된 증권 종류·발행명칭과 별개다. 같은 회차 표기만 숫자 정규화 경계로 제거해 `1회`↔`제11회` 등 부분 일치 삭제를 막는다(v8.30 §6.2·v8.31 §7.2).
- 표기 구분: 기존 시험 13건 유지 + `P1D-01a` 의미 계약 변경 1건 = 변경 기대 기준 **14/14 PASS** ("14/14 무변경"으로 표기하지 않음).

---

## 7. 패치 후 회귀 검증

| 항목 | 결과 | 근거 로그 |
|---|---|---|
| 루트 `tsc -p tsconfig.json --noEmit` | **exit 0** (0 B) | `logs/postfix-tsc-root.log` |
| `artifacts/api-server` `tsc -p tsconfig.json --noEmit` | **exit 0** (0 B) | `logs/postfix-tsc-api.log` |
| `node ./build.mjs` | exit 0, dist 184파일 | `logs/postfix-build.log` |
| `test/d03-p2a-price-regression.test.mjs` | **18/18 PASS** | `logs/postfix-d03-p2a-price-regression.log` |
| `test/d03-p2c-identity-evidence.test.mjs` | **36/36 PASS** | `logs/postfix-d03-p2c-identity-evidence.log` |
| `test/d03-p1d-structural-fixes.test.mjs` | **14/14 PASS** (P1D-01a 변경 기대 포함) | `logs/postfix-d03-p1d-structural-fixes.log` |
| `test/d03-r1b-rc2-semantic.test.mjs` | **6/6 PASS** | `logs/postfix-d03-r1b-rc2-semantic.log` |
| `test/d03-r1b-price-conflict.test.mjs` | **4/4 PASS** | `logs/postfix-d03-r1b-price-conflict.log` |
| `test/dart-golden.test.mjs` | **14/14 diff 0** (1/1 test PASS) | `logs/postfix-dart-golden.log` |
| `test/parse-golden-corpus.test.mjs` | 3/4 PASS — 스냅샷 불일치 **88건** 기준선과 내용 동일 | `logs/postfix-parse-golden-corpus.log` |
| 파싱 관련 11스위트 전후 대조 | `d03-v226-storage-decisions` 7/7 · `d03-v227-structural-correction` 7/9(기존 FAIL 2) · `d03-v228-structural-correction` 9/9 · `parser-root-cause` 17/17 · `attachment-inheritance` 11/11 · `correction-comparison` 14/15(기존 FAIL 1) · `extracted-field-policy` 7/7 · `extracted-invariants-gate` 2/2 · `p1-3-reference-price-wiring` 4/4 · `d03-discount-contract` 23/23 · `p0-entry-and-capital-events` 10/10 — **전부 기준선과 TAP 이름 동일** | `logs/baseline-*.log` · `logs/postfix-*.log` · `results/regression-summary.json` |

### 7.1 dist 지문 (트리 경로·빌드 스탬프 정규화 184파일)

- P2-G 기준선: `932a2e38515cfb941e1a034a2b426ae60f00dee4c433b8d036a39675a73f71d8`
- 최종 후보(P2-G + r1b): `066780c9eddde222c09bdc7649ff9a08f31020db3c1f177a42e70718f020c4a6`
- 변경은 r1b 소스를 인라인한 번들·소스맵 37파일 — `dart-client.mjs`, `service.mjs`, `parse/price-evidence.mjs` 등. 상세 `results/dist-fingerprints.json`.
- 동일 트리 경로 변이 원복 지문: `ee09a10cc3079c5a8b0870d3d02402e55abe2c912f541c63bb2e19634d1febac` (4개 변이 원복 모두 일치).

---

## 8. 경계·무변경 확인

- `/workspace/dart`: HEAD `2d06f5234018261301610ca72474a69fda299223` · `git status --porcelain`: `?? BLOCKED.md`, `?? reports/`(초기 상태와 동일, 변경 0).
- 동결 증거 `sha256sum -c`: P2-G 44/44 · P1-D 16/16 · P0-A 6/6 · P2-A 41/41 · P2-C 26/26 · RC2 구현 66/66 — 전항목 OK. 기존 `downloads/d03-p1*`, `downloads/d03-p2*` 및 동결 RC2 스펙·입력·기대값 무수정.
- 제품 회차 권한 방어(`EXT-P1-05` 등) 완화·삭제 0 — 오히려 파생 시험으로 실제 도달을 검증.
- 운영 DB·외부 수집·실발송·AI/Codex 호출 0. 격리 임시 사본 `/workspace/.tmp/d03_r1b/` 삭제 완료.

---

## 9. 잔여·한계 (R1-G 이관 항목)

1. 동결 RC2 16건은 스펙 무수정 원칙대로 **14/16**(C01·C02 FAIL)을 그대로 보존한다. 본래 의미는 파생 시험(`RC2-SEMANTIC-*`)·변이 시험으로 검증했다. 동결 스펙 기대 변경 여부는 별도 결정 사항.
2. `PX-03` 미표제 타 사건 정정표의 Z90-2 귀속 관찰은 기존 귀속 계층의 별도 사안(§5.2).
3. 실 PG18·HTTP·전체 node 시험·T3/변위 전체·T3 84·음성 7 등 최종 단일 지문 전체 회귀는 R1-G 범위다. 본 작업은 DB 비의존 시험과 실제 제품 판독기(`parseReportDocumentHtml`) 검증까지 수행했다.
4. `r1b-from-p2g.patch`는 P2-G 기준선(`cumulative-from-product-head.patch` 적용 트리)에 적용하는 델타 패치다. R1-A/R1-D/R1-G 통합 시 충돌 여부는 해당 단계에서 확인해야 한다(본 패치는 `price-evidence.ts`·`structured-assemble.ts`·`structured-align.ts`와 신설 시험 2파일만 건드린다).

---

## 10. 산출물 목록

- `00-R1B-RC2-PRICE-REPORT.md` (본 보고서)
- `r1b-from-p2g.patch` (sha256 `dda3df1e…`) · `patch-files/` (적용 후 5파일 사본)
- `tests/d03-r1b-rc2-semantic.test.mjs` · `tests/d03-r1b-price-conflict.test.mjs`
- `results/rc2-16-branch-comparison.{json,md}` · `results/rc2-frozen-{p1d,p2g}.json` · `results/rc2-branch-{p1d,p2g}.json` · `results/rc2-semantic-p2g.json`
- `results/mutations/mutation-verification.json` · `results/mutations/rc2-frozen-MUT-*.json`
- `results/px-results.json` · `results/p1d-01a-expectation-mapping.md` · `results/regression-summary.json` · `results/dist-fingerprints.json`
- `scripts/run-mutations.mjs` · `scripts/rc2-branch-observer.mjs` · `scripts/build_rc2_comparison.py`
- `logs/` (기준선·최종 후보 시험, 변이, RC2 관측, tsc/build 로그)
- `SHA256SUMS.txt` (비순환 — 자기 자신 제외, `sha256sum -c` 전항목 OK)
