# D-03 P2-R17 최종 감사 요청서 — 외부 독립 기술감사 v8.48

- **case_id**: `D03-P2R17-FINAL-AUDIT-001`
- **선행 케이스**: `parent_case: D03-P2R16-FINAL-AUDIT-001` · `parent_d03_commit: 24be68aa0914f90c99944504d94d284655b35e29` (v8.47 감사 대상 패키지)
- **이 커밋의 git 부모**: `c8daac24d385839629a27b3fe89388ec033a4e0f` — `rhk103/DART-` 현 `main` HEAD(`feat(d03): publish DART-GO-LIVE-01 read-only go-live inventory — dart-go-live-01-inventory-20270101/ (7 files)`). 직전 D-03 게시 커밋 `24be68aa…`(P2-R16, v8.47 대상) 이후 이 커밋 전까지 D-03 `DART-GO-LIVE-01`(완전 읽기 전용 실가동 현황 집계, 7파일, `dart-go-live-01-inventory-20270101/`)이 **별도 게시 커밋 `c8daac24…`** 로 추가돼 있으며, 이번 단일 커밋의 **2,162파일은 전부 `d03-p2r17-*` 경로**입니다(IAAS 항목 0).
- **작성**: 2027-01-01 (Asia/Seoul) — `generated_at_utc`·`generated_at_kst` 실측 시각은 `00-CASE-MANIFEST.json`에 있습니다(실제 시스템 시계 자동 기록).
- **감사 라운드**: **`v8.48`** (`audit_round_target: v8.48` · `audit_round_version: v8.48`)
- **상태**: **`approval_issued: false`** · **`operationalCutoverReady: false`** — 이 문서는 외부 독립 기술감사 `v8.48`에 대한 **감사 의견 요청서**이며, 어떤 승인서·합격 판정도 아닙니다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — 이 감사 팩과 증거 4폴더는 **`D-03` 전용**이며 `IAAS` 자료·코드·폴더와 완전히 분리돼 있습니다(같은 커밋에 IAAS 항목 0).
- **저장소**: `rhk103/DART-` (공개) · **이 감사 팩 경로**: `d03-p2r17-audit-pack-20270101/`
- **단일 커밋**: 이 감사 팩 3파일과 증거 4폴더(합 **2,159파일**)가 **같은 단일 커밋**에 추가됩니다(총 **2,162파일**). 커밋 40-hex SHA는 `hk` 전달 메시지에 있으며, 아래 모든 경로(`<COMMIT_SHA>` 치환)에 사용합니다.
- **대응 감사 의견**: `d03-v847-audit-reply-20270101.txt` — 3,062줄 · 115,616 B · sha256 `4ea6ab98298722558e73b33b51f6f1d018e8ca2f4b2a8bfefb61774bd4f4daa8` (무수정 입력, `parent_d03_commit` `24be68aa…` 고정, 감사 기준 시각 2027-01-01 10:51:08 KST, `approval_issued: false`, `opinion: REWORK_REQUIRED`, `technical_acceptance: NOT_GRANTED`).
- **요청 표준 문구(원문)**: **"안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동에 가장 빠른 최소 경로로 판정·권고해 주세요."**

---

## 0. 자기완결 안내 — 이 요청서만으로 감사를 시작하는 방법

1. **커밋 고정 raw URL 템플릿**: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/{path}`
   - 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r17-audit-pack-20270101/00-CASE-MANIFEST.json`
   - `main` 최신은 쓰지 말고 반드시 hk 전달 메시지의 `<COMMIT_SHA>`로 고정해 주세요.
2. **기계 판독 매니페스트**: `d03-p2r17-audit-pack-20270101/00-CASE-MANIFEST.json` — 4폴더 핵심 진입 파일의 경로·바이트·SHA-256·raw 경로, 폴더별 파일 수·총 바이트, 최종 단일 지문(first/final), 기준선·격리 후보 식별자, v8.47 지적 해소 매핑, 승인 상태, 투명 고지, 생성 시각(UTC·KST).
3. **무결성 확인**: 각 폴더의 `SHA256SUMS.txt`(자기 자신 제외 비순환)로 폴더 전 파일을 검증합니다.
   - `cd <folder> && sha256sum -c SHA256SUMS.txt` (항목 수 **187 / 592 / 24 / 1,352**)
