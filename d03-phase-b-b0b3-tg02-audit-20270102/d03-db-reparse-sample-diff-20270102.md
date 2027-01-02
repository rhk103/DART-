# 🔎 기존 DB 저장원문 규모 · 최근 표본 재파싱 diff — 결과 보고 (2027-01-02)

- 승인 근거: `[#187138]` — "최근 공시 표본으로 잡자. 텔레 발송은 차단하고. 저장 원문이 얼마나 되는지도 규모 확인해봐"
- 격리 사본: VM 최신 백업 `dart-20270102T025204Z-b2-precutover.sql.gz` (`80,304,005 bytes`, sha256 `d93f09ecb297ba97…`) → 로컬 127.0.0.1 임시 PostgreSQL 18.7 클러스터 복원(28초, 55테이블·공시 17,702행·원문 1,996건)
- 파서 정본: `/workspace/.tmp/d03-b23-allowlist-20270102/repo/artifacts/api-server/dist` (manifest `612053b8…`, 198파일, `parseReportDocumentHtml`)
- **운영 DB 쓰기 0 · 서비스 재기동 0 · 텔레그램 발송 0 · OpenDART/외부 호출 0**(파서 fetch 심 차단, 실호출 0회)

---
## ① 저장 원문 규모 (전수)

### 1) DB 저장 원문/파싱 입력 컬럼
| 테이블.컬럼 | 역할 | 행 수 | 비어있지 않음 | 총 용량(바이트, octet_length) | 최대 | 테이블 크기 |
|---|---|---:|---:|---:|---:|---:|
| `dart_raw_documents.body` | 원문 본문(불변 보관, document.xml 파싱 텍스트 또는 공개뷰어 HTML) | 1,996 | 1,996 | 247,017,420 | 6,703,484 | 56,606,720 B |
| `dart_raw_documents.sha256` | 원문 본문 해시(내용 식별) | 1,996 | 1,996 | 127,744 | 64 |  |
| `dart_disclosures.extracted` | 파싱·보강 결과 저장값(JSONB) — 재파싱 비교 대상 | 17,702 | 17,702 | 110,333,077 | 70,502 | 90,882,048 B |
| `dart_disclosures.message_html` | 텔레그램용 렌더 HTML(원문 아님, 파생) | 17,702 | 9,962 | 23,681,333 | 27,607 |  |
| `dart_disclosures.summary` | 요약문(파생) | 17,702 | 17,702 | 5,838,694 | 904 |  |
| `dart_disclosures.related_links` | 관련공시 링크 메타(파생) | 17,702 | 9,108 | 8,966,604 | 25,801 |  |
| `company_equity_baselines.raw_payload` | 주식총수 기준선 원시 API 응답(OpenDART 정기보고서 지분 변동) | 1,150 | 1,150 | 23,345,455 | 1,257,386 | 3,915,776 B |
| `company_capital_supplements.extracted` | 자본원장 보충 공시 추출값 | 414 | 414 | 1,591,139 | 22,637 |  |
| `company_bond_tranches.terms_detail` | 회차 약정 상세(원문 파생 JSON, 발췌) | 3,491 | 3,491 | 9,584,641 | 37,821 | 10,592,256 B |
| `dart_power_map_edges.extract_payload` | 세력지도 관계 추출 페이로드(파생) | 23,641 | 23,641 | 47,166,200 | 113,358 |  |
| `dart_power_map_disclosures.extracted` | 세력지도 공시 추출값(파생) | 5,939 | 5,939 | 12,375,410 | 113,672 |  |
| `dart_telegram_chunks.chunk_text` | 텔레그램 발송 조각 텍스트(렌더 파생, 원문 아님) | 2,762 | 2,762 | 5,281,458 | 8,372 |  |

- **원문(불변 보관)은 사실상 `dart_raw_documents.body` 하나**: 1,996문서/1,708접수번호·**247,017,420바이트(약 235.6MiB)**(gzip 압축 저장으로 테이블 크기 56.6MB). 문서당 최대 6.70MB(< 16MB 보관 상한 → 본문 누락 0건).
  - 출처: `zip` 822문서(완전 문서) · `viewer` 1,174문서(부분 문서). 둘 다 가진 접수번호 270개(886 viewer만·552 zip만).
  - `dart_raw_documents` 1,708접수번호 중 **현재 `dart_disclosures`와 매칭 1,389건**, 나머지 **319접수번호는 `dart_events`의 collection/excluded 이력에만 존재**(예: 미래에셋증권 증권발행실적보고서 — 공시 테이블에 행 없음).
