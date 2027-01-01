# 🧩 D-03 P2-R10-A — 부분 겹침 증권 신원 · 동일 단가 신원 보완 보고서

- 작성: 2026-12-30 (Asia/Seoul) · 작업: `D-03 P2-R10-A` (격리 트리 `/workspace/.tmp/d03_r10a/dart`, 완료 후 삭제)
- 입력: 외부 감사 `D-03 v8.40` — `/workspace/downloads/d03-v840-audit-reply-20261230.txt` `3,126줄`, sha256 `7ae6ea5b6e62a5c665ebb8d334e74bf6467354c17260dc48c02e95ca30d90556` (무수정)
- 기준선: 제품 HEAD `2d06f5234018261301610ca72474a69fda299223` + `cumulative-r9-from-head.patch` (`9135b494155884db17b3944b91e39fb00965e5782b79948eb555e87845199714`, 100파일) → 격리 commit `5a5dcaa`
- 범위: `EXT-R9-03`(BLOCKER) · `EXT-R9-04`(MAJOR) — **`parse/*` 1파일 + 신규 시험 1파일만**

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| 교정 파일 | `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts` **1파일만** (`routes/admin/*`·`lib/correction-history-snapshot.ts`·`scripts/rollback_guard.mjs`·DDL·`/workspace/dart`·`IAAS` 무수정) |
| 신규 시험 | `artifacts/api-server/test/d03-r10a-finance-overlap-zi.test.mjs` — **ZI-01~10 (10/10 PASS)** |
| 교정 전 반례 | 기준선 r9g에서 ZI **8/10 FAIL**(ZI-01~04·06·07·09·10), 교정 후 10/10 PASS → 반례 재현·해소 실측 |
| 지정 회귀 | ZI 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden 1/1(14 단언 diff 0) · parse-golden-corpus 3/4(기존 불일치 88 동일) · R5-C 11/11 · R6-C 14/14 · R7-C 8/8 · R8-C 11/11 |
| 골든63 | **changedDocs 0 · changedFields 0** (63문서, r9g 기준 대비) |
| 전체 `node --test` | 4분할 **220파일 · 1,579 tests · 1,509 PASS · 59 FAIL · 11 SKIP** — 실패 이름 multiset r9g와 **완전 동일(diff 0)**, 추가 10 = ZI, 누락 0. `--test-force-exit` 미사용 |
| 정적 | 루트 `tsc --build` exit 0 · api `tsc -p tsconfig.json --noEmit` exit 0 (로그 0B) |
| 빌드 | api `node ./build.mjs` exit 0 · **dist 194파일** · `version=20261230-1847 commit=5a5dcaa` |
| 신규 변이 | **13/13 KILLED · SURVIVED 0 · ANCHOR_FAIL 0** · 원복 sha256 동일(`2d47597a…`) · 대표 3건은 **dist 재빌드 후 종단(ZI)에서도 KILLED** 재확인 |
| 산출 패치 | `r10a-from-r9g.patch` — 2파일 · 38,470 B · `7463d35e17862c0c9070dbb7c2d47593095a22d16e98086ea5c15a9d4d99f1e7` · 깨끗한 r9g 트리에 적용 후 **tree `8b04b300…` = 작업 트리와 바이트 동일** |
| 경계 | `/workspace/dart` HEAD `2d06f523`·status 무변경(기존 `BLOCKED.md`·`reports/` untracked만) · 임시 디렉터리 삭제 완료 |

---

## 1. 감사 지적과 교정 전 반례 재현

### 1.1 EXT-R9-03 (BLOCKER) — 부분 겹침 복합 증권의 동일 수량 축약

감사 v8.40 §8.3~8.5 근거: `r9a-from-r8g.patch` L32~70·L115~153·L671~701. 두 복합 범위 `{1,2}`·`{2,3}`는 교집합 `{2}`를 가진 **서로 다른 범위**인데, 연결 요소 안에서 값이 모두 같으면 대표값 1회로 기여하는 분기가 있어 전체 수량이 축소될 수 있다.

교정 전 실측(`results/repro-before.txt`):

