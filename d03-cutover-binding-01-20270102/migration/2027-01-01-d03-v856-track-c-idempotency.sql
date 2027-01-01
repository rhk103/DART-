-- ============================================================================
-- D-03 v8.56 Track C + Track D DELTA1 — 발송 멱등성·목적지·세대·전달 신원 스키마 (2027-01-01, DRAFT)
-- 상태: 초안(DRAFT) — 운영 DB 적용 금지. 격리 PG(127.0.0.1:55492) 드라이런 전용.
-- 대상: public.dart_disclosures, public.dart_telegram_chunks, public.dart_digest_runs, public.dart_delivery_policy
--
-- 원칙
--   · 모든 변경은 추가형(ADD COLUMN / CREATE TABLE / CREATE INDEX IF NOT EXISTS)이라 롤백이 가능하다.
--   · 기존 행은 새 컬럼 기본값(NULL 또는 0)으로 남으며, 새 코드만 logical_key를 채운다.
--   · 유일 제약은 `logical_key IS NOT NULL` 부분 인덱스라 기존 NULL 행은 충돌하지 않는다.
--   · EXT-D-C01: 유일 제약·증거 조회가 같은 **전달 신원**을 쓴다 —
--     (logical_key, chat_id, message_type, generation, chunk_index).
--   · EXT-D-B03: 지속 무발송 정책 싱글턴 테이블(dart_delivery_policy)을 추가한다.
-- ============================================================================

BEGIN;

-- ① 발송 세대(공시) — 자동 경로 0, 관리자 명시 재발송마다 +1.
ALTER TABLE public.dart_disclosures
  ADD COLUMN IF NOT EXISTS dispatch_generation integer NOT NULL DEFAULT 0;

-- ② 조각의 목적지·세대·논리 사건 키.
ALTER TABLE public.dart_telegram_chunks
  ADD COLUMN IF NOT EXISTS chat_id text;
ALTER TABLE public.dart_telegram_chunks
  ADD COLUMN IF NOT EXISTS generation integer NOT NULL DEFAULT 0;
ALTER TABLE public.dart_telegram_chunks
  ADD COLUMN IF NOT EXISTS logical_key text;

-- ③ 다이제스트 재발송 세대 — 이전 세대 조각 증거와 분리한다.
ALTER TABLE public.dart_digest_runs
  ADD COLUMN IF NOT EXISTS generation integer NOT NULL DEFAULT 0;

-- ③′ 지속 무발송 정책(EXT-D-B03) → EXT-PCS-OP01(v8.66) — 프로세스 재시작 뒤에도 정책이 유지된다.
--     최초 적용 기본값은 **suppress_telegram = true**(무발송)다. 신규 앱 최초 기동 시점부터 Telegram
--     실제 발송을 금지한다. 재적용은 ON CONFLICT DO NOTHING 이라 기존 정책값(운영자 명시 해제 포함)을
--     덮지 않는다. 기동 전 `assertCutoverTelegramSuppressed`(DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1)가
--     행 존재·true 를 강제하고, 누락·false·조회 실패면 서비스를 기동하지 않는다.
CREATE TABLE IF NOT EXISTS public.dart_delivery_policy (
  id integer PRIMARY KEY DEFAULT 1,
  suppress_telegram boolean NOT NULL DEFAULT true,
  updated_at timestamp with time zone NOT NULL DEFAULT now()
);
INSERT INTO public.dart_delivery_policy (id, suppress_telegram) VALUES (1, true)
  ON CONFLICT (id) DO NOTHING;

-- ④ 종전 초안 인덱스가 있으면 정리한다(같은 논리 조각이라도 목적지·종류가 다르면 별개 전달이다).
DROP INDEX IF EXISTS public.dart_telegram_chunks_logical_key_chunk_g0_unique;
DROP INDEX IF EXISTS public.dart_telegram_chunks_logical_dest_gen_chunk_unique;

-- ⑤ 전달 신원 유일 제약(자동 세대 generation = 0).
--    logical_key + 목적지 + 메시지 종류 + 청크. 같은 목적지·종류·세대에 같은 논리 조각은 한 번만.
CREATE UNIQUE INDEX IF NOT EXISTS dart_telegram_chunks_delivery_identity_g0_unique
  ON public.dart_telegram_chunks (logical_key, (coalesce(chat_id, '')), (coalesce(message_type, 'disclosure')), chunk_index)
  WHERE logical_key IS NOT NULL AND generation = 0;

