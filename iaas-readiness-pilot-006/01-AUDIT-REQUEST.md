# 01 — IAAS 실제 독립 실행 준비 (`READY-01~10`) 독립 기술 검토 요청서 (`IAAS-READINESS-PILOT-006`)

- 케이스 ID: `IAAS-READINESS-PILOT-006` · 단계: **Phase 6 / `IAAS-INDEPENDENT-EXECUTION-READINESS-01` 독립 기술 검토(새 검토 스레드 round 1)** — `READY-01~10` 19파일 독립 검토 의견 요청
- 검토 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01` (상시 연동 승인 `IAAS-EARLY-INTEROP-L1-PILOT-001` 범위 내) · 최종 승인자: `HK`(단독) · **`approval_issued: false`** · **`d03_isolated: true`** · **`real_regression_663_executed: 0`**
- 부모 케이스/커밋: `IAAS-EL-R1-CB-FINAL-PILOT-005` / `0df78421d324a030a3c20a1e894d6d75eac152b5` (round 5, **`PASS`** — 실행 제어 계층 합성 개발 단계 기술 종결 권고 · 회신 원문 SHA-256 `30919120c2a42c439f4ed001d262e439b8c95e642a46107cc0be668692c052d7`)
- **이 요청은 실행 제어 계층 재감사 스레드(round 1~5, round 5 PASS로 종결)의 연장 라운드가 아닙니다.** `IAAS-INDEPENDENT-EXECUTION-READINESS-01`이라는 **새 검토 단위(round 1)** 에 대한 독립 기술 검토 요청입니다. 실행 제어 계층 자체의 재감사를 요청하는 것이 아닙니다.
- 승인 참조: HK `#176057`(완료 시 자동 게시 지시) · HK 입력 카드 응답(2026-12-29 08:30:51 KST — `IAAS-INDEPENDENT-EXECUTION-READINESS-01` READY-01~10 착수, 완료 시 `rhk103/DART-` 자동 게시)
- 생성: 2026-12-29T00:03:35Z · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 중계: `HK`
- `message_id`: `MSG-d0d32481121cab378361c1ee915379dc` (`00-CASE-MANIFEST.json`의 `message_id`와 동일)
- 이 폴더의 `readiness/` 19파일은 **바이트 그대로의 원본(동결)** 입니다(`readiness/SHA256SUMS.txt` 18/18 OK). 승인 발급은 하지 않으며, **검토 의견만** 회신해 주세요.
- 이 게시물은 **IAAS 전용**입니다(`D-03` 감사 폴더·산출물과 무관·미혼합, `d03_isolated: true`).
- 이 폴더를 추가하는 커밋의 부모는 `0df78421d324a030a3c20a1e894d6d75eac152b5`(직전 IAAS 게시 `IAAS-EL-R1-CB-FINAL-PILOT-005` 커밋 = 현재 `main` HEAD)이며, 부모 케이스(`IAAS-EL-R1-CB-FINAL-PILOT-005`)의 폴더 `iaas-el-r1-cb-final-pilot-005/`와 `d03-*` 폴더들은 수정하지 않습니다.

## 0. 목적과 회신 요청 (요약)

1. `IAAS-INDEPENDENT-EXECUTION-READINESS-01`의 **`READY-01~10`** 산출물이 각 과제의 요구를 실제로 충족하고 내부 일관성이 있는지, 기준선 수치·해시 핀·코드 경로·합성 검증 기록을 기준으로 독립 검토해 주세요.
2. 특히 아래 **6가지 핵심 검토 항목**을 중점 확인해 주세요: ① **361파일 · 26파일** 기준선의 실측 신뢰성과 핀 일치(READY-01·07), ② **`L0+L1+L2` vs `L3`** 읽기 전용 보호 계층 — 이 컨테이너의 L3 불가 실측과 L0+L1+L2 조합으로 `ELR1-F07-G1`을 확정할 수 있는지에 대한 기술 의견(READY-03), ③ **E2E 109-ID 래퍼 초안**의 동결 원본 무수정 계약·readback 보존·합성 검증의 충분성(READY-05·06), ④ **게이트 `PRE/IN/POST` 분리**의 순환 차단 타당성(READY-09), ⑤ **`EXEC-02-R1` 승인 후보 초안**의 일관성과 승인 기록 아님 확인(READY-10), ⑥ 실행자·원장 경계·전용 경로·환경 실측의 정직성(READY-02·04·08).
3. **회신 형식**: 기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라. 요약 JSON 블록에는 `ready_assessment`(`READY-01~10` 10항목)와 `focus_reviews`(6개 핵심 검토 항목)를 포함해 주세요. 전체 형식은 이 문서 맨 끝 **「회신 형식 (요청)」** 절에 있습니다.

