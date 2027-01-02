# 🚀 D-03 PHASE-B B-1 — 최초 무발송 제한 실가동 전환 결과

- **작성 시각**: 2027-01-02T02:16:00Z (UTC) · 최종 스냅샷 관측 2027-01-02T02:14:33Z (UTC)
- **승인**: HK `#186769` — `① D-03 B-1 (최초 무발송 제한 실가동) 지금 바로 전환 실행 (추천)`
- **인실행 경계 확인**: B-1 실행 중 HK 선택 `① IPAddressAllow에 OCI 내부 DNS(/32 1개)만 추가 (추천 — 텔레그램 차단 유지)` — 근거·경위는 §6
- **근거 감사**: `v8.68-PHASE-A-OS-INDEPENDENT-AUDIT` · **근거 B-0**: `d03-phase-b-b0-result-20270102.json` (`B-1 READY`)
- **경계**: Telegram 실발송 **0** · 파괴적 DDL 롤백 **0** · 구버전 자동 재기동 **0** · `rhk103/dart` 쓰기 **0** · `iaas` 접촉 **0**. 통제된 정지 2회(§2·§6), 재기동 1회(옵션 ① 적용).

## 0. 결론

| 항목 | 결과 |
|---|---|
| **정본 지문 (VM 배포 전·후)** | **PASS** — API `85e149e9…`(198파일) · Admin `e4163111…`(104파일) · migration `24cd9e94…` 일치. 구 `00f469f8…` 미사용 |
| **통제된 정지 → 백업 → 이그레스 차단 → Track C → 가드 env → 배포 → 기동 가드 통과** | **PASS** |
| **운영 서비스 신규 상태** | **active/running** · commit `75b90adb` · version `20270102-0103` · `MainPID=1313423` · `NRestarts=0` · 기동 `Sat 2027-01-02 02:07:07 GMT` · healthz 200 |
| **무발송 가드** | **PASS** — `suppress_telegram=true` · `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` · `"Telegram suppression verified"` 로그 확인 |
| **이그레스 실측 (`EFFECTIVE-PRODUCTION-EGRESS-VERIFICATION`)** | **PASS** — DART만 허용(35~37ms 성공), Telegram·비승인 IPv4 차단(4초 후 EAGAIN), IPv6 경로 없음 |
| **Telegram 실발송** | **0건** — 청크 2,762행·max id 3,416·상태·attempts 합 2,790 전부 불변, send 시도 0 |
| **API·공개·관리자·원장** | **PASS** — healthz 200 · 공개 stats/disclosures 이전과 동일 바이트 · 관리자 무인증 401 · SPA 200 · 원장 핵심 행 수 불변 |
| **EXT-PA-02 (실제 수집 관찰)** | **PARTIAL** — 승인 DART 경로 동작 확인(OpenDART API 130회 성공 · realtime-poll 1 cycle 완료 failed 0). **영업일 신규 공시 처리 관찰은 미도래(남음)** |
| **B-2 / B-3 (단독 수신 실발송)** | **HOLD** — 단일 수신자 최종 발송 경계 강제 장치 없음(B-0 판정 유지) |

## 1. 단계 0~10 결과 (실측값)

