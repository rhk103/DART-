# D-03 P2-R1 최종 감사 요청서 — 외부 독립 기술감사 v8.32

- **case_id**: `D03-P2R1-FINAL-AUDIT-001`
- **작성**: 2026-12-28 (Asia/Seoul)
- **상태**: **`approval_issued: false`** — 이 문서는 외부 독립 기술감사 `v8.32`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r1-audit-pack-20261228/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 5폴더(합 467파일)는 **같은 단일 커밋**에 추가됩니다. 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r1-audit-pack-20261228/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r1-audit-pack-20261228/00-CASE-MANIFEST.json` — 5폴더 핵심 진입 파일의 경로·바이트·SHA-256·파일 수, 최종 단일 지문, 기준선, 승인 상태.
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt`
4. **감사 팩 자체 체크섬**: `d03-p2r1-audit-pack-20261228/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환).

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (single fingerprint)** | **`8d0ba2d35910e05ff49ec59c12f38e85a6933492c684e42ebb4e48ee0d01b72f`** |
| 지문 정의 | `results/final-single-fingerprint.manifest.sha256` 파일의 SHA-256. 이 매니페스트는 소스 트리 추적파일 1,475 + api dist 184 + admin dist 104 = **1,763줄**의 정렬된 `sha256  path` 목록 |
| 지문 매니페스트 | `d03-p2r1-g-final-integrated-20261228/results/final-single-fingerprint.manifest.sha256` — 215,254 B · 1,763줄 · SHA-256이 위 최종 지문과 동일 |
| 소스 트리 지문 (1,475파일) | `26570d3c71830f7f51472065c35aaff40cc27f5b25c8ec820d026e5cc66a4bae` (`results/source-files.sha256`, 178,424 B) |
| api dist 지문 (184파일) | `86ecdb345af82b25e43b5cc141d49c4a471fb6f9ac7badbd27704e61d86e9a6c` (`results/api-dist-files.sha256`, 18,286 B) |
| admin dist 지문 (104파일) | `fb0853bd87c98cbf5615c377adce31c9cb1d50980eb8dc2f336d4050b5c01945` (`results/admin-dist-files.sha256`, 9,844 B) |
| 최종 누적 패치 | `d03-p2r1-g-final-integrated-20261228/cumulative-final-from-head.patch` — 70파일 · 1,323,139 B · `fa68613a9fff5d3ffa23e364825d8e6e01cb63d984f8d9b282b0652e173a006d` |
| P2G 기준 델타 패치 | `d03-p2r1-g-final-integrated-20261228/r1-delta-from-p2g.patch` — 11파일 · 78,379 B · `06eb6f241cc82b1b224fd9a2c36d5c71d720c6fa48d49c820c47630d314c1b3a` |
| 제품 기준선 (읽기 전용) | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) |

**지문 재계산 방법**: `results/final-single-fingerprint.manifest.sha256` 파일을 받아 `sha256sum` → `8d0ba2d3…`이어야 합니다. 이 매니페스트는 `admin-dist/` + `api-dist/` + `src/` + `src/<hash>  <path>` 형태로 정렬된 1,763줄입니다(각 경로는 통합 트리의 상대 경로·해시).

**패치 적용 확인(보고서 기록)**: `cumulative-final-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 `git archive`에서 `git apply --check` OK → 적용 후 전체 트리 `diff -rq` 0. `r1-delta-from-p2g.patch`는 P2G 트리(제품 HEAD + P2G 누적패치)에서 같은 방식으로 diff 0.

---

## 2. 5폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | 판정 |
|---:|---|---|---:|---:|---|
| 1 | `d03-p2r1-a-f6-correction-20261228` | **R1-A** — F6 관리자 정정 검증 공통화 | 67 | 1,248,495 | PASS |
| 2 | `d03-p2r1-b-rc2-price-20261228` | **R1-B** — RC2 분기 복원 · 가격 근거 충돌 | 106 | 1,025,279 | PASS |
| 3 | `d03-p2r1-c-scanner-complete-20261228` | **R1-C** — 오염 모집단 조사기 v4 (별도 도구, 제품 미통합) | 50 | 2,233,388 | TOOL PASS |
| 4 | `d03-p2r1-d-e2e-browser-20261228` | **R1-D** — F1 실검증 · FIND-07 A안 격리 통합·브라우저 E2E · 텔레그램 B 시안 · F2~F8 분류 | 105 | 2,975,288 | PASS |
| 5 | `d03-p2r1-g-final-integrated-20261228` | **R1-G** — 최종 단일 지문 통합 + 전체 회귀 | 136 | 4,098,011 | COMPLETED |
| | **증거 5폴더 합계** | | **464** | **11,580,461** | |

