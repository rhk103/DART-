# D-03 v8.56 Track D 통합 후보 — D-03 외부 감사 최종 판정 요청서

- **case_id**: `D03-TRACK-D-INTEGRATED-E2E-001`
- **패키지 폴더**: `d03-track-d-integrated-e2e-20270101/` · **저장소**: `rhk103/DART-` (`main`, public)
- **요청 성격**: `D-03` 외부 독립 기술감사 **최종 판정 요청** — `D-03 v8.56 Track D`(Track A 자격·오염 차단 + Track C 멱등성의 **A+C 통합 후보**, 실 PostgreSQL 18.7 마이그레이션 드라이런·롤백 리허설, Track A 소비 지표 재검증, Track C 무발송 E2E, 무발송 ON 전체 사이클, 타입·빌드·회귀 테스트)
- **git 부모 (= 게시 직전 `rhk103/DART-` `main` HEAD)**: `97e931b3eea8d111696cfcfb01a8a3c91960b21d` — `eb9d686e`(빈 인덱스 커밋으로 전 저장소 내용이 삭제됐던 사고 커밋)를 되돌려 `78e95d54` 시점 트리를 복원하고 `iaas-core-field-pilot-01-prep-20270101/`을 유지한 revert 커밋. **이 게시 커밋 자체는 신규 폴더 `d03-track-d-integrated-e2e-20270101/`만 추가**하며 기존 파일 수정·삭제는 0건입니다(IAAS 항목 0건).
- **직전 D-03 게시 커밋**: `912b5c9d11ea53288531235709a89bc29ae3bf4c` (`d03-r17-option-a-host-proof-delta1-20270101/`, 5파일). 그 사이 `main`에는 별도 IAAS 게시/revert 커밋 3건(`78e95d54`, `eb9d686e`, `97e931b3`)만 있으며 이 게시 커밋의 변경과 무관합니다.
- **제품 기준선 (무수정)**: `rhk103/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` — `product_writes: 0`. 통합 패치·드라이런·E2E는 전부 격리 사본에서만 수행했습니다.
- **성격·경계**: 로컬 완성본입니다 — 운영 DB 접촉·변경 **0**, 배포 **0**, 백필 **0**, 실 텔레그램 발송 **0**, `rhk103/dart` 쓰기 **0**. `d03_only: true`, `iaas_mixed: false`, `approval_issued: false`, `operationalCutoverReady: false`.
- **작성**: 2027-01-01 (Asia/Seoul)

---

## 0. 요청 사항 및 판정 기준

> **"안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"**

위 기준으로 아래에 대해 **D-03 외부 감사의 최종 판정**을 요청합니다. 비차단·문서/메타 지적은 별도로 분리해 주시고, 실가동에 가장 빠른 최단 경로 관점에서 판정·권고해 주세요.

