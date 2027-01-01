# 🔬 D-03 로컬 운영 DB 덤프 실데이터 감사 · R17-G 드라이런 보고서 (익명화·집계본)

- **작성**: 2027-01-01 (Asia/Seoul) · **원본 작성 시각**: 2027-01-01 13:45 KST · **게시용 익명화·집계본**
- **원칙**: 로컬 격리 전용 샌드박스 · 운영 DB 접촉 0 · 텔레그램 발송 0 · 제품 저장소(`rhk103/dart`) 무수정 · `IAAS` 무접촉 · 외부 게시는 본 익명화·집계본에 한정
- **대상 덤프**: 운영 DB 읽기 전용 덤프 사본 1건(82,195,053 B · sha256 `01268e67e414a4f2c791703940503ed1f43879d03bd3ed4e75e6f65564e89c4a`) — **원본 덤프 파일·raw 추출 JSON·로컬 전용 원본 폴더는 게시물에 포함하지 않았다** (`pg_restore` 입력으로만 사용)
- **익명화 방침**: 회사명 → `CORP_*` 라벨(또는 일반 서술), `corp_code`·접수번호(`receipt_no`)·DB 행 ID → 라벨(`ROW_*`·`RECEIPT_*`) 또는 미기재. 정확한 집계 수치·비율·심각도·유형·패턴·분포는 보존.
- **결론 요약**
  1. 복원 성공: PG **18.7** 격리 클러스터, `pg_restore` rc 0(20.2초), public **54테이블**, metadata 대조 **11/11 정확 일치**.
  2. **실데이터 오염 확인**: ① `[기재정정] 주식소각결정` 파싱 오류로 주식수가 발행주식총수의 **최대 18.8만 배**로 부풀려진 4건(C-01), ② 미래 날짜 **`ROW_B1 (2032-10-21)`** 1건 및 그로 인한 기준선 오염(C-02), ③ 주식수 이상치 29건(C-03) 등 **고위험 3계열 34행**. 208건 floor>전환가 등은 이미 `pending_review`로 자동 보류 상태.
  3. **타 금융 모듈·공시 유형 분포** 및 잔여 리스크 매트릭스 작성(§4).
  4. **R17-G 드라이런**: 복원 DB에서 꺼낸 실 `extracted` JSON **23,582건**에 R16-G(기준) vs R17-G 후보(`d98fa61f`) `assessFinancialConsistency`를 무발송·비파괴 실행 → **판정·경고·분모·금액·searchSteps 변경 0**, 317건은 **신규 증거 필드 8개만 추가**. 상세는 `03-DRYRUN-DIFF-SUMMARY-ANON.md/.json`.

---

## 1. 복원 검증 및 경계 준수

| 항목 | 결과 |
|---|---|
| 샌드박스 PostgreSQL | PGDG **postgresql-18 `18.7-1.pgdg13+5`** (deb sha256 목록 검증) · 로컬 루프백 전용 격리 포트(외부 노출 0) · 격리 role/db `dart_audit` |
| 복원 | `/usr/bin/pg_restore 18.7 --no-owner --no-privileges --exit-on-error` **rc 0** · 20.2초 · `ANALYZE` rc 0 · 오류 로그 0B |
| 테이블/행 | public **54테이블** · metadata 스냅샷 키 **11/11 일치** (아래 표) |
| 최신 시점 | `dart_disclosures.max(report_date)=2026-12-31` · `max(created_at)::date=2026-12-31` · 최신 `dart_collection_runs` `2027-01-01 12:43:12 KST` success |
| 원본 덤프 | 읽기 전용(`pg_restore` 입력만), 무수정 · 로컬 산출물 원본 폴더 `chmod 700/600` (게시물 미포함) |
| 민감 테이블 | `dart_bot_settings`(1) · `dart_auth_codes`(118) · `dart_admin_sessions`(76)은 덤프에 존재하나 **내용 미조회·미덤프** (행 수만 `information_schema` 통계로 확인) |
| 운영 DB/텔레그램/저장소 | 운영 DB 접촉 **0** · 텔레그램 발송 **0** · 제품 저장소 무수정 · 원본 외부 게시 **0** |
| 종료 상태 | 작업 종료 후 서버 정지, 격리 포트 FREE·`postmaster.pid` 없음 확인(각 sql/exec 호출마다 start→work→stop, 최종 확인은 보고 말미) |

