# 07 — 실제 Linux 권한 시험 절차 (APPLY 승인 후 실행 전용 · 오프라인/합성 더블과 분리)

- 성격: **절차서만 작성됨 (`PROCEDURE_PREPARED`, 실행 전 0회).** 이 문서 자체로는 어떤 계정·sudoers·방화벽·서비스·VM 변경도 하지 않는다.
- 실행 승인: 이 절차는 `IAAS-FIELD-ENV-BOUNDARY-01-APPLY`(또는 HK가 별도 지정한 격리 구축 시험)에 대한 **HK `EXECUTION_APPROVAL` 서명이 발급된 뒤에만** 실행한다. 지금 상태: `approval_issued=false`, `real_execution=BLOCKED`.
- 실행 환경: HK가 보유·관리하는 **기존 무비용 독립 Linux 환경**이 확인되면 그 환경(최우선). 없으면 운영 DART VM은 별도 HK 승인 없이는 어떤 시험도 실행하지 않는다(§14.2 구분: 독립 시험 환경 합격은 운영 VM DART 무영향 검증을 대체하지 않는다).
- 성격 제약: **읽기 전용 + 임시(ephemeral) 자원만**. 운영 서비스·계정·sudoers·방화벽·DB·실제 인증정보·GitHub·Pickle App 변경 없음. 시험 종료 시 임시 디렉터리·임시 키·임시 스텁을 전부 삭제한다.

## 0. 왜 별도 절차인가 (합성 더블의 한계)

오프라인 하네스(`tests/tools/fakesys.py`)는 `id/getent/stat/sudo/install/chmod/cp/...`의 반환값과 소유권 DB를 모델링하지만 **실제 커널 DAC(EACCES)·실제 UID·실제 sudoers 집행**까지 재현하지 않는다. 본 패키지의 147/147 합성 시험은 로직·계약·회귀를 검증한 것이고, 아래 항목은 실제 Linux에서만 검증된다.

| # | 실제 OS 검증 항목 | 합성 시험 대응 | 현재 상태 |
|---|---|---|---|
| R1 | 비특권 계정이 root 0700 디렉터리·0600 파일을 stat/open 못 함(EACCES), root 프로브는 PRESENT 판정 | n09 `prefix_eb_p01_*`, `rollback_protected_paths_invisible_to_opc` | **NOT_RUN** |
| R2 | 보호된 출력 파일 계측: 접근 실패 → `MEASUREMENT_ERROR`(0 아님), 필수 부재 → `REQUIRED_EVIDENCE_MISSING`, 실제 0바이트 → 0 인정 | n09 `output_measurement_failure_*`, `output_accounting_*` | **NOT_RUN** |
| R3 | prestate가 opc에게 보이지 않아도 자동 롤백 진입(`sudo -n` 상태 확인 → rollback 실행) | n09 `protected_prestate_auto_rollback_when_opc_blind` | **NOT_RUN** |
| R4 | 자원 생성 후 manifest 갱신 실패 → rc29 + `MUTATION_STATE_UNCERTAIN/RECOVERY_REQUIRED/AUTOMATIC_RETRY_FORBIDDEN`, 소비 기록 보존 | n09 `manifest_update_failure_after_mutation_is_uncertain` | **NOT_RUN** |
| R5 | 정지 단계에 대한 wall-clock 상한(watchdog TERM/KILL) 실제 강제 | n09/n07 watchdog 시험 | **NOT_RUN** |
| R6 | `sudo -n` 실제 권한 상승·sudoers 5명령 제한 집행, 비특권 `verify/head` 거부 | n10 전 항목 | **NOT_RUN**(sudoers 설치 필요 → APPLY 단계) |
| R7 | root 전용 소비 원장을 비특권 계정이 읽지 못하고 collector가 최소 요약만 반환 | n10 전 항목 | **NOT_RUN** |
| R8 | 실제 `/etc/machine-id` 측정과 적용 보고서·소비 원장·봉투 호스트 3자 일치 | n11 `host_binding_is_independent_three_way` | **NOT_RUN** |
| R9 | 실제 `nft` 테이블·drop 카운터, 실제 `bwrap` 네임스페이스, 실제 `ssh-keygen -Y verify`, 실제 DART 서비스 상태 | n01~n08 | **NOT_RUN** |

## 1. 사전 조건 체크 (읽기 전용)

