# IAAS Track A — Pickle ↔ Astra 조기 통신 연동 가능성 점검 · 반자동/자동 방안 · 최소 승인 패키지

- **산출물 버전:** 1.0.0 (`IAAS-TRACK-A-EARLY-INTEROP-20261228`)
- **생성:** 2026-12-28 19:10:00 KST · Pickle (Track A)
- **근거 방향:** Handover v11.4 (2026-12-28 18:51:46 KST) · hk 작업 승인 `#175552` (2026-12-28 18:58:08 KST, 선택지 ①)
- **작업 성격:** 읽기·분석·오프라인 설계 전용. **신규 외부 연결·인증·공유·외부 AI 호출·GitHub 변경·Actions·네트워크 요청·비용 발생 0건.**
- **무변경 확인:** 동결 112파일 · 실행 계층 v1.0.0 30파일 · R1 35파일 · `/workspace/dart`(HEAD `2d06f5234018261301610ca72474a69fda299223`) 변경 0.
- **상태:** 분석·설계 완료. **실제 외부 왕복은 아직 수행하지 않았으며, 01 최소 승인 패키지의 hk 승인 전에는 수행하지 않는다.**

---

## 0. 핵심 결론

| 질문 | 답 |
|---|---|
| 지금 Pickle ↔ Astra **L1 반자동** 통신 연동이 가능한가? | **가능성이 높다(부분 확인).** Pickle은 공개 감사 저장소 `rhk103/DART-`에 원본을 커밋 고정으로 게시할 수 있고(오늘 18:17 KST 실제 업로드 285파일 확인), Astra는 그 공개 raw 원문을 직접 열람한다(오늘 D-03 v8.27/v8.30/v8.31이 `raw.githubusercontent.com` 커밋 고정 링크를 각 19곳 인용). 다만 실제 왕복 1회(합성) 시험 전이므로 일부 항목은 미확인이다. |
| hk 개입 없는 **완전 자동** 연동이 현행 자산만으로 가능한가? | **불가(구조적).** Astra는 웹채팅 전용이고 API 키·에이전트 러너·인바운드 채널·쓰기 수단이 없다. Pickle이 Astra를 깨울 수단도, Astra가 Pickle로 자동 회신할 수단도 없다. Capriole API 키 경로(후보 3)는 신규 인증·월 `$15` 크레딧·자동 호출 약관 확인이 필요해 별도 승인 대상이다. |
| 현실적 최선은? | **권장 1순위(C1):** `rhk103/DART-` 공개 감사 저장소 + 커밋 고정 링크 반자동. **hk 개입은 회차당 2줄**(Astra에 링크·요청 1줄 전달, Astra 회신을 Pickle 채팅에 1회 붙여넣기). 파일 다운로드·분할·업로드 0. **Pickle 측 상태·기록은 Durable Mailbox v0.13 코어 재사용(C4)** + transport adapter(v0.14 계약 설계)로 구성. |
| 첫 실전 협업 | **`IAAS-EL-R1-PILOT-001`**: 먼저 민감정보 없는 합성 왕복 `IAAS-SYN-ROUNDTRIP-001` 1회 → 통과 시 실행 계층 R1 35파일(EL-01~08 교정) L1 감사 협업. |
| 지금 필요한 결정 | **`01-MINIMAL-INTEROP-APPROVAL-PACKAGE.md/.json` 단일 승인 단위 `IAAS-EARLY-INTEROP-L1-PILOT-001`에 대한 hk 승인.** 추가 비용 `$0`, 신규 인증·계정·키·Actions `0`, 663건 실행 `0`. |

---

## 1. 조사 범위·방법·경계 집행

- **조사 방법:** 로컬에 이미 존재하는 증빙만 대조·검증했다. 외부 네트워크 요청·GitHub API 호출·`gog` 호출·브라우저 사용 0건.
- **검증 명령(로컬·읽기 전용):** 각 동결 산출물 폴더에서 `sha256sum -c SHA256SUMS.txt` 실행 → `iaas-execution-layer-r1` **34/34 OK**, `iaas-mailbox-offline-v013` **6/6 OK**, `iaas-exec-adapter-v011` **6/6 OK**, `iaas-offline-e2e-integration-01-v012` **15/15 OK**.
- **참고 스캔:** R1 35파일(공개 게시 후보)에 대해 email·전화번호·IPv4·`/home/opc`·개인키 헤더·`gh*_` 토큰·`rhk103` 문자열 패턴 **0건**(패턴 스캔이며 정식 비밀값 스캔은 게시 직전 실행 예정).
- **경계 집행 결과:** 파일 생성은 이 산출물 폴더에만 수행. `/workspace/dart`·동결 112파일·v1.0.0 30파일·R1 35파일·다른 트랙 산출물 무변경. 외부 연결·인증·공유·외부 AI 호출·비용 0.
- **용어 상태 표기:** `CONFIRMED_SUPPORTED(확인됨)` / `PARTIAL_CONFIRMED(부분 확인)` / `UNCONFIRMED(미확인)` / `NOT_SUPPORTED(현행 불가)`. 추측은 "추정(추론)"으로 표기했다.

---

## 2. 5대 필수 요소 현실 가능성 매트릭스

> 상세 기계 판독본: `02-FIVE-ELEMENTS-MATRIX.json`

