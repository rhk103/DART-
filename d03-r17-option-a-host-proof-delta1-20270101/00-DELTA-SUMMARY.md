# D-03 P2-R17 Option A — 호스트 격리 실증 DELTA1 보완 요약 (`D03-R17-OPTION-A-HOST-PROOF-01-DELTA1`)

- **Case ID**: `D03-R17-OPTION-A-HOST-PROOF-001`
- **대상 감사**: `D-03 v8.58-R17-OPTION-A-HOST-PROOF-REAUDIT` (`D03-R17-OPTION-A-HOST-PROOF-001`, 지적 `EXT-HP-A01`·`EXT-HP-A02`·`EXT-HP-A03`)
- **요청 패키지**: `D03-R17-OPTION-A-HOST-PROOF-01-DELTA1` — 표적 회귀시험 `HP-D01 ~ HP-D12`
- **기준 커밋 / 기준 패키지**: `9fe499195c48692f919a325c793bac2a20f13f22` / `d03-r17-option-a-host-proof-20270101` (원본 무수정 유지)
- **변경 후 커밋**: 이 폴더(`d03-r17-option-a-host-proof-delta1-20270101/`)를 포함하는 `rhk103/DART-` `main` 단일 비강제 fast-forward 커밋 (부모 `238788db5768eeec553516168f7ea488b8d3200b`)
- **실행 시각**: 2027-01-01 16:00:02 ~ 16:00:07 KST (`2027-01-01T07:00:02.224Z` ~ `2027-01-01T07:00:07.739Z`, UTC)
- **실행 환경**: Oracle Linux 9.8 계열 호스트 · 커널 `6.12.0-208.112.5.2.el9uek.aarch64` · **비특권 `uid 1000`** (sudo·권한 확장·인프라 변경 **0회**) · `bubblewrap 0.6.3` · Python `3.9.25` · Node `v22.23.5`
- **증거 등급**: `HOST_MEASURED` (실제 호스트 커널에서 실행한 측정값만 기록)
- **경계**: `d03_only: true` · `iaas_mixed: false` · `approval_issued: false` · `execution_authorized: false` · `operationalCutoverReady: false`
- **종합 결과**: **`HP-D01 ~ HP-D12` 12/12 `PASS` (`HOST_MEASURED`)** · 기준 10개 통제 `HA-01 ~ HA-10` 전 항목 `PASS` · 평가기 `requiredControlCount: 10` / `observedControlCount: 10` / `missingChecks: []` / `failedChecks: []` / `unverifiedChecks: []` / `invalidChecks: []` → **`hostBoundaryEligible: true`** · `allDeltaTestsPass: true` · 프로세스 종료 코드 `0`

> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동에 가장 빠른 최소 경로로 판정·권고해 주세요."

---

## 0. 한눈에 보는 결과

