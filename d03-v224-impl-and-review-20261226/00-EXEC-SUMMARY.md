# 00. D-03 v2.2.4 격리 구조 교정 — 실행 요약

- 작성: 2026-12-26 (Asia/Seoul)
- 승인: 사용자 정식 승인 `#169004` (2026-12-26 16:12:38 KST) — `D03-V224-EXTERNAL-REFERENCE v1.0-RC1` §12 기준
- 격리 출력:
  - 참조 패키지: `downloads/d03-v224-external-reference-20261226/`
  - v2.2.4 격리 구현: `downloads/dart-main-d03-v224-impl-20261226/`
  - 변이 시험 사본: `/workspace/.tmp/d03_v224_mutation/` (v2.2.3 원본·v2.2.4 `patched/src` 직접 변이 금지 준수)
- 불변 기준선 확인: `results/immutability-check.json` **allOk: true**
  - v2.2.3 `MANIFEST.md` 524/524 일치 · v2.2.3 동결 dist `b4cd459b…b3d4f` 일치
  - `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 불변 (untracked `BLOCKED.md`·`reports/` 는 착수 전부터 존재)
  - 변이 시험 후 v2.2.4 `patched/src·test` 집계 SHA256 `3ec661b0…` = 원본 스냅샷 일치 (무손상)

## 1. 한 줄 결론

- **참조 패키지**: 파일화·`tsc`·44계약시험 **44/44 PASS**·120건 자동대조 **불일치 0**. 참조 코드 자체의 타입/논리 오류는 발견되지 않았다(수정 0).
- **v2.2.4 구조 교정**: **부분 완료**. 최우선 P01·P02·P03·P08 및 P04·P05 일부를 격리 구현(6파일). **P06·P07·P09 미구현**, P02의 일부 항목 미착수.
- **검증**: `tsc --noEmit` exit 0 · esbuild 번들 성공 · **dist SHA256 `7469136d3d00d0d50abc47a798199fda52b64b23addb216d2c96ced33a734f52`**
- **E224 제품 통합 시험 40건**: v2.2.4 **39 PASS / 1 FAIL(`E224-P02`)** · v2.2.3 **26 PASS / 14 FAIL** (교정 전 검출력)
- **기존 평가기 회귀**: 강화 176건 v2.2.4 **167 PASS / 3 FAIL / 0 INVALID / 5 관측**(v2.2.3 170/0/0/5) · 독립 적대 40건 **39 PASS / 1 FAIL**(v2.2.3 34/6; 6건 해소, 1건 신규 FAIL)
- **신규 실패 4건은 전부 "기존 기대 계약 재심" 후보**다(P03 교정으로 명시 금액 보존·같은 회차 경합). 기존 시험·기대값은 수정하지 않았다.
- **변이 10종**: **6/10 검출**, 4종 미검출(M1·M5·M9·M10 — 픽스처가 해당 분기를 실제로 타지 않음).

## 2. 핵심 수치 표

| 항목 | 결과 | 증거 |
|---|---|---|
| 참조 `tsc -p tsconfig.json` | exit 0 | `downloads/d03-v224-external-reference-20261226/build/` |
| 참조 계약시험 44건 | 44/44 PASS | `…/results/reference-test.log` |
| 참조 120건 자동대조 | mismatch 0 · v221 14P/26F · v222 19P/21F · v223 34P/6F | `…/results/independent-120-comparison.json` |
| v2.2.4 `tsc --noEmit` | exit 0 · 진단 0 | `logs/tsc.log` |
| v2.2.4 esbuild 번들 | 성공 · dist `7469136d…a734f52` | `results/dist-sha256.txt` |
| v2.2.4 변경 소스 | **6파일** | `changed-files.txt` · `diffs/v223-to-v224.diff` |
| E224 통합 40건 | v2.2.4 **39P/1F** · v2.2.3 26P/14F | `results/e224-on-v224.json` · `e224-on-v223.json` |
| 강화 평가기 176건 | v2.2.4 167P/3F/5관측/0무효 | `results/v223eval-on-v224.json` |
| 독립 적대 40건 | v2.2.4 39P/1F (6 해소 · 1 신규) | `results/adv-indrev-v224.json` · `indrev-transitions-v223-v224.json` |
| 제품 회귀시험 d03-v221/222/223 (115건) | 112P/3F (전부 기존 기대 재심) | `results/d03-product-tests-v224.log` |
| 전체 `node --test` | 1264 tests · 1206P · 56F · 2skip · **실패 집합 차집합 0** | `results/full-node-test-v224.log` · `full-node-test-faildiff.json` |
| 33코호트 | `cohort33-v224-full.jsonl` **바이트 동일** (0필드 변화) | `results/cohort33-diff-v223-v224.json` |
| 골든 14건 | 14/14 · diff 0 | `results/golden-14-v224.log` |
| 실공시 63건 골든 | 63건 파싱 일치 · 스냅샷 불일치 **8필드(v2.2.3과 동일 목록)** | `results/golden-corpus-v224.log` |
| 116행 하네스 | evidenceValid true · **row diff 0** | `results/harness-v224-run.json` |
| 변이 10종 | **6/10 검출** (M2·M3·M4·M6·M7·M8) | `results/mutation-v224.json` |
| v2.2.3 불변 | MANIFEST 524/524 · dist 일치 · HEAD 일치 | `results/immutability-check.json` |

## 3. 구현한 구조 교정 (요약)

- **P01 `correction-table.ts`**: 정정표를 원본 HTML 오프셋으로 읽어 `LocatedCorrectionEntry`(field/before/after 셀 범위·rowStart·expanded·fieldLabel)를 pre-sanitize 항목과 1:1 보존. 중첩 표 깊이 추적.
- **P02 `structured-fields/funding.ts`**: 정정 후 금액을 `afterText` 역검색(`indexOf`)·`numberTokenIndex` 없이 **셀 원천 오프셋**으로만 결합. 셀 전체가 단일 정수 금액일 때만 금액(숫자 접합 차단). 동일 금액 정정도 근거가 바뀌면 재판정. foreignEvent 절 통화 선언 비결합 · 타 사건 후보 폴백(부활) 차단 · 보강자 외화 절 제외 · 복제 표 블록 시 대상자 합 보강 제외.
- **P03 `structured-readers.ts`**: 명시/파생 금액 출처 분리(`derivedAmountIndexes`) → 명시 금액 덮어쓰기 금지 · 단독 대상자 자동 총액 부여에 "전체 배정 입증" 요구 · `lastConsistentBondRowTerms` 같은 회차 다른 조건 = 경합(마지막 행 자동 선택 제거) · 대상자 금액·주식수 셀 단일 숫자 토큰 판정(숫자 접합 금지).
- **P04 `structured-context.ts`**: `detailedRoundKey` 단일 상세 후보도 상위 회차 대조 · 가액조정 대표 행의 첫 행 자동 선택 제거.
- **P05 `structured-fields/conversion.ts`**: 열형 후보에서 병합 행·라벨-값 행 제외 · 문서 회차 미입증 회차표 행 배제(B03) · 적격 열형 후보 상충 시 conflict=null(폴백 차단).
- **P08 `structured-align.ts`**: `alignProspectusBondTerms`에 `bondTermsApplicable`(비전환·주식 신고서에서 전환 조건 재생성 금지, B11·P04·B12) · 가격×수량 **전체 교차 조합 제거** → 입증된 TermLink(같은 행 / 같은 절 유일 후보) + 산술은 보조 검증(B06) · 표지 금액 교체 시 FX 속성 해제(F09) · 주식 신고서의 과거 사채 회차·명칭 제거.
- **미구현**: P06(`structured-fields/recipients.ts` 2단계 전면 분리) · P07(`structured-assemble.ts` Decision 우선 소비·부활 금지) · P09(`structured-state/form/correction/tables/document-attribution/dart-client`) · P02의 "대상자 합계 경합과 대상자 삭제 분리"·"타 역할 표지 보강 후보 제거" · P05의 ACODE 우회 차단·가격/수량 독립 판정 전면 분리. 상세는 `02`·`04`.

## 4. 자기 채점 금지 원칙에 따른 보고

이 문서는 PASS 선언이 아니라 **재현 가능한 증거의 요약**이다. 독립 적대 검수는 위 `results/` 원시 JSON·`diffs/`·`tests/` 를 직접 실행/대조해 판정해야 한다. 미검출 변이 4종과 신규 FAIL 4건(V223-34·V223-46·V223-47·IND223-25) 및 회귀시험 3건(#102·#114·#115)을 숨기지 않는다.
