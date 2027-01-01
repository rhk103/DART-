# D-03 전환 전 안전게이트 (A1 · OP-G01~G03) — 결과 보고

- 작업: `D03-PRE-CUTOVER-SAFETY-GATE-01` — 외부 감사 `v8.65`(`37914ab6`) §6·§7·§9.3·§10·§11·§12·§13·§15 후속, 제한 전환 승인 전 최종 안전게이트
- 실측 시각: 2027-01-01 23:12 ~ 2027-01-02 00:10 (KST). 모든 시각은 실제 시각이다(§15 N02).
- 신규 후보: commit **`95f2b5da282e119872f295f994d97cea930a46ad`** · tree **`a4257409210ab140fe37a0636a034d30a54b0cfa`** (부모 로컬 `212ef7d` = tree `dd7bbeec…` = 선행 후보 `f19c3d8`)
- 증분 패치: `02-A1-INCREMENTAL-PATCH.diff` (41,405 B, sha256 `0a26611cd5f58708c800cbec5a281341fa28a37e0b5ebc216ab447c4aa124380`)
- 경계: `/workspace/dart` 무수정 · 운영 DB 무접촉 · Oracle VM 무변경(읽기전용 SSH 복사만) · live firewall/systemd/cron 무변경 · 텔레그램 실발송 0 · 외부 DART 수집 0 · push 없음(로컬 패키지 전용)

## 0. 판정 요약

| 게이트 | 결과 | 근거 파일 |
|---|---|---|
| EXT-FC-02-A1 규칙 + EI-P01~P06 | **PASS** — 28/28 규칙 시험(반례 6 + 양성 대조 유지), E2E API에서 8조건만 있는 회차는 보류·성립 근거 있는 회차는 소비 | `03-EI-P01-P06-VERIFICATION.json` |
| FIN-DIFF (842사 전후 표·26행 귀속) | **PASS** — 26행·1,175,255,482,019원 보류 전환, 신규 적격 0, 선행 후보 대비 변경 0, 그룹 21개 42행 보존 | `04-FIN-DIFF-VERIFICATION.json` |
| FIN-RENDER (변경 13사 API 필드 + Telegram 최종 렌더) | **PASS** — 공개·관리자 필드 전부 일치, 보류 금액 원장 블록 미노출, 전부 보류 시 "확인 불가" | `05-FIN-RENDER-VERIFICATION.json` |
| OP-G01 실제 백업 복원 | **PASS** — 29.1초, 54테이블 305,612행, COPY 블록 행수 54/54 일치, 불변식·증거·복구시점 확인 | `06-OP-G01-ACTUAL-RESTORE-VERIFY.json` |
| OP-G03 스키마 사본 마이그레이션·바인딩 | **PASS** — 충돌 0, 행/내용 보존, 멱등, 증거보존 롤백→재적용→복원 왕복 | `08-OP-G03-SCHEMA-COPY-MIGRATION-VERIFY.json` |
| OP-G02 이그레스 차단·롤백 쓰기 통제 | **PASS (설계 + 격리 시뮬레이션)** — 드롭인·명령·프로브·리버설 확정, 시뮬레이션 5/5. **OS 수준 실행은 승인 창에서** | `07-OP-G02-EGRESS-ROLLBACK-CONTROL.md` · `07b-OP-G02-VERIFICATION.json` |
| 회귀 | **PASS** — API 252/252 · Admin 378/378 · R17-G 417/417 · golden63 0/0 (합 1,047, 실패 0) | `09-REGRESSION-RESULTS.json` |
| 익명화 | `PASS_0_HITS` (2층, 자기 산출물 2차 재스캔 0) · `SHA256SUMS.txt` | `11-SENSITIVE-SCAN.json` · `PASS_0_HITS` |

자동 게이트 34개(opg01 12 · opg03 10 · finDiff 7 · finRender 5) + OP-G02 시뮬레이션 5개 + dumpcmp 5개 = **전부 참**. `approval_issued: false`, `operationalCutoverReady: false` 유지(승인은 감사·HK 몫).

## 1. 후보 정체성 · 산출물 바인딩 (`02b-CANDIDATE-IDENTITY.json`)

