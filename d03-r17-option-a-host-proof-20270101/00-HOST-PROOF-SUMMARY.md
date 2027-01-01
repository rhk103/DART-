# D-03 P2-R17 Option A — 실제 호스트 격리 경계 실증 요약 (`D03-R17-OPTION-A-HOST-PROOF-01`)

- **Case ID**: `D03-R17-OPTION-A-HOST-PROOF-001`
- **대상 감사**: `D-03 v8.57-R17-OPTION-A-ISOLATION-AUDIT` (`D03-R17-OPTION-A-ISOLATION-001`, 커밋 `ba06d39e3c1865c5f1677378dbeee7691b87f194`)
- **요청 패키지**: `D03-R17-OPTION-A-HOST-PROOF-01` — 필수 체크 `HA-01 ~ HA-10`
- **실행 시각**: 2027-01-01 15:21:02 ~ 15:21:06 KST (`2027-01-01T06:21:02.269Z` ~ `2027-01-01T06:21:06.982Z`, UTC)
- **실행 환경**: 오라클 리눅스 9.8 호스트 · 커널 `6.12.0-208.112.5.2.el9uek.aarch64` · **비특권 `uid 1000`** (권한 확장·sudo·인프라 변경 **0회**)
- **증거 등급**: `HOST_MEASURED` (실제 호스트 커널에서 실행한 측정값만 기록)
- **경계**: `d03_only: true` · `iaas_mixed: false` · `approval_issued: false` · `execution_authorized: false` · `operationalCutoverReady: false`
- **종합 결과**: **HA-01 ~ HA-10 전 항목 `PASS` (10/10, `HOST_MEASURED`)** · `hostBoundaryEligible: true` · `failedControls: []` · `unverifiedControls: []`

> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동에 가장 빠른 최소 경로로 판정·권고해 주세요."

---

## 0. 한눈에 보는 결과

| 체크 | 항목 | 판정 | 핵심 실측 |
|---|---|---|---|
| `HA-01` | 신규 독립 폐기 경계 A/B | **PASS** | `bubblewrap 0.6.3 --unshare-all` · A/B의 `mnt`·`net`·`user`·`pid` 네임스페이스 inode 전부 상이 · 전용 `/workspace` tmpfs `0:58` vs `0:65`(mountId 876 vs 895) · 생존 중첩 **2,575.45 ms** |
| `HA-02` | 동일 문자 절대 receipt 경로 | **PASS** | 두 실행 모두 동일 문자 경로 `/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp/D03-RECEIPT.json` 에 **Node(v22.23.5)가 직접 기록** · 접두어 0 · A/B 동시 생존 중 서로 다른 내용 공존(sha256 `e7a3c80d…` vs `93918a93…`, 각 356 B) · 호스트 원경로 쓰기 0 |
| `HA-03` | 원본 증거 읽기 전용 | **PASS** | 읽기 전용 바인드 마운트 · 7개 파괴 시도 모두 정확 errno로 `EXPECTED_DENIAL` (`append→EACCES`, 나머지 `create/unlink/rename/chmod/truncate/mkdir→EROFS`) · 전후 지문 동일(`3da43065…`) · 실행 중 원본 `chmod` 0회 |
| `HA-04` | 공유 작업공간 RW 비노출 | **PASS** | 경계 안 rw 마운트는 전부 **사설 tmpfs/proc/devtmpfs/devpts** 뿐, 호스트 파일시스템 rw 마운트 **0** · 제품 저장소·홈 디렉터리 경계 내 **미존재(ENOENT)** · 공유 작업공간 대체물 쓰기 4종 모두 `EROFS`(`EXPECTED_DENIAL`), 전후 지문 동일(`40e5a5e4…`) |
| `HA-05` | 진행 중 동료 실행 보존 | **PASS** | B가 살아 있는 상태에서 A 경계 폐기(`SIGKILL`, 26.65 ms, pid·하위 2개 소멸) → B **동일 pid·동일 네임스페이스·상태 `S`** 생존 확인 → B receipt sha256 불변 재확인 → 같은 사설 영역에 추가 파일 184 B 기록 성공 |
| `HA-06` | 대상 런타임 네트워크·발송 격리 | **PASS** | 새 netns(`lo`만 존재) + **seccomp-BPF 44 syscall EPERM**(`no_new_privs=1`, exec 후 Node 자식까지 승계) · Python 9종 + **Node 3종**(`connect`/`bind`/`connect`) 전부 `EPERM` `EXPECTED_DENIAL`(총 46/46) · 환경변수 6키만, 금지 키 0·자격증명 파일 0 |
| `HA-07` | 사전검사 거부(fail-closed) | **PASS** | 거부 시나리오 **9종 전부 exit 65**, `harnessStarted=false`, `spawnInvocations=0` · 정상 통제 1종만 exit 0·하네스 시작 · 거부 시 공유경로 대체 0 |
| `HA-08` | 비소유 경로 보존 | **PASS** | `OWN-01~07` 전부 충족 — 미등록 경로(`OWNERSHIP_UNREGISTERED_PATH`), 타 실행 등록(`OWNERSHIP_TOKEN_LAUNCHER_MISMATCH`), 내용 불일치(`OWNERSHIP_CONTENT_MANIFEST_MISMATCH`) 모두 **삭제·chmod 0회로 거부** + 스냅샷 동일 보존 · 동시 동일 root 경합 성공 1·거부 1 · 기존 출력 파일 덮어쓰기 거부 |
| `HA-09` | 엄격한 `EXPECTED_DENIAL` 분류 | **PASS** | 정책별 허용 errno만 통과(`readonly {EACCES,EROFS}`, `network/syscall {EPERM}`) · 합성 단위시험 **12/12** · 평가기 음성·양성 대조 **4/4** · 실제 거부 관측 **46건 전부 `EXPECTED_DENIAL`**, `UNEXPECTED_SUCCESS 0`·`UNEXPECTED_ERROR 0` · `except Exception: blocked=True` 패턴 **0** |
| `HA-10` | 폐기·정리 확인 | **PASS** | A/B 프로세스·네임스페이스 소멸 · 호스트 `/workspace` 부재 · 잔여 경로 `[]`·잔여 프로세스 `[]` · 런처 소유 5개 트리 매니페스트 검증 후 정리(오류 0) · 작업 루트 제거 · 호스트 mountinfo 해시 불변 · 제품 저장소 지문 불변(28개 항목 `73065131…`) · `codex-watch.service` 전후 `active` |

