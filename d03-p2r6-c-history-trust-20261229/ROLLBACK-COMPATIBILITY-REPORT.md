# D-03 P2-R6-C — 무DDL 봉투 v2 롤백 호환성 실측 보고서

- 작성: 2026-12-29 (Asia/Seoul) · D-03 P2-R6-C
- 질문(v8.36 §10.5·§21 우선순위 3): **무DDL 봉투 v2 데이터가 저장된 상태에서 이전 버전 코드(HEAD/R4-G)로 내려가면 신규 봉투를 일반 관리자 초안으로 오인하는가?**
- 실측 환경: 격리 PostgreSQL 18.7 `127.0.0.1:55451` · 새 코드(R6-C) 실 `dist/app.mjs` · 구 코드 실 dist 3종
  - 새 코드: `/workspace/.tmp/d03_r6c/dart` (HEAD `2d06f523` + cumulative-r5 `9dd8e96f` + R6-C `r6c-from-r5g.patch`)
  - 구 HEAD: `/workspace/.tmp/d03_r6c/dart-head` (제품 HEAD `2d06f5234018261301610ca72474a69fda299223`, `dist/index.mjs` 기동 경로)
  - 구 R4-G: `/workspace/.tmp/d03_r6c/dart-r4g` (HEAD + cumulative-r4 `91e1613e…`, `dist/app.mjs`)
  - 구 R5-C 디코더 비교: `/workspace/.tmp/d03_r6c/dart-r5g` (R5-G 기준선 모듈)
- 증거: `results/rollback/r6c-rollback.json` (22/22 PASS) · `results/reach/r6c-legacy-reach.json` (5/5 PASS) · 서버 로그 3종 · HTTP/egress 로그

---

## 1. 결론

> **오인한다. 무DDL 봉투 v2 가 한 행이라도 남아 있는 DB 로 HEAD 를 되돌리면 봉투가 관리자 초안으로 취급되어 실제 저장값 오염까지 일어나고, R4-G 로 되돌리면 직접 스냅샷이 추정값으로 회귀한다. 따라서 가드(다운그레이드) 없이 R5-C/R6-C 경계를 넘는 롤백은 금지해야 한다.**

| 구 버전 | 읽기 결과 | 실제 피해(실측) | 위험도 |
|---|---|---|---|
| **HEAD `2d06f523`** | GET 이력이 봉투를 해독하지 않고 `correctedExtracted` 에 **봉투 객체 그대로** 반환(일반 초안으로 오인) | HEAD 관리자 UI 복구 핸들러가 `correctedExtracted` 를 그대로 POST `extracted` 로 보내므로 **HTTP 200 후 `dart_disclosures.extracted` 가 봉투 객체로 덮여 오염**, 세력지도 사본에도 봉투 키 전파, 이력 2→3 | **높음(데이터 오염)** |
| **R4-G** | `submittedDraft`·`correctedExtracted` 가 봉투 객체(제출 초안 오인). `afterStoredBasis` 는 `next-before-stored`/`current-stored` 추정으로 회귀 | 이력#1 복원 200 후 저장값이 직접 스냅샷 S1(100억)이 아니라 **추정값 150억**(`RB-A 자동 재파싱`)으로 저장 — EXT-R4-10 회귀 재발. 복원 이력 자체는 봉투 없는 일반 초안으로 기록 | **높음(신뢰 근거 회귀)** |
| (참고) R5-C 씰 이전 디코더 | 씰 없는 레거시 동형 초안을 `direct` 로 인정 | R4-G API 가 같은 모양 초안을 실제로 저장할 수 있음(도달 가능) | R6-C 씰로 격리 완료 |

---

## 2. 실측 시나리오 (새 코드로 봉투 v2 상태 구성)

모든 조작은 실제 HTTP(`dist/app.mjs`)와 실 PG18.7 에서 수행했다. 구 버전 측정 사이에는 전체 public 테이블 스냅샷으로 DB 상태를 정확히 되돌렸다.

