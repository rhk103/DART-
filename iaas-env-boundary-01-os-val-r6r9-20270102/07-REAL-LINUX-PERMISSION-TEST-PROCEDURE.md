# 07 — 실제 Linux 권한 시험 절차 (OS-VAL-PREP-01 · AP-S02 격리 경계 정정 · R1~R5 실증 후 사본 갱신 · R6~R9 실증 후 갱신)

- **2027-01-02 R6~R9 갱신**: F-3 삭제·재확인 실패 처리 완료, v14.45 승계 안전 조건 보완, `iaas-osval-01` 정상 APPLY + F-1~F-3 재검증 + R6~R9 통합 실증 결과를 **§14**에 기록했다. G1/G4/§11의 오류 무시 표현은 v14.45 §5.2 정책(UNVERIFIED/ABORT/INCOMPLETE/CLEANUP_UNVERIFIED)으로 교정했다.

- 성격: **절차서 + 2027-01-02 R1~R5 실증 후 갱신 사본.** 이 문서 자체로는 어떤 계정·sudoers·방화벽·서비스·VM 변경도 하지 않는다.
- 실행 승인: 이 절차의 **어떤 항목도** `IAAS-FIELD-ENV-BOUNDARY-01-OS-VALIDATION-01`에 대한 HK의 **별도 명시적 승인**(대상 격리 환경·변경 범위·복원 경계·실행 상한·허용 시간창)이 발급되기 전에는 실행하지 않는다. 현재 상태: `approval_issued=false`, `approval_consumed=false`, `real_execution=BLOCKED`.
- **2027-01-02 갱신 (R1~R5 실증 후 사본)**: 이 사본은 `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-R1R5-01` 결과 패키지에 수록하기 위해 갱신했다. `iaas-osval-01` 폐기 가능 VM(Oracle Linux 9.8, 비-DART)에서 R1~R2(A)와 R3~R5(B, production 프로파일 실경로)가 HK 승인·게이트 G0~G5 통과 후 실행되어 PASS했고, 사후 원상 복구(bubblewrap 0.6.3 설치만 유지)를 확인했다. 실행 중 발견한 `F-1~F-4`와 이에 따른 개정 사항은 **§13**에 기록한다. 아래 §0 표의 `NOT_RUN` 상태는 절차서 작성 시점 기준이며, 현행 실행 상태는 §13이 우선한다.
- **운영 DART Oracle VM에서의 결함 주입(fault injection) 시험은 절대 금지한다.** R3~R5(특히 R4)는 실행 중 실제 OS 계정·방화벽·파일시스템을 변경할 수 있으므로 **운영 VM과 분리되고, 외부에서 독립적으로 폐기·복원할 수 있는 Linux 환경**에서만 수행한다.
- 경계: 운영 DART 서비스·운영 DB·실제 인증정보·GitHub·Pickle App·실제 HK 서명 키는 어떤 시험에서도 사용하지 않는다. 시험용 키·결정·철회 원장·machine-id는 전부 합성 임시값이며 종료 시 삭제한다.
- 패키지 기준: `iaas-env-boundary-01-os-val-prep-20270102` · 설치 스크립트 디렉터리 `02-SCRIPTS-OS-VAL-PREP/` · 오프라인 회귀 **155/155 PASS**(147 보존 + AP-S01/AP-S03 신규 8). R1~R5 실증 후 F-1~F-3 패치본은 `02-SCRIPTS-R1R5-PATCHED/`(오프라인 회귀 **164/164 PASS**, 155 보존 + F-1~F-3 신규 9).

## 0. 시험 분류 — 읽기 전용과 실제 시스템 변경을 명시적으로 분리 (AP-S02)

| # | 시험 | 분류 | 실제 OS에 미칠 수 있는 변경 | 실행 가능 환경 | 현재 상태 |
|---|---|---|---|---|---|
| R1 | 비특권 계정이 root 0700 디렉터리·0600 파일을 stat/open 못 함(EACCES), root 프로브는 PRESENT 판정 | **A. 제한된 임시 파일 권한 시험** (읽기 중심) | 임시 루트 `$T` 안의 root 소유 0700/0600 임시 파일·디렉터리 생성뿐. 시스템 계정·방화벽·서비스 변경 없음 | 격리 환경 권장(운영 VM에서도 시스템 변경 없음, 단 §1 게이트 통과 시) | **NOT_RUN** |
| R2 | 보호된 출력 파일 계측: 접근 실패 → `MEASUREMENT_ERROR`(0 아님), 필수 부재 → `REQUIRED_EVIDENCE_MISSING`, 실제 0바이트 → 0 인정 | **A. 제한된 임시 파일 권한 시험** | `$T` 안의 임시 파일·실패 스텁 `sudo`만. 시스템 변경 없음 | R1과 동일 | **NOT_RUN** |
| R3 | prestate가 opc에게 보이지 않아도 자동 롤백 진입(`sudo -n` 상태 확인 → rollback 실행) | **B. 실제 OS 변경 가능 시험 (HOST-MUTATING)** | 설치기가 실제 `groupadd/useradd iaas-audit`, 실제 `nft` 테이블 `inet iaas_egress`, (prefix 밖이면) sudoers·헬퍼 설치, 실제 사용자/그룹 제거까지 수행할 수 있음. `IAAS_ROOT_PREFIX`는 **파일 경로만** 이동시키며 OS 사용자 DB·커널 nft를 격리하지 못한다 | **HK 승인된 독립·폐기 가능 Linux 환경만** | **NOT_RUN (HOST_MUTATION_RISK)** |
| R4 | 자원 생성 후 manifest 갱신 실패 → rc29 + `MUTATION_STATE_UNCERTAIN/RECOVERY_REQUIRED/AUTOMATIC_RETRY_FORBIDDEN`, 소비 기록 보존 | **B. 실제 OS 변경·자원 잔존 가능 시험 (HOST-MUTATING)** — 설계상 자동 롤백 없음 | R3와 동일한 실제 계정·nft·설치 파일 생성. 게다가 **의도적으로 자동 복구를 하지 않으므로** 생성된 자원·stale manifest가 남는다 | **HK 승인된 독립·폐기 가능 환경만. 복원은 패키지 롤백이 아닌 외부 경계(스냅샷/재구축)로** | **NOT_RUN (RECOVERY_BOUNDARY_REQUIRED)** |
| R5 | 정지 단계에 대한 wall-clock 상한(watchdog TERM/KILL) 실제 강제 + 종료 확인 | **B. 실제 OS 변경 가능 시험 (HOST-MUTATING)** | R3와 동일(설치기 실행, nft 정지 스텁 포함). watchdog이 실제 자식 프로세스(권한 상승 자손 포함)를 종료·확인한다 | **HK 승인된 독립·폐기 가능 환경만** | **NOT_RUN (PRIVILEGED_PROCESS_VALIDATION_REQUIRED)** |
| R6 | `sudo -n` 실제 권한 상승·sudoers 5명령 제한 집행, 비특권 `verify/head` 거부 | **C. 실제 설치 이후 권한 시험** | `/etc/sudoers.d/90-iaas-collector` 실제 설치(운영 또는 격리 환경의 실제 `/etc` 대상)와 `iaas-audit` 계정 존재 전제 | HK 승인된 격리 환경 또는 운영 APPLY 승인 후 운영 VM | **NOT_RUN (REQUIRES_AUTHORIZED_INSTALLATION)** |
| R7 | root 전용 소비 원장을 비특권 계정이 읽지 못하고 collector가 최소 요약만 반환 | **C. 실제 설치 이후 권한 시험** | R6과 동일(실제 소비 원장·설치된 collector) | R6과 동일 | **NOT_RUN (REQUIRES_AUTHORIZED_INSTALLATION)** |
| R8 | 실제 `/etc/machine-id` 측정과 적용 보고서·소비 원장·봉투 호스트 3자 일치 | **C. 호스트 결합 실측** | 파일 변경 없음(읽기·대조). 단 **측정 호스트는 그 실행 환경의 호스트**이며 운영 VM 호스트와 혼용·승격하지 않는다 | 설치된 환경(격리 환경 또는 운영 APPLY 후) | **NOT_RUN** |
| R9 | 실제 `nft` 테이블·drop 카운터, 실제 `bwrap` 네임스페이스, 실제 `ssh-keygen -Y verify`, 실제 DART 서비스 상태 | **C. 실제 커널 환경 검증** | R3~R5 설치 이후이거나 별도 격리 검증 필요. DART 서비스 4종은 아래 §9의 환경별 판정 분리 적용 | 격리 환경(비대상 입증) / 운영 VM(필수) | **NOT_RUN** |

