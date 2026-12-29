# 📊 D-03 P2-R4-C — 증거 정합성 정정 부록 (v8.34 `EXT-R3-10` · `EXT-R3-11` · `EXT-R3-12` · `EXT-R3-01` · `EXT-R3-M01`~`M05`)

- 작성: 2026-12-29 (Asia/Seoul)
- 선행 감사: **v8.34** `D03-P2R3-FINAL-AUDIT-001` (감사 기준 시각 2026-12-29 07:02:23 KST, 고정 커밋 `56b2413e37a17a4b90c1b0f13a533f5b818ae864`)
- 대상: `D-03 v8.34`에서 지적된 **제품 코드 변경 없이 가능한 증거 정합성 보완 항목**
- 경계: 기존 동결 폴더(`d03-p2r3-*`·`d03-p2r2-*` 등) **바이트 무수정**, 제품 저장소 `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` **무변경**, 외부 DB/수집/발송/GitHub 쓰기 **0건**
- 산출물 위치: `/workspace/downloads/d03-p2r4-c-evidence-addendum-20261229/` (자기 제외 비순환 `SHA256SUMS.txt`)
- **이 부록은 승인서가 아니다.** `approval_issued: false`이며 외부 감사 재확인 전까지 아래 상태 표기를 승인으로 읽으면 안 된다.

---

## 0. 결과 요약

| 감사 ID | 지적 요지 | R4-C 조치 | 상태 |
|---|---|---|---|
| `EXT-R3-10` | M1·M18 기준선 실패 원본 근거 참조 불일치(M1·M18 최초 실패 로그·구조화 JSON·귀속 결정·fixtures 고정 경로/SHA 부재) | 동결 R3-G 증거 전수 재감사(어디에 있고 어디에 없는지 공개) · v2.2.5 `fixtures.mjs` sha256 고정 · R3-G 재구성 트리에서 M1/M18/M7 재실행(stdout/stderr·구조화 JSON·귀속 결정 전체 JSON) · 공식 runner29 `--ids=M1,M18` 재실행으로 `BASELINE FAIL M1/M18` 원문 확보 · `M1-FROZEN`/`M18-FROZEN`/`M7-FROZEN` 보존 레코드 · `restoreOk` 기준 정의 | **보완 완료(외부 재확인 대기)** — 원 R3-G 참조가 부정확했음을 명시 |
| `EXT-R3-11` | G21 단일 PASS가 변이 3건 미완료 상태를 덮음 | G21-A~H 8분할 (`results/g21-decomposed.json`) | **분해 완료** — G21-G 보완(재확인 대기), G21-H **미완료** |
| `EXT-R3-12` | R2-C 대비 동일 시그니처 52/52 요약이 실제 JSON과 불일치 | `db54-failure-signatures-3way.json` 직접 파싱·재계산 → 정정 표 + R3-G repeat 분리 (`results/g22-corrected-summary.json`) | **정정 완료** |
| `EXT-R3-01` | 지문 매니페스트 생성 계약 문서화·독립 재현 | `docs/fingerprint-manifest-contract.md` + `scripts/verify_manifest_sha256.py` + 1,776파일 독립 재구성 실측 + **552파일 자체 재측정** (`results/manifest-contract-analysis.json`) | **완료** — final `d9f8c128…`·first/normalized `77e43408…` 재현, 1,776/1,776 일치 |
| `EXT-R3-M01` | R2-G 델타 직접 적용 후 diff 0 근거 보완 | 깨끗한 R2-G 아카이브에 `r3-delta-from-r2g.patch` 직접 적용 → `diff -rq` **0줄·rc 0**, 1,482파일 해시 전건 일치 (`results/delta-direct-apply-diff.json`) | **완료** |
| `EXT-R3-M02` | T3 실제 후보 바인딩·legacy 명칭 분리 | 바인딩 필드 표(기준선 fdcbc73c… / 후보 pin 9c06c3b1… / 소스 4ffbf7be… / legacy false·false)와 명칭 분리 문구 (`results/ext-r3-minors-reconciliation.json`) | **정리 완료** |
| `EXT-R3-M03` | 전체 임시 자원 상한 vs 최대 사용량 계약 | 정리 직전 실측(1,104,902,778 B > 1 GiB by 31,160,954 B·2.90%), 표본 3항목 최대 합 868,777,724 B, 연속 피크 미계측 명시, R4-C 자체 실측(1,413,304,092 B), 상한 대상은 미확정(승인 사항) | **정리 완료(정책 OPEN)** |
| `EXT-R3-M04` | 549 증거 vs 552 전체 패키지 표현 구분 | 549+3=552 · 548항목+자기제외 4=552 · 552파일 자체 재측정 전원 OK | **정리 완료** |
| `EXT-R3-M05` | 변이 미적용 건의 restoreOk 및 분할 로그 종료 상태 표현 | `restoreOk` 정의(적용 변이에만 유효, BASELINE_FAIL은 `NOT_APPLICABLE`) + part1/part2/coverage 종료 상태 문구 + runner29 부분 실행 시 소스만 원복·dist는 미재빌드 실측 | **정리 완료** |

