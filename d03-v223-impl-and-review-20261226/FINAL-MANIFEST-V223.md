# FINAL-MANIFEST-V223 — D-03 v2.2.3 독립 적대 재검수 최종 통합 상위 지문

- 생성: 2026-12-26 (Asia/Seoul) · 독립 검수(`🔍-d-03-v2-2-3-독립-적대-재검수`)
- 산출물 루트: `downloads/dart-main-d03-v223-impl-20261226/`
- 원칙: 기존 구현 산출물 524파일(`MANIFEST.md` 기준)과 v2.2.2·v2.2.1·v2.2·harness-v41·원본 `/workspace/dart` 는 **1바이트도 수정하지 않았다**. 아래 "신규 파일"만 이번 독립 검수가 추가했다.
- 기존 `MANIFEST.md` 검증(독립 재계산, 작업 후): **524/524 일치, mismatch 0, missing 0**, `sha256sum -c SHA256SUMS.txt` exit 0(524행). on-disk 미기재 파일은 `SHA256SUMS.txt` 와 이번 신규 검수 산출물뿐이다.
- 이 파일은 구현자 `MANIFEST.md` 와 분리된 신규 파일이며, 기존 `MANIFEST.md` 자체의 SHA256 을 아래 참조 표에 기록한다.

## 1. 참조 지문 (기존 산출물 · 무수정 확인)

| 파일 | 바이트 | SHA256 |
|---|---:|---|
| `MANIFEST.md` | 66487 | `bd88145eeacca60c0c21a2eb3976815a1602c257abe1c39d12bac6f280667f6f` |
| `SHA256SUMS.txt` | 57566 | `3331de53cf873404c87bb87cf7b351bda7b4fd65f4eb89d0e3036181ff40b5f4` |
| `00-D03-V223-IMPL-REPORT.md` | 10239 | `bb0fbbebab016b4c2f0cb7c33b56db865325e4d81c3ada8fff352ae677f36b7f` |
| `01-L1-L5-COVERAGE-AND-FINDINGS.md` | 9985 | `bd4c4dcb3c7dc8a230fab3fad377f512591408661ee35e64bcdfa13c9e165b0d` |
| `02-L4-MERGER-AND-COHORT-ANALYSIS.md` | 6020 | `d7c499d786ea2a9bfd9218faa61c74a6eefeade6ef6e65e85c69f29f0f4ef009` |
| `03-2X2-AND-TRANSITION-TABLE.md` | 5940 | `2785484bd83ed3404c73f4345d2581e592bf7b9c1cb81da966f09520d1f49aa1` |
| `04-ERRATA-V222-REPORTS.md` | 5587 | `625f521bd8c4e6b88bb9745526af03c17b95aaa26c8bc8cf56468438369f91d5` |
| `changed-files.txt` | 3587 | `cb14b18551a1c4b358bbe05b23571c0208ff922d1ef972da3cf8d634a1abe8fb` |
| `diffs/v222-to-v223.diff` | 78222 | `bb9a1aa6f0e238e22dd22be74dc053be4d28e7341df8c6db91f08b346df94825` |
| `diffs/v222-to-v223-test.diff` | 29808 | `077f7c7b54c2a7ff43c0371827b16f52a3da74a676d65deccb51daa16353aeaf` |
| `results/dist-sha256.txt` | 80 | `3cba303d2a25d1340f91cde6927d719def439ec8730f0d43414b8eca0551fc82` |
| `results/harness-v223-run.json` | 581047 | `0403ec00236d8b2d362be4c706c10e32d96a4b5e574ef10714f14b81b9dbd373` |
| `results/cohort33-v223-full.jsonl` | 292154 | `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` |
| `results/v223eval-on-v223.json` | 88305 | `537b547db71c99f30c690f310c3f3c4a27c9c04bf429ba61fb83e21869b466c2` |
| `results/mutation-check.json` | 2940 | `dd8332d128a7a3fbe86070e58a002e3e1e804a8927249115a81acfc98029ec1e` |
| `logs/full-node-test.log` | 368632 | `2ab311d68e9dbb29c71f6127d4077892ddf558b9841f7a69d9e2b4914c5295dc` |

## 2. 불변 외부 기준선 (독립 재계산)