각 폴더의 자세한 내용은 첫 번째 진입 파일(`00-*-REPORT.md`)에 있습니다.

### R1-A — `d03-p2r1-a-f6-correction-20261228/` (`00-P2R1A-F6-REPORT.md`)
- 대응 지적: `v8.31 EXT-P2-01` (BLOCKER · F6)
- 내용: 관리자 추출 정정 진입점 3경로(`reports` / `power-map disclosure` / `power-map backfill`)를 공통 검증 경계 `prepareCorrection` 하나로 통일(입력 검증 → 원본 입력 불변식 검증 → 동반 저장 사본 병합 → 최종 저장 객체 재검증; 위반은 조용히 수선하지 않고 `400 {error, amountStatusIssues}`).
- 핵심 결과: 실 PG18.7·실 HTTP **`F6-01~16 × 3경로` + 병합 후 재검증 반례 `F6-X × 3` = 51/51 PASS(단언 234/234)**. P2G 기준선 같은 스위트 32/51(19 FAIL) → 51/51. 신규 변이 4/4 KILLED. 정적 `tsc`·빌드 exit 0.
- 패치: `r1a-from-p2g.patch` — 3파일 +170/−29, 16,766 B, SHA-256 `645b34b98c5e6bb3767e625f8c8f3239c1fc3c75ceca45b1277cce4c803e0352`.

### R1-B — `d03-p2r1-b-rc2-price-20261228/` (`00-R1B-RC2-PRICE-REPORT.md`)
- 대응 지적: `v8.31 EXT-P2-02` · `EXT-P2-04` (§11 [R1-B])
- 내용: RC2 동결 16건 P1-D vs P2-G 전수 분기 대조(P1-D 16/16 · P2-G 14/16, 관측 변경 3건 `RC1-B01`·`RC1-C01`·`RC1-C02`), 파생 의미 시험 신설, 가격 근거 충돌 반례 `PX-01~04` 최소 변경.
- 핵심 결과: 파생 의미 시험 **6/6 PASS**, `PX-01~04` **4/4 PASS**(1387 · null · 1527 · 2025; P2-G 기준선 3건 실패 재현 → 교정), 방어 규칙 변이 **4/4 KILLED**, RC2 동결 14/16 보존(동결 스펙 무수정), 렌더 골든 14/14 diff 0.
- 패치: `r1b-from-p2g.patch` — 5파일 +688/−13, 47,122 B, SHA-256 `dda3df1e2004c26cf49cef4b349b042bfc39849cd7a3beef037ec3bacd9578cf`.

### R1-C — `d03-p2r1-c-scanner-complete-20261228/` (`00-P2R1C-COMPLETE-SCANNER-REPORT.md`)
- 대응 지적: `v8.31 §5 EXT-P2-03` (MAJOR)
- 성격: **별도 조사 도구 v4** — 제품 저장소에 통합하지 않았고, 운영 DB 실행·실데이터 복제·외부 수집 0.
- 핵심 결과: 동결 P2-B v3 원본에서 교정 전 반례 **5/5 reproduced** → v4 구조 교정(`verify_effective_population`, 판정 순서, 스냅샷 내부 불일치 vs 스냅샷 이후 외부 변경 분리, 단일 트랜잭션 입증 강화). 정적 SQL 계약 **258/258 PASS**, 합성 단위 **52/52 PASS(431 단언)**, 격리 PostgreSQL 18.7 **128/128 PASS(22 시나리오)**, **합성 17,401행 부하 L1~L4 PASS**.
- 도구 지문: `population_scanner.py` `6a3d4fd997038f497fbe2392810144af40f4cf1ce9aaf61698785ea7ddbf4ae4` · `readonly-query-plan-v4.sql` `83cfda1d3549dff0f0bc3261b1e64318d0bc3eab2ebe35bac350299bcb9a0c04` · `p2r1c-scanner-from-v3.patch` `6ed656f3740e00dc3fc8ef7cb49882c837319706f82a51ade99d0de35fbb2a31` · `SHA256SUMS.txt` `e46853cc22c77317f6b06a9fbe6e7984432f452976b71ffb8b02d1fd116fcb62`.

