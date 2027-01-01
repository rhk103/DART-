# 02 — 최종 적용 경로 마감 보고 (`IAAS-FIELD-ENV-BOUNDARY-01-APPLY-PREP-01`)

- 작업 성격: `FINAL_APPLY_PATH_CORRECTION / OFFLINE_IMPLEMENTATION_AND_REGRESSION / REAL_OS_TEST_PREPARATION / NO_PRODUCTION_MUTATION / NOT_AN_EXECUTION_APPROVAL`
- 기준 커밋: `993bbce97c80ebf2362729b3f869e7ead62fb192` (R1-PATCH-01) — 원본 폴더는 수정하지 않았다.
- 요구사항 출처: Astra `Handover v14.43` §7~§9, §13, §16 (`reply-raw.txt`).
- 결과 요약: **EB-P01~03 3건 마감 · 오프라인 회귀 147/147 PASS · 실제 OS 권한 시험은 절차서 준비 후 NOT_RUN · 실제 실행 0회**
- 상태: `approval_issued=false`, `approval_consumed=false`, `field_pilot_authorized=false`, `real_execution=BLOCKED`, `authoring_state=LOCAL_PACKAGE_READY`, `publication_state=NOT_PUBLISHED_LOCAL_ONLY`

---

## 1. EB-P01 ~ EB-P03 원인 → 수정 → 검증 매핑

### EB-P01 (Critical) — 보호된 prestate 접근·자동 롤백·출력 계측

**v14.43 지적 원인**
1. `apply-option-b.sh`의 `rollback_on_failure()`가 일반 `opc` 권한으로 `[[ ! -f "$MANIFEST" ]]`를 검사 — root 0700 `prestate` 안의 0600 매니페스트는 보이지 않아 실제 `rollback.sh` 호출 전에 종료하고 "no mutation performed"를 출력할 수 있었다.
2. `output_bytes()`가 `os.path.getsize`의 `OSError`를 건너뛰어, 보호 파일을 읽지 못하면 출력량을 0으로 계산했다.
3. `manifest_write()` 실패(자원 생성 후)가 즉시 `die`로 종료되어 생성된 자원이 영구 매니페스트에 없는 상태가 복구 계약 밖이었다.
4. 시간 제한은 단계 사이 점검뿐이라 단일 단계가 정지하면 전체 상한을 강제하지 못했다.
5. (같은 계열) `rollback.sh`의 보호 트리 존재·신원 검사(`[[ -e ]]`, `stat`, `df`)가 `opc` 권한으로는 `/srv/iaas/run`(부모 0750), `/etc/sudoers.d`(0750), evidence(0750) 아래를 보지 못해 **실제 OS에서 false-VERIFIED 또는 잘못된 잔존**을 만들 수 있었다. `apply` 사전 점검의 충돌 검사·소비원장 상태 검사도 같은 문제를 갖고 있었다.

**수정 (`02-SCRIPTS-APPLY-PREP-01/apply-option-b.sh`, `rollback.sh`)**
- **보호 읽기 `sudo -n` 통일**: `root_path_probe()`/`ro_probe_path()`가 `sudo -n python3`으로 `lstat` + 환경 `stat`(소유·모드)을 조회하고 `ABSENT / DIR / FILE / LINK / OTHER / ACCESS_DENIED / ERROR`를 구분, 프로브 실패는 fail-closed. apply의 충돌 검사(`TARGET_PATHS` + `CONSUME_DIR`), 소비원장 디렉터리 상태, `DECISIONS_DIR`/`CONSUME_DIR` 존재 판정을 이 프로브로 대체. rollback의 단계 1(실행 차단), 4(아카이브 원본·evidence 상태), 5(인증 미러), 6(sudoers·헬퍼), 8(자원 신원·삭제 판정), 9(사후 검증·부모 불변)을 프로브 캐시/신선 프로브로 대체.
- **롤백 진입의 매니페스트 상태 확인** `manifest_root_state()`: `sudo -n`으로 `PRESENT / ABSENT / ACCESS_DENIED / ERROR:* / INVALID:*` 판정.
  - `PRESENT` → `rollback.sh` 실행(rc 0/비0 모두 rc24로 보고, 자동 재실행 없음).
  - `ABSENT` + 변경 전(`MUTATED=0`) → 진짜 "변경 없음"으로 정리 후 rc24.
  - `ABSENT` + 변경 후 / `ACCESS_DENIED` / `ERROR` / `INVALID` → **`MUTATION_STATE_UNCERTAIN`**(rc29).
