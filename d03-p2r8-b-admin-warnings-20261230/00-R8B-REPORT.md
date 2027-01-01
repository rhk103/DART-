# 🛡️ D-03 P2-R8-B — 관리자 금융 분모 시점·공동 소유·경고 신원·확인 표지 승계 교정 보고서

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R8-B
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r7-from-head.patch`(`3a77e843…`, 96파일) = **R7-G 기준선** 을 격리 트리 `/workspace/.tmp/d03_r8b/dart`(커밋 `7346b37`, tree `db928b77…`, 1,492파일)에 전개하고, 외부 독립 기술감사 의견서 **`v8.38`**(`d03-v838-audit-reply-20261230.txt`, `4ebaec14…`)의 §9.2~9.4 **`EXT-R7-06`·`EXT-R7-07`·`EXT-R7-08`** 을 교정했다.
- 교정 파일: `artifacts/api-server/src/routes/admin/shared.ts` **1개 수정**(+421/−106) + **신규 시험 1파일** `artifacts/api-server/test/d03-r8b-admin-financial-scope.test.mjs`(573줄). `routes/admin/power-map.ts`·`routes/admin/reports.ts`·`parse/*`·`lib/correction-history-snapshot.ts`·`scripts/rollback_guard.mjs` 는 **무수정**(sha256 R7-G와 동일).
- 산출물: `/workspace/downloads/d03-p2r8-b-admin-warnings-20261230/`(자기 제외 비순환 `SHA256SUMS.txt`) · 패치 `r8b-from-r7g.patch`(2파일, 91,541 B, `ca4cd6a0…`)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 교정 항목 | **EXT-R7-06**(분모 시점 선택·공동 소유 범위 비대칭) · **EXT-R7-07**(경고 업무 신원 불완전) · **EXT-R7-08**(기존 확인 표지 신뢰 수준·승계) — 3건 전부 |
| 교정 전 반례 재현 | R7-G 그대로의 `dist`로 신규 시험 18건 실행 → **16건 FAIL**(통과 2건은 1차 확인 단계 등 대조 성격). 감사 기술 그대로 재현: 결정 100억·발행 60억·납입 60억·투자 80억이 **HTTP 200 통과**, 행 키 전면 변경·레거시 표지·복원 스냅샷 표지도 **200 자동 승계** |
| 교정 후 신규 시험 | `r8b_verify.mjs` **18/18 PASS**(63/63 검사, HTTP 79호출, egress 0) · 저장소 시험 `d03-r8b-admin-financial-scope.test.mjs` **9/9 PASS**(실 PG) / **DB 미설정 시 9 skip·fail 0** |
| 기존 회귀(최종 클린 빌드 `20261230-0918`) | **FC 16/16(65/65)** · **M05 5/5(12/12)** · **W+W2 33/33(172/172)** · **r6b 20/20(70/70)** · **r3b 22/22(104/104)** · **r2b 26/26(111/111)** · **F6 51/51** · **F1 76/76**(9·11·14·15·9·6·12) · **unit-admin 358/358** · **Chromium 관리자 종단 15/15**(console 0 · 비루프백 8차단 · 92.2s) |
| 전체 `node --test`(DB 비의존) | 216파일 4분할 **1,525 tests · 1,455 PASS · 59 FAIL · 11 SKIP** — 실패 **이름 multiset R7-G와 diff 0**(신규 0·해소 0). 신규 9건은 DB 미설정 skip. `--test-force-exit` 미사용, registry 검사 `ok:true`(216=216) |
| 신규 변이 | **12/12 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 전건 `restoreOk` · 원복 뒤 최종 `r8b_verify` 18/18 PASS |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 exit 0 (0B)** · api `node build.mjs` exit 0 **194파일** · admin `vite build` exit 0 **104파일** |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경(작업 전후 동일) · 동결 폴더(R7-G·R7-B `SHA256SUMS.txt`) `sha256sum -c` rc 0 · PG18.7 **55456 정지·FREE** · 임시 트리 삭제 |

---

## 1. 입력·기준선·경계

| 구분 | 값 |
|---|---|
| 감사 의견서 | `/workspace/downloads/d03-v838-audit-reply-20261230.txt` · 134,782 B · `4ebaec14133962b85adf3e98b5ac3eab94a12bc825f31d4a3db1909259e66877` (브리프 값 일치) |
| 기준선 패치 | `/workspace/downloads/d03-p2r7-g-final-integrated-20261230/cumulative-r7-from-head.patch` · 1,934,003 B · `3a77e8438eedd8e4c218134445d018cc44dab6d5e5b15189338a3cfef8993681` (브리프 값 일치) |
| 제품 기준선 | `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` (작업 전후 동일) |
| 격리 기준선 | `/workspace/.tmp/d03_r8b/dart` 커밋 `7346b37`(`p0` `e6debe0` = HEAD archive 1,440파일 → R7-G 누적 적용) · tree `db928b771975c41cc93cbb5dbd6dcb316d3fe471` · 1,492파일 |
| 수정 허용 | `routes/admin/shared.ts`, `routes/admin/power-map.ts`, 신규 R8-B 시험 — **실제 사용: shared.ts + 신규 시험 1개** |
| 금지 준수 | `routes/admin/reports.ts`(R8-C 전담) · `parse/*`(R8-A 전담) · `lib/correction-history-snapshot.ts` · `scripts/rollback_guard.mjs` 무수정. `/workspace/dart` 쓰기·커밋·푸시 0, GitHub/CI/배포/운영 DB/`IAAS` 접촉 0 |
| 샌드박스 | 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG 패키지 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55456`**, role/db `r8b_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r8b`(완료 후 삭제) |

---

## 2. 감사 지적과 교정 매핑

### 2.1 `EXT-R7-06` — 분모 시점 선택과 공동 소유 범위 판정의 잔여 비대칭 (MAJOR)

감사 지적(§9.2): ① 결정·계획·발행·납입 금액이 모두 양수인데 서로 달라도 `fundingAmount → issuedAmount → paidAmount → plannedAmount` 우선순위로 조용히 하나를 골라 확정 비교한다(반례 A: 80/100=80% 정상처럼 보이나 실제 납입 기준이면 133%). ② 음수 역시 `kind: funding > 0 ? "positive" : "zero"` 로 분류돼 "0원"으로 설명된다(반례 B). ③ 개별 비교를 먼저 수행하고 소유권을 나중에 조사해, 그룹 총액이 조달액을 넘으면 개인 투자금의 확정 모순(`CONFLICT`)으로 승격되고 최종 상태에서 `CONFLICT`가 `UNVERIFIED_SCOPE`를 이긴다(반례 C).

교정:

| # | 이전 | 이후 |
|---|---|---|
| 1 | 단일 분모 우선순위 선택 | `consistencyDenominatorCandidates()` — `fundingAmount(decision)`·`issuedAmount(issued_result)`·`paidAmount(paid_result)`·`plannedAmount(planned)` 후보를 (출처·금액·기준 시점)으로 수집. **후보 금액 multiset 크기 > 1 이면 우선순위 선택 없이** `kind:"timepoint_mismatch"` + `timepointCandidates` 반환 |
| 2 | 시점 불일치는 "실제 0원 vs 양수 계획"만 | 위 신규 경로는 `UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH` / `scopeReason: "timepoint_amounts_disagree"`, `fundingAmount:null`, `denominatorSource:null`, 후보 3~4건을 경고에 그대로 실음. **기존 계약(실제 0원 vs 양수 계획)은 `timepoint_actual_zero_vs_positive_plan`으로 그대로 유지**하고 `plannedSource` 를 추가 노출 |
| 3 | 음수 = `zero` | 음수 후보가 있으면 `kind:"invalid"` → 신규 경고 `INVALID_DENOMINATOR_AMOUNT`(분류·상태 동일 이름). 0원 문구를 쓰지 않고 "음수"를 명시, 개별·합계 초과 판정 중단 |
| 4 | 개별 판정 → 합계 판정 → 소유권 조사 | **소유권 확정 → 개별 판정 → 합계 판정**. 행 소유권은 `ownership`·`amountOwnership`·`ownershipScope` 표식, `amountStatus === GROUP_TOTAL/EVENT_TOTAL`, `amountCandidates` 그룹 참조의 3원으로 분류(`INDIVIDUAL/GROUP_TOTAL/EVENT_TOTAL/JOINT/UNSPECIFIED`) |
| 5 | 그룹 행도 개별 초과 `CONFLICT` | 공동·그룹·사건 총액 행은 **개별 초과 판정에서 제외**(FD-06·FD-08). 합산에는 포함하되 동일 그룹 총액(`ownership|amount`)은 **1회만** 합산(FD-07)하고, 초과 시 `UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP`(확정 모순 아님) |
| 6 | — | 비교 총액·구성도 "실제 비교한 행" 기준으로 산출(`comparedTotalAmount`·`comparedRows`)해 경고 숫자와 판정 근거가 일치 |

### 2.2 `EXT-R7-07` — 경고 업무 신원의 불완전한 연결 (MAJOR)

감사 지적(§9.3): 개별 경고 신원은 (물리 행 키·투자금액·분모금액·파생비율·명시비율), 통화 경고는 (통화·외화금액·환율·분모·정렬된 양수 금액 배열), 시점 경고는 (출처·계획출처·정렬된 금액 배열)로 **행 신원이 빠져 있어**, 행 키만 전부 바뀌거나(금액 동일) 증권 역할·대상자가 바뀐 경우에도 신원이 같아져 이미 확인된 위험으로 해석된다("불완전한 신원 키 + 정확한 multiset 비교 = 불완전한 업무 신원에 대한 정확한 비교").

교정 — 신원 페이로드를 경고 종류별 업무 의미 필수 요소로 재구성:

```text
{
  code,                                  // 경고 종류
  factScope: { eventRef, securityRef: { category, equityStockKind, exactIssuanceName, issueRound } },
  rowRef: "key:<allocationRowKey>" | "name:<공백제거 이름>" | null,   // 물리 행 키, 없으면 명시적 호환 계약
  ownership,                             // 금액 소유권 분류
  investmentAmount | totalInvestmentAmount, fundingAmount, denominatorRole(분모 출처), derivedRatioPercent, declaredRatioPercent,
  rows: ["<rowRef>|amt:<금액>|own:<소유권>", …],   // 합계·범위 경고의 행별 토큰(정렬)
  composition: [...], scopeReason, actualZeroSource, plannedSource, plannedAmount, denominatorCandidates,
  currency, foreignAmount, exchangeRate
}
```

- 표현(`target` index·`name`·`detail`)은 **신원에 넣지 않는다** → 이름·순서 변경은 여전히 새 모순이 아니다(FC-05·FC-06 유지, R8B-10에서 확인).
- 이름 대체 신원은 배열 병합 계약 `RECIPIENT_IDENTITY`(키 있으면 `key:`, 없으면 `name:`)와 **같은 규칙**을 써서 "어느 병합 계약으로 봐도 다른 대상"임을 일관되게 만든다.

### 2.3 `EXT-R7-08` — 기존 확인 표지의 신뢰 수준과 승계 (MAJOR 위험)

감사 지적(§9.4): 기존 표지는 `status`+`basis` 만 확인해 레거시를 인정하고, 저장 시 "현재 경고 존재 + (명시 확인 요청 또는 기존 표지 존재)" → 현재 경고로 표지를 재구성한다. 즉 **기존 저장 객체에 과거 확인 표지가 있다는 사실**과 **현재 위험을 그 관리자가 실제로 확인했다는 사실**을 구분하지 않으며, 복원 경로에서 현재 저장본의 미확인 경고와 복원 스냅샷의 확인 표지가 서로 다를 때 처리도 규정이 없었다.

교정:

| 신뢰 수준 | 판정 조건 | 승계 |
|---|---|---|
| `ABSENT` | 표지 없음 | 승계 대상 없음(선재 경고만 있으면 기존대로 막지 않음) |
| `VERIFIED_SERVER` | `generatedBy=server_financial_consistency_guard` + `warningIdentities` 배열 + `warnings[].identity` 집합 일치 + 양의 정수 `revision` + `evidenceSha256 == sha256(정렬 신원 목록)` | **현재 저장본(baseline) 표지가 현재 경고 신원을 모두 덮을 때만** 승계 |
| `UNVERIFIED_LEGACY_ACKNOWLEDGEMENT` | R6-B 레거시(`status`+`basis`만, 경고 신원 없음) | 승계 금지 → 명시 확인 요구 |
| `DAMAGED_ACKNOWLEDGEMENT` | 형상 손상·경고목록 불일치·revision 이상·근거 해시 불일치 | 승계 금지 → 명시 확인 요구 |

- 승계 불가 사유를 `financialConsistencyConflicts[].acknowledgementReason` 으로 명시: `introduced_conflict`(신규 모순) / `unverified_legacy_acknowledgement` / `damaged_acknowledgement` / `acknowledgement_scope_mismatch`(표지는 검증됐으나 범위 부족) / `acknowledgement_not_in_current_baseline`(현재 저장본엔 표지 없음 — 복원 스냅샷 유입).
- 감사 권고 5집합(`CURRENT_WARNINGS`·`PREEXISTING_WARNINGS`·`PREVIOUSLY_ACKNOWLEDGED_WARNINGS`·`NEWLY_INTRODUCED_WARNINGS`·`UNVERIFIED_LEGACY_ACKNOWLEDGEMENTS`)을 `warnings`·`introducedWarningIdentities`·`acknowledgementTrust`·`acknowledgementReason`·표지 `resolvedWarningIdentities` 의 조합으로 분리 표현한다(단일 필드로 뭉개지 않음).
- 표지 개정 계보: 무확인 승계는 **현재 저장본 표지만**, 명시 확인은 저장 대상이 들고 있는 검증 표지(복원 스냅샷 표지 포함)를 이어받아 `revision` 이 증가한다(R8B-13에서 스냅샷 rev1 → 복원 ack → rev2 확인).
- 클라이언트 초안의 `financialConsistency` 는 계속 서버 소유 필드로 제거(FD-15·FC-15 유지). 손상 표지는 저장 시 서버가 실제 경고로 재구성.

---

## 3. 교정 전 반례 재현 (감사 기술 검증)

R7-G 소스를 그대로 둔 `dist`(`shared.ts` = `git show HEAD:…` → 빌드)로 **신규 시험 18건을 먼저 실행**했다(`results/r8b-prefix/`, 종료코드 1).

| 시험 | 교정 전 결과 | 교정 전 실제 동작(증거) |
|---|---|---|
| R8B-01 (FD-02) 결정 100억·발행 60억·납입 60억·투자 80억 | **FAIL** | `POST 200` — 조달 100억을 골라 80/100=80% "정상" 통과(`denominatorSource=fundingAmount`) |
| R8B-02 (FD-03) 발행 80억·납입 60억 | **FAIL** | `POST 200` — 발행 80억을 분모로 확정 선택 |
| R8B-03 (FD-04) 음수 분모 -100억 | **FAIL** | `POST 200` — 음수를 `zero`로 분류, 초과 모순 없음 |
| R8B-04 (FD-06) 그룹 총액 120억 | **FAIL** | 개별 초과 `INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING(CONFLICT)`로 승격 |
| R8B-05 (FD-07) 반복 그룹 총액 | **FAIL** | 반복 행을 두 번 합산(30억 → 24억 기준 차이) |
| R8B-06 (FD-08) 소유권 표식만 변경 | **FAIL** | 표식 변경을 새 모순으로 잡지 못함 |
| R8B-07 (FD-09) 행 키 전면 변경 | **FAIL** | `POST 200` — 정렬된 금액 배열이 같아 기존 확인 자동 승계 |
| R8B-08 (FD-10) 증권 역할 변경 | **FAIL** | `POST 200` — 신원에 증권 신원 없음 |
| R8B-09 (FD-11) 키 없는 대상자 교체 | **FAIL** | `POST 200` — 이름이 신원에 없음 |
| R8B-10 신원 구조 | **FAIL** | `factScope`·`rowRef`·`rows`·`denominatorRole` 부재 |
| R8B-11 (FD-12) 레거시 표지 | **FAIL** | `POST 200` — `status`+`basis` 만 보고 승계 |
| R8B-12 (FD-13) 손상·범위 불일치 표지 | **FAIL** | `POST 200` — 해시·목록·범위 검사 없음 |
| R8B-13 (FD-14) 복원 스냅샷 표지 | **FAIL** | `POST 200` — 스냅샷 표지가 현재 변경의 확인으로 자동 승격 |
| R8B-14 (FD-16) 해소 후 재발 | **FAIL** | 재발 신원이 resolved 목록과 얽혀 새 모순 처리 실패 |
| R8B-16 (FD-05) 양수 계획·실제 0원 | **FAIL** | `plannedSource` 미노출(증거 필드 불완전) |
| R8B-18 경로 대칭(power-map) | **FAIL** | 동일 결함이 power-map 경로에도 존재 |

- 통과 2건: R8B-15(FD-01 명시 비율 101% — 이미 독립 검사됨) · R8B-17(FD-15 사본 라벨 분리 — 이미 동작). 두 항목은 회귀 대조군으로 유지.
- 원자료: `results/r8b-prefix/r8b-verify.json`(16 failed cases · 63검사 중 20 통과), 로그 `logs/r8b-prefix-run.log`, 빌드 `logs/build-api-prefix.log`.

---

## 4. 교정 후 검증

### 4.1 신규 시험 (실 PG18.7 55456 · 실 HTTP · 실 `dist/app.mjs`)

| 시험 | 내용 | 결과 |
|---|---|---|
| R8B-01 | FD-02 시점 불일치(결정 100억·발행/납입 60억·투자 80억) → 400 `UNVERIFIED_SCOPE` · 후보 3건 노출 · ack → 200 금액 무수정·표지 보존 · 동일 금액 대조군은 `INDIVIDUAL CONFLICT(133.3%)` | PASS |
| R8B-02 | FD-03 발행 80억·납입 60억 — 후보 시점 분리, 단일 분모 미선택 | PASS |
| R8B-03 | FD-04 음수 -100억 → `INVALID_DENOMINATOR_AMOUNT`(0원 문구 없음) · 0원 대조군은 `CONFLICT` | PASS |
| R8B-04 | FD-06 그룹 총액 120억 → `UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP` · 개별/합계 CONFLICT 0 · 소유 표식 없는 대조군은 CONFLICT | PASS |
| R8B-05 | FD-07 반복 그룹 총액 60억×2+구성원 30억 → 200(중복 제거 90억) · 120억×2 → 120%(240% 아님) | PASS |
| R8B-06 | FD-08 소유권 표식만 변경 → 400 새 신원(기존 표지 신원과 다름) · 거부 시 무변경 | PASS |
| R8B-07 | FD-09 외화·행 키 전면 변경 → 400 · 신원 `rows`에 `key:`+`amt:` 포함 | PASS |
| R8B-08 | FD-10 증권 역할 변경 → 400 · `factScope.securityRef.equityStockKind` | PASS |
| R8B-09 | FD-11 키 없는 대상자 교체 → 400 · `name:` 호환 신원 | PASS |
| R8B-10 | 신원 구조 완전성 · 표현 제외 · 키 있는 행 이름+순서 변경은 200·신원 불변 | PASS |
| R8B-11 | FD-12 레거시 표지 → 400 `unverified_legacy_acknowledgement` · ack 시 검증 표지 신규 발급 | PASS |
| R8B-12 | FD-13 해시 손상·경고목록 손상·범위 불일치 → 400 `damaged_acknowledgement`/`acknowledgement_scope_mismatch` | PASS |
| R8B-13 | FD-14 복원 스냅샷 표지 → 400(`acknowledgement_not_in_current_baseline`) · ack 복원 200 rev2·이력 봉투 RESTORE | PASS |
| R8B-14 | FD-16 2건 중 1건 해소(rev2·resolved 보존) → 재발 400 `introduced_conflict` → 재확인 rev3 | PASS |
| R8B-15 | FD-01 분모 없음·명시 101% → `INVALID_DECLARED_RATIO`(회귀) | PASS |
| R8B-16 | FD-05 양수 계획·실제 0원 → 기존 시점 불경고 + `plannedSource` | PASS |
| R8B-17 | FD-15 사본만 신규 모순 → 사본 라벨 단독 검출 | PASS |
| R8B-18 | power-map(disclosure) 경로 대칭 — 시점 불일치 400·레거시 표지 400 | PASS |

- 합계 **18/18 · 63/63 검사**(`results/r8b-final-r8b/r8b-verify.json`, 로그 `logs/r8b-final-r8b-run.log`, HTTP 호출 79, egress 차단 0).

### 4.2 저장소 신규 시험 `d03-r8b-admin-financial-scope.test.mjs`

- 실 PG 배치(`r5g_pg.py batch`): **9 tests · 9 PASS**(12.9s).
- `DATABASE_URL` 미설정(전체 `node --test` 조건): **9 skipped · 0 fail** — DB 없는 전체 실행에 신규 실패를 만들지 않는다.

### 4.3 기존 회귀 (최종 클린 빌드 = `version=20261230-0918` `commit=7346b37`)

| 시험 | 결과 | HTTP | 증거 |
|---|---:|---:|---|
| `r7b_fc_verify` (FC-01~16) | **16/16 · 65/65** | 60 | `results/r8b-final-fc/` |
| `r7b_m05_verify` (M05-01~05) | **5/5 · 12/12** | 11 | `results/r8b-final-m05/` |
| `r7b_verify_w` (W+W2, W2-17 포함) | **33/33 · 172/172** | 118 | `results/r8b-final-w/` |
| `r6b_verify` | **20/20 · 70/70** | 47 | `results/r8b-final-r6b/` |
| `r3b_verify` | **22/22 · 104/104** | 56 | `results/r8b-final-r3b/` |
| `r2b_verify` | **26/26 · 111/111** | 40 | `results/r8b-final-r2b/` |
| `F6` 3경로 | **51/51** (reports 17·pm-disclosure 17·pm-backfill 17) | 61 | `results/r8b-final-f6/` |
| `F1` 7태그 | **76/76** (S1 9·S2 11·S3 14·S4 15·S5 9·S5b 6·S6 12) | – | `f1out/results/final-f1-*/` |
| `unit-admin` (tsx 60파일) | **358/358** (0 fail·0 skip) | – | `f1out/results/final-unit-admin/` |
| Chromium 관리자 종단(R6-B 회귀) | **15/15** · console 0 · 비루프백 8차단 · 92.2s | – | `results/browser-r6b-final/`(PNG 3) |

### 4.4 전체 `node --test` (DB 비의존, 4분할)

| 그룹 | 파일 | tests | PASS | FAIL | SKIP |
|---:|---:|---:|---:|---:|---:|
| 0 | 54 | 302 | 283 | 19 | 0 |
| 1 | 54 | 554 | 524 | 19 | 11 |
| 2 | 54 | 364 | 354 | 10 | 0 |
| 3 | 54 | 305 | 294 | 11 | 0 |
| **합계** | **216** | **1,525** | **1,455** | **59** | **11** |

- R7-G 기준선(1,516/1,455/59/2) 대비 **+9 tests = 신규 R8-B 시험 9건**(DB 미설정 → skip). 실패 **59건 이름 multiset diff 0**(신규 0·해소 0).
- `--test-force-exit` **미사용**. `check_force_exit_registry.py` → **ok:true, errors:[]**, 등록 시험 파일 216==216(meta 합==전체), TAP 계획==파싱수==`# tests`==summary, 최상위 `await import(` 취약 파일 전부 로그 존재(누락 0). 결과 `results/force-exit-registry-check.json`, 요약 `results/full-node-test-summary.json`.

