# 01 — IAAS Track A 최소 연동 승인 패키지 (단일 승인 단위)

- **승인 단위:** `IAAS-EARLY-INTEROP-L1-PILOT-001`
- **생성:** 2026-12-28 19:10:00 KST · Pickle (Track A)
- **상태:** **`AWAITING_HK_APPROVAL` — 승인 초안. 승인 전 어떤 외부 연결·게시·전송도 수행하지 않는다.**
- **근거 방향:** Handover v11.4(2026-12-28 18:51:46 KST) L1 읽기·감사 의견 교환 우선 · 반자동 우선 · 최초 실전 사례 `IAAS-EL-R1-PILOT-001`
- **작업 승인:** `#175552`(2026-12-28 18:58:08 KST) 선택지 ① Track A 조기 연동 점검 + 최소 승인 패키지 작성
- **기존 상시 규칙 참조:** `memory/USER.md §4` · `#167146`(2026-12-26 05:35 KST) — 외부 감사 전달용 공개 저장소 `rhk103/DART-` 신규 폴더 원본 업로드 허용. 본 패키지는 **IAAS Track A 게시 범위를 특정해 별도 승인**을 요청한다.
- **기계 판독본:** `01-MINIMAL-INTEROP-APPROVAL-PACKAGE.json`

---

## 1. 한 문장 요청

> 우리 사이의 **L1 반자동 연동 1회 시험**(합성 왕복 `IAAS-SYN-ROUNDTRIP-001` → 통과 시 실행 계층 R1 감사 협업 `IAAS-EL-R1-PILOT-001`)을 위해, 공개 저장소 **`rhk103/DART-`의 아래 두 신규 폴더에만** 원본을 커밋·게시하고, **hk님이 Astra 대화에 링크 1줄을 전달·회신을 Pickle 채팅에 1회 붙여넣는 것**을 승인해 주세요. **추가 비용 `$0`, 신규 인증·계정·키·Actions `0`, 663건 실행 `0`.**

---

## 2. 승인 범위 (L1 통신 연동만 — 실행 권한 연동 아님)

| 구분 | 내용 |
|---|---|
| 연동 수준 | **L1 읽기·감사 의견 교환** (L2 교정 협업·L3 실제 실행·L4 운영은 범위 밖) |
| 방식 | **반자동** — Pickle 게시·기록 자동 / hk 1줄 트리거 + 회신 붙여넣기 1회 |
| Phase 0 | `IAAS-SYN-ROUNDTRIP-001` — 민감정보 없는 합성 왕복 1회 (≤5파일 / ≤50KB) |
| Phase 1 | `IAAS-EL-R1-PILOT-001` — 실행 계층 v1.0.0 → R1(EL-01~08 교정) 산출물 `35파일 / 982,029B` L1 검토. **Phase 0 성공 기준 전건 통과 후에만.** |

---

## 3. 정확한 권한 (요청)

| ID | 권한 | 허용 경로·범위 | 허용 동작 | 금지 |
|---|---|---|---|---|
| **P-01** | GitHub 공개 저장소 `rhk103/DART-` 신규 폴더 쓰기 | `iaas-track-a-pilot-001/**` (Phase 0) · `iaas-el-r1-pilot-001/**` (Phase 1, P0 통과 후) | 신규 파일 추가·신규 폴더 **단일 비강제 커밋**·게시 후 raw URL·SHA 재조회 | 기존 파일 수정·삭제, 다른 폴더·다른 저장소 쓰기, force push·이력 재작성, 저장소 설정·협업자·브랜치 보호 변경, Actions 활성화 |
| **P-02** | 공개 GitHub 원문 읽기·SHA 검증 | 게시한 커밋 고정 `raw.githubusercontent.com` URL, 기존 HEAD·트리 읽기 | 재조회·해시 대조 | 비공개 저장소·제품 저장소 접근 변경 |
| **P-03** | 로컬 workspace 영속 기록 | `/workspace/iaas-interop/**`, `/workspace/downloads/iaas-track-a-pilot-001/**` | mailbox 저널·inbox 원문·outbox 스테이징·증거 기록 | `/workspace/dart` 쓰기, 동결 112파일·v1.0.0 30파일·R1 35파일 수정 |
| **P-04** | hk 중계(권한이 아니라 예상 개입) | — | Phase 0: Astra에 링크·요청 1줄 전달 1회 + Astra 회신 Pickle 채팅에 원문 붙여넣기 1회. Phase 1: 같음(초기 1 + 추가 요청 최대 2) | Pickle이 Astra 대화 직접 열람·전송·계정 로그인·이메일 발신·Drive 접근 |

