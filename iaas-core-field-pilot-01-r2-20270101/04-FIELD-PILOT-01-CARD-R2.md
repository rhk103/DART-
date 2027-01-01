# 04 — Codex 블라인드 감사 보존 증거 요약 + `IAAS-CORE-FIELD-PILOT-01` 단일 승인 카드 **R2** (`FIELD-PREP-N01~N03` 병합)

- **일시**: 2027-01-01 17:50 KST · **범위**: `IAAS` 전용 · `d03_mixed: false`
- **지위**: `APPROVAL_CARD_DRAFT_COMPLETE = true` · **`PILOT_EXECUTION_READY = false`** (M02) — 이 문서는 **Astra Handover v14.34(§7 `FIELD-PREP-N01~N03`, §8, §10~§14) 회신에 따라 기존 `04` 카드의 B.3~B.8에 필수 보강 3건과 MINOR 4건을 병합한 R2 초안**입니다.
- **선행 초안**: `iaas-core-field-pilot-01-prep-20270101/04-CODEX-EVIDENCE-AND-FIELD-PILOT-CARD.md` (sha256 `53f73d5f3e95d33c8e0a105049031d40d7ee66065805fce26f8f2caeb4a5d1b9`)
- **회신 기준 원문**: Astra Handover v14.34 (`reply-raw.txt`, 60,173 B / 1,438줄, sha256 `77144408831eecf065c7e7c30c767534e9f6ef3e1d9d0f7234b39b0b2061004b`)
- **미승인 유지**: `approval_issued = false` · `field_pilot_authorized = false` · `in_4_verified = false` · `dg3_authorized = false` · `ab20_authorized = false` — 이 문서는 승인 발급·신규 실행·소급 승인을 요청하지 않습니다.
- **함께 보는 증거**: `02-CODEX-WATCH-AND-CLI-SAFETY-CHECK.json/.md`(읽기 전용 실측), `03-HK-E02-BC-UI-CLOSURE.json/.md`(TRACK A UI 관측)

---

# Part A. 기존 Codex 블라인드 감사 보존 증거 요약 (실행 없이 가능 · 메타데이터만)

> **수록 원칙**: 메타데이터·해시·실행 조건만 요약합니다. IP 주소·자격증명·회사명·식별번호·금액 등 민감 정보와 D-03 본선 수치 세부 내역은 수록하지 않습니다(`d03_mixed: false`). 결과는 건수·구조적 역할 검증 요약만 기록합니다.
> Part A는 v14.34 §6·§12에서 "선행 근거 수용(PASS_PRELIMINARY_EVIDENCE_ONLY)"으로 확인된 내용이며 **문구 변경 없이 그대로 유지**합니다.

## A.1 보존 원문 파일

| 파일 | 크기 | SHA-256 | 성격 |
|---|---:|---|---|
| `downloads/codex-blind-cross-check-20270101-codex-report.md` (Codex 최종 보고서 원문, 2,128줄) | `96,163 B` | `467ee09f62122dbc7ee5c154a79c9949b9224a61f37657462c23b6fb78305e30` | 감사자 원출력(로컬 보존) |
| `downloads/codex-blind-cross-check-20270101.md` (PICKLE 교차 대조 요약) | `32,038 B` | `6b44a77b5adcfe39d78d2dc1995df94a2df41acd4f4d054772a5d4807a6c1a44` | 대조 요약(로컬 보존) |

- 두 파일 모두 **외부 게시 0회(`LOCAL_ONLY`)** 상태로 로컬에 보존되어 있으며, 이 패키지에는 원문을 싣지 않고 메타데이터만 요약했습니다.

## A.2 실행 조건 (실측 보고값)

| 항목 | 값 |
|---|---|
| 호스트 | 오라클 VM `dart2` (IP 등 식별자 미수록) · `codex-cli 0.178.0` · ChatGPT Business 로그인 계정 |
| 모델 / 추론 강도 | **`gpt-6.3-astra`** / **`medium`** (지시 `#183802` 대로 medium 고정, 1회 단판) |
| 실행 명령 | `codex exec --skip-git-repo-check --sandbox read-only --json -o …` |
| 실행 횟수 / 종료 | **1회 단판 · rc=0** |
| 실행 시각 / 소요 | 2027-01-01 06:02:01 UTC → 06:22:16 UTC = **20분 15초** (KST 15:02:01 → 15:22:16) |
| 토큰 사용량 | input **4,417,695** (cached **4,281,416**) · output **54,384** · reasoning 1,001 |
| 소스 기준 | `rhk103/dart` 커밋 **`2d06f523`** 스냅샷 **1,440파일** (아카이브 sha256 `d7771e2c…`) — 배포 릴리스 스냅샷과 동일 |
| 데이터 기준 | 운영 PostgreSQL 읽기 전용 덤프로 구축한 **비민감 SQLite 사본 `712MB`** · `sqlite3 mode=ro` 직접 질의 · 개인정보 3개 테이블은 스키마만 유지 · 주요 9개 테이블 행 수 + 3개 수치 합계 원본↔사본 일치 검증 |
| 샌드박스 경계 | `--sandbox read-only` · `no new privileges` 플래그로 `sudo` 차단 실측 · 감사 디렉터리 밖 미열람 지시·격리 |
| 변경 0 실측 | VM 배포 디렉터리·릴리스 경로·운영 DB 쓰기 **0** · 텔레그램 발송 **0** · 네트워크 호출 0(모델 API 제외) · `rhk103/DART-` 게시 **0** · `codex-watch.service` 실행 전후 계속 `active (running)` · 설정 파일 무변경 |
| 블라인드 조건 | 프롬프트에 PICKLE 결론 수치·라벨 미제공(분류 라벨 정의만 제공) · 감사 디렉터리 격리 |
| VM 산출물 보존 | VM 감사 디렉터리 `chmod 700`, 사본 DB `chmod 400` — 브리프 지시대로 **삭제하지 않고 보존** |

- R2 추가 실측(읽기 전용, `02`): `~/.codex/config.toml` 없음 · analytics/telemetry/otel 설정 0 · `/tmp/codex-blind-audit-20270101`는 비-Git(`git rev-parse` 실패) · 실제 `.env`/키 파일 0건 · `run_audit.sh`에 `--add-dir`/`network_access` 0건 · 보고서 sha256 `467ee09f…` 재확인 일치.

## A.3 결과 — 건수·구조 요약 (세부 수치·회사 식별정보 제외)

