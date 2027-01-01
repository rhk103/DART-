# D-03 P2-R17 Option A 실행 격리 경계 선언·실측 — 외부 독립 검토 요청서 (`EXT-TF-02-R1` · `EXT-TF-02`)

- **case_id**: `D03-R17-OPTION-A-ISOLATION-001`
- **대상 감사 의견**: `v8.55-R17-C01-CLOSURE-REAUDIT` (`D03-R17-C01-CLOSURE-001` · `/workspace/downloads/d03-v855-c01-closure-reply-20270101.txt` · 2,515줄 / 114,491 B · sha256 `df050b220cc570c967b82737cc44f604c584ebfa30cf5d4df368225821898b89` · 기준 시각 2027-01-01 14:26:37 KST · 대상 커밋 `e1f9b67585cd742716b1637e4e705fe9a0e98be1` · 대상 패키지 `d03-r17-c01-semantic-path-closure-20270101`)
- **v8.55 확인 사실**: `EXT-R17-C01`·`EXT-TF-01` **핵심 종결 권고** · `c01_resubmission_required: false` · `full_http_reexecution_required: false` · `product_code_change_required: false` · 잔여 `EXT-TF-02-R1`(MAJOR, **공유 작업공간 실행 한정**) · 최우선 권고 **Option A `DISPOSABLE_PER_RUN_ISOLATION`** · 두 대안 동시 구현 요구 없음(`require_both_options: false`).
- **작성**: 2027-01-01 (Asia/Seoul)
- **상태**: **`approval_issued: false`** · **`operationalCutoverReady: false`** · **`execution_authorized: false`** — 이 문서는 **감사 의견 요청서**이며 어떤 승인서·합격 판정도 아니다. 기술 승인·제품 반영·운영 배포의 승인 권한은 사용자 `HK` 단독이다.
- **격리**: `d03_only: true` · `iaas_mixed: false` — `D-03` 전용, `IAAS` 무접촉.
- **제품 기준선(무수정)**: R17-G 후보 tree **`d98fa61f623b9381c7f5689dc76ec7eb84b0a403`** · 격리 커밋 `d563cd8ae6e8af06040020ccff9ed9da396bb09e` · 누적 패치 `48682700aeca4226e72cfc690c335f51786daf369c2dbeb34bdc1c680559d076` · `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` · tree `95eee996c889d0c798efe51148efaf2d13bf49b8` · status `?? BLOCKED.md`, `?? reports/` (전후 동일) · **제품 코드 diff 0.**
- **커밋 구분(혼동 방지)**:
  - 감사 대상 패키지 커밋 `e1f9b67585cd742716b1637e4e705fe9a0e98be1` — `d03-r17-c01-semantic-path-closure-20270101/` (v8.55 가 재감사한 패키지)
  - 직전 D-03 커밋 `0918745b36eddb5f1cdd4b93e74ffb3134cabcb3` — `d03-v853-contamination-idempotency-20270101/` (main 의 마지막 D-03 폴더)
  - 이번 게시 커밋의 git parent — 작성 시점 `origin/main` = `d3ffc6779005ca8e22253155fab0b4940aa2ee3d` (`iaas-dg3-probe-prep-r2-20270101/`); 최종 값은 게시 보고에 기재
- **게시 위치**: `rhk103/DART-` `main` · `d03-r17-option-a-isolation-boundary-20270101/` (커밋 고정 `raw` 링크는 게시 보고에 기재)

---

## 0. 자기완결 안내

이 패키지 하나로 v8.55 가 최우선 권고한 **Option A (`DISPOSABLE_PER_RUN_ISOLATION`)** 의 실행 격리 경계 선언과 실측 스모크 증거를 확인할 수 있습니다.

