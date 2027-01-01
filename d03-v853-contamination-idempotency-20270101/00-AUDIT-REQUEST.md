# `D-03` 오염 기여도·트랜치 위험·`C-08` 중복발송 방지 익명화 분석본 — `v8.53-REALDATA-AUDIT` 후속 회신 자료

- **패키지 폴더:** `d03-v853-contamination-idempotency-20270101/` · **저장소:** `rhk103/DART-` (`main`, public)
- **대상 감사:** `v8.53-REALDATA-AUDIT` (`EXT-D03-REALDATA-001`)의 `requested_next_evidence` 후속 — ① 오염 기여도(`C-01`~`C-03`) ② 트랜치 소비 위험(`C-04`~`C-07`) ③ `C-08` 중복 발송 멱등성 ④ 드라이런 범위 보충 ⑤ 코호트×실가동 노출 교차
- **직전 D-03 게시 커밋 (`parent_d03_commit`) = 이 게시 커밋의 git 부모:** `e1f9b67585cd742716b1637e4e705fe9a0e98be1` (`d03-r17-c01-semantic-path-closure-20270101/`, 31파일)
- **직전 실데이터 익명화 집계 게시:** `d03-realdata-audit-dryrun-anonymized-20270101/` (커밋 `6ecb24cf3f9eee855046ef908633795e78d31b46`, `v8.51-GO-LIVE-AUDIT` 후속)
- **성격:** 로컬 격리 PostgreSQL 18.7 샌드박스에서 로컬 전용 읽기 전용 덤프로 수행한 분석의 **완전 익명화·집계본**입니다. 운영 DB 접촉 0 · 외부 텔레그램 발송 0 · 제품 저장소(`rhk103/dart`) 무수정(HEAD `2d06f523…` 읽기 전용) · `IAAS` 무접촉(`d03_only: true`, `iaas_mixed: false`) · 승인 발급 아님(`approval_issued: false`, `operationalCutoverReady: false`).
- **작성:** 2027-01-01 (Asia/Seoul)

---

## 0. 요청 사항

> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동에 가장 빠른 최소 경로로 판정·권고해 주세요."

이 익명화·집계본에 대해 아래를 독립 검토·판정해 주세요.