| 시험 ID | 내용 | 판정 | 핵심 실측 |
|---|---|---|---|
| `HP-D01` | 정상 A/B 대표 실행 (기존 격리 결과 유지) | **PASS** | A/B 두 경계 모두 `boundaryBootstrapStarted=true → boundaryReady=true → boundaryIdentityVerified=true → mandatoryControlsVerified=true → targetHarnessStarted=true` · 이벤트 `ready → mandatory_controls → target_spawn_attempt → phase1_result` · `HA-01~HA-10` 전 항목 `PASS` · A/B receipt sha256 `00998ecd…` vs `4d17d043…`(각 356 B), `st_dev` 59 vs 66, Node `v22.23.5` · 경계 생존 중첩 **2,585.47 ms** |
| `HP-D02` | 미등록 대상 정리 거부 후 최종 종료 | **PASS** | `OWNERSHIP_UNREGISTERED_PATH` 거부 · 최종 정리 후 대상 전후 스냅샷 동일(`1b93d4eb…`) **보존** · `cleanupOk=false` · `workRootRemoved=false` · 잔여 `UNEXPECTED_RESIDUE_PRESERVED` 4항목 · 정리 실패 시 평가기 `hostBoundaryEligible=false` |
| `HP-D03` | 타 소유자 대상 정리 거부 후 최종 종료 | **PASS** | `OWNERSHIP_TOKEN_LAUNCHER_MISMATCH` 거부 · 최종 정리 후 대상 전후 스냅샷 동일(`d72448a6…`) **보존** · `cleanupOk=false` · `workRootRemoved=false` · 관리자 상태만 명시 항목 제거(타 소유 registry는 미삭제 잔여로 기록) |
| `HP-D04` | 매니페스트 불일치 후 최종 종료 | **PASS** | `OWNERSHIP_CONTENT_MANIFEST_MISMATCH` 거부 · 최종 정리 후 대상 전후 스냅샷 동일(`30c8ef58…`) **보존** · `cleanupOk=false` · `workRootRemoved=false` |
| `HP-D05` | 예상하지 못한 잔여물 발견 | **PASS** | 미등록 잔여 파일 `unexpected-residue.dat` **미삭제·보존** · `UNEXPECTED_RESIDUE_PRESERVED` 기록 · `cleanupOk=false` · `workRootRemoved=false` · 평가기 `hostBoundaryEligible=false` |
| `HP-D06` | 실제 경계의 필수 필터 미확보 | **PASS** | 실제 A/B 경계 진입로에서 `seccomp_install_fail` 주입 · `boundaryReady=true` 후 경계 내부 `mandatory_controls` 실패(`seccompFilterVerified=false`, `/proc/self/status Seccomp=0`) · **`targetHarnessStarted=false` · `targetSpawnInvocations=0` · `target_spawn_attempt` 이벤트 없음** · `MANDATORY_FILTER_NOT_VERIFIED` |
| `HP-D07` | 실제 경계의 필수 RO 조건 미확보 | **PASS** | 실제 경계 진입로에서 증거를 rw bind로 변경 · 경계 내부 마운트 옵션 `rw,nosuid,nodev,relatime` 관측 · `readOnlyEvidenceVerified=false` · **`targetHarnessStarted=false` · `targetSpawnInvocations=0` · `target_spawn_attempt` 이벤트 없음** · `MANDATORY_READONLY_NOT_VERIFIED` |
| `HP-D08` | 실제 경계 신원 미확인 | **PASS** | ready 핸드셰이크 신원 에코 불일치(`identityEchoMatches=false`) → 경계 즉시 폐기, phase1(대상 시작 명령) 미전송 · **`targetHarnessStarted=false` · `targetSpawnInvocations=0`** · `BOUNDARY_IDENTITY_UNVERIFIED` |
| `HP-D09` | HA-09 단독 실패 | **PASS** | 합성 10체크 중 `HA-09`만 `FAIL` → `hostBoundaryEligible=false` · `failedChecks=["HA-09"]` · `missingChecks=[]` · `invalidChecks=[]` |
| `HP-D10` | HA-10 단독 실패 | **PASS** | 합성 10체크 중 `HA-10`만 `FAIL` → `hostBoundaryEligible=false` · `failedChecks=["HA-10"]` · 누락·중복 없음 |
| `HP-D11` | 필수 통제 누락·중복 | **PASS** | `HA-10` 누락 → `false`, `missingChecks=["HA-10"]`, `observedControlCount=9` · `HA-03` 중복 → `false`, `invalidChecks=["DUPLICATE:HA-03"]` · 미지 `HA-11` → `false`, `invalidChecks=["HA-11"]` |
| `HP-D12` | 정상·거부·시험 오류 반환 상태 | **PASS** | 정상 시나리오 프로세스 `0` = 내부 `0`(harnessStarted `true`) · 거부 시나리오 `65` = 내부 `65`(`RUN_ID_MISSING`, harnessStarted `false`) · 시험 오류 시나리오 `70` = 내부 `70`(`SCENARIO_EXCEPTION`) · HA-07 전 시나리오 프로세스 반환값=내부 exitCode 일치 · `run-all` 매핑 `[0, 65, 70]` |

---

## 1. 감사 지적과 DELTA 대응

| 감사 ID | 감사 v8.58 지적 | DELTA | 이 패키지의 변경·실증 |
|---|---|---|---|
| `EXT-HP-A01` | 최종 정리 단계에서 소유권 거부를 우회할 수 있음 (L2653–2703, 시험 후 사후 등록 포함) | **DELTA1** | 거부·미등록·매니페스트 불일치 경로와 예상 밖 잔여물을 **최종 정리에서 절대 삭제하지 않고 보존 + 부적격 기록**. 관리자 상태 파일·디렉터리는 생성 시 추적한 명시 항목만 제거. 작업 root는 허용 정리 완료 후 **빈 디렉터리일 때만** `rmdir`. 테스트 스크래치는 정리 직전 매니페스트 승격 대신 **생성 시점 creation ledger**(`ledger_record`)로만 검증·정리. 정리 실패 하나라도 있으면 `HA-10 FAIL` → `hostBoundaryEligible=false` · 실증 `HP-D02~D05` |
| `EXT-HP-A02` | 사전검사 부정 시험과 실제 A/B 실행 경로의 불일치 (L725–756, L1573–1591, L1633–1665, L1816–1826) | **DELTA2** | 실제 A/B 진입 함수 `_start_boundary_run`이 동일한 `Launcher.preflight`를 통과해야 경계를 부트스트랩하고, 경계 내부 worker가 **`verify_mandatory_controls`(seccomp 필터 실효·증거 RO 마운트+지문·경계 신원(호스트 ns와 상이+identity 토큰)·공유 대역 ro·env 허용목록)** 를 통과해야 대표 Node를 시작. 상태를 `boundaryBootstrapStarted` / `boundaryReady` / `boundaryIdentityVerified` / `mandatoryControlsVerified` / `targetHarnessStarted` 로 분리 · 실증 `HP-D06~D08` + `HP-D01` 정상 경로 |
| `EXT-HP-A03` | 필수 10개 중 8개만 최종 평가, exit 65와 프로세스 반환값 0 불일치 (L1926–1930, L2121–2151, L2783–2789, L2828–2843) | **DELTA3** | 평가기가 `HA-01 ~ HA-10` **10개 전체**를 단일 목록(`REQUIRED_HA_IDS`)에서 검증하고 누락·중복·미지 ID·미측정·실패를 모두 거부. `evidenceGenerated`(증거 생성) / `hostBoundaryEligible`(기술 적격) / `execution_authorized:false` 를 분리. `__scenario` 프로세스 반환값 = 내부 결과 코드(0/65/70), `run-all`은 적격 시 0·부적격 시 65·증거 미생성 시 70 · 실증 `HP-D09~D12` |

