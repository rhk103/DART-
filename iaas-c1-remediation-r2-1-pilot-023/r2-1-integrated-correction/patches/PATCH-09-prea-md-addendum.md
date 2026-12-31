# PATCH-09 — PRE-A 체크리스트 MD 부록: R2.1 활성 시점·#27 증거 정의 (C1R2-N06, C1R2-N05)

| 항목 | 값 |
|---|---|
| 대상 원본(읽기 전용, 무수정) | `downloads/iaas-c1-r2-c-manifest-prea-20261231/01-PRE-A-28-CHECKLIST-R2.md` (400줄, 66,743 B, sha256 `fdd66efa532ee9ceb7d98f1e04315ecd5f07af58431e6da2d8b54970e28b1c21`) |
| 대상 행 | L396~L400 뒤(문서 끝)에 §5 부록 추가 |
| 연결 지적 | C1R2-N06 (High), C1R2-N05 (High) |
| 확인 결과 | R2-C MD에는 소비 전 재검증 지시 문구가 **없다**(JSON `c1_execution_environment_revalidation` 객체와 manifest `measurement_phase`에만 잔존). 따라서 MD는 교체하지 않고, JSON 정정과 같은 "현재 유효 시점"을 MD에서도 명시하는 부록만 추가한다. |

## 추가할 MD 부록 (그대로 붙일 원문)

```markdown
## 5. R2.1 활성 시점 정정 부록 (C1R2-N06 · C1R2-N05) — CURRENT

이 부록은 위 §1~§4의 R2-C 본문을 대체하지 않고, 실행 시점에 적용되는 **현재 유효 계약**을 명시한다.

- 활성 시퀀스: `C1-R2A-SEQ-1` — **S06 승인 소비 → S07 HK A1 → S08 VM-2 실제 환경 재검증(RV-30) → DISPATCH_ELIGIBLE → S09/S10 제품 시작 절차**
- `C1_EXECUTION_ENVIRONMENT_REVALIDATION`의 위치는 **S08**이다. 소비 전(원장 소비 이전) 재검증은 수행하지 않는다.
- VM-1은 제품 입력·출력 슬롯을 접촉하지 않으며(`VM1_PRODUCT_INPUT_ACCESS_REQUIRED=false`), VM-1의 측정은 VM-2 재검증을 대신하지 않는다.
- S08 재검증 불일치 시: `approval_consumed=true` 보존 · `approval_reuse_allowed=false` · `automatic_retry=false` · `product_started=false` · `execution=BLOCKED` · 계획 `AUTHORIZED→BLOCKED`(만료·철회는 `ABORTED`) · HK 보고 · 새 시도는 새 HK-D7 승인.
- 의미 불변조건: `ACTIVE_EXECUTION_PRE_CONSUME_INPUT_MEASUREMENT=0` · `ACTIVE_VM2_REVALIDATION_BEFORE_CONSUMPTION=0` · `VM1_PRODUCT_INPUT_ACCESS_REQUIRED=false` · `VM2_REVALIDATION_STAGE=S08` · `S08_FAILURE_PRESERVES_CONSUMPTION=true` · `ACTIVE_SEQUENCE_ID=C1-R2A-SEQ-1`.
- PRE-A #27(`TR-GATE-05-PR-02`, `pre_a_item_27_measurement`)의 증거는 **발급 전 정책 검증**(조직·저장소 권한 인벤토리, workflow permissions 선언 대조, 발급 통제·발급 주체 분리, 허용 범위 정책 대조, 후보 자격 격리 구조)으로 한정한다. 실제 발급 자격의 실효 권한 검증은 HK-D7 이후·S04 이전 **S04-G1** 게이트(별도 증거 `ES04-01~05`)다. #27은 실제 발급 자격이 없는 상태를 충족으로 간주하지 않는다(현재 상태 `NOT_RUN` 유지).
- 정본 계약: `iaas-c1-r2-1-integrated-correction-20261231/contracts/c1-r2-1-s08-timing-unification-contract.json` · `c1-r2-1-credential-lifecycle-and-pre-a-27-contract.json`
- 상태 불변: `approval_issued=false` · `real_execution_layer_ready=false` · `pre_a=NOT_RUN` · `hk_d7=NOT_ISSUED` · `real_product_663=NOT_RUN` · `execution=BLOCKED` · `d03_isolated=true` · `d03_mixed=false` · `iaas_only=true`
```

## JSON 정합

- JSON 쪽 같은 내용은 `PATCH-01`(PRE-A JSON `c1_execution_environment_revalidation` 교체 + `semantic_invariants` 6종 추가 + `r2_1_correction`)으로 적용된다.
- MD 부록의 문구와 JSON 교체 객체의 `position`·`on_mismatch`·`revalidation_stage`가 같다(V-N06-03·V-N06-07로 대조).
