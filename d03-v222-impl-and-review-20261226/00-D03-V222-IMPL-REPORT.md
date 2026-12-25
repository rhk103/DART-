# 00. D-03 v2.2.2 격리 보완 구현 보고 (K1~K5 · EXT-V221-01~16)

- 작성: 2026-12-26 (Asia/Seoul) · 착수 근거: 사용자 `#167232` 승인
- 기준: 외부 독립 기술감사 `v7.0` §16 **K1~K5** 승인안 + `v7.1` §15 **EXT-V221-07~16** 통합 기준
- 산출물 루트: `downloads/dart-main-d03-v222-impl-20261226/` (기존 폴더·원본 **무수정**)
- 기준 원본: `downloads/dart-main-d03-v221-impl-20261225/patched/` (v2.2.1 dist sha256 `822f2757d088bfb2b322983ce3d415e800912b337243c4cc97a93790c54c7621`)

## 1. 핵심 수치 (한눈에)

| 항목 | 값 |
|---|---|
| **v2.2.2 dist sha256** | `c9a3fc818f4e6b43385a239fa4831b810a7faba8412c4cecf91ad83ec0bd27c5` (`results/dist-sha256.txt`) |
| 빌드 | `tsc --noEmit` exit 0 · `node build.mjs` exit 0 (`logs/tsc.log` 0바이트, `logs/build.log`) |
| 변경 파일 | `src` **8파일 수정** · `test` **1파일 신규**(기존 시험 파일 무수정) — `changed-files.txt` · `diffs/v221-to-v222.diff`(1,023줄) · `diffs/v221-to-v222-test.diff`(358줄) |
| 독립 적대 38건 (원본 평가기·기대 무수정) | **38/38 PASS** (v2.2.1 35/38 — FAIL 이던 IND-02·IND-20·IND-36 해소, 기존 정상 35건 유지) |
| 강화 평가기 (`tests/v222-enhanced-eval/`) | v2.2.2 **exit 0** — legacy 공식 38/38 · legacy 강화 38/38 · 신규 반례 42/42 · 무효 0 · 관측 3건 분리 |
| 음성 대조 (같은 강화 평가기 → v2.2.1 dist) | **exit 1** — legacy 공식 35/38 · 강화 34/38 · 신규 19/42(FAIL 23) |
| 신규 제품 회귀시험 `d03-v222-structural-correction.test.ts` | **37/37 PASS** |
| v2.2.1 제품 회귀시험 41건 (무수정) | 41/41 PASS |
| 전체 `node --test test/*.test.mjs` | **1264 tests · 1206 pass · 56 fail · 2 skip** — 실패 이름 집합 v2.2.1 과 **차집합 0** (DB 부재 54 · V21-12 1 · 골든 스냅샷 8필드 1) |
| 재구성 적대 30건 | 30/30 PASS |
| harness-v41 | 116행 · evidenceValid true · v2.2.1 과 **행 단위 0차이** (기대 파일 sha256 `418df5a7…0a563` 불변) |
| 양성 대조군(8문서 10행 + 변형 11) | `realPass: true` · 변형 11/11 FAIL (v2.2.1 동일) |
| CE-14 대조 행렬(6종) | 6/6 · invarianceHolds true (v2.2.1 동일) |
| 골든 63건 | 기대값 시험 PASS · `dart-golden` PASS · 스냅샷 불일치 **동일 8필드**(재캡처 없음) |
| 33코호트 전체 `structured` | v2.2.1 → v2.2.2 **0필드 변화** (두 출력 JSONL SHA256 동일 `408fd34a…`) |
| 불변 원본 | v2.2.1 MANIFEST **495/495** · FINAL-MANIFEST-V221 **53/53** · v2.2 MANIFEST **27/27** SHA256 일치 (`results/immutability-check.json`) |
| 51필드 원문 분류 (`02`) | 입증된 오염 제거 **41** · 입증된 정상 복원 **7** · 의미 미확정 **3** · 정상정보 손실 **0** |

