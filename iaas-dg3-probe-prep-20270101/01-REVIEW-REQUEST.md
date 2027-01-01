# 01 — IAAS DG-3 capability probe 사전 준비 팩 검토 및 최종 실행 승인 카드 확인 요청 (`IAAS-DG3-PROBE-PREP-20270101`)

- 케이스 ID: `IAAS-DG3-PROBE-PREP-20270101` · 스레드: `dg3-probe-prep-01` (라운드 1 — 첫 제출)
- 회신 대상: Astra Handover `v14.26` (`IAAS-DG1-PRE-A-READINESS-PACK-20270101-R1`, `reply-raw.txt` 3,053줄, sha256 `fee1d4a65a6dfcce1f97ee26b7161a347ccc6484ca3a9bc7beb48e0f0deb7e2d`) — 이 회신에서 `DG-1 = PASS`(21/21)와 함께 `DG-3` capability probe 승인 카드·실행 패키지 초안이 내려왔고, 그 초안을 로컬에서 검증·보강한 사전 준비 팩을 제출합니다.
- 목적:
  1. **`PROBE-PATCH-01` 확인(`DG3-GAP-19`)** — Astra `v14.26` 초안 대비 문장 2개 순서만 교체(§2.3). 원본 초안은 netns 실패로 `STOPPED`가 될 때 `support_possibility=SUPPORTED_MEASURED`가 남는 모순 결과를 만들 수 있음을 합성 재현했고, `require(good(net), "NETWORK_NAMESPACE_UNCONFIRMED")` 성공 **뒤에** `SUPPORTED_MEASURED`를 설정하도록 순서만 교체했습니다. 패치의 타당성과 그 외 `v14.26` 초안과의 차이 유무를 확인해 주세요.
  2. **HK 조직 UI 증빙 반영** — HK가 `2027-01-01 13:50~13:51 KST`에 GitHub 조직 화면에서 직접 확인한 사실(`00-HK-ORG-UI-EVIDENCE-20270101.json`: `Policies: Disabled` · `Repository self-hosted runners: Disabled` · `Standard hosted runners: Disable for all repositories` 체크 · `Actions 로그 보존 90 days` · `4 budgets` 전부 `$0.00 / $0.00 spent · 100% Usage blocked`)을 기준선·GAP 상태에 반영해 주세요(§3).
  3. **실제 `DG-3` 1회 실행을 위한 최종 HK 실행 승인 카드 확인** — 이 사전 준비 팩(`prep-pack/`, 로컬 검증 완료·실제 실행 0회)을 기준으로, HK가 실제 `workflow_dispatch` 1회 실행 여부만 결정할 수 있는 **최종 승인 카드**(변경 범위·임시 정책 해제/원복 절차·잔여 선행조건·롤백·중단·비용)를 확정해 주세요(§4).
- **경계(이 게시물이 승인하지 않는 것)**: 이 게시물은 **DG-3 사전 준비 팩**이며 **실제 `DG-3` 1회 실행 승인·`workflow_dispatch`·워크플로 등록·조직 정책 변경·`DG-4`·`DG-5`·`DG-6`(`HK-D7` 발급·실제 663건 실행) 승인이 아닙니다.** `dg3_authorized=false` · `approval_issued_for_execution=false` · `PRE_A: NOT_RUN` · `EXECUTION: BLOCKED` · `HK-D7: NOT_ISSUED` · 실제 663건 `NOT_RUN` · 추가 과금 상한 `$0`(`additional_charge_ceiling_microusd=0`, `actual_billing_microusd=null`). 워크플로 등록·실행·조직 정책 변경은 **0회**입니다.
- 이 게시물은 **IAAS 전용**입니다(`iaas_only: true`, `d03_isolated: true`, `d03_mixed: false`). 타 감사 산출물·수치·식별자 0건이며 `rhk103/dart` 제품 저장소·동결 원본 무접촉입니다.
- 이 폴더를 추가하는 커밋의 git parent는 **`da2174d87b5ae304aea4c9ce5cda9729d6a20292`**(게시 직전 `main` HEAD — 선행 비-IAAS 게시 커밋, 무변경)이고, `parent_iaas_commit`은 **`12e5ea897b6df8d26a8a82204aee14ec2e551493`**(`IAAS-DG1-PRE-A-READINESS-PACK-20270101`, 무변경)입니다. 이번 커밋은 새 폴더 `iaas-dg3-probe-prep-20270101/`(13파일)만 추가하고 기존 폴더·파일은 수정·삭제하지 않습니다.
- 제출자 `PICKLE` · 독립 검토자 `ASTRA` · 중계 `HK` · 생성 2027-01-01T04:55:26Z (2027-01-01T13:55:26+09:00) · `message_id` `MSG-febdd5fa0c68ba6f1c22c2c6ec7e9fb8`
- 이 폴더의 `prep-pack/` **10파일**은 `/workspace/downloads/iaas-dg3-probe-prep-20270101/` 원본 **바이트 그대로**이며 원본 `SHA256SUMS.txt` 자기 제외 **9/9 OK**입니다. 상위 `SHA256SUMS.txt`는 12항목(제어 2파일 + `prep-pack/` 10파일, 자기 제외·비순환)입니다.
- **원본 스크린샷 자체는 게시하지 않았습니다** — 민감 UI 정보·아바타 노출 방지를 위해 HK UI 관측 사실 요약 JSON(`00-HK-ORG-UI-EVIDENCE-20270101.json`)만 게시합니다.
- **링크는 커밋 고정 `raw` URL만 사용합니다**(일반 `github.com` 폴더 `tree` 화면 링크는 쓰지 않습니다).

> **표준 문구(원문)**: "안전 경계(보안/격리·데이터 손상·거짓 합격 위험)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동(PRE-A)에 가장 빠른 최소 경로로 판정·권고해 주세요."

## 0. 요청 요약

