# 00 — IAAS 실제 독립 실행 준비 보고서 (`IAAS-INDEPENDENT-EXECUTION-READINESS-01`, READY-01~10)

| 구분 | 내용 |
|---|---|
| 승인 단위 | `IAAS-INDEPENDENT-EXECUTION-READINESS-01` |
| 기준 감사 | `IAAS-EL-R1-CB-FINAL-PILOT-005` (Round 5, `🟢 PASS — 실행 제어 계층 합성 개발 단계 기술 종결 권고`) · 커밋 `0df78421d324a030a3c20a1e894d6d75eac152b5` · 회신 원문 SHA-256 `30919120…c052d7` |
| 선행 초안 | `ex10-next-real-execution-approval-draft-trust-closure.json` (v1.3.1-cb-final-patch) |
| 산출 시각 | 2026-12-29 (KST) |
| 상태 | READY-01~10 전 항목 수행 완료(준비 단계). **실제 제품 663건 미실행(`NOT_RUN`)**, **`ELR1-F07-G1~G5` = 0/5 UNCONFIRMED 유지**, **`TR-GATE-01~05` = 0/5 UNCONFIRMED 유지**, **승인 미발급(`approval_issued=false`)** |
| 경계 | `D-03` 완전 분리(IAAS 전용). 361 보존 대상 바이트 무수정. `/workspace/dart` HEAD 무변경. 운영 DB·외부 수집·실발송·AI 호출·GitHub push 0건. 임시 작업 `/workspace/.tmp/iaas_readiness_01/` 완료 후 삭제 |

## 1. 한눈 요약 (READY-01~10)

| ID | 과제 | 상태 | 핵심 결과/근거 | 대응 게이트 |
|---|---|---|---|---|
| READY-01 | 합성 종결 기준선 361파일 보존 증명 | **완료·실측 검증** | 361파일/19,449,397B 전수 SHA-256 일치. aggregate `fddf421e…f92df2c3`. 310 동결(`d8d7673a…40d3`) 7그룹 핀 전부 일치 + CB-FINAL 51(`72618e57…762f1c`, 1,710,409B). 게시 사본 51/51 동일. 회신 원문 `30919120…c052d7` 일치 | G1 기반 |
| READY-02 | 실행자·권한·원장 소유 경계 설계 | **설계 완료 / hk 결정 대기** | 실행자 분리 원칙, 원장 영속 위치 후보 A(`/workspace/iaas-executor-ledger/`), FCB-OBS-01 시점 일관성·외부 작성자 통제 7단계 절차 | G2·TR-01/02/05 |
| READY-03 | 동결 원본 읽기 전용 보호 준비 | **준비 완료(이 컨테이너 L3 불가 실측)** | L0 해시 + L1 chmod 장벽 + L2 audit-hook 래퍼 가능; L3 OS read-only bind-mount는 **불가**(unshare EPERM·userns 0·CapEff 0). 비파괴 점검 스크립트 실행 `BASELINE_INTACT` | G1 |
| READY-04 | 전용 임시·출력·증거·원장 경로 확정 | **레이아웃 확정 / hk 경로 승인 대기** | `/workspace/.tmp/iaas_real_exec_02/`, `/workspace/downloads/iaas-real-exec-02/`, 원장 `/workspace/iaas-executor-ledger/`. 후보별 CLI/래퍼 치환표 확정 | G2 |
| READY-05 | E2E 상세 109개 ID 수집 계약 확보 | **계약·래퍼 초안·합성 검증 완료 / 제품 실행 0** | `--no-out` counts only 확인. 후보 A(namespace) 이 환경 불가 → 후보 B 승인 경로치환 래퍼 초안 작성. 109 기대 ID 핀 `046e48f5…aa289`. 합성 더미 픽스처로 기계장치 검증(`manifest_ok=true`) | G3 / EL-08A |
| READY-06 | readback 검증 절차 유지 확인 | **정적 추적 완료 / 실측 대기** | 4후보 readback 코드 경로 추적·보존 계약(우회 0) 명세. 래퍼 2차 재검증 확인 | G4 |
| READY-07 | 이전 의존성 26파일 보호 목록 확정 | **완료(핀 실측) / 범위 승인 대기** | 26파일/1,822,768B, dir 4종 핀 전부 일치, aggregate `e9591cc2…353319` | G5 / EL-08B |
| READY-08 | 환경 자원·관측 가능 범위 확인 | **실측 완료** | Linux 6.12·Py3.12.16·uid1000·CapEff0·4CPU·4GB·240.7GB free·`/tmp` 128MiB·cgroup 없음·RLIMIT_CPU 300s. 관측 가능/`null` 분리표 | TR-03 지원 |
| READY-09 | 실행 전·중·후 게이트 분리 | **완료(설계)** | EX-10 5게이트 + TR-GATE 5종을 `PRE_EXEC`/`IN_EXEC`/`POST_EXEC`로 분리, 순환 차단. 게이트 상태값은 전부 UNCONFIRMED 유지 | 전체 |
| READY-10 | 실제 663건 제한 실행 통합 승인 후보 초안 | **초안 완료 / 미발급** | `real-execution-approval-candidate.json` — `approval_issued=false`, `NOT_READY/BLOCKED`, `HK_SOLE_APPROVER`, 663건 4후보·경로·래퍼 핀·결정 요청 7건 | EXEC-02-R1 |