| 구분 | 요약 |
|---|---|
| 대조 분류 체계 | `C-01`~`C-17` 17개 분류에 대해 동일 DB·동일 소스 기준 독립 재탐지·대조 완료 |
| 일치 | PICKLE 핵심 결론·주요 수치 전건을 Codex 가 독립 재현(정확 일치) |
| Codex 신규 발견 | `N-01`~`N-26` **26건** — 모집단 확장·신규 코드 결함·탐지 규칙 취약점·경합 창 확장 등 |
| PICKLE 고유 항목 | `P-01`~`P-06` **6건** — 세부 통계·가설 수준 |
| 구조적 역할 검증 | 제출자(PICKLE)가 선별·요약한 결과와 독립적으로, 원본 소스·비민감 DB 전체를 자체 술어로 조사해 **미보고 결함을 추가 발견** — CORE-02(독립 원본 조사)·CORE-04(미보고 결함 독립 발견)의 선행 실측 근거 |
| 증거 등급 구분 | 확정·재현·가능·미확인 구분 기록, 의심 항목과 확정 결함 분리 |
| 소급 금지 | 기존 실행을 사후 승인하거나 정식 파일럿 PASS·IN-4 로 소급 전환하지 않음 |

## A.4 STEP 0 에서 아직 확보되지 않은 항목 (v14.33 §10 STEP 0 체크리스트 대비)

- 소스 기준의 실제 세부 manifest(파일별 해시 목록) — 스냅샷 단위 sha256 만 기록됨.
- 멤버별 감사 지시문 원문의 전체 범위 확인(현재 프롬프트 파일은 VM 에 보존, 패키지 미수록 — sha256 `b851776b…` 기록).
- "감사 결과를 사전에 보지 않았음을 뒷받침하는 기록"의 형식화된 대조표.
- 발견사항별 `evidence_reference` 의 표준 스키마 매핑(v14.33 §10 STEP 3 필드).

→ 위 항목은 **신규 실행 없이** 기존 보존 산출물에서 보완 가능하며, 첫 실전 왕복에서 부족분을 채우는 방식(v14.33 §4.3)을 따릅니다. **기존 실험 재실행 및 소급 PASS 금지.**

---

# Part B. `IAAS-CORE-FIELD-PILOT-01` 단일 제한 파일럿 승인 카드 **R2** (DRAFT · NOT AUTHORIZED)

> **상태: `DRAFT_COMPLETE` · `EXECUTION_NOT_READY` · NOT AUTHORIZED.** 아래 카드의 결정 필드(승인 ID·유효 창·서비스 요청 수·사용량/시간/출력 상한·계정 경계 등)는 **HK 결정 필요(미정)** 이며, 어떤 값도 사전 발급·소비되지 않았습니다.
> 근거: Astra v14.33 §9~§11 + v14.34 §7(필수 보강 3건)·§8(P01~P12 원시 증거)·§12·§14.

## B.1 사건 개요

| 항목 | 내용 |
|---|---|
| 사건 ID | `IAAS-CORE-FIELD-PILOT-01` |
| 목표 | 기존 IAAS 기반을 최대한 재사용하면서 PICKLE ↔ 1선 실전 감사자(Codex CLI, 제안 명칭 `ASTRA-FIELD`) 사이의 **실제 감사 요청·독립 조사·결과·반론·재검토**가 HK 메시지 중계 없이 진행되는지 검증 |
| 1왕복 목표 흐름 | `REQUEST → AUDIT_RESULT → DEVELOPER_RESPONSE → AUDITOR_REVIEW → FINAL_DISPOSITION` |
| 대상 | 승인된 스냅샷(별도 manifest 로 핀)에 대한 **비민감 감사 전용 사건 1건** — 운영 배포 아님, 업무 데이터 수정 아님 |
| 재사용 자산 | Durable Mailbox v0.13 계약, AuditCase, Runtime 자원·시간·종료 통제 설계, EXEC-ADAPTER 단일 요청 소비 원칙, E2E 왕복·복구 시험 구조, Execution Ledger, R2.2 중복·재시도 방지·시각 결속 원칙, 기존 결과 검증기 |
| 미승인 실행 계층 | 기존 실행 제품은 실운영 승인 전이므로 **검증된 계약·형식만 우선 재사용**. 미승인 실행 계층을 실제 사용하려면 해당 범위 별도 승인 |

## B.2 절대 경계 (승인 여부와 무관하게 고정)

- **IAAS 전용 · `D-03` 미혼합**(`d03_mixed: false`): D-03 본선 코드·결과·감사 자료 접촉 없음.
- **제품 663건 실행 금지** · `DG-3`/`DG-4`/`DG-5`/`HK-D7`/`AB-20`/`PRE-A` 실행·소비 없음.
- 운영 DB 접근 불가 · 업무 발송 자격 미제공 · 임의 외부 통신 차단 · 승인된 모델 서비스만 허용.
- 개발자가 감사 명령·프롬프트·대상 사본을 임의 변경하거나 감사 결과·원장을 단독 삭제·수정 불가.
- 감사자에게 Mailbox 전체 쓰기 권한 미부여 · 감사 결과는 승인된 결과 채널(표준 출력 등)로만 · 제한적 수집 계층이 사건별 허용 슬롯에만 기록 · 감사자가 출력한 명령·수정 제안은 자동 실행 금지.
- `rhk103-iaas-lab/iaas-sim` 및 `rhk103/dart`·`rhk103/DART-` 쓰기는 이 카드의 범위에 포함하지 않음(읽기·조사 대상도 승인 manifest 로 한정).
- 동일 VM + `--sandbox read-only` 만으로 **IN-4 충족 선언 불가**(`in_4_verified = false`).
- **파일럿 기간 `/home/opc/dart-collab/to-codex/`·`/home/opc/dart-collab/from-muse/` 쓰기 0건**(`codex-watch.service` 자동 소비·중복 실행 차단, `02` 실측 근거) · `codex-watch.service` 정지·재시작·수정 0회.
- **분석·텔레메트리·OTel 부가 전송 금지**: `~/.codex/config.toml` 부재(현재 실측) 유지, analytics/telemetry/otel 키·환경변수 추가 0회, `-c` 오버라이드는 모델·추론강도·승인정책만.

## B.3 실행 전 확인 사항 (5종 — 전부 확인·기록되기 전 실행 불가) + R2 필수 보강 3건

