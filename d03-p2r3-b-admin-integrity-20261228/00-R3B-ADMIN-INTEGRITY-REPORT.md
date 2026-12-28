# 🔧 D-03 P2-R3-B — 관리자 저장 무결성·동시성·파생값 역유입 교정 보고서

- 작성: 2026-12-29 (Asia/Seoul)
- 승인 근거: 사용자 승인 `#176277` (D-03 P2-R3 병렬 보완) · 외부 독립 기술감사 **v8.33** `§8.3 EXT-R2-07` · `§8.4 EXT-R2-08` · `§12.3 EXT-R2-M03` (`attachments/2026-12-29/Pasted text-f7857a9d869d4c6181661de6496eefad.txt`)
- 고정 출발점: `R2-G` 최종 지문 — 누적패치 `cumulative-r2-from-head.patch`(**80파일**, 1,407,954 B, sha256 **`df9b8107ea591994037be00970a7a074d53f2c1497d15093a486f8da9e97a3c9`**) · R2-G raw 지문 `d199b8a354bd535f3b50014f51034e6cd40efdaa87b8aea4f517825ffd62d743`
- 기준 제품 저장소: `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** (tree `95eee996c889d0c798efe51148efaf2d13bf49b8`) — 작업 전후 **무변경**
- 격리 트리: `/workspace/.tmp/d03_r3b/dart` — `p0` `8c26608`(HEAD archive) → `r2g` `07a2b35`(R2-G 누적패치 적용, 텍스트 충돌 0) → **`r3b` `d53d145`**(본 교정)
- 산출물: `/workspace/downloads/d03-p2r3-b-admin-integrity-20261228/` (자기 제외 비순환 `SHA256SUMS.txt`)
- 샌드박스: 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`, PGDG·Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개), **`127.0.0.1:55443`**, role/db `r3b_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell 1148), 임시 루트 `/workspace/.tmp/d03_r3b`(완료 후 삭제)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 교정 패치 | **`r3b-from-r2g.patch`** — **13파일**(+, −), **33,076 B**, sha256 **`e1274b6597d0fc8a1409ed39cf377a0b3d98a657ee31ebcc547a1e392983eb3d`**. 깨끗한 `r2g` 아카이브 `git apply --check` **OK** → 적용 후 `git add -A` 기준 `r3b` 커밋과 diff **0** |
| EXT-R2-07 (V-01~08) 패치 전 | **4/22 케이스 PASS · 73/104 단언** — V-01·02·03·04·07이 표시/정규화 동등성으로 **동시 수정을 200으로 삼킴**(실측). V-05는 시총 변경만으로 신규 편집기 정정이 409(표시 파생 비율이 판정에 끼어듦). V-08은 저장본에 `lowestAdjustmentPrice: null` 역유입 |
| EXT-R2-07 (V-01~08) 패치 후 | **22/22 케이스 · 104/104 단언 PASS** (V-01~08 전건 PASS — 409 차단·표시 호환 보존) |
| EXT-R2-08 패치 전 | 비금액/금액 정정 시 표시 정규화·파생 값 **역유입 실측** — `lowestAdjustmentPrice: null` 키 추가, `marketCapRatio`·`useOfFunds` 저장, 불가능한 하한 **9000→null 실제 손실**, `convertibleShares` **0→표시 계산값(200000)**, `conversionPriceHistory` **5구간→3구간**, `outstandingBonds` 레코드 키 추가 (E-01~13 중 5개만 PASS) |
| EXT-R2-08 패치 후 | **E-01~13 전건 PASS** — 원본 저장값 보존, 파생·정규화 값 비저장, 의도 변경(명시 파생 수정·키 삭제·중첩 금액/사채 수정) 저장, 사본(`dart_power_map_disclosures`·정본)에도 역유입 0, 금액/비금액 왕복 보존 |
| EXT-R2-M03 (`unit-admin` 환경 차단) | 격리 PG18.7 `DATABASE_URL` 제공 → `power-map-person-context-key.test.ts` **6/6 PASS** · unit-admin 전체 **358/358 PASS** (패치 전·후 동일). `DATABASE_URL` 없이 돌리면 기존처럼 파일 로드 실패(`DATABASE_URL must be set`, 0/1) — R2-G의 352/353 원인 확정 |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` 전부 **exit 0(0B)** · api `node ./build.mjs` **exit 0(184파일, `version=20261229-0044 commit=d53d145`)** · admin `vite build` **exit 0(104파일)** · orval 재생성(생성물 변경 = `previousVersion` 1필드 추가뿐) |
| 회귀(최종 빌드) | `r2b-api` **26/26 · 111/111** · `F6` **51/51**(reports 17·pm-disclosure 17·pm-backfill 17, HTTP 61콜) · `F1` **76/76**(S1 9·S2 11·S3 14·S4 15·S5 9·S5b 6·S6 12) · `unit-admin` **358/358** |
| Chromium 관리자 종단 | **15/15 PASS** — 신규 편집기가 `previousExtracted`(표시 기준선, null 포함)·`previousVersion`(저장 원본, 키 누락) 분리 전송 → 200, DB 정본·사본에 키·파생 역유입 0, 편집 중 타 경로가 저장 원본을 `키 누락→명시적 null`로 바꾸면 **409**·안내 문구 표시·DB 타 경로 값 유지. 비루프백 요청 8건 abort · console error 0 · 스크린샷 2장 |
| 변이 시험 | 신규 방어선 7종 **7/7 KILLED**, 전건 원복(소스 sha·정규화 dist 지문 일치) |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 동결 증거 `d03-p2r2-*` 5폴더 `sha256sum -c` FAILED 0 · PG18.7 `pg_ctl stop` rc 0 · `postmaster.pid` 없음 · 포트 **55443 FREE** · `/workspace/.tmp/d03_r3b`(865,424,774 B) 삭제 · 운영 DB/외부 수집/실발송/AI 호출/GitHub 업로드 0 |

