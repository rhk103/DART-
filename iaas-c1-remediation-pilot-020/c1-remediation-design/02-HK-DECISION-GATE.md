# 02 — HK 결정 게이트 (C1 보완 적용·PRE-A 실측 착수 전 승인 목록)

| 구분 | 내용 |
|---|---|
| 문서 성격 | **HK 단독 승인 판단용 결정 게이트 목록 — 승인 기록 아님**. 이 문서는 어떤 권한도 부여하지 않는다 |
| 기준 시각 | 2026-12-31 (KST) |
| 기준선 | `IAAS-BRIDGE-01-R8.1-PILOT-019` Round 10 `PASS`(Handover v14.10) · HK `#180228`(C1 보완형 설계 착수) · `C1=PARTIAL`(Handover v13.9) |
| 현재 상태 | `approval_issued=false` · `PRE_A=NOT_RUN` · `REAL_EXECUTION_LAYER_READY=false` · `EXECUTION=BLOCKED` · 실제 663건 `NOT_RUN` · 비용 `$0` |
| 대상 승인 단위(제안) | 이 문서의 `DG-1`~`DG-6`. 각각 **별도 승인 단위**로 분리한다(한 번에 묶지 않는다) |

---

## 0. 요약 — HK가 순서대로 결정할 것

| 게이트 | 승인 단위(제안) | 승인 내용(한 줄) | 변경(무엇이 바뀌는가) | 비용 | 롤백 | 선행 조건 |
|---|---|---|---|---|---|---:|---|
| **DG-1** | `IAAS-C1-REMEDIATION-DESIGN-01` | 이 보완 설계 확정 + **HK-D2·HK-D6 C1 개정**(경로 레이아웃·원장 위치·실행자 정의) + `HK-D1·D3·D4·D5` 방향 확인 | **변경 0**(문서 결정 기록만) | `$0` | 불필요(기록) | — |
| **DG-2** | `IAAS-C1-STATUS-READONLY-01` | HK가 GitHub UI에서 C1 현 상태 **7값 읽기 전용 확인·제출** | **변경 0** | `$0` | 불필요 | — |
| **DG-3** | `IAAS-C1-CAPABILITY-PILOT-01` | `iaas-sim` 한정 Actions 허용 + standard hosted runner 유효 정책 확인 + **최소 프로브 1 job(≤10분)** 실행 | 조직 설정 1회 + 워크플로 커밋 1개 | `$0`(전제) | Actions 다시 Disabled · 워크플로 커밋 revert/삭제 | DG-1·DG-2 |
| **DG-4** | `IAAS-C1-REMEDIATION-BUILD-01` | C1 어댑터·prepare·guard·워크플로·원장/증거 저장 구조 구현 반영 + fine-grained App/PAT 1개(최소 scope) | `iaas-sim` 신규 파일·커밋 · `iaas-evidence` `ledger/v1` 브랜치 생성 · 자격 1개 | `$0`(전제) | 자격 폐기 · 브랜치/커밋 제거(HK) | DG-3 결과 |
| **DG-5** | `IAAS-C1-PRE-A-01` | **PRE-A 28개 실측 착수** (읽기 전용 측정·승인 슬롯에만 기록) | runner에서 준비된 측정 실행 · PRE-A 증거 레코드 커밋 | `$0`(전제) | 측정 산출물 보존(삭제 0)·자동 재실행 0 · 승인 전이 0 | DG-4 + HK-D1~D6 결정 |
| **DG-6** | `HK-D7` (승인 레코드 발급) | PRE-A 28 전원 충족 후 **실제 승인 레코드 발급** + `PRE_A_APPROVAL_LINK` + PRE-B 2 검증 + DISPATCH | `approvals/<execution_id>.json` 커밋 · 워크플로 dispatch | `$0`(전제) | 발급 전 취소 = 기록만 · 발급 후 dispatch 전 중단 시 만료·기록(재사용 금지) | DG-5 결과(Astra PRE-A 검토) |
| **(미승인·별도)** | 실제 663건 실행 | DG-6의 PRE-B 2 통과 후에만 DISPATCH. **이 문서는 663건 실행을 승인하지 않는다** | — | — | — | DG-6 + PRE-B 2 |

