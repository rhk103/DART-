# D-03 R17-G + Track D DELTA2 최종 결합 후보 — 검증 보고서

- 작성 기준: 2027-01-01 (KST), 격리 PostgreSQL 18.7 (`127.0.0.1:55494`, `fsync=on`, `synchronous_commit=on`)
- 선행 감사: `v8.62-TRACK-D-DELTA2-INDEPENDENT-REAUDIT` (커밋 `de745834e3a6e1d1de3e30f483480a1b0beff130`)
- 기준 제품 HEAD: `2d06f5234018261301610ca72474a69fda299223` (`/workspace/dart`, **원본 무수정**)
- **최종 결합 후보**: 격리 커밋 `d71a30e6e7e05a05c6d43bd59b505bea0c4f2f4e` · **tree `8654dcd2ade646de3bda4ac76db704edacbc6213`** · 추적 1,514파일
- **결합 누적 패치**: `02-COMBINED-PATCH.diff` — 2,943,866 B · SHA-256 **`d7198abb1fff2302c4c55bbb05569879c07d3b6a2193113c21b96a85bd1f8059`** (64자 실바이트) · base 대비 **141파일 (`A 74 / M 67 / D 0`)**
- 범위·경계: `d03_only: true`, `iaas_mixed: false`, `approval_issued: false`, `operationalCutoverReady: false`. 운영 반영·배포 0, 텔레그램 실발송 0, 운영 DB 무접촉, `rhk103/dart` 쓰기 0.
- **판정**: TD-20 결합 + 잔여 4조건(EXT-DD2-M01·M03·S01 및 M02 근거 확인) + B01~B02·M01~M04 표적 시험 + 최종 통합 회귀 **전건 PASS**. 실가동 전환은 별도 승인 사항이며 본 후보는 `approval_issued:false`·`operationalCutoverReady:false`로 유지한다.

---

## 1. 한눈에 보는 결과

| 항목 | 결과 |
|---|---|
| TD-20 R17-G 113 + Track D 32 최종 결합 | **완료** — 교집합 6파일 의미 결합(2파일 수동 충돌 해소, 4파일 무충돌 3-way + 회귀 검증). 후보 tree `8654dcd2` |
| ① TD-20 계보·충돌 해소 | `03-TD20-MERGE-MATRIX.md` — 4버전(base/R17/TrackD/combined) SHA-256·파일별 보존 계약·141파일 산술 |
| ② 공개·관리자 화면 미확정 상태 소비 일치 (EXT-DD2-M01) | **PASS** — 서버 `ledgerBalanceStatus` 직접 소비 교정. 단위 8/8 + 실제 빌드 Chromium DOM 5상태×공개/관리자/동일계약 15/15, console 0 (`04-UI-CONTRACT-VERIFY.md/json`) |
| ③ 자동 원장 정확한 접수번호 귀속 (EXT-DD2-M03) | **PASS** — `runDartCycle` 자동 분기만으로 이번 접수번호에 정확히 1건(issuance/planned/1,185,000주/118,500,000,000원) 귀속 + 동일금액 미끼 부정 반례 통과 (`05-AUTO-LEDGER-VERIFY.json`) |
| ④ 격리 DB 원자적 독점 소유권 (EXT-DD2-S01) | **PASS 9/9** — 싱글턴 소유 마커 원자 획득(동시 8→1 승자/7 거부), 타 실행 DB DROP 거부·데이터 유지, 비허용/무마커 DB 거부 (`06-DB-GUARD-VERIFY.json`) |
| 통합 회귀 & 빌드 | API 표적 28파일 **233/233**, Admin 전체 62파일 **369/369**, R17-G 지정 27파일 **417/417**, golden63 **changedDocs 0**, tsc 3종 rc 0, `build.mjs`·`vite build` rc 0 |
| B01~B02·M01~M04 표적 시험 | FC-01~03 7/7 · FC-02 HTTP 4/4 · FC-04 10/10 · FC-05 10/10(1,150건 불일치 0) · FC-06/07 6/6 · FC-08/09 14/14 · FC-11 10/10 — **전건 PASS** |
| 익명화 스캔 | `08-ANONYMIZATION-SCAN.json` **`PASS_0_HITS`** (34파일, 실 식별자 집합 1,667 corp_code·1,287 회사명·17,702 접수번호 기준; 자체 스캔, 독립 감사 아님). 최초 스캔에서 R17-G 소스 주석·픽스처에 실 식별자가 확인되어 공개 패치만 마스킹 후 재스캔 0건 |

---

