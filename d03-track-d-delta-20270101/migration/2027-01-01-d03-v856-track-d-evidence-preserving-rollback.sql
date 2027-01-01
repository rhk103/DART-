-- ============================================================================
-- D-03 v8.56 Track D DELTA1 — 증거 보존 롤백 (EXT-D-MIG01, 2027-01-01, DRAFT)
-- 상태: 초안(DRAFT) — 격리 PG(127.0.0.1:55492) 드라이런 전용.
-- 목적: 신규 스키마(전달 신원·세대·지속 정책)가 쌓인 뒤에도 발송 증거를 잃지 않고
--       이전 앱과 호환되는 스키마로 되돌린다.
-- 절차: ① 이 파일 실행(증거를 d03_track_d_evidence_archive 에 해시와 함께 보관 후 컬럼 제거)
--       → ② 필요 시 이전 앱 가동(컬럼 없는 상태)
--       → ③ 마이그레이션 SQL 재적용
--       → ④ ...-evidence-preserving-restore.sql 로 보관 증거 복원(해시 대조).
-- 주의: 이 파일은 DROP 전에 반드시 아카이브 INSERT 가 같은 트랜잭션에서 성공해야 한다.
--       아카이브 행이 하나라도 빠지면 ROLLBACK 한다(증거 유실 금지).
-- ============================================================================
BEGIN;

CREATE TABLE IF NOT EXISTS public.d03_track_d_evidence_archive (
  entity text NOT NULL,
  entity_id text NOT NULL,
  payload jsonb NOT NULL,
  payload_sha256 text NOT NULL,
  archive_reason text NOT NULL DEFAULT 'mig01_rollback',
  archived_at timestamp with time zone NOT NULL DEFAULT now(),
  PRIMARY KEY (entity, entity_id)
);

-- ① 전달 신원·세대가 있는 조각 증거 — 새 컬럼 중 하나라도 값이 있으면 보관한다.
INSERT INTO public.d03_track_d_evidence_archive (entity, entity_id, payload, payload_sha256)
SELECT 'dart_telegram_chunks', c.id::text, to_jsonb(c),
       encode(sha256(convert_to(to_jsonb(c)::text, 'UTF8')), 'hex')
  FROM public.dart_telegram_chunks c
 WHERE c.logical_key IS NOT NULL OR c.chat_id IS NOT NULL OR c.generation <> 0
ON CONFLICT (entity, entity_id) DO UPDATE
  SET payload = EXCLUDED.payload, payload_sha256 = EXCLUDED.payload_sha256, archived_at = now();

-- ② 세대가 1 이상인 공시 발송 세대.
INSERT INTO public.d03_track_d_evidence_archive (entity, entity_id, payload, payload_sha256)
SELECT 'dart_disclosures', d.id::text, to_jsonb(d),
       encode(sha256(convert_to(to_jsonb(d)::text, 'UTF8')), 'hex')
  FROM public.dart_disclosures d
 WHERE d.dispatch_generation <> 0
ON CONFLICT (entity, entity_id) DO UPDATE
  SET payload = EXCLUDED.payload, payload_sha256 = EXCLUDED.payload_sha256, archived_at = now();

-- ③ 다이제스트 세대.
INSERT INTO public.d03_track_d_evidence_archive (entity, entity_id, payload, payload_sha256)
SELECT 'dart_digest_runs', r.id::text, to_jsonb(r),
       encode(sha256(convert_to(to_jsonb(r)::text, 'UTF8')), 'hex')
  FROM public.dart_digest_runs r
 WHERE r.generation <> 0
ON CONFLICT (entity, entity_id) DO UPDATE
  SET payload = EXCLUDED.payload, payload_sha256 = EXCLUDED.payload_sha256, archived_at = now();

-- ④ 지속 무발송 정책 상태(싱글턴 1행).
INSERT INTO public.d03_track_d_evidence_archive (entity, entity_id, payload, payload_sha256)
SELECT 'dart_delivery_policy', p.id::text, to_jsonb(p),
       encode(sha256(convert_to(to_jsonb(p)::text, 'UTF8')), 'hex')
  FROM public.dart_delivery_policy p
ON CONFLICT (entity, entity_id) DO UPDATE
  SET payload = EXCLUDED.payload, payload_sha256 = EXCLUDED.payload_sha256, archived_at = now();

-- ⑤ 보관 확인 — 경고: 아카이브 대상이 하나라도 남아 있으면 여기서 멈춘다.
DO $$
DECLARE missing_chunks bigint; missing_disclosures bigint; missing_digests bigint; missing_policy bigint;
BEGIN
  SELECT count(*) INTO missing_chunks FROM public.dart_telegram_chunks c
   WHERE (c.logical_key IS NOT NULL OR c.chat_id IS NOT NULL OR c.generation <> 0)
     AND NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive a WHERE a.entity = 'dart_telegram_chunks' AND a.entity_id = c.id::text);
  SELECT count(*) INTO missing_disclosures FROM public.dart_disclosures d
   WHERE d.dispatch_generation <> 0
     AND NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive a WHERE a.entity = 'dart_disclosures' AND a.entity_id = d.id::text);
  SELECT count(*) INTO missing_digests FROM public.dart_digest_runs r
   WHERE r.generation <> 0
     AND NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive a WHERE a.entity = 'dart_digest_runs' AND a.entity_id = r.id::text);
  SELECT count(*) INTO missing_policy FROM public.dart_delivery_policy p
   WHERE NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive a WHERE a.entity = 'dart_delivery_policy' AND a.entity_id = p.id::text);
  IF missing_chunks + missing_disclosures + missing_digests + missing_policy > 0 THEN
    RAISE EXCEPTION 'evidence archive incomplete: chunks=%, disclosures=%, digests=%, policy=%', missing_chunks, missing_disclosures, missing_digests, missing_policy;
  END IF;
END $$;

-- ⑥ 신규 인덱스·컬럼·정책 테이블 제거(이전 앱 호환 스키마).
DROP INDEX IF EXISTS public.dart_disclosures_status_dispatch_idx;
DROP INDEX IF EXISTS public.dart_telegram_chunks_delivery_unknown_idx;
DROP INDEX IF EXISTS public.dart_telegram_chunks_delivery_identity_unique;
DROP INDEX IF EXISTS public.dart_telegram_chunks_delivery_identity_g0_unique;
ALTER TABLE public.dart_digest_runs DROP COLUMN IF EXISTS generation;
ALTER TABLE public.dart_telegram_chunks DROP COLUMN IF EXISTS logical_key;
ALTER TABLE public.dart_telegram_chunks DROP COLUMN IF EXISTS generation;
ALTER TABLE public.dart_telegram_chunks DROP COLUMN IF EXISTS chat_id;
ALTER TABLE public.dart_disclosures DROP COLUMN IF EXISTS dispatch_generation;
DROP TABLE IF EXISTS public.dart_delivery_policy;

COMMIT;
