# D-03 격리 시험 기반 (isolated-harness)

- 작성: 2026-12-25 (KST) · 승인 `#166251`(외부 감사 v5.4 §10) + `#166279` + `#166300`(v5.8) 반영
- 성격: **v2.1 불변 판본 전용, 제품 코드·기존 시험과 완전히 분리된 신규 격리 시험 자산**. 제품 코드 수정 0건.
- 대상 dist: `/workspace/.tmp/d03_v21_iso/dart/artifacts/api-server/dist/dart-bot/dart-client.mjs`
  sha256 `f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904` (불변)
- 산출 문서: 상위 폴더 `../03-TARGETED-INVESTIGATION-AND-HARNESS.md`

## 1. 빠른 실행

```bash
export PATH=/workspace/.tools/node22/bin:$PATH
cd downloads/dart-main-d03-g1-g5-addendum-v3-20261225/isolated-harness

# 1) 단계 추적용 계측 사본(임시 .tmp 에만 생성 — 원본 불변)
node probes/instrument-v21-dist.mjs

# 2) 격리 하네스 실행 (기대 컴파일 + 관측 + 판정)
node --max-old-space-size=6144 run-harness.mjs

# 3) 3축 분리 집계 (28건 — 정확성 자동 / 안전성 수동 분리)
node expectations/build-safety-review.mjs     # v2.1 관측 지문으로 수동 심사표 고정
node aggregate-28.mjs

# 4) 검증기 자체 실패 검출 시험 (가짜 오염 결과 24종)
node meta-tests/checker-self-test.mjs

# 5) 표적 조사 probe (읽기 전용)
node probes/v2-02-ce13-purpose-variants.mjs
node probes/v2-06-positive-controls-audit.mjs
node probes/v2-07-sibling-audit.mjs
node probes/v2-e02-ce14-contrast-matrix.mjs
node probes/v2-evidence-consistency.mjs
node --max-old-space-size=6144 probes/v2-03-call-option-trace.mjs
node --max-old-space-size=6144 probes/v2-e01-currency-trace.mjs
node --max-old-space-size=6144 probes/x06-extra-probes.mjs
node probes/verify-immutability.mjs
```

실행 로그는 `results/logs/` 에, 결과 JSON 은 `results/` 에 저장되어 있다.

## 2. 구성

```
isolated-harness/
├─ README.md                     이 파일
├─ SHA256SUMS.txt                이 폴더 전체 파일 sha256
├─ run-harness.mjs               실행기 (기대 컴파일 + 관측 + 판정 + 결과 저장)
├─ aggregate-28.mjs              3축 분리 집계 실행기 (28건)
├─ lib/
│  ├─ observe.mjs                관측기: parseReportDocumentHtml(단일 파싱) + analyzeDocumentSemantics(별도 진단)
│  │                              → contractMeta ↔ resolution 일치 점검을 관측 객체에 포함
│  ├─ invariants.mjs             형제 필드·복합 객체 불변식 검사기 (수동 기준)
│  ├─ check.mjs                  3상태 기대 대조기 (approved_contract / conditional / undetermined)
│  ├─ aggregate.mjs              3축 분리 집계기 + 수동 안전성 심사 무결성 검사
│  └─ evidence.mjs               잘림 없는 줄 증거 수집기 (X07 보완)
├─ expectations/
│  ├─ expectation-schema.json    3상태 기대 JSON Schema (draft 2020-12)
│  ├─ build-expectations.mjs     기대 빌더 (34·28·CE-01~15·CE-V2-01~14·X06·manual)
│  ├─ EXPECTATIONS.json          컴파일된 기대 116건 (스키마 점검 0오류)
│  ├─ build-safety-review.mjs    28건 수동 안전성 심사표 생성기
│  └─ safety-manual-review-28.json  수동 고정 분류 + 관측 지문·입력 해시·기대 버전
├─ inputs/
│  ├─ sources.mjs                기존 불변 입력 연결(+입력 파일 sha256)
│  ├─ helpers.mjs                HTML 도우미
│  ├─ ce-01-15-inputs.mjs        CE-01~CE-15 + CE-13-HOSTGENUINE 입력 구체화
│  ├─ cev2-01-14-inputs.mjs      CE-V2-01~CE-V2-14 합성 입력 구체화
│  ├─ x06-regression-inputs.mjs  X06 실문서 3건 로더 + 합성 회귀 반례 3종
│  └─ manual-reference-cases.mjs 수동 기준 사례 (토큰 9 + 산술 8)
├─ meta-tests/checker-self-test.mjs  가짜 오염 결과로 검증기 실패 검출 (24/24)
├─ probes/                       표적 조사 스크립트 (전부 읽기 전용)
└─ results/                      결과 JSON · 로그 · 불변성 확인
```

