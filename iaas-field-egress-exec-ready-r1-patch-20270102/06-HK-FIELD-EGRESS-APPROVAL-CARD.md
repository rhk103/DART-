# 06 — HK FIELD-EGRESS 승인 카드 + 서명 가능한 결정 템플릿 (R1-PATCH) — 작업 `IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH`

> **상태: 초안 완성본 / 실제 서명·승인 발급 아님. `approval_issued=false`.** 이 패키지에는 어떤 실제 결정 파일·서명·소비 기록도 생성·게시되지 않았다(오프라인·무호출·`$0`). 테스트 하네스가 임시 키로 만든 합성 결정은 테스트 임시 디렉터리와 함께 삭제된다.
>
> 기준 문구: **"안전 경계 유지 + 비차단 분리 + 실가동 최단 경로"**

## 0. 승인 상태 플래그 (기계 판독용)

```json
{
  "schema": "iaas.hk_field_egress_approval_card.1",
  "case_id": "IAAS-FIELD-ENV-BOUNDARY-01",
  "work_id": "IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH",
  "approval_issued": false,
  "field_egress_authorized": false,
  "destination_authorized": false,
  "apply_authorized_by_this_card": false,
  "model_requests_authorized": 0,
  "paid_usage_microusd_authorized": 0,
  "credential_access_authorized": 0,
  "card_is_signed_decision_file": false,
  "source_decision_reference": "HK #187418 ① (chatgpt.com:443 최소 허용, 모델 호출 0회) + [#187697] ① (R1-PATCH 승인)",
  "previous_consumed_decisions_reusable": false
}
```

## 0-1. 식별자 역할 분리 (R1-B01)

| 값 | 의미 | 값 |
|---|---|---|
| **`case_id` (governed)** | 승인 카드·서명 결정·보고서·결속기·수집기·소비 기록·egress 컨텍스트가 모두 공유하는 **하나의 지배 케이스 ID** | `IAAS-FIELD-ENV-BOUNDARY-01` |
| `work_id` / `package_id` | 이번 작업·패키지 이름(보고서 `work_id`/`package_id`, 결정 `target.package`) | `IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH` |
| (폐기) 구 카드 케이스 표기 | `IAAS-FIELD-EGRESS-EXEC-READY-R1`은 **더 이상 어떤 결정·보고서의 `case_id`로 쓰지 않는다**. 그 값을 `--case-id`로 주거나 결정에 넣으면 검증기·결속기가 거부한다(rc4/rc3 `E_CASE_ID_MISMATCH`/`EVIDENCE_RAW_CASE_MISMATCH`). | 사용 금지 |

## 1. 승인 단위 분리 (APPLY ≠ FIELD-EGRESS) — 두 개의 unsigned 템플릿

| 구분 | 결정 A 템플릿 | 결정 B 템플릿 |
|---|---|---|
| 파일 | `06-DECISION-A-APPLY-TEMPLATE.unsigned.json` | `06-DECISION-B-FIELD-EGRESS-TEMPLATE.unsigned.json` |
| `decision_type` | `EXECUTION_APPROVAL` | `FIELD_EGRESS_APPROVAL` |
| 허용 행위 | `apply-option-b`, `verify-boundary-negatives`, `collector-append` (`field-egress-probe` **금지**) | `field-egress-probe` **만** (`apply-option-b` **금지**) |
| 외부 목적지 | 없음(외부 연결 0) | **`chatgpt.com:443` TCP 1개만** |
| 모델/유료/자격증명 | 0 / 0 / 0 | `model_requests=0`, `paid_usage_microusd=0`, `credential_accesses=0` |
| HK가 채울 자리표시자 | `decision_id`(`HK-DEC-PENDING-A`), `issued_at`/`valid_from`/`valid_until`(`PENDING_HK_*`), `target_host`·`execution_host`·`approved_hosts`(`PENDING-MEASURED-HOST-ID`), `target_commit`(40×`0`) | 동일 (`HK-DEC-PENDING-B` 등) |