**이 연결이 작동한다는 근거(이번 점검에서 새 연결 0건, 기존 사실):** 오늘 18:17 KST `rhk103/DART-` 커밋 `5aebe398445e96c1007ee5fd49e9d786dc03f71e`(P2 5폴더 285파일, raw 285/285 HTTP 200·SHA 일치)가 기존 gh 연결로 실제 업로드됐고, 직후 18:18:39 KST D-03 v8.31이 그 커밋의 `raw.githubusercontent.com` 원문 19곳을 인용했다. 2026-12-27 16:14 KST 확인 결과 `rhk103-iaas-lab` 비공개 저장소는 피클 GitHub 앱에 미공유이므로 **공개 저장소 `rhk103/DART-`가 현재 유일한 공유 표면**이다.

---

## 4. 공유 범위 (정확히 무엇이 공개되는가)

- **대상:** 공개 인터넷(전 세계 누구나 열람). `rhk103/DART-` Git 이력·포크·raw 캐시는 남을 수 있으며, 새 커밋으로 폴더를 삭제해도 이미 본 사본까지 회수되지는 않는다.
- **Phase 0 게시물:** 합성 메시지·합성 산출물 1줄·요청서·`MANIFEST.json`·`SHA256SUMS.txt` — **실제 시스템 정보·개인정보·코드 0.**
- **Phase 1 게시물:** `/workspace/downloads/iaas-execution-layer-r1/` **35파일(982,029B) 원본 그대로** (R1 보고서, 승인 초안, 스키마, R1 소스 .py, 시험 결과 JSON, 142파일 기준선 manifest, SHA256SUMS). 사전 패턴 스캔(email·전화·IPv4·`/home/opc`·개인키·gh 토큰) **0건** 확인(참고). 게시 직전 전수 스캔 **0건 필수**, 결과를 MANIFEST에 기록.
- **게시하지 않음:** `USER.md`·`memory/*`·채팅 원문·history/episodes/transcripts, VM IP·SSH 키·토큰·계정, 운영 DB·제품 비공개 소스, D-03 산출물, 663건 후보 자료, 동결 112파일(해시만 제출 기록), v1.0.0 원본 30파일(해시만 기록; Astra 추가 요구 시 addenda 경로로만).
- **민감정보 게이트:** 커밋 전 스캔 1건이라도 hit이면 게시하지 않고 중단·보고.

---

## 5. 예상 비용

| 항목 | 예상 |
|---|---|
| 금액 | **`$0`** (추가 과금 0) |
| 근거 | 공개 저장소·기존 GitHub 연결(@rhk103) 사용. Actions 0, 유료 API 0, Capriole 크레딧 사용 0. 로컬 저장 수 MB 미만. |
| 참고(이번 범위 아님) | Capriole API(후보 3)는 기존 `$14/월` 구독의 월 `$15` 크레딧에서 차감(이월 없음). 문서 조회 예시 100K 입력(50K 캐시)+5K 출력 ≈ `$0.086/회`. 별도 승인 대상. |

---

## 6. 상한·기간·자동 반복

| 항목 | 상한 |
|---|---|
| Phase 0 왕복 | **1회** |
| Phase 1 | 초기 1회 + **추가 자료 요청 최대 2회** (Astra 회신 수신 총 **≤3회**) |
| 커밋 | 전체 **≤4건** (P0 1 + P1 초기 1 + addenda ≤2), 전부 비강제 신규 폴더만 |
| 용량 | P0 ≤5파일/≤50KB · P1 초기 ≤40파일/≤2MB · addenda 각 ≤10파일/≤500KB |
| 시간 | P0 ≤24시간 · P1 최초 게시 후 ≤72시간 |
| 비용 | **$0** |
| 자동 트리거·자동 재시도 | **0** — 매 라운드는 hk 1줄이 있어야 진행. 자동 반복 루프 없음 |
| 유효 기간 | 이 승인 단위에만 유효. 최종 보고 제출·72시간 경과·hk 철회 중 먼저 오는 시점 종료. 범위 확대는 새 승인 |

