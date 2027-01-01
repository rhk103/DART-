# D-03 전환 결속·이그레스 마감 교정 (`D03-CUTOVER-BINDING-AND-EGRESS-01`) — 결과 보고

- 작업: 외부 독립 감사 `v8.66`(`cf0862d38a2b94396635fec6ee6209d68850b6f1`) §19 권고 단위 — **EXT-PCS-B01**(금융 BLOCKER) · **EXT-PCS-OP01**(운영 안전) · **OP-G02-ROLLBACK/OS**(문서·체크리스트) · 회귀·최종 결속
- 실측 시각: 2027-01-02 00:40 ~ 01:20 (KST). 격리 일회용 PG 18.7 클러스터 전부 폐기(disposal true).
- **신규 후보: commit `75b90adb8a389ab85c08e732f7b1f7252b521613` · tree `c4c8e9601b77a91383f3beca7366418d99773ecf`**
  - 선행 후보 `95f2b5da282e119872f295f994d97cea930a46ad` / tree `a4257409210ab140fe37a0636a034d30a54b0cfa` 를 격리 저장소에서 **단계별 tree 해시 일치로 재현** 후 교정 적용(§1).
  - 증분 패치: `02-PCS-B01-INCREMENTAL-PATCH.diff` — 63,053 B · sha256 `4d08b653bdb88977dc6f8bd79754448869d040e67ef6a82c5e09bb1d5694bd49` (9파일 A3/M6/D0 +811/−30)
  - 빌드: API dist 198파일 manifest sha256 `00f469f88dd48d2caa09ce852f18aafcaac10d8baff684fa3271da60eca66d13` (stamp `version=20270102-0103 commit=75b90adb buildTime=2027-01-02T01:03:33+09:00`) · Admin dist 104파일 manifest sha256 `e4163111cf394a805cdffa1258840ea755448decc4b78c42255ff99f5a104dab` · tsc 3종 rc 0
- 경계: `/workspace/dart` 무수정 · 운영 DB 무접촉(읽기전용 보존 덤프 사본만) · Oracle VM 무변경 · live firewall/systemd/cron 무변경 · 텔레그램 실발송 0 · 외부 DART 수집 0 · **push 없음(로컬 패키지 전용)** · `d03_only: true`, `iaas_mixed: false`, `approval_issued: false`, `operationalCutoverReady: false`

## 0. 판정 요약

| 항목 | 결과 | 근거 파일 |
|---|---|---|
| **EXT-PCS-B01** 확정 발행·철회 근거 인스턴스 배타 귀속 | **PASS — PCS-E01~E08 8/8** · E01 반례 종전 2건/120억 → 신규 0건/0원 | `03-PCS-E01-E08-VERIFICATION.json`, `02c-TRANCHE-KEY-CONTRACT-EVIDENCE.json` |
| **EI-P01~P06 + EI-P04 교정** | **PASS** — 규칙 단독 29/29 (EI-P04 양성 대조 유지 + EI-P04b 음성 회귀 + 반려 fixture 보존) | `07-EI-P01-P06-VERIFICATION.json` |
| **EXT-PCS-OP01** 최초 기동 전 무발송 정책 고정 | **PASS** — 마이그레이션 직후 `true`, 재적용 후 `true`, 기동 전 가드 fail-closed | `04-OP01-SUPPRESSION-VERIFICATION.json` |
| **OP-G02-ROLLBACK** 통제된 서비스 중지 절차 | **문서 확정** — SELECT 전용 롤백(stats 500) 폐기 · 서비스 중지→확인→증거 보존→드롭인 원복 | `06-OP-G02-EGRESS-ROLLBACK-CONTROL.md` |
| **OP-G02-OS** 실제 OS 이그레스 실증 | **미실행 — 승인 창 체크리스트(NET-01~04)** · PASS 주장 없음 | `06-OP-G02-EGRESS-ROLLBACK-CONTROL.md`, `06b-OP-G02-OS-CUTOVER-CHECKLIST.json` |
| **FIN-DIFF delta vs 95f2b5da** | **변경 0행** — 2,003행/842사, 양쪽 모두 1,755/248 · 44,315,070,069,675원 | `08-FIN-DIFF-DELTA-VS-95F2B5D.json` |
| 회귀 | **PASS** — API 263/263 · Admin 378/378 · R17-G 417/417 · golden63 0/0 · 규칙 단독 29/29 (합 1,058, 실패 0) | `09-REGRESSION-RESULTS.json` |
| 익명화 | **`PASS_0_HITS`** · `SHA256SUMS.txt` | `05-SENSITIVE-SCAN.json`, `PASS_0_HITS` |
| 비차단 문서 정합성 N01~N04 | **정정 완료** | §7 |

