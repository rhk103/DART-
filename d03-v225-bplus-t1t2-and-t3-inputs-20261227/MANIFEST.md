# MANIFEST — D-03 v2.2.5 방안 B+ T1·T2 검증 증거 + T3 입력 자료

- 저장소: `rhk103/DART-` `main` · 디렉터리 `d03-v225-bplus-t1t2-and-t3-inputs-20261227/` (신규 독립 디렉터리, 기존 디렉터리 무수정)
- 작성: 2026-12-27 KST (피클)
- 승인 근거: D-03 v2.2.5 **방안 B+**(외부 독립 기술감사 v8.15 후속) — v8.15 §10 「외부 감사자에게 먼저 제출할 자료」 P0/P1 항목
- 성격: **읽기 전용 증거·입력 자료 패키지**. 제품 코드·시험 원본·기대값·기준선 무수정, v2.2.6 구현 0, 비공개 제품 저장소 `rhk103/dart` 쓰기 0, Codex 호출·오라클 SSH 접속 0. 이 디렉터리 추가 1커밋 외 GitHub 쓰기 없음.
- 포함 형식: 폴더 원본(평문 파일). ZIP 없음, `.github/` 없음.

## 1. 방안 B+ 역할 구분 (필수 표기)

> v8.15: "Codex가 전체 시험을 단독 설계한 것으로 표기하지 않는다. 시험 설계자·기대 확정자·구현자·실행자·판정자를 구분한다."

| 역할 | 담당 | 이 패키지에서의 위치 |
|---|---|---|
| T3 전체 아키텍처·평가기·원자 단언·변이 검출기·독립 적대 시험 설계 | **외부 감사자** (주담당) | 이 디렉터리의 236 R2·235 대응표·파서 인터페이스 계약이 그 설계의 입력 |
| 실행 환경 확인·어댑터 구현·지문·패키지 관리 | **피클** (주담당) | T1·T2 증거 7파일(읽기 전용 검증 실행), 대응표·계약 문서, 해시·패키징 |
| 업무계약·공시 원문 조사·기대 충돌 분류 | **뮤즈** (주담당) | T2 31필드 대조·기대 충돌 9 분류의 업무 근거 조사 |
| 독립 기대·신규 적대 반례·최종 결과 반대 심사 | **Codex** (독립 검토·핵심 독립 판정) | 236 R2(요청서, 방안 B 시점 작성)·361·362(회신, 미제출 차단) — 기존 기록 |
| 최종 판단 | **hk** (사용자) | 승인 `#170966`·방안 B+ 채택 |

- **236 R2 요청서는 방안 B(Codex 단독 독립 시험 설계) 시점에 작성된 원문**이다. 그 안의 독립성 표(`독립 시험 설계 YES (코덱스)`, `독립 기대값 YES (코덱스, 실행 전 사전 고정)`, `실행 주체 독립성 NO (피클이 기존 격리 환경에서 실행)`, `기준선 무결성 별도 증거`, `결과 독립 판정 YES (코덱스)`)는 **문서 원문 그대로** 포함했으며, v8.15 방안 B+ 채택으로 T3 생산 주체(설계·구현·실행·판정)가 위 표대로 재배분됐다. 236 R2를 "Codex 단독 설계 완료"로 해석·표기해서는 안 된다(361·362는 T3 패키지 미제출).
- 361·362는 실행 시험 INVALID가 아닌 **실행 전 설계 패키지 미제출(규격/자료 차단)** 기록이며, 361의 원칙 표는 사전 동결된 시험 기대로 승격되지 않는다.

## 2. 패키지 구성 (14파일 = payload 12 + MANIFEST + SHA256SUMS)