- `dart_disclosures.extracted`(파싱·보강 저장값 JSONB): 17,702행 전부 존재, **110,333,077바이트**(테이블 90.9MB). `message_html` 9,962행 23.7MB, `summary` 17,702행 5.8MB, `related_links` 9,108행 9.0MB.
- 기타 원문성 보관: `company_equity_baselines.raw_payload` 1,150행 23.3MB(정기보고서 지분 API 원응답), `company_capital_supplements.extracted` 414행 1.6MB, `company_bond_tranches.terms_detail` 3,491행 9.6MB, 세력지도 `extract_payload` 23,641행 47.2MB·`extracted` 5,939행 12.4MB(모두 파생). 백업 테이블에도 구 추출값 존재(`dart_disclosures_repair_backup_20261129.extracted` 1,801행 11.1MB 등).
- 수동 보정 원장: `dart_extraction_overrides` 3행 · `dart_disclosure_extraction_corrections` 0행.

### 2) VM 파일시스템 저장 원문 (읽기 전용 확인)
| 경로 | 형식 | 파일 수 | 접수번호 | 용량 |
|---|---|---:|---:|---:|
| `/home/opc/seq8500docs/` | zip 원문 + zip형식 raw 3 | 8,354 | 8,351 | 196M (du), 파일합 187,605,609 B |
| `/home/opc/all_docs.tgz` | zip(위 seq의 부분집합, 38건 적음) | 8,316 | 8,313 | 185,848,052 B |
| `/home/opc/docs_part1.tgz` | zip(seq 부분집합) | 400 | 400 | 12,841,925 B |
| `/home/opc/tb_stage{1,2,...}_raw/` 4개 | zip | 172 | 172 (seq와 중복 0) | 49,427,294 B |
| `/opt/dart-monitor/backups/` | DB 백업 10개(sql.gz, 2026-12-25~2027-01-02) | — | — | 최신 80.3MB |
| `/home/opc/dart-backups-keep/` | DB 백업 1개(2026-12-08) | — | — | 60.0MB |

- **VM 원문 고유 접수번호 8,523건 — 전부 `dart_disclosures`에 존재**(seq 8,351 + tb 172, 중복 0). `have.txt` 8,313행·`all_rcpts.csv` 8,548행.
- **런타임 디스크 원문 캐시는 없음**: `/opt/dart-monitor`·`/var/lib` 아래 raw/doc 캐시 디렉터리 없음. 서버 `documentCache`는 메모리 전용.
- 표본 3건(20261201900876·20261202900423·20261202900631) VM zip을 SFTP 읽기로 받아 후보 파서 `parseDocumentZipWithMeta→parseReportDocumentHtml`로 파싱 성공(원문 10,680·5,694·8,878자). VM zip도 오프라인 재파싱 가능.

### 3) API 0회로 바로 재파싱 가능한 건수 vs 재다운로드 필요한 건수
| 구분 | 건수 | 비율 |
|---|---:|---:|
| 전체 공시(`dart_disclosures`) | 17,702 | 100% |
| **오프라인 재파싱 가능(API 0회)** = DB 원문 1,389 + VM zip 8,523 − 중복 151 | **9,761** | **55.1%** |
| └ DB `dart_raw_documents.body` | 1,389 | 7.8% |
| └ VM zip(DB 원문과 중복 151 제외) | 8,372 | 47.3% |
| **원문 API 재다운로드 필요** | **7,941** | **44.9%** |

**최근 구간 커버리지(실측)**
| 구간 | 공시 수 | 오프라인 가능 | 비율 | DB원문 / VM Only |
|---|---:|---:|---:|---|
| 최근 7일(2026-12-25~2026-12-31) | 234 | 234 | 100.0% | 234 / 0 |
| 최근 30일(2026-12-02~2026-12-31) | 1,209 | 1,008 | 83.4% | 990 / 18 |
| 최근 60일(2026-11-02~2026-12-31) | 1,815 | 1,590 | 87.6% | 1,011 / 579 |
| 최근 90일(2026-10-03~2026-12-31) | 2,393 | 2,153 | 90.0% | 1,030 / 1,123 |