```bash
set -euo pipefail
id -un                     # 시험 실행 계정(비특권, 예: 전용 시험 계정) 확인
sudo -n true               # 제한적/정상 passwordless sudo 가능 여부 (없으면 중단)
python3 --version          # 3.8+
getent passwd nobody >/dev/null && getent group nogroup >/dev/null || true
test -r /etc/machine-id    # 호스트 신원 측정 가능 여부
command -v stat sha256sum df du awk sed grep
# 패키지 무결성
cd <PACKAGE_DIR>
sha256sum -c 02-SCRIPTS-APPLY-PREP-01/ARTIFACT-MANIFEST.sha256
sha256sum -c SHA256SUMS.txt
```

합격 기준: 패키지 두 체크섬 모두 `OK`, `sudo -n true` rc0, `/etc/machine-id` 판독 가능. 하나라도 실패하면 **중단하고 증거만 보존**한다(추정으로 진행하지 않음).

## 2. 시험 공통 설정 (임시 루트, 종료 시 삭제)

아래 변수는 시험 세션 셸에만 적용한다. 운영 경로(`/var/lib/iaas-*`, `/etc/iaas`, `/etc/sudoers.d`, `/usr/local/sbin`)는 건드리지 않는다.

```bash
PKG=<PACKAGE_DIR>/02-SCRIPTS-APPLY-PREP-01
T=$(mktemp -d /tmp/iaas-realperm.XXXXXX)
trap 'chmod -R u+rwX "$T" 2>/dev/null || true; rm -rf -- "$T"' EXIT
H="$T/host"                                   # synthetic root prefix (offline-test 프로필 전용)
mkdir -p "$H/etc" "$H/var/lib" "$H/srv" "$H/usr/local/sbin" "$H/usr/local/lib/iaas" "$T/out"
printf '0123456789abcdef0123456789abcdef\n' > "$H/etc/machine-id"   # 합성 machine-id (실제 값 아님)
chmod 0644 "$H/etc/machine-id"
# 시험 전용 Ed25519 키(임시) 생성: ssh-keygen -t ed25519 -f "$T/hk_test" -N '' -C synthetic-test
#   (테스트 키는 시험 종료 시 trap 으로 삭제됨)
```

모든 시험은 `IAAS_EXECUTION_PROFILE=offline-test IAAS_ROOT_PREFIX="$H"`로 **실제 커널 권한** 아래에서 실행한다. `PATH`는 실제 시스템 바이너리만 사용한다(가짜 `sudo`/`stat` 없음). 단, R5(watchdog)에서만 `$T/stub/nft`(적용 `-f`일 때만 sleep하는 스턴트)를 PATH 앞에 둔다.

## 3. R1 — 실제 커널 DAC로 보호 경로 비가시성 확인

```bash
P="$T/r1"; mkdir -p "$P/rootonly"
echo '{"schema":"iaas.env_boundary.prestate_manifest.1"}' > "$P/rootonly/m.json"
sudo -n chown root:root "$P/rootonly" "$P/rootonly/m.json"
sudo -n chmod 0700 "$P/rootonly"; sudo -n chmod 0600 "$P/rootonly/m.json"
# (a) 비특권 계정은 존재 확인조차 불가
if [ -f "$P/rootonly/m.json" ]; then echo "R1_FAIL_VISIBLE"; else echo "R1_OK_BLIND"; fi   # 기대: R1_OK_BLIND
if cat "$P/rootonly/m.json" >/dev/null 2>&1; then echo "R1_FAIL_READ"; else echo "R1_OK_EACCES"; fi
# (b) sudo(root) 프로브는 PRESENT + 크기 확인
sudo -n python3 - "$P/rootonly/m.json" <<'PY'
import json,os,stat,sys
p=sys.argv[1]; st=os.stat(p); print("R1_OK_PRESENT", stat.S_ISREG(st.st_mode), st.st_size)
PY
```

합격 기준: (a) `R1_OK_BLIND` + `R1_OK_EACCES`, (b) `R1_OK_PRESENT True <size>`.

## 4. R2 — 보호 파일 출력 계측 실패 ≠ 0

이 시험은 패키지 설치기 내부 함수 `measure_output_bytes`를 그대로 추출해 실행한다(설치기 실행 없음, 읽기 전용).