1. **최종 판정 (v8.56 Track D 통합 후보)** — `01-INTEGRATED-PATCH.diff`(23파일 **+3,362 / −224**, sha256 `ee69e5704235acc21a9e0ab75cc202fdc2dc4a62acb770d1c740be30a2e2bf9`, 클린 HEAD `2d06f523`에서 `git apply --check` 통과)를 실가동 최단 경로에 올릴 수 있는지, 남은 BLOCKER/MAJOR와 해소 경로는 무엇인지 판정해 주세요.
2. **A+C 통합 충돌 해소의 적정성** — 두 트랙이 같은 경로에 각각 신규 작성한 `disclosure-eligibility.ts`를 **758줄 단일 정본**으로 재작성(반환 계약 `{eligible, reasonCodes, statusBucket}` 하나, `statusBucket` 대문자 `ELIGIBLE`/`HOLD_*`, `eligible !== true`이면 `reasonCodes[0] = HOLD_NOT_ELIGIBLE`, Track A·C 사유 코드를 함께 방출, `extracted` 속성 유무로 값 행/저장 공시 행 분기). `logical_key` 정본은 `idempotency.ts`로 일원화하고 `disclosure-eligibility.computeLogicalKey`는 Track A 입력명을 받아 위임(계약 등가 실측 `true`). Track C 신규 테스트 **1줄만** `statusBucket === "eligible"` → `"ELIGIBLE"`로 적응, 나머지 A/C 테스트는 무수정 통과. `tests/gate-files.txt`는 append only. `build.mjs` 중복 엔트리 1회 정리, `service.ts` 중복 import 병합, `routes/admin/reports.ts` A·C 영역 모두 보존. 통합으로 발송 게이트가 Track A 극단값 임계(`EXTREME_SHARES` 1억주+ · `C01` 과대 소각 · `EXTREME_AMOUNT` 10조+)도 함께 차단하게 된 점(소급 격리 없음).
3. **실 PostgreSQL 18.7 마이그레이션 드라이런·복구 리허설** (`03-MIGRATION-DRYRUN.md`, `logs/`) — 읽기 전용 덤프(PG 18.6 원본, sha256 `01268e67…`, 82,195,053 B, 무변경)를 격리 **실 PG 18.7**(`127.0.0.1:55491`, PGlite 아님)에 복원 → 54테이블(공시 17,702 · 트랜치 3,492 · 자본이벤트 32,822 · 기준선 1,150 · 조각 2,762 · 다이제스트 64) → 마이그레이션 적용 rc 0(컬럼 5 · 인덱스 3) → **§ROLLBACK rc 0**(컬럼 0 · 인덱스 0 · 행 수 불변) → **재적용 rc 0**(컬럼 5 · 인덱스 3 복원). 적용 시점 실측 `logical_key` 충돌 **0**(기존 행 전부 NULL). 전 공시 게이트 전수 평가 **적격 17,459 / 보류 243**(`HOLD_EXTREME_VALUE` 149 · `HOLD_ANOMALY_DATE` 94; 소급 격리 없음).
4. **Track A 소비 지표 재검증** (`04-TRACK-A-METRICS-REVALIDATION.json`, **9/9 `allPassed=true`**, Track A 보고 수치와 전건 일치) — 실 PG 18.7 사본·통합 빌드 dist 기준: `pending_review` 보류 유출 181행/2,511,568,952,467원 → **0** · `C-04` 103행/1,321,696,003,168원 → **0** · `C-05b` 미래 발행일 36행 → **0** · `C-02` 19행/18개사 → **0** · `C-03` 극단 신주 2행 → **0** · `C-07` 21그룹/42행/과대 421,452,120,125원 → **0** · 40조 안전정수 오류 0 · SQL↔JS 기준선 1,150/1,150 일치 · 로더 842개사 1,775행/45,397,315,551,694원(보류 228행/160개사). 공개 웹 극단 신주 노출 109행 → **0행**(보류 처리).
5. **Track C 통합 무발송 E2E** (`05-CONCURRENCY-PROBE-RESULT.json`, **6/6 `allPassed=true`**, `globalThis.fetch` 호출 **0**·`zeroNetwork=true`, 모의 전송자만) — ① 동일 공시 **10동시** → 발송 성공 1·blocked 9, 모의 전송 1회, 조각 1행 `sent`, `dispatch_attempts=1`, `logical_key` 64hex·계약값 일치, `generation=0` ② 타임아웃/응답 유실 → `failed` + skip_reason "발송 결과 불명 — 운영자 확인 필요 (자동 재발송 금지)", 조각 `delivery_unknown`, 자동 재시도 3경로 **0회**, 관리자 명시 재발송(`allowRedelivery`)만 새 세대(`generation=1`)로 `sent` ③ 부적격 6유형(`C01_SHARE_CANCELLATION_OVERPARSE`·`AMOUNT_SAFE_INTEGER_OVERFLOW`·`FUTURE_EVENT_DATE`·`PENDING_REVIEW`·`EXTREME_SHARES`·`DUPLICATE_EVENT`) → 전건 `blocked` + `HOLD_NOT_ELIGIBLE` + 사유, **모의 전송 0회** ④ 청크 중단 복구(0=sent·1=failed·2=누락) → 모의 전송 2회, 이미 sent 0번 재전송 **0회** ⑤ `(logical_key, chunk_index)` 유일 제약 중복 삽입 `ON CONFLICT DO NOTHING` → 0행 ⑥ 선점 토큰 CAS(1차 claim 후 2차 null, 늦은 마감 `false`, 정토큰 마감 `true`→`sent`).
6. **제한 실가동(무발송 ON) 스위치 시험** (`06-NOSEND-CYCLE-RESULT.json`, **9/9 `passed=true`**) — `runDartCycle(..., suppressTelegram=true)`를 `chat_id` 설정 상태에서 실행: 사이클 완주 1,868ms `{found:1, sent:0, skipped:1, failed:0, deferred:0, failures:[]}`, 텔레그램 호출 **0회**, 조각 0행, 저장 공시 1행 `skipped`, `dart_events` 1행, `dart_collection_runs` success, `dart_raw_documents` 1행. 같은 공시에 `applyCapitalLedgerForDisclosure` 직접 실행 → 원장 이벤트 1건(`issuance`/`planned`, `shares_delta 1,185,000`, `amount_delta 118,500,000,000`), 오류 0.
7. **타입·빌드·회귀 테스트** (`07-TEST-RESULTS.md`) — `tsc --build` rc 0, api/admin `tsc --noEmit` 각 rc 0(오류 0), api/admin build rc 0. 회귀 **583/583 PASS, 0 FAIL** (Track A 16파일 156 · Track C 12파일 71 · dart-admin 60파일 356). 최종 편집 후 핵심 3스위트(15/2/7)·탐침·무발송·지표 재검증 재실행 전건 rc 0.
8. **한계·투명 고지 확인** — 아래 §4의 정직한 한계를 감사 판정에 반영해 주세요. 특히 **로컬 완성본(운영 적용·배포·백필 없음)**, **기존 행 `logical_key` 백필 가정 시 171그룹 / 295행 충돌**, **`setDartPublicFetchForTests` 테스트 심 사용**, **PG 18.6 덤프 → 18.7 복원**, **`R27` `DEFERRED` 유지**입니다.