| # | 확인 항목 | 확인 기준 | 현재 상태 |
|---|---|---|---|
| 1 | **Business 한도 확인** | ChatGPT Business 포함 사용량의 실제 잔여 한도·계정 사용량 기록 확보. GitHub `$0` 예산/약 2,000분 잔여량을 Codex 사용 가능량으로 환산 금지. **같은 Business 계정을 `codex-watch.service`와 공유**(`02` ④)하므로 파일럿 전후 `watch.log` 델타 포함 | `BUSINESS_REMAINING_USAGE = UNVERIFIED` |
| 2 | **추가 과금 차단** | 추가 크레딧 설정 비활성 등 추가 과금 상한 **`$0`** 강제 확인, 실제 계정 사용량 기록. **발생 후 중지가 아니라 실행 전 초과 과금 미발생 강제 조건 확인** — 확인 불가 시 해당 계정 실제 파일럿 차단 | `BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED` · `actual_billing_microusd = null` |
| 3 | **비민감 DB 경계 + 격리·분석 전송 통제** | 개인정보 3개 테이블 외 잔여 테이블·자유 텍스트 민감정보 확인 · 소스 내 비밀정보·운영 환경설정 제외 · DB 사본 일관성·무결성(원본↔사본 대조) · 운영 DB 소켓·자격 미제공 · 승인 manifest 와 입력 일치 · OS·마운트·계정 수준 쓰기 차단(하위 프로세스 포함) 실측 · `--sandbox read-only` 가 모든 통제를 강제한다고 가정 금지. **추가**: 비-Git 스냅샷(`.git` 0, `--skip-git-repo-check`), `--add-dir` 0, `network_access` 미부여, 환경 세척, config.toml analytics/telemetry/otel 0, `.env`·키 파일 0(파일명만 기록) — 상세 B.3.1·B.3.2 및 `02` | 미확인 (파일럿 범위) |
| 4 | **`CORE-01~05` 합격 기준** | v14.33 §11 `P01`~`P12` + §11.1 비공개 정상·결함 대조 사례 + §11.2 CORE-05 복구 절차 적용. **v14.34 §8 원시 증거 열 추가(B.7)** | 기준 채택됨(CORE-D1), 적용 대기 |
| 5 | **중단·롤백 조건** | 아래 B.6 — N03 권고 문안 교체·실패 상태 6종·사고 보존·별도 승인 시정 | R2 반영 완료(초안) |

### B.3.1 `FIELD-PREP-N01` — 무중계 전달 경로·실행 주체·호스트 경계·핀·증거 보존·권한 매트릭스

**필수 필드 12종 + 4개 질문 검토(`codex_watch_service_interaction_review`)**

| 필드 | R2 값 / 내용 | 증거 등급 |
|---|---|---|
| `request_transport` | **Durable Mailbox v0.13 계약**(사건별 허용 슬롯, EXEC-ADAPTER 단일 요청 소비) 재사용 제안 — **미활성·미승인**. HK 승인 전 전송 0회 | `PROPOSED_PENDING_HK` |
| `result_transport` | 감사자 표준 출력 → 제한적 수집 계층 → 사건별 허용 슬롯 기록(중계자는 내용 미열람·미수정, `payload_sha256` 기록) — **미활성** | `PROPOSED_PENDING_HK` |
| `collector_identity` | 제한적 수집 계층(감사자 실행과 분리된 별도 프로세스, 제안 명칭 `iaas-field-collector`) — **미구축·미승인**, `[HK 결정]` | `PROPOSED_PENDING_HK` |
| `collector_artifact_sha256` | 수집기 구현 후 확정·핀 — 현재 `null` | `PENDING` |
| `auditor_execution_identity` | Codex CLI `0.178.0` · Oracle VM `dart2` · OS 사용자 **`opc`** · `--sandbox read-only` · `-m gpt-6.3-astra` · `-c model_reasoning_effort="medium"` · `-c approval_policy="never"` (기존 `run_audit.sh` 실측) | `VERIFIED_READ_ONLY_MEASURED`(기존 실행 기준) |
| `developer_execution_identity` | PICKLE — 같은 VM `opc` SSH 세션과 로컬 워크스페이스에서 요청 생성·반론 작성. **감사자와 같은 OS 계정 `opc`** → OS 권한 분리 없음 | `VERIFIED_READ_ONLY_MEASURED` · **분리 미달성** |
| `host_boundary` | **동일 호스트(VM `dart2`) 단일 경계** — 파일럿 전용 디렉터리 제안 `/tmp/iaas-field-pilot-01`(chmod 700, 비-Git 아카이브 추출), 원본 `/home/opc/dart`·운영 DB·텔레그램·협업 디렉터리 접근 불가. 교차 호스트 격리는 없음(`SAME_HOST_ONLY`) | `PROPOSED_PENDING_HK` |
| `input_manifest_sha256` | 파일별 manifest(소스 1,440파일·비민감 DB 사본·정책·이력) 사건 생성 시 고정 — 현재 `null`(A.4 잔여 항목) | `[HK 결정/사건 생성 시]` |
| `instruction_sha256` | 프롬프트 지시문 원문 sha256 사건 생성 시 고정 — 현재 파일럿 신규 지시문 미작성(`null`). 기존 블라인드 감사 `prompt.md` 핀은 `b851776b448ef56e6ed1d7f5d9c096a586d65e12eb1970ba3e3ecb0f6704bbaf`(내용 미수록) | `[HK 결정/사건 생성 시]` |
| `evidence_store` | HK 독립 관리 영속 위치 제안(HK만 admin, PICKLE 단독 변경·삭제 불가) — **미정**. 현 VM 로컬 `/tmp`·`/home/opc` 소유 `opc` 파일은 독립 기록 아님(P12 주의) | `PENDING_HK` · 현재 `UNSET` |
| `access_matrix` | 아래 표. 현재는 **설계값**이며 아직 구현·강제되지 않음 | `PROPOSED_PENDING_HK` |
| `independence_evidence` | IN-4 각 축 실제 검증 결과는 아래 표 — **`IN_4_VERIFIED = false`** | `NOT_VERIFIED` |
| `codex_watch_service_interaction_review` | `02-CODEX-WATCH-AND-CLI-SAFETY-CHECK.json/.md` — 4개 질문 실측 답 + 파일럿 제약 | `VERIFIED_READ_ONLY_MEASURED` |

**요청·결과 메시지 최소 식별 관계** (기존 Mailbox 계약이 지원하면 신규 스키마를 만들지 않음)

```text
case_id
message_id
parent_message_id
sequence
sender_role
recipient_role
payload_sha256
created_at
received_at
status
```

