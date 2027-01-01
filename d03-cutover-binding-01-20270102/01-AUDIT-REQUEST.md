# D-03 전환 결속·이그레스 마감 교정 — 외부 독립 감사 요청

- 제출일: 2027-01-02 (KST)
- 작업명: `D03-CUTOVER-BINDING-AND-EGRESS-01` — 외부 감사 `v8.66`(`cf0862d38a2b94396635fec6ee6209d68850b6f1`) §19 권고 단위 이행
- 선행 후보: commit `95f2b5da282e119872f295f994d97cea930a46ad` · tree `a4257409210ab140fe37a0636a034d30a54b0cfa`
  (격리 저장소에서 `/workspace/dart` base `2d06f523…`(tree `95eee996…`) → R17-G 누적 패치 `48682700…` → Track D DELTA2 3-way 결합·충돌 2파일 복원 → FC-01 → FC02-A 증분 `d828b2a5…` → A1 증분 `0a26611c…` 순서로 **tree 바이트 동일 재현** 후 이번 교정 적용)
- **신규 후보**: commit **`75b90adb8a389ab85c08e732f7b1f7252b521613`** · **tree `c4c8e9601b77a91383f3beca7366418d99773ecf`**
- 후보 대비 변경: **9파일 (`A 3 / M 6 / D 0`, +811/−30)** — 소스 4파일 + 시험 4파일 + Track C 마이그레이션 SQL 1파일
- 증분 패치: `02-PCS-B01-INCREMENTAL-PATCH.diff` (63,053 B · sha256 `4d08b653bdb88977dc6f8bd79754448869d040e67ef6a82c5e09bb1d5694bd49`) — 선행 tree `a4257409…` → 신규 tree `c4c8e960…`
- 빌드 산출물: API dist 198파일 manifest sha256 `00f469f88dd48d2caa09ce852f18aafcaac10d8baff684fa3271da60eca66d13` (stamp `version=20270102-0103 commit=75b90adb buildTime=2027-01-02T01:03:33+09:00`) · Admin dist 104파일 manifest sha256 `e4163111cf394a805cdffa1258840ea755448decc4b78c42255ff99f5a104dab` · tsc(libs·api·admin) rc 0
- 경계: `/workspace/dart` 무수정 · 운영 DB 무접촉(읽기전용 보존 덤프 사본만) · Oracle VM 무변경 · live firewall/systemd/cron 무변경 · 텔레그램 실발송 0 · 외부 DART 원문 수집 0 · `rhk103/dart`·`rhk103/DART-` 쓰기 0(**push 안 함**) · `d03_only: true`, `iaas_mixed: false`, `approval_issued: false`, `operationalCutoverReady: false`

## 검토 요청 범위