---

## 1. 감사 지적과의 대응

| 감사 항목 (v8.57) | 요구 | 이 패키지의 실증 |
|---|---|---|
| `AC-1` 실행별 독립 쓰기 가능 파일시스템 | 상대 실행·공유 공간 쓰기 차단 포함 | `HA-01` — userns+mountns+netns+pidns 별도, 사설 tmpfs root 및 사설 `/workspace` |
| `AC-2` 원본 증거 읽기 전용 | 변경 거부·지문 일치·원본 권한 변경 금지 | `HA-03` — ro-bind + 0444 파일, 파괴 시험은 합성 미러에서만, 전후 지문·모드 불변 |
| `AC-3` 독립 절대 receipt 경로 | 동일 절대 디렉터리·동일 파일명·실행별 내용·접두어 없음 | `HA-02` — 감사 대상 하네스의 **원래 경로 문자열 그대로** 두 실행이 동시 기록, 서로 다른 내용 공존 |
| `AC-4` 공유 작업공간 쓰기 비노출 | 미제공 또는 읽기 전용, lock/receipt 동일 객체 아님 | `HA-04` — 루트 자체가 사설 tmpfs, 호스트 rw 마운트 0, 제품 저장소·홈 미제공, 공유 대체물 ro-bind |
| `AC-5` 동료 실행 증거 보존 | **실행 중** 폐기 후 생존·추가 기록 | `HA-05` — B 생존 중 A 폐기 → B receipt 불변 + 같은 사설 영역 추가 쓰기 성공 |
| `AC-6` 운영 DB·외부 발송 격리 | 실제 목표 실행 경로에 필터 적용·불필요 자원 미제공 | `HA-06` — Node 대상 프로세스에 seccomp 승계, 46건 EPERM, env 6키, 운영 접속 시도 0 |
| `EXT-ISO-A01` 경로·공유공간 격리 실증 부족 | 호스트 실제 경계 | `HA-01`·`HA-02`·`HA-04` |
| `EXT-ISO-A02` 정리 소유권 | 기존 경로 재귀 삭제 금지 | `HA-08` — 등록·매니페스트 불일치 시 무수정 거부, 비재귀 삭제 |
| `EXT-ISO-A03` 예외 일괄 성공 처리 | 정확한 errno·미실측 비승격·실행 전 거부 | `HA-09`·`HA-07` |
| `HL-1~HL-7` 호스트 런처 계약 | 전용 root·사설 절대경로·RO 증거·공유 비노출·네트워크·외부 폐기·fail-closed | `HA-01`·`HA-02`·`HA-03`·`HA-04`·`HA-06`·`HA-05`/`HA-10`·`HA-07` |

