# 04 — (수정) HK 적용 승인 카드 초안 — `IAAS-FIELD-ENV-BOUNDARY-01-APPLY` (OS-VAL-PREP-01 AP-S01~S03 반영)

- 성격: **초안(`REVISED CARD DRAFT`)이며 승인 발급이 아니다.** 이 카드로 어떤 변경도 실행되지 않았다.
- 선행 조건: `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01` 패키지(`iaas-env-boundary-01-os-val-prep-20270102`, 기준 `APPLY-PREP-01` `e3b7f608`)에 대한 **Astra 독립 원문 대조 통과**(AP-S01~S03 종결) + **HK 본인 기기 ed25519 서명 `EXECUTION_APPROVAL`** 발급. 실제 서명 대상은 **수정 완료본의 신규 게시 커밋과 수정된 설치 매니페스트(`02-SCRIPTS-OS-VAL-PREP/ARTIFACT-MANIFEST.sha256`)·실측 호스트**이며, `APPLY-PREP-01`(`e3b7f608`)이나 `R1-PATCH-01`(`993bbce9`) 커밋을 승인 대상으로 재사용하지 않는다.
- 경계(현재): `iaas_only=true` · `d03_mixed=false` · `approval_issued=false` · `approval_consumed=false` · `field_pilot_authorized=false` · `real_execution=BLOCKED` · `authoring_state=LOCAL_PACKAGE_READY` · `publication_state=NOT_PUBLISHED_LOCAL_ONLY`
- 비용: `additional_charge_ceiling_microusd=0` · `actual_billing_microusd=null` · 유료 크레딧·자동 충전 사용 없음. `06-BILLING-EVIDENCE-01.md/.json`은 HK UI 관측 스냅샷(무수정 승계, 재요청 없음).
- 예상 소요: **15~30분(실측 전 예상치)** — 실제 소요는 적용 후 기록.

---

## 1. 이번 승인 단위가 하는 일 (정확한 목록)

1. **측정 대상·호스트·시간·상한 결합 검증 + root 전용 원장 1회 소비**:
   - `apply-option-b.sh`가 설치 파일 10종을 **실제로 재해시**해 `ARTIFACT-MANIFEST.sha256`와 대조하고, 이 파일의 sha256이 서명 `target_manifest_sha256`·`--expected-manifest-sha256`과 같아야 한다(변조·누락·초과 시 rc28, 소비·변경 0). `$SRC`가 git 체크아웃이면 `HEAD == --expected-commit`도 확인.
   - `/etc/machine-id`에서 호스트 신원(`iaas-host-v1-<sha256[:32]>`)을 **측정**해 `--expected-host`·서명 `target_host`·`approved_hosts`와 일치해야 한다(불일치 rc20).
   - production 프로필(기본)에서는 `--hk-now`·`--verifier`·`--scripts-dir`·비어 있지 않은 `IAAS_ROOT_PREFIX`·`IAAS_SSH_KEYGEN`·`IAAS_CONSUME_DIR` 오버라이드가 거부된다(유효기간은 시스템 시각으로 판정).
   - 승인 소비는 검증기를 `sudo -n`(실제 uid 0)으로 호출해 **root:root 0700 원장** `/var/lib/iaas-decisions/consumed`에서만 수행하고, 직후 그 레코드를 root 권한으로 **재판독**해 decision sha256·execution_id·host·commit·측정 manifest sha·case 일치를 확인한다(불일치 rc23, 변경 0).
