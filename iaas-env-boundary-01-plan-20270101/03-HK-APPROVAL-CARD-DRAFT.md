# 03 — HK 승인 카드 초안 (`IAAS-FIELD-ENV-BOUNDARY-01`)

- 성격: **`DRAFT` — HK 결정 준비용 체크리스트이며 승인 발급이 아니다.** 체크·서명 전에는 어떤 변경도 실행되지 않는다.
- 기준: ENV-PRECHECK-01(2027-01-01 21:05 KST) · Astra Handover v14.40 §17.4·§18·§21 · HK `BILLING-EVIDENCE-01`(2027-01-01, `06-BILLING-EVIDENCE-01.md/.json`)
- 경계: `iaas_only=true` · `d03_mixed=false` · `approval_issued=false` · `approval_consumed=false` · `field_pilot_authorized=false` · `real_execution=BLOCKED` · `EXECUTION=BLOCKED`
- 상태: 구현·시험 착수 승인 후보. **`FIELD-PILOT` 승인·상한 4종 확정·실제 실행은 이 카드에 포함되지 않는다(별도 승인).**

---

## 1. `BILLING-EVIDENCE-01` 반영 (익명화 관측 사실만)

> HK 제공 스크린샷 **2장** 수신. **실명·이메일·워크스페이스 ID·원본 스크린샷은 패키지에 넣지 않았다.** 아래는 익명화 관측 사실만 수록(원문: `06-BILLING-EVIDENCE-01.md/.json`).

| 구분 | 관측 사실 |
|---|---|
| 결제/크레딧 (`admin.openai.com → 결제 → 플랜`) | `credit_balance` `0 / US$0.00` · `auto_reload` `OFF`(토글 비활성) · 월 지출 한도 Standard seat `없음(None)` / Premium seat `없음(None)` · 워크스페이스 상태: 결제 주기 종료 `2027-01-26` 비활성화 예정(추가 과금 전환 없음) |
| UI 안내 | "Dots는 얼리 액세스 기간 동안 워크스페이스 크레딧을 사용하지 않습니다. Dots에는 별도의 사용 한도가 적용됩니다." |
| 사용량 (`admin.openai.com → 사용량 → 시트`) | 기준 `2026-12-31 (UTC)`까지 지난 30일 · `Standard`(1인) · 주간 사용 **2%**(잔여 **98%**) · 5시간 사용 **10%**(잔여 **90%**) · `credits_used` **0** |
| 판정 | `BUSINESS_CREDIT_BALANCE = VERIFIED_ZERO` · `BUSINESS_AUTO_RELOAD = VERIFIED_OFF` · `BUSINESS_ADDITIONAL_COST_CONTROL = VERIFIED_ZERO_BALANCE_AUTO_RELOAD_OFF` · `BUSINESS_REMAINING_USAGE = VERIFIED_BY_HK_UI_ATTESTATION` |
| 정직한 미확인 | 화면 하단 잘림 → **서버측 결제 수단 등록 여부 자체는 미확인(UNVERIFIED)**. 시트별 지출 한도가 `없음`이므로 별도 하드 지출 상한은 관측되지 않음. 실시간 잔여량 아님(관측 시점 증빙). 동시 웹 추론·`codex-watch`와 한도 공유 가능. |

- [ ] **HK 결정 1 — BILLING-EVIDENCE-01 수용**: 위 익명화 관측 사실과 판정을 `IAAS-FIELD-ENV-BOUNDARY-01`의 비용 경계 근거로 채택한다. (미확인 항목: 서버측 결제 수단 등록 여부 — 확인 가능하면 별도 제공, 불가하면 `UNVERIFIED` 유지)
- 원본 스크린샷 보관 슬롯(비공개, 패키지 미포함): `[ HK 보관 · 경로/매체 미기재 ]`

---

## 2. HK 결정·승인 체크리스트 (한 번에)

### 결정 2 — 경계 옵션 선택 (권고: **Option B**)
- [ ] **Option A** — bwrap 래퍼만. 새 사용자·sudo·방화벽 변경 0. 잔여: 클라이언트 egress 허용목록 미강제, 비-root `opc` 프로세스가 감사 산출물·원장 접근 가능.
- [ ] **Option B (권고)** — bwrap + 전용 비특권 `iaas-audit` + uid 한정 nft `inet iaas_egress` + root 소유 수집기 `/var/lib/iaas-evidence`. `opc` sudo·DART 유닛·firewalld 존 무변경. (상세: `01-ENV-BOUNDARY-BLUEPRINT.md` §3)
- [ ] **보류**