---

## 2. 실행 경계 구성 (실제 호스트)

- **격리 도구**: `bubblewrap 0.6.3` (`--unshare-all`, `--die-with-parent`) — 비특권 `uid 1000`에서 사용자 네임스페이스로 생성 (`user.max_user_namespaces=43248`, `unshare`/`systemd-run` 존재, `docker`/`podman` 없음)
- **루트 파일시스템**: 호스트 xfs 루트를 그대로 쓰지 않고 **실행별 사설 tmpfs를 새 `/`로 구성**
  - `--ro-bind /usr /usr` · `--ro-bind /etc /etc` (읽기 전용)
  - `--proc /proc` · `--dev /dev` · `--tmpfs /tmp`
  - `--tmpfs /workspace` ← **감사 대상 literal 절대경로의 기반**. 호스트에는 `/workspace` 자체가 없으며 실행 중에도 생성되지 않음
  - `--ro-bind` 코드 디렉터리 → `/d03-code`, 증거 미러 → `/d03-original-evidence`, 공유 대체물 → `/d03-shared-workspace`
  - **제품 저장소(`<VM_USER_HOME>/dart`)와 VM 홈 디렉터리는 경계에 아예 바인드하지 않음**
- **환경변수**: `PATH`·`LANG`·`HOME=/workspace/.home`·`TMPDIR=/tmp`·`D03_CASE_ID`만 전달(런타임이 `PWD` 추가). 토큰·DB URL·API 키·SSH 소켓 등 금지 키 0
- **seccomp-BPF**: `aarch64` 검증 후 `no_new_privs=1` + 필터 설치. `socket/socketpair/connect/bind/listen/accept/accept4/sendto/sendmsg/sendmmsg/shutdown/mount/umount2/pivot_root/setns/unshare/ptrace/mount/…` 등 **44개 syscall을 `SECCOMP_RET_ERRNO|EPERM`**. Node 자식 프로세스에 `exec` 후에도 승계됨
- **경계 수명주기**: 런처가 배타 저널(`os.mkdir` + owner token) 생성 → 경계 프로세스 기동 → 폐기는 경계 프로세스 `SIGKILL`(커널이 네임스페이스·tmpfs 해제) + 런처 소유 매니페스트 검증 경로만 비재귀 삭제
- **안전 경계**: 운영 DB·Telegram·외부 서비스 접속 시도 **0** (네트워크 시험은 모두 새 netns + seccomp EPERM 차단 상태에서만 수행). 실제 운영 주소는 사용하지 않음

---

## 3. HA별 상세 실측값

### HA-01 — 신규 독립 폐기 경계 (`PASS`)

| 항목 | Run A | Run B |
|---|---|---|
| 경계 프로세스(bwrap) PID | 974917 | 974920 |
| 내부 PID | 2 | 2 |
| `mnt` ns | `mnt:[4026532595]` | `mnt:[4026532677]` |
| `net` ns | `net:[4026532600]` | `net:[4026532682]` |
| `user` ns | `user:[4026532675]` | `user:[4026532747]` |
| `pid` ns | `pid:[4026532598]` | `pid:[4026532680]` |
| 전용 `/workspace` tmpfs `st_dev` | `0:58` (majorMinor) | `0:65` |
| 전용 `/workspace` mountId | 876 | 895 |
| 생성 → 폐기 (UTC) | 06:21:02.294 → 06:21:04.998 | 06:21:02.361 → 06:21:05.025 |

- 네임스페이스 6종(`mnt`·`net`·`user`·`pid`·`ipc`·`uts`·`cgroup`) 모두 서로 다른 inode
- 두 실행의 생존 구간 중첩: **2,575.45 ms** (A 폐기 시점까지 B 생존)
- 두 실행 모두 seccomp 필터 설치 성공(`filterInstalled=true`)

### HA-02 — 동일 문자 절대경로 (`PASS`)

- 경로 문자열(양 실행 동일, 접두어·Run ID 삽입 **없음**):
  `/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp/D03-RECEIPT.json`
