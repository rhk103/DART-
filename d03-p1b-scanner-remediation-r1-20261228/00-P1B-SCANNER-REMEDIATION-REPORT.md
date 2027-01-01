# D-03 P1-B — 오염 조사 구조 교정 (`EXT-P0B-01~05`)

- **작업 단위**: `P1-B` — 오염 조사 구조 교정 (공통 페이지 실행기 · 부하 재산정 · 절단 방지 · 시점 일관성 · 비객체 JSON)
- **승인 근거**: `DART 외부 독립 기술감사 v8.29` §3 · §11 [2] 반영 (2026-12-28 10:35 KST, hk 승인 완료)
- **문서 성격**: 교정 설계 + 참조 구현 + 합성 단위 검증 결과. **운영 DB 접속·조회·실행 0건**, 기존 오염 교정⑥ 0건, 제품 저장소·GitHub 쓰기 0건.
- **v1 원본 보존**: `/workspace/downloads/d03-p0b-pollution-design-20261228/` 무변경(자체 `SHA256SUMS.txt` 전 3파일 OK 재확인).
- **산출물 폴더**: `/workspace/downloads/d03-p1b-scanner-remediation-20261228/`
- **계약 버전**: `d03-p0b-page-contract-v2`
- **기준선**: 제품 `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · `PARSER_VERSION = "2026-12-09.1"` · `dart_disclosures` 공개 실측 17,401행(2026-12-23 21:51 KST)
- **v1 원본 지문**: `readonly-query-plan.sql` sha256 `5027458eb7aa1cdb5b296f6a9dbb954e39a5bbc270a6c56d915cb6ebe645dfd2` (1933줄, 57쿼리)

---

## 0. 한눈 결론

- **BLOCKER `EXT-P0B-01` 교정 완료(합성 실측)**: 커서 진행/종료가 **오직 `page_meta.scanned_count`·`scanned_max_id`·`:fixed_upper_id`** 로만 결정되도록 전면 교체했다. `advance_cursor(scanned, cursor, upper_bound)` 의 시그니처·본문 어디에도 후보(finding) 수가 없다. 공통 계약 SQL `WITH page AS MATERIALIZED → page_meta → u0 → findings → bounded_findings → capped_findings → page_meta LEFT JOIN capped_findings` 를 **페이지 루프 46쿼리 전부**에 적용했고(44개 기존 규칙 쿼리 기계 재작성 + 신규 2개), 후보 0건 페이지에서도 `page_meta` 1행이 반드시 반환된다.
- **감사 반례 재현**: 감사 v8.29 §3.2 표([3,0,17,8,22,5,16,4,15] / 17,401행)를 그대로 합성해 **v1 방식은 1페이지(2,000행)에서 후보 3건만 찾고 조기 종료(조사율 11.49%, 누락 87건)**, **v2 실행기는 17,401행·9 데이터 페이지 + 1 터미널 스텝으로 후보 90건 전부 검출**함을 실측했다(T17).
- **`EXT-P0B-02` 부하 재산정**: 실제 실행 단위 기준으로 **페이지형 SQL 46개 × 페이지 스텝 10(=9 데이터 + 1 터미널) = 460문장**, 사전점검 8 + 변경감지·대조 3 + 상세 단건 2 + 대조군 표본 1 + 후보 배치(0건 기준 0) = **기준 474문장**(후보 5,000건이면 514문장). v1 의 "9유형×9페이지=81" 대비 **5.68배** 과소였다. 재시도·재분할 예산·중단 임계(타임아웃 10회/재분할 20회/누적 2,500문장/경과 1,800초)를 함께 산정했다.
- **`EXT-P0B-03` 절단 방지**: `LIMIT 5000` 절단을 전면 제거하고 **`finding_cap + 1` 반환 + `finding_total` + `truncated`** 계약으로 바꿨다. `truncated=true` 페이지는 **미완료**(커서 비전진) → 같은 cursor 에서 `page_size` 절반 재분할 → `page_size=1`에서도 초과하면 단일 공시 승격 상한(기본 50,000) 1회 → 그래도 초과하면 `SINGLE_SOURCE_OVER_CAP` 중단. **정확히 5,000건(비절단)과 5,001건(절단→재분할→전건 회수)** 경계를 실측했다(T18).
- **`EXT-P0B-04` 시점 일관성**: 조사 시작 시 `Q04.max_id` 로 `:fixed_upper_id` 고정, `:scan_started_at`(Q00 DB 시각)·페이지별 `now()`·`max(extracted_updated_at)` 기록, `Q-CHANGE-01`(트리거 컬럼 기준)+`Q-CHANGE-01-FALLBACK`·`Q-RECON-01/02/04` 로 변경·누락·형상 대조. **아래 중 하나라도 미확보면 `POINT_IN_TIME_COMPLETE` 금지**(실행기 `classify_consistency`): 중단/대조 불일치/페이지 메타·시각 결손/변경 감지 마커 미확보(트리거 컬럼 부재·전 행 NULL)/변경 행 잔존/변경 감지 절단. 변경 행이 조사 중 발견되면 `recheck_ids` 로 해당 id 만 재확인·이전 finding supersede → `POINT_IN_TIME_RECONCILED`(COMPLETE 아님), 재확인 중 다시 바뀌면 `RESIDUAL_DRIFT`.
- **`EXT-P0B-05` 비객체 JSON**: 페이지 모집단을 `is_fixture=false` **전체**(SQL NULL·비객체 포함)로 넓히고 규칙 평가만 `u0`(객체 & 비어있지 않음)에 적용한다. **`Q-K00-01`(형상 전수 분류: sql_null/json_null/array/string/number/boolean/object_empty/object_unknown_keys/object_known)**, **`Q-K00-02`(알려진 필드 87종의 JSON 타입 불일치)**, **`Q-RECON-01`(전 구간 형상 집계)** 로 별도 집계한다. 형상 합 ≠ scanned 이면 `UNCLASSIFIED` 대조 실패로 COMPLETE 금지.
- **합성 단위 검증 30/30 통과(186 단언)**: 운영 DB 비접속. 인메모리 SQLite(JSON1) 시뮬레이터에서 공통 계약 골격의 SQL 을 실제 실행·검증. 감사 P0-B 합격 기준 12항목 전부 매핑·통과.
- **실 PostgreSQL 18 검증은 P1-C 연계 키트로 준비**(`pg18_link/`): 전 64쿼리 블록 실기 실행 + 46 페이지형 쿼리 전체 스캔 검증 스크립트·fixture. **이번 P1-B 에서는 실행하지 않았다**(P1-C 소유 격리 인스턴스 전용).
- **정적 계약 검증 242/242 통과**: 64블록·66문장·46페이지루프, 규칙 술어 원문 보존, 구 `:page_start/:page_end`·`jsonb_typeof(d.extracted)='object'` 페이지 필터·`LIMIT 5000` 잔존 0, 쓰기·부작용 구문 0.

---

## 1. 승인 범위·경계·산출물

### 1.1 승인 범위 (v8.29 §11 [2] · §11 [6])

| 구분 | 내용 |
|---|---|
| 승인된 것 | EXT-P0B-01~05 반영(공통 페이지 실행기·공통 계약 SQL·부하 재산정·절단 방지·시점 일관성·비객체 분류), 합성 데이터(SQLite 로컬 시뮬레이터) 기반 검증, P1-C 연계용 PG18 검증 키트 준비 |
| 승인 아닌 것 | 운영 DB 접속·조회·실행·쓰기, 기존 오염 교정⑥, 제품 저장소 변경·커밋·push·PR·병합, 공개 API 계약 변경, 외부 수집·실발송, Gemini/Codex 호출 |
| 이번에 실제로 한 것 | v1 원본 읽기, v2 SQL·실행기·검증기 생성, 인메모리 SQLite 합성 검증 실행, 정적 검증, 문서·해시 작성 |
| 이번에 하지 않은 것 | 운영 DB 접속 0, 네트워크 호출 0, 임시 PostgreSQL 기동 0(P1-C 몫), v1 원본 수정 0, 제품/GitHub 쓰기 0, 기존 오염 교정⑥ 0 |

### 1.2 산출물 목록 (`/workspace/downloads/d03-p1b-scanner-remediation-20261228/`)

| 파일 | 역할 |
|---|---|
| `00-P1B-SCANNER-REMEDIATION-REPORT.md` | 이 보고서 |
| `population_scanner.py` | **공통 페이지 실행기 참조 구현**(계약·상태기계·`advance_cursor`·`classify_consistency`·대조 로직) |
| `readonly-query-plan-v2.sql` | **공통 계약 SQL v2** (64쿼리 블록·66문장, `NOT EXECUTED` 헤더) |
| `load-estimate-v2.json` | 실행 단위 기준 부하 재산정(시나리오·재시도/재분할 예산·중단 기준) |
| `scanner-unit-test-results.json` | 합성 단위 검증 30건 결과(186 단언) |
| `SHA256SUMS.txt` | 이 폴더 전 파일(자기 제외) 비순환 체크섬 |
| `build_v2_sql.py` | v1→v2 SQL 기계 변환기(술어 원문 보존 증거·재현용) |
| `query-inventory-v2.json` | v2 쿼리 인벤토리(64블록·66문장·46페이지루프·규칙 매핑) |
| `sql_contract_validator.py` / `sql-contract-validation-v2.json` | 정적 계약 검증기와 결과(242/242) |
| `scanner_unit_tests.py` | SQLite 시뮬레이터 + 합성 단위 테스트 30건 |
| `build_load_estimate_v2.py` | 부하 재산정 계산기 |
| `pg18_link/` | P1-C 격리 PostgreSQL 18 연계 검증 키트(fixture·psql 어댑터·검증 스크립트·README). **이번 작업 미실행** |

---

## 2. 감사 지적 대응 요약

| 감사 ID | 심각도 | v1 문제 | v2 교정 | 실측 증거 |
|---|---|---|---|---|
| `EXT-P0B-01` | BLOCKER | 후보 반환 행 수를 커서 진행/종료 조건으로 사용(첫 페이지 후보 3건 → `3 < 2000` 조기 종료) | `page_meta`(scanned_count/min/max) + `advance_cursor`(finding 무관) + 모든 페이지형 SQL 동일 계약 + `page_meta LEFT JOIN` | T17(3/90→90/90, 11.49%→100%), T01~T05, T09b, T13, T19 |
| `EXT-P0B-02` | MAJOR | "9유형×9페이지=81" 산정 | 실제 페이지형 SQL 46 × 페이지 스텝 10 + 사전점검·상세·변경·대조·재시도/재분할 | `load-estimate-v2.json`(기준 474문장, 5.68×), T20 |
| `EXT-P0B-03` | MAJOR | `LIMIT 5000` 도달이 정확히 5,000인지 5,001+인지 판별 불가·절단 | `finding_cap + 1` + `finding_total` + `truncated` → 미완료 처리·재분할·단일 공시 승격 상한 | T06(6,000→7000 전건), T07a/b, T18(5000 vs 5001) |
| `EXT-P0B-04` | MAJOR 위험 | 페이지별 독립 트랜잭션·`:page_end=1e9`·변경 미추적 | `fixed_upper_id` 고정·시각 기록·`Q-CHANGE-01`·`Q-RECON-01/02/04`·`classify_consistency`(미확보 시 COMPLETE 금지) | T11, T12a/b, T14a/b/c, T15a/b/c, T22, T23 |
| `EXT-P0B-05` | MAJOR 위험 | 페이지 단계 `jsonb_typeof(extracted)='object'` 로 비객체를 모집단에서 제외·별도 원장 없음 | 모집단=비픽스처 전체, `Q-K00-01/02`·`Q-RECON-01` 별도 분류·집계, `u0` 분리 | T09a(8형상+구조 이상), T09b(구 필터 차단), T14b(미분류 실패) |

---

## 3. `EXT-P0B-01` — 공통 페이지 실행기 · 공통 계약 SQL

### 3.1 구조적 원인

서로 다른 세 가지 단위를 하나로 취급한 것이 원인이었다: **원본 모집단 페이지(2,000행) ≠ 오염 후보 행 ≠ 배열 전개 후 finding**. v1 은 원본 2,000행을 먼저 자르고 그 안에서 후보만 반환한 뒤, **반환된 후보 행 수**로 "2,000행이면 계속, 미만이면 종료"를 판정했다. 그래서 첫 페이지의 후보가 2,000건 미만이면 거의 항상 첫 페이지에서 종료됐다.

### 3.2 공통 페이지 계약 v2 (C-01 ~ C-08)

모든 페이지형 SQL 은 같은 골격을 갖는다(`readonly-query-plan-v2.sql` §2 에 템플릿 명시):

```sql
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, ..., d.extracted, d.extracted_updated_at, d.created_at
  FROM public.dart_disclosures d
  WHERE d.id > :cursor_id
    AND d.id <= :fixed_upper_id
    AND d.is_fixture = false
    AND (CASE WHEN NULLIF(:recheck_ids, '') IS NULL THEN true
              ELSE d.id = ANY(string_to_array(:recheck_ids, ',')::bigint[]) END)
  ORDER BY d.id
  LIMIT :page_size
),
page_meta AS (
  SELECT count(*) AS scanned_count, min(id) AS scanned_min_id, max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted)='object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         now() AS page_queried_at
  FROM page
),
u0 AS (SELECT * FROM page WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb),
<규칙 CTE 체인: f, r, s, g … (page → u0)>
findings AS (<v1 규칙 최종 SELECT 원문 — ORDER BY/LIMIT 제거>),
bounded_findings AS (SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord FROM findings f),
capped_findings AS (SELECT * FROM bounded_findings WHERE finding_ord <= :finding_cap + 1)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;
```

| 계약 | 내용 |
|---|---|
| C-01 | `page` 는 `AS MATERIALIZED`, `is_fixture=false` **전체(비객체 포함)** 를 `:page_size` 로 자른다(구 `jsonb_typeof(extracted)='object'` 필터 금지) |
| C-02 | `page_meta` 는 항상 정확히 1행, `scanned_count/min_id/max_id/u0_rows/non_object_rows/page_max_change_marker/page_queried_at` 포함 |
| C-03 | 규칙 평가는 `u0`(객체 & `'{}'` 아님)에만. 비객체·빈 객체는 `Q-K00-01` 이 분류 |
| C-04 | `findings` 는 상한 없이 정의 → `capped_findings` 가 `finding_ord <= :finding_cap + 1` 로 자름 |
| C-05 | 최종 SELECT 는 `FROM page_meta m LEFT JOIN capped_findings cf ON true` — **후보 0건이어도 page_meta 1행 반환** |
| C-06 | `finding_total`(정확 수) + `truncated`(`finding_total > :finding_cap`) 반환. `truncated=true` 는 미완료 |
| C-07 | 커서 진행·종료는 오직 `scanned_count`/`scanned_max_id`/`:fixed_upper_id` — finding 수는 커서에 영향 없음 |
| C-08 | 한 페이지 스텝의 모든 페이지형 SQL 이 동일 `(cursor_id, fixed_upper_id, page_size)` 를 쓰고 `scanned_count/min/max` 가 서로 같아야 한다(다르면 `PAGE_META_MISMATCH` 중단) |

- **finding 0건 페이지에서도 `page_meta` 반환 보장**: `LEFT JOIN` 특성상 `finding_ord IS NULL` 인 1행이 반환된다. 파서(`parse_contract_rows`)가 `finding_total=0·truncated=false` 검증 후 finding 0건으로 처리한다.
- **커서 독립**: `advance_cursor(scanned: ScannedPageSummary, cursor, upper_bound)` 는 `scanned_count`·`scanned_max_id`·`truncated` 만 받는다(아래 §3.3). `ScannedPageSummary` 데이터클래스에도 finding 관련 필드가 없다(T19).
- **메타 동일성 강제(C-08)**: 46개 쿼리의 페이지 경계가 조금이라도 다르면(예: 구 v1 처럼 `object` 필터를 남긴 쿼리) `scanned_count` 가 달라져 `PAGE_META_MISMATCH` 로 즉시 차단된다(T09b).
- **`Q-CHANGE-01`·상세 조회도 요약행 보장**: 변경 0건이면 `summary` 1행(`finding_total=0`), 상세 조회(`Q-K09-03/04`, `Q-X01/02/03`)도 `summary LEFT JOIN` 로 0건이어도 `finding_total=0/truncated=false` 1행을 반환한다.

### 3.3 `advance_cursor` — finding 수와의 완전 독립

```python
@dataclass(frozen=True)
class ScannedPageSummary:
    scanned_count: int
    scanned_max_id: Optional[int]
    truncated: bool

