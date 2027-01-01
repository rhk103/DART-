# 📊 D-03 P2-R5-D — 증거·지문 독립 재계산 및 변이 계보 정리 보고서 (`EXT-R4-01` · `EXT-R4-13`~`17` · `EXT-R4-M01`~`M05`)

- 작성: 2026-12-29 (Asia/Seoul)
- 근거: 외부 독립 기술감사 **v8.35** `D03-P2R4-FINAL-AUDIT-001` (§4, §20~§27, §30.4, §31.3) — `downloads/d03-v835-audit-reply-20261229.txt`
- 대상 기준선: `rhk103/DART-` 감사 커밋 `e201034f55e234be59231a491c1a14ed2a05b355`의 R4 5폴더(로컬 `downloads/d03-p2r4-*` 원본, 바이트 무수정)
- 제품 기준선: `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **무변경**
- 성격: **읽기 전용 증거 보완 트랙** — 제품 코드·시험·PG·운영 DB·GitHub 변경 0. 임시 트리 `/workspace/.tmp/d03_r5d`는 완료 후 삭제(잔여 0).
- 산출물 위치: `/workspace/downloads/d03-p2r5-d-evidence-lineage-20261229/` · 자기 제외 비순환 `SHA256SUMS.txt`
- **이 보고서는 승인서가 아니다.** `approval_issued: false`. 아래 상태 표기는 외부 재확인 전까지 승인·합격 판정이 아니다.

---

## 0. 결론 요약

| 감사 항목 | R5-D 결과 | 증거 파일 |
|---|---|---|
| `EXT-R4-01` 5폴더 전체 재해시 | **601파일 / 596체크섬 항목 / 증거 4폴더 21,748,810 B — 596/596 실제 바이트 SHA-256 일치, 불일치 0.** `./` 접두 정규화: R4-A 38/38 · R4-B 193/193(접두 있음), R4-C 18 · R4-G 345 · 감사팩 2(접두 없음). 체크섬 목록 5개 자체 sha256도 기록 | `results/verify-r4-package.json` |
| `EXT-R4-01` 결합 매니페스트 3종 | 각 **1,779줄 · 211,348 B** · `sha256␠␠path` · BOM/CR 0 · EOF LF 1 · 전체 줄 바이트 오름차순 · 경로 1,779 유일 · `api-dist/ 192 · admin-dist/ 104 · 소스 1,483`. raw final `5579b449…`, raw first = normalized `b2e95fb7…`. raw↔first 차이는 **api-dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)뿐. 구성 매니페스트 재조합 = 결합 매니페스트, 기록 지문 전부 재계산 일치 | `results/verify-fingerprint-manifests.json` |
| `EXT-R4-01` **1,779 실파일 독립 재구성**(v8.35 미완 항목) | 제품 HEAD `git archive` + `cumulative-r4-from-head.patch`(88파일, `91e1613e…` 일치) → api/admin 빌드(스탬프 `20261229-1841 commit=f0fb8a4`) → **소스 1,483/1,483 raw 일치 · admin dist 104/104 raw 일치 · api dist 134/192 raw + 정규화 192/192(최초·최종 모두) · 경로 의존 58파일 재현 → 재구성 결합 지문 = 최초 raw `b2e95fb7…` · 최종 raw `5579b449…` 정확히 일치** | `results/reconstruction-compare.json` |
| `EXT-R4-13`·`EXT-R4-16` 127건 변이 영향도 | **127 = 기존 105 + R4 신규 22**. R5-G 재실행 확정 **122건** (Tier1 직접 R4 59 · Tier2 R5 선언범위 42 · Tier3 상류·하류 21) / 동결·재설계 분리 **3건**(M1·M18·M7) / 제외 근거 확보 **2건**(M228-12·M228-12S) | `results/mutation-impact-matrix.{json,md}`, `results/r5g-rerun-scope.json`, `results/m1-m18-m7-freeze-separation.json` |
| `EXT-R4-14` DB54 변경 시그니처 2건 | ① `admin-power-map-api` 대량 응답 = **기존 비결정 실패 모드의 반복**(업무 변경 없음) ② `admin-reports-api` 정정 시험 = **200 → 400 `AMBIGUOUS_EXISTING_ITEM`** (업무 동작 변경 후보 ≥1 — `EXT-R4-09`/R5-B 검토). `newFailingTestNames 0 · changedFailureSignatures 2 · knownNondeterministicModes 1 · changedBusinessBehavior ≥1 · businessCompatibilityReviewed 미확정` | `results/db54-changed-signature-impact.json` |
| `EXT-R4-15` OPEN 추적표 | **OPEN 유지** — 모드 A(관계 자체 누락) / 모드 B(대표 근거 제목 100 vs 501) 관측 3회 기록, v8.35 조사 8항목·금지 해법 등록 | `results/open-tracker-ext-r4-15.json` |
| `EXT-R4-17` 지문 연결 | **`8b1ba61c…` = R4-A runner의 colon-format·스탬프 정규화 dist 스냅샷 지문** — 독립 재구성에서 정확히 재현됨(원복 실패 아님). 공식 `sha  path` 매니페스트(`a9c2026a…`/`38b7ccf7…`)와 직렬화·정규화가 달라 값이 다름. 연결표 6시점 + 계약 규칙 L1~L7 | `results/fingerprint-linkage-contract.json` |
| `M01`~`M05` | M01 G21 명칭 충돌 구분표 · M02 `--test-force-exit` 등록 목록 검사 스크립트(자체 검증: 1,417=1,417, 209파일, 누락 5 탐지) · M03 3단계 지문 명칭 · M05 정리 직전 vs 실행 중 자원 구분 (M04는 R5-C 소관) | `results/gate-g21-naming-map.json`, `results/force-exit-registry-check.json`, `results/fingerprint-three-level-naming.json`, `results/resource-peak-vs-precleanup.json` |

---

## 1. `EXT-R4-01` — 601파일 재해시 · 지문 매니페스트 3종 · 1,779파일 독립 재구성

v8.35 §31.3 참조 로직의 경로 규칙(선행 `./` 접두 정규화 허용 → canonical 상대경로, `..`·절대경로·역슬래시 금지)을 적용한 독립 검증기 `scripts/verify_r4_package.py`로 실제 바이트를 1MiB 스트림 SHA-256으로 다시 계산했다.

### 1.1 5폴더 재해시 (`results/verify-r4-package.json`)

| 폴더 | 파일 | 체크섬 항목 | 바이트 | 항목 일치 | 경로 접두(`./`/무접두) | SHA256SUMS.txt 자체 sha256 |
|---|---:|---:|---:|---:|---|---|
| `d03-p2r4-a-attribution-zc-20261229` | 39 | 38 | 1,054,956 | 38/38 | 38 / 0 | `a9d0d28c7422f349…` |
| `d03-p2r4-b-admin-array-w-20261229` | 194 | 193 | 5,988,299 | 193/193 | 193 / 0 | `808515a4aea5851d…` |
| `d03-p2r4-c-evidence-addendum-20261229` | 19 | 18 | 338,279 | 18/18 | 0 / 18 | `b18fc6661e857aeb…` |
| `d03-p2r4-g-final-integrated-20261229` | 346 | 345 | 14,367,276 | 345/345 | 0 / 345 | `49d7efa1f588e270…` |
| `d03-p2r4-audit-pack-20261229` | 3 | 2 | 87,555 | 2/2 | 0 / 2 | `ee2a109eb424f93a…` |
| **합계** | **601** | **596** | **증거 4폴더 21,748,810** (+감사팩 87,555) | **596/596 OK** | | |

- 파일 집합 = 체크섬 항목 ∪ {`SHA256SUMS.txt`} (자기 제외 5파일 = 601 − 596 = 5). 심볼릭 링크 0, 중복 정규화 경로 0.
- v8.35 §4.1 산술(39+194+19+346=598, +3=601 · 38+193+18+345=594, +2=596 · 21,748,810 B)은 실제 바이트 재해시에서도 그대로 성립한다. 감사가 "완료되지 않았다"고 기록한 596개 파일 바이트 대조·체크섬 목록 5개 자체 해시를 이번에 수행했다.

### 1.2 결합 매니페스트 3종 재검증 (`results/verify-fingerprint-manifests.json`, 경로별 레코드 `results/fingerprint-manifest-records.json`)

| 매니페스트 | 줄 | 바이트 | 고유 경로 | api/admin/소스 | 정렬 | sha256(재계산) |
|---|---:|---:|---:|---|---|---|
| `final-single-fingerprint-final.manifest.sha256` (raw 클린 재빌드) | 1,779 | 211,348 | 1,779 | 192/104/1,483 | 전 줄 바이트 오름차순 ✔ | `5579b449203b4d2a6e3c85d2b642ec34119118a890064d64727d1c7f6a8623fb` |
| `final-single-fingerprint-first.manifest.sha256` (raw 최초 빌드) | 1,779 | 211,348 | 1,779 | 192/104/1,483 | ✔ | `b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7` |
| `final-single-fingerprint-normalized.manifest.sha256` | 1,779 | 211,348 | 1,779 | 192/104/1,483 | ✔ | `b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7` |

- 세 파일 모두 BOM 0 · CR 0 · LF 종결 · EOF LF 정확히 1개 · 문법 `^[0-9a-f]{64}␠␠path$` 예외 0.
- **first == normalized (바이트 동일)** ✔ · raw final ≠ raw first ✔ · 경로 집합 동일, **값이 다른 경로 3개 = `api-dist/app.mjs`, `api-dist/index.mjs`, `api-dist/routes/health.mjs`** (v8.35 §4.4 기재와 일치).
- 구성 매니페스트 4종(소스 1,483 `6f548b1a…`, api 최초 192 `a9c2026a…`, api 최종 192 `38b7ccf7…`, admin 104 `c1dc047f…`)의 sha256·줄 수·바이트를 재계산했고, `소스 + api + admin`을 접두(`api-dist/`,`admin-dist/`) 붙여 재조합·전체 줄 바이트 정렬한 결과가 두 결합 매니페스트와 **바이트 동일**했다(first·final 모두).
- 감사팩 `00-CASE-MANIFEST.json`의 `final_single_fingerprint` 기록값 7개가 재계산값과 전부 일치.

### 1.3 1,779 실파일 독립 재구성 (`scripts/reconstruct_r4g_tree.sh` · `scripts/compare_reconstruction.py` · `results/reconstruction-compare.json`)

v8.35 §31.3은 "이 참조 검증기는 제품 1,779개 파일의 독립 재빌드를 증명하는 코드가 아니다"라고 남겼다. R5-D는 그 빈칸을 직접 수행했다.

| 단계 | 결과 |
|---|---|
| 트리 | `/workspace/dart` HEAD `2d06f523` `git archive` 1,440파일 + `cumulative-r4-from-head.patch` 88파일(`91e1613e…` sha256 일치, `apply --check rc=0`) → 변경 88 · 신규 43 · **소스 1,483파일**(manifest 경로 집합과 완전 동일) |
| 빌드 | api `node ./build.mjs` exit 0 → dist **192파일** · admin `vite build` exit 0 → dist/public **104파일** · 관측 스탬프 `version=20261229-1841 commit=f0fb8a4 buildTime=2026-12-29T18:41:55+09:00` (`results/observed-build-stamp.json`) |
| 소스 대조 | **1,483 / 1,483 raw sha256 일치** (불일치 0) |
| admin dist 대조 | **104 / 104 raw 일치** |
| api dist 대조 | raw 그대로 **134 / 192 일치**(경로·스탬프 무관 파일 전부) → 스탬프 2토큰(`version`·`buildTime`) + 빌드 경로 토큰(`/workspace/.tmp/d03_r5d/dart` → `/workspace/.tmp/d03_r4g/dart`) 정규화 후 **192 / 192 일치(최초 빌드 기준·최종 빌드 기준 모두)** · **경로 의존 파일 58개 재현**(`results/api-dist-path-dependent-files.txt`, 실제 출현 확인) |
| 결합 지문 | 재구성 정규화 결합 매니페스트(1,779줄·211,348 B) sha256 = **`b2e95fb7…`(최초 raw)** = **`5579b449…`(최종 raw)** — 기록값과 정확히 일치 |

- 정규화는 대조용 치환일 뿐 기록값을 바꾸지 않는다. 스탬프는 실제 산출물에서 코드 상수(`"20261229-1841"`·`"2026-12-29T18:41:55+09:00"`)로 들어간다(prefix `version=` 없음).
- build 로그의 EOF 빈 줄 경고 1건은 R4-G 보고서가 기록한 누적패치 입력의 기존 white-space 경고와 동일(내용 무관).

---

## 2. `EXT-R4-13` · `EXT-R4-16` — 등록 변이 127건 영향도 매트릭스 (`results/mutation-impact-matrix.{json,md}`, `scripts/build_mutation_impact_matrix.py`)

### 2.1 요약

| 구분 | 건수 |
|---|---:|
| 전체 등록(기존 105 + R4 신규 22) | **127** |
| R5-G 재실행 확정(RERUN_REQUIRED) | **122** |
| 동결·재설계 분리(FROZEN_REDESIGN_SEPARATE) | **3** (M1·M18·M7) |
| 제외(근거 확보, EXCLUDED_WITH_BASIS) | **2** (M228-12, M228-12S) |

| 영향 분류 (v8.35 §25.2) | 건수 | 내용 |
|---|---:|---|
| `DIRECT_R4` | 59 | 대상 파일이 R4 델타 11파일 — 기존 105 중 37(`table-event-attribution` 10 · `structured-align` 7 · `structured-context` 5 · `structured-assemble` 3 · `document-attribution` 1 · `routes/admin/shared.ts` 11) + R4 신규 22 |
| `DIRECT_R5_SCOPE` | 42 | 대상 파일이 R5 트랙 A 선언 범위 `parse/*` (M1·M18·M7 제외) — 트랙 A 패치 접촉 예정 + R4 사건 귀속 변경의 입력 경로 공유(선행 영향) |
| `UPSTREAM` | 11 | `service.ts` 8 · `attachment-inheritance.ts` 2 · `correction-comparison.ts` 1 (parse 산출물 소비) |
| `DOWNSTREAM` | 10 | `public.ts` 3 · `inspector-model.ts` 3 · `power-map-backfill.ts` 2 · `power-map-graph.ts` 1 · `renderers/index.ts` 1 |
| `UNAFFECTED_PROVEN` | 1 | M228-12 (`telegram.ts`) — R3-G·R4-G 바이트 동일, import `./format` 뿐(`format.ts` 동일), R5 선언범위 밖, 단위 계약 시험 |
| `NON_PRODUCT_TOOL` | 1 | M228-12S — R3-G 검수기 스크립트(`.tmp runner29/downstream_verifier_v228rc1.mjs`) 변이(제품 소스 아님) |
| `REDESIGN_REQUIRED` | 3 | M1·M18 (BASELINE_FAIL) · M7 (SURVIVED) |

- R4 델타 11파일은 R3-G·R4-G 소스 매니페스트 비교로도 확인: 공통 1,482 중 **값 변경 10파일** + 신규 1파일(`test/d03-r4a-attribution-zc.test.mjs`) = 11.
- v8.35 §25.2가 지적한 "최종 후보에서 기존 105건 미재실행" 공백은 **R5-G 재실행 범위 확정**(122건)으로 닫는다. 재실행 순서는 최종 소스 동결 후 단일 후보 1회 실행(v8.35 §30.5)을 전제한다.

### 2.2 R5-G 재실행 확정 목록 (`results/r5g-rerun-scope.json`)

| Tier | 건수 | 내용 |
|---|---:|---|
| Tier1 직접 R4 | 59 | `MUT-R4A-01..15`(15) · `R4B-MUT-01..07`(7) · 기존 delta 파일 대상 37 |
| Tier2 R5 선언범위(parse) | 42 | `M2·M3·M11·M12·M13·M14·M17` `M228-01..04,06..09R` `MRC-01..05,12` `MRC2-04` `P1D-MUT-01,07` `P2A-MUT-01..05,09` `P2C-MUT-02,05,06,07,09` `R1B-MUT-01..04` `AUTH-S-MUT-01` |
| Tier3 상류·하류 | 21 | `M228-10R·11R` `MRC-07·08·09·10·11` `MRC2-01·02·03·05·06` `P1D-MUT-03·04·05·06·08` `P2C-MUT-01·03·04·08` |
| 계 | **122** | 식별 ID 전체 목록은 `r5g-rerun-scope.json:rerunIds` |

- 제외 2건: `M228-12`(telegram.ts — 비영향 입증 근거 기재), `M228-12S`(검수기 도구 변이 — 제품 무영향).
- **갱신 규칙**: R5-A/B/C 패치는 현재 미산출(병렬 트랙). 이 매트릭스의 Tier2/3은 각 트랙 brief의 선언 범위(`parse/*`, `routes/admin/*`)로 계산했다. `scripts/build_mutation_impact_matrix.py`는 `downloads/d03-p2r5-*/*.patch`가 생기면 그 변경 파일 목록을 자동으로 읽어(`r5PatchFile`, `DIRECT_R5`) 재분류·재출력한다 — R5-G 착수 시 한 번 더 실행해 확정한다.

### 2.3 M1·M18·M7 동결본과 동등 시험 분리 (`results/m1-m18-m7-freeze-separation.json`)

| 동결 ID | 원 판정 | 정정 restoreOk | 변이 적용 | R3-G 관측 | 처리 |
|---|---|---|---|---:|---|
| `M1-FROZEN` | BASELINE_FAIL | `NOT_APPLICABLE` | false | 2,264,850,000,000 (기대 3,019,800,000,000) · et0 OTHER_EVENT | 동결 픽스처·기대 무수정 보존 · R5-G KILLED 집계 제외 |
| `M18-FROZEN` | BASELINE_FAIL | `NOT_APPLICABLE` | false | 1,000,000,000 (기대 2,000,000,000) · et4 OTHER_EVENT | 동일 |
| `M7-FROZEN` | SURVIVED | true | true | 4,000,000,000 불변 · 분기 미도달 | 동일 |

- 동등 시험 ID(v8.35 §21.1 권고, **트랙 A 산출 대기 — 제안 단계**): `M1-CURRENT/OTHER/MUT`, `M18-CURRENT/REVERSED/REMARK`, `M7-REACH/DUP/POS` (9개). 규칙: 기존 기대 변경 PASS 금지 · 별도 ID · 정상 기준선 성공 필수 · 담당 분기 도달 증거 · 변이 전후 업무 결과 비교 · 소스/대상 원복 구분.
- **G21-H(원래 방어 검출 능력 복원)는 동등 시험이 실제 KILLED를 내기 전까지 미완료**로 유지한다.

---

## 3. `EXT-R4-14` — DB54 변경 시그니처 2건 업무 영향 비교표 (`results/db54-changed-signature-impact.json`)

기준: `results/db54-failure-signatures-vs-r3g.json` (same-name 52/52 · same 50 · changed 2 · new 0 · resolved 0) + R3-G·R4-G `db54-final` TAP 로그 원문 블록.

| | ① `test/admin-power-map-api.test.mjs` — 「세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다」 | ② `test/admin-reports-api.test.mjs` — 「원문 대조 추출값 정정은 이전·수정값과 사유를 기록하고 세력지도 중복 자료에도 반영된다」 |
|---|---|---|
| R3-G (최초 실행) | `assert.ok(edge)` falsy (operator `==`) — **관계 자체가 조회되지 않음(모드 A)** | HTTP **200** 후 `deepStrictEqual` 불일치 — `lowestAdjustmentPrice: null` 추가 |
| R4-G | `strictEqual '유상증자 대량 근거 100' !== '유상증자 대량 근거 501'` — **모드 B** | HTTP **400** `400 !== 200` (strictEqual) — 응답 본문 실측: `{"error":"업무 신원 기반 배열 병합 불가(AMBIGUOUS_EXISTING_ITEM): 세력지도 사본(dart_power_map_disclosures): recipientDetails: 편집 기준선에 없던 항목(name:테스트인수인)이 저장 원본에 이미 있어 신규 항목인지 변경인지 확정할 수 없습니다","amountStatusIssues":[]}` |
| 두 시점 파일 집계 | 36 tests · 8 PASS · 28 FAIL (동일) | 5 tests · 2 PASS · 3 FAIL (동일) |
| 원인 | R4 변경과 무관한 기존 **비결정 실패 모드**. R3-G 보고서·R4-C가 이미 모드 A(최초)↔모드 B(repeat, `3c813bee…`) 두 가지를 기록 | **R4-B 신원 기반 사본 병합(`mergeIdentifiedArray`, W-05/W-06)** — 구 클라이언트 경로(`previousVersion` 없음)에서 보고서에 없던 `recipientDetails` 행을 추가할 때 세력지도 사본에 같은 이름 행이 이미 있으면 400으로 거부. R3-G까지는 이름 사전 병합으로 200 반환 |
| 업무 의미 | **업무 동작 변경 없음** — `EXT-R4-15`(OPEN)로 추적 | **업무 동작 변경 후보 ≥1건** — 승인된 R4-B 계약의 의도된 거부일 수 있으나 legacy 호환 경계는 `EXT-R4-09`(MAJOR, R5-B 검토·교정 대상) |
| 분류 | `KNOWN_NONDETERMINISTIC_MODE_REPEAT` | `CHANGED_BUSINESS_BEHAVIOR_CANDIDATE` |
| 증거 수준 | 양 시점 실제 TAP 로그 블록 | 양 시점 TAP 블록 + R4-G 실 HTTP 응답 본문(`results/probe-admin-reports/response-body.txt`) |

**v8.35 권고 지표 분해**

| 지표 | 값 |
|---|---|
| `newFailingTestNames` | 0 |
| `changedFailureSignatures` | 2 |
| `knownNondeterministicModes` | 1 |
| `changedBusinessBehavior` | 최소 1건 (② 200 → 400) |
| `businessCompatibilityReviewed` | **미확정** — `EXT-R4-09`/R5-B |

→ G23의 PASS 조건 "신규 실패 시험명 0건"은 충족하지만 **"신규 업무 동작 변경 0건"과 동일한 주장이 아니다.**

---

## 4. `EXT-R4-15` — 세력지도 대량 응답 누락·대표 근거 비결정성 OPEN 추적표 (`results/open-tracker-ext-r4-15.json`)

| 항목 | 내용 |
|---|---|
| 상태 | **OPEN** (v8.35 §23.2: MAJOR 위험 · 기존 `EXT-R3-13` 재분류 권고) |
| 모드 A | 관계 자체가 조회되지 않음 (`assert.ok(edge)` 실패) — R3-G 최초 실행 |
| 모드 B | 관계는 존재하나 대표 근거 제목이 기대와 다름 (100 vs 501) — R3-G repeat(`3c813bee…`)·R4-G |
| 관측 이력 | R3-G 최초(A, `5fd1dcdb…`) → R3-G repeat(B, `3c813bee…`) → R4-G(B) — 3회 기록 |
| 미확정 | 두 모드의 근본 원인 · 단순 MINOR 표시 오류로 확정하지 않음 · 업무 영향(관계 누락이 실제 소비자에게 도달하는지) |
| 조사 8항목(등록) | 동일 fixture·후보·DB 초기화 조건 반복 실행 / 명시적 정렬 유무 / 캐시·만료 / 조회 LIMIT·페이지 구성 / 대표 근거 선택 기준 / DB 저장 행 수 vs API 반환 행 수 / 백그라운드 파생 완료 시점 / 실제 기준시각·시간 의존 |
| 금지 해법 | 정렬을 임의로 추가해 기대 숫자 501만 맞추지 않는다 (업무 의미 확정 전) |
| 다음 확인 | R5-G DB54 재실행에서 동일 시험의 실패 시그니처 계속 추적 · R5-B가 power-map 응답을 수정하면 재검토 |

---

## 5. `EXT-R4-17` — 변이 기준선·원복·최종 빌드 지문 연결 계약 (`results/fingerprint-linkage-contract.json`)

### 5.1 연결표 6시점

| 시점 | 지문 / 값 | 생성 계약 |
|---|---|---|
| 1. 최초 빌드 (08:28:40) | 결합 raw `b2e95fb7…` · api dist `a9c2026a…` · 소스 `6f548b1a…` · admin `c1dc047f…` | 공식 `sha256␠␠path` 64hex+2sp, 전체 줄 바이트 정렬, 무치환 |
| 2. 변이 시작 직전 기준선 (R4-A runner baseline) | `distFileCount 192` · `distManifestSha256 8b1ba61c…` · sourceHashes `attr 920c7ce1… / doc 9aaa7e62… / align cf766afb…` | `run_r4a_mutations.py snapshot_dist`: 파일별 `\d{8}-\d{4}→BUILDVER`, ISO+09:00→`BUILDTIME` 후 sha256 → `path:normalizedSha\n` 정렬 join sha256 (**colon-format, 스탬프 정규화**) |
| 3. 변이 실행 후 | R4-A 15/15 KILLED (testExitCode 1, failedTests 기록) · R4-B 7/7 KILLED (killedBy·run) | 변이별 mutatedSourceSha256·빌드·시험 |
| 4. 변이 원복 직후 | R4-A `sourceRestored true · distRestored true · distFileCount 192 · distManifestSha256 8b1ba61c…` · R4-B `sourceMatchesBaseline true`·W 16/16 81/81 | 의미: **restored snapshot == baseline snapshot** (같은 루트 `/workspace/.tmp/d03_r4g/dart`, 같은 정규화 계약) |
| 5. 최종 클린 빌드 (09:10:19) | 결합 raw `5579b449…` · api dist `38b7ccf7…` · 소스 `6f548b1a…` · admin `c1dc047f…` | 공식 매니페스트, 무치환 |
| 6. 정규화 | 결합 `b2e95fb7…` (= 최초 raw) | 스탬프 2토큰만 치환, 경로 무치환 |

### 5.2 세 값이 다른 이유 — 독립 재구성으로 실측 확인

- **`8b1ba61c…` 재현 성공**: R5-D의 독립 재구성 api dist(192파일, 경로 토큰을 `/workspace/.tmp/d03_r4g/dart`로 맞춤)에 R4-A runner와 같은 정규화(`BUILDVER`/`BUILDTIME`)를 적용한 colon-format 해시 = **`8b1ba61ccb745d281391c40d8e49ad60e49c5e8cda0a4eef5fb6e7f715f125f3`** — 기록값과 정확히 일치.
  → `8b1ba61c…`는 **R4-G 소스 트리(dist)의 지문**이며 원복 실패가 아니다.
- **sourceHashes 전건 재현**: R4-A restore `attr/doc/align` 3개, R4-B baseline·finalRestored `shared/reports/power-map/detail` 4개 모두 독립 재구성 트리 파일 sha256과 일치.
- **공식 매니페스트와 다른 값인 이유**: (a) 직렬화가 `sha  path`가 아니라 `path:normalizedSha\n`(colon) (b) 스탬프 정규화 후 해시 (c) 경로 토큰은 참조 루트로 맞춰야 재현(path-dependent 58파일) — 즉 **같은 파일 집합의 다른 지문 계층**이다.

### 5.3 계약 규칙 L1~L7

| ID | 규칙 |
|---|---|
| L1 | 모든 dist 지문은 직렬화 형식·정규화 토큰 집합·빌드 루트·파일 수를 함께 기록한다. |
| L2 | `restore`/`distRestored` = "원복 직후 스냅샷 == 변이 직전 baseline 스냅샷"(동일 생성 계약). 최종 클린 빌드·최초 빌드 raw 지문과의 동등성 주장이 아니다. |
| L3 | api dist 58파일은 절대경로 토큰 포함 → 경로가 다르면 raw 비교 금지. 타 경로 비교는 PATH+STAMP 정규화(참조 루트로 치환) 후에만. |
| L4 | 최종 클린 빌드 비교는 같은 루트·커밋 스탬프 문맥이면 raw, 아니면 STAMP 정규화(같은 경로) 또는 PATH+STAMP 정규화. |
| L5 | R4-A `distManifestSha256`(8b1ba61c…)은 "colon-format, stamp-normalized" 지문으로 표기 — 공식 manifest sha(`a9c2026a…`/`38b7ccf7…`)와 같은 이름으로 부르지 않는다. |
| L6 | 소스 단위 지문은 raw sha256(경로 독립). 변이 전후 `sourceHashes`/`mutatedSourceSha256`/`restoredSourceSha256`을 같은 키 체계로 기록. |
| L7 | 최종 후보 빌드 지문은 3계층 이름(M03)으로만 인용한다. |

---

## 6. `EXT-R4-M01` ~ `M05`

### 6.1 `M01` — 과거 G21 vs 현재 G21 명칭 구분표 (`results/gate-g21-naming-map.json`)

| ID | 산출 회차 | 이름 | 객체 | 판정 | 혼동 없는 표기 |
|---|---|---|---|---|---|
| **G21** | R3-G (과거) | mutation lineage 105 (88 old + 17 R3) | 변이 게이트 | PASS | `R3G/MUT-LINEAGE-105 (구 G21)` · 하위 `G21-A~H` |
| G22 | R3-G | DB54 failure-signature 3-baseline | DB54 3자 비교 | PASS | `R3G/DB54-SIG-3WAY (구 G22)` |
| G19 | R3-G | Chromium admin e2e | Chromium | PASS | `R3G/CHROMIUM (구 G19)` |
| **G21** | R4-G (현재) | Chromium admin E2E | Chromium 관리자 E2E | PASS | `R4G/CHROMIUM-ADMIN-E2E (현재 G21)` |
| G22 | R4-G | mutations on final single tree (full re-run) | R4 신규 변이 22건 | PASS | `R4G/MUT-R4-22 (현재 G22)` |
| G23 | R4-G | DB54 failure signature vs R3-G baseline | DB54 시그니처 비교 | PASS | `R4G/DB54-SIG-VS-R3G (현재 G23)` |

- R3-G G21의 하위 게이트 `G21-A~H`(R4-C 분해: A 등록 105 PASS · B 103/105 · C 102/103 · D 103/103+N/A 2 · E 17/17 · F 3건 공개 · G R4-C 보완 · H **미완료**).
- 규칙: "G21" 단독 표기 금지 — 회차+객체명으로 쓴다. R5-G 매트릭스는 새 G 번호를 재사용하지 않고 객체명을 병기한다.

### 6.2 `M02` — `--test-force-exit` 누락 방지 시험 등록 목록 검사 (`scripts/check_force_exit_registry.py` · `results/force-exit-registry-check.json`)

R4-G 로그·재구성 트리로 자체 검증한 결과: `ok: true`.

| 검사 | 결과 |
|---|---|
| C1 그룹별 TAP 계획 `1..N` == 파싱 결과 수 == `# tests` == summary | 4그룹 전부 일치 (297 / 476 / 369 / 275) |
| C2 합계 == summary totals | **1,417 tests · 1,356 PASS · 59 FAIL · 2 SKIP** 일치 |
| C3 등록 시험 파일 수(meta 53+52+52+52) == 트리 `test/*.test.mjs` | **209 == 209** ✔ |
| C4 최상위 `await import(` 보유 시험 파일(force-exit 취약) | 91파일 (예: `seq8500-improvements.test.mjs`) |
| C5 취약 파일의 `test("…")` 선언 이름 전부 로그에 존재 | `seq8500` 선언 19 / 19 로그 확인 ✔ · 파일 로드 실패(파일 수준 `not ok`, 예: DATABASE_URL 미설정 48파일)는 누락이 아닌 `fileLoadFailed`로 구분 |
| C6 force-exit 비교 로그 | 최종 275 vs force-exit 270 → **누락 5 탐지**(`seq8500` 뒤쪽 5개: 다회차 신고서 자금사용… / 다회차 전환가액 동시 조정… / 자금조달금액 표… / 전환권 없는 공모 회사채… / 주식만 모집하는 지분증권…) |