1. **EXT-PCS-B01 — 확정 발행·철회 이벤트의 인스턴스 배타 귀속** (`03-PCS-E01-E08-VERIFICATION.json`, `02c-TRANCHE-KEY-CONTRACT-EVIDENCE.json`, `02-PCS-B01-INCREMENTAL-PATCH.diff`)
   - 기존 키 생성·저장 계약 확인: `trancheKeyOf(kind, roundNo, instance)` 는 인스턴스 1을 `KIND:round`, 2 이상을 `KIND:round#n` 로 생성하고, `assignEventInstances` 는 선택 인스턴스가 2 이상일 때만 `#n` 을 붙인다. 보존 덤프의 다중 인스턴스 47그룹에서 settled issuance 이벤트 3건은 **전부 인스턴스 접미사(#2)** 이며 비인스턴스 키 0건이다.
   - 교정: `ECONOMIC_IDENTITY_ESTABLISHMENT_SQL_COLUMNS` 의 확정 발행 매칭을 `CASE WHEN coalesce(round_instance,1)<=1 THEN KIND:round ELSE KIND:round#n END` **배타 일치**로 바꿨다. 비인스턴스 `CB:6` 은 인스턴스 1에만 귀속되고 다른 인스턴스의 성립 근거로 재사용되지 않는다.
   - 철회 근거는 업무 의미를 분리했다: 인스턴스 전용 철회(`CB:6#2`)는 그 인스턴스에만 귀속하고, 다중 인스턴스 회차의 **비인스턴스 철회(`CB:6`)는 귀속 불명으로 보아 그 회차 모든 인스턴스에 철회 근거로 계상**한다(임의 무시 후 긍정 확정 금지).
   - 결측 방어: `trancheObligationEstablishmentProven` 은 발행·철회 수를 **명시적 유효 비음수 정수**만 인정한다. NULL·undefined·음수·소수·NaN·비정상 문자열은 0건으로 승격하지 않고 fail-closed(`UNRESOLVED` → `HOLD_ECONOMIC_IDENTITY`).
   - 전용 시험 `artifacts/api-server/test/d03-pcs-b01-event-binding.test.mjs`: **PCS-E01~E08 8/8 PASS**. E01 반례 실측(같은 합성 fixture): 종전 SQL+선행 후보는 두 인스턴스 모두 1건으로 읽어 **2건/120억 소비**, 신규 SQL+신규 후보는 #1=1·#2=0 → **0건/0원 소비**. E08 은 이벤트 1건 제거 시 SQL·JS·공개 API·기업/오버행 요약·Telegram 최종 렌더에서 동시 확정 해제를 확인.
   - EI-P04 교정: 기존 잘못된 fixture(50억 #1·70억 #2 + `CB:6` settled 70억 1건)는 `track-a-eligibility-api.test.mjs` 의 **음성 회귀(EI-P04 반려 fixture 보존)** 로 남겼고, 규칙 시험 EI-P04 는 인스턴스별 독립 근거 양성 대조로 유지·`EI-P04b` 음성 회귀를 추가했다. E2E 양성 대조는 `CB:8`(인스턴스 1)·`CB:8#2`(인스턴스 2)로 추가했다.
2. **EXT-PCS-OP01 — 최초 기동 전 무발송 정책 고정** (`04-OP01-SUPPRESSION-VERIFICATION.json`)
   - Track C 마이그레이션 `lib/db/migrations/2027-01-01-d03-v856-track-c-idempotency.sql` (sha256 `24cd9e945e36e3b3d884d5348254477db8803923b480e0c9e6a5b3e393b8fde7`): `dart_delivery_policy.suppress_telegram` 기본값·초기 행 **`true`**. 재적용은 `ON CONFLICT (id) DO NOTHING` — 초기 `true` 유지, 운영자 명시 해제값도 덮지 않음.
   - 앱 기동 가드: 유닛 환경 `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` 이면 봇 기동 전 `assertCutoverTelegramSuppressed()` 가 정책 행을 직접 조회해 **행 존재 + `true`** 만 통과시키고 `false`·행 누락·조회 실패는 `process.exit(1)`(서비스 기동 중지). 이 가드는 정책 행을 새로 만들지 않는다. `ensureDisclosureDispatchSchema` 는 `ON CONFLICT DO NOTHING` 이라 기존 `true` 를 false 로 덮지 않는다. `getTelegramDeliveryPolicy` 는 기존대로 행 누락/조회 실패 시 fail-closed 억제.
   - 전용 시험 `d03-pcs-op01-suppression-default.test.mjs`: 마이그레이션 직후 `true`, 재적용 후 `true`, 재기동 조회 `true`, 스키마 보장 후 `true` 유지, 가드 true 만 통과·false/행 누락은 기동 중지 오류 — **2/2 PASS** + 격리 PG 실측.
3. **OP-G02-ROLLBACK — 통제된 서비스 중지 절차로 대체** (`06-OP-G02-EGRESS-ROLLBACK-CONTROL.md`)
   - 반려된 SELECT 전용 롤백(stats 500)을 폐기하고 **통제된 서비스 중지**(중지 → 중지 확인 → DDL/증거 무변경 큐·증거 보존 → 드롭인 원복 → 중지 유지/검증 후보 재전환, 구버전은 쓰기 범위 승인 시만)를 기본 대체 복구 경로로 확정.
   - `OP-G02-OS` 는 승인 전환 창 체크리스트(NET-01~04, IPv4/IPv6, 자식·재기동, 대조군으로 정책 차단과 네트워크 장애 구분, 제한 실가동 수집 허용·Telegram 독립 차단)로 추가했고 **이 라운드에서 OS 실행은 하지 않았으며 PASS 로 주장하지 않는다.**
4. **금융 영향 회귀 — 동일 2,003행·842사에서 선행 후보 대비** (`08-FIN-DIFF-DELTA-VS-95F2B5D.json`)
   - 보존 덤프(2027-01-01 12:57 KST) 격리 복원 사본에서 선행 후보(종전 비인스턴스 매칭 SQL + A1 판정)와 신규 후보(배타 귀속 SQL + fail-closed 판정)를 각각의 실제 빌드로 같은 2,003행에 실행: **적격/보류/확정금액/상태 변경 0행**. 양쪽 모두 적격 1,755 · 보류 248 · 확정 미상환 44,315,070,069,675원 · 상태 complete 682/partial 132/held 28 로 감사 수치 재현, 중복 21그룹 42행 전원 보류. 사건 수 SQL 차이 행 0.
5. **회귀** (`09-REGRESSION-RESULTS.json`) — API 표적 32파일 **263/263**(기존 252 + 신규 11) · Admin 전체 63파일 **378/378** · R17-G 지정 27파일 **417/417** · golden63 63문서 변경 **0/0** · 규칙 단독 2파일 **29/29**. 합계 1,058 테스트 0 실패. tsc 3종·빌드 rc 0.
6. **익명화** — `05-SENSITIVE-SCAN.json` **`PASS_0_HITS`** (식별자 집합 + PII/비밀 패턴 2층, 자체 산출물 2차 재스캔 0, `SHA256SUMS.txt` 포함 전 파일 스캔).
7. **비차단 문서 정합성(EXT-PCS-N01~04)** — `00-REPORT.md` §7 에 정정 내역 명시: (N01) 마이그레이션 시간은 실측 JSON 값만 인용하고 보고서 산문과 다른 회차 수치를 섞지 않는다(이전 109/62ms vs JSON 106/113ms 불일치는 원인 미확인·문서 정정). (N02) 인덱스는 "최종 존재 확인 4 / 신규 생성 3 / 기존 재사용(`dart_disclosures_status_dispatch_idx`) 1"로 구분. (N03) 선행 tree 재현은 적용 전후 tree 를 단계별로 구분해 기재: base `95eee996` → R17-G 후 `d98fa61f` → 결합/FC-01 후 `f1c8c5c1` → FC02-A 후 `dd7bbeec` → A1 후 `a4257409` → 이번 교정 후 `c4c8e960`. (N04) 상태 전이 교차표 자동 산출: complete→partial 3 · complete→held 1 · partial→held 1 (나머지 대각 유지) → complete 686−4=682 · partial 130+3−1=132 · held 26+1+1=28 산술 일치.

## 표준 문구

"안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

```json
{"d03_only": true, "iaas_mixed": false, "approval_issued": false, "operationalCutoverReady": false, "external_collection_authorized": false, "external_collection_performed": false, "product_merge_authorized": false, "production_db_write_authorized": false, "deployment_authorized": false, "telegram_real_send_authorized": false, "push_authorized": false}
```