---

## 1. 교정 범위·패치

### 1.1 변경 13파일 (`git diff r2g r3b`)

| 구분 | 파일 | 내용 |
|---|---|---|
| API 계약 | `lib/api-spec/openapi.yaml` | `ReportExtractionCorrectionInput`·`PowerMapExtractionCorrectionInput`에 선택 필드 `previousVersion`(object) 추가 + 설명 |
| 생성물 | `lib/api-zod/src/generated/{api.ts,types/index.ts,types/reportExtractionCorrectionInput.ts,types/powerMapExtractionCorrectionInput.ts}` + 신규 `types/{report,powerMap}ExtractionCorrectionInputPreviousVersion.ts` | orval v8.30 재생성 (`previousVersion` optional 1필드 추가만) |
| 생성물 | `lib/api-client-react/src/generated/api.schemas.ts` | 위 타입 반영 |
| 서버 공통 | `artifacts/api-server/src/routes/admin/shared.ts` | `correctionPreviousVersionMatches` 재정의 · `resolveCorrectionDisplayBaseline` 신규 · `applyIntentionalExtractionChanges` 신규 · `prepareCorrection`에 `storedOriginal`/`displayBaseline` 경계 · `updatePowerMapExtraction` 델타 기준선·재귀 병합 |
| 서버 경로 | `artifacts/api-server/src/routes/admin/reports.ts` · `power-map.ts` | `previousVersion` 전달, 표시 투영/기준선 분리, 최종 저장본 = 의도 변경 병합본, 응답 `extracted`도 최종본 |
| 관리자 UI | `artifacts/dart-admin/src/pages/reports/detail.tsx` | 저장·복구 시 `previousExtracted`=표시 기준선, `previousVersion`=`extractionVersion` |
| 관리자 UI | `artifacts/dart-admin/src/components/power-map/source-data-inspector.tsx` | `previousVersion`=원천 GET `extracted`(원천 GET은 저장 원본 그대로) |

- `R3-A`(파서/사건 귀속 `parse/*`) 파일 무변경. `r2b-followup-ext-r1-06.patch`(EXT-R1-06 분리 패치) 미포함·미혼합.

### 1.2 패치 검증

- 깨끗한 `r2g` worktree(`git worktree add r2g`)에서 `git apply --check` **rc 0** → `git apply` → `git add -A` 후 `git diff --cached r3b --stat` **0줄**(완전 재현). 산출물: `r3b-from-r2g.patch`(13파일, 33,076 B, sha256 `e1274b65…`).

---

## 2. 패치 전 재현 실측 (R2-G 트리, 실 PG18.7 55443 · 실 HTTP `dist/app.mjs`)

검증 스크립트 `scripts/r3b_verify.mjs` — 22케이스(V-01~08, E-01~13) 104단언. 신규 편집기 요청 모양은 `{previousExtracted: 직전 표시 초안, previousVersion: extractionVersion(저장 원본), extracted: 초안 수정본, reason}`이며, R2-G 서버는 `previousVersion`을 모르므로(구 스키마가 무시) 종전 `previousExtracted` 판정·초안 저장 동작을 그대로 실측한다. **같은 스크립트**로 패치 전(r2g 빌드)·패치 후(r3b 빌드)를 각각 실행했다(`results/r3b-verify-prepatch/`, `results/r3b-verify-postpatch/`).

