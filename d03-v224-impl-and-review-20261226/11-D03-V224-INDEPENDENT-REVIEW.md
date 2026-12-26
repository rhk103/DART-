# D-03 v2.2.4 독립 적대 재검수 보고서

- **작성일**: 2026-12-26 (Asia/Seoul)
- **검수자**: 구현 담당자(`🛠️-d-03-v2-2-4-격리-보완-구현`)와 분리된 독립 적대 재검수(별도 컨텍스트 · 별도 격리 사본 · 별도 빌드)
- **검수 대상**:
  1. 참조 패키지 `downloads/d03-v224-external-reference-20261226/` (`D03-V224-EXTERNAL-REFERENCE v1.0-RC1`, 원문 `attachments/2026-12-26/Pasted text-86b0f9129a644b85b0ffa99d9ead6223.txt` 3,843줄)
  2. v2.2.4 격리 구현 `downloads/dart-main-d03-v224-impl-20261226/` (`MANIFEST.md` 500레코드 · dist `7469136d…a734f52`)
- **승인 근거**: 사용자 정식 승인 `#169004` (2026-12-26 16:12:38 KST) · 본 검수 브리프 `handoffs/🔍-d-03-v2-2-4-독립-적대-재검수/plan.md`
- **불변 기준선(내가 직접 재계산)**:
  - v2.2.3 `downloads/dart-main-d03-v223-impl-20261226/` — `MANIFEST.md` **524/524**, 동결 dist `b4cd459b…b3d4f`
  - `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` (untracked `BLOCKED.md`·`reports/` 만 — 착수 전과 동일)
  - `harness-v41/results/EXPECTATIONS.v41.json` `418df5a7…0a563` · `dart/tests/fixtures/parse/expectations.json` `b7e1c4ba…ac424` · `structured-snapshot.json` `a297d768…a0ba8`
- **임시 작업 폴더**: `/workspace/.tmp/d03_v224_indrev/` — 브리프에 따라 핵심 명령·수치·증거를 `tests/indrev-v224-adv/` 에 영구 보존한 뒤 **삭제 완료**(§12). 영구 보존 폴더: `downloads/dart-main-d03-v224-impl-20261226/tests/indrev-v224-adv/`.

---

## 0. 판정

> ## **CONDITIONAL PASS**
>
> - **BLOCKER: 0건** — v2.2.4 `MANIFEST.md` **500/500** 일치, `v223-to-v224.diff` 재적용 바이트 일치(6 src 파일 +397/−89 · `patched/test` v2.2.3 과 바이트 동일), v2.2.3 524/524 · `/workspace/dart` HEAD · 기대 해시 3종 불변,
>   참조 패키지 SHA256SUMS 14/14 · 파일 11개 첨부 펜스와 토씨 동일 · 내 복사본 `tsc` exit 0 · **44/44 PASS** · 120건 대조 **mismatch 0**,
>   v2.2.4 독립 빌드 dist `7469136d…a734f52` 재현 · v2.2.3 `b4cd459b…b3d4f` 재현 · `tsc` 2판본 exit 0(0바이트) · esbuild exit 0,
>   하드코딩 코드줄 0 · 공개 export 75개 동일 · E224 40건 **39P/1F**(v2.2.3 26P/14F) · 강화 176건 **167P/3F/5관측/0무효** · 독립 적대 40건 **39P/1F**(6 FAIL 해소 · 1 신규 FAIL) · 제품 회귀 115건 **112P/3F** · 전체 `node --test` **1264/1206/56/2**(실패 집합 차집합 0) · 골든 14건 14/14 · 실공시 63건 스냅샷 불일치 **8필드(v2.2.3 과 동일 목록)** · 33코호트 **`408fd34a…` 바이트 동일(0필드 변화)** · 116행 하네스 **`evidenceValid:true` · 구현 보고와 행 0 diff** · 변이 10종 **6/10 검출** 재현 —
>   구현 보고의 모든 수치와 1:1 일치했다. 결함이 실제로 고쳐진 방향(fail→pass 20건, M01~M03·IND223-18·22·23 등)도 내 반례로 확인했다.
> - **MAJOR: 6건** — 요지:
>   1. **REV224-M01 (신규 회귀)** `correctionFundingLabel` 의 `권면` 대안이 `권면총액` 접두만 먹어, 정정 후 셀 `권면총액 : 2,000,000,000원` 같은 **라벨+금액 서식**에서 금액 판독이 실패한다 — v2.2.3 은 2B 적용, **v2.2.4 는 정정 전 1.5B 유지**(`IND224-05`). E224 는 이 ② 라우트를 전혀 시험하지 않는다.
>   2. **REV224-M02 (신규 코드 결함)** `scopeOffsetOfHtmlIndex` 의 `mainDoc.lastIndexOf("<TR", …)` 가 **대소문자 구분** — 소문자 `<tr>/<td>` 정정표는 위치가 offset 0 으로 떨어져 표지 USD 선언에 결합, 2T → **3,019,800,000,000,000 (×1,509.9)**(`IND224-04`). 새 좌표 변환의 결함(v2.2.3 도 같은 값 — 회귀는 아님).
>   3. **REV224-M03 (P08 미구현)** `documentText.includes(unit.toLocaleString("en-US"))` **숫자 부분 문자열** 판정이 남아 있다 — 표지 단가 10,000 이 본문 `110,000` 안 부분 문자열로만 있어도 표지 금액으로 교체(10B→20B, `IND224-33`). 참조 §03 P08 이 명시한 `숫자 부분 문자열 포함 여부를 단독 원천 근거로 사용하지 않기` 미이행.
>   4. **REV224-M04 (P05/P07 미구현 · E224-P02 FAIL)** ACODE `STK_CNT` 자동 채택 우회 차단 미구현 — E224-P02 FAIL(`conv 5,000 · shares 2,000,000`). 승인 범위 §06 T4 명세를 아직 통과하지 못한다.
>   5. **REV224-M05 (P06 미구현 잔여)** 라벨-값 표 `제3자배정 대상자 | 가상투자조합` 경로는 **전체 배정 입증 없이** 단독 대상자에게 조달금액 1B 를 부여한다(`IND224-29`, R06 가드 우회 — v2.2.3·v2.2.4 동일).
>   6. **REV224-M06 (승인 범위 미완)** P06(2단계 분리)·P07(Decision 우선 소비)·P09 전면 미구현 + P02·P05·P08 잔여 + `REV223-M01~M03·m01~m06·EXT-V223-01~33` 1:1 대조표 미완성. 구현자가 "부분 완료"를 정직하게 밝혔으나 `#169004` 의 "v2.2.4 격리 구현" 완료로 볼 수 없다 — 범위 축소 승인 또는 잔여 구현이 필요하다.
> - **MINOR: 8건** (§10):
>   ① **REV224-m01** 복제표 판별이 문서 전체의 동일 `<TABLE>` 블록 반복만 봐, **무관한 동일 표 2개**만으로도 정정 보강(대상자 합)이 차단돼 정정 후 금액 2B 가 1B 로 남는다(`IND224-14`, v2.2.3 PASS→v2.2.4 FAIL 엣지) ·
>   ② **REV224-m02** P08 TermLink 유일성 판정이 **절 단위가 아니라 두 값 사이 구간(span)** 국소 — 같은 절에 가액이 둘인데 산술 일치 가액만 이어 붙인다(`IND224-31`, 불변조건 9 부분 미흡, v2.2.3 과 동일) ·
>   ③ **REV224-m03** 대상자 셀 단일 토큰 판정 부작용 — `1,000,000,000원 (1)` 의 숫자 괄호 주석을 걷어내지 못해 **금액·주식수 null**(`IND224-28`; v2.2.3 은 접합 1,000,000,100 — 둘 다 오류, v2.2.4 는 안전한 null 로 개선됐으나 정상정보 손실) ·
>   ④ **REV224-m04** 정정 셀 소유권이 **물리 절**을 따른다 — 정정표가 DR(타 사건) 절 안이면 표지 USD 선언도 비결합(KRW, `IND224-03`). 보수적이라 금액 오염은 없으나 참조 §03 P01-5 "정정 대상 사건은 정정표 대상 필드로 결정" 미완(정정 대상 사건 ID 부여 미구현) ·
>   ⑤ **REV224-m05** `V223-34·IND223-25·#102` 의 같은 회차 두 행을 null(경합)로 바꾼 것은 §06 B05 대로 옳지만, 문서 자신의 사채 조건표가 전환가액 10,000 을 명시하는데도 그 행을 전환 조건으로 택하지 않는다(조건표 대조 선택 규칙 없음 — 정상 정보 손실 가능성) ·
>   ⑥ **REV224-m06** E224 픽스처 미분기 4종(M1·M5·M9·M10) — 가드는 내 강화 픽스처 4종에서 **정상 작동(변이 검출)** 을 확인했으나 E224 픽스처가 분기를 못 타 검출력이 비어 있다 ·
>   ⑦ **REV224-m07** 참조 구현 자체의 경계 결함 — `selectDetailedRound(owner, null, [상세 후보])` 이 상위 회차 증명 없이 **resolved**(R1); foreign-principal 통화 미증명을 `conflict`("foreign-unit-conflict")로 분류(R3, 미확정이 타당); OQ-03 이미 환산 금액의 참고 외화 정보를 버림(제품 F10 은 보존 — 참조와 제품 불일치) ·
>   ⑧ **REV224-m08** 보고 문서 정합: `04` §2 P08 잔여에 부분 문자열 외에 **좌표 대소문자·라벨 정규식(M02·M01)** 결함이 빠져 있고(신규 발견), `02` §2 추적 ID 1:1 대조표는 미완(구현자 명시).
> - **INFO: 12건** (§10).
> - **기존 기대 계약 재심 충돌 6건 판정(§6)**: **전부 "v2.2.4 변경이 업무상 올바른 교정, 기존 기대가 틀림"** —
>   `V223-46·47`·`d03-v223 #114·#115` 은 원문 표의 명시 납입금액 **99,000,000,000** 을 v2.2.3 이 단가 재계산(990,000,000)으로 덮은 **금액 오염**이었고 v2.2.4 가 원문을 보존한다(기대 정정 승인 권고);
>   `V223-34`·`IND223-25`·`#102` 는 같은 회차 두 행의 **마지막 행 자동 채택**을 기대했으나 §06 B05("마지막값 자동채택 금지")·참조 `resolveTerms`(쌍 2개 → conflict) 계약상 v2.2.4 의 null(경합)이 맞다(기대 정정 승인 + 조건표 대조 선택 규칙은 후속 — m05).
> - **잔여 위험 4건 판정(§7)**: ① 같은 회차 다중 행 null — 계약 부합·실측 0변화(조건표 대조 선택 규칙 권고) ② 표지 교체 FX 일괄 해제 — **계약 부합·허용**(원천이 바뀌면 종속 속성 해제; 실측 0변화) ③ 복제표 휴리스틱 — **엣지 회귀 재현(m01)** ④ 단일 토큰 판정 부작용 — **재현(m03, 안전한 null)**.
> - **변이 미검출 4종(§8)**: 구현자 스크립트 10종 재실행 6/10 검출(보고 일치). 내 강화 픽스처(`IND224-01`·`30`·`19`·`32` 문서)로 M1·M5·M9·M10 **4종 모두 검출 확인** — 가드는 작동하며 문제는 E224 픽스처 공백이다.
> - **신규 독립 적대 반례 35건**(`tests/indrev-v224-adv/`): v2.2.4 **28 PASS / 7 FAIL / 0 invalid** · v2.2.3 **10 PASS / 25 FAIL / 0 invalid**.
>   전이: fail→pass **20** · pass→fail **2**(M01 회귀 `IND224-05` · 복제표 엣지 `IND224-14`) · fail→fail **5**(04·28·29·31·33) · pass→pass **8**.
> - **조건**: MAJOR 6건 중 **M01(정정 라벨 회귀)·M02(좌표 대소문자)·M03(문자열 부분 근거)** 을 해소하고, **P05/P06/P07/P09 미구현**에 대해 남은 구현을 완료하거나 사용자 범위 축소 승인을 받은 뒤 `#169004` 완료로 볼 수 있다. 기대 재심 6건은 (a) 기존 기대 정정 승인만 별도 결정하면 된다(제품 되돌림 불필요).
> - **판정 원칙 구분**: 실문서 경로 확인은 33코호트·실공시 63건·116행 하네스의 내 직접 재실행(변화 0)으로, 적대 반례는 내가 작성한 합성 입력 35건으로 확인한 것을 분리해 적었다.