월별(상위): 2026-12 1,238→1,035 · 2026-11 577→555 · 2026-10 629→613 · 2026-09 397→332 · 2026-08 193→119 · 2026-07 207→134 · 2026-06 246→173 · 2026-05 211→152

> 해석: **최근 7일은 100%, 최근 30일은 83.4%**를 API 없이 재파싱 가능(저장 원문이 2026-12-07 이후 재파싱/수집분 중심으로 쌓여 있기 때문). 오래된 구간(2025~2026 초·중)은 VM zip 이 일부(약 50~65%)만 커버해 44.9%가 재다운로드 필요.

---
## ② 최근 표본(990건) 재파싱 diff (`old vs new`)

- **표본**: 2026-12-02~12-31(최근 30일) 중 `dart_raw_documents.body` 보유 **990건**(원문 문서 1,003건, 64,905,013바이트). 원문 선택 zip 144(14.5%)·viewer 846(85.5%), 둘 다 있는 접수번호 13건(교체 시 zip 우선).
- **파싱 상태**: 990건 중 **성공 990 · 예외 0** · 외부 fetch 시도 0회(차단 심 0 hit) · 소요 66.8초(문서당 평균 67ms, 순수 파싱 65.4초) · attachmentOnly 0 · 400자 미만 문서 0.
- **비교 방식**: 기존 DB `extracted` vs 후보 dist `parseReportDocumentHtml(저장 원문)`의 `structured`. 날짜(한국어/점→ISO)·회차(제N회→N)·이율(%) 정규화, `conversionPrice←structured.priceAdjustment.after`·`newShares←priceAdjustment.convertibleShares` 폴백 반영. `fieldSources`로 문서 파생(viewer/xml)과 보강·파생(computed/market/inherited)을 구분.

### 핵심 결과 요약
| 지표 | 값 |
|---|---:|
| 표본 / 파싱 성공 / 예외 | 990 / 990 / **0** |
| 핵심 비교 지표(45측정값) 인스턴스 | 990×45 = 44,550 |
| 필드 완전 동일(`same`+`both_empty`) | 41,705 (93.6%) |
| **값 변경(changed)** — 양쪽 모두 값 있는데 다름 | **75건 / 64행** |
| **새로 채워짐(newly_filled)** — 저장 비어 있음→신규 값 | **171건 / 162행** |
| 저장값 있음→새 파싱 없음 — 문서 귀속(확인 필요) | 1,897건 / 715행 |
| 저장값 있음→새 파싱 없음 — 보강·파생값(재파싱 대상 아님) | 702건 |
| 핵심 필드상 전혀 변화 없는 행 | 166 / 990 |