## 2. READY-01 — 보존 기준선 361파일 실측

- 산출: `preserved-361-baseline.json` (파일별 361행 + 그룹 집계 + 핀 대조 + 전후 비교 + 회신 원문 보존)
- 구성: 310 동결 기준선(7그룹) + 51 CB-FINAL = **361파일 / 19,449,397 B**
  - `FROZEN_112`(제품 68 + 검증도구 44) `708d637b…00537`, `V100_30` `773f7a6f…6b9`, `R1_35`, `TRACK_A_9`, `R1_REMED_38`, `TRUST_CLOSURE_41` `2e187f1f…f97960`, `CONSUMER_BOUNDARY_45` `a5b80d21…6a4993`
  - 누적 핀: `frozen_186` `6902d04b…158066` · `frozen_224` `52630a24…6b3b0` · `frozen_265` `e06030d2…73ea52` · `frozen_310` `d8d7673a…640d3` (전부 일치)
  - `CB_FINAL_51`(downloads/iaas-execution-layer-cb-final-01) — 51파일, 1,710,409 B, aggregate **`72618e57e874150a4b0c2b1046de073eab3cc7c23b2b4306507a68eb89762f1c`**(신규 산출)
  - `preserved_361` aggregate **`fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3`**
- 게시 사본 대조: `downloads/iaas-execution-layer-cb-final-01/` 51파일 == `iaas-interop/case/IAAS-EL-R1-CB-FINAL-PILOT-005/published_payload/cb-final/` 51파일(파일별 SHA-256 동일).
- Pilot-005 회신 원문: `iaas-interop/inbox/IAAS-EL-R1-CB-FINAL-PILOT-005/reply-raw.txt` — 119,188 B, SHA-256 `30919120c2a42c439f4ed001d262e439b8c95e642a46107cc0be668692c052d7` (계획서 기재값과 일치).
- 작업 전후 비교(이 READINESS 작업이 원본을 건드리지 않았음을 증명): before/after `identical=true`, changed/missing/added 0.

## 3. READY-02 ~ READY-10 요약

### READY-02 — 실행자·원장 경계 (`ready-02-executor-ledger-boundary.md`)
- 이 컨테이너는 단일 `uid=1000`·`CapEff=0`·userns 0·`setpriv` EPERM → OS 수준 소유자 분리는 불가. 독립 실행자는 **별도 호스트/계정**으로 hk가 지정해야 하며 `executor_kind=INDEPENDENT_VERIFIER`·`independence_basis`를 원장 최초 기록으로 남긴다.
- 원장 영속 위치: **권고 A `/workspace/iaas-executor-ledger/`**(비임시·실행자 단독 `0700`·임시 정리와 무관). 대안 B(`/workspace/downloads/iaas-real-exec-02/ledger/`), C(실행자 호스트 로컬). EL-02 정책 그대로.
- FCB-OBS-01 대응: (1) 단독 쓰기 주체 선언 (2) `/proc/*/fd` 작성자 0건 확인 (3) before 이중 읽기 안정성 (4) 파일 단위 스냅샷+fsync+불변 기록 (5) 실행 중 기존 ex07 관측 그대로 (6) 종료 후 조용한 상태 이중 확인 (7) 이탈 시 `UNCONFIRMED`·차단. (이 환경에는 LVM/Btrfs/ZFS 스냅샷 없음 — 명시)