| 요소 | 핵심 질문 | 종합 판정 | 확인된 사실(근거) | 미확인·한계 |
|---|---|---|---|---|
| **E1 송신** | Pickle이 감사 요청·승인 산출물을 Astra에 실제로 보낼 수 있는가? | **PARTIAL_CONFIRMED (반자동 가능)** | Pickle → `rhk103/DART-` 공개 저장소 신규 폴더 커밋 게시 **확인됨**(오늘 18:17 KST 커밋 `5aebe398…`, 285파일, raw 285/285 HTTP 200·SHA 일치; 상시 규칙 `#167146`, `memory/USER.md §4`). 게시물을 Astra가 커밋 고정 raw 링크로 직접 열람 **확인됨**(D-03 v8.27·v8.30·v8.31 각 19곳 raw 링크 인용, v8.30 "GitHub에 올라온 원문을 직접 조사한 결과"). | Pickle → Astra 직접 푸시(API·웹훅·MCP·이메일) **불가**(Astra 웹채팅 전용·API 키 없음·피클 도구에 MCP/웹훅 없음). 게시물 도달에는 **hk가 링크 1줄 전달**이 필요(자동 통지 불가). Astra의 디렉터리 목록·대용량 파일 열람 한도는 미확인 → `MANIFEST.json`에 개별 raw URL·SHA 목록 제공으로 보완(미시험). |
| **E2 수신** | Astra가 요청·원본에 실제로 접근할 수 있는가? | **PARTIAL_CONFIRMED (L1 가능, L3 불가)** | Astra가 승인·공개 제출 원본을 직접 읽음 **확인됨**(같은 D-03 문서들: 코드·보고서·시험로그·SHA256SUMS 원문 인용). | 비공개 원본·VM·Pickle workspace·private GitHub 독립 조사 **불가**(Phase 0: Astra L1, 외부 AI 자격 0; `rhk103-iaas-lab` 비공개 저장소는 피클 앱에도 미공유·AI 접근 경계상 금지). 추가 자료 요청→addenda 게시→재열람 왕복은 **미확인(시험 전)**. |
| **E3 기동** | hk가 대화를 열지 않아도 감사 작업이 시작될 수 있는가? | **NOT_SUPPORTED (자동 불가)** | Pickle 측 자동 준비·감시는 **확인됨**(`check.sh` 조건 스케줄 every 5m 실물, 앱 종료 후에도 체크·핸드오프 지속 관측 — Phase 0 E31/E32). 반자동 흐름은 D-03에서 사실상 작동(업로드 1~2분 뒤 Astra 감사 문서: 18:17 → 18:18:39). | hk 개입 없는 Astra 자동 기동 **불가**(웹채팅 전용·API 키/에이전트 러너/인바운드 0; Astra 본인도 Handover v11.4 §6에서 "새 메시지를 상시 감시하거나 자율 회신 확인되지 않음" 명시). Capriole API 키 자동 호출은 **미확인**(키 미발급·약관·과금). |
| **E4 회신** | Astra의 결과를 Pickle이 실제로 받을 수 있는가? | **PARTIAL_CONFIRMED (붙여넣기 반자동)** | hk가 Pickle 채팅에 붙여넣은 Astra 원문을 Pickle이 `attachments/YYYY-MM-DD/Pasted text-*.txt`로 저장·해시 보존하는 구조 **확인됨**(오늘 첨부 5건 포함 모든 Astra 회신이 이 경로). | Astra → Pickle 자동 회신 **불가**(Astra는 GitHub·이메일·워크스페이스에 쓰지 못함; Gmail은 Pickle→사용자 발신만 가능, Astra 메일함 없음; Drive 꺼짐; GitHub Issue/PR 댓글은 Astra 신원·토큰 필요 → 신규 계정·자격증명 없이는 불가). 구조화 `IAAS-ASTRA-REPLY-V1` 파서·mailbox 임포터는 **미구현(파일럿에서 구현·시험)**. |
| **E5 연속성** | 양측 세션이 바뀌어도 이전 상태를 복원할 수 있는가? | **PARTIAL_CONFIRMED (Pickle 강, Astra 제약)** | Pickle 측: Durable Mailbox v0.13 append-only 해시체인·복구 증거·세션 epoch 펜싱·커서 — **오프라인 검증 완료**(130/130 PASS, E2E 109/109 PASS, 장애 17지점 일치). workspace는 세션·서브에이전트 교체 후에도 유지. | **Astra 세션 기억 불가** — 웹채팅 이력은 브라우저 탭 보관(Phase 0 T11), API도 stateless. 보완: 매 라운드를 자기완결형 case 폴더(요청·MANIFEST·이전 회신 커밋 고정)로 남겨 새 세션도 링크로 복원(미시험). 실 pilot용 영속 경로·transport adapter는 미구현. |

### 2.1 상세 판정 요약

- **E1 송신:** `E1-01` Pickle→공개 repo 게시 `CONFIRMED_SUPPORTED` · `E1-02` Pickle→Astra 직접 푸시 `NOT_SUPPORTED` · `E1-03` 게시물→Astra 열람 `PARTIAL_CONFIRMED`.
- **E2 수신:** `E2-01` 승인·공개 제출 원본 직접 열람 `PARTIAL_CONFIRMED` · `E2-02` 비공개 원본·VM·workspace 독립 조사 `NOT_SUPPORTED` · `E2-03` 추가 원본 요청 왕복 `UNCONFIRMED`.
- **E3 기동:** `E3-01` Pickle 자동 준비·감시 `CONFIRMED_SUPPORTED` · `E3-02` hk 무개입 Astra 자동 기동 `NOT_SUPPORTED` · `E3-03` hk 1줄 반자동 기동 `PARTIAL_CONFIRMED` · `E3-04` Capriole API 자동 호출 `UNCONFIRMED`.
- **E4 회신:** `E4-01` Astra→Pickle 자동 회신 `NOT_SUPPORTED` · `E4-02` hk 1회 붙여넣기 반자동 수신·기록 `PARTIAL_CONFIRMED` · `E4-03` API 직접 수신 `UNCONFIRMED`.
- **E5 연속성:** `E5-01` Pickle 세션 교체 복원 `CONFIRMED_SUPPORTED` · `E5-02` Astra 세션 자체 복원 `NOT_SUPPORTED` · `E5-03` 공통 단일 원장(설계) `PARTIAL_CONFIRMED`.

