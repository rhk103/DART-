# 02 — R2.3 유효 산출물 대응표 (검사기 · 입력 · 계약 · fixture)

이 문서는 Round 5 Reply §17.7이 요구한 **서로 다른 버전의 검사기·fixture 혼용 방지 대응표**다. PILOT-025(R2.3)의 유효 검사기·계약·입력·fixture는 아래 핀 하나로 고정된다. 상위 `SHA256SUMS.txt`는 `sha256sum -c`로 전 파일을 대조한다.

## 1. 유효 검사기 (단일)

| 역할 | 파일 | sha256 | bytes |
|---|---|---|---:|
| R2.3 통합 검사기(유효) | `verify_r2_3_integrated.py` | `2533fed7cd6c77330bdbbea11f16fa6b7483c53ef8b3eb31b503caf2a51b6123` | 234317 |
| R5-CE 단독 실행 | `run_r5_ce_state_evaluation.py` | 아래 SHA256SUMS | — |

- `verify_r2_3_integrated.py`가 유효 검사기다. R2.2 `verify_r2_2_integrated.py`는 **읽기 전용 결함 재현(음성 대조)용으로만 import**하며 판정에는 쓰지 않는다. R2.1 `verify_r2_1_integrated.py`는 회귀 재실행(임시 사본)에만 쓴다.

## 2. 유효 계약 (R2.3 계약 4종 + 색인)

| 지적 | 계약 파일 | sha256 |
|---|---|---|
| C1R22-N01 | `contracts/c1-r2-3-state-input-completeness-contract.json` | `b75c87f3cd26da742dc2140594e0dd7eafab3f67278b42f12e6deae25be988a1` |
| C1R22-N02 | `contracts/c1-r2-3-connected-synthetic-path-contract.json` | `33f83b6f8379eab54b9e86152ba5dd5f939333b459082ef4a8a505a8a6a6e43f` |
| C1R22-N03·N05 | `contracts/c1-r2-3-anchor-prefinal-receipt-ledger-binding-contract.json` | `52dc8bd245859e6b1d58605947b974ad89119ede123362c7ee1da7386fea9c1e` |
| C1R22-N04 | `contracts/c1-r2-3-es04-verification-state-contract.json` | `299299f219a4fbcc950022ad2756667abc6357a996e843fa14c7d11f5a00dbbe` |
| 색인 | `contracts/c1-r2-3-contract-index.json` | `5eb9733ec99ce107c78e799d4d9fc419dff838096dffe3ffedc92146f5a35e02` |

- R2.2 계약 4종(읽기 전용, `PILOT-024`)은 R2.3 계약의 `supersedes.r2_2_contract.sha256`이 가리키며 **변경하지 않았다**. R2.2 계약의 유지 절(예: `a2_common_required`, `reason_required_payload.FIRST_DISPATCH_FIXED/CANDIDATE_PROGRESS/RECOVERY_RESOLUTION`, `first_entry_proof`, `s04_g1_evidence_ids`, `s08_required_elements`)은 R2.3 계약이 그대로 계승한다.

## 3. 유효 패치 (누적)

| 패치 | sha256 | 베이스 | 누적 적용 뷰 sha256 | B |
|---|---|---|---|---:|
| `patches/PATCH-R2-3-01.json` | `3c317db2e17eccda4ca7c0ef19c008f6c19513ab72f89cc34a841400c3084b65` | R2.2 `PATCH-R2-2-02` 적용 뷰 `567f317d8b3a1516ef26cd2feb63458529fd9212cd6164e95fa6fc97800a09f7` | `be89bf9ef9ce80f306ddda83b4ed22804bd4711265823b926ec44f44a7303fed` | 25,157 |

적용 순서: PILOT-022 R2 원본 → PILOT-023 R2.1 PATCH-01~07 적용 뷰 → PILOT-024 R2.2 PATCH-R2-2-01~03 누적 적용 뷰 → **PILOT-025 R2.3 PATCH-R2-3-01 누적 적용 뷰**.

## 4. 유효 fixture · 입력

| 파일 | sha256 | 용도 |
|---|---|---|
| `fixtures/fixture-connected-normal-path.json` | `874421b3b8bbb9e12a11422c045336158f892491952351a8ef846f9ab84a1e77` | R5-CE-03·05·06 연결 경로 |
| `fixtures/fixture-pre-final-acceptance-r2-3.json` | `32c694bee07415d2c6b9c1669aed8e8846826e2cb17930e4ca94d0fd75850a82` | R5-CE-07·08·09 (정정 양성) |
| `fixtures/fixture-anchor-reobservation-r2-3.json` | `5b61cca1ddc09c8fed590435becf5a39785de9f2aeb91e467d2b193c21a3291a` | R5-CE-10 (정정 양성) |
| `evidence/r5-ce-inputs.json` | `e901f9e93fcf4362c397f8d077dc66a72ac2ea59335eceb3b1f011aa1984a0d2` | R5-CE-01~10 입력·기대 |
| `evidence/r4-ce-inputs-r2-3.json` | `8340e1a0c989454a7650c79a359a5192597c93bcc8bc16c3658222157a0e7272` | R4-CE 재검증 입력 |

**음성 대조로 보존하는 R2.2 게시 원문(읽기 전용, 무변경)**

| 파일 | 용도 |
|---|---|
| `downloads/iaas-c1-r2-2-entry-evidence-correction-20261231/fixtures/fixture-pre-final-acceptance.json` | R5-CE-07(기존 앵커 3·next_seq 4·RESULT_CAPTURED) |
| `downloads/iaas-c1-r2-2-entry-evidence-correction-20261231/fixtures/fixture-anchor-reobservation.json` | ledger_instance_id 부재 재열람 |
| `downloads/iaas-c1-r2-2-entry-evidence-correction-20261231/fixtures/fixture-recovery-resolution-pre-a1.json` 등 3종 | R4-CE-03·04·05 계승 검증 |
| `downloads/iaas-c1-r2-2-entry-evidence-correction-20261231/evidence/entry-state-inputs-r4-ce.json` | R4-CE-02 R2.2 입력·R4-CE-05 존재-only 양성(음성 대조) |

## 5. 재실행 방법 (원본 보호)

```text
# 1) 기본 출력으로 재실행 (결과 파일 시각이 바뀌므로 게시 전 원본 폴더에서는 지양)
python3 verify_r2_3_integrated.py --out /tmp/r23-result.json

# 2) R5-CE 단독 재실행
python3 run_r5_ce_state_evaluation.py /tmp/r23-r5.json

# 3) 체크섬 대조
sha256sum -c SHA256SUMS.txt
```

- R2.1·R2.2 회귀 검사(H-01·H-02)는 각 산출물을 **임시 사본**으로 복사해 실행하므로 원본 폴더를 수정하지 않는다.
- R2.2 검사기 import 시 `sys.dont_write_bytecode=True`로 바이트코드 캐시를 만들지 않는다.
- 게시 후 검증: 커밋 고정 raw URL의 각 파일 sha256을 이 표·`SHA256SUMS.txt`와 대조한다.