---

## 1. 검수 방법과 격리

- 기존 v2.2.4 산출물은 **읽기 전용**으로만 사용했고, v2.2.4 폴더에는 신규 파일(`11-D03-V224-INDEPENDENT-REVIEW.md`, `FINAL-MANIFEST-V224.md`, `tests/indrev-v224-adv/**`)만 썼다. 작업 후 기존 `MANIFEST.md` 재검증 **500/500 일치**(§2 · §12).
- 격리 사본 `/workspace/.tmp/d03_v224_indrev/`: `/workspace/dart`(`.git`·`node_modules`·`reports`·`exports` 제외 복사, `node_modules` 심볼릭 링크)에 v2.2.4 와 v2.2.3 `patched/src`·`patched/test` 를 각각 덮어쓰고(`dart`=v2.2.4, `dart-v223`=v2.2.3) **내가 직접** `npx tsc -p tsconfig.json --noEmit`(2판본 exit 0, 0바이트) · `node ./build.mjs`(exit 0) 실행.
  - 내 빌드 dist: v2.2.4 `7469136d3d00d0d50abc47a798199fda52b64b23addb216d2c96ced33a734f52` · v2.2.3 `b4cd459b8579b59d8654e930444022b39a5c1a6763c26fa63b6588cc2dfb3d4f` — 보고·`MANIFEST.md`·동결값과 모두 일치.
- 참조 패키지는 원본 폴더에서 실행하지 않고 복사(`.tmp/.../ref`)해 `tsc`·`node --test`·`compare-indrev.mjs` 를 실행했다.
- 하네스 `harness-v41` 도 통째 복사해 실행했고 `EXPECTATIONS.v41.json` 은 원본 경로를 읽기 전용으로 전달(실행 전후 sha `418df5a7…` 동일).
- 변이 시험은 **원본 폴더를 건드리지 않고** 내 임시 사본(`dart-mut`, `mutimpl`)에서만 변이·빌드·복구했다. 구현자 스크립트는 원본 `patched/src` 를 직접 변이하므로 그대로 실행하지 않고 사본(`mutimpl/patched`)에만 돌렸다.
- 실행 환경: Node v22.14.0(`/workspace/.tools/node22/bin`), TypeScript 5.9.3, 로컬 PostgreSQL 없음(운영 DB 미접속).
- 금지 경계: `/workspace/dart` 수정·커밋·푸시 0, 운영 DB·외부 공시 수집·GitHub 쓰기·배포 0.

---

## 2. 무결성·불변 대조 (전부 직접 계산 · `tests/indrev-v224-adv/results/integrity-indrev.json`)