## 2. 구현 요지 (K1~K5)

### K1 — 통화·환율·금액 귀속 (`funding.ts` · `structured-align.ts`)
- 경계 정규식의 앵커 결함 전수 교정(번호 절·로마 숫자·`제N부/장/절`·괄호/【】·사건 표제 대안이 각각 줄 끝까지 책임).
- 부분 문자열 `section.includes(formatted)` 완전 제거 — **금액 후보의 실제 원문 위치·역할**로 결합 적격성 판정, 완전 숫자 토큰만 매칭.
- 명시 통화 선언 전수 스캔 → **금액 원문 위치가 속한 절 ∪ 문서 머리** 선언만 적격. 경합(≥2 통화) 시 외화 귀속 안 함.
- 환율은 선언과 같은 결합 절의 `기준환율(등)` 라벨 칸 완전 숫자만(표 `|` 칸·`<TE>` 인라인 모두). 경합·미확정 시 환산 금지.
- 원화 환산액+외화 원금 동시 기재 시 중복 환산 금지·외화 원금 보존. `alignFundingWithFundsItems` 가 외화 환산 조달금액을 되돌리지 않도록 보완.

### K2 — 철회 서식 정상 사유 보존 (`document-attribution.ts`)
- 철회 **서식**과 철회 **대상 금융사건** 분리 — `hostEventType` 을 철회 대상 표제(유상증자/전환사채 등)에서 파생. `unknown` 에서는 번호 절만으로 인용 종료 금지.
- 철회 고유 정형 번호 절(`3. 철회 사유` 등)을 호스트 절로 인정하고, 피인용 표제가 일반 발행결정 문서일 때 그 표제에서 인용 종료(R3 직접 경계).
- 피인용 표제가 **철회 문서**면 그 안의 동일 `3. 철회 사유`·번호 절은 피인용 내부 절로 보고 복귀 근거에서 제외(같은 표제 반복은 `seenNumberedLabels`·`citedNumberedLabels` 로 배제).
- `isWithdrawal`·`withdrawalReason`·`withdrawalTarget` 모두 같은 현재 사건 구역만 소비(전문 폴백 없음).

### K3 — 대상자 역할 적격성 (`structured-readers.ts`)
- 특정 문구 블랙리스트 없이 **역할 라벨 판정**(같은 표 머리글 칸·반복 머리글·수량/금액/사유/일자/관계/선정경위 등 어휘 + 괄호 단위)으로 데이터 행에서 머리글 라벨 배제.
- 그 **행만** 건너뛰어 혼합 표의 정상 대상자 보존. 단일 대상자 폴백·`subscribers` 폴백·자격 괄호 제거 뒤 이름에도 같은 적격성 적용. `defaultAmount` 유무 무관.

### K4 — 기존 구조 교정의 추가 표적 입증·반증 (`structured-readers.ts`·`structured-context.ts`·`capital-actions.ts`·`dart-client.ts`·`conversion.ts`)
- `lastConsistentBondRowTerms`: 물리적 `</TABLE>` 마다 상태 초기화 · 단순 셀 누락 행의 타 열 산술 대체 금지 · 실제 병합으로 밀린 행만·유일 일치 쌍만 채택.
- `detailedRoundKey`: 회차 토큰 한 단위 판독(`2026-1-1`→`1-1` 부분 매칭 차단) · 상세 후보 상충 시 최초 매치 자동 확정 금지(요약 회차와 상위 관계 맞는 후보 1개만).
- 합병보정 경험 임계값: 후보를 미리 버리지 않고 경합 판정 후 채택 단일 후보에만 가드 적용(90↔200 우회 차단).
- IND-24: 열형 역할 표(`전환가액(원)` 머리글) 가격 열 판독 추가 → `conv=10,000` 회복. `issuePrice=10,000` 은 기존 `alignIssuePriceWithFunding` 파생 계약(변경 없음 — `01` §4.4).