### 1.1 metadata vs 복원 행 수 대조 (11/11 일치)

| 테이블 | metadata | 복원 DB | 일치 |
|---|---:|---:|---|
| dart_disclosures | 17,702 | 17,702 | ✅ |
| dart_corp_code_directory | 4,034 | 4,034 | ✅ |
| company_capital_events | 32,822 | 32,822 | ✅ |
| company_bond_tranches | 3,492 | 3,492 | ✅ |
| company_equity_baselines | 1,150 | 1,150 | ✅ |
| dart_raw_documents | 1,996 | 1,996 | ✅ |
| dart_events | 47,963 | 47,963 | ✅ |
| dart_power_map_edges | 23,306 | 23,306 | ✅ |
| dart_power_map_disclosures | 5,880 | 5,880 | ✅ |
| dart_telegram_chunks | 2,762 | 2,762 | ✅ |
| company_capital_supplements | 414 | 414 | ✅ |

전체 상위 테이블(54개): `dart_power_map_full_corp_code_directory` 120,076 · `dart_events` 47,963 · `company_capital_events` 32,822 · `dart_power_map_edges` 23,306 · `dart_disclosures` 17,702 · `dart_collection_runs` 9,913 · `dart_power_map_disclosures` 5,880 · `dart_power_map_backfill_state` 5,612 · `dart_gemini_usage` 5,256 · `dart_company_name_history` 4,676 · `dart_corp_code_directory` 4,034 · `company_bond_tranches` 3,492 · `dart_power_map_merges` 3,004 · `stg_tranches` 2,824 · `dart_telegram_chunks` 2,762 · `dart_raw_documents` 1,996 · `dart_disclosure_issues` 1,297 · `company_equity_baselines` 1,150 · `dart_recovery_queue` 497 · `company_capital_supplements` 414 · 백업/스냅샷 테이블 16개.

---

## 2. 실데이터 오염·이상치 전수 집계

전수 집계는 `02-CONTAMINATION-SUMMARY-ANON.json`에 기계 판독용으로 수록. 심각도: **high**(금융 수치 신뢰 훼손) · **medium**(보류/중복 등 실무 영향) · **info**(설계상 정상 또는 경미). 대표 사례는 익명 라벨(`ROW_*`, `CORP_*`, `RECEIPT_*`)로만 표기했다.

