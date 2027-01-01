# 최종 후보 — 빌드·타입·회귀·표적 시험 결과

- 후보 커밋: `d31d46f80d2ab035832d70c2e80e3c824916aed3` · tree `f1c8c5c1596b2bb69f206cdb880cf3e992f2a50a` · 추적 1,514파일
- 기준 제품 HEAD: `2d06f5234018261301610ca72474a69fda299223` (`/workspace/dart` 무수정)
- 실행 환경: 실행마다 새로 만든 폐기용 PostgreSQL **18.7 (Debian 18.7-1.pgdg13+5)** 클러스터(동적 자유 포트, `fsync=on`, `synchronous_commit=on`, `closeout-db-guard.mjs`), 운영 DB 무접촉.
- 모든 회귀는 최종 커밋의 클린 빌드 산출물 기준으로 재실행했다.

## 1. 타입검사·빌드

| 항목 | 결과 | 비고 |
|---|---|---|
| root `tsc --build` (`typecheck:libs`) | rc 0 | |
| api-server `tsc -p tsconfig.json --noEmit` | rc 0 | |
| dart-admin `tsc -p tsconfig.json --noEmit` | rc 0 | |
| api-server `node ./build.mjs` | rc 0 | dist **198파일**, stamp `version=20270101-2131 commit=d31d46f buildTime=2027-01-01T21:31:43+09:00` |
| dart-admin `vite build` | rc 0 | dist/public **104파일** |

빌드 지문(소스 ↔ 산출물 결속):
- API dist 전체 manifest sha256 `b254402a78573be17daa1e3eb9f9b08efc98b1b623021cbedfc31d90e764938a` (198파일)
- `artifacts/api-server/dist/app.mjs` sha256 `b0470282ab54e59f8ff8d43f0a3472dacfcbd97383a030e33f13f18c8d79077c` (6,434,082 B)
- `artifacts/api-server/dist/dart-bot/service.mjs` sha256 `fa52ddf3de31bde851922fdcc94d7406a12c5ce1809a6f86b780806233150b2a` (3,229,377 B)
- Admin dist/public 전체 manifest sha256 `84ed9627e93edb39d2eed5404365bc0e9f2e03e663c1e40022795dbf669bc888` (104파일)
- `artifacts/dart-admin/dist/public/index.html` sha256 `bcb4096005d11905119b280a2192feca5a646aee90db54f1f8888ebd3c914c0c` (3,511 B)
- API 빌드 스탬프 commit(`d31d46f`) = 최종 커밋 일치. (관리자 dist는 커밋 스탬프 문자열 없음 — 커밋·tree·manifest로 결속)

## 2. 영향 회귀 (`10-REGRESSION-RESULTS.json`)

| 영역 | 결과 | 비고 |
|---|---|---|
| Admin 전체 | **63파일 378 / 378 pass, 0 fail** | 클린 스키마(`tests/fixtures/local-db-schema.sql`) + Track C/D 마이그레이션(46테이블), `SESSION_SECRET`·더미 Telegram env. 선행 369 + 신규 FC-01 9 |
| API 표적 28파일 | **233 / 233 pass, 0 fail** | `--experimental-strip-types --test --test-concurrency=1` (fixture 격리를 위해 직렬) |
| R17-G 지정 금융·파서 27파일 | **27파일 417 / 417 pass, 0 fail** | |
| golden63 | **63/63 문서 · changedDocs 0 · changedFields 0** | R17-G 기준선 `golden63-r17g.json` sha256 `02534ba7…` 대비, extra 0 · missing 0 |
| FC-01 UI 단위 | 20/20 PASS | 신규 9 + M01 8 + Track A 3 (`05-FC01-UNIT-TEST-RESULTS.json`) |
| FC-01 실제 브라우저 DOM | 11상태 × 공개/관리자/패리티 **112/112 체크**, console 0 | `04-UI-CONTRACT-VERIFY.json` |

## 3. 표적 시험 (최종 후보 기준)

