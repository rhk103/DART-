# D-03 P2-R17 잔여 3건 최소 보완 — 외부 독립 재검토 요청서 (`EXT-R17-B01` · `EXT-R17-C01` · `EXT-R17-C02`)

- **case_id**: `D03-R17-TARGETED-FIX-001`
- **대상 감사 의견**: `D03-P2R17-FINAL-AUDIT-001` (v8.48 · `/workspace/downloads/d03-v848-audit-reply-20270101.txt` · 2,607줄 · sha256 `0733e89b…` · 기준 시각 2027-01-01 13:17:49 KST · 고정 커밋 `2d4c6670dc2a5aa5fff72f84f902737aa62e4d90`)
- **선행 감사 결론**: `CONDITIONAL` — `targeted_safety_rework_units = ["EXT-R17-B01","EXT-R17-C01","EXT-R17-C02"]` **3건만** 최소 보완 권고. 별도 대규모 `P2-R18`·신규 검증 플랫폼·`FV-03` 비권고.
- **작성**: 2027-01-01 (Asia/Seoul)
- **상태**: **`approval_issued: false`** · **`operationalCutoverReady: false`** — 이 문서는 **감사 의견 요청서**이며 어떤 승인서·합격 판정도 아니다. 기술 승인·제품 반영·운영 배포의 승인 권한은 사용자 `HK` 단독이다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — `D-03` 전용, `IAAS` 무접촉.
- **제품 기준선(무수정)**: R17-G 격리 후보 tree **`d98fa61f623b9381c7f5689dc76ec7eb84b0a403`** · 누적 패치 `48682700aeca4226e72cfc690c335f51786daf369c2dbeb34bdc1c680559d076` · `/workspace/dart` HEAD `2d06f523…` · tree `95eee996…` (전후 동일). **제품 코드 diff 0.**
- **패키지 경로**: `/workspace/downloads/d03-r17-targeted-fix-b01-c01-c02-20270101/` (로컬 패키지 작성 시점에는 미게시, 본 커밋으로 rhk103/DART- 게시됨 · 이번 보완은 새 라운드가 아니라 3개 최소 보완 단위다)

---

## 0. 자기완결 안내

이 패키지 하나로 3건 보완과 반례 검증을 재현할 수 있습니다.

1. `SHA256SUMS.txt`(자기 제외) 검증: `cd d03-r17-targeted-fix-b01-c01-c02-20270101 && sha256sum -c SHA256SUMS.txt`
2. `00-TARGETED-FIX-SUMMARY.md` — 3건 각각의 원인 → 최소 수정 → 반례 통과 결과 → R17-G 제품 무변경 증명.
3. `evidence/r17g-product-unchanged-proof.json` — `/workspace/dart` 무변경 · 누적 패치 적용 재구성 tree `d98fa61f…` 일치 · 수정 도구 5파일이 제품 추적 파일이 아님 · 원본 도구 sha256 · 포트 `55487` FREE.
4. `evidence/sensitive-scan.json` — 민감정보 사전 스캔 **`PASS_0_HITS`**.
5. 각 단위 검증 재실행:
   - `node b01-receipt-consumer/verify_b01.mjs` → `results/b01-verification.json` (23케이스)
   - `python3 c01-http-observation/verify_c01.py` → `results/c01-counterexample-verification.json` (11케이스, 기존 재실행 결과 사용)
   - `python3 c02-expectation-independence/verify_c02.py` → `results/c02-verification.json` (18케이스, 스크래치 필요)

---

## 1. 보완 단위별 요약과 재검토 요청 사항

### 1.1 `EXT-R17-B01` — receipt 소비자의 의미 분리·필수 관측 검증 (v8.48 §7·§20.2-A)

**원인**
- `r17b_receipt_consumer.mjs` v1 은 `normalRecovery: accepted === true` 로 **최종 스냅샷 파일 확인 성공 = DB 정상 복구 완료**를 혼동했다. 실제 RB-189 정상 대조 스냅샷은 `mode=check · exitCode=2 · databaseOperationSucceeded=null · commitOutcome=NOT_STARTED · rollbackAllowed=false · operationalCutoverReady=false` 이다.
- 필수 지문 비교가 Boolean 조건(`disk.observedSha256 && …`)이어서 `null` 만 거부하고 **빈 문자열·`0` 은 통과**했다. `disk.observedBytes`·`finalize.postReplaceBytes/Sha256` 미검증, `intended.bytes` 는 숫자일 때만 대조.
- 내구성은 디렉터리 fsync 두 필드만 검사해 `tempFileFsyncCompleted`·`postReplaceReadbackCompleted`·`finalSnapshotDurability` ↔ `finalize` 대응 필드 모순을 잡지 못했다. 외부 실행 ID 선택.

