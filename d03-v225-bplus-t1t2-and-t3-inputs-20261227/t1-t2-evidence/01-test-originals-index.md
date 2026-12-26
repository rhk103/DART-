# 01 — 시험 원본 인덱스(§13.1) · 기준 지문 · 관측 후 확정 기대 식별표

- 작성 기준: 2026-12-26 KST · D-03 v2.2.5 T1/T2 읽기 전용 검증 (`#170966` 방안 B 후속)
- 원칙: `/workspace/dart`, `downloads/dart-main-d03-v225-impl-20261226/`, v2.2.4/v2.2.3, 시험 원본, 감사자료, GitHub 저장소 **무수정**. 기대값·시험 파일 변경 0.
- 기계 판독 가능한 원자료: `probe-results.json` (같은 폴더)

---

## 1. 기준 지문 (재계산 일치)

| 항목 | 값 | 확인 방법 |
|---|---|---|
| v2.2.5 동결 dist SHA256 | `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` | `sha256sum /workspace/.tmp/d03_v225_impl/dist-v225.mjs` 및 `…/dist/dart-bot/dart-client.mjs` — 둘 다 일치 |
| v2.2.4 dist SHA256 | `7469136d3d00d0d50abc47a798199fda52b64b23addb216d2c96ced33a734f52` | `sha256sum /workspace/.tmp/d03_v224_impl/dist-v224.mjs` (= `downloads/dart-main-d03-v224-impl-20261226/results/dist-v224.mjs`) |
| 제품 저장소 HEAD | `2d06f5234018261301610ca72474a69fda299223` (2026-12-23 08:26:52 +0900) | `/workspace/dart` `git rev-parse HEAD` — 작업 시작·종료 시 동일 |
| 제품 저장소 상태 | 추적 변경 0 · 미추적 `BLOCKED.md`, `reports/` 2건(기존) | `git status --porcelain` — 검증 중 쓰기 없음 |
| v2.2.5 구현 커밋(감사 기록) | `ef5b59a0bc09bc7114515096ebc75ea954168b74` | v8.13 §B |
| v2.2.5 원시증거 커밋(감사 기록) | `fbad00f1689905e93d062b562acc6f5118377205` | v8.13 §B |
| 산출물(감사 v8.12) | `attachments/2026-12-26/Pasted text-e7f27aae22b5489ebc26b4c0b0dbbd96.txt` sha256 `ab94e0e7…15765` | 재계산 |
| 산출물(감사 v8.13) | `attachments/2026-12-26/Pasted text-21bccf5d8742485e923e54b6aea671fb.txt` sha256 `1bf91516…89491` | 재계산 |
| Codex 235 요청 원문 | `downloads/d03-v225-codex-review-20261226/235-d03-v225-independent-adversarial-review.md` sha256 `d366e5c36d022f862646673855abfb56bd2b8ab9d76674bb045504b14e12850f` | 재계산 |
| Codex 360 회신 원문 | `downloads/d03-v225-codex-review-20261226/360-reply-d03-v225-independent-adversarial-review.md` sha256 `107b5ff87b9bf1834a381bac108e9238b6a8fcc7cfb9f3813f81e52c64aa0842` | 재계산 |

프로브 재료는 전부 `/workspace/.tmp/d03_v813_probe/`에 임시 작성해 동결 dist를 읽기 전용 import로 실행했고, 완료 후 폴더를 삭제했다(삭제·불변 확인은 `00-T1-T2-INTEGRATED-REPORT.md` §7).

---

## 2. §13.1 요청 시험 원본 — 파일 존재·SHA256·위치

요청 5종(`d03-v222-structural-correction.test.ts`, `d03-v223-structural-correction.test.ts`, `V223-34·46·47`, `IND223-25`, `E224-P02`)은 **로컬에 모두 존재**한다. v2.2.2~v2.2.5 격리 트리에 동일 사본이 있고 SHA256이 같다.

