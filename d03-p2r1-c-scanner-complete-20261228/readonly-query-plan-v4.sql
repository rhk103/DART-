-- =====================================================================
-- D-03 P1-B | readonly-query-plan-v2.sql
-- 상태: 【실행하지 않은 계획안 — NOT EXECUTED / PLAN ONLY】
--   이 파일은 운영 DB에 접속·조회·실행·쓰기 하지 않은 '교정 설계·참조 구현'이다.
--   2026-12-28 P1-B 작업에서 운영 DB 접속·조회·실행 0건, 기존 오염 교정⑥ 0건.
--   실제 실행은 별도 승인 후 승인된 읽기 전용 role/세션에서만 한다.
--
-- 승인 근거: DART 외부 독립 기술감사 v8.29 §3 · §11 [2] (2026-12-28 10:35 KST, hk 승인 완료)
-- 교정 대상: EXT-P0B-01(BLOCKER) · EXT-P0B-02 · EXT-P0B-03 · EXT-P0B-04 · EXT-P0B-05
-- 계약 버전: d03-p0b-page-contract-v2
--
-- [v1 → v2 핵심 변경]
--   1) EXT-P0B-01: 커서 진행/종료는 오직 page_meta.scanned_count / scanned_max_id / :fixed_upper_id 로만
--      결정한다. 후보(finding) 행 수는 커서에 어떤 영향도 주지 않는다.
--      모든 페이지형 쿼리는  `WITH page AS MATERIALIZED (...) , page_meta AS (...), u0 AS (...),
--      <규칙 CTE 체인>, findings AS (...), bounded_findings AS (...), capped_findings AS (...)
--      SELECT ... FROM page_meta m LEFT JOIN capped_findings cf ON true`
--      구조로 통일한다. 후보 0건이어도 page_meta 1행이 반드시 반환된다.
--      모든 페이지형 쿼리의 page_meta(scanned_count/min/max)는 서로 동일해야 하며 실행기가 대조한다.
--   2) EXT-P0B-02: 부하를 '실제 페이지형 SQL 수 × 실제 페이지 스텝 + 사전점검 + 상세조회 + 변경감지 +
--      대조 + 재시도/재분할' 로 재산정한다(load-estimate-v2.json).
--   3) EXT-P0B-03: 결과 상한은 `finding_cap + 1` 로 반환하고 `finding_total`, `truncated` 를 함께
--      반환한다. truncated=true 인 페이지는 '미완료'이며 커서를 진행하지 않고 같은 범위를 재분할한다.
--      (v1 의 `LIMIT 5000` 절단은 전면 제거; Q-X04 만 의도된 단건 표본으로 :control_cap + 1 사용)
--   4) EXT-P0B-04: :fixed_upper_id 를 조사 시작 시 Q04.max_id 로 고정한다. 시작 시각(:scan_started_at,
--      Q00.checked_at) · 페이지별 now()(page_queried_at) · change_marker(max(extracted_updated_at)) 를
--      기록하고, Q-CHANGE-01 · Q-RECON-01/02 로 변경·누락을 검증한다. 미확보·변경감지 불가 시
--      POINT_IN_TIME_COMPLETE 금지(실행기 classify_consistency).
--   5) EXT-P0B-05: 페이지 모집단은 `is_fixture=false` 전체(비객체·SQL NULL 포함)로 넓히고,
--      규칙 평가는 u0(객체 & 비어있지 않음)에만 적용한다. Q-K00-01(형상 분류) · Q-K00-02(구조 이상) ·
--      Q-RECON-01(전 구간 형상 집계) 로 비객체 JSON 을 별도 집계한다(사라지지 않음).
--
-- 기준선
--   - v1 원본: downloads/d03-p0b-pollution-design-20261228/readonly-query-plan.sql
--     sha256 5027458eb7aa1cdb5b296f6a9dbb954e39a5bbc270a6c56d915cb6ebe645dfd2
--   - 제품 /workspace/dart HEAD 2d06f5234018261301610ca72474a69fda299223
--   - PARSER_VERSION 2026-12-09.1 · dart_disclosures 최근 공개 실측 17,401행(2026-12-23 21:51 KST)
--   - PK 시퀀스(422,339~426,659)는 행 수가 아니다 → 페이지는 id keyset + 고정 상한.
--   - D-03 격리 최종 후보(amountStatus·amountCandidates·roundProvenance)는 제품 미반영.
--
-- 금지(이 파일 전체)
--   INSERT / UPDATE / DELETE / MERGE / TRUNCATE / CREATE / ALTER / DROP / CREATE TEMP / SELECT INTO
--   EXPLAIN ANALYZE(실행됨) / 함수 부작용 / dblink / COPY TO / 다중 세션 동시 조회 / \i 일괄 실행
--   → 이 파일에는 SELECT(읽기)만 있다.
--
-- 안전장치(모든 세션 공통; '0. 세션 안전 설정' 참고)
--   - BEGIN TRANSACTION READ ONLY ... ROLLBACK
--   - SET LOCAL statement_timeout='30s' / lock_timeout='2s' / idle_in_transaction_session_timeout='60s'
--   - SET LOCAL work_mem='32MB' / max_parallel_workers_per_gather=0
--   - application_name='d03_p0b_readonly_survey_v2'
--   - 모든 페이지 스텝은 (cursor_id, fixed_upper_id, page_size) 로 동일 경계를 사용한다.
--     한 스텝의 모든 페이지형 쿼리가 성공하고 어느 것도 truncated=false 일 때만 커서를 전진시킨다.
--     종료는 `scanned_count = 0` 인 빈 스텝(터미널 스텝)으로만 판정한다.
--   - 타임아웃: 해당 페이지 스텝을 버리고 같은 cursor 에서 page_size=500(또는 100) 으로 1~2회만 재시도,
--     재실패 시 중단·보고(INCOMPLETE). 반복 재시도 금지.
--   - 절단(truncated): 해당 페이지 스텝을 버리고 같은 cursor 에서 page_size 절반으로 재분할.
--     page_size=1 에서도 초과하면 단일 공시 승격 상한(기본 50,000)으로 1회, 그래도 초과면 중단·보고.
--   - 사전 점검 Q00~Q06·Q01b 통과 후에만 페이지 루프 실행. 필수 컬럼/테이블 누락 시 실행 금지·보고.
--   - L2 원문(dart_raw_documents.body)은 이 파일에서 조회하지 않는다(메타만 Q-X01).
--
-- psql 변수(승인 후 실행자만 설정)
--   :cursor_id       bigint (첫 스텝 0, 이후 직전 스텝 page_meta.scanned_max_id)
--   :fixed_upper_id  bigint (Q04.max_id — 조사 시작 시 1회 고정, 스캔 중 변경 금지)
--   :page_size       integer (기본 2000; 타임아웃 재시도 500/100, 절단 재분할 1000/500/250/…/1)
--   :finding_cap     integer (기본 5000; 결과는 finding_cap+1 까지 + finding_total/truncated)
--   :recheck_ids     text (기본 ''; 변경 재확인 시 쉼표 구분 id 목록. '' 이면 전체 모집단)
--   :scan_started_at timestamptz (Q00.checked_at — 조사 시작 DB 시각)
--   :candidate_receipts text (쉼표 구분 접수번호, 상세조회 Q-X01~03용; ≤500건/배치)
--   :control_cap     integer (Q-X04 표본 상한, 기본 500)
--   :gap_ranges      text (Q-RECON-04 용 'lo1:hi1,lo2:hi2' 빈 구간; 없으면 '')
--   ※ 숫자 변수는 숫자 그대로, 문자열/시각 변수는 SQL 리터럴(따옴표 포함)로 전달한다.
--   예) \set cursor_id 0
--       \set fixed_upper_id 1000000000
--       \set page_size 2000
--       \set finding_cap 5000
--       \set recheck_ids ''''
--       \set scan_started_at '2026-12-28 00:00:00+09'
--       (psql -v recheck_ids="''"  -v scan_started_at="'2026-12-28 00:00:00+09'" 와 동일)
--   ※ 이 파일 전체를 psql로 일괄 실행하지 않는다. 승인된 실행기가 쿼리를 하나씩 실행한다.
-- =====================================================================


-- =====================================================================
-- 0. 세션 안전 설정 (예시 — 승인 후 실행자가 같은 세션에서 먼저 적용)
-- =====================================================================
-- BEGIN TRANSACTION READ ONLY;
-- SET LOCAL statement_timeout = '30s';
-- SET LOCAL lock_timeout = '2s';
-- SET LOCAL idle_in_transaction_session_timeout = '60s';
-- SET LOCAL work_mem = '32MB';
-- SET LOCAL max_parallel_workers_per_gather = 0;
-- SET LOCAL application_name = 'd03_p0b_readonly_survey_v2';
-- ... (쿼리 1개 실행) ...
-- ROLLBACK;


-- =====================================================================
-- 1. Preflight v2 (스캔 없음·소량) — 통과 후에만 페이지 루프 실행
-- =====================================================================


-- =====================================================================
-- [v3 추가 — D-03 P2-B · EXT-P1-02/03 · v8.30 §5.2~5.4]
--   위 v2 페이지 계약(d03-p0b-page-contract-v2)을 그대로 유지하고, 완전성·시점 일관성
--   '판정 증거'만 추가한다. 판정은 population_scanner.py v3 의 classify_coverage() 가 수행한다.
--     EXT-P1-02 교정: 마커 일부 존재 ≠ 전체 변경 감지 가능성 · 컬럼 존재 ≠ 트리거 갱신 보장
--     EXT-P1-03 교정: NO_CHANGE_DETECTED ≠ POINT_IN_TIME_COMPLETE
--                     단일 스냅샷 입증 시에만 POINT_IN_TIME_COMPLETE, 다중 독립 조회는 제한 판정
--   추가 증거:
--     · 46 페이지형 쿼리 page_meta.page_identity_hash / page_content_hash (원본 행 신원·버전 대조)
--     · Q-RECON-01.identity_hash / content_hash (최종 모집단 대조)
--     · Q-TRIGGER-01 (활성 UPDATE 트리거의 extracted_updated_at 대입 입증)
--     · Q-SNAP-01 (REPEATABLE READ READ ONLY 단일 트랜잭션 스냅샷 토큰 실측)
--   신규 계약 버전: d03-p0b-page-contract-v3 (페이지 계약 기반 d03-p0b-page-contract-v2 유지)
-- =====================================================================


-- =====================================================================
-- [v4 추가 — D-03 P2-R1-C · EXT-P2-03 · v8.31 §5]
--   위 v3 판정 증거 계약(d03-p0b-page-contract-v3)을 그대로 유지하고,
--   '동일 스냅샷 내부 내용 불일치'와 '스냅샷 이후 외부 데이터 변경'을 분리 판정하며
--   재확인된 행의 최종 내용 지문으로 재구성한 유효 모집단을 최종 대조 지문과 직접 비교하기
--   위한 최소 증거 컬럼만 추가한다. 판정은 population_scanner.py v4 의 classify_coverage() 가 수행한다.
--     EXT-P2-03 A: 재확인 수행 ≠ 모든 내용 차이 설명 완료 → verify_effective_population
--     EXT-P2-03 B: 내용 지문 미입증/내부 불일치 시 공유 스냅샷이어도 POINT_IN_TIME_COMPLETE 금지
--     EXT-P2-03 C: 모든 필수 SQL 의 실제 실행 세션·트랜잭션(xact_start) 일치 입증
--   추가 증거:
--     · 46 페이지형 쿼리 page_meta.page_row_versions (행별 내용 버전 지문 — 유효 모집단 재구성)
--     · 46 페이지형 쿼리 + Q-CHANGE-01/-FALLBACK + Q-RECON-01/02 의 txn_* 컬럼
--     · Q-SNAP-01.xact_start (트랜잭션 시작 시각 — 같은 연결의 중간 트랜잭션 재시작 탐지)
--   신규 계약 버전: d03-p0b-page-contract-v4 (v3 기반)
-- =====================================================================

-- Q00 | 세션 read-only·버전·시각 확인 (1행)
SELECT current_setting('server_version')            AS server_version,
       current_setting('transaction_read_only')    AS tx_read_only,
       current_setting('statement_timeout')        AS statement_timeout,
       current_setting('default_transaction_read_only') AS default_ro,
       current_user                                AS db_user,
       inet_server_addr()                          AS server_addr,
       now()                                       AS checked_at
LIMIT 1;


-- Q01 | 관련 테이블 컬럼 존재 확인 (필수·선택; 누락 시 해당 쿼리 실행 금지)
--       dart_disclosures.message_html/telegram_message_id/is_fixture/parser_version/extracted_at,
--       dart_telegram_chunks.message_type, dart_raw_documents.partial/body_bytes 등 선택 컬럼 확인 포함
SELECT table_name, column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_schema = 'public'
  AND table_name IN ('dart_disclosures','dart_disclosure_issues','dart_raw_documents',
                     'dart_telegram_chunks','company_capital_events','company_bond_tranches',
                     'company_equity_baselines','dart_disclosure_extraction_corrections')
ORDER BY table_name, ordinal_position;


-- Q02 | 관련 테이블 존재·인덱스 목록 (누락 테이블은 해당 쿼리 skip)
SELECT c.relname AS table_name, c.relkind,
       i.indexname, i.indexdef
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace AND n.nspname = 'public'
LEFT JOIN pg_indexes i ON i.schemaname = 'public' AND i.tablename = c.relname
WHERE c.relname IN ('dart_disclosures','dart_disclosure_issues','dart_raw_documents',
                    'dart_telegram_chunks','company_capital_events','company_bond_tranches',
                    'company_equity_baselines','dart_disclosure_extraction_corrections')
ORDER BY c.relname, i.indexname;


-- Q03 | 테이블 크기·추정 행수 (pg_class 추정치 — 스캔 없음)
SELECT relname,
       reltuples::bigint AS est_rows,
       pg_size_pretty(pg_total_relation_size(oid)) AS total_size,
       pg_size_pretty(pg_relation_size(oid))       AS main_size
FROM pg_class
WHERE relnamespace = 'public'::regnamespace
  AND relname IN ('dart_disclosures','dart_disclosure_issues','dart_raw_documents',
                  'dart_telegram_chunks','company_capital_events','company_bond_tranches',
                  'company_equity_baselines','dart_disclosure_extraction_corrections')
ORDER BY relname;


-- Q04 | dart_disclosures 정확 행수·is_fixture 분포 (승인 후 1회만; 예상 17,401의 10배 이상/절반 이하 → 중단·보고)
--      ※ 예상과 크게 다르면 이후 어떤 Q-K*도 실행하지 않는다.
SELECT count(*)                                          AS total_rows,
       count(*) FILTER (WHERE is_fixture)                AS fixture_rows,
       count(*) FILTER (WHERE NOT is_fixture)            AS real_rows,
       count(*) FILTER (WHERE NOT is_fixture
                          AND jsonb_typeof(extracted) = 'object'
                          AND extracted <> '{}'::jsonb)  AS u0_rows,
       min(id) AS min_id, max(id) AS max_id
FROM public.dart_disclosures;


-- Q06 | dart_disclosure_issues 분포·hold 상위 (인덱스 (severity, source) 사용; 스캔 없음)
SELECT source, severity, code, count(*) AS issue_rows, count(DISTINCT receipt_no) AS receipts
FROM public.dart_disclosure_issues
GROUP BY 1,2,3
ORDER BY issue_rows DESC
LIMIT 500;
-- hold 상위 상세 (LIMIT 500)
SELECT receipt_no, source, code, field, severity, left(reason, 160) AS reason_head, updated_at
FROM public.dart_disclosure_issues
WHERE severity = 'hold'
ORDER BY updated_at DESC
LIMIT 500;


-- =====================================================================
-- 2. 공통 페이지 CTE 뼈대 (모든 Q-K* 쿼리 안에 같은 형태로 포함)
-- =====================================================================
-- WITH page AS (
--   SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category, d.category_code,
--          d.status, d.is_chain_latest, d.parser_version, d.extracted_at, d.sent_at,
--          d.message_html, d.extracted
--   FROM public.dart_disclosures d
--   WHERE d.id > :page_start AND d.id <= :page_end
--     AND d.is_fixture = false
--     AND jsonb_typeof(d.extracted) = 'object'
--   ORDER BY d.id
--   LIMIT 2000
-- ),
-- f AS ( ... 페이지 컬럼 + jsonb 숫자 안전 캐스팅 + LATERAL 배열 집계 ... )
-- SELECT ... FROM f WHERE ... ORDER BY id LIMIT 5000;
--
-- 안전 캐스팅 규칙: CASE WHEN jsonb_typeof(x)='number' THEN (x)::numeric END
--   (문자열·null·키 부재는 NULL. 0으로 대체 금지)
-- 단위 배율(10^k, ±2%): r>0 AND abs(ln(r)/ln(10)-round(ln(r)/ln(10))) < 0.01 AND round(...) <> 0
-- =====================================================================


-- =====================================================================
-- 3. L1 유형별 스크리닝 (K01~K09)
-- =====================================================================


-- Q01b | [v2 신규] 변경 감지 컬럼 존재 판정 (1행) — has_extracted_updated_at=false 면 실행 중단·보고(필수 컬럼)
-- ---------------------------------------------------------------------
SELECT bool_or(column_name = 'extracted_updated_at') AS has_extracted_updated_at,
       bool_or(column_name = 'extracted_at')         AS has_extracted_at,
       bool_or(column_name = 'created_at')           AS has_created_at
FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = 'dart_disclosures';


-- =====================================================================
-- 2. 공통 페이지 계약 v2 (모든 페이지형 SQL 에 동일 적용)
-- =====================================================================
-- 계약 불변식(C-01 ~ C-08):
--   C-01 page CTE 는 `AS MATERIALIZED` 이고 `is_fixture = false` 전체(비객체 포함)를 `:page_size` 로 자른다.
--   C-02 page_meta 는 항상 정확히 1행을 반환하고 scanned_count / scanned_min_id / scanned_max_id /
--        u0_rows / non_object_rows / page_max_change_marker / page_queried_at 를 포함한다.
--   C-03 규칙 평가는 u0(객체 & '{}' 아님)에만 적용한다. 비객체·빈 객체는 Q-K00-01 이 분류한다.
--   C-04 findings 는 상한 없이 정의하고, capped_findings 가 `finding_ord <= :finding_cap + 1` 로 자른다.
--   C-05 최종 SELECT 는 `FROM page_meta m LEFT JOIN capped_findings cf ON true` 로 page_meta 를 보존한다.
--        (findings 0건 → finding_ord IS NULL 인 1행. finding_total=0, truncated=false.)
--   C-06 finding_total(정확 수)과 truncated(finding_total > :finding_cap)를 반환한다.
--        truncated=true 페이지는 '미완료'다: 커서를 진행하지 않고 같은 범위를 재분할한다.
--   C-07 커서 진행·종료는 오직 scanned_count / scanned_max_id / :fixed_upper_id 만 사용한다.
--        finding_count 는 절대 커서/종료 조건이 아니다(실행기 advance_cursor).
--   C-08 한 페이지 스텝의 모든 페이지형 SQL 은 동일한 (cursor_id, fixed_upper_id, page_size) 를 쓰고
--        서로 같은 scanned_count / scanned_min_id / scanned_max_id 를 반환해야 한다(다르면 META_MISMATCH).
--
-- 템플릿(참조 — 이 파일의 모든 페이지형 쿼리가 같은 골격):
--   WITH page AS MATERIALIZED (
--     SELECT d.id, d.receipt_no, ..., d.extracted, d.extracted_updated_at, d.created_at
--     FROM public.dart_disclosures d
--     WHERE d.id > :cursor_id AND d.id <= :fixed_upper_id AND d.is_fixture = false
--       AND (CASE WHEN NULLIF(:recheck_ids,'') IS NULL THEN true
--                 ELSE d.id = ANY(string_to_array(:recheck_ids, ',')::bigint[]) END)
--     ORDER BY d.id LIMIT :page_size
--   ),
--   page_meta AS (SELECT count(*) AS scanned_count, min(id) AS scanned_min_id,
--                        max(id) AS scanned_max_id, ... FROM page),
--   u0 AS (SELECT * FROM page WHERE jsonb_typeof(extracted)='object' AND extracted <> '{}'::jsonb),
--   <규칙 CTE 체인: f, r, s, g ... (page → u0)>
--   findings AS (<규칙 최종 SELECT — ORDER BY/LIMIT 없음>),
--   bounded_findings AS (SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord FROM findings f),
--   capped_findings AS (SELECT * FROM bounded_findings WHERE finding_ord <= :finding_cap + 1)
--   SELECT m.scanned_count, ..., (SELECT count(*) FROM bounded_findings) AS finding_total,
--          ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated, cf.*
--   FROM page_meta m LEFT JOIN capped_findings cf ON true ORDER BY cf.finding_ord;
--
-- 실행기(참조 구현: population_scanner.py)의 페이지 스텝:
--   1. 모든 페이지형 쿼리를 같은 (:cursor_id, :fixed_upper_id, :page_size, :recheck_ids) 로 실행
--   2. 각 결과의 page_meta 동일성 검증(META_MISMATCH 시 중단)
--   3. 어느 하나라도 truncated=true → 페이지 스텝 폐기, page_size 절반으로 같은 cursor 재분할
--   4. 타임아웃 → 페이지 스텝 폐기, page_size=500→100 1~2회 재시도, 재실패 시 INCOMPLETE 중단
--   5. 전부 성공 → findings 저장(페이지 시각·cursor 기록), cursor = scanned_max_id 로 전진
--   6. scanned_count == 0 인 터미널 스텝을 받으면 스캔 종료
--   7. Q-CHANGE-01·Q-RECON-01/02 로 변경·누락 검증 → classify_consistency 로 verdict 결정
-- =====================================================================


-- =====================================================================
-- 3. L1 페이지형 쿼리 v2 (공통 계약 적용 — 페이지 루프 전용)
-- =====================================================================


-- Q-K00-01 | [v2 신규 · 공통 계약] extracted JSON 형상 전수 분류 (EXT-P0B-05)
--            page_meta 에 형상별 카운트를 항상 반환한다(후보 0건 페이지에서도 메타 반환).
--            findings: 비정상 형상(SQL NULL·JSON null·array·string·number·boolean·빈 객체·미지 키 객체)만.
--            ※ v1 Q05(페이지 범위 프로파일)를 대체한다.
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.title, d.category_code, d.status,
         d.parser_version, d.extracted_at, d.sent_at, d.extracted,
         d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE extracted IS NOT NULL AND jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at,
         count(*) FILTER (WHERE extracted IS NULL) AS sql_null_rows,
         count(*) FILTER (WHERE extracted IS NOT NULL AND jsonb_typeof(extracted) = 'null') AS json_null_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'array') AS json_array_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'string') AS json_string_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'number') AS json_number_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'boolean') AS json_boolean_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted = '{}'::jsonb) AS object_empty_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
                            AND NOT (extracted ?| ARRAY['category', 'receiptNo', 'fieldSources', 'corpName', 'stockCode', 'corporateEntities', 'corporateOwners', 'subsidiaryContext', 'exchangeTarget', 'exchangeTargetPrice', 'exchangeTargetName', 'equityStockKind', 'underlyingIssue', 'hasPriceDeclineRefixing', 'exactIssuanceName', 'issueRound', 'originalDisclosureDate', 'gateIssues', 'correctionReason', 'receiptTime', 'correctionItems', 'fundingAmount', 'marketCapRatio', 'issuePrice', 'referencePrice', 'disclosedDiscountRate', 'conversionPrice', 'conversionPriceHistory', 'lowestAdjustmentPrice', 'premiumRate', 'subscribers', 'lockupPeriod', 'bondRestriction', 'maturityRate', 'couponRate', 'conversionPeriod', 'conversionAmount', 'conversionMarketCapRatio', 'conversionExercise', 'currentPrice', 'currentPriceSource', 'currentPriceAsOf', 'discountPremiumRate', 'originalDisclosurePrice', 'originalDiscountPremiumRate', 'newShares', 'shareCancellation', 'treasuryShare', 'preferredStockTerms', 'mergerCompletion', 'withdrawalTarget', 'treasuryShareAcquiredShares', 'treasuryShareDisposedShares', 'treasuryShareDate', 'newShareListingDate', 'bondListingDate', 'mergerAdjustment', 'postMergerAdjustment', 'invariants', 'corporateAction', 'convertibleSharesBefore', 'shareholderSubscriptionPeriod', 'publicSubscriptionPeriod', 'newShareAllotmentDate', 'pricingDate', 'issuanceMethod', 'stockPledgeRisk', 'existingShares', 'dilutionRate', 'dilutionRatePostIssuance', 'disclosedDilutionRate', 'disclosedDilutionRatePostIssuance', 'paymentDate', 'disposalDate', 'disposalEndDate', 'disposalPeriodText', 'maturityDate', 'interestPaymentMethod', 'currency', 'exchangeRate', 'foreignAmount', 'borrowingTerms', 'useOfFundsItems', 'convertibleBondRights', 'useOfFundsTranches', 'useOfFunds', 'recipientDetails', 'recipientTableRejected', 'companyExecutives', 'outstandingBonds', 'outstandingBondsAsOf', 'outstandingBondsInheritedFrom', 'issuanceResult', 'treasuryBondSale', 'treasuryBondAcquisition', 'callOption', 'putOption', 'refixing', 'delayHistory', 'totalOverhang', 'isWithdrawal', 'withdrawalReason', 'priceAdjustment', 'priceAdjustments', 'priceAdjustmentNotice', 'priceAdjustmentAppliedAt', 'callOptionDesignation', 'relatedDisclosures', 'inheritedFromRceptNo', 'amountStatus', 'amountCandidates', 'recipientProjectionMarker', 'extractedDocumentId', 'extractedEventId', 'extractedTemporalRole', 'roundProvenance']::text[])) AS object_unknown_keys_rows,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
                            AND (extracted ?| ARRAY['category', 'receiptNo', 'fieldSources', 'corpName', 'stockCode', 'corporateEntities', 'corporateOwners', 'subsidiaryContext', 'exchangeTarget', 'exchangeTargetPrice', 'exchangeTargetName', 'equityStockKind', 'underlyingIssue', 'hasPriceDeclineRefixing', 'exactIssuanceName', 'issueRound', 'originalDisclosureDate', 'gateIssues', 'correctionReason', 'receiptTime', 'correctionItems', 'fundingAmount', 'marketCapRatio', 'issuePrice', 'referencePrice', 'disclosedDiscountRate', 'conversionPrice', 'conversionPriceHistory', 'lowestAdjustmentPrice', 'premiumRate', 'subscribers', 'lockupPeriod', 'bondRestriction', 'maturityRate', 'couponRate', 'conversionPeriod', 'conversionAmount', 'conversionMarketCapRatio', 'conversionExercise', 'currentPrice', 'currentPriceSource', 'currentPriceAsOf', 'discountPremiumRate', 'originalDisclosurePrice', 'originalDiscountPremiumRate', 'newShares', 'shareCancellation', 'treasuryShare', 'preferredStockTerms', 'mergerCompletion', 'withdrawalTarget', 'treasuryShareAcquiredShares', 'treasuryShareDisposedShares', 'treasuryShareDate', 'newShareListingDate', 'bondListingDate', 'mergerAdjustment', 'postMergerAdjustment', 'invariants', 'corporateAction', 'convertibleSharesBefore', 'shareholderSubscriptionPeriod', 'publicSubscriptionPeriod', 'newShareAllotmentDate', 'pricingDate', 'issuanceMethod', 'stockPledgeRisk', 'existingShares', 'dilutionRate', 'dilutionRatePostIssuance', 'disclosedDilutionRate', 'disclosedDilutionRatePostIssuance', 'paymentDate', 'disposalDate', 'disposalEndDate', 'disposalPeriodText', 'maturityDate', 'interestPaymentMethod', 'currency', 'exchangeRate', 'foreignAmount', 'borrowingTerms', 'useOfFundsItems', 'convertibleBondRights', 'useOfFundsTranches', 'useOfFunds', 'recipientDetails', 'recipientTableRejected', 'companyExecutives', 'outstandingBonds', 'outstandingBondsAsOf', 'outstandingBondsInheritedFrom', 'issuanceResult', 'treasuryBondSale', 'treasuryBondAcquisition', 'callOption', 'putOption', 'refixing', 'delayHistory', 'totalOverhang', 'isWithdrawal', 'withdrawalReason', 'priceAdjustment', 'priceAdjustments', 'priceAdjustmentNotice', 'priceAdjustmentAppliedAt', 'callOptionDesignation', 'relatedDisclosures', 'inheritedFromRceptNo', 'amountStatus', 'amountCandidates', 'recipientProjectionMarker', 'extractedDocumentId', 'extractedEventId', 'extractedTemporalRole', 'roundProvenance']::text[])) AS object_known_rows
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
findings AS (
  SELECT p.id, p.receipt_no, p.title, p.category_code, p.status, p.parser_version, p.extracted_at,
         CASE
           WHEN p.extracted IS NULL THEN 'sql_null'
           WHEN jsonb_typeof(p.extracted) = 'null' THEN 'json_null'
           WHEN jsonb_typeof(p.extracted) = 'array' THEN 'json_array'
           WHEN jsonb_typeof(p.extracted) = 'string' THEN 'json_string'
           WHEN jsonb_typeof(p.extracted) = 'number' THEN 'json_number'
           WHEN jsonb_typeof(p.extracted) = 'boolean' THEN 'json_boolean'
           WHEN p.extracted = '{}'::jsonb THEN 'object_empty'
           WHEN NOT (p.extracted ?| ARRAY['category', 'receiptNo', 'fieldSources', 'corpName', 'stockCode', 'corporateEntities', 'corporateOwners', 'subsidiaryContext', 'exchangeTarget', 'exchangeTargetPrice', 'exchangeTargetName', 'equityStockKind', 'underlyingIssue', 'hasPriceDeclineRefixing', 'exactIssuanceName', 'issueRound', 'originalDisclosureDate', 'gateIssues', 'correctionReason', 'receiptTime', 'correctionItems', 'fundingAmount', 'marketCapRatio', 'issuePrice', 'referencePrice', 'disclosedDiscountRate', 'conversionPrice', 'conversionPriceHistory', 'lowestAdjustmentPrice', 'premiumRate', 'subscribers', 'lockupPeriod', 'bondRestriction', 'maturityRate', 'couponRate', 'conversionPeriod', 'conversionAmount', 'conversionMarketCapRatio', 'conversionExercise', 'currentPrice', 'currentPriceSource', 'currentPriceAsOf', 'discountPremiumRate', 'originalDisclosurePrice', 'originalDiscountPremiumRate', 'newShares', 'shareCancellation', 'treasuryShare', 'preferredStockTerms', 'mergerCompletion', 'withdrawalTarget', 'treasuryShareAcquiredShares', 'treasuryShareDisposedShares', 'treasuryShareDate', 'newShareListingDate', 'bondListingDate', 'mergerAdjustment', 'postMergerAdjustment', 'invariants', 'corporateAction', 'convertibleSharesBefore', 'shareholderSubscriptionPeriod', 'publicSubscriptionPeriod', 'newShareAllotmentDate', 'pricingDate', 'issuanceMethod', 'stockPledgeRisk', 'existingShares', 'dilutionRate', 'dilutionRatePostIssuance', 'disclosedDilutionRate', 'disclosedDilutionRatePostIssuance', 'paymentDate', 'disposalDate', 'disposalEndDate', 'disposalPeriodText', 'maturityDate', 'interestPaymentMethod', 'currency', 'exchangeRate', 'foreignAmount', 'borrowingTerms', 'useOfFundsItems', 'convertibleBondRights', 'useOfFundsTranches', 'useOfFunds', 'recipientDetails', 'recipientTableRejected', 'companyExecutives', 'outstandingBonds', 'outstandingBondsAsOf', 'outstandingBondsInheritedFrom', 'issuanceResult', 'treasuryBondSale', 'treasuryBondAcquisition', 'callOption', 'putOption', 'refixing', 'delayHistory', 'totalOverhang', 'isWithdrawal', 'withdrawalReason', 'priceAdjustment', 'priceAdjustments', 'priceAdjustmentNotice', 'priceAdjustmentAppliedAt', 'callOptionDesignation', 'relatedDisclosures', 'inheritedFromRceptNo', 'amountStatus', 'amountCandidates', 'recipientProjectionMarker', 'extractedDocumentId', 'extractedEventId', 'extractedTemporalRole', 'roundProvenance']::text[]) THEN 'object_unknown_keys'
           ELSE 'object_known'
         END AS shape_class,
         COALESCE(jsonb_typeof(p.extracted), 'sql_null') AS jsonb_type,
         (p.extracted IS NULL) AS is_sql_null,
         left(p.extracted::text, 120) AS extracted_head
  FROM page p
  WHERE p.extracted IS NULL
     OR jsonb_typeof(p.extracted) <> 'object'
     OR p.extracted = '{}'::jsonb
     OR NOT (p.extracted ?| ARRAY['category', 'receiptNo', 'fieldSources', 'corpName', 'stockCode', 'corporateEntities', 'corporateOwners', 'subsidiaryContext', 'exchangeTarget', 'exchangeTargetPrice', 'exchangeTargetName', 'equityStockKind', 'underlyingIssue', 'hasPriceDeclineRefixing', 'exactIssuanceName', 'issueRound', 'originalDisclosureDate', 'gateIssues', 'correctionReason', 'receiptTime', 'correctionItems', 'fundingAmount', 'marketCapRatio', 'issuePrice', 'referencePrice', 'disclosedDiscountRate', 'conversionPrice', 'conversionPriceHistory', 'lowestAdjustmentPrice', 'premiumRate', 'subscribers', 'lockupPeriod', 'bondRestriction', 'maturityRate', 'couponRate', 'conversionPeriod', 'conversionAmount', 'conversionMarketCapRatio', 'conversionExercise', 'currentPrice', 'currentPriceSource', 'currentPriceAsOf', 'discountPremiumRate', 'originalDisclosurePrice', 'originalDiscountPremiumRate', 'newShares', 'shareCancellation', 'treasuryShare', 'preferredStockTerms', 'mergerCompletion', 'withdrawalTarget', 'treasuryShareAcquiredShares', 'treasuryShareDisposedShares', 'treasuryShareDate', 'newShareListingDate', 'bondListingDate', 'mergerAdjustment', 'postMergerAdjustment', 'invariants', 'corporateAction', 'convertibleSharesBefore', 'shareholderSubscriptionPeriod', 'publicSubscriptionPeriod', 'newShareAllotmentDate', 'pricingDate', 'issuanceMethod', 'stockPledgeRisk', 'existingShares', 'dilutionRate', 'dilutionRatePostIssuance', 'disclosedDilutionRate', 'disclosedDilutionRatePostIssuance', 'paymentDate', 'disposalDate', 'disposalEndDate', 'disposalPeriodText', 'maturityDate', 'interestPaymentMethod', 'currency', 'exchangeRate', 'foreignAmount', 'borrowingTerms', 'useOfFundsItems', 'convertibleBondRights', 'useOfFundsTranches', 'useOfFunds', 'recipientDetails', 'recipientTableRejected', 'companyExecutives', 'outstandingBonds', 'outstandingBondsAsOf', 'outstandingBondsInheritedFrom', 'issuanceResult', 'treasuryBondSale', 'treasuryBondAcquisition', 'callOption', 'putOption', 'refixing', 'delayHistory', 'totalOverhang', 'isWithdrawal', 'withdrawalReason', 'priceAdjustment', 'priceAdjustments', 'priceAdjustmentNotice', 'priceAdjustmentAppliedAt', 'callOptionDesignation', 'relatedDisclosures', 'inheritedFromRceptNo', 'amountStatus', 'amountCandidates', 'recipientProjectionMarker', 'extractedDocumentId', 'extractedEventId', 'extractedTemporalRole', 'roundProvenance']::text[])
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id, f.shape_class) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       m.sql_null_rows, m.json_null_rows, m.json_array_rows, m.json_string_rows,
       m.json_number_rows, m.json_boolean_rows, m.object_empty_rows,
       m.object_unknown_keys_rows, m.object_known_rows,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K00-02 | [v2 신규 · 공통 계약] 알려진 필드의 구조 이상(JSON 타입 불일치) 분류 (EXT-P0B-05)
--            객체(extracted) 이면서 known 키가 있는 행(u0)에 한해, 선언된 타입과 다른 필드를 finding 으로.
--            page_meta 는 공통 계약과 동일하게 항상 반환한다(후보 0건 포함).
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.title, d.category_code, d.status,
         d.parser_version, d.extracted_at, d.sent_at, d.extracted,
         d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
field_checks(field_name, expected_type) AS (
  VALUES
  ('correctionItems', 'array'),
  ('conversionPriceHistory', 'array'),
  ('subscribers', 'array'),
  ('invariants', 'array'),
  ('useOfFundsItems', 'array'),
  ('useOfFundsTranches', 'array'),
  ('recipientDetails', 'array'),
  ('companyExecutives', 'array'),
  ('outstandingBonds', 'array'),
  ('priceAdjustments', 'array'),
  ('priceAdjustmentNotice', 'array'),
  ('relatedDisclosures', 'array'),
  ('gateIssues', 'array'),
  ('corporateOwners', 'array'),
  ('fieldSources', 'object'),
  ('corporateEntities', 'object'),
  ('underlyingIssue', 'object'),
  ('conversionExercise', 'object'),
  ('shareCancellation', 'object'),
  ('treasuryShare', 'object'),
  ('preferredStockTerms', 'object'),
  ('mergerCompletion', 'object'),
  ('withdrawalTarget', 'object'),
  ('mergerAdjustment', 'object'),
  ('postMergerAdjustment', 'object'),
  ('corporateAction', 'object'),
  ('borrowingTerms', 'object'),
  ('issuanceResult', 'object'),
  ('treasuryBondSale', 'object'),
  ('treasuryBondAcquisition', 'object'),
  ('callOption', 'object'),
  ('putOption', 'object'),
  ('refixing', 'object'),
  ('delayHistory', 'object'),
  ('totalOverhang', 'object'),
  ('priceAdjustment', 'object'),
  ('callOptionDesignation', 'object'),
  ('fundingAmount', 'number'),
  ('issuePrice', 'number'),
  ('referencePrice', 'number'),
  ('disclosedDiscountRate', 'number'),
  ('conversionPrice', 'number'),
  ('lowestAdjustmentPrice', 'number'),
  ('premiumRate', 'number'),
  ('conversionAmount', 'number'),
  ('conversionMarketCapRatio', 'number'),
  ('marketCapRatio', 'number'),
  ('newShares', 'number'),
  ('existingShares', 'number'),
  ('dilutionRate', 'number'),
  ('dilutionRatePostIssuance', 'number'),
  ('disclosedDilutionRate', 'number'),
  ('disclosedDilutionRatePostIssuance', 'number'),
  ('exchangeRate', 'number'),
  ('foreignAmount', 'number'),
  ('exchangeTargetPrice', 'number'),
  ('currentPrice', 'number'),
  ('originalDisclosurePrice', 'number'),
  ('originalDiscountPremiumRate', 'number'),
  ('discountPremiumRate', 'number'),
  ('treasuryShareAcquiredShares', 'number'),
  ('treasuryShareDisposedShares', 'number'),
  ('convertibleSharesBefore', 'number'),
  ('hasPriceDeclineRefixing', 'boolean'),
  ('convertibleBondRights', 'boolean'),
  ('recipientTableRejected', 'boolean'),
  ('isWithdrawal', 'boolean'),
  ('exactIssuanceName', 'string'),
  ('originalDisclosureDate', 'string'),
  ('issuanceMethod', 'string'),
  ('currency', 'string'),
  ('correctionReason', 'string'),
  ('outstandingBondsAsOf', 'string'),
  ('outstandingBondsInheritedFrom', 'string'),
  ('shareholderSubscriptionPeriod', 'string'),
  ('publicSubscriptionPeriod', 'string'),
  ('newShareAllotmentDate', 'string'),
  ('pricingDate', 'string'),
  ('newShareListingDate', 'string'),
  ('bondListingDate', 'string'),
  ('paymentDate', 'string'),
  ('maturityDate', 'string'),
  ('couponRate', 'string'),
  ('maturityRate', 'string'),
  ('conversionPeriod', 'string'),
  ('exchangeTarget', 'string'),
  ('exchangeTargetName', 'string')
),
findings AS (
  SELECT p.id, p.receipt_no, p.title, p.category_code, p.status, p.parser_version, p.extracted_at,
         c.field_name,
         c.expected_type,
         COALESCE(jsonb_typeof(p.extracted->c.field_name), '(absent)') AS actual_type
  FROM u0 p
  JOIN field_checks c ON true
  WHERE p.extracted ? c.field_name
    AND jsonb_typeof(p.extracted->c.field_name) <> 'null'
    AND jsonb_typeof(p.extracted->c.field_name) <> c.expected_type
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id, f.field_name) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K01-01 | K01 게이트 시드(unit_scale_suspect·amount_above_ceiling) + 소액/과대·게이트 미기록 조건
--            규칙: K01-R01, K01-R06  |  v2 공통 계약(page_meta LEFT JOIN) | finding_cap+1 · truncated
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    (p.title ~ '발행\s*결정|유상증자\s*결정|사채\s*발행|자기\s*전환사채\s*매도|증권\s*신고서') AS form_issuance,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    CASE WHEN jsonb_typeof(p.extracted->'issuePrice')='number' THEN (p.extracted->>'issuePrice')::numeric END AS issue_price,
    CASE WHEN jsonb_typeof(p.extracted->'dilutionRate')='number' THEN (p.extracted->>'dilutionRate')::numeric END AS dilution,
    EXISTS (SELECT 1 FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'gateIssues')='array' THEN p.extracted->'gateIssues' ELSE '[]'::jsonb END) g
            WHERE g->>'code' IN ('unit_scale_suspect','amount_above_ceiling')) AS gate_seed,
    EXISTS (SELECT 1 FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'gateIssues')='array' THEN p.extracted->'gateIssues' ELSE '[]'::jsonb END) g
            WHERE g->>'code' = 'unit_scale_suspect') AS gate_scale,
    EXISTS (SELECT 1 FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'gateIssues')='array' THEN p.extracted->'gateIssues' ELSE '[]'::jsonb END) g
            WHERE g->>'code' = 'amount_above_ceiling') AS gate_ceiling
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, form_issuance,
       funding, issue_price, dilution,
       CASE WHEN gate_seed THEN 'K01-R01' ELSE NULL END AS hit_gate,
       CASE WHEN (funding IS NOT NULL AND funding > 0 AND funding < 1000000 AND form_issuance)
              OR (funding IS NOT NULL AND funding > 100000000000000)
              OR (funding IS NOT NULL AND funding < 100000000 AND issue_price IS NOT NULL AND issue_price < 100)
            THEN 'K01-R06' ELSE NULL END AS hit_threshold,
       funding AS metric_funding, issue_price AS metric_issue_price
FROM f
WHERE gate_seed
   OR (funding IS NOT NULL AND funding > 0 AND funding < 1000000 AND form_issuance)
   OR (funding IS NOT NULL AND funding > 100000000000000)
   OR (funding IS NOT NULL AND funding < 100000000 AND issue_price IS NOT NULL AND issue_price < 100)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K01-02 | K01 funding / (issuePrice * newShares) 가 10^k(±2%) 배율
--            규칙: K01-R02
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    CASE WHEN jsonb_typeof(p.extracted->'issuePrice')='number' THEN (p.extracted->>'issuePrice')::numeric END AS issue_price,
    CASE WHEN jsonb_typeof(p.extracted->'newShares')='number' THEN (p.extracted->>'newShares')::numeric END AS new_shares
  FROM u0 p
),
r AS (
  SELECT f.*,
    CASE WHEN funding > 0 AND issue_price > 0 AND new_shares > 0
         THEN funding / (issue_price * new_shares) END AS ratio
  FROM f
),
s AS (
  SELECT r.*, CASE WHEN ratio > 0 THEN ln(ratio)/ln(10::numeric) END AS log10_ratio
  FROM r
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, funding, issue_price, new_shares,
       round(ratio, 6) AS ratio,
       round(log10_ratio, 4) AS log10_ratio
FROM s
WHERE log10_ratio IS NOT NULL
  AND abs(log10_ratio - round(log10_ratio)) < 0.01
  AND round(log10_ratio) <> 0
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K01-03 | K01 자금사용 합(useOfFundsItems 또는 useOfFundsTranches items 합) vs funding 10^k
--            규칙: K01-R03
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    fi.item_n, fi.amount_sum AS fund_amt_sum,
    tr.tranche_n, tr.amount_sum AS tranche_amt_sum
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT count(*) AS item_n,
           COALESCE(sum((e->>'amount')::numeric) FILTER (WHERE jsonb_typeof(e->'amount')='number'),0) AS amount_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'useOfFundsItems')='array' THEN p.extracted->'useOfFundsItems' ELSE '[]'::jsonb END) e
  ) fi ON true
  LEFT JOIN LATERAL (
    SELECT count(*) AS tranche_n,
           COALESCE(sum(x.amt),0) AS amount_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'useOfFundsTranches')='array' THEN p.extracted->'useOfFundsTranches' ELSE '[]'::jsonb END) t
    CROSS JOIN LATERAL (
      SELECT sum(CASE WHEN jsonb_typeof(i->'amount')='number' THEN (i->>'amount')::numeric END) AS amt
      FROM jsonb_array_elements(CASE WHEN jsonb_typeof(t->'items')='array' THEN t->'items' ELSE '[]'::jsonb END) i
    ) x
  ) tr ON true
),
r AS (
  SELECT f.*,
    CASE WHEN funding > 0 AND COALESCE(NULLIF(fund_amt_sum,0), NULLIF(tranche_amt_sum,0)) > 0
         THEN funding / COALESCE(NULLIF(fund_amt_sum,0), NULLIF(tranche_amt_sum,0)) END AS ratio
  FROM f
),
s AS (
  SELECT r.*, CASE WHEN ratio > 0 THEN ln(ratio)/ln(10::numeric) END AS log10_ratio
  FROM r
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, funding, fund_amt_sum, tranche_amt_sum, item_n, tranche_n,
       round(ratio, 6) AS ratio, round(log10_ratio, 4) AS log10_ratio
FROM s
WHERE log10_ratio IS NOT NULL
  AND abs(log10_ratio - round(log10_ratio)) < 0.01
  AND round(log10_ratio) <> 0
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K01-04 | K01 대상자 배정금액 합 vs funding 10^k
--            규칙: K01-R04
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    rec.n AS rec_n, rec.num_n AS rec_num_n, rec.amount_sum AS rec_amt_sum
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT count(*) AS n,
           count(*) FILTER (WHERE jsonb_typeof(e->'investmentAmount')='number') AS num_n,
           COALESCE(sum((e->>'investmentAmount')::numeric) FILTER (WHERE jsonb_typeof(e->'investmentAmount')='number'),0) AS amount_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
  ) rec ON true
),
r AS (
  SELECT f.*,
    CASE WHEN funding > 0 AND rec_n >= 1 AND rec_num_n = rec_n AND rec_amt_sum > 0
         THEN funding / rec_amt_sum END AS ratio
  FROM f
),
s AS (
  SELECT r.*, CASE WHEN ratio > 0 THEN ln(ratio)/ln(10::numeric) END AS log10_ratio
  FROM r
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, funding, rec_n, rec_num_n, rec_amt_sum,
       round(ratio, 6) AS ratio, round(log10_ratio, 4) AS log10_ratio
FROM s
WHERE log10_ratio IS NOT NULL
  AND abs(log10_ratio - round(log10_ratio)) < 0.01
  AND round(log10_ratio) <> 0
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K01-05 | K01 conversionAmount / conversionPrice vs 주식수 10^k
--            규칙: K01-R05
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'conversionAmount')='number' THEN (p.extracted->>'conversionAmount')::numeric END AS conv_amount,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN (p.extracted->>'conversionPrice')::numeric END AS conv_price,
    CASE WHEN jsonb_typeof(p.extracted->'conversionExercise'->'shares')='number' THEN (p.extracted->'conversionExercise'->>'shares')::numeric END AS ce_shares,
    ob.shares_sum AS ob_shares_sum
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT COALESCE(sum((e->>'convertibleShares')::numeric) FILTER (WHERE jsonb_typeof(e->'convertibleShares')='number'),0) AS shares_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'outstandingBonds')='array' THEN p.extracted->'outstandingBonds' ELSE '[]'::jsonb END) e
  ) ob ON true
),
r AS (
  SELECT f.*,
    COALESCE(ce_shares, NULLIF(ob_shares_sum,0)) AS shares_ref,
    CASE WHEN conv_amount > 0 AND conv_price > 0 THEN conv_amount / conv_price END AS implied_shares
  FROM f
),
s AS (
  SELECT r.*, CASE WHEN shares_ref > 0 THEN implied_shares / shares_ref END AS ratio
  FROM r
),
t AS (
  SELECT s.*, CASE WHEN ratio > 0 THEN ln(ratio)/ln(10::numeric) END AS log10_ratio
  FROM s
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, conv_amount, conv_price, ce_shares, ob_shares_sum, shares_ref,
       round(implied_shares, 2) AS implied_shares,
       round(ratio, 6) AS ratio, round(log10_ratio, 4) AS log10_ratio
FROM t
WHERE log10_ratio IS NOT NULL
  AND abs(log10_ratio - round(log10_ratio)) < 0.01
  AND round(log10_ratio) <> 0
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K01-06 | K01 외화 환산 불일치 (currency != KRW, foreignAmount*exchangeRate vs funding 배율)
--            규칙: K01-R07
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    CASE WHEN jsonb_typeof(p.extracted->'foreignAmount')='number' THEN (p.extracted->>'foreignAmount')::numeric END AS foreign_amount,
    CASE WHEN jsonb_typeof(p.extracted->'exchangeRate')='number' THEN (p.extracted->>'exchangeRate')::numeric END AS exchange_rate,
    COALESCE(p.extracted->>'currency','KRW') AS currency
  FROM u0 p
),
r AS (
  SELECT f.*,
    CASE WHEN foreign_amount > 0 AND exchange_rate > 0 THEN round(foreign_amount * exchange_rate) END AS expected_krw
  FROM f
),
s AS (
  SELECT r.*,
    CASE WHEN funding > 0 AND expected_krw > 0 THEN funding / expected_krw END AS ratio
  FROM r
),
t AS (
  SELECT s.*, CASE WHEN ratio > 0 THEN ln(ratio)/ln(10::numeric) END AS log10_ratio
  FROM s
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, currency, foreign_amount, exchange_rate, funding, expected_krw,
       round(ratio, 6) AS ratio,
       round(abs(funding - expected_krw) / NULLIF(funding,0), 5) AS rel_gap,
       round(log10_ratio, 4) AS log10_ratio
FROM t
WHERE currency <> 'KRW'
  AND funding > 0 AND expected_krw > 0
  AND abs(funding - expected_krw) / NULLIF(funding,0) > 0.01
  AND log10_ratio IS NOT NULL
  AND abs(log10_ratio - round(log10_ratio)) < 0.01
  AND round(log10_ratio) <> 0
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K01-07 | K01 disclosedDiscountRate vs (issuePrice-referencePrice)/referencePrice*100 괴리 (>5%p)
--            규칙: K01-R08 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'disclosedDiscountRate')='number' THEN (p.extracted->>'disclosedDiscountRate')::numeric END AS ddr,
    CASE WHEN jsonb_typeof(p.extracted->'issuePrice')='number' THEN (p.extracted->>'issuePrice')::numeric END AS issue_price,
    CASE WHEN jsonb_typeof(p.extracted->'referencePrice')='number' THEN (p.extracted->>'referencePrice')::numeric END AS ref_price
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, ddr, issue_price, ref_price,
       round(((issue_price - ref_price)/NULLIF(ref_price,0)*100)::numeric, 1) AS recomputed_rate,
       round(abs(ddr - round(((issue_price - ref_price)/NULLIF(ref_price,0)*100)::numeric,1)), 2) AS gap_pp
FROM f
WHERE ddr IS NOT NULL AND issue_price > 0 AND ref_price > 0
  AND abs(ddr - round(((issue_price - ref_price)/NULLIF(ref_price,0)*100)::numeric,1)) > 5
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K02-01 | K02 개인 investmentAmount > funding*1.005 또는 investmentRatio > 100
--            규칙: K02-R01 (A)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    (p.title ~ '발행\s*결정|유상증자\s*결정|사채\s*발행|자기\s*전환사채\s*매도|증권\s*신고서') AS form_issuance,
    rec.n AS rec_n, rec.max_amt, rec.max_ratio
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT count(*) AS n,
           max(CASE WHEN jsonb_typeof(e->'investmentAmount')='number' THEN (e->>'investmentAmount')::numeric END) AS max_amt,
           max(CASE WHEN jsonb_typeof(e->'investmentRatio')='number' THEN (e->>'investmentRatio')::numeric END) AS max_ratio
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
  ) rec ON true
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, form_issuance, funding, rec_n, max_amt, max_ratio,
       CASE WHEN funding > 0 THEN round(max_amt / funding, 4) END AS max_amt_over_funding
FROM f
WHERE rec_n >= 1 AND form_issuance
  AND ((funding > 0 AND max_amt IS NOT NULL AND max_amt > funding * 1.005)
       OR (max_ratio IS NOT NULL AND max_ratio > 100))
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K02-02 | K02 같은 investmentAmount를 서로 다른 이름 >=2명 공유 & (금액>=funding*0.5 또는 합>funding*1.02)
--            규칙: K02-R02 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    (p.title ~ '발행\s*결정|유상증자\s*결정|사채\s*발행|자기\s*전환사채\s*매도|증권\s*신고서') AS form_issuance,
    rec.n AS rec_n, rec.amount_sum AS rec_amt_sum,
    rep.repeated_groups, rep.max_repeated_amt, rep.max_names_sharing
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT count(*) AS n,
           COALESCE(sum((e->>'investmentAmount')::numeric) FILTER (WHERE jsonb_typeof(e->'investmentAmount')='number'),0) AS amount_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
  ) rec ON true
  LEFT JOIN LATERAL (
    SELECT count(*) AS repeated_groups, max(amt) AS max_repeated_amt, max(names_n) AS max_names_sharing
    FROM (
      SELECT (e->>'investmentAmount')::numeric AS amt,
             count(DISTINCT NULLIF(trim(e->>'name'),'')) AS names_n
      FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
      WHERE jsonb_typeof(e->'investmentAmount')='number'
      GROUP BY (e->>'investmentAmount')::numeric
      HAVING count(DISTINCT NULLIF(trim(e->>'name'),'')) >= 2
    ) g
  ) rep ON true
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, form_issuance, funding, rec_n, rec_amt_sum,
       repeated_groups, max_repeated_amt, max_names_sharing
FROM f
WHERE form_issuance AND repeated_groups >= 1 AND funding > 0
  AND (max_repeated_amt >= funding * 0.5 OR rec_amt_sum > funding * 1.02)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K02-03 | K02 대상자 합 > funding*3.0 (저장 가드 상한 300% 초과 잔존)
--            규칙: K02-R03 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    (p.title ~ '발행\s*결정|유상증자\s*결정|사채\s*발행|자기\s*전환사채\s*매도|증권\s*신고서') AS form_issuance,
    rec.n AS rec_n, rec.num_n AS rec_num_n, rec.amount_sum AS rec_amt_sum
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT count(*) AS n,
           count(*) FILTER (WHERE jsonb_typeof(e->'investmentAmount')='number') AS num_n,
           COALESCE(sum((e->>'investmentAmount')::numeric) FILTER (WHERE jsonb_typeof(e->'investmentAmount')='number'),0) AS amount_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
  ) rec ON true
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, form_issuance, funding, rec_n, rec_amt_sum,
       round(rec_amt_sum / NULLIF(funding,0), 4) AS sum_over_funding
FROM f
WHERE form_issuance AND funding > 0 AND rec_n >= 2 AND rec_num_n = rec_n AND rec_amt_sum > funding * 3.0
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K02-04 | K02 gateIssues recipient_sum_mismatch hold & checkedValue > funding*1.02
--            규칙: K02-R04 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding
  FROM u0 p
),
findings AS (
SELECT f.id, f.receipt_no, f.report_date, f.corp_name, f.title, f.category_code, f.status,
       f.parser_version, f.extracted_at, f.sent_at, f.funding,
       (g->>'checkedValue')::numeric AS checked_value
FROM f
CROSS JOIN LATERAL jsonb_array_elements(CASE WHEN jsonb_typeof(f.extracted->'gateIssues')='array' THEN f.extracted->'gateIssues' ELSE '[]'::jsonb END) g
WHERE g->>'code' = 'recipient_sum_mismatch'
  AND g->>'severity' = 'hold'
  AND jsonb_typeof(g->'checkedValue') = 'number'
  AND f.funding > 0
  AND (g->>'checkedValue')::numeric > f.funding * 1.02
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K03-01 | K03 gateIssues recipient_sum_mismatch hold & checkedValue < funding*0.98
--            규칙: K03-R01 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding
  FROM u0 p
),
findings AS (
SELECT f.id, f.receipt_no, f.report_date, f.corp_name, f.title, f.category_code, f.status,
       f.parser_version, f.extracted_at, f.sent_at, f.funding,
       (g->>'checkedValue')::numeric AS checked_value,
       left(g->>'reason', 160) AS reason_head
FROM f
CROSS JOIN LATERAL jsonb_array_elements(CASE WHEN jsonb_typeof(f.extracted->'gateIssues')='array' THEN f.extracted->'gateIssues' ELSE '[]'::jsonb END) g
WHERE g->>'code' = 'recipient_sum_mismatch'
  AND g->>'severity' = 'hold'
  AND jsonb_typeof(g->'checkedValue') = 'number'
  AND f.funding > 0
  AND (g->>'checkedValue')::numeric < f.funding * 0.98
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K03-02 | K03 합계 부족(부분/공모 설명 없는 발행 결정) + 표거부 라벨
--            규칙: K03-R02 (C), K03-R06 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    (p.title ~ '발행\s*결정|유상증자\s*결정|사채\s*발행|자기\s*전환사채\s*매도|증권\s*신고서') AS form_issuance,
    COALESCE(p.extracted->>'issuanceMethod','') AS issuance_method,
    (COALESCE(p.extracted->>'recipientTableRejected','false') = 'true') AS recipient_table_rejected,
    rec.n AS rec_n, rec.num_n AS rec_num_n, rec.amount_sum AS rec_amt_sum
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT count(*) AS n,
           count(*) FILTER (WHERE jsonb_typeof(e->'investmentAmount')='number') AS num_n,
           COALESCE(sum((e->>'investmentAmount')::numeric) FILTER (WHERE jsonb_typeof(e->'investmentAmount')='number'),0) AS amount_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
  ) rec ON true
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, form_issuance, funding, rec_n, rec_amt_sum, recipient_table_rejected,
       CASE WHEN recipient_table_rejected THEN 'K03-R06'
            WHEN form_issuance AND funding > 0 AND rec_n >= 1 AND rec_num_n = rec_n
                 AND rec_amt_sum < funding * 0.98
                 AND issuance_method !~ '공모'
                 AND title !~ '공모|주주배정|주주우선공모'
                 AND NOT recipient_table_rejected THEN 'K03-R02'
       END AS rule_hit
FROM f
WHERE recipient_table_rejected
   OR (form_issuance AND funding > 0 AND rec_n >= 1 AND rec_num_n = rec_n
       AND rec_amt_sum < funding * 0.98
       AND issuance_method !~ '공모'
       AND title !~ '공모|주주배정|주주우선공모')
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K04-01 | K04 지분 공모 서식 + 사채 조건/명칭 (K06-R07 공용)
--            규칙: K04-R01, K06-R07 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    (p.title ~ '증권\s*신고서\s*\(\s*지분증권|유상증자|주주\s*배정|주주\s*우선\s*공모') AS equity_word,
    (p.title ~ '전환사채|신주인수권부사채|교환사채|전환우선주|상환전환우선주|신종자본증권|사채권\s*발행') AS debt_word,
    COALESCE(p.extracted->>'exactIssuanceName','') AS exact_issuance_name,
    CASE WHEN jsonb_typeof(p.extracted->'couponRate')='string' AND length(p.extracted->>'couponRate')>0 THEN true ELSE false END AS has_coupon,
    CASE WHEN jsonb_typeof(p.extracted->'maturityRate')='string' AND length(p.extracted->>'maturityRate')>0 THEN true ELSE false END AS has_maturity_rate,
    CASE WHEN jsonb_typeof(p.extracted->'lowestAdjustmentPrice')='number' THEN true ELSE false END AS has_floor,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPeriod')='string' AND length(p.extracted->>'conversionPeriod')>0 THEN true ELSE false END AS has_conv_period,
    CASE WHEN jsonb_typeof(p.extracted->'conversionAmount')='number' THEN true ELSE false END AS has_conv_amount,
    (NULLIF(p.extracted->'callOption','null'::jsonb) IS NOT NULL) AS has_call_option,
    (NULLIF(p.extracted->'refixing','null'::jsonb) IS NOT NULL) AS has_refixing
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, exact_issuance_name,
       has_coupon, has_maturity_rate, has_floor, has_conv_period, has_conv_amount, has_call_option, has_refixing
FROM f
WHERE equity_word AND NOT debt_word
  AND (has_coupon OR has_maturity_rate OR has_floor OR has_conv_period OR has_conv_amount
       OR has_call_option OR has_refixing
       OR exact_issuance_name ~ '사채|전환사채|신주인수권')
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K04-02 | K04 회차 개념 없는 서식 + issueRound
--            규칙: K04-R02 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    COALESCE(p.extracted->>'issueRound','') AS issue_round,
    (p.title ~ '증권\s*신고서\s*\(\s*지분증권|유상증자\s*결정|제3자\s*배정|주주\s*배정|일반\s*공모') AS equity_no_round_form
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, issue_round, equity_no_round_form
FROM f
WHERE equity_no_round_form AND issue_round <> ''
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K04-03 | K04 convertibleBondRights=false + 과거 전환값 잔존
--            규칙: K04-R04 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    (p.extracted->>'convertibleBondRights') AS cb_rights,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN true ELSE false END AS has_conv_price,
    CASE WHEN jsonb_typeof(p.extracted->'lowestAdjustmentPrice')='number' THEN true ELSE false END AS has_floor,
    CASE WHEN jsonb_typeof(p.extracted->'newShares')='number' THEN true ELSE false END AS has_new_shares,
    CASE WHEN jsonb_typeof(p.extracted->'dilutionRate')='number' THEN true ELSE false END AS has_dilution,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPeriod')='string' AND length(p.extracted->>'conversionPeriod')>0 THEN true ELSE false END AS has_conv_period
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, has_conv_price, has_floor, has_new_shares, has_dilution, has_conv_period
FROM f
WHERE cb_rights = 'false'
  AND (has_conv_price OR has_floor OR has_new_shares OR has_dilution OR has_conv_period)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K04-04 | K04 상속(outstandingBondsInheritedFrom)·정정(originalDisclosureDate+correctionItems) 앵커
--            규칙: K04-R05 (C), K04-R06 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    COALESCE(p.extracted->>'outstandingBondsInheritedFrom','') AS inherited_from,
    COALESCE(p.extracted->>'originalDisclosureDate','') AS original_disclosure_date,
    CASE WHEN jsonb_typeof(p.extracted->'correctionItems')='array'
          THEN jsonb_array_length(p.extracted->'correctionItems') ELSE 0 END AS correction_items_n
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, inherited_from, original_disclosure_date, correction_items_n,
       CASE WHEN inherited_from <> '' THEN 'K04-R05'
            WHEN original_disclosure_date <> '' AND correction_items_n > 0 THEN 'K04-R06' END AS anchor_hit
FROM f
WHERE inherited_from <> ''
   OR (original_disclosure_date <> '' AND correction_items_n > 0)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K05-01 | K05 회차 토큰 불일치(issueRound vs 정확명/조정/미상환/행사/합병 조정)
--            규칙: K05-R01, K05-R03, K05-R04 (B); K04-R03 (B) 공용
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    substring(COALESCE(p.extracted->>'issueRound','') from '([0-9]+)') AS issue_round_digits,
    substring(COALESCE(p.extracted->>'exactIssuanceName','') from '제\s*([0-9]+)\s*회') AS exact_round_digits,
    substring(COALESCE(p.extracted->'priceAdjustment'->>'issueRound','') from '([0-9]+)') AS pa_scalar_round,
    rd.rounds AS rounds
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT array_agg(DISTINCT rn) FILTER (WHERE rn IS NOT NULL) AS rounds
    FROM (
      SELECT substring(e->>'issueRound' from '([0-9]+)') AS rn
      FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'priceAdjustments')='array' THEN p.extracted->'priceAdjustments' ELSE '[]'::jsonb END) e
      UNION ALL
      SELECT substring(e->>'round' from '([0-9]+)') AS rn
      FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'priceAdjustmentNotice')='array' THEN p.extracted->'priceAdjustmentNotice' ELSE '[]'::jsonb END) e
      UNION ALL
      SELECT substring(e->>'round' from '([0-9]+)') AS rn
      FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'conversionExercise'->'rounds')='array' THEN p.extracted->'conversionExercise'->'rounds' ELSE '[]'::jsonb END) e
      UNION ALL
      SELECT substring(e->>'name' from '제\s*([0-9]+)\s*회') AS rn
      FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'outstandingBonds')='array' THEN p.extracted->'outstandingBonds' ELSE '[]'::jsonb END) e
      UNION ALL
      SELECT substring((e->>'round') from '([0-9]+)') AS rn
      FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'mergerAdjustment'->'rows')='array' THEN p.extracted->'mergerAdjustment'->'rows' ELSE '[]'::jsonb END) e
    ) z
  ) rd ON true
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, issue_round_digits, exact_round_digits, pa_scalar_round, rounds,
       CASE
         WHEN issue_round_digits IS NOT NULL AND exact_round_digits IS NOT NULL AND issue_round_digits <> exact_round_digits THEN 'K05-R03/K04-R03'
         WHEN issue_round_digits IS NOT NULL AND pa_scalar_round IS NOT NULL AND issue_round_digits <> pa_scalar_round THEN 'K05-R04'
         WHEN issue_round_digits IS NOT NULL AND COALESCE(array_length(rounds,1),0) >= 2
              AND NOT (issue_round_digits = ANY(COALESCE(rounds, ARRAY[]::text[]))) THEN 'K05-R01'
       END AS rule_hit
FROM f
WHERE (issue_round_digits IS NOT NULL AND exact_round_digits IS NOT NULL AND issue_round_digits <> exact_round_digits)
   OR (issue_round_digits IS NOT NULL AND pa_scalar_round IS NOT NULL AND issue_round_digits <> pa_scalar_round)
   OR (issue_round_digits IS NOT NULL AND COALESCE(array_length(rounds,1),0) >= 2
       AND NOT (issue_round_digits = ANY(COALESCE(rounds, ARRAY[]::text[]))))
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K05-02 | K05 제목의 제N회 vs issueRound 불일치
--            규칙: K05-R02 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    substring(p.title from '제\s*([0-9]+)\s*회') AS title_round_digits,
    substring(COALESCE(p.extracted->>'issueRound','') from '([0-9]+)') AS issue_round_digits
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, title_round_digits, issue_round_digits
FROM f
WHERE title_round_digits IS NOT NULL AND issue_round_digits IS NOT NULL
  AND title_round_digits <> issue_round_digits
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K05-03 | K05 outstandingBonds의 다른 회차 conversionPrice와 현재 conversionPrice가 같음
--            규칙: K05-R05 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN (p.extracted->>'conversionPrice')::numeric END AS conv_price,
    substring(COALESCE(p.extracted->>'issueRound','') from '([0-9]+)') AS issue_round_digits,
    obx.other_round_prices
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT array_agg(DISTINCT (e->>'conversionPrice')::numeric) FILTER (WHERE jsonb_typeof(e->'conversionPrice')='number') AS other_round_prices
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'outstandingBonds')='array' THEN p.extracted->'outstandingBonds' ELSE '[]'::jsonb END) e
    WHERE substring(COALESCE(e->>'name','') from '제\s*([0-9]+)\s*회') IS NOT NULL
      AND substring(COALESCE(e->>'name','') from '제\s*([0-9]+)\s*회') <> COALESCE(substring(COALESCE(p.extracted->>'issueRound','') from '([0-9]+)'), '~')
  ) obx ON true
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, issue_round_digits, conv_price, other_round_prices
FROM f
WHERE conv_price IS NOT NULL AND other_round_prices IS NOT NULL
  AND conv_price = ANY(other_round_prices)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K05-04 | K05 conversionExercise.rounds 다수 & 단수 amount가 어느 회차와도 불일치
--            규칙: K05-R07 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    ce.rounds_n, ce.amount_matches_any,
    CASE WHEN jsonb_typeof(p.extracted->'conversionExercise'->'amount')='number'
         THEN (p.extracted->'conversionExercise'->>'amount')::numeric END AS ce_amount
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT count(*) AS rounds_n,
           COALESCE(bool_or(
             CASE WHEN jsonb_typeof(e->'amount')='number'
                   AND jsonb_typeof(p.extracted->'conversionExercise'->'amount')='number'
                   AND (e->>'amount')::numeric = (p.extracted->'conversionExercise'->>'amount')::numeric
             THEN true ELSE false END), false) AS amount_matches_any
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'conversionExercise'->'rounds')='array' THEN p.extracted->'conversionExercise'->'rounds' ELSE '[]'::jsonb END) e
  ) ce ON true
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, rounds_n, ce_amount, amount_matches_any
FROM f
WHERE rounds_n >= 2 AND ce_amount IS NOT NULL AND NOT amount_matches_any
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K05-05 | K05 priceAdjustments 회차 중복/이상
--            규칙: K05-R08 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*, pa.pa_n, pa.pa_rounds_n
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT count(*) AS pa_n, count(DISTINCT NULLIF(trim(e->>'issueRound'),'')) AS pa_rounds_n
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'priceAdjustments')='array' THEN p.extracted->'priceAdjustments' ELSE '[]'::jsonb END) e
  ) pa ON true
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, pa_n, pa_rounds_n
FROM f
WHERE pa_n > 1 AND pa_rounds_n < pa_n
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K06-01 | K06 lowestAdjustmentPrice > conversionPrice
--            규칙: K06-R01 (B); K05-R06 (B) 공용
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN (p.extracted->>'conversionPrice')::numeric END AS conv_price,
    CASE WHEN jsonb_typeof(p.extracted->'lowestAdjustmentPrice')='number' THEN (p.extracted->>'lowestAdjustmentPrice')::numeric END AS floor_price
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, conv_price, floor_price
FROM f
WHERE conv_price IS NOT NULL AND floor_price IS NOT NULL AND floor_price > conv_price
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K06-02 | K06 lowestAdjustmentPrice ≈ issuePrice/referencePrice (±0.5%)
--            규칙: K06-R02 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'issuePrice')='number' THEN (p.extracted->>'issuePrice')::numeric END AS issue_price,
    CASE WHEN jsonb_typeof(p.extracted->'referencePrice')='number' THEN (p.extracted->>'referencePrice')::numeric END AS ref_price,
    CASE WHEN jsonb_typeof(p.extracted->'lowestAdjustmentPrice')='number' THEN (p.extracted->>'lowestAdjustmentPrice')::numeric END AS floor_price
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, floor_price, issue_price, ref_price
FROM f
WHERE floor_price > 0
  AND ((issue_price > 0 AND abs(floor_price - issue_price) / NULLIF(issue_price,0) <= 0.005)
       OR (ref_price > 0 AND abs(floor_price - ref_price) / NULLIF(ref_price,0) <= 0.005))
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K06-03 | K06 conversionPrice / referencePrice 가 역할 배율(0.7·0.8·0.85·0.9·1.0·1.3) ±0.5%
--            규칙: K06-R03 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN (p.extracted->>'conversionPrice')::numeric END AS conv_price,
    CASE WHEN jsonb_typeof(p.extracted->'referencePrice')='number' THEN (p.extracted->>'referencePrice')::numeric END AS ref_price,
    COALESCE((p.extracted->>'hasPriceDeclineRefixing')='true', false) AS has_refixing_flag,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPriceHistory')='array' THEN jsonb_array_length(p.extracted->'conversionPriceHistory') ELSE 0 END AS history_n
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, conv_price, ref_price, has_refixing_flag, history_n,
       round(conv_price / NULLIF(ref_price,0), 4) AS ratio
FROM f
WHERE conv_price > 0 AND ref_price > 0
  AND (has_refixing_flag OR history_n > 0)
  AND EXISTS (SELECT 1 FROM unnest(ARRAY[0.7,0.8,0.85,0.9,1.0,1.3]::numeric[]) AS k(val)
              WHERE abs(conv_price / NULLIF(ref_price,0) - k.val) / k.val <= 0.005)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K06-04 | K06 가액조정 안내 공시의 conversionPrice가 priceAdjustments.after(최종)/priceAdjustment.after와 다름
--            규칙: K06-R04 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    (p.title ~ '(전환|행사|교환)가액\s*의?\s*조정') AS is_adjustment_notice,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN (p.extracted->>'conversionPrice')::numeric END AS conv_price,
    CASE WHEN jsonb_typeof(p.extracted->'priceAdjustment'->'after')='number' THEN (p.extracted->'priceAdjustment'->>'after')::numeric END AS pa_scalar_after,
    pa_last.after_val AS pa_last_after
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT (t.e->>'after')::numeric AS after_val
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'priceAdjustments')='array' THEN p.extracted->'priceAdjustments' ELSE '[]'::jsonb END) WITH ORDINALITY AS t(e, ord)
    WHERE jsonb_typeof(t.e->'after')='number'
    ORDER BY t.ord DESC
    LIMIT 1
  ) pa_last ON true
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, conv_price, pa_last_after, pa_scalar_after
FROM f
WHERE is_adjustment_notice AND conv_price IS NOT NULL
  AND COALESCE(pa_last_after, pa_scalar_after) IS NOT NULL
  AND conv_price <> COALESCE(pa_last_after, pa_scalar_after)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K06-05 | K06 conversionPriceHistory 비어있지 않고 conversionPrice가 그 안에 없음
--            규칙: K06-R05 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN (p.extracted->>'conversionPrice')::numeric END AS conv_price,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPriceHistory')='array' THEN jsonb_array_length(p.extracted->'conversionPriceHistory') ELSE 0 END AS history_n
  FROM u0 p
),
findings AS (
SELECT f.id, f.receipt_no, f.report_date, f.corp_name, f.title, f.category_code, f.status,
       f.parser_version, f.extracted_at, f.sent_at, f.conv_price, f.history_n
FROM f
WHERE f.conv_price IS NOT NULL AND f.history_n > 0
  AND NOT EXISTS (
    SELECT 1 FROM jsonb_array_elements(CASE WHEN jsonb_typeof(f.extracted->'conversionPriceHistory')='array' THEN f.extracted->'conversionPriceHistory' ELSE '[]'::jsonb END) h
    WHERE jsonb_typeof(h)='number' AND (h #>> '{}')::numeric = f.conv_price
  )
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K06-06 | K06 disclosedDiscountRate vs 재계산 괴리 / discountPremiumRate vs referencePrice·currentPrice 괴리
--            규칙: K06-R06 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'disclosedDiscountRate')='number' THEN (p.extracted->>'disclosedDiscountRate')::numeric END AS ddr,
    CASE WHEN jsonb_typeof(p.extracted->'discountPremiumRate')='number' THEN (p.extracted->>'discountPremiumRate')::numeric END AS dpr,
    CASE WHEN jsonb_typeof(p.extracted->'issuePrice')='number' THEN (p.extracted->>'issuePrice')::numeric END AS issue_price,
    CASE WHEN jsonb_typeof(p.extracted->'referencePrice')='number' THEN (p.extracted->>'referencePrice')::numeric END AS ref_price,
    CASE WHEN jsonb_typeof(p.extracted->'currentPrice')='number' THEN (p.extracted->>'currentPrice')::numeric END AS current_price
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, ddr, dpr, issue_price, ref_price, current_price,
       CASE WHEN ref_price > 0 AND issue_price > 0 THEN round(((issue_price - ref_price)/NULLIF(ref_price,0)*100)::numeric,1) END AS ddr_recomputed,
       CASE WHEN ref_price > 0 AND current_price > 0 THEN round((((ref_price/NULLIF(current_price,0))-1)*100)::numeric,2) END AS dpr_recomputed
FROM f
WHERE (ddr IS NOT NULL AND issue_price > 0 AND ref_price > 0
       AND abs(ddr - round(((issue_price - ref_price)/NULLIF(ref_price,0)*100)::numeric,1)) > 5)
   OR (dpr IS NOT NULL AND ref_price > 0 AND current_price > 0
       AND abs(dpr - ((ref_price/NULLIF(current_price,0))-1)*100) > 5)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K06-07 | K06 conversionAmount vs conversionPrice * shares 불일치(비 10^k, >1%)
--            규칙: K06-R08 (B)  |  ※ 10^k 배율이면 K01-R05/Q-K01-05
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'conversionAmount')='number' THEN (p.extracted->>'conversionAmount')::numeric END AS conv_amount,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN (p.extracted->>'conversionPrice')::numeric END AS conv_price,
    CASE WHEN jsonb_typeof(p.extracted->'conversionExercise'->'shares')='number' THEN (p.extracted->'conversionExercise'->>'shares')::numeric END AS ce_shares,
    ob.shares_sum AS ob_shares_sum
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT COALESCE(sum((e->>'convertibleShares')::numeric) FILTER (WHERE jsonb_typeof(e->'convertibleShares')='number'),0) AS shares_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'outstandingBonds')='array' THEN p.extracted->'outstandingBonds' ELSE '[]'::jsonb END) e
  ) ob ON true
),
r AS (
  SELECT f.*,
    COALESCE(ce_shares, NULLIF(ob_shares_sum,0)) AS shares_ref,
    CASE WHEN conv_amount > 0 AND conv_price > 0 THEN conv_amount / conv_price END AS implied_shares
  FROM f
),
s AS (
  SELECT r.*, CASE WHEN shares_ref > 0 AND implied_shares IS NOT NULL
                   THEN abs(implied_shares - shares_ref) / shares_ref END AS gap
  FROM r
),
t AS (
  SELECT s.*,
    CASE WHEN implied_shares > 0 AND shares_ref > 0
         THEN ln(implied_shares/shares_ref)/ln(10::numeric) END AS log_ratio
  FROM s
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, conv_amount, conv_price, shares_ref, round(implied_shares, 2) AS implied_shares,
       round(gap, 5) AS gap, round(log_ratio, 4) AS log10_shares_ratio
FROM t
WHERE gap IS NOT NULL AND gap > 0.01
  AND NOT (log_ratio IS NOT NULL
           AND abs(log_ratio - round(log_ratio)) < 0.01
           AND round(log_ratio) <> 0)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K06-08 | K06 lowestAdjustmentPrice 존재 & refixing 근거 부재
--            규칙: K06-R10 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'lowestAdjustmentPrice')='number' THEN (p.extracted->>'lowestAdjustmentPrice')::numeric END AS floor_price,
    (NULLIF(p.extracted->'refixing','null'::jsonb) IS NOT NULL) AS has_refixing_obj,
    COALESCE((p.extracted->>'hasPriceDeclineRefixing')='true', false) AS has_refixing_flag
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, floor_price, has_refixing_obj, has_refixing_flag
FROM f
WHERE floor_price IS NOT NULL AND NOT has_refixing_obj AND NOT has_refixing_flag
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K07-01 | K07 hold 게이트 코드 + 저장값이 여전히 숫자 / 옛 invariants hold
--            규칙: K07-R01 (A/B), K07-R08 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.message_html, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    CASE WHEN jsonb_typeof(p.extracted->'issuePrice')='number' THEN (p.extracted->>'issuePrice')::numeric END AS issue_price,
    CASE WHEN jsonb_typeof(p.extracted->'newShares')='number' THEN (p.extracted->>'newShares')::numeric END AS new_shares,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN (p.extracted->>'conversionPrice')::numeric END AS conv_price,
    CASE WHEN jsonb_typeof(p.extracted->'conversionAmount')='number' THEN (p.extracted->>'conversionAmount')::numeric END AS conv_amount,
    CASE WHEN jsonb_typeof(p.extracted->'dilutionRate')='number' THEN (p.extracted->>'dilutionRate')::numeric END AS dilution
  FROM u0 p
),
g AS (
  SELECT f.*,
    (SELECT count(*) FROM jsonb_array_elements(CASE WHEN jsonb_typeof(f.extracted->'gateIssues')='array' THEN f.extracted->'gateIssues' ELSE '[]'::jsonb END) gi
     WHERE gi->>'severity' = 'hold'
       AND gi->>'code' IN ('funds_sum_mismatch','funds_tranche_total_mismatch','funds_tranche_above_issue',
                           'bond_share_mismatch','recipient_sum_mismatch','fx_amount_mismatch',
                           'amount_above_ceiling','dilution_inconsistent','unit_scale_suspect','maturity_before_issue')) AS hold_money_issues,
    EXISTS (SELECT 1 FROM jsonb_array_elements(CASE WHEN jsonb_typeof(f.extracted->'invariants')='array' THEN f.extracted->'invariants' ELSE '[]'::jsonb END) v
            WHERE (v->>'hold') = 'true') AS legacy_invariant_hold
  FROM f
),
findings AS (
SELECT g.id, g.receipt_no, g.report_date, g.corp_name, g.title, g.category_code, g.status,
       g.parser_version, g.extracted_at, g.sent_at,
       g.funding, g.issue_price, g.new_shares, g.conv_price, g.conv_amount, g.dilution,
       g.hold_money_issues, g.legacy_invariant_hold
FROM g
WHERE (g.hold_money_issues > 0
       AND (g.funding IS NOT NULL OR g.issue_price IS NOT NULL OR g.new_shares IS NOT NULL
            OR g.conv_price IS NOT NULL OR g.conv_amount IS NOT NULL OR g.dilution IS NOT NULL))
   OR g.legacy_invariant_hold
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K07-02 | K07 저장값 재계산 모순(게이트 누락 포함) a~f
--            규칙: K07-R02 (A)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    CASE WHEN jsonb_typeof(p.extracted->'issuePrice')='number' THEN (p.extracted->>'issuePrice')::numeric END AS issue_price,
    CASE WHEN jsonb_typeof(p.extracted->'newShares')='number' THEN (p.extracted->>'newShares')::numeric END AS new_shares,
    CASE WHEN jsonb_typeof(p.extracted->'conversionAmount')='number' THEN (p.extracted->>'conversionAmount')::numeric END AS conv_amount,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN (p.extracted->>'conversionPrice')::numeric END AS conv_price,
    (p.title ~ '발행\s*결정|유상증자\s*결정|사채\s*발행|자기\s*전환사채\s*매도|증권\s*신고서') AS form_issuance,
    COALESCE(p.extracted->>'issuanceMethod','') AS issuance_method,
    rec.n AS rec_n, rec.num_n AS rec_num_n, rec.amount_sum AS rec_amt_sum, rec.max_amt,
    fi.item_n, fi.amount_sum AS fund_amt_sum,
    CASE WHEN jsonb_typeof(p.extracted->'conversionExercise'->'shares')='number' THEN (p.extracted->'conversionExercise'->>'shares')::numeric END AS ce_shares,
    ob.shares_sum AS ob_shares_sum
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT count(*) AS n,
           count(*) FILTER (WHERE jsonb_typeof(e->'investmentAmount')='number') AS num_n,
           COALESCE(sum((e->>'investmentAmount')::numeric) FILTER (WHERE jsonb_typeof(e->'investmentAmount')='number'),0) AS amount_sum,
           max(CASE WHEN jsonb_typeof(e->'investmentAmount')='number' THEN (e->>'investmentAmount')::numeric END) AS max_amt
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
  ) rec ON true
  LEFT JOIN LATERAL (
    SELECT count(*) AS item_n,
           COALESCE(sum((e->>'amount')::numeric) FILTER (WHERE jsonb_typeof(e->'amount')='number'),0) AS amount_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'useOfFundsItems')='array' THEN p.extracted->'useOfFundsItems' ELSE '[]'::jsonb END) e
  ) fi ON true
  LEFT JOIN LATERAL (
    SELECT COALESCE(sum((e->>'convertibleShares')::numeric) FILTER (WHERE jsonb_typeof(e->'convertibleShares')='number'),0) AS shares_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'outstandingBonds')='array' THEN p.extracted->'outstandingBonds' ELSE '[]'::jsonb END) e
  ) ob ON true
),
g AS (
  SELECT f.*,
    (f.funding IS NOT NULL AND f.funding > 100000000000000) AS a_ceiling,
    (f.form_issuance AND f.funding > 0 AND f.rec_n >= 1 AND f.rec_num_n = f.rec_n
       AND f.rec_amt_sum > f.funding * 1.02) AS b_rec_sum,
    (f.form_issuance AND f.funding > 0 AND f.rec_n >= 1 AND f.rec_num_n = f.rec_n
       AND f.rec_amt_sum < f.funding * 0.98) AS b_rec_sum_low,
    (f.form_issuance AND f.funding > 0 AND f.item_n > 0
       AND abs(f.fund_amt_sum - f.funding) / NULLIF(f.funding,0) > 0.02) AS c_fund_sum,
    (f.form_issuance AND f.funding > 0 AND f.issue_price > 0 AND f.new_shares > 0
       AND abs(f.issue_price * f.new_shares - f.funding) / NULLIF(f.funding,0) > 0.01) AS d_price_shares,
    (f.conv_amount > 0 AND f.conv_price > 0
       AND COALESCE(f.ce_shares, NULLIF(f.ob_shares_sum,0)) > 0
       AND abs(f.conv_amount / f.conv_price - COALESCE(f.ce_shares, NULLIF(f.ob_shares_sum,0)))
           / NULLIF(COALESCE(f.ce_shares, NULLIF(f.ob_shares_sum,0)),0) > 0.01) AS e_conv
  FROM f
),
findings AS (
SELECT g.id, g.receipt_no, g.report_date, g.corp_name, g.title, g.category_code, g.status,
       g.parser_version, g.extracted_at, g.sent_at, g.issuance_method,
       g.a_ceiling, g.b_rec_sum, g.b_rec_sum_low, g.c_fund_sum, g.d_price_shares, g.e_conv
FROM g
WHERE g.a_ceiling OR g.b_rec_sum OR g.b_rec_sum_low
   OR (g.c_fund_sum AND g.issuance_method !~ '공모' AND g.title !~ '공모|주주배정|주주우선공모')
   OR g.d_price_shares OR g.e_conv
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K07-03 | K07/K08 gateIssues[].checkedValue 스냅샷 불일치
--            규칙: K07-R03 (B), K08-R01 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    rec.amount_sum AS rec_amt_sum,
    fi.amount_sum AS fund_amt_sum
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT COALESCE(sum((e->>'investmentAmount')::numeric) FILTER (WHERE jsonb_typeof(e->'investmentAmount')='number'),0) AS amount_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
  ) rec ON true
  LEFT JOIN LATERAL (
    SELECT COALESCE(sum((e->>'amount')::numeric) FILTER (WHERE jsonb_typeof(e->'amount')='number'),0) AS amount_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'useOfFundsItems')='array' THEN p.extracted->'useOfFundsItems' ELSE '[]'::jsonb END) e
  ) fi ON true
),
findings AS (
SELECT f.id, f.receipt_no, f.report_date, f.corp_name, f.title, f.category_code, f.status,
       f.parser_version, f.extracted_at, f.sent_at,
       g->>'code' AS issue_code, g->>'field' AS issue_field, g->>'severity' AS severity,
       (g->>'checkedValue')::numeric AS checked_value,
       f.funding, f.rec_amt_sum, f.fund_amt_sum
FROM f
CROSS JOIN LATERAL jsonb_array_elements(CASE WHEN jsonb_typeof(f.extracted->'gateIssues')='array' THEN f.extracted->'gateIssues' ELSE '[]'::jsonb END) g
WHERE jsonb_typeof(g->'checkedValue') = 'number'
  AND (
    (g->>'field' = 'fundingAmount' AND f.funding IS NOT NULL
       AND abs((g->>'checkedValue')::numeric - f.funding) > 1)
    OR (g->>'code' = 'recipient_sum_mismatch' AND f.rec_amt_sum > 0
       AND abs((g->>'checkedValue')::numeric - f.rec_amt_sum) / NULLIF(f.rec_amt_sum,0) > 0.01)
    OR (g->>'code' = 'funds_sum_mismatch' AND f.fund_amt_sum > 0
       AND abs((g->>'checkedValue')::numeric - f.fund_amt_sum) / NULLIF(f.fund_amt_sum,0) > 0.01)
  )
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K07-04 | K07 노출 범위 확인(feed_visible = 공개 피드 범위, sent = 텔레그램/메시지 노출)
--            규칙: K07-R04 (B)  |  ※ K07-R01/R02 후보에 대해 실행(별도 변형)하거나 아래처럼 재판정
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category, d.category_code, d.status, d.is_chain_latest, d.parser_version, d.extracted_at, d.sent_at, d.telegram_message_id, d.message_html, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    (p.category NOT IN ('임원·이사','주주 보유','소송/분쟁','주주총회','공급계약')
     AND p.title !~* '임원\s*[ㆍ·]?\s*주요주주|특정증권등|주식등의대량보유|대량보유\s*상황|사업보고서|반기보고서|분기보고서|감사보고서|주주총회|임시주총|정기주총|소송|가처분|단일판매|공급계약|증권발행실적보고서|증권\s*신고서|회사명\s*변경|상호\s*변경'
     AND p.title !~* '유형\s*자산|단기\s*차입금|자금\s*차입|차입금\s*증가'
     AND p.title !~* '합병|회사\s*분할|분할\s*합병|인적\s*분할|물적\s*분할|주식\s*분할|액면\s*분할|주식\s*교환|주식의?\s*포괄적?\s*교환|자산\s*양수도|영업\s*양수도|주식\s*의?\s*소각|소각\s*결정|주식\s*병합|액면\s*병합|감자|자본\s*감소|자기주식|자사주|무상증자|거래정지') AS feed_visible,
    COALESCE(p.status,'') = 'sent' OR p.sent_at IS NOT NULL OR p.telegram_message_id IS NOT NULL OR p.message_html IS NOT NULL AS telegram_exposed,
    (SELECT count(*) FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'gateIssues')='array' THEN p.extracted->'gateIssues' ELSE '[]'::jsonb END) gi
     WHERE gi->>'severity' = 'hold'
       AND gi->>'code' IN ('funds_sum_mismatch','funds_tranche_total_mismatch','funds_tranche_above_issue',
                           'bond_share_mismatch','recipient_sum_mismatch','fx_amount_mismatch',
                           'amount_above_ceiling','dilution_inconsistent','unit_scale_suspect','maturity_before_issue')) AS hold_money_issues
  FROM u0 p
),
findings AS (
SELECT * FROM (
  SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
         extracted_at, sent_at, feed_visible, telegram_exposed, hold_money_issues
  FROM f
) x
WHERE hold_money_issues > 0
  AND (feed_visible OR telegram_exposed)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K07-05 | [전방] 후보 반영 후 amountStatus/amountCandidates 위반 (현재 운영 키 부재 시 0건)
--            규칙: K07-R07, K02-R07 (A)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
findings AS (
SELECT p.id, p.receipt_no, p.report_date, p.corp_name, p.title, p.category_code, p.status,
       p.parser_version, p.extracted_at, p.sent_at,
       e->>'name' AS recipient_name,
       e->>'amountStatus' AS amount_status,
       e->>'investmentAmount' AS investment_amount_raw
FROM u0 p
CROSS JOIN LATERAL jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
WHERE e ? 'amountStatus'
  AND jsonb_typeof(e->'investmentAmount') = 'number'
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K07-06 | K07 released_holds 비어있지 않은데 같은 코드 hold 사유 존재
--            규칙: K07-R09 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.released_holds, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
findings AS (
SELECT p.id, p.receipt_no, p.report_date, p.corp_name, p.title, p.category_code, p.status,
       p.parser_version, p.extracted_at, p.sent_at, p.released_holds,
       g->>'code' AS still_hold_code, g->>'field' AS still_hold_field
FROM u0 p
CROSS JOIN LATERAL jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'gateIssues')='array' THEN p.extracted->'gateIssues' ELSE '[]'::jsonb END) g
WHERE p.released_holds IS NOT NULL AND array_length(p.released_holds, 1) > 0
  AND g->>'severity' = 'hold'
  AND (g->>'code') = ANY (p.released_holds)
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K08-01 | K08 subscribers vs recipientDetails 이름 집합 불일치 (K02-R05·K03-R04 공용)
--            규칙: K08-R02, K02-R05, K03-R04 (B/C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    rn.names AS rec_names,
    sn.names AS sub_names
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT array_agg(DISTINCT nm) FILTER (WHERE nm IS NOT NULL) AS names
    FROM (
      SELECT NULLIF(trim(e->>'name'),'') AS nm
      FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
    ) z
  ) rn ON true
  LEFT JOIN LATERAL (
    SELECT array_agg(DISTINCT NULLIF(trim(s),'')) FILTER (WHERE NULLIF(trim(s),'') IS NOT NULL) AS names
    FROM jsonb_array_elements_text(CASE WHEN jsonb_typeof(p.extracted->'subscribers')='array' THEN p.extracted->'subscribers' ELSE '[]'::jsonb END) s
  ) sn ON true
),
g AS (
  SELECT f.*,
    CASE WHEN COALESCE(array_length(rec_names,1),0) > 0 AND COALESCE(array_length(sub_names,1),0) > 0
         THEN (rec_names @> sub_names AND sub_names @> rec_names) END AS name_sets_equal
  FROM f
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, rec_names, sub_names
FROM g
WHERE name_sets_equal IS FALSE
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K08-02 | K08 자금사용 합 vs 회차 합 불일치 (fundingitems vs useOfFundsTranches)
--            규칙: K08-R03 (B), K08-R06 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN (p.extracted->>'fundingAmount')::numeric END AS funding,
    fi.item_n, fi.amount_sum AS fund_amt_sum,
    tr.tranche_n, tr.amount_sum AS tranche_amt_sum
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT count(*) AS item_n,
           COALESCE(sum((e->>'amount')::numeric) FILTER (WHERE jsonb_typeof(e->'amount')='number'),0) AS amount_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'useOfFundsItems')='array' THEN p.extracted->'useOfFundsItems' ELSE '[]'::jsonb END) e
  ) fi ON true
  LEFT JOIN LATERAL (
    SELECT count(*) AS tranche_n,
           COALESCE(sum(x.amt),0) AS amount_sum
    FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'useOfFundsTranches')='array' THEN p.extracted->'useOfFundsTranches' ELSE '[]'::jsonb END) t
    CROSS JOIN LATERAL (
      SELECT sum(CASE WHEN jsonb_typeof(i->'amount')='number' THEN (i->>'amount')::numeric END) AS amt
      FROM jsonb_array_elements(CASE WHEN jsonb_typeof(t->'items')='array' THEN t->'items' ELSE '[]'::jsonb END) i
    ) x
  ) tr ON true
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, funding, item_n, fund_amt_sum, tranche_n, tranche_amt_sum,
       CASE WHEN item_n > 0 AND tranche_n > 1 AND funding > 0
                 AND abs(fund_amt_sum - funding) / NULLIF(funding,0) > 0.02
                 AND abs(tranche_amt_sum - funding) / NULLIF(funding,0) <= 0.02 THEN 'K08-R03'
            WHEN item_n > 0 AND tranche_n > 0 AND funding > 0
                 AND abs(fund_amt_sum - funding) / NULLIF(funding,0) > 0.02
                 AND abs(tranche_amt_sum - funding) / NULLIF(funding,0) > 0.02 THEN 'K08-R06'
       END AS rule_hit
FROM f
WHERE item_n > 0 AND tranche_n > 0 AND funding > 0
  AND abs(fund_amt_sum - funding) / NULLIF(funding,0) > 0.02
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K08-03 | K08 recipientDetails 같은 이름·같은 금액 중복 행
--            규칙: K08-R04 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*, dup.dup_groups, dup.dup_rows
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT count(*) AS dup_groups, COALESCE(sum(c),0) AS dup_rows
    FROM (
      SELECT NULLIF(trim(e->>'name'),'') AS nm, (e->>'investmentAmount')::numeric AS amt, count(*) AS c
      FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
      WHERE jsonb_typeof(e->'investmentAmount')='number' AND NULLIF(trim(e->>'name'),'') IS NOT NULL
      GROUP BY 1,2
      HAVING count(*) >= 2
    ) z
  ) dup ON true
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, dup_groups, dup_rows
FROM f
WHERE dup_groups >= 1
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K08-04 | K08 오염 이름 잔존 (라벨·숫자만·주식수·역할 표기)
--            규칙: K08-R05 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    EXISTS (
      SELECT 1 FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' THEN p.extracted->'recipientDetails' ELSE '[]'::jsonb END) e
      WHERE COALESCE(e->>'name','') ~ '^[0-9,.\s-]+$'
         OR COALESCE(e->>'name','') ~ '[0-9][0-9,]*\s*주'
         OR COALESCE(trim(e->>'name'),'') ~ '^(대표이사|대표조합원|감사|사내이사|대표자)(\(.*\))?$'
    ) AS rec_bad_name,
    EXISTS (
      SELECT 1 FROM jsonb_array_elements_text(CASE WHEN jsonb_typeof(p.extracted->'subscribers')='array' THEN p.extracted->'subscribers' ELSE '[]'::jsonb END) s
      WHERE s ~ '^[0-9,.\s-]+$'
         OR s ~ '[0-9][0-9,]*\s*주'
         OR trim(s) ~ '^(대표이사|대표조합원|감사|사내이사|대표자)(\(.*\))?$'
    ) AS sub_bad_name
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, rec_bad_name, sub_bad_name
FROM f
WHERE rec_bad_name OR sub_bad_name
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K08-05 | K08 conversionPriceHistory 중복/비정상 값
--            규칙: K08-R07 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPriceHistory')='array' THEN jsonb_array_length(p.extracted->'conversionPriceHistory') ELSE 0 END AS hist_n,
    (SELECT count(DISTINCT t) FROM jsonb_array_elements_text(CASE WHEN jsonb_typeof(p.extracted->'conversionPriceHistory')='array' THEN p.extracted->'conversionPriceHistory' ELSE '[]'::jsonb END) t) AS hist_distinct_n
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, hist_n, hist_distinct_n
FROM f
WHERE hist_n > 1 AND hist_distinct_n < hist_n
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K08-06 | K08 구 parser_version + 배열 존재 + gateIssues 없음
--            규칙: K08-R08 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' AND jsonb_array_length(p.extracted->'recipientDetails')>0 THEN true ELSE false END AS has_rec,
    CASE WHEN jsonb_typeof(p.extracted->'subscribers')='array' AND jsonb_array_length(p.extracted->'subscribers')>0 THEN true ELSE false END AS has_sub,
    CASE WHEN jsonb_typeof(p.extracted->'useOfFundsItems')='array' AND jsonb_array_length(p.extracted->'useOfFundsItems')>0 THEN true ELSE false END AS has_funds,
    (p.extracted->'gateIssues' IS NULL OR p.extracted->'gateIssues' = 'null'::jsonb) AS no_gate
  FROM u0 p
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, has_rec, has_sub, has_funds
FROM f
WHERE COALESCE(parser_version,'') <> '2026-12-09.1'
  AND (has_rec OR has_sub OR has_funds)
  AND no_gate
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K09-01 | K09 핵심 금융 스칼라 결측(>=4/6) + 원문(부분) 존재
--            규칙: K09-R01 (B)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    (p.title ~ '발행\s*결정|유상증자\s*결정|사채\s*발행|자기\s*전환사채\s*매도|증권\s*신고서') AS form_issuance,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN 0 ELSE 1 END AS null_funding,
    CASE WHEN jsonb_typeof(p.extracted->'issuePrice')='number' THEN 0 ELSE 1 END AS null_issue_price,
    CASE WHEN jsonb_typeof(p.extracted->'newShares')='number' THEN 0 ELSE 1 END AS null_new_shares,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN 0 ELSE 1 END AS null_conv_price,
    CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' AND jsonb_array_length(p.extracted->'recipientDetails')>0 THEN 0 ELSE 1 END AS null_recipients,
    CASE WHEN jsonb_typeof(p.extracted->'subscribers')='array' AND jsonb_array_length(p.extracted->'subscribers')>0 THEN 0 ELSE 1 END AS null_subscribers,
    raw.has_body, raw.has_partial_body, raw.first_fetched_at, raw.last_fetched_at
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT bool_or(r.body IS NOT NULL) AS has_body,
           COALESCE(bool_or(r.body IS NOT NULL AND r.partial), false) AS has_partial_body,
           min(r.fetched_at) AS first_fetched_at,
           max(r.fetched_at) AS last_fetched_at
    FROM public.dart_raw_documents r
    WHERE r.receipt_no = p.receipt_no
  ) raw ON true
),
g AS (
  SELECT f.*,
    (null_funding + null_issue_price + null_new_shares + null_conv_price + null_recipients + null_subscribers) AS core_null_count
  FROM f
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, core_null_count, has_body, has_partial_body,
       null_funding, null_issue_price, null_new_shares, null_conv_price, null_recipients, null_subscribers
FROM g
WHERE form_issuance AND core_null_count >= 4 AND has_body AND has_partial_body
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- Q-K09-02 | K09 결측 + gateIssues hold + extracted_at > raw.fetched_at
--            규칙: K09-R02 (C)
--   [v2 계약] :cursor_id/:fixed_upper_id/:page_size/:finding_cap/:recheck_ids · page_meta 항상 반환 · finding_total/truncated
-- ---------------------------------------------------------------------
WITH page AS MATERIALIZED (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status, d.parser_version, d.extracted_at, d.sent_at, d.extracted, d.extracted_updated_at, d.created_at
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
  SELECT count(*) AS scanned_count,
         min(id) AS scanned_min_id,
         max(id) AS scanned_max_id,
         count(*) FILTER (WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
         count(*) FILTER (WHERE extracted IS NULL OR jsonb_typeof(extracted) <> 'object') AS non_object_rows,
         max(extracted_updated_at) AS page_max_change_marker,
         COALESCE((SELECT sum(hashtextextended('id:' || p.id::text, 0)) FROM page p), 0) AS page_identity_hash,
         COALESCE((SELECT sum(hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0))
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), 0) AS page_content_hash,
         COALESCE((SELECT string_agg(p.id::text || ':' || hashtextextended('ver:' || p.id::text || ':' || d.xmin::text || ':' || COALESCE(md5(d.extracted::text), '<null>') || ':' || COALESCE(d.extracted_updated_at::text, '<null>') || ':' || COALESCE(d.extracted_at::text, '<null>') || ':' || d.is_fixture::text, 0)::text, ',' ORDER BY p.id)
                  FROM page p JOIN public.dart_disclosures d ON d.id = p.id), '') AS page_row_versions,
         pg_backend_pid() AS txn_backend_pid,
         (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
         pg_current_snapshot()::text AS txn_snapshot,
         txid_current_snapshot()::text AS txn_txid_snapshot,
         current_setting('transaction_isolation') AS txn_isolation,
         current_setting('transaction_read_only') AS txn_read_only,
         now() AS page_queried_at
  FROM page
),
u0 AS (
  SELECT * FROM page
  WHERE jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
),
f AS (
  SELECT p.*,
    (p.title ~ '발행\s*결정|유상증자\s*결정|사채\s*발행|자기\s*전환사채\s*매도|증권\s*신고서') AS form_issuance,
    CASE WHEN jsonb_typeof(p.extracted->'fundingAmount')='number' THEN 0 ELSE 1 END AS null_funding,
    CASE WHEN jsonb_typeof(p.extracted->'issuePrice')='number' THEN 0 ELSE 1 END AS null_issue_price,
    CASE WHEN jsonb_typeof(p.extracted->'newShares')='number' THEN 0 ELSE 1 END AS null_new_shares,
    CASE WHEN jsonb_typeof(p.extracted->'conversionPrice')='number' THEN 0 ELSE 1 END AS null_conv_price,
    CASE WHEN jsonb_typeof(p.extracted->'recipientDetails')='array' AND jsonb_array_length(p.extracted->'recipientDetails')>0 THEN 0 ELSE 1 END AS null_recipients,
    CASE WHEN jsonb_typeof(p.extracted->'subscribers')='array' AND jsonb_array_length(p.extracted->'subscribers')>0 THEN 0 ELSE 1 END AS null_subscribers,
    raw.last_fetched_at,
    EXISTS (SELECT 1 FROM jsonb_array_elements(CASE WHEN jsonb_typeof(p.extracted->'gateIssues')='array' THEN p.extracted->'gateIssues' ELSE '[]'::jsonb END) gi
            WHERE gi->>'severity' = 'hold') AS has_hold
  FROM u0 p
  LEFT JOIN LATERAL (
    SELECT max(r.fetched_at) AS last_fetched_at
    FROM public.dart_raw_documents r
    WHERE r.receipt_no = p.receipt_no AND r.body IS NOT NULL
  ) raw ON true
),
g AS (
  SELECT f.*,
    (null_funding + null_issue_price + null_new_shares + null_conv_price + null_recipients + null_subscribers) AS core_null_count
  FROM f
),
findings AS (
SELECT id, receipt_no, report_date, corp_name, title, category_code, status, parser_version,
       extracted_at, sent_at, core_null_count, has_hold, last_fetched_at
FROM g
WHERE form_issuance AND core_null_count >= 4 AND has_hold
  AND last_fetched_at IS NOT NULL AND extracted_at IS NOT NULL AND extracted_at > last_fetched_at
),
bounded_findings AS (
  SELECT f.*, row_number() OVER (ORDER BY f.id) AS finding_ord
  FROM findings f
),
capped_findings AS (
  SELECT * FROM bounded_findings
  WHERE finding_ord <= :finding_cap + 1
)
SELECT m.scanned_count, m.scanned_min_id, m.scanned_max_id, m.u0_rows, m.non_object_rows,
       m.page_max_change_marker, m.page_queried_at,
       m.page_identity_hash, m.page_content_hash,
       CASE WHEN cf.finding_ord IS NULL OR cf.finding_ord = 1 THEN m.page_row_versions ELSE '' END AS page_row_versions,
       m.txn_backend_pid, m.txn_xact_start, m.txn_snapshot, m.txn_txid_snapshot, m.txn_isolation, m.txn_read_only,
       (SELECT count(*) FROM bounded_findings) AS finding_total,
       ((SELECT count(*) FROM bounded_findings) > :finding_cap) AS truncated,
       cf.*
FROM page_meta m
LEFT JOIN capped_findings cf ON true
ORDER BY cf.finding_ord;


-- =====================================================================
-- 4. 시점 일관성 계약 — 변경 감지·모집단 대조 (EXT-P0B-04)
-- =====================================================================
-- 판정 규칙(실행기 classify_consistency):
--   - INCOMPLETE: 타임아웃·절단 미해소·단일공시 초과·META_MISMATCH·커서 이상·대조 불일치
--   - POINT_IN_TIME_UNVERIFIED: 변경 감지 마커 컬럼/값 미확보(has_marker 행 0 등)
--   - POINT_IN_TIME_RECONCILED: 변경 행 발견 → 재확인(recheck_ids) 완료, 재확인 후 추가 변경 0
--   - RESIDUAL_DRIFT: 재확인 후에도 변경 행 잔존(COMPLETE 금지)
--   - POINT_IN_TIME_COMPLETE: 위 어느 것도 아니고
--       (a) fixed_upper_id 고정·스캔 중 불변, (b) 모든 페이지 메타 완비(페이지별 시각·cursor),
--       (c) sum(scanned_count) == Q-RECON-01.scan_universe_rows,
--       (d) Q-CHANGE-01 finding_total == 0, (e) 형상 분류 합 == scanned 합, (f) findings 중복 0,
--       일 때만 선언한다. 하나라도 미확보면 COMPLETE 금지.
--   - 고정 상한 밖 신규 행(Q-RECON-02.post_upper_* > 0)은 스냅샷 경계 밖으로 기록만 하며,
--     스냅샷 자체의 POINT_IN_TIME_COMPLETE 를 막지 않는다(스냅샷 우주 = id <= fixed_upper_id).
-- ---------------------------------------------------------------------


-- Q-CHANGE-01 | [v2 신규] 조사 중 변경 행 감지 — 고정 상한(:fixed_upper_id) 이내에서 시작 시각 이후 변경된 행
--            change_marker = GREATEST(extracted_updated_at, extracted_at)  (트리거 컬럼 존재 시)
--            변경 0건이어도 summary 1행(marker_present_rows·population_rows·finding_total=0)이 반환된다.
--            ※ 실행자가 finding_total=0 + marker_present_rows>0 을 확인해야만 POINT_IN_TIME_COMPLETE 를 선언한다.
-- ---------------------------------------------------------------------
WITH changed AS MATERIALIZED (
  SELECT d.id, d.receipt_no,
         GREATEST(
           COALESCE(d.extracted_updated_at, '-infinity'::timestamptz),
           COALESCE(d.extracted_at, '-infinity'::timestamptz)
         ) AS change_marker,
         (d.extracted_updated_at IS NOT NULL) AS has_extracted_updated_at,
         (d.extracted_updated_at IS NOT NULL OR d.extracted_at IS NOT NULL) AS has_marker
  FROM public.dart_disclosures d
  WHERE d.id > 0 AND d.id <= :fixed_upper_id
    AND d.is_fixture = false
),
marked AS MATERIALIZED (
  SELECT * FROM changed
  WHERE change_marker > :scan_started_at::timestamptz
),
numbered AS MATERIALIZED (
  SELECT m.*, row_number() OVER (ORDER BY m.id) AS finding_ord
  FROM marked m
),
summary AS (
  SELECT (SELECT count(*) FROM changed WHERE has_marker) AS marker_present_rows,
         (SELECT count(*) FROM changed WHERE has_extracted_updated_at) AS extracted_updated_rows,
         (SELECT count(*) FROM changed) AS population_rows,
         (SELECT count(*) FROM numbered) AS finding_total
)
SELECT m.marker_present_rows, m.extracted_updated_rows, m.population_rows, m.finding_total,
       (m.finding_total > :finding_cap) AS truncated,
       n.id, n.receipt_no, n.change_marker, n.has_marker, n.finding_ord,
       pg_backend_pid() AS txn_backend_pid,
       (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
       pg_current_snapshot()::text AS txn_snapshot,
       txid_current_snapshot()::text AS txn_txid_snapshot,
       current_setting('transaction_isolation') AS txn_isolation,
       current_setting('transaction_read_only') AS txn_read_only
FROM summary m
LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true
ORDER BY n.finding_ord;


-- Q-CHANGE-01-FALLBACK | [v2 신규] extracted_updated_at 컬럼은 있으나 전 행 NULL(트리거 미가동)일 때 대체안
--            change_marker = GREATEST(extracted_at, created_at) — extracted_at 마지막 쓰기 시각 기준.
--            ※ Q-CHANGE-01.extracted_updated_rows=0 이고 extracted_at/created_at 마커가 있을 때만 사용한다. 결과 verdict 는
--              change_marker_source='fallback' 로 기록(트리거 기준보다 약한 증거임을 명시).
-- ---------------------------------------------------------------------
WITH changed AS MATERIALIZED (
  SELECT d.id, d.receipt_no,
         GREATEST(
           COALESCE(d.extracted_at, '-infinity'::timestamptz),
           COALESCE(d.created_at, '-infinity'::timestamptz)
         ) AS change_marker,
         (d.extracted_at IS NOT NULL OR d.created_at IS NOT NULL) AS has_marker
  FROM public.dart_disclosures d
  WHERE d.id > 0 AND d.id <= :fixed_upper_id
    AND d.is_fixture = false
),
marked AS MATERIALIZED (
  SELECT * FROM changed
  WHERE change_marker > :scan_started_at::timestamptz
),
numbered AS MATERIALIZED (
  SELECT m.*, row_number() OVER (ORDER BY m.id) AS finding_ord
  FROM marked m
),
summary AS (
  SELECT (SELECT count(*) FROM changed WHERE has_marker) AS marker_present_rows,
         0::bigint AS extracted_updated_rows,
         (SELECT count(*) FROM changed) AS population_rows,
         (SELECT count(*) FROM numbered) AS finding_total
)
SELECT m.marker_present_rows, m.extracted_updated_rows, m.population_rows, m.finding_total,
       (m.finding_total > :finding_cap) AS truncated,
       n.id, n.receipt_no, n.change_marker, n.has_marker, n.finding_ord,
       pg_backend_pid() AS txn_backend_pid,
       (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
       pg_current_snapshot()::text AS txn_snapshot,
       txid_current_snapshot()::text AS txn_txid_snapshot,
       current_setting('transaction_isolation') AS txn_isolation,
       current_setting('transaction_read_only') AS txn_read_only
FROM summary m
LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true
ORDER BY n.finding_ord;


-- Q-RECON-01 | [v2 신규] 모집단 대조 — 고정 상한 이내 실측(스캔 합계와 비교용; 승인 후 1회)
--            ※ scan_universe_rows = is_fixture=false 전부. U0(객체)과 비객체 형상 분류를 함께 반환.
--            ※ 실행자는 sum(page_meta.scanned_count) == scan_universe_rows 를 반드시 검증한다.
-- ---------------------------------------------------------------------
SELECT count(*) AS population_rows,
       count(*) FILTER (WHERE is_fixture) AS fixture_rows,
       count(*) FILTER (WHERE NOT is_fixture) AS scan_universe_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb) AS u0_rows,
       count(*) FILTER (WHERE NOT is_fixture AND extracted IS NULL) AS sql_null_rows,
       count(*) FILTER (WHERE NOT is_fixture AND extracted IS NOT NULL AND jsonb_typeof(extracted) = 'null') AS json_null_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'array') AS json_array_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'string') AS json_string_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'number') AS json_number_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'boolean') AS json_boolean_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'object' AND extracted = '{}'::jsonb) AS object_empty_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
                          AND NOT (extracted ?| ARRAY['category', 'receiptNo', 'fieldSources', 'corpName', 'stockCode', 'corporateEntities', 'corporateOwners', 'subsidiaryContext', 'exchangeTarget', 'exchangeTargetPrice', 'exchangeTargetName', 'equityStockKind', 'underlyingIssue', 'hasPriceDeclineRefixing', 'exactIssuanceName', 'issueRound', 'originalDisclosureDate', 'gateIssues', 'correctionReason', 'receiptTime', 'correctionItems', 'fundingAmount', 'marketCapRatio', 'issuePrice', 'referencePrice', 'disclosedDiscountRate', 'conversionPrice', 'conversionPriceHistory', 'lowestAdjustmentPrice', 'premiumRate', 'subscribers', 'lockupPeriod', 'bondRestriction', 'maturityRate', 'couponRate', 'conversionPeriod', 'conversionAmount', 'conversionMarketCapRatio', 'conversionExercise', 'currentPrice', 'currentPriceSource', 'currentPriceAsOf', 'discountPremiumRate', 'originalDisclosurePrice', 'originalDiscountPremiumRate', 'newShares', 'shareCancellation', 'treasuryShare', 'preferredStockTerms', 'mergerCompletion', 'withdrawalTarget', 'treasuryShareAcquiredShares', 'treasuryShareDisposedShares', 'treasuryShareDate', 'newShareListingDate', 'bondListingDate', 'mergerAdjustment', 'postMergerAdjustment', 'invariants', 'corporateAction', 'convertibleSharesBefore', 'shareholderSubscriptionPeriod', 'publicSubscriptionPeriod', 'newShareAllotmentDate', 'pricingDate', 'issuanceMethod', 'stockPledgeRisk', 'existingShares', 'dilutionRate', 'dilutionRatePostIssuance', 'disclosedDilutionRate', 'disclosedDilutionRatePostIssuance', 'paymentDate', 'disposalDate', 'disposalEndDate', 'disposalPeriodText', 'maturityDate', 'interestPaymentMethod', 'currency', 'exchangeRate', 'foreignAmount', 'borrowingTerms', 'useOfFundsItems', 'convertibleBondRights', 'useOfFundsTranches', 'useOfFunds', 'recipientDetails', 'recipientTableRejected', 'companyExecutives', 'outstandingBonds', 'outstandingBondsAsOf', 'outstandingBondsInheritedFrom', 'issuanceResult', 'treasuryBondSale', 'treasuryBondAcquisition', 'callOption', 'putOption', 'refixing', 'delayHistory', 'totalOverhang', 'isWithdrawal', 'withdrawalReason', 'priceAdjustment', 'priceAdjustments', 'priceAdjustmentNotice', 'priceAdjustmentAppliedAt', 'callOptionDesignation', 'relatedDisclosures', 'inheritedFromRceptNo', 'amountStatus', 'amountCandidates', 'recipientProjectionMarker', 'extractedDocumentId', 'extractedEventId', 'extractedTemporalRole', 'roundProvenance']::text[])) AS object_unknown_keys_rows,
       count(*) FILTER (WHERE NOT is_fixture AND jsonb_typeof(extracted) = 'object' AND extracted <> '{}'::jsonb
                          AND (extracted ?| ARRAY['category', 'receiptNo', 'fieldSources', 'corpName', 'stockCode', 'corporateEntities', 'corporateOwners', 'subsidiaryContext', 'exchangeTarget', 'exchangeTargetPrice', 'exchangeTargetName', 'equityStockKind', 'underlyingIssue', 'hasPriceDeclineRefixing', 'exactIssuanceName', 'issueRound', 'originalDisclosureDate', 'gateIssues', 'correctionReason', 'receiptTime', 'correctionItems', 'fundingAmount', 'marketCapRatio', 'issuePrice', 'referencePrice', 'disclosedDiscountRate', 'conversionPrice', 'conversionPriceHistory', 'lowestAdjustmentPrice', 'premiumRate', 'subscribers', 'lockupPeriod', 'bondRestriction', 'maturityRate', 'couponRate', 'conversionPeriod', 'conversionAmount', 'conversionMarketCapRatio', 'conversionExercise', 'currentPrice', 'currentPriceSource', 'currentPriceAsOf', 'discountPremiumRate', 'originalDisclosurePrice', 'originalDiscountPremiumRate', 'newShares', 'shareCancellation', 'treasuryShare', 'preferredStockTerms', 'mergerCompletion', 'withdrawalTarget', 'treasuryShareAcquiredShares', 'treasuryShareDisposedShares', 'treasuryShareDate', 'newShareListingDate', 'bondListingDate', 'mergerAdjustment', 'postMergerAdjustment', 'invariants', 'corporateAction', 'convertibleSharesBefore', 'shareholderSubscriptionPeriod', 'publicSubscriptionPeriod', 'newShareAllotmentDate', 'pricingDate', 'issuanceMethod', 'stockPledgeRisk', 'existingShares', 'dilutionRate', 'dilutionRatePostIssuance', 'disclosedDilutionRate', 'disclosedDilutionRatePostIssuance', 'paymentDate', 'disposalDate', 'disposalEndDate', 'disposalPeriodText', 'maturityDate', 'interestPaymentMethod', 'currency', 'exchangeRate', 'foreignAmount', 'borrowingTerms', 'useOfFundsItems', 'convertibleBondRights', 'useOfFundsTranches', 'useOfFunds', 'recipientDetails', 'recipientTableRejected', 'companyExecutives', 'outstandingBonds', 'outstandingBondsAsOf', 'outstandingBondsInheritedFrom', 'issuanceResult', 'treasuryBondSale', 'treasuryBondAcquisition', 'callOption', 'putOption', 'refixing', 'delayHistory', 'totalOverhang', 'isWithdrawal', 'withdrawalReason', 'priceAdjustment', 'priceAdjustments', 'priceAdjustmentNotice', 'priceAdjustmentAppliedAt', 'callOptionDesignation', 'relatedDisclosures', 'inheritedFromRceptNo', 'amountStatus', 'amountCandidates', 'recipientProjectionMarker', 'extractedDocumentId', 'extractedEventId', 'extractedTemporalRole', 'roundProvenance']::text[])) AS object_known_rows,
       COALESCE(sum(hashtextextended('id:' || id::text, 0)) FILTER (WHERE NOT is_fixture), 0) AS identity_hash,
       COALESCE(sum(hashtextextended('ver:' || id::text || ':' || xmin::text || ':' || COALESCE(md5(extracted::text), '<null>') || ':' || COALESCE(extracted_updated_at::text, '<null>') || ':' || COALESCE(extracted_at::text, '<null>') || ':' || is_fixture::text, 0)) FILTER (WHERE NOT is_fixture), 0) AS content_hash,
       min(id) AS min_id, max(id) AS max_id,
       now() AS recon_queried_at,
       pg_backend_pid() AS txn_backend_pid,
       (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
       pg_current_snapshot()::text AS txn_snapshot,
       txid_current_snapshot()::text AS txn_txid_snapshot,
       current_setting('transaction_isolation') AS txn_isolation,
       current_setting('transaction_read_only') AS txn_read_only
FROM public.dart_disclosures
WHERE id > 0 AND id <= :fixed_upper_id;


-- Q-RECON-02 | [v2 신규] 고정 상한 이후 신규 행(스냅샷 경계 밖 — 스캔 대상 아님, 기록용)
-- ---------------------------------------------------------------------
SELECT count(*) AS post_upper_rows,
       count(*) FILTER (WHERE is_fixture = false) AS post_upper_scan_universe_rows,
       min(id) AS post_upper_min_id,
       max(id) AS post_upper_max_id,
       max(created_at) AS post_upper_latest_created_at,
       now() AS recon_queried_at,
       pg_backend_pid() AS txn_backend_pid,
       (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS txn_xact_start,
       pg_current_snapshot()::text AS txn_snapshot,
       txid_current_snapshot()::text AS txn_txid_snapshot,
       current_setting('transaction_isolation') AS txn_isolation,
       current_setting('transaction_read_only') AS txn_read_only
FROM public.dart_disclosures
WHERE id > :fixed_upper_id;


-- Q-RECON-04 | [v2 신규] 누락·경계 검증용 — 스캔한 페이지가 덮지 못한 행(원리상 0이어야 함)
--            실행자가 manifest 의 cursor 경계(cursor_before, scanned_max_id)로 계산한 '빠진 구간'만 확인.
--            ※ 대량 전송 방지: 결과 상한 :finding_cap + 1, truncated 동반.
--            (psql 변수 :gap_ranges = 'min1:max1,min2:max2' — 실행자가 계산한 빈 구간만)
-- ---------------------------------------------------------------------
WITH ranges AS (
  SELECT (split_part(g, ':', 1))::bigint AS lo,
         (split_part(g, ':', 2))::bigint AS hi
  FROM unnest(string_to_array(NULLIF(:gap_ranges, ''), ',')) AS g
),
missing AS (
  SELECT d.id, d.receipt_no
  FROM public.dart_disclosures d
  JOIN ranges r ON d.id >= r.lo AND d.id <= r.hi
  WHERE d.id > 0 AND d.id <= :fixed_upper_id
    AND d.is_fixture = false
),
numbered AS (
  SELECT m.*, row_number() OVER (ORDER BY m.id) AS finding_ord
  FROM missing m
)
SELECT n.id, n.receipt_no,
       (SELECT count(*) FROM numbered) AS finding_total,
       ((SELECT count(*) FROM numbered) > :finding_cap) AS truncated
FROM numbered n
WHERE n.finding_ord <= :finding_cap + 1
ORDER BY n.finding_ord;


-- =====================================================================
-- 5. 상세·후보 한정 조회 (비페이지형 — :finding_cap + 1 절단 탐지 적용, EXT-P0B-03)
-- =====================================================================


-- Q-K09-03 | K09 dart_disclosure_issues hold + 핵심 필드 null (issues 인덱스 경유)
--            규칙: K09-R03 (C)  |  ※ 이슈 표에서 시작; finding_cap+1
--   [v2] 비페이지형 상한+1: finding_total/truncated 반환 — truncated=true 면 미완료(배치 분할)
-- ---------------------------------------------------------------------
WITH detail AS (
SELECT i.receipt_no, i.code, i.field, i.severity, i.updated_at,
       d.id AS disclosure_id, d.title, d.status, d.parser_version, d.extracted_at,
       CASE WHEN jsonb_typeof(d.extracted->'fundingAmount')='number' THEN (d.extracted->>'fundingAmount')::numeric END AS funding,
       CASE WHEN jsonb_typeof(d.extracted->'issuePrice')='number' THEN (d.extracted->>'issuePrice')::numeric END AS issue_price,
       CASE WHEN jsonb_typeof(d.extracted->'newShares')='number' THEN (d.extracted->>'newShares')::numeric END AS new_shares,
       CASE WHEN jsonb_typeof(d.extracted->'conversionPrice')='number' THEN (d.extracted->>'conversionPrice')::numeric END AS conv_price
FROM public.dart_disclosure_issues i
JOIN public.dart_disclosures d ON d.receipt_no = i.receipt_no
WHERE i.severity = 'hold'
  AND i.field IN ('fundingAmount','issuePrice','newShares','conversionPrice')
  AND (
    (i.field = 'fundingAmount' AND COALESCE(jsonb_typeof(d.extracted->'fundingAmount'),'absent') <> 'number')
    OR (i.field = 'issuePrice' AND COALESCE(jsonb_typeof(d.extracted->'issuePrice'),'absent') <> 'number')
    OR (i.field = 'newShares' AND COALESCE(jsonb_typeof(d.extracted->'newShares'),'absent') <> 'number')
    OR (i.field = 'conversionPrice' AND COALESCE(jsonb_typeof(d.extracted->'conversionPrice'),'absent') <> 'number')
  )
),
numbered AS (
  SELECT d.*, row_number() OVER () AS finding_ord
  FROM detail d
),
summary AS (
  SELECT (SELECT count(*) FROM numbered) AS finding_total
)
SELECT s.finding_total,
       (s.finding_total > :finding_cap) AS truncated,
       n.*
FROM summary s
LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true
ORDER BY n.finding_ord;


-- Q-K09-04 | K09 보정 이력 previous에 핵심값 존재 & 현재값 null
--            규칙: K09-R04 (C)  |  ※ corrections 표에서 시작; finding_cap+1
--   [v2] 비페이지형 상한+1: finding_total/truncated 반환 — truncated=true 면 미완료(배치 분할)
-- ---------------------------------------------------------------------
WITH detail AS (
SELECT c.receipt_no, c.id AS correction_id, c.created_at, left(c.reason, 160) AS reason_head,
       d.id AS disclosure_id, d.title, d.status, d.parser_version, d.extracted_at,
       CASE WHEN jsonb_typeof(d.extracted->'fundingAmount')='number' THEN (d.extracted->>'fundingAmount')::numeric END AS current_funding,
       CASE WHEN jsonb_typeof(c.previous_extracted->'fundingAmount')='number' THEN (c.previous_extracted->>'fundingAmount')::numeric END AS prev_funding,
       CASE WHEN jsonb_typeof(d.extracted->'issuePrice')='number' THEN (d.extracted->>'issuePrice')::numeric END AS current_issue_price,
       CASE WHEN jsonb_typeof(c.previous_extracted->'issuePrice')='number' THEN (c.previous_extracted->>'issuePrice')::numeric END AS prev_issue_price,
       CASE WHEN jsonb_typeof(d.extracted->'conversionPrice')='number' THEN (d.extracted->>'conversionPrice')::numeric END AS current_conv_price,
       CASE WHEN jsonb_typeof(c.previous_extracted->'conversionPrice')='number' THEN (c.previous_extracted->>'conversionPrice')::numeric END AS prev_conv_price
FROM public.dart_disclosure_extraction_corrections c
LEFT JOIN public.dart_disclosures d ON d.receipt_no = c.receipt_no
WHERE d.id IS NOT NULL
  AND (
    (jsonb_typeof(c.previous_extracted->'fundingAmount')='number' AND COALESCE(jsonb_typeof(d.extracted->'fundingAmount'),'absent') <> 'number')
    OR (jsonb_typeof(c.previous_extracted->'issuePrice')='number' AND COALESCE(jsonb_typeof(d.extracted->'issuePrice'),'absent') <> 'number')
    OR (jsonb_typeof(c.previous_extracted->'conversionPrice')='number' AND COALESCE(jsonb_typeof(d.extracted->'conversionPrice'),'absent') <> 'number')
  )
),
numbered AS (
  SELECT d.*, row_number() OVER () AS finding_ord
  FROM detail d
),
summary AS (
  SELECT (SELECT count(*) FROM numbered) AS finding_total
)
SELECT s.finding_total,
       (s.finding_total > :finding_cap) AS truncated,
       n.*
FROM summary s
LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true
ORDER BY n.finding_ord;


-- Q-X01 | 후보 접수번호의 원문 메타 (본문 제외!)
--         ※ :candidate_receipts = 쉼표 구분 접수번호(≤500건/배치). body는 조회하지 않는다.
--   [v2] 비페이지형 상한+1: finding_total/truncated 반환 — truncated=true 면 미완료(배치 분할)
-- ---------------------------------------------------------------------
WITH detail AS (
SELECT r.receipt_no, r.source, r.partial, r.sha256, r.body_bytes, r.fetched_at,
       (r.body IS NOT NULL) AS has_body
FROM public.dart_raw_documents r
WHERE r.receipt_no = ANY (string_to_array(:candidate_receipts, ','))
),
numbered AS (
  SELECT d.*, row_number() OVER () AS finding_ord
  FROM detail d
),
summary AS (
  SELECT (SELECT count(*) FROM numbered) AS finding_total
)
SELECT s.finding_total,
       (s.finding_total > :finding_cap) AS truncated,
       n.*
FROM summary s
LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true
ORDER BY n.finding_ord;


-- Q-X02 | 후보 접수번호의 telegram sent 조각 (K07-R05)
--         ※ 실제 공시 발송만(message_type<>'test_disclosure'). chunk_text는 앞 200자만.
--   [v2] 비페이지형 상한+1: finding_total/truncated 반환 — truncated=true 면 미완료(배치 분할)
-- ---------------------------------------------------------------------
WITH detail AS (
SELECT c.receipt_no, c.id AS chunk_id, c.message_type, c.status, c.sent_at, c.telegram_message_id,
       left(c.chunk_text, 200) AS chunk_head
FROM public.dart_telegram_chunks c
WHERE c.receipt_no = ANY (string_to_array(:candidate_receipts, ','))
  AND c.status = 'sent'
  AND COALESCE(c.message_type,'') <> 'test_disclosure'
),
numbered AS (
  SELECT d.*, row_number() OVER () AS finding_ord
  FROM detail d
),
summary AS (
  SELECT (SELECT count(*) FROM numbered) AS finding_total
)
SELECT s.finding_total,
       (s.finding_total > :finding_cap) AS truncated,
       n.*
FROM summary s
LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true
ORDER BY n.finding_ord;


-- Q-X03 | 후보 접수번호의 원장 연결·금액 (K07-R06)
--   [v2] 비페이지형 상한+1: finding_total/truncated 반환 — truncated=true 면 미완료(배치 분할)
-- ---------------------------------------------------------------------
WITH detail AS (
SELECT 'company_capital_events' AS ledger_table,
       e.receipt_no, e.event_type, e.tranche_key, e.status,
       e.amount_delta, e.shares_delta, e.rcept_dt
FROM public.company_capital_events e
WHERE e.receipt_no = ANY (string_to_array(:candidate_receipts, ','))
),
numbered AS (
  SELECT d.*, row_number() OVER () AS finding_ord
  FROM detail d
),
summary AS (
  SELECT (SELECT count(*) FROM numbered) AS finding_total
)
SELECT s.finding_total,
       (s.finding_total > :finding_cap) AS truncated,
       n.*
FROM summary s
LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true
ORDER BY n.finding_ord;

WITH detail AS (
SELECT 'company_bond_tranches' AS ledger_table,
       t.source_receipt_no AS receipt_no, t.corp_code, t.bond_kind, t.round_no, t.round_instance,
       t.issued_amount, t.outstanding_amount, t.initial_conversion_price, t.current_conversion_price,
       t.floor_price, t.potential_shares, t.verification_status
FROM public.company_bond_tranches t
WHERE t.source_receipt_no = ANY (string_to_array(:candidate_receipts, ','))
),
numbered AS (
  SELECT d.*, row_number() OVER () AS finding_ord
  FROM detail d
),
summary AS (
  SELECT (SELECT count(*) FROM numbered) AS finding_total
)
SELECT s.finding_total,
       (s.finding_total > :finding_cap) AS truncated,
       n.*
FROM summary s
LEFT JOIN (SELECT * FROM numbered WHERE finding_ord <= :finding_cap + 1) n ON true
ORDER BY n.finding_ord;


-- =====================================================================
-- 6. 정상 대조군 표본 (단건 · 의도된 :control_cap + 1 상한 — 페이지 루프 아님)
-- =====================================================================

-- Q-X04 | 정상 대조군 표본 NC-09 (gateIssues 없음·대표 서식·id 순 :control_cap) — 단건 표본
--         ※ 무작위 아님 — id 순 대표 표본. 오탐률 측정의 기준.
--         ※ v2: v1 의 page_start/page_end → :cursor_id/:fixed_upper_id, LIMIT → :control_cap + 1,
--           truncated 반환. 페이지 루프(커서 계약) 대상이 아닌 의도된 유한 표본.
-- ---------------------------------------------------------------------
WITH sample AS (
WITH page AS (
  SELECT d.id, d.receipt_no, d.report_date, d.corp_name, d.title, d.category_code, d.status,
         d.parser_version, d.extracted_at, d.sent_at, d.extracted
  FROM public.dart_disclosures d
  WHERE d.id > :cursor_id AND d.id <= :fixed_upper_id
    AND d.is_fixture = false AND jsonb_typeof(d.extracted) = 'object'
  ORDER BY d.id LIMIT :control_cap + 1
)
SELECT p.id, p.receipt_no, p.report_date, p.corp_name, p.title, p.category_code, p.status,
       p.parser_version, p.extracted_at, p.sent_at
FROM page p
WHERE (p.extracted->'gateIssues' IS NULL OR p.extracted->'gateIssues' = 'null'::jsonb)
  AND p.title ~ '유상증자\s*결정|전환사채권발행결정|신주인수권부사채|교환사채|증권\s*신고서|증권\s*발행\s*결과|증권발행결과'
ORDER BY p.id
LIMIT :control_cap + 1
)
SELECT s.*, (count(*) OVER () > :control_cap) AS truncated
FROM sample s
ORDER BY s.id;


-- =====================================================================
-- 7. 안전 종료 (개별 트랜잭션마다)
-- =====================================================================
-- ROLLBACK;
--
-- [실행 후 보고 항목]
--   - 스캔 manifest: fixed_upper_id · started_at · ended_at · 페이지 수 · 스텝별 (cursor_before,
--     cursor_after, scanned_count, page_size, attempts, resplits, page_queried_at)
--   - Q04 실제 행수(17,401과의 차이) · Q-RECON-01 대조 결과 · Q-RECON-02 상한 밖 신규 행
--   - Q-CHANGE-01 변경 행 수·재확인 결과 · consistency verdict
--   - 쿼리별 호출 수·truncated/재분할·타임아웃·재시도 횟수
--   - 후보 finding 목록 파일 경로·sha256 (원문 body 미포함) · finding_key 중복 0
--   - 형상 분류(Q-K00-01) 합계 == scanned 합계 (비객체·SQL NULL 포함)
-- =====================================================================
-- END OF PLAN v2 (NOT EXECUTED)


-- Q-TRIGGER-01 | [v3 신규] 변경 마커 갱신 보장 입증 — public.dart_disclosures 활성 트리거 카탈로그 실측
--   has_extracted_updated_at(컬럼 존재)와 별개로, UPDATE 시 extracted_updated_at 을 실제로 대입하는
--   행 수준 트리거가 활성(enabled O/A)인지 확인한다(컬럼 존재 ≠ 갱신 보장).
-- ---------------------------------------------------------------------
SELECT t.tgname AS trigger_name,
       t.tgenabled::text AS enabled,
       pg_get_triggerdef(t.oid) AS trigger_def,
       ((t.tgtype & 1) <> 0) AS is_row_trigger,
       ((t.tgtype & 4) <> 0) AS on_insert,
       ((t.tgtype & 16) <> 0) AS on_update,
       COALESCE(p.prosrc, '') AS function_source,
       (COALESCE(p.prosrc, '') ~* 'extracted_updated_at') AS source_mentions_column,
       (COALESCE(p.prosrc, '') ~* 'new\s*\.\s*extracted_updated_at\s*:?=') AS source_assigns_column,
       (COALESCE(p.prosrc, '') ~* 'clock_timestamp\s*\(') AS source_uses_clock_timestamp,
       (COALESCE(p.prosrc, '') ~* '(now\s*\(|current_timestamp)') AS source_uses_transaction_timestamp
FROM pg_trigger t
JOIN pg_class c ON c.oid = t.tgrelid
JOIN pg_namespace n ON n.oid = c.relnamespace
LEFT JOIN pg_proc p ON p.oid = t.tgfoid
WHERE n.nspname = 'public'
  AND c.relname = 'dart_disclosures'
  AND NOT t.tgisinternal
ORDER BY t.tgname;


-- Q-SNAP-01 | [v3 신규] 단일 스냅샷 입증 — 같은 트랜잭션·같은 스냅샷 토큰·읽기 전용·격리 수준 실측
--   REPEATABLE READ(또는 SERIALIZABLE) READ ONLY 트랜잭션 안에서 스캔 시작 전후로 호출하여
--   snapshot·txid_snapshot·backend_pid 가 동일하고 읽기 전용임을 입증한다.
-- ---------------------------------------------------------------------
SELECT pg_backend_pid() AS backend_pid,
       (SELECT xact_start::text FROM pg_stat_activity WHERE pid = pg_backend_pid()) AS xact_start,
       current_setting('transaction_isolation') AS isolation_level,
       current_setting('transaction_read_only') AS transaction_read_only,
       pg_current_snapshot()::text AS snapshot,
       txid_current_snapshot()::text AS txid_snapshot,
       pg_current_xact_id_if_assigned()::text AS current_xact_id,
       clock_timestamp()::text AS queried_at;
