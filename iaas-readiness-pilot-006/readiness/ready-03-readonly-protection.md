# READY-03 — 동결 원본 361파일 읽기 전용 보호 준비 (`ELR1-F07-G1`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01` (READY-03)
- 대상: 보존 후보 **361파일**(310 동결 기준선 + 51 CB-FINAL) 및 보호 범위 추가 후보 **이전 의존성 26파일**(READY-07)
- 상태: **보호 계층 설계 + 비파괴 사전점검 스크립트 완료. 현재 컨테이너에서 OS 수준 read-only bind-mount 강제는 불가(실측).**
- 비파괴 원칙: 이 단계에서 동결 원본은 열어 읽기만 했다. chmod·삭제·이름변경·복사본 대체 0건. 기준선 구현은 READY-01 스냅샷이 그대로 남아 있다.

## 1. 강제 메커니즘 후보와 실측 가용성

| 층 | 방식 | 현재 컨테이너 실측 | 강도 | 채택 여부 |
|---|---|---|---|---|
| **L0** | 실행 전·중(후보별)·후 전수 SHA-256 재산출 대조(361+26) | 가능 (`readonly_precheck.py` 실행 OK) | 탐지(DETECTION) | **필수 채택** |
| **L1** | `chmod -R a-w` (실행 창 전 실행자, 원래 모드 기록→창 종료 후 원복) | 가능: 같은 uid 더미 파일 `chmod 444` 후 쓰기 시 EACCES 실측. 단, 소유자가 모드를 되돌릴 수 있어 **협조적 장벽**(적대적 강제 아님) | 사고 방지 장벽 | **실행 창 진입 시 승인 하 채택(권고)** |
| **L2** | 승인 래퍼/런처가 `sys.addaudithook`로 동결 경로 쓰기 `open` 거부(PEP 578) | 가능: 자식 프로세스 더미에서 `PermissionError('AUDIT_HOOK_WRITE_DENIED')` 실측 | 프로세스 내부 거부 | **E2E·Mailbox·Adapter 실행 래퍼에 채택(권고)** |
| **L3** | OS read-only bind-mount (`unshare -m` + `mount -o bind,remount,ro`) | **불가**: `unshare -m` EPERM, `unshare -Ur -m` EPERM, `max_user_namespaces=0`, `CapEff=0`, `NoNewPrivs=1`, `Seccomp=2`, `/dev/fuse` 없음, bwrap/proot/fuse-overlayfs 미설치 | 커널 강제 | **실행자 호스트에서 PRE_EXEC 실측 후, 가능하면 채택. 불가 시 L0+L1+L2로 대체하고 그 사실을 PRE 증거에 기록** |
| (계층 기존) | 합성 실행 계층 `safe_write_bytes` allowlist + 자식 `RLIMIT_FSIZE=0` + 전후 스냅샷 | 기존 계층(v1.3.1)에 존재 — 합성 전용 | 앱 레벨 | 실제 실행에서는 참고 계층으로만 유지 |

### 핵심 판정
- `ELR1-F07-G1`의 "OS 수준 읽기 전용 강제 입증"은 **이 작업 공간(단일 uid=1000 컨테이너)에서는 커널 수준으로 성립시키는 수단이 없다.** 실측 근거는 `ready-03-readonly-precheck-result.json`의 `capability_probes`에 있다.
- 따라서 실제 실행 전 hk는 (a) 실행자 호스트가 커널 read-only 마운트를 할 수 있는 곳인지 확인하고(가능하면 L3 채택), (b) 불가능하면 **L0+L1+L2 조합(전수 해시 대조 + 원복 가능한 chmod a-w 장벽 + audit-hook 쓰기 거부 래퍼)**으로 `ELR1-F07-G1`을 확정할 것인지 결정해야 한다. 어느 쪽이든 **실측 증거를 PRE/IN/POST에 남긴다.**

## 2. 실행 창 절차 (`ELR1-F07-G1` 확정 절차 초안)

