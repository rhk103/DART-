# D-03 P2-R15-B — 운영 가드 `r15b-1` (RESTORE 신원·상태 계약·전달/마감시간)

- 작성: 2026-12-31 (Asia/Seoul) · D-03 P2-R15-B (운영 도구 트랙 · `#181300` P2-R15 3트랙 병렬 승인)
- 대상 감사 의견: `/workspace/downloads/d03-v845-audit-reply-20261231.txt` (`EXT-R14-06`·`07`·`08`·`09` MAJOR, 제안 반례 `RB-146~159`) · 승인 상태 `approval_issued:false` 유지
- 범위: **저장소 밖 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용** — `/workspace/dart`·제품 코드·`rhk103/dart`·`IAAS`·기존 `R14-*` 산출물·GitHub push 무접촉
- 기준 가드: `r14b-1` (`c2a71b79586f808c3ea63bf205e9a00e7eb2abcbe276093155c611e760b4ca00`, 2,871줄 · 180,261 B)
- 결과물: **`r15b-1` sha256 `4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d`** (3,110줄 · 200,390 B) · 패치 `r15b-from-r14b.patch`(651줄 · 49,444 B · sha256 `84ca2db58552423254d54aeaff4fe2bf263595c8ac800511f2c1e952a9f116c0`, 추가 314 · 삭제 75 · `git apply -p1` 결과 sha 일치)
- 실행 환경: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`) **`127.0.0.1:55478`** (role/db `r15b_test`, 45테이블) · Node **v22.14.0** · 격리 트리 `/workspace/.tmp/d03_r15b/dart` = R14-G v3 최종 후보 트리(HEAD `2d06f523…` + `cumulative-r13-from-head.patch` + `r14a-from-r13g.patch` → tree **`617ef63cf2da6d909499b2fbf69972ede0333996`**, 1,504 추적파일, api dist 194파일)에서 직접 실행 · 완료 후 삭제

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| `EXT-R14-06` (MAJOR) 손상 v3 RESTORE 대상 신원·원본 귀속 | `restoreTargetIdentityIssue`·`restoreTargetAttributionIssue` 신설 — 대상 접수번호 부재 `RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT`(unproven), 대상 공시 ID 형상 오류(양의 안전 정수 아님/NULL) `RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID`(unproven), 대상 봉투의 `originReceiptNo/originDisclosureId` 불일치 `RESTORE_TARGET_ATTRIBUTION_SCOPE_MISMATCH`(conflict), `originCorrectionId`≠대상 행 id `RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH`(conflict, 동일 공시 내 상충 복원 계보). 손상 경로(`independentShapeProvenance`)와 정상 direct 경로(`rollbackTrustIssue`)에 동일 적용, 모두 강제 격리 목록에 등록 → rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED`·대체 초안 미보존·DB 무변경 |
| `EXT-R14-07` (MAJOR) 상태 계약 | `commitOutcome` 닫힌 허용목록(`COMMITTED`·`COMMITTED_RECHECK_FAILED`·`COMMIT_OUTCOME_UNKNOWN`·`ROLLED_BACK`·`NOT_STARTED`) 밖의 문자열은 `commitOutcome:unregistered:<값>` 위반(`stateContractValid=false`, NOT_STARTED 강등 금지, rc 0 → 1 강제). 상태 계약 위반 fail-closed 에서 `rollbackAllowed` 포함 행동 권한 전부 false. 최종 파생 `reconciliationRequired`/`operatorInterventionRequired`/`databaseReconciliationRequired`/`evidenceRepairRequired` 가 true 인데 `legacyCodeStartAllowed=true` 인 조합을 최종 불변식으로 차단 |
| `EXT-R14-08` (MAJOR) fallback 선기록·내구성 | 2단계 수명주기: ① 작성 시점에 아직 모르는 값은 `PENDING`/null(임시 스냅샷) → ② fallback 쓰기·file fsync·dir fsync·재읽기·stderr 시도가 끝난 뒤 실제 관찰값으로 같은 파일을 inode 확인 후 갱신(`snapshotPhase:"FINAL_AFTER_DELIVERY"`). `contentWritten`·`fileSynced`·`directorySynced`·`readbackVerified`·`delivered`·`durable`·`stderrDelivery` 분리 — `durable = written && directorySynced`(부모 fsync 실패 시 false, written=contentWritten&&fileSynced&&readbackVerified) |
| `EXT-R14-09` (MAJOR) 전체 출력 마감시간 | 하나의 절대 벽시계 예산(`deliveryStartedAt + ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS`)을 stdout·fallback·stderr·fallback 갱신·stderr 마커가 공유. 채널별 하위 마감 분배(stdout=남은 예산의 50%, stderr=남은 예산의 50%, 전체 마감 절대 불변). `writeAllSyncFd` 가 EAGAIN 뿐 아니라 **성공한 부분 쓰기 뒤에도** 경과 검사. `resultDelivery` 에 `deliveryBudgetMs`·`deliveryElapsedMs`·`stdoutDeadlineMs`·`stderrDeadlineMs`·`deliveryDeadlineExceeded` 기록. rc 7 DB 재대조 정책: 백업·완료 기록에 `runId` 기록 + 헤더에 "rc 7 은 DB 무변경을 뜻하지 않는다… runId 로 DB 변경과 운영 증거를 재대조" 명시 |
| 신규 반례 `RB-146~159` | **14/14 PASS** (`results/rb-r15b-post/r15b-rb.json`, 반복 2회 추가 14/14) · r14b-1 기준선 pre 대조 14/14 (결함 재현: RB-146·147·148 check 분류 proven, RB-152 stderr 선기록, RB-153 durable 과대, RB-154/155 시간 기록 없음, RB-156 runId 없음 — RB-149~151 은 r14b-1 에 주입 토큰이 없어 추출 단위 시험 `probe-r14b-1.json` 로 증명) |
| 기존 회귀 `RB-01~145` | **146/146 PASS** — r14b 26/26 · r13b 13/13 · r12b 19/19 · r11b 14/14 · r10c 18/18 · r9c 21/21 · r8c 18/18 · r7c 17/17 (실 PG18.7 55478, `r15b-1` sha `4183a264…`) |
| `IS TRUE` CHECK | **10/10** — `newAllMatch:true`(10/10) · `oldAllMatch:false`(9/10, 레거시 `operation=NULL,restoreOf=7` 허용 1건) · `tablesAfterReset:45` · `leftoverScratchTables:[]` (`results/ext-r7-15-check-truth.json`) |
| 변이 시험 | `MUT-R15B-01~17` **16 KILLED · 1 SURVIVED(투명 공개)** — 원본 sha 전후 동일 `restoredIdentical:true` (`results/mutations-r15b/summary.json`) |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`,`?? reports/` 무변경 · PG 정지·`postmaster.pid` 없음·postgres 프로세스 없음·55478 LISTEN 0(SO_REUSEADDR bind OK, TIME_WAIT 잔여만) · 임시 트리 `/workspace/.tmp/d03_r15b` 삭제 · `operationalCutoverReady:false` 유지 |

---

## 1. 결함 계열 원인 분석 (L1 현상 → L2 직접 원인 → L3 구현 구조 → L4 공통 설계 → L5 통제 실패)

### 1.1 EXT-R14-06 — 손상 v3 RESTORE 대상 신원 미입증 허용
- **L1 현상**: 손상(봉인 훼손)된 v3 RESTORE 행에서 대상 행의 `receipt_no` 가 NULL 이거나 `disclosure_id` 가 NULL(형상 오류)이면, r14b-1 은 대상 불일치 검사를 건너뛰고 `provenanceStatus:"proven"`·`exemptibleWithAllowUntrusted:true` 로 분류해 `--allow-untrusted` 로 대체 초안을 커밋할 수 있었다(check 실측: `issueClass:"shape"`, `provenanceStatus:"proven"` — `results/rb-r15b-pre/r15b-rb.json`).
- **L2 직접 원인**: `independentShapeProvenance`·`rollbackTrustIssue` 의 RESTORE 분기가 `targetReceiptRaw !== undefined && targetReceiptRaw !== null && String(...) !== receipt` / `typeof targetDisclosureRaw === "number" && safe && !== disclosureId` 조건으로 **값이 없으면 검사를 생략**했다. "명시적 불일치 없음 ≠ 독립 입증" 을 동치로 취급.
- **L3 구현 구조**: 대상 신원 비교가 "불일치 검사" 한 방향으로만 작성돼 부재·형상 오류를 표현할 status/issue 가 없었다. 대상 봉투 자신의 원천 귀속(`originReceiptNo`·`originDisclosureId`·`originCorrectionId`)도 해독 성공(`kind=direct`)과 `source` 일치만 확인하고 검증하지 않았다.
- **L4 공통 설계**: RESTORE 계보 검증이 "대상이 존재하고 해독되면 귀속됐다"로 축약돼, 대상 행의 **신원 입증**과 **원본 귀속**이 독립 필수 조건으로 강제되지 않았다.
- **L5 통제 실패**: RB-126 계열이 "대상 부재"만 시험하고 대상 신원 부재·형상 오류·상충 원본 귀속 반례가 없었다.
- **교정**: `restoreTargetIdentityIssue(target, receipt, disclosureId)` — 접수번호 문자열 비공백 필수(없으면 unproven `RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT`), 공시 ID 양의 안전 정수 필수(NULL·0·음수·비정수 → unproven `RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID`), 값 불일치 → conflict `RESTORE_TARGET_FOREIGN_SCOPE`, 대상 id 필수(unproven `RESTORE_TARGET_IDENTITY_ABSENT`). `restoreTargetAttributionIssue(targetDecoded, targetId, receipt, disclosureId)` — v3 대상 봉투의 `originReceiptNo/originDisclosureId` 불일치 → conflict `RESTORE_TARGET_ATTRIBUTION_SCOPE_MISMATCH`, `originCorrectionId`≠대상 id → conflict `RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH`. 두 함수를 손상 경로·direct 경로 모두에서 호출, 신규 issue 5종을 `PROVENANCE_QUARANTINE_ISSUES`(+unproven 3종을 `PROVENANCE_UNPROVEN_ISSUES`)에 등록.

### 1.2 EXT-R14-07 — 미등록 commitOutcome·상충 상태·rollbackAllowed 잔존
- **L1 현상**: `commitOutcome="UNRECOGNIZED_STATE"` 가 5개 분기 어디에도 걸리지 않아 `stateContractValid:true`·rc 0 으로 통과(추출 단위 실측: `probe-r14b-1.json` RB149 `stateContractValid:true`), `COMMITTED_RECHECK_FAILED`+`legacyCodeStartAllowed:true`+`reconciliationRequired:true` 공존(RB150 `valid:true·legacy:true`), 위반 fail-closed 에서도 `rollbackAllowed:true` 잔존(RB151 `valid:false·rollbackAllowed:true`).
- **L2 직접 원인**: `commitOutcome` 은 "비어 있지 않은 문자열"만 검사했고, `legacyCodeStartAllowed` 초기 검사는 자료 호환+증거만 보고 파생 재대조/개입 요구를 보지 않았으며, fail-closed 분기가 `rollbackAllowed` 를 낮추지 않았다.
- **L3 구현 구조**: 상태 파생(`commitConfirmedOutcome` 등)이 닫힌 목록이 아닌 4개 동등 비교의 부정으로 "아무것도 아님"을 허용했고, 권한 필드의 fail-closed 집합이 열거형으로 관리되지 않았다.
- **L4 공통 설계**: 상태 기계의 어휘(닫힌 집합)와 행동 권한(파생 사실에서 유도되는 허용)이 불변식으로 강제되지 않았다.
- **L5 통제 실패**: 정상 분기 조합·기존 5종 주입만 시험하고 미등록 값·재대조+기동허용 동시·위반 시 rollbackAllowed 반례가 없었다.
- **교정**: `COMMIT_OUTCOME_ALLOWED_VALUES` 닫힌 허용목록(위반 시 `commitOutcome:unregistered:<값>`, 값은 보존하고 사실 파생은 불명확으로 보수 처리). `ACTION_PERMISSION_KEYS=["legacyCodeStartAllowed","operationalCutoverPrerequisitesMet","rollbackAllowed"]`. 파생 재대조/개입 요구(`actionPermissionBlocked`)와 `legacyCodeStartAllowed=true` 동시 성립 금지(`legacyCodeStartAllowed:with-reconciliation-or-intervention-required`). 위반 fail-closed 에서 `rollbackAllowed=false` 강하. 시험 주입 3종 추가(`unregistered-commit-outcome`·`recheck-required-with-start-allowed`·`rollback-allowed-residual`).

### 1.3 EXT-R14-08 — fallback JSON 의 미래 stderr 성공·내구성 선기록
- **L1 현상**: fallback JSON 이 stderr 시도 전에 `stderrWritten:true`·`delivered:true`·`durable:true`·`fallbackWritten:true` 를 기재했다. stderr 가 실패해도 파일은 성공을 주장한다. 부모 디렉터리 fsync 실패는 `dirFsync` 문자열에만 남고 `durable` 은 `fallback.written` 과 동일했다.
- **L2 직접 원인**: fallback payload 를 쓰기 전에 최종 상태를 상수로 박아 넣었고, `written`/`durable` 을 단계별 결과의 합성으로 정의하지 않았다.
- **L3 구현 구조**: 한 번 쓰고 끝내는 단일 스냅샷만 있어 "작성 시점 사실"과 "전달 후 사실"을 구분할 자리가 없었다.
- **L4 공통 설계**: 자기가 자신의 쓰기·fsync·상위 채널 성공을 미리 선언하는 자기실현 기록은 장애 시 거짓 증거가 된다.
- **L5 통제 실패**: fallback 성공·ENOSPC·경로 충돌은 시험했지만 stderr 실패 동시·부모 fsync 실패 반례가 없었다.
- **교정**: `writeFallbackResult(path, provisionalText, deadlineAt)` 가 단계별 `contentWritten/fileSynced/directorySynced/readbackVerified/written/durable/inode` 를 실제 관찰값으로 반환하고, 1단계 임시 스냅샷은 미수행 값 `PENDING`/null. `finalizeFallbackResult(path, finalText, fallbackInfo, deadlineAt)` 가 전달 단계 종료 후 inode 동일성 확인 → 실제 관찰값으로 갱신(실패 시 PENDING 스냅샷 유지). `durable = contentWritten && fileSynced && directorySynced && readbackVerified`, `written = contentWritten && fileSynced && readbackVerified`. `stderrDelivery: PENDING|DELIVERED|FAILED`. 주입 토큰 `result-fallback-filefsync-fail`·`result-fallback-dirfsync-fail` 추가.

### 1.4 EXT-R14-09 — 출력 마감시간이 전체 전달 경과를 보장하지 않음
- **L1 현상**: `writeAllSyncFd` 의 마감 검사가 EAGAIN 예외에서만 이뤄지고(부분 쓰기 성공 연속 시 미검사), stdout·fallback·stderr·마커가 각각 별도 예산을 써서 전체 경과가 예산을 초과할 수 있었다(RB-155 pre: stdout 600ms + stderr 새 600ms → 완료 ~1.2s↑). rc 7 시 DB 변경 재대조를 실행 ID 로 연결할 수단이 없었다.
- **L2 직접 원인**: 마감이 호출별 상대시간으로 재계산됐고, 성공한 부분 쓰기 뒤 검사가 없었으며, runId 가 출력 JSON 에만 존재했다.
- **L3 구현 구조**: 전달 단계들이 하나의 예산을 공유하는 구조가 아니었고, `resultDelivery` 에 전체 처리시간 축이 없었다.
- **L4 공통 설계**: 채널별 타임아웃의 합이 전체 상한을 보장하지 못하는 구조 — "전달 전체"를 하나의 예산으로 관리해야 한다. rc 7 은 DB 무변경을 뜻하지 않으므로 출력이 전부 유실돼도 운영 증거(백업·완료 기록)에서 재대조할 수 있어야 한다.
- **L5 통제 실패**: 읽지 않는 소비자 1개만 시험하고 stdout+stderr 동시 지연·부분 쓰기 연속·rc7 후 재대조 경로·rc6+전달실패 조합이 없었다.
- **교정**: `out()` 첫머리에서 `deliveryStartedAt`·`deliveryDeadlineAt = +RESULT_DELIVERY_TIMEOUT_MS` 산출, `deliveryStageDeadline(totalDeadlineAt, share)` 로 stdout 50%·stderr 남은 50%·fallback/갱신/마커 전체 마감. `writeAllSyncFd(fd, buf, timeoutMs, absoluteDeadlineAt)` — 루프 진입 시·EAGAIN 시·**부분 쓰기 성공 직후** 절대 마감 검사, `DELIVERY_TIMEOUT` 코드. `resultDelivery` 에 `deliveryBudgetMs`·`deliveryElapsedMs`·`stdoutDeadlineMs`·`stderrDeadlineMs`·`deliveryDeadlineExceeded`·`deliveryStartedAt` 기록. 백업 payload·완료 기록(`<backup>.committed.json`)·완료 기록 readback 필수 필드에 `runId` 추가. 헤더 종료코드 7 절에 "rc 7 은 DB 무변경을 뜻하지 않는다 — 자동 재시도하지 말고, 백업·완료 기록에 기록된 runId 로 DB 변경과 운영 증거를 재대조" 명시.

---

## 2. 표적 시험 `RB-146~159` (실 PG18.7 55478 · R14-G v3 트리)

실행: `R10C_GUARD=…/rollback_guard.mjs R10C_PHASE=post python3 scripts/r11b_iso_runner.py script --tag rb-r15b-post --file r15b_rb_verify.mjs` → **14/14 PASS** (`results/rb-r15b-post/r15b-rb.json`, guardSha256 `4183a264…`). 반복 2회(`rb-r15b-post-r1/r2`)도 14/14.

| ID | 반례 | post `r15b-1` 실측 | pre `r14b-1` 대조 |
|---|---|---|---|
| RB-146 | 손상 RESTORE 의 대상 접수번호 부재 | `rc 3 UNTRUSTED_PROVENANCE_QUARANTINED` · `provenanceStatus:unproven` · `RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT` · `shapeIssue:ENVELOPE_INTEGRITY_MISMATCH` · `forcedQuarantineRowIds:[2]` · 대체 초안 미보존 · DB 무변경 · check rc 2 | check 가 `issueClass:shape·provenanceStatus:proven·exemptible:true` (결함 재현) — `receipt_no NOT NULL` 실 스키마라 샌드박스에서만 제약을 잠시 해제해 도달(§5-3) |
| RB-147 | 손상 RESTORE 의 대상 공시 ID 형상 오류(실 스키마에서도 도달 가능한 NULL) | `rc 3` · `provenanceStatus:unproven` · `RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID` · `forcedQuarantineRowIds:[2]` · DB 무변경 | check 가 `proven·exemptible:true` (결함 재현) |
| RB-148 | 동일 공시 내 상충 복원 계보 — 대상 행 `originCorrectionId` 가 다른 행 id | (a) 손상 RESTORE: `rc 3` · `provenanceStatus:conflict` · `RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH` · `shapeIssue:ENVELOPE_INTEGRITY_MISMATCH` · `forced:[1,2]` (b) 정상 direct RESTORE: `rc 3` · `conflict` · 동일 issue · `forced:[1,2]` · DB 무변경 | (a) `proven·exemptible:true`(대상 봉투 direct+source 일치만으로 통과) (b) `downgrade_to_draft`(통과) |
| RB-149 | 미등록 commitOutcome (`UNRECOGNIZED_STATE`) | `rc 1`(원래 rc 0 → 강제) · `stateContractValid:false` · 위반 `commitOutcome:unregistered:UNRECOGNIZED_STATE` · `commitOutcome` 값 보존(NOT_STARTED 강등 없음) · `rollbackAllowed:false`/`legacyCodeStartAllowed:false`/`operationalCutoverPrerequisitesMet:false` · 재대조·개입 요구 true | 추출 단위: `stateContractValid:true`·위반 0 (결함) — `probe-r14b-1.json` |
| RB-150 | 재대조 필요 + 자동 기동 허용 동시 | `rc 2`(원 비정상) · `stateContractValid:false` · 위반 `legacyCodeStartAllowed:with-reconciliation-or-intervention-required` · `legacyCodeStartAllowed:false`·`rollbackAllowed:false`·`operationalCutoverPrerequisitesMet:false`·`reconciliationRequired:true` | 추출 단위: `valid:true·legacyCodeStartAllowed:true·reconciliationRequired:true` (결함) |
| RB-151 | 상태 계약 위반 + rollbackAllowed 잔존 | `rc 2` · `stateContractValid:false` · `rollbackAllowed:false`·`legacyCodeStartAllowed:false`·`operationalCutoverPrerequisitesMet:false` · `databaseChanged:null` | 추출 단위: `valid:false·rollbackAllowed:true` (결함) |
| RB-152 | stdout 실패·fallback 성공·stderr 실패 | `rc 2` · fallback JSON `stderrWritten:false`·`stderrError:"ENOSPC"`·`stderrDelivery:"FAILED"`·`fallbackWritten:true`·`fallbackDirectorySynced:true`·`delivered:true`(fallback 경유)·`durable:true`·`fallbackFinalized:true`·`snapshotPhase:FINAL_AFTER_DELIVERY` | fallback JSON 이 `stderrWritten:true` 선기록 (결함) |
| RB-153 | fallback 파일 fsync 성공·부모 fsync 실패 | `rc 2` · `fallbackContentWritten:true`·`fallbackFileSynced:true`·`fallbackDirectorySynced:false`·`fallbackReadbackVerified:true`·`fallbackWritten:true`·`durable:false`·`delivered:true` · stderr JSON 동일 · 마커 `durable=false`·`directorySynced=false` · 파일 보존 | 토큰 미구현·`durable=written` → 부모 fsync 실패 시나리오 부재(결함) |
| RB-154 | 부분 쓰기 연속 성공 + 전체 마감 초과(예산 600ms, 느린 stdout 소비자 2048B/4ms) | `rc 2` · 완료 485ms · `stdoutError:DELIVERY_TIMEOUT` · `stdoutDeadlineMs:300`·`stderrDeadlineMs:466`·`deliveryBudgetMs:600`·`deliveryElapsedMs:342`·`deliveryDeadlineExceeded:false` · fallback 691,969B durable·소비자 수신 178,176B(부분 수신 확인) | 전체 예산·시간 필드 없음(결함) |
| RB-155 | stdout·stderr 동시 지연(두 파이프 미수신, 예산 600ms) | `rc 2` · 완료 740ms · stdout·stderr 모두 `DELIVERY_TIMEOUT`·`stderrDelivery:FAILED` · `stdoutDeadlineMs:300`·`stderrDeadlineMs:463`·`deliveryElapsedMs:463`·`deliveryBudgetMs:600`·`deliveryDeadlineExceeded:false` · fallback durable 로 rc 2 유지 | 채널별 따로 예산(완료 ~1.2s↑)·시간 기록 없음(결함) |
| RB-156 | COMMIT 확정·결과 전체 유실 | `rc 7` · DB COMMITTED(downgraded 2·봉투 0) · 백업 `runId`=`098871df-…`=`완료 기록 runId` · 완료 기록 `commitOutcome:COMMITTED`·`downgradedIds:[1,2]` · 헤더 정책 문구 3종 존재 · 이후 읽기 전용 `check` rc 0(변경 반영 확인) | rc 7·DB COMMIT 은 같으나 백업·완료 기록에 `runId` 없음·정책 문서 없음(결함) |
| RB-157 | rc 6 + 결과 전달 실패 동시 | (a) `rc 6` · stderr·fallback JSON 에 `exitCode:6`·`commitOutcome:COMMITTED`·`dbChanged:2`·`operationalEvidenceComplete:false`·`evidenceRepairRequired:true`·`reconciliationRequired:true`·`writeRequired:true`·`commitConfirmed:true`, 별도 `resultDelivery`(`stderrWritten:true·stderrDelivery:DELIVERED·fallbackWritten:true·delivered:true·durable:true`) (b) 전 채널 실패 시 **rc 6 유지**(rc 7 로 덮지 않음)·DB COMMITTED | (a) `stderrDelivery` 등 분리 축 없음 |
| RB-158 | 비대상 행의 변경 후 신원 차이 | `rc 1 POST_UPDATE_IDENTITY_MISMATCH`·`ROLLED_BACK`·`dbChanged:0`·오류 `identitySetStable=false`·전체 원복(원상 동일)·봉투 2 | r14b-1 에서도 PASS(적용 범위 확인 — 전체 행 신원 집합 지문이 검출) |
| RB-159 | 부분 복원 완료(resume) 상태의 행 신원 변화 | `rc 1 POST_RESTORE_IDENTITY_MISMATCH`·`ROLLED_BACK`·`restoreSucceeded`/`restorationVerified` 비-true·`dbChanged:0`·전체 원복(원상 동일) | r14b-1 에서도 PASS(적용 범위 확인 — 백업 행별+집합 지문 검출) |

- pre 대조 실행: `R10C_GUARD=…rollback_guard_r14b-1-baseline.mjs R10C_PHASE=pre` → `results/rb-r15b-pre/r15b-rb.json` 14/14 (prePass 정의 = 결함 재현 확인). RB-149~151 은 r14b-1 이 새 주입 토큰을 구현하지 않아 `scripts/r15b_contract_probe.mjs` 로 양쪽 `applyStateContract` 를 추출해 동일 payload 로 직접 호출한 결과(`results/probe-r14b-1.json`·`probe-r15b-1.json`)로 결함·교정을 증명한다.

---

## 3. 기존 회귀 `RB-01~145` (실 PG18.7 55478 · `r15b-1`)

| 하네스 | 범위 | 결과 | 태그/파일 |
|---|---|---:|---|
| `r14b_rb_verify`(R15-B 적응본) | RB-120~145 | **26/26** | `rb-r14b-r15b/r14b-rb.json` |
| `r13b_rb_verify`(R15-B 적응본) | RB-107~119 | **13/13** | `rb-r13b-r13b/r13b-rb.json` |
| `r12b_rb_verify` | RB-88~106 | **19/19** | `rb-r12b-r12b/r12b-rb.json` |
| `r11b_rb_verify` | RB-74~87 | **14/14** | `rb-r11b-r11b/r11b-rb.json` |
| `r10c_rb_verify` | RB-56~73 | **18/18** | `r10c-r10c/r10c-rb.json` |
| `r9c_rb_verify` | RB-35~55 | **21/21** | `r9c-r9c/r9c-rb.json` |
| `r8c_rb_verify` | RB-17~34 | **18/18** | `r8c-r8c/r8c-rb.json` |
| `r7c_rb_verify` | RB-01~16(+09b) | **17/17** | `r7c-r7c/r7c-rb.json` |
| **합계** | RB-01~145 | **146/146** | |

- 모든 실행 `guardSha256`: `4183a264…`(일부 구 하네스는 자체 필드 없음, 동일 파일 경로 실행 로그로 확인). 전 실행 `portFree:true`·`postmasterPidExists:false`.
- **하네스 적응(투명 공개)**: `r14b`·`r13b` 원본은 `TOOL_VERSION` 이 `r14b-1` 로 하드코딩/게이트되어 있어(r14b RB-132, r13b RB-109·RB-119) `r15b-1` 에서는 그 기대값만 환경변수(`R15B_EXPECT_TOOL_VERSION`/`R14B_EXPECT_TOOL_VERSION`)로 읽도록 **최소 수정한 사본**으로 실행했다 — `scripts/r14b_rb_verify_r15b_adapt.mjs`(원본 대비 4줄 치환), `scripts/r13b_rb_verify_r15b_adapt.mjs`(2줄 치환). 그 밖의 단언·기대값은 원본과 동일. 나머지 6개 하네스는 원본 그대로 실행. `r8c_rb_verify.mjs` 는 이전 라운드처럼 BASE/포트/role 상수만 치환(`d03_r14b/55475/r14b_test` → `d03_r15b/55478/r15b_test`).

---

## 4. 변이 시험 (`MUT-R15B-01~17`)

r15b-1 사본에 변이를 주입해 `r15b_rb_verify`(RB-146~159) 로 검출. 원본은 수정하지 않았고 전후 sha 동일(`restoredIdentical:true`). 상세 `results/mutations-r15b/<ID>.json`·`summary.json`, 로그 `logs/mut-<ID>.log`.

| ID | 변이 | 결과 | 검출 시험 |
|---|---|---|---|
| MUT-R15B-01 | 대상 접수번호 부재 시 불일치 검사 생략(구 r14b-1 동작) | KILLED | RB-146 |
| MUT-R15B-02 | 대상 공시 ID 형상 오류 시 불일치 검사 생략(구 동작) | KILLED | RB-147 |
| MUT-R15B-03 | 대상 원천 귀속 행 id 대조 제거 | KILLED | RB-148 |
| MUT-R15B-04 | `restoreTargetAttributionIssue` 무력화(항상 null) | KILLED | RB-148 |
| MUT-R15B-05 | commitOutcome 닫힌 허용목록 검사 제거 | KILLED | RB-149 |
| MUT-R15B-06 | 최종 legacyCodeStartAllowed vs 재대조 필요 차단 제거 | KILLED | RB-150 |
| MUT-R15B-07 | 위반 시 rollbackAllowed=false 강하 제거 | KILLED | RB-149·150·151 |
| MUT-R15B-08 | fallback 선기록 회귀 + 2단계 갱신 생략 | KILLED | RB-152·153·154·155·157 |
| MUT-R15B-09 | durable = written (부모 fsync 결과 무시) | KILLED | RB-153 |
| MUT-R15B-10 | stdout 이 전체 예산 혼자 사용(하위 마감 분배 제거) | KILLED | RB-154·155 |
| MUT-R15B-11 | stderr 가 전체 예산과 무관한 새 예산 사용 | KILLED | RB-155 |
| MUT-R15B-12 | **부분 쓰기 성공 직후 경과시간 검사 제거(EAGAIN 경로만)** | **SURVIVED** | — |
| MUT-R15B-13 | 완료 기록에서 runId 제거 | KILLED | RB-156 |
| MUT-R15B-14 | rc 7 강제를 rc 0 아닌 경우까지 확대(rc 6 덮음) | KILLED | RB-157 |
| MUT-R15B-15 | downgrade 전체 행 신원 집합 지문 비교 제거 | KILLED | RB-158 |
| MUT-R15B-16 | restore 트랜잭션 내부 신원 불일치 차단 제거 | KILLED | RB-159 |
| MUT-R15B-17 | 대상 신원 부재를 conflict(unproven 아님)로 오분류 | KILLED | RB-146 |

**동등/중복 방어 후보 생존 투명 공개**: `MUT-R15B-12` 는 살아남았다. 현재 RB-154·155 의 파이프 소비자 조건에서는 부분 쓰기 뒤 결국 EAGAIN 분기에 도달해 같은 절대 마감으로 `DELIVERY_TIMEOUT` 이 발생하므로(EAGAIN 경로의 마감 검사가 잡음) 가드 동작이 바뀌지 않는다. 그러나 **전역 동등성은 증명되지 않았다** — EAGAIN 없이 부분 쓰기 성공만으로 마감을 넘기는 장치(비파이프 fd 등)에서는 이 검사가 유일한 방어이므로, 감사 권고(EXT-R14-09 "부분 쓰기 성공 뒤에도 경과시간 검사")대로 r15b-1 에 유지한다. 분류: `SURVIVED_REDUNDANT_DEFENSE_CANDIDATE`(PROVEN_EQUIVALENT 아님).

---

## 5. `IS TRUE` CHECK · 경계 · 정리

### 5.1 IS TRUE CHECK 10/10
`python3 scripts/r10c_check_truth.py` → `results/ext-r7-15-check-truth.json`: PostgreSQL 18.7, 10행 진리표에 대해 `newAllMatch:true`(제안 `(…) IS TRUE` 10/10 허용/거부 일치) · `oldAllMatch:false`(9/10, 레거시 `operation=NULL, restoreOf=7` 1건 불일치 유지 — `null7OldAllowed:true`·`null7NewAllowed:false`) · `restoreSelfNewAllowed:false` · `tablesAfterReset:45` · `leftoverScratchTables:[]`.

### 5.2 경계
- `/workspace/dart`: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` (기존 그대로) — 무변경.
- `rhk103/dart`·`IAAS`·기존 `R14-*` 산출물: 읽기만 함, 무수정. GitHub push 없음. 산출물은 신규 `/workspace/downloads/d03-p2r15-b-guard-contracts-20261231/`.
- PG 55478: 모든 실행 후 `pg_ctl fast stop` rc 0, `postmaster.pid` 없음, postgres 프로세스 0, 55478 LISTEN 0 · `SO_REUSEADDR` bind 성공(종료 직후 TIME_WAIT 잔여만 존재, 커널이 회수).
- 격리 트리 `/workspace/.tmp/d03_r15b`(dart·node_modules·pgsetup·pgdata·스크립트·중간결과) 삭제 완료.