## 1. 후보 정체성 · 선행 후보 재현 · 산출물 바인딩 (`02b-CANDIDATE-IDENTITY.json`)

`/workspace/dart`(base `2d06f523…`, tree `95eee996…`)의 격리 아카이브에서 다음 순서로 **각 단계 tree 해시를 일치**시켜 선행 후보를 재구성한 뒤 이번 교정을 적용했다.

| 단계 | 적용한 것 | tree | 비고 |
|---|---|---|---|
| base | `/workspace/dart` HEAD | `95eee996c889d0c798efe51148efaf2d13bf49b8` | 원본 무수정 |
| R17-G | 누적 패치 `48682700…d076` | `d98fa61f623b9381c7f5689dc76ec7eb84b0a403` | 일치 확인 |
| 결합+FC-01 | Track D DELTA2 full `8e4ef296…` 3-way 결합(충돌 2파일 `routes/admin/reports.ts`·`routes/public.ts` 는 게시 closeout diff 로 복원) + FC-01(게시 closeout diff; 마스킹 34파일은 비마스킹 R17/TrackD 패치에서 원문 복원) | `f1c8c5c1596b2bb69f206cdb880cf3e992f2a50a` | `d31d46f` 동등 |
| FC02-A | 증분 패치 `d828b2a5…` | `dd7bbeec24dd8422c2d22c425a6af4334c8cdbfe` | `f19c3d8` 동등 |
| A1 | 증분 패치 `0a26611c…` | `a4257409210ab140fe37a0636a034d30a54b0cfa` | **선행 후보 `95f2b5d` 와 동일 tree** |
| **PCS-B01+OP01** | **`02-PCS-B01-INCREMENTAL-PATCH.diff`** | **`c4c8e9601b77a91383f3beca7366418d99773ecf`** | **신규 후보 `75b90adb…`** |

- 변경 9파일: `capital-ledger-store.ts`, `disclosure-eligibility.ts`, `disclosure-dispatch.ts`, `index.ts`, `d03-fc02-a1-establishment-rule.test.mjs`, `track-a-eligibility-api.test.mjs`, 신규 `d03-pcs-b01-event-binding.test.mjs`, 신규 `d03-pcs-op01-suppression-default.test.mjs`, 신규 `lib/db/migrations/2027-01-01-d03-v856-track-c-idempotency.sql`.
- 후보 tree 목록 sha256 `866a1cab2d122ca5af0344ba6db4b602631ac5498534e629bac22e18ad8873b1` · 추적 1,520파일.
- API/Admin dist manifest·주요 산출물 sha256 은 `02b-CANDIDATE-IDENTITY.json` 에 수록. Admin 은 소스 무변경이며 최종 후보 작업공간에서 재빌드했다(원본 `index.html` sha256 `bcb40960…` 동일, 재빌드 manifest 는 `e4163111…`).

## 2. EXT-PCS-B01 — 확정 발행·철회 이벤트의 인스턴스 배타 귀속

### 2.1 원인 (v8.66 §4~§5)

