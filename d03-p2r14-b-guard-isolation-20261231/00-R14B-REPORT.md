# D-03 P2-R14-B — 롤백 가드 복합 격리 · 변경 후 신원 재대조 · 상태 불변식 · 무변경 의미 분리 · 결과 전달 보장 (`r14b-1`)

- 작성: 2026-12-31 (Asia/Seoul) · D-03 P2-R14-B (운영 도구 트랙)
- 근거 승인: 사용자(hk) `#180972` — `D-03 P2-R14` 운영 도구 트랙(R14-B) 승인
- 대상 감사 의견: `/workspace/downloads/d03-v844-audit-reply-20261231.txt` (`3,001줄`, 고정 커밋 `92e50ff4b1077b7efd872570ecc4d3a22030c3f5`, 승인 `approval_issued:false`)
  - **`EXT-R13-05`(BLOCKER 위험) · `EXT-R13-06`(MAJOR) · `EXT-R13-07`(MAJOR) · `EXT-R13-08`(MAJOR) · `EXT-R13-09`(MAJOR)**
- 범위: **저장소 밖 별도 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용** (`/workspace/dart`·제품 코드·운영 DB·GitHub push·IAAS 무접촉)
- 기준선: `r13b-1` `/workspace/downloads/d03-p2r13-b-guard-blockers-20261231/scripts/rollback_guard.mjs` sha256 `49eeea792a2d0e5aa8f7b50038c3ab3ff5d845adf1ffdb9787cafcb4cb031185` (2,382줄 · 144,653 B)
- 결과물: **`r14b-1` sha256 `c2a71b79586f808c3ea63bf205e9a00e7eb2abcbe276093155c611e760b4ca00`** (2,871줄 · 180,261 B) · 패치 순증 +489줄(diff 추가 564 · 삭제 75)
- 패치: `r14b-from-r13b.patch` (800줄 · 57,766 B · sha256 `d27bc463222c9a2296d7763d2e45ed1d8381853a914521fd5bc088e2adaee90e`) — `git apply --check` OK, 적용 결과 sha256 `c2a71b79…` (원본과 바이트 동일)
- 실행 환경: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`) **`127.0.0.1:55475`**, role/db `r14b_test`, 45테이블, Node **v22.14.0**
- 가드 검증 기준 제품 트리: **R13-G v3 최종 후보 트리** = `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 깨끗한 `git archive` + `cumulative-r13-from-head.patch`(108파일) → api 빌드 **194 dist 파일**. 스냅샷 모듈 `dist/lib/correction-history-snapshot.mjs` sha256 `b60f1f464a032202695106f0bfca9de43e600145f80f4c412f209783b8fa2599` (v3 봉투·`originCorrectionId` 계약)
- 작업장: `/workspace/.tmp/d03_r14b` (완료 후 삭제) · 산출물: `/workspace/downloads/d03-p2r14-b-guard-isolation-20261231/`

---

## 1. 결론

