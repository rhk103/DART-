# D-03 P2-R16-B — 운영 가드 `r16b-1` (원자적 최종 갱신·COMMIT 상태·전달시간 계약)

- 작성: 2027-01-01 (Asia/Seoul) · D-03 P2-R16-B (`#181536` 승인: P2-R16 3트랙 병렬 착수 → R16-G 자동 게시)
- 대상 감사 의견: `/workspace/downloads/d03-v846-audit-reply-20270101.txt` (`sha256 0a79624e88a3d4ad555f5e22ebc679a7dc5b9a14def11d9ce4791b0d220f3507`, 4,207줄) — **`EXT-R15-06`·`EXT-R15-07`·`EXT-R15-08` (MAJOR 3건)**, 추가 계약 확인 §10.3(§26.3 `RB-160~177`). 승인 상태 `approval_issued:false`·`operationalCutoverReady:false` 유지.
- 범위: **저장소 밖 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용** — `/workspace/dart`·제품 코드·`rhk103/dart`·`IAAS`·기존 `R15-*` 산출물·GitHub push 무접촉.
- 기준 가드: `r15b-1` (`4183a2648af9495ebb57397f5468bd9c149af056d2de248233646fa22731df8d`, 3,110줄 · 200,390 B)
- 결과물: **`r16b-1` sha256 `f4e4863aef29073c0931b6c3e9dcb4ae72f57865a65e9fce5e7f8b867d097254`** (3,575줄 · 233,899 B) · 패치 `r16b-from-r15b.patch`(896줄 · 65,656 B · sha256 `ef8d65244e846625ed9d4fe5728727d6f255c538d0d440b88aa26e99fe2606dd`, `+543/-78`, `git apply -p1` 결과 sha 일치)
- 실행 환경: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`) **`127.0.0.1:55481`** (role/db `r16b_test`, 45테이블) · Node **v22.14.0** · 격리 트리 `/workspace/.tmp/d03_r16b/dart` = **R15-G v3 최종 후보 트리** (`/workspace/dart` HEAD `2d06f523…` tree `95eee996…` + `cumulative-r15-from-head.patch` `06d7e806…` 110파일 → commit `29ed932f…`, tree **`47270803319b5a5cdd2db4f98a2edac759aa18a8`**, 1,505 추적파일, api dist 194파일, 빌드 스탬프 `version=20270101-0021 commit=29ed932 buildTime=2027-01-01T00:21:35+09:00`). 완료 후 삭제.

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| `EXT-R15-06` (MAJOR) 손상 COMMIT 상태의 NOT_STARTED 환원 | `applyStateContract`의 `typeof commitOutcome!=="string" \|\| length===0 → NOT_STARTED` 분기를 제거했다. null·undefined·`""`·`" "`·0·false·빈 배열·객체·키 누락은 **`commitOutcome:invalid:<형>` 위반** + **`commitOutcome=COMMIT_OUTCOME_UNKNOWN`** + `commitOutcomeObserved`/`commitOutcomeInvalidKind` 원관측 보존 + `databaseChanged=null`·`databaseOperationSucceeded=null`·`commitConfirmed=null`·`writeRequired=true` + 행동 권한 전부 false + 재대조/개입 요구 true + rc 0 금지(1 강제) + DB 무변경. 미등록 문자열(`commitOutcome:unregistered:<값>`)은 R15-B 대로 원값 보존·불명확 처리. "미시작"은 호출자의 명시적 `NOT_STARTED` 로만 주장 가능 |
| `EXT-R15-07` (MAJOR) 비원자적 최종 갱신·최종 성공 선기록 | `finalizeFallbackResult` 를 **같은 디렉터리 임시 파일(O_CREAT\|O_EXCL) → 전체 기록 → 방어적 ftruncate → 파일 fsync → 임시 파일 재읽기 → 대상 inode 재확인(2회) → `rename(2)` 원자 교체 → 교체 후 디렉터리 fsync → 교체 후 재읽기**로 재작성. rename 전 어느 단계 실패든 임시 파일만 제거하고 1단계 PENDING 스냅샷을 그대로 보존(이전 또는 새 증거 중 최소 하나는 항상 온전한 JSON). 최종 스냅샷의 **`fallbackFinalized:true` 선기록 제거** — `finalizationSelfCertified:false`·`finalizationPendingExternalConfirmation:true`·`completedAt:null`·`totalDeliveryElapsedMs:null` 로 두고, 최종화 성공·교체·교체 후 내구성은 교체 뒤 별도 receipt(`<fallback>.<runId>.receipt.json`)와 stderr 마커에 사후 관찰값으로만 기록. `durable` 은 `durableScope:"PROVISIONAL_SNAPSHOT_AFTER_STAGE1_WRITE"` 로 범위 명시 |
| `EXT-R15-08` (MAJOR) 전체 전달시간 상한·완료 관측 한계 | `writeAllSyncFd` 가 **마지막 바이트를 쓰는 쓰기 자체가 마감 이후 완료된 경우**도 검사(`FULL_WRITE_COMPLETED_AFTER_DEADLINE`·`completionObserved` 부착). stdout 1차 JSON 의 `deliveryElapsedMs:0`·`deliveryDeadlineExceeded:false` 선기록 제거 → `snapshotAt`·`elapsedUntilSnapshotMs`(실측)만 기록하고 `deliveryElapsedMs`·`deliveryDeadlineExceeded`·`completedAt`·`totalDeliveryElapsedMs`=null, `deadlineStatus:"UNKNOWN_AT_STDOUT_SNAPSHOT"`. 완료 관측은 최종화 뒤 receipt·stderr 마커에 `completedAt`·`totalDeliveryElapsedMs`·`deadlineStatus` 로 사후 기록. 전달 마감은 **협력적 소프트 마감**으로 명시(마감 뒤 새 전달 I/O 단계·rename 진입 금지, 동기 I/O 완료는 관찰·기록, 하드 마감은 외부 감시자 몫). 초과 관찰 보고는 `ROLLBACK_GUARD_RESULT_REPORT_GRACE_MS`(기본 1000ms) 안에서 receipt 1회, stderr 마커는 최대 200ms 만 시도 |
| 신규 반례 `RB-160~177` | **18/18 PASS** (post `r16b-1`: `results/rb-r16b-post/r16b-rb.json`, guardSha256 `f4e4863a…`) · **pre `r15b-1` 대조 18/18** (`results/rb-r16b-pre/r16b-rb.json`, guardSha256 `4183a264…` — 신규 토큰 미지원 정상 경로 또는 결함 재현 기록; RB-163~167 결함은 `r16b_state_contract_probe.mjs` 추출 단위 시험으로 증명) |
| 기존 회귀 `RB-01~159` | **160/160 PASS** — r15b 14/14(`rb-r15b-post`·재실행 `rb-r15b-r3`) · r14b 26/26 · r13b 13/13 · r12b 19/19 · r11b 14/14 · r10c 18/18 · r9c 21/21 · r8c 18/18 · r7c 17/17 (실 PG18.7 55481, `r16b-1` sha `f4e4863a…`, 전 실행 `portFree:true`·`postmasterPidExists:false`·`egressBlocked:0`) |
| `IS TRUE` CHECK | **10/10** — `newAllMatch:true`(10/10) · `oldAllMatch:false`(9/10, 레거시 `operation=NULL,restoreOf=7` 허용 1건 유지) · `tablesAfterReset:45` · `leftoverScratchTables:[]` (`results/ext-r7-15-check-truth.json`) |
| 변이 시험 | `MUT-R16B-01~22` **22 KILLED · 0 SURVIVED** — 원본 sha 전후 동일 `restoredIdentical:true` (`results/mutations-r16b/summary.json`) |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`, `?? reports/` 무변경 · PG 정지·`postmaster.pid` 없음·postgres 프로세스 0 · 55481 FREE(SO_REUSEADDR bind OK) · 임시 트리 `/workspace/.tmp/d03_r16b` 삭제 · `operationalCutoverReady:false` 유지 |

