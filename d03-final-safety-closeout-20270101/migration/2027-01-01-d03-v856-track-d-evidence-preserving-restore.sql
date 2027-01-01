-- ============================================================================
-- D-03 v8.56 Track D DELTA2 — 증거 보존 롤백 복원 (EXT-D-MIG01 · EXT-DD1-M04, 2027-01-01, DRAFT)
-- 상태: 초안(DRAFT) — 격리 PG(127.0.0.1:55493) 드라이런 전용. 운영 기본 경로가 아니다.
--       운영 기본 경로 = 스키마 유지 애플리케이션 롤백(신규 컬럼·정책 테이블 유지, 전송 차단 상태).
-- 전제: 마이그레이션 SQL 재적용 후 이 파일을 실행한다.
-- EXT-DD1-M04 보강 — 복원 SQL **자체가** 강제하는 계약:
--   · 스냅샷 신원: 세션 설정 d03.restore_snapshot_id 가 있으면 그 스냅샷, 없으면 매니페스트의 **최신** 스냅샷.
--     매니페스트에 없는 스냅샷은 거부한다.
--   · 해시 대조: 아카이브 행마다 payload_sha256 = sha256(payload::text UTF8) 를 SQL 내부에서 재계산해 다르면 중단.
--   · 누락: 스냅샷 행 수가 매니페스트와 다르거나, 아카이브 대상 행이 대상 테이블에 없으면 중단.
--   · 최신 증거 보호: 아카이브에 없는 더 새로운 신규 컬럼 증거가 대상 테이블에 있으면 덮어쓰지 않고 중단.
--   · 동시 쓰기 차단: 대상 테이블을 ACCESS EXCLUSIVE 로 잠그고 한 트랜잭션에서 복원·검증한다.
--   · 복원 후 대조: 복원된 컬럼 값이 아카이브 payload 와 일치하는지 재확인하고 다르면 중단(전체 ROLLBACK).
-- ============================================================================
BEGIN;

-- ⓪ 복원 스냅샷 선택 — 지정값이 없으면 최신 매니페스트 스냅샷.
DO $$
DECLARE v_snapshot text;
BEGIN
  v_snapshot := NULLIF(current_setting('d03.restore_snapshot_id', true), '');
  IF v_snapshot IS NULL THEN
    SELECT snapshot_id INTO v_snapshot
      FROM public.d03_track_d_evidence_archive_manifest
     ORDER BY created_at DESC, snapshot_id DESC
     LIMIT 1;
  END IF;
  IF v_snapshot IS NULL THEN
    RAISE EXCEPTION 'restore refused: no evidence archive snapshot is registered';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive_manifest WHERE snapshot_id = v_snapshot) THEN
    RAISE EXCEPTION 'restore refused: snapshot % is not registered in manifest', v_snapshot;
  END IF;
  PERFORM set_config('d03.restore_snapshot_id', v_snapshot, true);
END $$;

-- ① 동시 쓰기 차단 — 복원 대상 테이블 전체를 트랜잭션 끝까지 배타 잠금한다.
LOCK TABLE public.dart_telegram_chunks, public.dart_disclosures, public.dart_digest_runs
  IN ACCESS EXCLUSIVE MODE;
-- 정책 테이블은 존재할 때만 잠근다(마이그레이션 재적용 후에는 존재한다).
DO $$
BEGIN
  IF to_regclass('public.dart_delivery_policy') IS NOT NULL THEN
    LOCK TABLE public.dart_delivery_policy IN ACCESS EXCLUSIVE MODE;
  END IF;
END $$;

-- ② 무결성 사전 검증 — 스냅샷 행 수·해시·누락·최신 증거 덮어쓰기 금지.
DO $$
DECLARE v_snapshot text := current_setting('d03.restore_snapshot_id');
        m public.d03_track_d_evidence_archive_manifest%ROWTYPE;
        got_total bigint; bad_hash bigint; missing_targets bigint; newer_new_cols bigint;