> **이미 결정된 사항(다시 묻지 않는다)**: HK `#180228`(2026-12-31 00:01:37 KST) — `C1 보완형(rhk103-iaas-lab)` 환경·PRE-A 전제조건 설계 착수. `C2`(자택 PC/WSL)는 2026-12-29 HK 결정으로 제외. `D-03` 완전 분리. 보존 기준선 905엔트리/44,750,230 B 무변경.

---

## 1. DG-1 — 설계 확정 및 HK-D2·HK-D6 C1 개정

**결정할 것**
1. `00-C1-ASSESSMENT-AND-DESIGN.md`의 5대 보완 설계를 C1 보완형 기준으로 확정한다.
2. **HK-D2(경로 레이아웃) C1 개정**: runner 내부 레이아웃은 기존 exact_slots와 **동일 문자열**을 prepare로 재현하고(§2.2 매핑표), **원장 위치는 `/workspace/iaas-executor-ledger/`를 쓰지 않고 `rhk103-iaas-lab/iaas-evidence` 저장소 `ledger/v1` 브랜치**로 대체한다.
3. **HK-D6(실행자·원장 위치) C1 개정**: 실행자 = **HK가 트리거하는 GitHub Actions 워크플로**(`rhk103-iaas-lab/iaas-sim`, GitHub-hosted `ubuntu-24.04` 일회성 VM), 원장 위치 = 위 `ledger/v1`, 독립성 증빙 = org People·collaborator·App 설치·run identity(OIDC 포함).
4. `HK-D1`(361 보존 후보)·`HK-D4`(래퍼 2종 핀)·`HK-D5`(Legacy 26 보호)는 기존 안대로 유지 여부, `HK-D3`(L3)는 DG-3 capability probe 결과 후 결정한다는 순서 확인.
5. 영속 원장 옵션 **L-A 권고**(`iaas-evidence` `ledger/v1` + fine-grained App/PAT) 채택 여부. 불허 시 차선 L-B(`iaas-sim` 원장 브랜치 + `GITHUB_TOKEN`)로 내려간다는 점 확인.

- **변경 범위**: 없음(결정 기록만). 명령 실행 0 · 파일 0 · 비용 `$0`.
- **롤백**: 불필요(결정 기록은 이력으로 보존).
- **중단 조건**: 설계 확정이 안 되면 DG-3 이후 전부 대기.

---

## 2. DG-2 — C1 상태 7값 읽기 전용 확인 (`IAAS-C1-STATUS-READONLY-01`)

**HK가 GitHub UI에서 읽어 제출할 7값**(설정 변경 0 · 비용 `$0`):

| # | 항목 | 확인 위치(UI) | 기록할 값 |
|---:|---|---|---|
| 1 | 조직 플랜 | Org → Settings → Billing/Plan | 플랜명(Free 여부) |
| 2 | 조직 Actions 정책 | Org → Settings → Actions → General | Disabled / Allow selected repositories 등 |
| 3 | standard hosted runner 유효값 | Org → Settings → Actions → Runners | 허용/차단 유효값(저장 오류 해소 여부) |
| 4 | `iaas-sim` HEAD·파일 | Repo → Code | HEAD SHA · 파일 4개 · 총 99,840 B 여부 · `iaas-env-verify.yml` 존재 |
| 5 | `iaas-evidence` 상태 | Repo → Code | 비어 있음 여부(커밋 0 여부) |
| 6 | 등록 runner 수 | Org → Settings → Actions → Runners | self-hosted 0 여부 |
| 7 | 예산·사용량 | Org → Settings → Billing → Budgets/Usage | SKU별 `$0.00`·`Usage blocked`·당월 사용 분(minutes) |