---

## 1. `EXT-R3-10` — M1·M18·M7 원본 근거 보완 (증거: `results/m1-m18-m7-repro.json`)

### 1.1 R3-G 동결 증거 전수 재감사 — 실패가 어디에 기록되었고 어디에 누락되었나

| 동결 파일 | 줄/항목 | M1 | M18 | M7 |
|---|---|---:|---:|---:|
| `logs/mut-runner29.log` | 30줄 · 첫 줄 `BASELINE PASS M2` · 마지막 줄 `KILLED M4 restore=true` (PARTIAL_DONE 없음) | **기록 없음** | **기록 없음** | 있음(같은 로그 L6 `BASELINE PASS M7`, 변이 결과는 part2) |
| `logs/mut-runner29-part2.log` | 51줄 · L27 `SURVIVED M7 restore=true NOT killed (true)` · 마지막 `PARTIAL_DONE 24/32` | **기록 없음** | **기록 없음** | 있음(L27) |
| `results/mutations/auths49-runner29.json` | baseline 키 27(M2~M17, M228-01..08,12,12S) · mutation 3건(M2,M3,M4) | **없음** | **없음** | baseline PASS |
| `results/mutations/auths49-runner29-part2.json` | baseline 키 24 · mutation 24건 · `coverage {ok:true, fullRun:false, observed:24/32, missingIds:[M1,M2,M3,M4,M18,M228-09,M228-10,M228-11]}` | **없음** | **없음** | baseline PASS · mutation 레코드 존재 |
| `results/mutations/auths49-extra20.json` | 변이 20건 (M228-09R/10R/11R 포함) | — | — | — |
| `scripts/probe_m1.mjs` · `probe_m1_attr.mjs` · `probe_m7.mjs` | 존재 | probe 존재(stdout 미보존) | probe 존재(stdout 미보존) | probe 존재(stdout 미보존) |
| `scripts/assemble_mutation_lineage_r3g.py` | L36 `for mid in ("M1","M18"):` · L39 `restoreOk=True` 하드코딩 · L156~161 anomalies 하드코딩 | 판정 출처 | 판정 출처 | — |
| `results/mutation-lineage-105-summary.json` | `anomalies[*].evidence` | `logs/mut-runner29.log (BASELINE FAIL M1)` | `logs/mut-runner29.log (BASELINE FAIL M18)` | `logs/mut-runner29-part2.log (SURVIVED M7)` ✔ |

**투명 공개 — 실제 사실**

1. **M1·M18은 R3-G의 runner29 실행 대상(`--ids`)에 들어간 적이 없다.** runner29 레지스트리는 32개(M1…M18, M228-01..12, M228-12S)인데 실제 실행은 `part1 3건(M2~M4) + part2 24건(M5~M17, M228-01..08,12,12S)` = **27건**이다. 레지스트리에서 빠진 5개 = **M1 · M18 · M228-09 · M228-10 · M228-11** 이며, M228-09/10/11은 extra20에서 `M228-09R/10R/11R`(재배치 동등 앵커)로 실행됐다. 반면 **M1·M18을 실행한 러너는 없다.**
2. runner29는 기준선 FAIL이 하나라도 있으면 변이 적용 전에 `BASELINE FAIL M1 …` / `BASELINE_FAILURES M1,M18` 를 출력하고 **exit 5**로 멈춘다. R3-G 원본 로그·JSON에는 그런 출력·레코드가 없다. 따라서 "`logs/mut-runner29.log`에 BASELINE FAIL M1/M18이 기록되어 있다"는 `mutation-lineage-105-summary.json`의 참조는 **부정확**하다. 같은 문장이 감사 요청서 §4.1·R3-G 보고서 §5.3과 `assemble_mutation_lineage_r3g.py`에 하드코딩되어 있다.
3. M1·M18의 `BASELINE_FAIL` 판정 자체는 **probe_m1.mjs / probe_m1_attr.mjs 출력만 보고 집계 스크립트가 쓴 것**이고, 그 stdout은 R3-G 폴더에 보존되지 않았다. 두 probe는 `/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs`를 절대경로 import 하며, 이 파일은 R3-G `SHA256SUMS.txt`에 없다.
4. `mutation-lineage-105-summary.json`은 M1·M18에도 `restoreOk: true`를 넣어 105건 전부 true로 만들었다 — 변이를 적용하지 않았으므로 **정정 대상**(§1.5).

### 1.2 v2.2.5 픽스처 고정 식별자