### READY-03 — 읽기 전용 보호 (`ready-03-readonly-protection.md`, `readonly_precheck.py`, `ready-03-readonly-precheck-result.json`)
- 강제 계층 4단: **L0** 전수 해시 대조(가능) · **L1** `chmod a-w` 장벽(가능, 같은 uid가 되돌릴 수 있어 협조적 — 원래 모드 기록·원복) · **L2** PEP 578 audit-hook 쓰기 거부 래퍼(가능, 더미 실측 `AUDIT_HOOK_WRITE_DENIED`) · **L3** OS read-only bind-mount(**불가**: `unshare -m` EPERM, `unshare -Ur -m` EPERM, `max_user_namespaces=0`, `/dev/fuse` 없음, CapEff 0).
- `readonly_precheck.py` 실행 결과: `verdict=BASELINE_INTACT`, v361_ok=true, v26_ok=true. 쓰기는 `--probe-dir`(점검 후 삭제)·`--out`만. 동결 원본 무수정.
- `ELR1-F07-G1` 확정 경로: 실행자 호스트에서 L3 실측 → 가능하면 L3 채택, 불가면 **L0+L1+L2 조합**을 근거로 승인(hk 결정).

### READY-04 — 전용 경로 (`ready-04-dedicated-paths.md`)
- 임시 `/workspace/.tmp/iaas_real_exec_02/` 하위: `adapter_sandbox/`, `mailbox/track_c/`, `e2e/iaas_offline_e2e_01/`(정책 검증 조건 `/workspace/.tmp/` + basename 충족), `e2e_config/`, `e2e_collector_state/`, `run_meta/`.
- 출력·증거 `/workspace/downloads/iaas-real-exec-02/` 하위: `results/{runtime,adapter,mailbox,e2e}/`, `evidence/`, `logs/`, `control/`.
- 후보별: runtime=stdout 캡처 / adapter=`--sandbox`+`--out` / mailbox=`--results`+`--trace`+temp remap 래퍼 / e2e=래퍼(출력 4종+manifest, temp·정책 치환). 금지 경로 목록 명시.

### READY-05 — E2E 109-ID 수집 계약 (`e2e_109_collector_spec.md`, `e2e_109_collector_wrapper.draft.py`, `e2e_109_expected_ids.json`, `e2e_collector_synthetic_validation.json`)
- `--no-out`은 요약 카운트만(L4043~4051). 상세 4파일은 `HERE`(동결 폴더)에만 기록, temp는 정책 하드코딩(`/workspace/.tmp/iaas_offline_e2e_01`), CLI 경로 인수 없음, SUITE-02 중첩 `--simulate-fail --no-out` 자식도 같은 정책을 읽음 — 정적 분석 재확인.
- 후보 A(namespace) 이 컨테이너 불가 실측 → **후보 B 승인 경로치환 래퍼 초안**: 동결 원문 바이트 무수정(`compile/exec`) + 전역 5종 치환(HERE 프록시·DEFAULT_RESULTS/TRACE·POLICY_PATH/POLICY/TEMP_ROOT) + `subprocess.run` 프록시(중첩 자식 재진입) + `classify_audit_writes` 래핑(`approved_output` 분리) + L2 쓰기 거부 가드 + 정책 사본(`temp_area.root` 1필드만).
- 기대 목록: 109 = 24+52+33, 기대 핀 `046e48f5…aa289`, 집합 일치 109/109. **주의: 스크립트 상수 순서와 기대 목록 순서는 89개 위치 다름**(E2E 자체 integrity도 집합 비교) → 계약은 집합 1:1+ID별 status/detail, 순서는 참고값.
- 합성 더미 픽스처(제품 아님, 4-ID): `manifest_ok=true`, `set_equal=true`, `all_pass=true`, `readback.ok=true`, `recomputed_integrity_ok=true`, 중첩 1회 래퍼 재진입, 감사 분류 `deliverables=0·external=0·approved_output=4`, 동결 픽스처 무변경, 이전 트랙 temp ABSENT 유지, temp 정리 완료.
- **제품 E2E 109건은 실행 0회.** 제품 실측은 hk 승인 후 CONTROLLED RUN에서만.

