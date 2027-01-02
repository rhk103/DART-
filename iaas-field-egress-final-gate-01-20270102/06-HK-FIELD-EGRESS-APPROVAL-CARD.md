# 06 — HK FIELD-EGRESS 승인 카드 + 서명 가능한 결정 템플릿 (FINAL-GATE-01) — 작업 `IAAS-FIELD-EGRESS-FINAL-GATE-01`

> **상태: 초안 완성본 / 실제 서명·승인 발급 아님. `approval_issued=false`.** 이 패키지에는 어떤 실제 결정 파일·서명·소비 기록도 생성·게시되지 않았다(오프라인·무호출·`$0`). 테스트 하네스가 임시 키로 만든 합성 결정은 테스트 임시 디렉터리와 함께 삭제된다.
>
> 기준선: `IAAS-FIELD-EGRESS-EXEC-READY-R1-PATCH`(게시 커밋 `a9f89f6d093cfcb1079cdd5ed9a028112a3b9f1b`) → Astra v14.50 `PATCH-G01`·`PATCH-G02` 최종 통합 보완.
> 기준 문구: **"안전 경계 유지 + 비차단 분리 + 실가동 최단 경로"**

## 0. 승인 상태 플래그 (기계 판독용)

```json
{
  "schema": "iaas.hk_field_egress_approval_card.1",
  "case_id": "IAAS-FIELD-ENV-BOUNDARY-01",
  "work_id": "IAAS-FIELD-EGRESS-FINAL-GATE-01",
  "approval_issued": false,
  "field_egress_authorized": false,
  "destination_authorized": false,
  "apply_authorized_by_this_card": false,
  "model_requests_authorized": 0,
  "paid_usage_microusd_authorized": 0,
  "credential_access_authorized": 0,
  "card_is_signed_decision_file": false,
  "source_decision_reference": "HK #187418 ① (chatgpt.com:443 최소 허용, 모델 호출 0회) + [#187697] ① (R1-PATCH 승인) + v14.50 FINAL-GATE-01 보완",
  "previous_consumed_decisions_reusable": false
}
```

## 0-1. 식별자 역할 분리

| 값 | 의미 | 값 |
|---|---|---|
| **`case_id` (governed)** | 승인 카드·서명 결정·보고서·결속기·수집기·소비 기록·egress 컨텍스트가 모두 공유하는 **하나의 지배 케이스 ID** | `IAAS-FIELD-ENV-BOUNDARY-01` |
| `work_id` / `package_id` | 이번 작업·패키지 이름(보고서 `work_id`/`package_id`, 결정 `target.package`) | `IAAS-FIELD-EGRESS-FINAL-GATE-01` |
| (폐기) 구 카드 케이스 표기 | `IAAS-FIELD-EGRESS-EXEC-READY-R1`은 어떤 결정·보고서의 `case_id`로도 쓰지 않는다(rc4/rc3 거부). | 사용 금지 |

## 1. 승인 단위 분리 (APPLY ≠ FIELD-EGRESS) — 두 개의 unsigned 템플릿

| 구분 | 결정 A 템플릿 | 결정 B 템플릿 |
|---|---|---|
| 파일 | `06-DECISION-A-APPLY-TEMPLATE.unsigned.json` | `06-DECISION-B-FIELD-EGRESS-TEMPLATE.unsigned.json` |
| `decision_type` | `EXECUTION_APPROVAL` | `FIELD_EGRESS_APPROVAL` |
| 허용 행위 | `apply-option-b`, `verify-boundary-negatives`, `collector-append` (`field-egress-probe` **금지**) | `field-egress-probe` **만** (`apply-option-b`·`verify-boundary-negatives`·`collector-append` **금지**) |
| 외부 목적지 | 없음(외부 연결 0) | **`chatgpt.com:443` TCP 1개만** |
| 모델/유료/자격증명 | 0 / 0 / 0 | `model_requests=0`, `paid_usage_microusd=0`, `credential_accesses=0` |
| HK가 채울 자리표시자 | `decision_id`(`HK-DEC-PENDING-A`), `issued_at`/`valid_from`/`valid_until`(`PENDING_HK_*`), `target_host`·`execution_host`·`approved_hosts`(`PENDING-MEASURED-HOST-ID`), `target_commit`(40×`0`), 실제 HK 서명 | 동일 (`HK-DEC-PENDING-B` 등) |

