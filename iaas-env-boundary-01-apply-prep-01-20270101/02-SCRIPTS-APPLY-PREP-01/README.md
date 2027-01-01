# 02-SCRIPTS-APPLY-PREP-01 — `IAAS-FIELD-ENV-BOUNDARY-01-APPLY-PREP-01` 최종 적용 경로 마감 스크립트 (오프라인 시험 완료 · 운영 VM 미실행)

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01-APPLY-PREP-01` (R1-PATCH-01 `993bbce9` 잔여 차단 `EB-P01~03` 단일 마감 패치)
- 성격: `FINAL_APPLY_PATH_CORRECTION / OFFLINE_IMPLEMENTATION_AND_REGRESSION / REAL_OS_TEST_PREPARATION / NO_PRODUCTION_MUTATION / NOT_AN_EXECUTION_APPROVAL`
- 기준: Astra `Handover v14.43` (`iaas-interop/inbox/IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01/reply-raw.txt` §§6–9, §11–13)
- 방향: **Option B 단일 유지** (`R2` 재설계·Option A 재비교·공개 witness 없음) · `BILLING-EVIDENCE-01` 스냅샷 무수정 승계
- 검증: 로컬 오프라인 시험 **147/147 PASS**, `bash -n` OK, `py_compile` OK, JSON 파싱 OK (`logs/`). 운영 VM·GitHub·Pickle App 실행 0회.

## 이번 패치에서 바뀐 것 (EB-P01 ~ EB-P03)

| 파일 | EB-P01 (보호된 prestate 접근·자동 롤백·출력 계측) | EB-P02 (collector 재검증 권한 계약) | EB-P03 (호스트·독립 PASS 판정) |
|---|---|---|---|
| `apply-option-b.sh` | ① 보호 읽기 전면 `sudo -n` 전환: manifest 상태(`PRESENT / ABSENT / ACCESS_DENIED / ERROR / INVALID`), 출력량 계측, 충돌·소비원장 프로브. ② `measure_output_bytes()`는 요구 파일(`REQUIRED_EVIDENCE_MISSING`)과 미생성 파일(`NOT_CREATED_YET`)과 접근/IO/sudo 실패(`MEASUREMENT_ERROR`)를 구분하며 **실패를 0바이트로 바꾸지 않는다**(변경 전 rc27 `E_EVIDENCE_MEASUREMENT`, 변경 후 자동 롤백 rc24). ③ 최종 적용 보고서는 자기 자신을 포함한 `output_bytes_used`(고정점 계산)를 기록하고, 설치 후 `manifest+report(+rollback report)`를 다시 계측해 `projected_final == final_measured <= limit`를 대조(불일치·초과 시 롤백). ④ `rollback_on_failure()`는 root 확인 manifest 상태로만 분기하며 `ACCESS_DENIED/ERROR`를 "변경 없음"으로 보고하지 않고 `MUTATION_STATE_UNCERTAIN`(rc29)으로 전환. ⑤ 자원 생성 후 manifest 갱신 실패 → `MUTATION_STATE_UNCERTAIN / RECOVERY_REQUIRED / AUTOMATIC_RETRY_FORBIDDEN`(rc29) + `state-uncertain-<EXEC>.json`(best effort, root 0600), 소비 기록 보존, 자동 재시도 금지. ⑥ wall-clock 감시자(watchdog)가 `max_elapsed_seconds` 초과 시 정지 중인 단계 자식을 TERM/KILL → 경과 상한을 실제로 강제 | – | – |
| `rollback.sh` | ① 보호 트리(prestate 0700, run 0700/부모 0750, `/etc/sudoers.d` 0750, evidence 0750)에 대한 존재·신원 판정을 전부 `sudo -n` 프로브(`ro_probe_refresh`)로 전환하고 `ABSENT`와 `ACCESS_DENIED/ERROR`를 구분, 프로브 실패는 `ROLLBACK_FAILED rc32`(fail-closed). ② 아카이브 디스크 가드 `sudo -n df`. ③ 단계 1·4·5·6·8·9의 존재 검사·자원 신원 확인·잔존 검증을 프로브 캐시/신선 프로브로 대체(opc에게 보이지 않는 보호 디렉터리에서도 sudoers·run·etc 제거, 잘못된 "absent" 판정 금지) | – | – |
| `iaas-collector.py` | – | ① 승인 소비 원장·prestate 증거를 읽는 단일 제한 신뢰 구성요소로 통일: production에서 `verify`/`head`도 `sudo -n /usr/local/sbin/iaas-collector verify|head IAAS-*`(root)만 허용, 비root 직접 호출은 rc3 `ROOT_REQUIRED`(원장 읽기 전). ② `load_consumption()`이 `EVIDENCE_CONSUME_LEDGER_ACCESS_DENIED` / `EVIDENCE_CONSUME_LEDGER_UNAVAILABLE`(부재) / `EVIDENCE_APPROVAL_NOT_CONSUMED`(레코드 부재)를 구분. ③ 출력은 최소 요약 키(ok/reason_codes/count/head_sha256/case_id/evidence_counts_by_kind/independent_pass_promoted/external_anchor)만 노출, 원장 원문·해시 필드 미노출 | ① `target_host` 자기 비교 제거: collector가 `/etc/machine-id`에서 호스트를 **독립 측정**하고 `소비 원장 target_host == 측정 호스트 == 봉투 target_host == 적용 보고서 host_measured`(root 전용 prestate `apply-report-<EXEC>.json`을 소비 레코드 sha256·execution/decision/commit/manifest/case·apply_state로 결합)를 대조. ② 거버넌스 이벤트(`NEGATIVE_CHECKS_RESULT`)의 `overall/verdict/evidence_complete/counts/integrity/aggregate`를 제출 원본에서 가져오지 않고, root 소유 설치 매니페스트(`/usr/local/lib/iaas/expected-ids.manifest.json`)의 단계별 기대 ID 집합(build 24 / field-egress 26)과 실제 검사 항목으로 **독립 재계산**. 누락·중복·빈 결과·예상 외 ID·FAIL·SKIP·PROBE_ERROR·INCOMPLETE가 있는 PASS 주장은 `EVIDENCE_PASS_CLAIM_REJECTED`로 거부. 일관된 FAIL/INCOMPLETE 증거는 보존(`FAIL_EVIDENCE_PRESERVED`/`INCOMPLETE_EVIDENCE_PRESERVED`)하되 PASS 승격 없음(`independent_pass_promoted=false` 유지) |
| `sudoers-iaas-audit` | – | 5명령 제한 조각: `iaas-egress-allow refresh`, `iaas-egress-allow verify`, `iaas-collector append *`, `iaas-collector verify IAAS-*`, `iaas-collector head IAAS-*` — 와일드카드는 `IAAS-*` 케이스 ID로 축소, 임의 파일 읽기·범용 명령 없음. 원장 소유·모드(0700 root) 완화 없음 | – |
| `ARTIFACT-MANIFEST.sha256` | 설치 파일 10종 측정 SSOT 재계산(이 파일의 sha256이 서명 대상 `target_manifest_sha256`) | | |
| `verify-hk-decision.sh`, `verify-boundary-negatives.sh`, `run-isolated-audit.sh`, `iaas-egress-allow.sh`, `expected-ids.manifest.json`, `hk-decision.schema.json`, `egress-allowlist.conf.template` | 변경 없음 (R1-PATCH-01 그대로) | | |

## 실행 프로필 (변경 없음)

```text
IAAS_EXECUTION_PROFILE=production  (기본값)
  - --hk-now / --verifier / --scripts-dir / 비어 있지 않은 IAAS_ROOT_PREFIX / IAAS_SSH_KEYGEN 오버라이드 거부
  - 서명 유효기간은 신뢰된 시스템 시각으로만 검사
