# 02 — v2.2 변경 행 자체 안전성 분류표

> 상태 라벨: **`self-review; independent review pending`**
> v2.2 dist sha256 이 v2.1 과 달라져 harness-v41 의 수동 검수 레코드는 자동 재사용되지 않는다(REVIEW_REQUIRED). 이 문서는 구현자 자체 분류이며, 독립 검수(P1~P5 재검수)를 대체하지 않는다.

| # | 파일·위치 | 변경 요약 | 분류 | 안전성 근거(완화·손실 위험) | 잔여 위험·확인점 |
|---|---|---|---|---|---|
| 1 | document-attribution.ts 표제 토큰 | `증권신고서(…)`·각종 `…결정` 표제 추가 | 구조 | 표제 유형(share/bond/other) 비교로만 인용 판정. 호스트 사건과 같으면 동반표제 유지 | `…결정` 어휘 확장으로 실제 동반표제가 인용으로 오분류될 수 있음 → 33코호트 25건 span 변화, `state/value` 변화 0건으로 확인 |
| 2 | document-attribution.ts parseHeadingUnit | 표 행 표제·꼬리 `(정정)`·날짜 라벨 | 구조 | `dated`/`marker` 근거만 추가. 표 행은 첫 셀이 표제 토큰일 때만 | 표 셀 오탐 시 인용 구간 확대 가능 → 33코호트 판정 불변 확인 |
| 3 | document-attribution.ts findCitationSpanEnd | 짧은 결정형 소제목은 종료 아님 | 구조 | 문서명 전체형(괄호)일 때만 종료 → IR-05 보존, IR-26 보존 | `유상증자 결정` 류가 실제 복귀 경계였던 문서는 인용 연장 → Z90-C 로 흡수 |
| 4 | document-attribution.ts Z90-U/Z90-C | 상한 도달 후 미해결 구역, 동반 블록 미입증 구역 | 구조(강화) | 두 구역은 확정 승격 불가(undetermined) + 현재 사건 구역 텍스트에서 제외 | 정상 근거를 상한 뒤에 둔 문서는 값이 undetermined 로 내려갈 수 있음 → 33코호트에서 값 변화 0, 하네스 N01a·N01b·IR-27 설계 전이로 기록 |
| 5 | document-attribution.ts coverSecuritiesCore | 회차 앞 회사명 토큰 제거 | 구조 | `제N회` 앞 한 어절만 | 회사명이 증권 어휘(예 `…사채`)인 경우 오제거 가능 → adv34 34건 PASS 유지 |
| 6 | document-attribution.ts rights-structure | `증자전 발행주식총수` 제거 | 구조 | IR-10 해소. 구조 판정에서 과거 표지 행 제외 | `증자전 발행주식총수` 만 있는 정상 문서 = 발행 조건 아님(설계) |
| 7 | pricing-discount.ts Z90-U/Z90-C 후보 | rejected 대신 undetermined | 구조 | 값 null, 확정 불가. IR-26 은 같은 값·부호 중복으로 확정 보존 | 새 undetermined 후보가 같은 단계 확정값과 경쟁하면 state undetermined 로 내려감(설계) |
| 8 | pricing-discount.ts isIncompleteDuplicateOf | common+부호 중복, 0% 중복 | 구조 | 같은 값·같은 부호·단위 명시 조건 | `unitKnown` 미확인 0 값은 중복 인정 안 함 |
| 9 | pricing-discount.ts qualifierContextOf | 한정어 문맥 절·앞 제목·각주 | 구조 | 표 데이터 행 제외, 문장 종결 어미 제외 | 앞 절 제목에 다른 증권 어휘가 우연히 있으면 S5 탈락 → V21-31·IR-15 보존, 33코호트 ddr 변화 0 |
| 10 | structured-align.ts scopeText | 표지 정렬을 현재 사건 구역으로 | 구조 | 과거 인용 표지 배제. CE-14·IR-23 해소 | 호스트 표지가 인용 판정된 문서는 표지 정렬 미적용 → 33코호트 issue/exact 변화 0 |
| 11 | funding/issuance/conversion/assemble 구역화 | 인용 제외 텍스트에서만 후보 | 구조 | 정상 호스트 값 보존 사례: CE-13-HOSTGENUINE 2,000,000, CE-V2-06 100,000, IR-26 −10 | 구역 판정 오류가 곧 값 손실로 직결 → adv34 34건·positive-controls 8문서로 양성 확인 |
| 12 | conversion.ts 시나리오 문장 배제 | 리픽싱·최대 가정 문장 제외 | 구조 | X06 실문서 conv 3625 제거 | 실제 행사가액이 ‘리픽싱’ 문장에만 있는 문서는 후보 상실 가능 → 33코호트 conv 변화 0 |
| 13 | structured-readers.ts lastConsistentBondRowTerms | 사채 조건 라벨 행만 | 구조 | 재무제표 행 배제(228,985 제거) | 라벨 어휘 밖 정상 사채 표 행이 빠지면 shares 후보 상실 → 33코호트 shares 변화 0(20201014000275 만 의도 교정) |
| 14 | capital-actions.ts parseMergerAdjustmentRows | 대괄호 자사 절·자료형·비율 앵커 | 구조 | 타 법인(피흡수합병법인) 절·주석 문구 차단, 아시아나 회차 2건 보존 | 다른 회사 합병 문서가 같은 표제를 쓸 때 차단됨(설계 10-A-1) |
| 15 | dart-client.ts 합병 후처리 | 회차 상세·정확 1건·폴백 제거·`after` 덮어쓰기 제거 | 구조 | `rows[0]` 폴백 금지, 정정표 덮어쓰기 금지 | 회차 표기가 문서에 없어 미적용 → 오확정보다 보수적(미적용) |
| 16 | structured-align.ts normalizeRoundConsistency | 회차 불일치 시 이름만 해제 | 구조 | 최종 구조에서만 적용(표지·비전환권 정리 후) → 정상 이름 보존 | 정상 문서의 오탈자 회차는 이름 해제 → 33코호트 exact 변화 0 |
| 17 | structured-assemble.ts withdrawalReason 게이트 | 철회 사건일 때만 기록 | 구조 | 비철회 문서 오염 제거(X06 실문서·골든·33코호트 11건) | 철회 문서 표제·문장 판정이 못 잡으면 사유 소실 → 철회 케이스는 v2.1 기능 유지 여부를 시험으로 확인 필요(전체 시험에서 관련 실패 0) |
| 18 | pricing-discount.ts Z08/Z03/Z02 undetermined push | `signExplicit` 실제 부호 | 구조 | 부호 명시 후보만 중복 판정 | — |
| 19 | (미변경 확인) 제품 invariants·issuanceResult.status 규칙 | 무변경 | 경계 준수 | X06 `product_invariants_nonempty` 미충족 | 승인 필요 여부 컨트롤러 판단 |

**자체 판정**: 위 18개 변경 행은 모두 “구조 교정(기존 확정값을 보존하며 오염 경로만 차단)” 으로 분류함. 정상정보 손실은 하네스 양성(adv34 34·positive-controls 8문서 10행·33코호트)에서 0건 관찰. 독립 검수는 미완료(`independent review pending`).
