# D-03 EXT-FC-02 경제 신원 최소교정·운영 사전점검 — 외부 독립 감사 요청

- 제출일: 2027-01-02 (KST)
- 작업명: `D03-FC02-ECONOMIC-IDENTITY-CLOSEOUT-01` (외부 감사 v8.64 §6·§16·§17·§18, 게시 커밋 `086f753a742f357045f914fd8dc57c1b3a820eb9` 후속)
- 선행 기준 후보: commit `d31d46f80d2ab035832d70c2e80e3c824916aed3` · tree `f1c8c5c1596b2bb69f206cdb880cf3e992f2a50a` (격리 사본에서 `git write-tree` 바이트 동일 재현 확인)
- **신규 후보**: commit **`f19c3d804e9ef54a599fe161543f423109d30f55`** · **tree `dd7bbeec24dd8422c2d22c425a6af4334c8cdbfe`** · 부모 tree `f1c8c5c1…`(=`d31d46f` tree)
- 후보 대비 변경: **6파일 (`A 1 / M 5 / D 0`, +433/−43)** — 후보 소스 3파일 + 회귀시험 3파일
- base(`2d06f523…`) 대비 누적: **143파일 (`A 76 / M 67 / D 0`)**
- 원본 증분 패치(게시본과 바이트 동일, 실 식별자 0): 43,611 B · sha256 `d828b2a59871ee951e56cec003fa5fe1ddddf025f84a6fab67c4fa9dd50affe0`
- 원본 누적 패치(로컬 전용): 2,985,693 B · sha256 `9f7c3ce466f70c9057dd4760bf09f04d8ba5dd58ecc6d23ee4eee10ecf1dbeb1` · 공개 마스킹본 `02b-FULL-BASE-TO-CANDIDATE-PATCH.diff` sha256 `b6a786a06b8f53c3355ac004928947265de7106bb2cf6e8c6450ad14b0787a32` (제품 적용 금지)
- 빌드: API dist 198파일 manifest `34759128…` · stamp `commit=f19c3d8` · tsc 3종 rc 0
- 경계: `/workspace/dart` 무수정 · 운영 DB 무접촉 · Oracle VM 무변경(읽기만) · 텔레그램 실발송 0 · `rhk103/dart`·`rhk103/DART-` 쓰기 0 · **외부 DART 원문 수집 0**(HK Option ①: 외부 원문 수집 미승인) · `d03_only: true`, `iaas_mixed: false`, `approval_issued: false`, `operationalCutoverReady: false`

## 검토 요청 범위

1. **EXT-FC-02-A — 교차 인스턴스 경제 신원 판정 최소 교정** (`artifacts/api-server/src/dart-bot/disclosure-eligibility.ts`, `capital-ledger-store.ts`, `service.ts`)
   - 제거: “서로 다른 접수번호 **OR** 서로 다른 발행일 → 별개 경제 의무” 규칙.
   - 신규 `classifyEconomicIdentity(left,right)` → `DISTINCT_OBLIGATION | SAME_OBLIGATION | UNRESOLVED`. `DISTINCT`는 두 근거 문서가 ① 공시 레코드 존재 ② 서로 다른 접수번호 ③ 서로 다른 비어있지 않은 발행일 ④ 발행결정 문서(가액조정·발행결과·행사/소각·증권신고서·기타·정정만 아님) ⑤ 정정 표기 없음 ⑥ 다른 문서의 정정 아님 ⑦ 각자 정정 계열에서 현재 유효(`chainLatest`) ⑧ 발행총액 존재 — 를 **모두** 충족할 때만. 같은 접수번호·같은 정정 계열/상호 정정 연결은 `SAME_OBLIGATION`. 그 외 `UNRESOLVED`.
   - 미확정·동일은 구성원 전원 `HOLD_ECONOMIC_IDENTITY`(확정 합산 0, 행 삭제 0). 그룹 번호·회사·접수번호 하드코딩 없음(FC-A11).
   - 3개 소비 로더 SQL(`loadLedgerBondTranchesWithState`, `readLedgerOutstandingForCorp`, `readVerifiedOverhangByCorp`)에 `LEFT JOIN dart_disclosures`로 근거 문서 메타데이터를 공급(신규 DDL·스키마 변경 **0**).