### 필드별 변화 (변화 있는 상위, 전체 표는 JSON `fieldTable`)
| 필드 | changed | newly_filled | missing_doc | missing_enrich | same | 비고 |
|---|---:|---:|---:|---:|---:|---|
| `exactIssuanceName` | 13 | 5 | 465 | 7 | 486 | 변경 13(대개 구 저장 라벨 ↔ 새 파서 발행명칭), missing 465 중 376은 구 파서 카테고리 라벨 |
| `hasPriceDeclineRefixing` | 0 | 0 | 148 | 0 | 88 | 신 파서는 refixing.hasUpwardAdjustment로 제공(31건 회수), 117건은 원문 외 보강값 추정 |
| `refixing.hasUpwardAdjustment` | 0 | 62 | 77 | 0 | 85 | 신규 62 — 가액조정 문서 리픽싱 상향 여부 신규 산출 |
| `recipientDetails.count` | 6 | 0 | 107 | 3 | 236 | 유상증자 일부에서 대상자 수 변경(5→1, 2→4 등)·과거 보강값과 차이 |
| `subscribers.count` | 4 | 0 | 106 | 3 | 239 | 상동 |
| `recipientDetails.investmentAmountSum` | 1 | 1 | 106 | 3 | 240 |  |
| `useOfFundsItems.count` | 0 | 0 | 107 | 4 | 267 | 구 저장값 보강/상속분 추정 — 원문 확인 필요 |
| `useOfFundsItems.amountSum` | 0 | 0 | 107 | 4 | 267 |  |
| `newShares` | 3 | 81 | 21 | 4 | 353 | 신규 81 — 자기전환사채 만기전취득/매도결정에서 신주수 신규 산출; 변경 3(연도 오인 2027/2026→실제 주식수 개선) |
| `couponRate` | 0 | 0 | 105 | 3 | 119 | 구 OpenDART 구조화 API 보강 추정(fieldSources 미기록) — 회귀 단정 금지 |
| `maturityRate` | 0 | 0 | 104 | 3 | 112 | 상동 |
| `callOption.hasCallOption` | 2 | 10 | 83 | 0 | 84 | 신규 10·변경 2 — 콜옵션 문구 인식 확대 |
| `lowestAdjustmentPrice` | 0 | 2 | 75 | 2 | 72 | 신규 2 — 가액조정 최저조정가액 신규 산출 |
| `existingShares` | 7 | 0 | 70 | 628 | 285 | 변경 7(시장값 출처) · 문서귀속 missing 70 · 보강(market) missing 628 |
| `disclosedDiscountRate` | 37 | 1 | 39 | 0 | 72 | 문서 표시 할인율을 새 파서가 정확히 읽음(예: 0→-3.8, -9.9→-10.0) |
| `exchangeRate` | 0 | 0 | 51 | 0 | 1 |  |
| `conversionPeriod` | 0 | 3 | 39 | 8 | 179 | 신규 3 |
| `conversionPrice` | 1 | 0 | 24 | 6 | 252 | 변경 1건 — **회귀 의심(아래 사례)** |
| `issueRound` | 0 | 0 | 25 | 6 | 354 |  |
| `maturityDate` | 0 | 0 | 18 | 8 | 224 |  |
| `issuePrice` | 0 | 4 | 7 | 1 | 166 | 신규 4 |
| `putOption.hasPutOption` | 0 | 2 | 6 | 0 | 66 |  |
| `fundingAmount` | 0 | 0 | 6 | 4 | 369 | 저장값 있음→없음 6건 — **회귀 후보(아래 사례)** |
| `paymentDate` | 0 | 0 | 1 | 4 | 358 |  |
| `referencePrice` | 1 | 0 | 0 | 0 | 113 |  |

**값 변경(changed) 75건의 구성**: `disclosedDiscountRate` 37 · `exactIssuanceName` 13 · `existingShares` 7 · `recipientDetails.count` 6 · `subscribers.count` 4 · `newShares` 3 · `callOption.hasCallOption` 2 · `conversionPrice` 1 · `referencePrice` 1 · `recipientDetails.investmentAmountSum` 1.

**새로 채워짐(newly_filled) 171건의 구성**: `newShares` 81 · `refixing.hasUpwardAdjustment` 62 · `callOption.hasCallOption` 10 · `exactIssuanceName` 5 · `issuePrice` 4 · `conversionPeriod` 3 · `lowestAdjustmentPrice` 2 · `putOption.hasPutOption` 2 · `disclosedDiscountRate` 1 · `recipientDetails.investmentAmountSum` 1.

**저장값 있음→없음(missing_doc 1,897) 해석 주의**: 대부분 (i) 구 파서의 카테고리 라벨(`exactIssuanceName` 465 중 376), (ii) 구 OpenDART 구조화 API/시세/상속 등 **문서 외 보강값**(couponRate·maturityRate·existingShares(market 628)·만기전취득 문서의 기존 사채 조건 등), (iii) 구 파서가 해석하던 합성 필드 차이. 실제 문서 파생 회귀 후보는 **fundingAmount 6건 등**으로 좁혀진다(아래).