| ID | 분류 | 건수 | 비율(분모) | 심각도 | 대표 유형(익명화) | 권고 |
|---|---|---:|---:|---|---|---|
| **C-01** | `[기재정정] 주식소각결정` 파싱 오류(정정전 컬럼·금액/주식수 혼합) | **4** | 0.012%(32,822 자본이벤트) · 공시 4/17,702 | **high** | `ROW_A1`~`ROW_A4` · 4개사 `CORP_A1`~`CORP_A4`. 정정후 소각주식수 대신 정정전 금액/셀 혼합이 추출되어 주식수가 발행주식총수의 **최대 188,386배**(사례별 3,947배 등)로 부풀려짐 | 파서 정정후 컬럼 선택·셀 병합 금지, 4건 재추출, 영향 기준선 재계산, 회귀시험 |
| **C-02** | **미래 날짜 자본이벤트 `ROW_B1` (`rcept_dt=effective_date=2032-10-21`)** | **1** | 0.003%(32,822) | **high** | `CORP_B1` 반기보고서 기반 주식발행. `shares_delta=2,172`, 기준선 delta와 일치. 23↔32 연도 전위 추정 | 원문 확인 후 `2023-10-21` 교정 또는 제외, 기준선 재계산, 날짜 가드 추가 (§3) |
| **C-03** | `shares_delta > 1e9` (전건 기준선 발행주식 총수의 2배 초과) | **29** | 0.088%(32,822) | **high** | `CORP_C1` `ROW_C1` 기준선 대비 **최대 244.9배** · `CORP_C2` `ROW_C2` `newShares == amount_delta`(금액-주식수 동일값) · 기타 다수 수백만~수억 배 이상치 | 원문 대조·재추출, 기준선 대비 상한 가드 |
| C-04 | tranches `floor_price > current_conversion_price` | 208 | 5.956%(3,492) | medium | 전건 `pending_review` · `ROW_D1`·`ROW_D2` 등 floor 자릿수 이상(최대 2.55×10^15원 수준) | 보류건 원문 대조·정정 규칙 |
| C-05 | tranches 만기<발행일 1 · 발행일 2053년 1 · 잔존>발행 36 | 38 | 1.088%(3,492) | medium | `ROW_E1`(만기일이 발행일보다 이른, 대규모 발행, `pending_review`) · `ROW_E2`(발행일 2053-02-28, `verified`, `active`) | 발행일/만기일 순서·연도 가드, 원문 대조 |
| C-06 | 만기일 = 발행일 + 정확히 30년 | 162 | 4.639%(3,492) | medium | 2050년 이후 160건, 원천 extracted에도 205x년 존재(134/137) | CB 30년 만기는 비정상 → 원문 만기일 재확인 |
| C-07 | tranche 식별키 `(corp_code,bond_kind,round_no)` 중복 | 47그룹/초과 49행 | 1.403%(3,492) | medium | `active` 12그룹 동일 키 복수 active(예: 1개사 CB 3건) | 회차 식별키·병합 정책 검토 |
| C-08 | 동일 접수번호 **텔레그램 중복 발송 4건** | 4 | 0.199%(2,013 sent) | medium | `RECEIPT_D1`~`RECEIPT_D4` 각각 sent 이벤트 2회 + 서로 다른 메시지 ID 2개(`MSG_D*1`·`MSG_D*2`, 간격 8~90초): 4건 | 발송 멱등키 보강, 중복 발송 원인 조사 |
| C-09 | 고아 `dart_telegram_chunks`(존재하지 않는 disclosure_id) | 540 | 19.551%(2,762) | low | 전부 sent(478)+daily_digest sent(49)+resolved(11)+disclosure sent(2), **PENDING/대기 0** | 정리 이력 보존 여부 확인 |
| C-10 | 공시 메타 결측: market_cap NULL 5,323 · impact_level 공백 2,024 · parser_version 공백 16,457 | 5,323 | 30.070%(17,702) | info | 결측은 오염 아님 | 소비 측 결측 표기 유지 |
| C-11 | `status='skipped'`인데 `sent_at` 존재 | 37 | 0.209%(17,702) | info | 전부 2026-09-14 초기 수집분, 그중 1건 telegram_message_id 존재 | 상태 전이 이력 문서화 |
| C-12 | `sent_at < created_at` | 949 | 5.361%(17,702) | info | 전부 0.3초 이내(최대 0.29초) — 동일 처리 흐름 내 기록 순서 | 무해 |
| C-13 | periodic_report `rcept_dt < 1990` 32 · 향후 예정일 51(자기주식 취득/처분 2027-01~2030-03) · 2027년 발행예정 tranches 37 | 32 | 0.097%(32,822) | info | 주기보고서 자본변동은 rcept_dt=효력일 설계 · 향후 일정은 정상 예정일 | 정상(단 C-02 예외) |
| C-14 | `company_equity_baselines` pending_review 3 | 3 | 0.261%(1,150) | medium | C-01 영향 1개사(과대 음수 변동으로 현재주식수 음수) · 자기주식 음수 2개사(`CORP_F1`·`CORP_F2`) | 보류 유지, C-01 영향 기준선은 C-01 교정 후 재계산 |
| C-15 | tranches 결측: issue 208 · maturity 212 · issued 181 · initial_cp 347 · current_cp 74 · floor 1,530 · potential 69 · outstanding 66 | 212 | 6.071%(3,492) | info | active 중 issue 172·maturity 189 누락 | "확정 부재"와 구분 표기 |
| C-16 | by-design 참조 공백(오염 아님): periodic_report 자본이벤트 17,147 · supplement 346(보충자료엔 존재) · **실질 고아 0** | 17,147 | 52.242%(32,822) | info | power_map 공시 2,571(주주 1,846·임원 725)·엣지 2,307·raw 594(viewer/zip)·supplements 364·tranches receipt 445·events receipt 36,188·events receipt NULL 254 | 출처 분리 설계 — 교차참조 예외 목록화 |
| C-17 | 음수 델타(취소 -shares 519 · -amount 936 · -treasury 646) · amount>1e12 40 · amount>1e14 0 | 519 | 1.581%(32,822) | info | 부호 규약상 정상(취소·처분·상환) | C-01/C-03 제외 후 사용 |