두 템플릿은 `02-SCRIPTS-PATCHED/hk-decision.schema.json`(`$schema` `iaas.hk_decision.schema.4`)을 **그대로(무수정)** 통과한다. `approved_probe_script_sha256`·`approved_probe_policy_sha256`·`target_manifest_sha256`은 이 패키지의 실제 파일 해시로 이미 채워져 있다(아래 §4 표). 서명 전 HK가 바꾸는 것은 자리표시자 값뿐이며, 실제 서명·소비는 이 패키지에서 하지 않았다.

## 2. 확정 목적지와 최소 허용 범위 (HK `[#187418]` ① + R1-PATCH 상한 실제 집행)

| 항목 | 값 |
|---|---|
| 승인 목적지 | **`chatgpt.com`**, `protocol=tcp`, `port=443` **1개만** |
| 승인 프로토콜/포트 | `["tcp"]` / `[443]` |
| 그 외 도메인·IP·포트 | 전부 비승인 (nft 기본 거부, loopback 차단 유지) |
| DNS 범위 | `PINNED_HOSTS_ONLY` — 관측값으로만 증거화(`HOSTS_PINNED`+`DNS_BLOCKED`+resolv.conf 미존재 확인 시에만 `OBSERVED_PINNED_ONLY`) |
| 요청 형태 | `GET /` **정확히 1회**, 리다이렉트 미추종, 인증·쿠키·본문·자동재시도 **0** |
| 상한 **실제 집행** (R1-B03) | `max_connection_attempts=6`, `max_transfer_bytes=262144`, `max_elapsed_seconds=600`, `max_http_requests=1`, `automatic_retry_count=0` |
| 상한 집행 지점 | ① 승인 목적지 연결 시도는 `max_connection_attempts` 회까지만(초과 시 연결 시도 전 `LIMIT_EXCEEDED:max_connection_attempts`) ② 계수 프로브가 모든 TCP 페이로드 바이트(TLS 핸드셰이크+HTTP) 양방향을 중계·계수하며 `max_transfer_bytes`에서 즉시 중단(`TRANSFER_LIMIT_EXCEEDED`) ③ 전체 `max_elapsed_seconds` 기한(프로브 남은 시간 = 기한−경과) 도달 시 즉시 중단(`ELAPSED_LIMIT_EXCEEDED`) ④ HTTP 요청 1회·재시도 0. 초과·미집행은 모두 상위 `overall=FAIL`, `field_egress_technical_result=NOT_VERIFIED`, `limit_enforcement=LIMIT_EXCEEDED:*` |
| 통제 증거 기준 | DNS·정책 유지·피어 핀은 **고정 성공값 없이 관측값**만 기록. 관측 불가/불일치는 `NOT_VERIFIED`(R1-B02) |
| 롤백·보존 | `EXISTING_ROLLBACK_AND_EVIDENCE_PRESERVATION_CONTRACT_UNCHANGED` |

## 3. 실행 호스트·환경·대상 (서명 시 고정)

| 항목 | 서명 시 고정 규칙 |
|---|---|
| 실행 호스트 | `iaas-osval-01`(비-DART 폐기 가능 검증 VM). `target.target_host`·`field_egress_scope.execution_host`·`decision_scope.approved_hosts`는 서명 시점 실측 `iaas-host-v1-<sha256(/etc/machine-id) 상위 32 hex>`와 정확히 일치해야 한다(템플릿 자리표시자 `PENDING-MEASURED-HOST-ID`). |
| 환경 등급 | `NON_DART_DISPOSABLE_VALIDATION` 명시 지정 |
| 대상 버전 | `target.target_commit` = 이 패키지가 검증한 커밋, `target.target_manifest_sha256` = **`dd1024faa3ef633473b95428208ff4826a3b4e17464c7fa9a286837c7c2104b3`** |
| 패키지명(`target.package`) | `IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH` |
| 유효 시간창 | 서명 시 `valid_from`~`valid_until`(예: 발급 후 2시간 이내, 단일 실행 1회). 결정 B 소비 시 기록되고, **probe 시작 시점(claim)에 수집기가 root 전용 소비 기록·고정 egress 컨텍스트와 대조해 창을 다시 검사**한다(만료 시 `PROBE_CLAIM_APPROVAL_WINDOW_EXPIRED`). |
| `option` | `option-b` (고정) |

