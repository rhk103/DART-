# 01 — 감사 검토 요청: `IAAS-FIELD-EGRESS-FINAL-GATE-01` (Astra v14.50 PATCH-G01·G02 최종 통합 보완)

**표준 문구: 안전 경계 유지 + 비차단 분리 + 실가동 최단 경로**

- 요청 대상: Astra (Handover v14.50 `IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH` 정적 검토 회신의 잔여 2개 묶음 최종 통합 보완)
- 근거: `/workspace/iaas-interop/inbox/IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH/reply-raw.txt` (v14.50 §4·§5·§6·§8.3·§13) · HK 승인 `[#187418]` ①·`[#187697]` ① 승계
- 작업 성격: **오프라인 전용 · 무호출 · `$0`**. 실 VM(`iaas-osval-01`/`dart2`) 접속·변경 **0회**, 외부 AI/DNS/HTTP 호출 **0회**(실제 `chatgpt.com` 미접속), 추가 과금 **`0 microusd`**, 실제 인증정보 접근 **0회**, 실제 HK 서명·소비·실제 원장 쓰기 **0회**, GitHub/공개 저장소 게시 **0회**, `approval_issued=false`.
- 기준선 패키지 `iaas-field-egress-exec-ready-r1-patch-20270102/` **무수정**. 새 패키지 `iaas-field-egress-final-gate-01-20270102/`로 작성(기준선 복사본 위에서 국소 보완).
- 재설계·R2 전면 작업·기존 R1~R9 전체 재실행·EXEC-READY 재개방 없음. 기존 hk 선택(`#187418` ①) 승계: `chatgpt.com:443`, `PINNED_HOSTS_ONLY`, `connection <= 6`, `transfer <= 262144 B`, `elapsed <= 600 s`, `GET / <= 1`, `retry = 0`, `credential_accesses = 0`, `model_requests = 0`, `paid_usage_microusd = 0`.

## 1. 결과 요약

| 게이트 | 결과 |
|---|---|
| **PATCH-G01** (승인 집행 순서·목적지 준비·상한 계측범위·복원·A/B 보조행위 근거) | **6/6 구현** (§3.1) |
| **PATCH-G02** (종료 증거 최종 무결성·상태 내구성·최소 권한) | **6/6 구현** (§3.2) |
| **신규 `test_n19_final_gate_01.py`** (반례→거부/성공) | **9/9 PASS** (§4) |
| **기존 215건(n01~n18) 회귀** | **215/215 PASS** (0 FAIL / 0 ERROR / 0 SKIP) |
| **전체 회귀** | **224/224 PASS** (`logs/results.json`, `logs/test-run.log`) — 분할 실행 후 모듈 순서 합산, `duplicate_ids=0`, `union_total=224`, `mutually_exclusive=true` |
| **카드 순서와 동일한 최종 합성 E2E 리허설** | **PASS** (`logs/card-driven-offline-e2e-transcript.txt`) |
| `bash -n` / `py_compile` / JSON parse / `ARTIFACT-MANIFEST.sha256` 10/10 | **OK** (`logs/syntax-check.log`) |
| 민감정보 2층 스캔(20 패턴 + 8 custom) | **`PASS_0_HITS`**, `total_hits=0` (`02-SENSITIVE-SCAN.json`, `05-SENSITIVE-SCAN.json`, `PASS_0_HITS`, `PASS_0_HITS.json`) |
| `SHA256SUMS.txt` | 전건 `sha256sum -c` **OK** |

