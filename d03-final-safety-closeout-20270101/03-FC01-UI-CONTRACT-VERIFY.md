# EXT-FC-01 화면 계약 단위·실브라우저 실측

- 후보: commit `d31d46f80d2ab035832d70c2e80e3c824916aed3` · tree `f1c8c5c1596b2bb69f206cdb880cf3e992f2a50a`
- 대상: `artifacts/dart-admin/dist/public` (실제 `vite build` 산출물 104파일) + 합성 fixture 모의 API(실데이터 0)
- 브라우저: Chromium headless shell (Playwright), viewport 1440×1000

## 1. 단위 시험 (`05-FC01-UNIT-TEST-RESULTS.json`)

`tsx --test test/d03-fc01-contradictory-fallback-guard.test.ts test/d03-m01-ledger-balance-status-contract.test.ts test/track-a-ledger-hold-fallback.test.ts` → **20/20 PASS, 0 fail**

- 신규 FC-01 9건: FC-U01, FC-U01b, FC-U02, FC-U03, FC-U04, FC-U05, FC-U06, FC-U07, FC-U08
- 기존 M01 8건 · Track A 3건 모두 유지 PASS

## 2. 실제 빌드 앱 Chromium 실측 (`04-UI-CONTRACT-VERIFY.json`)

공개 화면 `/portal?d=<id>` 와 관리자 화면 `/reports` 를 같은 상태로 열어 DOM에 실제로 그려진 잔존 사채 안내·부분합·과거 extracted 금액(100억) 폴백 여부를 대조했다.

| 상태 | 공개 | 관리자 | 안내문 패리티 | 비고 |
|---|---|---|---|---|
| complete (정상 4억) | PASS | PASS | PASS | 안내 없음, 원장 40억 오버행 |
| partial | PASS | PASS | PASS | 부분합 30억만, "부분합/전체 잔액 미확정" |
| held | PASS | PASS | PASS | 100억 폴백 0, 보류 안내 |
| unconfirmed | PASS | PASS | PASS | 100억 폴백 0, "0원 확정 아님" |
| unavailable | PASS | PASS | PASS | "조회하지 못해", 100억 폴백 0 |
| **fc01_complete_confirmed_false** | PASS | PASS | PASS | 모순: 확정 안내 문구, 총 100억/총 40억/부분합 없음 |
| **fc01_complete_unavailable** | PASS | PASS | PASS | 조회 불가 우선 |
| **fc01_complete_held** | PASS | PASS | PASS | 보류 우선, 확정 금지 |
| **fc01_complete_unknown_balance** | PASS | PASS | PASS | NULL 행으로 확정 금지 |
| **fc01_unknown_status** | PASS | PASS | PASS | 알 수 없는 상태 문자열, complete 승격 0 |
| **fc01_complete_true_zero** | PASS | PASS | PASS | 실제 0원: 안내 없음·과거 100억 폴백 0 |

- 상태 11종 **11/11 PASS**, 세부 체크 **112/112 PASS**, 공개↔관리자 안내문 패리티 전건 PASS, **console error 0**.
- 공개·관리자 동일 컴포넌트: `DisclosureInspector` + `buildInspectorModel` 공용.