→ R5-G 전체 node 시험에서 `--test-force-exit` 사용 0을 전제로, 이 스크립트를 `--logs/--tree/--summary` 인자로 그대로 재사용한다(위반 시 `declared tests missing from logs` FAIL).

### 6.3 `M03` — 3단계 지문 명칭 (`results/fingerprint-three-level-naming.json`)

| 계층 | 이름 | 정의 | R4-G 값 |
|---|---|---|---|
| 1 | **raw** (무치환) | 빌드 bytes 그대로 `sha256␠␠path` 결합 매니페스트 sha256 | 최초 `b2e95fb7…` · 최종 `5579b449…` (api `a9c2026a…`/`38b7ccf7…`) |
| 2 | **스탬프 정규화** (`STAMP_NORMALIZED`) | `app.mjs`·`index.mjs`·`routes/health.mjs`의 `version`·`buildTime` 2토큰만 치환 | `b2e95fb7…` (= 최초 raw) — **같은 경로 문맥에서만 재현, '환경 독립' 아님**(경로 의존 58파일) |
| 3 | **경로 정규화** (`PATH_AND_STAMP_NORMALIZED`) | 58파일의 절대 빌드 경로 토큰을 참조 루트로 치환 + 스탬프 2토큰 치환 | 독립 재구성(다른 루트·다른 시각)에서 `b2e95fb7…`(최초)·`5579b449…`(최종) 재현 ✔ |