| 항목 | 값 |
|---|---|
| `fixtures.mjs` 경로 | `/workspace/downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs` |
| 크기 · sha256 | 12,815 B · **`46adc6af0509acaf2b4e2b9efccf0f3d2303bb6a6f4d08979a9fc5a4b0b319e7`** |
| R3-G `SHA256SUMS.txt` 수록 여부 | 없음(외부 동결 입력 — 이 부록이 경로·SHA를 고정 연결) |
| M1 픽스처 문서 sha256 | `results/m1-m18-m7-repro.json:fixtureIdentity.fixtures.M1.docSha256` |
| M18 · M7 픽스처 문서 sha256 | 같은 파일 `fixtureIdentity.fixtures.{M18,M7}.docSha256` |
| 기대 단언 원문 | M1 `fundingAmount === 3_019_800_000_000 && currency === "USD" && exchangeRate === 1509.9` · M18 `fundingAmount === 2_000_000_000` · M7 `fundingAmount === 4_000_000_000` (원문·sha256을 repro JSON에 보존) |

### 1.3 R3-G 기준 트리 재실행 — probe 결과 (읽기 전용, `scripts/probe_m1_m18_m7_r4c.mjs`)

재구성 트리: 제품 HEAD `2d06f523` `git archive`(1,440파일) + `cumulative-r3-from-head.patch`(87파일) → api `node ./build.mjs`(GIT_COMMIT=32c3afa) · admin `vite build`. R3-G 빌드 `dist/dart-bot/dart-client.mjs` sha256 = **`9c06c3b1…`**(R3-G runner binding `baselineDistSha256`·T3 후보 핀과 일치). 비교용 R2-G 트리는 같은 HEAD + `cumulative-r2-from-head.patch` → 184 dist 파일, `dart-client.mjs` `41b7a62a…`.

| 픽스처 | 트리 | 단언 | fundingAmount | 통화/환율/외화 | 귀속 결정 (tableAttributions) |
|---|---|---|---:|---|---|
| **M1** | **R3-G** | **false** | **2,264,850,000,000** | USD / 1509.9 / 1,500,000,000 | `et0` **OTHER_EVENT** `unproven-correction-table-with-current-structure` · role=bond · excluded=true |
| M1 | R2-G | true | 3,019,800,000,000 | USD / 1509.9 / 2,000,000,000 | `et0` CURRENT_EVENT `correction-report-own-correction-table` · excluded=false |
| **M18** | **R3-G** | **false** | **1,000,000,000** | KRW / null / null | `et4` **OTHER_EVENT** `unproven-correction-table-with-current-structure` · role=unknown · excluded=true |
| M18 | R2-G | false | 1,000,000,000 | KRW / null / null | `et4` OTHER_EVENT (같음) — R2-G 시점 이미 기준선 불성립 |
| **M7** | **R3-G** | true | **4,000,000,000** | KRW / null / null | `et3` **OTHER_EVENT** `unproven-correction-table-with-current-structure` · role=unknown · excluded=true |
| M7 | R2-G | true | 4,000,000,000 | KRW / null / null | `et3` OTHER_EVENT (같음) |

- 각 실행의 **raw stdout/stderr**(stdout = 구조화 JSON 18,594 B / 18,113 B, stderr 0 B, rc 0), **관측 구조화 JSON 전체**(64필드), **귀속 결정 전체 JSON**(`attribution` — lines 포함), `forbiddenSpans`를 `results/m1-m18-m7-repro.json:reruns.probe.{r3g,r2g}`에 원문 그대로 보존했다.

### 1.4 공식 runner29 재실행 — "실패가 기록되었어야 할 원문" 확보

동결 폴더 보호를 위해 runner29 스크립트를 임시 폴더로 복사해 실행했다(동결 폴더 쓰기 0, `.mut-tmp`도 임시 폴더).

| 실행 | 명령(요약) | stdout 원문 | exit |
|---|---|---|---:|
| **M1·M18** | `node runner29/run-mutations-v228rc1.mjs <build_r3g api-server> <dist/dart-bot/dart-client.mjs> <out> --ids=M1,M18` | `BASELINE FAIL M1 false` ⏎ `BASELINE FAIL M18 false` ⏎ `BASELINE_FAILURES M1,M18` | **5** |
| **M7** | 같은 runner `--ids=M7` | `BASELINE PASS M7` ⏎ `SURVIVED M7 restore=true NOT killed (true)` ⏎ `PARTIAL_DONE 1/32` | 0 |

