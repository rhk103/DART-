# 00 — D-03 v8.53 후속: 오염 기여도·트랜치·중복발송 로컬 분석 요약 (hk 보고용)

- **작성**: 2027-01-01 (KST) · **성격**: 로컬 전용 분석 패키지(`LOCAL_ONLY`, 외부 게시 0)
- **입력**: `/workspace/downloads/d03-prod-db-readonly-dump-20270101/dart-prod-readonly-20270101.dump` (82,195,053 B, sha256 `01268e67e414a4f2c791703940503ed1f43879d03bd3ed4e75e6f65564e89c4a`) → 격리 PG **18.7**, 로컬 루프백 포트 55488, `pg_restore --no-owner --no-privileges --exit-on-error` rc 0, 주요 행 수 11/11 일치 확인(disclosures 17,702 · capital_events 32,822 · tranches 3,492 · baselines 1,150 · events 47,963 · chunks 2,762 등)
- **기준 문서**: `dart-v853-realdata-audit-reply-20270101.txt`(sha256 `5ef958d2…`, 감사 `EXT-D03-REALDATA-001` `v8.53-REALDATA-AUDIT`), 사용자 승인 `#183273`
- **안전 경계(전부 준수)**: 운영 DB 접촉 **0** · 외부 텔레그램 발송 **0** · `/workspace/dart` 무수정(HEAD `2d06f523…` 읽기 전용) · `rhk103/DART-` 게시 0 · IAAS 무접촉 · 데이터 수정 0
- **익명화**: 모든 산출물은 `회사명·corp_code·접수번호·DB 행 ID·메시지 ID 0건`(익명 라벨만) · 민감정보/익명화 스캔 **`PASS_0_HITS`**(`06-ANONYMIZATION-SCAN.json`) · `SHA256SUMS.txt` 자기 제외, `sha256sum -c` 전건 OK

---

## 1. 한눈 결론

| 질문 | 답 |
|---|---|
| **C-01~C-03 (고위험 34행) 중 현재 기준선에 실제로 기여하는 행** | **1행** — C-02(2032-10-21, +2,172주)만 verified 기준선에 실제 기여 중 |
| C-01 4행의 기준선 기여 | **0행** — 2개사는 기준선 자체 없음, 1행은 status=`planned`, 1행은 기준선이 음수 가드로 `pending_review` 보류(delta 0). 단 **텔레그램 발송 3/4건 본문에 과대 주식수가 그대로 렌더됨** |
| C-03 29행의 기준선 기여 | **0행** — 전건 effective_date ≤ 기준선(base_date)로 이미 기준선 이전(`after_baseline=false`), applied_at=false. 24행은 settled 주기보고서 이력(차단막은 `effective_date > base_date` 술어 하나) |
| C-04~C-07 중 **실제 소비 가능한 active·verified** 위험 | **C-05의 2053년 발행 1행**(잔존 8억 원·전환가능주식수 1.6백만주)이 유일한 `active+verified` 소비 노출. C-06(30년 만기)은 패턴(별도로 active+verified 126행이 소비 질의에 포함 — 오류 확정 아님) |
| **보류(`pending_review`)인데도 소비되는 행(보류 우회)** | **C-04 103행**(소비 질의 포함, 기간필터 후 98행·13,113.8억 원) · **C-05c 23행**(4,253.4억 원) · C-06 3행. 소비자 코드가 `verification_status`를 필터하지 않음 |
| C-07 중복 47그룹(96행) | 21그룹이 소비 질의에 2행씩 노출(전부 verified 8그룹, pending 포함 8그룹) — 그룹 내 합산 시 최대 **4,214.5억 원 과대**. 3필드 동일키 강제 병합 금지(경제적 동일성 확인 필요) |
| **C-08 중복 발송 4건 근본 원인** | 겹친 수집 실행 2개가 **비원자적 존재 확인 → 발송**을 동시에 통과한 TOCTOU 경합. 관리자 재발송·재시도 아님(이벤트 0건). 현 HEAD는 원자적 선점을 추가했으나 **잔여 경합 창 5가지**(RW-1~5) 존재 |
| C-08 탐지가 놓친 인접 중복 | **3건** — `sent` 이벤트는 1회지만 같은 `(접수, chunk_index)` `sent` 청크가 2개(00시대 청크 재시도 배달 + 15:40경 재수집 배달) |
| 산출물 | 01~05 + 본 요약 + 스캔 기록 + SHA256SUMS (아래 §5) |

