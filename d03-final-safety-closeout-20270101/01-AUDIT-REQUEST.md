# D-03 최종 안전 종결·구버전 리허설 — 외부 독립 감사 요청

- 제출일: 2027-01-01 (KST)
- 작업명: `D03-FINAL-SAFETY-CLOSEOUT-AND-CUTOVER-REHEARSAL-01`
- 선행 감사: `v8.63-FINAL-COMBINED-INDEPENDENT-AUDIT` (`bb17835549d6fc5096d216c4b36efb6c7156bf81`)
- 기준 제품 HEAD(무수정): `2d06f5234018261301610ca72474a69fda299223`
- 선행 결합 후보: commit `d71a30e6e7e05a05c6d43bd59b505bea0c4f2f4e` · tree `8654dcd2ade646de3bda4ac76db704edacbc6213`
- **최종 후보**: commit `d31d46f80d2ab035832d70c2e80e3c824916aed3` · **tree `f1c8c5c1596b2bb69f206cdb880cf3e992f2a50a`** · 추적 1,514파일
- base 대비 변경: **142파일 (`A 75 / M 67 / D 0`)** · 비공개 원본 패치 2,958,152 B sha256 `ccc586176279d75a15c4c41667131cb9f317d0841ae333efd9bcb87d46c49342`
- 공개 마스킹 패치: 2,958,221 B sha256 `31e0503145e26f0f4c72fb977260dff93a1f63ade4548ea1d187d6b667b7397a` (제품 적용 금지)

## 검토 요청 범위
1. **EXT-FC-01** — `inspector-model.ts` 공통 실질 확정 판정·모순 입력 폴백 금지·NULL/0원 구분·FC-U01~U08(+U01b) 9/9·실브라우저 11상태 112체크 (`04`·`05`).
2. **EXT-FC-02** — 8그룹(기존 제외 930.1억 / 양수 동시 소비 1,661.64억) 로컬 근거 보고: 독립 채무 확정 0/8, 원문 XML none 6/partial 2, 비발행결정 공시 유래 3·정정표기 4·공시 레코드 부재 1. **MAJOR 미확정 유지**(`06`). 외부 원문 수집은 HK 별도 승인 사항.
3. **EXT-FC-03** — 실행별 전용 폐기 클러스터·생성/폐기 신원 seal 결속·타 실행/미등록/합성충돌 DROP 무접촉 거부 16/16 (`07`·`scripts/closeout-db-guard.mjs`).
4. **EXT-FC-04** — 실제 구버전 빌드(`2d06f52`, dist 164파일) 기동·재기동·조회/저장·독립 egress 차단(Telegram 시도 18회 차단·실발송 0)·증거 보존·신규 후보 재전환(발송 시도 0)·예상 외 오류 검출 11/11 (`08`).
5. **EXT-FC-N01** — 최종 게시 파일 집합 익명화 스캔(식별자 집합 + PII 패턴 2층), 자체 생성 파일 제외 정책, 공개 패치 마스킹 기록 (`11`·`02b`).
6. 영향 회귀·빌드 — Admin 63파일 378/378 · API 표적 28파일 233/233 · R17-G 27파일 417/417 · golden63 changed 0 (`09`·`10`).

## 경계
- `/workspace/dart`(2d06f523) 무수정 · 운영 DB 무접촉 · 텔레그램 실발송 0 · `rhk103/dart` 쓰기 0 · 실 외부 수집 0 · IAAS 혼합 없음(`d03_only:true`, `iaas_mixed:false`).
- `approval_issued: false`, `operationalCutoverReady: false` — 운영 전환은 HK 별도 승인 대상.

## 표준 문구
"안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"