1. **PRE_EXEC (실행 전)**
   - `readonly_precheck.py --out <evidence>/readonly-precheck-pre.json` 실행 → 361+26 전수 SHA-256 재산출, 퍼미션 스캔, 가용성 프로브 기록.
   - 실행자 호스트에서 L3 가능 여부 실측(불가 시 `null`이 아니라 `UNSUPPORTED_MEASURED`로 기록).
   - L1 채택 시: 361+26의 **원래 모드(`st_mode`)를 스냅샷에 기록**한 뒤 `chmod a-w`(디렉터리는 `a-w`, 파일은 `a-w`) 적용. 적용 후 write 비트 0건 확인.
   - 기준선: `preserved-361-baseline.json`(aggregate `fddf421e…f92df2c3`, 361파일/19,449,397B) + `legacy-26-dependencies.json`(26파일/1,822,768B).
2. **IN_EXEC (실행 중)**
   - 각 후보 실행 직전·직후에 해시 샘플(최소 후보 경계 4회)과 `deliverables_write_events=0`(동결 폴더 쓰기 0) 확인.
   - E2E·Mailbox·Adapter 래퍼는 실행 중 동결 경로 쓰기 open을 audit hook으로 거부한다(L2). 동결 경로 쓰기가 한 번이라도 시도되면 실행 실패로 기록.
3. **POST_EXEC (실행 후)**
   - `readonly_precheck.py --out <evidence>/readonly-precheck-post.json` 재실행 → aggregate 동일·changed 0·missing 0·added 0 확인.
   - L1 원복: 기록한 원래 모드로 복원(내용 무변경). 복원 후 재해시로 동일 확인.
   - 판정: `history = [pre_aggregate, post_aggregate]` 일치 + `changed==[]` + (L2 여부) `wrap_write_deny_events` 기록 + (L3 가능 시) 마운트 옵션 `ro` 실측 기록 → `ELR1-F07-G1 CONFIRMED`(hk 서명).

## 3. 비파괴 사전점검 스크립트

- 파일: `readonly_precheck.py` (이 산출물 폴더)
- 실행: `python3 -I -B -S readonly_precheck.py --out <result.json>`
- 하는 일:
  - `preserved-361-baseline.json`의 361 경로·바이트·SHA-256 재산출 대조 + 감시 18개 디렉터리 내 기대 외 추가 파일 탐지.
  - `legacy-26-dependencies.json`의 26파일 동일 대조 + 4개 디렉터리 추가 파일 탐지.
  - 퍼미션 스캔(현재 쓰기 비트 보유 파일/디렉터리 수, 심볼릭 링크, world-writable, 모드 히스토그램) — **현재 상태를 기록만** 한다.
  - 가용성 프로브(비파괴): `unshare -m`/`unshare -Ur -m`, `setpriv --reuid=65534`, 도구 존재, `/dev/fuse`, `max_user_namespaces`, `/sys/fs/cgroup`, `CapEff`/`NoNewPrivs`/`Seccomp`, 더미 파일 chmod 444 쓰기 거부 실측, audit hook 쓰기 거부 실측.
  - 모든 쓰기는 `--probe-dir`(기본 `/workspace/.tmp/iaas_readiness_probe`, 점검 후 삭제)와 `--out` 결과 JSON으로 한정. 동결 원본 수정 경로 없음.
- 이번 실행 결과: `ready-03-readonly-precheck-result.json` (`verdict: BASELINE_INTACT`, `v361_ok: true`, `v26_ok: true`).

## 4. 미확정·hk 결정 사항

- 실행자 호스트의 L3(read-only bind-mount) 가용성 → **UNCONFIRMED**(실행자 지정 후 실측).
- L1(`chmod a-w`)과 L2(audit hook 래퍼)를 `ELR1-F07-G1` 확정 근거로 인정할지 → hk 결정.
- 실행 창 동안의 chmod 적용·원복 자체가 "원본 무수정"의 바이트 기준(내용 해시 불변)에는 위배되지 않되 메타데이터 변경임을 승인 레코드에 명시할지 → hk 결정 사항으로 기록한다.
