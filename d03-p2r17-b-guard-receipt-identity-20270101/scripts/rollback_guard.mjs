#!/usr/bin/env node
/**
 * D-03 P2-R6-C → P2-R7-C → P2-R8-C → P2-R9-C → P2-R10-C → P2-R11-B → P2-R12-B → P2-R13-B → P2-R14-B → P2-R15-B → P2-R16-B — 정정 이력 봉투 v2/v3 롤백 안전 가드 (무DDL 다운그레이드 도구).
 *
 * R17-B (v8.47 EXT-R16-04·05·M03·M04) 교정:
 *   · EXT-R16-04: receipt 의 스냅샷 기록에서 "예상값(intended)"과 "실제 디스크 관측값(disk)"을 분리한다. 준비한 최종 문자열의 지문을
 *     디스크 관측값처럼 기록하던 snapshotNowOnDisk·snapshotNowOnDiskSha256·provisionalSnapshotSha256 을 제거하고,
 *     snapshotObservation { intended:{phase,sha256,bytes}, disk:{replacementObserved, observedSha256, observedBytes, readbackStatus,
 *     readbackError, observationMethod}, provisional:{expectedSha256, observedSha256, observedBytes, readbackStatus, identityVerified,
 *     observationMethod, error}, selfCertified:false, externalVerificationRequired:true } 로 기록한다.
 *     readbackStatus = MATCH | MISMATCH | UNAVAILABLE | NOT_ATTEMPTED | UNKNOWN. 재읽기 실패(UNAVAILABLE)면 observedSha256 은 null 이며
 *     예상값으로 채우지 않는다. 재읽기 지문은 텍스트로 변환했다 다시 해싱하지 않고 실제 읽은 원시 바이트로 계산한다. 교체 전 실패 시
 *     1단계 스냅샷은 대상 신원이 확인된 경우에만 직접 재읽기로 별도 판정(provisional)하고, 신원이 MISMATCHED/UNAVAILABLE 이면
 *     observedSha256=null·readbackStatus=UNKNOWN — 기존 스냅샷 보존을 확정하지 않는다.
 *   · EXT-R16-05: 최초 대상 신원 검사와 교체 직전 마지막 대상 신원 검사를 identityChecks.initialTargetIdentity ·
 *     identityChecks.preReplaceTargetIdentity (NOT_ATTEMPTED|MATCHED|MISMATCHED|UNAVAILABLE) 로 분리한다(단일 불리언
 *     targetInodeRechecked 제거 — 임시 파일 쓰기 실패 시에도 true 로 남아 마지막 검사 통과로 오인됐다). 내구성 단계
 *     (tempFileFsyncCompleted · directoryFsyncAfterReplaceCompleted · postReplaceReadbackCompleted)와 외부 소비자 검증 완료 여부
 *     (externalConsumerVerificationCompleted — 생산자는 주장하지 않는다)를 분리한다. 마감 경계는 >= 하나로 통일한다:
 *     deadlineReachedAt(now, deadline) = now >= deadline (경계 정확히 동일 시각 = 도달 → 새 단계 진입 금지, 완료 상태도 EXCEEDED).
 *     이전 구현은 단계 검사 >= 와 완료 상태 > 가 달라 정확히 같은 시각에 "진입 금지 + WITHIN_BUDGET" 이 공존했다.
 *   · EXT-R16-M03·M04: 시험 하네스(r17b_rb_verify.mjs)의 startedAt 을 시험 시작 시점에 기록하고 finishedAt·elapsedMs 를 끝에 기록한다.
 *     RB-175 의 기능 계약과 100ms 최종화 성능 임계값을 분리 기록하며 최초 실패 이력은 삭제하지 않는다(RB-192).
 *
 * R16-B (v8.46 EXT-R15-06·07·08) 교정:
 *   · EXT-R15-06: 손상·잘못된 타입·빈 문자열·공백·누락된 commitOutcome 을 NOT_STARTED 사실로 환원하지 않는다 —
 *     null/undefined/""/" "/0/false/[]/{}·키 누락은 `commitOutcome:invalid:<형>` 위반으로 기록하고 commitOutcome 은
 *     COMMIT_OUTCOME_UNKNOWN(관측 원값은 commitOutcomeObserved)·databaseChanged=null·databaseOperationSucceeded=null·
 *     commitConfirmed=null 로 보수 처리하며, 행동 권한 전부 false·재대조/개입 요구 true·정상 종료(rc 0) 금지를 강제한다.
 *     "작업 미시작"은 호출자가 명시적 NOT_STARTED 로만 주장할 수 있고 값의 누락으로 추정하지 않는다. 미등록 문자열
 *     (commitOutcome:unregistered:<값>)은 R15-B 대로 원값을 보존하고 불명확 상태로 처리한다.
 *   · EXT-R15-07: fallback 결과 최종 갱신을 비원자적 제자리 덮어쓰기에서 원자적 교체로 바꾼다 — 같은 디렉터리의 임시
 *     파일(O_CREAT|O_EXCL)에 전체 내용 기록 → 방어적 ftruncate → 파일 fsync → 임시 파일 재읽기 대조 → 대상 inode 재확인 →
 *     rename(2) 원자 교체 → 교체 후 디렉터리 fsync → 교체 후 재읽기. rename 전 어느 단계에서 실패하든 임시 파일만
 *     제거하고 1단계 PENDING 스냅샷을 그대로 보존한다(이전 증거 또는 새 증거 중 최소 하나는 항상 온전한 JSON).
 *     최종 스냅샷 안의 `fallbackFinalized:true` 선기록을 제거한다 — 최종화 성공·교체·교체 후 내구성은 스냅샷 자신이
 *     아니라 교체 뒤 별도 receipt 파일(`<fallback>.<runId>.receipt.json`)과 stderr 마커에 사후 관찰값으로만 기록한다.
 *     durable 은 durableScope="PROVISIONAL_SNAPSHOT_AFTER_STAGE1_WRITE" 로 범위를 명시하고, 최종 스냅샷의 외부 확인
 *     항목은 receipt 의 directorySyncedAfterReplace·postReplaceReadbackVerified 에 분리한다.
 *   · EXT-R15-08: writeAllSyncFd 가 마지막 바이트를 쓰는 쓰기 자체가 마감 이후에 완료된 경우도 검사한다(마감 전 쓰기 시작·
 *     마감 전 쓰기 완료·마감 전 검증 완료를 구분하고, 완료 초과는 DELIVERY_TIMEOUT + completionObserved 로 관찰). stdout
 *     1차 JSON 의 deliveryElapsedMs=0·deliveryDeadlineExceeded=false 선기록을 제거한다 — snapshotAt·elapsedUntilSnapshotMs 는
 *     실측값으로 기록하고 completedAt·totalDeliveryElapsedMs·deadlineStatus 는 null/UNKNOWN_AT_STDOUT_SNAPSHOT 으로 둔다.
 *     완료 관측(completedAt·totalDeliveryElapsedMs·deadlineStatus)은 최종화 뒤 receipt 와 stderr 마커에만 사후 기록한다.
 *     전달 마감은 협력적 소프트 마감이다 — 마감 뒤에는 새 전달 I/O 단계(재시도·fallback 쓰기·최종화·rename)에 진입하지 않고,
 *     이미 시작한 동기 I/O 호출의 완료를 관찰한 뒤 초과를 보고한다. 동기 I/O 호출 자체를 중단할 수는 없으므로 하드 마감은
 *     외부 감시자의 몫이며 이 가드는 하드 마감을 주장하지 않는다. 초과 관찰 보고(마커·receipt)만 ROLLBACK_GUARD_RESULT_REPORT_GRACE_MS
 *     (기본 1000ms) 안에서 1회 시도한다.
 *
 * R15-B (v8.45 EXT-R14-06·07·08·09) 교정:
 *   · EXT-R14-06: 손상된 v3 RESTORE 출처 입증에서 대상 행(restoreOfCorrectionId)의 신원을 엄격히 요구한다.
 *     대상 접수번호가 없으면 RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT(unproven), 대상 공시 ID 형상이 유효한 양의
 *     안전 정수가 아니면 RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID(unproven) 로 입증 불가 강제 격리한다(기존에는
 *     값이 없으면 불일치 검사를 건너뛰어 proven 이 될 수 있었다). 또 대상 행 자신의 v3 원천 귀속을 검증한다 — 대상
 *     봉투의 originReceiptNo/originDisclosureId 가 대상 행의 공시와 다르면 RESTORE_TARGET_ATTRIBUTION_SCOPE_MISMATCH,
 *     originCorrectionId 가 대상 행 id 와 다르면 RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH(동일 공시 내 상충 복원 계보)
 *     로 차단한다. 같은 규칙을 정상(direct) RESTORE 경로(rollbackTrustIssue)에도 적용한다.
 *   · EXT-R14-07: applyStateContract 가 commitOutcome 을 닫힌 허용목록(COMMITTED·COMMITTED_RECHECK_FAILED·
 *     COMMIT_OUTCOME_UNKNOWN·ROLLED_BACK·NOT_STARTED)으로만 인정한다. 미등록 문자열은 계약 위반(stateContractValid=false·
 *     rc 0 금지)이며 NOT_STARTED 로 자동 해석하지 않는다. 상태 계약 위반 시 행동 권한(legacyCodeStartAllowed·
 *     operationalCutoverPrerequisitesMet·rollbackAllowed)을 모두 false 로 강하한다. 파생 재대조/개입 요구가 true 인데
 *     legacyCodeStartAllowed=true 인 조합(재대조 필요와 자동 기동 허용 동시 존재)을 최종 불변식으로 차단한다.
 *   · EXT-R14-08: fallback 결과 JSON 은 작성 시점에 아직 관찰하지 않은 사실을 선기록하지 않는다 — 1단계(임시
 *     스냅샷)는 stderrWritten=null·stderrDelivery="PENDING"·fallbackWritten=null·delivered=null·durable=null 로 쓰고,
 *     fallback 쓰기·파일 fsync·부모 디렉터리 fsync·재읽기와 stderr 시도가 끝난 뒤 실제 관찰값으로 같은 파일을
 *     갱신(2단계)한다. 내구성 계약을 contentWritten·fileSynced·directorySynced·readbackVerified·delivered·durable·
 *     stderrDelivery 로 분리하며 durable 은 네 조건 전부 충족 시에만 true 다(부모 디렉터리 fsync 실패 시 false).
 *   · EXT-R14-09: 결과 전달 전체가 하나의 벽시계 예산(ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS, 기본 30초)을
 *     공유한다 — stdout·fallback·stderr·fallback 갱신·마커가 모두 같은 절대 마감시각을 쓰고, 채널별 하위 마감은 그
 *     예산 안에서 분배한다. 부분 쓰기가 성공한 뒤에도 경과시간을 검사한다. resultDelivery 에 deliveryBudgetMs·
 *     deliveryElapsedMs·stdoutDeadlineMs 등 전체 처리시간을 기록한다. rc 7 은 DB 무변경이 아니다 — 자동 재시도 금지,
 *     백업/완료 기록(commit record)의 runId 로 DB 변경·운영 증거를 재대조한다.
 *
 * R14-B (v8.44 EXT-R13-05·06·07·08·09) 교정:
 *   · EXT-R13-05 (BLOCKER): 형상(shape)과 원천 귀속(provenance)을 상호 배타적 단일 분류가 아니라 두 축으로 분리한다.
 *     제품 분류기가 비신뢰(malformed/unsupported)로 판정한 행도 원시 봉투의 v3 출처(originReceiptNo·originDisclosureId·
 *     originCorrectionId)와 RESTORE 계보를 씰(integrity)과 독립으로 재판정한다. 형상 손상 + 출처 독립 입증(v3 출처가
 *     이 행과 일치하고 계보가 확인됨)만 기존 호환 예외(--allow-untrusted + 대체 초안)를 유지한다. 형상 손상 + 출처
 *     충돌/미입증(출처 필드 부재·형상 오류, OPERATION_TARGET_LINK_MISMATCH, 미지원 버전, v2 출처 미결박)은 단일 행에서
 *     두 문제가 겹쳐도 강제 격리(issueClass=provenance·fallbackDraft 미보존·exemptibleWithAllowUntrusted=false·
 *     --allow-untrusted 로도 해제 불가)한다. check 응답 nonLegacyRows 와 blocking[] 에 shapeIssue·provenanceStatus·
 *     provenanceIssue 를 함께 보고한다.
 *   · EXT-R13-06: downgrade·restore 의 트랜잭션 내부 변경 후 재조회에서 제품 R13-A 와 대칭으로 물리 행 신원을 재대조한다 —
 *     rowIdentityMatches(row, dbRow) + 전체 행 신원 집합 지문(identitySetFingerprint) + 처리 행 수를 함께 비교하고,
 *     불일치 시 같은 트랜잭션에서 전체 원복한다(POST_UPDATE_IDENTITY_MISMATCH / POST_RESTORE_IDENTITY_MISMATCH).
 *   · EXT-R13-07: applyStateContract 를 모든 출력의 공통 불변식 경계로 강제한다 — commitOutcome 과 모순되는
 *     기존 boolean(databaseReconciliationRequired·evidenceRepairRequired·operatorInterventionRequired·reconciliationRequired),
 *     COMMIT 불명확·확정·거부 별 databaseChanged/databaseOperationSucceeded, 재확인 실패에서의 전체 성공 주장,
 *     정상 종료(rc 0)의 미해결 재대조 상태를 모두 위반으로 기록하고 fail-closed(operationSucceeded=false·자동 기동 불허·
 *     재대조 요구)로 강하한다. 상태 계약이 잘못되면 out() 은 rc 0 을 유지하지 않는다.
 *   · EXT-R13-08: 정상 무변경(no-op)·조회 작업의 DB 성공 의미 혼재를 분리한다 — 기존 호환 필드는 유지하되
 *     writeRequired(쓰기 필요 여부) · commitConfirmed(COMMIT 확정 여부, null=해당 없음/불명확)를 모든 결과에 추가한다.
 *   · EXT-R13-09: 결과 JSON 전달을 별도 축(resultDelivery)으로 관리한다 — stdout 장애 시 stderr + 전용 fallback 경로에
 *     보존하되 fallback 은 O_CREAT|O_EXCL 신규 생성(기존 파일 덮어쓰기 금지·이전 실행 결과 오인 방지), 백업·완료 기록
 *     경로와의 충돌 금지, 쓰기 후 fsync·재읽기 검증, 실행 ID(runId) 대응을 기록한다. 출력 대기는 벽시계 마감시간
 *     (ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS, 기본 30초)으로 제한하고, 모든 전달 수단이 실패하면 rc 0 을 유지하지
 *     않고 rc 7(RESULT_DELIVERY_FAILED)로 종료한다(이미 비정상 rc 5·6 은 COMMIT 사실을 담으므로 유지).
 *
 * R13-B (v8.43 EXT-R12-01·02·04·05·06·M04) 교정:
 *   · EXT-R12-01 (BLOCKER): 시작 계약 검사(validateRollbackModule) — 제품 모듈의 필수 인터페이스
 *     classifyCorrectionHistoryRowForRollback·summarizeCorrectionHistoryRollback·decodeCorrectionHistoryRecord 가
 *     함수로 존재하지 않으면 신뢰 검사를 생략(통과)하지 않고 DB 연결·실행 전에 fail-closed 중단한다
 *     (code=ENV_CONTRACT_MISSING·missingExports·rc 1·DB 무변경·상태 계약 JSON). 내부 rollbackTrustIssue 도
 *     해독 함수가 없으면 null(오류 없음)이 아니라 ENV_CONTRACT_MISSING 차단을 반환한다.
 *   · EXT-R12-02 (BLOCKER 위험): v3 원천 귀속 충돌(ORIGIN_ROW_ID_MISMATCH·ORIGIN_PROVENANCE_ABSENT/MISMATCH·
 *     RESTORE_TARGET_MISSING/FOREIGN_SCOPE/UNVERIFIED·RESTORE_SOURCE_ATTRIBUTION_MISMATCH·ENVELOPE_DECODE_FAILED)은
 *     강제 격리(issueClass=provenance)로 분류해 대체 초안(fallbackDraft)을 보존하지 않고, 일반 호환 예외
 *     --allow-untrusted 로도 해제할 수 없다(rc 3·blocked·code=UNTRUSTED_PROVENANCE_QUARANTINED). 형상 손상 봉투
 *     (issueClass=shape·fallbackDraft 보유)만 --allow-untrusted 로 대체 초안 강제 다운그레이드가 가능하다.
 *   · EXT-R12-04: 확정 COMMIT 뒤 상태 필드 의미를 downgrade·restore 경로에서 통일한다 —
 *     databaseOperationSucceeded = 서버가 DB COMMIT 을 확정했는가(COMMITTED_RECHECK_FAILED 에서도 true),
 *     externalRecheckVerified = 별도 연결 재확인 성공 여부, operationSucceeded/restoreSucceeded = 전체 성공 조건
 *     (재확인 + 운영 증거 완성) 충족 여부. 서버 확정 거부는 false, COMMIT 결과 불명확은 null.
 *   · EXT-R12-05: rc 6(운영 증거 미완성·COMMIT 후 예외)을 포함해 자동 재실행·기동 불허 상태의 재대조 요구 필드를
 *     전 분기 통일한다 — reconciliationRequired = databaseReconciliationRequired || evidenceRepairRequired,
 *     operatorInterventionRequired(rc 6·rc 5·COMMIT 후 예외에서 항상 true).
 *   · EXT-R12-06: 결과 JSON 은 동기 writeSync 로 전체 바이트를 기록한 뒤에만 종료한다(process.exit 절단 방지).
 *     출력 채널 장애 시 같은 JSON 을 stderr 와 ROLLBACK_GUARD_RESULT_FALLBACK 경로에 보존한다. 모듈 import·
 *     pg 로드·DB 연결·계약 검사 등 초기 예외도 10개 상태 키를 갖춘 JSON 으로 보고한다(rc 1).
 *     상태 필드는 Boolean() 강제 변환 대신 정확한 타입 검사(3값 true/false/null·boolean)를 한다.
 *   · EXT-R12-M04: 종료코드 설명의 rc 6 의미를 갱신한다 — rc 6 은 "외부 재확인 성공"을 뜻하지 않는다.
 *
 * R12-B (v8.42 EXT-R11-03·EXT-R11-08·EXT-R11-09) 교정:
 *   · EXT-R11-03: 최종 R11-G v3 후보 트리의 정정 이력 봉투(originReceiptNo·originDisclosureId·originCorrectionId)를
 *     신뢰 판정에 반영한다 — v3 봉투의 개별 이력 행 id(originCorrectionId)가 실제 행 id 와 다르거나 공시 출처
 *     (originReceiptNo·originDisclosureId)가 행의 접수번호·공시 id 와 다르면 classify 결과(direct)를 그대로 믿지 않고
 *     block_untrusted(ORIGIN_ROW_ID_MISMATCH·ORIGIN_PROVENANCE_MISMATCH 등)로 차단한다. v3 RESTORE 계보(대상 행
 *     부재·타 공시·비신뢰 대상·원천 불일치)도 같은 신뢰 판정에 포함한다. v2 봉투·레거시 계약은 그대로 유지한다.
 *   · EXT-R11-08: 트랜잭션 사실(transactionFact: NOT_STARTED→IN_TRANSACTION→COMMIT_ATTEMPTED→COMMITTED_CONFIRMED|
 *     ROLLBACK_CONFIRMED|OUTCOME_UNKNOWN)을 추적한다. COMMIT 응답을 정상 수신(COMMITTED_CONFIRMED)한 뒤 예상하지 못한
 *     예외가 발생해도 ROLLED_BACK 으로 되돌리지 않는다 — commitOutcome=COMMITTED·databaseChanged=true·
 *     databaseOperationSucceeded=true·operationalEvidenceComplete=false·legacyCodeStartAllowed=false·
 *     reconciliationRequired=true·rc 6(POST_COMMIT_PROCESSING_FAILED). COMMIT_ATTEMPTED/OUTCOME_UNKNOWN 은 rc 5
 *     COMMIT_OUTCOME_UNKNOWN(databaseChanged=null)을 유지한다.
 *   · EXT-R11-09: 모든 종료 분기(비변경·검증 실패·예외 분기 포함)에 상태 필수 키를 일관되게 채운다 —
 *     databaseOperationSucceeded·dataCompatibleWithLegacyCode·operationalEvidenceComplete·operationalCutoverReady(false)·
 *     operationalCutoverComplete(false)·operationalCutoverPrerequisitesMet(false)·legacyCodeStartAllowed·
 *     databaseChanged(3값 true/false/null)·reconciliationRequired·commitOutcome.
 *
 * R11-B (v8.41 EXT-R10-14~18) 교정:
 *   · EXT-R10-14 (BLOCKER): 실제 DML 대상(`public.dart_disclosure_extraction_corrections`)과 환경 신원 조회·락 식별의
 *     기준을 단일 상수 TARGET 하나로 통일했다. 이전 코드는 OID·열·schemaFingerprint 를 current_schema() 에서 읽어,
 *     search_path 가 다른 스키마를 가리키면 동명의 다른 테이블을 신원으로 확인한 채 실제로는 public 테이블을
 *     변경할 수 있었다. 이제 모든 신원 조회는 TARGET.schema 로 명시 제한하며 current_schema()/search_path 는
 *     관측 진단 필드(currentSchemaObserved·searchPathObserved)로만 기록한다. 대상 테이블 부재는 TARGET_TABLE_ABSENT(rc 4).
 *   · EXT-R10-15: check 모드는 승인 기준 신원을 비교하지 못하므로 배포 대상 환경 동일성을 UNVERIFIED 로 분리 보고한다 —
 *     관찰 봉투 수·dataCompatibleWithLegacyCode(관측 대상 내부)와 deploymentTargetIdentityMatch(UNVERIFIED),
 *     legacyCompatibilityVerified=false, legacyCodeStartAllowed=false, operationalCutoverComplete=false 를 구분한다.
 *   · EXT-R10-16: 스냅샷은 요청값(snapshotRequested)과 서버 관측값(serverIsolation/serverReadOnly)을 분리하고
 *     snapshotBeginAccepted·snapshotServerSettingsVerified·snapshotConsistencyConfirmed 를 판정에 넣는다.
 *     서버 관측 설정이 기대와 다르거나 설정 조회가 실패하면 externalRecheckVerified=true 의 근거로 쓰지 않는다.
 *   · EXT-R10-17: COMMIT 완료 기록도 백업과 같은 내구성 절차를 따른다 — 신규 배타 생성(O_EXCL, 기존 기록 덮어쓰기 거부) →
 *     전체 쓰기 → fsync(파일) → fsync(부모 디렉터리) → 재읽기 바이트·sha256·필수 필드 대조. 모든 단계 성공에만
 *     commitRecordDurable=true, 실패 시 이번 호출이 만든 파일만 제거하고 단계·코드를 기록한다.
 *   · EXT-R10-18: DB 작업 성공(databaseOperationSucceeded)·구버전 데이터 호환(dataCompatibleWithLegacyCode)·
 *     운영 증거 완성(operationalEvidenceComplete)·운영 전환 준비를 분리한다. 운영 증거 미완료 COMMITTED 는
 *     rc 0 이 아니라 신규 rc 6(COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE) 으로 종료하고 legacyCodeStartAllowed=false,
 *     operationalCutoverReady=false 로 보고한다.
 *
 * R10-C (v8.40 EXT-R9-10·EXT-R9-11) 교정:
 *   · EXT-R9-11(a): 필수 환경 신원 필드가 한쪽 또는 양쪽 결측(null/undefined/"")이면 일치로 승격하지 않고
 *     ENV_IDENTITY_UNPROVEN 으로 fail-closed 처리한다(락 전후 비교·외부 재확인·재대조 모두 동일 3값 판정).
 *     양쪽 결측("" == "")을 MATCH 로 보던 결함을 제거했다.
 *   · EXT-R9-11(b): 커밋 후 외부 재확인·COMMIT 불명확 재대조의 여러 조회(대상 신원 → 봉투 잔여 수 → 대상 행)를
 *     하나의 REPEATABLE READ READ ONLY 트랜잭션(단일 스냅샷)으로 묶어 서로 다른 시점의 결과를 결합하지 않는다.
 *     결과의 snapshot 필드에 격리 수준·읽기 전용·단일 트랜잭션 및 서버가 보고한 실제 설정을 기록한다.
 *   · EXT-R9-11(§14.3): 커밋 성공 뒤 운영 증거를 DB 성공과 분리 기록한다 — externalRecheckVerified·
 *     commitRecordDurable·operationalEvidenceComplete(완료 기록 파일 fsync 성공 여부 실측).
 *   · EXT-R9-10: COMMIT 거부 판정(serverRejectedCommit)은 SQLSTATE 허용목록(23000/23001/23502/23503/23505/23514/
 *     23P01/27000/44000)에 더해 실제 PostgreSQL 서버 ErrorResponse 증거(severity + code + file/line/routine)를
 *     요구한다. 클라이언트·드라이버 수준 예외(서버 응답 미입증)는 허용목록 코드가 같아도 ROLLED_BACK 으로
 *     단정하지 않고 COMMIT_OUTCOME_UNKNOWN 으로 보존한다. COMMIT 응답의 명령 태그가 COMMIT 이 아니면
 *     (COMMIT_TAG_MISMATCH) 성공을 확정하지 않고 COMMIT_OUTCOME_UNKNOWN 으로 처리한다.
 *
 * R9-C (v8.39 EXT-R8-09·10·11) 교정:
 *   · EXT-R8-09: COMMIT 예외를 5자리 코드 형태(^[0-9A-Z]{5}$)만으로 확정 롤백 처리하던 판정을 폐기하고,
 *     PostgreSQL 공식 SQLSTATE 중 커밋 이전 확정 거부가 보장되는 화이트리스트(23xxx·44xxx·27000)만
 *     ROLLED_BACK 으로 분류한다. 08xxx 연결 오류·57P01~03 종료·XX000·40001/40P01·EPIPE·ECONNRESET·무코드 오류는
 *     모두 COMMIT_OUTCOME_UNKNOWN(rc 5)으로 보존하고 별도 연결 재대조 결과에 따라 판정한다.
 *   · EXT-R8-10: restore-backup 결과에서 작업 성공(restoreSucceeded/operationSucceeded)과 구버전 호환
 *     (legacyCompatible/legacyCodeStartAllowed/rollbackAllowed/remainingV2Count)을 분리한다. v2 봉투를 다시 만든
 *     성공·멱등 결과는 restoreSucceeded=true 이되 rollbackAllowed=false · legacyCompatible=false 이다.
 *   · EXT-R8-11: 커밋 후 외부 재확인·결과 불명확 재대조에서 대상 환경 신원(identityChanged)과 행 신원 집합
 *     (id+receipt_no+disclosure_id)을 함께 대조하고 불일치를 거부한다.
 *   · EXT-R8-M02: 백업 정리(unlink) 실패를 무시하고 backupFileRemoved 를 기록하지 않도록 실제 삭제 성공 여부로 기록한다.
 *
 * R8-C (v8.38 EXT-R7-11~14) 교정:
 *   · EXT-R7-11: 백업 부모 디렉터리 open/fsync 실패(미지원 포함)를 무시하지 않고 BACKUP_DIR_FSYNC_FAILED/
 *     BACKUP_DIR_OPEN_FAILED 로 중단(fail-closed, 파일 제거·DB 변경 0).
 *   · EXT-R7-12: COMMIT 을 분리 try 로 실행하고 결과 불명확(연결 단절·응답 유실) 시 dbChanged 0 을 보고하지 않고
 *     commitOutcome="COMMIT_OUTCOME_UNKNOWN" · databaseChanged=null · rollbackAllowed=false ·
 *     reconciliationRequired=true · rc 5 로 분리 보고한다(별도 연결 재대조 결과는 reconciliation 필드에 기록).
 *     COMMIT 성공 후 외부 재확인 실패도 COMMITTED_RECHECK_FAILED 로 분리한다.
 *   · EXT-R7-13: 대상 신원을 MATCH/MISMATCH/UNVERIFIED 로 판정(fail-closed)하고, 쓰기 락 획득 뒤 같은 연결에서
 *     신원을 재확인해 락 전후 오브젝트 변경 시 중단한다(TARGET_IDENTITY_CHANGED).
 *   · EXT-R7-14: 결과 JSON 에 atomicity.database(단일 트랜잭션 원자성) 와 atomicity.operationalCutover(보장 안 됨·
 *     운영 절차 필요) 를 분리 기록하고 rollbackAllowed 는 "검사 시점 DB 호환" 으로 한정한다(rollbackAllowedScope).
 *
 * R7-C (v8.37 EXT-R6-13·EXT-R6-14) 교정 — 안전한 처리 순서:
 *
 * 이전 버전 코드(HEAD·R4-G 이전)는 `dart_disclosure_extraction_corrections.corrected_extracted` 를
 * 그대로 제출 초안으로 읽는다. 무DDL 봉투 v2 가 남아 있는 DB 로 이전 코드를 되돌리면 봉투 객체가
 * 관리자 초안으로 오인되고(HEAD 구 UI 복구는 봉투를 보고서 extracted 에 저장할 수 있음) 위험하다.
 *
 * R7-C (v8.37 EXT-R6-13·EXT-R6-14) 교정 — 안전한 처리 순서:
 *   1. 대상 DB·스키마 신원 확인 (database·schema·system_identifier·테이블 OID·열 지문).
 *   2. 정정 이력 테이블 쓰기 통제: BEGIN → SET LOCAL lock_timeout → LOCK TABLE ... IN EXCLUSIVE MODE
 *      (읽기는 허용, INSERT/UPDATE/DELETE 는 커밋까지 차단) + 세션 advisory lock(가드 동시 실행 배제).
 *   3. 락 안에서 대상 행·원본 봉투 확보(전체 이력 조회는 트랜잭션 밖에 두지 않는다 — EXT-R6-14).
 *   4. 고유하고 덮어쓰지 않는 백업 생성(O_CREAT|O_EXCL, 기존 파일 있으면 거부).
 *   5. 백업 내구성: write → fsync(파일) → fsync(디렉터리) → 재읽기 바이트·sha256·행 전수 검증.
 *   6. 백업 파일의 행과 트랜잭션 안의 실제 DB 대상 행 대조(id·접수번호·disclosure_id·원본 JSON·지문).
 *   7. 같은 트랜잭션에서 조건부 UPDATE (id + receipt_no + disclosure_id + 원본 JSON 일치).
 *   8. 모든 대상 rowCount=1 · 잔여 봉투 0 · 치환값 일치를 같은 트랜잭션 안에서 검사.
 *   9. 모든 조건 충족 시에만 COMMIT. 실패·장애 시 ROLLBACK → DB 변경 0.
 *  10. 커밋 완료 기록(출력 JSON + `<backup>.committed.json` best-effort) 및 별도 연결로 외부 재확인.
 *
 * restore-backup (EXT-R6-14 원자성·신원 확인):
 *   · 백업 sha256·행 지문 검증 → 대상 DB 신원(환경 라벨 포함) 대조 불일치 시 차단.
 *   · BEGIN → LOCK TABLE EXCLUSIVE → 행별 현재 상태 분류(needs_restore / already_restored / 불일치).
 *     - missing(삭제된 이력)·접수번호·disclosure 불일치·예기치 않은 현재값이 하나라도 있으면 전체 ROLLBACK
 *       (임의 재생성·부분 복원 금지).
 *     - 전부 already_restored → 변경 0 의 멱등 성공(중복 변경·백업 훼손 금지).
 *     - 일부만 already_restored(혼합) → 기본 차단(--allow-resume 명시 시 needs_restore 행만 재개, 기록).
 *   · 조건부 UPDATE 전건 rowCount=1 + 같은 트랜잭션 재검증 후에만 COMMIT(전체 원자성).
 *
 * 판정 로직 자체는 제품 모듈(`dist/lib/correction-history-snapshot.mjs`)의
 * `classifyCorrectionHistoryRowForRollback`·`summarizeCorrectionHistoryRollback`·`decodeCorrectionHistoryRecord` 을 그대로 쓴다.
 * 세 함수는 모두 필수 시작 계약이며 하나라도 없으면 실행 전에 ENV_CONTRACT_MISSING 으로 중단한다(EXT-R12-01).
 *
 * 사용:
 *   node rollback_guard.mjs --dsn postgres://... --module <api>/dist/lib/correction-history-snapshot.mjs \
 *        --pg-module <api>/package.json --mode check [--environment LABEL]
 *   ... --mode downgrade --backup rollback-backup.json [--allow-untrusted] [--work-id ID] [--environment LABEL]
 *   ... --mode restore-backup --backup rollback-backup.json [--environment LABEL] [--allow-resume]
 *
 *   --allow-untrusted 는 형상이 손상된 봉투(issueClass=shape) 가운데 출처가 독립적으로 입증된 경우에만
 *   대체 초안(submittedDraft)으로의 기존 호환 예외로 동작한다. v3 원천 귀속 충돌·미입증(issueClass=provenance)과
 *   형상 손상+출처 미입증/충돌 복합 행은 이 예외로 해제되지 않는다(강제 격리·별도 데이터 교정 승인 대상).
 *
 * 환경 변수(시험 전용 장애 주입 — 설정하지 않으면 정상 경로와 완전히 동일):
 *   ROLLBACK_GUARD_TEST_FAULT=backup-write-enospc|backup-fsync-fail|backup-readback-corrupt|
 *                               crash-after-backup|crash-mid-update|crash-after-commit|
 *                               result-fallback-enospc|result-fallback-filefsync-fail|result-fallback-dirfsync-fail|
 *                               result-fallback-fsync-delay:<ms>|
 *                               result-finalize-write-enospc|result-finalize-truncate-fail|result-finalize-fsync-fail|
 *                               result-finalize-fsync-delay:<ms>|result-finalize-readback-mismatch|result-finalize-rename-fail|
 *                               result-finalize-dirfsync-fail|result-finalize-postreadback-mismatch|
 *                               result-finalize-postreadback-eio|result-finalize-initial-target-changed|
 *                               result-finalize-prerename-target-changed|result-finalize-prerename-stat-fail|
 *                               delivery-clock-pin-at-deadline|
 *                               result-receipt-write-enospc|result-receipt-fsync-fail|result-receipt-readback-mismatch|
 *                               result-fd1-write-delay:<ms>|result-fd2-write-delay:<ms>|
 *                               state-contract-corrupt:<variant>
 *                               (variant: unknown-derived-false|split-false|rc0-unresolved-reconciliation|recheck-failed-with-success|
 *                                rejected-with-db-success|type-invalid|unregistered-commit-outcome|
 *                                recheck-required-with-start-allowed|rollback-allowed-residual|
 *                                commit-outcome-null|commit-outcome-undefined|commit-outcome-empty-string|
 *                                commit-outcome-whitespace-string|commit-outcome-zero|commit-outcome-false|
 *                                commit-outcome-empty-array|commit-outcome-object|commit-outcome-missing|
 *                                commit-outcome-null-with-commit-facts|commit-outcome-missing-with-commit-facts)
 *   ROLLBACK_GUARD_TEST_HOLD_MS=<N>  락 획득·백업 검증 뒤 UPDATE 전까지 N ms 보유(동시 쓰기 차단 실측용)
 *   ROLLBACK_GUARD_RESULT_FALLBACK=<path>  stdout 출력 채널 장애 시 같은 결과 JSON 을 보존할 전용 결과 파일 경로(선택).
 *                               O_CREAT|O_EXCL 로만 신규 생성하며(기존 파일·백업·완료 기록 덮어쓰기 거부) 기록 후 재읽기 검증한다.
 *                               작성 시점에 아직 모른 값은 PENDING/null 로 남기고, 전달 단계가 끝난 뒤 실제 관찰값으로
 *                               임시 파일 + fsync + 재읽기 + inode 재확인 + rename 원자 교체로 갱신한다(EXT-R15-07).
 *                               최종화 성공·교체 후 내구성은 스냅샷 안이 아니라 별도 receipt 파일
 *                               `<fallback>.<runId>.receipt.json` 에 사후 관찰값으로만 기록한다.
 *   ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS=<N>  결과 전달 전체의 단일 벽시계 예산(기본 30000ms). stdout·fallback·
 *                               stderr·fallback 최종화·stderr 마커가 이 절대 마감시각 안에서 협력적으로 동작한다 — 소비자가
 *                               멈춘 파이프에서도 무한 대기하지 않고, 채널별 하위 마감시간도 이 예산 안에서 분배한다. 마감 뒤에는
 *                               새 전달 I/O 단계에 진입하지 않으며(하드 마감은 외부 감시자 몫), 초과 관찰 보고(receipt·마커)만
 *                               ROLLBACK_GUARD_RESULT_REPORT_GRACE_MS(기본 1000ms) 안에서 1회 시도한다.
 *   ROLLBACK_GUARD_RESULT_REPORT_GRACE_MS=<N>  마감 초과 뒤 초과 관찰(receipt·stderr 마커) 보고에만 허용하는 유예(기본 1000ms).
 *
 * 종료코드: 0 안전/완료 · 2 봉투 잔존(무다운그레이드 롤백 불가) · 3 비신뢰 봉투로 차단(원천 귀속 충돌은 --allow-untrusted 로도 차단) ·
 *           4 복원 대상 신원/상태 불일치(원자적 무변경) · 1 오류(백업 실패·모듈 계약 미충족·초기화 실패 등 DB 무변경) ·
 *           5 COMMIT_OUTCOME_UNKNOWN 또는 COMMITTED_RECHECK_FAILED — 별도 연결 재대조·운영자 판정 필요 ·
 *           6 DB COMMIT 확정 · 전체 후처리 성공 미입증(외부 재확인 성공 후 완료 기록 미완성, 또는 COMMIT 확정 직후
 *             예상 외 처리 예외) — 자동 재실행 금지 · 구버전 기동 불허 · 별도 상태 대조 필요(reconciliationRequired=true).
 *             rc 6 은 "외부 재확인까지 성공했다"는 뜻이 아니다(외부 재확인 실패는 rc 5).
 *           7 결과 JSON 전달 실패 — stdout·stderr·fallback 모든 채널에 결과를 남기지 못했고 원래 종료코드가 0 이었다.
 *             (원래 rc 가 5·6 등 비정상이면 COMMIT 사실을 담고 있으므로 그 코드를 유지한다.)
 *             rc 7 은 DB 무변경을 뜻하지 않는다 — COMMIT 이 이미 확정되었을 수 있으므로 자동 재시도하지 말고, 백업·완료 기록
 *             (commit record)에 기록된 runId 로 DB 변경과 운영 증거를 재대조한 뒤 운영자가 판단한다.
 */
