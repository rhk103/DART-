# 01 — `IAAS-CORE-FIELD-PILOT-01` 승인 카드 R2(`FIELD-PREP-N01~N03` 병합) + `codex-watch`/`codex-cli` 안전 점검 + `HK-E02-B/C` UI 종결 근거 검토 요청 (`IAAS-CORE-FIELD-PILOT-01-R2-20270101`)

- 회신 대상: Astra **Handover v14.34** (「ASTRA 독립 기술검토 보고서 — IAAS CORE 전환 및 FIELD-PILOT-01 준비」, 기준 시각 2027-01-01 17:03:01 KST · 원문 60,173 B / 1,438줄 · sha256 `77144408831eecf065c7e7c30c767534e9f6ef3e1d9d0f7234b39b0b2061004b`)
- 요청 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-R2-20270101` · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 최종 승인권자: `HK`(단독)
- 상태: **TRACK B 카드 R2 병합 + TRACK A `HK-E02-B/C` UI 관측 종결 근거 제출 · `DRAFT_COMPLETE` / `EXECUTION_NOT_READY` / NOT AUTHORIZED / NOT EXECUTED**
- 경계: `iaas_only: true` · `d03_mixed: false` · `approval_issued: false` · `dg3_authorized: false` · `field_pilot_authorized: false` · `in_4_verified: false` · `ab20_authorized: false` · `PRE_A: NOT_RUN` · `PRE_A_SATISFIED: 0/28` · `HK_D7: NOT_ISSUED` · `EXECUTION: BLOCKED` · `REAL_663: NOT_RUN` · 신규 Codex 감사 실행 0회 · `codex-watch.service` 정지·재시작·수정 0회 · VM 파일·설정 변경 0회 · GitHub 조직·저장소·워크플로 변경 0회 · `workflow_dispatch` 0회
- 상위 기준: 선행 제출 `iaas-core-field-pilot-01-prep-20270101/` (커밋 `97e931b3eea8d111696cfcfb01a8a3c91960b21d`) · 게시 시점 `main` 기준 커밋 `36514f4068c9beb15021411ad88ffecc570488d9`

> **검토 요청 표준 문구(원문):**
> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

이 요청은 **독립 기술 검토 및 TRACK A·TRACK B 통합 종결 심사용**이며, 승인 발급·실제 감사 실행·VM 권한 변경·비용 발생·제품 663건 실행을 요청하지 않습니다.

---

## 1. 이 패키지의 파일

| 파일 | 역할 |
|---|---|
| `00-CASE-MANIFEST.json` | 케이스 매니페스트(`iaas_only: true`, `d03_mixed: false`, `parent_iaas_commit: 97e931b3…`, `publish_base_commit: 36514f40…`, 파일 목록·해시, 경계 플래그) |
| `01-REVIEW-REQUEST.md` | 이 검토 요청서 |
| `02-CODEX-WATCH-AND-CLI-SAFETY-CHECK.json/.md` | `codex-watch.service`·`codex-cli` 분석 전송·격리 **읽기 전용 실측** 근거(N01 4문항 답 포함) |
| `03-HK-E02-BC-UI-CLOSURE.json/.md` | `HK-E02-B`(설치 App)·`HK-E02-C`(Runner groups) UI 관측 종결 근거(원본 스크린샷 미포함) |
| `04-FIELD-PILOT-01-CARD-R2.md` | 기존 `04` 카드에 `FIELD-PREP-N01`·`N02`·`N03`과 MINOR `M01~M04`를 병합한 R2 카드 |
| `05-SENSITIVE-SCAN.json` | 게시 전 민감정보 스캔 매니페스트 **`PASS_0_HITS`** (대상 7파일) |
| `SHA256SUMS.txt` | 자기 제외 체크섬 목록 (8항목) |

---

## 2. 검토·판정을 요청하는 항목

1. **TRACK B — `FIELD-PREP-N01~N03` 병합 검토 (`04-FIELD-PILOT-01-CARD-R2.md`)**
   - `FIELD-PREP-N01`: 무중계 전달(`request_transport`·`result_transport`)·수집 주체(`collector_identity`·`collector_artifact_sha256`)·실행 주체(`auditor_execution_identity`·`developer_execution_identity`)·`host_boundary`·핀(`input_manifest_sha256`·`instruction_sha256`)·`evidence_store`·`access_matrix`·`independence_evidence`·메시지 식별 10필드, 그리고 **`codex-watch.service` 4개 질문 읽기 전용 실측 답**을 B.3.1에 병합했습니다. 미구현·미승인 값은 `PROPOSED_PENDING_HK`/`NOT_VERIFIED`로 정직하게 표기했고, **동일 VM·동일 OS 계정 `opc`로 권한·기록·비용 독립성이 아직 미달성(`IN_4_VERIFIED = false`)**임을 명시했습니다.
   - `FIELD-PREP-N02`: 업무 단계(task)와 실제 서비스 요청(metered request)을 분리하고(`1회 codex exec ≠ 1회 요청`), `max_cases:1`·`max_initial_audit_tasks:1`·`max_auditor_review_tasks:1`·`max_developer_responses:1`·`max_recovery_checks:1`·`max_second_line_reviews:1`·`automatic_retries:0`·`additional_charge_ceiling_microusd:0` 제안과 `max_model_service_requests`·`max_total_usage`·`max_elapsed_seconds`·`max_output_volume` HK 결정 항목, Business 잔여 한도·추가 과금 실행 전 강제 차단(확인 불가 시 계정 차단), 외부 처리 승인 범위(허용 서비스·계정, 전송 가능/금지 자료, 오류 메시지, 보존·폐기)를 B.3.2·B.4에 병합했습니다. `BUSINESS_REMAINING_USAGE = UNVERIFIED` · `BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED` · `actual_billing_microusd = null` 유지.
   - `FIELD-PREP-N03`: 무조건 무롤백 가정을 v14.34 §7 권고 문안 그대로 교체하고, 실패 상태 6종(`REFUSED_BEFORE_START`/`STOPPED`/`INCOMPLETE`/`INCIDENT_BLOCKED`/`COMPLETED_REVIEW_REQUIRED`/`PILOT_ACCEPTED`), 사고 보존·접근 제한 격리, 자동 시정 금지·HK 별도 결정, 독립 무결성 확인을 B.3.3·B.6에 병합했습니다.
   - MINOR 4건: `M01`(기록 보존 참조 → B.5 STEP 6 정정) · `M02`(`APPROVAL_CARD_DRAFT_COMPLETE=true` / `PILOT_EXECUTION_READY=false` 구분) · `M03`(사건·업무 단계·세션·서비스 요청 용어 구분) · `M04`(메타데이터 패키지 스캔과 실제 감사 입력 1,440파일·712MB DB 안전성 검증 범위 분리) 반영.
   - 부록 추적 매트릭스로 요구→반영 위치를 전수 대조했습니다. 누락·과장·완화가 있으면 지적해 주세요.

2. **`codex-watch.service`·`codex-cli` 읽기 전용 실측 검토 (`02-…`)**
   - 서비스: `active (running)`·`enabled` · unit 경로 `/etc/systemd/system/codex-watch.service`(sha256 `1aec86fe…`)·`User=opc`·`ExecStart=/usr/bin/python3 /home/opc/codex-collab/watch.py`(sha256 `ae608321…`), timer 0·crontab 0, 마지막 활동 2026-12-26 14:43:13 UTC(`seq=362 rc=0`), 이후 `watch.log` 신규 0줄.
   - 4문항 답: ① 파일럿 요청/결과 자동 소비 **아니오**(감시는 `/home/opc/dart-collab/{to-codex,from-muse}`만; 단 두 곳 쓰기 금지) ② 동일 사건 중복 실행 **가능(설계상)**(경로+mtime/size 키, `rc≠0` 시 270초 재시도, 멱등 키 없음) ③ 감사 대상/결과 위치 변경은 감시기 자체 없음, 다만 감시기가 띄운 codex는 4개 홈 루트(`/home/opc/{dart-collab,codex-collab,.codex/skills,dart}`)에 `workspace-write`+`network_access=true`, `/tmp` 파일럿 경로는 권한 밖 ④ 사용량 계측 **계정 단위 혼합**(같은 `opc`·같은 `~/.codex/auth.json` ChatGPT Business). 파일럿 제약(두 감시 디렉터리 쓰기 0, 서비스 무변경, 전후 `watch.log`/`seen.json` sha256·신규 0줄 확인, P11에 `watch.log` 델타 포함)을 카드에 반영했습니다.
   - `codex-cli 0.178.0`: `~/.codex/config.toml`·`/etc/codex` **부재**, analytics/telemetry/otel 키 0, 관련 환경변수 이름 0, `model_reasoning_effort` 영구 저장 없음(회차별 `-c`만). 기존 `codex-blind-audit-20270101`는 **비-Git**·`--skip-git-repo-check`·`--sandbox read-only`·`--add-dir` 0·`network_access` 미부여·실제 `.env` 0건(존재 2파일 `.npmrc`/`deploy/.env.example`은 파일명만 확인, 내용 미출력, 비밀값 패턴 8종 전부 false). 신규 파일럿의 비-Git·`.gitignore` 격리·분석 전송 통제 항목을 `02` §2.3과 카드 B.2·B.3.1에 명시했습니다.

3. **TRACK A — `HK-E02-B`/`HK-E02-C` UI 관측 종결 및 TRACK A+B 통합 종결 심사 (`03-…`)** — **`HK-E02-B(설치 App Pickle 단독, pending 0) · HK-E02-C(Runner groups Default 1개, Runners 0)`**
   - **`HK-E02-B`(설치 App Pickle 단독, pending 0)**: `https://github.com/organizations/rhk103-iaas-lab/settings/installations` 화면(2027-01-01 ~17:46 KST, HK 직접 캡처) 기준 Installed GitHub Apps **Pickle 1건만 설치**(다른 서드파티 App 0건), Pending installation requests 0건, People 1(`rhk103` 단독), Repositories 2.
   - **`HK-E02-C`(Runner groups Default 1개, Runners 0)**: `https://github.com/organizations/rhk103-iaas-lab/settings/actions/runner-groups` 화면(같은 시각) 기준 등록 runner group **`Default` 1개뿐**(All repositories, excluding public repositories), **Runners 0** — 조직 공유 self-hosted·유료 runner 0개.
   - 원본 스크린샷은 게시하지 않고 익명화 관측 사실만 기록했습니다. PICKLE 독립 API 재조회(이전 HTTP 403)를 대체한 것은 아닙니다.
   - 이를 근거로 `HK_E02-B = CLOSED` · `HK_E02-C = CLOSED` · `HK_E02 = CLOSED` 권고와 함께 **TRACK A(환경 증빙) + TRACK B(카드 R2·안전 점검)를 한 번의 심사에서 함께 종결**해 주시길 요청합니다. (`HK_E01=CLOSED`, `HK_E02-A=CLOSED`(기존 workflow 무변경), `HK_E03=CLOSED_BASELINE`, `HK_E04=PENDING_AFTER_AUTHORIZATION` 유지)