**깨끗함 확인(중복·결측 0)**: `dart_disclosures` receipt_no 중복 **0**, `company_capital_events` (receipt_no,event_type,tranche_key) 중복 **0**, `dart_power_map_disclosures`/`company_capital_supplements` receipt 중복 **0**, `company_equity_baselines` corp_code 중복 **0**, 공시 `corp_code` NULL **0** · `report_date` NULL **0** · `extracted` 빈 객체 **0** · 제목 공백 **0** · 미래 report_date **0**, corp_code 8자리·receipt_no 14자리 형식 위반 **0**.

---

## 3. `ROW_B1 (2032-10-21)` 상세 원인 조사

### 3.1 해당 행 익명화 필드

| 컬럼 | 값(식별자 제외) |
|---|---|
| id / corp_code | `ROW_B1` / `CORP_B1` |
| receipt_no | `RECEIPT_A` (2026-08-14 접수 · 반기보고서) |
| rcept_dt / effective_date | **2032-10-21 / 2032-10-21** |
| event_type / status | `issuance` / `settled` |
| tranche_key | `PR:2032-10-21:보통주:유상증자(제3자배정)` |
| shares_delta / amount_delta | **2,172** / NULL |
| detail | `form=유상증자(제3자배정)`, `source=periodic_report`, `listing=periodic_report_capital_changes`, `faceValue=1000`, `stockKind=보통주`, `instrument=share`, `mergedRows=1`, `reportLabel=반기보고서`, `baseReceiptNo=RECEIPT_A`, `effectiveDate=2032-10-21` · 주변 행과 단가(`unitPrice`) 동일 |
| created_at / applied_at | 2026-11-26 18:54:32.616457+09 / **2027-01-01 04:12:53.69545+09** (최근 capital ledger 배치 재적용) |

### 3.2 원인 판단 (근거)

1. **같은 baseReceiptNo(`RECEIPT_A`) 54행 중 유일한 미래 날짜**: 나머지 53행은 2016-03-14 ~ 2026-04-30. `dart_disclosures`/`company_capital_supplements`/`dart_raw_documents`/`dart_events`/`dart_disclosure_issues`/override 어디에도 이 접수번호 없음(주기보고서는 주 공시 테이블에 저장되지 않는 설계).
2. **id 배열상 위치가 사건 시점을 지목**: `ROW_B0`(2023-10-21, 우선주, 7,304주) → `ROW_B1`(2032-10-21, 보통주, 2,172주) → `ROW_B2`(2023-10-28, 우선주, 8,519주). 원 보고서 표의 행 순서가 날짜순이므로 **2023-10-21**이 자연스러운 자리.
3. **숫자 전위(23↔32)**: 주변 행과 마찬가지로 `unitPrice` 동일(2022-12-17~2023-12-30 구간 동일 단가), `reportLabel=반기보고서`, `faceValue=1000` — 연도만 `2023`→`2032`로 뒤바뀐 형태. 원문 반기보고서 표 기재 오타 또는 파서 날짜 추출 오류(둘 중 하나)로 판단되며, 로컬 덤프에 원문 raw 문서가 없어 **원문 직접 대조는 미완(가설 단계)**.
4. 같은 접수번호 54행 중 `2032년`은 이 1행뿐이며, 전체 `company_capital_events`에서 `rcept_dt > 2027-01-01`인 행도 이 1행뿐. `rcept_dt`가 접수번호 날짜(2026-08-14)보다 1년 이상 늦은 행도 전체 32,822건 중 **1건**(=`ROW_B1`).

### 3.3 이미 발생한 하류 영향

- `company_equity_baselines` `CORP_B1` (base_date 2026-06-30): `delta_issued_shares=+2,172`(정확히 `ROW_B1`의 `shares_delta`), `current_issued_shares = total_issued_shares + 2,172`(기준선 대비 **+0.017%**), `verification_status=verified`.
  → 원 사건이 실제 2023-10-21이라면 2026-06-30 기준선 발행주식총수에 이미 반영되어 있으므로, **미래 날짜 행을 기준일 이후 변동으로 한 번 더 더한 이중 계상**(+2,172주, +0.017%)이다. 또한 기준선이 `verified`로 확정되어 있어 자동 보정 없이 잔존한다.
- 기타 하류(텔레그램 발송 등) 영향은 확인되지 않음(이 접수번호 관련 이벤트·발송 0).

### 3.4 권고

