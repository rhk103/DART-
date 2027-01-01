# 최종 결합 후보 — 빌드·타입·회귀·표적 시험 결과

- 후보 커밋: `d71a30e6e7e05a05c6d43bd59b505bea0c4f2f4e` · tree `8654dcd2ade646de3bda4ac76db704edacbc6213` (추적 1,514파일)
- 기준 제품 HEAD: `2d06f5234018261301610ca72474a69fda299223` (`/workspace/dart` 무수정)
- 실행 환경: 격리 PG **PostgreSQL 18.7 (Debian 18.7-1.pgdg13+5)**, `127.0.0.1:55494`, **`fsync=on`, `synchronous_commit=on`**, 실행별 폐기용 DB `dart_comb_run_*`(실행 종료 후 DB 단위 DROP). 운영 DB 무접촉.
- 모든 시험은 최종 커밋의 클린 빌드 산출물 기준으로 재실행했다.

## 1. 타입검사·빌드

| 항목 | 결과 | 비고 |
|---|---|---|
| root `pnpm run typecheck:libs` (`tsc --build`) | rc 0 | `final-tsc-libs.log` |
| api-server `tsc -p tsconfig.json --noEmit` | rc 0 | `final-tsc-api.log` |
| dart-admin `tsc -p tsconfig.json --noEmit` | rc 0 | `final-tsc-admin.log` |
| api-server `node ./build.mjs` | rc 0 | dist 198파일, 빌드 스탬프 `version=20270101-2048 commit=d71a30e buildTime=2027-01-01T20:48:49+09:00` |
| dart-admin `vite build` | rc 0 | dist/public 104파일 |

빌드 지문(소스 신원 ↔ 산출물 결속):
- `artifacts/api-server/dist/app.mjs` sha256 `5d374a81847a92945620399c17c2b0601f3ef8ba3ad6541842b1e24d62a17a47` (6,434,078 B)
- `artifacts/api-server/dist/dart-bot/service.mjs` sha256 `b3bd2d654d796140b0ae0aed1cae8bca89d236bfffb1a5f2102378c05c6eed06` (3,229,373 B)
- api dist 전체 198파일 manifest sha256 `b615e95b4793bc1ef67b7ccbb0b0cdf16cd0b99068dd5871cccfe0f168476dfa`
- `artifacts/dart-admin/dist/public/index.html` sha256 `73c3e37bd14233304da3663635234b5a0e94ccbed6c53bf876d943adffa1c10d` (3,511 B)
- admin dist/public 전체 104파일 manifest sha256 `f097811c45f5ff267eea9a2d40b95f47d806df216bf60c9420b7c44fc679dd45`
- API 빌드 스탬프의 commit(`d71a30e`) = 최종 커밋과 일치. 기존 DELTA2 지적(§12, 빌드 스탬프 `7b6290c` ≠ 후보 커밋 `514c646c`)은 최종 후보 클린 재빌드로 해소했다. (관리자 dist는 원래 커밋 스탬프 문자열을 산출물에 넣지 않아 커밋·tree·dist manifest로 결속한다.)

## 2. 단위·회귀 시험 (최종 빌드)

| 영역 | 결과 | 비고 |
|---|---|---|
| Track D 표적 API 28파일 | **233 pass / 0 fail** | DELTA2 233/233과 동일 (목록: disclosure-eligibility, track-a-eligibility-api, dilution-unified, public-sort, withdrawal-display, render-siseon-adjustment, d009-ui-chain, cumulative-funding, e3-d013-disposal-period, flow-kind-derivation, dart-public-transport-and-prospectus, derived-metrics-overhang, company-name-search-api, capital-ledger, ledger-batch-186, dart-golden, track-c-idempotency, dispatch-state-machine, dispatch-state-series2, dispatch-v01-v08, dispatch-cp-repair, parallel-paths-series3, telegram-chunk-balance, batch2-collection-stability, disclosure-issues, issuance-performance, p0-wiring, admin-digests-api) |
| Admin 전체 | **62파일 369 pass / 0 fail** | DELTA2 60파일 356 대비 +2파일/+13테스트: 결합 교집합 영향 + 신규 `d03-m01-ledger-balance-status-contract.test.ts` 8건. DB 의존 1파일 포함 클린 스키마(+Track C/D 마이그레이션 46테이블)에서 실행 |
| R17-G 지정 금융·파서 회귀 27파일 | **27파일 417 tests / 417 pass / 0 fail** | d03-r17a(14) r16a(13) r15a(18) r14a(20) r13a(22) r12a(19) r11a-*(9·10·7·20) r10a(10) r10b(10) r9a(18) r8a(15) r7a(18) r6a(18) r5a(30) r4a(18) r3a(22) r2a(10) r1b-price-conflict(4) r1b-rc2(6) p2a(18) p2c(36) p1d(14) dart-golden(1) parser-root-cause(17) — R17-G 보고 27파일 전건 PASS와 동일 |
| R17-G golden63 (핵심 금융 계산 회귀) | **63/63 문서 · changedDocs 0 · changedFields 0** | R17-G 기준선 `golden63-r17g.json` 대비 직접 해시 비교, extra 0 · missing 0 (`16-R17-GOLDEN63-COMPARE.json`) |
| M01 UI 계약 단위 | 8/8 PASS | `04-UI-CONTRACT-VERIFY.md` §2 |
| M01 실제 브라우저 DOM | 5상태 × 공개/관리자/동일계약 15/15 PASS, console error 0 | §3·`04-UI-CONTRACT-VERIFY.json` |