- 선행 후보 `f19c3d804e9ef54a599fe161543f423109d30f55` / tree `dd7bbeec24dd8422c2d22c425a6af4334c8cdbfe` 를 `/workspace/dart`(base `2d06f52`, tree `95eee996…`)의 격리 사본에서 검증된 패치들로 재구성: 108 비마스킹 closeout diff + 33 마스킹분(unmasked cumulative patch `48682700…`) + 1(track-d delta2) → `git write-tree` = `dd7bbeec…` ✓ → 이어서 FC02-A 증분 패치(`d828b2a5…`) 적용 → tree `dd7bbeec…` ✓ → 로컬 커밋 `212ef7d`.
- A1 변경: **7파일 (A1/M6/D0, +359/−14)** — `disclosure-eligibility.ts`, `capital-ledger-store.ts`, `service.ts` + 시험 4파일.
- 빌드: tsc 3종 rc 0 (libs / api / admin), API dist 198파일 manifest sha256 `dbc8bb11c4e86d6a95009d14f78e0becac3c497b213487bf980e9c674df5267a` (stamp `version=20270101-2332 commit=95f2b5d buildTime=2027-01-01T23:32:08+09:00`) · Admin dist 104파일 manifest sha256 `84ed9627e93edb39d2eed5404365bc0e9f2e03e663c1e40022795dbf669bc888`.
  - 주요 dist 파일: `app.mjs` `431462bb…` (6,443,009 B) · `dart-bot/service.mjs` `d17abc8d…` · `index.mjs` `d3541ff1…` · `disclosure-eligibility.mjs` `ad9c043d…` · `capital-ledger-store.mjs` `b8c25179…`
- tree 목록 sha256 `5facf83467f8d87e26bea2d309fadbc80f8424d0f34c0046cc3f4ad2c7263f07` · 선행 FC02-A 패치 sha256 `d828b2a59871ee951e56cec003fa5fe1ddddf025f84a6fab67c4fa9dd50affe0`.

## 2. EXT-FC-02-A1 — 좁은 양성 자동확정 조건 + EI-P01~P06

- `classifyEconomicIdentity` 는 기존 8조건(후보 필터, 불변)에 **양쪽 각각** `trancheObligationEstablishmentProven(row)` 를 추가 요구한다. 참일 때만 `DISTINCT_OBLIGATION`, 아니면 `UNRESOLVED` → `HOLD_ECONOMIC_IDENTITY` (fail-closed, 확정 합산 금지·행 삭제 0).
- 성립·존속 근거(기존 원장 계약의 필드): ① 발행결정 공시 존재 ② 회차 `status='active'` ③ 확정 발행 이벤트 ≥1 (`company_capital_events.event_type='issuance' AND status='settled'`, `tranche_key` 계약 `CB:회차` / 인스턴스>1 은 `CB:회차#n` 까지) ④ 철회 이벤트 0 (`withdrawal`) ⑤ 미상환잔액 > 0 ⑥ 공시 `corp_code` = 회차 `corp_code` ⑦ 문서 instrument(전환사채 CB · 신주인수권부사채 BW · 교환사채 EB · 상환전환우선주 RCPS) = `bond_kind`.
- 로더: 신규 DDL 없이 기존 `company_capital_events` 상관 서브쿼리(`ECONOMIC_IDENTITY_ESTABLISHMENT_SQL_COLUMNS`)로 `ew_settled_issuance_events`·`ew_withdrawal_events`, `ew_corp_code`, `tranche_status` 를 3개 소비 로더 SQL(`loadLedgerBondTranchesWithState`, `readLedgerOutstandingForCorp`, `readVerifiedOverhangByCorp`)에 공급.
- 시험: `test/d03-fc02-a1-establishment-rule.test.mjs` 신설 — **EI-P01**(8조건 충족·성립 근거 없음 → UNRESOLVED), **EI-P02**(한쪽 철회·불성립 → 금지), **EI-P03**(문서 instrument·회사 불일치 → 미확정), **EI-P04**(재사용 회차라도 양쪽 성립 근거 → 소비, 양성 대조), **EI-P05**(양성 메타 + 명시적 정정·취소 충돌 → 보류), **EI-P06**(희석·잠재주식·요약 우회 0). 기존 FC-A01 양성 대조에 성립 근거를 넣어 유지하고, FC-A01b(8조건만으로 확정 안 됨) 반례 추가. 규칙 단독 2파일 **28/28 PASS**.
- E2E(공개 API, `track-a-eligibility-api.test.mjs`): 회차 6(두 정정 계열 + `CB:6` 확정 발행 이벤트) → 두 인스턴스 모두 소비(`ledgerBonds` roundNo `[1,6,6]`), 회차 7(8조건만, 발행 이벤트 없음) → 보류(`ledgerBondsHeldCount` 7). API 표적 회귀에 포함.