종전 SQL 은 `e.tranche_key = KIND:round OR (round_instance>1 AND e.tranche_key = KIND:round#n)` 이었다. 그래서 비인스턴스 `CB:6` settled 발행 이벤트 1건이 같은 회차의 **모든 인스턴스**에 성립 근거를 공급했고, 기존 EI-P04 양성 fixture(6회차 #1 50억·#2 70억 + `CB:6` settled 70억 1건)는 두 인스턴스를 모두 소비(120억)하도록 기대했다.

### 2.2 키 계약 확인 (`02c-TRANCHE-KEY-CONTRACT-EVIDENCE.json`)

- 생성부 `capital-ledger-extract.ts:trancheKeyOf(kind, roundNo, instance)`: 인스턴스 1 → `KIND:round`, 2 이상 → `KIND:round#n`. `assignEventInstances` 는 선택 인스턴스가 2 이상일 때만 `#n` 접미사를 붙이고, 1이면 기본 키를 유지한다. `resolveEventTrancheKeys` 도 같은 규칙으로 조립한다.
- 보존 덤프(2027-01-01 12:57 KST, sha256 `01268e67…c4a`) 실측: 다중 인스턴스 회차 **47그룹**에서 settled issuance 이벤트 **3건 모두 인스턴스 접미사(#2)**, 비인스턴스 키 발행 이벤트 **0건**. 비인스턴스 철회는 1그룹 2건(두 인스턴스 모두 이미 `withdrawn`), 인스턴스 접미사 철회 1그룹 1건.
- 따라서 v8.66 §6.2 의 첫 번째 경로(키 계약 확정 → 배타 귀속)를 적용하되, 철회는 업무 의미를 분리했다.

### 2.3 교정 내용

- **확정 발행(긍정 근거)** — `ECONOMIC_IDENTITY_ESTABLISHMENT_SQL_COLUMNS` 를 배타 일치로 교체:
  `e.tranche_key = CASE WHEN coalesce(t.round_instance,1) <= 1 THEN KIND:round ELSE KIND:round#n END`.
  비인스턴스 `CB:6` 은 인스턴스 1에만 귀속되고, 인스턴스 2 이상은 `#n` 전용 키만 본다. 다른 인스턴스의 근거를 재사용하지 못한다.
- **철회(부정 근거)** — 인스턴스 전용 키(`CB:6#2`)는 그 인스턴스에만 귀속한다. 다중 인스턴스 회차의 비인스턴스 철회(`CB:6`)는 과거 인스턴스 미할당 데이터일 수 있어 **귀속 불명으로 보아 그 회차 모든 인스턴스에 철회 근거로 계상**한다(임의 무시 후 긍정 확정 금지).
- **결측·비정상 방어** — `trancheObligationEstablishmentProven` 은 발행·철회 수를 **명시적 유효 비음수 정수**만 인정한다. NULL·undefined·음수·소수·NaN·비정상 문자열은 0건으로 간주하지 않고 fail-closed(`UNRESOLVED` → `HOLD_ECONOMIC_IDENTITY`). 로더 매퍼도 NULL 을 null 로 유지한다. 신규 DDL 0.

### 2.4 PCS-E01~E08 결과 (`03-PCS-E01-E08-VERIFICATION.json`) — 8/8 PASS

| ID | fixture | 확인 결과 |
|---|---|---|
| **PCS-E01** | 50억 #1·70억 #2 원장 + `CB:6` settled 70억 1건 | SQL #1=1·#2=0 → `UNRESOLVED` → **두 채무 모두 보류, 확정 소비 0·잔액 합 0** (120억 소비 금지). 같은 합성 fixture 실측: 종전 SQL+선행 후보 **2건/120억 소비** → 신규 **0건/0원** |
| **PCS-E02** | `CB:6`(인스턴스1)와 `CB:6#2`(인스턴스2)에 정상 근거 각각 | 양쪽 1건 → `DISTINCT_OBLIGATION` → **두 채무 정상 소비, 소비 합 120억** |
| **PCS-E03** | `CB:6#2` 에만 확정 발행 | #1 카운트 0·#2 1 → #1 이 #2 근거 재사용 안 함 → `UNRESOLVED`, 소비 0 |
| **PCS-E04** | 3개 인스턴스에 비인스턴스 `CB:6` 1건 | #1=1·#2=0·#3=0 → 모든 쌍 `UNRESOLVED`, **다중 확정 0**, 3건 모두 보류 |
| **PCS-E05** | 인스턴스 전용 철회 `CB:6#2` | #1 철회 0·#2 철회 1 → #1 성립 증명 true·#2 false, 해당 근거만 #2 에 정상 귀속 |
| **PCS-E06** | 비인스턴스 철회 `CB:6`(다중 인스턴스) | #1·#2 모두 철회 1로 계상 → 양쪽 성립 false, **임의 무시 후 긍정 확정 금지** |
| **PCS-E07** | 철회·발행 조회값 누락·비정상 | null/undefined/NaN/음수/소수/문자열 오류/불리언 등 전부 fail-closed false, 명시적 유효 정수(0, 1, "0", "1")만 인정 |
| **PCS-E08** | 정상 독립 이벤트 2건(`CB:8`·`CB:8#2`) → `CB:8#2` 제거 | 제거 전: SQL·JS 2건 소비(70억)·기업 요약 70억·오버행 70억·공개 API 인스턴스 [1,2]·최종 렌더 두 인스턴스 표시. 제거 후: **SQL·JS 0건, 요약 balance 0/held 2/confirmed false, API 목록 제거·heldCount 2, 최종 렌더 "미상환 내역 확인 불가"** — 전 경로 동시 확정 해제 |

### 2.5 EI-P04 교정 (`07-EI-P01-P06-VERIFICATION.json`)

- 반려된 fixture 는 삭제하지 않고 **`track-a-eligibility-api.test.mjs` 의 음성 회귀(EI-P04 반려 fixture 보존)** 로 유지: 6회차 50억/70억 + `CB:6` settled 70억 1건 → 두 인스턴스 모두 보류.
- 규칙 시험: `EI-P04` 는 인스턴스별 배타 확정 근거가 각각 있는 **양성 대조**로 유지, `EI-P04b`(단일 `CB:6` 공유 → `UNRESOLVED`·소비 0) **음성 회귀** 추가.
- E2E 양성 대조 추가: 8회차 2건 발행결정 + `CB:8`·`CB:8#2` 각각 → 공개 API `ledgerBonds` roundNo `[1,8,8]`, 8회차 인스턴스 `[1,2]`, `ledgerBondsHeldCount` 9.
- 규칙 단독 2파일 **29/29 PASS** (기존 28 + EI-P04b 1).

## 3. EXT-PCS-OP01 — 최초 기동 전 Telegram 무발송 정책 고정 (`04-OP01-SUPPRESSION-VERIFICATION.json`)

- **Track C 마이그레이션** `migration/2027-01-01-d03-v856-track-c-idempotency.sql` (repo `lib/db/migrations/…`, sha256 `24cd9e945e36e3b3d884d5348254477db8803923b480e0c9e6a5b3e393b8fde7`): `dart_delivery_policy.suppress_telegram` 기본값·초기 행을 **`true`** 로 변경(종전 false). `ON CONFLICT (id) DO NOTHING` 이라 재적용해도 초기 `true` 유지, 운영자 명시 해제값도 덮지 않음. 가산형 DDL 구조·인덱스는 그대로.
- **기동 전 가드**: 유닛 환경 `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` 이면 앱(`index.ts`)이 봇 기동 전 `assertCutoverTelegramSuppressed()` 로 정책 행을 **직접 조회**한다. 행 존재 + `suppress_telegram === true` 만 통과, `false`·행 누락·조회 실패는 `process.exit(1)`(서비스 기동 중지). 이 가드는 정책 행을 새로 만들지 않는다. `ensureDisclosureDispatchSchema` 는 `ON CONFLICT DO NOTHING` 으로 기존 `true` 를 덮지 않는다. `getTelegramDeliveryPolicy` 는 행 누락/조회 실패를 계속 fail-closed 억제로 처리한다.
- **전용 시험** `d03-pcs-op01-suppression-default.test.mjs`: 마이그레이션 직후 `true` · 재적용 후 `true` · 재기동 조회 `true` · 스키마 보장 후 `true` 유지 · 가드는 true 만 통과하고 false/행 누락은 `CutoverTelegramSuppressionError` — **2/2 PASS**.
- 격리 PG 18.7 실측: 마이그레이션 직후 `{id:1, suppress_telegram:true}`, 재적용 후 `true`, 운영자 false 후 재적용 시 `false` 유지(정책 덮지 않음).
- 정직 기록: 회귀 하네스는 새 마이그레이션 적용 직후 **일반 모드 발송 회귀 시험군**을 위해 정책을 false 로 전환해 기존 발송 시험을 실행한다. 제한 실가동 초기값 `true` 자체는 위 OP01 시험이 별도로 증명한다. (하네스 동작은 `09-REGRESSION-RESULTS.json dbFixture` 에 명시.)

## 4. OP-G02-ROLLBACK & OP-G02-OS (`06-OP-G02-EGRESS-ROLLBACK-CONTROL.md`, `06b-…CHECKLIST.json`)

- **반려된 롤백 폐기**: SELECT 전용 계정 구버전 기동은 `/api/public/stats` 500 으로 부적합, 자격증명 없는 구버전도 `dart_collection_runs`·`dart_power_map_disclosures` 내용을 갱신 → "구버전 완전 읽기 전용" 주장 철회.
- **통제된 서비스 중지 롤백(기본 대체 복구 경로)**:
  1) `systemctl stop dart-monitor` → 2) 중지 확인(`is-active` inactive, MainPID 0, `:3000` 리스닝 없음) → 3) **DDL DROP/UPDATE/DELETE·백필·자동 전체복구 금지**, 가산 스키마·전달 증거·큐(queued/failed/delivery_unknown/sent/skipped·억제분) 보존 및 전·후 지문 기록 → 4) 적용했던 이그레스 드롭인 원복(`rm 90-d03-egress-deny.conf` + `daemon-reload` + `show` 확인) → 5) **중지 유지 + 원인 교정 후 검증된 신규 후보 재전환**(기본) / 구버전은 승인된 쓰기 범위가 있을 때만(쓰기 2테이블 명시) → 6) 기록.
