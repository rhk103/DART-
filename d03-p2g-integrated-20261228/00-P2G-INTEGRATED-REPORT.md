# 🧩 D-03 P2-G — 단일 통합 지문 생성 · 통합 회귀 검증 보고서

- 작성: 2026-12-28 (Asia/Seoul)
- 승인 근거: 사용자 승인 `#175215` · 외부 독립 기술감사 `v8.30`
- 범위: `P2-A` · `P2-C` · `P2-D(F1)` 패치를 단일 후보 트리로 통합, 단일 통합 지문 산출, 통합 회귀·실 PG18.7·HTTP 검증, 전 트랙 결과 매트릭스와 운영 반영 전 게이트 정리
- 기준선: 제품 저장소 `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` (영구 읽기 전용, 무변경)
- 산출물: `/workspace/downloads/d03-p2g-integrated-20261228/` (비순환 `SHA256SUMS.txt`)

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 통합 트리 | 제품 HEAD → AUTH-S(53) → P1-D(11) → P2-A(6) → P2-C(10) → P2-D F1(2), **총 66파일** — 전 단계 `git apply --check` OK, **텍스트 충돌 0 · 수동 병합 0** |
| 통합 패치 | `p2g-from-p1d.patch` (18파일, 185,456 B, sha256 `9921772a…`) · `cumulative-from-product-head.patch` (66파일, 1,256,803 B, sha256 `517f3972…`) — 깨끗한 P1-D/product HEAD 아카이브에서 `git apply --check` OK, 적용 후 파일 해시 **18/18 · 66/66 일치** |
| 정적·빌드 | `tsc -p tsconfig.json --noEmit` **exit 0 (0오류)** · `node ./build.mjs` **exit 0** · dist 184파일 목록 지문 `53ad4bbe…` |
| 통합 시험 (DB 비의존) | P2-A **18/18 PASS** · P2-C **36/36 PASS** · P1-D **14/14 PASS** · 12대 공시 유형 렌더 골든 **14/14 diff 0** |
| 실 PG18.7 시험 | `dart-template.test.mjs` **72/72 PASS** (기존 기대값 무수정) · 기동/종료 rc 0, PG 잠금·57014 0건 |
| 실 PG18/HTTP 정정 검증 | `reports` 정상 **200/46ms**·위반 **400**(3종)·정합 HELD **200/14ms** · `power-map` 정상 **200/10ms** — **F1 self-deadlock 해소 재확인**(PG 로그 AccessExclusiveLock/57014 0) · `power-map` 위반 HELD+금액은 여전히 200 수용 → **F6 계약 공백 미통합(분리 명시)** |
| 실공시 63건 structured 해시 | P1-D 대비 **changedDocs 0 · changedFields 0 · keyOrderDiffs 0** (63/63 동일) |
| AUTH-S / RC2 핵심 회귀 | AUTH-S01~03 **12/12** · AUTH-01~04·B05·A04c **6/6 케이스(16/16 변형)** · **RC2 안전성 16건: 14/16 PASS (기준선 P1-D 16/16)** — 실패 2건은 P2-C EXT-P1-05 가드와 동결 RC2 스펙 합성 eventId 간 드리프트로 원인 규명(§5) |
| 자원·정리 | PG 런타임 142.5MiB(PGDATA 68.2 + sysroot 74.3) · 2트리 포함 피크 **0.615GiB**(1.0GiB 이내) · PG 종료 rc 0 · 포트 **55435 FREE** · `.tmp` 임시 3종 삭제 확인 |
| 무변경 확인 | `/workspace/dart` HEAD·status 무변경 · 기존 동결 증거 6폴더 `sha256sum -c` **258/258 OK** |

---

## 1. 통합 지문 (단일 통합 지문 확정)

### 1.1 패치 계보 (격리 트리 `/workspace/.tmp/d03_p2g/dart`, 로컬 커밋)

