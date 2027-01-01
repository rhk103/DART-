# 235 부록 G/H ↔ 기존 `rhk103/DART-` 제출 diff 1:1 대응표

- 작성: 2026-12-27 KST (피클 · 방안 B+ 자료 제출)
- 목적: 외부 감사 v8.15 §10 P0 「235 부록 G/H와 기존 diff의 대응표」 — **동일 파일 전체를 중복 업로드하지 않고**, 235 부록 G/H의 각 diff 블록이 이미 공개 저장소에 제출된 diff 파일과 동일함(바이트 단위)을 줄 범위·바이트·SHA256으로 1:1 대조 가능하게 한다.
- 원칙: 235 원문·기존 제출 diff·제품·시험은 수정하지 않았다. 이 문서는 **대응표만** 담고 diff 본문은 다시 싣지 않는다.
- 범위: 읽기 전용 측정(파일 바이트·줄·SHA256 계산). GitHub 쓰기는 이 신규 디렉터리 추가 1회뿐이다.

## 1. 원본 지문

| 항목 | 값 |
|---|---|
| 235 원문 (로컬) | `downloads/d03-v225-codex-review-20261226/235-d03-v225-independent-adversarial-review.md` |
| 235 크기·해시 | 379,101 bytes · 7,634 lines · SHA256 `d366e5c36d022f862646673855abfb56bd2b8ab9d76674bb045504b14e12850f` |
| 235 부록 G 제목 줄 | 1,277행 `## 부록 G — diffs/v224-to-v225.diff (제품 소스 diff 전문, 11파일, 125,280 bytes)` |
| 235 부록 G 코드 블록 | 여는 펜스 1,279행(` ```diff `) · **내용 1,280–3,255행** · 닫는 펜스 3,257행 |
| 235 부록 H 제목 줄 | 3,261행 `## 부록 H — diffs/v225-new-tests.diff (신규 시험 7파일 diff 전문, 75,183 bytes)` |
| 235 부록 H 코드 블록 | 여는 펜스 3,263행(` ```diff `) · **내용 3,264–4,064행** · 닫는 펜스 4,066행 |
| v2.2.5 구현 자료 커밋 | `rhk103/DART-` `ef5b59a0bc09bc7114515096ebc75ea954168b74` (`d03-v225-impl-report-and-diffs-20261226/`, 12파일) |
| v2.2.5 원시증거 커밋 | `rhk103/DART-` `fbad00f1689905e93d062b562acc6f5118377205` (`d03-v225-raw-evidence-11-20261226/`, 11파일) |
| v2.2.5 동결 dist | `dist-v225.mjs` 662,382 bytes · SHA256 `fdcbc73cdb48eb62ec021b933982b394ac370c51611912304d10f2f4d6d0595f` |
| 제품 저장소 HEAD (v2.2.5 미반영) | `2d06f5234018261301610ca72474a69fda299223` |

### 1.1 기존 제출 diff 파일 (`ef5b59a…` 기준, 공개 저장소 경로)

| 공개 저장소 경로 (commit `ef5b59a…`) | bytes | lines | SHA256 |
|---|---:|---:|---|
| `d03-v225-impl-report-and-diffs-20261226/diffs/v224-to-v225.diff` | 125,280 | 1,976 | `9890bd803d60f59177f8116928efa85aa02b294c56b139a03873df63da6c7063` |
| `d03-v225-impl-report-and-diffs-20261226/diffs/v225-new-tests.diff` | 75,183 | 801 | `aae9b5bacba819490d6fb680c8da8a05efc57d98d9f98a26cb1813d8e0e4652e` |

위 두 해시는 `git show ef5b59a0bc09bc7114515096ebc75ea954168b74:<경로>` 의 blob 바이트에서 재계산해 일치함을 확인했다.

### 1.2 결론 — 전체 블록 · 파일별 블록 모두 바이트 동일 (차이 0)

- **부록 G** 코드 블록 내용(235 1,280–3,255행, 1,976줄)을 `\n`으로 이어 끝에 `\n` 1개를 붙인 바이트 = 125,280 bytes · SHA256 `9890bd80…c7063` → `diffs/v224-to-v225.diff` 와 **완전 일치**. 11개 파일 블록 전부 일치(§2 표).
- **부록 H** 코드 블록 내용(235 3,264–4,064행, 801줄) = 75,183 bytes · SHA256 `aae9b5ba…652e` → `diffs/v225-new-tests.diff` 와 **완전 일치**. 7개 파일 블록 전부 일치(§3 표).
- 따라서 235 부록 G/H의 diff 18건은 **신규 자료가 아니다**. 이 패키지에는 diff 원문을 다시 올리지 않았고(중복 제외), 이 대응표로 위치를 고정한다.
- 235 원문 자체도 업로드하지 않았다(분량 379KB·기존 제출 대상을 넘는 감사 회신 원문). 이 표가 235 내부 위치를 235 SHA256과 줄 번호로 고정한다.

## 2. 부록 G 1:1 대응표 — 제품 소스 diff 11파일 (부록 G 내용 1,280–3,255행 ↔ `v224-to-v225.diff` 1–1,976행)

- 공개 저장소 경로: `d03-v225-impl-report-and-diffs-20261226/diffs/v224-to-v225.diff` (commit `ef5b59a…`, SHA256 `9890bd80…c7063`)
- `대상 파일`은 `patched/src` 기준 상대경로(격리 api-server 트리에서는 `src/…`). 각 블록의 첫 줄 `diff -ruN` 헤더에는 원래 절대경로(`/workspace/downloads/dart-main-d03-v224-impl-20261226/patched/…` → `/workspace/downloads/dart-main-d03-v225-impl-20261226/patched/…`)가 그대로 들어 있으며, 이는 기존 공개 diff 파일과 동일한 바이트다.
- `SHA256`은 그 파일 블록(헤더 줄부터 다음 `diff -ruN` 직전 줄까지, 끝 `\n` 1개 포함)의 바이트 해시다. 235 쪽 블록과 `v224-to-v225.diff` 쪽 블록을 각각 잘라 계산한 값이 **모두 같다**(동일 여부 열).

| # | 대상 파일 | 235 줄 범위 | diff 파일 줄 범위 | diff 파일 바이트 범위 | bytes | 블록 SHA256 | 235↔diff 동일 |
|---:|---|---|---|---:|---:|---|---|
| 1 | `src/dart-bot/dart-client.ts` | 1280–1295 | 1–16 | 0–1041 | 1,042 | `a1dbc2a9a9678e02e2fc043b33f423141747606f57688bb35d8df550118177d2` | 일치 |
| 2 | `src/dart-bot/parse/correction-table.ts` | 1296–1455 | 17–176 | 1042–10163 | 9,122 | `fb00db3aea13b0ad19e2cb2d27a442ae0ac76eb1523bca15a49fc9ba7677cd42` | 일치 |
| 3 | `src/dart-bot/parse/guards.ts` | 1456–1552 | 177–273 | 10164–15242 | 5,079 | `e0a3be9f498fcd8ea4ca5b9e02ba3025de3a9c9d0912fda12e739f2502ace937` | 일치 |
| 4 | `src/dart-bot/parse/price-evidence.ts` (신규) | 1553–1708 | 274–429 | 15243–24607 | 9,365 | `d9ed1f8fc021fb8e1a94d495affdb21df30a226021c6734f844759baa3aff7d8` | 일치 |
| 5 | `src/dart-bot/parse/structured-align.ts` | 1709–2040 | 430–761 | 24608–47330 | 22,723 | `d3af7035760d8e29988c9db33855448876ba266ee28e2aa29d48c33ebdc42842` | 일치 |
| 6 | `src/dart-bot/parse/structured-assemble.ts` | 2041–2084 | 762–805 | 47331–50650 | 3,320 | `4f1a0236fb594bef377af91b891bf7cb3bb02d0a545b21d3a1b85e0f51fcb07c` | 일치 |
| 7 | `src/dart-bot/parse/structured-context.ts` | 2085–2133 | 806–854 | 50651–53851 | 3,201 | `8500c5e7e97d66cb0e4fdd9e9f2cecf184241b219235b555a24d4c1f287b6ec9` | 일치 |
| 8 | `src/dart-bot/parse/structured-decisions.ts` (신규) | 2134–2267 | 855–988 | 53852–59889 | 6,038 | `9adb07d6bb3612d7887e8b31c0f9838d1e3ccf42e15bbe5956b42d704ce34710` | 일치 |
| 9 | `src/dart-bot/parse/structured-fields/conversion.ts` | 2268–2555 | 989–1276 | 59890–78969 | 19,080 | `276317468aa5f2c411f6d4ad2efa30b4423d5131a06222717869e4bdc229fb12` | 일치 |
| 10 | `src/dart-bot/parse/structured-fields/funding.ts` | 2556–3078 | 1277–1799 | 78970–115405 | 36,436 | `ce1e41afda886be85a217cce05bcceb539c421d8a5c138f03824f753dd777df2` | 일치 |
| 11 | `src/dart-bot/parse/structured-readers.ts` | 3079–3255 | 1800–1976 | 115406–125279 | 9,874 | `d41e1a21b3ba6639a9d19f4931f5853bda56cc86b08c215acd7730c2a36e3a36` | 일치 |
|  | **합계** | 1,280–3,255 | 1–1,976 | 0–125,279 | **125,280** | 파일 전체 `9890bd80…c7063` | 11/11 일치 |

## 3. 부록 H 1:1 대응표 — 신규 시험 diff 7파일 (부록 H 내용 3,264–4,064행 ↔ `v225-new-tests.diff` 1–801행)

- 공개 저장소 경로: `d03-v225-impl-report-and-diffs-20261226/diffs/v225-new-tests.diff` (commit `ef5b59a…`, SHA256 `aae9b5ba…652e`)
- 각 블록의 헤더는 `diff -ruN /workspace/.tmp/empty_dir/<시험 상대경로> tests/<시험 상대경로>` 형식(신규 파일)이며, `대상 파일`은 diff 헤더의 `+++` 경로 그대로다.

| # | 대상 파일 | 235 줄 범위 | diff 파일 줄 범위 | diff 파일 바이트 범위 | bytes | 블록 SHA256 | 235↔diff 동일 |
|---:|---|---|---|---:|---:|---|---|
| 1 | `tests/v225-enhanced-eval/cases-v225.mjs` | 3264–3539 | 1–276 | 0–31851 | 31,852 | `5f3e7fa17609be4dfafa060f67e22f78cb46114351a057b998944327b6d280dd` | 일치 |
| 2 | `tests/v225-enhanced-eval/evaluate-v225.mjs` | 3540–3623 | 277–360 | 31852–36631 | 4,780 | `720a31f58de3a6b2a838dbbf0d6e648e86a02371fb0058716bbad61c2bf509c2` | 일치 |
| 3 | `tests/v225-enhanced-eval/run-v225.mjs` | 3624–3751 | 361–488 | 36632–42643 | 6,012 | `ce4c967b17e08472c1acfcad9178384432a9c6c27a76f5936a5b49bcba2d8785` | 일치 |
| 4 | `tests/v225-enhanced-eval/selftest-evaluator.mjs` | 3752–3790 | 489–527 | 42644–45636 | 2,993 | `2bcad62e648c339ad731f936981ab71aa3fbebb355cf1dccd9d655e871005273` | 일치 |
| 5 | `tests/v225-mutation/fixtures.mjs` | 3791–3851 | 528–588 | 45637–58787 | 13,151 | `7e3e6f7b54cbe2bb61bd3b94f255ed4a38e942896cb044c6d28260ddebf1acb9` | 일치 |
| 6 | `tests/v225-mutation/mutations-v225.mjs` | 3852–3939 | 589–676 | 58788–68360 | 9,573 | `e055819e841911e09930072b5e95af530abfc1011d9c6c8d32e98a53a4b3bc3d` | 일치 |
| 7 | `tests/v225-mutation/run-mutations.mjs` | 3940–4064 | 677–801 | 68361–75182 | 6,822 | `f4176e561a8a29e7e9c97a17aceb8d23d223ef41b90bfa567b5f9ecce7638d98` | 일치 |
|  | **합계** | 3,264–4,064 | 1–801 | 0–75,182 | **75,183** | 파일 전체 `aae9b5ba…652e` | 7/7 일치 |

## 4. 236 R2 §0-5가 지정한 열람 구간과 이 표의 정확한 줄 범위

236 R2 §0-5의 구간 표기는 부록 G/H 문맥과 같은 블록을 가리킨다. 내용 줄 기준 정확한 범위는 다음과 같다(제목·펜스 줄 포함 여부만 다름).

| 236 R2 §0-5 표기 | 내용 | 235 정확한 내용 줄 | 비고 |
|---|---|---|---|
| 78–90행 (`235 §2.1 코드 위치 지도`) | 부록 아님, 본문 §2.1 표 | 78–89행 (90행은 빈 줄) | 표 8행 |
| 1553–1708행 | `price-evidence.ts` diff | 1553–1708 | G #4 |
| 2134–2267행 | `structured-decisions.ts` diff | 2134–2267 | G #8 |
| 2085–2133행 | `structured-context.ts` diff | 2085–2133 | G #7 |
| 1709–2040행 | `structured-align.ts` diff | 1709–2040 | G #5 |
| 2556–3078행 | `structured-fields/funding.ts` diff | 2556–3078 | G #10 |
| 2268–2555행 | `structured-fields/conversion.ts` diff | 2268–2555 | G #9 |
| 3079–3260행 | `structured-readers.ts` diff | 3079–3255 (3,256행 빈 줄, 3,257행 닫는 펜스) | G #11 — 236 표기는 펜스까지 포함 |
| 3261–4069행 | 신규 시험 7파일 diff (부록 H) | 제목 3,261 · 여는 펜스 3,263 · 내용 3,264–4,064 · 닫는 펜스 4,066 | H #1~#7 — 236 표기는 제목·펜스 포함 |

## 5. 재제출·중복 안내

- 위 18개 파일 블록의 diff 원문은 공개 저장소 `rhk103/DART-` 커밋 `ef5b59a0bc09bc7114515096ebc75ea954168b74` 의 두 파일에 이미 있다:
  - `d03-v225-impl-report-and-diffs-20261226/diffs/v224-to-v225.diff`
  - `d03-v225-impl-report-and-diffs-20261226/diffs/v225-new-tests.diff`
- 동일 파일이므로 이 패키지 `t3-inputs/`에는 **diff 본문을 다시 업로드하지 않았다**(대응표만 제공).
- 이 표의 모든 수치는 235 원문과 `ef5b59a…` blob 바이트에서 재계산해 대조했다(차이 0건).