| 대상 | SHA256 / 값 |
|---|---|
| v2.2.3 내 격리 빌드 dist (`dist/dart-bot/dart-client.mjs`) | `b4cd459b8579b59d8654e930444022b39a5c1a6763c26fa63b6588cc2dfb3d4f` (보고·내 빌드 일치) |
| v2.2.2 기준선 dist | `c9a3fc818f4e6b43385a239fa4831b810a7faba8412c4cecf91ad83ec0bd27c5` |
| v2.2.1 기준선 dist | `822f2757d088bfb2b322983ce3d415e800912b337243c4cc97a93790c54c7621` |
| harness-v41 `results/EXPECTATIONS.v41.json` | `418df5a7cc46641cb1fe9159739d33aae308080d822cf0806554ae2f6cf0a563` |
| 골든 기대 `dart/tests/fixtures/parse/expectations.json` | `b7e1c4baf6c37b48bf70cb27f5645a0c0a2929fdc9a44adf219f3539eb1ac424` |
| 골든 스냅샷 `dart/tests/fixtures/parse/structured-snapshot.json` | `a297d7689e74c0e7ba76d4c6a8f914b6c651f4b072be247179a707fca34a0ba8` |
| 원본 `/workspace/dart` HEAD | `2d06f5234018261301610ca72474a69fda299223` (git status `?? BLOCKED.md`·`?? reports/` 만) |
| 33코호트 재파싱 산출 JSONL (v2.2.3) | `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` (내 재파싱·구현 파일·v2.2.2 동일) |

- v2.2.2 MANIFEST.md: 65811바이트 · `f8913cf532618d724e6dc0ddbacc7f4df1d52e15c802a76b74b73643c50fbbc5`
- v2.2.1 MANIFEST.md: 63114바이트 · `796d0c0ddc4a48852b8e11c343fb5ce47ba8c914087425e9ce10616ea15c9579`
- v2.2 MANIFEST.md: 4749바이트 · `3647f2b2be93eb4d936b4f35c9395e0edc324aa78c19b6d02f78bca971a691b8`
- FINAL-MANIFEST-V222.md: 9538바이트 · `6868b1ce164e43e9fad8b12a4e0da393eee85a6da9397998827b76ae2ea61c8b`

## 3. 신규 파일 (독립 검수 추가 — 11- 보고서 + tests/indrev-v223-adv/ + 본 파일)