import { createRequire } from "node:module";
import { createHash, randomUUID } from "node:crypto";
import {
  closeSync, constants as fsConstants, fstatSync, ftruncateSync, fsyncSync, openSync, readFileSync, renameSync, statSync, unlinkSync, writeSync, writeFileSync,
} from "node:fs";
import { dirname, resolve as resolvePath } from "node:path";
import { pathToFileURL } from "node:url";

const TOOL_VERSION = "r17b-1";
const BACKUP_VERSION = 2;
/** EXT-R10-14: 실제 DML 대상과 환경 신원 조회·락 식별의 단일 근거(SSOT).
 *  이전 구현은 DML 은 `public.dart_disclosure_extraction_corrections` 로 고정하면서
 *  OID·열·schemaFingerprint 와 advisory lock 은 `current_schema()` 를 썼다. search_path 가 다른 스키마를 먼저
 *  가리키면 동명의 다른 테이블을 "대상 신원"으로 확인한 채 실제로는 public 테이블을 변경할 수 있다.
 *  스키마 이름·OID·열·지문·락 식별·백업/재확인 대상이 모두 이 TARGET 하나에서 파생한다. */
const TARGET = Object.freeze({ schema: "public", table: "dart_disclosure_extraction_corrections" });
const TABLE = `${TARGET.schema}.${TARGET.table}`;

function arg(name, fallback = null) {
  const i = process.argv.indexOf(`--${name}`);
  if (i >= 0 && i + 1 < process.argv.length) return process.argv[i + 1];
  return fallback;
}
function flag(name) { return process.argv.includes(`--${name}`); }
/** EXT-R11-09: 모든 결과에 반드시 존재해야 하는 상태 계약 키와 기본값.
 *  · false → 확인 결과 불충족, null → 결과 미확인(미판정), true → 확인 결과 충족.
 *  · operationalCutoverReady·operationalCutoverComplete 는 어떤 결과에서도 false(가드 단독으로 전환 완료를 선언하지 않는다). */
const STATE_CONTRACT_DEFAULTS = Object.freeze({
  databaseOperationSucceeded: null,
  dataCompatibleWithLegacyCode: null,
  operationalEvidenceComplete: false,
  operationalCutoverReady: false,
  operationalCutoverComplete: false,
  operationalCutoverPrerequisitesMet: false,
  legacyCodeStartAllowed: false,
  databaseChanged: null,
  reconciliationRequired: false,
});
const STATE_CONTRACT_KEYS = Object.freeze(Object.keys(STATE_CONTRACT_DEFAULTS));
const STATE_TRI_STATE_KEYS = Object.freeze(["databaseOperationSucceeded", "dataCompatibleWithLegacyCode", "databaseChanged"]);
const STATE_BOOLEAN_KEYS = Object.freeze(["operationalEvidenceComplete", "operationalCutoverPrerequisitesMet", "legacyCodeStartAllowed", "reconciliationRequired"]);
/** EXT-R14-07: commitOutcome 의 닫힌 허용목록 — 이 밖의 문자열은 계약 위반이며 자동으로 NOT_STARTED/불명확으로 해석하지 않는다. */
const COMMIT_OUTCOME_ALLOWED_VALUES = Object.freeze(["COMMITTED", "COMMITTED_RECHECK_FAILED", "COMMIT_OUTCOME_UNKNOWN", "ROLLED_BACK", "NOT_STARTED"]);
/** EXT-R14-07: 행동 권한 필드 — 상태 계약 위반·재대조/개입 요구 시 모두 false 로 강하한다(자료 호환성 사실과 분리). */
const ACTION_PERMISSION_KEYS = Object.freeze(["legacyCodeStartAllowed", "operationalCutoverPrerequisitesMet", "rollbackAllowed"]);
/** EXT-R12-04·05 + EXT-R13-07·08: 상태 필드 의미 계약(단일 정의) — 모든 출력의 공통 불변식 경계.
 *   · databaseOperationSucceeded — (호환 필드) 서버가 DB COMMIT 을 확정했는가. 실제 COMMIT 이 없는 정상 무변경(no-op)·조회
 *       작업에서는 기존 호환을 위해 true 일 수 있으므로, 쓰기 필요 여부는 writeRequired, COMMIT 확정 여부는 commitConfirmed 로
 *       분리해 읽는다(EXT-R13-08).
 *   · writeRequired — 이번 요청 처리에 DB 쓰기가 필요했는가(false: 조회·정상 무변경·차단·초기화 실패).
 *   · commitConfirmed — 서버가 COMMIT 을 확정했는가(true: COMMITTED/COMMITTED_RECHECK_FAILED, false: COMMIT 시도 후 거부·원복,
 *       null: 해당 없음(쓰기 없음) 또는 COMMIT 결과 불명확).
 *   · externalRecheckVerified    — 다른 연결에서 원하는 결과를 재확인했는가.
 *   · operationSucceeded(=restoreSucceeded) — 요청한 작업의 전체 성공 조건(재확인 + 운영 증거 완성)을 충족했는가.
 *   · operationalEvidenceComplete — 운영상 필요한 결과 기록이 완성됐는가.
 *   · databaseReconciliationRequired — DB 실제 상태를 별도 대조해야 하는가(확정 후 재확인 미성공 또는 COMMIT 불명확).
 *   · evidenceRepairRequired — 운영 증거(완료 기록·후처리 증거) 복구가 필요한가.
 *   · operatorInterventionRequired = databaseReconciliationRequired || evidenceRepairRequired.
 *   · reconciliationRequired = operatorInterventionRequired (양방향 동치) — 자동 재실행 금지·운영자 개입 필요.
 *  EXT-R13-07: 필드가 이미 올바른 타입으로 존재해도 commitOutcome 과 의미상 모순되면 위반으로 기록하고 fail-closed 로 강하한다.
 *   위반이 하나라도 있으면 stateContractValid=false · 자동 기동 불허(legacyCodeStartAllowed=false) · 정상 완료 판정 금지
 *   (operationSucceeded/restoreSucceeded=false) · 재대조/개입 요구를 강제하며, out() 은 rc 0 을 유지하지 않는다. */
function applyStateContract(payload, exitCode = null) {
  const source = payload ?? {};
  const result = { ...source };
  const violations = [];
  const hasOwn = (key) => Object.prototype.hasOwnProperty.call(source, key);
  for (const key of STATE_CONTRACT_KEYS) {
    if (!Object.prototype.hasOwnProperty.call(result, key)) result[key] = STATE_CONTRACT_DEFAULTS[key];
  }
  // 불변식: 운영 전환 준비·완료는 모든 분기에서 false.
  result.operationalCutoverReady = false;
  result.operationalCutoverComplete = false;
  // EXT-R12-06: Boolean() 강제 변환 대신 정확한 타입 검사 — 잘못된 타입은 위반으로 기록하고 fail-closed 값으로 낮춘다.
  for (const key of STATE_BOOLEAN_KEYS) {
    if (typeof result[key] !== "boolean") {
      violations.push(`${key}:type:${result[key] === null ? "null" : typeof result[key]}`);
      result[key] = false;
    }
  }
  for (const key of STATE_TRI_STATE_KEYS) {
    const v = result[key];
    if (!(v === true || v === false || v === null)) {
      violations.push(`${key}:type:${typeof v}`);
      result[key] = null;
    }
  }
  // EXT-R15-06: 잘못된 타입·빈 문자열·공백·누락을 NOT_STARTED 사실로 환원하지 않는다(작업 미시작 ≠ 미시작 여부 불명).
  //   "미시작"은 호출자가 명시적 commitOutcome="NOT_STARTED" 로만 주장할 수 있다. 손상 상태는 COMMIT_OUTCOME_UNKNOWN 으로
  //   보수 처리하고 관측 원값·형태를 보존하며, 위반 기록 → fail-closed(권한 false·재대조/개입 요구·rc 0 금지)로 이어진다.
  let commitOutcomeRegistered = true;
  const rawCommitOutcome = result.commitOutcome;
  const commitOutcomeIsString = typeof rawCommitOutcome === "string";
  if (commitOutcomeIsString && rawCommitOutcome.length > 0 && rawCommitOutcome.trim().length > 0
    && COMMIT_OUTCOME_ALLOWED_VALUES.includes(rawCommitOutcome)) {
    // 닫힌 허용목록의 정상 문자열 — 그대로 둔다.
  } else if (commitOutcomeIsString && rawCommitOutcome.length > 0 && rawCommitOutcome.trim().length > 0) {
    // EXT-R14-07: 미등록 문자열은 계약 위반이다 — NOT_STARTED 로 강등하지 않고 원값을 보존하며 사실 파생은 보수적(불명확)으로 한다.
    commitOutcomeRegistered = false;
    violations.push(`commitOutcome:unregistered:${rawCommitOutcome}`);
  } else {
    commitOutcomeRegistered = false;
    const descriptor = rawCommitOutcome === undefined
      ? (hasOwn("commitOutcome") ? "undefined" : "missing")
      : rawCommitOutcome === null ? "null"
        : commitOutcomeIsString ? (rawCommitOutcome.length === 0 ? "empty-string" : "whitespace-string")
          : Array.isArray(rawCommitOutcome) ? "array"
            : typeof rawCommitOutcome === "object" ? "object" : `${typeof rawCommitOutcome}:${String(rawCommitOutcome)}`;
    violations.push(`commitOutcome:invalid:${descriptor}`);
    result.commitOutcomeObserved = rawCommitOutcome === undefined || rawCommitOutcome === null ? null
      : (typeof rawCommitOutcome === "string" || typeof rawCommitOutcome === "number" || typeof rawCommitOutcome === "boolean")
        ? rawCommitOutcome : (Array.isArray(rawCommitOutcome) ? `array[${rawCommitOutcome.length}]` : "object");
    result.commitOutcomeInvalidKind = descriptor;
    result.commitOutcome = "COMMIT_OUTCOME_UNKNOWN";
  }
  if (typeof result.externalRecheckVerified !== "boolean") {
    if (hasOwn("externalRecheckVerified")) violations.push(`externalRecheckVerified:type:${typeof result.externalRecheckVerified}`);
    result.externalRecheckVerified = false;
  }
  if (result.legacyCodeStartAllowed === true
    && !(result.dataCompatibleWithLegacyCode === true && result.operationalEvidenceComplete === true)) {
    violations.push("legacyCodeStartAllowed:without-compatible+evidence");
    result.legacyCodeStartAllowed = false;
  }
  const commitConfirmedOutcome = commitOutcomeRegistered
    && (result.commitOutcome === "COMMITTED" || result.commitOutcome === "COMMITTED_RECHECK_FAILED");
  const commitUnknownOutcome = !commitOutcomeRegistered || result.commitOutcome === "COMMIT_OUTCOME_UNKNOWN";
  const commitRejectedOutcome = commitOutcomeRegistered && result.commitOutcome === "ROLLED_BACK";
  const notStartedOutcome = commitOutcomeRegistered && result.commitOutcome === "NOT_STARTED";
  // EXT-R13-07 불변식: COMMIT 상태별 사실관계.
  if (commitUnknownOutcome) {
    if (result.databaseChanged !== null) { violations.push(`databaseChanged:must-be-null-when-commit-unknown:${JSON.stringify(result.databaseChanged)}`); result.databaseChanged = null; }
    if (result.databaseOperationSucceeded !== null) { violations.push(`databaseOperationSucceeded:must-be-null-when-commit-unknown:${JSON.stringify(result.databaseOperationSucceeded)}`); result.databaseOperationSucceeded = null; }
    if (result.operationSucceeded === true) { violations.push("operationSucceeded:must-not-be-true-when-commit-unknown"); result.operationSucceeded = null; }
    if (result.restoreSucceeded === true) { violations.push("restoreSucceeded:must-not-be-true-when-commit-unknown"); result.restoreSucceeded = null; }
  }
  if (commitConfirmedOutcome) {
    if (result.databaseOperationSucceeded !== true) { violations.push(`databaseOperationSucceeded:must-be-true-when-commit-confirmed:${JSON.stringify(result.databaseOperationSucceeded)}`); result.databaseOperationSucceeded = true; }
    if (result.databaseChanged !== true) { violations.push(`databaseChanged:must-be-true-when-commit-confirmed:${JSON.stringify(result.databaseChanged)}`); result.databaseChanged = true; }
    if (result.commitOutcome === "COMMITTED_RECHECK_FAILED" && result.externalRecheckVerified === true) {
      violations.push("externalRecheckVerified:must-be-false-when-committed-recheck-failed");
      result.externalRecheckVerified = false;
    }
    const fullSuccessAllowed = commitConfirmedOutcome && result.externalRecheckVerified === true && result.operationalEvidenceComplete === true;
    if (result.operationSucceeded === true && !fullSuccessAllowed) {
      violations.push("operationSucceeded:true-without-recheck+evidence");
      result.operationSucceeded = false;
    }
    if (result.restoreSucceeded === true && !fullSuccessAllowed) {
      violations.push("restoreSucceeded:true-without-recheck+evidence");
      result.restoreSucceeded = false;
    }
  }
  if (commitRejectedOutcome) {
    if (result.databaseOperationSucceeded === true) { violations.push("databaseOperationSucceeded:must-be-false-when-commit-rejected"); result.databaseOperationSucceeded = false; }
    if (result.databaseChanged !== false) { violations.push(`databaseChanged:must-be-false-when-commit-rejected:${JSON.stringify(result.databaseChanged)}`); result.databaseChanged = false; }
    if (result.operationSucceeded === true) { violations.push("operationSucceeded:must-be-false-when-commit-rejected"); result.operationSucceeded = false; }
    if (result.restoreSucceeded === true) { violations.push("restoreSucceeded:must-be-false-when-commit-rejected"); result.restoreSucceeded = false; }
  }
  if (notStartedOutcome && result.databaseChanged !== false) {
    violations.push(`databaseChanged:must-be-false-when-not-started:${JSON.stringify(result.databaseChanged)}`);
    result.databaseChanged = false;
  }
  // EXT-R13-08: writeRequired · commitConfirmed 를 단일 경계에서 파생하고, 제공된 값의 의미 모순을 검사한다.
  const expectedWriteRequired = !notStartedOutcome;
  const expectedCommitConfirmed = commitConfirmedOutcome ? true : (commitRejectedOutcome ? false : null);
  if (hasOwn("writeRequired")) {
    if (typeof result.writeRequired !== "boolean") { violations.push(`writeRequired:type:${typeof result.writeRequired}`); result.writeRequired = expectedWriteRequired; }
    else if (result.writeRequired !== expectedWriteRequired) { violations.push(`writeRequired:contradicts-commitOutcome:${result.writeRequired}:expected:${expectedWriteRequired}`); result.writeRequired = expectedWriteRequired; }
  } else {
    result.writeRequired = expectedWriteRequired;
  }
  if (hasOwn("commitConfirmed")) {
    const okType = result.commitConfirmed === true || result.commitConfirmed === false || result.commitConfirmed === null;
    if (!okType) { violations.push(`commitConfirmed:type:${typeof result.commitConfirmed}`); result.commitConfirmed = expectedCommitConfirmed; }
    else if (result.commitConfirmed !== expectedCommitConfirmed) { violations.push(`commitConfirmed:contradicts-commitOutcome:${JSON.stringify(result.commitConfirmed)}:expected:${JSON.stringify(expectedCommitConfirmed)}`); result.commitConfirmed = expectedCommitConfirmed; }
  } else {
    result.commitConfirmed = expectedCommitConfirmed;
  }
  if (result.commitConfirmed === true && result.writeRequired !== true) {
    violations.push("commitConfirmed:true-with-writeRequired:false");
  }
  // EXT-R12-05 + EXT-R13-07: 재대조·증거 복구 요구 필드를 commitOutcome 사실에서 파생하고 기존 값과 의미 대조한다.
  const expectedDatabaseReconciliation = commitUnknownOutcome
    ? true
    : (commitConfirmedOutcome ? result.externalRecheckVerified !== true : false);
  const expectedEvidenceRepair = (commitConfirmedOutcome || commitUnknownOutcome)
    ? result.operationalEvidenceComplete !== true
    : false;
  if (!hasOwn("databaseReconciliationRequired")) {
    result.databaseReconciliationRequired = expectedDatabaseReconciliation;
  } else if (typeof result.databaseReconciliationRequired !== "boolean") {
    violations.push("databaseReconciliationRequired:type");
    result.databaseReconciliationRequired = expectedDatabaseReconciliation;
  } else if (result.databaseReconciliationRequired !== expectedDatabaseReconciliation) {
    violations.push(`databaseReconciliationRequired:contradicts-commitOutcome:${result.databaseReconciliationRequired}:expected:${expectedDatabaseReconciliation}`);
    result.databaseReconciliationRequired = expectedDatabaseReconciliation;
  }
  if (!hasOwn("evidenceRepairRequired")) {
    result.evidenceRepairRequired = expectedEvidenceRepair;
  } else if (typeof result.evidenceRepairRequired !== "boolean") {
    violations.push("evidenceRepairRequired:type");
    result.evidenceRepairRequired = expectedEvidenceRepair;
  } else if (result.evidenceRepairRequired !== expectedEvidenceRepair) {
    violations.push(`evidenceRepairRequired:contradicts-commitOutcome:${result.evidenceRepairRequired}:expected:${expectedEvidenceRepair}`);
    result.evidenceRepairRequired = expectedEvidenceRepair;
  }
  const expectedOperatorIntervention = result.databaseReconciliationRequired === true || result.evidenceRepairRequired === true;
  if (hasOwn("operatorInterventionRequired")) {
    if (typeof result.operatorInterventionRequired !== "boolean") {
      violations.push(`operatorInterventionRequired:type:${typeof result.operatorInterventionRequired}`);
    } else if (result.operatorInterventionRequired !== expectedOperatorIntervention) {
      violations.push(`operatorInterventionRequired:not-equal-derived:${result.operatorInterventionRequired}:expected:${expectedOperatorIntervention}`);
    }
  }
  result.operatorInterventionRequired = expectedOperatorIntervention;
  if (hasOwn("reconciliationRequired")) {
    if (result.reconciliationRequired !== expectedOperatorIntervention) {
      violations.push(`reconciliationRequired:not-equal-operatorInterventionRequired:${result.reconciliationRequired}:expected:${expectedOperatorIntervention}`);
    }
  }
  result.reconciliationRequired = expectedOperatorIntervention;
  // EXT-R14-07: 최종 파생된 재대조·개입 요구와 행동 권한의 동시 성립을 금지한다(재대조 필요 + 자동 기동 허용 차단).
  const actionPermissionBlocked = result.databaseReconciliationRequired === true || result.evidenceRepairRequired === true
    || result.operatorInterventionRequired === true || result.reconciliationRequired === true;
  if (result.legacyCodeStartAllowed === true && actionPermissionBlocked) {
    violations.push("legacyCodeStartAllowed:with-reconciliation-or-intervention-required");
    result.legacyCodeStartAllowed = false;
  }
  // EXT-R13-07: 정상 종료(rc 0)에는 미해결 재대조 상태가 없어야 한다.
  if (exitCode === 0 && (result.reconciliationRequired === true || result.operatorInterventionRequired === true
    || result.databaseReconciliationRequired === true || result.evidenceRepairRequired === true)) {
    violations.push("exitCode:0-with-unresolved-reconciliation");
  }
  if (violations.length > 0) {
    // fail-closed: 상태 계약 자체가 잘못됨 → 자동 기동·정상 완료 판정 금지, 재대조·개입 요구, 행동 권한 전부 false.
    result.legacyCodeStartAllowed = false;
    result.operationalCutoverPrerequisitesMet = false;
    result.operationalCutoverReady = false;
    result.operationalCutoverComplete = false;
    // EXT-R14-07: 상태 계약 위반 시 rollbackAllowed 잔존 금지 — 자료 호환성 사실과 행동 가능성을 혼동하지 않는다.
    if (Object.prototype.hasOwnProperty.call(result, "rollbackAllowed")) result.rollbackAllowed = false;
    result.databaseReconciliationRequired = true;
    result.evidenceRepairRequired = true;
    result.operatorInterventionRequired = true;
    result.reconciliationRequired = true;
    if (Object.prototype.hasOwnProperty.call(result, "operationSucceeded")) result.operationSucceeded = false;
    if (Object.prototype.hasOwnProperty.call(result, "restoreSucceeded")) result.restoreSucceeded = false;
    if (Object.prototype.hasOwnProperty.call(result, "restorationVerified")) result.restorationVerified = false;
    result.stateContractValid = false;
    result.stateContractViolations = violations;
  } else {
    result.stateContractValid = true;
    if (Object.prototype.hasOwnProperty.call(result, "stateContractViolations")) delete result.stateContractViolations;
  }
  return result;
}
/** EXT-R13-09: 실행 단일 ID — 모든 결과 JSON 과 fallback 파일·stderr 마커를 같은 실행에 묶는다(이전 실행 결과 오인 방지). */
const EXECUTION_ID = randomUUID();
/** EXT-R13-09: 결과 출력 대기 마감시간(벽시계). 소비자가 멈춘 파이프에서 무기한 대기하지 않는다(기본 30초). */
const RESULT_DELIVERY_TIMEOUT_MS = (() => {
  const raw = process.env.ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS;
  if (raw === undefined || raw === "") return 30000;
  const parsed = Number(raw);
  return Number.isFinite(parsed) && parsed >= 0 ? Math.trunc(parsed) : 30000;
})();
/** EXT-R16-05: 신원 검사 상태 어휘(닫힌 집합)와 EXT-R16-04 스냅샷 재읽기 상태 어휘. */
const IDENTITY_CHECK_STATES = Object.freeze(["NOT_ATTEMPTED", "MATCHED", "MISMATCHED", "UNAVAILABLE"]);
const SNAPSHOT_READBACK_STATUSES = Object.freeze(["MATCH", "MISMATCH", "UNAVAILABLE", "NOT_ATTEMPTED", "UNKNOWN"]);
/** EXT-R16-05: 마감 경계 단일 계약 — 모든 시간 검사가 같은 비교(instant >= deadline)를 쓴다.
 *  경계와 정확히 같은 시각(instant == deadline)은 "도달(REACHED)" → 새 단계 진입 금지, 완료 상태 EXCEEDED. */
function deadlineReachedAt(instantMs, deadlineAt) { return instantMs >= deadlineAt; }
function deadlineStatusFor(instantMs, deadlineAt) { return deadlineReachedAt(instantMs, deadlineAt) ? "EXCEEDED" : "WITHIN_BUDGET"; }
const DEADLINE_BOUNDARY_CONTRACT = Object.freeze({
  comparator: ">=", equality: "REACHED", completionStatusAtEquality: "EXCEEDED",
  stageEntryRule: "BLOCKED_WHEN_DEADLINE_REACHED", hardDeadlineGuaranteed: false,
});
/** 시험 전용 고정 시계(ROLLBACK_GUARD_TEST_FAULT=delivery-clock-pin-at-deadline 일 때만 값이 설정된다) — 경계 정확히 동일 시각 결정적 시험용.
 *  정상 실행에서는 항상 null 이므로 nowMs() === nowMs() 다. */
let testClockPinnedAtMs = null;
function nowMs() { return testClockPinnedAtMs !== null ? testClockPinnedAtMs : Date.now(); }
function hasFaultToken(token) { return TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean).includes(token); }
/** EXT-R13-07 시험 전용 상태 계약 모순 주입(ROLLBACK_GUARD_TEST_FAULT 에 포함될 때만 동작). */
function injectStateContractContradiction(payload, variant) {
  const p = { ...payload };
  if (variant === "unknown-derived-false") {
    return { ...p, commitOutcome: "COMMIT_OUTCOME_UNKNOWN", databaseChanged: false, databaseOperationSucceeded: false,
      operationalEvidenceComplete: false,
      databaseReconciliationRequired: false, evidenceRepairRequired: false, operatorInterventionRequired: false, reconciliationRequired: false };
  }
  if (variant === "split-false") {
    return { ...p, commitOutcome: "COMMITTED_RECHECK_FAILED", databaseChanged: true, databaseOperationSucceeded: true,
      externalRecheckVerified: false, operationSucceeded: false, restoreSucceeded: false, operationalEvidenceComplete: false,
      databaseReconciliationRequired: true, evidenceRepairRequired: true, operatorInterventionRequired: false, reconciliationRequired: false };
  }
  if (variant === "rc0-unresolved-reconciliation") {
    return { ...p, commitOutcome: "COMMITTED_RECHECK_FAILED", databaseChanged: true, databaseOperationSucceeded: true,
      externalRecheckVerified: false, operationSucceeded: false, restoreSucceeded: false, operationalEvidenceComplete: false,
      legacyCodeStartAllowed: false, dataCompatibleWithLegacyCode: null,
      databaseReconciliationRequired: true, evidenceRepairRequired: true, operatorInterventionRequired: true, reconciliationRequired: true };
  }
  if (variant === "recheck-failed-with-success") {
    return { ...p, commitOutcome: "COMMITTED_RECHECK_FAILED", databaseChanged: true, databaseOperationSucceeded: true,
      externalRecheckVerified: false, operationSucceeded: true, restoreSucceeded: true, operationalEvidenceComplete: true,
      databaseReconciliationRequired: false, evidenceRepairRequired: false, operatorInterventionRequired: false, reconciliationRequired: false };
  }
  if (variant === "rejected-with-db-success") {
    return { ...p, commitOutcome: "ROLLED_BACK", databaseOperationSucceeded: true, databaseChanged: true };
  }
  if (variant === "type-invalid") {
    return { ...p, reconciliationRequired: "yes", databaseChanged: "no" };
  }
  // EXT-R14-07 (RB-149): 미등록 commitOutcome — 문자열이지만 허용목록 밖의 값.
  if (variant === "unregistered-commit-outcome") {
    return { ...p, commitOutcome: "UNRECOGNIZED_STATE" };
  }
  // EXT-R14-07 (RB-150): 재대조 필요(파생) + 자동 기동 허용(legacyCodeStartAllowed=true) 동시 존재.
  if (variant === "recheck-required-with-start-allowed") {
    return { ...p, commitOutcome: "COMMITTED_RECHECK_FAILED", databaseChanged: true, databaseOperationSucceeded: true,
      externalRecheckVerified: false, operationSucceeded: false, restoreSucceeded: false, operationalEvidenceComplete: true,
      dataCompatibleWithLegacyCode: true, legacyCodeStartAllowed: true, rollbackAllowed: true,
      databaseReconciliationRequired: true, evidenceRepairRequired: false, operatorInterventionRequired: true, reconciliationRequired: true };
  }
  // EXT-R14-07 (RB-151): 상태 계약 위반 + rollbackAllowed 잔존.
  if (variant === "rollback-allowed-residual") {
    return { ...p, commitOutcome: "COMMIT_OUTCOME_UNKNOWN", databaseChanged: false, databaseOperationSucceeded: false,
      dataCompatibleWithLegacyCode: true, rollbackAllowed: true, legacyCodeStartAllowed: false,
      operationalEvidenceComplete: false, databaseReconciliationRequired: true, evidenceRepairRequired: true,
      operatorInterventionRequired: true, reconciliationRequired: true };
  }
  // EXT-R15-06 (RB-163~167): 손상된 COMMIT 상태 — NOT_STARTED 사실로 환원되지 않아야 한다.
  if (variant === "commit-outcome-null") {
    return { ...p, commitOutcome: null, databaseChanged: true, databaseOperationSucceeded: true };
  }
  if (variant === "commit-outcome-undefined") {
    return { ...p, commitOutcome: undefined };
  }
  if (variant === "commit-outcome-empty-string") {
    return { ...p, commitOutcome: "" };
  }
  if (variant === "commit-outcome-whitespace-string") {
    return { ...p, commitOutcome: " " };
  }
  if (variant === "commit-outcome-zero") {
    return { ...p, commitOutcome: 0 };
  }
  if (variant === "commit-outcome-false") {
    return { ...p, commitOutcome: false };
  }
  if (variant === "commit-outcome-empty-array") {
    return { ...p, commitOutcome: [] };
  }
  if (variant === "commit-outcome-object") {
    return { ...p, commitOutcome: { state: "COMMITTED", note: "손상" } };
  }
  if (variant === "commit-outcome-missing") {
    const q = { ...p };
    delete q.commitOutcome;
    return q;
  }
  // 실제 COMMIT 완료 사실(databaseChanged=true·databaseOperationSucceeded=true)과 충돌하는 손상 상태.
  if (variant === "commit-outcome-null-with-commit-facts") {
    return { ...p, commitOutcome: null, databaseChanged: true, databaseOperationSucceeded: true, commitConfirmed: true };
  }
  if (variant === "commit-outcome-missing-with-commit-facts") {
    const q = { ...p, databaseChanged: true, databaseOperationSucceeded: true, commitConfirmed: true };
    delete q.commitOutcome;
    return q;
  }
  return p;
}
/** EXT-R12-06: fd 전체 바이트를 동기 writeSyscall 로 기록한다.
 *  process.stdout.write 는 파이프에서 비동기 버퍼링되어 곧바로 process.exit 하면 잘릴 수 있다(공식 문서 경고).
 *  out() 은 이 함수로 전체 텍스트를 fd 1 에 기록 완료한 뒤에만 종료한다.
 *  EXT-R13-09 + EXT-R14-09 + EXT-R15-08: EAGAIN 대기뿐 아니라 성공한 부분 쓰기 뒤, 그리고 **마지막 바이트를 쓰는
 *  쓰기 자체가 마감 이후에 완료된 경우**에도 절대 마감시각(전달 전체 예산)을 검사한다. 마감 전에 쓰기 시작 /
 *  마감 전에 쓰기 완료 / 마감 전에 검증까지 완료는 서로 다른 사실이므로, 마감 이후 완료도 DELIVERY_TIMEOUT 으로
 *  관찰하고 completionObserved(쓰기 시작·완료 시각, 기록 바이트 수, 초과 여부, 단계)를 오류에 부착한다.
 *  timeoutMs 는 예산(메시지·기본 계산용), absoluteDeadlineAt 이 주어지면 그것이 실제 절대 마감시각이다. */
