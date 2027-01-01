# D-03 P2-R4 최종 감사 요청서 — 외부 독립 기술감사 v8.35

- **case_id**: `D03-P2R4-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R3-FINAL-AUDIT-001` · `parent_d03_commit: 56b2413e37a17a4b90c1b0f13a533f5b818ae864` (v8.34 감사 대상 패키지)
- **작성**: 2026-12-29 (Asia/Seoul)
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.35`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r4-audit-pack-20261229/`
- **IAAS 격리**: 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(`iaas_isolated: true`).
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **598파일**)가 **같은 단일 커밋**에 추가됩니다. 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r4-audit-pack-20261229/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r4-audit-pack-20261229/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(raw/정규화), 기준선, v8.34 지적 해소 매핑, 승인 상태, 투명 고지.
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **38 / 193 / 18 / 345**)
4. **감사 팩 자체 체크섬**: `d03-p2r4-audit-pack-20261229/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환).

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 빌드)** | **`b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7`** |
| **최종 단일 지문 (raw, 클린 재빌드)** | **`5579b449203b4d2a6e3c85d2b642ec34119118a890064d64727d1c7f6a8623fb`** |
| **최종 단일 지문 (정규화, 스탬프 2토큰)** | **`b2e95fb7c8f7d42bd80b9140dd9e32b489f50a00f76c9191b7e9b521cfc193a7`** — = 최초 빌드 raw와 일치 |
| 지문 정의 | `results/final-single-fingerprint-{first,final,normalized}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,483 + api dist 192 + admin dist 104 = **1,779줄**의 정렬된 `sha256  path` 목록 (211,348 B) |
| raw ↔ 정규화 차이 | raw 최초 `b2e95fb7…` ↔ raw 클린 재빌드 `5579b449…`의 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 정규화 후 **192/192 파일 일치**, 결합 정규화 = 최초 빌드 raw. 최초·재빌드 모두 `commit=f0fb8a4` |
| 소스 트리 지문 (1,483파일) | **`6f548b1a9d31be1450adbf9759d0208437cd77d189f845b6d5ebba11805bb5c1`** (`results/source-files-final.sha256`, 179,492 B) |
| api dist 지문 (192파일) | 최초 빌드 raw `a9c2026a50255d3f544b02c5da7177079c05ee676676f82ea7e0287d6eb7c56c` · 클린 재빌드 raw **`38b7ccf7bb19b7b0bc327dcf1003d3c8929c8f547054b288867d5f9d281072c2`** (`results/api-dist-files-final.sha256`, 19,140 B) — R3-G 190파일 + R4-A가 노출한 `structured-align.mjs`/`.map` 2파일 |
| admin dist 지문 (104파일) | **`c1dc047fc09e03b46dd4f2b6164c6628ba832c5b0c82c2cfefdd5b658f631a7d`** (`results/admin-dist-files-final.sha256`, 9,844 B) — R3-G 값과 동일 |
| **최종 누적 패치 (HEAD → 최종 R4-G)** | `d03-p2r4-g-final-integrated-20261229/cumulative-r4-from-head.patch` — **88파일** · 1,581,743 B · **`91e1613eb8786f1010fe2878ce71c0a69363c34608b1cad2108d8af36eb88c04`** |
| R3-G 기준 델타 패치 (R3-G → 최종 R4-G) | `d03-p2r4-g-final-integrated-20261229/r4-delta-from-r3g.patch` — **11파일** · 149,260 B · **`28960772716b230b6336eadb5a624e28a27d46cc760401e5e651dbb7857308be`** |
| R4-A 단독 패치 (R3-G → R4-A) | `d03-p2r4-a-attribution-zc-20261229/r4a-from-r3g.patch` — 7파일 · 94,545 B · `5ccbda7470f39d37afba2d25de4f7d144c7bc8cc8ae6882d403dffe7d2c39e90` |
| R4-B 단독 패치 (R3-G → R4-B) | `d03-p2r4-b-admin-array-w-20261229/r4b-from-r3g.patch` — 4파일 · 54,715 B · `3af82ef0ff14236cf3d184a8e3b66440b86db9f98c5bb61a10c40b32f4b659d0` |
| 입력 R3-G 누적 패치 (HEAD → R3-G) | `d03-p2r3-g-final-integrated-20261229/cumulative-r3-from-head.patch` — 87파일 · 1,481,114 B · `44122405f787fe047396cfcc0c7deb81c43d5f7debc6f1c233fdad625384364e` (R3 게시물 `56b2413e…`의 동결 입력, 무수정) |
| 제품 기준선 (읽기 전용) | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `5579b449…`이어야 합니다. 최초 빌드 매니페스트(`…-first.manifest.sha256`)와 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `b2e95fb7…` (= 최초 빌드 raw). 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,779줄이며 `manifest-contract-check.json` **allPass true · errors []**입니다(줄 수·바이트·정렬·재구성 일치 확인).

**패치 적용 확인(보고서 기록)**: `cumulative-r4-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` OK → 적용 후 추적 파일 내용 diff 0. `r4-delta-from-r3g.patch`는 R3-G 아카이브에서 같은 방식으로 diff 0. 통합 순서는 HEAD(1,440) → R3-G 누적(87) → R4-A(7) → R4-B(4), 텍스트 충돌 0 · 수동 병합 0 · R4-A↔R4-B 겹침 0. 최종 추적 **1,483파일**, HEAD 대비 변경 **88파일**.