**결론:** 현행 자산으로 **L1 반자동 연동**이 현실적 최선이며 실행 가능성이 높다. **완전 자동(자동 기동+자동 회신)은 현행 자산만으로 불가**하고, 후보 3(API)은 별도 승인·약관 확인·독립성 설계가 필요하다.

---

## 3. 후보 경로 비교

> 상세 기계 판독본: `03-CANDIDATE-PATHS-COMPARISON.json`

| 항목 | **C1. GitHub 공개 감사 저장소(`rhk103/DART-`) + 커밋 고정 링크 반자동** | C2. Google Drive / Gmail | C3. Capriole(Astra) API 완전 자동 | C4. Durable Mailbox v0.13 재사용 매핑 |
|---|---|---|---|---|
| 현행 가능성 | **가능(승인 조건)** — 1순위 | **불가(현행)** | **불가(별도 승인 필요)** | **부분** — C1의 기록 계층 |
| 비용 | **추가 `$0`** | `$0` | 기존 월 `$15` 크레딧 소진(예: 100K 입력+5K 출력 ≈ `$0.086/회`; 이월 없음) | `$0` |
| 보안·공개 | 공개 인터넷 게시(영구 Git 이력). 비민감 승인 산출물만, 커밋 전 스캔 0건 | Drive 꺼짐·공개 링크 승인 필요; Gmail 발신은 사용자 명의 | API 키=신규 자격증명, 코드 외부 전송, 자동 호출 약관 미확인(12-08 자동 검열 이력) | 로컬 append-only, at-rest 암호화 없음 |
| hk 개입(회차당) | **2줄**(링크·요청 1줄 전달 + 회신 1회 붙여넣기). 파일 다운로드·분할·업로드 0 | 2줄 + Drive 켜기·공유 설정 | 초기 키 발급 1회 후 0 | 해당 없음 |
| 독립성 | **높음** — 커밋 고정 원본 직접 열람, Git 이력 불변(규칙), hk만 승인 | 중간 — 편집 가능, 버전 이력이 Git보다 약함 | **약함·불명** — Pickle이 호출·컨텍스트 구성, stateless, 브라우징 미확인 | 기록 무결성 강함 / 실주체 적용은 v0.14 필요 |
| 자동화 수준 | 반자동 | 반자동 이하 | 완전 자동 가능성(호출자=Pickle) | 전송 계층 아님 |
| 주요 제약 | 공개 게시 승인 필요, hk 중계 없으면 정지, Astra 디렉터리 열람 한도 미확인 | `google_workspace.drive` 꺼짐; Astra 메일함·계정 없음 → 회신 경로 불가 | 키 미발급, 약관 미확인, 비용·한도, 세션 기억 없음 | 합성 전용 주체·임시 경로·AUDITOR→SENDER 미지원·transport 없음 |
| 추천 순위 | **1** (권장) | 4 (제외) | 3 (2단계 후보) | 2 (C1과 결합) |

**권장안 = C1 + C4 (Pickle 측 기록 계층):**
1. 현행 자산으로 **실제 작동 근거가 있는 유일한 송신 경로**다(오늘 18:17 KST 업로드 → 18:18:39 KST Astra 감사 문서).
2. 추가 비용 `$0`, 신규 인증·계정·설정 변경 `0`.
3. 원본 직접 열람 + 커밋 불변 기록으로 L1 독립성 요건을 충족할 수 있다.
4. hk 중계가 "파일 다운로드·분할·업로드"에서 **1줄 전달 + 1회 붙여넣기**로 축소된다.
5. 완전 자동이 현행 불가임이 확인됐으므로, 반자동 L1로 먼저 실전 협업을 시작하는 것이 Handover v11.4 ②의 "반자동 우선 대안 확보"에 부합한다.

---

## 4. 권장 1순위 상세 흐름 (L1 반자동)

```text
[Pickle] 감사 요청·원본 준비 (mailbox 기록, 민감정보 스캔 0)
   │  자동: rhk103/DART- 승인 경로에 단일 비강제 커밋 (커밋 고정 링크 생성)
   ▼
[Pickle] hk용 "1줄 프롬프트" 카드 생성: "Astra, <case_id> 검토해줘. 원본: <commit URL> 회신은 IAAS-ASTRA-REPLY-V1 로"
   │  (Pickle은 Astra 대화에 직접 접근하지 않음)
   ▼
[hk] Astra 대화에 그 1줄 전달  ───────────────  hk 행동 ①
   ▼
[Astra] 공개 repo raw 원문 직접 열람·SHA 확인·독립 감사 → IAAS-ASTRA-REPLY-V1 회신
   ▼
[hk] Astra 회신을 Pickle 채팅에 원문 그대로 붙여넣기  ──  hk 행동 ②
   ▼
[Pickle] 원문 파일 저장·SHA-256·스키마·대조 → mailbox RELAY_PROVENANCE 기록 → 결과 보고 (승인은 hk만)
```

