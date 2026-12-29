# 🧩 D-03 P2-R7-B — 관리자 비율·경고 신원(EXT-R6-09/10/11/M01/M05, FC-01~16) 격리 교정·검증 보고서

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R7-B
- 입력 기준: `/workspace/downloads/d03-v837-audit-reply-20261230.txt` §10~§14, §28, §29.3 (v8.37 외부 독립 기술감사 의견서)
- 기준선(R6-G): 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996c889d0c798efe51148efaf2d13bf49b8`) + `cumulative-r6-from-head.patch`(94파일, `0d0e2f05…`, 1,823,880 B)
- 격리 트리: `/workspace/.tmp/d03_r7b/dart` (R6-G 기준선 커밋 `62dc1b3`, 추적 1,489파일) → R7-B 교정 적용. 완료 후 삭제함
- 산출물: `/workspace/downloads/d03-p2r7-b-admin-consistency-20261230/` (자기 제외 비순환 `SHA256SUMS.txt`)
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 무루트 전개) **`127.0.0.1:55453`**, role/db `r7b_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium headless shell

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 교정 범위 | **`artifacts/api-server/src/routes/admin/{shared,reports,power-map}.ts` 3파일만**(+535/−119 등). DDL 0. 제품 저장소 `/workspace/dart` 무변경 |
| 산출 패치 | **`r7b-from-r6g.patch`** — 3파일 · 52,462 B · sha256 **`df950974f64d396cb0e709fdabda8e2fccb8e84739c9bc71fd879c3e395600e9`** · 깨끗한 R6-G 체크아웃에 `git apply --check` rc 0 → 적용 후 3파일 바이트 일치 |
| 교정 | **EXT-R6-09**(분모 미확인에도 명시 비율>100 독립 검사) · **EXT-R6-10**(0원/미기재 구분·시점·통화·소유권 범위 상태 분리) · **EXT-R6-11**(업무 신원 기반 경고 비교·부분 해소 표지 재구성·확인 근거 계약·서버 소유 meta) · **EXT-R6-M01**(W2-17 비대칭 대조군) · **EXT-R6-M05**(구조화 오류 code) |
| FC-01~16 | **pre-fix 2/16**(대조군 FC-02·FC-09만 PASS, 14건 반례 재현 · 20/65 단언) → **post-fix 16/16 PASS**(65/65 단언) |
| M05-01~05 | **pre-fix 0/5**(7/12) → **post-fix 5/5 PASS**(12/12) |
| 회귀 | `r6b_verify` **20/20(70/70)** · `W+W2` **33/33(172/172, W2-17 신규 15단언 포함)** · `r3b_verify` **22/22(104/104)** · `r2b_verify` **26/26(111/111)** · `F6` **51/51** · `F1` **76/76** · `unit-admin` **358/358** · Chromium `r6b_admin_consistency` **15/15**(console 0 · 비루프백 8차단 · PNG 3) |
| 변이 | **R7B-MUT-01~14 14/14 KILLED** · SURVIVED 0 · ANCHOR_FAIL 0 · 전건 원복(소스 sha 일치) · 원복 뒤 최종 빌드·**FC 16/16 · M05 5/5** 재통과 |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 exit 0 (0B)** · api `node ./build.mjs` exit 0 **194파일** · admin `vite build` exit 0 **104파일** |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 동결 R6-G `sha256sum -c` 466 OK/0 FAILED · PG 종료 · **포트 55453 FREE** · `/workspace/.tmp/d03_r7b` **삭제 완료** |

---

## 1. 교정 설계 (EXT-R6-09/10/11/M01/M05)

### 1.1 EXT-R6-09 — 분모 미확인 시에도 명시 비율 > 100 독립 검사