이 요청은 **독립 기술 검토 의견 수집**용입니다. 승인 발급, 실제 제품 663건 실행, 운영 권한 확대, 게이트 상태 승격은 요청 범위가 아닙니다. 이 준비 단계 산출물은 **실제 실행 권한이 아니며**, 실제 제품 `663건`은 `NOT_RUN`(실행 0회), `ELR1-F07-G1~G5`·`TR-GATE-01~05`는 전부 `UNCONFIRMED`(0/5)입니다. `EXEC-02-R1`은 승인 후보 초안(`NOT_READY / BLOCKED`, `approval_issued: false`)입니다.

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다. `00-CASE-MANIFEST.json`의 `files[]`에도 파일별 `raw_url`과 `sha256`이 들어 있습니다.

### 1.1 먼저 읽을 제어 파일

| 파일 | raw URL |
|---|---|
| `00-CASE-MANIFEST.json` (매니페스트) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-pilot-006/00-CASE-MANIFEST.json` |
| `01-AUDIT-REQUEST.md` (이 문서) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-pilot-006/01-AUDIT-REQUEST.md` |
| `SHA256SUMS.txt` (전체 21파일 체크섬, 자기 제외 비순환) | `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-pilot-006/SHA256SUMS.txt` |

### 1.2 `readiness/` — `IAAS-INDEPENDENT-EXECUTION-READINESS-01` 19파일 (원본 그대로, 369,197B)

