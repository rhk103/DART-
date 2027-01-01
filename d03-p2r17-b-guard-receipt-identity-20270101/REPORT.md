# D-03 P2-R17-B — 운영 가드 `r17b-1` (receipt 예상·실측 관측 분리 · 대상 신원 2단계 상태 · 마감 경계 통일)

- 작성: 2027-01-01 (Asia/Seoul) · D-03 P2-R17-B (사용자 승인 `#182224`: P2-R17 3트랙 병렬 착수, 트랙 B)
- 대상 감사 의견: `/workspace/downloads/d03-v847-audit-reply-20270101.txt` (`3,062줄`) — **`EXT-R16-04`·`EXT-R16-05` (MAJOR 2건)**, **`EXT-R16-M03`·`EXT-R16-M04` (MINOR 2건)**, 추가 반례 `RB-178~192` (v8.47 §19.3)
- 범위: **저장소 밖 운영 도구 `rollback_guard.mjs` 1개 파일 + 동반 소비자 판정기·시험 하네스 전용** — `/workspace/dart`·제품 코드·`rhk103/dart`·IAAS·기존 `R16-*` 산출물 무접촉. GitHub push 없음.
- 기준 가드: `r16b-1` (`f4e4863aef29073c0931b6c3e9dcb4ae72f57865a65e9fce5e7f8b867d097254`, 3,575줄 · 233,899 B, `/workspace/downloads/d03-p2r16-b-guard-durability-20270101/scripts/rollback_guard.mjs`)
- 결과물: **`r17b-1` sha256 `92a1ee18cd1e3b1436aecfb14017746249c279cd06ecd1ca3a107155be4e8015`** (3,816줄 · 251,736 B) · 패치 `r17b-from-r16b.patch` (717줄 · `+313/-72` · sha256 `080a055c3347679df399b5efec78e6241c76440424419197cf9166753d14e478`, `git apply -p1` 결과 sha 일치)
- 실행 환경: 실 PostgreSQL **18.7** (`18.7-1.pgdg13+5`) **`127.0.0.1:55484`** (role/db `r17b_test`, 45테이블) · Node **v22.14.0** · 격리 트리 `/workspace/.tmp/d03_r17b/dart` = **R15-G v3 최종 후보 트리** (`/workspace/dart` HEAD `2d06f523…` + `cumulative-r15-from-head.patch` `06d7e806…` → commit `96dd3709…`, tree **`47270803319b5a5cdd2db4f98a2edac759aa18a8`**, 1,505 추적파일, api dist 194파일, 빌드 스탬프 `version=20270101-1148 commit=96dd370`). 완료 후 삭제.

---

## 0. 결론 요약