def advance_cursor(scanned: ScannedPageSummary, cursor: int, upper_bound: int) -> Optional[int]:
    if scanned.truncated:
        raise IncompleteFindings("page findings exceeded finding_cap; page not complete")
    if scanned.scanned_count < 0:
        raise InvalidScanCursor(...)
    if scanned.scanned_count == 0:
        if scanned.scanned_max_id is not None:
            raise InvalidScanCursor("scanned_count=0 but scanned_max_id is not null")
        return None                                   # 스캔 종료 (터미널 빈 스텝)
    mx = scanned.scanned_max_id
    if mx is None or mx <= cursor or mx > upper_bound:
        raise InvalidScanCursor(...)                  # 정체·역행·상한 초과
    return mx                                         # 다음 cursor_id
```

- 시그니처 파라미터는 `['scanned', 'cursor', 'upper_bound']` 뿐이며 finding/candidate 관련 이름이 없다(시그니처 테스트로 고정).
- 종료는 오직 **`scanned_count == 0` 인 터미널 스텝**으로만 일어난다. 데이터 페이지가 `page_size` 미만이어도 `scanned_max_id` 로 전진 후 다음 스텝에서 0행을 확인한다.
- `scanned_max_id <= cursor` 또는 `> upper_bound` → `INVALID_SCAN_CURSOR`.

### 3.4 실행기 상태기계 (`population_scanner.py`)

한 **페이지 스텝**의 처리 순서:

1. 46개 페이지형 쿼리를 같은 `(cursor_id, fixed_upper_id, page_size, finding_cap, recheck_ids)` 로 실행한다.
2. 각 결과의 `page_meta(scanned_count, scanned_min_id, scanned_max_id, u0_rows, non_object_rows)` 를 대조 → 불일치 시 `PAGE_META_MISMATCH` 중단.
3. **어느 하나라도 `truncated=true`** → 이번 스텝의 모든 결과를 **폐기**(커밋 금지)하고 같은 cursor 에서 `page_size=page_size//2` 로 재분할. `page_size=1` 에서도 초과하면 **그 쿼리만** `finding_cap=single_source_cap(50,000)` 로 1회 재실행(단일 공시 승격), 그래도 초과하면 `SINGLE_SOURCE_OVER_CAP` 중단.
4. **타임아웃(`QueryTimeoutError`)** → 이번 스텝 폐기, 같은 cursor 에서 `page_size` 를 500 → 100 으로 각 1회만 재시도(누적 2회). 재실패 → `PAGE_TIMEOUT` 중단. 성공하면 다음 스텝은 기본 `page_size=2000` 으로 복귀.
5. 전부 성공 → `advance_cursor` 로 다음 cursor 결정 → findings 저장(finding uid = `scope:queryId:p{pageSeq}:{finding_ord}`) → page record 기록(`cursor_before/after, scanned_count, page_size, attempt, page_queried_at, page_max_change_marker`, 쿼리별 finding 수, 형상 카운트).
6. `scanned_count == 0` 터미널 스텝이면 본 스캔 종료.