- **출력량 계측** `measure_output_bytes()`: `sudo -n`으로 계측하고 필수 경로(`REQUIRED_EVIDENCE_MISSING`), 미생성 선택 경로(`NOT_CREATED_YET`), 접근/IO/sudo 실패(`MEASUREMENT_ERROR`)를 구분. 실패는 절대 0으로 계산하지 않는다 — 변경 전이면 `E_EVIDENCE_MEASUREMENT` rc27(정리 후 종료), 변경 후면 자동 롤백(rc24). 임시 저장량(`du`)도 실패 시 `MEASUREMENT_ERROR`로 fail-closed.
- **최종 적용 보고서 자기 포함 계측**: 보고서 작성 전 현재 evidence 바이트를 `sudo -n`으로 계측하고, `status=APPLIED`가 될 최종 매니페스트 크기를 시뮬레이션해 `output_bytes_used = 최종 manifest + 보고서 자기 자신 크기`(고정점)를 기록(`output_bytes_accounting`). 설치 전 `projected_final > limit`이면 `limits_fail`(롤백), 설치 후 `manifest+report(+rollback report)`를 재계측해 `final_measured > limit` 또는 `final_measured != projected_final`이면 롤백. 성공 시 `OUTPUT_BYTES_PROJECTED_FINAL=`/`OUTPUT_BYTES_FINAL_MEASURED=` 출력.
- **매니페스트 갱신 실패**: `manifest_write()`에서 install 실패 시 (a) wall-clock 감시자 개입(`ELAPSED_MARKER`)이면 `limits_fail`→롤백, (b) `MUTATED=1`이면 `uncertain_state()` → stderr에 `MUTATION_STATE_UNCERTAIN`/`RECOVERY_REQUIRED`/`AUTOMATIC_RETRY_FORBIDDEN`, rc29, `state-uncertain-<EXEC>.json` best-effort(root 0600) 기록, 소비 기록 보존, 자동 롤백·재시도 없음, "no mutation/성공/복구 완료" 문구 없음.
- **wall-clock 감시자**: 적용 시작 시 백그라운드 감시자가 0.2초 주기로 경과를 확인하고 `max_elapsed_seconds` 초과 시 `/proc` 자손 트리에서 자신을 제외한 정지 중 자식 단계에 TERM→(1초)→KILL, `elapsed_exceeded` 마커 기록. 이후 단계 실패는 마커로 `max_elapsed_seconds` 원인으로 정규화되어 자동 롤백된다.
- **rollback 아카이브 디스크 가드**: `sudo -n df -Pk`로 측정(보호 디렉터리 판독).

### EB-P02 (High) — collector `verify` 권한 계약 vs root 전용 소비 원장

**v14.43 지적 원인**: 승인 카드는 `append`만 `sudo -n`, `verify`는 일반 `iaas-audit`; 그러나 `verify/head → reverify_bindings → validate_approval_binding → load_consumption`이 root 0700 소비 원장을 직접 읽는다. sudoers는 3명령(`refresh/verify/append`)뿐이라 `verify/head` 권한이 없고, `load_consumption()`은 `OSError`(EACCES 포함)를 모두 "unavailable"로 뭉뚱그렸다.

**수정**
- `iaas-collector.py`: production에서 `verify`/`head`도 `effective_uid()==0` 요구(비root 직접 호출은 원장을 읽기 전에 rc3 `ROOT_REQUIRED`, 원장 오류 코드를 노출하지 않음). 수집기가 소비 원장·prestate 적용 보고서·호스트 측정을 수행하는 단일 제한 신뢰 구성요소다.
- `load_consumption()`: `EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED`(디렉터리 stat 거부 또는 레코드 open 거부) / `EVIDENCE_CONSUME_LEDGER_UNAVAILABLE`(원장 없음·비디렉터리) / `EVIDENCE_APPROVAL_NOT_CONSUMED`(레코드 없음) / `EVIDENCE_CONSUME_RECORD_CORRUPT`를 구분.
- `sudoers-iaas-audit`: `iaas-egress-allow refresh|verify`, `iaas-collector append *`, `iaas-collector verify IAAS-*`, `iaas-collector head IAAS-*` 5명령으로 확장하되 와일드카드를 `IAAS-*` 케이스 ID로 축소. 임의 파일 읽기·범용 명령 없음. 원장 소유·모드(0700 root) 완화 없음.
- 수집기 출력은 최소 요약 키(`ok/reason_codes/count/head_sha256/case_id/evidence_counts_by_kind/independent_pass_promoted/external_anchor`)만 노출하며 원장 원문 필드(`decision_sha256`, `target_host`, `consumed_at`, `consumed.json` 경로 등)를 반환하지 않는다.
- `04-REVISED-HK-APPLY-CARD.md`: `sudo -n /usr/local/sbin/iaas-collector verify|head IAAS-FIELD-ENV-BOUNDARY-01`로 수정, 비특권 직접 실행 금지 명시.