| 항목 | 결과 |
|---|---|
| **EXT-R13-05** 형상 손상 + 출처 불명확성 복합 경로 (BLOCKER 위험) | 형상(shape)과 원천 귀속(provenance)을 **두 축으로 분리**했다. 제품 분류기가 malformed/unsupported 로 판정한 행도 **씰 검증과 독립으로** 원시 v3 출처(`originReceiptNo`·`originDisclosureId`·`originCorrectionId`)와 RESTORE 계보를 재판정한다(`independentShapeProvenance`). **손상 + 출처 입증(proven)** 만 기존 호환 예외(`--allow-untrusted` + 대체 초안)를 유지하고, **손상 + 출처 충돌(conflict)/미입증(unproven)** 은 같은 행에서 두 문제가 겹쳐도 **강제 격리**(`issueClass:"provenance"`, `fallbackDraft:null`, `fallbackDraftWithheld:true`, `exemptibleWithAllowUntrusted:false`, rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED`)한다. check 응답 `nonLegacyRows[]`·downgrade `blocking[]` 에 `shapeIssue`·`provenanceStatus`·`provenanceIssue` 를 함께 보고한다. |
| **EXT-R13-06** 변경 후 트랜잭션 내부 물리 행 신원 재대조 (MAJOR) | downgrade·restore 모두 변경 후 **같은 트랜잭션** 재조회에서 `rowIdentityMatches(row, dbRow)`(id·접수번호·공시 ID) + **전체 행 신원 집합 지문**(`identitySetFingerprint`) + **처리 행 수**를 대조하고 불일치 시 그 자리에서 전체 원복한다(`POST_UPDATE_IDENTITY_MISMATCH` / `POST_RESTORE_IDENTITY_MISMATCH`, rc 1 `ROLLED_BACK`, `dbChanged:0`, DB 무변경). 외부 재확인(별도 연결)은 그대로 유지 — 제품 R13-A 와 대칭. |
| **EXT-R13-07** 공통 상태 계약 의미 불변식 (MAJOR) | `applyStateContract(payload, exitCode)` 를 **모든 출력의 단일 경계**로 강제한다. 기존 boolean 이 올바른 타입이어도 `commitOutcome` 과 모순되면 위반으로 기록하고, COMMIT 불명확/확정/거부별 `databaseChanged`·`databaseOperationSucceeded`·전체 성공 주장, `reconciliationRequired ≡ operatorInterventionRequired`(양방향), `rc 0 + 미해결 재대조` 를 모두 검사한다. 위반 시 `stateContractValid:false` + fail-closed(자동 기동 불허·전체 성공 false·재대조/증거복구/개입 요구)로 강하하고 **`out()` 은 rc 0 을 유지하지 않는다**(`stateContractEnforcedExitCode:1`). |
| **EXT-R13-08** 정상 무변경(no-op) DB 성공 의미 혼재 (MAJOR) | 기존 호환 필드는 유지하되 **`writeRequired`**(쓰기 필요 여부) · **`commitConfirmed`**(COMMIT 확정 true/false/null=해당 없음·불명확)를 모든 결과에 파생·검사해 추가했다. 조회·정상 무변경 = `writeRequired:false`·`commitConfirmed:null`(기존 `databaseOperationSucceeded:true` 유지, 소비자는 새 축으로 읽는다), 실제 변경 = `true/true`, COMMIT 불명확 = `true/null`, 서버 거부 = `true/false`, COMMIT 확정 후 증거 실패 = `true/true`+전체 성공 false. |
| **EXT-R13-09** 결과 JSON 전달 최종 보장·보조 경로 충돌 (MAJOR) | 결과 전달을 **`resultDelivery` 별 축**으로 관리한다. fallback 은 **전용 경로에 `O_CREAT|O_EXCL` 신규 생성**(기존 파일·이전 실행 결과 덮어쓰기 거부) + **백업/완료 기록 경로 충돌 차단**(`FALLBACK_PATH_CONFLICTS_BACKUP`/`…_COMMIT_RECORD`) + 쓰기→fsync→재읽기 검증 + **`runId`(UUID) 대응**. 출력 대기는 **벽시계 마감시간**(`ROLLBACK_GUARD_RESULT_DELIVERY_TIMEOUT_MS`, 기본 30,000ms)으로 제한하고, **모든 전달 수단 실패 시 rc 0 을 유지하지 않고 rc 7**(`RESULT_DELIVERY_FAILED`)로 종료한다(이미 비정상 rc 5·6 은 COMMIT 사실을 담으므로 유지). |
| 표적 시험 | **RB-120~145 26/26 PASS** (post `r14b-1`) · pre `r13b-1` 26/26 결함 재현 assertion PASS |
| 기존 회귀 | **RB-01~119 120/120 PASS** (`r14b-1`, R13-G v3 트리) — RB-01~16+09b 17/17 · RB-17~34 18/18 · RB-35~55 21/21 · RB-56~73 18/18 · RB-74~87 14/14 · RB-88~106 19/19 · RB-107~119 13/13 |
| `IS TRUE` CHECK | **10/10** (`newAllMatch:true` · `oldAllMatch:false` 레거시 1건 불일치 유지 · `tablesAfterReset:45` · `leftoverScratchTables:[]`) |
| 신규 변이 | **MUT-R14B-01~18 중 요구 17종 17/17 KILLED**, survived `[]`, 변이마다 원본 복원 sha 일치(`c2a71b79…`, `restoredIdentical:true`). 동등 변이 3종(`MUT-R14B-EQ-01~03`)은 이중 방어·구조적 도달 불가로 결함이 재현되지 않아 **생존 사실을 그대로 보고**한다(§5-2). |
| 경계 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`,`?? reports/` **무변경** · GitHub push 없음 · IAAS 무접촉 · PG `55475` 정지·연결 거부(`postmaster.pid` 없음) · 임시 작업장 삭제 · `operationalCutoverReady:false` 유지 |

**판정 요지**: v8.44 의 BLOCKER 위험 1건은 "형상 오류면 형상으로, 아니면 출처로" 라는 **상호 배타적 단일 분류 자체를 제거**하고 2축 판정으로 닫았다. 형상 손상 행에서 출처를 씰과 독립으로 대조하므로, 봉인이 깨진 행이라도 출처가 이 행·이 공시에 귀속됨이 입증될 때만 기존 호환 계약이 남고, 출처 미입증·충돌·미지원 버전·v2 미결박·계보 불일치는 **대체 초안을 신규 원본으로 승격하지 않고** 강제 격리된다. 변경 후 신원 재대조는 외부 재확인(COMMIT 이후)이 아니라 **같은 트랜잭션 안**에서 전체 원복을 결정하도록 제품 R13-A 와 대칭화했고, 상태 계약은 모든 출력의 불변식 경계에서 의미 모순을 거부하며 **모순 상태로 rc 0 을 반환하지 않는다**. `r14b-1` 은 기술 증거이며 운영 전환·배포·제품 채택 승인이 아니다(`operationalCutoverReady:false`).

---

## 2. 결함 계열 원인 분석 (L1 현상 → L2 직접 원인 → L3 구현 구조 → L4 공통 설계 → L5 통제 실패)

### 2.1 EXT-R13-05 — 동일 행 형상 손상 × 출처 불명확성 복합 경로

- **L1 현상**: 한 행에 형상 손상(봉인 불일치·미지원 버전·형상 오류)과 출처 불명확성(`originCorrectionId` 행 id 불일치, 타 공시 출처, RESTORE 계보 불일치)이 **동시에** 존재하면 `--allow-untrusted` 로 **대체 초안이 이 행의 업무 데이터로 커밋**된다. RB-120·RB-121·RB-122(3형)·RB-123(3형)·RB-124·RB-125(a)·RB-126(b)·RB-127 pre 실측: 전부 `downgrade rc 0 COMMITTED`.
- **L2 직접 원인**: `classifyRowForRollback` 이 제품 분류기의 `block_untrusted`(형상) 판정을 받으면 `issueClass:"shape"`, `exemptibleWithAllowUntrusted:Boolean(base.fallbackDraft)` 로 **즉시 반환**해, 같은 행의 v3 출처를 **독립적으로 판정하지 않았다**. 출처 판정(`rollbackTrustIssue`)은 `base.kind === "downgrade_to_draft"`(형상 정상)일 때만 호출되는 구조였다.
- **L3 구현 구조**: 형상과 원천 신뢰도가 **하나의 배타적 분류 필드**(`issueClass`)에 접혀 있었고, 제품 분류기가 malformed 를 반환하는 순간 원시 봉투의 출처 필드에 접근할 경로가 없었다(제품 분류기는 malformed 에서 `originReceiptNo` 등을 `null` 로만 돌려준다).
- **L4 공통 설계**: "복원 가능한 초안 JSON 이 있다"는 사실과 "그 초안이 이 행·이 공시에 귀속된다"는 사실을 **같은 판단으로 취급**한 설계 결함. 형상 축(봉투가 성한가)과 귀속 축(누구의 자료인가)은 독립 차원이므로, 한 축의 실패가 다른 축의 검사를 면제해서는 안 된다.
- **L5 통제 실패**: RB-113 은 "형상 손상 행과 출처 충돌 행이 **서로 다른 행**으로 혼재"만 검증했고, **동일 행 복합**·출처 필드 자체 미해독·미지원 버전·v2 미결박·계보 미입증 조합의 반례가 없었다. 변이 시험도 `issueClass` 축을 건드리지 않아 이 경로의 회귀를 잡지 못했다.
- **교정(post)**: `independentShapeProvenance(record, rowsById)` — ① 원시 봉투 버전이 3 이 아니면 `v2→V2_ORIGIN_UNBOUND`, 그 밖은 `UNSUPPORTED_ENVELOPE_VERSION`(둘 다 unproven) ② 행 id·접수번호·공시 id 결측은 `ORIGIN_PROVENANCE_ABSENT`(unproven) ③ `originCorrectionId` 존재 시 형식 오류 `ORIGIN_PROVENANCE_INVALID`(unproven), 행 id 불일치 `ORIGIN_ROW_ID_MISMATCH`(conflict) ④ 출처 필드 부재/형식 오류 `ORIGIN_PROVENANCE_ABSENT`/`ORIGIN_PROVENANCE_INVALID` ⑤ 접수번호·공시 불일치 `ORIGIN_PROVENANCE_MISMATCH`(conflict) ⑥ `restoreOfCorrectionId` 링크 오류 `OPERATION_TARGET_LINK_MISMATCH`, 대상 미선행 `RESTORE_TARGET_NOT_PRECEDING`, 대상 부재 `RESTORE_TARGET_MISSING`, 타 공시 `RESTORE_TARGET_FOREIGN_SCOPE`, 대상 미검증 `RESTORE_TARGET_UNVERIFIED`, 원천 불일치 `RESTORE_SOURCE_ATTRIBUTION_MISMATCH` ⑦ 모두 통과해야 `proven`(그때만 기존 호환 예외 + 대체 초안 보존). 감사 권고표(§9.3.4)의 7조합을 그대로 코드화했고, `check` 응답의 `nonLegacyRows[]`·`blocking[]` 에 `shapeIssue`·`provenanceStatus`·`provenanceIssue` 를 분리 보고한다.

### 2.2 EXT-R13-06 — 변경 후 트랜잭션 내부 물리 행 신원 재대조 부족

- **L1 현상**: UPDATE 트리거가 물리 신원을 바꾸면 트랜잭션 내부 JSON 검사는 통과 → **COMMIT** → 외부 재확인에서야 발견. RB-128 pre: `rc 5 COMMITTED_RECHECK_FAILED`, DB 접수번호가 `TAMPERED-RCPT-128` 로 커밋됨. RB-129 pre: `rc 5`, DB 공시 id 가 `102` 로 커밋됨(복원 실패 상태로 확정).
- **L2 직접 원인**: 트랜잭션 내부 재조회(`selectAll`)가 **업무 JSON 일치·봉투 잔여 0** 만 검사했고 `rowIdentityMatches` 를 호출하지 않았다(외부 재확인 경로에만 존재).
- **L3 구현 구조**: 제품 R13-A 는 저장 트랜잭션 내부에서 물리 출처 변경을 검출해 전체 원복하지만, 가드는 같은 검사를 **커밋 후 별도 연결**에 두어 "발견은 하되 되돌릴 수 없는" 비대칭 구조였다.
- **L4 공통 설계**: 무결성 검증의 **시점**과 **되돌릴 수 있는 범위**가 분리되지 않았다 — 검증을 늦게 배치하면 검출은 되어도 원복 능력을 잃는다.
- **L5 통제 실패**: 변이·반례가 "외부 재확인이 잡는다"에 만족해 **커밋 전 원복**을 요구하지 않았다.
- **교정(post)**: downgrade·restore 트랜잭션 내부 재조회에서 ① 행별 `rowIdentityMatches` ② `identitySetFingerprint` 전후 동일성 ③ 처리 행 수(updated == 대상, restored == needs) 를 검사하고 불일치 시 예외 → 같은 트랜잭션 `ROLLBACK`. RB-128/129 post: `rc 1`, `POST_UPDATE_IDENTITY_MISMATCH`/`POST_RESTORE_IDENTITY_MISMATCH`, `commitOutcome:ROLLED_BACK`, `dbChanged:0`, DB 접수번호·공시 id·봉투 수 **원상 유지**.

### 2.3 EXT-R13-07 — 상태 계약이 정상 분기에서만 일치하고 불변식으로 강제되지 않음

- **L1 현상**: `commitOutcome=COMMIT_OUTCOME_UNKNOWN` 인데 `databaseReconciliationRequired:false`·`evidenceRepairRequired:false`·`reconciliationRequired:false` 같은 타입상 유효한 모순 조합이 그대로 통과하고 **rc 0** 으로 종료될 수 있었다(RB-130/131 pre: 주입 조합이 `stateContractValid:true`·rc 0).
- **L2 직접 원인**: `applyStateContract` 가 필드가 **이미 존재하면 타입만 확인**하고 COMMIT 사실과의 의미 대조를 하지 않았고, `reconciliationRequired` 는 "개입 필요 시 참으로 올림"만 해 **반대 방향 동치를 강제하지 않았다**. 상태 위반과 종료코드도 독립이었다.
- **L3 구현 구조**: 파생 계산(`!hasOwn` 분기)과 검증이 한 함수에 섞여 있어, 호출자가 값을 넣으면 **검증 없이 신뢰**되는 구조.
- **L4 공통 설계**: "출력 필드의 의미 계약"이 문서에만 있고 **기계적 불변식**으로 집행되지 않았다. 소비자는 `rc 0` 을 성공으로 읽으므로, 계약 위반이 rc 0 으로 새는 것은 계약 부재와 같다.
- **L5 통제 실패**: 주입 시험이 **정상 분기 조합**만 만들었고, 모순 조합·타입 오류·rc 0 누출을 시험할 수단(주입 토큰)이 없었다.
- **교정(post)**: `applyStateContract(payload, exitCode)` 에서 ① COMMIT 불명확 → `databaseChanged`/`databaseOperationSucceeded` null 강제, 전체 성공 true 금지 ② COMMIT 확정 → `databaseOperationSucceeded`·`databaseChanged` true 강제, `COMMITTED_RECHECK_FAILED` 는 `externalRecheckVerified:false` 강제, 재확인·증거 없이 `operationSucceeded/restoreSucceeded` true 금지 ③ COMMIT 거부 → DB 성공·변경 false 강제 ④ `NOT_STARTED` → `databaseChanged:false` ⑤ `writeRequired`·`commitConfirmed` 파생 + 모순 검사 ⑥ `databaseReconciliationRequired`·`evidenceRepairRequired` 를 COMMIT 사실에서 **재계산하고 기존 값과 대조** ⑦ `operatorInterventionRequired` = 둘의 OR, `reconciliationRequired` = 그것과 **동치(양방향)** ⑧ `rc 0` + 미해결 재대조 금지. 위반 시 fail-closed 강하 + `stateContractViolations` 기록, `out()` 은 rc 0 → 1 강제(`stateContractEnforcedExitCode`). 시험 전용 주입 토큰 `ROLLBACK_GUARD_TEST_FAULT=state-contract-corrupt:<variant>` 로 모순 조합을 재현한다.

### 2.4 EXT-R13-08 — 정상 무변경 작업에서 DB 성공 필드 의미 혼재

- **L1 현상**: 대상 봉투가 없는 downgrade·이미 복원된 restore 가 `commitOutcome:NOT_STARTED`, `databaseChanged:false` 인데 `databaseOperationSucceeded:true` 를 반환한다. 문서상 이 필드는 "서버 COMMIT 확정"인데 실제 COMMIT 이 없었다.
- **L2 직접 원인**: 한 필드가 "요청 성공"과 "COMMIT 확정" 두 의미를 겸했고, 기존 호환 때문에 무변경 분기에서 true 를 유지했다.
- **L3 구현 구조**: 상태 키 집합이 10개로 고정돼 있어 "쓰기 필요 여부"·"COMMIT 확정 여부"를 표현할 자리가 없었다.
- **L4 공통 설계**: 기계 소비 계약(JSON 필드)에서 **의미 축을 나누지 않고 호환을 이유로 겹쳐 쓰는 관행**이 남아 있었다.
- **L5 통제 실패**: 무변경 분기의 상태 필드 의미를 검사하는 시험이 없었다(기존 시험은 `databaseOperationSucceeded===true` 만 확인).
- **교정(post)**: `writeRequired`(NOT_STARTED → false, 그 밖 → true) · `commitConfirmed`(COMMITTED/COMMITTED_RECHECK_FAILED → true, ROLLED_BACK → false, 그 밖 → null)를 모든 결과에 파생하고, 제공된 값의 의미 모순·타입을 검사한다(`commitConfirmed:true` + `writeRequired:false` 금지). 기존 `databaseOperationSucceeded` 는 호환 유지(무변경 시 true) 하되 문서·보고에서 새 축을 1차 근거로 제시한다.

### 2.5 EXT-R13-09 — 결과 JSON 전달 실패의 최종 보장 및 보조 경로 충돌

- **L1 현상**: ① stdout·stderr·fallback 이 동시에 실패해도 **원래 rc 를 그대로** 반환(RB-138 pre: 원래 rc 0 → rc 0, 증거는 어디에도 없음) ② fallback 경로가 백업·완료 기록과 같아도 **덮어쓴다**(RB-140/141 pre: 백업·완료 기록이 결과 JSON 으로 파괴) ③ 이전 실행 결과 파일이 있으면 **덮어쓴다**(RB-143 pre) ④ 읽지 않는 소비자에서 무기한 대기(RB-144 pre: 6초 내 미종료 → SIGKILL) ⑤ 전달 상태를 기록할 축이 없어 소비자가 증거 미수신을 알 수 없다.
- **L2 직접 원인**: fallback 이 `writeFileSync(path)`(덮어쓰기)였고, 전달 실패가 종료코드에 반영되지 않았으며, 재시도가 **횟수(스핀 200,000회)** 기준이었다.
- **L3 구현 구조**: 전달(delivery)이 업무 결과(operationOutcome)와 같은 rc 공간에 섞여 있고, 검증(fsync·재읽기)이 없는 보조 쓰기 경로였다.
- **L4 공통 설계**: "증거가 도달했는가"를 **별도 축**으로 관리하지 않으면, 성공 코드만 보는 소비자는 증거 부재를 성공으로 오인한다. 또한 보조 경로가 기존 증거와 같은 이름 공간을 쓰면 복구 수단이 파괴 수단이 된다.
- **L5 통제 실패**: OUT-01~10 반례(감사 §10.3 권고표)가 전무했다.
- **교정(post)**: `resultDelivery` 축(1차 stdout / stderr / fallback, `delivered`·`durable`·각 채널 시도·오류) + fallback 전용 쓰기(`O_CREAT|O_EXCL`, 충돌 차단, write→fsync(파일)·fsync(디렉터리) 기록 → 재읽기 바이트 일치, 실패 시 이번 호출이 만든 파일만 제거) + `runId` 대응 + 벽시계 마감(`writeAllSyncFd(fd, buf, timeoutMs)`, EAGAIN 재시도는 `deadline` 기준, 파이프는 `_handle.setBlocking(false)` 로 커널 블로킹 차단) + 전 채널 실패 시 **rc 7**. 실측 확인: 읽지 않는 소비자 + 700ms 마감에서 **883ms 만에 종료**하고 188KB 결과를 fallback(durable)에 보존.

---

## 3. 시험 결과 (RB-120~145, 실 PG 18.7 55475 · R13-G v3 트리)

### 3.1 EXT-R13-05 (RB-120~127, post 8/8 · pre 8/8 결함 재현)

| ID | 시나리오 | pre `r13b-1` 실측(결함) | post `r14b-1` 실측 |
|---|---|---|---|
| RB-120 | **동일 행** 봉인 훼손 + `originCorrectionId=999` + 대체 초안 + `--allow-untrusted` | `rc 0 COMMITTED·dbChanged 1` — 대체 초안이 이 행 데이터로 커밋 | `rc 3` `UNTRUSTED_PROVENANCE_QUARANTINED` · `shapeIssue:ENVELOPE_INTEGRITY_MISMATCH` · `provenanceStatus:conflict` · `provenanceIssue:ORIGIN_ROW_ID_MISMATCH` · `hasFallbackDraft:false` · `fallbackDraftWithheld:true` · `exemptibleWithAllowUntrusted:false` · `forcedQuarantineRowIds:[1]` · DB 봉투 1·백업 미생성 |
| RB-121 | 동일 행 봉인 훼손 + 출처 = 타 공시(R2/D2) + 대체 초안 + `--allow-untrusted` | `rc 0 COMMITTED` | `rc 3` · `provenanceStatus:conflict` · `ORIGIN_PROVENANCE_MISMATCH` · `shapeIssue:ENVELOPE_INTEGRITY_MISMATCH` · DB 무변경 |
| RB-122 | 출처 필드 자체 미해독 3형 — ① 출처 키 누락 ② 출처 타입 오류 ③ `originCorrectionId:"1"` | 3형 모두 `rc 0 COMMITTED` | 3형 모두 `rc 3` · `shapeIssue:INVALID_ENVELOPE_SHAPE` · `provenanceStatus:unproven` · `provenanceIssue:ORIGIN_PROVENANCE_ABSENT/INVALID` · 대체 초안 미보존 · DB 무변경 |
| RB-123 | 링크/계보 오류 3형 — ① EDIT + restoreOf ② RESTORE + restoreOf=null ③ RESTORE 대상 미선행(999999) | 3형 모두 `rc 0 COMMITTED` | 3형 모두 `rc 3` · `OPERATION_TARGET_LINK_MISMATCH`(conflict/unproven) · `RESTORE_TARGET_NOT_PRECEDING`(conflict) · DB 무변경 |
| RB-124 | 미지원 봉투 버전(v4) + 대체 초안 (기본 · `--allow-untrusted` 둘 다) | 기본 `rc 3`(shape) · **`--allow-untrusted` `rc 0 COMMITTED·dbChanged 1`** | 기본·allow **모두 `rc 3`** `UNTRUSTED_PROVENANCE_QUARANTINED` · `provenanceStatus:unproven` · `forcedQuarantineRowIds:[1]` · DB 무변경 |
| RB-125 | (a) 잘린 v2 봉투 + 대체 초안 + allow (b) 정상 v2 direct + 레거시 평문 | (a) `rc 0 COMMITTED` (b) 정상 | (a) `rc 3` `V2_ORIGIN_UNBOUND`(unproven) · 대체 초안 미보존 (b) **기존 계약 유지** `rc 0 COMMITTED·dbChanged 1`, 레거시 무변경·v2 는 초안으로 정상 다운그레이드 |
| RB-126 | 형상 손상 + RESTORE 계보 (a) 대상 정상=입증 (b) 대상 삭제=미입증 | (a) `rc 0` (b) **`rc 0 COMMITTED`** | (a) `issueClass:shape` · `provenanceStatus:proven` · `exemptible:true` → `rc 0 COMMITTED·dbChanged 2` (기존 호환 유지) (b) `rc 3` · `provenanceIssue:RESTORE_TARGET_MISSING`(conflict) · DB 무변경 |
| RB-127 | 복합 집합(레거시+정상 v3+손상·출처입증+손상·출처충돌+미지원 v4) + `--allow-untrusted` | `rc 0 COMMITTED·dbChanged 4`, 강제 격리 0 | `rc 3` · `forcedQuarantineRowIds:[4,5]`(기대 일치) · blocking 3건 `shape/proven/exemptible:true`, `provenance/conflict/exemptible:false`, `provenance/unproven/exemptible:false` · **업무 데이터 전체 무변경**(봉투 4·백업 미생성) |

### 3.2 EXT-R13-06 (RB-128·129, post 2/2 · pre 2/2 결함 재현)

| ID | 시나리오 | pre 실측(결함) | post 실측 |
|---|---|---|---|
| RB-128 | downgrade UPDATE 트리거가 `receipt_no` 변조 | `rc 5`, `COMMITTED_RECHECK_FAILED`, DB 접수번호 `TAMPERED-RCPT-128` 2행, 봉투 0 | `rc 1`, `POST_UPDATE_IDENTITY_MISMATCH`, `commitOutcome:ROLLED_BACK`, `dbChanged:0`, DB 접수번호 원본 2행, 봉투 2 |
| RB-129 | restore UPDATE 트리거가 `disclosure_id` 변조 | `rc 5`, `COMMITTED_RECHECK_FAILED`, DB 공시 id `102` 2행 | `rc 1`, `POST_RESTORE_IDENTITY_MISMATCH`, `ROLLED_BACK`, `dbChanged:0`, `restored:0`, DB 공시 id `101` 2행(다운그레이드 상태 유지) |

### 3.3 EXT-R13-07 (RB-130~132, post 3/3 · pre 3/3 결함 재현)

| ID | 시나리오 | pre | post |
|---|---|---|---|
| RB-130 | COMMIT 불명확 + `databaseReconciliationRequired/evidenceRepairRequired/operatorInterventionRequired/reconciliationRequired=false` + `databaseChanged/databaseOperationSucceeded=false` | `rc 0` · `stateContractValid:true` · 위반 0 | `rc 1` · `stateContractValid:false` · 위반 7건(`databaseChanged:must-be-null-when-commit-unknown`·`databaseOperationSucceeded:must-be-null…`·`operationSucceeded:must-not-be-true…`·`databaseReconciliationRequired:contradicts-commitOutcome:false:expected:true`·`evidenceRepairRequired:contradicts…`·`operatorInterventionRequired:not-equal-derived`·`exitCode:0-with-unresolved-reconciliation`) · `stateContractEnforcedExitCode:1` · `stateContractOriginalExitCode:0` · 전 플래그 fail-closed |
| RB-131 | 모순 5형 — split-false / rc 0 미해결 재대조 / 재확인 실패인데 전체 성공 / COMMIT 거부인데 DB 성공 / 타입 오류 | 5형 모두 `rc 0`·`valid:true` | 5형 모두 `rc 1`·`valid:false`·기대 위반 검출·`enforced:1` (rc0 케이스는 위반 1건 `exitCode:0-with-unresolved-reconciliation`, 거부 케이스는 `commitConfirmed:false`·`writeRequired:true`) |
| RB-132 | 정상 분기 4종(check·downgrade·restore·idempotent no-op) 무위반 회귀 + r14b-1 문서/버전/신규 축 | `r13b-1`, R14-B 절 없음 | 4분기 전부 `stateContractValid:true`·위반 0, `toolVersion:r14b-1`, R14-B 절·rc 7 문구 존재, `writeRequired`·`commitConfirmed`·`resultDelivery.runId` 존재 |

### 3.4 EXT-R13-08 (RB-133, post PASS · pre 결함 재현)

| 분기 | rc | writeRequired | commitConfirmed | databaseOperationSucceeded | databaseChanged | commitOutcome | pre |
|---|---:|---|---|---|---|---|---|
| 정상 조회(check) | 0 | false | null | null | false | NOT_STARTED | `writeRequired`/`commitConfirmed` 필드 자체 없음 |
| 정상 무변경(downgrade, 대상 0) | 0 | false | null | **true**(호환 유지) | false | NOT_STARTED | 동일 의미 혼재(필드 없음) |
| 정상 무변경(restore 멱등) | 0 | false | null | **true**(호환 유지) | false | NOT_STARTED | 동일 |
| 실제 변경(downgrade) | 0 | true | true | true | true | COMMITTED | 필드 없음 |
| 실제 변경(restore) | 0 | true | true | true | true | COMMITTED | 필드 없음 |
| COMMIT 결과 불명확(mock pg 응답 유실) | 5 | true | null | null | null | COMMIT_OUTCOME_UNKNOWN | 필드 없음 |
| 서버 COMMIT 거부(지연 제약 23514) | 1 | true | false | false | false | ROLLED_BACK | 필드 없음 |
| COMMIT 확정 후 증거 실패(rc 6) | 6 | true | true | true | true | COMMITTED | 필드 없음 |

### 3.5 EXT-R13-09 (RB-134~145 = OUT-01~10 + 실행 ID, post 12/12 · pre 12/12 결함 재현)

| ID | 감사 반례 | pre 실측(결함) | post 실측 |
|---|---|---|---|
| RB-134 (OUT-01) | stdout 정상 | `runId`·`resultDelivery` 없음 | `runId` UUID · `resultDelivery.runId` 대응 · `primaryChannel:stdout` · `fallbackConfigured:false` · `deliveryTimeoutMs:30000` |
| RB-135 (OUT-02) | 부분 쓰기·느린 소비자(256B/3ms, 1,200행 210KB) | 절단 없음(동기 쓰기 유지 — r13b-1 대비 회귀 없음), `resultDelivery` 축 부재 | 209,632B 전체 도착·파싱 성공·1,200행 첫/끝 id 일치·2.6초 완료·전달 축 기록 |
| RB-136 (OUT-03) | stdout 실패·fallback 정상 | fallback 파일 생성, 마커만(전달 축 없음) | `rc 2` · fallback O_EXCL 생성·재읽기 검증 · `stdoutWritten:false`/`stdoutError:ENOSPC`/`fallbackWritten:true`/`delivered:true`/`durable:true`/`channel:stderr+fallback` · 마커 `runId=…:delivered=true` |
| RB-137 (OUT-04) | stdout 실패·fallback 미설정 | stderr 마커 `fallback=none` | `rc 2` · `stderrWritten:true`/`fallbackAttempted:false`/`delivered:true`/`durable:false` · 마커 `fallback=none…durable=false` |
| RB-138 (OUT-05) | stdout·stderr·fallback 동시 실패 | **원래 rc 0 → rc 0**(증거 유실을 정상 종료로) | 원래 rc 0 → **`rc 7`** · 원래 rc 2 → rc 2 유지 |
| RB-139 (OUT-06) | fallback 기록 중 ENOSPC | fallback 파일이 부분 기록된 채 남음 | `rc 2` · `fallbackWritten:false`/`fallbackError:ENOSPC` · **부분 파일 제거**(`!exists`) · `stderrWritten:true`/`delivered:true` |
| RB-140 (OUT-07) | fallback 경로 = 백업 경로 | **백업 파일이 결과 JSON 으로 파괴**(rows 없음) | `rc 0` · `FALLBACK_PATH_CONFLICTS_BACKUP` · 백업 원본 무손상(rows 2) · stderr 전달 |
| RB-141 (OUT-07) | fallback 경로 = `<backup>.committed.json` | **완료 기록 파괴**(`commitOutcome`·`downgradedIds` 없음) | `rc 0` · `FALLBACK_PATH_CONFLICTS_COMMIT_RECORD` · 완료 기록 원본 무손상(`commitOutcome:COMMITTED`·`downgradedIds`) |
| RB-142 (OUT-08) | COMMIT 확정 이후 전달 실패 | (a) rc 0 DB 커밋 (b) 전 채널 실패인데 rc 0 | (a) `rc 0` fallback 에 `COMMITTED`·`dbChanged:2`·`delivered/durable:true` (b) **`rc 7`** 이되 DB COMMIT 유지(봉투 0·초안 2행) — 롤백 아님 |
| RB-143 (OUT-09) | 이전 실행 결과 파일 존재 | **기존 파일 덮어씀**(`stale` 내용 소실) | `rc 2` · `FALLBACK_EXISTS` · 기존 파일 내용 보존 · 새 `runId` 로 구분(마커·JSON 대응) |
| RB-144 (OUT-10) | 읽는 소비자 중단(장시간 대기) | **6초 내 종료 못함**(SIGKILL, 무기한 블로킹) | **883ms 만에 종료** · `stdoutError:DELIVERY_TIMEOUT`(700ms 마감) · fallback durable 보존 · stderr 전달 · `rc 2` |
| RB-145 | 실행 ID 고유·대응 | `runId` 없음 | 두 실행 서로 다른 UUID · 실패 사본 JSON·stderr 마커·fallback 파일이 같은 실행 `runId` 로 묶임 · fallback `delivered/durable` |

### 3.6 기존 회귀 — RB-01~119 120/120 PASS (`r14b-1`, R13-G v3 트리, 실 PG18.7 55475)

| 시험 | 결과 | 태그 |
|---|---|---|
| `r7c_rb_verify.mjs` (RB-01~16+09b) | **17/17** | `f-r7c-rb-post` |
| `r8c_rb_verify.mjs` (RB-17~34) | **18/18** | `f-r8c-rb-post` |
| `r9c_rb_verify.mjs` (RB-35~55) | **21/21** | `f-r9c-rb-post` |
| `r10c_rb_verify.mjs` (RB-56~73) | **18/18** | `f-r10c-rb-post` |
| `r11b_rb_verify.mjs` (RB-74~87) | **14/14** | `f-rb-r11b-post` |
| `r12b_rb_verify.mjs` (RB-88~106) | **19/19** | `f-rb-r12b-post` |
| `r13b_rb_verify.mjs` (RB-107~119) | **13/13** | `f-rb-r13b-post` |
| `r14b_rb_verify.mjs` (RB-120~145, 신규) | **26/26** | `f-rb-r14b-post` |
| **합계** | **146/146** | |

- 모든 Node 시험은 비루프백 egress preload 차단 하 `egressBlocked:0`, PG 는 실행마다 `pg_ctl -m fast stop` rc 0 · `portFree:true` · `postmasterPidExists:false`.

### 3.7 `IS TRUE` CHECK (`results/ext-r7-15-check-truth.json`)

`newAllMatch:true`(10/10) · `oldAllMatch:false`(레거시 `operation=NULL, restoreOf=7` 허용 1건 불일치 유지) · `null7OldAllowed:true`/`null7NewAllowed:false` · `restoreSelfOldAllowed:false`/`restoreSelfNewAllowed:false` · `tablesAfterReset:45` · `leftoverScratchTables:[]` · 실 PG 18.7(55475) · 로그 `logs/check-truth.log`.

### 3.8 신규 변이 — MUT-R14B-01~18 (요구 17종 17/17 KILLED, `results/mutations-r14b/summary.json`)

| 변이 | 내용 | 검출 시험 |
|---|---|---|
| MUT-R14B-01 | EXT-R13-05: 손상 행의 독립 출처 재판정 건너뛰고 전부 shape 로 | RB-120~127 (8건) |
| MUT-R14B-02 | EXT-R13-05: 독립 재판정에서 `originCorrectionId` 행 id 대조 제거 | RB-120·RB-127 |
| MUT-R14B-03 | EXT-R13-05: 손상+출처충돌 행을 shape 로 분류(대체 초안·allow 허용) | RB-120~127 (8건) |
| MUT-R14B-04 | EXT-R13-05: v2 손상 봉투를 입증으로 승격 | RB-125 |
| MUT-R14B-05 | EXT-R13-05: 미지원 버전을 입증으로 승격 | RB-124·RB-127 |
| MUT-R14B-06 | EXT-R13-06: downgrade 트랜잭션 내부 신원 재대조 전체 제거 | RB-128 |
| MUT-R14B-07 | EXT-R13-06: restore 트랜잭션 내부 신원 재대조 전체 제거 | RB-129 |
| MUT-R14B-09 | EXT-R13-07: `databaseReconciliationRequired` 모순 검사 제거 | RB-130 |
| MUT-R14B-10 | EXT-R13-07: rc 0 + 미해결 재대조 검사 제거 | RB-130·RB-131 |
| MUT-R14B-11 | EXT-R13-07: `reconciliationRequired ≡ operatorInterventionRequired` 제거 | RB-133 |
| MUT-R14B-12 | EXT-R13-07: 상태 위반 시 rc 0 유지 | RB-130·RB-131 |
| MUT-R14B-13 | EXT-R13-08: `commitConfirmed` 를 COMMIT 확정에서 null 로 | RB-125·126·128·129·131·132·133·140·141·142 (10건) |
| MUT-R14B-14 | EXT-R13-09: fallback 을 O_EXCL 이 아닌 덮어쓰기로 | RB-143 |
| MUT-R14B-15 | EXT-R13-09: fallback 경로 충돌 검사 제거 | RB-140·RB-141 |
| MUT-R14B-16 | EXT-R13-09: 전달 전면 실패 시 rc 0 유지 | RB-138·RB-142 |
| MUT-R14B-17 | EXT-R13-09: 재시도 벽시계 마감 무시 | RB-144 |
| MUT-R14B-18 | EXT-R13-09: stdout/stderr 비차단 전환 제거 | RB-144 |

원본 복원: 변이마다 실행 직후 원본 바이트 복원·sha256 재확인, `originalSha256 == finalSha256 == c2a71b79…`, `restoredIdentical:true`, survived `[]`.

---

## 4. 교정 내역 (`r13b-1` → `r14b-1`, 1파일 · 2,382 → 2,871줄)

### 4.1 EXT-R13-05 — 2축 분리·독립 출처 판정

```text
classifyRowForRollback(record, rowsById)
  base = 제품 분류기 classifyCorrectionHistoryRowForRollback(record)
  ├ base.kind === "downgrade_to_draft"(형상 정상)
  │    issue = rollbackTrustIssue(...) → 있으면 provenance 강제 격리(기존 r13b-1 로직 유지 + shapeIssue/provenanceStatus 추가)
  └ base.kind === "block_untrusted"(형상 손상·미지원·형상 오류)
       shapeIssue = base.issue ?? UNVERIFIED_ENVELOPE
       provenance = independentShapeProvenance(record, rowsById)      // 씰 검증과 독립
       ├ proven   → { issueClass:"shape", provenanceStatus:"proven", fallbackDraft: rawFallback,
       │              exemptibleWithAllowUntrusted: Boolean(rawFallback) }   // 제한적 기존 호환 계약
       └ conflict/unproven → { kind:"block_untrusted", issue: provenanceIssue, shapeIssue,
                                issueClass:"provenance", provenanceStatus, fallbackDraft:null,
                                fallbackDraftWithheld:rawFallback!==null, exemptibleWithAllowUntrusted:false }
downgrade 차단 조건(불변): forcedQuarantine = issueClass==="provenance" || !exemptibleWithAllowUntrusted
  → blocking.length>0 && (forcedQuarantine.length>0 || !allowUntrusted) 이면 rc 3(전체 차단·DB 무변경·백업 미생성)
check 응답: nonLegacyRows[]·blocking[] 에 issue·issueClass·shapeIssue·provenanceStatus·provenanceIssue·
            hasFallbackDraft·fallbackDraftWithheld·exemptibleWithAllowUntrusted 동시 보고
```

- `PROVENANCE_QUARANTINE_ISSUES` 확장: `ORIGIN_PROVENANCE_INVALID`·`OPERATION_TARGET_LINK_MISMATCH`·`RESTORE_TARGET_NOT_PRECEDING`·`V2_ORIGIN_UNBOUND`·`UNSUPPORTED_ENVELOPE_VERSION`·`UNVERIFIED_ENVELOPE` 추가(fail-closed 기본 격리).
- `PROVENANCE_UNPROVEN_ISSUES` 신설 → `provenanceStatus` 가 `unproven`/`conflict` 로 분리 보고된다.

### 4.2 EXT-R13-06 — 트랜잭션 내부 물리 신원 재대조

- downgrade: `identitySetFingerprint(dbNow)` vs `identitySetFingerprint(rowsAfter)` + 행별 `rowIdentityMatches(row, dbRow)` + `changedRowsCount === onDisk.rows.length` → 불일치 시 `POST_UPDATE_IDENTITY_MISMATCH`/`POST_UPDATE_ROW_COUNT_MISMATCH` 로 throw → 같은 트랜잭션 `ROLLBACK`.
- restore: 동일 구조로 `POST_RESTORE_IDENTITY_MISMATCH`/`POST_RESTORE_ROW_COUNT_MISMATCH` → `ROLLBACK`. 외부 재확인(`externalVerify*`)은 그대로 유지.

### 4.3 EXT-R13-07·08 — 상태 계약 불변식·신규 축

- `applyStateContract(payload, exitCode)` 재작성: 타입 검사 → COMMIT 상태별 사실 불변식(불명확/확정/거부/NOT_STARTED) → `writeRequired`·`commitConfirmed` 파생·모순 검사 → `databaseReconciliationRequired`·`evidenceRepairRequired` 재계산·대조 → `operatorInterventionRequired`/`reconciliationRequired` 동치 → rc 0 + 미해결 재대조 금지 → 위반 시 fail-closed + rc 0 금지.
- 신규 결과 키: `writeRequired`, `commitConfirmed`, `runId`, `resultDelivery`, `exitCode`, 필요 시 `stateContractEnforcedExitCode`·`stateContractOriginalExitCode`.

### 4.4 EXT-R13-09 — 결과 전달 축·전용 fallback·마감시간·rc 7

- `resultDeliveryBase()`(runId·primaryChannel·fallbackConfigured/Path·deliveryTimeoutMs) 를 1차 JSON에, 장애 시 `channel`·`stdoutAttempted/Written/Error`·`stderrAttempted/Written/Error`·`fallbackAttempted/Written/Error`·`delivered`·`durable`·`exitCode` 를 덧붙인다.
- `writeFallbackResult()`: 경로 충돌 검사 → `O_CREAT|O_EXCL` → writeAll → fsync(file) → fsync(dir) → 재읽기 바이트 일치 → 실패 시 이번 호출이 만든 파일만 제거.
- `writeAllSyncFd(fd, buf, timeoutMs)`: 파이프 `setBlocking(false)` + `deadline` 기준 EAGAIN 재시도 → 초과 시 `DELIVERY_TIMEOUT`.
- 전 채널 실패 + 원래 rc 0 → **rc 7** (`RESULT_DELIVERY_FAILED`), rc 5·6 등은 유지.
- 마커(기존 형식 유지 + 확장): `ROLLBACK_GUARD_STDOUT_WRITE_FAILED:<reason>:exitCode=<n>:fallback=<path>:runId=<uuid>:stderrWritten=…:stderrError=…:fallbackWritten=…:fallbackError=…:delivered=…:durable=…:deliveryFailed=…:exitCodeEnforcedByDelivery=…`

### 4.5 변경 규모

```text
1 file changed (scripts/rollback_guard.mjs: 2,382 → 2,871 줄 · 144,653 → 180,261 B)
r14b-from-r13b.patch 800줄 · 57,766 B · git apply --check OK · 적용 결과 sha256 c2a71b79… (원본과 바이트 동일)
새 시험 스크립트: r14b_rb_verify.mjs(RB-120~145) · run_r14b_mutations.py(MUT-R14B-01~18 + EQ-01~03)
```

---

## 5. 한계·투명 고지

1. **가드 단독 라운드**: 제품 코드(`/workspace/dart`)·운영 DB·GitHub·IAAS 무접촉. 제품 게이트 평가기·R13-A/C 항목은 범위 밖이다.
2. **동등 변이 3종(생존 고지)**: `MUT-R14B-EQ-01`(downgrade 행별 신원 대조만 제거)·`EQ-02`(신원 집합 지문 비교만 제거)는 같은 변조를 **다른 겹이 계속 검출**해 결함이 재현되지 않았다(이중 방어). `EQ-03`(처리 행 수 검사 제거)은 UPDATE 루프가 `rowCount!==1` 이면 즉시 예외로 전체 원복하므로 `updated≠대상 수` 상태에 **구조적으로 도달할 수 없는** 방어 불변식이다. 요구 변이 17종은 전건 KILLED 이며, 이 3종의 생존은 시험 공백이 아니라 중복·도달 불가 방어의 증거로 그대로 보고한다.
3. **RB-109 기대 갱신(구 시험 조정)**: `r13b_rb_verify.mjs` 의 RB-109 는 "미지원 봉투 버전은 `issueClass:shape`·`--allow-untrusted` 해제 가능"을 기대했다. EXT-R13-05 교정으로 미지원 버전은 **출처 미입증 → 강제 격리**가 되었으므로(RB-124 로 신규 고정), RB-109 에 `R14B_EXPECT_TOOL_VERSION=r14b-1` 분기를 추가해 **post 기대를 강화된 계약으로** 바꿨다(pre `r13b-1` 기대는 종전 그대로 유지). 같은 파일의 RB-119 는 버전 문자열을 환경값으로 받도록 일반화했다. 그 밖의 RB-01~108·110~118 assertion 은 수정하지 않았다.
4. **RB-135(OUT-02) 의 pre 성격**: `r13b-1` 은 r12b 대비 이미 동기 쓰기로 절단을 제거했으므로, 이 시험의 pre 는 "절단 결함 재현"이 아니라 **회귀 없음 + 전달 축 부재**를 확인하는 성격이다(RB-144 가 마감시간 결함을 실제로 재현한다).
5. **`writeAllSyncFd` 실측 교훈**: Node 는 파이프 stdout 을 비차단으로만 열어 주지 않는다. `setBlocking(false)` 없이 `writeSync` 하면 커널이 블로킹해 **벽시계 마감시간이 무력화**된다(RB-144 pre 6초 타임아웃 실측). 교정은 fd 1·2 에 대해 `_handle.setBlocking(false)` 를 시도하고 EAGAIN 을 마감까지 재시도하는 구조다. `_handle` 이 없는 환경(파일·tty)에서는 기존 동작 그대로다.
6. **fallback 내용의 자기참조**: fallback 파일은 "stderr 전달 성공"을 전제로 `fallbackWritten:true`·`delivered:true` 를 적는다. 이는 감사 OUT-03 시나리오(둘 다 성공)에서 안전하지만, stderr 까지 실패한 경우 파일 내용의 `stderrWritten` 은 실제와 다를 수 있다(실측 진실은 stderr 마커에 남는다 — 마커는 실측값을 기록). RB-136~145 는 마커 실측값으로 판정한다. 따라서 fallback 파일은 **증거 보존용**이며 1차 판정 근거는 마커·rc 다.
7. **rc 계약**: 0=정상(증거 완성) · 1=오류(무변경/확정 롤백/계약 미충족/초기화 실패) · 2=봉투 잔존 관찰 · 3=비신뢰 봉투 차단(원천 귀속 충돌·미입증은 `--allow-untrusted` 로도 차단) · 4=신원/상태 불일치 · 5=COMMIT 불명확 또는 재확인 실패 · 6=DB COMMIT 확정·전체 후처리 성공 미입증 · **7=결과 JSON 전달 실패(원래 rc 0)**. `operationalCutoverReady` 는 모든 결과에서 **false**.
8. **하네스 조정(투명 고지)**: ① 경로·포트·role 을 이번 라운드 값(`/workspace/.tmp/d03_r14b`, `55475`, `r14b_test`)으로 치환. ② `r8c_rb_verify.mjs` 의 보조 DB 생성용 superuser 접속 정보(`/workspace/.tmp/d03_r14b/run`, `55475`, `OWNER r14b_test`) 치환. ③ `r11b_iso_runner.py` 가 `R14B_EXPECT_TOOL_VERSION` 을 자식에게 전달하도록 1줄 추가. ④ `build_r13g_tree.sh` 신규 작성(R13-G 누적 패치 = `cumulative-r13-from-head.patch` 트리만 빌드). ⑤ `r14b_rb_verify.mjs` 신규 작성.
9. **시험 전용 주입**: ① 상태 계약 모순 `ROLLBACK_GUARD_TEST_FAULT=state-contract-corrupt:<unknown-derived-false|split-false|rc0-unresolved-reconciliation|recheck-failed-with-success|rejected-with-db-success|type-invalid>`(가드 정상 경로에서는 토큰이 없어 동작하지 않음) ② fallback ENOSPC `result-fallback-enospc` ③ 물리 신원 변조는 **DB BEFORE UPDATE 트리거**(`r14b_tamper_fn`)로 주입하고 시험 종료 시 제거 ④ COMMIT 응답 유실은 `pg-module` mock(실 `pg` 상속, `R14B_COMMIT_FAULT_CODE`) ⑤ COMMIT 거부는 지연 제약 트리거(`23514`).
10. **자원·정리**: PG 데이터·임시 트리·작업장 삭제 완료. 실행 시점 PG `55475` stop rc 0 · 연결 거부 · `postmaster.pid` 없음. `results/boundary-check.json` 에 경계·입출력 sha 기록.
11. **승인 없음**: 본 패키지는 기술 증거이며 운영 전환·배포·제품 채택 승인이 아니다(`approvalIssued:false`, `operationalCutoverReady:false`).

---

## 6. 재현 방법

```bash
BASE=/workspace/.tmp/d03_r14b
mkdir -p $BASE/{scripts,logs,results,run,pgsetup}
cp -a <패키지>/scripts/. $BASE/scripts/
python3 $BASE/scripts/setup_pg.py                  # PGDG 18.7 .deb SHA256 대조 + 무루트 전개
bash    $BASE/scripts/build_r13g_tree.sh           # dart-r13g(R13-G v3 트리) 빌드 + dart 링크
python3 $BASE/scripts/r11b_iso_pg.py init          # 127.0.0.1:55475 · r14b_test · 45테이블

G=$BASE/scripts/rollback_guard.mjs
B=$BASE/scripts/rollback_guard_r13b-1-baseline.mjs
# 신규 표적(pre r13b-1 · post r14b-1)
R10C_GUARD=$B R10C_PHASE=pre  python3 $BASE/scripts/r11b_iso_runner.py script --tag rb-r14b-pre  --file r14b_rb_verify.mjs
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag rb-r14b-post --file r14b_rb_verify.mjs
# 기존 회귀 + 신규 회귀
export R14B_EXPECT_TOOL_VERSION=r14b-1 R12B_EXPECT_TOOL_VERSION=r14b-1
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-rb-r14b-post --file r14b_rb_verify.mjs
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-rb-r13b-post --file r13b_rb_verify.mjs
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-rb-r12b-post --file r12b_rb_verify.mjs
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-rb-r11b-post --file r11b_rb_verify.mjs
R7C_GUARD=$G R7C_PHASE=post R8C_PHASE=post R9C_GUARD=$G R9C_PHASE=post R10C_GUARD=$G R10C_PHASE=post \
  python3 $BASE/scripts/r11b_iso_runner.py script --tag f-r7c-rb-post --file r7c_rb_verify.mjs
R7C_GUARD=$G R8C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-r8c-rb-post --file r8c_rb_verify.mjs
R7C_GUARD=$G R9C_GUARD=$G R9C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-r9c-rb-post --file r9c_rb_verify.mjs
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-r10c-rb-post --file r10c_rb_verify.mjs
python3 $BASE/scripts/r10c_check_truth.py
# 변이(배치 4회) + 동등 변이
python3 $BASE/scripts/run_r14b_mutations.py MUT-R14B-01,MUT-R14B-02,MUT-R14B-03,MUT-R14B-04,MUT-R14B-05,MUT-R14B-06
python3 $BASE/scripts/run_r14b_mutations.py MUT-R14B-07,MUT-R14B-09,MUT-R14B-10,MUT-R14B-11,MUT-R14B-12,MUT-R14B-13
python3 $BASE/scripts/run_r14b_mutations.py MUT-R14B-14,MUT-R14B-15,MUT-R14B-16,MUT-R14B-17,MUT-R14B-18
python3 $BASE/scripts/run_r14b_mutations.py MUT-R14B-EQ-01,MUT-R14B-EQ-02,MUT-R14B-EQ-03
```

운영 적용: `scripts/rollback_guard.mjs` 를 `r14b-1`(sha256 `c2a71b79…`)로 교체. 가드는 저장소 추적 파일이 아니므로 제품 누적 패치와 별도 전환 단위로 관리한다. **rc 6 은 성공(0)이 아니며**, **rc 7 은 "결과 증거가 어디에도 도달하지 못했다"** 는 뜻이므로 소비자는 rc 0 만으로 업무 성공을 단정하지 않는다.

---

## 7. 산출물 무결성

`SHA256SUMS.txt` — 자기 제외 비순환, 전 파일 `sha256sum -c` OK. 핵심 파일:

| 파일 | sha256 |
|---|---|
| `scripts/rollback_guard.mjs` (r14b-1) | `c2a71b79586f808c3ea63bf205e9a00e7eb2abcbe276093155c611e760b4ca00` |
| `scripts/rollback_guard_r13b-1-baseline.mjs` (r13b-1) | `49eeea792a2d0e5aa8f7b50038c3ab3ff5d845adf1ffdb9787cafcb4cb031185` |
| `r14b-from-r13b.patch` | `d27bc463222c9a2296d7763d2e45ed1d8381853a914521fd5bc088e2adaee90e` |

디렉터리 구성:

```text
downloads/d03-p2r14-b-guard-isolation-20261231/
  00-R14B-REPORT.md
  r14b-from-r13b.patch
  scripts/  (rollback_guard.mjs r14b-1 · rollback_guard_r13b-1-baseline.mjs · r14b_rb_verify.mjs ·
             run_r14b_mutations.py · r13b/r12b/r11b/r10c/r9c/r8c/r7c_rb_verify.mjs · r10c_check_truth.py ·
             r11b_iso_pg.py · r11b_iso_runner.py · setup_pg.py · build_r13g_tree.sh · r1g_egress_guard.mjs ·
             r12b_postcommit_throw_preload.mjs)
  results/  (rb-r14b-pre/ · rb-r14b-post/ · f-r7c-rb-post/ · f-r8c-rb-post/ · f-r9c-rb-post/ · f-r10c-rb-post/ ·
             f-rb-r11b-post/ · f-rb-r12b-post/ · f-rb-r13b-post/ · f-rb-r14b-post/ · ext-r7-15-check-truth.json ·
             mutations-r14b/ · mut-MUT-R14B-01..18/ · mut-MUT-R14B-EQ-01..03/ · R14B-OVERVIEW.json · boundary-check.json)
  logs/     (setup_pg.out · build-tree.out · pg-init.out · rb-r14b-pre.out · rb-r14b-post.out · f-r7c.log · f-r8c.log ·
             f-r9c.log · f-r10c.log · f-r11b.log · f-r12b.log · f-r13b.log · f-r14b.log · check-truth.log)
  SHA256SUMS.txt
```