## 3. B01~B02 · M01~M04 · 자동 원장 · DB 소유권 표적 시험 (최종 빌드)

| 시험 | 결과 | 핵심 값 | 증거 |
|---|---|---|---|
| FC-01~03 B01 잔액 완전성 (실데이터 842개사 3경로 대조 + 합성 반례) | 7/7 PASS | 후보 842개사 · 경로 불일치 **0** · 확정잔액 합계 **45,490,325,551,694원** · unknown 4 · held 222 · 상태 complete 686 / partial 130 / held 26 | `09-B01-FC01-03-BALANCE-PARITY.json` |
| FC-02 B01 HTTP 완전성 | 4/4 PASS | partial/confirmed:false/unknown 1, unconfirmed/confirmed:false/unknown 2, held/held:true/held 2, 실제 0 → complete/confirmed:true | `10-B01-FC02-HTTP-COMPLETENESS.json` |
| FC-04 A01 경제 신원 | 10/10 PASS | 21그룹 42행 → 별개 17 + 미확정 4 · 독립 경제 의무 임의 소거 **0** · 미확정 6행 합계 제외 | `11-M01-FC04-A01-ECONOMIC-IDENTITY.json` |
| FC-05 SQL↔JS 효력일·기준선 동등성 | 10/10 PASS | 1,150건 검사 · 불일치 **0** · 변경 21개사 전건 설명 · 설명 불가 차액 0 · 경계 반례 3건 통과 | `12-M02-FC05-SQL-JS-EQUIVALENCE.json` |
| FC-06·07 B02 누락 청크 논리키·중복 조회 fail-closed | 6/6 PASS | null/빈/공백 모두 `persistence_failed` · 모의 전송 0 · 기존 sent 증거 불변 · 양성 대조 1회 전송 · `DUPLICATE_LOOKUP_FAILED` | `13-B02-FC06-07-MISSING-CHUNK.json` |
| FC-08·09 M03 무발송 지속·자동 원장 | 14/14 PASS | 실제 새 프로세스 재기동 차단 · 정책 행 부재 fail-closed · 외부 전송 0 · **이번 접수번호(autoReceipt)에 정확히 1건의 planned issuance, 1,185,000주 / 118,500,000,000원 귀속** · 동일 금액 과거 미끼 이벤트만 있을 때 종전 some() 검사는 통과하지만 새 접수번호 검사는 실행 전 실패(부정 반례) | `05-AUTO-LEDGER-VERIFY.json`, `15-M03-FC08-09-NOSEND-DURABILITY.json` |
| FC-11 M04 스키마 유지 호환 롤백·증거 보존 복원 DRAFT | 10/10 PASS | 호환 롤백 전송 0·증거 지문 불변 · 왕복 복원 지문 동일 · 해시 변조/미등록 스냅샷/최신증거 덮어쓰기/대상 행 누락 SQL 내부 거부 · 동시 쓰기 `55P03` 차단 | `14-M04-FC11-MIGRATION-RECOVERY.json` |
| EXT-DD2-S01 DB 원자적 독점 소유권·타 실행 삭제 거부 | **9/9 PASS** | PG 18.7·55494·fsync=on·synchronous_commit=on · 동시 8개 실행 → **정확히 1 승자·7 거부(ownership conflict)** · 소유 마커 1행 비덮어쓰기 · 타 실행 DB DROP 거부(데이터 유지) · 비허용 DB명·무마커 DB DROP 거부 · 소유자 자기 DB DROP 양성 대조 · 합성 식별자 충돌 시 삭제 없이 거부 | `06-DB-GUARD-VERIFY.json` |

- 실데이터 검증은 `/workspace/downloads/d03-prod-db-readonly-dump-20270101/dart-prod-readonly-20270101.dump`를 격리 PG 55494의 폐기용 템플릿 DB에 복원(`pg_restore --role=comb_test`, 55테이블, dart_disclosures 17,702행·company_capital_events 32,822행·company_bond_tranches 3,492행·company_equity_baselines 1,150행)한 뒤, 시험마다 새 `dart_comb_run_*` DB로 복제해 실행하고 DROP했다. 덤프 파일은 무수정이며 외부 업로드 0.
- 자동 원장 검증은 `05-AUTO-LEDGER-VERIFY.json` — 시험 함수 `exactReceiptLink(rows, autoReceipt)`가 `receipt_no == autoReceipt && event_type == 'issuance' && status == 'planned'` 행이 정확히 1건이고 `shares_delta=1185000`, `amount_delta=118500000000`인지 어설션한다. `applyCapitalLedgerForDisclosure` 직접 호출 없이 `runDartCycle`의 production 자동 분기만 사용했다.
- DB 가드는 `scripts/comb-db-guard.mjs`: 싱글턴 PK(`lock_key='singleton'`)에 `INSERT … ON CONFLICT (lock_key) DO NOTHING RETURNING run_id` 단일 문장으로 원자적 독점 소유권을 획득한다. 행 단위 일괄 DELETE 기능은 모듈에 없다. `dropOwnRunDatabase`는 대상 DB의 소유 마커 `run_id`가 호출자와 정확히 같을 때만 자기 DB를 DROP한다.