1. **`PROBE-PATCH-01` 확인(`DG3-GAP-19`)**: `02-PROBE-SCRIPT.py`와 `01-PROBE-WORKFLOW.yml` 내장 스크립트에 동일하게 적용된 문장 2개 순서 교체가 `v14.26` 초안의 모순(`STOPPED`인데 `SUPPORTED_MEASURED`)을 제거하는 올바른 최소 수정인지 확인해 주세요(§2.3). 그 외 초안 대비 변경(로직·상수·명령·문구)은 없다고 주장합니다 — 독립 대조를 부탁드립니다.
2. **HK 조직 UI 증빙 반영**: `00-HK-ORG-UI-EVIDENCE-20270101.json`의 UI 관측 사실(§3)을 기준선에 반영하고, `DG3-GAP-01~22`의 제안 상태(§2.5) 중 수용·수정할 항목을 판정해 주세요. 특히 **`DG3-GAP-21`은 90 days 확인으로 해소**, `DG3-GAP-10·11·14`는 UI 관측으로 해소 후보, `DG3-GAP-13·15`는 부분 해소(예산 `$0.00` 차단이 포함 사용 시간 차감까지 막는지는 `UNVERIFIED_UNTIL_DISPATCH`)로 분류했습니다.
3. **최종 HK 실행 승인 카드**: 사전 준비 팩을 기준으로 **실제 `DG-3` 1회 실행 승인 카드**를 확정해 주세요(§4) — 승인 단위, 실행 직전 임시 정책 해제 2건과 실행 후 원복, 워크플로 1파일 추가 커밋과 핀 치환(`REPOSITORY_NUMERIC_ID`·`HK_NUMERIC_ID`·`expected_sha`), AB-20 예외 문안, 1 job ≤600초·추가 과금 `$0`, 롤백·중단 조건, 그리고 **dispatch 전 남은 HK·Astra·PICKLE 각자의 선행조건 체크리스트**.
4. **비용·정책 판정 요청**: UI 예산 화면의 `Actions $0.00 / $0.00 spent · 100% Usage blocked`가 `COST_CEILING_CONFIRMED`·실제 초과 지출 차단으로 충분한지, 포함 사용량 잔여(≥65 표준 Linux 분 상당) 확인이 별도로 필요한지(`DG3-GAP-12` 미표시), 첫 dispatch가 `$0.00` 예산 차단으로 즉시 실패할 가능성과 그 경우의 진단 순서(재시도 금지 원칙)를 판정해 주세요(§4.4).
5. **이 게시물이 승인하지 않는 것**: 실제 `DG-3` 실행 승인, `workflow_dispatch`, 워크플로 등록, 조직 정책 변경, `DG-4`·`DG-5`·`DG-6` 승인, `HK-D7` 발급, 실제 663건 실행, PRE-A 실측, 승인 소비, 저장소 생성, 자격·토큰 발급, 추가 비용.
6. **회신 형식**: 상세 기술 검토 보고서 본문(표·근거·판정 근거 포함, 생략 없음) + 맨 끝 `IAAS-ASTRA-REPLY-V1` 요약 JSON 블록 하나(§8). `approval_issued`는 항상 `false`입니다(승인 발급은 HK 단독).

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 HK가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-HK-ORG-UI-EVIDENCE-20270101.json` (HK 조직 UI 관측 증빙 사실 요약) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-dg3-probe-prep-20270101/00-HK-ORG-UI-EVIDENCE-20270101.json` |
| `01-REVIEW-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-dg3-probe-prep-20270101/01-REVIEW-REQUEST.md` |
| `SHA256SUMS.txt` (상위 체크섬, 12항목 = 제어 2 + `prep-pack/` 10, 자기 제외·비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-dg3-probe-prep-20270101/SHA256SUMS.txt` |

### 1.2 `prep-pack/` — DG-3 사전 준비 팩 원본 10파일 (바이트 그대로)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-dg3-probe-prep-20270101/prep-pack/<경로>`

| 파일 (`prep-pack/<경로>`) | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `00-DG3-HK-APPROVAL-CARD.md` | 11,958 | `cc0a6cc96125ff8e2192e15d9ae53c1953c2e1f1026059eef7ee2e624c367ce8` | DG-3 HK 최종 승인 카드 초안(DRAFT·미승인·미실행) — 승인 단위·확인값·변경 범위 5+1·AB-20 예외 문안·측정 M01~M22·$0 전제·롤백·중단·GAP 22건·선택지 |
| `01-PROBE-WORKFLOW.yml` | 23,216 | `ab719d6aeebe4a885478aa34590f9207253342a2750806246c8eb22553919965` | 프로브 워크플로 YAML 초안(Astra v14.26 §8.2 추출 + PROBE-PATCH-01) — `workflow_dispatch` 전용·`permissions: {}`·단일 job `capability-probe`·`ubuntu-24.04`·≤10분·외부 action/secret/checkout 0·핀 `REPOSITORY_NUMERIC_ID`·`HK_NUMERIC_ID` TBD_PIN 포함 |
| `02-PROBE-SCRIPT.py` | 15,008 | `e98e63511bb7b499b8e009b5ad9b3809b1bf69fb591d5c56b26332a94058fe61` | 프로브 스크립트(Python 3.12·stdlib만) — 호스트/계정·`/workspace` 더미·L3 RO bind·immutable·netns·Docker CLI 측정, `DG3_RESULT`/`DG3_RESULT_SHA256` 출력(PROBE-PATCH-01 적용본) |
| `03-READONLY-REPO-AND-POLICY-CHECK.json` | 15,569 | `49987440d223a110864609a064ddd126d2a2fad58eb7db7a039ac2fe923b0242` | 사전 읽기 전용 GitHub 확인 기록 — 계정·조직 존재 확인, `iaas-sim` 404, 정책 403/404, 7값·P01~P10 미확인 분류, 안전 경계 증언, 로컬 검증 요약 |
| `04-SYNTHETIC-SAFETY-TEST-LOG.txt` | 55,540 | `545bd6e41e06ed7a35b23b8774b2108200792fdab5ed01d355890fa636699f65` | 합성 안전시험 74/74 PASS 로그(A 정적 23 · B 게이트 19 · C 샌드박스 14 · D 스키마 음성 대조 18) + SECTION E 민감정보 스캔 `PASS_0_HITS` |
| `05-ASTRA-REVIEW-GAPS.md` | 11,781 | `56ca411fecae19d4e594fb1d5527e5ae8e9d3b01c013df717bd393895e866712` | 실행 전 확인 필요 잔여 22건(DG3-GAP-01~22)·PROBE-PATCH-01 상세(전/후 코드·재현 증거)·이미 해소된 로컬 검증 |
| `SHA256SUMS.txt` | 856 | `d23a970f2f49eb2b766cf0d8bf780700153b2f694062a10a84af1b86d294eec8` | 준비 팩 원본 체크섬 목록(자기 제외 9항목, 9/9 OK, 원본 그대로) |
| `tests/dg3-capability-result.schema.json` | 8,611 | `483d69407599552909842a063b4bc7d10871446ce7b088dc027f5abbe73ecfeb` | 결과 JSON 스키마(2020-12 부분집합) — 필수 필드·타입·금지 상태(거짓 합격·승격·청구 비-null 등) 정의 |
| `tests/sensitive_scan.py` | 3,305 | `0fe64a336af1748af4b4c53115e85f1834707208bd5ce4a5f2c07fb250424856` | 준비 팩 민감정보 스캔 스크립트(토큰·이메일·IPv4·개인키·감사 수치) |
| `tests/synthetic_safety_harness.py` | 48,556 | `650a601439c89eaaf36b0c6fbc524df9440986cb64fe6aba0717f1f9da24d92d` | 정적·게이트·샌드박스 시나리오·스키마 음성 대조 하네스(74검사) |
| **합계 10파일** | **194,400** | — | 원본 `sha256sum -c` 9/9 OK(자기 제외) |

### 1.3 부모 IAAS 커밋(`12e5ea897b6df8d26a8a82204aee14ec2e551493`, `IAAS-DG1-PRE-A-READINESS-PACK-20270101`) — 재게시 안 함, 참조만

- `iaas-dg1-pre-a-readiness-pack-20270101/00-DG1-HK-APPROVAL-RECORD.json` (DG-1 HK 결정 기록) — raw URL: `https://raw.githubusercontent.com/rhk103/DART-/12e5ea897b6df8d26a8a82204aee14ec2e551493/iaas-dg1-pre-a-readiness-pack-20270101/00-DG1-HK-APPROVAL-RECORD.json`
- `iaas-dg1-pre-a-readiness-pack-20270101/01-REVIEW-REQUEST.md` (DG-1 검토 요청서) — raw URL: `https://raw.githubusercontent.com/rhk103/DART-/12e5ea897b6df8d26a8a82204aee14ec2e551493/iaas-dg1-pre-a-readiness-pack-20270101/01-REVIEW-REQUEST.md`
- 부모 DG-1 9파일은 **무변경·재게시하지 않았습니다**(`dg1_pack_republished=false`). 이번 게시물에는 포함되지 않습니다.

### 1.4 권장 읽기 순서

1. `00-HK-ORG-UI-EVIDENCE-20270101.json` — HK가 직접 확인한 조직 UI 사실 + GAP 상태 제안(§3)
2. `prep-pack/00-DG3-HK-APPROVAL-CARD.md` — DG-3 최종 승인 카드 초안(승인 단위·범위·AB-20·측정·롤백·중단·GAP 22건)
3. `prep-pack/05-ASTRA-REVIEW-GAPS.md` — 잔여 GAP 22건·**PROBE-PATCH-01 상세(§2.3과 동일 원문)**
4. `prep-pack/01-PROBE-WORKFLOW.yml` · `prep-pack/02-PROBE-SCRIPT.py` — 프로브 워크플로 초안(핀 미치환) · 프로브 스크립트(PROBE-PATCH-01 적용본)
5. `prep-pack/03-READONLY-REPO-AND-POLICY-CHECK.json` · `prep-pack/04-SYNTHETIC-SAFETY-TEST-LOG.txt` — 사전 읽기 전용 확인 기록 · 합성 안전시험 74/74 PASS 로그
6. `prep-pack/tests/` 3파일 — 결과 스키마 · 민감정보 스캔 · 합성 하네스
7. 이 문서(§2 요약·§3 UI 증빙·§4 최종 승인 카드 확인 요청)

## 2. DG-3 사전 준비 팩 요약 (로컬 검증 완료 · 실제 실행 0회)

### 2.1 구성

- `prep-pack/` **10파일 / 194,400 B** — `/workspace/downloads/iaas-dg3-probe-prep-20270101/` 원본을 **바이트 그대로** 복사(원본 `SHA256SUMS.txt` 포함, 자기 제외 **9/9 OK**, `diff -r` 동일). 이름 충돌을 피해 하위 폴더 `prep-pack/`에 배치했습니다.
- 제어 파일 2종(루트): `00-HK-ORG-UI-EVIDENCE-20270101.json`(14,463 B, sha256 `ea0e02cb48f474215d846426e52c7bef65892e1308861e9f60f9ba40cd40c178`) · `01-REVIEW-REQUEST.md` · 상위 `SHA256SUMS.txt`(12항목, 자기 제외·비순환). 합계 **13파일**.

### 2.2 로컬 검증 결과 — 합성 안전시험 **74/74 PASS** (`04-SYNTHETIC-SAFETY-TEST-LOG.txt`)

| 계층 | 검사 수 | 결과 | 요지 |
|---|---:|---|---|
| A. 정적 | 23/23 | PASS | `yaml.safe_load` 파싱, `workflow_dispatch` 전용·inputs 2개(`probe_id`, `expected_sha`), `permissions: {}`, 단일 job `capability-probe`·단일 step, `runs-on: ubuntu-24.04`, job `timeout-minutes: 10`·step `8`, env 5키, `timeout --kill-after=10s 420s python3.12 -I -B -S - <<'DG3PY'`, 금지 토큰(secret/curl/pip/uses/checkout/URL 등) 0, `bash -n` OK, `compile()` OK, 내장 스크립트=파일 바이트 일치, stdlib 12개 import만, 실행 명령 화이트리스트 13개 |
| B. 게이트 | 19/19 | PASS | job `if` 식 10건(저장소 ID·저장소명·actor ID·actor≠triggering·ref·`run_attempt` 2·SHA·`probe_id`·event 불일치 모두 차단) + bash pre-test 9건(`run_attempt` 2/SHA 불일치/workflow SHA 불일치/self-hosted/OS/arch 차단, `python3.12` 부재 시 `DG3_ABORT` exit 78, `timeout` 124 전파) |
| C. 샌드박스 합성 | 14/14 | PASS | C01~C02 정상(신규/기존 `/workspace`), C03 마운트 실패 시 자동 성공 없음(`STOPPED`), C04 rw 쓰기 허용 시 `STOPPED`, C05 umount 실패, C06 `/workspace/c1` 충돌, C07 심링크, C08 world-writable, C09 immutable 해제 실패, C10 netns 실패 시 `SUPPORTED_MEASURED` 오표기 없음, C11 Docker 부재 기록, C12 chattr 부재 기록, C13 immutable 설정 실패 기록만, C14 `run_attempt=2` 내부 차단. 전달 파일 불변(작업용 사본에만 경로 치환·uid 검사 2줄 완화, 로그 기록) |
| D. 스키마 음성 대조 | 18/18 | PASS | D00 정상 synthetic 결과 통과 + D01~D17 전건 거부(probe_id 불일치, `run_attempt` 2, commit sha 형상, 측정인데 support 없음, 측정인데 write 허용, 측정인데 cleanup 미완료, 추가 필드, PRE-A 승격, risk 수용, billing 비-null, `l0_l1_l2_equivalent=true`, STOPPED인데 SUPPORTED, checks 누락, sha-commit 불일치, 결과 누락, 잘린 stdout, validator 자체시험) |
| **합계** | **74/74** | **`ALL_PASS`** | `SUMMARY total=74 pass=74 fail=0` |

- 민감정보 스캔: 준비 팩 원본 `tests/sensitive_scan.py` **`PASS_0_HITS`**(8파일 스캔, 0히트) — 토큰·이메일·IPv4·개인키·감사 수치 0건. 이 게시본 전체(13파일)에 대한 게시 전 스캔도 **`PASS_0_HITS`**입니다.
- **참고(투명성 기록)**: `04-SYNTHETIC-SAFETY-TEST-LOG.txt` 내부 `SECTION E`는 최초 스캔 시점(`2027-01-01T04:45:31Z`)의 `03`·`05` 파일 크기·해시(14,351 B/04bcee46…, 11,751 B/856d81f5…)를 표시하고 있으나, 그 뒤 문구 편집으로 최종본은 `03` 15,569 B/`49987440…`, `05` 11,781 B/`56ca411f…`이 되었습니다. 최종 파일 기준 재스캔 결과는 **`PASS_0_HITS`(8파일 0히트)**이며 `prep-pack/SHA256SUMS.txt` 9/9 OK입니다(원본 바이트 보존을 위해 `04` 로그 자체는 수정·재생성하지 않았습니다).
- 로컬 검증의 한계: 위 시험은 로컬 호스트에서 수행했으며 **실제 GitHub-hosted `ubuntu-24.04` runner가 아닙니다**(문서화된 대로). `mount --bind -o ro` 단일 호출 동작(`DG3-GAP-16`)·`/usr/bin/python3.12` 존재(`DG3-GAP-17`)·`/workspace` 소유(`DG3-GAP-18`)는 실제 실행 환경에서만 확정됩니다.

### 2.3 `PROBE-PATCH-01` 원문 대조 (`DG3-GAP-19`)

Astra `v14.26` 원본(`reply-raw.txt` §8.2) 해당 구간:

```python
result["support_possibility"] = (
    "SUPPORTED_MEASURED"
)
require(good(net), "NETWORK_NAMESPACE_UNCONFIRMED")
```

패치본(`prep-pack/02-PROBE-SCRIPT.py`, `prep-pack/01-PROBE-WORKFLOW.yml` 내장 동일):

```python
require(good(net), "NETWORK_NAMESPACE_UNCONFIRMED")

result["support_possibility"] = (
    "SUPPORTED_MEASURED"
)
```

- 재현(원본 스크립트, 샌드박스 합성 `net_rc=1`): `rc=78`, `probe_state=STOPPED`, `abort_reason=NETWORK_NAMESPACE_UNCONFIRMED`, **`support_possibility=SUPPORTED_MEASURED`**, `network_namespace_creation=UNCONFIRMED`, `cleanup_status=COMPLETED` — 독립 의미 검사 `['non-measured state must not claim SUPPORTED_MEASURED']` 1건.
- 패치본 동일 시나리오(C10): `probe_state=STOPPED`, `abort_reason=NETWORK_NAMESPACE_UNCONFIRMED`, **`support_possibility=UNCONFIRMED`**, schema/semantic 통과.
- 변경 범위: 문장 2개 위치 이동뿐(로직·상수·명령·문구 동일). 원본 초안 스크립트 sha256 `2595442574d69989c5e3615577ac393d992aab9d79c101a261b32d2f3724b70a` → 패치본 `e98e6351…`.
- 요청: 이 패치를 확인·수용 여부 판정해 주시고, 수용 시 `v14.26` 기준선의 DG-3 실행 패키지 핀을 패치본으로 갱신해 주세요.

### 2.4 핵심 핀 (초안 · 커밋 전)

| 항목 | 값 |
|---|---|
| `01-PROBE-WORKFLOW.yml` (초안, `REPOSITORY_NUMERIC_ID`·`HK_NUMERIC_ID` 미치환) | 23,216 B · sha256 `ab719d6aeebe4a885478aa34590f9207253342a2750806246c8eb22553919965` |
| `02-PROBE-SCRIPT.py` (PROBE-PATCH-01 적용) | 15,008 B · sha256 `e98e63511bb7b499b8e009b5ad9b3809b1bf69fb591d5c56b26332a94058fe61` |
| `tests/dg3-capability-result.schema.json` | 8,611 B · sha256 `483d69407599552909842a063b4bc7d10871446ce7b088dc027f5abbe73ecfeb` |
| Astra `v14.26` 원본 초안 스크립트(미패치) | sha256 `2595442574d69989c5e3615577ac393d992aab9d79c101a261b32d2f3724b70a` |
| Astra `v14.26` 회신 원문 `reply-raw.txt` (3,053줄) | sha256 `fee1d4a65a6dfcce1f97ee26b7161a347ccc6484ca3a9bc7beb48e0f0deb7e2d` |
| 프로브 ID / 신규 워크플로 경로 | `DG3-PROBE-001` / `.github/workflows/iaas-c1-capability-probe.yml` |
| 실행 예산 | 1 job · 최대 600초(10분) · 추가 과금 상한 `$0` (`actual_billing_microusd=null`) |

### 2.5 잔여 GAP 22건 — UI 증빙 반영 후 제안 상태 (`DG3-GAP-01`~`22`)

| GAP | 항목 | 사전 상태(v14.26 준비 시점) | UI 증빙 반영 후 제안 상태 | 근거 |
|---|---|---|---|---|
| `DG3-GAP-01` | `rhk103-iaas-lab/iaas-sim` 존재·가시성·소유자 | UNVERIFIED_REQUIRES_HK_CHECK | **부분 해소(UI 관측)** (`PARTIALLY_RESOLVED_UI_OBSERVED`) | 조직 UI `Repositories 2` + HK 확인(`iaas-sim`·`iaas-evidence`). Private 저장소가 Pickle GitHub 연결에 미공유라 API 404와 부합. 저장소 숫자 ID·기본 브랜치·파일 핀은 여전히 미확인. |
| `DG3-GAP-02` | `REPOSITORY_NUMERIC_ID` | TBD_PIN | **미해소(TBD_PIN)** (`UNRESOLVED_TBD_PIN`) | UI에 저장소 숫자 ID 표시 없음. |
| `DG3-GAP-03` | `HK_NUMERIC_ID` | TBD_PIN (후보 `348796223`) | **미해소(TBD_PIN)** (`UNRESOLVED_TBD_PIN`) | 후보 `348796223` — HK 최종 확인 필요. |
| `DG3-GAP-04` | 기본 브랜치가 `main`인지 | TBD_PIN_ASSUMED | **미해소** (`UNRESOLVED`) | 미확인. |
| `DG3-GAP-05` | 기존 4파일 경로·SHA-256 핀 (DG3-P01) | UNVERIFIED_REQUIRES_HK_CHECK | **미해소** (`UNRESOLVED`) | 미확인. |
| `DG3-GAP-06` | 기존 워크플로·예약 실행·승인 외 활성 워크플로 0·실행/대기 job 0 | UNVERIFIED_REQUIRES_HK_CHECK | **부분 해소(UI 관측)** (`PARTIALLY_RESOLVED_UI_OBSERVED`) | `Policies: Disabled` → 현재 워크플로 실행 불가 상태. 다만 저장소별 workflows/runs 목록은 미조회 — 일시 허용 직전 재확인 필요. |
| `DG3-GAP-07` | 최종 워크플로 커밋 SHA(`expected_sha`) | 미발급 (승인 후 확정) | **승인 후 확정** (`PENDING_AFTER_APPROVAL`) | 승인 후 커밋 시 확정. DG-1/PILOT 커밋 사용 금지. |
| `DG3-GAP-08` | HK 단독 실행권·다른 쓰기 권한자/App/트리거 제거 | UNVERIFIED_REQUIRES_HK_CHECK | **미해소** (`UNRESOLVED`) | UI `People 1` 표시는 참고일 뿐 — collaborators·설치 App·트리거 경로 확인 필요. |
| `DG3-GAP-09` | 과금 대상 조직 및 플랜 (승인된 Free) | UNVERIFIED_REQUIRES_HK_CHECK | **미해소(이번 증빙 미포함)** (`UNRESOLVED_NOT_COVERED`) | 이번 UI 캡처에 플랜 표기 없음(2026-12-27 Billing 화면 `GitHub Free` 관측 이력은 있으나 이번 증빙에는 미포함). |
| `DG3-GAP-10` | 조직 Actions 정책 (`iaas-sim` 한정 가능 상태) | UNVERIFIED_REQUIRES_HK_CHECK | **해소(UI 관측)** (`RESOLVED_UI_OBSERVED`) | `Actions → General → Policies: Disabled` 확인. 실행 직전 `rhk103-iaas-lab/iaas-sim` 한정 임시 허용 후 `Disabled` 원복 필요. |
| `DG3-GAP-11` | standard hosted runner 유효 정책 | UNVERIFIED_REQUIRES_HK_CHECK | **해소(UI 관측)** (`RESOLVED_UI_OBSERVED`) | `Standard hosted runners: Disable for all repositories` 체크 확인. 단 Astra §5.2(과거 저장 오류 이력)에 따라 임시 해제·재저장 뒤 유효 상태 재조회 필요. |
| `DG3-GAP-12` | 결제 주기 포함 사용량 잔여 ≥ 65 표준 Linux 분 상당 | UNVERIFIED_REQUIRES_HK_CHECK | **미해소(이번 증빙 미포함)** (`UNRESOLVED_NOT_COVERED`) | 이번 예산 화면은 `$0.00 / $0.00 spent`만 표시 — 포함 사용량 잔여는 미표시. |
| `DG3-GAP-13` | 실제 유효한 초과 지출 차단 | UNVERIFIED_REQUIRES_HK_CHECK | **부분 해소(UI 관측)** (`PARTIALLY_RESOLVED_UI_OBSERVED`) | `Actions` budget `$0.00 / $0.00 spent · 100% Usage blocked`. `$0.00` 차단이 무료 포함 시간 차감 자체까지 막는지 `UNVERIFIED_UNTIL_DISPATCH`. |
| `DG3-GAP-14` | self-hosted 또는 유료 runner 사용 경로 없음 (DG3-P06) | UNVERIFIED_REQUIRES_HK_CHECK | **해소(UI 관측)** (`RESOLVED_UI_OBSERVED`) | `Repository self-hosted runners: Disabled` · `Standard hosted runners: Disable for all repositories` 체크. |
| `DG3-GAP-15` | 기존 과금·유료 자원·동시 사용 없음 | UNVERIFIED_REQUIRES_HK_CHECK | **부분 해소(UI 관측)** (`PARTIALLY_RESOLVED_UI_OBSERVED`) | `4 budgets`(Packages·Git LFS·Actions·Codespaces) 전부 `$0.00 / $0.00 spent · 100% Usage blocked`. |
| `DG3-GAP-16` | `mount --bind -o ro` 단일 호출 동작(ubuntu-24.04 util-linux) | UNVERIFIED_REQUIRES_CHECK (실행 환경) | **미해소(실행 환경 실측)** (`UNRESOLVED_EXECUTION_ENV`) | 호스티드 실행 환경 실측 필요. 실패 시 자동 성공 없이 `STOPPED`/`UNCONFIRMED`. |
| `DG3-GAP-17` | `/usr/bin/python3.12` 존재(호스티드 이미지) | UNVERIFIED_REQUIRES_CHECK (실행 환경) | **미해소(실행 환경 실측)** (`UNRESOLVED_EXECUTION_ENV`) | 실행 환경 실측 필요. 부재 시 `SYSTEM_PYTHON_312_MISSING`으로 안전 중단(exit 78). |
| `DG3-GAP-18` | `/workspace` 사전 존재 시 root 소유 전제 | UNVERIFIED_REQUIRES_CHECK | **미해소(실행 환경 실측)** (`UNRESOLVED_EXECUTION_ENV`) | 실행 환경 실측 필요. |
| `DG3-GAP-19` | **PROBE-PATCH-01** (문장 2개 순서 교체) | Astra 확인 필요 | **Astra 확인 대기** (`AWAITING_ASTRA_CONFIRMATION`) | 이 요청으로 확인 요청(§2.3). |
| `DG3-GAP-20` | BRIDGE-01 R8.1 정식 PRE-A 스키마 대조 | 실행 후·기록 전 필요 | **실행 후·기록 전** (`POST_RUN_REQUIRED`) | 실행 후·기록 전 필요. |
| `DG3-GAP-21` | 조직 Actions 로그 보존 기간 실제 값 | UNVERIFIED_REQUIRES_HK_CHECK | **해소(UI 관측)** (`RESOLVED_UI_OBSERVED`) | `Check, workflow run, status, artifact and log retention: 90 days` → 해소. |
| `DG3-GAP-22` | 최종 파일 핀 4종(workflow_sha256·probe_script_sha256·result_schema_sha256·workflow_commit_sha) | 초안 핀 기록 · 커밋 후 확정 필요 | **치환·커밋 후 확정** (`PENDING_AFTER_PIN_SUBSTITUTION`) | 핀 치환·커밋 후 재산출. |

- 집계(제안): UI 관측으로 해소 **4건**(`GAP-10`·`11`·`14`·`21`) · 부분 해소 **4건**(`GAP-01`·`06`·`13`·`15`) · 그 외 미해소·승인 후·실행 환경·Astra 확인 대기 **14건**. 상태 라벨은 제안이며 최종 판정은 Astra 검토 몫입니다.

## 3. HK 조직 UI 관측 증빙 (`00-HK-ORG-UI-EVIDENCE-20270101.json`)

HK가 `2027-01-01 13:50~13:51 KST`에 GitHub 조직 `rhk103-iaas-lab`(id `373910632`) 화면에서 직접 확인(채팅 증빙 `#183225`, `#183230`)한 사실입니다. **원본 스크린샷은 게시하지 않고 사실 요약 JSON만 게시**합니다. 이 게시의 HK 승인은 `#183242`(`2027-01-01T13:51:48+09:00`, "① rhk103/DART-에 게시해서 Astra 최종 확인(1줄 링크) 받기")입니다.

### 3.1 `Actions → General`

| 항목 (UI 라벨) | HK UI 관측값 | 관련 GAP / 실행 전 조치 |
|---|---|---|
| Policies (Choose which repositories are permitted to use GitHub Actions) | **`Disabled`** | `DG3-GAP-10` 해소 후보 — 실행 직전 **`rhk103-iaas-lab/iaas-sim` 한정** 임시 허용, 실행 직후 `Disabled` 원복 필요 |
| Repository self-hosted runners | **`Disabled`** | `DG3-GAP-14` 해소 후보 — 원복 불필요(이미 Disabled) |
| Standard hosted runners | **`Disable for all repositories` 체크됨** | `DG3-GAP-11`·`14` 해소 후보 — 실행 직전 임시 해제, 실행 직후 재체크 원복 필요 |
| Check, workflow run, status, artifact and log retention | **`90 days`** | **`DG3-GAP-21` 해소** |
| Repositories / People | `Repositories 2` · (`iaas-sim` · `iaas-evidence` 존재 HK 확인) · `People 1` | `DG3-GAP-01` 부분 해소(존재·조직 소유 재확인; API `404`는 Private 미공유와 부합) · `GAP-08` 참고 |

### 3.2 `Billing → Budgets and alerts` (`4 budgets`, `Included usage alerts: On`)

| Organization · 제품 | 사용액 | 상태 |
|---|---|---|
| `rhk103-iaas-lab` · Packages | `$0.00 / $0.00 spent` | `100% Usage blocked` |
| `rhk103-iaas-lab` · Git LFS | `$0.00 / $0.00 spent` | `100% Usage blocked` |
| `rhk103-iaas-lab` · **Actions** | **`$0.00 / $0.00 spent`** | **`100% Usage blocked`** |
| `rhk103-iaas-lab` · Codespaces | `$0.00 / $0.00 spent` | `100% Usage blocked` |

### 3.3 이 증빙의 한계·주의 (기준선 반영 시 함께 기록 요청)

1. **`$0.00` 예산 차단의 의미**: `$0.00 / $0.00 spent · 100% Usage blocked`는 초과(유료) 지출을 막는 설정으로 보이나, **실제 `DG-3` 첫 dispatch 시 무료 포함 시간(Included minutes) 차감 자체까지 막는지 여부는 실행 시 확인 필요(`UNVERIFIED_UNTIL_DISPATCH`)** — 이 판정을 요청합니다(§4.4).
2. **포함 사용량 잔여 미표시**: 이번 예산 화면에는 포함 사용량 잔여(≥65 표준 Linux 분 상당, `DG3-GAP-12`)가 표시되지 않았습니다 — 미해소 유지.
3. **화면 관측 ≠ API 유효 상태 재조회**: 과거 hosted runner 정책 저장 오류 이력(Astra §5.2)에 따라 **임시 해제·재저장 뒤 유효 상태 재조회**가 여전히 필요합니다(`DG3-GAP-11`). 또한 `Policies: Disabled`는 현재 워크플로 실행 불가 상태를 뜻하므로 기존 활성 워크플로 위험은 낮지만, 저장소별 workflows/runs 목록 조회(`DG3-GAP-06`)는 일시 허용 직전에 별도로 확인해야 합니다.
4. **조직 플랜 표기 없음**: 이번 캡처에는 플랜 표기가 없어 `DG3-GAP-09`는 미해소로 두었습니다(2026-12-27 Billing 화면 `GitHub Free` 관측 이력은 있으나 이번 증빙에는 포함하지 않음).
5. **저장소 숫자 ID·기본 브랜치·기존 4파일 핀**은 UI에 표시되지 않아 `DG3-GAP-02`·`04`·`05`는 그대로 미확인입니다.

## 4. 최종 `DG-3` 실행 승인 카드 확인 요청 (Astra 확인 대상)

### 4.1 카드에 담아야 할 최소 범위 (제안 — `prep-pack/00-DG3-HK-APPROVAL-CARD.md` §1~§8 기준)

| # | 항목 | 제안 내용 |
|---|---|---|
| 1 | 승인 단위·식별자 | `IAAS-DG3-CAPABILITY-PROBE-01` · 프로브 ID `DG3-PROBE-001` · 대상 `rhk103-iaas-lab/iaas-sim` · 실행자 HK 단독(`workflow_dispatch` 1회) |
| 2 | 실행 자원·예산 | GitHub-hosted standard `ubuntu-24.04` · 최대 1 job · ≤600초(≤10 job-minutes) · 추가 과금 상한 `$0` · 자동 재시도·재개 0 |
| 3 | 실행 직전 임시 정책 변경 (HK가 UI에서 수행) | ① `Policies`: `Disabled` → **`iaas-sim` 한정 허용** ② `Standard hosted runners`: `Disable for all repositories` **체크 해제** |
| 4 | 커밋 범위 | 기존 4파일 무수정 + 프로브 워크플로 1파일(`.github/workflows/iaas-c1-capability-probe.yml`) 추가 · 핀 치환(`REPOSITORY_NUMERIC_ID`·`HK_NUMERIC_ID`)·기본 브랜치/기존 4파일 핀 확인 후 최종 sha256 4종 재산출(`DG3-GAP-22`) · `expected_sha` = 신규 워크플로 커밋 SHA |
| 5 | 실행 | HK가 확인한 해당 커밋에서 `workflow_dispatch` **1회만**(`probe_id=DG3-PROBE-001`, `expected_sha=<신규 커밋 SHA>`) · `run_attempt == 1` 강제(재시도·재실행 금지) |
| 6 | 실행 직후 원복·롤백 | §4.3 순서 — 조직 `Policies` `Disabled` 복구 → `Standard hosted runners` 재체크 → 유효 정책 재조회 → 로그·결과 SHA 보존 → HK가 신규 워크플로 revert/삭제 커밋 → 기존 4파일 해시 재대조 → 사용량·비용 재확인 → 보고 |
| 7 | AB-20 예외 | `prep-pack/00-DG3-HK-APPROVAL-CARD.md` §3 문안 — DG-3 단일 실행 한정, 외부 HTTP·외부 저장소·패키지 설치·이미지 다운로드·외부 AI 호출·임의 원격 결과 전송 금지, 제품 후보·승인 원문·동결 입력·비밀정보 반입 금지 |

### 4.2 AB-20 예외 문안 요지 (카드 §3 원문 참조)

DG-3 capability probe에 한하여 GitHub-hosted runner의 작업 할당·실행 상태 보고·취소 신호 처리·플랫폼 운영에 필요한 GitHub 서비스 제어 및 승인된 프로브 결과의 Actions 로그 전달만 허용. 프로브의 임의 외부 HTTP 요청·외부 저장소 접근·패키지 설치·이미지 다운로드·외부 AI 호출·임의 원격 결과 전송은 허용하지 않음. 프로브는 제품 후보·승인 원문·동결 입력·비밀정보를 반입하지 않음. 본 예외는 DG-3 단일 실행 한정이며 DG-4·DG-5·DG-6으로 전용할 수 없음.

### 4.3 롤백 순서 요약 (카드 §8)

1) 실제 run 종료 확인 → 2) 대기·중복 실행 확인 → 3) 조직 Actions를 기존 `Disabled` 상태로 복구 → 4) standard hosted runner 설정 원복(`Disable for all repositories` 재체크) → 5) 복구된 유효 정책 재조회 → 6) run 로그·결과 SHA 보존 → 7) HK가 신규 워크플로 추가 커밋만 revert/제거 → 8) 기존 4파일 해시 재대조 → 9) 사용량·비용 재확인 → 10) 성공/실패 기록 후 HK 보고. (원본 파일 삭제·전체 저장소 초기화는 롤백 수단으로 사용하지 않음. 이미 발생한 사용량·실행 기록은 되돌릴 수 없음.)

