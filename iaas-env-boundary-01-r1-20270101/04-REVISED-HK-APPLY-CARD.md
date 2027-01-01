# 04 — (수정) HK 적용 승인 카드 초안 — `IAAS-FIELD-ENV-BOUNDARY-01-APPLY`

- 성격: **초안(`REVISED CARD DRAFT`)이며 승인 발급이 아니다.** 이 카드로 어떤 변경도 실행되지 않았다.
- 선행 조건: `IAAS-FIELD-ENV-BOUNDARY-01-R1` 수정 패키지에 대한 **Astra 독립 원문 대조 통과** + **HK 본인 기기 ed25519 서명 `EXECUTION_APPROVAL`** 발급.
- 경계(현재): `iaas_only=true` · `d03_mixed=false` · `approval_issued=false` · `approval_consumed=false` · `field_pilot_authorized=false` · `real_execution=BLOCKED`
- 비용: `additional_charge_ceiling_microusd=0` · `actual_billing_microusd=null` · 유료 크레딧·자동 충전 사용 없음. `06-BILLING-EVIDENCE-01.md/.json`은 HK UI 관측 스냅샷(무수정 승계, 재요청 없음).
- 예상 소요: **15~30분(실측 전 예상치, EB-M07)** — 실제 소요는 적용 후 기록.

---

## 1. 이번 승인 단위가 하는 일 (정확한 목록)

1. **HK 결정 검증 + 1회 소비**: `verify-hk-decision.sh`가 서명·스키마·유형(`EXECUTION_APPROVAL`)·유효기간·대상 바인딩(커밋·매니페스트 sha256·호스트·option-b·허용 작업)·**필수 철회 원장**을 통과해야 하며, `apply-option-b.sh`가 적용 직전 `--consume-ledger`로 승인을 **원자적으로 1회 소비**한다(재사용 불가).
2. **적용 전 prestate 매니페스트** 기록 후, 충돌(기존 사용자/그룹/경로/nft/sudoers)이 있으면 **중단**(rc21, 변경 0).
3. **디스크 가드**: 대상 파일시스템마다 `가용 >= worst_case + 2 GiB` 필요(부족 시 rc22, 변경 0).
4. **생성(추가만, 기존 파일 내용 수정 0)**:
   - 그룹/사용자 `iaas-audit`(system, nologin)
   - `/srv/iaas`(0750 root:iaas-audit) · `input`(0750 root:iaas-audit) · `run`(0700 iaas-audit) · `intake`(1730 root:iaas-audit)
   - `/var/lib/iaas-evidence`(0750 root:iaas-audit) · `prestate`·`rollback-archive`(0700 root:root) · `/var/lib/iaas-decisions/consumed`(0700 root:root, 승인 소비 원장)
   - `/etc/iaas`(0750 root:iaas-audit) · `egress-allowlist.conf`(0640 root:iaas-audit, 빈 목록 = 전면 차단) · `/opt/iaas`(0755) · `/usr/local/lib/iaas`(0755)
   - 헬퍼 5종(`/usr/local/sbin/iaas-{collector,egress-allow,run-isolated-audit,verify-boundary-negatives,verify-hk-decision}`) + 예상 ID 매니페스트(`/usr/local/lib/iaas/expected-ids.manifest.json`)
   - nft 테이블 `inet iaas_egress`(uid `iaas-audit` 한정: 승인 전역 유니캐스트 IPv4/IPv6 TCP/443 accept, 그 외·루프백·호스트 내부 전부 drop — loopback accept 없음, 구조·set 내용 검증 통과 시에만 성공)
   - `/etc/sudoers.d/90-iaas-collector`(0440 root:root, `iaas-egress-allow refresh|verify` + `iaas-collector append *` 3명령, `visudo -c -f` 검증 실패 시 자동 롤백)
5. **제외(R1에서 코드로 거부)**: 실제 계정 인증정보 미러(rc25) · 721MB codex CLI 복사(rc26) · 실제 모델 호출 · 운영 DB 접근 · 실제 감사 입력.
6. **중간 실패 시** 동일 매니페스트로 `rollback.sh` 자동 실행(rc24). 롤백은 `신규 실행 차단 → 프로세스 종료·확인(미확인 시 보호 유지 중단) → 증거 아카이브·sync → 인증정보/실행권한 제거 → nft 정책 제거 → 이번 적용이 만든 자원만 역순 제거·보존 파일 root 재소유 → 사후 검증`. 증거 원장·승인 소비 원장은 기본 보존.
7. **무변경**: `opc` sudo, `dart-monitor`·`dart-collab`·`codex-watch`·runner `oracle-dart2`, `sshd`, firewalld 존, 기존 `ip filter`/`ip6 filter`, `/home/opc/dart*`, 운영 DB, `auth.json` 원본.

---

## 2. 실행 명령 (HK 승인 후에만 — 지금 실행 금지)