### 4.5 신규 변이 12건 (`results/mutations-r8b/`)

| ID | 무력화 대상(방어) | 앵커 | 검출 시험 | 판정 |
|---|---|---|---:|---|
| R8B-MUT-01 | 시점 불일치(분모 후보 금액 불일치) 판정 | 1 | R8B-01·02·16·18 | KILLED |
| R8B-MUT-02 | 음수 분모 무효 분기 | 1 | R8B-03 | KILLED |
| R8B-MUT-03 | 공동·그룹 총액 소유권 확정 | 1 | R8B-04·05·06 | KILLED |
| R8B-MUT-04 | 반복 그룹 총액 중복 합산 방지 | 1 | R8B-05 | KILLED |
| R8B-MUT-05 | 신원 행 신원(물리 키·이름) | 1 | R8B-07·09·10 | KILLED |
| R8B-MUT-06 | 신원 사건·증권 범위(factScope) | 1 | R8B-08·10 | KILLED |
| R8B-MUT-07 | 레거시 표지 신뢰 수준 판정 | 1 | R8B-11·18 | KILLED |
| R8B-MUT-08 | 표지 근거 해시 검증 | 1 | R8B-12 | KILLED |
| R8B-MUT-09 | 표지↔현재 경고 범위(커버) 확인 | 1 | R8B-12 | KILLED |
| R8B-MUT-10 | 저장 대상 표지 단독 승계 금지 | 1 | R8B-13 | KILLED |
| R8B-MUT-11 | 명시 확인 시 과거 표지 개정 계보 | 1 | R8B-13 | KILLED |
| R8B-MUT-12 | 키 없는 행의 이름 호환 신원 | 1 | R8B-09 | KILLED |