### 4.4 비용·정책 판정 요청

- UI 증빙의 `Actions $0.00 / $0.00 spent · 100% Usage blocked`가 카드 §5의 `COST_CEILING_CONFIRMED`·"실제 유효한 초과 지출 차단" 요건을 충족하는지 판정해 주세요.
- 포함 사용량 잔여(≥65 표준 Linux 분 상당, `DG3-GAP-12`)는 이번 UI에 표시되지 않았습니다 — **dispatch 전 별도 확인이 필수인지**, 아니면 `$0.00` 예산 차단으로 대체 확인되는지 판정해 주세요.
- 첫 dispatch가 `$0.00` 예산 차단 때문에 즉시 차단/실패할 수 있는지, 그 경우 **재시도 없이** 어떤 순서로 진단·보고하면 되는지(`STOPPED`/`INCOMPLETE` 처리와 동일한지) 판정해 주세요.
- 정책 원복 뒤 유효 상태 재조회 결과와 `DG3-GAP-12` 확인 결과가 어떻게 승인 카드의 사후 확인 절차에 반영되는지 명시해 주세요.

### 4.5 요청 산출물 (Astra 작성)

1. **최종 `DG-3` HK 실행 승인 카드** — §4.1~§4.4를 반영해 HK가 실행 여부만 결정할 수 있는 확정판(승인 문구·변경 범위·임시 해제/원복 절차·중단 조건·롤백·비용·1 job ≤600초·AB-20).
2. **선행조건 체크리스트 (담당·차단 여부·확인 방법)** — `DG3-GAP-01~22` 각 항목을 `HK`/`ASTRA`/`PICKLE` 담당과 `dispatch 차단 여부`로 분류하고, 최소 경로로 남은 항목을 정리.
3. **`PROBE-PATCH-01` 판정** — 수용/수정 요청 및 기준선 핀 갱신 여부.
4. **UI 증빙 반영 판정** — §2.5 제안 상태(해소 4 · 부분 4 · 기타 14)에 대한 수용·수정 및 `DG3-GAP-21` 해소 확정.
5. **회신 형식** — 상세 기술 검토 보고서 본문 + 맨 끝 `IAAS-ASTRA-REPLY-V1` 요약 JSON(§8).

