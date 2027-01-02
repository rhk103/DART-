# 07 — 최초 실제 FIELD-PILOT `HK` 승인 카드 초안 (`G-FIELD-05`)

> **초안(DRAFT) — 승인 발급이 아니다.** 이 카드 자체로 어떤 실행·통신·설정 변경도 승인되지 않는다.
> 상태: `approval_issued = false` · `field_pilot_authorized = false` · `field_egress_authorized = false` · `real_execution = BLOCKED`

- 연계: Astra Handover v14.47 §G-FIELD-05, §12 ⑤ · 이번 패키지 `04-EGRESS-PROPOSAL.md` · `06-RESOURCE-COST-READINESS.md`
- 범위: IAAS 전용(`d03_mixed=false`, `fv_mixed=false`) · 운영 `dart2`·운영 DB·`rhk103/dart` 접촉 0 · GitHub App 변경 0 · `REAL_663` 미포함

---

## 1. 한눈에 (HK 결정용 요약)

| 항목 | 내용 |
|---|---|
| 무엇을 | 격리 검증 VM `iaas-osval-01`에서 **승인된 목적지 1곳**으로의 FIELD-EGRESS 실측 → 그 결과(26검사)를 지배 이벤트로 원장에 기록 → 그다음 **최초 실제 AI 감사 파일럿 1회**(모델 호출 1회, 소형 비민감 입력) |
| 무엇을 안 함 | 운영 VM·운영 DB, 실제 프로젝트 입력(712 MB DB 등), 자격증명 미러 설치, `--add-dir`/workspace-write, 유료 과금(0), 재시도 자동화, `REAL_663`, CORE 공식 실증 |
| 목적지 | **HK 선택 필요** — `04-EGRESS-PROPOSAL.md` 옵션 ① `chatgpt.com:443`(권장) / ② +`auth.openai.com` / ③ `api.openai.com` / ④ 승인 안 함 |
| 비용 | 추가 과금 상한 `0 microusd` · 크레딧 잔액 `US$0.00`·자동 충전 OFF(01-01 UI 스냅샷 승계) · `actual_billing_microusd=null` · 유료 증설 0 |
| 예상 소요 | FIELD-EGRESS 5~15분 + 원장 결속 5분 + 소형 입력 파일럿 10~60분 (자원 사전 측정 포함) |
| 중단 | watchdog 기한 초과→자동 롤백(rc24) · allowlist/정책 verify 실패→중단 · 비승인 통신 시도 시 nft drop→중단 · 토큰 만료→FAIL_CLOSED · 메모리 여유 < 64 MiB·OOM→진행 금지 |
| 독립성 | 이벤트는 `SUBMITTER_ASSERTED_EVENT`·`external_anchor=NOT_CONFIGURED`·`independent_pass_promoted=false` — **IN-4 자동 충족 아님** |

---

## 2. 승인 후보 범위 (하나의 승인 단위)

### 2.1 승인 후보 ②-a — FIELD-EGRESS 실측 (목적지: HK 명시)

| 항목 | 값 |
|---|---|
| 대상 VM | `iaas-osval-01` (비-DART 폐기 가능 검증 VM, Oracle Linux 9.8, 1-OCPU, 498 MiB RAM) |
| 승인 목적지 | **HK가 옵션 ①~③ 중 명시한 FQDN만** (`chatgpt.com` 등) |
| 포트/프로토콜 | TCP 443(TLS) 필수 · 차단 확인용 비승인 목적지/IP:443·승인 호스트:80 |
| 연결 횟수·전송량 | 승인 호스트 ≤ 6회, 비승인 차단 확인 ≤ 3회, 전송량 수십 KB 이하(헤더·핸드셰이크만) |
| 자격증명 | **미사용** (프로브에 인증 헤더 없음) |
| 모델 호출 / 유료 | **0회 / 0 microusd** |
| 합격 조건 | `04-EGRESS-PROPOSAL.md` §4 표 전 항목(도달·TLS 신원 일치·핀·비승인 차단·DNS 차단·정책 소유·리다이렉트 통제) · 26검사 PASS + 신원/리다이렉트 추가 증거 |
| 실패 시 | NOT_RUN 유지 또는 FAIL 기록(성공 주장 금지), 원상 유지 |

### 2.2 승인 후보 ②-b — 최초 실제 AI 감사 FIELD-PILOT (선행조건 충족 후)