raw URL 템플릿: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-readiness-pilot-006/readiness/<파일명>`

| 파일 | 바이트 | SHA-256 | 역할 |
|---|---:|---|---|
| `readiness/00-READINESS-01-REPORT.md` | 16,134 | `f45026845033efef5a2957e5c2f1f554cf2d6133c04208f866e339e6a620750b` | 상세 준비 보고서 (READY-01~10 요약·근거·hk 결정 7건·경계·claim boundary) |
| `readiness/SHA256SUMS.txt` | 1,746 | `dd5e3285941875ffd04abc853c44038bc7c2a7011741cd7c5af64c40d4046e18` | readiness 18파일 체크섬 목록 (자기 제외, 비순환, 18/18 OK) |
| `readiness/e2e_109_collector_spec.md` | 11,349 | `33f335e8cc79fe0d77da31582b8c42d127373dc6d22c09c9f8629be6a75e5149` | READY-05: E2E v0.1.2 상세 109-ID 수집 계약 사양 (후보 A/B 비교·후보 B 래퍼 계약) |
| `readiness/e2e_109_collector_wrapper.draft.py` | 26,208 | `10dd8ed94a3a994223ada5357fd91fb41634bdbd570da1de3c17b35c1e20767c` | READY-05: E2E 후보 B 경로치환 래퍼 초안 (DRAFT·미승인·합성 픽스처 검증 전용) |
| `readiness/e2e_109_expected_ids.json` | 13,665 | `5d19a8f0c7511ae8a1c6b60355bba63a51b28056169c79e9b1076f96a3a3ebfc` | READY-05: 109 기대 ID 목록·핀·비교 (24+52+33, 순서 89개 상이 기록) |
| `readiness/e2e_collector_synthetic_validation.json` | 10,295 | `84abeba20351798e08ff55a8c08f2a07cca323628b2e52362aef7fcd136838eb` | READY-05: 합성 4-ID 픽스처 기계장치 검증 결과 (product_e2e_executed=false) |
| `readiness/legacy-26-dependencies.json` | 14,602 | `fb583c52ba61a61f34ce4cf772eec3f7e19cec5a5d1ae03b7183a9945c98f9ba` | READY-07: 이전 의존성 26파일 인벤토리·핀·참조 코드 위치·보호 제안 |
| `readiness/preserved-361-baseline.json` | 166,833 | `7164c3d8f4bb9999d351f95b4dbe0063811214333001843be002fc9054333de9` | READY-01: 361파일 기준선 (파일별 SHA-256·크기·그룹 핀·전후 비교·회신 원문 보존) |
| `readiness/readonly_precheck.py` | 16,851 | `5b853875a64afa21b988b673c07407e3778841a431d19bc358096a0454680664` | READY-03: 비파괴 사전점검 스크립트 (361+26 해시 재산출·퍼미션 스캔·가용성 프로브) |
| `readiness/ready-01-10-matrix.json` | 11,826 | `9efce4269695dd6964230e603945e64f68e3677cd800125ca73ccfb8d028a8dd` | READY-01~10 상태·근거·게이트 연결·산출물 해시 매트릭스 |
| `readiness/ready-02-executor-ledger-boundary.md` | 9,496 | `3096d551f47618a3263fb7c1aa852caf977a60d6988981776e191c4c1d6ef539` | READY-02: 실행자·권한·원장 소유 경계 설계·FCB-OBS-01 절차 |
| `readiness/ready-03-readonly-precheck-result.json` | 5,313 | `5c0dd98846938eab8ba8ea21b0104173df135a4cb826c9d129ec28aa2729bc8f` | READY-03: 사전점검 실행 결과 (verdict=BASELINE_INTACT, v361/v26 ok) |
| `readiness/ready-03-readonly-protection.md` | 6,245 | `b55d225b652fac14957aa151f3f2c1b564ef431cbcd535c3b01dce17bee063a3` | READY-03: 읽기 전용 보호 계층(L0/L1/L2/L3) 설계·가용성 실측·실행 창 절차 |
| `readiness/ready-04-dedicated-paths.md` | 7,712 | `a8c02386bd2aa745cb7d19815be15b89ae2909b15ceae48c9845a7a9920af767` | READY-04: 전용 임시·출력·증거·원장 경로 레이아웃·후보별 CLI/래퍼 치환표 |
| `readiness/ready-06-readback-preservation.md` | 5,273 | `3b378fe6aa6211d661d6e5186c2034e1c9d77b53b5ff252af442331f9085632c` | READY-06: 4후보 readback 코드 경로 정적 추적·보존 계약 |
| `readiness/ready-08-environment-facts.json` | 4,085 | `6d559fa900f0f164ca4517b23363b6a0e30dc0392c45586b345247b5aad17af1` | READY-08: 환경 실측 원시 데이터 (컨테이너 한정) |
| `readiness/ready-08-environment-observability.md` | 6,173 | `dbb808b40114308810661b900caabb884bfd8ad4ded7ed18b19a5f87a09e69ed` | READY-08: 환경 실측·관측 가능/null 분리표·예상치 |
| `readiness/ready-09-gate-phasing.md` | 9,015 | `26a74cfca651ba12886283f3e71827af4363e1a075bd6aaebfa8283e59c1b35e` | READY-09: EX-10 5게이트 + TR-GATE-01~05의 PRE/IN/POST 분리·순환 차단 규칙 |
| `readiness/real-execution-approval-candidate.json` | 26,376 | `8cbdebf6b2bd42847675c70b0bada5d883be216acdce0454b7e2d4cc0f1eea9e` | READY-10: IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1 승인 후보 초안 (approval_issued=false, NOT_READY/BLOCKED) |

### 1.3 먼저 읽을 순서 (권장)

1. `readiness/00-READINESS-01-REPORT.md` — READY-01~10 요약·근거·미확인·hk 결정 7건·경계 (이 요청서 부록에 원문 그대로 수록)
2. `readiness/preserved-361-baseline.json` · `readiness/legacy-26-dependencies.json` — 361파일(19,449,397B, `fddf421e…`)·26파일(1,822,768B, `e9591cc2…`) 파일별 SHA-256·그룹 핀·전후 비교·회신 원문 보존
3. `readiness/ready-03-readonly-protection.md` · `readiness/readonly_precheck.py` · `readiness/ready-03-readonly-precheck-result.json` — 보호 계층 L0/L1/L2/L3 실측·비파괴 사전점검(`BASELINE_INTACT`)
4. `readiness/e2e_109_collector_spec.md` · `readiness/e2e_109_collector_wrapper.draft.py` · `readiness/e2e_109_expected_ids.json` · `readiness/e2e_collector_synthetic_validation.json` — E2E 109-ID 수집 계약·후보 B 래퍼 초안·합성 검증
5. `readiness/ready-09-gate-phasing.md` · `readiness/ready-04-dedicated-paths.md` · `readiness/ready-02-executor-ledger-boundary.md` · `readiness/ready-06-readback-preservation.md` · `readiness/ready-08-environment-observability.md` + facts JSON — 게이트 분리·경로·경계·readback·환경
6. `readiness/real-execution-approval-candidate.json` · `readiness/ready-01-10-matrix.json` — `EXEC-02-R1` 승인 후보 초안(미발급)·READY 매트릭스

## 2. `READY-01~10` 검토 체크리스트

아래 10개 항목 각각에 대해 **산출물이 과제 요구를 충족하는지**를 원문 코드·JSON·문서 기준으로 독립 확인해 주세요. 각 항목 판정은 `PASS` / `CONDITIONAL` / `FAIL` / `NOT_VERIFIED` 중 하나로 주세요.

| ID | 과제 | 제출 상태 | 핵심 제출물 | 독립 검토 포인트 |
|---|---|---|---|---|
| **READY-01** | 합성 종결 기준선 361파일 보존 증명 | `COMPLETED_VERIFIED` | `preserved-361-baseline.json` | 361파일/19,449,397B·aggregate `fddf421e…f92df2c3` 전수 재산출이 맞는지, 310 동결 7그룹 핀(`d8d7673a…40d3` 포함)과 CB-FINAL 51(`72618e57…762f1c`, 1,710,409B) 핀이 맞는지, before/after identical·changed/missing/added 0, downloads↔게시 사본 51/51 동일, Pilot-005 회신 원문 119,188B `30919120…c052d7` 보존을 확인해 주세요. |
| **READY-02** | 실제 독립 실행자·권한·원장 소유 경계 설계 | `DESIGN_COMPLETED_PENDING_HK` | `ready-02-executor-ledger-boundary.md` | 단일 uid=1000·CapEff=0·userns 0 실측에서 OS 소유자 분리 불가 판단과 별도 호스트/계정 요구의 타당성, 원장 영속 위치 후보 A(`/workspace/iaas-executor-ledger/`)·B·C 비교와 권고 A, FCB-OBS-01 시점 일관성·외부 작성자 통제 7단계 절차의 충분성. |
| **READY-03** | 동결 원본 361파일 읽기 전용 보호 준비 (`ELR1-F07-G1`) | `PREPARED_CAPABILITY_LIMITED` | `ready-03-readonly-protection.md · readonly_precheck.py · ready-03-readonly-precheck-result.json` | L0(전수 해시)·L1(chmod a-w 협조 장벽)·L2(PEP 578 audit-hook 쓰기 거부) 가용과 L3(OS read-only bind-mount) 불가 실측의 타당성(`unshare -m`/`-Ur -m` EPERM, `max_user_namespaces=0`, CapEff 0, `/dev/fuse` 없음), `readonly_precheck.py` `BASELINE_INTACT`(v361/v26 ok), L0+L1+L2 조합의 한계와 PRE/IN/POST 실행 창 절차의 타당성, hk 결정 사항 구분. |
| **READY-04** | 전용 임시·출력·증거·원장 경로 확정 (`ELR1-F07-G2`) | `COMPLETED_PENDING_HK` | `ready-04-dedicated-paths.md` | 임시 `/workspace/.tmp/iaas_real_exec_02/`·출력 `/workspace/downloads/iaas-real-exec-02/`·원장 권고 경로, 후보 4종(runtime stdout 캡처 / adapter `--sandbox`+`--out` / mailbox `--results`+`--trace`+temp 래퍼 / e2e 래퍼) 명령·금지 인수·치환표, 정책 1필드(`temp_area.root`) 치환과 금지 경로 목록. |
| **READY-05** | E2E 상세 109개 ID 수집 계약 확보 (`ELR1-F07-G3`) | `CONTRACT_DESIGNED_MECHANICS_VALIDATED_SYNTHETIC_ONLY` | `e2e_109_collector_spec.md · e2e_109_collector_wrapper.draft.py · e2e_109_expected_ids.json · e2e_collector_synthetic_validation.json` | `--no-out` counts only 전제, 후보 A 불가·후보 B 래퍼 초안(동결 원문 바이트 무수정 compile/exec, 전역 5종 치환·HERE 프록시·`subprocess.run` 프록시 재진입·감사 분류 `approved_output` 분리·L2 가드·정책 사본 1필드 치환)의 안전성, 109 기대 ID 핀 `046e48f5…aa289`(24+52+33)와 순서 89개 상이의 계약 처리, 합성 4-ID 검증(`manifest_ok=true`, readback ok, deliverables=0/external=0/approved_output=4)과 제품 실행 0회. |
| **READY-06** | 기존 readback 검증 절차 유지 확인 (`ELR1-F07-G4`) | `STATIC_TRACE_COMPLETED_PENDING_RUN` | `ready-06-readback-preservation.md` | 4후보(runtime stdout 캡처 / adapter `artifact_readback_ok` / mailbox `_final_integrity` exit 5 / e2e `artifact_readback`+최종 재검증) readback 코드 경로 추적의 정확성, `--no-out` 금지·치환 범위 한정·래퍼 2차 재검증·해시 결속 계약, 우회 0 주장. |
| **READY-07** | 이전 버전 의존성 26파일 보호 목록 확정 (`ELR1-F07-G5`) | `COMPLETED_PENDING_HK` | `legacy-26-dependencies.json` | 26파일/1,822,768B·aggregate `e9591cc2…353319`·4개 폴더 핀(adapter v010 `e9a1c6f9…`, mailbox v010 `ae3aab49…`, v011 `4f3cd661…`, v012 `9dd0bb38…`) 일치, 112 동결 밖 확인, 보호 범위 제안. |
| **READY-08** | 실제 환경 자원·관측 가능 범위 확인 | `MEASURED_CONTAINER_FACTS` | `ready-08-environment-observability.md · ready-08-environment-facts.json` | 컨테이너 한정 실측값(Linux 6.12.123·Python 3.12.16·uid 1000·CapEff 0·NoNewPrivs 1·Seccomp 2·4 CPU·MemTotal 4,023,792kB·ext4 free 240.7GB·`/tmp` 128MiB·cgroup 없음·RLIMIT_CPU 300s·NOFILE 1024/4096·NPROC 512)과 관측 가능/null 분리표, 예상치·한도, 실행자 호스트 PRE_EXEC 재측정 항목. |
| **READY-09** | 실행 전·실행 중·실행 후 게이트 분리 | `COMPLETED_DESIGN` | `ready-09-gate-phasing.md` | EX-10 5게이트(`ELR1-F07-G1~G5`) + `TR-GATE-01~05`의 `PRE_EXEC`/`IN_EXEC`/`POST_EXEC` 분류, 순환 차단 규칙(PRE 통과≠게이트 완료·자동 승격 0·실행 착수는 hk 승인 레코드 필수), 상태값 전부 UNCONFIRMED 유지(0/5+0/5). |
| **READY-10** | 실제 663건 제한 실행 통합 승인 후보 초안 | `DRAFT_COMPLETED_NOT_ISSUED` | `real-execution-approval-candidate.json` | `IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1` 초안, `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `HK_SOLE_APPROVER`, 663=296+128+130+109, 4후보 경로·금지 인수·래퍼 핀, open items 15·hk 결정 요청 7건, 승인 레코드 골격 미발급·승인 기록 아님을 확인해 주세요. |

