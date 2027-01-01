# 🔧 D-03 P2-R5 트랙 B — 관리자 배열 신원 1:1 대응표·혼합 배열 계약·legacy 400 계약 (`EXT-R4-07~09`, `W2-01~12`)

- 작성: 2026-12-29 (Asia/Seoul)
- 승인 근거: 외부 독립 기술감사 **v8.35** `d03-v835-audit-reply-20261229.txt` — **`EXT-R4-07` (BLOCKER)**, **`EXT-R4-08` (MAJOR)**, **`EXT-R4-09` (MAJOR)** · §12~§15, §28~§30
- 기준선: `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** (tree `95eee996c889d0c798efe51148efaf2d13bf49b8`) 깨끗한 `git archive` + `downloads/d03-p2r4-g-final-integrated-20261229/cumulative-r4-from-head.patch` (`91e1613e…`, 88파일) — **격리 워크트리 `/workspace/.tmp/d03_r5b/dart`** (`r4g` 태그 `a8c50ab2…`)
- 샌드박스: 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55447`**, role/db `r5b_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell 1148)
- 산출물: `/workspace/downloads/d03-p2r5-b-admin-array-w2-20261229/` (자기 제외 비순환 `SHA256SUMS.txt`)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 교정 패치 | **`r5b-from-r4g.patch`** — **1파일** `artifacts/api-server/src/routes/admin/shared.ts` (+175/−33행), **20,257 B**, sha256 **`2e17df1d9361e050f8a5559f7b512c4dc3a2011ac92b491b38bebf2f06b45686`**. 깨끗한 `r4g` archive에 `git apply --check` rc 0 → 적용 후 `r5b` archive와 `diff -rq` **0줄** |
| 수정 범위 | `routes/admin/shared.ts` **1파일만**. `parse/*`(트랙 A) 0건, 이력 복원 전용 함수 `EXT-R4-10~12`(트랙 C) 0건, 다른 트랙 0건 |
| 교정 전 재현 | r4g 기준선 빌드에서 동일 스크립트: **32케이스 17 PASS · 15 FAIL**(157단언 123 PASS). `W-01~16` 16/16 유지, **W2-01~12 중 11건 FAIL**(W2-08만 계약 유지 PASS), 추가 W2-13~16 0/4 FAIL → `results/pre-fix-repro.json` |
| 사후 검증 | **32/32 케이스 · 157/157 단언 PASS** — `W-01~16` **16/16 (81/81)** + **`W2-01~12` 12/12 (58/58)** + 추가 `W2-13~16` 4/4 (18/18) → `results/post-fix-w.json` |
| `EXT-R4-07` (BLOCKER) | 초안 처리 전 **기준선↔저장 원본 1:1 신원 대응표(`ResolvedIdentityBinding`, `EXACT`/`LEGACY_UNIQUE_NAME`)** 선확정. 이름 fallback으로 소비한 사본 행도 대응표에 기록돼 잔여 처리에서 **재추가 0 · 삭제 미반영 0**. 다의 참조는 `AMBIGUOUS_LEGACY_NAME`(동명 키 사본 2개+), `MULTIPLE_BASELINES_FOR_STORED_ITEM`(두 기준선→한 사본), 키 채택, 동명 키 사본 신규 행 `AMBIGUOUS_EXISTING_ITEM`으로 명시적 400 |
| `EXT-R4-08` (MAJOR) | 배열 종류를 **값 형상이 아니라 업무 경로 계약(`identityResolverFor`)** 으로 먼저 결정. 비객체 원소 혼합 시 초안 통째 대체 우회 없이 **`MIXED_ARRAY_ELEMENT` 400**. 저장본에 배열이 없거나 신규 키여도 동일 신원 검사(`DUPLICATE_ARRAY_IDENTITY`·`UNRESOLVED_ARRAY_IDENTITY`)·통째 초안 경로 하위 트리 계약 검사(`ARRAY_CONTRACT_VIOLATION`) |
| `EXT-R4-09` (MAJOR) | legacy `400 AMBIGUOUS_EXISTING_ITEM` 업무 호환성 계약을 코드 주석·본 보고서 §2.3에 명시하고, 400 안내문에 **해결 경로**(원천에서 기존 행 편집 / 별도 신규는 기존과 다른 `allocationRowKey`) 추가. **3개 HTTP 진입점(reports·power-map disclosure·backfill) 동등 검증**(W2-12: 400 코드·안내·무변경, 명시적 물리 키 복구 200·상태 동일) |
| 회귀 | `r3b_verify` **22/22 (104/104)** · `r2b_verify` **26/26 (111/111)** · `F6` **51/51** (reports 17·disclosure 17·backfill 17) · `F1` **76/76** (S1 9·S2 11·S3 14·S4 15·S5 9·S5b 6·S6 12) · `unit-admin` **358/358** |
| Chromium | 신규 `r5b-admin-identity-browser` **20/20** (신원 병합·중복·삭제·400 거부+복구, 비루프백 차단 12, console error 0) · 회귀 r4b 관리자 **20/20** · r3b 관리자 **15/15** |
| 정적·빌드 | 루트 `tsc --build` exit 0 (0B) · 루트/api `tsc --noEmit` exit 0 (0B) · api `node ./build.mjs` 192파일 · admin `vite build` 104파일 |
| 변이 | 신규 **8건 전부 KILLED**(R5B-MUT-01~08), 전건 원복(소스 sha 일치·재빌드 exit 0), 최종 원복 후 W+W2 32/32 → `results/mutations-r5b.json` |
| 지문 | 소스 1,483파일 `98a7b5ae…` · api dist 192파일 `57f14344…` · admin dist 104파일 `14111d37…` · `shared.ts` `f6afb163…` |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 입력 패치 sha 무변경 · PG 종료·`postmaster.pid` 없음·포트 **55447 FREE** · `/workspace/.tmp/d03_r5b` 삭제 완료 · GitHub/CI/배포/운영 DB/IAAS 0 |

---

## 1. 교정 내용 — `artifacts/api-server/src/routes/admin/shared.ts` (1파일)

### 1.1 `EXT-R4-07` — 기준선↔저장 원본 1:1 신원 대응표 (`mergeIdentifiedArray`)

R4-G의 실패 구조: 이름 fallback(키 없는 기준선 행 → 이름이 유일한 키 있는 저장 행)은 **초안 처리 때만** 소비되고, 마지막 잔여 처리(`baselineIndex.byId.has(id)||draftIndex.byId.has(id)`)에는 기록되지 않아 **소비한 사본 행이 숨김 행으로 다시 추가**(중복)되거나 **삭제가 미반영**됐다. 또 두 기준선 행이 같은 사본을 참조하면 임의로 두 번 병합돼 같은 물리 키 행이 2개 생성됐다.

교정(감사 §13.5 권고 구조):

```ts
type ResolvedIdentityBinding = { baselineId: string; storedId: string; basis: "EXACT" | "LEGACY_UNIQUE_NAME" };
```

1. **대응표 선확정(초안 처리 전)** — 기준선의 모든 항목(삭제 항목 포함)을 저장 원본에 1:1로 연결한다.
   - `EXACT`: 기준선 신원 == 저장 원본 신원.
   - `LEGACY_UNIQUE_NAME`: `recipientDetails`의 키 없는 기준선 행(`name:…`)이 이름이 **유일하게** 일치하는 키 있는 저장 행(`key:…`)과 연결.
   - 이름이 같은 키 있는 저장 행이 **2개 이상**이면 → `AMBIGUOUS_LEGACY_NAME` 400(임의 선택 금지, 후보 키 열거).
   - 대응 저장 원본이 없으면 → `MISSING_STORED_ITEM` 400.
   - **둘 이상의 기준선 행이 같은 저장 원본을 참조**하면 → `MULTIPLE_BASELINES_FOR_STORED_ITEM` 400(어느 항목의 변경인지 확정 불가).
2. **초안 처리** — 저장 원본은 대응표를 통해서만 소비한다.
   - 초안 신원이 기준선 대응표에 있으면 `storedRow ← (baselineRow, draftRow)` 변경분 병합.
   - `LEGACY_UNIQUE_NAME` 기준선 행이 초안에서 사라지고 그 저장 원본의 **물리 키(`key:…`)가 초안에 나타나면 키 채택**으로 같은 항목 병합(같은 사본 1회). 같은 사본을 다른 초안 항목이 함께 참조하면 `AMBIGUOUS_EXISTING_ITEM` 400.
   - 기준선에 없는 신원은 신규 항목 — 다만 저장 원본에 같은 신원이 이미 있거나(`storedIndex`), 이름만 같은 키 있는 저장 행이 이미 있으면(`storedKeyIdsByName`) `AMBIGUOUS_EXISTING_ITEM` 400(자동 병합·이름 사전 병합 0).
   - 명시적 신규 물리 키(`allocationRowKey`, 기존 저장 행과 다른 값)는 신규 항목으로 추가(기존 행은 숨김 원본으로 1회 보존, 근거 상속 0).
3. **잔여 처리** — 대응표에 있는 저장 행은 수정·삭제 여부와 무관하게 **다시 추가하지 않고**, 기준선·초안 어디에도 대응이 없는 진짜 숨김 원본만 원래 순서로 정확히 1회 보존한다.

### 1.2 `EXT-R4-08` — 업무 경로 계약 우선(혼합형 객체 배열 우회 차단)

- `applyIntentionalExtractionChanges()` 배열 분기: `baselineObjects && draftObjects && storedObjects`(형상 기반)로 신원 병합 여부를 정하지 않는다. **`identityResolverFor(path)`(업무 경로 계약)** 가 있으면 형상과 무관하게 `mergeIdentifiedArray`로 보내고, `buildIdentityIndex`가 비객체 원소를 **`MIXED_ARRAY_ELEMENT`** 400으로 거절한다(기존엔 혼합 배열이면 `return displayDraft`로 초안을 통째 대체 → 숨김 필드·신원·원본 전용 행 보호가 전부 우회됨).
- **저장본에 배열이 없거나 객체 키가 신규 추가**되는 경로: 키 루프에 `childResolver` 분기를 추가해 `inBaseline=false`(신규 키)여도 `applyIntentionalExtractionChanges([], baseArray, draftArray, childPath)`로 동일 신원 계약을 검사한다(중복 `DUPLICATE_ARRAY_IDENTITY`·미해결 `UNRESOLVED_ARRAY_IDENTITY` 400, 정상 신규 대상자는 200). 초안 값이 배열이 아니거나 기준선 값이 배열이 아니면 `ARRAY_CONTRACT_VIOLATION` 400.
- **통째 초안 저장 경로**(신규 객체 키·저장 원본 부재)도 `validateWholesaleDraftContracts()`로 하위 트리의 업무 객체 배열 키를 같은 계약으로 검사한다.
- 값 배열(`conversionPriceHistory` 숨김 꼬리 포함)과 업무 신원 규칙이 없는 객체 배열(`UNRESOLVED_ARRAY_IDENTITY`)의 기존 계약은 유지한다.

### 1.3 `EXT-R4-09` — 관리자 legacy `400` 업무 호환성 계약 (명시)

**계약(코드 주석 `EXT-R4-09` + 본 절):**

| 상황 | 동작 |
|---|---|
| 편집 기준선에 없던 대상자가 저장 원본(정본·세력지도 사본)에 **같은 이름(물리 키 없음)** 으로 이미 존재 | 이름만으로 자동 병합하지 않고 **HTTP 400 `AMBIGUOUS_EXISTING_ITEM`** (다른 대상자·금액·근거 혼합 차단) |
| 기존 대상자를 수정하려는 경우 | 그 행이 편집 기준선에 있는 **세력지도 원천에서 편집** |
| 별도 신규 대상자로 추가하려는 경우 | 기존 행과 **다른 `allocationRowKey`(물리 행 키)** 를 초안 행에 지정 → 200 신규 추가(기존 행은 숨김 원본 보존, 근거 자동 상속 0) |
| 400 응답 | `error` 문구에 위 두 해결 경로를 함께 안내(막다른 거부 금지 — 감사 §15.4 예시 문구 반영) |

- 400 응답은 정본·사본·이력·이벤트/엣지 **무변경(트랜잭션 원자적 거부)**.
- **3개 HTTP 진입점 동등 검증**(`W2-12`): `POST /api/admin/reports/:id/extraction-corrections` · `POST /api/admin/power-map/disclosures/:receiptNo/extraction-corrections?sourceType=disclosure` · `?sourceType=backfill` — 동일 논리 상태(원천에 대상자 없음·반대쪽 사본에 같은 이름 행 존재)에서 3경로 모두 400 `AMBIGUOUS_EXISTING_ITEM` + `allocationRowKey` 안내 + 무변경, 같은 초안에 물리 키 `ROW-NEW-1`을 지정하면 3경로 모두 200 · 신규 행 1회 · 기존 행 1회 보존 · 근거 미상속 → **의미 일치**.

---

## 2. `W2-01~12` (+ 추가 `W2-13~16`) 실측 결과

동일 스크립트 `scripts/r5b_verify.mjs`, 실 PG18.7(55447) · 실 HTTP(`dist/app.mjs`).

| ID | 시나리오 | pre (r4g) | post (r5b) | pre 실패 실측 |
|---|---|---|---|---|
| W2-01 | 키 없는 기준선·키 있는 사본·금액 변경 | **FAIL** | **PASS** | 사본 ROW-001 2행(1.2억 + 1억 원본 잔존) |
| W2-02 | 동일 조건·대상자 삭제 | **FAIL** | **PASS** | 사본에 ROW-001 1억 잔존(삭제 미반영) |
| W2-03 | 동일 조건·관계만 변경 | **FAIL** | **PASS** | 사본 ROW-001 2행(제3자·계열회사 각 1) |
| W2-04 | 키 있는 두 사본이 동일 이름 → 임의 선택 금지 | **FAIL** | **PASS** | 400 이지만 `MISSING_STORED_ITEM`(모호성 미명시) |
| W2-05 | 사본에 실제 숨김 대상자 존재 | **FAIL** | **PASS** | 사본 3행(ROW-001×2 + 숨김 ROW-002) |
| W2-06 | 이름 fallback 후 순서 교환 | **FAIL** | **PASS** | 사본 4행(ROW-A·ROW-B 각 2회) |
| W2-07 | 이름 fallback과 신규 대상자 추가 | **FAIL** | **PASS** | 사본 3행(기존 ROW-001×2 + 신규) |
| W2-08 | 같은 이름의 키 없는 행과 키 있는 행 공존 | PASS | **PASS** | (계약 유지 — exact 우선 1:1 연결) |
| W2-09 | 둘 이상의 기준선 행이 같은 사본 참조 | **FAIL** | **PASS** | 200 · 같은 ROW-001 2행 생성 |
| W2-10 | HELD 후보와 키 없는 레거시 행 연결 | **FAIL** | **PASS** | 400(최종검증: 물리 키 ROW-HELD-1 2행 중복), 후보 미반영 |
| W2-11 | 정본→사본 변경 후 재조회·재저장 | **FAIL** | **PASS** | 1차 후 사본 2행, 2차 400 `DUPLICATE_ARRAY_IDENTITY` |
| W2-12 | reports·pm disclosure·pm backfill 동등 실행 | **FAIL** | **PASS** | 3경로 400 `AMBIGUOUS_EXISTING_ITEM`이지만 해결 안내 없음(복구 200은 유지) |
| W2-13 (추가, EXT-R4-08) | 혼합형 객체 배열(비객체 `null`) — 저장 혼합/초안 혼합 | **FAIL** | **PASS** | 저장 혼합: 200으로 사본 배열 통째 대체(키·근거 소실) · 초안 혼합: 500 TypeError |
| W2-14 (추가, EXT-R4-08) | 저장본에 없던 `recipientDetails` 키 신규 추가 | **FAIL** | **PASS** | 중복 신원 200 저장 · 미해결 신원 200 저장 |
| W2-15 (추가, EXT-R4-07) | LEGACY 대응 기준선 행이 초안에서 물리 키 채택 | **FAIL** | **PASS** | 400 `AMBIGUOUS_EXISTING_ITEM`(같은 항목을 새 행으로 오인) |
| W2-16 (추가, EXT-R4-07) | 키 있는 저장 사본과 같은 이름의 물리 근거 없는 신규 행 | **FAIL** | **PASS** | 200 · 같은 이름 2행 조용히 생성 |
| **합계** | **32 케이스 · 157 단언** | **17/32 · 123/157** | **32/32 · 157/157** | W-01~16 16/16(81/81)은 pre·post 동일 |

- 필수 12건(`W2-01~12`) 단독: pre **1/12 (39/58 단언)** → post **12/12 (58/58)**. 추가 4건(`W2-13~16`): pre **0/4 (3/18)** → post **4/4 (18/18)**.
- 증거: `results/pre-fix-repro.json` · `results/post-fix-w.json` · `results/pre-fix-repro/`·`results/post-fix-w/` (http.jsonl·node.log·summary.json·postgres-server.log). HTTP 54콜/회, egress 0, 소요 1.8s.

---

## 3. 회귀 게이트

| 시험 | 결과 | 증거 |
|---|---:|---|
| `W-01~16` (EXT-R3-06~09) | **16/16 · 81/81** | `results/post-fix-w.json` |
| `unit-admin` 전체 (`dart-admin/test/*.test.ts`, tsx) | **358/358 PASS** | `results/f1/unit-admin-post/` |
| `r3b_verify` (V-01~08 · E-01~13) | **22/22 · 104/104** (HTTP 56콜, egress 0) | `results/r3b-verify-post/` |
| `r2b_verify` (EXT-R1-07·03) | **26/26 · 111/111** (HTTP 40콜, egress 0) | `results/r2b-verify-post/` |
| `F6` 3경로 | **51/51** (reports 17 · pm-disclosure 17 · pm-backfill 17) | `results/f6-post/` |
| `F1` 7태그 | **76/76** — S1 9 · S2 11 · S3 14 · S4 15 · S5 9 · S5b 6 · S6 12 | `results/f1/f1-s*/` |
| Chromium **신규** `r5b-admin-identity-browser` | **20/20** · 비루프백 차단 12 · console error 0 · 92.2s | `results/r5b-admin-identity-browser/` + `screenshots/` |
| Chromium 회귀 `r4b-admin-browser-reg` (이력 스냅샷 복원·409) | **20/20** · 차단 8 · console error 0 | `results/r4b-admin-browser-reg/` |
| Chromium 회귀 `r3b-admin-browser-reg` (구 클라이언트 초안·409) | **15/15** · 차단 8 · console error 0 | `results/r3b-admin-browser-reg/` |
| 루트 `tsc --build` / 루트·api `tsc --noEmit` | 전부 **exit 0 (0B)** | `logs/tsc-*.log` |
| api `node ./build.mjs` / admin `vite build` | exit 0 · **192파일** / **104파일** | `logs/build-api-post.log`, `logs/build-admin-post.log` |

### 3.1 신규 Chromium 관리자 종단 (`scripts/r5b_admin_identity_browser.mjs`, 실 admin 빌드 104파일 + 실 `dist/app.mjs` + 실 PG18.7)

실 UI 경로(보고서 상세 → `원문 대조 후 핵심 수치 정정` → DART 원문 불러오기 → JSON 편집 textarea → 사유 → 정정 저장)로 3개 시나리오 20단언:

1. **신원 병합·중복 0**: 키 없는 기준선 행 금액 1억→1.2억 저장 → 200·성공 안내. 정본 1명(키 없음 유지), 사본 **정확히 1명** ROW-001 1.2억·`identityEvidence` 보존·`siblingOnlyField` 유지, 이력 1건. 요청 본문이 표시 기준선(`previousExtracted`)과 저장 원본 버전(`previousVersion`)을 키 없는 상태로 전송.
2. **삭제 반영**: 기준선 키 없는 행 삭제(`recipientDetails: []`) 저장 → 200 → 정본 0명·사본 0명(ROW-DEL-1 잔존 0).
3. **legacy 400 거부 + 복구**: 보고서에 대상자 없음 + 사본에 같은 이름 행 → 물리 근거 없는 신규 행 저장 → **400 `AMBIGUOUS_EXISTING_ITEM`**, 응답·화면 오류 안내에 `allocationRowKey` 해결 경로 표시, 정본·사본 무변경·이력 0건. 같은 편집기에서 `allocationRowKey:"ROW-NEW-1"` 지정 → **200** → 정본 ROW-NEW-1 1명 3,000,000,000(근거 미상속), 사본 기존 이름 행 1회 보존(2,000,000,000·근거·`historicalOnlyField`) + 신규 ROW-NEW-1 1회(총 2명), 이력 1건.

스크린샷(`screenshots/`): `d03-r5b-admin-01-merge-editor.png` · `02-merge-saved.png` · `03-legacy-400.png` · `04-recovered.png`.

---

## 4. 변이 시험 — **8/8 KILLED · 전건 원복** (`results/mutations-r5b.json`)

| 변이 | 방어선 | 검출 케이스 | 판정 | 원복 |
|---|---|---|---|---:|
| R5B-MUT-01 | 대응표 소비(잔여 처리 재추가 금지) → 소비 미기록 회귀 | W2-01·02·03·05·06·07·10·11 | **KILLED** | sha·빌드 일치 |
| R5B-MUT-02 | 두 기준선→한 사본 모호성 400 무력화 | W2-09 | **KILLED** | 일치 |
| R5B-MUT-03 | 동명 키 사본 2개 임의 선택 금지(`AMBIGUOUS_LEGACY_NAME`) 무력화 | W2-04 | **KILLED** | 일치 |
| R5B-MUT-04 | 업무 경로 계약 우선 → 형상 기반 분기(혼합 배열 통째 대체) | W2-13 | **KILLED** | 일치 |
| R5B-MUT-05 | 신규 키·저장본 배열 부재 경로 신원 검사(`childResolver`) 무력화 | W2-14 | **KILLED** | 일치 |
| R5B-MUT-06 | legacy 400 해결 경로 안내 제거 | W2-12 | **KILLED** | 일치 |
| R5B-MUT-07 | LEGACY 기준선 행 물리 키 채택 무력화 | W2-15 | **KILLED** | 일치 |
| R5B-MUT-08 | 키 있는 사본과 같은 이름 신규 행 차단(`sameNameKeyed`) 무력화 | W2-16 | **KILLED** | 일치 |

- 기준 상태 32/32(157/157) → 각 변이 적용·api 재빌드(`node build.mjs`)·W+W2 실행 → 검출 → 원복·재빌드·소스 sha 일치. 최종 원복 트리에서 **32/32 (157/157) PASS** 재확인(`mut-final-restored`). `allKilled:true · allRestored:true · sourceMatchesBaseline:true`.

---

## 5. 패치·지문·경계

### 5.1 패치 (`results/patch-verification.json`)

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---:|---:|---|---|
| **`r5b-from-r4g.patch`** | `r4g`(`a8c50ab2…`) → `r5b`(`6ad7a15b…`) | **1** | **20,257** | **`2e17df1d9361e050f8a5559f7b512c4dc3a2011ac92b491b38bebf2f06b45686`** | 깨끗한 r4g archive에 `git apply --check` rc 0 → 적용 후 `r5b` archive와 `diff -rq -x .git` **0줄** |

- 변경 파일: `artifacts/api-server/src/routes/admin/shared.ts` 1파일(+175/−33행) · `shared.ts` sha256 `f6afb163cb8a6eabd0d007128bbd773b832c927ed1097188cb68dc168c166f63`.

### 5.2 지문 (`results/fingerprints.json`)

| 대상 | 파일 | sha256 |
|---|---:|---|
| 소스 트리 매니페스트 (`git ls-files`, r5b) | 1,483 | `98a7b5ae7ed22f4f369af5a9cf281f57f3ab293c9e69af91e89cbb986c03eb0b` |
| api dist 매니페스트 | 192 | `57f143440aa97169757ad249e0689a66f7396f93ac81c3019bcf7ed533ef6180` |
| admin dist 매니페스트 | 104 | `14111d378dd71d65a669a8488bd1b7fd17bccc7301a8413fe8033c28332f69d0` |

- api/admin dist 지문은 격리 트리 `/workspace/.tmp/d03_r5b/dart` 빌드 기준(절대경로 포함 파일 있음).

### 5.3 경계·정리 (`results/boundary-check.json`)

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f523…` · tree `95eee996…` · status `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일, 쓰기·커밋·푸시 0.
- 입력 패치 `cumulative-r4-from-head.patch` sha256 `91e1613e…` 무변경.
- 외부·운영: 운영 DB 0 · 외부 수집 0 · 실 텔레그램 0 · AI 호출 0 · GitHub 쓰기 0. 외부 통신은 PG18.7 공식 PGDG/Debian `.deb` 다운로드(SHA256 대조)뿐, Node 실행은 egress guard preload(비루프백 차단), Chromium 비루프백 요청 abort.
- 정리: PG18.7 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 포트 **55447 FREE** · `/workspace/.tmp/d03_r5b` 삭제 완료(잔여 0).

---

## 6. 산출물 목록

```
/workspace/downloads/d03-p2r5-b-admin-array-w2-20261229/
├── 00-R5B-REPORT.md                       (본 보고서)
├── r5b-from-r4g.patch                     (1파일, 20,257 B, 2e17df1d…)
├── screenshots/                           (d03-r5b-admin-01…04.png)
├── results/
│   ├── pre-fix-repro.json                 (r4g: 17/32·123/157, W2 필수 1/12)
│   ├── post-fix-w.json                    (r5b: 32/32·157/157, W2 12/12)
│   ├── mutations-r5b.json                 (8/8 KILLED·allRestored)
│   ├── patch-verification.json · boundary-check.json · fingerprints.json · cleanup.json
│   ├── *-files-final.sha256               (source/api-dist/admin-dist 매니페스트)
│   ├── pre-fix-repro/ · post-fix-w/       (r5b-w.json·http.jsonl·node.log·summary.json·postgres-server.log)
│   ├── mutations-r5b/mut-*/               (각 변이 r5b-w.json·summary.json)
│   ├── r3b-verify-post/ · r2b-verify-post/ · f6-post/
│   ├── f1/                                (f1-s1…s6·unit-admin-post)
│   ├── r5b-admin-identity-browser/ · r4b-admin-browser-reg/ · r3b-admin-browser-reg/
│   └── patch-diff-lines.txt               (0줄)
├── logs/                                  (tsc×3 · build-api/admin · setup_pg · initdb · 각 검증/변이 실행 로그)
├── scripts/                               (r5b_verify.mjs · r5b_admin_identity_browser.mjs · run_r5b_mutations.py · r5b_run.py · r5b_pg.py · r5b_f1_pg.py · setup_pg.py · egress guards · f1/)
└── SHA256SUMS.txt                         (자기 제외 비순환, sha256sum -c OK)
```

---

## 7. 한계·잔여 (투명 기재)

1. **W2-08은 교정 전에도 PASS** — 저장 사본에 같은 이름의 키 없는 행과 키 있는 행이 공존할 때 기준선 키 없는 행이 정확히 키 없는 저장 행과 1:1(EXACT) 연결되고 키 있는 행은 무변경 보존되는 기존 계약의 유지 확인이다(감사 W2-08 "일대일 연결 입증"). pre-fix FAIL 15건에는 포함되지 않는다.
2. **저장본의 손상 혼합 배열**(비객체 원소 포함)은 그 배열을 **편집할 때만** 400(`MIXED_ARRAY_ELEMENT`)으로 거부한다. 편집하지 않은 손상 배열은 저장 원본 그대로 유지된다(임의 수선·삭제 0). 편집 외 경로(재파싱 등)에서의 손상 배열 정리는 이 트랙 범위 밖이다.
3. **"기존 대상자와 연결" 경로**: 현 설계는 편집 기준선에 없는 기존 사본 행과 새 초안 행을 이름/키만으로 자동 연결하지 않는다. 기존 행 수정은 그 행이 기준선에 있는 세력지도 원천(power-map disclosure/backfill)에서, 보고서 쪽 신규 추가는 다른 `allocationRowKey`로 한다(감사 §15.4 "별도 명시적 연결 절차 검토" 범위 — 새 API 필드·UI 연결 절차 신설은 하지 않음, 정책 결정 사항).
4. **DB54 전체 51파일·전체 `node --test`** 는 이 트랙 브리프의 필수 게이트가 아니어서 재실행하지 않았다. 지정 게이트(W·W2·unit-admin·r3b·r2b·F6·F1·Chromium 3종·tsc·빌드)는 전건 PASS다. (R4-G에서 기록한 기존 FAIL 시 `admin-reports-api` 「원문 대조 추출값 정정은…」 400 동작은 이번 교정에서 400 코드·안내 문구가 바뀔 뿐 거부 자체는 유지된다.)
5. **실제 DART 원문·운영 DB 미접촉** — 샌드박스 실 PG18.7과 합성 fixture만 사용했다.
6. **운영 반영 없음** — 제품 저장소·GitHub·CI·배포는 건드리지 않았고, 채택·업로드는 완료 보고 후 별도 단계다.
