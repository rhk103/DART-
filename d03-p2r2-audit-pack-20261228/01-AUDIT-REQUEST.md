# D-03 P2-R2 최종 감사 요청서 — 외부 독립 기술감사 v8.33

- **case_id**: `D03-P2R2-FINAL-AUDIT-001`
- **작성**: 2026-12-28 (Asia/Seoul)
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.33`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r2-audit-pack-20261228/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 735파일)는 **같은 단일 커밋**에 추가됩니다. 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r2-audit-pack-20261228/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r2-audit-pack-20261228/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·파일 수, 최종 단일 지문(raw/정규화), 기준선, 승인 상태.
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 38 / 69 / 162 / 462)
4. **감사 팩 자체 체크섬**: `d03-p2r2-audit-pack-20261228/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환).

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, fix 포함)** | **`d199b8a354bd535f3b50014f51034e6cd40efdaa87b8aea4f517825ffd62d743`** |
| 지문 정의 | `results/final-single-fingerprint-final.manifest.sha256` 파일의 SHA-256. 이 매니페스트는 소스 트리 추적파일 1,479 + api dist 184 + admin dist 104 = **1,767줄**의 정렬된 `sha256  path` 목록 (209,870 B) |
| 최종 단일 지문 (정규화, 스탬프 2토큰) | **`3e5fa7bc4e587bdb38af56102b7fe02266bb995ecf5d1533d1e18638559919af`** — = 최초 빌드 raw(`final-single-fingerprint-first.manifest.sha256`, 209,870 B, 1,767줄). raw 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 → 정규화 후 184/184 파일 일치 |
| 소스 트리 지문 (1,479파일) | `4e47edd742a3fa03913bc94f68f498d6aecdadaed949bb435f11d51d3dad01f1` (`results/source-files-final.sha256`, 178,940 B) |
| api dist 지문 (184파일, 클린 재빌드 raw) | `7a732bf0ac3288ccd5ab957bf177c8b33dfc49947400b3eab7205c4539665d0d` (`results/api-dist-files-final.sha256`, 18,286 B) · 최초 빌드 raw `6ac654edfb99d660032a1bc827472fc764eb2df9c716a7094328b4ba3737ceba` |
| admin dist 지문 (104파일) | `2b34c59741a7e9d96f4f79e5da8b0f8851d51ea501b687d8f6008588b55871b4` (`results/admin-dist-files-final.sha256`, 9,844 B) |
| 최종 누적 패치 (HEAD → fix) | `d03-p2r2-g-final-integrated-20261228/cumulative-r2-from-head.patch` — **80파일** · 1,407,954 B · `df9b8107ea591994037be00970a7a074d53f2c1497d15093a486f8da9e97a3c9` |
| R1-G 기준 델타 패치 (R1-G → fix) | `d03-p2r2-g-final-integrated-20261228/r2-delta-from-r1g.patch` — **20파일** · 99,160 B · `06adcfea35ff81e6b22e7fbd984ccc1e1f8bc79785dc63313a0dc20330edddce` |
| 1토큰 교정 패치 (순수 R2-G → fix) | `d03-p2r2-g-final-integrated-20261228/r2g-fix-dart-template-role.patch` — 1파일 · 1,348 B · `3158e4aa68c219e0b34567c2af2962b5ddedffa63ac00d0cc75b0cfb546ceecd` |
| **순수 R2-G 보존 지문 (교정 전)** | 결합 raw 최초 `6a398807d21856b4324713239dc998f468ba0c155ae62cfb7e721cfad9a7314a` / 클린 재빌드 raw `fab9dbd9bdc0549ff12884c6ab8a4d5f0e75479ea464518ae07974b07896ad03` / 정규화 `6a398807…`(일치) · 소스 `6feecac9b2b0d4901787f51c58ac06ff61d799d850a385a19999fb36d4ebb318` · api dist 최초 `efaa5b41…` → 최종 `8ef15b54…` · admin dist `2b34c597…` — `results/pure-r2g/`에 보존 |
| 순수 R2-G 보존 패치 | `pure-r2g/cumulative-r2-from-head.patch` 80파일 · 1,407,950 B · `e2fa0b2abc39e9d7754237be034d2b75dd3b89e7d4bdc03302560179f4446546` · `pure-r2g/r2-delta-from-r1g.patch` 20파일 · 99,156 B · `a495806c3d9cc3dc803fe43f9d87506715a334c79f291191c9129d666bbdae4b` |
| 제품 기준선 (읽기 전용) | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `d199b8a3…`이어야 합니다. 정규화 매니페스트(`…-normalized.manifest.sha256`)의 `sha256sum` → `3e5fa7bc…` (= 최초 빌드 raw). 이 매니페스트는 `admin-dist/` + `api-dist/` + `src/` + `src/<hash>  <path>` 형태로 정렬된 1,767줄입니다.

