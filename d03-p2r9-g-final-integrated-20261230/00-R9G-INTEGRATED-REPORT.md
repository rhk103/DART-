# 🧩 D-03 P2-R9-G — 최종 단일 지문 통합 검증 보고서 (R9-A + R9-B + R9-C, R8-G 기준선)

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R9-G
- 범위: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223`(tree `95eee996…`) + `cumulative-r8-from-head.patch`(`4d9373b8…`, 99파일) = R8-G 위에 **R9-A(2파일) → R9-B(3파일) → R9-C(1파일 `scripts/rollback_guard.mjs`, 저장소 밖 운영 도구)** 을 격리 트리 `/workspace/.tmp/d03_r9g/dart`에 **겹침 0 무충돌 통합** → 단일 최종 트리에서 정적·빌드·4값 결합 지문·전체/지정 회귀·실 PostgreSQL 18.7(`127.0.0.1:55461`)·Chromium·신규 변이 48건 전수 → `FINAL-GATE-MATRIX.json`(G01~G34)
- **EXT-R8-15 반영(핵심 변경)**: 최초 클린 빌드(13:42:17) 직후 **변이 재빌드 전에 지문 `first` 매니페스트를 즉시 선동결**하고 api/admin dist를 읽기전용 사본(`dist-first-frozen/`)으로 동결했다. **전체 `node --test`·골든63·DB54·Chromium·지정/PG 회귀 전부가 이 `first` 산출물에서 실행**됐고, 변이 48건 원복 뒤 클린 최종 빌드(14:13:31)의 지문 `final`과 대조해 **스탬프 정규화 194/194 일치 = first raw** 를 확인했다.
- 입력 패치(브리프 값과 sha256 일치·무수정):
  - 기준선 R8-G 누적 `cumulative-r8-from-head.patch` — 99파일, 2,057,631 B, `4d9373b8eabf624d94f8172ca7570d3281dbc666aef9875318ef1f5e19f6f3d4`
  - R9-A `r9a-from-r8g.patch` — 2파일, 51,364 B, `2ce8385a04b2cda9595b79ff586a36d039fe3e4269b4fd8d364fd561cd0910d1`
  - R9-B `r9b-from-r8g.patch` — 3파일, 63,282 B, `8a7922b73b3a33600ca48abc8726a561c7d3a7a44538ad4fa4529a733cc24d46`
  - R9-C `r9c-from-r8g.patch` — 1파일(`scripts/rollback_guard.mjs`), 38,699 B, `c35f46120d0369c685b8595843659af8e56b9525822a4265ade54013f89163a5` + 기준 가드 `r8c-1`(`34db540e…`) → 결과 `r9c-1`(`dcbb8f84…`)
  - 감사 원문 v8.39 `d03-v839-audit-reply-20261230.txt` `9950a5cc…` (대조용)
- 산출물: `/workspace/downloads/d03-p2r9-g-final-integrated-20261230/`(자기 제외 비순환 `SHA256SUMS.txt`) · 대표 스크린샷 `/workspace/downloads/d03-r9g-admin-final.png`(sha256 `e2820074f86f57120b1e3f9943cb7a99fc0c17608c3f3c6bc58bf8d62f2788f3`)
- 샌드박스: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`, PGDG/Debian 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개) **`127.0.0.1:55461`**, role/db `r9g_test`, 45테이블 리셋, 비루프백 egress preload 차단, 로컬 Chromium(headless shell), 임시 루트 `/workspace/.tmp/d03_r9g`(완료 후 삭제·잔여 0·포트 FREE)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | `p0`(HEAD archive, 1,440) → `r8g`(99파일, 1,494) → `r9a`(2) → `r9b`(3) → 운영 가드 `r9c-1`(1, 저장소 밖 `scripts/rollback_guard.mjs`). 전 단계 `git apply --check` rc 0. **R9 3패치 파일 겹침 0**(R9-A `parse/financial-fact-identity.ts` + ZH 시험 · R9-B `routes/admin/power-map.ts`·`routes/admin/shared.ts` + R8-B 시험 · R9-C `scripts/rollback_guard.mjs` = 고유 6파일). 추적 **1,495파일**, HEAD 대비 변경 **100파일**(R8-G 99 + 신규 ZH 시험 1), DDL/SQL 변경 **0** |
| 산출 패치 | **`r9-delta-from-r8g.patch`** 5파일 · 114,646 B · `ba27aff82f688e3782b00f3763d7e95dd642aac1553fa82e743dc26dafa98dc7`(바이트 = R9-A 51,364 + R9-B 63,282 정확히 일치; R9-C는 운영 도구로 별도) · **`cumulative-r9-from-head.patch`** 100파일 · 2,124,074 B · `9135b494155884db17b3944b91e39fb00965e5782b79948eb555e87845199714`. 깨끗한 R8-G에 delta 적용 → `diff -rq` **0줄** · 깨끗한 HEAD에 cumulative 적용 → `diff -rq` **0줄** · 기준 r8c-1 가드에 r9c 패치 적용 → `dcbb8f84…` 바이트 동일 |
| 정적·빌드 | 루트 `tsc --build` · 루트/api/admin `tsc --noEmit` **전부 exit 0 (0B)** · api `node ./build.mjs` exit 0 **194파일**(최초 클린 `13:42:17 version=20261230-1342 commit=b2e3ffe`, 원복 뒤 클린 1차 `14:13:26`, 클린 최종 `14:13:31`) · admin `vite build` exit 0 **104파일**(R8-G와 매니페스트 동일 `48f0ac02…` — admin 소스 무변경) |
| 결합 지문 4값 | 1,793파일(소스 1,495 + api dist 194 + admin dist 104). **raw first(선동결)** `0b5a00b9…` · **raw final** `bcce74d5…` · **스탬프 정규화** `0b5a00b9…`(= first raw, 194/194) · **경로+스탬프 정규화** `1d35c400…`(경로 의존 api dist 58파일, admin 0) · `manifest-contract-check.json` **allPass true** · 동결 사본 `dist-first-frozen` api 194/admin 104 무변경 재확인 |
| 전체 `node --test` | 4분할(219파일) 합계 **1,569 tests · 1,499 PASS · 59 FAIL · 11 SKIP**(= R8-G 1,551/1,481/59/11 + ZH 18). 실패 59건 이름 multiset R8-G와 **diff 0**(신규 0·해소 0), 추가 19명 = ZH 18 + `R8B-03` 1명 개명(R9-B 새 계약) · 누락 1 = 그 개명 전 이름. **`--test-force-exit` 미사용**, `check_force_exit_registry.py` ok=true(219=219, errors []) |
| 지정 회귀 | **ZH 18/18** · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 1/1(14 단언 diff 0) · parse-golden-corpus 3/4(기존 불일치 88 동일) · R5-C 11/11 · R6-C 14/14 · R7-C 8/8 · R8-C 11/11 · **골든63 changedDocs 0 · changedFields 0** |
| 실 PG18.7 `DB54` 51파일 | **372 tests · 319 PASS · 52 FAIL · 1 SKIP** · **`dart-template 72/72 PASS`** · timedOut 0 · `57014` 0 · `deadlock` 0 · 타이머 unref 70건 · egress 차단 39건 · **배치별 서버 로그 3종 보존**(13:51:53 / 13:55:41 / 13:58:24) |
| DB54 시그니처 vs R8-G | 실패 이름 **52/52 동일**(신규 0·해소 0) · strict 51/52 · 날짜정규화 51/52 — 1건(`admin-power-map-api` test 6 `세력지도 대량 응답…`)은 R8-G §4.2에서 규명된 **기존 비결정 실패시험**: 이번 실행은 `assert.ok(edge)` 서명(R8-G 실행은 `strictEqual '…100' vs '…501'`), 두 서명 모두 같은 기존 실패의 변동임(§4.2 투명 고지) |
| R9 회귀 | **r9b_verify 15/15·42/42**(HTTP 85, egress 0) · **r8b_verify 18/18·65/65**(R9-B 갱신 사본, HTTP 81) · **FC 16/16·65/65** · **M05 5/5·12/12** · **W+W2 33/33·172/172** · **r6b 20/20·70/70** · **r3b 22/22·104/104** · **r2b 26/26·111/111** · **F6 51/51**(17/17/17) · **F1 76/76**(9·11·14·15·9·6·12) · **unit-admin 358/358** · **RB-35~55 21/21**(r9c-1 가드 `dcbb8f84…`) · **RB-01~16(+09b) 17/17** · **RB-17~34 18/18** · **HT-01~22 22/22**(knownLimit HT-17) · **H 14/14·113/113** · **R6C 4/4·34/34** · **롤백 호환 22/22** · **IS TRUE CHECK 10/10**(기존 CHECK 9/10) · **R8-B 저장소 시험 실PG 9/9** · **`r8c_route_verify` 9/10** — 유일 실패 **R8C-R08**(구 기대값 "power-map 복원 409" → 실제 **200**; R9-B EXT-R8-08 교정의 의도된 전환, 신규 r9b_verify R9B-01~07이 새 계약 실측 — 투명 기재) |
| Chromium 관리자 종단 | **R6-B 15/15**(console 0 · 비루프백 8차단 · 92.2s) · **이력 25/25**(console 0 · 4차단 · 91.9s) · **identity 20/20**(console 0 · 12차단 · 92.6s) · 대표 `d03-r9g-admin-final.png` |
| 변이(전수 재실행) | **R9-A 20/20 + R9-B 13/13 + R9-C 15/15 = 48/48 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 전건 원복(소스 `git diff` 0줄·작업 트리 clean · `shared.ts e2cca166…`/`power-map.ts d722c3e9…`/`financial-fact-identity.ts 0edfab8d…`/가드 `dcbb8f84…` 동일) · 원복 뒤 클린 재빌드 2회·스탬프 정규화 = first raw · 최종 sanity 전건 PASS |
| 경계·정리 | `/workspace/dart` HEAD·tree·status 무변경 · 동결 8폴더(총 3,229줄) `sha256sum -c` FAILED 0 · 입력 7종 sha 일치 · PG 종료 · **포트 55461 FREE** · `/workspace/.tmp/d03_r9g` 삭제 완료(잔여 0) |