-- ⑥ 전 세대 포함 전달 신원 유일 제약 — 같은 전달 신원이 세대까지 같으면 두 번 남지 않는다.
CREATE UNIQUE INDEX IF NOT EXISTS dart_telegram_chunks_delivery_identity_unique
  ON public.dart_telegram_chunks (logical_key, (coalesce(chat_id, '')), (coalesce(message_type, 'disclosure')), generation, chunk_index)
  WHERE logical_key IS NOT NULL;

-- ⑦ 전송 결과 불명(DELIVERY_UNKNOWN) 조각 조회용 부분 인덱스.
CREATE INDEX IF NOT EXISTS dart_telegram_chunks_delivery_unknown_idx
  ON public.dart_telegram_chunks (status) WHERE status = 'delivery_unknown';

-- ⑧ 발송 상태·시각 조회용 인덱스.
CREATE INDEX IF NOT EXISTS dart_disclosures_status_dispatch_idx
  ON public.dart_disclosures (status, dispatch_started_at);

COMMIT;

-- ============================================================================
-- 사전 점검(운영 적용 전 필독) — 적용 전에 반드시 실행해 결과를 확인한다.
-- ============================================================================
-- (a) 기존 중복(동일 접수·청크 sent 2행)은 logical_key가 NULL로 남으므로 위 유일 제약과 충돌하지 않는다.
--     기존 67그룹(C-08 계열)을 소급해 logical_key를 채우려면 별도 백필 계획이 필요하다:
--       · 한 논리 조각의 첫 행(min(id))은 generation = 0으로 logical_key를 채우고,
--       · 뒤의 중복 행은 generation = 1,2,… 또는 logical_key = NULL(이력 보존)로 남긴다.
--     본 초안은 기존 행 백필을 하지 않는다(과거 증거를 재분류하지 않음).
--
-- (b) 적용 전 확인 쿼리:
--     SELECT count(*) AS dup_logical_candidates FROM (
--       SELECT receipt_no, chunk_index FROM public.dart_telegram_chunks
--        WHERE status = 'sent' AND receipt_no IS NOT NULL
--        GROUP BY receipt_no, chunk_index HAVING count(*) > 1) d;
--
-- (c) 적용 후 확인 쿼리:
--     SELECT column_name, data_type, column_default FROM information_schema.columns
--      WHERE table_name IN ('dart_telegram_chunks','dart_disclosures','dart_digest_runs')
--        AND column_name IN ('chat_id','generation','logical_key','dispatch_generation');
--     SELECT indexname, indexdef FROM pg_indexes
--      WHERE tablename = 'dart_telegram_chunks' AND indexname LIKE '%delivery_identity%';
--     SELECT * FROM public.dart_delivery_policy;

-- ============================================================================
-- §ROLLBACK (파괴적 — 신규 업무 데이터가 없는 적용 전·직후에만 사용)
--   신규 전달 증거(청크 logical_key/chat_id/generation·dispatch_generation·정책 상태)가
--   쌓인 뒤에는 이 DROP 롤백을 쓰지 않는다. 대신 `2027-01-01-d03-v856-track-d-evidence-preserving-rollback.sql`
--   로 증거를 보존·보관한 호환 롤백을 쓴다(EXT-D-MIG01).
-- ============================================================================
-- BEGIN;
-- DROP TABLE IF EXISTS public.dart_delivery_policy;
-- DROP INDEX IF EXISTS public.dart_disclosures_status_dispatch_idx;
-- DROP INDEX IF EXISTS public.dart_telegram_chunks_delivery_unknown_idx;
-- DROP INDEX IF EXISTS public.dart_telegram_chunks_delivery_identity_unique;
-- DROP INDEX IF EXISTS public.dart_telegram_chunks_delivery_identity_g0_unique;
-- ALTER TABLE public.dart_digest_runs DROP COLUMN IF EXISTS generation;
-- ALTER TABLE public.dart_telegram_chunks DROP COLUMN IF EXISTS logical_key;
-- ALTER TABLE public.dart_telegram_chunks DROP COLUMN IF EXISTS generation;
-- ALTER TABLE public.dart_telegram_chunks DROP COLUMN IF EXISTS chat_id;
-- ALTER TABLE public.dart_disclosures DROP COLUMN IF EXISTS dispatch_generation;
-- COMMIT;