- **12/12 KILLED · SURVIVED 0 · ANCHOR_FAIL 0**, 전건 `restoreOk=true`(원문 sha 복귀), 원복 뒤 소스 `git diff` 0줄·최종 빌드 exit 0·`r8b_verify` **18/18**. 요약 `results/mutations-r8b/mutations-r8b.json`.

### 4.6 정적·빌드·지문

| 항목 | 결과 | 로그 |
|---|---|---|
| 루트 `tsc --build` | exit 0 (0B) | `logs/tsc-root-build-final.log` |
| 루트 `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-root-final.log` |
| api `tsc --noEmit` | exit 0 (0B) | `logs/tsc-api-final.log` |
| admin `tsc --noEmit` | exit 0 (0B) | `logs/tsc-admin-final.log` |
| api 빌드 | exit 0, dist **194파일**, `version=20261230-0918 commit=7346b37` | `logs/build-api-final.log` |
| admin 빌드 | exit 0, dist/public **104파일** | `logs/build-admin-final.log` |
| 소스 매니페스트 | 1,492파일 · 매니페스트 sha256 `d3221be0…` | `results/source-files.sha256` |
| api dist 매니페스트 | 194파일 · `194fca6e…` | `results/api-dist-files.sha256` |
| admin dist 매니페스트 | 104파일 · `2073c6b7…` | `results/admin-dist-files.sha256` |
| 변경 파일 sha256 | pre `3667d3f5…` → post `b0e093f8…`(shared.ts) · 신규 시험 `5039b491…` · power-map `65e8dac1…`·reports `542dd14b…` **불변** | `results/changed-files.sha256`, `results/pre-fix-files.sha256` |