**보완 (`b01-receipt-consumer/r17b_receipt_consumer.mjs` · 패치 `r17b_receipt_consumer.patch`)**
- `normalRecovery` 제거 → `snapshotFinalizationVerified` · `databaseRecoveryStatus="NOT_ASSESSED_BY_RECEIPT_CONSUMER"` · `operationalCutoverReady=false` · `externalRunIdBinding` 분리. `evidence` 에 스냅샷 원래 가드 의미(`snapshotGuardExitCode=2`·`snapshotMode=check`·`snapshotCommitOutcome=NOT_STARTED`·`snapshotRollbackAllowed=false` 등) 보존. **가드(`r17b-1` `92a1ee18…`) 무수정.**
- SHA-256 소문자 64-hex 형상 검증(`RECEIPT_OBSERVED_SHA_INVALID`/`RECEIPT_INTENDED_SHA_INVALID`, null 은 기존 `…_NULL`) + 실제 재계산 지문 대조.
- `intended.bytes`·`disk.observedBytes` 0 이상 정수 + 실제 길이 대조, `finalize.postReplaceBytes/Sha256` 대조.
- 내구성 필드 모순 → `DURABILITY_EVIDENCE_CONTRADICTORY:<축>` 로 **REJECTED**. 모순 없는 directory fsync 미확인은 기존대로 단일 사유 `DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED` · `CONTENT_OBSERVED_DURABILITY_UNCONFIRMED` 유지.
- CLI `--require-external-run-id` 시 `--expect-run-id` 미지정 → `EXTERNAL_RUN_ID_REQUIRED` 거부(exit 3). 형식 오류 `RUN_ID_EXPECTED_INVALID`.

**검증 (`b01-receipt-consumer/results/b01-verification.json`, `logs/b01-verify.log`)** — **23/23 PASS**
- 결함 재현 13건: v1 전건 `accepted=true` → v2 전건 거부(빈 지문 4 · 바이트 3 · 내구성 모순 3 · 교체 후 지문 2 · 실행 ID 누락 1).
- 기존 동작 보존 10건: RB-189 (b) 위조 receipt 거부 · 스냅샷 1바이트 변조 거부 · RB-178 재읽기 EIO 거부 · RB-183 디렉터리 fsync 실패 시 `CONTENT_OBSERVED_DURABILITY_UNCONFIRMED`+단일 사유 유지 · RB-185 정상 수용 · 실행 ID 불일치/형식 오류 거부 · 정상 대조에서 스냅샷 최종화 확인(`snapshotFinalizationVerified=true`)·가드 `exitCode=2` 유지.
- **정상 대조 입력 재구성 고지**: 게시된 RB-189 receipt(`rb-189.fallback.json.dd0b….receipt.json`)는 R17-B 하네스 RB-189 (b) 위조 뒤 원복되지 않은 파일(`observedSha256=000…`)이다. 정상 대조는 같은 receipt 의 `observedSha256` 을 `intended.sha256 = 실제 파일 SHA = finalize.postReplaceSha256 = 04671fa7…`(6,381 B)로 둔 재구성본(`fixtures/rb-189-baseline.receipt.json`)을 사용했다.

### 1.2 `EXT-R17-C01` — FIN-H27~H30 미수집 금융 관측 79개 보완 (v8.48 §10·§20.2-B)

**원인** — R17-C v2 관측 계약 177요구 중 79요구(FIN-H27 idx 0~5 · FIN-H28 · FIN-H29 · FIN-H30)가 `NOT CAPTURED`. 그 안에 `feasibleMinStatus`·`reason`·`feasibilityState`·`optimizationState`·`acceptedInterpretations`·`fundingComparison/Basis`·`conservativeLowerBound`·`feasibleMaximum(Status/Ratio)`·`relaxedUpperBoundRatioPercent`·`possibleMaxRatioPercent(Kind)`·`detail`·`error` 원문 등 금융 안전 판정 증거가 있었다.