| 시험 | 결과 | 핵심 값 | 증거 |
|---|---|---|---|
| EXT-FC-01 화면 모순 입력 방어 | **9/9 (FC-U01~U08+U01b)** + 브라우저 112/112 | § `03`·`04`·`05` | `03-FC01-UI-CONTRACT-VERIFY.md` |
| EXT-FC-02 경제 신원 8그룹 | 분석 완료 · **미확정 8/8 (MAJOR 유지)** | 기존 제외 930.1억 일치 · 동시 소비 1,661.64억 · 독립 채무 확정 0/8 · 원문 XML none 6/partial 2 | `06-FC02-ECONOMIC-IDENTITY-PRIORITY8.json` |
| EXT-FC-03 DB 생성·폐기 신원 결속 | **16/16 PASS** | D01~D14 (전용 클러스터·atomic 획득·신원 seal·불일치/타 클러스터/stale 폐기 거부·타 실행/미등록/합성충돌 DROP 거부·데이터 무손실·자기 폐기 성공) | `07-FC03-DB-GUARD-VERIFY.json` |
| EXT-FC-04 실제 구버전 호환 롤백 리허설 | **11/11 PASS (FC-R01~R09)** | 실제 구버전 `2d06f52` dist 164파일 vs 후보 `d31d46f` dist 198파일 · 마이그레이션 스키마 기동/재기동 · Telegram 차단 18회(총 22회) · 실발송 0 · 증거 지문 불변 · 재전환 발송 시도 0 · 예상외 오류 검출 | `08-FC04-OLD-VERSION-ROLLBACK-REHEARSAL.json` |
| EXT-FC-N01 익명화 스캔 | **PASS_0_HITS** | 최종 게시 파일 집합 + 자체 생성 파일 2차 재스캔 0 · 식별자 집합/PII 패턴 2층 | `11-ANONYMIZATION-SCAN.json` |

## 4. 한계·정직한 기록

1. **EXT-FC-02는 종결되지 않았다** — 8그룹 모두 로컬 근거만으로 독립 채무를 확정할 수 없다(원문 XML 양쪽 보존 0/8; 비발행결정 공시 유래 3, 정정표기 4, 공시 레코드 부재 1). 외부 원문 수집은 HK 별도 승인 대상.
2. **egress 차단 수준**: `bwrap`·`unshare`·root 부재 샌드박스라 OS 네트워크 네임스페이스 대신 Node `--import` preload 하네스 가드(비루프백 socket.connect `ENETUNREACH`, 비로컬 DNS `ENOTFOUND`, 시도 로그)로 애플리케이션 외부 차단을 구현했다.
3. **공개 패치 마스킹본**: `02-CLOSEOUT-PATCH.diff`는 실 접수번호·corp_code·회사명을 `[REDACTED_*]`로 치환한 열람용이며 그대로 `git apply` 할 수 없다. 원본 sha256·tree로 결속한다.
4. **UI 브라우저 실측은 합성 fixture 모의 API 응답** 기반(실데이터 0).
5. **전체 231파일 `node --test` 스위트는 재실행하지 않았다** — 감사 v8.63 §18 영향 범위만 재실행. 기존 기준선 실패 75건은 별도 기준선 관리.
6. **관리자 dist 빌드 스탬프 부재**, **물리 전원장애 시험 없음**, **일부 하네스 스크립트 절대경로** 유지.

## 5. 경계 준수

- `/workspace/dart` 무수정(HEAD `2d06f523`, 원래 untracked `BLOCKED.md`·`reports/` 외 변경 0).
- 운영 DB 무접촉(읽기 전용 덤프 사본만 임시 폐기 클러스터에 사용), 텔레그램 실발송 0, 실 외부 네트워크 통신 0(하네스 가드로 차단), `rhk103/dart` 쓰기 0.
- `approval_issued: false`, `operationalCutoverReady: false`, `d03_only: true`, `iaas_mixed: false`.