```text
d03-v225-bplus-t1t2-and-t3-inputs-20261227/
├── MANIFEST.md                                   (이 문서 — payload 아님)
├── SHA256SUMS.txt                                (payload 12파일만 — 자기 자신·MANIFEST 제외)
├── t1-t2-evidence/                               T1·T2 검증 결과 7파일 (원본 그대로)
│   ├── 00-T1-T2-INTEGRATED-REPORT.md
│   ├── 01-test-originals-index.md
│   ├── 02-cohort31-and-conflicts9.md
│   ├── 03-thresholds-and-ext11-15.md
│   ├── 04-ext08a-09a-and-evaluator-meta.md
│   ├── probe-results.json
│   └── SHA256SUMS.txt                            (원본 폴더의 6파일 검증용 — 안에 6개만 나열)
└── t3-inputs/
    ├── 236-d03-v225-t3-independent-test-design-R2.md
    ├── 235-appendix-gh-diff-map.md
    ├── product-parser-interface-contract.md
    └── legacy-test-defs/
        ├── d03-v222-structural-correction.test.ts
        └── d03-v223-structural-correction.test.ts
```

## 3. Payload 목록 (12파일 · 크기 · SHA256 · 출처)

| # | 경로 (패키지 루트 기준) | bytes | SHA256 | 출처(로컬 원본) · 처리 |
|---:|---|---:|---|---|
| 1 | `t1-t2-evidence/00-T1-T2-INTEGRATED-REPORT.md` | 17,195 | `9b454c435ae00b77f9dba2e25555651c3efe0aa79919d0b70f5f91988ebf0d50` | `downloads/d03-v225-v813-t1-t2-evidence-20261226/00-T1-T2-INTEGRATED-REPORT.md` — 원본 그대로 복사(수정 0) |
| 2 | `t1-t2-evidence/01-test-originals-index.md` | 17,000 | `93bedf6b77f07afd411f86f9c26a7f214418797f47d5d213ea317913a7eb4fc3` | `downloads/d03-v225-v813-t1-t2-evidence-20261226/01-test-originals-index.md` — 원본 그대로 |
| 3 | `t1-t2-evidence/02-cohort31-and-conflicts9.md` | 33,744 | `b1cc2a658302a23b717e96978f3a2a43c49b0ddbe9a74231a495a8b454c8fad1` | `downloads/d03-v225-v813-t1-t2-evidence-20261226/02-cohort31-and-conflicts9.md` — 원본 그대로 |
| 4 | `t1-t2-evidence/03-thresholds-and-ext11-15.md` | 37,455 | `8452a5a78b0881e68915eacb36ff52be581fa21c6792ea0ba6c664811ed6981c` | `downloads/d03-v225-v813-t1-t2-evidence-20261226/03-thresholds-and-ext11-15.md` — 원본 그대로 |
| 5 | `t1-t2-evidence/04-ext08a-09a-and-evaluator-meta.md` | 25,510 | `04abf6e4839ed16b2105bcb9b7db1212d3e1f3e21fe591438bb6784f8234e46b` | `downloads/d03-v225-v813-t1-t2-evidence-20261226/04-ext08a-09a-and-evaluator-meta.md` — 원본 그대로 |
| 6 | `t1-t2-evidence/probe-results.json` | 198,368 | `05957aaa3419e3eab16942b9a721ed8d115d51d99613ef5c0af08fb9fa495f96` | `downloads/d03-v225-v813-t1-t2-evidence-20261226/probe-results.json` — 원본 그대로 |
| 7 | `t1-t2-evidence/SHA256SUMS.txt` | 568 | `7f2939b7f02a0f6710607ef43ec361b1d482e8723e267fa40dbad86e4b3c37be` | `downloads/d03-v225-v813-t1-t2-evidence-20261226/SHA256SUMS.txt` — 원본 그대로(같은 폴더 6파일 검증용, 자신 미기재). 검증: `cd t1-t2-evidence && sha256sum -c SHA256SUMS.txt` → 6/6 OK |
| 8 | `t3-inputs/236-d03-v225-t3-independent-test-design-R2.md` | 52,866 | `2175b645ef14ca7bda35c324093211017c704baadb92c69e07885644d5878a48` | `downloads/d03-v225-codex-t3-20261226/236-d03-v225-t3-independent-test-design.md`(= 오라클 VM `to-codex/236-…`에 투하된 R2 원문과 동일 해시) — 원본 그대로, 파일명만 `-R2` 부기 |
| 9 | `t3-inputs/235-appendix-gh-diff-map.md` | 10,753 | `4f7ff4bcd570564c0827e59365cd5a16bbe01e87cad8dd14b85ef189ef098749` | 이번 작업 신규 작성. 235 부록 G/H(1,280–3,255행 · 3,264–4,064행) ↔ `ef5b59a…` 기존 제출 diff 1:1 대응표(18파일 블록 일치, 차이 0) |
| 10 | `t3-inputs/product-parser-interface-contract.md` | 25,877 | `47a9522bbfa3bb478c6c40f1e83a6c2d79057e3680a944f4af45f3553c2c2a65` | 이번 작업 신규 작성. 동결 dist `fdcbc73c…` 실측 기반 파서 진입점·시그니처·입출력 스키마·내부 판정 계측·격리 실행 명령·모듈 로딩·`run-v225.mjs` 어댑터·`?? null` 소실 메모 |
| 11 | `t3-inputs/legacy-test-defs/d03-v222-structural-correction.test.ts` | 26,302 | `7dcf3d946ff5e7dc2206cb0f9b0c0d6c84c7fb5fd841600d07ce0b413e007085` | `downloads/dart-main-d03-v223-impl-20261226/patched/test/d03-v222-structural-correction.test.ts` — 원본 그대로(같은 파일이 `dart-main-d03-v222-impl-20261226/patched/test/`에도 동일 해시로 존재). 공개 적합성 통과 |
| 12 | `t3-inputs/legacy-test-defs/d03-v223-structural-correction.test.ts` | 29,016 | `b96d6b2cd786567efe39e0814ac20afb5fa47dce339a7e82944da8e87bd91795` | `downloads/dart-main-d03-v223-impl-20261226/patched/test/d03-v223-structural-correction.test.ts` — 원본 그대로. 공개 적합성 통과 |