### K5 — 관측·부록·강화 평가기·회귀·증거
- 33코호트 전체 `structured` 경로 비교·지문 보존(v2.2.2 변화 0) · 51필드 원문 근거 분류(`02`) · 계수 단위 정정(`19건` → 51필드).
- 업무 계약 확인 기록(IND-19·IND-34·IND-09, 제품 변경 없음 — `01` §5.2).
- 문서 정정 부록 `04-ERRATA-V221-REPORTS.md` · 강화 평가기 `tests/v222-enhanced-eval/` · 신규 제품 시험 37건 · 전 항목 재실행.

항목별 입증/반증/수정/검증 상세: **`01-K1-K5-COVERAGE-AND-FINDINGS.md`**

## 3. 관측 변화 분류 (PASS/FAIL 외)

| 분류 | v2.2.2 신규 |
|---|---:|
| 신규 오확정 · 심각도 악화 · 정상 숫자 손실 · 정상 상태·사유 손실 · 형제 오염 · 미확정·경합 전이 | **각 0** (33코호트 0필드 · harness 116행 0차이 · 골든 동일 8필드) |
| 검증기 오류 | 0 (`validationOk: true`) |
| 환경 미실행 | 54 (로컬 PostgreSQL 부재 DB 부재 54건 — v2.2.1 과 동일 이름 집합, PASS 아님) |

- v2.2.2 코드 변경이 만든 관측 차이는 **합성 대조군에서만** 나타난다(신규 반례 42건 v2.2.1 19→v2.2.2 42; 제품 시험 37건; 기존 IND-02·20·36 해소).
- 상세 전이표: **`03-TRANSITION-TABLE-v22-v221-v222.md`**

## 4. v2.2.2 판단·잔여 (컨트롤러 확인 후보)

1. `detailedRoundKey` 상충 해소 규칙(요약 회차 관계 1개만 채택) · 열형 전환가 열 판독 범위(주식수 열 없어도 가격 열, 합병보정 표 제외) · `lastConsistentBondRowTerms` 폴백 조건(실제 병합·유일 쌍) — 설계 판단으로 확정·기록.
2. `withdrawalReason` 선두 구두점(`": "`)은 추출값에 유지(골든 해시 불변 목적), 정규화 비교는 강화 평가기에서 수행.
3. IND-19(명시 500억 vs 한도율 파생 300억 의미) · IND-34(명시 +10% vs 계산 −10%) · IND-09(정정 표식 없는 두 금액의 마지막 값 선택·순서 의존) — **제품 변경 없음**, 계약 확인 기록만.
4. 후속 과제(v2.2.2 범위 외·변경 없음): `treasuryBondAcquisition` 유령 객체(11문서 자기사채 취득 절 없음) · `20201014000275` 최상위 `issueRound 3회→null` 상충(공모 3회차 vs 합병 승계 4~6회차) — `02` §5.
5. 강화 평가기 `postMergerAdjustment` 는 null 이면 키가 생략되는 선택 필드로 예외 처리(그 외 구조화 필드는 키 존재 필수).

## 5. 산출물 목록