| # | 대조 항목 | 결과 |
|---|---|---|
| 2-1 | v2.2.4 `MANIFEST.md` 전수 sha256·크기 | **500/500 일치, bad 0, missing 0** |
| 2-2 | v2.2.3 `MANIFEST.md` 전수 sha256·크기 | **524/524 일치, bad 0, missing 0** |
| 2-3 | 참조 패키지 `SHA256SUMS.txt` 14행 | **14/14 일치** |
| 2-4 | 참조 파일 11개(ts·mjs·json) ↔ 첨부 문서 코드 펜스 원문 | **11/11 토씨 동일**(python 펜스 슬라이스 대조) |
| 2-5 | v2.2.3 `patched/` 사본 + `diffs/v223-to-v224.diff` `git apply` | `--check` OK · 적용 후 v2.2.4 `patched/src`·`patched/test` 와 **바이트 일치**(`diff -rq` exit 0). `--stat` = 6 files changed, +397/−89 |
| 2-6 | `/workspace/dart` HEAD · `git status --short` | `2d06f5234018261301610ca72474a69fda299223` · `?? BLOCKED.md` / `?? reports/` 만(불변) |
| 2-7 | 기대 해시 3종 | `EXPECTATIONS.v41` `418df5a7…0a563` · `expectations.json` `b7e1c4ba…ac424` · `structured-snapshot.json` `a297d768…a0ba8` — 불변 |
| 2-8 | 하드코딩 전수 스캔(추가 diff 줄) | src 추가 397줄(비주석 코드 306줄): 14자리 접수번호 0 · 회사명 0 · 큰 금액 리터럴 0 · 날짜 리터럴 0 · 시험 ID(E224/IND223…) 0. 시험 diff 추가 492줄: 14자리 0 · 회사명 0 |
| 2-9 | 변경 범위·공개 표면 | 소스 6파일 전부 `dart-bot/parse/` · `patched/test` v2.2.3 과 바이트 동일 · dist export **75개 동일**(v2.2.3 = v2.2.4) · `capital-actions.ts`·`dart-client.ts`·`structured-assemble.ts`·`structured-fields/recipients.ts` 변경 0 |
| 2-10 | 빌드 산출물 | 내 격리 빌드 2판본 dist sha256 보고값과 **모두 일치**, `tsc` exit 0(0바이트) · build exit 0 |

---

## 3. 참조 패키지 독립 검증

### 3-1. `tsc` · 44시험 · 120건 대조 (내 복사본에서 직접 실행)

| 항목 | 결과 | 증거 |
|---|---|---|
| `tsc -p tsconfig.json` | **exit 0, 진단 0바이트** | `results/tsc-ref.log` |
| `node --test build/tests/reference.test.js` | **44/44 PASS, 0 fail** | `results/ref-test.log` |
| `node tests/compare-indrev.mjs <v2.2.3 indrev-v223-adv>` | **exit 0 · mismatches 0** · v221 **14P/26F** · v222 **19P/21F** · v223 **34P/6F** · invalid 0 | `results/ref-compare120.json` |
| 지문 | cases `5b04f468…` · evaluator `f125a2f9…` · v221 `8071188d…` · v222 `3863b002…` · v223 `d27b26b5…` | 동 파일 |
| 전이 | fail→fail→pass 13 · pass→fail→pass 3 · fail→fail→fail 4 · fail→pass→fail 1 · pass→pass→pass 10 · fail→pass→pass 8 · pass→fail→fail 1 | 동 파일 |

보고(`01-REF-VERIFY.md`)와 1:1 일치. 구현 보고의 "참조 코드 오류 수정 0" 판단에 동의한다(아래 경계 관찰은 제품 이식 시 유의 사항이지 계약시험 오류는 아니다).

### 3-2. 참조 구현 자체 적대 점검 (7모듈 정독 + 프로브 15종 — `results/ref-probe-results.txt`)

| # | 프로브 | 관측 | 판정 |
|---|---|---|---|
| R1 | `selectDetailedRound(owner, confirmedMain=null, [316-1])` | **resolved**(상위 회차 증명 없음) | 참조 경계 결함(m07): 상위 회차가 미확정일 때 단일 상세 후보를 확정한다. 참조 불변조건 5 취지상 `undetermined` 가 타당 |
| R1b | `confirmedMain=317`, 후보 `316-1` | excluded("foreign-round") | 정상 |
| R2 | 상위 회차만 있는 후보(detail null) | absent("no-detail-round") | 정상 |
| R3 | foreign-principal + 통화 선언 없음 | **conflict**("foreign-unit-conflict") | 상태 의미 부정확(m07): 증거 부재는 `undetermined`, 경합은 `conflict` |
| R4 | domestic + unit null | conflict("domestic-unit-conflict") | 동일 취지 |
| R5 | already-converted KRW + 적용 USD fx | resolved KRW(환율·외화원금 null) | OQ-03 참고 외화 정보를 버림 — 제품 F10(USD 1509.9 외화 1.5B 보존)과 **불일치**(m07). 문서에 명시된 "별도 계약" 처리 |
| R6 | 적용 fx 후보가 비물질·비적격 | 무시하고 resolved | `material` 게이트로 허용 |
| R7/R8 | `same-row` TermLink — tableId·row 메타 있음/없음 | resolved / undetermined("unproven-bond-term-link") | 정상(같은 행 입증 요구) |
| R9 | relation `explicit-correction` (행 메타 없음) | resolved | 설계상 explicit-correction 은 행 메타 면제 — 어댑터가 실제 정정 관계를 보증해야 함(§11 한계 그대로) |
| R10 | declared 1,000,000,001 vs 계산 1,000,000,000 (1원 차) | conflict | 엄격 — 반올림 1원 차도 경합. 정책 확인 필요(INFO) |
| R11 | `independentRecipientSum` 독립 원천 2행 | resolved | 정상 |
| R12 | `project(excluded)` | `{action:"review", status:"excluded"}` | 부활 없음 |
| R13 | `readIntegerCell` `"0"`·`"(1,000)"`·`"원"`·`"1,000 원"` | value 0 / invalid / invalid / value 1000 | 정상 |
| R14 | `parseRound` `제317회`·`317-1회`·`0회`·`317-0`·`2026회` | 317 / 317-1 / null / null / null | 4자리 연도 배제 정상 |
| R15 | `compareRound(317, 317-1)` | `detail-unknown` | 상위·상세 구분 정상 |

- **참조 설계가 숨긴 실무 결함은 OQ-01~10 중**: OQ-01(원 라벨 vs USD 선언)은 `domestic-unit-conflict` 로 경합 처리(임의 결정 없음) ✓ · OQ-02(외화원금+환율 없음) `undetermined` ✓ · OQ-03 이미 환산된 금액 참고 외화 폐기(m07) · OQ-04/05/07/08/10 미결 유지 ✓ · OQ-09 단독 대상자는 `fullAllocationProven && soleRecipientProven` 둘 다 요구 ✓ · OQ-06(전환가 미정)은 `resolveTerms` `applicable=null` → undetermined 경로로 표현 가능 ✓.
- `CorrectionLink` 타입은 owner(문서·사건) 필드가 없어 링크 증거가 현재 문서의 것인지 검증할 수 없다 — 어댑터 책임(§11)으로 남는다(INFO).
- 정정 셀 HTML 좌표(P01)는 참조에 모델이 없다 — 참조의 `provenReplacement` 는 stage(before/after)와 id 만 요구하므로, 제품의 P01/P02 HTML 오프셋 기구는 제품 고유 위험이고 그 결함(M01·M02)은 §10 에 있다.
- 44시험은 전건 실질 단언이 있고 통과했다(무단언 통과 경로 없음). 다만 `selectDetailedRound(confirmedMain=null)`·foreign 통화 미증명 케이스는 44시험에 없다(R1·R3).

---

## 4. 전체 시험 독립 재실행 (내 격리 빌드 · 원본 폴더 무수정)

### 4-1. 2×2 교차검증 (v2.2.3/v2.2.4 × 기존 평가기/E224)

| 제품 | E224 통합 40건 | 기존 평가기 (강화 176 · 적대 40 · 제품 115 · 전체 node) |
|---|---|---|
| **v2.2.3** | **26P / 14F**(F02·F03·F04·F07·B03·B04·B05·B06·R01·R02·R06·R10·P02·P03) | 170P/0F/5관측/1지연 · 34P/6F · 115/115 · 1264/1206P/56F/2skip |
| **v2.2.4** | **39P / 1F**(**E224-P02**) | **167P/3F/5관측/0무효/1지연** · **39P/1F** · **112P/3F** · **1264/1206P/56F/2skip** |

- 176건 내역(v2.2.4): `v223` 52 → 47P/3F/2관측 · `enhanced222` 45 → 42P/0F/3관측 · `adv222` 41 → 40P + **1 deferred(IND222-41, 승인된 지연)** · `legacy38` 38/38. 실패 3건 = **V223-34·V223-46·V223-47**(전부 §6 기대 재심).
- 독립 적대 40건(v2.2.4): 39P/1F(`IND223-25`). 전이 v2.2.3→v2.2.4 **pass→pass 33 · fail→pass 6(05·06·08·18·22·23) · pass→fail 1(25)** — 구현 보고와 일치.

