# 03-R9-COUNTEREXAMPLES-R2-6-1 — Round 9 필수 반례 실행 결과

- work unit: `IAAS-C1-REMEDIATION-DESIGN-01-R2.6.1`
- Case: `IAAS-C1-REMEDIATION-DESIGN-PILOT-028` / Round 9
- 입력 fixture: `fixtures/fixture-r9-ce-inputs-r2-6-1.json`
- 결과 증거: `evidence/r9-ce-01-04-state-evaluation.json`, `evidence/r9-ce-run.log`, `evidence/r9-path-policy-priority-tests.json`, `evidence/r9-audit-start-default-output-test.json`, `evidence/r9-audit-stats-unit-test.json`
- 실행 범위: 모든 시험은 합성 경로·합성 보호 영역·합성 감사 이벤트·격리 임시 디렉터리만 사용한다. 실제 동결 입력(8루트·부모 R2.6)에는 어떤 파일도 생성·수정하지 않았다.

| 반례 | 대상 결함 | 요구(기대) | R2.6.1 실행 검증 | 결과 |
|---|---|---|---|---|
| `R9-CE-01` | `C1R26-N01` | 지정 증거 경로 허용 조건과 필수 보호 조건이 동시에 성립 → 필수 보호 정책 우선 REJECTED. 일반 지정 증거 경로는 보호 충돌이 없을 때만 허용. 실제 동결 입력에 파일 생성 금지 | (a) 보호 충돌 없음: `validate_output_root(<패키지>/evidence)` → `ACCEPTED`, `R2_6_PACKAGE_EVIDENCE_DIR`. (b) 합성 보호 루트=`<패키지>` 충돌: `validate_output_root` → `REJECTED`(`CANDIDATE_INSIDE_PROTECTED:SYNTHETIC_PROTECTED_0`), 정책 함수 → `REJECTED`/`P1_MANDATORY_PROTECTION_PRIORITY`, `mandatory_protected_conflict=true`·`designated_evidence=true`. (c) 하위 프로세스 `--output-root <패키지>/evidence --synthetic-protected-root <패키지> --temp-base <격리 임시>` → exit 2, `OUTPUT_ROOT_REJECTED`, `writes_performed=0`, 증거 디렉터리 전·후 스냅샷 동일(신규 파일·디렉터리 0) | **PASS** |
| `R9-CE-02` | `C1R26-N01` | 보호 충돌·패키지 내부·지정 증거 경로 조건 조합 검증. 보호 충돌이 하나라도 존재하면 허용 불가. 불가능한 조합과 정상·금지 조합 구분. 합성 경로 판정 함수만으로 시험 가능 | `decide_output_policy_combination` 3조건 8조합 전수: `000` ACCEPTED(다른 조건 충족 시) · `001` REJECTED · `010` REJECTED(실제 경로 구조상 불가능 표시) · `011` ACCEPTED(지정 evidence 제한 허용) · `100/101/111` REJECTED(보호 충돌 P1) · `110` REJECTED(불가능 표시). 보호 충돌 행 4/4 REJECTED 불변식 확인. 실제 경로 도달 가능 6조합을 합성 패키지·합성 보호 루트로 `evaluate_output_root_policy`에 적용해 전부 일치 | **PASS** |
| `R9-CE-03` | `C1R26-N02` | 정상 외부 임시 기준 경로 + 기본 출력 방식(`--output-root` 미지정) → 최초 디렉터리 생성 전 감사 활성화. 최초 생성 이벤트 관측 또는 명시적 미관측 상태. 실제 관측하지 않은 최초 쓰기의 관측 완료 선언 금지 | 하위 프로세스 `--audit-start-probe --temp-base <격리 임시>`: `start_sequence`가 `temp_base_validation_write_free`(1) → `output_root_policy_decision_write_free`(2) → `audit_hook_enabled_before_first_fs_creation`(3) → `first_fs_creation_default_output_root_mkdtemp`(4) 순서. 감사 이벤트 0번째가 `os.mkdir`(path=기본 출력 루트), 1번째가 탐사 파일 `open`(w). `output_root_creation_observed_by_audit=true`, `first_fs_creation_observation_status=FIRST_FS_CREATION_OBSERVED_BY_AUDIT`, 분류 `SYSTEM_ISOLATED_TEMP_OUTPUT_ROOT`, 허용 밖 쓰기 0·UNRESOLVED 0·`complete_isolation_pass=true` | **PASS** |
| `R9-CE-04` | `C1R26-N03` | 동일 경로에 둘 이상의 서로 다른 합성 작업 종류 → 경로 수와 경로·이벤트 조합 수 구분. 전체 관측 이벤트 수와 중복 제거 수 혼동 금지. 합성 감사 이벤트로 충분 | 합성 이벤트 4건: 같은 경로 P1에 `open`·`os.remove`, 다른 경로 P2에 `open`, 미귀속 1건 → `write_events_total=4`, `unique_resolved_paths=2`, `unique_resolved_path_event_pairs=3`, `unique_affected_paths=2`, `unique_written_paths=3`(호환 별칭), `unresolved_events=1`, `complete_isolation_pass=false`. 미귀속 제거 버전: `write_events_total=3`, `unique_resolved_paths=2`, `unique_resolved_path_event_pairs=3`, `complete_isolation_pass=true` | **PASS** |

## 결함 모델 거부(음성 대조)

R2.6 검사기 원문(부모 동결, sha256 `bed3d8d5…`) 정적 서명에서 세 결함이 실제로 존재했음을 계산해 각 R9-CE 레코드의 `defect_model_rejected`에 반영했다.

- `C1R26-N01` 서명: R2.6 `validate_output_root`에서 `if p == designated:`가 `classify_candidate_against_protected(...)`보다 앞서 즉시 `ACCEPTED` 반환.
- `C1R26-N02` 서명: R2.6 `validate_output_root`의 기본 출력 분기에 `tempfile.mkdtemp(prefix="iaas_r26_out_")`가 있고, `main`에서 `validate_output_root(args.output_root)` 호출이 `AUDIT["enabled"] = True`보다 앞섬.
- `C1R26-N03` 서명: R2.6 `classify_audit_writes`가 `(p, ev_name)` 조합 중복 제거 값을 `"unique_written_paths": len(seen)`로 반환하며 `unique_resolved_paths`·`unique_resolved_path_event_pairs` 필드가 없음.