1. **`1월 3~5일` 일정 재추정 (최우선 요청)** — `v8.53`이 예고한 "다음 오염 기여도·트랜치 위험 분석 결과"가 이 패키지(`01`·`02`·`04`)입니다. 이 실측을 반영해 실가동 가능 시점을 **`1/3~5` 재추정 창**에서 다시 산정해 주세요. 함께 주실 것: ① **1/15 제한 실가동** 가능 여부와 전제조건 ② **1/25 전체 실가동** 가능 여부 ③ 남은 **BLOCKER/MAJOR** 목록과 각각의 최소 해소 경로(실가동에 가장 빠른 최소 경로) ④ 재추정 날짜가 당겨지거나 밀리는지를 가르는 **결정적 변수**.
2. **오염 기여도(`01-CAPITAL-CONTRIBUTION-MATRIX-ANON.json`)** — `C-01`(4행)·`C-02`(1행, 미래 날짜 2032-10-21)·`C-03`(29행) 중 현재 `verified` 기준선에 **실제로 기여하는 행은 `C-02` 1행뿐**(+2,172주, 기준선 총수 대비 +0.0168%)이라는 판정과, `C-01`의 텔레그램 3/4건 실발송(과대 주식수가 메시지 본문에 렌더링)·`C-03`의 공개 상세 5행 노출 가능성(추출 `newShares`·`dilutionRate` 821%~3,138%)을 검토해 주세요. `C-02` 날짜는 임의 수정하지 않았으며 원문 미대조(가설 단계)입니다.
3. **트랜치 위험·보류 우회(`02-TRANCHE-RISK-MATRIX-ANON.json`)** — 소비 질의(`loadLedgerBondTranchesWithState`)와 공개 웹 `overhangFromLedger`/`outstandingRowsOf`, 텔레그램 원장 블록이 **`verification_status`를 필터하지 않아** `pending_review` 행이 소비·합산되는 것을 실측했습니다: `C-04` **103행**(기간 필터 후 98행, 잔존 **13,113.8억 원**; 질의 기준 103행·13,217.0억 원) · `C-05c` 23행(4,253.4억 원) · `C-06` 3행. 실제 `active`·`verified` 소비 가능 항목은 **`C-05b` 2053년 발행 1행**(잔존 8억 원·전환가능 1,600,000주)뿐입니다. `C-07`은 47그룹/96행 중 **21그룹이 2행씩 노출**되어 원시 합산 시 최대 **4,214.5억 원 과대**입니다. 감사 §8.2의 "누출 1건이라도 확인되면 P0 상향" 조건에 해당하는지, 우선순위(즉시 차단 대상)를 판정해 주세요.
4. **`C-08` 중복 발송 멱등성(`04-SEND-IDEMPOTENCY-AUDIT-ANON.md`)** — ① 중복 발송 4건은 모두 겹친 수집 실행 2개가 **비원자적 존재 확인 → 발송**을 동시 통과한 `TOCTOU` 경합이며(간격 6.9~87.3초, 관리자 재처리·재시도 이벤트 0), ② `C-08` 탐지 규칙이 놓친 **인접 이중 배달 3건**(청크 재시도 + 같은 날 재수집)이 추가 발견되었고, ③ 현 HEAD(`2d06f523`)에 **잔여 경합 창 5가지**(`RW-1`~`RW-5`)가 남아 있습니다. ④ 최소 구조 수정 권고 6항(논리 알림 신원·유일 제약·선점 CAS 보존·전송 결과 3분류 `DELIVERY_UNKNOWN`·청크-공시 마감 연계·겹침 사전 배타)과 감사 §9.3 필수 반례 10종의 합격 기준이 발송 재개 전 충분한지 판정해 주세요. 청크 테이블에 목적지(`chat_id`)·세대 컬럼이 없어 "동일 목적지·동일 알림 종류"는 저장값으로 미입증이라는 한계도 포함해 주세요.
5. **드라이런 범위 보충(`03-DRYRUN-SCOPE-ADDENDUM-ANON.json`)** — 비교 레코드 23,582건(고유 접수 20,273) 재현 결과(변경 317건은 신규 증거 필드 8종만 추가, 상태·경고 신원·분모·금액 변경 0), `EXT-RD-05` 안전정수 2건(확정 금액·비율 출력 0), `EXACT` 317건 전부 `searchSteps=1`, 분모 결측 9,552건의 적용성 분리(적용 3,835 / 검토 877 / 비적용 4,837), 미실행 경로(`app.ts` 413 핸들러·DB 쓰기·텔레그램 발송·API/UI 종단)를 검토해 주세요.
6. **실가동 노출 교차(`05-COHORT-CROSSWALK-ANON.json`)** — `C-01`~`C-17` 전건의 제한 실가동·전체 실가동 노출 매핑과, 이전 33 코호트/P0 사백오십칠 행 데이터셋의 `UNMAPPED` 처리가 타당한지 의견을 주세요.
7. **익명화·경계 확인(`06-ANONYMIZATION-SCAN.json`)** — `PASS_0_HITS`(13규칙 × 원본 6파일, 총 0건)와 제거·보존 범위를 확인해 주세요. 이 요청서(`00-AUDIT-REQUEST.md`)가 추가된 게시 스테이징 전체도 같은 규칙으로 재스캔해 0건을 확인했습니다. 독립 검토에 추가로 필요한 **비식별 집계**가 있으면 의견을 주세요(원본 덤프·raw `extracted` JSON·로컬 전용 원본 폴더는 게시하지 않았습니다).

