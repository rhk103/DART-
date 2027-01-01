# D-03 P2-R13-B — 롤백 가드 BLOCKER 2건 · 상태 계약 교정 보고서 (`r13b-1`)

- 작성: 2026-12-31 (Asia/Seoul) · D-03 P2-R13-B
- 대상 감사 의견: `/workspace/downloads/d03-v843-audit-reply-20261231.txt` (`3,258줄`, 감사 기준 시각 2026-12-31 07:50:20 KST, 고정 커밋 `de42a9cb1968565fcc9ddce3344abf0ff867f9d7`, 승인 `approval_issued:false`) — **`EXT-R12-01`(BLOCKER) · `EXT-R12-02`(BLOCKER 위험) · `EXT-R12-04`(MAJOR) · `EXT-R12-05`(MAJOR) · `EXT-R12-06`(MAJOR) · `EXT-R12-M04`(MINOR)**
- 범위: **저장소 밖 별도 운영 도구 `scripts/rollback_guard.mjs` 1개 파일 전용** (`/workspace/dart`·제품 코드·운영 DB·GitHub push·IAAS 무접촉; 읽기 전용 기준선만 사용)
- 기준선: `r12b-1` `/workspace/downloads/d03-p2r12-b-guard-v3-compat-20261231/scripts/rollback_guard.mjs` sha256 `be0c70f35abe55d985c4fc94c400b29b3a7acebae7b2fdaec4aeab34a45ced78` (2,125줄 · 125,605 B)
- 결과물: **`r13b-1` sha256 `49eeea792a2d0e5aa8f7b50038c3ab3ff5d845adf1ffdb9787cafcb4cb031185`** (2,382줄 · 144,653 B)
- 패치: `r13b-from-r12b.patch` (520줄 · 36,896 B · sha256 `5024e0b876a31fc887a6aa8441534512eb0d83436ff7aa5a051a6b1dedc433a0`) · `git apply --check` OK · 적용 결과 sha256 `49eeea79…` (원본과 바이트 동일)
- 실행 환경: 실 PostgreSQL **18.7**(`18.7-1.pgdg13+5`) **`127.0.0.1:55472`**, role/db `r13b_test`, 45테이블, Node **v22.14.0**
- 가드 검증 기준 제품 트리: **R12-G v3 통합 트리** = `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 깨끗한 `git archive` + `cumulative-r12-from-head.patch`(R12-G 패키지, 107파일) → api 빌드 194 dist 파일. 스냅샷 모듈 `dist/lib/correction-history-snapshot.mjs` sha256 `b60f1f464a032202695106f0bfca9de43e600145f80f4c412f209783b8fa2599` (v3 봉투·`originCorrectionId` 계약).
- 작업장: `/workspace/.tmp/d03_r13b` (완료 후 삭제) · 산출물: `/workspace/downloads/d03-p2r13-b-guard-blockers-20261231/`

---

## 1. 결론

| 항목 | 결과 |
|---|---|
| **EXT-R12-01** 필수 v3 해독 함수 부재 (BLOCKER) | `validateRollbackModule` 시작 계약 검사 추가 — `classifyCorrectionHistoryRowForRollback`·`summarizeCorrectionHistoryRollback`·`decodeCorrectionHistoryRecord` 중 하나라도 없거나 함수가 아니면 **DB 연결·읽기·쓰기 전에 `ENV_CONTRACT_MISSING`(rc 1)·`moduleContract.missingExports/nonFunctionExports` 보고·DB 무변경**으로 fail-closed 중단. `rollbackTrustIssue` 의 `typeof decodeCorrectionHistoryRecord !== "function" → null`(검사 생략) 분기를 `ENV_CONTRACT_MISSING` 차단으로 교체(다층 방어). 해독 중 예외는 `ENVELOPE_DECODE_FAILED`(강제 격리)로 처리. |
| **EXT-R12-02** v3 원천 귀속 충돌의 일반 예외 우회 (BLOCKER 위험) | `classifyRowForRollback` 이 `issueClass: "provenance"` 를 부여하고 **`fallbackDraft: null`(대체 초안 미보존)·`fallbackDraftWithheld:true`·`exemptibleWithAllowUntrusted:false`** 로 차단. downgrade 차단 조건은 `forcedQuarantine.length > 0 || !allowUntrusted` — **provenance 가 하나라도 있으면 `--allow-untrusted` 와 무관하게 rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED`·DB 무변경·백업 미생성**. `--allow-untrusted` 는 형상 손상 봉투(`issueClass:"shape"`, 대체 초안 보유)에만 남는다(기존 호환 유지). check 응답 `nonLegacyRows` 에 `issueClass`·`exemptibleWithAllowUntrusted`, summary 에 `provenanceBlockedRowIds` 추가. |
| **EXT-R12-04** 확정 COMMIT 후 DB 성공 의미 통일 | downgrade·restore 모두 **`databaseOperationSucceeded`(서버가 DB COMMIT 을 확정했는가)=true**(`COMMITTED`·`COMMITTED_RECHECK_FAILED`·COMMIT 확정 후 처리 예외 모두), **`externalRecheckVerified`**(별도 연결 재확인 — restore 응답에도 추가), **`operationSucceeded`/`restoreSucceeded`=전체 성공 조건(재확인 + 운영 증거 완성)**. downgrade 의 rc 6 완료 기록 실패에서 `operationSucceeded` 를 false 로(이전 true), restore 재확인 실패에서 `databaseOperationSucceeded` 를 true 로(이전 false), restore COMMIT 서버 거부 분기에 `databaseOperationSucceeded:false` 명시. |
| **EXT-R12-05** rc 6 재대조 요구 필드 전 분기 통일 | `applyStateContract` 단일 경계에서 **`databaseReconciliationRequired`**(확정 후 재확인 미성공·COMMIT 불명확), **`evidenceRepairRequired`**(운영 증거 미완성), **`operatorInterventionRequired` = 둘의 합**, **`reconciliationRequired` = operatorInterventionRequired** 를 파생. downgrade rc 6(완료 기록 미완성)이 이전 `reconciliationRequired=false` 였던 분기 — 이제 rc 6·rc 5·COMMIT 후 예외에서 항상 `true`, 정상 rc 0 에서 모두 `false`. downgrade 결과의 중복 표기를 제거해 파생이 단일 근거가 되게 했다. |
| **EXT-R12-06** 결과 JSON 완전 출력·초기 예외 상태 계약 | `out()` 이 `process.stdout.write`+즉시 `process.exit` 대신 **fd 1 에 `writeSync` 로 전체 바이트를 기록 완료(부분 쓰기·EAGAIN 재시도)한 뒤에만 종료**. 쓰기 실패(EPIPE·ENOSPC) 시 같은 JSON 을 stderr 와 `ROLLBACK_GUARD_RESULT_FALLBACK` 파일에 보존하고 마커 기록. 모듈 import(`ENV_MODULE_LOAD_FAILED`)·pg 로드(`ENV_PG_MODULE_UNAVAILABLE`)·계약(`ENV_CONTRACT_MISSING`)·DB 연결(`DB_CONNECT_FAILED`)·실행 중 예외(`GUARD_UNHANDLED_ERROR`) 모두 **10개 상태 키를 갖춘 JSON(rc 1, DB 무변경·NOT_STARTED)** 으로 보고. 상태 필드는 `Boolean()` 강제 변환 대신 정확한 타입 검사(3값 true/false/null·boolean), 위반 시 fail-closed 강하 + `stateContractValid:false`/`stateContractViolations` 기록(정상 응답은 전부 `stateContractValid:true`). |
| **EXT-R12-M04** 사용 설명 rc 6 의미 | 상단 사용 설명 갱신: rc 6 = **DB COMMIT 확정 · 전체 후처리 성공 미입증(외부 재확인 성공 후 완료 기록 미완성, 또는 COMMIT 확정 직후 예상 외 처리 예외) — 자동 재실행 금지 · 구버전 기동 불허 · 별도 상태 대조 필요(`reconciliationRequired=true`)**. `"rc 6 은 '외부 재확인까지 성공했다'는 뜻이 아니다(외부 재확인 실패는 rc 5)"` 명시, 과거 문구 `6 COMMITTED(외부 재확인 성공) 이되 …` 제거. `TOOL_VERSION = "r13b-1"`. |
| 표적 시험 | **RB-107~119 13/13 PASS** (post `r13b-1`) · pre `r12b-1` 13/13(결함 재현 assertion) |
| 기존 회귀 | **RB-01~106 107/107 PASS** (R12-G v3 통합 트리, `r13b-1`) — RB-01~16+09b 17/17 · RB-17~34 18/18 · RB-35~55 21/21 · RB-56~73 18/18 · RB-74~87 14/14 · RB-88~106 19/19 |
| `IS TRUE` CHECK | **10/10** (`newAllMatch:true` · `oldAllMatch:false` 레거시 1건 불일치 유지 · `tablesAfterReset:45` · `leftoverScratchTables:[]`) |
| 신규 변이 | **MUT-R13B-01~16 16/16 KILLED**, survived `[]`, 변이마다 원본 복원 sha 일치 (`49eeea79…`), `restoredIdentical:true` |
| 경계 | `/workspace/dart` HEAD `2d06f523…`·tree `95eee996…`·status `?? BLOCKED.md`,`?? reports/` 무변경 · GitHub push 없음 · IAAS 무접촉 · PG `55472` 정지·FREE(`postmaster.pid` 없음) · 임시 작업장 삭제 · `operationalCutoverReady:false` 유지 |

