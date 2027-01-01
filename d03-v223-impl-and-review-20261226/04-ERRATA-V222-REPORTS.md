# 04. 정정 부록 — v2.2.2 보고·산출물 문서 오류 (원본 무수정)

- 작성: 2026-12-26 · **기존 v2.2.2 폴더는 한 바이트도 수정하지 않았다**(`results/immutability-check.json`: MANIFEST 508/508 · FINAL 55/55).
- 이 부록은 외부 독립 기술감사(EXT-V222-11·12·17.1)와 L5 조사에서 확인된 **문서 층 오류**만 기록한다.
  제품 동작 결함이 아닌 것과 제품 결함을 구분해 적는다.

| # | 문서·위치 | 적힌 값 | 사실 | 확인 방법 | 성격 |
|---|---|---|---|---|---|
| 1 | `dart-main-d03-v222-impl-20261226/tests/indrev-v222-adv/README.md` L35 | `MAJOR 6` | **MAJOR 7** — 같은 리뷰 본문이 M01~M07 7건을 열거(`11-D03-V222-INDEPENDENT-REVIEW.md` L24~30), `FINAL-MANIFEST-V222.md` L91 도 `MAJOR 7` | grep | README 요약 숫자 오기 |
| 2 | 같은 폴더 `tests/indrev-v222-adv/SHA256SUMS.txt` vs 최종 보고 | 보고 40레코드 | 파일 **39행**(`wc -l`) | `wc -l` | 보고 숫자 오기(원인은 누적 중 중복 1행 계수로 추정 — 기록상 미확정) |
| 3 | `01-K1-K5-COVERAGE-AND-FINDINGS.md` L13~16 대응표 | `REV221-m01`=K3 · `REV221-m02`=K4 | 1-K1-K5 표의 **ID 표기 혼용** — 표 머리 행은 `REV221-M01`(대문자 M, K1)로 시작하나 아래 행의 `REV221-m01`·`REV221-m02`(소문자 m)는 각각 K3·K4 를 가리킨다. K1~K4 의 큰 지적은 `REV222-M01~M07`, 세부 항목이 `REV221-m01/m02` — **같은 글자의 대소문자가 다른 지적을 가리킨다** | 표 대조 | 표기 혼용(내용 오류 아님) |
| 4 | `01-K1-K5-COVERAGE-AND-FINDINGS.md` 대응표의 제품 시험 건수 | K1 14 · K2 4 · K3 4 · K4 13 = **35건** | 실제 `test/d03-v222-structural-correction.test.ts` 실행 **37건**(정적 `test(` 34개 + 반복 생성; 최신 실행 로그 37 pass). K2 5건(K1 14·K2 5·K3 4·K4 11 = 34 + 생성 3) | test 실행 | 대응표 숫자 불일치 |
| 5 | v2.2 `MANIFEST.md` (27레코드) vs v2.2 보고의 대조 대상 수(37) | 37 대상 | v2.2 폴더 실제 파일 687개 중 MANIFEST 레코드 **27개**(최상위 7 + 하위 20) | `find`/grep | 매니페스트 대상 범위와 보고 표기 불일치 |
| 6 | `results/ext-v2-e02-ce14-contrast-matrix.json` `summary` | `invarianceHolds: true` · `invarianceChecksPass: false` | **두 플래그는 서로 다른 판정이다**(probe L157~158):<br> · `invarianceHolds = Object.values(out.invariance).every(v => v.invariantHolds)` — M1 과거 인용 변이 3건에서 현재 출력 변경 **0**이면 true → **true**<br> · `invarianceChecksPass = allChecks.every(v => v.expectedHolds)` — 불변 3 + 민감도 6 = 9건 전체가 `expectedChanged` 와 실제 변경 집합이 일치해야 true. 민감도 기대는 "과거 인용 변이 시 현재 출력이 따라 바뀐다"(구 오염 현상)를 적어 둔 것이라 v2.2.2 이후에는 변경 0 → expectedHolds false → **false**<br> ⇒ 모순이 아니다. `invarianceHolds` 가 원하는 속성(오염 비전파)이고, `invarianceChecksPass=false` 는 **구 기대 문구가 더 이상 성립하지 않는다**는 뜻(그 기대 자체가 v2.2.1 교정의 대상) | probe L120~158 + `results/ce14-matrix-v223.json` | 플래그 의미 미기재(모순 아님) |
| 7 | v2.2.1 `02-COHORT-51FIELD-GROUND-TRUTH.md` §3.1 (v2.2.2 보고서에 그대로 인용) `20261105000517` callOption 50% 근거 | "재무약정 문구 `사채 발행 이후 지급보증 또는 담보권이 설정되는 채무의 합계액이 직전 회계연도 자기자본의 50% 이내 유지`" | **그 문구는 원문에 없다.** 원문(로컬 zip, 94,187행)에서 `지급보증`+`%` 동시 출현 0행 · `50% 이내` 0행.<br>실제 첫 선택 경로 = v2.2 `matchCallOptionLimitRate` **패턴 1** `(\d+)%\s*(?:를\|을)?\s*초과하지\s*않` 이 **32,552행·55,531행** `…지분율이 50%를 초과하지 않지만, … 종속기업투자로 분류` 에서 일치(지분율 판단 각주). `50% × 780,000,000,000 = 390,000,000,000` = 보고된 maxAmount 와 일치 | `tests/l5_bondname_report.py` · `results/l5-evidence.json` · v2.2 `structured-readers.ts` 패턴 대조 | **원문 인용 오류**(근거 문구 정정) |
| 8 | 같은 문서 §3.6 `20201014000275` | "같은 원인(합병 전 옛 회차 표기·취득 객체 부재)" | 역할 대조: `제3회차 무기명 무보증 공모 전환사채 발행의 건`(주총 안건 3행+정정 2행)은 **이 증권신고서의 공모 발행 대상**, `합병 전 제1·2·3회차(이디지씨헬스케어 사모) → 합병 후 제4·5·6회차`(9행)는 **타 법인의 기발행 사모채**. 둘은 다른 회사·다른 증권 → 최상위 `issueRound=3회` 가 공모를 가리킬 여지가 남는다(현행 null 유지 = 미결 정책 후보) | `results/l5-evidence.json` | 역할 기술 보완 |
| 9 | 같은 문서 §3.5 `treasuryBondAcquisition.bondName` 7건 | "입증된 정상 복원" | 원문 명칭 실재는 확인(2~11행)되나 7문서 모두 취득 사건 라벨 5종(`취득 대상 사채`·`만기전 취득`·`취득 후 사채의 권면`·`매각 대상 사채`·`만기전취득사유`) **각 0건**. `readTreasuryBonds` 가 취득 게이트가 닫혀도 `issueRound`·`bondName` 을 남기는 유령 객체 → **"원문 명칭 존재 · 객체 귀속 미확정"** 로 재분류 | `results/l5-evidence.json` · `treasury-bond.ts:109,786~801` | 분류 정정 |

- 이 밖에 v2.2.2 보고서의 수치(초기화면·시험 결과·해시)는 v2.2.3 재실행으로 전부 재현됐고, 위 9건 외에 새로 발견된 문서 오류는 없다.