### 2.1 핵심 검토 항목 6가지 (`focus_reviews`)

회신 JSON의 `focus_reviews` 객체에 아래 6개 키로 각각 `{verdict, summary, evidence_ref}`를 적어 주세요.

| 키 | 검토 대상 | 확인 요청 사항 |
|---|---|---|
| `preservation_361_review` | READY-01 · 361파일 보존 기준선 | 361파일/19,449,397B 전수 SHA-256 재산출·aggregate `fddf421e…`와 7그룹+CB-FINAL 51 핀 일치, before/after identical, downloads↔published payload 51/51, 회신 원문 `30919120…` 보존의 독립 확인. |
| `legacy_26_review` | READY-07 · 이전 의존성 26파일 | 26파일/1,822,768B·aggregate `e9591cc2…`·4개 폴더 핀 일치, 112 동결 밖 확인, 보호 범위 제안의 타당성. |
| `protection_layer_review` | READY-03 · 보호 계층 `L0+L1+L2` vs `L3` | 이 컨테이너에서 L3 불가 실측의 타당성, L0(전수 해시)·L1(`chmod a-w` 협조적 장벽)·L2(PEP 578 audit-hook) 조합의 강도·한계, 실행자 호스트 PRE_EXEC L3 실측 후 채택 기준, `ELR1-F07-G1` 확정 근거로 L0+L1+L2를 인정할 수 있는지에 대한 기술 의견(승인은 hk 몫). |
| `e2e_109_wrapper_review` | READY-05 · E2E 109-ID 래퍼 초안 | 후보 B 경로치환 래퍼 초안(sha256 `10dd8ed9…767c`)의 동결 원본 무수정 계약(compile/exec·전역 치환·HERE 프록시·subprocess 프록시·감사 분류·L2 가드·정책 1필드 치환), readback 보존, 109 기대 핀·순서 89개 차이 처리, 합성 4-ID 검증 결과와 제품 E2E 109건 미실행(`NOT_RUN`) 확인. |
| `gate_phasing_review` | READY-09 · 게이트 PRE/IN/POST 분리 | EX-10 5게이트 + TR-GATE-01~05 분류의 완결성·순환 차단 효과, PRE 통과≠게이트 완료·자동 승격 0·게이트 상태 UNCONFIRMED 유지 확인. |
| `approval_candidate_review` | READY-10 · `EXEC-02-R1` 승인 후보 초안 | `IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1` 초안이 승인 기록이 아님(`approval_issued=false`, `NOT_READY/BLOCKED`), 663건 4후보·경로·금지 인수·래퍼 핀·open items·hk 결정 7건의 내부 일관성. |