- **현행 대비 절감:** 파일 다운로드·10파일 분할·다중 업로드·복사·재전달을 제거. 파일 전달은 Pickle 자동(1커밋), hk는 회차당 2줄.
- **실패 시:** 각 단계 게이트에서 불일치·민감정보 hit·비용·인증 요구가 나오면 즉시 중단하고 원문 보존 후 hk 보고(자동 재시도 0).
- **Astra 회신 형식(`IAAS-ASTRA-REPLY-V1`):** `case_id`, `reply_to_message_id`, `round`, `auditor="ASTRA"`, `verdict(PASS|FAIL|BLOCK)`, `rationale`, `artifacts_verified[{artifact_id, sha256}]`, `findings[]`, `additional_material_requests[]`, `approval_issued=false`, `issued_at_utc`.
- **중요(독립성):** 반자동 임포트에서는 Astra의 세션을 위조하지 않는다. `RELAY_PROVENANCE {relayed_by: HK, channel: pickle_chat, raw_sha256}`를 기록하고 hk 확인(ack) 뒤에만 상태를 전진시킨다(v0.14 계약 G-04).

---

## 5. Durable Mailbox v0.13 재사용 매핑

> 상세: `06-DURABLE-MAILBOX-REUSE-MAP.json` · 원본: `/workspace/downloads/iaas-mailbox-offline-v013/durable_mailbox.py` (120,432B, sha256 `834fbcbacd3381527a4dac65bbdbf3ddd7cf964f8ae4b6e022d4ae8b4c64a4be`, 130/130 PASS, **동결·무수정**)

### 5.1 그대로 재사용 (코드 참조)

| ID | 모듈 | 재사용 내용 |
|---|---|---|
| R-01 | Case/artifact/evidence_ref 스키마 (`create_case` L1840 등) | `case_id·submitter·auditor·approver·artifacts[{artifact_id, sha256, size_bytes}]·evidence_refs` — 산출물 SHA 필수·증거참조 해시 일치 강제 |
| R-02 | 역할 분리 (`_validate_party_separation` L1812) | SENDER(Pickle)·AUDITOR(Astra)·APPROVER(hk) 고정, 자기판정·자기승인 원천 차단 |
| R-03 | 메시지 봉투·해시·결정적 ID (`submit_message` L1918, `derive_message_id` L187) | `message_id·seq·stream_id·idempotency_key·payload_sha256` — REQUEST.json과 reply 대조에 그대로 사용 |
| R-04 | 상태기계·판정값 (L114~121) | `SUBMITTED→RECEIVED→JUDGED→ACKED`, verdict `PASS|FAIL|BLOCK` |
| R-05 | 멱등성 | `(sender_id, idempotency_key)` 중복 제출 억제·payload 충돌 탐지 |
| R-06 | 스트림 순서·커서 | `advance_cursor`·`detect_ordering` — 커서 롤백 차단·누락 탐지 |
| R-07 | 세션·epoch 펜싱 | `open_session`·`resume_session` — 구 epoch 세션 차단 |
| R-08 | append-only 해시체인·내구성·복구 | `AppendOnlyStore`·복구 증거 원자 교체 — 130/130·109/109 PASS |
| R-09 | 무결성 검증·스냅샷 | `verify_message`·`snapshot` |

### 5.2 v0.14 최소 계약 변경이 필요한 공백 (G-01~G-07)

| ID | 공백 | 현행 v0.13 | L1에 필요한 것 |
|---|---|---|---|
| **G-01** | 실주체 등록 불가 | `register_principal`(L1790)이 `*_SYNTHETIC`·`synthetic=True`만 허용 | 실주체(PICKLE/ASTRA/HK)용 `principal_mode=REAL_L1`(별도 승인 한정), `real_ai_independence_verified=false` 유지 |
| **G-02** | 임시 경로·상한 | `DEFAULT_TEMP_ROOT=/workspace/.tmp/iaas_transition_01/track_c`, 11파일/20MB | 영속 경로 `/workspace/iaas-interop/` + pilot 승인 상한 |
| **G-03** | AUDITOR→SENDER 방향 메시지 없음 | `submit_message`는 SENDER→AUDITOR만 | 추가 자료 요청 메시지 종류(또는 transport 요청 레코드) |
| **G-04** | 사람 중계 회신 출처 기록 없음 | `receive/judge/ack`는 행위자 본인 세션 요구 | `RELAY_REPLY_INGESTED_V0` provenance 기록 + hk 확인 후 전이 (**Astra 세션 위조 금지**) |
| **G-05** | 전송 계층 부재 | 로컬 프로세스 내 함수 호출만 | `iaas_interop_transport_github_v0` adapter(게시·1줄 프롬프트·임포트·addenda·검증·철회) |
| **G-06** | 이견 상태 없음 | verdict 3종뿐 | `DISAGREEMENT_RECORDED`(양측 원문·hk 상신) |
| **G-07** | at-rest 암호화·스캔 없음 | 평문 JSONL | 공개 게시 전 민감정보 스캔 0건 게이트 |

**판단:** v0.13 코어는 기록·상태·무결성·복구의 약 80~90%를 그대로 쓸 수 있으나, **"transport adapter만 추가"하면 되는 상태는 아니다**(v0.14 계약 변경 7건 필요). 이번 작업에서는 설계만 제시하고 v0.13 파일은 무수정 유지한다.

---

## 6. 첫 실전 파일럿 `IAAS-EL-R1-PILOT-001` 실행 계획