BEGIN
  SELECT * INTO m FROM public.d03_track_d_evidence_archive_manifest WHERE snapshot_id = v_snapshot FOR SHARE;
  IF NOT FOUND THEN
    RAISE EXCEPTION 'restore refused: manifest row missing for snapshot %', v_snapshot;
  END IF;
  SELECT count(*) INTO got_total FROM public.d03_track_d_evidence_archive WHERE snapshot_id = v_snapshot;
  IF got_total <> m.total_rows THEN
    RAISE EXCEPTION 'restore refused: archive row count % != manifest %', got_total, m.total_rows;
  END IF;

  -- 해시 내부 대조 — payload_sha256 이 실제 payload 와 다르면 중단.
  SELECT count(*) INTO bad_hash
    FROM public.d03_track_d_evidence_archive a
   WHERE a.snapshot_id = v_snapshot
     AND a.payload_sha256 <> encode(sha256(convert_to(a.payload::text, 'UTF8')), 'hex');
  IF bad_hash > 0 THEN
    RAISE EXCEPTION 'restore refused: archive payload hash mismatch rows=%', bad_hash;
  END IF;

  -- 누락 — 아카이브가 가리키는 대상 행이 사라졌으면 중단.
  SELECT count(*) INTO missing_targets FROM (
    SELECT a.entity, a.entity_id FROM public.d03_track_d_evidence_archive a WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_telegram_chunks'
     AND NOT EXISTS (SELECT 1 FROM public.dart_telegram_chunks c WHERE c.id::text = a.entity_id)
    UNION ALL
    SELECT a.entity, a.entity_id FROM public.d03_track_d_evidence_archive a WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_disclosures'
     AND NOT EXISTS (SELECT 1 FROM public.dart_disclosures d WHERE d.id::text = a.entity_id)
    UNION ALL
    SELECT a.entity, a.entity_id FROM public.d03_track_d_evidence_archive a WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_digest_runs'
     AND NOT EXISTS (SELECT 1 FROM public.dart_digest_runs r WHERE r.id::text = a.entity_id)
  ) missing;
  IF missing_targets > 0 THEN
    RAISE EXCEPTION 'restore refused: % target rows in snapshot % are missing', missing_targets, v_snapshot;
  END IF;

  -- 최신 증거 보호 — 스냅샷 이후 생긴 신규 증거가 있으면 덮어쓰지 않는다.
  SELECT
    (SELECT count(*) FROM public.dart_telegram_chunks c
      WHERE (c.logical_key IS NOT NULL OR c.chat_id IS NOT NULL OR COALESCE(c.generation, 0) <> 0)
        AND NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive a WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_telegram_chunks' AND a.entity_id = c.id::text))
    + (SELECT count(*) FROM public.dart_disclosures d
      WHERE COALESCE(d.dispatch_generation, 0) <> 0
        AND NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive a WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_disclosures' AND a.entity_id = d.id::text))
    + (SELECT count(*) FROM public.dart_digest_runs r
      WHERE COALESCE(r.generation, 0) <> 0
        AND NOT EXISTS (SELECT 1 FROM public.d03_track_d_evidence_archive a WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_digest_runs' AND a.entity_id = r.id::text))
  INTO newer_new_cols;
  IF newer_new_cols > 0 THEN
    RAISE EXCEPTION 'restore refused: % rows hold newer evidence not present in snapshot %', newer_new_cols, v_snapshot;
  END IF;
END $$;

-- ③ 조각 증거 복원(행은 그대로 있으므로 새 컬럼 값만 되돌린다).
UPDATE public.dart_telegram_chunks c
   SET logical_key = a.payload->>'logical_key',
       chat_id = a.payload->>'chat_id',
       message_type = COALESCE(a.payload->>'message_type', c.message_type),
       generation = COALESCE((a.payload->>'generation')::integer, 0)
  FROM public.d03_track_d_evidence_archive a
 WHERE a.snapshot_id = current_setting('d03.restore_snapshot_id')
   AND a.entity = 'dart_telegram_chunks' AND a.entity_id = c.id::text;

-- ④ 공시 발송 세대 복원.
UPDATE public.dart_disclosures d
   SET dispatch_generation = COALESCE((a.payload->>'dispatch_generation')::integer, 0)
  FROM public.d03_track_d_evidence_archive a
 WHERE a.snapshot_id = current_setting('d03.restore_snapshot_id')
   AND a.entity = 'dart_disclosures' AND a.entity_id = d.id::text;

-- ⑤ 다이제스트 세대 복원.
UPDATE public.dart_digest_runs r
   SET generation = COALESCE((a.payload->>'generation')::integer, 0)
  FROM public.d03_track_d_evidence_archive a
 WHERE a.snapshot_id = current_setting('d03.restore_snapshot_id')
   AND a.entity = 'dart_digest_runs' AND a.entity_id = r.id::text;

-- ⑥ 지속 정책 복원.
INSERT INTO public.dart_delivery_policy (id, suppress_telegram, updated_at)
SELECT COALESCE((a.payload->>'id')::integer, 1),
       COALESCE((a.payload->>'suppress_telegram')::boolean, false),
       COALESCE((a.payload->>'updated_at')::timestamp with time zone, now())
  FROM public.d03_track_d_evidence_archive a
 WHERE a.snapshot_id = current_setting('d03.restore_snapshot_id')
   AND a.entity = 'dart_delivery_policy'
ON CONFLICT (id) DO UPDATE
  SET suppress_telegram = EXCLUDED.suppress_telegram, updated_at = EXCLUDED.updated_at;

-- ⑦ 복원 후 대조 — 복원된 값이 아카이브 payload 와 다르면 전체를 롤백한다.
DO $$
DECLARE v_snapshot text := current_setting('d03.restore_snapshot_id');
        mismatch bigint;
BEGIN
  SELECT count(*) INTO mismatch FROM (
    SELECT a.entity_id FROM public.d03_track_d_evidence_archive a
      JOIN public.dart_telegram_chunks c ON c.id::text = a.entity_id
     WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_telegram_chunks'
       AND (c.logical_key IS DISTINCT FROM (a.payload->>'logical_key')
            OR c.chat_id IS DISTINCT FROM (a.payload->>'chat_id')
            OR COALESCE(c.generation, 0) <> COALESCE((a.payload->>'generation')::integer, 0))
    UNION ALL
    SELECT a.entity_id FROM public.d03_track_d_evidence_archive a
      JOIN public.dart_disclosures d ON d.id::text = a.entity_id
     WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_disclosures'
       AND COALESCE(d.dispatch_generation, 0) <> COALESCE((a.payload->>'dispatch_generation')::integer, 0)
    UNION ALL
    SELECT a.entity_id FROM public.d03_track_d_evidence_archive a
      JOIN public.dart_digest_runs r ON r.id::text = a.entity_id
     WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_digest_runs'
       AND COALESCE(r.generation, 0) <> COALESCE((a.payload->>'generation')::integer, 0)
    UNION ALL
    SELECT a.entity_id FROM public.d03_track_d_evidence_archive a
      JOIN public.dart_delivery_policy p ON p.id::text = a.entity_id
     WHERE a.snapshot_id = v_snapshot AND a.entity = 'dart_delivery_policy'
       AND (p.suppress_telegram IS DISTINCT FROM COALESCE((a.payload->>'suppress_telegram')::boolean, false))
  ) diff;
  IF mismatch > 0 THEN
    RAISE EXCEPTION 'restore post-check failed: % rows do not match archived payload (rolled back)', mismatch;
  END IF;
END $$;

COMMIT;
