-- ============================================================================
-- D-03 v8.56 Track D DELTA2 — 증거 보존 롤백 (EXT-D-MIG01 · EXT-DD1-M04, 2027-01-01, DRAFT)
-- 상태: 초안(DRAFT) — 격리 PG(127.0.0.1:55493) 드라이런 전용. 운영 기본 복구 경로가 아니다.
--       운영 기본 경로 = **스키마 유지 애플리케이션 롤백**(신규 컬럼·정책 테이블 유지, 전송 차단 상태에서 앱만 되돌림).
-- 목적: 신규 스키마(전달 신원·세대·지속 정책)가 쌓인 뒤에도 발송 증거를 잃지 않고
--       이전 앱과 호환되는 스키마로 되돌린다.
-- 절차: ① 이 파일 실행(증거를 스냅샷 신원과 함께 해시 보관 후 컬럼 제거)
--       → ② 필요 시 이전 앱 가동(컬럼 없는 상태)
--       → ③ 마이그레이션 SQL 재적용
--       → ④ ...-evidence-preserving-restore.sql 로 **같은 스냅샷**만 복원(해시 내부 대조).
-- EXT-DD1-M04 보강:
--   · 스냅샷 신원(snapshot_id): 실행마다 새로 발급(세션 설정 d03.archive_snapshot_id 로 지정 가능).
--     PK = (snapshot_id, entity, entity_id) — 이전 스냅샷을 덮어쓰지 않는다(과거 상태 보존).
--   · 매니페스트(d03_track_d_evidence_archive_manifest)에 행 수·생성 시각을 기록한다.
--   · 누락 확인은 **이번 스냅샷** 범위에서 한다. 하나라도 빠지면 ROLLBACK 한다(증거 유실 금지).
-- ============================================================================
BEGIN;

-- ⓪ 이번 롤백의 스냅샷 신원 — 호출자가 트랜잭션 전에 d03.archive_snapshot_override 를 지정한 경우가 아니면
--    마이크로초 시각으로 **매 실행 새로 발급**한다. 트랜잭션 로컬(true)이라 커밋 뒤 세션에 남지 않는다(재실행 시 같은 스냅샷 재사용 금지).
SELECT set_config(
  'd03.archive_snapshot_id',
  COALESCE(NULLIF(current_setting('d03.archive_snapshot_override', true), ''), 'snap_' || to_char(clock_timestamp(), 'YYYYMMDDHH24MISSUS')),
  true
) AS archive_snapshot_id;

CREATE TABLE IF NOT EXISTS public.d03_track_d_evidence_archive (
  snapshot_id text NOT NULL,
  entity text NOT NULL,
  entity_id text NOT NULL,
  payload jsonb NOT NULL,
  payload_sha256 text NOT NULL,
  archive_reason text NOT NULL DEFAULT 'mig01_rollback',
  archived_at timestamp with time zone NOT NULL DEFAULT now(),
  PRIMARY KEY (snapshot_id, entity, entity_id)
);

-- DELTA1 초안 테이블(PK: entity, entity_id)이 이미 있으면 스냅샷 열을 추가하고 기존 행을 'legacy_unbound' 스냅샷으로 보존한다.
DO $$
DECLARE has_snapshot boolean; old_pk text;
BEGIN
  SELECT EXISTS (
    SELECT 1 FROM information_schema.columns
     WHERE table_schema = 'public' AND table_name = 'd03_track_d_evidence_archive' AND column_name = 'snapshot_id'
  ) INTO has_snapshot;
  IF NOT has_snapshot THEN
    ALTER TABLE public.d03_track_d_evidence_archive ADD COLUMN snapshot_id text;
    UPDATE public.d03_track_d_evidence_archive SET snapshot_id = 'legacy_unbound' WHERE snapshot_id IS NULL;
    ALTER TABLE public.d03_track_d_evidence_archive ALTER COLUMN snapshot_id SET NOT NULL;
  END IF;
  SELECT conname INTO old_pk
    FROM pg_constraint
   WHERE conrelid = 'public.d03_track_d_evidence_archive'::regclass AND contype = 'p'
   LIMIT 1;
  IF old_pk IS NOT NULL THEN
    EXECUTE format('ALTER TABLE public.d03_track_d_evidence_archive DROP CONSTRAINT %I', old_pk);
  END IF;
  ALTER TABLE public.d03_track_d_evidence_archive
    ADD CONSTRAINT d03_track_d_evidence_archive_pkey PRIMARY KEY (snapshot_id, entity, entity_id);
END $$;

CREATE TABLE IF NOT EXISTS public.d03_track_d_evidence_archive_manifest (
  snapshot_id text PRIMARY KEY,
  created_at timestamp with time zone NOT NULL DEFAULT now(),
  chunk_rows bigint NOT NULL,
  disclosure_rows bigint NOT NULL,
  digest_rows bigint NOT NULL,
  policy_rows bigint NOT NULL,
  total_rows bigint NOT NULL
);