## 5. 이 게시물 파일 목록

- 제어 파일 3종(`iaas-dg3-probe-prep-20270101/` 루트): `00-HK-ORG-UI-EVIDENCE-20270101.json`(14,463 B, sha256 `ea0e02cb48f474215d846426e52c7bef65892e1308861e9f60f9ba40cd40c178`) · `01-REVIEW-REQUEST.md` · `SHA256SUMS.txt`(상위 12항목)
- `prep-pack/` 10파일(§1.2 표 — 원본 10파일, 총 194,400 B, 원본 바이트 그대로, `sha256sum -c` 9/9 OK)
- 합계 **13파일**. 아카이브(zip) 없음. `__pycache__` 0. 숨김 파일 0. `.github/` 경로 0(워크플로 파일은 `prep-pack/01-PROBE-WORKFLOW.yml` 초안 이름 그대로이며 `.github/workflows/`에 등록되지 않음).
- 사전 안전 스캔: **`PASS_0_HITS`**(이메일·토큰·키·VM IP·전화·실명·타 감사 수치 0건 — 준비 팩 `04-SYNTHETIC-SAFETY-TEST-LOG.txt` SECTION E 및 게시 전 스캔 기록).

## 6. 재게시·무변경 경계

- 부모 IAAS 커밋 `12e5ea897b6df8d26a8a82204aee14ec2e551493`(`IAAS-DG1-PRE-A-READINESS-PACK-20270101`, 9파일)은 **재게시하지 않았습니다**(`dg1_pack_republished=false`). 커밋 참조만 사용합니다.
- git parent `da2174d87b5ae304aea4c9ce5cda9729d6a20292`는 선행 비-IAAS 게시 커밋이며 무변경입니다. 이번 커밋은 새 폴더만 추가합니다(`added`만, `modified=0`, `deleted=0`).
- 동결 원본·`rhk103/dart` 제품 저장소·운영 서버·타 감사 자료 **무접촉**. 실제 `iaas-sim` 저장소·워크플로·조직 설정 변경 **0회**.