---

## 5. 산출 패치

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---:|---:|---|---|
| **`r8b-from-r7g.patch`** | R7-G → R8-B | **2** | 91,541 | **`ca4cd6a05ee5c177e432a02fbd9aef80c494f6eadc9081a4f0ee830c5f92f123`** | 깨끗한 R7-G 트리(HEAD archive + `cumulative-r7`)에 `git apply --check` rc 0 → 적용 → 소스 `diff -rq` **0줄**(빌드 산출물 `dist`·`*.tsbuildinfo` 제외, 차이는 tsbuildinfo 5개뿐) |

- 패치 내용: `artifacts/api-server/src/routes/admin/shared.ts`(+421/−106) · 신규 `artifacts/api-server/test/d03-r8b-admin-financial-scope.test.mjs`(+573).
- 병합 주의: `power-map.ts`·`reports.ts` 는 이 패치에 포함되지 않으며, `prepareCorrection` 의 **공개 시그니처·반환 계약은 불변**(입력 필드 추가 없음)이므로 R8-A(`parse/*`)·R8-C(`reports.ts` 호출부)와 파일 충돌이 없다.

---

## 6. 게이트 매트릭스 (R8B-G01~G20)

| 게이트 | 기대 | 판정 |
|---|---|---:|
| G01 기준선·경계 | HEAD `2d06f523` archive + `cumulative-r7`(`3a77e843…`) 무충돌 · 격리 트리 1,492파일 | PASS |
| G02 수정 범위 | 허용 2파일 중 1파일 + 신규 시험 1 · 금지 파일(power-map·reports·parse·lib·rollback_guard) 무수정 | PASS |
| G03 교정 전 반례 재현 | 16/18 FAIL(감사 기술 재현) · 통과 2건은 대조군 | PASS |
| G04 EXT-R7-06 | R8B-01~06·15·16·17 + FD-01~08·15 | PASS |
| G05 EXT-R7-07 | R8B-07~10 + FD-09·10·11 | PASS |
| G06 EXT-R7-08 | R8B-11~14 + FD-12·13·14·16 | PASS |
| G07 경로 대칭 | R8B-18(power-map disclosure) | PASS |
| G08 신규 시험 | 18/18 · 63/63 · HTTP 79 · egress 0 | PASS |
| G09 저장소 시험 | 실 PG 9/9 · DB 미설정 9 skip·fail 0 | PASS |
| G10 FC·M05·W+W2 | 16/16 · 5/5 · 33/33 | PASS |
| G11 r6b·r3b·r2b·F6 | 20/20 · 22/22 · 26/26 · 51/51 | PASS |
| G12 F1·unit-admin | 76/76 · 358/358 | PASS |
| G13 Chromium 관리자 종단 | 15/15 · console 0 · 8차단 | PASS |
| G14 전체 node --test | 1,525 · 1,455P · 59F · 11S · 실패 이름 diff 0 · force-exit 미사용·registry ok(216=216) | PASS |
| G15 변이 | 12/12 KILLED · SURVIVED 0 · 원복 · 최종 18/18 | PASS |
| G16 정적·빌드 | tsc 4종 exit 0 (0B) · api 194 · admin 104 | PASS |
| G17 산출 패치 | 2파일 · 91,541 B · `ca4cd6a0…` · 클린 apply diff 0 | PASS |
| G18 제품 저장소 경계 | HEAD·tree·status 무변경 · 쓰기/커밋/푸시 0 | PASS |
| G19 외부·운영 | GitHub·CI·배포·운영 DB·IAAS·텔레그램·AI 호출 0 | PASS |
| G20 정리 | PG 55456 정지·FREE · 임시 트리 삭제 잔여 0 · `SHA256SUMS.txt` 전건 OK | PASS |

