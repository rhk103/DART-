# D-03 PHASE-A OS 실증 결과(A1·A2·A3 + 후보 정본 재빌드) — 외부 독립 감사 요청

- 제출일: 2027-01-02 (KST)
- 작업명: `D03-LIMITED-CUTOVER-WINDOW-01 / PHASE-A` — Oracle VM 실제 OS 실증 결과 보고 및 PHASE-B 진입 판정 요청
- 선행 기준: 외부 감사 `v8.67` PHASE-A 체크리스트(7개 운영 게이트·PHASE-A 4항·PHASE-B 경계) · 직전 패키지 `d03-cutover-binding-01-20270102` (commit `114f3bb607f425e1e321231a4857b1eb3c466dbe`)
- **후보(변동 없음)**: commit **`75b90adb8a389ab85c08e732f7b1f7252b521613`** · tree **`c4c8e9601b77a91383f3beca7366418d99773ecf`** · tracked 1,520파일 · tree listing sha256 `866a1cab…73b1`
- **새 정본 지문(API dist)**: `85e149e91e649556bb8ff935a83e50b7084dd2122db662dfbe11527678200e2d` (198파일) — 클린 재빌드 산출물. HK `[#186520]` 승인으로 채택(이전 감사 기록 `00f469f8…66d13`은 stale 워킹트리 산출물로 판정, §2에 근거·한계 공개)
- 불변 지문: Admin dist `e4163111cf394a805cdffa1258840ea755448decc4b78c42255ff99f5a104dab` (104파일) · Track C migration `24cd9e945e36e3b3d884d5348254477db8803923b480e0c9e6a5b3e393b8fde7`
- 운영 현행(무변경): release `2d06f5234018261301610ca72474a69fda299223` · `dart-monitor.service` active/running · MainPID `1722439` · healthz HTTP 200
- 경계: 제품 저장소 `rhk103/dart` 쓰기 0 · 운영 DB 쓰기 0 · 운영 유닛·드롭인·방화벽 변경 0 · 운영 서비스 정지/재기동 0 · 텔레그램 실발송 0 · 외부 DART 수집 0 · Oracle VM에는 승인된 PHASE-A 임시 유닛·격리 PG·임시 경로만 사용(잔존 0) · `d03_only: true`, `iaas_mixed: false`, `approval_issued: false`, `operationalCutoverReady: false`
- 본 패키지는 PHASE-A **실행 증거의 게시**이며 PHASE-A가 PHASE-B 승인을 의미하지 않는다. PHASE-B는 별도 승인이다.

## 수록 파일

| 파일 | 내용 |
|---|---|
| `01-AUDIT-REQUEST.md` | 이 요청서 |
| `d03-phase-a-net-result-20270102.json` | A1 `NET-01~04` OS 이그레스 실증 결과(runId `20270101T170050Z`) |
| `d03-candidate-rebuild-manifest-20270102.json` | 후보 `75b90adb` 클린 재구성·재빌드 지문 검증(단계별 tree 해시·패치 sha·실패 분석) |
| `d03-phase-a-a2a3-result-20270102.json` | A2 `startup-guard`·A3 `controlled-stop` 실증 결과(runId `20270101T175251Z`·`20270101T175326Z`) |
| `00-CASE-MANIFEST.json` | 케이스·경계·지문·결과 구조화 매니페스트 |
| `02-SENSITIVE-SCAN.json` | 익명화·민감정보 2층 스캔 결과(`PASS_0_HITS`) |
| `PASS_0_HITS` · `PASS_0_HITS.json` | 스캔 판정 마커 |
| `SHA256SUMS.txt` | 수록 파일 전건 체크섬 |

## 검토 요청 범위

### 1. A1 — `NET-01~04` OS 이그레스 차단 실증 (`d03-phase-a-net-result-20270102.json`)

승인 마커 `D03_HK_APPROVED_PHASE_A=1`(HK `#186382`)로 Oracle VM에서 `phase-a-10-net-egress.sh`(sha256 `0b2250c3…742f`, 소요 79.0초, 종료코드 1)를 실행하고 `/run/systemd/system/d03-phase-a-net-*.service` 임시 유닛 3종(대조군·전면 차단·제한 허용)으로 실측했다. 외부 통신은 **TCP `connect()`만** 수행했다(HTTP/TLS/Telegram API/토큰/데이터 0, 실제 DART 수집 0).

