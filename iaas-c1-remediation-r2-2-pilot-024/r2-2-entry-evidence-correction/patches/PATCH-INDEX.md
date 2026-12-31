# patches/ — R2.2 누적 패치 색인 (베이스: R2.1 적용 뷰)

R2 원본 3폴더(78파일)와 R2.1 산출물(31파일)은 **읽기 전용, 무수정**이다. 이 폴더의 R2.2 패치는 `base_view`(R2.1 패치 적용 뷰의 sha256·bytes)를 고정하고, R2.1 적용 뷰 사본 위에 **누적 적용**된다(완전 교체 아님). 각 op는 `expected_old_canonical_sha256`으로 적용 전 값을 고정하며, 적용 결과는 `cumulative_applied_view.sha256/bytes`로 기록된다. `verify_r2_2_integrated.py`의 `A-07`(R2.1 뷰 재계산)과 `A-09`(R2.2 누적 뷰 재계산)가 매 실행 대조한다.

적용 순서:

```text
PILOT-022 R2 원본 (c90dbcaf…)
  -> PILOT-023 R2.1 PATCH-01~07 적용 뷰 (dd2727a0…)   [무변경 베이스]
  -> R2.2 PATCH-R2-2-01~03 누적 적용 (PILOT-024 게시)
  -> 최종 유효 적용 뷰 (cumulative_applied_view)
```

| 패치 | 베이스(R2.1 패치) | 대상 R2 원본 | 지적 | 핵심 delta | 적용 뷰 sha256(앞 16자) |
|---|---|---|---|---|---:|
| `PATCH-R2-2-01.json` | `PATCH-03` (`59c05e0a95f264a7…`) | `r2-a-sequence-ledger/contracts/c1-r2a-anchor-cadence-contract.json` | `C1R21-N02` | `/anchors/A2` 사유별 조건부 payload(무조건 `hash_chain_from_a1_head_ok: true` 제거·`NOT_APPLICABLE_BEFORE_A1`·대체 근거), `/a2_reason_payload_r2_2`, `/reobservation_vs_issuance_r2_2`, `/r2_2_correction` | `d53c94d01fd9a0f2` |
| `PATCH-R2-2-02.json` | `PATCH-04` (`9ce4eb1ff45ecb17…`) | `r2-a-sequence-ledger/contracts/c1-r2a-eligibility-separation-contract.json` | `C1R21-N01`, `C1R21-N03` | `/CONSUMPTION_ELIGIBLE` + `CONSUMPTION_FIRST_ENTRY_CONFIRMED`, `/DISPATCH_ELIGIBLE` + `PHASE2_FIRST_ENTRY_CONFIRMED`, `/atoms` 갱신(+2원소, S04-G1 순서 note), `/r2_2_eligibility_order`, `/r2_2_correction` | `567f317d8b3a1516` |
| `PATCH-R2-2-03.json` | `PATCH-06` (`ef6017b7fe54e242…`) | `r2-a-sequence-ledger/contracts/c1-r2a-single-execution-sequence.json` | `C1R21-N01`, `C1R21-N03`, `C1R21-N04` | `/single_sequence_rules` +SR-11~13, `/stages/3`(S04 최초 진입 확인 + 9단계 S04-G1a→G1b→소비 자격 평가 순서), `/stages/7`(S08 entry gate 3원소+actions), `/r2_2_correction` | `1ec521216f8461fa` |

- op 형식: `json_replace_pointer`(적용 전 값 canonical sha256 고정 후 교체), `json_add_pointer`(없을 때만 추가).
- 누적 적용: R2.1 패치와 R2.2 패치가 같은 객체(`/anchors/A2`, `/CONSUMPTION_ELIGIBLE`·`/DISPATCH_ELIGIBLE`·`/atoms`, `/single_sequence_rules`·`/stages/3`)를 순차 변경한다. R2.2 패치의 `expected_old_canonical_sha256`은 R2.1 적용 뷰의 값 기준이다.
- 적용은 사본(메모리)에서만 한다. 원본 파일 쓰기는 어떤 패치에도 없다.