### 2.2 경계·미확인·정직 표기 확인

- `approval_issued: false` / `NOT_READY` / `BLOCKED` — 어떤 산출물도 실제 실행 승인이 아님을 확인해 주세요.
- `ELR1-F07-G1~G5` = **0/5 UNCONFIRMED**, `TR-GATE-01~05` = **0/5 UNCONFIRMED**, 실제 제품 `663건` = **`NOT_RUN`(0회)** — 이 상태값이 산출물에서 자동 승격되지 않았는지 확인해 주세요.
- 컨테이너 실측값(READY-08)은 **Pickle 작업 컨테이너 한정**이며 실행자 호스트 값은 `PRE_EXEC` 재측정 대상입니다. `null`(미관측) 항목(OS 전체 쓰기 감사·실제 청구·cgroup·OS ro 마운트·호스트 스냅샷·strace)이 `0`으로 승격되지 않았는지 확인해 주세요.
- `e2e_109_collector_wrapper.draft.py`는 **DRAFT·미승인**이며 합성 4-ID 픽스처에서만 검증됐습니다. 제품 E2E 109건은 실행 0회입니다.

## 3. 제출 사실 요약 (검증 대상 진술)

아래 수치는 이번 제출물이 주장하는 값이며, 독립 검토 대상입니다.