> **R3~R5를 "읽기 전용" 또는 "임시 자원만"으로 취급하지 않는다.** 임시 디렉터리 접두사는 파일 경로만 바꿀 뿐 운영체제 사용자 DB(`useradd/groupadd/userdel/groupdel`), 커널 nftables 테이블, sudoers 집행, 실제 프로세스 권한을 격리하지 않는다.

## 1. 사전 중단 게이트 (Pre-flight ABORT gates) — 하나라도 실패/미확인이면 즉시 중단

아래는 모두 **읽기 전용** 확인이며, 결과를 증거 텍스트로 남긴 뒤 하나라도 실패하면 어떤 시험도 시작하지 않는다(추정으로 진행하지 않음). R3~R5는 추가로 §1.6의 환경 게이트를 통과해야 한다.

### 1.1 G0 — 별도 HK 명시 승인 (없으면 STOP)

- `IAAS-FIELD-ENV-BOUNDARY-01-OS-VALIDATION-01`의 실제 OS 시험에 대한 **HK 별도 명시적 승인**이 발급되었는지 확인한다. 승인 레코드에는 최소한 **대상 환경 식별자, 변경 범위(R1~R9 중 수행 항목), 외부 복원 경계, 실행 상한(`max_elapsed_seconds`), 허용 시간창, 승인자 서명**이 있어야 한다.
- 승인이 없거나 `approval_issued=false`이면 **모든 항목을 `NOT_RUN`으로 남기고 중단**한다. 이 문서는 승인 발급이 아니다.

### 1.2 G1 — 운영 DART VM 아님을 확인 (운영 VM이면 즉시 ABORT)

운영 VM에서 결함 주입을 결코 수행하지 않는다. **확인 성공 + 대상 미존재 = 확인된 부재**이며, 명령 실행 오류·접근 권한 오류·도구 부재는 모두 `UNVERIFIED`다(출력이 비었다는 사실만으로 부재로 판정하지 않는다 — v14.45 §5.2). 다음 중 **하나라도 참**이면 운영 DART VM 또는 그에 결합된 환경으로 간주하고 **즉시 중단**한다.

```bash
# 각 검사는 명령 종료 코드를 먼저 확인한다: rc!=0 은 "부재"가 아니라 UNVERIFIED(ABORT).
# (a) DART 관련 systemd 유닛/러너가 존재하거나 active 인가
out=$(systemctl list-unit-files 'dart-*' 'codex-watch*' 'actions.runner.*' --no-legend 2>&1); rc=$?
[ "$rc" -eq 0 ] || { echo G1_ABORT_UNVERIFIED_systemctl_rc=$rc; exit 1; }
[ -z "$out" ] || echo G1_ABORT_DART_UNIT
# (b) 운영 DART 경로가 존재하는가 (sudo -n test 의 rc 를 구분: 0=존재, 1=확인된 부재, 그 외=UNVERIFIED)
sudo -n test -e <PROD_DART_PATH_1>; rc=$?
[ "$rc" -eq 0 ] && echo G1_ABORT_DART_PATH
[ "$rc" -eq 1 ] || { echo G1_ABORT_UNVERIFIED_path_rc=$rc; exit 1; }
# (c) 이 환경의 호스트 식별자가 HK가 제공한 운영 VM 호스트 식별자와 같은가
#     (호스트 식별자 값 자체는 문서·로그에 남기지 않고 비교 결과만 기록)
mid=$(python3 - <<'PY'
import hashlib
raw=open('/etc/machine-id').read().strip()
print('iaas-host-v1-'+hashlib.sha256(raw.encode()).hexdigest()[:32])
PY
); rc=$?
[ "$rc" -eq 0 ] && [ -n "$mid" ] || { echo G1_ABORT_UNVERIFIED_machine_id; exit 1; }
[ "$mid" = "<HK-PROVIDED-PROD-HOST-ID>" ] && echo G1_ABORT_PROD_HOST
# (d) 운영 DART DB/서비스가 이 환경에서 동작 중인가 (5432 리스닝 + DART 스키마)
ssout=$(ss -ltn 2>&1); rc=$?
[ "$rc" -eq 0 ] || { echo G1_ABORT_UNVERIFIED_ss_rc=$rc; exit 1; }
printf '%s' "$ssout" | grep -Eq '[:.]5432[[:space:]]' && echo G1_REVIEW_DB_PRESENT
```

합격 기준: (a)~(d) **모든 검사 명령이 성공(rc 0)**하고 (a)~(c)가 확인된 부재(빈 목록/rc 1/불일치)일 때만 통과한다. 어느 검사든 명령 실행 오류·접근 권한 오류·도구 부재로 결과를 판독할 수 없으면 **`UNVERIFIED` → ABORT**한다. (d)는 리스닝이 있더라도 그것이 운영 DART DB가 아님을 별도로 입증해야 하며, 입증 불가면 **ABORT**. 어떤 경우에도 운영 DART DB·운영 인증정보에 접속·복사하지 않는다.

