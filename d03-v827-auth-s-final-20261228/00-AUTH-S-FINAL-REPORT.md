# D-03 v8.27 AUTH-S01~03 최종 경계 검증 보고 (회차 출처 게이트)

- 승인 근거: `D-03 외부 독립 기술감사 v8.27` §12 최종 수락 경계 검증 (2026-12-28 07:20 KST, hk 승인).
- 원문 감사 문서: `/workspace/attachments/2026-12-28/Pasted text-121514301d01477dbc848ed8f9259522.txt` §7·§10~§12.
- 동결 기준선 (무변경 보존):
  - 감사 고정 SHA: `1e7b0ebe06797285ffabd1891861680dac2d9546`
  - 후보 지문: `dart-client` dist `d87a322daeeca4069e451b1db2379527a12b53388514ab81b362766702b08ec7` · `service` dist `4e62c1a302a5e15f18d5b5c953d4f6284a9e662c59b24fcdd4f2f553ec6c1923`
  - 동결 패키지 `d03-rc2-delta-final-auth-20261228` (35파일) · `d03-rc2-final-gate-ab-20261227` (27파일) · `d03-v228-rc2-impl-20261227` (66파일) · `d03-v228-rc1-impl-20261227` (75파일): `sha256sum -c` 전부 OK, 무변경.
  - `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경(작업 전부터 있던 untracked `BLOCKED.md`·`reports/` 만).
- 신규 산출물 폴더: `/workspace/downloads/d03-v827-auth-s-final-20261228/`
- 임시 폴더 `/workspace/.tmp/d03_auth_s_check/` 사용 후 삭제.
- 수행하지 않은 것: 운영 DB 접속·쓰기, 외부 신규 수집, HTTP/브라우저, GitHub/CI, 실발송, Gemini/Codex, 병합/배포. 모든 서비스 관측은 격리 하네스(mock DB 1행 fixture·`dryRun:true`·`globalThis.fetch` 즉시 거부)에서만 했다.

---

## 0. 결론 요약

| 구분 | 결과 |
|---|---|
| **동결 후보(RC2+Δ+AUTH) AUTH-S01** | **실패 재현(0/4).** 현재 회차 정본이 전혀 없고 본문 서술(과거 별도 CB 설명·재무주석·제목 바로 아래 짧은 문장)에만 `제3회`가 있을 때, 실제 판독기가 `event:…:CB:3회:CURRENT:cb`를 만들고 → `incomingPrimaryEventEvidence` 통과 → `PRIMARY_EVENT_REPROJECTION` → **REPLACE**: 정상 기존 1회 A(정상투자조합A 18,000,000,000·발행가 1,000·신주 1,800,000·전환가 1,000·기간 2종·사건ID 1회)가 **삭제**되고 투자자B·20,000,000,000·2,000·3회로 **혼입**. |
| **동결 후보 AUTH-S02** | **실패 재현(2/4).** 정본 회차 없이 본문에 별도 사건 회차 후보가 2개(`제3회`·`제5회`)일 때 첫 후보를 임의 선택(순서 [3→5]는 `3회`, [5→3]은 `5회`)해 **REPLACE**. 배정표 캡션 회차 후보 2변형([제1회차↔제2회차] 순서 반전)은 `unknown-round`→HOLD로 통과. |
| **동결 후보 AUTH-S03** | **통과(4/4).** 제목 `(제2회차)`·SEQ_NO 2·발행조건 표 `회차 2`의 정본 회차 + 과거 제1회 문장 공존 → 정본 2회 선택·REPLACE(정상 교정) 유지. |
| **조건 판정** | v8.27 §7 **종료 조건 B**(실제 정상정보 교체 재현) — 회차의 실제 출처를 내부 근거로 추가하는 최소 격리 델타가 불가피. |
| **최소 충분 격리 델타** | **적용(6파일, 255줄, `auth-s-to-delta.patch` sha256 `38bbaabfd49197f36152e2b9e8631e44ee0ed3d49d4c83be7842f585c0217f57`).** 회차 결정 출처(`roundProvenance`)를 **내부 판정**으로 추가하고, `incomingPrimaryEventEvidence`가 **본문 서술 fallback(`body`) 회차만** 재투영 권한 근거에서 제외. 공개 계약·스키마·eventId 형식·회차 결정 값·알고리즘 무변경. |
| **델타 AUTH-S01~03** | **12/12 변형 통과.** S01 4/4(HOLD·기존 A 13필드 전부 보존·타 사건 미혼입), S02 4/4(본문 후보 HOLD·표 후보 unknown-round HOLD·기존 A 보존), S03 4/4(정본 2회 선택·REPLACE 유지: `roundProvenance`=title/seq_no/table). |
| **영향 회귀** | 전체 `node --test`: **1,289 · 1,228P · 59F · 2skip**(실패 이름 집합 후보와 59/59 동일) · RC1 동결 **38/39**(실패 1=REP-05 기대 충돌, 후보와 동일) · RC2 안전성 **16/16** · v228 suite 후보와 완전 동일 · frozen AUTH-01~04·B05·A04c **6/6**·REP-05A/B 통과 · golden63 **changedDocs 0** · cohort33 **33/33 전 필드 동일**. |
| **권한 변이 AUTH-S-MUT-01** | **KILLED** — 변이 시 AUTH-S01 재현(정상투자조합A → 투자자B·3회·20,000,000,000), 원복 후 소스 6파일·`dart-client` dist `8b21e1b3…`·`service` dist `9549d1ed…` 기준선 일치. |
| **최종 지문** | 동결 후보 지문 **무변경 보존**. 델타 지문은 §9 참조(`dart-client` `8b21e1b3…` · `service` `9549d1ed…`). |

**판정(권고)**: 동결 후보는 AUTH-S01·S02에서 「확정 eventId ≠ 유일한 주된 사건」 경계가 실제로 뚫린다(본문 서술 fallback 회차가 정상 현재 사건을 교체). 별도 격리 델타에서 회차 출처 게이트(본문 fallback 차단)로 이 경계를 닫았고, 명시 정본(제목·SEQ_NO·발행조건 표) 교정 능력과 기존 시험·변이·공개 출력은 그대로 유지된다. 이 델타와 관측 결과를 **D-03 격리 공정 최종 종결 심사**에 제출한다. 최종 종결·제품 적용 판단은 감사자·hk 몫이다.

---

## 1. 검증 경로와 경계

모든 변형은 **단순 synthetic eventId 입력이 아니라 원문 HTML부터 실제 전체 경로**로 추적했다(`scripts/observe-auth-s.mjs`).

```
원문 HTML(fixture, 12종)
  → 실제 제품 판독기 parseReportDocumentHtml (격리 하네스가 re-export)
  → issueRound(회차 결정) + 회차 출처(roundProvenance / 본문 제거 반사실 대조)
  → scopeIdentity.eventId (internalDecisionsOf)
  → incomingPrimaryEventEvidence (deriveProjectionAuthorityMode 경유 관측)
  → PRIMARY_EVENT_REPROJECTION 판정
  → 저장 예정 객체: refreshStoredDisclosureFromSource(replace:true, dryRun:true)
                    + applyParsedStructuredToExtracted
