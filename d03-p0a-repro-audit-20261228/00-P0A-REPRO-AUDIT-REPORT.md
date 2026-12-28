# D-03 P0-A 제품 적용성·독립 재현 가능성 감사 보고

- 작성: 2026-12-28 (Asia/Seoul) · 단일 감사 담당 · 비운영 격리 사본 전용
- 승인 근거: `DART 외부 독립 기술감사 v8.28` §14 반영 (2026-12-28 08:31 KST, hk 승인) — D-03 격리 구조 재건 공정 **최종 수락·종결·동결**, 본 작업은 **P0-A: 제품 적용성 및 독립 재현 가능성 감사**
- 최종 동결 기준선(무변경): 감사 저장소 `rhk103/DART-` 커밋 `34ef2327b62e02a0cae4f10b11229155a3b33b1b` / `d03-v827-auth-s-final-20261228/` · `dart-client` dist `8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f` · `service` dist `9549d1edcc058d858efda47c5c7d2f410b6441c02cd7263073496b27d08b0af0` · `AUTH-S` patch `38bbaabfd49197f36152e2b9e8631e44ee0ed3d49d4c83be7842f585c0217f57`
- 산출물 폴더: `/workspace/downloads/d03-p0a-repro-audit-20261228/`
- 격리 임시 사본: `/workspace/.tmp/d03_p0a_repro/` (작업 완료 후 삭제) · 검증용 원 경로 재빌드 사본 `/workspace/.tmp/d03_auth_s_check/` (삭제)
- 금지 경계 준수: 제품 저장소(`/workspace/dart`·GitHub `rhk103/dart`·CI) **쓰기 0**, 운영 DB 접속·쓰기 0, 기존 오염 교정⑥ 0, 외부 수집·실발송·Gemini·Codex 0, 기존 패키지 덮어쓰기·삭제 0. **`RC2-to-cand`와 개별 델타 중복 적용 0.**

---

## 0. 결론 요약

| 구분 | 결과 |
|---|---|
| 제품 저장소 HEAD | `/workspace/dart` HEAD **`2d06f5234018261301610ca72474a69fda299223`** — 과거 기준선과 **동일(차이 0)**. tree `95eee996…`, status `?? BLOCKED.md`·`?? reports/`(기존 untracked) 뿐. 감사 종료 시점까지 **작업 트리 파일 변경 0** |
| 동결 패키지 무결성 | v225(선행 기준선) 포함 9개 패키지 `sha256sum -c SHA256SUMS.txt` **전 항목 OK** (45/45·34/34·37/37·47/47·66/66·27/27·34/34·30/30·508/508) |
| 감사 저장소 일치 | GitHub `rhk103/DART-` 커밋 `34ef2327…`의 `d03-v827-auth-s-final-20261228/` 31파일 blob sha·크기 = 로컬 31파일 **31/31 일치**, 누락 0 |
| 패치 체인 복원 | v226 이전 기준선(v225 스냅샷) → **v226 → v227 → v228 → RC1 → RC2 → RC2+Δ(delta) → RC2+Δ+AUTH(cand) → AUTH-S** 8단계를 깨끗한 격리 사본에서 순서대로 재적용 — **전 단계 `git apply --check` OK·적용 성공**, 단계별 파일 sha256·빌드 지문 **전부 동결값과 일치** |
| 누적 diff | v225→AUTH-S `cumulative-diff.patch`(39파일), 제품 HEAD→AUTH-S `cumulative-diff-from-product-head.patch`(53파일) — 각각 깨끗한 기준 트리에 적용 후 최종 트리와 **diff 0(IDENTICAL)** |
| 최종 `dart-client` dist | **`8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f`** (789,446 B) — p0a 경로·원 경로 빌드 모두 **바이트 1:1 일치** |
| 최종 `service` dist | **`9549d1edcc058d858efda47c5c7d2f410b6441c02cd7263073496b27d08b0af0`** (3,012,430 B) — 원 경로(`/workspace/.tmp/d03_auth_s_check/dart`) 클린 재빌드로 **정규화 없이 바이트 1:1 일치**. p0a 경로 빌드는 pino `outputDir` 경로 문자열 1곳(3B 길이차)만 다르며 그 1곳 정규화 후 **바이트 동일**(원인 분리·임의 허용 아님) |
| 최종 `AUTH-S` patch | **`38bbaabfd49197f36152e2b9e8631e44ee0ed3d49d4c83be7842f585c0217f57`** (15,528 B, 6파일 255줄) — 일치. 적용 후 변경 6소스 sha256 **6/6 동결 일치** |
| 중복 적용 위험 | **3개 지점 명시·실측 확인** — ① `RC2-to-cand.patch`(통합) ↔ `rc2-to-rc2-delta.patch`+`delta-to-cand.patch`(개별) 택1 ② `auth-s-to-delta.patch`는 파일명과 달리 **cand(S7) 트리 전용** ③ 사전 계보 패키지의 스킵 diff·`src-all.diff` 혼용 금지 (§4) |
| 문서 불일치 발견 | `d03-v228-impl-20261227` 보고서가 `v227-to-v228.patch`를 "17파일(신규 3, 수정 14)"로 기재했으나 실측 **18파일(수정 15 + 신규 3)** — 문서 산술 오류, 패치·소스·지문 영향 0 (§9.3) |
| P0-A 판정(권고) | **독립 재현 가능 · 제품 적용성 확인(PASS), 단서 2건** — 서비스 dist의 빌드 경로 문자열(재현 시 경로 일치 또는 1곳 정규화 필요), 공개 계약 조건부 필드 `amountStatus`(HELD\|CONFLICT)가 제품 적용 시 별도 계약 결정 사항. 제품 병합·배포는 별도 승인 사항 |

---

## 1. 범위·경계

**수행한 것**: `/workspace/dart` HEAD·status 확인, 동결 패키지 SHA256SUMS 재검증, 감사 저장소(GitHub) 트리 대조, v226 이전 기준선(v225)부터 AUTH-S까지 패치 체인·전수 파일 목록·누적 diff·파일별 SHA-256 작성, 깨끗한 격리 사본에서 최종 후보 재구성, 빌드 설정·의존성·런타임 버전 기록, `tsc --noEmit`·`node ./build.mjs` 실행, 최종 및 단계별 지문 1:1 대조, 중복·순서 오적용 위험 실측, 임시 폴더 정리, `/workspace/dart` 무변경 증명.

**수행하지 않은 것**: 회귀 시험(`node --test`·골든·코호트·변이) 재실행(동결 패키지의 기존 결과를 인용만 함 — 본 감사는 재현·적용성 감사), 운영 DB 접속·쓰기, HTTP/브라우저·실제 DART/viewer 요청, GitHub·CI 쓰기, 실발송, Gemini·Codex, 제품 저장소 변경·병합·배포, 기존 패키지 수정.

---

## 2. 기준선 확인

### 2.1 제품 저장소 (`/workspace/dart`)

| 항목 | 값 | 판정 |
|---|---|---|
| HEAD | `2d06f5234018261301610ca72474a69fda299223` | 과거 기준선과 **동일** (차이 0) |
| `HEAD^{tree}` | `95eee996c889d0c798efe51148efaf2d13bf49b8` | — |
| `git status --porcelain` | `?? BLOCKED.md`, `?? reports/` | 감사 착수 전부터 존재하던 미추적 항목, 그대로 |
| `git diff` / `git diff --cached` | 비어 있음 | 작업 트리·인덱스 변경 0 |
| 감사 중 수정된 작업 트리 파일 | 0개 | (`.git` 메타만 읽기 전용 `git status` 인덱스 캐시 갱신으로 mtime 접촉 — 내용·커밋 무변경) |

### 2.2 감사 저장소 (`rhk103/DART-`)

| 항목 | 값 |
|---|---|
| 커밋 | `34ef2327b62e02a0cae4f10b11229155a3b33b1b` (2026-12-27T23:11:57Z, `main` HEAD) |
| 폴더 | `d03-v827-auth-s-final-20261228/` (31파일) |
| 대조 방법 | GitHub `git/trees/34ef2327…?recursive=1`의 blob `sha`·`size` ↔ 로컬 `/workspace/downloads/d03-v827-auth-s-final-20261228` 31파일 `git hash-object`·크기 |
| 결과 | **31/31 일치, 누락 0** |

### 2.3 동결 패키지 SHA256SUMS 재검증 (`sha256sum -c SHA256SUMS.txt`)

| 패키지 | 항목 수 | 결과 |
|---|---:|---|
| `dart-main-d03-v225-impl-20261226` (v226 이전 기준선 스냅샷) | 508 | **508/508 OK** |
| `d03-v226-impl-20261227` | 45 | **45/45 OK** |
| `d03-v227-impl-20261227` | 34 | **34/34 OK** |
| `d03-v228-impl-20261227` | 37 | **37/37 OK** |
| `d03-v228-rc1-impl-20261227` | 47 | **47/47 OK** |
| `d03-v228-rc2-impl-20261227` | 66 | **66/66 OK** |
| `d03-rc2-final-gate-ab-20261227` | 27 | **27/27 OK** |
| `d03-rc2-delta-final-auth-20261228` | 34 | **34/34 OK** |
| `d03-v827-auth-s-final-20261228` | 30 | **30/30 OK** |

### 2.4 동결 지문 실물 확인

| 지문 대상 | 동결값 | 실물 확인 |
|---|---|---|
| AUTH-S patch | `38bbaabfd49197f36152e2b9e8631e44ee0ed3d49d4c83be7842f585c0217f57` | `d03-v827-auth-s-final-20261228/minimal-delta/auth-s-to-delta.patch` **일치** (15,528 B) |
| `dart-client` dist | `8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f` | `…/minimal-delta/delta-dist-dart-client.mjs` **일치** (789,446 B) |
| `service` dist | `9549d1edcc058d858efda47c5c7d2f410b6441c02cd7263073496b27d08b0af0` | `…/minimal-delta/delta-dist-service.mjs` **일치** (3,012,430 B) |

---

## 3. 패치 체인 복원 (v226 이전 기준선 → AUTH-S)

### 3.1 기준선 정의

- **S_init** = 제품 HEAD `2d06f52`의 `git archive HEAD` (깨끗한 트리, 미추적 `BLOCKED.md`·`reports/` 제외).
- **S0(v225, v226 이전 기준선)** = S_init + `dart-main-d03-v225-impl-20261226/patched/{src,test}` 스냅샷 덮어쓰기(190+278=468파일). 이 스냅샷은 제품 HEAD 대비 v1~v225 D-03 누적 체인의 결과이며, SHA256SUMS 508/508 OK·`.tmp/d03_v225_impl/dart` 소스와 diff 0임을 확인했다.
- 사전(v226 이전) 계보는 패키지 문서·diff로만 확인하고 재적용하지 않았다(패키지별 경로 접두사가 제각각이고 `src-all.diff`·스킵 diff가 섞여 있어 그대로는 직렬 적용 대상이 아니다 — `patch-chain-manifest.json > preV226Lineage`). 계보: `dart-main-d03-impl-20261224(v1)` → `v2` → `v21` → `v22` → `v221` → `v222` → `v223` → `v224` → `v225`.

