# 01 — 감사 검토 요청 (`IAAS-FIELD-EGRESS-AND-PILOT-READY-01`)

> **안전 경계 유지 + 비차단 분리 + 실가동 최단 경로** — 무호출·`$0` 준비 패키지

- 작업/케이스 ID: `IAAS-FIELD-EGRESS-AND-PILOT-READY-01` (HK #187310 선택 ①: **잔여 안전 보완 3건 + 실 AI 파일럿 준비 패키지(무호출·$0)**)
- 기준 문서: **Astra Handover v14.47** (`8fcc7ca0`, 케이스 `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-R6R9-01`)
- 기준선 패키지: `iaas-env-boundary-01-os-val-r6r9-20270102/` (`175/175 PASS`, `ARTIFACT-MANIFEST.sha256` sha256 `566e4082…`)
- 성격: `LOCAL_PATCH / EGRESS_PROPOSAL / GOVERNED_LEDGER_BINDING_TOOL / PILOT_APPROVAL_DRAFT / NOT_AN_EXECUTION_APPROVAL`
- 패키지 폴더: `iaas-field-egress-pilot-ready-01-20270102/` (로컬 산출물. **`rhk103/DART-` 푸시는 지시에 따라 보류**)
- 절대 경계: 외부 AI 모델 호출 **0회**, 유료 사용 **0** (`additional_charge_ceiling_microusd=0`, `actual_billing_microusd=null`), 운영 `dart2`·운영 DB·`rhk103/dart` 접촉 **0회**, GitHub App 변경 **0회**, 실제 인증정보 미사용, VM 변경 **0회**, `dnf` **0회**, **FIELD-EGRESS 실제 프로브 `NOT_RUN`**, `field_pilot`/`real_663` 미포함.

## 상태 플래그

```text
iaas_only                 = true
d03_mixed                 = false
fv_mixed                  = false
approval_issued           = false
approval_consumed_by_this_package = false
field_egress_authorized   = false
field_pilot_authorized    = false
real_execution            = BLOCKED
actual_billing_microusd   = null
additional_charge_ceiling_microusd = 0
external_ai_calls         = 0
paid_services_microusd    = 0
production_dart2_contacts = 0
production_db_accesses    = 0
github_writes             = 0
github_app_changes        = 0
real_egress_probe         = NOT_RUN   (HK가 목적지를 명시 승인하기 전까지)
```

## 요약 (`G-FIELD-01~05`)

1. **`G-FIELD-01` — 국소 안전 보완 3건 + 보호 경로 관측 오류 1건** (v14.47 §5.1~§5.3, §12 ①):
   - ① `rollback.sh` **마커 신원**: `.ROLLBACK_IN_PROGRESS`를 `O_CREAT|O_EXCL`로 **배타적 생성**(동시 출현 → `MARKER_COLLISION` rc30)하고, **모든 제거 분기**(빈 디렉터리 rmdir + **검증된 아카이브 재귀 제거**)에서 `marker_own_check`(정규 파일·비링크·root:root·내용 == 이번 토큰 1줄)를 재확인. 불일치 → 트리 보존·`PRESERVATION_UNVERIFIED` rc32.
   - ② `rollback.sh` **일반 프로세스 조회 오류**: `audit_procs_state()` 3상태(`ABSENT_CONFIRMED`/`PRESENT:<n>`/`UNVERIFIED:<reason>`). pgrep 오류(rc≥2)·UID 미식별·계정 조회 오류는 **절대 0개로 보지 않음** — 보호·원본 유지, rc30 `PROCESS_OBSERVATION_UNVERIFIED`. 관측 UID는 설치기 매니페스트의 created user uid(없으면 시작 시 1회 해석)를 고정해 **계정 제거 후에도 숫자 `pgrep -u <uid>`**로 일관 관측.
   - ③ `rollback.sh`·`apply-option-b.sh` **watchdog 검증기 계약 정렬**: `observation_complete=true`, `observation_errors==0`, `targets_observed == len(targets)`(+`term_sent|kill_sent`)를 양쪽이 동일하게 요구. 미충족 → `UNCONFIRMED` rc32, 보호·원본·증거 보존.
   - ④ `verify-boundary-negatives.sh` **`host_access` 4상태**: `ALLOW/DENY/ABSENT/ERROR:<detail>`. `stat` 관측 오류를 `ABSENT`로 바꿔 `host_audit_denied_*`·`host_original_auth_unreadable`을 **PASS로 승격**하던 경로를 제거 → 관측 오류는 `PROBE_ERROR`(overall INCOMPLETE).
   - 오프라인 회귀 **189/189 PASS** = R6R9 175건 전건 보존 + `test_n15_field_egress_safety.py` 신규 9건(G-FIELD-01) + `test_n16_governed_ledger_binding.py` 신규 5건(G-FIELD-03).
2. **`G-FIELD-02` — 최소 허용 egress 목적지 제안서** (`04-EGRESS-PROPOSAL.md`): 현재 통제(R9 실측 승계)와 실제 사용 예정 클라이언트(`codex-cli 0.178.0`, ChatGPT Business `auth.json` 읽기 전용 바인드)를 기준으로 **HK 선택용 후보 표**(옵션 ① `chatgpt.com:443` 최소 / ② +`auth.openai.com` / ③ `api.openai.com` / ④ 승인 안 함), 포트·프로토콜·연결 횟수·전송량·인증정보 미사용·모델 호출 0·유료 0, 리다이렉트/신원 확인 추가 증거 설계를 제시. **실호출·실해석 0회**, 어떤 호스트도 allowlist에 넣지 않음.
3. **`G-FIELD-03` — 실제 판정 대상 이벤트의 원장 통합** (`05-GOVERNED-LEDGER-BINDING/`): `iaas-governed-bind.py` — 실제 `negative_checks.3` 보고서 → 신뢰 기대 ID 집합(24/26) 대비 **독립 판정 재계산** → 소비 레코드·apply report·실측 호스트·실행 ID 결속 → `iaas.event_envelope.1`(`NEGATIVE_CHECKS_RESULT`, `SUBMITTER_ASSERTED_EVENT`) → `iaas-collector append → verify → head` → **원장 readback 증거 추출**. 정상 PASS·FAIL 보존·누락/위조 PASS 거부·타 호스트/타 실행 거부·head 체인을 오프라인 5건으로 검증.
4. **`G-FIELD-04` — 리소스·`$0` 강제 준비 평가** (`06-RESOURCE-COST-READINESS.md`): `iaas-osval-01`(498 MiB RAM·여유 268 MiB·Swap 0.49 GiB·1 OCPU·24 GB)은 **전체 맥락 감사에 부적합**(기존 선례 20분·712 MB DB)으로 정직 평가, 소형 비민감 입력 1건 파일럿 권고 + 외부 호출 없는 사전 측정 기준, 상한 4종 후보(`요청 1회·600~1800s·출력 1 MiB·유료 0`), 동시성·계량·`$0` 강제의 남은 확인 항목 정리.
5. **`G-FIELD-05` — 최초 FIELD-PILOT HK 승인 카드 초안** (`07-HK-FIELD-PILOT-APPROVAL-DRAFT.md`): 승인 후보 ②-a(FIELD-EGRESS)·②-b(소형 입력 FIELD-PILOT)를 한 장에 정리 — 범위·목적지 선택·소요·비용 `$0`·중단/롤백 조건·독립성 경계·대상 식별(게시 커밋 `8fcc7ca0…` vs 실행 대상 커밋 vs 설치 매니페스트·실측 호스트·입력 해시의 실행 시점 고정)·HK 결정란. **초안이며 승인 발급이 아님.**

## 1. `G-FIELD-01` 상세 (v14.47 §5.1~§5.3 지적 대응)

| v14.47 지적 | 구현 | 반례·검증 (`test_n15`) |
|---|---|---|
| "검증된 아카이브 원본 제거 경로에서도 같은 신원 확인 적용" | `rollback.sh` 검증 아카이브 재귀 제거 직전 `marker_own_check` — 내용·소유 불일치 시 `originals kept: rollback marker identity check failed before recursive removal`(`PRESERVATION_UNVERIFIED`)·`directory_listing_verified=false` rc32 | `marker_identity_checked_in_verified_archive_recursive_branch`: step 7 nft 시점에 마커 내용 교체 → run 트리·원본 파일 보존, rc32 |
| "기존 항목을 덮어쓰지 않는 배타적 마커 생성" | `os.open(O_WRONLY|O_CREAT|O_EXCL, 0600)` + fsync + `chmod 000` run root; rc17 → `MARKER_COLLISION` rc30 | `marker_exclusive_create_race_is_collision`: 사전검사 직후·생성 직전 동시 출현 → rc30, 침입자 마커 무변경·보호 유지 / `marker_created_is_exact_root_token_file`: root:root 0600·토큰 1줄 |
| "일반 프로세스 조회 오류를 0개로 처리 금지", "실행 당시 확인한 UID 기준 일관 관측" | `audit_procs_state()` 3상태 + UID 고정(매니페스트 created uid → `getent passwd` 1회) + `pgrep -u <uid>`; `UNVERIFIED` 시 rc30, `pkill`도 `<uid>` | `process_lookup_error_is_never_zero`(pgrep rc3 → UNVERIFIED rc30, 4~8단계 미실행·보호 유지) / `account_lookup_error_without_manifest_uid_is_never_zero`(getent rc1·uid 없음 → `uid_unidentified` rc30) / `process_observation_uses_captured_uid_after_userdel`(정상 롤백 VERIFIED, source=manifest_created_user_uid) |
| "적용기·롤백 watchdog 완전성 검증 통일" | 롤백 `watchdog_event_check`: `observation_complete=true`, `observation_errors==0`, `targets_observed==len(targets)` 추가. 적용기 `watchdog_termination_state`: `observation_errors==0`, `targets_observed==len(targets)`, `term_sent|kill_sent` 추가 | `watchdog_observation_contract_mismatch_fails_closed`: 3변이 각각 `observation_complete=False` / `observation_errors=2` / `targets_observed_mismatch observed=3 targets=1` → UNCONFIRMED rc32, 보호·원본 보존 |
| "host_access에서 관측 오류와 실제 부재 구분, 보호 파일 조회 오류를 차단 성공으로 승격 금지"(§12 ①) | `host_access` 4상태 + 세 검사 `DENY|ABSENT`만 PASS, `ERROR:*` → `PROBE_ERROR` | `host_access_observation_error_not_promoted_to_blocked`(prestate → PROBE_ERROR, overall INCOMPLETE) / `host_access_observation_error_sudoers_and_auth`(sudoers.d·.codex → PROBE_ERROR) |

- 변경 파일: `rollback.sh`, `apply-option-b.sh`, `verify-boundary-negatives.sh` (+ `ARTIFACT-MANIFEST.sha256` 재계산 `b38dc1d2…`, README). 나머지 7종 설치는 기준선과 바이트 동일(`03-DIFF.patch`).
- 회귀 175건 전건 보존(기대값 수정 0건). 실패 반례만 신규 9건 추가(`08-TESTS-DIFF.patch`).

## 2. `G-FIELD-02` 요지 (`04-EGRESS-PROPOSAL.md`)

- HK 선택용 후보: **① `chatgpt.com` TCP 443 (권장·최소)** / ② +`auth.openai.com` / ③ `api.openai.com` / ④ 승인 안 함. 그 외 전부 차단 유지.
- 기존 통제(uid `iaas-audit` 전용 nft 테이블, TCP 443 글로벌 유니캐스트만, loopback·DNS·기타 차단, 샌드박스 resolver 부재+`/etc/hosts` 핀, 빈 목록 FAIL_CLOSED, 정책 변조 시 rc8)는 **완화하지 않음**.
- 26검사는 도달성·핀까지만 덮으므로, 실행 단계에서 **TLS 인증서 신원 일치·리다이렉트 통제·비승인 전환 차단**을 추가 증거로 수집하는 설계를 제시(26검사 ID 임의 변경 없음).
- 예상 실행 규모: 승인 호스트 ≤ 6회 연결, 차단 확인 ≤ 3회, 전송량 수십 KB 이하, 5~15분, 자격증명 미사용, 모델 호출 0, 유료 0.
- **이 패키지에서 외부 연결·DNS 해석 0회.** 후보 호스트명은 실행 시 실측 대조가 필요한 후보이며 검증된 사실이 아님을 명시.

## 3. `G-FIELD-03` 요지 (`05-GOVERNED-LEDGER-BINDING/`)

- `iaas-governed-bind.py`(표준 라이브러리만): 보고서 검증 → 독립 재계산(24/26 기대 ID) → 결속(소비 레코드·apply report·실측 호스트·decision_sha·manifest sha·APPLIED·boundary_accepted=false) → head 확인(원장 없으면 GENESIS) → 봉투 생성(intake 0600) → collector append/verify/head → 원장 레코드 readback 추출.
- 종료 코드: `0` 결속 / `3` 입력 오류 / `4` 결속 불일치 / `5` 독립 판정 불일치 / `6` append 실패 / `7` verify·head·readback 실패.
- 오프라인 5건 PASS: 정상 field-egress 26검사 append·verify·head·추출 일치 / 일관 FAIL(22P/2F)은 `FAIL_EVIDENCE_PRESERVED`로 보존(승격 없음) / 검사 누락·위조 PASS rc5 거부(원장·intake 무변경) / 타 호스트 소비 레코드·타 결정 apply report rc4 거부 / build FAIL→field-egress PASS head 체인.
- **실제 VM·실제 원장 변경 0회.** 실제 결속은 FIELD-EGRESS 실행 단계에서 처음 수행.

## 4. `G-FIELD-04` 요지 (`06-RESOURCE-COST-READINESS.md`)

- `iaas-osval-01`: 498 MiB RAM(여유 268 MiB)·Swap 0.49 GiB·1 OCPU·24 GB 여유 — **전체 맥락 감사 부적합**(기존 선례 1,215초·712 MB DB 스냅샷, CLI 트리 721 MB).
- 권고: 첫 FIELD-PILOT은 **비민감 소형 합성 입력 1건·모델 1회**로 지배 파이프라인을 실증. 외부 호출 없는 사전 측정 기준(기동 RSS < 150 MiB, 최소 여유 ≥ 64 MiB, OOM 0, 디스크 ≥ 5 GB) 미통과 시 진행 금지(`NOT_VERIFIED_RESOURCE_LIMIT`). 운영 VM 자동 전환·유료 증설 금지.
- `$0` 강제: 상한 4종 후보(`max_model_requests=1`, 실행 600~1800s, 출력 1 MiB, 유료 0) · 동시 실행 1 · `codex-watch` 공유 한도 확인(`watch.log` 델타 0) · 실시간 계량 불가(`PARTIAL`) 인정 · 크레딧 0·자동 충전 OFF 스냅샷 승계(동일 화면 재요청 없음).

## 5. `G-FIELD-05` 요지 (`07-HK-FIELD-PILOT-APPROVAL-DRAFT.md`)

- 승인 후보 ②-a(FIELD-EGRESS, HK 목적지 명시) / ②-b(소형 입력 FIELD-PILOT, 선행조건 충족 시). 운영 APPLY·운영 DB·실제 프로젝트 입력·`REAL_663`·CORE·`HK-D7`은 제외.
- 대상 식별 역할 분리: 게시 커밋 `8fcc7ca0…` / 합성 실행 대상 `78edc324…` / 차기 실행 대상 커밋·설치 매니페스트(`b38dc1d2…`는 이 패키지 값)·실측 호스트·입력 해시는 실행 시점 고정.
- HK 결정란: 승인/조건부/보류/반려, 목적지 옵션, IPv6, 상한 4종, 실행 창. **초안이며 승인 발급 아님.**

## 6. 검증·수록 파일

| 파일 | 내용 |
|---|---|
| `00-CASE-MANIFEST.json` | 케이스 매니페스트 |
| `01-AUDIT-REQUEST.md` | 이 요청서 |
| `02-SCRIPTS-PATCHED/` | 설치 스크립트 10종 + `ARTIFACT-MANIFEST.sha256`(sha256 `b38dc1d2…`) + README + `hk-decision.schema.json` |
| `03-DIFF.patch` | R6R9 패치본 대비 스크립트·매니페스트·README diff |
| `04-EGRESS-PROPOSAL.md` | `G-FIELD-02` 최소 egress 목적지 제안서(HK 선택용) |
| `05-GOVERNED-LEDGER-BINDING/` | `G-FIELD-03` `iaas-governed-bind.py` + README |
| `06-RESOURCE-COST-READINESS.md` | `G-FIELD-04` 리소스·`$0` 평가 |
| `07-HK-FIELD-PILOT-APPROVAL-DRAFT.md` | `G-FIELD-05` HK 승인 카드 초안 |
| `05-SENSITIVE-SCAN.json` | 20패턴+7검사 `PASS_0_HITS` |
| `08-TESTS-DIFF.patch` | R6R9 tests 대비 diff(신규 시험 2모듈·하네스 훅) |
| `logs/` | `results.json`(189), `test-run.log`, `results-partA.json`, `results-partB.json`, `syntax-check.log` |
| `tests/` | 오프라인 회귀 하네스 189건 |
| `SHA256SUMS.txt` | 패키지 체크섬 |

- 회귀 실행: **189/189 PASS** (R6R9 175건 전건 보존 + 신규 14건). 작업 셸 1회 호출 상한(300s) 때문에 동일 하네스·4 worker로 2회 분할 실행(n01~n08 128건 219.8s + n09~n16 61건 135.6s, 두 부분 rc=0)해 모듈 순서로 합산했다(`logs/results.json` `part_runs` 참조).
- 구조 검사: `bash -n` 6/6 OK · `py_compile` OK · JSON parse OK · `ARTIFACT-MANIFEST 10/10 OK` (`logs/syntax-check.log`).

## 7. 요청 판정 (Astra)

1. `G-FIELD-01` 국소 안전 보완 3건(+보호 경로 관측 오류)의 독립 검토 — v14.47 §5.1~§5.3·§12 ① 잔여 해소 여부.
2. `G-FIELD-02` 목적지 제안서의 적정성 — HK가 선택할 최소 목적지 후보와 실행 단계 추가 증거(TLS 신원·리다이렉트) 설계.
3. `G-FIELD-03` 결속 도구가 실제 FIELD-EGRESS 결과를 지배 이벤트(`NEGATIVE_CHECKS_RESULT`)로 원장에 기록하기에 충분한지(오프라인 검증 범위·한계 포함).
4. `G-FIELD-04` 자원·비용 평가의 정직성과 사전 측정 기준, `G-FIELD-05` 승인 카드가 HK 단독 결정에 필요한 항목을 빠짐없이 담았는지.

## 8. 투명 고지·한계

- 이 패키지는 어떤 승인도 발급·소비하지 않는다(`approval_issued=false`). FIELD-EGRESS 실제 프로브·FIELD-PILOT·REAL_663·운영 APPLY·HK-D7은 미승인 유지.
- **실제 VM 실행 0회**: 이번 단계의 모든 검증은 오프라인 하네스(fake nft/bwrap/sys)뿐이다. `G-FIELD-03` 결속 도구와 `G-FIELD-01` 패치는 실제 VM에서 아직 실행하지 않았다.
- `G-FIELD-02` 후보 호스트명은 **실호출·실해석 없이** 정리한 후보이며, 실제 해석 주소·TLS 인증서 SAN·리다이렉트는 FIELD-EGRESS 실행 시 실측한다.
- `G-FIELD-04`의 codex CLI 메모리 실측은 하지 않았다(실행 0). 평가는 기존 기록 기반의 정직한 제한 판정이다.
- 회귀 시험은 2회 분할 실행 후 합산했다(위 §6, 사유는 도구 호출 상한).
- `rhk103/DART-` 푸시는 하지 않았다(지시에 따라 보류, 로컬 산출물).