| 파일 | 내용 |
|---|---|
| `00-D03-V222-IMPL-REPORT.md` | 본 보고서 |
| `01-K1-K5-COVERAGE-AND-FINDINGS.md` | K1~K5 · REV221-M01/M02/m01/m02 · EXT-V221-01~16 전건 상태 |
| `02-COHORT-51FIELD-GROUND-TRUTH.md` | 18문서 51필드 로컬 원문 근거 분류(오염 제거 41·정상 복원 7·미확정 3) |
| `03-TRANSITION-TABLE-v22-v221-v222.md` | v2.2→v2.2.1→v2.2.2 전이표(코호트·harness·골든·반례·전체시험) |
| `04-ERRATA-V221-REPORTS.md` | v2.2.1 보고·시험 자산 표기·경로 불일치 정정(원본 무수정) |
| `changed-files.txt` | 변경·신규 파일 목록 |
| `diffs/v221-to-v222.diff`, `diffs/v221-to-v222-test.diff` | 소스·시험 diff |
| `patched/src`, `patched/test` | v2.2.2 소스(8파일 수정)·신규 제품 시험 1파일 |
| `tests/v222-enhanced-eval/` | 강화 평가기·신규 반례 42+관측 3·결과 사본·`README.md`·`commands.txt`·`SHA256SUMS.txt` |
| `logs/`, `results/` | 실행 로그 15개 · 결과 JSON/JSONL 12개 (dist sha256·코호트 full·강화 결과·음성 대조·harness·양성·CE-14·불변 확인) |
| `MANIFEST.md` | 이 폴더 전 파일 SHA256 + 불변 원본 해시 일치 증명 |

## 6. 재현 명령(요약)

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
# 격리 작업트리: /workspace/dart 사본 + node_modules 심링크 + patched/{src,test} 덮어쓰기
cd /workspace/.tmp/d03_v222_impl/dart/artifacts/api-server
npx tsc -p tsconfig.json --noEmit && node ./build.mjs        # dist sha256 c9a3fc81…
NODE_ENV=test node --experimental-strip-types --test test/*.test.mjs
NODE_ENV=test node --experimental-strip-types --test test/d03-v221-structural-correction.test.ts
NODE_ENV=test node --experimental-strip-types --test test/d03-v222-structural-correction.test.ts
node /workspace/downloads/dart-main-d03-v221-impl-20261225/tests/indrev-v221-adv/run-adv.mjs <dist> <out.json> v222
node /workspace/downloads/dart-main-d03-v221-impl-20261225/tests/adv30-reconstructed/run-adv30.mjs <dist> <out.json>
cd /workspace/downloads/dart-main-d03-v222-impl-20261226/tests/v222-enhanced-eval
node run-enhanced.mjs <dist> ../results/enhanced-eval-v222.json v222
```
자세한 명령·로그 매핑은 `tests/v222-enhanced-eval/commands.txt` 및 각 로그 머리 참조.

## 7. 불변 원본 일치 증명 (요약 — 상세 `results/immutability-check.json`)

| 대상 | 결과 |
|---|---|
| v2.2.1 `MANIFEST.md` (495행) | 495/495 SHA256·바이트 일치 · mismatch 0 · missing 0 (MANIFEST.md 자신 제외) |
| v2.2.1 `FINAL-MANIFEST-V221.md` (53행) | 53/53 일치 (독립 검수 추가 파일 포함) |
| v2.2 `MANIFEST.md` (27행) | 27/27 일치 |
| v2.1·v2·d03-impl·preflight-gate-v41·g1~g5 폴더 | 폴더 트리 지문 기록(무수정) — `results/immutability-check.json` `treeDigests` |
| harness-v41 `EXPECTATIONS.v41.json` | `418df5a7cc46641cb1fe9159739d33aae308080d822cf0806554ae2f6cf0a563` |
| 골든 기대 `expectations.json` / 스냅샷 `structured-snapshot.json` | `b7e1c4baf6c37b48bf70cb27f5645a0c0a2929fdc9a44adf219f3539eb1ac424` / `a297d7689e74c0e7ba76d4c6a8f914b6c651f4b072be247179a707fca34a0ba8` |
| `/workspace/dart` | HEAD `2d06f5234018261301610ca72474a69fda299223` (tracked 변경 0; 추적 안 된 `BLOCKED.md`·`reports/` 만 존재) |
| v2.2.1 독립 적대 38건 파일 | `tests/indrev-v221-adv/` 원본·평가기·결과 무수정(강화 평가기는 읽기 전용 참조) |
