-- ============================================================================
-- D-03 v8.56 Track D DELTA1 — 증거 보존 롤백 복원 (EXT-D-MIG01, 2027-01-01, DRAFT)
-- 전제: 마이그레이션 SQL 재적용 후 이 파일을 실행한다. 보관 해시를 행마다 대조한다.
-- ============================================================================
BEGIN;

-- ① 조각 증거 복원(행은 그대로 있으므로 새 컬럼 값만 되돌린다).
UPDATE public.dart_telegram_chunks c
   SET logical_key = a.payload->>'logical_key',
       chat_id = a.payload->>'chat_id',
       message_type = COALESCE(a.payload->>'message_type', c.message_type),
       generation = COALESCE((a.payload->>'generation')::integer, 0)
  FROM public.d03_track_d_evidence_archive a
 WHERE a.entity = 'dart_telegram_chunks' AND a.entity_id = c.id::text;

-- ② 공시 발송 세대 복원.
UPDATE public.dart_disclosures d
   SET dispatch_generation = COALESCE((a.payload->>'dispatch_generation')::integer, 0)
  FROM public.d03_track_d_evidence_archive a
 WHERE a.entity = 'dart_disclosures' AND a.entity_id = d.id::text;

-- ③ 다이제스트 세대 복원.
UPDATE public.dart_digest_runs r
   SET generation = COALESCE((a.payload->>'generation')::integer, 0)
  FROM public.d03_track_d_evidence_archive a
 WHERE a.entity = 'dart_digest_runs' AND a.entity_id = r.id::text;

-- ④ 지속 정책 복원.
INSERT INTO public.dart_delivery_policy (id, suppress_telegram, updated_at)
SELECT COALESCE((a.payload->>'id')::integer, 1),
       COALESCE((a.payload->>'suppress_telegram')::boolean, false),
       COALESCE((a.payload->>'updated_at')::timestamp with time zone, now())
  FROM public.d03_track_d_evidence_archive a
 WHERE a.entity = 'dart_delivery_policy'
ON CONFLICT (id) DO UPDATE
  SET suppress_telegram = EXCLUDED.suppress_telegram, updated_at = EXCLUDED.updated_at;

COMMIT;