## 4. 패키지 기준 확정 해시 (서명 전 재계산 불필요 — 이 패키지 그대로 서명 시)

| 필드 | 값 | 의미 |
|---|---|---|
| `target.target_manifest_sha256` | `dd1024faa3ef633473b95428208ff4826a3b4e17464c7fa9a286837c7c2104b3` | `02-SCRIPTS-PATCHED/ARTIFACT-MANIFEST.sha256` 파일 sha256(10개 설치 산출물 해시 목록) |
| `approved_probe_script_sha256` | `caf12dacf9be12a79e04fda13dd54811635d101051be20586a24d25d39093627` | 설치된 계수 프로브 스크립트(= `02-SCRIPTS-PATCHED/verify-boundary-negatives.sh`) 파일 sha256. 실행 직전 스크립트가 자기 파일을 재측정해 이 값과 다르면 연결 전 rc15 `E_PROBE_SCRIPT_SHA_MISMATCH` |
| `approved_probe_policy_sha256` (= 목적지 정책 sha) | `a4d90577628b6a90f30cf2113760c9bbea3cd32653c988febdc3aed42b0fb5dd` | `02-SCRIPTS-PATCHED/field-egress-probe-policy.json`(목적지·프로토콜·포트·DNS범위·상한 5종)의 canonical JSON sha256. 검증기·보고서·수집기·결속기가 재계산해 대조 |
| `hk-decision.schema.json` | `fd559ec6f592b05f3382a49db5b0e09e88a4a8395bbbce1d473f492fb68ef34a` | `$schema` `iaas.hk_decision.schema.4` |
| `04-GOVERNED-LEDGER-BINDING/iaas-governed-bind.py` | `4f51df29552c3af430d8278558fec2a2b4f53361846f0287893f5b18e7eeaa44` | 결속기 |

## 5. 승인 후 실행 순서 (승인 없이는 어느 단계도 실행하지 않음)