### 5.3 투명 고지 (검증 조건의 한계·재현성)
1. **격리 트리 위치**: 브리프의 "/tmp 격리 복원" 은 이 환경 `/tmp` 가 128MB tmpfs 라 node_modules 포함 트리를 담을 수 없어, 이전 R14 라운드들과 동일하게 `/workspace/.tmp/d03_r15b/dart` 에 R14-G v3 트리를 복원해 실행하고 완료 후 삭제했다(제품 `/workspace/dart` 무접촉).
2. **RB-146 도달성**: 실 스키마 `dart_disclosure_extraction_corrections.receipt_no` 는 **NOT NULL** 이라 정상 스키마에서는 대상 접수번호 부재가 도달 불가다(감사 §11.2 가 요구한 도달성 확인). 반례이행을 위해 샌드박스에서만 `ALTER TABLE … ALTER COLUMN receipt_no DROP NOT NULL` 후 시험하고 `SET NOT NULL` 로 복원했다(테스트 detail `schemaAlteredForReachability` 기록). 반면 `disclosure_id` 는 실 스키마에서도 nullable 이므로 RB-147 은 스키마 변경 없이 자연 도달한다. 가드 자체는 스키마 제약에 기대지 않고 fail-closed 로 막는다.
3. **주입 토큰**: RB-149~151(`state-contract-corrupt:unregistered-commit-outcome` 등)과 RB-153(`result-fallback-dirfsync-fail`)은 r15b-1 에 추가한 시험 전용 토큰이다(r14b-1 은 인식하지 못함). RB-149~151 의 pre 결함은 `r15b_contract_probe.mjs` 로 양쪽 가드의 `applyStateContract` 를 추출해 같은 payload 를 직접 호출해 증명했다(`results/probe-r14b-1.json` vs `probe-r15b-1.json`). RB-153 의 pre 대조는 "시나리오 미구현·durable=written" 으로 기록.
4. **RB-158·159**: r14b-1 에서도 PASS 하는 기존 보호(전체 행 신원 집합 지문·백업 행별 재대조)의 적용 범위 확인 시험이다. 변이 MUT-R15B-15·16 으로 두 시험이 실제 검출력이 있음을 확인했다.
5. **변이 생존 1건** MUT-R15B-12 — §4 에 분류·근거 공개.
6. **하네스 최소 적응** — §3 참조(r14b/r13b 의 TOOL_VERSION 기대값 파라미터화, r8c 상수 치환). 원본 하네스 파일은 수정하지 않았다.
7. **`buildTime` 등 제품 산출물**: api dist 는 R14-G 트리와 같은 소스(tree `617ef63c…`)에서 `node ./build.mjs` 로 재빌드(194파일)했으며 가드 시험은 `dist/lib/correction-history-snapshot.mjs` 만 사용한다. 제품 코드 diff 는 없다.