- **OP-G02-OS 체크리스트**: 모드별 요구(복구·점검 전면 차단 / 제한 실가동 수집 허용·Telegram 독립 차단 / 전체 실가동 별도 승인), **NET-01~04**(비루프백 IPv4·IPv6 차단, 로컬 API·DB, 제한 실가동 승인 경로만 허용·Telegram 차단, 재기동·자식 유지), 통제 대조군으로 정책 차단과 네트워크 장애 구분, 실제 Telegram 발송 0. **이 라운드는 OS 실행을 하지 않았고 PASS 로 주장하지 않는다** — 승인 전환 창 전용.
- OP01 무발송 고정 순서(마이그레이션→정책 true 확인→가드 환경→기동)를 문서 §4에 통합.

## 5. FIN-DIFF delta vs 95f2b5da (`08-FIN-DIFF-DELTA-VS-95F2B5D.json`)

보존 덤프(2027-01-01 12:57 KST, sha256 `01268e67e414a4f2c791703940503ed1f43879d03bd3ed4e75e6f65564e89c4a`)의 격리 복원 사본에서 선행 후보(종전 비인스턴스 매칭 SQL + A1 판정)와 신규 후보(배타 귀속 SQL + fail-closed 판정)를 각각의 실제 빌드 모듈로 같은 **2,003행·842사**에 실행했다.

