# D-03 FINAL-DELTA-02-MINIMAL — EXT-FD-M01 · EXT-FD-V01 · EXT-FD-V02 표적 보완·안전 검증 보고서

- 작업일: 2027-01-02 (KST)
- 승인: `[#187854]` ① `D-03 v8.71` 잔여 표적 보완 (`D03-FINAL-DELTA-02-MINIMAL`)
- 감사 원문: `/workspace/downloads/d03-v871-final-delta-01-audit-reply-20270102.txt` (§4.5, §6.2~§6.5, §7.2, §11.2)
- 작업장(격리 복제본): `/workspace/.tmp/d03-final-delta-02-20270102/repo`
- 기준선(무수정): `/workspace/.tmp/d03-final-delta-01-20270102/repo` (API dist manifest `1737ec53efc12adc26eafeff283a49ce532b05db121a5cb545e328a958f2d338`, 198파일 — 재확인)
- 경계: 운영 `dart2` 변경 0회 · 운영 DB 변경 0회 · 텔레그램 실발송 0회 · `rhk103/dart`·`rhk103/DART-`·`/workspace/dart` 접촉 0회 · 시험 중 외부 네트워크 요청 0회(전역 fetch 가드) · 하드코딩(회사명·접수번호·금액 예외) 0건.
- 이 작업의 산출물은 **로컬 저장, 게시 보류**다.

---

## 1. 결과 요약

| 항목 | 결과 |
|---|---|
| `EXT-FD-M01-A` 정정항목 전체 후보 수집 | **PASS** — 정정항목별 조기 반환 제거, 모든 정정행의 숫자 단독 칸·문장형 후보를 한 집합에서 1회 결정 |
| `EXT-FD-M01-B` 상태 보존·충돌 폴백 금지 | **PASS** — `absent / wrong-round / conflict / resolved` 보존, `conflict`는 하위 `priceAdjustment`·표·열형·본문·평문으로 재승격 금지 |
| `EXT-FD-M01-C` 회차 귀속(일반 사채 문구 개재) | **PASS** — `제2회 전환사채의 …`·`제2회(무기명식) …`도 회차 귀속, 타 회차면 배제 trace(`correction-other-round`) |
| `EXT-FD-V01` 운영 프로파일 수신자 결속 | **PASS** — `DART_TELEGRAM_RECIPIENT_BINDING_SHA256` 신설. 정책 근거 전멸 시에도 전송 0, 단일 허용 목록 대상 교체 시 지문 불일치 차단 |
| `EXT-FD-V02` AFTER_MISSING 저장 왕복 | **PASS** — 임시 폐기 PG에서 저장→재조회→병합 왕복: 과거값 재승격 0(FD-06), 정상 형제 보존(FD-07·08), 근거 셀·결정 상태 보존 |
| 필수 표적 시험 `FD-01..FD-10` | **10/10 PASS** (파일 내 FD-GUARD·FD-05c 포함 **12/12**) — FD-01..05·09·10은 수정 전 반례 재현 확인 후 PASS |
| 기존 스위트 | PB **7/7** · TG-02 **16/16** · C1C3 **18/18** · C1C4 **15/15**(PC-07 단정 강화) · API 표적 **331/331**(37파일, 기존 319 + 신규 12) · R17-G **417/417**(27파일) 전부 `rc 0` |
| golden63 | 직전 빌드(`1737ec53`) 대비 **63/63 동일, 신규 변동 0** |
| 990건 오프라인 재파싱 | 990/990 ok · 예외 0 · `failed 0` · `fetchBlocked 0` · 직전(`1737ec53`) 대비 **변동 0행** |
| 타입 검사 | `tsc` libs / API / Admin 모두 `rc 0` (로그 0바이트) |
| API 클린 빌드 | 198파일, manifest SHA-256 **`1f2651c5b5f2b754f263e06f7bb98881176f7ede792da7439de3c979a3e068f4`** (`version=20270102-1917`, `commit=d03-fdelta02`, `buildTime=2027-01-02T19:17:11+09:00`) |
| 민감정보 스캔 | **`PASS_0_HITS`** |

변경 파일(4개, 소스 2 + 시험 2; 소스 합계 **+233 −56**):