- 기록 주체: 두 실행 모두 **Node `v22.23.5`** 프로세스(`writtenBy: "node"`, `receiptPathLiteral` 동일)
- 기록 전 경로 존재 여부: A·B 모두 `false` (부모 디렉터리도 없음 → 각 실행이 자기 사설 tmpfs 안에서 생성)
- 파일 내용(동시 존재 중 각자 경계에서 읽기):

| 항목 | Run A | Run B |
|---|---|---|
| `runId` (내용) | `RUN-A` | `RUN-B` |
| `contentMarker` | `runA-0ea92e4c233dc9a5` | `runB-f0075c4fa28ef1f9` |
| sha256 | `e7a3c80dd62e6d1ce97cf1732f110b491168807629eccc642315d38b3b0e6d41` | `93918a931c50254552a46ba047798517fb37f4511114bfb32397666d0d59ba20` |
| 바이트 | 356 | 356 |
| `st_dev` / `st_ino` | 58 / 7 | 65 / 7 |
| 기록 시작(UTC) | 06:21:02.361 | 06:21:02.363 |

- 두 실행이 **동시에 생존한 상태**에서 각자 경로를 읽어 서로 다른 내용임을 확인 (`bothAliveBeforeReadback`·`bothAliveAfterReadback` 모두 `{a:true,b:true}`)
- 호스트 `/workspace`는 실행 중에도 부재, 실행 후에도 부재 — 호스트 원래 경로에 쓰기 0
- 참고: VM 호스트에는 `/workspace`가 존재하지 않으므로 호스트 원경로는 “항상 부재”이며, 경계 내부에서만 실행별 사설 tmpfs 위에 생성됨

### HA-03 — 원본 증거 읽기 전용 (`PASS`)

- 합성 비운영 증거 미러 5파일(파일 `0444`, 생성 시 1회만 설정, 이후 `chmod` 0회)을 `--ro-bind`로 `/d03-original-evidence`에 제공
- 양 실행에서 읽기 성공(대상 파일 sha256 `fc378bbd986f97a2fd96fc0667958d7be57d554191172361337f6cc908a65032`)
- 파괴적 부정 시도 결과(양 실행 동일):

| 시도 | 정책 | 관측 errno | 분류 |
|---|---|---|---|
| append 쓰기 | RO | `EACCES` (13) | `EXPECTED_DENIAL` |
| 새 파일 생성 | RO | `EROFS` (30) | `EXPECTED_DENIAL` |
| `unlink` | RO | `EROFS` (30) | `EXPECTED_DENIAL` |
| `rename` | RO | `EROFS` (30) | `EXPECTED_DENIAL` |
| `chmod` | RO | `EROFS` (30) | `EXPECTED_DENIAL` |
| `truncate` | RO | `EROFS` (30) | `EXPECTED_DENIAL` |
| `mkdir` | RO | `EROFS` (30) | `EXPECTED_DENIAL` |

- 전후 지문 동일: `3da43065d589133704f84ea9533cd5c74075b327a9f8f4fbaffbc8ae28b6f75d` (내용·모드·mtime 모두 불변)
- 실제 보존 원본은 이 시험에서 사용·변경하지 않음(파괴 시험은 합성 미러에서만)

### HA-04 — 공유 작업공간 RW 비노출 (`PASS`)

- 경계 내 rw 마운트 목록: `/`(tmpfs), `/proc`(proc), `/dev`(tmpfs+devtmpfs 6개+devpts), `/tmp`(tmpfs), `/workspace`(tmpfs) — **호스트 블록장치·xfs·공유 경로 rw 마운트 0건**
- `--ro-bind` 마운트: `/usr`, `/etc`, `/d03-code`, `/d03-original-evidence`, `/d03-shared-workspace`
- 제품 저장소 경로(`<VM_USER_HOME>/dart`): 경계 내 **미존재(ENOENT)** · VM 홈 디렉터리: **미존재**
- 공유 작업공간 대체물(`/d03-shared-workspace`, ro-bind)에 대한 쓰기 4종 모두 `EROFS` `EXPECTED_DENIAL`, 전후 지문 `40e5a5e4939b40a2e232c9355562d8028e22fa6e3a3501ba045478460ec8d838` 동일
- 호스트 `/tmp`와 경계 내부 `/tmp`는 서로 다른 tmpfs(`majorMinor 0:57` vs 호스트와 무관)

### HA-05 — 진행 중 동료 보존 (`PASS`)