---

## 1. 결함 계열 원인 분석 (L1 현상 → L2 직접 원인 → L3 구현 구조 → L4 공통 설계 → L5 통제 실패)

### 1.1 EXT-R15-06 — 잘못된 타입·빈 문자열·누락 COMMIT 상태의 사실관계가 NOT_STARTED 로 환원
- **L1 현상**: `commitOutcome=null`+`databaseChanged=true`+`databaseOperationSucceeded=true` 입력에서 r15b-1 은 `commitOutcome→"NOT_STARTED"`·`databaseChanged→false` 로 보정하고 `stateContractValid:false`·권한 false·재대조 요구는 남겼다. 운영자가 `databaseChanged=false` 만 읽거나 다른 자동화가 먼저 소비하면 실제 변경 가능성을 놓친다(probe `RB163-null`: r15b-1 `commitOutcome:"NOT_STARTED"`, `databaseChanged:false`, `violations:["commitOutcome:type:object","databaseChanged:must-be-false-when-not-started:true"]`).
- **L2 직접 원인**: `if (typeof result.commitOutcome !== "string" || result.commitOutcome.length === 0) { violations.push(...); result.commitOutcome = "NOT_STARTED"; }` 분기가 **손상 상태를 "미시작"이라는 관측 사실로 번역**했다. 이 분기는 `commitOutcomeRegistered` 를 false 로 바꾸지 않아 뒤의 NOT_STARTED 파생(`databaseChanged=false` 보정)이 실행됐다.
- **L3 구현 구조**: 문자열이 아닌 값·빈 값·누락을 표현할 상태 어휘가 닫힌 허용목록 밖의 "타입 분기"로만 처리돼, 미등록 문자열과 다른 의미·다른 파생을 가졌다.
- **L4 공통 설계**: **작업 미시작 사실 ≠ 시작 여부 불명**. 상태 값의 부재·손상을 "미시작"이라는 구체적 사실로 승격하는 것은 fail-closed 이전에 **허위 사실 생성**이다.
- **L5 통제 실패**: RB-149~151 은 미등록 *문자열*·파생 상충만 시험했고 타입 손상·빈 값·누락·실제 COMMIT 사실과 충돌하는 손상 상태 반례가 없었다.
- **교정**: 위 분기를 제거. 허용목록 정상 문자열만 통과, 비공백 미등록 문자열은 `commitOutcome:unregistered:<값>`(원값 보존), 그 밖(undefined/missing/null/`""`/공백/0/false/array/object)은 `commitOutcome:invalid:<descriptor>` + `commitOutcome="COMMIT_OUTCOME_UNKNOWN"` + `commitOutcomeObserved`·`commitOutcomeInvalidKind` 기록. `commitUnknownOutcome=true` 파생으로 `databaseChanged`/`databaseOperationSucceeded`→null, `commitConfirmed`→null, `operationSucceeded`/`restoreSucceeded`→null, 위반 fail-closed(권한 false·재대조/개입 true·rc 0→1 강제).

