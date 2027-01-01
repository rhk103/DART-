# 06 — `IAAS-FIELD-BILLING-EVIDENCE-01` 비용 경계 UI 증빙 (익명화 관측 사실)

- 작업 ID: `IAAS-FIELD-BILLING-EVIDENCE-01` (연계: `IAAS-FIELD-ENV-BOUNDARY-01`)
- 기록 시각: 2027-01-01 21:30 KST · 증빙 출처: **HK 직접 UI 스크린샷 2장 확인** (`HK_DIRECT_UI_SCREENSHOT_ATTESTATION`)
- 원본 스크린샷: **패키지 미포함** · **실명·이메일·워크스페이스 ID 0건 기록**
- 경계: `iaas_only=true` · `d03_mixed=false` · `approval_issued=false` · `real_execution=BLOCKED`

## 1. 결제 / 크레딧 설정 (`admin.openai.com → 결제 → 플랜`)

| 항목 | 관측값 |
|---|---|
| 유료 크레딧 잔액 | `0 / US$0.00` |
| 자동 충전 | `OFF` (토글 비활성) |
| 월 지출 한도 | Standard seat `없음(None)` · Premium seat `없음(None)` |
| 워크스페이스 상태 | 결제 주기 종료 `2027-01-26` 비활성화 예정(추가 과금 전환 없음) |
| UI 안내 | "Dots는 얼리 액세스 기간 동안 워크스페이스 크레딧을 사용하지 않습니다. Dots에는 별도의 사용 한도가 적용됩니다." |
| 화면 하단 | 잘림 → **서버측 결제 수단 등록 여부는 미확인(UNVERIFIED)** |

## 2. 사용량 (`admin.openai.com → 사용량 → 시트`)

| 항목 | 관측값 |
|---|---|
| 기준 | `2026-12-31 (UTC)`까지 지난 30일 시트 사용량 (`0` 사용한 크레딧) |
| 시트 유형 | `Standard` (1인) |
| 주간 사용률 | 사용 **2%** · 잔여 **98%** |
| 5시간 사용률 | 사용 **10%** · 잔여 **90%** |
| 사용한 크레딧 | **0** |

## 3. 판정 (ENV-PRECHECK-01 상태 갱신)

```text
BUSINESS_CREDIT_BALANCE             = VERIFIED_ZERO
BUSINESS_AUTO_RELOAD                = VERIFIED_OFF
BUSINESS_ADDITIONAL_COST_CONTROL    = VERIFIED_ZERO_BALANCE_AUTO_RELOAD_OFF
BUSINESS_REMAINING_USAGE            = VERIFIED_BY_HK_UI_ATTESTATION
  (주간 98% / 5시간 90% 잔여, credits_used 0)

independent_reverification          = NOT_REMEASURED_BY_PICKLE_OR_ASTRA
  (HK UI 증빙만 존재, 원본 스크린샷은 패키지에 미포함)
```

## 4. 정직한 한계·주의 (Astra §7.4 원칙 승계)

1. **관측 시점 증빙**이며 실시간 잔여량이 아니다. 실시간 CLI/API 조회는 모델 호출 없이 불가능하다.
2. **같은 계정 동시 사용**: 주간/5시간 한도는 동시 웹 추론·`codex-watch` 등과 공유될 수 있다.
3. **추가 과금 차단 근거**는 `유료 크레딧 잔액 0 + 자동 충전 OFF`이며, 시트별 지출 한도는 `없음(None)`으로 표시되어 **별도 하드 지출 상한 설정은 관측되지 않았다**.
4. **서버측 결제 수단 등록 여부**는 화면 하단 잘림으로 미확인으로 남긴다(추정 금지).
5. `additional_charge_ceiling_microusd = 0`(소프트웨어 가드)와 `actual_billing_microusd = null`은 그대로 유지한다.