스캔 종료 후:

7. **변경 감지**(`Q-CHANGE-01`, 트리거 컬럼 `extracted_updated_at` 가 전 행 NULL 이면 `Q-CHANGE-01-FALLBACK`). 변경 id 가 있으면 `recheck_ids` 로 해당 id 만 페이지 루프로 재확인 → 이전 finding supersede → 재확인 시작 시각 이후 다시 변경 확인(`max_recheck_rounds=2`).
8. **모집단 대조**(`Q-RECON-01/02`, 필요 시 `Q-RECON-04`): `sum(scanned_count) == scan_universe_rows`, 첫/마지막 min/max 일치, 형상 합 == scanned 합, finding uid 중복 0.
9. **`classify_consistency`** 로 verdict 결정(§6.3).

문장 회계: 성공 스텝은 `len(specs)`=46, 타임아웃 스텝은 실제 실행된 문장 수(`executed_count`)를 `statementsExecuted` 와 `attemptStatementsDiscarded` 에 함께 기록한다(T20).

### 3.5 46개 페이지형 쿼리 전면 적용

| 구분 | 쿼리 | 개수 | 처리 |
|---|---|---:|---|
| 규칙 페이지형 | `Q-K01-01` ~ `Q-K09-02` | 44 | `build_v2_sql.py` 가 v1 블록의 `page` CTE 를 제거하고 v2 계약으로 기계 재작성. **규칙 CTE 체인·최종 SELECT 술어 원문 보존**(공백 정규화 후 문자열 일치 검사, 44/44 통과) |
| 형상 분류(신규) | `Q-K00-01`, `Q-K00-02` | 2 | EXT-P0B-05 — 아래 §7 |
| 대조군 표본 | `Q-X04` | 1 | **페이지 루프 아님** — 의도된 유한 표본(`:control_cap + 1`, 기본 500, `truncated` 반환) 단건 |
| 상세(비페이지) | `Q-K09-03`, `Q-K09-04`, `Q-X01`, `Q-X02`, `Q-X03` | 5블록(6문장) | `finding_cap + 1` 절단 탐지 래퍼(§5.3) |
| 사전점검 | `Q00`, `Q01`, `Q02`, `Q03`, `Q04`, `Q06` + 신규 `Q01b` | 7블록(8문장) | v1 유지 + `Q01b`(변경 감지 컬럼 존재 판정). `Q04.max_id` → `:fixed_upper_id` |
| 변경·대조(신규) | `Q-CHANGE-01`, `Q-CHANGE-01-FALLBACK`, `Q-RECON-01`, `Q-RECON-02`, `Q-RECON-04` | 5 | EXT-P0B-04/05 |
| v1 `Q05` | 페이지 범위 프로파일 | — | **`Q-K00-01` 로 대체**(페이지 스텝마다 형상 프로파일을 page_meta 로 반환) |