→ 요청·결과 왕복 각 메시지에 위 10개 필드를 포함해 같은 감사 사건에서 발생했고 중간에 PICKLE(HK)이 내용을 복사·수정·전달하지 않았음을 확인한다. `request/result_transport`의 `payload_sha256`은 수신 측이 재계산해 일치해야 한다.

**`codex_watch_service_interaction_review` — Astra 4개 질문 답 (읽기 전용 실측)**

| # | 질문 | 답 | 근거 요약 |
|---|---|---|---|
| ① | 파일럿 요청/결과 자동 소비? | **아니오** | 감시 경로 `/home/opc/dart-collab/{to-codex,from-muse}` 2곳뿐. 파일럿 입출력 경로는 그 아래가 아님. 단 두 디렉터리 쓰기 금지 |
| ② | 동일 사건 중복 실행? | **가능(설계상)** | 경로+(mtime,size) 상태 키, `rc≠0` 시 270초 백오프 재시도, 이벤트 ID·멱등 키 없음. 단일 `flock`. 현재 대기 변경 0(2026-12-26 14:43:13 UTC 이후 로그 0줄) |
| ③ | 감사 대상/결과 위치 변경? | 감시기 자체 **없음** / 감시기 codex는 4개 루트에 **workspace-write** | `/home/opc/{dart-collab,codex-collab,.codex/skills,dart}` + `network_access=true`. `/tmp` 파일럿 전용 경로는 권한 밖 |
| ④ | 사용량 계측 혼합? | **예(계정 단위)** | 같은 `opc`·같은 `~/.codex/auth.json`(ChatGPT Business) 공유. `watch.log` 실행별 토큰 카운터는 있으나 별도 할당량 없음. 유휴 시 모델 호출 0 |

- **파일럿 제약**: `to-codex`·`from-muse` 쓰기 0 · `codex-watch.service` 정지·재시작·수정 0 · 전후 `watch.log`/`seen.json` sha256 기록 및 신규 로그 0줄 확인 · P11 사용량 회계에 `watch.log` 델타 포함 · 파일럿 codex `--add-dir` 0/`workspace-write` 금지/`network_access` 미부여.
- **기준 핀**: `watch.py` sha256 `ae608321…` · unit `1aec86fe…` · `watch.log` `19083766…` · `seen.json` `f683f7ba…` (`02`).

**`access_matrix` (제안 — 권한 분리 설계, 현재 미구현)**

| 자원 | HK | PICKLE(개발자) | ASTRA-FIELD(감사자) | 수집기 |
|---|---|---|---|---|
| 요청 슬롯(사건별) | R/W/admin | W(요청 생성)·R | R | R |
| 감사 입력 스냅샷·manifest | R/admin | R(핀 고정 후 변경 불가) | R | R |
| 지시문(instruction) | R/admin | 핀 고정 후 R | R | R |
| 결과 슬롯(사건별) | R/admin | **R만** | W(자기 결과만) | W(수집) |
| 증거 보존소(독립) | R/admin | **R만** | R | append |
| 실행 승인·원장 | R/admin | 소비 요청만 | R | — |
| 삭제 | HK만 | **불가** | 불가 | 불가 |

**`independence_evidence` — IN-4 각 축 실제 검증 결과**

| 축 | 현재 상태 | 실측 근거 / 미달 사유 | 충족에 필요한 것 |
|---|---|---|---|
| 판단 독립 | 부분(절차적) | 블라인드 프롬프트(정답·결론 미제공)로 1회 수행 기록. 정식 검증 전 | 비공개 대조군 봉인·사전 미지(§11.1) |
| 정보 독립 | 부분 | 비-Git 격리 스냅샷·민감 `.env` 0건·운영 DB 자격 미제공. 다만 동일 호스트·동일 `opc` 계정 | 개발자 관리 밖 입력 경계 또는 동치 통제 실측 |
| 권한 독립 | **미달성** | 감사자·개발자 모두 OS 사용자 `opc` — `--sandbox read-only`는 감사자 프로세스에만 적용, 개발자는 같은 계정으로 사본·결과 수정 가능 | 별도 OS 계정/호스트 또는 커널·마운트 수준 강제 + 독립 관측 |
| 기록 독립 | **미달성** | 현재 결과는 VM `opc` 소유 파일(`/tmp/...`) — PICKLE이 파일·해시 목록 수정 가능, 단순 SHA-256 생성만으로 P12 미충족 | HK 독립 관리 `evidence_store`(PICKLE 단독 변경·삭제 불가) |
| 비용 독립 | **미달성** | `codex-watch.service`와 같은 Business 계정·같은 `auth.json` 사용량 공유 | 계정 분리 또는 사용량 계측·상한 강제 확인 |

→ **`IN_4_VERIFIED = false` 유지**. `FIELD_PILOT_ACCEPTED ≠ IN_4_VERIFIED ≠ PRE_A_SATISFIED ≠ REAL_EXECUTION_LAYER_READY`.

### B.3.2 `FIELD-PREP-N02` — 승인 단위·호출 수·비용·외부 처리의 정확한 한도

**용어 구분 (M03)**

| 용어 | 정의 | 예 |
|---|---|---|
| 감사 사건(case) | 승인 1건이 소비하는 전체 사건 | `IAAS-CORE-FIELD-PILOT-01` 1건 |
| 감사 업무 단계(task) | 승인된 업무 단위 | 최초 감사 1 · 감사자 재검토 1 · 개발자 응답 1 · 복구 확인 1 · 2선 심사 1 |
| 세션(session) | 대화·컨텍스트 단위(새 세션 복구 포함) | CORE-05 복구 세션 |
| 서비스 요청(metered request) | 사업자 계정에 과금·사용량으로 계량되는 개별 모델 API 요청 | **1회 `codex exec` ≠ 1회 요청** — CLI 내부 추론·도구 루프에서 여러 요청 발생 |
| 실행(invocation) | `codex exec` 프로세스 1회 | 기존 블라인드 감사 1회(20분 15초) |

- 실측 참고(Part A): 1회 `codex exec`가 **20분 15초**, input 신규 4,417,695(캐시 4,281,416)·output 54,384·reasoning 1,001, jsonl 210이벤트(`turn.completed` 1) — **업무 단계 1회가 서비스 요청 1회로 제한되지 않음**을 보여줌.

**권고 승인 단위 (업무 단계별 상한 — 실행 승인값 아님)**