- R4-A colon 스냅샷 지문 `8b1ba61c…`는 계층 2(스탬프 정규화, colon-format)로 분류한다.
- 규칙: 지문 인용 시 계층 이름을 붙인다. "정규화" 단독 표기 금지.

### 6.4 `M04` — 범위 밖

관리자 화면 문구(실제 저장 스냅샷 vs 추정 근거)는 **R5-C 소관**이다. R5-D는 추적 대상으로만 기록.

### 6.5 `M05` — 정리 직전 vs 실행 중 최대 자원 구분 (`results/resource-peak-vs-precleanup.json`)

| 지표 | 값 | 성격 |
|---|---:|---|
| R4-G 정리 직전 임시 루트 실측 (`preCleanupTotalBytes`, 09:12:08) | **974,537,712 B** (0.908 GiB) | 1회 스냅샷(parts: dart 669,350,978 · pgsetup 104,464,161 · pgdata 97,143,951 · verify 82,300,925 · results 12,020,367 · run 7,164,209 …) |
| R4-G 실행 중 관측 표본 합(pgdata+sysroot+tree) 최대 | **875,182,300 B** (after-batch-db54-final) · 그 다음 858,126,645 B | **표본 2개(비연속)** — 연속 피크 아님 |
| MemAvailable 최소 표본 | 2,904,330,240 B (총 4,120,363,008 B) | 표본 |
| 과거 정리 직전 실측 | R3-G 1,104,902,778 B · R4-C 1,413,304,092 B · R4-G 974,537,712 B | v8.35 §27.2 |
| 1 GiB 대비 | R3-G +31,160,954 B · R4-C +339,562,268 B | 상한 적용 대상 미확정 |
| R5-D 자체 임시 트리(참고, 완료 후 삭제) | 665,636,102 B · 43,303파일 (node_modules 복사본 포함) | R4-G와 기준 다름(참고용) |