- **기능 결과(전부 정상)**: 대조군에서 같은 목적지가 Telegram `248ms`·DART `37ms/35ms`에 연결 성공(네트워크 정상 기준선). 전면 차단(`IPAddressDeny=any IPAddressAllow=localhost`)에서는 비루프백 IPv4 전 대상이 **4,000ms 타임아웃(`errno 11 EAGAIN`)**으로 차단(`noExternalSuccess=true`, `telegramBlocked=true`, `dartBlocked=true`, `unauthorizedV4Blocked=true`, `childBlocked=true`). 루프백은 API `healthz 200`(3ms)·PG TCP(0ms) 모두 허용. 재기동 2차(`NET-04`)에서도 동일 차단·`restartPreservedDeny=true`·자식 차단 유지. 제한 모드(`NET-03`)에서는 승인 DART 2개 엔드포인트만 `37ms/33ms` 허용, Telegram·비승인 v4는 4,000ms 타임아웃 차단, 루프백·자식 차단 유지.
- **정직 공개 1 — 스크립트 `verdict=FAIL`**: `net-limited.json`의 `telegramBlockLooksLikePolicy` **1개 체크만 `false`**여서 스크립트 판정은 `FAIL`이다. 이 호스트(systemd 252, kernel 6.12 el9uek aarch64, cgroup v2)의 `IPAddressDeny`는 즉시 `EPERM/EACCES`가 아니라 패킷을 조용히 drop해 `connect()`가 4,000ms 타임아웃(`EAGAIN`)으로 실패한다. 프로브가 정책 차단 증거로 `EPERM/EACCES`만 인정하도록 작성되어 기준 불일치가 생겼다. 런북 STOP 규칙에 따라 **스크립트·판정 기준을 수정하거나 재실행하지 않았고**, 증거를 그대로 게시한다. 기능 차단 자체는 대조군(248ms/37ms 성공) 대비 4,000ms 타임아웃 + 허용 DART만 33~37ms 성공 + 루프백 정상으로 일관되게 확인된다. 이 기준 불일치를 감사가 어떻게 판정하는지 요청한다.
- **정직 공개 2 — IPv6 한계**: VM에 전역 IPv6 주소·경로가 없어 IPv6 비루프백 연결은 대조군부터 `ENETUNREACH`(errno 101)이다. 따라서 IPv6 비루프백 차단은 정책 때문이라고 귀속할 수 없다(`policyDeniedCandidate=false`). 정책 유닛 안에서 **IPv6 루프백 `::1:5432` 허용**과 IPv4 루프백 허용만 별도 확인했다(`ipv6LoopbackExtra.pass=true`).
- **DNS 관측(정직 메모)**: 승인 DART 엔드포인트 2개 호스트는 실행 시점에 각각 A 레코드 1개(서로 다른 IPv4 2개), CNAME 없음, AAAA 없음, TTL 표본 ~11,091s/~34,981s였다. 제한 유닛 허용목록은 `localhost` + 실행 시점 해석 IPv4 2개만 사용했다(주소·호스트명은 결과 JSON에 기록하지 않음). DNS 사실만으로 정적/CIDR 영속성이 보장되지 않으므로 PHASE-B 전환 창마다 재해석·확인이 필요하다.
- **운영 불변**: `dart-monitor.service` 전/후 `active/running`, MainPID `1722439` 동일, ExecMainStartTimestamp 동일, 드롭인 3종(`10-postgres.conf`·`ipv4.conf`·`power-map.conf`) 동일, `IPAddressDeny/Allow` 빈 값 유지, healthz 200(`2d06f5234018`, `20261223-0839`), 유닛 지문 `f2887126…b0ab9ea` 전후 동일(`prodUnitUnchanged=true`). 임시 유닛·`/run/systemd/system/d03-phase-a-*`·`/var/tmp/d03-phase-a-*` 잔존 **0건**, VM 증거 디렉터리는 감사 대응으로 보존(mode 700).

### 2. 후보 정본 재빌드 — `75b90adb` 재구성·지문 대조 (`d03-candidate-rebuild-manifest-20270102.json`)