function delaySyncMs(ms) {
  if (!(ms > 0)) return;
  const sleeper = new Int32Array(new SharedArrayBuffer(4));
  Atomics.wait(sleeper, 0, 0, Math.min(ms, 60000));
}
/** 시험 전용 지연 토큰 `<prefix>:<ms>` 를 찾아 ms 를 돌려준다(TEST_FAULT 에 없으면 0). */
function testFaultDelayMs(prefix) {
  if (!TEST_FAULT) return 0;
  for (const token of TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean)) {
    if (token.startsWith(`${prefix}:`)) {
      const parsed = Number(token.slice(prefix.length + 1));
      return Number.isFinite(parsed) && parsed > 0 ? Math.trunc(parsed) : 0;
    }
  }
  return 0;
}
function writeAllSyncFd(fd, buffer, timeoutMs = RESULT_DELIVERY_TIMEOUT_MS, absoluteDeadlineAt = null) {
  try {
    if (fd === 1 && process.stdout?._handle && typeof process.stdout._handle.setBlocking === "function") process.stdout._handle.setBlocking(false);
    if (fd === 2 && process.stderr?._handle && typeof process.stderr._handle.setBlocking === "function") process.stderr._handle.setBlocking(false);
  } catch {}
  let offset = 0;
  let spins = 0;
  let writeCompletedAt = null;
  let delayApplied = false;
  const startedAt = nowMs();
  const deadline = absoluteDeadlineAt !== null && Number.isFinite(absoluteDeadlineAt)
    ? absoluteDeadlineAt : startedAt + Math.max(0, timeoutMs);
  const observation = (extra = {}) => ({
    fd, startedAt, deadlineAt: deadline, bytesExpected: buffer.length, bytesWritten: offset,
    writeCompletedAt, completedBeforeDeadline: writeCompletedAt !== null && writeCompletedAt < deadline,
    completedAfterDeadline: writeCompletedAt !== null && deadlineReachedAt(writeCompletedAt, deadline),
    elapsedMs: nowMs() - startedAt,
    ...extra,
  });
  const timeoutError = (stage, extra = {}) => {
    const e = new Error(`result delivery timeout after ${nowMs() - startedAt}ms (budget=${timeoutMs}ms) waiting for fd ${fd} (${buffer.length - offset} bytes pending, stage=${stage})`);
    e.code = "DELIVERY_TIMEOUT";
    e.completionObserved = observation({ stage, ...extra });
    return e;
  };
  // 파이프 fd 는 libuv 가 O_NONBLOCK 으로 열어 두므로 버퍼가 차면 writeSync 가 EAGAIN 을 던진다 — 완료 또는 마감까지 재시도한다.
  const sleeper = new Int32Array(new SharedArrayBuffer(4));
  while (offset < buffer.length) {
    if (deadlineReachedAt(nowMs(), deadline)) throw timeoutError("PRE_WRITE_ENTRY_BEFORE_DEADLINE_CHECK");
    const injectedDelay = !delayApplied ? testFaultDelayMs(`result-fd${fd}-write-delay`) : 0;
    if (injectedDelay > 0) { delayApplied = true; delaySyncMs(injectedDelay); }
    let written;
    try {
      written = writeSync(fd, buffer, offset, buffer.length - offset);
    } catch (error) {
      if (error && (error.code === "EAGAIN" || error.code === "EWOULDBLOCK")) {
        const remaining = deadline - nowMs();
        if (remaining <= 0) throw timeoutError("EAGAIN_DEADLINE_REACHED");
        spins += 1;
        Atomics.wait(sleeper, 0, 0, Math.min(25, 1 + spins, remaining));
        continue;
      }
      throw error;
    }
    if (!(written > 0)) { const e = new Error(`short write to fd ${fd}`); e.code = "EIO"; throw e; }
    offset += written;
    spins = 0;
    writeCompletedAt = nowMs();
    // EXT-R14-09: 부분 쓰기가 성공해 계속 진행 중이어도 전체 마감을 넘기지 않는다(마감 후 완료된 부분 쓰기 포함).
    if (deadlineReachedAt(writeCompletedAt, deadline)) {
      throw timeoutError(offset >= buffer.length ? "FULL_WRITE_COMPLETED_AFTER_DEADLINE" : "PARTIAL_WRITE_COMPLETED_AFTER_DEADLINE",
        { completedAfterDeadline: true, bytesFullyWritten: offset >= buffer.length });
    }
  }
  return observation({ completed: true, stage: "COMPLETED_BEFORE_DEADLINE" });
}
/** EXT-R14-09: 하나의 전체 전달 예산(절대 마감시각) 안에서 이번 단계가 쓸 하위 마감시각을 배분한다.
 *   shareOfRemaining=0.5 → 남은 예산의 절반만 이번 채널에 쓰고 나머지는 뒤 단계(fallback·stderr·최종화)에 남긴다.
 *   전체 마감을 절대 넘지 않는다(채널별 마감시간과 전체 마감시간 분리). */
function deliveryStageDeadline(totalDeadlineAt, shareOfRemaining) {
  const now = nowMs();
  const remaining = totalDeadlineAt - now;
  if (remaining <= 0) return now;
  return now + Math.max(0, Math.floor(remaining * shareOfRemaining));
}
const DELIVERY_STDOUT_BUDGET_SHARE = 0.5;
const DELIVERY_STDERR_BUDGET_SHARE = 0.5;
/** EXT-R15-08: 마감 초과 뒤 초과 관찰(receipt·stderr 마커) 보고에만 허용하는 유예. 하드 마감 주장이 아니라,
 *  예산 안에서 중단한 뒤 "초과했다"는 사실을 남기기 위한 상한이다. */
const REPORT_GRACE_MS = (() => {
  const raw = process.env.ROLLBACK_GUARD_RESULT_REPORT_GRACE_MS;
  if (raw === undefined || raw === "") return 1000;
  const parsed = Number(raw);
  return Number.isFinite(parsed) && parsed >= 0 ? Math.trunc(parsed) : 1000;
})();
/** stderr 마커는 보조 보고 채널이다 — 소비자가 멈춘 파이프에선 짧게만 시도하고 초과 보고의 본채널은 receipt 파일이다. */
const MARKER_REPORT_MAX_WAIT_MS = 200;
/** EXT-R13-09: 결과 전달 축의 정적 정보(1차 stdout JSON 및 실패 사본에 공통). */
function resultDeliveryBase(deliveryStartedAt = null) {
  const fb = process.env.ROLLBACK_GUARD_RESULT_FALLBACK || "";
  return {
    runId: EXECUTION_ID,
    primaryChannel: "stdout",
    fallbackConfigured: Boolean(fb),
    fallbackPath: fb || null,
    deliveryTimeoutMs: RESULT_DELIVERY_TIMEOUT_MS,
    deliveryBudgetMs: RESULT_DELIVERY_TIMEOUT_MS,
    deadlineContract: "COOPERATIVE_SOFT_DEADLINE",
    deadlineBoundary: { comparator: DEADLINE_BOUNDARY_CONTRACT.comparator, equality: "REACHED", completionStatusAtEquality: "EXCEEDED" },
    reportGraceMs: REPORT_GRACE_MS,
    ...(deliveryStartedAt !== null ? { deliveryStartedAt: new Date(deliveryStartedAt).toISOString() } : {}),
  };
}
/** EXT-R13-09 + EXT-R14-08: fallback 결과 파일 전용 쓰기(1단계 — 작성 시점에 이미 관찰한 사실만 기록).
 *  · 실행 ID(runId)가 담긴 텍스트를 O_CREAT|O_EXCL 로만 신규 생성한다 — 기존 파일(이전 실행 결과·증거)은 절대 덮어쓰지 않는다.
 *  · 백업 파일·완료 기록 경로와 같으면 기록하지 않고 충돌 오류를 돌려준다.
 *  · writeAll(contentWritten) → fsync 파일(fileSynced) → fsync 부모 디렉터리(directorySynced) → 재읽기(readbackVerified)를
 *    각각 독립 단계로 기록한다. written=contentWritten&&fileSynced&&readbackVerified, durable=written&&directorySynced.
 *    부모 디렉터리 fsync 실패는 durable=false 로만 기록한다(파일 내용은 남겨 stderr/운영자 확인에 쓴다).
 *  · 실패 시 이번 호출이 만든 파일만 제거한다. 성공 여부(sha256·bytes·단계별 결과)를 실제 결과로 돌려준다.
 *  · EXT-R15-08: 협력적 마감 — 마감이 지났으면 새 파일 생성에 진입하지 않고, 시작한 단계는 완료 시각을 관찰해
 *    deadlineExceededDuringStage 에 첫 초과 단계를 기록한다. */
function writeFallbackResult(fallbackPathValue, text, absoluteDeadlineAt = null) {
  const info = { configured: Boolean(fallbackPathValue), path: fallbackPathValue || null, created: false,
    contentWritten: false, fileSynced: false, directorySynced: false, readbackVerified: false,
    written: false, durable: false, error: null, errorStage: null, bytes: null, sha256: null, removed: false, dirFsync: null,
    fileFsyncError: null, inode: null,
    contentWrittenAt: null, fileSyncedAt: null, directorySyncedAt: null, readbackVerifiedAt: null,
    deadlineExceededDuringStage: null };
  if (!fallbackPathValue) return info;
  const resolved = resolvePath(fallbackPathValue);
  const forbidden = new Map();
  if (backupPath) {
    forbidden.set(resolvePath(backupPath), "BACKUP");
    forbidden.set(resolvePath(`${backupPath}.committed.json`), "COMMIT_RECORD");
  }
  if (forbidden.has(resolved)) {
    info.error = `FALLBACK_PATH_CONFLICTS_${forbidden.get(resolved)}`;
    return info;
  }
  const noteDeadline = (stage) => {
    if (info.deadlineExceededDuringStage === null && absoluteDeadlineAt !== null && deadlineReachedAt(nowMs(), absoluteDeadlineAt)) {
      info.deadlineExceededDuringStage = stage;
    }
  };
  if (absoluteDeadlineAt !== null && deadlineReachedAt(nowMs(), absoluteDeadlineAt)) {
    info.error = "DELIVERY_TIMEOUT"; info.errorStage = "ENTRY_BEFORE_CREATE";
    info.deadlineExceededDuringStage = "BEFORE_CREATE";
    return info;
  }
  const bytes = Buffer.from(text, "utf8");
  const tokens = TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean);
  let fd = null;
  let created = false;
  let stage = "OPEN_CREATE";
  try {
    try {
      fd = openSync(fallbackPathValue, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_EXCL, 0o600);
      created = true;
      info.created = true;
      try { const st = fstatSync(fd); info.inode = { dev: st.dev, ino: st.ino }; } catch {}
    } catch (error) {
      info.error = error && error.code === "EEXIST" ? "FALLBACK_EXISTS" : `FALLBACK_OPEN_FAILED:${error?.code ?? "ERR"}`;
      info.errorStage = "OPEN_CREATE";
      return info;
    }
    if (tokens.includes("result-fallback-enospc")) {
      writeSync(fd, bytes, 0, Math.floor(bytes.length / 2));
      const e = new Error("fault injected: ENOSPC during result fallback write");
      e.code = "ENOSPC";
      throw e;
    }
    stage = "WRITE";
    writeAllSyncFd(fd, bytes, RESULT_DELIVERY_TIMEOUT_MS, absoluteDeadlineAt);
    info.contentWritten = true; info.contentWrittenAt = nowMs(); noteDeadline("WRITE");
    stage = "FILE_FSYNC";
    if (tokens.includes("result-fallback-filefsync-fail")) {
      const e = new Error("fault injected: file fsync failure during result fallback write");
      e.code = "EIO"; throw e;
    }
    const fbSyncDelay = testFaultDelayMs("result-fallback-fsync-delay");
    if (fbSyncDelay > 0) delaySyncMs(fbSyncDelay);
    try { fsyncSync(fd); info.fileSynced = true; info.fileSyncedAt = nowMs(); noteDeadline("FILE_FSYNC"); }
    catch (error) { info.fileFsyncError = error?.code ?? String(error?.message ?? error); throw error; }
    closeSync(fd);
    fd = null;
    stage = "DIRECTORY_FSYNC";
    try {
      const dfd = openSync(dirname(fallbackPathValue), "r");
      try {
        if (tokens.includes("result-fallback-dirfsync-fail")) {
          const e = new Error("fault injected: directory fsync failure during result fallback write");
          e.code = "EIO"; throw e;
        }
        fsyncSync(dfd); info.dirFsync = "ok"; info.directorySynced = true; info.directorySyncedAt = nowMs(); noteDeadline("DIRECTORY_FSYNC");
      } catch (error) { info.dirFsync = `ERR:${error?.code ?? "ERR"}`; info.directorySynced = false; noteDeadline("DIRECTORY_FSYNC"); }
      finally { closeSync(dfd); }
    } catch (error) { info.dirFsync = `OPEN_ERR:${error?.code ?? "ERR"}`; info.directorySynced = false; }
    stage = "READBACK";
    const readBack = readFileSync(fallbackPathValue);
    if (!readBack.equals(bytes)) {
      const e = new Error("result fallback read-back verification failed: bytes differ from written content");
      e.code = "FALLBACK_READBACK_MISMATCH";
      throw e;
    }
    info.readbackVerified = true; info.readbackVerifiedAt = nowMs(); noteDeadline("READBACK");
    info.written = info.contentWritten && info.fileSynced && info.readbackVerified;
    info.durable = info.written && info.directorySynced;
    info.bytes = bytes.length;
    info.sha256 = sha256Hex(text);
    return info;
  } catch (error) {
    if (fd !== null) { try { closeSync(fd); } catch {} }
    if (created) {
      try { unlinkSync(fallbackPathValue); info.removed = true; } catch { info.removed = false; }
    }
    info.written = false;
    info.durable = false;
    info.contentWritten = false;
    info.fileSynced = false;
    info.readbackVerified = false;
    info.error = error?.code ?? String(error?.message ?? error);
    info.errorStage = stage;
    return info;
  }
}
/** EXT-R14-08 2단계 + EXT-R15-07: 1단계 fallback 스냅샷은 아직 일어나지 않은 사실을 선기록하지 않는다(PENDING/null).
 *  전달 단계 종료 뒤 실제 관찰값으로 최종 스냅샷을 **원자적 교체**한다 — 제자리 덮어쓰기는 부분 쓰기 실패 시
 *  1단계 증거를 혼합 손상시키므로 금지한다.
 *    같은 디렉터리 임시 파일(O_CREAT|O_EXCL) → 전체 기록 → 방어적 ftruncate → fsync → 임시 파일 재읽기 대조 →
 *    대상 inode 재확인(이번 실행이 만든 1단계 파일인지) → rename(2) 원자 교체 → 교체 후 디렉터리 fsync → 교체 후 재읽기.
 *  rename 전 어느 단계에서 실패하든 임시 파일만 제거하고 1단계 PENDING 스냅샷을 그대로 보존한다.
 *  최종화 성공 여부·교체 후 내구성은 이 함수의 반환값으로만 알 수 있으며, 교체된 스냅샷 자신 안에는 기록되지 않는다
 *  (호출자가 교체 뒤 별도 receipt 파일과 stderr 마커에 사후 관찰값으로 기록한다 — 자기 인증 금지). */
function finalizeFallbackResult(fallbackPathValue, text, fallbackInfo, absoluteDeadlineAt = null) {
  const startedAtMs = nowMs();
  const expectedInode = fallbackInfo?.inode ? { dev: fallbackInfo.inode.dev, ino: fallbackInfo.inode.ino } : null;
  const info = { attempted: true, strategy: "TEMP_FILE_WRITE_FSYNC_READBACK_INODE_RECHECK_RENAME_ATOMIC_REPLACE",
    tempPath: null, tempCreated: false, tempRemoved: false,
    contentWritten: false, fileSynced: false, truncateVerified: false, readbackVerified: false,
    renameAttempted: false, replaced: false, replacedAt: null,
    directorySyncedAfterReplace: false, directorySyncError: null,
    postReplaceReadbackVerified: false, postReplaceReadbackStatus: "NOT_ATTEMPTED", postReplaceReadbackError: null,
    postReplaceBytes: null, postReplaceSha256: null,
    bytes: null, sha256: null, error: null, errorStage: null, deadlineExceededDuring: null,
    contentWrittenAt: null, fileSyncedAt: null, readbackVerifiedAt: null,
    startedAt: startedAtMs, completedAt: null,
    // EXT-R16-05: 최초 대상 신원 검사와 교체 직전 마지막 대상 신원 검사를 분리한다(단일 불리언 targetInodeRechecked 제거).
    identityChecks: {
      contract: "INITIAL_AND_PRE_REPLACE_SEPARATE",
      allowedStates: [...IDENTITY_CHECK_STATES],
      initialTargetIdentity: "NOT_ATTEMPTED",
      preReplaceTargetIdentity: "NOT_ATTEMPTED",
      initial: { state: "NOT_ATTEMPTED", checkedAt: null, expected: expectedInode, observed: null, error: null },
      preReplace: { state: "NOT_ATTEMPTED", checkedAt: null, expected: expectedInode, observed: null, error: null },
    } };
  if (!fallbackPathValue || !fallbackInfo || fallbackInfo.created !== true || fallbackInfo.written !== true) {
    info.attempted = false;
    info.completedAt = nowMs();
    return info;
  }
  const bytes = Buffer.from(text, "utf8");
  const textSha = sha256Bytes(bytes);
  info.bytes = bytes.length;
  info.sha256 = textSha;
  const tokens = TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean);
  const noteDeadline = (stageName) => {
    if (info.deadlineExceededDuring === null && absoluteDeadlineAt !== null && deadlineReachedAt(nowMs(), absoluteDeadlineAt)) {
      info.deadlineExceededDuring = stageName;
    }
  };
  const setIdentity = (which, state, observed, error) => {
    const key = which === "initial" ? "initial" : "preReplace";
    info.identityChecks[key] = { state, checkedAt: nowMs(), expected: expectedInode, observed: observed ?? null, error: error ?? null };
    if (which === "initial") info.identityChecks.initialTargetIdentity = state;
    else info.identityChecks.preReplaceTargetIdentity = state;
  };
  let stage = "ENTRY";
  let fd = null;
  let renamed = false;
  let tempCreated = false;
  const tempPath = `${fallbackPathValue}.r16-${EXECUTION_ID}.finalize.tmp`;
  try {
    // 마감 뒤에는 새 전달 I/O 단계(최종화)에 진입하지 않는다 — 1단계 PENDING 스냅샷을 그대로 둔다.
    if (absoluteDeadlineAt !== null && deadlineReachedAt(nowMs(), absoluteDeadlineAt)) {
      info.deadlineExceededDuring = "BEFORE_ENTRY";
      const e = new Error("result fallback finalize skipped: delivery deadline already reached"); e.code = "DELIVERY_TIMEOUT"; throw e;
    }
    // ── ① 최초 대상 신원 검사(교체 단계 진입 전) ──
    stage = "TARGET_IDENTITY_RECHECK";
    let targetStat = null; let statErr = null;
    try { targetStat = statSync(fallbackPathValue); } catch (error) { statErr = error; }
    if (statErr) {
      setIdentity("initial", "UNAVAILABLE", null, statErr?.code ?? "ERR");
      info.errorStage = "TARGET_STAT_FAILED";
      const e = new Error(`finalize target stat failed: ${statErr?.code ?? "ERR"}`); e.code = `FINALIZE_TARGET_STAT_FAILED:${statErr?.code ?? "ERR"}`; throw e;
    }
    const initialObserved = tokens.includes("result-finalize-initial-target-changed")
      ? { dev: targetStat.dev, ino: targetStat.ino + 1 } // 시험 주입: 다른 inode 관측
      : { dev: targetStat.dev, ino: targetStat.ino };
    if (expectedInode === null) {
      setIdentity("initial", "UNAVAILABLE", initialObserved, "EXPECTED_INODE_UNAVAILABLE");
      const e = new Error("finalize target identity unavailable — stage-1 inode not observed at creation"); e.code = "FINALIZE_TARGET_IDENTITY_UNAVAILABLE"; throw e;
    }
    if (initialObserved.dev !== expectedInode.dev || initialObserved.ino !== expectedInode.ino) {
      setIdentity("initial", "MISMATCHED", initialObserved, null);
      const e = new Error("finalize target inode changed — 이번 실행이 만든 1단계 파일이 아니다"); e.code = "FINALIZE_TARGET_CHANGED"; throw e;
    }
    setIdentity("initial", "MATCHED", initialObserved, null);
    stage = "TEMP_OPEN_CREATE";
    info.tempPath = tempPath;
    fd = openSync(tempPath, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_EXCL, 0o600);
    tempCreated = true; info.tempCreated = true;
    stage = "TEMP_WRITE";
    if (tokens.includes("result-finalize-write-enospc")) {
      writeSync(fd, bytes, 0, Math.max(1, Math.floor(bytes.length / 2)));
      const e = new Error("fault injected: ENOSPC during finalize temp write"); e.code = "ENOSPC"; throw e;
    }
    writeAllSyncFd(fd, bytes, RESULT_DELIVERY_TIMEOUT_MS, absoluteDeadlineAt);
    info.contentWritten = true; info.contentWrittenAt = nowMs(); noteDeadline("TEMP_WRITE");
    stage = "TEMP_TRUNCATE";
    if (tokens.includes("result-finalize-truncate-fail")) {
      const e = new Error("fault injected: ftruncate failure on finalize temp file"); e.code = "EIO"; throw e;
    }
    ftruncateSync(fd, bytes.length);
    info.truncateVerified = true;
    stage = "TEMP_FSYNC";
    if (tokens.includes("result-finalize-fsync-fail")) {
      const e = new Error("fault injected: fsync failure on finalize temp file"); e.code = "EIO"; throw e;
    }
    const finSyncDelay = testFaultDelayMs("result-finalize-fsync-delay");
    if (finSyncDelay > 0) delaySyncMs(finSyncDelay);
    fsyncSync(fd);
    info.fileSynced = true; info.fileSyncedAt = nowMs();
    closeSync(fd); fd = null;
    // EXT-R15-08: 동기 fsync 가 마감을 넘겨 완료됐다면 다음 단계(rename)로 진입하지 않고 초과를 기록한다.
    if (absoluteDeadlineAt !== null && deadlineReachedAt(nowMs(), absoluteDeadlineAt)) {
      info.deadlineExceededDuring = "TEMP_FSYNC";
      const e = new Error("finalize aborted after temp fsync: delivery deadline exceeded during sync"); e.code = "DELIVERY_TIMEOUT"; throw e;
    }
    stage = "TEMP_READBACK";
    if (tokens.includes("result-finalize-readback-mismatch")) {
      const e = new Error("fault injected: finalize temp read-back mismatch"); e.code = "FALLBACK_READBACK_MISMATCH"; throw e;
    }
    const tempReadBack = readFileSync(tempPath);
    if (!tempReadBack.equals(bytes)) {
      const e = new Error("finalize temp read-back verification failed"); e.code = "FALLBACK_READBACK_MISMATCH"; throw e;
    }
    info.readbackVerified = true; info.readbackVerifiedAt = nowMs(); noteDeadline("TEMP_READBACK");
    // ── ② 교체 직전 마지막 대상 신원 검사(rename 직전) ──
    stage = "TARGET_IDENTITY_RECHECK_BEFORE_RENAME";
    let recheck = null; let recheckErr = null;
    if (tokens.includes("result-finalize-prerename-stat-fail")) {
      const e = new Error("fault injected: EIO during pre-rename target identity stat"); e.code = "EIO"; recheckErr = e;
    } else {
      try { recheck = statSync(fallbackPathValue); } catch (error) { recheckErr = error; }
    }
    if (recheckErr) {
      setIdentity("preReplace", "UNAVAILABLE", null, recheckErr?.code ?? "ERR");
      const e = new Error(`finalize pre-rename target identity stat failed: ${recheckErr?.code ?? "ERR"}`); e.code = `FINALIZE_TARGET_STAT_FAILED:${recheckErr?.code ?? "ERR"}`; throw e;
    }
    const preObserved = tokens.includes("result-finalize-prerename-target-changed")
      ? { dev: recheck.dev, ino: recheck.ino + 1 } // 시험 주입: 다른 inode 관측
      : { dev: recheck.dev, ino: recheck.ino };
    if (expectedInode === null) {
      setIdentity("preReplace", "UNAVAILABLE", preObserved, "EXPECTED_INODE_UNAVAILABLE");
      const e = new Error("finalize pre-rename target identity unavailable"); e.code = "FINALIZE_TARGET_IDENTITY_UNAVAILABLE"; throw e;
    }
    if (preObserved.dev !== expectedInode.dev || preObserved.ino !== expectedInode.ino) {
      setIdentity("preReplace", "MISMATCHED", preObserved, null);
      const e = new Error("finalize target inode changed before rename"); e.code = "FINALIZE_TARGET_CHANGED"; throw e;
    }
    setIdentity("preReplace", "MATCHED", preObserved, null);
    if (absoluteDeadlineAt !== null && deadlineReachedAt(nowMs(), absoluteDeadlineAt)) {
      info.deadlineExceededDuring = "BEFORE_RENAME";
      const e = new Error("finalize aborted before rename: delivery deadline exceeded"); e.code = "DELIVERY_TIMEOUT"; throw e;
    }
    stage = "RENAME_ATOMIC_REPLACE";
    info.renameAttempted = true;
    if (tokens.includes("result-finalize-rename-fail")) {
      const e = new Error("fault injected: rename failure during finalize"); e.code = "EIO"; throw e;
    }
    renameSync(tempPath, fallbackPathValue);
    renamed = true; info.replaced = true; info.replacedAt = nowMs();
    // 이하 재읽기·디렉터리 fsync 는 교체된 새 스냅샷을 관찰하는 단계다(실패해도 새 스냅샷 내용은 이미 온전하다).
    stage = "DIRECTORY_FSYNC_AFTER_REPLACE";
    try {
      const dfd = openSync(dirname(fallbackPathValue), "r");
      try {
        if (tokens.includes("result-finalize-dirfsync-fail")) {
          const e = new Error("fault injected: directory fsync failure after finalize replace"); e.code = "EIO"; throw e;
        }
        fsyncSync(dfd); info.directorySyncedAfterReplace = true;
      } catch (error) { info.directorySyncError = error?.code ?? "ERR"; info.directorySyncedAfterReplace = false; }
      finally { closeSync(dfd); }
    } catch (error) { info.directorySyncError = `OPEN_ERR:${error?.code ?? "ERR"}`; info.directorySyncedAfterReplace = false; }
    stage = "POST_REPLACE_READBACK";
    if (tokens.includes("result-finalize-postreadback-mismatch")) {
      // 시험 주입: 재읽기가 예상과 다른 바이트를 돌려준 상황 — 실제로 읽은(변조된) 버퍼의 원시 바이트 지문을 관측값으로 남긴다.
      const corrupt = Buffer.from(bytes); corrupt[corrupt.length - 1] = corrupt[corrupt.length - 1] ^ 0x01;
      info.postReplaceBytes = corrupt.length;
      info.postReplaceSha256 = sha256Bytes(corrupt);
      info.postReplaceReadbackVerified = false;
      info.postReplaceReadbackStatus = "MISMATCH";
      info.postReplaceReadbackError = "FALLBACK_POST_REPLACE_READBACK_MISMATCH";
      info.error = "FALLBACK_POST_REPLACE_READBACK_MISMATCH"; info.errorStage = stage;
    } else if (tokens.includes("result-finalize-postreadback-eio")) {
      info.postReplaceReadbackVerified = false;
      info.postReplaceReadbackStatus = "UNAVAILABLE";
      info.postReplaceReadbackError = "EIO";
      info.error = "POST_REPLACE_READBACK_FAILED:EIO"; info.errorStage = stage;
    } else {
      try {
        const after = readFileSync(fallbackPathValue);
        info.postReplaceBytes = after.length;
        info.postReplaceSha256 = sha256Bytes(after);
        info.postReplaceReadbackVerified = after.equals(bytes);
        if (info.postReplaceReadbackVerified) {
          info.postReplaceReadbackStatus = "MATCH";
        } else {
          info.postReplaceReadbackStatus = "MISMATCH";
          info.postReplaceReadbackError = "FALLBACK_POST_REPLACE_READBACK_MISMATCH";
          info.error = "FALLBACK_POST_REPLACE_READBACK_MISMATCH"; info.errorStage = stage;
        }
      } catch (error) {
        info.postReplaceReadbackVerified = false;
        info.postReplaceReadbackStatus = "UNAVAILABLE";
        info.postReplaceReadbackError = error?.code ?? "ERR";
        info.error = `POST_REPLACE_READBACK_FAILED:${error?.code ?? "ERR"}`; info.errorStage = stage;
      }
    }
    info.completedAt = nowMs();
    return info;
  } catch (error) {
    if (fd !== null) { try { closeSync(fd); } catch {} }
    if (tempCreated && !renamed) {
      try { unlinkSync(tempPath); info.tempRemoved = true; } catch { info.tempRemoved = false; }
    }
    if (info.error === null) info.error = error?.code ?? String(error?.message ?? error);
    if (info.errorStage === null) info.errorStage = stage;
    noteDeadline(stage);
    info.completedAt = nowMs();
    return info;
  }
}
/** EXT-R16-04: receipt 스냅샷 관측 구조 — 예상(intended)과 실제 디스크 관측(disk), 교체 전 1단계 스냅샷 관측(provisional)을 분리한다.
 *  · 예상값(준비한 최종 문자열의 원시 바이트 지문)과 실제 관측값(디스크에서 읽은 원시 바이트 지문)은 서로 다른 필드에만 기록한다.
 *  · 재읽기 실패/미시도 시 observedSha256 은 null 이며 예상값으로 채우지 않는다.
 *  · 교체 전 실패 시 provisional 관측은 "대상이 이번 실행의 1단계 파일임을 신원 검사로 확인한 경우"에만 직접 재읽기로 판정한다.
 *    신원이 MISMATCHED/UNAVAILABLE 이면 observedSha256=null·readbackStatus=UNKNOWN — 기존 스냅샷 보존을 임의 확정하지 않는다. */
