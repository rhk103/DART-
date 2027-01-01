# D-03 P2-R5-D — 등록 변이 127건 영향도 매트릭스

- 생성: 2026-12-29T09:44:43.621890+00:00
- 범위: 기존 105건(R3-G 계보) + R4 신규 22건(R4-A 15 · R4-B 7)

## 요약

| 구분 | 건수 |
|---|---:|
| 전체 등록 | 127 |
| 재실행 필수(RERUN_REQUIRED) | 122 |
| 동결·재설계 분리(FROZEN_REDESIGN_SEPARATE) | 3 |
| 제외(근거 확보)(EXCLUDED_WITH_BASIS) | 2 |

| 영향 분류 | 건수 |
|---|---:|
| DIRECT_R4 | 59 |
| DIRECT_R5_SCOPE | 42 |
| UPSTREAM | 11 |
| DOWNSTREAM | 10 |
| REDESIGN_REQUIRED | 3 |
| UNAFFECTED_PROVEN | 1 |
| NON_PRODUCT_TOOL | 1 |

## 127건 상세

| # | ID | 계보 | 대상 파일 | 방어/변이 요지 | R3-G·R4-G 결과 | 영향 분류 | R5-G 결정 |
|---:|---|---|---|---|---|---|---|
| 1 | M2 | 49-auths-rc2 | dart-bot/parse/structured-fields/funding.ts | 호스트 귀속 후보가 없을 때 타 사건 절(교환대상 사채) 후보 채택 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 2 | M3 | 49-auths-rc2 | dart-bot/parse/structured-fields/funding.ts | 정정 전후 금액이 같을 때 위치 재결합(통화 재검증) 생략 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 3 | M4 | 49-auths-rc2 | dart-bot/parse/structured-readers.ts | 회차 없는 두 적격 행 경합에서 첫 행 자동 채택 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 4 | M5 | 49-auths-rc2 | dart-bot/parse/structured-align.ts | 서로 다른 가격·수량 교차 조합으로 가상 조건 생성 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 5 | M6 | 49-auths-rc2 | dart-bot/parse/structured-readers.ts | 발행가 총액 오기 보정 상한 검사가 원문 명시 대상자 금액까지 삭제 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 6 | M7 | 49-auths-rc2 | dart-bot/parse/structured-fields/funding.ts | 복제된 대상자 표 두 벌의 합으로 정정 후 금액 보강 | SURVIVED | REDESIGN_REQUIRED | FROZEN_REDESIGN_SEPARATE |
| 7 | M8 | 49-auths-rc2 | dart-bot/parse/structured-align.ts | 비전환 회사채의 과거 전환사채 표에서 전환 조건 재생성 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 8 | M9 | 49-auths-rc2 | dart-bot/parse/structured-context.ts | IND224-19 — 상위 317·단일 상세 후보(316-1) 자동 채택 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 9 | M9C | 49-auths-rc2 | dart-bot/parse/structured-context.ts | M9와 **다른 입력 원본**(괄호 회차 표기)으로 같은 변이 검출 — 원본 보존(재구성: v2.2.4 재검수 출력 서명 정합) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 10 | M10 | 49-auths-rc2 | dart-bot/parse/structured-align.ts | EXT-V224-09 — 표지 금액 교체 시 종속 FX 속성(KRW·환율 null) 재판정 결과 오염 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 11 | M11 | 49-auths-rc2 | dart-bot/parse/structured-readers.ts | Q2(IND224-28) — 숫자만 있는 괄호 각주 `(1)` 을 제거하지 않아 숫자 토큰이 둘(수량·금액)로 읽혀 값 유실 (v2.2.8 문자열 재배치) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 12 | M12 | 49-auths-rc2 | dart-bot/parse/structured-fields/funding.ts | REV224-M01 — `권면총액` 정정 항목이 역할 판정에서 탈락 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 13 | M13 | 49-auths-rc2 | dart-bot/parse/structured-fields/funding.ts | EXT-V224-06 — 정정 후보 값 상충(2B/3B)에서 경합 대신 첫 값 채택 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 14 | M14 | 49-auths-rc2 | dart-bot/parse/structured-fields/funding.ts | Q1(P01) — 다른 사건 라벨(`교환대상 사채의 권면총액`)을 정정 조달금액 근거로 재소비 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 15 | M15 | 49-auths-rc2 | dart-bot/parse/structured-align.ts | REV224-M03 — 100,000,000,000 안의 부분 문자열 100,000 을 표지 단가(발행가) 근거로 사용 (v2.2.8 문자열 재배치) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 16 | M16 | 49-auths-rc2 | dart-bot/parse/structured-align.ts | EXT-V224-08 — 같은 줄의 다른 회차 가격·수량을 TermLink 로 연결 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 17 | M17 | 49-auths-rc2 | dart-bot/parse/structured-readers.ts | REV224-M05/P06 — 라벨-값 단독 대상자에게 전체 배정 입증 없이 총액·100% 부여 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 18 | M228-01 | 49-auths-rc2 | dart-bot/parse/tables.ts | 원본 셀 신원 제거 — ROWSPAN 상속 칸마다 다른 sourceCellId | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 19 | M228-02 | 49-auths-rc2 | dart-bot/parse/allocation-evidence.ts | 공유 금액 첫 개인 귀속 — 그룹 총액 대신 개별(INDIVIDUAL) 판정 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 20 | M228-03 | 49-auths-rc2 | dart-bot/parse/structured-readers.ts | 공유 금액 전 논리 행 복제 — GROUP_TOTAL 금액을 모든 대상자 행 investmentAmount 로 복사 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 21 | M228-04 | 49-auths-rc2 | dart-bot/parse/allocation-evidence.ts | 과거 이력 현재 사건 승격 — HISTORICAL_CHANGE 투영을 CURRENT 로 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 22 | M228-05 | 49-auths-rc2 | dart-bot/parse/structured-context.ts | 문서 전체 회차 검색 fallback 복원 — 주식 공모 문서에서 사채 회차 후보를 현재 회차로 승계 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 23 | M228-06 | 49-auths-rc2 | dart-bot/parse/target-allocation.ts | identityProof 미제공 VALID 복원 — 증거 없는 신원을 VALID 로 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 24 | M228-07 | 49-auths-rc2 | dart-bot/parse/target-allocation.ts | 미확정 사건끼리 동일성 확정 — 사건·구획 빈 문자열 수렴을 same-fact 로 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 25 | M228-08 | 49-auths-rc2 | dart-bot/parse/table-role-boundary.ts | 연속표 판정 근거 제거 — 명시 연속 신호 없이 모양만 같은 표를 CONTINUE | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 26 | M228-12 | 49-auths-rc2 | dart-bot/telegram.ts | 오류 문자열·빈 문자열 청크 정상 성공 처리 — 빈 summary 도 chunk 가 1개(naiveSuccess)가 되는 계약 파괴 | KILLED | UNAFFECTED_PROVEN | EXCLUDED_WITH_BASIS |
| 27 | M228-12S | 49-auths-rc2 | /workspace/.tmp/d03_r3g/scripts/mut/runner29/downstream_verifier_v228rc1.mjs | 검수기 의미 변이 — strictSummaryOutcome 성공 판정을 chunks.length > 0 로 (오류 문자열·빈 요약을 정상 성공으로 오인) | KILLED | NON_PRODUCT_TOOL | EXCLUDED_WITH_BASIS |
| 28 | M1 | 49-auths-rc2 | dart-bot/parse/structured-fields/funding.ts | BASELINE_FAIL — 기준선 픽스처 단언이 R3-G 트리에서 성립하지 않아 변이 검출 평가 불가(원복할 변이 미적용). 원인: R3-A/R2-A 귀속 규칙 변경으로 정정표(정정 전/후)가 O | BASELINE_FAIL | REDESIGN_REQUIRED | FROZEN_REDESIGN_SEPARATE |
| 29 | M18 | 49-auths-rc2 | dart-bot/parse/structured-fields/funding.ts | BASELINE_FAIL — 기준선 픽스처 단언이 R3-G 트리에서 성립하지 않아 변이 검출 평가 불가(원복할 변이 미적용). 원인: R3-A/R2-A 귀속 규칙 변경으로 정정표(정정 전/후)가 O | BASELINE_FAIL | REDESIGN_REQUIRED | FROZEN_REDESIGN_SEPARATE |
| 30 | M228-09R | 49-auths-rc2 | dart-bot/parse/recipient-projection-authority.ts | M228-09(v228, 앵커 이동) 동일 의도 — HELD/CONFLICT 금액을 null 로 투영하지 않고 확정 금액으로 저장 (R2-C: 파일 이동 앵커 조정 recipient-projecti | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 31 | M228-10R | 49-auths-rc2 | dart-admin/src/lib/inspector-model.ts | M228-10(v228, 앵커 이동) 동일 의도 — 하류 웹 표시 모델이 보류 금액을 자동 재산출 | KILLED | DOWNSTREAM | RERUN_REQUIRED |
| 32 | M228-11R | 49-auths-rc2 | dart-bot/service.ts | M228-11(v228, 앵커 이동) 동일 의도 — 권위 대체를 꺼 only-if-empty·composite 병합으로 되돌림 | KILLED | UPSTREAM | RERUN_REQUIRED |
| 33 | MRC-01 | 49-auths-rc2 | dart-bot/parse/recipient-projection-authority.ts | EXT-V228-01 — sourceReadComplete 미제공을 완료로 간주해 교체 권한 승격(REP-01) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 34 | MRC-02 | 49-auths-rc2 | dart-bot/parse/recipient-projection-authority.ts | EXT-V228-01 — 부분 기재(PARTIAL) 목록을 전체 대상자로 확정해 교체(REP-03) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 35 | MRC-03 | 49-auths-rc2 | dart-bot/parse/recipient-projection-authority.ts | EXT-V228-01 — 확정적 빈 결과(CONFIRMED_EMPTY)를 추출 실패(HOLD)와 같게 처리(REP-04) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 36 | MRC-04 | 49-auths-rc2 | dart-bot/parse/table-role-boundary.ts | EXT-V228-05 — 명시 연속 근거 게이트를 무력화해 단위 선언·모양 일치만 있는 표를 CONTINUE 승격(CONT-X01) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 37 | MRC-05 | 49-auths-rc2 | dart-bot/parse/structured-readers.ts | EXT-V228-06 — 사건 귀속(과거·다른 증권·다른 회차) 판정을 꺼 과거 사채 배정표를 현재 대상자로 승격(EVT-X02/X03) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 38 | MRC-07 | 49-auths-rc2 | routes/public.ts | 공개 amountStatus 최소 계약 — 내부 amountCandidates(소유 범위·후보금액)를 공개 변환에서 제거하지 않음 | KILLED | DOWNSTREAM | RERUN_REQUIRED |
| 39 | MRC-08 | 49-auths-rc2 | routes/public.ts | 공개 amountStatus 최소 계약 — 이전 저장 객체의 GROUP_TOTAL/EVENT_TOTAL 을 HELD 로 호환 투영하지 않고 그대로 노출 | KILLED | DOWNSTREAM | RERUN_REQUIRED |
| 40 | MRC-09 | 49-auths-rc2 | dart-admin/src/lib/inspector-model.ts | 공개 계약 0원 — 실제 0원을 누락/파생으로 오인해 웹 표시 금액이 0을 잃음(API-X04) | KILLED | DOWNSTREAM | RERUN_REQUIRED |
| 41 | MRC-10 | 49-auths-rc2 | dart-bot/service.ts | EXT-V228-03 — 별개 레코드 생성에서 이전 사건 내부 키(amountCandidates·과거 버전 키) 잔존(REP-08) | KILLED | UPSTREAM | RERUN_REQUIRED |
| 42 | MRC-11 | 49-auths-rc2 | dart-bot/service.ts | EXT-V228-03 — 새 문서의 별개 레코드에 이전 접수번호를 붙여 저장(REP-09) | KILLED | UPSTREAM | RERUN_REQUIRED |
| 43 | MRC-12 | 49-auths-rc2 | dart-bot/parse/event-attribution.ts | EXT-V228-06 — 표제 일자가 앞선 구획보다 이르다는 근거를 끄고 과거 표를 현재 대상자로 합침(EVT-X04) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 44 | MRC2-01 | 49-auths-rc2 | dart-bot/service.ts | EXT-RC1-01/02 — 호출부가 사건 동일성 판정 결과를 재해석해 false(=미확정)를 true 로 넘김(RC1-A01/A02/A04 가 검출) | KILLED | UPSTREAM | RERUN_REQUIRED |
| 45 | MRC2-02 | 49-auths-rc2 | dart-bot/service.ts | EXT-RC1-03 — 기존 recipient 0·subscribers 2 인 기존 레코드를 신규 객체로 동일시해 부분 추출로 subscribers 를 덮어씀(RC1-B01/B02/B03 이 검출) | KILLED | UPSTREAM | RERUN_REQUIRED |
| 46 | MRC2-03 | 49-auths-rc2 | dart-bot/service.ts | EXT-RC1-04 — 별개 레코드에서 공통 금액 투영기를 건너뛰어 5억원 충돌 금액이 확정 금액으로 살아남음(RC1-B04 가 검출) | KILLED | UPSTREAM | RERUN_REQUIRED |
| 47 | MRC2-04 | 49-auths-rc2 | dart-bot/parse/recipient-projection-authority.ts | EXT-RC1-05 — 물리 키 불일치 후 index+name fallback 으로 타인 CONFLICT 결정 승계(RC1-C01 이 검출) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 48 | MRC2-05 | 49-auths-rc2 | dart-admin/src/lib/inspector-model.ts | EXT-RC1-06 — HELD/CONFLICT 상태를 investmentAmount 키 존재 여부에 종속시켜 키 부재 시 shares×issuePrice 재산출(RC1-D01/D02 가 검출) | KILLED | DOWNSTREAM | RERUN_REQUIRED |
| 49 | MRC2-06 | 49-auths-rc2 | routes/public.ts | EXT-RC1-07 — 공개 변환에서 보류 상태 행의 금액 null 강제를 제거해 CONFLICT·GROUP_TOTAL + 실제 숫자가 공개 금액으로 남음(RC1-D03/D04/D05 가 검출) | KILLED | DOWNSTREAM | RERUN_REQUIRED |
| 50 | AUTH-S-MUT-01 | 1-auths-mut01 | dart-bot/parse/recipient-projection-authority.ts | P1-D가 body 출처 차단을 deriveRoundEvidence 정본 출처 게이트로 통합; 같은 의미(본문 fallback 회차 정본 승격 금지)의 최종 트리 가드로 대상 이동 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 51 | P1D-MUT-01 | 8-p1d | dart-bot/parse/recipient-projection-authority.ts | RoundAuthority 무력화(미입증 회차에도 생성·교체 권한 부여) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 52 | P1D-MUT-02 | 8-p1d | dart-bot/parse/structured-context.ts | 제목 같은 줄 경계 검사 되돌림(\s* 가 줄바꿈 소비) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 53 | P1D-MUT-04 | 8-p1d | dart-bot/attachment-inheritance.ts | 첨부정정 상속 후 금액 상태 재투영 제거 | KILLED | UPSTREAM | RERUN_REQUIRED |
| 54 | P1D-MUT-05 | 8-p1d | dart-bot/power-map-backfill.ts | 세력지도 백필 병합의 보류 금액 보호 제거 | KILLED | DOWNSTREAM | RERUN_REQUIRED |
| 55 | P1D-MUT-07 | 8-p1d | dart-bot/parse/recipient-projection-authority.ts | 관리자 정정 금액 상태 일관성 검사 무력화 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 56 | P2A-MUT-01 | 10-p2a | dart-bot/parse/price-evidence.ts | 유상증자 정정표 주식종류 (원) 행의 발행가 역할 판정 무력화 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 57 | P2A-MUT-02 | 10-p2a | dart-bot/parse/price-evidence.ts | 정정 전/후 열 의미 판정을 항상 AFTER로 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 58 | P2A-MUT-03 | 10-p2a | dart-bot/parse/price-evidence.ts | supportsIssuePrice 후보 필터에서 정정 전(BEFORE) 배제 제거 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 59 | P2A-MUT-04 | 10-p2a | dart-bot/parse/price-evidence.ts | 주식종류(보통주 우선) 분리 제거 — 우선주 가격 혼입 허용 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 60 | P2A-MUT-05 | 10-p2a | dart-bot/parse/price-evidence.ts | 표 머리글의 역할 어휘 칸을 전역 표 제목으로 다시 포함(ROWSPAN 절 제목 누출) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 61 | P2A-MUT-06 | 10-p2a | dart-bot/parse/structured-align.ts | 유상증자 문서에서 supportedByConversionTerms 차단 제거(전환가액 → 보통주 발행가 승격 허용) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 62 | P2A-MUT-07 | 10-p2a | dart-bot/parse/structured-assemble.ts | 정정 전 raw 발행가를 정정 후 표 근거로 바로잡는 규칙 제거 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 63 | P2A-MUT-08 | 10-p2a | dart-bot/parse/structured-assemble.ts | 문장형 `1주당 발행가액은 N원` 라벨 복원 제거 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 64 | P2A-MUT-09 | 10-p2a | dart-bot/parse/price-evidence.ts | 표 후보 충돌 시 보류 대신 첫 값을 확정으로 승격 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 65 | P2A-MUT-10 | 10-p2a | dart-bot/parse/structured-assemble.ts | 현재 사건 구역 대신 mainDoc 전체에서 표 근거 수집(과거 인용 혼입) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 66 | P1D-MUT-03 | 8-p1d | dart-bot/renderers/index.ts | 텔레그램 보류 상태 가드 무력화(첫 행/aggregate 상태 검사 제거) | KILLED | DOWNSTREAM | RERUN_REQUIRED |
| 67 | P1D-MUT-06 | 8-p1d | dart-bot/correction-comparison.ts | 정정 비교에서 금액 상태 키 제거 | KILLED | UPSTREAM | RERUN_REQUIRED |
| 68 | P1D-MUT-08 | 8-p1d | dart-bot/power-map-graph.ts | 세력지도 그래프의 보류 대상자 관계 유지 제거 | KILLED | DOWNSTREAM | RERUN_REQUIRED |
| 69 | P2C-MUT-01 | 10-p2c | dart-bot/service.ts | 보류 회차 부분 일치(포함) 시 발행명칭 전체 삭제로 되돌림 | KILLED | UPSTREAM | RERUN_REQUIRED |
| 70 | P2C-MUT-02 | 10-p2c | dart-bot/parse/recipient-projection-authority.ts | SAME_EVENT_REFRESH 미입증 회차 자기강화 차단 무력화 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 71 | P2C-MUT-03 | 10-p2c | dart-bot/service.ts | 새 판독 미입증 회차가 저장본 정본(PROVEN) 근거를 격하하도록 되돌림 | KILLED | UPSTREAM | RERUN_REQUIRED |
| 72 | P2C-MUT-04 | 10-p2c | dart-bot/attachment-inheritance.ts | [첨부정정] 상속 미입증 회차 가드 제거 | KILLED | UPSTREAM | RERUN_REQUIRED |
| 73 | P2C-MUT-05 | 10-p2c | dart-bot/parse/recipient-projection-authority.ts | 물리 행 키 불일치를 index·이름 fallback 으로 되살리도록 되돌림 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 74 | P2C-MUT-06 | 10-p2c | dart-bot/parse/recipient-projection-authority.ts | 그룹·사건 총액 소유권 공개 상태(HELD) 검사 제거 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 75 | P2C-MUT-07 | 10-p2c | dart-bot/parse/recipient-projection-authority.ts | 물리 키 일치 시 이름 독립 근거 충돌 검사 제거 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 76 | P2C-MUT-08 | 10-p2c | dart-bot/power-map-backfill.ts | 내부 재저장 경로 상태·후보 쌍 정합(reconcile) 제거 | KILLED | DOWNSTREAM | RERUN_REQUIRED |
| 77 | P2C-MUT-09 | 10-p2c | dart-bot/parse/recipient-projection-authority.ts | 내부 재저장 보존 헬퍼(preserveInternalAmountEvidence) 무력화 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 78 | P2C-MUT-10 | 10-p2c | dart-bot/parse/structured-context.ts | 표 문맥 증거 검사(termsContextIsCurrent) 무력화 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 79 | R1A-M1 | 4-r1a | routes/admin/shared.ts | 입력 검증 제거 (inputIssues=[]) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 80 | R1A-M2 | 4-r1a | routes/admin/shared.ts | 최종 저장 객체 재검증 제거 (targets=[]) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 81 | R1A-M3 | 4-r1a | routes/admin/shared.ts | 조용한 수선 (HELD/CONFLICT investmentAmount=null 자동 치환) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 82 | R1A-M4 | 4-r1a | routes/admin/shared.ts | power-map 경로 공통 검증 미호출 (power-map.ts P2G 원본 복원) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 83 | R1B-MUT-01 | 4-r1b | dart-bot/parse/recipient-projection-authority.ts | PARTIAL 보호만 제거 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 84 | R1B-MUT-02 | 4-r1b | dart-bot/parse/recipient-projection-authority.ts | 물리 키 불일치 보호만 제거 (index·이름 fallback 연결) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 85 | R1B-MUT-03 | 4-r1b | dart-bot/parse/recipient-projection-authority.ts | 중복 물리 키 보호만 제거 (첫 결정 자동 채택) | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 86 | R1B-MUT-04 | 4-r1b | dart-bot/parse/recipient-projection-authority.ts | 미입증 구체 회차 HOLD만 제거 | KILLED | DIRECT_R5_SCOPE | RERUN_REQUIRED |
| 87 | R2A-MUT-01 | 2-r2a | dart-bot/parse/table-event-attribution.ts | 미표제 타 사건 정정표 제외를 해제한다(판정은 남기고 Z90-2 제외 구역만 제거) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 88 | R2A-MUT-02 | 2-r2a | dart-bot/parse/table-event-attribution.ts | 제목 없는 정상 현재 정정표의 긍정 귀속(유일한 현재 사건 구조)을 제거한다 — 모든 미표제 정정표를 제외 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 89 | MUT-R3A-01 | 10-r3a | dart-bot/parse/table-event-attribution.ts | EXT-R2-02 C1 직접 연결(in-correction-section) 필수 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 90 | MUT-R3A-02 | 10-r3a | dart-bot/parse/table-event-attribution.ts | EXT-R2-03 C2 사건 그룹 유일성 검사 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 91 | MUT-R3A-03 | 10-r3a | dart-bot/parse/table-event-attribution.ts | EXT-R2-03 사건 그룹 판정(다른 사건 충돌 분리) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 92 | MUT-R3A-04 | 10-r3a | dart-bot/parse/table-event-attribution.ts | EXT-R2-02 mixed 역할 차단(직접 연결 있어도 확정 금지) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 93 | MUT-R3A-05 | 10-r3a | dart-bot/parse/table-event-attribution.ts | EXT-R2-04 줄 매핑 실패 물리 표 차단(excluded/maySupply) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 94 | MUT-R3A-06 | 10-r3a | dart-bot/parse/document-attribution.ts | EXT-R2-04 HTML 물리 범위 차단(buildCurrentScopeHtml) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 95 | MUT-R3A-07 | 10-r3a | dart-bot/parse/table-event-attribution.ts | EXT-R2-05 CURRENT_SHARE_PRICE_STRUCTURE_RE '의' 허용 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 96 | MUT-R3A-08 | 10-r3a | dart-bot/parse/structured-align.ts | EXT-R2-06 전체 문서 폴백 스코프 텍스트(현재 사건 구역만) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 97 | MUT-R3A-09 | 10-r3a | dart-bot/parse/table-event-attribution.ts | EXT-R2-02·ZB-09·ZB-14 정정 신호 인용 구역 격리 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 98 | MUT-R3A-10 | 10-r3a | dart-bot/parse/table-event-attribution.ts | EXT-R2-02 비발행 사건 정정문서 차단(E1) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 99 | R3B-MUT-01 | 7-r3b | routes/admin/shared.ts | EXT-R2-07 previousVersion 정확 일치 전용 분기 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 100 | R3B-MUT-02 | 7-r3b | routes/admin/shared.ts | EXT-R2-07 원본 버전 우선(표시 폴백 금지) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 101 | R3B-MUT-03 | 7-r3b | routes/admin/shared.ts | EXT-R2-07 정규화 동등성 재허용 금지 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 102 | R3B-MUT-04 | 7-r3b | routes/admin/shared.ts | EXT-R2-08 표시 초안 ↔ 저장 원본 경계(의도 변경만 반영) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 103 | R3B-MUT-05 | 7-r3b | routes/admin/shared.ts | EXT-R2-08 중첩 의도 변경 재귀 병합(배열 원소) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 104 | R3B-MUT-06 | 7-r3b | routes/admin/shared.ts | EXT-R2-08 편집 기준선 = 사용자가 본 표시 초안 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 105 | R3B-MUT-07 | 7-r3b | routes/admin/shared.ts | EXT-R2-07 구 클라이언트 표시 호환 경로 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 106 | MUT-R4A-01 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-02 그룹 내부 명시적 충돌 쌍(A⊥C) 차단 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 107 | MUT-R4A-02 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-02 직접 근거 없는 중간 교량 표 차단(clique) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 108 | MUT-R4A-03 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-02 가격 충돌만으로 사건 동일성 확정 금지(COMPATIBLE_BUT_UNPROVEN) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 109 | MUT-R4A-04 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-02/04 동일 라벨 다중 값 부분 겹침의 잔여 충돌 확인 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 110 | MUT-R4A-05 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-04 단위·통화 신원 분리(typed key) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 111 | MUT-R4A-06 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-04 정정 후 열이 왼쪽인 표의 물리 열 값 사용 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 112 | MUT-R4A-07 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-04 마지막 숫자 셀(비고 열) 대신 정정 후 물리 열 값 사용 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 113 | MUT-R4A-08 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-03 실제 절 제목 경계로 정정사항 절 종료 판정(권한 전이 금지) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 114 | MUT-R4A-09 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-03 40줄 거리 휴리스틱 제거(절 안이면 40·41줄 동일) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 115 | MUT-R4A-10 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-03 unknown 증권 역할의 C1 금융 필드 공급 권한 우회 차단 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 116 | MUT-R4A-11 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-03 C1 직접 연결도 사건 충돌 검사를 우회하지 않음 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 117 | MUT-R4A-12 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-03 문서 제목 일치만으로 인용 구역 해제 금지(정정사항 절 제목 인접 요구) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 118 | MUT-R4A-13 | R4-A | dart-bot/parse/document-attribution.ts | EXT-R3-05 물리 제거 표의 줄을 재매핑에서 제외(동일 행 문자열 보존) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 119 | MUT-R4A-14 | R4-A | dart-bot/parse/structured-align.ts | EXT-R3-05 가격 정렬 현재 구역 인자 필수(전체 문서 폴백 금지) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 120 | MUT-R4A-15 | R4-A | dart-bot/parse/table-event-attribution.ts | EXT-R3-02 정체성 있는 클러스터에 대한 가격 전용 표의 가격 후보 결합(PR-Conflict 유지) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 121 | R4B-MUT-01 | R4-B | routes/admin/shared.ts | EXT-R3-06 신원 기반 배열 병합(mergeIdentifiedArray) → 위치(index) 병합으로 회귀 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 122 | R4B-MUT-02 | R4-B | routes/admin/shared.ts | W-07 conversionPriceHistory 표시 정규화 숨김 꼬리 보존 비활성 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 123 | R4B-MUT-03 | R4-B | routes/admin/shared.ts | W-08 표시 기준선·저장 버전 정합 검증 무력화(혼합 기준선 통과) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 124 | R4B-MUT-04 | R4-B | routes/admin/reports.ts | EXT-R3-07 이력 복원 스냅샷(afterStored) 대신 요청 초안(correctedExtracted)으로 복원 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 125 | R4B-MUT-05 | R4-B | routes/admin/shared.ts | EXT-R3-07 이력 응답 afterStored 를 요청 초안(correctedExtracted)으로 혼동 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 126 | R4B-MUT-06 | R4-B | routes/admin/shared.ts | 신원 미해결 객체 배열 명시적 400 제거(조용히 초안 대체) | KILLED | DIRECT_R4 | RERUN_REQUIRED |
| 127 | R4B-MUT-07 | R4-B | routes/admin/shared.ts | W-05/W-06 사본 recipientDetails 신원 병합 → 이름 사전 병합으로 회귀 | KILLED | DIRECT_R4 | RERUN_REQUIRED |