1. **(HK 서명·발급)** 두 템플릿의 자리표시자를 채워 결정 A·B를 각각 서명 파일로 발급. `approval_issued=true` 전에는 2~7을 실행하지 않는다.
2. **설치(결정 A)**: `apply-option-b --execute …`. 성공 시 `/etc/iaas/execution-context.json`(APPLIED 컨텍스트)과 `prestate/apply-report-<EXEC>.json`이 남는다.
3. **결정 B 소비**: `verify-hk-decision.sh --decision-type FIELD_EGRESS_APPROVAL --action-required field-egress-probe … --consume --execution-id <EXEC-FE-…> --egress-context-out /etc/iaas/egress-approval-context.json`. 소비 레코드(`verified_action=field-egress-probe`)와 고정 경로 egress 컨텍스트(`valid_from/valid_until/max_http_requests/automatic_retry_count/approved_probe_policy_sha256` 포함)가 게시된다. 재소비 rc14.
4. **FIELD-EGRESS 검증(1회)**: `verify-boundary-negatives.sh --mode option-b --stage field-egress --approved-host chatgpt.com --approved-port 443 --environment-class NON_DART_DISPOSABLE_VALIDATION --run-id <RUN> --evidence-out <EVIDENCE> --report <REPORT> --results <NDJSON>`. 스크립트는 연결 전에 (a) 스크립트·정책 sha를 실측하고 (b) `sudo -n iaas-collector probe-claim <case> <claim>`으로 **단일 실행 시작을 원자적으로 획득**한다. 같은 소비 결정 B로 두 번째/병렬 시작은 `E_PROBE_SINGLE_EXECUTION`(rc15)로 연결 0회 거부된다. 원본 26검사는 비-DART 고유 2건 FAIL 포함 **24P/2F FAIL 보존**, `PASS_REAL_EGRESS_SCOPE_ONLY`는 통제 관측 증거·상한 집행이 모두 확인될 때만. 종료 시 `probe-finish`로 상태를 `PROBE_STARTED → PROBE_FINISHED`(`outcome`: `PROBE_COMPLETED_REPORT_GENERATED` / `PROBE_ABORTED_LIMIT_EXCEEDED` / `PROBE_ABORTED_AGGREGATION_FAILED` / `PROBE_ABORTED_REPORT_CROSSCHECK_FAILED`)로 닫는다.
5. **결속·원장 기록**: `iaas-governed-bind.py --report <REPORT> --case-id IAAS-FIELD-ENV-BOUNDARY-01 --decision-id <결정 B id> --decision-file <결정 B 서명 파일> --raw-results <results.ndjson> --event-id <EVT> --result-out …`. `probe-executions/<EXEC-FE>.state.json`이 `PROBE_FINISHED`이고 실행에 결속됐는지 검증한다. 같은 field-egress 실행의 **다른 관측 보고서**도 `EVIDENCE_EXECUTION_CONTEXT_DUPLICATE`로 거부된다.
6. **확인**: `append_state=APPEND_CONFIRMED`, `append_commit_state=CONFIRMED`, `append_invoked=true`, `durability_verified`, `record_observed`, `ledger_chain_verified`, `verify.ok=true`, `head.head_sha256==ledger_head_sha256_after`, `scoped_technical_classification`, `independent_pass_promoted=false`, `production_boundary_accepted=false`. append가 호출됐는데 원장이 안정 불변으로 미기록이면 `APPEND_NOT_COMMITTED_AFTER_INVOCATION`/`NOT_COMMITTED`(사전 거부 `APPEND_NOT_ATTEMPTED`와 구별), 기록 관측+동기화 오류면 `APPEND_CONFIRMED`+`durability_verified=false`+`recovery_required=true`(원 오류 보존), 원장 판독 불가/부분 기록이면 `APPEND_OUTCOME_UNCERTAIN`/`UNKNOWN`이다. 어떤 경우도 자동 재append 없다(`auto_reappend_allowed=false`).
7. **정지·보고**: 승인 1회·probe 1회·원장 이벤트 1건으로 종료한다.

## 6. 이 승인이 하지 않는 것 (경계 고정)

- 모델 호출·OpenAI/타사 API 사용·과금(`$0`, `model_requests=0`, `paid_usage_microusd=0`).
- 실제 자격증명·쿠키·토큰·브라우저 프로필·CLI 인증 사본 접근·이동.
- `chatgpt.com:443` 외 어떤 도메인·IP·포트로의 연결.
- `dart2`·DART 서비스 호스트·운영 자원 변경, GitHub/공개 저장소 게시.
- FIELD-PILOT(`GF-P01~04`), REAL-663, HK-D7, IN-4 자동 충족 주장.
- 원본 26검사 결과의 변경·PASS 승격.

## 7. HK 결정란 (서명 시 기입)

- [ ] 결정 A 템플릿 채움·발급: `decision_id`: ____________ · `target_host`: ____________ · `valid_from/until`(UTC): ____________ ~ ____________
- [ ] 결정 B 템플릿 채움·발급: `decision_id`: ____________ · `valid_from/valid_until`(UTC): ____________ ~ ____________
- [ ] 목적지 최소 허용 확정: `chatgpt.com:443` tcp 1개만 · 모델 호출 0회 (HK `[#187418]` ① 재확인)
- [ ] 상한 확정: connection ≤ 6 / transfer ≤ 262144 B / elapsed ≤ 600 s / http ≤ 1 / retry 0 (기본값 그대로 또는 변경)
- [ ] 해시 확정 또는 변경 시 재계산(§4) · 환경 등급 `NON_DART_DISPOSABLE_VALIDATION` 지정 확정
- [ ] 서명 후 `approval_issued=true` · §0 플래그 갱신