| 순서 | 커밋 | 내용 | 파일 |
|---:|---|---|---:|
| 0 | `4c4e88ea` | 제품 HEAD `2d06f523` `git archive` (추적 파일만, untracked 제외) | 1,440 |
| 1 | `6fa2f83` | AUTH-S `downloads/d03-p0a-repro-audit-20261228/cumulative-diff-from-product-head.patch` | 53 |
| 2 | `1f27e99` | P1-D `downloads/d03-p1d-structural-fixes-20261228/p1d-from-auths.patch` | 11 |
| 3 | `879eb02` | P2-A `downloads/d03-p2a-price-regression-20261228/p2a-from-p1d.patch` | 6 |
| 4 | `67d0e1b` | P2-C `downloads/d03-p2c-identity-evidence-20261228/p2c-from-p1d.patch` | 10 |
| 5 | `3b7e514` | P2-D F1 `downloads/d03-p2d-pg-http-20261228/06-power-map-self-deadlock-minimal-fix.patch` | 2 |

### 1.2 통합 산출 패치

| 패치 | 기준 | 파일 | 바이트 | sha256 | 깨끗한 트리 `git apply --check` | 적용 후 해시 일치 |
|---|---|---:|---:|---|---|---|
| `p2g-from-p1d.patch` | P1-D (`1f27e99`) | 18 | 185,456 | `9921772afd6b4c4525de4da6867530ee562e7d83e587a9a77d74ecb1b7c44688` | OK (clean P1-D `git archive`) | **18/18** |
| `cumulative-from-product-head.patch` | 제품 HEAD (`2d06f523`) | 66 | 1,256,803 | `517f39729e4a982f5b1ecc776dfc4995b79a3cd240a665e76b5c288d72648faf` | OK (clean HEAD `git archive`) | **66/66** |

- 입력 패치 지문(동결 원본, 무변경): AUTH-S `d03-p0a…/cumulative-diff-from-product-head.patch`, P1-D `p1d-from-auths.patch`, P2-A `p2a-from-p1d.patch`, P2-C `p2c-from-p1d.patch`, P2-D `06-power-map-self-deadlock-minimal-fix.patch` — 상세 sha256·bytes는 `results/fingerprints.json`.
- AUTH-S 적용 시 `new blank line at EOF` 경고 1건(공백 줄, 내용 무관) 외 오류 없음.
- **정책 권고안은 통합하지 않음**: FIND-07 A안(관리자 5상태), 텔레그램·요약 B안, OpenAPI 문서화 제안, P2-D `F2~F8` 미포함 — 기존 산출물 참조로만 유지.

### 1.3 빌드 산출 지문 (통합 트리, `node ./build.mjs`, `version=20261228-1639 commit=3b7e514 buildTime=2026-12-28T16:39:57+09:00`)

| 대상 | sha256 | 바이트 |
|---|---|---:|
| **dist 전체 184파일 목록 지문** (`logs/dist-files.sha256` 파일의 sha256) | `53ad4bbe4b1d15e3ded511ee32ee00177348293f5e3d093fffa8765db1bf453f` | 184파일 |
| `dist/app.mjs` | `860cf8ffd691390ef9d81f81af082e18e147bf392c2c7cbaacfafc0d14b91416` | — |
| `dist/index.mjs` | `266e0cd442c69539bae765f540afb89ead49335050304412011fedbf16384919` | — |
| `dist/dart-bot/dart-client.mjs` | `c56033eb705f986e228d7c6057f2636dff4f5204bc519c61d0f499b8920a157c` | 808,015 |
| `dist/dart-bot/service.mjs` | `19e60d076463429fa0e29f73d31b60c468a9e4359375c8dc491eae41f297c8f2` | 3,045,191 |
| `dist/dart-bot/parse/recipient-projection-authority.mjs` | `c0aa77930b4e07a7e258407cad5a3262dd1aa618fd7b7747081964a369e6516c` | 36,733 (P2-C 보고 값과 동일) |
| `dist/dart-bot/parse/price-evidence.mjs` | `251c5444abcf4c30263233a1249b1c7fa25f36e13b1db9611999b90eab565244` | 40,342 |
| `dist/dart-bot/power-map-backfill.mjs` | `dbe062f77fe505a525666c703d5fbbf21676329d46d21ec9ad2c530f6f4cf592` | — |
| `dist/dart-bot/attachment-inheritance.mjs` | `43aef6892f49f13526335a62e3d9fda50da5e08a94039697947c60247e9ba2f6` | — |
| `dist/lib/power-map-edges.mjs` | `2482fa9c6234f2f3d69b579d017e9b923f3cb90b29b2d2e28a631cbdd237756f` | — |