```bash
P="$T/r2"; mkdir -p "$P/rootonly" "$P/out"
printf '1234567890' > "$P/rootonly/evidence.json"          # 실제 10바이트
: > "$P/rootonly/zero.json"                                 # 실제 0바이트
sudo -n chown -R root:root "$P/rootonly"
sudo -n chmod 0700 "$P/rootonly"; sudo -n chmod 0600 "$P/rootonly"/*.json
# measure_output_bytes 함수만 추출 (스크립트 본문은 실행하지 않음)
awk '/^measure_output_bytes\(\) \{/,/^\}/' "$PKG/apply-option-b.sh" > "$T/measure_fn.sh"
cat > "$T/r2_run.sh" <<'EOF'
set -euo pipefail
source "$1"
MEASURE_ERROR=""; OUTPUT_BYTES=""
measure_output_bytes "$2" "${@:3}" && echo "OK total=$OUTPUT_BYTES" || echo "ERR $MEASURE_ERROR"
EOF
bash "$T/r2_run.sh" "$T/measure_fn.sh" 1 "$P/rootonly/evidence.json"    # 기대 OK total=10 (sudo 경유)
bash "$T/r2_run.sh" "$T/measure_fn.sh" 1 "$P/rootonly/zero.json"        # 기대 OK total=0 (실제 0)
bash "$T/r2_run.sh" "$T/measure_fn.sh" 1 "$P/rootonly/missing.json"     # 기대 ERR REQUIRED_EVIDENCE_MISSING
bash "$T/r2_run.sh" "$T/measure_fn.sh" 0 "$P/rootonly/missing.json"     # 기대 OK total=0 (미생성 선택 파일)
# 권한 오류 강제: sudo 를 일시적으로 거부하도록 PATH 앞에 실패 스텁 sudo 배치 (시험 전용)
mkdir -p "$T/failbin"; printf '#!/bin/sh\necho "sudo: a password is required" >&2\nexit 1\n' > "$T/failbin/sudo"; chmod +x "$T/failbin/sudo"
PATH="$T/failbin:$PATH" bash "$T/r2_run.sh" "$T/measure_fn.sh" 1 "$P/rootonly/evidence.json"  # 기대 ERR MEASUREMENT_ERROR:* (0 아님)
```

합격 기준: 위 5줄의 기대 출력과 정확히 일치. `MEASUREMENT_ERROR`가 `OK total=0`으로 나오면 **즉시 실패**로 기록한다.

## 5. R3 — 보호된 prestate에서 자동 롤백 진입 (실제 커널 권한, 합성 fixture)

목적: prestate 디렉터리가 실제로 `root:root 0700`(opc 비가시)인 상태에서 설치기 중간 실패 → 자동 롤백이 `manifest_root_state()`의 `sudo -n` 확인을 거쳐 실제로 `rollback.sh`를 호출하는지 실측한다. 실제 자원은 `$H`(합성 루트) 아래에만 생성되며 임시 시험 사용자·nft·sudoers 는 만들지 않는다(설치기는 오프라인 하네스가 아닌 실제 명령을 쓰므로, 실환경에서는 `groupadd/useradd/nft/visudo`가 실제 시스템에 작용하므로 **이 R3~R5는 반드시 격리 시험 환경에서만** 수행하고 운영 VM에서는 하지 않는다).

```bash
# 격리 시험 환경 전용. 합성 결정 파일·철회 원장·키는 §2 임시 키로 생성.
# --hk-now 는 offline-test 프로필에서만 허용됨. 설치 파일은 실제 ARTIFACT-MANIFEST 와 일치해야 함.
IAAS_EXECUTION_PROFILE=offline-test IAAS_ROOT_PREFIX="$H" \
  bash "$PKG/apply-option-b.sh" --execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B \
    --hk-decision "$T/dec.json" --hk-signature "$T/dec.json.sig" \
    --hk-allowed-signers "$T/hk.allowed_signers" --hk-revocations-dir "$T/rev" \
    --hk-consume-ledger "$H/var/lib/iaas-decisions/consumed" \
    --execution-id EXEC-REALPERM-0001 --expected-case IAAS-FIELD-ENV-BOUNDARY-01 \
    --expected-commit <HEX40> --expected-manifest-sha256 <MEASURED-ARTIFACT-SHA256> \
    --expected-host <MEASURED-HOST-ID-FOR-$H> --hk-now <ISO8601> \
    --verifier "$PKG/verify-hk-decision.sh" --scripts-dir "$PKG"
# 중간 실패 유도: 격리 환경에서 visudo 검증이 실패하도록 /etc/sudoers.d 대신 임시 경로를 쓰는 구성이 어렵다면,
# 시험 전용 스턴트 visudo(rc1)를 PATH 앞에 두고 재실행한다(§2의 stub 방식).
# 기대: rc24, stderr 에 "root-verified PRESENT" + "rollback rc=0",
#       $H/var/lib/iaas-evidence/prestate/rollback-report-EXEC-REALPERM-0001.json 의 rollback_status=ROLLBACK_VERIFIED
# 확인 후 실제 opc 계정 기준으로 prestate 디렉터리 접근 불가를 별도 확인:
sudo -n stat -c '%U %G %a' "$H/var/lib/iaas-evidence/prestate"   # 기대 root root 700
```