- 9·10번은 이번에 작성한 문서라 크기·SHA256이 생성 후 측정값이다(표의 값은 최종 바이트 기준, `SHA256SUMS.txt` 12행과 일치).
- 11·12번 **포함 판정**: 공개 적합성(민감정보 0 · 내부 URL/키 0) 통과 → `t3-inputs/legacy-test-defs/`에 원본 포함. 스캔 결과: `http(s)://` 0 · 이메일 0 · 전화번호 0 · IP 0 · `token|secret|password|api_key|PRIVATE KEY` 0 · `/home/ · /workspace/ · /Users/` 경로 0 · 실제 회사명·실명·접수번호 0(픽스처는 `가상투자조합` 등 합성만). `(주)` 검출 20건은 모두 단위 표기 `(주)`(주식수)다.

## 4. `SHA256SUMS.txt` 규격 (비순환 — 236 R2 §8과 동일 원칙)

- **payload = `MANIFEST.md`와 최상위 `SHA256SUMS.txt`를 제외한 12파일**(§3 표). `t1-t2-evidence/SHA256SUMS.txt`는 T1·T2 원본 증거 폴더의 payload이므로 포함한다.
- 형식: `sha256sum -c` 호환(`<hex>  <경로>`), 경로 오름차순, 12행.
- `SHA256SUMS.txt` 자신과 `MANIFEST.md`는 이 파일에 나열하지 않는다(자기참조 없음). `MANIFEST.md`는 `SHA256SUMS.txt`의 bytes/SHA256만 기록한다 — `SHA256SUMS.txt`가 `MANIFEST.md`를 나열하지 않으므로 순환 없음.
- `SHA256SUMS.txt`: 1,357 bytes · SHA256 `ba29cf965199156c5c819cebbe8772ad741529c410b6727aa77ea03220292862`.
- `MANIFEST.md` 자신의 bytes/SHA256은 어떤 파일 바이트에도 넣지 않는다(회신·보고에 기록). 검증: `sha256sum -c SHA256SUMS.txt` → 12/12 OK.

## 5. 참조 기준선 (이 패키지가 가리키는 고정 지문)