**보완**
- `c01-http-observation/r16a_verify.mjs` · `r16a_budget_verify.mjs` (+패치 2): R17-A 관측 레코드 모양(`check.observation` — `status,durationMs,financial{fields,fieldPresence},allWarningCodes,messages{detail,error}` + 시나리오별 timing/bytes)을 FIN-H27 C0~C5·FIN-H28 C0~C2·FIN-H29 C0~C1·FIN-H30 C0 에 부착. 기존 `detail`·검사명·통과조건 무변경.
- `r17fix-http-observation-contract-v3-h27-h30.json`(`build_h27_h30_observation_contract.py`): remap 의 `notCaptured` **79항목을 1:1** 로 R17-A 레코드 경로에 매핑(12검사·요구 79·관계 2·`mapped1to1=true`·`remapDisclosure` 79행). 기대값·연산자·타입은 **R17-C v2 계약 원래 업무 기대값 승계**(관측값 복사 없음). 모양 적응은 ① 시간 필드 `type:number` 정규화 ② 정수 배타 상한 `< max` → `max-1` 보존 ③ `fullText` → `FULL_TEXT_NOT_TRUNCATED` ④ FIN-H27 C3 `ANY_OF_OR` 평가기 지원 추가뿐이며 전부 공개.
- `r17g_http_eval.py` `ANY_OF_OR` 평가(관측 루트에서 분기 평가).

**검증**
- 격리 재실행: `/workspace/dart` 사본 + 누적 패치 → tree **`d98fa61f…` 일치** → api 재빌드 → 격리 PG **18.7** `127.0.0.1:55487` → 6 suite(post/fs × r16a·budget3·budget4) **전건 rc 0**, `7/7(19/19)`×2 · `1/1(3/3)`×2 · `2/2(3/3)`×2, HTTP 78회 (`results/c01-rerun-evidence.json`, `results/rerun/`).
- 평가(`eval_h27_h30.py` → `results/c01-h27-h30-evaluation.json`): **요구 158/158(79×post·fs) · 관계 4/4 · 검사 24/24 · 위반 0 · `allVerified=true`**.
- 업무 상태(post=fs): H28 `NOT_ESTABLISHED/NOT_RUN` · `UNKNOWN/RANGE_UNCONFIRMED` · `conservativeLowerBound 270억 > 조달 200억` 인데 `DEFINITE_EXCESS` 문구 부재 · `RELAXED_UPPER_BOUND(270%)`; H29 `PROVEN_FEASIBLE/PARTIAL` · `DEFINITE_EXCESS/LOWER_BOUND_EXCEEDS_FUNDING`(보수 하한 70억>60억); H30 `PROVEN_FEASIBLE/PARTIAL` · `possibleTotalMax 180억` · `WITHIN/RELAXED_UPPER_BOUND_WITHIN_FUNDING`; H27 C5 180억/270억 EXACT `DEFINITE_EXCESS`.
- 반례(`results/c01-counterexample-verification.json`): **11/11 PASS** — 기준선 외 10건 변조(금액·판정 근거·완화 비율·null 강제·필드 누락·오류 원문 절단·`max(durations)≤wallMs` 관계) 전건 정확 필드/코드로 거부, 원 평가기는 `ANY_OF_OR` 미지원 확인.
- 기존 계약 무회귀: 새 6결과를 R17-G 매트릭스에 투입 → `3,348/3,348` · PAIR `36/36` · 관측 `324/324` · 관계 `40/40` · 오류 0.

### 1.3 `EXT-R17-C02` — 기대값 독립성(재고정 allow-list · F16-17 고정 독립 기준) (v8.48 §11·§12·§20.2-C)

**원인** — ① `gen_r17g_contracts.py` 는 EQ 불일치면 경로·의미와 무관하게 관측값으로 기대값을 다시 썼다(금액·판정도 추종 가능, 사유는 일괄 비용 계정 변경으로 기록). ② `r17g_http_eval.py` `CASES_ORACLE_MATCH` 는 제품 관측 최소·최대로 판정을 재계산해, 관측값이 고정 독립 기준(180억·270억)과 같은지·조달금액 6개가 ±1원 목록인지 강제하지 않았다.