### 1.3 G2 — 독립적으로 폐기·복원 가능한 환경인지 확인 (없으면 STOP)

- 이 환경 전체를 **패키지의 `rollback.sh`와 무관하게** 외부에서 원상복구할 수 있는 수단(예: 사업자/로컬 VM 스냅샷, 일회용 인스턴스 재생성, 컨테이너 리빌드)이 **시험 전에 이미 준비·식별**되어 있어야 한다.
- 스냅샷/복원 지점은 **시험 전에 생성**하고 그 시각·식별자(비밀값 제외)를 증거에 남긴다. 복원 절차는 시험 실패·중단 시에도 적용 가능해야 한다.
- **R4 복원은 패키지 롤백에 의존하지 않는다.** R4는 stale manifest를 의도적으로 남기므로, 복원은 외부 스냅샷 되돌리기 또는 환경 재생성으로만 보장한다.
- 외부 복원 수단이 없거나 복원 가능성이 미확인이면 R3~R5를 **실행하지 않는다**(`NOT_RUN`).

### 1.4 G3 — 체크섬 기준 디렉터리 분리 검증 (불일치 시 즉시 ABORT)

`SHA256SUMS.txt`는 **패키지 루트 기준**, `ARTIFACT-MANIFEST.sha256`은 항목이 설치 스크립트 디렉터리 기준의 파일명으로 기록되어 있으므로 **설치 스크립트 디렉터리로 이동해** 검증한다. 두 결과를 **별도로** 기록하고, 어느 한쪽이라도 실패하면 이후 단계로 진행하지 않는다.

```bash
cd <PACKAGE_DIR>
sha256sum -c SHA256SUMS.txt                                    # 패키지 루트 기준 (OK 필요)
( cd <PACKAGE_DIR>/02-SCRIPTS-OS-VAL-PREP && sha256sum -c ARTIFACT-MANIFEST.sha256 )   # 설치 아티팩트 기준 (OK 필요)
```

합격 기준: 두 명령 모두 모든 항목 `OK`. `ARTIFACT-MANIFEST.sha256` 자체의 sha256은 서명 결정의 `target_manifest_sha256`과 별도 대조한다.

### 1.5 G4 — 시험 전 상태 스냅샷(읽기 전용)과 시험용 임시 키

```bash
STATE_DIR=<EVIDENCE_DIR>/os-val-preflight-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$STATE_DIR"
# v14.45 §5.2: 상태 수집은 오류를 무시하지 않는다. 각 명령의 rc 를 기록하고,
# rc!=0 인 항목이 하나라도 있으면 사전 자료는 INCOMPLETE => 시험 시작 금지.
collect_state() {
  local phase="$1" rc=0
  { getent passwd iaas-audit; } > "$STATE_DIR/identity.$phase" 2>&1; echo "identity_rc=$?" >> "$STATE_DIR/rc.$phase"
  sudo -n nft list tables > "$STATE_DIR/nft-tables.$phase" 2>&1; echo "nft_rc=$?" >> "$STATE_DIR/rc.$phase"
  ls -la /etc/sudoers.d > "$STATE_DIR/sudoers.d.$phase" 2>&1; echo "sudoers_rc=$?" >> "$STATE_DIR/rc.$phase"
  ls -ld /srv/iaas /etc/iaas /var/lib/iaas-evidence /var/lib/iaas-decisions /opt/iaas /usr/local/lib/iaas > "$STATE_DIR/paths.$phase" 2>&1; echo "paths_rc=$?" >> "$STATE_DIR/rc.$phase"
  systemctl list-units --type=service --no-pager > "$STATE_DIR/units.$phase" 2>&1; echo "units_rc=$?" >> "$STATE_DIR/rc.$phase"
  ss -ltn > "$STATE_DIR/listen.$phase" 2>&1; echo "listen_rc=$?" >> "$STATE_DIR/rc.$phase"
}
collect_state before
# 사전 수집 오류 확인: 아래 중 하나라도 실패(접근 오류·명령 부재)면 INCOMPLETE => ABORT
#   (getent passwd 대상 부재 rc 2 는 "확인된 부재"로 허용하고, 124/어 배포 도구 오류만 INCOMPLETE 로 분류한다)
```

- 상태 판정 표준(v14.45 §5.2): **확인 성공 + 대상 미존재 = 확인된 부재** / 명령 실행 오류 = `UNVERIFIED` / 접근 권한 오류 = `UNVERIFIED` / 사전·사후 자료 누락 = `INCOMPLETE` / 운영 환경 여부 미확인 = `ABORT` / 정리 여부 미확인 = `CLEANUP_UNVERIFIED`.
- 시험 전후 상태를 같은 형식으로 다시 기록해 대조한다.
- 시험용 Ed25519 키·합성 결정·철회 원장은 모두 `$T` 아래에서만 생성하며(실제 HK 서명 키 금지), 종료 시 삭제·부재를 확인한다.
- 실제 인증정보(`auth.json`, 운영 코드/토큰, 운영 DB 접속정보)는 어떤 형태로도 이 환경에 복사하지 않는다.

### 1.6 G5 — R3~R5 전용 환경 게이트 (해당 시험을 하나라도 수행할 때 필수)

R3~R5는 시험 셸에 다음을 **명시적으로 설정한 경우에만** 시작한다. 비어 있으면 절차서의 명령을 실행하지 않는다.

```bash
# G0~G4 통과를 사람이 확인한 뒤에만 아래를 설정 (값은 승인 레코드의 환경 식별자)
export ISOLATED_DISPOSABLE_ENV_CONFIRMED=1
export ISOLATED_ENV_ID=<HK-APPROVED-ISOLATED-ENV-ID>
export EXTERNAL_RESTORE_POINT_VERIFIED=1
# 미설정 상태에서 아래 R3~R5 절차로 이동 금지
test "${ISOLATED_DISPOSABLE_ENV_CONFIRMED:-0}" = "1" \
  && test "${EXTERNAL_RESTORE_POINT_VERIFIED:-0}" = "1" || { echo "R3_R5_ABORT_NO_ISOLATED_ENV_CONFIRMATION"; exit 1; }
```

## 2. 시험 공통 설정 (임시 루트, 종료 시 정리)

```bash
PKG=<PACKAGE_DIR>/02-SCRIPTS-OS-VAL-PREP
T=$(mktemp -d /tmp/iaas-realperm.XXXXXX)
H="$T/host"                                   # synthetic root prefix (offline-test 프로필 전용)
mkdir -p "$H/etc" "$H/var/lib" "$H/srv" "$H/usr/local/sbin" "$H/usr/local/lib/iaas" "$T/out"
printf '0123456789abcdef0123456789abcdef\n' > "$H/etc/machine-id"   # 합성 machine-id (실제 값 아님)
chmod 0644 "$H/etc/machine-id"
# 시험 전용 Ed25519 키(임시) 생성: ssh-keygen -t ed25519 -f "$T/hk_test" -N '' -C synthetic-test
```