function buildSnapshotObservation({ intendedSha256, intendedBytes, finalizeInfo, provisionalExpectedSha256, fallbackPathValue, stage1Inode }) {
  const replaced = finalizeInfo?.replaced === true;
  const disk = {
    replacementObserved: replaced,
    observedSha256: null, observedBytes: null,
    readbackStatus: "NOT_ATTEMPTED", readbackError: null,
    observationMethod: "NOT_ATTEMPTED_REPLACEMENT_NOT_OBSERVED",
  };
  if (replaced) {
    disk.readbackStatus = finalizeInfo.postReplaceReadbackStatus ?? "UNAVAILABLE";
    disk.readbackError = finalizeInfo.postReplaceReadbackError ?? null;
    disk.observationMethod = "RAW_BYTE_REREAD_AFTER_REPLACE";
    if (disk.readbackStatus === "MATCH" || disk.readbackStatus === "MISMATCH") {
      disk.observedSha256 = finalizeInfo.postReplaceSha256 ?? null;
      disk.observedBytes = finalizeInfo.postReplaceBytes ?? null;
    } else {
      disk.observedSha256 = null; disk.observedBytes = null;
    }
  }
  const provisional = {
    expectedSha256: provisionalExpectedSha256 ?? null,
    observedSha256: null, observedBytes: null,
    readbackStatus: "NOT_ATTEMPTED", identityVerified: null, error: null,
    observationMethod: "NOT_ATTEMPTED",
  };
  const ic = finalizeInfo?.identityChecks ?? {};
  const initial = ic.initialTargetIdentity ?? "NOT_ATTEMPTED";
  const pre = ic.preReplaceTargetIdentity ?? "NOT_ATTEMPTED";
  if (replaced) {
    provisional.observationMethod = "REPLACED_BY_FINAL_SNAPSHOT";
    provisional.identityVerified = initial === "MATCHED" && pre === "MATCHED";
  } else if (provisionalExpectedSha256 && finalizeInfo?.attempted === true) {
    // 최종화 신원 검사가 MISMATCHED/UNAVAILABLE 이면 그 관측을 뒤집지 않는다 — 기존 스냅샷 보존을 확정하지 않는다(UNKNOWN).
    const identityNegative = ["MISMATCHED", "UNAVAILABLE"].includes(initial) || ["MISMATCHED", "UNAVAILABLE"].includes(pre);
    if (identityNegative) {
      provisional.readbackStatus = "UNKNOWN";
      provisional.identityVerified = false;
      provisional.observationMethod = "SKIPPED_TARGET_IDENTITY_NOT_CONFIRMED";
    } else {
      // 최종화가 교체 단계에 이르지 못한 경우(BEFORE_ENTRY 등)에도 관측 시점의 대상을 1단계 파일 inode 와 직접 대조한 뒤에만 재읽기 판정한다.
      let st = null; let statErr = null;
      try { st = statSync(fallbackPathValue); } catch (error) { statErr = error; }
      const inodeConfirmed = Boolean(st && stage1Inode && st.dev === stage1Inode.dev && st.ino === stage1Inode.ino);
      if (statErr || !inodeConfirmed) {
        provisional.readbackStatus = "UNKNOWN";
        provisional.identityVerified = false;
        provisional.observationMethod = "SKIPPED_TARGET_IDENTITY_NOT_CONFIRMED";
        provisional.error = statErr ? (statErr?.code ?? "ERR") : (stage1Inode ? "STAGE1_INODE_MISMATCH_AT_OBSERVATION" : "STAGE1_INODE_UNAVAILABLE");
      } else {
        provisional.identityVerified = true;
        provisional.observationMethod = "DIRECT_REREAD_AFTER_FINALIZE_DID_NOT_REPLACE";
        try {
          const current = readFileSync(fallbackPathValue);
          provisional.observedBytes = current.length;
          provisional.observedSha256 = sha256Bytes(current);
          provisional.readbackStatus = provisional.observedSha256 === provisionalExpectedSha256 ? "MATCH" : "MISMATCH";
        } catch (error) {
          provisional.readbackStatus = "UNAVAILABLE";
          provisional.observedSha256 = null; provisional.observedBytes = null;
          provisional.error = error?.code ?? "ERR";
        }
      }
    }
  }
  return {
    schema: "d03-rollback-guard-snapshot-observation-v1",
    intended: { phase: "FINAL_AFTER_DELIVERY", sha256: intendedSha256, bytes: intendedBytes },
    disk, provisional,
    allowedReadbackStatuses: [...SNAPSHOT_READBACK_STATUSES],
    selfCertified: false,
    externalVerificationRequired: true,
    observationRules: "INTENDED_AND_DISK_OBSERVED_SEPARATE; OBSERVED_SHA_NULL_WHEN_UNOBSERVED; RAW_BYTES_HASH; PROVISIONAL_NOT_ASSUMED_WHEN_IDENTITY_UNCONFIRMED",
  };
}
/** EXT-R15-07 + EXT-R15-08: 최종화·완료 관측 receipt — 스냅샷 자신이 자기 완료·내구성을 인증하지 않도록,
 *  원자적 교체(또는 실패) 뒤의 관찰값과 완료 시각·전체 경과·마감 상태를 교체 대상과 별도 파일에 기록한다.
 *  O_CREAT|O_EXCL 신규 파일(이전 실행 receipt 덮어쓰기 금지) — 쓰기·fsync·재읽기·디렉터리 fsync 단계별 관찰값을 반환한다.
 *  마감 초과 보고용이므로 호출자가 넘긴 reportDeadlineAt(예산 + REPORT_GRACE_MS) 안에서만 시도한다. */
function writeFinalizationReceipt(receiptPathValue, payloadObj, reportDeadlineAt = null) {
  const info = { attempted: false, path: receiptPathValue || null, created: false, contentWritten: false,
    fileSynced: false, directorySynced: false, readbackVerified: false, written: false, error: null, errorStage: null,
    bytes: null, sha256: null, inode: null, removed: false };
  if (!receiptPathValue) return info;
  info.attempted = true;
  const bytes = Buffer.from(JSON.stringify(payloadObj) + "\n", "utf8");
  const tokens = TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean);
  let fd = null; let created = false; let stage = "ENTRY";
  try {
    if (reportDeadlineAt !== null && nowMs() >= reportDeadlineAt) {
      const e = new Error("receipt report skipped: report grace deadline reached"); e.code = "DELIVERY_TIMEOUT"; throw e;
    }
    stage = "OPEN_CREATE";
    fd = openSync(receiptPathValue, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_EXCL, 0o600);
    created = true; info.created = true;
    try { const st = fstatSync(fd); info.inode = { dev: st.dev, ino: st.ino }; } catch {}
    stage = "WRITE";
    if (tokens.includes("result-receipt-write-enospc")) {
      writeSync(fd, bytes, 0, Math.max(1, Math.floor(bytes.length / 2)));
      const e = new Error("fault injected: ENOSPC during receipt write"); e.code = "ENOSPC"; throw e;
    }
    writeAllSyncFd(fd, bytes, RESULT_DELIVERY_TIMEOUT_MS, reportDeadlineAt);
    info.contentWritten = true;
    stage = "FSYNC";
    if (tokens.includes("result-receipt-fsync-fail")) {
      const e = new Error("fault injected: fsync failure during receipt write"); e.code = "EIO"; throw e;
    }
    fsyncSync(fd); info.fileSynced = true;
    closeSync(fd); fd = null;
    stage = "DIRECTORY_FSYNC";
    try {
      const dfd = openSync(dirname(receiptPathValue), "r");
      try { fsyncSync(dfd); info.directorySynced = true; } catch { info.directorySynced = false; }
      finally { closeSync(dfd); }
    } catch { info.directorySynced = false; }
    stage = "READBACK";
    if (tokens.includes("result-receipt-readback-mismatch")) {
      const e = new Error("fault injected: receipt read-back mismatch"); e.code = "FALLBACK_READBACK_MISMATCH"; throw e;
    }
    const rb = readFileSync(receiptPathValue);
    if (!rb.equals(bytes)) { const e = new Error("receipt read-back verification failed"); e.code = "FALLBACK_READBACK_MISMATCH"; throw e; }
    info.readbackVerified = true;
    info.written = info.contentWritten && info.fileSynced && info.readbackVerified;
    info.bytes = bytes.length; info.sha256 = sha256Hex(JSON.stringify(payloadObj) + "\n");
    return info;
  } catch (error) {
    if (fd !== null) { try { closeSync(fd); } catch {} }
    if (created) { try { unlinkSync(receiptPathValue); info.removed = true; } catch { info.removed = false; } }
    info.written = false; info.contentWritten = false; info.fileSynced = false; info.readbackVerified = false;
    info.error = error?.code ?? String(error?.message ?? error);
    info.errorStage = stage;
    return info;
  }
}
let finalResultEmitted = false;
const out = (obj, code) => {
  const exitCode = Number.isInteger(code) ? code : 1;
  let payloadInput = { ...obj, runId: obj?.runId ?? EXECUTION_ID };
  // EXT-R13-07 시험 전용: 상태 계약 모순 조합 주입(정상 경로에서는 TEST_FAULT 에 해당 토큰이 없어 동작하지 않는다).
  const faultTokens = TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean);
  const scFault = faultTokens.find((t) => t.startsWith("state-contract-corrupt:"));
  if (scFault) payloadInput = injectStateContractContradiction(payloadInput, scFault.slice("state-contract-corrupt:".length));
  // EXT-R14-09 + EXT-R15-08: 결과 전달 전체의 단일 벽시계 예산 — stdout·fallback·stderr·최종화·마커가 이 예산을
  //   협력적 소프트 마감으로 공유한다. 마감 뒤에는 새 전달 I/O 단계에 진입하지 않는다.
  const deliveryStartedAt = nowMs();
  const deliveryDeadlineAt = deliveryStartedAt + RESULT_DELIVERY_TIMEOUT_MS;
  // 시험 전용(EXT-R16-05 / RB-184): 경계 정확히 동일 시각 시험 — 전달 시작 직후 시계를 마감 시각으로 고정한다.
  if (hasFaultToken("delivery-clock-pin-at-deadline")) testClockPinnedAtMs = deliveryDeadlineAt;
  // 직렬화는 플래그 설정 전에 수행한다 — 직렬화 예외(시험 주입 포함)가 나면 호출자의 catch 가 다시 out() 으로 보고할 수 있어야 한다.
  const contracted = applyStateContract(payloadInput, exitCode);
  let effectiveCode = exitCode;
  let exitCodeEnforcedByState = false;
  if (contracted.stateContractValid !== true && effectiveCode === 0) {
    effectiveCode = 1; // 상태 계약 위반: 정상 종료(0) 금지.
    exitCodeEnforcedByState = true;
  }
  // stdout 채널은 전체 예산의 일부만 쓰고 나머지를 fallback·stderr·최종화를 위해 남긴다(채널별 하위 마감 vs 전체 마감 분리).
  const stdoutDeadlineAt = deliveryStageDeadline(deliveryDeadlineAt, DELIVERY_STDOUT_BUDGET_SHARE);
  const stdoutDeadlineMs = Math.max(0, stdoutDeadlineAt - deliveryStartedAt);
  // EXT-R15-08: stdout 1차 JSON 은 stdout 쓰기가 끝나기 전에 직렬화된다 — 완료 시각·전체 경과·마감 상태는 이 시점에
  //   관측할 수 없으므로 0/false 로 지어내지 않고 null/UNKNOWN_AT_STDOUT_SNAPSHOT 으로 둔다. 실측한 snapshotAt 과
  //   elapsedUntilSnapshotMs 만 기록한다. 완료 관측은 교체 뒤 receipt·stderr 마커에만 사후 기록된다.
  const stdoutSnapshotAtMs = nowMs();
  const primaryPayload = {
    ...contracted,
    exitCode: effectiveCode,
    ...(exitCodeEnforcedByState ? { stateContractEnforcedExitCode: effectiveCode, stateContractOriginalExitCode: exitCode } : {}),
    resultDelivery: {
      ...resultDeliveryBase(deliveryStartedAt), channel: "stdout",
      snapshotPhase: "PRIMARY_SNAPSHOT_BEFORE_STDOUT_WRITE",
      snapshotAt: new Date(stdoutSnapshotAtMs).toISOString(),
      elapsedUntilSnapshotMs: stdoutSnapshotAtMs - deliveryStartedAt,
      deliveryDeadlineAt: new Date(deliveryDeadlineAt).toISOString(),
      stdoutDeadlineMs,
      deliveryElapsedMs: null,
      deliveryDeadlineExceeded: null,
      completedAt: null,
      totalDeliveryElapsedMs: null,
      deadlineStatus: "UNKNOWN_AT_STDOUT_SNAPSHOT",
      completionObservation: "NOT_OBSERVABLE_BEFORE_STDOUT_WRITE_COMPLETES",
    },
  };
  const text = JSON.stringify(primaryPayload) + "\n";
  if (finalResultEmitted) return process.exit(effectiveCode);
  finalResultEmitted = true;
  const bytes = Buffer.from(text, "utf8");
  try {
    writeAllSyncFd(1, bytes, RESULT_DELIVERY_TIMEOUT_MS, stdoutDeadlineAt);
  } catch (error) {
    // 출력 채널 장애: 같은 결과 JSON 을 전용 fallback 파일과 stderr 에 보존한다.
    // EXT-R13-09 + EXT-R14-08 + EXT-R14-09 + EXT-R15-07·08: 모든 단계가 같은 전달 예산 안에서 실행되고, fallback 파일은
    //   1단계(PENDING 스냅샷) → 전달 관찰 → 2단계(원자적 교체 + 별도 receipt) 순서로만 사실을 기록한다.
    const reason = error?.code ?? String(error?.message ?? error);
    const stdoutObserved = error?.completionObserved ?? null;
    const fbPath = process.env.ROLLBACK_GUARD_RESULT_FALLBACK || null;
    const baseDelivery = resultDeliveryBase(deliveryStartedAt);
    const receiptPathForRun = fbPath ? `${fbPath}.${EXECUTION_ID}.receipt.json` : null;
    let fallback = { configured: Boolean(fbPath), path: fbPath || null, created: false, written: false, durable: false,
      contentWritten: false, fileSynced: false, directorySynced: false, readbackVerified: false,
      error: null, errorStage: null, bytes: null, sha256: null, removed: false, dirFsync: null, inode: null,
      contentWrittenAt: null, fileSyncedAt: null, directorySyncedAt: null, readbackVerifiedAt: null,
      deadlineExceededDuringStage: null };
    const stdoutCompletionFields = {
      stdoutBytesWritten: stdoutObserved ? stdoutObserved.bytesWritten : null,
      stdoutBytesExpected: stdoutObserved ? stdoutObserved.bytesExpected : null,
      stdoutWriteCompletedAt: stdoutObserved && typeof stdoutObserved.writeCompletedAt === "number"
        ? new Date(stdoutObserved.writeCompletedAt).toISOString() : null,
      stdoutCompletedAfterDeadline: stdoutObserved ? stdoutObserved.completedAfterDeadline === true : null,
      stdoutWriteStage: stdoutObserved ? (stdoutObserved.stage ?? null) : null,
    };
    if (fbPath) {
      // 1단계: 아직 일어나지 않은 stderr 성공·전달·내구성을 선기록하지 않는다 — 미수행 단계는 PENDING/null.
      const provisionalSnapshotAt = nowMs();
      const provisionalElapsed = provisionalSnapshotAt - deliveryStartedAt;
      const provisionalFbPayload = {
        ...primaryPayload,
        resultDelivery: {
          ...baseDelivery, channel: "stderr+fallback", snapshotPhase: "PROVISIONAL_BEFORE_VERIFICATION",
          snapshotAt: new Date(provisionalSnapshotAt).toISOString(),
          elapsedUntilSnapshotMs: provisionalElapsed,
          deliveryDeadlineAt: new Date(deliveryDeadlineAt).toISOString(),
          stdoutAttempted: true, stdoutWritten: false, stdoutError: reason, stdoutDeadlineMs,
          ...stdoutCompletionFields,
          stderrAttempted: false, stderrWritten: null, stderrError: null, stderrDelivery: "PENDING",
          fallbackAttempted: true, fallbackWritten: null, fallbackError: null,
          fallbackContentWritten: "PENDING", fallbackFileSynced: "PENDING",
          fallbackDirectorySynced: "PENDING", fallbackReadbackVerified: "PENDING",
          delivered: null, durable: null, durableScope: "PROVISIONAL_SNAPSHOT_AFTER_STAGE1_WRITE",
          exitCode: effectiveCode,
          deliveryElapsedMs: provisionalElapsed,
          deliveryDeadlineExceeded: deadlineReachedAt(provisionalSnapshotAt, deliveryDeadlineAt),
          deadlineStatus: deadlineReachedAt(provisionalSnapshotAt, deliveryDeadlineAt) ? "EXCEEDED_AT_SNAPSHOT" : "WITHIN_BUDGET_AT_SNAPSHOT",
          completedAt: null, totalDeliveryElapsedMs: null,
          finalizationSelfCertified: false,
          finalizationReceiptPath: receiptPathForRun,
        },
      };
      fallback = writeFallbackResult(fbPath, JSON.stringify(provisionalFbPayload) + "\n", deliveryDeadlineAt);
    }
    const fallbackDurable = Boolean(fallback.written === true && fallback.durable === true);
    const stderrDeadlineAt = deliveryStageDeadline(deliveryDeadlineAt, DELIVERY_STDERR_BUDGET_SHARE);
    const stderrSnapshotAt = nowMs();
    // stderr JSON 은 이 메시지 자체가 stderr 로 도착했을 때만 소비자가 읽는다 — 도착하면 stderr 전달은 성공이다.
    const stderrPayload = {
      ...primaryPayload,
      resultDelivery: {
        ...baseDelivery, channel: "stderr",
        snapshotPhase: "STDERR_SNAPSHOT_BEFORE_STDERR_WRITE",
        snapshotAt: new Date(stderrSnapshotAt).toISOString(),
        elapsedUntilSnapshotMs: stderrSnapshotAt - deliveryStartedAt,
        deliveryDeadlineAt: new Date(deliveryDeadlineAt).toISOString(),
        stdoutAttempted: true, stdoutWritten: false, stdoutError: reason, stdoutDeadlineMs,
        ...stdoutCompletionFields,
        stderrAttempted: true, stderrWritten: true, stderrError: null, stderrDelivery: "DELIVERED",
        fallbackConfigured: Boolean(fbPath), fallbackAttempted: Boolean(fbPath),
        fallbackWritten: fallback.written, fallbackError: fallback.error,
        fallbackContentWritten: fallback.contentWritten, fallbackFileSynced: fallback.fileSynced,
        fallbackDirectorySynced: fallback.directorySynced, fallbackReadbackVerified: fallback.readbackVerified,
        delivered: true, durable: fallbackDurable, durableScope: "PROVISIONAL_SNAPSHOT_AFTER_STAGE1_WRITE", exitCode: effectiveCode,
        deliveryElapsedMs: stderrSnapshotAt - deliveryStartedAt,
        deliveryDeadlineExceeded: deadlineReachedAt(stderrSnapshotAt, deliveryDeadlineAt),
        deadlineStatus: "UNKNOWN_AT_STDERR_SNAPSHOT",
        stderrDeadlineMs: Math.max(0, stderrDeadlineAt - deliveryStartedAt),
        completedAt: null, totalDeliveryElapsedMs: null,
      },
    };
    let stderrWritten = false;
    let stderrError = null;
    let stderrObserved = null;
    try {
      writeAllSyncFd(2, Buffer.from(JSON.stringify(stderrPayload) + "\n", "utf8"), RESULT_DELIVERY_TIMEOUT_MS, stderrDeadlineAt);
      stderrWritten = true;
    } catch (e2) {
      stderrError = e2?.code ?? String(e2?.message ?? e2);
      stderrObserved = e2?.completionObserved ?? null;
    }
    const delivered = stderrWritten || fallback.written;
    // 모든 전달 수단 실패: 정상 종료(0)를 반환하지 않는다(rc 7 = RESULT_DELIVERY_FAILED).
    // 이미 비정상 rc(5·6 등)는 COMMIT 사실을 담고 있으므로 유지한다. rc 7 은 DB 무변경이 아니다 — 자동 재시도 금지·DB 재대조.
    let exitCodeEnforcedByDelivery = false;
    if (!delivered && effectiveCode === 0) { effectiveCode = 7; exitCodeEnforcedByDelivery = true; }
    const snapshotAtFinal = nowMs();
    const elapsedUntilFinalSnapshot = snapshotAtFinal - deliveryStartedAt;
    const observedDelivery = {
      ...baseDelivery, channel: "stderr+fallback", snapshotPhase: "FINAL_AFTER_DELIVERY",
      snapshotAt: new Date(snapshotAtFinal).toISOString(),
      elapsedUntilSnapshotMs: elapsedUntilFinalSnapshot,
      deliveryDeadlineAt: new Date(deliveryDeadlineAt).toISOString(),
      stdoutAttempted: true, stdoutWritten: false, stdoutError: reason, stdoutDeadlineMs,
      ...stdoutCompletionFields,
      stderrAttempted: true, stderrWritten, stderrError, stderrDelivery: stderrWritten ? "DELIVERED" : "FAILED",
      stderrBytesWritten: stderrObserved ? stderrObserved.bytesWritten : null,
      stderrBytesExpected: stderrObserved ? stderrObserved.bytesExpected : null,
      stderrCompletedAfterDeadline: stderrObserved ? stderrObserved.completedAfterDeadline === true : null,
      stderrWriteStage: stderrObserved ? (stderrObserved.stage ?? null) : null,
      stderrDeadlineMs: Math.max(0, stderrDeadlineAt - deliveryStartedAt),
      fallbackConfigured: Boolean(fbPath), fallbackAttempted: Boolean(fbPath),
      fallbackWritten: fallback.written, fallbackError: fallback.error,
      fallbackContentWritten: fallback.contentWritten, fallbackFileSynced: fallback.fileSynced,
      fallbackDirectorySynced: fallback.directorySynced, fallbackReadbackVerified: fallback.readbackVerified,
      fallbackDeadlineExceededDuringStage: fallback.deadlineExceededDuringStage ?? null,
      fallbackStage1Observations: {
        contentWrittenAt: fallback.contentWrittenAt ? new Date(fallback.contentWrittenAt).toISOString() : null,
        fileSyncedAt: fallback.fileSyncedAt ? new Date(fallback.fileSyncedAt).toISOString() : null,
        directorySyncedAt: fallback.directorySyncedAt ? new Date(fallback.directorySyncedAt).toISOString() : null,
        readbackVerifiedAt: fallback.readbackVerifiedAt ? new Date(fallback.readbackVerifiedAt).toISOString() : null,
      },
      delivered, durable: fallbackDurable, durableScope: "PROVISIONAL_SNAPSHOT_AFTER_STAGE1_WRITE",
      exitCode: effectiveCode,
      deliveryElapsedMs: elapsedUntilFinalSnapshot,
      deliveryDeadlineExceeded: deadlineReachedAt(snapshotAtFinal, deliveryDeadlineAt),
      deadlineStatus: deadlineReachedAt(snapshotAtFinal, deliveryDeadlineAt) ? "EXCEEDED_AT_SNAPSHOT" : "WITHIN_BUDGET_AT_SNAPSHOT",
      completedAt: null, totalDeliveryElapsedMs: null,
      finalizationSelfCertified: false,
      finalizationPendingExternalConfirmation: true,
      finalizationReceiptPath: receiptPathForRun,
    };
    // 2단계: 이번 실행이 만든 fallback 파일만 원자적 교체로 실제 관찰값 스냅샷으로 바꾼다.
    //   최종 스냅샷 안에는 최종화 성공(이전의 fallbackFinalized:true 선기록)을 넣지 않는다 — 교체 전에 내용이 확정되기 때문이다.
    let fallbackFinalize = { attempted: false, strategy: null, error: null, errorStage: null, replaced: false,
      directorySyncedAfterReplace: false, postReplaceReadbackVerified: false, tempRemoved: false, deadlineExceededDuring: null };
    let finalSnapshotText = null;
    if (fbPath && fallback.created === true && fallback.written === true) {
      finalSnapshotText = JSON.stringify({ ...primaryPayload, resultDelivery: { ...observedDelivery } }) + "\n";
      fallbackFinalize = finalizeFallbackResult(fbPath, finalSnapshotText, fallback, deliveryDeadlineAt);
    }
    // EXT-R15-07 + EXT-R15-08: 최종화·완료 관측 receipt — 교체(또는 실패) 뒤의 사후 관찰값과 completedAt·전체 경과·
    //   마감 상태를 교체 대상과 별도 파일에 기록한다. 마감 초과 보고이므로 예산 + REPORT_GRACE_MS 안에서 1회 시도한다.
    const deliveryCompletedAt = nowMs();
    const totalDeliveryElapsedMs = deliveryCompletedAt - deliveryStartedAt;
    // EXT-R16-05: 완료 상태도 같은 경계 비교(now >= deadline ⇔ elapsed >= budget)를 쓴다 — 경계 정확히 동일 시각은 EXCEEDED.
    const deliveryDeadlineExceededAtCompletion = deadlineReachedAt(deliveryCompletedAt, deliveryDeadlineAt);
    const deadlineStatusAtCompletion = deadlineStatusFor(deliveryCompletedAt, deliveryDeadlineAt);
    const reportDeadlineAt = deliveryDeadlineAt + REPORT_GRACE_MS;
    let receipt = { attempted: false, path: receiptPathForRun, created: false, contentWritten: false, fileSynced: false,
      directorySynced: false, readbackVerified: false, written: false, error: null, errorStage: null, bytes: null, sha256: null };
    if (receiptPathForRun && fallback.created === true && fallback.written === true) {
      const snapshotReplaced = fallbackFinalize.replaced === true;
      const intendedBytes = Buffer.from(finalSnapshotText, "utf8");
      const intendedSha256 = sha256Bytes(intendedBytes);
      // EXT-R16-04: 예상값과 실제 디스크 관측값 분리 — 교체 전 실패 시 provisional 직접 재읽기는 신원 확인 시에만 수행한다.
      const snapshotObservation = buildSnapshotObservation({
        intendedSha256, intendedBytes: intendedBytes.length,
        finalizeInfo: fallbackFinalize,
        provisionalExpectedSha256: fallback.sha256 ?? null,
        fallbackPathValue: fbPath,
        stage1Inode: fallback.inode ?? null,
      });
      // EXT-R16-05: 최초 신원 검사와 교체 직전 마지막 신원 검사를 별도 상태로 기록한다.
      const identityChecks = {
        contract: "INITIAL_AND_PRE_REPLACE_SEPARATE",
        allowedStates: [...IDENTITY_CHECK_STATES],
        initialTargetIdentity: fallbackFinalize.identityChecks?.initialTargetIdentity ?? "NOT_ATTEMPTED",
        preReplaceTargetIdentity: fallbackFinalize.identityChecks?.preReplaceTargetIdentity ?? "NOT_ATTEMPTED",
        initial: fallbackFinalize.identityChecks?.initial ?? null,
        preReplace: fallbackFinalize.identityChecks?.preReplace ?? null,
      };
      const finalSnapshotDurability = snapshotReplaced
        ? (fallbackFinalize.directorySyncedAfterReplace === true
          ? "DIRECTORY_FSYNC_OBSERVED_AFTER_REPLACE" : "NOT_CONFIRMED_DIRECTORY_FSYNC_FAILED_OR_SKIPPED")
        : "UNCHANGED_PROVISIONAL_SNAPSHOT";
      const receiptPayload = {
        schema: "d03-rollback-guard-finalization-receipt-v2",
        contractVersion: 2,
        runId: EXECUTION_ID, exitCode: effectiveCode,
        fallbackPath: fbPath, snapshotPath: fbPath,
        finalizationSelfCertifiedInSnapshot: false,
        deadlineBoundaryContract: DEADLINE_BOUNDARY_CONTRACT,
        finalize: {
          strategy: fallbackFinalize.strategy ?? null,
          attempted: fallbackFinalize.attempted === true,
          replaced: snapshotReplaced,
          replacedAt: fallbackFinalize.replacedAt ? new Date(fallbackFinalize.replacedAt).toISOString() : null,
          error: fallbackFinalize.error ?? null,
          errorStage: fallbackFinalize.errorStage ?? null,
          contentWritten: fallbackFinalize.contentWritten === true,
          fileSynced: fallbackFinalize.fileSynced === true,
          truncateVerified: fallbackFinalize.truncateVerified === true,
          readbackVerified: fallbackFinalize.readbackVerified === true,
          renameAttempted: fallbackFinalize.renameAttempted === true,
          directorySyncedAfterReplace: fallbackFinalize.directorySyncedAfterReplace === true,
          directorySyncError: fallbackFinalize.directorySyncError ?? null,
          postReplaceReadbackVerified: fallbackFinalize.postReplaceReadbackVerified === true,
          postReplaceReadbackStatus: fallbackFinalize.postReplaceReadbackStatus ?? "NOT_ATTEMPTED",
          postReplaceReadbackError: fallbackFinalize.postReplaceReadbackError ?? null,
          postReplaceBytes: fallbackFinalize.postReplaceBytes ?? null,
          postReplaceSha256: fallbackFinalize.postReplaceSha256 ?? null,
          deadlineExceededDuring: fallbackFinalize.deadlineExceededDuring ?? null,
          startedAt: fallbackFinalize.startedAt ? new Date(fallbackFinalize.startedAt).toISOString() : null,
          completedAt: fallbackFinalize.completedAt ? new Date(fallbackFinalize.completedAt).toISOString() : null,
          tempPath: fallbackFinalize.tempPath ?? null,
          tempPathCleaned: snapshotReplaced || fallbackFinalize.tempRemoved === true,
        },
        identityChecks,
        durability: {
          tempFileFsyncCompleted: fallbackFinalize.fileSynced === true,
          directoryFsyncAfterReplaceCompleted: fallbackFinalize.directorySyncedAfterReplace === true,
          postReplaceReadbackCompleted: fallbackFinalize.postReplaceReadbackVerified === true,
          postReplaceReadbackStatus: fallbackFinalize.postReplaceReadbackStatus ?? "NOT_ATTEMPTED",
          finalSnapshotDurability,
          externalConsumerVerificationCompleted: false,
          externalConsumerVerificationNote: "생산자는 외부 소비자의 검증 완료를 주장하지 않는다 — 소비자 판정은 별도 도구(r17b_receipt_consumer.mjs)의 몫이다.",
        },
        snapshotObservation,
        delivery: { ...observedDelivery },
        completionObservation: {
          observedAt: new Date(deliveryCompletedAt).toISOString(),
          completedAt: new Date(deliveryCompletedAt).toISOString(),
          totalDeliveryElapsedMs,
          deliveryDeadlineExceededAtCompletion,
          deadlineStatus: deadlineStatusAtCompletion,
          deadlineBoundaryContract: DEADLINE_BOUNDARY_CONTRACT,
          stdoutWritten: false, stderrWritten, delivered,
          durableScope: "PROVISIONAL_SNAPSHOT_AFTER_STAGE1_WRITE",
          finalSnapshotDurability,
          finalizationObservation: {
            finalizeStartedAt: fallbackFinalize.startedAt ? new Date(fallbackFinalize.startedAt).toISOString() : null,
            finalizeCompletedAt: fallbackFinalize.completedAt ? new Date(fallbackFinalize.completedAt).toISOString() : null,
            deliveryElapsedBeforeFinalizeMs: observedDelivery.deliveryElapsedMs,
            finalizationElapsedMs: typeof observedDelivery.deliveryElapsedMs === "number" ? totalDeliveryElapsedMs - observedDelivery.deliveryElapsedMs : null,
            note: "finalizationElapsedMs = totalDeliveryElapsedMs − deliveryElapsedMs(최종화 직전 스냅샷 경과). 기능 계약과 성능 임계값(100ms·200ms 등)은 분리해 판정한다.",
          },
          externalVerificationRequired: true,
        },
        receiptAssembledAt: new Date(nowMs()).toISOString(),
      };
      receipt = writeFinalizationReceipt(receiptPathForRun, receiptPayload, reportDeadlineAt);
    }
    const markerNow = nowMs();
    const markerElapsed = markerNow - deliveryStartedAt;
    const markerDeadlineExceeded = deadlineReachedAt(markerNow, deliveryDeadlineAt);
    const marker = `ROLLBACK_GUARD_STDOUT_WRITE_FAILED:${reason}:exitCode=${effectiveCode}:fallback=${fbPath ?? "none"}:runId=${EXECUTION_ID}:stderrWritten=${stderrWritten}:stderrError=${stderrError ?? "none"}:fallbackWritten=${fallback.written}:fallbackError=${fallback.error ?? "none"}:delivered=${delivered}:durable=${fallbackDurable}:deliveryFailed=${!delivered}:exitCodeEnforcedByDelivery=${exitCodeEnforcedByDelivery}:directorySynced=${fallback.directorySynced === true}:deliveryElapsedMs=${markerElapsed}:deliveryBudgetMs=${RESULT_DELIVERY_TIMEOUT_MS}:deliveryDeadlineExceeded=${markerDeadlineExceeded}:finalizeError=${fallbackFinalize?.error ?? "none"}:durableScope=PROVISIONAL_SNAPSHOT_AFTER_STAGE1_WRITE:stdoutCompletedAfterDeadline=${stdoutObserved ? stdoutObserved.completedAfterDeadline === true : "none"}:stdoutWriteStage=${stdoutObserved?.stage ?? "none"}:finalizeAttempted=${fallbackFinalize?.attempted === true}:finalizeReplaced=${fallbackFinalize?.replaced === true}:finalizeErrorStage=${fallbackFinalize?.errorStage ?? "none"}:finalizeDeadlineExceededDuring=${fallbackFinalize?.deadlineExceededDuring ?? "none"}:finalizeDirectorySyncedAfterReplace=${fallbackFinalize?.directorySyncedAfterReplace === true}:finalizePostReplaceReadbackVerified=${fallbackFinalize?.postReplaceReadbackVerified === true}:receiptPath=${receiptPathForRun ?? "none"}:receiptWritten=${receipt.written === true}:receiptError=${receipt.error ?? "none"}:completedAt=${new Date(deliveryCompletedAt).toISOString()}:totalDeliveryElapsedMs=${totalDeliveryElapsedMs}:deadlineStatus=${deadlineStatusAtCompletion}:deadlineContract=COOPERATIVE_SOFT_DEADLINE:deadlineBoundary=REACHED_AT_EQUALITY:receiptSchema=d03-rollback-guard-finalization-receipt-v2\n`;
    const markerDeadlineAt = Math.min(reportDeadlineAt, nowMs() + MARKER_REPORT_MAX_WAIT_MS);
    if (nowMs() < markerDeadlineAt) { try { writeAllSyncFd(2, Buffer.from(marker, "utf8"), MARKER_REPORT_MAX_WAIT_MS, markerDeadlineAt); } catch {} }
  }
  // DB 연결 정리는 비동기로 요청만 하고, stdout 은 이미 전체 기록됐으므로 곧바로 종료해도 절단이 없다.
  try { if (client && typeof client.end === "function") { client.end().catch(() => {}); } } catch {}
  process.exit(effectiveCode);
};