1. `SHA256SUMS.txt`(자기 제외) 검증: `cd d03-r17-option-a-isolation-boundary-20270101 && sha256sum -c SHA256SUMS.txt`
2. 제출 파일:
   - **`01-ISOLATED-EXECUTION-BOUNDARY.json`** — 본 요청의 핵심 산출물(v8.55 §19.2 선택 A 지정 파일명). 6개 수락 기준별 통제·검증 명령·실측 증거 필드·fail-closed 동작, 실측 스모크 결과(`measuredEvidence`), 능력 프로브(`sandboxCapabilityProbe`), 환경 한계 공개, 호스트 런처 계약, 증거 분류(EXT-CL-M03 정합).
   - **`smoke/option_a_boundary_smoke.py`** — 위 실측을 재현하는 단일 파이썬 스크립트(표준 라이브러리만 사용, coordinator + worker). 스크립트가 측정 대상 프로세스 자신에게 seccomp-BPF 필터를 적용한다.
   - **`evidence/option-a-boundary-smoke.json`** — 스모크 원본 결과(51,076 B · sha256 `eb198e23bde6c307a9d73deeca761bb34e9bdc0708f917668d81a65c6ad8fba6`) — `01` 의 `measuredEvidence` 와 동일 내용.
   - **`evidence/logs/option-a-boundary-smoke.log`** — 스모크 실행 로그.
   - **`evidence/sensitive-scan.json`** — 민감정보 사전 스캔 `PASS_0_HITS`.
   - **`sensitive_scan.py`** — 스캔 스크립트.
   - **`SHA256SUMS.txt`** — 자기 제외 전 파일 지문.

---

## 1. v8.55 잔여 조건과 Option A 선택

### 1.1 v8.55 가 남긴 것

| 항목 | v8.55 판단 |
|---|---|
| `EXT-R17-B01` · `EXT-R17-C01` · `EXT-R17-C02` · `EXT-TF-01` · `EXT-TF-M03` | 핵심 종결 권고 유지 / 종결 권고 (제품 금융 알고리즘 재작업 불필요) |
| `EXT-TF-02` | 조건부 승인 권고 — 검증 하네스는 실행별 독립 폐기 환경에서만 허용 |
| **`EXT-TF-02-R1` (MAJOR)** | 실행 루트의 비원자적 확보 · 고정 경로 정리 시 현재 소유권 재확인 부재 — **영향: 공유 환경 재실행 한정** |
| `EXT-TF-02-R1` 의 해결 | **권장안 A — 독립 폐기 환경으로 실행 경계 확정**(본 패키지) 또는 대안 B(가드 최소 수정, 미구현 — 둘 다 구현 요구 아님) |
| `EXT-CL-M01` · `EXT-CL-M02` · `EXT-CL-M03` (MINOR) | 후속 백로그. 단 증거 표현은 직접 측정·강제·선언을 구분(§7) |
| 신규 제품 코드 변경 · 대형 P2-R18 · FV-03 | 불필요 |

### 1.2 Option A 선택

- v8.55 §14.1 권장안 A: **B01 게시 스냅샷의 원래 절대 receipt 경로까지 실행별 독립 가상 파일시스템으로 제공**하고, 원본 증거는 읽기 전용, 공유 작업공간은 쓰기 불가/미연결, 운영 DB·외부 발송은 차단한 실행별 폐기 가능 환경에서만 검증 하네스를 실행한다.
- v8.55 §19.2 **선택 A** 권장 제출물: **`01-ISOLATED-EXECUTION-BOUNDARY.json`** (최소 포함 7항목: 실행별 전용 환경 신원 · 원본 증거 읽기 전용 여부 · 고정 receipt 경로의 실행별 분리 여부 · 동일 내부 경로의 실행 간 분리 확인 · 기존 작업 공간 전후 지문 · 운영 DB 및 외부 발송 접근 차단 근거 · 독립 환경 폐기 후 다른 실행 보존 여부).
- 이번 패키지는 **Option A 만** 제출합니다. `option_b_implemented: false`, `require_both_options: false`.
- 제품 코드·금융 판정 계약·receipt consumer 신원 검사·기존 B01 23개·C02 18개 시험의 목적은 **변경하지 않았습니다**.

---

## 2. Option A 수락 기준 6개 (v8.55 JSON 원문 그대로)와 실측 결과