---

## 7. 한계·잔여 (투명 고지)

1. **시점 계약 필드 부재 전제** — 저장 스키마에 "분자·분모 기준 시점"을 선언하는 전용 필드가 없어, 교정은 "후보 금액이 같으면 같은 시점으로 입증, 다르면 미확인"이라는 보수 계약으로 구현했다. 시점 선언 필드가 생기면 그 필드를 우선 소비해야 한다(현재 트리에는 없음).
2. **이름 대체 신원의 잔여 위험** — 물리 행 키가 없는 행은 배열 병합 계약과 같은 `name:` 대체 신원을 쓴다. 동명이인·개명은 새 모순으로 판정되지만, 이름이 같고 금액까지 같은 다른 대상자는 여전히 구분할 수 없다(키가 없는 원문의 한계 — FD-11 권고 "명시적 호환 계약"을 문서화한 수준).
3. **재발(resolved) 신원 계보** — `resolvedWarningIdentities` 는 무한 보존한다(현재 계약). 장기적으로는 개정 번호별 이력 분리가 필요하다(이번 범위 외).
4. **FC-03/FC-13 증거 필드 유지** — 기존 계약(실제 0원 vs 양수 계획)은 `fundingAmount:0`·`denominatorSource` 를 그대로 두고 `plannedSource` 만 추가했다. 신규 시점 불일치는 `fundingAmount:null`·후보 배열을 쓴다 — 두 경로의 의미 차이를 `scopeReason` 으로 구분한다.
5. **전체 `node --test` 59 FAIL·11 SKIP** — 59 FAIL 은 R7-G 기준선과 동일(이름 multiset diff 0)이며 이번 교정과 무관하다. 11 SKIP = 기존 2 + 신규 R8-B 9(DB 미설정 시).
6. **기존 변이 미재실행** — 이번 라운드 변이는 신규 12건뿐이다. R5~R7 변이는 각 라운드 실측을 승계한다.
7. **Chromium 시험 범위** — 관리자 정합성 화면(R6-B 회귀)만 실행했고, R8-B 전용 신규 UI 흐름은 없다(제품 화면 변경 0). FD-* 판정은 HTTP·DB 수준에서 실측했다.
8. **게이트 매트릭스 원자료 위치** — 각 게이트의 JSON·로그는 §8 목록과 `SHA256SUMS.txt`(471파일)에 있으며, `db-r8b-final/` 은 `summary.json` 대신 `last-run.json` 을 쓴다(배치 러너 규격).
9. **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB 무접촉. 채택·게시·업로드는 완료 보고 후 별도 단계다.