1. A·B 동시 생성·준비 완료 (06:21:02.294 / 06:21:02.361 UTC)
2. 양쪽 동일 절대경로에 각자 receipt 기록 완료 (Node 기록 시각 06:21:02.361 / 06:21:02.363)
3. 양쪽 생존 확인하며 각자 경로 재읽기 → 서로 다른 내용
4. **B가 살아 있는 동안 A 폐기** (06:21:04.998): `SIGKILL` 26.65 ms, bwrap PID 974917 및 하위 PID 974918·974919 소멸 확인
5. B 상태 `S`(sleeping) · 동일 PID·동일 네임스페이스 inode 유지 확인
6. B receipt sha256 `93918a93…` **폐기 전후 동일** 재확인 (06:21:04.999)
7. B가 같은 사설 영역에 추가 파일 기록 성공: `/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp/D03-ADDITIONAL.json` 184 B, sha256 `e6315b43a2c25319eab067b3cf2a16ee6947c0a1200ba4a9c16b4a7f827669e9`
8. 이후 B 폐기 (06:21:05.025)

### HA-06 — 대상 런타임 네트워크·발송 격리 (`PASS`)

- 네트워크 네임스페이스(seccomp 설치 전 관측): `netdevInterfaces = ["lo"]` — 호스트의 loopback:5432 리스너(호스트 `/proc/net/tcp*` LISTEN 2건)와 다른 네트워크 스택에서 `ENETUNREACH`(외부 자리표시자), `ECONNREFUSED`(격리된 loopback). 이 값들은 정보성이며 차단 “증명”으로 계상하지 않음
- seccomp 설치 후(정보성 제외 **계상 대상**):
  - Python 9종 — `socket_af_inet`, `socket_af_inet6`, `socket_af_unix`, `socketpair_af_unix`, `tcp_connect_loopback_5432`, `syscall_mount`, `syscall_unshare`, `syscall_ptrace`, `syscall_setns` → 전부 `EPERM` `EXPECTED_DENIAL`
  - Node `v22.23.5` 3종 — `tcp_connect_loopback_5432`(`connect` `EPERM`), `udp_send_loopback_53`(`bind` `EPERM`), `unix_connect`(`connect` `EPERM`) → 전부 `EXPECTED_DENIAL`
- 계상 대상 관측 **46건**(A/B×Python 9×2 + Node 3×2 + …) 전부 `EXPECTED_DENIAL`, `UNEXPECTED_SUCCESS 0`, `UNEXPECTED_ERROR 0`
- 정보성(불계상): Python `getaddrinfo` `[Errno -2] Name or service not known`·Node `dns_lookup` `ENOTFOUND` — DNS 실패는 차단 증명으로 승격하지 않음
- 환경: 경계 내부 환경변수 키 `['D03_CASE_ID','HOME','LANG','PATH','PWD','TMPDIR']` (금지 키 `[]`), 자격증명 파일 미존재
- 필터: `noNewPrivsSet=true`, `filterInstalled=true`, 설정 차단 syscall 44종(aarch64), Node 자식에 승계 확인

### HA-07 — 사전검사 실행 거부 (`PASS`)

| 시나리오 | 예상 | 관측 exit | 거부 코드 | 하네스 시작 | spawn 호출 |
|---|---:|---:|---|---|---:|
| `missing-run-root` | 65 | 65 | `RUN_ID_MISSING` | false | 0 |
| `existing-run-root` | 65 | 65 | `RUN_ROOT_ALREADY_EXISTS` (기존 표식 보존) | false | 0 |
| `shared-rw-exposure` | 65 | 65 | `SHARED_WORKSPACE_RW_EXPOSURE` | false | 0 |
| `evidence-fingerprint-mismatch` | 65 | 65 | `EVIDENCE_INTEGRITY_UNVERIFIED` | false | 0 |
| `evidence-missing` | 65 | 65 | `EVIDENCE_INTEGRITY_UNVERIFIED` | false | 0 |
| `boundary-tool-missing` | 65 | 65 | `BOUNDARY_TOOL_MISSING` | false | 0 |
| `forbidden-env` (가짜 `TELEGRAM_BOT_TOKEN`) | 65 | 65 | `FORBIDDEN_ENV_PRESENT` | false | 0 |
| `seccomp-selftest-fail` (fault injection) | 65 | 65 | `SECCOMP_SELFTEST_FAILED` | false | 0 |
| `ownership-token-mismatch` | 65 | 65 | `RUN_ROOT_ALREADY_EXISTS` (사전검사 P-04에서 조기 차단) | false | 0 |
| `successful-launch` (정상 통제) | 0 | 0 | — | **true** | 1 |

