# FINAL-MANIFEST-V222 — D-03 v2.2.2 독립 적대 재검수 최종 통합 상위 지문

- 생성: 2026-12-26 (Asia/Seoul) · 독립 검수(`🔍-d-03-v2-2-2-독립-적대-재검수`)
- 산출물 루트: `downloads/dart-main-d03-v222-impl-20261226/`
- 원칙: 기존 구현 산출물 508파일(`MANIFEST.md` 기준)과 v2.2.1·v2.2·harness-v41·원본 `/workspace/dart` 는 **1바이트도 수정하지 않았다**. 아래 "신규 파일"만 이번 독립 검수가 추가했다.
- 기존 `MANIFEST.md` 검증(독립 재계산, 작업 후): **508/508 일치, mismatch 0, missing 0**, on-disk 미기재 1개는 `MANIFEST.md` 자신.
- 이 파일은 구현자 `MANIFEST.md` 와 분리된 신규 파일이며, 기존 `MANIFEST.md` 자체의 SHA256 을 아래 참조 표에 기록한다.

## 1. 참조 지문 (기존 산출물 · 무수정 확인)

| 파일 | 바이트 | SHA256 |
|---|---:|---|
| `MANIFEST.md` | 65811 | `f8913cf532618d724e6dc0ddbacc7f4df1d52e15c802a76b74b73643c50fbbc5` |
| `00-D03-V222-IMPL-REPORT.md` | 11948 | `9a9106c784e3400f8f0aeaf6a44ce90332cc544b466633e33e42afeb1232a806` |
| `01-K1-K5-COVERAGE-AND-FINDINGS.md` | 28201 | `4eec98b6f17d4e611700b05d905b50b53ae6210eb8dffe5467e3bc1376cac77e` |
| `02-COHORT-51FIELD-GROUND-TRUTH.md` | 14940 | `1a79d6638e1a18c64fd79fbe20363f566a75b38e804fbe63a9883556e3bc286c` |
| `03-TRANSITION-TABLE-v22-v221-v222.md` | 5727 | `e8a998f01b6844f7b02ec82925d36fd58ace02ce8301f7f4f03b0e371354cce4` |
| `04-ERRATA-V221-REPORTS.md` | 5308 | `0e7cfd521232278dc852c7a17e88c17cce484fd9e87a0bca8b6bc6e105e522af` |
| `changed-files.txt` | 1299 | `9414bf82f18a41b6d2cb51a3ac684fe6b64f7bba08d8c0226ec1af9302ecde11` |
| `diffs/v221-to-v222.diff` | 72481 | `27f58d69ce56c303b336b271ea52127bbb2641ecc93d092f22668af92b7f9723` |
| `diffs/v221-to-v222-test.diff` | 26948 | `5bf75f96e058cc84f693860a20feda6e5417e8fca234b7e89c64cc71a5ad9747` |
| `results/dist-sha256.txt` | 65 | `39039b64c2362ba0c4ef218969d035418131057529391109a239833d4301b754` |
| `results/harness-v222-run.json` | 581047 | `0ed4f43f76d23f4c91f6b7cd024d2f559767b11a454c3bdef2f2970750c1c251` |
| `results/adv-indrev-v222.json` | 27961 | `6b88aee95675d8366b19b73e437de290425f26859b6b68d0ca2d194340fc69b3` |
| `results/cohort33-v222-full.jsonl` | 292154 | `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` |
| `logs/full-node-test.log` | 368167 | `297cbdeace17c507db27c7245b1aa4afa5b178c34b1868be270199a2b6da1d41` |

## 2. 불변 외부 기준선 (독립 재계산)

| 대상 | SHA256 / 값 |
|---|---|
| v2.2.2 내 격리 빌드 dist (`dist/dart-bot/dart-client.mjs`) | `c9a3fc818f4e6b43385a239fa4831b810a7faba8412c4cecf91ad83ec0bd27c5` (보고값과 일치) |
| v2.2.1 기준선 내 빌드 dist | `822f2757d088bfb2b322983ce3d415e800912b337243c4cc97a93790c54c7621` |
| v2.2.1 `MANIFEST.md` (495행) | 495/495 일치, mismatch 0, missing 0 |
| v2.2.1 `FINAL-MANIFEST-V221.md` (53행) | 53/53 일치 |
| v2.2 `MANIFEST.md` (27행) | 27/27 일치 |
| harness-v41 `results/EXPECTATIONS.v41.json` | `418df5a7cc46641cb1fe9159739d33aae308080d822cf0806554ae2f6cf0a563` |
| 골든 기대 `dart/tests/fixtures/parse/expectations.json` | `b7e1c4baf6c37b48bf70cb27f5645a0c0a2929fdc9a44adf219f3539eb1ac424` |
| 골든 스냅샷 `dart/tests/fixtures/parse/structured-snapshot.json` | `a297d7689e74c0e7ba76d4c6a8f914b6c651f4b072be247179a707fca34a0ba8` |
| 원본 `/workspace/dart` HEAD | `2d06f5234018261301610ca72474a69fda299223` (git status `?? BLOCKED.md`·`?? reports/` 만) |
| 33코호트 내 재파싱 v2.2.1·v2.2.2 산출 JSONL | `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` (두 판본·구현 파일 동일) |

