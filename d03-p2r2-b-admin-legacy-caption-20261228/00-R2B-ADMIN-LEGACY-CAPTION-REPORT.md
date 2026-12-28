# 🛠️ D-03 R2-B — 레거시 관리자 정정 409 · 비객체 동반 사본 · FIND-07 하단 보조 캡션 · 동시 DDL/기동 동기화 진단 보고서

- 작성: 2026-12-28 (Asia/Seoul)
- 승인 근거: 사용자 승인 `#175946` · 외부 독립 기술감사 `DART 외부 독립 기술감사 v8.32` (`attachments/2026-12-28/Pasted text-514965463fe94bc6866d6d43ebb0d204.txt`) — `§5.3 EXT-R1-03`, `§9.1 EXT-R1-06`, `§9.2~9.3 EXT-R1-07~08`
- 기준선: 제품 저장소 `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** — 영구 읽기 전용, 작업 전후 무변경(HEAD·상태 동일)
- 출발 트리: 제품 HEAD 깨끗한 `git archive`(1,440파일) + R1-G `cumulative-final-from-head.patch`(70파일, sha256 `fa68613a…`, 로컬 커밋 `ea92d30`)
- 최종 트리(격리, `r2b-followup` 로컬 커밋 `0806079`):
  - `r2b-main` `0c18cb5` — **본 패치 13파일** (390+, 68−)
  - `r2b-followup` `0806079` — **분리 후속 패치 7파일** (63+, 22−)
- 산출물: `/workspace/downloads/d03-p2r2-b-admin-legacy-caption-20261228/` (자기 제외 비순환 `SHA256SUMS.txt`)
- 샌드박스: 실 PostgreSQL **18.7** (`Debian 18.7-1.pgdg13+5`, PGDG·Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개), `127.0.0.1:55440` · 실 `dist/app.mjs`/`dist/index.mjs` HTTP · 로컬 Chromium(Playwright `chromium_headless_shell-1148`) · 비루프백 egress preload 차단 · 임시공간 `/workspace/.tmp/d03_r2b`(완료 후 삭제)
- 운영 DB/외부 수집/실발송/GitHub 업로드 **0건**

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| **EXT-R1-07 레거시 관리자 정정 409** | **해소.** 표시용 정규화 객체와 동시성 판정 원본 버전을 분리(`GET`에 `extractionVersion` 추가 + 관리자 편집기가 이를 `previousExtracted`로 전송)하고, 서버 판정은 `correctionPreviousVersionMatches` 하나로 통일 — ① exact(저장 원본) ② 허용된 정규화 동등성(`normalizeExtractedTerms`가 손대는 필드 한정) ③ 해당 GET 표시 투영 동등성. 실제 동시 수정·타 경로 변경·재시도는 계속 409. **필수 반례 7건 전건 PASS** (`r2b-api` 26케이스·111단언 PASS, 브라우저 18/18 PASS) |
| **EXT-R1-03 비객체 동반 사본 `F6-L01~05`** | **도달 가능성 조사 후 최소 교정.** `extracted` 컬럼은 두 표 모두 `NOT NULL`이라 **SQL NULL은 도달 불가**(INSERT 23502 실증). 실제 미추출 표현은 기본값 `{}`(빈 객체)이며, JSON null·배열·문자열·숫자·불리언은 jsonb가 허용하므로 레거시/손상 상태로 도달 가능. 교정 전에는 `{}` 치환 후 델타만 덮어써 **손상 사본이 조용히 사라지고 부분 객체가 남음**(기준선 20/26 FAIL로 재현). 교정 후: 비객체 사본은 **덮어쓰지 않고 400 거부**, 빈 객체 `{}`는 **정정본 전체 사본**, 정상 객체는 기존 델타 병합(사본 전용 필드 보존). **F6-L01~05 × 3경로(reports·pm-disclosure·pm-backfill) 전건 PASS** |
| **EXT-R1-08 FIND-07 하단 보조 캡션** | **단일 상태 분류 함수로 통합.** `classifyRecipientAmount`(CONFIRMED·ZERO·HELD·CONFLICT·ABSENT) 하나에서 행 라벨·하단 캡션·상태별 개수·확인 금액 합계 포함 대상을 모두 파생. 0원 명시는 CONFIRMED 금액(ZERO)으로 포함되고 미기재로 세지 않음. 화면 실측: `확인 금액 100억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳` / 하단 `확인 금액 100억 / 총 120억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳` — `3곳 금액 미기재`·`확인 합계` 제거. **Playwright Chromium 실 렌더 18/18 PASS + 스크린샷 4장** |
| **EXT-R1-06 동시 DDL 23505 · history NOT NULL** | **격리 PG18.7에서 둘 다 재현·원인 확정.** ① `ensureDisclosureIssuesSchema` 등 6개 모듈의 `let schemaReady = false` 캐시가 동시 최초 호출 때 각자 DDL을 돌려 `23505 pg_type_typname_nsp_index`(실요청 4건 동시 정정에서 2건 투영 실패 `disclosure issues projection failed` 재현) ② `index.ts` 기동 동기화가 `summary NULL`을 `NOT NULL` 컬럼에 넣어 `23502`로 문장 전체 실패(동기화 0행, 경고로 삼켜짐). **진단 문서 + 분리 후속 패치**(6개 ensure 단일 비행(single-flight)화 + 기동 동기화 `''` 플레이스홀더) — 수정 전 7/7 재현, 수정 후 5/5 해소(동시 정정 3회 반복 투영 4/4·DDL 오류 0, 최초 기동 동기화 1건 정상·요약 생성) |
| **패치·검증** | `r2b-from-r1g.patch`(13파일, 41,960 B, sha256 `384e61ca…`) — 깨끗한 R1-G 트리 `git apply --check` **OK**, `r2b-followup-ext-r1-06.patch`(7파일, 8,473 B, sha256 `94fbdf7b…`) — R1-G·R2B 트리 모두 `apply --check` OK, 둘 적용 후 최종 트리와 `diff -rq` **0**. 루트/api/admin `tsc --noEmit` **exit 0(0B)** · api/admin 빌드 exit 0(184/104파일) · **F6 회귀 51/51** · admin 단위 **352/353**(기존 1건) · D-03 지정 회귀 **78/78** · 렌더 골든 **14/14 diff 0** |
| **경계·정리** | `/workspace/dart` HEAD·상태 무변경 · 동결 증거 읽기만(쓰기 0) · PG 종료 rc 0·`postmaster.pid` 없음·포트 **55440 FREE** · `/workspace/.tmp/d03_r2b` 삭제 확인 |

---

## 1. 패치·검증 트리

### 1.1 커밋 계보 (격리 트리 `/workspace/.tmp/d03_r2b/dart`, 작업 후 삭제)

| 순서 | 커밋 | 내용 | 파일 |
|---:|---|---|---:|
| 0 | `8536ec3` | 제품 HEAD `2d06f523` `git archive` | 1,440 |
| 1 | `ea92d30` (tag `r1g`) | `d03-p2r1-g-final-integrated-20261228/cumulative-final-from-head.patch` (sha256 `fa68613a…`) | 70 |
| 2 | `0c18cb5` (tag `r2b-main`) | **R2-B 본 패치** — EXT-R1-07·03·08 | 13 |
| 3 | `0806079` (tag `r2b-followup`) | **R2-B 분리 후속 패치** — EXT-R1-06 방어 | 7 |

- 적용: 전 단계 `git apply --check` OK (R1-G 패치 EOF 빈 줄 white-space 경고 1건만, 내용 무관). 텍스트 충돌 0·수동 병합 0.
- 최종 트리 소스 1,477파일 매니페스트 sha256 `42cb94fa5449ef920ee6d64e5dd362b3ecb9d6b5fb6c709fdb56ac600fab308b`.

### 1.2 산출 패치

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---|---:|---:|---|
| `r2b-from-r1g.patch` | `r1g`(R1-G) → `r2b-main` | 13 | 41,960 | `384e61ca43a508d0e17f260d9f17c4ee06d88e08b449e6212cd0a8ea91591d9f` | 깨끗한 R1-G 아카이브 `git apply --check` OK |
| `r2b-followup-ext-r1-06.patch` | R1-G/R2B → `+followup` | 7 | 8,473 | `94fbdf7bcb1cfd240be32f2c9c44847cbe57bde0394a6ca7955228cfd2873d02` | R1-G·R2B+본패치 모두 `apply --check` OK |

- 본 패치 변경 13파일: `routes/admin/shared.ts`, `routes/admin/reports.ts`, `routes/admin/power-map.ts`, `dart-admin/src/lib/inspector-model.ts`, `dart-admin/src/components/disclosure-inspector.tsx`, `dart-admin/src/pages/reports/detail.tsx`, `dart-admin/test/r2b-amount-state-caption.test.ts`(신규), `lib/api-spec/openapi.yaml`, `lib/api-client-react/src/generated/api.schemas.ts`, `lib/api-zod/src/generated/api.ts`, `lib/api-zod/src/generated/types/{index,reportDetail,reportDetailExtractionVersion}.ts`.
- 후속 패치 변경 7파일: `index.ts`, `dart-bot/{disclosure-issues,disclosure-dispatch,raw-documents,recovery-queue,extraction-overrides,correction-chain}.ts`.
- API 타입은 `lib/api-spec`에서 orval 재생성(생성 전 기준선 재생성 diff 0 확인 후 적용) — 변경은 `extractionVersion?: { [key: string]: unknown }` 1필드 추가뿐.
- 적용 검증: 깨끗한 R1-G 추출본에 본 패치 → 후속 패치 순서 적용 후 `diff -rq` 최종 트리와 **차이 0**.

### 1.3 정적·빌드 지문 (최종 트리)

| 대상 | 결과 | 근거 파일 |
|---|---|---|
| 루트 `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-root.log` |
| 루트 `tsc --build` (libs) | exit 0 (0B) | `logs/tsc-root-build.log` |
| api `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-api.log` |
| admin `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-admin.log` |
| api `node ./build.mjs` | exit 0, dist 184파일, 스탬프 `version=20261228-2247 commit=0806079 buildTime=2026-12-28T22:47:16+09:00` | `logs/build-api.log` |
| admin `vite build` | exit 0, dist/public 104파일 | `logs/build-admin.log` |
| manifest 지문 | source 1,477파일 `42cb94fa…` · api dist 184 `6d5e203a…` · admin dist 104 `2b34c597…` | `results/fingerprints.json` |

---

## 2. EXT-R1-07 — 레거시 관리자 정정 409

### 2.1 원인 (기준선 `r1g`에서 재현)

`GET /api/admin/reports/:id` 는 `mapReportDetail` 이 `normalizeExtractedTerms` 로 정규화한 **표시용 객체**를 `extracted` 로 돌려준다(리픽싱 하한 키 보충, 0주 전환가능주식수 보정, 사채 레코드 정규화, 조정 이력 꼬리 중복 제거 + `marketCapRatio`·`useOfFunds` 표시 파생). 관리자 정정 편집기는 이 객체를 그대로 `previousExtracted` 로 되돌려보냈고, 서버 POST는 저장 원본 `row.extracted` 와 정확 일치(`correctionJsonMatches`)를 요구했다. 그래서 키가 누락된 레거시 행은 **GET→비금액 필드 수정만으로 409**가 났다.

- 기준선 재현 증거: `results/r2b-api-baseline/r2b-api.json` — `R2B-07-01b` `POST(previous=GET.extracted)` → **409**, `R2B-07-07 S1` reports·pm-disclosure 모두 **409**. 기준선 26케이스 중 6 PASS·20 FAIL(체크 34/111).
- 원리 위반: `표시용 정규화 객체 = 동시 수정 판정 원본 버전`으로 쓰인 것.

### 2.2 설계 — 원본 버전 분리 + 허용된 정규화 동등성 계약

1. **저장 원본 버전 분리**: `mapReportDetail` 응답에 `extractionVersion: row.extracted` 를 추가(표시용 `extracted` 와 별도). `shared.ts` 에 `buildDisplayExtracted({extracted, title, marketCap})` 를 추출해 GET 표시 객체와 동시성 판정용 표시 투영이 **같은 함수**를 쓰게 했다.
2. **판정 단일 함수** `correctionPreviousVersionMatches({storedExtracted, previousExtracted, displayExtracted})` (reports·power-map 공통):
   - ① `correctionJsonMatches(stored, previous)` — 저장 원본 정확 일치(기존 의미 그대로)
   - ② 허용된 정규화 동등성 — 양쪽에 `normalizeExtractedTerms` 를 적용한 결과 일치. **이 함수가 손대는 필드에 한정**하며 그 밖의 필드에서 키 누락과 null을 동일시하지 않는다.
   - ③ 표시 투영 동등성 — 해당 GET 경로가 돌려준 `displayExtracted` 와 일치(화면이 받은 `extracted`를 그대로 `previousExtracted`로 보내는 호환 경로).
   - 어느 것도 아니면 409(실제 동시 수정·타 경로 변경·재시도).
3. **관리자 편집기 분리**(`detail.tsx`): 초안 편집·`변경 항목` 비교는 종전대로 **표시 정규화 기준선**(`baseExtracted`)을 쓰고, POST의 `previousExtracted` 는 **저장 원본 버전**(`extractionVersion`)을 보낸다(복구 경로도 동일). 편집기 초안 JSON은 종전처럼 표시 정규화 객체로 시작한다(사용자 화면 동작 불변).

### 2.3 필수 반례 7건 — 실행 결과 (`results/r2b-api/r2b-api.json`, 실 PG18.7·실 HTTP)

전체: **26케이스 · 111단언 PASS** (HTTP 40콜, egress 차단 0). 아래는 7건 대응표.

| # | 반례 | 케이스 ID | 실행 관측 (실 HTTP·실 DB) | 판정 |
|---:|---|---|---|---|
| ① | 키 누락 레거시 행의 비금액 수정 | `R2B-07-01a` / `01b` | 시드 `{fundingAmount, legacyNote, recipientDetails}`(lowestAdjustmentPrice 키 없음). GET `extracted`엔 `lowestAdjustmentPrice: null` 추가, `extractionVersion`엔 키 없음(원본 그대로). ①-a `previousExtracted=extractionVersion` → **200**, DB 정본·사본 `legacyNote` 갱신·`siblingOnlyField` 보존·이력 previous가 키 누락 원본. ①-b 호환 경로 `previousExtracted=GET.extracted`(표시 정규화) → **200** | PASS |
| ② | 명시적 null 상태 정상 수정 | `R2B-07-02` | 저장본에 `lowestAdjustmentPrice: null` 명시 → GET `extractionVersion`에도 null 명시 → 비금액 수정 POST **200**, DB 명시 null 유지 | PASS |
| ③ | 실제 숫자 정상 수정 | `R2B-07-03` | 저장본 `lowestAdjustmentPrice: 3000, conversionPrice: 5000` → GET 버전·표시 모두 3000 → `fundingAmount` 정정 **200**, DB 숫자 보존 | PASS |
| ④ | GET 이후 타 사용자 수정 | `R2B-07-04` | GET 뒤 타 사용자 정정 **200** → 내 정정(원본 버전 previous) **409**, 옛 클라이언트 표시 객체 previous도 **409**, DB 타 사용자 값 유지·이력 1건 | PASS |
| ⑤ | GET 이후 다른 경로 금액 상태 변경 | `R2B-07-05` | GET 뒤 power-map(disclosure) 정정으로 HELD 상태 변경 **200** → stale reports 정정 **409**, DB HELD 유지 | PASS |
| ⑥ | 동일 요청 재시도 | `R2B-07-06` | 첫 요청 **200** → 동일 본문 재전송 **409**, 이력 1건·값 1회 반영 유지 | PASS |
| ⑦ | reports ↔ power-map 동등 판정 | `R2B-07-07` | 3상황 × 2경로: S1 레거시+표시 정규화 previous → 둘 다 **200**, S2 명시 null+원본 previous → 둘 다 **200**, S3 stale previous → 둘 다 **409** | PASS |

브라우저 실사용 경로(`results/r2b-admin-browser/r2b-admin-browser.json`, Chromium): 레거시 행 `/reports/:id` 편집기 초안에 `lowestAdjustmentPrice: null` 표시, 브라우저가 보낸 POST `previousExtracted` 에는 키 없음(`postedPreviousKeys: [legacyNote, fundingAmount, recipientDetails]`) → **HTTP 200**(기존 409 해소), 성공 토스트·편집기 닫힘, 새 DB 연결 재조회 정본·사본 갱신·이력 1.

> **관찰(범위 밖·기존 동작)**: 편집기 초안이 표시 정규화 객체에서 시작하므로 첫 저장 시 `lowestAdjustmentPrice: null` 등 정규화 필드가 저장본에 함께 기록된다(기존부터 성공 정정에서와 동일한 동작; R1-G `admin-reports-api` 시험의 `deepEqual` 1필드 기대 불일치와 같은 성격). 이번 범위는 "판정 버전 분리"이며 저장 형태 정규화 여부는 변경하지 않았다.

---

## 3. EXT-R1-03 — 비객체 동반 사본 `F6-L01~05`

### 3.1 실 도달 가능성 조사 (결론 먼저)

| 상태 | 스키마·코드 조사 | 도달 가능성 | 실행 확인 |
|---|---|---|---|
| F6-L01 SQL NULL | `dart_disclosures.extracted`·`dart_power_map_disclosures.extracted` 모두 `jsonb DEFAULT '{}'::jsonb NOT NULL`(fixture 스키마 L459·L630, Drizzle `notNull().default({})`) | **도달 불가** — INSERT/UPDATE가 23502로 거부 | 3경로 모두 `NULL` INSERT → `23502 not-null violation`, `information_schema.is_nullable='NO'` (`F6-L01:*` PASS) |
| 미추출 빈 객체 `{}` | 컬럼 기본값. 정상 코드의 미추출 표현 | 도달 가능(정상) | `F6-L01b:*` — 교정 전: 델타만 남아 **부분 객체**(fundingAmount·investmentAmount 소실). 교정 후: **정정본 전체 사본** |
| F6-L02 JSON null | jsonb `'null'::jsonb`는 NOT NULL 허용. 코드의 모든 insert(`service.ts` 6715·6902, `power-map-backfill.ts` 1013, `power-map.ts` 2150)는 파서 산출 객체를 넘기지만 레거시/수동 복구/장애 잔재로 가능 | 도달 가능(손상) | `F6-L02:*` PASS |
| F6-L03 배열 / F6-L04 문자열 | jsonb가 임의 JSON 값 허용 | 도달 가능(손상) | `F6-L03:*`·`F6-L04:*` PASS |
| F6-L05 정상 객체 | 정상 | 도달 가능 | `F6-L05:*` PASS |

- **교정 전 실손실 재현**(`results/r2b-api-baseline/r2b-api.json`, 기준선 `r1g`): 사본이 `null`/`[1,2,3]`/`"손상증거-레거시-문자열"`일 때 reports·pm-disclosure·pm-backfill 모두 **200을 반환하며 손상 값을 부분 객체로 덮어씀** (예: L04 before `"손상증거-레거시-문자열"` → after `{"legacyNote":"정정 노트","recipientDetails":[…relationship:"특수관계인"…]}` , 정본 변경·이력 1). 근본 원인은 `prepareCorrection` 의 `isPlainJsonObject(sibling.stored) ? sibling.stored : {}` — 비객체를 `{}`로 치환해 델타 병합 결과(변경 키만)를 저장.

### 3.2 최소 교정 (`shared.ts: prepareCorrection`)

- **비객체 사본(JSON null·배열·문자열·숫자·불리언)** → 덮어쓰지 않고 `phase: "final"` 400: `동반 저장 사본 형식 오류: {label}: 저장된 추출값이 JSON 객체가 아니라서 덮어쓰지 않습니다({형상})`. 정본·사본·이력 아무것도 쓰지 않음(트랜잭션 내 400 반환).
- **빈 객체 `{}`(도달 가능한 미추출 표현)** → 정정본 전체를 사본으로 삼는다(델타만 남기는 부분 객체 방지).
- **정상 객체** → 기존 `updatePowerMapExtraction` 델타 병합(사본 전용 필드 `siblingOnlyField`·미변경 필드 보존) 그대로.
- 입력·최종 금액 상태 재검증 경로(①②④)는 변경 없음.

### 3.3 반례 실행 결과 — 3경로 × 6케이스 = 18케이스 PASS (`results/r2b-api/r2b-api.json`)

| 케이스 | reports | pm-disclosure | pm-backfill | 관측 |
|---|---:|---:|---:|---|
| `F6-L01` SQL NULL | PASS | PASS | PASS | NULL INSERT 23502·스키마 NOT NULL (도달 불가 확인) |
| `F6-L01b` `{}` 미추출 | PASS | PASS | PASS | 200, 사본 == 정정본 전체(`fundingAmount`·`investmentAmount` 포함) |
| `F6-L02` JSON null | PASS | PASS | PASS | 400 `…(JSON null)`, 사본 text `null` 그대로, 정본 무변경, 이력 0 |
| `F6-L03` 배열 | PASS | PASS | PASS | 400 `…(배열)`, 사본 `[1, 2, 3]` 그대로, 이력 0 |
| `F6-L04` 문자열 | PASS | PASS | PASS | 400 `…(string)`, 사본 `"손상증거-레거시-문자열"` 그대로(증거 보존), 이력 0 |
| `F6-L05` 정상 객체 | PASS | PASS | PASS | 200, 델타 반영 + `siblingOnlyField`·미변경 필드 보존, 이력 1 |

- R1-A F6 회귀 51/51도 유지(§6).

---

## 4. EXT-R1-08 — FIND-07 하단 보조 캡션·상태 분류 통합

### 4.1 단일 상태 분류 (`dart-admin/src/lib/inspector-model.ts`)

```
type RecipientAmountState = "CONFIRMED" | "ZERO" | "HELD" | "CONFLICT" | "ABSENT"
classifyRecipientAmount(row)   // 유일한 분류 조건문
  CONFLICT(amountStatus) → "CONFLICT" / HELD → "HELD" / amountZero → "ZERO"
  / typeof amount === number → amount===0 ? "ZERO" : "CONFIRMED" / 그 외 → "ABSENT"