**판정 요지**: 이번 라운드는 v8.43 의 두 BLOCKER(해독 함수 부재 시 신뢰 검사 생략, 원천 귀속 충돌의 `--allow-untrusted` 우회)를 fail-closed 다층 경계(시작 계약 검사 + 내부 차단 + 대체 초안 미보존)로 닫고, 상태 필드의 이름별 의미를 audit 권고 구조로 통일했다(`databaseOperationSucceeded` / `externalRecheckVerified` / `operationSucceeded` / `operationalEvidenceComplete`, 그리고 `reconciliationRequired` / `databaseReconciliationRequired` / `evidenceRepairRequired` / `operatorInterventionRequired`). 결과 출력은 동기 완료 쓰기로 절단을 제거하고 초기 예외까지 10키 상태 계약 JSON 으로 보고한다. `r13b-1` 은 기술 증거이며 운영 전환·배포·제품 채택 승인이 아니다(`operationalCutoverReady:false`).

---

## 2. 교정 내역 (`r12b-1` → `r13b-1`, 1파일 · +257줄)

### 2.1 EXT-R12-01 — 시작 계약 검사 · 다층 방어

- `REQUIRED_MODULE_CONTRACT = ["classifyCorrectionHistoryRowForRollback","summarizeCorrectionHistoryRollback","decodeCorrectionHistoryRecord"]` · `validateRollbackModule(mod, path)` → `{ok, code:"ENV_CONTRACT_MISSING", modulePath, requiredExports, missingExports, nonFunctionExports}`.
- 초기화 블록을 `initStage`(pg-module → module-import → module-contract → db-client → db-connect → ready) 추적으로 감싸고, 계약 불충족 시 `new pg.Client`·`client.connect()` **이전**에 `out(initializationFailurePayload("ENV_CONTRACT_MISSING", …), 1)`.
- `rollbackTrustIssue`: `typeof decodeCorrectionHistoryRecord !== "function"` 이면 `null`(오류 없음) 대신 `"ENV_CONTRACT_MISSING"` 반환 → `classifyRowForRollback` 이 provenance 강제 격리로 처리. `decodeCorrectionHistoryRecord` 예외는 기존대로 `"ENVELOPE_DECODE_FAILED"` → 이제 provenance 로 강제 격리.
- 제품 분류기의 형상·봉인 손상(`UNSUPPORTED_ENVELOPE_VERSION`·`EXPECTED…`·`ENVELOPE_INTEGRITY_MISMATCH` 등)은 `issueClass:"shape"` 로 기존 호환 예외 경로 유지(대체 초안 보유 시에만 `exemptibleWithAllowUntrusted:true`).