4. **감사 팩 자체 체크섬**: `d03-p2r17-audit-pack-20270101/SHA256SUMS.txt` — `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일 수록, `SHA256SUMS.txt` 자신은 제외(비순환), `sha256sum -c` **2/2 OK**.

---

## 1. 최종 단일 지문과 기준선

| 항목 | 값 |
|---|---|
| **최종 단일 지문 (raw, 최초 선동결 빌드)** | **`4b7218e63e203adf3f6b8c7dcc220d4fce44b7d84c35c08f558c5e86d9349804`** (capturedAt `2027-01-01T12:15:51+09:00`) |
| **최종 단일 지문 (raw, 클린 최종 재빌드)** | **`af01373396ab7fa01fb98256fa59576afde0e21db03b6efad0f961052d618bfe`** (capturedAt `2027-01-01T12:42:13+09:00`) |
| 지문 정의 | `results/final-single-fingerprint-{first,final}.manifest.sha256` 파일의 SHA-256. 각 매니페스트는 소스 트리 추적파일 1,507 + api dist 194 + admin dist 104 = **1,805줄**(214,700 B)의 정렬된 `sha256  path` 목록 |
| raw 최초 ↔ raw 클린 최종 차이 | **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프뿐 — first `version=20270101-1215 commit=d563cd8 buildTime=2027-01-01T12:15:34+09:00` / final `version=20270101-1242 commit=d563cd8 buildTime=2027-01-01T12:42:04+09:00`. 소스 매니페스트는 first=final 동일(`f50f270a…`), admin dist 매니페스트도 first=final 동일(`48f0ac02…`). **이번 라운드에는 별도의 스탬프 정규화 매니페스트 파일을 만들지 않았습니다**(차이는 위 3파일 2토큰뿐임을 매니페스트 대조로 확인). |
| **first/final 정의 · EXT-R8-15 이행** | 최초 클린 빌드(12:15:34 api) 직후 **12:15:51** `first` 매니페스트(소스 1,507 · api dist 194 · admin dist 104 = 1,805줄, 결합 `4b7218e6…`)를 **선동결**하고, 전체 `node --test`는 이 first 산출물에서 실행했습니다. 원복 뒤 클린 재빌드(12:42:04) → `final` 매니페스트(**12:42:13**, `af013733…`). 최종 지문 확보 후 `fs` 페이즈(HTTP·RB)를 실행했습니다. |
| 소스 트리 지문 (1,507파일) | `results/source-files-first.sha256` = `results/source-files-final.sha256` = **`f50f270a3203aa8ee8f47c8c25bc6d06199d1c70aaf30904461593b6c95bd47a`** |
| api dist 지문 (194파일) | 최초 raw `6c76b24518ab5aaecb23d41f118abeae473820a681ecf73504154bf06e59d133` · 클린 최종 raw **`58bd7993e6c9561b91ab06cbc1c09ecbc33230d9a5405e906ec1760240f779a5`** (차이 3파일은 빌드 스탬프뿐) |
| admin dist 지문 (104파일) | **`48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a`** (first=final, admin 소스 무변경·결정적 빌드) |
| **최종 누적 패치 (HEAD → 최종 R17 저장소)** | `d03-p2r17-g-final-integrated-20270101/cumulative-r17-from-head.patch` — **113파일** · 2,588,337 B · **`48682700aeca4226e72cfc690c335f51786daf369c2dbeb34bdc1c680559d076`** |
| R16-G 기준 델타 패치 (R16-G → 최종 R17 저장소) | `d03-p2r17-g-final-integrated-20270101/r17-delta-from-r16g.patch` — **3파일** · 76,435 B · **`925283e6f14ddc818954d3b2fae5e4e848086413a0a7a40175f067ff774bea69`** (= 입력 `r17a-from-r16g.patch`와 바이트 동일) |
| R17-A 단독 패치 (R16-G → R17-A) | `d03-p2r17-a-product-financial-20270101/r17a-from-r16g.patch` — 3파일(수정 2 + 신규 시험 1) · 76,435 B · `925283e6…` |
| R17-B 단독 패치 (r16b-1 가드 → r17b-1 가드) | `d03-p2r17-b-guard-receipt-identity-20270101/r17b-from-r16b.patch` — 1파일(`scripts/rollback_guard.mjs`, 저장소 밖) · 717줄 · 54,371 B · `080a055c3347679df399b5efec78e6241c76440424419197cf9166753d14e478` (`+313/−72`, `git apply -p1` 결과 sha 일치) |
| 입력 R16-G 누적 패치 (HEAD → R16-G) | `d03-p2r16-g-final-integrated-20270101/cumulative-r16-from-head.patch` — 111파일 · 2,531,069 B · `2bdcb5d51d49cca461617186887d6a313e94865dc468cf3e9c1c3c25dbcb6c43` (R16 게시물 `24be68aa…`의 동결 입력, 무수정) |
| 입력 외부 감사 원문 v8.47 | `d03-v847-audit-reply-20270101.txt` — 3,062줄 · 115,616 B · `4ea6ab98298722558e73b33b51f6f1d018e8ca2f4b2a8bfefb61774bd4f4daa8` (무수정) |
| 운영 도구 (제품 패치 미포함) | `d03-p2r17-b-guard-receipt-identity-20270101/scripts/rollback_guard.mjs` — toolVersion **`r17b-1`** · **251,736 B · 3,816줄(LF)** · **`92a1ee18cd1e3b1436aecfb14017746249c279cd06ecd1ca3a107155be4e8015`** (기준 `r16b-1`: 233,899 B · 3,575줄 · `f4e4863aef29073c0931b6c3e9dcb4ae72f57865a65e9fce5e7f8b867d097254`; 동반 소비자 판정기 `scripts/r17b_receipt_consumer.mjs` 10,648 B · `14ba3a3e757a3ff3d0cfd2e3e3643ff3f90f03812720ae46cf02af8851ff73dd`) |
| R17-C 판정기 · 자체시험 · 빌더 | `gate_evaluator_r17.py` 161,255 B · `df4b97929edc8aa7f2be6ad8827ade77e7064fba111f742810572ea639611700` · `gt_self_test_r17.py` 73,861 B · `d6fbb49b5a41189353e40aea09dc7c8271f9cd2aa7268b98fcf9b0a8e956aee7` · `make_final_gate_matrix_r17g.py`(R17-C 원본) 399,840 B · `1d18754ee8086859f4d7a457a8a82550b5c9e07f2b22c1afdd90f3daf3ebf50c` · `r17_http_observation_contract.json` 77,796 B · `77a217e3dfb9b7a146ff2893332a5bbc27d6ccf8a16bb2fd386cefb91dc1e1ee` · `gen_r17_observation_contract.py` 48,195 B · `ad1b8c66d21ab008b643cd6291e1675ed02fdba81df8b4929e8128728fa6ef0f` · `build_assertion_field_mapping_r17.py` 13,057 B · `566f5b7dba239b096593f73a9847f419cf8264491fff8790cf6acc72a93c3731` · `extract_js_assertions.py` 4,537 B · `cab7df246ea53e6346048e24952e84bd53a77f8eeea229b5dc484e4010cfd6c1` · `allpass_scope_check_r17c.py` 5,308 B · `50240a8a35410e33bda65c6b95a7cf048dc23a11cf3170e7abe7dae8e0d89e4b` · `assertion_field_mapping_r17.json` 527,051 B · `3a358e84cc03e9ef00b6f5a4241fb69417b63bfa0622ef6d8dbfabb7420f05ed` |
| R17-G 통합 빌더 · 계약 | `d03-p2r17-g-final-integrated-20270101/scripts/make_final_gate_matrix_r17g.py` 70,443 B · `a127045e8e16f719efcfa608d709e399e8c0cfff617469eb173a0444ee8e5382` · `results/r17g-http-assertion-contract.json` 253,406 B · `2d64164e1044a8fcaa8dafc784633f2d6c0e633c7071d51a9caf99a7663aa4e0` · `results/r17g-http-contract-delta-vs-r17c.json` 9,575 B · `5c32f25f17b01139f04e431791e5d1e56ffe79b19361bd0c67c6201903a2df98` · `results/r17g-http-observation-contract.json` 64,623 B · `cb9b1d3d01e86880d1c70b222d8d111461659999b1d752a8893f55e6154dbd3c` · `results/r17g-http-observation-remap.json` 20,647 B · `e9ac50eac82a04a4a587100dfedde6dffbdb258e578600be576e15142e1d1689` |
| **제품 기준선 (읽기 전용)** | `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` — **이 게시 작업으로 변경 0** (`product_baseline`) |
| **격리 통합 후보 (R17-G)** | commit `d563cd8ae6e8af06040020ccff9ed9da396bb09e` · tree `d98fa61f623b9381c7f5689dc76ec7eb84b0a403` · 추적 1,507 · HEAD 대비 113파일 · R16-G 대비 3파일 · **DDL 0** (`isolatedCandidate` — `results/patch-verification.json`·`FINAL-GATE-MATRIX.json`; **EXT-R6-02 분리 기록**). R17-A 단독 격리 후보 commit은 `98ffbbdc7b492230de059c97353573bfa7a4a470`(동일 tree). |
| 승인 상태 | **`approval_issued: false`** (기술 승인·제품 반영·릴리스 승인 없음) · **`operationalCutoverReady: false`** |

**지문 재계산 방법**: `results/final-single-fingerprint-final.manifest.sha256` 파일을 받아 `sha256sum` → `af013733…`이어야 합니다. 최초 선동결 매니페스트(`…-first.manifest.sha256`)의 `sha256sum` → `4b7218e6…`. 각 매니페스트는 소스(무접두) + `api-dist/` + `admin-dist/` 경로의 1,805줄(214,700 B)입니다.

**패치 적용 확인(보고서·`results/patch-verification.json` 기록)**: `cumulative-r17-from-head.patch`는 제품 HEAD `2d06f523`의 깨끗한 archive에서 `git apply --check` rc 0 → 적용 후 tree `d98fa61f…` = 후보 tree(동일). `r17-delta-from-r16g.patch`는 깨끗한 R16-G(tree `64f14524…`)에 같은 방식으로 적용 → tree `d98fa61f…`. `cumulative-r16-from-head.patch`는 HEAD에서 적용 → tree `64f14524…`. `r17b-from-r16b.patch`는 기준 가드(`r16b-1` `f4e4863a…`)에 적용해 `92a1ee18…` 바이트 동일. 통합 순서는 HEAD archive(1,440) → R16-G 누적 111(1,506) → R17-A 델타 3(1,507) + 운영 가드 r17b-1(저장소 밖 1파일) + R17-C 스크립트 7(저장소 밖), 텍스트 충돌 0 · 수동 병합 0 · **`productTrackedDelta` = 3파일(R17-A만)**, 저장소 밖 운영 도구 1 · 게이트 스크립트 7은 제품 델타와 분리 기록(EXT-R16-M01). 최종 추적 **1,507파일**, HEAD 대비 변경 **113파일**, DDL·SQL 마이그레이션 변경 **0**. 변경 3파일: `artifacts/api-server/src/routes/admin/shared.ts`(`2cd67bce…`) · `artifacts/api-server/src/app.ts`(`a56e5518…`) · 신규 시험 `artifacts/api-server/test/d03-r17a-financial-arithmetic-cost-identity.test.mjs`(`e41445e9…`).

---

## 2. 5폴더 구성과 핵심 결과 요약

| # | 폴더 | 트랙 | 파일 수 | 바이트 | SHA256SUMS | 판정 |
|---:|---|---|---:|---:|---|---|
| 1 | `d03-p2r17-a-product-financial-20270101` | **R17-A** — 산술 제외 해석 최소 EXACT 정당성(`EXT-R16-01`) · 후보 키·선택 목록·복사 비용(`EXT-R16-02`) · FIN-H27 동시 배치 타이머 측정 구간(`EXT-R16-03`) · `MUT-R16A-15` 해소 · F16-01~18 | 188 | 5,477,436 | 187/187 OK (`9943d905…`) | VERIFIED |
| 2 | `d03-p2r17-b-guard-receipt-identity-20270101` | **R17-B** — 운영 가드 `r17b-1`: receipt 예상·실측 관측 분리(`EXT-R16-04`) · 대상 신원 2단계 상태·마감 경계 통일·내구성 분리(`EXT-R16-05`) · `M03`·`M04` · RB-178~192 · 변이 20/20 | 593 | 8,422,944 | 592/592 OK (`fd01202e…`) | VERIFIED |
| 3 | `d03-p2r17-c-gate-assurance-20270101` | **R17-C** — HTTP 원본 관측 1:1 계약 v2(`EXT-R16-06`) · 시간 관계·`EQ_SHA256` 타입·`PAIR_SHA256` 기준선 분리(`EXT-R16-07`) · `M01`·`M02` · CG-41~60 | 25 | 1,975,216 | 24/24 OK (`79ebae97…`) | VERIFIED |
| 4 | `d03-p2r17-g-final-integrated-20270101` | **R17-G** — 3단위 통합·EXT-R8-15 선동결 지문·전체 node 231파일 1,741·골든63 0/0·DB54 372(예외 미승계)·HTTP 11세트 22파일·RB-01~192 193/193·R17-C FULL 39/39·GT-01~66·CG-01~60·`FINAL-GATE-MATRIX.json`(3단위 분리 상태, 단일 `allPass` 키 없음) | 1,353 | 43,302,551 | 1,352/1,352 OK (`8e66185d…`) | COMPLETED |
| | **증거 4폴더 합계** | | **2,159** | **59,178,147** | **2,155항목** | |
| 5 | `d03-p2r17-audit-pack-20270101` (신규 감사 제어 폴더 3파일) | 감사 팩 | 3 | (자기 제외 2파일 체크섬) | 2/2 OK | — |
| | **총계 (단일 커밋)** | | **2,162** | | | |

폴더별 `SHA256SUMS.txt` 항목 수는 **187 / 592 / 24 / 1,352**(합 2,155, 자기 제외 비순환)이며 게시 전 `sha256sum -c` 전건 OK를 확인했습니다. 각 폴더의 자세한 내용은 첫 번째 진입 파일(`REPORT.md` / `REPORT.md` / `REPORT.md` / `00-R17G-INTEGRATED-REPORT.md`)에 있습니다.

> 게시 시 C 폴더에서 `scripts/__pycache__/make_final_gate_matrix_r17g.cpython-312.pyc` 1개(2027-01-01 12:48 생성된 실행 부산물, `SHA256SUMS.txt` 미수록)를 **제외**했습니다(`__pycache__` 금지 규칙). 게시된 C 폴더 파일 수 25 는 24개 체크섬 항목 + `SHA256SUMS.txt` 입니다. 원본 소스 폴더에는 그 pyc 가 남아 있습니다(무수정).

**3단위 최종 상태**: **`R17-A VERIFIED · R17-B VERIFIED · R17-C VERIFIED`** (`FINAL-GATE-MATRIX.json` `unitStates`; 단일 `allPass` 키 부재 — 평가 조건 충족과 업무 안전성·기술 준비도·승인·운영 전환 준비는 분리, `technicalReadiness=businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`). 참고로 R17-C 패키지 자체 보고서의 게이트 단위 상태 표기(`roundUnitStatesSummary`, R16-G 후보 재판정 축)는 `R17-C EVIDENCE_CONDITIONS_MET`이며, R17-G 통합 매트릭스의 최종 3단위 상태는 위와 같습니다.

### R17-A — `d03-p2r17-a-product-financial-20270101/` (`REPORT.md`, `r17a-from-r16g.patch`, `results/*`, `logs/*`, `scripts/*`)

- **`EXT-R16-01` (MAJOR)** — 산술 실패 해석 제외의 최소 EXACT 정당성: `FinancialArithmeticExclusionDisposition` 분류(`classifyFailedSafeSum`) — 모든 항이 음이 아닌 안전 정수면 `PROVEN_ABOVE_SAFE_MINIMUM`, 아니면 `INPUT_PRECISION_UNVERIFIED`. `unprovenArithmeticExclusionCount === 0` 일 때만 최소 EXACT; 아니면 `CONSERVATIVE_ONLY · UNSAFE_INTEGER_SUM · exactnessProven=false`. **일괄 강등 없음**(양의 안전 정수 초과 경로는 EXACT 유지). 신규 증거 필드 `arithmeticExclusionDispositions`·`unprovenArithmeticExclusionCount`·`minimumExactnessBasis`. 독립 BigInt 완전 열거 모델 6케이스 + 고정 시드 60회 무작위 대조 **불일치 0** (`results/ext-r16-01-model-verification.json` `84be17d7…`). F16-05·06·07.
- **`EXT-R16-02` (MAJOR)** — 후보 키 정규화 1회(`canonicalCandidateKeys`, 중복 제거·정렬 비용 예산 차감) · 같은 금액 선택 단위 `Set` 지연 구성·O(1) 조회(`includes` O(K×S) 제거) · 최대 최선값 갱신 복사 비용 계측·예산 차감 · 해석 최소 탐색 부가 비용 차감. 실측 `results/ext-r16-02-cost-benchmark.json` `83905261…` (고립 마이크로벤치 S=200: `includes` 43.68ms vs `Set.has` 0.61ms = 71.99×), `results/ext-r16-02` F16-08~11. 판정·업무 의미 보존(가장 작은 키 우선).
- **`EXT-R16-03` (MAJOR)** — FIN-H27 동시 배치 타이머 측정 구간: 요청 준비 5건 완료 후 `performance.now()` 단조 시계로 전체 시작 → 동시 실행 → 종료, 서버 in-flight 관측. `results/ext-r16-03-timer-measurement.json` `0c9cc569…` (r17a F16-15 wall 74.692ms ≥ max 73.745ms, 서버 최대 동시 점유 5; 수정 전 원본 스크립트 재실행 `r16a-original-timer`에서 19<37 모순 재현).
- **`MUT-R16A-15`** — `NOT_EQUIVALENT → KILLED`, 반례 `results/mut-r16a-15-counterexample.json` `139c0968…` (`jointNameFallbackCounts=2` vs `unresolvedRefCounts=1`).
- **`F16-14`** — 512KB 초과 본문이 500을 반환하던 제품 결함을 `app.ts` 오류 핸들러 +11줄로 **413 + `PAYLOAD_TOO_LARGE`** 로 최소 교정(569,425B 요청 413, 500 0건).
- **시험**: F16-01~13·18 단위 **14/14 PASS**(수정 전 R16-G 기준선 3/14) · 신규 회귀 12파일 **172/172** · HTTP **11세트 91/91 케이스 · 206/206 checks rc 0**(r17a 12케이스 27checks, `missingFieldCount 0` `results/r17a-post/r17a-observation-coverage.json` `d799a12e…`) · `tsc` 4종 rc 0 · 골든63 `changedDocs 0` · 변이 **7/7 KILLED**(`results/mutations-r17a.json` `4df77213…`, 원본 복원 동일 `shared.ts 2cd67bce…`).

### R17-B — `d03-p2r17-b-guard-receipt-identity-20270101/` (`REPORT.md`, `r17b-from-r16b.patch`, `scripts/rollback_guard.mjs`(r17b-1), `scripts/rollback_guard_r16b-1-baseline.mjs`, `results/*`)

- **`EXT-R16-04` (MAJOR)** — receipt schema **v2**(`d03-rollback-guard-finalization-receipt-v2`): `snapshotNowOnDisk*`·`provisionalSnapshotSha256` 제거 → `snapshotObservation { intended, disk, provisional }` — 예상값(`intended.sha256`)·교체 관찰(`disk.replacementObserved`)·실제 원시 바이트 재읽기 지문(`disk.observedSha256`)·재읽기 판정(`MATCH|MISMATCH|UNAVAILABLE|NOT_ATTEMPTED|UNKNOWN`) 분리. 재읽기 실패 시 `observedSha256=null`(예상값으로 채우지 않음). 동반 소비자 판정기 `scripts/r17b_receipt_consumer.mjs`(`14ba3a3e…`)는 미확인·불일치·부재·신원 불일치를 정상 복구로 승격하지 않음.
- **`EXT-R16-05` (MAJOR)** — 단일 불리언 `targetInodeRechecked` 제거 → `identityChecks { initialTargetIdentity, preReplaceTargetIdentity }`(`NOT_ATTEMPTED|MATCHED|MISMATCHED|UNAVAILABLE`) · `durability { tempFileFsyncCompleted, directoryFsyncAfterReplaceCompleted, postReplaceReadbackCompleted, postReplaceReadbackStatus, finalSnapshotDurability, externalConsumerVerificationCompleted:false }` · 마감 경계 `deadlineReachedAt = instant >= deadline` 단일 비교 연산자(`DEADLINE_BOUNDARY_CONTRACT`, 동일 시각 = REACHED → 새 단계 진입 금지, 완료 상태 EXCEEDED).
- **`EXT-R16-M03`** — RB 하네스 `startedAt`을 시험 시작 시점에 기록, `finishedAt`·`elapsedMs`·`timing.orderInvariant`(RB-191). **`EXT-R16-M04`** — RB-175 기능 계약과 성능 임계값(100/200ms) 분리 판정, 역사 최초 실패·재실행 두 파일 보존 + 이번 실행 최초 시도·재실행 둘 다 `rb-175-attempts.json` 보존(RB-192).
- **시험**: 표적 `RB-178~192` **15/15 PASS**(post `69905e35…`·반복 post-r2 15/15·pre 대조 15/15) · 기존 회귀 `RB-01~177` **178/178** = **RB-01~192 193/193** · `IS TRUE CHECK 10/10`(`results/ext-r7-15-check-truth.json` `42647fe6…`) · 변이 **20/20 KILLED**(`results/mutations-r17b/summary.json` `9ae51edc…`, guard·consumer 원본 복원 동일).

### R17-C — `d03-p2r17-c-gate-assurance-20270101/` (`REPORT.md`, `scripts/gate_evaluator_r17.py`, `scripts/gt_self_test_r17.py`, `scripts/make_final_gate_matrix_r17g.py`, `scripts/r17_http_observation_contract.json`, `assertion_field_mapping_r17.json`, `results/*`)

- **`EXT-R16-06` (MAJOR)** — HTTP 업무 단언 ↔ 저장 관측 필드 **1:1 고정 관측 계약 v2** (`scripts/r17_http_observation_contract.json`, schema `d03-r17c-http-observation-contract-v2`): r16a 계열 3세트 10 cases/25 checks · 요구 **177개**(기존 기록 96 / R16-G 미기록 81) + 관계 15개 · 대응표 `assertion_field_mapping_r17.json` **검사 179개 · 조건 1,866행 · `conditionsUnmapped 0`** · 연산자 `EQ·IS_NULL·IN·CONTAINS·NOT_CONTAINS·REGEX_NOT_MATCH·LEN_EQ·RANGE·ALL_ITEMS_EQ/RANGE·MAX_LT·ARRAY_SOME_FIELD_PREFIX·ARRAY_FIELD_SORTED_EQ·EACH_OBJECT_STR_FIELD·ANY_OF_OR` · 관계 `SUM_FIELD_EQ·LEN_EQ·UNIQUE_FIELD·REFS_IN·EQ_NUM·MAX_LE_TARGET` · 신규 위반 코드 `HTTP_OBSERVATION_FIELD_MISSING/TYPE_MISMATCH/VALUE_MISMATCH/RELATION_VIOLATION/KEYS_MISMATCH`·`HTTP_TIME_CONTRACT_VIOLATION`. `detail` 600자 미리보기 절단 제거(`detailFull`·`errorFull`·`fullText`). **R16-G 증거 재판정은 fail-closed 거부**(요구 354 중 162 미기록 → `EVIDENCE_INCOMPLETE`, 오류 395) — 교정 계약이 R16-G 증거를 정직하게 거부함을 확인.
- **`EXT-R16-07` (MAJOR)** — ① 시간 계약: 측정시간 고정값 결박 **0건**, `durationMs`·`durations`·`wallMs` 범위와 관계 `max(durations) ≤ wallMs`(허용오차 0)·`summary.startedAt ≤ summary.finishedAt`. R16-G 실측에서 FIN-H27 동시 5요청 위반(`54>39`, `50>39`) 2건 검출. ② `EQ_SHA256` 타입 구분(109필드: string 100·array 9, 해싱 전 타입 검증, `"123"` vs `123` 차단 자기시험). ③ `PAIR_SHA256` 기준선 분리: `before==after` 불변 관계와 `before==pin` 분리, **36 고정 pin**(18검사×2페이즈) 리터럴 선언, `HTTP_PAIR_BASELINE_MISMATCH`.
- **`EXT-R16-M01`** — `patchScopeClassification`(제품 델타 2 = 제품 추적만, 외부 운영 도구 1·게이트 스크립트 7 분리, `unionEqualsDeltaFiles=false`). **`EXT-R16-M02`** — `reportKeyPathContract`: `patch-verification.json` 에 `applyCheckClassification` 키 **부재**·`cleanApplyVerification` 키 **존재**·3분류는 `logs/apply-check-classification.txt` — `verdict=CORRECTED_IN_R17C_REPORT`.
- **시험**: `FULL 39/39`(동결 R10-G 루트, `results/r17-full-evaluation.json` `3411b867…`) · `GT-01~66 66/66 DETECTED · 82 subcase` · `CG-01~60 60/60 계약 충족`(DETECTED 58 · CG-23 EVALUATOR_ERROR 1 · CG-24 WRONG_TARGET_NOT_COUNTED 1, `results/cg-selftest-r17g.json` `ff1262a2…`) · 신규 CG-41~60 **20/20 검출** · `allPass` 키 0건 · `results/final-gate-matrix-r17g.json` `7030db8b…`.

### R17-G — `d03-p2r17-g-final-integrated-20270101/` (`00-R17G-INTEGRATED-REPORT.md`, `FINAL-GATE-MATRIX.json`, `cumulative-r17-from-head.patch`, `r17-delta-from-r16g.patch`, `results/*`, `logs/*`, `scripts/*`)

- **후보 tree `d98fa61f…`** (추적 1,507 · HEAD 대비 113 · R16-G 대비 3 · DDL 0) · `tsc` 4종 rc 0 · 지문 first `4b7218e6…` → final `af013733…`(1,805줄, 214,700 B).
- **전체 `node --test` 231파일**: **1,741 tests · 1,655 PASS · 75 FAIL · 11 SKIP**(그룹 332/689/390/330) · vs R16-G **added 14(F16) · missing 0 · failNameNew 0 · failCauseNew 0** (`results/full-node-test-summary.json` `775d331c…`, compare `11bb26bc…`) · `--test-force-exit` 미사용, registry ok.
- **지정 회귀 32종 전건 PASS** — 신규 `d03-r17a-financial-arithmetic-cost-identity` **14/14**, 기존 실패 5파일만 R16-G와 동일 (`results/designated-regressions.json` `97b0f766…`).
- **골든63 R16-G → R17-G**: **63/63 · changedDocs 0 · changedFields 0** (`results/golden63-compare-r16g-to-r17g.json` `71ca05f3…`).
- **실 PG 18.7(55485) DB54 51파일**: **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · 배치 20/23/8 · `dart-template` 72/72 · vs R16-G 서명 **strict 52/52 · changedSignatures []** · 예외 **`EXPIRED_NOT_INHERITED`**(R17-G 배치 = 단독 재실행 = R16-G/R15-G/R13-G baseline `3c813bee…`, 역사 R14-G `5fd1dcdb…`) (`results/db54-aggregate-r17g.json` `ab1e96d6…`, `db54-failure-signatures-vs-r16g.json` `8e06a749…`, `db54-signature-transient-confirmation.json` `e4b3fa52…`).
- **HTTP 11세트 × post/fs = 22파일 전건 rc 0**: r17a 12/12(27/27, `missingFieldCount 0`), r16a 7/7(19), r16a-budget3 1/1(3), r16a-budget4 2/2(3), r15a 6/6(15), r14a default 4/4(12), budget3 1/1(4), r13a 14/14(26), r12a 17/17(37), r11a 9/9(19), d10b 18/18(41). **FIN-H27 wall 75.7ms ≥ max 74.4ms**, F16-15 wall 73.07 ≥ max 71.65, 시간 계약 위반 0.
- **HTTP v1 고정 단언 계약 재고정**(`results/r17g-http-assertion-contract.json` `2d64164e…` · 델타 `5c32f25f…`): 기존 10세트 **3,348 필드 단언 3,348/3,348 전건 검증** · **PAIR pin 36/36 재고정** · **정직 델타 13건** = ① `searchSteps` 12건(측정 계측값: R10B-01 6→7 · 02 8→10 · 05 41→65 · 06 5→7 · 07 12→14 · 08 7→9 · OW-H01 7→9 · OW-H04 3→4 · R11-11H 12→14 · ZK-H01/H02/H03 12→14; 판정·상태·금액 필드는 전건 R16-G 계약값과 동일) ② `r16a FIN-H27 C4` 검사명·detail 키(`maxDuration`·`prepareDurations` 추가 — 타이머 교정). r17a 신규 27검사는 구조 단언(검사명 SHA·pass·case pass·observation 존재).
- **관측 계약 v2 재고정**(`results/r17g-http-observation-contract.json` `cb9b1d3d…` · 회계 `e9ac50ea…`): R17-A 실제 레코드 모양 `check.observation {status, durationMs, financial:{fields, fieldPresence}, allWarningCodes, messages:{detail, error}}` 에 맞춰 동일 시나리오 FIN-H21~H26 **98요구를 동일 연산자·기대값·타입으로 1:1 재매핑**(기대 완화 없음). r17a 27검사 관측 계약(요구 162 + 관계 20, 2페이즈) → **요구 324/324 · 관계 40/40 · 누락 0**. R17-A가 r17a에서 재실행하지 않은 시나리오(FIN-H27 idx2/3, FIN-H28, FIN-H29, FIN-H30)의 **79요구는 `NOT CAPTURED`로 공개**하며 검증 완료로 계상하지 않음.
- **운영 가드 `r17b-1`(`92a1ee18…`)** — R17-G 트리 위 **RB-01~192 193/193 post·fs 각각**(`results/rb-r17b-post/r17b-rb.json` `5193569f…` · `rb-r17b-fs` `87049133…`; r17b 15 = RB-178~192) · **IS TRUE CHECK 10/10** · 변이 20/20은 R17-B 패키지 읽기 전용 인용(R17-G 재주입 없음).
- **Chromium 3종**: r6b 15/15 · history 25/25 · identity 20/20 · consoleErrors 전건 `[]` · 대표 스크린샷 `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`(`83282307…`, 131,051 B; 패키지 밖 사본 `/workspace/downloads/d03-r17g-admin-final.png`).
- **게이트**: `FULL 39/39`(`results/r17g-full-evaluation.json` `42a2bb4b…`, evaluator `df4b9792…`) · `GT-01~66 66/66 · 82 subcase` · `CG-01~60 60/60`(R17-C 원본 스크립트 읽기 전용 재실행, `results/cg-selftest-r17c-rerun.json` `350ad7c5…`; detected 58 · EE 1 · WT 1) · `FINAL-GATE-MATRIX.json`(`678413e1…`, 271,914 B, generatedAt `2027-01-01T12:58:53+09:00`, cleanup `12:56:30` 이후) · `unitStates {R17-A: VERIFIED, R17-B: VERIFIED, R17-C: VERIFIED}` · `failClosed.rejected=false`·오류 0 · evidenceInputs 1,345 · **`allPass` 키 0건**(`results/allpass-absence-r17g.json` `ea8d006a…`).
- **무결성·정리**: `SHA256SUMS.txt` 1,352/1,352 OK · 민감정보 스캔 `PASS_0_HITS`(`results/sensitive-scan-r17g.json` `05dbb67f…`) · **PG 55485 FREE**·`postmaster.pid` 없음 · `/workspace/dart` 무변경 · 임시 트리 삭제 후 매트릭스 생성(`results/cleanup.json` `f3e1f942…` · `boundary-check.json` `d184036b…`).

---

## 3. v8.47 지적(`EXT-R16-01`~`07` · `EXT-R16-M01`~`M04` · `MUT-R16A-15`) 및 필수 시험(`F16-01~18` · `RB-178~192` · `CG-41~60`) 해소 매핑

| ID | 심각도 | 지적 요약 | 교정 (실측 증거) | 상태 |
|---|---|---|---|---|
| **EXT-R16-01** | MAJOR | 산술 실패 해석을 제외한 최소 EXACT의 정당성 증명 부족 | R17-A — 사유 분류 `classifyFailedSafeSum`(양의 안전 정수 초과만 `PROVEN_ABOVE_SAFE_MINIMUM`, 비정수는 `INPUT_PRECISION_UNVERIFIED`) · `unprovenArithmeticExclusionCount === 0` 일 때만 최소 EXACT, 아니면 `CONSERVATIVE_ONLY · UNSAFE_INTEGER_SUM` · 일괄 강등 없음. **F16-05·06·07** · 독립 BigInt 모델 60회 무작위 불일치 0 (`ext-r16-01-model-verification.json` `84be17d7…`) · **MUT-R17A-01·02·05 KILLED** | **RESOLVED_PASS** |
| **EXT-R16-02** | MAJOR | 후보 키 작업 예산과 실제 탐색 비용의 비례성 미완성 | R17-A — 후보 키 정규화 1회 비용 차감 · 같은 금액 선택 단위 `Set` 지연 구성·O(1) 조회 · 최선값 갱신 복사 비용 계수·차감 · 잔여 제약·leaf 스캔 비용 차감. **F16-08~11** · 실측 마이크로벤치 `ext-r16-02-cost-benchmark.json` `83905261…` · **MUT-R17A-03·04 KILLED** | **RESOLVED_PASS** |
| **EXT-R16-03** | MAJOR | FIN-H27 동시 요청 총 경과시간 측정 시작점 오류 | R17-A — 준비 5건 완료 후 단조 시계로 전체 시작, 서버 in-flight 관측. **F16-15** — r17a wall 74.692 ≥ max 73.745 · 서버 최대 동시 점유 5 · R17-G FIN-H27 wall 75.7 ≥ max 74.4 · 수정 전 모순(19<37) 재현 `r16a-original-timer` | **RESOLVED_PASS** |
| **EXT-R16-04** | MAJOR | receipt 예상 스냅샷 지문과 실제 디스크 관측값 혼재 | R17-B `r17b-1` — receipt v2 `snapshotObservation { intended, disk, provisional }`, 재읽기 실패 시 `observedSha256=null`·상태 `UNAVAILABLE`, 원시 바이트 해시. 소비자 판정기 신규. **RB-178~181·189** · **MUT-R17B-01·02·04·17·C01 KILLED** | **RESOLVED_PASS** |
| **EXT-R16-05** | MAJOR | 대상 신원 재확인·마감·내구성 상태 관측 구분 부족 | R17-B — `identityChecks` 2단계 상태(초기·교체 직전) · `durability` 분리 · `deadlineReachedAt = instant >= deadline` 단일 경계(동일 시각 REACHED=EXCEEDED). **RB-180~187** · **MUT-R17B-03·05~10·12·14 KILLED** | **RESOLVED_PASS** |
| **EXT-R16-06** | MAJOR | HTTP 4,580개 단언 계약과 실제 제품 검사 조건의 불일치 | R17-C → R17-G — 고정 관측 계약 v2(요구 177+관계 15, 매핑 179검사·조건 1,866행·미매핑 0) · R17-G 재고정: 98요구 1:1 재매핑 · r17a 관측 계약 요구 **324/324**·관계 **40/40**·누락 0 · 미캡처 **79요구 NOT CAPTURED 공개** · **CG-41~51 검출** | **RESOLVED_PASS** |
| **EXT-R16-07** | MAJOR | 성능 관측·타입·게이트 연산자 검증 계약 불완전 | R17-C → R17-G — 시간 계약(고정값 결박 0, `max(durations) ≤ wallMs`, `startedAt ≤ finishedAt`) · `EQ_SHA256` 타입 구분(109필드) · `PAIR_SHA256` 기준선 pin 36 분리(`before==after` vs `pin`). **CG-52~58 검출** · 시간 계약 위반 0 | **RESOLVED_PASS** |
| **EXT-R16-M01** | MINOR | `repoUnion=3`과 제품 델타 2파일의 범위 혼재 | R17-C/G — `patchScopeClassification`: 제품 델타 3(R17-A만) · 외부 운영 도구 1 · 게이트 스크립트 7 · 합집합 분리 · `unionEqualsDeltaFiles=false` · **CG-60** | **RESOLVED_PASS** |
| **EXT-R16-M02** | MINOR | 패치 검증 보고서와 실제 JSON 키 불일치 | R17-C/G — `reportKeyPathContract`: `applyCheckClassification` 부재·`cleanApplyVerification` 존재·3분류는 로그 파일 — `verdict=CORRECTED_IN_R17C_REPORT` | **RESOLVED_PASS** |
| **EXT-R16-M03** | MINOR | RB 시험 결과 `startedAt` 기록 시점 오류 | R17-B — 시험 시작 시점 기록 + `finishedAt`·`elapsedMs`·`order`·`timing.orderInvariant`. **RB-191** · 역사 결함 확인 | **RESOLVED_PASS** |
| **EXT-R16-M04** | MINOR | RB-175 기능 계약과 환경 성능 단언 혼재 | R17-B — 기능 계약과 성능 임계값(100/200ms) 분리 판정·기록, 기대 완화 없음, 최초 실패·재실행 양쪽 보존. **RB-185·186·192** (`rb-175-attempts.json`) | **RESOLVED_PASS** |
| **MUT-R16A-15** | 생존 변이 | 중복 이름 Map 임계값 방어 무력화 | R17-A — 반례 확정·`KILLED`(F16-12) · `mut-r16a-15-counterexample.json` `139c0968…` · F15 시험은 통과(생존 재현) · 변이 7/7 KILLED | **RESOLVED_PASS** |
| **F16-01~18** | 필수 시험 | v8.47 §19.2 R17-A 필수 시험 18건 | R17-A — 단위 F16-01~13·18 **14/14 PASS**(수정 전 3/14) · HTTP r17a 12케이스 27/27 checks(F16-14/15/16/17/18 포함) · 관측 누락 0 | **RESOLVED_PASS** |
| **RB-178~192** | 필수 시험 | v8.47 §19.3 R17-B 필수 시험 15건 | R17-B — 15/15 PASS(post·반복 post-r2·pre 대조) · R17-G `r17b-1` 위 **RB-01~192 193/193 post·fs** · IS TRUE CHECK 10/10 | **RESOLVED_PASS** |
| **CG-41~60** | 필수 음성 대조 | v8.47 §19.4 R17-C 음성 대조군 20건 | R17-C — **20/20 검출**(CG-01~60 합계 60/60 · DETECTED 58 · CG-23 EVALUATOR_ERROR · CG-24 WRONG_TARGET_NOT_COUNTED) · R17-G 동일 60/60 재확인 | **RESOLVED_PASS** |

**v8.47 이전부터 이월된 항목(공개 유지 — 이번 라운드 교정 없음)**: `EXT-R13-13`(기존 변이 122건 미실행·127건 영향도 원장 미갱신 — R17-G는 변이 재주입 미실시, 트랙별 신규 변이 R17-A 7건·R17-B 20건을 읽기 전용 인용) · `EXT-R13-14`(전역 타이머 unref 허용목록 미구현) · `EXT-R13-15` 및 `EXT-R15-11`(전체 독립 무결성·제품 독립 재구성 미완료 — 외부 감사 몫) · `EXT-R13-M04`(identity 정상 대조군 금액 조정 사본) · `EXT-R12-09/10/M01/M02/M05` — 별도 대응 없음(미교정 공개 유지).

---

## 4. 투명 고지 (필수 공개)

감사가 과대평가되지 않도록, **하지 않은 것과 제한된 것을 먼저** 적습니다.

1. **관측 계약 `NOT CAPTURED` 79요구** — R17-A가 관측 스위트(`r17a`)에서 재실행하지 않은 시나리오(FIN-H27 idx2/idx3, FIN-H28, FIN-H29, FIN-H30)의 **79요구는 `NOT CAPTURED`** 로 공개하며 검증 완료로 계상하지 않았습니다(`results/r17g-http-observation-remap.json` `e9ac50ea…`). R17-C v2 계약의 `r16a` 계열 177요구 중 동일 시나리오(FIN-H21~H26) **98요구를 동일 연산자·기대값·타입으로 1:1 재매핑**(기대 완화 없음)했고, r17a 27검사에는 새 관측 계약(요구 162 + 관계 20)을 고정해 2페이즈 전건 검증(**요구 324/324 · 관계 40/40 · 누락 0**)했습니다.
2. **HTTP v1 고정 단언 계약 델타 13건** — ① `searchSteps`(측정 계측값) **12건**이 R17-A EXT-R16-02 비용 차감 강화로 증가해 R17-G 실측값으로 재고정했습니다(`R10B-01 6→7`, `R10B-02 8→10`, `R10B-05 41→65`, `R10B-06 5→7`, `R10B-07 12→14`, `R10B-08 7→9`, `OW-H01 7→9`, `OW-H04 3→4`, `R11-11H 12→14`, `ZK-H01/H02/H03 12→14`). **판정·상태·금액·비율 필드는 전건 R16-G 계약값과 동일**합니다. ② `r16a FIN-H27 C4` 는 타이머 측정 구간 교정(EXT-R16-03)으로 검사명·detail 키(`maxDuration`·`prepareDurations` 추가)가 바뀌어 재고정했습니다(`durations`·`statuses`·`wallMs` 단언은 동일). 단언 ID·키 집합·연산자 구조는 유지(`results/r17g-http-contract-delta-vs-r17c.json` `5c32f25f…`).
3. **PAIR 기준선 pin 36건 재고정** — `PAIR_SHA256` 36개 pin(18검사×2페이즈)은 라운드별 동적 상태 해시라 이번 라운드 관측 before/after 로 재고정했습니다(불변 관계·64-hex·pin 일치 3중 강제, `pairsPinned=36`, `pairsUnchangedOnly=0`). 이는 "그 라운드 관측 기준선과 동일"을 뜻하며 독립 외부 기준선 입증은 아닙니다.
4. **변이 재주입 미실시** — R17-G는 변이를 다시 주입하지 않았습니다. **R17-A 7/7 KILLED**(`mutations-r17a.json` `4df77213…`, MUT-R16A-15 포함) · **R17-B 20/20 KILLED**(`mutations-r17b/summary.json` `9ae51edc…`) 요약은 해당 트랙 패키지 산출물을 읽기 전용으로 인용(sha·killed/survived 확인)한 것입니다. 기존 변이 122건 재실행은 하지 않았습니다(EXT-R13-13 유지).
5. **기존 실패 75건 동일** — 전체 `node --test` 75 FAIL 과 지정 회귀 기존 실패 5파일(`parse-golden-corpus 3/4` · `d03-r5c-history-restore 7/11` · `d03-r6c-history-trust 11/14` · `d03-r7c-history-attribution 3/8` · `d03-r8c-restore-attribution 7/11`)은 R16-G와 동일하며 **신규 실패 0건**입니다(added 14 F16 전부 PASS, missing 0, failNameNew 0, failCauseNew 0).
6. **`DART-GO-LIVE-01` (`c8daac24…`) 별도 게시 완료** — 이 커밋의 git 부모 `c8daac24d385839629a27b3fe89388ec033a4e0f` 는 `DART-GO-LIVE-01` 전체 실가동 현황·차단 항목·검사기 비대화 실측 집계(완전 읽기 전용)를 `dart-go-live-01-inventory-20270101/`(7파일)로 **별도 게시**한 커밋입니다. 이 R17 감사 팩과 폴더·범위가 분리되어 있으며 이번 커밋의 변경에 포함되지 않습니다(IAAS 혼합 0).
7. **DB54 예외 미승계** — R14-G 배치 한정 예외는 만료(`EXPIRED_NOT_INHERITED`)이며 R17-G 라운드는 자체 원본 로그에서 서명을 재도출했습니다(R17-G 배치 = R17-G 단독 재실행 = R16-G/R15-G/R13-G baseline `3c813bee…`, 역사 R14-G baseline `5fd1dcdb…` 상이). vs R16-G 서명은 **strict 52/52 일치**(`changedSignatures []`). DB54 372/319/52/1 · `dart-template` 72/72 · 57014/deadlock 0.
8. **R17-B `r17b-1` 별도 운영 도구 — 패치 미포함 · `operationalCutoverReady: false`** — `scripts/rollback_guard.mjs`는 제품 저장소(`rhk103/dart`) 추적 파일이 **아닌 저장소 밖 운영 도구**입니다. `r17-delta-from-r16g.patch`(3파일)·`cumulative-r17-from-head.patch`(113파일)에 포함되지 않으며, 산출물 `d03-p2r17-b-guard-receipt-identity-20270101/scripts/rollback_guard.mjs`(`r17b-1`, `92a1ee18…`, 251,736 B·3,816줄)와 입력 `r17b-from-r16b.patch`(기준 `r16b-1` `f4e4863a…`에 적용)로 대표합니다. receipt 스키마 v2 는 의도한 계약 변경(breaking)이며, 구 하네스 교차 실행으로 실패가 정확히 그 필드 단언 6건에 국한됨을 보였습니다(`results/rb-r16b-orig-on-r17b/` 12/18).
9. **R17-C 패키지의 R16-G 후보 재판정은 fail-closed** — R17-C 평가기(v2 관측 계약)를 동결 R16-G 증거에 적용하면 r16a 계열 관측 81종/162건 미기록과 FIN-H27 타이머 관계 위반 2건으로 `R16-A EVIDENCE_INCOMPLETE`·`failClosed.rejected=true`(오류 395)가 됩니다. 이는 교정 계약의 정상 동작이며, R17-G 통합 라운드에서 R17-A 관측 레코드 모양에 계약을 재고정해 재평가했습니다. CG-41~60 의 깨끗한 기준선은 합성 캡처(메모리 사본)이며 실제 후보 파일은 무수정임을 CG 결과에 기록했습니다(`baselineIsSyntheticObservationCapture=true`).
10. **`allPass` 0건** — `FINAL-GATE-MATRIX.json`·`results/r17g-full-evaluation.json`·`results/cg-selftest-r17c-rerun.json`·GT 6묶음 등 결정 JSON 어디에도 `allPass` 키가 없습니다(중첩 포함 전수 0건, `results/allpass-absence-r17g.json` `ea8d006a…`). 3단위 상태와 평가 축(`evaluationSucceeded`·`evidenceConsistent`)을 분리하고 `technicalReadiness`·`businessSafetyStatus=NOT_ASSESSED_BY_EVIDENCE_EVALUATOR`, `approvalIssued=false`, `operationalCutoverReady=false`입니다.
11. **지문 정규화 매니페스트 없음** — R17-G는 `first`/`final` raw 매니페스트 2종(1,805줄, 214,700 B)만 생성했고 별도의 스탬프·경로 정규화 매니페스트는 만들지 않았습니다. first↔final 차이는 api dist 3파일의 빌드 스탬프 2토큰뿐임을 두 매니페스트 대조로 확인했습니다(소스·admin 매니페스트 first=final 동일).
12. **R17-A 한계** — 전체 `node --test`(231파일)·DB54 51파일 전수 재실행은 R17-A 트랙에서 하지 않았고(지정 회귀 12파일 172건·HTTP 11세트 206 checks), `r17a_verify`의 pre-fix(baseline) HTTP 자동 재실행은 하지 않았습니다(단위 pre-fix 3/14·`prefix-behavior-probe.json` 으로 수행). `app.ts` 413 핸들러 +11줄은 F16-14 실측이 드러낸 제품 결함 교정이며 DDL·SQL·업무 정책 변경이 아닙니다. `MAXIMUM_BOUND_OVERFLOW`·`INTERMEDIATE_UNREPRESENTABLE` 카운트는 이번 입력 계열에서 0입니다.
13. **R17-B 한계** — `r17b-1` 은 시험 전용 주입 토큰 5종과 고정 시계(`delivery-clock-pin-at-deadline`)를 추가했고 정상 실행에서는 동일 동작합니다. pre 대조는 r16b-1 이 신규 토큰을 지원하지 않아 "토큰 미지원→정상 경로/결함 재현"을 기록한 것입니다. RB-185/186 의 100ms·200ms 는 시험 쪽 분류 기준이며 가드 업무 계약이 아닙니다. `r8c/r7c` 구 하네스 결과 JSON 에는 `guardSha256` 필드가 없어 실행 로그·단일 경로 실행으로 확인했습니다.
14. **C 폴더 `__pycache__` 제외** — 소스 폴더 `d03-p2r17-c-gate-assurance-20270101/scripts/__pycache__/make_final_gate_matrix_r17g.cpython-312.pyc`(2027-01-01 12:48 생성, `SHA256SUMS.txt` 미수록)는 게시에서 제외했습니다(게시 C 폴더 25파일 = 24 체크섬 항목 + `SHA256SUMS.txt`). 소스 폴더 원본은 무수정입니다.
15. **운영 반영 없음** — 제품 저장소·CI/배포·운영 DB·실 텔레그램·AI 호출 무접촉, `IAAS` 무접촉(`iaasTouched:false`). 모든 Node/HTTP 시험 비루프백 egress guard 차단(차단 외 연결 0), Chromium 비루프백 abort.
16. **R17-G 자원·정리** — 정리 전 자원 계정 `results/resource-accounting-pre-cleanup.json`·`resource-samples.jsonl` 보존 · 실행마다 `pg_ctl -m fast stop` rc 0 · **55485 FREE** · `postmaster.pid` 없음 · 임시 루트 `/workspace/.tmp/d03_r17g` 삭제 완료(`results/cleanup.json` `f3e1f942…`, matrixGeneratedAfterCandidateCleanup=true).

### 4.1 그 밖의 한계·승계·변경 공개

- **기준선 분리(EXT-R11-06·M03)** — R17-C FULL 39/39는 동결 **R10-G 증거 기준선**에 대한 평가기 회귀(`evaluatedBaseline=R10-G-FROZEN-EVIDENCE-20261230`, tree digest `bd5f115a…`, 1,676파일, `evidenceCommit=6214bcf5…`, `evaluatorSha256=df4b9792…`)이며 R16-G 후보를 평가하지 않습니다. R17-G 통합 매트릭스의 후보 검증 실측은 `currentCandidateVerification`·`unitStates`에 분리 기재했습니다(`evidenceRootId=R17-CURRENT-CANDIDATE`, `candidateStage=R17`, `builder=make_final_gate_matrix_r17g.py` `a127045e…`).
- **R17-C 패키지와 R17-G 패키지의 산출물 구분** — R17-C 패키지의 `results/r17-full-evaluation.json` `3411b867…`·`cg-selftest-r17g.json` `ff1262a2…`·`final-gate-matrix-r17g.json` `7030db8b…`(383,946 B)는 R17-C 시점 산출이며, R17-G 패키지의 `results/r17g-full-evaluation.json` `42a2bb4b…`·`cg-selftest-r17c-rerun.json` `350ad7c5…`·`FINAL-GATE-MATRIX.json` `678413e1…`(271,914 B)는 R17-G 최종본입니다. R17-G 통합 빌더 `scripts/make_final_gate_matrix_r17g.py`(`a127045e…`, 70,443 B)는 R16-G 통합 빌더와 R17-C 게이트 단위 빌더(`1d18754e…`)를 승계해 이번 라운드 증거용으로 새로 작성한 스크립트이고, CG-01~60 은 R17-C 원본 스크립트를 읽기 전용 재실행했습니다(`scripts/r17c_gate_unit_make_final_gate_matrix_r17g.py`).
- **R17-A 시험 계보** — 신규 단위시험 `d03-r17a-financial-arithmetic-cost-identity.test.mjs`는 esbuild 로 `shared.ts` 실제 제품 함수를 호출(DB·네트워크 없음)하며, 선동결 dist(298파일 = api 194 + admin 104)는 통합 HTTP·Chromium·DB54 대상입니다.
- **민감정보 스캔 화이트리스트(R17-G)** — 저장소 공용 시험 더미 상수(`dart-test-session-secret`·`r6b-browser-token` 등)와 제품 시험 픽스처의 루프백 더미 DB URL(사용자명=비밀번호)만 예외이며 실제 생성 PG 비밀번호·토큰 히트 0건(`results/sensitive-scan-r17g.json` `05dbb67f…`).
- **사전 게시 안전 스캔(감사 팩 작성자)** — 게시 대상 5폴더 2,162파일 전수 스캔 **`PASS_0_HITS`**(공인 IPv4 0 · 개인 키·토큰 0 · 숨김·`.zip`·심볼릭 링크 0 · `IAAS` 경로 0; 오탐 분류는 `00-CASE-MANIFEST.json` `pii_secret_scan` 참조).

---

## 5. 감사 요청 사항 (v8.48)

**요청 표준 문구(원문)**: **"안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동에 가장 빠른 최소 경로로 판정·권고해 주세요."**

아래 관점에서 독립 검토 의견을 부탁드립니다. (권고·지적·질문 전부 환영)

1. **무결성**: §1의 해시가 실제 파일과 일치하는지, `SHA256SUMS.txt` 비순환 검증(187/592/24/1,352 + 감사 팩 2/2)이 통과하는지, 최종 단일 지문 first `4b7218e6…`·final `af013733…`(1,805줄, 214,700 B)을 매니페스트에서 재계산해 일치하는지, api dist first/final 차이가 3파일 빌드 스탬프뿐인지.
2. **게이트 주장 대비 증거**: `FINAL-GATE-MATRIX.json`의 각 수치(후보 tree `d98fa61f…`·추적 1,507·HEAD 대비 113·R16-G 대비 3·DDL 0·api dist 194·admin dist 104·전체 231파일 1,741건 1,655P/75F/11S·신규 실패 0·추가 14·골든63 0/0·DB54 372/319/52/1·dart-template 72/72·예외 미승계·HTTP 11세트 22파일·3,348/3,348 단언·PAIR pin 36/36·델타 13·관측 계약 324/324·관계 40/40·NOT CAPTURED 79·RB-01~192 193/193·IS TRUE CHECK 10/10·Chromium 15/25/20·변이 R17-A 7/7·R17-B 20/20·GT-01~66 66/66(82 subcase)·CG-01~60 60/60·`allPass` 키 부재·`evidenceInputs` 1,345)가 같은 폴더 `results/`·`logs/` 증거 파일과 대응하는지, 과장·누락이 없는지.
3. **v8.47 MAJOR 7건(`EXT-R16-01`~`07`)이 실제로 닫혔는지**: 산술 제외 최소 EXACT 정당성·비용 비례성·타이머 측정 구간(R17-A), receipt 예상·실측 분리·신원 2단계·마감 경계(R17-B), HTTP 관측 1:1 계약·시간·타입·PAIR 기준선(R17-C/G). 특히 `EXT-R16-06`의 관측 계약 재고정(98요구 재매핑)과 **NOT CAPTURED 79요구 공개**가 기대 완화 없이 정직한지, HTTP v1 델타 13건(`searchSteps` 12건·FIN-H27 C4 1건)과 PAIR pin 36건 재고정이 타당한지.
4. **R17-B·R17-C 각 트랙의 교정과 `MUT-R16A-15` 해소, 필수 시험 F16-01~18·RB-178~192·CG-41~60 이 타당한지.** `r17b-1` receipt v2 의 예상/관측 분리·소비자 판정기가 실패를 정상 복구로 승격하지 않는지, `deadlineReachedAt = instant >= deadline` 경계 계약 선택이 일관된 계약으로 명시되었는지, §4의 투명 고지와 §4.1이 정직하고 타당한지, 누락된 잔여 결함·위험이 있는지.
5. **미교정·미반영 공개 항목(`EXT-R13-13`·`14`·`15`·`M04`, `EXT-R15-11`, §3 하단·§4)** 의 분류와 잔여 위험 평가, 후속 우선순위 제안.
6. **통합 패치(113파일)의 적용 결과·최종 지문이 재현 가능한지**, **실가동에 가장 빠른 최소 경로**로 진행하기 위해 지금 반드시 고쳐야 할 안전 경계 항목과 후속 백로그로 분리할 비차단 항목을 구분해 권고해 주세요. 운영 반영 전 추가로 필요한 검증이 무엇인지 함께 조언해 주세요.

**보고서 형식 (요청)**: 기존처럼 **상세한 기술 감사 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성**해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-P2R17-FINAL-AUDIT-001",
  "audit_round": "v8.48",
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
- **이 감사 팩** (`d03-p2r17-audit-pack-20270101/`):
  - `00-CASE-MANIFEST.json`
  - `01-AUDIT-REQUEST.md` (이 문서)
  - `SHA256SUMS.txt` (위 2파일 비순환 체크섬)
- **증거 4폴더**: `d03-p2r17-a-product-financial-20270101/` · `d03-p2r17-b-guard-receipt-identity-20270101/` · `d03-p2r17-c-gate-assurance-20270101/` · `d03-p2r17-g-final-integrated-20270101/`
- 커밋 고정 예: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-p2r17-audit-pack-20270101/00-CASE-MANIFEST.json`
- `d03-p2r17-audit-pack-20270101/00-CASE-MANIFEST.json`의 `folders[].entry_files[].raw`에는 모든 핵심 진입 파일의 커밋 고정 raw 링크(`<COMMIT_SHA>` 자리표시자)가 들어 있습니다. `tree` 링크가 아니라 raw 링크를 사용해 주세요.

`<COMMIT_SHA>`에는 `hk` 전달 메시지의 40-hex 커밋 SHA를 사용해 주세요(증거 4폴더 + 감사 팩이 모두 같은 커밋). 커밋은 자기 자신의 SHA를 담을 수 없으므로 이 문서와 매니페스트에는 자리표시자만 있습니다.

---

## 8. 체크섬

- `SHA256SUMS.txt`는 `00-CASE-MANIFEST.json`과 `01-AUDIT-REQUEST.md` 2파일을 나열하며 자기 자신은 제외합니다.
- 검증: `cd d03-p2r17-audit-pack-20270101 && sha256sum -c SHA256SUMS.txt` → **2/2 OK**
- 각 증거 폴더도 같은 방식으로 검증합니다 (`cd <folder> && sha256sum -c SHA256SUMS.txt`; **187 / 592 / 24 / 1,352** 항목).
- 감사 팩 3파일: `00-CASE-MANIFEST.json` · `01-AUDIT-REQUEST.md` · `SHA256SUMS.txt`.
