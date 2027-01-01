# 02 — `CORE-D1~D3` 채택 기록 (`IAAS-CORE-FIELD-PILOT-01-PREP-20270101`)

- **일시**: 2027-01-01 16:57 KST · **성격**: 채택 기록(실행 승인 아님) · `iaas_only: true` · `d03_mixed: false`
- **기준선**: Astra **Handover v14.33** 「ASTRA 전략 검토 — IAAS 실전 감사자 투트랙 전환안」(기준 시각 2027-01-01 16:41:05 KST, 직전 v14.32 / DG-3 최종 후보 수용)
  - 원문: `iaas-interop/inbox/IAAS-TWO-TIER-CODEX-ASTRA-v14.33/reply-raw.txt` · `48,022 B` · sha256 `3ad13783c4de2b51b1a5ce63f9f3e563b742653cac3dc14bfd99542594237e18` **(검증 일치)**
- **HK 승인 원문(#184456, 2027-01-01 16:51:42 KST, 채팅 선택 카드 `a`)**:

> `CORE-D1~D3 채택: CORE-01~05 채택 + Codex 1선·웹 Astra 2선 병렬 추진 (추천)`

- 범위: **방향 결정(CORE-D1~D3) 채택만** 포함. 신규 실행·승인 소비·비용 발생·권한 변경과는 분리(별도 HK 승인 필요).

---

## 1. 결정 3건

| 결정 ID | 내용 | Astra 권고 | HK 결정 | 상태 |
|---|---|---|---|---|
| **CORE-D1** | CORE-01~05 최종 기능 인수조건 채택 | 채택(강력 권고) | 채택 | **`ADOPTED`** |
| **CORE-D2** | Codex CLI 1선 `ASTRA-FIELD` + 웹 Astra 2선 `ASTRA-REVIEW` 투트랙 구조 | 조건부 채택 | 채택(조건부) | **`ADOPTED_CONDITIONAL`** |
| **CORE-D3** | 기존 `DG-3`·`HK-E02`·`663건` 폐기 없이 유지 + `IAAS-CORE-FIELD-PILOT-01` 병렬 추진 | 채택 | 채택 | **`ADOPTED`** |

### CORE-D1 — CORE-01~05 최종 인수조건 채택 (`ADOPTED`)

인수기준의 채택이며, 실행 승인·PASS 판정이 아닙니다. 각 항목의 검증 상태는 **미검증(PENDING)**으로 유지합니다.

| ID | 기능 | 최종 인수조건 | 현재 실전 근접도 |
|---|---|---|---|
| CORE-01 | 개발자↔감사자 직접 왕복 | HK 메시지 중계 0회로 요청·결과·반론·재검토를 직접 교환 | 직접 왕복 연결 검증 필요 |
| CORE-02 | 독립적인 원본 정보 조사 | 제출자 선별 자료 외 승인된 원본을 감사자가 자율적으로 조사 | 긍정적 실측 보고 확보(정식 입증 대기) |
| CORE-03 | 프로젝트 전체 맥락 유지 | 이력·의존성·정책·이전 사건을 연결하고 조사 누락 범위를 명시 | 부분적 실측 근거 확보 |
| CORE-04 | 미보고 결함 독립 발견 | 사전 비공개 검증 사례를 독립 발견하고 근거와 재현 절차 제시 | 긍정적 실측 보고 확보 |
| CORE-05 | 업무 연속성·복구 | 새로운 세션에서 미해결 사건과 증거를 복구하고 중복 실행 없이 이어받음 | 구현 기반 확보, 실제 검증 필요 |

### CORE-D2 — 투트랙 역할 구조 (`ADOPTED_CONDITIONAL`)

| 역할 | 담당 | 책임 |
|---|---|---|
| 최종 승인권자 | HK | 권한·비용·위험 수용·실행 승인 |
| 개발·운영 담당 | PICKLE | 구현·수정·원인 분석·보완 |
| 1선 독립 실전 감사자 (`ASTRA-FIELD`, 제안 명칭) | Codex CLI | 직접 원본 조사·결함 탐지·자동 교환 |
| 2선 독립 교차 심사자 (`ASTRA-REVIEW`, 제안 명칭) | 웹 Astra | 설계 검토·위험 판정·중대 이견 심사 |

**채택 조건(위반·변경 금지):**

1. 동일 VM + `--sandbox read-only` 만으로 **IN-4**(판단·정보·권한·기록 독립성) 충족을 선언할 수 없음 — `in_4_verified = false` 유지.
2. ChatGPT Business 잔여 한도·추가 과금 차단은 미실측 유지 — `BUSINESS_REMAINING_USAGE = UNVERIFIED`, `BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED`.
3. `ASTRA-FIELD`·`ASTRA-REVIEW` 는 역할 구분용 **제안 명칭**이며 실제 배포·계정·권한 설정 변경을 의미하지 않음(적용 0회).
4. 실제 Codex 감사 실행·Mailbox 활성화·외부 모델 통신 신규 승인·운영 VM/DB 접근 확대·비용 발생은 **HK 별도 승인 필요**.

### CORE-D3 — 기존 트랙 유지 + 제한 파일럿 병렬 추진 (`ADOPTED`)

- **TRACK A**(기존 독립 실행 기반: HK-E02 잔여·DG-3·DG-4·DG-5·실제 663건): **무변경 유지**.
- **TRACK B**(`IAAS-CORE-FIELD-PILOT-01` 제한 파일럿): 병렬 **준비**만 수행, 실행은 별도 승인 후.
- 가드레일: TRACK B 를 TRACK A 의 검증 우회 경로로 사용하지 않음 · TRACK B 에서 제품 `663건` 실행 금지 · 기존 정식 PRE-A 28 계약·`HK-D7`·PRE-B 2 무변경.

---

## 2. `PRE-A 28` 처리 (삭제 0)

| 분류 | 수량 |
|---|---:|
| 유지 | **16** |
| 감사 환경에 동등 대체 | **8** |
| 제품 전용 TRACK A 이관 | **4** |
| **합계** | **28** |
| **정식 PRE-A 삭제** | **0** |

- 위 분류는 **Astra v14.33 §7 권고 분류(제한 파일럿 적용성 제안)**이며 정식 PRE-A 계약의 공식 개정이 아닙니다. 정식 원문은 무변경입니다.
- 정식 상태 유지: `PRE_A = NOT_RUN` · **`PRE_A_SATISFIED = 0/28`** · `HK_D7 = NOT_ISSUED` · `PRE_B = NOT_RUN` · **`REAL_663 = NOT_RUN`**.

---

## 3. 승계 상태와 경계 플래그

```text
DG3_PREP_R22_TECHNICAL_REVIEW = PASS
DG3P_FINDINGS_CLOSED = 6/6
FINAL_CANDIDATE = ACCEPTED
FINAL_CANDIDATE_SHA256 = 2931be02f79f6f057ba39515e30c7b564bb30ed52661cc94f02b3cdaec39f7a1

HK_E01 = CLOSED
HK_E02 = PARTIAL            (본 패키지 03 에서 델타 제출 → DELTA_SUBMITTED_FOR_CLOSURE)
HK_E03 = CLOSED_BASELINE
HK_E04 = PENDING_AFTER_AUTHORIZATION

CORE_01_05_FORMAL_ADOPTION = ADOPTED_BY_HK_20270101
TRACK_A = UNCHANGED_MAINTAINED
TRACK_B_FIELD_PILOT_01 = PREP_ONLY_NOT_AUTHORIZED
IN_4_VERIFIED = false

approval_issued = false
dg3_authorized = false
field_pilot_authorized = false
ab20_authorized = false
dg4_authorized = false
dg5_authorized = false
dg6_authorized = false

PRE_A = NOT_RUN
PRE_A_SATISFIED = 0/28
HK_D7 = NOT_ISSUED
EXECUTION = BLOCKED
REAL_663 = NOT_RUN

BUSINESS_REMAINING_USAGE = UNVERIFIED
BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED
actual_billing_microusd = null
D03_MIXED = false
```

- 이 기록 작성에서 **신규 실행 0회 · 외부 변경 0회**. Astra v14.33 마무리 문구 그대로: 「이번 검토에서는 실제 감사 실행, VM 접근, 코드 변경, 승인 소비, 비용 발생 또는 새로운 권한을 발급하지 않았습니다.」