const dsn = arg("dsn") || process.env.DATABASE_URL;
const modulePath = arg("module");
const pgModulePath = arg("pg-module");
const mode = arg("mode", "check");
const backupPath = arg("backup");
const workId = arg("work-id");
const environment = arg("environment");
const lockTimeoutMs = Number(arg("lock-timeout-ms", "5000"));
const TEST_FAULT = process.env.ROLLBACK_GUARD_TEST_FAULT || "";
const TEST_HOLD_MS = Number(process.env.ROLLBACK_GUARD_TEST_HOLD_MS || "0");

let pg = null;
let snap = null;

/** 시험 전용 장애 주입 지점 — env 가 비어 있으면 아무 동작도 하지 않는다. */
function fault(point) {
  if (!TEST_FAULT) return;
  const tokens = TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean);
  if (!tokens.includes(point)) return;
  if (point === "backup-write-enospc") {
    const e = new Error("fault injected: ENOSPC during backup write");
    e.code = "ENOSPC";
    throw e;
  }
  if (point === "backup-fsync-fail") {
    const e = new Error("fault injected: EIO during backup fsync");
    e.code = "EIO";
    throw e;
  }
  if (point === "backup-dir-open-fail") {
    const e = new Error("fault injected: EACCES opening backup parent directory");
    e.code = "EACCES";
    throw e;
  }
  if (point === "backup-dir-fsync-fail") {
    const e = new Error("fault injected: EIO during backup parent directory fsync");
    e.code = "EIO";
    throw e;
  }
  if (point === "backup-dir-fsync-unsupported") {
    const e = new Error("fault injected: EINVAL (fsync unsupported) during backup parent directory fsync");
    e.code = "EINVAL";
    throw e;
  }
  if (point === "commit-record-fsync-fail") {
    const e = new Error("fault injected: EIO during commit record fsync");
    e.code = "EIO";
    throw e;
  }
  if (point === "commit-record-write-enospc") {
    const e = new Error("fault injected: ENOSPC during commit record write");
    e.code = "ENOSPC";
    throw e;
  }
  if (point === "commit-record-dir-open-fail") {
    const e = new Error("fault injected: EACCES opening commit record parent directory");
    e.code = "EACCES";
    throw e;
  }
  if (point === "commit-record-dir-fsync-fail") {
    const e = new Error("fault injected: EIO during commit record parent directory fsync");
    e.code = "EIO";
    throw e;
  }
  if (point === "commit-record-dir-fsync-unsupported") {
    const e = new Error("fault injected: EINVAL (fsync unsupported) during commit record parent directory fsync");
    e.code = "EINVAL";
    throw e;
  }
  if (point === "recheck-connect-fail") {
    const e = new Error("fault injected: external recheck connection failed");
    e.code = "ECONNREFUSED";
    throw e;
  }
  if (point === "post-commit-assemble-fail") {
    // EXT-R11-08 시험 전용: COMMIT 응답 수신 뒤 예상하지 못한 후처리 예외.
    const e = new Error("fault injected: unexpected exception after confirmed COMMIT");
    e.code = "POST_COMMIT_UNEXPECTED";
    throw e;
  }
  if (point === "crash-after-backup" || point === "crash-mid-update" || point === "crash-after-commit") {
    // 실제 프로세스 비정상 종료 재현 — 열린 트랜잭션은 연결 단절로 서버가 원복한다.
    process.kill(process.pid, "SIGKILL");
  }
}

/** 키 순서를 제거한 정규화 JSON (해시·비교용). */
function canonicalJson(value) {
  if (value === null) return "null";
  if (Array.isArray(value)) return `[${value.map((item) => canonicalJson(item === undefined ? null : item)).join(",")}]`;
  if (typeof value === "object") {
    const obj = value;
    const keys = Object.keys(obj).filter((k) => obj[k] !== undefined).sort();
    return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalJson(obj[k])}`).join(",")}}`;
  }
  if (typeof value === "number") return Number.isFinite(value) ? JSON.stringify(value) : "null";
  if (typeof value === "string" || typeof value === "boolean") return JSON.stringify(value);
  return "null";
}
const sha256Hex = (text) => createHash("sha256").update(text).digest("hex");
/** EXT-R16-04: 원시 바이트 기준 지문 — 텍스트 변환 후 재해싱하지 않고 실제 읽은 바이트를 그대로 해싱한다. */
const sha256Bytes = (buf) => createHash("sha256").update(buf).digest("hex");
const jsonEqual = (a, b) => canonicalJson(a) === canonicalJson(b);
const draftFingerprint = (draft) => sha256Hex(canonicalJson(draft));
const rowFingerprint = (row) => sha256Hex(canonicalJson({
  id: row.id, disclosureId: row.disclosureId ?? null, receiptNo: row.receiptNo, correctedExtracted: row.correctedExtracted,
}));

/** EXT-R8-11: 행 신원(이력 id · 접수번호 · 공시 ID)을 정규화한다(백업 행·DB 행 공통). */
function rowIdentityOf(row) {
  const disclosureRaw = row.disclosureId !== undefined ? row.disclosureId : row.disclosure_id;
  return {
    id: row.id ?? null,
    receiptNo: row.receiptNo !== undefined ? row.receiptNo : row.receipt_no,
    disclosureId: disclosureRaw === undefined ? null : disclosureRaw,
  };
}
function rowIdentityMatches(expected, actual) {
  const e = rowIdentityOf(expected);
  const a = rowIdentityOf(actual);
  if (e.id === null || a.id === null || Number(e.id) !== Number(a.id)) return false;
  if (String(e.receiptNo ?? "") !== String(a.receiptNo ?? "")) return false;
  if (e.disclosureId === null || a.disclosureId === null) return e.disclosureId === a.disclosureId;
  return Number(e.disclosureId) === Number(a.disclosureId);
}
function identitySetFingerprint(rows) {
  const tuples = rows.map((r) => rowIdentityOf(r))
    .map((x) => [x.id === null ? null : Number(x.id), x.receiptNo === undefined ? null : x.receiptNo, x.disclosureId === null ? null : Number(x.disclosureId)])
    .sort((a, b) => Number(a[0]) - Number(b[0]));
  return sha256Hex(canonicalJson(tuples));
}

const hasEnvelopeMarker = (v) => Boolean(v) && typeof v === "object" && !Array.isArray(v)
  && Object.prototype.hasOwnProperty.call(v, "__d03CorrectionHistory");

let client;
let advisoryLocked = false;

async function readTargetIdentity(targetClient = client) {
  // EXT-R9-11: 신원 조회 실패를 "확인된 빈 값"으로 대체하지 않는다. 실패한 필드는 null + readErrors 에 남기고,
  // 필수 신원 비교(compareRequiredIdentity)가 이를 ENV_IDENTITY_UNPROVEN 으로 차단한다.
  // EXT-R10-14: 테이블 OID·열·지문은 current_schema() 가 아니라 TARGET.schema(public) 로 명시 제한해 조회한다.
  //   현재 연결의 current_schema()/search_path 는 판정에 쓰지 않고 관측 진단 필드로만 남긴다.
  const readErrors = { server: null, dataDirectory: null, systemIdentifier: null, table: null, columns: null };
  let server = {};
  try {
    const r = await targetClient.query(
      `SELECT current_database() AS database, current_schema() AS current_schema_observed,
              current_setting('search_path') AS search_path_observed, current_user AS role,
              coalesce(inet_server_addr()::text,'') AS server_addr, coalesce(inet_server_port(),0) AS server_port,
              current_setting('server_version') AS server_version`);
    server = r.rows[0] ?? {};
  } catch (error) {
    readErrors.server = String(error && error.message);
    server = {};
  }
  // data_directory 는 비슈퍼유저에게 current_setting 권한 오류를 내므로 pg_settings 에서 별도로 읽는다(오류 시 null).
  let dataDirectory = null;
  try {
    const d = await targetClient.query(`SELECT setting AS data_directory FROM pg_settings WHERE name = 'data_directory'`);
    dataDirectory = d.rows[0]?.data_directory ?? null;
  } catch (error) { dataDirectory = null; readErrors.dataDirectory = String(error && error.message); }
  let systemIdentifier = null;
  try {
    const r = await targetClient.query(`SELECT system_identifier::text AS sid FROM pg_control_system()`);
    systemIdentifier = r.rows[0]?.sid ?? null;
  } catch (error) { systemIdentifier = null; readErrors.systemIdentifier = String(error && error.message); }
  let tableOid = null;
  try {
    const table = await targetClient.query(
      `SELECT c.oid::text AS oid FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = $1 AND c.relname = $2`, [TARGET.schema, TARGET.table]);
    tableOid = table.rows[0]?.oid ?? null;
  } catch (error) { tableOid = null; readErrors.table = String(error && error.message); }
  let columns = [];
  try {
    const cols = await targetClient.query(
      `SELECT column_name, data_type, is_nullable FROM information_schema.columns
        WHERE table_schema = $1 AND table_name = $2
        ORDER BY ordinal_position`, [TARGET.schema, TARGET.table]);
    columns = cols.rows.map((r) => ({ name: r.column_name, type: r.data_type, nullable: r.is_nullable }));
  } catch (error) { columns = []; readErrors.columns = String(error && error.message); }
  const requiredColumns = ["id", "disclosure_id", "receipt_no", "previous_extracted", "corrected_extracted", "reason", "created_at"];
  const columnNames = columns.map((c) => c.name);
  const schemaFingerprint = sha256Hex(canonicalJson({ table: TARGET.table, columns }));
  return {
    database: server.database ?? null,
    schema: TARGET.schema,
    currentSchemaObserved: server.current_schema_observed ?? null,
    searchPathObserved: server.search_path_observed ?? null,
    role: server.role ?? null,
    serverVersion: server.server_version ?? null,
    serverAddr: server.server_addr ?? "",
    serverPort: Number(server.server_port ?? 0),
    dataDirectory,
    systemIdentifier,
    readErrors,
    table: TARGET.table,
    tableOid,
    tablePresent: tableOid !== null,
    columns,
    missingRequiredColumns: requiredColumns.filter((c) => !columnNames.includes(c)),
    schemaFingerprint,
  };
}

async function acquireWriteGate() {
  await client.query(`SET LOCAL lock_timeout = '${Number.isFinite(lockTimeoutMs) ? Math.trunc(lockTimeoutMs) : 5000}ms'`);
  // 가드 인스턴스 간 상호 배제(세션 단위). 실패 시 lock_timeout 으로 끊는다.
  // EXT-R10-14: advisory lock 식별 키도 current_schema() 가 아니라 단일 TARGET.schema 에서 파생한다
  // (search_path 가 public 이 아닌 스키마를 가리켜도 같은 실제 대상에 대해 같은 키로 직렬화된다).
  await client.query(`SELECT pg_advisory_xact_lock(hashtext('d03_rollback_guard'), hashtext(current_database() || ':' || $1::text))`, [TARGET.schema]);
  advisoryLocked = true;
  // 이력 테이블 쓰기 통제: ACCESS SHARE(읽기) 외 모든 잠금과 충돌. INSERT/UPDATE/DELETE 는 COMMIT/ROLLBACK 까지 대기한다.
  await client.query(`LOCK TABLE ${TABLE} IN EXCLUSIVE MODE`);
  return { lock: "EXCLUSIVE", advisory: "pg_advisory_xact_lock", lockTimeoutMs };
}

async function selectAll() {
  const res = await client.query(
    `SELECT id, disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at
       FROM ${TABLE} ORDER BY id ASC`);
  return res.rows.map((r) => ({
    id: r.id,
    disclosureId: r.disclosure_id,
    receiptNo: r.receipt_no,
    previousExtracted: r.previous_extracted,
    correctedExtracted: r.corrected_extracted,
    reason: r.reason,
    createdAt: r.created_at,
  }));
}

/** write(2) 전체 기록 — 부분 쓰기·ENOSPC 를 호출자에게 그대로 전달한다. */
function writeAll(fd, buffer) {
  let offset = 0;
  while (offset < buffer.length) {
    const size = Math.min(64 * 1024, buffer.length - offset);
    let written;
    try {
      written = writeSync(fd, buffer, offset, size);
    } catch (error) {
      if (TEST_FAULT.split(",").includes("backup-write-enospc")) {
        const e = new Error("fault injected: ENOSPC during backup write");
        e.code = "ENOSPC";
        throw e;
      }
      throw error;
    }
    if (written <= 0) {
      const e = new Error("short write while writing backup");
      e.code = "EIO";
      throw e;
    }
    offset += written;
  }
}

/**
 * 백업·완료 기록 부모 디렉터리 등록 내구성(EXT-R7-11, EXT-R10-17) — 실패를 절대 무시하지 않는다(fail-closed).
 *   · open 실패          → <KIND>_DIR_OPEN_FAILED
 *   · fsync I/O 오류     → <KIND>_DIR_FSYNC_FAILED
 *   · fsync 미지원(EINVAL/ENOTSUP/EOPNOTSUPP/ENOSYS) → <KIND>_DIR_FSYNC_UNSUPPORTED
 * kind="backup"(기본) 은 기존 코드·문구를 그대로 보존하고, kind="commit-record" 는 완료 기록 전용 코드를 쓴다.
 */
function fsyncDirectory(dir, kind = "backup") {
  const commitRecord = kind === "commit-record";
  const tokenPrefix = commitRecord ? "commit-record" : "backup";
  const label = commitRecord ? "commit record parent directory" : "backup parent directory";
  const codes = commitRecord
    ? { open: "COMMIT_RECORD_DIR_OPEN_FAILED", fsync: "COMMIT_RECORD_DIR_FSYNC_FAILED", unsupported: "COMMIT_RECORD_DIR_FSYNC_UNSUPPORTED" }
    : { open: "BACKUP_DIR_OPEN_FAILED", fsync: "BACKUP_DIR_FSYNC_FAILED", unsupported: "BACKUP_DIR_FSYNC_UNSUPPORTED" };
  const tokens = TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean);
  let dfd = null;
  try {
    try {
      if (tokens.includes(`${tokenPrefix}-dir-open-fail`)) fault(`${tokenPrefix}-dir-open-fail`);
      dfd = openSync(dir, "r");
    } catch (error) {
      const e = new Error(`${label} open failed (${error?.code ?? "ERR"}) — ${commitRecord ? "durability not proven" : "backup durability not proven, aborting before any DB change"}`);
      e.code = codes.open;
      e.dirFsync = { status: "open-failed", code: error?.code ?? "ERR" };
      throw e;
    }
    try {
      if (tokens.includes(`${tokenPrefix}-dir-fsync-fail`)) fault(`${tokenPrefix}-dir-fsync-fail`);
      if (tokens.includes(`${tokenPrefix}-dir-fsync-unsupported`)) fault(`${tokenPrefix}-dir-fsync-unsupported`);
      fsyncSync(dfd);
    } catch (error) {
      const code = error?.code ?? "ERR";
      const unsupported = ["EINVAL", "ENOTSUP", "EOPNOTSUPP", "ENOSYS"].includes(code);
      const e = new Error(`${label} fsync failed (${unsupported ? "unsupported" : "io-error"}: ${code}) — ${commitRecord ? "durability not proven" : "backup durability not proven, aborting before any DB change"}`);
      e.code = unsupported ? codes.unsupported : codes.fsync;
      e.dirFsync = { status: unsupported ? "unsupported" : "io-error", code };
      throw e;
    }
  } finally {
    if (dfd !== null) { try { closeSync(dfd); } catch {} }
  }
  return { status: "ok", code: null };
}

/**
 * EXT-R10-17: COMMIT 완료 기록의 내구성 절차 — 백업과 같은 수준을 적용한다.
 *   1. 신규 배타 생성(O_CREAT|O_EXCL — 기존 완료 기록이 있으면 덮어쓰지 않고 거부)
 *   2. 전체 쓰기   3. fsync(파일)   4. fsync(부모 디렉터리)
 *   5. 재읽기 검증 — 바이트 동일성 · sha256 · 필수 필드 대조
 * 모든 단계가 성공한 경우에만 durable=true 를 반환한다. 실패 시 이번 호출이 만든 파일만 제거하고
 * 어떤 단계에서 왜 실패했는지(commitRecordStage·commitRecordStages·code)를 error 에 실어 throw 한다.
 */
function writeCommitRecordDurable(path, recordText, expectedFields = {}) {
  const bytes = Buffer.from(recordText, "utf8");
  const expectedSha = sha256Hex(recordText);
  const stages = { created: false, fileWrite: false, fileFsync: false, dirFsync: false, readBack: false, fieldsVerified: false };
  let fd = null;
  let created = false;
  const fail = (code, stage, message, cause) => {
    const e = new Error(message);
    e.code = code;
    e.commitRecordStage = stage;
    if (cause !== undefined) e.cause = cause;
    return e;
  };
  try {
    try {
      fd = openSync(path, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_EXCL, 0o600);
      created = true;
      stages.created = true;
    } catch (error) {
      if (error && error.code === "EEXIST") {
        throw fail("COMMIT_RECORD_EXISTS", "create", "commit record already exists — refusing to overwrite an existing completion record", error);
      }
      throw fail("COMMIT_RECORD_OPEN_FAILED", "create", `commit record open failed (${error?.code ?? "ERR"})`, error);
    }
    const tokens = TEST_FAULT.split(",").map((x) => x.trim()).filter(Boolean);
    if (tokens.includes("commit-record-write-enospc")) {
      writeSync(fd, bytes, 0, Math.floor(bytes.length / 2));
      fault("commit-record-write-enospc");
    }
    try {
      writeAll(fd, bytes);
      stages.fileWrite = true;
    } catch (error) {
      throw fail("COMMIT_RECORD_WRITE_FAILED", "write", `commit record write failed (${error?.code ?? "ERR"})`, error);
    }
    try {
      if (tokens.includes("commit-record-fsync-fail")) fault("commit-record-fsync-fail");
      fsyncSync(fd);
      stages.fileFsync = true;
    } catch (error) {
      throw fail("COMMIT_RECORD_FSYNC_FAILED", "file-fsync", `commit record file fsync failed (${error?.code ?? "ERR"})`, error);
    }
    closeSync(fd);
    fd = null;
    let dirFsyncResult;
    try {
      dirFsyncResult = fsyncDirectory(dirname(path), "commit-record");
      stages.dirFsync = true;
    } catch (error) {
      error.commitRecordStage = "dir-fsync";
      throw error;
    }
    // 재읽기 검증 — 바이트 동일성 · sha256 · 필수 필드
    if (tokens.includes("commit-record-readback-corrupt")) {
      const buf = readFileSync(path);
      buf[buf.length - 5] = buf[buf.length - 5] ^ 0x01;
      writeFileSync(path, buf);
    }
    const readBackBuffer = readFileSync(path);
    if (!readBackBuffer.equals(bytes)) {
      throw fail("COMMIT_RECORD_READBACK_MISMATCH", "readback", "commit record read-back verification failed: bytes differ from written content");
    }
    const readBackText = readBackBuffer.toString("utf8");
    if (sha256Hex(readBackText) !== expectedSha) {
      throw fail("COMMIT_RECORD_READBACK_SHA_MISMATCH", "readback", "commit record read-back verification failed: sha256 mismatch");
    }
    let parsed;
    try {
      parsed = JSON.parse(readBackText);
    } catch (error) {
      throw fail("COMMIT_RECORD_READBACK_INVALID_JSON", "readback", `commit record read-back verification failed: invalid JSON (${error?.message})`, error);
    }
    for (const [key, value] of Object.entries(expectedFields)) {
      if (!jsonEqual(parsed?.[key] ?? null, value ?? null)) {
        throw fail("COMMIT_RECORD_READBACK_FIELD_MISMATCH", "fields", `commit record read-back verification failed: field ${key} differs`);
      }
    }
    stages.readBack = true;
    stages.fieldsVerified = true;
    return {
      durable: true, sha256: expectedSha, bytes: bytes.length,
      fileFsync: true, dirFsync: dirFsyncResult.status, dirFsyncDetail: dirFsyncResult,
      readBackVerified: true, fieldsVerified: true, stages,
    };
  } catch (error) {
    if (fd !== null) { try { closeSync(fd); } catch {} }
    let removed = false;
    if (created) {
      try { unlinkSync(path); removed = true; } catch (unlinkError) {
        removed = false;
        error.commitRecordRemoveError = String(unlinkError && unlinkError.message);
      }
    }
    error.commitRecordCreated = created;
    error.commitRecordRemoved = removed;
    error.commitRecordStages = stages;
    throw error;
  }
}

/**
 * 고유·비덮어쓰기 백업 기록 + 내구성(fsync) + 재읽기 검증.
 *  - O_CREAT|O_EXCL: 같은 이름의 기존 파일이 있으면 절대 덮어쓰지 않는다(기존 정상 백업 보존).
 *  - 실패 시 이번 실행이 만든 파일만 제거하고 throw (기존 파일은 건드리지 않는다).
 */
function writeBackupDurable(path, payload, sha256) {
  const text = JSON.stringify({ ...payload, sha256 }, null, 2) + "\n";
  const bytes = Buffer.from(text, "utf8");
  let fd = null;
  let created = false;
  try {
    try {
      fd = openSync(path, fsConstants.O_WRONLY | fsConstants.O_CREAT | fsConstants.O_EXCL, 0o600);
      created = true;
    } catch (error) {
      if (error && error.code === "EEXIST") {
        const e = new Error("backup file already exists — refusing to overwrite an existing backup");
        e.code = "BACKUP_EXISTS";
        throw e;
      }
      throw error;
    }
    // 공간 부족 모의: 절반만 쓴 시점에 ENOSPC 로 실패한다.
    if (TEST_FAULT.split(",").includes("backup-write-enospc")) {
      writeSync(fd, bytes, 0, Math.floor(bytes.length / 2));
      fault("backup-write-enospc");
    }
    writeAll(fd, bytes);
    if (TEST_FAULT.split(",").includes("backup-fsync-fail")) {
      fault("backup-fsync-fail");
    }
    fsyncSync(fd);
    closeSync(fd);
    fd = null;
    // 디렉터리 항목 내구성 — 실패는 필수 중단 조건이다(EXT-R7-11, fail-closed).
    const dirFsyncResult = fsyncDirectory(dirname(path));
    // 재읽기 검증 — 바이트 동일성 · sha256 · 행 전수 일치
    if (TEST_FAULT.split(",").includes("backup-readback-corrupt")) {
      const buf = readFileSync(path);
      buf[buf.length - 5] = buf[buf.length - 5] ^ 0x01;
      writeFileSync(path, buf);
    }
    const readBackBuffer = readFileSync(path);
    const readBackText = readBackBuffer.toString("utf8");
    if (!readBackBuffer.equals(bytes)) {
      const e = new Error("backup read-back verification failed: bytes differ from written content");
      e.code = "BACKUP_READBACK_MISMATCH";
      throw e;
    }
    let parsed;
    try {
      parsed = JSON.parse(readBackText);
    } catch (error) {
      const e = new Error(`backup read-back verification failed: invalid JSON (${error?.message})`);
      e.code = "BACKUP_READBACK_INVALID_JSON";
      throw e;
    }
    const { sha256: parsedSha, ...parsedPayload } = parsed;
    const recomputed = sha256Hex(JSON.stringify(parsedPayload));
    if (parsedSha !== sha256 || recomputed !== sha256) {
      const e = new Error("backup read-back verification failed: sha256 mismatch");
      e.code = "BACKUP_READBACK_SHA_MISMATCH";
      throw e;
    }
    if (!Array.isArray(parsed.rows) || parsed.rows.length !== payload.rows.length
      || JSON.stringify(parsed.rows) !== JSON.stringify(payload.rows)) {
      const e = new Error("backup read-back verification failed: rows differ from planned backup rows");
      e.code = "BACKUP_READBACK_ROWS_MISMATCH";
      throw e;
    }
    // 행별 지문 재검증
    for (const row of parsed.rows) {
      if (rowFingerprint({
        id: row.id, disclosureId: row.disclosureId, receiptNo: row.receiptNo, correctedExtracted: row.originalCorrectedExtracted,
      }) !== row.originalRowFingerprint) {
        const e = new Error(`backup read-back verification failed: row fingerprint mismatch (id=${row.id})`);
        e.code = "BACKUP_READBACK_ROW_FINGERPRINT_MISMATCH";
        throw e;
      }
      if (draftFingerprint(row.downgradedDraft) !== row.downgradedDraftFingerprint) {
        const e = new Error(`backup read-back verification failed: draft fingerprint mismatch (id=${row.id})`);
        e.code = "BACKUP_READBACK_DRAFT_FINGERPRINT_MISMATCH";
        throw e;
      }
    }
    return {
      bytes: bytes.length, sha256, dirFsync: dirFsyncResult.status, dirFsyncDetail: dirFsyncResult,
      readBackVerified: true, readBackBytes: readBackBuffer.length, readBackSha256: recomputed,
    };
  } catch (error) {
    if (fd !== null) { try { closeSync(fd); } catch {} }
    let removed = false;
    if (created) {
      try { unlinkSync(path); removed = true; } catch (unlinkError) {
        removed = false;
        error.backupFileRemoveError = String(unlinkError && unlinkError.message);
      }
    }
    // EXT-R8-M02: 실제 삭제가 성공했는지로 기록한다(생성 여부만으로 성공 보고하지 않는다).
    error.backupFileRemoved = removed;
    error.backupFileRemoveAttempted = created;
    throw error;
  }
}

/**
 * 대상 신원 판정(EXT-R7-13) — MATCH / MISMATCH / UNVERIFIED (fail-closed).
 *   · 강한 식별자(systemIdentifier·tableOid·schemaFingerprint·database·schema·table)가 양쪽에 없으면
 *     차이를 못 찾은 상태를 일치로 승격하지 않고 UNVERIFIED(차단) 로 판정한다.
 *   · 환경 라벨은 한쪽이라도 제시되면 양쪽 일치를 요구한다(불일치 MISMATCH, 누락 UNVERIFIED 차단).
 *     양쪽 다 없을 때만 기록상 UNVERIFIED(비차단) — 이때는 강한 식별자 MATCH 가 전제다.
 *   · dataDirectory 는 보조 식별자(둘 다 있을 때만 비교, 불일치 시 MISMATCH).
 */
function identityAssessment(backupTarget, currentTarget, backupEnvironment, currentEnvironment) {
  const attributes = {};
  const mismatches = [];
  const unverified = [];
  const blockingUnverified = [];
  if (!backupTarget || typeof backupTarget !== "object") {
    return { verdict: "MISMATCH", attributes, mismatches: ["BACKUP_TARGET_IDENTITY_ABSENT"], unverified, blockingUnverified };
  }
  const compare = (name, b, c, opts = {}) => {
    const bMissing = b === null || b === undefined || b === "";
    const cMissing = c === null || c === undefined || c === "";
    if (!bMissing && !cMissing) {
      if (String(b) === String(c)) { attributes[name] = "MATCH"; return; }
      attributes[name] = "MISMATCH";
      mismatches.push(opts.plain ? name : `${name}:${b}!=${c}`);
      return;
    }
    attributes[name] = "UNVERIFIED";
    unverified.push(name);
    if (opts.blocking !== false) blockingUnverified.push(name);
  };
  compare("database", backupTarget.database, currentTarget.database);
  compare("schema", backupTarget.schema, currentTarget.schema);
  compare("table", backupTarget.table, currentTarget.table);
  compare("schemaFingerprint", backupTarget.schemaFingerprint, currentTarget.schemaFingerprint, { plain: true });
  compare("systemIdentifier", backupTarget.systemIdentifier, currentTarget.systemIdentifier, { plain: true });
  compare("tableOid", backupTarget.tableOid, currentTarget.tableOid, { plain: true });
  compare("dataDirectory", backupTarget.dataDirectory, currentTarget.dataDirectory, { plain: true, blocking: false });
  if (currentTarget.missingRequiredColumns.length > 0) {
    mismatches.push(`missingColumns:${currentTarget.missingRequiredColumns.join("|")}`);
  }
  const bEnv = backupEnvironment === null || backupEnvironment === undefined || backupEnvironment === "" ? null : String(backupEnvironment);
  const cEnv = currentEnvironment === null || currentEnvironment === undefined || currentEnvironment === "" ? null : String(currentEnvironment);
  if (bEnv !== null || cEnv !== null) {
    if (bEnv !== null && cEnv !== null) {
      if (bEnv === cEnv) attributes.environment = "MATCH";
      else { attributes.environment = "MISMATCH"; mismatches.push(`environment:${bEnv}!=${cEnv}`); }
    } else {
      attributes.environment = "UNVERIFIED";
      unverified.push("environment");
      blockingUnverified.push("environment");
    }
  } else {
    // 환경 라벨 미제시(양쪽 없음): 기록상 UNVERIFIED 이나 차단 사유는 아니다(강한 식별자 MATCH 전제).
    attributes.environment = "UNVERIFIED";
    unverified.push("environment");
  }
  const verdict = mismatches.length > 0 ? "MISMATCH" : (blockingUnverified.length > 0 ? "UNVERIFIED" : "MATCH");
  return { verdict, attributes, mismatches, unverified, blockingUnverified };
}

/** EXT-R9-11: 필수 환경 신원 필드의 3값 판정.
 *   · 양쪽 확인·일치 → MATCH
 *   · 확인된 값 상충    → MISMATCH
 *   · 한쪽 또는 양쪽 결측(null/undefined/"") → ENV_IDENTITY_UNPROVEN (fail-closed — 결측끼리 일치로 보지 않는다)
 *   락 획득 전후 비교(EXT-R7-13/RB-26), 외부 재확인(EXT-R8-11), COMMIT 불명확 재대조가 모두 이 판정을 쓴다. */
const REQUIRED_IDENTITY_FIELDS = ["database", "schema", "table", "tableOid", "schemaFingerprint", "systemIdentifier"];
const IDENTITY_LOCK_FIELDS = REQUIRED_IDENTITY_FIELDS;
const isMissingIdentityValue = (v) => v === null || v === undefined || v === "";
function compareRequiredIdentity(expected, current) {
  const attributes = {};
  const mismatches = [];
  const unproven = [];
  if (!expected || typeof expected !== "object") {
    return { verdict: "MISMATCH", attributes, mismatches: ["EXPECTED_IDENTITY_ABSENT"], unproven, drift: ["EXPECTED_IDENTITY_ABSENT"] };
  }
  if (!current || typeof current !== "object") {
    for (const field of REQUIRED_IDENTITY_FIELDS) { attributes[field] = "UNVERIFIED"; unproven.push(field); }
    return { verdict: "ENV_IDENTITY_UNPROVEN", attributes, mismatches, unproven, drift: mismatches };
  }
  for (const field of REQUIRED_IDENTITY_FIELDS) {
    const a = expected[field] ?? null;
    const b = current[field] ?? null;
    if (isMissingIdentityValue(a) || isMissingIdentityValue(b)) {
      attributes[field] = "UNVERIFIED";
      unproven.push(field);
      continue;
    }
    if (String(a) !== String(b)) {
      attributes[field] = "MISMATCH";
      mismatches.push(`${field}:${a}!=${b}`);
    } else {
      attributes[field] = "MATCH";
    }
  }
  const verdict = mismatches.length > 0 ? "MISMATCH" : (unproven.length > 0 ? "ENV_IDENTITY_UNPROVEN" : "MATCH");
  return { verdict, attributes, mismatches, unproven, drift: mismatches };
}
/** 락 획득 전후 대상 신원의 상충 필드 목록(하위 호환 — 결측은 drift 가 아니라 ENV_IDENTITY_UNPROVEN 이다). */
function identityChanged(before, after) {
  return compareRequiredIdentity(before, after).mismatches;
}

/** EXT-R7-14: DB 원자성(단일 트랜잭션)과 운영 전환 원자성(보장 안 됨)을 결과 구조에서 분리한다. */
function atomicityInfo(commitOutcome) {
  return {
    database: {
      atomic: true,
      singleTransaction: true,
      lockScope: "transaction-only (released at COMMIT/ROLLBACK)",
      commitOutcome,
    },
    operationalCutover: {
      atomic: false,
      guaranteed: false,
      requiresOperatorProcedure: true,
      note: "가드가 보장하는 것은 검사·커밋 시점의 DB 상태가 구버전과 호환된다는 사실뿐이다. 커밋 뒤 구버전 코드 전환 완료까지 신규 비호환 봉투가 생성되지 않음은 보장하지 않는다.",
      requiredControls: [
        "관리자 정정·복원 쓰기 중지(관리자 트래픽 드레인)",
        "이력 작성자 전체 목록 확인(관리자 정정·자동 정정·백필·복구 작업)",
        "실행 중 기존 프로세스·큐·예약 작업 확인",
        "구버전 기동 전 --mode check rc 0 최종 재확인",
        "전환 중 중복 실행 방지 및 원복 순서 문서화",
      ],
    },
  };
}

const ROLLBACK_ALLOWED_SCOPE = "CHECK_TIME_ONLY — 검사/커밋 시점의 DB 상태가 구버전과 호환됨만 의미한다(운영 전환 원자성 보장 아님)";
const ROLLBACK_ALLOWED_SEMANTICS = "rollbackAllowed 는 '현재 DB가 구버전과 호환됨(legacyCompatible)'만 뜻하며 요청 작업 성공(operationSucceeded/restoreSucceeded)과 분리된다.";

function sleep(ms) { return new Promise((resolve) => setTimeout(resolve, ms)); }

