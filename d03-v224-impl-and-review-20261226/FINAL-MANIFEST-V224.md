# FINAL-MANIFEST-V224 — D-03 v2.2.4 독립 적대 재검수 최종 통합 상위 지문

- 생성: 2026-12-26 (Asia/Seoul) · 독립 검수(`🔍-d-03-v2-2-4-독립-적대-재검수`)
- 산출물 루트: `downloads/dart-main-d03-v224-impl-20261226/`
- 원칙: 기존 구현 산출물 500파일(`MANIFEST.md` 기준)과 참조 패키지·v2.2.3 이하 폴더·harness-v41·원본 `/workspace/dart` 는 **1바이트도 수정하지 않았다**. 아래 "신규 파일"만 이번 독립 검수가 추가했다.
- 기존 `MANIFEST.md` 검증(독립 재계산, 작업 후): **500/500 일치, mismatch 0, missing 0**(records 500 · ok 500 · bad 0). v2.2.3 `MANIFEST.md` **524/524** 일치.
- 이 파일은 구현자 `MANIFEST.md` 와 분리된 신규 파일이며, 기존 `MANIFEST.md` 자체의 SHA256 을 아래 참조 표에 기록한다.

## 1. 참조 지문 (기존 산출물 · 무수정 확인)

| 파일 | 바이트 | SHA256 |
|---|---:|---|
| `MANIFEST.md` | 63461 | `1f03f877659ca2c89f769bf084bf0809177a2bfa35272b861afc1c3dc4604920` |
| `SHA256SUMS.txt` | 54948 | `6423e91e713a1c6a1b1a60850afeb911da47771fefb8f6d9c2dea7930e32e989` |
| `00-EXEC-SUMMARY.md` | 6786 | `7e0e0d849c2a0a2bf3b7159febb9461a8068694b2e859131157896a1ba063d74` |
| `01-REF-VERIFY.md` | 3318 | `d98f7e92d85fa0608c17b6d637fea692207a39c9ca2fd049d2d28764e576f0f1` |
| `02-DIFF-AND-CHANGE-MAP.md` | 7611 | `139778287902f0ade8af706370d235eecd3713c3116ab7c3a53f5e1db0a43550` |
| `03-TEST-MATRIX-AND-REGRESSION.md` | 7928 | `2ad38db06001b49667d4f6e155046dadb1e39ac028dbf3178a4cd696ca655394` |
| `04-OPEN-CONTRACTS-AND-RISKS.md` | 5335 | `b02344e3642fc098f1443064fac3129825dcb3a6a7c1c8caf65adc5a9a633a77` |
| `changed-files.txt` | 2555 | `d9d1a92e6ca3842f29136e2b80437cfc69ab0124797f8275b3d3f1dfe8fc79f3` |
| `diffs/v223-to-v224.diff` | 51971 | `d45f3838362b73d76b0ff52e12f4a1dbfccb952652cc76139f7846e57e121b4e` |
| `diffs/v223-to-v224-test.diff` | 39584 | `9bc5780c7bf88da7b8ca91bbd056076fe4fc9c57505d4d0b656b367c65ba28f8` |
| `results/dist-sha256.txt` | 88 | `bbe18d74c01eb95a2a555f1ca44b21c443e747733fe6bba32f0110769291de6a` |
| `results/cohort33-v224-full.jsonl` | 292154 | `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` |
| `results/harness-v224-run.json` | 581010 | `636be64b1c5222687085fb7599bfeb49e7328a36fffd46d13513dca5265328c5` |
| `results/v223eval-on-v224.json` | 89263 | `26c85bca7908f04d5489e7f4b7aa0796f26ae25840383205ed7798f41e4e3c68` |
| `results/mutation-v224.json` | 3059 | `7deb06d26f06ee9e40c681d5bbd930f06bb7f5b10f9c8bba595d2287ad2b3a49` |
| `logs/tsc.log` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `logs/build.log` | 1579 | `9ceab1497a026caf0de47e01e337b2771de4a4a568566ce80cc768bf81fca7e1` |

## 2. 불변 외부 기준선 (독립 재계산)