## 3. 기대 3상태

| 상태 | 의미 | 판정 표기 | PASS 로 세는가 |
|---|---|---|---|
| `approved_contract` | 승인된 계약 기준(#165728 m-5 승인 기대 + 강화 단언 + 부적격 숫자 차단) | `PASS` / `FAIL` | 예(승인 기준만) |
| `conditional` | 설계 v2 신규 계약 기대(승인 대기 — 정상값 변경·손실 승인 항목 포함) | `CONDITIONAL_PASS` / `CONDITIONAL_FAIL` | **아니오** |
| `undetermined` | 미확정(설계 모순·규칙 미정) | `UNDETERMINED` | **아니오 — 관측이 같아도 절대 PASS 처리 안 함** |

- `manual-reference`(토큰 9·산술 8)는 제품 노출 API 가 없어 `REFERENCE_ONLY` 로만 기록한다.

## 4. 독립성 규약

- 기대값은 제품 정규식·산식 복사가 아니라 **손 리터럴·수동 기준**이다. `lib/observe.mjs` 는 관측만 하고 기대 계산에는 어떤 정규식·산식도 쓰지 않는다.
- `lib/invariants.mjs` 의 판정은 자료형·형태·업무 불변식만 수동으로 적었다.
- 기존 34건·28건 입력은 기존 v2.1 시험 파일을 **읽기 전용 import** 로 연결한다(원본 1바이트 수정 없음). 입력 sha256 은 기대 레코드와 실행 결과에 함께 기록된다.

## 5. 단일 파싱 ↔ 별도 진단 일치 검증

`observeDocument(lib, doc)` 는 `parseReportDocumentHtml(doc, rceptNo)` 1회와 `analyzeDocumentSemantics(doc)` 1회를 호출하고,
`contractMeta.fields.disclosedDiscountRate`(state/value/derived/applicability/evidence 길이·종류/reasons) 와
`sem.resolution`·`attribution.applicability`·`structured.disclosedDiscountRate` 의 일치를 `metaVsResolution` 으로 기록한다.
`meta_resolution_agree` 불변식이 이를 검사한다. 2026-12-25 v2.1 실행: 검사 99행, 불일치 0행, 같은 입력 2회 파싱 동일 `true`.

## 6. 결과 요약 (v2.1 불변 판본 · 2026-12-25)

| suite | total | PASS | FAIL | CONDITIONAL_PASS | CONDITIONAL_FAIL | UNDETERMINED | REFERENCE_ONLY |
|---|---:|---:|---:|---:|---:|---:|---:|
| adv34 | 34 | 34 | 0 | 0 | 0 | 0 | 0 |
| indrev28 | 28 | 12 | 16 | 0 | 0 | 0 | 0 |
| design-v2-conditional | 3 | 0 | 0 | 0 | 3 | 0 | 0 |
| ce01-15 | 15 | 4 | 0 | 1 | 9 | 1 | 0 |
| cev2-01-14 | 13 | 0 | 0 | 6 | 5 | 2 | 0 |
| x06-regression | 6 | 1 | 5 | 0 | 0 | 0 | 0 |
| manual-reference | 17 | 0 | 0 | 0 | 0 | 0 | 17 |

- 실패·조건부 실패는 **기대값 완화 없이** 결함 검출 성과로 분리 기록한다(`results/v21-harness-run.json` 행별 `failures`·`invariantFailures`).
- 28건 3축 분리 집계(`results/aggregation-28.json`): 정확성 PASS 12 / FAIL 16 · 안전성 오확정 12 · 정상 확정 숫자 손실 1(IR-17) · **정상 업무 상태 손실 1(IR-10)** · 형제 필드 오염 1(IR-23, flags 4) · 안전 차단 2 · 정상 11 · 무결성 ok.
- meta-tests: **24/24** (IR-28 가짜 funding 4종 전부 FAIL·정본만 PASS, 형제·callOption·IR-10·계약메타·통화·E03·E04·E05·E06 가짜 전부 FAIL, undetermined 절대 PASS 아님, 지문 변경 시 수동 분류 재사용 금지).

## 7. 미확보·한계

- CE-04 입력은 설계 문서의 X01-E 입력 요지를 자체 구체화한 합성 입력이다(관측 rec 4·라벨 포함 — 설계 문서의 v2.1 실측 rec 0·rejected true 와 입력 배치가 달라 관측이 다르다).
- CE-V2-04(규칙 우선순위 미정)·CE-V2-08(02↔03 모순)·CE-09 는 기대 미확정(`UNDETERMINED`)이다.
- `manual-reference` 토큰 기대는 v2.1 에 공개 API 가 없어 제품 실행 대상이 아니다.
- v2.2 이후에는 이 하네스의 기대를 제품에 적용하되 기대값 완화는 금지한다.
