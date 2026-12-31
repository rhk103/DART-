# patches/ — R2 원본 대비 delta 명세 색인 (R2.1)

R2 원본 3폴더(78파일)는 **읽기 전용, 무수정**이다. 이 폴더의 JSON 패치는 `target_original.sha256`과 op별 `expected_old_canonical_sha256`으로 대상을 고정하고, 적용 결과(`applied_view.sha256/bytes`)를 기록한다. `verify_r2_1_integrated.py`가 매 실행마다 원본 해시 일치·적용 뷰 해시 일치를 재계산해 대조한다(검사 `A-07`).

| 패치 | 대상 R2 원본 | 지적 | 핵심 delta | 적용 뷰 sha256(앞 16자) |
|---|---|---|---|---|
| `PATCH-01.json` | `r2-c-manifest-prea/01-PRE-A-28-CHECKLIST-R2.json` L1272-1294 | C1R2-N06 | `c1_execution_environment_revalidation` 교체(S08 시점·S08 실패 보존), `semantic_invariants` +6, `r2_1_correction` | `379e1bd9ad70f152` |
| `PATCH-02.json` | `r2-c-manifest-prea/execution-input-manifest.json` | C1R2-N06 | `entries[*].measurement_phase` 445건 → `PRE-A + S08_EXECUTION_VM_REVALIDATION + POST`, `measurement_phase_contract_r2_1` | `e339ebc3d0cb7a7d` |
| `PATCH-03.json` | `r2-a-sequence-ledger/contracts/c1-r2a-anchor-cadence-contract.json` | C1R2-N03·N01 | AC-02/03 개정·AC-08~10, A1/A2/A3 `anchor_seq` 고정값 제거, A2 사유별 사전조건, 선택 고정점 | `59c05e0a95f264a7` |
| `PATCH-04.json` | `r2-a-sequence-ledger/contracts/c1-r2a-eligibility-separation-contract.json` | C1R2-N02·N01·N05 | `PRODUCT_START_ALLOWED` 정정(GO_INVARIANTS_VERIFIED 제거), `GO_RELEASE_ALLOWED`·`GO_RECORD_ACCEPTED` 추가, CONSUMPTION/DISPATCH 원소 추가 | `9ce4eb1ff45ecb17` |
| `PATCH-05.json` | `r2-a-sequence-ledger/contracts/c1-r2a-candidate-go-and-parent-invariants-contract.json` | C1R2-N02 | 후보 4단계 순서(사전→fork→RUNNING→GO_RELEASE→GO→GO_SENT→사후), 후보 1 S09 단일 지점, CG-11/12, CHK-CG-09~11, INV-P11/12 | `194b83fba48f7c83` |
| `PATCH-06.json` | `r2-a-sequence-ledger/contracts/c1-r2a-single-execution-sequence.json` | C1R2-N02·N01·N05 | S09=후보 1 Eligibility·Dispatch 완료, S10=후보 1 Running부터, S04/S05 진입 조건 | `ef6017b7fe54e242` |
| `PATCH-07.json` | `r2-b-auth-binding/contracts/c1-approval-and-authority-boundary.json` | C1R2-N04·N05 | 자격 범위 그룹·균일 권한·4단계 수명주기 연결 | `73a71a8b65672fdf` |
| `PATCH-08-r2b-design-wording.md` | `r2-b-auth-binding/00-R2-B-AUTH-BINDING-DESIGN.md` L125 | C1R2-N04 | "하나의 저장소 범위" → "하나의 명시적 저장소 범위 그룹" (+HK Reader 2저장소 문장) | MD 명세 |
| `PATCH-09-prea-md-addendum.md` | `r2-c-manifest-prea/01-PRE-A-28-CHECKLIST-R2.md` 끝 | C1R2-N06·N05 | §5 R2.1 활성 시점 부록 | MD 명세 |
| `PATCH-10-r2a-design-md.md` | `r2-a-sequence-ledger/00-C1-R2-A-SEQUENCE-AND-LEDGER-CLOSURE.md` | C1R2-N02·N03·N01 | L104·L133-141·L147·L266-270·A2 행·최신성 절 교체 명세 | MD 명세 |

- JSON 패치 op 형식: `json_replace_pointer`(대상 값 canonical sha256 고정 후 교체), `json_add_pointer`(기존에 없을 때만 추가), `json_replace_all_field`(리스트 필드 전수 교체 + 기대 건수 고정).
- 과거 문구 인용은 패치 문서·`03-DIFF-SUMMARY-…`에만 `HISTORICAL` 문맥으로 두며, R2.1 계약·패치 적용 뷰의 활성 문구에는 남기지 않는다(`G-01`~`G-03`).
- 적용은 원본 사본(메모리)에서만 한다. 원본 파일 쓰기는 어떤 패치에도 없다.