| 파일 | 변경 |
|---|---|
| `artifacts/api-server/src/dart-bot/parse/structured-fields/conversion.ts` | +146 −49 `PriceResolution` 상태 보존, 정정항목 전체 후보 수집·1회 결정, 숫자 단독 칸 역할 행 판정, 회차 귀속 일반 문구 허용, 충돌 폴백 차단 |
| `artifacts/api-server/src/dart-bot/telegram.ts` | +87 −7 운영 결속 env·지문·판정(`recipient_binding_mismatch`, `recipient_binding_invalid`)·기동 가드, 정책 파일 계약 상수·문서(`root:opc`, `0640`) |
| `artifacts/api-server/test/d03-final-delta-02.test.mjs` | +624 신규 — FD-GUARD · FD-01..FD-10 · FD-05c (12시험) |
| `artifacts/api-server/test/d03-parser-c1c4-final-delta.test.mjs` | +6 −2 PC-07 결정 객체 존재·상태(`undetermined`)·사유(`after-missing-scoped-guard`) 단정 (v8.71 §7.3 MINOR 권고) |

패치: `/workspace/downloads/d03-final-delta-02-patch-20270102.diff` (1109줄)

---

## 2. EXT-FD-M01 (§6.2~§6.5) — 전환가액 후보 경합·상태 보존·회차 귀속

### 2.1 수정 전 결함 (기준선 `1737ec53` 재현 — `scripts/probe-before-fix.mjs`)

실제 제품 `parseReportDocumentHtml()` 경유, 합성 정정 공시(문서 회차 11회/1회/2회)로 재현:

| 시험 | 입력 | 수정 전 기준선 | 수정 후 |
|---|---|---|---|
| FD-01 | 11회 문서, 두 정정행 `제11회 조정 후 전환가액 2,500원` / `… 3,000원` | **2,500** (`resolved`, `correction-after`, 첫 행 조기 반환) | **null** (`conflict`, `correction-candidate-conflict`) |
| FD-02 | FD-01 행 순서 반전 | **3,000** (`resolved`) | **null** (`conflict`) |
| FD-03 | 한 정정 후 칸에 2,500·3,000 경합 + 하위 열형 표 전환가액 2,500 | **2,500** (`resolved`, `columnar-eligible` — 경합이 null로 축약된 뒤 하위 표에서 재승격) | **null** (`conflict`, 하위 표 후보 미소비) |
| FD-04a | 1회 문서, `제2회 전환사채의 조정 후 전환가액: 3,000원` | **3,000** (`resolved`) | **null** (타 회차 배제 trace `correction-other-round` / `excluded`) |
| FD-04b | 1회 문서, `제2회(무기명식) 조정 후 전환가액: 3,000원` | **3,000** (`resolved`) | **null** (동일) |
| FD-04 대조군 | 같은 문구, 문서 회차 2회 | 3,000 | **3,000** (`resolved`) — 회차 귀속 유지 |
| FD-05 | 11회 문서 같은 가격 2,500 반복 2행 / 정상 단일행 | 2,500 / 2,500 | **2,500** (`resolved`) / **2,500** (`resolved`) |

### 2.2 수정 메커니즘 (`conversion.ts`)

1. **A — 후보 전체 수집·1회 결정**: 종전 `for (item) { … if (fromAfter !== null) return fromAfter; }` 조기 반환 제거. `correctionPrice`가 모든 `correctionTableItems`의 ① 사유 칸이 라벨이고 정정 후가 숫자 단독인 칸 ② 정정 후 칸의 명시 `조정 후 …가액 : N원` 문장 후보(전 매치) ③ 60자 이하 짧은 칸의 `…가액 N` 후보를 한 배열에 모아 `resolveConversionPriceCandidates(candidates, docRound)`로 **한 번만** 결정한다. 숫자 단독 칸과 문장형 후보가 같은 경합 검사를 거친다.
2. **B — 상태 보존**: `PriceResolution = absent | wrong-round | conflict(values) | resolved(value)`.
   - `conflict` → `priceStatus="conflict"`, `reason="correction-candidate-conflict"`, 경합 값 전부를 `excluded` trace(`correction-candidate-conflict`, precedence `explicitCorrection`)로 남기고 **즉시 null 반환** — 뒤의 `priceAdjustment.after`·본문 명시가·발행 조건 표·열형 표·평문 폴백을 소비하지 않는다.
   - `wrong-round` → 타 회차 배제 trace(`correction-other-round`, `excluded`, value null)를 남기고 정상 폴백 경로만 진행(타 회차 차용 금지, 현재 회차 정상 근거는 허용).
   - `conversionUndeterminedConflict`: `correctionPrice.status === "conflict"`면 `true` — 후처리(합병보정)가 사후 확정으로 승격하지 못한다.
