# 🧪 R17-G 후보 패치(`d98fa61f`) 실데이터 무발송·비파괴 드라이런 diff (익명화·집계본)

- **작성**: 2027-01-01 (Asia/Seoul) · **원본 작성 시각**: 2027-01-01 13:45 KST · **게시용 익명화·집계본** (원본은 로컬 전용 `chmod 700`, 게시물 미포함)
- **대상 후보**: `R17-G` 후보 트리 **`d98fa61f623b9381c7f5689dc76ec7eb84b0a403`** (`/workspace/dart` HEAD `2d06f523…` + R16-G 누적 패치 + `r17a-from-r16g.patch` sha `925283e6…`)
- **대조 기준**: R16-G 트리 `64f14524400ff3767cf0bda38ff7e7c264e79baa` (동일 HEAD + `cumulative-r16-from-head.patch`)
- **안전**: 운영 DB 접촉 0 · 텔레그램 발송 0 · DB 쓰기 0 · `/workspace/dart` 무수정 · 외부 게시 0. 복원된 로컬 덤프 스냅샷(JSON)만 읽음.

---

## 1. 드라이런 범위 (실제 실행한 함수 / 실행하지 않은 것)

| 구분 | 내용 |
|---|---|
| **실행 (실데이터)** | 제품 함수 `assessFinancialConsistency(extracted)` — `artifacts/api-server/src/routes/admin/shared.ts` (R17-A가 변경한 금융 계산·비용·타이머 핵심 경로). 복원 DB에서 꺼낸 **`dart_disclosures.extracted` 17,702건 + `dart_power_map_disclosures.extracted` 5,880건 = 23,582 레코드** 전수에 기준(R16-G)과 후보(R17-G)를 각각 적용해 반환 객체 전체를 정규화 JSON으로 diff. |
| **실행하지 않음 (범위 밖 명시)** | ① `app.ts`의 413(payload 512KB 초과) 핸들러 — HTTP 전송 계층으로 DB 실데이터 입력이 없음(R17-A F16-14 단위시험으로 이미 검증된 범위). ② 텔레그램 발송·관리자 라우트 쓰기·DB 쿼리 경로 — 드라이런에서는 일절 호출하지 않음(발송 0). ③ R17-A 신규 회귀 시험(14건)·HTTP 11세트·R17-B 가드·R17-C 게이트 — R17-G 통합 패키지에서 이미 전수 검증됨(본 드라이런은 실데이터 diff 전용). |
| **비파괴 확인** | 평가 전후 입력 레코드 sha256 동일 — `inputMutated = 0 / 23,582`. DB 쓰기 0(스냅샷 파일 읽기 전용). |

### 1.1 트리·번들 지문

| 항목 | R16-G (기준) | R17-G (후보, `d98fa61f`) |
|---|---|---|
| tree | `64f14524400ff3767cf0bda38ff7e7c264e79baa` | `d98fa61f623b9381c7f5689dc76ec7eb84b0a403` ✓ 일치 |
| `shared.ts` sha256 | `035d7bab05e4cfcf6c898b203aca33204c22ad58cbcaf4071aa37d8d5370498f` | `2cd67bcea58d2c7f31e7ece8650da5e81a9d9c35a0be8d559125111bdff4c255` |
| esbuild 번들 sha256 | `649c2ce3a4dac4dc6967f7ae7f5009c5bba96614ce0b352baa196c449b358039` | `993dd2d4e3bbfb99b01fe0184361f457776babdf17966214eb8fe821ba856b08` |
| `app.ts` sha256 | `cc4791aa34fc789071dccf7a0223828dd55e9cae009db1ba6394d78fa4752246` | `a56e55187f2eaf1c9eebd4853d67b7c0dcf9b1a9f9aa775374e8d6b503cc39de` |

---

## 2. 결과 요약