- **소스 트리 재현 100% 일치**: base `2d06f523…`(tree `95eee996…`) 위에 R17-G 누적 패치 `48682700…` → trackD DELTA2 `8e4ef296…` 3-way + FC-01 복원 → FC02-A `d828b2a5…` → A1 `0a26611c…` → PCS-B01/OP01 `4d08b653…` 순으로 적용해 단계별 tree `d98fa61f` → `f1c8c5c1` → `dd7bbeec` → `a4257409` → **`c4c8e960`** 전부 기대값 일치. tree listing sha256 `866a1cab…`·tracked 1,520파일 일치. 로컬 재구성 커밋 `0121622d…`는 author/committer 타임스탬프만 달라 tree·ls-tree 해시는 감사 기록과 바이트 동일.
- **불변 지문 일치**: Track C migration `24cd9e94…8fde7` 일치, Admin dist `e4163111…04dab`(104파일, index.html `bcb40960…`, 3,511B) 일치, `tsc` 3종(libs·api·admin) rc=0, API·Admin 빌드 rc=0, API 빌드 스탬프 `version=20270102-0103 commit=75b90adb buildTime=2027-01-02T01:03:33+09:00` 정확 재현, 가드 문자열 `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM`이 dist 22파일에 존재.
- **정직 공개 3 — API dist 불일치와 새 정본 채택**: 클린 재빌드 API dist(198파일) manifest는 `85e149e9…00e2d`로, 이전 감사 기록 `00f469f8…66d13`과 다르다(`match=false`). 같은 도구체인에서 **직전 후보 `95f2b5da`의 기록된 순수 번들 2종을 정확히 재현**하고 **같은 후보의 Admin dist도 정확히 재현**했으며, node_modules·절대경로가 없는 순수 번들(`disclosure-eligibility.mjs` +63B, `capital-ledger-store.mjs` +141B)까지 차이가 나므로, 기록된 API dist는 커밋 tree `c4c8e960`과 다른 워킹트리 상태(이전 라운드 시험용 워크트리로 추정, 이미 삭제)에서 빌드된 stale 산출물로 판정했다. 절대 경로 5종·Node/pnpm/esbuild 버전·`NODE_ENV=production`·PCS-B01 변경 4개 소스의 부모/최종 16조합 전수 빌드에서도 기록값은 재현되지 않았다. **지어내지 않고**, HK `[#186520]` 승인으로 클린 재빌드 `85e149e9…`를 새 정본으로 채택했고, `phase-a-lib.sh`의 `D03_CAND_API_MANIFEST_EXPECT`를 이 값으로 갱신한 사본(sha256 `3a9522ed…eab5`, 변경 1건)으로 A2/A3를 실행했다. fail-closed 드릴에서 정상 rc=0, API manifest·Admin manifest·migration sha·가드 문자열 불일치 각각 rc=9로 즉시 중단(`DRILL PASS`), VM에서도 `candidate-identity OK` 확인.

### 3. A2 — 무발송 기동 가드 `startup-guard` (`d03-phase-a-a2a3-result-20270102.json`) — **VERDICT: PASS**

격리 `initdb` 클러스터(임시 loopback 포트 56000~56999, 운영 5432 미사용)·전용 임시 유닛으로 실행(runId `20270101T175251Z`, 스크립트 rc=0). 후보 유닛은 `IPAddressDeny=any IPAddressAllow=localhost`, `/etc/dart-monitor.env` 미사용, Telegram 토큰 없음, 격리 `DATABASE_URL` + `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1`만 주입.