### 1.2 EXT-R15-07 — fallback 최종 갱신이 비원자적(제자리 덮어쓰기)이고 최종 성공을 선기록
- **L1 현상**: r15b-1 `finalizeFallbackResult` 는 1단계 파일을 `O_WRONLY` 로 다시 열어 제자리에서 덮어썼다(`writeAllSyncFd`→`ftruncateSync`(오류 무시)→`fsyncSync`→재읽기). 2단계 쓰기 도중 부분 실패 시 파일 앞은 2단계 JSON·뒤는 1단계 JSON 인 혼합 손상이 남고, 1단계 보존 주석과 달랐다. 또한 호출부가 `finalText` 에 **`fallbackFinalized:true` 를 최종화 호출 전에 넣어** fsync·재읽기 실패 시에도 파일이 최종화 성공을 주장했다(RB-168~172 pre: r15b-1 은 신규 주입 토큰 미지원 → 파일이 `FINAL_AFTER_DELIVERY`+`fallbackFinalized:true` 로 남고 receipt 없음).
- **L2 직접 원인**: 최종 갱신이 "같은 경로 쓰기 전용 열기 + 덮어쓰기"였고, 최종화 성공 여부가 호출 결과가 아니라 호출 전 상수로 payload 에 들어갔다. ftruncate 오류는 `try/catch` 로 무시됐다.
- **L3 구현 구조**: 1단계 스냅샷과 최종 스냅샷이 한 파일의 두 상태인데, 교체 원자성·실패 시 이전 상태 보존·자기 인증 금지가 구조로 강제되지 않았다.
- **L4 공통 설계**: 결과 파일이 **자신의 쓰기 완료·교체·내구성을 스스로 인증**하는 구조는 장애 시 거짓 증거가 된다. 이전 증거 또는 새 증거 중 최소 하나를 항상 온전히 보존해야 한다(불변 스냅샷 + 별도 영수증).
- **L5 통제 실패**: RB-152~155 는 정상 최종화 경로만 시험했고 부분 쓰기 실패·fsync 실패·재읽기 불일치·truncate 실패·rename 실패 반례가 없었다.
- **교정**: `finalizeFallbackResult` 원자적 교체(임시 파일→ftruncate→fsync→재읽기→inode 재확인→rename→디렉터리 fsync→재읽기), 실패 시 임시 파일만 정리·1단계 PENDING 유지. 최종 스냅샷에서 `fallbackFinalized` 제거, `finalizationSelfCertified:false`·`finalizationPendingExternalConfirmation:true`·`completedAt:null`·`totalDeliveryElapsedMs:null`·`finalizationReceiptPath` 만 남김. 최종화·교체·교체 후 fsync·교체 후 재읽기 결과는 `writeFinalizationReceipt` (`<fallback>.<runId>.receipt.json`, O_EXCL·fsync·재읽기·디렉터리 fsync)와 stderr 마커에 사후 관찰로 기록.

### 1.3 EXT-R15-08 — 전체 전달시간 상한·완료 관측 한계
- **L1 현상**: `writeAllSyncFd` 의 사후 마감 검사가 `offset < buffer.length` 일 때만 실행돼, **한 번의 쓰기로 전체 바이트가 마감 이후 완료**되면 검사되지 않았다. stdout 1차 JSON 은 직렬화 시점의 상수 `deliveryElapsedMs:0`·`deliveryDeadlineExceeded:false` 를 실어 완료 경과가 아닌 값을 실측처럼 보고했다(r15b-1 probe RB-173 pre: `deliveryElapsedMs:0`, `deliveryDeadlineExceeded:false`, `completedAt` 없음). 동기 I/O 호출(open/write/fsync/ftruncate/read/디렉터리 fsync) 내부 지연은 사전 검사만으로 상한이 보장되지 않는다.
- **L2 직접 원인**: 마지막 쓰기 완료 시각 비교 누락, stdout 스냅샷에 미관측 완료 필드 상수 기록, 마감 뒤 새 I/O 단계 진입 금지·초과 관찰·보고 계약 부재.
- **L3 구현 구조**: "마감 전에 쓰기 시작 / 마감 전에 쓰기 완료 / 마감 전에 검증까지 완료"를 구분할 관측 구조가 없었고, 완료 관측을 스냅샷 내부에만 기록하려 했다(교체 뒤에는 쓸 수 없음).
- **L4 공통 설계**: 동기 I/O 는 하드 마감을 보장하지 않는다 → **협력적 마감 계약**(마감 뒤 새 단계 금지·완료 관찰·초과 보고, 하드 상한은 외부 감시자 몫)으로 명시하고, 관측 불가 값은 0/false 가 아니라 null/UNKNOWN 으로 둔다.
- **L5 통제 실패**: EAGAIN·부분 쓰기만 시험했고 마지막 완전 쓰기 초과·동기화 중 마감 초과·경과시간 외부 대조 반례가 없었다.
- **교정**: `writeAllSyncFd` 가 쓰기 완료 시각을 기록해 **offset==len 이어도** `writeCompletedAt>=deadline` 이면 `DELIVERY_TIMEOUT` + `completionObserved`(시작·완료 시각·기록 바이트·`completedAfterDeadline`·단계)를 던진다. stdout JSON 은 `snapshotAt`·`elapsedUntilSnapshotMs` 만 실측 기록, 완료 필드는 null/`UNKNOWN_AT_STDOUT_SNAPSHOT`. 1단계/최종화/교체 후 단계마다 마감 전후 관찰(`deadlineExceededDuringStage`·`deadlineExceededDuring`), 마감 뒤 최종화 진입 금지, 초과 보고는 예산+`REPORT_GRACE_MS`(1000ms) 안 receipt 1회·마커 최대 200ms.

---

## 2. 표적 시험 `RB-160~177` (실 PG18.7 55481 · R15-G v3 트리)

실행: `R16B_PHASE=post R16B_GUARD=…/rollback_guard.mjs bash scripts/run_rb_r16b.sh post r16b` → **18/18 PASS** (`results/rb-r16b-post/r16b-rb.json`, `guardSha256 f4e4863a…`). pre 대조: `R16B_PHASE=pre R16B_GUARD=…/rollback_guard_r15b-1-baseline.mjs … run_rb_r16b.sh pre r16b` → **18/18** (`results/rb-r16b-pre/r16b-rb.json`, `guardSha256 4183a264…`; prePass 정의 = 결함 재현 또는 신규 토큰 미지원 정상 경로).

