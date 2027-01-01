# D-03 Track D DELTA2 — 최종 후보 마감 교정 보고서

- 작성 기준: 2027-01-01 (KST), 격리 PG 18.7 (`127.0.0.1:55493`)
- 선행 감사: `v8.61-TRACK-D-DELTA1-INDEPENDENT-REAUDIT` (커밋 `96a37645`)
- 기준 제품 HEAD: `2d06f5234018261301610ca72474a69fda299223` (`/workspace/dart`, 원본 무수정 유지)
- 기준 통합 패치: `01-INTEGRATED-PATCH.diff` SHA-256 `eed69e5704235acc21a9e0ab75cc202fdc2dc4a62acb770d1c740be30a2e2bf9` (64자 실바이트 일치 확인 — DELTA1의 63자 오기 `ee69e570…` 정정)
- DELTA2 패치: `01-DELTA2-PATCH.diff` (14파일, +434 / -182)
- DELTA2 누적 통합 패치: `02-FULL-INTEGRATED-PATCH.diff` (HEAD 대비 32파일, 실바이트 SHA-256은 파일/SHA256SUMS 참조)
- 범위: `d03_only: true`, `iaas_mixed: false`, `approval_issued: false`, `operationalCutoverReady: false`
- 경계: 운영 반영·배포 0, 텔레그램 실발송 0, 운영 DB 무접촉, `rhk103/dart` 쓰기 0 (감사 패키지 게시 제외), `R17-G`/`Option A`/`P2-R18`/`FV-03` 재개 없음.

## 1. 지적 사항별 교정 요약

| ID | 판정 | 교정 | 증거 |
|---|---|---|---|
| `EXT-DD1-B01` | PASS | `deriveLedgerBalanceCompleteness` 단일 판정식으로 로더·원장요약·오버행·공개/관리자 API 완전성 통일. 오버행 후보 SQL이 `outstanding_amount IS NULL` 행도 포함. 상태 `complete / partial / held / unconfirmed / unavailable`. 공개/관리자 상세에 `ledgerBondsHeldCount`, `ledgerBondsUnknownBalanceCount`, `ledgerBalanceStatus`, `ledgerBalanceConfirmed` 추가 | `04`, `05` |
| `EXT-DD1-B02` | PASS | `sendMissingTelegramChunks` 진입 시 `logicalKey` null/빈/공백이면 저장 시도조차 하지 않고 `persistence_failed` — 모의 전송 0, 기존 sent 증거 불변. `assertDispatchable`에 `chunk_logical_key_missing` 차단 분기. 중복 문맥 조회 실패는 `HOLD_DUPLICATE_GROUP / DUPLICATE_LOOKUP_FAILED` 로 보수 차단 | `10` |
| `EXT-DD1-M01` | PASS | 교차 인스턴스 독립성은 **서로 다른 비어 있지 않은 접수번호 또는 발행일**만 근거로 인정. 같은 접수번호·같은 발행일·근거 부재(금액 차이만)는 해당 인스턴스 구성원 **전원** `HOLD_ECONOMIC_IDENTITY`(기본 판정 전에 전체 행으로 판정). A01 재분류 17 별개 / 4 미확정, `\|\| true` 제거 | `07` |
| `EXT-DD1-M02` | PASS | 저장된 정산 이벤트 효력일 계약을 `effective_date` 컬럼 → `rcept_dt` 폴백으로 고정, JS에서 `detail.effectiveDate` 판독 제거. SQL↔JS 1,150 전수 불일치 0, 경계 반례 3건 통과. 실데이터 `effective_date` NULL 0행 · detail≠컬럼 0행 | `06` |
| `EXT-DD1-M03` | PASS | 지속 무발송 정책 ON의 **실제 새 프로세스 재기동** 차단, 정책 행 부재 시 fail-closed(`row_missing`), 전송자 수준 `DART_TELEGRAM_TRANSPORT=disabled` 래치로 시험 발송·직접 메시지·청크 차단, 관리자 시험 전송은 미리보기 응답(`preview:true, delivered:false`). 수집→저장→자동 원장 연결(FC-09)을 `runDartCycle` 자동 분기만으로 확인(직접 원장 함수 호출 없음) | `09` |
| `EXT-DD1-M04` | PASS | 운영 기본 복구 계약을 **스키마 유지 애플리케이션 롤백**으로 명시(신규 컬럼·인덱스·정책 테이블 유지, 전송 차단, 구 앱 insert 동작, 증거 지문 불변). 증거 보존 롤백/복원 SQL은 DRAFT로 내부 해시·스냅샷·누락·최신증거·동시쓰기 잠금 강제 | `11` |
| `EXT-DD1-S01` (§10) | PASS | 검증 DB 가드 방법 A: 실행마다 새 폐기용 DB(`dart_d2_run_*`)만 허용, 이전 실행 마커 0 확인, 합성 식별자 충돌은 **삭제 없이 거부**, 실행 종료 후 DB 단위 폐기. 광범위 DELETE 정리 제거(노송 프로브) | 스크립트 `db-target-guard.mjs` |
| `EXT-DD1-N01` (§2.2) | PASS | 기준 패치 SHA-256 64자 실바이트 `eed69e…2bf9` 로 정정(리포트·매니페스트·본문 일치) | 본 문서 §기준 |
| `EXT-DD1-N02` | PASS | A01 설명 문구를 17 별개 / 4 미확정 및 DB 근거 수준으로 정정 | `07` |
| `EXT-DD1-N05` | PASS | 동일 프로세스 신규 사이클과 구분해 **실제 자식 프로세스 재기동** 측정 추가 | `09` |
| `TD-20` (§12) | PARTIAL | R17-G 113파일 누적 패치 실물·해시 확인 및 교집합 6파일 산출. 단, 제품 HEAD에 R17-G 미포함(역적용 실패)이며 본 DELTA2 후보는 HEAD+Track D 누적 32파일 트리 — R17-G 결합 통합은 **미수행**(브리프의 R17-G 재개 금지 준수, 계보만 명시) | `13` |

