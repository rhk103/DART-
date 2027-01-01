# EXT-R4-13 중 `M1·M18·M7` — 신규 동등 fixture 설계안 (동결 원본 무수정)

- 회차: D-03 P2-R5-A (2026-12-29)
- 근거 원문: `downloads/d03-v835-audit-reply-20261229.txt` §20~§21(§21.1 구조)
- 실행기: `scripts/m1-m18-equivalent-fixtures.mjs` → `results/m1-m18-equivalent-fixtures.json` (신규 9/9 PASS, rc 0)
- **동결 원본 무수정**: `downloads/dart-main-d03-v225-impl-20261226/tests/v225-mutation/fixtures.mjs` 의 M1·M18·M7 은 읽기만 했고 변경하지 않았다. 회귀 목적의 기존 기대값 변경으로 PASS 를 만들지 않는다.

## 1. 왜 별도 동등 fixture 인가
동결본 M1·M18·M7 은 작성 당시의 기대값(`assert`)을 고정하고 있어, 승인된 귀속 규칙(외부 감사 v8.35 §7~§11·§28~§30)이 바뀐 지금의 정상 동작과 정면으로 어긋난다. 동결본을 고쳐 PASS 시키면 과거 증거가 훼손되고 회귀 기준이 사라지므로, 동결본은 그대로 두고 **같은 방어선을 검증하는 신규 fixture 를 새 ID 로 설계**한다.

실행 시점 동결본 상태(무수정, 참고 기록):

| 동결 ID | 동결 assert | 현재 판독기 관찰값 | 판정 |
|---|---|---|---|
| M1 | false | `fundingAmount=2,264,850,000,000`(정정 전 1.5B×1,509.90), `currency=USD`, `foreignAmount=1,500,000,000` | 동결본 정정 후 2B 미채택 — **동결본은 손대지 않고 신규 M1-CURRENT 로 검증** |
| M18 | false | `fundingAmount=1,000,000,000`(정정 전) | 동결본 정정 후 2B 미채택 — **신규 M18-CURRENT·REVERSED·REMARK 로 검증** |
| M7 | true | `fundingAmount=4,000,000,000`, 수취인 2행(동일명 복제) | 동결 assert 통과 — **신규 M7-REACH·DUP·POS 로 복제 합산 방어선 분리 검증** |

## 2. 감사 §21.1 대응표

| 신규 fixture ID | 감사 항목 | 의미 | 검증하는 승인 규칙 |
|---|---|---|---|
| `M1-CURRENT` | M1-CURRENT | 현재 사건에 귀속된 외화 정정표 정상 처리 | 정정사항 절 C1 직접 연결 → `CURRENT_EVENT·CONFIRMED` 물리 셀 AFTER(2,000,000,000원 상당) → 통화 결합 USD×1,509.90 |
| `M1-OTHER` | M1-OTHER | 타 사건 외화 정정표 혼입 차단 | 과거 인용 제목 뒤 정정표 = `EXISTING_CITATION·EXCLUDED`(Z90-2) → 금융 공급 제외, 현재 표 1.5B×환율만 유지 |
| `M1-MUT` | M1-MUT | 통화·원화 환산 근거 연결 제거 검출 | `fundingValue = Math.round(amount * exchangeRate)` 제거 변이에서 `M1-CURRENT` 가 무너져 검출(KILLED) |
| `M18-CURRENT` | M18-CURRENT | 현재 사건 정정 후 금액 선택 | 정정표 AFTER 물리 셀 → `fundingAmount`·`newShares`·`issuePrice` 단일 증거 계약(EXT-R4-02) |
| `M18-REVERSED` | M18-REVERSED | 정정 열 반전 후 현재 금액 유지 | `정정 후` 열이 왼쪽이어도 AFTER 물리 열 선택 |
| `M18-REMARK` | M18-REMARK | 비고 금액 선택 변이 검출 | 비고 열(10·20·30)은 금융 셀 근거가 아니다(EXT-R4-02) |
| `M7-REACH` | M7-REACH | 독립 투자자 합산 분기 실제 도달 | 수취인 2명(1B·2B)의 개별 투자금 합 3B 가 조달금액으로 채택되는 분기 도달 |
| `M7-DUP` | M7-DUP | 동일 물리 배정 행 복제 합산 금지 | 동일 배정표가 2번 복제돼도 6B 가 아니라 3B(이중 합산 금지) |
| `M7-POS` | M7-POS | 서로 다른 정상 개별 투자금 합산 유지 | 서로 다른 투자자 1B·2B 합산 3B 유지(양성 보존) |

## 3. 신규 fixture 입력 구조(요지)

공통 표기: `T(rows)` = ONE `<TABLE>`, 문서 래퍼 = `<DOCUMENT><BODY>…</BODY></DOCUMENT>`, 접수번호는 `null`(구조화 값만 관찰).