- `assessFinancialConsistency()`가 조달금액 분모 유무와 무관하게 모든 행의 명시 `investmentRatio`를 먼저 검사한다. `investmentRatio > 100`이면 `DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE` 경고(`classification: "INVALID_DECLARED_RATIO"`)를 생성한다.
- 분모가 없으면 경고의 `fundingAmount: null` · `denominatorSource: null`로 표시하고 detail에 "조달금액 미기재 — 명시 비율 자체의 범위 위반으로 독립 판정"을 남긴다. 분모가 있어도 명시 비율 위반은 금액 비교와 별도로 판정한다.
- `detectFinancialConsistencyWarnings()`는 `assessFinancialConsistency().warnings` 래퍼로 기존 export를 유지한다.

### 1.2 EXT-R6-10 — 조달액 기준 선택·실제 0원 vs 미기재·업무 범위 상태 분리

정합성 평가는 권고 상태표의 의미를 분리해 기록한다.

| 상태 | 판정 | 경고 코드 / classification |
|---|---|---|
| CONSISTENT | 동일 범위 값 정합 | 경고 없음 |
| CONFLICT | 동일 범위가 확인된 금액 모순 | `INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING`·`TOTAL_INVESTMENT_EXCEEDS_FUNDING` / `CONFLICT` |
| INVALID_DECLARED_RATIO | 명시 비율 자체의 계약 범위 위반 | `DECLARED_INVESTMENT_RATIO_EXCEEDS_WHOLE` / `INVALID_DECLARED_RATIO` |
| UNVERIFIED_SCOPE | 시점·통화·소유 범위가 달라 확정 비교 불가 | `UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH`·`UNVERIFIED_SCOPE_CURRENCY_MISMATCH`·`UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP` / `UNVERIFIED_SCOPE` + `scopeReason` |
| MISSING_DENOMINATOR | 전 조달액 키가 null·미기재 | 금액 비교 경고 없음(`assessment.state`) |

- **분모 우선순위**: `fundingAmount → issuanceResult.issuedAmount → paidAmount → plannedAmount`. **명시적 0은 "확인된 0원"으로 선택**하고(미기재 `null`과 구분), 0원 분모에서도 양수 투자금액은 초과 모순이다(`derivedRatioPercent` 생략 — 0 나눗셈 비율 없음).
- **시점 불일치(반례 A)**: 실제 발행·납입 결과(`issuedAmount`/`paidAmount`)가 명시적 0원인데 결정·계획 금액(`fundingAmount`/`plannedAmount`)이 양수이면 계획 금액을 분모로 조용히 대체하지 않고 `UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH`(`fundingAmount: 0`, `denominatorSource`, `plannedAmount`)로 기록한다.
- **통화 불일치**: `currency`가 KRW가 아니거나 `foreignAmount > 0`이면 원화 분모와 확정 비교하지 않고 `UNVERIFIED_SCOPE_CURRENCY_MISMATCH`(증거: currency·exchangeRate·foreignAmount)로 기록한다.
- **공동 금액 중복 귀속(반례 B)**: 합산에 포함된 양수 금액 행에 공동·그룹 소유 표식(`ownership`/`amountOwnership`/`amountOwnershipScope`/`ownershipScope`의 `GROUP_TOTAL`·`EVENT_TOTAL`·`JOINT`·`SHARED`·`공동`)이 있거나 `amountCandidates`의 그룹 소유 후보와 물리 키/이름으로 연결되면, 단순 합계 초과를 확정 모순으로 판정하지 않고 `UNVERIFIED_SCOPE_OWNERSHIP_OVERLAP`(`scopeReason: joint_or_duplicate_ownership`)로 기록한다. **단순 동일 금액 중복만으로는 소유권 중복으로 확정하지 않는다**(정상 동액 투자자 보존 — R6B-08 유지).
- 모든 범위 미확인 경고도 기본 400(무변경 롤백)·`acknowledgeFinancialConflict: true`로만 저장 허용이며, 확정 CONFLICT와 다른 `code`·`classification`·`scopeReason`으로 기록된다.