**보완**
- `c02-expectation-independence/gen_r17g_contracts.py` (+패치): `ALLOWED_MEASUREMENT_FIELDS={"w.feasibleMinProof.searchSteps"}` + 사전 고정 `APPROVED_MEASUREMENT_DELTA_IDS` 12개. 그 외 EQ 불일치·비정수/음수 측정값은 `UNEXPECTED_CONTRACT_DELTA`/`INVALID_MEASUREMENT` 로 즉시 중단(계약 파일 미갱신). 델타 공개 JSON 에 `automaticExpectationRefixPolicy` 기록.
- `c02-expectation-independence/r17g_http_eval.py` (+패치): 고정 독립 상수(18,000,000,000 / 27,000,000,000 / 6한계)로 `independentOracle`·`limit` 목록·관측 최소·최대·최종 판정 기대를 직접 결박.

**검증 (`results/c02-verification.json`, `logs/c02-verify.log`)** — **18/18 PASS**
- 생성기 7/7: 기준선 재현(델타 13 동일) · 금액 270억→180억 변조 시 원본은 기대값 180억으로 재고정, 보완은 `UNEXPECTED_CONTRACT_DELTA: FIN-H21.C0.max`(계약 sha 불변) · 1원 변조도 동일 · 승인 `R10B-01` searchSteps 변경은 허용(before 6→after 8 기록) · 승인 목록 밖 `R10B-11` searchSteps·음수값 거부.
- 평가기 6/6: +1원 일관 이동·조달금액 목록 변조·oracle 선언 변조를 원본은 통과, 보완은 `CASES_ORACLE_MATCH` 위반. 1원 단독 오관측·판단 근거 누락은 양쪽 거부.
- 최종 집계기 5/5: 보완 평가기 기준선 무회귀(324/324·40/40) · **+1원 일관 이동을 원본 집계기는 `failClosedRejected=false` 로 통과 → 보완 평가기 집계기는 `HTTP_OBSERVATION_CONTRACT_VIOLATION` 거부** · 제품 금액 1원 오관측 거부 · 금융 판단 근거 누락 거부 · 허용하지 않은 기대값 변경 거부.

---

## 2. 투명 고지 (필수 공개)

1. **범위 한정** — 이 보완은 v8.48 이 지정한 3개 최소 보완 단위만 다룬다. 신규 대규모 `P2-R18`·`FV-03`·검증 플랫폼 없음. `EXT-R17-M01~M03` MINOR 와 감사 §17·§21 의 잔여 항목(독립 제품 재구성·기존 변이 127/122·FV-02.1·타 금융 모듈/HELD·오염 모집단·운영 준비·격리 종단)은 범위 밖으로 유지한다.
2. **정상 대조 입력 재구성** — 게시된 RB-189 receipt 는 R17-B 하네스 (b) 위조 뒤 원복되지 않은 파일이다. 정상 대조는 같은 receipt 의 `observedSha256` 을 `intended.sha256 = 실제 파일 SHA = postReplaceSha256 = 04671fa7…`(6,381 B)로 둔 재구성본을 사용했다(`fixtures/rb-189-baseline.receipt.json`).
3. **C01 재실행 범위** — `r16a`·`r16a-budget3`·`r16a-budget4` 3 suite 의 post/fs 6회만 격리 재실행했다(전체 11 suite·전체 node 시험·Chromium·DB54 재실행 아님). `results/rerun/*` 의 `tree` 필드는 스크래치 사본 경로다. build 스탬프 `commit=2d06f52` 는 사본 `.git` HEAD 표시이며 소스는 누적 패치 적용분(tree `d98fa61f…` 일치 확인).
4. **C01 기대값** — R17-C v2 계약 기대값을 완화 없이 승계했다. 레코드 모양 적응 4가지(시간 `number` 정규화·배타 상한 `max-1`·`fullText` 원문 검사·`ANY_OF_OR` 평가기 추가)를 `remapDisclosure` 에 전부 공개했다. `r17g-http-observation-remap.json` 역사 파일은 수정하지 않았다.
5. **C02 allow-list 보수성** — 자동 재고정은 searchSteps 승인 12 ID + FIN-H27 타이머 구조 1건뿐이다. 승인 목록 밖 searchSteps(`R10B-11.C0` 등)도 중단한다. 향후 정당한 측정 변경은 사람이 사전 목록을 승인·갱신해야 한다.
6. **운영·게시 경계** — 패키지 작성 시점에는 `rhk103/DART-` 미게시였으며, 이후 본 커밋으로 `rhk103/DART-`에 게시됨(제품 병합·CI 변경·운영 DB 접촉/변경·배포·실발송 0). 이 문서와 패키지의 어떤 필드도 승인을 뜻하지 않는다(`approval_issued=false`).
7. **원본 무수정** — R17-A/B/C/G 패키지와 감사 원문은 읽기 전용으로만 사용했다(원본 도구 sha256 은 `evidence/r17g-product-unchanged-proof.json`).