**회신 형식:** 기존처럼 상세한 기술 감사 보고서 본문(표·근거·`C-01`~`C-17` 등 코호트 ID 인용·판정 근거 포함)을 생략 없이 전부 작성해 주시고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)를 붙여 주세요. 권장 스키마: `D03-V853-REALDATA-REPLY-V1` — `package`, `auditor`, `verdict` [PASS | CONDITIONAL | FAIL | BLOCK], `findings[]` [id·severity·summary·recommendation], `contamination_review`, `tranche_review`, `idempotency_review`, `dryrun_scope_review`, `exposure_crosswalk_review`, `schedule_resestimate` [`window`: "2027-01-03~05", `limited_live_feasible`, `full_live_feasible`, `conditions[]`, `remaining_blockers[]`], `anonymization_review`, `approval_issued: false`, `issued_at_utc`.

---

## 1. 패키지 구성 (9파일)

| 파일 | 역할 |
|---|---|
| `00-AUDIT-REQUEST.md` | 이 후속 회신 요청서(제어 파일) |
| `00-EXECUTIVE-SUMMARY-FOR-HK.md` | 내부 보고용 요약 원문 그대로 게시(개별 회사·행·접수 식별자 0건) |
| `01-CAPITAL-CONTRIBUTION-MATRIX-ANON.json` | `C-01`~`C-03` 행별 기준선 실제 기여·사유·파생 영향·노출 + 기여 규칙 검증(verified 기준선 1,147건 delta 정확 일치) + `C-14`·`C-17`·`unparsed` 부속 |
| `02-TRANCHE-RISK-MATRIX-ANON.json` | `C-04`~`C-07` 상태×검증 교차표, 소비 질의 필터 재현, 소비 가능 vs 보류(누출) 분류, `C-07` 그룹별 분류 |
| `03-DRYRUN-SCOPE-ADDENDUM-ANON.json` | 드라이런 비교 범위(23,582건·고유 접수 20,273) 정밀화, `EXT-RD-05` 안전정수 2건, `EXACT` 317건 분포, 분모 결측 9,552건 적용성, 미실행 경로 |
| `04-SEND-IDEMPOTENCY-AUDIT-ANON.md` | `C-08` 중복 발송 4건 원인(`TOCTOU`)·현 HEAD 잔여 경합 창 5·최소 수정 권고·필수 반례·인접 이중 배달 3건·`C-09`~`C-12` 부속 |
| `05-COHORT-CROSSWALK-ANON.json` | `C-01`~`C-17` × 노출 경로(제한 실가동 vs 전체 실가동) 교차 매트릭스·근거 수치·사전 모집단 `UNMAPPED` |
| `06-ANONYMIZATION-SCAN.json` | 익명화·민감정보 스캔 규칙·결과(`PASS_0_HITS`)·원본 6파일 지문 |
| `SHA256SUMS.txt` | 위 8파일의 SHA-256(자기 자신 제외, 비순환) |

### 읽는 순서 (권장)

1. 이 문서(`00-AUDIT-REQUEST.md`) → 2. `00-EXECUTIVE-SUMMARY-FOR-HK.md` → 3. `01-CAPITAL-CONTRIBUTION-MATRIX-ANON.json` → 4. `02-TRANCHE-RISK-MATRIX-ANON.json` → 5. `04-SEND-IDEMPOTENCY-AUDIT-ANON.md` → 6. `03-DRYRUN-SCOPE-ADDENDUM-ANON.json` → 7. `05-COHORT-CROSSWALK-ANON.json` → 8. `06-ANONYMIZATION-SCAN.json` → 9. `SHA256SUMS.txt`

---

## 2. 핵심 수치 요약 (2027-01-01, 로컬 격리 분석)