### R1-D — `d03-p2r1-d-e2e-browser-20261228/` (`00-P2R1D-REPORT.md`)
- 대응 지적: `v8.31 R1-D`
- 핵심 결과: **F1 6개 시나리오 76/76 PASS**(S1 9/9 · S2 11/11 · S3 14/14 · S4 15/15 · S5 9/9 + S5b 6/6 · S6 12/12, 실 PG18.7·실 HTTP). **FIND-07 A안 격리 통합 + 로컬 Chromium E2E 24/24 PASS**(정상 정정 200 · 잘못된 정정 400 필드별 오류 3건 · 재조회 일치 · 5상태 표시, 스크린샷 7장). **텔레그램 B안은 시안만**(기존 골든 14/14 diff 0, 미통합). **F2~F8 읽기 전용 영향도 분류**(코드 수정 0).
- 패치: `r1d-find07-from-r1a.patch` — 3파일, 14,491 B, SHA-256 `3c28e8cdaca5879698436e8565b3e798161a5674e04e5b8b35256975a7b64533` (최종 통합에 사용) · `r1d-from-p2g.patch` — 6파일, 31,257 B, SHA-256 `f1414aab1aa24671eec8f83e945a56d57913997e8e04cf9f430c1d3ac1abd003` (R1-A+FIND-07 묶음, 최종 통합에는 미사용).

### R1-G — `d03-p2r1-g-final-integrated-20261228/` (`00-R1G-FINAL-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`)
- 대응 지적: `v8.31 §12 [R1-G]`
- 통합: 제품 HEAD `2d06f523` 깨끗한 `git archive`(1,440파일) 위에 P2G(66파일) → R1-A(3) → R1-B(5) → FIND-07(3) 순서 적용. 전 단계 `git apply --check` OK, 텍스트 충돌 0 · 수동 병합 0 → **최종 70파일 변경**.
- 정적·빌드: 루트·api·admin `tsc --noEmit` **exit 0**, api `node ./build.mjs` **exit 0(dist 184파일)**, admin `vite build` **exit 0(dist/public 104파일)**.
- 전체 `node --test`: **1,367 tests · 1,306 PASS · 59 FAIL · 2 SKIP** — 실패 테스트 이름 집합이 S8/RC2 기준선 59건과 **완전 동일(신규 실패 0)**.
- 실 PG18.7 `DB54` 51파일: **372 tests · 319 PASS · 52 FAIL · 1 SKIP** — P1-C 기준선 대비 **신규 실패 0**, 해소 3건(`dart-template` 72/72 PASS 등), PG timeout(57014) 0 · deadlock 0.
- 지정 회귀: P2-A 18/18 · P2-C 36/36 · P1-D 14/14 · R1-B semantic 6/6 · PX-01~04 4/4 · **F6 51/51** · **T3 84/84 + 음성 7/7** · AUTH-S 12/12 변형 · AUTH 16/16 변형 · **RC2 동결 14/16 보존(관측 동일)** · RC2 파생 6/6 · **실공시 골든63 changedDocs 0** · 렌더 골든 14/14 diff 0 · **cohort33 33/33 동일**.
- 변이: 신규 R1-A 4/4 KILLED · 신규 R1-B 4/4 KILLED · 기존 P2-C 10/10 KILLED(최종 트리 재실행). 기존 등록 변이 78건은 최종 트리 재실행 10건 · 동일 소스 SHA 연결 30건 · 소스 변경으로 미재실행 38건(아래 §4에 명시).
- 산출물: 위 §1의 지문·패치 외 `FINAL-GATE-MATRIX.json` — 17,492 B · SHA-256 `7b8e26ffd5b35fdbffdcf66cbc746c2eeec49ce06610e7f764ac1a6996405d0b` (전체 게이트 매트릭스·미해결/정책 대기 목록).

---

## 3. 핵심 진입 파일 목록 (경로 · 바이트 · SHA-256)

경로는 모두 저장소 루트 기준입니다. raw URL은 `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/<path>`.

