# 06 — HK FIELD-EGRESS 승인 카드 (완성본 초안) — `IAAS-FIELD-EGRESS-EXEC-READY-R1`

> **상태: 초안 완성본 / 실제 서명·승인 발급 아님. `approval_issued=false`.**
> 이 문서는 HK가 `[#187418]` ①번으로 확정한 목적지(`chatgpt.com:443`만 최소 허용, 모델 호출 0회)를 반영해 서명 가능한 수준까지 필드를 채운 **승인 카드 완성본**이다. 이 패키지에는 어떤 결정 파일·서명·소비 기록도 생성·게시되지 않았다(오프라인·무호출·`$0`).
>
> 기준 문구: **"안전 경계 유지 + 비차단 분리 + 실가동 최단 경로"**

## 0. 승인 상태 플래그 (기계 판독용)

```json
{
  "schema": "iaas.hk_field_egress_approval_card.1",
  "case_id": "IAAS-FIELD-EGRESS-EXEC-READY-R1",
  "approval_issued": false,
  "field_egress_authorized": false,
  "destination_authorized": false,
  "apply_authorized_by_this_card": false,
  "model_requests_authorized": 0,
  "paid_usage_microusd_authorized": 0,
  "credential_access_authorized": 0,
  "card_is_signed_decision_file": false,
  "source_decision_reference": "HK #187418 ① (chatgpt.com:443 최소 허용, 모델 호출 0회)",
  "previous_consumed_decisions_reusable": false
}
```

- 이 카드의 어떤 필드도 이미 발급된 승인이 아니다. HK가 아래 §4/§5의 **두 개의 서로 다른 결정**을 각각 서명·발급하고 해당 `decision_id`를 소비해야 효력이 생긴다.
- R6~R9 합성 검증에서 소비된 결정(`HK-DEC-20270102-2000` 등)은 **재사용 금지**(`single_use=true`, 이미 소비됨). 새 `decision_id`를 발급한다.
- `decision_type`은 반드시 `FIELD_EGRESS_APPROVAL`(신규, 스키마 `iaas.hk_decision.schema.4`)이며 `EXECUTION_APPROVAL`로 대체할 수 없다(양방향 분리, `verify-hk-decision.sh` rc11).

## 1. 승인 단위 분리 (APPLY ≠ FIELD-EGRESS)

| 구분 | 결정 A — `EXECUTION_APPROVAL` | 결정 B — `FIELD_EGRESS_APPROVAL` (신규) |
|---|---|---|
| 결정 유형 | `EXECUTION_APPROVAL` | `FIELD_EGRESS_APPROVAL` |
| 허용 행위 | `apply-option-b` (+ 필요 시 `verify-boundary-negatives`, `collector-append`는 별도 규칙) | `field-egress-probe` **만** |
| 필수 `allowed_actions` | `["apply-option-b"]` (또는 기존 카드 그대로) | `["field-egress-probe"]` — `apply-option-b` 포함 금지 |
| 대상 | 설치(apply-option-b) 및 build 단계 24검사 | 설치 완료된 동일 commit/manifest 위에서의 **외부 1개 목적지 도달성 증명 1회** |
| 외부 목적지 | 없음(외부 연결 0) | **`chatgpt.com:443` TCP만** |
| 모델/유료 호출 | 0 | `model_requests=0`, `paid_usage_microusd=0` |
| 자격증명 접근 | 0 | `credential_accesses=0` (쿠키·토큰·프록시 인증·브라우저 프로필 0) |
| 결속 소비 레코드 | `verified_action=apply-option-b` → build 보고서(binder stage=build) | `verified_action=field-egress-probe` → field-egress 보고서(binder stage=field-egress, `--decision-file`) |
| 결속 대상 | apply report `apply-report-<EXEC>.json` | `installation_ref`(APPLIED apply report) + egress context |

결정 B 하나만으로 apply·rollback·26검사 PASS 승격·모델 호출·다른 호스트/포트 접근을 할 수 없다. 결정 A에는 egress 컨텍스트를 발급할 수 없다(`--egress-context-out` rc2 `ARG_INVALID`).