| 지표 | 선행 후보 `95f2b5da` | 신규 후보 `75b90adb` | 차이 |
|---|---:|---:|---:|
| 적격행 / 보류행 | 1,755 / 248 | 1,755 / 248 | **0** |
| 확정 가능 미상환 | 44,315,070,069,675 | 44,315,070,069,675 | **0** |
| 원장 요약 상태 complete/partial/held | 682 / 132 / 28 | 682 / 132 / 28 | **0** |
| 중복 그룹 / 구성원 (전원 보류) | 21 / 42 | 21 / 42 | 유지 |
| 사건 수 SQL 차이 행 | — | — | **0행** |
| 행 판정 변경 | — | — | **0행** |

- 감사 v8.66 수치(보존 덤프 기준 1,755/248 · 44,315,070,069,675원 · 상태 682/132/28)를 신규 후보가 그대로 재현한다.
- 기존 26행·1,175,255,482,019원(종전 OR→보류) 영향은 이번 교정으로 달라지지 않는다(선행 후보와 신규 후보 동일).
- 상태 전이 교차표(EXT-PCS-N04 정정): `complete→partial 3 · complete→held 1 · partial→held 1`(나머지 대각 유지) → complete 686−4=682 · partial 130+3−1=132 · held 26+1+1=28 (산술 일치).

## 6. 회귀 · 빌드 (`09-REGRESSION-RESULTS.json`)

| 묶음 | 파일 | 테스트 | 통과 | 실패 |
|---|---:|---:|---:|---:|
| API 표적(신규 PCS·OP01 포함) | 32 | **263** | **263** | 0 |
| Admin 전체 | 63 | 378 | 378 | 0 |
| R17-G 지정 | 27 | 417 | 417 | 0 |
| golden63 | 63문서 | — | 변경 0/0 | 0 |
| 규칙 단독(2파일) | 2 | 29 | 29 | 0 |

- 합계 **1,058 테스트, 실패 0** (기존 1,047 + 신규 11: PCS-E01~E08 8 + OP01 2 + EI-P04b 1).
- tsc(libs·api·admin) rc 0, API/Admin 빌드 rc 0. 모든 시험은 일회용 PG 18.7 클러스터에서 실행·폐기 완료.
- golden63 기준선 sha256 `02534ba797e8a96c75c68218d814d928176c400d5b91479b4d778c3988135be8` 동일.

## 7. 비차단 문서 정합성 정정 (EXT-PCS-N01~N04)