| 단계 | 결과 | 실측 |
|---|---|---|
| 0 평가창 직전 사전검사 | **PASS** | 01:52:51Z — active/running · MainPID 1722439 · 기동시각 `Wed 2026-12-23 11:39:29 GMT` · NRestarts 1 · 릴리스 `2d06f523…` · healthz 200 `20261223-0839` · 드롭인 3종 SHA B-0와 동일 · 디스크 63%(여유 11.87GB) · 최신 백업 `dart-20270101T182001Z` gzip OK · IPv6 기본라우트 0·전역주소 0 · 정책 테이블 없음·Track C 인덱스 0 · 큐 `resolved:51,sent:2711` · d03 잔존 0 → **B-0 대비 설명 불가 변경 0** |
| 1 승인 기록 | **PASS** | HK `#186769` 기록 |
| 2 통제된 정지 | **PASS** | `stop_rc=0` → inactive/dead · MainPID 0 · 리스닝 3000 0 · cgroup 프로세스 0 · node 프로세스 0 · 12초간 재활성화 없음 |
| 3 백업 + 증거 보존 | **PASS** | `dart-20270102T015838Z-b1-precutover.sql.gz` · 80,332,196B · `gzip -t` OK · sha256 `1fd59a55026b7d01629ba32d2208ef2f34d57952fe9b6ad2326d05b1384ab2a1` · 54개 COPY 테이블 · 백업 9개 보관(기존 8개 불변) · 유닛/드롭인 3종 원본 + 구 릴리스 tar(40,716,796B, sha `a7ae9611…`) 보존 · 구 릴리스 디렉터리 존치 |
| 4 이그레스 차단 드롭인(v1) | **PASS** | `zz-b1-egress-deny.conf` sha `ce72c2ef…` · `IPAddressDeny=any` → 유효 `::/0` + IPv4 전체 · `IPAddressAllow=localhost + 승인 DART IPv4 /32 2개`(실행 시점 해석, 해석 집합 sha16 `861f34a5…`, 허용 설정 sha16 `740d3674…`) · 슬라이스 IP 규칙 없음 |
| 5 Track C 마이그레이션 1회 | **PASS** | sha `24cd9e94…` 대조 후 1회 적용 `rc=0`(BEGIN~COMMIT) · `dart_delivery_policy` 1행 `suppress_telegram=true` · 컬럼 5개·전달신원 인덱스 2개·기타 인덱스 2개 생성 · 행 수 17,702/2,762/64/47,964 불변 · 백필 0(logical_key·chat_id NULL 유지) |
| 6 가드 env 드롭인 | **PASS** | `zz-b1-cutover-guard.conf` sha `ab23691d…` · 유효 Environment에 `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` · `/etc/dart-monitor.env`(키 13개)에 해당 키 없음(덮어쓰기 없음) |
| 7 정본 릴리스 배포 | **PASS** | tar `d03-b1-release-75b90adb.tar.gz` sha `0e8ed98a…` VM에서 검증 · 새 릴리스 `/opt/dart-monitor/releases/75b90adb8a389ab85c08e732f7b1f7252b521613`(245,514,671B·306파일) · **전환 전** API/Admin/migration 지문 PASS · current 심볼릭 원자 전환 `rc=0` · **전환 후** current 경유 재확인 PASS · build stamp `20270102-0103/75b90adb/2027-01-02T01:03:33+09:00` · 구 릴리스 보존 |
| 8 기동 + 가드 통과 | **PASS (2차)** | 1차(02:01:08Z) 가드가 fail-closed 차단(§6 B1-INC-01) → 소유권 정정 → 2차(02:02:17Z) `t+1s` 가드 통과 · blocked 0 · 검증 로그 1 · active/running MainPID 1311505 · healthz 200 `75b90adb` · 정책 true |
| 9 실측 검증 | **PASS** | §3·§4·§5 (공개 API 이전과 동일 바이트, 관리자 401, SPA 200, 원장·청크 불변) |
| 옵션 ① DNS 허용 추가 + 재기동 | **PASS** | `zz-b1-egress-deny.conf` sha `f2c93e58…` · 허용 설정 4항목(sha16 `4d61f979…`) → 유효 5항목(sha16 `3c089157…`) · restart rc 0 · `t+1s` 가드 재통과 · MainPID 1313423 · NRestarts 0 · healthz 200 |
| 최종 스냅샷 | **PASS** | 02:14:33Z — 서비스 정상·가드 유효·정책 true·잔존 d03 자원 0·임시 tar 정리 |

## 2. 운영 `dart-monitor` 신규 상태 (최종)