**입력·기준선:** 로컬 전용 읽기 전용 덤프(82,195,053 B, sha256 `01268e67…`)를 격리 PostgreSQL 18.7 샌드박스(로컬 루프백)에 복원(`pg_restore --no-owner --no-privileges --exit-on-error` rc 0, public 54테이블·주요 행 수 11/11 일치): `disclosures` 17,702 · `capital_events` 32,822 · `tranches` 3,492 · `baselines` 1,150 · `events` 47,963 · `chunks` 2,762 등. 기여 판정 규칙은 제품 `recomputeCorpCurrent` 규칙을 그대로 재현했고, 규칙 delta가 `verified` 기준선 **1,147/1,147**의 delta·현재 발행주식수와 정확히 일치했습니다.

### 2.1 `C-01`~`C-03` 기준선 실제 기여 (`01`)

| 코호트 | 행 | 현재 `verified` 기준선 실제 기여 | 요지 |
|---|---:|---:|---|
| **`C-01`** | 4 | **0** | 2개사 기준선 없음, 1행 `planned`(과대 −13.7조주, 미반영), 1행은 기준선 음수 가드로 `pending_review` 보류(delta 0). 단 **텔레그램 3/4건 `sent`, 그 3건 메시지 본문에 과대 주식수 렌더링**. 공개 피드는 비노출 |
| **`C-02`** | 1 (2032-10-21) | **1 (유일)** | 반기보고서 `issuance/settled`, `+2,172주`; verified 기준선(2026-06-30) `delta=+2,172`, 총수 대비 **+0.0168%**. active tranche 전환가능주식수 비율 15.4023%→15.4049%(Δ0.0026%p). 외부 기록 0건, **관리자 자본원장만** 노출. 날짜 미수정 |
| **`C-03`** | 29 | **0** | 전건 기준선 존재·전건 `effective ≤ base_date` → 기여 0. 차단막은 `effective_date > base_date` 술어 하나(없으면 settled 24행 합 59,605,845,284주). 공시 기반 5행은 텔레그램 `skipped`지만 **공개 상세에서 `extracted.newShares`·`dilutionRate`(821%~3,138%) 노출 가능**; 주기보고서 24행은 공시 파이프라인 밖(설계상 정상) |
| 부속 `C-14` | 3 | 0 (보류) | `pending_review` 3건 전부 delta 0·current=total 유지 |
| 부속 `C-17`·`unparsed` | - | 0 | 음수 델타는 부호 규약상 정상(기준선 반영 shares 33·treasury 23); `unparsed` 200건은 적용 7종 밖·shares_delta NULL → 기여 0 |

### 2.2 `C-04`~`C-07` 트랜치 소비 가능 vs 보류 (`02`)

| 계열 | 총계 | active·verified(소비 가능) | active·pending(보류인데 소비 질의 포함) | 노출 |
|---|---:|---:|---:|---:|
| **`C-04`** floor>price | 208 (전건 pending) | 0 | **104** (질의 노출 103, 기간필터 후 98) | **13,113.8억 원**(98행) / 질의 기준 13,217.0억 원 |
| **`C-05a`** 만기<발행 | 1 | 0 | 0 | matured·pending으로 질의 제외 |
| **`C-05b`** 발행일 2053 | 1 | **1** | 0 | 8억 원 · 전환가능 1,600,000주 |
| **`C-05c`** 잔존>발행 | 36 | 0 | **23** | 4,253.4억 원 |
| **`C-06`** 정확히 30년 만기 | 162 | **126** (패턴, 오류 확정 아님) | 3 | verified 74,008.7억 원 · 5.68억주 (질의 노출 151: verified 126·partial 22·pending 3) |
| **`C-07`** 동일키 중복 | 47그룹/96행 | — | **21그룹이 2행씩 노출** | 원시 합산 시 최대 **4,214.5억 원** 과대 |