- M1·M18 재실행 JSON: `baseline {M1:{pass:false,observed:false}, M18:{pass:false,observed:false}}`, `mutations []` → **변이 적용 전 기준선 단언 실패로 정지**. 이 출력이 R3-G 원본에 있어야 할 "최초 기준선 실패 stdout/stderr"다.
- M7 재실행 레코드는 동결 part2의 M7 레코드와 **8개 키 필드 전부 일치**: `originalFileSha256 c31e18f4…`, `mutationPointSha256 46f95fba…`, `mutatedDistSha256 d91b0397…`, `mutatedAssertPass true`, `detected false`, `intendedFailure "NOT killed (true)"`, `restoredFileSha256 c31e18f4…`, `restoreOk true`.
- 재실행 binding은 환경(임시 runner 경로) 때문에 `testDefinitionFingerprint`가 원본과 다르다(그 밖에 `baselineDistSha256 9c06c3b1…`·`productSourceFingerprint 8d148322…`·`mutationListFingerprint 3fab17ed…`는 원본과 동일). 재실행 JSON 원문은 repro JSON에 보존.

### 1.5 원본 동결 레코드 보존 + `restoreOk` 정정 기준 (`EXT-R3-M05`)

`results/m1-m18-m7-repro.json:frozenRecords`에 세 동결 레코드를 원 픽스처·원 단언 그대로 보존했다(픽스처 수정·기대값 변경 없음):

| 보존 레코드 | 원 판정 | 변이 적용 | 원 표기 restoreOk | **정정 restoreOk** | R3-G 관측 |
|---|---|---:|---|---|---|
| `M1-FROZEN` | BASELINE_FAIL | false | true | **`NOT_APPLICABLE`** | 단언 false · 2,264,850,000,000 (기대 3,019,800,000,000) · et0 OTHER_EVENT |
| `M18-FROZEN` | BASELINE_FAIL | false | true | **`NOT_APPLICABLE`** | 단언 false · 1,000,000,000 (기대 2,000,000,000) · et4 OTHER_EVENT |
| `M7-FROZEN` | SURVIVED | true | true | `true` | baseline 단언 true · 변이 후에도 4,000,000,000 불변 |

**기준(정의)**: `restoreOk`는 변이를 실제로 적용한 경우(`mutationApplied === true`)에만 정의된다. 기준선 단언 FAIL로 변이 적용 단계에 도달하지 못한 `BASELINE_FAIL` 건은 `restoreOk = "NOT_APPLICABLE"`(또는 null)로 표기하고 원복 집계 분모에서 제외한다. → 정정 집계: **변이 적용 103건 원복 103/103** + **미적용 2건(M1·M18) `NOT_APPLICABLE`**.

**분할 로그 종료 상태 표현 (`EXT-R3-M05`)**

- `mut-runner29.log`(part1, 30줄): 마지막 줄 `KILLED M4 restore=true`, `PARTIAL_DONE`·`SUMMARY` 없음 → **중단된 part1**(JSON에 M2~M4 3건 기록).
- `mut-runner29-part2.log`(51줄): 마지막 줄 `PARTIAL_DONE 24/32`, coverage `{ok:true, fullRun:false, observed:24/32}` → **부분 완료 part2**(M5~M228-12S 24건).
- 합계 3+24=27건. 미실행 5건 = M1·M18(하드코딩 BASELINE_FAIL) + M228-09/10/11(extra20의 R 변종).
- **부분 실행(`--ids`)의 restoreOk 주의**: runner29 코드의 `finally`는 소스 파일만 원복하고 dist 재빌드는 하지 않는다(`restoredDistSha256`·`restoredFingerprintMatch`는 full run에서만 계산). R4-C M7 재실행 직후 소스는 원복(c31e18f4…)됐지만 dist는 변이 빌드(d91b0397…)로 남아 있었고, 우리 클린 재빌드 후 `dart-client.mjs`가 `9c06c3b1…`(공식 baseline)로 복원됨을 확인했다. 즉 부분 실행 `restoreOk=true`는 "소스 sha 일치" 의미이며 dist 원복은 최종 클린 재빌드 지문으로 별도 확인된 것이다.

### 1.6 남는 것 (이 부록이 닫지 않는 것)

- **G21-H(원래 방어 검증 능력 복원) 미완료**: M7 변이를 적용해도 R3-G 트리에서는 정정표가 OTHER_EVENT로 제외돼 `independentRecipientSum` 보강 분기에 도달하지 못한다(fundingAmount 4,000,000,000 불변 → SURVIVED). M1·M18도 기준선이 성립하지 않는다. 대체 픽스처(M1-CURRENT/OTHER/MUT · M18-CURRENT/OTHER/MUT · M7-REACH/DUP/POS 등) 설계·적용은 **별도 승인 사항**이며 이 부록은 제품·픽스처를 변경하지 않았다.
- 원 R3-G `mutation-lineage-105-summary.json`의 부정확한 evidence 문구는 **동결 파일이므로 고치지 않았다**. 정정 사실은 이 부록(`referenceBeforeAfter`)에만 기록했다.

---

## 2. `EXT-R3-11` — G21 PASS 의미 분해 (`results/g21-decomposed.json`)

원본: `mutation-lineage-105-summary.json`(R3-G) · `FINAL-GATE-MATRIX.json` G21. 아래 수치는 원본 레코드 105건에서 직접 재집계했다.