두 템플릿은 `02-SCRIPTS-PATCHED/hk-decision.schema.json`(`$schema` `iaas.hk_decision.schema.4`, 무수정)을 그대로 통과한다. `approved_probe_script_sha256`·`approved_probe_policy_sha256`·`target_manifest_sha256`은 이 패키지의 실제 파일 해시로 이미 채워져 있다(§4).

### 1-1. 결정 A/B 보조 행위별 승인 근거 (PATCH-G01-6)

| 행위 | 승인 근거 | 범위 |
|---|---|---|
| `apply-option-b` (설치·빈 기본차단 nft init·execution-context) | 결정 A | 외부 연결 0. allowlist 템플릿은 빈 목록 → 외부 허용 주소 없음. |
| 기본 외부 차단 상태 확인(`iaas-egress-allow verify/status`) | 결정 A(설치·검증 보조, 읽기 전용) | 상태 관측만. |
| 결정 B 검증·단일 소비(`verify-hk-decision --consume`) | 결정 B(단일 사용) | 소비 기록 1회·고정 egress 컨텍스트 게시. |
| 목적지 준비·정책 적용/검증(`iaas-egress-allow prepare`) | 결정 B의 `field-egress-probe` 준비 단계 | 소비된 결정 B 컨텍스트의 승인 호스트(tcp/443)만. 실패 시 기본 차단 유지. |
| 계수 프로브 1회(`verify-boundary-negatives --stage field-egress`) | 결정 B `field-egress-probe` | 승인 목적지 연결 시도 ≤6, 전송 ≤262144 B(계수 페이로드), 경과 ≤600 s, `GET /` 1회, 재시도 0. |
| `probe-claim`/`probe-finish`/`probe-state` | 결정 B의 단일 실행·종료 결속 보조 | 보호 상태 1회 전이, 최소 필드 조회, 고정 접수 영역 입력 파일만. |
| 원장 결속·기록(`iaas-governed-bind.py` → `collector-append`) | **결정 A** `collector-append` | 원장 이벤트 1건 append/verify/head/readback. 결정 B는 `collector-append` 금지. 자동 재append 없음. |
| `iaas-egress-allow restore` | 결정 B `rollback_and_preservation_scope=EXISTING_ROLLBACK_AND_EVIDENCE_PRESERVATION_CONTRACT_UNCHANGED` + 권한 축소 방향만 | 승인 집합 제거·빈 설정·구조 검증·복원 증거 보존. |
| 기존 rollback/증거 보존 | 기존 계약 무변경(`rollback.sh` 바이트 동일) | 기준선 그대로. |

## 2. 확정 목적지와 최소 허용 범위 (HK `[#187418]` ① 승계)