### 보류(HOLD) 전환
- **공시행 발송 적격성(`evaluateDisclosureRowEligibility`)**: 전 989 ELIGIBLE / 1 HOLD_EXTREME_VALUE(`제일엠앤에스 20261224000549`) → 재파싱 병합 후 **동일, 전환 0건**.
- **회차 원장 판정(`applyTrancheEligibility`, today=2027-01-02)**: 기준 population **2,003행/842사 = 적격 1,755 · 보류 248** — B-0확정 기준과 정확히 일치(HOLD_PENDING_REVIEW 181·HOLD_ANOMALY_DATE 34·HOLD_ECONOMIC_IDENTITY 32·HOLD_EXTREME_VALUE 1; 경제신원 판정 SINGLE 1,961·SAME_OBLIGATION 22·UNRESOLVED 20·DISTINCT_OBLIGATION 0).
- **표본 연결 회차**: 212접수번호·375행 — 적격 314 · HOLD_PENDING_REVIEW 36 · HOLD_ANOMALY_DATE 24 · **HOLD_ECONOMIC_IDENTITY 1**; 경제신원 SINGLE 373·UNRESOLVED 2. (적격 미상환 7조 2,213억 / 보류 1조 252억)
- **재파싱 시뮬레이션(공식 `mergeExtractedField`+`extractLedgerRecords`)**: 회차 초안 390접수번호(전·후 동일), 회차 키 추가/삭제 0, 회차 필드 변화 **28건 전부 `potentialShares` null→값**(최대 4,538,577주 < 극단임계 10억주), issuedAmount·issueDate 변화 0, 사건 초안 797건 변화 0 → **HOLD_ECONOMIC_IDENTITY/DISTINCT_OBLIGATION 판정 전환 0건**.

---
## ③ 대표 변화 사례 (before → after)

| # | 기업·접수번호 | 문서 | 필드 | before → after | 성격·이유 |
|---:|---|---|---|---|---|
| 1 | 엑스플러스 `20261230000828` | [기재정정]주요사항보고서(전환사채매수선택권행사자지정) | `newShares` | 2,027 → 3,800,217 | 기존 저장값 2,027은 연도(2027)를 주식수로 오인한 값 — 새 파서가 실제 신주수 3,800,217주를 산출(개선). |
| 2 | 제이에스링크 `20261231000476` | [기재정정]주요사항보고서(전환사채매수선택권행사자지정) | `newShares` | 2,026 → 762,321 | 기존 저장값 2,026은 연도(2026) 오인 — 새 파서가 실제 신주수 762,321주를 산출(개선). |
| 3 | 아이티아이즈 `20261210000713` | 주요사항보고서(유상증자결정) | `disclosedDiscountRate` | ∅ → -25 | 원문 7-2 할인율(-25%)을 새 파서가 신규 산출(저장값 없음). |
| 4 | 아이진 `20261208000313` | 주요사항보고서(유상증자결정) | `disclosedDiscountRate` | -9.9 → -10 | 원문 7-2 표시값이 -10.0% — 저장값 -9.9(반올림 이전 산식값)에서 원문 표시값 -10로 정정. |
| 5 | 프리티 `20261208000245` | [기재정정]주요사항보고서(유상증자결정) | `disclosedDiscountRate` | 0 → -3.8 | 원문 7-2 표시값이 -3.8% — 저장값 0(미산출)에서 원문 값 -3.8로 정정(직전 저장 discountPremiumRate 165.96% 모순 해소). |
| 6 | 영진약품 `20261208000248` | 주요사항보고서(자기전환사채만기전취득결정) | `newShares` | ∅ → 12,556,278 | 자기전환사채만기전취득결정 문서에서 신규 파서가 전환가능주식수 12,556,278주를 신규 산출(저장값 없음). |
| 7 | 아이티엠반도체 `20261211000611` | 주요사항보고서(전환사채권발행결정) | `callOption.hasCallOption` | ∅ → true | 원문에 콜옵션(중도상환청구권) 문구가 있으나 저장값 없음 — 새 파서가 true로 인식. |
| 8 | 엘앤에프 `20261214800429` | 유상증자또는주식관련사채등의발행결과(자율공시) | `exactIssuanceName` | ∅ → 제11회 무기명식 무이권부 무보증 사모 전환사채 | 발행결과 공시에서 저장값 없음 — 새 파서가 발행 명칭("제11회 무기명식 무이권부 무보증 사모 전환사채")을 산출. |
| 9 | 하림지주 `20261218900786` | 유상증자결정(자회사의 주요경영사항) (주주배정증자) | `fundingAmount` | 20,000,000,000 → ∅ | [회귀 의심] 저장값 200억(원문 "운영자금 20,000,000,000"·신 파서 useOfFundsItems 합 200억과 일치)인데 새 파서 fundingAmount=null, newShares 20,000→null, issuePrice 1,000,000→null — 자회사 주요경영사항 유상증자 문서에서 핵심 수치 소실. |
| 10 | 씨유메디칼 `20261209900431` | [기재정정]전환가액의조정 | `conversionPrice` | 2,500 → 2,317 | [회귀 의심] 원문 정정후·"H. 금번 조정 후 전환가액 2,500원"인데 새 파서는 정정전/산정가액 2,317원을 conversionPrice로 채택(저장값 2,500). |