### 4-2. 기준선 회귀 (전부 내가 재실행)

| 영역 | v2.2.4 내 재실행 | 증거 |
|---|---|---|
| 제품 회귀시험 d03-v221/222/223 (115건) | **112 PASS / 3 FAIL** — #102(같은 회차 두 행 → null) · #114·#115(99B 보존 vs 구 기대 990M) | `results/product-115.log` |
| 전체 `NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs` | **1264 tests · 1206 pass · 56 fail · 2 skip** · 실패 56건 이름 집합 ↔ 구현자 로그 0 diff ↔ **v2.2.3 독립 검수 로그 0 diff** | `results/full-node-test-v224.log` |
| 골든 14건 `test/dart-golden.test.mjs` | **14/14 · diff 0** | `results/golden14.log` |
| 실공시 63건 `test/parse-golden-corpus.test.mjs` | 4 tests 중 3P/1F — 스냅샷 불일치 **정확히 8필드**(`20260513000874` recipientDetails·recipientTableRejected·subscribers·withdrawalReason, `20260323001726` withdrawalReason, `20261202000387`·`20261202000394` correctionTableItems, `20261202000349` withdrawalReason) = **v2.2.3 과 동일 목록** | `results/golden-corpus-v224.log` |
| 33코호트 독립 재파싱(내 v2.2.4 빌드) | `cohort33-v224-indrev.jsonl` sha **`408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5`** = 구현 `results/cohort33-v224-full.jsonl` **바이트 동일** = v2.2.3 독립 검수 산출과 동일 → **v2.2.3→v2.2.4 0필드 변화** | `results/cohort33-v224-indrev.jsonl` |
| 116행 하네스 `run-harness.mjs --run` | exit 0 · **116행** · `evidenceValid:true` · 내 실행 ↔ 구현 `results/harness-v224-run.json` **행 0 diff** · `EXPECTATIONS.v41.json` 실행 전후 sha 동일 | `results/harness-v224-run.json` |
| 원본 독립 38건(`indrev-v221-adv`) | **38/38** | `results/legacy38-on-v224.json` |
| 원본 적대 41건(`indrev-v222-adv`) | **40P/1F(IND222-41, 기존 지연)** | `results/adv41-on-v224.json` |
| 재구성 적대 30건(`adv30-reconstructed`) | **30/30** | `results/adv30-on-v224.json` |
| v2.2.2 강화 42+38(`enhanced222`) | exit 0 · **42/42, 0F, 관측 3** | `results/enhanced222-on-v224.json` |

---

## 5. 미구현 항목 영향도 분류 (`04-OPEN-CONTRACTS-AND-RISKS.md` §2 대조 · 브리프 항목 3)

| 단위 | 미구현 내용 | 영향도 | 근거·재현 |
|---|---|---|---|
| **P06** `recipients.ts` 2단계 전면 분리 | 원문 관측/업무 판정 분리, 대상자 합계 경합과 대상자 삭제 분리 | **MAJOR** | 선언·파생 출처 색인·전체 배정 입증은 부분 반영(R01·R06·R07·R10 PASS). 그러나 라벨-값 경로 단독 대상자 무조건 총액 부여 잔존(**IND224-29 FAIL**) · P1 삭제 가드(합계 1% 미만/3배 초과 → 대상자 비움)는 경합 기록 없이 삭제 |
| **P07** `structured-assemble.ts` Decision 우선 소비 | 제외 목록 부활 금지·파생 근거 기록·우선순위망 재설계 | **MAJOR** | E224-P02 FAIL(ACODE `STK_CNT` 자동 채택 — 아래 P05 행과 같은 경로) · 미착수 |
| **P09** `structured-state`·`form`·`correction`·`tables`·`document-attribution`·`dart-client` | 내부 판정·근거 전달 타입 확장, 셀 위치·토큰 원천 보존 | **MINOR** | 인프라 성격 — 직접 실패 시험 없음. P01/P02/P08 의 좌표·근거 전달 결함(M01·M02·m02)이 P09 미착수의 파급으로 보인다 |
| **P05** ACODE 우회 차단 | `E224-P02` — undetermined 이후 ACODE 우회 자동 채택 금지 · 독립 가격/수량 판정 전면 분리 | **MAJOR** | **E224-P02 FAIL**: expected "not automatic", got `{conv:5000, shares:2000000}`, `acode-not-blindly-adopted`. v2.2.3 동일 동작(회귀 아님). §06 T4 명세가 아직 통과하지 못한다 |
| **P02** 잔여 ① 대상자 합계 경합과 대상자 삭제 분리 | 합계가 조달금액과 크게 어긋나면 대상자 목록을 비운다(경합 기록 없음) | **MINOR** | `funding.ts` P1 가드 유지 — 보수적 삭제, 금액 오염 없음. 삭제 자체가 정상 정보 손실일 수 있어 경합 상태 기록이 필요 |
| **P02** 잔여 ② 타 역할 표지 보강 후보 제거 | 참조 P02 459–475 | **MINOR** | `pick` 보강(IND-09)에 foreignEvent 필터를 추가했으나 "타 역할 라벨"(예: 매출총액 vs 모집총액) 구분은 미구현 |
| **P01** 잔여 | 중첩 표·각주 참조 대상 별도 보존, 정정 대상 사건 ID 부여 | **MINOR** | 각주 확장 항목(`expanded:true`)은 정정 원천으로 쓰지 않음 — 각주형 정정 서식이면 정정을 적용하지 않는다(안전한 미적용). 정정 셀 소유권이 물리 절을 따름(**IND224-03**, m04) |
| **P08** 잔여 | 숫자 부분 문자열 포함 여부를 단독 원천 근거로 사용하지 않기 등 후처리 전면 | **MAJOR** | **IND224-33 FAIL**: `documentText.includes("10,000")` 가 본문 `110,000` 안에서 매치 → 표지 금액 교체로 조달금액 10B→20B. 참조 §03 P08 의 명시 요구가 미이행 |
| 추적표 | `REV223-M01~M03`·`m01~m06`·`EXT-V223-01~33` 항목별 1:1 대조 | **MINOR(문서)** | `02` §2 에서 구현자도 미완으로 명시. REV223-M01~M03 은 v2.2.4 에서 해소 확인(IND223-05·06·08·IND224-01·02·09·10), m01(IND223-18 해소)·m02(IND223-22·23 해소) 해소, m03~m06 은 엔지니어링/문서 사항으로 유지 |

> 요약: **P05·P06·P07·P08 잔여 = MAJOR 4건**(그중 2건은 새 재현 반례 M03·M05, 1건은 E224-P02 FAIL M04, 1건은 범위 미완 M06), P09·P02·P01 잔여·추적표 = MINOR. BLOCKER 급(무결성·승인 범위 초과·공개 계약 파괴)은 없다.

---

## 6. 기존 기대 계약 재심 충돌 6건 — 1:1 근거 판정

| 시험 | v2.2.3 기대 | v2.2.4 관측 | 문서 원문 사실 | 판정 |
|---|---|---|---|---|
| `V223-46` (강화) | recipient investmentAmount **990,000,000** | **99,000,000,000** | 표 `가상투자조합 \| 99,000,000 \| 99,000,000,000`(납입금액 99B 명시), 모집 총액 100B | **v2.2.4 옳음 — 기존 기대가 오염값.** v2.2.3 은 단가 재계산 휴리스틱(shares 99M × roundedUnit 10)으로 명시 99B 를 990M 으로 덮었다(REV223-m04 와 동일 사실). 기대 정정 승인 |
| `V223-47` (강화) | 990,000,000 | 99,000,000,000 | 46 의 행 순서 반전 — 같은 원문 금액 99B | **v2.2.4 옳음.** 기대 정정 승인 |
| `d03-v223` #114·#115 (제품) | 990,000,000 | 99,000,000,000 | 46·47 과 같은 서식 | **v2.2.4 옳음.** 기대 정정 승인(원문 표기 금액 보존 = EXT-V222-08 정신과 오히려 부합) |
| `V223-34` (강화) | conv 10,000 · shares 1,000,000 | conv null · shares null | 표 `제10회\|전환사채\|5,000\|2,000,000` 과 `제10회\|전환사채\|10,000\|1,000,000` 두 행(정정 전/후 표식 **없음**), 조건표는 전환가액 10,000 | **v2.2.4 옳음(계약) — 다만 정보 손실 가능성(m05).** §06 B05 "같은 회차의 다른 조건 두 행 → 마지막값 자동채택 금지", 참조 `resolveTerms` 쌍 2개 → conflict. 행 순서만 바꿔도 값이 갈리는(v2.2.3: 반전 시 5,000·2M) 기대는 계약 위반. 단 문서 조건표 전환가액 10,000 을 대조해 행을 고르는 규칙이 없어 null 로 끝난다 — 기대 정정 승인 + 후속 선택 규칙 권고 |
| `IND223-25` (독립 적대) | conv 10,000 · shares 1,000,000 | null · null | 34 와 같은 서식 | **v2.2.4 옳음** — 34 와 동일 판정 |
| `d03-v223` #102 (제품) | shares 1,000,000 | null | 34 와 같은 서식 | **v2.2.4 옳음** — 34 와 동일 판정 |