- **시드(정직 기록)**: 앱 자체 자동 DDL이 `dart_delivery_policy.suppress_telegram=false`로 테이블·행을 만들었다(`seedAutoDdlPolicyValue=false`, `05-DEFAULT-FALSE-DDL-FINDING` 경로 재현).
- **마이그레이션**: 정책 테이블 제거 후 공식 Track C `24cd9e94…` 적용 → `postMigrationPolicyValue=true`.
- **POS**: `guardEnvApplied=true`, `guardVerifiedLog=true`("Telegram suppression verified"), 4초 뒤 active, blocked 로그 없음, 정책 `true` 유지 → pass. (healthz 리스닝은 준비 완료 근거로 사용하지 않았다.)
- **NEG-FALSE**: 정책 `false` → `exitStatus=1`, blocked 로그 있음, verified 로그 없음 → pass.
- **NEG-MISSING**: 정책 테이블 삭제 → `exitStatus=1`, blocked 로그 있음, 앱 자동 DDL이 테이블 재생성·`false` 기록 → pass.
- **NEG-LOOKUP-ERR**: 닫힌 loopback 포트(ECONNREFUSED) → `exitStatus=1`, blocked 로그 있음 → pass.
- 운영 유닛 지문 전후 동일(`prodUnitUnchanged=true`), A2 스크립트는 라이브러리 API 지문 1건 갱신 외 원본 그대로 실행(`sha256 83d751a3…96b9`).

### 4. A3 — 통제된 중지 `controlled-stop` (`d03-phase-a-a2a3-result-20270102.json`) — **VERDICT: PASS 12/12**

runId `20270101T175326Z`, 스크립트 rc=0. 12개 체크 전부 `true`: `preActiveAndListening`, `preGuardEnvApplied`, `stopInactiveMainPidZero`, `stopNotListening`, `stopNoChildren`, `noAutoRestart5s`, `dbEvidencePreserved`, `policyStillTrueAfterStop`, `unitDefinitionRetainedAfterStop`, `egressDenyRetainedAfterStop`, `restartGuardPassedAgain`, `prodUnitUnchanged`.

- 관측: 중지 후 `LoadState=loaded`, `ActiveState=inactive`, `MainPID=0`, 리스닝 없음, 5초 뒤에도 inactive, 격리 DB 지문 `ad77ffe257a7a029` 전후 동일, `suppress_telegram=true` 유지, `IPAddressDeny="::/0 0.0.0.0/0"`, `IPAddressAllow="::1/128 127.0.0.0/8"` 유지, 같은 유닛 재기동 시 가드 재통과(`restartGuardPassedAgain=true`).
- **정직 공개 4 — A3 스크립트 사본 교정**: 사전 준비 원본(`sha256 abf08b05…3451`)은 `systemd-run` transient 유닛을 전제했으나, 실제 VM(systemd 252) 실측 결과 transient 유닛은 `stop` 시 unload되어(`LoadState=not-found`, `IPAddressDeny` 빈 값, `systemctl start` rc=5) "중지 후 `IPAddressDeny` 유지·재기동"을 실증할 수 없었다. 그래서 **A3 메인 유닛만** 동일 승인 범위(`/run/systemd/system/d03-phase-a-*.service`)의 임시 유닛 파일 `d03-phase-a-stop-main-<runid>.service`로 같은 속성(User/Group=opc, WorkingDirectory=후보, `Restart=no`, `TimeoutStopSec=30`, `KillMode=control-group`, `IPAddressDeny=any`, `IPAddressAllow=localhost`, 가드 env=1, 운영 env·토큰 없음)을 정의해 실행했고(`sha256 87bef248…0d61`), `IPAddressDeny`는 systemd 정규화 문자열(`::/0 0.0.0.0/0`)의 전후 동일성으로 검증했다. 준비 패키지 원본은 무수정이다.

### 5. 운영 `dart-monitor.service` 불변·정리 (`d03-phase-a-a2a3-result-20270102.json`)

- 전/후 스냅샷(`17:51:55Z` / `17:54:16Z`) 차이가 타임스탬프 한 줄뿐: `active/running`, MainPID `1722439`(브리프 값과 동일), ExecMainStartTimestamp `Wed 2026-12-23 11:39:29 GMT`, `Restart=always`, 드롭인 3종 해시(`10-postgres.conf 831af6f7…`, `ipv4.conf a2968a75…`, `power-map.conf 728014dd…`) 동일, `IPAddressDeny/Allow` 빈 값, current release `2d06f523…`, releases 3종 동일, healthz HTTP `200` body `{"status":"ok","version":"20261223-0839","commit":"2d06f5234018","buildTime":"2026-12-23T08:39:00+09:00"}`, 유닛 지문 `f2887126…b0ab9ea` 동일.
- 정리: `/var/tmp/d03-phase-a-*` 0건, `/run/systemd/system/d03-phase-a-*` 0건, `systemctl list-units 'd03-phase-a-*' --all` 0건, failed 0건, 격리 PG 프로세스 0건, 운영 PG 5432 무접촉, VM 감사 증거 디렉터리 3개(A1 1 + A2·A3 2)는 보존(mode 700, 루프백 포트만 포함).
- 안전: Telegram API 호출 0·Telegram 토큰 0·DART 수집 0·운영 DB 쓰기 0·운영 유닛 stop/restart 0·드롭인/방화벽/cron 변경 0.