- v1 57블록 → v2 **64블록 / 66문장**(Q06=2문장, Q-X03=2문장). `query-inventory-v2.json` 이 1:1 대응과 규칙(`Kxx-Rxx`) 연결을 담는다.
- 구 `:page_start/:page_end`·`LIMIT 2000`(페이지 CTE)·`LIMIT 5000`·페이지 단계 `jsonb_typeof(d.extracted)='object'` 잔존 **0**(정적 검증 P-01 46쿼리 전건).

### 3.6 감사 반례 재현 (T17 실측)

감사 v8.29 §3.2 표(총 17,401행, 페이지당 후보 `[3, 0, 17, 8, 22, 5, 16, 4, 15]` = 90건)를 합성 DB 에 그대로 만들고 두 방식을 같은 데이터에 실행했다.

| 지표 | v1 방식 | v2 실행기 |
|---|---:|---:|
| 조사 모집단(행) | 17,401 | 17,401 |
| 실제 스캔 행 | 2,000 (1페이지에서 종료) | 17,401 (9 데이터 페이지 + 1 터미널 스텝) |
| 검출 후보 | **3** | **90** |
| 누락 후보 | **87** | 0 |
| 모집단 조사율 | 11.49% | 100.0% |
| 페이지별 후보 | 첫 페이지 3건에서 조기 종료 | `[3,0,17,8,22,5,16,4,15]` 전부 진행 |

---

## 4. `EXT-P0B-02` — 실행 단위 기준 부하 재산정 (`load-estimate-v2.json`)

### 4.1 산식

```
total_statements = preflight(8)
                 + pageLoopQueries(46) × pageSteps(ceil(rows / 2000) + 1)
                 + changeCheck(1) + recon(2)
                 + detailOneShot(2) + controlSample(1)
                 + ceil(candidates / 500) × candidateScoped(4)
                 + retries/resplits(예산 상한)
```

- 페이지형 SQL 수 **46** = 규칙 44 + 형상 분류 2(`Q-K00-01/02`). v1 도 페이지형이 46개였으므로 v1 의 81(=9×9)은 실제 460 대비 **5.68배 과소**였다.
- 페이지 스텝 **10** = `ceil(17,401/2,000)=9` 데이터 페이지 + **터미널 빈 스텝 1**(종료는 `scanned_count=0` 으로만 판정).
- 사전점검 8문장 = Q00·Q01·Q01b·Q02·Q03·Q04 + Q06(2문장). 이 중 풀스캔 1회(Q04).
- 변경·대조 3문장 = Q-CHANGE-01(풀스캔) + Q-RECON-01(풀스캔) + Q-RECON-02(id>upper, 인덱스 범위). `Q-CHANGE-01-FALLBACK`·`Q-RECON-04` 는 조건부(정상 0회).
- 상세 단건 2문장 = Q-K09-03(issues 표 경유)·Q-K09-04(corrections 표 경유). 후보 배치형 4문장/배치 = Q-X01, Q-X02, Q-X03(2문장).

### 4.2 시나리오 (기준 17,401행, `page_size=2000`, `finding_cap=5000`)

| 후보 접수번호 수 | 배치(≤500) | 후보 배치 문장 | 총 문장 | 예상 소요(가정) |
|---:|---:|---:|---:|---|
| 0 | 0 | 0 | **474** | 28 ~ 151초 |
| 500 | 1 | 4 | 478 | ~30 ~ 155초 |
| 2,000 | 4 | 16 | 490 | ~30 ~ 160초 |
| 5,000 | 10 | 40 | 514 | ~32 ~ 165초 |
| 10,000 | 20 | 80 | 554 | ~35 ~ 180초 |
| 20,000행 민감도(5,000 후보) | 10 | 40 | 560 | ~35 ~ 185초 |

- 기준 시나리오(474문장) 행 읽기량: 페이지 루프 46×17,401 = **800,446행**, 풀스캔 3회 52,203행, `dart_raw_documents` LATERAL 인덱스 조회 2×17,401 = 34,802회 → 합계 **887,451행 접근**. `extracted` 평균 8KB 가정 시 약 7.27GB TOAST 접근(가정 — 미실측).
- 소요 시간은 `문장당 0.05s(p50)~0.30s(p95)`, 풀스캔 1.5s 가정이며 **명시적 가정**이다(운영 DB 비접속). 실행 시 실측으로 대체한다.

### 4.3 재시도·재분할 예산과 중단 기준