| ID | 반례 | post `r16b-1` 실측 | pre `r15b-1` 대조 |
|---|---|---|---|
| RB-160 | 정상 v3 대상의 원천 정정 ID null 계약 (§10.3) | (a) 봉투에 `originCorrectionId` 키 생략 → decoded `{kind:direct, envelopeVersion:3, originCorrectionId:null}` · check rc 2 전건 `downgrade_to_draft` · downgrade rc 0 COMMITTED dbChanged 2·봉투 0 (b) 원시 봉투에 `originCorrectionId:null` 명시 → decoded 비-direct · check `ORIGIN_PROVENANCE_INVALID` unproven(대상)·`RESTORE_TARGET_UNVERIFIED` unproven(RESTORE 행) · `--allow-untrusted` 도 rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED` · DB 무변경 | 동일(계약 확인 — r15b-1 도 같은 계약) |
| RB-161 | 손상 대상의 원천 귀속 미입증 | (a) 손상 RESTORE+대상 봉투 손상 → `RESTORE_TARGET_UNVERIFIED` unproven·`forcedQuarantineRowIds` 포함·대체 초안 미보존·rc 3·DB 무변경 (b) 정상 direct RESTORE+대상 손상 → 동일 `RESTORE_TARGET_UNVERIFIED`·rc 3 | 동일(적용 확인) |
| RB-162 | 연쇄 RESTORE에서 대상 행 귀속 변화 | 유효 연쇄 r1→r2→r3 check 전건 `downgrade_to_draft` → r2 봉투를 r1.id 로 재봉인(유효 봉인) → check: r1 `downgrade_to_draft`, r2 `ORIGIN_ROW_ID_MISMATCH` conflict, r3 `RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH` conflict · downgrade rc 3·forced [r2,r3] 포함·봉투 3 유지·DB 무변경 | 동일(적용 확인) |
| RB-163 | commitOutcome null (a) · undefined (b) | rc 1 강제(원 0) · `stateContractValid:false` · 위반 `commitOutcome:invalid:null`/`undefined` · `commitOutcome:"COMMIT_OUTCOME_UNKNOWN"`(NOT_STARTED 아님) · `commitOutcomeObserved:null` · `databaseChanged/databaseOperationSucceeded/commitConfirmed=null` · `writeRequired:true` · 권한 3종 false · 재대조/개입/DB재대조/증거복구 true · DB 무변경 | 토큰 미지원 → 정상 rc 0·NOT_STARTED. 결함은 probe: null→`NOT_STARTED`·`databaseChanged:false` (probe `RB163-null`) |
| RB-164 | commitOutcome 빈 문자열 (a) · 공백 문자열 (b) | 위반 `commitOutcome:invalid:empty-string`/`whitespace-string` · `commitOutcomeObserved:""`/`" "` · COMMIT_OUTCOME_UNKNOWN·null·권한 false·rc 1 | 토큰 미지원 → 정상 rc 0. probe: `""`→NOT_STARTED·dbChanged false, `" "`→원값 보존·dbChanged null(위반은 됨) |
| RB-165 | commitOutcome 타입 손상: 0·false·빈 배열·객체 | 위반 `invalid:number:0`·`invalid:boolean:false`·`invalid:array`(observed `array[0]`)·`invalid:object`(observed `object`) · 모두 COMMIT_OUTCOME_UNKNOWN·null·권한 false·rc 1 | probe: 전부 `NOT_STARTED`·`databaseChanged:false` |
| RB-166 | commitOutcome 키 누락 (a) · 누락+실제 변경 사실 충돌 (b) | (a) 위반 `invalid:missing`·observed null·COMMIT_OUTCOME_UNKNOWN·권한 false·rc 1 (b) v3 행 check(rc 2)에서 누락+`databaseChanged:true·databaseOperationSucceeded:true·commitConfirmed:true` → 위반 `invalid:missing`+`databaseChanged:must-be-null…:true`+`databaseOperationSucceeded:must-be-null…:true`+`commitConfirmed:contradicts…` · dbChanged/dbOpSucceeded/commitConfirmed=null · rc 2 유지·강제코드 없음·권한 false | probe: 누락→`NOT_STARTED`·`databaseChanged:false`; 누락+사실→`NOT_STARTED`·`databaseChanged:false`·`commitConfirmed` 위반 |
| RB-167 | COMMIT 완료 뒤 결과 계약 손상 | 실제 downgrade COMMIT(봉투 0) 뒤 `commitOutcome:null+변경 사실` 주입 → rc 1 강제(원 0) · `COMMIT_OUTCOME_UNKNOWN`·`databaseChanged:null`(false 부정 아님)·`databaseOperationSucceeded:null`·`commitConfirmed:null`·권한 false·재대조/개입 true · backup·commit record runId=출력 runId·`commitOutcome:COMMITTED`·downgradedIds [1,2] · 이후 읽기 전용 check rc 0(봉투 0) | 토큰 미지원 → 정상 rc 0 COMMITTED dbChanged 2. probe(`RB167-null-with-commit-facts`): `NOT_STARTED`·`databaseChanged:false` |
| RB-168 | fallback 최초 완료 후 최종 부분 쓰기 실패(임시 파일 ENOSPC) | rc 2 · 파일 `snapshotPhase:PROVISIONAL_BEFORE_VERIFICATION`·`nonLegacyRows:1`·`stateContractValid:true`·`stderrWritten:null`·`delivered:null`·`fallbackFinalized` 없음·`finalizationSelfCertified:false` · receipt `replaced:false`·`error:ENOSPC`·`errorStage:TEMP_WRITE`·`tempPathCleaned:true`·`snapshotNowOnDiskSha256=파일 sha`·runId 일치 · 잔여 임시 파일 0 | 토큰 미지원 → 파일 `FINAL_AFTER_DELIVERY`+`fallbackFinalized:true`·receipt 없음 |
| RB-169 | fallback 최종 동기화 실패: (a) 임시 fsync EIO (b) 교체 후 디렉터리 fsync EIO | (a) rc 2 · PROVISIONAL 보존 · receipt `replaced:false`·`error:EIO`·`errorStage:TEMP_FSYNC`·`fileSynced:false`·`tempPathCleaned:true` (b) 파일 FINAL(온전) · receipt `replaced:true`·`directorySyncedAfterReplace:false`·`directorySyncError:EIO`·`postReplaceReadbackVerified:true`·`finalSnapshotDurability:NOT_CONFIRMED_DIRECTORY_FSYNC_FAILED_OR_SKIPPED` | 토큰 미지원 → (a) 선기록 파일 남음 |
| RB-170 | fallback 최종 재읽기 불일치: (a) rename 전 임시 재읽기 (b) 교체 후 재읽기 | (a) rc 2 · PROVISIONAL 보존 · receipt `replaced:false`·`error:FALLBACK_READBACK_MISMATCH`·`errorStage:TEMP_READBACK`·temp 정리 (b) 파일 FINAL · receipt `replaced:true`·`postReplaceReadbackVerified:false`·`error:FALLBACK_POST_REPLACE_READBACK_MISMATCH`·`errorStage:POST_REPLACE_READBACK` | 토큰 미지원 → (a) 선기록 파일 남음 |
| RB-171 | 최종 파일 크기 조정 실패(ftruncate EIO) | rc 2 · PROVISIONAL 보존 · receipt `replaced:false`·`error:EIO`·`errorStage:TEMP_TRUNCATE`·`truncateVerified:false`·temp 정리 | r15b-1 은 ftruncate 오류를 try/catch 로 무시(선기록 유지) |
| RB-172 | stdout·stderr 실패 및 최종화(rename) 실패 동시 | rc 2 보존 · PROVISIONAL 유효 JSON(파싱·행 1) · receipt `replaced:false`·`error:EIO`·`errorStage:RENAME_ATOMIC_REPLACE`·`renameAttempted:true`·temp 정리 · runId 동일 · `completionObservation.delivered:true`·`deadlineStatus:WITHIN_BUDGET` · 잔여 temp 0 | 선기록 파일·receipt 없음 |
| RB-173 | 최종 완전 쓰기 직후 마감 초과 (예산 600ms·stdout 하위 마감 300ms·fd1 단일 쓰기 지연 340ms) | rc 2 · 완료 531ms · stdout 소비자 수신 5,131B = 기대 5,131B(전체 JSON 파싱됨) · stdout JSON `deliveryElapsedMs:null`·`deliveryDeadlineExceeded:null`·`completedAt:null`·`totalDeliveryElapsedMs:null`·`deadlineStatus:UNKNOWN_AT_STDOUT_SNAPSHOT` · 최종 스냅샷 `stdoutError:DELIVERY_TIMEOUT`·`stdoutCompletedAfterDeadline:true`·`stdoutWriteStage:FULL_WRITE_COMPLETED_AFTER_DEADLINE`·`stdoutBytesWritten=기대` · receipt `replaced:true`·`totalDeliveryElapsedMs:443`·WITHIN_BUDGET | 토큰 미지원 → stdout 정상 JSON 에 `deliveryElapsedMs:0`·`deliveryDeadlineExceeded:false` |
| RB-174 | 동기화 중 마감 초과 (예산 600ms) (a) 최종화 temp fsync 700ms 지연 (b) 1단계 fsync 700ms 지연 | (a) 완료 813ms · rc 2 · PROVISIONAL 보존 · receipt `replaced:false`·`error:DELIVERY_TIMEOUT`·`errorStage:TEMP_FSYNC`·`deadlineExceededDuring:TEMP_FSYNC`·`fileSynced:true`·temp 정리·`deadlineStatus:EXCEEDED`·`totalDeliveryElapsedMs:739` (b) 완료 843ms · rc 2 · PROVISIONAL 보존 · receipt `fallbackDeadlineExceededDuringStage:FILE_FSYNC`·`finalize.deadlineExceededDuring:BEFORE_ENTRY`·`stderrWritten:false`·`stderrWriteStage:PRE_WRITE_ENTRY_BEFORE_DEADLINE_CHECK`·`deadlineStatus:EXCEEDED` | 토큰 미지원 → 정상 FINAL·선기록 |
| RB-175 | 전달 경과시간과 외부 관측값 비교 | (a) stdout 성공: 외부 61ms · `elapsedUntilSnapshotMs`=snapshotAt−deliveryStartedAt(0–1ms 실측, 상수 아님)·완료필드 null·`UNKNOWN_AT_STDOUT_SNAPSHOT` (b) fallback: `totalDeliveryElapsedMs:89` = completedAt−deliveryStartedAt · snapshot 경과 49 ≤ 89 ≤ 외부 199ms · receipt assembledAt ≥ completedAt · 최종 스냅샷 completedAt null 유지 | (a) r15b-1 stdout `deliveryElapsedMs:0`·`false` 선기록 |
| RB-176 | 기존 실패 종료코드의 전달 실패 시 보존 | 전 채널 실패+fallback 디렉터리 부재: rc 3(격리 차단, DB 봉투 1 유지) · rc 2(봉투 잔존) · rc 1(상태 계약 위반 강제) 모두 유지(rc 7 로 덮지 않음) | r15b-1 에서도 동일(적용 확인; rc 1 은 토큰 미지원이라 pre 에서 rc 7 기록) |
| RB-177 | 정상 결과 기록 후 runId 기반 재대조 | (a) stdout 성공 downgrade: rc 0 COMMITTED dbChanged 2 · stdout runId=`resultDelivery.runId`=백업 runId=완료 기록 runId · 백업 `sha256`=완료 기록 `backupSha256` · 이후 읽기 전용 check rc 0 봉투 0 (b) fallback 경로: 최종 스냅샷·receipt·stderr·백업·완료 기록 runId 동일(UUID) · receipt `replaced:true`·`postReplaceReadbackVerified:true`·WITHIN_BUDGET · 재대조 rc 0 봉투 0 | (a) 동일(적용 확인) (b) receipt 없음·`fallbackFinalized:true` |

- **pre 결함 증명(추출 단위)**: `results/probe-r15b-1.json` vs `results/probe-r16b-1.json` — `applyStateContract` 를 양쪽 가드에서 추출해 동일 payload 로 호출. r15b-1: null/undefined/`""`/0/false/[]/{} /missing 및 누락+COMMIT 사실 모두 `commitOutcome:"NOT_STARTED"`·`databaseChanged:false`. r16b-1: 모두 `commitOutcome:"COMMIT_OUTCOME_UNKNOWN"`·`databaseChanged:null`·`commitOutcome:invalid:*` 위반.

---

## 3. 기존 회귀 `RB-01~159` (실 PG18.7 55481 · `r16b-1` `f4e4863a…`)

| 하네스 | 범위 | 결과 | 태그/파일 |
|---|---|---:|---|
| `r15b_rb_verify_r16b_adapt` | RB-146~159 | **14/14** (2회: `rb-r15b-post`·`rb-r15b-r3`) | `rb-r15b-post/r15b-rb.json` |
| `r14b_rb_verify_r15b_adapt` | RB-120~145 | **26/26** | `rb-r14b-post/r14b-rb.json` |
| `r13b_rb_verify_r16b_adapt` | RB-107~119 | **13/13** | `rb-r13b-post/r13b-rb.json` |
| `r12b_rb_verify` | RB-88~106 | **19/19** | `rb-r12b-post/r12b-rb.json` |
| `r11b_rb_verify` | RB-74~87 | **14/14** | `rb-r11b-post/r11b-rb.json` |
| `r10c_rb_verify` | RB-56~73 | **18/18** | `r10c-post/r10c-rb.json` |
| `r9c_rb_verify` | RB-35~55 | **21/21** | `r9c-post/r9c-rb.json` |
| `r8c_rb_verify` | RB-17~34 | **18/18** | `r8c-post/r8c-rb.json` |
| `r7c_rb_verify` | RB-01~16(+09b) | **17/17** | `r7c-post/r7c-rb-post.json` |
| **합계** | RB-01~159 | **160/160** | |

- 모든 실행 `portFree:true`·`postmasterPidExists:false`·`httpCalls:0`·`egressBlocked:0`. 결과 JSON 의 `guardSha256` = `f4e4863a…`(r8c/r7c 구 하네스는 자체 필드 없음 — 실행 태그 로그·단일 경로 실행으로 확인).
- **하네스 적응(투명 공개)**: EXT-R15-07 로 최종 스냅샷의 `fallbackFinalized:true` 선기록이 제거됐으므로, `r15b` 하네스의 **그 단언에 해당하는 5개 지점**(RB-152·153·154·155·157)만 `finalizationSelfCertified:false` + 별도 receipt(`finalizationReceiptPath`)의 `finalize.replaced`·`directorySyncedAfterReplace`·`postReplaceReadbackVerified`·`snapshotNowOnDiskSha256` 확인으로 바꿨다 → `scripts/r15b_rb_verify_r16b_adapt.mjs`(원본 `r15b_rb_verify.mjs` 무수정 보존). **원본 r15b 하네스를 r16b-1 에 그대로 실행하면 9/14 PASS·정확히 RB-152·153·154·155·157 5건 실패**(`results/rb-r15b-orig-on-r16b/`)하고, 원본을 r15b-1 에 실행하면 14/14(`results/rb-r15b-orig-post/`)다 — 차이가 의도한 계약 변경(선기록 제거)에만 국한됨을 보인다. `r13b` 는 R15-B 적응본의 `TOOL_VERSION` 기대 분기에 `r16b-1` 을 추가한 1줄 치환본(`r13b_rb_verify_r16b_adapt.mjs`), `r14b` 는 환경변수(`R14B_EXPECT_TOOL_VERSION=r16b-1`)로만 동작하는 R15-B 적응본 원본 그대로, `r12b` 는 `R12B_EXPECT_TOOL_VERSION=r16b-1` 환경변수, `r8c` 는 BASE/port/role 상수만 치환(`d03_r16b/55481/r16b_test`), `r7c`·`r9c`·`r10c`·`r11b` 는 원본 그대로 실행.

---

## 4. 변이 시험 (`MUT-R16B-01~22`)

r16b-1 사본에 변이를 주입해 `r16b_rb_verify`(RB-160~177) 로 검출. 원본은 수정하지 않았고 전후 sha 동일(`restoredIdentical:true`, before/after `f4e4863a…`). 상세 `results/mutations-r16b/<ID>.json`·`summary.json`, 로그 `logs/mut-<ID>.log`.

| ID | 변이 | 결과 | 검출 시험 |
|---|---|---|---|
| MUT-R16B-01 | 손상 commitOutcome → NOT_STARTED 환원(r15b-1 회귀) | KILLED | RB-163~167 |
| MUT-R16B-02 | `commitOutcome:invalid` 위반 기록 제거 | KILLED | RB-163~167 |
| MUT-R16B-03 | 커밋 불명확 시 `databaseChanged=null` 강제 제거 | KILLED | RB-163~167 |
| MUT-R16B-04 | 커밋 불명확 시 `databaseOperationSucceeded=null` 강제 제거 | KILLED | RB-163·166·167 |
| MUT-R16B-05 | 위반 시 `rollbackAllowed=false` 강하 제거 | KILLED | RB-163~167 |
| MUT-R16B-06 | 상태 계약 위반 rc 0→1 강제 제거 | KILLED | RB-163~167·176 |
| MUT-R16B-07 | 최종화 실패 시 임시 파일 정리 생략 | KILLED | RB-168~172·174 |
| MUT-R16B-08 | 최종화 실패 시 1단계 스냅샷 훼손 | KILLED | RB-168~172·174 |
| MUT-R16B-09 | 임시 fsync 실패 무시하고 rename 진행 | KILLED | RB-169 |
| MUT-R16B-10 | 임시 재읽기 불일치 무시하고 rename 진행 | KILLED | RB-170 |
| MUT-R16B-11 | ftruncate 실패 무시(r15b-1 회귀) | KILLED | RB-171 |
| MUT-R16B-12 | rename 실패 시에도 `replaced=true` 선기록 | KILLED | RB-172 |
| MUT-R16B-13 | receipt 가 교체 실패에도 FINAL 스냅샷이라고 주장 | KILLED | RB-168~172·174 |
| MUT-R16B-14 | 최종 스냅샷에 `fallbackFinalized:true` 선기록 재도입 | KILLED | RB-169·173·177 |
| MUT-R16B-15 | 마지막 완전 쓰기 직후 마감 초과 검사 제거 | KILLED | RB-173 |
| MUT-R16B-16 | stdout 1차 JSON 에 `deliveryElapsedMs:0`/`false` 선기록 회귀 | KILLED | RB-173·175 |
| MUT-R16B-17 | 최종화 temp fsync 후 마감 초과 검사 제거 | KILLED | RB-174 |
| MUT-R16B-18 | 최종화 진입 전 마감 초과 검사 제거 | KILLED | RB-174 |
| MUT-R16B-19 | 1단계 fsync 마감 초과 관찰(noteDeadline) 제거 | KILLED | RB-174 |
| MUT-R16B-20 | receipt `completionObservation.delivered` 를 교체 성공에 종속 | KILLED | RB-172 |
| MUT-R16B-21 | rc 7 강제를 비정상 rc 에도 확대(기존 실패코드 덮음) | KILLED | RB-176 |
| MUT-R16B-22 | receipt `totalDeliveryElapsedMs` 를 0 으로 선기록 | KILLED | RB-174·175 |

**생존 변이 없음(22/22 KILLED).** 시험 과정 투명 기록: MUT-R16B-12 초판 변이는 fault 토큰이 rename 호출 *앞*에서 던져 변이 라인이 실행되지 않아 SURVIVED(동등 변이)로 나왔고, 변이를 "rename 단계 진입 직후 `replaced=true` 설정"으로 수정해 재실행 → KILLED 로 확정했다.

---

## 5. `IS TRUE` CHECK · 경계 · 정리

### 5.1 IS TRUE CHECK 10/10
`python3 scripts/r10c_check_truth.py` → `results/ext-r7-15-check-truth.json`: PostgreSQL 18.7, `newAllMatch:true`(10/10) · `oldAllMatch:false`(9/10, 레거시 `operation=NULL, restoreOf=7` 1건 불일치 유지 — `null7OldAllowed:true`·`null7NewAllowed:false`) · `restoreSelfNewAllowed:false` · `tablesAfterReset:45` · `leftoverScratchTables:[]`.

### 5.2 경계
- `/workspace/dart`: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` (기존 그대로) — 무변경.
- `rhk103/dart`·`IAAS`·기존 `R15-*` 산출물: 읽기만 함, 무수정. GitHub push 없음. 산출물은 신규 `/workspace/downloads/d03-p2r16-b-guard-durability-20270101/`.
- PG 55481: 모든 실행 후 `pg_ctl fast stop` rc 0, `postmaster.pid` 없음, postgres 프로세스 0, 55481 `SO_REUSEADDR` bind 성공(FREE). 격리 트리 `/workspace/.tmp/d03_r16b`(dart·node_modules·pgsetup·pgdata·스크립트·중간결과) 삭제 완료.