1. **Report A** (`receipt 209912310000001`, 정본+세력지도 사본 `bfKeep:"bf-keep"`, `bfReinforce:{seed:1}`)
   - 새 코드 정본 정정#1 → 저장 S1 = `{fundingAmount:10,000,000,000, legacyNote:"RB-A 정정#1 직후", conversionPrice:5,000}` (이력 #1, 봉투 v2 `EDIT`·`source:disclosure`·`integrity:sha256:…`)
   - 외부 재파싱 시뮬레이션: 정본 저장값을 `fundingAmount:15,000,000,000, legacyNote:"RB-A 자동 재파싱"` 으로 덮음
   - 새 코드 정본 정정#2 → 저장 S2 = `{fundingAmount:15,000,000,000, legacyNote:"RB-A 정정#2 재파싱 후", conversionPrice:5,000}` (이력 #2, 봉투 v2)
2. **Report B**: 정본 정정#1 → 외부 변경 → 새 코드 이력 복원 → 이력 2건(EDIT 봉투 + RESTORE 봉투, `restoreOfCorrectionId=첫 행`)
3. **Report C**: 봉투 키 없는 평범한 레거시 초안 이력 1건
4. **Report D**: 비신뢰 봉투(씰 없는 v2 동형 초안) 이력 1건

기준 행 수: 예약 키 봉투 행 5 = 정상 direct 4(A 2 + B 2) + 비신뢰 1(D) · 레거시 1(C).

> 참고(투명 기재): HEAD 는 `R2-D` 이전 코드라 새 프로세스에서 첫 관리자 POST 가 `persistExtracted` 안의 `ensureDisclosureDispatchSchema()`(트랜잭션 내 DDL)로 self-deadlock(57014, 15s)에 빠진다. 운영의 성숙한 HEAD 프로세스(schema warm 완료)를 재현하기 위해 실측은 HEAD 의 실제 기동 진입점 `dist/index.mjs` 로 띄워 `"[DB Init] 원문 보관 표·발송 상태 열 확인"` 로그까지 끝난 뒤 같은 요청을 보냈다(`scripts/serve_tree.mjs` index 모드). 실패한 self-deadlock 은 봉투와 무관한 기존 결함이며, 이번 결론은 운영 기동 경로의 실측이다.

---

## 3. 실측 결과

### 3.1 HEAD `2d06f523` — 봉투를 일반 초안으로 오인 + 복구 시 데이터 오염

**GET `/api/admin/reports/1/extraction-corrections` (HTTP 200)**
- 이력#1 행 키: `id, receiptNo, previousExtracted, correctedExtracted, reason, createdAt` (HEAD 에는 `submittedDraft`·`afterStored` 분리 필드가 없음)
- `correctedExtracted` 키(7개): `source, integrity, operation, afterStored, submittedDraft, restoreOfCorrectionId, __d03CorrectionHistory`
- 즉 **봉투 전체가 "관리자가 제출한 초안" 자리에 그대로 노출**된다(오인 실측 `misreadAsDraft=true`).

**HEAD 구 UI 복구 경로 그대로 POST**
- 근거 코드: HEAD `artifacts/dart-admin/src/pages/reports/detail.tsx` L722~744 — `handleRestoreExtractionCorrection(correctionId, correctedExtracted, reason)` 가 `body: { extracted: correctedExtracted, ... }` 로 보낸다. L1767·L1789 가 이력 카드의 `correction.correctedExtracted` 를 그대로 넘긴다.
- 요청: `previousExtracted = 현재 저장 S2`, `extracted = GET 이력#1.correctedExtracted(봉투 객체)`, 사유 8자 이상
- **응답: HTTP 200** (헤더 서버 로그 `POST /api/admin/reports/1/extraction-corrections → statusCode 200`)
- **저장 결과**:
  - `dart_disclosures.extracted` 키: `source, integrity, operation, afterStored, submittedDraft, restoreOfCorrectionId, __d03CorrectionHistory` — **보고서 추출값이 봉투로 오염**
  - `dart_power_map_disclosures.extracted` 키: `bfKeep, source, integrity, operation, afterStored, bfReinforce, submittedDraft, restoreOfCorrectionId, __d03CorrectionHistory` — **세력지도 사본에도 전파**
  - 이력 행 수 2 → 3 (HEAD 가 봉투를 corrected_extracted 로 새 이력에 기록)