- **READY-01 보존 기준선**: 361파일 / 19,449,397B, aggregate `fddf421e02477a7ca1e5a7cc898fb898719f425e3dd539080574cf82f92df2c3`. 310 동결(7그룹: FROZEN_112 112 · V100_30 30 · R1_35 35 · TRACK_A_9 9 · R1_REMED_38 38 · TRUST_CLOSURE_41 41 · CONSUMER_BOUNDARY_45 45) aggregate `d8d7673a6b1e27493dc3cef1a77e30edc12f21937ce57849016f15fe7bd640d3`, CB-FINAL 51파일 / 1,710,409B aggregate `72618e57e874150a4b0c2b1046de073eab3cc7c23b2b4306507a68eb89762f1c`. 하위 핀(186/224/265 등) 전부 일치, before/after `identical=true`·changed/missing/added 0, `downloads/iaas-execution-layer-cb-final-01/` ↔ 게시 사본 51/51 바이트 동일, Pilot-005 회신 원문 119,188B SHA-256 `30919120c2a42c439f4ed001d262e439b8c95e642a46107cc0be668692c052d7` 일치.
- **READY-07 이전 의존성**: 26파일 / 1,822,768B, aggregate `e9591cc2d7d047ab85956004f816e485eb3ede140430905ce5ea8105c6353319`. 4개 폴더 핀 — `iaas-exec-adapter-v010` 6파일 `e9a1c6f9…16704` · `iaas-mailbox-offline-v010` 6파일 `ae3aab49…e995b8` · `-v011` 7파일 `4f3cd661…d8c4f` · `-v012` 7파일 `9dd0bb38…b8af6` — 전부 일치, 동결 112 밖.
- **READY-03 보호 계층**: L0 전수 해시 대조(가능·탐지) · L1 `chmod a-w` 협조적 장벽(가능, 원래 모드 기록·원복) · L2 PEP 578 audit-hook 쓰기 거부 래퍼(가능, 더미 실측 `AUDIT_HOOK_WRITE_DENIED`) · **L3 OS read-only bind-mount 불가 실측**(`unshare -m`·`unshare -Ur -m` EPERM, `max_user_namespaces=0`, `CapEff=0`, `NoNewPrivs=1`, `Seccomp=2`, `/dev/fuse` 없음, bwrap/proot/fuse-overlayfs 미설치). `readonly_precheck.py` 실행 결과 `verdict=BASELINE_INTACT`(v361_ok=true, v26_ok=true), 쓰기는 `--probe-dir`(점검 후 삭제)·`--out` 한정, 동결 원본 무수정.
- **READY-04 전용 경로**: 임시 `/workspace/.tmp/iaas_real_exec_02/` · 출력 `/workspace/downloads/iaas-real-exec-02/` · 원장 권고 A `/workspace/iaas-executor-ledger/`(대안 B/C) · `control/` 승인·명령 핀. 후보별: runtime=stdout 캡처 / adapter=`--sandbox`+`--out` / mailbox=`--results`+`--trace`+temp remap 래퍼 / e2e=래퍼. 정책 사본은 `temp_area.root` **1개 필드만** 치환(원본 정책 SHA-256 `d442cac9…a4d6e` 고정).
- **READY-05 E2E 109-ID 계약**: `--no-out`은 요약 카운트만(L4043~4051), 상세 4파일은 `HERE`(동결 폴더) 기록·temp 정책 하드코딩·CLI 경로 인수 없음·SUITE-02 중첩 자식도 같은 정책 — 정적 분석 재확인. 후보 A(mount namespace) 불가 → **후보 B 경로치환 래퍼 초안** `e2e_109_collector_wrapper.draft.py` (SHA-256 `10dd8ed94a3a994223ada5357fd91fb41634bdbd570da1de3c17b35c1e20767c`, `WRAPPER_VERSION=0.1.0-draft`, 미승인). 기대 목록 109 = 24+52+33, 기대 핀 `046e48f57655a9c1976062b45f02cb48c16e3cafde9024011c608c71cc0aa289`, 집합 109/109 일치 — 스크립트 상수 순서와 기대 목록 순서는 89개 위치 상이(집합 비교 계약, 순서는 참고값). 합성 4-ID 픽스처 검증: `manifest_ok=true`, `set_equal=true`, `all_pass=true`, `readback.ok=true`, `recomputed_integrity_ok=true`, 중첩 1회 재진입, 감사 분류 `deliverables=0·external=0·approved_output=4`, 동결 픽스처 무변경, 이전 트랙 temp ABSENT, remap temp 정리 완료. **제품 E2E 실행 0회.**
- **READY-06 readback 보존**: runtime(stdout 캡처 재검증) / adapter(`artifact_readback_ok`, 최대 4회 안정화) / mailbox(`_final_integrity`, 불일치 exit 5) / e2e(`artifact_readback` 재기록·최종 재검증, `readback_ok` false면 exit 1) 코드 경로 정적 추적. 보존 계약: `--no-out` 금지, 치환 범위 한정(readback 함수·값 수정 0), 래퍼 2차 재검증, 해시 결속, 독립 검증자 후행 재검증. 실제 실행 실측 대기.
- **READY-08 환경**: Linux 6.12.123 x86_64 · Python 3.12.16 · uid/gid 1000 · CapEff 0 · NoNewPrivs 1 · Seccomp 2 · 4 CPU · MemTotal 4,023,792 kB · Swap 0 · ext4 240.7 GB free · `/tmp` 128 MiB tmpfs · `/sys/fs/cgroup` 없음 · `max_user_namespaces=0` · ulimit NOFILE 1024/4096·NPROC 512·RLIMIT_CPU 300s·FSIZE 512 MiB. 관측 가능 / 미관측(null) 분리표와 예상치(결과 ≈3.3 MB, 임시 최대 adapter 7/103,525B·mailbox 10/18,227B·e2e 14/82,209B·runtime null, 시간 mailbox 18,879 ms·e2e 115,463 ms·runtime/adapter null) 수록.
- **READY-09 게이트 분리**: EX-10 5게이트 + `TR-GATE-01~05` 전부 `PRE_EXEC`/`IN_EXEC`/`POST_EXEC`로 분류, 순환 차단 규칙(PRE 통과≠게이트 완료·자동 승격 0·실행 착수는 hk 승인 레코드 필수·중대 이탈 시 즉시 중단), 게이트 상태값은 전부 `UNCONFIRMED` 유지(`ELR1-F07-G1~G5` 0/5 · `TR-GATE-01~05` 0/5).
- **승인 후보 초안(`real-execution-approval-candidate.json`)**: `IAAS-INDEPENDENT-OFFLINE-EXEC-02-R1` — `approval_issued=false`, `draft_status=NOT_READY`, `overall_status=BLOCKED`, `HK_SOLE_APPROVER`, 663건 = runtime 296 + adapter 128 + mailbox 130 + e2e 109, 후보별 확정 경로·금지 인수·래퍼 핀·legacy 26 포함, 미발급 승인 레코드 골격·open items 15건(`EX10-OPEN-01~15`)·hk 결정 요청 7건 수록. **승인 기록 아님.**
- **경계**: `d03_isolated=true`, `/workspace/dart` HEAD 무변경, 실제 제품 663건 0회, 외부 발송·AI 호출·네트워크 0건, 추가 비용 $0.