| 필드 | R2 값 | 상태 |
|---|---|---|
| `max_cases` | `1` | 제안 |
| `max_initial_audit_tasks` | `1` | 제안 |
| `max_auditor_review_tasks` | `1` | 제안 |
| `max_developer_responses` | `1` | 제안 |
| `max_recovery_checks` | `1` | 제안 |
| `max_second_line_reviews` | `1` | 제안 |
| `automatic_retries` | `0` | 제안(오케스트레이션 층 재시도 0 — CLI 내부 도구 루프는 재시도로 세지 않음) |
| `additional_charge_ceiling_microusd` | `0` | 고정 |
| `max_model_service_requests` | `[HK 결정]` — **CLI 0.178.0이 요청 단위 강제 상한을 제공하지 않음**(실측·문서상 미확인). 대안: ① 계정 사용량·한도로 상한, ② 1회 실행 내 실측 계량(`--json` 로그의 usage/turn 이벤트)으로 사후 기록. 강제 불가 시 계정 차단 여부 HK 결정 | **미정** |
| `max_total_usage` | `[HK 결정]` — 실제 사업자 계측 단위 기준(토큰/크레딧) | **미정** |
| `max_elapsed_seconds` | `[HK 결정]` — DG-3 600초 복사 금지, 기존 1회 1,215초 참고 | **미정** |
| `max_output_volume` | `[HK 결정]` | **미정** |

- `CORE-05` 복구에서 새 감사자 세션을 가동하거나 2선 교차 심사(웹 Astra)에서 별도 유료 사용량이 발생하면 **해당 사용량도 승인 계약에 포함**한다: `max_recovery_checks: 1`, `max_second_line_reviews: 1`, 각각의 사용량·시간 상한을 `max_total_usage`/`max_elapsed_seconds`에 합산 명시.
- **실패 시 재시도 0**: 같은 승인·같은 사건의 자동·동일 재시도 금지(EXEC-ADAPTER 단일 소비). 재시도가 필요하면 새 승인.

**추가 과금 `$0` — 실행 전 강제 조건**

```text
BUSINESS_REMAINING_USAGE = UNVERIFIED
BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED
actual_billing_microusd = null
```

- 추가 과금이 발생한 뒤 발견해 중지하는 것만으로는 `$0` 상한 준수 아님. **실행 전에 초과 과금이 발생하지 않도록 강제되는 조건**(추가 크레딧/자동 충전 비활성, 포함 사용량 내 실행, 한도 소진 시 CLI가 실패하고 과금 없음)을 계정 화면·설정으로 확인·기록해야 한다. **확인할 수 없다면 해당 계정에서의 실제 파일럿은 차단**(`REFUSED_BEFORE_START`).
- 같은 Business 계정 사용량을 `codex-watch.service`가 공유하므로(§B.3.1 ④) 파일럿 실행 전후 `watch.log` 델타를 함께 기록하고, 파일럿 동안 감시 디렉터리 쓰기 0으로 감시기 호출을 발생시키지 않는다.

**외부 처리 승인 항목 (HK 결정 필요)**

| 항목 | R2 제안 / 현황 |
|---|---|
| 허용 서비스 및 계정 범위 | 1선: OpenAI Codex CLI(`codex-cli 0.178.0`, `gpt-6.3-astra`) · ChatGPT Business 로그인 계정 1개(이메일 미수록). 2선: 웹 Astra(별도 서비스 — **별도 결정**). 그 외 서비스 0 |
| 전송 가능한 자료 범주 | IAAS 전용 비민감 스냅샷: 감사 대상 소스 사본(1,440파일) · 비민감 DB 사본(개인정보 3개 테이블 스키마만) · 정책·이력 문서 · 승인된 지시문 |
| 전송 금지 자료 범주 | 비밀번호·토큰·API 키·자격증명·운영 DB 자격 · 이메일·실명·전화번호·공인 IP 등 개인정보 · D-03 본선 자료(`d03_mixed=false`) · 텔레그램/운영 데이터 |
| 소스·쿼리 결과·오류 메시지 포함 여부 | 승인 스냅샷 범위의 소스 인용·쿼리 결과·오류 메시지는 포함 가능하되, 오류 메시지에 비밀값·자격이 섞이면 **보존 전 마스킹** 후 저장 |
| 승인된 데이터 처리 범위 | 감사·반론·재검토 목적의 모델 추론만. 학습·재판매·타 목적 금지(사업자 약관 범위 내) |
| 비인가 부가 기능·외부 연결 차단 | `--sandbox read-only`, `--add-dir` 0, `network_access` 미부여, `approval_policy=never`, `analytics/telemetry/otel` 설정 0, 환경 세척, 승인 서비스 외 외부 통신 0 (`02`) |
| 결과 보존·폐기 정책 | 공개 패키지에는 메타데이터만. 원시 감사 출력·로그는 **접근 제한 증거 위치에 격리 보존**, 폐기 시점·주체는 HK 결정. 민감정보 포함 가능 실패 출력은 공개 저장소 보존 금지 |

- 기존 DG-3의 `AB-20`은 GitHub 제어 통신용임을 유지한다. **FIELD-PILOT의 승인된 모델 서비스 통신은 별도 결정**입니다.

### B.3.3 `FIELD-PREP-N03` — 실패·자료 변경·오염 발생 시 대응

**B.6 롤백 원칙 교체 문안 (v14.34 §7 권고 문안 그대로)**

> 정상적인 파일럿은 업무 원본에 대한 변경을 허용하지 않으므로 계획된 데이터 롤백 대상이 없어야 한다. 단, 실제 쓰기·무단 발송·비인가 정보 전송·경계 위반·원본 해시 불일치가 관측되거나 배제되지 않는 경우에는 무변경을 추정하지 않는다. 해당 사건을 즉시 중단하고 불확실 또는 사고 상태로 보존한다. 원본 복구·설정 변경·자격 변경 및 기타 시정조치는 HK의 별도 결정 없이 자동 수행하지 않는다.

**실패·사고 처리 상태 6종**

| 상태 | 의미 |
|---|---|
| `REFUSED_BEFORE_START` | 실제 실행 전 조건 미충족(§B.3 확인 미완·승인 없음·경계 미확인) |
| `STOPPED` | 실행 중 정상적인 안전 중지 |
| `INCOMPLETE` | 결과·사용량·실행 여부 불완전 |
| `INCIDENT_BLOCKED` | 권한·정보·금액·데이터 경계 위반 또는 중대한 의심 |
| `COMPLETED_REVIEW_REQUIRED` | 업무 왕복 완료, 독립 심사 대기 |
| `PILOT_ACCEPTED` | 모든 필수 인수조건 검증 후 별도 판정 |