### EB-P03 (Critical) — 호스트 자기 비교 및 PASS 의미 독립 검증

**v14.43 지적 원인**: `validate_approval_binding()`이 `rec["target_host"] != rec["target_host"]`(자기 비교)로 호스트 불일치를 탐지할 수 없었다. `semantic_event_reasons()`는 `overall/verdict/expected`를 제출 원본에서 가져와, 원본과 집계가 서로 일치하는 허위 PASS를 수용했다.

**수정**
- **호스트 독립 3자 결합**: collector가 `prefix + /etc/machine-id`에서 `iaas-host-v1-<sha256[:32]>`를 **직접 측정**하고 다음을 전부 대조:
  - `측정 호스트 == 소비 원장 target_host` (`EVIDENCE_CONSUME_HOST_MISMATCH`)
  - `봉투 target_host == 측정 호스트 == 소비 원장 target_host` (`EVIDENCE_TARGET_HOST_MISSING/INVALID`, `EVIDENCE_EVENT_TARGET_HOST_MISMATCH`)
  - root 전용 prestate의 `apply-report-<EXEC>.json` 존재·파싱(`EVIDENCE_APPLY_REPORT_MISSING/ACCESS_DENIED/CORRUPT`)과 `host_measured == 측정 == 소비 == 봉투` (`EVIDENCE_APPLY_REPORT_HOST_MISMATCH`), 그리고 `execution_id/decision_id/decision_sha256/consumption_file_sha256/target_commit/target_manifest_sha256_measured/case_id/consumed_at_utc` 일치(`EVIDENCE_APPLY_REPORT_MISMATCH:<field>`), `apply_state == APPLIED`·`boundary_accepted is False`(`EVIDENCE_APPLY_REPORT_STATE_INVALID`).
- **PASS 의미 독립 재계산**: 거버넌스 이벤트(`NEGATIVE_CHECKS_RESULT`)에 대해 root 소유 설치 매니페스트(`/usr/local/lib/iaas/expected-ids.manifest.json`, `iaas.expected_ids.1`)의 단계별 기대 ID 집합(`option-b|build` 24, `option-b|field-egress` 26)을 신뢰 기준으로 읽고, `raw_result.checks`의 실제 항목에서 tally·누락·중복·예상 외 ID·건수를 독립 계산해 `overall/verdict/evidence_complete`와 집계 기대값을 산출한다. 제출 원본의 `overall/verdict/evidence_complete/counts/integrity/aggregate/expected_ids/expected_manifest_sha256`는 이 독립 계산과 일치해야 한다(불일치 코드: `EVIDENCE_REQUIRED_CHECKS_MISSING`, `EVIDENCE_UNEXPECTED_CHECKS`, `EVIDENCE_DUPLICATE_CHECK_ID`, `EVIDENCE_CHECK_COUNT_MISMATCH`, `EVIDENCE_RAW_COUNTS_SEMANTIC_MISMATCH:*`, `EVIDENCE_CLAIMED_OVERALL_MISMATCH`, `EVIDENCE_CLAIMED_VERDICT_MISMATCH`, `EVIDENCE_CLAIMED_EVIDENCE_COMPLETE_MISMATCH`, `EVIDENCE_RAW_INTEGRITY_SEMANTIC_MISMATCH:*`, `EVIDENCE_AGGREGATE_SEMANTIC_MISMATCH:*`, `EVIDENCE_EXPECTED_IDS_MISMATCH`, `EVIDENCE_EXPECTED_MANIFEST_SHA_MISMATCH`). PASS 주장(overall=PASS 또는 verdict=PASS 계열 또는 evidence_complete=true)인데 독립 계산이 완전하지 않으면 `EVIDENCE_PASS_CLAIM_REJECTED`.
- **실패 증거 보존·승격 금지**: 일관된 FAIL/INCOMPLETE 제출은 저장되고 `governed_result_classification`으로 `FAIL_EVIDENCE_PRESERVED`/`INCOMPLETE_EVIDENCE_PRESERVED` 라벨만 붙는다. PASS 주장이 독립 검증을 통과한 경우에만 `PASS_CLAIM_INDEPENDENTLY_VERIFIED`. `independent_pass_promoted=false`는 append/verify/head/observe 모두에서 유지된다.
- 검증은 append뿐 아니라 `verify`/`head` 재검증(`reverify_bindings`)에서도 동일하게 재계산된다.

