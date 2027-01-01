# 02 — 수정 보고서 (`IAAS-FIELD-ENV-BOUNDARY-01-R1`)

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01-R1` — Astra `Handover v14.41` 차단 발견 **EB-N01~EB-N06 전부 수정**
- 성격: 오프라인 수정·회귀시험·패키지 제출. `approval_issued=false`, `approval_consumed=false`, `real_execution=BLOCKED`
- 베이스라인: `iaas-env-boundary-01-plan-20270101/` (`241c8b02`) — 원본 무변경, 새 폴더에만 작성
- 방향: Option B 단일 · `EXEC-READY R1.2`(360/360) 유지 · `BILLING-EVIDENCE-01` 무수정 승계
- 시험 결과: **96 / 96 PASS** (FAIL 0 · ERROR 0 · SKIP 0), `bash -n` 6/6, `py_compile`/JSON OK — 원문 로그 `logs/results.json`, `logs/test-run.log`, `logs/syntax-check.log`

> 테스트 이름 표기: `N01::이름` = `test_n01_result_integrity::이름` (N02~N06 동일 규칙).

---

## 0. EB-N01~N06 종결 매핑

| ID | 등급 | 수정 파일 | 수정 전 반례(재현 시험) | 수정 후 회귀시험 |
|---|---|---|---|---|
| EB-N01 | Critical | `verify-boundary-negatives.sh`, `expected-ids.manifest.json` | `N01::prefix_baseline_stdin_collision_false_pass` · `prefix_baseline_skip_promoted_to_pass` · `prefix_baseline_probe_exception_as_blocked` | `N01` 22건 (build/field PASS, 빈 결과·FAIL·누락·중복·예상밖·SKIP·알 수 없는 상태·PROBE_ERROR·집계 오류·리포트 불일치·프로브 분류·stale PASS 교체 등) |
| EB-N02 | Critical | `verify-hk-decision.sh`, `apply-option-b.sh`, `hk-decision.schema.json` | 베이스라인 `apply-option-b.sh`에 HK 서명 강제 없음(고정 확인 문자열만), 철회 조회 선택적(디렉터리 없으면 생략), 성공 JSON이 철회 확인 전 출력 — 정적 확인 | `N02` 22건 (서명/스코프/유형분리/철회 원장 fail-closed/소비 일회성/동시 경쟁/적용기 결합) |
| EB-N03 | Critical | `run-isolated-audit.sh`, `iaas-egress-allow.sh`, `apply-option-b.sh` | 베이스라인: 클라이언트 존 `--share-net` + nft `oifname "lo" accept`(호스트 내부 접근 허용), 빈 허용목록 수용, 기존 테이블 존재만으로 정상 가정, 실제 auth 미러·721MB CLI 복사 포함 — 정적 확인 | `N03` 19건 + `N02` 적용기 제외 플래그 2건(rc25/26) |
| EB-N04 | High | `apply-option-b.sh`, `iaas-collector.py`, `verify-boundary-negatives.sh` | 베이스라인: `/srv/iaas` 0750 root:root·`/etc/iaas` 0750 root:root로 `iaas-audit`가 `run`/`input`/`config`/`auth` 도달 불가, 검사 JSON(`schema,work_id,...`)을 수집기(`event` 필수)에 그대로 전달 시 거부 — 정적 확인 | `N04` 6건 (권한 행렬 PASS/FAIL, 정확한 권한 설치, 부모 traverse, 원본 리포트 거부→봉투 수용, apply→verify→collector 통합 e2e) |
| EB-N05 | Critical | `apply-option-b.sh`, `rollback.sh` | 베이스라인 `rollback.sh` 순서: nft 제거 → sudoers/auth 제거 → 헬퍼/디렉터리 제거 → 프로세스 종료 → 사용자 삭제(네트워크 보호 먼저 해제), 기존 자원과 신규 자원 구분 없음, `run()`이 오류를 `\|\| true`로 무시, 1GiB 여유 조건 단독 — 정적 확인 | `N05` 12건 (prestate·충돌 4종·디스크 가드·중간 실패 3종 자동 rollback·stop-before-unprotect rc30·순서/아카이브/재소유·PARTIAL rc31·dry-run) |
| EB-N06 | High | `iaas-collector.py` | 베이스라인 수집기는 제출 파일을 원장에 추가만 함(제출자 진술=기록, 독립 관측 구분 없음, 입력 경로 무제한, 해시·승인·헤드 결합 없음) — 정적 확인 | `N06` 12건 (증거 종류 분리, intake 경로 제한, 봉투 해시·헤드 결합, 중복/충돌, 체인 손상, 부분 쓰기 롤백, 재조회, 독립 PASS 승격 금지) |

> 수정 전 반례 3건은 **베이스라인 `241c8b02`의 실제 코드 경로·코드 조각을 그대로 실행·재현**한 것이다(운영 VM 실행 아님, 로컬 합성). 나머지 베이스라인 문제는 정적 원문 확인이며 운영 VM에서 재현해 본 것이 아니다(기존 Astra 판정과 동일).

---

## 1. EB-N01 — 결과 무결성 / 허위 PASS 방지 (R1-A)

**원인**: (a) 베이스라인은 `printf '%s\n' "${RESULTS[@]}" | python3 - "$REPORT" ... <<'PY'` 구조로 검사 결과와 Python 프로그램 본문이 **같은 표준입력**을 다투어 `checks=[]`가 되고, 최종 판정은 `FAIL == 0`만 보아 `PASS`가 생성됨. (b) SKIP을 PASS로 승격. (c) 연결 예외를 전부 차단 성공으로 처리.

**수정**
1. 결과는 `RESULTS` NDJSON 파일에 한 줄씩 append하고, 집계기는 **파일 경로 인자**로 읽는다(heredoc은 프로그램 전용, stdin 미사용).
2. `expected-ids.manifest.json`(schema `iaas.expected_ids.1`)이 `option-b|build`(23종)·`option-b|field-egress`(25종) 예상 ID 집합의 SSOT. 집계는 `expected_ids == actual_ids`, `expected_count == actual_count`, `missing_count=0`, `duplicate_count=0`, `unexpected_count=0`, `unknown_status_count=0`, `required_skip_count=0`, `fail_count=0`, `probe_error_count=0`, `aggregation_error=false`, 결과 비어 있지 않음, 을 모두 만족할 때만 `evidence_complete=true`·`overall=PASS`.
3. **빈 결과·누락·집계 오류는 `INCOMPLETE`(FAIL/ PASS 아님).** `FAIL==0`만으로 PASS를 만들지 않는다.
4. 단계 구분: build 단계 PASS → `verdict=OFFLINE_BOUNDARY_TEST_PASS`. 승인 호스트 도달·핀 고정 프로브를 실제 수행하는 field-egress 단계 PASS만 `FIELD_EGRESS_VERIFIED`.
5. 프로브 분류: `connect_probe.py`가 입력 검증(`ipaddress`, 멀티캐스트/미지정 거부) → 소켓 생성 → `getaddrinfo` → 연결 순으로 **`RESULT=ALLOWED | DENIED_DROP_TIMEOUT | DENIED_EPERM | DENIED_ENETUNREACH | DENIED_EHOSTUNREACH | REFUSED | PROBE_ERROR`**를 출력. 음성 검사는 `DENIED_*`만 PASS, `ALLOWED`/`REFUSED`(모호)는 FAIL, `PROBE_ERROR`·러너 실패·잘못된 `--blocked-probe-ip`는 `PROBE_ERROR`(PASS 불가).
6. 리포트는 temp 작성→`fsync`→`os.replace` 원자적 교체. 집계 오류·불일치 시에도 `INCOMPLETE` 리포트로 **이전 PASS 리포트를 덮어쓴다**(stale PASS 잔존 불가).
7. `--verify-report REPORT --results FILE` 로 원본 결과 해시·체크 목록·카운트·판정을 재계산 대조(불일치 `REPORT_RESULTS_MISMATCH`).

**수정 전 반례 (재현)**
- `N01::prefix_baseline_stdin_collision_false_pass` — 베이스라인 결합 그대로 실행: `RESULTS`에 `FAIL`이 있는데도 `checks=[]`, `overall=PASS`, rc=0 → 허위 PASS 재현.
- `N01::prefix_baseline_skip_promoted_to_pass` — `overall = PASS iff FAIL==0`에서 SKIP 4건도 PASS 재현.
- `N01::prefix_baseline_probe_exception_as_blocked` — 잘못된 호스트 입력에 `CONNECT_BLOCKED` rc=0 재현.

**수정 후 (전부 PASS)**
- `build_stage_full_pass`(23/23 PASS, `OFFLINE_BOUNDARY_TEST_PASS`, 교차검증 OK) · `field_stage_full_pass`(25/25, `FIELD_EGRESS_VERIFIED`) · `build_stage_does_not_claim_field_verdict`
- `aggregator_empty_results_incomplete` · `aggregator_single_fail_fails` · `aggregator_all_fail_fails` · `aggregator_missing_id_incomplete` · `aggregator_duplicate_id_incomplete` · `aggregator_unexpected_id_fail` · `aggregator_required_skip_incomplete` · `aggregator_unknown_status_fail` · `aggregator_probe_error_incomplete` · `aggregator_aggregation_error_no_pass_and_stale_replaced` · `aggregator_missing_results_file` · `verify_report_mismatch_detected`
- `probe_execution_error_vs_policy_denial`(loopback: drop→PASS, allowed→FAIL, refused→FAIL, error→PROBE_ERROR) · `blocked_probe_classification`(allowed→FAIL, error→PROBE_ERROR, drop→PASS) · `invalid_blocked_probe_ip_is_probe_error` · `dns_resolved_fails` · `sandbox_leak_fails_checks` · `stale_pass_report_replaced_on_failure` · `runner_missing_is_error_not_pass`

---

## 2. EB-N02 — HK 승인 결합·철회·일회성 소비 (R1-B)

**원인**: 적용기(`apply-option-b.sh`)는 실행 사용자·고정 문자열만 확인하고 실제 HK 결정 레코드 검증을 강제하지 않음. `verify-hk-decision.sh`는 철회 조회가 선택적(디렉터리 부재 시 생략, 파일+서명 둘 다 있을 때만 시도, 실패와 부재 구분 불충분, 성공 JSON 조기 출력). 서명 대상에 적용 버전(커밋·매니페스트 해시·호스트·옵션·허용/금지 작업·상한)이 충분히 결합되지 않음.

**수정**
1. `verify-hk-decision.sh`: 결정 유형(`EXECUTION_APPROVAL`/`ACCEPTANCE`/`RESTORATION`/`POLICY_WAIVER`)을 `--decision-type`과 정확히 대조(유형 분리). `EXECUTION_APPROVAL`은 `--target-commit`(40hex)·`--target-manifest-sha256`(64hex)·`--target-host`·`--option option-b`·`--action-required`(예: `apply-option-b`)가 **필수 인자**이며 서명 레코드의 `target`/`decision_scope`와 일치해야 함. `single_use=true`, `allowed_actions`(요청 작업 포함)·`forbidden_actions`·`execution_limits`·`case_id`·유효기간(`valid_from`~`valid_until`, `--now` 기준) 검사. `consumed` 자기선언 거부.
2. **철회 조회 필수화(FAIL_CLOSED)**: `--revocations-dir`와 `revocation-ledger.json`(schema `iaas.hk_revocation_ledger.1`) 부재/판독 불가 → rc13 `HK_REVOCATION_LEDGER_UNAVAILABLE`. 원장 레코드와 `revoke-*.json` 파일 집합·sha256·`.sig` 존재 불일치/손상 → rc13 `HK_REVOCATION_LEDGER_CORRUPT`. 모든 철회 레코드를 재귀 서명 검증해 불일치 → rc13 `HK_REVOCATION_VERIFY_FAILED`. 유효한 REVOKE가 이 `decision_id`를 겨냥 → rc12 `HK_DECISION_REVOKED`. `--skip-revocation-lookup`은 내부 재귀 호출 전용(외부 호출 rc2 거부).
3. **일회성 원자 소비**: `--consume-ledger DIR --execution-id EXEC-...`. `.consume.lock` flock 아래 `<decision_id>.consumed.json`을 `O_CREAT|O_EXCL`로 생성, fsync, 재조회 검증. 이미 있으면 rc14 `HK_DECISION_ALREADY_CONSUMED`(이전 실행 ID 표시).
4. **단일 성공 JSON**: 서명·스키마·스코프·유효기간·철회·소비가 모두 끝난 뒤에만 출력. `revocation_state`/`consumption_state`는 검증기가 원장에서 파생(레코드 자기선언 아님).
5. **적용기 직접 결합**: `apply-option-b.sh --execute`는 HK 인자 10종 누락 시 rc20. 실행 전 재검증(rc 실패 → rc20 무변경), 변경 전 `--consume-ledger`로 소비(실패 → rc23, 이번 실행이 만든 빈 디렉터리만 정리). 재실행은 충돌(rc21) 또는 소비 거부(rc23)로 막힘.

**수정 후 (전부 PASS)**
- `valid_synthetic_approval` · `signature_missing_file`(rc2) · `signature_invalid_tampered_record`(rc10) · `signature_from_unknown_key`(rc10)
- `wrong_scope_bindings_rejected`(case/commit/manifest/host/option 각 rc11) · `missing_allowed_action_rejected` · `validity_window_enforced`(expired/not-yet-valid rc11)
- `type_separation_acceptance_not_execution` · `type_separation_restoration_and_waiver` — ACCEPTANCE/RESTORATION/POLICY_WAIVER는 자기 유형으로만 검증되고 `EXECUTION_APPROVAL` 요구 시 `HK_DECISION_TYPE_MISMATCH`
- `revocation_ledger_unavailable_fail_closed` · `revocation_record_corrupt_fail_closed`(sig 누락/sha 불일치/깨진 json) · `revoked_decision_rejected`(rc12) · `revocation_record_wrong_key_fail_closed`(rc13) · `skip_revocation_lookup_forbidden_externally`
- `consumption_single_use_and_replay_rejected`(1회 CONSUMED, 2회 rc14) · `concurrent_consumption_race_exactly_one_wins`(8동시: 1 성공/7 rc14) · `failed_verification_does_not_consume`
- `apply_refuses_without_hk_arguments` · `apply_refuses_wrong_commit_revoked_and_acceptance` · `apply_consumes_once_and_replay_rejected` · `apply_after_consumed_crash_refused`(소비 후 중단 시나리오 rc23, 재사용 금지) · `apply_dry_run_verifies_nothing_changes`

---

## 3. EB-N03 — 클라이언트/외부통신/인증정보 격리 (R1-C)

**원인**: 클라이언트 존이 호스트 네트워크를 공유하고 nft가 감사 UID의 `oifname "lo" accept`를 허용 → 승인 IP 외에도 호스트 내부 서비스 접근이 제거되지 않음. 빈 허용목록 수용. `iaas-egress-allow`는 테이블 존재만으로 생성 절차 생략. auth 미러·721MB CLI 복사가 적용 순서에 포함.

**수정**
1. `iaas-egress-allow.sh`: 규칙에서 **loopback accept 제거** — `meta skuid <uid> drop`이 루프백·호스트 내부·모든 비승인 통신을 포괄하고, 그 앞에 승인 전역 유니캐스트 IPv4(`@approved4`)·IPv6(`@approved6`) TCP/443 accept 2줄만 둠. `init`은 기존 테이블 존재 시 rc8 충돌. `refresh`/`verify`는 기존 테이블의 **구조**(출력 hook·policy accept·3규칙 정확 일치·no loopback/extra/누락·uid 일치·set 2개 type/flags)와 **set 내용 == 허용목록 해석 주소 집합**을 모두 만족해야 성공(불일치 rc8 FAIL_CLOSED, 변경 전 실패 시 테이블 무변경). 허용목록은 엄격 파싱(형식오류 rc9, 비전역/루프백/사설/링크로컬/멀티캐스트/예약 rc10, 미해석 rc11).
2. `run-isolated-audit.sh`: 툴 존은 `--unshare-all`만(비밀값·CLI·`/etc/iaas` 마운트 없음, `--share-net` 없음). 클라이언트 존 option-b는 허용목록 엄격 검증 후 **빈 허용목록 거부 rc12**(`--negative-probe` 기본거부 경계 프로브만 예외), 실행 전 `sudo -n iaas-egress-allow verify` 통과 필수(불일치 rc13), 실행 중 주기적 verify 실패 시 샌드박스 TERM/KILL + rc70(`E_EGRESS_POLICY_LOST`), `/etc/resolv.conf` 미마운트(DNS 차단), auth는 `--tmpfs /codex-home`에 `--ro-bind` 후 `--remount-ro /codex-home`, 종료 후 hosts 스테이징 삭제·런 디렉터리 auth 사본 부재·모드 확인(`cleanup_confirmed`). 롤백 마커 존재 시 rc14. `--without-cli`로 첫 경계 시험에서 CLI 제외.
3. `apply-option-b.sh`: `--allow-auth-mirror` → rc25, `--allow-cli-copy` → rc26 로 **거부**(R1 경계 구축에서 실제 인증정보 미러·721MB CLI 복사 제외). auth 미러 미설치.

**수정 후 (전부 PASS)**
- `N03::tool_zone_argv_has_no_network_no_secrets`(argv에 `--share-net`·auth/CLI/iaas 경로 없음) · `client_zone_argv_mounts_ro_auth_tmpfs_and_no_resolv`(tmpfs+ro-bind+remount-ro, resolv.conf 없음, DART 경로 없음)
- `empty_allowlist_rejected_without_probe_flag`(rc12, `--negative-probe`만 허용) · `malformed_allowlist_rejected` · `non_global_and_unresolved_allowlist_rejected` · `applied_state_mismatch_refuses_launch`(rc13) · `policy_lost_mid_run_terminates_sandbox`(rc70, meta `policy_lost=true`) · `cleanup_confirmed_no_lingering_resources` · `rollback_lock_refuses_new_run`(rc14) · `world_accessible_auth_rejected`(rc8) · `live_dart_input_path_rejected`(rc5)
- `nft_table_has_ipv4_ipv6_rules_and_no_loopback` · `egress_helper_structure_tamper_detected`(loopback/extra rule/policy drop/drop 누락/uid 불일치 각 rc8) · `egress_helper_set_content_tamper_detected`(set 누락/추가 각 rc8) · `egress_helper_refresh_fail_closed_on_bad_config`(rc9/rc10, 테이블 무변경) · `egress_helper_init_collision_and_missing_table` · `egress_helper_apply_nft_failure_cleans_up` · `ipv4_and_ipv6_resolved_both_verified`
- `N02::apply_refuses_wrong_commit_revoked_and_acceptance` 및 `N03::apply_refuses_credential_mirror_and_cli_copy` — 적용기가 실제 인증정보·CLI를 읽지 않음
- `N01::probe_execution_error_vs_policy_denial`의 loopback 차단 분류 — 호스트 내부(루프백) 접근이 drop되어야 PASS

---

## 4. EB-N04 — 전용 사용자 권한·수집기 입출력 계약 (R1-D)

**원인**: `/srv/iaas`(0750 root:root)·`/etc/iaas`(0750 root:root)가 상위 탐색을 막아 `iaas-audit`가 자신의 `run`/`input`, 설정, (설치 시) auth 미러에 도달 불가. 검사 결과 JSON(최상위 `schema,work_id,...`)은 `event` 필드가 없어 수집기 `append` 계약과 불일치.

**수정**
1. 적용기 권한: `/srv/iaas` 0750 root:iaas-audit, `/srv/iaas/input` 0750 root:iaas-audit, `/srv/iaas/run` 0700 iaas-audit:iaas-audit, `/srv/iaas/intake` 1730 root:iaas-audit, `/etc/iaas` 0750 root:iaas-audit, `/etc/iaas/egress-allowlist.conf` 0640 root:iaas-audit, `/var/lib/iaas-evidence` 0750 root:iaas-audit, `prestate`/`rollback-archive`/`consumed` 0700 root:root, `/opt/iaas` 0755 root:root, `/usr/local/lib/iaas` 0755 root:root, 헬퍼 0755 root:root, sudoers 0440 root:root, 매니페스트 0644 root:root. 적용 전 `/srv`,`/var/lib`,`/etc`,`/usr/local/sbin`,`/usr/local/lib`의 other-x(traverse) 확인.
2. 검증기의 `iaas-audit` 접근 행렬(호스트 항목) — 경로 구성요소별 소유자/그룹/모드로 유효 권한을 계산: `run` rwx, `input` r-x·쓰기 거부, `/etc/iaas` traverse+허용목록 읽기, `prestate` x 거부, sudoers 읽기 거부, opc 원본 auth 읽기 거부.
3. **검사 → 수집기 계약 연결**: 검사 결과를 표준 이벤트 봉투 `iaas.event_envelope.1`로 감싸 `case_id`, `run_id`, 대상 버전(`target_version`), `approval_ref`, `execution_ref`, 원본 결과 해시(`raw_result_sha256`), 집계 해시(`aggregate_sha256`)를 기록하고 원본 결과를 별도 보존(원본 리포트 파일 + `payload.raw_result`). 수집기는 봉투 종류/스키마를 검증하고 기록 후 재조회로 원본-원장 결합을 확인. 베이스라인 `DurableStore` 레코드 최상위 레이아웃(`seq,case_id,prev_sha256,event,data,recorded_at,sha256`) 유지.

**수정 후 (전부 PASS)**
- `N04::compliant_permission_matrix_passes` · `broken_permissions_detected`(etc/iaas 0700, run 0750(래퍼 자체 rc5 E_RUNROOT 차단), input 0770, prestate 0750, opc auth 0644 + 홈 755 각각 FAIL) · `apply_sets_exact_permissions`(12개 경로 소유·그룹·모드 정확) · `apply_refuses_non_traversable_parent`(rc21)
- `raw_report_without_envelope_rejected_then_envelope_accepted`(원본 리포트 그대로 → 거부, 봉투로 감싸면 seq=1·readback OK·원장이 원본 결과 해시 결합) · `apply_then_verify_then_collect_e2e`(적용→음성 검사 23/23 PASS→collector append→verify OK)

---

## 5. EB-N05 — 트랜잭션 적용·롤백 순서·디스크 안전 (R1-E)

**원인**: 롤백 순서가 `nft 제거 → sudoers/auth → 헬퍼/디렉터리 → 프로세스 종료 → 사용자 삭제`라 감사 프로세스 생존 중 네트워크 보호가 먼저 해제됨. 기존 자원과 신규 자원 구분 없이 존재 여부로 삭제. 롤백 명령 오류 무시(`|| true`). 디스크 1GiB 단독 조건(721MB CLI 복사 가정 시 수백 MB 잔존 위험).

**수정**
1. **적용 전(prestate) 매니페스트**를 어떤 변경보다 먼저 기록(부모 디렉터리 소유·모드, 존재 여부, 실행/결정 바인딩). 이후 모든 생성 자원을 `created[]`에 kind/대상/소유/그룹/모드/uid/gid와 함께 순서대로 기록.
2. **충돌 거부**: 기존 사용자/그룹, 대상 경로(디렉터리·파일·sudoers), nft 테이블 중 하나라도 존재 → rc21 중단(재사용·부분 적용 없음, 소비 전 중단이라 승인도 소비하지 않음). 승인 소비 원장은 append-only 승인 감사 원장으로 사전 존재 허용(안전 권한만 확인).
3. **디스크 가드**: `/srv`,`/var/lib`,`/etc`,`/opt`,`/usr/local/*`의 각 파일시스템에서 `가용 >= worst_case(4 MiB + (CLI 복사 시 760 MB)) + 2 GiB` 여유 필요, 부족 시 rc22 무변경(dry-run 포함).
4. **트랜잭션 실패 처리**: 어떤 단계(디렉터리·헬퍼 설치·egress init·visudo 검증 등) 실패 시 동일 매니페스트로 `rollback.sh`를 자동 호출하고 rc24(자동 재실행 금지).
5. **롤백 순서(stop-before-unprotect)**:
   `1 신규 실행 차단(.ROLLBACK_IN_PROGRESS + run-root chmod 000)` → `2 TERM→grace→KILL` → `3 종료 확인: 잔존 시 rc30 ROLLBACK_FAILED(또는 PARTIAL/FAILED 구분), nft/sudoers/헬퍼/마커 **그대로 유지**하고 중단` → `4 증거 보존·run/input 아티팩트를 <evidence>/rollback-archive/<ts>/로 아카이브·sync` → `5 인증정보 접근 제거(이번 적용이 만든 미러만)` → `6 실행 권한 제거(sudoers·설치 헬퍼만)` → `7 네트워크 정책 제거(이번 적용이 만든 nft만)` → `8 이번 적용이 만든 자원만 역순 제거, 보존 증거/소비 원장은 root:root 0600/0700로 재소유 후 created 사용자·그룹만 userdel/groupdel` → `9 사후 상태 검증`.
   결과: `ROLLBACK_VERIFIED`(rc0) / `ROLLBACK_PARTIAL`(비치명적 잔존, rc31) / `ROLLBACK_FAILED`(치명 검사 실패, rc32) — 후자 둘은 자동 재실행·자동 인수·자동 복원 금지. 증거 원장과 승인 소비 원장은 기본 보존(별도 `--purge-evidence` + 전용 토큰 때만 원장 삭제, 소비 원장은 항상 보존).
6. CLI 복사·실제 auth 미러를 첫 경계 시험에서 제외(EB-N03와 동일).

**수정 후 (전부 PASS)**
- `apply_success_creates_manifest_and_state` · `apply_collision_refuses_without_reuse`(사용자/그룹/경로/nft, 상태 불변·소비 없음) · `apply_collision_each_kind_refused`(경로·sudoers 파일·nft 각각 rc21)
- `disk_guard_requires_two_gib_after_worst_case`(1 GiB avail → rc22, dry-run도 rc22) · `sudoers_validation_failure_rolls_back_to_verified` · `network_policy_failure_rolls_back_to_verified` · `mid_install_failure_rolls_back_to_verified`(각 rc24 + `ROLLBACK_VERIFIED`)
- `rollback_stop_before_unprotect_keeps_protections`(프로세스 잔존 rc30, nft/sudoers/헬퍼 보존 확인 → 종료 가능해지면 재실행 VERIFIED) · `rollback_ordering_and_archive`(단계 순서·아카이브에 run-meta/input 보존·원장 root:root 0600·소비 원장 보존·부모 /srv 0755 불변) · `rollback_partial_status_on_noncritical_leftover`(rc31 PARTIAL, nft는 제거됨) · `rollback_requires_manifest_and_dry_run_is_readonly` · `apply_rollback_restores_prestate_for_reapply_but_consumed_blocks`

---

## 6. EB-N06 — 독립 증거 관측 (R1-F)

**원인**: 수집기는 제출 이벤트를 원장에 추가하는 역할에 가까워 "실제 검사 수행·프로세스 출력 일치·실패 누락 여부·승인된 실행 여부·제출~기록 사이 변조"를 입증하지 못함. 입력 경로 무제한.

**수정**
1. **증거 종류 분리**: `append`는 `SUBMITTER_ASSERTED_EVENT`만 저장 가능(그 외 종류 `EVIDENCE_KIND_NOT_SUBMITTABLE` 거부). `COLLECTOR_OBSERVED_EVENT`는 `observe` 명령이 수집기(root) 자신이 승인 intake 파일을 읽어 sha256·크기·uid·mode를 계산해 기록. `verify`/`head`는 종류별 카운트와 함께 `independent_pass_promoted=false`, `external_anchor=NOT_CONFIGURED`를 항상 출력. 제출자 PASS가 독립 PASS로 자동 승격되지 않음.
2. **입력 채널 제한**: 기본 `/srv/iaas/intake`(1730 root:iaas-audit). realpath가 intake 밖이면 `EVIDENCE_PATH_NOT_APPROVED`, 심링크 `EVIDENCE_PATH_SYMLINK_REFUSED`, 비정규파일 `EVIDENCE_PATH_NOT_REGULAR_FILE`, 1MiB 초과 `EVENT_TOO_LARGE`, world 접근 비트 `EVIDENCE_FILE_WORLD_ACCESSIBLE`, root/iaas-audit 외 소유(실모드) `EVIDENCE_FILE_OWNER_INVALID`.
3. **암호 결합**: 봉투 `iaas.event_envelope.1` 필수 필드(`event_id`, `event`, `evidence_kind`, `case_id`, `run_id`, `execution_ref`, `approval_ref{decision_id,decision_sha256,execution_id}`, `target_version{package,manifest_sha256,commit}`, `raw_result_sha256`, `aggregate_sha256`, `ledger_head_sha256`, `issuer`, `issued_at`, `payload{raw_result,aggregate}`). `raw_result_sha256==canonical_sha256(payload.raw_result)`, `aggregate_sha256==canonical_sha256(payload.aggregate)`(null이면 64개 0), `ledger_head_sha256==현재 체인 헤드`(제네시스=64개 0) 불일치 거부.
4. **중복/재시도 구분**: 같은 `event_id`+같은 내용 → `EVIDENCE_DUPLICATE_EVENT`(rc8, `existing_seq`), 같은 `event_id`+다른 내용 → `EVIDENCE_EVENT_ID_CONFLICT`(rc8).
5. **부분 쓰기**: 기록 전 길이 보존 후 부족 쓰기 시 `ftruncate` 롤백 + fsync → `EVIDENCE_PARTIAL_WRITE`(rc7), 체인 정합 유지.
6. **재조회·헤드 대조**: 기록·fsync·디렉터리 fsync 후 원장을 다시 읽어 체인 검증·헤드==새 레코드 sha·건수 일치 확인(`readback_verified`), 불일치 `EVIDENCE_READBACK_FAILED`. 체인 손상·잘린 마지막 줄(`EVIDENCE_TRAILING_PARTIAL_LINE`) 시 `verify`/`head` rc1, `append` rc6 무기록.

**수정 후 (전부 PASS)**
- `N06::valid_append_head_binding_and_readback` · `raw_event_without_envelope_rejected` · `invalid_event_format_rejected` · `hash_and_head_binding_mismatch_rejected` · `submission_path_restrictions` · `chain_corruption_blocks_append_and_verify` · `partial_write_rolled_back` · `duplicate_and_conflict_detection` · `submitter_vs_collector_observation_separated` · `observe_outside_intake_refused` · `root_required_without_test_mode` · `head_after_tamper_and_readback_mismatch`
- `N04::raw_report_without_envelope_rejected_then_envelope_accepted` · `apply_then_verify_then_collect_e2e`

---

## 7. Astra §16.3 필수 회귀시험 묶음(A–E) 대응표

| 묶음 | 실패 유형(§16.3) | 대응 시험(전부 PASS) |
|---|---|---|
| A 결과 무결성 | 정상 전체 / 0건 / FAIL 1건 / 전체 FAIL / ID 누락 / 중복 / 예상 밖 / SKIP / 집계 입력 유실 / 집계기 종료 오류 / 원본-요약 불일치 / 프로브 실행 불능과 정책 차단 구별 | `N01` 25건 전체 (`prefix_baseline_*` 3건이 입력 유실·SKIP·프로브 오인의 반례 재현) |
| B 승인과 권위 | 정상 합성 / 서명 없음·실패 / 다른 케이스·커밋·환경 / 만료 / 철회 원장 미확보·손상 / 철회됨 / 중복 소비 / 동시 소비 경쟁 / 소비 후 중단 / 재시작 후 재사용 금지 / 실행 승인과 인수 구분 | `N02` 22건 전체 |
| C 환경 격리 | 툴 존 비밀값 부재 / auth 읽기 전용 / 승인 입력 읽기 전용 / DB 경로 부재 / 호스트 내부 무단 접근 차단 / 기본 외부 통신 차단 / IPv4·IPv6 동등 / 허용목록 공백·손상 / 기존 정책 불일치 / 갱신 실패 중단 / 실제 인증정보 미사용 / 종료 후 자원 잔존 | `N03` 19건 + `N01::sandbox_leak_fails_checks`·`N01::dns_resolved_fails`·`N01::blocked_probe_classification` · `N02::apply_refuses_wrong_commit_revoked_and_acceptance`(미러·CLI 제외 포함) |
| D 적용과 복구 | 사용자·그룹 충돌 / 경로 충돌 / 중간 설치 실패 / sudoers 검증 실패 / 네트워크 정책 구성 실패 / 디스크 부족 / 쓰기 실패 / 실행 프로세스 잔존 / 롤백 일부 실패 / 증거·입력 보존 / 기존 자원 무변경 / 복구 후 상태 불일치 | `N05` 12건 전체 + `N04::apply_sets_exact_permissions`·`apply_refuses_non_traversable_parent` |
| E 증거 수집 | 정상 추가 / 잘못된 형식 / 다른 케이스 / 원본-요약 불일치 / 잘못된 제출 경로 / 승인되지 않은 입력 유형 / 체인 오류 / 부분 쓰기 / 중복 기록 / 제출자 진술과 직접 관측 구분 / 재조회·헤드 일치 / 외부 보관 미완료 시 독립 PASS 승격 금지 | `N06` 12건 전체 + `N04` 계약 2건 |

`N04`의 권한·계약 6건은 D·E와 교차한다.

---

## 8. MINOR 백로그 처리 (`EB-M01~EB-M07`, `R12-M01`, `PATCH-M01~03`)

| ID | 항목 | R1 처리 |
|---|---|---|
| EB-M01 | 게시 후에도 매니페스트 `DRAFT_LOCAL_ONLY` 유지 | **해소(작성 시점)**: `00-CASE-MANIFEST.json`에 `authoring_state`/`publication_state` 분리 필드 도입, 단일 `status` 문자열로 게시 시점을 추정하지 않음 |
| EB-M02 | 게시 커밋과 "GitHub 쓰기 0" 시점 차이 | **해소(분리 기록)**: `publication_state=NOT_PUBLISHED_LOCAL_ONLY`, `github_writes_this_run=0` 명시. 게시는 이 작업에서 하지 않음(메인 세션이 D-03과 조율) |
| EB-M03 | 검사 개수 설명과 실제 목록 관리 | **해소**: `expected-ids.manifest.json`이 SSOT, 리포트 `counts.expected`는 매니페스트 길이에서 산출, 체크 목록은 리포트에 그대로 수록 |
| EB-M04 | 비용 증빙의 `VERIFIED` 출처 표현 | **문서상 정리**: `06-BILLING-EVIDENCE-01.md/.json`은 무수정 보존. R1 문서는 "HK UI 관찰 스냅샷(HK_DIRECT_UI_SCREENSHOT_ATTESTATION)이며 독립 재측정 아님"으로 표기하고 판정 라벨(`VERIFIED_ZERO` 등)은 그 스냅샷 문맥으로만 인용 |
| EB-M05 | 실제 서명 시험과 mock 시험 명칭 | **해소**: 테스트 더블을 `ed25519_sshsig.py`(실제 Ed25519 암호 + OpenSSH SSHSIG 형식)로 명명하고 `logs/results.json.environment`에 "실제 암호 / 실제 ssh-keygen 바이너리 NOT_RUN"을 분리 기록. 보고서에도 동일 표기 |
| EB-M06 | 공개 witness 저장소 메타데이터 범위 | **보류(DEFERRED)** — 공개 witness 저장소는 도입하지 않음(Astra 결정 유지), 수집기는 `external_anchor=NOT_CONFIGURED`로 표시 |
| EB-M07 | Option B 적용 예상 15~30분 | **예상치 유지(실측 아님)** — `04-REVISED-HK-APPLY-CARD.md`에 실측 전 예상치로만 표기 |
| R12-M01 / PATCH-M01~03 | 기존 비차단 항목 | 승계·변경 없음(MINOR 종결만을 위한 별도 라운드 만들지 않음) |

---

## 9. `NOT_RUN` 목록 (실환경에서만 가능 — 실제 `APPLY` 승인 단위로 이월)

| 항목 | 사유 |
|---|---|
| 실제 Oracle VM에서 `apply-option-b.sh --execute` | 운영 VM 변경은 승인 전 금지 |
| 실제 `iaas-audit` OS 사용자 생성·그룹·`userdel`/`groupdel` | 실제 VM 변경 |
| 실제 `nft` 적용·커널 테이블 적재·`nft list` 실제 출력 파싱 | 운영 VM 방화벽 변경 금지. 헬퍼의 구조/내용 검증 로직은 테스트 더블의 정규 텍스트로만 검증 |
| 실제 `bwrap` 네임스페이스(마운트·네트워크 격리·tmpfs 소멸) | 로컬 셸에 bwrap 없음. 인자 구성·정책·모니터 로직만 검증 |
| 실제 `ssh-keygen -Y verify` 바이너리 | 로컬 셸에 ssh-keygen 없음. Ed25519+SSHSIG 테스트 더블로 실제 암호 검증 |
| 실제 HK 개인키 생성·`EXECUTION_APPROVAL` 서명·실환경 결정 원장 등록/소비 | HK 권한·별도 승인 |
| 실제 Pickle App 일시중지·복원(TRACK A) | 실행 시점 HK 직접 조작 |
| 실제 `codex` 호출·실제 계정 인증정보 접근/미러·721MB CLI 복사 | 금지(제외). 플래그 거부 rc25/26으로 코드에서 차단 |
| 운영 DB 접근·실제 감사 입력 생성·외부 AI 호출 | 금지 |
| `FIELD-PILOT`·`REAL_663`·`HK-D7`·`DG-3~DG-6`·`D-03`·FV | 범위 밖 별도 승인 |
| 추가 비용 0의 기존 독립 관리 환경 존재 여부 확인 | 조사·변경하지 않음(UNVERIFIED 유지) |

---

## 10. 정직한 한계 (시험 환경)

- 테스트는 **합성 fixture + 임시 Ed25519 키 + 테스트 더블**로 수행했다. `fakesys.py`가 `id/getent/stat/sudo/install/nft/useradd/pgrep/pkill/visudo/systemctl/ss/df`를, `fake-bwrap.py`가 bwrap을, `ed25519_sshsig.py`가 `ssh-keygen -Y verify`를 대신한다. 실제 커널 nftables·bubblewrap·OpenSSH 바이너리의 동작은 `NOT_RUN`이다.
- 실제로 검증된 층: Python/bash 로직·분기·종료 코드, JSON 계약, Ed25519 서명/검증 암호 연산, `flock` 동시 소비 경쟁, 파일 모드 기반 접근 평가(실제 커널 `os.chmod` 적용), 아카이브·재소유·순서 로직, 원자적 소비(`O_CREAT|O_EXCL`), 부분 쓰기 롤백(`ftruncate`).
- 에뮬레이션 층: bwrap 네임스페이스/마운트, nft 규칙의 커널 적재·트래픽 차단, OS 사용자/그룹·sudoers 실제 집행, systemd/ss 상태.
- 테스트는 각 시험마다 별도 임시 루트에서 실행되고 종료 시 삭제되며, 임시 키는 패키지에 포함되지 않는다(`logs/results.json.environment.ephemeral_keys_deleted_at_end=true`).

## 11. 재현 방법

```bash
cd tests
IAAS_TEST_WORKERS=6 python3 run_tests.py        # 96 tests, prints per-test PASS/FAIL, writes logs/results.json + logs/test-run.log
python3 tools/sensitive_scan.py                 # 20 patterns -> PASS_0_HITS
bash -n ../02-SCRIPTS-R1/*.sh && python3 -m py_compile ../02-SCRIPTS-R1/iaas-collector.py
```