3. **C — 회차 귀속**: `priceRoundTokenOf(before)`를 문장 끝 고정 매치에서 **문장 경계(마침표·줄바꿈·세미콜론) 이내 후방 탐색**으로 확장. 회차 표기 뒤 가격 문구까지 사이에 숫자가 없고 남는 문구가 24자 이하면 회차를 귀속한다(`제2회 전환사채의 `, `제2회(무기명식) ` 등). `제` 없는 `N회`는 뒤에 `사채`가 이어지거나 `회차` 표기일 때만 토큰으로 본다(횟수 `3회` 오인 방지). 문맥 배제 검사(`EXCLUDED_CONVERSION_PRICE_PREFIX`)는 24자 접미에 그대로 적용한다.

### 2.3 990 재파싱에서 발견·교정한 부작용 (정직 공개)

전체 후보 수집을 켠 **첫 990 재파싱**에서 직전(`1737ec53`) 대비 새로 비워진 행 3건이 나왔다.

| 접수번호 | 문서 회차 | 직전 | 첫 수정 후 | 원인 |
|---|---:|---:|---:|---|
| 20261221000389 | 19회 | 842 | null(충돌) | 같은 정정표의 `시가하락에 따른 전환가액 조정 최저조정가액` 행 590이 사유 문장(`전환가액 확정에 따른 정정`) 때문에 가격 후보로 섞임 |
| 20261222000504 | 5회 | 1,970 | null(충돌) | `주식수` 행 1,522,842·`최저 조정가액` 1,379가 같은 사유 문장으로 후보에 섞임 |
| 20261223000335 | 7회 | 2,954 | null(충돌) | `최저 조정가액` 행 2,068이 같은 사유 문장으로 후보에 섞임 |

원인: 종전 숫자 단독 칸 조건(`reason`에 `전환가액` 포함)은 사유 **문장**이 모든 행에 상속된 정정표에서 무관한 행(주식수·비율·최저조정가액)도 후보로 잡았으나, 첫 행 조기 반환 때문에 가려져 있었다. 후보를 전부 모으자 이 행들이 경합으로 드러났다.

교정: `isConversionPriceNumericRow(field, reason)` — 항목 라벨이 `전환·행사·교환 가액[(원[/주])]`으로 끝나고 그 앞 문맥이 폐기·이론·하한(최저/최대/산정/조정 전 등)이 아닌 **전환가액 역할 행**일 때만 숫자 단독 칸을 후보로 본다(사유 칸 자체가 `전환가액 (원/주)` 라벨인 서식은 사유 전체가 라벨 모양일 때만 인정 — 국보 20200226003767 계약 보존). 교정 후 990 재파싱 diff는 **0행 변동**으로 돌아왔고, 이 역할 경계를 `FD-05c`로 고정했다. 3건 모두 직전과 같은 값(842/1,970/2,954, `resolved`)으로 복귀했다.

---

## 3. EXT-FD-V01 (§4.5) — 운영 단독 수신 정책·HK 신원 결속

### 3.1 수정 전 결함 (재현)

- 정책 출처(드롭인 env `MODE`·`REQUIRE`·`POLICY`, 정책 파일)가 **모두** 사라지면 `resolveTelegramSingleRecipientPolicy().active=false` → `evaluateTelegramAllowlist(any).allowed=true`(`not_configured`) → 모의 전송자 호출 1회. (FD-09 기준선 재현: `allowed=true`, `mockSends=1`)
- 허용 목록이 정확히 1인이기만 하면 그 사람이 승인된 HK 대상인지 보지 않는다. 단일 목록을 다른 한 사람으로 바꾸면 통과: `MODE=SINGLE_ONLY`+`REQUIRE=1`+목록=다른 한 명 → `allowed=true`, `mockSends=1`. (FD-10 기준선 재현)