- **N01 — 마이그레이션 시간 표기**: 이번 보고서는 마이그레이션 소요시간을 산문에 별도 기재하지 않고 실측 JSON(`04-OP01…` 등)의 값만 인용한다. 이전 패키지 보고서(109/62ms)와 결과 JSON(106/113ms)의 차이는 원인 미확인으로 남기며 문서 정정으로 종료한다(정상 종료·데이터 보존은 제출 증거로 확인됨).
- **N02 — 인덱스 수 구분**: Track C 마이그레이션의 인덱스는 **최종 존재 확인 4개** = **실제 신규 생성 3개**(delivery identity g0 unique, delivery identity unique, delivery_unknown idx) + **기존 재사용 1개**(`dart_disclosures_status_dispatch_idx`, 이미 존재해 IF NOT EXISTS 로 건너뜀).
- **N03 — 선행 tree 재현 설명**: 적용 전후 tree 를 단계별로 구분해 §1 표에 명시했다. base `95eee996` → R17-G 후 `d98fa61f` → 결합/FC-01 후 `f1c8c5c1` → FC02-A 후 `dd7bbeec` → A1 후 `a4257409` → 이번 교정 후 `c4c8e960`.
- **N04 — 상태 전이 산술**: §5 교차표 참조. 이전 요약의 "complete→held 2, partial→held 0" 표기가 누락한 `complete→held 1·partial→held 1` 을 자동 교차표로 정정했다(보류로 이동한 총 2사는 동일, complete 감소 −4 와 partial 증가 +2 가 정확히 맞는다).

## 8. 경계 · 부작용 없음 · 익명화

- `/workspace/dart` 쓰기 0 · `rhk103/dart`·`rhk103/DART-` 쓰기 0(**push 안 함**) · 운영 DB 무접촉 · Oracle VM 무변경 · live firewall/systemd/cron 무변경 · 텔레그램 발송 0 · 외부 DART 수집 0.
- 임시 일회용 PG 클러스터 전부 폐기(disposal true) · 격리 작업 사본·임시 소비자 출력 삭제(§10). 산출물에는 실제 회사명·접수번호·corp_code·chat id·비밀 없음(지문만).
- `05-SENSITIVE-SCAN.json`: 2층 스캔(식별자 집합 + PII/비밀 패턴) **`PASS_0_HITS`**, 자체 산출물 2차 재스캔 0, `SHA256SUMS.txt` 포함 전 파일 본 검사. `SHA256SUMS.txt` 는 자기 자신을 제외한 게시 파일 전수를 커버한다.

## 9. 남긴 것 · 다음 단계

- **OP-G02-OS 실제 OS 이그레스 차단 실증**은 승인된 전환 창에서만 가능(이번 라운드 미실행·PASS 아님). NET-01~04 체크리스트와 통제된 서비스 중지 절차를 확정했다.
- **HK 승인 없음**: `approval_issued: false`, `operationalCutoverReady: false`, `execution_authorized: false`. 제한 실가동은 별도 심사·승인 대상이다.
- 구버전 완전 읽기 전용 개발은 추가하지 않는다(v8.66 §13.3). 통제된 서비스 중지가 기본 대체 복구 경로이며 HK 수용 여부가 전환 승인에서 확인돼야 한다.
- 패키지 push 는 하지 않았고, 게시 여부는 main/HK 판단에 맡긴다.

## 10. 파일 목록

- `00-REPORT.md` · `01-AUDIT-REQUEST.md`
- `02-PCS-B01-INCREMENTAL-PATCH.diff` · `02b-CANDIDATE-IDENTITY.json` · `02c-TRANCHE-KEY-CONTRACT-EVIDENCE.json`
- `03-PCS-E01-E08-VERIFICATION.json` · `04-OP01-SUPPRESSION-VERIFICATION.json`
- `05-SENSITIVE-SCAN.json` · `PASS_0_HITS` · `PASS_0_HITS.json` · `SHA256SUMS.txt`
- `06-OP-G02-EGRESS-ROLLBACK-CONTROL.md` · `06b-OP-G02-OS-CUTOVER-CHECKLIST.json`
- `07-EI-P01-P06-VERIFICATION.json` · `08-FIN-DIFF-DELTA-VS-95F2B5D.json` · `09-REGRESSION-RESULTS.json` · `00-CASE-MANIFEST.json`
- `migration/2027-01-01-d03-v856-track-c-idempotency.sql`
- `scripts/` — `closeout-db-guard.mjs`, `closeout-egress-guard.mjs`, `run-regressions.mjs`, `pcs-consumer.mjs`, `findiff-delta.mjs`, `collect-evidence.mjs`, `anonymization-scan-pregate.mjs`