### 2.1 EXT-R2-07 — `correctionPreviousVersionMatches` 혼용 확인 (V-01~08)

R2-G `shared.ts`의 `correctionPreviousVersionMatches`는 ① 정확 일치 ② **`normalizeExtractedTerms` 양쪽 적용 결과 동등** ③ **현재 GET 표시 투영 동등** 셋 중 하나면 같은 버전으로 인정했다. ②·③은 동시 수정을 구분하지 못한다.

| ID | 시나리오 | 패치 전 실측 | 패치 후 |
|---|---|---|---:|
| V-01 | 원본 키 누락 → 명시적 null 변경(타 경로) | 2/5 · stale 신규 원본 정정 **200**(삼킴, 이력 1, 타 경로 값 덮음) | 5/5 PASS (409) |
| V-02 | 정규화로 제거되는 조정 이력 꼬리 변경 | 2/5 · stale 정정 **200**(3구간=3구간으로 normalize 동등) | 5/5 PASS (409) |
| V-03 | 전환가능주식수 0→계산값(200000) 변경 후 표시 동일 | 4/6 · stale 정정 **200** | 6/6 PASS (409) |
| V-04 | 사채 레코드 일부 변경(키 추가) | 4/6 · stale 정정 **200** | 6/6 PASS (409) |
| V-05 | 시가총액 변경으로 표시 비율만 변화(10→5) | 3/5 · 신규 원본 일치인데 **409**(표시 비율 때문에 차단)·역유입 위험 | 5/5 PASS (200, `marketCapRatio` 비저장) |
| V-06 | 다른 관리자 경로 금융정보 정정 후 stale reports | 3/3 PASS (409) | 3/3 PASS (409) |
| V-07 | 신규 원본 버전 있는데 호환 비교만 일치 | 1/4 · **200**(호환 폴백이 원본 불일치를 덮음) | 4/4 PASS (409) |
| V-08 | 구 클라이언트가 표시 객체만 전달 | 3/4 · 200은 되나 저장본에 `lowestAdjustmentPrice: null` 역유입 | 4/4 PASS (200·역유입 0) |

- 패치 전 합계 **4/22 케이스 · 73/104 단언** → 패치 후 **22/22 · 104/104**.

### 2.2 EXT-R2-08 — 표시 파생·정규화 값 저장본 역유입 경로 전수 추적

**역유입 경로(패치 전 코드 기준)**

1. `detail.tsx:693` `beginExtractionEdit` — 편집기 초안을 `report.extracted`(= GET 표시용 객체)로 시작.
2. `shared.ts:1105` `buildDisplayExtracted` — `normalizeExtractedTerms(extracted)` 적용 후 `marketCapRatio`(fundingAmount/marketCap×100, 현재 시가총액 시점 의존)·`useOfFunds`(useOfFundsItems 금액 문자열)를 **표시용으로 파생 추가**.
3. `lib/disclosure-domain/src/bonds.ts:63` `normalizeExtractedTerms` — 최상위 `lowestAdjustmentPrice`를 항상 `normalizeLowestAdjustmentPrice(...)`로 **덮어씀**(키 누락→`null` 생성, 전환가액보다 큰 하한→`null`), `outstandingBonds`·`treasuryBondAcquisition/Sale` 각 레코드를 `normalizeBondRecord`(bonds.ts:50)로 재구성(`lowestAdjustmentPrice`·`convertibleShares` 키 추가/0→계산값), `conversionPriceHistory` 꼬리 반복 블록 제거.
4. `detail.tsx:704` `handleSaveExtractionCorrection` — 수정 후 초안 **전체**를 `extracted`로 전송.
5. `reports.ts:725` POST — `persistExtracted(row, preparedFinal.extracted)`로 **요청 초안을 그대로 저장**(`prepareCorrection`은 입력 검증 후 `extracted`를 그대로 반환). `power-map.ts:4151` 동일.
6. 사본 병합 `updatePowerMapExtraction(sibling.stored, previousExtracted, extracted)` — 패치 전 `previousExtracted`=저장 원본(키 누락)·`extracted`=표시 초안이면 **정규화 차이 전부가 "변경"으로 보여** 사본으로도 델타 유입(중첩 사채 배열은 통째 대체).
7. 저장 단일 창구 `service.ts:454` `enforceValueDomain`(기존 값 도메인 계약, 계열 1) — `applyGuards:false`여도 실행되어 전환가능주식수 0을 `null`로 비우고 `gateIssues`(info)를 남김. **표시 정규화와 별개인 기존 계약**으로 확인(사본 직접 UPDATE는 이 게이트를 지나지 않아 0 유지).