### 3.2 수정 메커니즘 (`telegram.ts`)

- 신규 env **`DART_TELEGRAM_RECIPIENT_BINDING_SHA256`** — HK 승인 수신자의 지문 `sha256("dart-telegram-recipient-v1:" + 정규화 chat_id)` 64hex. 원문 chat_id는 값·로그·오류·판정 결과에 남기지 않는다.
- 이 값은 **정책 드롭인이 아닌 서비스 유닛 본문**(`/etc/systemd/system/dart-monitor.service` `[Service]`)에 둔다 — 드롭인·정책 파일이 통째로 유실돼도 남는 출처다. (현 dart2 주 유닛은 `User/Group/WorkingDirectory/ExecStart`만 있고 `Environment`가 없어, 종전에는 전 유실 시 열린 상태가 됐다.)
- 결속 값이 설정돼 있으면:
  1. 그 자체로 단독 수신 요구 활성(`singleOnlyMode=true`, `active=true`, `source="binding"`) → 정책 근거 전멸 시에도 허용 목록 미설정/빈 목록/복수 목록은 기존 fail-closed 사유로 차단.
  2. 허용 목록이 정확히 1개이고 실제 목적지가 그 항목일 때, **그 항목의 지문이 결속 값과 일치**해야 허용. 불일치 → `allowed=false`, `reason="recipient_binding_mismatch"`, `recipientBindingMatched=false`.
  3. 기동 가드(`assertCutoverTelegramAllowlistConfigured`)도 단일 항목 지문 불일치면 `CutoverTelegramAllowlistError`로 기동 차단(API 서버 `index.ts`·CLI `cli-collector.ts`가 같은 활성 판정을 쓰므로 자동 적용).
  4. 형식 오류(64hex 아님) → `configError="recipient_binding_invalid"` → `single_recipient_policy_config_error` 전면 차단.
- 결속 값이 없으면 종전 동작 그대로(기존 PB·TG-02 시험 무변경 통과).

### 3.3 오늘 dart2 실제 배포 증거 (운영 정책 파일 계약 `root:opc 0640`)

출처: `/workspace/.tmp/d03-publish-deploy-20270102/logs/` (step2·step3c·step3c2·step3d·step3e·step3f)

- step2 (09:11Z): `/etc/dart/telegram-single-recipient.policy` 를 `mode=600 owner=0:0 size=12 tokens=SINGLE_ONLY` 로 설치, 드롭인 `zz-b3-single-recipient-policy.conf`(600 root:root)로 `DART_TELEGRAM_SINGLE_RECIPIENT_POLICY=SINGLE_ONLY` 추가. 유효 env: `ALLOWLIST_MODE=SINGLE_ONLY`, `CUTOVER_REQUIRE_ALLOWLIST=1`, `CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=0`, allowlist 1인.
- step3c (09:14:50Z 재기동): 서비스 `User=opc` 가 정책 파일을 읽지 못함(`EACCES`) → **`policy_file_invalid` 40회 · `startup_blocked` 40회 · `exit-code` 실패 20회** → `failed` (fail-closed로 기동·전송 모두 차단, 청크 수 변동 0: 2762 → 2762, `chunks_created_since_restart=0`).
- step3c2 (09:20:12Z): `policy_before=600 root:root 12`, `opc_can_read_before=false` → **`policy_after=640 root:opc 12`, `opc_can_read_after=true`, `policy_tokens_as_opc=SINGLE_ONLY`**. `etc_dart=755 root:root`. reset·start 후 `active/running mainpid=1440100 nrestarts=0`, healthz `200` (`version=20270102-1739 commit=d03-fdelta01`).
- step3d (09:23:52Z): 기동 가드 1회 `"Limited cutover startup: Telegram single-recipient allowlist verified"` — `allowlistSize=1, singleOnly=true, policySource="policy_file", policyFilePresent=true`; 실시간 사이클 `responseCount 0 found 0 selected 0 sent 0`; `chunk_sent_log_count=0`; `zz-b2-allowlist.conf` 600 root:root, `zz-b3` 600 root:root, 정책 파일 640 root:opc.
- step3f (09:36:38Z, 15분 뒤): `active/running mainpid=1440100 nrestarts=0`, 사이클 2회 모두 `sent 0`, `single_recipient_verified_count=1`.