| 폴더 | 파일 (`<path>`) | 바이트 | SHA-256 |
|---|---|---:|---|
| A | `d03-p2r1-a-f6-correction-20261228/00-P2R1A-F6-REPORT.md` | 29,363 | `f8f3683bff391e7c147203cbba6260fb9ad09e8e8331f6b7be7d360f21faf1ee` |
| A | `d03-p2r1-a-f6-correction-20261228/r1a-from-p2g.patch` | 16,766 | `645b34b98c5e6bb3767e625f8c8f3239c1fc3c75ceca45b1277cce4c803e0352` |
| A | `d03-p2r1-a-f6-correction-20261228/SHA256SUMS.txt` (66항목) | 7,026 | `e802ef4e1c16d62f63c9ecee2849b0cf240bfff04aab27e207636854f79702eb` |
| B | `d03-p2r1-b-rc2-price-20261228/00-R1B-RC2-PRICE-REPORT.md` | 28,579 | `f5ada8ffc8ea3e7141b4f480d47ce77070aac05361b3cbd375c66517413fdf63` |
| B | `d03-p2r1-b-rc2-price-20261228/r1b-from-p2g.patch` | 47,122 | `dda3df1e2004c26cf49cef4b349b042bfc39849cd7a3beef037ec3bacd9578cf` |
| B | `d03-p2r1-b-rc2-price-20261228/SHA256SUMS.txt` (105항목) | 11,183 | `a030ac8477c3af9a58e4a24eb3e0b49790290ca9288519699f162cba579f45ea` |
| C | `d03-p2r1-c-scanner-complete-20261228/00-P2R1C-COMPLETE-SCANNER-REPORT.md` | 35,203 | `c9e941334a76e3990ee26a3ec0fc89a5939579fd3bf510fc76cf89cd7317b71e` |
| C | `d03-p2r1-c-scanner-complete-20261228/p2r1c-scanner-from-v3.patch` | 55,629 | `6ed656f3740e00dc3fc8ef7cb49882c837319706f82a51ade99d0de35fbb2a31` |
| C | `d03-p2r1-c-scanner-complete-20261228/population_scanner.py` | 105,021 | `6a3d4fd997038f497fbe2392810144af40f4cf1ce9aaf61698785ea7ddbf4ae4` |
| C | `d03-p2r1-c-scanner-complete-20261228/readonly-query-plan-v4.sql` | 289,745 | `83cfda1d3549dff0f0bc3261b1e64318d0bc3eab2ebe35bac350299bcb9a0c04` |
| C | `d03-p2r1-c-scanner-complete-20261228/SHA256SUMS.txt` (49항목) | 5,073 | `e46853cc22c77317f6b06a9fbe6e7984432f452976b71ffb8b02d1fd116fcb62` |
| D | `d03-p2r1-d-e2e-browser-20261228/00-P2R1D-REPORT.md` | 28,896 | `a5e07dc19341bb21923a9f5b3f67bc9637fa908a28aeda551db14e537671dae8` |
| D | `d03-p2r1-d-e2e-browser-20261228/r1d-find07-from-r1a.patch` | 14,491 | `3c28e8cdaca5879698436e8565b3e798161a5674e04e5b8b35256975a7b64533` |
| D | `d03-p2r1-d-e2e-browser-20261228/r1d-from-p2g.patch` | 31,257 | `f1414aab1aa24671eec8f83e945a56d57913997e8e04cf9f430c1d3ac1abd003` |
| D | `d03-p2r1-d-e2e-browser-20261228/SHA256SUMS.txt` (104항목) | 10,839 | `01127fec2f02cd648d5459e62f10cbf14f63d0385b51d590fc41c609d12b42f3` |
| G | `d03-p2r1-g-final-integrated-20261228/00-R1G-FINAL-INTEGRATED-REPORT.md` | 29,956 | `b0d98efb90eb85ec07feb779cd3f3812a00a1079588067df1d4ce3de3ac74234` |
| G | `d03-p2r1-g-final-integrated-20261228/FINAL-GATE-MATRIX.json` | 17,492 | `7b8e26ffd5b35fdbffdcf66cbc746c2eeec49ce06610e7f764ac1a6996405d0b` |
| G | `d03-p2r1-g-final-integrated-20261228/cumulative-final-from-head.patch` | 1,323,139 | `fa68613a9fff5d3ffa23e364825d8e6e01cb63d984f8d9b282b0652e173a006d` |
| G | `d03-p2r1-g-final-integrated-20261228/r1-delta-from-p2g.patch` | 78,379 | `06eb6f241cc82b1b224fd9a2c36d5c71d720c6fa48d49c820c47630d314c1b3a` |
| G | `d03-p2r1-g-final-integrated-20261228/SHA256SUMS.txt` (135항목) | 14,228 | `eaaa16f32b55e9b0de2d2f2d708ec00cab2799117f32bd326dfdae5f7aac7434` |
| G | `d03-p2r1-g-final-integrated-20261228/results/final-single-fingerprint.manifest.sha256` | 215,254 | `8d0ba2d35910e05ff49ec59c12f38e85a6933492c684e42ebb4e48ee0d01b72f` |
| G | `d03-p2r1-g-final-integrated-20261228/results/source-files.sha256` | 178,424 | `26570d3c71830f7f51472065c35aaff40cc27f5b25c8ec820d026e5cc66a4bae` |
| G | `d03-p2r1-g-final-integrated-20261228/results/api-dist-files.sha256` | 18,286 | `86ecdb345af82b25e43b5cc141d49c4a471fb6f9ac7badbd27704e61d86e9a6c` |
| G | `d03-p2r1-g-final-integrated-20261228/results/admin-dist-files.sha256` | 9,844 | `fb0853bd87c98cbf5615c377adce31c9cb1d50980eb8dc2f336d4050b5c01945` |

