# D-03 P1-A AUTH-S 최종 회귀 검증 — 재실행 보고서

- 과제: **P1-A `AUTH-S` 최종 동결 검증** — `T3 합성 84 + 음성 7`, 기존 변이 `49` 재실행(`14` 재앵커·의미 동등성)
- 실행일시: 2026-12-28 10:41~10:58 KST (Asia/Seoul)
- 승인 근거: `DART 외부 독립 기술감사 v8.29` §7·§11 [1] 반영 (2026-12-28 10:35 KST, hk 승인)
- 기준선(무변경 동결): 제품 HEAD `2d06f5234018261301610ca72474a69fda299223` · 누적패치 `9621931b…`(53파일) · 감사 저장소 `rhk103/DART-` `34ef2327b62e02a0cae4f10b11229155a3b33b1b`
- 동결 지문: `dart-client` dist **`8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f`**(789,446 B) · `service` dist **`9549d1edcc058d858efda47c5c7d2f410b6441c02cd7263073496b27d08b0af0`**(3,012,430 B) · `AUTH-S` patch `38bbaabf…`

## 0. 판정 요약 — **PASS**

| 항목 | 결과 |
|---|---|
| 격리 재구성(`git archive 2d06f523` + 53파일 누적패치 1회 적용) | `git apply --check -p1` OK → 적용 성공, 변경 53파일 전부 `file-impact-matrix.json` `finalAuthS` sha256·바이트 **53/53 일치** |
| `tsc --noEmit` / `node ./build.mjs` | exit 0 (로그 0 B) / exit 0 · 재빌드 결정성 확인 |
| `dart-client` dist 지문 | **정규화 없이 1:1 일치** `8b21e1b3…` (789,446 B) |
| `service` dist 지문 | 빌드 경로 문자열 1곳(pino `outputDir`)만 다름(+4 B) → 그 1곳을 동결 빌드 경로로 치환하면 **바이트 완전 동일** `9549d1ed…` (3,012,430 B) |
| **T3 합성 84 + 음성 7** (새 핀 사본, 1회 실행) | **84/84 PASS(양 핀 v225·S8)** · 게이트 executionGate 0·accuracyVerdict PASS·formalAcceptance true·completeTargetCoverage true · **음성 7/7 검증** · 지문 게이트 `allFingerprintChecksPass true` · exit 0 |
| **기존 변이 49** (29 + 20 전건 재실행) | **49/49 baseline PASS · KILLED · 원복 일치** (restoreAllOk true, restoredDistFingerprintMatch true, auxFinalMatch true) |
| AUTH-S 변경 파일 직접 대상 14건 | S8에서도 **앵커 원문·앞뒤 문맥 S7↔S8 동일**(find 1회 유일 일치) → **재앵커 수정 0건**, 원본 sha만 S8로 재바인딩, 의미 동등 확인, 14/14 KILLED |
| `AUTH-S-MUT-01` | 49건 집합에 포함되지 않음 — 동일 S8 지문에서 이미 KILLED·원복 일치가 확인된 기존 결과(`d03-v827-auth-s-final-20261228/results/authority-mutation-delta.json`)를 **증거 참조** |
| `TG16` | 파서 dist 비의존(호출 0)·키트/분류기 무변경(sha 22/22 OK) 확인 후 **생략**(실제 텔레그램 출력 격리시험은 P1-D) |
| 금지 경계 | 제품 저장소 HEAD·status 무변경(untracked `BLOCKED.md`·`reports/`만 기존 그대로) · 동결 패키지 6종 `sha256sum -c` 전건 OK · 임시 트리 삭제 완료 |

---

## 1. 격리 재구성·지문 대조

### 1.1 절차 (실행 그대로)