-- ① 전달 신원·세대가 있는 조각 증거 — 새 컬럼 중 하나라도 값이 있으면 보관한다.
INSERT INTO public.d03_track_d_evidence_archive (snapshot_id, entity, entity_id, payload, payload_sha256)
SELECT current_setting('d03.archive_snapshot_id'), 'dart_telegram_chunks', c.id::text, to_jsonb(c),
       encode(sha256(convert_to(to_jsonb(c)::text, 'UTF8')), 'hex')
  FROM public.dart_telegram_chunks c
 WHERE c.logical_key IS NOT NULL OR c.chat_id IS NOT NULL OR c.generation <> 0
ON CONFLICT (snapshot_id, entity, entity_id) DO NOTHING;

-- ② 세대가 1 이상인 공시 발송 세대.
INSERT INTO public.d03_track_d_evidence_archive (snapshot_id, entity, entity_id, payload, payload_sha256)
SELECT current_setting('d03.archive_snapshot_id'), 'dart_disclosures', d.id::text, to_jsonb(d),
       encode(sha256(convert_to(to_jsonb(d)::text, 'UTF8')), 'hex')
  FROM public.dart_disclosures d
 WHERE d.dispatch_generation <> 0
ON CONFLICT (snapshot_id, entity, entity_id) DO NOTHING;

-- ③ 다이제스트 세대.
INSERT INTO public.d03_track_d_evidence_archive (snapshot_id, entity, entity_id, payload, payload_sha256)
SELECT current_setting('d03.archive_snapshot_id'), 'dart_digest_runs', r.id::text, to_jsonb(r),
       encode(sha256(convert_to(to_jsonb(r)::text, 'UTF8')), 'hex')
  FROM public.dart_digest_runs r
 WHERE r.generation <> 0
ON CONFLICT (snapshot_id, entity, entity_id) DO NOTHING;

-- ④ 지속 무발송 정책 상태(싱글턴 1행).
INSERT INTO public.d03_track_d_evidence_archive (snapshot_id, entity, entity_id, payload, payload_sha256)
SELECT current_setting('d03.archive_snapshot_id'), 'dart_delivery_policy', p.id::text, to_jsonb(p),
       encode(sha256(convert_to(to_jsonb(p)::text, 'UTF8')), 'hex')
  FROM public.dart_delivery_policy p
ON CONFLICT (snapshot_id, entity, entity_id) DO NOTHING;

-- ⑤ 보관 확인 — 이번 스냅샷에 대상 행이 하나라도 빠졌으면 여기서 멈춘다.
DO $$
DECLARE v_snapshot text := current_setting('d03.archive_snapshot_id');
        missing_chunks bigint; missing_disclosures bigint; missing_digests bigint; missing_policy bigint;
        n_chunks bigint; n_disclosures bigint; n_digests bigint; n_policy bigint;
BEGIN
  SELECT count(*) INTO missing_chunks FROM public.dart_telegram_chunks c
   WHERE (c.logical_key IS NOT NULL OR c.chat_id IS NOT NULL OR c.generation <> 0)
     AND NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive a WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_telegram_chunks' AND a.entity_id = c.id::text);
  SELECT count(*) INTO missing_disclosures FROM public.dart_disclosures d
   WHERE d.dispatch_generation <> 0
     AND NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive a WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_disclosures' AND a.entity_id = d.id::text);
  SELECT count(*) INTO missing_digests FROM public.dart_digest_runs r
   WHERE r.generation <> 0
     AND NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive a WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_digest_runs' AND a.entity_id = r.id::text);
  SELECT count(*) INTO missing_policy FROM public.dart_delivery_policy p
   WHERE NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive a WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_delivery_policy' AND a.entity_id = p.id::text);
  IF missing_chunks + missing_disclosures + missing_digests + missing_policy > 0 THEN
    RAISE EXCEPTION 'evidence archive incomplete: chunks=%, disclosures=%, digests=%, policy=%', missing_chunks, missing_disclosures, missing_digests, missing_policy;
  END IF;
  SELECT count(*) INTO n_chunks FROM public.d03_track_d_evidence_archive WHERE snapshot_id = v_snapshot AND entity = 'dart_telegram_chunks';
  SELECT count(*) INTO n_disclosures FROM public.d03_track_d_evidence_archive WHERE snapshot_id = v_snapshot AND entity = 'dart_disclosures';
  SELECT count(*) INTO n_digests FROM public.d03_track_d_evidence_archive WHERE snapshot_id = v_snapshot AND entity = 'dart_digest_runs';
  SELECT count(*) INTO n_policy FROM public.d03_track_d_evidence_archive WHERE snapshot_id = v_snapshot AND entity = 'dart_delivery_policy';
  INSERT INTO public.d03_track_d_evidence_archive_manifest
    (snapshot_id, chunk_rows, disclosure_rows, digest_rows, policy_rows, total_rows)
  VALUES (v_snapshot, n_chunks, n_disclosures, n_digests, n_policy, n_chunks + n_disclosures + n_digests + n_policy)
  ON CONFLICT (snapshot_id) DO NOTHING;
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