→ **운영 정책 파일 계약**: `/etc/dart/telegram-single-recipient.policy` — 소유 `root:opc`, 권한 `0640`, 내용 `SINGLE_ONLY` 한 토큰. 서비스 `User=opc`가 읽어야 하며, 읽기 실패는 정책 구성 오류로 fail-closed(기동·전송 차단)다. 코드에도 상수 `TELEGRAM_SINGLE_RECIPIENT_POLICY_FILE_CONTRACT`와 주석으로 고정했다.

### 3.4 FD-09 · FD-10 검증 (신규 시험)

- **FD-09** (정책 근거 전체 상실, 결속 값만 존재): `active=true`, `singleOnly=true`, `source="binding"`, `configError=null` → `evaluateTelegramAllowlist` = `allowed=false`, `reason="allowlist_not_configured"` → 기동 가드 throw(`is not set`), `sendTelegramMessage`/`sendTelegramChunk` 차단(모의 전송자 0회). 별도 CLI 자식 프로세스(`cli-collector.mjs`, env에 결속 값만)도 `exit 1` + `Telegram single-recipient guard blocked CLI startup (fail-closed)` + `DART_TELEGRAM_ALLOWED_CHAT_IDS is not set`, 전송 성공 로그 0. 판정 결과 문자열에 chat_id 원문·결속 지문 값이 없음을 단정.
- **FD-10** (허용 목록 단일 대상 교체): 결속 값(승인 대상 지문) + 허용 목록=다른 한 명 → 교체 대상은 `allowed=false`, `reason="recipient_binding_mismatch"`, `recipientBindingMatched=false`; 승인 대상은 `not_in_allowlist`; 기동 가드 throw(`approved recipient binding`); 모의 전송자 0회. 정상 대조군(결속=허용 목록 단일 항목)은 `allowed=true`, `recipientBindingMatched=true`, 기동 가드 통과, 모의 전송 1회. 결속이 있어도 복수 목록은 `single_only_violation`, 형식 오류 결속은 `recipient_binding_invalid`로 차단.

### 3.5 운영 적용 시 남는 후속 조치 (이 작업에서 dart2 변경 0회)

승인된 배포 단계에서만 수행한다.
1. 주 유닛 `/etc/systemd/system/dart-monitor.service` `[Service]`에 `Environment="DART_TELEGRAM_RECIPIENT_BINDING_SHA256=<64hex>"` 추가(드롭인 금지 — 드롭인 유실 시 함께 사라진다). 지문은 호스트에서 승인 chat_id 원문을 출력하지 않고 계산한다: `sha256("dart-telegram-recipient-v1:" + 승인 chat_id)`. 유닛 파일에는 해시만 적히므로 일반 사용자 열람을 막도록 유닛 파일을 `root:root 0640`으로 둘 것을 권고한다(chat_id는 10자리 내외 숫자라 해시도 열거 가능 — 원문과 같은 수준의 비밀로 취급).
2. 정책 파일은 계약 `root:opc 0640 SINGLE_ONLY` 유지(이미 640 root:opc로 복구됨).
3. 기동 로그에서 `singleOnly=true`, `policySource`(`binding` 또는 `policy_file`), `allowlistSize=1` 확인 후에만 전송 해제.

---

## 4. EXT-FD-V02 (§7.2) — AFTER_MISSING 저장·재조회·병합 최소 왕복

시험 환경: 실행마다 일회용 임시 PostgreSQL 클러스터(`scripts/closeout-db-guard.mjs`, 무작위 loopback 포트, 시험 후 폐기 — 각 실행 `disposed=true`). 운영 DB·외부 호스트 접속 없음. 실제 제품 함수 사용: `parseReportDocumentHtml` → `applyParsedStructuredToExtracted`(병합) → `persistExtracted`(저장, UPDATE) → `SELECT` 재조회. 저장 스키마 변경 없음.