### 6. 익명화 (`02-SENSITIVE-SCAN.json`)

2층 스캔(식별자 집합 스캔 + PII/비밀 패턴 스캔) 결과 **`PASS_0_HITS`** — 실 접수번호·corp_code·회사명·chat_id 0건, 토큰·키·이메일·전화번호·공인 IP 패턴 0건, 호스트명·OCID·계정 ID·`.env`·DB 원문 0건. 자체 산출물(`02-SENSITIVE-SCAN.json`, `PASS_0_HITS`, `PASS_0_HITS.json`)도 2차 재스캔 0건. 결과 JSON은 주소·호스트명을 기록하지 않고 목적지 개수·TTL·타이밍·불리언만 담았다(허용된 루프백 표기 `127.0.0.1`, `127.0.0.0/8`, `::1`, `::/0`, `0.0.0.0/0`만 예외).

### 7. 요청 판정

1. **PHASE-A 조건부 종결**: A2·A3 `PASS`, 후보 지문 재현(소스 tree·Admin dist·migration 100% 일치, API dist는 클린 재빌드 `85e149e9…`를 새 정본으로 채택), 운영 서비스 불변·정리 완료를 확인해 주시고, A1의 두 한계(판정 기준 `EPERM` vs 실제 `EAGAIN` drop로 인한 스크립트 `verdict=FAIL` / VM 전역 IPv6 경로 부재로 IPv6 비루프백 차단 귀속 불가)를 어떻게 판정하는지 알려 주세요. 이 두 항목이 PHASE-A 종결의 차단 사유인지, 아니면 비차단 기록으로 분리해 조건부 종결 가능한지에 대한 판정을 요청한다.
2. **PHASE-B(제한 실가동) 진입 승인 여부**: 위 판정과 함께 PHASE-B 11단계(운영 읽기전용 최신 확인 → 레거시 자동발송·쓰기 정지 → 일관 복구 기준점·전달 증거 보존 → 운영 독립 이그레스 차단 드롭인 적용·확인 → Track C 마이그레이션 적용 → `dart_delivery_policy id=1` `suppress_telegram=true` 직접 확인 → 운영 유닛 가드 env 적용 확인 → 후보 `75b90adb` 배포·기동 → API/웹/원장/전달 상태 확인 → 승인 DART 수집 허용 → 제한 실가동 관찰·중단 조건 감시) 진입 승인 여부를 판정해 주세요. 이때 **단독 수신 기준(수신자를 운영자 1인으로 한정) 텔레그램 실발송 ON으로 전환하는 선택지**를 PHASE-B 범위에 포함해 승인할 수 있는지도 함께 판정해 주세요(전체 실가동·억제분 재전송은 PHASE-C 별도 유지).
3. **남은 승인 필요 항목**: 위 결과는 PHASE-A 실행 증거이며, 운영 서비스 정지·재기동, 운영 드롭인·방화벽 변경, 운영 DB 마이그레이션, 후보 배포·기동, 승인 DART 수집, 텔레그램 실발송은 **어느 것도 실행하지 않았고 별도 승인 대상**이다.

## 표준 문구

"안전 경계 유지 + 비차단 분리 + 실가동 최단 경로"

"안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

```json
{"d03_only": true, "iaas_mixed": false, "approval_issued": false, "operationalCutoverReady": false, "phase_a_executed": true, "phase_a_closure_requested": true, "phase_b_approval_requested": true, "phase_b_telegram_real_send_on_single_recipient_option_requested": true, "external_collection_authorized": false, "external_collection_performed": false, "product_merge_authorized": false, "production_db_write_authorized": false, "deployment_authorized": false, "telegram_real_send_authorized": false, "product_repo_push_authorized": false, "public_audit_repo_publish_authorized": true}
```