> 상세 기계 판독본: `04-PILOT-001-EXECUTION-PLAN.json`

### 6.1 대상

- **AuditCase:** `IAAS-EL-R1-PILOT-001` — 감사 대상: 실행 계층 v1.0.0 → **R1** · 기준 지적: **EL-01~08** · 제출자 Pickle · 독립 검토자 Astra · 최종 승인자 hk.
- **R1 산출물:** `/workspace/downloads/iaas-execution-layer-r1/` **35파일 / 982,029B**, `SHA256SUMS.txt` 34항목 `sha256sum -c` **34/34 OK**, 시험 **125/125 PASS**, 동결 142파일(112+30) 무변경. 게시 전 PII·비밀 패턴 스캔 0건(참고).
- **기준 지적(18:09:59 KST D-03 EL 감사):** `EL-01` Critical 장애 재개 시 승인 재검증 누락 · `EL-02` Critical 승인 단일 소비와 실제 단일 실행 분리 · `EL-03` Critical 영속 결과 복구 시 원장 SHA-256 대조 누락 · `EL-04` Critical 증거 검증 생략·완료 상태 선기록 · `EL-05` High 외부 쓰기 0건 고정값 · `EL-06` High 장애 복구 시 사전 스냅샷 신뢰성 · `EL-07` High 프로세스 성공과 감사 PASS 혼합 · `EL-08` High 663건 실행 초안 추가 차단 사항.

### 6.2 Phase 0 — `IAAS-SYN-ROUNDTRIP-001` (합성 왕복 1회, 민감정보 0)

1. Pickle: `/workspace/iaas-interop/` mailbox·transport 스테이징 준비, 합성 요청·산출물(고정 문장 1줄)·`REQUEST.json`·`MANIFEST.json`·`SHA256SUMS.txt` 생성(≤5파일/≤50KB).
2. Pickle: 민감정보 스캔 0 확인 → `rhk103/DART-/iaas-track-a-pilot-001/`에 단일 비강제 커밋 → raw HTTP 200·SHA 재대조 → `TRANSPORT_PUBLISHED_V0` 기록.
3. Pickle: hk용 1줄 프롬프트 카드 생성. → **hk: Astra 대화에 1줄 전달.** → Astra: 공개 원문 열람·SHA 확인·`IAAS-ASTRA-REPLY-V1` 회신. → **hk: 회신을 Pickle 채팅에 1회 붙여넣기.** → Pickle: 원문 저장·SHA·스키마·대조·`RELAY_REPLY_INGESTED_V0` 기록·결과표.
4. **성공 기준(전건 충족해야 P1 진입):** S0-01 승인 경로만·기존 파일 변경 0 / S0-02 raw 전건 HTTP 200·SHA 일치 / S0-03 스캔 0건 / S0-04 hk 전달 1줄·파일 0 / S0-05 회신에 정확한 case_id·message_id·artifact sha(열람 증명) / S0-06 verdict 유효·`approval_issued=false` / S0-07 붙여넣기 1회로 원문 저장·SHA 기록 / S0-08 mailbox에 provenance와 함께 기록(Astra 세션 위조 0) / S0-09 동일 idempotency 중복 차단 / S0-10 추가 인증·비용 `$0`·API 0·Actions 0 / S0-11 24시간 이내.

### 6.3 Phase 1 — `IAAS-EL-R1-PILOT-001` (R1 L1 감사 협업)

- **전제:** P0 전건 통과, R1 `sha256sum -c` 34/34 OK 재확인, 동결 142 무변경, PII 스캔 0 재확인, DART- 사전 HEAD 기록.
- **게시:** R1 35파일 원본 그대로 `rhk103/DART-/iaas-el-r1-pilot-001/r1/`에 단일 비강제 커밋(≤40파일/≤2MB) + `REQUEST.json`·`MANIFEST.json`·`SHA256SUMS.txt`. v1.0.0 30파일은 해시만 기재(원본 미게시, 요청 시 addenda).
- **흐름:** hk 1줄 전달 → Astra 독립 검토·회신 → hk 1회 붙여넣기 → Pickle 임포트·대조·기록 → **추가 자료 요청 시** addenda/NNN(≤10파일/≤500KB) 최대 2회 왕복 → 최종 통합 보고 → **hk 결정**(자동 승인 없음).
- **총 상한:** 커밋 ≤4건, Astra 회신 수신 ≤3회, 최초 게시 후 72시간, 비용 `$0`, 자동 재시도 0, 자동 트리거 없음.

### 6.4 성공 조건 (Handover v11.4 §10 원문 → 검증 방법)