- 패키지: `/workspace/downloads/iaas-field-egress-final-gate-01-20270102/`
- `ARTIFACT-MANIFEST.sha256` sha256: **`e838c3d6c1b46f410cc2b95e1e37c1b9443c2d8d0b4acd0db801879abf7c28b2`** (10개 설치 산출물, 변경 4파일: `iaas-egress-allow.sh`, `verify-boundary-negatives.sh`, `iaas-collector.py`, `sudoers-iaas-audit`; 나머지 6파일 기준선과 바이트 동일)
- `verify-boundary-negatives.sh`: `754130822f90c5691b3b02adb0d56947e13d22c3963a496254577328424657d6` (= 템플릿 `approved_probe_script_sha256`)
- `iaas-egress-allow.sh`: `8c1dc1cf7f225348800148b17d4d61265be9133158d31cf4950d5b7813730857`
- `iaas-collector.py`: `9cf92e593314e66dc58dc6cfb74b803c5c2fe915f1f8c51fdf0ca07123da371c`
- `sudoers-iaas-audit`: `5e2fa213c0044e4d3a889e9a01a3d23c781784e1dc3e7543b4b840ac851d16d0`
- `04-GOVERNED-LEDGER-BINDING/iaas-governed-bind.py`: `af96d9e1f51cdd9e5e3516abaffef0a734f553b35e9a46959771e4f046bce3b3`
- `02-SCRIPTS-PATCHED/field-egress-probe-policy.json`: `419649132722c363b8454a435cc25f34c1a980d100ee012d87bbb269aed168ca` (무수정; canonical sha `a4d90577628b6a90f30cf2113760c9bbea3cd32653c988febdc3aed42b0fb5dd` = 템플릿 `approved_probe_policy_sha256` 불변)
- `02-SCRIPTS-PATCHED/hk-decision.schema.json`: `fd559ec6f592b05f3382a49db5b0e09e88a4a8395bbbce1d473f492fb68ef34a` (무수정)
- `06-DECISION-A-APPLY-TEMPLATE.unsigned.json`: `60f9e4c1b98af91ce0c4f570f0d29fb70c2e552f49030b2544e9daf227fa56d2`
- `06-DECISION-B-FIELD-EGRESS-TEMPLATE.unsigned.json`: `63f4a545d14bb97307af32cc1706abf5a0301effb0fb2f3e7d0bb6a03561c7fe`
- 지배 케이스: **`case_id=IAAS-FIELD-ENV-BOUNDARY-01`** / 작업·패키지: **`work_id=package_id=IAAS-FIELD-EGRESS-FINAL-GATE-01`**

## 2. 기준선 보존 확인

| 항목 | 상태 |
|---|---|
| 기준선 디렉터리 `iaas-field-egress-exec-ready-r1-patch-20270102/` | 무수정(작업 완료 전 `SHA256SUMS.txt` 64/64 및 `ARTIFACT-MANIFEST` 10/10 재확인) |
| 설치 산출물 10개 중 6개 (`apply-option-b.sh`, `rollback.sh`, `verify-hk-decision.sh`, `run-isolated-audit.sh`, `expected-ids.manifest.json`, `egress-allowlist.conf.template`) | 기준선과 바이트 동일 |
| 기존 시험 215건 | 전건 PASS(수정된 시험 픽스처·기대값은 `00-CASE-MANIFEST.json` `existing_test_adjustments`에 전부 명시) |
| 메인 원장 append 복구 계약·FIELD-EGRESS 중복 키(build 규칙 병존) | 무변경 보존 |
| 원본 26검사 ID·raw 24P/2F FAIL·`production_boundary_accepted=false`·`independent_pass_promoted=false` | 무변경 보존 |

## 3. PATCH 보완 내역

### 3.1 PATCH-G01 — 승인 집행 순서 · 목적지 준비 · 상한 · 복원