```text
{1,2}=30만, {2,3}=30만            → resolved 300,000, repeatedEvidence 1   (실제 전체 40만일 수 있음)
{1,2}/{2,3}/{3,4} = 각 30만        → resolved 300,000                       (전이적 동일성 승격)
```

원인은 `resolveShareComponents()`의 `details.length === 0` 분기 — 범위 라벨만 있는 연결 요소에서 `new Set(values).size === 1`이면 대표값 1회 기여였다. `OVERLAP` 연결 요소의 **존재**를 **동일성 증명**으로 승격한 구조적 원인이다.

### 1.2 EXT-R9-04 (MAJOR) — 동일 단가의 서로 다른 증권 신원 축약

감사 v8.40 §8.6 근거: `r9a-from-r8g.patch` L341~350·L425~440. 단가 비가산 원칙은 지켜졌으나 `resolvePriceComponents()`가 같은 값 그룹 전체를 하나의 `componentKey`로 묶고, `annotateAggregationRoles()`의 가격 루프가 `seen` 집합으로 뒤 셀을 `REPEATED_EVIDENCE`로 축약했다.

교정 전 실측(`results/repro-before.txt`):

```text
제1종 5,000 · 제2종 5,000 · 우선주식 5,000
 → 제1종 COMPONENT, 제2종 REPEATED_EVIDENCE, 우선주식 REPEATED_EVIDENCE   (독립 증권 근거 유실)
제1종·제2종 5,000 · 제2종·제3종 5,000 → 첫 범위 COMPONENT, 둘째 범위 REPEATED_EVIDENCE
```

발행가 값 자체(`issuePrice`)는 오염되지 않았다 — **금융 근거의 역할·증권별 신원 표시** 문제다(감사와 동일 판정).

---

## 2. 교정 내용 (`parse/financial-fact-identity.ts`, +101/−8)

### 2.1 공유 판정 함수 `compareShareScopes`(내부) — 기존 `shareSecurityRelationOf`의 반환 어휘(SAME/OVERLAP/DISTINCT/UNKNOWN)는 유지

공개 계약 변경 없음. 부분 겹침 두 범위의 합집합 검증만 내부에 추가했다.

### 2.2 `resolveShareComponents()` — 신주 수(가산 가능한 수량)

| 입력 형태 | 교정 전 | 교정 후 |
|---|---|---|
| 범위 라벨 1개(단일 일반·포괄·복합) | 값 1회 기여 | **동일**(값 1회 기여) |
| 범위 라벨 2개 이상, 세부 없음, 값 동일 | 1회 축약(오염) | **`held-conflict` / `share-granularity-overlap-unproven`** |
| 범위 라벨 2개 이상, 세부 없음, 값 다름 | 보류 | 보류(동일) |
| **부분 교집합 복합 라벨 2개 + 교집합 종류의 세부 값 전부 존재** | 보류 또는 오염 | **포함배제 `A∪B = A+B−A∩B` 검증 후 확정** |
| 범위 라벨 + 세부 1개, 같은 값 | 1회(반복 근거) | 동일 |
| 범위 라벨 + 세부 1개, 다른 값 | 보류 | 동일 |
| 범위 라벨 + 세부 2개 이상(상위 합계 = 세부 합) | TOTAL 1회 + 세부 COMPONENT | 동일 |

`deriveCompositeUnionTotal()`의 보수 조건(하나라도 어긋나면 `null` → 보류):

1. 두 복합 라벨 사이 교집합 종류 번호가 존재.
2. 교집합의 **모든** 종류 번호에 세부 증권 값이 있어야 함(빠지면 `null`).
3. 세부 증권은 단일 종류 번호를 가진 라벨이어야 하고, 두 라벨 범위 안에 있어야 함.
4. 각 라벨에 대해: 포함된 세부 합 ≤ 라벨 값, **모든 종류가 세부로 덮였으면 세부 합 == 라벨 값**.
5. 교집합 합 ≤ 각 라벨 값, 합집합은 음수 불가·안전 정수.

즉 `{1,2}=30만 / {2,3}=30만 / 제2종=20만 → 40만`(ZI-02)은 확정하고, 같은 값만 있는 `{1,2}=30만 / {2,3}=30만`(ZI-01)·3연쇄(ZI-03)·교집합 세부 누락·모순 입력은 보류한다.