### 2.2 EXT-R12-02 — 강제 격리

```text
classifyRowForRollback (base = downgrade_to_draft 인데 rollbackTrustIssue != null)
  → { kind:"block_untrusted", issue, issueClass:"provenance", knownProvenanceIssue, fallbackDraft:null,
      fallbackDraftWithheld: rawFallback!==null, exemptibleWithAllowUntrusted:false }
downgrade 차단 조건
  forcedQuarantine = blocking.filter(x => x.issueClass==="provenance" || !x.exemptibleWithAllowUntrusted)
  if (blocking.length>0 && (forcedQuarantine.length>0 || !allowUntrusted)) → rc 3
     code = provenanceQuarantined ? "UNTRUSTED_PROVENANCE_QUARANTINED" : "UNTRUSTED_ENVELOPE_BLOCKED"
     blocking[]: { id, issue, issueClass, hasFallbackDraft, fallbackDraftWithheld, exemptibleWithAllowUntrusted }
     allowUntrustedRequested, forcedQuarantineRowIds, reason(강제 격리 안내)
```
- `rollbackTrustIssue` 가 non-null 을 반환하는 경우(base 가 direct 인데 v3 귀속 판정 실패)는 모두 provenance 이며, `PROVENANCE_QUARANTINE_ISSUES`(ORIGIN_ROW_ID_MISMATCH · ORIGIN_PROVENANCE_ABSENT/MISMATCH · RESTORE_TARGET_MISSING/FOREIGN_SCOPE/UNVERIFIED · RESTORE_SOURCE_ATTRIBUTION_MISMATCH · ENVELOPE_DECODE_FAILED · ENV_CONTRACT_MISSING)로 문서화. 목록 밖 새 issue 도 기본 격리(fail-closed, `knownProvenanceIssue:false`).

### 2.3 EXT-R12-04 · EXT-R12-05 — 상태 의미 계약

`applyStateContract` (단일 경계):
- 타입 검사: 3값(`databaseOperationSucceeded`·`dataCompatibleWithLegacyCode`·`databaseChanged`) 은 `true|false|null`, boolean(`operationalEvidenceComplete`·`operationalCutoverPrerequisitesMet`·`legacyCodeStartAllowed`·`reconciliationRequired`) 은 정확한 `boolean`, `commitOutcome` 은 비어 있지 않은 문자열. 위반은 `stateContractViolations` 에 남기고 fail-closed 값으로 강하(`stateContractValid`).
- 파생: `commitConfirmed = commitOutcome ∈ {COMMITTED, COMMITTED_RECHECK_FAILED}` · `commitUnknown = commitOutcome === COMMIT_OUTCOME_UNKNOWN`
  - `databaseReconciliationRequired` = `commitUnknown ? true : (commitConfirmed ? externalRecheckVerified !== true : false)`
  - `evidenceRepairRequired` = `(commitConfirmed || commitUnknown) ? operationalEvidenceComplete !== true : false`
  - `operatorInterventionRequired` = 둘의 OR, `reconciliationRequired` = `reconciliationRequired || operatorInterventionRequired`

| 상황 | rc | databaseOperationSucceeded | databaseChanged | externalRecheckVerified | operationSucceeded/restoreSucceeded | operationalEvidenceComplete | reconciliationRequired | databaseReconciliationRequired | evidenceRepairRequired | operatorInterventionRequired |
|---|---:|---|---|---|---|---|---|---|---|---|
| COMMIT 확정·재확인 성공·증거 완성 | 0 | true | true | true | true | true | false | false | false | false |
| COMMIT 확정·재확인 실패 (dg/rs) | 5 | **true** | true | false | false | false | true | true | true | true |
| COMMIT 확정·재확인 성공·완료 기록 미완성 | 6 | true | true | true | false | false | **true** | **false** | **true** | **true** |
| COMMIT 확정 직후 처리 예외 (dg/rs) | 6 | true | true | false | false | false | true | true | true | true |
| COMMIT 결과 불명확 | 5 | null | null | — | null | false | true | true | true | true |
| 서버 확정 거부 | 1 | false | false | — | false | false | false | false | false | false |

- restore 결과에 `externalRecheckVerified` 추가, restore COMMIT 서버 거부 분기에 `databaseOperationSucceeded:false`·`operationSucceeded:false` 명시, restore OUTCOME_UNKNOWN 분기에 `databaseOperationSucceeded:null` 명시.
- downgrade 결과의 `operationSucceeded` 를 `operationalEvidenceComplete` 로(운영 증거 미완성 rc 6 을 전체 성공으로 보고하지 않음), `reconciliationRequired` 중복 표기를 제거하고 `databaseReconciliationRequired`·`evidenceRepairRequired` 로 파생 근거를 제공.

### 2.4 EXT-R12-06 — 출력 완전성 · 초기 예외 계약