```bash
# 0) (TRACK A, 별도) rhk103-iaas-lab 에서 Pickle App Suspend — 실행 시점 HK 직접 조작
#    실행 시점 확인란(비워 둠): [ ] Pickle App Suspend 완료 확인 (화면 근거는 HK 보관, 원문 미포함)

# 1) 적용 (opc)
apply-option-b.sh --execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B \
  --hk-decision <HK-DEC-YYYYMMDD-NNNN.json> \
  --hk-signature <HK-DEC-YYYYMMDD-NNNN.json.sig> \
  --hk-allowed-signers <allowed_signers> \
  --hk-revocations-dir <revocations-dir> \
  --hk-consume-ledger <consume-ledger-dir> \
  --execution-id EXEC-<YYYYMMDD>-<NNNN> \
  --expected-case IAAS-FIELD-ENV-BOUNDARY-01 \
  --expected-commit <HEX40: 이 R1 패키지의 게시 커밋> \
  --expected-manifest-sha256 <HEX64: 이 패키지 SHA256SUMS.txt의 sha256> \
  --expected-host <HK 승인 대상 환경 고정 식별자> \
  --hk-now <ISO8601+09:00>

# 2) 경계 음성 검사 (iaas-audit, build 단계 -> OFFLINE_BOUNDARY_TEST_PASS)
iaas-verify-boundary-negatives --mode option-b --stage build \
  --blocked-probe-ip <미승인 주소> --report <리포트 경로>

# 3) 결과를 표준 이벤트 봉투로 감싸 수집기에 기록·재조회 (iaas-audit)
iaas-collector append IAAS-FIELD-ENV-BOUNDARY-01 <봉투.json>
iaas-collector verify IAAS-FIELD-ENV-BOUNDARY-01

# 4) 되돌리기 (opc) — 매니페스트 필수
rollback.sh --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01 \
  --mode option-b --prestate-manifest <prestate-EXEC-....json> --report <경로>
```

- field-egress 단계(`--stage field-egress --approved-host <승인 호스트>`)는 **별도 HK 허용** 없이는 수행하지 않는다. build 단계 결과는 `OFFLINE_BOUNDARY_TEST_PASS`이며 `FIELD_EGRESS_VERIFIED`가 아니다.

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
    "approved_hosts": ["<HK 승인 호스트>"],
    "allowed_actions": ["apply-option-b", "verify-boundary-negatives", "collector-append"],
    "forbidden_actions": ["db_access", "live_model_call", "paid_credits", "credential_copy"],
    "execution_limits": {
      "max_elapsed_seconds": "<값 또는 null>",
      "max_output_volume": "<값 또는 null>"
    }
  },
  "target": {
    "package": "iaas-env-boundary-01-r1-20270101",
    "option": "option-b",
    "target_commit": "<HEX40: 이 R1 패키지 게시 커밋>",
    "target_manifest_sha256": "<HEX64: SHA256SUMS.txt의 sha256>",
    "target_host": "<승인 대상 환경 고정 식별자>"
  },
  "evidence_refs": ["IAAS-FIELD-ENV-BOUNDARY-01-R1", "06-BILLING-EVIDENCE-01"]
}
```

- `revocation_state`/`consumption_state`는 레코드에 자기선언하지 않는다(검증기가 철회 원장·소비 원장에서 파생).
- 철회: 같은 방식으로 `action: "REVOKE"`, `revokes: "<decision_id>"`인 서명 레코드를 철회 원장(`revocation-ledger.json` + `revoke-*.json(.sig)`)에 추가한다. 철회 원장 조회 불가·손상은 FAIL_CLOSED.

---

## 4. 합격 기준 (적용 단계에서 확인)

1. `apply-option-b.sh --execute`가 HK 검증·소비 후 rc0, `prestate-EXEC-...json` `status=APPLIED`.
2. `apply` 직후 `verify-boundary-negatives --mode option-b --stage build` → **23/23 PASS, verdict `OFFLINE_BOUNDARY_TEST_PASS`, `evidence_complete=true`**.
3. 결과 봉투를 `iaas-collector append` → `ok=true`, `readback_verified=true`; `verify` 체인 OK, `head_sha256` 일치, `independent_pass_promoted=false`.
4. `rollback.sh` dry-run 출력 검토(매니페스트 필수).
5. DART 무영향: live 유닛 4/4 active, sshd 22 리스닝, postgres 5432 리스닝, `opc` sudo 유지(적용기 로그·롤백 리포트).

## 5. 현재 상태 요약

```text
approval_issued        = false
approval_consumed      = false
field_pilot_authorized = false
real_execution         = BLOCKED
real_vm_changes        = 0
github_writes          = 0
pickle_app_suspend     = [ 실행 시점 확인란 비움 — HK 직접 조작 ]
HK_AUTHORITY_LEDGER    = NOT_AVAILABLE_IN_REAL_ENV (런타임 미연결, FAIL_CLOSED)
```