### 2.3 `resolvePriceComponents()` — 단가(비가산)

같은 값 축약 조건을 **`generals.length <= 1 && details.length <= 1`**로 한정했다. 그 밖의 경우:

- 독립 세부 증권 → 각자 개별 `componentKey` + `COMPONENT`(값이 같아도)
- 범위 라벨(일반·포괄·복합) → `UNKNOWN`(어느 증권의 단가인지 미입증)
- 값이 다른 경우 → 종전과 같이 범위 라벨 `UNKNOWN`, 독립 세부 증권 `COMPONENT`
- `TOTAL` 역할은 어떤 경우에도 생성하지 않음(비가산 유지)

### 2.4 `annotateAggregationRoles()` — 형제 위치 전수(신주 수·단가 대표 셀)

`seen` 집합만으로 대표를 고르면 **입력 순서**가 역할을 바꿨다. 대표 셀을 `componentKeyOfIdentity.get(identity) === identity`인 셀, 즉 **구성요소 대표 신원 셀**로 고정해 순서 반전 무관성을 확보했다(ZI-10, 변이 12·13).

### 2.5 영향 범위 확인(형제 위치 전수 점검)

`shareSecurityRelationOf`·`shareSecurityIdentityOf`·`issuePriceSecurityKeyOf`·`isCompositeShareClassLabel`의 호출부는 `parse/structured-assemble.ts`(발행가 보류 판정)와 `parse/table-event-attribution.ts`(`annotateAggregationRoles` 1곳)뿐이며, 이번 교정은 발행가 **값** 판정 경로(`structured-assemble.ts`)를 바꾸지 않는다 — 종단 회귀(ZH-18, ZI-07 종단, `dart-golden` 14단언 diff 0)로 확인.

---

## 3. ZI 표적 시험 (감사 §8.7 권고 그대로)

| ID | 입력 | 확인 결과 |
|---|---|---|
| ZI-01 | `{1,2}=30만`, `{2,3}=30만` | `held-conflict`·30만 확정 금지·근거 2 보존·반복 0·권한 HELD·역할 미표시 · **종단 판독기 newShares null** |
| ZI-02 | 위 + 제2종 20만 | `resolved 400,000`(포함배제) · 두 복합 TOTAL·세부 COMPONENT · 모순 3종(교집합 초과·완전 합 불일치·부분 합 초과)과 교집합 누락은 보류 · **종단 40만** |
| ZI-03 | `{1,2}/{2,3}/{3,4}` | 전이적 동일성 승격 금지 `held-conflict` · 양끝 범위 `DISTINCT` |
| ZI-04 | 부분 겹침 두 범위 + 보통주 10만 | 보류하되 보통주·두 범위 근거 3건 전건 보존 · 권한 HELD |
| ZI-05 | 보통주 10만 + 제1종 30만 + 제2종 20만 + `{1,2}` 50만 | `resolved 600,000` · 교차검증 1건 `matched true` |
| ZI-06 | 상위 합계 두 개(각 30만, 구성 증권 다름) | `resolved 600,000` · 교차검증 2건 각각 보존 · 범위 라벨만 둘(기타주식/종류주식)은 병합 금지 |
| ZI-07 | 독립 증권 2개 동일 단가(+범위 라벨) | 각각 `COMPONENT` · 범위 라벨 `UNKNOWN` · 반복 0 · TOTAL 0 · **종단 issuePrice 5,000** |
| ZI-08 | 같은 증권·같은 단가 반복 | 첫 셀 `COMPONENT`, 뒤 셀 `REPEATED_EVIDENCE` — 축약은 같은 신원 안에서만 |
| ZI-09 | 복합 가격 범위 부분 교집합 | 두 범위 `UNKNOWN`, 교집합 세부 증권 `COMPONENT`(근거 유실 금지) · TOTAL·REPEATED 0 |
| ZI-10 | ZI-01~09 입력 전체 순서 반전 | 상태·값·사유·근거 수·교차검증·역할 전건 동일 |

교정 전/후 대조: `results/zi-on-baseline.txt`(8 FAIL) → 교정 후 10/10 PASS.

---

## 4. 회귀·정적·빌드