## 3. FIN-DIFF — 동일 2,003행·842사에서 규칙 변경 전후 (`04-FIN-DIFF-VERIFICATION.json`)

실제로 빌드한 세 후보를 같은 복원 사본(실 VM 최신 백업)에서 실행했다: ① 종전 OR 규칙 재현 빌드(접수번호 OR 발행일 차 → 별개), ② 선행 후보 `dd7bbee`, ③ 신규 후보 `a425740`.

| 규칙 | 적격행 | 보류행 | 확정 가능 미상환 | 원장 요약 상태(complete/partial/held) |
|---|---|---|---|---|
| 종전 OR 규칙 | 1,780 | 223 | 45,486,325,551,694 | 686 / 130 / 26 |
| 선행 후보 dd7bbee | 1,754 | 249 | 44,311,070,069,675 | 682 / 132 / 28 |
| **신규 후보 A1** | **1,754** | **249** | **44,311,070,069,675** | **682 / 132 / 28** |

- **종전 → 신규: 26행 · 1,175,255,482,019원** 이 확정 가능에서 보류로 이동(전원 `HOLD_ECONOMIC_IDENTITY`, 사유 `HOLD_NOT_ELIGIBLE`+`ECONOMIC_IDENTITY_UNRESOLVED`). **신규 적격 0건** — 설명 없는 소거 0. **선행 후보 → 신규 변경 0행**(A1 은 기존 후보가 이미 보류한 집합을 흔들지 않는다). 26행 목록(지문·금액·판정: UNRESOLVED 14 · SAME_OBLIGATION 12)은 파일에 수록.
- 중복 그룹 21개·42행 전부 보류 유지, 보류 잔액 1,532,553,602,144원. 842사 전수 전후 표(`perCorp`, 지문만) sha256 `237f78ff…7d6d`, 금액 변동 12사(`deltaLegacyToNew` 합 = −1,175,255,482,019; 예: −318,581,482,019 · −300,000,000,000 · −250,000,000,000). 상태 전이: complete→partial 3사, complete→held 2사, partial→held 0.
- **감사 수치와의 시점차**: 실 백업은 03:20 KST 로 12:57 보존 덤프보다 이르다. 실 백업에서는 위 두 규칙 모두 감사 수치(45,490,325,551,694 / 44,315,070,069,675)보다 **정확히 40억(적격 1행)씩** 낮다 → 같은 12:57 덤프에서 세 빌드를 재실행해 **감사 수치를 그대로 재현**했다(`10-POINT-IN-TIME-RECONCILIATION.json`: legacy 45,490,325,551,694 · new 44,315,070,069,675 · 적격 1755/1781 · 보류 248, 차이 0). 따라서 26행·1,175,255,482,019원 델타는 두 데이터셋에서 동일하며, 백업 수치차는 시점차로 완전히 설명된다.

## 4. FIN-RENDER — 변경된 13개 회사 실제 API 필드 + Telegram 최종 렌더 (`05-FIN-RENDER-VERIFICATION.json`)

- 실측: 복원+마이그레이션 사본에 신규 후보 API 서버를 실제 기동(healthz 200, commit `95f2b5d`)해, 변경 13사 각각 공개 `/api/public/disclosures/:id` 와 관리자 `/api/admin/reports/:id` 를 호출·대조. Telegram 은 실제 `attachLedgerBondTranches` + `renderDisclosureWithLedger` 로 변경행에 연결된 13개 공시를 렌더(전송 없음: transport disabled + 이그레스 가드).
- **API**: 13/13 — `ledgerBonds` 전 필드(발행액·잔액·잠재주식수·전환가·하한가·기간·상태·검증상태·자기사채·투자자) 공개=관리자, 공유 원장 완전성 필드 5종 동일, 희석 관련 `extracted` 키(newShares·dilutionRate·dilutionRatePostIssuance·fundingAmount) 동일. 게이트 적격 집합과 키·금액·잠재주식수 합계 일치, 보류 키 미포함(확정 0), 보류>0 인 13사 모두 `ledgerBalanceConfirmed=false`·`ledgerBondsHeld=true`, 보류 건수 필드 = 게이트 보류 수. 원장/오버행 요약 교차확인 실패 0.
  - 상태: partial 11사(적격 0~9행 유지) · held 2사(적격 0행 → 블록 없음).