/** EXT-R12-01: 운영 도구 시작 계약 — 제품 모듈의 필수 인터페이스가 모두 함수로 존재해야 한다.
 *  해독 함수(decodeCorrectionHistoryRecord)가 없을 때 신뢰 검사를 생략(통과)하던 결함을 닫는다:
 *  하나라도 없으면 DB 연결·읽기·쓰기 전에 ENV_CONTRACT_MISSING(rc 1)으로 fail-closed 중단한다. */
const REQUIRED_MODULE_CONTRACT = Object.freeze([
  "classifyCorrectionHistoryRowForRollback",
  "summarizeCorrectionHistoryRollback",
  "decodeCorrectionHistoryRecord",
]);
function validateRollbackModule(mod, modulePathValue) {
  const contract = {
    modulePath: modulePathValue ?? null, requiredExports: [...REQUIRED_MODULE_CONTRACT],
    missingExports: [], nonFunctionExports: [],
  };
  if (!mod || (typeof mod !== "object" && typeof mod !== "function")) {
    return { ok: false, code: "ENV_CONTRACT_MISSING", ...contract,
      missingExports: [...REQUIRED_MODULE_CONTRACT], detail: "module namespace is empty or not an object" };
  }
  contract.missingExports = REQUIRED_MODULE_CONTRACT.filter((k) => !(k in mod));
  contract.nonFunctionExports = REQUIRED_MODULE_CONTRACT.filter((k) => (k in mod) && typeof mod[k] !== "function");
  if (contract.missingExports.length > 0 || contract.nonFunctionExports.length > 0) {
    return { ok: false, code: "ENV_CONTRACT_MISSING", ...contract };
  }
  return { ok: true, ...contract };
}
/** EXT-R12-06: 모듈 import·pg 로드·계약 검사·DB 연결 등 초기 예외도 10개 상태 키를 갖춘 기계판독 JSON 으로 보고한다. */
function initializationFailurePayload(code, stage, error, extra = {}) {
  return {
    mode, toolVersion: TOOL_VERSION, code, initializationFailed: true, initializationStage: stage,
    error: String(error && error.message ? error.message : error),
    ...extra,
    commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false, rollbackAllowed: false,
    databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
    operationalCutoverReady: false, operationalCutoverComplete: false, operationalCutoverPrerequisitesMet: false,
    legacyCodeStartAllowed: false, operationSucceeded: false,
    atomicity: atomicityInfo("NOT_STARTED"),
  };
}
let classifyCorrectionHistoryRowForRollback = null;
let summarizeCorrectionHistoryRollback = null;
let decodeCorrectionHistoryRecord = null;
let moduleContract = null;
let clientSocketError = null;
let initStage = "pg-module";
try {
  const requireFromApi = createRequire(pgModulePath || `${process.cwd()}/package.json`);
  pg = requireFromApi("pg");
  initStage = "module-import";
  if (!modulePath) {
    moduleContract = { ok: false, code: "ENV_CONTRACT_MISSING", modulePath: null, requiredExports: [...REQUIRED_MODULE_CONTRACT],
      missingExports: [...REQUIRED_MODULE_CONTRACT], nonFunctionExports: [], detail: "--module path is required" };
    out(initializationFailurePayload("ENV_CONTRACT_MISSING", "module-contract", new Error("--module path is required"), { moduleContract }), 1);
  }
  snap = await import(pathToFileURL(modulePath).href);
  initStage = "module-contract";
  moduleContract = validateRollbackModule(snap, modulePath);
  if (!moduleContract.ok) {
    out(initializationFailurePayload("ENV_CONTRACT_MISSING", initStage,
      new Error(`required rollback module exports unavailable: missing=[${moduleContract.missingExports.join(",")}] nonFunction=[${moduleContract.nonFunctionExports.join(",")}]`),
      { moduleContract }), 1);
  }
  ({ classifyCorrectionHistoryRowForRollback, summarizeCorrectionHistoryRollback, decodeCorrectionHistoryRecord } = snap);
  initStage = "db-client";
  client = new pg.Client({ connectionString: dsn });
  // 연결 단절(COMMIT 응답 유실 등)에서 pg 가 내는 'error' 이벤트를 삼키지 않으면 프로세스가 즉시 종료되어
  // 불명확 상태를 보고할 수 없다 — 여기서 보관하고 해당 query 예외로 판정한다(EXT-R7-12).
  client.on("error", (error) => { clientSocketError = error; });
  initStage = "db-connect";
  await client.connect();
  initStage = "ready";
} catch (error) {
  const code = initStage === "pg-module" ? "ENV_PG_MODULE_UNAVAILABLE"
    : initStage === "module-import" ? "ENV_MODULE_LOAD_FAILED"
      : initStage === "module-contract" ? "ENV_CONTRACT_MISSING"
        : initStage === "db-client" ? "DB_CLIENT_INIT_FAILED"
          : "DB_CONNECT_FAILED";
  out(initializationFailurePayload(code, initStage, error), 1);
}

/**
 * EXT-R11-03: 최종 R11-G v3 봉투 호환 신뢰 판정.
 *   product 모듈의 classifyCorrectionHistoryRowForRollback 은 봉투 "형상·봉인"만 해독하므로,
 *   동일 공시의 다른 행에서 복사된 v3 봉투(originCorrectionId != 이 행 id)나 다른 공시의 출처를
 *   결박한 v3 봉투(originReceiptNo/originDisclosureId != 행 접수번호·공시 id)도 direct 로 통과한다.
 *   제품 모듈의 귀속 판정(evaluateDirectAttribution)은 이들을 unverified 로 거부하므로, 가드도 같은 기준으로
 *   fail-closed(block_untrusted) 처리한다. v2 봉투·레거시(비봉투)의 기존 계약은 바꾸지 않는다.
 */
/**
 * EXT-R14-06: RESTORE 대상 행(restoreOfCorrectionId)의 신원을 엄격히 검증한다.
 *   "대상 신원이 명시적으로 불일치하지 않음" ≠ "대상 신원이 독립적으로 입증됨".
 *   대상 접수번호 부재·공시 ID 형상 오류는 불일치 검사를 건너뛰는 대신 입증 불가(unproven)로 반환한다.
 *   통과 시 null. */
function restoreTargetIdentityIssue(target, receipt, disclosureId) {
  const targetReceiptRaw = target.receiptNo !== undefined ? target.receiptNo : target.receipt_no;
  const targetDisclosureRaw = target.disclosureId !== undefined ? target.disclosureId : target.disclosure_id;
  const targetReceipt = typeof targetReceiptRaw === "string" && targetReceiptRaw.trim().length > 0 ? targetReceiptRaw : null;
  if (targetReceipt === null) return { status: "unproven", issue: "RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT" };
  const targetDisclosure = typeof targetDisclosureRaw === "number" && Number.isSafeInteger(targetDisclosureRaw) && targetDisclosureRaw > 0
    ? targetDisclosureRaw : null;
  if (targetDisclosure === null) return { status: "unproven", issue: "RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID" };
  if (targetReceipt !== receipt || targetDisclosure !== disclosureId) {
    return { status: "conflict", issue: "RESTORE_TARGET_FOREIGN_SCOPE" };
  }
  const targetId = typeof target.id === "number" && Number.isSafeInteger(target.id) && target.id > 0 ? target.id : null;
  if (targetId === null) return { status: "unproven", issue: "RESTORE_TARGET_IDENTITY_ABSENT" };
  return null;
}
/** EXT-R14-06: 대상 행 자신의 원천 귀속을 검증한다 — 같은 공시 안의 다른 행 봉투(originCorrectionId 불일치)나
 *  다른 공시의 출처를 가리키는 대상 봉투는 "동일 공시 내 상충 복원 계보"(conflict)로 차단한다. 통과 시 null. */
function restoreTargetAttributionIssue(targetDecoded, targetId, receipt, disclosureId) {
  if (!targetDecoded || targetDecoded.kind !== "direct") return { status: "unproven", issue: "RESTORE_TARGET_UNVERIFIED" };
  if (targetDecoded.envelopeVersion === 3) {
    if (targetDecoded.originReceiptNo === null || targetDecoded.originDisclosureId === null) {
      return { status: "unproven", issue: "RESTORE_TARGET_UNVERIFIED" };
    }
    if (targetDecoded.originReceiptNo !== receipt || targetDecoded.originDisclosureId !== disclosureId) {
      return { status: "conflict", issue: "RESTORE_TARGET_ATTRIBUTION_SCOPE_MISMATCH" };
    }
    if (targetDecoded.originCorrectionId !== null && targetDecoded.originCorrectionId !== targetId) {
      return { status: "conflict", issue: "RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH" };
    }
  }
  return null;
}
function rollbackTrustIssue(record, action, rowsById) {
  if (action.kind !== "downgrade_to_draft") return null;
  if (typeof decodeCorrectionHistoryRecord !== "function") return "ENV_CONTRACT_MISSING";
  let decoded;
  try {
    decoded = decodeCorrectionHistoryRecord({ correctedExtracted: record.correctedExtracted, id: record.id ?? action.rowId ?? null });
  } catch (error) {
    return "ENVELOPE_DECODE_FAILED";
  }
  if (!decoded || decoded.kind !== "direct") return decoded?.issue ?? "UNVERIFIED_ENVELOPE";
  if (decoded.envelopeVersion !== 3) return null;
  const rowId = typeof record.id === "number" && Number.isSafeInteger(record.id) && record.id > 0 ? record.id : action.rowId;
  if (decoded.originCorrectionId !== null && decoded.originCorrectionId !== undefined && decoded.originCorrectionId !== rowId) {
    return "ORIGIN_ROW_ID_MISMATCH";
  }
  const receiptRaw = record.receiptNo !== undefined ? record.receiptNo : record.receipt_no;
  const receipt = typeof receiptRaw === "string" && receiptRaw.length > 0 ? receiptRaw : null;
  const disclosureRaw = record.disclosureId !== undefined ? record.disclosureId : record.disclosure_id;
  const disclosureId = typeof disclosureRaw === "number" && Number.isSafeInteger(disclosureRaw) && disclosureRaw > 0 ? disclosureRaw : null;
  if (decoded.originReceiptNo === null || decoded.originDisclosureId === null) return "ORIGIN_PROVENANCE_ABSENT";
  if (receipt === null || disclosureId === null) return "ORIGIN_PROVENANCE_ABSENT";
  if (decoded.originReceiptNo !== receipt || decoded.originDisclosureId !== disclosureId) return "ORIGIN_PROVENANCE_MISMATCH";
  if (decoded.operation === "RESTORE" && decoded.restoreOfCorrectionId !== null) {
    const target = rowsById ? rowsById.get(decoded.restoreOfCorrectionId) : undefined;
    if (!target) return "RESTORE_TARGET_MISSING";
    // EXT-R14-06: 대상 신원 부재·형상 오류를 건너뛰지 않는다(입증 불가 → 격리).
    const targetIdentityIssue = restoreTargetIdentityIssue(target, receipt, disclosureId);
    if (targetIdentityIssue) return targetIdentityIssue.issue;
    let targetDecoded = null;
    try {
      targetDecoded = decodeCorrectionHistoryRecord({ correctedExtracted: target.correctedExtracted, id: target.id ?? decoded.restoreOfCorrectionId });
    } catch (error) { targetDecoded = null; }
    const targetAttributionIssue = restoreTargetAttributionIssue(targetDecoded, target.id, receipt, disclosureId);
    if (targetAttributionIssue) return targetAttributionIssue.issue;
    if (targetDecoded.source !== decoded.source) return "RESTORE_SOURCE_ATTRIBUTION_MISMATCH";
  }
  return null;
}
/** EXT-R12-02 + EXT-R13-05: v3 원천 귀속(provenance) 충돌·미입증 issue — 일반 호환 예외(--allow-untrusted)로 해제 금지(강제 격리).
 *  이런 issue 는 "복원 가능한 초안 JSON 이 있다"는 사실만으로 현재 행/현재 공시에 귀속될 권한이 없다.
 *  자동으로 신뢰 가능한 업무 초안(downgrade_to_draft)으로 승격하지 않도록 fallbackDraft 를 보존하지 않는다.
 *  EXT-R13-05: 형상 손상 행에서 독립 재판정으로 나오는 출처 미입증/충돌 issue 도 같은 강제 격리 집합에 넣는다. */
const PROVENANCE_QUARANTINE_ISSUES = Object.freeze(new Set([
  "ORIGIN_ROW_ID_MISMATCH", "ORIGIN_PROVENANCE_ABSENT", "ORIGIN_PROVENANCE_MISMATCH",
  "RESTORE_TARGET_MISSING", "RESTORE_TARGET_FOREIGN_SCOPE", "RESTORE_TARGET_UNVERIFIED",
  "RESTORE_SOURCE_ATTRIBUTION_MISMATCH", "ENVELOPE_DECODE_FAILED", "ENV_CONTRACT_MISSING",
  // EXT-R13-05: 형상 손상 + 출처 미입증/충돌 복합 경로의 독립 재판정 issue.
  "ORIGIN_PROVENANCE_INVALID", "OPERATION_TARGET_LINK_MISMATCH", "RESTORE_TARGET_NOT_PRECEDING",
  "V2_ORIGIN_UNBOUND", "UNSUPPORTED_ENVELOPE_VERSION", "UNVERIFIED_ENVELOPE",
  // EXT-R14-06: RESTORE 대상 신원 부재·형상 오류·대상 원천 귀속 상충.
  "RESTORE_TARGET_IDENTITY_ABSENT", "RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT", "RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID",
  "RESTORE_TARGET_ATTRIBUTION_SCOPE_MISMATCH", "RESTORE_TARGET_ATTRIBUTION_ROW_MISMATCH",
]));
const PROVENANCE_UNPROVEN_ISSUES = Object.freeze(new Set([
  "ORIGIN_PROVENANCE_ABSENT", "ORIGIN_PROVENANCE_INVALID", "ENVELOPE_DECODE_FAILED", "ENV_CONTRACT_MISSING",
  "RESTORE_TARGET_UNVERIFIED", "OPERATION_TARGET_LINK_MISMATCH", "V2_ORIGIN_UNBOUND",
  "UNSUPPORTED_ENVELOPE_VERSION", "UNVERIFIED_ENVELOPE",
  // EXT-R14-06: 신원 부재·형상 오류는 불일치가 아니라 입증 불가(unproven)다.
  "RESTORE_TARGET_IDENTITY_ABSENT", "RESTORE_TARGET_RECEIPT_IDENTITY_ABSENT", "RESTORE_TARGET_DISCLOSURE_IDENTITY_INVALID",
]));
const provenanceStatusForIssue = (issue) => (PROVENANCE_UNPROVEN_ISSUES.has(issue) ? "unproven" : "conflict");
function rawSubmittedDraftOf(record) {
  const raw = record?.correctedExtracted;
  return raw && typeof raw === "object" && !Array.isArray(raw)
    && raw.submittedDraft && typeof raw.submittedDraft === "object" && !Array.isArray(raw.submittedDraft)
    ? raw.submittedDraft : null;
}
/** EXT-R13-05: 형상이 손상된(제품 분류기가 비신뢰로 판정한) 행의 출처를 씰(integrity)과 독립으로 재판정한다.
 *  형상과 원천 신뢰도를 상호 배타적 단일 분류로 처리하지 않고 두 축으로 분리하기 위한 근거다.
 *   · v3 원시 봉투: originReceiptNo·originDisclosureId·originCorrectionId(선택)·operation/restoreOf 계보를
 *     행의 id·접수번호·공시 id 와 직접 대조한다(봉인 검증에 의존하지 않는다).
 *       - 모두 일치하고 계보가 확인되면 "proven" (손상+독립 입증 → 제한적 기존 호환 계약 검토 대상)
 *       - 출처 값이 없거나 형식이 유효하지 않거나 확인 불가하면 "unproven"
 *       - 출처 값이 이 행과 다르면 "conflict"
 *   · v2 봉투(출처 미결박)·미지원 버전·비객체: 출처를 입증할 수 없다 → "unproven".
 *   · 검증 기준 §9.3.5: 출처 필드 자체가 해독되지 않는 경우, 지원하지 않는 버전, 원천 입증 불가 자료 구분. */
function independentShapeProvenance(record, rowsById) {
  const raw = record?.correctedExtracted;
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return { status: "unproven", issue: "ORIGIN_PROVENANCE_ABSENT", envelopeVersion: null };
  }
  const version = raw.__d03CorrectionHistory;
  const envelopeVersion = typeof version === "number" && Number.isSafeInteger(version) ? version : null;
  const rowId = typeof record.id === "number" && Number.isSafeInteger(record.id) && record.id > 0 ? record.id : null;
  const receiptRaw = record.receiptNo !== undefined ? record.receiptNo : record.receipt_no;
  const receipt = typeof receiptRaw === "string" && receiptRaw.trim().length > 0 ? receiptRaw : null;
  const disclosureRaw = record.disclosureId !== undefined ? record.disclosureId : record.disclosure_id;
  const disclosureId = typeof disclosureRaw === "number" && Number.isSafeInteger(disclosureRaw) && disclosureRaw > 0 ? disclosureRaw : null;
  if (version !== 3) {
    if (version === 2) return { status: "unproven", issue: "V2_ORIGIN_UNBOUND", envelopeVersion };
    return { status: "unproven", issue: "UNSUPPORTED_ENVELOPE_VERSION", envelopeVersion };
  }
  if (rowId === null || receipt === null || disclosureId === null) {
    return { status: "unproven", issue: "ORIGIN_PROVENANCE_ABSENT", envelopeVersion: 3 };
  }
  if (Object.prototype.hasOwnProperty.call(raw, "originCorrectionId")) {
    const oc = raw.originCorrectionId;
    if (!(typeof oc === "number" && Number.isSafeInteger(oc) && oc > 0)) {
      return { status: "unproven", issue: "ORIGIN_PROVENANCE_INVALID", envelopeVersion: 3 };
    }
    if (oc !== rowId) return { status: "conflict", issue: "ORIGIN_ROW_ID_MISMATCH", envelopeVersion: 3 };
  }
  const originReceipt = typeof raw.originReceiptNo === "string" && raw.originReceiptNo.trim().length > 0 ? raw.originReceiptNo.trim() : null;
  const originDisclosure = typeof raw.originDisclosureId === "number" && Number.isSafeInteger(raw.originDisclosureId) && raw.originDisclosureId > 0
    ? raw.originDisclosureId : null;
  if (originReceipt === null || originDisclosure === null) {
    return { status: "unproven", issue: "ORIGIN_PROVENANCE_ABSENT", envelopeVersion: 3 };
  }
  if (originReceipt !== receipt || originDisclosure !== disclosureId) {
    return { status: "conflict", issue: "ORIGIN_PROVENANCE_MISMATCH", envelopeVersion: 3 };
  }
  const operation = raw.operation;
  const restoreOf = raw.restoreOfCorrectionId;
  if (operation === "EDIT") {
    if (restoreOf !== null) return { status: "conflict", issue: "OPERATION_TARGET_LINK_MISMATCH", envelopeVersion: 3 };
  } else if (operation === "RESTORE") {
    if (!(typeof restoreOf === "number" && Number.isSafeInteger(restoreOf) && restoreOf > 0)) {
      return { status: "unproven", issue: "OPERATION_TARGET_LINK_MISMATCH", envelopeVersion: 3 };
    }
    if (restoreOf >= rowId) return { status: "conflict", issue: "RESTORE_TARGET_NOT_PRECEDING", envelopeVersion: 3 };
    const target = rowsById ? rowsById.get(restoreOf) : undefined;
    if (!target) return { status: "conflict", issue: "RESTORE_TARGET_MISSING", envelopeVersion: 3 };
    // EXT-R14-06: 대상 접수번호 부재·공시 ID 형상 오류를 불일치 검사 생략으로 넘기지 않는다(입증 불가 → 격리).
    const targetIdentityIssue = restoreTargetIdentityIssue(target, receipt, disclosureId);
    if (targetIdentityIssue) return { ...targetIdentityIssue, envelopeVersion: 3 };
    let targetDecoded = null;
    try {
      targetDecoded = decodeCorrectionHistoryRecord({ correctedExtracted: target.correctedExtracted, id: target.id ?? restoreOf });
    } catch (error) { targetDecoded = null; }
    const targetAttributionIssue = restoreTargetAttributionIssue(targetDecoded, target.id, receipt, disclosureId);
    if (targetAttributionIssue) return { ...targetAttributionIssue, envelopeVersion: 3 };
    if (targetDecoded.source !== raw.source) return { status: "conflict", issue: "RESTORE_SOURCE_ATTRIBUTION_MISMATCH", envelopeVersion: 3 };
  } else {
    return { status: "unproven", issue: "ORIGIN_PROVENANCE_INVALID", envelopeVersion: 3 };
  }
  return { status: "proven", issue: null, envelopeVersion: 3 };
}
function classifyRowForRollback(record, rowsById) {
  const base = classifyCorrectionHistoryRowForRollback(record);
  if (!base || base.kind === "keep_legacy") return base;
  if (base.kind === "downgrade_to_draft") {
    const issue = rollbackTrustIssue(record, base, rowsById);
    if (issue === null) return base;
    const rawFallback = rawSubmittedDraftOf(record);
    // rollbackTrustIssue 는 base 가 direct(형상·봉인 정상)인데도 v3 귀속 판정에 실패한 경우에만 non-null 을 반환한다.
    // 따라서 여기서 나오는 issue 는 모두 원천 귀속(provenance) 충돌·미입증이며, 목록 밖의 새 issue 도 기본 격리(fail-closed)한다.
    return {
      kind: "block_untrusted", rowId: base.rowId ?? (typeof record.id === "number" ? record.id : null), issue,
      shapeIssue: null,
      issueClass: "provenance",
      provenanceStatus: provenanceStatusForIssue(issue),
      provenanceIssue: issue,
      knownProvenanceIssue: PROVENANCE_QUARANTINE_ISSUES.has(issue),
      // EXT-R12-02: 강제 격리 대상은 대체 초안을 결과에 싣지 않는다(자동 다운그레이드 금지).
      fallbackDraft: null,
      fallbackDraftWithheld: rawFallback !== null,
      exemptibleWithAllowUntrusted: false,
    };
  }
  if (base.kind === "block_untrusted") {
    const shapeIssue = base.issue ?? "UNVERIFIED_ENVELOPE";
    const rawFallback = rawSubmittedDraftOf(record);
    // EXT-R13-05: 형상 손상/미지원 행도 출처를 독립 재판정한다 — 형상 오류를 이유로 출처 검사를 건너뛰지 않는다.
    const provenance = independentShapeProvenance(record, rowsById);
    if (provenance.status === "proven") {
      // 형상 손상 + 출처 독립 입증: 제한적 기존 호환 계약(--allow-untrusted + 대체 초안) 유지.
      return {
        ...base, rowId: base.rowId ?? (typeof record.id === "number" ? record.id : null),
        issue: shapeIssue, shapeIssue,
        issueClass: "shape", provenanceStatus: "proven", provenanceIssue: null,
        fallbackDraft: rawFallback,
        fallbackDraftWithheld: false,
        exemptibleWithAllowUntrusted: Boolean(rawFallback),
      };
    }
    // 형상 손상/미지원 + 출처 충돌·미입증 → 강제 격리. 대체 초안은 보존하지 않는다(신규 원본으로 승격 금지).
    const provenanceIssue = provenance.issue ?? "ORIGIN_PROVENANCE_ABSENT";
    return {
      kind: "block_untrusted", rowId: base.rowId ?? (typeof record.id === "number" ? record.id : null),
      issue: provenanceIssue, shapeIssue,
      issueClass: "provenance", provenanceStatus: provenance.status, provenanceIssue,
      knownProvenanceIssue: PROVENANCE_QUARANTINE_ISSUES.has(provenanceIssue),
      fallbackDraft: null,
      fallbackDraftWithheld: rawFallback !== null,
      exemptibleWithAllowUntrusted: false,
    };
  }
  return base;
}
function planRollbackRows(records) {
  const rowsById = new Map();
  for (const record of records) {
    const id = typeof record.id === "number" && Number.isSafeInteger(record.id) && record.id > 0 ? record.id : null;
    if (id !== null) rowsById.set(id, record);
  }
  return records.map((record) => ({ record, action: classifyRowForRollback(record, rowsById) }));
}
/** product summarize 와 같은 형식이되, v3 신뢰 판정이 반영된 분류 결과로 집계한다. */
function summarizeRollbackPlans(records, plans) {
  let legacyRows = 0;
  let directEnvelopeRows = 0;
  let untrustedEnvelopeRows = 0;
  const blockedRowIds = [];
  const provenanceBlockedRowIds = [];
  for (const { record, action } of plans) {
    if (action.kind === "keep_legacy") legacyRows += 1;
    else if (action.kind === "downgrade_to_draft") directEnvelopeRows += 1;
    else {
      untrustedEnvelopeRows += 1;
      const blockedId = action.rowId ?? (typeof record.id === "number" ? record.id : null);
      blockedRowIds.push(blockedId);
      if (action.issueClass === "provenance") provenanceBlockedRowIds.push(blockedId);
    }
  }
  const envelopeRows = directEnvelopeRows + untrustedEnvelopeRows;
  return {
    total: records.length, legacyRows, directEnvelopeRows, untrustedEnvelopeRows, envelopeRows, blockedRowIds,
    provenanceBlockedRowIds,
    rollbackSafeWithoutDowngrade: envelopeRows === 0,
    rollbackSafeAfterDowngrade: untrustedEnvelopeRows === 0 && provenanceBlockedRowIds.length === 0,
  };
}

/* EXT-R12-01/R12-06: DB 클라이언트 생성·연결은 위 시작 계약 검사 뒤에만 수행된다(검사 실패 시 연결 전 중단). */

/** EXT-R9-11(b): 외부 재확인·재대조의 모든 조회를 하나의 읽기 전용 REPEATABLE READ 스냅샷으로 묶는다.
 *  PostgreSQL 은 트랜잭션의 첫 질의 시점에 스냅샷을 고정하므로, 대상 신원·봉투 잔여 수·대상 행이
 *  모두 같은 시점의 상태를 본다(서로 다른 조회 시점의 결과를 결합하지 않는다). */
const RECHECK_SNAPSHOT_BEGIN_SQL = "BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY";
/**
 * EXT-R10-16: 스냅샷은 "요청한 설정"과 "서버가 실제로 보고한 설정"을 나눠 기록한다.
 *   · snapshotRequested           — 요청한 BEGIN 문·격리수준·읽기 전용
 *   · snapshotBeginAccepted       — 서버가 BEGIN 문을 오류 없이 수락했는지
 *   · snapshotServerSettingsVerified — 서버 관측값이 repeatable read + read only 인지
 *   · snapshotConsistencyConfirmed   — BEGIN 수락 && 서버 설정 확인 (단일 스냅샷 일관성이 입증된 상태)
 *   서버 설정 조회가 실패하거나 관측값이 기대와 다르면 snapshotConsistencyConfirmed=false 이며,
 *   이 상태를 externalRecheckVerified=true 의 근거로 쓰지 않는다.
 *   (하위 호환 별칭 isolationLevel/readOnly/singleTransaction/beginStatement 는 "요청값"이며,
 *    관측값은 serverIsolation/serverReadOnly 에 들어간다.)
 */
async function beginConsistentSnapshot(ext) {
  const snapshotRequested = {
    isolationLevel: "REPEATABLE READ", readOnly: true, singleTransaction: true, statement: RECHECK_SNAPSHOT_BEGIN_SQL,
  };
  const aliases = {
    isolationLevel: "REPEATABLE READ", readOnly: true, singleTransaction: true, beginStatement: RECHECK_SNAPSHOT_BEGIN_SQL,
  };
  try {
    await ext.query(RECHECK_SNAPSHOT_BEGIN_SQL);
  } catch (error) {
    return {
      snapshotRequested, snapshotBeginAccepted: false, snapshotBeginError: String(error && error.message),
      snapshotServerSettingsVerified: false, snapshotConsistencyConfirmed: false, snapshotSettingsError: null,
      ...aliases, serverIsolation: null, serverReadOnly: null,
    };
  }
  let serverIsolation = null;
  let serverReadOnly = null;
  let snapshotSettingsError = null;
  try {
    const st = await ext.query(
      `SELECT current_setting('transaction_isolation') AS isolation, current_setting('transaction_read_only') AS read_only`);
    serverIsolation = st.rows[0]?.isolation ?? null;
    serverReadOnly = st.rows[0]?.read_only === "on" ? true : (st.rows[0]?.read_only === "off" ? false : null);
  } catch (error) {
    snapshotSettingsError = String(error && error.message);
  }
  const snapshotServerSettingsVerified = serverIsolation === "repeatable read" && serverReadOnly === true;
  return {
    snapshotRequested, snapshotBeginAccepted: true, snapshotBeginError: null,
    snapshotServerSettingsVerified, snapshotConsistencyConfirmed: snapshotServerSettingsVerified,
    snapshotSettingsError,
    ...aliases, serverIsolation, serverReadOnly,
  };
}

/** EXT-R8-11 + EXT-R9-11(a): 별도 연결의 대상 환경 신원이 커밋 시점(락 보유) 신원과 같은지 검사한다.
 *  결측(양쪽 결측 포함)은 일치가 아니라 ENV_IDENTITY_UNPROVEN 이다. */
async function verifyExternalIdentity(ext, expectedIdentity) {
  const extIdentity = await readTargetIdentity(ext);
  const comparison = compareRequiredIdentity(expectedIdentity, extIdentity);
  const pick = (t) => (t ? {
    database: t.database, schema: t.schema, table: t.table, tableOid: t.tableOid,
    systemIdentifier: t.systemIdentifier, schemaFingerprint: t.schemaFingerprint,
    currentSchemaObserved: t.currentSchemaObserved ?? null, searchPathObserved: t.searchPathObserved ?? null,
  } : null);
  return {
    verdict: comparison.verdict,
    code: comparison.verdict === "ENV_IDENTITY_UNPROVEN" ? "ENV_IDENTITY_UNPROVEN" : null,
    drift: comparison.mismatches,
    unproven: comparison.unproven,
    attributes: comparison.attributes,
    expected: pick(expectedIdentity),
    current: pick(extIdentity),
    currentReadErrors: extIdentity?.readErrors ?? null,
  };
}

/** 커밋 성공 뒤 별도 연결로 다운그레이드 결과를 확인한다(실패 시 호출자가 COMMITTED_RECHECK_FAILED 로 분리).
 *  EXT-R8-11: 대상 환경 신원 + 행 신원 집합(id·receipt_no·disclosure_id) + 기대 내용을 함께 대조한다.
 *  EXT-R9-11(a): 신원 결측은 ENV_IDENTITY_UNPROVEN 으로 MATCH 불인정. (b): 단일 REPEATABLE READ 스냅샷. */
async function externalVerifyDowngrade(rows, expectedIdentity) {
  const ext = new pg.Client({ connectionString: dsn });
  let snapshot = null;
  let snapshotOpen = false;
  try {
    if (TEST_FAULT.split(",").includes("recheck-connect-fail")) fault("recheck-connect-fail");
    await ext.connect();
    snapshot = await beginConsistentSnapshot(ext);
    snapshotOpen = true;
    const identityStatus = await verifyExternalIdentity(ext, expectedIdentity);
    const c = await ext.query(`SELECT count(*)::int AS n FROM ${TABLE} WHERE corrected_extracted ? '__d03CorrectionHistory'`);
    const res = await ext.query(
      `SELECT id, receipt_no, disclosure_id, corrected_extracted FROM ${TABLE} WHERE id = ANY($1::int[])`,
      [rows.map((r) => r.id)]);
    const byId = new Map(res.rows.map((r) => [r.id, r]));
    const mismatchIds = [];
    const identityMismatchIds = [];
    for (const row of rows) {
      const dbRow = byId.get(row.id);
      if (!dbRow) { mismatchIds.push(row.id); identityMismatchIds.push(row.id); continue; }
      if (!rowIdentityMatches(row, dbRow)) { identityMismatchIds.push(row.id); continue; }
      if (!jsonEqual(dbRow.corrected_extracted, row.downgradedDraft)) mismatchIds.push(row.id);
    }
    return {
      envelopesAfter: c.rows[0].n, rowValueMismatchIds: mismatchIds, rowIdentityMismatchIds: identityMismatchIds,
      expectedRowIdentityFingerprint: identitySetFingerprint(rows), identityStatus, snapshot,
      snapshotConsistencyConfirmed: snapshot?.snapshotConsistencyConfirmed === true,
      ok: identityStatus.verdict === "MATCH" && c.rows[0].n === 0
        && mismatchIds.length === 0 && identityMismatchIds.length === 0
        && snapshot?.snapshotConsistencyConfirmed === true,
    };
  } finally {
    if (snapshotOpen) { try { await ext.query("ROLLBACK"); } catch {} }
    await ext.end().catch(() => {});
  }
}