## 2. 확정 목적지와 최소 허용 범위 (HK `[#187418]` ①)

| 항목 | 값 |
|---|---|
| 승인 목적지 | **`chatgpt.com`**, `protocol=tcp`, `port=443` **1개만** |
| 승인 프로토콜/포트 | `["tcp"]` / `[443]` |
| 그 외 도메인·IP·포트 | **전부 비승인** (nft 기본 거부 유지, loopback 차단 유지) |
| DNS 범위 | `PINNED_HOSTS_ONLY` — 샌드박스 밖 임의 질의 0, 승인 호스트만 `/etc/hosts` 고정, 비승인 도메인 해석 금지·차단 |
| 요청 형태 | `GET /` 1회 계열 probe(리다이렉트 미추종, 인증·쿠키·본문·재시도 0) |
| 모델 호출 | **0회** (OpenAI/타사 API 요청·결제 0) |
| 전송·시간 상한(제안, HK 확정) | `max_connection_attempts=6`, `max_transfer_bytes=262144`(256 KiB), `max_elapsed_seconds=600` |
| 자격증명 | `credential_accesses=0` |
| 유료 사용 | `paid_usage_microusd=0` |
| 롤백·보존 | `EXISTING_ROLLBACK_AND_EVIDENCE_PRESERVATION_CONTRACT_UNCHANGED` (기존 G-FIELD-01/GF-R01 계약 그대로) |

`approved_hosts`는 **실행 호스트 전용**이다. `chatgpt.com`을 `approved_hosts`에 넣어 실행 호스트 검사를 우회할 수 없다(목적지는 `field_egress_scope.approved_egress_destinations`에만 기재). `approved_hosts=[<실행 호스트>]` 유지.

## 3. 실행 호스트·환경·대상 (서명 시 고정)

| 항목 | 서명 시 고정 규칙 |
|---|---|
| 실행 호스트 | `iaas-osval-01` (비-DART 폐기 가능 검증 VM). 결정의 `target.target_host` 및 `field_egress_scope.execution_host`는 서명 시점 실측 호스트 식별자 `iaas-host-v1-<sha256(/etc/machine-id) 상위 32 hex>`와 정확히 일치해야 한다(`<MEASURED_HOST_ID_AT_SIGNING>` — 초안에는 원문 미기재). |
| 환경 등급 | `NON_DART_DISPOSABLE_VALIDATION` **명시 지정**(HK 결정 사항). DART 가동 호스트(`dart2` 등)·운영 호스트는 승인 대상 아님. |
| 대상 버전 | `target.target_commit` = 이 패키지가 검증한 `TEST_COMMIT` 값, `target.target_manifest_sha256` = 이 패키지 설치 산출물 manifest sha256 **`6c56cd88da90cbdd178d758369863a8ab7c82c891d09dec3bade3ce51e0c2fe0`**. |
| 패키지명 | `IAAS-FIELD-EGRESS-EXEC-READY-R1` |
| 유효 시간창(제안) | 서명 시 `valid_from`~`valid_until`(예: 발급 후 2시간 이내, 단일 실행 1회). probe 시작·종료가 소비 시각 이후·유효창 이내·`max_elapsed_seconds` 이내여야 한다. |
| `option` | `option-b` (고정) |

## 4. 결정 B 초안 본문 (`FIELD_EGRESS_APPROVAL`) — 서명 대기

`decision_id`: `<HK 신규 발급, 예: HK-DEC-20270102-<NNNN>>` · `action=ISSUE` · `authority=HK` · `issued_by_non_hk=false` · `revoked=false` · `single_use=true`