1. DART 원문(`RECEIPT_A` 반기보고서 자본금 변동 표)에서 날짜가 `2023-10-21`인지 `2032-10-21`인지 확인.
2. 확인 후 `company_capital_events` `ROW_B1`의 `rcept_dt`·`effective_date`·`detail.effectiveDate`·`tranche_key`를 2023-10-21 기준으로 교정(원문에 실제 2032 표기면 제외·격리 대상). 교정 후 `CORP_B1` 기준선 delta·current 재계산.
3. periodic_report 자본변동 파서에 **`effectiveDate ≤ 접수일(receipt_no 앞 8자리)` 및 `effectiveDate ≤ 오늘` 가드**(예외는 명시적 보류 상태로) 추가.

---

## 4. 타 금융 모듈 · 공시 유형 분포 및 잔여 리스크 매트릭스

### 4.1 공시 유형 분포 (`dart_disclosures` 17,702)

| category | 건수 | category_code | 건수 |
|---|---:|---|---:|
| 전환사채 | 6,753 | cb | 6,753 |
| 유상증자 | 6,374 | equity | 6,374 |
| 기타 공시 | 2,257 | other | 3,230 |
| 기타 자금조달 | 529 | bw | 492 |
| 신주인수권부사채 | 492 | eb | 346 |
| 교환사채 | 346 | conversion | 308 |
| 전환청구 | 308 | borrowing | 175 |
| 합병 | 211 | rcps | 22 |
| 차입금 | 175 | listing | 2 |
| 증권발행실적 | 123 | | |
| 주식 소각 | 79 · 상환전환우선주 22 · 주식병합 10 · 감자 7 · 임원·이사 5 · 소송/분쟁 4 · 자금조달 3 · 추가상장 2 · 증권신고서 1 · 권리락 1 | | |

- 상태: `skipped` 15,672(88.5%) · `sent` 2,013(11.4%) · `quarantined` 17(0.1%). sent_at 존재 2,050건(상태 불일치 37은 C-11).
- 영향도: caution 5,969 · urgent 5,008 · normal 3,832 · **공백 2,024** · pending 869.
- 파서 버전: 공백 16,457(93.0%, 레거시) · `2026-12-09.1` 891 · `2026-12-07.3` 354.
- **격리(quarantined) 17건**: 유상증자·증권발행실적 등 · 전환가액 조정 · 자기전환사채 취득 · 전환사채 매수선택권 지정 · `[기재정정] 전환사채권발행결정` 등 — 자동 확정 보류 상태(안전).

### 4.2 자본 원장(`company_capital_events` 32,822) · 사채 트랜치(`company_bond_tranches` 3,492) · 기준선(`company_equity_baselines` 1,150)

- 이벤트 유형/상태: `issuance` settled 17,203 · withdrawn 7,335 · planned 4,443 / `cancellation` settled 494 · planned 25 · withdrawn 7 / `repricing` settled 452 · withdrawn 15 / `conversion_exercise` settled 312 · withdrawn 122 / `treasury_share_dispose` settled 558 · withdrawn 87 / `treasury_acquire` settled 512 · withdrawn 60 / `treasury_dispose` settled 264 / `treasury_share_acquire` settled 173 / `withdrawal` 319 / `unparsed` 200.
- 트랜치 bond_kind: **CB 2,981 · EB 250 · BW 246 · RCPS 15**.
- 트랜치 검증: **verified 2,938 · partial 217 · pending_review 336 · accepted_manual 1**. 상태: active 1,996 · matured 1,314 · redeemed 139 · planned 24 · withdrawn 19. (`active`인데 만기 경과 2건, `matured`인데 만기 미도래 0건)
- 기준선: verified 1,147 · pending_review 3. delta_issued<0 28건(감자·소각 등) · delta_treasury<0 15건. floating = total − treasury 불일치 **0**.
- 공시 품질 이슈(`dart_disclosure_issues` 1,297): hold **171**(bond_share_mismatch 74 · funds_sum_mismatch 56 · recipient_sum_mismatch 18 · invariant:floor_above_price 10 · dilution_inconsistent 10 · funds_tranche_above_issue 2 · funds_tranche_total_mismatch 1) · info **1,126**(source_mismatch 717 · bond_share_mismatch 171 · invariant:partial_document 162 · recipient_sum_mismatch 52 · invariant:unmapped_form 23 · funds_sum_mismatch 1).