| 하위 게이트 | 의미 | 관측 | 상태 |
|---|---|---|---:|
| **G21-A** 등록 계보 완전성 | 105건 등록(기존 88 + R3 17) | 105 = `49-auths-rc2` 49 + `1-auths-mut01` 1 + `8-p1d` 8 + `10-p2a` 10 + `10-p2c` 10 + `4-r1a` 4 + `4-r1b` 4 + `2-r2a` 2 + `10-r3a` 10 + `7-r3b` 7 | **PASS** |
| **G21-B** 정상 기준선 성립 | 변이 전 기준선 단언 PASS | **103 / 105** (실패 2 = M1 · M18) | **PARTIAL_103_OF_105** |
| **G21-C** 변이 검출 | 기준선 성립 변이 중 KILLED | **102 / 103 = 99.03%** (등록 105 대비 102/105 = 97.14% — **분모 혼용 금지**) · SURVIVED 1 = M7 | **PARTIAL_102_OF_103** |
| **G21-D** 적용 변이 원복 | 변이 적용분 원복 | 적용 103 → `restoreOk=true` 103/103 · 미적용 2(M1·M18) **NOT_APPLICABLE** (원 요약은 105건 모두 true) | **PASS(103/103) + N/A 2** |
| **G21-E** 신규 R3 변이 | R3-A 10 + R3-B 7 | **17 / 17 KILLED** (100%) | **PASS_17_OF_17** |
| **G21-F** 사유 공개 | 비정상 3건 공개 | 3건 공개(M1·M18 BASELINE_FAIL · M7 SURVIVED) — 결과 JSON `anomalies`·보고서 §5.3 | **PASS_3_DISCLOSED** |
| **G21-G** 이상 건 원본 증거 연결 | 이상 건의 최초 실패 원문·귀속 결정·fixtures 고정 | R3-G 참조 부정확(§1.1) → **R4-C가 공식 runner29 원문·probe stdout/stderr·귀속 결정 전체 JSON·픽스처 SHA로 보완** | **REMEDIATED_IN_R4C_PENDING_EXTERNAL_REVIEW** |
| **G21-H** 원래 방어 검증 능력 복원 | M7 중복합산 방어·M1·M18 방어가 변이로 깨지는지 | **미복원** — M7 분기 미도달(SURVIVED), M1·M18 기준선 불성립 | **NOT_COMPLETED** |

**안전한 한 줄 요약**: 105 등록 · 기준선 103/105 · 검출 102/103(등록 대비 102/105) · 원복(적용분) 103/103 + 미적용 2 N/A · 신규 R3 17/17 · 사유 공개 3 · 원본 증거 연결 R4-C 보완(외부 재확인 대기) · **원래 방어 검증 능력 복원 미완료**.

---

## 3. `EXT-R3-12` — G22 정정 표 (`results/g22-corrected-summary.json`)

원본 `results/db54-failure-signatures-3way.json`(229,300 B, 5,848줄)을 직접 파싱해 `perFailureTable`에서 재계산하고 저장된 `comparisons`와 교차검증(전부 일치)했다. 범위: DB54 51파일 중 실패가 있는 11개 파일 · 99 tests(47 PASS · 52 FAIL).

### 정정 비교표 (date-normalized 기준, authoritative)

| 비교 | 신규 실패명 | 해소 | 동명·동일 시그니처 | 동명·시그니처 변경 |
|---|---:|---:|---:|---:|
| **R3-G vs R1-G** | 0 | 0 | **52 / 52** | **0** |
| **R3-G vs R2-C 후보** | 0 | 0 | **51 / 52** | **1** |
| **R3-G vs HEAD** | 0 | **1** | **51 / 52** | **1** |

- **변경 1 (R2-C)**: `test/admin-power-map-api.test.mjs` — 「세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다」: R2-C `3c813bee…`(evidencePreviewTitle 100 vs 501) → R3-G 최초 `5fd1dcdb…`(assert.ok(edge)).
- **변경 1 (HEAD)**: `test/admin-reports-api.test.mjs` — 「원문 대조 추출값 정정은…」: HEAD `061dbca8…`(500 !== 200) → R3-G `37c3e6fa…`.
- **해소 1 (HEAD)**: `test/admin-power-map-api.test.mjs` — 「세력지도 원천 정정은 정상·backfill 선택과 stale 충돌 및 보강 메타데이터를 보존한다」(HEAD 15s timeout FAIL → PASS).
- strict 해시 기준: R3-G vs R1-G 51/52(changed 1 = admin-events-api CSV 날짜 토큰), R3-G vs R2-C 50/52(changed 2), R3-G vs HEAD 50/52(changed 2).

### R3-G repeat — 분리 기록