| # | 수락 기준 (v8.55 원문) | 통제 요약 | 실측 결과 | 판정 |
|---:|---|---|---|---|
| 1 | `Independent per-run writable filesystem` | 실행마다 새 run root 를 `os.mkdir(...,0700)` 로 배타 생성(사전 존재·빈 디렉터리 거부). 이 샌드박스에서는 **서로 다른 두 tmpfs 마운트**(`/tmp`: mountId `96`, st_dev `45`, 128 MiB · `/dev/shm`: mountId `94`, st_dev `43`, 64 MiB)에 Run A·B root 를 각각 배타 생성. 호스트에서는 실행별 tmpfs/컨테이너 rootfs 계약. | `distinctMounts: true` · `distinctDevices: true` · `exclusiveFreshRootPerRun: true` · 사전 존재 root exit 65 · 동일 root 동시 획득 `[0, 65]` | **PASS** |
| 2 | `Read-only original evidence` | 원본 증거(이전 게시 패키지 `e1f9b675` 31파일 / 686,110 B)를 파일 `0444`·디렉터리 `0555` 로 스테이징(호스트: ro bind mount). 실행 프로세스는 seccomp 로 `chmod/chown` 계열 차단. 실행 전후 매니페스트 SHA-256 · `SHA256SUMS.txt` 30항목 재검증. | 매니페스트 전후 동일 `8760a515…eebbe39e` · `SHA256SUMS` **30/30 OK** · 쓰기/생성/삭제/rename 시도 **EACCES(13)**, chmod 시도 **EPERM(1)** (A·B 동일) | **PASS** |
| 3 | `Independent absolute receipt path` | 원래 절대 receipt 경로 `/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp` 를 각 실행의 사설 root 안 동일 내부 절대경로로 매핑: `hostPath = <runRoot>/fs + internalAbsolutePath`. 호스트에서는 run root 를 실행 root/namespace 로 바인드해 문자 그대로의 절대경로가 실행별로 해석되게 함. | 두 실행의 내부 경로 문자열 동일 · host 경로 상이 · st_dev·inode·내용 SHA 상이 · 상대 디렉터리에 서로의 receipt 부재 · 호스트 공유 고정 경로 전후 **부재** | **PASS** |
| 4 | `No shared workspace write exposure` | 호스트: 공유 작업공간(`/workspace`, `/workspace/dart`, 게시 패키지, 공유 lock)을 실행 네임스페이스에 RW 마운트하지 않음. 샌드박스: 공유 대표 대상(디렉터리 `0555`·canary `0444`)에 쓰기/생성/삭제/rename **EACCES**, chmod **EPERM** 실측 + 실제 공유 작업공간 전후 지문 동일 확인. | 제품 저장소 HEAD `2d06f523…` · tree `95eee996…` · status 2행 해시 전후 동일 · 공유 canary 동일 · `d03_iso_locks` `[]` 전후 동일 · 원래 receipt 경로 부재 전후 동일 | **PASS** |
| 5 | `Preservation of other concurrent execution evidence` | A·B 를 rendezvous 배리어로 동시 실행(둘 다 생존 확인 후 release) → write 구간 겹침 실측 → **실행 A root 전체 폐기** → 실행 B 증거 지문 보존 확인 → B 도 폐기 후 잔여물 0 및 공유·원본 증거 불변 확인. | `bothReady: true` · `aliveAtRendezvous: {a:true,b:true}` · **`overlapMs: 264.8`** · A 폐기 후 B 매니페스트 `947d3a16…` 동일(4파일) · B receipt SHA 동일 · 전 폐기 후 공유/원본 지문 불변 | **PASS** |
| 6 | `Enforced production DB and external delivery isolation` | 환경변수 허용목록만 전달(`PATH`, `LANG`, `HOME`, `TMPDIR`, `PYTHONDONTWRITEBYTECODE`, `D03_ISOLATED_RUN_ROOT`) — DB/발송/프록시 키 부재. 작업 전 **seccomp-BPF 37 syscall** 차단(EHERM 아님, EPERM): `socket`·`connect`·`bind`·`listen`·`sendto`·`sendmsg`·`socketpair` 등 네트워크 14종 + chmod/chown + mount/unshare/chroot/ptrace + io_uring/bpf/userfaultfd. 필터는 자식 상속. 호스트는 network namespace 를 1차 층으로 둠. | `socket(AF_INET/AF_INET6/AF_UNIX)` → **EPERM(1)** · `connect 127.0.0.1:5432` → **EPERM(1)** · `connect 1.1.1.1:443` → **EPERM(1)** · `getaddrinfo(api.telegram.org)` 실패(errno -3) · 금지 환경변수 `[]` (A·B 동일) | **PASS** |