| 항목 | 결과 |
|---|---|
| `EXT-R16-04` (MAJOR) receipt 예상 SHA ↔ 실제 디스크 관측 혼재 | `snapshotNowOnDisk`·`snapshotNowOnDiskSha256`·`provisionalSnapshotSha256` 제거. receipt schema **v2** 의 `snapshotObservation { intended, disk, provisional }` 로 분리 — 예상값(intended.sha256)·교체 관찰(disk.replacementObserved)·실제 재읽기 지문(disk.observedSha256, **원시 바이트 해시**)·재읽기 판정(disk.readbackStatus: `MATCH\|MISMATCH\|UNAVAILABLE\|NOT_ATTEMPTED\|UNKNOWN`)을 별도 필드로만 기록. 재읽기 실패(UNAVAILABLE) 시 observedSha256=null(예상값으로 채우지 않음). 교체 전 실패 시 provisional 관측은 신원 확인 후에만 직접 재읽기, 신원 불확실이면 UNKNOWN·observed null(기존 스냅샷 보존 임의 확정 금지). 동반 소비자 판정기 `r17b_receipt_consumer.mjs` 는 미확인·불일치·부재·신원 불일치를 정상 복구로 승격하지 않는다 |
| `EXT-R16-05` (MAJOR) 최초·최종 대상 신원 및 마감·내구성 상태 구분 | 단일 불리언 `finalize.targetInodeRechecked` 제거 → `identityChecks.initialTargetIdentity`(교체 단계 진입 전) · `identityChecks.preReplaceTargetIdentity`(rename 직전) 를 `NOT_ATTEMPTED\|MATCHED\|MISMATCHED\|UNAVAILABLE` 상태로 분리(각 상세 `initial`·`preReplace` {state, checkedAt, expected, observed, error}). `durability` {tempFileFsyncCompleted, directoryFsyncAfterReplaceCompleted, postReplaceReadbackCompleted, finalSnapshotDurability, externalConsumerVerificationCompleted:false} 분리. 마감 경계를 `>=` 하나로 통일(`deadlineReachedAt(instant, deadline) = instant >= deadline` → 경계 정확히 동일 시각 = REACHED → 새 단계 진입 금지, 완료 상태도 `EXCEEDED`; 이전엔 단계 `>=` / 완료 `>` 로 동일 시각에 진입 금지+WITHIN_BUDGET 공존) |
| `EXT-R16-M03` (MINOR) RB `startedAt` 기록 시점 | `r17b_rb_verify.mjs`(및 적응본 `r16b_rb_verify_r17b_adapt.mjs`)가 시험 **시작 시점**에 `startedAt`·`startedMono` 기록, 끝에 `finishedAt`·`elapsedMs` 별도 기록. 각 check 에 `startedAt`/`finishedAt`/`order` 기록 → `results.timing.orderInvariant` 검증(RB-191). 역사 대조로 r16b-1 하네스의 결함(`startedAt 16:08:47.862Z` > RB-175 `receiptCompletedAt 16:08:47.133Z`) 확인 |
| `EXT-R16-M04` (MINOR) RB-175 기능 계약·성능 임계값 혼재 | 기능 계약(시각 관계·합계 일치·상태 일치·교체/재읽기/지문 일치)과 성능 임계값(최종화 100ms, 200ms)을 분리 판정·기록. 기대 완화 없음 — 기능 항목은 그대로이고 100ms 는 별도 `performanceThresholdSatisfied` 로 실측치와 함께 기록. 최초 실패 이력 미삭제: 역사 R16-G 최초 시도(`378-20=358ms>100`, RB-175 FAIL·기능 계약은 충족)와 재실행 PASS 를 해시와 함께 보존 + 이번 실행 최초 시도(150ms 지연 주입: finalization 170ms, functional=true·performance=false·legacyCombinedPass=false)와 재실행(19ms, functional=true·performance=true)을 `rb-175-attempts.json` 에 나란히 보존 (`firstAttemptPassed=false`, `retryPassed=true`, `functionalContractSatisfied=true`, `performanceThresholdSatisfied` 실값, `retryReason`) |
| 신규 반례 `RB-178~192` | **15/15 PASS** (post `r17b-1`: `results/rb-r17b-post/r17b-rb.json`, guardSha256 `92a1ee18…`) · 반복 실행 **15/15 PASS** (`rb-r17b-post-r2`, 동일 검사) · **pre 대조 15/15** (`rb-r17b-pre`, `r16b-1` `f4e4863a…` — 신규 토큰 미지원 정상 경로 또는 결함 재현 기록, 각 항목 pre 의미는 §3 표) |
| 기존 회귀 `RB-01~177` | **178/178 PASS** — r16b 적응본 18/18(RB-160~177, `rb-r16b-post`) · r15b 적응본 14/14(RB-146~159) · r14b 26/26 · r13b 적응본 13/13 · r12b 19/19 · r11b 14/14 · r10c 18/18 · r9c 21/21 · r8c 적응본 18/18 · r7c 17/17 (실 PG18.7 55484, `r17b-1` sha `92a1ee18…`, 전 실행 `portFree:true`·`postmasterPidExists:false`·`httpCalls:0`·`egressBlocked:0`). **RB-01~192 합계 193/193 체크 PASS** (r7c 17 + 18 + 21 + 18 + 14 + 19 + 13 + 26 + 14 + 18 + 15 = 193) |
| `IS TRUE` CHECK | **10/10** — `newAllMatch:true`(10/10) · `oldAllMatch:false`(9/10, 레거시 `operation=NULL, restoreOf=7` 1건 불일치 유지) · `null7OldAllowed:true`·`null7NewAllowed:false` · `restoreSelfNewAllowed:false` · `tablesAfterReset:45` · `leftoverScratchTables:[]` (`results/ext-r7-15-check-truth.json`) |
| 변이 시험 | **`MUT-R17B-01~17` (가드 17) + `MUT-R17B-C01~03` (소비자 3) = 20/20 KILLED · 0 SURVIVED** — 원본 sha 전후 동일 `restoredIdentical:true`(guard `92a1ee18…`), `consumerRestoredIdentical:true` (`results/mutations-r17b/summary.json`) |
| 경계·정리 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`, `?? reports/` 무변경 · PG 정지·`postmaster.pid` 없음·postgres 프로세스 0 · **55484 FREE**(SO_REUSEADDR bind OK) · 임시 트리 `/workspace/.tmp/d03_r17b` 삭제 · 민감정보 스캔 `PASS_0_HITS`(`results/pii-secret-scan-r17b.json`) · `operationalCutoverReady:false`·`approval_issued:false` 유지 — r17b-1 은 운영 전환·배포·제품 채택 승인이 아니다 |

---

## 1. 결함 계열 원인 분석 (L1 현상 → L2 직접 원인 → L3 구현 구조 → L4 공통 설계 → L5 통제 실패)

### 1.1 EXT-R16-04 — receipt 가 "쓰려고 준비한 문자열의 SHA"를 디스크 관측값 자리(snapshotNowOnDiskSha256)에 기록
- **L1 현상**: r16b-1 receipt 는 `snapshotNowOnDisk: snapshotReplaced ? "FINAL_AFTER_DELIVERY" : "PROVISIONAL_BEFORE_VERIFICATION"`, `snapshotNowOnDiskSha256: snapshotReplaced ? sha256Hex(finalSnapshotText) : fallback.sha256` 를 기록했다. `finalSnapshotText` 는 디스크에서 다시 읽은 값이 아니라 **기록하려고 준비한 원본 문자열**이다. 사후 재읽기 실패(`postReplaceReadbackVerified=false`)와 공존 가능해 필드 이름이 실제 관측값처럼 되어 있었다. 추가로 `snapshotReplaced=false` 만으로 기존 1단계 스냅샷이 온전히 있다고 확정할 수 없다(대상 신원 자체가 미확인일 수 있음). 재읽기 지문도 `sha256Hex(after.toString("utf8"))` 로 텍스트 변환 뒤 해싱했다.
- **L2 직접 원인**: 지문 하나(`snapshotNowOnDiskSha256`)를 두 의미(예상·관측)에 겸용했고, 재읽기 결과(성공/불일치/실패/미시도)를 표현할 어휘가 없었다(불리언 `postReplaceReadbackVerified` 뿐).
- **L3 구현 구조**: finalize 결과(관찰)와 receipt 조립(기대)이 별도 축으로 분리되지 않아, receipt 빌더가 예상 문자열을 그대로 관측 자리에 복사했다.
- **L4 공통 설계**: 운영 증거에서 **예상값 ≠ 실제 관측값**. 예상값은 기록할 수 있지만 관측값 자리에 넣으면 장애 시 거짓 사실이 된다. 관측하지 못한 값은 null + 상태(UNAVAILABLE/NOT_ATTEMPTED/UNKNOWN)로만 남긴다.
- **L5 통제 실패**: RB-168~172 는 성공·실패 단계만 봤고 "교체 성공+재읽기 실패", "교체 성공+내용 불일치", "교체 전 실패 시 기존 파일 확인", "receipt 소비자 거부" 반례가 없었다.
- **교정**: `buildSnapshotObservation()` 추가 — `{intended:{phase,sha256,bytes}, disk:{replacementObserved, observedSha256, observedBytes, readbackStatus, readbackError, observationMethod}, provisional:{expectedSha256, observedSha256, observedBytes, readbackStatus, identityVerified, observationMethod, error}, allowedReadbackStatuses, selfCertified:false, externalVerificationRequired:true}`. 지문은 `sha256Bytes(buf)`(원시 바이트)로 계산. `finalize.postReplaceReadbackStatus`·`postReplaceReadbackError` 추가, `postReplaceSha256` 원시 바이트화. provisional 은 ① finalize 신원 검사가 MISMATCHED/UNAVAILABLE 이면 UNKNOWN·observed null ② 그 외에는 관측 시점에 디스크 파일 inode 를 1단계 파일 inode(`fallback.inode`)와 직접 대조한 뒤에만 직접 재읽기(MATCH/MISMATCH). 교체 성공 시 "post-replace 재읽기 EIO"·"재읽기 바이트 변조" 주입 토큰으로 관측 상태를 구분한다.

### 1.2 EXT-R16-05 — 단일 불리언 `targetInodeRechecked`·경계 비교 혼재·내구성/외부 검증 혼재
- **L1 현상**: `targetInodeRechecked` 는 임시 파일 생성 전 최초 검사에서 true 가 됐고, rename 직전 재검사는 별도 표현이 없었다. 임시 파일 쓰기 실패 → 최초 성공·최종 미시행인데도 단일 불리언은 true. 최종 재검사 불일치로 중단해도 true. 또한 마감은 단계 검사에 `>=`, 완료 상태에 `>` 를 써서 정확히 같은 시각에 "다음 단계 진입 금지"와 "완료 WITHIN_BUDGET"이 공존했다. 내구성(temp fsync·디렉터리 fsync·교체 후 재읽기·단계별 마감 초과)·외부 소비자 검증 완료가 하나의 boolean/필드에 섞였다.
- **L2 직접 원인**: 신원 검사 2회를 하나의 불리언에 매핑, 경계 비교 연산자 2종 혼용, 영수증 안에 단계별 상태 어휘 부재.
- **L3 구현 구조**: finalize 상태 모델이 "성공 여부 불리언 묶음"이어서 "미시도"와 "실패"와 "성공"이 구분되지 않았다.
- **L4 공통 설계**: 기계 소비 계약은 상태 어휘(닫힌 집합)로 쓴다 — NOT_ATTEMPTED(미시행) ≠ MISMATCHED(불일치) ≠ UNAVAILABLE(확인 불가) ≠ MATCHED. 시간 경계는 단일 비교 연산자(SSOT)로 정의한다. 생산자는 외부 소비자 검증 완료를 주장하지 않는다.
- **L5 통제 실패**: RB-160~177 은 정상 교체 경로와 몇몇 실패만 시험했고 신원 재검사 실패·디렉터리 fsync·동일 시각 경계·receipt 실패 후 승격 금지 반례가 없었다.
- **교정**: `IDENTITY_CHECK_STATES`·`identityChecks{initialTargetIdentity, preReplaceTargetIdentity, initial, preReplace}`(r16b 의 단일 불리언 제거), `durability{tempFileFsyncCompleted, directoryFsyncAfterReplaceCompleted, postReplaceReadbackCompleted, postReplaceReadbackStatus, finalSnapshotDurability, externalConsumerVerificationCompleted:false}`, `DEADLINE_BOUNDARY_CONTRACT{comparator:">=", equality:"REACHED", completionStatusAtEquality:"EXCEEDED", stageEntryRule:"BLOCKED_WHEN_DEADLINE_REACHED", hardDeadlineGuaranteed:false}` + `deadlineReachedAt()`/`deadlineStatusFor()` 로 전 시간 검사 통일(writeAllSyncFd 진입·완료, writeFallbackResult 진입·noteDeadline, finalize 진입/fsync 후/rename 전, provisional·stderr·final 스냅샷·완료·마커). `delivery.deadlineBoundary`·receipt `completionObservation.deadlineBoundaryContract`·마커 `deadlineBoundary=REACHED_AT_EQUALITY` 명시. 시험 전용 고정 시계(§5 투명 고지)로 경계 동일 시각을 결정적으로 재현(RB-184).

### 1.3 EXT-R16-M03 — 하네스 `startedAt` 이 결과 생성 시점에 기록
- **L1 현상**: `r16b_rb_verify.mjs` 는 checks 종료 후 `results = { ..., startedAt: new Date().toISOString(), checks }` 를 만들었다(첫 시도 파일: `startedAt 2026-12-31T16:08:47.862Z` > RB-175 `receiptCompletedAt 16:08:47.133Z`).
- **교정**: `main()` 첫 줄에서 `startedAt`·`startedMono` 기록, 각 `check()` 에 `startedAt`/`finishedAt`/`order`, 결과에 `finishedAt`·`elapsedMs`·`timing.orderInvariant`. 적응본 `r16b_rb_verify_r17b_adapt.mjs` 에도 동일 반영. 기존 산출물은 덮어쓰지 않고 역사 파일로만 대조(RB-191).

### 1.4 EXT-R16-M04 — RB-175 가 기능 계약과 환경 성능 단언을 한 불리언으로 결합
- **L1 현상**: RB-175(b) `total <= rd.deliveryElapsedMs + 100` 이 최종화 100ms 라는 환경 성능 기준을 기능 시험 필수 조건으로 넣어 최초 시도가 FAIL(최종화 358ms — 기능 계약은 깨지지 않았다는 것을 감사가 재계산).
- **교정**: 기능 계약(시각 관계·합계 `total = completedAt − deliveryStartedAt`·`elapsedUntilSnapshotMs ≤ total`·`total ≤ external`·`receiptAssembledAt ≥ completedAt`·deadlineStatus·교체/재읽기/지문 일치)과 성능 임계값(100ms/200ms) 분리. 최종화 소요시간 실측 필드 `completionObservation.finalizationObservation{finalizeStartedAt, finalizeCompletedAt, deliveryElapsedBeforeFinalizeMs, finalizationElapsedMs}` 추가. **기존 실패 삭제·기대 완화 없음**: 역사 최초 실패·재실행 두 파일을 해시와 함께 기록하고, 이번 실행에서도 최초 시도(지연 주입)와 재실행을 둘 다 `results/rb-r17b-post/rb-175-attempts.json` 에 보존(RB-192).

---

## 2. `r17b-1` 변경 명세 (r16b-1 대비 `+313/-72`, 717줄 패치)

| 영역 | 변경 |
|---|---|
| 상수·함수 | `TOOL_VERSION="r17b-1"` · `IDENTITY_CHECK_STATES` · `SNAPSHOT_READBACK_STATUSES` · `deadlineReachedAt(instant,deadline)=instant>=deadline` · `deadlineStatusFor()` · `DEADLINE_BOUNDARY_CONTRACT` · `sha256Bytes(buf)` · `nowMs()`(정상 실행 = `Date.now()`) · `hasFaultToken()` |
| `writeAllSyncFd` | 진입·부분 쓰기 후·완전 쓰기 후 경계 검사를 `deadlineReachedAt()` 로 통일. `deadlineBoundary` 를 `resultDelivery` 에 명시 |
| `writeFallbackResult` | noteDeadline·진입 검사를 `deadlineReachedAt()` 로 |
| `finalizeFallbackResult` | 전면 재작성: ① 최초 신원 검사 → `identityChecks.initial` ② rename 직전 신원 검사 → `identityChecks.preReplace` (state/checkedAt/expected/observed/error) ③ `postReplaceReadbackStatus`(MATCH/MISMATCH/UNAVAILABLE)·`postReplaceReadbackError` ④ 재읽기 지문 원시 바이트 ⑤ `startedAt`/`completedAt` ⑥ `targetInodeRechecked` 삭제 ⑦ 신규 주입 토큰 `result-finalize-postreadback-eio`·`result-finalize-initial-target-changed`·`result-finalize-prerename-target-changed`·`result-finalize-prerename-stat-fail` |
| `buildSnapshotObservation` (신규) | receipt 스냅샷 관측 구조(intended/disk/provisional) 생성 — 예상·관측 분리, 관측 불가 null, 원시 바이트 해시, 신원 불확실 시 UNKNOWN |
| `out()` | 고정 시계 훅(`delivery-clock-pin-at-deadline`) · provisional/stderr/final 스냅샷·완료·마커 경계 통일 · receipt schema **v2** (`d03-rollback-guard-finalization-receipt-v2`) — `deadlineBoundaryContract`·`finalize{startedAt, completedAt, postReplaceReadbackStatus, postReplaceReadbackError}`·`identityChecks`·`durability`·`snapshotObservation`·`completionObservation.finalizationObservation` 추가, `snapshotNowOnDisk*`·`provisionalSnapshotSha256` 삭제. 마커에 `deadlineBoundary=REACHED_AT_EQUALITY`·`receiptSchema=…-v2` |

### 2.1 receipt v2 요지 (예시 키)
```json
{
  "schema": "d03-rollback-guard-finalization-receipt-v2",
  "deadlineBoundaryContract": { "comparator": ">=", "equality": "REACHED", "completionStatusAtEquality": "EXCEEDED", "stageEntryRule": "BLOCKED_WHEN_DEADLINE_REACHED", "hardDeadlineGuaranteed": false },
  "finalize": { "replaced": true, "postReplaceReadbackVerified": true, "postReplaceReadbackStatus": "MATCH", "postReplaceReadbackError": null, "startedAt": "…", "completedAt": "…", "deadlineExceededDuring": null, "…": "기존 필드 유지(targetInodeRechecked 제외)" },
  "identityChecks": { "contract": "INITIAL_AND_PRE_REPLACE_SEPARATE", "initialTargetIdentity": "MATCHED", "preReplaceTargetIdentity": "MATCHED", "initial": { "state": "MATCHED", "checkedAt": 1798771943821, "expected": { "dev": 65074, "ino": 1060688 }, "observed": { "dev": 65074, "ino": 1060688 }, "error": null }, "preReplace": { "…": "동형" } },
  "durability": { "tempFileFsyncCompleted": true, "directoryFsyncAfterReplaceCompleted": true, "postReplaceReadbackCompleted": true, "postReplaceReadbackStatus": "MATCH", "finalSnapshotDurability": "DIRECTORY_FSYNC_OBSERVED_AFTER_REPLACE", "externalConsumerVerificationCompleted": false },
  "snapshotObservation": {
    "intended": { "phase": "FINAL_AFTER_DELIVERY", "sha256": "<준비한 최종 문자열 원시 바이트 sha>", "bytes": 6381 },
    "disk": { "replacementObserved": true, "observedSha256": "<실제 재읽기 원시 바이트 sha>", "observedBytes": 6381, "readbackStatus": "MATCH", "readbackError": null, "observationMethod": "RAW_BYTE_REREAD_AFTER_REPLACE" },
    "provisional": { "expectedSha256": "<1단계 sha>", "observedSha256": null, "observedBytes": null, "readbackStatus": "NOT_ATTEMPTED", "identityVerified": true, "observationMethod": "REPLACED_BY_FINAL_SNAPSHOT", "error": null },
    "selfCertified": false, "externalVerificationRequired": true
  },
  "completionObservation": { "completedAt": "…", "totalDeliveryElapsedMs": 98, "deliveryDeadlineExceededAtCompletion": false, "deadlineStatus": "WITHIN_BUDGET", "finalizationObservation": { "finalizationElapsedMs": 19 }, "…": "기존 필드 유지" }
}
```
> `snapshotObservation.provisional.readbackStatus` 값: 교체 전 실패 + 신원 확인 → 직접 재읽기 `MATCH/MISMATCH`(또는 읽기 실패 `UNAVAILABLE`), 신원 불확실 → `UNKNOWN`(observed null, identityVerified=false), 교체 성공 → `NOT_ATTEMPTED`(method `REPLACED_BY_FINAL_SNAPSHOT`).

### 2.2 소비자 판정기 `r17b_receipt_consumer.mjs` (신규)
`node r17b_receipt_consumer.mjs --receipt <receipt.json> --snapshot <fallback.json> [--expect-run-id <uuid>]` → 단일 JSON 판정, exit 0(accepted) / 3(not accepted) / 2(사용법).
판정: `CONFIRMED_FINAL_SNAPSHOT`(accepted=true, normalRecovery=true) · `CONTENT_OBSERVED_DURABILITY_UNCONFIRMED`(내용 일치, 디렉터리 fsync 미확인 → accepted=false) · `REJECTED`(사유 목록).
검사 항목: receipt 존재·파싱·스키마(v2) → 스냅샷 원시 바이트 재읽기·sha 계산 → 스냅샷 페이즈 FINAL_AFTER_DELIVERY·`finalizationSelfCertified!==true`·`fallbackFinalized` 부재·`finalizationReceiptPath` 결박 → runId 결박(receipt.runId = receipt.delivery.runId = snapshot.runId = snapshot.resultDelivery.runId, expect-run-id) → `finalize.replaced`·`disk.replacementObserved`·신원 2종 MATCHED·`disk.readbackStatus==="MATCH"`·`postReplaceReadbackVerified` → 지문 대조(`observedSha256` vs `intended.sha256` vs 지금 디스크 실제 sha, bytes) → `directoryFsyncAfterReplaceCompleted` 내구성.
사유 코드 예: `RECEIPT_MISSING`, `RECEIPT_SCHEMA_UNSUPPORTED`, `READBACK_STATUS_UNAVAILABLE|MISMATCH|NOT_ATTEMPTED|UNKNOWN`, `RECEIPT_OBSERVED_SHA_NULL`, `RECEIPT_OBSERVED_NOT_INTENDED`, `SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION`, `SNAPSHOT_CONTENT_NOT_INTENDED`, `SNAPSHOT_BYTES_NOT_INTENDED`, `RUN_ID_RECEIPT_DELIVERY_MISMATCH`, `RUN_ID_SNAPSHOT_MISMATCH`, `RUN_ID_SNAPSHOT_DELIVERY_MISMATCH`, `RUN_ID_EXPECTED_MISMATCH`, `PRE_REPLACE_TARGET_IDENTITY_NOT_MATCHED:<state>`, `REPLACEMENT_NOT_OBSERVED`, `DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED`.

---

## 3. 표적 시험 `RB-178~192` (실 PG18.7 55484 · R15-G v3 트리)

실행: `R17B_PHASE=post bash scripts/run_rb_r17b.sh post r17b` → **15/15 PASS** (`results/rb-r17b-post/r17b-rb.json`, guardSha256 `92a1ee18…`). 반복 `post-r2` **15/15**. pre 대조: `R17B_PHASE=pre R17B_GUARD=…/rollback_guard_r16b-1-baseline.mjs … run_rb_r17b.sh pre r17b` → **15/15** (`results/rb-r17b-pre/r17b-rb.json`, guardSha256 `f4e4863a…`; prePass 정의 = r16b-1 결함 재현 또는 신규 토큰·필드 미지원 정상 경로).

| ID | 반례(주입) | post `r17b-1` 실측 | pre `r16b-1` 대조 |
|---|---|---|---|
| RB-178 | 교체 성공·재읽기 실패 (`result-finalize-postreadback-eio`) | rc 2 · `finalize.replaced=true`·`postReplaceReadbackStatus=UNAVAILABLE`·`error=POST_REPLACE_READBACK_FAILED:EIO`·`errorStage=POST_REPLACE_READBACK` · `intended.sha256=파일 sha`(b395638e…) · `disk.replacementObserved=true`·`readbackStatus=UNAVAILABLE`·`readbackError=EIO`·**`observedSha256=null`**·`observedBytes=null` · 소비자 REJECTED(READBACK_STATUS_UNAVAILABLE·POST_REPLACE_READBACK_NOT_VERIFIED·RECEIPT_OBSERVED_SHA_NULL) | 토큰 미지원 → 정상 재읽기 경로: `snapshotNowOnDisk=FINAL_AFTER_DELIVERY`·`snapshotNowOnDiskSha256=파일 sha`·`postReplaceReadbackVerified=true`(예상값이 관측값 자리에 기록되는 결함 재현) |
| RB-179 | 교체 성공·내용 불일치 (`result-finalize-postreadback-mismatch`, 재읽기 바이트 1비트 변조) | `replaced=true`·`postReplaceReadbackStatus=MISMATCH`·`error=FALLBACK_POST_REPLACE_READBACK_MISMATCH` · `intended.sha256=파일 sha`(6381 B) vs `disk.observedSha256=c2ee8c22…`(≠intended≠파일) · `readbackStatus=MISMATCH`·`replacementObserved=true` · 소비자 REJECTED(READBACK_STATUS_MISMATCH·RECEIPT_OBSERVED_NOT_INTENDED·SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION) | 토큰 지원(재읽기 불일치)이나 `snapshotNowOnDiskSha256=파일 sha`(예상값)만 있고 실제 관측 지문 필드 없음 |
| RB-180 | 교체 전 원본 신원 불일치 (`result-finalize-prerename-target-changed`) | `replaced=false`·`error=FINALIZE_TARGET_CHANGED`·`errorStage=TARGET_IDENTITY_RECHECK_BEFORE_RENAME`·`renameAttempted=false`·`tempPathCleaned=true` · `initial=MATCHED`(ina 1060688), `preReplace=MISMATCHED`(observed ino 1060689=expected+1) · `disk.replacementObserved=false`·`readbackStatus=NOT_ATTEMPTED`·`observedSha256=null` · `provisional.expectedSha256=파일 sha`·**`readbackStatus=UNKNOWN`·`observedSha256=null`·`identityVerified=false`** · 잔여 temp 0 · 소비자 REJECTED(REPLACEMENT_NOT_OBSERVED·PRE_REPLACE_TARGET_IDENTITY_NOT_MATCHED:MISMATCHED·READBACK_STATUS_NOT_ATTEMPTED…) | 토큰 미지원 → 정상 교체: `replaced=true`·`snapshotNowOnDisk=FINAL_AFTER_DELIVERY`·`identityChecks` 없음 |
| RB-181 | 임시 파일 쓰기 실패 (`result-finalize-write-enospc`) | `error=ENOSPC`·`errorStage=TEMP_WRITE`·`replaced=false` · `initial=MATCHED`·**`preReplace=NOT_ATTEMPTED`**(checkedAt null) · `disk.readbackStatus=NOT_ATTEMPTED`·`observedSha256=null` · `provisional.readbackStatus=MATCH`·observed=expected=파일 sha(db5a517c…, 5965 B)·identityVerified=true · 소비자 REJECTED | `finalize.targetInodeRechecked=true`(단일 불리언 — 최초만 하고 최종 미시행인데 통과처럼 읽힘)·`identityChecks` 없음(결함 재현) |
| RB-182 | 최종 신원 재검사 실패 (`result-finalize-prerename-stat-fail`, stat EIO) | `replaced=false`·`error=FINALIZE_TARGET_STAT_FAILED:EIO`·`errorStage=TARGET_IDENTITY_RECHECK_BEFORE_RENAME` · `initial=MATCHED`·**`preReplace=UNAVAILABLE`**(error=EIO·observed=null) · `provisional.readbackStatus=UNKNOWN`·observed null·identityVerified=false · 소비자 REJECTED(PRE_REPLACE_TARGET_IDENTITY_NOT_MATCHED:UNAVAILABLE…) | 토큰 미지원 → 정상 교체(`replaced=true`) |
| RB-183 | 교체 후 디렉터리 fsync 실패 (`result-finalize-dirfsync-fail`) | `replaced=true`·`directorySyncedAfterReplace=false`·`directorySyncError=EIO`·`postReplaceReadbackStatus=MATCH`·`observedSha256=intended.sha256=파일 sha` · `durability{tempFileFsyncCompleted:true, directoryFsyncAfterReplaceCompleted:false, postReplaceReadbackCompleted:true, postReplaceReadbackStatus:MATCH, finalSnapshotDurability:NOT_CONFIRMED_DIRECTORY_FSYNC_FAILED_OR_SKIPPED, externalConsumerVerificationCompleted:false}` · 소비자 `CONTENT_OBSERVED_DURABILITY_UNCONFIRMED`(accepted=false, reasons=[DURABILITY_DIRECTORY_FSYNC_NOT_CONFIRMED]) | 토큰 지원·구 필드만: `durability`·`snapshotObservation` 없음 → 소비자 `RECEIPT_SCHEMA_UNSUPPORTED:v1` |
| RB-184 | 마감 정확히 동일 시각 (`delivery-clock-pin-at-deadline`, 예산 600ms, check rc0 경로) | **rc 7**(원래 0 → 전달 전면 실패)·**stdout 0 바이트** · 마커 `stdoutWriteStage=PRE_WRITE_ENTRY_BEFORE_DEADLINE_CHECK`·`delivered=false`·`deliveryElapsedMs=600`·`deliveryBudgetMs=600`·`deliveryDeadlineExceeded=true`·`deadlineStatus=EXCEEDED`·`deadlineBoundary=REACHED_AT_EQUALITY` · 경계 함수 원문 추출 평가: `deadlineReachedAt(1000,1000)=true`, `deadlineStatusFor(1000,1000)="EXCEEDED"` | 토큰 미지원 → 정상 check rc 0·stdout 4,889 B · 경계 함수 부재, 소스에 완료 `> RESULT_DELIVERY_TIMEOUT_MS ? "EXCEEDED"` 잔존(동일 시각 = WITHIN_BUDGET) |
| RB-185 | 최종화 100ms 초과 (`result-finalize-fsync-delay:150`, 예산 30000ms) | `finalizationElapsedMs=177`(>100) · 기능 계약 **충족**(replaced·MATCH·지문 일치·`total=completedAt−deliveryStartedAt`·WITHIN_BUDGET·`finalizationElapsedMs = total − deliveryElapsedMs`) · 성능 100ms **false**·200ms true · `deadlineExceededDuring=null` · 소비자 CONFIRMED_FINAL_SNAPSHOT | 토큰 지원(150ms 지연)이나 `finalizationObservation`·`snapshotObservation` 필드 없음 |
| RB-186 | 최종화 200ms 초과 (`result-finalize-fsync-delay:260`) | `finalizationElapsedMs=278`(>200) · 기능 계약 충족 · 100ms false·200ms false · **정상 소프트 마감 판정**: `deadlineStatus=WITHIN_BUDGET`·`deliveryDeadlineExceededAtCompletion=false`·`deadlineExceededDuring=null` · 소비자 CONFIRMED_FINAL_SNAPSHOT | 동일(구 필드만) |
| RB-187 | 최종화 마감 초과 (`result-finalize-fsync-delay:700`, 예산 600ms) | rc 2 · 스냅샷 PROVISIONAL_BEFORE_VERIFICATION · `replaced=false`·`deadlineExceededDuring=TEMP_FSYNC`·`error=DELIVERY_TIMEOUT`·`errorStage=TEMP_FSYNC`·`fileSynced=true`·`tempPathCleaned=true` · `completionObservation{deadlineStatus:EXCEEDED, deliveryDeadlineExceededAtCompletion:true, totalDeliveryElapsedMs:722}` · 스냅샷 내부 `deliveryElapsedMs=4 → WITHIN_BUDGET_AT_SNAPSHOT`(일관: 4<600) · `disk.replacementObserved=false`·`readbackStatus=NOT_ATTEMPTED`·`observedSha256=null` · `provisional.readbackStatus=MATCH`·observed=expected=파일 sha(5959 B) · 소비자 REJECTED(REPLACEMENT_NOT_OBSERVED·READBACK_STATUS_NOT_ATTEMPTED…) | 토큰 지원·구 필드만: `snapshotNowOnDisk=PROVISIONAL_BEFORE_VERIFICATION`·`completionObservation.deadlineStatus=EXCEEDED` |
| RB-188 | receipt 작성 실패 (`result-receipt-write-enospc`, stdout=/dev/full·stderr 수신) | rc 2 · 스냅샷 `FINAL_AFTER_DELIVERY`·`stateContractValid` 정상·`finalizationSelfCertified=false`·`fallbackFinalized` 없음·`finalizationPendingExternalConfirmation=true`·`completedAt=null`·`totalDeliveryElapsedMs=null` · **receipt 파일 없음**(부분 파일 제거)·마커 `receiptWritten=false`·`receiptError=ENOSPC`·`finalizeReplaced=true` · 소비자 REJECTED(`RECEIPT_MISSING`) | 토큰 지원(동일 경로) — receipt 없음·자기 인증 없음(적용 확인) |
| RB-189 | receipt ↔ 실제 스냅샷 불일치 → 소비자 거부 | (대조) 정상 receipt·스냅샷: 소비자 exit 0·`CONFIRMED_FINAL_SNAPSHOT` · (a) 스냅샷 바이트 사후 변조(끝에 공백 1B): REJECTED `SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION`·`SNAPSHOT_CONTENT_NOT_INTENDED`·`SNAPSHOT_BYTES_NOT_INTENDED` · (b) `disk.observedSha256="0"*64` 위조 receipt: REJECTED `RECEIPT_OBSERVED_NOT_INTENDED`·`SNAPSHOT_STALE_VS_RECEIPT_OBSERVATION` | 스키마 v1 → 소비자 `RECEIPT_SCHEMA_UNSUPPORTED` (예상·실제 분리 필드 부재) |
| RB-190 | 잘못된 실행 신원 결합 → 소비자 재대조 실패 | (대조) 같은 실행(runId A) 결합: exit 0·`CONFIRMED_FINAL_SNAPSHOT` · (a) receipt.runId 를 다른 실행 runId B 로: `RUN_ID_RECEIPT_DELIVERY_MISMATCH`·`RUN_ID_SNAPSHOT_MISMATCH`·`RUN_ID_SNAPSHOT_DELIVERY_MISMATCH` · (b) A 자리에 B 스냅샷 결합: `RUN_ID_SNAPSHOT_MISMATCH`·`RUN_ID_SNAPSHOT_DELIVERY_MISMATCH`·(+ STALE/NOT_INTENDED) · (c) `--expect-run-id` B 불일치: `RUN_ID_EXPECTED_MISMATCH` | 스키마 v1 → `RECEIPT_SCHEMA_UNSUPPORTED` |
| RB-191 | 실제 실행 시작·종료 시각 기록 순서 불변조건 | `results.startedAt=2027-01-01T02:52:23.324Z`(시험 시작, 첫 check 이전·모든 receipt `completedAt` 이전) · `finishedAt=02:52:26.777Z`·`elapsedMs=3435.134` · 선행 check 13건 `monotonic=true`(startedAt≤finishedAt·이전 check 종료 후 순차)·`startedBeforeAllReceipts=true`·`elapsedConsistent=true`·`endAfterLastCheck=true` · `results.timing.orderInvariant=true` · 역사 결함 확인: r16b-1 하네스 `startedAt 2026-12-31T16:08:47.862Z` > RB-175 `receiptCompletedAt 16:08:47.133Z` | (하네스 자체 검증 — post/pre 동일 PASS) |
| RB-192 | 최초 실패 및 재실행 → 양쪽 결과 보존 | 역사: `rb-r16b-post-attempt1/r16b-rb.json`(sha a217e068…) RB-175 `pass=false` — `total=378`, `snapshotElapsed=20`, **finalization 358>100**, `deadlineStatus=WITHIN_BUDGET`, `external=457` → 기능 계약 충족·성능만 미충족으로 재분류 / 재실행 `rb-r16b-post/r16b-rb.json`(sha de8204ad…) RB-175 `pass=true` 보존 · 이번 실행 최초 시도(runId d2742dab…): finalization 170ms·functional=true·performance=false·legacyCombinedPass=false / 재실행(runId cf33207d…): 19ms·functional=true·performance=true · `results/rb-r17b-post/rb-175-attempts.json` 에 양쪽 보존, `aggregate{historicalFirstAttemptPassed:false, historicalRetryPassed:true, liveFirstAttemptPassed:false, liveRetryPassed:true, functionalContractSatisfied:true, performanceThresholdSatisfied:{firstAttempt:false, retry:true}, retryReason}` | 역사 파일 동일 보존 확인 |

---

## 4. 기존 회귀 `RB-01~177` (실 PG18.7 55484 · `r17b-1` `92a1ee18…`)

| 하네스 | 범위 | 결과 | 태그/파일 |
|---|---|---:|---|
| `r16b_rb_verify_r17b_adapt` | RB-160~177 | **18/18** | `rb-r16b-post/r16b-rb.json` |
| `r15b_rb_verify_r17b_adapt` | RB-146~159 | **14/14** | `rb-r15b-post/r15b-rb.json` |
| `r14b_rb_verify_r15b_adapt` | RB-120~145 | **26/26** | `rb-r14b-post/r14b-rb.json` |
| `r13b_rb_verify_r17b_adapt` | RB-107~119 | **13/13** | `rb-r13b-post/r13b-rb.json` |
| `r12b_rb_verify` | RB-88~106 | **19/19** | `rb-r12b-post/r12b-rb.json` |
| `r11b_rb_verify` | RB-74~87 | **14/14** | `rb-r11b-post/r11b-rb.json` |
| `r10c_rb_verify` | RB-56~73 | **18/18** | `r10c-post/r10c-rb.json` |
| `r9c_rb_verify` | RB-35~55 | **21/21** | `r9c-post/r9c-rb.json` |
| `r8c_rb_verify_r17b_adapt` | RB-17~34 | **18/18** | `r8c-post/r8c-rb.json` |
| `r7c_rb_verify` | RB-01~16(+09b) | **17/17** | `r7c-post/r7c-rb-post.json` |
| **합계 RB-01~177** | | **178/178** | |
| `r17b_rb_verify` | RB-178~192 | **15/15** (post·post-r2·pre 대조) | `rb-r17b-post/`·`rb-r17b-post-r2/`·`rb-r17b-pre/` |
| **합계 RB-01~192** | | **193/193** | |

- 모든 실행 `portFree:true`·`postmasterPidExists:false`·`httpCalls:0`·`egressBlocked:0`. 결과 JSON `guardSha256` = `92a1ee18…`(r8c/r7c 구 하네스는 자체 필드 없음 — 실행 태그 로그·단일 경로 실행으로 확인).
- **하네스 적응(투명 공개)**:
  - `r16b_rb_verify_r17b_adapt.mjs` — ① EXT-R16-04 로 제거된 `snapshotNowOnDisk`·`snapshotNowOnDiskSha256`·`provisionalSnapshotSha256` 단언을 새 구조 동치 단언(`snapshotObservation.{disk,provisional,intended}`·`identityChecks`·`durability`)으로 바꿈(RB-168·169·170·171·172·174) ② EXT-R16-M04: RB-175(b) 기능 계약·성능 임계값 분리 기록 ③ EXT-R16-M03: `startedAt` 시작 시점·`finishedAt`/`elapsedMs` 추가. 원본 `r16b_rb_verify.mjs` 무수정 보존(사본 `r16b_rb_verify_orig.mjs`).
  - **원본 하네스 교차 확인**: 적응 전 `r16b_rb_verify.mjs` 를 r17b-1 에 그대로 실행하면 **12/18**, 정확히 `RB-168`·`RB-169`·`RB-170`·`RB-171`·`RB-172`·`RB-174` 6건만 실패(`results/rb-r16b-orig-on-r17b/`) — 차이가 의도한 receipt 스키마 변경(예상·관측 분리로 구 필드 제거)에만 국한됨을 보인다.
  - `r15b_rb_verify_r17b_adapt.mjs` — RB-152·RB-153 의 `snapshotNowOnDisk`·`snapshotNowOnDiskSha256` 단언 2곳만 새 구조 동치 단언으로 치환(r16b 적응본 원본 무수정 보존).
  - `r13b_rb_verify_r17b_adapt.mjs` — R16-B 적응본의 `TOOL_VERSION` 기대 분기에 `r17b-1` 추가(1곳 치환).
  - `r8c_rb_verify_r17b_adapt.mjs` — BASE/port/role 상수만 치환(`d03_r17b/55484/r17b_test`).
  - `r14b`·`r12b` — 환경변수(`R14B_EXPECT_TOOL_VERSION=r17b-1`, `R12B_EXPECT_TOOL_VERSION=r17b-1`)로만 동작하는 원본 그대로, `r7c`·`r9c`·`r10c`·`r11b` — 원본 그대로 실행.

---

## 5. 변이 시험 (`MUT-R17B-01~17` 가드 + `MUT-R17B-C01~03` 소비자)

r17b-1 사본(또는 소비자 사본)에 변이를 주입해 `r17b_rb_verify`(RB-178~192) 로 검출. 원본은 수정하지 않았고 전후 sha 동일(guard `92a1ee18…` `restoredIdentical:true`, consumer `14ba3a3e…` `consumerRestoredIdentical:true`). 상세 `results/mutations-r17b/<ID>.json`·`summary.json`, 로그 `logs/mut-<ID>.log`.

| ID | 대상 | 변이 | 결과 | 검출 시험 |
|---|---|---|---|---|
| MUT-R17B-01 | guard | 재읽기 실패(UNAVAILABLE)에도 observedSha256 을 예상값으로 채움 | KILLED | RB-178 |
| MUT-R17B-02 | guard | 교체 후 재읽기 불일치를 MATCH 로 기록 | KILLED | RB-179 |
| MUT-R17B-03 | guard | 교체 직전 신원 불일치를 관측했는데도 MATCHED 로 기록하고 교체 진행 | KILLED | RB-180 |
| MUT-R17B-04 | guard | 신원 불확실(UNKNOWN) 시 기존 스냅샷 보존을 MATCH 로 확정 | KILLED | RB-180·182 |
| MUT-R17B-05 | guard | 최종 신원 재검사 실패(EIO)를 MATCHED 로 기록 | KILLED | RB-182 |
| MUT-R17B-06 | guard | 최초·최종 신원 검사 단일화(교체 직전 상태가 최초 상태를 덮음) | KILLED | RB-180·182 |
| MUT-R17B-07 | guard | 교체 직전 신원 검사 미시행을 MATCHED 기본값으로 선기록 | KILLED | RB-181 |
| MUT-R17B-08 | guard | 디렉터리 fsync 실패를 내구성 확인됨(true)으로 기록 | KILLED | RB-183 |
| MUT-R17B-09 | guard | 마감 경계 비교를 `>` 로(동일 시각 미도달 처리) | KILLED | RB-184 |
| MUT-R17B-10 | guard | 완료 상태만 `>` 비교로(단계 `>=` 와 경계 불일치 재도입) | KILLED | RB-184 |
| MUT-R17B-11 | guard | 최종화 소요시간을 99ms 로 축소 보고(성능 임계값 세탁) | KILLED | RB-185·186·192 |
| MUT-R17B-12 | guard | 완료 마감 상태를 WITHIN_BUDGET 고정(초과 관측과 상태 불일치) | KILLED | RB-184·187 |
| MUT-R17B-13 | guard | 최종 스냅샷에 자기 인증(`finalizationSelfCertified:true`) 선기록 | KILLED | RB-183·185·186·188·189·190 |
| MUT-R17B-14 | guard | 마감 도달(동일 시각)에서도 stdout 쓰기 진입 허용 | KILLED | RB-184 |
| MUT-R17B-15 | guard | receipt 쓰기 실패 시 부분 파일 제거 생략 | KILLED | RB-188 |
| MUT-R17B-16 | guard | receipt runId 를 실행 ID 와 무관한 새 UUID 로(스냅샷·delivery 결박 깨짐) | KILLED | RB-183·185·186·189·190 |
| MUT-R17B-17 | guard | 교체 실패에도 `replacementObserved=true` 선기록 | KILLED | RB-180·181·182·187 |
| MUT-R17B-C01 | consumer | `readbackStatus != MATCH` 거부 사유 제거 | KILLED | RB-178·179·180·187 |
| MUT-R17B-C02 | consumer | 스냅샷 runId 결박 대조 제거 | KILLED | RB-190 |
| MUT-R17B-C03 | consumer | 디렉터리 fsync 미확인(내구성) 거부 제거 | KILLED | RB-183 |

**생존 변이 없음(20/20 KILLED, 동등 변이 생존 0).** 20개 변이 모두 "기능/계약을 실제로 바꾸는 비동등 변이"로 선정했다 — 정상 경로 출력을 바꾸지 않는 순수 주석·표기 변이는 넣지 않았다.

---

## 6. `IS TRUE` CHECK · 경계 · 정리

### 6.1 IS TRUE CHECK 10/10
`python3 scripts/r10c_check_truth.py` → `results/ext-r7-15-check-truth.json`: PostgreSQL 18.7 (18.7-1.pgdg13+5), `newAllMatch:true`(10/10) · `oldAllMatch:false`(9/10, 레거시 `operation=NULL, restoreOf=7` 1건 불일치 유지) · `null7OldAllowed:true`·`null7NewAllowed:false` · `restoreSelfOldAllowed:false`·`restoreSelfNewAllowed:false` · `tablesAfterReset:45` · `leftoverScratchTables:[]`.

### 6.2 경계
- `/workspace/dart`: HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · `git status --porcelain` = `?? BLOCKED.md`, `?? reports/` (기존 그대로) — 무변경.
- `rhk103/dart`·IAAS·기존 `R16-*` 산출물: 읽기만 함, 무수정. GitHub push 없음. 산출물은 신규 `/workspace/downloads/d03-p2r17-b-guard-receipt-identity-20270101/`.
- PG 55484: 모든 실행 후 `pg_ctl fast stop` rc 0, `postmaster.pid` 없음, postgres 프로세스 0(전 `/proc/*/comm` 스캔), 55484 리스너 없음(SO_REUSEADDR bind OK = FREE). 격리 트리 `/workspace/.tmp/d03_r17b`(dart·node_modules·pgsetup·pgdata·스크립트·중간결과) 삭제 완료. 결과 JSON 의 로그 경로(`/workspace/.tmp/d03_r17b/...`)는 삭제된 실행 당시 경로다.
- 민감정보 스캔: `results/pii-secret-scan-r17b.json` — `PASS_0_HITS`(실 민감정보 0건). 오탐 분류: email 1 = 시험 더미 주소 `d03-r17b@example.invalid`(make_tree_r17b.sh) / rrn 0 / korean_phone 0 / account 패턴 = 전부 runId UUID 내부 숫자열·시험용 식별자 / secret_token = DSN 자리표시 문자열(`postgres://{ROLE}:{pw}@`·`postgres://r13b_test:x@` — 실제 비밀번호 0) / 공인 IPv4 0 / hidden·zip·symlink·.github 0 / IAAS 경로 0.

---

## 7. 투명 고지 (검증 조건의 한계·재현성)

1. **격리 트리 위치**: `/tmp` 가 128MB tmpfs 라 node_modules 포함 트리를 담을 수 없어 이전 라운드와 동일하게 `/workspace/.tmp/d03_r17b/dart` 에 R15-G v3 트리(HEAD+`cumulative-r15-from-head.patch`, tree `47270803…`)를 복원해 실행하고 완료 후 삭제했다. 제품 코드 diff 0 — api dist 는 같은 소스에서 `node ./build.mjs` 재빌드(194파일), 빌드 스탬프만 다르다(`version=20270101-1148 commit=96dd370`).
2. **receipt 스키마 변경은 의도한 계약 변경(breaking)**: `snapshotNowOnDisk`·`snapshotNowOnDiskSha256`·`provisionalSnapshotSha256`·`finalize.targetInodeRechecked` 가 제거됐으므로 구 소비자는 v2 receipt 의 새 필드를 읽어야 한다. 기존 하네스의 그 필드 단언만 적응했고(§4) 원본 하네스 교차 실행으로 실패가 정확히 그 6건에 국한됨을 보였다.
3. **시험 전용 주입·고정 시계**: r17b-1 은 `ROLLBACK_GUARD_TEST_FAULT` 토큰 5종을 추가했다(`result-finalize-postreadback-eio`, `result-finalize-initial-target-changed`, `result-finalize-prerename-target-changed`, `result-finalize-prerename-stat-fail`, `delivery-clock-pin-at-deadline`). 정상 실행(빈 값)에서는 완전히 동일하게 동작한다. `delivery-clock-pin-at-deadline` 는 전달 시작 직후 시계를 마감 시각으로 고정해 "경계 정확히 동일 시각"을 결정적으로 재현한다(정상 실행에서 `testClockPinnedAtMs` 는 항상 null → `nowMs() === Date.now()`). `result-finalize-postreadback-mismatch` 는 기존 토큰의 의미를 "예상과 다른 바이트를 실제로 읽은 것처럼 1비트 변조 버퍼를 관측값으로 남김"으로 구체화했다(예상값으로 관측값을 채우지 않기 위해).
4. **pre 대조의 성격**: r16b-1 은 신규 토큰 대부분을 모르므로 RB-180~186 의 pre 는 "토큰 미지원 → 정상 경로"를 기록하고, RB-178·179·181 은 구 receipt 필드(`snapshotNowOnDiskSha256`=예상값, `targetInodeRechecked=true`)로 결함을, RB-183·189·190 은 소비자 `RECEIPT_SCHEMA_UNSUPPORTED` 로 구 스키마 한계를 기록한다. RB-191(하네스 자체 검증)은 post/pre 공통으로 PASS 한다.
5. **RB-184 경계 계약의 선택**: 경계 동일 시각을 `REACHED`(→ 진입 금지, 완료 상태 `EXCEEDED`)로 통일했다. 감사는 "의도된 계약인지 명시"와 "결정적 시험"을 요구했으므로, 반대 선택(WITHIN_BUDGET) 대신 "도달=초과"로 일관되게 정의하고 `DEADLINE_BOUNDARY_CONTRACT` 로 가드·스냅샷·receipt·마커에 명시했다. 하드 마감은 여전히 주장하지 않는다(`hardDeadlineGuaranteed:false`, 협력적 소프트 마감).
6. **RB-185/186 성능 임계값**: 100ms·200ms 는 하네스(시험) 쪽 분류 기준이며 가드의 업무 계약이 아니다. 가드는 `finalizationElapsedMs` 실측값만 제공하고, 시험은 기능 계약과 성능 임계값을 각각 별도 boolean 으로 기록한다. 측정값은 실행 환경에 따라 달라질 수 있다(이번 실행 177ms/278ms — 주입 지연 150/260ms 포함).
7. **RB-192 최초 실패 보존**: 역사 R16-G 최초 시도 파일(`/workspace/downloads/d03-p2r16-g-final-integrated-20270101/results/rb-r16b-post-attempt1/r16b-rb.json`, sha a217e068…)과 재실행 파일(`…/rb-r16b-post/r16b-rb.json`, sha de8204ad…)은 읽기만 했고 해시를 기록했다. 이번 실행에서도 최초 시도 결과를 지우지 않고 재실행과 함께 `rb-175-attempts.json` 에 남겼다.
8. **r8c/r7c 결과 JSON** 은 구 하네스라 `guardSha256` 필드가 없고, 실행 로그(`logs/r8c-post.log`·`logs/r7c-post.log`)와 단일 경로 실행으로 확인했다.
9. **소비자 판정기 성격**: `r17b_receipt_consumer.mjs` 는 운영 도구에 동봉된 독립 소비자 판정기다(생산자 아님). `durability.directoryFsyncAfterReplaceCompleted=false` 는 내용 일치라도 `CONTENT_OBSERVED_DURABILITY_UNCONFIRMED`(accepted=false)로 정상 복구 완료 승격을 막는다. `operationalCutoverReady:false` — r17b-1 은 운영 전환·배포·제품 채택 승인이 아니다.

---

## 8. 산출물 (`/workspace/downloads/d03-p2r17-b-guard-receipt-identity-20270101/`)

- `scripts/rollback_guard.mjs` — **`r17b-1`** sha256 `92a1ee18cd1e3b1436aecfb14017746249c279cd06ecd1ca3a107155be4e8015` (3,816줄 · 251,736 B)
- `scripts/rollback_guard_r16b-1-baseline.mjs` — 기준선 `f4e4863a…` (비교·패치 원본)
- `r17b-from-r16b.patch` — 717줄 · `080a055c…` (`+313/-72`, `git apply -p1` → sha `92a1ee18…`)
- `scripts/r17b_rb_verify.mjs` — RB-178~192 하네스(15건, post/pre) · `scripts/r17b_receipt_consumer.mjs` — 최종화 receipt 소비자 판정기
- `scripts/r16b_rb_verify_r17b_adapt.mjs` · `scripts/r15b_rb_verify_r17b_adapt.mjs` · `scripts/r13b_rb_verify_r17b_adapt.mjs` · `scripts/r8c_rb_verify_r17b_adapt.mjs` · `scripts/r16b_rb_verify_orig.mjs`(원본 사본) · `scripts/r14b_rb_verify_r15b_adapt.mjs`·`r12b`·`r11b`·`r10c`·`r9c`·`r7c_rb_verify.mjs`(원본 사본) · `scripts/r11b_iso_runner.py`·`r11b_iso_pg.py`·`setup_pg.py`·`r10c_check_truth.py`·`r1g_egress_guard.mjs`·`r12b_postcommit_throw_preload.mjs`·`r15b_contract_probe.mjs`·`r16b_state_contract_probe.mjs` · `scripts/run_r17b_mutations.py` · `scripts/run_rb_r17b.sh` · `scripts/make_tree_r17b.sh`
- `results/`: `rb-r17b-post/`(15/15) · `rb-r17b-post-r2/`(15/15 반복) · `rb-r17b-pre/`(15/15, r16b-1 대조) · `rb-r16b-post/`(18/18) · `rb-r15b-post/`(14/14) · `rb-r14b-post/`(26/26) · `rb-r13b-post/`(13/13) · `rb-r12b-post/`(19/19) · `rb-r11b-post/`(14/14) · `r10c-post/`(18/18) · `r9c-post/`(21/21) · `r8c-post/`(18/18) · `r7c-post/`(17/17) · `rb-r16b-orig-on-r17b/`(원본 하네스×r17b-1 12/18, 계약 변경 6건) · `mutations-r17b/`(20) · `ext-r7-15-check-truth.json` · `pii-secret-scan-r17b.json` · 각 태그의 `rb-175-attempts.json`(r17b post/post-r2/pre) · `logs/`
- `REPORT.md`(이 파일) · `SHA256SUMS.txt` — 자기 자신 제외 전 파일, `sha256sum -c` OK
- `operationalCutoverReady:false` — r17b-1 은 운영 전환·배포·제품 채택 승인이 아니다.