**추가(보조) 사례**
- 한솔아이원스 `20261210000176` [기재정정]주요사항보고서(유상증자결정) — `fundingAmount` 44,210,880,000 → ∅ · [회귀 의심] 저장값 44,210,880,000 = 원문 자금사용 항목 합(신 파서 useOfFundsItems 합과 일치)인데 새 파서 fundingAmount=null.
- 코아스템켐온 `20261208000319` [기재정정]주요사항보고서(전환사채권발행결정) — `fundingAmount` 35,000,000,000 → ∅ · [회귀 의심] 저장값 350억(저장 당시 issueRound=2026 등 일부 오파싱 포함) — 새 파서는 fundingAmount·newShares·conversionPrice 모두 null.
- 오가노이드사이언스 `20261208900429` 전환주식의전환가액조정 — `lowestAdjustmentPrice` ∅ → 16,470 · 전환가액조정 문서에서 최저조정가액 16,470원 신규 산출(저장값 없음).

> ⚠️ **회귀 의심 6+1건**: `fundingAmount` 소실 6건(하림지주 20261218900786/20261218900787·AK홀딩스 20261222800756·한솔아이원스 20261210000176·한울소재과학 20261210000667·코아스템켐온 20261208000319) + `conversionPrice` 오채택 1건(씨유메디칼 20261209900431). 모두 원문에 저장값과 일치하는 수치가 존재해 **후보 파서 회귀 여부를 실제 재파싱 전 원문 단위로 확인**해야 한다.

---
## ④ 전체 17,702행 전수 재파싱 시 예상 API 호출 · 소요 시간

| 항목 | A. 현행 제품 경로(전 행 원문 재다운로드) | B. 저장 원문 오프라인 경로(이번 방식) |
|---|---:|---:|
| 오프라인 재파싱 행 | 0 | 9,761 (파싱만 ~10.9분) |
| 원문 API 재다운로드 행 | 17,702 | 7,941 |
| `document.xml` 요청 | 17,702 | 7,941 |
| viewer 폴백 호출(실측 비율 85.5%×2회 가정) | 30,270 | 13,580 |
| **DART 문서 호출 합계(추정)** | **47,972** | **21,521** |
| 문서 API만: 4req/s / 20req/s | 3.33h / 0.67h | 1.49h / 0.3h |
| 보강 호출(추가) | 시세 313 · 정정연혁 ≤8,476 · 사채 라이프사이클 ≤8,085 · 관련공시 제목 ≤9,108 · 교환대상 시세 333 · 가액조정 ≤415 → 수만~10만+ | 같은 보강이 남은 7,941행에만(전체 대비 44.9%) → 2~4.5만 추정 |
| 행간 250ms 고정 휴지 + 파싱 | ~74분 + ~20분 | ~40분(문서 7,941행) + ~11분 오프라인 |
| **현실 추정 총 소요** | **약 4~8시간**(4req/s) / 1~2시간(20req/s) | **약 1.5~2.5시간**(4req/s) / 30~60분(20req/s) |

- 레이트리밋: 코드 기본 `DART_RATE_LIMIT_PER_SEC=4`(최대 20). 내장 재파싱 잡은 1회 최대 2,000건·순차 250ms 휴지 → 전수는 9회 분할 필요.
- OpenDART 일일 한도(응답코드 020)에 걸릴 수 있어, 17,702행 전수 재다운로드는 **분할 실행 또는 오프라인 경로(B) 권장**.
- B 경로는 외부 호출을 약 55% 줄이지만, 현 제품 재파싱 코드(`refreshStoredDisclosureFromSource`)는 저장 원문을 읽지 않고 매번 원문 API를 호출하므로 **저장 원문 우선 읽기 경로 추가(제품 수정)**가 선행돼야 한다.