## 4. 제한·경계

- **승인 발급·승인 주장 금지**: `approval_issued`는 항상 `false`입니다. `00-CASE-MANIFEST.json`의 `approval_issued`도 `false`이며, 이 폴더의 어떤 파일도 실제 실행 승인이 아닙니다.
- **승인 후보 초안**(`real-execution-approval-candidate.json`)은 **초안(`NOT_READY / BLOCKED`)** 이며 승인 기록이 아닙니다. `ELR1-F07-G1~G5`·`TR-GATE-01~05`는 전부 `UNCONFIRMED`(0/5)이며, 실제 제품 `663건`은 `NOT_RUN`입니다.
- READY-03의 L3 불가·READY-08의 환경 실측값은 **Pickle 작업 컨테이너 한정**입니다. 실행자 호스트의 L3 가능성·ulimit·자원은 `PRE_EXEC`에서 실행자가 다시 측정해야 합니다.
- READY-05의 래퍼는 **DRAFT·미승인**이며 합성 더미 픽스처(4-ID)에서 기계장치만 검증했습니다. 제품 E2E v0.1.2(109건) 실행은 0회입니다.
- 동결 기준선 361파일(310 + CB-FINAL 51)·이전 의존성 26파일은 이 폴더에 공개 게시하지 않았으며(이 폴더에는 READINESS-01 산출물 19파일만), 기준선 해시 증명·인벤토리 JSON만 제출합니다. 필요 시 `additional_material_requests`로 요청해 주세요. 이전 라운드 제출물은 이전 커밋(`iaas-el-r1-cb-final-pilot-005/` = `0df78421d324a030a3c20a1e894d6d75eac152b5`)에 그대로 보존되어 있습니다.
- 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다. 본문 보고서 + 맨 끝 JSON 블록을 한 덩어리로 그대로 주세요.
- 이 게시물은 **IAAS 전용**입니다(`d03_isolated: true`, `D-03` 폴더·파일 무접촉).

---

## 5. 상세 보고서 본문 원문 (`readiness/00-READINESS-01-REPORT.md` 바이트 그대로)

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

---