- 비교 기준선 재현: P1-D 트리(`dart-p1d`)를 같은 방식으로 빌드해 `dist/dart-bot/dart-client.mjs` `27e42a0d…`가 P1-D 보고 동결값과 일치함을 확인(빌드 환경 정합). P1-D `service.mjs`는 빌드 스탬프 포함으로 이 샌드박스 빌드 `ace29dfa…`(P1-D 보고 값과 스탬프 차이).
- 변경 소스 18파일 sha256·bytes 전체: `results/fingerprints.json:changedSourceHashes`.

### 1.4 충돌 해소 내역

- **텍스트 충돌 0건, 수동 해소 0건.** 브리프가 예상한 「P2-C의 `dart-client.ts` / `build.mjs` 인접 병합 충돌」은 실제로는 발생하지 않았다. P2-C 패치 10파일은 `attachment-inheritance.ts`, `recipient-projection-authority.ts`, `structured-context.ts`, `power-map-backfill.ts`, `power-map-corporate-refresh.ts`, `service.ts`, `lib/power-map-edges.ts`, `routes/admin/shared.ts`, `d03-p1d-structural-fixes.test.mjs`, `d03-p2c-identity-evidence.test.mjs`이고, P2-A 6파일(`build.mjs`, `dart-client.ts`, `price-evidence.ts`, `structured-align.ts`, `structured-assemble.ts`, `d03-p2a…test`)과 파일 집합이 **서로소**다.
- 트랙 간 파일 공유(모두 패치 계보 순서대로 무충돌 적용):
  - P1-D + P2-C: `attachment-inheritance.ts`, `recipient-projection-authority.ts`, `structured-context.ts`, `power-map-backfill.ts`, `service.ts`, P1-D 시험 1파일
  - P1-D + P2-D: `routes/admin/reports.ts`
  - AUTH-S + P1-D: `service.ts`, `routes/admin/reports.ts`, `recipient-projection-authority.ts`, `structured-context.ts` 등 4파일
  - P2-A + P2-C: 없음
- 의미적 인접성은 tsc·build·전 시험으로 검증했다. 추가로 통합 과정에서 **한 건의 계약 드리프트**를 발견했다(§5 RC2 안전성 C01/C02).

---

## 2. 필수 검증 항목 결과

### 2.1 정적·빌드
- `tsc -p tsconfig.json --noEmit`: **exit 0, 출력 0B** (`logs/tsc.log`) — 루트 `lib/db`·`lib/api-zod` dist 및 node_modules를 제품 저장소에서 선행 준비(읽기 전용 참조).
- `node ./build.mjs`: **exit 0**, 스탬프 `version=20261228-1639 commit=3b7e514` (`logs/build-integrated.log`).

### 2.2 통합 시험 (실행 결과 원문 로그 보존)

| 시험 | 결과 | 비고 |
|---|---:|---|
| `test/d03-p2a-price-regression.test.mjs` | **18/18 PASS** (0 fail, 0 skip, 1,316ms) | PR-01~16 + Conflict + Control |
| `test/d03-p2c-identity-evidence.test.mjs` | **36/36 PASS** (0 fail, 3,301ms) | EXT-P1-04~07 · D03-FU-03 잔여 |
| `test/d03-p1d-structural-fixes.test.mjs` | **14/14 PASS** (0 fail, 3,285ms) | P1D-01a 계약 갱신(회차 표기만 제거) 포함 |
| `test/dart-golden.test.mjs` (12대 공시 유형 렌더 골든) | **14/14 · diff 0** | 골든 무수정 |
| `test/parse-golden-corpus.test.mjs` | 3/4 PASS (exit 1) | 63건 파싱 기대값 일치 PASS·하드코딩 0 PASS. 필드 스냅샷 불일치 **88건**은 P1-D/P2-A/P2-C 기준선과 동일한 기존 불일치(신규 0). |