---

## 1. 패키지 구성 (30파일 = 내용 29파일 + `SHA256SUMS.txt`)

| 파일 | 역할 |
|---|---|
| `01-AUDIT-REQUEST.md` | 이 판정 요청서(제어 파일, 게시 스테이징에서 신규 추가) |
| `00-CASE-MANIFEST.json` | 기계 판독 매니페스트(파일 목록·바이트·SHA-256·경계·한계, 게시 스테이징에서 신규 추가) |
| `00-REPORT.md` | D-03 v8.56 Track D 통합 후보 결과 보고 |
| `01-INTEGRATED-PATCH.diff` | A+C 통합 패치(23파일 +3,362/−224, `git apply --check` 통과) |
| `02-INTEGRATION-CONFLICT-RESOLUTION.md` | 통합 충돌·계약 차이·해소 내역 |
| `03-MIGRATION-DRYRUN.md` | 실 PG 18.7 마이그레이션 적용·검증·롤백·재적용 상세 |
| `04-TRACK-A-METRICS-REVALIDATION.json` | Track A 소비 지표 전/후 재검증 전수 결과(9/9) |
| `05-CONCURRENCY-PROBE-RESULT.json` | Track C 통합 무발송 E2E(동시성·멱등성·게이트) 결과(6/6) |
| `06-NOSEND-CYCLE-RESULT.json` | 무발송 ON 전체 사이클 시험 결과(9/9) |
| `07-TEST-RESULTS.md` | 타입·빌드·회귀 테스트 결과(583/583) |
| `08-ANONYMIZATION-SCAN.json` · `PASS_0_HITS` · `PASS_0_HITS.json` | 원본 산출물 익명화·민감정보 스캔 결과(`PASS_0_HITS`) |
| `09-CLEANUP.json` | 격리 PG 정지·포트 해제·작업 사본 정리·원본 무변경 증빙 |
| `logs/` (11파일) | 마이그레이션 사전/사후·롤백·재적용 원문 출력, `logical_key` 충돌 감사 JSON, 봇 설정 확인, 회귀 요약 |
| `scripts/` (4파일) | 재현용 검증 스크립트(지표 재검증·통합 탐침·무발송 사이클·논리키 충돌 감사) |
| `SHA256SUMS.txt` | 게시 폴더 내 모든 내용 파일(자기 자신 제외, **29항목**)의 SHA-256 |