**실측(패치 전 저장본)**

| ID | 케이스 | 패치 전 저장본 | 패치 후 |
|---|---|---|---:|
| E-01 | 키 누락 레거시 행 비금액 정정 | `lowestAdjustmentPrice: null` **키 생성**(정본) | 6/6 PASS — 키 없음·사본 키 없음·이력 계약 유지 |
| E-02 | `marketCapRatio`(10)·`useOfFunds` 문자열 파생 | **두 키 저장** | 7/7 PASS — 정본·사본 모두 파생 키 없음, useOfFundsItems 유지 |
| E-03 | 표시가 null로 숨기는 원본 하한 9000(>전환가 5000) | **9000→null 실제 손실** | 5/5 PASS — 9000 보존(정본·사본) |
| E-04 | 사채 `convertibleShares: 0`→표시 계산값 200000 | **0→200000** | 4/4 PASS — 표시 계산값 미기입(정본은 기존 값 도메인 계약으로 0→null+gateIssue, 사본 0 유지) |
| E-05 | `conversionPriceHistory` 꼬리 중복(5구간) | **5→3구간 절단** | 4/4 PASS — 5구간 보존 |
| E-06 | `outstandingBonds` 레코드별 정규화 | bond0에 키 추가·계산값 | 5/5 PASS — 키 추가 0·계산값 미기입·bond1 원본 |
| E-07 | 중첩 의도 변경(bond0.balance만) | 키·계산값(120000) 역유입, 사본도 배열 통째 대체 | 5/5 PASS — balance만 반영·파생 미기입(정본·사본) |
| E-08 | 파생 필드 명시 변경 | 5/5 PASS(의도 변경 저장) | 5/5 PASS |
| E-09 | 금액 정정 2회 연속(숫자 행) | 5/5 PASS | 5/5 PASS |
| E-09b | 금액 정정(키 누락 레거시) | 금액 반영+**키 역유입** | 3/3 PASS |
| E-10 | 금액 정정 시 파생 비율 비저장 | **10 저장**(표시 고정) | 4/4 PASS — 비저장·표시는 새 금액으로 12 재계산 |
| E-11 | 초안에서 키 삭제(legacyNote) | 삭제+**키 역유입** | 3/3 PASS — 삭제 반영·키 없음 |
| E-12 | power-map(disclosure) 비금액 정정 | 신규 모양은 통과·**구 호환 경로에서 키 역유입** | 6/6 PASS |
| E-13 | power-map(backfill) 비금액 정정 | 4/4 PASS | 4/4 PASS |

### 2.3 EXT-R2-M03 — `unit-admin` 환경 차단 시험 확정

| 실행 | 환경 | 결과 |
|---|---|---:|
| `power-map-person-context-key.test.ts` 단독 (패치 전) | `DATABASE_URL`=격리 PG18.7(55443) | **6/6 PASS** (`results/unit-admin/m03-prepatch/`) |
| `power-map-person-context-key.test.ts` 단독, `DATABASE_URL` 없음 | — | **0/1 FAIL** — `Error: DATABASE_URL must be set` (파일 로드 실패, `logs/m03-without-db-env.log`) → R2-G 352/353의 원인 확정 |
| `unit-admin` 전체 `test/*.test.ts` (패치 전) | `DATABASE_URL`=격리 PG18.7 | **358/358 PASS** (`results/unit-admin/unit-admin-prepatch/`) |
| `unit-admin` 전체 (패치 후 최종 빌드) | `DATABASE_URL`=격리 PG18.7 | **358/358 PASS** (`results/unit-admin/unit-admin-postpatch/`) |

- R2-G 보고의 353건은 이 파일이 로드 실패로 **1건**으로 집계된 상태(352+1)이고, DB env 제공 시 6건이 실제로 실행되어 358건이 된다. 시험은 skip·대체 구현 없이 **실 PG**로 실행했다.

---

## 3. 최소 구조 교정

### 3.1 EXT-R2-07 — 원본 버전 판정과 표시 호환의 엄격 분리

`correctionPreviousVersionMatches({storedExtracted, previousExtracted, displayExtracted, previousVersion})`:

| 요청 방식 | 버전 판정 (교정 후) |
|---|---|
| `previousVersion`(신규 편집기: 저장 원본 `extractionVersion`) 제공 | **저장 원본과 정확 JSON 일치만**(`correctionJsonMatches`). 표시 투영·정규화 동등성 폴백 **금지** |
| `previousVersion` 없음(구 클라이언트) | 저장 원본 정확 일치 **또는** 현재 GET 표시 투영(`displayExtracted`) 정확 일치만 — **정규화 동등성 분기 삭제** |
| 두 값 모두 제공 | `previousVersion` 정확 일치가 판정을 단독 결정(호환 비교가 일치해도 원본 불일치면 409) |
| 불일치 | 409 (`최신 추출값이 다른 변경으로 바뀌었습니다…`) |