### 4.3 운영·기타 모듈

- `dart_collection_runs` 9,913: success 6,117(61.7%) · **실패 계열 3,796(38.3%)** — api_error 1,446 · failed 937 · rate_limited 861 · empty 552. 최신 run `2027-01-01 12:43:12 KST` success.
- `dart_events` 47,963: collection excluded 36,408 · skipped 7,462 · sent 2,012 · failed 1,032 · admin_reprocess_success(regenerated 336+145 sent) · admin_reprocess_failure 307 · capital_ledger_batch ok 140·warning 111 · gemini_usage_persistence_failure 1.
- `dart_power_map_*`: disclosures 5,880(공시 원장과 별도로 주주 보유 1,846+임원·이사 725 포함) · edges 23,306 · merges 3,004 · entity exclusions 125 · overrides 12. 전용 테이블에서 추가 오염 이상치 없음(참조 공백은 설계상).
- `dart_raw_documents` 1,996: disclosures에 없는 594건은 전부 viewer(275)/zip(319) — 주기보고서 원문 보관분.
- `dart_telegram_chunks` 2,762: 고아 540(C-09) 외 중복 발송 4건(C-08).

### 4.4 잔여 리스크 매트릭스 (모듈 × 오염 경로 × 통제 상태)

| 모듈 / 소비 영역 | 오염 경로 | 관련 ID | 현재 통제 | 잔여 리스크 | 우선순위 |
|---|---|---|---|---|---|
| 주식수·희석률·기준선(equity baseline) | 소각주식수 과대 파싱(C-01), 미래 날짜 이중 계상(C-02), 전환권행사 주식수 1e9 초과(C-03) | C-01·C-02·C-03 | C-01 영향 기준선 1개사는 `pending_review`로 차단, C-02 영향 기준선 1개사(`CORP_B1`)는 `verified`로 **이미 반영** | **높음** — `CORP_B1` 기준선 오염 확정, C-01 영향 기준선·이상치 29건 원문 재확인 필요 | P0 |
| D-03 제품 금융 계산(정합성 평가) | 위 데이터가 `assessFinancialConsistency` 입력(extracted)으로 유입 시 경고·판정 왜곡 가능 | — | R17-G 드라이런 결과 판정 변경 0(실데이터 23,582건) | 낮음(드라이런 기준) — 원천 데이터 교정 전까지는 CONFLICT/UNVERIFIED 경고 다수 유지 | P1 |
| CB/EB/BW 트랜치 원장 | floor>전환가 208(C-04), 만기<발행·2053년·잔존>발행 38(C-05), 30년 만기 패턴 162(C-06), 중복 47그룹(C-07), 결측 212(C-15) | C-04~07·C-15 | floor>전환가 208·`ROW_E1`은 `pending_review` | **중간** — `ROW_E2`(2053년 발행, `verified`·`active`)는 확정 상태로 존재 | P1 |
| 텔레그램 알림 | 동일 공시 중복 발송 4건(C-08) | C-08 | 없음(사용자 체감 중복 알림 이미 발생) | 중간 — 멱등성 보강 필요 | P2 |
| 수집/이벤트/감사 로그 | 고아 chunk 540(C-09), 수집 실패율 38.3% | C-09 | 대기 상태 고아 0 | 낮음 | P3 |
| 전환사채/유상증자 공시 파싱 | 격리 17건 외 hold 171건, status/sent_at 불일치 37 | C-11·§4.2 | quarantined 17건·hold 171건 표시 | 낮음~중간 | P2 |
| 세력지도(power map) | 전용 출처 분리, 오염 이상치 미발견 | — | — | 낮음 | P3 |

---

## 5. R17-G 드라이런 (요약 · 상세는 `03-DRYRUN-DIFF-SUMMARY-ANON.md`)