### 2.3 실 PG18.7 `dart-template.test.mjs` — **72/72 PASS**

- 격리 PostgreSQL **18.7** (Debian `18.7-1.pgdg13+5`, PGDG·Debian `.deb` 8종 공식 인덱스 SHA256 대조 후 `dpkg-deb -x` 무루트 전개), `127.0.0.1:55435`, role/db `p2g_test`, `tests/fixtures/local-db-schema.sql` 45테이블 파일별 리셋.
- 결과: `tests 72 · pass 72 · fail 0 · skipped 0`, exit 0, 28.3s. `activityInteresting 0`(잠금 대기·idle in transaction 0), PG 서버 로그 57014·AccessExclusiveLock·deadlock 0건. 비루프백 egress 16건은 preload guard가 ENETUNREACH로 차단(외부 통신 0).
- 원문: `results/dart-template-pg18/` (`results.json`, 로그, PG 로그, egress 로그).

### 2.4 `admin-reports-api` / `admin-power-map-api` 정정 핵심 실 PG18/HTTP 검증

집중 시나리오(`results/p2g_focus_verify.mjs`, 결과 `results/focus-integrated.json`):

| 시나리오 | 결과 |
|---|---|
| `reports` 비인증/CSRF 누락/없는 id/변경 없음/stale | **401 · 403 · 404 · 400 · 409** |
| `reports` P1-D 위반 3종 (`PENDING` · `HELD`+금액 100 · 후보 근거 누락) | **400** (`amountStatusIssues` 반환) |
| `reports` 정상 정정 | **200 / 46ms**, DB 공시 2,000,000·backfill 2,000,000·`historicalBackfill:"keep-backfill"` 보존 (P2-D candidate 500/15,016ms → 해소) |
| `reports` 정합 `HELD` 정정(금액 null + 대응 후보) | **200 / 14ms**, `amountStatus:"HELD"`·`investmentAmount:null`·후보 1건 저장, GET 이력 200/4ms |
| `power-map` 비인증/CSRF/없는 receipt/변경 없음/stale | **401 · 403 · 404 · 400 · 409** |
| `power-map` 정상 정정 | **200 / 10ms**, 공시·backfill 3,000,000, `historicalBackfill:"keep-backfill"` 보존 (candidate 500/15,024ms → 해소) |
| `power-map` 그래프 조회 · 주체 검색 | **200 / 29ms** · **200 / 9ms** |
| `power-map` 정합 위반 `HELD`+금액 100 | **200 수용 (400 아님)** — P2-D **F6 계약 공백** 재확인, 브리프 지시대로 미통합·분리 명시 |

- PG 서버 로그: AccessExclusiveLock·57014·statement timeout **0건**.
- 기존 시험 파일 패턴 실행(`results/patterns-correction/`):
  - `admin-power-map-api` 「세력지도 원천 정정은 정상·backfill 선택과 stale 충돌 및 보강 메타데이터를 보존한다」 → **PASS (1/1)**
  - `admin-reports-api` 「원문 대조 추출값 정정은…」 → POST **200/38ms**로 전환(F1 해소)했으나 테스트는 **FAIL**. 원인은 응답 `extracted`에 `enforceValueDomain`이 `lowestAdjustmentPrice: null`을 추가해 테스트 `deepEqual` 기대와 1필드 차이 — P2-D 보고의 기존 테스트 기대 불일치와 동일하며 F1·통합 패치와 무관.

### 2.5 실공시 63건 structured 필드 해시 — P1-D 대비 **changedDocs 0**

- 동일 `fieldHashes` 알고리즘(정렬 stable stringify → sha256 앞 16hex, 필드별)으로 P1-D 트리(`dart-p1d`)와 통합 트리의 `parseReportDocumentHtml(parseDocumentZip(...))` 63건을 각각 계산·대조.
- 결과: **63문서 · changedDocs 0 · changedFields 0 · keyOrderDiffs 0**. 원문 `results/golden63-{p1d,integrated}.json`, 요약 `results/golden63-compare.json`.