---

## 1. 통합 트리·패치 계보

### 1.1 커밋 계보 (격리 트리 `/workspace/.tmp/d03_r9g/dart`, 작업 후 삭제)

| 순서 | 태그 | 커밋 | 내용 | 파일 |
|---:|---|---|---|---:|
| 0 | `p0` | `4b4f4c7` | 제품 HEAD `2d06f523` 깨끗한 `git archive` | 1,440 |
| 1 | `r8g` | `5bd44f8` | `cumulative-r8-from-head.patch` (`4d9373b8…`, 99파일) | 1,494 |
| 2 | `r9a` | `279ff91` | `r9a-from-r8g.patch` (`2ce8385a…`, 2파일) | 1,495 |
| 3 | `r9b` | `b2e3ffe` | `r9b-from-r8g.patch` (`8a7922b7…`, 3파일) | 1,495 |
| 4 | `r9c(ops)` | (저장소 밖) | `r9c-from-r8g.patch` (`c35f4612…`, 1파일) — 기준 `r8c-1` 가드에 적용 → `dcbb8f84…` | — |

- 최종 격리 후보: commit `b2e3ffec8a46c6a5fd2e48170ede8b2e7e816ef6` · tree `d1cab9cdfec8e688d70c3ebf43c1f40a0a7b7454`. 제품 기준선 `productRepo`(HEAD `2d06f523…` · tree `95eee996…`)와 명확히 분리 기록(`results/patch-verification.json` — EXT-R6-02).
- HEAD 대비 변경 **100파일** = R8-G 99 ∪ R9 5파일 중 4파일은 R8-G가 이미 변경한 파일(parse identity·shared·power-map·R8-B 시험) + 1파일 신규(`d03-r9a-finance-scope-zh.test.mjs`). 삭제 0. DDL·SQL 변경 **0**.
- R9 3패치 파일 집합 교집합 **0** — R9-A: `parse/financial-fact-identity.ts` + ZH 시험(신규) / R9-B: `routes/admin/power-map.ts`·`routes/admin/shared.ts` + `test/d03-r8b-admin-financial-scope.test.mjs`(R8B-03 새 계약 갱신) / R9-C: `scripts/rollback_guard.mjs`(저장소 추적 파일 아님 — 운영 도구).
- **R9-C 가드의 위치(투명 고지)**: `scripts/rollback_guard.mjs`는 저장소에 없는 운영 도구다(R8-G 산출물에서도 `scripts/` 폴더의 별도 파일이었고 delta/cumulative 패치에 포함되지 않았다). 이번에는 기준 r8c-1 가드에 r9c 패치를 적용해 `r9c-1`(`dcbb8f84…`)을 만들고 `scripts/rollback_guard.mjs`로 산출물에 포함했다. 누적/델타 패치는 **저장소 추적 100/5파일**만 담고, 가드는 `r9c-from-r8g.patch` + `scripts/rollback_guard.mjs`로 대표한다.

### 1.2 산출 패치

| 패치 | 기준 → 대상 | 파일 | 바이트 | sha256 | 검증 |
|---|---|---:|---:|---|---|
| **`r9-delta-from-r8g.patch`** | R8-G → 최종 R9-B(저장소) | **5** | 114,646 | **`ba27aff82f688e3782b00f3763d7e95dd642aac1553fa82e743dc26dafa98dc7`** | 깨끗한 R8-G(HEAD archive + cumulative-r8)에 `apply --check` rc 0 → 적용 → `diff -rq` **0줄** |
| **`cumulative-r9-from-head.patch`** | HEAD `2d06f523` → 최종 R9-B(저장소) | **100** | 2,124,074 | **`9135b494155884db17b3944b91e39fb00965e5782b79948eb555e87845199714`** | 깨끗한 HEAD에 `apply --check` rc 0 → 적용 → `diff -rq` **0줄** |
| `r9c-from-r8g.patch`(입력, 가드 1파일) | r8c-1 → r9c-1 | 1 | 38,699 | `c35f4612…` | 깨끗한 R8-G+기준 가드에 적용 → `scripts/rollback_guard.mjs` = `dcbb8f84abd8310d8397d05cce0128e658bcfb2ffd11bfca3163dfaeb4fc523b` (작업 가드와 `cmp` 일치) |

- delta 바이트 114,646 = R9-A 51,364 + R9-B 63,282 의 정확한 합. delta 파일 목록 = R9-A ∪ R9-B(5파일).
- 검증 로그: `logs/delta-diff.txt`(0B)·`logs/cum-diff.txt`(0B)·`logs/apply-check-{r8g,r9a,r9b,r9c}.log`·`logs/r9c-guard-apply.txt`.

---

## 2. 정적·빌드·지문 4값 (EXT-R8-15)

### 2.1 정적·빌드

