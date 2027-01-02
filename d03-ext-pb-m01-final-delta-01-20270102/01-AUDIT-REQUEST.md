# D-03 EXT-PB-M01 + FINAL-DELTA-01 최종 통합 후보 — 외부 독립 감사 요청

- 제출일: 2027-01-02 (KST)
- 작업명: `D03-EXT-PB-M01-FINAL-DELTA-01` — D-03 v8.69 `EXT-PB-M01`(단독 수신 경계 fail-closed) + v8.70 `FINAL-DELTA-01`(`EXT-PC-M01`·`EXT-PC-M02`·`EXT-PC-M03`·`EXT-PC-N01`) 최종 통합 후보
- 승인 근거: 구현 `[#187481]` ①(`EXT-PB-M01` 로컬 격리 교정·검증) · `[#187550]` ①(`FINAL-DELTA-01` 로컬 격리 교정·검증) · 게시·운영 배포 `[#187652]` ①
- 감사 원문 근거:
  - `/workspace/downloads/d03-v869-phase-b-audit-reply-20270102.txt` §5~§6(`EXT-PB-M01` §6.3 최소 충분 교정·필수 표적 시험 `PB-G01~G06`), §7(`EXT-PB-M02`)
  - `/workspace/downloads/d03-v870-parser-c1c4-audit-reply-20270102.txt` §6.3(`EXT-PC-N01`) · §7(`EXT-PC-M01` 한솔아이원스 `issuePrice` 9,120→6,720) · §8.2~§8.3(`EXT-PC-M02`) · §9.2(`EXT-PC-M03`)
- 경계(구현·검증 단계): 운영 `dart2`·운영 DB·텔레그램 실발송·OpenDART·`rhk103/dart`·`rhk103/DART-`·`/workspace/dart` 변경 **0회**. 시험 실행 중 외부 네트워크 요청 **0회**(전역 fetch 가드). 테스트 DB는 실행마다 폐기되는 격리 PostgreSQL 클러스터(`scripts/closeout-db-guard.mjs`). 990건 재파싱 입력은 오프라인 표본(`fetchBlocked=0`).
- 경계(게시 단계): `rhk103/DART-` 감사자료 전용 공개 저장소 `main`의 **신규 폴더 `d03-ext-pb-m01-final-delta-01-20270102/` 추가만**(`+A`만, 기존 파일 수정·삭제 0, `IAAS` 미혼합). `d03_only: true`, `iaas_mixed: false`, `production_changed: false`, `telegram_sent: 0`, `product_repo_write: 0`.
- 운영 배포 주의: 게시 자체는 운영 배포가 아니다. 승인 `[#187652]` ①에 따른 운영 `dart2` 배포(정책 파일 선설치 + 별도 드롭인 이중화 + API dist `1737ec53…` 적용·재기동)는 이 패키지 게시와 별개의 실행 단계이며, 이 패키지의 산출물(3종·6파일)은 로컬 격리 작업 원본 그대로다.

## 1. 요약 — 최종 통합 후보

| 항목 | 값 |
|---|---|
| 최종 후보 API dist manifest SHA-256 | **`1737ec53efc12adc26eafeff283a49ce532b05db121a5cb545e328a958f2d338`** (198파일) |
| 빌드 스탬프 | `version=20270102-1739` · `commit=d03-fdelta01` · `buildTime=2027-01-02T17:39:10+09:00` |
| manifest 알고리즘 | dist 폴더 전체 파일의 `relPath:bytes:sha256(file)` 줄을 정렬해 `\n`으로 이어 SHA-256 (`scripts/dist-manifest.mjs`) |
| 빌드 계보 | 운영 `612053b8…`(TG-02 allowlist, `20270102-1131`) → C-1~C-4 `68005184…`(`20270102-1318`) → +`EXT-PB-M01` `5e260840…`(`20270102-1703`) → **+`FINAL-DELTA-01` `1737ec53…`(`20270102-1739`)** |
| 통합 범위 | `C-1~C-4` + `EXT-PB-M01`(단독 수신 fail-closed) + `FINAL-DELTA-01` 4건(`EXT-PC-M01`·`M02`·`M03`·`N01`) |
| 하드코딩 | **0건** — 회사명·접수번호·`chat_id`·금액 예외 없이 일반 구조 규칙만 사용(회사명 치환 합성·변형 시험으로 고정) |

