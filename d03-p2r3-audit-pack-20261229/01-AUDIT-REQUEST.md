# D-03 P2-R3 최종 감사 요청서 — 외부 독립 기술감사 v8.34

- **case_id**: `D03-P2R3-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R2-FINAL-AUDIT-001` · `parent_commit: b35c3f0a322ef056d87a93235133512791c8b89d` (v8.33 감사 대상 패키지)
- **작성**: 2026-12-29 (Asia/Seoul)
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.34`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r3-audit-pack-20261229/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 3폴더(합 **549파일**)는 **같은 단일 커밋**에 추가됩니다. 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r3-audit-pack-20261229/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r3-audit-pack-20261229/00-CASE-MANIFEST.json` — 3폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(raw/정규화), 기준선, v8.33 지적 해소 매핑, 승인 상태.
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **33 / 165 / 348**)
4. **감사 팩 자체 체크섬**: `d03-p2r3-audit-pack-20261229/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환).

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 클린 재빌드)** | **`d9f8c1289b80de6fea499683d3889847bcebc2abea0f268c604b15cc80c54d30`** |
| 최초 빌드 raw | `77e434086f9e2059f57ed18c6406754b2a1ba8d4392f6f503fdd362bed3634d5` |
| 최종 단일 지문 (정규화, 스탬프 2토큰) | **`77e434086f9e2059f57ed18c6406754b2a1ba8d4392f6f503fdd362bed3634d5`** — = 최초 빌드 raw와 일치 |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,482 + api dist 190 + admin dist 104 = **1,776줄**의 정렬된 `sha256  path` 목록 (210,998 B) |
| raw ↔ 정규화 차이 | raw 최초 `77e43408…` ↔ raw 클린 재빌드 `d9f8c128…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 정규화 후 **190/190 파일 일치**, 결합 정규화 = 최초 빌드 raw. 최초·재빌드 `commit=32c3afa` 동일 |
| 소스 트리 지문 (1,482파일) | `4ffbf7bef118711236b053cf67562e4d351bcbe70db7a7820544d540575caf16` (`results/source-files-final.sha256`, 179,368 B) |
| api dist 지문 (190파일) | 최초 빌드 raw `a3e9f043873d51f42ef324e6caafc65c715b8b7d6d3edd2fdc00921ff3340eb1` · 클린 재빌드 raw **`bb7f79c60618421dfb63e03a96be8e3a3a9b829608d13f4d61b8815c3c960087`** (`results/api-dist-files-final.sha256`, 18,932 B) |
| admin dist 지문 (104파일) | `8a77ed4058f6d445d995b9609e1bce146c45b2bc62478ab5829f96a378032d79` (`results/admin-dist-files-final.sha256`, 9,844 B) — R3-B 값과 동일 |
| **최종 누적 패치 (HEAD → 최종 R3-G)** | `d03-p2r3-g-final-integrated-20261229/cumulative-r3-from-head.patch` — **87파일** · 1,481,114 B · **`44122405f787fe047396cfcc0c7deb81c43d5f7debc6f1c233fdad625384364e`** |
| R2-G 기준 델타 패치 (R2-G → 최종 R3-G) | `d03-p2r3-g-final-integrated-20261229/r3-delta-from-r2g.patch` — **24파일** · 122,176 B · **`7698098748f1148a32df1e8953a89164f8d6f1e6a27d2626964bb716d85585d6`** |
| R3-A 단독 패치 (R2-G → R3-A) | `d03-p2r3-a-attribution-fix-20261228/r3a-from-r2g.patch` — 11파일 · 89,100 B · `41bb038595cddabccbb70391a580f8b93d745220f83a11ae8d2feecb22601047` |
| R3-B 단독 패치 (R2-G → R3-B) | `d03-p2r3-b-admin-integrity-20261228/r3b-from-r2g.patch` — 13파일 · 33,076 B · `e1274b6597d0fc8a1409ed39cf377a0b3d98a657ee31ebcc547a1e392983eb3d` |
| 입력 R2-G 누적 패치 (HEAD → R2-G) | `cumulative-r2-from-head.patch` — 80파일 · 1,407,954 B · `df9b8107ea591994037be00970a7a074d53f2c1497d15093a486f8da9e97a3c9` (R2 게시물 `b35c3f0…`의 동결 입력, 무수정) |
| 제품 기준선 (읽기 전용) | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `d9f8c128…`이어야 합니다. 최초 빌드 매니페스트(`…-first.manifest.sha256`)와 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `77e43408…` (= 최초 빌드 raw). 매니페스트는 `src/` + `api-dist/` + `admin-dist/` 경로의 1,776줄입니다.