```sh
export PATH=/workspace/.tools/node22/bin:$PATH        # node v22.14.0
mkdir -p /workspace/.tmp/d03_p1a_auths_verify/dart
cd /workspace/dart && git archive 2d06f5234018261301610ca72474a69fda299223 | tar -x -C /workspace/.tmp/d03_p1a_auths_verify/dart
cd /workspace/.tmp/d03_p1a_auths_verify/dart
git apply --check -p1 /workspace/downloads/d03-p0a-repro-audit-20261228/cumulative-diff-from-product-head.patch
git apply -p1        /workspace/downloads/d03-p0a-repro-audit-20261228/cumulative-diff-from-product-head.patch   # 1회만
# node_modules 는 /workspace/dart 설치본 심볼릭 링크(루트·artifacts/api-server·dart-admin·lib/*)
cd artifacts/api-server
/bin/sh ../../node_modules/.bin/tsc -p tsconfig.json --noEmit     # exit 0, 로그 0 B (TypeScript 5.9.3)
node ./build.mjs                                                   # exit 0
```

- 패치 파일: sha256 `9621931bbb854307a66e583a9e13f96603f84d7a146475efb59d2ece3bc35259` (1,031,495 B, 53파일 diff) — `--check` OK, 적용 1회(경고 1건: patch 원문의 빈 줄 EOF 화이트스페이스 경고, 내용 무관).
- 패치 적용 후 소스: AUTH-S 변경 6파일 sha256이 동결값과 1:1 일치 —
  `dart-client.ts bb58d1b3…`, `parse/guards.ts cb8abafc…`, `parse/internal-decisions.ts 97fde4bf…`, `parse/recipient-projection-authority.ts 15beb244…`, `parse/structured-context.ts e7ba5b71…`, `service.ts 5d7c4dea…`.
- 재구성 트리의 53개 변경 파일 전체를 `file-impact-matrix.json`의 `sha256.finalAuthS`·`finalBytes`와 대조 → **53/53 일치**(불일치 0).

### 1.2 dist 지문

| 대상 | 재구성 빌드 | 동결 | 판정 |
|---|---|---|---|
| `dart-client.mjs` | `8b21e1b37f40cbf379078ac9e9c4dc232cbcad7bcf79c9f57189fb55fb92cd2f` (789,446 B) | `8b21e1b3…` (789,446 B) | **1:1 일치(정규화 없음)** |
| `service.mjs` | 원시 `89d7a05a…` (3,012,434 B, pino `outputDir` 경로 1곳이 새 빌드 경로 문자열) → 그 1곳을 `/workspace/.tmp/d03_auth_s_check/dart`로 치환 | `9549d1edcc058d858efda47c5c7d2f410b6441c02cd7263073496b27d08b0af0` (3,012,430 B) | **치환 후 바이트 완전 동일(일치)** |

- `service` 차이 원인은 P0-A §8.4와 동일한 **단일 원인**: pino 번들 `const outputDir = "<빌드 트리>/artifacts/api-server/dist"` 리터럴 1곳. 새 경로(41자)와 동결 빌드 경로(35자)의 길이 차 +4 B뿐이며 다른 차이 0바이트. 동결 지문의 원 빌드 경로가 `/workspace/.tmp/d03_auth_s_check/dart`였으므로(임시 경로 이미 삭제) 그 문자열 치환으로 등가 비교했다. `dart-client`는 경로 리터럴이 없어 정규화 없이 일치한다. 임의 허용 아님(원인 분리 기록: `fingerprint-and-repo-check.json`).
- `t3/pins/pinned-dist-dart-client-s8.mjs`(재구성 빌드 산출 복사본)는 동결 `minimal-delta/delta-dist-dart-client.mjs`와 바이트 동일.

---

## 2. T3 합성 84 + 게이트 음성 7 재실행 (새 핀 사본)