### 4.1 전체 `node --test` (4분할, `--test-force-exit` 미사용)

| 그룹 | 파일 | tests | pass | fail | skip |
|---|---:|---:|---:|---:|---:|
| 0 | 55 | 303 | 283 | 20 | 0 |
| 1 | 55 | 575 | 548 | 18 | 9 |
| 2 | 55 | 388 | 376 | 10 | 2 |
| 3 | 55 | 313 | 302 | 11 | 0 |
| **합계** | **220** | **1,579** | **1,509** | **59** | **11** |

- 기준선 r9g(219파일, 1,569/1,499/59/11) 대비: tests +10(ZI), pass +10, fail **diff 0**, skip 0.
- 실패 59건 **이름 multiset 완전 동일**(`failNewNotOld 0 · failOldNotNew 0`) — 신규 실패 0, 기존 실패 해소 0 (`results/full-node-test-compare-vs-r9g.json`, `full-node-test-fail-names.txt`).
- 59건은 전부 `DATABASE_URL` 미설정 상태의 기존 DB 의존 실패군(r9g와 동일).

### 4.2 지정 회귀 (`results/designated-regressions.json`)

ZI 10/10 · ZH 18/18 · ZG 15/15 · ZF 18/18 · ZE 18/18 · ZC 18/18 · R5-A 30/30 · ZB/FB 22/22 · ZA 10/10 · P2-A 18/18 · PX 4/4 · P2-C 36/36 · P1-D 14/14 · R1-B 6/6 · parser-root-cause 17/17 · dart-golden **1/1 (골든 14/14 · diff 0)** · parse-golden-corpus **3/4 (스냅샷 불일치 88 — r9g와 동일한 기존 불일치)** · R5-C 11/11 · R6-C 14/14 · R7-C 8/8 · R8-C 11/11. 합계 303 tests · 302 PASS · 1 FAIL(기존).

### 4.3 골든63 (63문서 필드별 해시)

`results/golden63-r10a.json` vs r9g `golden63-r9g.json`: **changedDocs 0 · changedFields 0 · extraDocs 0 · missingDocs 0** (`results/golden63-compare.json`) — 정상 공시 63건의 구조화 출력이 한 필드도 바뀌지 않았다.

### 4.4 정적·빌드

| 항목 | 명령 | 결과 | 로그 |
|---|---|---|---|
| 루트 빌드 | `tsc --build` | exit 0 (0B) | `logs/tsc-root-build.log` |
| api 타입 | `tsc -p tsconfig.json --noEmit` | exit 0 (0B) | `logs/tsc-api.log` |
| api 빌드(최종) | `node ./build.mjs` | exit 0 · dist **194파일** · `version=20261230-1847 commit=5a5dcaa` | `logs/build-api-final.log` |

dist 파일 수 194는 r9g와 동일(새 엔트리 없음).

---

## 5. 신규 변이 (13건 전수 KILLED)

`scripts/run_r10a_mutations.py` — 대상 `financial-fact-identity.ts`, 검출 시험 ZI+ZH, 실행마다 원복·sha 재확인. 결과 `results/mutations-r10a.json`, 로그 `results/mutations/MUT-R10A-*.log`.

| 변이 | 결함 | 내용 | KILLED 시험 |
|---|---|---|---|
| 01 | R9-03 | 범위 라벨만 요소의 같은 값 축약 재도입 | ZI-01·03·04·06 |
| 02 | R9-03 | 포함배제 계산 제거(항상 보류) | ZI-02 |
| 03 | R9-03 | 교집합 차감 누락(A+B) | ZI-02 |
| 04 | R9-03 | 교집합 세부 근거 누락 허용 | ZI-02 |
| 05 | R9-03 | 세부 합 > 라벨 값 모순 검사 제거 | ZI-02 |
| 06 | R9-03 | 모든 종류 덮였을 때 합 일치 검사 제거 | ZI-02 |
| 07 | R9-03 | 부분 겹침 복합 분기 우회 | ZI-02 |
| 08 | R9-04 | 가격 같은 값 그룹 전체 단일 축약(교정 전) | ZI-07·09 |
| 09 | R9-04 | 세부 증권 2개까지 축약 허용 | ZI-07·09 |
| 10 | R9-04 | 범위 라벨 2개까지 축약 허용 | ZI-09 |
| 11 | R9-04 | 범위 라벨을 COMPONENT 로 | ZI-07·09 |
| 12 | R9-03 | 신주 수 대표 셀 입력 순서 의존 회귀 | ZI-10 |
| 13 | R9-04 | 단가 대표 셀 입력 순서 의존 회귀 | ZI-10 |