**패치 적용 확인(보고서 기록)**: `cumulative-r3-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` OK → 적용 후 추적 파일 내용 diff 0. `r3-delta-from-r2g.patch`는 R2-G 아카이브에서 같은 방식으로 diff 0. 통합 순서는 HEAD → R2-G(80파일) → R3-A(11파일) → R3-B(13파일), 텍스트 충돌 0 · 수동 병합 0 · R3-A↔R3-B 겹침 0.

---

## 2. 3폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | 판정 |
|---:|---|---|---:|---:|---|
| 1 | `d03-p2r3-a-attribution-fix-20261228` | **R3-A** — 사건 귀속·폴백·형제 어휘 구조 보완 (EXT-R2-02~06 · ZB-01~16 · FB-01~06) | 34 | 912,979 | PASS |
| 2 | `d03-p2r3-b-admin-integrity-20261228` | **R3-B** — 관리자 저장 무결성·동시성·파생값 역유입 교정 (EXT-R2-07 · 08 · M03 · V-01~08 · E-01~13) | 166 | 4,153,929 | PASS |
| 3 | `d03-p2r3-g-final-integrated-20261229` | **R3-G** — 최종 단일 지문 통합 + 실 PG18.7 DB54 · 변이 계보 105 · 실패 시그니처 3기준선 · `FINAL-GATE-MATRIX.json` G01~G22 | 349 | 15,495,140 | COMPLETED |
| | **증거 3폴더 합계** | | **549** | **20,562,048** | |