---

## 6. 산출물 (`/workspace/downloads/d03-p2r15-b-guard-contracts-20261231/`)

- `scripts/rollback_guard.mjs` — **`r15b-1`** sha256 `4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d` (3,110줄 · 200,390 B)
- `scripts/rollback_guard_r14b-1-baseline.mjs` — 기준선 `c2a71b79…` (비교·패치 원본)
- `r15b-from-r14b.patch` — 651줄 · 49,444 B · `84ca2db5…` (`git apply -p1` → sha `4183a264…`)
- `scripts/r15b_rb_verify.mjs` — RB-146~159 하네스 (`14c46030…`) · `scripts/r15b_contract_probe.mjs` — `applyStateContract` 추출 단위 시험
- `scripts/r14b_rb_verify_r15b_adapt.mjs`(`a915efe6…`) · `scripts/r13b_rb_verify_r15b_adapt.mjs`(`34e7f576…`) · `scripts/r12b…r7c_rb_verify.mjs`(원본 사본) · `scripts/r11b_iso_runner.py`·`setup_pg.py`·`r11b_iso_pg.py`·`r10c_check_truth.py`·`r1g_egress_guard.mjs`·`r12b_postcommit_throw_preload.mjs` · `scripts/run_r15b_mutations.py` · `scripts/run_rb_r15b.sh` · `scripts/make_tree_r15b.sh`
- `results/rb-r15b-post/`(14/14) · `results/rb-r15b-pre/`(14/14, r14b-1 결함 대조) · `results/rb-r14b-r15b/`(26/26) · `results/rb-r13b-r13b/`(13/13) · `results/rb-r12b-r12b/`(19/19) · `results/rb-r11b-r11b/`(14/14) · `results/r10c-r10c/`(18/18) · `results/r9c-r9c/`(21/21) · `results/r8c-r8c/`(18/18) · `results/r7c-r7c/`(17/17) · `results/mutations-r15b/`(17) · `results/probe-r14b-1.json` · `results/probe-r15b-1.json` · `results/ext-r7-15-check-truth.json` · `logs/`
- `SHA256SUMS.txt` — 자기 자신 제외 전 파일, `sha256sum -c` OK
- `operationalCutoverReady:false` — r15b-1 은 운영 전환·배포·제품 채택 승인이 아니다.
