# FINAL-MANIFEST-V221 — D-03 v2.2.1 독립 적대 재검수 최종 통합 상위 지문

- 생성: 2026-12-26 (Asia/Seoul) · 독립 검수(`🔍-d-03-v2-2-1-독립-적대-재검수`)
- 산출물 루트: `downloads/dart-main-d03-v221-impl-20261225/`
- 원칙: 기존 구현 산출물 495파일(`MANIFEST.md` 기준)과 v2.2·v2.1·harness-v41·원본 `/workspace/dart` 는 **1바이트도 수정하지 않았다**. 아래 "신규 파일"만 이번 독립 검수가 추가했다.
- 기존 `MANIFEST.md` 검증(독립 재계산, 작업 후): **495/495 일치, mismatch 0, missing 0**, on-disk 미기재 1개는 `MANIFEST.md` 자신.
- 이 파일은 구현자 `MANIFEST.md` 와 분리된 신규 파일이며, 기존 `MANIFEST.md` 자체의 SHA256 을 아래 참조 표에 기록한다.

## 1. 참조 지문 (기존 산출물 · 무수정 확인)

| 파일 | 바이트 | SHA256 |
|---|---:|---|
| `MANIFEST.md` | 63114 | `796d0c0ddc4a48852b8e11c343fb5ce47ba8c914087425e9ce10616ea15c9579` |
| `00-D03-V221-IMPL-REPORT.md` | 21274 | `94df13fe4592f530046436c3a22b27ad93329c4adfd2b3b27f1a0b5aa625c05b` |
| `01-CONTRACT-COVERAGE-MATRIX.md` | 16535 | `dd572a616241b753b0832a96a0e8a96e20b5b470be8601517c4864e959903c77` |
| `02-SELF-REVIEW-SAFETY-CLASSIFICATION.md` | 5459 | `15fb939ae834eeacfe597afb2c90bec6a05e0757228c2ffa746b4b9e1772bfc5` |
| `03-TRANSITION-TABLE-v21-v22-v221.md` | 5158 | `bba0fa0e6218a9826feaedb74ce123bb53c2f9614859389b302115dc980e8ab4` |
| `04-ERRATA-V22-REPORTS.md` | 4380 | `62b1ae47abc227bdd92b50365ffaba574169e0d6b70af52372991f4c2459d49e` |
| `changed-files.txt` | 580 | `b028d77077fab3f6e195b3609403f8856507cf8dd4c4dd84fbaae07ffe5c7e88` |
| `diffs/v22-to-v221.diff` | 95310 | `7549ace0336c32e137baa9fc0ac8e6aad4dc7730249707d8cfe840b5f3a6d19e` |
| `diffs/v22-to-v221-test.diff` | 27150 | `2e0cf9cb328e3ec1b247d3d6454c0a6cfa035754b73bd7552ac27bc132cd93dd` |
| `diffs/v21-to-v221.diff` | 131241 | `5fbd14695c9e715717c97743a615944ab14935b5252c83e0c1ecb578a0a62a40` |
| `results/dist-sha256.txt` | 151 | `ffc2b77fe5ff47a4848753f8c79c26358d681b18a49c1ae803d3f8025d1044bb` |
| `results/harness-v221-run.json` | 581129 | `7382861584f4cbac1a772a4c20d79c728c13b9035085deacd87b2b3086793fde` |
| `results/adv30-v221.json` | 20257 | `e532b1768a37b45a40c0a506386ca5375a83a4c698aef9878b86efaedba44bb6` |
| `logs/full-node-test.log` | 368466 | `b74db56e4a23c63b77ec2fbe71ae220efd9dea094d7726b7662022e986657ad9` |

## 2. 불변 외부 기준선 (독립 재계산)

| 대상 | SHA256 / 값 |
|---|---|
| v2.2.1 내 격리 빌드 dist (`dist/dart-bot/dart-client.mjs`) | `822f2757d088bfb2b322983ce3d415e800912b337243c4cc97a93790c54c7621` (보고값과 일치) |
| v2.2 기준선 dist | `5f3cee52df9f7608811230f36943d36af8ba41b1128847b540b4e70f9b5d3ff3` |
| v2.1 기준선 dist | `f7bb25f679de2619a617f8cd1e7708971da9b383c968d4d252471d5fbf727904` |
| harness-v41 `results/EXPECTATIONS.v41.json` | `418df5a7cc46641cb1fe9159739d33aae308080d822cf0806554ae2f6cf0a563` |
| 원본 `/workspace/dart` HEAD | `2d06f5234018261301610ca72474a69fda299223` (git diff 0) |