### 1.3 EXT-R6-11 — 경고 업무 신원·부분 해소·확인 근거 계약

- **업무 신원(identity)**: 경고마다 표현(`target` index·`name`·`detail`)을 제외한 기계 신원 `identity`(stable JSON 문자열)를 생성한다.
  - 개별 경고: 코드 + 물리 행 키(`allocationRowKey` 또는 null) + 투자금액 + 조달금액 + 파생/명시 비율.
  - 합계 경고: 코드 + 합계액 + 조달금액 + 파생 비율 + **구성 신원 정렬 목록**(`key:<allocationRowKey>|amt:<금액>` 또는 `amt:<금액>`) — 배열 순서·이름·명시 비율 변화에는 불변, 대상자별 금액 구성 변경에는 변한다.
  - 범위 미확인 경고: 코드 + 통화/시점/소유 증거 + 행 금액 정렬 목록·구성.
- **유입 판정**: 현재 경고와 비교 기준선 경고를 **업무 신원 multiset 차이**로 비교한다. 이름만 변경(FC-05)·순서만 변경(FC-06)은 새 모순이 아니고, 합계가 같아도 구성이 바뀌면(FC-07) 새 모순이다. 선재 모순을 건드리지 않는 정정 허용(R6B-10)은 유지한다.
- **복원 기준선(FC-16)**: 복원은 되돌릴 스냅샷이 아니라 **현재 저장본**(`consistencyBaseline = row.extracted / source.extracted`) 대비 새로 유입되는 모순인지로 판정한다. 모순 스냅샷을 ack 없이 복원하면 400, ack와 함께 복원하면 200·표지 생성·이력 봉투 `RESTORE`/`restoreOfCorrectionId` 보존.
- **부분 해소 표지 재구성(FC-08)**: 저장을 허용한 객체는 서버가 `financialConsistency` 표지를 **현재 경고만으로 매번 다시 구성**한다. 일부만 해소되면 해소된 경고를 `warnings`·`codes`에서 빼고 `resolvedWarningIdentities`에 보존하며 `revision`을 증가시킨다. 전체 해소 시 표지 삭제(FC-09).
- **서버 생성 확인 표지 계약**(`generatedBy: "server_financial_consistency_guard"`):
  `status: ACKNOWLEDGED_CONFLICT` · `basis: admin_correction_acknowledgement` · `generatedBy` · `codes` · `classifications` · `warnings`(현재 경고) · `warningIdentities`(정렬) · `resolvedWarningIdentities` · `revision` · `acknowledgedAt` · `acknowledgedReason`(정정 사유 연결) · `evidenceSha256`(정렬 신원 목록 sha256). R6-B 레거시 표지(`status`+`basis`)는 호환 인정하고 다음 저장 때 새 계약으로 재구성한다.
- **서버 소유권(FC-15)**: `financialConsistency`는 서버 소유 필드다. 클라이언트 초안·기준선에서 이 키를 제거해 사용자 변경 의도로 저장·삭제·위조되지 않게 하고, 서버가 실제 현재 경고로 표지를 다시 만든다. 서버 표지가 아닌 값은 제거한다.

### 1.4 EXT-R6-M01 — W2-12 비대칭 금액 정상 대조군

- `r7b_verify_w.mjs`(R6-B `r6b_verify_w.mjs` 사본 + **W2-17** 추가, W2-12 원안·기존 단언 유지)에 비대칭 정상 대조군을 추가했다.
  - **정순**: 반대 사본에 기존 이름 행 8억(40%) → 신규 `ROW-ASYM-1` 12억(60%) 명시 키 복구 = 조달 20억. 3개 진입점(reports·disclosure·backfill) 모두 200, 기존 행 8억·40%·identityEvidence 보존, 신규 12억·60%로 교차 0.
  - **역순**: 기존 키 행 `ROW-ASYM-EX` 8억(40%) + 신규 `ROW-ASYM-2` 12억(60%)을 `[신규, 기존]` 역순 배열로 제출. 정본·사본 모두 물리 키별 금액·비율 유지·`identityEvidence` 보존·합산 20억.