- 신규 편집기(`detail.tsx`): 저장 `previousExtracted`=`baseExtracted`(GET 표시 기준선), `previousVersion`=`extractionVersion`(저장 원본). 복구 경로도 동일 분리.
- power-map UI(`source-data-inspector.tsx`): power-map 원천 GET은 저장 원본을 그대로 주므로 `previousExtracted`=원천 GET, `previousVersion`=같은 원천 GET(정확 일치 전용).

### 3.2 EXT-R2-08 — ① 저장 원본 ↔ ② 표시 초안 ↔ ③ 변경 의도 분리

- `applyIntentionalExtractionChanges(storedOriginal, displayBaseline, displayDraft)`:
  - 기준선↔초안이 같은 키(하위 트리)는 **저장 원본의 원래 값·형상을 그대로 둔다**(누락 키 생성 0, 훼손 0).
  - 기준선에서 초안으로 **바뀐 키만** 원본에 반영, 초안에서 빠진 키는 삭제(사용자 의도).
  - 객체·같은 길이의 객체 배열은 **재귀 델타 병합**(사채 배열 일부 수정 시 다른 원소의 표시 정규화 값이 섞이지 않음).
- `resolveCorrectionDisplayBaseline`: 신규 편집기(`previousVersion` 제공)는 `previousExtracted`(화면이 본 표시 기준선 — 시총이 바뀌어 현재 표시 투영과 달라도 사용자가 본 기준선), 구 클라이언트는 서버가 저장 원본에서 만든 `buildDisplayExtracted` 투영.
- `prepareCorrection`: `storedOriginal`이 주어지면 최종 저장본 = `applyIntentionalExtractionChanges(storedOriginal, displayBaseline, extracted)`. 사본(`mergedCopies`) 델타도 `deltaBaseline`(표시 기준선) 기준으로 계산하고, 비어 있는 사본은 최종본 전체 복사. 최종 재검증 대상도 최종본.
- `updatePowerMapExtraction`: 비-`recipientDetails` 키는 재귀 델타 병합. **`amountCandidates`는 기존 교체 계약 유지**(F6-X: 사본 행에 물리 키를 되살린 경우 키 없는 후보와의 약한 신원 혼합을 최종 재검증 400으로 막는 기존 계약 보존). `recipientDetails`의 출처 보존 병합도 그대로.
- 저장 이후 이력 `correctedExtracted`는 **요청 초안**으로 유지(R2-B `111단언` 계약). 저장 원본 `previousExtracted`는 그대로 원본.

---

## 4. 패치 후 검증 (최종 빌드 `d53d145`, 2026-12-29 00:44)

| 게이트 | 결과 | 증거 |
|---|---|---|
| tsc 루트 `--build` / 루트 / api / admin `--noEmit` | 전부 **exit 0 (0B)** | `logs/tsc-root-build.log`, `tsc-root.log`, `tsc-api.log`, `tsc-admin.log` |
| api build / admin build | exit 0 · **184파일** / **104파일** · 스탬프 `version=20261229-0044 commit=d53d145 buildTime=2026-12-29T00:44:25+09:00` | `logs/build-api-final.log`, `build-admin-final.log` |
| `r3b_verify` (V-01~08 · E-01~13) | **22/22 · 104/104** (HTTP 56콜, egress 0) | `results/r3b-verify-postpatch/r3b-verify.json` |
| `r2b_verify` (EXT-R1-07·03 회귀) | **26/26 · 111/111** (HTTP 40콜) — 패치 전과 동일 | `results/r2b-api-postpatch/r2b-api.json` |
| `F6` 3경로 | **51/51** (17·17·17) | `results/f6-postpatch/f6.json` |
| `F1` 7태그 | **76/76** — S1 9 · S2 11 · S3 14 · S4 15 · S5 9 · S5b 6 · S6 12 (전부 `allPass:true`) | `results/f1/f1-*-postpatch/` |
| `unit-admin` 전체 | **358/358 PASS** (`power-map-person-context-key` 6/6 포함, 실 PG `DATABASE_URL`) | `results/unit-admin/unit-admin-postpatch/` |
| Chromium 관리자 종단 | **15/15 PASS**, 비루프백 8건 abort, console error 0 | `results/r3b-admin-browser/r3b-admin-browser.json` |
| 변이 7종 | **7/7 KILLED · allRestored** | `results/r3b-mutations/mutation-verification.json` |
| PG 서버 로그(r3b/r2b-api/f6/browser) | deadlock **0** · 57014 **0** | 각 결과 폴더 `postgres-server.log` |

