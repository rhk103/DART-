# D-03 EXT-FC-02 경제 신원 최소교정·운영 사전점검 — 최종 보고서

- 작성 기준: 2027-01-02 (KST)
- 선행 감사: `v8.64-FINAL-SAFETY-CLOSEOUT-INDEPENDENT-REAUDIT` (게시 커밋 `086f753a742f357045f914fd8dc57c1b3a820eb9`)
- 선행 기준 후보: commit `d31d46f80d2ab035832d70c2e80e3c824916aed3` · tree `f1c8c5c1596b2bb69f206cdb880cf3e992f2a50a` — 격리 사본에서 R17-G 누적 패치(sha256 `48682700…`) + Track D DELTA2 누적 패치(sha256 `8e4ef296…`) + FC-01 변경을 재적용해 `git write-tree` **바이트 동일 재현**
- **신규 후보**: commit **`f19c3d804e9ef54a599fe161543f423109d30f55`** · **tree `dd7bbeec24dd8422c2d22c425a6af4334c8cdbfe`** · 부모 tree `f1c8c5c1…`
- 후보 대비 변경: **6파일 (`A 1 / M 5 / D 0`, +433/−43)** · base(`2d06f523…`) 대비 누적 **143파일 (`A 76 / M 67 / D 0`)**
- 원본 증분 패치(게시본 동일): 43,611 B · sha256 `d828b2a59871ee951e56cec003fa5fe1ddddf025f84a6fab67c4fa9dd50affe0`
- 원본 누적 패치(로컬 전용·검증 후 삭제): 2,985,693 B · sha256 `9f7c3ce466f70c9057dd4760bf09f04d8ba5dd58ecc6d23ee4eee10ecf1dbeb1` · 공개 마스킹본 sha256 `b6a786a0…`
- 범위·경계: `d03_only: true` · `iaas_mixed: false` · `approval_issued: false` · `operationalCutoverReady: false` · **외부 DART 원문 수집 0**(HK Option ①) · 운영 DB 무접촉 · Oracle VM 무변경(읽기만) · 텔레그램 실발송 0 · `/workspace/dart`·`rhk103/dart`·`rhk103/DART-` 쓰기 0

---

## 1. 한눈에 보는 결과

| 항목 | 결과 | 핵심 수치 | 증거 |
|---|---|---|---|
| **EXT-FC-02-A** 독립 채무 판정 규칙 최소교정 | **완료** | 접수번호/발행일 단독 OR 규칙 제거 · 검증 근거 8조건 전부 충족 시에만 `DISTINCT_OBLIGATION` · 미충족 시 `HOLD_ECONOMIC_IDENTITY` · 그룹 하드코딩 0 · 신규 DDL 0 | `02`·`09` §2 |
| **EXT-FC-02-B** 조사 스크립트 적층 분리 | **완료** | 원문 존재/완전성 · 계약 대조(`performed:false`) · 독립 채무 확정 3층 분리 · **8/8 `NOT_CONFIRMED_CONTRACT_COMPARISON_NOT_PERFORMED`** · 레코드 존재만으로 확정 불가 | `04` |
| **EXT-FC-02-C** 실제 소비 경로 재측정 | **완료** | 8그룹 **확정 0 / 보류 1,661.64억**(16행 `HOLD_ECONOMIC_IDENTITY`) · **`unresolved_confirmed_consumption_krw = 0`** · SQL↔JS 불일치 0 · 로더·요약·API·Telegram parcel 불일치 0 | `05` |
| **EXT-FSC-OP01** + 운영 읽기 전용 사전점검 | **완료(읽기 전용)** | 배포본 `2d06f523`(164파일) · PG 18.6 54테이블 398MB · 신규 컬럼/정책/인덱스 부재(가산형 호환) · 디스크 63%(12G 여유) · 백업 `gzip -t` rc0(오프사이트 없음) · 큐 failed/queued/unknown **0** · 구버전 워커 분리 스위치 없음 · OS egress 차단 미구성(가능) | `06`·`07` |
| 영향 회귀 | **전건 PASS** | API 표적 29파일 **245/245** · Admin 전체 63파일 **378/378** · R17-G 27파일 **417/417** · golden63 **63/63·changed 0** · 규칙 단독 33/33 | `08`·`09` |
| 빌드 | **rc 0** | API dist 198파일 manifest `34759128…` · stamp `commit=f19c3d8` · tsc 3종 rc 0 | `09` |
| 익명화 | **`PASS_0_HITS`** | 식별자 집합 0 · PII 패턴 0 · 자체 생성 3파일 2차 0 · 증분 패치 실 식별자 0 | `10`·`PASS_0_HITS` |