| ID | 기존 저장값 | 신규 입력 | 결과 |
|---|---:|---|---|
| **FD-06** | 100,000 | 현재 회차(2회) 정정 후 공란(`-`) + ACODE `STK_CNT 100,000` + 본문 `주식수 100,000` | 파서 `newShares=null`; 결정 `conversionShares` 객체 존재·`value=null`·`status="undetermined"`·`reason="after-missing-scoped-guard"`; 근거 셀 `제2회 … afterMissing=true`, `authority=CONFIRMED`, `revisionSide=UNRESOLVED`, `numericValue=null` 보존; DB 저장값 100,000 → 병합 직후 **null**, `persistExtracted` 저장·재조회 **null**, 재조회 저장값 재병합도 **null** (과거값 재승격 0) |
| **FD-07** | 250,000 | 문서 회차 2회, 정정표 `제1회 … -` / `제2회 … 250,000`, 조건표 1회 1,000·100,000 / 2회 4,000·250,000, 조달 1,000,000,000 | 파서 `newShares=250,000`, 결정 `resolved` 250,000; 근거 셀 제1회 공란·제2회 AFTER 250,000 모두 보존; 병합·저장·재조회 **250,000 유지** |
| **FD-08** | 250,000 | 같은 회차, 정정표 `기타주식 … -` / `보통주식 … 250,000` | 파서 `newShares=250,000`, 결정 `resolved`; 기타주식 공란·보통주식 AFTER 근거 보존; 병합·저장·재조회 **250,000 유지** |

메모: 근거 셀(`financialCellEvidence`)과 내부 결정은 파싱 시점 구조(저장 스키마 비변경)이며, 왕복 시험은 같은 파싱 결과로 병합·저장·재조회해도 값·판정 의미가 보존됨을 확인했다. 저장 JSON만 남은 뒤의 재병합(판정 없는 입력)에서도 저장값이 이미 null이므로 과거값이 되살아나지 않는다.

---

## 5. 전체 회귀·정합 게이트 (최종 빌드 기준)

### 5.1 시험 스위트
| 스위트 | 결과 |
|---|---|
| `d03-ext-pb-m01-fail-closed.test.mjs` | **7/7** rc0 |
| `d03-pcs-tg02-allowlist-guard.test.mjs` | **16/16** rc0 |
| `d03-parser-c1c3-regression.test.mjs` | **18/18** rc0 |
| `d03-parser-c1c4-final-delta.test.mjs` | **15/15** rc0 (PC-07에 결정 객체 존재·`undetermined`·`after-missing-scoped-guard` 단정 추가) |
| `d03-final-delta-02.test.mjs` (신규) | **12/12** rc0 (FD-GUARD · FD-01..FD-10 · FD-05c) |
| API 표적 스위트 전체 (37파일) | **331/331** rc0 (기존 319 + 신규 12) |
| `R17-G` 27파일 | **417/417** rc0 |

### 5.2 golden63
63문서 전 필드 해시가 직전 빌드(`1737ec53`, `/workspace/.tmp/d03-final-delta-01-20270102/logs/final-golden63.json`)와 **63/63 동일** — 이번 작업 신규 변동 0.

### 5.3 990건 오프라인 재파싱 diff (기준선 `1737ec53` vs 최종 빌드)
- 이번: `disclosures 990, ok 990, failed 0, totalMs 75270, fetchBlocked 0, chosenZip 144, chosenViewer 846, attachmentOnly 0, shortText 8`
- 비교(직전 `parsed-990-new.jsonl` 대비): 990행 전수, 예외 0, 누락 0, `rowsAnyFieldChanged = 0`, 필드 변동 없음, `newlyEmptied 0`, `newlyFilled 0`.
- golden63·990은 파서 번들 `dist/dart-bot/dart-client.mjs`(sha256 `99c5856d156f1a1df4547cc01e91a747499e0f2caa67de05b43cfe5bc8e82acd`) 기준이며, 이 번들은 마지막 재빌드에서도 바이트 동일하다(동일 결과 적용).
- (참고: 후보 수집 확장 직후 중간 실행에서 3행 변동이 있었고 §2.3 역할 행 교정 후 0행으로 복귀했다.)