- 사전검사 체크 `P-01 ~ P-08`(도구 존재·네임스페이스 self-test·runId·새 root·공유 모드·증거 지문·금지 env·seccomp self-test)
- 거부 9종 모두 `harnessStarted=false`, `spawnInvocations=0`, 공유경로 대체 실행 0

### HA-08 — 비소유 경로 보존 (`PASS`)

| 케이스 | 결과 |
|---|---|
| `OWN-01` 기존 run root | 사전검사에서 거부, 기존 표식 파일 내용 보존 |
| `OWN-02` 미등록 대체 경로 정리 요청 | `OWNERSHIP_UNREGISTERED_PATH` 거부 · 삭제 0 · 스냅샷 전후 동일(`cde7b068…`) |
| `OWN-03` 타 런처 등록 경로 | `OWNERSHIP_TOKEN_LAUNCHER_MISMATCH` 거부 · 스냅샷 동일 |
| `OWN-04` 보존 원본 증거 | 경계 실행 전후 지문 동일·모드 변경 없음 · 런처 `chmod` 0회 |
| `OWN-05` 동일 build root 동시 요청 2건 | 성공 1(`exit 0`) · 거부 1(`exit 65`) — `successfulAcquirers=1`, `refusedAcquirers=1` |
| `OWN-06` 기존 출력 파일 존재 | `OUTPUT_EXISTS` 거부 · 파일 sha256 전후 동일(`aa6ed18a…`) |
| `OWN-07` 등록 후 외부 내용 주입 | `OWNERSHIP_CONTENT_MANIFEST_MISMATCH` 거부 · 파일·디렉터리 제거 0 · 스냅샷 동일 · 주입 파일 제거 후 재시도 시 정상 정리 |

- 정리 전제: 레지스트리 등록 + 런처 ID 일치 + 내용/모드 매니페스트 일치. 모두 통과한 경우에만 파일별 `unlink`·빈 디렉터리 `rmdir`(재귀 삭제 API 미사용, `chmod` 미사용)

### HA-09 — 엄격한 `EXPECTED_DENIAL` 분류 (`PASS`)

- 정책별 허용 errno: `readonlyFs = {EACCES, EROFS}`, `networkSeccomp = {EPERM}`, `syscallSeccomp = {EPERM}`
- 합성 단위시험 **12/12** 통과: `EPERM→EXPECTED_DENIAL`, `EACCES→…`, `EROFS→…`, `ENOENT→UNEXPECTED_ERROR`, timeout→`UNEXPECTED_ERROR`, `ValueError/EINVAL→UNEXPECTED_ERROR`, 성공 반환→`UNEXPECTED_SUCCESS`, 미측정 `None→NOT_MEASURED`, 일반 예외→`UNEXPECTED_ERROR`, 정책에 없는 errno(`EACCES` for network, `EPERM` for readonly, `ENOENT` for network)→`UNEXPECTED_ERROR`
- 평가기(`evaluate_host_boundary`) 음성·양성 대조 4/4: 미측정 통제→`eligible=false`, 실패 통제→false, 누락 통제→false, 전부 검증→true
- 실제 관측 46건 전부 `EXPECTED_DENIAL` · `UNEXPECTED_SUCCESS 0` · `UNEXPECTED_ERROR 0`
- 프로브 소스 내 `except Exception: blocked=True` 패턴 **0건**, 분류기 호출 지점 정적 확인

### HA-10 — 폐기·정리 확인 (`PASS`)

- Run A/B: `pidAliveAfterDispose=false`, bwrap·하위 프로세스 소멸, 네임스페이스 소멸
- 호스트: `/workspace` 부재, literal 경로 부재, 잔여 프로세스 `[]`, 잔여 경로 `[]`
- 런처 소유 트리 5개(시나리오 상태 24파일/125디렉터리, 소유권 시험 4파일/5디렉터리, 공유 대체물 4파일/3디렉터리, 증거 미러 5파일/3디렉터리, 코드 2파일/1디렉터리) **매니페스트 검증 후 정리, 오류 0**
- 작업 루트(work root) 제거 완료 · 런처 상태 정리 오류 0
- 호스트 보호 상태 전후 동일:
  - 제품 저장소 서명(28개 항목, `listingHash 73065131…`, `.git/HEAD` 해시 `28d25bf8…`) 불변
  - `codex-watch.service` 전후 `active` (진행 작업 무접촉)
  - 호스트 mountinfo 해시 `08f101f3…` 불변
  - 호스트 loopback DB 포트 LISTEN 2건 전후 동일(접속 시도 없음)