---
## ⑤ 운영 DB · 텔레그램 영향 0건 확인
| 항목 | 결과 |
|---|---|
| 운영 DB 쓰기 | **0** — 운영 DB를 조회하지도 않음. VM 백업 파일을 SFTP 읽기(get)로 받아 로컬 임시 PG 18.7에 복원해 사용 |
| 운영 서비스 재기동·설정·네트워크 변경 | **0** — 읽기 전용 SSH(`systemctl show`·`journalctl`·`psql SELECT`·`ls/find/tar tzf/du`)만 수행 |
| 텔레그램 발송 | **0** — 텔레그램 경로 미호출, 파서 fetch 심 차단(실호출 0회, hit 0). B-3 이후 상태 유지: `chunks 2,762`(sent 2,711·resolved 51)·`digest 64`(마지막 2026-12-31 12:00:01Z)`(03:09Z B-3 스냅샷과 동일) |
| 외부 OpenDART/HTTP 호출 | **0** — 로컬 파싱만 |
| `rhk103/dart`·`rhk103/DART-`·`iaas-osval-01` | 쓰기/접촉 0 |
| 서비스 현재 상태(03:28:24Z) | active/running · MainPID **1336344** · 03:10:21Z 기동(B-3 통제 재기동) · NRestarts 0 — 본 작업(03:16Z~) 이후 재기동 없음 |
| `dart_delivery_policy.suppress_telegram` | `false` (`updated_at 2027-01-02 03:10:00Z`, B-3 변경분) — 본 작업 변경 없음 |
| 작업 후 정리 | 로컬 임시 PG 클러스터 폐기(stop+삭제) |

---
## 한계 · 후속 제안

1. 재파싱 diff는 후보 dist의 문서 파서(parseReportDocumentHtml) 결과를 DB 저장값과 직접 비교한 오프라인 대조다. 실제 제품 재파싱 경로(refreshStoredDisclosureFromSource)가 수행하는 외부 보강(OpenDART 구조화 API·네이버 시세·정정/사채 라이프사이클 검색·관련공시 제목 조회)은 호출하지 않았다(외부 호출 0 유지). 따라서 저장값 중 보강·상속으로 채워진 필드는 missing_doc/missing_enrich로 표시되며, 회귀 여부는 원문 대조가 필요하다.
2. 무거운 객체 필드(treasuryBondSale·treasuryBondAcquisition·callOption 등)는 저장 시 applyStructuredFields의 합성 보정(예: sale.bondName←exactIssuanceName)이 들어가 있어 structured와 같은 이름 필드 직접 비교에 차이가 날 수 있다. 핵심 스칼라/금액/일정 필드 중심으로 해석해야 한다.
3. 후보 dist parser가 주는 한국어 날짜·이율 문자열은 패턴을 정규화해 비교했다(원문 표기 자체가 다를 수 있음).
4. 재파싱으로 인한 원장·발권 판정 변화는 후보 dist의 공식 merge 정책(mergeExtractedField)과 extractLedgerRecords·applyTrancheEligibility를 메모리에서 재실행한 시뮬레이션이다(DB 쓰기 0).

**후속 제안(승인 필요 시)**:
1. **회귀 의심 7건**(`fundingAmount` 6건·`conversionPrice` 1건)을 원문 근거와 함께 정밀 대조해 후보 파서 수정 여부 결정.
2. 전수 재파싱은 `A`(전 행 API) 대신 **`B` 오프라인 경로 + 남은 7,941건 API** 를 권장. 재파싱 전 텔레그램 발송 차단 상태 확인.
3. 실제 재파싱(쓰기·발송)은 아직 미실행 — 별도 승인 필요.

## 산출물
- JSON: `/workspace/downloads/d03-db-reparse-sample-diff-20270102.json`
- MD: `/workspace/downloads/d03-db-reparse-sample-diff-20270102.md`
- 중간 증거: `/workspace/.tmp/d03-db-reparse-diff-20270102/` (data·logs·scripts)
