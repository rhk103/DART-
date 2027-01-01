# READY-08 — 실제 환경 자원·관측 가능 범위 확인

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01` (READY-08)
- 측정 주체: Pickle 작업 컨테이너(2026-12-29 KST). **아래 실측값은 이 컨테이너 한정**이며, 실제 실행자 호스트의 값은 PRE_EXEC에서 실행자가 같은 항목을 다시 측정해야 한다(같은 `readonly_precheck.py` 프로브 사용).
- 상태: **실측 완료. 관측 가능 항목과 미관측(null) 항목 분리 표기.**
- D-03 완전 분리. 제품 663건 미실행.

## 1. 이 컨테이너 실측(요약 — 전문은 `ready-08-environment-facts.json`)

| 항목 | 실측값 |
|---|---|
| 커널·OS | Linux 6.12.123-guest-1.2 x86_64, glibc 2.41 |
| Python | 3.12.16 (`/usr/local/bin/python3.12`) |
| 계정·권한 | `uid=1000 gid=1000`, `CapPrm=0`, `CapEff=0`, `NoNewPrivs=1`, `Seccomp=2`(filters 1) |
| CPU | 4 (Cpus_allowed 0-3), 부하 평균 1.04 / 1.02 / 1.34 |
| 메모리 | MemTotal 4,023,792 kB(≈3.84 GiB), MemAvailable 2,574,200 kB, Swap 0 |
| ulimit | NOFILE 1024/4096, NPROC 512/512, **RLIMIT_CPU 300s/300s**, RLIMIT_FSIZE 512 MiB, CORE 0, AS 무제한 |
| 디스크 | `/workspace` ext4 272.7 GB(여유 240.7 GB, free inode 7.7M), `/tmp` tmpfs 128 MiB |
| cgroup | **`/sys/fs/cgroup` 없음** (cgroup 회계·한도 파일 미제공) |
| 네임스페이스 | `max_user_namespaces=0`, `unshare -m`/`-Ur -m` EPERM, `setpriv --reuid` EPERM, `/dev/fuse` 없음 |
| 도구 | `unshare`·`nsenter`·`setpriv`·`timeout`·`prlimit`·`flock` 존재; `bwrap`·`proot`·`fuse-overlayfs`·`strace`·`systemd-run`·`sqlite3` CLI 없음 (Python `sqlite3` 모듈은 실행 계층이 사용) |
| 마운트 | `/workspace`는 ext4 `rw,noatime`; `memory/` 하위 일부 `ro` tmpfs |

## 2. 관측 가능 vs 미관측(null) — 투명 표기

| 측정 항목 | 이 환경에서 관측 가능? | 수단·비고 |
|---|---|---|
| 파일 SHA-256·바이트·목록 | **가능** | Python hashlib (361+26 전수 실측 완료) |
| 파일 퍼미션·모드·inode·mtime | 가능 | `os.lstat` |
| 프로세스 wall-clock | 가능 | `time.monotonic` |
| 프로세스 CPU time | 가능 | `resource.getrusage(RUSAGE_CHILDREN/SELF)`·`os.wait4` |
| 프로세스 peak RSS | 가능(자식별) | `ru_maxrss` (KB 단위, Linux) |
| 프로세스 I/O | 가능(자식별) | `os.wait4` rusage `ru_inblock/ru_oublock`(블록 근사) · `/proc/<pid>/io` |
| 임시 파일 수·용량 피크 | 가능(샘플링) | 5ms 주기 샘플러(계층 기존 관측과 동일) — 연속 관측 아님 |
| 허용 경로 쓰기(앱 래퍼) | 가능 | 인앱 래퍼 카운터 / E2E 감사 훅 |
| OS 전체 파일시스템 쓰기 전수 감사 | **불가(null)** | OS 감사·`strace`·fanotify 미제공 |
| 실제 청구·과금(REAL-BILLING) | **불가(null)** | 오프라인·과금 피드 없음 (정책 한도 0과 구분) |
| cgroup 메모리·CPU·pids 한도·사용량 | **불가(null)** | `/sys/fs/cgroup` 없음 |
| OS 수준 read-only 마운트 강제 | **불가(null/UNSUPPORTED_MEASURED)** | userns·CAP_SYS_ADMIN 없음 → READY-03 L3 불가 |
| 호스트 파일시스템 스냅샷(LVM/Btrfs/ZFS) | **불가(null)** | 파일 단위 복사+이중 해시로 대체(READY-02 §3) |
| 메모리 코드-디스크 소스 동일성 관측 | **부분**(가능하나 미실시) | `/proc/<pid>/smaps_rollup`·`/proc/<pid>/maps` 존재(파일 존재 확인). 실제 관측은 CONTROLLED RUN |
| 시점 일관성 동시 작성자 | **부분** | `/proc/*/fd` 열거로 작성자 확인 가능. 커널 스냅샷 아님 → FCB-OBS-01 절차(조용한 상태+이중 읽기)로 대체 |
| 실행 전후 361+26 무변경 | **가능** | 기준선 스냅샷 대조(이미 실시) |

## 3. 파일 수·용량·시간 예상치 (근거 있는 값만, 나머지는 null)

| 후보 | 결과 파일 수(예상) | 결과 용량(제출 결과 기준) | 임시 최대(제출 관측) | 실행 시간(제출 관측) |
|---|---:|---:|---|---|
| runtime_v0284 (296) | stdout 캡처 1 | 266,672 B | **null**(test-run temp 미관측; 빌드 작업 공간 기록 14파일/1,046,046B는 테스트 최대 아님) | **null**(미기록) |
| exec_adapter_v011 (128) | 1 | 47,326 B | 7파일 / 103,525 B | **null**(미기록) |
| durable_mailbox_v013 (130) | 2 (results+trace) | 120,061 + 85,776 B | 10파일 / 18,227 B | 18,879 ms (제출 기록) |
| e2e_integration_v012 (109) | 5 (4산출+manifest) | 173,967 + 2,446,912 + 62,303 + 33,350 B + manifest | 14파일 / 82,209 B | 115,463 ms (제출 기록) |
| **합계(예상)** | **9 + 증거 스냅샷** | **≈3.3 MB (결과) + ≈0.2 MB (스냅샷·증거)** | 후보별 상한 유지 | 관측 2후보 합 134.3 s; 4후보 총계는 추정 불가(null) |

- 상한 정책(기존 계약): `synthetic_seconds 300`, `job_seconds 600`, `temp_files_limit 30`, `temp_bytes_limit 50,000,000`, `cpu_millicores 1000`, `memory_bytes 512 MiB`, `automatic_retries 0`, `additional_charge_microusd 0`.
- 주의: 이 컨테이너 `RLIMIT_CPU=300s`(soft/hard)는 프로세스당 CPU 시간 상한이다. 제출 e2e 관측 115.5s(wall)는 여유가 있으나, 실행자 호스트의 ulimit을 PRE_EXEC에 실측해 300초 한도가 wall/CPU 어느 쪽에 걸리는지 기록해야 한다(TR-GATE-03).
- `/tmp`는 128 MiB tmpfs이고 쓸 수 없음 — 모든 임시는 `/workspace/.tmp/iaas_real_exec_02/` 하위 사용.
- 관측 환경 잡음: 부하 평균 1.04~1.34로 4 CPU 중 일부 사용 중 — 시간 측정은 호스트 부하 영향을 받으므로 성능 판정엔 부적합(한도 준수 판정만).

## 4. 실행자 호스트 PRE_EXEC 재측정 항목 (`readonly_precheck.py` 프로브)

실행자는 PRE_EXEC에서 같은 스크립트를 실행자 호스트에서 돌려 아래를 실측·기록한다:
`uid/gid`, `CapEff/NoNewPrivs/Seccomp`, `max_user_namespaces`, `/dev/fuse`, `unshare -m`·`-Ur -m`, `setpriv --reuid`, `max_user_namespaces`, `/sys/fs/cgroup` 존재, `tools`, ulimit(`RLIMIT_CPU/FSIZE/NPROC/NOFILE`), CPU/메모리/디스크, `chmod` 장벽 실측, audit hook 실측.
→ 실행자 호스트에서 L3(read-only bind-mount)가 가능한지 여부가 이 측정으로 판정된다.