async function externalVerifyRestore(rows, expectedIdentity) {
  const ext = new pg.Client({ connectionString: dsn });
  let snapshot = null;
  let snapshotOpen = false;
  try {
    if (TEST_FAULT.split(",").includes("recheck-connect-fail")) fault("recheck-connect-fail");
    await ext.connect();
    snapshot = await beginConsistentSnapshot(ext);
    snapshotOpen = true;
    const identityStatus = await verifyExternalIdentity(ext, expectedIdentity);
    const c = await ext.query(`SELECT count(*)::int AS n FROM ${TABLE} WHERE corrected_extracted ? '__d03CorrectionHistory'`);
    const res = await ext.query(
      `SELECT id, receipt_no, disclosure_id, corrected_extracted FROM ${TABLE} WHERE id = ANY($1::int[])`,
      [rows.map((r) => r.id)]);
    const byId = new Map(res.rows.map((r) => [r.id, r]));
    const mismatchIds = [];
    const identityMismatchIds = [];
    for (const row of rows) {
      const dbRow = byId.get(row.id);
      if (!dbRow) { mismatchIds.push(row.id); identityMismatchIds.push(row.id); continue; }
      if (!rowIdentityMatches(row, dbRow)) { identityMismatchIds.push(row.id); continue; }
      if (!jsonEqual(dbRow.corrected_extracted, row.originalCorrectedExtracted)) mismatchIds.push(row.id);
    }
    return {
      envelopesAfter: c.rows[0].n, mismatchIds, rowIdentityMismatchIds: identityMismatchIds,
      expectedRowIdentityFingerprint: identitySetFingerprint(rows), identityStatus, snapshot,
      snapshotConsistencyConfirmed: snapshot?.snapshotConsistencyConfirmed === true,
      ok: identityStatus.verdict === "MATCH" && mismatchIds.length === 0 && identityMismatchIds.length === 0
        && snapshot?.snapshotConsistencyConfirmed === true,
    };
  } finally {
    if (snapshotOpen) { try { await ext.query("ROLLBACK"); } catch {} }
    await ext.end().catch(() => {});
  }
}

/** COMMIT 결과 불명확 시 별도 연결로 DB 실제 모습을 조사한다(정보 제공용 — commitOutcome 은 UNKNOWN 유지).
 *  EXT-R8-11: 재대조 연결의 대상 환경 신원과 행 신원(id+receipt_no+disclosure_id) 집합이 불일치하면
 *  커밋/원복 어느 쪽으로도 단정하지 않고 거부한다. */
async function reconcileDowngradeOutcome(backupRows, expectedIdentity) {
  const recon = { performed: true, reachedDatabase: false, apparentState: "UNREACHABLE", envelopesAfter: null,
    rowStates: [], identityStatus: null, rowIdentityMismatchIds: [], expectedRowIdentityFingerprint: identitySetFingerprint(backupRows),
    snapshot: null, snapshotConsistencyConfirmed: false, error: null };
  let ext = null;
  let snapshotOpen = false;
  try {
    if (TEST_FAULT.split(",").includes("recheck-connect-fail")) fault("recheck-connect-fail");
    ext = new pg.Client({ connectionString: dsn });
    await ext.connect();
    recon.reachedDatabase = true;
    recon.snapshot = await beginConsistentSnapshot(ext);
    recon.snapshotConsistencyConfirmed = recon.snapshot?.snapshotConsistencyConfirmed === true;
    snapshotOpen = true;
    recon.identityStatus = await verifyExternalIdentity(ext, expectedIdentity);
    const res = await ext.query(
      `SELECT id, disclosure_id, receipt_no, previous_extracted, corrected_extracted, reason, created_at FROM ${TABLE} ORDER BY id ASC`);
    const rows = res.rows.map((r) => ({
      id: r.id, disclosureId: r.disclosure_id, receiptNo: r.receipt_no, correctedExtracted: r.corrected_extracted,
    }));
    const byId = new Map(rows.map((r) => [r.id, r]));
    let downgraded = 0;
    let original = 0;
    let identityMismatch = 0;
    for (const bRow of backupRows) {
      const dbRow = byId.get(bRow.id);
      let state;
      if (!dbRow) state = "missing";
      else if (!rowIdentityMatches(bRow, dbRow)) {
        state = "identity_mismatch"; identityMismatch += 1; recon.rowIdentityMismatchIds.push(bRow.id);
      } else if (jsonEqual(dbRow.correctedExtracted, bRow.downgradedDraft)) { state = "downgraded"; downgraded += 1; }
      else if (jsonEqual(dbRow.correctedExtracted, bRow.originalCorrectedExtracted)) { state = "original"; original += 1; }
      else state = "unexpected";
      recon.rowStates.push({ id: bRow.id, state });
    }
    recon.envelopesAfter = rows.filter((r) => hasEnvelopeMarker(r.correctedExtracted)).length;
    if (recon.identityStatus.verdict === "MISMATCH") recon.apparentState = "TARGET_IDENTITY_MISMATCH";
    else if (recon.identityStatus.verdict !== "MATCH") recon.apparentState = "ENV_IDENTITY_UNPROVEN";
    else if (!recon.snapshotConsistencyConfirmed) recon.apparentState = "SNAPSHOT_NOT_CONFIRMED";
    else if (identityMismatch > 0) recon.apparentState = "ROW_IDENTITY_MISMATCH";
    else if (downgraded === backupRows.length && recon.envelopesAfter === 0) recon.apparentState = "COMMITTED";
    else if (original === backupRows.length) recon.apparentState = "ROLLED_BACK";
    else recon.apparentState = "MIXED_OR_UNEXPECTED";
  } catch (error) {
    recon.error = String(error && error.message);
  } finally {
    if (ext && snapshotOpen) { try { await ext.query("ROLLBACK"); } catch {} }
    if (ext) await ext.end().catch(() => {});
  }
  return recon;
}

async function reconcileRestoreOutcome(backupRows, expectedIdentity) {
  const recon = { performed: true, reachedDatabase: false, apparentState: "UNREACHABLE", envelopesAfter: null,
    rowStates: [], identityStatus: null, rowIdentityMismatchIds: [], expectedRowIdentityFingerprint: identitySetFingerprint(backupRows),
    snapshot: null, snapshotConsistencyConfirmed: false, error: null };
  let ext = null;
  let snapshotOpen = false;
  try {
    if (TEST_FAULT.split(",").includes("recheck-connect-fail")) fault("recheck-connect-fail");
    ext = new pg.Client({ connectionString: dsn });
    await ext.connect();
    recon.reachedDatabase = true;
    recon.snapshot = await beginConsistentSnapshot(ext);
    recon.snapshotConsistencyConfirmed = recon.snapshot?.snapshotConsistencyConfirmed === true;
    snapshotOpen = true;
    recon.identityStatus = await verifyExternalIdentity(ext, expectedIdentity);
    const res = await ext.query(`SELECT id, disclosure_id, receipt_no, corrected_extracted FROM ${TABLE} ORDER BY id ASC`);
    const rows = res.rows.map((r) => ({
      id: r.id, disclosureId: r.disclosure_id, receiptNo: r.receipt_no, correctedExtracted: r.corrected_extracted,
    }));
    const byId = new Map(rows.map((r) => [r.id, r]));
    let restored = 0;
    let stillDowngraded = 0;
    let identityMismatch = 0;
    for (const bRow of backupRows) {
      const dbRow = byId.get(bRow.id);
      let state;
      if (!dbRow) state = "missing";
      else if (!rowIdentityMatches(bRow, dbRow)) {
        state = "identity_mismatch"; identityMismatch += 1; recon.rowIdentityMismatchIds.push(bRow.id);
      } else if (jsonEqual(dbRow.correctedExtracted, bRow.originalCorrectedExtracted)) { state = "restored"; restored += 1; }
      else if (jsonEqual(dbRow.correctedExtracted, bRow.downgradedDraft)) { state = "still_downgraded"; stillDowngraded += 1; }
      else state = "unexpected";
      recon.rowStates.push({ id: bRow.id, state });
    }
    recon.envelopesAfter = rows.filter((r) => hasEnvelopeMarker(r.correctedExtracted)).length;
    if (recon.identityStatus.verdict === "MISMATCH") recon.apparentState = "TARGET_IDENTITY_MISMATCH";
    else if (recon.identityStatus.verdict !== "MATCH") recon.apparentState = "ENV_IDENTITY_UNPROVEN";
    else if (!recon.snapshotConsistencyConfirmed) recon.apparentState = "SNAPSHOT_NOT_CONFIRMED";
    else if (identityMismatch > 0) recon.apparentState = "ROW_IDENTITY_MISMATCH";
    else if (restored === backupRows.length) recon.apparentState = "COMMITTED";
    else if (stillDowngraded === backupRows.length) recon.apparentState = "ROLLED_BACK";
    else recon.apparentState = "MIXED_OR_UNEXPECTED";
  } catch (error) {
    recon.error = String(error && error.message);
  } finally {
    if (ext && snapshotOpen) { try { await ext.query("ROLLBACK"); } catch {} }
    if (ext) await ext.end().catch(() => {});
  }
  return recon;
}

/**
 * EXT-R8-09: COMMIT 단계에서 서버가 트랜잭션을 "커밋 이전 확정 거부" 했다고 공식 SQLSTATE 의미상
 * 보장되는 코드만 화이트리스트로 인정한다.
 *   · 이전 구현의 /^[0-9A-Z]{5}$/ 형태 검사는 Node 오류(EPIPE 등)·연결 오류(08006/08007)·서버 종료
 *     (57P01~03)·내부 오류(XX000)·트랜잭션 클래스(40001/40P01)를 확정 롤백으로 오분류했다.
 *   · 화이트리스트 외의 모든 오류(코드 없음 포함)는 COMMIT_OUTCOME_UNKNOWN 으로 보존한다.
 */
const COMMIT_REJECTED_SQLSTATES = new Set([
  // Class 23 — integrity_constraint_violation (DEFERRABLE INITIALLY DEFERRED 제약·트리거가 COMMIT 시 실패 → 확정 롤백)
  "23000", "23001", "23502", "23503", "23505", "23514", "23P01",
  // Class 27 — triggered_data_change_violation
  "27000",
  // Class 44 — WITH CHECK OPTION violation (지연 검사가 COMMIT 시 실패 → 확정 롤백)
  "44000",
]);
function serverErrorEvidence(error) {
  if (!error || typeof error !== "object") return { serverResponse: false };
  const severity = typeof error.severity === "string" ? error.severity : null;
  const code = typeof error.code === "string" ? error.code : null;
  const routine = typeof error.routine === "string" ? error.routine : null;
  const file = typeof error.file === "string" ? error.file : null;
  const line = typeof error.line === "string" ? error.line : (typeof error.line === "number" ? String(error.line) : null);
  const serverResponse = Boolean(severity && code && (routine || file || line));
  return {
    serverResponse, severity, code, routine, file, line,
    schema: typeof error.schema === "string" ? error.schema : null,
    table: typeof error.table === "string" ? error.table : null,
    constraint: typeof error.constraint === "string" ? error.constraint : null,
    detail: typeof error.detail === "string" ? error.detail : null,
  };
}
/** EXT-R9-10: 숫자 코드 일치만으로 서버 거부를 단정하지 않는다.
 *  실제 PostgreSQL ErrorResponse 증거(severity + code + file/line/routine)가 있는 예외만 허용목록 코드와 대조한다.
 *  드라이버·클라이언트 수준 예외(서버 응답 미입증)는 허용목록 코드라도 ROLLED_BACK 이 아니라 COMMIT_OUTCOME_UNKNOWN 이다. */
function serverRejectedCommit(error) {
  const evidence = serverErrorEvidence(error);
  return Boolean(evidence.serverResponse && evidence.code && COMMIT_REJECTED_SQLSTATES.has(evidence.code));
}

