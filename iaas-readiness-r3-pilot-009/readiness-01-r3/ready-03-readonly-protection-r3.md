# READY-03-R1 — 동결 원본 보호와 `ELR1-F07-G1` 판정 기준 (`OBS-01` 해소)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01-R1` (R1-C)
- 대응 관측: `RDR1-OBS-01` — "OS 강제 요구와 L0+L1+L2 대체 제안 충돌 → G1 판정 기준 명확화 필수"
- 기존 문서 `ready-03-readonly-protection.md`(19파일, 무수정)를 대체하지 않고 R1 판정 기준을 명시한다.

## 1. 핵심 판정 (OBS-01 해소)

1. **G1 원문은 OS 수준 읽기 전용 강제(L3) 입증을 요구한다.** `L0+L1+L2` 는 G1 원문 요구와 **자동 동등 인정하지 않는다**.
2. `L0`(전수 SHA-256 대조) · `L1`(`chmod a-w`, 같은 uid 가 되돌릴 수 있는 협조적 장벽) · `L2`(PEP 578 audit hook 쓰기 거부; 동결 원본은 동결 폴더 쓰기 open 을 `PermissionError` 로 거부)는 **defense-in-depth** 로 명시한다.
3. **OS 강제 미실측은 `UNCONFIRMED`** 로 유지한다. 실행자 호스트에서 PRE_EXEC 에 L3 가능성을 실측하기 전까지 `ELR1-F07-G1` 은 `UNCONFIRMED` 이다. 실측 결과가 불가이면 `UNSUPPORTED_MEASURED` 로 기록한다(0 이나 PASS 로 승격하지 않는다).
4. **hk 의 위험 수용 결정과 기술 PASS 를 엄격히 분리한다.** hk 가 "L0+L1+L2 로 위험을 수용한다"를 결정하더라도 그것은 **위험 수용 기록**이며 G1 의 기술적 OS 강제 입증 PASS 가 아니다. 승인 후보의 `os_readonly_enforcement` 는 다음을 고정한다:
   - `status: "UNCONFIRMED"`, `measured: false`, `os_readonly_enforcement_verified: false`
   - `l0_l1_l2_defense_in_depth_only: true`, `l0_l1_l2_equivalent_to_l3: false`
   - `hk_risk_acceptance_separate_from_technical_pass: true`, `hk_risk_acceptance_equals_technical_pass: false`
   - 기계 검증(RR-40)은 위 값이 바뀌거나 OS 강제 PASS 를 근거 없이 표시하면 `OS_ENFORCEMENT_CLAIM_BLOCKED` 로 거부한다.

## 2. 계층별 판정 의미

| 계층 | 강도 | R1 에서의 의미 |
|---|---|---|
| L0 전수 SHA-256 대조(361+26) | 탐지 | 필수. 전후 `aggregate` 동일·changed/missing/added 0 만 PASS 근거로 기록 |
| L1 `chmod a-w`(실행 창, 원래 모드 기록·원복) | 협조적 장벽 | 채택 시 원래 `st_mode` 스냅샷·적용 후 write 비트 0·원복 후 재해시 동일 기록. 메타데이터 변경임을 승인 레코드에 명시 |
| L2 audit-hook 쓰기 거부(래퍼) | 프로세스 내부 거부 | R1 래퍼 2종에 내장: 동결 폴더·금지 루트 쓰기 거부 + 위반 기록. 자식 프로세스는 동결 자체 가드(해당 시)와 별개 |
| L3 OS read-only bind-mount | 커널 강제 | 실행자 호스트에서만 실측 가능. 가능하면 최우선 채택. 불가 시 `UNSUPPORTED_MEASURED` |

## 3. R1 실측 사실 (참고)

- 이 작업 컨테이너: `unshare -m` EPERM, `max_user_namespaces=0`, `CapEff=0` → L3 불가(기존 READY-03 실측 유지).
- R1 작업은 361파일·26파일·기존 READINESS-01 19파일의 바이트를 전혀 수정하지 않았다(`hash-verification-r1.json`, `all_identical=true`). chmod·삭제·이름변경 0건.
- R1 래퍼 2종은 L2 audit hook 을 실제로 설치하고, 합성 시나리오에서 동결 폴더 쓰기·금지 루트 쓰기·승인 밖 쓰기를 차단·기록하는 것만 검증했다(제품 실행 아님).

## 4. G1 상태

- `ELR1-F07-G1`: **UNCONFIRMED** 유지 (`readiness_gates_confirmed = 0/5`).
- hk 결정 항목 ③ 문구를 위 기준으로 교정: "L3 실측 결과에 따라 L3 채택 또는 L0+L1+L2 를 defense-in-depth 로 명시한 상태에서 hk 위험 수용 결정 — 자동 동등 인정 없음, OS 강제 미실측은 UNCONFIRMED 유지, 기술 PASS 와 위험 수용 엄격 분리".


---

## R2 추가 교정 (RDR2-N04, R2-E) — 기존 영역 관측 범위의 정직한 분리

- 위 R1 본문은 L0+L1+L2 와 L3(OS 강제) 를 동등 인정하지 않는 원칙(OBS-01, CLOSED)을 유지한다. 본 R2 부록은 그 위에 **기존 영역 무변경 관측 범위**를 분리한다.
- 래퍼 2종(0.3.0-r2 · 0.2.0-r2)의 `old_track_observation` 필드:
  - `existence_unchanged` (존재 여부 동일)
  - `directory_entries_unchanged` (디렉터리 항목 이름 목록 동일)
  - `content_snapshot_unchanged` / `content_snapshot_status` — 합성 승인 temp 영역에서만 전 트리 SHA-256 대조(`MATCH`/`MISMATCH`); 실제 이전 영역은 무단 스캔하지 않고 `UNCONFIRMED_OUT_OF_APPROVED_OBSERVATION_SCOPE`(값 `null`)
  - `transient_writes_during_execution: null`, `transient_writes_status: "UNCONFIRMED"`
  - `os_readonly_enforcement: "UNCONFIRMED"`, `full_untouched_certified: false`
  - `observed_scope_unchanged` — 관측한 범위만의 결합 판정. `UNCONFIRMED` 를 `PASS` 로 과장하지 않는다.
- `manifest_ok` 조건 키: `old_track_c_untouched`(R1) → `old_track_observed_scope_unchanged`(R2). 내용 MISMATCH 시 실패한다(RR-56).

R2 검증: RR-56 PASS · `pre-fix-repro-r2.json` PRE-R2-05(재현+교정).

---

## R3 부록 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01-R3`)

- R3 는 READY-03 의 읽기 전용 보호 계약을 변경하지 않는다. 동결 원본(제품·361/26/19/R1/R2) 무수정 유지.
- R3-A 최종 수락 검증기는 원시 출력 파일을 심볼릭 링크가 아닌 일반 파일로 요구한다(경로 대체 차단).
- OS 수준 읽기 전용 강제(L3)는 여전히 `UNCONFIRMED` 이며 L0+L1+L2 를 L3 로 자동 승격하지 않는다.