---

## 2. C-01~C-03 — 기준선·파생값 실제 기여(상세는 `01-CAPITAL-CONTRIBUTION-MATRIX-ANON.json`)

기여 규칙은 제품 코드 `recomputeCorpCurrent`(capital-ledger-store.ts)의 SQL과 동일하게 판정했다: `status='settled' AND event_type∈적용7종 AND (shares_delta 또는 treasury_shares_delta 존재) AND COALESCE(effective_date,rcept_dt) > baseline.base_date`. 이 규칙으로 계산한 delta가 verified 기준선 1,147개의 `delta_issued_shares`·`delta_treasury_shares`·`current_issued_shares`와 **1,147/1,147 정확히 일치**함을 확인했다(규칙 정합성 검증). 비고: 저장된 `applied_at` 표시는 10행(9개사)이 오래돼 현재 규칙과 불일치하나 delta 산식에는 쓰이지 않는 감사 스탬프다.

### 2.1 C-01 (4행) — 기여 0, 텔레그램 노출 3
| 라벨 | 상태 | 기준선 기여 | 사유 |
|---|---|---|---|
| C01-ROW-1 | settled | 0 (보류) | 규칙상 기여 대상이나 기준선이 음수 발행주식수 가드로 **`pending_review`** 보류 → delta 0·current=total |
| C01-ROW-2 | **planned** | 0 | status가 settled 아님(과대 shares_delta −13.7조 주 — planned라서 미반영). 기준선 verified·delta 0 |
| C01-ROW-3 | settled | 0 | 기준선 행 없음(회사에 `company_equity_baselines` 부재) |
| C01-ROW-4 | settled | 0 | 기준선 행 없음 |

- 파생값: verified 기준선 오염 **0**. C01-ROW-1의 기준선은 보류 상태로 current=total 유지.
- 노출: 공시 4건 중 **3건 `sent`**(텔레그램), 그 3건 모두 **메시지 본문(`message_html`)에 과대 주식수(원문 숫자)가 포함**되어 있음(로컬 대조 boolean 확인). 공개 포털 피드는 소각 제목·카테고리 제외 규칙으로 비노출. 원문 대조는 2/4건만 완료된 상태(이전 자료).

### 2.2 C-02 (1행, 2032-10-21) — 기여 1 (유일)
- 이벤트: 반기보고서 자본변동 표 기반 `issuance/settled`, `shares_delta=+2,172`, 반기보고서 54행 중 유일한 미래 날짜 행.
- 기준선(`verified`, base_date 2026-06-30): `delta_issued_shares=+2,172`(이 행과 정확히 일치), `current_issued_shares = total + 2,172`, `applied_at` 2027-01-01 04:12 KST(최근 배치 재적용).
- 시나리오(DB 미수정, 산술 비교):
  - A(현재): delta +2,172, 기준선 총수 대비 **+0.0168%**.
  - B(미래 settled 사건 보류) / C(원문이 2023-10-21이라면 기준선 이전 → ALREADY_IN_BASELINE): 둘 다 **+2,172 제거(−0.0168%)**로 동일.
  - 파생: 이 회사 active tranche 2건의 전환가능주식수 합 1,986,321주 / current issued 비율 **15.4023%**(A) ↔ **15.4049%**(B/C) — 차이 **0.0026%p**.
- 노출: 공개 포털·텔레그램 경로 0건(접수번호 관련 disclosures·events·chunks·issues·recovery 0). **관리자 자본원장(admin API/UI)만** 기준선 current/delta를 표시 → 제한 실가동(공개)에는 미노출, 전체 실가동에서 노출.
- 원문 미확인: 2023↔2032 전위 가설은 유지(날짜 임의 수정 금지).