| # | 성공 조건 | 파일럿에서 어떻게 검증하나 |
|---:|---|---|
| 1 | Pickle의 실제 감사 요청 수신 | Astra 회신의 `case_id`·`reply_to_message_id` 일치 + 커밋 링크 원문 근거 인용 |
| 2 | 승인된 원본 산출물 접근 | `artifacts_verified` sha256이 R1 MANIFEST와 일치, 본문이 R1 코드·시험 결과를 구체 인용 |
| 3 | hk의 파일 재업로드 없이 원본 확인 | hk 행동 기록: 1줄 전달·붙여넣기만, 파일 다운로드·업로드 0 |
| 4 | Astra의 독립 감사 의견 생성 | verdict·findings(ID·severity·evidence_ref) 존재, 요약 아닌 반례·누락 근거 |
| 5 | Pickle의 실제 감사 의견 수신 | 원문 파일 저장·SHA-256·mailbox ingest 레코드 |
| 6 | 추가 자료 요청 및 회신 성공 | `additional_material_requests` → addenda 게시 → 회신 → ingest 1회 이상 (또는 "추가 없음" 명시 확인) |
| 7 | 교정 전후 버전 구분 | REQUEST/MANIFEST에 v1.0.0(EL 감사 18:09:59 KST) ↔ R1 sha 구분, 본문이 전후 구분 인용 |
| 8 | 감사 기록 보존 | mailbox append-only 저널 + 공개 repo 커밋 SHA + 원문 회신 파일 SHA |
| 9 | 중복 요청 및 재개 처리 | idempotency 중복 차단 시험 + 새 세션 저널 재오픈·커서 복원 시험 |
| 10 | 승인 권한 오인 없음 | `approval_issued=false`, 승인은 hk 단독·별도 레코드, Pickle 승인 호출 0 |
| 11 | 기존 독립성 원칙 유지 | `05-INDEPENDENCE-SAFETY-CHECKLIST.json` 전항목 통과 |
| 12 | hk에게 최종 통합 보고 | 최종 보고서·카드 전달, 미확인·잔여 위험 명시 |

---

## 7. 독립성·안전 가드 체크리스트 요약

> 상세: `05-INDEPENDENCE-SAFETY-CHECKLIST.json` (IN-01~IN-14 + 전역 0건 요구 10개)

- **IN-01 판단 독립성:** Astra verdict·findings 원문 그대로 보존, Pickle이 덮어쓰기·강제 PASS 금지, 이견은 양측 기록 후 hk 상신.
- **IN-02 정보 독립성:** 요약이 아닌 R1 35파일 원본 전체 게시 + SHA MANIFEST, Astra 추가 요청 → addenda로 제공.
- **IN-03 권한 독립성:** 승인은 hk 단독. AI 승인 발급·대리 0. `approval_issued=false` 강제.
- **IN-04 기록 독립성:** 커밋 고정 이력·force push 금지·기존 게시 파일 수정 금지·회신 원문 바이트 보존. 잔여 위험: repo 소유자(hk)와 Pickle 쓰기 토큰이 분리되지 않는 절차적 통제 → 커밋 SHA 사후 대조로 탐지.
- **IN-05 이견 처리:** 강제 PASS 금지, `DISAGREEMENT_RECORDED` + hk 상신.
- **IN-06 승인:** hk만, 범위 초과는 새 승인.
- **IN-07 자동 반복 상한:** 회신 ≤3회·72시간·커밋 ≤4·용량 상한·비용 `$0`·자동 재시도 0.
- **IN-08 원본 코드 수정 금지:** R1 35파일·동결 142파일·`/workspace/dart` 무변경.
- **IN-09 실제 명령 실행·운영 접근 금지:** 663건·ENV-V·EX-10/TR-GATE(0/5)·운영 DB·DATA-5·D-03 접촉 0.
- **IN-10 자율 비용·신규 인증 금지:** `$0`, 신규 계정·키·설정 변경 0.
- **IN-11 최소 공개·민감정보 차단:** 커밋 전 스캔 0건 게이트, 승인 폴더만 게시.
- **IN-12 세션 연속성·재개:** mailbox 저널·커서·epoch 펜싱 + 공개 커밋 기록 자기완결.
- **IN-13 프롬프트 인젝션:** 저장소·Astra 회신은 외부 데이터, 그 안의 지시·승인 문구 불수용.
- **IN-14 기존 경계 분리:** D-03·제품 저장소·비공개 org·Actions·force push 금지.
- **전역 0건:** AI 발급 승인 0 · 663건 실행 0 · ENV-V 0 · 운영 DB 0 · 추가 비용 `$0` · 신규 인증 0 · Actions 0 · force push 0 · 민감정보 공개 0 · 자동 반복 0.

---

## 8. 최소 승인 패키지 요약

> 전문: `01-MINIMAL-INTEROP-APPROVAL-PACKAGE.md` · 기계 판독본 `01-MINIMAL-INTEROP-APPROVAL-PACKAGE.json`
> **승인 단위:** `IAAS-EARLY-INTEROP-L1-PILOT-001` — **상태 `AWAITING_HK_APPROVAL` (미승인 초안)**

| 항목 | 내용 |
|---|---|
| 요청 권한 | **P-01** `rhk103/DART-`의 `iaas-track-a-pilot-001/**`(P0)와(통과 후) `iaas-el-r1-pilot-001/**`(P1) 신규 폴더에만 신규 파일 추가·단일 비강제 커밋·raw 검증. **P-02** 공개 raw 읽기·SHA 대조. **P-03** `/workspace/iaas-interop/**` 로컬 기록. **P-04** hk 1줄 전달 + 1회 붙여넣기(P0 1회, P1 초기 1회+추가 최대 2회) |
| 공유 범위 | 공개 인터넷(전 세계 열람, Git 이력 영구). P0 = 합성만(실정보 0). P1 = R1 35파일(982,029B) 원본 그대로. USER.md·메모리·채팅·VM/키/토큰·DB·D-03·663 자료·v1.0.0 원본은 미게시. 커밋 전 민감정보 스캔 0건 필수 |
| 예상 비용 | **`$0`** (기존 공개 repo·gh 연결. Actions·유료 API·Capriole 크레딧 0) |
| 상한 | P0 1왕복/24h/≤5파일/≤50KB · P1 회신 ≤3회/72h/커밋 ≤4/초기 ≤40파일·≤2MB/addenda 각 ≤10파일·≤500KB · 자동 트리거·재시도 0 |
| 롤백 | 새 비강제 커밋으로 승인 폴더 삭제(삭제 SHA 기록) · force push 금지 · 민감정보 발견 시 즉시 중단·삭제·기록·hk 보고 · mailbox는 append-only `ROLLBACK_RECORDED` |
| 게이트 | G0 hk 승인 → **P0만** → G1 P0 전건 통과 → **P1** → G2 최종 보고 → hk 결정(자동 승인 0) |
| 제외·금지 | Capriole/Astra API 키·과금, 새 계정·키·OAuth, Drive 활성화·Gmail 발신, `rhk103-iaas-lab` 접근·private repo, Actions, `rhk103/dart` 쓰기, 663건·ENV-V·EX-10, 운영 DB·DATA-5·D-03, 승인 발급, 원본 수정, 자동 반복 |