### M1-CURRENT / M1-MUT
```
[기재정정] 주요사항보고서(전환사채 발행 결정)
정 정 신 고 ( 보고 )
3. 정정사항
T( [항 목 | 정정사유 | 정 정 전 | 정 정 후]
   [사채의 권면총액(원) | 금액 변경 | 1,500,000,000 | 2,000,000,000] )
통화단위 : USD
T( [기준환율등 | 1,509.90] )
1. 사채의 종류
T( [사채의 종류 | 제1회 무기명식 무보증 전환사채]
   [사채의 권면총액 (원) | 1,500,000,000] )
4. 자금조달의 목적
T( [운영자금(원) | 2,000,000,000] [합계(원) | 2,000,000,000] )
```
기대: 귀속 `CURRENT_EVENT·CONFIRMED`, `financialCells` 에 `FUNDING_AMOUNT AFTER = 2,000,000,000`, `fundingAmount=3,019,800,000,000`, `currency=USD`, `exchangeRate=1509.9`, `foreignAmount=2,000,000,000`.

### M1-OTHER
같은 문서에서 `1. 사채의 종류` 표를 먼저 두고, 정정표 앞에 과거 인용 제목 `<P>'주요사항보고서(전환사채 발행 결정)' (2025.03.14)</P>` 를 둔다. 정정표는 `EXISTING_CITATION·EXCLUDED`(Z90-2). 기대: 현재 표 기준 `fundingAmount=2,264,850,000,000`(1.5B×1,509.90), 인용 정정 후 2B(또는 2B×환율 3,019,800,000,000) 혼입 0.

### M18-CURRENT / REVERSED / REMARK
```
[기재정정] 주요사항보고서(유상증자결정)
3. 정정사항
T( [1. 신주의 종류와 수 | 정정 전 | 정정 후]
   [보통주식 (주) | 1,000,000 | 보통주식 (주) | 2,000,000]
   [운영자금(원) | 1,000,000,000 | 2,000,000,000]
   [보통주식 (원) | 1,000 | 보통주식 (원) | 1,000] )
```
- REVERSED: 머리글 `정정 후 | 정정 전`, 값도 물리 열 교체(왼쪽 2,000,000·2,000,000,000, 오른쪽 1,000,000·1,000,000,000).
- REMARK: 4열 머리글 `정정 전 | 정정 후 | 비고`, 비고 10·20·30.
기대(3종 동일): `fundingAmount=2,000,000,000`, `newShares=2,000,000`, `issuePrice=1,000`; REMARK 금융 셀 근거에 10·20·30 없음.

### M7-REACH / M7-DUP / M7-POS
```
(2026.09.16) 주요사항보고서(유상증자결정)
T( [1. 신주의 종류와 수 | 보통주식 (주) | 3,000,000] [6. 신주 발행가액 | 보통주식 (원) | 1,000] )
T( [제3자배정 대상자 | 배정주식수(주) | 납입금액(원)]
   [가상투자조합A | 1,000,000 | 1,000,000,000]
   [가상투자조합B | 2,000,000 | 2,000,000,000] )
```
- REACH: 위 문서(총액 미기재) → 수취인별 합산 분기 도달 → `fundingAmount=3,000,000,000`, 수취인 2명 1B·2B.
- DUP: 같은 배정표를 한 번 더 복제 → `fundingAmount=3,000,000,000`(6B 금지).
- POS: 위 문서에 `<P>모집 총액 : 3,000,000,000</P>` 명시 → `fundingAmount=3,000,000,000`, 개별 투자금 1B·2B 유지.

## 4. 변이 계약(M1-MUT · M18-REMARK)
| 변이 ID | 대상 방어선 | 변이 | 검출 fixture |
|---|---|---|---|
| `MUT-R5A-15` | 통화·원화 환산 근거 연결 | `funding.ts`: `fundingValue = Math.round(amount * exchangeRate);` → `fundingValue = amount;` | `M1-CURRENT`(및 `M1-MUT`) FAIL → KILLED |
| `MUT-R5A-05` | 비고 열 제외 | 정정표 그룹 밖 잔여 셀을 AFTER 로 승격 | `M18-REMARK` · `ZD-03` FAIL → KILLED |

실측 결과는 `results/mutations-r5a.json` 을 본다.

## 5. 실행 방법
```bash
export PATH=/workspace/.tools/node22/bin:$PATH
node downloads/d03-p2r5-a-finance-auth-20261229/scripts/m1-m18-equivalent-fixtures.mjs \
  /workspace/.tmp/d03_r5a/dart \
  downloads/d03-p2r5-a-finance-auth-20261229/results/m1-m18-equivalent-fixtures.json
```
종료 코드 0 = 신규 9/9 PASS. 동결 원본은 읽기만 하며 어떤 파일도 쓰지 않는다.