- **추가 확인(권장, 같은 읽기 전용)**: People 1명 여부 · collaborators 0 · Pickle GitHub App 미설치 · `iaas-sim` 원격 4파일 SHA-256(REPO-D02 잠존 항목 확인).
- **변경 범위**: 없음. **롤백**: 불필요. **중단 조건**: 7값이 12-26~27 기록과 다르면 C1 재사용 전제를 먼저 재판정(DG-3 이전).

---

## 3. DG-3 — C1 capability probe (`IAAS-C1-CAPABILITY-PILOT-01`)

**승인 내용(변경 포함)**
1. 조직 Actions 정책을 **`iaas-sim` 저장소 한정 허용**으로 변경.
2. standard hosted runner 유효 정책 확인(필요 시 재저장).
3. `iaas-sim`에 **최소 프로브 워크플로 1개** 커밋 추가(신규 커밋, 기존 4파일은 무수정):
   - `.github/workflows/iaas-c1-capability-probe.yml`
   - `on: workflow_dispatch`만 · `permissions: {}` · `runs-on: ubuntu-24.04` · `timeout-minutes: 10` · `concurrency` 단일 · 외부 action 0(체크아웃 없음) · secret 참조 0.
4. HK가 `workflow_dispatch`로 1회 실행(≤10분).

**프로브가 측정할 항목(읽기 전용·더미만)**

| 분류 | 측정 명령(예) | 목적 |
|---|---|---|
| 호스트·계정 | `id` · `uname -a` · `hostname` · `nproc` · `free -m` | `TR-GATE-01-PR-02` |
| Python | `command -v python3.12` · `/usr/bin/python3.12 --version` · `python3.12 -I -B -S -c "import sqlite3, resource, fcntl; print(sqlite3.sqlite_version)"` | 경로·버전·stdlib (`/usr/local/bin/python3.12` 필요) |
| sudo | `sudo -n true && echo SUDO_OK` | `/workspace` 생성·mount 가능성 |
| `/workspace` | `sudo mkdir -p /workspace && ls -ld /workspace` (VM 내부, 일회성) | 레이아웃 재현 가능성 |
| L3 가능성 | `unshare -m true` · `sudo mount --bind -o ro <더미> <더미마운트>` 후 `umount` · `chattr +i` 시도 | `ELR1-F07-G1-PR-02` `support_possibility` |
| 네트워크 격리 | `unshare -n true` · `docker --version`·`docker run --rm --network none alpine true`(가능 시) | `EV-T06`·네트워크 경계 |
| `/tmp` | `ls -A /tmp \| wc -l` · `unshare -m` 안에서 tmpfs `/tmp` 마운트 시험 | Mailbox `/tmp` 0 항목 요구 |
| 자원 한도 | `ulimit -a` · `prlimit` · `RLIMIT_FSIZE=0` 더미 쓰기 시험 | `TR-GATE-03-PR-01`·`C1-RV-N04` |
| 사용량 | job 종료 후 HK UI에서 Actions 분 사용량 확인 | `$0` 한계 |

- **쓰기 범위**: runner VM의 일회성 `/workspace`·`$RUNNER_TEMP` 안의 프로브 더미만. 동결 자산·외부 저장소 쓰기 0 · 제품 663건 0 · PRE-A 실측 0.
- **롤백**: ⓐ 조직 Actions를 다시 **Disabled**로 되돌림 ⓑ 워크플로 커밋을 `revert`(HK 계정) 또는 파일 삭제 커밋 ⓒ 남는 것은 GitHub run 로그·사용 분(90일 보존)뿐.
- **중단 조건**: 프로브에서 python3.12 부재·sudo 불가·`/workspace` 생성 불가 등이 실측되면 C1 전제를 재판정(대안 경로 검토)하고 DG-4를 보류.

---

## 4. DG-4 — C1 보완 구현 반영 (`IAAS-C1-REMEDIATION-BUILD-01`)

**변경 목록**