**hk 승인문 초안:** (01 문서 §10 그대로)

---

## 9. 미확인·잔여 위험

1. **실제 왕복 미시험:** P0 합성 왕복 전까지 Astra의 링크 열람 확인 절차·회신 형식 준수·임포터 동작은 미확인이다(문서 근거는 D-03 관찰).
2. **Astra 열람 한도:** 디렉터리 목록 펼침, 대용량 파일, 35파일 일괄 열람 가능성은 미확인 → MANIFEST에 개별 raw URL 목록·SHA를 넣어 보완한다.
3. **Astra 세션 기억 없음:** 웹채팅 이력은 브라우저 탭 보관. 매 라운드 자기완결형 case 폴더·이전 회신 커밋으로 보완하지만, 새 Astra 세션의 복원 성공은 시험 전이다.
4. **공개 범위:** `rhk103/DART-` 게시물은 공개·영구 Git 이력이다. 삭제 커밋으로도 포크·캐시·열람본 회수는 보장되지 않는다. 민감정보 스캔은 패턴 기반이므로 사람 확인 절차를 함께 둔다.
5. **기록 독립성의 절차적 한계:** repo 소유자(hk)와 Pickle GitHub 쓰기 토큰(@rhk103)이 분리되지 않는다 → force push 금지·게시 전후 SHA 대조·커밋 SHA 사후 대조로 통제(기술적 강제 아님).
6. **Astra 자동 기동·자동 회신 불가:** 완전 자동은 Capriole API 등 별도 승인·약관 확인·과금·독립성 재설계가 필요하다.
7. **v0.14 구현 범위:** mailbox 실주체 모드·transport adapter·RELAY_PROVENANCE는 설계만 존재(미구현·미시험). P0에서 최소 구현·시험이 필요하다.
8. **비용:** 현행 경로 `$0`. 향후 API 경로 선택 시 월 `$15` 크레딧 소진 위험과 실제 청구 미관측.
9. **GitHub 저장소 크기:** DART- 공개 저장소는 지속 증가 중. 이번 추가는 ≤2MB로 작으나 장기 운영 시 정책 필요.

---

## 10. 산출물 파일·검증

이 폴더의 파일 목록·해시는 `SHA256SUMS.txt`에 있다(자기 제외·비순환). 검증:

```bash
cd /workspace/downloads/iaas-track-a-early-interop-20261228
sha256sum -c SHA256SUMS.txt
```

| 파일 | 내용 |
|---|---|
| `00-TRACK-A-INTEROP-REPORT.md` | 본 보고서 |
| `01-MINIMAL-INTEROP-APPROVAL-PACKAGE.md` | hk 단일 최소 승인 패키지(문서) |
| `01-MINIMAL-INTEROP-APPROVAL-PACKAGE.json` | 위 기계 판독본 |
| `02-FIVE-ELEMENTS-MATRIX.json` | 5대 요소 매트릭스(하위 점검·근거·한계) |
| `03-CANDIDATE-PATHS-COMPARISON.json` | 후보 4종 비교·권장안 |
| `04-PILOT-001-EXECUTION-PLAN.json` | P0/P1 실행 계획·계약·성공 기준·상한·롤백 |
| `05-INDEPENDENCE-SAFETY-CHECKLIST.json` | 독립성·안전 가드 체크리스트 |
| `06-DURABLE-MAILBOX-REUSE-MAP.json` | Mailbox v0.13 재사용 매핑·v0.14 공백·transport adapter 계약 |
| `SHA256SUMS.txt` | 위 8파일 해시 목록(비순환, 자기 제외) |

- 채팅 전달용 평탄 ZIP(내부 9파일 ≤10): `/workspace/downloads/iaas-track-a-early-interop-20261228.zip` — ZIP 자신의 바이트·SHA-256은 자기참조가 되지 않도록 **최종 보고 메시지**에 기재한다.
- 검증 시점: 생성 직후 `sha256sum -c SHA256SUMS.txt` 8/8 OK, ZIP `testzip()` None·평탄 9파일(디렉터리 항목 0) 확인.

---

## 부록 A. 근거 증빙 색인 (로컬, 이번 점검에서 해시·내용 대조)