## 회신 형식 (요청) — 맨 마지막 요약 JSON 블록

**기존처럼 상세한 기술 검토 보고서 본문(표·근거·결함 목록·판정 근거 포함)을 생략 없이 전부 작성해 주고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나(`IAAS-ASTRA-REPLY-V1`, `approval_issued: false`)를 붙여 달라.**

구체적으로:

1. **본문 = 상세 기술 검토 보고서**: 회신 첫머리부터 사람이 읽는 상세 보고서를 작성해 주세요. ① 전체 판정과 근거, ② `READY-01~10` 항목별 판정 표(항목·판정·근거·확인 파일·행·수치), ③ 6개 핵심 검토 항목별 검토 결과(보존 기준선·26파일·보호 계층·E2E 109 래퍼 초안·게이트 분리·`EXEC-02-R1` 승인 후보 초안), ④ 원문 코드·JSON 대조 근거(파일:행 인용), ⑤ 잔여·신규 결함 목록(ID·심각도·요약·근거), ⑥ 미확인·경계 표기 검토, ⑦ 권고 조치(`recommended_disposition`)를 **생략·요약 없이 전부** 적어 주세요. 표·근거 인용·판정 이유를 빠뜨리지 말아 주세요.
2. **맨 마지막 = 기계 검증용 요약 JSON 블록 하나**: 상세 보고서 본문이 끝난 뒤, 문서의 **맨 마지막**에 ```` ```json ... ``` ```` 코드 블록 **하나**를 두고 그 안에 아래 형식의 JSON 객체 **하나**를 넣어 주세요. 이 블록이 Pickle 수신 검증기의 파싱 대상입니다.

요약 JSON 필수 필드 (`IAAS-ASTRA-REPLY-V1`):

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-READINESS-PILOT-006"`
- `reply_to_message_id`: `"MSG-d0d32481121cab378361c1ee915379dc"` (`00-CASE-MANIFEST.json`의 `message_id` 값)
- `round`: `1` (READINESS-01 새 검토 스레드의 첫 라운드 — 실행 제어 계층 스레드 round 1~5와 별개)
- `auditor`: `"ASTRA"`
- `manifest_sha256`: `00-CASE-MANIFEST.json` **파일 바이트 그대로**의 SHA-256 (64자리 소문자 hex)
- `verdict`: `"PASS"`(`READY-01~10` 산출물이 요구를 충족) / `"FAIL"`(미흡·결함 발견) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 전체 판정 이유 1문장 이상
- `ready_assessment`: **10개 항목**(`READY-01`~`READY-10`) 배열. 각 원소: `{"id": "READY-01", "verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "판정 요약", "evidence_ref": "확인한 파일·행·수치"}`
- `focus_reviews`: 객체 하나에 아래 **6개 키**. 각 값: `{"verdict": "PASS|CONDITIONAL|FAIL|NOT_VERIFIED", "summary": "...", "evidence_ref": "..."}` — 키: `preservation_361_review`, `legacy_26_review`, `protection_layer_review`, `e2e_109_wrapper_review`, `gate_phasing_review`, `approval_candidate_review`
- `artifacts_verified`: 읽고 확인한 파일의 `{"artifact_id", "sha256"}` 목록 — 값은 `00-CASE-MANIFEST.json`의 `files[]` 사용(예: `REQUEST` = 이 문서, `readiness/00-READINESS-01-REPORT.md`, `readiness/preserved-361-baseline.json` 등). 최소한 `REQUEST`와 `readiness/00-READINESS-01-REPORT.md`를 포함해 주세요.
- `findings`: 발견 사항 배열 (없으면 `[]`). 각 원소: `{"id", "severity": "Critical|High|Medium|Low|Info", "summary", "evidence_ref"(선택)}`
- `additional_material_requests`: 추가 자료 요청 배열 (없으면 `[]`). 각 원소: `{"request_id", "paths", "reason"}`
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 HK 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-29T00:30:00Z`)
- (권장, 선택) `recommended_disposition`, `verification_scope`, `handover` — 이전 회신과 같은 형식의 참고 블록

요약 JSON 골격(값은 직접 확인해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-READINESS-PILOT-006",
  "reply_to_message_id": "MSG-d0d32481121cab378361c1ee915379dc",
  "round": 1,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS",
  "rationale": "...",
  "ready_assessment": [
    {"id": "READY-01", "verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  ],
  "focus_reviews": {
    "preservation_361_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "legacy_26_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "protection_layer_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "e2e_109_wrapper_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "gate_phasing_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."},
    "approval_candidate_review": {"verdict": "PASS", "summary": "...", "evidence_ref": "..."}
  },
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-AUDIT-REQUEST.md의 sha256>"},
    {"artifact_id": "readiness/00-READINESS-01-REPORT.md", "sha256": "<해당 파일 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-29T00:30:00Z"
}
```