| 항목 | 명령 | 결과 | 로그 |
|---|---|---|---:|
| 루트 tsc build | `tsc --build` | exit 0 (0B) | `logs/tsc-root-build.log` |
| 루트 tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-root.log` |
| api tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-api.log` |
| admin tsc | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-admin.log` |
| api build (최초 클린) | `node ./build.mjs` | exit 0, dist **194**파일. `version=20261230-1342 commit=b2e3ffe buildTime=2026-12-30T13:42:17+09:00` | `logs/build-api.log` |
| admin build | `vite build --config vite.config.ts` | exit 0, dist/public **104**파일(매니페스트 sha `48f0ac02…` = R8-G admin과 동일 — admin 소스 무변경·결정적 빌드) | `logs/build-admin.log` |
| 변이 원복 뒤 클린 1차 | `node ./build.mjs` | exit 0, 194파일, `buildTime=2026-12-30T14:13:26+09:00` | `logs/build-api-clean1.log` |
| 변이 원복 뒤 클린 최종 | `node ./build.mjs` | exit 0, 194파일, `buildTime=2026-12-30T14:13:31+09:00` | `logs/build-api-final.log` |

- api dist 194파일 = R8-G와 동일 개수(R9 변경 모두 기존 번들에 포함, 새 엔트리 없음).

### 2.2 결합 단일 지문 (`results/fingerprint-separation.json`, `manifest-contract-check.json`, `fingerprint-timeline.jsonl`, `first-frozen-integrity.json`)

| 대상 | 파일 | 지문(매니페스트 sha256) | 매니페스트 |
|---|---:|---|---|
| 소스 트리 (`git ls-files`) | 1,495 | **`42a47c0ecf0dc472d962cb995a3588759e6872bc78403d26fc17e9998935941d`** (first=final) | `results/source-files-{first,final}.sha256` |
| api dist 최초 클린(선동결) raw | 194 | `7b727874d1a823c1506adfb77b6357df020eebc6838423324a5d479796c83c20` | `results/api-dist-files-first.sha256` |
| api dist 클린 최종 raw | 194 | `9c4b3de842551f75e7bcc32af09dee5d739282325254acce30c99da357bbbda3` | `results/api-dist-files-final.sha256` |
| admin dist | 104 | `48f0ac02dd6f90942a48b5869b761fc8e473fa74d3a96ae052e4726be2c0b02a` | `results/admin-dist-files-{first,final}.sha256` |
| **결합 1계층 — raw first(최초 클린 선동결, 13:42:44)** | 1,793 | **`0b5a00b90c7c383f46cb706ae1ada0dbba49d54bec4cb87b99b8bca1d630d1e9`** | `results/final-single-fingerprint-first.manifest.sha256` |
| **결합 1계층 — raw final(클린 최종, 14:13:40)** | 1,793 | **`bcce74d50c232a2201e1916dab7282183fcbeb6f49851c7d1d74d87c26e74917`** | `results/final-single-fingerprint-final.manifest.sha256` |
| **결합 2계층 — 스탬프 정규화** | 1,793 | **`0b5a00b9…`** (= first raw) | `results/final-single-fingerprint-normalized.manifest.sha256` |
| **결합 3계층 — 경로+스탬프 정규화** | 1,793 | **`1d35c4001376e962bc96293e6ac4603db0851034f9ced2bc530a4f3a36941096`** | `results/final-single-fingerprint-pathstamp-normalized.manifest.sha256` |

- raw 차이는 **api dist 3파일**(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 빌드 스탬프 2토큰(`version=YYYYMMDD-HHMM`, `buildTime=ISO8601+09:00`)뿐 — 스탬프 정규화 후 **194/194 일치**, 결합 2계층 = first raw. 두 빌드 모두 `commit=b2e3ffe`.
- 3계층은 api dist에서 빌드 루트 절대경로 토큰(`/workspace/.tmp/d03_r9g/dart`)을 포함하는 **58파일**을 `<BUILD_ROOT>`로 치환하고 스탬프 2토큰을 정규화(admin dist 경로 의존 0). 정규화 범위는 토큰뿐이며 가격·금액·권한·분기·fixture·단언은 치환하지 않았다(`notNormalized`).
- **EXT-R8-15 이행(이번 라운드의 핵심)**:
  1. 최초 클린 빌드(`13:42:17`) 직후 **13:42:44** 첫 번째 명령으로 `first` 매니페스트 4종을 채취(`capture_fp.py first`) → `fingerprint-timeline.jsonl`에 `first 13:42:44`.
  2. 즉시 api/admin dist를 **읽기전용 사본** `dist-first-frozen/`으로 복사(`chmod -R a-w`)하고 사본 해시 = first 매니페스트 일치 확인.
  3. 이후 **변이 이전의 모든 시험**(전체 `node --test`, 골든63, DB54, 지정 회귀, PG/HTTP 회귀, Chromium 3종)은 이 `first` 산출물이 있는 트리에서 실행했다. 변이 48건은 그 뒤에만 실행됐고, 동결 사본은 손대지 않았다.
  4. 변이 원복 후 클린 재빌드 2회(14:13:26 → 14:13:31) → `final` 매니페스트 채취(14:13:40).
  5. **동결 무결성 재확인(14:16:57)**: `dist-first-frozen` api 194/admin 104 파일을 first 매니페스트와 재대조 → 불일치 0 (`results/first-frozen-integrity.json`).
  6. first↔final 대조: raw는 스탬프 3파일 차이뿐, 스탬프 정규화 194/194 일치 = first raw.
- **계약 검사**(`manifest_contract_check_r9g.py`): 네 결합 매니페스트 각각 1,793줄 · `64hex␠␠path␤` 문법 · BOM/CR 0 · LF only · EOF LF 1 · 경로 1,793 유일 · 전체 줄 바이트 오름차순 · 접두어 분포 `api-dist/ 194 · admin-dist/ 104 · 소스 1,495` · 구성 매니페스트 재조합 = 결합 매니페스트 · 트리에서 독립 재해시 = final 매니페스트 · 스탬프 정규화 = first raw · 경로+스탬프 정규화 독립 재구성 = 3계층 매니페스트 — **allPass true, errors []**.
- 변경 100파일의 파일별 sha256·bytes: `results/fingerprint-separation.json:changedSourceHashes`.

---

## 3. 전체 시험(DB 비의존) 및 지정 회귀

### 3.1 전체 `node --test` — 4분할 (`logs/full-node-test-group_00..03.log`, `results/full-node-test-summary.json`)

- 정렬된 `test/*.test.mjs` **219파일**(R8-G 218 + 신규 ZH 1)을 연속 4분할(55/55/55/54), `DATABASE_URL` 미설정 + egress guard preload, **`--test-force-exit` 미사용**. 그룹 0+1 동시 → 그룹 2 → 그룹 3 순차.
- **합계 1,569 tests · 1,499 PASS · 59 FAIL · 11 SKIP** — 그룹별 303(283P/20F, 6.0s), 573(545P/18F/10S, 45.7s), 388(377P/10F/1S, 137.8s), 305(294P/11F, 48.6s).
- R8-G 기준선 1,551/1,481/59/11 대비: **추가 19명 = ZH-01~18 + `R8B-03` 1명 개명**(R9-B가 새 정합 계약으로 시험 제목·단언 갱신) · 누락 1명 = 그 개명 전 `R8B-03` 이름 · **실패 59건 이름 multiset diff 0 → 신규 실패 0, 해소 0**(`results/full-node-test-compare-vs-r8g.json`).
- **`--test-force-exit` 미사용 검증**: `check_force_exit_registry.py` → `ok: true`, `errors: []` — 그룹별 TAP 계획=파싱 수=# tests=summary 일치, 등록 시험 파일 219==219, 최상위 `await import(` 취약 파일 전부 로그 존재(누락 0). `results/force-exit-registry-check.json`.

### 3.2 지정 회귀 (`results/designated-regressions.json`, `logs/test-*.log`)

| 시험 | 결과 | 로그 |
|---|---:|---|
| `d03-r9a-finance-scope-zh.test.mjs` (ZH-01~18, R9-A 신규) | **18/18 PASS** | `logs/test-d03-r9a-finance-scope-zh.log` |
| `d03-r8a-finance-identity-zg.test.mjs` (ZG-01~15) | **15/15 PASS** | `logs/test-d03-r8a-finance-identity-zg.log` |
| `d03-r7a-finance-identity-zf.test.mjs` (ZF-01~18) | **18/18 PASS** | `logs/test-d03-r7a-finance-identity-zf.log` |
| `d03-r6a-finance-identity-ze.test.mjs` (ZE-01~18) | **18/18 PASS** | `logs/test-d03-r6a-finance-identity-ze.log` |
| `d03-r4a-attribution-zc.test.mjs` (ZC-01~18) | **18/18 PASS** | `logs/test-d03-r4a-attribution-zc.log` |
| `d03-r5a-financial-cell-authority.test.mjs` (R5-A) | **30/30 PASS** | `logs/test-d03-r5a-financial-cell-authority.log` |
| `d03-r3a-attribution-fallback.test.mjs` (ZB/FB) | **22/22 PASS** | `logs/test-d03-r3a-attribution-fallback.log` |
| `d03-r2a-event-attribution.test.mjs` (ZA-01~10) | **10/10 PASS** | `logs/test-d03-r2a-event-attribution.log` |
| `d03-p2a-price-regression.test.mjs` (P2-A) | **18/18 PASS** | `logs/test-d03-p2a-price-regression.log` |
| `d03-r1b-price-conflict.test.mjs` (PX-01~04) | **4/4 PASS** | `logs/test-d03-r1b-price-conflict.log` |
| `d03-p2c-identity-evidence.test.mjs` (P2-C) | **36/36 PASS** | `logs/test-d03-p2c-identity-evidence.log` |
| `d03-p1d-structural-fixes.test.mjs` (P1-D) | **14/14 PASS** | `logs/test-d03-p1d-structural-fixes.log` |
| `d03-r1b-rc2-semantic.test.mjs` (R1-B) | **6/6 PASS** | `logs/test-d03-r1b-rc2-semantic.log` |
| `dart-golden.test.mjs` (렌더 골든) | **1/1 · 14 단언 · diff 0** | `logs/test-dart-golden.log` |
| `parser-root-cause.test.mjs` | **17/17 PASS** | `logs/test-parser-root-cause.log` |
| `parse-golden-corpus.test.mjs` | **3/4** (exit 1) — R8-G 동일 기존 스냅샷 불일치 1건(불일치 88건 동일) | `logs/test-parse-golden-corpus.log` |
| `d03-r5c-history-restore.test.mjs` (R5-C 단위) | **11/11 PASS** | `logs/test-d03-r5c-history-restore.log` |
| `d03-r6c-history-trust.test.mjs` (R6-C 단위) | **14/14 PASS** | `logs/test-d03-r6c-history-trust.log` |
| `d03-r7c-history-attribution.test.mjs` (R7-C HT 단위) | **8/8 PASS** | `logs/test-d03-r7c-history-attribution.log` |
| `d03-r8c-restore-attribution.test.mjs` (R8-C 신규 단위) | **11/11 PASS** | `logs/test-d03-r8c-restore-attribution.log` |

- 최종 클린 재빌드 뒤 단위 19종(ZH·ZG·ZF·ZE·ZC·R5-A·ZB/FB·ZA·P2-A·PX·P2-C·P1-D·R1-B·dart-golden·parser-root-cause·R5-C·R6-C·R7-C·R8-C) 재실행 결과는 `results/final-unit-sanity.json`(전건 PASS).
- `results/designated-regressions-part1.json`(최초 20종 실행 원본) + `results/designated-regressions.json`(재구성 — final-unit 재실행이 덮어쓴 뒤 part1에서 20종으로 복원).

### 3.3 실공시 골든 63

- 63건 `parseDocumentZip`→`parseReportDocumentHtml` 필드별 해시: R8-G 기준선(`downloads/d03-p2r8-g-final-integrated-20261230/results/golden63-r8g.json`) 대비 **changedDocs 0 · changedFields 0** (`results/golden63-r9g.json`, `results/golden63-compare.json`).

---

## 4. 실 PG18.7(127.0.0.1:55461) 통합 검증

### 4.1 `DB54` 51파일 전체 (`results/db54-final/`)

| 파일 | tests | PASS | FAIL | SKIP | `dart-template` | 신규 실패 |
|---:|---:|---:|---:|---:|---|---:|
| 51/51 | 372 | **319** | **52** | 1 | **72/72 PASS** | **0** |

- 3배치로 나눠 단일 PG 세션(배치당 start→batch→`pg_ctl -m fast stop`)으로 실행: 17 + 22 + 12 = 51파일(배치 228.6s / 222.1s / 156.6s), `timedOut` 0, exitCode ∈ {0,1}.
- **배치별 서버 로그 보존(EXT-R7-17 승계)**: `postgres-server-batch-20261230-135153.log`(배치1 17파일) · `…135541.log`(배치2 22파일) · `…135824.log`(배치3 12파일) + 최종본 `postgres-server.log`. `57014`·`deadlock` 문자열 0(보존 로그 3개 + TAP 51개 전수).
- **타이머 하네스(EXT-R7-17 지적 유지·공개)**: R7-G/R8-G와 동일한 `r5g_timer_unref.mjs`(대기 60초 이상 전역 `setTimeout`/`setInterval`을 unref, 호출 위치 제한 없음)를 그대로 썼다. 기록 **70건**. 호출 위치 허용목록·예상 외 호출 경고는 미구현(공개). 시험을 건너뛰지 않으며 제품 소스는 무수정, `--test-force-exit` 미사용.
- 비루프백 egress 차단 기록: DB54 로그 중 `*.egress.jsonl` 합계 **39건**(실제 외부 연결 0).

### 4.2 `DB54` 실패 시그니처 vs R8-G (`results/db54-failure-signatures-vs-r8g.json`)

- 시그니처 정의: TAP 진단의 error 블록 + code + operator 정규화 텍스트의 sha256(경로 토큰 정규화 + 날짜 토큰 `<DATE>` 치환) — R8-G 비교 스크립트와 동일 파서.
- 실패 이름 multiset: **52/52 완전 동일**(신규 0 · 해소 0).

| 비교 (R9-G vs R8-G) | 신규 실패명 | 해소 | 동명·동일 시그니처(날짜정규화) | 동명·strict 동일 | 시그니처 변경 |
|---|---:|---:|---:|---:|---|
| DB54 실패 52건 | **0** | 0 | **51 / 52** | 51 / 52 | **1** |

- **1건에 대한 투명 고지 — `admin-power-map-api.test.mjs` test 6 (`세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다`)**:
  - 이번 R9-G 실행 서명: `assert.ok(edge)` falsy. R8-G 기준선 서명: `strictEqual '유상증자 대량 근거 100' vs '유상증자 대량 근거 501'`.
  - R8-G 보고서 §4.2에서 같은 R7-G 코드로 두 서명이 모두 재현됨을 실측해 **기존 비결정 실패시험**으로 규명된 건이다(R9 변경과 무관, 두 버전 모두 실패하는 기존 실패). 이번에도 실패 이름은 동일하고 실패 지점만 번갈아 나왔다. 정직한 값은 **strict 51/52 · 날짜정규화 51/52** 이며, 실패 이름 기준으로는 **52/52 동일**이다.

### 4.3 R9 신규·귀속·복원·가드 (`results/{r9b-post,r8b-final,route-final,browser-history,identity-browser,ht,rblegacy-final,rb18-final,rb-r9c-final,rollback-final,repo-r8b}`)

| 시험 | 결과 | HTTP | 증거 |
|---|---:|---:|---|
| **`r9b_verify.mjs` (R9-B 신규, R9B-01~15 · 42검사)** | **15/15 · 42/42** (최종 빌드 `r9b-fs`도 15/15) | 85 | `results/r9b-post/r9b-verify.json` · `results/r9b-fs/` |
| `r8b_verify.mjs` (R8B-01~18, R9-B가 R8B-05 기대값 새 계약으로 갱신한 사본) | **18/18 · 65/65** | 81 | `results/r8b-final/r8b-verify.json` |
| `r8c_route_verify.mjs` (HTTP 귀속 R8C-R01~R10) | **9/10 · 23/25** — 유일 실패 **R8C-R08** | 51 | `results/route-final/r8c-route.json` |
| `r8c_ht_probe.mjs` (HT-01~22, 순수 모듈 프로브) | **22/22** · knownLimitations `["HT-17"]` | – | `results/ht/r8c-ht.json` · `results/ht-fs/` |
| `r9c_rb_verify.mjs` (RB-35~55, r9c-1 가드) | **21/21** · guardSha256 `dcbb8f84…` | – | `results/rb-r9c-final/r9c-rb.json` |
| `r7c_rb_verify.mjs` (RB-01~16 + RB-09b, r9c-1 가드) | **17/17** | 0 | `results/rblegacy-final/r7c-rb-post.json` |
| `r8c_rb_verify.mjs` (RB-17~34) | **18/18** | 0 | `results/rb18-final/r8c-rb.json` |
| `r7c_rollback_legacy_verify.mjs` (롤백 호환 22검사, HEAD·R4-G 실 dist + r9c-1 가드) | **22/22** | 20 | `results/rollback-final/r7c-rollback-legacy.json` |
| `r8c_check_truth.py` (EXT-R7-15 SQL NULL 삼값 진리표, 실 PG18.7 임시 테이블) | **`(...) IS TRUE` 10/10** (기존 CHECK 9/10 — `NULL`/`7` 조합 허용) | – | `results/ext-r7-15-check-truth.json` · `logs/check-truth-run.log` |
| 저장소 시험 `d03-r8b-admin-financial-scope.test.mjs` (R9-B 갱신, 실 PG) | **9/9 PASS** | – | `results/repo-r8b/state.json` |

- **R8C-R08 전환(투명 고지)**: 구 기대값은 "power-map 정상 RESTORE가 409(`RESTORE_SNAPSHOT_UNVERIFIED`)로 차단"이었다. R9-B EXT-R8-08 교정으로 power-map 정상 복원이 **200**으로 정상 동작하게 되어 이 단일 케이스가 새 계약에서 의도적으로 뒤집혔다(R9-B 보고서 §4.1-3과 동일 현상). `r8c_route_verify.mjs`는 원본 무수정으로 재실행만 했고, 새 계약은 신규 `r9b_verify` R9B-01~07이 실측한다. 나머지 9케이스(25검사 중 23)는 PASS.
- RB 합계 = **RB-01~34 + 09b + RB-35~55 = 56검사** 전건 PASS(r9c-1 가드).

### 4.4 기존 회귀 (`results/{fc-final,m05-final,w-final,r6b-final,r3b-final,r2b-final,f6-final,h-final,r6c-final,f1}`)

| 시험 | 결과 | HTTP | egress | 증거 |
|---|---:|---:|---:|---|
| `r7b_fc_verify` (FC-01~16) | **16/16 · 65/65** | 60 | 0 | `results/fc-final/r7b-fc-verify.json` |
| `r7b_m05_verify` (M05-01~05) | **5/5 · 12/12** | 11 | 0 | `results/m05-final/r7b-m05-verify.json` |
| `r7b_verify_w` (W+W2, W2-17 포함) | **33/33 · 172/172** | 118 | 0 | `results/w-final/r5b-w.json` |
| `r6b_verify` | **20/20 · 70/70** | 47 | 0 | `results/r6b-final/r6b-verify.json` |
| `r3b_verify` | **22/22 · 104/104** | 56 | 0 | `results/r3b-final/r3b-verify.json` |
| `r2b_verify` | **26/26 · 111/111** | 40 | 0 | `results/r2b-final/r2b-api.json` |
| `F6` 3경로 | **51/51** (reports 17·pm-disclosure 17·pm-backfill 17) | 61 | 0 | `results/f6-final/f6.json` |
| `r5c_h_verify` (H-01~14) | **14/14 · 113/113** | 141 | 0 | `results/h-final/r5c-h.json` |
| `r6c_verify` (R6C-01~04) | **4/4 · 34/34** | 39 | 0 | `results/r6c-final/r6c-verify.json` |
| `F1` 7태그 | **76/76** (S1 9·S2 11·S3 14·S4 15·S5 9·S5b 6·S6 12) | – | 0 | `results/f1/f1-*/` |
| `unit-admin` (tsx 60파일) | **358/358** (0 fail·0 skip·0 todo) | – | 0 | `results/f1/unit-admin-postpatch/` |

### 4.5 롤백 가드·복원 운영 계약 (R9-C 승계 사항)

- 운영 롤백 시 봉투 v2 행이 남아 있는 동안 R5-C/R6-C/R7-C/R8-C 경계를 넘어 내려가면 안 되며, 불가피하면 `node scripts/rollback_guard.mjs --dsn <DSN> --module <api>/dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check`(rc 2 차단) 선행 → `--mode downgrade --backup <새 파일>` → 이전 코드 배포 → `--mode restore-backup` 절차를 따른다.
- **이번 라운드 가드 `r9c-1`(`dcbb8f84…`)은** EXT-R8-09(5자리 코드 형태검사 폐기 → 공식 SQLSTATE 화이트리스트 `23000/23001/23502/23503/23505/23514/23P01/27000/44000`만 ROLLED_BACK, 그 외 `08007`·`40003`·`08006`·`EPIPE`·`57P01~03`·`XX000`·`40001`·`40P01`·무코드 오류는 `COMMIT_OUTCOME_UNKNOWN` rc 5 + 별도 연결 재대조) · EXT-R8-10(restore-backup 성공과 구버전 호환 분리 — `restoreSucceeded:true` 이되 `rollbackAllowed:false`·`legacyCompatible:false`·`remainingV2Count>0`; `rollbackAllowedSemantics` 명시) · EXT-R8-11(사후 재확인·재대조에서 대상 환경 신원 `identityChanged` + 행 신원 `(id, receipt_no, disclosure_id)` 튜플 대조 — 불일치 `ROW_IDENTITY_MISMATCH`/`TARGET_IDENTITY_MISMATCH`/`COMMITTED_RECHECK_FAILED` rc 5) · EXT-R8-M02(unlink 실제 성공 여부 기록)를 반영한다. 운영 전환 원자성은 여전히 보장되지 않는다(`operationalCutover.guaranteed:false`).

---

## 5. Chromium 관리자 종단 (실 admin 빌드 104파일 + 실 `dist/app.mjs` + 실 PG18.7 55461)

| 시험 | 결과 | 비루프백 차단 | console error | 시간 | 증거 |
|---|---:|---:|---:|---:|---|
| `r6b_admin_consistency_browser` (R6-B: 정합 숫자 200·모순 400 거부 화면) | **15/15** | 8 | 0 | 92.2s | `results/r6b-browser/` (PNG 3) |
| `r5g_history_browser` (R5-C/R7-C/R8-C 회귀: 근거 배지·직접 스냅샷 복원·재복원 거부·레거시 비활성) | **25/25** | 4 | 0 | 91.9s | `results/browser-history/` (PNG 3) |
| `r6g_admin_identity_browser` (R5-B 회귀: 신원 병합·삭제·legacy 400+`allocationRowKey` 복구) | **20/20** | 12 | 0 | 92.6s | `results/identity-browser/` (PNG 4) |

- **대표 스크린샷 `/workspace/downloads/d03-r9g-admin-final.png`** = `results/r6b-browser/d03-r6b-admin-02-consistent-saved.png`(정합 숫자 저장 후 조달 20.0억·투자 10.0억·50.0% 일치 화면) — sha256 `e2820074f86f57120b1e3f9943cb7a99fc0c17608c3f3c6bc58bf8d62f2788f3`.
- 브라우저 egress guard 차단(모두 외부 폰트 CDN 등 — 실제 외부 요청 0): R6-B 2 · history 1 · identity 3 (Chromium 라우트 abort와 별도).

---

## 6. 변이 — 최종 단일 트리에서 전수 재실행 (신규 48건 = 20 + 13 + 15)

### 6.1 신규 48건 (`results/mutations-r9a.json`, `results/mutations-r9b.json`, `results/mutations-r9c/mutations-r9c.json`)

| 세트 | 등록 | KILLED | SURVIVED | ANCHOR_FAIL | 원복 |
|---|---:|---:|---:|---:|---|
| R9-A (`MUT-R9A-01~20`, `parse/financial-fact-identity.ts`) | 20 | **20** | 0 | 0 | 전건 원복 · `restoredIdentical true` (sha `0edfab8d…`) · 기대 케이스 20/20 명중 |
| R9-B (`R9B-MUT-01~13`, `routes/admin/shared.ts`·`power-map.ts`, 변이마다 api 재빌드 + `r9b_verify` 실 PG/HTTP) | 13 | **13** | 0 | 0 | 13/13 `restoreShaOk true` · `restored true` (`shared.ts e2cca166…`·`power-map.ts d722c3e9…`) · 원복 뒤 빌드 rc 0 |
| R9-C (`MUT-R9C-01~15`, `scripts/rollback_guard.mjs`, `r9c_rb_verify` 실 PG) | 15 | **15** | 0 | 0 | 15/15 `restoredOk true` · 최종 `dcbb8f84…` 원본 일치 `true` |
| **합계** | **48** | **48** | **0** | **0** | 전건 원복 |

- **R9-A 검출**: 01 → ZH-01·02·03·05·11·15 · 02 → ZH-01·02·15 · 03 → ZH-02·03·11·16 · 04 → ZH-05 · 05 → ZH-03·11 · 06 → ZH-01·03·11·16·17 · 07 → ZH-06·07·08·17 · 08 → ZH-08 · 09 → ZH-06·17 · 10 → ZG-04·ZH-08 · 11 → ZH-07 · 12 → ZF-11·ZH-06 · 13 → ZG-01·03·ZH-04·12·17 · 14 → ZH-09·14 · 15 → ZH-09·14 · 16 → ZH-13 · 17 → ZH-10 · 18 → ZH-13 · 19 → ZH-02·03·17 · 20 → ZF-11·ZH-06. 앵커 20/20 `count==1`.
- **R9-B 검출**: 01 → R9B-01·02·04·05·06·07 · 02 → 06 · 03 → 07 · 13 → 07 · 04 → 09 · 05 → 10 · 06 → 11 · 07 → 12 · 08 → 13 · 09 → 13 · 10 → 14 · 11 → 15 · 12 → 02·03·04·05·06. 앵커 13/13.
- **R9-C 검출**: 01 → RB-35~43(9) · 02 → 38 · 03 → 44 · 04 → 45 · 05 → 45 · 06 → 46 · 07 → 45 · 08 → 50 · 09 → 48 · 10 → 49 · 11 → 51 · 12 → 52 · 13 → 53 · 14 → 43·49 · 15 → 50. 앵커 15/15.
- 변이 로그: `logs/mut-r9a.log`·`logs/mut-r9b.log`·`logs/mut-r9c.log`, R9-A 변이별 TAP `results/mutations/MUT-R9A-*.log`, R9-B 변이 정의 `results/mutations-r9b/*.src.patch`, R9-C 변이별 결과 `results/mutations-r9c/mut-*`. 러너: `scripts/run_r9a_mutations.py`·`run_r9b_mutations.py`·`run_r9c_mutations.py`(R9-C 러너는 가드를 `$BASE/scripts/rollback_guard.mjs`에서 읽도록 경로 1곳만 조정).

### 6.2 원복 뒤 지문·최종 sanity 확인

- 소스 `git diff` **0줄**, `git status --porcelain` 0줄, `rollback_guard.mjs` sha `dcbb8f84…` 동일 → 원복 뒤 클린 재빌드 2회(14:13:26 → 14:13:31, `commit=b2e3ffe`, api 194·admin 104) → raw final `bcce74d5…` · 스탬프 정규화 = first raw `0b5a00b9…` · 경로+스탬프 `1d35c400…`.
- 클린 최종 빌드 dist로 최종 sanity 재실행(`results/final-sanity-summary.json`, `logs/final-*.log`): **r9b 15/15 · r8b 18/18 · route 9/10(R8C-R08 전환 1건) · FC 16/16 · M05 5/5 · W 33/33 · r6b 20/20 · r3b 22/22 · r2b 26/26 · H 14/14 · R6C 4/4 · RB legacy 17/17 · RB17~34 18/18 · RB-35~55 21/21 · 롤백 22/22 · F6 51/51 · HT 22/22** + 단위 19종(`results/final-unit-sanity.json`) 전건 PASS.

### 6.3 기존 변이 미재실행 (EXT-R7-16 공개 고지)

- 이번 R9-G에서 재실행한 변이는 **신규 48건(R9-A 20 + R9-B 13 + R9-C 15) 전부**뿐이다. 이전 라운드 변이(R5-D/R5-G/R6-A~C/R7-A~C/R8-A~C)는 각 라운드 실측을 승계하며 재실행하지 않았다. 감사 v8.38 §15.2 `EXT-R7-16`이 지적한 **기존 재실행 필요 122건은 여전히 미실행**이고 **127건 영향도 매트릭스도 갱신하지 않았다**(공개).

---

## 7. 최종 게이트 매트릭스 — `FINAL-GATE-MATRIX.json` (`G01`~`G34` 전 항목 PASS)

| 게이트 | 기대 | 판정 |
|---|---|---:|
| G01 통합 패치 적용 순서 | R8-G(99)+R9-A(2)+R9-B(3)+R9-C guard(1) 무충돌 · 겹침 0 · 추적 1,495 · HEAD 대비 100 · DDL 0 | PASS |
| G02 산출 패치 | delta 5 · cumulative 100 · clean apply diff -rq 0 · delta 바이트=R9-A+R9-B 합 · r9c patch → guard `dcbb8f84` | PASS |
| G03 tsc ×4 | 루트 build + 루트/api/admin noEmit exit 0 (0B) | PASS |
| G04 build api/admin | exit 0 · 194/104 · commit b2e3ffe | PASS |
| G05 지문 4값 + 계약(EXT-R8-15) | first `0b5a00b9…` · final `bcce74d5…` · 스탬프=first · 경로+스탬프 `1d35c400…` · 1,793줄 · allPass true · 동결 사본 무결 | PASS |
| G06 전체 node --test + force-exit registry | 1,569 · 1,499P · 59F · 11S · 실패 이름 diff 0 · registry ok(219=219) · 플래그 미사용 | PASS |
| G07 골든63 | changedDocs 0 · changedFields 0 | PASS |
| G08 R9-A 회귀 ZH-01~18 | 18/18 | PASS |
| G09 ZG 15 · ZF 18 · ZE 18 · ZC 18 · R5-A 30 | 전건 PASS | PASS |
| G10 지정 회귀 확장 | ZB/FB 22 · ZA 10 · P2-A 18 · PX 4 · P2-C 36 · P1-D 14 · R1-B 6 · parser 17 · dart-golden 14 diff 0 · parse-golden 3/4(기존) · R5-C 11 · R6-C 14 · R7-C 8 · R8-C 11 | PASS |
| G11 DB54 51파일 | 372 · 319P · 52F · 1S · dart-template 72/72 · timedOut 0 · 배치 서버 로그 3종 | PASS |
| G12 DB54 실패 시그니처 vs R8-G | 신규 0 · 해소 0 · 실패 이름 52/52 · strict/날짜정규화 51/52(기존 비결정 1건 변동 고지) | PASS |
| G13 R9-B r9b_verify | 15/15 · 42/42 | PASS |
| G14 R8-B r8b_verify(R9-B 갱신 사본) | 18/18 · 65/65 | PASS |
| G15 FC · M05 · W+W2 | 16/16·65/65 · 5/5·12/12 · 33/33·172/172 | PASS |
| G16 r6b · r3b · r2b | 20/20·70/70 · 22/22·104/104 · 26/26·111/111 | PASS |
| G17 F6 | 51/51 (17/17/17) | PASS |
| G18 F1 · unit-admin | 76/76 · 358/358 | PASS |
| G19 R8-B 저장소 시험(실 PG) | 9/9 | PASS |
| G20 r8c_route_verify(구 기대값 전환 투명 기재) | 9/10 — R8C-R08만 409→200(EXT-R8-08 교정 결과, 신규 r9b_verify가 새 계약 실측) | PASS |
| G21 HT-01~22 | 22/22 · knownLimitations [HT-17] | PASS |
| G22 H-01~14 · R6C-01~04 | 14/14·113/113 · 4/4·34/34 | PASS |
| G23 RB-01~16(+09b) · RB-17~34 · RB-35~55 | 17/17 · 18/18 · 21/21 (r9c-1 `dcbb8f84`) | PASS |
| G24 롤백 호환 가드 통합 실행 | 22/22 (HEAD·R4-G 실 dist·실 PG) | PASS |
| G25 EXT-R7-15 IS TRUE CHECK | 실 PG18.7 10/10 (기존 CHECK 9/10) | PASS |
| G26 Chromium 관리자 종단 | R6-B 15/15 · 이력 25/25 · identity 20/20 · console 0 · 대표 PNG | PASS |
| G27 신규 변이 48건 전수 | R9-A 20 + R9-B 13 + R9-C 15 = 48/48 KILLED · SURVIVED 0 · ANCHOR_FAIL 0 · 원복 | PASS |
| G28 원복 뒤 클린 재빌드·최종 sanity | 클린 2회 · stamp-norm=first raw · 최종 sanity 전건 PASS · final unit 19/19 | PASS |
| G29 경계·정리·체크섬 | repo 무변경 · 동결 8폴더 3,229줄 OK/FAILED 0 · 입력 7종 sha 일치 · PG stop · 55461 FREE · tmp 삭제 · SHA256SUMS 전건 OK | PASS |
| G30 EXT-R6-02 제품 기준선 vs 격리 후보 분리 | `patch-verification.json`에 `productRepo`와 `isolatedCandidate` 분리 · boundary-check 일치 | PASS |
| G31 EXT-R6-03 · M03/M04 | DB54 배치별 서버 로그 보존·시각 순서·임시 공간 최대 사용량 기록 | PASS |
| G32 EXT-R7-16 공개 고지 | 기존 122건 변이 미실행·127건 영향도 매트릭스 미갱신(공개) | PASS |
| G33 EXT-R7-17 공개 고지 | 배치별 서버 로그 3종 보존(권고 반영) · 전역 타이머 unref 하네스 그대로(호출 위치 허용목록 미구현 공개) | PASS |
| G34 EXT-R8-15 최초 빌드 지문 선동결·동결 사본 무결성·first↔final 대조 | first 선동결 13:42:44 → 비변이 시험 전부 first 산출물 → 변이 48건 → 클린 재빌드 → final 14:13:40 · 차이는 스탬프 3파일뿐 · 스탬프 정규화 194/194 = first raw · 동결 사본 무변경 | PASS |

---

## 8. 경계·정리·자원 (`results/boundary-check.json`, `results/resource-accounting-pre-cleanup.json`, `results/cleanup.json`)

- **제품 저장소 `/workspace/dart`**: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` — 작업 전후 동일, 쓰기·커밋·푸시·PR 0.
- **동결 증거**: `SHA256SUMS.txt` 보유 8개 폴더(R7-G 911 · R8-A 73 · R8-B 471 · R8-C 247 · R8-G 1,012 · R9-A 77 · R9-B 369 · R9-C 69 = **3,229줄**) 전수 `sha256sum -c` → rc 0, FAILED 0. 입력 7종(cumulative-r8·r9a·r9b·r9c·rollback_guard r8c-1·r9c-1·v8.39) sha256 일치.
- **EXT-R6-02 분리 기록**: `results/patch-verification.json` — `productRepo.head 2d06f523… / tree 95eee996…` vs `isolatedCandidate.commit b2e3ffe… / tree d1cab9cd…`(격리 트리, 작업 후 삭제). `boundary-check.json` 값과 일치.
- **외부·운영**: 운영 DB 0 · 외부 수집 0 · 실 텔레그램 발송 0 · AI 호출 0 · GitHub push/PR 0 · CI/배포 0 · IAAS 접촉 0. 모든 Node 시험/HTTP preload egress guard(비루프백 차단), Chromium 비루프백 요청 abort. 외부 통신은 PG18.7 공식 PGDG/Debian 패키지 인덱스·.deb 다운로드(SHA256 대조)뿐.
- **자원(삭제 전 실측, M03/M04)**: 임시 루트 총 **2,421,463,375 B(2.255 GiB)** — dart 644.5 MiB · dart-head 589.4 · dart-r4g 620.3 · dist-first-frozen 220.9 · pgsetup 99.6 · pgdata 100.0 · results 22.8 · run 8.2 · scripts 2.0 · logs 0.7 · f1out 0.9 · 파일 131,520. R8-G(2.752 GiB)와 비슷한 규모이며 지문 동결 사본(220.9 MiB)과 롤백 호환용 참조 트리 2종을 포함한다. 정리 시 전부 삭제했다.
- **시각 순서**: 작업 시작 13:39 → tsc 13:41:52 → 최초 api 빌드 13:42:17 → **지문 first 선동결 13:42:44** → 전체 node --test → 골든63 13:47:52 → PG 초기화 13:47:57 → DB54 배치1 종료 13:51:53 · 배치2 13:55:41 · 배치3 13:58:24 → 지정 20종·PG/HTTP 회귀 → Chromium R6-B 14:06:54 · history 14:08:27 · identity 14:10:02 → 변이 R9-A 14:10:28 · R9-C 14:11:21 · R9-B 14:13:22 → 클린 1차 빌드 14:13:26 → 클린 최종 빌드 14:13:31 → **지문 final 14:13:40** → 최종 sanity → 경계 14:15:41 → 자원 14:16:51 → 동결 사본 무결성 14:16:57 → **임시 폴더 삭제·정리 완료 14:17:29** → `FINAL-GATE-MATRIX.json` 생성 → 보고서·`SHA256SUMS.txt`.
- **정리**: PG는 배치·러너 종료 시마다 `pg_ctl -m fast stop` rc 0 · `postmaster.pid` 없음 · 포트 **55461 FREE**(55458~55460·55501/55502/55601/55602도 FREE) · `/workspace/.tmp/d03_r9g` **삭제 완료**(잔여 0, `results/cleanup.json`).

---

## 9. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```text
downloads/d03-p2r9-g-final-integrated-20261230/
  00-R9G-INTEGRATED-REPORT.md            (본 보고서)
  FINAL-GATE-MATRIX.json                  (G01~G34, allPass true)
  r9-delta-from-r8g.patch                 (5파일, 114,646 B, ba27aff8…)
  cumulative-r9-from-head.patch           (100파일, 2,124,074 B, 9135b494…)
  results/
    patch-verification.json · boundary-check.json · cleanup.json
    resource-accounting-pre-cleanup.json · resource-samples.jsonl · final-sanity-summary.json · final-unit-sanity.json
    fingerprint-separation.json · manifest-contract-check.json · fingerprint-timeline.jsonl · first-frozen-integrity.json
    source-files-{first,final}.sha256 · api-dist-files-{first,final}.sha256 · admin-dist-files-{first,final}.sha256
    final-single-fingerprint-{first,final,normalized,pathstamp-normalized}.manifest.sha256
    full-node-test-summary.json · full-node-test-compare-vs-r8g.json · full-node-test-fail-names.txt · force-exit-registry-check.json
    designated-regressions.json · designated-regressions-part1.json · golden63-r9g.json · golden63-compare.json
    db54-final/ (state.json · 51 TAP 로그 · postgres-server-batch-<ts>.log ×3 · postgres-server.log · last-run.json) · db54-failure-signatures-vs-r8g.json
    r9b-post/ · r9b-fs/ · r8b-final/ · r8b-fs/ · route-final/ · route-fs/ · ht/ · ht-fs/ · rblegacy-final/ · rblegacy-fs/ · rb18-final/ · rb18-fs/ · rb-r9c-final/ · rb-r9c-fs/ · rollback-final/ · rollback-fs/ · repo-r8b/
    ext-r7-15-check-truth.json
    fc-final/ · fc-fs/ · m05-final/ · m05-fs/ · w-final/ · w-fs/ · r6b-final/ · r6b-fs/ · r3b-final/ · r3b-fs/ · r2b-final/ · r2b-fs/ · f6-final/ · f6-fs/ · h-final/ · h-fs/ · r6c-final/ · r6c-fs/
    f1/ (f1-s1…s6·s5b·unit-admin-postpatch·resource-samples.jsonl)
    r6b-browser/ (PNG 3) · browser-history/ (PNG 3) · identity-browser/ (PNG 4)
    mutations/ (MUT-R9A-01..20.log) · mutations-r9a.json · mutations-r9b.json · mutations-r9b/ (R9B-MUT-01..13.src.patch) · mutations-r9c/mutations-r9c.json · mutations-r9c/mut-MUT-R9C-* · mut-R9B-MUT-*/ · mut-MUT-R9C-*/
  logs/
    tsc-root-build/root/api/admin · build-api · build-api-clean1 · build-api-final · build-admin · build-dart-head · build-dart-r4g
    apply-check-{r8g,r9a,r9b,r9c}.log · r9c-guard-apply.txt · delta-diff.txt · cum-diff.txt · r9{a,b,c}-files.txt · r9-delta-files.txt · final-changed-files.txt
    setup_pg.log·pg-setup-report.json · pg_init.log · fp-separation.out · manifest-contract.out
    full-node-test-group_00..03(.log/.meta.txt) · full-node-test-batch1-g0.out · full-node-test-batch1-g1.out
    test-*.log · golden63.log · designated-run.out · db54-batch1..3.log · db54-timer-unref.jsonl · check-truth-run.log
    r9b-run · r8b-final-run · fc-final-run · m05-final-run · w-final-run · r6b-final-run · r3b-final-run · r2b-final-run · h-final-run · r6c-final-run · rblegacy-final-run · rb18-final-run · rb-r9c-final-run · rollback-run · f6-run · route-run · repo-r8b.log · ht-run.log
    f1-*-run.log · final-*.log · final-unit-sanity.log
    r6b-browser-run · browser-history-run · identity-browser-run · mut-r9a.log · mut-r9b.log · mut-r9c.log
  scripts/
    capture_fp.py · fp_separation_r9g.py · manifest_contract_check_r9g.py · check_force_exit_registry.py · golden63_hashes.mjs
    make_full_summary.py · cmp_full_tests.py · boundary_check.py · make_patch_verification.py · make_gate_matrix_r9g.py
    build_ref_trees.sh · run_final_pg_sanity.sh · run_designated_r9g.py · run_full_tests.sh · run_f1_all.sh · run_tsx_test.py
    r9b_verify.mjs · r8b_verify.mjs(R9-B 갱신 사본) · r9c_rb_verify.mjs · rollback_guard.mjs(r9c-1, dcbb8f84…) · rollback_guard_r8c-1-baseline.mjs
    run_r9a_mutations.py · run_r9b_mutations.py · run_r9c_mutations.py(가드 경로 1곳 조정) · r5g_pg.py · r6b_run.py · r8c_iso_runner.py · r8c_iso_pg.py · setup_pg.py
    db54_signature_compare_vs_r8g.py · 회귀 스크립트 사본 일체(R8-G 기반 + R9 트랙 오버레이, 경로 d03_r9g·포트 55461·role r9g_test 치환)
  SHA256SUMS.txt                           (자기 제외 비순환, sha256sum -c 전원 OK)