- `writeAllSyncFd(fd, buffer)`: `writeSync(fd, …)` 반복으로 전체 바이트 기록. 파이프 fd 가 `O_NONBLOCK` 이라 버퍼가 차면 `EAGAIN`/`EWOULDBLOCK` — `Atomics.wait` 백오프로 완료까지 재시도.
- `out(obj, code)`: 직렬화 → (이미 출력했으면 `process.exit(exitCode)`) → `writeAllSyncFd(1, bytes)` → 실패 시 `writeAllSyncFd(2, bytes)` + `ROLLBACK_GUARD_RESULT_FALLBACK` 경로에 `writeFileSync` + stderr 마커 `ROLLBACK_GUARD_STDOUT_WRITE_FAILED:<code>:exitCode=<n>:fallback=<path>` → `client.end()` 요청 → `process.exit(exitCode)`. 직렬화 예외(테스트 주입 포함)는 플래그 설정 전에 발생하므로 호출자 catch 가 rc 6 `POST_COMMIT_PROCESSING_FAILED` 로 다시 보고한다(RB-99·RB-101 유지).
- 초기화 try/catch: `ENV_PG_MODULE_UNAVAILABLE` / `ENV_MODULE_LOAD_FAILED` / `ENV_CONTRACT_MISSING` / `DB_CLIENT_INIT_FAILED` / `DB_CONNECT_FAILED`, 각각 `initializationFailed:true`·`initializationStage`·10키 상태 계약(DB 무변경·`NOT_STARTED`·rc 1). 본문 try 에도 `catch` 추가 → `GUARD_UNHANDLED_ERROR`(rc 1·`unexpectedError:true`·10키).

### 2.5 EXT-R12-M04 — 사용 설명

헤더 상단 R13-B 절 신설, 사용부에 `--allow-untrusted` 의 적용 범위(형상 손상 봉투 + 대체 초안 전용, provenance 는 불가) 추가, 종료코드 rc 6 의미 갱신(§1 표 참조). `TOOL_VERSION = "r13b-1"`.

### 2.6 변경 규모

```text
1 file changed (scripts/rollback_guard.mjs: 2,125 → 2,382 줄 · 125,605 → 144,653 B)
r13b-from-r12b.patch 520줄 · 36,896 B · git apply --check OK · 적용 결과 sha256 49eeea79… (원본과 바이트 동일)
새 시험 스크립트: r13b_rb_verify.mjs(RB-107~119) · run_r13b_mutations.py(MUT-R13B-01~16)
```

---

## 3. 시험 결과

### 3.1 EXT-R12-01 (RB-107~109, post 3/3 · pre 3/3 결함 재현)