| 파일 | 바이트 | SHA256 |
|---|---:|---|
| `11-D03-V223-INDEPENDENT-REVIEW.md` | 51128 | `72386a5719487c29356fab0de4dfa9c5b33e0cad29af81f20707e71b8c5c7ac0` |
| `tests/indrev-v223-adv/SHA256SUMS.txt` | 7040 | `8db0f35d6152ae575b0b1bc8407ad510deea2d1054d2d828c1554ca683f975f6` |
| `tests/indrev-v223-adv/README.md` | 5113 | `83548afac6947e2a7274a653648604d4ae105ac85dfae05964fa7c2faf382909` |
| `tests/indrev-v223-adv/adv-v223-cases.mjs` | 33903 | `5b04f4687a002185ba841c2be944a6fd701ae1c8956d9ffb5b964a44bf873f05` |
| `tests/indrev-v223-adv/adv-v223-evaluate.mjs` | 5629 | `f125a2f9304599c9ec2d71084f2434f1a6368eb71e864bf264fc9788fd3794e5` |
| `tests/indrev-v223-adv/run-adv-v223.mjs` | 1811 | `343d6e9247df742febc434579e32adca73e6f247415724adb68e0484b05eabff` |
| `tests/indrev-v223-adv/results/adv-indrev-v221.json` | 40140 | `8071188d714f2217578de7fc0135eef6cf04c390c343708b1cea0bfe38a06d89` |
| `tests/indrev-v223-adv/results/adv-indrev-v221.log` | 3499 | `ed214ad7b9e11adf122e08ea645622811e6f160622fc793fce5d21ff15467a4b` |
| `tests/indrev-v223-adv/results/adv-indrev-v222.json` | 37977 | `3863b00261bba6fe4e5e94890a03275cca27eb8a7e363fac11c5b3e1501ba38c` |
| `tests/indrev-v223-adv/results/adv-indrev-v222.log` | 2360 | `a0545f92b06ad35082319e4e2c374de3384034b2f0227bae9519e432f8e4f961` |
| `tests/indrev-v223-adv/results/adv-indrev-v223.json` | 36460 | `d27b26b5573bb22824526b538003e1b8ed69fa65318334e8ebb810ee9369731d` |
| `tests/indrev-v223-adv/results/adv-indrev-v223.log` | 724 | `8376becbfda8c97f6474cda36f9e4c5fcbd9dbc91a203dcd24d0b96862b38c67` |
| `tests/indrev-v223-adv/results/adv30-on-v223.json` | 20323 | `1b64f0a6567e460ef94e66efe5faa6300696a2e2f42406752edbf14ec58c10f5` |
| `tests/indrev-v223-adv/results/adv30-on-v223.log` | 112 | `7476af0143b854ce4c3edeacf95e63f80599c34d4281f42570cbd0838f6a19cd` |
| `tests/indrev-v223-adv/results/adv41-on-v221.json` | 106503 | `a02f8ef4ae3b64306028daf9170db5d43eb91173b924e5413f6f51a0ebe5cfaa` |
| `tests/indrev-v223-adv/results/adv41-on-v221.log` | 2496 | `7144b561ba3fbec7c3137c520b45b857a4dab55e2dde90f696151d5cbc446e9b` |
| `tests/indrev-v223-adv/results/adv41-on-v222.json` | 104485 | `de3e3283a4dbf41b82890fe31448395ad20cff6a14db7f59a1738f0ea9ab199d` |
| `tests/indrev-v223-adv/results/adv41-on-v222.log` | 1373 | `f2d4ffd64d8f7a2ee2496c96c587ff9aaed3ec2550a8e1a13c16622911b55248` |
| `tests/indrev-v223-adv/results/adv41-on-v223.json` | 103479 | `4fb670e842629a5ea171a913535331c7662169b4100a57119bf4c3c7b330ecae` |
| `tests/indrev-v223-adv/results/adv41-on-v223.log` | 267 | `3ef403e71c29383c14f9ab9f833595914b54b844041faf95f3582bfe1284520d` |
| `tests/indrev-v223-adv/results/ce14-matrix-v223.json` | 14928 | `a7426f6694be101475f4b7601d568b501525129651ca21f4676334a5901c6fd8` |
| `tests/indrev-v223-adv/results/ce14-matrix-v223.log` | 4186 | `6f79c3fcc509ef697e655a8ccbe60d11aeb54731ce70b197371a716c939927c7` |
| `tests/indrev-v223-adv/results/cohort-mine-v223.jsonl` | 292154 | `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` |
| `tests/indrev-v223-adv/results/commands.txt` | 6878 | `121fdb53c01779ac8b70c5b78a99794892e7b0117407e3419d56ee4e0d216499` |
| `tests/indrev-v223-adv/results/enhanced222-on-v223.json` | 273881 | `6a2118da13a0771fb7e112291c13972d41d5cef98eb93055e2b50e99c5434890` |
| `tests/indrev-v223-adv/results/enhanced222-on-v223.log` | 456 | `0f80af8d011e5e9260c86a209fe752a29988deab645b69532fe154bb05a4ac78` |
| `tests/indrev-v223-adv/results/exports-v222.json` | 1995 | `c35cabf130710b168708f604f7a922b6a18e79f9b23b8fbcc2b51216b609c290` |
| `tests/indrev-v223-adv/results/exports-v223.json` | 1995 | `c35cabf130710b168708f604f7a922b6a18e79f9b23b8fbcc2b51216b609c290` |
| `tests/indrev-v223-adv/results/fail-injection.json` | 2093 | `54e734ebef56177c092ac5309cbc7681e02822d7e5402ad2a73378829f56492b` |
| `tests/indrev-v223-adv/results/fail-injection.log` | 373 | `738cf15da74a53715e27bed0cdf7782e75fabe44a08c1a69d639126d0c42d79c` |
| `tests/indrev-v223-adv/results/fails-mine.json` | 7986 | `c709950751cb888a84f67946234d01a0a0f3b2e17bd4b50ab098ca1a04718ffb` |
| `tests/indrev-v223-adv/results/final-check-v222.json` | 128 | `90f4409ecb26bae3086f30e23a9bf890cb13ee7e0bb4912c3dae3c1c53713b97` |
| `tests/indrev-v223-adv/results/full-node-test.log` | 368411 | `cc3ce020dcc92ee116512f6aad5778e63be8ca1132d0027902b6b1f6027cdffd` |
| `tests/indrev-v223-adv/results/harness-v223-run.json` | 581091 | `9ec408274fbf1b23514d7413bfe8f3521a01d759df5f4de7f4763d6cabd0f235` |
| `tests/indrev-v223-adv/results/harness-v223-run.log` | 24175 | `a5f9ea6eec39dfaa7e2e8fee08898a2892be59fb13e14f690190b72ba4ac57c5` |
| `tests/indrev-v223-adv/results/integrity-checks.txt` | 8278 | `5bc2fc75b5ddb98a290e1b6354d606e1954546fba88fb7cb267b6862727dc0a0` |
| `tests/indrev-v223-adv/results/l5-verify-mine.json` | 6502 | `8a73276943b43f4ab663d435f730539bb0d9466f61c2a3f017483c10901d3c6d` |
| `tests/indrev-v223-adv/results/legacy38-on-v221.json` | 28459 | `90f4033ffc04ab944760cd4720b75da055f5434614f9d6357f7a14f4aaed7f72` |
| `tests/indrev-v223-adv/results/legacy38-on-v221.log` | 531 | `4772c1288ae39023a79b39ddbdffc3ea66128c41f9900ddac4b147ae41ab5760` |
| `tests/indrev-v223-adv/results/legacy38-on-v223.json` | 28035 | `d308712d4c3135802f166245890a4e42b35dbb4450d47c8c82944abc2f0c984a` |
| `tests/indrev-v223-adv/results/legacy38-on-v223.log` | 127 | `02a90a7bd3aa85de77434f594807c2cbf962b22c958a163f7ca59f29d83c363a` |
| `tests/indrev-v223-adv/results/manifest-check-v22.json` | 1433 | `f3c7f343be358e1cecdd5b13a74686789fbe5c9a0533c0f94b1b21570f02a265` |
| `tests/indrev-v223-adv/results/manifest-check-v221.json` | 1198 | `9057163777516836c51356714677ab1f0eb2c2a6283cde7962cabeccce6fc0d1` |
| `tests/indrev-v223-adv/results/manifest-check-v222.json` | 1224 | `49f05638e02beeadae3c38f0b8d089e1b17fc9423a7b9d701066f71ee3362c04` |
| `tests/indrev-v223-adv/results/manifest-check-v223.json` | 192 | `a1288ac48603e895c0ad8ebefbd6f77e03daea7a8ccda63b6fdd06e37387230f` |
| `tests/indrev-v223-adv/results/mut-M1_columnar_round_eligibility.json` | 29405 | `756326c900ba22627608257f529fe9b2c0751e5e4552b71b6c40adba70ccee74` |
| `tests/indrev-v223-adv/results/mut-M2_merge_shift_inferred_from_cell_count.json` | 29057 | `bbe2f88762eb3d8ee535846555d3bede6f5f1959389d6b591e9dbcec99bc15a6` |
| `tests/indrev-v223-adv/results/mut-M3_withdrawal_own_title_event_type.json` | 30397 | `652937130edbe0ee81d23f953adf0ada726cd45119b878a6ca33a98afba741b0` |
| `tests/indrev-v223-adv/results/mut-M4_section_boundary_numbered_table_row.json` | 29352 | `c5aab7d87dc392a46db752050ecbae20b4ff166dd770bb032e3594fdd3b2f12e` |
| `tests/indrev-v223-adv/results/mut-M5_bond_role_section_attribution.json` | 29458 | `694d6ac856e8fcaf773c206f963aa5c8fc2b49ffffa890c5d31a2f46c57af784` |
| `tests/indrev-v223-adv/results/mut-M6_correction_fx_rebinding.json` | 29328 | `059336890e649736a86a0264f9e5a451105808bcc830bc4a882f0d633f7a4353` |
| `tests/indrev-v223-adv/results/mutation-recheck.json` | 1348 | `a578452706d95e80e1d253e3d34c0bb3708299836c1a67dc0523197879e74c88` |
| `tests/indrev-v223-adv/results/pos-controls-v223.json` | 7928 | `f85b9b56958d26031adb41352456154aa06aba21b8b82b06208783737a6d2a93` |
| `tests/indrev-v223-adv/results/pos-controls-v223.log` | 1667 | `a95bce4fb5f27891d4167aecf13aa93dc70f2a25c7e8d7d730eaf80bc2d31a6d` |
| `tests/indrev-v223-adv/results/producer-discrepancy.json` | 1743 | `dbe81974160705a0431d9dcefe97af6ceb72537096b3b2a5e696cec9b25fe71c` |
| `tests/indrev-v223-adv/results/product-d03-v221-structural-correction.test.ts.log` | 10465 | `977031e269f303cc64aadad0809f120a210997e260f3878d24ec1b2ee734e0c3` |
| `tests/indrev-v223-adv/results/product-d03-v222-structural-correction.test.ts.log` | 10940 | `584a7d9e2dce75572c56bfd267b30acdcbfb9d2a50231f174d2601bef4045c1b` |
| `tests/indrev-v223-adv/results/product-d03-v223-structural-correction.test.ts.log` | 11411 | `4c9c5cdb050d6aa3fb276c1fbcc94280be7bff76cf5cae6743b658619392f526` |
| `tests/indrev-v223-adv/results/product-dart-golden.test.mjs.log` | 383 | `447c9109cf253de21304c1ef4590178106abe0e4b69a79db17e7e94c2f34b847` |
| `tests/indrev-v223-adv/results/selftest-detection.json` | 2565 | `639817732a8891ab4f006c26abe5866173fb259069e7bb276d3744f97563a46a` |
| `tests/indrev-v223-adv/results/selftest-detection.log` | 1279 | `a9a33efff3356db5b1bea4c7a03c96cab3040c51723a7145cd97e9db7814b2a2` |
| `tests/indrev-v223-adv/results/transitions-mine.json` | 12306 | `849edf363ae60503d676b8194053506e059806843a59c8a071947ace09b459c9` |
| `tests/indrev-v223-adv/results/v223eval-on-v221.json` | 116303 | `1df3b69a39b9ddf66ecf3ae77cbe52175d0261a5dd69022b2d9ec91bb14b62d3` |
| `tests/indrev-v223-adv/results/v223eval-on-v221.log` | 11784 | `4edb7a90fb20858446f77d1ca4412b1051e9c84b20e5d7da615047a99706ba52` |
| `tests/indrev-v223-adv/results/v223eval-on-v222.json` | 98000 | `9de872330f61d51e790a09b7db226ed3fee2c5cb1a2b1d06544abc50234c0e93` |
| `tests/indrev-v223-adv/results/v223eval-on-v222.log` | 4501 | `04e5c5184ea7b7cd3ece5e6b3292317b06c2eddf99927cd979d52b26156f710e` |
| `tests/indrev-v223-adv/results/v223eval-on-v223.json` | 88349 | `a342b3da7cb093a843879ccf91382c87549a3410bee8f27065a14d9bd725ae2a` |
| `tests/indrev-v223-adv/results/v223eval-on-v223.log` | 574 | `10b16cbc5d36cfc1d61a614b601e16283f1ca94a51370a5e7d6bee34b33a8d83` |
| `tests/indrev-v223-adv/results/tools/cohort_one.mjs` | 1566 | `e08cc820e24aa39c03372106eba3c12340113dad7c9380e5f7f48227a529e989` |
| `tests/indrev-v223-adv/results/tools/exports.mjs` | 159 | `c9abd67dbca77e6784babb8219ca0f86b4d775749baee2ea87d9371fd193d512` |
| `tests/indrev-v223-adv/results/tools/final_manifest_check.mjs` | 875 | `f6c11b3f123cffb811f6b0e94145889c9f2e3a2b7948b5d2fc1bf5f5b65ebfa2` |
| `tests/indrev-v223-adv/results/tools/l5_verify.py` | 2828 | `a8374ac0244c1d506820cc9003139439b56a26387dd597a1b99dbaeb5f8e110e` |
| `tests/indrev-v223-adv/results/tools/manifest_check.mjs` | 1413 | `895590ffb97746d83560881bef825ad05518eb2ffefd93496cb79c32a23e1fd7` |
| `tests/indrev-v223-adv/results/tools/mutation-recheck.mjs` | 4887 | `25dd25615d99dcc8d4ab5628d93c1eccfe8ce4eb90bfbc20853522b9252b673b` |

## 4. 판정 요약

- 판정: **CONDITIONAL PASS** — BLOCKER 0 · MAJOR 3 · MINOR 6 · INFO 13.
- 신규 독립 적대 반례 40건(`tests/indrev-v223-adv/`): v2.2.3 **34 PASS / 6 FAIL** · v2.2.2 **19 PASS / 21 FAIL** · v2.2.1 **14 PASS / 26 FAIL**.
- MAJOR 3: REV223-M01(정정 FX 재결합 `indexOf` 첫 매치 → 1,509.9배 오환산, **v2.2.2→v2.2.3 신규 회귀**) · REV223-M02(타 사건 표제 어미 우회 → USD 오환산) · REV223-M03(IND-09 보강이 타 사건 라벨을 인정).
- 상세: `11-D03-V223-INDEPENDENT-REVIEW.md`.

