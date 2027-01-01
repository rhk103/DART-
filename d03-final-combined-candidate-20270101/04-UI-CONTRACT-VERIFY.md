# EXT-DD2-M01 — 공개·관리자 화면 미확정 상태 소비 일치 실측

- 판정: **PASS** (단위 8/8 + 실제 브라우저 DOM 5상태 × 공개/관리자/동일계약 = 15/15, 콘솔 오류 0)
- 대상 소스: `inspector-model.ts` · `disclosure-inspector.tsx` · `pages/public/portal.tsx`(+`portal-parts.tsx`) · `pages/reports/inspector.tsx`
- API 계약: 공개 상세(`/api/public/disclosures/:id`)·관리자 상세(`/api/admin/reports/:id`) 모두 `ledgerBalanceStatus`, `ledgerBalanceConfirmed`, `ledgerBondsHeld`, `ledgerBondsHeldCount`, `ledgerBondsUnknownBalanceCount`, `ledgerBondsUnavailable`를 같은 의미로 내려준다(FC-02 HTTP 실측 `10-B01-FC02-HTTP-COMPLETENESS.json`).

## 1. 교정 전 감사 지적과 교정 후 소비 방식

- 교정 전: 화면이 `held`·미확정 수·배열 길이를 다시 조합해 안내를 골라 보류+전부 미확정 혼재를 부분합으로 안내할 수 있었고, 미확정·조회불가 상태에서 과거 `extracted` 오버행으로 폴백했다.
- 교정 후: `buildInspectorModel`이 서버 `ledgerBalanceStatus`를 스위치처럼 그대로 소비한다.
  - `complete` → 원장 오버행(회차가 없으면 기존 extracted 폴백 유지)
  - `partial` → 확인 가능한 원장 회차만의 부분합, extracted 폴백 금지
  - `held` → 검증 보류 안내, 오버행·미상환 행 폴백 금지
  - `unconfirmed` → "확인 가능한 잔액이 없어 잔존 사채 금액을 확정하지 않았습니다(0원 확정 아님)", 부분합 안내 금지
  - `unavailable` → "자본 원장을 조회하지 못해 …(조회 실패·0원 확정 아님)", 원장 조회 성공·0원 오인 금지
- 모델이 `ledgerBalanceStatus`·`ledgerBalanceConfirmed`를 노출해 공개·관리자 동일 계약을 직접 검증한다.

## 2. 단위 검증 — `artifacts/dart-admin/test/d03-m01-ledger-balance-status-contract.test.ts` (8/8 PASS)

| 케이스 | 합격 기준 |
|---|---|
| M01-1 보류+전부 미확정 혼재(eligible 1 NULL + held 1) | 서버 `unconfirmed` 소비, "확정하지 않았습니다(0원 확정 아님)", `부분합` 미표시, overhang null |
| M01-2 미확정 + 과거 extracted 100억 | overhang null, extracted 100억 재사용 0, 원장 적격 회차 잔액은 NULL 유지 |
| M01-3 조회 불가 + 과거 extracted 100억 | overhang null, bondLines [], "조회하지 못해" 안내, 0원 확정 아님 |
| M01-4 정상 회차 complete | 원장 40억·4% 표시, 안내 없음, 기존 공시 정보(조달금액 100억) 보존 |
| M01-4b complete + 원장 회차 없음 | 기존 extracted 폴백 유지(과잉 차단 금지) |
| M01-partial | 확인 가능 회차만 30억 부분합, 과거 extracted 100억 폴백 금지, 부분합 안내 |
| M01-5 공개·관리자 동일 계약 | 같은 서버 payload로 같은 `ledgerBalanceStatus·Confirmed·ledgerNotice·overhang·bondLines` |
| M01-legacy 상태 미제공 구 호출 | 같은 판정식으로 보완 파생(held/complete 회귀 없음) |

실행: `artifacts/dart-admin`에서 `pnpm run test` (전체 62파일 369/369 PASS 중 포함).

## 3. 실제 빌드 + 실제 Chromium DOM 실측 — `04-UI-CONTRACT-VERIFY.json`

- 방법: 최종 빌드 `artifacts/dart-admin/dist/public`을 로컬 정적 서버로 제공, `/api/public/*`·`/api/admin/*`는 합성 fixture(99/98 접두 corp_code, 합성 회사명, 과거 extracted 오버행 100억 포함)로만 모의. `chromium_headless_shell-1148`(Playwright)로 실제 화면을 열어 DOM `innerText`를 검사했다. 실데이터 0, 실네트워크 0.
- **공개 화면**: `/portal?d=<id>` 딥링크로 5상태 상세 인스펙터 렌더.
- **관리자 화면**: `/reports` 목록(합성 5건)에서 해당 상태 행 클릭 → `ReportInspector`/`AdminInspectorBody` 렌더(뷰포트 1440×1000, xl 패널 표시).
- 두 화면은 같은 `DisclosureInspector` + `buildInspectorModel`을 공유하며, 동일 상태의 잔존 사채 안내 문장이 문자 단위로 같은지도 대조했다.

| 상태 | 공개 화면 DOM | 관리자 화면 DOM | 공개↔관리자 안내 일치 | 핵심 확인 문구 |
|---|---|---|---|---|
| complete | PASS | PASS | PASS | `원장 미상환 40억 = 총 40억 (시총 대비 4%)`, 안내 없음 |
| partial | PASS | PASS | PASS | `미상환 잔액이 확인되지 않은 회차 1건이 있어 잔존 사채 합계는 확인 가능한 회차만의 부분합입니다. 전체 잔액은 미확정입니다.` / `총 100억` 부재 |
| held | PASS | PASS | PASS | `원장 회차가 검증 보류 중이어서 잔존 사채 금액을 확정하지 않았습니다.` / `부분합`·`총 100억`·`제1회 전환사채` 부재 |
| unconfirmed | PASS | PASS | PASS | `검토 중인 원장 회차 1건·미상환 잔액이 확인되지 않은 회차 1건이 있어 확인 가능한 잔액이 없어 잔존 사채 금액을 확정하지 않았습니다(0원 확정 아님).` / `부분합`·`총 100억` 부재 |
| unavailable | PASS | PASS | PASS | `자본 원장을 조회하지 못해 잔존 사채 금액을 확정하지 않았습니다(조회 실패·0원 확정 아님).` / `부분합`·`총 100억`·`제1회 전환사채` 부재 |

- 콘솔 오류: 0건. 사용된 API 경로는 `/api/admin/auth/session`, `/api/admin/reports`, `/api/admin/reports/:id`, `/api/public/disclosures`, `/api/public/disclosures/:id`, `/api/public/stats` 등 실제 화면 코드 경로 그대로다.
- 대표 스크린샷(로컬, 패키지 비포함): `/workspace/.tmp/d03_comb_logs/ui-shots/ui-public-<status>.png`, `ui-admin-<status>.png`.

## 4. 한계(정직 기록)

- 브라우저 실측은 실 DB가 아니라 합성 fixture에 대한 모의 API 응답으로 진행했다(실데이터 노출 0). API↔화면 필드 이름·타입 결속은 서버 응답 계약(`public.ts`·`reports.ts`)과 포털/관리자 전달 코드를 직접 수정·타입검사해 확인했고, FC-02 HTTP 실측과 합성 5상태 브라우저 실측을 결합해 판정했다.
- 관리자 화면은 `/reports` 즉시 인스펙터(xl 패널)로 실측했고, `/reports/:id` 상세 페이지는 같은 `AdminInspectorBody`를 쓰지만 별도 브라우저 실측은 하지 않았다(빌드·타입검사·단위로 커버).