### 2.6 AUTH-S / RC2 핵심 회귀 (가능한 범위 — 있는 하네스 재구성)

| 관측기 | 결과 | 비고 |
|---|---|---|
| AUTH-S01~03 (`observe-auth-s.mjs`, 통합 트리 하네스·프로브) | **3/3 케이스 · 12/12 변형 PASS** | P1-D 결과(12/12)와 동일 |
| AUTH-01~04·B05·A04c (`observe-auth.mjs`) | **6/6 케이스 · 16/16 변형 PASS** | REP-05 원본·A는 P1-D와 동일한 사전 EXPECTATION_CONFLICT(신규 아님), B1/B2 PASS |
| RC2 안전성 16건 (`observe-rc2-safety-spec.mjs`, 동결 스펙) | 통합 **14/16 PASS** · 같은 스펙으로 P1-D 기준선 **16/16 PASS** | 실패 `RC1-C01`, `RC1-C02` — 원인·판단은 §5 |

- 하네스는 부록 산출물에 포함하지 않았고(제품 소스는 무수정, mock-db·mock-dart-client 치환 번들만 temp에서 생성), 결과 JSON만 보존(`results/auth-s-observation-integrated.json`, `results/auth-01-04-integrated.json`, `results/rc2-safety-integrated.json`, `results/rc2-safety-p1d.json`).
- 외부 네트워크 fetch는 관측기에서 전면 차단(차단 호출 횟수 관측 JSON에 기록), 운영 DB 접속 0.

---

## 3. 전 트랙 통과/실패/미검증 매트릭스

| 트랙 | 대상·항목 | 트랙 자체 결과 (산출 보고) | P2-G 통합 재검증 | 종합 판정 |
|---|---|---|---|---|
| **P2-A** | EXT-P1-01 정상 발행가액 회귀 교정 (p2a 6파일, sha `733dd747…`) | PR 18/18 · dart-template 72/72 · golden63 changedDocs 0 · 변이 10/10 KILLED | **18/18 PASS** · **dart-template 72/72 PASS** · **golden63 changedDocs 0** | **PASS** |
| **P2-B** | EXT-P1-02·03 모집단 완전성·시점 일관성 판정 교정 (별도 조사 도구, 제품 코드 아님) | `population_scanner.py` sha `3fe59308…` · `readonly-query-plan-v3.sql` sha `588a47b3…` · 합성 44/44(303단언) · 정적 SQL v3 250/250 · 격리 PG18.7 14시나리오 62/62 · 반례 4/4 재현 | P2-G에서 **미재실행**(제품 코드 아님·브리프 지시대로 지문·결과만 연결) | 도구 검증 **PASS** · **운영 규모(17,401행) 실행 미검증** |
| **P2-C** | EXT-P1-04~07 + D03-FU-03 잔여 (p2c 10파일, sha `f9841bbd…`) | 36/36 (전 13/36) · P1-D 14/14 · 변이 10/10 KILLED · golden 14/14 · golden63 changedDocs 0 · 관련 38파일 배터리 전후 동일 | **36/36 PASS** · **14/14 PASS** · **golden 14/14 diff 0** · **golden63 changedDocs 0** · DB 경로는 실 PG18 HTTP(§2.4)로 확인 | **PASS** (정책 권고 3건은 **승인 대기**) |
| **P2-D** | EXT-P1-08·DB54 53 FAIL 전수 분류 + **F1 self-deadlock 최소 수정**(2파일) | 53 FAIL 3기준선 동일 재현, D-03 유발 0 · 분류 DEFECT 6 / BEHAVIOR_DRIFT 29 / TEST_ISOLATION 10 / TEST_FIXTURE_ENV 8 · F1 패치 후 200/9~57ms | **F1 해소 재확인** (reports 200/46ms·HELD 200/14ms·pm 200/10ms, 57014 0) · pm 정정 기존 시험 PASS · reports 정정 200/38ms(테스트 기대 1필드 차이 잔존) | F1 **PASS** · **F2~F8 별도 승인 대기** · **F6 계약 공백 분리 명시** |
| **P2-G** | 단일 통합 지문·통합 회귀 검증 | — | 통합 패치 2종·빌드·전 시험·충돌 0·RC2 드리프트 1건 발견 | **완료** (남은 승인 항목 별도) |