2. **상한 집행(EB-P01 강화)**: 서명된 `execution_limits` 8필드가 필수(비null·정수·범위)이며 적용 중 경과시간·증거 출력량·임시 저장·최소 여유 디스크를 실제로 검사한다.
   - 보호된 prestate·evidence 파일 측정은 전부 `sudo -n`(real root)으로만 수행하고, 접근 거부·I/O·sudo 실패는 `MEASUREMENT_ERROR`(0바이트로 계산 금지)다. 필수 증거 부재는 `REQUIRED_EVIDENCE_MISSING`, 미생성 파일만 `NOT_CREATED_YET`로 구분한다.
   - 최종 적용 보고서는 자기 자신을 포함한 `output_bytes_used`(고정점)를 기록하고, 설치 후 실제 `manifest+report` 바이트를 재계측해 `projected_final == final_measured <= limit`을 대조한다(불일치·초과 시 자동 롤백 rc24).
   - `max_elapsed_seconds`는 wall-clock 감시자(watchdog)가 **정확한 기한(apply_started + limit)**에 정지 중인 단계 자손 전체를 TERM→(1초 유예)→KILL로 종료하고, 직접 신호가 불가한 권한 상승 자손은 `sudo -n kill`로 재시도하며, **각 PID의 종료(부재 또는 zombie)를 확인**한다. 감시자 이벤트(`iaas.env_boundary.watchdog_event.1`)와 롤백 보고서 `timing` 블록은 `apply_started_at / deadline_at / watchdog_triggered_at / mutation_stopped_at / rollback_started_at / rollback_completed_at`을 **분리 기록**한다. 종료 확인 실패·이벤트 누락·손상은 fail-closed(롤백 `watchdog_termination_confirmed=false`, `ROLLBACK_FAILED` rc32)이며, 기한 초과에도 필수 복구·증거 보존은 생략하지 않는다.
   - 초과 시 거부 rc27(변경 전) 또는 자동 롤백 rc24(변경 후). 모델 요청·유료 사용·실제 인증정보 접근·운영 DB 작업 상한은 0으로 고정·기록된다.
3. **적용 전 prestate 매니페스트**(root:root 0600) 기록 후 충돌(기존 사용자/그룹/경로/nft/sudoers — 보호 부모 경로 포함 `sudo -n` 프로브로 검사)이 있으면 **중단**(rc21, 변경 0). 충돌·소비원장 상태 프로브 실패는 fail-closed(rc21/rc24).
4. **디스크 가드**: 대상 파일시스템마다 `가용 >= worst_case + max(2 GiB, 서명된 min_free_disk_bytes)` (부족 시 rc22, 변경 0).
5. **생성(추가만, 기존 파일 내용 수정 0)**:
   - 그룹/사용자 `iaas-audit`(system, nologin)
   - `/srv/iaas`(0750 root:iaas-audit) · `input`(0750 root:iaas-audit) · `run`(0700 iaas-audit) · `intake`(1730 root:iaas-audit)
   - `/var/lib/iaas-evidence`(0750 root:iaas-audit) · `prestate`·`rollback-archive`(0700 root:root) · `/var/lib/iaas-decisions/consumed`(0700 root:root, 승인 소비 원장)
   - `/etc/iaas`(0750 root:iaas-audit) · `egress-allowlist.conf`(0640 root:iaas-audit, 빈 목록 = 전면 차단) · `/opt/iaas`(0755) · `/usr/local/lib/iaas`(0755)
   - 헬퍼 5종(`/usr/local/sbin/iaas-{collector,egress-allow,run-isolated-audit,verify-boundary-negatives,verify-hk-decision}`) + 예상 ID 매니페스트(`/usr/local/lib/iaas/expected-ids.manifest.json`)
   - nft 테이블 `inet iaas_egress`(uid `iaas-audit` 한정: 승인 전역 유니캐스트 IPv4/IPv6 TCP/443 accept, 그 외·루프백·호스트 내부 전부 drop — loopback accept 없음, drop 규칙에 `counter` 문장 포함, 구조·set 내용 검증 통과 시에만 성공)
   - `/etc/sudoers.d/90-iaas-collector`(0440 root:root, `iaas-audit`에게 **5명령만**: `iaas-egress-allow refresh|verify`, `iaas-collector append *`, `iaas-collector verify IAAS-*`, `iaas-collector head IAAS-*` — `visudo -c -f` 실패 시 자동 롤백). 원장 소유·모드 완화 없음.