---

## 2. EXT-FC-02-A — 독립 채무 판정 최소교정

### 원인 (감사 v8.64 §6.1)
`applyTrancheEligibility` 의 교차 인스턴스 판정이 `서로 다른 접수번호 **OR** 서로 다른 발행일 → 독립 의무` 였다. 같은 채무의 발행결정·정정·전환가액조정·발행결과·전환청구가 모두 다른 접수번호와 발행일을 만들기 때문에 충분한 업무 근거가 아니다(단순 AND 교체도 부족).

### 교정 내용 (`disclosure-eligibility.ts`)
- **`classifyEconomicIdentity(left, right)` → `DISTINCT_OBLIGATION | SAME_OBLIGATION | UNRESOLVED`** (감사 §9.2·§9.3 계약).
  - `SAME_OBLIGATION`: 같은 접수번호, 또는 같은 정정 계열(체인 루트 동일·한쪽이 다른 쪽 문서의 정정).
  - `DISTINCT_OBLIGATION` — **다음을 모두 충족한 쌍만**: ① 양쪽 접수번호 존재·상이 ② 양쪽 발행일 존재·상이 ③ 양쪽 공시 레코드 존재 ④ 양쪽 문서 역할 = **발행결정**(전환가액조정·발행결과·행사/소각·증권신고서·기타·정정만 아님) ⑤ 양쪽 정정 표기 없음 ⑥ 양쪽 다른 문서의 정정 아님 ⑦ 양쪽 각자 정정 계열에서 현재 유효(`chainLatest`) ⑧ 양쪽 발행총액 존재.
  - 그 외 `UNRESOLVED`.
- `applyTrancheEligibility`: `independentAcrossInstances = classifyEconomicIdentity(...) === "DISTINCT_OBLIGATION"` 로 교체. 미확정·동일 쌍에 속한 구성원은 불리한 기본 판정 행 포함 **전원 `HOLD_ECONOMIC_IDENTITY`**(확정 합산 0, 행 삭제 0). 같은 인스턴스 중복 접기(`HOLD_DUPLICATE_GROUP`)·정상 단독 행 소비는 그대로 보존.
- `trancheEconomicIdentityEvidenceFromDisclosure` + `classifyIssuanceDocumentRole`: 공시 제목의 일반 양식 패턴만 사용 — **그룹 번호·회사·접수번호 하드코딩 없음**(FC-A11 검증).
- **소비 로더 3곳 SQL**(신규 DDL·스키마 변경 0): `service.ts:loadLedgerBondTranchesWithState`(공개·관리자 상세·Telegram 렌더·재발송 미리보기 공통), `capital-ledger-store.ts:readLedgerOutstandingForCorp`(관리자 기업 요약), `readVerifiedOverhangByCorp`(오버행 요약)에 `LEFT JOIN dart_disclosures d ON d.receipt_no = t.source_receipt_no` 로 문서 메타데이터를 넘긴다. 세 경로가 `toTrancheEligibilityInput` 공통 어댑터 하나를 거친다.

### 설계 판단 기록
- **양성 근거가 실제 데이터에 없으면 전부 보류된다.** 로컬 운영 덤프의 중복 21그룹 42행 중 위 8조건을 모두 만족하는 그룹은 **0**이다(발행결정 공시가 정정 표기이거나 체인이 같거나 비최신, 또는 전환가액조정·발행결과 문서). 이는 감사 §18이 허용한 “근거 부족 대상만 정확히 보류”에 해당하며, 정상 단독 행(1,755행)과 별개 의무의 임의 삭제는 없다(保有, 삭제 아님). 검증 근거가 실제로 갖춰진 합성 양성 반례로 `DISTINCT` 소비가 가능함을 단위·API 시험으로 확인했다.
- 보류된 행은 삭제되지 않으며 `ledgerBondsHeldCount`·`ledgerBalanceStatus`·`ledgerBalanceConfirmed=false` 로 완전성 상태가 전달된다. 전부 보류인 회사는 Telegram 블록이 “미상환 내역 확인 불가”로 fail-closed, 공개/관리자 화면은 `held`/`partial` 안내로 폴백을 막는다.