2. **EXT-FC-02-B — 조사 스크립트 적층 분리** (`scripts/economic-identity-fc02.mjs`)
   - (a) 원문 존재/완전성, (b) 계약 대조(`performed:false`), (c) 독립 채무 확정 — 3층 분리. `confirmed`는 (b) 수행·`DISTINCT_OBLIGATION`과 (c) 후보 판정이 모두 참일 때만 → 현재 8/8 `NOT_CONFIRMED_CONTRACT_COMPARISON_NOT_PERFORMED`. 레코드 존재·메타데이터만으로 확정 불가(`metadataAloneNeverConfirms:true`).
   - `newRuleEligibleCount`는 구성원 수가 아니라 **후보 `applyTrancheEligibility` 실제 결과**.
3. **EXT-FC-02-C — 실제 소비 경로 재측정** (`05-FC02-C-ACTUAL-CONSUMPTION-VERIFY.json`, `scripts/fc02-actual-consumption-verify.mjs`, `scripts/fc02-candidate-consumer.mjs`)
   - 후보 자신의 JS 게이트·3개 SQL 로더·원장/오버행 요약·공개/관리자 상세 API(실제 기동)·Telegram 첨부 경로에서 8그룹과 전체 2,003행을 측정.
   - 결과: 8그룹 **확정 0 / 보류 1,661.64억**(16행 전부 `HOLD_ECONOMIC_IDENTITY`), 전체 적격 1,755행 확정 44,315,070,069,675원, 보류 248행, **`unresolved_confirmed_consumption_krw = 0`**, SQL↔JS 판정 불일치 0, 경로 간 불일치 0, 신규 확정 소비 0(교정 전 26행·1조 1,752.55억이 보류로 이동).
4. **EXT-FSC-OP01 + 운영 읽기 전용 사전점검** (`06-FSC-OP01-READONLY-PREFLIGHT.json`, `07-FSC-OP01-READONLY-PREFLIGHT.md`)
   - 배포본 `2d06f523`(healthz·릴리스 경로·dist 164파일), 서비스·PG 18.6·스키마(신규 컬럼/정책 테이블 부재, dup 후보 67), 디스크 63%(12G 여유), 백업(일 03:20 KST·최신 80,245,477 B·gzip -t rc0·오프사이트 없음·복구 드릴 미실시), 큐 상태(현재 failed/queued/unknown 0), 구버전 워커·재시도 제어(키 제거 외 분리 스위치 없음 → §12.1 게이트 절차), 독립 전송 차단(현재 egress 제한 없음; systemd `IPAddressDeny` 등 OS 수준 실행 가능하나 미구성).
5. **영향 회귀** — API 표적 29파일 245/245 · Admin 전체 63파일 378/378 · R17-G 27파일 417/417 · golden63 changed 0 (`08`·`09`). UI 무변경으로 Chromium 재실측 생략(기존 FC-01 계약 유지).
6. **익명화** — 게시 파일 2층 스캔 `PASS_0_HITS`(식별자 집합 + PII/비밀 패턴, 자체 생성 3파일 2차 재스캔 0), 증분 패치 실 식별자 0, 누적 공개 패치는 마스킹본(`02c`).

## 표준 문구
"안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

```json
{"d03_only": true, "iaas_mixed": false, "approval_issued": false, "operationalCutoverReady": false, "external_collection_authorized": false, "external_collection_performed": false, "product_merge_authorized": false, "production_db_write_authorized": false, "deployment_authorized": false, "telegram_real_send_authorized": false}
```