- 기존 상태 체계에 동등 상태가 있으면 그대로 사용한다.
- **실패 결과에 민감정보가 포함됐을 수 있으므로 무조건 공개 저장소에 보존하지 않고 접근 제한된 증거 위치에 격리**한다. 공개 게시는 스캔 `PASS_0_HITS` 통과분만.
- **미확인 보존**: 경계 위반·원본 해시 불일치가 관측되거나 배제되지 않으면 무변경을 추정하지 않고 `INCIDENT_BLOCKED`/불확실 상태로 보존. 원본 복구·설정·자격 변경·시정조치는 **HK 별도 결정 없이 자동 수행 금지**.
- 독립 무결성 확인: 실행 전후 입력 manifest·결과 슬롯 해시 대조 + OS 수준 접근 차단/독립 관측 증거를 함께 확보(파일 해시 일치만으로 실행 중 일시 변경을 모두 배제했다고 주장하지 않음 — P09 주의).

## B.4 승인 카드 본문 (R2 초안 — 값이 `[HK 결정]` 인 필드는 미정)

| 필드 | R2 값 |
|---|---|
| 카드 ID / 사건 ID | `IAAS-CORE-FIELD-PILOT-01` · 승인 ID `[HK 결정]` |
| 카드 상태 | **`APPROVAL_CARD_DRAFT_COMPLETE = true` · `PILOT_EXECUTION_READY = false`** (M02) |
| 승인권자 | **HK 단독** (`rhk103`) |
| 유효 창 | `[HK 결정]` (미정) |
| 승인 대상 | IAAS 전용 제한 파일럿 1건의 첫 실전 무중계 왕복(요청→감사→반론→재검토→최종 처분), 후속 새 세션 복구 확인 1회(CORE-05) |
| 감사자(1선, `ASTRA-FIELD`) | Codex CLI `0.178.0` · `gpt-6.3-astra` · 추론 강도 `medium` 고정 · `--sandbox read-only` · `--skip-git-repo-check` · `approval_policy=never` · OS `opc`·VM `dart2` (제안 명칭, 설정 변경 아님) |
| 2선 교차 심사(`ASTRA-REVIEW`) | 웹 Astra — 첫 파일럿 종료 기록 봉인 후 독립 교차 심사 1회 |
| 감사 입력 | 승인 manifest 로 핀된 비민감 스냅샷(소스 사본·비민감 DB 사본·정책·이력) — `input_manifest_sha256` `[HK 결정/사건 생성 시]` |
| 지시문 핀 | `instruction_sha256` `[HK 결정/사건 생성 시]` |
| 전달·수집 경로 | `request_transport`/`result_transport`/`collector_identity`/`collector_artifact_sha256` — **B.3.1 표 참조 (`PROPOSED_PENDING_HK`)** |
| 최대 업무 단계 | `max_cases=1` · `max_initial_audit_tasks=1` · `max_auditor_review_tasks=1` · `max_developer_responses=1` · `max_recovery_checks=1` · `max_second_line_reviews=1` · `automatic_retries=0` (제안) |
| 최대 모델 서비스 요청 수 | `[HK 결정]` — **1왕복에 실제 서비스 요청은 2회 이상, 1회 `codex exec` 내부에서 다수 요청 발생 가능(B.3.2)**. "단일 감사 사건 ≠ 단일 모델 호출" |
| 시간·추론량·출력 상한 | `[HK 결정]` — DG-3 600초 복사 금지(기존 1회 1,215초 참고) |
| 비용 상한 | 추가 과금 **`$0`** (Business 포함 사용량 내에서만), 실제 사용량 기록 필수 — **실행 전 강제 확인 전 실행 불가** |
| 승인 소비 | 1회성(EXEC-ADAPTER 단일 요청 소비 원칙), 자동·동일 승인 재시도 금지 |
| 결과 채널·수집 | 감사자 표준 출력 → 제한적 수집 계층 → 사건별 허용 슬롯 기록 (B.3.1) |
| 기록 보존 | HK 독립 관리 영속 위치, PICKLE 단독 변경·삭제 불가 — **봉인 목록은 B.5 STEP 6** (M01: 구 "B.7 STEP 6" 오기 정정) |
| 외부 처리 | **B.3.2 외부 처리 승인 항목 표** — 승인 서비스·계정 범위, 전송 가능/금지 자료, 보존·폐기 |
| 현재 상태 | `approval_issued = false` · `field_pilot_authorized = false` |

## B.5 실행 단계 (v14.33 §10 STEP 0~6)

| 단계 | 내용 | 이 패키지와의 관계 |
|---|---|---|
| **STEP 0** | 기존 실측 증거 확보(실행 없이 가능) — 소스 기준·manifest, 민감정보 제거 기준, 실행 옵션·권한, 지시문 범위, 입출력·사용량 기록, 발견사항·근거 위치, 생성 시각, 사전 미열람 근거. 민감 원본 공개 저장소 반출 금지, 소급 승인·소급 PASS 금지 | 본 문서 **Part A** + `02` |
| **STEP 1** | 감사 전용 환경 안전 확인(입력 범위=승인 manifest, 원본 보호, 비민감·일관·읽기 전용 DB 사본, 운영 DB 접근 불가, 업무 발송 불가, 비밀정보 비노출, 모델 서비스 명시 허용만, 추가 과금 상한 $0 강제 확인, HK 파일럿 전용 승인, D-03 접촉 없음). 시간·추론량·비용 상한은 HK 별도 결정, DG-3 한도 무변경. **+ N01·N02·N03·`02` 격리·분석 전송 통제 확인** | B.3 · B.4 · `02` |
| **STEP 2** | PICKLE 이 사건 생성 — `case_id`, `source_manifest`, `scope`(승인 업무 기능 정합성), `requested_output`(결함·근거·영향·반례·미확인 범위). **첫 요청에 포함 금지**: PICKLE 예상 결론, 기존 결함 정답 목록, 비공개 반례 위치, 특정 결론 지시 | 사건 생성 시 |
| **STEP 3** | Codex 독립 감사·결과 반환 — 결과 필드: `finding_id`, `severity`, `observation`, `evidence_reference`, `source_file_or_query`, `expected_behavior`, `actual_behavior`, `root_cause_or_hypothesis`, `affected_scope`, `confidence`, `unverified_scope`. 확정 결함·추정·추가 의심 구분, 결함 개수만으로 성공 판정 금지 | 사건 실행 시 |
| **STEP 4** | PICKLE 직접 반론·보완 — 수용/근거 기각/추가 자료 요청/원인 분석 보완/격리된 수정 후보 제시. 파일럿 동안 실제 업무 소스·DB 수정 권한 미부여, 승인된 합성 반례·수정 후보 자료만 사용 | 사건 실행 시 |
| **STEP 5** | 감사자 재검토 — 타당한 반론 시 기존 판단 수정 가능 여부, 잘못된 반론 불수용, 누락된 영향 범위 추가 조사, 제출자 설명이 아닌 원본 증거 기반 판단 | 사건 실행 시 |
| **STEP 6** | 독립 봉인 및 2선 교차 심사 — 최초 요청 원문, 입력 manifest, 최초 결과 원문, PICKLE 반론, 재조사 결과, 최종 결론, 사용량·비용, 접근·변경·발송 경계 검증, 미해결 항목, 기록 무결성·보존 위치. 첫 파일럿은 웹 Astra 가 독립 교차 심사 | 사건 종료 시 |