### 결정 3 — TRACK A `IAAS-HK-E02-B-MITIGATION-01` (조직 App 일시중지)
- [ ] `rhk103-iaas-lab`에서 **Pickle App 일시중지** 승인(실행 시점 HK 직접 조작). 완전 삭제는 포함하지 않음.
- [ ] **실행 시점 확인란(비워 둠 — 실행 시 HK가 채움)**: `[ ] 실행 시점 Pickle App Suspend 완료 확인 (설정 화면 근거 · 원본 미포함/익명화 기록)`
- [ ] **복원 주체·조건 확정**: 복원은 별도 `RESTORATION` 결정 레코드(HK 서명)로만. 증거 보호 확인 전 자동 복원 금지.

### 결정 4 — HK 결정 권위 원장 도입
- [ ] **HK 본인 기기 전용 ed25519 서명 키** 생성(개인키는 워크스페이스·VM·GitHub에 넣지 않음). 공개키 한 줄(`allowed_signers`)만 패키지/저장소에 등록.
- [ ] 4개 결정 유형(`EXECUTION_APPROVAL`, `POLICY_WAIVER`, `ACCEPTANCE`, `RESTORATION`) 및 `ISSUE`/`REVOKE`·철회 조회 절차 수락(`02-SCRIPTS-DRAFT/hk-decision.schema.json`, `verify-hk-decision.sh`).
- [ ] 원장 저장 위치 승인: `rhk103-iaas-lab/iaas-evidence/decisions/<case>/…` (App 일시중지 후 HK만 기록).
- 참고: 런타임 `resolve_hk_authority_proof` 연결은 **후속 구현·승인 전까지 `HK_AUTHORITY_LEDGER = NOT_AVAILABLE_IN_REAL_ENV`·`FAIL_CLOSED` 유지**.

### 결정 5 — `codex-watch` 동시 사용 처리
- [ ] **유지** (감사 실행 중 같은 ChatGPT Business 계정 동시 사용 가능성 감수; 감사 경계는 감사 프로세스가 `codex-watch` 자원에 접근하지 못하게만 함)
- [ ] **파일럿 기간 일시 중지** (별도 승인 단위; 이 초안은 watcher를 변경하지 않음)
- [ ] 보류(기본값: 변경 없음)

### 결정 6 — (선택) 공개 witness 저장소
- [ ] 공개 저장소 1개(예: 이름 미정) 생성 + Free 공개 저장소 ruleset(필수 서명 커밋·bypass 없음·force push/delete 금지) 적용 승인 → 체인 head 해시만 공개 기록. **비용 0.**
- [ ] 미도입(해시체인 + HK 서명 + App 일시중지 사본만)
- [ ] 보류

### 결정 7 — 구현·시험 착수 승인
- [ ] `IAAS-FIELD-ENV-BOUNDARY-01` 범위: `01-ENV-BOUNDARY-BLUEPRINT.md`의 **선택된 옵션** 적용 + `verify-boundary-negatives` 음성 검사 + 수집기 원장 기록 + HK 서명 결정 검증. (별도 착수 승인 없이는 `apply-option-b.sh` 실행 금지)
- [ ] 착수 전제: 결정 2·3·4 확정, `EXECUTION_APPROVAL` 레코드 검증 통과, `apply-option-b.sh` dry-run 결과 검토.
- [ ] 승인 시 `decision_scope`에 명시할 값(초안): 옵션=`Option B`, 승인 호스트=`<HK/Astra 승인 호스트 목록>`, `max_elapsed_seconds`=`<값>`, `max_output_volume`=`<값>` (비우면 실행 전 채움; 상한 4종 공식 확정은 `FIELD-PILOT` 승인 단위로 유지).

### 결정 8 — 이 카드에 **포함되지 않는** 별도 승인 항목 (현재 전부 미승인)
- 실제 `FIELD-PILOT`·`DG-3~DG-6`·`AB-20`·`PRE-A` 28개·`HK-D7`·`REAL_663`
- 운영 DB 접근·실제 입력 재생성·실데이터 외부 전송·신규 외부 AI 모델 호출·실제 감사 실행
- `rhk103/dart`·`rhk103/DART-` 변경, 기존 운영 워크플로 등록·삭제·실행
- Pickle App 완전 삭제·개인 계정 권한 변경
- 기존 `opc` sudo 제한·호스트 교체·유료 인프라·GitHub 유료 업그레이드
- 승인 상한 4종(`null`) 확정