downloads/d03-r9g-admin-final.png          (대표 스크린샷 — 결과 폴더 밖, e2820074…)
```

---

## 10. 한계·잔여·특기사항 (투명 고지)

1. **EXT-R7-16 (미해소·공개)** — 기존 변이 재실행 필요 122건은 이번에도 재실행하지 않았고(신규 48건만 전수), 기존 127건 영향도 매트릭스도 갱신하지 않았다.
2. **EXT-R7-17 (부분 반영·잔여 공개)** — DB54 PostgreSQL 서버 로그를 배치별 3개 파일로 분리 보존하고 배치 종료시각·stop 결과를 `last-run.json`·`logs/db54-batch*.log`에 남겼다. 다만 전역 타이머 `unref` 하네스(`r5g_timer_unref.mjs`)는 R7-G/R8-G와 동일하게 60초 이상 모든 타이머에 적용되며(호출 위치 허용목록·예상 외 경고 미구현), "unref는 취소가 아니라 이벤트 루프를 붙잡지 않음"이라는 한계는 그대로다.
3. **DB54 시그니처 1건 변동(기존 비결정 실패시험)** — `admin-power-map-api` test 6은 R8-G §4.2에서 두 버전 모두에서 실패하며 실패 지점이 실행마다 번갈아 나옴을 실측한 기존 실패다. 이번 실행은 `assert.ok(edge)` 서명으로, 날짜정규화 일치 51/52다. 실패 이름 기준 52/52 완전 동일.
4. **R8C-R08 전환** — `r8c_route_verify` 10건 중 R8C-R08 1건이 실패(9/10)하는 것은 R9-B EXT-R8-08 교정으로 power-map 정상 복원이 409→200으로 바뀐 의도된 계약 전환이다. 구 스크립트는 원본 무수정으로 재실행만 했고 새 계약은 `r9b_verify` R9B-01~07(15/15)이 실측한다.
5. **R9-C 가드는 저장소 밖 운영 도구** — `scripts/rollback_guard.mjs`는 제품 저장소 추적 파일이 아니어서 `r9-delta-from-r8g.patch`·`cumulative-r9-from-head.patch`(저장소 파일 5/100개)에 포함되지 않는다. 산출물 `scripts/rollback_guard.mjs`(r9c-1 `dcbb8f84…`)와 입력 `r9c-from-r8g.patch`(기준 r8c-1에 적용)로 대표하며, 깨끗한 R8-G+기준 가드에 적용해 바이트 동일을 확인했다. R8-G 라운드도 같은 방식(가드 미포함)이었다.
6. **지문 raw first vs final 차이** — api dist 3파일(app.mjs·index.mjs·routes/health.mjs)의 빌드 스탬프 2토큰(`version`, `buildTime`)뿐이며 스탬프 정규화 194/194 일치 = first raw. 최초 빌드(first)는 **변이 이전에 선동결**(EXT-R8-15)됐고 읽기전용 사본으로 무변경을 재확인했다.
7. **3계층 지문의 경로 의존성** — api dist 58파일이 빌드 루트 절대경로(`/workspace/.tmp/d03_r9g/dart`)를 포함한다. 권위 값은 2계층 스탬프 정규화 = first raw(`0b5a00b9…`), 3계층 경로+스탬프 정규화 = `1d35c400…`(contract allPass true)다. 다른 루트로의 교차 재현은 하지 않았다.
8. **R9 트랙 승계 한계(변하지 않음)** — R9-B §8: `TIMEPOINT_VERIFIED` 미도입(NUMERICALLY_EQUIVALENT까지), `factScope.eventRef` null 가능, ownershipRef는 관리자 정정 입력 대상, 물리 키 없는 레거시 행 이름 호환 유지, `scopeRowsDuplicate`(correction-history-snapshot.ts) 미교정, 전체 `node --test` 기존 59 FAIL·11 SKIP. R9-C §7: v2 봉투 출처 미결박(HT-17 `V2_CONTENT_ONLY`), 운영 전환 원자성 미보장, 실제 네트워크 단절 코드 표면화 미측정, EXT-R8-M02 unlink 실패 경로 주입시험 없음. R9-A §4: `parse` 내부 집계 계약 필드(crossChecks 등) 추가·`resolvePriceComponents`는 역할 표시만 분리.
9. **하네스 수정 범위(제품 코드 무수정)** — ① `r6b_run.py`: R9C_GUARD/R9C_PHASE/R5C_PHASE 환경변수 전달 추가. ② `run_r9c_mutations.py`: 가드 경로를 `$BASE/scripts/rollback_guard.mjs`로 1곳 조정(저장소 트리에 가드가 없으므로). ③ `fp_separation_r9g.py`·`manifest_contract_check_r9g.py`: 태그(p0→r8g→r9a→r9b)·1,793줄·소스 1,495 갱신. ④ `run_final_pg_sanity.sh`·`capture_fp.py`·`make_gate_matrix_r9g.py` 신규. ⑤ `db54_signature_compare_vs_r8g.py`(R8-G 기준 비교 — sed 치환 생성). 제품 코드·제품 시험 파일은 R9 입력 패치 3종 그대로이며 추가 수정 0.
10. **운영 반영 없음** — 제품 저장소·GitHub·CI·배포·운영 DB는 건드리지 않았다. 채택·게시·업로드는 완료 보고 후 별도 단계다.