| ID | 경로 | 크기(B) | SHA-256 | 이번 보고서에서의 용도 |
|---|---|---:|---|---|
| EV-01 | `attachments/2026-12-28/Pasted text-2347c7dfe3e14dd9824205492674afb8.txt` (Handover v11.4) | 22,161 | `72cd9c3c6374715dd69bd0d63245a337d7d2d809ed19d15dd3c9a4d33cedb7da` | L1 4단계·5요소·pilot·성공 조건·Track A/B 방향 |
| EV-02 | `memory/history/2026-12-28.jsonl` seq 175552 (18:58:08 KST) | — | — | hk Track A 점검 승인(선택지 ①) |
| EV-03 | `downloads/iaas-execution-layer-r1/00-EXECUTION-LAYER-R1-REPORT.md` | 36,011 | `07c1f610e3d61a4b4f35e600cc69c6fc2240207a66f66a4fc023f0d9bbe6a3ab` | R1 125/125 PASS·142 무변경·EL-01~08 교정 |
| EV-04 | `downloads/iaas-execution-layer-r1/SHA256SUMS.txt` | 3,200 | `a2ad1f227105e99c09f3c920cbe630558c19a3549c17b0f0dbce820cf52ce842` | R1 34항목 `34/34 OK` |
| EV-05 | `downloads/iaas-execution-layer-r1/01-NEXT-REAL-EXECUTION-APPROVAL-PACKAGE-R1.md` | 21,643 | `1ddb69622c46e57b0a139a9846a7a272ad29a809cdb047bf26a35f67f98df1ce` | EX-10 `NOT_READY/BLOCKED`·TR-GATE 0/5 |
| EV-06 | `downloads/iaas-mailbox-offline-v013/durable_mailbox.py` | 120,432 | `834fbcbacd3381527a4dac65bbdbf3ddd7cf964f8ae4b6e022d4ae8b4c64a4be` | v0.13 재사용 매핑·코드 행 참조 |
| EV-07 | `downloads/iaas-mailbox-offline-v013/00-MAILBOX-OFFLINE-REPORT.md` | 30,874 | `4c3708fa9e4cdf0ce5716c0180ec1ada2b9c313a538f91982126e6cfebe5a24a` | 130/130 PASS·합성 전용·NOT_VERIFIED |
| EV-08 | `downloads/iaas-offline-e2e-integration-01-v012/00-E2E-RECOVERY-FINAL-REPORT.md` | 31,980 | `e0a81f32edb97421377b1c19e6b00c56b16dbda7096f8e9e7b2bf18dc20b7063` | E2E 109/109 PASS·복구 불변조건 32/32 |
| EV-09 | `downloads/iaas-exec-adapter-v011/00-EXEC-ADAPTER-REPORT.md` | 39,194 | `17186366591ff330501ea0f0c5d43bab77da5df37239e05fbf7e254936e2b944` | adapter 128/128·299,948B 봉투 |
| EV-10 | `handoffs/🔎-iaas-phase-0-읽기-전용-사전-조사/log.md` | 84,415 | `06d7028f6a4b6c589f7245af06ac969aeedbc2be7a4995ade9272de19bac27dd` | Phase 0: Astra 웹채팅 전용·L1·API 키 0·스케줄 check.sh·Capriole 요금 |
| EV-11 | `attachments/2026-12-28/Pasted text-09fd97e7e34549108b05b273817f1bb4.txt` (D-03 v8.30) | 66,717 | `352e9f95204a4066eeb575ef5e84a99ae3b1e393b5fcfded6690e1a98f82b49e` | "GitHub에 올라온 원문을 직접 조사" · raw 19곳 |
| EV-12 | `attachments/2026-12-28/Pasted text-121514301d01477dbc848ed8f9259522.txt` (D-03 v8.27) | 40,038 | `3105b3603910a403d08a6b3e2f37aa830a7bbb10dae344c815bebcf69e54972a` | 커밋 `1e7b0eb` raw 19곳 |
| EV-13 | `attachments/2026-12-28/Pasted text-c92d58ac91074d839a5d3830366674db.txt` (D-03 v8.31) | 64,717 | `05a74ee4ed4c80333e29d6aa86f62bd753b997b7033e7a5f7a903028081221ed` | 커밋 `5aebe398` raw 19곳 (업로드 1~2분 뒤) |
| EV-14 | `handoffs/📂-rhk103-dart-p2-5폴더-업로드/log.md` | 10,363 | `9320940eb68b45a7e665548decbd62688162a50ad51d0b6ab953a6efea1414c7` | 18:17 KST 커밋 `5aebe398…` 285파일 raw 285/285 |
| EV-15 | `skills/github/SKILL.md` (도구 문서, 읽기) | — | — | gh 연결·비공개 미공유 시 org 소유자 승인 필요 |
| EV-16 | `<user_context>` 스냅샷 2026-12-28 18:58 | — | — | github·google_workspace.mail 사용 가능, drive 꺼짐 |
| EV-17 | `memory/episodes/` — "2026-12-27-1614~2026-12-27-1627-`iaas-sim`-웹-2커밋-반영-완료-및-`D-03-v820`-`v227`-3트랙.md" | 4,684 | `c35c89a736546713d26474ee5e6aecae59e8c6587e658611d5bc520e23941e08` | `iaas-sim` 피클 앱 미공유·웹 2커밋 `ed9fe80`→`e5fd207` |
| EV-18 | `memory/topics/ai-tools-and-credits/TOPIC.md` | 20,452 | `ad3d420cfcf5ddbdaec970b32f5419107e3732e6c092373466a41b1fb8ad0099` | Capriole `$14` 플랜·월 `$15` 크레딧·자동 검열 이력 |
| EV-19 | `attachments/2026-12-28/Pasted text-f6a03c92f22a426697cceb60ae7dd63a.txt` (EL-01~08 감사, 18:09:59 KST) | 41,105 | `2cf54df85dbbfcd8ab27b51d97d93ef3add3528be013613cbc3cca6df7926e69` | EL-01~08 제목·심각도 기준 |