각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-*-REPORT.md`)에 있습니다.

### R3-A — `d03-p2r3-a-attribution-fix-20261228/` (`00-R3A-ATTRIBUTION-FIX-REPORT.md`)
- 대응 지적: `v8.33 §5` `EXT-R2-02` (BLOCKER) · `EXT-R2-03` (BLOCKER) · `EXT-R2-04` · `EXT-R2-05` · `EXT-R2-06`
- 패치 전 반례 재현: `ZB-01~16` + `FB-01~06` **22건 4 PASS / 18 FAIL** (`results/pre-fix-repro.json`), `EXT-R2-02~06` 5종 모두 실측 재현.
- 구조 교정 `r3a-from-r2g.patch` (11파일 = 소스 10 + 신규 시험 1 · 89,100 B · `41bb0385…`):
  - **C1 (EXT-R2-02)**: 문서 전역 정정 신호와 개별 표 권한 분리 — `directCurrentCorrectionLink = correctionReport && inCorrectionSection`일 때만 `CURRENT_EVENT`. `hasCorrectionReportSignal`은 인용 구역 밖 줄과 `correctionCoverHtml`(머리)에서만 신호를 읽음. `inCorrectionSection`은 표 자신의 줄 안 `정정사항`·`정정내용` 절 표제를 인식. 판정 순서 재배치(mixed→UNATTRIBUTED · 역할 모순→OTHER_SECURITY · C1 직접 연결 · docEvent other→OTHER_EVENT · 정정표 밖 현재 구조→OTHER_EVENT · unknown→UNATTRIBUTED · 절 밖 정정표→UNATTRIBUTED · C2).
  - **C2 (EXT-R2-03)**: 표 개수가 아니라 **사건 그룹 유일성** — `correctionEventFacts()`로 정정표별 사건 정체성(날짜 라벨·정정 후 마지막 수치·단위 키)을 모으고 `sameCorrectionEventGroup()`·`countEventGroups()`(유니온-파인드, 순서 무관)로 그룹 수 1일 때만 `sole-current-event-correction-table`, 2 이상이면 전원 `UNATTRIBUTED(ambiguous-multiple-correction-event-groups)`.
  - **EXT-R2-04**: `lineRangeKnown`·`physicalRangeKnown`·`currentEventProven`·`maySupplyFinancialFields` 상태 분리, 줄 매핑 실패 표는 `excluded=true·maySupplyFinancialFields=false`, `buildCurrentScopeHtml`에서 물리 표 오프셋 차단 선행, `EXISTING_CITATION`도 `excluded=true`·금융 필드 공급 불가.
  - **EXT-R2-05**: `CURRENT_SHARE_PRICE_STRUCTURE_RE` 및 형제 판정식 6개 파일에서 `신주의?\s*발행가액`으로 통일.
  - **EXT-R2-06**: `alignIssuePriceWithFunding`의 가격 근거 수집·문장형 폴백을 현재 사건 scope 텍스트로 한정(전체 문서 폴백이 제외 표·인용 표를 읽지 않게).
- 핵심 결과: **ZB/FB 22/22 PASS** · 지정 회귀 ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · 렌더 골든 14/14 diff 0 · 실공시 골든63 **changedDocs 0 · changedFields 0** · `parser-root-cause` 17/17 · 전체 `node --test` **1,399 tests · 1,338 PASS · 59 FAIL · 2 SKIP**(실패 이름 R2-G 기준선과 diff 0, 신규 실패 0) · 신규 변이 **10/10 KILLED**(원복 확인).
- 한계(보고): 실 PostgreSQL `DB54` 51파일·admin 단위/빌드는 `R3-G` 통합 실측으로 위임(R3-A는 `artifacts/api-server` 파서 계층만 변경, admin 소스 무변경).

### R3-B — `d03-p2r3-b-admin-integrity-20261228/` (`00-R3B-ADMIN-INTEGRITY-REPORT.md`)
- 대응 지적: `v8.33 §8.3 EXT-R2-07` · `§8.4 EXT-R2-08` · `§12.3 EXT-R2-M03`
- 패치 `r3b-from-r2g.patch` (13파일 · 33,076 B · `e1274b65…`):
  - **EXT-R2-07**: `previousVersion`(저장 원본 `extractionVersion`) 선택 필드를 OpenAPI + orval 생성물에 추가. 신규 편집기는 `previousVersion` **정확 JSON 일치만**으로 동시성 판정(표시 투영·정규화 동등성 폴백 금지). 구 클라이언트(`previousVersion` 없음)는 저장 원본 정확 일치 또는 현재 GET 표시 투영 정확 일치만 허용(정규화 동등성 분기 삭제). `previousVersion`과 호환 값이 함께 오면 `previousVersion` 정확 일치가 단독 결정.
  - **EXT-R2-08**: `applyIntentionalExtractionChanges(storedOriginal, displayBaseline, displayDraft)` — 기준선↔초안이 같은 키는 저장 원본의 원래 값·형상을 그대로 보존, 바뀐 키만 반영, 초안에서 빠진 키는 삭제, 같은 길이 객체 배열은 재귀 델타 병합. `resolveCorrectionDisplayBaseline`로 신규 편집기(사용자가 본 표시 기준선)·구 클라이언트를 분리. 최종 저장본·사본 델타·최종 재검증 모두 최종 병합본 기준.
  - **EXT-R2-M03**: 격리 PG18.7 `DATABASE_URL` 제공으로 `power-map-person-context-key.test.ts` 6/6 포함 `unit-admin` **358/358 PASS**. `DATABASE_URL` 없이 돌리면 기존처럼 파일 로드 실패(`DATABASE_URL must be set`) — R2-G 352/353 원인 확정.
- 핵심 결과: 패치 전 `r3b_verify` 4/22 케이스 · 73/104 단언 → 패치 후 **22/22 · 104/104 PASS**(V-01~08 409 차단·표시 호환 보존, E-01~13 역유입 0) · `r2b_verify` 26/26 · 111/111 · `F6` 51/51 · `F1` 76/76 · `unit-admin` 358/358 · Chromium 관리자 종단 **15/15 PASS**(스크린샷 2장) · 변이 **7/7 KILLED** · tsc ×4 exit 0 · api build 184 → 최종 R3-G 190 · admin build 104.
- 한계(보고): 구 클라이언트 호환 경로는 표시 투영만으로 구분 불가한 저장 원본 변경을 여전히 통과(설계상 제한 경로). 이력 `correctedExtracted`는 요청 초안 유지. 배열 길이가 달라지는 중첩 편집은 초안 배열 대체. 값 도메인 가드(`enforceValueDomain`)는 기존 계약 별도.

### R3-G — `d03-p2r3-g-final-integrated-20261229/` (`00-R3G-FINAL-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`)
- 대응 지적: `v8.33` `EXT-R2-10` · `EXT-R2-11` · `EXT-R2-12` · `EXT-R2-M02`
- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R2-G 누적패치 80 → R3-A 11 → R3-B 13. 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0**. 제품 HEAD 대비 유일 변경 **87파일**, 최종 추적 **1,482파일**.
- 최종 지문: raw 최초 `77e43408…` / raw 클린 재빌드 `d9f8c128…` / 정규화 `77e43408…` (= 최초 raw) · 1,776파일 = 소스 1,482 + api dist 190 + admin dist 104.
- 전체 `node --test`: **1,399 tests · 1,338 PASS · 59 FAIL · 2 SKIP** — 실패 59건 이름 집합이 R3-A/R2-G 기준선과 **diff 0**, 신규 실패 0.
- 실 PG18.7 `DB54` 51파일: **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 57014 0 · deadlock 0 · ERROR 7(기존 fixture 예외) · 실패 이름·파일별 카운트가 R1-G·R2-G와 **diff 0**.
- `unit-admin` 358/358 · 지정 회귀 **ZB+FB 22/22** · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · 렌더 골든 14/14 diff 0 · 골든63 changedDocs 0 · parser-root-cause 17/17 · `parse-golden-corpus` 3/4(기존 스냅샷 불일치 88건 동일).
- `r3b_verify` 22/22 · 104/104 · `r2b_verify` 26/26 · 111/111 · `F6` 51/51 · `F1` 76/76(deadlock 0) · Chromium 관리자 종단 15/15 · `T3` 합성 84/84 · 음성 7/7 · 지문 게이트 PASS · legacy 비교기 호환 false · legacy 재현 false(기존 분리 유지).
- **변이 계보 105건**(기존 88 + R3-A 10 + R3-B 7): **KILLED 102 · SURVIVED 1(`M7`) · BASELINE_FAIL 2(`M1`,`M18`)** · 원복 103/103 · R3 신규 17/17 KILLED. 비정상 3건은 R2-A/R3-A 귀속 규칙 변경으로 동결 v2.2.5 픽스처 기준선이 성립하지 않게 된 것 — **§4.1에 정직 공개**(probe 실측 증거 포함).
- **`DB54` 실패 시그니처 3기준선**(HEAD / R1-G·R2-C / R3-G): R3-G vs R1-G(날짜토큰 정규화) **신규 0 · 해소 0 · 동명 동시그니처 52/52 · 변경 0**. R3-G vs R2-C 후보 52/52 · vs HEAD 신규 0 · 해소 1 · 동일 51 · 변경 1(기존 R2-C 규명 건). strict 해시 차이 2건은 날짜 토큰(CSV 파일명, 자정 경과)과 비결정적 실패 모드(같은 빌드 재실행으로 확인)로 실측 설명.
- `FINAL-GATE-MATRIX.json` **G01~G22 전 항목 PASS** · `matrixFinalizedAt 2026-12-29T02:23:15+09:00` > 최신 산출물 mtime `02:22:54`(M02 대응 ordering 블록 기록).
- 경계·자원: `/workspace/dart` HEAD·tree·status 무변경 · 동결 증거 49개 폴더 `sha256sum -c` FAILED 0 · 임시 루트 `/workspace/.tmp/d03_r3g` **1,104,902,778 B(≈1.03 GiB)** 항목별 분리 계측 후 삭제(잔여 0) · 포트 55444 FREE · R3-B 임시 루트 865,424,774 B 삭제.

---

## 3. v8.33 지적(`EXT-R2-01~12` · `M02` · `M03`) 해소 매핑

| ID | v8.33 심각도·요지 | 이번 R3 반영 | 대표 증거 | 상태 |
|---|---|---|---|---|
| `EXT-R2-01` | MAJOR — 최종 패키지 바이트 무결성·독립 재구성 미확인 | 3폴더 전 파일 `SHA256SUMS.txt`(비순환 33/165/348) + 매니페스트에 진입 파일 sha256·bytes·raw 경로 수록. 독립 재구성 검증은 요청자가 대신 주장하지 않음(감사자 외부 절차) | 각 폴더 `SHA256SUMS.txt`, `00-CASE-MANIFEST.json` | 자료 제출 |
| `EXT-R2-02` | BLOCKER — 문서 전역 정정 신호가 개별 표의 귀속 권한으로 확대 | R3-A **C1**: `directCurrentCorrectionLink = correctionReport && inCorrectionSection`만 CURRENT_EVENT · 정정 신호 인용 격리 · 판정 순서 재배치 | ZB-01~05·09·13~16, `MUT-R3A-01/04/09/10` KILLED, `r3a-from-r2g.patch` | **해소(PASS)** |
| `EXT-R2-03` | BLOCKER — C2 유일성 판정에 실제 후보 유일성 검사 없음 | R3-A **C2**: 사건 그룹 유추(정체성 속성·유니온-파인드)·그룹 수 1일 때만 CURRENT_EVENT, 2 이상 전원 UNATTRIBUTED | ZB-06·07·08, `MUT-R3A-02/03` KILLED | **해소(PASS)** |
| `EXT-R2-04` | MAJOR — 줄 매핑 실패 미귀속 표가 추출에서 차단되지 않을 가능성 | R3-A 상태 분리(`lineRangeKnown`·`physicalRangeKnown`·`maySupplyFinancialFields`) + `buildCurrentScopeHtml` 물리 표 오프셋 차단 선행 + 인용표 `excluded=true` | ZB-10·11, `MUT-R3A-05/06` KILLED | **해소(PASS)** |
| `EXT-R2-05` | MAJOR — 형제 판정식에 `신주의 발행가액` 어휘 편차 | R3-A `신주의?\s*발행가액`으로 정규식·형제 판정식 6개 파일 통일 | ZB-12, `MUT-R3A-07` KILLED | **해소(PASS)** |
| `EXT-R2-06` | MAJOR 위험 — 전체 문서 가격 폴백의 귀속 우회 | R3-A 가격 근거 수집·문장형 폴백을 현재 사건 scope 텍스트로 한정 | FB-01~06 PASS, `MUT-R3A-08` KILLED | **해소(PASS)** |
| `EXT-R2-07` | MAJOR — 원본 버전 비교와 표시 동등성 비교 혼용 | R3-B `previousVersion` 정확 일치 분리 · 정규화/표시 폴백 제거 · 구 클라이언트 호환 경로 한정 | V-01~08 (22/22 · 104/104), `R3B-MUT-01~03` KILLED | **해소(PASS)** |
| `EXT-R2-08` | MAJOR — 표시용 파생값이 저장본으로 역유입 | R3-B `applyIntentionalExtractionChanges`(기준선↔초안 의도 델타만 반영·재귀 병합·원본 형상 보존) · 사본 델타도 기준선 통일 | E-01~13 PASS, `R3B-MUT-04~07` KILLED | **해소(PASS)** |
| `EXT-R2-09` | MAJOR — 후속 DDL 패치 검증 트리와 본선 범위 차이 | **변동 없음(분리 유지)**: `EXT-R1-06` 후속 패치는 본선 cumulative에 미포함, R3도 혼합하지 않음. 빈 문자열 summary 플레이스홀더의 업무 의미·다중 프로세스 최초 기동 DDL은 OPEN 유지 | R3-G 보고 §10, R3-B 보고 §9 | **분리 유지(OPEN)** |
| `EXT-R2-10` | MAJOR — 기존 변이 78건이 최종 R2-G와 다른 소스 트리에서 실행 | R3-G가 **최종 R3-G 트리**에서 기존 88건 + R3 17건 전수 실실행: 102 KILLED · 1 SURVIVED(`M7`) · 2 BASELINE_FAIL(`M1`,`M18`) · 원복 103/103. 비정상 3건 원인을 R2-A/R3-A 귀속 규칙으로 특정하고 probe 증거 첨부 | `results/mutation-lineage-105-summary.json`, §4.1 | **해소(정직 공개 포함)** |
| `EXT-R2-11` | MAJOR — 최종 후보 실패 원인·업무 계약 판정 미완료 | R3-G 3기준선(HEAD / R1-G·R2-C / R3-G) 비교 완료: R3-G vs R1-G 날짜정규화 **52/52 동일 시그니처 · 신규 0** · vs HEAD 신규 0 · 해소 1 · 변경 1 · strict 차이 2건 실측 설명 · 게이트 차단 실패 0·R3 변경 경로 신규 깨짐 0 분리. 기존 52 FAIL의 업무 계약 판정 자체는 OPEN | `results/db54-failure-signatures-3way.json`, `results/db54-repeat1/` | **비교 완료 · 계약 판정 OPEN** |
| `EXT-R2-12` | MAJOR — 임시 자원 상한 적용 범위 미확정 | R3-G·R3-B가 임시 루트를 항목별 분리 계측(PGDATA·sysroot·.deb·제품 사본·임시 빌드·results·logs·scripts 등)하고 정리 후 잔여 0 기록. R3-G 1,104,902,778 B(≈1.03 GiB) · R3-B 865,424,774 B. "1GiB 상한이 전체 임시 자산에 적용되는지"는 정책 승인 항목으로 단정하지 않음 | `results/resource-and-cleanup.json`, `…-pre-cleanup.json`, R3-B §7 | **계측 분리 완료 · 정책 OPEN** |
| `EXT-R2-M02` | MINOR — G21 정리 JSON이 매트릭스 생성 시각보다 늦음 | `matrixFinalizedAt 02:23:15` 이후 확정 · `ordering.latestArtifactBeforeMatrix`(02:22:54)·`matrixFinalizedAfterAllResultsAndCleanupFiles: true` 기록 | `FINAL-GATE-MATRIX.json:ordering` | **해소** |
| `EXT-R2-M03` | MINOR — 관리자 1개 시험이 환경변수 부재로 미실행 | 격리 PG18.7 `DATABASE_URL`로 `power-map-person-context-key` 6/6 포함 `unit-admin` 358/358 실실행. `DATABASE_URL` 없음 0/1 로드 실패 재현으로 원인 확정 | R3-B `results/unit-admin/`, R3-G `results/f1/unit-admin-postpatch/` | **해소** |

---

## 4. 투명 공개 — 미재실행 · 정책 대기 · 잔여 항목

감사가 과대평가되지 않도록, **하지 않은 것과 결정되지 않은 것을 먼저** 적습니다.

### 4.1 변이 계보 비정상 3건 — `M1` · `M18` · `M7` (R2-A/R3-A 귀속 규칙 영향, 정직 공개)

> R2-C는 R1-G 트리에서 78/78 KILLED를 냈습니다. R2-G 이후 R2-A(귀속 규칙 E1~E4)·R3-A(C1·C2·정정사항 절 요구)가 도입되면서 **동결 v2.2.5 변이 픽스처 3건의 기준선 전제(정정 전/후 표의 CURRENT_EVENT 귀속)가 성립하지 않게 됐습니다.** R2-G 단계는 78건 변이를 재실행하지 않아 미발견이었고, 이번 R3-G 전수 실측에서 처음 드러났습니다. **105건 전건 KILLED라고 보고하지 않습니다.**

| ID | 판정 | 원인 (실측) |
|---|---|---|
| `M1` | **BASELINE_FAIL** | v2.2.5 픽스처(`[기재정정]` 전환사채 + 정정 전/후 표). R2-G 트리 기준선에서는 `CURRENT_EVENT(correction-report-own-correction-table)`로 PASS(기대 fundingAmount 3,019,800,000,000). R3-G에서는 `OTHER_EVENT(unproven-correction-table-with-current-structure)` → 2,264,850,000,000. **원인 = R3-A C1 규칙**(정정사항 절 안의 정정표만 직접 연결). 기준선이 이미 FAIL이라 변이 검출 평가 불가(원복할 변이 미적용). |
| `M18` | **BASELINE_FAIL** | v2.2.5 픽스처(유상증자 공고 + 정정 전/후 표). R1-G 트리(R2-C 재실행)에서는 기준선 PASS. R2-G·R3-G에서는 이미 `OTHER_EVENT(unproven-correction-table-with-current-structure)` → 기대 2,000,000,000 대신 1,000,000,000. **원인 = R2-A E3 규칙**(정정표 밖 현재 구조가 있으면 OTHER_EVENT). |
| `M7` | **SURVIVED** | v2.2.5 픽스처(정상 유상증자 + 중복 대상자 표 2벌 + 정정 전/후 표 4B→8B). R2-G·R3-G 모두 정정표가 `OTHER_EVENT`로 제외돼 변이(복제 표 합산)를 넣어도 fundingAmount 4,000,000,000 그대로 → 단언 미파괴. R1-G에서는 CURRENT_EVENT로 KILLED. **역시 R2-A 귀속 규칙에 기인**(R3-A/R3-B 변경 아님 — probe로 확인). |

- 실측 증거: `scripts/probe_m1.mjs`·`probe_m1_attr.mjs`·`probe_m7.mjs`(r2g 트리 재빌드 ↔ r3g 트리 대조: M1 r2g=CURRENT_EVENT·r3g=OTHER_EVENT; M18 r2g·r3g=OTHER_EVENT; M7 r2g·r3g=OTHER_EVENT) · `logs/mut-runner29.log`·`logs/mut-runner29-part2.log` · `results/mutation-lineage-105-summary.json`.
- 해석: 승인된 R2-A/R3-A 계약(정정표 귀속 엄격화)의 의도된 결과이며, 실공시 골든63(changedDocs 0)·DB54(동일)·지정 회귀 전건 PASS로 실제 문서 처리 회귀는 없습니다. 다만 **동결 v2.2.5 변이 픽스처 3건의 기준선 갱신 여부는 별도 승인·정리 사항으로 남깁니다**(§4.3-1).

### 4.2 최종 트리에서 재실행하지 않은 것 (증거 연결만)
1. **R2-B 레거시 브라우저 시험**(`r2b_admin_browser.mjs`, 18단언, 구 UI 계약 전제)은 재실행하지 않았습니다. 신규 `r3b_admin_browser.mjs`(15단언)로 새 UI 계약을 실측했고, R2-B API `r2b_verify` 26/26·111/111은 그대로 PASS입니다(R3-B §9.6).
2. **`parse-golden-corpus` 스냅샷 불일치 88건**은 기존 상태(구조화 스냅샷 재캡처 전)로 그대로이며, 3/4(exit 1) 결과도 동일합니다.
3. **T3 legacy 비교기 호환·재현 false**는 기존 분리 사실을 그대로 유지합니다(합성 84/84 PASS를 legacy 재현 성공으로 확대 해석하지 않음). 290→185 차이 105는 문서 1건 `20260513000874` 후보 드리프트로 분석되어 있습니다.
4. **cohort33 실문서 ZIP 저장소**(84,404문서 보관소)는 이 격리 환경에 없어 재실행하지 않았습니다. 대신 실공시 골든 63건 `changedDocs 0`.
5. **F1·Chromium은 샌드박스 내 로컬 Chromium headless shell**로 수행했습니다(내장 앱 원격 브라우저는 127.0.0.1 접근 불가). DART 원문 불러오기는 로컬 `document.xml` ZIP mock 응답입니다.
6. **운영 DB 접속 · 실 DART 수집 · 실 텔레그램 발송 · 외부 AI 호출 · GitHub 업로드 0건**입니다. 모든 시험은 로컬 격리(127.0.0.1) 및 비루프백 egress 차단 환경입니다(게시는 별도 단계).
7. **R1-A M2·M4 앵커 조정**: R3-B의 변수명 변경(`extracted`→`finalExtracted`)과 R1-G 전용 태그(`01-p2g`) 부재로 앵커만 조정(의미 동일), 사유를 결과 JSON에 기록했습니다. 그 외 100건은 원 정의(또는 기존 앵커 조정 `M228-09R`·`AUTH-S-MUT-01`) 그대로입니다.

### 4.3 OPEN — 잔여 결함·정책 결정 대기
1. **동결 v2.2.5 변이 픽스처 3건(M1·M18·M7) 기준선 불성립**(§4.1): 픽스처(정정사항 절 표제 포함)·기준선 갱신 여부는 별도 승인 사항으로 남습니다.
2. **`EXT-R1-06` 후속 패치 분리 유지**(EXT-R2-09): 본선 cumulative 미포함. 프로세스 내 single-flight만 보장하며, 다중 프로세스 동시 최초 기동 DDL은 스키마 선행 조건/워밍업 문서화가 필요합니다. `summary` 빈 문자열 플레이스홀더의 업무 의미(정상 요약 오인·요약 생성 누락·기존 정상 요약 덮어쓰기)도 미검증입니다.
3. **기존 DB54 잔여 52 FAIL**(11개 비게이트 파일): R1-G 기준선과 동일한 실패 테스트 이름·파일별 개수·시그니처(날짜 정규화 52/52). 실패 테스트의 업무 계약 판정(예: `admin-power-map-api` `evidencePreviewTitle` 대표 근거 우선순위 100 vs 501)은 확정하지 않았고, 기대 갱신·게이트 편입 결정 대기입니다.
4. **`parse-golden-corpus` 스냅샷 불일치 88건**: R1-G·R2-G와 동일 목록(신규 0), 기존 상태 유지.
5. **T3 legacy 비교기 호환성 false · 재현 false 유지** — 비교기 자체 교정·재실행은 범위 밖.
6. **R3-B 한계 승계**: 구 클라이언트 호환 경로(표시 투영만으로 구분 불가한 저장 원본 변경 통과) · 이력 `correctedExtracted`는 요청 초안 유지 · 배열 길이가 달라지는 중첩 편집은 초안 배열 대체 · `amountCandidates` 교체 계약 유지(F6-X 400 보존).
7. **임시 자원 상한 정책 범위 미확정**(EXT-R2-12): R3-G 1,104,902,778 B·R3-B 865,424,774 B 항목별 계측만 제출. 어느 상한 기준이 적용되는지는 사용자 승인 기준 확인 사항이며 요청자가 단정하지 않습니다.
8. **R1-G에서 미통합/OPEN으로 남은 항목**(F2~F8 OPEN, 텔레그램 B안 미통합, R1-C 별도 도구 운영 DB 미적용, 공개 API 문서화 제안)은 이번 R3에서 변경 없음.
9. **운영 반영 PR·커밋·배포**는 사용자 최종 승인 필요(R3-G는 지문·검증만 수행).

---

## 5. 감사 요청 사항 (v8.34)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1·§3의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(33/165/348)이 통과하는지, 최종 단일 지문 raw `d9f8c128…`·최초 raw/정규화 `77e43408…`을 매니페스트에서 재계산해 일치하는지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G22 각 수치(87파일·DB54 319P/52F/1S·dart-template 72/72·전체 1,399건 1,338P/59F/2S·ZB+FB 22/22·r3b_verify 22/22·104/104·r2b_verify 26/26·111/111·F6 51/51·F1 76/76·Chromium 15/15·변이 105건 102/1/2·DB54 3기준선 52/52)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **R3-A·R3-B·R3-G 각 트랙의 교정이 v8.33 지적(`EXT-R2-02`~`12`)을 실제로 닫는지**, §4.1의 M1·M18·M7 공개가 정직하고 타당한지, 변이 기준선 갱신을 별도 승인 사항으로 남긴 판단이 적절한지.
4. **§4의 미재실행·정책 대기·OPEN 항목 분류가 정직하고 타당한지**, 누락된 잔여 결함·위험이 있는지.
5. **통합 패치(`87파일`)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지.

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R3-FINAL-AUDIT-001",
  "audit_round": "v8.34",
  "approval_issued": false,
  "opinion": "…",
  "blockers": [],
  "majors": [],
  "minors": [],
  "infos": []
}
```