이 패키지는 직전 `C-1~C-4` 게시(`d03-parser-c1c3-20270102`, 커밋 `1e894f22…`) 이후의 두 로컬 격리 보완 작업(`EXT-PB-M01`, `FINAL-DELTA-01`)을 한 폴더로 통합 제출한다. `FINAL-DELTA-01` 작업장은 `EXT-PB-M01` 완료 트리(`5e260840…`)의 별도 복제본이며, 그 위에서 4건을 교정해 최종 후보 `1737ec53…`을 만들었다. 기준선(`5e260840…`)과 C-1~C-4(`68005184…`)는 무수정으로 보존·재확인했다.

### 1.1 게이트 종합

| 게이트 | 결과 |
|---|---|
| `d03-ext-pb-m01-fail-closed.test.mjs` (`PB-GUARD` + `PB-G01~G06`) | **7/7 PASS** rc0 · 외부 fetch 0 |
| `d03-pcs-tg02-allowlist-guard.test.mjs` | **16/16 PASS** rc0 |
| `d03-parser-c1c3-regression.test.mjs` | **18/18 PASS** rc0 (C2-01에 한솔 `issuePrice === 6,720`·산술 일치 단정 강화) |
| `d03-parser-c1c4-final-delta.test.mjs` (신규) | **15/15 PASS** rc0 (`PC-01~PC-09b`) |
| API 표적 스위트 전체 (36파일) | **319/319 PASS** rc0 |
| `R17-G` 지정 27파일 | **417/417 PASS** rc0 |
| `tsc` 3종 (libs / API / Admin) | **rc 0 / rc 0 / rc 0** (로그 0바이트) |
| API 클린 빌드 | **rc 0** · 198파일 · manifest `1737ec53…` |
| golden63 | 61/63 무변화, 2문서 변동은 직전 C1~C3 공개 개선분 그대로 — 직전 C1C3 산출 해시와 **63/63 동일**(이번 작업 신규 변동 0) |
| 990건 오프라인 재파싱 diff (`5e260840…` vs `1737ec53…`) | **990/990 성공 · 예외 0 · `fetchBlocked=0` · 변동 1건뿐**(`20261210000176` `issuePrice` `9120 → 6720`, 의도한 교정) · 의도치 않은 새 회귀 0 |
| 민감정보 스캔 (산출물 3종 → 게시 패키지 전 파일) | **`PASS_0_HITS`** |

## 2. `EXT-PB-M01` (D-03 v8.69 §6) — 단독 수신 경계 fail-closed

- **결함**: 종전에는 수신자 목록 env(`DART_TELEGRAM_ALLOWED_CHAT_IDS`)이 사라지면 `allowed: true`(무제한)로 복귀했고, `MODE`·`REQUIRE`·목록이 같은 드롭인 하나에 있어 그 파일이 유실되면 가드 전체가 사라졌다.
- **교정**: 단독 수신 요구 자체를 수신자 목록과 독립된 출처에서 읽는다(OR — 하나라도 활성이면 요구 활성).
  1. env `DART_TELEGRAM_ALLOWLIST_MODE=SINGLE_ONLY` (기존)
  2. env `DART_CUTOVER_REQUIRE_ALLOWLIST=1` (기존)
  3. env `DART_TELEGRAM_SINGLE_RECIPIENT_POLICY=SINGLE_ONLY` (신규 — 목록과 다른 드롭인에 둘 수 있음)
  4. 정책 파일 `/etc/dart/telegram-single-recipient.policy`(env `DART_TELEGRAM_SINGLE_RECIPIENT_POLICY_FILE`로 경로 재지정 가능) — 코멘트(`#`)·빈 줄 제거 후 정확히 `SINGLE_ONLY` 한 토큰. **파일 존재 자체가 활성 표지**이며, 존재하나 비었거나 다른 토큰이거나 읽을 수 없으면 `policy_file_invalid`로 전면 차단. env로 경로를 명시했는데 파일이 없으면 `policy_file_invalid`(정책 상실을 조용히 비활성으로 해석하지 않음).