- 동결 RC2 precommit(`d03-v228-rc2-impl-20261227/results/t3/v819-t3-ext08-precommit-rc2.json`, sha `6ce4f450…`)은 **무수정 보존**.
- 새 사본: `t3/v819-t3-ext08-precommit-p1a.json` (sha256 `13a9f5cf341c2e71590139232aa1b78b4b33a4fd2e854ca7159de5899309b4e2`)
  - 변경은 **`pins.v226` 슬롯 4필드만**(roleKo·distPath·sha256·bytes) — `distPath`=`…/t3/pins/pinned-dist-dart-client-s8.mjs`, `sha256`=`8b21e1b3…`, `bytes`=789,446. 슬롯 이름 `v226` 유지.
  - 상위 diff 0: v225 핀·fixtures 6종·`atomicExpectations` 34·`arrayExpectations` 8·`contractExpectations`(42 파생)·`assertionGroups` 6·골든 기대·**음성 7기대 전부 불변**(`logs/precommit-rc2-vs-p1a.diff`: 4줄 교체).
- 실행기 사본 `scripts/p1a-t3-ext08-crosscheck.mjs` — RC2 실행기(`rc2-t3-ext08-crosscheck.mjs`) 대비 **헤더 주석 + `PRECOMMIT_PATH`·`TAMPERED_COPY` 경로 2상수만 교체**(`logs/crosscheck-rc2-vs-p1a.diff`). 단언·기대·게이트·음성 7·지문 로직 무변경. 키트(`d03-v227-t3-kit-20261227`)·비교기·FIXTURES 는 동결본 읽기 전용.

### 결과 (`t3/evidence/` 원본 3파일, `logs/p1a-t3-ext08-crosscheck.log`)

| 층 | 결과 |
|---|---|
| 지문 게이트 | `pinnedLoader_v225` ok(`fdcbc73c…`, 662,382 B), `pinnedLoader_v226` ok(**`8b21e1b3…`, 789,446 B**), `kitLoadFrozenParser_v226`=`BASELINE_SHA_MISMATCH`(exit 3, RC2와 동일한 키트 v225 전용 상수 거부), `tamperedV226Copy`=거부(exit 3), `postRunVerifyFingerprint` v225·v226 모두 ok → **allFingerprintChecksPass true** |
| 합성 84 단언 | 총 **84**(G-ATOMIC 34 + G-ARRAY 8 + 계약 파생 42). v225 **84/84 PASS**, v226(S8) **84/84 PASS** |
| 게이트 판정 | 양 핀 모두 `executionGate 0` · `accuracyVerdict PASS` · `formalAcceptance true` · `completeTargetCoverage true` |
| 음성 7 | `missing`·`duplicate`·`unknown`·`notExecuted`(gateExit 3)·`missingGroup`·`targetFailed`(gateExit 1, BLOCK)·`collectionOnly` → **7/7 검증(true)** |
| 골든 63(v225↔S8 후보) | changedDocs 43·totalChanges 185(RC2와 동일) · 최상위 키집합/타입·순서·배열길이/원소 위반 0 · 중첩 키 변경 문서 1(`20260402002912`, RC2와 동일) |
| exit code | **0** |

합성 전체 스냅샷 차이(S8 후보 vs v225): `S1_M9` 4건, `S4_M12` 4건, 나머지 0건(RC2 실행과 동일).

---

## 3. 기존 변이 49건 전건 재실행

- 집합: RC2 기준 **49건 = 실행기 29건(`runner29`) + 보충 20건(`extra20`)** — IDs는 RC2 결과 파일과 완전 동일(중복 0·누락 0).
  - runner29(29): `M1,M2,M3,M4,M5,M6,M7,M8,M9,M9C,M10,M11,M12,M13,M14,M15,M16,M17,M18,M228-01,M228-02,M228-03,M228-04,M228-05,M228-06,M228-07,M228-08,M228-12,M228-12S`
  - extra20(20): `M228-09R,M228-10R,M228-11R,MRC-01,MRC-02,MRC-03,MRC-04,MRC-05,MRC-07,MRC-08,MRC-09,MRC-10,MRC-11,MRC-12,MRC2-01,MRC2-02,MRC2-03,MRC2-04,MRC2-05,MRC2-06`
- 새 기준선 바인딩(S8): `baselineDistSha256`=`8b21e1b3…`(789,446 B), `productSourceFingerprint`=`9078db1018760e77cf914190bfc3da8e3b912982b114e137b6e05bb37912ac3c`(377파일), `buildScriptSha256 a440b627…`, `auxBuilderSha256 d4f0fa67…`, Node v22.14.0.