### 4.1 Chromium 관리자 종단 실측 (실 admin 빌드 104파일 + 실 `dist/app.mjs` + 실 PG18.7)

- A1·A2 GET: 표시 `extracted`에 `lowestAdjustmentPrice: null`, `extractionVersion`은 키 누락 원본.
- A3 편집기 초안은 표시 정규화 객체(`lowestAdjustmentPrice: null`)에서 시작.
- B1~B3 저장 200 · **UI 요청 본문: `previousExtracted`(null 포함 표시 기준선) / `previousVersion`(키 누락 저장 원본) / `extracted`(null 포함 초안)** 분리 전송 확인 · 성공 토스트·편집기 닫힘.
- C1~C3 독립 새 DB 연결 재조회: 정본·사본 모두 `fundingAmount 2,300,000,000`·`legacyNote` 갱신, **`lowestAdjustmentPrice` 키 없음**, 사본 `siblingOnlyField` 보존, 이력 1건.
- D1·D2 새로고침: 이력 카드 1건, 재편집 초안은 표시 정규화(null)+저장된 새 금액으로 시작.
- E1~E3 편집 중 타 경로가 저장 원본을 `키 누락→명시적 null`로 변경 → UI 저장 **HTTP 409**, `최신 추출값이 다른 변경으로 바뀌었습니다` 표시, DB 타 경로 값 유지·내 수정 미반영·이력 1건 유지.
- 스크린샷: `d03-r3b-admin-01-editor-legacy-draft.png`(1440×1000, 편집기 초안에 `lowestAdjustmentPrice: null` 포함·변경 항목 `legacyNote, 공시 금액`·저장 버튼), `d03-r3b-admin-02-after-save-editor.png`(1440×1000, 새로고침 후 재편집 초안 2.3B·null).

---

## 5. 변이 시험 (신규 방어선 7종)

`scripts/run_r3b_mutations.py` — 방어선별 1곳 치환 → `node build.mjs` → `r3b_verify` 실 PG18.7+HTTP → 원복 → 재빌드 → 소스 sha·정규화 dist 지문 대조. 기준 정규화 dist 지문 `2677c6a3b63181b23bed37cdee76578054d01612b85efa52200bf5840521874c` = 최종 산출 지문과 일치.

| 변이 | 방어선 / 내용 | 검출 실패 케이스 | 판정 | 원복 |
|---|---|---|---|---:|
| R3B-MUT-01 | EXT-R2-07 `previousVersion` 정확 일치 분기 무력화(구 호환 경로 낙하) | V-01·02·03·04·05·07 (89/104) | **KILLED** | sha·지문 일치 |
| R3B-MUT-02 | `previousVersion` 불일치 시 표시 투영 동등성 폴백 재허용 | V-01·02·03·04·07 (91/104) | **KILLED** | 일치 |
| R3B-MUT-03 | `previousVersion` 불일치 시 정규화 동등성 폴백 재허용 | V-01·02·03·04·07 (91/104) | **KILLED** | 일치 |
| R3B-MUT-04 | EXT-R2-08 경계 무력화(표시 초안 통째 저장) | V-05·V-08·E-01~07·E-09b·E-10·E-11·E-12 (88/104) | **KILLED** | 일치 |
| R3B-MUT-05 | 중첩 배열 원소 재귀 병합 제거(초안 배열 통째 대체) | E-07 (102/104) | **KILLED** | 일치 |
| R3B-MUT-06 | 기준선을 표시 초안 대신 저장 원본으로 오용 | V-05·E-01~07·E-09b·E-10·E-11 (82/104) | **KILLED** | 일치 |
| R3B-MUT-07 | 구 클라이언트 표시 투영 호환 경로 제거 | V-08·E-12 (98/104) | **KILLED** | 일치 |

`allKilled: true` · `allRestored: true` (`results/r3b-mutations/`, 케이스별 결과 `cases/R3B-MUT-0x/`).

---

## 6. 지문 (`results/fingerprints.json`)