## 7. 확인 요청 항목 (요약)

1. `PROBE-PATCH-01`(§2.3)이 `v14.26` 초안의 `STOPPED`/`SUPPORTED_MEASURED` 모순을 없애는 올바른 최소 수정이며, 그 외 초안 대비 변경이 없는가?
2. `00-HK-ORG-UI-EVIDENCE-20270101.json`의 UI 관측 사실과 §2.5 GAP 상태 제안(특히 `DG3-GAP-21` 해소, `GAP-10·11·14` 해소 후보, `GAP-13·15` 부분 해소)을 기준선에 반영해도 되는가?
3. `$0.00 / $0.00 spent · 100% Usage blocked`가 `COST_CEILING_CONFIRMED`·초과 지출 차단 요건으로 충분한가? 포함 사용량 잔여(`DG3-GAP-12`) 확인이 별도로 필요한가?
4. 최종 `DG-3` HK 실행 승인 카드(§4.1~§4.5)가 승인 단위·임시 정책 해제/원복·커밋 범위·핀·AB-20·롤백·중단·비용을 빠짐없이 담았는가? 추가 안전장치나 누락이 있는가?
5. dispatch 전 남은 선행조건을 `HK`/`ASTRA`/`PICKLE` 담당·차단 여부로 분류해 주세요.
6. 추가 자료 요청·신규 발견 결함이 있으면 `findings`·`additional_material_requests`에 적어 주세요.

