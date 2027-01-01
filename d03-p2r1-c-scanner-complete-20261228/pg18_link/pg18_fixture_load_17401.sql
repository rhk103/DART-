-- =====================================================================
-- D-03 P2-R1-C | pg18_fixture_load_17401.sql
-- 격리 PostgreSQL 18 전용 합성 부하 fixture (운영 기준 규모 17,401행 — 전부 합성값).
--   1) 일회성 로컬 DB d03_p2r1c_load (127.0.0.1:55437) 의 public 스키마에만 적용한다.
--   2) dart_disclosures 17,401행 (is_fixture=false 전부):
--        id 1..17390      : 정상 known-key 객체. 1700의 배수 10행은 gateIssues 6건(hold)+released_holds
--        id 17391..17398  : 비정상 JSON 형상 8행 (SQL NULL·JSON null·array·string·number·boolean·{}·미지 키)
--        id 17399         : 구조 이상 객체(fundingAmount=string, gateIssues=string)
--        id 17400..17401  : 정상 2행
--   3) 나머지 테이블은 페이지형 46쿼리가 참조하는 최소 컬럼 + 소량 합성 행 (pg18_fixture_v4.sql 과 동일).
--   4) 운영 DB·실데이터 복제 아님. run_load_17401.sh 가 격리 인스턴스 안에서만 실행한다.
-- =====================================================================

DROP TABLE IF EXISTS public.dart_raw_documents;
DROP TABLE IF EXISTS public.dart_disclosure_issues;
DROP TABLE IF EXISTS public.dart_disclosure_extraction_corrections;
DROP TABLE IF EXISTS public.dart_telegram_chunks;
DROP TABLE IF EXISTS public.company_capital_events;
DROP TABLE IF EXISTS public.company_bond_tranches;
DROP TABLE IF EXISTS public.company_equity_baselines;
DROP TABLE IF EXISTS public.dart_disclosures;

CREATE TABLE public.dart_disclosures (
  id integer PRIMARY KEY,
  receipt_no text NOT NULL UNIQUE,
  report_date date NOT NULL,
  title text NOT NULL,
  category text NOT NULL,
  corp_name text NOT NULL,
  corp_code text,
  stock_code text,
  category_code text,
  is_fixture boolean NOT NULL DEFAULT false,
  extracted jsonb,
  summary text NOT NULL DEFAULT '',
  message_html text,
  dart_url text NOT NULL DEFAULT '',
  status text NOT NULL DEFAULT 'sent',
  sent_at timestamptz,
  telegram_message_id integer,
  parser_version text,
  extracted_at timestamptz,
  extracted_updated_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  released_holds text[],
  is_chain_latest boolean NOT NULL DEFAULT true,
  chain_root_id integer,
  skip_reason text,
  dispatch_started_at timestamptz,
  dispatch_attempts integer NOT NULL DEFAULT 0,
  source_gone_at timestamptz,
  source_gone_reason text,
  affected_kind text,
  impact_level text,
  impact_reasons jsonb NOT NULL DEFAULT '[]'::jsonb,
  market_cap numeric
);

CREATE INDEX dart_disclosures_corp_name_idx ON public.dart_disclosures (corp_name, report_date, id);