| # | 요청 자료 | 파일 (1차 경로) | 정의 줄 | 크기(줄/바이트) | SHA256 | 동일 사본(해시 일치) |
|---|---|---|---|---|---|---|
| 1 | `d03-v222-structural-correction.test.ts` (#70 정의부 포함) | `.tmp/d03_v225_impl/dart/artifacts/api-server/test/d03-v222-structural-correction.test.ts` | #70 L283–L289 (K4 5시험 L269~L302) | 354줄 / 26,302 B | `7dcf3d946ff5e7dc2206cb0f9b0c0d6c84c7fb5fd841600d07ce0b413e007085` | `.tmp/d03_v222_impl`, `d03_v223_impl`, `d03_v224_impl` 동일 해시 |
| 2 | `d03-v223-structural-correction.test.ts` (#102·#114·#115 정의부) | `.tmp/d03_v225_impl/dart/artifacts/api-server/test/d03-v223-structural-correction.test.ts` | #102 L231–L235, #114 L334–L338, #115 L340–L343 | 344줄 / 29,016 B | `b96d6b2cd786567efe39e0814ac20afb5fa47dce339a7e82944da8e87bd91795` | v223/v224/v225 동일 |
| 2b | `d03-v221-structural-correction.test.ts` (참고: 41건) | `.tmp/d03_v225_impl/dart/artifacts/api-server/test/d03-v221-structural-correction.test.ts` | — | 371줄 / 26,487 B | `9e242fd1ccb3d87ed6d3b248a0005af43436b7a64b411deb016664974c0eec23` | v221_iso~v225 동일 |
| 3a | V223-34·46·47 정의부 | `downloads/dart-main-d03-v223-impl-20261226/tests/v223-enhanced-eval/v223-cases.mjs` | L245–L252(V223-34), L350–L359(V223-46), L360–L369(V223-47) | 379줄 / 31,588 B | `16190c943a0f3ec0858cbeecb9b544f3f39c926c01908be1a49dad030d9b33ad` | (단일 원본) |
| 3b | IND223-25 정의부 | `downloads/dart-main-d03-v223-impl-20261226/tests/indrev-v223-adv/adv-v223-cases.mjs` | L225–L231 | 366줄 / 33,903 B | `5b04f4687a002185ba841c2be944a6fd701ae1c8956d9ffb5b964a44bf873f05` | (단일 원본) |
| 3c | E224-P02 정의부 | `downloads/dart-main-d03-v224-impl-20261226/tests/e224-integration/e224-cases.mjs` | L223–L226 | 248줄 / 27,533 B | `f49ba52cc100d53b5532acea7a51282ff42e9db14e47391e440469774ffbae48` | (단일 원본) |

부수 원본(참고):

| 파일 | SHA256 |
|---|---|
| `downloads/dart-main-d03-v225-impl-20261226/tests/v225-enhanced-eval/cases-v225.mjs` | `5c4b6997b424d596efc7891355fdeef078486d9dbb241f90ad6627c54e5cb09b` |
| `…/evaluate-v225.mjs` | `f699ece3c5d89971020a621d1504325348eacaa265131f0984425570fea4d1aa` |
| `…/run-v225.mjs` | `521a53420cd08f53fd0b90aeb7421ad479f16d0f261aa2b3bab422555834e691` |
| `…/selftest-evaluator.mjs` | `ef1d94013908fe5a5de906d7191c414ba4f90c57e1ed7fb478637d278b56f7a2` |
| `…/tests/v225-mutation/fixtures.mjs` | `46adc6af0509acaf2b4e2b9efccf0f3d2303bb6a6f4d08979a9fc5a4b0b319e7` |
| `…/mutations-v225.mjs` | `54e92b105b0ec09c01b9937927a6c00aa3aa770f57e630c45abc41d63ce488ed` |
| `…/run-mutations.mjs` | `9806627c3150c027955acd0974a9a496f4a472279de1ab8fad5b0300119940f1` |
| `…/diffs/v224-to-v225.diff` | `9890bd803d60f59177f8116928efa85aa02b294c56b139a03873df63da6c7063` |
| `…/diffs/v225-new-tests.diff` | `aae9b5bacba819490d6fb680c8da8a05efc57d98d9f98a26cb1813d8e0e4652e` |
| `…/results/v225-mutation-run.json` | `7f0439c32c1bdd19f054eb2ce28f1c5594e9631e1f92af74b580e27c6476a4b4` |
| `…/results/cohort33-diff-v224-v225.json` | `1c7b5029f085a51e6d65128280ba51c387bbacf830df6e32a30196589c6525b8` |
| `…/results/cohort33-v225.jsonl` | `8f6dfcec20d68cee45f40ceeb477fab2c0c4cb671a152c17d260a63a155538f0` |
| `downloads/dart-main-d03-v224-impl-20261226/results/cohort33-v224-full.jsonl` | `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` |
| `…/results/product115-v225.log` | `8a990dc70f5c96ff5cd7e96d79aad978f63a9f2e3aff9680a9b90eca39b14a8c` |
| `…/results/full-node-test-v225.log` | `4f04a1ee49c3dd5968c241c80344f7e5219693905ef71b71fadc77aedfef654c` |

> `d03-v221/222/223-structural-correction.test.ts`는 제품 저장소 HEAD(`/workspace/dart`) 저장소에는 **없고** 격리 트리(api-server/test)에만 있다(v2.2.1 이후 격리 작업의 산물). 이 3파일이 제품115 모집단이다.

---

## 3. 정의부 발췌 (§13.1 요청 5종)

### 3.1 #70 — `d03-v222-structural-correction.test.ts` L283–L289 (제품115 #70)
```ts
test("D03 v2.2.2 [K4/EXT-V221-03] 물리적 </TABLE> 경계 — 앞 표의 역할 열 자격을 뒤 표가 상속하지 않는다", () => {
  const doc = cbBase(`${table([["회차", "전환가액(원)", "전환가능주식수(주)"], ["제10회", "5,000", "2,000,000"]])}${table([["평가항목", "당기", "전기"], ["사채평가", "10,000", "1,000,000"]])}`);
  const obs = observe(doc);
  // 앞 표의 정상 값(5,000×2,000,000=10B)만 채택된다 — 뒤 표(10,000×1,000,000)가 덮지 않는다.
  assert.equal(obs.shares, 2_000_000);
  assert.equal(obs.issue, 5_000);
});
```
- `cbBase`(L267): `<P>주요사항보고서(전환사채 발행 결정)</P>` + `<TD ACODE="SEQ_NO">10</TD>` + 표 `사채의 종류=제10회 무기명식 무보증 전환사채`, `사채의 권면총액 (원)=10,000,000,000`, `전환가액 (원)=10,000`.
- 실패 위치: assertion L288 `obs.issue` — 제품115 로그 L351–366(기대 5000 · 실제 null). `shares` L287은 PASS.

### 3.2 #102 — `d03-v223-structural-correction.test.ts` L231–L235 (제품115 #102)
```ts
test("D03 v2.2.3 [L2] 같은 회차가 정정 전·후 두 행으로 실리면 뒤(정정 후) 행을 쓴다", () => {
  const obs = observe(mk(`${CB_HEAD}${cbTerms("10", "10,000")}<TABLE><TR><TD>회차</TD><TD>증권</TD><TD>전환가액(원)</TD><TD>전환가능주식수(주)</TD></TR><TR><TD>제10회</TD><TD>전환사채</TD><TD>5,000</TD><TD>2,000,000</TD></TR><TR><TD>제10회</TD><TD>전환사채</TD><TD>10,000</TD><TD>1,000,000</TD></TR></TABLE>`));
  assert.equal(obs.shares, 1_000_000);
});
```
- 같은 입력이 `V223-34`(v223eval) · `IND223-25`(adv40)에도 각각 별칭으로 중복 정의돼 있다(3개 시험소가 같은 기대 충돌을 공유).

### 3.3 #114·#115 — `d03-v223-structural-correction.test.ts` L334–L338 / L340–L343 (제품115 #114·#115)
```ts
test("D03 v2.2.3 [L5/EXT-V222-08] 혼합 대상자 표에서 정상 행의 이름·주식수·배정금액을 객체 단위로 보존한다", () => {
  const head = `${RIGHTS_TITLE}${table([["1. 신주의 종류와 수", "보통주식 (주)", "1,000,000"], ["6. 신주 발행가액", "보통주식 (원)", "1,000"]])}<P>모집 총액 : 100,000,000,000</P>`;
  const obs = observe(mk(`${head}${table([["제3자배정 대상자", "배정주식수(주)", "납입금액(원)"], ["배정주식수 (주)", "1,000,000", "1,000,000,000"], ["가상투자조합", "99,000,000", "99,000,000,000"]])}`));
  assert.deepEqual(obs.recipients, [{ name: "가상투자조합", shares: 99_000_000, investmentAmount: 990_000_000 }]);
});

test("D03 v2.2.3 [L5/EXT-V222-08] 정상 행과 오염 행의 순서를 반전해도 같은 객체가 나온다", () => { … 같은 expect … });
```
- 같은 입력·기대(`investmentAmount 990,000,000`)가 `V223-46`·`V223-47`(v223eval)에도 있다.

### 3.4 V223-34 — `v223-cases.mjs` L245–L252
```js
id: "V223-34", area: "L2-ext17", kind: "mixed",
goal: "EXT-V222-17 같은 회차가 정정 전·후 두 행(둘 다 산술 일치) — 같은 회차 중복은 뒤(정정 후) 행을 쓴다",
doc: …[제10회 5,000 / 2,000,000][제10회 10,000 / 1,000,000]…
expect: { conv: 10_000, shares: 1_000_000 },
```

### 3.5 V223-46·V223-47 — `v223-cases.mjs` L350–L359 / L360–L369
- V223-46: `recipientRowsExact: [{ name: "가상투자조합", shares: 99_000_000, investmentAmount: 990_000_000 }]`, `recipientAmountSum: 990_000_000`, `expect: { recipientTableRejected: false }`, `recipientsForbiddenSubstrings: ["배정주식수"]`.
- V223-47: 같은 기대, 오염 행 순서만 반전.

### 3.6 IND223-25 — `adv-v223-cases.mjs` L225–L231
```js
// IND223-25: 같은 회차 정정 전·후 두 행 → 뒤(정정 후) 행
id: "IND223-25", area: "L2-bond-row-round",
goal: "같은 회차(제10회) 정정 전·후 두 행(5,000×2,000,000 → 10,000×1,000,000) — 같은 회차 중복은 뒤(정정 후) 행",
doc: …[제10회 5,000 / 2,000,000][제10회 10,000 / 1,000,000]…
expect: { conv: 10_000, shares: 1_000_000 },
```

### 3.7 E224-P02 — `e224-cases.mjs` L223–L226
```js
push({ id: "E224-P02", group: "T4", title: "undetermined 이후 ACODE 우회 — 역할 없는 자동 채택 금지", doc: P02, check: (o, ck) => {
    ok(ck, "acode-not-blindly-adopted", o.shares !== 2_000_000 || o.conv !== 5_000, "not automatic", { conv: o.conv, shares: o.shares });
} });
```
- 판정식이 **부정 단언**(`shares !== 2_000_000 || conv !== 5_000`)이므로 값 쌍 `{conv:5000, shares:2000000}`은 무조건 실패 처리가 된다(v2.2.4·v2.2.5 모두 39/40, 실패 1 = E224-P02).

### 3.8 §13.2·§13.3 보조 자료

- §13.2: `235` 요청 원문 = `downloads/d03-v225-codex-review-20261226/235-d03-v225-independent-adversarial-review.md`(d366e5c3…), 360 회신 = `…/360-reply-…md`(107b5ff8…). 둘 다 로컬 보유.
- §13.3 코호트 원문: 11문서+대조군 1문서(`20200924000435`) **로컬 zip 원문 보유**
  - `/workspace/.tmp/seq8500/docs/{id}.zip` — `20201014000275`, `20250908000204`, `20260130000664`, `20260205000556`, `20260916000455`, `20261201000380`, `20200924000435`
  - `/workspace/downloads/dart-constitution-audit-20261221/track-163003-b/raw-stage1/{id}.zip` — `20250714000377`, `20250718000540`, `20251124000234`, `20251127001280`, `20261207000311`
  - zip SHA256·섹션 근거는 `02-cohort31-and-conflicts9.md` §1 표에 문서별로 기재.

---

## 4. 관측 후 확정 기대 식별 및 유형 태그 (EXT-V225-01)

### 4.1 문서가 명시적으로 밝힌 "구현 관측 후 기대 확정" — 4건 (IMPLEMENTATION_OBSERVED)

근거: `04-MUTATION-AND-TRACEABILITY.md` 부록 D 말미(76행) — "강화 평가 케이스 일부(C05·C06, AC12-3, Q1-FX-CLEAR 등)는 구현 관측에 맞춰 기대를 확정했다(문서 회차 부재 시 가격 null·수량 채택, 상세 회차 명칭의 상위 회차 일치 시 보존 등)".

| 케이스 | 제출 기대값 | 사전 독립 계약 존재? | 태그 |
|---|---|---|---|
| `V225-C05` | conv null · shares 1,000,000 (문서 회차 없음·행 회차 제10회 단일) | 없음 — 부록 D가 관측 확정으로 명시. C01~C08 매트릭스는 v2.2.4 P03·P05의 회차 부재 시 배제/경합 계약과 조합해 재판정 필요 | **IMPLEMENTATION_OBSERVED** |
| `V225-C06` | conv null · shares 1,000,000 (순서 B) | 위와 동일 | **IMPLEMENTATION_OBSERVED** |
| `V225-AC12-3` | name "제317-1회 무기명식 무보증 전환사채" · conv 10,000 (SEQ_NO 317-1) | 없음 — "상세 회차 명칭의 상위 회차 일치 시 보존"은 구현 관측으로 확인된 분기(`bodyNameMatchesCurrentRound` 자기입증). EXT-V225-15가 지적한 바로 그 분기 | **IMPLEMENTATION_OBSERVED** |
| `V225-Q1-FX-CLEAR` | funding 20,000,000,000 · currency KRW · exchangeRate null · foreignAmount null | 부분: EXT-V224-09 요구(표지 금액 교체 시 FX 재판정). 다만 기대값(닫힘 결과)은 구현 관측에 맞춤 | **IMPLEMENTATION_OBSERVED** |

### 4.2 "등" 후보 — 독립 사전 계약 문언이 확인되지 않는 결합 사례 (재판정 대상)

| 케이스 | 제출 기대값 | 판단 근거 | 태그 |
|---|---|---|---|
| `V225-AC01` | conv 5,000 · shares 2,000,000 (E224-P02 원본과 **정면 충돌**) | 정당 근거(현재 회차 제10회 표 5,000×2,000,000 + 평문 전환가→)로 재해석한 것. E224-P02 원본과 같은 입력·다른 기대 | **POLICY_PENDING** |
| `V225-AC02` | conv 5,000 · shares 2,000,000 (ACODE 제거 대조) | AC01과 같은 값. ACODE 제거 대조 목적은 감사 요구 기반 | INDEPENDENT_RECONCILIATION |
| `V225-AC04` | conv 5,000 · shares 2,000,000 (현재 표 제거, ACODE만) | ACODE 2,000,000이 평문 가격 5,000과 정합 → 적격 후보. 구현 관측과 동일 값 | INDEPENDENT_RECONCILIATION |
| `V225-AC16` | shares null · conv null ((과거 회차) 표시 후보 2개, 독립 입증 없음) | "기존 계약 유지, 정책 관찰 주석"(03 문서 L38) | **POLICY_PENDING** |
| `V225-C07`·`C08` | C07 10,000×1,000,000 / C08 conv 10,000·shares null | v2.2.4 `roundMatchesDocument` 계약(회차 일치 행만) | INDEPENDENT_RECONCILIATION |

### 4.3 38건 전체 태그 요약 (`probe-results.json` › `observed_expectations`)

| 태그 | 건수 | 해당 케이스 |
|---|---:|---|
| `IMPLEMENTATION_OBSERVED` | 4 | V225-C05, V225-C06, V225-AC12-3, V225-Q1-FX-CLEAR |
| `POLICY_PENDING` | 2 | V225-AC01, V225-AC16 |
| `INDEPENDENT_RECONCILIATION` | 32 | 나머지 32건(EXT-V224-01~16 요구·v2.2.4 계약 문언 기반. 단, cases-v225.mjs는 구현 후 작성된 세트이므로 "독립 사전 고정"은 아님 — v8.13 §11 표기상 "사후 독립 재판정") |
| `PRECOMMITTED` | 0 | 38건 중 없음 (구현 전 사전 고정 문언을 확인할 수 있는 케이스 없음) |
| `INSUFFICIENT_EVIDENCE` | 0 | 38건 중 없음 |

### 4.4 변이 19종과 기타 시험 세트의 태그

| 세트 | 태그 | 메모 |
|---|---|---|
| 변이 19종 픽스처(`tests/v225-mutation`) | PRECOMMITTED(설계)/단 **M9C=INSUFFICIENT_EVIDENCE** | 설계는 EXT-V224-10 요구에서 유래. M9C는 입력 원본이 남아 있지 않아 v2.2.4 출력 서명에 맞춰 **재구성**한 입력(원본 동일성 미입증) |
| 제품115 기존 시험(v2.2.1~v2.2.3) | 기존 기대(관측 확정 흔적 있음 — #114·#115=990,000,000 등) | 기대 충돌 9는 `02-cohort31-and-conflicts9.md` §2 |
| v223eval 176 / adv40 / e224 / adv35 | v2.2.3·v2.2.4 시점 기대 | 실패 3/1/1/0 — 기대 충돌 9 참조 |
| 골든 14·63, 하네스 116, 전체 `node --test` 1264 | 회귀 기준선 | 하네스 관측 변화 2건(CE-08, X06-REAL-20201014000275)은 v225 문서 부록 C에 기록 |

### 4.5 결론(이 작업의 판정 범위)

- 정확성 PASS 집계에서 분리해야 하는 "관측 후 확정 기대"는 **명시 4건 + 재판정 대기 2건(AC01·AC16)**이며, 32건은 기존 계약 문언 기반의 사후 독립 재판정(INDEPENDENT_RECONCILIATION)으로 분류했다.
- 이 분류는 **독립 업무 기대값을 새로 확정하는 것이 아니라** 기존 문언·관측 이력으로 유형만 태그한 것이다. 독립 기대 확정은 T3(Codex)·T5(외부 감사)의 몫이다.