- **Telegram 최종 렌더**: 13/13 — 원장 블록에 **보류 금액 미노출**(보류 금액이 블록에 나타난 사례 0). 전부 보류인 2사는 `미상환 내역 확인 불가`(과거 extracted 폴백 없음). 블록 안에 나타난 extracted 잔액은 모두 같은 금액의 적격 원장행과 1:1 일치(2+2+1건 — 폴백 아님). 블록 밖 본문에 같은 숫자가 나오는 것은 그 공시 자체의 공개 수치(조달금액 등)이며 원장 보류 잔액이 아니다.

## 5. OP-G01 — 실제 백업 복원 검증(격리) (`06-OP-G01-ACTUAL-RESTORE-VERIFY.json`)

- 대상: Oracle VM `/opt/dart-monitor/backups/dart-20261231T182001Z.sql.gz` (읽기전용 SSH 복사, 80,245,477 B, sha256 `294f9ab3…c6563`, 원격 sha256 일치, `gzip -t` OK, 백업 상태파일 ok · 2027-01-01 03:20:22 KST).
- 격리 일회용 PG 18.7 클러스터(`closeout-db-guard.mjs`)에 pipe 복원: **rc 0, 29.1초**(3회 측정 27.8~30.3초). 54테이블 **305,612행**.
- 검증: **54테이블 전부 덤프 COPY 블록 행수 == `count(*)`** (불일치 0) · 오브젝트(index 101, PK 94, unique 50, FK 2, sequence 22) · 핵심 컬럼 존재 · 마이그레이션 전 새 컬럼 부재 · 핵심 건수(공시 17,702 · 텔레그램 조각 2,762 · 다이제스트 64 — 감사 스냅샷과 일치; 회차 3,491 vs 3,492 · 이벤트 47,962 vs 47,963 은 03:20 백업 시점차, §3 참조) · 시퀀스 6종 `ok` · 핵심 불변식(공시 누락 0, 중복 접수번호 0, 회차 유니크 위반 0) · 원장 보존(회차 3,491 · 발행 2,981 · 철회 319 · 미상환 합 63,939,921,328,774) · 전달 증거(chunk sent 2,711·resolved 51·telegram_message_id 2,711·sent_at 2,711; 공시 sent 2,013·quarantined 17; 다이제스트 sent 62·preview 2; 중복 sent 후보 67그룹) · 복구 시점(최대 공시일 2026-12-31, 최신 수집 실행 2027-01-01 03:20:01 running, DB 361,477,823 B).
- 데이터 특성(복원 오류 아님, 복원 전후 동일): `disclosure_id` 가 해소되지 않는 조각 412(레거시 NULL message_type), 대상 없는 조각 99, `receipt_no` 가 공시에 없는 자본 이벤트 17,493(설계상 FK 없음). — 파일에 내역 기록.
- `pg_amcheck`: 격리 PG 에 `amcheck` contrib 미설치로 기동 불가 → 게이트로 쓰지 않음(대체: COPY 행수 일치 + 전표 행 지문 + PK/유니크 + ON_ERROR_STOP). 클러스터는 같은 프로세스에서 폐기(dispose true).

## 6. OP-G03 — 스키마 사본 마이그레이션 · 증거보존 롤백 · 산출물 바인딩 (`08-OP-G03-SCHEMA-COPY-MIGRATION-VERIFY.json`)