| ID | 시나리오 | pre `r12b-1` 실측(결함) | post `r13b-1` 실측 |
|---|---|---|---|
| RB-107 | 필수 인터페이스 부재 3종 — ① `decodeCorrectionHistoryRecord` 누락 ② 해독 함수가 문자열(비함수) ③ `classifyCorrectionHistoryRowForRollback` 누락. check·downgrade 각각 실행 | ①·②: 신뢰 검사 생략 → check rc 2 `direct 2/untrusted 0`, downgrade **rc 0 COMMITTED·dbChanged 2**(v3 봉투 2행 그대로 초안화). ③: 분류기 호출 ReferenceError/TypeError — check JSON 없음 rc 1, downgrade rc 1 `DOWNGRADE_FAILED`(계약 보고 없음) | 3종 모두 check·downgrade **rc 1 · `code=ENV_CONTRACT_MISSING` · `initializationFailed:true` · `initializationStage:"module-contract"` · `moduleContract.missingExports/nonFunctionExports` 정확 · `requiredExports` 3 · DB 무변경(봉투 2)·백업·완료기록 미생성 · 10키 상태 계약·`stateContractValid:true`** |
| RB-108 | 해독 함수가 예외를 던지는 모듈 | check untrusted 1(`ENVELOPE_DECODE_FAILED`), downgrade 기본 rc 3 차단이지만 **`--allow-untrusted` rc 0 COMMITTED·dbChanged 1**(대체 초안 승격) | check untrusted 1·`ENVELOPE_DECODE_FAILED`·`issueClass:"provenance"`·`exemptibleWithAllowUntrusted:false` · downgrade 기본/`--allow-untrusted` **둘 다 rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED`**·`hasFallbackDraft:false`·`fallbackDraftWithheld:true`·DB 무변경·백업 미생성 |
| RB-109 | 지원되지 않는 봉투 버전(`__d03CorrectionHistory:4`) | check untrusted 1 `UNSUPPORTED_ENVELOPE_VERSION`, downgrade rc 3 차단·DB 무변경 | 동일 차단 + `issueClass:"shape"`·`exemptibleWithAllowUntrusted:true`·`code:"UNTRUSTED_ENVELOPE_BLOCKED"`(기존 형상 호환 분류 유지) |

### 3.2 EXT-R12-02 (RB-110~113, post 4/4 · pre 4/4 결함 재현)

| ID | 시나리오(모두 대체 초안 보유 + `--allow-untrusted`) | pre `r12b-1` 실측(결함) | post `r13b-1` 실측 |
|---|---|---|---|
| RB-110 | `originCorrectionId=999` ≠ 행 id | **rc 0 COMMITTED·dbChanged 1** — DB 행이 외부 초안 JSON 으로 치환 | **rc 3 · blocked · `UNTRUSTED_PROVENANCE_QUARANTINED`** · `blocking[0]={issue:ORIGIN_ROW_ID_MISMATCH, issueClass:"provenance", hasFallbackDraft:false, fallbackDraftWithheld:true, exemptibleWithAllowUntrusted:false}` · `allowUntrustedRequested:true` · `forcedQuarantineRowIds:[id]` · DB 무변경·백업/완료기록 미생성 |
| RB-111 | `originReceiptNo/originDisclosureId` = D2/R2 (타 공시) | rc 0 COMMITTED·dbChanged 1 | rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED` · `ORIGIN_PROVENANCE_MISMATCH` · provenance · DB 무변경 |
| RB-112 | v3 RESTORE 계보 3종 — 대상 행 부재(선행 대상 삭제) / 타 공시 대상 / target 원천 backfill vs RESTORE disclosure | 3종 모두 rc 0 COMMITTED (1·2·2행) | 3종 모두 rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED` · 각각 `RESTORE_TARGET_MISSING` / `RESTORE_TARGET_FOREIGN_SCOPE` / `RESTORE_SOURCE_ATTRIBUTION_MISMATCH` · DB 무변경 |
| RB-113 | ① 형상 손상(봉인 불일치)만 + 대체 초안 + `--allow-untrusted` ② 혼합(형상 손상 + origin 불일치) + `--allow-untrusted` | ① rc 0(대체 초안 다운그레이드), ② **rc 0 COMMITTED·dbChanged 2**(두 행 모두 대체 초안으로) | ① **rc 0 COMMITTED·dbChanged 1** — 기존 호환 경로 유지(대체 초안 다운그레이드·봉투 0) ② **rc 3 `UNTRUSTED_PROVENANCE_QUARANTINED`**·`forcedQuarantineRowIds:[provenance 행]`·DB 무변경(봉투 2) |

### 3.3 EXT-R12-04 (RB-114, post PASS · pre 결함 재현) — 6경로 교차대조

| 경로 | rc | 실측 요지 (`r13b-1`) |
|---|---:|---|
| downgrade 정상 | 0 | outcome COMMITTED · dbo true · changed true/dbChanged 2 · externalRecheckVerified true · operationSucceeded true · operationalEvidenceComplete true · reconciliationRequired false · dbRecon false · evidenceRepair false · operatorIntervention false |
| restore 정상 | 0 | 동일 + restoreSucceeded/restorationVerified true |
| downgrade 재확인 실패(스냅샷 관측 불일치 mock) | 5 | outcome COMMITTED_RECHECK_FAILED · **dbo true** · changed true/dbChanged 2 · ext false · op false · ev false · rec true · dbRec true · evr true · opr true |
| restore 재확인 실패 | 5 | 위와 **같은 필드 집합**(pre 는 `databaseOperationSucceeded:false` 로 갈렸고 ext 필드 자체가 없음) + restoreSucceeded/restorationVerified false |
| downgrade COMMIT 확정 후 처리 예외(`post-commit-assemble-fail`) | 6 | outcome COMMITTED · code POST_COMMIT_PROCESSING_FAILED · dbo true · changed true/dbChanged 2 · ext false · op false · ev false · rec true · dbRec true · evr true · opr true |
| restore COMMIT 확정 후 처리 예외 | 6 | 위와 같은 필드 집합 · restored 2 · restoreSucceeded/restorationVerified false |

### 3.4 EXT-R12-05 (RB-115, post PASS · pre 결함 재현)

| 분기 | rc | reconciliationRequired | databaseReconciliationRequired | evidenceRepairRequired | operatorInterventionRequired | pre `r12b-1` |
|---|---:|---|---|---|---|---|
| downgrade 외부 재확인 성공 + 완료 기록 보존 실패(`commit-record-fsync-fail`) | 6 | **true** | false | true | true | **`reconciliationRequired:false`(결함 재현)** |
| downgrade COMMIT 확정 후 처리 예외 | 6 | true | true | true | true | 동일(true) |
| restore COMMIT 확정 후 처리 예외 | 6 | true | true | true | true | 동일(true) |
| downgrade COMMIT 응답 유실(ECONNRESET after, mock pg) | 5 | true | true | true | true | 동일 |
| downgrade 외부 재확인 실패 | 5 | true | true | true | true | 동일 |
| downgrade 정상 | 0 | false | false | false | false | 동일 |

### 3.5 EXT-R12-06 (RB-116~118, post 3/3 · pre 3/3 결함 재현)

| ID | 시나리오 | pre `r12b-1` 실측(결함) | post `r13b-1` 실측 |
|---|---|---|---|
| RB-116 | 대량 봉투 **6,000행** check 결과 + **느린 소비자**(256B/3ms 파이프 읽기) | rc 2 · **219,264 B 에서 절단** — `Unterminated string in JSON` 파싱 실패(비동기 stdout + 즉시 `process.exit`) | rc 2 · **644,930 B 전체 도착** · JSON 파싱 성공 · `nonLegacyRows.length=6000`(첫·끝 id 일치) · `summary.directEnvelopeRows=6000` · `stateContractValid:true` |
| RB-117 | stdout=`/dev/full`(ENOSPC) — ① check rc 2 ② rc 6(완료 기록 fsync 실패) downgrade, `ROLLBACK_GUARD_RESULT_FALLBACK` 지정 | ① rc 2·② rc 6 이지만 **fallback 파일 없음·마커 없음**(결과 JSON 유실) | ① rc 2 + fallback 파일에 동일 JSON(`observedEnvelopeCount:1`·`stateContractValid:true`)·stderr 마커 ② rc 6 + fallback JSON(`commitOutcome:"COMMITTED"`·`databaseChanged:true`·`dbChanged:2`·`databaseOperationSucceeded:true`·`operationalEvidenceComplete:false`·`reconciliationRequired:true`·`exitCodeMeaning:"COMMITTED_OPERATIONAL_EVIDENCE_INCOMPLETE"`)·DB 봉투 0 |
| RB-118 | 초기 예외 4종 — 모듈 파일 부재 / pg 모듈 부재 / DB 연결 실패(닫힌 포트) / 실행 중 분류기 예외 | 4종 모두 **stdout JSON 없음**(스택 트레이스만, rc 1) | 4종 모두 rc 1 + 10키 상태 계약 JSON — `ENV_MODULE_LOAD_FAILED`(stage `module-import`) · `ENV_PG_MODULE_UNAVAILABLE`(`pg-module`) · `DB_CONNECT_FAILED`(`db-connect`) · `GUARD_UNHANDLED_ERROR`(`unexpectedError:true`) · 모두 `databaseChanged:false`·`commitOutcome:"NOT_STARTED"`·`stateContractValid:true` |

### 3.6 EXT-R12-M04 (RB-119, post PASS · pre 결함 재현)

- 가드 원문: 새 rc 6 문구 3요소 존재 · 과거 문구(`6 COMMITTED(외부 재확인 성공) 이되 운영 증거(완료 기록) 미완성`) 부재 · `const TOOL_VERSION = "r13b-1";`. pre 는 과거 문구·`r12b-1` 확인.
- 실 응답 3종(check · unknown mode · downgrade `--backup` 누락): `toolVersion:"r13b-1"` · `stateContractValid:true` · 상태 계약 오류 0.

### 3.7 기존 회귀 — RB-01~106 107/107 PASS (`r13b-1`, R12-G v3 통합 트리, 실 PG18.7 55472)

| 시험 | 결과 | 태그 |
|---|---|---|
| `r7c_rb_verify.mjs` (RB-01~16+09b) | **17/17** | `f-r7c-rb-post` |
| `r8c_rb_verify.mjs` (RB-17~34) | **18/18** | `f-r8c-rb-post` |
| `r9c_rb_verify.mjs` (RB-35~55) | **21/21** | `f-r9c-rb-post` |
| `r10c_rb_verify.mjs` (RB-56~73) | **18/18** | `f-r10c-rb-post` |
| `r11b_rb_verify.mjs` (RB-74~87) | **14/14** | `f-rb-r11b-post` |
| `r12b_rb_verify.mjs` (RB-88~106) | **19/19** | `f-rb-r12b-post` |
| **합계** | **107/107** | |

- 모든 Node 시험은 비루프백 egress preload 차단 하 `egressBlocked:0`, PG 는 실행마다 `pg_ctl -m fast stop` rc 0 · `portFree:true` · `postmasterPidExists:false`.

### 3.8 `IS TRUE` CHECK (`results/ext-r7-15-check-truth.json`)

`newAllMatch:true`(10/10) · `oldAllMatch:false`(레거시 `operation=NULL, restoreOf=7` 허용 1건 불일치 유지) · `null7OldAllowed:true`/`null7NewAllowed:false` · `restoreSelfOldAllowed:false`/`restoreSelfNewAllowed:false` · `tablesAfterReset:45` · `leftoverScratchTables:[]` · 실 PG 18.7(55472) · 로그 `logs/check-truth.log`.

### 3.9 신규 변이 — MUT-R13B-01~16 (16/16 KILLED, `results/mutations-r13b/summary.json`)

| 변이 | 내용 | 검출 시험 |
|---|---|---|
| MUT-R13B-01 | EXT-R12-01: 시작 모듈 계약 검사 비활성 | RB-107 |
| MUT-R13B-02 | EXT-R12-01: 필수 목록에서 `decodeCorrectionHistoryRecord` 누락 | RB-107 |
| MUT-R13B-03 | EXT-R12-01: 비함수 export 검사 제거 | RB-107 |
| MUT-R13B-04 | EXT-R12-01: 해독 예외를 null(오류 없음)로 반환 | RB-108 |
| MUT-R13B-05 | EXT-R12-02: provenance 차단 행에 대체 초안 보존 + `--allow-untrusted` 허용 | RB-108·RB-110·RB-111 |
| MUT-R13B-06 | EXT-R12-02: `--allow-untrusted` 있으면 provenance 강제 격리 건너뜀 | RB-108·RB-110·RB-111·RB-112·RB-113 |
| MUT-R13B-07 | EXT-R12-04: restore `databaseOperationSucceeded` = recheckOk | RB-114 |
| MUT-R13B-08 | EXT-R12-04: downgrade `operationSucceeded` = recheckOk | RB-115 |
| MUT-R13B-09 | EXT-R12-05: `applyStateContract` 의 `reconciliationRequired` 통일 제거 | RB-114·RB-115·RB-117 |
| MUT-R13B-10 | EXT-R12-05: downgrade 완료기록 실패 분기 `evidenceRepairRequired=false` | RB-114·RB-115·RB-117 |
| MUT-R13B-11 | EXT-R12-05: 파생 `evidenceRepairRequired` 항상 false | RB-115 |
| MUT-R13B-12 | EXT-R12-06: 비동기 `process.stdout.write` + 즉시 `process.exit` | RB-116·RB-117 |
| MUT-R13B-13 | EXT-R12-06: stdout 실패 fallback 파일 보존 비활성 | RB-117 |
| MUT-R13B-14 | EXT-R12-06: 초기 예외 상태 계약 JSON 제거(재던짐) | RB-118 |
| MUT-R13B-15 | EXT-R12-M04: rc 6 사용 설명을 과거 문구로 되돌림 | RB-119 |
| MUT-R13B-16 | EXT-R12-M04/버전: `TOOL_VERSION` r13b-1 → r12b-1 | RB-119 |

원본 복원: 변이마다 실행 직후 원본 바이트 복원·sha256 재확인, `originalSha256 == finalSha256 == 49eeea79…`, `restoredIdentical:true`, survived `[]`. (선행 변이 MUT-R12B-01~14 는 r12b-1 기준선 라운드 산출물로 재실행하지 않음.)

---

## 4. 한계·투명 고지

1. **가드 단독 라운드**: 제품 코드(`/workspace/dart`)·운영 DB·GitHub·IAAS 무접촉. 제품 소스·게이트 평가기·R12-A/C 항목은 범위 밖입니다.
2. **EXT-R12-01 의 경계 성격**: 시작 계약 검사는 가드 프로세스가 로드한 제품 모듈의 export 3종 존재·함수 여부를 검사합니다. 모듈 파일 자체가 잘못된 버전이지만 세 함수를 모두 제공하는 경우의 의미론적 버전 불일치는 이 계약의 검사 범위 밖이며, 귀속 판정은 실행 시점의 v3 봉투 대조로 fail-closed 처리됩니다.
3. **EXT-R12-02 의 분류 경계**: `rollbackTrustIssue` 가 non-null 을 반환하는 모든 issue(목록 9종 + 목록 밖 신규 issue)를 provenance 강제 격리로 분류했습니다. 제품 분류기(`classifyCorrectionHistoryRowForRollback`)가 직접 반환하는 형상·봉인 손상(`UNSUPPORTED_ENVELOPE_VERSION`·`ENVELOPE_INTEGRITY_MISMATCH` 등)은 `issueClass:"shape"` 로 기존 `--allow-untrusted` 호환 경로를 유지합니다(대체 초안 보유 시에만).
4. **EXT-R12-06 종료 정리 순서**: stdout 전체 기록 완료 후 `client.end()` 는 비동기로 요청만 하고 곧바로 `process.exit(exitCode)` 합니다. 종료 시점에는 열린 트랜잭션이 없고(모든 경로가 COMMIT/ROLLBACK 완료 후 out 호출), 서버는 연결 종료를 관찰합니다. 완료 대기 없는 정상 종료(pg pool 없음)가 아니라 즉시 종료라는 점을 명시합니다.
5. **타입 강제 변환 제거(§13.5 관찰)**: `Boolean()` 대신 엄격 타입 검사를 도입했고 모든 시험 응답에서 `stateContractValid:true` 를 확인했습니다. 잘못된 타입이 실제 페이로드에서 나오지 않으므로 이 강하 분기 자체는 변이 시험으로 독립 검출하지 않았습니다(다층 방어).
6. **rc 계약**: 0=정상(증거 완성) · 1=오류(무변경/확정 롤백/계약 미충족/초기화 실패) · 2=봉투 잔존 관찰 · 3=비신뢰 봉투 차단(원천 귀속 충돌은 `--allow-untrusted` 로도 차단) · 4=신원/상태 불일치 · 5=COMMIT 불명확 또는 재확인 실패 · **6=DB COMMIT 확정·전체 후처리 성공 미입증 — 자동 재실행 금지, 구버전 기동 불허, 별도 상태 대조 필요**. `operationalCutoverReady` 는 모든 결과에서 **false** 입니다.
7. **하네스 조정(투명 고지)**: ① 경로·포트·role 을 이번 라운드 값(`/workspace/.tmp/d03_r13b`, `55472`, `r13b_test`)으로 치환. ② `r8c_rb_verify.mjs` 의 보조 DB 생성용 superuser 클라이언트 접속 정보(`/workspace/.tmp/d03_r13b/run`, `55472`, `OWNER r13b_test`) 치환. ③ `r11b_iso_runner.py` 가 `R12B_EXPECT_TOOL_VERSION` 환경값을 자식에게 전달하도록 1줄 추가(RB-84 완료기록 `toolVersion` 기대값을 `r13b-1` 로 받기 위함 — 12-B 라운드와 동일한 종류의 치환). ④ `build_r12g_tree.sh` 로 R12-G 누적 패치 트리만 빌드(`dart-head`·`dart-r4g` 미빌드). ⑤ 그 외 RB-01~106 시험 스크립트의 assertion 은 수정하지 않았습니다.
8. **미실행 항목**: v2-era 보조 하네스(`r7c_rollback_legacy_verify.mjs` 22검사 · `r5c_h_verify` · `r6c_verify` · `r8c_ht_probe` — HEAD/R4-G 트리 필요)는 이번 라운드 범위(가드 BLOCKER 2·상태계약) 밖으로 실행하지 않았습니다.
9. **시험 전용 주입**: post-commit 예외는 ㉠ 가드 내 `ROLLBACK_GUARD_TEST_FAULT=post-commit-assemble-fail` ㉡ 가드 무수정 preload(`r12b_postcommit_throw_preload.mjs`, `--import`)의 최종 결과 `JSON.stringify` 1회 예외로 재현했습니다. 재확인 실패·재대조는 `pg-module` 대체 mock(`mockpg-r13b`, 실 `pg` 상속)으로 스냅샷 설정 관측값·COMMIT 응답 유실을 주입했습니다. 새 모듈 3종(해독 누락·비함수·예외)과 분류기 예외 모듈은 제품 모듈을 재수출·감싸 생성한 시험용 파일입니다.
10. **자원·정리**: PG 데이터·임시 트리·작업장 삭제 완료. 실행 시점 PG `55472` stop rc 0 · `portFree:true` · `postmaster.pid` 없음. `results/boundary-check.json` 에 경계·입출력 sha 기록.
11. **승인 없음**: 본 패키지는 기술 증거이며 운영 전환·배포·제품 채택 승인이 아닙니다(`approvalIssued:false`, `operationalCutoverReady:false`).

---

## 5. 재현 방법

```bash
BASE=/workspace/.tmp/d03_r13b
mkdir -p $BASE/scripts $BASE/logs $BASE/results $BASE/pgsetup $BASE/run
cp -a <패키지>/scripts/. $BASE/scripts/
python3 $BASE/scripts/setup_pg.py                  # PGDG 18.7 .deb SHA256 대조 + 무루트 전개
bash    $BASE/scripts/build_r12g_tree.sh           # dart-r12g(R12-G v3 통합 트리) 빌드 + dart 링크
python3 $BASE/scripts/r11b_iso_pg.py init          # 127.0.0.1:55472 · r13b_test · 45테이블