- **구성**: 제품 HEAD `2d06f523` archive + `cumulative-r16-from-head.patch` → R16-G tree `64f14524…` + `r17a-from-r16g.patch`(sha `925283e6…`) → **후보 tree `d98fa61f623b9381c7f5689dc76ec7eb84b0a403`** 일치 확인. `shared.ts` sha `2cd67bce…`(후보) / `035d7bab…`(기준), `app.ts` `a56e5518…` / `cc4791aa…`.
- **실행**: 두 트리의 `shared.ts`를 esbuild 번들 → 복원 DB에서 읽어 보관한 실 `extracted` JSON 23,582건(`dart_disclosures` 17,702 + `dart_power_map_disclosures` 5,880)에 `assessFinancialConsistency` 적용, 베이스라인 vs 후보의 정규화 JSON 전수 비교.
- **결과**: **23,582/23,582 평가 · changed 317건(1.344%) · state 변경 0 · warning 코드 변경 0 · 분모·금액 변경 0 · 기존 필드 값 변경 0 · 입력 변형 0**.
  - 상태 분포(양측 동일): CONSISTENT 13,695 · MISSING_DENOMINATOR 9,552 · CONFLICT 315 · UNVERIFIED_SCOPE 20. 경고 526개/335레코드(코드·건수 양측 동일).
  - 차이는 **신규 증거·계측 필드 8종 추가뿐**(arithmeticExclusionDispositions, unprovenArithmeticExclusionCount, minimumExactnessBasis, selectedAmountSetEntryCount, sameAmountCandidateProbeCount, candidateKeyCanonicalizationEntryCount, maximumBestUpdateCount, maximumBestUpdateCopiedEntryCount).
  - 317건 전부 `feasibleMinStatus=EXACT` · `minimumExactnessBasis=NO_ARITHMETIC_EXCLUSION` · `unprovenArithmeticExclusionCount=0` · `searchSteps` 합 317(양측 동일).
- **드라이런 범위 한계**: `app.ts`의 413(payload 512KB) 처리 변경은 데이터 입력이 없는 HTTP 전송 계층이라 이번 데이터 드라이런에서 미실행(R17-A F16-14 시험으로 검증된 범위). 텔레그램·DB 쓰기 경로는 일절 호출하지 않음.
- **판단**: 실데이터 기준 R17-G 후보는 **기존 계산·판정을 바꾸지 않는다(behavior-preserving)**. 원천 데이터 오염(C-01~C-03)은 별개 원인이며 R17-G 적용으로 해소되지 않음 → 데이터 교정 과제로 분리 필요.

---

## 6. 익명화·집계 게시 경계 (필수 고지)

- 이 문서는 로컬 전용 원본 감사 산출물을 **완전 익명화·집계본**으로 재작성한 게시본이다. **원본 실데이터·raw 추출 JSON·덤프 파일·DB 스냅샷·로컬 전용 `chmod 700` 원본 폴더는 포함하지 않았다**.
- 게시본에서 제거한 것: 개별 회사명(모두 `CORP_*` 라벨/일반 서술), `corp_code`, `rcept_no`/접수번호, DB 행 ID, 텔레그램 메시지 ID, 회사 단위의 세부 금액·주식수·종목코드, 내부 호스트명·루프백 주소. 설정값·토큰·키·이메일·VM IP·실명은 수집·기재 자체를 하지 않았다(`dart_bot_settings`, `dart_auth_codes`, `dart_admin_sessions` 등 민감 테이블 내용 미조회·미덤프).
- 보존한 것: 정확한 집계 수치·비율·심각도·유형·패턴(`23↔32` 연도 전위 추정 등)·타 모듈 분포·R17-G 드라이런 23,582건 결과·신규 8필드 목록.
- 스캔 결과는 `04-ANONYMIZATION-SCAN.json`에 기록했으며 판정은 **`PASS_0_HITS`**이다. 원본 덤프·복원 클러스터는 로컬 전용으로만 유지한다.

---

## 7. 방법론·산출물

- 복원/조회: 로컬 격리 PG 18.7 샌드박스(호출마다 start→work→stop) · 조사 SQL `q_*.sql`.
- 드라이런: `dryrun.mjs` · `analyze.mjs` · esbuild 번들 `bundle_r16g.mjs`(sha `649c2ce3…`) / `bundle_r17g.mjs`(sha `993dd2d4…`).
- 게시 산출물(본 폴더): `00-AUDIT-REQUEST.md` · `01-ANONYMIZED-REAL-DATA-AUDIT-REPORT.md` · `02-CONTAMINATION-SUMMARY-ANON.json` · `03-DRYRUN-DIFF-SUMMARY-ANON.md` · `03-DRYRUN-DIFF-SUMMARY-ANON.json` · `04-ANONYMIZATION-SCAN.json` · `SHA256SUMS.txt`(자기 제외).
- 작업 후 임시 클러스터·스냅샷 정리, 격리 포트 FREE 확인.
