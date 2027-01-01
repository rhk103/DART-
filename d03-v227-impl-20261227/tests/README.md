# D-03 v2.2.7 선동결 시험 패키지

## 1. 구성

| 파일 | 역할 |
|---|---|
| `frozen-spec.json` (sha256 `642ca691…199c`) | **1차 선동결** 시험 정의 45건 — 구현 전(ID·입력·기대·근거·판정 유형·필수 여부) 고정 |
| `frozen-spec-v2.json` (sha256 `21a22f64…8f6`) | **2차 선동결** — 하네스 결함 3건만 고친 정의(아래 §3). 기대는 1차와 동일 |
| `make-spec.mjs` / `make-spec-v2.mjs` | 위 정의를 만든 생성기(1회 실행용 기록) |
| `run-frozen-v227.mjs` | 정의를 읽어 관측·비교하는 실행기 — 기대를 바꾸지 않는다 |
| `results-frozen-spec-v226-probe.json` | 1차 정의 · 수정 전(v2.2.6) 실행 — PASS 9 / FAIL 35 / API_UNAVAILABLE 1 |
| `results-frozen-spec-v227-probe.json` | 1차 정의 · 수정 후(v2.2.7) 실행 — PASS 43 / FAIL 2 (AL-03·AL-05 = 하네스 결함, §3) |
| `results-frozen-spec-v2-v226-probe.json` | 2차 정의 · 수정 전(v2.2.6) — PASS 10(통제군) / FAIL 34(위험 재현) / API_UNAVAILABLE 1 |
| `results-frozen-spec-v2-v227-probe.json` | 2차 정의 · 수정 후(v2.2.7) — **PASS 45 / FAIL 0** |
| `bundles/probe-v226.mjs` | v2.2.6 소스에서 빌드한 기준선 프로브(같은 API). sha256 `8ef919bc…e7c4` |
| `bundles/probe-v227.mjs` | v2.2.7 프로브. sha256 `bc02e862…1516` (= `dist-v227-internal.mjs`) |
| `bundles/probe-entry-v226.ts` / `probe-entry-v227.ts` | 각 번들의 esbuild 진입점(내보내기 목록 기록) |
| `bundles/downstream-v227.mjs` · `bundles/service-v227.mjs` | 하류 추적용 번들(파서+정책/가드/요약/발송 청크, 저장 계층 service.mjs) |
| `downstream-trace-v227.mjs` · `downstream-trace-result.json` | V227-G 하류 영향 추적 실행기와 결과 |
| `golden-diff-v227.mjs` · `golden63-diff-v226-v227.json` | T3 관측 모듈 기반 골든 63건 전체 경로 diff(changeKind 명시 변환·JSON 경로 키) |

## 2. 재현 명령

```sh
export PATH=/workspace/.tools/node22/bin:$PATH
cd /workspace/downloads/d03-v227-impl-20261227

# 선동결 시험 — 수정 전(v2.2.6 기준선) / 수정 후(v2.2.7)
node tests/run-frozen-v227.mjs tests/bundles/probe-v226.mjs tests/frozen-spec-v2.json /tmp/pre.json pre
node tests/run-frozen-v227.mjs tests/bundles/probe-v227.mjs tests/frozen-spec-v2.json /tmp/post.json post

# 하류 추적 (격리 — DB 쓰기·발송 없음)
DATABASE_URL="postgres://golden:golden@127.0.0.1:5432/golden" \
  node tests/downstream-trace-v227.mjs tests/bundles/downstream-v227.mjs tests/bundles/service-v227.mjs /tmp/downstream.json
```

프로브 번들 빌드(기록용, 격리 트리에서):
```sh
esbuild probe-entry.ts --bundle --format=esm --platform=node --outfile=dist-internal.mjs
# v2.2.6 기준선: v226 격리 트리(소스 + probe-entry-v226.ts)로 같은 명령
```

## 3. 1차 → 2차 선동결 변경(하네스 결함 3건만, 기대 내용은 동일)

| ID | 1차 정의의 문제 | 2차 정의 |
|---|---|---|
| AL-03 | 리더(`extractTargetRecipients`) 출력을 관측했는데, 복제표 1벌 정규화는 판정기(`resolveTargetAllocation`)가 한다 — 관측 계층이 틀렸다 | `pipelineVariants`(파싱→조정→판정 후 최종 `recipientDetails`) 관측으로 변경. 기대(79·80·81자 어디서나 최종 2행·금액 동일)는 그대로 |
| AL-05 | `keptIndexes: [0,1]` 로 적었는데 표를 맞바꾼 변형에서는 입력 행 순서가 바뀌어 `[1,0]` 이 맞다 | 인덱스 순서 대신 **불변식**(`dispositions`·`reconciliation` 동일)만 비교 |
| AMT-10 | 하네스의 `pipelineDoc` 관측 객체에 `amount` 키가 없어 기대(`amount: 500000000`)와 비교가 null 로 실패 | 관측기에 `amount`(첫 행 금액) 추가. 구현은 처음부터 500000000 을 냈다 |

두 정의 모두 원본을 보존한다. 사후에 기대값을 구현에 맞춰 바꾼 것은 없다.