| 대상 | 파일 | 지문 (매니페스트 sha256) | 매니페스트 |
|---|---:|---|---|
| 소스 트리 (`git ls-files`, `r3b`) | 1,481 | **`095756ae1ca4148d7d0a24bf39bab9b8389cacc12e46e6512bc934d133ff4106`** | `results/source-files-final.sha256` |
| api dist (raw) | 184 | `7fe6053064894718095ceeb790768026c6195f8f12c68f4eec27de63a9c056ba` | `results/api-dist-files-final.sha256` |
| api dist (스탬프 2토큰 정규화) | 184 | **`2677c6a3b63181b23bed37cdee76578054d01612b85efa52200bf5840521874c`** | — |
| admin dist | 104 | `8a77ed4058f6d445d995b9609e1bce146c45b2bc62478ab5829f96a378032d79` | `results/admin-dist-files-final.sha256` |
| 결합 raw (src/api-dist/admin-dist) | 1,769 | `1473015bd64a5bdb6ea6578fcd3870ff36af83030828e8c0e1f89bbb9c239f80` | `results/final-single-fingerprint-final.manifest.sha256` |
| 결합 정규화(스탬프 2토큰) | 1,769 | `2a3935ce06dca85a5a8010bc9233cf521d067866be9fbe4f927fd9b86ce78fec` | `results/final-single-fingerprint-normalized.manifest.sha256` |
| **패치 `r3b-from-r2g.patch`** | 13 | **`e1274b6597d0fc8a1409ed39cf377a0b3d98a657ee31ebcc547a1e392983eb3d`** (33,076 B) | — |

- 변경 13파일별 sha256·bytes: `results/fingerprints.json:changedSourceHashes`.

---

## 7. 경계·동결·자원·정리 (`results/boundary-check.json`, `results/resource-and-cleanup.json`)

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일, 쓰기·커밋·푸시·PR 0.
- **동결 증거**: `downloads/d03-p2r2-a-event-attribution-20261228`, `d03-p2r2-audit-pack-20261228`, `d03-p2r2-b-admin-legacy-caption-20261228`, `d03-p2r2-c-final-evidence-20261228`, `d03-p2r2-g-final-integrated-20261228` 전수 `sha256sum -c SHA256SUMS.txt --quiet` **rc 0 · FAILED 0**(읽기만).
- **입력 패치**: `cumulative-r2-from-head.patch` sha256 `df9b8107…` 브리프 값 일치, 무수정.
- **외부·운영**: 운영 DB 0 · 외부 수집 0 · 실 텔레그램 0 · AI 호출 0 · GitHub 업로드 0. 모든 Node 실행 preload egress guard(비루프백 `ENETUNREACH`), Chromium 비루프백 8건 abort. 외부 통신은 PG18.7 공식 PGDG/Debian 패키지 인덱스·`.deb` 다운로드(SHA256 대조, `logs/setup-report.json`·`logs/setup_pg.log`)뿐.
- **자원(삭제 전)**: 임시 루트 `/workspace/.tmp/d03_r3b` **865,424,774 B**(≈825 MiB) — PGDATA 87,446,424 B · PG sysroot 75,711,674 B(공식 `.deb` 포함 pgsetup 104,464,385 B) · 제품 사본 트리 666,252,149 B · f1out 1,264,064 B · results 3,203,114 B · scripts 385,708 B · logs 30,130 B. MemAvailable 2.7 GiB · 디스크 여유 240.3 GB(224 GiB).
- **정리**: 모든 PG 실행 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 최종 포트 **55443 FREE** · `/workspace/.tmp/d03_r3b` **삭제 완료**(확인: `results/resource-and-cleanup.json`).

---