## 2. TD-20 — R17-G + Track D 최종 결합

- 기준선 HEAD `2d06f523`의 격리 사본에서 **R17-G 누적 패치 113파일**을 그대로 적용(트리 `d98fa61f…` 일치 = R17-G 원 후보 트리와 동일) → 그 위에 **Track D DELTA2 누적 패치 32파일**을 `git apply --3way --index`로 3자 결합(base=HEAD, ours=R17-G, theirs=Track D).
- 교집합 6파일:
  1. `artifacts/api-server/build.mjs` — 무충돌 3-way. R17-G 파서·정정이력 엔트리 + Track D `idempotency`·`disclosure-eligibility` 엔트리 모두 존재. `build.mjs` rc 0(dist 198파일).
  2. `artifacts/api-server/src/dart-bot/service.ts` — 무충돌 3-way. R17-G 금융·정정·발송 변경 위에 Track D 원장 완전성 로더·발송 멱등/세대·무발송 정책·누락 청크 차단·자동 원장 연결이 적용(R17-G 대비 +1099/−154). R17-G 지정 회귀 417/417·golden63 changed 0·API 233/233으로 보존 확인.
  3. `artifacts/api-server/src/routes/admin/reports.ts` — **수동 충돌 해소**: R17-G `correction-history-snapshot` import와 Track D `deriveLedgerBalanceCompleteness` import를 **둘 다 유지**; 나머지 hunk(정정 이력 복원 + 원장 완전성 응답) 자동 병합.
  4. `artifacts/api-server/src/routes/public.ts` — **수동 충돌 해소**: R17-G의 확장 내부키·recipient 행 투영(EXT-RC1-07)을 보존하고 Track D의 보류 판정 기반 깊이 정화(EXT-D-A02)를 채택해, 깊이 정화 뒤 `recipientDetails`에 R17-G 행 투영을 적용하는 형태로 양측 보호 계약을 동시 보존.
  5. `artifacts/dart-admin/src/components/disclosure-inspector.tsx` — Track D `ledgerNotice` 블록 무충돌 반영 + M01 후속(오버행과 중복 표시 방지).
  6. `artifacts/dart-admin/src/lib/inspector-model.ts` — Track D 방어 필터·안내 자동 병합 + **EXT-DD2-M01 교정**(서버 상태 직접 소비, 비확정 상태 extracted 폴백 금지).
- 교집합 밖 M01 전달 경로 2파일(`portal.tsx`·`portal-parts.tsx`)·`inspector.tsx` 수정 + 회귀 시험 1파일 신규 → 최종 diff 141파일(139 고유 경로 + 2).
- 결합 패치 재현성: 깨끗한 base 체크아웃에 **원본** 결합 패치를 `git apply` → `git write-tree` = `8654dcd2ade646de3bda4ac76db704edacbc6213` 일치. 공개 패키지의 `02-COMBINED-PATCH.diff`는 익명화를 위해 실 식별자를 마스킹한 공개본이며, 원본 바이트 해시·마스킹 범위는 `02b-PATCH-REDACTION-NOTE.json`에 기록했다.

상세: `03-TD20-MERGE-MATRIX.md`.

---

## 3. 잔여 4조건 처리 결과

### ① TD-20 계보·충돌 해소 — 완료
위 §2 및 `03-TD20-MERGE-MATRIX.md`.

### ② 공개·관리자 화면 미확정 상태 소비 일치 (EXT-DD2-M01) — PASS
- 교정: `inspector-model.ts`가 `held`·미확정 수·배열 길이를 재조합하던 안내 로직을 제거하고 서버 `ledgerBalanceStatus`(`complete|partial|held|unconfirmed|unavailable`)·`ledgerBalanceConfirmed`를 직접 소비한다.
  - 보류+전부 미확정 혼재(적격 1회차 NULL + 보류 1건) → 부분합이 아니라 `unconfirmed` "확정하지 않았습니다(0원 확정 아님)".
  - `unconfirmed`·`unavailable`·`held` → 과거 extracted 오버행(100억) 폴백 금지. `unavailable`은 "조회하지 못해"로 명시(조회 성공·0원 오인 금지).
  - `partial` → 확인 가능한 원장 회차만의 부분합만 표시, extracted 폴백 금지.
  - `complete` → 정상 원장 금액·기존 공시 정보 보존(원장 회차 없으면 기존 extracted 폴백 유지).
  - 공개(`portal.tsx`)·관리자(`inspector.tsx`) 모두 같은 필드를 같은 모델에 전달하고 `DisclosureInspector`를 공유한다.