6. **제외(코드로 거부)**: 실제 계정 인증정보 미러(rc25) · 721MB codex CLI 복사(rc26) · 실제 모델 호출 · 운영 DB 접근 · 실제 감사 입력 · 증거 영구 삭제(`--purge-evidence` rc2).
7. **중간 실패 시** 동일 매니페스트로 `rollback.sh` 자동 실행(rc24, 감시자 기동 시 `--watchdog-event` 전달). 자동 롤백 진입 시 보호된 매니페스트 상태는 `sudo -n`으로만 확인하며 `PRESENT / ABSENT / ACCESS_DENIED / INVALID`를 구분한다. 접근 불가·손상·자원 생성 후 매니페스트 갱신 실패는 **`MUTATION_STATE_UNCERTAIN` / `RECOVERY_REQUIRED` / `AUTOMATIC_RETRY_FORBIDDEN`(rc29)** 으로 기록하고, 변경 없음·복구 완료로 보고하지 않으며 소비 기록은 보존한다.
   롤백 순서: `신규 실행 차단 → 프로세스 종료·확인(잔존 시 보호 유지 중단 rc30) → 아카이브(엄격 순회: `os.scandir` 기반 매니페스트·fsync, 디렉터리 조회/순회 오류와 특수 파일은 실패로 처리, `os.walk` 오류 무시 없음) 복사+sha256 대조+fsync+sync+소유권 설정 검증(실패 시 원본 유지·삭제 중단 rc33; 실패 보고는 `ORIGINAL_PATH_PRESENT` / `ORIGINAL_CONTENT_VERIFIED` / `PRESERVATION_UNVERIFIED`를 구분, 디스크 가드는 `sudo -n df`) → 인증정보/실행권한 제거 → nft 정책 제거 → 이번 적용이 만든 자원만 역순 제거 → 사후 검증(보호 경로 프로브 포함)`. **삭제 범위(AP-S01, 구현과 정확히 일치)**: ① 일반 생성 디렉터리·파일은 신원(owner/group/mode) 일치 시에만, 디렉터리는 `rmdir`만(예상 밖 내용은 보존). ② `run/input` 트리는 **검증된 아카이브(manifest 일치·fsync·sync·소유/권한 완료)가 있고 현재 트리가 아카이브 manifest와 정확히 동일(순회 오류 없음)하며 신원이 일치할 때만** 재귀 제거한다. ③ 검증된 아카이브가 없으면 **재귀 제거 금지** — 정상 조회로 빈 디렉터리임이 확인된 경우에만 롤백 소유 `.ROLLBACK_IN_PROGRESS`(run 루트) 명시 제거 후 `rmdir`; 내용 존재 시 보존, 조회/순회 오류 시 보존 + `directory_listing_verified=false`·rc32. 증거 원장·승인 소비 원장은 항상 보존.
8. **상태 토큰 분리**: `APPLY_STATE=APPLIED` ≠ `APPLY_EVIDENCE_COMPLETE` ≠ `DART_UNAFFECTED_VERIFIED` ≠ `BOUNDARY_ACCEPTED`(항상 false). DART 무영향(유닛 4/4 + sshd 22 + postgres 5432) 미확인 시 rc28이며 전체 성공을 주장하지 않는다.
9. **무변경**: `opc` sudo, `dart-monitor`·`dart-collab`·`codex-watch`·runner `oracle-dart2`, `sshd`, firewalld 존, 기존 `ip filter`/`ip6 filter`, `/home/opc/dart*`, 운영 DB, `auth.json` 원본.

---

## 2. 실행 명령 (HK 승인 후에만 — 지금 실행 금지)