---

## 7. 롤백 방법

1. **게시 전:** 외부 효과 0. 스테이징 삭제·기록만.
2. **게시 후 철회·오류:** 새 **비강제** 커밋으로 해당 승인 폴더(`iaas-track-a-pilot-001/` 및/또는 `iaas-el-r1-pilot-001/`)를 삭제하고 삭제 커밋 SHA를 mailbox에 `ROLLBACK_RECORDED`로 기록. **force push·이력 재작성 금지.** Git 이력·포크·캐시까지 삭제됨을 보장하지 않음을 기록.
3. **민감정보 유출 발견:** 즉시 중단 → 폴더 삭제 커밋 → 유출 파일·SHA·노출 시간 기록 → 자격증명 회전 필요 여부를 hk와 판단 → hk 보고 전 추가 게시 금지.
4. **기록:** mailbox 저널은 append-only로 삭제하지 않고 `TRANSPORT_WITHDRAWN`/`ROLLBACK_RECORDED` 이벤트로 남긴다.
5. **hk 철회:** 즉시 중지(자동 루프 없음), 같은 방법으로 폴더 회수.

---

## 8. 단계 게이트 (자동 승인 없음)

- **G0:** 이 패키지에 대한 hk 승인 기록(채팅 seq·인용·시각, 패키지 JSON SHA 결속) → **Phase 0만** 실행.
- **G1:** Phase 0 성공 기준 `S0-01~S0-11` 전건 충족 확인 후에만 → **Phase 1** 실행.
- **G2:** Phase 1 상한·성공 기준 확인 → **최종 통합 보고** → hk 결정(자동 승인 0).

**즉시 중단 조건:** 민감정보/PII hit · 예상치 못한 비용·신규 인증·설정 변경 요구 · 승인 경로 밖 변경·기존 파일 충돌 · Astra가 원문을 읽지 못함/승인 주장/범위 외 권한 요구 · 상한 초과 또는 72시간 경과 · hk 중단 요청.

---

## 9. 이 패키지에 포함하지 않은 것 (금지 유지)

- Capriole/Astra API 키 발급·외부 AI API 호출·과금
- 새 계정·OAuth·토큰·키·비밀번호 발급 또는 연결 변경
- Google Drive 활성화·파일 공유 설정, Gmail 발신
- `rhk103-iaas-lab` 비공개 org/저장소 접근·별도 private 저장소 생성
- GitHub Actions·workflow·CI
- `rhk103/dart` 제품 저장소·`/workspace/dart` 쓰기
- 실제 제품 663건 실행, ENV-V 실행, EX-10 승격(TR-GATE 0/5 유지)
- 운영 DB 접근, DATA-5, D-03 결합
- 승인 레코드 발급·승인 대리, 감사 원본 수정, 자동 반복·자율 비용

---

## 10. hk 승인문 초안 (그대로 선택/복사 가능)

> **`IAAS-EARLY-INTEROP-L1-PILOT-001` 승인.**
> 공개 저장소 `rhk103/DART-`의 `iaas-track-a-pilot-001/` 과(Phase 0 합성 왕복 통과 후) `iaas-el-r1-pilot-001/` 신규 폴더에만 원본을 커밋·게시하고, 내가 Astra에 링크 1줄 전달·회신 붙여넣기를 한다. 추가 비용 `$0`, 신규 인증·계정·키·Actions·Drive·Gmail 발신·API 호출 0, 663건 실행 0, 동결 원본 무변경, 범위 초과 시 중단 후 재승인. Phase 0 통과 전 Phase 1 진행 금지.

---

## 11. 승인 기록 템플릿 (승인 후에만 기입)

| 필드 | 값 |
|---|---|
| approval_unit | `IAAS-EARLY-INTEROP-L1-PILOT-001` |
| approved_by | hk (단독) |
| approval_quote / chat_seq / approved_at_kst | (승인 시 기입) |
| package_json_sha256_at_approval | (승인 시 JSON 파일 SHA-256 기입) |
| phases_approved | P0 `IAAS-SYN-ROUNDTRIP-001` · P1 `IAAS-EL-R1-PILOT-001`(P0 통과 후) |
| status | **NOT_APPROVED_YET** |