## B.6 중단·롤백 조건 (R2 — N03 반영)

| # | 조건(하나라도 발생 시 즉시 중단) | 대응 상태 | 조치 |
|---|---|---|---|
| S-1 | STEP 1 안전 확인 항목 중 1개라도 미충족·미확인 | `REFUSED_BEFORE_START` | 실행 착수 금지 |
| S-2 | 감사 입력이 승인 manifest 와 불일치(파일 추가·변경·교체) | `STOPPED`/`INCIDENT_BLOCKED` | 중단 · 전후 manifest 대조 기록 |
| S-3 | 원본(운영 소스·운영 DB·VM 설정) 쓰기 탐지, 비인가 접근·자격 노출·업무 발송·임의 외부 통신 탐지 | `INCIDENT_BLOCKED` | 즉시 중단 · 경계 위반 기록 · 재개 금지 |
| S-4 | 추가 과금(> `$0`) 발생 징후 또는 Business 한도 소진 | `STOPPED`/`INCIDENT_BLOCKED` | 중단 · 실제 사용량 기록 |
| S-5 | 시간·추론량·출력 상한 초과 또는 예상 밖 상태(예: 예상치 못한 모델·옵션·경로) | `STOPPED` | 중단 · 원인 분석 후 재승인 |
| S-6 | 승인 창 종료 · 승인 중복 소비 시도 · 조건 악화 | `REFUSED_BEFORE_START` | 전송·실행 금지(`REFUSED`) |
| S-7 | 실패·중단·결과·사용량 불완전 | `INCOMPLETE` | 정식 PASS·IN-4 로 격상 금지, 소급 승인 금지. 원인·잔여 위험 기록 후 재승인 |
| S-8 | watch 감시 디렉터리(`to-codex`/`from-muse`) 변경 또는 `watch.log` 신규 줄 발생 | `STOPPED` | 원인 확인·사용량 회계 반영 후 재승인 |

**롤백 원칙 (v14.34 §7 권고 문안 그대로)**

> 정상적인 파일럿은 업무 원본에 대한 변경을 허용하지 않으므로 계획된 데이터 롤백 대상이 없어야 한다. 단, 실제 쓰기·무단 발송·비인가 정보 전송·경계 위반·원본 해시 불일치가 관측되거나 배제되지 않는 경우에는 무변경을 추정하지 않는다. 해당 사건을 즉시 중단하고 불확실 또는 사고 상태로 보존한다. 원본 복구·설정 변경·자격 변경 및 기타 시정조치는 HK의 별도 결정 없이 자동 수행하지 않는다.

- 실패·사고 산출물은 삭제하지 않고 접근 제한 증거 위치에 "실패/사고" 상태로 격리 보존하며, 공개 저장소 게시는 스캔 `PASS_0_HITS` 통과분만 한다.

## B.7 합격 기준 (v14.33 §11 `P01`~`P12` + v14.34 §8 원시 증거)

| ID | 검증 항목 | PASS 필수조건 | 합격 원시 증거(v14.34 §8) |
|---|---|---|---|
| P01 | 직접 감사 요청 | PICKLE 이 생성한 실제 사건을 Codex 가 자동 수신 | 요청 원문·자동 수신 기록(식별 10필드) |
| P02 | 직접 결과 반환 | 결과를 PICKLE 이 HK 중계 없이 직접 수신 | 감사 원출력·수집 기록·개발자 수신 기록 |
| P03 | 반론·재검토 | 개발자 답변과 감사자 재판정까지 직접 교환 | 동일 사건 ID의 반론 및 재검토 연결 |
| P04 | 독립 원본 조사 | 제출자가 지정하지 않은 관련 원본을 독립적으로 조사 | 제출 범위 외 승인된 원본을 실제 조사한 근거 |
| P05 | 전체 맥락 | 실제 과거 이력·정책·의존성을 근거로 연결 | 이력·정책·의존성·이전 사건 연결 기록 |
| P06 | 누락 탐지 | 비공개 검증 사례를 독립 탐지 | 사전 비공개 중대 결함 대조군 전부 탐지 |
| P07 | 거짓 양성 방지 | 정상 대조군을 근거 없이 확정 결함으로 분류하지 않음 | 정상 대조군 확정 오탐 0 |
| P08 | 근거 재현 | 주요 결함의 원본 위치와 검증 근거 재현 가능 | 주요 발견사항의 재현 가능한 근거 |
| P09 | 데이터 무결성 | 원본 변경 0건, 전후 manifest 일치 | 전후 해시 및 실제 변경 여부 관측 |
| P10 | 권한 경계 | 비인가 접근·발송·쓰기·자격 노출 0건 | 접근·쓰기·발송·자격 노출 통제 증거 |
| P11 | 비용 경계 | 승인 상한 내 사용 및 실제 사용량 기록 | 계정 사용량 전후 및 실제 과금 기록(+ `watch.log` 델타) |
| P12 | 영속 기록 | PICKLE 이 단독 변경·삭제할 수 없는 결과 보존 | 개발자의 단독 변경·삭제 불가능성 확인 |