### 3.1 실행기 29건 — `mutations/mutations-29-s8.json` (`logs/mutations-29-s8*.log`)

- 동결 `d03-v228-rc1-verifier-20261227/`의 실행기 3파일을 **내용 수정 없이** `scripts/runner29/`로 복사해 실행(sha256 동일: runner `a182adca…`, mutations-v228rc1 `6f38ae70…`, verifier `51218f20…`). → `mutationListFingerprint 3fab17ed…` **RC2와 완전 동일**(변이 29종 정의 무변경). `testDefinitionFingerprint`만 `01925ba1…`→`922eb5ad…`로 달라진데, 이는 복사 경로 문자열 2개(runner·mutations-v228rc1) 차이뿐이고 8개 정의 파일 내용 sha는 전부 동일함을 재계산으로 확인.
- 결과: **baseline 29/29 PASS · KILLED 29/29 · restoreOk 29/29**(KILLED 0 누락, 오류 0) · `coverage {ok:true, observed:29, missingIds:[M228-09,M228-10,M228-11] — extra20의 R 변이로 대체, RC2와 동일}`.
- 원복 지문: 마지막 조각 종료 후 `node ./build.mjs` 재빌드 → `dart-client` `8b21e1b3…` 기준선 일치 · `src/`↔pristine 재구성 diff 0 · `restoredFileSha256==originalFileSha256` 29/29.
- **실행 방식 주의(정직 기록)**: (a) 첫 시도에서 백그라운드로 띄운 실행기가 셸 호출 종료와 함께 중단되어 M3 변이 도중 `funding.ts`가 변이 상태로 남았다 — 깨끗한 재구성 사본에서 `funding.ts`를 복원(sha `c31e18f4…`)하고 `src`·`test`·`dart-admin/src` 전체를 신선 재구성과 `diff -rq` 0으로 확인한 뒤, 이전 부분 결과 파일을 지우고 처음부터 다시 실행해 이 보고서의 결과 전부를 얻었다(중단 시점의 부분 기록은 본 결과에 미포함). 이후 (b) 셸 1회 실행 제한(300초) 때문에 4+13+12세 조각으로 `--resume` 실행했다(resume 결속 `binding-match` 3회 기록). partial 실행기는 마지막 변이를 원복한 뒤 dist를 기준선으로 자동 재빌드하지 않으므로, 조각 사이에 기준선 dist를 수동 재빌드했다. 그 재빌드를 빠뜨린 조각 2 첫 시도에서 변이 M4 번들로 baseline 판정이 돌아 M9·M9C가 일시 FAIL(exit 5)로 기록됐다 — 코드 결함이 아니라 실행 절차 문제이며, 오염된 baseline 기록을 지우고 기준선 dist(8b21e1b3)에서 다시 실행해 전건 PASS를 확인했다(결과 파일 `resumeHistory`·`logs/mutations-29-s8-chunk2.log`에서 확인 가능).

### 3.2 보충 20건 — `mutations/mutations-20-s8.json` (`logs/mutations-20-s8.log`)

- 실행기 `scripts/run-extra20-s8.mjs` — 원본 `d03-rc2-delta-final-auth-20261228/scripts/run-rc2-extra-mutations-cand.mjs`에서 **임시 빌드 루트(tmpRoot) 경로 문자열 1개만 교체**(`logs/extra20-cand-vs-s8.diff`). 변이 20종 find/replace/check 원문 무변경.
- 결과: **BASELINE_OK 20 · KILLED 20/20 · restoreAllOk true · restoredFingerprintMatch true · auxRestoreAllOk true · auxFinalMatch true** (aux: public `ef249990…`, inspector `7863faf1…` 전후 동일, restored dist `8b21e1b3…`).
- 참고: 이 20건은 대상 파일이 공개 `dart-client` 번들 밖(service.ts·authority·public routes·inspector-model·telegram 등)이라 `mutatedDistSha256`가 기준선과 같은 값으로 기록되는 항목이 있다(RC2 extra20 기록과 동일한 특성이며, 변이 효과는 `service.mjs`·aux 번들·검수기 모듈에서 단언 FAIL로 검출됨 — `mutatedAssertPass false`·`detected true`).