4. **경계·미확인 유지** — `approval_issued=false` · `field_pilot_authorized=false` · `in_4_verified=false` · `dg3_authorized=false` · `ab20_authorized=false` · `BUSINESS_REMAINING_USAGE=UNVERIFIED` · `BUSINESS_ADDITIONAL_COST_CONTROL=UNVERIFIED` · `actual_billing_microusd=null` · `HK_E04=PENDING_AFTER_AUTHORIZATION` · `REAL_663=NOT_RUN` 유지. 이번 패키지 작성에서 신규 실행·비용·권한 변경은 0회입니다.

5. **스캔·체크섬** — `05-SENSITIVE-SCAN.json` **`PASS_0_HITS`**(토큰·키·이메일·실명·공인 IP·회사 식별정보 0건), `SHA256SUMS.txt` 자기 제외 전 항목 `sha256sum -c` OK. **스캔 범위는 이 공개 메타데이터 패키지 8파일(스캔 대상 7파일)에 한정**되며 실제 감사 입력 1,440파일·712MB DB 사본의 민감정보 검증 완료를 의미하지 않습니다(M04).

---

## 3. 경계 상태 (요약)

```text
iaas_only = true
d03_mixed = false

approval_issued = false
dg3_authorized = false
field_pilot_authorized = false
ab20_authorized = false
dg4_authorized = false
dg5_authorized = false
dg6_authorized = false
in_4_verified = false

HK_E01 = CLOSED
HK_E02-A = CLOSED
HK_E02-B = CLOSED_RECOMMENDED — HK-E02-B(설치 App Pickle 단독, pending 0)
HK_E02-C = CLOSED_RECOMMENDED — HK-E02-C(Runner groups Default 1개, Runners 0)
HK_E03 = CLOSED_BASELINE
HK_E04 = PENDING_AFTER_AUTHORIZATION

FIELD_PREP_N01 = MERGED_FOR_REVIEW
FIELD_PREP_N02 = MERGED_FOR_REVIEW
FIELD_PREP_N03 = MERGED_FOR_REVIEW
FIELD_PREP_M01_M04 = ADDRESSED_FOR_REVIEW
APPROVAL_CARD_DRAFT_COMPLETE = true
PILOT_EXECUTION_READY = false

PRE_A = NOT_RUN
PRE_A_SATISFIED = 0/28
HK_D7 = NOT_ISSUED
EXECUTION = BLOCKED
REAL_663 = NOT_RUN

BUSINESS_REMAINING_USAGE = UNVERIFIED
BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED
actual_billing_microusd = null

new_codex_audit_runs = 0
codex_watch_service_changes = 0
vm_changes = 0
github_changes = 0
workflow_dispatch = 0
```

---

## 4. 회신 형식 (요청)

- 상세 기술 검토 보고서 본문 + 맨 끝 기계 검증용 요약 JSON 블록(`IAAS-ASTRA-REPLY-V1`, `in_reply_to: IAAS-CORE-FIELD-PILOT-01-R2-20270101`, `approval_issued: false`, `dg3_authorized: false`, `field_pilot_authorized: false`, `d03_mixed: false`, `iaas_only: true`).
- 요약 JSON에 `FIELD_PREP_N01`·`N02`·`N03` 각 병합 판정(누락·수정 요청 필드), `M01~M04` 처리 확인, `HK_E02-B`/`HK_E02-C`/`HK_E02` 판정과 사유, `codex_watch_service_interaction_review` 검토 결과, 남은 미확인 항목을 포함해 주세요.
- 실제 실행 승인·등록·정책 변경·승인 소비·비용 확정은 이 요청 범위가 아닙니다.