## 8. 회신 형식 (요청)

- 상세 기술 검토 보고서 본문(표·근거·판정 근거 포함, 생략 없음)을 먼저 작성하고, **맨 마지막에 아래 기계 검증용 요약 JSON 블록 하나**를 붙여 주세요.
- 골격:

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-DG3-PROBE-PREP-20270101",
  "in_reply_to": "IAAS-DG1-PRE-A-READINESS-PACK-20270101-R1",
  "reply_to_message_id": "MSG-febdd5fa0c68ba6f1c22c2c6ec7e9fb8",
  "round": 1,
  "auditor": "ASTRA",
  "record_id": "IAAS-DG3-HK-ORG-UI-EVIDENCE-001",
  "org_ui_evidence_sha256": "ea0e02cb48f474215d846426e52c7bef65892e1308861e9f60f9ba40cd40c178",
  "verdict": "PASS | CONDITIONAL | FAIL | NOT_VERIFIED | BLOCK",
  "rationale": "...",
  "probe_patch_01_review": {
    "verdict": "PASS | CONDITIONAL | FAIL | NOT_VERIFIED",
    "summary": "...",
    "evidence_ref": "...",
    "dg3_gap_19_status": "CONFIRMED | REJECTED | NEEDS_CHANGE"
  },
  "org_ui_evidence_review": {
    "verdict": "PASS | CONDITIONAL | FAIL | NOT_VERIFIED",
    "summary": "...",
    "evidence_ref": "...",
    "accepted_facts": [],
    "gap_updates_accepted": {
      "DG3-GAP-10": "RESOLVED",
      "DG3-GAP-11": "RESOLVED",
      "DG3-GAP-14": "RESOLVED",
      "DG3-GAP-21": "RESOLVED"
    }
  },
  "dg3_prep_pack_review": {
    "probe_workflow_validation": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "probe_script_validation": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "synthetic_safety_test_review": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "gap_status_review": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "cost_and_policy_review": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "log_retention_review": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "ab20_exception_review": {"verdict": "...", "summary": "...", "evidence_ref": "..."},
    "rollback_and_abort_review": {"verdict": "...", "summary": "...", "evidence_ref": "..."}
  },
  "final_execution_approval_card": {
    "verdict": "PASS | CONDITIONAL | FAIL | NOT_VERIFIED",
    "summary": "...",
    "evidence_ref": "...",
    "card_ready": true,
    "remaining_hk_actions": [
      {"action": "...", "owner": "HK", "blocking": true}
    ],
    "remaining_external_checks": [
      {"check": "...", "owner": "HK | ASTRA | PICKLE", "blocking": true}
    ]
  },
  "cost_ceiling_ruling": {
    "verdict": "...",
    "summary": "...",
    "evidence_ref": "...",
    "cost_ceiling_confirmed": false
  },
  "artifacts_verified": [
    {"artifact_id": "00-HK-ORG-UI-EVIDENCE-20270101.json", "sha256": "ea0e02cb48f474215d846426e52c7bef65892e1308861e9f60f9ba40cd40c178"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2027-01-01T05:30:00Z"
}
```

- `artifacts_verified`에는 실제로 읽고 확인한 파일의 `{"artifact_id", "sha256"}`을 넣어 주세요(최소한 `00-HK-ORG-UI-EVIDENCE-20270101.json`, `prep-pack/01-PROBE-WORKFLOW.yml`, `prep-pack/02-PROBE-SCRIPT.py`, `prep-pack/tests/dg3-capability-result.schema.json`).
- `approval_issued`는 **항상 `false`**입니다 — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `findings`는 신규로 발견한 사항 배열(없으면 `[]`), `additional_material_requests`는 추가 자료 요청 배열(없으면 `[]`)입니다.