| 항목 | 값 |
|---|---|
| 단일 문장 `statement_timeout` | 30초 |
| 타임아웃 1회 이벤트 최대 문장 | 184 (= 폐기 시도 46 + 재시도 2×46 + 보충 스텝 46) |
| 재분할 1회 이벤트 최대 문장 | 920 (= 10회 반감 폐기 460 + 보충 10스텝 460) |
| 단일 공시 승격 상한 | `finding_cap=50,000`, 1문장, 그래도 초과면 중단 |
| 중단 임계 | 타임아웃 이벤트 > 10 / 재분할 이벤트 > 20 / 누적 문장 > 2,500 / 경과 > 1,800초 |
| 즉시 중단 | `PAGE_META_MISMATCH`, `INVALID_SCAN_CURSOR`, `SINGLE_SOURCE_OVER_CAP`, `TRUNCATION_CONTRACT_VIOLATION` |
| 판정 중단 | `RECONCILIATION_MISMATCH` → COMPLETE 금지·보고, `POINT_IN_TIME_UNVERIFIED`/`RESIDUAL_DRIFT` → COMPLETE 금지·보고 |

---

## 5. `EXT-P0B-03` — 절단 방지 계약

### 5.1 상한+1 계약

- 모든 페이지형 쿼리는 `capped_findings` 로 **`finding_ord <= :finding_cap + 1`** 만 반환하고, `finding_total`(정확 건수)과 `truncated = (finding_total > :finding_cap)` 를 함께 반환한다.
- 파서(`parse_contract_rows`)가 `truncated == (finding_total > cap)`, `반환 수 == min(finding_total, cap+1)`, `finding_ord` 중복 0 을 검증하고 위반 시 `TRUNCATION_CONTRACT_VIOLATION` 으로 중단한다.
- `truncated=true` 페이지는 **완료 처리하지 않는다**: 이번 페이지 스텝을 폐기(커서 비전진)하고 같은 cursor 에서 `page_size` 를 절반으로 줄여 재분할한다.
- `page_size=1` 에서도 초과하면 그 쿼리만 단일 공시 승격 상한(50,000)으로 1회 재실행 → 그래도 초과하면 `SINGLE_SOURCE_OVER_CAP` → 스캔 중단·`INCOMPLETE`(절단 미확인 상태 COMPLETE 금지).

### 5.2 경계 실측 (T18)

| 케이스 | finding_total | truncated | 조치 | 결과 |
|---|---:|---|---|---|
| 정확히 상한 | 5,000 | false | 없음 | 전건 보존·COMPLETE |
| 상한+1 | 5,001 | true | 스텝 폐기 → 500행 재분할 | 5,001 전건 회수·COMPLETE |

### 5.3 절단 대형 케이스 실측

- **7,000 findings (page 2,000행: 1,000행×6 + 1,000행×1)**: page_size 2000 → truncated(7,000) → 1000 재분할 → 6,000 즉시 회수 + 나머지 → **전 7,000건, 중복 0, 원본 2,000행 각 1회 스캔**(T06).
- **단일 공시 5,200 findings**: page_size 1 → 단일 공시 승격 상한(50,000)으로 회수·단일 공시 이벤트 기록(T07a).
- **단일 공시 300 findings, 승격 상한 200**: `SINGLE_SOURCE_OVER_CAP` → `INCOMPLETE`·`pointInTimeComplete=false`(T07b).
- **상세 조회 5블록(6문장)**: `finding_cap + 1` 래핑, 0건이어도 `finding_total=0/truncated=false` 요약행 반환.
- **`Q-X04`**: 의도된 단건 표본으로 `:control_cap + 1`(기본 500) 제한 — 페이지 루프/커서 계약 대상 아님(인벤토리에 `control_sample_single_shot` 으로 명시).

---

## 6. `EXT-P0B-04` — 조사 시점 일관성 계약

### 6.1 확보·기록 항목

| 항목 | 계약 |
|---|---|
| 고정 상한 | 조사 시작 시 `Q04.max_id` 를 `:fixed_upper_id` 로 1회 고정(스캔 중 변경 금지). 상한 밖 신규 행은 스캔하지 않고 `Q-RECON-02` 로 기록 |
| 시작·종료 시각 | `:scan_started_at` = `Q00.checked_at`(DB `now()`), `endedAt` = 실행기 마지막 `db_now()` |
| 페이지별 조회 시각 | 모든 페이지형 쿼리의 `page_meta.page_queried_at`(DB `now()`)을 page record 에 기록(대조군/census 기준) |
| 변경 감지 필드 | `extracted_updated_at`(제품 트리거: INSERT 및 `UPDATE OF extracted` 시 `now()`. `power-map-edges.ts` 정의). `Q01b` 로 컬럼 존재 확인. 전 행 NULL 이면 `extracted_at`·`created_at` 기반 `Q-CHANGE-01-FALLBACK`(약 마커) |
| 페이지 변경 지문 | `page_max_change_marker = max(extracted_updated_at)` |
| 조사 중 변경 행 | `Q-CHANGE-01` 이 `change_marker > :scan_started_at` 인 id 를 반환 → `recheck_ids` 로 해당 id 만 페이지 루프 재확인 → 이전 finding supersede → 재확인 시작 시각 기준 재검사 |
| 모집단 대조 | `Q-RECON-01` 실측(scan_universe_rows, 형상별 카운트, min/max) vs manifest 합계, `Q-RECON-02` 상한 밖 신규 행, 조건부 `Q-RECON-04` 빈 구간 |

### 6.2 `Q-CHANGE-01` 계약

- `changed AS MATERIALIZED` → `marked`(`change_marker > :scan_started_at::timestamptz`) → `numbered` → `summary` 1행.
- 반환: `marker_present_rows`, `extracted_updated_rows`, `population_rows`, `finding_total`, `truncated`, 그리고 변경 행(`id, receipt_no, change_marker, has_marker, finding_ord`, `:finding_cap+1`).
- 변경 0건이어도 summary 1행이 반환된다. `truncated=true`(변경 행 > 5,000)이면 `INCOMPLETE`.

### 6.3 verdict 판정표 (`classify_consistency`)

| verdict | `pointInTimeComplete` | 조건 |
|---|---:|---|
| `POINT_IN_TIME_COMPLETE` | **true** | 중단 0 + 모집단 대조 OK + 페이지 메타·시각 완비 + **주 마커(`extracted_updated_at`) 확보**(`extracted_updated_rows>0`) + 변경 0건(`finding_total=0`) |
| `POINT_IN_TIME_RECONCILED` | false | 변경 행 발견 → 재확인 완료, 재확인 후 추가 변경 0 (주 마커) |
| `POINT_IN_TIME_RECONCILED_WEAK` | false | 위와 같으나 fallback 마커 |
| `RESIDUAL_DRIFT` | false | 재확인 후에도 변경 행 잔존 |
| `POINT_IN_TIME_WEAK_MARKER` | false | `extracted_updated_at` 전 행 NULL·fallback 마커만 존재·변경 0 |
| `POINT_IN_TIME_UNVERIFIED` | false | 변경 감지 컬럼 부재 또는 마커 전 행 NULL |
| `RECONCILIATION_MISMATCH` | false | scanned 합 ≠ 모집단, min/max 불일치, 형상 미분류, finding uid 중복 |
| `INCOMPLETE` | false | 타임아웃·절단 미해소·단일 공시 초과·META_MISMATCH·커서 이상·기본조건 실패 |