```json
{
  "decision_type": "FIELD_EGRESS_APPROVAL",
  "case_id": "IAAS-FIELD-EGRESS-EXEC-READY-R1",
  "target": {
    "option": "option-b",
    "target_host": "<MEASURED_HOST_ID_AT_SIGNING>",
    "target_commit": "<TEST_COMMIT of this package>",
    "target_manifest_sha256": "6c56cd88da90cbdd178d758369863a8ab7c82c891d09dec3bade3ce51e0c2fe0"
  },
  "decision_scope": {
    "option": "option-b",
    "allowed_actions": ["field-egress-probe"],
    "approved_hosts": ["<MEASURED_HOST_ID_AT_SIGNING>"],
    "execution_limits": { "동일 DEFAULT_LIMITS 유지 (외부 호출 한도 아님)" : "기존 결정 A와 동일 형식" },
    "field_egress_scope": {
      "execution_host": "<MEASURED_HOST_ID_AT_SIGNING>",
      "allowed_action": "field-egress-probe",
      "approved_egress_destinations": [
        { "host": "chatgpt.com", "protocol": "tcp", "port": 443 }
      ],
      "approved_protocols": ["tcp"],
      "approved_ports": [443],
      "approved_probe_policy_sha256": "<PROBE_POLICY_SHA>",
      "approved_probe_script_sha256": "1e05e3c467c78334599adc8487399b2c86d38361637b86e4a4d1b6dda05dd00d",
      "max_connection_attempts": 6,
      "max_transfer_bytes": 262144,
      "max_elapsed_seconds": 600,
      "dns_resolution_scope": "PINNED_HOSTS_ONLY",
      "credential_accesses": 0,
      "model_requests": 0,
      "paid_usage_microusd": 0,
      "rollback_and_preservation_scope": "EXISTING_ROLLBACK_AND_EVIDENCE_PRESERVATION_CONTRACT_UNCHANGED"
    }
  }
}
```

서명 전 확정할 후보 해시(이 패키지 산출물 기준, HK가 위 필드를 그대로 서명할 경우의 값):

| 필드 | 값 | 의미 |
|---|---|---|
| `approved_probe_script_sha256` | `1e05e3c467c78334599adc8487399b2c86d38361637b86e4a4d1b6dda05dd00d` | 설치된 `iaas-verify-boundary-negatives`(=이 패키지 `verify-boundary-negatives.sh`) 파일 sha256 |
| 목적지 정책 sha (`approved_destination_policy_sha256`, 검증기·보고서·수집기가 재계산) | `6b5e2c035e00f596d1df634d2f77949a702da8f8d5c293b483a90360b8a69ede` | `field_egress_scope`의 목적지·프로토콜·포트·DNS범위·상한 7필드 canonical JSON sha256 |
| `approved_probe_policy_sha256` 후보 | `ca254154c96a9416ef6450677d23cb1d73b5eeba04456feca2d03a117ed5db24` | probe 정책 문서(`GET /`, 인증/쿠키/본문/리다이렉트/재시도 0, TLS 시스템 신뢰+호스트명 검증, 응답 256 KiB 상한, 목적지 `chatgpt.com:443`) canonical sha256 |

- 위 세 해시와 상한·시간창은 **제안값**이다. HK가 값을 바꾸면 해당 해시도 다시 계산해 서명해야 한다(검증기가 결정 본문에서 재계산하므로 불일치 시 rc11/rc4).
- 결정 A(`EXECUTION_APPROVAL`)는 기존 카드 형식 그대로 별도 발급한다. 이미 `APPLIED` 상태인 설치를 재사용할 경우에도 소비 기록·apply report는 새 실행 ID로 남겨야 하며, 결정 B는 `installation_ref`로 그 APPLIED apply report에 결속된다.

## 5. 승인 후 실행 순서 (승인 없이는 어느 단계도 실행하지 않음)