---

## 6. 회신 안내 — 의견 전용 (`approval_issued: false`)

- 이 감사 요청의 회신은 **감사 의견(opinion)**으로만 부탁드립니다. **승인·합격 판정은 요청하지 않았으며, AI는 승인 권한이 없습니다.** 승인 권한은 사용자 `HK` 단독이며, 제품 반영·운영 배포는 별도 승인 절차로 결정됩니다.
- 권장 회신 형식(자유롭게 조정 가능): 항목별로 **ID**, **심각도**(BLOCKER/MAJOR/MINOR/INFO 또는 해당 체계), **근거**(파일 경로·줄·해시), **재현 방법**, **질문·권고**. 맨 마지막 기계 검증용 요약 JSON 블록의 `approval_issued` 필드는 반드시 `false`로 두어 주세요.
- 이 문서 또는 `00-CASE-MANIFEST.json`의 어떤 필드도 승인을 뜻하지 않습니다.

---

## 7. 경로 · 커밋 고정 URL 안내

- **raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/<path>`
- **이 감사 팩** (`d03-p2r3-audit-pack-20261229/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 3폴더**: `d03-p2r3-a-attribution-fix-20261228/` · `d03-p2r3-b-admin-integrity-20261228/` · `d03-p2r3-g-final-integrated-20261229/`
- GitHub tree 예: `https://github.com/rhk103/DART-/tree/<COMMIT_SHA>/d03-p2r3-audit-pack-20261229`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r3-audit-pack-20261229/00-CASE-MANIFEST.json`

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 3폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r3-audit-pack-20261229 && sha256sum -c SHA256SUMS.txt`
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; 33/165/348 항목).