### 3.3 AUTH-S 변경 파일 직접 대상 **14건** — 재앵커·의미 동등성

AUTH-S 패치(`auth-s-to-delta.patch`)를 S8 재구성 트리 6파일에 역적용해 S7(cand) 소스를 복원(sha `service e3a9d1d2…`, `authority 34fb724d…`, `structured-context 6e5ea3db…`가 동결 `delta-fingerprints.json` S7 값과 일치)한 뒤, 14건의 앵커를 S7·S8 양쪽에서 대조했다.

| ID | 세트 | 파일 | 앵커 줄 S7→S8 | find 일치 S7→S8 | 앞뒤 문맥 | S8 결과 |
|---|---|---|---|---|---:|
| `M9` | `runner29` | `parse/structured-context.ts` | S7:212→S8:228 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `M9C` | `runner29` | `parse/structured-context.ts` | S7:212→S8:228 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `M228-05` | `runner29` | `parse/structured-context.ts` | S7:69→S8:69 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `M228-09R` | `extra20` | `service.ts` | S7:4808→S8:4808 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `M228-11R` | `extra20` | `service.ts` | S7:5056→S8:5060 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `MRC-01` | `extra20` | `parse/recipient-projection-authority.ts` | S7:107→S8:107 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `MRC-02` | `extra20` | `parse/recipient-projection-authority.ts` | S7:114→S8:114 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `MRC-03` | `extra20` | `parse/recipient-projection-authority.ts` | S7:117→S8:117 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `MRC-10` | `extra20` | `service.ts` | S7:4830→S8:4830 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `MRC-11` | `extra20` | `service.ts` | S7:4847→S8:4847 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `MRC2-01` | `extra20` | `service.ts` | S7:4978→S8:4980 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `MRC2-02` | `extra20` | `service.ts` | S7:5243→S8:5247 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `MRC2-03` | `extra20` | `service.ts` | S7:4853→S8:4853 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |
| `MRC2-04` | `extra20` | `parse/recipient-projection-authority.ts` | S7:473→S8:490 | 1→1 | 동일 | baseline PASS·mutated FAIL·KILLED |