- 기준선: 54테이블 305,612행, 행수 sha `9eaa6c45…` · 내용 지문(`to_jsonb(row)` − 새 컬럼 4) sha `4b85c68b…`.
- Track C 가산 마이그레이션(`2027-01-01-d03-v856-track-c-idempotency.sql`, sha `df02b237…`): **1차 109 ms rc 0** → 새 컬럼 5(`dart_disclosures.dispatch_generation`, `dart_telegram_chunks.chat_id/generation/logical_key`, `dart_digest_runs.generation`) + `dart_delivery_policy`(1행, suppress=false) + 새 인덱스 4 → 55테이블. **2차 62 ms rc 0, 상태 동일(멱등)**.
- **충돌 0**: 유니크 배달 신원 인덱스 2종 생성 성공, `logical_key` 전부 NULL(신규 컬럼 기본값), 기존 중복 sent 67그룹 무변. 전 테이블 행수 불변, 기존 컬럼 내용 지문 불변.
- 증거보존 왕복(격리 사본에만 합성 증거 1조각+1공시+정책 1행 주입): 롤백 353 ms rc 0 → 아카이브 3행(페이로드 sha 검증 0 불량, 매니페스트 total 3) · 새 컬럼/인덱스/정책 테이블 제거(56=54+아카이브 2) → 재적용 183 ms → 복원 SQL 200 ms 로 `logical_key`·`chat_id`·`dispatch_generation`·정책값 원복(post-check 통과) → 합성값 정리 → 최종 지문 = 기준선(57=54+정책+아카이브 2).
- 바인딩: 커밋 `95f2b5d…`, tree `a425740…`, 증분 패치 sha `0a26611c…`, API dist manifest `dbc8bb11…`, Admin dist manifest `84ed9627…`, tree 목록 sha `5facf834…`.

## 7. OP-G02 — 독립 이그레스 차단·롤백 쓰기 통제 (`07-OP-G02-EGRESS-ROLLBACK-CONTROL.md`, `07b-OP-G02-VERIFICATION.json`)

- VM 읽기전용: systemd 252 · cgroup v2 · `dart-monitor.service`(active, `Restart=always`) · 드롭인 3개(`10-postgres.conf`, `ipv4.conf`, `power-map.conf` — IPAddressDeny 미설정) · **현재 이그레스 제한 없음** · 127.0.0.1:3000 리스닝 · healthz commit `2d06f5234018`.
- 설계 확정: 드롭인 **`/etc/systemd/system/dart-monitor.service.d/90-d03-egress-deny.conf`** = `[Service] IPAddressDeny=any / IPAddressAllow=localhost`; 적용·검증(`systemctl show`·`systemd-run` 프로브·`ss`·journal)·리버설(`rm`+`daemon-reload`+`show`) 명령과 롤백 쓰기통제 6단계(스냅샷 → 드롭인 → 자격증명 없는 구버전 기동 → 읽기 계약 → 스냅샷 재대조 → 복귀) 문서화.
- 격리 시뮬레이션(실 백업 복원 사본, 구버전 2d06f52): 자격증명 없이 기동 **healthz 200·commit 2d06f52**(1.1 s, 로그 `DART bot disabled`), stats/목록/재호출 200, 이그레스 가드가 비루프백 4건 차단(`date.nager.at`, `m.stock.naver.com`), 정책 프로브(비루프백 문서화 IPv6 주소 2001:db8::1:443 차단 / 루프백 연결 성공). 구버전 기동이 바꾼 테이블은 **`dart_collection_runs`·`dart_power_map_disclosures`** 뿐(건수 동일, 내용 갱신), **전달 증거 4테이블 불변**. SELECT 전용 DB 역할 기동은 healthz 200 이나 stats **500** → 롤백 모드 부적합으로 기록(숨김·권한 확대 없음).
- 정직 고지: 이 호스트에는 systemd·nft·iptables·unprivileged userns 가 없어 드롭인을 여기서 실행하지 못했다. 드롭인은 읽기전용 유닛 사실에 근거한 설계이며, 정책 의미만 동일 의미의 Node preload 가드로 시뮬레이션했다(OS 경계 증거 아님). **live firewall/systemd 무변경.**

## 8. 회귀 (`09-REGRESSION-RESULTS.json`)