- **13/13 KILLED · SURVIVED 0 · ANCHOR_FAIL 0**, 원복 sha256 `2d47597a5a21a4366466bf04aace1106e9d30edf7c3f7a8b99b467fefcb654e6`.
- 추가로 대표 3건(01·08·11)은 **dist 재빌드 후 종단 시험에서도 KILLED** 확인(`results/mutations/*.e2e-rebuild.log`) — 직접 import 층과 판독기 종단 층이 함께 방어한다.

---

## 6. 산출 패치·무결성

| 항목 | 값 |
|---|---|
| 패치 | `r10a-from-r9g.patch` · 2파일 · 38,470 B · sha256 `7463d35e17862c0c9070dbb7c2d47593095a22d16e98086ea5c15a9d4d99f1e7` |
| 대상 1 | `artifacts/api-server/src/dart-bot/parse/financial-fact-identity.ts` sha256 `2d47597a5a21a4366466bf04aace1106e9d30edf7c3f7a8b99b467fefcb654e6` |
| 대상 2 | `artifacts/api-server/test/d03-r10a-finance-overlap-zi.test.mjs` sha256 `9a28d2cd7b437f5cbcde57ce15dd74e76df92b92e2f2dae98f24c82757881047` |
| 검증 | 깨끗한 HEAD archive + `cumulative-r9-from-head.patch` → r9g, 그 위에 `r10a-from-r9g.patch` 적용 → commit tree **`8b04b3005b0150a655a4cf4b9ca96c81e1e26572`** = 작업 트리 r10a commit `63e69e1` tree와 **동일**(바이트 일치) |
| DDL·SQL 변경 | **0** |

---

## 7. 경계 준수

- 수정 파일 **2개**(`parse/financial-fact-identity.ts`, 신규 시험) — `routes/admin/*`, `lib/correction-history-snapshot.ts`, `scripts/rollback_guard.mjs`, DDL, `/workspace/dart`, `IAAS` **무수정**(패치 파일 목록으로 확인).
- `/workspace/dart`: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree 무변경 · status는 작업 시작 시점과 동일한 `?? BLOCKED.md`·`?? reports/`만.
- 외부 네트워크·운영 DB 미사용(egress guard preload, `DATABASE_URL` 미설정). PG·브라우저 시험은 이번 범위에 없어 실행하지 않았다(변경 파일이 `parse/*` 1파일이므로 DB·HTTP 경로 영향 없음 — 전체 `node --test`의 DB 의존 실패군이 r9g와 동일함으로 대조).
- 임시 디렉터리 `/workspace/.tmp/d03_r10a` 및 검증 트리 삭제 완료.

---

## 8. 남은 판단(감독자 확인용)

1. **감사 권고보다 보수적으로 확정한 부분**: 감사 ZI-02는 "근거 범위에 따른 유일 합계 검증"만 요구했고, 이번 구현은 교집합 세부 값이 전부 있을 때만 포함배제로 합집합을 확정한다. 따라서 `{1,2}=30만 / {2,3}=30만`만 있는 입력은 **값이 실제로 40만이어도 30만으로 확정하지 않고 보류**한다(정보 손실이 아니라 확정 보류 — 보수 방향). 정상 공시 63건에는 이런 형태가 없어 골든 영향 0.
2. **부분 교집합 확정 경로의 표시 역할**: 확정 시 두 복합 라벨을 각각 `TOTAL`로 표시하고 세부 증권을 `COMPONENT`로 둔다(공개 `structured` 계약 변경 없음, 근거 표시 계층만).
3. **미실행 범위**: DB54·Chromium·PG 종단은 브리프 검증 목록에 없어 실행하지 않았다. 필요하면 `R10-B`(EXT-R9-05~08) 라운드와 함께 재게이트 가능.