- **소비 질의 재현(2027-01-01 기준):** `(outstanding IS NULL OR >0) AND status NOT IN (matured, redeemed, withdrawn)` + `maturity_date >= today` — **`verification_status` 미필터**. 공개 웹 `overhangFromLedger`/`outstandingRowsOf`도 pending 미필터(사유만 숨김), 텔레그램 원장은 pending 표시만 붙이고 목록·합계에 포함.
- **중복 제거 union:** active·verified 소비 가능 **157행**, active·pending 보류인데 노출 **129행**.
- `C-04` 부가: floor 3행 > 1e15(최대 floor/price 비 1e12배). `C-06`은 30년 계약 실재 가능성이 있어 패턴으로 분류(일괄 오류 처리 금지). `C-07`은 3필드 동일키 강제 병합 금지·경제적 동일성 확인 필요.

### 2.3 `C-08` 중복 발송 원인·최소 수정 권고 (`04`)

- **관측 4건:** 모두 같은 접수·같은 `chunk_index=0/1`(동일 논리 청크)·서로 다른 메시지 ID·관리자 재처리 0·발송 사이 재시도/실패 이벤트 0. 발송 간격 **87.3 / 20.4 / 6.9 / 30.2초**. 실행 시간 겹침 4/4 확인(scheduled↔github-action, realtime-poll↔github-action, realtime-poll↔realtime-poll 2건), 양쪽 `processed` 기록 확인.
- **저장 형태 2종:** ①(2026-11-04, 2건) 발송 후 insert 실패(2차 청크 `disclosure_id=NULL`, 메시지는 이미 나감 = 유령 메시지) ②(2026-11-25, 2건) 기존 행을 두 실행이 함께 처리(두 청크 모두 같은 `disclosure_id`, 실패 이벤트 0).
- **근본 원인:** 겹친 실행 2개가 **비원자적 존재 확인 → 발송**을 동시 통과한 `TOCTOU` 경합. 논리 알림 멱등키 부재(`receipt_no` 유일 제약 하나뿐, 청크 유일 제약·`destination`·`generation` 컬럼 없음).
- **현 HEAD(`2d06f523`) 잔여 경합 창 5개:** `RW-1` 재저장 무조건 update가 다른 주자의 `sending` 선점을 `queued`로 되돌림 · `RW-2` `callTelegram`이 모호한 오류에도 `sendMessage` 최대 3회 자동 재시도(`DELIVERY_UNKNOWN` 부재) · `RW-3` `retryTelegramChunk`가 `disclosure_id=NULL` 실패 청크 재시도 성공 시 공시 행을 못 닫아 재수집 재발송(인접 3건의 실제 형태) · `RW-4` 청크 유일 제약·`destination`·`generation` 부재 · `RW-5` 최종 마감이 `WHERE id`만(상태 CAS 없음).
- **인접 이중 배달 3건:** `sent` 이벤트는 1회지만 같은 `(접수, chunk_index)` `sent` 청크가 2개(실패 실행의 청크 재시도 `attempts=2` + 같은 날 scheduled 재수집). `C-08` 탐지 규칙(동일 접수 `sent` 2회)이 놓쳤으며 발송 안전 게이트 검증 표본 포함을 권고.
- **최소 수정 권고 6항:** ① 논리 알림 신원(접수+목적지+종류+세대) + 청크 `(logical_key, chunk_index)` 유일 제약·`destination`/`generation` 컬럼 ② 선점 CAS 보존(재저장 update 상태 조건, `sending/sent` 되돌리지 않기, 예산 초기화는 명시 재발송만) ③ 전송 결과 3분류(확정 성공 / 확정 미전송만 재시도 / 불명=`DELIVERY_UNKNOWN` 자동 재발송 금지) ④ 청크 재시도 성공 시 `receipt_no`로 공시 행도 CAS 마감 ⑤ 겹침 실행 사전 배타 ⑥ 감사 §9.3 필수 반례 10종 합격 기준.
- **부속:** `C-09` 고아 청크 540(전부 sent/daily_digest/resolved, failed·pending 0) · `C-11` 37(2026-09-14, 메시지 ID 1개) · `C-12` 949(최대 0.266초) · `admin_reprocess_success sent` 145(54접수 반복, 의도된 재발송 계열이나 세대 표시 없음).