- 이 오염은 Telegram·요약·검색·원장 등 `extracted` 소비 경로 전체의 금융값을 파괴한다. 운영 DB 접근 없이 합성 fixture 로만 실측했으며 운영 오염을 관찰한 것은 아니다.

### 3.2 R4-G — 제출 초안 오인 + 직접 스냅샷 회귀(추정값 복원)

**GET `/api/admin/reports/1/extraction-corrections` (HTTP 200)**
| 이력 | `submittedDraft` | `correctedExtracted` | `afterStoredBasis` | `afterStored.fundingAmount` |
|---|---|---|---|---:|
| #1 | 봉투 객체(키 7개) | 봉투 객체 | `next-before-stored` | **15,000,000,000** (다음 정정 직전 추정값 = 외부 재파싱값) |
| #2 | 봉투 객체 | 봉투 객체 | `current-stored` | 현재 저장값 |

- `submittedDraftIsEnvelope=true` (R4-G UI `detail.tsx` L1833~1839 의 `extended.afterStored ?? correction.correctedExtracted`, `changedExtractedKeys(beforeStored, afterStored)` 경로가 봉투를 초안·스냅샷으로 취급)
- 직접 스냅샷에 보존된 정정#1 직후 실제값은 **S1 = 10,000,000,000** 이지만 R4-G 는 이를 보지 못하고 추정값 150억을 `afterStored` 로 노출 — EXT-R4-10(가장 심각했던 BLOCKER) 회귀.