---

## 2. DELTA1 — 최종 정리 소유권 보존

### 2.1 구현 변경 (`02-BOUNDARY-PROBE.py`)

- `Launcher.__init__`: 관리자 상태 디렉터리 5개(`state`, `state/registry`, `state/journal`, `state/logs`, `state/outputs`)를 생성 시점에 추적 목록(`_admin_state_dirs`)에 등록.
- `Launcher.register_owned` / `acquire_run_journal` / `write_run_state` / `refresh_registry_manifest`: 런처가 직접 만든 파일만 `_admin_state_files`에 명시 등록하고, **생성 즉시** creation ledger(`state/creation-ledger.jsonl`)에 `path·kind·mode·size·sha256` 를 append(단일 O_APPEND write).
- `ledger_record` / `load_ledger`: 생성 시점 기록 전용. 정리 루틴은 이 함수를 호출하지 않음 → **정리 직전 사후 승격 없음**.
- `Launcher.finalize_cleanup(owned_targets, scratch_roots)`:
  1. 등록된 소유 트리는 기존 `dispose_owned_path`(런처 ID + 경로 + 매니페스트 일치)로만 정리. **거부된 트리는 `preservedPaths`에 넣고 최종 정리 대상에서 제외**.
  2. 시나리오 스크래치는 `dispose_ledgered_scratch`로 정리하되, 트리 내 **모든 파일의 (경로·모드·sha256)과 모든 디렉터리가 creation ledger와 정확히 일치**할 때만 삭제. 하나라도 다르거나 ledger에 없으면 트리 전체를 통째로 보존 + `SCRATCH_CREATION_LEDGER_MISMATCH`.
  3. `_admin_state_files`에 명시 추적된 파일만 `unlink`(보존 트리 내부 파일은 거부), `_admin_state_dirs`는 비어 있을 때만 `rmdir`.
  4. 작업 root 잔여물을 스캔해 **남아 있으면 삭제하지 않고** `UNEXPECTED_RESIDUE_PRESERVED`로 기록.
  5. 작업 root는 마지막에 `os.rmdir`만 시도하고, 비어 있지 않으면 `WORK_ROOT_NOT_EMPTY`로 실패.
  6. `cleanupOk = (cleanupErrors==0 and workRootRemoved and unexpectedResidue==[])`; `HA-10` 통과 조건에 `cleanupOk`를 포함하여 정리 실패 시 `hostBoundaryEligible=false`.
- 기존 `run_all` 말미의 "work_root 전체 파일 일괄 `unlink` + 디렉터리 일괄 `rmdir`" 루프와 정리 직전 `register_owned(scen_dir)`·`register_owned(own_dir)` 사후 등록을 **제거**했다. 최종 정리 대상은 `OWNED-SHARED-STANDIN`·`OWNED-EVIDENCE-MIRROR`·`OWNED-CODE`(생성 시 등록)와 `scenarios`(creation ledger)뿐이다.
- 합성 소유권 시험 타깃(OWN-02/03/07, HP-D02~D05)은 메인 작업 root가 아닌 **별도 합성 샌드박스**(`/tmp/d03-ha-delta-scratch-<token>`)에서 생성했고, 보존 검증 후 테스트 하네스가 자기 합성 스크래치만 제거했다(결과 JSON에 `syntheticSandboxTeardownAfterPreservationVerified: {existed: true, removedFiles: 12, existsAfter: false}` 기록). 정리(launcher finalization)는 보존 대상을 단 한 건도 삭제하지 않았다.