| # | 대상 | 변경 | 비고 |
|---:|---|---|---|
| 1 | `iaas-sim` (신규 파일·신규 커밋) | `c1_prepare_workspace.py`(레이아웃 재현·핀 대조) · `c1_github_ledger.py`(GitHub CAS 원장 어댑터) · `c1_output_guard.py`(C1 전용 guard) · evidence exporter · 워크플로 YAML(실행용) · `execution-input-manifest.json`(4집합 분류) · 합성 시험 | 기존 4파일·ENV-V 동결 워크플로 무수정 |
| 2 | `iaas-evidence` | orphan 브랜치 `ledger/v1` 생성(`meta.json`만) · `approvals/`·`evidence/`·`anchors/` 디렉터리 규약 확정 | 초기화는 HK 계정 커밋 |
| 3 | 신규 자격 | **fine-grained App 또는 fine-grained PAT 1개**: `iaas-evidence` 한정 `Contents: Read and write`(그 외 0) · 단기 만료 | secret(예: `IAAS_C1_EVIDENCE_TOKEN`)로만 주입 · 저장소/org secret 노출 범위 최소 |
| 4 | (가능 시) `iaas-evidence` 보호 | branch protection/ruleset으로 `ledger/v1`·`main` force-push·삭제 차단 | **Free private repo 지원 여부 `UNCONFIRMED`** → 불가 시 HK 앵커+미러+해시 체인으로 탐지 |
| 5 | 선택 | 환경 보호 규칙(`required reviewers=HK`)이 가능한지 확인 후 적용 | 가능 여부 `UNCONFIRMED` |

**산출**: 구현 세트 + 합성 시험 결과(원장 CAS 경쟁·재시작·손상 fail-closed·재초기화 거부·자동 삭제 금지·guard 경로 거부·출력 O_EXCL) + 핀 고정 + 905 보존 대조.

- **변경 범위**: `iaas-sim`·`iaas-evidence` 저장소와 자격 1개뿐. 운영 서버·`rhk103/dart`·`D-03` 무접촉.
- **롤백**: App 설치 해제/PAT 폐기 → `iaas-evidence` `ledger/v1` 브랜치 삭제(HK) → `iaas-sim` 추가 커밋 `revert`(HK). 원장은 아직 소비 기록이 없는 초기 상태.
- **중단 조건**: 합성 시험이 실패(동시 소비 2승자·재초기화 성공·손상 시 fail-open 등)하면 반영 중단·HK 보고.
- **비용**: `$0`(전제).

---

## 5. DG-5 — PRE-A 28개 실측 착수 (`IAAS-C1-PRE-A-01`)

**실행 내용(측정만)**: DG-4의 prepare로 runner `/workspace`에 445엔트리(로컬 실측 합집합 23,371,529 B — 정확한 목록은 DG-4 manifest)를 핀 대조로 복원한 뒤 PRE-A 28항목을 실측한다.

**대표 명령(설계안 — 실제 경로·이름은 DG-4 구현 핀으로 확정)**:

```text
# (1) prepare: /workspace 레이아웃 재현 + 핀 대조 (신규 스크립트)
python3.12 -I -B -S c1_prepare_workspace.py --input-manifest execution-input-manifest.json --verify-pins

# (2) 기준선 361+26 재산출 (읽기 전용 도구; 쓰기는 승인 슬롯에만)
python3.12 -I -B -S /workspace/downloads/iaas-independent-execution-readiness-01/readonly_precheck.py \
  --out /workspace/downloads/iaas-real-exec-02/pre-a/readonly-precheck-pre-a.json \
  --probe-dir /workspace/.tmp/iaas_real_exec_02/pre-a/probe

# (3) capability 실측 항목은 DG-3 프로브 결과 재사용·기록 (동일 runner 조건)
```