폴더별 전체 파일 목록·해시·크기는 `00-CASE-MANIFEST.json`의 `folders[]`와 각 폴더 `SHA256SUMS.txt`에 있습니다. 나머지 파일(`results/`, `logs/`, `scripts/`, `tests/`, 스크린샷 PNG 등)도 전부 같은 커밋에 포함되어 있습니다.

---

## 4. 투명 공개 — 미재실행 · 정책 대기 · 잔여 항목

감사가 과대평가되지 않도록, **하지 않은 것과 결정되지 않은 것을 먼저** 적습니다.

### 4.1 최종 트리에서 재실행하지 않은 것 (증거 연결만)
1. **기존 등록 변이 78건 중 68건은 최종 트리에서 재실행하지 않았습니다.** 재실행 10건은 P2-C 10/10 KILLED. 30건은 대상 소스 파일 SHA가 최종 트리와 동일해 기존 KILLED 증거를 직접 연결했고, **38건은 소스가 변경되어 기존 증거를 앵커 수준에서 연결할 수 없어 미재실행으로 남겼습니다**(P2-A 계약 자체는 18/18 PASS 재확인). 상세: `results/mutation-mapping-78.json`.
2. **R1-C 조사기 v4는 제품 미통합 별도 도구이므로 R1-G에서 재실행하지 않았습니다.** 동결 결과와 지문만 연결했습니다(R1-C 폴더 자체 증거 참조).
3. **R1-D의 F1 6시나리오 하네스·로컬 Chromium E2E는 최종 트리에서 재실행하지 않았습니다.** 동결 증거를 연결했고, 최종 트리에서는 DB54 정정 시험의 POST 200 전환과 F6 51/51로 HTTP 경로만 재확인했습니다.
4. **R1-C 운영 DB 실행은 0건입니다.** 합성 17,401행 PG18.7 부하 측정까지만 수행했습니다.
5. **실 운영 DB 접속 · 실 DART 수집 · 실 텔레그램 발송 · 외부 AI 호출은 0건**입니다. 모든 시험은 로컬 격리(127.0.0.1) 및 비루프백 egress 차단 환경입니다.