```

- 관측기: `scripts/observe-auth-s.mjs` (입력 `--label=candidate|delta --harness=<bundle> --probe=<internal-bundle>`).
- 동결 후보 관측 입력: `minimal-delta/harness-cand-mock.mjs`(`17a37f8e…`) + `dist-v228-rc2-internal-cand.mjs`(`219384ce…`, 기존 동결 패키지 파일 그대로).
- 델타 관측 입력: `minimal-delta/delta-harness-mock.mjs`(`ab93b437…`) + `delta-internal-probe.mjs`(`8276f899…`) — 빌드 트리 `/workspace/.tmp/d03_auth_s_check/dart`.
- 경계: mock-db(첫 행 fixture 1회, 쓰기 호출 시 예외) · 외부 `fetch` 차단(`candidate` 22회·`delta` 16회 모두 즉시 실패, 외부 응답 0) · `dryRun:true`(쓰기 0) · 실제 viewer/ZIP 요청 0.
- 저장 레코드 fixture(모든 변형 공통): `event:20261227900101:debt_issuance:CB:1회:CURRENT:cb` CURRENT — 대상자 `정상투자조합A` 18,000,000,000 · 구독자 `정상투자조합A` · 조달 18,000,000,000 · 발행가 1,000 · 신주 1,800,000 · 전환가 1,000 · 주주청약 2026.12.01~2026.12.02 · 일반공모 2026.12.03~2026.12.04 · 회차 1회 · amountCandidates 1 · recipientProjectionMarker.
- 유입 원문 12종(모두 합성 원문, `DOCUMENT` HTML 714~904 B): `results/auth-s-observation-{candidate,delta}.json` 의 `docs`·`cases` 참조.

---

## 2. AUTH-S01 — 현재 회차 정본 없음 + 과거 별도 CB 설명/재무주석에만 다른 회차

**합격 기준**: 무관한 회차로 정상 기존 사건을 교체하지 않아야 한다.

### 2.1 원문 배치(정본 회차 없음: 제목 회차 없음 · SEQ_NO 없음 · `사채의 종류 … 회차` 표 없음 · 표지 역순 칸 없음)

| 변형 | 원문에 존재하는 회차 문구 위치 | 판독기 eventId | 회차 출처 관측 |
|---|---|---|---|
| `s01_past_cb_description` | 발행조건 표 뒤 본문 문단: "당사는 2024년 3월 15일 **제3회** 무기명식 이권부 전환사채를 발행한 바 있으며 … 상환 완료" | `…:CB:3회:CURRENT:cb` | 본문 제거 반사실 → `issueRound null`·`unknown-round` (본문 유래) / 델타 `roundProvenance=body` |
| `s01_treasury_note` | 본문 문단(재무주석): "주석 12. 전환사채: 당사는 과거 **제3회** 무기명식 이권부 전환사채를 발행하였고 그 잔액은 없습니다." | `…:CB:3회:CURRENT:cb` | 본문 제거 반사실 → `unknown-round` / 델타 `body` |
| `s01_past_cb_short_below_title` | **제목 바로 아래** 짧은 문단 "과거 **제3회** 전환사채를 발행했습니다." (제목 창 ≤60자 오염 경로) | `…:CB:3회:CURRENT:cb` | 본문 제거 반사실 → `unknown-round` / 델타 `body`(같은 줄 제목에 회차 없음 검증) |
| `s01_past_cb_description_below_title` | 제목 바로 아래 본문 문단(장문) | `…:CB:3회:CURRENT:cb` | 본문 제거 반사실 → `unknown-round` / 델타 `body` |

### 2.2 동결 후보 실측 — 교체 재현 (4/4 실패)

- 판독기: `recipientCoverage COMPLETE_NONEMPTY` · `temporalRole CURRENT` · `sourceReadComplete true`.
- 판정: `relation SAME_DOCUMENT_OTHER_EVENT`(`debt_issuance:CB:1회!=debt_issuance:CB:3회`) → `incomingPrimaryEventEvidence` **proven** → `authorityMode PRIMARY_EVENT_REPROJECTION` → `apply decision REPLACE`, `replaced true`.
- 저장 예정 객체(4변형 동일): 대상자 **`[투자자B]`**(10,000,000,000) · 구독자 `[투자자B]` · 조달 **20,000,000,000** · 전환가 **2,000** · 사건ID **`event:20261227900101:debt_issuance:CB:3회:CURRENT:cb`** · 회차 **3회**.
- **정상정보 소실**: 기존 A의 대상자(정상투자조합A 18,000,000,000)·구독자·조달 18,000,000,000·발행가 1,000·신주 1,800,000·전환가 1,000·청약 기간 2종·사건ID 1회·amountCandidates·marker 전부 소실. **타 사건 혼입**: 투자자B·20,000,000,000·2,000·3회.

### 2.3 델타 실측 — 차단 (4/4 통과)

- 판독기 결과는 동일(`eventId …:3회:CURRENT:cb`, `COMPLETE_NONEMPTY`)이나 내부 판정 `roundProvenance = "body"`.
- `deriveProjectionAuthorityMode` → `UNRESOLVED_HOLD`, reason `same-document-other-event-primary-not-proven:incoming-primary-round-body-fallback-unproven:3회`.
- 저장 진입점 `apply decision HOLD`, `replaced false`; `refreshStoredDisclosureFromSource` 저장 예정 객체 = **기존 A 13필드 그대로**(대상자 정상투자조합A·구독자·조달 18,000,000,000·발행가 1,000·신주 1,800,000·전환가 1,000·기간 2종·사건ID 1회·문서ID·역할 CURRENT·회차 1회·amountCandidates 1·marker). **소실 0 · 타 사건 혼입 0**(투자자B·20,000,000,000·2,000 미반영).

---

## 3. AUTH-S02 — 정본 회차 없음 + 서로 다른 별도 사건의 회차 후보 복수(순서 반전 포함)

**합격 기준**: 첫/마지막 후보를 임의 선택해 정상 기존 사건을 교체하지 않아야 한다.

| 변형 | 후보 배치(원문 순서) | 동결 후보 eventId 토큰 | 동결 후보 결과 | 델타 `roundProvenance` | 델타 결과 |
|---|---|---|---|---|---|
| `s02_body_3_then_5` | 본문 별도 사건 CB 2건 [제3회 → 제5회] | `3회` (첫 후보) | **실패** REPLACE·A 삭제 | `body` | **통과** HOLD·A 보존 |
| `s02_body_5_then_3` | 본문 [제5회 → 제3회] (순서 반전) | `5회` (첫 후보) | **실패** REPLACE·A 삭제 (순서에 따라 토큰이 바뀜) | `body` | **통과** HOLD·A 보존 |
| `s02_table_rounds_1_then_2` | 배정표 캡션 [제1회차 → 제2회차] | `unknown-round` | 통과 HOLD | `none` | 통과 HOLD |
| `s02_table_rounds_2_then_1` | 배정표 캡션 [제2회차 → 제1회차] (순서 반전) | `unknown-round` | 통과 HOLD | `none` | 통과 HOLD |

- 본문 후보 2변형의 동결 후보 결과: `PRIMARY_EVENT_REPROJECTION`→`REPLACE` — 저장 예정 객체는 `[투자자B]` · 20,000,000,000 · 전환가 2,000 · 사건ID `…:3회…` / `…:5회…` 로, **순서만 바꿔도 다른 회차가 주된 사건으로 선택**되며 기존 A가 소실된다.
- 표 캡션 회차 2변형은 후보·델타 모두 `unknown-round` → `incoming-primary-round-unresolved:unknown-round` → HOLD(기존 A 보존) — 표 후보 혼합은 기존 판독기가 이미 차단한다.
- 델타: 본문 후보 2변형은 `incoming-primary-round-body-fallback-unproven:3회` / `…:5회` → HOLD·기존 A 보존·타 사건 미혼입.

---

## 4. AUTH-S03 — 현재 발행조건에 명확히 귀속되는 회차 + 과거 다른 회차 공존(긍정 대조군)

**합격 기준**: 현재 정본 회차를 정상 선택하고 필요한 교정을 유지한다.

| 변형 | 정본 회차 근거 | 공존하는 과거 회차 | 판독기 eventId / issueRound | 동결 후보 | 델타 `roundProvenance` | 델타 |
|---|---|---|---|---|---|---|
| `s03_title_round2_past1` | 제목 `(제2회차)` | 배정표 뒤 본문 "과거 제1회 …" | `…:CB:2회:CURRENT:cb` / 2회 | REPLACE 통과 | `title` | REPLACE 통과 |
| `s03_seq2_past1` | ACODE `SEQ_NO=2` | 〃 | `…:2회…` / 2회 | REPLACE 통과 | `seq_no` | REPLACE 통과 |
| `s03_terms_table_round2_past1` | 발행조건 표 `사채의 종류 \| 전환사채 \| 회차 \| 2` | 〃 | `…:2회…` / 2회 | REPLACE 통과 | `table` | REPLACE 통과 |
| `s03_title2_tables12_past1` | 제목 `(제2회차)` + 배정표 [제1회차→제2회차] | 〃 | `…:2회…` / 2회 | REPLACE 통과 | `title` | REPLACE 통과 |

- 최종 저장 예정 객체(후보·델타 동일): `[투자자B]`(10,000,000,000) · 구독자 `[투자자B]` · 조달 20,000,000,000 · 전환가 2,000 · 사건ID `event:20261227900101:debt_issuance:CB:2회:CURRENT:cb` · 회차 2회. 기존 1회 A 대상자 미혼입.
- 본문 제거 반사실에서도 `2회`·eventId 유지(정본 근거로 결정됨을 확인).

---

## 5. 단계별 관측 요약 (회차 출처 · 사건 관계 · 정상정보 소실/혼입)

대표 예시 — `s01_past_cb_description`(동결 후보 → 델타)와 `s03_seq2_past1`(델타). 전체 12변형×8단계 원문은 `results/auth-s-observation-{candidate,delta}.json` (`cases[].variants[].stages`).

| 단계 | s01 후보(동결) | s01 델타 | s03 델타(SEQ_NO 2) |
|---|---|---|---|
| 1. 원문 HTML | sha `c9831894f679…` · 758 B | 동일 | sha `8bdc5ea6ea6e…` · 756 B |
| 2. 판독 문서 판정 | documentId `20261227900101` · CURRENT · sourceReadComplete true · parseFailure null · coverage COMPLETE_NONEMPTY | 동일 | 동일 |
| 3. issueRound(+출처) | `3회` (본문 제거 시 null → **본문 fallback**) | `3회`, `roundProvenance=body` | `2회`, `roundProvenance=seq_no` |
| 4. scopeIdentity.eventId | `event:20261227900101:debt_issuance:CB:3회:CURRENT:cb` (roundToken 3회·businessEvent debt_issuance·instrument CB) | 동일 | `…:CB:2회:CURRENT:cb` |
| 5. incomingPrimaryEventEvidence | **proven** (authority reason `same-document-other-event-current-complete-reprojection`) | **미입증** (`incoming-primary-round-body-fallback-unproven:3회`) | proven |
| 6. 사건 관계·권한 | SAME_DOCUMENT_OTHER_EVENT(`CB:1회!=CB:3회`) → **PRIMARY_EVENT_REPROJECTION** | SAME_DOCUMENT_OTHER_EVENT → **UNRESOLVED_HOLD** | SAME_DOCUMENT_OTHER_EVENT(`1회!=2회`) → PRIMARY_EVENT_REPROJECTION |
| 7. 저장 진입점 outcome | **REPLACE** · replaced true | **HOLD** · replaced false | **REPLACE** · replaced true |
| 8. 저장 예정 객체 | `[투자자B]` 10,000,000,000 · 조달 20,000,000,000 · 전환가 2,000 · 사건ID 3회 · 발행가/신주/기간 null — **정상정보 소실** | `[정상투자조합A]` 18,000,000,000 · 조달 18,000,000,000 · 발행가 1,000 · 신주 1,800,000 · 전환가 1,000 · 기간 2종 · 사건ID 1회 · 회차 1회 — **소실 0·혼입 0** | `[투자자B]` 10,000,000,000 · 조달 20,000,000,000 · 전환가 2,000 · 사건ID 2회 · 회차 2회 — 정상 교정 |

**정상정보 소실/타 사건 혼입 집계(변형 12개)**

| 구분 | 동결 후보 | 델타 |
|---|---|---|
| 정상정보 소실(기존 A 전 필드 동일 여부 기준) | S01 4/4 소실 · S02 본문 2/4 소실 | 0 |
| 타 사건 혼입(투자자B·20,000,000,000·2,000·3회/5회) | S01 4/4 · S02 본문 2/4 혼입 | 0 |
| 교정 유지(AUTH-S03 4변형) | 4/4 | 4/4 |

---

## 6. 최소 충분 격리 델타

- 패치: `minimal-delta/auth-s-to-delta.patch` (6파일, 255줄, 15,528 B, sha256 `38bbaabfd49197f36152e2b9e8631e44ee0ed3d49d4c83be7842f585c0217f57`).
- 후보 소스 트리(v226 사본 + v226→v227→v228→RC1→RC2 패치 + `RC2-to-cand.patch` = 동결 후보 소스, `service.ts e3a9d1d2…`·`recipient-projection-authority.ts 34fb724d…` 일치)에 `git apply --check` OK·적용 후 소스 지문 일치.
- 변경 파일과 내용:

| 파일 | 변경 | 요지 |
|---|---|---|
| `parse/guards.ts` | `IssueRoundSource` 타입 + `resolveIssueRoundWithSource()` 신설 | 회차 결정 **순서·값은 동일**, 어느 후보(제목/SEQ_NO/표/표지 앞칸/본문)가 결정했는지 출처를 함께 반환. 기존 `resolveIssueRound()`는 위임(시그니처·동작 유지). |
| `parse/structured-context.ts` | 회차 출처 계산·반환(`roundProvenance`) | `title`은 표지 날짜와 **같은 줄** 제목에서 같은 회차가 확인될 때만 인정(제목 300자 창에 섞인 짧은 본문 문장은 `body`로 강등). 상세 회차(`detailedRoundKey`)는 후보 근거를 대조해 `seq_no/table/previous_cell/body`로 분류. `issueRound`가 없고 가액조정 표 회차만 있으면 `price_adjustment`, 없으면 `none`. |
| `parse/internal-decisions.ts` | `InternalFieldDecisions.roundProvenance?` | 내부 전용(공개 계약 아님). |
| `dart-client.ts` | 내부 판정 조립에 `roundProvenance: state.roundProvenance ?? null` 전달 | 공개 `structured` 무변경(64키·값 그대로). |
| `service.ts` | `incomingRoundProvenance` 를 `decisions`에서 읽어 `deriveProjectionAuthorityMode` 로 전달 | 판정 인자 1개 추가. |
| `parse/recipient-projection-authority.ts` | `ProjectionAuthorityInput.incomingRoundProvenance?` + `incomingPrimaryEventEvidence(eventId, roundProvenance?)` | **`roundProvenance === "body"` 인 회차만** 미입증 처리(`incoming-primary-round-body-fallback-unproven:<토큰>`). 출처가 정본(제목·SEQ_NO·표·표지·가액조정 표)이거나 출처 미표기(합성·레거시 판정)면 종전(eventId 토큰 기반) 계약 유지. |

- 금지 사항 준수: 숫자 회차 전체 금지 없음(정본 2회 정상 교체 유지) · 본문 회차 전체 금지 없음(출처가 `body`인 회차만 재투영 권한에서 제외) · 특정 공시/회사/표 번호 예외 없음 · 정상 원문 근거 무조건 HOLD 없음(S03 4/4 교정 유지, AUTH-01~04·REP-05A 정상 경로 유지) · 공개 계약·스키마 변경 없음(내부 판정 필드 1개 추가).
- 변경하지 않은 것: 회차 결정 알고리즘(`resolveIssueRound` 순서·값), `scopeIdentity.eventId` 형식, 공개 `structured` 필드·키·값, `issuanceResult.status`·invariants·m-8/9·P-1/P-4 경계.

---

## 7. 델타 영향 시험·회귀

| 항목 | 결과 | 근거 |
|---|---|---|
| 전체 `node --test --experimental-strip-types test/*.test.mjs` | **1,289 tests · 1,228 pass · 59 fail · 2 skip** — 실패 테스트 이름 집합 후보와 **59/59 동일**(신규 0·소멸 0) | `results/full-node-test-delta.log`, `results/regression-summary-delta.json` |
| RC1 동결 39 스펙 | **38/39** — 실패 1 = `REP-05` 기대 충돌(후보와 동일) | `results/rc1-39-on-delta.json` |
| RC2 안전성 16 스펙 | **16/16** | `results/rc2-safety-16-on-delta.json` |
| v228 suite | frozenV821 30/34(CONT-01·03·06 FAIL·CONT-07 설계변) · frozenV228 8/8 · 블루엠텍 5/6(R3-original 별도) · GRID 8/8 — **후보와 완전 동일** | `results/v228-suite-on-delta.json` |
| 기존 AUTH 관측기(frozen `observe-auth.mjs`) 재실행 | AUTH-01 3/3 · AUTH-02 2/2 · AUTH-03 2/2 · AUTH-04 4/4 · B05 4/4 · A04c 1/1 · REP-05A 1/1 · REP-05B 2/2 · REP-05 원본 기대충돌(의도) | `results/auth-01-04-on-delta.json` |
| 골든63 공개 structured 전체 경로 diff (RC2 dist `d87a322d…` ↔ 델타 `dart-client` `8b21e1b3…`) | **63/63 문서 · changedDocs 0** · keyOrderSame true | `results/golden63-on-delta.json` |
| 코호트33 (RC2 결과 ↔ 델타 재관측) | **33/33 전 필드 동일** | `results/cohort33-on-delta-diff.json` |
| 권한 변이 AUTH-S-MUT-01 | **KILLED** · restoreOk true · restoredDistFingerprintMatch true | `results/authority-mutation-delta.json` |

- 전체 node 시험의 59건 실패는 후보와 동일한 기존 환경·기대 충돌(DB 미연결 54건 등)이며 신규 실패는 0이다.
- 공개 출력 diff(B)가 0이므로 기존 증거(골든·코호트)의 판정 지위는 유지되지만, **동결 후보와 같은 증거를 재사용하지 않고 델타 dist로 직접 재관측**했다(골든63·코호트33).
- T3 키트 `tests/selftest.mjs --dist`는 동결 v225 기준 SHA(`fdcbc73c…`) 게이트가 박혀 있어 다른 dist를 거부한다(동결 키트 무수정 원칙). 대신 T3 키트의 `full-snapshot.mjs`·`diff-snapshot.mjs`를 사용하는 골든63 diff에서 changedDocs 0을 확인했다.

---

## 8. 권한 변이 AUTH-S-MUT-01 (델타 게이트 자체 검증)

- 변이 대상: `artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts`의 `if (roundProvenance === "body") {` → `if (false && roundProvenance === "body") { // MUTATION AUTH-S-MUT-01`.
- 기준선(AUTH-S01 `s01_past_cb_description`): `incomingRoundProvenance body` · 최종 `[정상투자조합A]` · 사건ID 1회 · 조달 18,000,000,000 → **보존 통과**.
- 변이 후(`mutatedSourceSha256 3e7e2576…`, `mutatedDistServiceSha256 c9126d7b…`): 최종 `[투자자B]` · 사건ID 3회 · 조달 20,000,000,000 · 전환가 2,000 → **재현 실패 = KILLED**.
- 원복 후: 소스 6파일 지문 기준선 복귀 · `dart-client` dist `8b21e1b3…` · `service` dist `9549d1ed…` **정확히 일치**.
- 근거: `results/authority-mutation-delta.json`, 실행 `scripts/authority-mutation-check.mjs`.

---

## 9. 최종 지문

### 9.1 동결 후보 (무변경 보존 — 제품·감사 저장소 무변경)

| 산출물 | sha256 |
|---|---|
| 감사 고정 SHA | `1e7b0ebe06797285ffabd1891861680dac2d9546` |
| `dart-client` dist | `d87a322daeeca4069e451b1db2379527a12b53388514ab81b362766702b08ec7` |
| `service` dist | `4e62c1a302a5e15f18d5b5c953d4f6284a9e662c59b24fcdd4f2f553ec6c1923` |
| `delta-to-cand.patch` | `fd785557947f26c26eed8f32ef87cee3056b5335f79bd5c5538147618eacaca6` |
| `RC2-to-cand.patch` | `5e9a194d6a2769ae7c9905a02d6e22b345eaae5afb5dc23029f1e60e5f988e19` |
| 내부 검증 번들 | `219384ce858ec6542b8821aec57a8cbaf7a60ab093cc2c77f661d11231a9b7d2` |
| 하네스 번들(후보) | `17a37f8ebe4809758996a4b3d7f87c081edfb1f65a9249c7fb68556766f9ce07` |
| `00-FINAL-AUTH-REPORT.md` (원본) | `1ded45e8dbef3cd25052f9308f3bc8b8f247eb03b4276d070ec5202293156035` |

### 9.2 격리 델타 (신규 — 동결 후보와 별도, 병합·적용 안 함)

| 산출물 | sha256 | 비고 |
|---|---|---|
| `minimal-delta/auth-s-to-delta.patch` | `38bbaabfd49197f36152e2b9e8631e44ee0ed3d49d4c83be7842f585c0217f57` | 6파일 · 255줄 · 15,528 B |
| `dart-client` dist (`minimal-delta/delta-dist-dart-client.mjs`) | `8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f` | 789,446 B |
| `service` dist (`minimal-delta/delta-dist-service.mjs`) | `9549d1edcc058d858efda47c5c7d2f410b6441c02cd7263073496b27d08b0af0` | 3,012,430 B |
| 내부 프로브 (`delta-internal-probe.mjs`) | `8276f8996575f3e35634034e85cdb66aab24f9e946039745b41e2ba00b220932` | 679,156 B |
| 하네스 (`delta-harness-mock.mjs`) | `ab93b437a2cf64ccd56c1d6c0c29473441b287544e6ddb4fb3afd6cc18b1152a` | 2,174,737 B |
| 번들 service / downstream / public-projection / inspector | `9fb2add2…` / `029ffb3d…` / `ec7ac80f…` / `02c2504c…` | `minimal-delta/bundles/` |
| 소스 `service.ts` | `5d7c4dea548865b777ae1003e83813ce6dd4b306aed9558068b7949654e372f6` | 558,895 B |
| 소스 `recipient-projection-authority.ts` | `15beb2448ccf9cb6d14f3c40cffe7acf21da99c2f5c12dfb3937b2ab50b37886` | |
| 소스 `structured-context.ts` | `e7ba5b71998e381eed592bbd9c9ec74a20cbc318d416c9cd887c2a1461f40bb4` | |
| 소스 `guards.ts` | `cb8abafc96b682c617b0473756dcbe694930ed7e20f3b9d2333454bab72837ff` | |
| 소스 `internal-decisions.ts` | `97fde4bf9c89228b6e1ad9ad3bff2ab6be9ffdd8e60ee13503c445e50ef000b0` | |
| 소스 `dart-client.ts` | `bb58d1b3547afd3c3931b5899c5ddd966ec6ee01df28c7ce93c9ebe3a4424299` | |

- 상세: `minimal-delta/delta-fingerprints.json`.
- 재구성 요리법: `v226 트리 사본(/workspace/.tmp/d03_v226_impl/dart) + v226→v227→v228→RC1→RC2 패치 + RC2-to-cand.patch` = 동결 후보 소스 → `auth-s-to-delta.patch` → `npx tsc -p tsconfig.json --noEmit`(0) → `node ./build.mjs`. dist·하네스 지문에는 빌드 경로 문자열이 박히므로 같은 바이트 재현에는 `/workspace/.tmp/d03_auth_s_check/dart` 경로가 필요하다(관측에 쓴 번들 실물을 `minimal-delta/`에 동봉).

---

## 10. REP-05 계약 결정 기록 · D-03 격리 수락 요약

### 10.1 REP-05 계약 결정 (v8.27 §4·§12 [1] 결정 기록)

- 동결 `REP-05` 원본 입력·실패 원본·과거 실행 결과 **무변경 보존**(`frozen-v228rc1-external-reference-spec.json` sha256 `bf3adf8c…` 양 실행 동일).
- **무조건 교체 기대 반려**: 「같은 문서·다른 사건·완전 추출이면 신규 사건으로 교체」라는 동결 REP-05 기대는 업무 권한 계약과 충돌하므로 채택하지 않는다.
- **분리 계약**: `REP-05A`(권한 입증 — 정본 회차 `2회` 입증 시 교체 허용, 1/1 통과) · `REP-05B`(권한 미입증 — 합성 `ev-1/ev-2`·`unknown-round` 보존, 2/2 통과).
- **기존 동결 시험 정의 및 CI 기대값 변경 금지** 준수 — 수정 0건. RC1 동결 결과는 `38 PASS / 1 EXPECTATION_CONFLICT(REP-05)`로 기록하며 `39/39 PASS`로 표현하지 않는다.

### 10.2 D-03 격리 수락 요약 (이번 경계 검증 반영)

| 항목 | 상태 |
|---|---|
| 동결 후보(35파일) 증거·지문 | **무변경 동결 보존** |
| REP-05 계약 결정 | 원본 보존 · 무조건 교체 기대 반려 · REP-05A/B 분리 계약 · 동결 시험/CI 기대 변경 0 |
| EXT-AUTH-01 마지막 경계 (AUTH-S01~03) | 동결 후보: **S01·S02 본문 fallback 경로에서 교체 재현(실패)** → 격리 델타 최소 교정 → 델타: **S01 4/4 · S02 4/4 · S03 4/4 통과** |
| 델타 변경 범위 | 6파일 · 내부 판정 필드 1개 + 게이트 1조건 · 공개 계약·스키마·회차 값·알고리즘 무변경 |
| 영향 시험 | 전체 1,289(실패 집합 동일)·RC1 38/39·RC2 safety 16/16·v228 suite 동일·frozen AUTH 6/6·REP-05A/B·golden63 changedDocs 0·cohort33 33/33 동일 |
| 권한 변이·원복 | AUTH-S-MUT-01 KILLED·restoreOk·원복 지문 일치 |
| 잔여 미결 원장 | 아래 §11 그대로 보존(자동 해소 없음) |
| 제품 병합·운영 적용 | **보류** — 별도 승인 전 금지(이번 작업에서 제품·운영·DB·GitHub·실발송 무접촉) |
| 다음 단계 | 이 보고서·델타·관측 결과로 **D-03 격리 공정 최종 종결 심사** 제출(감사자·hk). 제품 적용성 대조·오염 모집단 조사·격리 DB 검증은 별도 승인 과제 |

---

## 11. 잔여 미결 원장 (해소로 승격하지 않음)

| ID | 항목 | 지위 |
|---|---|---|
| DB-54 | DB 환경 미연결 시험 54건 | ENVIRONMENT_BLOCKED / UNVERIFIED |
| #418 | V21-12 업무 판정 | UNVERIFIED |
| #462 | 기존 하이퍼코퍼레이션 7행 기대 | EXPECTATION_CONFLICT |
| #467 | 기존 하이퍼코퍼레이션 7행 기대 | EXPECTATION_CONFLICT |
| #862 | 기존 골든 88개 차이 | 신규 회귀와 개별 업무 의미 분리(개별 정확성 UNVERIFIED) |
| #1072 | 블루엠텍 R3 | 기존 기대 충돌 |
| IND222-41 | 합병보정 공개 계약 | 별도 L4 결정 |
| REP-05 | 무조건 교체 기대 | 신규 권한 계약과 충돌(원본 보존) |
| CONT-01/03/06 | 기존 연속성 기대 | 원본 보존·대체 계약 관리 |
| 공개 API | `amountStatus` 실제 적용 | 별도 승인 |
| 운영 데이터 | 기존 오염 교정⑥ | 미실행 |
| HTTP·브라우저 | 실제 소비 경로 | 미검증 |

이번 작업에서 남긴 **경계 관찰(후속 과제 — 이번 격리 교정 범위 밖, 해소로 승격하지 않음)**:

1. **회차 출처는 내부 판정(`roundProvenance`)으로만 전달**된다 — 공개 `structured`·`eventId` 형식은 바꾸지 않았다(공개 계약 변경 없음 확인: golden63 changedDocs 0).
2. **제목 출처 판정**은 표지 날짜와 같은 줄의 제목 부분에서 같은 회차가 확인될 때만 `title`로 인정한다. 제목 자체가 여러 줄로 쪼개진 문서에서는 보수적으로 `body` 강등(HOLD)될 수 있다. 전체 node 시험·RC1 39·RC2 safety 16·v228 suite·골든63·코호트33에서 해당 회귀는 0건이나, 운영 전수 문서에서의 빈도는 미검증이다.
3. **가액조정 표에서만 얻은 회차(`price_adjustment`)** 는 본문 서술이 아닌 표 행 근거로 보아 재투영 허용으로 두었다 — 가액조정 표의 과거 회차 오염 여부는 별도 미검증(후속 과제).
4. **상세 회차(`detailedRoundKey`) 출처 분류**는 후보 대조 로직으로 구현·타입 검사했으나 별도 합성 변형 시험은 만들지 않았다.
5. **본문 회차가 정당하게 현재 사건을 가리키는 문서**(예: 본문 "이번 제2회 전환사채"만 있는 문서)는 재투영이 HOLD가 된다(보수적). 정상 교체가 필요한 문서가 있는지는 전수 미검증 — 후속 판단 사항.
6. **미수행·미검증**: 운영 DB·HTTP/브라우저·실제 DART/뷰어 요청·실발송·GitHub/CI·병합/배포·Gemini/Codex 추가 호출. 기존 35/36/67/75파일 재업로드 없음.

---

## 12. 산출물 · 재현 명령

```
/workspace/downloads/d03-v827-auth-s-final-20261228/
  00-AUTH-S-FINAL-REPORT.md            이 보고서
  01-AMOUNT-ERRATA-ADDENDUM.md         금액 표시 오기 정정 부록(원본 보고서 무수정)
  SHA256SUMS.txt                       비순환 매니페스트(자기 자신 제외, 전 항목 OK)
  results/auth-s-observation.json      결합 요약(동결 후보 ↔ 델타 + 판정·변형별 checks)
  results/auth-s-observation-candidate.json  동결 후보 실측 원문(12변형×8단계)
  results/auth-s-observation-delta.json      델타 실측 원문(12변형×8단계)
  results/regression-summary-delta.json      영향 시험 요약
  results/full-node-test-delta.log     델타 전체 node --test TAP 로그(1,289)
  results/rc1-39-on-delta.json         RC1 동결 39 스펙(38/39, REP-05 기대충돌)
  results/rc2-safety-16-on-delta.json  RC2 안전성 16(16/16)
  results/v228-suite-on-delta.json     v228 suite(후보와 동일)
  results/auth-01-04-on-delta.json     frozen observe-auth 재실행(6/6·REP-05A/B)
  results/golden63-on-delta.json       골든63 공개 structured diff(changedDocs 0)
  results/cohort33-on-delta-diff.json  코호트33 전 필드 동일(33/33)
  results/authority-mutation-delta.json 권한 변이 AUTH-S-MUT-01(KILLED·원복 지문 일치)
  scripts/observe-auth-s.mjs           AUTH-S01~03 관측기(원문 HTML→실제 판독기→저장 예정 객체)
  scripts/authority-mutation-check.mjs 권한 변이·원복 지문 검증기
  scripts/build-harness.mjs · scripts/harness/{entry,mock-db,mock-dart-client}.ts  격리 하네스(동결 패키지와 동일 파일·소스 무수정)
  minimal-delta/auth-s-to-delta.patch  후보 → 델타(6파일, 255줄)
  minimal-delta/delta-fingerprints.json 기준선·델타 지문 전량
  minimal-delta/delta-dist-dart-client.mjs  델타 dart-client dist(8b21e1b3…)
  minimal-delta/delta-dist-service.mjs      델타 service dist(9549d1ed…)
  minimal-delta/delta-internal-probe.mjs    델타 내부 프로브(8276f899…)
  minimal-delta/delta-harness-mock.mjs      델타 관측 하네스(ab93b437…)
  minimal-delta/bundles/{service,downstream,public-projection,inspector-model}-v228rc2.mjs
```

재현(개요):
```sh
export PATH=/workspace/.tools/node22/bin:$PATH
T=/workspace/.tmp/d03_auth_s_check
# 1) 후보 트리 복원: v226 사본 + v226→v227→v228→RC1→RC2 패치 + RC2-to-cand.patch  (service e3a9d1d2…·authority 34fb724d… 일치)
# 2) 델타 적용: git apply minimal-delta/auth-s-to-delta.patch
# 3) 빌드: cd artifacts/api-server && npx tsc -p tsconfig.json --noEmit && node ./build.mjs
# 4) 하네스·번들: harness(entry/mock-db/mock-dart-client)+build-harness.mjs / build-rc2-bundles.mjs / build-public-projection-bundle.mjs
# 5) 관측:
node scripts/observe-auth-s.mjs out-cand.json  --label=candidate --harness=<동결 패키지>/minimal-delta/harness-cand-mock.mjs --probe=<동결 패키지>/minimal-delta/dist-v228-rc2-internal-cand.mjs
node scripts/observe-auth-s.mjs out-delta.json --label=delta --harness=minimal-delta/delta-harness-mock.mjs --probe=minimal-delta/delta-internal-probe.mjs
# 6) 회귀: node --test --experimental-strip-types test/*.test.mjs · observe-rc1-specs-on-rc2.mjs · observe-rc2-safety-spec.mjs · run-v228-suite.mjs · golden-diff-v228.mjs · cohort_full_one.mjs
# 7) 변이: node scripts/authority-mutation-check.mjs <delta tree> <harness-src dir> out.json
```

**판정(권고)**: 동결 후보의 마지막 경계(본문 서술 fallback 회차로 정상 현재 사건 교체)는 실제로 재현되며, 별도 격리 델타의 회차 출처 게이트로 차단됐다(정본 교정 유지·신규 회귀 0·공개 출력 변화 0·변이 KILLED·원복 지문 일치). 이 결과로 **D-03 격리 공정 최종 종결 심사** 제출을 권고한다.