### READY-06 — readback 보존 (`ready-06-readback-preservation.md`)
- runtime(파일 없음·stdout 캡처 재검증) / adapter(`--out` readback: `artifact_readback_ok`, 최대 4회 안정화) / mailbox(`_final_integrity`, 불일치 exit 5) / e2e(`artifact_readback` 재기록·최종 재검증, `readback_ok` false면 exit 1).
- 보존 계약: `--no-out` 금지, 치환 범위 한정(readback 함수·값 수정 0), 래퍼 2차 재검증, 해시 결속, 독립 검증자 후행 재검증.

### READY-07 — 이전 의존성 26파일 (`legacy-26-dependencies.json`)
- `iaas-exec-adapter-v010` 6/183,449B `e9a1c6f9…16704` · `iaas-mailbox-offline-v010` 6/290,911B `ae3aab49…e995b8` · `-v011` 7/622,360B `4f3cd661…d8c4f` · `-v012` 7/726,048B `9dd0bb38…b8af6` = **26파일 / 1,822,768 B**, aggregate **`e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319`**. EX-10 인벤토리 핀과 파일별 26/26 일치. 112 동결 밖.
- 보호 제안: 실제 실행 전후·후보별 무변경 대조 범위에 포함(G5), 쓰기 금지. hk 범위 승인 대기.

### READY-08 — 환경·관측 (`ready-08-environment-observability.md`, `ready-08-environment-facts.json`)
- 실측: Linux 6.12.123 x86_64 · Python 3.12.16 · uid/gid 1000 · CapEff 0 · NoNewPrivs 1 · Seccomp 2 · 4 CPU · MemTotal 4,023,792 kB(avail 2,574,200 kB) · Swap 0 · ext4 240.7 GB free · `/tmp` tmpfs 128 MiB · `/sys/fs/cgroup` 없음 · max_user_namespaces 0 · ulimit NOFILE 1024/4096, NPROC 512, **RLIMIT_CPU 300s**, FSIZE 512 MiB.
- 관측 가능: 해시·퍼미션·wall·rusage(CPU/RSS/IO)·`/proc/<pid>/*`·샘플링 temp·앱 감사훅·기준선 대조·`/proc/*/fd`·`maps/smaps_rollup` 존재.
- 미관측(null): OS 전체 쓰기 감사 · 실제 청구 · cgroup 회계/한도 · OS ro 마운트 · 호스트 스냅샷 · strace.
- 예상치: 제출 결과 기준 결과 용량 ≈3.3 MB + 스냅샷·증거 ≈0.2 MB; 임시 최대 adapter 7/103,525B · mailbox 10/18,227B · e2e 14/82,209B · runtime **null**; 시간 mailbox 18,879 ms · e2e 115,463 ms · runtime/adapter **null**; 정책 상한 300s/600s/30파일/50MB.

### READY-09 — 게이트 단계 분리 (`ready-09-gate-phasing.md`)
- `PRE_EXEC`(준비·승인·기준선) / `IN_EXEC`(CONTROLLED RUN 실측·수집) / `POST_EXEC`(최종 대조·판정)로 10게이트 전부 분류. PRE 통과 ≠ 게이트 완료, 자동 승격 0, 실행 착수는 hk 승인 레코드 필수. 게이트 상태값은 전부 `UNCONFIRMED` 그대로.