### 4.2 OPEN — 잔여 결함·정책 결정 대기
1. **FIND-07 잔여 보조 캡션 (OPEN)**: A안 패치는 격리 통합됐으나 하단 캡션(`inspector-model.ts:2210` 부근)이 HELD/CONFLICT를 여전히 '금액 미기재'로 셉니다. 제품 채택 전 같은 규칙으로 정리 필요.
2. **F2** 후보 스냅샷 캐시 미저장(성능·OOM 위험, 정확성 영향 없음) — OPEN.
3. **F3** `subject-search` 과거 사명 누락(신원 완전성) — OPEN.
4. **F4** `ACODE="CB_"` 닫는 따옴표 정규식(조건부 파서 위험) — OPEN.
5. **F5** `memoizeGet` 커스텀 헤더 유실(계측) — OPEN.
6. **F7** 수동관계 개요 미노출(표시) — OPEN.
7. **F8** `만기전사채취득` 라벨 특례 소실(표시) — OPEN.
8. **텔레그램 B안**(상태 라벨·조건부 부분합): **미통합**. 기존 골든 14/14 무수정 유지. 채택 시 별도 승인 필요.
9. **공개 API/OpenAPI 문서화 제안**(`amountStatus`·`amountStatusIssues`): 미반영(제안만).
10. **PX-03** 미표제 타 사건 정정표가 현재 사건 표로 귀속되는 관찰: 기준선·최종 동일, PX-03 계약 자체는 PASS(귀속 계층 별도 사안).
11. **RC2 동결 스펙 C01/C02 드리프트**: 합성 eventId의 `rights_issue`에 구체 회차 `1`을 쓰는 동결 fixture 문제 — **결정 대기**. 동결 스펙 무수정·14/16 보존·파생 의미 시험 6/6으로 본래 의미 검증.
12. **DB54 잔여 52 FAIL**(11개 비게이트 파일): P1-C·P2-D 기준선과 동일한 실패 테스트 이름 집합 — 기대 갱신·게이트 편입 결정 대기.
13. **`parse-golden-corpus` 스냅샷 불일치 88건**: P2G 기준선과 동일 목록(신규 0), 기존 스냅샷 미갱신 상태 유지.
14. **`lowestAdjustmentPrice: null` 1필드 기대 불일치**(admin-reports 정정 시험, POST는 200) · **REP-05 original/A 기대 충돌**: 기존(P1-D/P2-G) 사항 그대로.
15. 레거시 행 `lowestAdjustmentPrice` 누락 시 관리자 UI 409 관찰 · S4 `dart_disclosure_issues` 동시 DDL 레이스 기록(수정 안 함).
16. **R1-C v4의 운영 DB 적용**은 별도 승인 대기. **운영 반영 PR·커밋·배포**는 사용자 최종 승인 필요(R1-G는 지문·검증만 수행).

---

## 5. 감사 요청 사항 (v8.32)

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1·§3의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증이 통과하는지, 최종 단일 지문 `8d0ba2d3…`을 `final-single-fingerprint.manifest.sha256`에서 재계산해 일치하는지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 각 수치(51/51, 84/84, 1367/1306/59/2, 372/319/52/1 등)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **R1-A/R1-B/R1-C/R1-D/R1-G 각 트랙의 교정이 v8.31 지적(`EXT-P2-01`~`04`, R1-D, R1-G)을 실제로 닫는지**.
4. **§4의 미재실행·정책 대기·OPEN 항목 분류가 정직하고 타당한지**, 누락된 잔여 결함·위험이 있는지.
5. **통합 패치(`70파일`)의 적용 결과·최종 지문이 재현 가능한지**, 운영 반영 전 추가로 필요한 검증이 무엇인지.

---

## 6. 회신 안내 — 의견 전용 (`approval_issued: false`)

- 이 감사 요청의 회신은 **감사 의견(opinion)** 으로만 부탁드립니다. **승인·합격 판정은 요청하지 않았으며, AI는 승인 권한이 없습니다.** 승인 권한은 사용자 `HK` 단독이며, 제품 반영·운영 배포는 별도 승인 절차로 결정됩니다.
- 권장 회신 형식(자유롭게 조정 가능): 항목별로 **ID**, **심각도**(BLOCKER/MAJOR/MINOR/INFO 또는 해당 체계), **근거**(파일 경로·줄·해시), **재현 방법**, **질문·권고**. 필요하면 `approval_issued` 필드를 넣지 않거나 `false`로 두어 주세요.
- 이 문서 또는 `00-CASE-MANIFEST.json`의 어떤 필드도 승인을 뜻하지 않습니다.

---

## 7. 경로 · 커밋 고정 URL 안내

- **raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/<path>`
- **이 감사 팩** (`d03-p2r1-audit-pack-20261228/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 5폴더**: `d03-p2r1-a-f6-correction-20261228/` · `d03-p2r1-b-rc2-price-20261228/` · `d03-p2r1-c-scanner-complete-20261228/` · `d03-p2r1-d-e2e-browser-20261228/` · `d03-p2r1-g-final-integrated-20261228/`
- GitHub tree 예: `https://github.com/rhk103/DART-/tree/<COMMIT_SHA>/d03-p2r1-audit-pack-20261228`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r1-audit-pack-20261228/00-CASE-MANIFEST.json`

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 5폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r1-audit-pack-20261228 && sha256sum -c SHA256SUMS.txt`
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; 66/105/49/104/135 항목).