G=$BASE/scripts/rollback_guard.mjs
B=$BASE/scripts/rollback_guard_r12b-1-baseline.mjs
# 신규 표적(pre r12b-1 · post r13b-1)
R10C_GUARD=$B R10C_PHASE=pre  python3 $BASE/scripts/r11b_iso_runner.py script --tag rb-r13b-pre  --file r13b_rb_verify.mjs
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag rb-r13b-post --file r13b_rb_verify.mjs
# 기존 회귀(RB-01~106, R12-G v3 통합 트리)
export R12B_EXPECT_TOOL_VERSION=r13b-1
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-rb-r12b-post --file r12b_rb_verify.mjs
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-rb-r11b-post --file r11b_rb_verify.mjs
R7C_GUARD=$G R7C_PHASE=post R8C_PHASE=post R9C_GUARD=$G R9C_PHASE=post R10C_GUARD=$G R10C_PHASE=post \
  python3 $BASE/scripts/r11b_iso_runner.py script --tag f-r7c-rb-post --file r7c_rb_verify.mjs
R7C_GUARD=$G R7C_PHASE=post R8C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-r8c-rb-post --file r8c_rb_verify.mjs
R7C_GUARD=$G R9C_GUARD=$G R9C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-r9c-rb-post --file r9c_rb_verify.mjs
R10C_GUARD=$G R10C_PHASE=post python3 $BASE/scripts/r11b_iso_runner.py script --tag f-r10c-rb-post --file r10c_rb_verify.mjs
python3 $BASE/scripts/r10c_check_truth.py
# 신규 변이(배치 2회로 나눠 실행)
python3 $BASE/scripts/run_r13b_mutations.py MUT-R13B-01,MUT-R13B-02,MUT-R13B-03,MUT-R13B-04,MUT-R13B-05,MUT-R13B-06,MUT-R13B-07,MUT-R13B-08
python3 $BASE/scripts/run_r13b_mutations.py MUT-R13B-09,MUT-R13B-10,MUT-R13B-11,MUT-R13B-12,MUT-R13B-13,MUT-R13B-14,MUT-R13B-15,MUT-R13B-16
```

운영 적용: `scripts/rollback_guard.mjs` 를 `r13b-1`(sha256 `49eeea79…`)로 교체. 가드는 저장소 추적 파일이 아니므로 제품 누적 패치와 별도 전환 단위로 관리합니다. **rc 6 은 성공(0)이 아니며** "DB COMMIT 은 확정됐으나 전체 후처리 성공 미입증 — 자동 재실행 금지, 재대조·증거 복구 후 기동"으로 소비해야 합니다.

---

## 6. 산출물 무결성

`SHA256SUMS.txt` — 자기 제외 비순환, 전 파일 `sha256sum -c` OK. 핵심 파일:

| 파일 | sha256 |
|---|---|
| `scripts/rollback_guard.mjs` (r13b-1) | `49eeea792a2d0e5aa8f7b50038c3ab3ff5d845adf1ffdb9787cafcb4cb031185` |
| `scripts/rollback_guard_r12b-1-baseline.mjs` (r12b-1) | `be0c70f35abe55d985c4fc94c400b29b3a7acebae7b2fdaec4aeab34a45ced78` |
| `r13b-from-r12b.patch` | `5024e0b876a31fc887a6aa8441534512eb0d83436ff7aa5a051a6b1dedc433a0` |
| `scripts/r13b_rb_verify.mjs` | `919d002dd7d658bc3e9bff6708f7b6583c8dc9d68712148b1214cce5779e79bd` |
| `scripts/run_r13b_mutations.py` | `dbfd4ccc1bfccd804a00e7baa08c7837b0503dab6be1077608a8c0df62ee2d60` |

디렉터리 구성:

```text
downloads/d03-p2r13-b-guard-blockers-20261231/
  00-R13B-REPORT.md
  r13b-from-r12b.patch
  scripts/  (rollback_guard.mjs r13b-1 · rollback_guard_r12b-1-baseline.mjs · r13b_rb_verify.mjs ·
             run_r13b_mutations.py · r12b/r11b/r10c/r9c/r8c/r7c_rb_verify.mjs · r12b_postcommit_throw_preload.mjs ·
             r10c_check_truth.py · r11b_iso_pg.py · r11b_iso_runner.py · setup_pg.py · build_r12g_tree.sh ·
             r1g_egress_guard.mjs · r7c_rollback_legacy_verify.mjs · r5c_h_verify.mjs · r6c_verify.mjs · r8c_ht_probe.mjs · serve_tree.mjs)
  results/  (rb-r13b-post/ · rb-r13b-pre/ · f-rb-r12b-post/ · f-rb-r11b-post/ · f-r7c-rb-post/ · f-r8c-rb-post/ ·
             f-r9c-rb-post/ · f-r10c-rb-post/ · ext-r7-15-check-truth.json · mutations-r13b/ · mut-MUT-R13B-01..16/ ·
             boundary-check.json)
  logs/     (check-truth.log · setup_pg.out · pg-setup-report.json · build-dart-r12g.log · initdb.log · resource-samples.jsonl)
  SHA256SUMS.txt
```