---

## 3. EXT-FC-02-B — 조사 스크립트 적층 분리 (`scripts/economic-identity-fc02.mjs`)

- **(a) 원문 존재/완전성**: 그룹별 `none 6 / partial 2 / both 0` — 존재·바이트·해시 지문만 기록. **확정 판정에 쓰지 않는다.**
- **(b) 계약 대조**: `performed: false`, `status: NOT_PERFORMED_NO_CONTRACT_TEXT_EXTRACTION` — 이 스크립트는 원문 본문을 읽지 않으므로 대조를 수행했다고 주장하지 않는다.
- **(c) 독립 채무 확정**: `determineIndependentDebt()` 는 (b)가 수행되어 `DISTINCT_OBLIGATION`이고 (c) 후보 판정도 `DISTINCT_OBLIGATION`일 때만 `CONFIRMED`. 현재 **8/8 `NOT_CONFIRMED_CONTRACT_COMPARISON_NOT_PERFORMED`**.
- `newRuleEligibleCount`·확정/보류 합은 구성원 수 프록시가 아니라 **후보 `applyTrancheEligibility` 실제 출력**(8그룹 합: 적격 0 · 확정 0 · 보류 1,661.64억).
- 산출: `04-FC02-BC-ECONOMIC-IDENTITY-PRIORITY8.json` (식별자 없음, 지문만).

---

## 4. EXT-FC-02-C — 실제 소비 경로 재측정

`scripts/fc02-actual-consumption-verify.mjs` + `fc02-candidate-consumer.mjs` — 폐기 PG 18.7(신원 seal·종료 시 폐기)에 로컬 보존 운영 덤프 사본을 복원하고 **후보 자신의 dist 모듈과 실제 API 서버**를 실행해 측정했다(외부 수집 0·실발송 0·egress 차단 시도 0).

| 측정 경로 | 결과 |
|---|---|
| JS 게이트 (`applyTrancheEligibility`, 2,003행) | 적격 1,755 · 보류 248 · 확정 **44,315,070,069,675원** |
| 메인 로더 (`loadLedgerBondTranchesWithState`, 842사) | 동일 · 불일치 0 |
| 원장 요약 (`readLedgerOutstandingForCorp`, 842사) | 동일 · 상태/건수 불일치 0 |
| 오버행 요약 (`readVerifiedOverhangByCorp`, 842사) | 동일 · 불일치 0 |
| 공개 API `/api/public/disclosures/:id` (8그룹 6사) | 8그룹 확정 노출 **0** · 관리자 API와 패리티 · 게이트 일치 |
| 관리자 API `/api/admin/reports/:id` | 동일 |
| Telegram 첨부 (`attachLedgerBondTranches`) | 로더 일치 · 8그룹 소비 0 |
| SQL 분류식 ↔ JS 판정 (2,003행) | 불일치 **0** |

- **8 우선 그룹**: 확정 소비 **0**, 보류 **1,661.64억**(16행 전부 `HOLD_ECONOMIC_IDENTITY`). 판정 분포 `UNRESOLVED 5 / SAME_OBLIGATION 3`. 기존 제외액 930.1억·양수 합 1,661.64억은 감사 수치와 일치, 대상 지문 16/16 일치.
- **전체**: `unresolved_confirmed_consumption_krw = 0` (`unresolved_confirmed_consumption_allowed: false`). 교정 전 OR 규칙에서 확정 소비되던 21그룹 중 26행(1조 1,752.55억)이 전부 보류로 이동했고, 교정으로 새로 확정 소비된 행은 0. 미확정/동일 보류 총합 4조 1,227.34억(다른 기존 보류 사유 포함 248행).
- SQL 동치: 후보와 독립으로 작성한 SQL 분류식(제목 정규식·체인 키·최신 여부·지문 조건)을 2,003행에 적용해 JS 판정과 대조 → 불일치 0.