## 3. 신규 파일 (독립 검수 추가 — 11- 보고서 + tests/indrev-v221-adv/ + 본 파일)

| 파일 | 바이트 | SHA256 |
|---|---:|---|
| `11-D03-V221-INDEPENDENT-REVIEW.md` | 44709 | `8710344c79d8851c82d34fd57d4306fcc22a0918516a4a56d04e1c22ae6edbec` |
| `tests/indrev-v221-adv/adv-cases.mjs` | 29428 | `e85de582e31f601ba41d7dfb47d1d265657b16e852be06813d0fdb7980544d7c` |
| `tests/indrev-v221-adv/adv-evaluate.mjs` | 4803 | `16d6fe13b35e69de1c650defad9f02ae92ff348ffa797a90ea0ff52bac896665` |
| `tests/indrev-v221-adv/README.md` | 4365 | `29e8f1600043b2e8cd917c3b4280a74dd9bf79be4b0f2e6a3da40b50e1c42424` |
| `tests/indrev-v221-adv/results/adv-indrev-v21.json` | 34243 | `d7a90e99f02d5a44690fb9fe84dfd4880e6359200e5fb9c68a9bf04e55beab59` |
| `tests/indrev-v221-adv/results/adv-indrev-v21.log` | 2413 | `8cee9aa542961e2658f283ad052fa13adc9a91542682d8cd6b362c08a5becd48` |
| `tests/indrev-v221-adv/results/adv-indrev-v22.json` | 30216 | `af4e4093ffa55f18437c9c21510744981690fc904f44c747cd99a81012a23fff` |
| `tests/indrev-v221-adv/results/adv-indrev-v22.log` | 2207 | `8ac1fbf250920e0c2b3e6efc021c02c691b6b73f46771ab7f0093e4f0bd215ae` |
| `tests/indrev-v221-adv/results/adv-indrev-v221.json` | 28451 | `48c552808157269ce8467a4784dcede1b1556680232e5ede2af62c007593fa31` |
| `tests/indrev-v221-adv/results/adv-indrev-v221.log` | 531 | `4772c1288ae39023a79b39ddbdffc3ea66128c41f9900ddac4b147ae41ab5760` |
| `tests/indrev-v221-adv/results/adv30-mine-v21.json` | 23513 | `e156c00a2f45d6a188c9c5fef33ef4d047905280c159cc321730697d8b9e8930` |
| `tests/indrev-v221-adv/results/adv30-mine-v21.log` | 2591 | `221f07bc36210f686099ade5d75eaa609a5b91c609762f734fc60a69858488dd` |
| `tests/indrev-v221-adv/results/adv30-mine-v22.json` | 21803 | `15dc81b11bae18fb3238bf70cc1c113dda4227d6b62616e3ffc20294ebea3679` |
| `tests/indrev-v221-adv/results/adv30-mine-v22.log` | 1631 | `1e2f0e487a22bf805b2c0e1e3795568ab5fc1567e12fe04904806911e6f5c9f5` |
| `tests/indrev-v221-adv/results/adv30-mine-v221.json` | 20323 | `25cfaefa853a04f60f8606172fef237cf0460596dd4e11bea8186d8020498e11` |
| `tests/indrev-v221-adv/results/adv30-mine-v221.log` | 112 | `24a5dc4efb76f4accd7588e466434076a586dc0bdc420169eb63aec5bdfaa93c` |
| `tests/indrev-v221-adv/results/build-v21.log` | 1579 | `ff8d803778a370a029dc78e016575cd0351fb928971bf0d037b36e8f8c2ae391` |
| `tests/indrev-v221-adv/results/build-v22.log` | 1579 | `f3d2be2c53ba28ee8cf7742f32fa3ffc24958721bd2f26e32f1298d7a359ff86` |
| `tests/indrev-v221-adv/results/build-v221.log` | 1579 | `f748a977f374644692ece0804a5a4ce49625422e1796d36d94c695cc7fbd55fd` |
| `tests/indrev-v221-adv/results/ce14-matrix.json` | 14928 | `2ad3ad9cbc86b6ca56556d4a96afb05407723438cada756ce853466f4c37885d` |
| `tests/indrev-v221-adv/results/ce14-matrix.log` | 4178 | `9073008ced144ec4c184a04f8dfa30bda1be20a929dc9077f8b781569564563a` |
| `tests/indrev-v221-adv/results/cohort-mine.jsonl` | 204177 | `c6c6a586c11535985f021381d99bb8fadea439da3a1b476081a3e98263c21d1e` |
| `tests/indrev-v221-adv/results/cohort-structured-diff-summary.json` | 5070 | `b059bdcbb3f1be9665c445950237e7452b5a33b6d4ed81889958fc646f73a9bc` |
| `tests/indrev-v221-adv/results/cohort-structured-diff.jsonl` | 5881 | `aa0436ea7e995bc6941c2a514744ad47b54e09258c0d4eeb22c670957e881dc5` |
| `tests/indrev-v221-adv/results/commands.txt` | 4983 | `be9e1b99b857415d5fe61e30ccb79d0acafde3d35aa0523ac4500d674ea7271e` |
| `tests/indrev-v221-adv/results/d03-v221-product-test.log` | 10486 | `03ed4e8040d20a3af62ac5a63835c5d50d636ad2d0e916a78976d776d7f14642` |
| `tests/indrev-v221-adv/results/fails-v22.json` | 2579 | `fe9c9804ddb63e82b6abda3ec25cb505d8b4768b1d18a1cbc5380b3f582ed810` |
| `tests/indrev-v221-adv/results/fails-v221-impl-log.json` | 2579 | `fe9c9804ddb63e82b6abda3ec25cb505d8b4768b1d18a1cbc5380b3f582ed810` |
| `tests/indrev-v221-adv/results/fails-v221.json` | 2579 | `fe9c9804ddb63e82b6abda3ec25cb505d8b4768b1d18a1cbc5380b3f582ed810` |
| `tests/indrev-v221-adv/results/full-node-test-v22.log` | 370244 | `5e0905c3c26a85194f72caabf2b0bba16ac0e2d2243d72a36a52df2e65da226c` |
| `tests/indrev-v221-adv/results/full-node-test-v221.log` | 369315 | `533b83581be0dd94445e3ef87cc959e33d771bcefb64ea8a3a8dff3f373d4110` |
| `tests/indrev-v221-adv/results/harness-run.log` | 24167 | `6965e3b166ffbfdd81953d2a46975d328a09d5a422a7631930b507609a591f8e` |
| `tests/indrev-v221-adv/results/harness-v221-run.json` | 581091 | `ab088edfccff567e1634f66f30c139b538909223356f89753207650de50ccd74` |
| `tests/indrev-v221-adv/results/integrity-manifest-check.txt` | 135 | `19622ea1f4165bb034cd247a2c44ede7ecb8f2a5bb0951d4b323b978efcbf740` |
| `tests/indrev-v221-adv/results/pos-controls.json` | 7928 | `4443edeaa0df73335ee282ab04e65c3d83a5c89317ca27237fc3c499bc648f4a` |
| `tests/indrev-v221-adv/results/pos-controls.log` | 1659 | `0ef907b9c00526e013bab81b84dd8d466119aadc3abd4a3019a5dd6642662a00` |
| `tests/indrev-v221-adv/results/tsc.log` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `tests/indrev-v221-adv/run-adv.mjs` | 1584 | `ad4adf66617642da2047beaebb68f1d64298a210f741112e66fc87ceb91d4663` |
| `tests/indrev-v221-adv/SHA256SUMS.txt` | 3482 | `64ce831189f04ca08df1860d35a937a9f6b544988e76183ea74108e62176d7ae` |

- 신규 파일 수: 40 (위 표 39개 + 본 `FINAL-MANIFEST-V221.md` 자신).
- `tests/indrev-v221-adv/SHA256SUMS.txt` 는 그 폴더 파일(자기 자신 제외) 37개를 검증한다.
- 판정: **CONDITIONAL PASS** — BLOCKER 0 · MAJOR 2(REV221-M01 J1 통화 경계 정규식 결함, REV221-M02 J5 철회 사유 소실) · MINOR 2 · INFO 8. 상세는 `11-D03-V221-INDEPENDENT-REVIEW.md`.