- **재앵커 수정: 0건** — 14건 모두 ① `find` 원문 동일, ② S7·S8 모두 1회 유일 일치, ③ 앵커 앞 2줄·뒤 2줄 문맥 문자 단위 동일, ④ `replace`·단언(check) 원문 동일. AUTH-S의 변경은 전부 **다른 지점에 추가된 방어 게이트·필드**(guards `resolveIssueRoundWithSource`, structured-context `roundProvenance` 블록, authority `incomingPrimaryEventEvidence` 인자·게이트, service `incomingRoundProvenance` 전달, internal-decisions/dart-client 타입 전달)여서 변이 지점의 의미가 바뀌지 않는다.
- 바뀐 것은 **원본 파일 sha 재바인딩**뿐: S8 `structured-context.ts e7ba5b71…`(M9·M9C·M228-05), `service.ts 5d7c4dea…`(7건), `recipient-projection-authority.ts 15beb244…`(4건). RC2 결과의 bound sha(6e5ea3db…/f5250be9…/a031c75c…)와 불일치 확인 = 재바인딩 필요성 실증.
- 의미 동등성 상세:
- **M9** — 상세 회차 후보 자동 채택 변이(상위 회차 대조 제거) — find·replace·단언(F225 M9) 모두 원문 그대로. S7·S8 양쪽에서 find 1회 일치·앵커 앞뒤 2줄 문맥 동일(줄 212→228). AUTH-S의 structured-context.ts 변경은 아래쪽 회차 출처(roundProvenance) 블록 추가뿐, 이 상세 회차 결정 함수는 무변경.
- **M9C** — M9와 동일 변이·다른 입력(괄호 회차) — find·replace·단언(F225 M9C) 원문 그대로·S7·S8 문맥 동일(줄 212→228). 의미 동등.
- **M228-05** — 지분증권 일괄 회차 제한 제거(currentIsEquityOnly=false) 변이 — find·replace·단언 원문 그대로·문맥 동일(줄 69→69). AUTH-S는 같은 함수 뒤쪽에 resolveIssueRoundWithSource 호출·roundProvenance를 추가했으나 currentIsEquityOnly 계산·사용 의미는 불변.
- **M228-09R** — HELD/CONFLICT 금액 null 투영 제거 변이 — find·replace·check 원문 그대로·문맥 동일(줄 4808→4808). AUTH-S의 service.ts 변경은 4938·4985줄 재투영 권한 입력 전달뿐, 금액 투영 로컬 함수 무변경.
- **M228-11R** — decideLegacyRecipientProjection sourceReadComplete=false 강제 변이 — find·replace·check 원문 그대로·문맥 동일(줄 5056→5060, +4줄 이동). AUTH-S의 service.ts 변경은 deriveProjectionAuthorityMode 인자 추가뿐 이 호출 경로 무변경.
- **MRC-01** — decideRecipientProjectionDetailed sourceReadComplete HOLD 게이트를 REPLACE로 변이 — find·replace·check 원문 그대로·문맥 동일(줄 107→107). AUTH-S의 새 게이트(roundProvenance==='body')는 decideRecipientProjection이 아니라 incomingPrimaryEventEvidence에 추가되어 이 함수 판정 경로 불변.
- **MRC-02** — COMPLETE_NONEMPTY 조건 제거 변이 — find·replace·check 원문 그대로·문맥 동일(줄 114→114).
- **MRC-03** — CONFIRMED_EMPTY를 추출 실패 동일시 변이 — find·replace·check 원문 그대로·문맥 동일(줄 117→117).
- **MRC-10** — 별개 레코드 생성 시 이전 사건 내부 키 잔존 변이 — find·replace·check 원문 그대로·문맥 동일(줄 4830→4830).
- **MRC-11** — 별개 레코드 접수번호 혼합 변이 — find·replace·check 원문 그대로·문맥 동일(줄 4847→4847).
- **MRC2-01** — sameEventProven 강제 true 변이 — find·replace·check 원문 그대로·문맥 동일(줄 4978→4980, +2줄). AUTH-S는 같은 인자 목록 끝에 incomingRoundProvenance 추가뿐.
- **MRC2-02** — replaceRecipients에 기존 recipient 0건 동일시 추가 변이 — find·replace·check 원문 그대로·문맥 동일(줄 5243→5247, +4줄).
- **MRC2-03** — 별개 레코드 공통 금액 투영기 생략 변이 — find·replace·check 원문 그대로·문맥 동일(줄 4853→4853).
- **MRC2-04** — 물리 키 불일치 후 index+name fallback 변이 — find·replace·check 원문 그대로·문맥 동일(줄 473→490, +17줄). AUTH-S는 같은 파일 앞쪽(311~394줄) 타입 필드·incomingPrimaryEventEvidence 게이트만 추가, linkRowDecision 본체 무변경.
- S8 실행 결과: 14/14 baseline PASS · mutated FAIL · **KILLED** · restoreOk true (위 표).

### 3.4 변경 없는 파일 대상 **35건** — 새 기준선 재확인

35건 모두 새 S8 기준선에서 재실행: baseline PASS 35/35 · KILLED 35/35 · restoreOk 35/35 (개별 기록은 `mutations-49-results.json`의 `unchanged35`·`mutations` 참조).