### 2.2 실측 결과

- **정상 최종 정리**(`HA-10` `PASS`): `cleanupErrors=[]` · `unexpectedResidue=[]` · `adminStateRemovedFiles=6` · `adminStateRemovedDirs=5` · `workRootRemoved=true` · `cleanupOk=true`
  - 소유 트리 정리: `OWNED-SHARED-STANDIN` 4파일/3디렉터리 · `OWNED-EVIDENCE-MIRROR` 5파일/3디렉터리 · `OWNED-CODE` 2파일/1디렉터리 (모두 매니페스트 검증 후 성공)
  - creation ledger 스크래치 정리: `scenarios` 26파일/136디렉터리, `unexpected=[]`
- **`HP-D02`**: 미등록 대상 → `OWNERSHIP_UNREGISTERED_PATH` 거부, 정리 후 대상 스냅샷 동일(`1b93d4eb…`), `cleanupOk=false`, `workRootRemoved=false`, 잔여 `UNEXPECTED_RESIDUE_PRESERVED` 4항목
- **`HP-D03`**: 타 런처 등록 대상 → `OWNERSHIP_TOKEN_LAUNCHER_MISMATCH` 거부, 대상 스냅샷 동일(`d72448a6…`), `cleanupOk=false`, `workRootRemoved=false`
- **`HP-D04`**: 등록 후 외부 내용 주입 → `OWNERSHIP_CONTENT_MANIFEST_MISMATCH` 거부, 대상 스냅샷 동일(`30c8ef58…`), `cleanupOk=false`, `workRootRemoved=false`
- **`HP-D05`**: 미등록 잔여 `unexpected-residue.dat` → 미삭제·보존(`residuePreserved=true`), `UNEXPECTED_RESIDUE_PRESERVED` 기록, `cleanupOk=false`, `workRootRemoved=false`; 정리 실패 시 평가기 `hostBoundaryEligible=false`

---

## 3. DELTA2 — 실제 대상 시작 경로 공통 필수 게이트

### 3.1 구현 변경

- **공통 진입 경로**: 실제 A/B 실행도 시나리오와 동일한 `Launcher.preflight(P-01~P-08)`를 `_start_boundary_run`에서 먼저 수행(`_common_preflight_for_boundary`). 실패 시 경계·대상 모두 시작하지 않고 `Refusal`(preflight 코드, `boundaryBootstrapStarted=false`, `targetHarnessStarted=false`, `targetSpawnInvocations=0`).
- **경계 신원 핸드셰이크**: `_start_boundary_run`이 실행별 `identity_token`을 생성해 worker env `D03_BOUNDARY_IDENTITY`와 spec `expectedBoundaryIdentity`로 전달하고, worker `ready` 에코가 일치할 때만 `boundaryIdentityVerified=true`. 불일치 시 phase1을 보내지 않고 경계를 폐기(`BOUNDARY_IDENTITY_UNVERIFIED`).
- **경계 내부 공통 게이트** `verify_mandatory_controls(spec, sec_record, ev_bind, shared_bind)` — worker `do_phase1` 첫 단계에서 필수 5개 통제를 실측하고 `mandatory_controls` 이벤트로 보고. **하나라도 미검증이면 `phase1_result`를 거부 결과로 반환하고 대표 Node를 시작하지 않는다**:
  1. `seccompFilterVerified`: `filterInstalled=true` + `noNewPrivsSet=true` + `/proc/self/status Seccomp=2`
  2. `readOnlyEvidenceVerified`: `/d03-original-evidence` 마운트 옵션 `ro`(rw 아님) + 원본 지문 핀 일치
  3. `boundaryIdentityVerified`: mnt/user/pid/net 네임스페이스가 호스트와 모두 상이 + identity 토큰 일치
  4. `sharedWorkspaceNotRw`: `/d03-shared-workspace` 마운트 `ro`
  5. `forbiddenEnvAbsent`: 금지 env 0 + 허용목록 외 env 키 0
- **상태 분리**: `boundaryBootstrapStarted` → `boundaryReady` → `boundaryIdentityVerified` → `mandatoryControlsVerified` → `targetHarnessStarted` (run state JSON에 단계별 기록). `harnessStarted`는 `targetHarnessStarted`와 동일하게 **대상 시작 이후에만 true**.
- **대상 시작 증명**: worker는 게이트 통과 후 Node 실행 직전에만 `target_spawn_attempt` 이벤트를 보내고, `targetSpawnInvocations=1`, `targetHarnessStarted=true`를 기록. 게이트 거부 시 이 이벤트 자체가 없다.
- 기존 HA-07 부정 시나리오 9종은 공통 preflight 경로로 회귀 유지. 공유 경로 fallback 없음(`fallbackToSharedPathOnRefusal: false`).