---

## 2. 수정 전 반례 (pre-fix counterexamples) — 신규 3건

| 반례 시험 | 재현한 R1-PATCH-01 코드 경로 | 결과 |
|---|---|---|
| `test_n09::prefix_eb_p01_manifest_blind_no_mutation_and_zero_measurement` | 실제 OS: 0700 디렉터리 안 0600 매니페스트에 대해 비특권 `[[ -f ]]`가 false → 기존 `rollback_on_failure()`가 "no mutation performed" 분기를 타는 것, 그리고 기존 `output_bytes()`가 `OSError`를 건너뛰어 0을 반환하는 것을 실제 파일로 재현 | 매니페스트는 실재·크기 > 0인데 기존 코드는 0 및 "NO_MUTATION_BRANCH"를 산출 |
| `test_n10::prefix_eb_p02_unprivileged_verify_ledger_conflict` | 기존 sudoers 3명령(collector는 `append`만 허용 → `verify`/`head` 불가), 비특권 감사 사용자의 root:root 0700 원장 판독 불가, 기존 `load_consumption()`의 EACCES→UNAVAILABLE 뭉뚱그림 | 세 조건 모두 재현(기존 카드 순서로는 verify 실패) |
| `test_n11::prefix_eb_p03_self_host_compare_and_forged_pass` | 기존 `rec["target_host"] != rec["target_host"]` 자기 비교(외부 호스트 탐지 불가), 기존 `semantic_event_reasons()`가 원본+집계가 서로 일치하는 허위 PASS(실제 FAIL 1건 포함)를 `[]`(수용)으로 통과시키는 것 | 허위 PASS 수용 재현 → 수정 후 collector는 `EVIDENCE_PASS_CLAIM_REJECTED`로 거부, 외부 호스트는 `EVIDENCE_EVENT_TARGET_HOST_MISMATCH`로 거부 |

기존 R1 반례 7건(`test_n07::prefix_r1_01~04` 4건 + `test_n07`·`test_n06`의 기존 반례 포함)은 그대로 유지·PASS.

## 3. 수정 후 초점 시험 (신규 19건)

### N09 — EB-P01 (10건)
1. `prefix_eb_p01_manifest_blind_no_mutation_and_zero_measurement` — 반례 재현
2. `output_accounting_is_root_measured_and_self_inclusive` — 성공 시 `output_bytes_used == manifest+report` 자기 포함, `projected == measured == 19349`
3. `output_measurement_failure_before_mutation_refuses_success` — sudo 계측 거부(변경 전) → rc27 `E_EVIDENCE_MEASUREMENT`, 0 처리 없음, 변경 0, 소비 0
4. `output_measurement_failure_after_mutation_triggers_rollback` — `useradd` 이후 계측 거부 → rc24 롤백 VERIFIED, 실패 사유에 measurement 기록, 소비 보존
5. `final_output_limit_including_report_triggers_rollback` — 최종 보고서 포함 총량 `F`에 대해 한도 `F-1` → rc24 롤백 VERIFIED, `max_output_volume_bytes projected_final`
6. `protected_prestate_auto_rollback_when_opc_blind` — prestate 디렉터리 000(opc 비가시) + visudo 실패 → sudo 상태 확인 PRESENT → 자동 롤백 VERIFIED, "no mutation" 부재
7. `unverifiable_manifest_state_is_uncertain_not_no_mutation` — manifest 상태 프로브 거부 → rc29, 3토큰, `state-uncertain` 기록, 소비 보존, 롤백 완료 주장 없음
8. `manifest_update_failure_after_mutation_is_uncertain` — `useradd` 후 manifest 갱신 실패 → rc29, stale manifest에 user 미기록 실증, 소비 보존, 자동 롤백/재시도 없음
9. `rollback_protected_paths_invisible_to_opc` — evidence 000·sudoers.d 000(opc 비가시, 비특권 `[[ -e ]]` BLIND 실측) 상태에서 롤백 → sudo 프로브로 sudoers/srv/etc 제거·아카이브·VERIFIED
10. `watchdog_enforces_wall_clock_on_blocked_step` — 30초 정지 nft 단계 + `max_elapsed_seconds=10` → watchdog이 단계를 끊고 10.3초 내 rc24 롤백 VERIFIED