합격 기준: rc24, `rollback rc=0`, rollback report `ROLLBACK_VERIFIED`, `failure_reason`에 유도한 실패 원인 기록, 소비 레코드 파일 보존, stderr에 "no mutation performed" 부재.

## 6. R4 — 자원 생성 후 manifest 갱신 실패 → 상태 불확실

격리 시험 환경에서 `$T/stub/install` 스턴트로 특정 조건(예: `useradd` 실행 이후의 `prestate-*.json` 설치)에서 rc1을 반환하게 하고 설치기를 실행한다.

```bash
# 기대: rc29, stderr 에 MUTATION_STATE_UNCERTAIN / RECOVERY_REQUIRED / AUTOMATIC_RETRY_FORBIDDEN
#       stdout 에 APPLY_STATE=APPLIED 없음, "no mutation performed" 없음
#       소비 레코드 보존, rollback-report 파일 없음(자동 롤백 시도 없음)
#       $H/var/lib/iaas-evidence/state-uncertain-EXEC-REALPERM-0002.json 존재(state=MUTATION_STATE_UNCERTAIN)
```

## 7. R5 — 정지 단계 wall-clock 상한 (watchdog) 실강제

```bash
mkdir -p "$T/stub"
cat > "$T/stub/nft" <<'EOF'
#!/bin/sh
# 적용(-f) 때만 30초 정지; list/delete 는 즉시 성공 (격리 시험 전용 스턴트)
case " $* " in *" -f "*) sleep 30 ;; esac
exit 0
EOF
chmod +x "$T/stub/nft"
# max_elapsed_seconds=10 인 합성 결정으로 격리 환경 설치기 실행 (PATH="$T/stub:$PATH")
# 기대: 약 10~15초 내 rc24 종료, stderr/failure_reason 에 max_elapsed_seconds, rollback_status=ROLLBACK_VERIFIED
```

합격 기준: 전체 실행이 30초 정지보다 훨씬 먼저(≤ 25초) 종료, rc24, rollback report VERIFIED.

## 8. R6/R7 — collector 신원 계약과 root 전용 소비 원장 (APPLY 승인 후)

sudoers 5명령 제한의 **실제 커널 집행**은 `/etc/sudoers.d/90-iaas-collector` 설치(APPLY 단계) 이후에만 검증 가능하다. APPLY 이전에는 문법만 확인한다.

```bash
visudo -c -f "$PKG/sudoers-iaas-audit"      # 기대: parsed OK
```

APPLY 승인·설치 후(운영 또는 승인된 격리 환경):

```bash
# 1) 비특권 감사 계정은 원장 원문을 읽지 못한다
sudo -n stat -c '%U %G %a' /var/lib/iaas-decisions/consumed     # 기대 root root 700
python3 - <<'PY'                                                 # iaas-audit 로 실행 시 PermissionError 기대
open("/var/lib/iaas-decisions/consumed/<DECISION_ID>.consumed.json","rb").read()
PY
# 2) 비특권 직접 verify/head 는 원장을 읽기 전에 ROOT_REQUIRED(rc3)
/usr/local/sbin/iaas-collector verify IAAS-FIELD-ENV-BOUNDARY-01 ; echo rc=$?   # 기대 3, ROOT_REQUIRED
/usr/local/sbin/iaas-collector head   IAAS-FIELD-ENV-BOUNDARY-01 ; echo rc=$?   # 기대 3, ROOT_REQUIRED
# 3) 승인 카드 순서 그대로 (iaas-audit, sudoers 5명령 제한)
sudo -n /usr/local/sbin/iaas-collector append IAAS-FIELD-ENV-BOUNDARY-01 <envelope.json>   # ok=true, readback_verified=true
sudo -n /usr/local/sbin/iaas-collector verify IAAS-FIELD-ENV-BOUNDARY-01                   # ok=true, head 일치, independent_pass_promoted=false
sudo -n /usr/local/sbin/iaas-collector head   IAAS-FIELD-ENV-BOUNDARY-01                   # count/head 요약만
# 4) sudoers 가 허용하지 않은 형태는 거부된다
sudo -n /usr/local/sbin/iaas-collector verify NOT-AN-IAAS-CASE ; echo rc=$?                # 기대 rc!=0 (sudo 거부)
# 5) 출력에 원장 원문 필드(decision_sha256/target_host/consumed_at 등)가 없음을 확인
```