> 원본 로컬 산출물 폴더(`/workspace/downloads/d03-track-d-integrated-e2e-20270101/`, 27내용파일+SHA256SUMS)는 **무변경 보존**이며, `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md` 2파일은 **게시 스테이징 사본에만** 추가하고 `SHA256SUMS.txt`는 추가 후 전체 기준으로 재생성했습니다.

### 읽는 순서 (권장)

1. 이 문서(`01-AUDIT-REQUEST.md`) → 2. `00-CASE-MANIFEST.json` → 3. `00-REPORT.md` → 4. `01-INTEGRATED-PATCH.diff` → 5. `02-INTEGRATION-CONFLICT-RESOLUTION.md` → 6. `03-MIGRATION-DRYRUN.md` → 7. `04-TRACK-A-METRICS-REVALIDATION.json` → 8. `05-CONCURRENCY-PROBE-RESULT.json` → 9. `06-NOSEND-CYCLE-RESULT.json` → 10. `07-TEST-RESULTS.md` → 11. `08-ANONYMIZATION-SCAN.json` · `09-CLEANUP.json` → 12. `logs/` · `scripts/` → 13. `SHA256SUMS.txt`

---

## 2. 검증 방법

```bash
# 게시 폴더 안에서 무결성 확인 (자기 제외 29항목, 기대: 29/29 OK)
sha256sum -c SHA256SUMS.txt
```