### N10 — EB-P02 (5건)
1. `prefix_eb_p02_unprivileged_verify_ledger_conflict` — 반례 재현
2. `card_sudo_sequence_works_with_root_only_ledger` — 실제 apply→음성검사 24/24→`sudo -n collector append/verify/head` 성공, 비특권 직접 verify/head는 rc3 `ROOT_REQUIRED`, `IAAS-*` 외 와일드카드 sudo 거부
3. `ledger_access_denied_distinct_and_unreadable_by_audit` — 원장 0700 유지(완화 없음), 비특권 원문 read EACCES, 비특권 verify/head ROOT_REQUIRED(원장 오류 누출 없음), `sudo -n verify` 성공
4. `ledger_access_denied_vs_missing_vs_unconsumed_distinct` — ACCESS_DENIED(레코드/상위 트리) vs LEDGER_UNAVAILABLE vs APPROVAL_NOT_CONSUMED 구분, 쓰기 0
5. `collector_output_minimal_and_no_raw_ledger_exposure` — verify/head 출력 최소 키만, 원장 원문 필드 미노출, 설치 sudoers가 정확히 5명령

### N11 — EB-P03 (4건)
1. `prefix_eb_p03_self_host_compare_and_forged_pass` — 반례 재현 + 수정 후 거부
2. `host_binding_is_independent_three_way` — 봉투 호스트 외부/누락, 소비 원장 host 변조, 적용 보고서 host 변조, 보고서 execution_id 변조, 보고서 삭제, `/etc/machine-id` 변경 시 모두 거부(원장 1건 유지), 정상 verify 유지
3. `forged_pass_claims_rejected_by_independent_recompute` — 필수 ID 1건 누락 PASS, 빈 검사 PASS, FAIL 1건 포함 PASS, build 단계에 `FIELD_EGRESS_VERIFIED` 판정, 임의 20-ID 기대 집합, 24건을 field-egress(26건)로 재라벨, 알 수 없는 상태값 → 전부 거부, 정상 대조군만 수용
4. `valid_failure_evidence_preserved_not_promoted` — 일관된 FAIL/INCOMPLETE는 보존(분류 라벨·원장 2건·제출자 귀속 유지), 같은 검사를 PASS로 주장한 봉투는 거부, `independent_pass_promoted=false` 유지

## 4. 회귀 시험 전체 결과 (오프라인, 실제 VM 실행 0회)

```text
TOTAL     = 147
PASS      = 147
FAIL      = 0
ERROR     = 0
SKIP      = 0
DURATION  = 237.44 seconds   (IAAS_TEST_WORKERS=6, 각 시험 독립 임시 루트)
```

| 모듈 | R1-PATCH-01 | APPLY-PREP-01 | 증감 |
|---|---:|---:|---:|
| N01 결과 무결성 | 25 | 25 | 0 |
| N02 승인·권위 | 22 | 22 | 0 |
| N03 격리·통신 | 20 | 20 | 0 |
| N04 권한·수집기 계약 | 6 | 6 | 0 |
| N05 적용·복구 | 12 | 12 | 0 |
| N06 증거 수집 | 17 | 17 | 0 |
| N07 잔여 오류 집중 수정 | 21 | 21 | 0 |
| N08 통합시험 | 5 | 5 | 0 |
| **N09 EB-P01 (신규)** | 0 | 10 | +10 |
| **N10 EB-P02 (신규)** | 0 | 5 | +5 |
| **N11 EB-P03 (신규)** | 0 | 4 | +4 |
| **합계** | **128** | **147** | **+19** |