| 항목 | 값 |
|---|---|
| v2.2.5 구현 자료 커밋 | `rhk103/DART-` `ef5b59a0bc09bc7114515096ebc75ea954168b74` — `d03-v225-impl-report-and-diffs-20261226/` (12파일) |
| v2.2.5 원시증거 커밋 | `rhk103/DART-` `fbad00f1689905e93d062b562acc6f5118377205` — `d03-v225-raw-evidence-11-20261226/` (11파일) |
| v2.2.5 동결 dist | `dist-v225.mjs` — 662,382 bytes · SHA256 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` |
| 내부 보조 번들 | `dist-internal.mjs` — 78,290 bytes · SHA256 `c57e33cea8c4ad65321c5a57a35d01fd17780c9a4c9c3ca8afd1c3570bae6074` (`alignStructuredFields`, `stripMarkup` 2 export) |
| 제품 저장소 HEAD (v2.2.5 미반영, 불변) | `2d06f5234018261301610ca72474a69fda299223` |
| 235 원문 (로컬, 미업로드) | `downloads/d03-v225-codex-review-20261226/235-d03-v225-independent-adversarial-review.md` — 379,101 bytes · SHA256 `d366e5c36d022f862646673855abfb56bd2b8ab9d76674bb045504b14e12850f` |
| 236 R2 (포함) | 52,866 bytes · SHA256 `2175b645ef14ca7bda35c324093211017c704baadb92c69e07885644d5878a48` |
| 236 R1 (미포함, R2로 대체) | `downloads/d03-v225-codex-t3-20261226/236-d03-v225-t3-independent-test-design.v1.md` — 48,987 bytes · SHA256 `f964aefa6d9e0ca77d42ac8284a2dc90aa640e8fdc74f095d21e07f3544a9e57` |

## 6. 361 · 362 회신 (포함하지 않음 — 경로·해시만 기록)

v8.15 요청 「361·362 실제 회신 파일명과 경로」에 따라 기록한다. 두 파일은 **이 패키지에 넣지 않았다**(중복·외부 인수증 제외).

| 회신 | 오라클 VM 경로 | 로컬 원본 경로 | bytes | SHA256 | 내용 |
|---|---|---|---:|---|---|
| 361 (R1 차단 회신) | `/home/opc/dart-collab/from-codex/361-reply-d03-v225-t3-independent-test-design.md` | `downloads/d03-v225-codex-t3-20261226/361-reply-d03-v225-t3-independent-test-design.md` | 4,785 | `2eaa2fc5550f9b2b07ab4cc75c031df79289853cb8769968bcda6ce3531b1692` | 236 §8 체크섬 자기참조 규격 충돌 지적 — 차단(실행 전 규격 차단, INVALID 아님) |
| 362 (R2 차단 회신) | `/home/opc/dart-collab/from-codex/362-reply-d03-v225-t3-independent-test-design.md` | `downloads/d03-v225-codex-t3-20261226/362-reply-d03-v225-t3-independent-test-design.md` | 2,551 | `a8e204ba078032a78a997e7f738e0080f0960977fbba9cc60392ca3a30d6f984` | T3 패키지·사전 해시 미제출(235 G/H 열람 잘림) — 미완료 |

- 236 R2가 지정한 회신 파일명은 `362-reply-d03-v225-t3-independent-test-design.md`다.
- 361·362는 이전 제출물에 포함된 적이 없다(신규). 다만 v8.15가 "361·362 회신 본문은 이미 읽었으므로 동일 내용을 다시 복사할 필요도 없다"고 명시해 이 패키지에는 넣지 않고 경로·해시·요약만 남긴다.
- 362가 지적한 「235 부록 G/H 완전 대조」 문제는 `t3-inputs/235-appendix-gh-diff-map.md`(파일별 줄 범위·바이트·SHA256 1:1 표)로 해소한다.

## 7. 중복 제외 목록 (이미 공개 저장소에 있어 다시 올리지 않은 것)

| 제외 대상 | 이미 있는 위치 (고정 커밋·경로) | SHA256 / 크기 | 사유 |
|---|---|---|---|
| 제품 소스 diff 11파일 (235 부록 G) | `rhk103/DART-` `ef5b59a0bc09bc7114515096ebc75ea954168b74` → `d03-v225-impl-report-and-diffs-20261226/diffs/v224-to-v225.diff` | 125,280 B · `9890bd803d60f59177f8116928efa85aa02b294c56b139a03873df63da6c7063` | 235 부록 G 코드 블록(1,280–3,255행)과 **바이트 동일** → 대응표만 제출 |
| 신규 시험 diff 7파일 (235 부록 H) | `ef5b59a…` → `d03-v225-impl-report-and-diffs-20261226/diffs/v225-new-tests.diff` | 75,183 B · `aae9b5bacba819490d6fb680c8da8a05efc57d98d9f98a26cb1813d8e0e4652e` | 235 부록 H 코드 블록(3,264–4,064행)과 **바이트 동일** → 대응표만 제출 |
| v2.2.5 구현 보고·diff 12파일 | `ef5b59a…` → `d03-v225-impl-report-and-diffs-20261226/` | — | 기존 제출 12파일 |
| v2.2.5 원시증거 11파일 | `fbad00f1689905e93d062b562acc6f5118377205` → `d03-v225-raw-evidence-11-20261226/` | — | 기존 제출 11파일 |
| 235 감사 회신 원문 | 로컬 `downloads/d03-v225-codex-review-20261226/235-d03-v225-independent-adversarial-review.md` | 379,101 B · `d366e5c36d022f862646673855abfb56bd2b8ab9d76674bb045504b14e12850f` | 379KB 원문 전체·공개 적합성 불명 → 대응표(§9번)로 위치만 고정 |
| 236 R1 | 로컬 `downloads/d03-v225-codex-t3-20261226/236-d03-v225-t3-independent-test-design.v1.md` | 48,987 B · `f964aefa6d9e0ca77d42ac8284a2dc90aa640e8fdc74f095d21e07f3544a9e57` | R2가 같은 파일을 개정(원문은 R2에 이력으로 기록) |
| 361·362 회신 | §6 표 | — | 외부 인수증·중복 방지 |

## 8. 공개 적합성 검사 결과 (스테이징 폴더 전체)

| 검사 | 방법 | 결과 |
|---|---|---|
| 민감정보 (SSH 키, API 키/토큰 `sk-`·`ghp_`·`AKIA`·`AIza`·`xox`·Bearer, 이메일, 전화번호, IP(개인·VM 포함), 비밀번호/시크릿 할당, 주민번호, 주소, `/home/opc`) | 정규식 전수 스캔(파이썬) — 14파일 전체 | **0건** |
| `.zip` 파일 | `find . -name '*.zip'` | **0건** |
| `.github/` 경로 | `find . -path '*/.github/*'` | **0건** |
| 비공개 URL | `https?://` 스캔 | **0건** |