**`POINT_IN_TIME_COMPLETE` 금지 계약**: 위 표에서 true 인 한 행 외에는 어떤 경우에도 COMPLETE 가 나오지 않도록 unit test(T23 판정 매트릭스 12케이스)로 고정했다. 상한 밖 신규 행(`Q-RECON-02 > 0`)은 스냅샷 경계(`id <= fixed_upper_id`) 밖이므로 기록만 하고 COMPLETE 를 막지 않는다(manifest 의 `postUpper` 로 보고).

---

## 7. `EXT-P0B-05` — 비객체 JSON 별도 집계·분류

### 7.1 모집단 확장과 분류 체계

- **SCAN UNIVERSE = `dart_disclosures WHERE is_fixture = false` 전체**(id 범위). v1 의 `jsonb_typeof(extracted)='object'` 페이지 필터를 제거했다.
- **u0` = 객체 & `extracted <> '{}'`** — 규칙 쿼리(44개)는 u0 에만 적용.
- **`Q-K00-01`(형상 전수 분류, 페이지 계약)**: `page_meta` 에 형상별 카운트를 항상 반환하고, 비정상 형상만 findings 로 반환.
  - 분류: `sql_null`, `json_null`, `json_array`, `json_string`, `json_number`, `json_boolean`, `object_empty`(`{}`), `object_unknown_keys`(알려진 키 0개), `object_known`(알려진 키 ≥1).
  - 알려진 키 집합: 제품 `types.ts` `ExtractedDisclosure` 최상위 키 109개 + D-03 후보/레거시 키 7개(`amountStatus`, `amountCandidates`, `recipientProjectionMarker`, `extractedDocumentId`, `extractedEventId`, `extractedTemporalRole`, `roundProvenance`) = **116개**(규칙 조건이 아니라 분류용).
  - `left(extracted::text, 120)` 로 증거 헤드만 반환(원문 body 아님).
- **`Q-K00-02`(구조 이상, 페이지 계약)**: u0 의 알려진 필드 **87종**(배열 14·객체 23·숫자 26·불리언 4·문자열 20)에 대해 선언 타입과 다른 JSON 타입(JSON null 제외)을 `(id, field_name, expected_type, actual_type)` finding 으로.
- **`Q-RECON-01`(전 구간 형상 집계)**: `scan_universe_rows`, `u0_rows`, 8개 비정상 형상 + `object_known_rows`, `min_id/max_id`.
- 실행기 대조(`_reconcile`): 페이지별·총계 **형상 합 == scanned_count**, `object_known_rows + object_unknown_keys_rows == u0_rows`, 전 구간 집계 == 스캔 합. 어긋나면 `UNCLASSIFIED`/`SHAPE_TOTAL` 실패 → `RECONCILIATION_MISMATCH`.

### 7.2 실측 (T09a · T14b)

- 합성 11행(SQL NULL, JSON null, array, string, number, boolean, `{}`, 미지 키 객체, 정상 객체, 타입 이상 2종): 8비정상 형상 전부 정확 분류, 형상 합 == scanned, 구조 이상 2건(`fundingAmount: number→string`, `gateIssues: array→string`) 검출, 규칙 쿼리(u0)에서 비객체는 후보 0·누락 0.
- 구 v1 object 필터를 넣은 쿼리를 페이지 루프에 섞으면 `PAGE_META_MISMATCH` 로 차단(T09b).
- 형상 카운트를 1건 인위적으로 어긋나게 하면 `PAGE_1_UNCLASSIFIED` → `RECONCILIATION_MISMATCH`(T14b).

---

## 8. 합성 단위 검증 결과 (`scanner-unit-test-results.json`)

- 방식: **인메모리 SQLite(JSON1)** 로컬 시뮬레이터. 공통 계약 SQL 과 같은 골격(`page AS MATERIALIZED → page_meta → u0 → findings → bounded_findings → capped_findings → page_meta LEFT JOIN`)의 SQLite 판을 실제 실행. 타임아웃·커서 정체·변경 주입·조기 종료는 소스 래퍼로 주입. **운영 DB·네트워크·임시 PostgreSQL 접속 0**.
- 결과: **30/30 통과 · 단언 186건 전건 통과 · 0 실패**.

| Test | 감사 합격기준 대응 | 무엇을 실측했나 | 결과 |
|---|---|---|---:|
| T01 | 첫 페이지 후보 0건 | page1·2 후보 0 → page3~5 후보 검출, scanned 45/45, COMPLETE | PASS |
| T02 | 중간 페이지 후보 0건 | 페이지 후보 `[1,0,0,1,0]`, 45/45 진행 | PASS |
| T03 | 마지막 페이지에만 후보 | 마지막 페이지 후보 2건 누락 없이 검출 | PASS |
| T04 | 희소·불연속 ID | ID 13개(1~1,200,000 간극) 전부 스캔, 페이지 `[4,4,4,1]` | PASS |
| T05 | 후보 2,000건 초과 | 원본 500행→후보 2,500건: scanned_count=500·cursor=500(후보 무관), `truncated=false` | PASS |
| T06 | 후보 5,000건 초과 | 7,000건 → 절단 탐지 → page_size 2000→1000 재분할 → **7,000 전건**, 중복 0 | PASS |
| T07a | 단일 공시 상한 초과 | 단일 공시 5,200건 → 승격 상한 50,000 으로 회수, 이벤트 기록 | PASS |
| T07b | 절단 미확인 COMPLETE 금지 | 승격 상한 200 초과(300건) → `SINGLE_SOURCE_OVER_CAP`·INCOMPLETE | PASS |
| T08 | 동일 공시 다중 finding | 1공시 gateIssues 3 + funding 1 → uid 4개 개별 보존 | PASS |
| T09a | 잘못된 JSON 형상 | 8형상 정확 분류 + 구조 이상 2건 + 형상 합=scanned + 미분류 0 | PASS |
| T09b | 모든 페이지형 SQL 동일 경계 | 구 object 필터 혼입 → `PAGE_META_MISMATCH` 차단 | PASS |
| T10a | 타임아웃·재시도 | 1회 타임아웃 → 500 재시도 → 700행 전부·후보 14건·중복 0·COMPLETE | PASS |
| T10b | 타임아웃 반복 | 500→100 2회 제한 후 `PAGE_TIMEOUT`·INCOMPLETE·커밋 0·후보 0 | PASS |
| T11 | 조사 도중 신규 행 | id 31 > upper 30: 미스캔·`postUpperRows=1` 기록·COMPLETE(경계 유지) | PASS |
| T12a | 조사 도중 기존 행 변경 | id 5 변경 감지 → recheck [5] → 이전 finding supersede → 2건 유지 → `POINT_IN_TIME_RECONCILED` | PASS |
| T12b | 변경 감지·COMPLETE 금지 | 재확인 중 재변경 → `RESIDUAL_DRIFT`·COMPLETE false | PASS |
| T13 | 커서 정체 | `scanned_max_id == cursor`, `> upper` → `INVALID_SCAN_CURSOR`·INCOMPLETE | PASS |
| T14a | 모집단 누락 | cursor 20 조기 종료 → `SCANNED_TOTAL(20)!=SCAN_UNIVERSE(700)` → `RECONCILIATION_MISMATCH` | PASS |
| T14b | 미분류 | 형상 합 불일치 → `PAGE_1_UNCLASSIFIED` → `RECONCILIATION_MISMATCH` | PASS |
| T14c | 중복 | finding uid 중복 → `DUPLICATE_FINDING_UID` 대조 실패 | PASS |
| T15a | 일관성 미확보 | 변경 감지 컬럼 미확보 → `POINT_IN_TIME_UNVERIFIED` | PASS |
| T15b | 일관성 미확보 | 마커 전 행 NULL → `POINT_IN_TIME_UNVERIFIED` | PASS |
| T15c | 일관성 미확보 | fallback 마커만 → `POINT_IN_TIME_WEAK_MARKER`(COMPLETE 금지) | PASS |
| T16 | 공통 계약 SQL | v2 SQL 64블록·46페이지루프·242 정적 검증 allPassed | PASS |
| T17 | EXT-P0B-01 반례 | v1 3/90(11.49%) 조기 종료 vs v2 90/90(17,401행·9 데이터 페이지+1 터미널) | PASS |
| T18 | 상한+1 경계 | 5,000 비절단 vs 5,001 절단→재분할→5,001 전건 회수 | PASS |
| T19 | 커서 finding 독립 | 시그니처 `(scanned, cursor, upper_bound)`·필드 3개·동작 검증 | PASS |
| T20 | 재시도 회계·중복 | 3번째 쿼리 타임아웃 시 3문장 폐기 계정, 재시도 성공 후 중복 0 | PASS |
| T22 | 빈 테이블 | 터미널 1스텝·scanned 0·`NO_DATA_PAGES` INCOMPLETE(COMPLETE 금지) | PASS |
| T23 | COMPLETE 금지 계약 | verdict 판정 매트릭스 12케이스(중단·대조실패·마커없음·전행NULL·약마커·미재확인변경·재확인·잔존변동·기본조건·변경절단) | PASS |

---

## 9. P1-C 격리 PostgreSQL 18 연계 키트 (`pg18_link/`) — 이번 작업 미실행

- `pg18_fixture_v2.sql`: 1회성 로컬 DB `d03_p1b_verify` 전용 합성 fixture(1,209행: 정상 1,200 + 비객체 8 + 구조 이상 1, gateIssues 6건×1,200행으로 `Q-K07-06` 7,200 finding 유발 → 실제 PG18 에서 절단·재분할 확인, 기타 테이블 최소 행).
- `psql_source.py`: `population_scanner.PageSource` 의 psql 어댑터(로컬 host 만 허용, SELECT 만).
- `verify_v2_on_pg18.py`: ① **v2 SQL 64블록 전부 실기 실행**(문법·의미·페이지 메타 계약 확인) ② 46 페이지형 쿼리로 `PopulationScanner` 전체 스캔(기대: `POINT_IN_TIME_COMPLETE`, scanned 1,209, 형상 8종 각 1 + known 1,201, Q-K00-01 8건, Q-K00-02 2건, Q-K07-06 7,200건, resplit ≥1).
- `run_pg18_verify.sh`: 일회성 로컬 DB만 DROP/CREATE(이름 `^d03_p1b_` 강제), `PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=30s'` 로 검증.
- **이번 P1-B 에서는 실행하지 않았다**(운영 DB 비접속·P1-C 소유 인스턴스). P1-C 가 일회성 PG18(127.0.0.1:55432)을 띄운 뒤 위 스크립트를 실행하면 v2 SQL 의 **실제 PostgreSQL 실행 가능성**까지 확정된다.