- **활성 시 강제 순서(fail-closed)**: 정책 오류 없음 → `SINGLE_ONLY` 모드 확인 → 목록 존재 → 비어 있지 않음 → 허용 수신자 정확히 1개 → 실제 발송 목적지 일치 → 전송 허용. 하나라도 불성립이면 기동(`process.exit(1)`) 또는 발송 즉시 차단(전송 0건, 네트워크 호출 0).
- **대표 출처(`policySource`)**: 파일 > 신규 env > 기존 MODE > REQUIRE. 정책 판정은 캐시하지 않아 런타임 중 파일·env 변화도 즉시 반영.
- **최종 전송 지점 재검증**: `sendSingleTelegramChunk` 안에서 body 구성 전 1차 + 모의 전송자/`callTelegram` 직전 2차(목적지 일치 포함). 별도 CLI(`cli-collector.ts`)는 `main()` 최상단 기동 가드 + `cli_direct` 경계로 차단.
- **비밀값 비노출**: 차단 로그·오류·판정 결과에는 sha256 앞 12자 지문·개수·사유 코드만 남기고, `policyActive`·`policySource`·`policyConfigError`를 추가했다.
- **표적 시험 `PB-G01~G06` 7/7 PASS** (수정 전에는 무제한 폴백·모호한 모드·복수 목록 등이 통과하던 반례를 재현 확인):
  - `PB-G01` 목록 미설정·`SINGLE_ONLY` 유지 → `allowlist_not_configured`·기동 throw·전송 0 (MODE만/신규 POLICY만/정책 파일만/빈 목록 4변형)
  - `PB-G02` `REQUIRE=1`·모드 없음·복수 목록 → 기동 또는 발송 차단(모드 오타 `mode_invalid`, `REQUIRE` 오타 `require_invalid` 포함)
  - `PB-G03` 운영 allowlist 드롭인 누락 시뮬레이션 → `policySource=policy_file`로 요구 유지, 목록 부재 시 기동 throw·DB dispatch `blocked`·시도 0, 부분 유실 `single_only_violation`, 빈 파일/모르는 토큰/명시 경로 부재 `policy_file_invalid`
  - `PB-G04` 별도 CLI 실행·목록 env 없음 → 실제 `cli-collector.mjs` 자식 프로세스 rc 1, `cli_direct` 경계 rc 7, 전송 0
  - `PB-G05` 단독 운영 중 허용 대상 임의 변경 → `not_in_allowlist`·`single_only_violation`, 청크 0행·시도 0
  - `PB-G06` 기존 정상 단독 설정 → 기동 가드 통과·허용 수신자만 전송(모의)·두 번째 수신자 차단
- **`EXT-PB-M02` 재발 방지**: 신규 시험 파일 맨 위 고정 전역 fetch 가드(외부 호스트 즉시 throw·카운터) + 자식 프로세스 preload 가드 → 외부 요청 0회.
- 변경 파일 4개: `telegram.ts`(+187 −16) · `index.ts`(+16 −8) · `cli-collector.ts`(+18 −1) · `d03-ext-pb-m01-fail-closed.test.mjs`(신규 833줄, 7건). 점검 후 무수정: `service.ts`, `disclosure-dispatch.ts`(모든 발송 경계가 `telegram.ts` SSOT 판정을 통과함을 전수 확인).

## 3. `FINAL-DELTA-01` (D-03 v8.70) — 4건 표적 보완

### 3.1 `EXT-PC-M01` (§7) — 중첩 하위표 정정 후 예정발행가 채택 (금융 MAJOR)

| 측정 | 수정 전(`5e260840`) | 수정 후(`1737ec53`) |
|---|---|---|
| 한솔아이원스 `20261210000176` `issuePrice` | 9,120 (정정 전) | **6,720** |
| `newShares` × `issuePrice` vs `fundingAmount` | 6,579,000 × 9,120 = 59,976,480,000 ≠ 44,210,880,000 | 6,579,000 × 6,720 = **44,210,880,000** 일치 |
| 회사명 치환 실픽스처(`한솔→가상`) | 9,120 | 6,720 · 산술 일치 |
| 합성(다른 숫자: 6,000/5,000, 2,000,000주, 12,000,000,000/10,000,000,000) | 6,000 | **5,000** · 10,000,000,000 일치 |
| 합성 정정 후 발행가 공란(`-`) | 6,000 유지 | **null**(보류) |