| ID | 대상 파일 | baseline | 결과 | 원복 |
|---|---|---:|---|---:|
| `M1` | `parse/structured-fields/funding.ts` | True | KILLED | True |
| `M2` | `parse/structured-fields/funding.ts` | True | KILLED | True |
| `M3` | `parse/structured-fields/funding.ts` | True | KILLED | True |
| `M4` | `parse/structured-readers.ts` | True | KILLED | True |
| `M5` | `parse/structured-align.ts` | True | KILLED | True |
| `M6` | `parse/structured-readers.ts` | True | KILLED | True |
| `M7` | `parse/structured-fields/funding.ts` | True | KILLED | True |
| `M8` | `parse/structured-align.ts` | True | KILLED | True |
| `M10` | `parse/structured-align.ts` | True | KILLED | True |
| `M11` | `parse/structured-readers.ts` | True | KILLED | True |
| `M12` | `parse/structured-fields/funding.ts` | True | KILLED | True |
| `M13` | `parse/structured-fields/funding.ts` | True | KILLED | True |
| `M14` | `parse/structured-fields/funding.ts` | True | KILLED | True |
| `M15` | `parse/structured-align.ts` | True | KILLED | True |
| `M16` | `parse/structured-align.ts` | True | KILLED | True |
| `M17` | `parse/structured-readers.ts` | True | KILLED | True |
| `M18` | `parse/structured-fields/funding.ts` | True | KILLED | True |
| `M228-01` | `parse/tables.ts` | True | KILLED | True |
| `M228-02` | `parse/allocation-evidence.ts` | True | KILLED | True |
| `M228-03` | `parse/structured-readers.ts` | True | KILLED | True |
| `M228-04` | `parse/allocation-evidence.ts` | True | KILLED | True |
| `M228-06` | `parse/target-allocation.ts` | True | KILLED | True |
| `M228-07` | `parse/target-allocation.ts` | True | KILLED | True |
| `M228-08` | `parse/table-role-boundary.ts` | True | KILLED | True |
| `M228-12` | `telegram.ts` | True | KILLED | True |
| `M228-12S` | `/workspace/downloads/d03-p1a-auths-final-reexec-20261228/scripts/runner29/downstream_verifier_v228rc1.mjs` | True | KILLED | True |
| `M228-10R` | `dart-admin:inspector-model.ts` | True | KILLED | True |
| `MRC-04` | `parse/table-role-boundary.ts` | True | KILLED | True |
| `MRC-05` | `parse/structured-readers.ts` | True | KILLED | True |
| `MRC-07` | `src/routes/public.ts` | True | KILLED | True |
| `MRC-08` | `src/routes/public.ts` | True | KILLED | True |
| `MRC-09` | `dart-admin:inspector-model.ts` | True | KILLED | True |
| `MRC-12` | `parse/event-attribution.ts` | True | KILLED | True |
| `MRC2-05` | `dart-admin:inspector-model.ts` | True | KILLED | True |
| `MRC2-06` | `src/routes/public.ts` | True | KILLED | True |

### 3.5 `AUTH-S-MUT-01` — 기존 S8 결과 참조(재실행 안 함)

- 결정: **REFERENCED (DONE_ON_S8)** — 49건 집합에 포함되지 않음(RC2 기준 49 = 29+20).
- 근거: `/workspace/downloads/d03-v827-auth-s-final-20261228/results/authority-mutation-delta.json` (sha256 `df8abdefb491bd231dcedeefb8c3c7eea993c18f249feff3ffe01565eacc7f50`) — `before.sourceSha256 15beb244…`·`before.distClientSha256 8b21e1b3…`·`before.distServiceSha256 9549d1ed…` 가 이번 재구성 트리 지문과 동일하며, `detected true · killed true · restoreOk true · restoredDistFingerprintMatch true`.
- 변이: `recipient-projection-authority.ts` `if (roundProvenance === "body")` → `if (false && …)`. 변이 시 AUTH-S01 재현(정상투자조합A → 투자자B·3회·20,000,000,000·전환가 2,000), 원복 후 지문 일치.

### 3.6 `TG16` — 검수기 키트 무변경 확인 후 생략