IAAS_EXECUTION_PROFILE=offline-test
  - 오프라인 회귀 하네스 전용: 고정 시각·테스트 ssh-keygen·합성 루트·테스트 원장 허용
```

## 새 CLI 요약 (승인 카드 명령과 동일)

```text
apply-option-b.sh --execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B \
  --hk-decision F --hk-signature F --hk-allowed-signers F \
  --hk-revocations-dir DIR --hk-consume-ledger /var/lib/iaas-decisions/consumed \
  --execution-id EXEC-... --expected-case ID --expected-commit HEX40 \
  --expected-manifest-sha256 <sha256 of ARTIFACT-MANIFEST.sha256> \
  --expected-host <measured host id>

sudo -n /usr/local/sbin/iaas-collector append IAAS-FIELD-ENV-BOUNDARY-01 <봉투.json>
sudo -n /usr/local/sbin/iaas-collector verify IAAS-FIELD-ENV-BOUNDARY-01
sudo -n /usr/local/sbin/iaas-collector head   IAAS-FIELD-ENV-BOUNDARY-01

/usr/local/sbin/iaas-verify-boundary-negatives --mode option-b --stage build \
  --blocked-probe-ip <미승인 주소> --report <리포트 경로>

rollback.sh --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01 \
  --mode option-b --prestate-manifest F [--report FILE]
  (--purge-evidence 거부)
```

## 종료 코드 (신규·기존)

```text
apply: 2 args/profile · 4 confirm/user/sudo · 5 도구/소스 누락 · 20 HK 인자/호스트 · 21 충돌/사전점검
       22 디스크 · 23 승인 소비 · 24 적용 실패/자동 롤백 실행 · 25/26 제외 플래그
       27 서명 상한(경과·출력·임시·디스크) 또는 E_EVIDENCE_MEASUREMENT(계측 불능)
       28 측정 대상 불일치 / DART 무영향 미확인 · 29 MUTATION_STATE_UNCERTAIN(또는 사전 보호 프로브 실패)
rollback: 30 차단/프로세스 잔존 · 31 PARTIAL · 32 FAILED(신원 변경·예상 밖 내용·보호 프로브 실패) · 33 아카이브 보존 실패
```

## 절대 하지 않는 것
- DART 서비스(`dart-monitor`·`dart-collab`·`codex-watch`·runner `oracle-dart2`) 시작·중지·재시작·유닛 수정
- `opc` sudoers 변경, firewalld 존, 기존 `ip filter`/`ip6 filter` 테이블 수정
- 운영 DB·`/home/opc/dart*`·`/home/opc/.codex/auth.json` 원본 접근/쓰기, 실제 인증정보 미러, 721MB CLI 복사(플래그 거부)
- 증거 영구 삭제, 소비 원장 소유권·권한 완화(0700 root 유지)
- 외부 AI 모델 호출, GitHub 쓰기·푸시·App 변경
