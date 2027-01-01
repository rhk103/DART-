# 🧾 D-03 P2-R10-B — 혼합 소유권 보수적 하한 · 복수 후보 충돌 · 봉투 v3 공시 출처 결박 보고서

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R10-B
- 입력 감사 의견서: `D-03 v8.40` (`/workspace/downloads/d03-v840-audit-reply-20261230.txt`, 3,126줄, sha256 `7ae6ea5b6e62a5c665ebb8d334e74bf6467354c17260dc48c02e95ca30d90556`) — §9.2~9.6(EXT-R9-05~08) · §10(R10B-01~15) · §12~12.1(EXT-R9-09 HT-17 v3)
- 기준선: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경 → `git archive` → `cumulative-r9-from-head.patch`(100파일, `9135b494…`) 적용 = **R9-G 기준선**
- 격리 트리: `/workspace/.tmp/d03_r10b/dart` (태그 `r9g` 위에 R10-B 변경, 작업 후 삭제)
- 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`, PGDG 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) 전용 포트 **55462**, role/db `r10b_test`, 45테이블 리셋
- 산출물: `/workspace/downloads/d03-p2r10-b-ownership-envelope-20261230/` (`r10b-from-r9g.patch`, 본 보고서, `SHA256SUMS.txt`, `results/`, `scripts/`, `logs/`)

---

## 0. 결과 요약

| 항목 | 결과 |
|---|---|
| 수정 파일 | **5개** — `routes/admin/shared.ts` · `routes/admin/power-map.ts` · `routes/admin/reports.ts`(승인된 encode 2곳만) · `lib/correction-history-snapshot.ts` · 신규 `test/d03-r10b-ownership-envelope.test.mjs` |
| 금지 경계 | `parse/*` 0 · `scripts/rollback_guard.mjs` 0 · **DDL 0** · `/workspace/dart` 무변경(HEAD `2d06f523…`, status `?? BLOCKED.md`, `?? reports/` 전후 동일) · IAAS 접촉 0 |
| 패치 | `r10b-from-r9g.patch` — 5파일, 1,534줄, **sha256 `ba18b1223190bc0f5553ef226d5b00e66a1e27f6703efd75a9da2ac0eb713c8c`**(833 insertions / 140 deletions). 깨끗한 `r9g` 클론에 `git apply --check` rc 0 → 적용 결과 5파일 모두 작업 트리와 **바이트 동일** |
| 정적·빌드 | 루트 `tsc --build` exit 0 · api `tsc --noEmit` exit 0 · api `build.mjs` exit 0(194파일) · admin `vite build` exit 0(104파일, Chromium 시험용) |
| 교정 전 반례 재현 | R9-G 기준선 dist(`dart-pre`) + 신규 `d10b_verify` → **0/18 케이스 (5/41 검사)** — 감사 지적 그대로 재현(최소 합계 과대·복사 봉투 통과·v2 자동복원 등) |
| 교정 후 신규 시험 | **18/18 케이스 (41/41 검사) PASS** (실 PG18.7 55462 · HTTP 66회 · egress 0) — `r10b-post`·`r10b-final` 2회 동일 |
| 신규 단위 시험 | `test/d03-r10b-ownership-envelope.test.mjs` **10/10 PASS**(순수 모듈, v3/v2 분리) |
| 변이 | **14/14 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** — 전건 원복(sha 일치: shared `2c00e196…`, snapshot `921d2c15…`, reports `04ef7746…`) |
| 회귀 PASS | r8b 18/18 · FC 16/16 · M05 5/5 · r6b 20/20 · F6 51/51 · F1 7태그 76/76 · unit-admin **358/358** · 저장소 금융정합 9/9 · Chromium 관리자 종단 **15/15** |
| 의도적 계약 전환(실패) | ① 봉투 v2 고정 단언 — r9b 2케이스(R9B-05·07) · W-11/W-12 · r3b E-01 · r2b R2B-07-01a · H-13 · R6C-01/02/03 · 저장소 v2 고정 단위 4파일 16건 ② v2 프로브 기준 HT-01/02/07/08/09/10/18/19/20/21(22건 중 10건). **업무 단언(previous·afterStored·API 값·거부 코드)은 전부 통과**, 실패는 형식(version=2·7키·restorable) 고정뿐 |
| 정리 | PG 55462 정지·`FREE`(`postmaster.pid` 없음) · `/workspace/.tmp/d03_r10b` 삭제 |

---

## 1. 교정 내용 (원인 → 구현)

### 1.1 EXT-R9-05 (BLOCKER, §9.2~9.3) — 명시 근거·미확인 근거 혼재 시 최소 합계 과대 계산

**원인**: `groupedUnits`(명시 소유 단위)의 최소 합계에 `unverifiedUnitsByAmount`(근거 없는 행)의 금액을 **버킷마다 한 번씩 그대로 더했다**. 미확인 행은 이미 확인된 그룹과 같은 금액의 반복일 수 있는데, 그 중복 가능성을 하한에 반영하지 않았다(감사 반례: 명시 60억 + 미확인 60억 → 최소 120억·최대 120억·`PROVEN` 가능).

**교정** (`shared.ts` 집계부, `const jointMin = safeAmountSum([...unitMinValues, ...unresolvedMinValues])`):

| 입력 | 하한 | 상한 | 상태 |
|---|---:|---:|---|
| 명시 그룹 A 60억 | 60억 | 60억 | PROVEN |
| 미확인 60억 1건 | 60억 | 60억 | UNVERIFIED |
| 미확인 60억 2건 | 60억 | 120억 | UNVERIFIED |
| **명시 A 60억 + 미확인 60억 1건** | **60억** | **120억** | UNVERIFIED |
| 명시 A·B 각 60억 + 미확인 60억 1건 | 120억 | 180억 | UNVERIFIED |
| 명시 A 60억 + 미확인 60억 2건 | 60억 | 180억 | UNVERIFIED |
| 같은 소유 근거 70억·90억(충돌) + 미확인 60억 | 130억 | 150억 | CONFLICT |

- 미확인 버킷의 하한은 **그 금액을 주장하는 확인 단위가 없을 때만 1회분** 더한다(같은 금액은 하나의 단위로 중복 가능). 상한은 버킷의 행 수만큼 더한다.
- `totalInvestmentAmount` 는 계속 하한(보수적 최소)이며, 경고 detail 에 최소~최대 범위 문구를 남긴다.

### 1.2 EXT-R9-06 (MAJOR, §9.4) — 동일 물리 행 키의 복수 후보 중 첫 번째만 선택

**원인**: `amountCandidateOwnershipEvidence` 가 `if (!keyed.has(key)) keyed.set(key, evidence)` 로 **첫 후보만** 보관해, 상충 후보가 들어오면 결과가 후보 배열 순서에 의존했다.

**교정**: 후보를 **전부** 보관하고 `resolveConsistencyOwnershipCandidate`(shared.ts L2263)가 판정한다.

```text
ABSENT / UNIQUE / UNVERIFIED / CONFLICT
· 같은 키·같은 근거 반복 → UNIQUE(중복 근거)
· 같은 키·다른 원문 셀·다른 groupId → CONFLICT (CANDIDATE_OWNERSHIP_CONFLICT)
· 같은 셀에 다른 groupId → CONFLICT (SAME_CELL_GROUP_CONFLICT)
· 그룹 이름(groupName)만 → UNVERIFIED (GROUP_NAME_ONLY — 이름으로 소유 단위 확정 금지)
· 같은 이름의 키 없는 행이 복수 → 이름 연결 보류 (NAME_CONNECTION_AMBIGUOUS)
```

**도달성 고지(정직)**: 관리자 검증 입력에는 `amountCandidates` ↔ 행 신원 병합 계약(`DUPLICATE_ARRAY_IDENTITY`, 약한 신원→키 있는 행 연결 금지, GROUP_TOTAL 후보 행은 HELD)이 이미 있어 **같은 키 상충 후보는 입력 단계에서 거부**된다. 따라서 HTTP 실측(R10B-03/04)은 **저장본에 남아 있는 상충 후보**에 무관 정정을 가해 CONFLICT 보존·후보 순서 독립(경고 신원 동일)을 확인하는 방식으로 했고, 첫 후보 자동 선택 경로가 없음을 함께 단언했다.

### 1.3 EXT-R9-07 (MAJOR, §9.5) — 근거 충돌 판정이 조달액 초과 여부에 종속

**교정**: 두 축을 분리했다.

- 금액 근거 일관성: `ownershipEvidenceStatus` = `PROVEN | UNVERIFIED | CONFLICT`
- 조달 대비 합계: `fundingComparison` = `WITHIN | POSSIBLE_EXCESS | DEFINITE_EXCESS | UNKNOWN`

경고 생성 조건을 `if (comparedMax > limit || conflictEvidence)` 로 바꿔 **조달액 이내라도 근거 충돌이면 경고를 만든다**(R10B-08: 200억 조달·70/90억 같은 셀 충돌 → `WITHIN` + `CONFLICT` 400). 충돌이 `UNVERIFIED` 로 덮이지 않는다(R10B-07). 금액이 없는 HELD 행의 상충 근거도 `scopeReason: "ownership_evidence_conflict"` 로 독립 보고한다.

### 1.4 EXT-R9-08 (MAJOR, §9.6) — 안전 정수·확인 표지 신원 잔여 공백

| 문제 | 교정 |
|---|---|
| ① 안전 합계 실패 후 부동소수점 합계를 확정 필드에 사용 | `totalInvestmentAmount: number \| null` — 안전 정수가 아니면 **필드 자체를 기록하지 않고** 비율도 계산하지 않는다(`safeAddAmount` L2088) |
| ② 물리 중복 제거 **전** 안전 정수 검사 | 합계 검사를 **소유 단위 축약 뒤**로 옮겼다 — 같은 셀 5,000조×2(행 합 1경 초과)도 단위 합 5,000조는 안전 정수 → 불필요 보류 없음(R10B-10) |
| ③ 선언 비율 경고의 신원에 분모 후보 목록 누락 | `denominatorCandidateTimepoints`(정렬 토큰)를 선언 비율 경고 신원에도 결박하고 후보 목록을 응답에 포함 — 같은 금액·다른 역할이면 새 신원(R10B-12) |
| ④ `safePositiveRevision` 이 `Number.isInteger`(2^53 이상도 참)·증가 상한 없음·생략 건수 누적 의미 불명확 | `Number.isSafeInteger` 로 교체, `bumpSafeRevision`(상한 포화 + `revisionLineage.saturated`), 생략 건수는 **고유 해소 신원 수**로 정의하고 생략 신원 다이제스트 원장(`resolvedWarningIdentityOmittedDigests`, 16 hex, 500 상한)으로 재해소 중복 누적을 막는다(R10B-13/14) |

추가(R10B-15): 같은 이름·같은 금액의 **키 있는 행 + 키 없는 레거시 행**이 공존하면 근거는 보존하되 최소 합계에서 빼고 최대 합계에만 넣는다(`DUPLICATE_LEGACY_ROW_CANDIDATE`).

### 1.5 EXT-R9-09 (BLOCKER, §12~12.1) — HT-17 v2 봉투의 출처 미결박 → 봉투 v3

**원인**: v2 씰은 `submittedDraft·afterStored·source·operation·restoreOfCorrectionId` 만 결박해 **내용 온전함 ≠ 원래 공시에서 생성된 봉투**였다. 다른 공시의 정상 EDIT 봉투를 복사해 행 메타데이터가 맞으면 `verified` 였다(HT-17 `V2_CONTENT_ONLY`).

**교정** (`lib/correction-history-snapshot.ts`, DDL 없음):

- `encodeCorrectionHistoryEnvelope` 가 `originReceiptNo`·`originDisclosureId` 를 받으면 **v3 봉투**를 만든다 — 코어 키 8개 + `integrity`, 씰 도메인 `…envelope/v3`. 출처를 한쪽만 주면 `ORIGIN_PROVENANCE_ABSENT` 로 인코딩 거부(부분 출처 금지).
- `decodeCorrectionHistoryRecord` 가 v3 를 해독해 `envelopeVersion: 3`, `originReceiptNo`, `originDisclosureId` 를 돌려주고, v3 는 허용 키·필수 키·씰을 v3 도메인으로 검증한다(v2 에 출처 키를 덧붙이면 `UNEXPECTED_ENVELOPE_KEY`, 출처를 바꾸면 `ENVELOPE_INTEGRITY_MISMATCH`).
- `evaluateDirectAttribution`(L660~)이 v3 에서 **행의 `receiptNo`·`disclosureId` 와 봉투 출처를 대조**한다 → 불일치 `ORIGIN_PROVENANCE_MISMATCH`, 행 공시 id 부재 `ORIGIN_PROVENANCE_ABSENT`.
- `describe`/`resolve`: v3 는 `attributionBinding: "V3_ROW_BOUND"`, 과거 v2 는 내용 스냅샷 표시(`DIRECT_SNAPSHOT`)는 유지하되 `restorable: false`·`restoreBlockedReason: "UNVERIFIED_LEGACY_V2"`, `resolve` 는 `unverified/UNVERIFIED_LEGACY_V2` 로 **자동 쓰기 복원만** 거부한다(조회 가능).
- 라우트: `reports.ts` encode 2곳(EDIT·RESTORE)·`power-map.ts` encode 1곳이 **생성 시점 행의 접수번호·공시 id**를 넘겨 신규 쓰기가 전량 v3 가 된다.

**v3 설계안 A/B 판단(§12.1 기술 의견 수용)**: 안 A(봉투 내부 결박, 무DDL)를 최소 충분 변경으로 택했다 — DDL·마이그레이션 0, 백업·롤백 가드 형식과 정합. 안 B(관계형 계보)는 스키마·백업 범위 변경과 HK 승인이 필요해 이번 라운드에서 채택하지 않았다.

---

## 2. 신규 시험 `d10b_verify.mjs` (실 PG18.7 55462 · HTTP)

| ID | 시험 | 교정 전(R9-G) | 교정 후 |
|---|---|---|---|
| R10B-01 | 명시 60억 + 미확인 60억(조달 100억) → 60~120억·하한 60%·UNVERIFIED·POSSIBLE_EXCESS | FAIL(최소 120억) | PASS |
| R10B-02 | 명시 그룹 2개 60+60 + 미확인 60 → 120~180억·DEFINITE_EXCESS | FAIL | PASS |
| R10B-03 | 저장본의 같은 키·다른 셀 상충 후보 → CONFLICT 보존(CANDIDATE_OWNERSHIP_CONFLICT)·WITHIN 대신 UNKNOWN | FAIL | PASS |
| R10B-04 | 후보 순서 반전 → 경고 신원·상태 동일 | FAIL | PASS |
| R10B-05 | 같은 셀·다른 groupId → SAME_CELL_GROUP_CONFLICT | FAIL | PASS |
| R10B-06 | 다른 셀·같은 groupName → 이름 병합 없이 120억 PROVEN · 이름만 근거는 GROUP_NAME_ONLY | FAIL | PASS |
| R10B-07 | 그룹 금액 충돌(70/90) + 미확인 60 → CONFLICT 유지(130~150억) | FAIL | PASS |
| R10B-08 | 조달 200억 이내 충돌 → WITHIN + CONFLICT 독립 보고 · 거부 시 무변경 · ack 저장 200 | FAIL | PASS |
| R10B-09 | 이름 동일 키 없는 행 2개 → 병합 신원 거부(이름 확정 0) · 그룹명만 근거 2행 → UNVERIFIED 60~120억 | FAIL | PASS |
| R10B-10 | 같은 셀 5,000조×2(행 합 1경 초과) → 중복 제거 후 안전 정수 → 보류 없음 200 | FAIL | PASS |
| R10B-11 | 안전 합계 실패 → 정확한 합계·비율 미기록 | FAIL | PASS |
| R10B-12 | 분모 후보 역할 변경(issued→paid) → 경고 신원 다름 · NUMERICALLY_EQUIVALENT 표시 | FAIL | PASS |
| R10B-13 | 비안전 revision 표지 → damaged_acknowledgement · 새 확인 후 안전 정수 revision 재기록 | FAIL | PASS |
| R10B-14 | 생략 건수(고유 신원 수): 재구성 10 → 신규 해소 11 → 재발 10 → 재해소 11(다이제스트 11) | FAIL | PASS |
| R10B-15 | 키 있는 행 + 레거시 중복 행 → 최소 10억~최대 20억 · 근거 2행 보존 · ack 저장 200 | FAIL | PASS |
| HT-23 | 다른 공시로 복사된 **v3** 봉투 → ORIGIN_PROVENANCE_MISMATCH · 은닉 · 409 · 무변경 | FAIL | PASS |
| HT-24 | 과거 **v2** 행: 표시 유지·restorable=false·복원 409 UNVERIFIED_LEGACY_V2 · 신규 정정은 v3 | FAIL | PASS |
| HT-25 | v3 인데 행 공시 id 부재 → ORIGIN_PROVENANCE_ABSENT · 복원 거부 · 출처 변조 씰 불일치 | FAIL | PASS |
| 합계 | 18케이스 41검사 | **0/18 (5/41)** | **18/18 (41/41)** ×2회(post·final) |

증거: `results/r10b-pre/r10b-verify.json` · `results/r10b-post/` · `results/r10b-final/`.

---

## 3. 신규 변이 14건 (전수 KILLED)

`scripts/run_r10b_mutations.py` — 앵커 유일성(count==1) 확인 → 교체 → api 재빌드 → `d10b_verify`(실 PG·HTTP) → 지정 케이스 FAIL 확인 → 원복·sha 검증.

| ID | 무력화 대상 | 검출 케이스 | 판정 |
|---|---|---|---|
| R10B-MUT-01 | EXT-R9-05 미확인 금액을 무조건 하한에 더함(교정 전) | R10B-01, 02 | KILLED |
| R10B-MUT-02 | 소유권 상태를 항상 PROVEN | R10B-01, 06, 09 | KILLED |
| R10B-MUT-03 | 같은 단위 복수 금액 충돌 무시 | R10B-07, 08 | KILLED |
| R10B-MUT-04 | 근거 충돌 보고를 초과 여부에 종속(교정 전) | R10B-07, 08 | KILLED |
| R10B-MUT-05 | 레거시 중복 행을 하한에 포함(이중 합산) | R10B-15 | KILLED |
| R10B-MUT-06 | 안전 정수 검사를 축약 전 원본 합계로(교정 전 ②) | R10B-01,02,06,07,09,10 | KILLED |
| R10B-MUT-07 | 안전 합계 실패 시 부정확 합계 기록(교정 전 ①) | R10B-11 | KILLED |
| R10B-MUT-08 | 선언 비율 신원에서 분모 후보 역할 제거(교정 전 ③) | R10B-12 | KILLED |
| R10B-MUT-09 | revision 검사를 `Number.isInteger` 로(교정 전 ④) | R10B-13 | KILLED |
| R10B-MUT-10 | 재발 경고를 생략 원장에서 빼지 않음 | R10B-14 | KILLED |
| R10B-MUT-11 | v3 출처 대조 끔(복사 봉투 통과) | HT-23, HT-25 | KILLED |
| R10B-MUT-12 | v2 자동복원 차단 해제(교정 전) | HT-24 | KILLED |
| R10B-MUT-13 | v3 행 공시 id 부재 판정 끔 | HT-25 | KILLED |
| R10B-MUT-14 | reports 봉투에 출처 미전달(신규 쓰기가 v2 로 회귀) | HT-23, HT-24 | KILLED |

**14/14 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 전건 원복 `restoredIdentical: true`. 증거: `results/mutations-r10b.json`.

투명 고지: 초기 실행에서 MUT-07 앵커 불일치(0건)와 MUT-10 SURVIVED(재발 제거 루프가 먼저 다이제스트를 지워 변이가 no-op)가 있었고, 앵커를 정확한 보호문(재발 제거 루프)으로 고쳐 14/14 KILLED 로 마감했다.

---

## 4. 회귀 (실 PG18.7 55462 · 실 HTTP)

| 시험 | 결과 | 비고 |
|---|---:|---|
| `r8b_verify` (R8B-01~18) | **18/18 (65/65)** | 소유권 계약 변경과 호환 |
| `r7b_fc_verify` (FC-01~16) | **16/16 (65/65)** | |
| `r7b_m05_verify` | **5/5 (12/12)** | |
| `r6b_verify` | **20/20 (70/70)** | |
| `F6` 3경로 | **51/51** (17/17/17) | |
| `F1` 7태그 | **76/76** (S1 9 · S2 11 · S3 14 · S4 15 · S5 9 · S5b 6 · S6 12) | |
| `unit-admin` (dart-admin tsx) | **358/358** (fail 0·skip 0·todo 0) | |
| 저장소 `d03-r8b-admin-financial-scope.test.mjs` (실 PG) | **9/9** | |
| 저장소 `d03-r10b-ownership-envelope.test.mjs` (신규) | **10/10** | |
| Chromium `r6b_admin_consistency_browser` | **15/15** (console 0 · 92.1s) | admin dist 빌드 후 |
| `d10b_verify` | **18/18 (41/41)** | 신규 |

### 4.1 의도적 v3 계약 전환으로 실패한 기존 시험 — 전건 명세 (결정 B: 기존 파일 무수정)

| 시험 | 실패 | 실패 원인(형식 고정) | 업무 단언 상태 |
|---|---|---|---|
| `r9b_verify` R9B-05 | 1검사 | 스크립트가 **수동 v2 봉투**를 만들어 복원 → `UNVERIFIED_LEGACY_V2` | 원천 불일치 거부·정상 경로 등 나머지 통과 |
| `r9b_verify` R9B-07 | 1검사 | 수동 v2 봉투 50건 밖 복원 | 위와 동일 |
| `r7b_verify_w` W-11/W-12 | 2케이스 | DB 봉투 `__d03CorrectionHistory === 2`·키 7개 단언 | previous·afterStored·API 값 단언 통과 |
| `r3b_verify` E-01 | 1검사 | 봉투 v2 형태 단언 | 나머지 통과 |
| `r2b_verify` R2B-07-01a | 1검사 | 봉투 v2 형태 단언 | 나머지 통과 |
| `r5c_h_verify` H-13 | 1검사 | DB 봉투 키 집합 단언 | 나머지 통과 |
| `r6c_verify` R6C-01/02/03 | 3케이스 | v2 씰·7키·manual v2 restorable 단언 | 실제 복원·거부 동작 다수 통과 |
| `r8c_ht_probe` HT-01/02/07/08/09/10/18/19/20/21 | 10/22 | 프로브가 `encode…()`를 출처 없이 호출 → v2 → 자동복원 차단 | 새 계약은 HT-23~25 + R10B 케이스가 실측 |
| 저장소 v2 고정 단위 4파일 | 16건 (r5c 4·r6c 3·r7c 5·r8c 4) | v2 봉투 = verified·restorable·version 2 고정 | 새 계약은 신규 단위 10건이 실측 |

> 즉 실패는 **“v2 봉투를 신뢰 가능한 자동복원 근거로 본다”는 과거 형식 단언**에 한정되며, 이번 라운드가 의도적으로 뒤집은 계약이다. v3 로 만들어진 실제 라우트 경로의 동작은 r8b·F6·r6b·Chromium·d10b 18케이스가 전부 통과한다.

---

## 5. 경계·정리

- `/workspace/dart`: HEAD `2d06f5234018261301610ca72474a69fda299223` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일. 쓰기·커밋·푸시·PR 0, 운영 DB 0, 실 텔레그램 발송 0, 외부 AI 호출 0.
- 외부 통신: PostgreSQL 18.7 공식 PGDG/Debian 패키지 인덱스·`.deb` 다운로드(인덱스 SHA256 대조)뿐. 모든 node·HTTP 시험은 비루프백 egress guard 차단(egress 0), Chromium 라우트 abort.
- PG 55462: 모든 러너 종료 시 `pg_ctl -m fast stop` rc 0, `postmaster.pid` 없음, **포트 FREE**.
- `/workspace/.tmp/d03_r10b` 삭제(잔여 0), `dart-pre`(교정 전 기준선 빌드)도 함께 삭제.

---

## 6. 한계·잔여 (투명 고지)

1. **EXT-R9-06 도달성**: 같은 키 상충 후보는 관리자 입력 검증(병합 신원 계약)에서 이미 거부되어 HTTP 정상 경로로는 만들어지지 않는다. 코드는 상충을 CONFLICT 로 보존하지만, 실측은 저장본에 남은 상충 후보(R10B-03/04)와 같은 셀 교차 충돌(R10B-05)로 했다.
2. **v2 이력의 자동복원 차단**: 기존 v2 행은 조회만 가능하고 자동 쓰기 복원은 불가다. 운영에서 v2 행을 복원해야 하는 절차가 있다면 v3 로 재기록(새 정정) 또는 수동 확인 절차가 필요하다 — 정책 결정 대상.
3. **HT-17 지위 변화**: v3 봉투 경로에서는 복사 봉투가 거부되지만(HT-23), 과거 v2 행은 여전히 내용 기준으로만 표시된다(`V2_CONTENT_ONLY`). HT-17 프로브는 v2 기준이라 실패 10건에 포함된다.
4. **EXT-R9-08 ④ 생략 신원 다이제스트**: 16 hex(64bit) 축약 키로 중복을 판정한다. 충돌 확률은 무시 가능하나 암호학적 유일성 보장은 아니다(상한 500건).
5. **안 B(관계형 계보) 미채택**: DDL·마이그레이션·백업 범위 변경이 필요해 HK 정책 결정 대상으로 남겼다.
6. **전체 `node --test`(219파일)·DB54 51파일 전체·기존 변이 122건 재실행**: 브리프 회귀 목록 밖이라 재실행하지 않았다(승계).
7. **성능**: 소유 단위 집계에 `rowEvidence.find` 를 행 수만큼 호출하는 구간이 있어 대상자 행이 아주 많으면 O(n²)이다(현실 데이터 규모에서는 무시 가능). 후속 정리 대상으로 남긴다.

---

## 7. 산출물

```text
downloads/d03-p2r10-b-ownership-envelope-20261230/
  00-R10B-REPORT.md                     (본 보고서)
  r10b-from-r9g.patch                   (5파일, sha256 ba18b122…)
  SHA256SUMS.txt                        (자기 제외 240파일 — 보고서 포함, sha256sum -c 전건 OK)
  scripts/  d10b_verify.mjs · run_r10b_mutations.py · r6b_run.py · r5g_pg.py · setup_pg.py
  results/  r10b-pre/ · r10b-post/ · r10b-final/ · mut-r10b-*/ · mutations-r10b.json
            reg-{r8b_verify,r7b_fc_verify,r7b_m05_verify,r6b_verify,r3b_verify,r2b_verify,r9b,r6c,h,w,f6,r6b-browser}/
            repo-r10b/ · repo-r10b-final/ · ht-r10b.json · f1/(7태그·unit-admin 358)
  logs/     build-api·build-api-pre·build-admin·initdb·ht·f1-*·unit-admin 등
```