| 항목 | 값 |
|---|---|
| 승인 목적지 | **`chatgpt.com`**, `protocol=tcp`, `port=443` **1개만** |
| 승인 프로토콜/포트 | `["tcp"]` / `[443]` |
| 그 외 도메인·IP·포트 | 전부 비승인 (nft 기본 거부, loopback 차단 유지) |
| DNS 범위 | `PINNED_HOSTS_ONLY` — **sandbox**는 resolver 미제공·승인 hosts 핀(`HOSTS_PINNED`/`DNS_BLOCKED`/resolv.conf 미존재 관측 시에만 `OBSERVED_PINNED_ONLY`). **host 측 주소 확보**는 소비된 결정 B의 승인 호스트에 한정한 host resolver(`getent`)이며, sandbox DNS 차단은 host 측 외부 DNS 요청 수 0을 뜻하지 않는다(`host_side_external_dns_request_count=NOT_MEASURED_AND_NOT_CLAIMED`). 미승인 호스트 DNS·목적지 확대 금지. |
| 요청 형태 | `GET /` **정확히 1회**, 리다이렉트 미추종, 인증·쿠키·본문·자동재시도 **0** |
| 상한 **실제 집행** | `max_connection_attempts=6`, `max_transfer_bytes=262144`, `max_elapsed_seconds=600`, `max_http_requests=1`, `automatic_retry_count=0` |
| 상한 **계측·집행 범위** | **`262,144 B`는 계수 프로브가 중계·계수하는 양방향 TCP 페이로드(TLS 핸드셰이크+HTTP, IP/TCP 헤더 제외) 상한**이다. VM NIC 전체 바이트(헤더·재전송·다른 uid 트래픽)는 제한·계측 대상이 아니다(`vm_nic_total_bytes_scope=VM_NIC_TOTAL_BYTES_NOT_LIMITED_NOT_MEASURED`). 최초 TCP 도달성 검사(연결 시도 #1)는 연결 시도 상한만 소비하고 애플리케이션 페이로드 0으로 전송량에 산입하지 않으며, 계수 프로브(연결 시도 #2, `probe_connection_attempts=1`)가 전송·HTTP 상한을 집행한다. 전체 상한은 축소하지 않았다. |
| 통제 증거 기준 | DNS·정책 유지·피어 핀은 고정 성공값 없이 관측값만 기록. 관측 불가/불일치는 `NOT_VERIFIED`. |
| 롤백·보존 | `EXISTING_ROLLBACK_AND_EVIDENCE_PRESERVATION_CONTRACT_UNCHANGED` + 종료 후 `restore` 기본 차단 복원·증거 보존(§5). |

## 3. 실행 호스트·환경·대상 (서명 시 고정)

| 항목 | 서명 시 고정 규칙 |
|---|---|
| 실행 호스트 | `iaas-osval-01`(비-DART 폐기 가능 검증 VM). `target.target_host`·`field_egress_scope.execution_host`·`decision_scope.approved_hosts`는 서명 시점 실측 `iaas-host-v1-<sha256(/etc/machine-id) 상위 32 hex>`와 정확히 일치해야 한다(템플릿 자리표시자 `PENDING-MEASURED-HOST-ID`). |
| 환경 등급 | `NON_DART_DISPOSABLE_VALIDATION` 명시 지정 |
| 대상 버전 | `target.target_commit` = 실제 실행 대상 커밋(40 hex), `target.target_manifest_sha256` = `02-SCRIPTS-PATCHED/ARTIFACT-MANIFEST.sha256` 파일 sha256 **`e838c3d6c1b46f410cc2b95e1e37c1b9443c2d8d0b4acd0db801879abf7c28b2`** |
| 패키지명(`target.package`) | `IAAS-FIELD-EGRESS-FINAL-GATE-01` |
| 유효 시간창 | 서명 시 `valid_from`~`valid_until`(예: 발급 후 2시간 이내, 단일 실행 1회). 결정 B 소비 시 기록되고, probe 시작 시점(claim)에 수집기가 root 전용 소비 기록·고정 egress 컨텍스트와 대조해 창을 다시 검사한다(만료 시 rc15 `E_PROBE_APPROVAL_WINDOW_EXPIRED` / collector rc9 `PROBE_CLAIM_APPROVAL_WINDOW_EXPIRED`). |
| `option` | `option-b` (고정) |

## 4. 패키지 기준 확정 해시 (서명 전 재계산 불필요 — 이 패키지 그대로 서명 시)

| 필드 | 값 | 의미 |
|---|---|---|
| `target.target_manifest_sha256` | `e838c3d6c1b46f410cc2b95e1e37c1b9443c2d8d0b4acd0db801879abf7c28b2` | `02-SCRIPTS-PATCHED/ARTIFACT-MANIFEST.sha256` 파일 sha256(10개 설치 산출물 해시 목록) |
| `approved_probe_script_sha256` | `754130822f90c5691b3b02adb0d56947e13d22c3963a496254577328424657d6` | 설치된 계수 프로브 스크립트(`verify-boundary-negatives.sh`) 파일 sha256. 실행 직전 자기 파일 재측정, 불일치 시 연결 전 rc15 `E_PROBE_SCRIPT_SHA_MISMATCH` |
| `approved_probe_policy_sha256` | `a4d90577628b6a90f30cf2113760c9bbea3cd32653c988febdc3aed42b0fb5dd` | `02-SCRIPTS-PATCHED/field-egress-probe-policy.json` canonical JSON sha256(파일 무수정). 검증기·보고서·수집기·결속기가 재계산 대조 |
| `hk-decision.schema.json` | `fd559ec6f592b05f3382a49db5b0e09e88a4a8395bbbce1d473f492fb68ef34a` | `$schema` `iaas.hk_decision.schema.4` (무수정) |
| `iaas-egress-allow.sh` | `8c1dc1cf7f225348800148b17d4d61265be9133158d31cf4950d5b7813730857` | installable (prepare/restore 추가) |
| `iaas-collector.py` | `9cf92e593314e66dc58dc6cfb74b803c5c2fe915f1f8c51fdf0ca07123da371c` | installable (G02 입력 경로·내구성·최소 필드) |
| `sudoers-iaas-audit` | `5e2fa213c0044e4d3a889e9a01a3d23c781784e1dc3e7543b4b840ac851d16d0` | installable (11개 제한 명령) |
| `04-GOVERNED-LEDGER-BINDING/iaas-governed-bind.py` | `af96d9e1f51cdd9e5e3516abaffef0a734f553b35e9a46959771e4f046bce3b3` | 결속기(설치 산출물 아님) |
| `06-DECISION-A-APPLY-TEMPLATE.unsigned.json` | `60f9e4c1b98af91ce0c4f570f0d29fb70c2e552f49030b2544e9daf227fa56d2` | 결정 A 템플릿 |
| `06-DECISION-B-FIELD-EGRESS-TEMPLATE.unsigned.json` | `63f4a545d14bb97307af32cc1706abf5a0301effb0fb2f3e7d0bb6a03561c7fe` | 결정 B 템플릿 |

- 승인 시점에도 **실제 배포 파일이 제출 기준과 일치하는지 확인하는 절차는 면제되지 않는다**(Astra §9). 실행 전 설치 호스트에서 `ARTIFACT-MANIFEST.sha256` 10/10 및 위 파일 해시·`probe script self sha`를 재측정·대조한다.
- 게시 커밋과 실행 대상 커밋은 역할이 다르다: 게시 커밋은 이 패키지의 공개 위치이며, `target.target_commit`은 실제 실행 대상 배포 커밋(40 hex)이다.

## 5. 승인 후 실행 순서 (승인 없이는 어느 단계도 실행하지 않음) — PATCH-G01 반영

```text
1. (HK 서명·발급) 두 템플릿의 자리표시자를 채워 결정 A·B를 각각 서명 파일로 발급. approval_issued=true 전에는 2~9를 실행하지 않는다.
2. 결정 A 적용: apply-option-b --execute (설치·빈 allowlist 템플릿·빈 nft 기본차단 테이블 init·sudoers·execution-context).
3. 기본 외부 통신 차단 상태 확인: allowlist 호스트 0, approved4/6 빈 집합, `sudo -n iaas-egress-allow verify` verified=yes hosts=0.
4. 결정 B 검증·단일 소비: verify-hk-decision --decision-type FIELD_EGRESS_APPROVAL --action-required field-egress-probe --consume --egress-context-out /etc/iaas/egress-approval-context.json (소비 레코드 + 고정 egress 컨텍스트 게시). 이 시점까지 외부 허용 주소 0.
5. 승인된 범위에 따른 목적지 준비: `sudo -n iaas-egress-allow prepare` — 소비된 결정 B 컨텍스트의 승인 호스트만 host 측 해석→root 소유 allowlist 설정→nft 집합 갱신·검증→준비 증거 fsync. 실패 시 기본 차단 유지·중단(rc14/rc16).
6. 정책 적용·검증: prepare 내부 verify + 이후 `verify-boundary-negatives`가 컨텍스트·스크립트/정책 sha·시간창 확인 후 prepare(멱등 refresh) → 정책 유지 관측.
7. 단일 프로브 시작·실행·보고서·종료 결속: `probe-claim`(고정 접수 영역 0600 claim 파일, O_EXCL) → 계수 프로브 1회 → 26검사 24P/2F raw FAIL 보존 → 보고서 → `probe-finish`(PROBE_FINISHED·report_sha256·계수·outcome·limit_abort). 같은 결정 B의 두 번째/병렬 시작은 연결 0회 거부(rc15, claim rc8). 준비 후 claim 이전 중단 시 자동 `restore`.
8. 원장 기록: `iaas-governed-bind.py --report … --decision-id <결정 B> --decision-file <서명 파일> --raw-results <ndjson> --event-id <EVT>` — 보호 종료 상태와 실제 보고서 원본 바이트 sha·case/exec/decision/context sha·outcome·limit_abort·연결/전송/HTTP 계수를 직접 대조한 뒤 collector append/verify/head/readback. 불일치·누락·내구성 미확인은 rc4로 거부(auto_reappend 없음).
9. 차단 상태 복원·증거 보존: `sudo -n iaas-egress-allow restore` — 승인 집합 flush·빈 allowlist 설정·구조 검증(default deny)·복원 증거 fsync. 원장 레코드는 불변.
10. 정지·보고: 승인 1회·probe 1회·원장 이벤트 1건으로 종료.
```

상세 계약: `07-DESTINATION-LIMIT-RESTORE-CONTRACT.md`. sudoers 최소 권한 검증: `08-SUDOERS-LEAST-PRIVILEGE-VERIFICATION.md`.

## 6. 이 승인이 하지 않는 것 (경계 고정)

- 모델 호출·OpenAI/타사 API 사용·과금(`$0`, `model_requests=0`, `paid_usage_microusd=0`).
- 실제 자격증명·쿠키·토큰·브라우저 프로필·CLI 인증 사본 접근·이동(`credential_accesses=0`).
- `chatgpt.com:443` 외 어떤 도메인·IP·포트로의 연결. sandbox DNS를 넘어선 미승인 DNS 조회·목적지 확대.
- `dart2`·DART 서비스 호스트·운영 자원 변경, GitHub/공개 저장소 게시.
- FIELD-PILOT(`GF-P01~04`), REAL-663, HK-D7, IN-4 자동 충족 주장.
- 원본 26검사 결과의 변경·PASS 승격(`independent_pass_promoted=false`, `production_boundary_accepted=false`).

## 7. 실제 서명 직전 HK 결정 필요 항목 vs unsigned 자리표시자 (PATCH-C)

| 필드 | unsigned 템플릿 값(자리표시자 — 그대로 서명 금지) | 실제 발급 시 HK가 확정할 값 |
|---|---|---|
| `decision_id` (A/B 각각) | `HK-DEC-PENDING-A` / `HK-DEC-PENDING-B` | 실제 결정 ID(단일 사용, 1회 소비) |
| `issued_at` | `PENDING_HK_ISSUE_TIME` | 발급 시각(UTC) |
| `valid_from` / `valid_until` | `PENDING_HK_VALID_FROM` / `PENDING_HK_VALID_UNTIL` | 유효 시간창(예: 발급 후 2시간, 단일 실행 1회) |
| `target.target_host`, `execution_host`, `decision_scope.approved_hosts` | `PENDING-MEASURED-HOST-ID` | 실측 `iaas-host-v1-<sha256(/etc/machine-id)[:32]>` |
| `target.target_commit` | `0000000000000000000000000000000000000000` | 실제 실행 대상 배포 커밋 40 hex |
| `signature`(SSHSIG, 파일 분리) | 없음 | 실제 HK 서명(서명 시 1회) |
| 소비 기록 | 없음 | 소비 시점에 root 전용 기록 생성(재사용 불가) |
| `target_manifest_sha256`·`approved_probe_script_sha256`·`approved_probe_policy_sha256` | 패키지 실측 해시로 이미 채움(§4) | 파일 무변경 시 재계산 불필요. 단 실제 배포물 일치 재확인은 필수 |
| `target.package` | `IAAS-FIELD-EGRESS-FINAL-GATE-01` | 이 패키지 배포 시 고정 |
| `evidence_refs` | 패키지 산출물 참조 | 변경 없음 |

## 8. HK 결정란 (서명 시 기입)

- [ ] 결정 A 템플릿 채움·발급: `decision_id`: ____________ · `target_host`: ____________ · `valid_from/until`(UTC): ____________ ~ ____________ · `target_commit`: ____________
- [ ] 결정 B 템플릿 채움·발급: `decision_id`: ____________ · `valid_from/valid_until`(UTC): ____________ ~ ____________ · `target_commit`: ____________
- [ ] 목적지 최소 허용 확정: `chatgpt.com:443` tcp 1개만 · 모델 호출 0회 (HK `[#187418]` ① 재확인)
- [ ] 상한 확정: connection ≤ 6 / transfer ≤ 262144 B(계수 중계 TCP 페이로드) / elapsed ≤ 600 s / http ≤ 1 / retry 0 (기본값 그대로 또는 변경)
- [ ] 해시 확정 또는 변경 시 재계산(§4) · 실제 배포물 일치 재확인 절차 포함 · 환경 등급 `NON_DART_DISPOSABLE_VALIDATION` 지정 확정
- [ ] 서명 후 `approval_issued=true` · §0 플래그 갱신