- 실측: 단위 8/8 + 실제 빌드 Chromium DOM 5상태 × 공개(`/portal?d=`)/관리자(`/reports`)/안내 문장 동일계약 15/15 PASS, console error 0.
- 증거: `04-UI-CONTRACT-VERIFY.md`, `04-UI-CONTRACT-VERIFY.json`.

### ③ 자동 원장 연결 정확한 접수번호 이벤트 검증 (EXT-DD2-M03) — PASS
- `runDartCycle` production 자동 분기만 사용(직접 원장 함수 호출 없음) 후, 회사 전체 `some()` 검사를 제거하고 **이번 접수번호(`autoReceipt`)의 정확한 이벤트 행**을 어설션한다: `receipt_no == autoReceipt && event_type == 'issuance' && status == 'planned'` 정확히 1건, `shares_delta=1185000`, `amount_delta=118500000000`.
- 부정 반례: 같은 회사에 동일 금액·주식수이지만 다른 접수번호인 미끼 이벤트를 심은 뒤, 종전 `some()` 검사는 통과하지만 새 접수번호 귀속 검사는 실행 전 실패함을 확인(`fc09_negative_counterexample_decoy_same_amount_not_accepted` PASS). 자동 연결 후에는 미끼가 prune되고 이번 접수번호 planned 1건만 남는다.
- 증거: `05-AUTO-LEDGER-VERIFY.json`, `15-M03-FC08-09-NOSEND-DURABILITY.json` (14/14 PASS).

### ④ 격리 DB 원자적 독점 소유권 가드 (EXT-DD2-S01) — PASS 9/9
- `scripts/comb-db-guard.mjs`: 127.0.0.1:55494 · PG 18.7 · `dart_comb_run_<tag>` · `fsync=on`·`synchronous_commit=on`을 강제. 싱글턴 소유 테이블(`lock_key='singleton'` PK)에 단일 `INSERT … ON CONFLICT (lock_key) DO NOTHING RETURNING run_id` 문장으로 **DB 단위 원자적 독점 소유권**을 획득한다(패자는 ownership conflict로 거부, 기존 소유자 덮어쓰기 0).
- 검증(`06-DB-GUARD-VERIFY.json`): G01 격리·내구성 / G02 URL·DB명 거부 / G03 재획득 거부·비덮어쓰기 / **G04 동시 8개 → 정확히 1 승자·7 거부, 소유 마커 1행** / G05 타 실행 DB DROP 거부·데이터 유지 / G06 비허용/시스템 DB DROP 거부 / G07 무마커 DB DROP 거부·데이터 유지 / G08 소유자 자기 DB DROP 양성 대조 / G09 합성 식별자 충돌 시 삭제 없는 거부.
- 프로브 전 실행은 오케스트레이터가 매번 새 `dart_comb_run_*` DB를 만들고 종료 후 DROP했다. 행 단위 일괄 DELETE 기능은 가드에 없다. 격리 PG `55494`는 시험 종료 후 정지했고 `postmaster.pid`·리스너 없음.

---

## 4. 통합 회귀·빌드·표적 시험 요약 (최종 커밋 클린 빌드 기준)

- `tsc --build`(libs) 0 · api `tsc --noEmit` 0 · admin `tsc --noEmit` 0
- api `node ./build.mjs` rc 0 · dist 198파일 · 빌드 스탬프 `version=20270101-2048 commit=d71a30e buildTime=2027-01-01T20:48:49+09:00`
- admin `vite build` rc 0 · dist/public 104파일
- API 표적 28파일 **233 pass / 0 fail** · Admin 전체 62파일 **369 pass / 0 fail** · R17-G 지정 금융·파서 27파일 **417 pass / 0 fail**
- R17-G golden63: **63/63 문서 · changedDocs 0 · changedFields 0**
- 표적 시험: FC-01~03 **7/7**(842개사 3경로 불일치 0·확정잔액 45,490,325,551,694원·unknown 4·held 222) · FC-02 HTTP **4/4** · FC-04 A01 **10/10**(21그룹 42행 → 17 별개/4 미확정, 임의 소거 0) · FC-05 SQL↔JS **10/10**(1,150건 불일치 0) · FC-06/07 **6/6** · FC-08/09 **14/14** · FC-11 **10/10** · DB 가드 **9/9**
- 상세 표·지문·한계: `07-TEST-RESULTS.md`, `00-CASE-MANIFEST.json`.

---

## 5. 한계·정직 기록