## 3. 신규 파일 (독립 검수 추가 — 11- 보고서 + tests/indrev-v222-adv/ + 본 파일)

| 파일 | 바이트 | SHA256 |
|---|---:|---|
| `11-D03-V222-INDEPENDENT-REVIEW.md` | 54961 | `30fa28d8155837b2f1432ddeb58752a6491b6ef3f5b955cf08ec6ae2e45d6de8` |
| `tests/indrev-v222-adv/README.md` | 3868 | `2314d3c2362685722596de20f9196a24f1e7d25028d0533582e94bf051acaf15` |
| `tests/indrev-v222-adv/SHA256SUMS.txt` | 3679 | `7ade5e2eaabe94ac580be7ed629cd25ad540423a1d80fb4c2fcc7361037dfd77` |
| `tests/indrev-v222-adv/adv-v222-cases.mjs` | 31729 | `f7a36aa99f21948bafcca95f3a8e8b706b96fd6a5e8ef86f5f1ea7679c11f351` |
| `tests/indrev-v222-adv/adv-v222-evaluate.mjs` | 6388 | `7e86540afd8276530b34fe7122426e89ba71f869ad20390f811cc4e734bb7054` |
| `tests/indrev-v222-adv/results/adv-indrev-v221.json` | 106456 | `690a0047fb830efb8e99e7f04c67bee4d293a0264de4bdb5825db95d26b60cf9` |
| `tests/indrev-v222-adv/results/adv-indrev-v221.log` | 2496 | `7144b561ba3fbec7c3137c520b45b857a4dab55e2dde90f696151d5cbc446e9b` |
| `tests/indrev-v222-adv/results/adv-indrev-v222.json` | 104438 | `d0cef55eda2da665886917d43ae46c5f726419faf385e68978cb0da585907f0e` |
| `tests/indrev-v222-adv/results/adv-indrev-v222.log` | 1373 | `f2d4ffd64d8f7a2ee2496c96c587ff9aaed3ec2550a8e1a13c16622911b55248` |
| `tests/indrev-v222-adv/results/adv30-mine-v221.json` | 20249 | `1bdc3d4704ac8e19d566e37fabde2d694fdc9b545ac3230c6051aa8966d88238` |
| `tests/indrev-v222-adv/results/adv30-mine-v222.json` | 20249 | `4fda4e30c5bf2f814de9ad001d45f16a789c2b5648b98cbf1d807d28305b28cc` |
| `tests/indrev-v222-adv/results/build-v221.log` | 1579 | `b3b4097dd9049ac6588cc86491e394fb18097e64163ee3c32a73077b8396a1d9` |
| `tests/indrev-v222-adv/results/build.log` | 1579 | `3e7cb62780383f7e28593f2d5359888643152a94ecfd06cf746745115c2bdc22` |
| `tests/indrev-v222-adv/results/ce14-matrix-mine.json` | 14886 | `cad42d4bbb53c15af577917aff080254822e5149df649422822a1de457831b91` |
| `tests/indrev-v222-adv/results/cohort-mine-v221.jsonl` | 292154 | `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` |
| `tests/indrev-v222-adv/results/cohort-mine-v222.jsonl` | 292154 | `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` |
| `tests/indrev-v222-adv/results/commands.txt` | 5424 | `c7818dc3e25a6e192810e76f4e7f199db939b9468019aa2153cc93691a3c4117` |
| `tests/indrev-v222-adv/results/d03-v221-product-test.log` | 10462 | `0497f912d2c482dce84fac2dbc33557105b3adacbcbfb1fdc99d53a367ddb977` |
| `tests/indrev-v222-adv/results/d03-v222-product-test.log` | 10942 | `479c754e52a37e7a1fc1a6407db0a7bdc4bfb926c1af962473ae3c3384d037dc` |
| `tests/indrev-v222-adv/results/dart-golden-test.log` | 384 | `1db9e5326a9457364ce4c1cd35a919b4dd96adf7118dfd3551f185d69264225a` |
| `tests/indrev-v222-adv/results/enhanced-eval-on-v221.json` | 279501 | `1ed136b3f4c66a03247a3cd3f14e7dde63f165a5a7d74c2000119093197d20c2` |
| `tests/indrev-v222-adv/results/enhanced-eval-on-v221.log` | 3978 | `3cb27c62dfd5a2642254a5e933813c924232c81c8eaf16df1bdd310c860a4c3e` |
| `tests/indrev-v222-adv/results/enhanced-eval-on-v222.json` | 273839 | `1a149bb06a4ad0fa88293ed113a5d992935489ac58d75c60258a16ed99c371db` |
| `tests/indrev-v222-adv/results/enhanced-eval-on-v222.log` | 456 | `d0d7a6aba003301a28c44abce012a7a9ee17822397b99f2e00f52d5cce564886` |
| `tests/indrev-v222-adv/results/fails-mine.json` | 2578 | `4c81406072fe318f72208d0456dd7ab3727517cfb52e299d4311500ed4836892` |
| `tests/indrev-v222-adv/results/full-node-test.log` | 368420 | `9682af5f8ac6e92260fbbb059f93f541bc8dc404e65a3b553c51af290d3632e2` |
| `tests/indrev-v222-adv/results/harness-v222-run.json` | 581049 | `e55b79254d45be048f1b72948b9105c57428d5836c832d6ba004d12f9682bf46` |
| `tests/indrev-v222-adv/results/harness-v222-summary.json` | 2687 | `aed1b3089e10b828458847e8fb556699904f1f429dad5b59475b474502c673fb` |
| `tests/indrev-v222-adv/results/integrity-checks.txt` | 4599 | `625fb1b623e5cf3cc93fd6b2efb0574413e4f0ed55b5cd1329a6406aada0b741` |
| `tests/indrev-v222-adv/results/legacy38-on-v221.json` | 28412 | `82c30f20af3912722b4bd1249618eb382730404bd8c808641a4654c66241a864` |
| `tests/indrev-v222-adv/results/legacy38-on-v221.log` | 531 | `4772c1288ae39023a79b39ddbdffc3ea66128c41f9900ddac4b147ae41ab5760` |
| `tests/indrev-v222-adv/results/legacy38-on-v222.json` | 27993 | `2932f4af991b12b669d3cb71f4edc9dc31a2bf37adcde9df0b6cadfa0b1d26fe` |
| `tests/indrev-v222-adv/results/legacy38-on-v222.log` | 127 | `916c97ff2d0bfb98fd572a32b5041a3de081d9deaa95e29ff051b89f3dddf49e` |
| `tests/indrev-v222-adv/results/manifest-check-v221.json` | 1198 | `9057163777516836c51356714677ab1f0eb2c2a6283cde7962cabeccce6fc0d1` |
| `tests/indrev-v222-adv/results/manifest-check-v222.json` | 168 | `23a95f3b39597fb9689924b445bebaa7a348695d6f7e6e632e8953f354acea2c` |
| `tests/indrev-v222-adv/results/pos-controls-mine.json` | 7928 | `577db43f4a910dc52979daa00ec08014b60522faf463059c9448b7e6d237ee6e` |
| `tests/indrev-v222-adv/results/tools/cohort_one.mjs` | 1566 | `e08cc820e24aa39c03372106eba3c12340113dad7c9380e5f7f48227a529e989` |
| `tests/indrev-v222-adv/results/tools/final_manifest_check.mjs` | 875 | `f6c11b3f123cffb811f6b0e94145889c9f2e3a2b7948b5d2fc1bf5f5b65ebfa2` |
| `tests/indrev-v222-adv/results/tools/manifest_check.mjs` | 1441 | `26496cc5da93da8b7b6db435bd98eca21ece02e93651582e41292d735e0baa5b` |
| `tests/indrev-v222-adv/results/tsc.log` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `tests/indrev-v222-adv/run-adv-v222.mjs` | 1791 | `ffa4c5e2882524ac7c5c6dc4d5393e022eccf739fe5de33862e65ac327551d3a` |

## 4. 판정 요약

- 판정: **CONDITIONAL PASS** — BLOCKER 0 · MAJOR 7 · MINOR 4 · INFO 9.
- 신규 독립 적대 반례 41건(`tests/indrev-v222-adv/`): v2.2.2 **31 PASS / 10 FAIL** · v2.2.1 **23 PASS / 18 FAIL**(개선 12 · 회귀 4 · 양쪽 FAIL 6 · 양쪽 PASS 19).
- 상세: `11-D03-V222-INDEPENDENT-REVIEW.md`.