- **"정상 정보 손실/회귀"로 볼 항목은 없다.** 다만 34·25·102 의 경우 v2.2.4 가 경합(null)으로 안전하게 멈추나, 문서 자신의 조건표(전환가액 10,000)와 일치하는 행이 존재한다는 점에서 **선택 규칙 부재의 정보 손실**(m05)로 분류했다. 기존 기대값·시험 파일은 1바이트도 수정하지 않았다(무수정 확인).
- 구현자가 어느 쪽도 임의 결정하지 않은 것은 승인 범위 §4("원문과 기존 기대가 충돌하면 별도 정정 계약 제출")에 부합한다.

---

## 7. 잔여 위험 4건(+보강 2건) 판정

| 위험 | 내 판정 | 근거 |
|---|---|---|
| ① **같은 회차 다중 행 `shares null`** | **계약 부합 · 실측 0변화 · 허용(조건부)** | §06 B05·참조 `resolveTerms` 와 일치. 내 반례 IND224-16·17·18·19 로 null/경합 확인. 33코호트 바이트 동일(`408fd34a…`), 63건 골든 불일치 목록 동일 8필드, 116행 diff 0 → 표본 안 변화 0. 표본 밖 다중 행 문서는 미측정. **문서 조건표 대조 선택 규칙**을 후속으로 권고(m05) |
| ② **표지 금액 교체 시 FX 일괄 해제** | **계약 부합 · 허용** | 표지 `모집 또는 매출총액` 정규식은 숫자만 받는다(`USD 20,000,000` 표기는 미매치 → 교체 없음). 교체가 일어나면 채택 금액은 원화 표지 금액이므로 이전 원천의 USD·환율·외화원금은 그 금액의 근거가 아니다 — 참조 `projectFunding` 의 `stale-fx-attributes` 원칙과 같다. 내 반례 **IND224-32** 로 v2.2.3 의 stale USD(20B·USD·1509.9·외화 1.5B) → v2.2.4 KRW 해제 확인. "USD 공시 정상 정보 손실" 시나리오는 표지 금액과 본문 USD 금액이 정당하게 병존하는 서식에서만 성립하는데 그런 서식은 표지 금액이 KRW 총액이므로 FX 가 그 금액의 근거가 아니다. 실측 33·63·116 변화 0 |
| ③ **복제표 판별 휴리스틱** | **결함 재현(MINOR m01)** | 문자열 동일 `<TABLE>` 블록 반복만 본다(공백 제거, 40자 초과). **긍정(참 양성)** E224-R09(복제 대상자 표) 차단 ✓. **부정(거짓 음성)**: 무관한 동일 표 2개만으로 대상자 합 보강이 차단돼 정정 2B 가 1B 로 남는다(**IND224-14 FAIL**, v2.2.3 PASS). 미묘한 복제(주석 차이)는 못 잡는다. 문서 전역 판별을 표 귀속(대상자·자금사용 표) 단위로 좁혀야 |
| ④ **단일 토큰 판정 부작용** | **개선 확인 · 잔여 재현(MINOR m03)** | `1,000,000,000 (10억)` → v2.2.3 접합 100,000,000,010 → v2.2.4 **1,000,000,000 정상**(개선). `(주1)`·`(100%)` → 정상(IND224-27). 그러나 `1,000,000,000원 (1)`(숫자만 있는 괄호 주석) → **null**(IND224-28; v2.2.3 접합 1,000,000,100). 접합은 막았으나 정상정보 손실. 숫자만 있는 괄호 주석(`(1)`·`(2)`)은 주석으로 배제하고 단일 값으로 읽을지 정책 확정 필요 |
| ⑤ (추가) **P08 TermLink 구간 국소 유일성** | **잔여 재현(MINOR m02)** | 코드 주석은 "그 절의 가액·주식수 후보가 각각 하나로 유일할 때만"이라 하나 구현은 두 값 사이 span 만 본다. 같은 절 가액 2개(10,000·5,000) + 주식수 1개(4M), 조달 20B → 5,000×4M 채택(**IND224-31 FAIL**). 불변조건 9 "가격과 수량의 산술 일치만으로 연결을 입증하지 않는다"의 부분 미흡(v2.2.3 과 동일 동작) |
| ⑥ (추가) **정정 셀 소유권 = 물리 절** | **보수적 · OQ 잔존(MINOR m04)** | 정정표가 DR(foreignEvent) 절 안이면 표지 preamble USD 선언도 비결합 → KRW(**IND224-03**). 금액 오염 없음(2T KRW). 참조 §03 P01-5 의 "정정 대상 사건은 정정표 대상 필드로 결정" 미완. 표지 USD 호스트 공시의 정정이 DR 절 표에 실린 서식에서는 정상 환산이 사라질 수 있다 |

---

## 8. 변이 미검출 4종(M1·M5·M9·M10) 독립 검증

- 구현자 스크립트(`tests/v224-mutation/mutation-check.mjs`)를 **내 사본**(`mutimpl/patched` + 내 `build.sh`)에서 그대로 재실행: **6/10 검출**(M2·M3·M4·M6·M7·M8 — 보고와 일치), **4종 MISSED**(M1·M5·M9·M10), 복구 dist `7469136d…` 일치, 원본 `funding.ts` sha 불변(`d9c33b11…`). 증거: `results/mutation-result-implementer-script-in-my-copy.json`·`mutation-run-my-copy.log`.
- 같은 4개 변이를 구현자와 동일한 find/replace 문자열로 내 사본(`dart-mut`)에 주입·빌드·실행(원본 무수정, 복구 dist `7469136d…` 일치). 증거: `results/mutation-recheck-indrev.json`.

| 변이 | 구현 E224 픽스처(미검출 원인) | 내 독립 강화 픽스처 | 원본(v2.2.4) | 변이 빌드 | 판정 |
|---|---|---|---|---|---|
| **M1** 첫 동일 금액 위치 재검색 | F01~F03 은 같은 금액이 **DR(foreignEvent) 절**에만 있어, 재검색해도 foreignEvent 비결합 가드가 먼저 막아 위치 무관 KRW | **IND224-01 문서**: 같은 금액 2T 가 앞선 **호스트 USD 절**의 `참고금액` 로 있고 정정표는 뒤의 별도 절 | 2,000,000,000,000 KRW | **3,019,800,000,000,000 USD·1509.9·외화 2T** | **검출** — 가드 작동 |
| **M5** 가격×수량 교차 조합 복구 | E224-B06 은 비전환 공모사채(`convertibleBondRights=false`)라 `bondTermsApplicable=false` 로 조기 반환 — 루프 도달 전 차단 | **IND224-30 문서**: 전환사채 신고서, 1절 5,000×1M·2절 10,000×4M, 조달 20B(교차 5,000×4M=20B) | shares null | **shares 4,000,000** (conv 5,000) | **검출** — 가드 작동 |
| **M9** 상세 회차 단일 후보 자동 채택 | E224-B01 은 `keys` 가 비거나(상세 후보 미형성) 상위 회차와 같은 후보만 있어 `keys.length===1` 분기 미진입 | **IND224-19 문서**: ACODE 317 + 본문 첫 상세 후보 `제316-1회` + 표 제317-1회/317-2회 두 행(둘 다 산술 일치) | conv null·shares null | **conv 10,000·shares 1,000,000** (변이가 316-1 을 상세로 채택 → detail 1 → 317-1 만 적격) | **검출** — 가드 작동 |
| **M10** 표지 금액만 교체·FX 잔류 | E224-F09 는 조달금액이 이미 표지 금액(20B)이라 `previousFunding === coverFunding` — 교체 분기 미진입 | **IND224-32 문서**: `회차 : 10` + 표지 모집총액 20B(주식 2M·단가 10,000) + 본문 USD 1.5B×1509.9, 권면총액 1.5B | 20B KRW·null·null | **20B USD·1509.9·외화 1.5B** | **검출** — 가드 작동 |

