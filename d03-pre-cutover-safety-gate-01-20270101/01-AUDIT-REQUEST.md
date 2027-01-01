# D-03 전환 전 안전게이트 (A1 · OP-G01~G03) — 외부 독립 감사 요청

- 제출일: 2027-01-02 (KST)
- 작업명: `D03-PRE-CUTOVER-SAFETY-GATE-01` (외부 감사 `v8.65`, `37914ab6` §6·§7·§9.3·§10·§11·§12·§13·§15 후속)
- 선행 후보: commit `f19c3d804e9ef54a599fe161543f423109d30f55` · tree `dd7bbeec24dd8422c2d22c425a6af4334c8cdbfe` (격리 저장소에서 검증된 패치들로 `git write-tree` 바이트 동일 재현 후 A1 적용)
- **신규 후보**: commit **`95f2b5da282e119872f295f994d97cea930a46ad`** · **tree `a4257409210ab140fe37a0636a034d30a54b0cfa`** · 부모 로컬 커밋 `212ef7d`(tree `dd7bbeec…`)
- 후보 대비 변경: **7파일 (`A 1 / M 6 / D 0`, +359/−14)** — 소스 3파일(`disclosure-eligibility.ts`, `capital-ledger-store.ts`, `service.ts`) + 시험 4파일
- 증분 패치: `02-A1-INCREMENTAL-PATCH.diff` 41,405 B · sha256 `0a26611cd5f58708c800cbec5a281341fa28a37e0b5ebc216ab447c4aa124380`
- 선행 FC02-A 증분 패치(참조 고정): 43,611 B · sha256 `d828b2a59871ee951e56cec003fa5fe1ddddf025f84a6fab67c4fa9dd50affe0`
- 빌드 산출물: API dist 198파일 manifest sha256 `dbc8bb11c4e86d6a95009d14f78e0becac3c497b213487bf980e9c674df5267a` (stamp `commit=95f2b5d`) · Admin dist 104파일 manifest sha256 `84ed9627e93edb39d2eed5404365bc0e9f2e03e663c1e40022795dbf669bc888` · tsc(libs·api·admin) rc 0
- 경계: `/workspace/dart` 무수정 · 운영 DB 무접촉 · Oracle VM 무변경(읽기전용 SSH 복사만) · live firewall/systemd/cron 무변경 · 텔레그램 실발송 0 · 외부 DART 원문 수집 0 · `rhk103/dart`·`rhk103/DART-` 쓰기 0(push 없음) · `d03_only: true`, `iaas_mixed: false`, `approval_issued: false`, `operationalCutoverReady: false`

## 검토 요청 범위

1. **EXT-FC-02-A1 — 신규 채무에 대한 좁은 양성 자동확정 조건** (`03-EI-P01-P06-VERIFICATION.json`, `02-A1-INCREMENTAL-PATCH.diff`)
   - `classifyEconomicIdentity` 는 기존 8조건(후보 필터로 유지)에 더해, **양쪽 각각** `trancheObligationEstablishmentProven(row)` 가 참일 때만 `DISTINCT_OBLIGATION` 을 반환한다: 공시 존재 · 회차 `active` · 확정 발행 이벤트 ≥1(`company_capital_events` event_type `issuance` AND status `settled`) · 철회 이벤트 0(`withdrawal`) · 미상환잔액 > 0 · 공시 회사코드 = 회차 회사코드 · 문서 instrument(전환사채/신주인수권부사채/교환사채/상환전환우선주) = bond_kind. 하나라도 못 채우면 `UNRESOLVED` → `HOLD_ECONOMIC_IDENTITY`(확정 합산 금지, 행 삭제 0). fail-closed.
   - 근거는 기존 테이블 상관 서브쿼리로만 읽는다(신규 DDL 0, `tranche_key` 계약 그대로).
   - 회귀 시험 `test/d03-fc02-a1-establishment-rule.test.mjs` EI-P01~EI-P06 신설 + 기존 FC-A 시험에 8조건만으로 확정 안 됨 반례(FC-A01b) 추가 + 8조건 양성 대조 유지(성립 근거를 함께 갖춘 경우). 28/28 PASS. E2E(공개 API)에서도 8조건만 있는 회차 7은 보류, 성립 근거가 있는 회차 6은 소비됨을 확인.
2. **FIN-DIFF — 동일 2,003행·842사에서 규칙 변경 전후 차이** (`04-FIN-DIFF-VERIFICATION.json`, `10-POINT-IN-TIME-RECONCILIATION.json`)
   - 실 VM 최신 백업(2027-01-01 03:20 KST, 80,245,477 B)의 격리 복원 사본에서 **실제 빌드 3개**(종전 OR 규칙 재현 빌드 / 선행 후보 dd7bbee / 신규 후보 a425740)로 같은 행을 판정.
   - 선행 OR 규칙 → 신규: **26행 · 1,175,255,482,019원**이 확정 가능 → 보류로 이동. **신규 적격 0건**(설명 없는 소거 0). 선행 후보(dd7bbee)→신규 변경 **0행**. 중복 그룹 21개·42행 보존(보류 잔액 1,532,553,602,144원). 842사 전수 전후 표(지문) 수록.
   - 실 백업 수치는 감사 수치(12:57 KST 보존 덤프 기준)보다 두 규칙 모두 정확히 40억(적격 1행) 낮다 → **같은 12:57 덤프에서 세 빌드가 감사 수치를 그대로 재현**(legacy 45,490,325,551,694 / new 44,315,070,069,675 / 적격 1755·1781 / 보류 248) → 시점 차이로 설명 완료.