---

## 3. 감사 요청 사항 (재검토)

아래 관점에서 독립 검토 의견을 부탁드립니다.

> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동에 가장 빠른 최소 경로로 판정·권고해 주세요."

1. **`EXT-R17-B01`**: `b01-receipt-consumer/r17b_receipt_consumer.mjs` 가 ① 스냅샷 최종화 확인과 DB 복구·운영 전환 의미를 완전히 분리했는지(`databaseRecoveryStatus=NOT_ASSESSED_BY_RECEIPT_CONSUMER`, `operationalCutoverReady=false`, `normalRecovery` 키 제거, 스냅샷 가드 `exitCode=2` 보존), ② 필수 SHA-256 형상·바이트 정수/길이·교체 후 지문·내구성 모순·외부 실행 ID 검증이 fail-closed 인지, ③ RB-189·RB-178·RB-183·RB-185 실제 입력에서 기존 수용/거부 동작이 보존되는지(`results/b01-verification.json` 23케이스).
2. **`EXT-R17-C01`**: `r16a_verify.mjs`·`r16a_budget_verify.mjs` 관측 부착이 기존 검사·detail 을 바꾸지 않았는지, v3 계약 79요구 매핑이 R17-C v2 계약의 기대값·연산자를 완화 없이 보존하는지, 격리 재실행 158/158+4/4 와 변조 10건 거부가 타당한지, 기존 v1 단언 3,348건 무회귀가 확인되는지.
3. **`EXT-R17-C02`**: 생성기 allow-list 가 결과 추종적 기대값 변경을 구조적으로 차단하는지(금액·판정·비율·상태 자동 재고정 불가), `CASES_ORACLE_MATCH` 가 F16-17 관측 최소·최대·6한계·최종 판정을 고정 독립 기준에 결박하는지, 최종 집계기 음성 대조 5건(§1.3)이 타당한지.
4. **`R17-G` 제품 알고리즘 무변경**: 제품 추적 파일 수정 0 · 재구성 tree `d98fa61f…` 일치 · 보완 파일이 저장소 밖 검증 자산임을 확인해 주세요.
5. **투명 고지(§2)** 와 잔여 한계가 정직하고 충분한지, 남은 결함·위험이 있는지.

**보고서 형식 (요청)**: 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여** 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-R17-TARGETED-FIX-001",
  "review_scope": ["EXT-R17-B01", "EXT-R17-C01", "EXT-R17-C02"],
  "approval_issued": false,
  "operationalCutoverReady": false,
  "opinion": "…",
  "findings": [],
  "infos": []
}
```

---

## 4. 회신 안내 — 의견 전용 (`approval_issued: false`)

- 회신은 **감사 의견(opinion)** 으로만 부탁드립니다. 승인·합격 판정은 요청하지 않았고 AI 는 승인 권한이 없습니다. 승인 권한은 `HK` 단독이며 제품 반영·운영 배포는 별도 승인 절차로 결정됩니다.
- 권장 회신 형식: 항목별 **ID**, **심각도**, **근거**(파일·줄·해시), **재현 방법**, **질문·권고**. 맨 마지막 요약 JSON 의 `approval_issued` 는 반드시 `false` 로 두어 주세요.
- 이 문서 또는 패키지의 어떤 필드도 승인을 뜻하지 않습니다.

---

## 5. 체크섬

- `SHA256SUMS.txt` 는 이 패키지의 `SHA256SUMS.txt` 자신과 `SHA256SUMS.txt` 생성 이후 추가되는 어떤 파일도 나열하지 않는 비순환 구성으로, 패키지 내 제외 대상(자기 자신) 외 전 파일을 나열합니다.
- 검증: `cd d03-r17-targeted-fix-b01-c01-c02-20270101 && sha256sum -c SHA256SUMS.txt` → 전건 OK.
- 민감정보 사전 스캔: `evidence/sensitive-scan.json` — `verdict: PASS_0_HITS`.