| 지표 | dart_disclosures | dart_power_map_disclosures | 합계 |
|---|---:|---:|---:|
| 레코드 | 17,702 | 5,880 | **23,582** |
| 평가(객체 extracted) | 17,702 | 5,880 | **23,582** |
| **출력 변경** | **300** | **17** | **317** (1.344%) |
| 상태(state) 변경 | 0 | 0 | **0** |
| 경고(warnings) 변경 | 300 | 17 | 317 (신규 필드 추가만) |
| 분모(denominator) 변경 | 0 | 0 | **0** |
| 기타 기존 필드 값 변경 | 0 | 0 | **0** |
| 입력 변형 | 0 | 0 | **0** |
| 오류(throw) | 0 | 0 | **0** |

### 2.1 상태·경고 분포 (기준 = 후보, 완전 동일)

| state | 기준 | 후보 |
|---|---:|---:|
| CONSISTENT | 13,695 | 13,695 |
| MISSING_DENOMINATOR | 9,552 | 9,552 |
| CONFLICT | 315 | 315 |
| UNVERIFIED_SCOPE | 20 | 20 |

- 경고 총계 **526개 / 335레코드** (기준·후보 동일). 코드별: `TOTAL_INVESTMENT_EXCEEDS_FUNDING` 315 · `INDIVIDUAL_INVESTMENT_EXCEEDS_FUNDING` 191 · `UNVERIFIED_SCOPE_TIMEPOINT_MISMATCH` 10 · `UNVERIFIED_SCOPE_CURRENCY_MISMATCH` 8 · `UNVERIFIED_SCOPE_UNSAFE_INTEGER_AMOUNT` 2.
- `feasibleMinStatus`: 기준 EXACT 317 / 후보 EXACT 317. `searchSteps` 합계 기준 317 / 후보 317, `searchStepsChangedRecords = 0`.
- 새 증거값: 317건 전부 `minimumExactnessBasis=NO_ARITHMETIC_EXCLUSION`, `arithmeticExclusionDispositions` 5종 모두 0, `unprovenArithmeticExclusionCount=0` (실데이터에 비정수/안전정수 초과 입력 없음).

### 2.2 변경된 경로 = 신규 필드 8종뿐 (317건 각 경고에 추가)

| # | 신규 필드 | 의미 |
|---|---|---|
| 1 | `warnings[].feasibleMinProof.arithmeticExclusionDispositions` | 산술 제외 사유별 카운트 |
| 2 | `warnings[].feasibleMinProof.unprovenArithmeticExclusionCount` | EXACT 미입증 제외 건수(0) |
| 3 | `warnings[].feasibleMinProof.minimumExactnessBasis` | 최소 EXACT 근거 |
| 4 | `warnings[].feasibleMinProof.selectedAmountSetEntryCount` | 같은 금액 선택 Set 구성 원소 수 |
| 5 | `warnings[].feasibleMinProof.sameAmountCandidateProbeCount` | 같은 금액 후보 조회 수 |
| 6 | `warnings[].feasibleMinProof.candidateKeyCanonicalizationEntryCount` | 후보 키 정규화 계측 |
| 7 | `warnings[].feasibleMaximumProof.maximumBestUpdateCount` | 최대 최선값 갱신 횟수 |
| 8 | `warnings[].feasibleMaximumProof.maximumBestUpdateCopiedEntryCount` | 최선값 갱신 복사 원소 수 |

기존 필드(상태, warnings 배열의 코드·금액, feasibleMinProof의 기준 값, denominator, currencyScope 등)는 **값 변경 0** (`evidenceValueChangedOnExistingField=0`).

### 2.3 익명화 대표 샘플 1건

| 항목 | 값 |
|---|---|
| 테이블/행 라벨/접수 라벨/분류 | `dart_disclosures` / `ROW_S01` / `RECEIPT_S01` / equity |
| state (기준 → 후보) | CONFLICT → **CONFLICT** |
| 경고 코드 | `TOTAL_INVESTMENT_EXCEEDS_FUNDING` (1건) |
| 기준 측 신규 필드 존재 | 없음 |
| 후보 측 신규 값 | `feasibleMinStatus=EXACT` · `minimumExactnessBasis=NO_ARITHMETIC_EXCLUSION` · `arithmeticExclusionDispositions` 전부 0 · `unprovenArithmeticExclusionCount=0` · `searchSteps=1` · `selectedAmountSetEntryCount=0` · `sameAmountCandidateProbeCount=0` · `candidateKeyCanonicalizationEntryCount=0` · `maximumBestUpdateCount=1` · `maximumBestUpdateCopiedEntryCount=0` |