## 2. 실측 결과 요약

### 2.1 회귀 테스트
- API 28파일 **233 pass / 0 fail**, Admin 60파일 **356 pass / 0 fail** (합계 589 pass, 0 fail).
- `tsc --noEmit` api-server·dart-admin 0, API `build.mjs` 0, dart-admin `vite build` 0.
- 상세: `12-TEST-RESULTS.md`.

### 2.2 실 PG 18.7 표적 시험 (모두 폐기용 신규 DB)
- FC-01~03 B01: 실데이터 **842개사** 3경로 불일치 **0**; 확정 잔액 합계 45,490,325,551,694원(변화 0); `unknownCount` 4, `heldCount` 222; 상태 `complete` 686 / `partial` 130 / `held` 26. NULL 후보 45행, 미확정으로 partial 전환 2개사, 교차 인스턴스 모호 8행(양수 잔액 0원), M01 보류로 양수 합계 변화 0. 합성 FC-01/02/03a/b/c 모두 통과.
- FC-02 HTTP: `partial/confirmed:false/unknown 1`, `unconfirmed/confirmed:false/unknown 2`, `held/held:true/held 2`, 실제 0 → `complete/confirmed:true` — 4/4.
- FC-05 SQL↔JS: 1,150건 불일치 0, 경계 3반례 포함 560/500 일치, 9/9.
- FC-04 A01: 21그룹/42행, 17 별개 + 4 미확정(G01·G02·G11·G17), 이전 규칙 실제 제외 12행/93,010,000,000원 → 새 규칙은 미확정 4행만 보류, 별개 의무 임의 제거 0, 10/10.
- FC-08/09 M03: 13/13 — 실제 재기동 차단, 정책 행 부재 fail-closed, 제한 모드 시험/직접 전송 0 및 관리자 미리보기 200, 기존 대기열·재시도·다이제스트 0, 과거 억제분 자동 재발송 0, 자동 원장 계약값(발행 1,185,000주 / 118,500,000,000원) 일치, 실네트워크 0.
- FC-06/07 B02: 6/6 — logicalKey null/빈/공백 모두 `persistence_failed`·모의 전송 0·기존 sent 증거 불변, 유효 키 양성 대조 1회 전송, 중복 문맥 조회 실패 `DUPLICATE_LOOKUP_FAILED`.
- FC-11 M04: 10/10 — 스키마 유지 호환 롤백(증거 지문 불변, 전송 0), 증거 보존 롤백/복원 2회 왕복 지문 동일(스냅샷 2개, 아카이브 14행), 해시 변조·미등록 스냅샷·최신 증거 덮어쓰기·대상 행 누락 모두 SQL 내부에서 거부, 동시 쓰기 잠금(`55P03`) 차단.

### 2.3 한계·미확인
- 익명화 스캔은 게시 전 이 패키지 파일을 대상으로 1회 수행한 자체 스캔이며 독립 감사가 아니다(결과 `08-ANONYMIZATION-SCAN.json`).
- TD-20 R17-G 113파일 결합은 이번 범위에서 수행하지 않았다. 제품 HEAD에 R17-G가 없고 브리프가 R17-G 재개를 금지하므로, 실가동 전환 전 소유자 결정(결합 후보 구성 여부)이 필요하다. 상세 `13-TD20-PROVENANCE.json`.
- B02 호출부(assertDispatchable)의 `chunk_logical_key_missing` 분기는 공시 행이 저장된 경로에서 `logicalKeyForDisclosureRow`가 항상 비어 있지 않은 해시를 만들므로 정상 데이터에서는 도달하지 않는 방어 분기다. 함수 자체의 null/공백 차단이 1차 방어이며 부정시험으로 확인했다.
- 격리 PG는 fsync=on/synchronous_commit=on으로 기동해 검증했다. 전원 장애 내구성 시험은 하지 않았다.

## 3. 패키지 파일
- `00-REPORT.md` — 본 보고서
- `00-CASE-MANIFEST.json` — 재현·검증 매니페스트(지문·테스트·경계)
- `01-AUDIT-REQUEST.md` — 외부 감사 요청 및 표준 문구
- `01-DELTA2-PATCH.diff` / `02-FULL-INTEGRATED-PATCH.diff`
- `03-FIX-MATRIX-6-ITEMS.md` — 6건+가드+해시+TD-20 교정 매트릭스
- `04`~`11` — 표적 시험 JSON 결과
- `12-TEST-RESULTS.md` — 회귀 시험 결과
- `13-TD20-PROVENANCE.json` — TD-20 계보·교집합·빌드 지문
- `08-ANONYMIZATION-SCAN.json`, `PASS_0_HITS`, `PASS_0_HITS.json`
- `SHA256SUMS.txt`, `migration/`, `scripts/`