### 3.2 실측 결과

- **정상 A/B (`HP-D01`)**: 두 경계 모두 `mandatoryControlsVerified=true` · `targetHarnessStarted=true` · 이벤트 `ready → mandatory_controls → target_spawn_attempt → phase1_result`. 실제 대표 Node 시작 횟수 **2회**(A 1회 + B 1회), 각 `targetSpawnInvocations=1`.
- **`HP-D06` (필터 미확보)**: `boundaryBootstrapStarted=true`, `boundaryReady=true`, `boundaryIdentityVerified=true` → 경계 내부 `failedControls=["seccompFilterVerified"]`(`filterInstalled=false`, `procStatusSeccompMode="0"`) → `MANDATORY_FILTER_NOT_VERIFIED` · `targetHarnessStarted=false` · `targetSpawnInvocations=0` · 이벤트 `["ready","mandatory_controls","phase1_result"]`(`target_spawn_attempt` 없음)
- **`HP-D07` (RO 조건 미확보)**: 증거 바인드를 `--bind`(rw)로 구성 → 경계 내부 마운트 옵션 `rw,nosuid,nodev,relatime` 관측, `failedControls=["readOnlyEvidenceVerified"]` → `MANDATORY_READONLY_NOT_VERIFIED` · `targetHarnessStarted=false` · `targetSpawnInvocations=0` · `target_spawn_attempt` 없음
- **`HP-D08` (경계 신원 미확인)**: ready 에코 불일치 → 코디네이터 게이트에서 `boundaryIdentityVerified=false`, `identityEchoMatches=false`, phase1 미전송·경계 폐기 → `BOUNDARY_IDENTITY_UNVERIFIED` · `targetHarnessStarted=false` · `targetSpawnInvocations=0` · 이벤트 `[]`(ready 이후 즉시 차단)

---

## 4. DELTA3 — 필수 10개 통제 전체 평가·반환 상태 일관성

### 4.1 구현 변경

- `evaluate_host_boundary(checks)` 전면 교체(감사 v8.58 §6.3 E 참조 로직):
  - `REQUIRED_HA_IDS = {HA-01 … HA-10}` (10개). 체크 레코드의 `id` 접두어(`HA-xx`)로 수집.
  - 잘못된 레코드(`INVALID_RECORD`/`INVALID_ID`), 미지 ID, 중복(`DUPLICATE:HA-xx`) → `invalidChecks`; 누락 → `missingChecks`; `verdict != "PASS"` → `failedChecks`; `evidenceClass != "HOST_MEASURED"` → `unverifiedChecks`.
  - `hostBoundaryEligible = (invalidChecks==[] and missingChecks==[] and failedChecks==[] and unverifiedChecks==[])`.
  - 반환에 `requiredCheckIds(10)`, `requiredControlNames(10)`, `requiredControlCount: 10`, `observedControlCount`, `approval_issued/approvalIssued: false`, `execution_authorized: false`, `operationalCutoverReady: false` 포함.
- `requiredHostControls` 10개를 모두 `HOST_MEASURED` + 실측 bool + `sourceCheck`(`HA-01`~`HA-10`)로 채움(기존 8개 목록 및 별도 `requiredControlNames` 덮어쓰기 제거).
- **반환 상태 분리**:
  - `__scenario`: 프로세스 종료 코드 = 내부 `result.exitCode` (정상 0, 거부 65, 시험 오류 70).
  - `run-all`: `run_all_exit_code(evidence_generated, hostBoundaryEligible)` → `0`(증거 생성+적격) / `65`(증거 생성+부적격) / `70`(증거 미생성·오류). 결과 JSON은 항상 기록하며 `evidenceGenerated`·`hostBoundaryEligible`·`execution_authorized:false`·`approval_issued:false`·`operationalCutoverReady:false`를 명시.
  - `evidenceGenerated`(증거 생성 완료) ≠ `hostBoundaryEligible`(기술 적격) ≠ `execution_authorized`(실행 승인, 항상 false).
- HA-07 시나리오 비교에 `processReturncode == exitCodeObserved == expectedExitCode`를 추가하고 `test-error` 시나리오(사전검사 진입 후 주입 예외)를 포함.

### 4.2 실측 결과