### 5.4 타입 검사·빌드·dist 결속
- `tsc --build`(libs) `rc 0`, `artifacts/api-server tsc --noEmit` `rc 0`, `artifacts/dart-admin tsc --noEmit` `rc 0` — 로그 0바이트.
- API 클린 빌드: `version=20270102-1917`, `commit=d03-fdelta02`, `buildTime=2027-01-02T19:17:11+09:00`
- 새 API dist manifest: **198파일**, SHA-256 **`1f2651c5b5f2b754f263e06f7bb98881176f7ede792da7439de3c979a3e068f4`**
- 기준선 dist manifest: 198파일, SHA-256 `1737ec53efc12adc26eafeff283a49ce532b05db121a5cb545e328a958f2d338` (무수정 재확인)
- 변경 소스 sha256:
  - `conversion.ts` `31dd456c7c69de264184dd8b7df83bb18ae6253ecd6e4cb19f0f33855ecbcb48`
  - `telegram.ts` `01fe2807864b2930d61cd0223f1bdd325f1fcac9382417742bf45f9ea642f4c6`
  - `d03-final-delta-02.test.mjs` `97ebf58fb8d4ec47065679665298b3e33d8c361a0dc75a7a31fa677206d7471b`
  - `d03-parser-c1c4-final-delta.test.mjs` `2bace4c83f55862b9382bec9762e68c3333433618a9c70909d64c20f3ea215e1`

---

## 6. 산출물 (로컬 저장, 게시 보류)

| 파일 | 내용 |
|---|---|
| `/workspace/downloads/d03-final-delta-02-patch-20270102.diff` | 기준선 `1737ec53` 트리 → 최종 트리 unified diff (4파일, 1109줄) |
| `/workspace/downloads/d03-final-delta-02-report-20270102.md` | 본 보고서 |
| `/workspace/downloads/d03-final-delta-02-result-20270102.json` | 기계 판독용 결과 요약 |
| `/workspace/.tmp/d03-final-delta-02-20270102/data/before-fix-repro.json` | 수정 전 반례 재현(FD-01..05·09·10) |
| `/workspace/.tmp/d03-final-delta-02-20270102/data/after-fix-repro.json` | 수정 후 동일 반례 결과 |
| `/workspace/.tmp/d03-final-delta-02-20270102/data/sensitive-scan.json` · `PASS_0_HITS.txt` | 민감정보 스캔 상세·표지 |

민감정보 스캔: 산출물 3종(diff·report·result) 전 파일에 대해 봇 토큰·GitHub/OpenAI/Google 키·JWT/Bearer·PEM·이메일·휴대폰·주민번호형·IPv4(루프백 허용)·개인 경로·자격증명 리터럴·자격증명 URL·장문 chat_id 형 패턴 2층 스캔 → 히트 0, **`PASS_0_HITS`**.

---

## 7. 잔여·한계 (정직 명시)

- 로컬 격리 교정·검증만 수행했다. 운영 `dart2` 적용·게시는 별도 승인 후 진행해야 한다(이 작업의 dart2 변경 0회).
- `EXT-FD-V01`의 운영 강제는 **주 유닛 본문의 결속 env**(§3.5)가 배포 단계에서 설치돼야 완성된다. 이 작업은 제품 코드·시험·계약 문서화까지만 수행했고 호스트 유닛은 수정하지 않았다.
- 정책 파일 계약(`root:opc 0640`)은 오늘 배포에서 실제로 복구된 상태이며, 이 작업에서 코드 상수·주석으로 기록했다.
- golden63은 직전 빌드 대비 신규 변동 0이다(기존 한진·에이팩트 2건 개선분은 그대로 포함).
- 990건은 기존 오프라인 표본 `sample-990` 기준이며, 운영 DB 전체 재파싱·반영은 범위 밖이다.
- `EXT-FD-M01`에서 숫자 단독 칸의 역할 행 판정은 항목 라벨 끝 토큰 규칙(§2.3)을 쓴다. 표기가 전혀 다른 라벨 서식이 새로 발견되면 990/골든 회귀로 드러난다(현재 변동 0).
- `EXT-FD-V02`의 근거 셀·결정 상태는 파싱 시점 구조(저장 스키마 비변경)이며, DB 왕복은 `extracted` JSON 기준으로 검증했다.