| 항목 | 값 |
|---|---|
| 선행조건 | ① FIELD-EGRESS PASS ② 소형 입력 자원 적합성 측정 통과(`06` §4) ③ 상한 4종 HK 확정 ④ 목적지 승인 |
| 실행 대상 | `iaas-osval-01`의 설치본(아래 §3의 실행 대상 커밋·설치 매니페스트·실측 호스트로 **실행 시점 고정**) |
| 클라이언트 | `codex-cli 0.178.0` (read-only 샌드박스, `--skip-git-repo-check`, `--sandbox read-only`, `--add-dir` 0, 텔레메트리 0) |
| 인증 | `opc`의 ChatGPT Business `auth.json`을 샌드박스 tmpfs에 **읽기 전용** 바인드(복사본 미설치, 토큰 회전 없음, 만료 시 FAIL_CLOSED) |
| 감사 입력 | **비민감 소형 합성 입력 1건** (실제 DART/운영 데이터 0 · 민감정보 스캔 통과분) — 전체 맥락 감사 아님 |
| 모델 요청 | **최대 1회** (재시도 0) · 모델 `gpt-6.3-astra` · reasoning effort 상한 HK 확정 |
| 상한(제안) | `max_model_requests=1` · `max_execution_time=600~1800s` · `max_output_bytes=1,048,576` · `max_paid_usage_microusd=0` |
| 결과 기록 | `05-GOVERNED-LEDGER-BINDING/iaas-governed-bind.py`로 `NEGATIVE_CHECKS_RESULT` 원장 append→verify→head, 증거 추출 |
| 비용 | 추가 과금 **0** (초과 시 즉시 중단) |

### 2.3 이 승인에 포함되지 않는 것 (별도 승인)

운영 `dart2` APPLY · 운영 DB 접근 · 실제 프로젝트 입력 사용 · GitHub App 변경/일시중지 해제 · `REAL_663` · CORE-01~05 공식 실증 · `HK-D7` · 전체 맥락(712 MB) 감사 · 유료 인스턴스 증설.

---

## 3. 대상 식별 (역할 분리 — 실행 시점에 고정)

v14.47 §15.6 지적: 감사자료 **게시 커밋**과 **실행 대상 커밋**은 다르다. 혼동하지 않는다.

| 식별자 | 현재 값 | 역할 | 실행 시점 |
|---|---|---|---|
| 감사자료 게시 커밋 | `8fcc7ca0adee523fab4bdbab6b0c75782c409e2c` | 직전 R6R9 패키지가 게시된 커밋(기준선) | 고정 |
| 합성 실행 대상 커밋 | `78edc32407ace5a6299b2d13f5bb4bb48ed5d689` | R6~R9 실증에 쓰인 대상(참고) | 이력 |
| **차기 실행 대상 소스 커밋** | **실행 승인 시점에 고정 필요** (`<TARGET_COMMIT_40HEX>`) | 이번 패키지 패치본이 들어간 설치 대상 | 승인 카드 발행 전 HK/Astra 확인 |
| **설치 매니페스트 sha256** | **실행 시점 재계산** (`ARTIFACT-MANIFEST.sha256` — 이 패키지 값 `b38dc1d2…`, 게시 시 변경 가능) | 설치 파일 10종 지문, HK 결정 서명 대상 | 고정 |
| **실측 호스트 ID** | **실행 시점 측정** (`iaas-host-v1-` + sha256(/etc/machine-id)[:32]) | 소비 기록·apply report·봉투 3자 바인딩 | 고정 |
| **입력자료 해시** | **실행 시점 고정** (비민감 소형 합성 입력 파일 sha256 목록) | 감사 입력 무결성 | 고정 |
| 합성 결정(증거) | `HK-DEC-20270102-8601` / `EXEC-OSVAL-R6R9-APPLY-0001` | R6~R9 합성 소비 이력(재사용 불가, 단일 사용) | 이력 |

---

## 4. 권위·일회성·철회·만료·증거 보존 (승인 후보에 포함)

| 요소 | 계획 |
|---|---|
| 승인 권위 | **HK 단독** — HK 본인 기기 전용 ed25519 개인키로 `iaas.hk_decision.1` 서명(`verify-hk-decision.sh`의 `ssh-keygen -Y verify`) |
| 결정 유형 | `EXECUTION_APPROVAL`, `single_use=true`, 대상 commit/manifest/host/case 결속 |
| 일회성 소비 | `verify-hk-decision.sh`가 `/var/lib/iaas-decisions/consumed/<decision>.consumed.json`로 **검증·소비 이전**에 기록(소비 실패 시 rc2 거부) |
| 철회 | 철회 원장(`revocation-ledger.json`)에 `REVOKE` 결정 등록 시 즉시 거부 |
| 만료 | `valid_from`/`valid_until` 창(예: 승인 후 24시간) 경과 시 거부 |
| 독립 증거 보존 | `iaas-collector append` 원장(해시 체인·root:root 0600) + 증거 추출 파일(봉투·원장 레코드·head)을 패키지·외부 보관에 복사 |
| 구현 주체와 인수 분리 | 제출자 이벤트는 `SUBMITTER_ASSERTED_EVENT`로만 저장, `independent_pass_promoted=false` 유지 — 최종 인수는 독립 검토(Astra) 몫 |
| 실제 자격증명 최소 노출 | `auth.json`은 샌드박스에 읽기 전용 바인드만, **복사본 미설치, 내용 미기록, 해시·존재만 기록** |
| 비민감 승인 입력 | 승인 카드·결정 JSON에 실명·이메일·토큰·호스트 원문 machine-id 0건 |