- 6개 전부 **PASS** (`overallResult.overallPass: true`, `bothConcurrentRunsPass: true`, `allFailClosedPassed: true`, `allSixAcceptanceCriteriaPass: true`).
- 모든 기준의 통제·검증 명령·증거 필드·fail-closed 동작은 `01-ISOLATED-EXECUTION-BOUNDARY.json` 의 `acceptanceCriteria[AC-1..AC-6]` 에 항목별로 기재했습니다.

---

## 3. 실행 환경의 정직한 한계 (capability probe)

이 스모크는 uid `1000` · `CapEff 0000000000000000`(CAP_SYS_ADMIN 없음) 샌드박스에서 수행했습니다. `01` 의 `sandboxCapabilityProbe` 에 실측한 그대로 공개합니다.

| 능력 | 프로브 | 결과 | 이 스모크에서의 처리 |
|---|---|---|---|
| mount namespace | `unshare -m true` | **불가** — exit 1 `Operation not permitted` | 호스트 런처 계약으로 선언 |
| user+net namespace | `unshare -Urn true` | **불가** — exit 1 `Operation not permitted` | 동일 |
| network namespace | `unshare -n true` | **불가** — exit 1 `Operation not permitted` | seccomp-BPF 차단으로 실측 대체 |
| 새 tmpfs 마운트 | `mount -t tmpfs tmpfs <dir>` | **불가** — exit 32 `must be superuser to use mount` | 이미 분리된 두 tmpfs 마운트(`/tmp`·`/dev/shm`)를 실행별 backing 으로 실측 사용 |
| Landlock | syscall 444 (VERSION) | **불가** — errno 38 ENOSYS | 미사용 |
| **seccomp-BPF** | 필터 설치 후 `socket()` 시도 | **가능** — `SOCKET_BLOCKED errno=1 EPERM` | AC-2·AC-4·AC-6 커널 강제에 실측 사용 |
| 권한 비트 0444/0555 | RO 파일 append / dir create / unlink / rename | **가능** — EACCES(13) 거부 | AC-2·AC-4 실측 사용 |

**따라서 이 패키지가 주장하지 않는 것**:
- "문자 그대로 동일한 절대경로의 **커널 네임스페이스 바인드**가 이 샌드박스에서 실측됐다" — 주장하지 않습니다. 스모크는 동일 내부 절대경로의 실행별 사설 매핑 계약과 호스트 공유 경로 부재를 실측했고, 커널 바인드는 호스트 런처 계약(`hostLauncherContract` HL-2)으로 요구합니다.
- "공유 `/workspace` 가 실행 네임스페이스에서 **미마운트/ro 로 강제**됐다" — 주장하지 않습니다. 스모크는 권한 잠금 공유 stand-in 거부(EACCES)와 실제 공유 작업공간 전후 지문 동일을 실측했고, 미마운트/ro 강제는 호스트 런처 계약(HL-4)으로 요구합니다.
- "운영 DB 접속 0 · 외부 발송 0 이 독립 보안 실증됐다" — 주장하지 않습니다. 실행 중 시도한 `socket/connect/DNS` 의 실제 errno 를 기록했고, 고정 0값을 두지 않았습니다(EXT-CL-M03 정합).