### 1.5 EXT-R6-M05 — 비배열 오류 코드와 사용자 메시지의 기계 처리 경계

- `CorrectionIdentityError`를 잡는 `prepareCorrection()`의 input/final 두 경로 모두 `fail(..., [], { code: error.code })`로 **구조화된 `code`를 응답 JSON에 그대로 전달**한다(문구 라벨은 기존 유지).
- reports·power-map 3진입점의 preparedInput 400 응답에도 `code`·`financialConsistencyConflicts`(있을 때)를 일관 전달한다. `STORED_ARRAY_SHAPE_CONFLICT`·`AMBIGUOUS_EXISTING_ITEM`·`ARRAY_CONTRACT_VIOLATION` 모두 `json.code`로 판별 가능(문구 파싱 의존 제거).

---

## 2. FC-01~16 실측 (pre-fix 재현 → post-fix 16/16 PASS)

- 스크립트: `scripts/r7b_fc_verify.mjs` — 실 PG18.7(55453) + 실 HTTP(`dist/app.mjs`) + egress preload 차단.
- **pre-fix**는 교정 전 R6-G 빌드(194파일)에 동일 스크립트 실행: **2/16**(20/65 단언). **post-fix**는 교정 후 빌드: **16/16**(65/65).
- 결과 파일: `results/fc-prefix/r7b-fc-verify.json` · `results/fc-postfix/r7b-fc-verify.json`

| ID | 시나리오 | pre | post | post 단언 |
|---|---|---:|---:|---:|
| FC-01 | 조달액 없음·명시 비율 150% — 분모 미확인에도 독립 거부(INVALID_DECLARED_RATIO)·ack 저장 시 근거 보존 | **F** | **P** | 6/6 |
| FC-02 | 조달액 없음·정상 명시 비율 70% — 위반 없음·정상 저장(대조군) | P | P | 2/2 |
| FC-03 | 실제 발행 확정 0원·계획 100억 — 계획액 대체 금지·UNVERIFIED_SCOPE(시점) | **F** | **P** | 5/5 |
| FC-04 | 금액 미기재(null) vs 실제 0원 구분 — 미기재 통과·확인된 0원 양수 투자액 초과 CONFLICT | **F** | **P** | 5/5 |
| FC-05 | 기존 모순 행 이름만 변경 — 업무 신원 동일·200 | **F** | **P** | 3/3 |
| FC-06 | 기존 모순 행 순서만 변경 — index 무관·200 | **F** | **P** | 3/3 |
| FC-07 | 총합 30억 동일·대상자별 구성 변경(15+15→12+18) — 새 모순 400·components 증거 | **F** | **P** | 3/3 |
| FC-08 | 기존 확인 모순 중 일부만 해소 — 표지 재구성(revision 2·해소 경고 제거·resolved 보존·사유/해시) | **F** | **P** | 5/5 |
| FC-09 | 기존 확인 모순 전체 해소 — 표지 제거(대조군) | P | P | 2/2 |
| FC-10 | 확인 이후 새 모순 발생 — 신규만 거부(B 신원 제외)·재확인 시 표지 개정 2·사유 연결 | **F** | **P** | 5/5 |
| FC-11 | 정본 정상·사본만 모순 — 사본 라벨만 TOTAL CONFLICT 400 | **F** | **P** | 3/3 |
| FC-12 | 정본만 모순·사본 정상 — 정본 라벨만 TOTAL CONFLICT 400 | **F** | **P** | 3/3 |
| FC-13 | 통화(USD)·시점(발행결과 0 vs 결정 20억) 불일치 — 확정 CONFLICT 아닌 UNVERIFIED_SCOPE | **F** | **P** | 5/5 |
| FC-14 | 공동 금액 중복 귀속(GROUP_TOTAL 100억+구성원 각 100억) — TOTAL 확정 대신 UNVERIFIED_SCOPE(소유권) | **F** | **P** | 5/5 |
| FC-15 | 서버 생성 확인 메타 소유권 — 클라이언트 위조 표지 제거·변조 표지 서버 재생성 | **F** | **P** | 4/4 |
| FC-16 | 이력 복원과 확인 저장 — 무확인 복원 400·확인 복원 200·표지 revision 2·이력 봉투 RESTORE | **F** | **P** | 6/6 |