| 항목 | 값 |
|---|---|
| 대상 | `test/admin-power-map-api.test.mjs` — 「세력지도 대량 응답은 근거 전문을 생략하고 선택 시 전체 근거를 복원한다」 |
| R3-G 최초 실행 | `5fd1dcdb…` (`assert.ok(edge)`) |
| R3-G repeat(1회 재실행) | `3c813bee…` (evidencePreviewTitle 100/501) — R2-C 후보 시그니처와 동일 |
| 의미 | **동일 시험의 다른 실패 모드 관찰 기록**(비결정성). 최초 실행 비교와 합산하지 않는다. 원인 확정·업무 영향 판정은 `EXT-R3-13` 별건 OPEN |

**정정 문구(권장 그대로 인용)**

```text
R3-G vs R1-G: 날짜정규화 동일 52/52 · changed 0
R3-G vs R2-C 후보: 날짜정규화 동일 51/52 · changed 1 (admin-power-map-api)
R3-G vs HEAD: 날짜정규화 동일 51/52 · changed 1 · resolved 1
R3-G repeat: admin-power-map-api 동일 시험의 다른 실패 모드 관찰 기록
```

---

## 4. `EXT-R3-01` — 지문 매니페스트 생성 계약 · 독립 재현 · 552파일 실측

- **계약 명세서**: `docs/fingerprint-manifest-contract.md`
- **독립 검증 스크립트**: `scripts/verify_manifest_sha256.py`
- **실측 결과**: `results/manifest-contract-analysis.json` (+ `results/verify-final.json` · `verify-first.json` · `verify-normalized.json`)

### 4.1 핵심 계약 (요약)

| 항목 | 값 |
|---|---|
| 줄 수·바이트 | 1,776줄 · 210,998 B (final/first/normalized 동일) |
| 레코드 | `^[0-9a-f]{64}␠␠(.+)$` (공백 2칸) · UTF-8 BOM 없음 · LF만 · EOF LF 1개 · 경로 1,776 유일 |
| 정렬 | **전체 줄 바이트 오름차순**(= sha256 hex 오름차순 → 같은 sha 안에서 경로 바이트 순). 경로 순 아님 |
| 접두 매핑 | 소스 **접두 없음**(저장소 상대경로, 1,482) · `api-dist/`(190, `artifacts/api-server/dist` 기준) · `admin-dist/`(104, `artifacts/dart-admin/dist/public` 기준) |
| 중복 sha | 허용·제거 안 함 10그룹/20줄 (예 `admin-dist/theme-init.js` ↔ `artifacts/dart-admin/public/theme-init.js`) |
| 파일 종류 | 일반 파일만(심볼릭 링크·비정규 제외) · 소스는 `git ls-files` · 모드 미기재 |
| 정규화 | api dist 3파일(`app.mjs`·`index.mjs`·`routes/health.mjs`)의 `version=YYYYMMDD-HHMM`·`buildTime=ISO8601+09:00` 2토큰을 최초 값으로 치환 → 해시 재계산 → **재정렬** → 결합. normalized = first raw와 바이트 동일(`77e43408…`) |
| 재빌드 경로 의존 | api dist **58파일**이 절대 dist 경로(`/workspace/.tmp/d03_r3g/dart`)를 포함 → 다른 경로 재빌드 시 경로 토큰 정규화 필요(admin·소스는 경로 독립) |

### 4.2 독립 재구성 실측 (R4-C)

- 트리: 제품 HEAD `2d06f523` `git archive`(1,440) + `cumulative-r3-from-head.patch`(87) → 1,482 추적파일
- 빌드: api `node ./build.mjs`(GIT_COMMIT=32c3afa, 190 dist) · admin `vite build`(104 dist)
- 파일별 대조: 소스 **1,482/1,482 raw 일치** · admin **104/104 raw 일치** · api **132 raw + 58 정규화 후 = 190/190**(불일치 0)
- 정규화 토큰: 빌드 경로 `/workspace/.tmp/d03_r4c/build_r3g` → `/workspace/.tmp/d03_r3g/dart`(58파일) · 스탬프 `20261229-0733` → `20261229-0213`(또는 first `20261229-0129`) 및 `buildTime`(3파일)
- **재구성 결합 매니페스트 sha256**: final **`d9f8c1289b80de6fea499683d3889847bcebc2abea0f268c604b15cc80c54d30`** ✔ · first **`77e434086f9e2059f57ed18c6406754b2a1ba8d4392f6f503fdd362bed3634d5`** ✔ (둘 다 1,776줄·210,998 B)
- 구성 매니페스트 집합 대조: final·first 각각 source+api+admin = 1,776줄 정확히 일치

### 4.3 552파일 자체 재측정 (`EXT-R3-M04` 구분 포함)