- 경로 문자열 참고: `236-…-R2.md`에는 협업 채널 경로(`/home/opc/dart-collab/to-codex/…`, `from-codex/…`)와 격리 환경 경로(`/workspace/…`)가 원문 그대로 있다. 236 R2는 이전에 오라클 VM `to-codex/`에 투하된 원문이며 키·토큰·IP는 없다. `t1-t2-evidence/`에는 공개 DART 공시의 회사명·접수번호(공개 정보)가 원문 그대로 들어 있다(민감 개인정보 아님). 문서 2건(9·10번)의 `/workspace/…` 경로는 격리 환경 경로 표기다.
- `235-appendix-gh-diff-map.md`의 절대경로(`/workspace/downloads/dart-main-d03-v225-impl-20261226/patched/…`)는 235 원문·기존 공개 diff 헤더에 이미 들어 있던 문자열이다.

## 9. 포함/제외 결정 요약

| 항목 | 결정 |
|---|---|
| `t1-t2-evidence/` 7파일 | **포함** (원본 그대로) |
| `t3-inputs/236-d03-v225-t3-independent-test-design-R2.md` | **포함** (R2 원문 그대로) |
| `t3-inputs/235-appendix-gh-diff-map.md` | **포함** (신규 대응표 — diff 본문 중복 없음) |
| `t3-inputs/product-parser-interface-contract.md` | **포함** (신규 실측 계약 문서) |
| `t3-inputs/legacy-test-defs/` 2파일 | **포함** (공개 적합성 통과 — 민감정보 0) |
| `361-reply-ref.md` / `362-reply-ref.md` | **미포함** (§6 경로·해시만) |
| 235 원문·236 R1·diff 18파일 | **미포함** (§7 중복 제외) |
