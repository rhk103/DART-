# 00 — D-03 v2.2.5 T1·T2·08A·09A·11~15 통합 검증 보고서 (읽기 전용)

- 작성: 2026-12-26 KST · 근거: D-03 v2.2.5 후속 독립 실행·업무계약 검수 승인(`#170966`, 방안 B)
- 성격: **읽기 전용 검증·증거 패키지**. 제품·시험·기대값·기준선 무수정. v2.2.6 구현 0. GitHub 쓰기·제출 0.
- 대상 지문: v2.2.5 dist `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` (재계산 일치) · 제품 저장소 HEAD `2d06f5234018261301610ca72474a69fda299223` (불변)
- 산출물: 이 보고서 + `01-test-originals-index.md` + `02-cohort31-and-conflicts9.md` + `03-thresholds-and-ext11-15.md` + `04-ext08a-09a-and-evaluator-meta.md` + `probe-results.json` + `SHA256SUMS.txt`

---

## 0. 한 줄 결과

| 영역 | 결과 |
|---|---|
| T1 기준선 | dist SHA256 재계산 일치(✓), `/workspace/dart` HEAD 불변(✓) |
| T1 모집단 | 제품115(.ts 3파일, 41+37+37)와 전체1264(`test/*.test.mjs`, 1206P/56F/2skip)는 **서로 다른 모집단**. `.ts` 3파일은 `package.json test` 글롭(`*.test.mjs`)·`tests/gate-files.txt`(176개)·CI(`test-gate.mjs`) 어디에도 없어 **CI 미실행**. `EXT-V221-03` 미발견은 이 배제의 직접 결과(#70이 든 파일이 .ts) |
| T1 §13.1 원본 | 요청 5종 전부 로컬 존재·SHA256·정의 줄 확보(`01`) |
| T1 EXT-V225-01 | 관측 후 확정 기대 명시 4건(C05·C06·AC12-3·Q1-FX-CLEAR) + 정책 대기 2건(AC01·AC16) + 사후 재판정 32건으로 전수 태그(`01` §4) |
| T2 31필드 | 정상 교정 2(20201014000275 상위 2필드) / **오귀속 29**(자기사채 취득·매도 하위 객체 전부, 11문서 원문에 해당 사건 0건) / 회귀 0 (`02`) |
| T2 기대 충돌 9 | 시험 기대 결함 6(46·47·#114·#115·E224-P02·#70) / 정책 미결 3(34·IND223-25·#102) / 제품 결함 0 / 증거 부족 0 (`02` §2) |
| 09A 변이 | 19/19 검출·원복·지문 유지. 기준선 전체 관측 재확인. **요약 JSON이 `recipientDetails[].shares`·`foreignAmount`를 누락**. 복합 assert 그대로(목표 단언별 자동 기록 없음) — 사후 분해표로 19종 전부 대상 단언 FAIL 확인(`04` §1) |
| 08A 불일치 | 19종 중 **중대 불일치 5(M1·M11·M13·M14·M15)** + 경미 2(M6·M12), 일치 12. 불일치는 `fixtures.mjs` 헤더 주석에만 있고 변이 연산·04 표는 정확(`04` §2) |
| 평가기 메타 | 메타 10/10 PASS. **평가기 입력 수준은 누락 vs null 보존(✓), 실제 관측기(`?? null`) 경계는 소실(✗)** — 빈 structured가 null-기대 8건 PASS. FAIL·INVALID 종료 코드 non-zero 전달 확인(단 `--no-gate` 항상 0)(`04` §3) |
| 05A (#70) | K4 표 경계 정상(PASS) · 발행가 역할도 정상(5,000을 발행가로 쓰지 않은 것이 맞음) → **기대값 결함** |
| 06A 임계 | v2.2.5 신규 3건(1.01·1.5·0.01 implied-shares) + 기존 25사이트 전체 표·도입 버전·경계 포함 조건·프로브 경계 확인. 임계의 업무 승인 수치 근거는 로컬 자료에 없음(정책 확인 필요) |
| 11A/EXT-11 | M7 기준선 recipientDetails 2행 중복(합 8B) 재현·확인. 복제 1~3회는 대상자 배열 중복 유지(3회는 정확히 3배라 미거부), 4회·정상2+오염1(>3배/<1%)은 **배열 전체 삭제**. `recipientAllocationConflict`는 **소비처 0(관측 불가)** |
| EXT-12·13 | 33/33 문서(미변경 22 포함)가 취득 객체에 상위 회차·명칭 전사. 게이트 닫힘에도 issueRound·bondName 유지. 적용성 게이트 없음 |
| EXT-14 | makeDecision은 적격 근거 없음·빈 traces·제외만·값 불일치·타 사건·경합 미해소에서도 resolved 유지(프로브 P2–P6·P8). 호출자 8곳 전부 conversion.ts. resolved+null만 강등 |
| EXT-15 | 상위 회차 일치 시 상세 명칭 자기입증 재현(RN02·RN04·RN07·RN08). **RN03는 입력 순서 의존**(과거 317-1 먼저면 과거명 채택). 원인: `issueRoundLabel`이 상세 회차를 상위로 접어 상세-상세 불일치 분기가 도달 불가 |

---

## 1. T1 — 기준선·시험 모집단·§13.1 원본

### 1.1 기준선 지문 (재계산)

| 항목 | 값 | 검증 |
|---|---|---|
| v2.2.5 `dist-v225.mjs` | `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` | 작업 전·후 `sha256sum` 동일, `results/dist-sha256.txt`와 일치 |
| 트리 빌드 산출물 `dist/dart-bot/dart-client.mjs` | `fdcbc73c…` | dist-v225.mjs와 동일 |
| v2.2.4 `dist-v224.mjs` | `7469136d3d00d0d50abc47a798199fda52b64b23addb216d2c96ced33a734f52` | 비교용, 일치 |
| `/workspace/dart` HEAD | `2d06f5234018261301610ca72474a69fda299223` | 작업 전·후 동일, 추적 변경 0 (미추적 `BLOCKED.md`, `reports/` 2건은 기존) |

### 1.2 product115 vs full-node-test(1,264건) 모집단 관계

| 항목 | 제품 회귀 115건 (`product115-v225.log`) | 전체 node 시험 1,264건 (`full-node-test-v225.log`) |
|---|---|---|
| 실행 명령(근거) | 동결 dist를 `../dist/dart-bot/dart-client.mjs`로 import하는 `.ts` 3파일을 `node --experimental-strip-types --test`로 직접 실행(로그 첫 줄 Type Stripping 경고, 스택 위치 `d03-v223-structural-correction.test.ts:343` 등) | `artifacts/api-server` cwd에서 `node --experimental-strip-types --test test/*.test.mjs`(로그의 시험 이름이 모두 `test/*.test.mjs`이고, package.json `test` 스크립트와 같은 글롭. DATABASE_URL 미설정 상태 — file-level 48건 `DATABASE_URL must be set`) |
| 대상 dist | 동일 동결 빌드 `fdcbc73c…` | 동일 |
| 테스트 파일 | `test/d03-v221-structural-correction.test.ts`(41) + `d03-v222-…ts`(37) + `d03-v223-…ts`(37) = **115** | `test/*.test.mjs` 전부(198개 파일). D03 v2(.mjs) 76건·D03 v2.1(.mjs) 90건 포함, **.ts 3파일 0건** |
| 등록 경로 | **등록 없음** — `package.json test` 글롭 밖, `tests/gate-files.txt`(176개)에 d03 항목 0, CI `test-gate.mjs` 목록 밖 | `pnpm test` 글롭. CI는 `test-gate.mjs`(gate-files.txt) + `test:golden`(dart-golden.test.mjs) + dart-admin tests |
| 결과 | 111 PASS / **4 FAIL** (#70·#102·#114·#115) | 1206 PASS / **56 FAIL** / 2 skip (fail = file-level 48 + nested 8, 고유 실패 위치 53파일) |
| 실패 집합 차집합 | 제품115 실패 4건은 .ts 시험 ID → 전체1264에 **없음**(교집합 0) | v2.2.4 대비 실패 집합 차집합 **0/0**(동일 56건) |
| `EXT-V221-03` 검색 | d03-v222 .ts L269·276·283·291·298(5시험) | **0건** (D03 v2.2.1/2.2.2/2.2.3 라벨 모두 0건) |

**EXT-V221-03 미발견 사유(정적 확정)**: `EXT-V221-03`은 `.ts` 파일 `d03-v222-structural-correction.test.ts`에만 있고, 전체1264 실행 글롭 `test/*.test.mjs`는 `.ts`를 포함하지 않는다. CI의 `test-gate.mjs`는 `tests/gate-files.txt`만 실행하며 그 목록에 d03 시험이 한 건도 없다. → **제품115는 어떤 기본 경로에서도 실행되지 않는다.** (CI 변경은 이 작업 승인 범위 밖, 미변경.)

**CI 포함 여부**: ✗ 미포함. (`.github/workflows/ci.yml`: `Test gate (green file list)` = `node artifacts/api-server/scripts/test-gate.mjs` → `tests/gate-files.txt` 176건, d03 0건.)

### 1.3 §13.1·13.2·13.3

`01-test-originals-index.md` 참조 — 파일 존재·SHA256·정의 줄·발췌. 요청 5종 전부 로컬 확보, 원본은 v2.2.2~v2.2.5 트리 간 해시 동일.

---

## 2. T2 — 코호트 11문서 31필드 · 기대 충돌 9

`02-cohort31-and-conflicts9.md` 참조. 요약:

- 11문서 전부 `증권신고서(채무증권)` 발행 공시이며 원문에 자기사채 취득·매도 사건이 **0건**(「자기사채」「만기전 취득」「취득 대상 사채」「매도 대상 사채」「처분 대상 사채」 0). 31필드 중 상위 2필드(20201014000275: null→`3회`, null→`제3회 사채`)만 원문과 맞는 **정상 교정**, 나머지 **29필드(취득 22·매도 7)는 오귀속**.
- 29필드의 v225 값은 상위 발행 회차·명칭의 **무조건 전사**(코드 경로 `readTreasuryBonds`·`gatedAcquisition/gatedSale`이 신원 2필드를 지우지 않음). v224의 14개 구체명칭도 자회사·관계사·과거 채권 명칭(오귀속).
- 기대 충돌 9: 시험 기대 결함 6 / 정책 미결 3(같은 회차 복수 적격 행을 ‘정정 후’로 볼지 ‘경합’으로 볼지). 제품 결함 0. 기존 기대 원본 불변.

---

## 3. 신규 추가 검증 (08A·09A·평가기 메타) — `04` 참조

1. **09A**: 19개 변이 전부 `detected=true`·원복·지문 유지. 동결 dist로 기준선 전체 관측 재확인(기록 요약과 불일치 0). 요약 JSON 누락 필드 `recipientDetails[].shares`(M6 1,000,000·M7 [2,000,000×2]·M11 1,000,000·M18 1,000,000)·`foreignAmount`(M1 2,000,000,000)를 실측으로 보완. 목표 단언별 분해표: 19종 모두 목표 단언 FAIL 확인(단 M10 `foreignAmount`·M11 `shares`는 변이본 값 UNRECORDED).
2. **08A**: 중대 불일치 5(M1·M11·M13·M14·M15) + 경미 2(M6·M12). 원본 주석만 낡았고 변이 연산·04 표·note는 정확. 정정 추적표 수록(원본 미수정).
3. **평가기 메타**: 기존 selftest 10/10 PASS. 평가기 입력 수준 누락 vs null은 보존(E1/E2), 그러나 **실제 관측기 `observe()`가 `?? null`로 접어 소실**(fake-missing과 fake-null observation 38케이스 바이트 동일; 빈 structured가 null-기대 8건 PASS). FAIL·INVALID·0케이스는 exit 1, 인자 누락 2, selftest 실패 1 — 전달 확인. `--no-gate`는 항상 0(게이트 오용 주의).

---

## 4. 기존 세부 검증 (05A·06A·11A·11~15) — `03` 참조

- **05A**: #70은 `issue===5,000` 단언 하나만 FAIL, K4 경계(`shares===2,000,000`)·인접 K4 4시험 PASS. 5,000은 `전환가액(원)` 열 값이고 확정 전환가는 10,000 → EXT-V224-14 계약대로 null. **기대 결함**.
- **06A**: v2.2.5 신규 `1.01`(파생 대상자 금액 상한, > 경계), `1.5`(명시 총액 채택 게이트, derived > 1.5× 명시일 때), `0.01`(재계산 주식수 ≥ 관측×0.01, ≥ 경계) + 기존 25사이트(표 거부 1%/3배, 상대오차 1% 등)를 도입 버전·줄·경계·근거와 함께 표로 정리. 경계 프로브로 경계 포함 규칙 확인(1.5 정확 1.5배 미채택, 1.01 정확 1.01배 보존, 1%·3배 정확 경계 미거부).
- **11A/EXT-11**: M7 기준선 recipients 2행 중복 재현. 복제 1~3회 행 중복 유지·3회(정확히 3배) 미거부, 4회·정상2+오염1(>3배·<1%) **전체 삭제**. 동일 투자자 별도 배정 2행 보존. `recipientAllocationConflict` 소비처 0.
- **EXT-12/13**: 33/33(미변경 22 포함) 취득 객체 상위 신원 전사, 매도 26/33 상위 동일(7건 bondResaleTerms), 33문서 중 취득 사건 필드 보유 4·매도 11. 대조군 20200924000435도 동일 구조.
- **EXT-14**: makeDecision은 resolved를 강제하지 않음(프로브 10케이스: P2–P6·P8 resolved 유지, P7만 undetermined). 호출자 8개 전부 `conversion.ts`. fundingDecision은 별도 평문 객체.
- **EXT-15**: RN01 보존·RN05 교정 유지·RN06만 정상. RN02·RN04·RN07·RN08 자기입증(첫 매치 채택), RN03/RN03R **입력 순서 의존**. 원인 `issueRoundLabel` 상위 접기로 상세-상세 차단 분기 도달 불가.

---

## 5. 감사 항목 ↔ 본 검증 증거 대응표

| 감사 항목 | 본 검증 결과 | 증거 위치 |
|---|---|---|
| EXT-V225-01 관측 후 기대 | 관측 후 확정 4 + 정책 대기 2 + 사후 재판정 32 태그 | `01` §4, `probe-results.json › observed_expectations` |
| EXT-V225-02 고정 ID | `price-evidence.ts:73` `current-event`/`current-security`, `structured-align.ts:306·446` 호출 고정, `structured-decisions.ts` `decisionContext` 기본값 — 프로브 P9 | `03` §5.3, `price-evidence.ts`, `structured-decisions.ts` |
| EXT-V225-03 가격 근거 계약 | `supportsIssuePrice`(price-evidence L91)·`supportsCoverUnitPrice`(L125)·align L306 `|| supportedByConversionTerms` — 범위 밖, 참조만 | 소스 줄 |
| EXT-V225-04 40자 폴백 | `price-evidence.ts:113` 0..40 정규식·L146 0..80 — 범위 밖, 미프로브 | 소스 줄 |
| EXT-V225-05/05A | K4 정상 · 발행가 역할 정상 · 기대 결함 | `03` §1 |
| EXT-V225-06/06A | 28사이트 표 + 경계 프로브. 임계 업무 근거 미확인 | `03` §2 |
| EXT-V225-07 31필드 | 정상 2 / 오귀속 29 | `02` §1 |
| EXT-V225-08/08A | 중대 5 + 경미 2 불일치(주석), 연산은 정확 | `04` §2 |
| EXT-V225-09/09A | 19/19, 요약 누락 필드 2종, 목표 단언별 분해 | `04` §1 |
| EXT-V225-10 모집단 | .ts 3파일 CI·글롭·게이트 모두 제외, EXT-V221-03 미발견 사유 확정 | `00` §1.2 |
| EXT-V225-11/11A | M7 중복·복제1~4·정상2+오염1·동일 투자자 | `03` §3 |
| EXT-V225-12 | 33/33 신원 전사·11문서 오귀속 | `02`·`03` §4 |
| EXT-V225-13 | 적용성 게이트 없음·대조군 22 포함 | `03` §4 |
| EXT-V225-14 | makeDecision 프로브 P1~P10, 호출자 8 | `03` §5 |
| EXT-V225-15 | RN01~RN08 + 상세 회차 접힘 원인 | `03` §6 |
| Codex B01~B08 | B01↔01, B02↔EXT-02, B03↔EXT-03(범위 밖), B04↔EXT-04(범위 밖), B05↔06A, B06↔07/31필드, B07↔09A(구조 미해결), B08↔05A | 위 표 |

---

## 6. 잔여 위험·미확인 (이 작업이 닫지 못한 것)

1. **변이 목표 단언 자동 기록 없음** — 사후 수동 분해만 가능. 자동 검출 게이트는 여전히 복합 boolean(Codex B07 미해결).
2. **관측기 누락/null 구분 소실** — `run-v225.mjs observe()`의 `?? null`. 수정은 v2.2.6/시험 수정 범위(미실행).
3. **임계값 업무 근거 미확인** — 1.01·1.5·0.01의 승인 수치 근거가 로컬 자료에 없음(정책 확인 필요).
4. **EXT-15 상세 회차 분기** — `issueRoundLabel` 접힘으로 상세-상세 차단 분기 도달 불가. 업무 계약(상세 회차 입증 요건) 판단 필요.
5. **하위 객체 신원 필드 존재 계약** — 업무 비적용 문서에서 treasuryBondAcquisition/Sale 객체를 내보내는 것 자체의 공개 스키마 정책 미결.
6. **EXT-V225-02·03·04** — 이 작업의 명시 범위(05A·06A·11A·11~15) 밖이라 프로브하지 않음(소스 줄만 확인).
7. **OBS-V225-01~04** — 차기 조사 후보로 보존, 확장 조사 0.
8. **M9C 원본 입력** — 재구성(원본 미보존). 동일성 미입증.
9. **v223eval-on-v225의 `IND222-41` 1건** — 관측(defer/obs) 유형으로 fail 집계에 포함되나 기존 기대 충돌 9 외 항목(이 작업 범위 밖, 미분석).
10. **원문 2문서 EUC-KR** — `20201014000275`·`20200924000435` zip 내 XML이 utf-8 선언이나 실제 내용은 EUC-KR 인코딩으로 읽혀야 했다(원문 근거 추출 시 euc-kr 디코딩). 동결 dist 파싱 결과(cohort jsonl)는 정상 산출돼 있음(스팟체크 일치).

---

## 7. 불변 확인 및 임시 폴더 삭제

- 읽기 전용 원칙 준수: `/workspace/dart`(HEAD 2d06f523…, 추적 변경 0), `downloads/dart-main-d03-v225-impl-20261226/`, v2.2.4·v2.2.3, 시험 원본, 기존 감사자료, GitHub 저장소 — **쓰기 0**.
- 프로브 실행: `/workspace/.tmp/d03_v813_probe/`에만 임시 스크립트 작성 → 동결 dist 읽기 전용 import → 완료 후 **임시 폴더 삭제**.
- 작업 종료 시 재확인: v2.2.5 dist SHA256 `fdcbc73c…` 유지, `/workspace/dart` HEAD `2d06f523…` 유지, `/workspace/.tmp/d03_v813_probe` 삭제됨(아래 "삭제 확인").
- 산출물 폴더: `/workspace/downloads/d03-v225-v813-t1-t2-evidence-20261226/` (신규).

### 삭제 확인 기록

- `rm -rf /workspace/.tmp/d03_v813_probe` 실행 → `test ! -e /workspace/.tmp/d03_v813_probe` 종료 0(`TEMP_DIR_ABSENT=yes`), `ls -d …` → `No such file or directory`. **임시 폴더 삭제 완료.**
- 삭제 직전까지 `probe-results.json`으로 프로브 원자료를 모두 옮겼다(원자료·해시·표 포함).
- 삭제 직후 재확인: dist-v225 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f`·트리 `dart-client.mjs` 동일(=`fdcbc73c…`), dist-v224 `7469136d3d00d0d50abc47a798199fda52b64b23addb216d2c96ced33a734f52`, `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223`, `git status --porcelain` = `?? BLOCKED.md` / `?? reports/` 뿐(추적 변경 0).

---

## 8. 산출물 및 지문

| 파일 | 내용 |
|---|---|
| `00-T1-T2-INTEGRATED-REPORT.md` | 이 통합 보고서 |
| `01-test-originals-index.md` | 기준 지문 · §13.1 시험 원본 인덱스/발췌 · 관측 후 확정 기대 식별표 |
| `02-cohort31-and-conflicts9.md` | 코호트 11문서 31필드 전수 대조표 · 기대 충돌 9 분류표 |
| `03-thresholds-and-ext11-15.md` | 05A(#70) · 06A 임계값 표/경계 · 11A/EXT-11 · EXT-12·13 · EXT-14 · EXT-15(RN01~08) |
| `04-ext08a-09a-and-evaluator-meta.md` | 09A 변이 목표 필드/단언 · 08A 정정 추적표 · 평가기 메타 10 + 누락/null + 종료 코드 |
| `probe-results.json` | 전 프로브 원자료(JSON) — 해시·모집단·30+ 임계 사이트·31필드·9충돌·38태그·프로브 출력 |
| `SHA256SUMS.txt` | 위 6개 파일 자기 제외 해시 목록 |