- **원인**: 정정 비교표의 정정 전/후 칸 안에 예정발행가 하위표가 중첩된 서식에서 `<TR>…</TR>` 정규식이 하위표 첫 `</TR>`에서 끊겨 정정 전 9,120을 현재 값으로 읽었고, 본문 `신주 발행가액` 표는 `ROWSPAN=4`라 6,720 행에 라벨이 없어 누락. 귀속 계층에는 하위표 값이 `ISSUE_PRICE` `BEFORE 9,120` / `AFTER 6,720` `CONFIRMED` 셀로 이미 보존돼 있었다.
- **교정**: `financial-fact-identity.ts`에 `resolveConfirmedIssuePrice(cells)` 신설 — `CONFIRMED`·`ISSUE_PRICE`·발행가 역할 라벨(발행가/모집가액/공모가/단가) 셀만 대상으로 같은 사건그룹·같은 증권의 `AFTER` 수치를 해소. 주식 종류만 적힌 셀은 제외, AFTER 공란·값 충돌·복수 사건그룹·AFTER 부재는 `held`. `issuance.ts` `rightsIssuePrice`는 resolved면 그 값, held면 null, absent면 기존 폴백. `structured-assemble.ts`는 `confirmedAfterPrice`를 정본으로 통합하고 상류 `raw`·`tableIssuePrice`·`statedIssuePrice`와 충돌 시 보류.
- 한울소재과학 `20261210000667` `issuePrice 818` 유지(C2-02 PASS).

### 3.2 `EXT-PC-M02` (§8.2~§8.3) — 전환가액 후보 문맥·회차·경합·산정가 배제

| 시험(합성/변형) | 수정 전 | 수정 후 |
|---|---|---|
| PC-03 `금번 조정 후 전환가액: 2,500원 최저 조정 후 전환가액: 1,866원` | 1,866(최저가 오채택) | **2,500** |
| PC-04 `제1회 2,500원 제2회 3,000원` (회차1/회차2/현재 11회 문서) | 3,000 / 3,000 / 3,000 | **2,500 / 3,000 / null**(현재 회차 아님 → 보류) |
| PC-05 `산정 전환가액은 2,317원… 최종 미확정` | 2,317(자동 확정) | **null** |
| PC-05b 정정 후 칸 산정 문장만 | 2,317 | **null** |
| PC-05c 씨유메디칼 변형(정정 후 명시 9,999 vs `priceAdjustment.after 2,500`) | 9,999 | **null**(충돌 보류) |
| C3-01 씨유메디칼 `20261209900431` | 2,500 / 최저 1,866 | 2,500 / 최저 1,866 유지 |

- **교정**: `correctedConversionPriceFromAfter(after, docRound)` — 명시 매치 전부 수집(마지막 값 승리 제거), `EXCLUDED_CONVERSION_PRICE_PREFIX`로 산정·이론·추정·최저/최대/최고/하한/상한·가정·정정 전·조정 전 등 역할 문맥을 앞 24자 접미 검사로 배제, 매치 앞 회차 표기(`제N회`/`N회차`)를 `docRound`와 대조, 같은 역할의 서로 다른 최종 가액이 2개 이상이면 null. `looseValues`·`conversionUndeterminedConflict`의 산정가 배제 정규식도 `match.index` 기준 24자 접미 검사로 교정. `correctedPrice`와 `priceAdjustment.after` 충돌 시 conflict 보류.

### 3.3 `EXT-PC-M03` (§9.2) — `AFTER_MISSING` NEW_SHARES 가드 범위

| 시험 | 수정 전 | 수정 후 |
|---|---|---|
| PC-06 다른 회차(문서 2회, 제1회 `-`, 제2회 `250,000`, 조건표 4,000원·250,000주·총액 1,000,000,000) | null | **250,000** · `conversionPrice 4,000` · `fundingAmount 1,000,000,000` · 결정 `resolved` |
| PC-06b 다른 주식 종류(기타주식 `-`, 보통주식 `250,000`) | null | **250,000** |
| PC-07 현재 회차 공란 + `ACODE STK_CNT 100,000` + 본문 폴백 100,000 | **100,000 오채택**(`acode-stk-cnt`) | **null**, 결정 `undetermined`(`after-missing-scoped-guard`) |
| C4-01 엑스플러스 `20261230000828` · C4-02 제이에스링크 `20261231000476` · C4-03 코아스템켐온 `20261208000319` | null / AFTER_MISSING 보존 / 철회 공란 | 동일 유지 |