### 2.4 드라이런 범위 보충 (`03`)

- **재현:** HEAD `2d06f523` + `r16` 누적 → tree `64f14524…` + `r17a` → tree `d98fa61f…` **트리 해시 일치**, 실 `extracted` 23,582건 재실행 → 이전 보고와 동일 결과 재현(변경 317건 = 300+17, **신규 필드 8종만 추가**, 상태·경고 신원·분모·금액 변경 0, 오류 0, 입력 변형 0).
- **범위:** 23,582는 비교 레코드 수(17,702 + 5,880), 고유 접수 합집합 **20,273**(교집합 3,309, disclosures만 14,393, power_map만 2,571).
- **`EXT-RD-05` 안전정수 2건:** 최소값 증명 이후의 투자자금액 합계 상한 비교 단계에서 발생, 두 건 모두 `UNVERIFIED_SCOPE`·`fundingComparison=UNKNOWN`·`feasibleMaximumStatus=UNCONFIRMED(UNSAFE_INTEGER_SUM)`·`feasibleMinProof=EXACT/NO_ARITHMETIC_EXCLUSION/searchSteps=1`·**확정 금액·비율 출력 0**.
- **`EXACT` 317건:** `searchSteps` 전부 1단계, 경고 조합 `TOTAL_INVESTMENT_EXCEEDS_FUNDING` 315 + `UNSAFE_INTEGER` 2, 복잡 위험 분기는 실데이터 미실행.
- **분모 결측 9,552건(고유 접수 9,491):** 적용 3,835행 / 검토 필요 877행 / 비적용 4,837행.
- **미실행 경로:** `app.ts` 413 핸들러(HTTP 계층), DB 쓰기, 텔레그램 발송, API/UI 종단, 원문 추출·기준선·트랜치 소비 정확성. 드라이런은 저장된 `extracted` 비교만 입증합니다.

### 2.5 코호트×실가동 노출 교차 (`05`)

- **제한 실가동 즉시 노출(YES):** `C-03`(공개 상세 5건), `C-04`(보류 우회 103행), `C-05`(2053 1행·잔존초과 23행), `C-06`(패턴 151행), `C-07`(이중 합산 21그룹). **조건부(CONDITIONAL):** `C-01`·`C-08`·`C-11`(텔레그램 허용 시). **비노출:** `C-02`·`C-09`·`C-12`·`C-14`·`C-16`·`C-17`.
- **전체 실가동에서 차단 필요:** `C-01`·`C-02`·`C-03`·`C-04`·`C-05`·`C-06`(패턴 확인)·`C-07`·`C-08`·`C-14`.
- 이전 33 코호트 데이터셋은 입력에 없어 추측 매핑 없이 `UNMAPPED`로 기록.

---

## 3. 검증 방법

```bash
# 폴더 안에서 무결성 확인 (자기 제외 8항목, 기대: 8/8 OK)
sha256sum -c SHA256SUMS.txt
```