### 2.3 C-03 (29행) — 기여 0, 공개 상세 노출 5
- 구성: 주기보고서 settled 24(전환권행사 16·제3자배정 유상증자 6·신주인수권 1·기타 1) + 공시 withdrawn 3 + 공시 planned 2. 6개사·10개 접수.
- 전건 기준선 존재(verified), 전건 `after_baseline=false` → **기여 0**, applied_at=false. 29행 중 1개사만 기준선 delta(1,394,010주, 총수의 7.92%)가 0이 아닌데 이는 **C-03 행이 아닌 다른 사건들**에서 나온 값이다.
- 반사실: base_date 컷오프가 없으면 settled 24행 합 **59,605,845,284주**가 더해진다 — 현재 차단막은 날짜 술어 하나뿐.
- 노출: 주기보고서 24행은 공시 파이프라인 밖(접수번호 미존재, 설계상 정상). 공시 기반 5행은 전부 `skipped`(텔레그램 미발송)지만 **공개 피드 제외 규칙에 걸리지 않아** 공개 상세에서 `extracted.newShares`·`dilutionRate`(821%~3,138%)가 보일 수 있는 상태다.

### 2.4 부속(감사 요청 항목)
- **C-14** 기준선 `pending_review` 3건: 전부 delta 0·current=total 보류 유지(C-01 때문 1건, 자기주식 처분 델타 음수 2건). 기준선은 관리자 경로에만 소비.
- **C-17** 음수 델타: 부호 규약상 정상. 기준선에 실제 반영되는 음수 shares 33행·treasury 23행(저장 applied 32·19). `amount>1e12` 40행, `>1e14` 0행.
- **unparsed 200**: 전부 `settled`이나 event_type=`unparsed`(적용7종 밖), shares_delta 전건 NULL(amount_delta 25행) → 기여 **0**, applied_at 0.

---

## 3. C-04~C-07 — 트랜치 실제 소비 가능 vs 격리(상세는 `02-TRANCHE-RISK-MATRIX-ANON.json`)

소비 질의 재현(2027-01-01 기준): `(outstanding_amount IS NULL OR >0) AND status NOT IN (matured, redeemed, withdrawn)` + `maturity_date >= today` (service.ts `loadLedgerBondTranchesWithState`) — **`verification_status` 미필터**. 공개 웹 `overhangFromLedger`/`outstandingRowsOf`도 pending 미필터(내부 사유만 숨김), 텔레그램은 pending 표시를 붙이되 목록·합계에 포함.

| 계열 | 총계 | active·verified(소비 가능) | active·partial | **active·pending(보류인데 소비 질의 포함)** | 비활성 이력(matured 등) | 노출 금액 |
|---|---:|---:|---:|---:|---:|---:|
| **C-04** floor>price | 208 (전건 pending) | 0 | 0 | **104** (질의 103, 기간필터 후 98) | 104 | 13,113.8억 원(98행) / 질의 13,217.0억 |
| **C-05a** 만기<발행 | 1 | 0 | 0 | 0 | 1(matured pending) | — |
| **C-05b** 발행일 2053 | 1 | **1** (active verified) | 0 | 0 | 0 | 8억 원·전환가능 1,600,000주 |
| **C-05c** 잔존>발행 | 36 | 0 | 0 | **23** | 13 | 4,253.4억 원 |
| **C-06** 정확히 30년 만기 | 162 | **126** (패턴, 오류 아님) | 22 | 3 | 10 | verified 74,008.7억·5.68억주 (전체 노출 118,432억) |
| **C-07** 동일키 중복 | 47그룹/96행 | **21그룹이 2행씩 노출**: 전부 verified 8·pending 포함 8·partial계열 5 | | | | 합산 시 **4,214.5억 원 과대** |