한계(정직 기록): 측정은 로컬 보존 덤프 사본(2027-01-01 12:57 KST 시점) 기준이며 그 이후의 실시간 변화는 반영하지 않는다. Telegram 렌더 본문 전체가 아니라 첨부 경로(`attachLedgerBondTranches`) 결과로 검증했다(렌더러는 전부 보류 시 “미상환 내역 확인 불가”를 출력하는 기존 코드 경로 유지).

---

## 5. EXT-FSC-OP01 — 운영 읽기 전용 사전 점검 (요약)

상세는 `07-FSC-OP01-READONLY-PREFLIGHT.md`, `06-FSC-OP01-READONLY-PREFLIGHT.json`.

- **배포본**: `/opt/dart-monitor/current -> releases/2d06f5234018261301610ca72474a69fda299223` · healthz `ok`/`commit=2d06f5234018`/`buildTime=2026-12-23T08:39:00+09:00` · API dist 164파일 · manifest `b893eace…`(리허설 빌드와의 차이는 내장 buildTime 문자열) · systemd `dart-monitor` active(2026-12-23 11:39:29 GMT 기동, NRestarts 1) · releases 3개 보관 · **Render 미사용**(RENDER_* env 없음, VM systemd).
- **서비스**: dart-monitor/dart-collab/codex-watch/postgresql/caddy active, dart-collab-ghsync inactive(기존 의도). 오늘 journal error 4줄 전부 Telegram getUpdates 일시 오류.
- **DB**: PG 18.6 · `dart` 398MB · 54 테이블 · fsync/synchronous_commit on. 신규 컬럼(`dispatch_generation`·`chat_id`·`generation`·`logical_key`)·`dart_delivery_policy`·delivery_identity 인덱스 **부재** → 마이그레이션은 가산형으로 호환. 사전 점검 중복 sent 후보 67그룹(logical_key NULL 유지 → 유니크 충돌 없음).
- **디스크**: 30G 중 19G 사용 / **12G 여유 / 63%** · inode 3%.
- **백업**: 매일 03:20 KST(root cron) · 최신 `dart-20261231T182001Z.sql.gz` 80,245,477 B · status `ok` · `gzip -t` rc 0(읽기 검사) · 8개 보관 · **오프사이트 미설정** · 복구 드릴 미실시.
- **큐 상태(현재)**: chunks sent 2,711 / resolved 51 / **failed·queued·partial_failed·delivery_unknown 0**; disclosures sent 2,013 / skipped 15,672 / quarantined 17; digests sent 62 / preview 2.
- **구버전 워커·재시도 제어**: `startDartBot`은 `DART_API_KEY`·`TELEGRAM_BOT_TOKEN` 부재 시에만 중지, 별도 워커 스위치 없음. 실시간 폴러·스케줄러·재시도·스윕이 모두 구버전 프로세스 안에서 돌고 있음(journal 60초 주기 `DART cycle complete`). 키 검사 전에 DB 쓰기(정리 작업)와 DDL 보장이 실행됨. → **구버전 워커는 프로세스 내 분리 불가** → 감사 §12.1에 따라 “자동 전체 재기동 롤백” 금지, **EXT-FSC-OP01 큐 보존 게이트 절차**(신규 정지 → OS egress 차단 → 스냅샷 → 구버전을 자격 증명 없이 기동 → 조회만 확인 → 스냅샷 해시 대조(변경 0) → 신규 복귀)를 설계로 제시(미실행).
- **독립 전송 차단**: 현재 egress 제한 없음(iptables-nft OUTPUT ACCEPT, firewalld public에 egress 규칙 없음). `opc` passwordless sudo·firewalld·nft·systemd 252·kernel 6.12 확인 → **systemd `IPAddressDeny=any` + `IPAddressAllow=localhost` drop-in**(또는 nft cgroup 매칭)로 OS 수준 차단 실행 가능하나 **아직 미구성·미적용**. 샌드박스의 Node preload 가드는 OS 경계로 인정하지 않는다.

---

## 6. 영향 회귀·빌드