- 이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-track-d-integrated-e2e-20270101/<파일명>` (`main` 최신 대신 반드시 전달받은 커밋 SHA로 고정). 커밋 40-hex SHA는 `hk` 전달 메시지에 있습니다.
- 이 커밋은 새 폴더 `d03-track-d-integrated-e2e-20270101/`만 추가하는 단일 비강제 fast-forward 커밋입니다(부모 `97e931b3…` 대비 **추가만 존재, 수정 0 · 삭제 0**).
- 통합 패치 준비: `rhk103/dart` 기준선 `2d06f523…`의 클린 체크아웃에서 `git apply --check 01-INTEGRATED-PATCH.diff` → rc 0.

---

## 3. 익명화·민감정보 경계

- 산출물은 토큰·API 키·비밀번호·실명·이메일·IP·실 `chat_id`·실 `receipt_no`·실 `corp_code`·실 회사명(4자+) **0건**(원본 스캔 `08-ANONYMIZATION-SCAN.json` — 23파일 `PASS_0_HITS`)이며, 게시 직전 스테이징 전체(신규 `00-CASE-MANIFEST.json`·`01-AUDIT-REQUEST.md`·재생성 `SHA256SUMS.txt` 포함)를 같은 식별자 집합과 비밀값 패턴으로 **재스캔해 `PASS_0_HITS`(0건)**를 확인했습니다.
- 실 데이터는 전부 격리 PostgreSQL 18.7 사본(로컬 덤프 복원)에서만 다뤘고, 게시물에는 집계 수치·해시·코드·경로만 있습니다. 원본 덤프·DB 스냅샷·로컬 원본 폴더는 게시하지 않았습니다.
- `IAAS` 자료·코드·폴더는 이 커밋에 **0건**입니다(`d03_only: true`, `iaas_mixed: false`). 이 문서·매니페스트의 `IAAS` 언급은 무접촉 경계 선언과 git 부모 커밋 계보 설명뿐입니다.

---

## 4. 한계 (정직한 고지)

1. **로컬 완성본** — 운영 DB 적용·백필·배포·`rhk103/dart` 반영은 **0건**입니다. 통합 패치와 검증은 격리 사본에서 수행했습니다.
2. **기존 행 백필 충돌** — 마이그레이션은 기존 행에 `logical_key`를 채우지 않습니다(적용 시점 NULL, 충돌 0). 만약 기존 조각 2,762행에 부모 공시의 `logical_key`를 소급 백필한다고 가정하면 `(logical_key, chunk_index, generation=0)` 유일 제약에서 **171그룹 / 295여분행(그룹당 최대 19행)** 충돌이 실측됩니다. 마이그레이션 주석 (a)의 세대 분리 백필 원칙이 선행돼야 하며 이번 범위는 백필하지 않습니다.
3. **테스트 심 사용** — 샌드박스 외부 네트워크 차단 때문에 무발송 사이클 시험에서 DART 공개뷰어(`node:https` 직접 소켓)는 `setDartPublicFetchForTests` **테스트 심**으로, DART OpenAPI·시세 소스는 `fetch` 목으로 차단·계수했습니다(실네트워크 0). `NODE_ENV=test`에서 사이클이 생략하는 자본 원장 반영 호출은 같은 함수(`applyCapitalLedgerForDisclosure`)를 저장 공시에 직접 실행해 확인했습니다. 운영 `NODE_ENV`로의 완전한 사이클 실가동은 외부 DART·시세 응답이 필요한 별도 단계입니다.
4. **PG 18.6 → 18.7** — 덤프는 PostgreSQL **18.6** 원본을 **18.7**(Debian 18.7-1.pgdg13+5, 로컬 sysroot)로 복원했습니다(마이너 버전 차이). PGlite가 아닙니다.
5. **R27 유지** — 전송-정리 공통 잠금(`R27`)은 Track C 설계대로 **`DEFERRED`** 유지(이번 통합에서 변경 없음).
6. **게이트 전수 평가** — 통합 게이트를 전 공시에 평가하면 **243/17,702행**이 보류 사유를 갖습니다(`HOLD_EXTREME_VALUE` 149 · `HOLD_ANOMALY_DATE` 94). 소급 격리는 하지 않으며 앞으로 자동 경로가 새로 집는 행부터 적용됩니다.
7. **스냅샷 기준** — 덤프 기준일 2027-01-01 스냅샷이며 DART 원문 추가 조회는 하지 않았습니다. 회귀 스위트는 스키마 픽스처 DB(`dart_clean`)에서 실행했습니다(운영 덤프 사본에서 기존 `public-sort` 등 검색 총수 고정 기대 테스트가 실패하는 픽스처 격리 문제 때문이며 패치 무관).
8. **승인 아님** — `approval_issued: false`, `operationalCutoverReady: false`. 이 패키지는 외부 독립 감사 판정 요청 자료이며 어떤 기술 승인·제품 반영·운영 전환 권한도 부여하지 않습니다.
9. **공개 저장소 고지** — `rhk103/DART-`는 public 저장소이며 이 폴더는 인터넷 누구나 열람할 수 있고 Git 이력에 영구 보존됩니다.

---

## 5. 회신 형식

기존처럼 상세한 기술 감사 보고서 본문(표·근거·수치·판정 근거 포함)을 생략 없이 전부 작성해 주시고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여 주세요. 권장 스키마: `D03-TRACK-D-REPLY-V1` — `package` (`d03-track-d-integrated-e2e-20270101`), `auditor`, `verdict` [`PASS` | `CONDITIONAL` | `FAIL` | `BLOCK`], `findings[]` [`id`·`severity`·`summary`·`recommendation`], `integration_review`, `migration_review`, `track_a_review`, `track_c_e2e_review`, `nosend_cycle_review`, `test_review`, `limitation_review`, `approval_issued: false`, `issued_at_utc`.