CREATE TABLE public.dart_raw_documents (
  id serial PRIMARY KEY,
  receipt_no text NOT NULL,
  source text,
  partial boolean NOT NULL DEFAULT false,
  sha256 text,
  body text,
  body_bytes integer,
  fetched_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX dart_raw_documents_receipt_idx ON public.dart_raw_documents (receipt_no, fetched_at);

CREATE TABLE public.dart_disclosure_issues (
  id serial PRIMARY KEY,
  receipt_no text NOT NULL,
  source text NOT NULL,
  code text NOT NULL,
  field text,
  severity text NOT NULL,
  reason text,
  evidence jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX dart_disclosure_issues_receipt_idx ON public.dart_disclosure_issues (receipt_no);
CREATE INDEX dart_disclosure_issues_severity_source_idx ON public.dart_disclosure_issues (severity, source);

CREATE TABLE public.dart_disclosure_extraction_corrections (
  id serial PRIMARY KEY,
  receipt_no text NOT NULL,
  previous_extracted jsonb,
  corrected_extracted jsonb,
  reason text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE public.dart_telegram_chunks (
  id serial PRIMARY KEY,
  receipt_no text NOT NULL,
  chunk_index integer NOT NULL DEFAULT 0,
  chunk_text text,
  status text NOT NULL DEFAULT 'sent',
  message_type text,
  sent_at timestamptz,
  telegram_message_id integer
);
CREATE INDEX dart_telegram_chunks_receipt_idx ON public.dart_telegram_chunks (receipt_no, chunk_index);

CREATE TABLE public.company_capital_events (
  id serial PRIMARY KEY,
  receipt_no text,
  event_type text,
  tranche_key text,
  status text,
  amount_delta numeric,
  shares_delta numeric,
  rcept_dt date
);

CREATE TABLE public.company_bond_tranches (
  id serial PRIMARY KEY,
  source_receipt_no text,
  corp_code text,
  bond_kind text,
  round_no integer,
  round_instance integer,
  issued_amount numeric,
  outstanding_amount numeric,
  initial_conversion_price numeric,
  current_conversion_price numeric,
  floor_price numeric,
  potential_shares numeric,
  verification_status text
);

CREATE TABLE public.company_equity_baselines (
  id serial PRIMARY KEY,
  rcept_no text,
  corp_code text,
  as_of_date date,
  listed_shares numeric
);

-- ---- 합성 모집단 17,401행 (운영 기준 규모 — 전부 비픽스처, 합성값) ----
-- id 1..17390 (17,390행): 정상 known-key 객체. 1700의 배수 10행은 gateIssues 6건(hold) + released_holds
INSERT INTO public.dart_disclosures
  (id, receipt_no, report_date, title, category, corp_name, corp_code, stock_code, category_code,
   is_fixture, extracted, summary, dart_url, status, sent_at, parser_version,
   extracted_at, extracted_updated_at, created_at, released_holds)
SELECT g,
       'LOAD' || lpad(g::text, 6, '0'),
       DATE '2026-12-20',
       CASE WHEN g % 1700 = 0 THEN '유상증자 결정' ELSE '전환사채권 발행결정' END,
       '유상증자',
       '합성회사' || g,
       'L' || g::text,
       'S' || g::text,
       'B',
       false,
       jsonb_build_object(
         'category', '유상증자',
         'receiptNo', 'LOAD' || lpad(g::text, 6, '0'),
         'fundingAmount', CASE WHEN g % 1700 = 0 THEN 1000000 ELSE 5000000000 END,
         'issuePrice', 2500,
         'newShares', 2000000,
         'conversionPrice', 2500,
         'dilutionRate', 10.5,
         'gateIssues', CASE WHEN g % 1700 = 0 THEN (
            SELECT jsonb_agg(jsonb_build_object(
              'code', 'unit_scale_suspect',
              'field', 'fundingAmount',
              'reason', 'load fixture hold',
              'severity', 'hold',
              'checkedValue', 1000000
            ))
            FROM generate_series(1, 6) k
         ) ELSE '[]'::jsonb END
       ),
       'load summary',
       'https://example.invalid/load/' || g,
       'sent',
       TIMESTAMPTZ '2026-12-27 09:00:00+09',
       '2026-12-09.1',
       TIMESTAMPTZ '2026-12-27 09:00:00+09',
       TIMESTAMPTZ '2026-12-27 09:00:00+09',
       TIMESTAMPTZ '2026-12-27 09:00:00+09',
       CASE WHEN g % 1700 = 0 THEN ARRAY['unit_scale_suspect'] ELSE NULL END
FROM generate_series(1, 17390) g;

-- ---- 17391..17398: 비정상 JSON 형상 8행 ----
INSERT INTO public.dart_disclosures
  (id, receipt_no, report_date, title, category, corp_name, category_code, is_fixture, extracted,
   summary, dart_url, status, parser_version, extracted_at, extracted_updated_at, created_at)
VALUES
  (17391, 'LOAD17391', DATE '2026-12-20', '형상 시험', '유상증자', '합성회사', 'B', false, NULL,
   '', 'https://example.invalid/load/17391', 'skipped', '2026-12-09.1',
   TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09'),
  (17392, 'LOAD17392', DATE '2026-12-20', '형상 시험', '유상증자', '합성회사', 'B', false, 'null'::jsonb,
   '', 'https://example.invalid/load/17392', 'skipped', '2026-12-09.1',
   TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09'),
  (17393, 'LOAD17393', DATE '2026-12-20', '형상 시험', '유상증자', '합성회사', 'B', false, '[1,2,3]'::jsonb,
   '', 'https://example.invalid/load/17393', 'skipped', '2026-12-09.1',
   TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09'),
  (17394, 'LOAD17394', DATE '2026-12-20', '형상 시험', '유상증자', '합성회사', 'B', false, '"abc"'::jsonb,
   '', 'https://example.invalid/load/17394', 'skipped', '2026-12-09.1',
   TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09'),
  (17395, 'LOAD17395', DATE '2026-12-20', '형상 시험', '유상증자', '합성회사', 'B', false, '123'::jsonb,
   '', 'https://example.invalid/load/17395', 'skipped', '2026-12-09.1',
   TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09'),
  (17396, 'LOAD17396', DATE '2026-12-20', '형상 시험', '유상증자', '합성회사', 'B', false, 'true'::jsonb,
   '', 'https://example.invalid/load/17396', 'skipped', '2026-12-09.1',
   TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09'),
  (17397, 'LOAD17397', DATE '2026-12-20', '형상 시험', '유상증자', '합성회사', 'B', false, '{}'::jsonb,
   '', 'https://example.invalid/load/17397', 'skipped', '2026-12-09.1',
   TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09'),
  (17398, 'LOAD17398', DATE '2026-12-20', '형상 시험', '유상증자', '합성회사', 'B', false, '{"zzz":1}'::jsonb,
   '', 'https://example.invalid/load/17398', 'skipped', '2026-12-09.1',
   TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09');

-- ---- 17399: known-key 객체 + 구조 이상(타입 불일치) ----
INSERT INTO public.dart_disclosures
  (id, receipt_no, report_date, title, category, corp_name, category_code, is_fixture, extracted,
   summary, dart_url, status, parser_version, extracted_at, extracted_updated_at, created_at)
VALUES
  (17399, 'LOAD17399', DATE '2026-12-20', '구조 이상 시험', '유상증자', '합성회사', 'B', false,
   '{"fundingAmount":"1000","gateIssues":"not-array"}'::jsonb,
   '', 'https://example.invalid/load/17399', 'skipped', '2026-12-09.1',
   TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09');

-- ---- 17400..17401: 정상 2행 (총 17,401행) ----
INSERT INTO public.dart_disclosures
  (id, receipt_no, report_date, title, category, corp_name, corp_code, stock_code, category_code,
   is_fixture, extracted, summary, dart_url, status, sent_at, parser_version,
   extracted_at, extracted_updated_at, created_at)
SELECT g, 'LOAD' || lpad(g::text, 6, '0'), DATE '2026-12-20', '전환사채권 발행결정', '유상증자',
       '합성회사' || g, 'L' || g::text, 'S' || g::text, 'B', false,
       jsonb_build_object('category','유상증자','receiptNo','LOAD'||lpad(g::text,6,'0'),
         'fundingAmount',5000000000,'issuePrice',2500,'newShares',2000000,'conversionPrice',2500,'dilutionRate',10.5),
       'load summary', 'https://example.invalid/load/' || g, 'sent',
       TIMESTAMPTZ '2026-12-27 09:00:00+09', '2026-12-09.1',
       TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09', TIMESTAMPTZ '2026-12-27 09:00:00+09'
FROM generate_series(17400, 17401) g;

-- ---- 관련 테이블 최소 합성 행 ----
INSERT INTO public.dart_raw_documents (receipt_no, source, partial, sha256, body, body_bytes, fetched_at)
SELECT 'FIX' || lpad(g::text, 6, '0'), 'viewer', (g % 7 = 0), md5(g::text), 'fixture-body', 12,
       TIMESTAMPTZ '2026-12-27 09:00:00+09'
FROM generate_series(1, 20) g;

INSERT INTO public.dart_disclosure_issues (receipt_no, source, code, field, severity, reason, updated_at)
VALUES
  ('FIX000001', 'gate', 'recipient_sum_mismatch', 'fundingAmount', 'hold', 'fixture hold', TIMESTAMPTZ '2026-12-27 09:00:00+09'),
  ('FIX000002', 'gate', 'funds_sum_mismatch', 'fundingAmount', 'info', 'fixture info', TIMESTAMPTZ '2026-12-27 09:00:00+09');

INSERT INTO public.dart_disclosure_extraction_corrections (receipt_no, previous_extracted, corrected_extracted, reason, created_at)
VALUES
  ('FIX000001', '{"fundingAmount":5000000000}'::jsonb, '{"fundingAmount":5000000000}'::jsonb, 'fixture correction', TIMESTAMPTZ '2026-12-27 09:00:00+09');

INSERT INTO public.dart_telegram_chunks (receipt_no, chunk_index, chunk_text, status, message_type, sent_at, telegram_message_id)
VALUES
  ('FIX000001', 0, 'fixture chunk', 'sent', 'disclosure', TIMESTAMPTZ '2026-12-27 09:01:00+09', 1001);

INSERT INTO public.company_capital_events (receipt_no, event_type, tranche_key, status, amount_delta, shares_delta, rcept_dt)
VALUES ('FIX000001', 'issuance', 't1', 'active', 5000000000, 2000000, DATE '2026-12-20');

INSERT INTO public.company_bond_tranches
  (source_receipt_no, corp_code, bond_kind, round_no, round_instance, issued_amount, outstanding_amount,
   initial_conversion_price, current_conversion_price, floor_price, potential_shares, verification_status)
VALUES ('FIX000002', 'C2', 'CB', 1, 1, 5000000000, 5000000000, 2500, 2500, 2000, 2000000, 'pending_review');

INSERT INTO public.company_equity_baselines (rcept_no, corp_code, as_of_date, listed_shares)
VALUES ('FIX000001', 'C1', DATE '2026-12-20', 10000000);

ANALYZE public.dart_disclosures;
ANALYZE public.dart_raw_documents;
ANALYZE public.dart_disclosure_issues;
ANALYZE public.dart_disclosure_extraction_corrections;
ANALYZE public.dart_telegram_chunks;
ANALYZE public.company_capital_events;
ANALYZE public.company_bond_tranches;

-- =====================================================================
-- [v3 추가] extracted_updated_at 갱신 보장 트리거 (격리 fixture 전용)
--   UPDATE 시 마커를 clock_timestamp() 로 대입 → Q-TRIGGER-01 이 입증한다.
--   ※ 운영 DB 에는 적용하지 않는다(합성 격리 DB 전용).
-- =====================================================================
CREATE OR REPLACE FUNCTION public.dart_disclosures_set_extracted_updated_at()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
  NEW.extracted_updated_at := clock_timestamp();
  RETURN NEW;
END
$$;
CREATE TRIGGER trg_dart_disclosures_extracted_updated_at
BEFORE UPDATE ON public.dart_disclosures
FOR EACH ROW
EXECUTE FUNCTION public.dart_disclosures_set_extracted_updated_at();