- `tsc --build`(libs) rc 0 · api `tsc --noEmit` rc 0 · admin `tsc --noEmit` rc 0 · api build rc 0(198파일, stamp `commit=f19c3d8`).
- **API 표적 29파일 245/245 PASS** (기존 233 + 신규 규칙 11 + 양성 대조 1) · **Admin 전체 63파일 378/378 PASS** · **R17-G 지정 27파일 417/417 PASS** · **golden63 63/63 문서 changed 0**.
- 신규 규칙 시험 FC-A01~A11: 양성(독립 발행결정 2건)=소비 · 접수번호만/발행일만/둘 다 상이하나 근거 없음=보류 · 비발행결정 문서=미확정 · 정정 표기/정정 연결/비최신=미확정 · 같은 계열=동일 · 한 쌍 미확정 시 전원 보류 · 같은 인스턴스 중복 접기 유지 · 그룹 번호 하드코딩 없음.
- 기존 시험 2건은 근거 보강에 맞게 갱신(구 “다른 인스턴스=별개” 시험을 보류+양성 대조로 교체, 공개 상세 API 회귀에 양성 회차 6 추가).
- UI 무변경 → Chromium UI 계약 재실측은 생략(선행 FC-01 112/112 유효).

---

## 7. 한계·정직 기록

1. **외부 원문 수집 0**(HK Option ①): EXT-FC-02의 “원문 계약 대조”는 수행되지 않았다. 따라서 8그룹은 여전히 미확정이며, 이 보고서는 어느 금액도 확정 오류액/정상 복원액으로 주장하지 않는다. 규칙 교정은 확정 불가 채무가 확정 총액으로 소비되지 않음을 입증한다.
2. 로컬 데이터 기준으로는 양성 근거를 만족하는 실데이터 그룹이 0이어서, 교정 후 중복 21그룹 42행 전부가 보류된다. 이는 의도된 fail-closed이며 삭제가 아니다. 검증 근거가 실제로 갖춰지는 경우의 소비는 합성 양성 반례로만 확인했다.
3. 운영 사전점검은 읽기 전용이며 **운영 마이그레이션·방화벽/egress 차단·복구 드릴은 실행하지 않았다**. 백업은 `gzip -t` 정합성까지만 확인했고 복구 드릴은 미실시, 오프사이트는 미설정이다.
4. 배포본 manifest는 VM에서 읽기 전용으로 계산한 값이며, 샌드박스 리허설 빌드와는 내장 buildTime 차이로 다르다(소스 커밋 동일).
5. UI 브라우저 재실측·전체 231파일 스위트는 이번에 재실행하지 않았다(감사 §17 영향 범위 준수).
6. SQL↔JS 동치는 후보와 독립으로 작성한 SQL 분류식을 사용한 교차 검증이며, 별도 영속 SQL 판정 함수가 제품에 추가된 것은 아니다(제품은 단일 JS 게이트 + 로더 SQL 메타데이터).

---

## 8. 패키지 파일

- `00-REPORT.md` — 본 보고서
- `00-CASE-MANIFEST.json` — 후보·빌드·시험·경계·파일 해시 매니페스트
- `01-AUDIT-REQUEST.md` — 외부 독립 감사 요청(표준 문구·경계 플래그)
- `02-FC02-A-INCREMENTAL-PATCH.diff` — 후보 대비 증분 패치(게시본=원본, 실 식별자 0)
- `02b-FULL-BASE-TO-CANDIDATE-PATCH.diff` / `02c-PATCH-REDACTION-NOTE.json` — 누적 패치 마스킹본·마스킹 기록(제품 적용 금지)
- `04-FC02-BC-ECONOMIC-IDENTITY-PRIORITY8.json` — EXT-FC-02-B/C 그룹별 적층 증거·실제 게이트 결과
- `04b-FC02-A-RULE-UNIT-TESTS.json` — 규칙 단독 시험 요약
- `05-FC02-C-ACTUAL-CONSUMPTION-VERIFY.json` — 실제 소비 경로 측정(8그룹 + 전체)
- `06-FSC-OP01-READONLY-PREFLIGHT.json` / `07-FSC-OP01-READONLY-PREFLIGHT.md` — 운영 읽기 전용 사전점검
- `08-REGRESSION-RESULTS.json` / `09-TEST-RESULTS.md` — 회귀·빌드 결과
- `10-ANONYMIZATION-SCAN.json` · `PASS_0_HITS` · `PASS_0_HITS.json` — 2층 익명화 스캔
- `scripts/` — 재현 스크립트 7종(적층 분석·실제 소비 검증·소비자 실행기·DB 가드·egress 가드·회귀 실행기·익명화 스캔)
- `SHA256SUMS.txt` — 패키지 무결성