---

## 3. 해석·판정

1. **실데이터(23,582건)에서 R17-G 후보는 기존 계산·판정을 바꾸지 않는다.** 상태·경고 신원·금액·분모·탐색 단계 수 모두 동일하고, 반환 객체에 R17-A의 증거·비용 계측 필드 8개만 추가된다(behavior-preserving). 특히 위험 신호였던 "비정수 입력에서 임의 EXACT"(EXT-R16-01)·"복사 비용 미차감 예산"(EXT-R16-02)에 해당하는 실데이터 케이스는 **0건**(제외 사유 0, unproven 0, searchSteps 증가 0)이므로, 실데이터 기준 텔레그램 발송·관리자 판정에 대한 회귀 위험은 이 드라이런 범위에서 **0**으로 관측됐다.
2. **드라이런이 다루지 않은 것**: `app.ts` 413 핸들러(HTTP 계층, 데이터 무관), 텔레그램 발송 경로, 쓰기 경로. 이는 R17-G 통합 검증(HTTP 11세트·R17-A 14건·R17-B/C)에서 별도 검증된 범위이며 본 드라이런 결과로 대체되지 않는다.
3. **별개 이슈**: 실데이터 자체의 오염(C-01 주식소각주식수 과대 4건 · C-02 `ROW_B1` 미래 날짜 · C-03 주식수 이상치 29건)은 R17-G와 무관한 원천 데이터 문제로, 이 드라이런의 "변경 0"은 오염 데이터가 정상이라는 뜻이 아니다. `00-REAL-DATA-AUDIT-REPORT.md` §2~3의 교정 과제로 분리한다.

---

## 4. 재현 방법 (로컬 격리 전용 원본에서 수행, 게시물에 원본 데이터 미포함)

1. 샌드박스 PG 18.7 (로컬 루프백 전용 격리 포트) init → `pg_restore --no-owner --no-privileges --exit-on-error`로 덤프 복원 → `dart_disclosures`/`dart_power_map_disclosures`의 `(id, receipt_no, category_code, extracted)`를 JSONL로 추출.
2. `/workspace/dart` HEAD archive + `cumulative-r16-from-head.patch`(R16-G) → `r17a-from-r16g.patch`(R17-G, tree `d98fa61f` 일치 확인).
3. 두 트리의 `shared.ts`를 esbuild(`--bundle --platform=node --format=esm --target=node22`, pino 외부화)로 번들.
4. `DRYRUN_LIMIT` 없이 `dryrun.mjs` 실행(전 레코드 정규화 JSON 비교), `analyze.mjs`로 값 분포 집계.
5. 결과 원본: `02-DRYRUN-DIFF-SUMMARY.json` (집계만 수록, 원본 extracted JSON·개인정보 미포함).

---

## 5. 익명화·집계 게시 고지

- 이 문서는 로컬 전용 원본 드라이런 요약(`02-DRYRUN-DIFF-SUMMARY.md`)을 **익명화·집계본**으로 재작성한 게시본이다. 원본 `extracted` JSON 23,582건·dump·스냅샷은 게시물에 포함하지 않았다.
- 샘플 레코드의 DB 행 ID·접수번호는 라벨(`ROW_S01`·`RECEIPT_S01`)로 치환했다. 회사명·`corp_code`·텔레그램 메시지 ID·설정값·개인정보는 원문 요약에 존재하지 않으며 게시본에도 없다.
- 정확한 집계 수치(23,582건 평가, 317건 변경 = 1.344%, 상태·경고 신원·분모·금액·searchSteps 변경 0, 신규 8필드)는 원본과 동일하다. 스캔 결과는 `04-ANONYMIZATION-SCAN.json` (`PASS_0_HITS`).