1. **결정 A만으로 외부 허용 정책 준비 불가**: 설치(A)는 빈 allowlist 템플릿으로 **빈 집합 기본차단** `inet iaas_egress`만 만든다. 호스트가 있는 allowlist는 `iaas-egress-allow gate_hosts_decision_b`가 소비된 `FIELD_EGRESS_APPROVAL` 결정 B의 고정 컨텍스트·소비 기록(바이트 sha 결속)·호스트 일치·설정 호스트 집합 == 승인 목적지 집합을 확인할 때만 허용한다. 아니면 rc13 `E_ALLOWLIST_NOT_APPROVED_BY_DECISION_B`로 거부하고 아무것도 바꾸지 않는다(`init/refresh/verify/prepare` 공통).
2. **단일 승인 집행 순서 일치**: `결정 A 적용 → 기본 외부 통신 차단 상태 확인 → 결정 B 검증·단일 소비 → 승인된 범위에 따른 목적지 준비(`prepare`) → 정책 적용·검증 → 단일 프로브 시작(`probe-claim`) → 보고서 생성·종료 결속(`probe-finish`) → 원장 기록(binder) → 차단 상태 복원(`restore`) 및 증거 보존`. `verify-boundary-negatives.sh --stage field-egress`는 컨텍스트·스크립트 sha·정책 sha·시간창 검증 **뒤, claim 앞**에 `prepare`를 호출(실패 rc16, 연결 0·claim 0). 준비 후 claim 이전 중단 시 정리 트랩이 `restore`로 기본 차단을 되돌린다. 카드 §5·계약 문서·n18 E2E·n19 반례가 동일 순서다.
3. **호스트 측 주소 확보 vs sandbox DNS 차단 구분**: 증거에 `host_address_acquisition`(source=`HOST_SIDE_RESOLVER_GETENT_APPROVED_HOSTS_ONLY`, 승인 호스트·해석 수·준비 증거 sha)을 별도 블록으로 기록하고 `host_side_external_dns_request_count=NOT_MEASURED_AND_NOT_CLAIMED`, `distinction=SANDBOX_DNS_BLOCKED_DOES_NOT_IMPLY_HOST_SIDE_DNS_REQUEST_COUNT_ZERO`를 고정한다. sandbox DNS 관측(`HOSTS_PINNED`/`DNS_BLOCKED`/resolv.conf)과 `PINNED_HOSTS_ONLY` 경계는 그대로다. 미승인 외부 DNS 조회·목적지 확대는 게이트가 차단한다.
4. **종료 후 복원·검증·증거**: `iaas-egress-allow restore`가 승인 집합 flush·빈 allowlist 설정·빈 집합 구조 검증(`default_deny_verified=true`)을 수행하고 `<evidence>/egress-restore/restore-<EXEC>-<UTC>.json`을 fsync로 보존한다(실패 rc15/rc12 fail-closed). 원장 기록 이후 수행하며 원장 레코드는 불변이다.
5. **262,144 B 상한 계측·집행 범위 투명화**: 상한값(6 / 262144 / 600 / 1 / 0)은 축소하지 않았다. `limits`에 `enforcement_scope=COUNTED_PROBE_RELAYED_TCP_PAYLOAD_ONLY`, `transfer_measurement_scope=TCP_PAYLOAD_BYTES_RELAYED_BOTH_DIRECTIONS_TLS_HANDSHAKE_AND_HTTP_EXCLUDING_IP_TCP_HEADERS`, `vm_nic_total_bytes_scope=VM_NIC_TOTAL_BYTES_NOT_LIMITED_NOT_MEASURED`, `reachability_check_scope=FIRST_TCP_CONNECTIVITY_CHECK_COUNTS_TOWARD_MAX_CONNECTION_ATTEMPTS_ONLY_NO_APPLICATION_PAYLOAD_NOT_COUNTED_IN_TRANSFER_BYTES`, `transfer_limit_does_not_bound=VM_NIC_TOTAL_BYTES_IP_TCP_HEADERS_RETRANSMITS_OTHER_UID_TRAFFIC`를 기록한다. 카드·계약 문서·E2E가 동일 문구다.
6. **A/B 보조 행위 승인 근거**: 카드 §1-1 및 `07-DESTINATION-LIMIT-RESTORE-CONTRACT.md` §4 대응표. 기존 허용/금지 목록은 삭제·확대 없이 유지(결정 B `collector-append` 금지 유지, 원장 기록 권한은 결정 A에서 유래).

### 3.2 PATCH-G02 — 종료 증거 최종 무결성 · 상태 내구성 · 최소 권한