- **교정**: `CONFIRMED NEW_SHARES` 셀 라벨의 회차 표기를 `docRound`와 대조해 다른 회차 공란을 가드에서 제외(표기 없는 라벨은 종전 문서 전체 범위). 다른 주식 종류의 정상 AFTER 값만 있으면(`shareSecurityRelationOf === "DISTINCT"`) 그 공란은 현재 값을 막지 않음. `resolvedConvertibleShares` 초입에서 가드 활성 시 즉시 null 반환해 ACODE `STK_CNT`·`rowTerms`·텍스트 폴백 모두 차단, `conversionSharesDecision`은 `undetermined(after-missing-scoped-guard)`로 반환.
- 저장 스키마·병합 형식 변경 없음. AFTER_MISSING 증거 셀 보존(`authority CONFIRMED`, `revisionSide UNRESOLVED`, `afterMissing true`, `numericValue null`)을 PC-06에서 단정.

### 3.4 `EXT-PC-N01` (§6.3) — 닫히지 않은 이전 표 행의 셀 종료 경계

| 측정(합성: 첫 행 `운영자금 (원) 20,000,000`이 미종료 `<TR>` 뒤 정상 행 `시설자금 (원) 40,000,000`) | 수정 전 | 수정 후 |
|---|---|---|
| `expandTableRows` 첫 셀 텍스트 | `20,000,000 시설자금 (원) 40,000,000` (오염) | `20,000,000` |
| `useOfFundsItems` | 시설자금 40,000,000만 존재(운영자금 유실) | 시설자금 40,000,000 + **운영자금 20,000,000** |
| `expandTableRowsWithEvidence` | 동일 오염 | `expandTableRows`와 동일 경계 |

- **교정**: `tables.ts` `parseTableRowsWithOffsets`의 `<TR>` 분기 `if (inRow)`에서 `finishCell(html.length)` → `finishCell(match.index)`. 표 끝 정상 미종료 셀 처리는 유지. 비정상 span 식별(PC-09b: `rowspan=0`·`colspan=abc` → `spanAnomaly true`, 유효 span 안전 기본값 1) 유지 확인.

### 3.5 `FINAL-DELTA-01` 변경 파일 (7개: 소스 5 + 시험 2)

`financial-fact-identity.ts`(+70) · `structured-assemble.ts`(+48 −2) · `structured-fields/issuance.ts`(+18 −7) · `structured-fields/conversion.ts`(+110 −23) · `tables.ts`(+3 −1) · `d03-parser-c1c3-regression.test.mjs`(+2) · `d03-parser-c1c4-final-delta.test.mjs`(신규 269줄, 15건). 소스 합계 **+249 −33**.

## 4. 990건 오프라인 재파싱 재검증 (`5e260840…` → `1737ec53…`)

- 입력: 오프라인 표본 990건. 기준선/최종 모두 **990 ok · failed 0 · `fetchBlocked 0` · chosenZip 144 · chosenViewer 846 · shortText 8**.
- 990행 전수 비교: 예외 0, 누락 0. **변동 1행 / 1필드**: `20261210000176` `issuePrice` `9120 → 6720`(본 교정의 의도한 변경). `newlyEmptied 0`, `newlyFilled 0`, 그 밖의 필드 변동 0 — **의도치 않은 새 회귀 0**.
- 직전 C-1~C-4 게시(`68005184…` vs `612053b8…`)의 변동 112행/9필드는 그 사이 `EXT-PB-M01`·`FINAL-DELTA-01` 작업에서 되돌려지지 않았다(`5e260840…` 기준선이 `C-1~C-4` 완료 트리).

## 5. golden63 (정직 공개)

- 63문서 중 61 무변화, 2문서 변동: `20261026800139` 한진 `conversionPrice ∅→16,690`, `20261117900359` 에이팩트 `∅→4,776`. 둘 다 직전 C1~C3 작업에서 공개된 개선분이며, 이번 최종 빌드의 63문서 필드 해시는 직전 C1C3 산출과 **63/63 동일** — 이번 작업 신규 golden 변동 **0건**.

## 6. 남긴 것 / 주의 (숨기지 않고 공개)