**R4-G 이력#1 복원 POST** (`restoreCorrectionId = 1`, 본문은 R4-G GET 상세의 `extracted`/`extractionVersion` 사용)
- **응답: HTTP 200**
- 저장 결과: 정본 `{fundingAmount:15,000,000,000, legacyNote:"RB-A 자동 재파싱", conversionPrice:5,000}` — **추정값 150억이 저장**(정정#1 직후 실제값 100억 아님)
- 새 복원 이력 행의 `corrected_extracted` = `{fundingAmount:15,000,000,000, legacyNote:"RB-A 자동 재파싱", conversionPrice:5,000}` (봉투 없는 일반 초안; R4-G 복원 경로는 봉투를 직접 쓰지는 않음)
- 이력 행 수 2 → 3

### 3.3 EXT-R5-12 레거시 형상 충돌 도달 가능성 (`results/reach/r6c-legacy-reach.json` 5/5)

| 단계 | 관측 |
|---|---|
| 구 R4-G API POST `extracted={__d03CorrectionHistory:2, submittedDraft:…, afterStored:…, source:"disclosure", operation:"EDIT", restoreOfCorrectionId:null}` (씰 없음) | **HTTP 200** · `corrected_extracted` 에 같은 객체 그대로 저장(스키마 `zod.record(string, unknown)` 통과) — 도달 가능 |
| 구 R5-C 디코더로 같은 객체 해독 | `kind="direct"` — 씰 도입 전에는 직접 스냅샷으로 승격되었음 |
| R6-C 디코더로 같은 객체 해독 | `kind="malformed"`, `issue="ENVELOPE_INTEGRITY_MISSING"` — 격리 |
| R6-C 이력 GET / 복원 시도 | `UNVERIFIED·afterStored=null·restorable=false` / **409 `RESTORE_SNAPSHOT_UNVERIFIED`** · 보고서·이력 무변경 |

---

## 4. 대응 계약과 안전 가드 (구현 완료)

### 4.1 계약 문구

> 무DDL 봉투 v2 는 `corrected_extracted` jsonb 의 저장 형식 변경이다. 구 코드는 이를 해독하지 못하므로 **봉투 행이 0건이 되기 전에는 R5-C/R6-C 이전 코드로 롤백하지 않는다.** 롤백 전에는 `rollback_guard.mjs --mode check` 가 rc 0 으로 통과해야 하며, 봉투가 있으면 `--mode downgrade` 로 정상 봉투를 `submittedDraft` 로 되돌리고(원 봉투는 아카이브) 봉투 0건을 검증한 뒤에만 구 코드를 배포한다.

### 4.2 제품 모듈 내 판정 함수 (라우트 무변경)

- `classifyCorrectionHistoryRowForRollback(record)`
  - 봉투 키 없음 → `keep_legacy`
  - 정상 direct 봉투 → `downgrade_to_draft` (`draft=submittedDraft`, 원 `envelope`, `operation`, `source`)
  - 비신뢰·깨진 봉투(씰 없음·불일치·링크 모순·형상 오류 포함) → `block_untrusted` (`issue`, `fallbackDraft=submittedDraft 객체 또는 null`)
- `summarizeCorrectionHistoryRollback(records)` → 건수·`blockedRowIds`·`rollbackSafeWithoutDowngrade`(봉투 0일 때만 true)·`rollbackSafeAfterDowngrade`(비신뢰 0일 때만 true)

### 4.3 운영 도구 `scripts/rollback_guard.mjs`

```bash
# 1) 확인 — 봉투가 있으면 rc 2 로 차단
node rollback_guard.mjs --dsn "$DATABASE_URL" \
  --module <api>/dist/lib/correction-history-snapshot.mjs --pg-module <api>/package.json --mode check

# 2) 다운그레이드 — 정상 봉투 → submittedDraft, 원 봉투 아카이브(sha256)
node rollback_guard.mjs ... --mode downgrade --backup rollback-backup.json
#    비신뢰 봉투가 있으면 기본 rc 3 차단. 대체 초안이 있는 비신뢰 행을 강제 치환하려면 --allow-untrusted
#    (대체 초안이 없는 비신뢰 행은 플래그와 무관하게 항상 차단)

# 3) (재전진 시) 아카이브로 원 봉투 왕복 복원
node rollback_guard.mjs ... --mode restore-backup --backup rollback-backup.json
```

종료코드: `0` 안전/완료 · `2` 봉투 잔존(무다운그레이드 롤백 불가) · `3` 비신뢰 봉투로 차단 · `1` 오류/백업 불일치.

동작 특성:
- `downgrade` 는 트랜잭션 안에서 `UPDATE ... SET corrected_extracted = draft::jsonb WHERE id=$1 AND corrected_extracted = 원봉투::jsonb` 로 낙관적 갱신(동시 변경 시 행 수 불일치로 전체 롤백).
- 아카이브 JSON: `{version:1, generatedAt, rows:[{id, receiptNo, action, issue, originalCorrectedExtracted, downgradedDraft}], sha256}` — `sha256` 은 rows 를 뺀 payload 문자열 해시. 봉투 스냅샷이 들어 있으므로 내부 보관 전용·저장소 커밋 금지.
- DDL 0 · 스키마 변경 0. 순수 데이터 다운그레이드다.

### 4.4 가드 실측 (실 PG18.7 55451, `results/rollback/r6c-rollback.json` 22/22)

| 단계 | 실측 결과 |
|---|---|
| `check` | **rc 2** · `{total:6, legacyRows:1, directEnvelopeRows:4, untrustedEnvelopeRows:1, envelopeRows:5, blockedRowIds:[6], rollbackSafeWithoutDowngrade:false, rollbackSafeAfterDowngrade:false}` · 비정상 행 6: `block_untrusted, ENVELOPE_INTEGRITY_MISSING` |
| `downgrade` (기본) | **rc 3** 차단 · `blocking:[{id:6, issue:"ENVELOPE_INTEGRITY_MISSING", hasFallbackDraft:true}]` · DB 봉투 5행 유지(무변경) |
| `downgrade --allow-untrusted --backup …-1.json` | **rc 0** · `downgraded:5` · 봉투 0행 · direct 4행 = `submittedDraft`(예: 이력#1 `{legacyNote:"RB-A 정정#1 직후", fundingAmount:10000000000, conversionPrice:5000, lowestAdjustmentPrice:null}`) · 비신뢰 행 6 = 대체 초안 `{fundingAmount:4000000000, legacyNote:"RB-D 격리 초안"}` · 레거시 행 5 불변 · backupSha256 `c85eef6cb5333d828c94b651d7ac7a986d3de6462f9dd9625f3dee43e48e135b` |
| `restore-backup …-1.json` | **rc 0** · `restored:5`, `mismatches:[]` · 봉투 5행 복원 · 이력#1 봉투가 기준 상태와 완전 일치 |
| `downgrade` 2회차 | **rc 0** · 봉투 0행 |
| 다운그레이드 후 **HEAD** GET | HTTP 200 · 이력#1 `correctedExtracted` 키 `legacyNote, fundingAmount, conversionPrice, lowestAdjustmentPrice` — 평문 초안 `RB-A 정정#1 직후` (봉투 키 0) |
| 다운그레이드 후 **HEAD 구 UI 복구 재실행** | POST **200** · 저장 extracted = 평문 초안(봉투 오염 없음) |
| 다운그레이드 후 **R4-G** GET | HTTP 200 · `submittedDraft`·`correctedExtracted` = 평문 초안(봉투 키 0) |

---

## 5. 롤백·재전진 운용 절차 (권고)

**롤백 전 (필수)**
1. 새 코드(R6-C 이상) 실행 환경에서 `rollback_guard.mjs --mode check` → rc 0 이 아니면 진행 중지.
2. `--mode downgrade --backup <내부보관 경로>/rollback-backup-YYYYMMDD-HHmmss.json` 실행.
   - rc 3 이면 비신뢰 봉투 행 목록을 사람이 확인: 대체 초안이 타당하면 `--allow-untrusted`, 아니면 해당 행을 별도 검토(자동 변환 금지).
3. rc 0(봉투 0행) 확인 후 이전 코드 배포.
4. 이전 코드에서 이력 GET 1건으로 `submittedDraft`/`correctedExtracted` 가 초안인지 확인(권고).

**재전진(다시 R6-C 이상으로 복귀)**
- 아카이브가 있으면 `--mode restore-backup --backup <파일>` 로 봉투 복원(현재 행이 다운그레이드 초안과 같을 때만 갱신, 불일치 행은 `mismatches` 로 보고).
- 아카이브 없이 다운그레이드된 행은 `afterStored` 직접 근거가 사라졌으므로 레거시(추정 근거·복원 거부)로 남는다. 재전진 후 복원이 필요하면 다운그레이드 전 아카이브를 반드시 보존해야 한다.

**롤백 중 확인된 한계**
- 가드는 새 코드 구현에 포함된 도구이므로, 구 코드로 이미 내려간 뒤에는 실행할 수 없다. 배포 파이프라인의 '이전 버전 롤백' 단계 앞에 가드 호출을 의무화해야 한다.
- 봉투 씰은 비밀키 없는 무결성 해시이므로 구 코드 시절의 악의적 요청이 씰을 위조해 봉투를 미리 심는 것까지는 막지 못한다(운영자 권한 신뢰 모델). 필요 시 서버 비밀키 HMAC 또는 전용 열·서명은 후속 설계.

---

## 6. EXT-R5-14 — 스키마 제안 부록 요약

`SCHEMA-CHANGE-PROPOSAL-ADDENDUM.md` 참조. 핵심 수정:
- 신규 `operation` 열은 **nullable, DEFAULT 없음** — 레거시 행에 `DEFAULT 'EDIT'` 를 주면 과거 복원 연산 이력의 의미가 바뀐다.
- 레거시 행: `operation = NULL`(미확인), `after_stored = NULL`, `restore_of_correction_id = NULL` 유지. 추정값 일괄 채움·임의 참조 생성 금지.
- v2 봉투에서 이행한 정상 `EDIT`/`RESTORE` 만 값을 채운다(봉투의 `operation`·`restoreOfCorrectionId` 가 씰 검증 통과한 행만).
- 전용 열과 봉투 이중 기록 중 값 불일치가 발견되면 한쪽을 우선 선택하지 않고 불일치 자체를 보존하며 **복원 보류**.
- 운영 DDL 은 이번 작번에서 실행하지 않는다(별도 승인 작번).