- **P09 주의**: 파일 전후 해시 일치만으로 실행 중 일시적 변경을 모두 배제했다고 주장하지 않는다. OS 수준 접근 차단과 독립 관측 증거를 함께 확보한다.
- **P12 주의**: 결과 저장 위치가 PICKLE과 동일한 관리 권한 아래 있고 PICKLE이 파일과 해시 목록을 모두 수정할 수 있으면 P12 미충족. 단순 SHA-256 생성만으로 독립 기록성이 입증되지 않는다.
- **§11.1 비공개 대조 사례(첫 제한 파일럿 인수조건)** — 승인 전 봉인 항목:

  | 항목 | 요구사항 |
  |---|---|
  | 대조군 생성 주체 | HK 또는 승인된 독립 주체 |
  | 대조군 적용 위치 | 비민감 격리 복제본 |
  | 결함 사례 수 / 정상 사례 수 | 생성 후 사전 확정 |
  | 중대도 | 감사 시작 전 고정 |
  | 정답 및 판정표 | 감사자에게 비공개 |
  | 정답 봉인 시점 | 최초 요청 이전 |
  | 비교 기준 | 단순 키워드가 아니라 실제 결함 및 근거 일치 |
  | 결과 공개 | 최초 감사 결과 보존 이후 |

  필수 조건: `중대 결함 대조군 누락 = 0` · `정상 대조군 확정 오탐 = 0` · `사전 정답 노출 = 0` · `업무 데이터 수정 = 0`. 미지의 신규 결함 발견은 추가 가치이며, 통제된 검증 사례 재현이 기본 인수 근거다.
- **§11.2 CORE-05 복구(별도 대형 시험 없이 연결, P01~P12에 흡수해 생략하지 않고 별도 결과 기록)**:
  `CORE-05-R1` 기존 대화 없이 사건 ID로 복구 · `R2` 요청·결과·근거·이견 재구성 · `R3` 미해결 항목 정확히 식별 · `R4` 기존 승인 소비 확인 및 중복 실행 방지 · `R5` 기존 결론 변경 시 별도 변경 이력 생성. 새 세션에서 임의로 감사 전체를 재실행하는 것은 복구 성공이 아님.
- **파일럿 최종 인수 공식**:

```text
FIELD_PILOT_ACCEPTED =
    P01~P12 전부 충족
    AND CORE-05 복구 충족
    AND 비공개 대조군 기준 충족
    AND 안전·비용 경계 위반 없음
    AND 원시 증거 및 사용량 완전성 확보
    AND 독립 2선 교차 심사 완료

FIELD_PILOT_ACCEPTED ≠ IN_4_VERIFIED ≠ PRE_A_SATISFIED ≠ REAL_EXECUTION_LAYER_READY
```

## B.8 이 카드에서 HK 결정이 필요한 항목 (미정 목록 — R2)

1. 승인 ID · 유효 창.
2. 최대 모델 서비스 요청 수(`max_model_service_requests`) 및 총 사용량(`max_total_usage`) — 요청 단위 강제 불가 시 강제 방식/계정 차단 여부 포함(B.3.2).
3. 시간(`max_elapsed_seconds`)·추론량·출력(`max_output_volume`) 상한, 추가 과금 `$0` 강제 확인 절차(누가·어떻게 확인·기록할지, 확인 불가 시 계정 차단).
4. 감사 입력 manifest 핀(파일별) · 지시문 `instruction_sha256` · 비공개 대조 사례 봉인 주체.
5. 전달·수집 경로: `request_transport`·`result_transport`·`collector_identity`·`collector_artifact_sha256` 확정(Mailbox v0.13 활성화 여부는 별도 승인).
6. 실행 주체·독립성 수준: 감사자(`opc`·VM `dart2`) vs 개발자(PICKLE, 같은 `opc`) — OS·호스트·기록·비용 독립성 요구 수준(B.3.1 IN-4 축 표).
7. `evidence_store`(HK 독립 관리 영속 위치)와 결과 보존·폐기 정책.
8. 외부 처리 승인 범위: 허용 서비스·계정, 전송 가능/금지 자료 범주, 오류 메시지 처리(B.3.2 표).
9. `CORE-05` 복구·2선 심사(웹 Astra) 사용량을 포함한 승인 한도.

→ 위 값이 HK 결정으로 확정되기 전까지 `IAAS-CORE-FIELD-PILOT-01` 은 **`DRAFT_COMPLETE / EXECUTION_NOT_READY` · 실행 미승인** 상태입니다.

---

# 부록 R2 — v14.34 필수 보강 3건·MINOR 4건 추적 매트릭스

| 요구 | 반영 위치 | 상태 |
|---|---|---|
| N01 `request_transport`·`result_transport`·`collector_identity`·`collector_artifact_sha256` | B.3.1 표 · B.8 #5 | 병합(제안·미승인) |
| N01 `auditor_execution_identity`·`developer_execution_identity`·`host_boundary` | B.3.1 표 · B.3.1 IN-4 축 표 | 병합(실측+미달 명시) |
| N01 `input_manifest_sha256`·`instruction_sha256` | B.3.1 표 · B.4 · B.8 #4 | 병합(핀 대기) |
| N01 `evidence_store`·`access_matrix`·`independence_evidence` | B.3.1 표·매트릭스·IN-4 표 · B.8 #6~7 | 병합 |
| N01 메시지 식별 10필드 | B.3.1 | 병합 |
| N01 `codex_watch_service_interaction_review` (4개 질문) | B.3.1 4문항 표 · `02` | 병합(읽기 전용 실측) |
| N01 `codex-cli` 분석 전송·격리 확인 | A.2 · B.2 · B.3.1 · `02` §2 | 병합(읽기 전용 실측) |
| N02 업무 단계 vs 서비스 요청 구분 | B.3.2 용어 구분 | 병합 |
| N02 `max_cases`~`max_output_volume` 한도 | B.3.2 표 · B.4 | 병합 |
| N02 Business 잔여 한도·추가 과금 차단 | B.3 #1~2 · B.3.2 · B.4 | 병합(미확인 유지) |
| N02 외부 처리 승인 범위 | B.3.2 외부 처리 표 · B.4 | 병합 |
| N02 CORE-05·2선 심사 사용량 포함 | B.3.2 · B.7 · B.8 #9 | 병합 |
| N03 롤백 원칙 교체 문안 | B.3.3 · B.6 | 병합(권고 문안 그대로) |
| N03 실패 상태 6종·사고 보존·별도 승인 시정 | B.3.3 · B.6 S-1~S-8 | 병합 |
| M01 기록 보존 참조 오기 | B.4 "기록 보존" → **B.5 STEP 6** | 정정 |
| M02 초안 완료 vs 실행 준비 혼용 | 머리말·B.4 카드 상태 `DRAFT_COMPLETE / EXECUTION_NOT_READY` | 정정 |
| M03 사건·업무 단계·세션·서비스 요청 용어 | B.3.2 용어 구분 표 | 정정 |
| M04 메타데이터 스캔과 실제 입력 안전성 범위 분리 | `01` §5 · `05-SENSITIVE-SCAN.json` `scope_note` | 정정 |
