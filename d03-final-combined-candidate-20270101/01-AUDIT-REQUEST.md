# D-03 최종 결합 후보 — 외부 독립 기술감사 요청

- 대상: `v8.62-TRACK-D-DELTA2-INDEPENDENT-REAUDIT`(커밋 `de745834`) 권고에 따른 **R17-G + Track D DELTA2 최종 제품 후보 결합**과 잔여 4조건(EXT-DD2-M01 화면 완전성 · M02 경제 신원 근거 · M03 자동 원장 접수번호 귀속 · S01 DB 원자적 독점 소유권) 및 TD-20 결합 감사.
- 공개 패키지: `rhk103/DART-` 저장소 `d03-final-combined-candidate-20270101/` (게시 커밋 고정 raw 링크는 전달 메시지 참조).
- 기준 제품 HEAD: `2d06f5234018261301610ca72474a69fda299223` (원본 `/workspace/dart` 무수정).
- 결합 후보: 격리 커밋 `d71a30e6e7e05a05c6d43bd59b505bea0c4f2f4e` · tree `8654dcd2ade646de3bda4ac76db704edacbc6213` (추적 1,514파일, base 대비 141파일 `A 74 / M 67 / D 0`).
- 결합 누적 패치: 원본(로컬 비공개) 2,943,866 bytes, SHA-256 **`d7198abb1fff2302c4c55bbb05569879c07d3b6a2193113c21b96a85bd1f8059`** (64자) — 깨끗한 base 체크아웃에 적용 후 `git write-tree`가 후보 tree와 일치 확인. 공개 `02-COMBINED-PATCH.diff`는 R17-G 소스 주석·회귀시험 픽스처의 실 식별자를 마스킹한 공개본(2,943,935 bytes, SHA-256 `7a5c6c79bd281b8e8fa3bbc7d6171359bfa87907e6a8ec82e602b72567392fac`)이며 그대로 `git apply`하는 용도가 아니다 — `02b-PATCH-REDACTION-NOTE.json` 참조.
- 선행 기준선: R17-G 누적 패치 sha256 `48682700aeca4226e72cfc690c335f51786daf369c2dbeb34bdc1c680559d076` (113파일, tree `d98fa61f…`), Track D DELTA2 누적 패치 sha256 `8e4ef296d405505588cf45a6f817f8b3a2c9c1f84769a7f31004b900731aa9f6` (32파일, tree `afe2404d…`, 게시 `de745834`).
- 경계: 운영 반영·배포 0, 텔레그램 실발송 0, 운영 DB 무접촉, `approval_issued:false`, `operationalCutoverReady:false`, `d03_only:true`, `iaas_mixed:false`. `rhk103/dart` 쓰기 0. IAAS 미혼합.

표준 문구: "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

## 검토 요청 초점 (감사 v8.62 §16.3 FI-01~10 및 잔여 4조건)

1. **TD-20 결합(FI-01·FI-02)** — R17-G 113파일과 Track D DELTA2 32파일을 교집합 6파일 의미 병합으로 결합했다(`03-TD20-MERGE-MATRIX.md`). 어느 파일도 한쪽 일괄 선택하지 않았고, `reports.ts`·`public.ts` 충돌은 양측 보호 계약을 모두 보존하도록 수동 병합했다. 결합 패치가 후보 tree를 재현함을 확인해 달라.
2. **최종 후보 신원·빌드 결속(FI-03)** — 커밋 `d71a30e`·tree `8654dcd2`·API 빌드 스탬프 `commit=d71a30e`·api/admin dist manifest 해시(`00-CASE-MANIFEST.json`, `07-TEST-RESULTS.md`). DELTA2 §12 빌드 스탬프 불일치 해소 여부를 확인해 달라.
3. **금융 핵심 회귀(FI-04)** — R17-G 지정 금융·파서 27파일 417/417 PASS, golden63 63/63 문서 `changedDocs 0`·`changedFields 0`, FC-01~03 실데이터 842개사 3경로 불일치 0·확정잔액 합계 45,490,325,551,694원(변화 0) — `09`, `16`, `07`.
4. **화면 미확정 상태 소비(FI-05 / EXT-DD2-M01)** — `inspector-model.ts`가 서버 `ledgerBalanceStatus`·`ledgerBalanceConfirmed`를 직접 소비하도록 교정. 단위 8/8 + 실제 빌드 Chromium DOM 5상태 × 공개/관리자/동일계약 15/15 PASS(`04-UI-CONTRACT-VERIFY.md/json`). 보류+전부 미확정 혼재 → 부분합 아님, 미확정·조회불가에서 과거 extracted 100억 폴백 0, 정상 회차 보존.
5. **경제 신원(FI-06 / EXT-DD2-M02)** — FC-04 A01 10/10 PASS: 21그룹 42행 → DB 근거 17 별개 + 4 미확정(8구성원·6추가제외), 미확정 그룹 확정 합산 0, 독립 의무 임의 소거 0(`11`).
6. **자동 원장 접수번호 귀속(FI-07 / EXT-DD2-M03)** — `runDartCycle` 자동 분기만으로 수집→저장→원장 연결 후, 회사 전체 `some()`을 제거하고 **이번 접수번호의 정확한 이벤트 행** 1건(`issuance`/`planned`/1,185,000주/118,500,000,000원)으로 어설션한다. 동일 금액·주식수의 과거 미끼 이벤트만 있을 때 새 검사가 실행 전 실패함을 확인하는 부정 반례 포함(`05-AUTO-LEDGER-VERIFY.json`, `15`).
7. **무발송·전달 안전(FI-08)** — FC-08/09 14/14 PASS: 실제 새 프로세스 재기동 차단, 정책 행 부재 fail-closed, 전송자 수준 차단, 모의 전송 0, 과거 억제분 자동 재발송 0.
8. **DB 원자적 독점 소유권·호환 복구(FI-09 / EXT-DD2-S01·M04)** — `06-DB-GUARD-VERIFY.json` 9/9 PASS: PG 18.7·55494·fsync=on·synchronous_commit=on, 실행별 `dart_comb_run_*`, 싱글턴 소유 마커 `INSERT … ON CONFLICT DO NOTHING RETURNING` 원자 획득(동시 8 → 1 승자·7 거부), 타 실행 DB DROP 거부·데이터 유지, 비허용 DB명·무마커 DB 거부, 합성 충돌 시 삭제 없는 거부. FC-11 M04 10/10 PASS(`14`). FC-06/07 B02 6/6 PASS(`13`). FC-05 SQL↔JS 1,150건 불일치 0(`12`).
9. **최종 통합 회귀(FI-10)** — API 표적 28파일 233/233, Admin 전체 62파일 369/369, R17 지정 27파일 417/417, `tsc` 3종 rc 0, `build.mjs`·`vite build` rc 0 (`07-TEST-RESULTS.md`).
10. **한계·적응 기록 확인** — `07-TEST-RESULTS.md` §4에 FC-11 픽스처 적응(빈 extracted→합성 6키, 외부 fetch 모의), UI 목 응답, 전체 231파일 스위트 미재실행, 관리자 빌드 스탬프 부재, MINOR 6건 후속 백로그 분리를 기재했다. 익명화 스캔은 자체 스캔이다(`08-ANONYMIZATION-SCAN.json`, `PASS_0_HITS`).