1. **(HK 서명·발급)** 결정 A(설치·build용, 해당 시)와 결정 B(FIELD-EGRESS)를 각각 서명 파일로 발급. `approval_issued=true`가 되기 전에는 2~7을 실행하지 않는다.
2. **설치(선행, 결정 A)**: 기존 카드 명령대로 `apply-option-b --execute …`. 성공 시 `/etc/iaas/execution-context.json`(APPLIED 실행 컨텍스트)이 root:root 0644로 게시되고 `prestate/apply-report-<EXEC>.json`이 남는다.
3. **결정 B 소비**: `verify-hk-decision.sh --decision-type FIELD_EGRESS_APPROVAL --action-required field-egress-probe … --consume --execution-id <EXEC-FE-…> --egress-context-out /etc/iaas/egress-approval-context.json`. 성공 시 소비 레코드(`verified_action=field-egress-probe`)와 고정 경로 egress 컨텍스트가 생성된다. 재소비는 rc14.
4. **FIELD-EGRESS 검증**: `verify-boundary-negatives.sh --mode option-b --stage field-egress --approved-host chatgpt.com --approved-port 443 --environment-class NON_DART_DISPOSABLE_VALIDATION --execution-context /etc/iaas/execution-context.json --egress-context /etc/iaas/egress-approval-context.json --run-id <RUN> --evidence-out <EVIDENCE> --report <REPORT>`. 원본 26검사는 비-DART 환경 고유 2건 FAIL을 포함해 **24P/2F FAIL로 보존**되고, 별도 `field_egress_technical_result`가 통제 증거 검증 시에만 `PASS_REAL_EGRESS_SCOPE_ONLY`가 된다(스크립트 종료코드는 raw FAIL대로 비0).
5. **결속·원장 기록**: `iaas-governed-bind.py --report <REPORT> --decision-id <결정 B id> --decision-file <결정 B 서명 파일> --package IAAS-FIELD-EGRESS-EXEC-READY-R1 --raw-results <results.ndjson> --event-id <EVT> --result-out /var/lib/iaas-evidence/governed-bind/<name>.json`.
6. **확인**: 결과 JSON의 `append_state=APPEND_CONFIRMED`, `verify.ok=true`, `head.head_sha256==ledger_head_sha256_after`, `evidence_extract.record_seq`, `scoped_technical_classification`, `independent_pass_promoted=false`, `production_boundary_accepted=false`, `approval_consumption`을 확인한다.
7. **정지·보고**: 승인 1회·probe 1회·원장 이벤트 1건으로 종료한다. 실패·불확실(`APPEND_OUTCOME_UNCERTAIN`/`APPEND_CONFIRMED`인데 verify 실패) 시 자동 재시도·재append 없이 원장·증거를 보존한 채 보고한다.

## 6. 이 승인이 하지 않는 것 (경계 고정)

- 모델 호출·OpenAI/타사 API 사용·과금(`$0`, `model_requests=0`, `paid_usage_microusd=0`).
- 실제 자격증명·쿠키·토큰·브라우저 프로필·CLI 인증 사본 접근·이동.
- `chatgpt.com:443` 외 어떤 도메인·IP·포트로의 연결(리다이렉트 추종·추가 도메인·DNS 범위 확장 0).
- `dart2`·DART 서비스 호스트·운영 자원 변경, GitHub/공개 저장소 게시.
- FIELD-PILOT(`GF-P01~04`), REAL-663, HK-D7, IN-4 자동 충족 주장.
- 원본 26검사 결과의 변경·PASS 승격·`independent_pass_promoted=true`·`production_boundary_accepted=true`.

## 7. HK 결정란 (서명 시 기입)

- [ ] 결정 A(`EXECUTION_APPROVAL`) 발급 여부: 신규 발급 / 기존 APPLIED 상태·apply report 재사용(새 실행 ID) — `decision_id`: ____________
- [ ] 결정 B(`FIELD_EGRESS_APPROVAL`) 발급: `decision_id`: ____________ · `valid_from`/`valid_until`(UTC): ____________ ~ ____________
- [ ] 목적지 최소 허용 확정: `chatgpt.com:443` tcp 1개만 · 모델 호출 0회 (HK `[#187418]` ① 재확인)
- [ ] 상한 확정: connection ≤ ___ / transfer ≤ ___ B / elapsed ≤ ___ s / DNS `PINNED_HOSTS_ONLY`
- [ ] `approved_probe_script_sha256` / `approved_probe_policy_sha256` 후보값 확정 또는 변경(변경 시 해시 재계산)
- [ ] 환경 등급 `NON_DART_DISPOSABLE_VALIDATION` 지정 확정
- [ ] 서명 후 `approval_issued=true` · 이 카드 §0 플래그 갱신