| 폴더 | 파일 | 바이트 | SHA256SUMS 항목 | 일치 |
|---|---:|---:|---:|---:|
| `d03-p2r3-a-attribution-fix-20261228` | 34 | 912,979 | 33 | 33/33 |
| `d03-p2r3-b-admin-integrity-20261228` | 166 | 4,153,929 | 165 | 165/165 |
| `d03-p2r3-g-final-integrated-20261229` | 349 | 15,495,140 | 348 | 348/348 |
| `d03-p2r3-audit-pack-20261229` | 3 | 61,874 | 2 | 2/2 |
| **합계** | **552** | **20,623,922** | **548** | **548/548 OK · 실패 0** |

수량 표현: **증거 3폴더 549 + 감사팩 3 = 552** · **548 항목 + 자기 제외 `SHA256SUMS.txt` 4 = 552**. "549"는 증거 3폴더만, "552"는 감사팩 포함 전체 패키지다.

---

## 5. `EXT-R3-M01` — `r3-delta-from-r2g.patch` 직접 적용 diff 0 (`results/delta-direct-apply-diff.json`)

| 단계 | 내용 | 결과 |
|---|---|---:|
| 입력 | `cumulative-r2-from-head.patch` 80파일 · 1,407,954 B · `df9b8107…` ✔ | |
| 입력 | `r3-delta-from-r2g.patch` 24파일 · 122,176 B · `76980987…` ✔ | |
| 입력 | `cumulative-r3-from-head.patch` 87파일 · 1,481,114 B · `44122405…` ✔ | |
| 1 | `git archive HEAD` → 1,440파일 | |
| 2 | HEAD + R2-G 누적패치(`--check` rc 0 → apply rc 0) | 1,479파일 |
| 3 | 깨끗한 R2-G 사본에 **델타 직접** `--check` rc 0(원본 r2g_clean·사본 모두) → apply rc 0 | **1,482파일** |
| 4 | HEAD + R3 누적패치 → r3g_clean | 1,482파일 |
| 5 | **`diff -rq r3g_clean r2g_delta`** | **rc 0 · 출력 0줄** |
| 검증 | `source-files-final.sha256` 1,482항목 대비 두 트리 모두 불일치 0 · 파일 집합 동일 · 내용 차이 0 | **diff 0 실증** |

임시 폴더 경로: `/workspace/.tmp/d03_r4c` (작업 후 삭제). 제품 저장소는 `git archive` 읽기만 했다.

---

## 6. `EXT-R3-M02` · `M03` · `M04` · `M05` 정리 (`results/ext-r3-minors-reconciliation.json`)

### `EXT-R3-M02` T3 명칭 분리 · 후보 바인딩

| 감사 요청 필드 | 실제 값(동결 T3 증거에서) |
|---|---|
| `fixtureSchemaVersion` | `v225`(동결 v2.2.5 기준선) / `v226`(후보 핀 자리 — 역사적 하네스 키 이름). R3-G 실행은 v226 핀 자리에 **R3-G 빌드 `9c06c3b1…`(833,410 B)** 을 넣었다 — 이름은 구 제품 사용 증거가 아니다 |
| `baselineProductFingerprint` | v2.2.5 dist `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` (662,382 B) |
| `candidateSourceFingerprint` | `4ffbf7bef118711236b053cf67562e4d351bcbe70db7a7820544d540575caf16` (1,482파일) |
| `candidateDistFingerprint` | `9c06c3b1405268b77251d6225f8f5d8916f57d6178afc3bd44e83b48cc23fbcb` (833,410 B; = runner29 `baselineDistSha256`) |
| `legacyComparatorCompatible` | **false** — 키트 `changeKind` vs 동결 비교기 `kind/change/type` → 290항목 kind null |
| `legacyGoldenReproduced` | **false** — 43문서, `recomputedWithR2CFinalCandidate` 185항목(동결 비교기 산출 290 → −105, 문서 `20260513000874` 후보 드리프트) |

- 권장 명칭: `T3-SYNTHETIC 84/84 PASS`(v2.2.5 기준선 vs R3-G 후보 핀) · `T3-NEGATIVE 7/7` · `T3-FINGERPRINT-GATE PASS` · `T3-LEGACY-COMPARATOR-COMPATIBILITY false` · `T3-LEGACY-GOLDEN-REPRODUCTION false` — "T3 84/84"로 legacy 재현 성공을 암시하지 않는다.
- 중첩 키 변화 문서 `20260402002912`(`treasuryBondSale.corporateEntities` 5키 제거)는 기존 미결 원장에 유지한다.

### `EXT-R3-M03` 자원 상한 vs 실측