1. **보호 종료 상태 ↔ 실제 보고서 원본 바이트 직접 대조**: 결속기(`iaas-governed-bind.py`)가 기술 PASS(`PASS_REAL_EGRESS_SCOPE_ONLY`) 주장 시 `state.report_sha256 == sha256(제출 보고서 원본 바이트)`를 직접 대조한다. 누락·null은 `EVIDENCE_PROBE_REPORT_SHA256_MISSING`, 불일치는 `EVIDENCE_PROBE_REPORT_SHA256_MISMATCH`로 rc4 `BINDING_MISMATCH`(합격 거부).
2. **동일 실행 필드·계수·상한 직접 대조**: `case_id`, `execution_id`, `egress_decision_id`, `egress_decision_sha256`, `egress_context_sha256`, `approved_probe_policy_sha256`, `approved_probe_script_sha256`, `outcome == PROBE_COMPLETED_REPORT_GENERATED`, `limit_abort is None`, 연결/전송/HTTP 계수가 증거 `limits`와 동일, `limit_enforcement=ENFORCED_AND_OBSERVED`·`limit_exceeded is None`을 요구한다(`EVIDENCE_PROBE_OUTCOME_NOT_COMPLETED:*`, `EVIDENCE_PROBE_LIMIT_ABORT_PRESENT:*`, `EVIDENCE_PROBE_STATE_COUNT_MISMATCH:*`, `EVIDENCE_PROBE_LIMITS_NOT_ENFORCED`). `PROBE_FINISHED` 존재만으로 정상 성공으로 보지 않는다. 결속 결과에 `probe_state_crosscheck`를 남긴다.
3. **실패·중단 증거 보존과 합격 분리**: 중단·실패·`NOT_VERIFIED` 보고서는 원본 그대로 `FAIL_EVIDENCE_PRESERVED`로 보존되나 기술 PASS로 승격되지 않는다(`scoped_technical_classification=null`, `independent_pass_promoted=false`, `raw_result` 불변).
4. **프로브 상태 파일/디렉터리 fsync fail-closed**:
   - 시작 상태 내구성 미확인(파일/디렉터리 fsync 실패) → `probe-claim` rc13 `PROBE_CLAIM_DURABILITY_UNVERIFIED`/`PROBE_CLAIM_DIR_DURABILITY_UNVERIFIED`, `durability_verified=false`, `recovery_required=true`, 불확실 상태 보존·재시도 rc8 → **실제 외부 프로브 시작 0회**(verify rc15, 계수 프로브 호출 0).
   - 종료 상태 내구성 미확인: 파일 fsync 실패 → 이전 `PROBE_STARTED` 유지 rc13; 디렉터리 fsync 실패 → `PROBE_FINISHED`지만 rc13·복구 마커(`<EXEC>.recovery_required.json`)·`durability_verified=false`,`recovery_required=true` → 결속기가 `EVIDENCE_PROBE_FINISH_DURABILITY_UNVERIFIED`로 기술 PASS 최종 확정 거부.
   - 기존 시작 상태 불확실 → 자동 재실행 금지(재시작·재claim rc8/rc15).
5. **sudoers 최소 권한·입력 범위**: `probe-claim`/`probe-finish` 입력 파일은 `_probe_input_path`로 **고정 접수 영역(`/srv/iaas/intake`) 내부의 정규·비심링크·0600·≤64KiB·소유자(root/iaas-audit) 파일**만 허용(임의 경로·심링크·세계접근 rc4 거부). verify 스크립트는 claim/finish 입력을 접수 영역에만 0600으로 생성·정리. `probe-state`는 최소 10필드(`ok,case_id,state,execution_id,started_at,finished_at,outcome,window_check,durability_verified,recovery_required`)만 반환하고 `state_doc`·해시를 제거. sudoers는 제한 명령 11개(`prepare`,`restore` 무인자 추가). 상세: `08-SUDOERS-LEAST-PRIVILEGE-VERIFICATION.md`.
6. **원장 계약 무변경**: 메인 원장 append 복구 계약·FIELD-EGRESS 중복 키(build 규칙 병존)는 손대지 않았고, 재실행 0·자동 재append 0을 시험으로 고정했다.

### 3.3 비차단 정리

- `logs/card-driven-offline-e2e-transcript.txt` 설명 순서를 실제 순서(`PROBE_STARTED → 보고서 생성 → PROBE_FINISHED → 증거 결속(원장 append/verify/head/readback) → restore`)와 일치시켰다.
- 승인 카드 §7에 **실제 HK 결정 필요 항목**(`decision_id`, `issued_at`, `valid_from/valid_to`, 실측 호스트 ID, 실제 실행 대상 커밋 40자, 실제 HK 서명, 소비 기록)과 **unsigned 자리표시자**를 분리 표기했다. 게시 커밋과 실행 대상 커밋의 역할 구분, 실제 배포물 해시 재확인 절차를 명시했다.