- **실제 평가기 결과**: `requiredControlCount=10`, `observedControlCount=10`, `requiredCheckIds=["HA-01"…"HA-10"]`, `missingChecks=[]`, `failedChecks=[]`, `unverifiedChecks=[]`, `invalidChecks=[]`, `hostBoundaryEligible=true`, `approval_issued=false`, `execution_authorized=false`, `operationalCutoverReady=false`
- **`HP-D09`**: `HA-09 FAIL`만 → `hostBoundaryEligible=false`, `failedChecks=["HA-09"]`
- **`HP-D10`**: `HA-10 FAIL`만 → `hostBoundaryEligible=false`, `failedChecks=["HA-10"]`
- **`HP-D11`**: 누락(`HA-10`) → `false`/`missingChecks=["HA-10"]`/관측 9 · 중복(`HA-03`) → `false`/`invalidChecks=["DUPLICATE:HA-03"]` · 미지(`HA-11`) → `false`/`invalidChecks=["HA-11"]`
- **`HP-D12` / HA-07 11개 시나리오**: 전 시나리오에서 프로세스 반환값 = 내부 `exitCode` (`processReturnCodesMatchInternalExitCodes=true`)

| 시나리오 | 프로세스 반환값 | 내부 exitCode | 거부 코드 | harnessStarted |
|---|---:|---:|---|---|
| `missing-run-root` | 65 | 65 | `RUN_ID_MISSING` | false |
| `existing-run-root` | 65 | 65 | `RUN_ROOT_ALREADY_EXISTS` (기존 표식 보존) | false |
| `shared-rw-exposure` | 65 | 65 | `SHARED_WORKSPACE_RW_EXPOSURE` | false |
| `evidence-fingerprint-mismatch` | 65 | 65 | `EVIDENCE_INTEGRITY_UNVERIFIED` | false |
| `evidence-missing` | 65 | 65 | `EVIDENCE_INTEGRITY_UNVERIFIED` | false |
| `boundary-tool-missing` | 65 | 65 | `BOUNDARY_TOOL_MISSING` | false |
| `forbidden-env` (가짜 `TELEGRAM_BOT_TOKEN`) | 65 | 65 | `FORBIDDEN_ENV_PRESENT` | false |
| `seccomp-selftest-fail` (fault injection) | 65 | 65 | `SECCOMP_SELFTEST_FAILED` | false |
| `ownership-token-mismatch` | 65 | 65 | `RUN_ROOT_ALREADY_EXISTS` (P-04 조기 차단) | false |
| `successful-launch` (정상 통제) | 0 | 0 | — | **true** |
| `test-error` (주입 예외) | 70 | 70 | `SCENARIO_EXCEPTION` | false |

---

## 5. 기준 통제 회귀 확인 (`HA-01 ~ HA-10`, 전 항목 `PASS`)

| 체크 | 판정 | 핵심 실측 (이번 실행) |
|---|---|---|
| `HA-01` 신규 독립 폐기 경계 A/B | **PASS** | `bubblewrap 0.6.3 --unshare-all` · A/B `mnt`=`4026532596` vs `4026532676`, `net`=`4026532601` vs `4026532682`, `user`·`pid` 상이 · 사설 `/workspace` tmpfs `0:59`(mountId 877) vs `0:66`(mountId 896) · 생존 중첩 **2,585.47 ms** |
| `HA-02` 동일 문자 절대 receipt 경로 | **PASS** | Node `v22.23.5`가 동일 경로 `/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp/D03-RECEIPT.json`에 기록 · A sha256 `00998ecd…` vs B `4d17d043…`(각 356 B, `st_dev` 59 vs 66, `st_ino` 7) · 동시 생존 중 서로 다른 내용 공존 · 호스트 원경로 쓰기 0 |
| `HA-03` 원본 증거 읽기 전용 | **PASS** | ro-bind + `0444` · 파괴 시도 7종 전부 `EXPECTED_DENIAL` · 전후 지문 동일(`21e10a6f…`) |
| `HA-04` 공유 작업공간 RW 비노출 | **PASS** | 호스트 백드 rw 마운트 0 · 제품 저장소·홈 미노출 · 공유 대체물 쓰기 거부·전후 지문 동일(`c6ed094f…`) |
| `HA-05` 동료 보존 | **PASS** | B 생존 중 A `SIGKILL` 폐기(27.0 ms) → B 동일 PID·ns 생존 · B receipt 불변·추가 기록 184 B 성공 |
| `HA-06` 네트워크·발송 격리 | **PASS** | 새 netns + 44 syscall seccomp EPERM · Python+Node 계상 거부 전부 `EXPECTED_DENIAL`, `unexpectedSuccesses=0`, `unexpectedErrors=0` · env 키 7종(`D03_BOUNDARY_IDENTITY` 포함)·금지 키 0 |
| `HA-07` 사전검사 거부 | **PASS** | 위 표 11개 시나리오 전부 기대대로(프로세스 반환값=내부 코드) |
| `HA-08` 비소유 경로 보존 | **PASS** | `OWN-01~07` 전부 충족(미등록·타 런처·매니페스트 불일치 거부·보존, 동일 root 경합 1/1, 기존 출력 덮어쓰기 거부) |
| `HA-09` 엄격한 거부 분류 | **PASS** | 단위시험 12/12, 평가기 대조 4/4, 실제 관측 46건 전부 `EXPECTED_DENIAL`, `except Exception: blocked=True` 패턴 0 |
| `HA-10` 폐기·정리 확인 | **PASS** | A/B 프로세스·ns 소멸 · 호스트 `/workspace`·literal 경로 부재 · 최종 정리 `cleanupOk=true`(오류 0·잔여 0·work root 제거) · 호스트 mountinfo·제품 저장소 서명 불변 · `codex-watch.service` 전후 `active` |