- **실제 소비 가능한(active·verified) 위험의 핵심**: **C-05b 2053년 발행 1행**(P0 상향 대상 — 그대로 공개·텔레그램에 노출). C-04는 active·verified 0이지만 **보류 우회 소비**가 103행 확인됨(감사 §8.2 "누출 1건이라도 확인되면 P0 상향" 조건에 해당).
- C-04 부가: floor 3행이 1e15 초과(최대 floor/price 비 **1e12배**), 소스 공시 상태 sent 47·skipped 121·quarantined 1·공시행 없음 39. C-05a 1행(자릿수 이상 발행 2.918조)은 matured·pending으로 소비 질의 제외.
- C-06은 **패턴**(30년 계약이 실재 가능) — 일괄 오류 처리 금지. 원천 증거: primary 79·outstandingBonds 53·periodic_report 30.

---

## 4. C-08 — 텔레그램 중복 발송 원인과 최소 수정 권고(상세는 `04-SEND-IDEMPOTENCY-AUDIT-ANON.md`)

### 4.1 4건 관측(익명)
| 라벨 | 발송 간격 | 겹친 실행 | 형태 |
|---|---:|---|---|
| C08-A | 87.3초 | scheduled(실패) ↔ github-action(성공) | ① 발송 후 insert 실패(유령 메시지) |
| C08-B | 20.4초 | realtime-poll(실패) ↔ github-action(성공) | ① 발송 후 insert 실패 |
| C08-C | 6.9초 | realtime-poll ↔ realtime-poll | ② 기존 행 동시 처리(두 청크 같은 disclosure_id) |
| C08-D | 30.2초 | realtime-poll ↔ realtime-poll | ② 동일 구조 |

- 4건 모두 같은 접수·같은 `chunk_index=0/1`·서로 다른 메시지 ID·관리자 재발송 이벤트 0·발송 사이 실패/재시도 이벤트 0 → **동일 논리 청크 이중 배달(동시 수집 경합)**.
- **목적지 동일성은 미입증**: 청크 테이블에 `chat_id` 컬럼이 없고 `message_type` 레거시는 NULL, 메시지 ID가 몇 달 떨어진 다른 접수에서 재등장(68행). v8.53 EXT-RD-03의 "동일 목적지·알림 종류 신원" 지적은 이 스키마에서 여전히 미충족.

### 4.2 근본 원인
- **RCA-1**: "이미 발송됐는가" **비원자적 확인**과 외부 발송 사이에 잠금·유일 제약·원자적 선점이 없음 → 겹친 실행 수만큼 발송. 11-04는 발송 후 insert 구조여서 2차 발송자의 insert 충돌이 `failed`로 남았고, 11-25는 기존 행을 두 실행이 함께 처리.
- **RCA-2**: 논리 알림 멱등키 부재 — `receipt_no` 유일 제약(공시 행 단위) 하나뿐, 청크 유일 제약·`destination`·`generation` 컬럼 없음.

### 4.3 현 HEAD(`2d06f523`) 잔여 경합 창 (코드 수정 없음, 권고만)
- **RW-1(높음)** `storeDisclosureForDispatch`: 기존 행 상태를 읽은 뒤 **조건 없는 update**로 `status='queued'`·`dispatch_attempts=0` 기록 → 다른 주자의 `sending` 선점을 되돌려 둘 다 발송 가능.
- **RW-2(높음)** `telegram.ts callTelegram`: `sendMessage`를 **모호한 오류에도 최대 3회 자동 재시도** → 응답 유실 시 중복. 모호한 실패는 `DELIVERY_UNKNOWN`으로 자동 재시도 금지 필요.
- **RW-3(중간~높음)** `retryTelegramChunk`: `disclosure_id`가 NULL인 실패 청크가 재시도 성공하면 공시 행을 `sent`로 못 닫아 다음 수집이 재발송 → **인접 중복 3건**의 실제 형태.
- **RW-4(중간)** 청크 유일 제약·`destination`·`generation` 부재(같은 공시·같은 청크 `sent` 행 2개 실제 존재, 관리자 재발송 접수 60건도 세대 구분 불가).
- **RW-5(중간)** 최종 `markDisclosureSent`/마감 update가 `WHERE id`만 — 상태 CAS 없음.