- **P2-D `F6` 분리 명시**: `routes/admin/power-map.ts` 정정 경로는 `validateAmountStatusConsistency`를 호출하지 않는다. 통합 트리에서도 `HELD`+`investmentAmount:100`+대응 후보 요청이 **400 없이 200으로 저장**됨(`pm.invalidAmountStatus=200`, `results/focus-integrated.json`). 브리프 지시대로 통합 패치에 넣지 않았으며, 중대 계약 공백으로 보고서에 분리 기록한다.
- P2-C 관련 관찰 2건(트랙 보고 §7 승계): ① `parse-golden-corpus` 스냅샷 불일치 88건은 기존(#862 계열)으로 통합 트리에서도 동일, ② P1-D 하네스·AUTH-S/RC2 관측 하네스는 삭제되어 있었으나 P2-G에서 동결 스크립트로 재구성해 실행했다.

---

## 4. 통합에서 확인된 상호작용 (신규 1건)

### RC2 안전성 16건 중 C01·C02가 통합 트리에서 FAIL (P1-D 기준선은 16/16 PASS)

- **현상**: 동결 스펙 `frozen-v228rc2-safety-spec.json` 의 `RC1-C01`(물리 키 불일치)·`RC1-C02`(중복 물리 키) 입력에서 통합 트리는 `decision=HOLD`, `replaced=false`, 기존 저장소 3행 보존. 기대는 `REPLACE` 후 행 상태 `[HELD, CONFLICT]` / `[HELD]`(금액 null).
- **직접 원인**: 스펙의 합성 eventId `event:doc-c0x:equity-capital-increase:EQUITY:1:CURRENT:rights_issue` 가 **구체 회차 토큰 `1`** 을 갖는데 양쪽 모두 정본 출처(PROVEN) 근거가 없어, P2-C `EXT-P1-05` 가드(`deriveProjectionAuthorityMode` SAME_EVENT_REFRESH 분기)가 `UNRESOLVED_HOLD`(`same-event-round-unproven:incoming=missing:UNPROVEN:stored=missing:absent`)를 반환하고 저장 교체 전에 멈춘다.
- **안전 기준 자체는 유지**: `linkRowDecision` 은 `decided=null`, `basis=physical-key-mismatch` / `ambiguous-physical-key` — 물리 키 불일치를 index·이름으로 자동 연결하지 않는다. 데이터 삭제·오연결 없음(보수적 보존).
- **실공시 영향 판단**: 실제 판독기 `deriveRoundState`는 `rights_issue`를 `NO_ROUND_FORMS`로 분류해 회차 토큰을 `no-round`(비구체)로 만든다. 따라서 실공시 유상증자 경로는 이 가드에 걸리지 않고 SAME_EVENT_REFRESH가 종전대로 허용된다. 동결 RC2 스펙이 비회차 서식에 임의의 구체 회차 `1`을 넣은 합성 eventId를 쓴 데서 생긴 **스펙 fixture 드리프트**다.
- **남은 결정**: (a) 동결 스펙 fixture를 실제 서식 토큰(`no-round`)이나 정본 회차 근거로 맞춰 기대를 갱신할지, (b) 이를 P2-C 계약의 잔여 관찰로 기록하고 그대로 둘지 — 별도 승인 사안. PHASE-1 동결 스펙이므로 P2-G에서 임의 수정하지 않았다.

---

## 5. 남은 승인 대기 항목

| # | 항목 | 상태·산출물 |
|---:|---|---|
| 1 | `FIND-07` A안 — 관리자 인스펙터 5상태(정상 금액·0원·미기재·금액 보류·금액 충돌) + 필드별 오류 | 격리 시안만 존재(`d03-p2c…/policy/p2c-policy-find07-admin-isolated.patch` sha `8c82ec1b…`, 미리보기 PNG/HTML). 미통합 |
| 2 | 텔레그램·요약 B안(보류·충돌 라벨·부분합 문구) + **골든 갱신** | 격리 패치 `p2c-policy-telegram-b-isolated.patch` sha `2dc7cfa5…`, 6시나리오 캡처 JSON. 채택 시 해당 표본 골든 갱신 필요. 미통합 |
| 3 | OpenAPI 문서화 제안(`amountStatus`·`amountStatusIssues` 등) | 문서 제안만(`openapi-amount-status-proposal.md`). 미반영 |
| 4 | **P2-D `F6`** — `power-map` 정정 경로 `validateAmountStatusConsistency` 누락 (중대 계약 공백) | 통합 트리 실측 200 수용 재확인. 미통합 — 승인 시 reports 경로와 공용 validator 통합 권고 |
| 5 | P2-D `F2~F8` 나머지 — F2 후보 스냅샷 캐시 영구 미저장 · F3 subject-search 과거 사명 누락 · F4 `ACODE="CB_"` 따옴표 정규식 · F5 `memoizeGet` 계측 헤더 유실 · F7 수동관계 개요 미노출 · F8 만기전사채취득 라벨 | 최소 수정안 보고 상태. 미통합 |
| 6 | P2-D 53 기존 FAIL의 게이트 편입·테스트 기대 갱신 결정 | 분류표 `d03-p2d…/01-classification-53.{csv,json}` 참조. P2-G는 게이트 편입·기대값 수정 없음 |
| 7 | P2-B 운영 규모 실행 (17,401행·46쿼리×페이지 스캔 시간·해시 비용) | 미측정 — 합성 1,209행·격리 PG18.7 검증까지만 완료 |
| 8 | `rhk103/DART-` 감사자료 전용 저장소 업로드 | 이번 산출물 업로드 안 함(브리프 범위 밖·권한 경계) |
| 9 | RC2 안전성 스펙 C01·C02 처리 방향 (§4) | 신규 결정 사항 |
| 10 | 운영 반영 PR·배포·커밋 | 사용자 최종 승인 필요 — P2-G는 통합 지문·검증만 수행 |

---

## 6. 운영 반영 전 최종 게이트 체크리스트

- [ ] **사용자 최종 승인** (운영 반영·PR·커밋 — 아직 없음)
- [ ] 반영 패치 확정: `cumulative-from-product-head.patch`(66파일) 또는 분할 적용 시 `p2g-from-p1d.patch`(18파일) — 적용 전 `git apply --check` OK, 적용 후 지문 `1.3` 대조
- [ ] 루트 빌드 체인: `pnpm run typecheck:libs` → api-server `tsc --noEmit` 0오류 → `node ./build.mjs` 성공
- [ ] 운영/스테이징 동급 **실 PostgreSQL 18.x**에서 `dart-template.test.mjs` 72/72 및 §2.4 정정 HTTP 시나리오(정상 200·위반 400·정합 HELD 200·power-map 200) 재확인
- [ ] F1 수정이 기대는 `ensureDisclosureDispatchSchema()` 선행 호출이 실제 기동 경로에서도 멱등·부수효과 없는지 확인(prewarm 경로와 중복 호출 안전)
- [ ] `admin-reports-api` 정정 시험의 `lowestAdjustmentPrice: null` 기대 불일치 처리 결정(테스트 갱신 또는 응답 정리) — F1과 별개
- [ ] §4 RC2 스펙 C01·C02 방향 결정 및 필요 시 스펙 갱신 재검증
- [ ] 골든: `dart-golden.test.mjs` 14/14 diff 0 유지, `parse-golden-corpus` 기존 88건 불일치를 게이트 기준으로 다룰지 결정
- [ ] 승인 대기 항목(§5) 중 이번 릴리스 포함 범위 확정 — F6·FIND-07·B안 등은 포함 시 별도 검증 필요
- [ ] 배포 후 스모크: reports/power-map 정정 API, 관리자 세션·CSRF, 텔레그램 실발송 경로는 발송 없이 렌더 스냅샷만 확인
- [ ] 롤백 계획: 패치 revert 커밋 1건으로 이전 제품 HEAD `2d06f523` 복귀 가능(스키마 변경 없음 — F1은 코드 1줄 호출 추가)
- [ ] 감사자료 `rhk103/DART-` 업로드(승인 시) 및 업로드 검증 스크린샷

---

## 7. 경계·정리 확인

- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`·`git status --porcelain` = `?? BLOCKED.md` · `?? reports/` (작업 전후 동일, 쓰기·커밋·푸시·PR 0).
- 기존 동결 증거 6폴더 무변경: `d03-p0a` 6/6 · `d03-p1d` 16/16 · `d03-p2a` 41/41 · `d03-p2b` 30/30 · `d03-p2c` 26/26 · `d03-p2d` 139/139 = **258/258 OK**.
- 운영 DB 접속 0 · 외부 수집/실발송 0 · AI 호출 0. PG18.7은 127.0.0.1:55435 격리 합성 DB만 사용, egress guard로 비루프백 차단.
- 종료·정리: 각 실행 후 `pg_ctl stop` rc 0, `postmaster.pid` 없음, 포트 **55435 FREE**, `/workspace/.tmp/d03_p2g`·`/workspace/.tmp/p2g-pgdata`·`/workspace/.tmp/p2g-run` 삭제 확인.
- 자원 피크: PGDATA 68.2MiB + sysroot 74.3MiB = PG 런타임 **142.5MiB**; 통합·P1-D 두 빌드 트리 포함 `.tmp` 합계 **0.615GiB**(1.0GiB 상한 이내); MemAvailable 최저 2.786GiB; 디스크 여유 최저 224.3GiB.

## 8. 한계

- 실 운영 DB·실 DART 수집·실 텔레그램 발송은 수행하지 않았다.
- P2-B 조사 도구는 별도 도구이므로 P2-G에서 재실행하지 않고 지문·결과만 연결했다(운영 규모 실행은 여전히 미검증).
- `parse-golden-corpus` 필드 스냅샷 88건 불일치의 개별 원인 재분석은 이번 범위 밖이며, P1-D/P2-A/P2-C와 동일 수준(변화 0)임만 확인했다.
- RC2 안전성 실패 2건은 동결 스펙 픽스처와 P2-C 계약의 드리프트로 규명했으나, 스펙 수정은 승인 사항으로 남겼다.
- 기존 11파일 53 FAIL 전체 재실행은 P2-D 산출물 범위이며, P2-G는 brief가 지정한 정정 핵심 시험(2건)과 집중 HTTP 시나리오만 실 PG18에서 재확인했다.

---

## 9. 산출물 목록 (자기 제외 비순환 `SHA256SUMS.txt`)

```
downloads/d03-p2g-integrated-20261228/
  00-P2G-INTEGRATED-REPORT.md          (본 보고서)
  p2g-from-p1d.patch                    (P1-D 기준 18파일, 185,456 B)
  cumulative-from-product-head.patch    (제품 HEAD 기준 66파일, 1,256,803 B)
  results/
    fingerprints.json                   (패치·커밋 체인·dist·변경 소스 지문)
    integration-apply.json              (적용 순서·충돌 분석·apply --check)
    test-summary.json                   (모든 시험 수치·판정)
    resource-and-cleanup.json           (PG·자원 피크·정리·경계 확인)
    golden63-compare.json / golden63-p1d.json / golden63-integrated.json
    focus-integrated.json / .http.jsonl / .node.log / .summary.json / .postgres-server.log
    patterns-correction/                (정정 기존 시험 2건: 결과·로그·PG 로그)
    dart-template-pg18/                 (72/72 결과·로그·egress·PG 로그)
    auth-s-observation-integrated.json
    auth-01-04-integrated.json
    rc2-safety-integrated.json / rc2-safety-p1d.json
    p2g_pg.py · p2g_focus_verify.mjs · p2g_egress_guard.mjs · p2g_http_probe.mjs · golden63_hashes.mjs
  logs/
    tsc.log · build-integrated.log · build-p1d.log · tsc-p1d.log
    d03-p2a-price-regression.log · d03-p2c-identity-evidence.log · d03-p1d-structural-fixes.log
    dart-golden.log · parse-golden-corpus.log · dist-files.sha256
  SHA256SUMS.txt                        (자기 제외 비순환)
```