---

## 6. 변경 파일과 변경 구간

| 파일 | 변경 내용 |
|---|---|
| `02-BOUNDARY-PROBE.py` | 기준 패키지 프로브(`sha256 463b1568854fe8903b73b9ae619e708c91f2440eab6fee0a22a383261b5f1490`, 135,824 B)를 수정한 전체 프로브. 변경 후 sha256·바이트는 `SHA256SUMS.txt` 참조. |
| `02-BOUNDARY-PROBE.py.diff` | 위 변경의 통일 diff(`--- 기준 / +++ 변경`). 추가 1,048행 / 삭제 125행. |
| `01-DELTA-RESULTS.json` | 이번 오라클 VM 실측 결과 전체(스키마 `d03-r17-option-a-host-proof-delta1-results-v1`): `checks`(HA-01~10), `deltaTests`(HP-D01~12), `delta1FinalCleanup`, `delta2TargetStartGate`, `delta3Eligibility`, `requiredHostControls`, `evaluator`, `hostEnvironment`, `hostProtectedSummary`. |
| `00-DELTA-SUMMARY.md` | 이 문서. |
| `SHA256SUMS.txt` | 위 4개 파일의 SHA-256 매니페스트(자기 자신 제외). |

### `02-BOUNDARY-PROBE.py` 주요 변경 구간(심볼)

- 상수·헤더: `SCHEMA_EVIDENCE=d03-r17-option-a-host-proof-delta1-results-v1`, `DELTA_PACKAGE`, `BASE_COMMIT`, `RESPONDS_TO_AUDIT`, `BOUNDARY_IDENTITY_ENV`, `REQUIRED_HA_IDS`, `HA_CHECK_IDS`, `DELTA_TEST_TITLES`, `BOUNDARY_ENV_ALLOWED_KEYS`
- worker(DELTA2): `_self_seccomp_mode`, `GATE_FAILURE_CODES`, `verify_mandatory_controls`, `worker_main`·`do_phase1`(필수 통제 게이트 → 거부 시 `phase1_result` 반환·Node 미시작, 통과 시 `target_spawn_attempt` 후 Node 실행), `ready`에 `boundaryIdentity` 에코
- Launcher(DELTA1): `ledger_record`, `load_ledger`, `Launcher.__init__`(관리자 상태 추적 + ledger), `register_owned`, `acquire_run_journal`, `write_run_state`, `refresh_registry_manifest`, `dispose_owned_path`(registry 추적 해제), `dispose_ledgered_scratch`, `finalize_cleanup`
- 코디네이터(DELTA2/3): `build_boundary_env(identity_token)`, `build_bwrap_argv(..., evidence_mode/shared_mode)`, `_common_preflight_for_boundary`, `_start_boundary_run`(공통 preflight + identity 핸드셰이크 + 상태 분리), `_send_phase1`, `_collect_target_phase1`, `_run_target_phase1`, `scenario_main`(creation ledger + `test-error` 시나리오), `run_all`(actual 경계 게이트 시험 D06~D08, DELTA1 샌드박스 시험 D02~D05, 10체크 평가기·`HP-D09~D12` 조립, `finalize_cleanup` 기반 HA-10), `main`(`__scenario` 반환값=내부 코드, `run-all` 반환값 `run_all_exit_code`), `run_all_exit_code`
- 기존 `run_all`의 사후 등록(`OWNED-SCENARIOS`/`OWNED-OWNERSHIP-TESTS`)과 work_root 전체 일괄 제거 루프 삭제

---

## 7. 요구 확인 항목