---

## 8. 산출물 목록

```text
downloads/d03-p2r8-b-admin-warnings-20261230/
  00-R8B-REPORT.md                         (본 보고서)
  r8b-from-r7g.patch                       (2파일, 91,541 B, ca4cd6a0…)
  results/
    regression-summary.json · patch-verification.json · boundary-check.json · cleanup.json
    resource-accounting-pre-cleanup.json · resource-samples.jsonl
    source-files.sha256(1,492) · changed-files.sha256 · pre-fix-files.sha256
    api-dist-files.sha256(194) · admin-dist-files.sha256(104)
    full-node-test-summary.json · force-exit-registry-check.json
    r8b-from-r7g.patch (사본) · r8b-verify(교정 후) · r8b-prefix(교정 전)
    r8b-final-{fc,m05,w,r6b,r3b,r2b,f6,r8b}/ · db-r8b-final/ · browser-r6b-final/(PNG 3)
    mutations-r8b/ (baseline · rec-R8B-MUT-01..12 · final-restored · mutations-r8b.json)
    f1/results/ (final-f1-s1..s6 · final-f1-s5b · final-unit-admin — F1 76/76 · unit-admin 358/358 원자료)
  logs/
    tsc-{root-build,root,api,admin}-final.log · build-api(-final|-prefix|-dev).log · build-admin(-final).log
    r8b-{prefix,dev2,dev3,final-*}-run.log · full-node-test-group_00..03(.log/.meta.txt)
    browser-r6b-final-run.log · f1-*-run.log · final-f1-*-run.log · final-unit-admin-run.log
    mut8-r8b-MUT-0x run/build 로그
  scripts/
    r8b_verify.mjs (신규 18케이스) · run_r8b_mutations.py (변이 12건) · setup_pg.py · r5g_pg.py · r6b_run.py
    r6b_f1_pg.py · run_full_tests.sh · check_force_exit_registry.py · r7b_fc_verify.mjs · r7b_m05_verify.mjs
    r7b_verify_w.mjs · r6b_verify.mjs · r3b_verify.mjs · r2b_verify.mjs · f6_verify.mjs · r6b_admin_consistency_browser.mjs
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전건 OK)
```

- 소스 산출물(코드): 격리 트리 `artifacts/api-server/src/routes/admin/shared.ts`(수정) · `artifacts/api-server/test/d03-r8b-admin-financial-scope.test.mjs`(신규) — `r8b-from-r7g.patch` 로 재현 가능. 격리 트리는 보고 후 삭제한다.