| 항목 | 값 |
|---|---|
| 상태 | **active / running**, enabled · Restart=always · NRestarts **0** |
| 기동 시각 | `Sat 2027-01-02 02:07:07 GMT` |
| MainPID | **1313423** |
| 릴리스(current) | `/opt/dart-monitor/releases/75b90adb8a389ab85c08e732f7b1f7252b521613` (파일 306개) |
| healthz | 200 · `{"status":"ok","version":"20270102-0103","commit":"75b90adb","buildTime":"2027-01-02T01:03:33+09:00"}` |
| `dart_delivery_policy` | `id=1 · suppress_telegram=true` · owner `dart_app` |
| 가드 env | 유효 Environment에 `DART_CUTOVER_REQUIRE_SUPPRESS_TELEGRAM=1` |
| 이그레스 유효 정책 | `IPAddressDeny=any`(유효: IPv6 전체 `::/0` + IPv4 전체 `/0`) · `IPAddressAllow` 유효 5항목 = 루프백(IPv4 /8·IPv6 루프백 /128) + 승인 DART IPv4 /32 2개 + VCN 내부 DNS 리졸버 /32 1개 (IP 원문 미기재, 집합 sha16 `3c08915790ae38cf`) |
| 드롭인 | 기존 3종 SHA 불변(`10-postgres 831af6f7…`, `ipv4 a2968a75…`, `power-map 728014dd…`) + 신규 2종 `zz-b1-cutover-guard.conf ab23691d…`, `zz-b1-egress-deny.conf f2c93e58…` |
| 백업 | 9개 보관(최신 `dart-20270102T015838Z-b1-precutover.sql.gz`) |
| 릴리스 목록 | 4개(구 `2d06f523…` 포함 전부 보존) |
| 잔존 임시 자원 | d03 유닛 0 · `/run/systemd/system/d03-*` 0 · `/var/tmp/d03-*` 0 · VM 스테이징 tar 삭제 |

## 3. `EFFECTIVE-PRODUCTION-EGRESS-VERIFICATION` (실측)

**정책 출처**: `systemctl show dart-monitor.service -p IPAddressDeny -p IPAddressAllow` 실제 유효값.
**방법**: 같은 호스트에서 (a) 정책 없는 대조군과 (b) 운영 유닛의 유효 IP 정책과 **동일한 속성**의 일시 프로브 유닛(oneshot, `--wait --collect`, 종료 후 잔존 0)으로 bare TCP connect 비교. 주소는 실행 시점 해석, 결과는 sha16만 기록.

| 대상 | 대조군(정책 없음) | 제한 유닛(운영과 동일 정책, DNS 허용 후) |
|---|---|---|
| 루프백 API healthz | 200 | **200** |
| 승인 DART 1 | 성공 40ms | **성공 36ms** |
| 승인 DART 2 | 성공 35ms | **성공 35ms** |
| Telegram API | 성공 225ms | **차단 — 4,003ms 후 EAGAIN** |
| 비승인 IPv4 1 | 성공 1ms | **차단 — 4,004ms 후 EAGAIN** |
| 비승인 IPv4 2 | 성공 1ms | **차단 — 4,004ms 후 EAGAIN** |
| IPv6 비루프백 | ENETUNREACH | **ENETUNREACH** |
| DNS 조회(DART 2개 호스트) | 성공(v4 1·v6 0) | **성공(v4 1·v6 0)** |

- **v1(DNS 허용 전, 02:04:02Z)**: 같은 조건에서 DART 리터럴 IP 연결만 성공(37/35ms), Telegram·비승인 차단, **DNS만 `gaierror` 실패**.
- **정책 귀속**: 동일 시각·동일 대상에 대해 대조군은 모두 성공, 제한 유닛은 DART만 성공 — 정책 적용에 따른 선택적 차이 실증.
- **운영 프로세스 자체 관찰**: node의 비루프백 **ESTAB 연결 0** · Telegram API IPv4로의 TCP connect가 **SYN-SENT**에 머물고 ESTAB 전환 없음(OS IP 필터) · 재기동 후 Telegram getUpdates 실패 10회(전부 실패, 성공 0).
- **IPv6**: `IPAddressDeny=any`가 IPv6 전체 포함, 전역 IPv6 기본라우트 0·전역주소 0, DART 도메인 AAAA 0건, 허용 목록에 IPv6 비루프백 없음.
- **잔여 위험**: IP 필터는 목적지 IP 기준. DNS가 다른 주소를 돌려줘도 허용 목록 외 연결은 차단되며, DART IPv4가 바뀌면 재해석·드롭인 갱신이 필요하다.

## 4. DB 전후 비교 (정책·원장·전달 증거)

**변경 전 스냅샷**: 2027-01-02T01:59:18Z (통제된 정지·새 백업 직후) · **최종 스냅샷**: 02:14:33Z · 테이블 54 → 55