### READY-10 — 승인 후보 초안 (`real-execution-approval-candidate.json`)
- 제안 승인 단위 `IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1`. `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `HK_SOLE_APPROVER`. 663건 = runtime 296 + adapter 128 + mailbox 130 + e2e 109. 후보별 확정 경로·명령·금지 인수·래퍼 핀·legacy 26 포함. 승인 레코드 골격(미발급)·hk 결정 요청 7건 수록.

## 4. 산출물 목록 (`/workspace/downloads/iaas-independent-execution-readiness-01/`)

| 파일 | 내용 |
|---|---|
| `00-READINESS-01-REPORT.md` | 이 보고서 |
| `preserved-361-baseline.json` | 361파일 파일별 SHA-256·바이트·그룹 집계·핀·전후 비교·회신 원문 보존 |
| `legacy-26-dependencies.json` | 26파일 인벤토리·핀·참조 코드 위치·보호 제안 |
| `ready-01-10-matrix.json` | READY-01~10 상태·증거·게이트 연결·산출물 해시 |
| `real-execution-approval-candidate.json` | IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1 승인 후보 초안(미발급) |
| `ready-02-executor-ledger-boundary.md` | 실행자·원장 경계·FCB-OBS-01 절차 |
| `ready-03-readonly-protection.md` + `readonly_precheck.py` + `ready-03-readonly-precheck-result.json` | 읽기 전용 보호 설계·비파괴 점검 스크립트·실행 결과 |
| `ready-04-dedicated-paths.md` | 전용 경로 레이아웃·후보별 CLI/래퍼 치환표 |
| `e2e_109_collector_spec.md` + `e2e_109_collector_wrapper.draft.py` + `e2e_109_expected_ids.json` + `e2e_collector_synthetic_validation.json` | E2E 109-ID 수집 계약·래퍼 초안·기대 목록·합성 검증 |
| `ready-06-readback-preservation.md` | readback 보존 계약·후보별 추적 |
| `ready-08-environment-observability.md` + `ready-08-environment-facts.json` | 환경 실측·관측/미관측 표·예상치 |
| `ready-09-gate-phasing.md` | 게이트 PRE/IN/POST 분리표·순환 차단 규칙 |
| `SHA256SUMS.txt` | 비순환 체크섬(자기 자신 제외, `sha256sum -c` OK) |

## 5. 미확인·잔여·hk 결정 필요 사항

- **미확인(상태값 그대로)**: `ELR1-F07-G1~G5` 0/5 · `TR-GATE-01~05` 0/5 · 실제 제품 663건 `NOT_RUN`.
- **실행자 호스트 의존**: L3 read-only bind-mount 가능성, ulimit, 실제 자원 관측(PRE_EXEC 재측정).
- **hk 결정 필요 7건**:
  1. 361파일 보존 후보 확정(신규 동결 여부)
  2. READY-04 전용 경로 레이아웃 승인(임시·출력·원장 위치 `/workspace/iaas-executor-ledger/` 권고)
  3. READY-03 보호 계층: L3 실측 결과에 따라 L3 또는 L0+L1+L2로 `ELR1-F07-G1` 확정 승인(실행 창 chmod 적용·원복 포함)
  4. READY-05 E2E 수집 계약(후보 B 래퍼) 승인 + 래퍼 해시 핀 고정 (Mailbox temp remap 래퍼도 동형 승인·작성 필요 — 아직 초안 없음)
  5. READY-07 26파일 보호 범위 승인
  6. 독립 실행자 지정·독립성 증빙 + 원장 영속 위치 승인
  7. `IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1` 실제 승인 레코드 발급 여부

## 6. 경계 준수 확인

- 361 보존 대상·26 이전 의존성: 작업 전후 SHA-256 동일(변경 0). `readonly_precheck.py` `BASELINE_INTACT`.
- 실제 제품 663건 실행: **0회**(runtime/adapter/mailbox/e2e 아무것도 실행하지 않음). 래퍼 검증은 합성 4-ID 더미 픽스처에서만 수행.
- `/workspace/dart` HEAD `2d06f5234018261301610ca72474a69fda299223` 무변경(읽기 전용 확인만). GitHub push 0. 운영 DB·외부 수집·실발송·AI 호출 0.
- 임시 작업 `/workspace/.tmp/iaas_readiness_01/` 및 probe dir 삭제 완료(보고 종료 전).

## 7. Claim boundary

본 보고서와 산출물은 `IAAS-INDEPENDENT-EXECUTION-READINESS-01` 준비 결과이며 승인 기록·실행 권한이 아니다. `approval_issued=false`, `NOT_READY / BLOCKED`. 실제 663건 실행·운영 적합성 인증·운영 전환·권한 확대·D-03 관련 어떠한 감사 결과도 포함하지 않는다.