- 모든 시험은 `IAAS_EXECUTION_PROFILE=offline-test IAAS_ROOT_PREFIX="$H"`로 **실제 커널 권한** 아래에서 실행한다. `PATH`는 실제 시스템 바이너리만 사용한다(가짜 `sudo`/`stat` 없음).
- 단, R5에서만 `$T/stub/nft`(적용 `-f`일 때만 sleep하는 스턴트)를 PATH 앞에 둔다.
- **`IAAS_ROOT_PREFIX="$H"`는 파일 경로만 `$H`로 옮긴다.** R3~R5의 `groupadd/useradd/nft/visudo` 등은 실제 OS에 작용하므로 §1.6 게이트가 필수다.
- 정리는 일반 사용자 `trap`만으로는 부족하다(R1/R2가 `$T` 안에 root 소유 0700/0600 항목을 만든다). §11의 root 경유 정리·검증 절차를 사용한다.

## 3. R1 — 실제 커널 DAC로 보호 경로 비가시성 확인 (A: 시스템 변경 없음)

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
import os,stat,sys
p=sys.argv[1]; st=os.stat(p); print("R1_OK_PRESENT", stat.S_ISREG(st.st_mode), st.st_size)
PY
```

합격 기준: (a) `R1_OK_BLIND` + `R1_OK_EACCES`, (b) `R1_OK_PRESENT True <size>`. 정리는 §11의 root 경유 정리로 `$T` 전체를 제거·확인한다.

## 4. R2 — 보호 파일 출력 계측 실패 ≠ 0 (A: 시스템 변경 없음)

설치기 내부 함수 `measure_output_bytes`만 추출해 실행한다(설치기 실행 없음).

```bash
P="$T/r2"; mkdir -p "$P/rootonly" "$P/out"
printf '1234567890' > "$P/rootonly/evidence.json"          # 실제 10바이트
: > "$P/rootonly/zero.json"                                 # 실제 0바이트
sudo -n chown -R root:root "$P/rootonly"
sudo -n chmod 0700 "$P/rootonly"; sudo -n chmod 0600 "$P/rootonly"/*.json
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

## 5. R3 — 보호된 prestate에서 자동 롤백 진입 (B: 실제 OS 변경 가능 · 격리 환경 전용)

> **경고: 이 절차는 실제 `groupadd/useradd iaas-audit`, 실제 nft 테이블 `inet iaas_egress`, 설치 파일 생성/제거를 수행할 수 있다. 운영 DART VM에서는 실행 금지. §1.6 게이트(G0~G5) 통과 후 HK 승인된 독립·폐기 가능 환경에서만 실행한다.**

```bash
test "${ISOLATED_DISPOSABLE_ENV_CONFIRMED:-0}" = "1" || { echo "R3_ABORT"; exit 1; }
# 합성 결정 파일·철회 원장·키는 §2 임시 키로 생성. --hk-now 는 offline-test 프로필에서만 허용.
IAAS_EXECUTION_PROFILE=offline-test IAAS_ROOT_PREFIX="$H" \
  bash "$PKG/apply-option-b.sh" --execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B \
    --hk-decision "$T/dec.json" --hk-signature "$T/dec.json.sig" \
    --hk-allowed-signers "$T/hk.allowed_signers" --hk-revocations-dir "$T/rev" \
    --hk-consume-ledger "$H/var/lib/iaas-decisions/consumed" \
    --execution-id EXEC-REALPERM-0001 --expected-case IAAS-FIELD-ENV-BOUNDARY-01 \
    --expected-commit <HEX40> --expected-manifest-sha256 <MEASURED-ARTIFACT-SHA256> \
    --expected-host <MEASURED-HOST-ID-FOR-$H> --hk-now <ISO8601> \
    --verifier "$PKG/verify-hk-decision.sh" --scripts-dir "$PKG"
# 중간 실패 유도: 시험 전용 스턴트 visudo(rc1)를 PATH 앞에 두고 재실행한다.
# 기대: rc24, stderr 에 "root-verified PRESENT" + "rollback rc=0",
#       rollback-report-EXEC-REALPERM-0001.json rollback_status=ROLLBACK_VERIFIED,
#       checks: directory_listing_verified=true, originals_content_verified_on_archive_failure 해당 시,
#       timing.rollback_started_at <= timing.rollback_completed_at
sudo -n stat -c '%U %G %a' "$H/var/lib/iaas-evidence/prestate"   # 기대 root root 700
```

합격 기준: rc24, `rollback rc=0`, rollback report `ROLLBACK_VERIFIED`, `failure_reason`에 유도한 실패 원인 기록, 소비 레코드 보존, stderr에 "no mutation performed" 부재. **사후 정리**: 실제 `iaas-audit` 사용자/그룹·nft 테이블·설치 경로가 남지 않았는지 §11 전후 대조로 확인하고, 잔존 시 승인된 복원 경계(스냅샷 복원 등)로 되돌린다. 독립 환경의 `apply`는 DART 비대상이므로 rc28(`DART_UNAFFECTED_VERIFIED=false`)이 정상 설계이며, 이는 운영 DART 무영향 PASS가 아니다(§9).

## 6. R4 — 자원 생성 후 manifest 갱신 실패 → 상태 불확실 (B: 실제 OS 변경·잔존 가능 · 외부 복원 경계 필수)

> **경고: R4는 정상 기대 결과 자체가 "자동 롤백 없음 + stale manifest + 생성 자원 잔존"이다.** 패키지의 `rollback.sh`로는 복구할 수 없다(stale manifest에 생성 사용자가 없다). **시험 전에 외부 스냅샷/복원 지점을 준비**하고, 시험 후 그 경계로 되돌린다. 운영 VM 금지.

```bash
test "${ISOLATED_DISPOSABLE_ENV_CONFIRMED:-0}" = "1" || { echo "R4_ABORT"; exit 1; }
test "${EXTERNAL_RESTORE_POINT_VERIFIED:-0}" = "1" || { echo "R4_ABORT_NO_EXTERNAL_RESTORE"; exit 1; }
# 격리 시험 환경에서 $T/stub/install 스턴트로 useradd 이후의 prestate-*.json 설치 시 rc1을 반환하게 하여 설치기 실행
# 기대: rc29, stderr 에 MUTATION_STATE_UNCERTAIN / RECOVERY_REQUIRED / AUTOMATIC_RETRY_FORBIDDEN
#       stdout 에 APPLY_STATE=APPLIED 없음, "no mutation performed" 없음
#       소비 레코드 보존, rollback-report 파일 없음(자동 롤백 시도 없음)
#       state-uncertain-EXEC-REALPERM-0002.json 존재(state=MUTATION_STATE_UNCERTAIN)
```

합격 기준(기대 동작): 위 기대대로 상태 불확실·자동 재시도 금지가 기록되어야 한다. 이는 "성공"이 아니라 **의도한 실패-안전 반례**다.
**사후 복구(필수)**: (a) 환경 재생성 또는 (b) 외부 스냅샷 복원 또는 (c) 시험자 승인 하의 수동 정리(격리 환경에 한정): `iaas-audit` 사용자/그룹 제거, `inet iaas_egress` nft 테이블 삭제, 설치 경로 제거, 남은 소비 레코드 확인. 그 뒤 §11 전후 대조로 `CLEANUP_VERIFIED`를 확인한다. `CLEANUP_VERIFIED`가 아니면 R4를 PASS로 기록하지 않는다.

## 7. R5 — 정지 단계 wall-clock 상한 (watchdog) 실강제 및 종료 증거 (B · 격리 환경 전용)

```bash
test "${ISOLATED_DISPOSABLE_ENV_CONFIRMED:-0}" = "1" || { echo "R5_ABORT"; exit 1; }
mkdir -p "$T/stub"
cat > "$T/stub/nft" <<'EOF'
#!/bin/sh
# 적용(-f) 때만 30초 정지; list/delete 는 즉시 성공 (격리 시험 전용 스텁)
case " $* " in *" -f "*) sleep 30 ;;
esac
exit 0
EOF
chmod +x "$T/stub/nft"
# max_elapsed_seconds=10 인 합성 결정으로 격리 환경 설치기 실행 (PATH="$T/stub:$PATH")
```

합격 기준(모두 충족해야 PASS, 아니면 FAIL/NOT_RUN):
1. 전체 적용 실행이 30초 정지보다 훨씬 먼저(≤ 25초) rc24로 종료.
2. rollback report `timing` 블록에 시각이 **분리 기록**되고 순서가 맞음:
   `apply_started_at <= deadline_at(=apply_started+10s) <= watchdog_triggered_at <= mutation_stopped_at <= rollback_started_at <= rollback_completed_at`.
3. 감시자 작동 시각과 실제 변경 작업 종료 시각의 간격이 유한(`mutation_stopped - watchdog_triggered` ≤ 약 3.5초: 1초 TERM 유예 + 2초 KILL 확인 상한).
4. `timing.watchdog_targets`에 정지 단계의 실제 자식 PID가 포함되고 `terminated=true`·`exited=true`이며, 해당 PID가 시험 종료 시점에 살아 있지 않음(`/proc/<pid>` 부재 또는 zombie). 30초 sleep이 자연 완료되지 않았음을 함께 확인.
5. rollback report 체크 `watchdog_termination_confirmed=true`(종료 확인 실패·이벤트 누락 시 `false` + `ROLLBACK_FAILED` rc32 → PASS 아님), `watchdog_event_valid=true`.
6. 기한 초과에도 **필수 복구·증거 보존은 생략하지 않는다**: 자원 제거·증거 보존이 완료되어야 하며, 복구 시간은 실행 기한과 별도 측정값으로 기록된다.

## 8. R6/R7 — collector 신원 계약과 root 전용 소비 원장 (C: 실제 설치 승인 후)

sudoers 5명령 제한의 **실제 커널 집행**은 `/etc/sudoers.d/90-iaas-collector`와 `iaas-audit`가 실제로 설치된 뒤에만 검증 가능하다. APPLY 이전에는 문법만 확인한다.

```bash
visudo -c -f "$PKG/sudoers-iaas-audit"      # 기대: parsed OK
```

APPLY 승인·설치 후(HK 승인된 격리 환경 또는 운영 APPLY 승인 후 운영 VM):

```bash
sudo -n stat -c '%U %G %a' /var/lib/iaas-decisions/consumed     # 기대 root root 700
python3 - <<'PY'                                                 # iaas-audit 로 실행 시 PermissionError 기대
open("<CONSUMED_LEDGER_DIR_PATH>/<DECISION_ID>.consumed.json","rb").read()
PY
/usr/local/sbin/iaas-collector verify IAAS-FIELD-ENV-BOUNDARY-01 ; echo rc=$?   # 기대 3, ROOT_REQUIRED
/usr/local/sbin/iaas-collector head   IAAS-FIELD-ENV-BOUNDARY-01 ; echo rc=$?   # 기대 3, ROOT_REQUIRED
sudo -n /usr/local/sbin/iaas-collector append IAAS-FIELD-ENV-BOUNDARY-01 <envelope.json>   # ok=true, readback_verified=true
sudo -n /usr/local/sbin/iaas-collector verify IAAS-FIELD-ENV-BOUNDARY-01                   # ok=true, head 일치, independent_pass_promoted=false
sudo -n /usr/local/sbin/iaas-collector head   IAAS-FIELD-ENV-BOUNDARY-01                   # count/head 요약만
sudo -n /usr/local/sbin/iaas-collector verify NOT-AN-IAAS-CASE ; echo rc=$?                # 기대 rc!=0 (sudo 거부)
```

합격 기준: EACCES, 비특권 직접 호출 rc3 `ROOT_REQUIRED`(원장 접근 오류 코드 아님), 세 `sudo -n` 명령 rc0·최소 요약만, 비케이스 거부, 원장 원문 필드 미노출. 계정·sudoers 설치·운영 서비스 상태는 **별도 HK 승인 단위**다.

## 9. R8/R9 및 환경별 판정 분리 (독립 시험 환경 vs 운영 DART VM)

### 9.1 R8 — 호스트 3자 결합 실측

```bash
python3 - <<'PY'
import hashlib
raw=open("/etc/machine-id").read().strip()
print("iaas-host-v1-"+hashlib.sha256(raw.encode()).hexdigest()[:32])
PY
sudo -n python3 - <<'PY'
import json,glob
for p in glob.glob("/var/lib/iaas-evidence/prestate/apply-report-*.json"):
    d=json.load(open(p)); print(p, d.get("host_measured"), d.get("execution_id"))
PY
```

합격 기준: 측정 호스트·적용 보고서 `host_measured`·소비 레코드 `target_host`·봉투 `target_host` 모두 일치. 불일치 봉투를 append 하면 rc9 `E_EVIDENCE_EVENT_TARGET_HOST_MISMATCH`로 거부되어야 한다. **독립 시험 환경에서 측정한 호스트 결합은 그 환경의 결과이며 운영 VM 호스트 결합으로 승격하지 않는다.**

### 9.2 R9 — 실제 nft / bwrap / ssh-keygen / DART 상태

- `sudo -n nft list table inet iaas_egress` 구조·drop counter 규칙 확인, `iaas-egress-allow verify`의 `verified=yes`+`drop_packets` 확인.
- 실제 `bwrap` 네임스페이스·`/etc/resolv.conf` 부재·합성 인증 분리 확인(`iaas-verify-boundary-negatives --stage build`).
- 실제 `ssh-keygen -Y verify`로 서명 검증된 결정 파일로만 소비.

### 9.3 환경별 판정 분리 (운영 게이트를 삭제하지 않는다)

| 검증 | 독립 시험 환경 | 운영 DART VM |
|---|---|---|
| 실제 Linux 사용자 권한 | 필수 | 필수 |
| 실제 root 전용 파일 권한 | 필수 | 필수 |
| 실제 sudoers 제한 | 필수 | 필수 |
| 실제 nft·bwrap 작동 | 필수 | 필수 |
| 승인 소비 및 증거 결합 | 합성 승인·임시 키 | 실제 승인 별도 |
| DART 서비스 4종(`dart-monitor`·`dart-collab`·`codex-watch`·runner) | **비설치 사실을 입증한 경우에만 비대상** | **필수** |

- 독립 시험 환경에서는 DART 서비스가 없는 것이 정상이며, 설치기 종료 코드는 `rc28 E_UNAFFECTED_UNVERIFIED` + `DART_UNAFFECTED_VERIFIED=false`일 수 있다. 이는 **운영 DART 무영향 PASS가 아니며** 자동 PASS로 바꾸지 않는다. 결과에는 `INDEPENDENT_ENV_DART_SERVICES_NOT_INSTALLED_PROVEN=true`와 `OPERATIONAL_DART_UNAFFECTED_VERIFIED=NOT_APPLICABLE`을 별도로 기록한다.
- 운영 VM의 DART 무영향 검증(4/4 유닛 active, sshd 22, postgres 5432)은 운영 APPLY 단계의 필수 게이트로 그대로 유지한다. 독립 환경의 합격 결과는 운영 환경 승격 근거가 아니다.

## 10. 결과 기록

- 각 시험의 명령·종료 코드·기대 대비 실제 출력·rollback report `timing`·체크 항목을 승인된 증거 위치에 텍스트로 보존한다(비밀값·실제 IP·실명·운영 호스트 ID 원문 미기록).
- 실패한 항목은 PASS로 쓰지 않는다. 실행하지 못한 항목은 `NOT_RUN`으로 남긴다. 종합 판정은 `PASS / FAIL / NOT_RUN`을 시험별로만 쓰고, 독립 환경 결과를 운영 결과로 합산하지 않는다.

## 11. 정리·검증(CLEANUP_VERIFIED) — 필수

```bash
# (1) 시험 종료 후 root 소유 임시 자원까지 정리 (일반 사용자 trap만으로는 부족)
sudo -n chmod -R u+rwX "$T" 2>/dev/null || true
sudo -n rm -rf -- "$T"; trc=$?
test -e "$T" && echo CLEANUP_FAIL_TEMP_LEFT || echo CLEANUP_OK_TEMP
# (2) 시험용 임시 개인키 잔존 여부 (조회 명령의 rc 도 확인; 조회 실패를 "0건"으로 쓰지 않는다)
find /tmp -maxdepth 1 -name 'iaas-realperm.*' -print; frc=$?
[ "$frc" -eq 0 ] || echo CLEANUP_UNVERIFIED_find_rc=$frc
# (3) 실제 자원 잔존 확인 (전후 대조) — 수집 명령 rc 를 항목마다 기록하고,
#     하나라도 오류면 UNVERIFIED/INCOMPLETE 로 기록 (아래 collect_state 재사용)
collect_state after
diff -u "$STATE_DIR/identity.before" "$STATE_DIR/identity.after" || echo REVIEW_IDENTITY_DIFF
diff -u "$STATE_DIR/nft-tables.before" "$STATE_DIR/nft-tables.after" || echo REVIEW_NFT_DIFF
diff -u "$STATE_DIR/sudoers.d.before" "$STATE_DIR/sudoers.d.after" || echo REVIEW_SUDOERS_DIFF
diff -u "$STATE_DIR/paths.before" "$STATE_DIR/paths.after" || echo REVIEW_PATH_DIFF
diff -u "$STATE_DIR/units.before" "$STATE_DIR/units.after" || echo REVIEW_UNITS_DIFF
diff -u "$STATE_DIR/listen.before" "$STATE_DIR/listen.after" || echo REVIEW_LISTEN_DIFF
```

합격 기준(모두 충족해야 `CLEANUP_VERIFIED`):
- 사전·사후 수집 명령이 **모두 성공(rc 0 또는 확인된 부재 rc)**했고, 시작 전 상태 기록(§1.5)과 종료 후 상태가 **신규 사용자/그룹·nft 테이블·설치 경로·sudoers·서비스·수신 포트 전 항목에서 일치**한다. 수집 오류가 하나라도 있으면 `INCOMPLETE`/`UNVERIFIED`이며 `CLEANUP_VERIFIED`를 선언하지 않는다.
- root 소유 임시 자원(`$T` 내부 포함) 제거 확인, 임시 개인키 잔존 0(조회 명령 성공 확인 포함).
- R3~R5에서 생성된 실제 자원은 승인된 복원 경계로 원상복구되었고 그 방법(외부 스냅샷 복원/재구성/승인된 수동 정리)이 기록됨.
- 정리 결과 미확인 시 `CLEANUP_VERIFIED`를 선언하지 않으며 해당 시험을 PASS로 기록하지 않는다.

## 12. 이 절차로도 대체되지 않는 것

- 운영 VM의 DART 무영향 검증(적용 전후 실측), 실제 FIELD-EGRESS 승인 호스트 도달성(별도 HK 허용 필요), FIELD-PILOT·REAL_663·HK-D7·DG-3~DG-6·D-03·FV.
- `sudoers` 실제 집행 전(APPLY 전) 상태의 R6/R7은 문법 검증만 수행하며 **NOT_RUN**으로 기록한다.
- 이 문서의 어떤 내용도 실제 OS 시험·운영 적용·계정/방화벽 변경에 대한 승인을 대신하지 않는다.

## 13. R1~R5 실증 결과와 F-1~F-4 개정 (2027-01-02, `iaas-osval-01` 폐기 가능 VM)

### 13.1 실행 환경·게이트·결과 요약

- 대상: `iaas-osval-01` (비-DART 폐기 가능 검증 VM, Oracle Linux Server 9.8, kernel `6.12.0-209.119.7.2.el9uek.x86_64`, 1-OCPU, 약 0.49 GiB RAM). G1 비-DART 재확인(유닛 0/4 active·DART 경로 부재·5432 미리스닝·IMDS 표시명 일치), G2 외부 복원 지점(HK 부트 볼륨 백업) 확인, G3 체크섬 `SHA256SUMS 44/44 OK`·`ARTIFACT-MANIFEST 10/10 OK`, G4 전후 스냅샷, G5 `ISOLATED_DISPOSABLE_ENV_CONFIRMED=1`·`EXTERNAL_RESTORE_POINT_VERIFIED=1`.
- 상세 증거: `iaas-osval-01-r1r2-result-20270102.json`(R1~R2), `iaas-osval-01-r3r5-result-20270102.json`(R3~R5, F-1~F-4 원문).
- **R1~R2 (A)**: `PASS` — 실제 커널 DAC(EACCES), umask 경계, `measure_output_bytes` 실패≠0(`MEASUREMENT_ERROR`), R2 반례 4건(순회 오류·FIFO·빈 디렉터리 rmdir 전용·미아카이브 내용 보존) PASS, 시스템 변경 0.
- **R3~R5 (B, production 프로파일 실경로)**: `R3 PASS`(rc24, 자동 롤백 검증 체크 20/21 — 단일 실패 `blast_dart_services_active`는 비-DART VM 환경 요인), `R4 PASS`(rc29, `MUTATION_STATE_UNCERTAIN`·`RECOVERY_REQUIRED`·`AUTOMATIC_RETRY_FORBIDDEN`, 문서화된 수동 정리 option (c)로 잔존 자원 제거·`CLEANUP_VERIFIED=true`), `R5 PASS`(watchdog 기한-트리거 +14 ms, 트리거-정지 +218 ms, 대상 4 PID 전부 종료 확인, 필수 복구·증거 보존 유지).
- **R6~R9 잔여**: §8~§9의 `NOT_RUN`/부분 관찰 범위 그대로다(아래 13.4).
- **사후 원상 복구**: 기능 스냅샷 전후 동일(계정·그룹·nft 기본 3테이블·iaas 경로·sudoers.d·프로세스·리스닝 포트), 승인된 `bubblewrap 0.6.3-1.el9_8.1` 설치만 유지.

### 13.2 F-1~F-3 수정 반영 (패치본 `02-SCRIPTS-R1R5-PATCHED/`, 오프라인 164/164 PASS)

- **F-1 (HIGH)** — `verify-boundary-negatives.sh` `sbx()`의 `--run-id "neg-$rid-$$"`에 `zone` 누락. `tool`/`client` 양쪽 `nodart`가 같은 run-id를 써서 실 Linux의 배타적 `mkdir`(run-isolated-audit.sh `E_RUNID`, rc5)과 충돌했고 `client_dart_paths_absent`가 FAIL로 기록됐다(오프라인 가짜 `mkdir`이 배타성을 흉내내지 않아 155건이 놓침). → `--run-id "neg-$zone-$rid-$$"`로 변경, 빌드 단계 24/24 PASS·충돌 0건을 배타적 mkdir 에뮬레이션으로 검증.
- **F-2 (MEDIUM)** — `offline-test` + 비어 있지 않은 `IAAS_ROOT_PREFIX` 모드는 `sudo`가 `IAAS_ROOT_PREFIX`·`IAAS_EXECUTION_PROFILE`·PATH 스텁(`nft`/`install`/`visudo`)을 전달한다는 전제에 의존한다. 실제 `sudo`의 `env_reset` + `secure_path=/sbin:/bin:/usr/sbin:/usr/bin`는 셋 다 끊어서 sudo 경유 egress helper가 호스트 `/etc/iaas/egress-allowlist.conf`를 읽어 `rc9 ALLOWLIST_CONFIG_MISSING`으로 중단됐다(단일 사용 결정 소비가 먼저 일어난 뒤 실패). → 수정본 `apply-option-b.sh`는 `offline-test` + prefix 모드에서 HK 결정 검증·소비 **이전에** 배달 상태를 확인해 `rc2 E_OFFLINE_SUDO_BOUNDARY`로 명시 실패한다(승인 소비 0). **production 프로파일 경계는 불변**(비어 있지 않은 prefix·`--hk-now`·`--verifier`·`--scripts-dir` 거부 유지, 새 사전점검은 production에서 실행되지 않음). 실증은 §5~§7처럼 **production 프로파일 + 임시 파일시스템 마운트 네임스페이스 스텁**으로 수행했고, prefix 레시피는 환경 보존 sudo 래퍼 또는 production 프로파일로 대체한다.
- **F-3 (MEDIUM)** — `iaas-egress-allow.sh init`가 allowlist 파싱 전에 `nft -f -`로 실커널 테이블 `inet iaas_egress`을 만들었다. 파싱 실패(rc9/10/11) 시 테이블이 잔존하고 설치기 manifest에 기록되지 않아 롤백이 "기존 테이블"로 보존했다(실제로 P-R3 후 호스트에 잔존 → 수동 삭제). → `init`는 **allowlist 파싱·해석·전역 유니캐스트 검증을 먼저** 수행하고, 테이블 생성 뒤 실패하면 이번 호출이 만든 테이블을 EXIT 트랩으로 삭제한다. 실패 주입 검증: missing/malformed/non-global/unresolved → rc9/9/10/11·`nft -f` 미도달·잔존 테이블 0; 생성 후 verify 실패 → rc8·삭제; `nft -f` 실패 → rc8·테이블 0.

### 13.3 F-4 (INFO) — 1-OCPU VM의 R5 수치 상한 개정

- §7의 `max_elapsed_seconds=10`과 "rc24까지 ≤25초"는 이 1-OCPU VM에서 **동시에 성립하지 않는다**: 차단 단계 이전의 preamble(검증기 2회·ssh-keygen·루트 소비·groupadd/useradd·디렉터리 9개·헬퍼 5개·egress 설정)이 **10.4~10.6초**(prod 10610 ms, prefix 10376 ms)로 측정되어 10초 기한은 차단 단계 시작 전에 발화한다.
- 실증에서는 `max_elapsed_seconds=16`으로 조정해 트리거가 30초 블록의 5390/5624 ms 지점에 착지, `rc24`까지 27.1초(prod)/26.9초(prefix), 롤백 완료까지 25.5/25.4초였다. R5 합격 속성 6종은 모두 성립했다.
- 개정 지침: 느린 호스트에서는 `max_elapsed_seconds = 측정된 preamble + 5초`로 정하거나, 상한을 "차단 단계 시작 기준"으로 표현한다("≤25초" 절대값 대신). 이는 수치 상한의 호스트 의존성에 대한 정직한 기록이며 합격 기준 자체를 낮추지 않는다.

### 13.4 이번 실증 이후에도 남은 범위 (정직한 잔여)

- **R6/R7**: 절차상 `NOT_RUN (REQUIRES_AUTHORIZED_INSTALLATION)`. 임시 설치 상태에서 동등 관찰만 수행(`sudo -n true`/`id`/`cat /etc/shadow`/egress helper init 거부, refresh·verify 허용, 비특권 원장 EACCES, collector `verify/head` `ROOT_REQUIRED` rc3). 정상 증거 봉투 append→verify happy-path는 `NOT_RUN`.
- **R8**: 부분 — 측정 호스트 = apply-report = 소비 레코드 = manifest 일치, **봉투 target_host는 `NOT_RUN`**.
- **R9**: 부분 — 실 nft drop 카운터·실 bwrap 네임스페이스·실 ssh-keygen -Y verify PASS, **FIELD-EGRESS 승인 호스트 도달성은 `NOT_RUN`**, 운영 DART 4유닛 무영향은 이 비-DART VM에서 `NOT_APPLICABLE`.
- FIELD-PILOT·REAL_663·HK-D7·DG-3~DG-6·D-03·FV 및 운영 DART VM 검증은 이 문서 범위 밖이다.

---

## 14. R6~R9 통합 실증 결과 (2027-01-02, `iaas-osval-01` · `IAAS-FIELD-ENV-BOUNDARY-01-OS-VAL-R6R9-01`)

### 14.1 게이트·정상 APPLY

- G1 비-DART 재확인: 동일 호스트(SSH host key prefix `57e2cd9e3522`·hostname hash `cb456fd91673e5f7`·machine-id raw sha prefix `c699e65ef302b69d`), Oracle Linux 9.8, DART 유닛 0/4 inactive·DART 경로 6종 부재·5432 미청취·IMDS displayName `iaas-osval-01`. `dnf` 호출 0회.
- 사전 정합화: 이전 `CLEANUP_VERIFIED=false`는 잔존물이 아니라 `/tmp` 초기 목록의 요약 표기(`systemd-private-<id> (4 units)`)와 사후 상세 이름 목록의 비교 형식 불일치였다. 이전 false는 소급 변경하지 않고 현 상태를 신규 기준 상태로 확정(/tmp 8항목·nft 기본 3테이블·sudoers 3파일·iaas 경로 전무·bubblewrap 0.6.3 유지).
- G3 `ARTIFACT-MANIFEST.sha256` 10/10 OK → **정상 APPLY rc28**(비-DART 환경의 `E_UNAFFECTED_UNVERIFIED`, `APPLY_STATE=APPLIED`, `APPLY_EVIDENCE_COMPLETE=true`, manifest status `APPLIED`). 합성 HK 결정(임시 Ed25519 키, 종료 시 삭제) 사용.

### 14.2 패치본 실증 (F-1/F-2/F-3)

| 항목 | 결과 |
|---|---|
| F-1 | 실 Linux 빌드 네거티브 24건 = **22 PASS / 2 FAIL**. FAIL 2건은 비-DART 환경 요인(`blast_dart_services_active` 0/4, `blast_postgres_listening` 5432 부재 → `NOT_APPLICABLE`). **`client_dart_paths_absent` PASS**(충돌 소멸), run 디렉터리 `neg-tool-*`/`neg-client-*` 구분. overall=FAIL은 그대로 기록 |
| F-2 | offline-test + 비어 있지 않은 prefix를 stock sudo로 실행 → **rc2 `E_OFFLINE_SUDO_BOUNDARY`**(env_reset/secure_path·누락 항목 IAAS_ROOT_PREFIX/IAAS_EXECUTION_PROFILE/PATH_STUB:nft·install·visudo), 소비 원장 미생성 |
| F-3 실커널 | 테이블 삭제 후 설치 헬퍼로 missing rc9 / malformed rc9 / unresolved rc11 → **매회 `inet iaas_egress` 0개**. 정상 재init rc0 `verified=yes`, 재init 충돌 rc8 `E_TABLE_COLLISION` |
| F-3 삭제 실패 처리 | 오프라인 반례 5건 PASS(삭제 rc1 → rc12·residual=true, 재조회 실패 → rc12·residual=UNKNOWN, 소유 불일치 → 삭제 안 함, 상태 조회 오류 → init/verify/refresh rc8, 성공 시 구조화 기록 후 rc8). 실커널 삭제 강제 실패는 고립된 실패 주입 수단 제한으로 오프라인 검증(한계 명시) |

### 14.3 R6~R9

- **R6 PASS**: sudoers 0440 root:root `visudo -c` OK·`sudo -l`에 5명령만(refresh/verify/collector append */verify IAAS-*/head IAAS-*). iaas-audit(uid 987)의 sudo true/id/cat shadow/egress init·status/임의 bash/비케이스 전부 거부(rc1), 허용 2명령 rc0 `verified=yes`. 비특권 직접 collector head/verify/append rc3 `ROOT_REQUIRED`. DAC로 prestate·consumed·sudoers EACCES, egress conf 읽기·쓰기 EACCES, run 쓰기 OK·input/intake EACCES. 계정 `LK`·shadow locked.
- **R7 PASS**: 실제 소비 기록·apply report에 결합된 합성 봉투 `sudo collector append` rc0 seq1 `readback_verified=true`(head `c60b3c63…`), head/verify rc0 count=1 최소 필드만. 호스트 불일치 봉투 → collector rc9 `EVIDENCE_EVENT_TARGET_HOST_MISMATCH`(ledger 변경 0). 보호 원장 사본 변조 → `EVIDENCE_HASH_MISMATCH:1` rc1, 원본 verify rc0 유지. 원장 최종 perms root root 600.
- **R8 PASS**: measured = consumption.target_host = apply report host_measured = manifest target_host = envelope target_host 5자 일치(prefix `iaas-host-v1-0bfbf50d295`), 불일치 거부 rc9.
- **R9 PASS(기술 프로브)**: 실 nft 구조/verify `verified=yes`, drop delta — audit→TEST-NET `0xC0000255:443` +2·loopback:22 +2, **opc는 둘 다 +0**. 실 bwrap 0.6.3(빌드 검증). 실 ssh-keygen -Y verify 정상 VRC=0·변조 BADVRC=255. **FIELD-EGRESS = NOT_RUN**(HK #187012에 승인 목적지 명시 없음; 실제 AI 호출·유료 0).

### 14.4 복구·정리

- `rollback.sh` rc32(ROLBACK_FAILED): failed 3 = `blast_dart_services_active`(비-DART) + `created_dirs_removed`·`unexpected_content_preserved` — 후자 2건은 R7 시험 봉투 2개를 `/srv/iaas/intake`에 롤백이 데이터 보존 원칙대로 남긴 결과. 계정/그룹·sudoers·헬퍼·nft·기동 디렉터리는 제거됨.
- 증거(apply report·prestate manifest·소비기록·ledger·rollback-archive·intake 봉투) 추출 후 보존 evidence/decisions·`/srv/iaas`·`/tmp` 임시 정리. 사전↔사후 대조 전 항목 동일, `bubblewrap 0.6.3-1.el9_8.1`(rpm -V rc0)만 유지.
- 운영 DART VM 무영향: `NOT_APPLICABLE`(비-DART)·운영 게이트 미삭제. FIELD-PILOT·REAL_663·HK-D7은 범위 밖/미승인 유지.