1. **FC-11 시험 픽스처 적응**: 빈 `extracted` 때문에 `processReport`가 외부 호스트(finance.daum.net·m.stock.naver.com·opendart.fss.or.kr 등)를 호출해 샌드박스에서 지연됐다. 시험 공시 `extracted`를 합성 6키로 채워 그 경로를 회피하고 `globalThis.fetch`를 모의로 대체(실네트워크 0)했다. M04가 검사하는 10개 항목·SQL·부정시험은 그대로 전건 통과했다.
2. **UI 브라우저 실측은 합성 fixture 모의 API 응답**으로 실제 빌드 앱을 Chromium headless shell에서 구동해 DOM을 검사했다(실데이터 0). 서버 응답→화면 필드 결속은 소스 수정·타입검사·FC-02 HTTP 실측으로 보완했다.
3. **전체 231파일 `node --test` 스위트는 재실행하지 않았다**(R17-G 기존 실패 75건은 기준선 분리 항목). 감사 §13.2 영향 경로에 따라 Track D 표적 28 + Admin 전체 62 + R17-G 지정 27 + golden63을 최종 후보에서 재실행했다.
4. **관리자 dist 빌드 스탬프 부재**: 관리자 빌드는 커밋 문자열을 산출물에 남기지 않는다. 커밋·tree·dist manifest 해시로 결속했고, API 빌드 스탬프는 `commit=d71a30e`로 커밋과 일치한다.
5. **교집합 4파일 무충돌 3-way**: 기계적 병합 후 tsc·회귀·golden63·표적 시험으로 의미 보존을 확인했다. `service.ts`(12,690행)는 라인 전수 수동 대조 대신 R17-G 지정 회귀 417/417·golden63 changedDocs 0으로 보존을 입증했다.
6. **물리 전원 장애 내구성 시험 없음**: `fsync=on`·`synchronous_commit=on`을 서버 설정·가드로 확인했다.
7. **익명화 스캔은 자체 스캔**이며 독립 감사가 아니다. 게시 전 스캔에서 R17-G 소스 주석·회귀시험 픽스처의 실 접수번호·회사명·corp_code(34파일)가 결합 패치에 나타난 것을 확인해, 공개 패치 본문만 마스킹(발생 118/2/94회) 후 재스캔 `PASS_0_HITS`를 받았다. 이 때문에 공개 패치는 바이트 적용본이 아니라 증거 열람용 익명화본이며, 원본 패치 해시·후보 tree·테스트·빌드 지문으로 소스를 결속했다.
8. **MINOR 6건(`EXT-DD2-N01` 등)** 은 감사 권고대로 후속 백로그로 분리했다.

---

## 6. 패키지 파일

- `00-REPORT.md` — 본 보고서
- `00-CASE-MANIFEST.json` — 후보 신원·빌드 지문·시험·경계·파일 해시 매니페스트
- `01-AUDIT-REQUEST.md` — 외부 독립 감사 요청(표준 문구 포함)
- `02-COMBINED-PATCH.diff` — 공개용 익명화 결합 누적 패치(실 식별자 마스킹본)
- `02b-PATCH-REDACTION-NOTE.json` — 원본 결합 패치 해시·마스킹 범위·사유(실 값 미기재)
- `03-TD20-MERGE-MATRIX.md` — 교집합 6파일 4버전 해시·병합 근거·보존 계약
- `04-UI-CONTRACT-VERIFY.md` / `.json` — EXT-DD2-M01 화면 계약 단위·실브라우저 실측
- `05-AUTO-LEDGER-VERIFY.json` — EXT-DD2-M03 정확 접수번호 원장 귀속·부정 반례
- `06-DB-GUARD-VERIFY.json` — EXT-DD2-S01 원자적 소유권·타 실행 삭제 거부 9검사
- `07-TEST-RESULTS.md` — 빌드·타입·회귀·표적 시험·한계
- `08-ANONYMIZATION-SCAN.json`, `PASS_0_HITS`, `PASS_0_HITS.json` — 게시 전 익명화 스캔
- `09`~`16` — FC-01~03(B01) · FC-02 HTTP · FC-04(A01) · FC-05(SQL↔JS) · FC-06/07(B02) · FC-11(M04) · FC-08/09(M03) 원시 결과 · R17-G golden63 비교
- `migration/` — Track C/D 마이그레이션·증거 보존 롤백/복원 DRAFT SQL(운영 적용 금지, 격리 드라이런 전용)
- `scripts/` — 가드·표적 프로브·브라우저 UI 실측 스크립트(재현용)
- `SHA256SUMS.txt` — 패키지 무결성