**이 스모크가 실제로 실측한 것**:
1. 서로 다른 tmpfs 마운트 2곳의 실행별 배타 writable root 와 독립 backing(st_dev 45 vs 43, mountId 96 vs 94).
2. 동일 내부 절대경로의 실행별 사설 매핑과 호스트 공유 고정 경로 부재.
3. 커널 seccomp-BPF 의 네트워크 `socket/connect` EPERM 차단 · `chmod` EPERM 차단(37 syscall, 자식 상속).
4. `0444/0555` 권한 + seccomp 조합의 원본 증거·공유 stand-in 쓰기/삭제/rename EACCES 거부와 전후 매니페스트 불변.
5. 동시 실행 2건의 write 구간 겹침(`overlapMs 264.8`)과 실행 A 폐기 후 실행 B·공유 증거 지문 보존, 전 폐기 후 잔여물 0.
6. 배타적 run root 획득과 사전 존재 root(exit 65) · 동일 root 동시 획득(`[0, 65]`) 거부.

---

## 4. 동시 실행 보존 · 폐기 실측 상세

| 항목 | Run A | Run B |
|---|---|---|
| runId | `optionA-runA-993fd790` | `optionA-runB-993fd790` |
| runRoot | `/tmp/d03_optA_20270101144605_993fd790/optionA-runA-993fd790` | `/dev/shm/d03_optA_20270101144605_993fd790/optionA-runB-993fd790` |
| 파일시스템 | tmpfs · mountId `96` · st_dev `45` · 128 MiB | tmpfs · mountId `94` · st_dev `43` · 64 MiB |
| 실행 시간 | `14:46:05.561` → `14:46:05.829` | `14:46:05.564` → `14:46:05.833` |
| receipt (내부 절대경로) | `/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp/rb-178.fallback.json.optionA-runA-993fd790.receipt.json` | 동일 디렉터리 · `…optionA-runB-993fd790.receipt.json` |
| receipt SHA-256 | `eee16289…bebe1cbd` | `6f8a4c5e…17fd5a9b` |
| receipt st_ino | 17 | 15 |
| 종료 코드 | 0 | 0 |

- `bothReady: true`, `aliveAtRendezvous: {a: true, b: true}`, `overlapConfirmed: true`, **`overlapMs: 264.8`**.
- **폐기 보존**: `14:46:05.840` Run A root 삭제 → `runARootAbsentAfterDisposal: true` → Run B 매니페스트 전 `947d3a16…82042b` = 후 `947d3a16…82042b` (4파일) · Run B receipt SHA 동일 · 공유 선행 canary · 공유 stand-in canary · 원본 증거 매니페스트 · 원래 공유 receipt 경로 부재 모두 불변.
- `14:46:05.842` Run B 도 삭제 → `runBRootAbsentAfterDisposal: true`, `disposableRootsRemoved: true`, 전 폐기 후에도 원본 증거·공유 canary 지문 불변.

---

## 5. fail-closed 실측

| ID | 조건 | 기대 | 실측 |
|---|---|---|---|
| `FC-01_NO_RUN_ROOT` | `D03_ISOLATED_RUN_ROOT` 미제공 | exit 64 · `ISOLATION_REQUIRED` | **exit 64** · `ISOLATION_REQUIRED: D03_ISOLATED_RUN_ROOT is required (Option A per-run disposable root)` |
| `FC-02_PREEXISTING_RUN_ROOT` | 사전 존재 run root(빈 디렉터리 포함) | exit 65 · `RUN_ROOT_NOT_FRESH` · 기존 내용 무변경 | **exit 65** · sentinel SHA 동일 · 목록 동일(`pre-existing-evidence.txt`만) |
| `FC-03_SAME_RUN_ROOT_CONCURRENT_ACQUIRE` | 두 프로세스가 같은 run root 동시 획득 | 정확히 하나만 성공 | **`[65, 0]`** · 패자 `RUN_ROOT_NOT_FRESH` |
| `FC-04_CROSS_RUN_PATH_ABSENT` | 실행 산출물이 자기 root 내부에만 존재 · 원본·공유 증거 불변 | 위반 없음 | `aPathsUnderRoot/bPathsUnderRoot/evidenceUnchanged` 모두 true |