```bash
# 0) (TRACK A, 별도) rhk103-iaas-lab 에서 Pickle App Suspend — 실행 시점 HK 직접 조작
#    실행 시점 확인란(비워 둠): [ ] Pickle App Suspend 완료 확인 (화면 근거는 HK 보관, 원문 미포함)

# 1) 적용 (opc) — production 프로필(기본). 실측 플레이스홀더는 실행 전에만 확정:
#    <MEASURED-HOST-ID>          = iaas-host-v1-<sha256(/etc/machine-id)[:32]> 실측값
#    <MEASURED-ARTIFACT-SHA256>  = sha256sum ARTIFACT-MANIFEST.sha256 실측값 (서명 target_manifest_sha256과 동일)
apply-option-b.sh --execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B \
  --hk-decision <HK-DEC-YYYYMMDD-NNNN.json> \
  --hk-signature <HK-DEC-YYYYMMDD-NNNN.json.sig> \
  --hk-allowed-signers <allowed_signers> \
  --hk-revocations-dir <revocations-dir> \
  --hk-consume-ledger /var/lib/iaas-decisions/consumed \
  --execution-id EXEC-<YYYYMMDD>-<NNNN> \
  --expected-case IAAS-FIELD-ENV-BOUNDARY-01 \
  --expected-commit <HEX40: OS-VAL-PREP-01 패키지 게시 커밋> \
  --expected-manifest-sha256 <MEASURED-ARTIFACT-SHA256> \
  --expected-host <MEASURED-HOST-ID>

# 2) 경계 음성 검사 (iaas-audit, build 단계 -> OFFLINE_BOUNDARY_TEST_PASS, fail-closed)
/usr/local/sbin/iaas-verify-boundary-negatives --mode option-b --stage build \
  --blocked-probe-ip <미승인 주소> --report <리포트 경로>

# 3) 결과를 표준 이벤트 봉투로 감싸 수집기에 기록·재조회 (iaas-audit; 수집기는 sudoers 5명령으로 root 실행)
#    봉투 필수 필드: approval_ref, execution_ref, target_version, target_host(측정 호스트),
#    payload.raw_result(24건 검사 전체), aggregate. 봉투는 이 실행의 실제 서명 결정 sha256·실제 소비 레코드·
#    실제 적용 보고서·전체 리포트·집계에서 생성해야 하며, 수집기가 root 전용 소비 원장·적용 보고서·측정 호스트와
#    대조하고 실제 검사 항목에서 PASS 의미를 독립 재계산한다(불일치·허위 PASS 거부).
sudo -n /usr/local/sbin/iaas-collector append IAAS-FIELD-ENV-BOUNDARY-01 <봉투.json>
sudo -n /usr/local/sbin/iaas-collector verify IAAS-FIELD-ENV-BOUNDARY-01
sudo -n /usr/local/sbin/iaas-collector head   IAAS-FIELD-ENV-BOUNDARY-01

# 4) 되돌리기 (opc) — 매니페스트 필수, 영구 삭제 옵션 없음
rollback.sh --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01 \
  --mode option-b --prestate-manifest <prestate-EXEC-....json> --report <경로>
```

- `verify`/`head`는 더 이상 비특권 직접 실행이 아니다. 비특권 직접 호출은 원장을 읽기 전에 rc3 `ROOT_REQUIRED`로 거부되며, 승인 카드는 `sudo -n` 경로만 사용한다(원장 0700 root 유지, 감사 사용자에게 반환되는 것은 `ok/reason_codes/count/head_sha256/evidence_counts_by_kind/independent_pass_promoted/external_anchor` 최소 요약뿐이다).
- `field-egress` 단계(`--stage field-egress --approved-host <승인 호스트>`)는 **별도 HK 허용** 없이는 수행하지 않는다. build 단계 결과는 `OFFLINE_BOUNDARY_TEST_PASS`이며 `FIELD_EGRESS_VERIFIED`가 아니다(기준 ID 24개/26개). 음성 검사가 `INCOMPLETE` 또는 실패(rc≠0)면 PASS가 아니다. 시간초과/경로없음/DNS 실패는 정책 관측(`verified=yes`+`drop_packets`)과 커널 drop 카운터 증가가 함께 확인될 때만 정책 차단 PASS다.

---

## 3. 서명할 `EXECUTION_APPROVAL` 레코드 초안 (값 미확정 · 서명 없음)

```json
{
  "schema": "iaas.hk_decision.1",
  "decision_id": "HK-DEC-<YYYYMMDD>-<NNNN>",
  "decision_type": "EXECUTION_APPROVAL",
  "action": "ISSUE",
  "case_id": "IAAS-FIELD-ENV-BOUNDARY-01",
  "authority": "HK",
  "issued_by_non_hk": false,
  "issued_at": "<ISO-8601+09:00>",
  "valid_from": "<ISO-8601+09:00>",
  "valid_until": "<ISO-8601+09:00>",
  "revoked": false,
  "single_use": true,
  "decision_scope": {
    "option": "option-b",
    "approved_hosts": ["<MEASURED-HOST-ID>"],
    "allowed_actions": ["apply-option-b", "verify-boundary-negatives", "collector-append"],
    "forbidden_actions": ["db_access", "live_model_call", "paid_credits", "credential_copy"],
    "execution_limits": {
      "max_elapsed_seconds": 1800,
      "max_output_volume_bytes": 1048576,
      "max_temp_storage_bytes": 16777216,
      "min_free_disk_bytes": 2147483648,
      "max_model_service_requests": 0,
      "max_paid_usage_microusd": 0,
      "max_real_credential_accesses": 0,
      "max_production_db_operations": 0
    }
  },
  "target": {
    "package": "iaas-env-boundary-01-os-val-prep-20270102",
    "option": "option-b",
    "target_commit": "<HEX40: OS-VAL-PREP-01 패키지 게시 커밋>",
    "target_manifest_sha256": "<MEASURED-ARTIFACT-SHA256: ARTIFACT-MANIFEST.sha256의 sha256>",
    "target_host": "<MEASURED-HOST-ID>"
  },
  "evidence_refs": ["IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-PREP-01", "06-BILLING-EVIDENCE-01"]
}
```