### 5.3 투명 고지 (검증 조건의 한계·재현성)
1. **격리 트리 위치**: `/tmp` 가 128MB tmpfs 라 node_modules 포함 트리를 담을 수 없어 이전 라운드들과 동일하게 `/workspace/.tmp/d03_r16b/dart` 에 R15-G v3 트리(HEAD+`cumulative-r15-from-head.patch`, tree `47270803…`)를 복원해 실행하고 완료 후 삭제했다. 제품 코드 diff 0 — api dist 는 같은 소스에서 `node ./build.mjs` 로 재빌드(194파일)했고 빌드 스탬프만 다르다.
2. **pre 대조의 성격**: r15b-1 은 R16-B 신규 주입 토큰(`result-finalize-*`·`commit-outcome-*`·`result-fd1-write-delay`)을 구현하지 않아, RB-163~175 의 pre 는 "토큰 미지원 → 정상 경로"(선기록 파일 유지 등)를 기록한다. NOT_STARTED 환원 결함은 `r16b_state_contract_probe.mjs` 로 양쪽 `applyStateContract` 를 추출해 같은 payload 로 직접 호출해 증명했고(`results/probe-r15b-1.json` vs `probe-r16b-1.json`), 원자적 교체 결함(partial write 혼합·선기록·오류 무시)은 r15b-1 소스 구조(제자리 O_WRONLY 덮어쓰기·`ftruncateSync` try/catch·호출 전 `fallbackFinalized:true`)와 RB-168~172 의 pre 관찰(FINAL+`fallbackFinalized:true`, receipt 없음)로 기록했다.
3. **RB-160~162·176~177**: v8.46 §10.3·§26.3 이 "후보 시험에서 명시적으로 계약을 확인"하도록 한 항목이다. RB-160~162 와 RB-176~177 은 r15b-1 에서도 같은 보호가 동작함을 pre 가 통과로 기록한다(적용 확인 — 결함 재현 대상 아님). RB-160 은 계약의 양방향을 고정했다: `originCorrectionId` 키 생략(null)=DISCLOSURE_SCOPE_ONLY 정상 허용, 원시 봉투의 명시적 `originCorrectionId:null`=형상 오류로 거부.
4. **협력적 마감 계약(EXT-R15-08 선택안 A)**: 이 가드는 하드 마감을 주장하지 않는다. 예산(`ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS`, 기본 30000ms)은 채널·최종화·rename 진입에 대한 협력적 소프트 마감이고, 동기 I/O 호출(open/write/fsync/ftruncate/read/디렉터리 fsync) 자체는 중단할 수 없어 완료 시각을 관찰해 `deadlineExceededDuring*`·`deadlineStatus` 로 보고한다. 마감 초과 뒤에는 새 전달 단계(재시도·fallback 쓰기·최종화·rename)에 진입하지 않으며, 초과 관찰 보고만 예산+`ROLLBACK_GUARD_RESULT_REPORT_GRACE_MS`(기본 1000ms) 안에서 receipt 1회·stderr 마커 최대 200ms 시도한다(하드 상한은 외부 감시자 몫 — 선택안 B 는 범위 밖).
5. **관측값 0 의 의미(RB-175)**: stdout 1차 JSON 의 `elapsedUntilSnapshotMs` 는 직렬화 시점까지의 실측 경과(빠른 경로에서 0–1ms)이며, 상수 선기록이 아니다(구 `deliveryElapsedMs:0` 은 실측과 무관한 상수였다). 완료 시각·전체 경과는 stdout 스냅샷에서 null, receipt·마커에서 실측 사후 기록이다.
6. **receipt 파일 수명**: `<fallback>.<runId>.receipt.json` 은 O_CREAT|O_EXCL 신규 파일이며, receipt 쓰기 자체가 실패하면 이번 호출이 만든 부분 파일만 제거하고 receipt 오류를 stderr 마커(`receiptError=…`)에 남긴다(RB-168~172 정상 경로에서는 receipt 성공). receipt 의 내구성도 자기 파일 안에서 주장하지 않고 쓰기·fsync·재읽기 관찰값은 반환값으로만 쓰며, 최종 판단은 외부 대조에 맡긴다(`externalVerificationRequired:true`).
7. **하네스 최소 적응** — §3 참조(r15b 5개 단언 → receipt 확인, r13b TOOL_VERSION 분기 1줄, r8c 상수 치환, r14b/r12b 환경변수). 원본 하네스 파일은 수정하지 않았다.
8. **r8c/r7c 결과 JSON** 은 구 하네스라 `guardSha256` 필드가 없고, 실행 로그(`logs/r8c-post.log`·`logs/r7c-post.log`)와 단일 경로 실행으로 확인했다.