---

## 3. 승인 시 실행되는 변경 (정확한 목록 · Option B 기준)

- 생성: 사용자/그룹 `iaas-audit`(system, nologin) · `/srv/iaas/{input,run}` · `/var/lib/iaas-evidence` · `/etc/iaas` · `/opt/iaas/codex-cli`(읽기 전용 복사) · `/usr/local/sbin/iaas-{collector,egress-allow,run-isolated-audit,verify-boundary-negatives,verify-hk-decision}` · `/etc/iaas/codex-auth.json`(`--allow-auth-mirror` 명시 시) · `/etc/iaas/egress-allowlist.conf` · `/etc/sudoers.d/90-iaas-collector` · nft `inet iaas_egress`
- 수정: **없음**(기존 파일 내용 수정 0). 서비스 재시작 0.
- 무변경: `opc` sudo·`dart-monitor`·`dart-collab`·`codex-watch`·runner `oracle-dart2`·(비활성 `dart-collab-ghsync`)·`sshd`·`firewalld` 존·`ip filter`/`ip6 filter`·`/home/opc/dart*`·운영 DB·`auth.json` 원본

## 4. 합격 기준 (실행 후 검증)

1. `iaas-verify-boundary-negatives --mode option-b …` → **overall=PASS, FAIL 0**
   - 툴 존: 루프백만 · auth/홈 부재 · DART 경로 부재 · `/usr` 읽기 전용 · `/input` 읽기 전용 · sudo 불가
   - 클라이언트 존: auth 읽기 전용 · DART 경로 부재 · 미승인 egress 차단 · DNS 차단 · 승인 호스트 도달(승인 호스트 제공 시)
   - 호스트: `iaas-audit` 비특권·`opc` auth 읽기 불가·egress 허용목록 refresh 성공
   - DART 무영향: live 유닛 4/4 active(`dart-monitor`·`dart-collab`·`codex-watch`·`actions.runner.rhk103-dart.oracle-dart2`) · 22번 포트 리스닝 · `opc` sudo 유지
2. `iaas-collector append` 1건 기록 + `verify` 체인 OK, `head` 해시 일치
3. HK가 서명한 `EXECUTION_APPROVAL` 레코드 `verify-hk-decision.sh` rc=0
4. Pickle App 일시중지 확인(실행 시점 HK 확인란)
5. 되돌리기 준비 확인: `rollback.sh` dry-run 출력 검토

## 5. 서명할 레코드 초안 (값 미확정 · 서명 없음)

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
  "decision_scope": {
    "option": "option-b",
    "approved_hosts": ["<HK/Astra 승인 호스트>"],
    "max_elapsed_seconds": null,
    "max_output_volume": null,
    "includes": ["apply-option-b", "verify-boundary-negatives", "collector-append"]
  },
  "target": {
    "package": "iaas-env-boundary-01-plan-20270101",
    "sha256sums_file": "SHA256SUMS.txt"
  },
  "evidence_refs": ["06-BILLING-EVIDENCE-01", "04-ENV-PRECHECK-01"]
}
```

> `ACCEPTANCE` 결정은 `authority_proof`(`iaas.hk_authority_proof.1`, `decision:"ACCEPT"`, `record_sha256`·`evidence_head_sha256` 64 hex)를 내장해야 하며, 이 초안 단계에서는 발급하지 않는다.

---

## 6. 현재 상태 요약
```text
approval_issued = false
approval_consumed = false
field_pilot_authorized = false
real_execution = BLOCKED
HK_E02-B = PARTIAL_MITIGATION_REQUIRED (App 일시중지 미적용)
HK_AUTHORITY_LEDGER = NOT_AVAILABLE_IN_REAL_ENV (런타임 미연결)
BUSINESS_CREDIT_BALANCE = VERIFIED_ZERO
BUSINESS_AUTO_RELOAD = VERIFIED_OFF
BUSINESS_ADDITIONAL_COST_CONTROL = VERIFIED_ZERO_BALANCE_AUTO_RELOAD_OFF
BUSINESS_REMAINING_USAGE = VERIFIED_BY_HK_UI_ATTESTATION
```