3. **FIN-RENDER — 변경된 13개 회사의 실제 공개/관리자 API 필드 비교 + Telegram 최종 렌더** (`05-FIN-RENDER-VERIFICATION.json`)
   - 신규 후보 API 실제 기동: 13사 공개 상세 vs 관리자 상세 — `ledgerBonds` 전 필드(금액·발행액·잔액·잠재주식수·전환가·하한가·기간·상태·검증상태·투자자·자기사채) 동일, 공유 원장 완전성 필드 동일, 희석 관련 `extracted` 키(newShares·dilutionRate·dilutionRatePostIssuance·fundingAmount) 동일. 게이트 적격 집합과 키·금액·잠재주식수 합계 일치, 보류 키 미포함, 보류>0 이면 `ledgerBalanceConfirmed=false`·`ledgerBondsHeld=true`.
   - Telegram 최종 렌더(실제 `renderDisclosureWithLedger`, 발송 없음): 변경행에 연결된 13개 공시 렌더에서 원장 블록에 **보류 금액 미노출**(보류 금액이 블록에 나타나는 사례 0), 전부 보류인 회사는 `미상환 내역 확인 불가`(과거 extracted 폴백 없음), 블록 안에 나타나는 extracted 잔액은 적격 원장행 금액과 1:1 일치(폴백 아님). 블록 밖 본문의 동일 금액은 그 공시 자체의 공개 수치.
4. **OP-G01 — 실제 백업 복원 검증(격리)** (`06-OP-G01-ACTUAL-RESTORE-VERIFY.json`)
   - 최신 Oracle VM 백업(`dart-20261231T182001Z.sql.gz`, 80,245,477 B, sha256 `294f9ab3…c6563`)을 일회용 PG 18.7 클러스터에 복원: **29.1초**, rc 0, 54테이블 305,612행. **54테이블 전부 덤프 COPY 블록 행수 == `count(*)`**. 키 컬럼·시퀀스·핵심 불변식·원장 보존·전달 증거(보낸 조각 2711·해소 51·중복 sent 후보 67그룹)·복구 시점(최대 공시일 2026-12-31, 최신 수집 실행 2027-01-01 03:20:01) 확인. `pg_amcheck` 는 격리 PG 에 amcheck contrib 미설치로 미기동(우회 대체: COPY 행수 일치 + 전표 행 지문 + PK/유니크 + ON_ERROR_STOP). 클러스터는 같은 프로세스에서 폐기.
5. **OP-G03 — 운영 스키마 사본 마이그레이션·산출물 바인딩** (`08-OP-G03-SCHEMA-COPY-MIGRATION-VERIFY.json`)
   - 복원 사본에 Track C 가산 마이그레이션 적용(109 ms, rc 0): 새 컬럼 5 + `dart_delivery_policy`(행 1) + 새 인덱스 4 → 55테이블. **충돌 0**(유니크 인덱스 생성 성공, logical_key 전부 NULL, 기존 중복 sent 67그룹 무변), 전 테이블 행수·기존 컬럼 내용 지문 불변, 2차 재적용 멱등(62 ms 동일 상태). 증거보존 롤백 → 아카이브 3행(해시 검증)·컬럼/테이블 제거(56=54+2 아카이브) → 재적용 → 증거 복원(값 원복, post-check) → 정리 후 기준선 지문 복귀(57=54+정책+2아카이브). 최종 커밋/트리/패치 sha/API·Admin dist manifest 바인딩 수록.
6. **OP-G02 — 독립 이그레스 차단·롤백 쓰기 통제** (`07-OP-G02-EGRESS-ROLLBACK-CONTROL.md`, `07b-OP-G02-VERIFICATION.json`)
   - VM 읽기전용 확인: systemd 252·cgroup v2·`dart-monitor.service`·기존 드롭인 3개(IPAddressDeny 미설정)·현재 이그레스 제한 없음 → 드롭인 `90-d03-egress-deny.conf`(`IPAddressDeny=any`+`IPAddressAllow=localhost`) 파일·적용·검증·리버설 명령을 확정.
   - 격리 시뮬레이션: 구버전(2d06f52) 자격증명 없이 기동 200·`DART bot disabled`, 읽기 3계약 200, 비루프백 차단 4건(공휴일·주가), 정책 프로브(비루프백 차단/루프백 허용), 구버전 기동이 바꾼 테이블은 `dart_collection_runs`·`dart_power_map_disclosures` 뿐이며 **전달 증거 4테이블 불변**. SELECT 전용 DB 역할 기동은 stats 500 으로 부적합(부적합을 숨기지 않고 기록). **live firewall/systemd 무변경.**
7. **회귀** — API 표적 30파일 **252/252** · Admin 전체 63파일 **378/378** · R17-G 27파일 **417/417** · golden63 63문서 변경 **0/0** · 규칙 단독 28/28 (`09-REGRESSION-RESULTS.json`). 합계 1,047 테스트 0 실패.
8. **익명화** — 게시 파일 2층 스캔 `PASS_0_HITS`(식별자 집합 + PII/비밀 패턴, 자체 생성 스캔 산출물 2차 재스캔 0) · `SHA256SUMS.txt` 자기 제외 전 파일 커버리지 일치(§15 N01).
9. **비차단 기록(§15)** — N01: SHA256SUMS 범위·자기참조 일치 명시. N02: 실측 시각은 실제 2027-01-01~02 KST 시각으로 기록(합성 날짜 없음).

## 표준 문구
"안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

```json
{"d03_only": true, "iaas_mixed": false, "approval_issued": false, "operationalCutoverReady": false, "external_collection_authorized": false, "external_collection_performed": false, "product_merge_authorized": false, "production_db_write_authorized": false, "deployment_authorized": false, "telegram_real_send_authorized": false, "push_authorized": false}
```