**패치 적용 확인(보고서 기록)**: `cumulative-r2-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` OK → 적용 후 tracked-content `diff` 0. `r2-delta-from-r1g.patch`는 R1-G 트리(제품 HEAD + R1-G 누적패치)에서 같은 방식으로 diff 0.

---

## 2. 4폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | 판정 |
|---:|---|---|---:|---:|---|
| 1 | `d03-p2r2-a-event-attribution-20261228` | **R2-A** — 미표제 타 사건 정정표의 현재 사건 혼입(사건 귀속 계층) 교정 · ZA-01~10 | 39 | 1,066,198 | PASS |
| 2 | `d03-p2r2-b-admin-legacy-caption-20261228` | **R2-B** — 레거시 관리자 정정 409 · 비객체 동반 사본 · FIND-07 하단 보조 캡션 · 동시 DDL/기동 동기화 진단 | 70 | 1,764,446 | PASS |
| 3 | `d03-p2r2-c-final-evidence-20261228` | **R2-C** — 최종 후보 증거 공백 정밀 실측(F1·Chromium 재실행 · 변이 78 검증 · T3 비교기 분리 · DB54 실패 시그니처 · raw/정규화 지문) | 163 | 6,117,015 | PASS |
| 4 | `d03-p2r2-g-final-integrated-20261228` | **R2-G** — 최종 단일 지문 통합(R1-G 70 → R2-A 7 → R2-B 13 → 1토큰 fix) + 전체 회귀 | 463 | 22,991,894 | COMPLETED |
| | **증거 4폴더 합계** | | **735** | **31,939,553** | |