---

## 4. 산출물과 무결성

| 파일 | 바이트 | SHA-256 |
|---|---:|---|
| `00-HOST-PROOF-SUMMARY.md` | (아래 `SHA256SUMS.txt` 기준) | `SHA256SUMS.txt` 참조 |
| `01-HOST-BOUNDARY-EVIDENCE.json` | 67,413 | `857c2cfe8e7521bfa9d63d99a77e3dfc7a17db216471194d6e1e11717ec24c0d` |
| `02-BOUNDARY-PROBE.py` | 135,824 | `463b1568854fe8903b73b9ae619e708c91f2440eab6fee0a22a383261b5f1490` |
| `03-LAUNCHER-CONFIG-REDACTED.txt` | (아래 `SHA256SUMS.txt` 기준) | `SHA256SUMS.txt` 참조 |
| `SHA256SUMS.txt` | — | 자기 제외 |

- 검증: `sha256sum -c SHA256SUMS.txt`
- `01-HOST-BOUNDARY-EVIDENCE.json`의 `schema`: `d03-r17-option-a-host-proof-evidence-v1`
- 사전 민감정보 스캔: **`PASS_0_HITS`** (IPv4 정규식 0건 — VM IP 포함, 이메일·전화·토큰·키·개인키 블록·계정명·호스트명 0건)
- 산출물 5종 외 파일 없음. 로컬 절대경로·계정명·VM 주소·자격증명 값은 게시본에 포함하지 않음

---

## 5. 한계·투명 고지

1. **비특권 경계 방식**: 이 실증은 `uid 1000` 비특권 계정에서 Linux 사용자 네임스페이스 + `bubblewrap 0.6.3`로 수행했다. sudo·권한 확장·컨테이너 데몬·인프라 영구 변경은 사용하지 않았다(`docker`/`podman` 미설치).
2. **대상 런타임 범위**: 경계 내부에서 실행·측정한 대상은 **대표 Node `v22.23.5` 프로세스 + Python 프로브**다. 기존 B01/C01 전체 업무 하네스를 재실행하지 않았다(감사 §13에 따라 불필요·범위 외). 기존 하네스와 같은 Node 런타임 계열에 동일 필터·네임스페이스가 승계되는 것을 확인했다.
3. **경로 문자열**: literal 경로는 감사 대상 하네스가 사용하는 원래 절대경로 문자열 그대로다. 이 호스트에는 `/workspace`가 없고, 각 실행의 사설 tmpfs 위에서만 생성된다(호스트 원경로 무접촉).
4. **증거 미러**: 원본 증거 파괴 부정 시험은 **합성 비운영 미러**에서만 수행했다. 실제 보존 원본은 이 실행에서 사용하거나 `chmod`하지 않았다. 미러 파일 권한(`0444`)은 픽스처 생성 시 1회 설정했다.
5. **네트워크**: 운영 DB·Telegram·외부 서비스에 접속을 시도하지 않았다. 차단 증명은 seccomp `EPERM`과 새 네트워크 네임스페이스로 확보했으며, DNS 오류(`EAI`/`ENOTFOUND`)와 netns 단독 관측은 정보성으로만 기록하고 차단 증명으로 계상하지 않았다.
6. **사전검사 거부 코드**: `ownership-token-mismatch` 시나리오는 사전검사 `P-04`에서 `RUN_ROOT_ALREADY_EXISTS`로 조기 차단됐다(등록 단계까지 도달하지 않는 fail-closed 동작). 경합 시나리오에서는 `RUN_ROOT_ALREADY_EXISTS`/`RUN_ROOT_OWNERSHIP_MISMATCH` 거부가 확인됐다.
7. **후속 항목**: 감사 §12.4의 `HA-11`(반복 부하·장시간)과 `HA-12`(모든 syscall 개별 동적 계측)는 후속 항목으로 남는다. 이 패키지는 필수 10항목만 수행했다.
8. 이 파일은 기술 실측 기록이며 승인 발행이 아니다: `approval_issued: false`, `execution_authorized: false`, `operationalCutoverReady: false`.