- 결론: **4종 모두 제품 가드는 존재·작동한다.** 미검출은 E224 픽스처가 해당 분기를 타지 않은 공백이다(M06/m06). E224 픽스처 4건에 위 입력을 보강할 것을 권고한다.

---

## 9. 신규 독립 적대 반례 35건 (`tests/indrev-v224-adv/`)

- 파일: `adv-v224-cases.mjs`(35건) · `adv-v224-evaluate.mjs` · `run-adv-v224.mjs` · `results/adv-indrev-v224.json` · `adv-indrev-v223.json` · `transitions-v223-v224-indrev.json`.
- 집계: **v2.2.4 28 PASS / 7 FAIL / 0 invalid** · **v2.2.3 10 PASS / 25 FAIL / 0 invalid**.
- 전이(v2.2.3→v2.2.4): **fail→pass 20**(01·02·03·07·08·09·10·11·15·16·17·18·19·22·23·24·25·27·30·32) · **pass→fail 2**(05 M01 회귀 · 14 복제표 엣지) · **fail→fail 5**(04·28·29·31·33) · **pass→pass 8**(06·12·13·20·21·26·34·35).

### v2.2.4 실패 7건(기대 대비) — 전부 §10 발견으로 연결

| ID | 관측 | 연결 |
|---|---|---|
| IND224-04 | funding 3,019,800,000,000,000 USD·1509.9·외화 2T (기대 2T KRW) | **MAJOR M02** |
| IND224-05 | funding 1,500,000,000 (기대 2,000,000,000) — v2.2.3 은 PASS | **MAJOR M01** |
| IND224-14 | a.funding 1,000,000,000 · b.funding 2,000,000,000 (기대 둘 다 2B) — v2.2.3 PASS | MINOR m01 |
| IND224-28 | recipients amount·shares null (기대 1B·1,000,000) | MINOR m03 |
| IND224-29 | 단독 대상자 amount 1,000,000,000 (기대 null) | MAJOR M05 |
| IND224-31 | conv 5,000·shares 4,000,000 (기대 shares null) | MINOR m02 |
| IND224-33 | funding 20,000,000,000 (기대 본문 10B 유지) | MAJOR M03 |

### 주요 통과 사례(계약 교정 실증) — 전체 표는 `tests/indrev-v224-adv/README.md`

- L1: `IND224-01`(정정 호스트 USD 중복 → 2T KRW) · `02`(DR 절 정정표 자체 선언 비결합) · `07`(정정 후보 경합 → 미교체) · `08`(동일 금액 정정 재판정) · `09`·`10`·`11`(DR 표제·보강자·전용 후보)
- L2: `15`(문서 회차 미상 12,000) · `16`·`17`(회차 없는 두 행 순서 무관 null) · `18`(같은 회차 두 조건 → null) · `19`(단일 상세 316-1 상위 대조)
- L3: `22`·`23`(명시 99B 보존) · `24`·`25`(부분 배정 단독 총액 금지) · `26`(전체 배정 양성) · `27`(주석 셀 비접합)
- L4: `30`(전환사채 교차 조합 차단) · `32`(표지 교체 FX 해제) · `34`·`35`(주식 신고서 과거 사채 제거·비전환 비적용)

---

## 10. 발견 사항 (재현 입력 → 실제 → 기대 → 위치)

### BLOCKER — 없음

### MAJOR

#### REV224-M01 · P02 정정 금액 라벨 제거가 `권면` 조기 매치로 실패 — v2.2.3 이 적용하던 정정을 v2.2.4 가 버린다 (신규 회귀)
- **위치**: `patched/src/dart-bot/parse/structured-fields/funding.ts:828` `correctionFundingLabel = /권면|발행\s*금액|모집\s*또는\s*매출\s*총액|모집\s*(?:총액|금액)|조달\s*금액/` · `:843-846` `new RegExp("^.*?(?:" + correctionFundingLabel.source + ")\\s*[:：|]?\\s*", "u")`.
- **입력/실제**: **IND224-05** — 정정 행 `사채의 권면총액 | 금액 변경 | 1,500,000,000 | 권면총액 : 2,000,000,000원` + 본문 권면총액 1.5B + 목적 합계 2B.
  → v2.2.4 `fundingAmount 1,500,000,000` (정정 미적용) · v2.2.3 `2,000,000,000`.
- **기대**: `2,000,000,000` — 원문 정정 후 금액이 2B 이고 목적 합계도 2B.
- **원인**: 정규식 `^.*?(?:권면|…)` 의 비탐욕 `.*?` 가 `사채의 ` 만 먹고 대안 `권면` 이 `권면총액` 의 접두에서 매치 → 남은 `총액 : 2,000,000,000원` 이 `parseCorrectionAmountText` (`^정수(,원)?$`) 에서 실패. `발행금액`·`조달금액`·`모집총액`·`모집 또는 매출총액` 대안은 전체 라벨을 먹어 성공한다(`IND224-06` PASS — 대조군). E224 40건에는 정정 후 셀에 라벨이 들어간 `②` 라우트 사례가 **0건** — 공백.
- **수정 방향**: 대안을 `권면\s*(?:총액)?` 처럼 길게 잡거나, 라벨 제거 후 남은 문자열이 금액 패턴일 때만 성공하도록 반복 탐색(backtracking) — 예: `^(?:.*?(?:권면\s*총액|발행\s*금액|모집\s*또는\s*매출\s*총액|모집\s*총액|모집\s*금액|조달\s*금액))\s*[:：|]?\s*`. E224 에 `권면총액 : X` 셀 반례 추가.

#### REV224-M02 · 정정 셀 HTML→텍스트 좌표 변환이 태그 대소문자에 의존 — 소문자 `<tr>` 정정표가 offset 0 으로 떨어져 표지 USD 로 1509.9배 환산
- **위치**: `funding.ts:806-813` `scopeOffsetOfHtmlIndex` — `const trStart = Math.max(0, mainDoc.lastIndexOf("<TR", index));`(대소문자 구분) · ACODE 원금 경로(`:640-646`)에도 같은 패턴(기존).
- **입력/실제**: **IND224-04** — 표지 `통화 : USD : US Dollar` + `기준환율등 1,509.90`, `2. 증권예탁증권(DR) 발행` 절 안 **소문자 `<tr>/<td>`** 정정표 `사채의 권면총액 | … | 2,000,000,000,000`, 호스트 권면총액 1.5B, 목적 합계 2T.
  → v2.2.4 `fundingAmount 3,019,800,000,000,000`, `currency USD`, `exchangeRate 1509.9`, `foreignAmount 2,000,000,000,000`. 같은 서식의 **대문자 `<TR>/<TD>`** 판(`IND224-02`)은 2T KRW.
- **기대**: `2,000,000,000,000 · KRW · null · null` (정정 셀이 foreignEvent 절 안 → 통화 비결합).
- **원인**: `rawRowsOfTable` 는 `/i` 로 소문자 태그를 읽어 `afterRange.start` 는 맞게 얻지만, `scopeOffsetOfHtmlIndex` 의 `lastIndexOf("<TR", …)` 가 대소문자를 구분해 `-1` → `trStart 0` → `rawOffset 0` → 문서 첫 절(표지)로 귀속 → preamble USD 결합. v2.2.3 도 `indexOf` 첫 매치로 같은 3,019.8T — **회귀는 아니다**. 다만 P01 "원본 HTML 좌표" 의 새 구현이 같은 결함을 그대로 안고 있다.
- **수정 방향**: 대소문자 무시 탐색(`mainDoc.slice(0,index).toLowerCase().lastIndexOf("<tr")` 또는 `<TR\\b` 정규식 역탐색). ACODE 경로도 같은 헬퍼로 통일. E224-F02/F03 의 변형(소문자 태그) 반례 추가.