### 3.2 체인 단계표 (모두 `git apply --check -p1` OK → `git apply -p1` 성공)

| # | 버전 | 패키지 | 패치 파일 (상대경로) | 패치 sha256 | 바이트 / 줄 | 파일 수 | +/− | 승인 근거 |
|---:|---|---|---|---|---:|---:|---:|---:|---|
| 1 | v2.2.6 (v226) | `d03-v226-impl-20261227` | `v225-to-v226.patch` (plain `diff -ruN`, git apply -p1로 적용) | `8523250d4147560db9b0a507e8211a2121e170dbb52268b4a2990545f8a6a063` | 193,874 / 3,090 | 20 (M14·A6) | +1,778 / −307 | v8.18 CONDITIONAL GO (#171976) · U-R1a·R1b·R1d·R2a·R3a·R3b·R4a |
| 2 | v2.2.7 (v227) | `d03-v227-impl-20261227` | `v226-to-v227.patch` | `6b5ce01ab2aaaaa996e6533d1b95b0413f25484cb1f1c8d09f4b327f1bf7f298` | 139,991 / 2,411 | 12 (M8·A4) | +1,557 / −305 | v8.20 §15 조건부 승인 (#172659) · V227-A~D·G |
| 3 | v2.2.8 (v228) | `d03-v228-impl-20261227` | `v227-to-v228.patch` | `53328e09d990fe58f643b60d0a72897c7419efa189c08d6366a95578a77f46fc` | 155,150 / 2,626 | **18 (M15·A3)** ⚠ 보고서 기재 17 | +1,752 / −197 | v8.22 §16 (#173228) · V228-A~H |
| 4 | v2.2.8-RC1 | `d03-v228-rc1-impl-20261227` | `v228-to-v228-rc1.patch` | `885a1747771371116022b9cf867a9e230beac692ebde4f2156712f02a0e31dd2` | 105,364 / 1,713 | 17 (M14·A3) | +1,114 / −118 | v8.23 §20 (#173561) · EXT-V228-01~06 + `amountStatus` 최소 계약 |
| 5 | v2.2.8-RC2 | `d03-v228-rc2-impl-20261227` | `rc1-to-v228-rc2.patch` | `8f33b3dbc95027c2db90b66cf703048f3e8be80da69df1437a3f2006b0a971d9` | 65,898 / 1,018 | 5 (M5) | +573 / −163 | v8.24 §16 (EXT-RC1-01~08) |
| 6 | RC2+Δ (delta) | `d03-rc2-final-gate-ab-20261227` | `minimal-delta/rc2-to-rc2-delta.patch` | `dd99b517cb6297a229481cb33798b1da18b5ba46a667710a7031d90a7f47d1f1` | 18,212 / 247 | 1 (M1: `service.ts`) | +116 / −93 | v8.25 §6~7·§16·§17 (2026-12-27 23:45, hk) · EXT-RC2-01·02 |
| 7 | RC2+Δ+AUTH (cand) | `d03-rc2-delta-final-auth-20261228` | `minimal-delta/delta-to-cand.patch` | `fd785557947f26c26eed8f32ef87cee3056b5335f79bd5c5538147618eacaca6` | 5,229 / 74 | 2 (M2: `service.ts`·`recipient-projection-authority.ts`) | +48 / −1 | v8.26 §14 (2026-12-28 00:37, hk) · AUTH |
| 7-대안 | (S5→S7 직접) | 동일 패키지 | `minimal-delta/RC2-to-cand.patch` **(통합 — 위 6·7과 택1)** | `5e9a194d6a2769ae7c9905a02d6e22b345eaae5afb5dc23029f1e60e5f988e19` | 23,339 / 319 | 2 (M2) | — | 적용 결과 S7은 개별 경로와 **바이트 동일**(`cmp` 2/2 일치) |
| 8 | AUTH-S (최종) | `d03-v827-auth-s-final-20261228` | `minimal-delta/auth-s-to-delta.patch` | `38bbaabfd49197f36152e2b9e8631e44ee0ed3d49d4c83be7842f585c0217f57` | 15,528 / 255 | 6 (M6) | +107 / −14 | v8.27 §12 (07:20, hk) · v8.28 §14 최종 종결·동결 (08:31) |

- 무결성: 각 단계 적용 직후 해당 패키지의 `changed-files.txt`/지문 JSON/보고서의 **파일별 sha256과 대조** — v226 20/20, v227 12/12, RC2 `service.ts f5250be9…`·`authority a031c75c…`, delta `service.ts 7ea2f920…`, cand `service.ts e3a9d1d2…`·`authority 34fb724d…`, AUTH-S 6/6 전부 일치. v228·RC1은 중간 체크포인트 빌드 지문(§8)으로 확인.
- 체인 전체에서 **삭제(D) 0건, `package.json`/`pnpm-lock.yaml` 변경 0건**. 변경 파일 53개(제품 HEAD 기준): 소스 38 · 시험 13 · 빌드 1 · 관리자UI 1. 그중 v225→AUTH-S 체인 변경은 39개, v226 이전 스냅샷 전용은 14개.

---

## 4. 중복 적용·순서 위험 지점 (실측)

| ID | 위험 | 실측 결과 | 규칙 |
|---|---|---|---|
| **DUP-1** | `RC2-to-cand.patch`(통합)와 `rc2-to-rc2-delta.patch` + `delta-to-cand.patch`(개별)를 **둘 다** 적용 | S6(delta) 트리에서 `git apply --check RC2-to-cand.patch` → **exit 1** (`error: patch failed: …service.ts:5018 / patch does not apply`). S7(cand) 트리에서 세 패치 모두 `--check` **exit 1** | S5→S7은 통합 1패치 또는 개별 2패치 **택1**. 두 경로 결과는 바이트 동일 |
| **DUP-2** | `auth-s-to-delta.patch`를 cand(S7) 없이 delta(S6)·RC2(S5)에 적용 또는 S8 재적용 | S6에서 `--check` **exit 1** (`patch failed: …recipient-projection-authority.ts:311`, `service.ts:4983`); S5에서 **exit 1**; S8 적용 후 재적용 **exit 1** | 파일명이 `auth-s-to-delta`여도 실제 대상은 **cand(S7) 트리**. 반드시 S7 다음 |
| **DUP-3** | 사전(v226 이전) 계보 패키지의 직접 스킵 diff·전체 스냅샷 diff 혼용 | `dart-main-d03-v221-impl-20261225/diffs/`에 `v21-to-v221.diff`(직접 스킵)와 `v22-to-v221.diff`(증분)가 병존. 각 `src-all.diff`는 해당 패키지 baseline 대비 전체 diff이며 경로 접두사가 패키지마다 상이 | 계보는 선형 증분 경로만 사용(본 감사는 v225 스냅샷 고정으로 재적용 안 함) |

---

## 5. 전체 파일 추가·수정·삭제 목록 · 누적 diff

- **누적 diff 산출물** (둘 다 깨끗한 기준 트리에 `git apply -p1` 적용 후 최종 S8과 `diff -rq` **0 = IDENTICAL** 확인):
  - `cumulative-diff.patch` — S0(v225)→S8(AUTH-S), 39파일, 516,275 B, sha256 `335041b66963b18382e1d5cd3b86633e0ade62405b9861ba9e4306f44e6480dc`
  - `cumulative-diff-from-product-head.patch` — 제품 HEAD→S8, 53파일, 1,031,495 B, sha256 `9621931bbb854307a66e583a9e13f96603f84d7a146475efb59d2ece3bc35259`
- 단계별 +/−: S0(v226 이전 스냅샷) +7,277/−409(27파일) → v226 +1,778/−307 → v227 +1,557/−305 → v228 +1,752/−197 → RC1 +1,114/−118 → RC2 +573/−163 → Δ +116/−93 → AUTH +48/−1 → AUTH-S +107/−14. **삭제 0건.**
- 파일별 상세(변경 원인·계약·호출부·하류 영향·단계별 sha256)는 `file-impact-matrix.json`(53파일 전체). 아래 표는 그 목록·최종 SHA-256 전문이다.

| 파일 | 도입/첫 변경 | 변경 버전(상태) | 최종 sha256 | 최종 바이트 |
|---|---|---|---|---|
| `build.mjs` | S3 M | v2.2.8(M, +7/-0) → v2.2.8-RC1(M, +4/-0) | `a440b6275e10bd5ad784b14a846bdbc8390cd684989f1fa306a0ee0281ab00a8` | 19139 |
| `src/dart-bot/capital-actions.ts` | S0 M | v2.2.5(M, +90/-28) | `bdba7586ec9d65dac1a8029947cf81e5102626d39fa1e63d41393368baaed4ca` | 18079 |
| `src/dart-bot/dart-client.ts` | S0 M | v2.2.5(M, +208/-40) → v2.2.6(M, +36/-4) → v2.2.7(M, +3/-3) → v2.2.8(M, +65/-0) → v2.2.8-RC1(M, +47/-2) → AUTH-S(M, +3/-0) | `bb58d1b3547afd3c3931b5899c5ddd966ec6ee01df28c7ce93c9ebe3a4424299` | 183783 |
| `src/dart-bot/extracted-field-policy.ts` | S1 M | v2.2.6(M, +3/-2) | `d973f6034b3f9537b1a7bda50063fa6349db48ca8ec39e3b34436285614a57f6` | 22187 |
| `src/dart-bot/extracted-store-guards.ts` | S1 M | v2.2.6(M, +5/-19) → v2.2.8(M, +5/-0) → v2.2.8-RC1(M, +4/-1) | `e47e2d5f721f3da205888096f0b8ebd2896940bd8347aee3c9c9f1789423f4b5` | 13891 |
| `src/dart-bot/parse/allocation-evidence.ts` | S3 A | v2.2.8(A, +137/-0) | `5ddbe4ecd776fbff90469a13ed13e833eba2af37f9d6c8ae851d4511e279235e` | 7798 |
| `src/dart-bot/parse/amount-evidence.ts` | S2 A | v2.2.7(A, +278/-0) | `0311ae988d28e6f70d13b5e1bd0997b47c811a2fa4ac80df731a78402c29bfc1` | 13933 |
| `src/dart-bot/parse/correction-table.ts` | S0 M | v2.2.5(M, +199/-19) | `611e39ccdf3a08e70f9fba57cf88db3f9e4e3e0454d91b67acb27c4ffe49f8b7` | 27398 |
| `src/dart-bot/parse/document-attribution.ts` | S0 A | v2.2.5(A, +1076/-0) → v2.2.8(M, +12/-0) | `e679f5883d1de4a51bea08bb103ea68ba76523a0dce70d6b6649b941b859a689` | 66591 |
| `src/dart-bot/parse/event-attribution.ts` | S4 A | v2.2.8-RC1(A, +204/-0) | `84976de7731e09df0defb0b72abc4d9650f39abaa6ac2c7f4816a18c3cd0a3a3` | 12864 |
| `src/dart-bot/parse/event-identity.ts` | S2 A | v2.2.7(A, +170/-0) | `1fe740cf959b87300db8aa5d5966d6e3647922427d4f6d4f915e9f084210a5fe` | 7479 |
| `src/dart-bot/parse/funds.ts` | S1 M | v2.2.6(M, +12/-11) | `d7f559cd0e1691bf86ec2d96d5294c04f12c0d82032942a3acaa02a51555a1b4` | 56010 |
| `src/dart-bot/parse/guards.ts` | S0 M | v2.2.5(M, +36/-14) → AUTH-S(M, +36/-10) | `cb8abafc96b682c617b0473756dcbe694930ed7e20f3b9d2333454bab72837ff` | 19176 |
| `src/dart-bot/parse/internal-decisions.ts` | S1 A | v2.2.6(A, +71/-0) → v2.2.7(M, +57/-1) → v2.2.8(M, +22/-0) → v2.2.8-RC1(M, +15/-0) → AUTH-S(M, +6/-0) | `97fde4bf9c89228b6e1ad9ad3bff2ab6be9ffdd8e60ee13503c445e50ef000b0` | 9787 |
| `src/dart-bot/parse/price-evidence.ts` | S0 A | v2.2.5(A, +152/-0) → v2.2.6(M, +22/-9) | `6a345830506885bb9eda42596ccede808249cd06f7f63732a1aaae6372b13b13` | 9695 |
| `src/dart-bot/parse/price-role-evidence.ts` | S3 A | v2.2.8(A, +199/-0) | `bca6b23a0cedf1d601a3ac348d862136a179f803bfb93e75bafb322252cba8fc` | 11354 |
| `src/dart-bot/parse/pricing-discount.ts` | S0 A | v2.2.5(A, +1248/-0) | `ea54339e8fe889de7986462850ef48df486e6853de649efef4b6f4e6a6a1bcc9` | 67075 |
| `src/dart-bot/parse/recipient-projection-authority.ts` | S4 A | v2.2.8-RC1(A, +311/-0) → v2.2.8-RC2(M, +188/-25) → RC2+Δ+AUTH(M, +45/-1) → AUTH-S(M, +19/-2) | `15beb2448ccf9cb6d14f3c40cffe7acf21da99c2f5c12dfb3937b2ab50b37886` | 31558 |
| `src/dart-bot/parse/recipient-row-identity.ts` | S4 A | v2.2.8-RC1(A, +41/-0) → v2.2.8-RC2(M, +26/-1) | `7a8f05f778cd5cc356d30210ec87e9b5e41bb7c4569358b307224b8f43b7f3d5` | 3215 |
| `src/dart-bot/parse/scope-identity.ts` | S1 A | v2.2.6(A, +81/-0) → v2.2.7(M, +86/-23) | `ea9269e3a9fa98ebef54c469ba0fd2568cb650f29b94330cc8713ce24edce61e` | 7429 |
| `src/dart-bot/parse/structured-align.ts` | S0 M | v2.2.5(M, +259/-31) → v2.2.6(M, +39/-27) | `4c6ee99a575977d32b473d2a9214d94912b1f3d59c93aa0828d5c015f0ca4f30` | 42460 |
| `src/dart-bot/parse/structured-assemble.ts` | S0 M | v2.2.5(M, +75/-31) → v2.2.6(M, +20/-30) | `7e612a720d5e8ba00f8f3085c1b74c48465fd297828667299ea3aa06f17c44ba` | 51909 |
| `src/dart-bot/parse/structured-context.ts` | S0 M | v2.2.5(M, +100/-28) → v2.2.6(M, +132/-19) → v2.2.7(M, +10/-1) → v2.2.8(M, +21/-7) → AUTH-S(M, +39/-2) | `e7ba5b71998e381eed592bbd9c9ec74a20cbc318d416c9cd887c2a1461f40bb4` | 40888 |
| `src/dart-bot/parse/structured-decisions.ts` | S0 A | v2.2.5(A, +130/-0) → v2.2.6(M, +166/-26) → v2.2.7(M, +13/-3) | `138f35c4cf0b687ad11e7c13d88a4c4f5e28bf3e2455d794a183ae81963d7d15` | 13740 |
| `src/dart-bot/parse/structured-fields/conversion.ts` | S0 M | v2.2.5(M, +326/-30) → v2.2.6(M, +61/-24) | `02d60dda483ce05705a7f608952235bb94267273e80301c2a2aa5af514755748` | 41299 |
| `src/dart-bot/parse/structured-fields/funding.ts` | S0 M | v2.2.5(M, +937/-98) → v2.2.6(M, +102/-24) → v2.2.7(M, +34/-10) → v2.2.8(M, +24/-0) → v2.2.8-RC1(M, +20/-1) | `c31e18f4204d547e98a5d41577585dcb962eef2f2943fb88a3fe84d1cc48c664` | 89653 |
| `src/dart-bot/parse/structured-fields/issuance.ts` | S0 M | v2.2.5(M, +68/-45) | `fbc3b9a9a1bb029191c7824b5bf866fc431f3e6310e9ea2c49b8eb39ea81b8aa` | 30977 |
| `src/dart-bot/parse/structured-fields/recipients.ts` | S0 M | v2.2.5(M, +18/-8) → v2.2.8-RC1(M, +18/-1) | `0b570da8ee52a6d188a7a5451f3994cc1479bcb3496b7526310f96390463b6c4` | 6648 |
| `src/dart-bot/parse/structured-fields/treasury-bond.ts` | S1 M | v2.2.6(M, +60/-76) | `9bec8650d81437c1be5b114664d33567918f7fcd873d8d104a8984e8099f4217` | 48131 |
| `src/dart-bot/parse/structured-readers.ts` | S0 M | v2.2.5(M, +313/-37) → v2.2.6(M, +59/-32) → v2.2.7(M, +391/-162) → v2.2.8(M, +534/-100) → v2.2.8-RC1(M, +146/-26) | `3ae0c38882e1d526a4a896dcaae1380689da6e0330e0631879fd1bdda2736ce6` | 214148 |
| `src/dart-bot/parse/table-role-boundary.ts` | S2 A | v2.2.7(A, +186/-0) → v2.2.8(M, +19/-5) → v2.2.8-RC1(M, +3/-1) | `481e73cbef8626529cdbe82027107da4e4ac204c66157d3a5c5400403ccfbeeb` | 12987 |
| `src/dart-bot/parse/tables.ts` | S0 M | v2.2.5(M, +19/-0) → v2.2.8(M, +266/-29) | `70ccc010ae9feda6d30a5b9988c2d3ea6e5b99912633aa2f1132d7b1edd89848` | 22832 |
| `src/dart-bot/parse/target-allocation.ts` | S1 A | v2.2.6(A, +256/-0) → v2.2.7(M, +175/-102) → v2.2.8(M, +147/-30) → v2.2.8-RC1(M, +11/-4) | `bc53b8fa203cd0511122071ad37a7b1f402ea71a1443b242ac6f6d3ef57356a7` | 25917 |
| `src/dart-bot/parse/threshold-contracts.ts` | S1 A | v2.2.6(A, +235/-0) | `2e19e6fa89c77107871bd77ac4785da7bbffa3e4b9a275ae81f50c26540c48f7` | 10665 |
| `src/dart-bot/parse/treasury-bond-event.ts` | S1 A | v2.2.6(A, +221/-0) | `c7a6f2966b90c5dddb4f2ddeb3b0c932d8e744d6c000aa2d6158d0514902453c` | 12959 |
| `src/dart-bot/renderers/index.ts` | S3 M | v2.2.8(M, +11/-1) → v2.2.8-RC1(M, +4/-1) | `723a2a8376e6f33b0653b5d2e385780c950b3d2a4e0f94697a9ce2364b76dc53` | 45393 |
| `src/dart-bot/service.ts` | S1 M | v2.2.6(M, +71/-4) → v2.2.8(M, +120/-22) → v2.2.8-RC1(M, +250/-75) → v2.2.8-RC2(M, +331/-122) → RC2+Δ(M, +116/-93) → RC2+Δ+AUTH(M, +3/-0) → AUTH-S(M, +4/-0) | `5d7c4dea548865b777ae1003e83813ce6dd4b306aed9558068b7949654e372f6` | 558895 |
| `src/dart-bot/types.ts` | S4 M | v2.2.8-RC1(M, +6/-0) | `665cf05454318e5866a5ac29aa4c145c602559095aa3ab3d28223d89aeae3688` | 32280 |
| `src/routes/public.ts` | S3 M | v2.2.8(M, +1/-1) → v2.2.8-RC1(M, +21/-1) → v2.2.8-RC2(M, +18/-8) | `68888ddf7a2bbfe733328876e04bc595926a5afd61091a9a133a0398df734d74` | 49376 |
| `test/d03-discount-contract.test.mjs` | S0 A | v2.2.5(A, +296/-0) | `62894b4b8c9d2a666c3176ebafb6d9ba1b9cddeacc9ef7ee544b5a188bf93617` | 17467 |
| `test/d03-v2-cases.mjs` | S0 A | v2.2.5(A, +229/-0) | `788a743961822efc6ac63bdf797668119420ba0bf8efe74d2aee29e6e9e04fbc` | 20448 |
| `test/d03-v2-evaluate.mjs` | S0 A | v2.2.5(A, +49/-0) | `401ef6d25aedd011f672fd0738900d395db1c0c7a7fb4657bb85169ed2f0c224` | 2419 |
| `test/d03-v2-structural-correction.test.mjs` | S0 A | v2.2.5(A, +17/-0) | `46409d60127f62be90c00054f1e871c9b3e6cf0136e489e6b4da67f45fe9a5c4` | 665 |
| `test/d03-v21-cases.mjs` | S0 A | v2.2.5(A, +295/-0) | `91a5ed0efc3c1dc4fd5a4e19ba47440849db396c4cadf5faafeb3a8382407791` | 22295 |
| `test/d03-v21-evaluate.mjs` | S0 A | v2.2.5(A, +51/-0) | `0936a8d9990d2167f018656d8cfb70aebe44a716cd7595f130ee95a5f31cedc5` | 2437 |
| `test/d03-v21-structural-correction.test.mjs` | S0 A | v2.2.5(A, +17/-0) | `b0ea9e11d6f973cbd61abc4268fe6d6f27b7984b03b717a272c7a555be3533a3` | 615 |
| `test/d03-v221-structural-correction.test.ts` | S0 A | v2.2.5(A, +371/-0) | `9e242fd1ccb3d87ed6d3b248a0005af43436b7a64b411deb016664974c0eec23` | 26487 |
| `test/d03-v222-structural-correction.test.ts` | S0 A | v2.2.5(A, +354/-0) | `7dcf3d946ff5e7dc2206cb0f9b0c0d6c84c7fb5fd841600d07ce0b413e007085` | 26302 |
| `test/d03-v223-structural-correction.test.ts` | S0 A | v2.2.5(A, +344/-0) | `b96d6b2cd786567efe39e0814ac20afb5fa47dce339a7e82944da8e87bd91795` | 29016 |
| `test/d03-v226-storage-decisions.test.mjs` | S1 A | v2.2.6(A, +126/-0) | `2304a234e68e5fac085e03eaac0665cca61c2cf2e79d45968c6625f7f6480539` | 8480 |
| `test/d03-v227-structural-correction.test.mjs` | S2 A | v2.2.7(A, +154/-0) | `806f775b913cb2a61eacb9d1f74a76f4357e650277f36cc0b799523cc8c08ada` | 12013 |
| `test/d03-v228-structural-correction.test.mjs` | S3 A | v2.2.8(A, +156/-0) | `566899ada1fa2929b917c77adc040c22a1cb7856de1c9ad47431f8aed51465d4` | 11808 |
| `dart-admin/src/lib/inspector-model.ts` | S3 M | v2.2.8(M, +6/-2) → v2.2.8-RC1(M, +9/-5) → v2.2.8-RC2(M, +10/-7) | `f87e8d0b6f92e0702ad2c6e5bc0b69e3f2504c191e485760d3a83d60c1dff515` | 116021 |

---

## 6. 파일 영향 매트릭스 (소스·빌드·관리자UI — 시험 13파일은 §5 표 및 JSON)

| 파일 | 변경 원인 | 관련 계약 | 호출부 | 하류 영향 |
|---|---|---|---|---|
| `build.mjs` | 신규 내부 모듈을 esbuild 단위시험 export 진입점 목록에 추가(빌드 산출물 목록에 내부 모듈 번들 포함). | 공개 API 계약 무변경 / 단위시험용 내부 모듈 export | node ./build.mjs (pnpm --filter @workspace/api-server run build) | dist 출력 파일 수 증가(내부 모듈 자체 번들). dart-client/service 번들 내용·크기 불변(빌드 지문으로 확인). |
| `src/dart-bot/capital-actions.ts` | v226 이전 D-03 체인(v1→v2→v21→v22→v221→v222→v223→v224→v225) 누적 교정 스냅샷 — 본 감사 체인에서는 재변경 없음. 상세 원인은 각 단계 패키지 보고서 참조 | v2~v225 D-03 감사 승인 단위 계약(각 패키지 보고서) | dart-client.ts | v226 이후 체인 변경 0 |
| `src/dart-bot/dart-client.ts` | 판독기·내부 판정 조립의 중심. v226~RC1은 내부 판정(internal decisions)·스코프·커버리지 부착, AUTH-S는 회차 출처(roundProvenance) 전달. 공개 structured 계약은 전 단계 무변경. | 공개 structured 64키·키 순서·invariants·issuanceResult.status·m-8/9 불변 / 내부 판정은 WeakMap/Symbol(비공개)로만 저장 계층 전달 / AUTH-S: InternalFieldDecisions.roundProvenance (내부 전용) | service.ts(processReport·refreshStoredDisclosureFromSource·documentResultInternal), 단위시험 test/dart-golden.test.mjs·골든63·코호트33 관측기 | dart-client dist(테스트·관측·호출부) — 골든63 changedDocs 0, 코호트33 33/33 동일. service.ts 저장 판정 입력에 roundProvenance 전달. |
| `src/dart-bot/extracted-field-policy.ts` | 자기사채 취득·매도 하위 필드(issueRound·bondName)를 guardedChildren으로 등재(비적용 문서 신원 잔존 차단 가드 문서화·복원 대상 명시). | U-R1a(P-7: 키·타입 유지, 값만 null) / 저장 필드 병합 정책 SSOT | service.ts applyStructuredFields·restoreMissingDocumentFields, extracted-store-guards | 저장 병합·복원 정책에서 treasuryBondAcquisition/Sale 신원 필드 가드. |
| `src/dart-bot/extracted-store-guards.ts` | 저장 직전 게이트. v226 대상자 합계 비율(1%·3배) 삭제 블록 제거·임계 상수화, v228·RC1은 recipients-authoritative-projection marker 모드 확장. | U-R2a: 합계 비율에 의한 행 삭제 금지(라벨·머리글 정리만) / V228-G/RC1: authoritative-replace / authoritative-replace-empty / new-object-fill → applied: recipients-authoritative-projection | service.ts applyExtractedStoreGuards, dart-client.ts 저장 전 파이프라인 | 저장 예정 객체의 recipients 교체 기록(mergeResultExplicit). 테스트: d03-v226-storage-decisions·V228-G 항목. |
| `src/dart-bot/parse/allocation-evidence.ts` | 신규: 대상자 금액 소유권(INDIVIDUAL/GROUP_TOTAL/EVENT_TOTAL)과 상태 이력(TRANSACTION/STATE_SNAPSHOT/AMENDMENT/HISTORICAL_CHANGE/CONDITIONAL_SCENARIO) 분류 모듈. | V228-B: 같은 물리 금액 셀(sourceCellId)을 덮은 행 수·rowSpan/colSpan·열 역할로 소유권 판정. 그룹/사건 총액은 첫 투자자 귀속 금지(금액 null) / 과거 이력·조건부 시나리오는 현재 대상자·합계·대사에서 제외(별도 historicalEvidence/conditionalEvidence 보존) | structured-readers.ts, structured-fields/funding.ts, target-allocation.ts, tables.ts(expandTableRowsWithEvidence) | 대상자 금액(투영)·합계·대사 계산. 골든63 변경 0, 코호트33 33/33 동일. |
| `src/dart-bot/parse/amount-evidence.ts` | 신규: 금액 단위 증거 정규화 모듈(원/천원/백만원/억원 → bigint 원화)과 산출 근거(SHARES_X_PRICE)·충돌 판정. | V227-B: 단위 판정 우선순위(셀→열 머리글→표 단위 행→구획 제목) 중 하나만; 상충·미지원·근거부족은 금액 미확정(null) / 공개 number\|null 계약 유지(정밀도 초과는 null, 내부 bigint 근거 유지) | structured-readers.ts(parseAmountCell), structured-fields/funding.ts(rowEvidence), target-allocation.ts | 하이퍼코퍼레이션 20260513000874 정상 7행 금액 억원→원 환산. 골든63 변경 1문서(의도 경로). |
| `src/dart-bot/parse/correction-table.ts` | v226 이전 D-03 체인(v1→v2→v21→v22→v221→v222→v223→v224→v225) 누적 교정 스냅샷 — 본 감사 체인에서는 재변경 없음. 상세 원인은 각 단계 패키지 보고서 참조 | v2~v225 D-03 감사 승인 단위 계약(각 패키지 보고서) | structured-readers.ts·document-attribution.ts | v226 이후 체인 변경 0 |
| `src/dart-bot/parse/document-attribution.ts` | 문서 귀속/표제 분류 모듈. v226 이전 체인에서 신규 도입, v228에서 자체 표제 인식(findOwnTitle)·현재 공모 표제 분류 보강. | V228-C: 첫 줄 괄호 문서명 전체형 표제는 다음 줄 날짜와 무관하게 문서 자신의 표제 / '현재 공모'류 표제는 TRANSACTION(현재 사건) | structured-readers.ts, structured-context.ts, event-attribution.ts | 표제 기반 과거/현재 사건 귀속(하이퍼코퍼레이션 표222 과거 이력 분리 등). |
| `src/dart-bot/parse/event-attribution.ts` | 신규: 표·구획의 사건 귀속 조합 판정 모듈(classifyAllocationEventAttribution·deriveDocumentEventContext·extractHeadingDate·hasStrongHistoricalTitle). | RC1 EXT-V228-03/04: 명시 다른 사건·강한 과거 표제·더 이른 표제 일자·증권 역할 충돌·회차 앵커 충돌 → 과거/별도 범위; 문서 현재 사건 문맥 없으면 과거로 내리지 않음 | structured-readers.ts(SEPARATE 배정표 귀속), recipient-projection-authority.ts | 과거 회차·다른 사건 표의 현재 대상자 승격 차단(EVT-X02·X04·X05 해소). |
| `src/dart-bot/parse/event-identity.ts` | 신규: 사건 정체성(EventIdentity: documentId·instrument·round 상태·temporalRole·sectionId·eventAnchor) 모듈. | V227-D: 회차 3상태(KNOWN/NOT_APPLICABLE/UNKNOWN/MIXED) 구분, 시점 CURRENT/BEFORE/AFTER/HISTORICAL/UNKNOWN, 증권 성분(mixed 구성) | scope-identity.ts, structured-context.ts | eventId/securityId 형식(event:<docId>:<업무사건>:<증권>:<회차상태>:<시점>...)과 사건 격리의 기반. |
| `src/dart-bot/parse/funds.ts` | 자금사용 목적 파서. 임계 비교 리터럴 12곳을 명명 상수(threshold-contracts)로 치환(값·부등호·경계 동일). | U-R4a: 임계값 레지스트리 14개 개념(POLICY_PENDING), 동작 불변 | structured-assemble.ts·structured-align.ts·dart-client.ts | 동작 불변(리터럴→상수). 회귀 실패 집합 동일. |
| `src/dart-bot/parse/guards.ts` | 회차 판독. pre-v226 스냅샷 위에 AUTH-S에서 IssueRoundSource 타입과 resolveIssueRoundWithSource()를 신설(결정 순서·값 동일, 출처만 추가 반환; 기존 resolveIssueRound는 위임). | AUTH-S: 회차 결정 값·순서·알고리즘 무변경, 출처(title/seq_no/table/previous_cell/body/price_adjustment/none)만 내부 반환 / 기존 resolveIssueRound 시그니처·동작 유지 | structured-context.ts, scope-identity.ts(eventId 회차 토큰) | roundProvenance 계산의 근거. 정본(제목·SEQ_NO·표) 회차 선택 값 불변(S03 4/4 유지), 본문 fallback(body)만 재투영 권한에서 제외. |
| `src/dart-bot/parse/internal-decisions.ts` | 신규(조건①): 공개 64키를 건드리지 않고 파싱 판정을 저장 계층에 전달하는 내부 채널(WeakMap → Symbol.for 부착 → 커버리지·회차 출처 필드 확장). | 조건①: 상태 6의미(resolved/conflict/undetermined/excluded/not-applicable/absent)를 저장 계층에만 전달 / V227-D: 열거 심볼(최상위)·비열거 심볼(중첩) — JSON.stringify·Object.keys·공개 64키 비노출 / RC1: RecipientCoverageBasis·recipientCoverage·sourceReadComplete·parseFailure / AUTH-S: roundProvenance?(내부 전용) | dart-client.ts attachInternalDecisions, service.ts applyStructuredFields·incomingRoundProvenance | 저장 병합·교체 판정(공개 structured·JSON 직렬화 비노출). |
| `src/dart-bot/parse/price-evidence.ts` | pre-v226 신규(가격 근거 스코프) 모듈. v226에서 스코프 인자 필수화(fail-closed)·역할 경계·탐색 거리 상수화. | U-R1d: 스코프 인자 필수(빈 ID는 근거 미생성) / U-R3b: issue-price 역할만 허용, 40/80자 폴백 거리 상수화(P-6) | structured-align.ts(alignIssuePriceWithFunding·alignProspectusBondTerms), structured-fields/funding.ts(prospectusCoverUnitSupported) | 발행가·표지 단가 근거 채택 경계. 정상 경로 유지(회귀 동일). |
| `src/dart-bot/parse/price-role-evidence.ts` | 신규: 가격 역할 근거(과거 CB 최초 전환가·공모희망가 하단·조건부 리픽싱 전환가) 추출 모듈(내부 전용). | V228-C: 문구·표 구조 규칙만 사용(회사·수치 하드코딩 0). '최저 조정가액' 어휘 없으면 그 역할 미생성 / 과거 제15회차·과거 CB 제2회(10,692원) 현재 승계 0 | structured-context.ts, structured-align.ts·structured-fields/conversion.ts | 블루엠텍류 문서 과거 CB 가격의 현재 승계 차단. |
| `src/dart-bot/parse/pricing-discount.ts` | v226 이전 D-03 체인(v1→v2→v21→v22→v221→v222→v223→v224→v225) 누적 교정 스냅샷 — 본 감사 체인에서는 재변경 없음. 상세 원인은 각 단계 패키지 보고서 참조 | v2~v225 D-03 감사 승인 단위 계약(각 패키지 보고서) | dart-client.ts resolveDisclosedDiscountRate·resolveDerivedDiscountRate | v226 이후 체인 변경 0 |
| `src/dart-bot/parse/recipient-projection-authority.ts` | 신규(RC1): 저장 대상자 투영 권한 판정기. RC2에서 사건 관계·권한 모드 완결, AUTH·AUTH-S에서 재투영 권한에 '주된 사건 입증(incomingPrimaryEventEvidence)'·'회차 출처 body fallback 제외' 게이트 추가. | RC1: RecipientCoverage(COMPLETE_NONEMPTY/CONFIRMED_EMPTY/PARTIAL/UNRESOLVED/FAILED)·decideRecipientProjection / RC2 EXT-RC1-01/02/04: SourceRelationVerdict{relation,reason,sameEventProven,correctionProven}, deriveProjectionAuthorityMode 7모드(NEW_RECORD_FILL·ANONYMOUS_RECORD_FILL·SAME_EVENT_REFRESH·PRIMARY_EVENT_REPROJECTION·REVISION_HOLD·SEPARATE_RECORD·UNRESOLVED_HOLD), UNIDENTIFIED·SAME_EVENT_FAMILY_UNCONFIRMED 처리 / AUTH(cand): incomingPrimaryEventEvidence() — 정본(확정 회차·업무 사건·증권) 입증 시에만 SAME_DOCUMENT_OTHER_EVENT CURRENT 재투영 허용; 미입증 → incoming-primary-event-not-proven:<사유> / AUTH-S: roundProvenance==='body'인 회차는 미입증 처리(incoming-primary-round-body-fallback-unproven:<토큰>); 출처 미표기(합성·레거시)면 종전 계약 유지 | service.ts deriveProjectionAuthorityMode·incomingRoundProvenance, dart-client.ts 내부 판정 소비 | 저장 대상자 교체/보류(HOLD) 최종 판정. AUTH-01~04·B05·A04c·REP-05A/B·AUTH-S01~03 통과, 권한 변이 2종(AUTH-MUT-01·AUTH-S-MUT-01) KILLED. |
| `src/dart-bot/parse/recipient-row-identity.ts` | 신규(RC1): 행 물리 신원 키(allocationRowKey) WeakMap 레지스트리. RC2에서 별도 번들(dart-client↔service) 경계용 Symbol.for 전달 채널 추가. | RC1 EXT-V228-05: 행 물리 신원 키(공개 JSON 불변) / RC2 EXT-RC1-05: Symbol.for('pickle.dart-bot.recipientRowKey.v228rc2') 비열거 속성(JSON·Object.keys·spread 비노출) | structured-readers.ts(identityEvidence.allocationRowKey), structured-fields/funding.ts, service.ts linkRowDecision | 금액 보류·충돌 상태의 행 귀속 정확성(동명이인·순서 변경 오승계 차단). |
| `src/dart-bot/parse/scope-identity.ts` | 신규(v226 U-R1d): 실제 사건·증권 스코프 식별자(event:<B>:<회차>:<form>, security:<C>:<회차>)와 입증 여부. v227에서 문서·증권·회차상태·시점·배정 식별자 확장. | U-R1d: 고정 'current-event'/'current-security' 기본값 폐지, scopeProven 판정 / V227-D: eventId=event:<docId>:<업무사건>:<증권>:<회차상태>:<시점>[:<서식>][:<구획>], round 상태 토큰 no-round/unknown-round/mixed-round, document·allocation 스코프 입증 | structured-context.ts(deriveScopeIdentity), structured-decisions.ts(decisionContext), structured-align.ts·structured-fields/conversion.ts | 모든 판정·권한의 스코프 기반. eventId 형식은 RC2/AUTH/AUTH-S에서도 불변. |
| `src/dart-bot/parse/structured-align.ts` | 정렬 단계. v226에서 blocksRefinement 첫머리 확인·정렬 판정 소비 통일·자기사채 정규화 추가·임계 상수 치환. | U-R3a/U-R3b: conflict·undetermined·excluded 판정이면 정련(승격) 차단 — align 첫머리에서 확인 / U-R1a: normalizeRoundConsistency에 TBS 추가 / U-R4a: 리터럴 5곳 상수 치환 | dart-client.ts(alignStructuredFields), structured-assemble.ts | 가격·전환 조건 정렬 결과와 합병보정 승격 차단. |
| `src/dart-bot/parse/structured-assemble.ts` | 조립 단계. v226에서 blocksRefinement 공용 소비·자기사채 재매각 조건을 판정 소비로 통일·임계 상수 치환. | U-R3a: funding/conversionShares/conversionPrice 소비를 blocksRefinement·resolvedValue로 통일 / U-R1a: bondResaleTerms 스프레드는 treasuryBondEvent.sale==='resolved'일 때만 / U-R4a: 리터럴 6곳 상수 치환 | dart-client.ts(assembleStructuredFields) | 공개 structured 조립 값. 골든 키·순서·개수 불변. |
| `src/dart-bot/parse/structured-context.ts` | 구조화 문맥·회차·스코프 계산의 중심. v226(스코프·상세회차) → v227(문서·회차상태·시점) → v228(지분증권 문서 사채 회차 승계 제한·가격 역할) → AUTH-S(roundProvenance 계산·반환). | U-R1b: 상세 회차 후보 전부 수집·문맥은 앞선 텍스트 기준·미입증 상세 자동 채택 금지·증권 종류 경합 보존 / V227-D: 접수번호·원문 지문·회차 후보 수·정정 시점을 스코프에 전달 / V228-C: 현재 사건이 주식만 다루면 사채 회차 표·본문 사채 명칭에서 회차 미승계(제목·ACODE SEQ_NO만). 채무증권 단독 문서는 종전 유지 / AUTH-S: roundProvenance(title/seq_no/table/previous_cell/price_adjustment/body/none) — 제목은 표지 날짜와 같은 줄 제목에서 같은 회차 확인 시에만 title | dart-client.ts(buildStructuredContext), scope-identity.ts·structured-decisions.ts | issueRound·eventId·roundProvenance(재투영 권한 게이트 입력). AUTH-S03 정본 2회 선택 유지(S03 4/4). |
| `src/dart-bot/parse/structured-decisions.ts` | 판정 엔진. v226 재작성(확정 적합성 5축 검증·blocksRefinement), v227에서 스코프 입증(document·allocation) 강등 추가. | U-R1d·U-R3a: DecisionContext 스코프 실식별자·입증 여부, DecisionTrace role/precedence/lineage, makeDecision 5축 검증, blocksRefinement / V227-D: documentProven·allocationId, scope-unproven:document\|allocation 강등·배정 식별자 일치 검사 | conversion.ts·funding.ts·structured-align.ts·structured-assemble.ts·dart-client.ts | conversionPrice·conversionShares·funding 판정 결과. P1~P14 프로브 14/14 PASS. |
| `src/dart-bot/parse/structured-fields/conversion.ts` | 전환 조건 판정. v226에서 스코프 기반 decisionContext·역할/우선순위 trace·경계 상수 치환. | U-R1d: decisionContext(scopeIdentity,'security') / U-R3a: conversionPrice/ConversionShares policy(requiredScope security), precedence(정정·표칸 2 / 열·행 일치 1 / 평문·산술 0), 산술 파생 lineage / U-R4a: 리터럴 9곳 상수 치환 | structured-align.ts·structured-assemble.ts·dart-client.ts | 전환가액·전환주식수 판정. 골든63·코호트33 변화 0(v226 단계). |
| `src/dart-bot/parse/structured-fields/funding.ts` | 조달금액·대상자 배정. v226에서 대상자 판정 단일기(resolveTargetAllocation) 소비·fundingDecision 통일, v227 금액 증거 전달, v228 신원·소유권 증거 전달, RC1 물리 행 키·부분명단 공유. | U-R2a: resolveTargetAllocation 1회 실행, kept 행만 유지·subscribers 재구성 / U-R3a: fundingDecision(FieldDecision<number>, requiredScope document) / V227-B: 행별 rowEvidence(명시/산출·충돌·보류) 전달 / V228-D: identityProof/identityBasis·ownership/groupSpan/sourceCellId·paymentDate 전달 / RC1: declaresPartialRecipientList 공유, rowDecisions에 allocationRowKey·sourceCellId | structured-align.ts(alignIssuePriceWithFunding), structured-assemble.ts, dart-client.ts | 대상자 목록·조달금액·합계·대사. 하이퍼코퍼레이션 7행 보존·오염 3행 배제. |
| `src/dart-bot/parse/structured-fields/issuance.ts` | v226 이전 D-03 체인(v1→v2→v21→v22→v221→v222→v223→v224→v225) 누적 교정 스냅샷 — 본 감사 체인에서는 재변경 없음. 상세 원인은 각 단계 패키지 보고서 참조 | v2~v225 D-03 감사 승인 단위 계약(각 패키지 보고서) | structured-assemble.ts·structured-align.ts | v226 이후 체인 변경 0 |
| `src/dart-bot/parse/structured-fields/recipients.ts` | 대상자 필드 파서. RC1에서 공모(주주우선·일반·소액) 지정 대상자 없음 확정 근거(confirmedEmptyReason) 추가. | RC1: 공모 지정 대상자 없음 → confirmedEmptyReason='public-offering-no-designated-recipients' | structured-fields/funding.ts·structured-readers.ts·dart-client.ts | 커버리지(CONFIRMED_EMPTY) 판정 근거 → 교체 권한. |
| `src/dart-bot/parse/structured-fields/treasury-bond.ts` | 자기사채 취득·매도 판독. v226에서 판정 resolved가 아니면 issueRound·bondName까지 전 필드 null(empty 빌더). | U-R1a(P-7): 비적용 문서 하위 객체 키·타입 유지, 값만 null | dart-client.ts·structured-assemble.ts | 15문서(취득4·매도11) 오염 후보 전 필드 null(16/16). |
| `src/dart-bot/parse/structured-readers.ts` | 구조화 판독기. v226 대상자 표 메타 수집, v227 표 역할·표 경계 재작성·금액 단위 증거, v228 소유권·이력·신원 증거·연속성, RC1 권한·귀속·커버리지 신호. | U-R2a: 전량 삭제 블록 제거·표별 블록 서명·절 문맥·행별 표 id 수집 / V227-A: extractTargetRecipients 표 단위 토큰화·decideBoundary(CONTINUE는 연속 근거 있을 때만, UNRESOLVED 건너뜀, SEPARATE 구획 종료) / V227-B: 대상자 금액 칸 parseAmountCell(단위 문맥) / V228-B/C/D/E: 금액 소유권·상태 이력·가격 역할·identityProof 생산·명시 연속 근거만 CONTINUE·미확정 구획 same-fact 금지 / RC1: unit-declaration-row 연속 근거 제거, SEPARATE 귀속 classifyAllocationEventAttribution, recipientCoverageSignals·confirmedEmptyReason·allocationRowKey | structured-context.ts·structured-fields/funding.ts·target-allocation.ts·dart-client.ts | 대상자 행·금액·이력·신원의 원천. 골든63 changedDocs 0(v226 이후 의도 경로 외), 코호트33 불변. |
| `src/dart-bot/parse/table-role-boundary.ts` | 신규(v227): 표 역할(TableRole)과 표 경계 결정(decideBoundary) 모듈. v228에서 명시 연속 근거 토큰만 CONTINUE, RC1에서 unit-declaration-row를 연속 근거에서 제거. | V227-A: BoundaryDecision(START_NEW/CONTINUE/SEPARATE/UNRESOLVED) / V228-E: EXPLICIT_CONTINUITY_TOKENS(same-section·page-continuation·continued-section·original-link·unit-declaration-row) / RC1: unit-declaration-row는 금액 해석 근거일 뿐 연속성 근거 아님 | structured-readers.ts(extractTargetRecipients) | 하이퍼코퍼레이션 오염 표(223~225·228) 미판독(7행 채택). CONT-01/03/06 계약 관리. |
| `src/dart-bot/parse/tables.ts` | 공통 표 그리드 확장기. pre-v226 스냅샷 위에 v228에서 선택적 expandTableRowsWithEvidence(물리 셀 신원 부착) 추가 — 기존 expandTableRows 소비자 동작 무변경. | V228-A: sourceCellId=doc:<documentKey>:t<tableStartOffset>:r<physicalRow>:c<physicalColumn>, UTF-16 절대 오프셋, rowSpan/colSpan·inherited·anchor, 상한 ROWSPAN 50/COLSPAN 30 유지·이상 표식 노출 | funds·treasury-bond·capital-ledger(기존 expandTableRows, 무변경), structured-readers.ts·allocation-evidence.ts(신규 WithEvidence) | 격자 근거(GRID-01~08 8/8 PASS). 표 번호·그리드 index 직접 비교 금지. |
| `src/dart-bot/parse/target-allocation.ts` | 신규(v226 U-R2a): 대상자 배정 판정 단일기. v227 재작성(증거 소비·행 지위 분리·대사는 진단), v228 신원·소유권·연속성 소비, RC1 물리 행 키 등록. | U-R2a: disposition(valid/duplicate/contaminated/conflict-excluded)·복제표 same-fact/unresolved/distinct-facts / V227-C: 생성 증거 소비, 행별 신원 지위·금액 지위 분리, 합계 비율·부분집합·16행 상한 제거, 대사는 진단(reconciliation/conflictKind) / V228-C/D/E: identityProof 소비(resolveIdentity), allocationEvidence NONE → HELD_OR_UNPROVEN, 미확정 구획 same-fact 금지 / RC1: declaresPartialRecipientList 공유, allocationRowKey·sourceCellId 기록·WeakMap 등록 | structured-fields/funding.ts(resolveFundingAmounts), structured-readers.ts | 대상자 목록·합계·대사. AL-01~12·하이퍼코퍼레이션 7행 보존. |
| `src/dart-bot/parse/threshold-contracts.ts` | 신규(v226 U-R4a): 업무 개념별 임계값 레지스트리(14개 개념)와 명명 상수·로드 시 자체 정합성 검증. | U-R4a(P-4): 값·비교식·경계 포함성·approvalStatus(POLICY_PENDING)·site. 수치 변경 없음(리터럴→상수) | structured-align·structured-assemble·conversion·structured-readers·funding·funds·price-evidence | 47개 비교 사이트 상수 치환(동작 불변). assertThresholdRegistryConsistent. |
| `src/dart-bot/parse/treasury-bond-event.ts` | 신규(v226 U-R1a): 자기사채 취득·매도 업무 적용성 단일 판정(resolveTreasuryBondEvent resolved/not-applicable/excluded/undetermined)과 게이트 신호 함수 이관. | U-R1a: 증권신고서는 발행 신고서(excluded/not-applicable), 비신고서만 취득·매도 판정, disposalOnly 흡수 | dart-client.ts, structured-fields/treasury-bond.ts, structured-assemble.ts, service.ts | 오염 15문서 전 필드 null(16/16), 정상 대조군 유지. |
| `src/dart-bot/renderers/index.ts` | 텔레그램 렌더러. v228에서 보류·충돌 행 단독 대상자 조달 총액 자동 부여 금지, RC1에서 amountStatus HELD\|CONFLICT 폴백 차단 보강. | V228-F: amountCandidates 이름 행에 조달 총액 자동 부여 금지 / RC1: 행 amountStatus HELD\|CONFLICT 단일 대상자 폴백 차단 | disclosure-dispatch.ts·요약/발송 렌더 경로 | 요약·발송 예정 표현에 보류 금액 미노출(실제 발송 미검증 — 범위 밖). |
| `src/dart-bot/service.ts` | 저장 서비스. 전 체인의 최종 소비 지점 — 내부 판정 소비(저장 게이트·부모 승계), v228 투영·정본 교체, RC1 교체 권한·사건 격리·물리 행 연결, RC2 완전성·맥락·공통 투영, delta 보류 시 병합 동결·복원 확대, AUTH/AUTH-S 재투영 권한 입력 전달. | U-R1a·R2a: 판정 미resolved 시 자기사채 비움·부모 승계 게이트, sanitizeRecipients 정리 / V228-F/G: 내부 CONFLICT/HELD 금액 null+amountStatus 투영·amountCandidates 보존, 정본 교체(authoritative-replace)·멱등성 / RC1 EXT-V228-01~06: 긍정 입증 기반 교체(sourceReadComplete===true+커버리지+사건 일치), documentId≠eventId 격리(전체 교체·별개 레코드·REVISION_HOLD), CREATE_FILL/REPLACE_EMPTY, linkRowDecision / RC2 EXT-RC1-01~05: StructuredProjectionContext NEW/EXISTING_RECORD, 완전성 우회 제거, projectRecipientAmountStatus 공통 투영, 물리 키 fallback 차단 / delta(EXT-RC2-02): 보류 시 문서 파생 필드 병합 동결(D1)·replace+HOLD 복원 확대(D2) / AUTH: deriveProjectionAuthorityMode 호출에 incomingEventId 전달 / AUTH-S: incomingRoundProvenance를 decisions에서 읽어 전달 | processReport·refreshStoredDisclosureFromSource·applyParsedStructuredToExtracted·applyStructuredFields(서버 수집·재파싱 경로) | 저장 예정 객체(extracted)·요약·발송·viewer. 공개 계약 영향은 amountStatus(행, HELD\|CONFLICT)만 별도 보고. 골든63·코호트33 변화 0. |
| `src/dart-bot/types.ts` | RC1에서 공개 대상자 행 amountStatus?: 'HELD' \| 'CONFLICT' 최소 계약 타입 추가. | 공개 최소 계약: 행 amountStatus(HELD\|CONFLICT) — 정상 확정 행에는 없음(별도 계약 변경 승인 사항으로 보고됨) | routes/public.ts, renderers/index.ts, inspector-model.ts | 공개 API 행 타입(조건부 필드). RC2에서 내부 키 denylist·금액 null 강제로 경계 완결. |
| `src/routes/public.ts` | 공개 변환(toPublicExtracted). v228 내부키 3종 제거+amountStatus 유지, RC1 공개 최소 계약·구 4상태 HELD 호환, RC2 공개 경계 완결·denylist. | V228-F: 내부 키 amountCandidates·extractedDocumentId·recipientProjectionMarker 제거, 행 amountStatus 유지 / RC1: 공개 amountStatus HELD\|CONFLICT, 내부 키(extractedEventId·extractedTemporalRole 추가) 제거, 구 4상태 → HELD 호환 / RC2 EXT-RC1-06/07: amountStatus 키 존재 시 investmentAmount null 강제, INTERNAL_RECIPIENT_ROW_KEYS denylist(후보금액·ownership·sourceCellId 등) | 공개 API 라우트(공개 피드·상세) | 공개 JSON에 내부 후보금액·근거 비노출, null+상태 투영. 실제 HTTP 미검증(범위 밖), 번들·관측으로 확인. |
| `dart-admin/src/lib/inspector-model.ts` | 관리자 웹 표시 모델. v228 명시 null 파생 금지, RC1 0원 보존, RC2 HELD/CONFLICT 키 존재 무관 파생 금지. | V228-F: investmentAmount 키가 명시적 null이면 shares×issuePrice 파생 금지(키 부재만 폴백) / RC1: 실제 0원 보존(숫자 0 → 0), HELD/CONFLICT 파생 금지 / RC2 EXT-RC1-06: HELD/CONFLICT(구 GROUP_TOTAL/EVENT_TOTAL 포함)면 키 존재 여부 무관 파생 금지 | dart-admin inspector 화면(recipientGroupsOf) | 웹에서 보류 금액이 파생 금액으로 재노출되지 않음. 실제 브라우저 화면 미검증(범위 밖). |

- 시험 13파일 영향 요약: v226 이전 10파일(`d03-discount-contract.test.mjs`, `d03-v2/v21` 시험·데이터·평가기, `d03-v221/v222/v223-structural-correction.test.ts`)은 계보 스냅샷, v226 `d03-v226-storage-decisions.test.mjs`(조건① 저장 상태 7건), v227 `d03-v227-structural-correction.test.mjs`(V227), v228 `d03-v228-structural-correction.test.mjs`(V228). 하류 영향은 `node --test test/*.test.mjs` 시험 전용.

---

## 7. 격리 재구성·빌드 기록

### 7.1 재구성 절차 (실행 그대로)

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
mkdir -p /workspace/.tmp/d03_p0a_repro/dart
cd /workspace/dart && git archive HEAD | tar -x -C /workspace/.tmp/d03_p0a_repro/dart
cp -a /workspace/downloads/dart-main-d03-v225-impl-20261226/patched/src/.  …/dart/artifacts/api-server/src/
cp -a /workspace/downloads/dart-main-d03-v225-impl-20261226/patched/test/. …/dart/artifacts/api-server/test/
# node_modules는 대용량 재복사 금지 → /workspace/dart 설치본 심볼릭 링크(루트·workspace lib·artifacts)
cd …/dart
git apply --check -p1 <패치> && git apply -p1 <패치>   # S1..S8 순서(§3.2). S6→S7은 delta-to-cand 또는 RC2-to-cand 택1
cd artifacts/api-server
npx --no-install tsc -p tsconfig.json --noEmit   # exit 0, 로그 0 B
node ./build.mjs                                 # exit 0
sha256sum dist/dart-bot/dart-client.mjs dist/dart-bot/service.mjs
```

- 추가로 현재 상태 S8 트리를 원 빌드 경로 `/workspace/.tmp/d03_auth_s_check/dart`에 복사(같은 방법: node_modules 심볼릭, dist 제외)해 `tsc`·`build` 재실행 → **정규화 없이** 동결 service 지문 일치.
- 단계별 체크포인트 빌드는 replay Git 트리(`/workspace/.tmp/d03_p0a_repro/replay`, S_init~S8 커밋 10개)에서 각 커밋 checkout 후 같은 명령으로 수행.

### 7.2 빌드 설정·의존성·런타임 버전

| 항목 | 값 |
|---|---|
| Node | **v22.14.0** (`/workspace/.tools/node22/bin/node`) |
| npm / pnpm | 10.9.2 / 10.34.10 |
| TypeScript | **5.9.3** (`node_modules/.bin/tsc`, package.json `~5.9.3`) |
| esbuild | **0.28.2** (`artifacts/api-server/devDependencies`) |
| esbuild-plugin-pino | 2.3.3 |
| lockfile | `pnpm-lock.yaml` 245,605 B, sha256 `eb19a3cc81a55864bca1b87a41c22d4dfe8958ad637afbef43485035e99c3eda` |
| tsconfig | `artifacts/api-server/tsconfig.json` → `extends ../../tsconfig.base.json`, `allowImportingTsExtensions`, `lib es2023`, `noEmit: true`, `types: ["node"]`, references `../../lib/db`, `../../lib/api-zod` |
| build.mjs | esbuild bundle ESM, `outdir dist`, `outExtension .mjs`, `sourcemap: "linked"`, `define __BUILD_VERSION__/__BUILD_COMMIT__/__BUILD_TIME__`, `external` 목록, `esbuild-plugin-pino({transports:["pino-pretty"]})` |
| 의존성 변경 | **체인 전 구간 0** — `package.json`·`pnpm-lock.yaml` 무변경. 새 의존성 없음. `node_modules`는 `/workspace/dart` 설치본을 심볼릭 링크로 재사용(대용량 재복사 0) |
| 빌드 재현성 | `build.mjs`가 `dist`를 지우고 재생성. 빌드 스탬프(buildVersion/commit/buildTime)는 `routes/health` 등 스탬프 모듈에만 주입 — `dart-client`/`service` 번들 지문 무관(반복 빌드로 확인). 단, pino 번들 내 `outputDir` 절대경로 1곳은 경로 의존(§8.4) |

---

## 8. 지문 대조 (동결 ↔ 재현)

### 8.1 단계별 `dart-client` dist — **9/9 직접 일치(정규화 없음)**

| 단계 | 버전 | 동결 sha256 (앞 16) | 재현 sha256 (앞 16) | 바이트 | 일치 |
|---|---|---|---:|---:|---|
| S0 | v2.2.5 | `fdcbc73cdb48eb62` | `fdcbc73cdb48eb62` | 662,382 | **OK** |
| S1 | v2.2.6 (v226) | `249bc7328d75b91c` | `249bc7328d75b91c` | 703,481 | **OK** |
| S2 | v2.2.7 (v227) | `aadce063d3ee749f` | `aadce063d3ee749f` | 735,201 | **OK** |
| S3 | v2.2.8 (v228) | `d6f54899723abaf9` | `d6f54899723abaf9` | 772,883 | **OK** |
| S4 | v2.2.8-RC1 | `7fcd855efae047c8` | `7fcd855efae047c8` | 787,512 | **OK** |
| S5 | v2.2.8-RC2 | `d87a322daeeca406` | `d87a322daeeca406` | 787,788 | **OK** |
| S6 | RC2+Δ | `d87a322daeeca406` | `d87a322daeeca406` | 787,788 | **OK** (파서 무변경) |
| S7 | RC2+Δ+AUTH | `d87a322daeeca406` | `d87a322daeeca406` | 787,788 | **OK** (파서 무변경) |
| **S8** | **AUTH-S(최종)** | **`8b21e1b37f40cbf3`** | **`8b21e1b37f40cbf3`** | 789,446 | **OK (1:1)** |

### 8.2 단계별 `service` dist — 경로 문자열 1곳 정규화 후 **4/4 바이트 동일**

| 단계 | 동결 sha256 | 동결 바이트 | p0a/replay 원시 빌드 sha256 | 원시 바이트 | 정규화 후 | 바이트 동일 | 차이 원인 |
|---|---|---:|---|---:|---|---|---|
| S5 RC2 | `127480f351182eac…` | 3,008,294 | `e54a4d579cff9e4f…` | 3,008,292 | `127480f351182eac…` **OK** | **예** | pino `outputDir` 경로 문자열 1곳 (경로 +2B) |
| S6 delta | `c09fe84930f21a28…` | 3,008,783 | `2465a43411c6a5a4…` | 3,008,776 | `c09fe84930f21a28…` **OK** | **예** | 〃 (경로 +7B) |
| S7 cand | `4e62c1a302a5e15f…` | 3,010,328 | `edf3606a27d44f72…` | 3,010,325 | `4e62c1a302a5e15f…` **OK** | **예** | 〃 (경로 +3B) |
| **S8 AUTH-S** | **`9549d1edcc058d85…`** | 3,012,430 | `e70b4682c03883e8…` (replay) / `fbc12b8078357ee4…` (p0a 트리, 3,012,427 B) | 3,012,429 / 3,012,427 | `9549d1edcc058d85…` **OK** | **예** | 〃 (경로 +1B/+3B) |

### 8.3 최종 1:1 대조 (S8, p0a_repro 및 원 경로 재빌드)

| 대상 | 동결 sha256 | p0a 경로(`/workspace/.tmp/d03_p0a_repro/dart`) | 원 경로(`/workspace/.tmp/d03_auth_s_check/dart`) | 판정 |
|---|---|---|---|---|
| `dart-client` dist | `8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f` | **8b21e1b3… 일치** (789,446 B) | **8b21e1b3… 일치** | **1:1** |
| `service` dist | `9549d1edcc058d858efda47c5c7d2f410b6441c02cd7263073496b27d08b0af0` | 원시 `fbc12b80…` (3,012,427 B, 경로 3B 짧음) → 그 1곳을 원 경로 문자열로 치환하면 **바이트 완전 동일** | **9549d1ed… 일치 (3,012,430 B, 정규화 없음)** | **1:1 (원인 분리 완료)** |
| `AUTH-S` patch | `38bbaabfd49197f36152e2b9e8631e44ee0ed3d49d4c83be7842f585c0217f57` | 실물 `38bbaabf…` | 〃 | **1:1** |

**최종 AUTH-S 변경 소스 6파일** (동결 `delta-fingerprints.json` ↔ 재현 트리):

| 파일 | 동결 sha256 | 재현 sha256 | 바이트 | 일치 |
|---|---|---|---:|---|
| `artifacts/api-server/src/dart-bot/dart-client.ts` | `bb58d1b3547afd3c3931b5899c5ddd966ec6ee01df28c7ce93c9ebe3a4424299` | 동일 | 183,783 | **OK** |
| `artifacts/api-server/src/dart-bot/parse/guards.ts` | `cb8abafc96b682c617b0473756dcbe694930ed7e20f3b9d2333454bab72837ff` | 동일 | 19,176 | **OK** |
| `artifacts/api-server/src/dart-bot/parse/internal-decisions.ts` | `97fde4bf9c89228b6e1ad9ad3bff2ab6be9ffdd8e60ee13503c445e50ef000b0` | 동일 | 9,787 | **OK** |
| `artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts` | `15beb2448ccf9cb6d14f3c40cffe7acf21da99c2f5c12dfb3937b2ab50b37886` | 동일 | 31,558 | **OK** |
| `artifacts/api-server/src/dart-bot/parse/structured-context.ts` | `e7ba5b71998e381eed592bbd9c9ec74a20cbc318d416c9cd887c2a1461f40bb4` | 동일 | 40,888 | **OK** |
| `artifacts/api-server/src/dart-bot/service.ts` | `5d7c4dea548865b777ae1003e83813ce6dd4b306aed9558068b7949654e372f6` | 동일 | 558,895 | **OK** |

### 8.4 경로 의존 원인 분리 (임의 허용 아님)

- `service.mjs` 번들 안 pino 코드(`pinoBundlerAbsolutePath`)에 빌드 시점의 절대경로가 리터럴로 박힌다: `const outputDir = "/workspace/.tmp/<빌드 트리>/artifacts/api-server/dist";` — **정확히 1곳**.
- 원 경로(`/workspace/.tmp/d03_auth_s_check/dart`)에서 빌드한 결과는 **정규화 없이** 동결 `9549d1ed…`와 **바이트 완전 동일**(3,012,430 B) — 지문이 재현 가능함을 직접 입증.
- p0a 경로 빌드는 그 문자열 길이 차이(3B)만큼만 다르며, **문자열 1곳 치환 후 `norm == frozen` (바이트 완전 동일)**. 그 외 차이 0. → 임의 허용이 아니라 원인을 정확히 분리해 등가임을 증명했다.
- `dart-client.mjs`에는 경로 문자열이 없어 경로 무관·정규화 없이 전 단계 일치.
- 참고: 각 동결 service 지문의 원 빌드 경로(S5 `/workspace/.tmp/d03_v228_rc2_impl/dart`, S6 `/workspace/.tmp/d03_rc2_final_ab/tree-delta`, S7 `/workspace/.tmp/d03_rc2_delta_auth/dart`, S8 `/workspace/.tmp/d03_auth_s_check/dart`)도 `repro-fingerprint-compare.json`에 기록.

### 8.5 누적 diff·감사 저장소 검증

| 검증 | 결과 |
|---|---|
| `cumulative-diff.patch` → 깨끗한 S0(v225) 트리 | `git apply -p1` 성공, 결과 `diff -rq` S8과 **0** |
| `cumulative-diff-from-product-head.patch` → 깨끗한 제품 HEAD 트리 | `git apply -p1` 성공, 결과 `diff -rq` S8과 **0** |
| 재현 S8 트리 ↔ 빌드한 p0a 트리 | `diff -rq`(node_modules·dist·.tsbuildinfo 제외) **0** |
| 감사 저장소 `rhk103/DART-` `34ef2327…` `d03-v827-auth-s-final-20261228/` | 31/31 blob sha·size 일치 |

---

## 9. P0-A 판정 — 제품 적용성·독립 재현 가능성

### 9.1 독립 재현 가능성: **가능 (PASS)**

- 깨끗한 `git archive HEAD` + 동결 v225 스냅샷 + 8개 동결 패치(§3.2) + `tsc --noEmit` + `node ./build.mjs` 만으로 **모든 단계의 dist 지문이 재현**됐다(`dart-client` 9/9 직접 일치, `service` 4/4 경로 1곳 정규화 후 바이트 일치, 최종 service 원 경로 빌드 바이트 일치).
- 의존성·lockfile·빌드 설정은 체인 전 구간 불변. 외부 네트워크·DB 불필요(빌드는 순수 로컬).
- 재현 조건: Node v22.14.0 · TypeScript 5.9.3 · esbuild 0.28.2 · esbuild-plugin-pino 2.3.3 · `pnpm-lock.yaml` sha256 `eb19a3cc…` 설치 그대로.
- 서비스 dist의 경로 문자열(§8.4)은 지문 재현 시 **경로 일치 또는 그 1곳 정규화**가 필요하다 — 보고서·매니페스트에 명시.

### 9.2 제품 적용성: 확인 (영향 범위 한정적)

- 변경 범위: `artifacts/api-server`(소스 37 + 빌드 1 + 시험 13) + `artifacts/dart-admin/src/lib/inspector-model.ts` 1파일. DB 스키마·마이그레이션·신규 의존성 0. `invariants`·`issuanceResult.status`·m-8/9 불변(패키지 보고서·지문).
- **공개 계약 변경 1건(별도 결정 사항)**: 보류·충돌 행에 한해 `recipientDetails[].amountStatus?: "HELD" | "CONFLICT"` 조건부 필드가 추가됐다(v228 도입 → RC1 최소 계약 → RC2 경계 완결). 정상 확정 행에는 없다. 내부 키(`amountCandidates` 등)는 공개 변환에서 제거된다. 이는 제품 적용 시 계약 승인 판단이 필요한 항목으로 패키지 보고서가 명시했다.
- 내부 판정 채널(WeakMap/Symbol, `roundProvenance` 등)은 비공개이며 공개 64키·키 순서·골든63 changedDocs 0·코호트33 33/33 동일로 확인됐다(동결 보고서 실측 인용).
- 잔여 위험·미검증(동결 보고서 원장 유지, 본 감사에서 해소 선언하지 않음): DB 미연결 54건·기존 기대 충돌 4·골든88 등 59건 실패 집합 동일, 실제 HTTP·브라우저·운영 DB·실발송 경로 미검증, 본문 회차 fallback HOLD의 운영 전수 빈도 미검증, REP-05 원본 기대는 신권한 계약과 충돌(REP-05A/B 분리 기록), `amountStatus` 공개 적용은 별도 승인.
- 본 P0-A는 **제품에 대한 병합·배포·운영 적용을 수행하지 않았고, 판단·승인하지 않는다** — 최종 적용 판단은 감사자·hk 몫이다.

### 9.3 발견한 불일치·관찰

| ID | 내용 | 영향 | 조치 |
|---|---|---|---|
| DISC-1 | `d03-v228-impl-20261227/00-V228-IMPLEMENTATION-REPORT.md` §1 표가 `v227-to-v228.patch`를 "17파일(신규 3, 수정 14)"로 기재. 실측 `git diff --name-status` = **18파일(수정 15 + 신규 3, 삭제 0, +1752/−197)**. RC1 파일 수 정정 부록(`02-EXT-RC1-08-FILECOUNT-ERRATA.md`)은 RC1 행만 정정하고 v228 행은 다루지 않음 | 문서 산술 오류. 패치·소스·지문·동작 영향 **0** | 보고서 무수정 보존(동결 원칙) · 본 감사 보고서에 실측 목록 기록(15개 수정 파일 목록은 `patch-chain-manifest.json > discrepanciesFound`) |
| DISC-2 | `service` dist의 pino `outputDir` 절대경로 1곳(빌드 경로 의존) | 재현 시 경로 일치/1곳 정규화 필요. 원 경로 빌드로 바이트 일치 실증 | §8.2·§8.4·`repro-fingerprint-compare.json` 기록 |
| DISC-3 | `/workspace/dart/.git` 디렉터리 mtime이 읽기 전용 `git status`의 인덱스 캐시 갱신으로 접촉 | 작업 트리·커밋·HEAD·tree·status 내용 무변경 | 관찰 기록 |

---

## 10. 산출물 · 재현 명령 · 정리·무변경 증명

### 10.1 산출물 (`/workspace/downloads/d03-p0a-repro-audit-20261228/`)

| 파일 | 내용 |
|---|---|
| `00-P0A-REPRO-AUDIT-REPORT.md` | 이 보고서 |
| `patch-chain-manifest.json` | 체인 8단계(패치 sha256·바이트·줄·파일 수·+/−·승인·패키지 검증 상태·엔드포인트 대조), 적용 순서, 사전 계보, 중복 적용 위험 3건, 불일치 3건, 동결 지문 |
| `cumulative-diff.patch` | v225 기준선 → AUTH-S 누적 diff (39파일) |
| `cumulative-diff-from-product-head.patch` | 제품 HEAD → AUTH-S 누적 diff (53파일, v226 이전 스냅샷 포함) |
| `file-impact-matrix.json` | 53파일 각각: 도입·단계별 상태/+/−/sha256/원인, 관련 계약, 호출부, 하류 영향, 최종 sha256·바이트 |
| `repro-fingerprint-compare.json` | 환경·버전·의존성·빌드 명령, 단계별 dart-client/service 지문 대조(정규화 근거), 최종 6소스 대조, 누적 diff 검증, 감사 저장소 대조, 제품 저장소 무변경 |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외) — `sha256sum -c` 전 항목 OK |

### 10.2 재현 명령 (요약)

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
T=/workspace/.tmp/d03_p0a_repro; mkdir -p $T/dart
(cd /workspace/dart && git archive HEAD) | tar -x -C $T/dart
cp -a /workspace/downloads/dart-main-d03-v225-impl-20261226/patched/src/.  $T/dart/artifacts/api-server/src/
cp -a /workspace/downloads/dart-main-d03-v225-impl-20261226/patched/test/. $T/dart/artifacts/api-server/test/
ln -s /workspace/dart/node_modules $T/dart/node_modules
# (workspace lib·artifacts 의 node_modules도 /workspace/dart의 해당 경로로 심볼릭 링크)
cd $T/dart
git apply -p1 /workspace/downloads/d03-v226-impl-20261227/v225-to-v226.patch
git apply -p1 /workspace/downloads/d03-v227-impl-20261227/v226-to-v227.patch
git apply -p1 /workspace/downloads/d03-v228-impl-20261227/v227-to-v228.patch
git apply -p1 /workspace/downloads/d03-v228-rc1-impl-20261227/v228-to-v228-rc1.patch
git apply -p1 /workspace/downloads/d03-v228-rc2-impl-20261227/rc1-to-v228-rc2.patch
git apply -p1 /workspace/downloads/d03-rc2-final-gate-ab-20261227/minimal-delta/rc2-to-rc2-delta.patch
git apply -p1 /workspace/downloads/d03-rc2-delta-final-auth-20261228/minimal-delta/delta-to-cand.patch   # 또는 RC2-to-cand.patch 하나
git apply -p1 /workspace/downloads/d03-v827-auth-s-final-20261228/minimal-delta/auth-s-to-delta.patch
cd artifacts/api-server && npx --no-install tsc -p tsconfig.json --noEmit && node ./build.mjs
sha256sum dist/dart-bot/dart-client.mjs dist/dart-bot/service.mjs
```


### 10.3 정리·무변경 증명

- `/workspace/.tmp/d03_p0a_repro/`(dart 트리·replay Git·stagebuilds·verify_cumulative) 및 `/workspace/.tmp/d03_auth_s_check/` 를 **삭제 완료**.
- `/workspace/dart`: HEAD `2d06f5234018261301610ca72474a69fda299223`, tree `95eee996c889d0c798efe51148efaf2d13bf49b8`, status `?? BLOCKED.md`·`?? reports/`(기존) — 감사 전후 **동일**, 작업 트리 파일 변경 0. 제품 GitHub·CI 무접촉.
- 기존 동결 패키지 9개·감사 저장소 `rhk103/DART-` 수정·삭제 0.

**판정(권고)**: D-03 최종 AUTH-S(동결 지문 `dart-client 8b21e1b3…` · `service 9549d1ed…` · `AUTH-S patch 38bbaabf…`)는 **깨끗한 격리 사본에서 독립 재현 가능**하며(v226 이전 기준선부터 8단계 체인 전부 지문 일치, 누적 diff 적용 결과 동일), 제품 적용 범위는 `api-server`·`dart-admin` 1파일로 한정되고 의존성·스키마 변경이 없다. 단, 제품 적용 시 ① 빌드 경로 의존 `service` dist 문자열(재현 시 경로 일치 필요), ② 조건부 공개 필드 `amountStatus`의 계약 승인 판단이 선행돼야 한다.