try {
  if (mode === "check") {
    const targetIdentity = await readTargetIdentity();
    if (targetIdentity.tableOid === null) {
      out({
        mode, toolVersion: TOOL_VERSION,
        error: "target table not found in target schema (explicit schema lookup; search_path independent)",
        code: "TARGET_TABLE_ABSENT", targetIdentity,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        rollbackAllowed: false, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
        operationalEvidenceComplete: false, operationalCutoverReady: false, operationalCutoverComplete: false,
        atomicity: atomicityInfo("NOT_STARTED"),
      }, 4);
    }
    const records = await selectAll();
    const allPlans = planRollbackRows(records);
    const summary = summarizeRollbackPlans(records, allPlans);
    const plans = allPlans
      .filter((x) => x.action.kind !== "keep_legacy")
      .map((x) => ({
        id: x.record.id,
        kind: x.action.kind,
        issue: x.action.kind === "block_untrusted" ? x.action.issue : null,
        issueClass: x.action.kind === "block_untrusted" ? (x.action.issueClass ?? "shape") : null,
        exemptibleWithAllowUntrusted: x.action.kind === "block_untrusted" ? Boolean(x.action.exemptibleWithAllowUntrusted) : null,
        // EXT-R13-05: 형상 축과 원천 귀속 축을 분리 보고한다.
        shapeIssue: x.action.kind === "block_untrusted" ? (x.action.shapeIssue ?? null) : null,
        provenanceStatus: x.action.kind === "block_untrusted" ? (x.action.provenanceStatus ?? null) : null,
        provenanceIssue: x.action.kind === "block_untrusted" ? (x.action.provenanceIssue ?? null) : null,
      }));
    const remainingV2Count = summary.envelopeRows;
    // EXT-R10-15: check 는 "이번 연결이 읽은 public 대상 내부의 관찰"이다.
    //   관찰 봉투 수·그 대상 내부의 데이터 호환성과, 배포 대상 환경 동일성(승인 기준 신원 부재로 입증 불가)을
    //   분리 보고한다. check 단독으로 구버전 기동 허가(legacyCodeStartAllowed=true)나 운영 전환 완료를 선언하지 않는다.
    const dataCompatibleWithLegacyCode = remainingV2Count === 0;
    const observedAttributes = {};
    const identityUnverified = [];
    for (const field of REQUIRED_IDENTITY_FIELDS) {
      if (isMissingIdentityValue(targetIdentity[field])) { observedAttributes[field] = "UNVERIFIED"; identityUnverified.push(field); }
      else observedAttributes[field] = "OBSERVED";
    }
    out({
      mode, toolVersion: TOOL_VERSION, targetIdentity, summary, nonLegacyRows: plans,
      observedEnvelopeCount: remainingV2Count,
      remainingV2Count, remainingEnvelopeRows: remainingV2Count,
      dataCompatibleWithLegacyCode,
      legacyCompatible: dataCompatibleWithLegacyCode,
      deploymentTargetIdentityMatch: "UNVERIFIED",
      deploymentTargetIdentityVerified: false,
      deploymentTargetIdentityNote: "check 모드는 비교할 승인 기준 신원을 받지 않는다 — 이 연결이 public 대상에서 관찰한 결과일 뿐이며 배포 대상 환경과 같다는 입증이 아니다.",
      legacyCompatibilityVerified: false,
      legacyCodeStartAllowed: false,
      operationalEvidenceComplete: false,
      operationalCutoverReady: false,
      operationalCutoverComplete: false,
      rollbackAllowed: summary.rollbackSafeWithoutDowngrade,
      rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE,
      rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
      operationSucceeded: true,
      commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
      identityStatus: {
        verdict: "UNVERIFIED", code: "CHECK_MODE_NO_APPROVED_REFERENCE_IDENTITY",
        attributes: observedAttributes, mismatches: [], unverified: identityUnverified, blockingUnverified: [],
        note: "check 모드에는 비교할 승인 기준 신원이 없어 배포 대상 환경 동일성을 UNVERIFIED 로 분리 보고한다. 봉투 0건은 이 연결이 읽은 public 테이블 내부의 관찰이다.",
      },
      atomicity: atomicityInfo("NOT_STARTED"),
    }, summary.rollbackSafeWithoutDowngrade ? 0 : 2);
  }

  if (mode === "downgrade") {
    if (!backupPath) {
      out({ mode, toolVersion: TOOL_VERSION, error: "--backup FILE required for downgrade",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false, rollbackAllowed: false, operationSucceeded: false }, 1);
    }
    const targetIdentity = await readTargetIdentity();
    if (targetIdentity.tableOid === null) {
      out({ mode, toolVersion: TOOL_VERSION,
        error: "target table not found in target schema (explicit schema lookup; search_path independent)",
        code: "TARGET_TABLE_ABSENT", targetIdentity,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        rollbackAllowed: false, operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,
        legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
        databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
        operationalCutoverReady: false, operationalCutoverComplete: false,
        atomicity: atomicityInfo("NOT_STARTED") }, 4);
    }
    if (targetIdentity.missingRequiredColumns.length > 0) {
      out({ mode, toolVersion: TOOL_VERSION, error: "target table missing required columns", targetIdentity,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false, rollbackAllowed: false, operationSucceeded: false }, 1);
    }
    const generatedAt = new Date().toISOString();
    let writeGate = null;
    let lockedIdentity = null;
    let result = null;
    let summary = null;
    let onDisk = null;
    let sha256 = null;
    let commitAttempted = false;
    let commitResponseReceived = false;
    let transactionFact = "NOT_STARTED";
    let changedRowsCount = null;
    await client.query("BEGIN");
    transactionFact = "IN_TRANSACTION";
    let txOpen = true;
    try {
      writeGate = await acquireWriteGate();
      lockedIdentity = await readTargetIdentity();
      if (TEST_FAULT.split(",").includes("identity-drift-after-lock")) lockedIdentity.tableOid = `${lockedIdentity.tableOid}-drift`;
      const lockIdentityComparison = compareRequiredIdentity(targetIdentity, lockedIdentity);
      const drift = lockIdentityComparison.mismatches;
      if (drift.length > 0) {
        try { await client.query("ROLLBACK"); } catch {}
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, error: "target identity changed while acquiring write lock",
          code: "TARGET_IDENTITY_CHANGED", identityDrift: drift, databaseChanged: false, dbChanged: 0,
          commitOutcome: "NOT_STARTED", rollbackAllowed: false, reconciliationRequired: false,
          databaseOperationSucceeded: false, operationSucceeded: false,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      if (lockIdentityComparison.verdict === "ENV_IDENTITY_UNPROVEN") {
        try { await client.query("ROLLBACK"); } catch {}
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION,
          error: "required target identity cannot be confirmed before/after write lock — missing identity is not treated as match (fail-closed)",
          code: "ENV_IDENTITY_UNPROVEN", identityUnproven: lockIdentityComparison.unproven,
          identityComparison: lockIdentityComparison, databaseChanged: false, dbChanged: 0,
          commitOutcome: "NOT_STARTED", rollbackAllowed: false, reconciliationRequired: false,
          databaseOperationSucceeded: false,
          operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,
          legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      const records = await selectAll();
      const plans = planRollbackRows(records);
      summary = summarizeRollbackPlans(records, plans);
      const blocking = plans.filter((x) => x.action.kind === "block_untrusted");
      // EXT-R12-02: v3 원천 귀속 충돌(issueClass=provenance)은 일반 예외(--allow-untrusted)로 해제 금지(강제 격리).
      //   형상 손상 봉투(issueClass=shape)에 대체 초안이 있을 때만 --allow-untrusted 가 동작한다.
      const forcedQuarantine = blocking.filter((x) => x.action.issueClass === "provenance" || !x.action.exemptibleWithAllowUntrusted);
      const allowUntrusted = flag("allow-untrusted");
      if (blocking.length > 0 && (forcedQuarantine.length > 0 || !allowUntrusted)) {
        const provenanceQuarantined = blocking.some((x) => x.action.issueClass === "provenance");
        await client.query("ROLLBACK");
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, blocked: true, summary,
          code: provenanceQuarantined ? "UNTRUSTED_PROVENANCE_QUARANTINED" : "UNTRUSTED_ENVELOPE_BLOCKED",
          reason: provenanceQuarantined
            ? "v3 원천 귀속(originCorrectionId·공시 출처·RESTORE 계보)이 충돌하거나 입증되지 않는 봉투(형상 손상과 겹친 복합 행·미지원 버전 포함)는 강제 격리 대상입니다 — 일반 호환 예외(--allow-untrusted)로 해제할 수 없으며 별도 데이터 교정 승인이 필요합니다."
            : (forcedQuarantine.length > 0
              ? "비신뢰 봉투 중 대체 초안(submittedDraft)이 없는 행이 있어 자동 다운그레이드할 수 없습니다."
              : "비신뢰 봉투가 있어 기본 차단합니다(--allow-untrusted 는 형상 손상 봉투의 submittedDraft 대체에만 적용됩니다)."),
          blocking: blocking.map((x) => ({ id: x.record.id, issue: x.action.issue, issueClass: x.action.issueClass ?? "shape",
            shapeIssue: x.action.shapeIssue ?? null,
            provenanceStatus: x.action.provenanceStatus ?? null,
            provenanceIssue: x.action.provenanceIssue ?? null,
            hasFallbackDraft: Boolean(x.action.fallbackDraft), fallbackDraftWithheld: Boolean(x.action.fallbackDraftWithheld),
            exemptibleWithAllowUntrusted: Boolean(x.action.exemptibleWithAllowUntrusted) })),
          allowUntrustedRequested: allowUntrusted,
          forcedQuarantineRowIds: forcedQuarantine.map((x) => x.record.id),
          commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, rollbackAllowed: false, reconciliationRequired: false,
          operationSucceeded: false, remainingV2Count: summary.envelopeRows, remainingEnvelopeRows: summary.envelopeRows,
          databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: summary.envelopeRows === 0,
          legacyCompatible: summary.envelopeRows === 0, legacyCompatibilityVerified: true, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("NOT_STARTED"),
        }, 3);
      }
      const backupRows = [];
      for (const { record, action } of plans) {
        if (action.kind === "keep_legacy") continue;
        const downgradedDraft = action.kind === "downgrade_to_draft" ? action.draft : action.fallbackDraft;
        backupRows.push({
          id: record.id,
          disclosureId: record.disclosureId ?? null,
          receiptNo: record.receiptNo,
          action: action.kind,
          issue: action.kind === "block_untrusted" ? action.issue : null,
          operation: action.kind === "downgrade_to_draft" ? action.operation : null,
          source: action.kind === "downgrade_to_draft" ? action.source : null,
          restoreOfCorrectionId: action.kind === "downgrade_to_draft"
            ? (record.correctedExtracted?.restoreOfCorrectionId ?? null) : null,
          originalCorrectedExtracted: record.correctedExtracted,
          originalRowFingerprint: rowFingerprint(record),
          downgradedDraft,
          downgradedDraftFingerprint: draftFingerprint(downgradedDraft),
        });
      }
      if (backupRows.length === 0) {
        await client.query("ROLLBACK");
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, downgraded: 0, remainingEnvelopeRows: 0, rollbackAllowed: true,
          rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS, summaryBefore: summary,
          note: "다운그레이드 대상 봉투가 없습니다(레거시만 존재).", targetIdentity, lockedIdentity,
          commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
          operationSucceeded: true, remainingV2Count: 0,
          databaseOperationSucceeded: true, dataCompatibleWithLegacyCode: true,
          operationalEvidenceComplete: true, operationalCutoverPrerequisitesMet: false,
          legacyCompatible: true, legacyCompatibilityVerified: true, legacyCodeStartAllowed: true,
          writeGate, atomicity: atomicityInfo("NOT_STARTED"),
        }, 0);
      }

      // 4~6. 백업 생성(내구성·재읽기) → 백업 행 ↔ 실제 DB 대상 행 대조 (DB 변경 0 상태, 락 보유)
      const payload = {
        version: BACKUP_VERSION,
        tool: "rollback_guard.mjs",
        toolVersion: TOOL_VERSION,
        generatedAt,
        runId: EXECUTION_ID, // EXT-R14-09: 결과 전달 전면 실패(rc 7) 시에도 DB 변경·운영 증거를 실행 ID 로 재대조한다.
        workId: workId ?? null,
        environment: environment ?? null,
        target: targetIdentity,
        summaryBefore: summary,
        rows: backupRows,
      };
      sha256 = sha256Hex(JSON.stringify(payload));
      let backupInfo;
      try {
        backupInfo = writeBackupDurable(backupPath, payload, sha256);
      } catch (error) {
        if (txOpen) { try { await client.query("ROLLBACK"); } catch {} }
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        advisoryLocked = false;
        out({
          mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: error?.code ?? "BACKUP_FAILED",
          dirFsync: error?.dirFsync ?? null,
          backupFileRemoved: Boolean(error?.backupFileRemoved),
          backupFileRemoveAttempted: Boolean(error?.backupFileRemoveAttempted),
          backupFileRemoveError: error?.backupFileRemoveError ?? null,
          dbChanged: 0, databaseChanged: false,
          commitOutcome: "ROLLED_BACK", rollbackAllowed: false, reconciliationRequired: false,
          databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null,
          operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,
          legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("ROLLED_BACK"),
        }, 1);
      }
      fault("crash-after-backup");

      // 백업 파일 재독해 결과(디스크에 있는 것)를 다시 읽어 트랜잭션 안의 실제 DB 행과 대조한다.
      onDisk = JSON.parse(readFileSync(backupPath, "utf8"));
      const dbNow = await selectAll();
      const dbById = new Map(dbNow.map((r) => [r.id, r]));
      const compareErrors = [];
      for (const bRow of onDisk.rows) {
        const dbRow = dbById.get(bRow.id);
        if (!dbRow) { compareErrors.push(`row ${bRow.id}: missing in DB`); continue; }
        if (dbRow.receiptNo !== bRow.receiptNo) compareErrors.push(`row ${bRow.id}: receiptNo mismatch`);
        if ((dbRow.disclosureId ?? null) !== (bRow.disclosureId ?? null)) compareErrors.push(`row ${bRow.id}: disclosureId mismatch`);
        if (!jsonEqual(dbRow.correctedExtracted, bRow.originalCorrectedExtracted)) compareErrors.push(`row ${bRow.id}: original JSON mismatch`);
        if (rowFingerprint(dbRow) !== bRow.originalRowFingerprint) compareErrors.push(`row ${bRow.id}: row fingerprint mismatch`);
      }
      const envelopeIdsNow = dbNow.filter((r) => hasEnvelopeMarker(r.correctedExtracted)).map((r) => r.id).sort((a, b) => a - b);
      const backupIds = onDisk.rows.map((r) => r.id).sort((a, b) => a - b);
      if (JSON.stringify(envelopeIdsNow) !== JSON.stringify(backupIds)) {
        compareErrors.push(`envelope row set mismatch: db=[${envelopeIdsNow.join(",")}] backup=[${backupIds.join(",")}]`);
      }
      if (compareErrors.length > 0) {
        const e = new Error(`backup rows do not match DB target rows: ${compareErrors.join("; ")}`);
        e.code = "BACKUP_DB_COMPARE_MISMATCH";
        throw e;
      }
      if (TEST_HOLD_MS > 0) await sleep(TEST_HOLD_MS);

      // 7. 같은 트랜잭션에서 조건부 UPDATE (id + receipt_no + disclosure_id + 원본 JSON 일치)
      let updated = 0;
      for (const row of onDisk.rows) {
        const res = await client.query(
          `UPDATE ${TABLE}
              SET corrected_extracted = $2::jsonb
            WHERE id = $1 AND receipt_no = $3 AND disclosure_id IS NOT DISTINCT FROM $4
              AND corrected_extracted = $5::jsonb`,
          [row.id, JSON.stringify(row.downgradedDraft), row.receiptNo, row.disclosureId ?? null,
            JSON.stringify(row.originalCorrectedExtracted)],
        );
        if (res.rowCount !== 1) {
          const e = new Error(`row ${row.id} changed concurrently or identity mismatch (rowCount=${res.rowCount})`);
          e.code = "CONCURRENT_ROW_CHANGE";
          throw e;
        }
        updated += 1;
        if (updated === 1) fault("crash-mid-update");
      }
      changedRowsCount = updated;

      // 8. 같은 트랜잭션 안 검증: 잔여 봉투 0 · 치환값 일치 · 물리 행 신원·처리 행 수 일치 · 요약
      // EXT-R13-06: 제품 R13-A 와 대칭으로 변경 후 트랜잭션 내부 재조회에 물리 행 신원 대조(rowIdentityMatches +
      //   전체 행 신원 집합 지문)를 적용한다 —— 외부 재확인 전에 같은 트랜잭션에서 전체 원복하기 위해서다.
      const rowsAfter = await selectAll();
      const remaining = rowsAfter.filter((r) => hasEnvelopeMarker(r.correctedExtracted));
      const remainingEnvelopeRows = remaining.length;
      const afterById = new Map(rowsAfter.map((r) => [r.id, r]));
      const identityBefore = identitySetFingerprint(dbNow);
      const identityAfter = identitySetFingerprint(rowsAfter);
      const identityMismatchRows = [];
      const valueMismatchRows = [];
      for (const row of onDisk.rows) {
        const dbRow = afterById.get(row.id);
        if (!dbRow) { identityMismatchRows.push(row.id); valueMismatchRows.push(row.id); continue; }
        if (!rowIdentityMatches(row, dbRow)) { identityMismatchRows.push(row.id); continue; }
        if (!jsonEqual(dbRow.correctedExtracted, row.downgradedDraft)) valueMismatchRows.push(row.id);
      }
      if (identityMismatchRows.length > 0 || identityBefore !== identityAfter) {
        const e = new Error(`post-update physical row identity verification failed (rows=[${identityMismatchRows.join(",")}], identitySetStable=${identityBefore === identityAfter}) — rolling back`);
        e.code = "POST_UPDATE_IDENTITY_MISMATCH";
        e.identityMismatchRowIds = identityMismatchRows;
        e.identitySetStable = identityBefore === identityAfter;
        throw e;
      }
      if (changedRowsCount !== onDisk.rows.length) {
        const e = new Error(`post-update processed row count mismatch (updated=${changedRowsCount}, expected=${onDisk.rows.length}) — rolling back`);
        e.code = "POST_UPDATE_ROW_COUNT_MISMATCH";
        throw e;
      }
      if (valueMismatchRows.length > 0) {
        const e = new Error(`post-update verification failed for rows [${valueMismatchRows.join(",")}]`);
        e.code = "POST_UPDATE_VERIFY_FAILED";
        throw e;
      }
      if (remainingEnvelopeRows !== 0) {
        const e = new Error(`post-update verification failed: ${remainingEnvelopeRows} envelope row(s) remain`);
        e.code = "RESIDUAL_ENVELOPE_ROWS";
        throw e;
      }
      const summaryAfter = summarizeCorrectionHistoryRollback(rowsAfter);
      if (summaryAfter.envelopeRows !== 0) {
        const e = new Error("post-update verification failed: summary reports envelope rows");
        e.code = "RESIDUAL_ENVELOPE_SUMMARY";
        throw e;
      }

      // 9. 모든 조건 충족 시에만 COMMIT — 결과 불명확을 dbChanged 0 으로 보고하지 않는다(EXT-R7-12).
      // EXT-R9-10: 서버 ErrorResponse 증거(severity+code+file/line/routine)가 있는 허용목록 SQLSTATE 만 ROLLED_BACK,
      //   COMMIT 응답 명령 태그가 COMMIT 이 아니면 성공을 확정하지 않는다(COMMIT_TAG_MISMATCH → UNKNOWN).
      commitAttempted = true;
      transactionFact = "COMMIT_ATTEMPTED";
      let commitOutcome = "COMMIT_OUTCOME_UNKNOWN";
      let commitError = null;
      let commitErrorEvidence = null;
      try {
        const commitResult = await client.query("COMMIT");
        txOpen = false;
        if (commitResult && typeof commitResult === "object" && commitResult.command === "COMMIT") {
          commitResponseReceived = true;
          commitOutcome = "COMMITTED";
          transactionFact = "COMMITTED_CONFIRMED";
        } else {
          const e = new Error(`COMMIT command tag mismatch: expected COMMIT, got ${commitResult?.command ?? "missing"}`);
          e.code = "COMMIT_TAG_MISMATCH";
          commitError = e;
          commitErrorEvidence = serverErrorEvidence(e);
          commitOutcome = "COMMIT_OUTCOME_UNKNOWN";
          transactionFact = "OUTCOME_UNKNOWN";
        }
      } catch (error) {
        txOpen = false;
        commitError = error;
        commitErrorEvidence = serverErrorEvidence(error);
        commitOutcome = serverRejectedCommit(error) ? "ROLLED_BACK" : "COMMIT_OUTCOME_UNKNOWN";
        transactionFact = commitOutcome === "ROLLED_BACK" ? "ROLLBACK_CONFIRMED" : "OUTCOME_UNKNOWN";
      }
      const committedAt = new Date().toISOString();
      if (commitOutcome === "ROLLED_BACK") {
        advisoryLocked = false;
        out({
          mode, toolVersion: TOOL_VERSION,
          error: `COMMIT rejected by server: ${commitError?.message ?? "error"}`,
          code: commitError?.code ?? "COMMIT_REJECTED",
          commitOutcome, databaseChanged: false, dbChanged: 0, rollbackAllowed: false, reconciliationRequired: false,
          operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,
          legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
          operationalCutoverReady: false, operationalCutoverComplete: false,
          commitErrorCode: commitError?.code ?? null, commitErrorEvidence,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo(commitOutcome),
        }, 1);
      }
      if (commitOutcome === "COMMIT_OUTCOME_UNKNOWN") {
        advisoryLocked = false;
        const reconciliation = await reconcileDowngradeOutcome(onDisk.rows, lockedIdentity);
        out({
          mode, toolVersion: TOOL_VERSION,
          error: `COMMIT outcome unknown (${commitError?.message ?? commitError?.code ?? "connection error"}) — DB state must be reconciled before any retry or version change`,
          code: "COMMIT_OUTCOME_UNKNOWN",
          commitOutcome: "COMMIT_OUTCOME_UNKNOWN",
          commitResponseReceived: false,
          databaseChanged: null,
          dbChanged: null,
          rollbackAllowed: false,
          rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
          reconciliationRequired: true,
          reconciliation,
          backup: backupPath, backupSha256: sha256, backupBytes: backupInfo.bytes,
          remainingEnvelopeRows: reconciliation.envelopesAfter,
          remainingV2Count: reconciliation.envelopesAfter,
          operationSucceeded: null,
          legacyCompatible: false, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          databaseOperationSucceeded: null, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
          operationalCutoverReady: false, operationalCutoverComplete: false,
          commitErrorCode: commitError?.code ?? null, commitErrorEvidence,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMIT_OUTCOME_UNKNOWN"),
        }, 5);
      }
      fault("post-commit-assemble-fail");
      fault("crash-after-commit");

      // 10. 외부 재확인(별도 연결) + 커밋 완료 기록
      // EXT-R9-11(§14.3): DB COMMIT 성공·외부 재확인·완료 기록 보존을 각각 별도 필드로 구분한다.
      let externalRecheck = null;
      try {
        externalRecheck = await externalVerifyDowngrade(onDisk.rows, lockedIdentity);
      } catch (error) {
        externalRecheck = { ok: false, error: String(error && error.message) };
      }
      const recheckOk = Boolean(externalRecheck?.ok);
      const finalOutcome = recheckOk ? "COMMITTED" : "COMMITTED_RECHECK_FAILED";
      const remainingV2Count = recheckOk ? (externalRecheck?.envelopesAfter ?? null) : null;
      const legacyCompatible = recheckOk && remainingV2Count === 0;
      // EXT-R10-17: 완료 기록은 백업과 같은 내구성 절차(배타 생성 → 쓰기 → fsync(파일) → fsync(디렉터리) → 재읽기 대조)를 따른다.
      let commitRecordPath = null;
      let commitRecordDurable = false;
      let commitRecordWriteError = null;
      let commitRecordStage = null;
      let commitRecordVerification = null;
      let commitRecordSha256 = null;
      let commitRecordBytes = null;
      try {
        commitRecordPath = `${backupPath}.committed.json`;
        const recordText = JSON.stringify({
          toolVersion: TOOL_VERSION, runId: EXECUTION_ID, workId: workId ?? null, environment: environment ?? null,
          backupPath, backupSha256: sha256, committedAt, downgradedIds: onDisk.rows.map((r) => r.id),
          target: { database: targetIdentity.database, schema: targetIdentity.schema, table: targetIdentity.table },
          commitOutcome: finalOutcome, externalRecheck,
        }, null, 2) + "\n";
        const recordInfo = writeCommitRecordDurable(commitRecordPath, recordText, {
          commitOutcome: finalOutcome, backupSha256: sha256, backupPath, toolVersion: TOOL_VERSION, runId: EXECUTION_ID,
        });
        commitRecordDurable = recordInfo.durable === true;
        commitRecordSha256 = recordInfo.sha256;
        commitRecordBytes = recordInfo.bytes;
        commitRecordVerification = {
          created: recordInfo.stages.created, fileWrite: recordInfo.stages.fileWrite, fileFsync: recordInfo.fileFsync,
          dirFsync: recordInfo.dirFsync, dirFsyncDetail: recordInfo.dirFsyncDetail, readBackVerified: recordInfo.readBackVerified,
          fieldsVerified: recordInfo.fieldsVerified, bytes: recordInfo.bytes,
        };
      } catch (error) {
        commitRecordDurable = false;
        commitRecordWriteError = String(error?.code ?? "ERR");
        commitRecordStage = error?.commitRecordStage ?? null;
        commitRecordPath = `failed:${commitRecordWriteError}`;
        commitRecordVerification = {
          created: Boolean(error?.commitRecordCreated), removed: Boolean(error?.commitRecordRemoved),
          removeError: error?.commitRecordRemoveError ?? null, stages: error?.commitRecordStages ?? null,
          dirFsync: error?.dirFsync ?? null,
        };
      }
      // EXT-R10-18: DB 작업 성공·구버전 데이터 호환·운영 증거 완성·운영 전환 준비를 별도 계약으로 분리한다.
      //   운영 증거(완료 기록)가 미완성이면 DB 변경은 존재하되 구버전 기동을 허가하지 않고 rc 6 으로 종료한다.
      const operationalEvidenceComplete = recheckOk && commitRecordDurable;
      const operationalCutoverPrerequisitesMet = recheckOk && legacyCompatible && commitRecordDurable;
      const legacyCodeStartAllowed = recheckOk && legacyCompatible && commitRecordDurable;
      const downgradeExitCode = recheckOk ? (operationalEvidenceComplete ? 0 : 6) : 5;

      result = {
        mode, toolVersion: TOOL_VERSION, downgraded: onDisk.rows.length, backup: backupPath, backupSha256: sha256,
        backupBytes: backupInfo.bytes, readBackVerified: backupInfo.readBackVerified, dirFsync: backupInfo.dirFsync,
        dirFsyncDetail: backupInfo.dirFsyncDetail,
        summaryBefore: summary, summaryAfter, remainingEnvelopeRows: externalRecheck?.envelopesAfter ?? null,
        remainingV2Count,
        commitOutcome: finalOutcome,
        exitCodeMeaning: downgradeExitCode === 0 ? "COMMITTED_OPERATIONAL_EVIDENCE_COMPLETE"
          : (downgradeExitCode === 6 ? "COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE" : "COMMITTED_RECHECK_FAILED"),
        databaseChanged: true,
        dbChanged: onDisk.rows.length,
        // EXT-R12-04: databaseOperationSucceeded=서버가 DB COMMIT 을 확정했는가, externalRecheckVerified=재확인 성공 여부,
        //   operationSucceeded=전체 성공 조건(재확인 + 운영 증거 완성) — restore 경로와 같은 의미를 쓴다.
        operationSucceeded: operationalEvidenceComplete,
        externalRecheckVerified: recheckOk,
        databaseOperationSucceeded: true,
        dataCompatibleWithLegacyCode: recheckOk ? legacyCompatible : null,
        commitRecordDurable,
        commitRecordWriteError,
        commitRecordStage,
        commitRecordSha256,
        commitRecordBytes,
        commitRecordVerification,
        operationalEvidenceComplete,
        operationalCutoverReady: false,
        operationalCutoverPrerequisitesMet,
        operationalCutoverComplete: false,
        operationalCutoverNote: "가드 단독으로 운영 전환 준비를 선언하지 않는다(별도 통제 확인 필요). operationalCutoverPrerequisitesMet 는 DB 호환·외부 재확인·운영 증거 완성이라는 가드 관찰 조건만 뜻한다.",
        legacyCompatible,
        legacyCompatibilityVerified: recheckOk,
        legacyCodeStartAllowed,
        rollbackAllowed: legacyCompatible,
        rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE,
        rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
        operationalCutoverGuaranteed: false,
        // EXT-R12-05: rc 6(운영 증거 미완성)에서도 재대조·증거 복구 요구를 전 분기 동일하게 표기한다.
        //   reconciliationRequired·operatorInterventionRequired 는 applyStateContract 가 이 두 필드에서 파생한다.
        databaseReconciliationRequired: !recheckOk,
        evidenceRepairRequired: !operationalEvidenceComplete,
        order: ["identity", "write-gate", "lock-identity-recheck", "select-in-tx", "backup-write+fsync(file)+fsync(dir)+readback",
          "backup-vs-db-compare", "conditional-update", "in-tx-verify", "commit", "external-recheck"],
        writeGate, targetIdentity, lockedIdentity, committedAt, commitRecordPath, externalRecheck,
        atomicity: atomicityInfo(finalOutcome),
      };
      out(result, downgradeExitCode);
    } catch (error) {
      if (txOpen) { try { await client.query("ROLLBACK"); } catch {} }
      advisoryLocked = false;
      if (transactionFact === "COMMITTED_CONFIRMED") {
        // EXT-R11-08: COMMIT 응답 수신으로 확정된 DB 변경 사실을 후속 애플리케이션 예외가 되돌리지 않는다.
        //   ROLLED_BACK(databaseChanged=false)으로 보고하면 이미 커밋된 DB 를 재실행·오판하게 되므로
        //   COMMITTED·databaseChanged=true 를 유지하고 운영 증거 미완성·재대조 필요·기동 불허로 rc 6 종료한다.
        let reconciliation = null;
        if (onDisk && Array.isArray(onDisk.rows)) {
          try { reconciliation = await reconcileDowngradeOutcome(onDisk.rows, lockedIdentity); }
          catch (reconError) {
            reconciliation = { performed: true, reachedDatabase: false, apparentState: "UNREACHABLE", error: String(reconError && reconError.message) };
          }
        }
        out({
          mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: "POST_COMMIT_PROCESSING_FAILED",
          postCommitFailure: true, postCommitFailureStage: "after-commit-confirmed",
          commitOutcome: "COMMITTED", commitResponseReceived: true,
          exitCodeMeaning: "COMMITTED_POST_COMMIT_PROCESSING_FAILED",
          databaseChanged: true, dbChanged: changedRowsCount,
          databaseOperationSucceeded: true, dataCompatibleWithLegacyCode: null,
          externalRecheckVerified: false, operationSucceeded: false,
          commitRecordDurable: false, operationalEvidenceComplete: false,
          databaseReconciliationRequired: true, evidenceRepairRequired: true, operatorInterventionRequired: true,
          operationalCutoverReady: false, operationalCutoverComplete: false, operationalCutoverPrerequisitesMet: false,
          legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          rollbackAllowed: false, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
          reconciliationRequired: true, reconciliation,
          backup: backupPath, backupSha256: sha256,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMITTED"),
        }, 6);
      }
      if (commitAttempted && transactionFact !== "ROLLBACK_CONFIRMED") {
        out({
          mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: "COMMIT_OUTCOME_UNKNOWN",
          commitOutcome: "COMMIT_OUTCOME_UNKNOWN", databaseChanged: null, dbChanged: null, rollbackAllowed: false,
          operationSucceeded: null, remainingV2Count: null, remainingEnvelopeRows: null,
          legacyCompatible: false, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          databaseOperationSucceeded: null, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
          operationalCutoverReady: false, operationalCutoverComplete: false,
          reconciliationRequired: true, targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMIT_OUTCOME_UNKNOWN"),
        }, 5);
      }
      out({
        mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: error?.code ?? "DOWNGRADE_FAILED",
        commitOutcome: "ROLLED_BACK", databaseChanged: false, dbChanged: 0, rollbackAllowed: false, reconciliationRequired: false,
        operationSucceeded: false, remainingV2Count: null, remainingEnvelopeRows: null,
        legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
        databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
        operationalCutoverReady: false, operationalCutoverComplete: false,
        targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("ROLLED_BACK"),
      }, 1);
    }
  }

  if (mode === "restore-backup") {
    if (!backupPath) {
      out({ mode, toolVersion: TOOL_VERSION, error: "--backup FILE required for restore-backup",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false }, 1);
    }
    let backup;
    let backupText;
    try {
      backupText = readFileSync(backupPath, "utf8");
      backup = JSON.parse(backupText);
    } catch (error) {
      out({ mode, toolVersion: TOOL_VERSION, error: `backup read/parse failed: ${error?.message}`, code: "BACKUP_UNREADABLE",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false }, 1);
    }
    if (backup.version !== BACKUP_VERSION) {
      out({ mode, toolVersion: TOOL_VERSION, error: `unsupported backup version ${backup.version} (expected ${BACKUP_VERSION})`, code: "UNSUPPORTED_BACKUP_VERSION",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false }, 4);
    }
    const { sha256, ...payload } = backup;
    const actual = sha256Hex(JSON.stringify(payload));
    if (actual !== sha256) {
      out({ mode, toolVersion: TOOL_VERSION, error: "backup sha256 mismatch", expected: sha256, actual, code: "BACKUP_SHA_MISMATCH",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false }, 1);
    }
    if (!Array.isArray(backup.rows)) {
      out({ mode, toolVersion: TOOL_VERSION, error: "backup rows missing", code: "BACKUP_ROWS_MISSING",
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
        databaseOperationSucceeded: false }, 1);
    }
    for (const row of backup.rows) {
      if (rowFingerprint({
        id: row.id, disclosureId: row.disclosureId, receiptNo: row.receiptNo, correctedExtracted: row.originalCorrectedExtracted,
      }) !== row.originalRowFingerprint) {
        out({ mode, toolVersion: TOOL_VERSION, error: `backup row fingerprint mismatch (id=${row.id})`, code: "BACKUP_ROW_FINGERPRINT_MISMATCH",
          commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
          databaseOperationSucceeded: false }, 1);
      }
      if (draftFingerprint(row.downgradedDraft) !== row.downgradedDraftFingerprint) {
        out({ mode, toolVersion: TOOL_VERSION, error: `backup draft fingerprint mismatch (id=${row.id})`, code: "BACKUP_DRAFT_FINGERPRINT_MISMATCH",
          commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
          databaseOperationSucceeded: false }, 1);
      }
    }
    const targetIdentity = await readTargetIdentity();
    if (targetIdentity.tableOid === null) {
      out({ mode, toolVersion: TOOL_VERSION,
        error: "target table not found in target schema (explicit schema lookup; search_path independent)",
        code: "TARGET_TABLE_ABSENT", targetIdentity,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, rollbackAllowed: false, reconciliationRequired: false,
        operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
        remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
        databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
        operationalCutoverReady: false, operationalCutoverComplete: false },
        4);
    }
    const assessment = identityAssessment(backup.target, targetIdentity, backup.environment ?? null, environment ?? null);
    if (assessment.verdict !== "MATCH") {
      const code = assessment.verdict === "MISMATCH" ? "TARGET_IDENTITY_MISMATCH" : "TARGET_IDENTITY_UNVERIFIED";
      out({
        mode, toolVersion: TOOL_VERSION,
        error: assessment.verdict === "MISMATCH"
          ? "backup target identity does not match this database environment"
          : "backup target identity cannot be verified — strong identifier(s) missing (fail-closed)",
        code,
        identityStatus: assessment,
        identityMismatches: assessment.mismatches,
        identityUnverified: assessment.unverified,
        blockingUnverified: assessment.blockingUnverified,
        backupTarget: backup.target ?? null,
        currentTarget: { database: targetIdentity.database, schema: targetIdentity.schema, table: targetIdentity.table,
          tableOid: targetIdentity.tableOid, systemIdentifier: targetIdentity.systemIdentifier, schemaFingerprint: targetIdentity.schemaFingerprint },
        backupEnvironment: backup.environment ?? null, currentEnvironment: environment ?? null,
        commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, rollbackAllowed: false, reconciliationRequired: false,
        databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null,
        operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
        remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
      }, 4);
    }
    let writeGate = null;
    let lockedIdentity = null;
    let result = null;
    let commitAttempted = false;
    let commitResponseReceived = false;
    let transactionFact = "NOT_STARTED";
    let changedRowsCount = null;
    await client.query("BEGIN");
    transactionFact = "IN_TRANSACTION";
    let txOpen = true;
    try {
      writeGate = await acquireWriteGate();
      lockedIdentity = await readTargetIdentity();
      if (TEST_FAULT.split(",").includes("identity-drift-after-lock")) lockedIdentity.tableOid = `${lockedIdentity.tableOid}-drift`;
      const lockIdentityComparison = compareRequiredIdentity(targetIdentity, lockedIdentity);
      const drift = lockIdentityComparison.mismatches;
      if (drift.length > 0) {
        try { await client.query("ROLLBACK"); } catch {}
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, error: "target identity changed while acquiring write lock",
          code: "TARGET_IDENTITY_CHANGED", identityDrift: drift, commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0,
          restored: 0, rollbackAllowed: false, reconciliationRequired: false, databaseOperationSucceeded: false,
          operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, identityStatus: assessment, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      if (lockIdentityComparison.verdict === "ENV_IDENTITY_UNPROVEN") {
        try { await client.query("ROLLBACK"); } catch {}
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION,
          error: "required target identity cannot be confirmed before/after write lock — missing identity is not treated as match (fail-closed)",
          code: "ENV_IDENTITY_UNPROVEN", identityUnproven: lockIdentityComparison.unproven,
          identityComparison: lockIdentityComparison, commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0,
          restored: 0, rollbackAllowed: false, reconciliationRequired: false, databaseOperationSucceeded: false,
          operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, identityStatus: assessment, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      const dbNow = await selectAll();
      const dbById = new Map(dbNow.map((r) => [r.id, r]));
      const states = [];
      for (const row of backup.rows) {
        const dbRow = dbById.get(row.id);
        if (!dbRow) { states.push({ row, state: "missing" }); continue; }
        if (dbRow.receiptNo !== row.receiptNo) { states.push({ row, state: "receipt_mismatch", dbReceiptNo: dbRow.receiptNo }); continue; }
        if ((dbRow.disclosureId ?? null) !== (row.disclosureId ?? null)) {
          states.push({ row, state: "disclosure_mismatch", dbDisclosureId: dbRow.disclosureId ?? null }); continue;
        }
        if (jsonEqual(dbRow.correctedExtracted, row.originalCorrectedExtracted)) { states.push({ row, state: "already_restored" }); continue; }
        if (jsonEqual(dbRow.correctedExtracted, row.downgradedDraft)) { states.push({ row, state: "needs_restore" }); continue; }
        states.push({ row, state: "unexpected_current", current: dbRow.correctedExtracted });
      }
      const bad = states.filter((s) => !["needs_restore", "already_restored"].includes(s.state));
      if (bad.length > 0) {
        await client.query("ROLLBACK");
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, error: "restore precondition failed — nothing changed (all-or-nothing)",
          databaseOperationSucceeded: false,
          code: "RESTORE_PRECONDITION_FAILED", restored: 0, backupSha256: sha256,
          mismatches: bad.map((s) => ({ id: s.row.id, reason: s.state, ...(s.dbReceiptNo ? { dbReceiptNo: s.dbReceiptNo } : {}),
            ...(s.dbDisclosureId !== undefined ? { dbDisclosureId: s.dbDisclosureId } : {}) })),
          states: states.map((s) => ({ id: s.row.id, state: s.state })),
          dbChanged: 0, databaseChanged: false, commitOutcome: "NOT_STARTED", rollbackAllowed: false, reconciliationRequired: false,
          operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, identityStatus: assessment, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      const needs = states.filter((s) => s.state === "needs_restore");
      const already = states.filter((s) => s.state === "already_restored");
      if (needs.length === 0) {
        // 재실행 멱등: 이미 전건 복원 완료 — 어떤 행도 변경하지 않고 성공을 돌려준다(백업 파일 무변경).
        // EXT-R8-10: 복원 성공(restoreSucceeded)과 구버전 호환(legacyCompatible/rollbackAllowed)을 분리한다.
        const remainingV2Count = dbNow.filter((r) => hasEnvelopeMarker(r.correctedExtracted)).length;
        const legacyCompatible = remainingV2Count === 0;
        await client.query("ROLLBACK");
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION, restored: 0, alreadyRestored: already.length, mismatches: [], backupSha256: sha256,
          idempotentNoop: true, states: states.map((s) => ({ id: s.row.id, state: s.state })),
          targetIdentity, lockedIdentity, dbChanged: 0, databaseChanged: false, commitOutcome: "NOT_STARTED",
          operationSucceeded: true, restoreSucceeded: true, restorationVerified: true,
          databaseOperationSucceeded: true, dataCompatibleWithLegacyCode: legacyCompatible,
          operationalEvidenceComplete: true, operationalCutoverReady: false, operationalCutoverPrerequisitesMet: legacyCompatible,
          operationalCutoverComplete: false,
          remainingV2Count, remainingEnvelopeRows: remainingV2Count,
          legacyCompatible, legacyCompatibilityVerified: true, legacyCodeStartAllowed: legacyCompatible,
          rollbackAllowed: legacyCompatible, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
          operationalCutoverGuaranteed: false, reconciliationRequired: false,
          writeGate, identityStatus: assessment, atomicity: atomicityInfo("NOT_STARTED"),
        }, 0);
      }
      if (already.length > 0 && !flag("allow-resume")) {
        await client.query("ROLLBACK");
        txOpen = false;
        transactionFact = "ROLLBACK_CONFIRMED";
        out({
          mode, toolVersion: TOOL_VERSION,
          error: "partial restore state detected (some rows already restored) — pass --allow-resume to restore the remaining rows",
          code: "PARTIAL_RESTORE_STATE", restored: 0, alreadyRestored: already.length, databaseOperationSucceeded: false,
          mismatches: [], states: states.map((s) => ({ id: s.row.id, state: s.state })),
          dbChanged: 0, databaseChanged: false, commitOutcome: "NOT_STARTED", rollbackAllowed: false, reconciliationRequired: false,
          operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, identityStatus: assessment, atomicity: atomicityInfo("NOT_STARTED"),
        }, 4);
      }
      let restored = 0;
      const restoredIds = [];
      for (const { row } of needs) {
        const res = await client.query(
          `UPDATE ${TABLE}
              SET corrected_extracted = $2::jsonb
            WHERE id = $1 AND receipt_no = $3 AND disclosure_id IS NOT DISTINCT FROM $4
              AND corrected_extracted = $5::jsonb`,
          [row.id, JSON.stringify(row.originalCorrectedExtracted), row.receiptNo, row.disclosureId ?? null,
            JSON.stringify(row.downgradedDraft)],
        );
        if (res.rowCount !== 1) {
          const e = new Error(`row ${row.id} restore failed (rowCount=${res.rowCount}) — rolling back entire transaction`);
          e.code = "RESTORE_ROW_CHANGE_FAILED";
          throw e;
        }
        restored += 1;
        restoredIds.push(row.id);
      }
      changedRowsCount = restored;
      // 같은 트랜잭션 안 재검증: 모든 백업 행의 물리 신원·처리 행 수·원 봉투 일치를 대조한다(EXT-R13-06).
      const rowsAfter = await selectAll();
      const afterById = new Map(rowsAfter.map((r) => [r.id, r]));
      const identityBefore = identitySetFingerprint(dbNow);
      const identityAfter = identitySetFingerprint(rowsAfter);
      const identityFailures = [];
      const verifyFailures = [];
      for (const row of backup.rows) {
        const dbRow = afterById.get(row.id);
        if (!dbRow) { verifyFailures.push(row.id); continue; }
        if (!rowIdentityMatches(row, dbRow)) { identityFailures.push(row.id); continue; }
        if (!jsonEqual(dbRow.correctedExtracted, row.originalCorrectedExtracted)) verifyFailures.push(row.id);
      }
      if (identityFailures.length > 0 || identityBefore !== identityAfter) {
        const e = new Error(`post-restore physical row identity verification failed (rows=[${identityFailures.join(",")}], identitySetStable=${identityBefore === identityAfter}) — rolling back`);
        e.code = "POST_RESTORE_IDENTITY_MISMATCH";
        e.identityMismatchRowIds = identityFailures;
        e.identitySetStable = identityBefore === identityAfter;
        throw e;
      }
      if (restored !== needs.length) {
        const e = new Error(`post-restore processed row count mismatch (restored=${restored}, expected=${needs.length}) — rolling back`);
        e.code = "POST_RESTORE_ROW_COUNT_MISMATCH";
        throw e;
      }
      if (verifyFailures.length > 0) {
        const e = new Error(`post-restore verification failed for rows [${verifyFailures.join(",")}] — rolling back`);
        e.code = "POST_RESTORE_VERIFY_FAILED";
        throw e;
      }
      // COMMIT — 결과 불명확을 복원 0건으로 단정하지 않는다(EXT-R7-12, RB-22).
      // EXT-R9-10: 서버 ErrorResponse 증거가 있는 허용목록 SQLSTATE 만 ROLLED_BACK, 명령 태그 불일치는 UNKNOWN.
      commitAttempted = true;
      transactionFact = "COMMIT_ATTEMPTED";
      let commitOutcome = "COMMIT_OUTCOME_UNKNOWN";
      let commitError = null;
      let commitErrorEvidence = null;
      try {
        const commitResult = await client.query("COMMIT");
        txOpen = false;
        if (commitResult && typeof commitResult === "object" && commitResult.command === "COMMIT") {
          commitResponseReceived = true;
          commitOutcome = "COMMITTED";
          transactionFact = "COMMITTED_CONFIRMED";
        } else {
          const e = new Error(`COMMIT command tag mismatch: expected COMMIT, got ${commitResult?.command ?? "missing"}`);
          e.code = "COMMIT_TAG_MISMATCH";
          commitError = e;
          commitErrorEvidence = serverErrorEvidence(e);
          commitOutcome = "COMMIT_OUTCOME_UNKNOWN";
          transactionFact = "OUTCOME_UNKNOWN";
        }
      } catch (error) {
        txOpen = false;
        commitError = error;
        commitErrorEvidence = serverErrorEvidence(error);
        commitOutcome = serverRejectedCommit(error) ? "ROLLED_BACK" : "COMMIT_OUTCOME_UNKNOWN";
        transactionFact = commitOutcome === "ROLLED_BACK" ? "ROLLBACK_CONFIRMED" : "OUTCOME_UNKNOWN";
      }
      if (commitOutcome === "ROLLED_BACK") {
        advisoryLocked = false;
        out({
          mode, toolVersion: TOOL_VERSION, error: `COMMIT rejected by server: ${commitError?.message ?? "error"}`,
          code: commitError?.code ?? "COMMIT_REJECTED", commitOutcome, restored: 0, backupSha256: sha256,
          dbChanged: 0, databaseChanged: false, rollbackAllowed: false, reconciliationRequired: false,
          databaseOperationSucceeded: false, operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          commitErrorCode: commitError?.code ?? null, commitErrorEvidence,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo(commitOutcome),
        }, 1);
      }
      if (commitOutcome === "COMMIT_OUTCOME_UNKNOWN") {
        advisoryLocked = false;
        const reconciliation = await reconcileRestoreOutcome(backup.rows, lockedIdentity);
        out({
          mode, toolVersion: TOOL_VERSION,
          error: `COMMIT outcome unknown (${commitError?.message ?? commitError?.code ?? "connection error"}) — restore result must be reconciled before retry`,
          code: "COMMIT_OUTCOME_UNKNOWN", commitOutcome: "COMMIT_OUTCOME_UNKNOWN", commitResponseReceived: false,
          restored: null, restoredCount: null, backupSha256: sha256,
          databaseChanged: null, dbChanged: null, rollbackAllowed: false, reconciliationRequired: true,
          operationSucceeded: null, restoreSucceeded: null, restorationVerified: false,
          databaseOperationSucceeded: null, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
          remainingV2Count: reconciliation.envelopesAfter, remainingEnvelopeRows: reconciliation.envelopesAfter,
          legacyCompatible: false, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          commitErrorCode: commitError?.code ?? null, commitErrorEvidence,
          reconciliation, targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMIT_OUTCOME_UNKNOWN"),
        }, 5);
      }
      fault("post-commit-assemble-fail");
      let externalRecheck = null;
      try {
        externalRecheck = await externalVerifyRestore(backup.rows, lockedIdentity);
      } catch (error) {
        externalRecheck = { ok: false, error: String(error && error.message) };
      }
      const recheckOk = Boolean(externalRecheck?.ok);
      const finalOutcome = recheckOk ? "COMMITTED" : "COMMITTED_RECHECK_FAILED";
      // EXT-R8-10: 복원 작업 성공과 구버전 호환을 분리한다. v2 봉투를 되살린 restore-backup 은
      // 성공했더라도 remainingV2Count > 0 이므로 legacyCompatible·rollbackAllowed 는 false 다.
      const remainingV2Count = recheckOk ? (externalRecheck?.envelopesAfter ?? null) : null;
      const legacyCompatible = recheckOk && remainingV2Count === 0;
      result = {
        mode, toolVersion: TOOL_VERSION, restored, alreadyRestored: already.length, restoredIds,
        resumedFromPartial: already.length > 0, mismatches: [], backupSha256: sha256,
        atomic: true, allOrNothing: true, backupFileUntouched: true,
        commitOutcome: finalOutcome, databaseChanged: true, dbChanged: restored,
        operationSucceeded: recheckOk, restoreSucceeded: recheckOk, restorationVerified: recheckOk,
        externalRecheckVerified: recheckOk,
        // EXT-R12-04: 서버가 COMMIT 을 확정했으면 외부 재확인 실패(COMMITTED_RECHECK_FAILED)라도 DB 작업 성공은 true 다.
        //   (이전에는 restore 만 recheckOk 를 따라 false 로 기록해 downgrade 와 의미가 달랐다.)
        databaseOperationSucceeded: true, dataCompatibleWithLegacyCode: recheckOk ? legacyCompatible : null,
        operationalEvidenceComplete: recheckOk, operationalCutoverReady: false,
        operationalCutoverPrerequisitesMet: recheckOk && legacyCompatible, operationalCutoverComplete: false,
        remainingV2Count, remainingEnvelopeRows: remainingV2Count,
        legacyCompatible, legacyCompatibilityVerified: recheckOk, legacyCodeStartAllowed: legacyCompatible,
        rollbackAllowed: legacyCompatible, rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
        operationalCutoverGuaranteed: false,
        databaseReconciliationRequired: !recheckOk, evidenceRepairRequired: !recheckOk,
        identityStatus: assessment,
        writeGate, targetIdentity, lockedIdentity, externalRecheck, atomicity: atomicityInfo(finalOutcome),
      };
      out(result, recheckOk ? 0 : 5);
    } catch (error) {
      if (txOpen) { try { await client.query("ROLLBACK"); } catch {} }
      advisoryLocked = false;
      if (transactionFact === "COMMITTED_CONFIRMED") {
        // EXT-R11-08: restore-backup 의 COMMIT 확정 사실도 후속 예외가 되돌리지 않는다 — COMMITTED·rc 6.
        let reconciliation = null;
        try { reconciliation = await reconcileRestoreOutcome(backup.rows, lockedIdentity); }
        catch (reconError) {
          reconciliation = { performed: true, reachedDatabase: false, apparentState: "UNREACHABLE", error: String(reconError && reconError.message) };
        }
        out({
          mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: "POST_COMMIT_PROCESSING_FAILED",
          postCommitFailure: true, postCommitFailureStage: "after-commit-confirmed",
          commitOutcome: "COMMITTED", commitResponseReceived: true,
          exitCodeMeaning: "COMMITTED_POST_COMMIT_PROCESSING_FAILED",
          restored: changedRowsCount, restoredCount: changedRowsCount, backupSha256: sha256,
          databaseChanged: true, dbChanged: changedRowsCount,
          databaseOperationSucceeded: true, dataCompatibleWithLegacyCode: null,
          externalRecheckVerified: false, operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
          operationalEvidenceComplete: false, operationalCutoverReady: false, operationalCutoverComplete: false,
          databaseReconciliationRequired: true, evidenceRepairRequired: true, operatorInterventionRequired: true,
          operationalCutoverPrerequisitesMet: false, legacyCompatible: null, legacyCompatibilityVerified: false,
          legacyCodeStartAllowed: false, rollbackAllowed: false,
          rollbackAllowedScope: ROLLBACK_ALLOWED_SCOPE, rollbackAllowedSemantics: ROLLBACK_ALLOWED_SEMANTICS,
          reconciliationRequired: true, reconciliation,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMITTED"),
        }, 6);
      }
      if (commitAttempted && transactionFact !== "ROLLBACK_CONFIRMED") {
        out({
          mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: "COMMIT_OUTCOME_UNKNOWN",
          commitOutcome: "COMMIT_OUTCOME_UNKNOWN", restored: null, restoredCount: null, backupSha256: sha256,
          databaseChanged: null, dbChanged: null, rollbackAllowed: false, reconciliationRequired: true,
          operationSucceeded: null, restoreSucceeded: null, restorationVerified: false,
          databaseOperationSucceeded: null, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
          operationalCutoverReady: false, operationalCutoverComplete: false,
          remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: false, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
          targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("COMMIT_OUTCOME_UNKNOWN"),
        }, 5);
      }
      out({
        mode, toolVersion: TOOL_VERSION, error: String(error && error.message), code: error?.code ?? "RESTORE_FAILED",
        commitOutcome: "ROLLED_BACK", restored: 0, backupSha256: sha256, dbChanged: 0, databaseChanged: false,
        rollbackAllowed: false, reconciliationRequired: false,
        operationSucceeded: false, restoreSucceeded: false, restorationVerified: false,
        databaseOperationSucceeded: false, dataCompatibleWithLegacyCode: null, operationalEvidenceComplete: false,
        operationalCutoverReady: false, operationalCutoverComplete: false,
        remainingV2Count: null, remainingEnvelopeRows: null, legacyCompatible: null, legacyCompatibilityVerified: false, legacyCodeStartAllowed: false,
        targetIdentity, lockedIdentity, writeGate, atomicity: atomicityInfo("ROLLED_BACK"),
      }, 1);
    }
  }

  out({ mode, toolVersion: TOOL_VERSION, error: `unknown mode ${mode}`, code: "UNKNOWN_MODE",
    commitOutcome: "NOT_STARTED", databaseChanged: false, dbChanged: 0, reconciliationRequired: false,
    databaseOperationSucceeded: false, operationSucceeded: false }, 1);
} catch (error) {
  // EXT-R12-06: 모드 처리 중 try 안에서 잡히지 않은 예상 밖 예외도 10개 상태 키를 갖춘 JSON 으로 보고한다.
  //   (트랜잭션 내부 오류는 각 모드 try/catch 가 먼저 처리하며, 여기까지 오면 DB 변경·COMMIT 시도 전이다.)
  out(initializationFailurePayload("GUARD_UNHANDLED_ERROR", "runtime", error, { unexpectedError: true }), 1);
} finally {
  await client?.end().catch(() => {});
}