---

## 5. 중단·복구 조건 (실행 중 자동 판정)

| 조건 | 동작 | 종료 코드·상태 |
|---|---|---|
| 실행 기한 초과 (`max_elapsed_seconds`) | watchdog이 자식 종료 확인 후 자동 롤백 | rc24, `ROLLBACK_VERIFIED`/보존 |
| watchdog 종료 미확정 (`observation_complete=false` 등) | **보호·원본·증거 보존, 파괴적 복구 금지** | rc32 `ROLLBACK_FAILED` |
| 프로세스 관측 미확인(pgrep 오류·UID 미식별) | 보호 해제 전 중단 | rc30 `PROCESS_OBSERVATION_UNVERIFIED` |
| 마커 신원 불일치(모든 제거 분기) | 트리 보존·중단 | rc32 `PRESERVATION_UNVERIFIED` |
| allowlist/테이블 verify 실패·정책 소실 | 실행 거부·중단 | rc8 계열 |
| 비승인 목적지 통신 시도 | nft 기본거부 drop(증거 카운터 기록) | 연결 차단 |
| 토큰 만료(읽기 전용 인증) | FAIL_CLOSED, 자동 갱신 없음 | 중단 |
| 메모리 여유 < 64 MiB·OOM·지속 스와핑 | FIELD-PILOT 진행 금지 | `NOT_VERIFIED_RESOURCE_LIMIT` |
| 결과가 PASS 아님(FAIL/INCOMPLETE) | 그대로 원장에 보존(`FAIL_EVIDENCE_PRESERVED`), 승격 없음 | 기록 |
| 롤백 실패 | **자동 재실행·자동 복원 금지**, 수동 점검 | rc31/32/33 |

- 실행 전후: `codex-watch` 무변경·`watch.log` 신규 줄 0·`seen.json` SHA 불변 확인(운영 VM에는 접근하지 않음 — 파일럿은 검증 VM에서만).
- 증거 추출 후 검증 VM은 사전 스냅샷과 대조해 원상 유지(승인된 bubblewrap만 유지).

---

## 6. 독립성 경계와 정직한 한계

```text
SUBMITTER_ASSERTED_EVENT = 1 (R7 이력) · NEGATIVE_CHECKS_RESULT governed 실증은 이 패키지에서 오프라인만
external_anchor          = NOT_CONFIGURED
independent_pass_promoted = false
IN-4                     = false (자동 충족 없음)
CORE                     = 0/5 · P01~P12 = 0/12 · PRE-A = NOT_RUN · PRE-B = NOT_RUN · HK-D7 = NOT_ISSUED · REAL_663 = NOT_RUN
```

- 검증 VM 정상 설치 ≠ 운영 설치 승인 / 합성 소비 ≠ 실제 HK 권위 원장 / 합성 이벤트 ≠ 실제 감사 결과 독립 재판정 성공.
- 자원: 498 MiB VM은 **전체 맥락 감사에 부적합**으로 평가(§`06`). 소형 입력 파일럿도 사전 측정 통과 전에는 실행하지 않는다.
- 실시간 사용량·과금 강제는 `PARTIAL`이며, 추가 과금 차단은 "크레딧 0 + 자동 충전 OFF" 스냅샷 근거다(하드 지출 상한 미관측).
- `auth.json`은 승인된 모델 호출을 위해 감사 클라이언트 프로세스에 노출된다(분리 불가 — 기존 정직한 한계 승계).

---

## 7. HK 결정란 (택1)

| 선택 | 의미 |
|---|---|
| **① 승인 — FIELD-EGRESS만 먼저** | 명시 목적지(옵션 ①/②/③ 중 선택)로 FIELD-EGRESS 실측 → 결과 보고 후 FIELD-PILOT 별도 결정 (**권장**) |
| ② 승인 — FIELD-EGRESS + 소형 입력 FIELD-PILOT 조건부 | 선행조건(§2.2 ①~④) 충족 시 진행, 하나라도 미충족이면 중단 |
| ③ 보류 | 추가 보완·질문 후 재상정 |
| ④ 반려 | 진행 안 함 |

- 승인 목적지 선택: `[ ] ① chatgpt.com  [ ] ② +auth.openai.com  [ ] ③ api.openai.com  [ ] ④ 승인 안 함`
- IPv6: `[ ] 현행(해석된 글로벌 유니캐스트 v4+v6) 유지  [ ] v4만`
- 상한 4종(제안값 수용 여부): `[ ] 수용 (요청 1회·30분(또는 10분)·출력 1 MiB·유료 0)  [ ] 직접 지정: ______`
- 실행 창: `[ ] 승인 후 24시간 내 1회  [ ] 지정: ______`

> HK의 명시적 승인(서명된 `iaas.hk_decision.1`)이 있을 때에만 실행한다. 이 카드의 어떤 문구도 승인 발급을 대신하지 않는다.