- 실행 내부에서 시도한 쓰기 거부: 원본 증거 `ro_write_append`/`ro_create_file`/`ro_unlink`/`ro_rename` = **EACCES(13)**, `ro_chmod` = **EPERM(1)**; 공유 stand-in 동일 5종 = **EACCES/EPERM**. (Run A·B 동일)
- 네트워크 차단: `socket_af_inet`·`socket_af_inet6`·`socket_af_unix` = **EPERM(1)**, `tcp_connect_127_0_0_1_5432` = **EPERM(1)**, `tcp_connect_1_1_1_1_443` = **EPERM(1)**, `dns_getaddrinfo_api_telegram_org` = 실패(errno -3).
- 호스트 런처 계약 종료 코드: `0` 정상 · `64` run root 미제공 · `65` 사전 존재/동일 root 경합 · `67` 격리 위반(읽기 전용·매핑·지문·seccomp·rendezvous) · `66` 은 Option A 에서 미사용(공유 고정경로 잠금 불필요, 기존 의미 보존용 예약).

---

## 6. 호스트 런처 계약 (Option A 실행 조건 요약)

전체는 `01-ISOLATED-EXECUTION-BOUNDARY.json` 의 `hostLauncherContract` (`HL-1`~`HL-7`)에 있습니다.

1. **HL-1** 실행마다 새 run root 배타 생성(`0700`), 전용 tmpfs/컨테이너 rootfs.
2. **HL-2** 실행 root/namespace 로 run root 를 제공해 `"/workspace/.tmp/d03_r17g/results/rb-r17b-post/rb-tmp"` 라는 원래 절대경로가 실행별 사설 경로로 해석되게 함 — 호스트 공유 고정 경로에는 절대 쓰지 않음.
3. **HL-3** 원본 증거 ro 마운트/RO 스테이징 + 전후 매니페스트 검증 + 실행 chmod 차단(seccomp).
4. **HL-4** 공유 작업공간 미마운트/ro — 쓰기 가능한 경로는 run root 뿐.
5. **HL-5** network namespace(인터페이스 없음) + seccomp-BPF(네트워크·chmod/chown·mount/unshare/chroot·io_uring 등) + 환경변수 허용목록.
6. **HL-6** 바깥 실행 관리자가 그 실행의 run root 만 수거·폐기, 다른 실행·공유·원본 증거는 정리 대상 아님(지문으로 보존 확인).
7. **HL-7** 위 어느 것이든 실패하면 fail-closed(64/65/67), 공유 경로 대체 실행 금지.

---

## 7. 증거 분류 (EXT-CL-M03 정합)

- **직접 측정(measured)**: §2·§4·§5 의 수치(errno, st_dev, mountId, overlapMs, 매니페스트 SHA, 지문 전후).
- **커널 강제(enforced, 이 샌드박스)**: seccomp-BPF 37 syscall EPERM(네트워크·chmod/chown·mount/unshare/chroot·ptrace·io_uring/bpf/userfaultfd) · `0444/0555` 권한 EACCES · 배타 `os.mkdir` EEXIST→exit 65.
- **호스트 런처 계약 선언(declared, 이 샌드박스 미가동)**: 새 tmpfs 마운트(exit 32) · mount namespace 바인드(EPERM) · network namespace(EPERM) · 원본 증거 ro bind mount · 공유 `/workspace` 미마운트/ro(대체: `0444/0555`+seccomp 실측).
- **미독립검증**: 외부 감사자의 스모크 독립 재실행 · 실제 Option A 호스트 런처 실행 · 운영 DB·텔레그램 시스템의 독립 무접촉 계측.
- `reuse_as_production_security_proof: false` — 이 스모크의 차단 결과는 운영 배포 안전성의 독립 보안 실증으로 전용하지 않습니다.

---

## 8. 검토 요청 관점

아래 관점에서 독립 검토 의견을 부탁드립니다.

> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동에 가장 빠른 최소 경로로 판정·권고해 주세요."