---

## 10. 잔여 위험·한계·미검증

1. **실 PostgreSQL 18 실행 미완**: v2 SQL 은 정적 구조 검증(242/242)과 SQLite 계약 골격 실행(30건)으로 검증했지만, **실제 PG18 파서·실행 검증은 아직 없다**. 특히 44개 규칙 쿼리의 v1 술어 원문은 그대로 보존했고 래핑 구조만 바꿨으나, `Q-K00-01/02`·`Q-CHANGE-01`·`Q-RECON-*`·상세 래퍼는 새 SQL 이다. `pg18_link/run_pg18_verify.sh` 로 P1-C 가 전 64블록을 실행하면 해소된다.
2. **`extracted_updated_at` 컬럼 전제**: 페이지 계약 SQL(`max(extracted_updated_at)`)과 `Q-CHANGE-01` 은 해당 컬럼이 있어야 실행된다. 제품 `power-map-edges.ts` 가 `ADD COLUMN IF NOT EXISTS` + 트리거로 보장하고 P0-B §2.1 도 저장 컬럼으로 기록하지만, 실행 전 **`Q01b.has_extracted_updated_at=true` 가 사전 조건**이다(false 면 페이지 루프 실행 금지·중단). 컬럼은 있고 전 행 NULL 인 경우만 `Q-CHANGE-01-FALLBACK`(약 마커)을 쓰고, 그 경우 verdict 는 COMPLETE 가 아니라 `WEAK_MARKER`/`RECONCILED_WEAK` 로 내려간다.
3. **부하 수치는 가정 기반**: 행 수 17,401 은 2026-12-23 공개 실측이고, 문장당 0.05~0.30초·풀스캔 1.5초·extracted 8KB 는 **가정**이다(운영 DB 비접속). 실행 전 `Q04`(정확 행수, 17,401 대비 10배/절반 이탈 시 중단)·`Q-RECON-01` 실측으로 대체한다.
4. **fallback 마커의 약함**: `Q-CHANGE-01-FALLBACK` 은 `extracted_at`·`created_at` 만 보므로 `extracted` 만 바뀌고 `extracted_at` 이 갱신되지 않는 변경을 놓칠 수 있다 → 그래서 COMPLETE 를 허용하지 않는다.
5. **상한 밖 신규 행(`id > fixed_upper_id`)**: 스냅샷 경계 밖으로 기록만 하고 스캔하지 않는다(고정 상한 준수). 다음 조사 실행에서 포함된다.
6. **단일 공시가 50,000 finding 초과**: `SINGLE_SOURCE_OVER_CAP` 로 중단·보고한다(절단 미해소 상태에서 COMPLETE 금지). 현재까지 그런 공시는 확인되지 않았고, 필요 시 finding 수준 페이징(finding key keyset)을 다음 교정으로 설계한다.
7. **`Q-K00-02` 알려진 필드 목록**: 제품 `types.ts`(2026-12-09.1) 필드 선언을 기준으로 한 설명적 분류이며 오염 판정이 아니다. 후보 전용 키(`amountStatus` 등) 반영 후에도 `Q-K00-01` 알려진 키에는 대응했지만 `Q-K00-02` 타입 목록은 제품 반영 시 갱신이 필요하다.
8. **v1→v2 기계 재작성의 한계**: 술어 원문은 문자열 동치로 확인(44/44)했으나, `Q05` 대체(`Q-K00-01`), `Q-X04` 단건 표본 전환, 상세 5블록 래퍼는 구조 변경이므로 P1-C PG18 실기 검증에서 함께 확인한다.
9. **운영 DB 비접속**: 이 작업의 모든 수치·검증은 합성 데이터 기준이며 운영 오염 규모·선택도는 미실측이다.