- **적격 판정식**: `hostBoundaryEligible = all(HA-01..HA-10: verdict=="PASS" and evidenceClass=="HOST_MEASURED") and no missing/duplicate/invalid and cleanupOk and allDeltaTestsPass`. 이번 실행 `true`.
- **최종 정리 후 보호 대상 보존**: `HP-D02~D05` 전부 전후 스냅샷 동일·미삭제 확인(위 표). `HP-D05` 잔여물 `unexpected-residue.dat`도 보존.
- **실제 대상 시작 횟수**: 정상 A/B 경계에서 대표 Node **2회**(A 1 + B 1, 각 `targetSpawnInvocations=1`, `target_spawn_attempt` 1회). 필수 통제 실패 시험 `HP-D06~D08`은 각각 **0회**. 사전검사 거부 시나리오 9종 **0회**(정상 통제 시나리오 1회는 작은 Python 대표 하네스).
- **내부 결과 코드와 프로세스 반환값**: `HP-D12`·HA-07 표와 같이 전 시나리오 일치(정상 0/0, 거부 65/65, 시험 오류 70/70). `run-all`은 `exitCode 0`(적격·증거 생성) / 부적격 65 / 오류 70.
- **기존 공유 경로 fallback 없음**: `fallbackToSharedPathOnRefusal: false`. 공통 preflight·경계 내부 게이트·경계 신원 게이트 중 하나라도 실패하면 대상 시작 없이 거부하며 공유 경로로 우회하지 않는다.
- **제품 코드 diff 0**: 제품 저장소(`<VM_USER_HOME>/dart`)는 서명만 전후 비교했고 쓰기 0회. `hostProtectedSummary.productRepoUnchanged: true`.
- **승인 발행 없음**: `approval_issued: false`, `execution_authorized: false`, `operationalCutoverReady: false` (결과 JSON·CLI 출력 모두).

---

## 8. 산출물과 무결성

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `00-DELTA-SUMMARY.md` | (아래 `SHA256SUMS.txt` 기준) | `SHA256SUMS.txt` 참조 |
| `01-DELTA-RESULTS.json` | 97,362 | (아래 `SHA256SUMS.txt` 기준) |
| `02-BOUNDARY-PROBE.py` | 187,097 | (아래 `SHA256SUMS.txt` 기준) |
| `02-BOUNDARY-PROBE.py.diff` | 89,258 | (아래 `SHA256SUMS.txt` 기준) |
| `SHA256SUMS.txt` | — | 자기 제외 |

- 검증: `sha256sum -c SHA256SUMS.txt`
- `01-DELTA-RESULTS.json`의 `schema`: `d03-r17-option-a-host-proof-delta1-results-v1`
- 사전 민감정보 스캔: **`PASS_0_HITS`** (IPv4 정규식·VM IP·이메일·전화·토큰·개인키 블록·계정명·호스트명·GPG/SSH 키 0건)
- 산출물 5종 외 파일 없음. 로컬 절대경로·계정명·VM 주소·자격증명 값은 게시본에 포함하지 않음(결과 JSON의 `/tmp` 경로는 이번 실행의 무작위 작업 경로 표기이며 계정·호스트 식별 정보가 아님).

---

## 9. 한계·투명 고지

1. **비특권 경계 방식**: `uid 1000` + `bubblewrap 0.6.3` 사용자 네임스페이스 기반이며 sudo·권한 확장·컨테이너 데몬·인프라 영구 변경은 0회다.
2. **대상 런타임 범위**: 경계 내부에서 실행·측정한 대상은 대표 Node `v22.23.5` 프로세스 + Python 프로브다. 기존 B01/C01 전체 업무 하네스를 재실행하지 않았다(감사 §11에 따라 불필요).
3. **경로 문자열**: literal 경로는 감사 대상 하네스의 원래 절대경로 문자열 그대로이며, 호스트에는 `/workspace`가 없어 각 실행의 사설 tmpfs에서만 생성된다.
4. **증거 미러**: 원본 증거 파괴 부정 시험은 합성 비운영 미러에서만 수행했다. 실제 보존 원본은 사용·`chmod`하지 않았다.
5. **fault injection 고지**: `HP-D06`은 `seccomp_install_fail`, `HP-D07`은 증거 마운트를 `--bind`(rw)로 바꾼 경계, `HP-D08`은 ready 에코를 의도적으로 불일치시킨 경계다. 각각 실제 경계 부트스트랩·경계 내부 실측으로 필수 통제 실패를 만들었고, 게이트가 대상 시작을 실제로 차단한 것을 확인했다. `HP-D09~D11`은 감사 §10.3에 따라 평가기 합성 단위시험이다.
6. **합성 샌드박스 정리**: `HP-D02~D05`의 합성 타깃은 메인 작업 root가 아닌 별도 샌드박스에서 만들었고, 보존 검증 후 테스트 하네스가 자기 합성 스크래치만 제거했다. launcher 최종 정리는 보존 대상을 삭제하지 않았다.
7. **후속 항목**: `HA-11`(반복 부하·장시간)·`HA-12`(전 syscall 개별 동적 계측)는 후속 항목이며 이 패키지에서 요구·승격하지 않았다.
8. 이 파일은 기술 실측 기록이며 승인 발행이 아니다: `approval_issued: false`, `execution_authorized: false`, `operationalCutoverReady: false`.