- 기존 128건은 전부 유지되어 PASS했다. 147건은 N01~N08 128건 + 신규 19건(반례 3 + 초점 시험 16)이다.
- 원시 결과: `logs/results.json`, `logs/test-run.log`, 문법/파싱: `logs/syntax-check.log` (Python 18파일 OK, JSON 4파일 OK).

## 5. 기존 시험 기대값·fixture 교정 내역 (이유 포함)

1. **N04 `raw_report_without_envelope_rejected_then_envelope_accepted`** — 수정 계약상 봉투에 필수 `target_host`가 추가되고, collector가 root 전용 적용 보고서(`apply-report-<EXEC>.json`)와 소비 레코드 sha를 대조하므로, 합성 fixture(`write_apply_report`, `target_host`)를 추가했다. 검사 취지(원본 리포트 거부→봉투 수용→체인 연결)는 그대로다.
2. **N04 `apply_then_verify_then_collect_e2e`** — EB-P02로 `verify/head`의 실제 계약이 `sudo -n`으로 바뀌었으므로 sudo 경유로 호출하고, 비특권 직접 verify가 rc3 `ROOT_REQUIRED`로 거부되는지, `governed_result_classification == PASS_CLAIM_INDEPENDENTLY_VERIFIED`인지, head 일치를 추가 확인한다. 기존의 "실제 카드 흐름 E2E(테스트 env 없음)" 취지는 유지·강화.
3. **N06 `setup()` / `envelope()`** — EB-P03 필수 요소(root 소유 기대 ID 매니페스트 설치, 봉투 `target_host`, 적용 보고서 fixture)를 추가. 기존 각 시험의 단언은 그대로다.
4. **N06 `aggregate_semantic_mismatch_rejected`** — 기존 fixture는 2개짜리 임의 검사(`a`,`b`)로 PASS를 주장했는데, 이는 EB-P03가 금지하는 "빈약한 검사 집합의 PASS 주장"에 해당한다. 실제 신뢰 기준(build 24-ID)으로 만든 일관된 리포트를 대조군으로 쓰고, 집계 과대 주장·counts 불일치를 기존과 동일하게 거부하는지 검증하도록 교정.
5. **N06 `consumption_binding_tamper_detected`** — 변조 후 원복 시 기존에는 `json.dump` 재직렬화(바이트 상이)로 원복했는데, 적용 보고서가 `consumption_file_sha256`을 결합하므로 **원본 바이트 그대로 원복**하도록 교정. `verify`가 계속 통과하고 삭제 시 탐지되는 취지는 동일.
6. **N07 `execution_limits_enforced_elapsed`** — 모든 보호 계측이 실제 sudo 프로브를 spawn하게 되면서 "limit 1s / sleep 2s"는 병렬 실행 시 단계 진입 전에 상한을 넘겨버릴 수 있어(수정 전에도 여유가 작았음) limit 10s / sleep 30s로 간격을 넓히고, 전체 소요가 sleep보다 훨씬 짧음(<20s)을 추가로 확인한다. 단언 의미(초과→rc24·롤백 VERIFIED·자원 제거)는 유지.
7. **N08 `e2e_chain_rejects_inconsistent_references`** — 봉투 `target_host` 추가 및 verify/head의 `sudo -n` 계약 반영. 9개 불일치 참조 거부 취지는 그대로다.
8. **테스트 더블(`fakesys.py`)** — 실제 root의 DAC 우회를 더 충실히 모사하도록 `_root_dac_override`에 조상 디렉터리 탐색 권한 부여를 추가(보호 000 트리 판독), `cmd_cp`·`cmd_ls`는 root일 때 `_root_fs_op`로 조상 접근을 확보, 5명령 sudoers 문법·허용 검사 갱신(`verify/head IAAS-*`), 시험용 fault 훅(`TEST_FAKE_SUDO_DENY_MATCH`, `TEST_FAKE_ARM_ON_CMD`, `TEST_FAKE_INSTALL_PROTECT_MATCH`)과 `TEST_FAKE_NFT_SLEEP`(`-f` 적용 시에만 정지) 추가. 시험 더블은 게시 스크립트(`02-SCRIPTS-APPLY-PREP-01/`) 밖이며 운영에는 존재하지 않는다.

교정한 기대값 중 오류가 있던 기대값(4·6)은 PASS 숫자를 유지하려고 남기지 않고 위 이유와 함께 기재했다.

## 6. 실제 Linux 권한 시험 준비 (`07-REAL-LINUX-PERMISSION-TEST-PROCEDURE.md`)