합격 기준: 1) EACCES, 2) rc3 `ROOT_REQUIRED`(원장 접근 오류 코드 아님), 3) 세 명령 rc0·최소 요약만, 4) 거부, 5) 원장 필드 미노출. 계정·sudoers 설치·운영 서비스 상태는 **별도 HK 승인 단위**다.

## 9. R8 — 호스트 3자 결합 실측 (실제 /etc/machine-id)

```bash
# 실제 호스트 측정값(읽기 전용)
python3 - <<'PY'
import hashlib
raw=open("/etc/machine-id").read().strip()
print("iaas-host-v1-"+hashlib.sha256(raw.encode()).hexdigest()[:32])
PY
# 적용 보고서·소비 레코드·봉투 target_host 가 위 값과 모두 같은지 대조
sudo -n python3 - <<'PY'
import json,glob
for p in glob.glob("/var/lib/iaas-evidence/prestate/apply-report-*.json"):
    d=json.load(open(p)); print(p, d.get("host_measured"), d.get("execution_id"))
PY
```

합격 기준: 세 값(측정 호스트·적용 보고서 `host_measured`·소비 레코드 `target_host`·봉투 `target_host`)이 모두 일치. 불일치 봉투(`target_host` 변경)를 append 하면 rc9 `EVIDENCE_EVENT_TARGET_HOST_MISMATCH`로 거부되어야 한다.

## 10. R9 — 실제 nft / bwrap / ssh-keygen / DART 상태 (적용 후, 승인 범위 내)

- `sudo -n nft list table inet iaas_egress` 구조·drop counter 규칙 확인, `iaas-egress-allow verify`의 `verified=yes`+`drop_packets` 확인.
- 실제 `bwrap` 네임스페이스·`/etc/resolv.conf` 부재·합성 인증 분리 확인(`iaas-verify-boundary-negatives --stage build`).
- 실제 `ssh-keygen -Y verify`로 서명 검증된 결정 파일로만 소비.
- DART 서비스 4/4 active, sshd 22, postgres 5432 리스닝은 **운영 VM 적용 시에만** 해당하며 독립 시험 환경에서는 비대상으로 분류한다(게이트 삭제 금지).

## 11. 결과 기록·정리

- 각 시험의 명령·종료 코드·기대 대비 실제 출력을 승인된 증거 위치에 텍스트로 보존한다(비밀값·실제 IP·실명 미기록).
- 종료 시 `trap`으로 `$T`(임시 루트·임시 키·스텁) 삭제 여부를 확인한다: `[ -d "$T" ] && echo LEFTOVER || echo CLEANUP_OK`.
- 격리 환경에서 시험이 만든 실제 자원(user `iaas-audit`, `/srv/iaas`, `/etc/iaas`, `/var/lib/iaas-evidence`, `/var/lib/iaas-decisions`, `/etc/sudoers.d/90-iaas-collector`, nft `inet iaas_egress`)은 패키지의 `rollback.sh`로만 제거하고, 결과를 `rollback-report-*.json`으로 남긴다.
- 실패한 항목은 PASS로 쓰지 않는다. 실행하지 못한 항목은 `NOT_RUN`으로 남긴다.

## 12. 이 절차로도 대체되지 않는 것

- 운영 VM의 DART 무영향 검증(적용 전후 실측), 실제 FIELD-EGRESS 승인 호스트 도달성(별도 HK 허용 필요), FIELD-PILOT·REAL_663·HK-D7·DG-3~DG-6·D-03·FV.
- `sudoers` 실제 집행 전(APPLY 전) 상태의 R6/R7은 문법 검증만 수행하며 **NOT_RUN**으로 기록한다.