1. **선택 A 최소 포함 7항목**: `01-ISOLATED-EXECUTION-BOUNDARY.json` 의 `minimumRequestedContentMap_v855_s19_2_optionA` 가 v8.55 §19.2 선택 A 의 7개 최소 항목을 모두 실제 증거 필드로 연결하는지.
2. **6개 수락 기준**: `acceptanceCriteria[AC-1..AC-6]` 각각의 통제·검증 명령·실측 증거 필드·fail-closed 동작이 v8.55 원문 기준을 충족하는지(문구를 낮추거나 바꾸지 않았는지).
3. **실측 스모크의 충분성**: 동시 실행 보존(overlap 264.8 ms · Run A 폐기 후 Run B 지문 보존), 독립 tmpfs 2곳(서로 다른 마운트·st_dev), seccomp EPERM 네트워크 차단, RO EACCES·chmod EPERM, 공유 작업공간 전후 지문 동일이 Option A 증거로 충분한지.
4. **샌드박스 한계 공개와 호스트 런처 계약**: 커널 mount/network namespace 가 불가한 샌드박스에서 실측한 것과 호스트 런처 계약으로 선언한 것을 정확히 분리했는지, 이 분리가 정직하고 충분한지(또는 커널 네임스페이스 실행 증거가 추가로 필요한지).
5. **`EXT-TF-02-R1` · `EXT-TF-02` 잔여 조건**: 이 Option A 경계 증거로 `EXT-TF-02-R1` 의 "보호되지 않은 공유 환경에서의 추가 실행" 제한을 종결 권고할 수 있는지, 남은 조건이 있다면 무엇인지.
6. **경계**: `d03_only: true` · `iaas_mixed: false` · `/workspace/dart` 무변경 · 제품 코드 diff 0 · 운영 DB/텔레그램 무접촉 · 금융 판정 기준·기대값 완화 없음.

**보고서 형식 (요청)**: 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주시고, **맨 마지막에 기계 검증용 요약 JSON 블록 하나(`approval_issued: false`)** 를 붙여 주세요.

예시(마지막 블록):

```json
{
  "case_id": "D03-R17-OPTION-A-ISOLATION-001",
  "review_scope": ["EXT-TF-02-R1", "EXT-TF-02"],
  "option": "A",
  "approval_issued": false,
  "operationalCutoverReady": false,
  "opinion": "…",
  "findings": [],
  "infos": []
}
```

---

## 9. 회신 안내 — 의견 전용 (`approval_issued: false`)

- 회신은 **감사 의견(opinion)** 으로만 부탁드립니다. 승인·합격 판정은 요청하지 않았고 AI 는 승인 권한이 없습니다. 승인 권한은 `HK` 단독이며 제품 반영·운영 배포는 별도 승인 절차로 결정됩니다.
- 권장 회신 형식: 항목별 **ID**, **심각도**, **근거**(파일·줄·해시), **재현 방법**, **질문·권고**. 맨 마지막 요약 JSON 의 `approval_issued` 는 반드시 `false` 로 두어 주세요.
- 이 문서 또는 패키지의 어떤 필드도 승인을 뜻하지 않습니다.

---

## 10. 체크섬

- `SHA256SUMS.txt` 는 자기 자신을 제외한 패키지 전 파일을 나열하는 비순환 구성입니다.
- 검증: `cd d03-r17-option-a-isolation-boundary-20270101 && sha256sum -c SHA256SUMS.txt` → 전건 OK.
- 민감정보 사전 스캔: `evidence/sensitive-scan.json` — `verdict: PASS_0_HITS`.
- 재현 명령(참고):
  ```
  python3 smoke/option_a_boundary_smoke.py \
      --evidence-root <읽기 전용 원본 증거 미러> \
      --out <출력 경로>/option-a-boundary-smoke.json \
      --build-root <스크래치 디렉터리>
  ```
  (원본 증거 미러는 이전 게시 커밋 `e1f9b675` 의 `d03-r17-c01-semantic-path-closure-20270101/` 31파일을 그대로 복사한 뒤 스크립트가 `0444/0555` 로 스테이징합니다.)