**산출·기록**
- 각 항목 observation은 BRIDGE-01 계약 5필드(`measurement_source`·`synthetic_measurement`·`metric`·`measured_value`·`raw_evidence_sha256`)로 기록.
- PRE-A 증거 레코드 `IAAS_BRIDGE_R2_PRE_A_EVIDENCE`(`reb.r2.pre-a-evidence.1`) — **`approval_record_id`·`approval_sha256` 포함 금지**(발급 전 기록) · `pre_a_evidence_sha256` 계산 · `iaas-evidence` `evidence/<execution_id>/pre-a/`에 커밋.
- `REAL_IN_PLACE_MEASUREMENT` 관측의 독립 검증 경로(검증자 확인 레코드)를 별도로 세워야 한다(BRIDGE-01 레지스트리는 비어 있음).

**경계**: 실제 제품 663건 0 · 승인 레코드 발급 0 · 게이트 승격 0 · 동결 원본 chmod/수정 0(§C01~C03 안전 조건: 기존 결과 JSON 경로 부재 시에만 PASS, probe-dir 신규 전용, 동시 접근 미확인은 UNCONFIRMED/STOP, 잔존 목록 기록을 성공 처리 금지, L1 chmod는 별도 승인·스냅샷 필수).

- **롤백/복구**: 측정 산출물·증거는 **삭제하지 않고 보존**(자동 삭제 0) · 자동 재실행 0 · 실패 시 실패 기록 후 HK 보고.
- **중단 조건**: 기준선 불일치·루트 누락·슬롯 비어 있지 않음·경로 이탈·기존 엔트리 존재 → 즉시 중단(exit 64/78, 쓰기 0).
- **비용**: `$0`(전제).

---

## 6. DG-6 — `HK-D7` 승인 레코드 발급·PRE-B·DISPATCH

**선행 조건(모두 충족 후에만 결정)**: PRE-A 28개 전원 충족(증거·Astra 검토) + 실행 대상(4후보/663)·경로·보호 수준(L3 상태/HK-D3)·실행자·원장·비용·유효 창 확정.

**HK 발급 절차(설계안)**
1. `iaas-evidence` `approvals/<execution_id>.json` 을 **HK 계정 커밋**으로 발급:
   - `approval_status="APPROVED"` · `fixture_only=false` · `ledger_consumable=true` · `execution_id` · `approved_by` · `approved_at_kst` · `expires_at_kst`(유효 창) · `authorized_actions=["INDEPENDENT_OFFLINE_EXECUTION"]` · `authorized_candidates` · `authorized_paths` · `authorized_command_pins` · `resource_limits`(최종값) · `pre_a_evidence_sha256`.
   - 선택: 커밋 서명(GPG/SSH) 검증 활성.
2. `PRE_A_APPROVAL_LINK`(`reb.r2.pre-a-approval-link.1`) 생성 — `pre_a_evidence_sha256`·approval id·approval sha256·execution_id·candidate·linked_at 바인딩.
3. HK가 `workflow_dispatch`로 실행 워크플로 트리거(inputs: `execution_id`, `approval_commit_sha`, `approval_sha256`, `run_nonce`).
4. 워크플로가 **PRE-B 2항목** 검증: `TR-GATE-02-PR-01`(승인 채널 진본성: 커밋 작성자=HK 계정·서명 검증·dispatch actor=HK) · `TR-GATE-05-PR-01`(채널 증빙) + 범위·유효성(execution_id·유효 창·후보·핀·경로·한도).
5. 통과 시에만 DISPATCH: 원장 CAS 소비 → GO → 후보 4종 순차 → 증거 커밋 → 사후 검증 → 별도 `final_acceptance` 행 → 최종 원장 전이.

**불변조건**: 발급만으로 실행 불가 · 승인 1회용(원장 소비 영속) · 자동 재시도 0 · 승인 재사용 금지 · `DISPATCH = (PRE-A 28 SATISFIED) AND (HK-D7 ISSUED) AND (PRE-B 2 VERIFIED) AND (INV-D03=TRUE)`.