각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-*-REPORT.md`)에 있습니다.

### R2-A — `d03-p2r2-a-event-attribution-20261228/` (`00-R2A-EVENT-ATTRIBUTION-REPORT.md`)
- 대응 지적: `v8.32 §7 EXT-R1-04` (BLOCKER)
- 내용: `PX-03` 관찰 재현(기준선 R1-G에서 미표제 타 사건 정정 비교표가 현재 사건 구역에 남아 `issuePrice=1387 · newShares=1,441,961 · fundingAmount=1,999,999,907` 세 필드가 함께 혼입, 정정표가 물리적으로 먼저여도 `issuePrice=1387`) → 구조 원인은 가격 추출기가 아니라 **사건 귀속 계층의 공백**. 신규 `parse/table-event-attribution.ts`(485줄)로 **물리 표 단위 귀속 계층** 구현: ① 최상위 `<TABLE>` 경계·`expandTableRows`·줄 오프셋 매핑 → ② 문서 구역(기존 Z90-2·정정사항 절) → ③ 사건·증권·시점 → ④ 긍정 근거(C1/C2)가 있을 때만 `CURRENT_EVENT` 통과, 부정 근거(E1~E4)면 표 전체를 Z90-2 제외 구역(`unproven_correction_table:*`)으로 처리 → ⑤ 추출 → ⑥ 동일 사건 산술 검증. `price-evidence.ts` 무수정(예외 땜질 0). 7파일 +825/−10.
- 핵심 결과: **`ZA-01~10` 교정 전 0/10 → 교정 후 10/10 PASS**. 지정 회귀 P2-A 18/18 · PX-01~04 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B semantic 6/6 · 골든63 **changedDocs 0** · 렌더 골든 14/14 diff 0 · 전체 `node --test` **1,377 tests · 1,316 PASS · 59 FAIL · 2 SKIP**(신규 실패 0). 실공시 63건 정정 비교표 13개 모두 `CURRENT_EVENT` 또는 `EXISTING_CITATION`, 오귀속 제외 0. 신규 변이 **2/2 KILLED**.
- 패치: `r2a-from-r1g.patch` — 7파일 · 57,196 B · `ad6ac88c6ba555dcf1cd1b7725d2bdc6cc99479a5b063001c200885edc9271cd`.

### R2-B — `d03-p2r2-b-admin-legacy-caption-20261228/` (`00-R2B-ADMIN-LEGACY-CAPTION-REPORT.md`)
- 대응 지적: `v8.32 §5.3 EXT-R1-03` · `§9.1 EXT-R1-06` · `§9.2~9.3 EXT-R1-07~08`
- **EXT-R1-07 레거시 관리자 정정 409 해소**: 표시용 정규화 객체와 동시성 판정 원본 버전을 분리(`GET`에 `extractionVersion` 추가, 편집기가 이를 `previousExtracted`로 전송)하고 판정을 `correctionPreviousVersionMatches` 단일 함수로 통일 — ① 저장 원본 정확 일치 ② 허용된 정규화 동등성 ③ 표시 투영 동등성. 실제 동시 수정·타 경로 변경·재시도는 계속 409. 필수 반례 7건 전건 PASS.
- **EXT-R1-03 비객체 동반 사본 `F6-L01~05`**: SQL NULL 도달 불가(`NOT NULL`, INSERT 23502) 확인. 비객체 사본(JSON null·배열·문자열·숫자·불리언)은 덮어쓰지 않고 **400 거부**, 빈 객체 `{}`는 **정정본 전체 사본**, 정상 객체는 기존 델타 병합(사본 전용 필드 보존). 3경로 전건 PASS.
- **EXT-R1-08 FIND-07 하단 보조 캡션**: `classifyRecipientAmount`(CONFIRMED·ZERO·HELD·CONFLICT·ABSENT) 단일 분류 함수에서 행 라벨·하단 캡션·상태별 개수·확인 금액 합계 포함 대상을 파생. 0원 명시는 CONFIRMED 금액(ZERO) 포함. 실 렌더 `확인 금액 100억 / 총 120억 · 금액 보류 1곳 · 근거 충돌 1곳 · 미기재 1곳`, 금지 문구(`3곳 금액 미기재`·`확인 합계`) 제거.
- **EXT-R1-06 동시 DDL 23505 · history NOT NULL**: 격리 PG18.7에서 둘 다 재현·원인 확정 → 진단 문서 + **분리 후속 패치**(6개 ensure single-flight + 기동 동기화 `''` 플레이스홀더). 수정 전 7/7 재현 → 후속 적용 5/5 해소. **본선 cumulative에는 미포함(분리 유지)**.
- 핵심 결과: `r2b-api` **26/26 케이스 · 111/111 단언 PASS**(기준선 6/26·34/111 → 26/26, HTTP 40콜·egress 0) · `r2b-admin-browser` Chromium 실 렌더 **18/18 PASS**·스크린샷 4장 · F6 회귀 51/51 · admin 단위 352/353(기존 1건) · 지정 회귀 78/78 · 렌더 골든 14/14 diff 0.
- 패치: `r2b-from-r1g.patch` — 13파일 · 41,960 B · `384e61ca43a508d0e17f260d9f17c4ee06d88e08b449e6212cd0a8ea91591d9f` · `r2b-followup-ext-r1-06.patch` — 7파일 · 8,473 B · `94fbdf7bcb1cfd240be32f2c9c44847cbe57bde0394a6ca7955228cfd2873d02`(분리 유지).

### R2-C — `d03-p2r2-c-final-evidence-20261228/` (`00-R2C-FINAL-EVIDENCE-REPORT.md`)
- 대응 지적: `v8.32 §3.2 EXT-R1-01` · `§4.2 EXT-R1-02` · `§10 EXT-R1-09` · `§11 EXT-R1-10` · `§9.1` 최종 브라우저/F1 재실행
- **EXT-R1-01 지문 분리**: 최초 시험 빌드 raw `a77864f4…` / 클린 재빌드 raw `43969dc8…` — 차이는 api dist 3파일 6스팬(각 2바이트)의 빌드 스탬프뿐. 동일 세션 정규화 후 184/184 일치, 세션 간 정규화(N4 빌드 트리 절대경로 포함) 후 R1-G 최종 단일 지문 `8d0ba2d3…`과 **1763/1763 정확히 일치**.
- **F1 재실행**: **76/76 PASS**(S1 9 · S2 11 · S3 14 · S4 15 · S5 9 + S5b 6 · S6 12). **Chromium 관리자 종단 재실행**: **24/24 PASS**, 스크린샷 7장.
- **EXT-R1-10 기존 변이 78건**: 최종 후보에서 **78/78 실실행 · 78/78 KILLED · 원복 78/78 · dist 지문 복원 78/78**. 정의 출처: 원본 보존 재실행 58 · 앵커 조정 2(`M228-09R`, `AUTH-S-MUT-01`) · 동등 신규 18(P1-D 8, P2-A 10, `equivalent_new_mutation: true`).
- **EXT-R1-09 T3 분리**: `T3-SYNTHETIC 84/84 PASS` · `T3-NEGATIVE 7/7` · `T3-FINGERPRINT-GATE PASS` · `T3-LEGACY-COMPARATOR-COMPATIBILITY false` · `T3-LEGACY-GOLDEN-REPRODUCTION false`(290→185, 차이 105는 문서 1건 `20260513000874`의 후보 드리프트).
- **EXT-R1-02 DB54 실패 시그니처**: HEAD `2d06f523` vs 후보 — 99 tests · HEAD 46P/53F vs 후보 47P/52F. `newFailingTestNames: 0` · 해소 1 · 동일명·동일 시그니처 50 · **`newFailureSignatures: 2`**(`admin-reports-api` `lowestAdjustmentPrice: null` 기대 불일치 · `admin-power-map-api` 대량 응답 preview title).

### R2-G — `d03-p2r2-g-final-integrated-20261228/` (`00-R2G-FINAL-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`)
- 대응 지적: `v8.32 §12 [R2-G]`
- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) 위에 R1-G(70) → R2-A(7) → R2-B(13) → **fix(1파일 1토큰)**. 전 단계 `git apply --check` OK, **텍스트 충돌 0 · 수동 병합 0**, R2-A↔R2-B 겹침 0. 최종 변경 **80파일**(추적 1,479파일).
- **순수 R2-G 회귀 발견·보존**: 순수 통합(`R1-G+R2-A+R2-B`)에서 `DB54` 51파일 **318P/53F/1S** · `dart-template` **71/72** FAIL 「DART 정정표의 정정 전·후 값과 날짜·가격 필드명을 구조화한다」(R1-G 기준선 72/72). 원인: R2-A `table-event-attribution.ts:140` `SHARE_STRONG_ROLE` 정규식 `신주\s*발행가액`이 `신주의 발행가액`의 `'의'`를 못 잡아 E4로 표 제외. **1토큰 교정**(`신주의?\s*발행가액`) 후 **DB54 319P/52F/1S**, **`dart-template 72/72 PASS`**, 신규 실패 0. 순수 지문·증거는 `results/pure-r2g/`에 보존.
- 최종(fix) 게이트: 전체 `node --test` **1,377건 (1,316P/59F/2S, 신규 실패 0)** · `ZA 10/10` · `F6 51/51` · `r2b-api 26/26` · `F1 76/76` · Chromium **18/18** · `R2-A` 변이 **2/2 KILLED** · 골든63 changedDocs 0 · 렌더 골든 14/14 diff 0 · `EXT-R1-06` 분리 검증 7/7 재현 → 5/5 해소 · `FINAL-GATE-MATRIX.json` **G01~G21** 중 G13만 `RECORDED`(순수 R2-G 보존 증거), 나머지 전부 `PASS`.

---

## 3. 핵심 진입 파일 목록 (경로 · 바이트 · SHA-256)

경로는 모두 저장소 루트 기준입니다. raw URL은 `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/<path>`.

| 폴더 | 파일 (`<path>`) | 바이트 | SHA-256 |
|---|---|---:|---|
| A | `d03-p2r2-a-event-attribution-20261228/00-R2A-EVENT-ATTRIBUTION-REPORT.md` | 26,761 | `8acfc20abbbfd74e046cf2c1a127cc8895c70ea960cedae5ccf623f808ac009c` |
| A | `d03-p2r2-a-event-attribution-20261228/r2a-from-r1g.patch` | 57,196 | `ad6ac88c6ba555dcf1cd1b7725d2bdc6cc99479a5b063001c200885edc9271cd` |
| A | `d03-p2r2-a-event-attribution-20261228/SHA256SUMS.txt` (38항목) | 3,771 | `31dade63474f9344c37c08aa0bdb0a4b5011e2a8bc177de140481fec0ceec095` |
| B | `d03-p2r2-b-admin-legacy-caption-20261228/00-R2B-ADMIN-LEGACY-CAPTION-REPORT.md` | 32,329 | `0cd0cb68536b688efec9092f83b79cb63ab6ccabdaa3924af1647bbb0c1e3ca3` |
| B | `d03-p2r2-b-admin-legacy-caption-20261228/r2b-from-r1g.patch` | 41,960 | `384e61ca43a508d0e17f260d9f17c4ee06d88e08b449e6212cd0a8ea91591d9f` |
| B | `d03-p2r2-b-admin-legacy-caption-20261228/r2b-followup-ext-r1-06.patch` | 8,473 | `94fbdf7bcb1cfd240be32f2c9c44847cbe57bde0394a6ca7955228cfd2873d02` |
| B | `d03-p2r2-b-admin-legacy-caption-20261228/SHA256SUMS.txt` (69항목) | 6,898 | `0cf698d65b32416b1a00e5a29105c2bfc6081a24af5ab1e45c44d3fcc320a389` |
| C | `d03-p2r2-c-final-evidence-20261228/00-R2C-FINAL-EVIDENCE-REPORT.md` | 40,443 | `0385aa86fa05c33a359bb54e9027f24d9fbcb49437cd606acb7ab35a306cc58d` |
| C | `d03-p2r2-c-final-evidence-20261228/SHA256SUMS.txt` (162항목) | 17,553 | `84746d0293457565d0d2e75374fc88a7316aa52ba4be0257d1252ac4d613b093` |
| G | `d03-p2r2-g-final-integrated-20261228/00-R2G-FINAL-INTEGRATED-REPORT.md` | 31,926 | `4b0fa59e03af9eac74b732c0cf9109ca1b7ad2d03e4b4c76205ec0f839f316ea` |
| G | `d03-p2r2-g-final-integrated-20261228/FINAL-GATE-MATRIX.json` | 10,821 | `aab2b805acd86117c6c0531c7bee6ae5283f3326503a85c2c77c4268ead4a9f3` |
| G | `d03-p2r2-g-final-integrated-20261228/cumulative-r2-from-head.patch` | 1,407,954 | `df9b8107ea591994037be00970a7a074d53f2c1497d15093a486f8da9e97a3c9` |
| G | `d03-p2r2-g-final-integrated-20261228/r2-delta-from-r1g.patch` | 99,160 | `06adcfea35ff81e6b22e7fbd984ccc1e1f8bc79785dc63313a0dc20330edddce` |
| G | `d03-p2r2-g-final-integrated-20261228/r2g-fix-dart-template-role.patch` | 1,348 | `3158e4aa68c219e0b34567c2af2962b5ddedffa63ac00d0cc75b0cfb546ceecd` |
| G | `d03-p2r2-g-final-integrated-20261228/SHA256SUMS.txt` (462항목) | 51,141 | `5011705c268672023f2f690a6f345dcf151198080a7fc5348adfa871069eedfd` |
| G | `d03-p2r2-g-final-integrated-20261228/results/final-single-fingerprint-final.manifest.sha256` | 209,870 | `d199b8a354bd535f3b50014f51034e6cd40efdaa87b8aea4f517825ffd62d743` |
| G | `d03-p2r2-g-final-integrated-20261228/results/final-single-fingerprint-normalized.manifest.sha256` | 209,870 | `3e5fa7bc4e587bdb38af56102b7fe02266bb995ecf5d1533d1e18638559919af` |
| G | `d03-p2r2-g-final-integrated-20261228/results/final-single-fingerprint-first.manifest.sha256` | 209,870 | `3e5fa7bc4e587bdb38af56102b7fe02266bb995ecf5d1533d1e18638559919af` |
| G | `d03-p2r2-g-final-integrated-20261228/results/source-files-final.sha256` | 178,940 | `4e47edd742a3fa03913bc94f68f498d6aecdadaed949bb435f11d51d3dad01f1` |
| G | `d03-p2r2-g-final-integrated-20261228/results/api-dist-files-final.sha256` | 18,286 | `7a732bf0ac3288ccd5ab957bf177c8b33dfc49947400b3eab7205c4539665d0d` |
| G | `d03-p2r2-g-final-integrated-20261228/results/admin-dist-files-final.sha256` | 9,844 | `2b34c59741a7e9d96f4f79e5da8b0f8851d51ea501b687d8f6008588b55871b4` |

폴더별 전체 파일 목록·해시·크기는 `00-CASE-MANIFEST.json`의 `folders[]`와 각 폴더 `SHA256SUMS.txt`에 있습니다. 나머지 파일(`results/`, `logs/`, `scripts/`, `tests/`, 스크린샷 PNG 등)도 전부 같은 커밋에 포함되어 있습니다.

---

## 4. 투명 공개 — 미재실행 · 정책 대기 · 잔여 항목

감사가 과대평가되지 않도록, **하지 않은 것과 결정되지 않은 것을 먼저** 적습니다.

### 4.1 최종 트리에서 재실행하지 않은 것 (증거 연결만)
1. **R2-C가 후보(R1-G 통합 트리)에서 재검증한 기존 변이 78건은 R2-G 최종(fix) 트리에서 재실행하지 않았습니다.** fix는 `table-event-attribution.ts` 정규식 1토큰뿐이고 지정 회귀·전체 시험·골든63이 모두 동일하게 통과했습니다. R2-A 신규 변이 2종은 순수·fix 양 트리에서 재실행 **2/2 KILLED**.
2. **R2-C의 T3 비교기 분리·DB54 실패 시그니처 비교는 R2-C 후보 트리에서 수행**했고 R2-G 최종 트리에서 재실행하지 않았습니다. (F1 6시나리오·Chromium 관리자 종단·F6·r2b-api·r2b-admin-browser·DB54 51파일은 R2-G 최종 트리에서 재실행됨.)
3. **cohort33 재실행 없음**: 33건 실문서 ZIP 저장소(84,404문서 보관소)는 이 격리 환경에 없습니다(R2-A §7.1). 대신 실공시 골든 63건 `changedDocs 0`.
4. **R1-C 조사기 v4·텔레그램 B안 시안 등 제품 미통합 자산은 이번에도 재실행하지 않았습니다**(R1-G 증거 연결 유지).
5. **F1·Chromium은 샌드박스 내 로컬 Chromium headless shell**로 수행했습니다(내장 앱 원격 브라우저는 127.0.0.1 접근 불가). DART 원문 불러오기는 로컬 `document.xml` ZIP mock 응답입니다.
6. **운영 DB 접속 · 실 DART 수집 · 실 텔레그램 발송 · 외부 AI 호출 · GitHub 업로드 0건**입니다. 모든 시험은 로컬 격리(127.0.0.1) 및 비루프백 egress 차단 환경입니다(게시는 별도 단계).

### 4.2 OPEN — 잔여 결함·정책 결정 대기
1. **1토큰 교정은 동결 입력(R2-A) 밖 별도 패치**입니다 — R2-A 원본을 고치지 않고 `r2g-fix-dart-template-role.patch`로 분리 기록. 제품 채택 시 R2-A에 흡수할지 여부는 별도 정리 사항.
2. **`EXT-R1-06` 후속 패치는 분리 유지**입니다 — 본선 cumulative 패치에 미포함. 프로세스 내 single-flight만 보장하며, 다중 프로세스 동시 최초 기동 DDL은 스키마 선행 조건/워밍업 문서화가 필요합니다(R2-B §5.3).
3. **DB54 잔여 52 FAIL**(11개 비게이트 파일): R1-G 기준선과 동일한 실패 테스트 이름·파일별 개수. R2-C 분류 `newFailureSignatures: 2`(`admin-reports-api` `lowestAdjustmentPrice: null` 기대 불일치 · `admin-power-map-api` 대량 응답 `evidencePreviewTitle` 순서)는 `newBusinessRegressions` 최종 판정 미완료. 기존 기대 갱신·게이트 편입 결정 대기.
4. **`parse-golden-corpus` 스냅샷 불일치 88건**: R1-G·R2-A와 동일 목록(신규 0), 기존 상태 유지.
5. **T3 legacy 비교기 호환성 false · 재현 false 유지** — 합성 84/84 PASS를 legacy 재현 성공으로 확대 해석하지 않습니다. 290 vs 185 차이 105는 문서 1건 `20260513000874`의 후보 드리프트로 분석 완료했으나 비교기 자체 교정·재실행은 범위 밖.
6. **동등 신규 변이 18건**(P1-D 8 · P2-A 10)은 동결 패키지에 원본 정의가 없어 새로 작성한 의미 동등 변이(`equivalent_new_mutation: true`)이며 원본과의 어구 단위 완전 동일성은 입증할 수 없습니다. 앵커 조정 2건(`M228-09R`, `AUTH-S-MUT-01`)은 사유·원문·조정문을 JSON에 기록.
7. **`CONFLICT` 라벨 문구 변경**(`금액 충돌` → `근거 충돌`): R1-D 스크린샷/보고서 표기와 차이 — 제품 채택 시 이전 증거와의 문구 차이 함께 기록 필요.
8. **관리자 정정 저장 시 편집기 초안(표시 정규화+파생 `marketCapRatio`/`useOfFunds`)이 그대로 저장될 수 있음**(기존 동작) — 이번 범위는 버전 판정 분리만 수행.
9. **R2-A 잔여**: `alignIssuePriceWithFunding`의 전문 폴백 가격 근거 수집은 미수정(기존 계약). 규칙 C1/C2는 문서 자체의 정정 문서 신호·표제 사건·표 내용 증권 역할 어휘에 근거 — 새 유형 정정표는 `attribution.tableAttributions`의 reason/evidence로 추적·확장.
10. **R1-G에서 미통합/OPEN으로 남은 항목**(F2~F8 OPEN, 텔레그램 B안 미통합, R1-C 별도 도구 운영 DB 미적용, 공개 API 문서화 제안)은 이번 R2에서 변경 없음.
11. **운영 반영 PR·커밋·배포**는 사용자 최종 승인 필요(R2-G는 지문·검증만 수행).

---

## 5. 감사 요청 사항 (v8.33)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1·§3의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(38/69/162/462)이 통과하는지, 최종 단일 지문 raw `d199b8a3…`·정규화 `3e5fa7bc…`을 매니페스트에서 재계산해 일치하는지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 G01~G21 각 수치(80파일·DB54 319P/52F/1S·dart-template 72/72·전체 1,377건 1,316P/59F/2S·ZA 10/10·F6 51/51·r2b-api 26/26·F1 76/76·Chromium 18/18·변이 2/2·78/78 KILLED·EXT-R1-06 7/7→5/5)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **R2-A·R2-B·R2-C·R2-G 각 트랙의 교정이 v8.32 지적(`EXT-R1-01`~`04`, `EXT-R1-06`~`10`)을 실제로 닫는지**, 1토큰 교정의 타당성과 순수 R2-G 증거 보존이 충분한지.
4. **§4의 미재실행·정책 대기·OPEN 항목 분류가 정직하고 타당한지**, 누락된 잔여 결함·위험이 있는지.
5. **통합 패치(`80파일`)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지.

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R2-FINAL-AUDIT-001",
  "audit_round": "v8.33",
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
- **이 감사 팩** (`d03-p2r2-audit-pack-20261228/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r2-a-event-attribution-20261228/` · `d03-p2r2-b-admin-legacy-caption-20261228/` · `d03-p2r2-c-final-evidence-20261228/` · `d03-p2r2-g-final-integrated-20261228/`
- GitHub tree 예: `https://github.com/rhk103/DART-/tree/<COMMIT_SHA>/d03-p2r2-audit-pack-20261228`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r2-audit-pack-20261228/00-CASE-MANIFEST.json`

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r2-audit-pack-20261228 && sha256sum -c SHA256SUMS.txt`
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; 38/69/162/462 항목).