## 4. 신규 시험 (`tests/cases/test_n19_final_gate_01.py`, 9건) — 반례→수정 후

| # | 시험 | 검증 |
|---|---|---|
| 1 | `g01_destination_preparation_blocked_before_decision_b_and_allowed_after` | B 소비 전 `refresh/verify/prepare` rc13·집합 빈 상태 유지; 소비 후 `prepare` rc0 승인 호스트만·집합 채움·준비 증거; 같은 결정 B로 호스트 추가 시 rc13 `HOST_SET_MISMATCH`·테이블 불변 |
| 2 | `g01_prepare_failure_keeps_default_deny_and_verify_refuses_probe` | 비-global rc10 / 미해석 rc11 / nft 적용 실패 rc14 모두 기본 차단 유지(빈 집합·빈 설정); bound verify가 준비 실패 시 rc16·프로브 0·claim 0 |
| 3 | `g01_restore_after_finish_returns_default_deny_with_evidence` | `restore` rc0: 집합 flush·빈 설정·verify hosts=0·복원 증거 필드; 2회차 멱등; nft 실패 rc15 |
| 4 | `g02_start_state_durability_unverified_blocks_probe_start` | claim 파일/디렉터리 fsync 실패 rc13·durability=false·recovery=true·불확실 상태 보존·재시도 rc8; verify 실행 rc15·계수 프로브 0·보고서 0·기본 차단 복원 |
| 5 | `g02_finish_state_durability_unverified_requires_recovery_and_blocks_pass` | finish 파일 fsync 실패 시 `PROBE_STARTED` 불변; 디렉터리 fsync 실패 시 `PROBE_FINISHED`+복구 마커·probe-state durability=false; 결속기 rc4 `EVIDENCE_PROBE_FINISH_DURABILITY_UNVERIFIED`·원장 무변경 |
| 6 | `g02_binder_report_sha_and_state_crosscheck_rejects_tampered_pass` | 보고서 sha 불일치/null, 연결·전송·HTTP 계수 불일치, `limit_abort`, 중단 outcome, 미완료 state, 복구 마커, 상태 파일 부재 각각 rc4 거부·원장 무변경; 원본 상태는 `probe_state_crosscheck.technical_pass_supported=true`로 정상 결속 |
| 7 | `g02_aborted_limit_evidence_preserved_and_not_promoted` | `max_connection_attempts=1` 중단: raw 24P/2F FAIL 보존·기술 `NOT_VERIFIED`·종료 상태 `PROBE_ABORTED_LIMIT_EXCEEDED`·결속기 `FAIL_EVIDENCE_PRESERVED`·scoped PASS null·`raw_result` 불변 |
| 8 | `g02_probe_input_path_least_privilege_and_state_minimal_fields` | claim/finish: 접수 영역 밖 rc4·심링크 rc4·세계접근 rc4·비권한 rc3; 정상 접수 파일 성공; probe-state는 10필드만·해시/state_doc 없음·case/id 검증 |
| 9 | `g02_no_rerun_and_no_auto_reappend` | 같은 결정 B 2회차 시작 rc15·`EVIDENCE_PROBE_ALREADY_STARTED`·계수 프로브 1→1·기본 차단 유지; 직접 claim rc8; 같은 보고서 재결속 rc6 `EVIDENCE_EXECUTION_CONTEXT_DUPLICATE`·`APPEND_NOT_ATTEMPTED`·`auto_reappend_allowed=false`·원장 1줄·head 불변 |

## 5. 카드 순서와 동일한 합성 E2E 리허설 (`logs/card-driven-offline-e2e-transcript.txt`)

배송된 unsigned 템플릿 A/B를 파일 그대로 읽어 schema v4 검증 → 자리표시자만 합성값으로 채워 실제 Ed25519 서명 → `template A 서명 → apply-option-b(결정 A 소비·설치) → STEP1B 기본 차단 확인(nft 집합 빈 상태, hosts=0, verified=yes) → template B 서명·소비 → egress 컨텍스트 게시 → STEP3 prepare(승인 호스트 chatgpt.com만, host 측 해석 v4=1, 정책 적용·검증, 준비 증거) → STEP4 단일 프로브(claim → 계수 프로브 1회 → 26검사 24P/2F raw FAIL 보존, limits=ENFORCED_AND_OBSERVED conn=2 http=1, technical PASS_REAL_EGRESS_SCOPE_ONLY, 종료 상태 PROBE_FINISHED·report sha 기록) → STEP5 binder(상태↔보고서 sha·계수 대조 supported=yes) → collector append seq1 → verify/head/readback → STEP6 restore(default deny·증거, 원장 불변) → STEP7 두 번째 시작 rc15 거부·계수 프로브 1→1·기본 차단 유지 → CARD_DRIVEN_OFFLINE_E2E_PASS`.