## 8. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```
/workspace/downloads/d03-p2r3-b-admin-integrity-20261228/
├── 00-R3B-ADMIN-INTEGRITY-REPORT.md            (본 보고서)
├── r3b-from-r2g.patch                           (13파일, 33,076 B, e1274b65…)
├── d03-r3b-admin-01-editor-legacy-draft.png     (Chromium 실 렌더 1440×1000)
├── d03-r3b-admin-02-after-save-editor.png       (Chromium 실 렌더 1440×1000)
├── results/
│   ├── r3b-verify-postpatch/                    (22/22·104/104 r3b-verify.json·node.log·http.jsonl·summary.json·postgres-server.log)
│   ├── r3b-verify-prepatch/                     (패치 전 4/22·73/104 동일 구성)
│   ├── r2b-api-postpatch/ · r2b-api-prepatch/   (26/26·111/111)
│   ├── f6-postpatch/                            (51/51, f6.json·http.jsonl·node.log)
│   ├── f1/                                      (f1-s1…s6, s5b-postpatch 7폴더: json·http.jsonl·postgres-server.log·summary)
│   ├── unit-admin/                              (m03-prepatch · unit-admin-prepatch · unit-admin-postpatch)
│   ├── r3b-admin-browser/                       (15/15 json·node.log·postgres-server.log·png 2장)
│   ├── r3b-mutations/                           (mutation-verification.json · run 로그 · cases/R3B-MUT-01…07/)
│   ├── fingerprints.json · source-files-final.sha256 · api-dist-files-final.sha256 · admin-dist-files-final.sha256
│   ├── final-single-fingerprint-{final,normalized}.manifest.sha256
│   ├── boundary-check.json · resource-and-cleanup.json · resource-samples.jsonl
├── logs/                                        (tsc x4 · build-api/admin-final · orval · setup_pg · setup-report · initdb · pg-init ·
│                                                 r2b-api/r3b-prepatch/r3b-postpatch/f6/unit-admin/browser/mut-r3b 실행 로그 ·
│                                                 m03-without-db-env · f1 run 로그)
├── scripts/                                     (setup_pg.py · pg_r2g.py · r2g_run.py · r2g_f1_pg.py · run_tsx_test.py ·
│                                                 r3b_verify.mjs · r3b_admin_browser.mjs · r3b_fp.py · run_r3b_mutations.py ·
│                                                 r2b_verify.mjs · f6_*.mjs · r2g_egress_guard.mjs · f1/*)
└── SHA256SUMS.txt                               (자기 제외 비순환, 전건 OK)
```

---

## 9. 한계·잔여·후속

1. **구 클라이언트 호환 경로의 한계**: `previousVersion` 없는 구 요청은 "현재 GET 표시 투영과 정확 일치"만 허용한다. 표시 투영이 같은 저장 원본 변경(예: 키 누락→명시적 null)은 표시 투영만으로 구분할 수 없어, 구 클라이언트의 그런 변경은 여전히 통과된다(설계상 제한된 호환 경로). 신규 편집기는 `previousVersion` 정확 일치로 차단된다(V-01·V-07 PASS). 구 UI 배포 후에는 호환 경로 비활성화 여부를 별도 결정할 수 있다.
2. **이력 `correctedExtracted`는 요청 초안**(표시 정규화 포함)으로 유지 — R2-B `111단언` 계약(`hist.corrected == 요청본`) 준수를 위한 선택이며, 실제 저장본은 최종 병합본이다. 복구(restore) UI는 이 초안을 `extracted`로 다시 보내는데, 서버가 현재 저장본 기준 델타로 병합하므로 저장본 역유입은 막힌다(다만 복구 시점의 표시 파생 값이 현재 표시와 다른 경우 사용자 변경으로 해석될 수 있는 엣지 — 별도 테스트 미실시).
3. **값 도메인 가드(e계열 1)**: 전환가능주식수 0은 `persistExtracted`의 `enforceValueDomain`이 `null`+`gateIssues(info)`로 비운다(기존 계약). E-04·06·07 정본 기대를 이 계약 기준으로 기록했고, 사본은 게이트를 지나지 않아 0을 유지한다. 이는 표시 정규화 역유입과 별개다.
4. **배열 길이가 달라지는 중첩 편집**(사채 배열 원소 추가/삭제, `outstandingBonds` 길이 변경): 같은 길이 객체 배열만 재귀 델타 병합이며, 길이가 다르면 초안 배열로 대체된다(그 배열 안의 표시 정규화 값이 섞일 수 있는 엣지). `recipientDetails`·`amountCandidates`는 기존 병합/교체 계약을 유지한다(F6-X 400 보존).
5. **재실행하지 않은 기존 게이트**: `DB54` 51파일 전체·전체 `node --test`·`parse-golden-corpus`·골든63·R2-A ZA 변이는 이번 브리프의 필수 게이트가 아니어서 재실행하지 않았다. R2-G 대비 소스 변경은 `routes/admin/*`·`dart-admin` UI·생성 타입·`openapi.yaml`뿐이며 `parse/*`(R3-A 영역)와 수집·렌더 경로는 무변경이다. 참고로 기존 `admin-reports-api`의 `deepEqual(correctedReport.extracted, correctedExtracted)` 실패(`lowestAdjustmentPrice: null` 기대 불일치)는 표시 정규화를 유지했으므로 그대로 남는다(기존 실패).
6. **R2-B 레거시 브라우저 시험(`r2b_admin_browser.mjs`, 18단언)**은 구 UI(원본을 previousExtracted로 전송) 계약을 전제하므로 재실행하지 않았고, 신규 `r3b_admin_browser.mjs`(15단언)로 새 UI 계약을 실측했다. R2-B API 26/26(111)은 그대로 PASS다.
7. **운영 반영 없음**: 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았다. 채택·업로드는 별도 승인 단계.