- 1 GiB 상한이 PGDATA / PostgreSQL 바이너리+임시 DB / 제품 복제본 포함 임시 루트 / 동시 실행 전체 트랙 합계 중 어디인지는 **미확정(승인 사항)** — 승인 위반 단정 금지, 운영 자원 정책 미결 유지.
- 명칭 규칙: `정리 직전 임시 루트 실측`(preCleanupTotalBytes)과 `실행 중 관측 표본 최대(비연속)`(duringRunSampleMaxSumBytes)를 구분한다. "최대 사용량"이라 쓸 수 있는 것은 연속 계측 증거가 있을 때만.

---

## 7. 산출물 · 무결성

- 폴더: `/workspace/downloads/d03-p2r5-d-evidence-lineage-20261229/`
  - `00-R5D-EVIDENCE-REPORT.md` (이 문서)
  - `results/` — `verify-r4-package.json` · `verify-fingerprint-manifests.json` · `fingerprint-manifest-records.json` · `reconstruction-compare.json` · `observed-build-stamp.json` · `api-dist-path-dependent-files.txt` · `mutation-impact-matrix.json/.md` · `r5g-rerun-scope.json` · `m1-m18-m7-freeze-separation.json` · `db54-changed-signature-impact.json` · `open-tracker-ext-r4-15.json` · `fingerprint-linkage-contract.json` · `fingerprint-three-level-naming.json` · `gate-g21-naming-map.json` · `force-exit-registry-check.json` · `resource-peak-vs-precleanup.json` · `r5d-own-temp-tree.json` · `boundary-check.json`
  - `scripts/` — `verify_r4_package.py` · `verify_fingerprint_manifests.py` · `reconstruct_r4g_tree.sh` · `compare_reconstruction.py` · `build_mutation_impact_matrix.py` · `build_fingerprint_linkage.py` · `build_db54_open_gate_m05.py` · `check_force_exit_registry.py`
  - `logs/` — 명령·결과 로그
  - `SHA256SUMS.txt` — 자기 제외 비순환 (모든 산출 파일). **44항목 · `sha256sum -c` 44/44 OK · 실패 0**
- 경계 확인(`results/boundary-check.json`): `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status 동일(미추적 `BLOCKED.md`·`reports/`는 작업 전부터 존재), R4 5폴더 체크섬 목록 sha256 작업 후 동일(재검증 601/596/21,748,810 OK), 임시 트리 삭제, 외부 쓰기 0, PG 미기동.

## 8. 미확인 · 한계

- R5-A/B/C 패치는 아직 없다 → 매트릭스 Tier2/3은 선언 범위 기준. 패치 생성 후 `build_mutation_impact_matrix.py` 재실행으로 확정한다.
- M1·M18·M7 동등 시험(9개 제안 ID)은 아직 설계 전 — `PROPOSED_TRACK_A` 상태.
- `EXT-R4-15` 원인 미확인(OPEN 유지). `EXT-R4-09`(legacy 400) 업무 호환성 판정은 R5-B 검토 전 미확정.
- R5-D의 독립 재구성은 제품 소스·빌드·지문 재현이지, PG 실행·업무 의미 검증·운영 환경 무변경 증명이 아니다.
- 이 문서·JSON은 승인·합격 판정이 아니다(`approval_issued: false`). HK 단독 승인.