## 6. 산출물 구성

```text
iaas-field-egress-final-gate-01-20270102/
  00-CASE-MANIFEST.json
  01-AUDIT-REQUEST.md
  02-SCRIPTS-PATCHED/                 설치 산출물 10개(변경 4) + hk-decision.schema.json + field-egress-probe-policy.json + ARTIFACT-MANIFEST.sha256 + README.md
  02-SENSITIVE-SCAN.json              민감정보 스캔 결과(PASS_0_HITS)
  03-DIFF.patch                       기준선 → 이 패키지 diff(스크립트·결속기·템플릿·카드·문서)
  04-GOVERNED-LEDGER-BINDING/         iaas-governed-bind.py(G02 반영) + README.md
  05-SENSITIVE-SCAN.json              동일 스캔 결과(기준선 파일명 호환)
  06-HK-FIELD-EGRESS-APPROVAL-CARD.md 승인 카드(순서·계약·A/B 근거·자리표시자 구분)
  06-DECISION-A-APPLY-TEMPLATE.unsigned.json
  06-DECISION-B-FIELD-EGRESS-TEMPLATE.unsigned.json
  07-DESTINATION-LIMIT-RESTORE-CONTRACT.md  목적지 준비·상한 계측·복원 계약
  08-SUDOERS-LEAST-PRIVILEGE-VERIFICATION.md sudoers 최소 권한 검증 결과
  07-TESTS-DIFF.patch                 기준선 tests → 이 패키지 tests diff
  PASS_0_HITS · PASS_0_HITS.json      스캔 통과 표지
  logs/                               results.json(224) · test-run.log · syntax-check.log · card-driven-offline-e2e-transcript.txt · part 로그
  tests/                              기존 18모듈(215) + test_n19_final_gate_01.py(9) + tools/sensitive_scan.py
  SHA256SUMS.txt                      패키지 전체 체크섬
```

## 7. 남는 한계·확인 요청 (Astra)

1. **오프라인 한정**: 모든 PASS는 합성 fake 환경 + 로컬 합성 TLS 서버 기준이다. 실제 VM·실제 nft/커널 fsync·실제 원장 결속은 HK 서명 후 실행 단계에서 처음 수행된다. 실제 `chatgpt.com`에는 접속하지 않았다.
2. **호스트 측 DNS 요청 수**: 측정하지 않으며 0이라고 주장하지 않는다(증거에 `NOT_MEASURED_AND_NOT_CLAIMED`). sandbox 차단 관측과 별개다.
3. **상한 물리적 의미**: `262,144 B`는 계수 프로브가 중계·계수하는 TCP 페이로드 상한이며 VM NIC 전체 바이트 상한이 아니다(증거·카드·계약에 명시). 최초 TCP 도달성 검사는 연결 시도 상한만 소비한다.
4. **sudoers 최소 권한**: 코드·시험·증거로 입력 범위·조회 범위·역할을 고정했으나, 실제 production 최소 권한 최종 판정은 승인 후 실 VM에서 `visudo -c -f`·`sudo -n -l`·실제 `prepare`/`restore`/`probe-state` 실측이 필요하다(CONDITIONAL → 실측 대기).
5. **검토 요청 항목**: ① PATCH-G01 각 구현이 v14.50 §4와 정합한지 ② PATCH-G02 종료 상태↔보고서/계수 대조·내구성 fail-closed가 §5와 정합한지 ③ sudoers 11개 제한 명령(무인자 `prepare`,`restore` 포함)의 최소 권한 ④ 결정 템플릿·카드의 실행 순서·자리표시자 구분 ⑤ 남은 실서명 직전 HK 결정 항목.