| 대상 | SHA256 / 값 |
|---|---|
| v2.2.4 내 격리 빌드 dist (`dist/dart-bot/dart-client.mjs`) | `7469136d3d00d0d50abc47a798199fda52b64b23addb216d2c96ced33a734f52` (보고·내 빌드 일치) |
| v2.2.3 기준선 dist | `b4cd459b8579b59d8654e930444022b39a5c1a6763c26fa63b6588cc2dfb3d4f` (동결값·내 빌드 일치) |
| 참조 패키지 `downloads/d03-v224-external-reference-20261226/SHA256SUMS.txt` | 14/14 일치 (원문 첨부 11파일 토씨 동일) |
| harness-v41 `results/EXPECTATIONS.v41.json` | `418df5a7cc46641cb1fe9159739d33aae308080d822cf0806554ae2f6cf0a563` |
| 골든 기대 `dart/tests/fixtures/parse/expectations.json` | `b7e1c4baf6c37b48bf70cb27f5645a0c0a2929fdc9a44adf219f3539eb1ac424` |
| 골든 스냅샷 `dart/tests/fixtures/parse/structured-snapshot.json` | `a297d7689e74c0e7ba76d4c6a8f914b6c651f4b072be247179a707fca34a0ba8` |
| 원본 `/workspace/dart` HEAD | `2d06f5234018261301610ca72474a69fda299223` (git status `?? BLOCKED.md`·`?? reports/` 만) |
| v2.2.3 `MANIFEST.md` | 524/524 일치 |

## 3. 신규 파일 (이번 독립 검수 추가 · SHA256)

| 파일 | 바이트 | SHA256 |
|---|---:|---|
| `11-D03-V224-INDEPENDENT-REVIEW.md` | 51688 | `892d5408ef2a333f2c9ab7e688f4eeba70176bd3b1a43a81794af8d206dff1fb` |
| `tests/indrev-v224-adv/README.md` | 6914 | `796ab8cf5537fef73fe773ddbe35eae9eb718e23b91990d96731a1056c0dc9af` |
| `tests/indrev-v224-adv/adv-v224-cases.mjs` | 34734 | `d1a9e34ae808ad5757a7a279bf9a10bf477ea53a1a298c1cd581bdf3a4c685af` |
| `tests/indrev-v224-adv/adv-v224-evaluate.mjs` | 4329 | `aea232fccfaa9c87206c682c68d101d619e228792ce071dc24f94a5c2ba33cdd` |
| `tests/indrev-v224-adv/results/adv-indrev-v223.json` | 35132 | `a44485b2d9c9c1fdda48c760b2f6a5ce135787318e476f78dbfd4172b21a2965` |
| `tests/indrev-v224-adv/results/adv-indrev-v223.log` | 3696 | `d543ec004f8ae43b45ef4c6cfdc9ea5def75217c4c4cac2b9f4046c8e0c63ce8` |
| `tests/indrev-v224-adv/results/adv-indrev-v224.json` | 32171 | `656b04d49abebb36fee26090d048d2829f95c9b06c772d6c0d2acdd02860c1ba` |
| `tests/indrev-v224-adv/results/adv-indrev-v224.log` | 1025 | `f2b47abf717103ac522f5a001c2341ae6da869ed00369bf9b59b2a559ac7bf8c` |
| `tests/indrev-v224-adv/results/adv30-on-v224.json` | 20281 | `b43987466159bce2ec25da3ef23113d98d6ecb53f1fbf7f94f938f43b1826542` |
| `tests/indrev-v224-adv/results/adv41-on-v224.json` | 103437 | `11431ee7b181741148ade9bd6bfc31a3d409a1f75b83853b5d30cdb8e6df8eae` |
| `tests/indrev-v224-adv/results/cohort33-v224-indrev.jsonl` | 292154 | `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` |
| `tests/indrev-v224-adv/results/e224-on-v223.json` | 18822 | `e421825dce693ee74b04539b58258c8616b6d4f42faabde14a862fc34bdc366e` |
| `tests/indrev-v224-adv/results/e224-on-v223.log` | 2643 | `f7c2394d12cb8cfe02d136cd0fc14fe8d55a67f67adb6c4febdceb439cf654fc` |
| `tests/indrev-v224-adv/results/e224-on-v224.json` | 18711 | `829f600a47aa54c02c3c6e5fb32667dfed0bd2ad4f6fb6b0ba97efdc3f5acf28` |
| `tests/indrev-v224-adv/results/e224-on-v224.log` | 224 | `6bd74c79fbc66472c636ba00706f3e4ea209c9abdf3eeaf6cda9fe347df28b32` |
| `tests/indrev-v224-adv/results/enhanced222-on-v224.json` | 273839 | `5dd5783a879b713c267dc7525e9b3e661c23df736dc6fa908c9da552efea9a29` |
| `tests/indrev-v224-adv/results/full-node-test-v224.log` | 369357 | `e2383089c6385d116a46de3634d72cb4be209866e8bde276be503a407c3e8bef` |
| `tests/indrev-v224-adv/results/golden-corpus-v224.log` | 2883 | `70f9efa021670bcb43ceb6a02ba62b90f8bb6d8c2da9aa01c6898567045e7d43` |
| `tests/indrev-v224-adv/results/golden14.log` | 382 | `5b1715cdd245ee350caba5351d4debf7d28c6fff25df63ba04be87322572eebd` |
| `tests/indrev-v224-adv/results/harness-v224-run.json` | 581049 | `0ffc9bb2c458cbbb1e9d36b8557ed3eea5ebf0697b8179c21b8b2fd6403502d4` |
| `tests/indrev-v224-adv/results/integrity-indrev.json` | 1941 | `ec690869906be4e5758fcf67edc9619cc2525a30629d0fd33773229edc73081d` |
| `tests/indrev-v224-adv/results/legacy38-on-v224.json` | 27993 | `6ca8fd51706837f940dd602b197a4de2c045c624c5b76b160d3579aef35167b1` |
| `tests/indrev-v224-adv/results/mutation-recheck-indrev.json` | 5400 | `ec7f82691b28be95cb46fe9c97478d632bb1910f052338c2381ac256fc77e601` |
| `tests/indrev-v224-adv/results/mutation-result-implementer-script-in-my-copy.json` | 3065 | `d63cf72072288e0cfc11ae45c9dceddba08b549343847fa046029e126e0ca8e9` |
| `tests/indrev-v224-adv/results/mutation-run-my-copy.log` | 895 | `85a8aa09e8b8bff77068c96c4077b3e5522543fa559a7d4b390f9bf0a0a84b99` |
| `tests/indrev-v224-adv/results/product-115.log` | 36073 | `5aa50afe965ccd3a0355f468a89d327541d70def8e62f2353a37aec09b37fcfe` |
| `tests/indrev-v224-adv/results/ref-compare120.json` | 27574 | `485202c01f270ef3c393fe67db2934fb14fa79a28c7774029429a38f6c0999d1` |
| `tests/indrev-v224-adv/results/ref-probe-results.txt` | 1340 | `c9fd9e264fbccee4ddb9c44216c7115b3efba3d49ccbfb94c38e5da94512cb6a` |
| `tests/indrev-v224-adv/results/ref-test.log` | 5144 | `52032c4cd0d754e9e721b33ac81f3309bb338beb9f3754a3db1438cf799e84d8` |
| `tests/indrev-v224-adv/results/transitions-v223-v224-indrev.json` | 1058 | `dee0c4b6c9931ee4338b0abdc3f0365ded5f68da1003b083a4afda6436adfd20` |
| `tests/indrev-v224-adv/results/tsc-ref.log` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `tests/indrev-v224-adv/results/v223eval-on-v224.json` | 89265 | `453a43d5465e9b26bf1374d90954ceb799deb23863d339a39553cae93bdca9ee` |
| `tests/indrev-v224-adv/results/v223eval-on-v224.log` | 964 | `e97b6f0fea2f4f890ff1a983a2cce33f5df580f4d88a576dd87f4c8fd81c0a46` |
| `tests/indrev-v224-adv/run-adv-v224.mjs` | 1917 | `b1ae401bdfe33f5deb0b22dc2e2f4fe7f0bc443aee65f9adc2892b72592d9271` |