---

## 6. 산출물 (`/workspace/downloads/d03-p2r16-b-guard-durability-20270101/`)

- `scripts/rollback_guard.mjs` — **`r16b-1`** sha256 `f4e4863aef29073c0931b6c3e9dcb4ae72f57865a65e9fce5e7f8b867d097254` (3,575줄 · 233,899 B)
- `scripts/rollback_guard_r15b-1-baseline.mjs` — 기준선 `4183a264…` (비교·패치 원본)
- `r16b-from-r15b.patch` — 896줄 · 65,656 B · `ef8d6524…` (`+543/-78`, `git apply -p1` → sha `f4e4863a…`)
- `scripts/r16b_rb_verify.mjs` (`edd1757a…`) — RB-160~177 하네스(18건, post/pre) · `scripts/r16b_state_contract_probe.mjs` (`493a97f0…`) — `applyStateContract` 추출 단위 시험
- `scripts/r15b_rb_verify_r16b_adapt.mjs` (`9fd841b6…`) · `scripts/r13b_rb_verify_r16b_adapt.mjs` (`8d39ac44…`) · `scripts/r14b_rb_verify_r15b_adapt.mjs`·`r12b…r7c_rb_verify.mjs`(원본 사본) · `scripts/r15b_rb_verify.mjs`(원본) · `scripts/r11b_iso_runner.py`·`r11b_iso_pg.py`·`setup_pg.py`·`r11b_iso_pg.py`·`r10c_check_truth.py`·`r1g_egress_guard.mjs`·`r12b_postcommit_throw_preload.mjs` · `scripts/run_r16b_mutations.py` (`8b095bf2…`) · `scripts/run_rb_r16b.sh` · `scripts/make_tree_r16b.sh`
- `results/`: `rb-r16b-post/`(18/18) · `rb-r16b-pre/`(18/18, r15b-1 대조) · `rb-r15b-post/`(14/14) · `rb-r15b-r3/`(14/14 재실행) · `rb-r14b-post/`(26/26) · `rb-r13b-post/`(13/13) · `rb-r12b-post/`(19/19) · `rb-r11b-post/`(14/14) · `r10c-post/`(18/18) · `r9c-post/`(21/21) · `r8c-post/`(18/18) · `r7c-post/`(17/17) · `rb-r15b-orig-post/`(원본 하네스×r15b-1 14/14) · `rb-r15b-orig-on-r16b/`(원본 하네스×r16b-1 9/14, 계약 변경 5건) · `mutations-r16b/`(22) · `probe-r15b-1.json` · `probe-r16b-1.json` · `ext-r7-15-check-truth.json` · `logs/`
- `SHA256SUMS.txt` — 자기 자신 제외 전 파일, `sha256sum -c` OK
- `operationalCutoverReady:false` — r16b-1 은 운영 전환·배포·제품 채택 승인이 아니다.