| 묶음 | 파일 | 테스트 | 통과 | 실패 |
|---|---|---|---|---|
| API 표적(A1 포함) | 30 | 252 | 252 | 0 |
| Admin 전체 | 63 | 378 | 378 | 0 |
| R17-G 지정 | 27 | 417 | 417 | 0 |
| 규칙 단독(A1+FC-A) | 2 | 28 | 28 | 0 |
| golden63 | 63문서 | — | 변경 0/0 | 0 |

모두 일회용 PG 클러스터(`local-db-schema.sql` 46테이블 + Track C 마이그레이션)에서 실행·폐기 완료. tsc 3종 rc 0, API/Admin 빌드 rc 0.

## 9. 익명화 · 스캔 · 해시 (`11-SENSITIVE-SCAN.json`, `PASS_0_HITS`, `SHA256SUMS.txt`)

- 2층 스캔: (A) 식별자 집합(실 접수번호·corp_code·회사명·chat id; 보존 덤프 사본에서 메모리로만 산출, 출력에 원문 없음) (B) PII/비밀 패턴(토큰·키·이메일·전화·공인 IP·개인키). 결과 **PASS_0_HITS**, 자체 산출물(스캔 JSON·PASS_0_HITS·PASS_0_HITS.json) 2차 재스캔 0.
- `SHA256SUMS.txt`: `SHA256SUMS.txt` 자신을 뺀 게시 파일 전수(스캔 산출물·PASS_0_HITS 포함, `00-CASE-MANIFEST.json` 포함) — 파일 수 일치(§15 N01).
- 패키지 어디에도 실제 회사명·접수번호·corp_code·chat id·IP·비밀 없음. 회사·회차는 지문(`corpFp`, `memberFp`, `keyFp`)으로만 표기.

## 10. 경계 · 부작용 없음

- `/workspace/dart` 쓰기 0 · `rhk103/dart`·`rhk103/DART-` 쓰기 0(push 안 함) · 운영 DB 무접촉 · Oracle VM 무변경(읽기전용 SSH 로 백업 파일 복사만) · live firewall/systemd/cron 무변경 · 텔레그램 발송 0 · 외부 DART 수집 0.
- 임시물 정리: 일회용 PG 클러스터 전부 폐기(disposal true) · 복원 덤프·격리 작업 사본·임시 소비자 출력 삭제 · 산출 전 임시파일 제거 (아래 "정리" 절 참조).

## 11. 남긴 것 · 비차단

- **OS 수준 이그레스 드롭인 실행·systemd 검증**은 승인된 전환 창에서만 가능(이 호스트 제약). 설계·명령·리버설은 확정되어 있고 시뮬레이션은 PASS.
- `pg_amcheck` 는 격리 PG contrib 부재로 미기동(대체 검증으로 충분).
- 감사 수치 대비 40억 시점차는 §3, `10-POINT-IN-TIME-RECONCILIATION.json` 으로 설명 완료.
- 패키지 push 순서는 main 이 `IAAS R1-PATCH-01` 과 조정(지시대로 push 안 함).

## 12. 파일 목록

- `00-REPORT.md` · `01-AUDIT-REQUEST.md` · `00-CASE-MANIFEST.json`
- `02-A1-INCREMENTAL-PATCH.diff` · `02b-CANDIDATE-IDENTITY.json`
- `03-EI-P01-P06-VERIFICATION.json` · `04-FIN-DIFF-VERIFICATION.json` · `05-FIN-RENDER-VERIFICATION.json`
- `06-OP-G01-ACTUAL-RESTORE-VERIFY.json` · `07-OP-G02-EGRESS-ROLLBACK-CONTROL.md` · `07b-OP-G02-VERIFICATION.json` · `08-OP-G03-SCHEMA-COPY-MIGRATION-VERIFY.json`
- `09-REGRESSION-RESULTS.json` · `10-POINT-IN-TIME-RECONCILIATION.json` · `11-SENSITIVE-SCAN.json` · `PASS_0_HITS` · `PASS_0_HITS.json` · `SHA256SUMS.txt`
- `scripts/` — `gate-main.mjs`, `pregate-consumer.mjs`, `opg02-sim.mjs`, `egress-policy-probe.mjs`, `dumpcmp.mjs`, `dist-manifest.mjs`, `run-regressions.mjs`, `closeout-db-guard.mjs`, `closeout-egress-guard.mjs`, `anonymization-scan-pregate.mjs`