- 합성 더블과 실제 OS 시험을 분리했다. 절차서는 R1~R9(비가시성 EACCES, 계측 실패≠0, 보호 prestate 자동 롤백 진입, 불확실 상태, watchdog 실강제, sudoers 5명령 집행, 원장 최소 노출, 호스트 3자 결합, nft/bwrap/ssh/DART)의 정확한 명령·기대 출력·합격 기준·정리(`trap` 삭제)·증거 보존을 정의한다.
- 실행은 APPLY 승인 후에만, 기존 무비용 독립 Linux 환경에서 **읽기 전용 + 임시 자원**으로 수행한다. 이 패키지 작업 중에는 어떤 절차도 실행하지 않았다.
- sudoers 실제 집행(R6/R7)은 APPLY 단계에서 `/etc/sudoers.d/90-iaas-collector`가 설치된 뒤에만 검증 가능하므로, APPLY 전에는 `visudo -c -f` 문법 확인만 하고 나머지는 `NOT_RUN`으로 기록한다.

## 7. 명시적 `NOT_RUN` 목록 (이번 패키지에서 실행·증명하지 않음)

- 실제 Oracle VM 적용(`apply-option-b.sh --execute`) 및 실제 `rollback.sh` 복구 실행
- 실제 `iaas-audit` OS 사용자 생성·로그인·`sudo -n` sudoers 5명령 집행(커널 sudoers 판정)
- 실제 커널 DAC의 0700/0600 보호 경로 EACCES 집행(오프라인은 신원·소유권 모델 + 실제 chmod 000 부분 모사)
- 실제 `sudo -n`의 root 상승에 의한 비가시 경로 판독(오프라인 fake sudo는 같은 OS uid에서 모사)
- 실제 `/etc/machine-id` 호스트 측정(오프라인 합성) 및 실제 git 체크아웃 HEAD 커밋 결합(`VCS_HEAD_VERIFIED`)
- 실제 `nft` 커널 테이블·drop 카운터 증가·`nft -f` 적용(헬퍼 구조 검증은 정규화 테스트 텍스트로만)
- 실제 `bwrap` 네임스페이스(마운트/네트워크/tmpfs) 및 `/etc/resolv.conf` 부재 관측
- 실제 `ssh-keygen -Y verify` 바이너리(Ed25519+SSHSIG 테스트 더블로 실제 암호 연산은 수행)
- 실제 HK 개인키·실제 결정 원장 등록·소비, 실제 Pickle App 일시중지·복원(TRACK A)
- 실제 `codex` 호출·실제 계정 인증정보 미러·721MB CLI 복사(플래그 거부로 제외)·운영 DB·실제 감사 입력·외부 AI 호출
- 실제 DART 유닛 4종·sshd 22·postgres 5432 상태 확인(`systemctl`/`ss` 테스트 더블)
- `FIELD-PILOT`·`REAL_663`·`HK-D7`·`DG-3~DG-6`·`D-03`·`FV` (별도 승인 단위)
- 추가 비용 0의 기존 독립 관리 환경 존재 여부(UNVERIFIED 유지 — HK 확인 사항)

## 8. 부작용·경계 확인

- 운영 VM·Oracle VM·GitHub·Pickle App·실제 DB·실제 인증정보·외부 AI 모델 접근·호출: **0회**
- `rhk103/DART-` 푸시: **0회** (로컬 패키지 전용, 게시 시점은 메인 세션이 `D-03`과 조율)
- 원본 `downloads/iaas-env-boundary-01-r1-patch-01-20270101/` 수정: **없음**
- 생성물: `/workspace/downloads/iaas-env-boundary-01-apply-prep-01-20270101/` 로컬 폴더뿐. 임시 시험 키·임시 시험 루트는 각 시험 종료 시 삭제(하네스 `finally: shutil.rmtree`). 패키지 내 `__pycache__` 제거, 임시 키 파일 없음.
- 민감정보: `05-SENSITIVE-SCAN.json` — 20패턴 = 20불리언, `PASS_0_HITS`, 모든 다른 파일 작성 후 마지막에 생성. 실제 이름·이메일·IP·워크스페이스 ID 없음(시험 주소는 정수 조립).
- 체크섬: `SHA256SUMS.txt`를 마지막에 생성하고 `sha256sum -c` 전건 `OK` 확인.