| 테이블 | 전 | 후 | 설명 |
|---|---:|---:|---|
| `dart_delivery_policy` | 없음 | 1 | Track C 마이그레이션 정책 행(`suppress_telegram=true`, owner `dart_app`) |
| `dart_collection_runs` | 9,962 | 9,963 | 02:03:12Z realtime-poll 1건 — **DNS 허용 전** 정책에서 `api_error/network_error ENOTFOUND`(#11809) |
| `dart_events` | 47,964 | 47,965 | boot 자본원장 재구성 배치 이벤트 **#2339135** (`회사 1667곳 재구성(실패 0, 건너뜀 1), 보류 회차 334건, 보류 기준선 1곳`) |
| `dart_power_map_edges` | 23,618 | 23,641 | 부팅 Power Map warm-up 정상 증가(+23) |
| `dart_telegram_polling_incidents` | 1,342 | 1,343 | getUpdates 차단 실패 3회 연속 기록 1행(발송 증거 아님) |

**불변(핵심)**: `dart_disclosures` 17,702 · 상태 `quarantined:17,sent:2013,skipped:15672` · `company_capital_events` 32,822 · `company_bond_tranches` 3,491 · `dart_digest_runs` `preview:2,sent:62` · `dart_recovery_queue` `exhausted:312,recovered:185`.

**Track C 스키마**: 컬럼 `dart_disclosures.dispatch_generation`, `dart_telegram_chunks.chat_id/generation/logical_key`, `dart_digest_runs.generation` · 인덱스 `dart_telegram_chunks_delivery_identity_g0_unique`, `…_delivery_identity_unique`, `…_delivery_unknown_idx`, `dart_disclosures_status_dispatch_idx`.

**boot 자본원장 재구성(앱 자체 정상 동작, 시작 3분 후)**:
- correction label maintenance 완료 02:10:34Z (candidates 29 · corpsChecked 18 · repaired 10 · kept 19 · skipped 0)
- enrichment 완료 02:12:31Z — **OpenDART API 130회 호출 성공** · filledTranches 0 · error null (1차 기동 때는 DNS 차단으로 calls 0)
- maintenance 완료 02:12:58Z — corps 1,667 · rebuilt 1,666 · skipped 1 · **failed 0** · pending 334 · pendingBaselines 1 · 품질 불변식 위반 0 (trancheWithoutCorpBaseline 223은 기존 상태)
- 1차 실행(02:05:17Z 시작)은 02:07:07Z 재시작으로 중단됐고, 완료 재실행이 전 법인을 재구성해 최종 상태 복원. `company_bond_tranches`가 재구성 중 3,491↔3,492로 ±1 변동(완료 후 3,491=전환 전과 동일) — **B-0에서 관측한 1행 차이(3,492 vs 3,491)의 원인으로 설명됨**.

## 5. Telegram 무발송 증거

- 정책 `suppress_telegram=true` 전 기간 유지 · 가드 env `=1` 유효 · `"Limited cutover startup: Telegram suppression verified (suppress_telegram=true)"` 로그 2회(2차 기동·옵션 ① 재기동) · blocked 로그 0.
- `dart_telegram_chunks`: 행 2,762 · max id 3,416 · 상태 `resolved:51,sent:2711` · attempts 합 2,790 · logical_key/chat_id NOT NULL 0 — **전후 완전 불변, 신규 행 0**.
- send 계열 시도 0건(journal grep 0).
- **주의(계획서 문구와 차이)**: `getUpdates` polling 시도는 남아 있으며(재기동 후 10회) 전부 OS 차단으로 실패(성공 0). 즉 "연결 성공 0"은 충족, "연결 시도 0"은 아니다 — suppress 정책은 발송(send) 경로를 막고 polling 자체는 막지 않는 제품 동작이다.

## 6. 진행 중 사건 2건

**B1-INC-01 (해결됨) — 첫 기동 가드 차단**
- 1차 기동(02:01:08Z)에서 가드가 `permission denied for table dart_delivery_policy`(42501)로 **설계대로 기동 차단(exit 1, auto-restart 반복, 중단 시 NRestarts 4)**.
- 원인: Track C 마이그레이션을 `postgres` 롤로 적용해 신규 테이블 소유자가 `postgres` → 앱 롤 `dart_app`에 SELECT 권한 없음.
- 조치: 즉시 `systemctl stop`(02:01:56Z) → `ALTER TABLE public.dart_delivery_policy OWNER TO dart_app`(02:02:12Z, rc 0, 다른 앱 테이블과 동일 소유) → `dart_app` 권한·`SET ROLE dart_app` 읽기(1|true)·신규 인덱스 소유자 확인 → 2차 기동 가드 통과. 데이터 변화 없음.
- 절차 빈틈: B-1 절차에 "마이그레이션 후 신규 객체 소유권/권한을 앱 롤과 일치" 단계가 없었다 → 다음 전환 절차에 추가 필요.

**B1-INC-02 (HK 인실행 선택으로 해결) — DNS 리졸버가 허용 목록 밖**
- B-0 규칙(localhost + DART IPv4만)으로는 VM DNS 리졸버로 가는 DNS가 OS 필터에 막혀 DART **호스트명** 조회 불가(02:03:12Z realtime-poll #11809 `ENOTFOUND`).
- HK 선택 ①: `IPAddressAllow`에 **OCI VCN 내부 DNS 리졸버 /32 1개만** 추가(링크로컬) → 재기동·가드 재통과·프로브 재검증. Telegram·비승인 IPv4 차단 유지, DART 정상(DNS v4 1·v6 0, 연결 35~36ms).
- 이후 realtime-poll 1 cycle 정상 완료(`responseCount 0 · failed 0`, 02:07:38Z) · boot enrichment OpenDART API 130회 성공.

## 7. 남은 단계 (명확 구분)

| 항목 | 상태 |
|---|---|
| **EXT-PA-02 실제 수집 경로 관찰** | **PARTIAL** — 승인 DART 경로 동작은 확인(OpenDART 130회 성공, realtime-poll 완료 failed 0). **다음 영업일 신규 공시 유입 시** 수집→원문 저장→추출·업무판정→API·웹·원장 반영·Telegram 0 관찰이 남음(토요일이라 신규 공시 0건) |
| **B-2 / B-3 단독 수신 실발송** | **HOLD** (`HOLD_PRODUCT_CANNOT_ENFORCE_SINGLE_RECIPIENT`) — 단일 수신자 최종 발송 경계 강제 장치 없음(B-0 판정 유지), 별도 준비·승인 필요 |
| 후속 | DART IPv4 변경 감시·재해석 / B-1 절차서에 소유권 정상화 항목 추가 |

## 8. 미확인·한계

- 모니터링 기간이 짧다(첫 기동 02:02:17Z → 최종 스냅샷 02:14:33Z, 약 12분). 장기 관찰은 EXT-PA-02 몫.
- boot 자본원장 재구성 후 금융 값 자체의 전후 동일성은 이번 B-1에서 별도 재계산하지 않았다(FIN-DIFF는 B-0에서 정본 dist로 842사·2,003행 대조 PASS). 완료 로그상 failed 0·불변식 위반 0, 행 수는 전환 전과 동일.
- 기동 직후 Power Map warm-up으로 healthz가 수십 초 000이던 구간이 있었고(02:02:43Z) 02:03:00Z에 200·생존 재확인.
- Telegram getUpdates polling 시도는 계속 발생(차단·실패, 성공 0). "시도 0건"이 요구되면 제품 레벨 별도 조치 필요.
- 익명화: IP·호스트명·OCID·이메일·chat id·토큰·`.env` 값 미기재. 주소·수신자 값은 개수/해시 접두만 기록.

## 9. 패키지

- 결과 JSON: `downloads/d03-phase-b-b1-result-20270102.json`
- 요약 보고서: `downloads/d03-phase-b-b1-summary-20270102.md`
- 민감정보 스캔: `downloads/d03-phase-b-b1-sensitive-scan-20270102.json` · `downloads/d03-phase-b-b1-PASS_0_HITS.txt` / `.json` · **`PASS_0_HITS`**
- 무결성: `downloads/d03-phase-b-b1-SHA256SUMS.txt`
