# MANIFEST — D-03 v2.2 격리 제품 구현 산출물

- 작성: 2026-12-25
- v2.2 dist sha256: `5f3cee52df9f7608811230f36943d36af8ba41b1128847b540b4e70f9b5d3ff3`
- v2.1 baseline dist sha256: `f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904`
- harness 기대 파일 `EXPECTATIONS.v41.json` sha256: `418df5a7cc46641cb1fe9159739d33aae308080d822cf0806554ae2f6cf0a563` (무수정)

| 경로 | 바이트 | sha256 |
|---|---|---|
| `00-D03-V22-IMPL-REPORT.md` | 18623 | `62965dec7e4d68e2c7359a82a2537df2fb63998c7bd29aa5714717055a922712` |
| `01-UNIT-DIFFS-P1-P5.md` | 5989 | `4f4847e05478e7e93d464480333e7d9ee1d48e47d50936873fd07ae94b959fc1` |
| `02-SELF-REVIEW-SAFETY-CLASSIFICATION.md` | 6064 | `17c6d3b6048663e320d19745802dbd5060460fa771c69f1369801e7169b36793` |
| `03-TRANSITION-TABLE-v21-v22.md` | 7110 | `a8a803823441c2507720b7c49bc35d44c1d31218ba9337f55e116071aaf2e1b1` |
| `changed-files.txt` | 412 | `96d3887d68cbb809340d998655b936c9f34e03cc9267a24f414e4a93f1f83f8a` |
| `diffs/src-all.diff` | 65522 | `dc773abedae91e64ffb66f2131d8dc8d5396096d6f3189694ac9f0cbb450f920` |
| `diffs/v21-to-v22.diff` | 65522 | `dc773abedae91e64ffb66f2131d8dc8d5396096d6f3189694ac9f0cbb450f920` |
| `logs/build.log` | 1579 | `78de162e86e5fe7f8882f8d01dc2219cfd5400da25165a58bddc7097461d359b` |
| `logs/d03-targeted-tests.log` | 40892 | `9bbc38443941aaf389f243db58d258e8bf36de3827d46aca54c92834ea55275b` |
| `logs/fail-names-v21.txt` | 2165 | `8c0c54dc073340cc1bdcf0e9659534ffde4f1c0772d565fb9113f1d639ba155c` |
| `logs/fail-names-v22.txt` | 2352 | `e31b42c0a14eb2965d910c9e04e7b8c6599173a925ba9acfd7268f0166550ba8` |
| `logs/full-node-test.log` | 367312 | `4765c99273362a30f1aeb4fd163fcdb2de72be50ef8d06ec0ae8d3948dec636a` |
| `logs/golden-corpus.log` | 40892 | `9bbc38443941aaf389f243db58d258e8bf36de3827d46aca54c92834ea55275b` |
| `logs/tsc.log` | 59 | `e64c999c4d531bb44dce4a9484bb768fccdad9a7df6b663431f520955e17cab4` |
| `results/cohort33-v21-to-v22-core.txt` | 959 | `82861c574eeed330f2f93feaeeb9c7f2ca69a1682f33629ff700ce849c9b32f7` |
| `results/cohort33-v21-to-v22-extra.txt` | 12740 | `844801cf13bcb33eb4999808e41167ffb8a6b970a3f4176fbfa46183800ed03c` |
| `results/cohort33-v21extra.jsonl` | 52391 | `f6c183de980963d8b637e53952a23c4781e2c0951b9aff8055b00edc2d809f1b` |
| `results/cohort33-v22.jsonl` | 40967 | `1404c44aae4b84494a63a1496f06c5f14b768a0169ca47b21b63e376ac99fec0` |
| `results/dist-sha256.txt` | 65 | `2ed49b4af47d6c2cfb94a50c49db2f062727da0542f354f71bb1aab8ad9ebb6c` |
| `results/ext-v2-e02-ce14-contrast-matrix.json` | 14924 | `4d9b5e57cbd6615616eee38c1a4a586f88f9b0c0c39c287454c77588e96fc35a` |
| `results/harness-v21-baseline-run.json` | 597877 | `13cf763fbe87b93047434da396c79f9998b78b5c303a9ded98004ebcaa760ef0` |
| `results/harness-v22-run.json` | 581179 | `f352b8ea2a8db1cf8543d11331d4b4f59ee642d06fae71bec5b9a1254ab72436` |
| `results/v41-positive-controls.json` | 7928 | `de414f2dde7b6daf98e79d676a6ff8af03df44cb3eea8b95b502ac3a5f09ce34` |
| `tests/cohort33_v21extra_one.mjs` | 3051 | `a9335aecf5a141133c2649387d12b4e7e1dc279da344058dac3b6fdd5ec3654a` |
| `tests/cohort33_v21extra_run.sh` | 713 | `e142a50c3a737071ec9bbc6eb800f977c060e7b11bee54142e31038b3a15b5ca` |
| `tests/cohort33_v22_one.mjs` | 3072 | `8b5c2b0726a3b2a6a2a2ccd6c359aa915ec0eccf9c0230f3c7f09655dee230ce` |
| `tests/cohort33_v22_run.sh` | 728 | `9dffa3ae659ce74b6561f68260ea2102f360c4d344be27144a20e26f74740732` |

## patched/ (v2.2 전체 src·test 사본)

v2.1 patched 와의 차이 10파일 — `changed-files.txt` 참조. 각 파일 sha256:
- `patched/src/dart-bot/capital-actions.ts` `ba860e1a8179cdf9e693cb4100ceb23c12f30cc80b02c3e7ca0723a8e176b0be`
- `patched/src/dart-bot/dart-client.ts` `a031192599d7d9718e1ca675439f63f99d4f42954c72b66c0d3caa076c146afe`
- `patched/src/dart-bot/parse/document-attribution.ts` `f1e7c6ecbaae7683d23085fbcafb209748bf15a1643ca2117cf374a8aec1d10e`
- `patched/src/dart-bot/parse/pricing-discount.ts` `ecb7c4da6661e4b3691a9d8a8211ca641bcc72f07745e2fd9ed16ede8679d3c5`
- `patched/src/dart-bot/parse/structured-align.ts` `2b03a4e316d6d28eb4ea96bd318408eb42964e3ead17ffba552ae2cfb361dd49`
- `patched/src/dart-bot/parse/structured-assemble.ts` `22d7f7492c2e20b62e6f42a9400b41b70fafb9841521408b758b7d5d0cffe30a`
- `patched/src/dart-bot/parse/structured-fields/conversion.ts` `90b7b7bdf69757686ea24a5460041185305781edcbb08d17bfa846ee86f8f0f8`
- `patched/src/dart-bot/parse/structured-fields/funding.ts` `772f9547d3f427336b43aadaaa460e26c247b41283599680f3afedc086081afb`
- `patched/src/dart-bot/parse/structured-fields/issuance.ts` `fbc3b9a9a1bb029191c7824b5bf866fc431f3e6310e9ea2c49b8eb39ea81b8aa`
- `patched/src/dart-bot/parse/structured-readers.ts` `6bc9e31a91a2e35bd654c6ec62914ee915b728c33a99ecdc741f12a37d8b9716`