---

## 11. 브리프·감사 합격 기준 대조

### 11.1 브리프 수행 내용 대조

| 브리프 요구(v8.29 §11 [2]) | 산출물·증거 |
|---|---|
| EXT-P0B-01: 후보 반환 행 수 커서/종료 조건 사용 전면 제거 | `population_scanner.py` `advance_cursor`(§3.3), 계약 SQL C-01~C-08(§3.2), T17·T19·T01~T05 |
| `scanned_count`·`scanned_max_id`·`fixed_upper_id` 별도 관리 공통 페이지 실행기 + 공통 CTE 계약 SQL | `population_scanner.py`, `readonly-query-plan-v2.sql`(64블록·46페이지루프), `query-inventory-v2.json` |
| 후보 0건 페이지에도 `page_meta` 반환, `advanceCursor` finding 완전 독립 | C-05 `LEFT JOIN`, T01/T02/T19, `ScannedPageSummary` 필드 검증 |
| EXT-P0B-02: 실제 실행 단위 부하 재산정 | `load-estimate-v2.json`(46×10=460, 기준 474, 시나리오 5종, 재시도/재분할 예산, 중단 기준) |
| EXT-P0B-03: 상한+1 또는 전체 후보 수 확인, 초과 시 미완료·재분할 | C-04/C-06, `finding_total`/`truncated`, T06/T07/T18 |
| EXT-P0B-04: `fixed_upper_id`·시작/종료·페이지 시각·변경 감지 정책·미확보 시 COMPLETE 금지 | §6, `Q-CHANGE-01/01F`, `Q-RECON-01/02/04`, `classify_consistency`, T11/T12/T15/T23 |
| EXT-P0B-05: SQL NULL·JSON null·array·string·number·비정상 구조 별도 집계/분류 SQL | §7, `Q-K00-01/02`, `Q-RECON-01`, T09a/T14b |
| 합성 단위 검증(운영 DB 비접속) — 커서·절단·비객체 전건 실측 | §8 30/30 통과(186 단언), SQLite 시뮬레이터 |
| 실 PG18 은 P1-C 연계 가능하게 테스트 스크립트 준비 | §9 `pg18_link/` |
| 산출물 5종 + `SHA256SUMS.txt` 비순환 전항목 OK | `00-P1B-…REPORT.md`, `population_scanner.py`, `readonly-query-plan-v2.sql`, `load-estimate-v2.json`, `scanner-unit-test-results.json`, `SHA256SUMS.txt` |

### 11.2 감사 P0-B 최종 합격 기준 표 (v8.29 §3.5)

| 시험 | 합격 조건 | 실측 결과 |
|---|---|---|
| 첫 페이지 후보 0건 | 다음 페이지 정상 진행 | T01 PASS |
| 중간 페이지 후보 0건 | 다음 페이지 정상 진행 | T02 PASS |
| 마지막 페이지에만 후보 존재 | 누락 없이 검출 | T03 PASS |
| 희소·불연속 ID | 전체 진행 | T04 PASS |
| 후보 2,000건 초과 | 원본 기준 진행 | T05 PASS |
| 후보 5,000건 초과 | 절단 없이 처리 | T06·T18 PASS |
| 동일 공시 다중 finding | 개별 근거 보존 | T08 PASS |
| 잘못된 JSON 형상 | 제외 사유 또는 별도 분류 | T09a·T09b PASS |
| 조사 도중 신규 행 | 고정 상한 준수 | T11 PASS |
| 조사 도중 기존 행 변경 | 변경 여부 추적 | T12a·T12b PASS |
| 타임아웃·재시도 | 완료 오판·중복 없음 | T10a·T10b·T20 PASS |
| 전체 모집단 대조 | 누락·중복·미분류 각각 0 또는 명시 | T14a·T14b·T14c PASS |

---

## 12. 기준선·지문·재현

### 12.1 주요 지문 (이 폴더 파일, `SHA256SUMS.txt` 전 항목 일치)

- `readonly-query-plan-v2.sql` — 64블록·66문장·46페이지루프 (`query-inventory-v2.json.outputSqlSha256`)
- `population_scanner.py` — 공통 페이지 실행기 참조 구현
- `load-estimate-v2.json` — 부하 재산정
- `scanner-unit-test-results.json` — 30/30, 186 단언
- `sql-contract-validation-v2.json` — 242/242
- v1 원본 `readonly-query-plan.sql` sha256 `5027458eb7aa1cdb5b296f6a9dbb954e39a5bbc270a6c56d915cb6ebe645dfd2` (무변경)
- 제품 `types.ts` sha256 `54b3bb08ea428594576710d6c8ca215fa876f03d75bad8a1ab66954cbd67fe3b` (키 109개 근거)

### 12.2 재현 명령 (운영 DB 비접속)

```bash
cd /workspace/downloads/d03-p1b-scanner-remediation-20261228
python3 build_v2_sql.py              # v1 → v2 SQL·inventory 생성
python3 sql_contract_validator.py    # 정적 계약 검증 242/242
python3 scanner_unit_tests.py        # 합성 단위 검증 30건 (SQLite 인메모리)
python3 build_load_estimate_v2.py    # 부하 재산정 JSON
sha256sum -c SHA256SUMS.txt          # 비순환 무결성
```

P1-C 연계(격리 PG18 인스턴스, P1-C 실행 몫):
```bash
PG18_ADMIN_DSN='postgresql://postgres@127.0.0.1:55432/postgres' \
bash pg18_link/run_pg18_verify.sh
```

---

## 13. 자기 점검

- v1 원본 폴더 무변경: `sha256sum -c d03-p0b-pollution-design-20261228/SHA256SUMS.txt` → 3/3 OK.
- 운영 DB 접속·조회·실행·쓰기 0, 교정⑥ 0, 제품 저장소·GitHub 쓰기 0, 네트워크 호출 0, 임시 PostgreSQL 기동 0.
- `SHA256SUMS.txt` 는 자기 자신을 제외한 이 폴더 전 파일을 포함하며 `sha256sum -c` 전항목 OK.