- `tg-suite.mjs` 는 파서 dist를 로드하지 않음(`loadFrozenParser`·`verifyFingerprint`·`snapshotPublicFields` grep 0건, 합성 입력만 사용).
- AUTH-S 변경 6파일은 모두 `artifacts/api-server/src/dart-bot/**` 이고 검수기 키트·분류기 파일과 교집합 0. 동결 키트 `sha256sum -c SHA256SUMS.txt` **22/22 OK**(무변경). `tg-suite.mjs b4f4fbc0…`, `evaluator/gate-summary.mjs dad84c23…`.
- 실제 텔레그램 출력 격리시험은 지시대로 `P1-D`에서 별도 수행.

---

## 4. 금지 경계 준수 확인

- 제품 저장소 `/workspace/dart`: HEAD `2d06f5234018261301610ca72474a69fda299223` (전후 동일) · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` 뿐(전후 동일, 작업 전부터 존재하던 미추적 항목) — **변경·commit·push·PR·병합 0**.
- 동결 패키지 `sha256sum -c` 전건 OK: `d03-v827-auth-s-final-20261228` 30/30, `d03-v228-rc1-verifier-20261227` 26/26, `d03-v228-rc2-impl-20261227` 66/66, `d03-v227-t3-kit-20261227` 22/22, `d03-p0a-repro-audit-20261228` 6/6, `d03-p0d-contracts-downstream-20261228` 4/4 — 덮어쓰기·삭제 0.
- 기대값·단언·변이 의미 완화 0: precommit 기대 84·7 불변, 변이 49 정의 불변(mutationListFingerprint 동일), 스크립트 차이는 경로 상수·주석뿐(로그 diff 첨부).
- 운영 DB·외부 수집·실발송·Gemini·Codex 미사용.
- 임시 트리 `/workspace/.tmp/d03_p1a_auths_verify/` **삭제 완료**(아래 `fingerprint-and-repo-check.json`에 삭제 확인 기록).

---

## 5. 산출물 (이 폴더)

| 파일 | 내용 |
|---|---|
| `00-P1A-AUTHS-REEXEC-REPORT.md` | 이 보고서 |
| `t3-84-neg7-results.json` | T3 84+음성7 통합 결과(precommit 사본 diff·지문 게이트·84/84·음성7/7·골든63) |
| `mutations-49-results.json` | 변이 49 통합 결과(14 재앵커·의미 동등성 표, 35 재확인, 바인딩·resume 기록, AUTH-S-MUT-01 참조, TG16 생략 근거) |
| `fingerprint-and-repo-check.json` | 격리 재구성·빌드 지문·53파일 대조·동결 패키지 무결성·repo HEAD/status·임시 트리 삭제 확인 |
| `SHA256SUMS.txt` | 이 폴더 전 파일 비순환 sha256(자기 자신 제외) |
| `t3/v819-t3-ext08-precommit-p1a.json` | precommit 사본(pins.v226만 8b21e1b3) |
| `t3/pins/pinned-dist-dart-client-s8.mjs` | 핀 고정용 S8 dart-client dist 사본(8b21e1b3…) |
| `t3/evidence/{t3-ext08-atomic-assertions,t3-ext08-fingerprints-compat,t3-ext08-full-snapshot-diff}.json` | T3 원본 산출 3종 |
| `mutations/mutations-29-s8.json`, `mutations-20-s8.json` | 변이 원본 결과(RC2 파일 덮어쓰기 없음, 새 결과) |
| `scripts/…` | 실행기 사본 3종(p1a-t3-ext08-crosscheck.mjs, run-extra20-s8.mjs, runner29/) |
| `logs/…` | 실행 로그·스크립트/precommit diff·runner29 IDs |

**판정(권고)**: `AUTH-S` 동결 기준선(제품 HEAD `2d06f523` + 53파일 누적패치, `dart-client 8b21e1b3…`·`service 9549d1ed…`)은 격리 재구성에서 지문이 재현되고, T3 합성 84·음성 7·기존 변이 49(14건 재앵커·의미 동등 포함)가 전건 PASS/KILLED·원복 일치로 확인됐다. P1-A AUTH-S 최종 회귀 검증 **PASS**.