- **롤백/취소**: 발급 후 dispatch 전 문제 발견 시 HK가 취소 기록(`approvals/<execution_id>.revoked.json` 커밋, 사유·시각)을 남기고 dispatch하지 않는다. 소비 전 승인은 만료로 종료. 소비 후에는 되돌리지 않는다(재실행 금지, 실패 기록·HK 보고).
- **비용**: `$0`(전제).

---

## 7. 별도 확인이 필요한 HK 결정(HK-D1~D7 연결표)

| 결정 | 이 패키지에서 요구하는 것 | 권고 | 시점 |
|---|---|---|---|
| `HK-D1` | 361파일 보존 후보 확정(526 신규 동결 여부) | 기존 유지 또는 명시 확정 | DG-1/DG-5 전 |
| `HK-D2` | **C1 개정**: runner `/workspace` 재현 레이아웃 + 원장 `ledger/v1` | 개정 승인 | DG-1 |
| `HK-D3` | L3 채택 또는 L0+L1+L2 대안 위험 수용 | DG-3 실측 후 | DG-3 후 |
| `HK-D4` | R4 래퍼 2종(0.5.0-r4 / 0.4.0-r4) 승인 + 핀 고정 | 승인 | DG-1/DG-5 전 |
| `HK-D5` | Legacy 26 보호 범위 승인 | 승인 | DG-1/DG-5 전 |
| `HK-D6` | **C1 개정**: 실행자 = HK 트리거 GitHub-hosted 워크플로 · 원장 `ledger/v1` · 독립성 증빙 | 개정 승인 | DG-1 |
| `HK-D7` | 승인 레코드 발급 + dispatch | PRE-A 28+확정 필드 후 | DG-6 |
| (AB-20) | GitHub 서비스 제어·결과 전달 통신 예외 승인 | 승인 | DG-4 전 |

---

## 8. 이 패키지가 승인을 요청하지 않는 것

- 실제 제품 **663건 실행** · 실제 PRE-A 증거를 넘는 실행 · 승인 레코드 자동 발급.
- `C2`(자택 PC/WSL) · `C3` 신규 호스트 · 운영 서버·`rhk103/dart`·`D-03` 접촉.
- 추가 비용·유료 자원·새 VM·Docker 유료 이미지.
- 동결 원본 수정·chmod·삭제 · 905엔트리 보존 기준선 변경.

---

## 9. 공통 중단·롤백 규칙(전 게이트 공통)

1. 동결 원본·금지 루트 쓰기 ≥1 → 즉시 SIGKILL·산출물 격리·실패 확정.
2. 승인 슬롯 밖 쓰기·예상 밖 출력 ≥1 → 즉시 중단·격리.
3. 슬롯 비어 있지 않음·기존 엔트리 존재·argv 불일치 → 실행 전 차단(쓰기 0·삭제 0).
4. 한도 초과(시간·CPU·RSS·임시 용량) → supervisor SIGKILL·중단.
5. 승인 단일사용 위반 가능성 → 즉시 중단.
6. 권한 경계 이탈 관측 → 즉시 중단·HK·Astra 보고.
7. 실패 후 자동 재실행 **0** · 게이트 자동 승격 **0** · 산출물 삭제 **0**(격리·보존).
8. 롤백: L1 원복(스냅샷 `st_mode`) → 재해시 동일 확인 · 자격 회수·브랜치/커밋 revert(HK) · 실패 기록 보존.

---

## 10. 검증 범위·한계

- 이 문서는 읽기 전용 설계 산출물이다. 외부 접속·GitHub API·push·실행·PRE-A 실측 **0회**, 비용 `$0`, 보존 905엔트리/44,750,230 B 무변경.
- 명령·경로·스키마 이름 중 `가칭`·`설계안` 표시가 있는 것은 Phase 2 구현 핀·HK 승인으로 확정된다. 현재 어떤 권한도 부여되지 않는다(`approval_issued=false`).
- 최종 승인권자는 **HK 단독**이다.