#### REV224-M03 · P08 미구현 — 숫자 부분 문자열(`documentText.includes`)이 표지 단가의 단독 원천 근거로 남아 조달금액을 2배로 교체한다
- **위치**: `structured-align.ts:399` `documentText.includes(unit.toLocaleString("en-US"))` (표지 금액 교체 분기)·`:429` (표지 주식수 분기).
- **입력/실제**: **IND224-33** — 증권신고서(채무증권), 표지 `모집 또는 매출 증권의 종류 및 수 : 기명식 보통주 2,000,000주` · `모집 또는 매출총액 : 20,000,000,000`(단가 10,000), 본문 권면총액 `10,000,000,000`, 본문에 `유통주식수는 110,000주이다.`(10,000 토큰 없음 — `110,000` 안 부분 문자열).
  → v2.2.4(·v2.2.3) `fundingAmount 20,000,000,000`, `newShares 2,000,000`, `issuePrice 10,000`.
- **기대**: 본문 10,000,000,000 유지(단가 10,000 의 독립 근거 없음 — 참조 §03 P08 `숫자 부분 문자열 포함 여부를 단독 원천 근거로 사용하지 않기`).
- **원인**: 토큰 경계 검사(`(?<![\d,])…(?![\d,])`, 같은 파일 다른 규칙 `hasNumberToken`·`numberTokenIndex` 는 사용 중) 없이 부분 문자열만 본다. `04` §2 에서 P08 잔여로 선언됐으나 승인 범위의 명시 요구다.
- **수정 방향**: `hasNumberToken(documentText, unit.toLocaleString("en-US"))` 로 교체하고, 같은 파일의 다른 `includes(...toLocaleString())` 근거도 전수 토큰 경계로 통일.

#### REV224-M04 · P05/P07 미구현 — ACODE `STK_CNT` 자동 채택 우회 차단이 없어 E224-P02 가 FAIL (필수 통합 반례 미통과)
- **위치**: `structured-fields/conversion.ts` ACODE 경로(§03 P05 "ACODE가 있다는 이유만으로 다른 업무 역할의 후보까지 우선 채택하지 않습니다") — 변경 없음.
- **입력/실제**: **E224-P02** — CB + 평문 전환가 5,000 + 미상환 표 제1회 3,000·제10회 5,000×2M + ACODE `STK_CNT 2000000`.
  → v2.2.4 `{conv: 5000, shares: 2000000}` (`acode-not-blindly-adopted` FAIL). v2.2.3 동일.
- **기대**: `shares !== 2,000,000 || conv !== 5,000` (역할 없는 ACODE 자동 채택 금지).
- **영향**: §06 T4 명세가 아직 통과하지 못한다(40건 중 유일 FAIL). 실측 33·63·116 변화 0.
- **수정 방향**: P05 잔여(독립 가격·수량 판정 + excluded 상태 유지)와 함께 P07 Decision 우선 소비로 흡수.

#### REV224-M05 · P06 미구현 잔여 — 라벨-값 단독 대상자 경로가 배정 입증 없이 조달금액 전액을 부여한다(R06 가드 우회)
- **위치**: `structured-readers.ts:1333-1352` — `recipients.length === 0` 일 때 `tableValueAfterLabel(document, /(?:제3자\s*배정\s*대상자|배정\s*대상자)…/)` 로 찾은 이름에 `investmentAmount: defaultAmount`, `investmentRatio: 100` 을 무조건 부여.
- **입력/실제**: **IND224-29** — 유상증자결정(1,000,000주×1,000원=1B, 모집 총액 1B) + `제3자배정 대상자 | 가상투자조합` 라벨-값 표만 존재.
  → v2.2.4(·v2.2.3) `recipients [{name 가상투자조합, investmentAmount 1,000,000,000}]`. 표 경로의 R06 가드(v2.2.4 가 `allocationCoversFunding` 으로 강화)를 우회한다.
- **기대**: `investmentAmount null` (전체 배정 입증 없음 — R06 정신).
- **수정 방향**: 이 경로에도 `allocationCoversFunding`(또는 전체 배정 입증) 조건을 걸 것. P06 2단계 분리로 함께 흡수.

#### REV224-M06 · 승인 범위 미완 — P06·P07·P09 전면 미구현 + P02·P05·P08 잔여 + 추적 ID 대조표 미완
- **근거**: `changed-files.txt`·`02` §2(구현자도 부분 완료로 명시) · §5 영향도 표.
- **판정**: 무결성·공개 계약 파괴는 없으나 승인 `#169004` "v2.2.4 격리 구현"을 **완료로 볼 수 없다.** 남은 구현을 완료하거나 사용자 범위 축소 승인을 받아야 한다.

### MINOR

- **REV224-m01** · `structured-fields/funding.ts:889-899` `duplicatedTableBlock`(문서 전체 동일 `<TABLE>` 블록 반복만 판정) — **IND224-14**: 무관한 동일 표(`회사의 개요` 표 2회)만 추가해도 대상자 합 보강이 0 이 되어 정정 후 2B 가 1B 로 남는다(v2.2.3 PASS→v2.2.4 FAIL). R09 참 양성은 유지. 표 귀속(대상자·자금사용 표) 단위 판별로 좁혀야 한다.
- **REV224-m02** · `structured-align.ts:447-460` — TermLink 같은 절 유일성 판정이 **span 국소**(`pricesInSpan.size===1 && sharesInSpan.size===1`) — 같은 절에 가액이 둘인데도 구간에 하나면 산술 일치 가액을 채택(**IND224-31**). 코드 주석("그 절의 … 각각 하나로 유일")과 구현 불일치. 절 경계(`betweenHasBoundary`)로 잘린 절 전체 후보 집합으로 검사해야 한다.
- **REV224-m03** · `structured-readers.ts:1045-1053` `numericCellValue` — 숫자만 있는 괄호 주석 `(1)` 을 걷어내지 못해 `1,000,000,000원 (1)` → null(**IND224-28**). v2.2.3 접합(1,000,000,100)보다 안전하나 정보 손실. `(1)`·`(2)` 형 주석 규칙 추가 필요.
- **REV224-m04** · 정정 셀 소유권 = 물리 절(`funding.ts:694` `eligibleDeclarations = originSection && !originSection.foreignEvent ? … : []`) — 정정표가 DR 절 안이면 표지 USD 선언도 비결합(**IND224-03**, KRW 2T — 보수적). 참조 §03 P01-5 "정정 대상 사건은 정정표 대상 필드로 결정" 미완.
- **REV224-m05** · `V223-34·IND223-25·#102` 같은 회차 두 행에서 문서 조건표(전환가액 10,000)와 일치하는 행을 택하는 규칙 부재 → null(정상 정보 손실 가능성). `lastConsistentBondRowTerms` 가 사채 조건표의 전환가액을 대조하는 보강 후보(계약 §06 에 없는 신규 규칙 — 별도 승인 대상).
- **REV224-m06** · E224 픽스처 미분기 4종(M1·M5·M9·M10) — §8 표. 제품 가드는 작동. E224 픽스처 4건 보강 권고.
- **REV224-m07** · 참조 구현 경계 결함 — `identity.ts:119-147` `selectDetailedRound` confirmedMain null 시 상세 후보 resolved(R1) · `funding.ts:57-68` foreign-principal 통화 미증명 → conflict("foreign-unit-conflict")(R3) · already-converted 에서 참고 외화 폐기(R5, 제품 F10 은 보존 — 불일치). 참조 구현 수정은 선택이나, 제품 이식 시 `FundingBundle` 의 `already-converted` 처리와 상태 분류를 계약에 맞게 확정할 것.
- **REV224-m08** · 문서 정합 — `04` §2 P08 잔여에 좌표 대소문자(M02)·라벨 정규식(M01) 결함 미기재(신규 발견이므로 당연), `02` §2 추적표 미완(명시됨).