- 이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-v853-contamination-idempotency-20270101/<파일명>` (`main` 최신 대신 반드시 전달받은 커밋 SHA로 고정).
- 이 커밋은 새 폴더 `d03-v853-contamination-idempotency-20270101/`만 추가하는 단일 비강제 fast-forward 커밋이며, 기존 `d03-*`·`iaas-*` 등 어떤 폴더도 수정·삭제하지 않습니다.
- `06-ANONYMIZATION-SCAN.json`의 `files[]`에 원본 6파일(`00-EXECUTIVE-SUMMARY-FOR-HK.md`, `01`~`05`)의 바이트·SHA-256을, `rules[]`에 13규칙 각 hits 0을 기록했습니다. 게시 직전 추가된 `00-AUDIT-REQUEST.md`와 재생성한 `SHA256SUMS.txt`까지 포함해 **게시 스테이징 8개 내용 파일 전체**를 같은 규칙으로 재스캔해 `PASS_0_HITS`(총 0건)를 확인했습니다.

---

## 4. 익명화·경계·한계 (투명 고지)

1. **완전 익명화·집계본** — 이 패키지에는 개별 회사명, `corp_code`, `rcept_no`/접수번호, DB 행 ID, 텔레그램 메시지 ID, 종목코드, IPv4·내부 호스트명, 이메일, 토큰·키가 **0건**입니다(회사·행·접수는 `C01-ROW-1`·`C08-A` 등 익명 라벨로 치환). **원본 덤프·raw `extracted` JSON·DB 스냅샷·로컬 전용 `chmod 700` 원본 폴더는 게시하지 않았고 커밋에도 포함되지 않았습니다.** 로컬 원본 폴더는 무수정(`SHA256SUMS.txt` 7/7 OK).
2. **민감정보 미수집** — `dart_bot_settings`, `dart_auth_codes`, `dart_admin_sessions` 등 민감 테이블은 내용을 조회·덤프하지 않았습니다. 설정값·토큰·키·이메일·VM IP·실명은 수집·기재하지 않았습니다. 스캔 판정 **`PASS_0_HITS`**.
3. **D-03 전용 / `iaas_mixed: false`** — 이 패키지에 `IAAS`의 항목·수치·판정은 0건입니다. `IAAS`라는 단어는 무접촉·미혼합 경계 선언에만 쓰였습니다.
4. **원문 대조 한계** — DART 원문 추가 조회는 하지 않았습니다(승인 범위 밖). `C-01`~`C-07`의 원문 대조는 미완이며 모든 판정은 **저장 DB 상태 기준**입니다. `C-02`의 `2032-10-21`은 `23↔32` 연도 전위 가설이며 날짜를 임의 수정하지 않았습니다.
5. **소스 이력 한계** — 제품 저장소 git 이력은 2026-12-13 이후만 남아 있어 2026-11-04·11-25 당시 코드 원문은 직접 열람할 수 없었고, 당시 동작은 DB 증거(이벤트·청크·수집 실행 시각)로 재구성했습니다. 또한 청크 테이블에 `chat_id`·`generation` 컬럼이 없어 `C-08` 목적지 동일성은 저장값으로 미입증입니다.
6. **`06-ISOLATED-E2E-AND-RECOVERY.md`(감사 §21 요청 6번)** — 이번 작업 범위 밖이라 작성하지 않았습니다.
7. **승인 아님** — `approval_issued: false`, `operationalCutoverReady: false`. 이 패키지는 외부 독립 검토 의견 요청을 위한 자료이며 어떤 기술 승인·제품 반영·운영 전환 권한도 부여하지 않습니다. 운영 DB 교정·제품 반영·실제 발송은 0건입니다.
8. **공개 저장소 고지** — `rhk103/DART-`는 public 저장소이며 이 폴더는 인터넷 누구나 열람할 수 있고 Git 이력에 영구 보존됩니다. 비밀값·개인정보·원본 실데이터는 포함하지 않았습니다.

---

## 5. 참고 — 로컬 전용 산출물과의 관계

- 이 게시본은 로컬 전용 분석 산출물(`00-EXECUTIVE-SUMMARY-FOR-HK.md` ~ `06-ANONYMIZATION-SCAN.json`, `chmod 700/600`)을 **바이트 그대로** 복사해 게시하고, 이 요청서(`00-AUDIT-REQUEST.md`)만 새로 추가한 것입니다. `06-ANONYMIZATION-SCAN.json`의 파일 지문 6건과 원본 로컬 `SHA256SUMS.txt`(7/7 OK)는 그대로 유지되며, 게시 스테이징의 `SHA256SUMS.txt`는 새 요청서를 포함해 재생성했습니다.
- 집계 수치·비율·심각도·유형·패턴·필드명은 원본과 동일하며, 식별자·회사 단위 세부값은 포함하지 않았습니다. 원본 덤프·raw JSON의 SHA-256은 로컬에만 보관합니다.