| 구분 | 값 |
|---|---|
| R3-G 정리 직전 전체 (02:20:10) | **1,104,902,778 B** (≈1.03 GiB) |
| 1 GiB | 1,073,741,824 B → **31,160,954 B 초과 (2.90%)** |
| 항목별(동결 JSON) | PGDATA 122,781,612 · sysroot 75,711,674 · .deb 28,752,487 · 제품 사본 667,776,690(의존모듈 398,299,749 + 소스·빌드 269,476,941) · 아카이브 사본 155,133,814 · 결과 11,319,382 · 로그 755,683 · 스크립트 715,761 · run 7,167,672 · f1out 986,867 · t3 846,625 (제품 사본의 하위 2항목은 상위 집계에 포함 — 중복 합산 금지) |
| 표본 `resource-samples.jsonl` (8개) | pgdata 최대 125,288,005 · tree 최대 667,778,045 · sysroot 75,711,674 → **3항목 최대 합 868,777,724 B (<1 GiB)** · 최소 디스크 여유 240,329,310,208 B. 표본은 3항목만 기록(아카이브·결과·로그 등 누락) → **실행 전체 연속 피크는 미계측** |
| 정리 | 포트 55444 FREE · postmaster PID 없음 · 임시 루트 삭제 · 잔여 0 B |
| R4-C 자체 실측(정리 직전) | **1,413,304,092 B** — build_r3g 650,926,745 + build_r2g 649,515,986 + 정리 트리 사본 4개 112 MB 등 (연속 피크 아님) |
| 정책 | **상한 적용 대상(PGDATA만 / 산출물 / 전체 임시 루트 / 동시 실행 합산)은 미확정 — 사용자 승인 항목.** 이 부록은 승인 위반 여부를 단정하지 않는다 |

### `EXT-R3-M04` · `EXT-R3-M05`

- M04: §4.3 표 그대로(549/552·548/4·552파일 재측정 548/548 OK).
- M05: §1.5의 `restoreOk` 기준·분할 로그 종료 상태·부분 실행 시 dist 미재빌드 실측.

---

## 7. 경계 · 산출물

- `/workspace/dart`: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · status `?? BLOCKED.md` / `?? reports/` — 작업 전후 동일(쓰기 0).
- 동결 R3 폴더 4개(증거 3 + 감사팩): 552파일 전수 재해시 548항목 일치 → **무수정 확인**(`manifest-contract-analysis.json:package552Measurement`).
- 외부 통신·DB·발송·AI·GitHub 쓰기 0건. 로컬 `git archive`·`node`·`python3`·이미 존재하던 `node_modules` 복사·재빌드만 사용.
- 임시 폴더 `/workspace/.tmp/d03_r4c` **삭제 완료(잔여 0)**.

### 산출물 목록

```text
downloads/d03-p2r4-c-evidence-addendum-20261229/
  00-R4C-EVIDENCE-ADDENDUM.md                  (이 부록)
  docs/fingerprint-manifest-contract.md        (EXT-R3-01 계약 명세)
  scripts/verify_manifest_sha256.py            (지문·552파일 독립 검증 스크립트)
  scripts/probe_m1_m18_m7_r4c.mjs              (M1·M18·M7 읽기 전용 재실행 probe)
  scripts/generate_r4c_delta_g21_g22.py        (M01·G21·G22 결과 생성)
  scripts/assemble_r4c_repro.py                (EXT-R3-10 재실행 결과 조립)
  scripts/assemble_manifest_analysis.py        (EXT-R3-01 실측 조립)
  scripts/assemble_r4c_minors.py               (M02~M05 정리 조립)
  results/g21-decomposed.json                  (G21-A~H)
  results/g22-corrected-summary.json           (G22 정정 + repeat 분리)
  results/delta-direct-apply-diff.json         (delta 직접 적용 diff 0)
  results/m1-m18-m7-repro.json                 (EXT-R3-10 원문 증거·FROZEN 레코드·restoreOk 기준)
  results/manifest-contract-analysis.json      (매니페스트 계약 분석·독립 재구성·552 실측)
  results/verify-final.json · verify-first.json · verify-normalized.json
  results/ext-r3-minors-reconciliation.json    (M02~M05)
  results/boundary-check.json                  (경계·무변경·임시 삭제 확인)
  SHA256SUMS.txt                               (자기 제외 비순환)
```

무결성 확인: `cd d03-p2r4-c-evidence-addendum-20261229 && sha256sum -c SHA256SUMS.txt`

---

## 8. 남은 확인 사항 (외부 감사·사용자 몫)

1. `EXT-R3-10` 보완 증거(공식 runner29 재실행 원문·probe 재실행·귀속 결정 JSON)의 외부 감사 재확인 — G21-G는 그 전까지 PASS로 닫지 않는다.
2. **G21-H 미완료** — M1·M18·M7의 원래 방어 검증 능력 복원(대체 픽스처 설계)은 별도 승인·제품 변경 사항.
3. `EXT-R3-13`(비결정적 세력지도 실패 원인·업무 영향)과 `EXT-R3-02`~`09`(제품 코드 교정 사안)는 이 부록 범위 밖으로 그대로 OPEN이다.
4. `EXT-R3-M03` 자원 상한 적용 대상 확정(사용자 승인).
5. 이 부록의 어떤 파일도 승인·합격 판정이 아니다. `approval_issued: false`.