- `execution_limits`는 **8필드 전부 필수·비null**이다. 위 수치는 구축 단계 초안값이며 HK가 서명 레코드에서 확정한다(미확정·null·문자열·누락·금지 0값 위반은 verifier가 rc11으로 거부하고 실행에 도달하지 않는다). 경과·출력·임시·여유 디스크는 적용 중 실제로 집행된다(출력량은 최종 적용 보고서를 포함해 사후 대조).
- `revocation_state`/`consumption_state`는 레코드에 자기선언하지 않는다(검증기가 철회 원장·root 전용 소비 원장에서 파생).
- 철회: 같은 방식으로 `action: "REVOKE"`, `revokes: "<decision_id>"`인 서명 레코드를 철회 원장(`revocation-ledger.json` + `revoke-*.json(.sig)`)에 추가한다. 철회 원장 조회 불가·손상은 FAIL_CLOSED.

---

## 4. 합격 기준 (적용 단계에서 확인)

1. `apply-option-b.sh --execute`가 측정 대상·호스트 확인 → sudo(root) 승인 소비·재판독 → rc0, `prestate-EXEC-...json` `status=APPLIED`, `apply-report-EXEC-...json`의 `apply_state=APPLIED`·`evidence_complete=true`·`dart_unaffected_verified=true`·`boundary_accepted=false`·`enforcement.output_bytes_used == manifest+report 실제 바이트`(`output_bytes_accounting.output_bytes_projected_final` 일치, `OUTPUT_BYTES_FINAL_MEASURED` 출력).
2. `apply` 직후 설치된 `/usr/local/sbin/iaas-verify-boundary-negatives --mode option-b --stage build` → **24/24 PASS, verdict `OFFLINE_BOUNDARY_TEST_PASS`, `evidence_complete=true`, INCOMPLETE 0**.
3. 실제 산출물(실제 서명 결정·실제 소비 원장 레코드·실제 적용 보고서 host_measured·측정 호스트)에서 생성한 결과 봉투를 `sudo -n /usr/local/sbin/iaas-collector append` → `ok=true`, `readback_verified=true`, `governed_result_classification=PASS_CLAIM_INDEPENDENTLY_VERIFIED`; `sudo -n ... verify`·`head` 체인 OK·head 일치·`independent_pass_promoted=false`. 다른 실행·승인·대상·호스트·집계·검사 집합 불일치 봉투는 거부되어야 한다.
4. `rollback.sh` dry-run 출력 검토(매니페스트 필수, sudo 판독). 실제 롤백 시 아카이브 sha256 대조·fsync·sync·소유권 설정이 통과한 뒤에만 원본이 제거되고, 실패 시 원본 유지·rc33(경로 존재와 내용 검증 상태를 분리 보고). 검증된 아카이브가 없는 `run/input`은 빈 디렉터리 확인 시에만 `rmdir`로 제거되며 재귀 삭제는 하지 않는다. 조회/순회 오류는 보존 + 실패(rc32)다. 기한 초과 롤백은 보고서 `timing`의 분리 시각·`watchdog_termination_confirmed`를 확인하며, 종료 미확인·이벤트 손상 시 `ROLLBACK_FAILED`로 성공을 주장하지 않는다. `MUTATION_STATE_UNCERTAIN`이 나온 경우 성공·변경 없음·복구 완료로 보고하지 않는다.
5. DART 무영향: live 유닛 4/4 active, sshd 22 리스닝, postgres 5432 리스닝, `opc` sudo 유지(적용기 로그·롤백 리포트).

## 5. 현재 상태 요약

```text
approval_issued        = false
approval_consumed      = false
field_pilot_authorized = false
real_execution         = BLOCKED
real_vm_changes        = 0
github_writes          = 0
push_performed         = false
pickle_app_suspend     = [ 실행 시점 확인란 비움 — HK 직접 조작 ]
HK_AUTHORITY_LEDGER    = NOT_AVAILABLE_IN_REAL_ENV (런타임 미연결, FAIL_CLOSED)
```