- pre-fix에서 PASS한 FC-02·FC-09는 회귀·대조군(교정 전에도 계약이 성립하던 정상/전체해소 경로)이다. 나머지 14건은 v8.37 §11~§13의 반례를 교정 전 코드에서 실제로 재현했다.
- M05: `scripts/r7b_m05_verify.mjs` — **pre 0/5**(7/12) → **post 5/5**(12/12): M05-01~03 reports·power-map disclosure·backfill `STORED_ARRAY_SHAPE_CONFLICT` 구조화 code, M05-04 `AMBIGUOUS_EXISTING_ITEM`, M05-05 `ARRAY_CONTRACT_VIOLATION`.
  결과: `results/m05-prefix/r7b-m05-verify.json` · `results/m05-postfix/r7b-m05-verify.json`

---

## 3. 회귀 검증

| 시험 | 결과 | 증거 |
|---|---:|---|
| `r6b_verify` (post + 변이 원복 뒤 final sanity) | **20/20 · 70/70** (두 번 모두) | `results/r6b-post/r6b-verify.json` · `results/r6b-final-sanity/r6b-verify.json` |
| `W+W2` (`r7b_verify_w.mjs`, W2-17 비대칭 대조군 포함) | **33/33 · 172/172** (W2-17 15단언) — post·final sanity 동일 | `results/w-post/r5b-w.json` · `results/w-final-sanity/r5b-w.json` |
| `r3b_verify` | **22/22 · 104/104** | `results/r3b-verify/r3b-verify.json` |
| `r2b_verify` | **26/26 · 111/111** | `results/r2b-verify/r2b-api.json` |
| `F6` 3경로 | **51/51** (reports 17 · pm-disclosure 17 · pm-backfill 17) | `results/f6-post/f6.json` |
| `F1` 7시나리오 | **76/76** (S1 9 · S2 11 · S3 14 · S4 15 · S5 9 · S5b 6 · S6 12) | `results/f1/f1-*/f1-s*.json` |
| `unit-admin` (dart-admin tsx) | **358/358** (0 fail·0 cancelled·0 skipped·0 todo) | `results/f1/unit-admin-post/run_tsx_test.py.log` |
| Chromium 관리자 종단 `r6b_admin_consistency_browser` | **15/15** · console error 0 · 비루프백 8차단 · PNG 3 | `results/r6b-browser/r6b-admin-consistency-browser.json` |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` 전부 exit 0(0B) · api build 194파일 · admin build 104파일 | `logs/tsc-*.log` · `logs/build-api-fix.log` · `logs/build-admin.log` |

---

## 4. 신규 변이 시험 — 14/14 KILLED · 전건 원복

- 스크립트: `scripts/run_r7b_mutations.py` (각 변이마다 api 재빌드 → `r7b_fc_verify.mjs` + `r7b_m05_verify.mjs` 실행 → 소스 원복 → sha 확인. 14건 완료 후 최종 재빌드·FC/M05 재검증).
- 결과: `results/mutations-r7b/mutations-r7b.json` · `results/mutations-r7b.json`

| 변이 | 대상 방어 | 검출 케이스 | 판정 | 원복 |
|---|---|---|---|---:|
| R7B-MUT-01 | EXT-R6-09 분모 미확인 명시 비율 독립 검사 무력화 | FC-01 | KILLED | OK |
| R7B-MUT-02 | EXT-R6-10 확인된 0원 분모를 양수 전용 선택으로 회귀 | FC-04 | KILLED | OK |
| R7B-MUT-03 | EXT-R6-10 시점 불일치 분기 무력화 | FC-03, FC-13 | KILLED | OK |
| R7B-MUT-04 | EXT-R6-10 통화 범위 미확인 분기 무력화 | FC-13 | KILLED | OK |
| R7B-MUT-05 | EXT-R6-10 공동·그룹 소유권 중복 분기 무력화 | FC-14 | KILLED | OK |
| R7B-MUT-06 | EXT-R6-11 경고 신원에 표현(이름·위치) 혼합 | FC-05, FC-06 | KILLED | OK |
| R7B-MUT-07 | EXT-R6-11 합계 신원에서 대상자별 구성 제거 | FC-07 | KILLED | OK |
| R7B-MUT-08 | EXT-R6-11 기존 확인 표지 부분 해소 재구성 무력화 | FC-08 | KILLED | OK |
| R7B-MUT-09 | EXT-R6-11 서버 소유 표지(클라이언트 초안 제거) 무력화 | FC-15 | KILLED | OK |
| R7B-MUT-10 | EXT-R6-11 전체 해소 시 표지 제거 분기 무력화 | FC-09, FC-16 | KILLED | OK |
| R7B-MUT-11 | EXT-R6-11 복원 유입 기준선(현재 저장본) 무력화 | FC-16 | KILLED | OK |
| R7B-MUT-12 | EXT-R6-11 명시 확인 없는 모순 저장 거부 게이트 무력화 | FC-01·03·04·07·10·11·12·13·14·16 | KILLED | OK |
| R7B-MUT-13 | EXT-R6-M05 사본 병합 오류 구조화 code 제거 | M05-01·02·03·04 | KILLED | OK |
| R7B-MUT-14 | EXT-R6-M05 정본 병합 오류 구조화 code 제거 | M05-05 | KILLED | OK |

- 앵커 14/14 `count==1`, BUILD_FAIL 0, SURVIVED 0. 원복 뒤 소스 3파일 sha = 기준선 sha, 최종 빌드 exit 0, **FC 16/16(65/65) · M05 5/5(12/12)** 재통과(`final-restored.json`).

---

## 5. 경계·정리

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f523…`, tree `95eee996…`, `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일. 수정·커밋·푸시·PR 0.
- **동결 증거**: R6-G 산출 폴더 `SHA256SUMS.txt` 466파일 `sha256sum -c` rc 0(FAILED 0). 입력 `cumulative-r6-from-head.patch` sha256 `0d0e2f05…` 확인.
- **외부·운영**: 운영 DB 0 · IAAS 접촉 0 · GitHub push 0 · 실 텔레그램/AI 호출 0. 외부 통신은 PG18.7 공식 PGDG/Debian 패키지 다운로드(SHA256 대조)뿐, 모든 Node/HTTP 실행은 egress guard, Chromium은 비루프백 요청 abort.
- **정리**: PG는 실행마다 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · **포트 55453 FREE** · `/workspace/.tmp/d03_r7b` 삭제 완료. `results/cleanup.json` 참조.

---

## 6. 한계·잔여·투명 고지

1. **교정 범위 한정**: 계획 경계대로 `routes/admin/*` 3파일만 수정했다. `parse/*`(R7-A)·`lib/correction-history-snapshot.ts`·`scripts/rollback_guard.mjs`(R7-C) 및 다른 제품 파일은 건드리지 않았다. R6-G 보고서의 전체 `node --test` 213파일·DB54 51파일 세트는 이 R7-B 게이트 범위에 없어 재실행하지 않았다(R7-G 통합 라운드 몫).
2. **선재 모순 정책 유지**: R6-B의 "이번 정정이 새로 유입한 모순만 기본 거부(R6B-10)" 정책을 유지했다. 따라서 저장 원본에 이미 있던 모순은 정정이 그 금융 필드를 바꾸지 않는 한 통과한다. FC 시험은 교정을 통해 모순을 유입시키는 방식으로 구성했다.
3. **범위 미확인 판정의 보수성**: 외화(`currency != KRW` 또는 `foreignAmount>0`)나 공동 소유 표식이 있는 금액은 양수 투자액이 존재하면 확정 비교를 하지 않고 UNVERIFIED_SCOPE(400·ack 필요)로 기록한다. 이는 감사 권고("통화·소유 범위가 다르면 판정 불가로 기록")에 따른 보수적 계약이며, 정상 외화 공시 저장은 `acknowledgeFinancialConflict: true`로 범위 미확인 근거를 남겨야 한다. 동일 금액 중복만으로는 소유권 중복을 확정하지 않는다(정상 동액 투자자 오탐 방지).
4. **확인 표지 계약 확장**: `financialConsistency` 표지에 `generatedBy`·`warningIdentities`·`resolvedWarningIdentities`·`revision`·`acknowledgedAt`·`acknowledgedReason`·`evidenceSha256`·`classifications`를 추가했다. R6-B 레거시 표지(status+basis)는 호환 인정된다. `revision`은 신규 확인·신원 변경 시 증가하고, 동일 신원 재저장(표현 갱신)에는 유지된다.
5. **복원 기준선 변경**: 복원은 스냅샷 자체가 아니라 현재 저장본 대비 유입 모순을 판정한다. 그 결과 현재 값이 정상인데 모순 스냅샷을 ack 없이 되돌리는 복원은 400으로 거부된다(FC-16).
6. **산출물 스크립트 수정 2건 투명 기재**: 기존 `r6b_verify.mjs`·`r6b_verify_w.mjs`·`r6b_admin_consistency_browser.mjs` 원본은 그대로 두고, R7-B 산출물 폴더에 `r7b_verify_w.mjs`(W2-17 추가)·`r7b_fc_verify.mjs`·`r7b_m05_verify.mjs`·`run_r7b_mutations.py`를 새로 두었다. 제품 시험 파일은 무수정이다.

---

## 7. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```text
downloads/d03-p2r7-b-admin-consistency-20261230/
  00-R7B-REPORT.md                     (본 보고서)
  r7b-from-r6g.patch                   (3파일, 52,462 B, df950974…)
  results/
    gate-matrix.json · boundary-check.json · cleanup.json
    fc-prefix/ · fc-postfix/           (r7b-fc-verify.json · summary · node/postgres 로그)
    m05-prefix/ · m05-postfix/         (r7b-m05-verify.json · summary)
    r6b-post/ · r6b-final-sanity/      (r6b-verify.json — 20/20)
    w-post/ · w-final-sanity/          (r5b-w.json — 33/33 · W2-17 포함)
    r3b-verify/ · r2b-verify/ · f6-post/
    f1/                                (f1-s1..s6·s5b·unit-admin-post — 76/76 · 358/358)
    r6b-browser/                       (r6b-admin-consistency-browser.json · PNG 3)
    mutations-r7b/ (rec-R7B-MUT-01..14·baseline·final-restored·mutations-r7b.json) · mutations-r7b.json
    mut-R7B-MUT-01..14-{fc,m05}/ · mut-r7b-baseline-*/ · mut-r7b-final-restored-*/
    r6b-pre-baseline/                  (교정 전 r6b_verify 기준선 · 20/20)
  logs/                                (tsc-* · build-api-* · build-admin · f1-*-run · mut-r7b.log · mut-build-* 등 73건)
  scripts/                             (r7b_fc_verify.mjs · r7b_m05_verify.mjs · r7b_verify_w.mjs · run_r7b_mutations.py · 포트 55453/격리 경로로 치환한 R6-G 스크립트 사본 · f1/)
  SHA256SUMS.txt                       (자기 제외 비순환, sha256sum -c 전원 OK)
```