## 4. 판정 요약

- 판정: **CONDITIONAL PASS** — BLOCKER 0 · MAJOR 6 · MINOR 8 · INFO 12.
- 신규 독립 적대 반례 35건(`tests/indrev-v224-adv/`): v2.2.4 **28 PASS / 7 FAIL** · v2.2.3 **10 PASS / 25 FAIL** (fail→pass 20 · pass→fail 2 · fail→fail 5 · pass→pass 8).
- MAJOR 6: REV224-M01(정정 라벨 `권면총액` 조기 매치 → v2.2.3 이 적용하던 정정 유실, **신규 회귀**) · REV224-M02(HTML→텍스트 좌표 대소문자 의존 → 소문자 `<tr>` 정정표 1509.9배 환산) · REV224-M03(P08 숫자 부분 문자열 근거 미구현 → 표지 금액 2배 교체) · REV224-M04(E224-P02 FAIL — ACODE 우회 차단 미구현) · REV224-M05(라벨-값 단독 대상자 무조건 총액 — R06 우회) · REV224-M06(P06·P07·P09 미구현·잔여로 승인 범위 미완).
- 충돌 6건: 전부 v2.2.4 가 계약상 옳음(기존 기대 정정 승인 권고 — #114/#115·V223-46/47 원문 99B 보존, V223-34·IND223-25·#102 §06 B05 경합 null).
- 변이 미검출 4종(M1·M5·M9·M10): 구현자 스크립트 6/10 재현, 내 강화 픽스처 4종에서 4종 모두 검출 확인.
- 상세: `11-D03-V224-INDEPENDENT-REVIEW.md`.