---

## 2. 4폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | 판정 |
|---:|---|---|---:|---:|---|
| 1 | `d03-p2r4-a-attribution-zc-20261229` | **R4-A** — 사건 귀속(EventRelation)·절 경계·정정 후 물리 열·가격 scope 교정 (`ZC-01~18`) | 39 | 1,054,956 | PASS |
| 2 | `d03-p2r4-b-admin-array-w-20261229` | **R4-B** — 관리자 객체 배열 신원 병합·이력 의미 분리 (`W-01~16`) | 194 | 5,988,299 | PASS |
| 3 | `d03-p2r4-c-evidence-addendum-20261229` | **R4-C** — 증거 정합성 정정 부록 (`EXT-R3-10/11/12/01/M01~M05`) | 19 | 338,279 | COMPLETED |
| 4 | `d03-p2r4-g-final-integrated-20261229` | **R4-G** — 최종 단일 지문 통합 + 실 PG18.7 DB54 · 변이 22건 전수 재실행 · `FINAL-GATE-MATRIX.json` G01~G24 | 346 | 14,367,276 | COMPLETED |
| | **증거 4폴더 합계** | | **598** | **21,748,810** | |

각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-*-REPORT.md` / `00-R4C-EVIDENCE-ADDENDUM.md`)에 있습니다.

### R4-A — `d03-p2r4-a-attribution-zc-20261229/` (`00-R4A-REPORT.md`)
- 대응 지적: `v8.34` **`EXT-R3-02` (BLOCKER)** · **`EXT-R3-03` (BLOCKER)** · **`EXT-R3-04` (MAJOR)** · **`EXT-R3-05` (MAJOR)** 및 §26.1 권고 반례 `ZC-01~18`
- 패치 전 재현(R3-G 기준선): **2 PASS / 16 FAIL** — 양성 대조군 `ZC-10`·`ZC-18`만 PASS (`results/pre-fix-repro.json`).
- 구조 교정 `r4a-from-r3g.patch` (7파일 = 소스 5 + `build.mjs` 엔트리 2줄 + 신규 시험 1 · 94,545 B · `5ccbda74…`):
  - **EventRelation (EXT-R3-02)**: `SAME_EVENT_PROVEN | DIFFERENT_EVENT_PROVEN | COMPATIBLE_BUT_UNPROVEN | INSUFFICIENT_EVIDENCE` + `compareEventIdentity` 대칭 비교. `SAME_EVENT_PROVEN` 쌍으로만 클러스터, 내부 `DIFFERENT_EVENT_PROVEN` 한 쌍이면 클러스터 무효(`contradiction-inside-event-group`, ZC-01·02·03·14), 비완전 연결 교량 무효(`unproven-bridge-member`), 가격 전용 표는 정체성 앵커 클러스터 하나에만 가격 후보로 결합(`price-candidate-of-anchored-event`, ZC-04 차단·PR-Conflict 유지), 앵커 없는 가격 전용 두 표는 결합 금지, 클러스터 2개 이상이면 어느 표도 확정 안 함.
  - **절 제목 경계·C1 분리 (EXT-R3-03)**: `sectionHeadingOf`로 `3. 정정사항` 상위·하위 절과 닫는 동등·상위 절 제목을 읽어 정정사항 절 종료 판정(40줄 거리 휴리스틱 제거 — ZC-11·12 동일), C1 직접 연결은 `CURRENT_EVENT`이되 unknown 증권 역할은 `maySupplyFinancialFields=false`(`financial-field-authority-unproven-security-role`, ZC-13), C1도 사건 충돌 검사 우회 금지(ZC-14), `isOwnCorrectedTitleSpan`은 표제 바로 뒤 8줄 안 정정사항 절 제목이 있을 때만 인용 해제(ZC-15).
  - **typed 사건 사실 (EXT-R3-04)**: `TypedEventFact {fieldRole, unit, currency, revisionSide, kind, value, cellRef}` — 머리글 `정정 전/후` 물리 열로 값 결정(좌우 반전 허용 ZC-07), 비고/참고/주석/사유 열 제외(ZC-08), typed key=`fieldRole|unit|currency`(ZC-05·06), 같은 라벨 다중 값 잔여 충돌 확인(ZC-09). 날짜·회차·주식수·조달금액은 정체성, 발행가·모집가·공모가·가액·가격·단가·주가는 가격류(동일성 입증에 사용 안 함).
  - **금융 필드 scope 분리 (EXT-R3-05)**: `buildScopedHtml` 통합, `buildCurrentScopeHtml` 줄 재매핑 안전화(ZC-16), `buildFinancialScopeHtml/Text` 신설, `alignIssuePriceWithFunding` 현재 구역 인자 필수화(fail-closed, ZC-17), `build.mjs`에 `structured-align.ts` 엔트리 2줄 노출(로직 변경 0).
- 사후: **ZC-01~18 18/18 PASS** · 지정 회귀 ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · 렌더 골든 14/14 diff 0 · 실공시 골든63 **changedDocs 0 · changedFields 0** · `parser-root-cause` 17/17 · 전체 `node --test` **1,417 tests · 1,356 PASS · 59 FAIL · 2 SKIP**(실패 이름 집합 R3-G와 diff 0, 신규 실패 0) · 신규 변이 **15/15 KILLED**(원복 확인).
- 한계(보고): `structured.newShares`/`fundingAmount` 리더가 정정 열 반전·비고 열 표에서 다른 값을 쓰는 기존 동작은 범위 밖 관찰로 남김. 실 PG18.7·HTTP·Chromium 게이트는 R4-G 통합 실측으로 위임.

### R4-B — `d03-p2r4-b-admin-array-w-20261229/` (`00-R4B-REPORT.md`)
- 대응 지적: `v8.34` **`EXT-R3-06` (BLOCKER)** · **`EXT-R3-07` (MAJOR)** · **`EXT-R3-08` (MAJOR)** · **`EXT-R3-09` (MAJOR)**
- 패치 `r4b-from-r3g.patch` (4파일 = `routes/admin/{shared,reports,power-map}.ts` + `dart-admin/src/pages/reports/detail.tsx` · 54,715 B · `3af82ef0…`). `parse/*` 0건 수정, `EXT-R1-06` 분리 패치 미혼합.
- 패치 전(R3-G): **5/16 케이스 · 49/81 단언 PASS** (`W-01~14` 중 4/14 PASS) → 패치 후: **16/16 케이스 · 81/81 단언 PASS** (`W-01~14` 14/14 + 추가 W-15·W-16).
  - **EXT-R3-06**: `applyIntentionalExtractionChanges`의 index 위치 병합을 **업무 신원 기반 `mergeIdentifiedArray`**로 교체 — 배열별 신원 규칙(recipientDetails `allocationRowKey`→압축 이름, amountCandidates, outstandingBonds `round`/`name`, useOfFundsItems `purpose`, tranches `round`/`label`, conversionExercise `round`+`bondKind`, mergerAdjustment `round`, treasury buyers `name`, executives `name`+`role`, corporateOwners 복합키). 신규 항목 상속 0(W-02), 순서 교환 소유자 교환 0(W-01), 삭제·추가·숨김 꼬리 보존(W-03·04·07), 같은 이름·다른 물리 키 분리(W-05), 정본/사본 순서 불일치 흡수(W-06), 신원 미해결 객체 배열 **명시적 400**(W-15). 기준선↔초안↔저장 원본 연결 실패는 `MISSING_STORED_ITEM`·`AMBIGUOUS_EXISTING_ITEM`·`DUPLICATE_ARRAY_IDENTITY`·`UNRESOLVED_ARRAY_IDENTITY` → 400.
  - **EXT-R3-08**: `resolveCorrectionDisplayBaseline`이 표시 기준선이 실제 저장 버전의 편집 시작점인지 검증(reports=표시 투영, power-map=저장 원본, `marketCapRatio`만 시점 의존 예외) → 불일치 **409**(W-08). 사본 `recipientDetails` 병합도 신원 기반.
  - **EXT-R3-07**: 이력 응답에 `beforeStored`·`submittedDraft`·`afterStored`·`afterStoredBasis` 분리 필드 추가(기존 `previousExtracted`·`correctedExtracted` 계약 유지). 복원은 `restoreCorrectionId`로 서버가 그 정정 직후의 실제 저장 스냅샷(`afterStored`)을 체인에서 확정 → 표시 null 확정 승격 0(W-12), 파생 비율 역유입 0(W-11), 이력 1건 추가.
  - **EXT-R3-09**: 저장 `investmentRatio` 자동 재산출·삭제 금지, 표시 비율은 렌더러가 `investmentAmount ÷ fundingAmount × 100`으로 재계산하는 계약 확인(W-13: 2.0B→2.3B 후 `전체 조달규모의 87.0%`).
- 회귀: `unit-admin` **358/358** · `r3b_verify` 22/22·104/104 · `r2b_verify` 26/26·111/111 · `F6` 51/51 · `F1` 76/76 · Chromium r3b 15/15 · 신규 r4b 20/20 · tsc ×4 exit 0 · 빌드 190/104.
- 변이: 신규 **7/7 KILLED**(`R4B-MUT-01~07`) · 전건 원복 · 최종 원복 후 W 16/16 재확인.

### R4-C — `d03-p2r4-c-evidence-addendum-20261229/` (`00-R4C-EVIDENCE-ADDENDUM.md`)
- 대상: v8.34에서 지적된 **제품 코드 변경 없이 가능한 증거 정합성 보완 항목**.
- `EXT-R3-10`: R3-G 동결 증거 전수 재감사(어디에 있고 어디에 없는지 공개) — **M1·M18은 runner29 실행 대상에 들어간 적이 없음**(실행 27/32, 미실행 5 = M1·M18·M228-09/10/11, 후자는 extra20 R 변종), `mutation-lineage-105-summary.json`의 `logs/mut-runner29.log (BASELINE FAIL M1/M18)` 참조는 **부정확**함을 명시. v2.2.5 `fixtures.mjs` sha256 `46adc6af…` 고정, R3-G 재구성 트리에서 M1/M18/M7 probe 재실행 원문(stdout/stderr·구조화 JSON·귀속 결정 전체 JSON) 보존, 공식 runner29 `--ids=M1,M18` 재실행으로 `BASELINE FAIL M1 false / M18 false / BASELINE_FAILURES M1,M18`(exit 5) 원문 확보, `M1-FROZEN`·`M18-FROZEN`·`M7-FROZEN` 보존 레코드, `restoreOk` 정의(`BASELINE_FAIL`은 `NOT_APPLICABLE`) 정정.
- `EXT-R3-11`: G21-A~H 8분할 — G21-G(① 원본 증거 연결) **R4-C 보완(외부 재확인 대기)**, **G21-H(원래 방어 검증 능력 복원) 미완료(NOT_COMPLETED)**.
- `EXT-R3-12`: `db54-failure-signatures-3way.json` 직접 파싱·재계산 → R3-G vs R1-G **52/52 동일**(신규 0·해소 0), vs R2-C 후보 51/52(변경 1), vs HEAD 51/52(변경 1·해소 1), R3-G repeat(같은 시험의 다른 실패 모드) 분리 기록.
- `EXT-R3-01`: `docs/fingerprint-manifest-contract.md` 계약 명세 + `scripts/verify_manifest_sha256.py` + 1,776파일 독립 재구성 실측 — final `d9f8c128…`·first/normalized `77e43408…` 재현, 1,776/1,776 일치. 552파일 자체 재측정 548/548 OK.
- `EXT-R3-M01`: 깨끗한 R2-G 아카이브에 `r3-delta-from-r2g.patch` 직접 적용 → `diff -rq` 0줄·rc 0.
- `EXT-R3-M02`: T3 명칭 분리·후보 바인딩 표(legacy 비교기 호환 false·legacy 재현 false).
- `EXT-R3-M03`: 임시 자원 상한 vs 실측 — R3-G 정리 직전 1,104,902,778 B(1 GiB 초과 31,160,954 B·2.90%), 연속 피크 미계측 명시, 상한 적용 대상은 미확정(정책 OPEN).
- `EXT-R3-M04`: 549+3=552 · 548항목+자기제외 4=552 표현 정리.
- `EXT-R3-M05`: `restoreOk` 정의·분할 로그 종료 상태·부분 실행 시 dist 미재빌드 실측.

### R4-G — `d03-p2r4-g-final-integrated-20261229/` (`00-R4G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`)
- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) → R3-G 누적패치 87 → R4-A 7 → R4-B 4. 전 단계 `git apply --check` rc 0, **텍스트 충돌 0 · 수동 병합 0**. 제품 HEAD 대비 유일 변경 **88파일**(R3 87 ∪ R4-A/B), 신규 1파일 `artifacts/api-server/test/d03-r4a-attribution-zc.test.mjs`, 최종 추적 **1,483파일**.
- 최종 지문: raw 최초 `b2e95fb7…` / raw 클린 재빌드 `5579b449…` / 정규화 `b2e95fb7…` (= 최초 raw) · 1,779파일 = 소스 1,483 + api dist 192 + admin dist 104 · `manifest-contract-check allPass`.
- 정적·빌드: 루트 `tsc --build`·루트/api/admin `tsc --noEmit` 전부 exit 0(0B) · api build 192파일 · admin build 104파일.
- 전체 `node --test` (4분할): **1,417 tests · 1,356 PASS · 59 FAIL · 2 SKIP** — 실패 59건 이름 집합 R3-G 기준선과 **diff 0**(신규 0·해소 0).
- 실 PG18.7 `DB54` 51파일: **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · 57014 0 · deadlock 0 · ERROR 7(기존 fixture) · 파일별 카운트·실패 이름 multiset R3-G와 diff 0.
- 지정 회귀: **ZB·FB 22/22** · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · 렌더 골든 14/14 diff 0 · `parser-root-cause` 17/17 · `parse-golden-corpus` 3/4(기존 스냅샷 불일치 88건) · **ZC-01~18 18/18** · 골든63 **changedDocs 0 · changedFields 0**.
- 관리자·통합: **W-01~16 16/16 (81/81)** · `r3b_verify` 22/22·104/104 · `r2b_verify` 26/26·111/111 · `F6` 51/51 · `F1` 76/76 · `unit-admin` **358/358** · Chromium **r4g_admin_browser 20/20** + **r3b_admin_browser 15/15**(비루프백 8건 abort · console error 0).
- 변이(최종 단일 트리에서 **전수 22건 재실행**): **R4-A 15/15 KILLED + R4-B 7/7 KILLED** · 전건 원복 · 최종 원복 후 W 16/16 재확인.
- `FINAL-GATE-MATRIX.json` **G01~G24 전 항목 PASS** (`matrixFinalizedAt 2026-12-29T09:18:28+09:00`).
- **DB54 실패 시그니처 vs R3-G**: 동명 52/52 중 **동일 50 · 변경 2**(신규 0·해소 0) — 변경 2건은 §4.1·§4.3에 투명 기재.
- 경계·정리: `/workspace/dart` HEAD·tree·status 무변경 · 동결 증거 54개 폴더 `sha256sum -c` FAILED 0 · PG 종료·포트 55446 FREE · 임시 루트 `/workspace/.tmp/d03_r4g` 974,537,712 B(≈0.908 GiB) 삭제 완료 · 운영 DB·외부 수집·실 발송·AI 호출·GitHub 쓰기 0.

---

## 3. v8.34 지적(`EXT-R3-01~13` · `M01`~`M05`) 해소 매핑

| ID | v8.34 심각도·요지 | 이번 R4 반영 | 대표 증거 | 상태 |
|---|---|---|---|---|
| `EXT-R3-01` | MAJOR — 지문 매니페스트 생성 계약 문서화·독립 재현 | R4-C `docs/fingerprint-manifest-contract.md` + `scripts/verify_manifest_sha256.py` + 1,776파일 독립 재구성 실측(552파일 자체 재측정) | R4-C `results/manifest-contract-analysis.json`, `verify-*.json`, R4-G `results/manifest-contract-check.json`(1,779줄 allPass) | **완료** |
| `EXT-R3-02` | BLOCKER — 사건 귀속 EventRelation 그룹 검증 부재 | R4-A `EventRelation`·`compareEventIdentity`·`analyzeEventGroups`(충돌 우선·교량 금지·가격 전용 앵커 결합) | ZC-01·02·03·14 · `MUT-R4A-01/02/11` KILLED · `r4a-from-r3g.patch` | **해소(PASS)** |
| `EXT-R3-03` | BLOCKER — 정정사항 절 경계·C1 권한 분리 부재 | R4-A 절 제목 경계(`inCorrectionSectionByHeading`)·40줄 거리 제거·unknown 역할 금융 권한 분리·C1 충돌 검사·`isOwnCorrectedTitleSpan` 보강 | ZC-11~15 · `MUT-R4A-08~12` KILLED | **해소(PASS)** |
| `EXT-R3-04` | MAJOR — typed 사건 사실·정정 후 물리 열·비고 열·단위 분리 부재 | R4-A `TypedEventFact`·머리글 정정 전/후 물리 열·비고 열 제외·`fieldRole\|unit\|currency` 키·잔여 충돌 확인 | ZC-05~09 · `MUT-R4A-04~07` KILLED | **해소(PASS)** |
| `EXT-R3-05` | MAJOR — 금융 필드 scope·전체 문서 가격 폴백 | R4-A `buildFinancialScopeHtml/Text`·`alignIssuePriceWithFunding` 현재 구역 인자 필수(fail-closed)·줄 재매핑 안전화 | ZC-13·16·17 · `MUT-R4A-10/13/14` KILLED | **해소(PASS)** |
| `EXT-R3-06` | BLOCKER — 관리자 객체 배열 index 병합(소유자 교환·신규 상속) | R4-B `mergeIdentifiedArray` 업무 신원 병합(배열별 신원 규칙·신원 미해결 400) | W-01~07·15 · `R4B-MUT-01/02/06/07` KILLED | **해소(PASS)** |
| `EXT-R3-07` | MAJOR — 이력 `correctedExtracted`=요청 초안 의미 혼동·복원 오류 | R4-B 이력 응답 `beforeStored`·`submittedDraft`·`afterStored`·`afterStoredBasis` 분리 + `restoreCorrectionId` 실제 저장 스냅샷 복원 | W-11·12 · `R4B-MUT-04/05` KILLED | **해소(PASS)** |
| `EXT-R3-08` | MAJOR — 표시 기준선·저장 버전 혼합 | R4-B `resolveCorrectionDisplayBaseline` 검증 → 불일치 **409** · 사본 recipientDetails 신원 병합 | W-08 · `R4B-MUT-03` KILLED | **해소(PASS)** |
| `EXT-R3-09` | MAJOR — 금액 변경 시 비율 계약 불명확 | R4-B 저장 `investmentRatio` 보존·표시 렌더러 파생 재계산 계약 명시·실측 | W-13(87.0%) | **해소(PASS)** |
| `EXT-R3-10` | MAJOR — M1·M18 기준선 실패 원본 근거 참조 불일치 | R4-C 동결 증거 전수 재감사·`fixtures.mjs` sha256 고정·probe 재실행 원문·공식 runner29 `--ids=M1,M18` `BASELINE_FAILURES` 원문·`FROZEN` 레코드·`restoreOk` 기준 정정 | R4-C `results/m1-m18-m7-repro.json`, §1 | **보완 완료(외부 재확인 대기, G21-G)** |
| `EXT-R3-11` | MAJOR — G21 단일 PASS가 변이 3건 미완료를 덮음 | R4-C G21-A~H 8분할(`results/g21-decomposed.json`) | G21-G 보완(대기), **G21-H 미완료** | **분해 완료 · G21-H NOT_COMPLETED** |
| `EXT-R3-12` | MAJOR — R2-C 대비 52/52 요약이 실제 JSON과 불일치 | R4-C 3way JSON 직접 파싱·재계산 → 정정 표(52/52 vs R1-G, 51/52 vs R2-C·HEAD) + R3-G repeat 분리 | R4-C `results/g22-corrected-summary.json`, §3 | **정정 완료** |
| `EXT-R3-13` | MINOR/OPEN — 비결정적 `admin-power-map-api` 대량 응답 실패 원인·업무 영향 | **R4 범위 밖 유지(OPEN)** — R4-G DB54에서도 같은 시험의 다른 모드(`100 vs 501`)가 나옴(기존 기록 모드와 동일, §4.3) | R4-G `results/db54-failure-signatures-vs-r3g.json` | **OPEN 승계** |
| `EXT-R3-M01` | MINOR — R2-G 델타 직접 적용 후 diff 0 근거 보완 | R4-C 깨끗한 R2-G 아카이브에 `r3-delta-from-r2g.patch` 직접 적용 → `diff -rq` 0줄·rc 0 | R4-C `results/delta-direct-apply-diff.json` | **완료** |
| `EXT-R3-M02` | MINOR — T3 실제 후보 바인딩·legacy 명칭 분리 | R4-C 바인딩 필드 표·명칭 분리(legacy 비교기 false·재현 false) | R4-C `results/ext-r3-minors-reconciliation.json` | **정리 완료** |
| `EXT-R3-M03` | MINOR — 전체 임시 자원 상한 vs 최대 사용량 계약 | R4-C 정리 직전 실측 1,104,902,778 B(1 GiB 초과 2.90%)·연속 피크 미계측 명시·상한 대상 미확정(승인 사항) | R4-C §6 | **정리 완료(정책 OPEN)** |
| `EXT-R3-M04` | MINOR — 549 증거 vs 552 전체 패키지 표현 구분 | R4-C 549+3=552 · 548항목+자기제외 4=552 · 552파일 재측정 548/548 OK | R4-C §4.3 | **정리 완료** |
| `EXT-R3-M05` | MINOR — 변이 미적용 건 `restoreOk`·분할 로그 종료 상태 표현 | R4-C `restoreOk` 정의(BASELINE_FAIL=`NOT_APPLICABLE`)·part1/part2/coverage 종료 상태·부분 실행 dist 미재빌드 실측 | R4-C §1.5 | **정리 완료** |

---

## 4. 투명 공개 — 미재실행 · 정책 대기 · 잔여 항목

감사가 과대평가되지 않도록, **하지 않은 것과 결정되지 않은 것, 실패 경로가 바뀐 것을 먼저** 적습니다.

### 4.1 `admin-reports-api` 400 변경 — `AMBIGUOUS_EXISTING_ITEM` legacy 경계 (R4-G 보고서 §5.2, 정직 공개)

> R4-G의 `DB54` 51파일 52 FAIL 중 **1건은 R4-B 교정으로 실패 시그니처가 바뀌었습니다**(실패 이름은 동일 — 신규 실패 0). 원문 응답을 그대로 공개합니다.

- 대상 시험: `test/admin-reports-api.test.mjs` — 「원문 대조 추출값 정정은 이전·수정값과 사유를 기록하고 세력지도 중복 자료에도 반영된다」
- R3-G: HTTP **200** 후 `assert.deepEqual(correctedReport.extracted, correctedExtracted)` 실패(`lowestAdjustmentPrice: null` 추가).
- R4-G: HTTP **400**, 실측 응답 본문(`results/probe-admin-reports/response-body.txt`):
  `{"error":"업무 신원 기반 배열 병합 불가(AMBIGUOUS_EXISTING_ITEM): 세력지도 사본(dart_power_map_disclosures): recipientDetails: 편집 기준선에 없던 항목(name:테스트인수인)이 저장 원본에 이미 있어 신규 항목인지 변경인지 확정할 수 없습니다","amountStatusIssues":[]}`
- 경로: 이 시험은 **구 클라이언트 경로**(`previousVersion` 없음). 보고서 저장 원본 `{fundingAmount:"2000000000"}`에는 `recipientDetails`가 없다 → 표시 기준선에도 없다. 그런데 시험이 넣은 세력지도 **사본**에는 `recipientDetails:[{name:"테스트 인수인",…}]`가 이미 존재. 초안이 같은 이름의 대상자 행을 추가하자 **R4-B의 신원 기반 사본 병합(`updatePowerMapExtraction` → `mergeIdentifiedArray`)**이 "기준선에 없던 신원이 저장 사본에 이미 있다"로 보고 **AMBIGUOUS_EXISTING_ITEM → 400**으로 거절했습니다.
- 의미·판단: R3-G까지는 이름 사전 병합으로 200을 돌려주며 사본의 `identityEvidence`를 초안 행에 섞어 넣었습니다(구 시험은 그 보존을 단언). R4-B가 W-05/W-06에서 의도한 "같은 이름·다른 물리 키 혼합 금지"의 결과로 이 레거시 시나리오는 **명시적 거부**로 바뀐 것입니다. 시험 자체는 HEAD부터 계속 FAIL인 **비게이트 기존 11파일** 소속이며, 실패 이름은 동일합니다. 승인된 R4-B 계약(EXT-R3-06·08)의 의도된 결과로 보이나, **구 클라이언트가 "보고서에 없던 recipientDetails를 추가하는" 경우 세력지도 사본에 같은 이름 행이 있으면 400**이 된다는 점은 R4-B 보고서 §2.1의 일반 서술("기준선에 없으면 신규 항목")과 다른 경계입니다. 외부 감사(v8.35)가 이 **legacy 호환 경계**를 재검토할 수 있도록 사실과 응답 본문을 그대로 남깁니다(제품·시험·픽스처는 수정하지 않았습니다).

### 4.2 `--test-force-exit` 누락 사실 (R4-G 보고서 §3.1, 정직 공개)

- 전체 `node --test`에서 **`--test-force-exit` 플래그를 주면 node v22.14.0이 `test/seq8500-improvements.test.mjs` 파일 중간의 top-level `await import(...)`가 끝나기 전에 프로세스를 종료**해 그 파일 뒤쪽 5시험이 등록되지 않습니다(19 → 14, 합계 1,412).
- 플래그 제거 후 19/19·**1,417** 복구. 증거: `logs/full-node-test-group_03.presplit-forceexit.log`(270 tests, 5 누락) vs `logs/full-node-test-group_03.log`(275). R3-G 보고의 1,399도 같은 이유로 이 파일 19건이 반영된 값입니다.
- 이번 R4-G는 플래그 없이 4분할 실행했고, 합계 **1,417**(1,356P/59F/2S)을 기록했습니다.

### 4.3 DB54 실패 시그니처 변경 2건 (R4-G 보고서 §5)

- 시그니처: TAP 진단의 error 블록+code+operator 정규화 텍스트 sha256(날짜 토큰만 `<DATE>` 치환). 동명 52/52 중 **동일 50 · 변경 2**, 신규 0·해소 0.
- 변경 ① `admin-power-map-api` 「세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다」: R4-G `'유상증자 대량 근거 100' !== '유상증자 대량 근거 501'`(strictEqual). R3-G 보고서가 같은 빌드 재실행에서 두 실패 모드를 이미 기록한 **비결정 실패 모드**(`EXT-R3-13` OPEN)와 동일 모드입니다.
- 변경 ② `admin-reports-api` 400 — §4.1.

### 4.4 G21-H 미완료 (R4-C §1.6·§2)

- **M1·M18·M7의 원래 방어 검증 능력 복원(G21-H)은 미완료**입니다. M7 변이를 적용해도 R3-G/R4-G 트리에서는 정정표가 `OTHER_EVENT`로 제외돼 `independentRecipientSum` 보강 분기에 도달하지 못합니다(fundingAmount 4,000,000,000 불변 → SURVIVED). M1·M18도 기준선 단언이 성립하지 않습니다. 대체 픽스처 설계·적용은 별도 승인 사항이며 R4-C는 제품·픽스처를 변경하지 않았습니다.
- R4-G의 변이 22건 재실행은 **이번 라운드 신규 변이(R4-A 15 + R4-B 7)**에 대한 것이며, 기존 105건 계보 전체를 다시 돌린 것은 아닙니다.

### 4.5 최종 트리에서 재실행하지 않은 것 (증거 연결만)
1. **R2-B 레거시 브라우저 시험**(`r2b_admin_browser.mjs`, 18단언)은 재실행하지 않았습니다(구 UI 계약 전제). R4-G는 `r4g_admin_browser` 20/20 + `r3b_admin_browser` 15/15를 실행했고, R2-B API `r2b_verify` 26/26·111/111은 PASS입니다.
2. **`parse-golden-corpus` 스냅샷 불일치 88건**은 기존 상태(구조화 스냅샷 재캡처 전)로 그대로이며 3/4(exit 1) 결과도 동일합니다.
3. **T3 legacy 비교기 호환 false·재현 false**는 기존 분리 사실을 그대로 유지합니다(합성 84/84 PASS를 legacy 재현 성공으로 확대 해석하지 않음).
4. **cohort33 실문서 ZIP 저장소**(84,404문서 보관소)는 이 격리 환경에 없어 재실행하지 않았습니다. 대신 실공시 골든 63건 `changedDocs 0`.
5. **F1·Chromium은 샌드박스 내 로컬 Chromium headless shell**로 수행했습니다(내장 앱 원격 브라우저는 127.0.0.1 접근 불가). DART 원문 불러오기는 로컬 `document.xml` ZIP mock 응답입니다.
6. **운영 DB 접속 · 실 DART 수집 · 실 텔레그램 발송 · 외부 AI 호출 · GitHub 업로드 0건**입니다. 모든 시험은 로컬 격리(127.0.0.1) 및 비루프백 egress 차단 환경입니다(게시는 별도 단계).
7. **기존 변이 105건 계보는 재실행하지 않았습니다** — R4-C가 M1/M18/M7 재실행 증거만 보완했고, R4-G는 신규 22건을 전수 재실행했습니다.
8. **R4-A의 `build.mjs` 엔트리 2줄 추가**(`structured-align.ts`, 로직 변경 0)는 시험(ZC-17)이 내부 모듈을 직접 호출하기 위한 것으로 R3-A 선례와 같습니다.

### 4.6 OPEN — 잔여 결함·정책 결정 대기
1. **`EXT-R3-13` OPEN 승계** — `admin-power-map-api` 대량 응답 시험의 비결정 실패(100 vs 501 / assert.ok(edge)) 원인 확정·업무 영향 판정. R4-G에서도 같은 모드 관찰.
2. **`EXT-R3-10` G21-G 외부 재확인 대기** — R4-C 보완 증거(공식 runner29 재실행 원문·probe 재실행·귀속 결정 JSON)를 외부 감사가 재확인하기 전까지 PASS로 닫지 않습니다.
3. **G21-H 미완료** — M1·M18·M7 방어 검증 능력 복원(대체 픽스처 설계)은 별도 승인·제품 변경 사항.
4. **`EXT-R1-06` 후속 패치 분리 유지** — 본선 cumulative 미포함. 빈 문자열 summary 플레이스홀더 업무 의미·다중 프로세스 최초 기동 DDL은 OPEN.
5. **기존 DB54 잔여 52 FAIL**(11개 비게이트 파일) — 실패 테스트의 업무 계약 판정은 확정하지 않았고 기대 갱신·게이트 편입 결정 대기. 이번 라운드 변경 2건 중 1건은 §4.1의 R4-B legacy 경계 재검토 대상.
6. **`parse-golden-corpus` 스냅샷 불일치 88건** — R3-G와 동일 목록(신규 0), 기존 상태 유지.
7. **T3 legacy 비교기 호환성 false·재현 false 유지** — 비교기 자체 교정·재실행은 범위 밖.
8. **임시 자원 상한 정책 범위 미확정**(EXT-R3-M03): R4-G 임시 루트 974,537,712 B(≈0.908 GiB)·R4-C 정리 직전 1,413,304,092 B 항목별 계측만 제출. 어느 상한 기준이 적용되는지는 사용자 승인 기준 확인 사항이며 요청자가 단정하지 않습니다.
9. **R4-A 관찰(범위 밖 기존 동작)**: `structured.newShares`/`fundingAmount` 리더가 정정 열 반전(ZC-07 표)·비고 열(ZC-08 표)에서 각각 정정 전 값·비고 값을 구조화 값으로 쓰는 기존 동작이 남아 있습니다(P2-A `PR-12`는 `issuePrice`만 보장). R4-A는 **사건 귀속 계층의 사건 동일성 근거**만 교정했습니다. PR-Conflict 보존을 위한 `price-candidate-of-anchored-event` 경계(정체성 있는 클러스터 + 가격 전용 표의 가격 경합 보류, 앵커 없는 가격 전용 표끼리 결합 금지)도 감사 재검토 대상으로 남깁니다.
10. **R4-B 한계 승계**: `afterStored` 체인은 같은 접수번호 정정 이력의 다음 행 `previous_extracted`(마지막 행은 현재 저장본)에서 얻음 — 이력 밖 경로(재파싱 등)가 두 정정 사이에 저장본을 바꾸면 중간 상태는 스냅샷이 아님(`afterStoredBasis`로 근거 표시). 신원 규칙 없는 객체 배열(`gateIssues`·`invariants`·`correctionItems` 등)은 편집 시 **400**으로 거부(의도된 계약, 실제 UI 편집 경로 없음). 레거시 키-없음↔키-있는 사본은 이름이 유일 일치할 때만 잇고, 기준선에 키가 있는데 저장에 없으면 강한 키를 약한 이름으로 대체하지 않음. `EXT-R3-09` 정책 변경(저장 비율 재산출)은 별도 승인 사항.
11. **지문의 경로 의존성** — api dist 58파일이 빌드 트리 절대경로(`/workspace/.tmp/d03_r4g/dart/artifacts/api-server/dist`)를 포함합니다(EXT-R3-01 계약 §4.3). 타 경로 대조 시 경로 토큰 치환이 필요하며 기록값은 `/workspace/.tmp/d03_r4g/dart` 빌드 기준입니다.
12. **운영 반영 PR·커밋·배포**는 사용자 최종 승인 필요(R4-G는 지문·검증만 수행).

---

## 5. 감사 요청 사항 (v8.35)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1·§3의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(38/193/18/345)이 통과하는지, 최종 단일 지문 raw 최초 `b2e95fb7…`·raw 클린 재빌드 `5579b449…`·정규화 `b2e95fb7…`을 매니페스트에서 재계산해 일치하는지, 1,779줄 매니페스트 계약(`manifest-contract-check.json`)이 재현되는지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G24 각 수치(88파일·api dist 192·admin dist 104·전체 1,417건 1,356P/59F/2S·DB54 319P/52F/1S·dart-template 72/72·ZC 18/18·W 16/16·81/81·unit-admin 358/358·r3b_verify 22/22·104/104·r2b_verify 26/26·111/111·F6 51/51·F1 76/76·Chromium 20/20+15/15·변이 22/22 KILLED)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **R4-A·R4-B·R4-C·R4-G 각 트랙의 교정이 v8.34 지적(`EXT-R3-01`~`13`·`M01`~`M05`)을 실제로 닫는지.** 특히 R4-A의 `EventRelation`·가격 전용 앵커 결합 경계(`price-candidate-of-anchored-event`)가 타당한지, R4-B의 신원 기반 배열 병합 계약과 **legacy 400 경계(§4.1)**가 승인된 계약과 정합적인지, R4-C의 G21 분해·M1/M18/M7 공개가 정직하고 타당한지, 변이 기준선 갱신을 별도 승인 사항으로 남긴 판단이 적절한지.
4. **§4의 투명 공개(`admin-reports-api` 400 변경, `--test-force-exit` 누락, DB54 시그니처 변경 2건, G21-H 미완료, 미재실행·정책 대기·OPEN 항목)의 분류가 정직하고 타당한지**, 누락된 잔여 결함·위험이 있는지.
5. **통합 패치(`88파일`)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지.

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R4-FINAL-AUDIT-001",
  "audit_round": "v8.35",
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
- **이 감사 팩** (`d03-p2r4-audit-pack-20261229/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r4-a-attribution-zc-20261229/` · `d03-p2r4-b-admin-array-w-20261229/` · `d03-p2r4-c-evidence-addendum-20261229/` · `d03-p2r4-g-final-integrated-20261229/`
- GitHub tree 예: `https://github.com/rhk103/DART-/tree/<COMMIT_SHA>/d03-p2r4-audit-pack-20261229`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r4-audit-pack-20261229/00-CASE-MANIFEST.json`

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r4-audit-pack-20261229 && sha256sum -c SHA256SUMS.txt`
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; 38/193/18/345 항목).