summarizeRecipientAmounts(rows) // confirmedTotal(CONFIRMED·ZERO만 합산), counts, breakdown
```

이 분류 하나에서 파생:
- **행 라벨**: `recipientAmountLabel` — 확인 금액(금액 텍스트) / `0원 (명시)` / `금액 보류` / `근거 충돌` / `미기재`(비율만 있으면 `지분율 n%` 유지). `CONFLICT` 라벨은 감사 권고 표시(`근거 충돌`)에 맞춰 기존 `금액 충돌`에서 변경.
- **목록 하단 요약**: `확인 금액 100억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳`
- **하단 보조 캡션(`amountNote`)**: `확인 금액 100억 / 총 120억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳` (기존 `확인 합계 100억 / 총 120억, 3곳 금액 미기재` 제거)
- **확인 금액 합계 포함 대상**: CONFIRMED·ZERO만(`summarizeRecipientAmounts.confirmedTotal`). HELD·CONFLICT·ABSENT 제외. 0원 명시는 0으로 포함되며 `미기재`로 세지 않음. 부분합은 종전의 금액 소유권·중복 배제 계약(이름/운용사 묶음·비정상 표 배제·금액 불일치 2% 초과 시에만 캡션)을 그대로 통과한 결과에만 적용.
- **확인 금액이 없고 HELD/CONFLICT만 있는 경우**: 기존 `대상자 N곳의 개별 금액이 원문 표에 없습니다` 대신 `확인 금액 — · 금액 보류 n곳 · 근거 충돌 n곳 · 총 X 기준`으로 상태를 정확히 적는다.
- `recipientMissing` = ABSENT 개수(0원 미포함). `recipientTotal` = 분류 기반 확인 금액 합계.
- 색조: HELD amber · CONFLICT red · 미기재 muted · 0원 text-2 (분류에서 파생).

### 4.2 Playwright Chromium 실 렌더 실측 (`results/r2b-admin-browser/r2b-admin-browser.json`, 18/18 PASS)

시드: 총 120억, 대상 5곳 = 정상A 100억 / 명시영 0원 / 미기재 / HELD / CONFLICT. `/reports` 즉시 인스펙터 실측:

| 확인 | 실측 |
|---|---|
| 5상태 행 라벨 | `정상투자조합A 100억` · `명시영투자조합 0원 (명시)` · `미기재투자조합 미기재` · `보류투자조합 금액 보류` · `충돌투자조합 근거 충돌` (HELD·CONFLICT 숫자 없음) |
| 목록 하단 요약 | `확인 금액 100억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳` |
| 하단 보조 캡션 | `확인 금액 100억 / 총 120억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳` |
| 금지 문구 | `3곳 금액 미기재`·`확인 합계`·`미기재 2곳` 화면에 없음 |
| 0원 처리 | 0원 행 라벨 `0원 (명시)`, 미기재 1곳에 미포함 |
| 색조 클래스 | HELD `amber-800` · CONFLICT `red-700` · ABSENT `text-text-3` |
| 레거시 행 편집 저장 | 200·토스트·편집기 닫힘·DB 정본/사본 갱신·이력 1 (C1~C8 PASS) |
| 외부 차단 | 비루프백 요청 8건 abort(폰트 CDN), console error 0 |

스크린샷(실제 Chromium 렌더, 1440px 뷰포트):
- `d03-r2b-admin-caption-01-reports-five-states.png` (1440×1000) — `/reports` 목록 + 즉시 인스펙터
- `d03-r2b-admin-caption-01b-inspector-caption.png` (360×905) — 인스펙터 패널 크롭
- `d03-r2b-admin-caption-01c-inspector-caption-visible.png` (1440×1320) — 5상태 행 + 두 캡션 문구 전체 노출
- `d03-r2b-admin-legacy-edit-02-save-200.png` (1440×1000) — 레거시 행 편집 저장 후 이력 카드

### 4.3 회귀 단위 시험 (`dart-admin/test/r2b-amount-state-caption.test.ts`, 5/5 PASS)

① 5상태 분류·0원 ZERO ② 합계 포함 대상·개수·캡션 파생 ③ 5상태 모델 `amountNote` 정확 문자열·`recipientMissing=1` ④ 확인 금액 없음(HELD/CONFLICT만) 문구 ⑤ 0원만 있는 경우 `recipientTotal=0`·`미기재 0`·캡션 없음.

> 감사 목록의 "관리자 오류 안내"는 이번 범위에서 문구를 바꾸지 않았다 — 서버 `validateAmountStatusConsistency` 400 안내는 R1-A 경계(HELD/CONFLICT+금액 금지·후보 근거)로 이미 상태 분류와 정합하며, 화면 편집기 안내 문구도 동일 규칙을 서술한다.

---

## 5. EXT-R1-06 — 동시 DDL `23505` · 기동 history `NOT NULL` 진단·방어

### 5.1 재현 결과 (수정 전 트리 `r2b-main` 기준, `results/r2b-ext106/r2b-ext106.json`, 7/7 PASS)

| # | 관찰 | 재현 방법(실 PG18.7) | 결과 |
|---:|---|---|---|
| S1 | 최초 기동 history 동기화 `summary NOT NULL` | 45테이블 리셋(0행) + `dart_power_map_disclosures` 1행 → 실 `dist/index.mjs` 기동 | `🔄 [DB Init] Syncing 5-year power map disclosures…` → PG `ERROR 23502: null value in column "summary" of relation "dart_disclosures" violates not-null constraint` → 앱은 catch로 경고만 남김 → `dart_disclosures` **0행**(문장 전체 실패·동기화 소실) |
| S2 | 1000행 이상 분기 | `dart_disclosures` 1,000행 + 백필 1행 → 재기동 | `Syncing` 분기 미진입·23502 0 |
| S3b | 동시 최초 schema ensure | `dart_disclosure_issues` 삭제 후 별도 모듈 인스턴스 4개 동시 `ensureDisclosureIssuesSchema()` | fulfilled 1, **rejected 3** (`23505 pg_class_relname_nsp_index` 2, `23505 pg_type_typname_nsp_index` 1) |
| S3a | 콜드 스타트 실요청 경쟁 | 새 앱 프로세스에서 서로 다른 공시 정정 4건 동시 POST(이슈 표 사전 삭제) | 4건 모두 HTTP 200, 그러나 PG `ERROR 23505: duplicate key value violates unique constraint "pg_type_typname_nsp_index"` / `DETAIL: Key (typname, typnamespace)=(dart_disclosure_issues, 25900) already exists.` + `disclosure issues projection failed` 경고 2건 — **R1-D L72~75 관찰과 동일 오류·동일 표** |

### 5.2 원인 확정

1. **동시 DDL 경쟁(23505/42P07)** — `ensureDisclosureIssuesSchema`(및 `ensureDisclosureDispatchSchema`·`ensureRawDocumentsSchema`·`ensureRecoverySchema`·`ensureExtractionOverridesSchema`·`ensureDisclosureChainsSchema`)가 `let schemaReady = false` 불리언 캐시만 두고 `if (schemaReady) return; await pool.query(DDL); schemaReady = true;`. 동시 최초 호출이 모두 `false`를 보고 각자 `CREATE TABLE IF NOT EXISTS`·`CREATE INDEX IF NOT EXISTS`를 실행 → PostgreSQL 카탈로그 유니크 인덱스(`pg_type_typname_nsp_index`/`pg_class_relname_nsp_index`) 23505 또는 이미 존재 42P07. `dart_disclosure_issues` 투영은 거래 커밋 뒤 비동기(`void projectStoredDisclosureIssues`)라 실패가 `disclosure issues projection failed` 경고로 삼켜져 **정정 자체는 200이지만 해당 접수번호의 검증 이슈 투영이 누락**된다(관찰한 S3a: 4건 중 2건 투영 실패, R1-D도 동일).
2. **기동 history 동기화 23502** — `artifacts/api-server/src/index.ts` ensureDatabaseSchema 의 `dart_disclosures` 행 수 `< 1000` 분기에서 `dart_power_map_disclosures → dart_disclosures` 복사 CTE가 `summary` 에 `NULL` 을 넣는데 `dart_disclosures.summary` 는 `text NOT NULL`. INSERT…SELECT 문 전체가 23502로 롤백돼 요약 채우기 루프까지 이르지 못하고, `catch`가 경고만 남긴다. 운영 DB처럼 1000행 이상이면 분기 자체를 타지 않지만, **신규·복원·축소 환경의 최초 기동에서 과거 공시 동기화가 통째로 사라진다**(S1에서 0행 실증).

### 5.3 최소 선행 조건·방어안 (분리 패치 `r2b-followup-ext-r1-06.patch`)

- **단일 비행(single-flight) schema ensure 6개 모듈**: `schemaReadyInFlight: Promise<void> | null` 로 진행 중 약속을 공유(기존 `capital-ledger-realtime.ts ensureLedgerSchema` 선례와 같은 패턴). 성공 시 `schemaReady=true`, `finally`로 in-flight 해제(실패 시 다음 호출 재시도). 대상: `disclosure-issues.ts`, `disclosure-dispatch.ts`, `raw-documents.ts`, `recovery-queue.ts`, `extraction-overrides.ts`, `correction-chain.ts`.
- **기동 동기화 summary 플레이스홀더**: CTE의 `NULL` → `''`. `summary` NOT NULL 계약을 지키고, 이어지는 루프가 `buildSummaryForDisclosure` 로 실제 요약을 UPDATE하며, 남은 빈 요약은 기존 `backfillPlaceholderSummaries`(`btrim(summary)=''` 가 플레이스홀더 술어)가 채운다.
- **선행 조건(문서화 권고)**: ① 프로세스 내 동시 요청 경쟁은 위 패치로 해소. **서로 다른 프로세스가 같은 순간 처음 기동**하는 다중 인스턴스 동시 DDL은 in-process single-flight로 덮이지 않으므로, 운영은 이미 표가 존재하거나 기동 `ensureDatabaseSchema`가 요청 수용 전에 스키마를 보장하는 전제를 문서화할 것. ② 신규/복원 환경은 `dart_disclosures`·`dart_power_map_disclosures` 스키마와 `summary NOT NULL` 계약을 배포 문서 선행 조건으로 명시.

### 5.4 방어 후 검증 (`results/r2b-ext106-after/r2b-ext106-after.json`, 5/5 PASS)

| 확인 | 결과 |
|---|---|
| S1 최초 기동 동기화 | 백필 1행 → `dart_disclosures` **1행 복사**, `Merged 1 5-year historical disclosures…`, 요약 3줄 생성(`1. … 10.0억 원 규모의 자금을 조달합니다. …`), PG **23502 0** |
| S3b 단일 인스턴스 동시 최초 ensure 4회 | fulfilled **4/4**, rejected 0, PG **23505 0** |
| S3a 콜드 스타트 4건 동시 정정 × 3회 반복 | 3/3 회차 DDL 오류 0·`disclosure issues projection failed` 0·`dart_disclosure_issues` 투영 **4/4 영속** |

---

## 6. 회귀·검증 결과

| 시험 | 결과 | 근거 |
|---|---:|---|
| `r2b-api` (EXT-R1-07 8케이스 + EXT-R1-03 18케이스) | **26/26 케이스 · 111/111 단언 PASS** | `results/r2b-api/r2b-api.json` (HTTP 40콜·egress 0) |
| `r2b-api-baseline` (기준선 `r1g` 대조) | 6/26 케이스 · 34/111 단언 (결함 재현) | `results/r2b-api-baseline/r2b-api.json` |
| `r2b-admin-browser` (Chromium 실 렌더) | **18/18 PASS** | `results/r2b-admin-browser/r2b-admin-browser.json` |
| `r2b-ext106` (수정 전 진단) | **7/7 PASS** (재현) | `results/r2b-ext106/r2b-ext106.json` |
| `r2b-ext106-after` (방어 후) | **5/5 PASS** (해소) | `results/r2b-ext106-after/r2b-ext106-after.json` |
| R1-A F6 회귀 (`f6_verify.mjs`, 3경로) | **51/51 PASS** (17·17·17, HTTP 61콜·egress 0) | `results/r2b-f6/f6.json` |
| D-03 지정 단위 회귀 | P2-A **18/18** · P2-C **36/36** · P1-D **14/14** · R1-B semantic **6/6** · PX **4/4** (합 78/78) | `logs/unit-d03-*.log` |
| 렌더 골든 `dart-golden.test.mjs` | **14/14 diff 0** | `logs/unit-dart-golden.log` |
| dart-admin 단위 `tsx --test test/*.test.ts` | **352/353 PASS** — 실패 1건 `power-map-person-context-key.test.ts`(`DATABASE_URL must be set`, 기준선과 동일한 기존 실패·신규 실패 0) | `logs/unit-admin.log` |
| 정적·빌드 | §1.3 표 (전부 exit 0) | `logs/*` |

---

## 7. 경계·정리

- `/workspace/dart`: HEAD `2d06f5234018261301610ca72474a69fda299223`·status(기존 untracked `BLOCKED.md`, `reports/`만) 작업 전후 동일 — **무변경**.
- 동결 증거(`d03-p2r1-*` 등): **읽기만**(쓰기 0바이트). 기존 산출물 해시 대조 외 수정 없음.
- PG18.7: 모든 실행 `pg_ctl -m fast stop` rc 0, `postmaster.pid` 없음, 최종 포트 **55440 FREE**. `.deb` 6개 공식 인덱스 SHA256 대조 OK.
- 임시공간 `/workspace/.tmp/d03_r2b`: 보고서·산출물 복사 후 **삭제 완료**(디스크 사용 0). 산출물 폴더 크기 약 1.9MB.
- 운영 DB·외부 수집·실발송·GitHub 업로드 **0건**(비루프백 egress 차단 로그 확인, Chromium 비루프백 8건 abort).

---

## 8. 잔여·미통합·후속

1. **다중 프로세스 동시 최초 기동 DDL**: 후속 패치는 프로세스 내 single-flight만 보장. 서로 다른 프로세스가 동시에 처음 만드는 경쟁은 스키마 선행 조건/기동 워밍업 순서로 다뤄야 한다(§5.3).
2. **표시 파생 필드의 저장**: 관리자 정정 저장 시 편집기 초안(표시 정규화+파생 `marketCapRatio`/`useOfFunds`)이 그대로 저장될 수 있음(기존 P-1·정정 동작). 이번 항목은 버전 판정 분리만 수행.
3. **`CONFLICT` 라벨 문구 변경**: `금액 충돌` → `근거 충돌`(감사 권고 표시·브리프 표기 정합). 기존 R1-D 스크린샷/보고서의 `금액 충돌` 표기와는 다르므로, 제품 채택 시 이전 증거와의 문구 차이를 함께 기록한다.
4. **R1-C·텔레그램 B안·공개 API 제안·F2~F8**: R1-G 미통합 상태 그대로 유지.

---

## 9. 산출물 목록

```
/workspace/downloads/d03-p2r2-b-admin-legacy-caption-20261228/
├── 00-R2B-ADMIN-LEGACY-CAPTION-REPORT.md          ← 이 보고서
├── r2b-from-r1g.patch                              (13파일, 41,960 B, sha256 384e61ca…)
├── r2b-followup-ext-r1-06.patch                    (7파일, 8,473 B, sha256 94fbdf7b…)
├── d03-r2b-admin-caption-01-reports-five-states.png        (1440×1000)
├── d03-r2b-admin-caption-01b-inspector-caption.png          (360×905)
├── d03-r2b-admin-caption-01c-inspector-caption-visible.png  (1440×1320)
├── d03-r2b-admin-legacy-edit-02-save-200.png                (1440×1000)
├── results/
│   ├── r2b-api/          (r2b-api.json · http.jsonl · node.log · postgres-server.log · summary.json · egress.jsonl)
│   ├── r2b-api-baseline/ (기준선 대조 동일 구성)
│   ├── r2b-admin-browser/(r2b-admin-browser.json · node.log · postgres-server.log · 스크린샷 원본)
│   ├── r2b-ext106/       (수정 전 진단 json · node.log · postgres-server.log · summary.json)
│   ├── r2b-ext106-after/ (방어 후 검증 json · node.log · postgres-server.log · summary.json)
│   ├── r2b-f6/           (f6.json · f6.http.jsonl · f6-node.log · summary.json · postgres-server.log)
│   └── fingerprints.json (패치·소스·dist 지문·커밋)
├── scripts/   (r2b_run.py · pg_r2b.py · setup_pg.py · r2b_verify.mjs · r2b_admin_browser.mjs · r2b_ext106.mjs · r2b_ext106_after.mjs · r2b_race_worker.mjs · f6_*.mjs · r1g_egress_guard.mjs)
├── logs/      (tsc-root/tsc-api/tsc-admin · build-api/build-admin · orval · unit-admin · unit-d03-* · unit-dart-golden)
└── SHA256SUMS.txt (자기 제외 비순환)
```