## 4. 한계·정직한 적응 기록

1. **FC-11 시험 픽스처 적응**: 원본 DELTA2 프로브는 시험 공시의 `extracted`가 빈 객체라 `processReport`가 외부 호스트(finance.daum.net·m.stock.naver.com·opendart.fss.or.kr 등)를 호출하는 경로를 탔다. 이 샌드박스에서는 해당 요청이 지연되어 90초 이상 멈췄으므로, ① 시험 공시 `extracted`에 최소 6개 키(합성)를 넣어 `processReport` 네트워크 경로를 회피하고 ② `globalThis.fetch`를 모든 외부 호스트에 즉시 응답하는 모의 함수로 교체했다(실네트워크 0). M04가 검사하는 10개 항목·SQL·부정시험은 DELTA2와 동일하며 전건 통과했다.
2. **UI 브라우저 실측은 합성 fixture 목 응답**: 실 DB 없이 빌드된 관리자 앱의 실제 화면을 Chromium으로 열고 `/api/public/*`·`/api/admin/*` 응답만 합성 데이터로 모의했다. 실데이터 노출 0. API 필드 결속은 소스 수정 + 타입검사 + FC-02 HTTP 실측으로 보완했다.
3. **전체 `node --test` 231파일 스위트는 재실행하지 않았다**: R17-G 보고의 기존 실패 75건(역사 파서·복원 시험)은 DELTA2에서도 기준선으로 분리했으며, 감사 v8.62 §13.2가 요구한 "영향 경로 회귀"에 따라 Track D 표적 28파일(233) + Admin 전체(369) + R17-G 지정 금융·파서 27파일(417) + golden63(63문서, changed 0)을 최종 후보에서 재실행했다.
4. **관리자 dist 빌드 스탬프 없음**: 관리자 빌드는 커밋 스탬프 문자열을 산출물에 넣지 않는다. 관리자 소스 신원은 커밋 `d71a30e`·tree `8654dcd2`·dist 104파일 manifest 해시로 결속했다. API 빌드 스탬프는 `commit=d71a30e`.
5. **교집합 4파일의 무충돌 3-way 병합**: `build.mjs`·`service.ts`·`disclosure-inspector.tsx`·`inspector-model.ts`는 기계적 3-way로 충돌 없이 합쳐졌고(양측 변경이 다른 라인), 의미 보존은 tsc·전체 단위 회귀·golden63·표적 시험으로 확인했다. `service.ts`는 12,690행 규모라 라인 단위 수동 전수 대조는 하지 않았고, R17-G 변경이 모두 보존됐음은 R17-G 지정 회귀 417/417 및 golden63 changedDocs 0으로 확인했다.
6. **물리 전원 장애 내구성 시험 없음**: `fsync=on`·`synchronous_commit=on`을 서버 설정과 가드로 강제·확인했으나 전원 절단 시험은 하지 않았다.
7. **익명화·공개 패치 적응**: 게시 전 스캔(실 식별자 집합 1,667 corp_code·1,287 회사명·17,702 접수번호)에서 R17-G 소스 주석·회귀시험 픽스처의 실 접수번호·회사명·corp_code가 결합 패치에 나타나(34파일) 공개 패치 본문만 `[REDACTED_RCPT]`·`[REDACTED_CORP]`·`[REDACTED_NAME]`로 마스킹했고, 재스캔 **`PASS_0_HITS`**(34파일·0히트)를 확인했다. 원본 패치 해시·tree·테스트·빌드 지문은 `02b-PATCH-REDACTION-NOTE.json`·`00-CASE-MANIFEST.json`에 보존했다. 익명화 스캔은 자체 스캔이며 독립 감사가 아니다(감사 v8.62와 동일한 한계 표기).
8. **MINOR 6건(`EXT-DD2-N01` 등)** 은 감사 권고대로 후속 백로그로 분리했다.

## 5. 경계 준수

- `/workspace/dart` 무수정(HEAD `2d06f523`, 원래 untracked `BLOCKED.md`·`reports/` 외 변경 0). 격리 사본 `/workspace/.tmp/d03_comb_work` 에서만 결합·검증.
- 운영 DB 무접촉(읽기 전용 덤프 사본만 격리 PG에서 사용), 텔레그램 실발송 0(모의 전송자·전송 래치·정책), 외부 실네트워크 fetch 0.
- `approval_issued: false`, `operationalCutoverReady: false`, `d03_only: true`, `iaas_mixed: false`.
- 제품 저장소 `rhk103/dart` 쓰기 0. `rhk103/DART-`에는 이 감사 패키지 신규 폴더만 추가한다.