### 4.4 최소 수정 권고(브리프: 코드 수정 ❌ → 권고안만)
1. **논리 알림 신원**(접수+목적지+종류+세대)과 청크 `(logical_key, chunk_index)` 유일 제약, `destination`·`generation` 컬럼 추가(세대는 명시 재발송·정정에서만 증가).
2. **선점 CAS 보존**: 재저장 update에 `WHERE status=읽은값` 조건, `sending/sent`를 `queued`로 되돌리지 않기, 시도 예산 초기화는 명시 재발송에서만; 모든 마감을 `WHERE id AND status='sending' AND dispatch_attempts=$n`으로.
3. **전송 결과 3분류**: 확정 성공/확정 미전송(429·4xx만 재시도)/**불명(DELIVERY_UNKNOWN, 자동 재발송 금지)**.
4. **청크 재시도 성공 → 청크의 `receipt_no`로 공시 행도 찾아 CAS 마감**.
5. 가능하면 겹침 실행 사전 배타(동일 접수 advisory lock·실행 중복 방지).
6. 합격 기준은 감사 §9.3 필수 반례 10종(동시 처리 1회 발송·발송 직전 종료·성공 후 기록 전 종료·응답 유실·스케줄러 겹침·관리자 재처리·다중 채팅·정상 분할·정정 알림·격리 시험 외부 발송 0).

### 4.5 부속: C-09~C-12·재처리
- **C-09** 고아 청크 540: 전부 sent/daily_digest sent/resolved, failed·pending **0** (즉시 위험 없음, 이력 보존).
- **C-11** skipped+sent_at 37(전부 2026-09-14, 1건 메시지 ID), **C-12** sent_at<created_at 949(최대 0.266초, 무해).
- **인접 중복 3건**: 12-05 00시대 실패 실행의 청크 재시도(`attempts=2`)가 `sent`를 만들었고 15:40 `scheduled`가 같은 3건을 재수집·재발송 — `sent` 이벤트 1회라 C-08 규칙은 놓침. **발송 안전 게이트(G7) 검증 표본에 포함 필요.**
- 관리자 재처리: `admin_reprocess_success sent` 145건(54접수 반복) — 의도된 재발송 계열이나 세대 표시가 없어 자동 중복과 구분 불가(세대 컬럼 도입 근거).

---

## 5. 드라이런 범위 보충(상세는 `03-DRYRUN-SCOPE-ADDENDUM-ANON.json`)

- **재구성·재현**: `/workspace/dart` HEAD `2d06f523` archive + `cumulative-r16-from-head.patch` → tree `64f14524…`(shared.ts `035d7bab…`), + `r17a-from-r16g.patch`(`925283e6…`) → tree `d98fa61f…`(shared.ts `2cd67bce…`) **트리 해시 정확 일치 확인**. 두 트리의 `assessFinancialConsistency`로 실 `extracted` 23,582건을 다시 실행 → **이전 보고와 동일 결과 재현**: changed 317(disclosures 300 + power_map 17), state/warning/분모/금액 변경 0, 신규 필드 8종만 추가, 오류 0, 입력 변형 0.
- **범위**: 23,582는 **비교 레코드 수**(17,702+5,880)이지 고유 공시 수가 아님 — 접수번호 합집합 **20,273**(교집합 3,309, disclosures만 14,393, power_map만 2,571).
- **EXT-RD-05 안전정수 2건**: 최소값 증명 **이후**의 투자자금액 합계 **상한(최대) 비교 단계**(shared.ts L4199-4201→L4262)에서 나온 경고. 두 건 모두 `UNVERIFIED_SCOPE`, `fundingComparison=UNKNOWN`, `feasibleMaximumStatus=UNCONFIRMED(UNSAFE_INTEGER_SUM)`, `feasibleMinProof=EXACT/NO_ARITHMETIC_EXCLUSION/searchSteps=1`, `ownershipAmountSummary.units=0` — **확정 금액·비율 출력 0**, 반올림·절삭 없음. 투자자 행 금액에 2^53-1 초과 정수(1건 20자리, 1건 3개 비안전정수)가 원인이며 기준·후보 상태 동일.
- **EXACT 317**: `searchSteps` 히스토그램 **전부 1단계(317/317)** — 합계 317뿐 아니라 각 1단계임을 확인. 경고 조합 = `TOTAL_INVESTMENT_EXCEEDS_FUNDING` 315 + `UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT` 2. 새 필드 카운터: selectedAmountSet 0·sameAmountCandidateProbe 0·candidateKeyCanonicalization 0·maximumBestUpdateCount 1·copied 0 → **복잡 위험 분기는 실데이터에서 미실행**.
- **`arithDisp {}` 의미**: 경고 객체의 5개 사유 카운터는 전부 **관측된 0**; 이전 요약의 `{}`는 0값 생략 집계 때문 → `0`(관측·0) / `NOT_APPLICABLE` / `NOT_OBSERVED` / `UNKNOWN` 구분 표기 권고.
- **분모 결측 9,552 적용성 분리**(9,491 고유 접수):
  - 적용(수취인 행 존재, 분모 없음): **3,835행**(disclosures 903 + power_map 2,932 / 고유 3,797)
  - 검토 필요(조달 관련 필드 있으나 금액 없음): **877행**(전부 disclosures)
  - 비적용(비교 입력 없음): **4,837행**(disclosures 2,000 + power_map 2,840)
  - (표 간 교차로 고유 접수 합 9,511 vs 9,491 — 20접수 중복)
- **미실행 경로**: ① `app.ts` **413 핸들러**(R17-A 추가, L196-206, `entity.too.large`/status 413 → `413 {code:PAYLOAD_TOO_LARGE}`) — HTTP 계층이라 데이터 드라이런 미실행(이전 보고는 F16-14 합성 시험이 커버한다고 기재, 이번 작업에서 그 시험은 재실행하지 않음) ② DB 쓰기 경로 ③ 텔레그램 발송 ④ API/UI 종단 ⑤ 원문 추출 정확성·기준선·트랜치 소비 정확성. **드라이런은 저장된 extracted 비교만 입증**한다.

---

## 6. 실가동 노출 경로 교차 요약(상세는 `05-COHORT-CROSSWALK-ANON.json`)

- 정의: **제한 실가동** = 공개 포털(P1 상세·P2 원장 기반 과잉 합산) 허용 범위 노출 + 텔레그램(P3)은 초기 금지/별도 명시 승인, 관리자 원장(P4)·세력지도(P6)는 전체 실가동 범위. **전체 실가동** = 전체 경로.
- 제한 실가동에서 즉시 노출(YES): **C-03**(공개 상세 5건), **C-04**(보류 우회 103행), **C-05**(2053 1행·잔존초과 23행), **C-06**(패턴 151행), **C-07**(이중 합산 21그룹). 조건부(CONDITIONAL): C-01·C-08·C-11(텔레그램 허용 시). 비노출: C-02(관리자 전용), C-09·C-12·C-14·C-16·C-17(제한 실가동 기준).
- 전체 실가동에서 차단 필요: C-01·C-02·C-03·C-04·C-05·C-06(패턴 확인)·C-07·C-08·C-14.
- **UNMAPPED**: 이전 33 코호트 / P0 사백오십칠 행 데이터셋이 이번 작업 입력에 없어 신원 매핑은 만들지 않고 `UNMAPPED`로 남김(추측 매핑 금지).

---

## 7. 우선순위 권고 (hk 결정용)

1. **P0 — C-02**: 미래 settled 사건의 기준선 기여를 막는 적격성 가드(보류 상태·근거 보존), 원문 날짜 확인(DART 원문 조회는 별도 승인). 2032→2023 임의 수정 금지.
2. **P0 — 보류 우회 소비 차단**: 공개 웹 `overhangFromLedger`/`outstandingRowsOf`와 텔레그램 원장 블록이 `pending_review` 행을 합계에서 빼거나 격리하도록 소비 계약 통일(C-04 103행·C-05c 23행·C-06 3행이 현재 누출).
3. **P0 — C-05b 2053년 active·verified 1행**: 소비 차단 또는 원문 확인 후 상태 교정.
4. **P0 — C-08/인접 3건**: 발송 멱등성(논리 신원·원자적 선점 보존·`DELIVERY_UNKNOWN`·청크-공시 마감 연계) — 실제 텔레그램 발송 재개 전 필수(G7·EXT-RD-03).
5. **P1 — C-07 중복 21그룹**: 경제적 동일성 확인(그룹별 원문 대조), 과잉 합산 4,214.5억 원 해소. 강제 병합 금지.
6. **P1 — C-01/C-03 파서 구조 교정**: 정정 전/후·주식수/금액/단위 축 분리, C-03은 주기보고서 자본변동 경로 24건 우선. 공개 상세에 남은 C-03 5건의 `newShares`/`dilutionRate` 표시는 즉시 점검 대상.
7. **P2** — C-09·C-10~C-13·C-15~C-17 및 문서·메타 항목은 비차단 백로그.

---

## 8. 산출물

| 파일 | 내용 |
|---|---|
| `00-EXECUTIVE-SUMMARY-FOR-HK.md` | 본 요약 |
| `01-CAPITAL-CONTRIBUTION-MATRIX-ANON.json` | C-01·C-02·C-03 행별 기준선 기여·사유·파생 영향·노출 + 규칙 검증 + C-14·C-17·unparsed 부속 |
| `02-TRANCHE-RISK-MATRIX-ANON.json` | C-04~C-07 상태×검증 교차표, 소비 질의 필터 재현, 소비 가능 vs 보류(누출) 분류, C-07 그룹별 라벨 분류 |
| `03-DRYRUN-SCOPE-ADDENDUM-ANON.json` | 23,582건 범위·고유 접수 20,273, EXT-RD-05 안전정수 2건·EXACT 317 분포·arithDisp 의미·분모 결측 9,552 적용성·미실행 경로 |
| `04-SEND-IDEMPOTENCY-AUDIT-ANON.md` | C-08 4건 관측·신원 판정·RCA·현 HEAD 잔여 경합 5·최소 수정 권고·반례·C-09~12·인접 3건 |
| `05-COHORT-CROSSWALK-ANON.json` | C-01~C-17 × 노출 경로(제한 실가동 vs 전체) 교차 매트릭스·근거 수치·사전 모집단 UNMAPPED |
| `06-ANONYMIZATION-SCAN.json` | 익명화·민감정보 스캔 규칙·결과(`PASS_0_HITS`)·파일 지문 |
| `SHA256SUMS.txt` | 위 파일 지문(자기 제외) |

**방법·재현 메타**: 로컬 스크립트 경로 `/workspace/.tmp/d03v853/`(pg.sh·q.sh·build_01~05.py·dryrun2.mjs·missing_analysis2.mjs·counters.mjs·scan_new.py, 작업 후 삭제) · R16/R17 트리·패치·번들·스크립트 sha256은 `03` 및 `06`에 수록 · 작업 후 격리 PG 정지(`PG 55488 FREE`)·임시 클러스터 삭제.

**남은 한계(재명시)**
- DART 원문 추가 조회는 하지 않음(승인 범위 밖) — C-01/C-02/C-03/C-04~07의 원문 대조는 미완이며 모든 판정은 저장 DB 상태 기준.
- 2026-11·25 당시 소스코드(현 저장소 이력은 12-13 이후)와 청크 목적지·알림 종류(컬럼 부재)는 DB만으로 확정 불가.
- `06-ISOLATED-E2E-AND-RECOVERY.md`(감사 §21 요청 6번)는 이번 브리프 범위 밖이라 작성하지 않음.