- golden63 2건(한진·에이팩트)의 기대 해시를 쓰는 다른 파이프라인이 있다면 2건 갱신이 필요(직전 C1C3와 동일 사항, 이번 작업 신규 변동 0).
- 990건은 기존 오프라인 표본 기준이며 운영 DB 전체 재파싱·반영은 범위 밖.
- `EXT-PC-M03`의 AFTER_MISSING **저장·병합 왕복 시험**은 이번 범위에 포함하지 않았고(파서 근거 셀 보존·결정 상태·최종 `newShares=null`은 시험 완료), 저장 스키마 변경은 없다.
- `EXT-PB-M01`의 운영 호스트 정책 파일 설치는 운영 배포 절차의 일부이며, 이 패키지 작업 시점에는 로컬 격리만 수행했다.
- `EXT-PB-M02` 과거 1회 이력(중간 시험의 가짜 토큰 외부 요청 401 1회)은 삭제하지 않고 최종 시험 외부 0회와 구분해 보존한다.

## 7. 검토·판정 요청 범위

1. **`EXT-PB-M01` fail-closed 교정의 타당성**: 단독 수신 요구를 목록과 독립된 출처(env·정책 파일)에서 읽고 활성 시 `모드 확인 → 목록 존재 → 정확히 1개 → 목적지 일치` 전부 성립 시에만 전송하도록 한 계약이 감사 §6.3의 최소 충분 교정인지, `PB-G01~G06` 7건이 반례를 충분히 고정했는지.
2. **`FINAL-DELTA-01` 4건 교정의 타당성**: `EXT-PC-M01~M03`·`N01`이 하드코딩 없이 일반 구조 규칙으로 구현됐는지, 각 반례(수정 전 재현 → 수정 후 PASS)와 990건 diff(변동 1건)가 충분한 근거인지.
3. **최종 통합 후보 `1737ec53…`의 운영 `dart2` 배포 승인 권고 여부**: `C-1~C-4` + `EXT-PB-M01` + `FINAL-DELTA-01`을 포함한 단일 API dist(`20270102-1739` / `d03-fdelta01`, 198파일)를 운영에 적용할 것을 권고하는지. (참고: 운영 적용 시 `/etc/dart/telegram-single-recipient.policy` 선설치와 별도 드롭인 `zz-b3-single-recipient-policy.conf` 이중화를 함께 수행하며, 기존 `zz-b2-allowlist.conf`·`suppress_telegram=false`·이그레스 차단은 유지한다.)
4. **잔여 항목의 비차단 분리**: golden63 기대값 2건 갱신, `EXT-PC-M03` 저장 왕복 시험, 오프라인 표본 외 전체 DB 재파싱을 비차단 백로그로 분리해도 되는지.

## 8. 패키지 파일

| 파일 | 내용 |
|---|---|
| `01-AUDIT-REQUEST.md` | 본 감사 요청서 |
| `00-CASE-MANIFEST.json` | 케이스 메타·플래그·게이트·파일 목록/바이트/SHA-256 |
| `02-SENSITIVE-SCAN.json` · `PASS_0_HITS` · `PASS_0_HITS.json` | 게시 패키지 전 파일 2층 민감정보 스캔 0 hits |
| `d03-ext-pb-m01-patch-20270102.diff` | `EXT-PB-M01` 패치 diff (소스 3 + 신규 시험 1) |
| `d03-ext-pb-m01-report-20270102.md` | `EXT-PB-M01` 상세 보고서(메커니즘·경로별 점검·`PB-G01~G06`·배포 절차) |
| `d03-ext-pb-m01-result-20270102.json` | `EXT-PB-M01` 결과 JSON |
| `d03-final-delta-01-patch-20270102.diff` | `FINAL-DELTA-01` 패치 diff (소스 5 + 시험 2, 7파일 751줄) |
| `d03-final-delta-01-report-20270102.md` | `FINAL-DELTA-01` 상세 보고서(4건 반례→PASS·게이트·990건 diff) |
| `d03-final-delta-01-result-20270102.json` | `FINAL-DELTA-01` 결과 JSON |
| `SHA256SUMS.txt` | 폴더 내 나머지 전체 파일 SHA-256 (`sha256sum -c` 검증용) |

- 공개 DART 공시 회사명·접수번호는 감사 대상 식별용 공개 기록이며 개인정보가 아니다. 스캔에서 허용한 문맥은 루프백 표기 `127.0.0.1`·`0.0.0.0`(시험용 폐기 DB URL 포함)과 공개 식별자뿐이다.

## 표준 문구

"안전 경계 유지 + 비차단 분리 + 실가동 최단 경로"

```json
{"d03_only": true, "iaas_mixed": false, "production_changed": false, "telegram_sent": 0, "product_repo_write": 0, "package_publication_only": true}
```