### INFO

- **REV224-i01** 무결성: v2.2.4 MANIFEST 500/500 · v2.2.3 524/524 · 참조 SHA256SUMS 14/14 · diff 재적용 바이트 일치(+397/−89) · 불변 해시 4종 · `/workspace/dart` HEAD 불변.
- **REV224-i02** 참조: 파일 11개 원문 펜스 토씨 동일 · tsc exit 0 · 44/44 · 120 대조 mismatch 0 · 지문 5종 일치.
- **REV224-i03** 내 빌드 dist 2종 보고값 일치 · tsc 0바이트 · export 75개 동일 · 소스 6파일 외 변경 0 · `patched/test` 바이트 동일.
- **REV224-i04** E224 39P/1F(P02) · v2.2.3 26P/14F · 강화 176 167P/3F/5관측/0무효 · 독립 적대 40건 39P/1F(전이 33/6/1) · 제품 115 112P/3F · 전체 node 1264/1206/56/2(차집합 0) · 골든 14/14 · 63건 8필드 동일 · 33코호트 `408fd34a…` 바이트 동일 · 116행 하네스 행 0 diff.
- **REV224-i05** 원본 자산: legacy38 38/38 · adv41 40P/1F(IND222-41 지연) · adv30 30/30 · enhanced222 42P/0F/3관측.
- **REV224-i06** 변이: 구현자 스크립트 6/10 재현(내 사본) · 내 강화 픽스처로 M1·M5·M9·M10 4종 검출 · 복구 dist 2종 `7469136d…` 일치 · 원본 `patched/src` 불변.
- **REV224-i07** 신규 독립 적대 35건: v2.2.4 28P/7F · v2.2.3 10P/25F · 전이 fail→pass 20 · pass→fail 2 · fail→fail 5 · pass→pass 8.
- **REV224-i08** 충돌 6건: 전부 v2.2.4 옳음(§6). 기대 정정 승인만 남음(제품 되돌림 불필요). `V223-46/47·#114/#115` 기대 정정, `V223-34·IND223-25·#102` 기대 정정.
- **REV224-i09** 잔여 위험 4건 판정: ① 계약 부합(실측 0변화) ② 계약 부합·허용 ③ 엣지 회귀 재현 ④ 안전한 null 로 개선·잔여.
- **REV224-i10** "교정 실증" 방향 확인: IND223-05·06·08·18·22·23(6건) 및 내 반례 20건 fail→pass — v2.2.4 구조 교정이 실제로 결함 경로를 막는다.
- **REV224-i11** 구현자 문서의 수치는 내 재실행과 모두 일치(0건 불일치). `00`~`04` 자기 채점 금지 원칙 준수, 실패·미구현·미검출 변이를 숨기지 않았다.
- **REV224-i12** 금지 경계 준수: `/workspace/dart`·운영 DB·외부 수집·GitHub·배포 접촉 0. 내 임시 폴더 삭제 완료.

---

## 11. 권고 (판정 조건)

1. **REV224-M01 (필수)**: `correctionFundingLabel` 라벨 제거를 `권면\s*총액` 등 전체 라벨 매칭으로 고치고 `IND224-05` 를 E224 에 추가. `IND224-06`(대조군) 유지.
2. **REV224-M02 (필수)**: `scopeOffsetOfHtmlIndex`(및 ACODE 경로)의 `<TR` 탐색을 대소문자 무시로 통일. `IND224-04`·`02` 보존.
3. **REV224-M03 (필수)**: 표지 단가·주식수 존재 확인의 `documentText.includes(...)` 를 토큰 경계 검사로 교체(파일 내 다른 `includes(...toLocaleString())` 근거도 전수 점검). `IND224-33` 보존.
4. **REV224-M04**: P05 잔여·P07 과 함께 ACODE 우회 차단을 구현해 **E224-P02 를 통과**시킬 것. `E224-P02` 그대로 유지(기대 완화 금지).
5. **REV224-M05**: 라벨-값 단독 대상자 경로에 전체 배정 입증 조건 추가. `IND224-29` 보존. P06 2단계 분리 완료.
6. **REV224-M06**: P06·P07·P09 와 P02·P05·P08 잔여를 완료하거나, 사용자로부터 범위 축소(이번 회차 = P01·P02·P03·P04·P05 일부·P08 일부 + 참조 검증)를 명시 승인받아 `#169004` 상태를 정리. `REV223-M01~M03·m01~m06·EXT-V223-01~33` 1:1 대조표 작성.
7. **MINOR**: m01 복제표 판별을 표 귀속 단위로; m02 TermLink 절 단위 유일성; m03 `(1)` 주석 규칙; m04·m05·m07 정책 확정(정정 소유권, 조건표 대조 선택, 참조 already-converted 처리); m06 E224 픽스처 4건 보강(M1·M5·M9·M10).
8. **기대 재심 6건**: 사용자 결정은 (a) `V223-46/47·#114/#115` 기대 99B 로 정정, (b) `V223-34·IND223-25·#102` 기대를 null(경합)로 정정 — 제품 코드 되돌림은 불필요. 기대값은 기존 파일을 수정하지 말고 새 판본(v2.2.5 시험 파일) 또는 명시 승인 절차로.
9. 수정 후 내 재현 명령(§12 · `tests/indrev-v224-adv/README.md`)으로 전체 회귀·하네스·코호트·2×2 를 다시 돌려 회귀 0 과 신규 반례 통과를 확인할 것.

---

## 12. 증거 목록 · 임시 폴더 정리 · 최종 지문

### 영구 보존 — `downloads/dart-main-d03-v224-impl-20261226/tests/indrev-v224-adv/` (`SHA256SUMS.txt` 검증)

- `README.md` · `adv-v224-cases.mjs`(35건) · `adv-v224-evaluate.mjs` · `run-adv-v224.mjs` · `SHA256SUMS.txt`
- `results/adv-indrev-v224.json`·`.log` · `adv-indrev-v223.json`·`.log` · `transitions-v223-v224-indrev.json`
- `results/integrity-indrev.json` · `mutation-recheck-indrev.json` · `mutation-result-implementer-script-in-my-copy.json` · `mutation-run-my-copy.log` · `ref-probe-results.txt`
- `results/e224-on-v224.json`·`.log` · `e224-on-v223.json`·`.log` · `v223eval-on-v224.json`·`.log` · `product-115.log` · `full-node-test-v224.log` · `golden14.log` · `golden-corpus-v224.log` · `harness-v224-run.json` · `cohort33-v224-indrev.jsonl`
- `results/legacy38-on-v224.json` · `adv41-on-v224.json` · `adv30-on-v224.json` · `enhanced222-on-v224.json`
- `results/ref-compare120.json` · `ref-test.log` · `tsc-ref.log`

### 삭제한 임시 폴더 `/workspace/.tmp/d03_v224_indrev/` (브리프에 따라 정리)

- `dart/`(내 v2.2.4 빌드) · `dart-v223/`(내 v2.2.3 빌드) · `dart-mut/`(내 변이 재검증 사본) · `mutimpl/`(구현자 변이 스크립트 재실행 사본)
- `ref/`(참조 패키지 사본) · `applycheck/`(diff 재적용 대조) · `harness/`(하네스 사본) · `probe*.mjs`·`mut-run.mjs`·`ref-probe*.mjs`(보조 스크립트)
- 위 폴더·파일 전체 삭제 완료. 영구 보존이 필요한 결과·로그는 삭제 전에 `tests/indrev-v224-adv/results/` 로 복사했다.
- 삭제 후 재검증: v2.2.4 `MANIFEST.md` **500/500** 일치(기존 파일 무수정) · v2.2.3 524/524 일치.

### 최종 상위 지문

- `FINAL-MANIFEST-V224.md` — 기존 `MANIFEST.md`(500파일, 무수정) + 신규 `11-D03-V224-INDEPENDENT-REVIEW.md` + `tests/indrev-v224-adv/**` + 기존 `MANIFEST.md`·`SHA256SUMS.txt` 자체의 SHA256 을 기록.
