# 01 — `IAAS-FIELD-ENV-BOUNDARY-01` 구축안·초안 (DRAFT · HK 결정 준비용)

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01` (Astra Handover v14.40 §17.4 권고 작업 ID)
- 성격: **로컬 초안(`DRAFT`) — 승인 발급이 아니며 아무것도 실행되지 않았다.**
- 기준: `04-ENV-PRECHECK-01`(2027-01-01 21:05 KST) · Astra Handover v14.40 §8.2·§17.4·§21 · HK `BILLING-EVIDENCE-01`(2027-01-01, `06-BILLING-EVIDENCE-01.md`)
- 경계: `iaas_only=true` · `d03_mixed=false` · `approval_issued=false` · `real_execution=BLOCKED` · VM 파일/서비스/사용자/방화벽 변경 0 · GitHub 쓰기/App 변경 0 · 외부 AI 모델 호출 0 · `rhk103/DART-` push 0
- 이번 초안에서 실제로 한 것: 읽기 전용 재확인(SSH 도구 목록·bwrap 조합 프로브·`nft -c` 문법검사), 로컬 `bash -n`/`py_compile`/`/tmp` 로직 시험, 문서 작성. **운영 VM 변경 0.**

---

## 0. HK 결정용 한눈 요약

### 0.1 4개 `CHANGE_REQUIRED` → 해결 컴포넌트

| # | ENV-PRECHECK-01 항목 | 이번 구축안의 해결 | Astra v14.40 EB 매핑 |
|---|---|---|---|
| 1 | `os_and_watcher_isolation_feasibility` (ENV-03) | bubblewrap 기본거부 마운트 샌드박스(툴 존/클라이언트 존 분리) + (Option B) 비특권 전용 사용자 `iaas-audit` | EB-01(감사자·개발자·감시기 분리), EB-02(DB·자격증명 격리) |
| 2 | `external_egress_enforcement` (ENV-05) | 툴 존 `--unshare-all`(루프백만) + (Option B) uid `iaas-audit` 한정 nft 테이블 `inet iaas_egress`(승인 호스트 TCP 443만, DNS 차단) | EB-03(승인 외 전송 차단) |
| 3 | `independent_collector_and_evidence_store_feasibility` (ENV-06) | root 소유 append-only 수집기 `/var/lib/iaas-evidence`(기존 `DurableStore` 해시체인과 바이트 호환) + GitHub `iaas-evidence` + (선택) 공개 witness 저장소 | EB-04(독립 수집기), EB-05(증거 저장소) |
| 4 | `actual_hk_decision_authority_resolution` (ENV-07) | **HK 본인 기기 전용 ed25519 서명 키**로 서명하는 `iaas.hk_decision.1` 결정 원장 + 오프라인 검증기(`verify-hk-decision.sh`) | EB-06(실제 HK 권한 원장) |

### 0.2 권고: **Option B** (추가 비용 0 · `opc` sudo·DART 서비스·firewalld 무변경)

- **Option A**(bwrap 래퍼만, 새 사용자·sudo·방화벽 변경 0): 가장 가볍고 즉시 가능하지만 **승인된 감사 클라이언트의 egress 허용목록이 강제되지 않고**, 비-root `opc` 프로세스(DART 서비스·`codex-watch`·runner)가 감사 산출물과 증거 원장을 읽고 쓸 수 있다. → ENV-03·05·06을 "완전히" 닫지 못한다.
- **Option B**(권장): 새 시스템 사용자 `iaas-audit` + uid 한정 nft 테이블 + root 소유 수집기 + HK 서명 원장. **`opc`의 sudo는 그대로 두고, DART 유닛·firewalld 존·기존 `ip filter`/`ip6 filter` 테이블은 건드리지 않는다.** 변경은 "추가"만 한다(롤백 = 추가물 삭제).
- **둘 다 못 막는 것(정직)**: root 승격이 가능한 `opc`가 침해되면 감사 경계·로컬 원장·nft 규칙 모두 우회/변조 가능하다. 이는 ENV-PRECHECK-01이 이미 기록한 구조적 한계이며, 별도 호스트 또는 `opc` sudo 축소(둘 다 별도 승인·높은 영향) 없이는 해소되지 않는다 → `04-HONEST-LIMITS.md`.

### 0.3 지금 HK가 정하면 되는 것 (상세 체크리스트는 `03-HK-APPROVAL-CARD-DRAFT.md`)

1. `BILLING-EVIDENCE-01` 익명화 관측 사실 수용 여부(아래 §5, `06-BILLING-EVIDENCE-01.md`) — 추가 확인 필요 항목 1개: 화면 하단 잘림으로 **서버측 결제 수단 등록 여부 미확인**.
2. **Option A / Option B 선택**(권고: B). 선택 전까지 어떤 적용도 하지 않는다.
3. `rhk103-iaas-lab`에서 **Pickle App 일시중지**(TRACK A, 실행 시점 HK 조작) + 복원은 별도 `RESTORATION` 결정.
4. **HK 서명 키** 도입(본인 기기에서 생성, 공개키만 전달) + 4개 결정 유형 서명 절차 수락.
5. `codex-watch` 동시 사용 처리(유지 vs 파일럿 기간 일시 중지 — 별도 결정).
6. (선택) 공개 witness 저장소 생성 동의 여부.
7. `IAAS-FIELD-ENV-BOUNDARY-01` 구현·시험 착수 승인. **`FIELD-PILOT` 승인과는 별개이며, 이 초안은 `FIELD-PILOT` 승인을 요청하지 않는다.**

---

## 1. 기준 사실 (ENV-PRECHECK-01 + 이번 읽기 전용 재확인)

| 항목 | 관측값 | 출처 |
|---|---|---|
| OS/커널 | Oracle Linux Server 9.8, kernel `6.12.0-208…el9uek.aarch64`(UEK) | 이번 읽기 전용 확인 |
| 대화형 계정 | `root`, `opc`(uid 1000, 그룹 `adm`·`systemd-journal`)뿐 | ENV-PRECHECK-01 |
| `opc` 권한 | `sudo (ALL) NOPASSWD: ALL` (`/etc/sudoers.d/90-cloud-init-users`) | ENV-PRECHECK-01 |
| DART/감시 서비스 | active 유닛(모두 `User=opc`): `dart-monitor`·`dart-collab`·`codex-watch`·runner `oracle-dart2`(`actions.runner.rhk103-dart.oracle-dart2`). `dart-collab-ghsync` 유닛은 존재하나 inactive. `codex-watch` 인자에 `network_access=true`, 마지막 활동 2026-12-26 14:43 GMT | ENV-PRECHECK-01 + 이번 active 확인 |
| PostgreSQL runner | `oracle-dart2`(self-hosted runner)도 `opc` | ENV-PRECHECK-01 |
| bubblewrap | `/usr/bin/bwrap` 0.6.3. `--unshare-all`(루프백만)·`--share-net`·`--tmpfs`+`--ro-bind` 파일 조합 **이번 프로브 rc=0** | 이번 프로브 |
| nftables | `/usr/sbin/nft` v1.0.9. 현재 테이블: `ip filter`, `ip6 filter`, `inet firewalld`. `sudo nft -c -f -`(적용 아님)로 이번 초안 규칙 **문법 rc=0** | 이번 프로브 |
| OpenSSH | `openssh-clients 9.9p1` (`/usr/bin/ssh-keygen` — `-Y` 지원) | 이번 확인 |
| 기타 도구 | `python3`·`jq`·`git`·`gpg`·`setpriv`·`systemd-run`·`timeout`·`chattr`·`visudo` 있음. `socat`·`slirp4netns`·`pasta`·`minisign`·`sqlite3` 없음 | 이번 확인 |
| codex CLI | `/home/opc/.npm-global/bin/codex` `codex-cli 0.178.0`, 트리 721 MB. `node`는 `/usr/local/bin/node` v22.23.5 | 이번 확인 |
| `opc` 홈 | `/home/opc` 700 `opc:opc` · `.codex` 755 · `auth.json` 600 `opc:opc`(내용 미열람) | 이번 확인 |
| `rhk103/dart` | private, 개인 네임스페이스, 워크플로 3개 모두 self-hosted | ENV-PRECHECK-01 |
| `rhk103-iaas-lab/iaas-evidence` | private org 저장소, 비어 있음. Pickle App `code`·`actions`·`issues`·`pull requests` 쓰기(All repositories) | ENV-PRECHECK-01·`03-HK-E02-B` |
| GitHub Free 확인 | private org 저장소 rulesets 조회 → **HTTP 403 "Upgrade to GitHub Pro or make this repository public…"**. protected branches/rulesets는 공개 저장소에서만 Free 제공(GitHub Docs) | 이번 GitHub 읽기 전용 확인 |
| `rhk103/DART-` | **public** 저장소, 현재 protected=false·rulesets `[]`(기능 자체는 사용 가능) | 이번 GitHub 읽기 전용 확인 |
| 비용 증빙 | 크레딧 잔액 `0 / US$0.00` · 자동 충전 `OFF` · 주간 2% 사용(잔여 98%) · 5시간 10% 사용(잔여 90%) · `credits_used 0` | HK UI 증빙(`06-BILLING-EVIDENCE-01.md`) |

---

## 2. 4개 항목 해결 설계

### 2.1 ENV-03 — OS·감시기 격리 (EB-01·EB-02)

**설계: 기본거부(default-deny) bubblewrap 샌드박스 2존** — `02-SCRIPTS-DRAFT/run-isolated-audit.sh`

- 공통: `--unshare-all --die-with-parent --new-session --clearenv --cap-drop ALL`. 샌드박스 루트에는 `/usr`(읽기 전용)과 최소 `/etc` 파일(`ld.so.cache`, `ssl`, `pki`, `localtime`, `passwd`, `group`, `nsswitch.conf`)만 붙이고, `/home/opc`·`/home/opc/dart*`·`/opt/dart-*`·`/var/lib/postgresql`·`.codex/auth.json`은 **마운트 자체를 하지 않는다**. 입력은 **승인된 비민감 사본만** `/input` 읽기 전용으로, 출력은 per-run `/output` 쓰기로 붙인다.
- **`tool` 존**(감사 대상 코드·검사 스크립트 실행): `--unshare-all` → 루프백만 보임. 외부 통신 불가, sudo 불가.
- **`client` 존**(승인된 감사 클라이언트, 예: `codex exec`): `--unshare-all --share-net` + CLI 트리 읽기 전용 마운트(`/opt/codex-cli`) + 승인 auth를 tmpfs `CODEX_HOME` 안에 **읽기 전용**으로 바인드(공유 `auth.json` 원본 **쓰기 금지** → 토큰 회전으로 `codex-watch`를 깨뜨리지 않음) + 승인 호스트만 적은 `/etc/hosts`.
- **감시기(`codex-watch`)**: 서비스·유닛·인자·자격증명 **변경 없음**. 감사 프로세스가 `/home/opc/codex-collab`·`/home/opc/dart-collab`·`auth.json`에 접근할 수 없게 만드는 것이 이번 격리의 목표다. 감시기 자체의 `network_access=true`와 같은 계정 사용은 별도 항목(ENV-01/02·HK 결정)으로 남긴다.

| | Option A (bwrap만) | Option B (권장) |
|---|---|---|
| 감사 프로세스 → DART DB·소스·자격증명 차단 | **차단**(마운트 기본거부 + 별도 uid 없음) | **차단**(동일 + 전용 uid) |
| 비-root `opc` 프로세스 → 감사 산출물·증거 원장 | 접근 가능(같은 `opc` 소유) | **차단**(`iaas-audit`·root 소유, `opc` 비소속) |
| 감사 프로세스 → 호스트 sudo 승격 | 샌드박스 안 sudo 불가(마운트에 `/etc/sudoers` 없음) | 동일 + `iaas-audit` 자체가 sudo 거의 없음(헬퍼 2개만) |
| compromised root-capable `opc` | **못 막음** | **못 막음**(정직) |

### 2.2 ENV-05 — 외부 통신 차단 (EB-03)

**원칙: 호스트 방화벽(firewalld 존, 기존 `iptables`/nft `ip filter`)은 절대 건드리지 않는다.** DART·SSH 무영향.

1. **툴 존**: `--unshare-all` → 새 네트워크 네임스페이스에 `lo`만 존재(이번 프로브 확인). 승인 외 전송 불가.
2. **클라이언트 존 (Option B)**: root 소유 nft 테이블 `inet iaas_egress` 하나를 **추가**한다.
   - 매칭은 `meta skuid <iaas-audit의 uid>`뿐. `opc`(DART) 트래픽은 한 줄도 매칭되지 않는다. 체인 policy는 `accept`(기본 허용 유지).
   - 허용: loopback, 그리고 `/etc/iaas/egress-allowlist.conf`(root 소유)에 HK/Astra 승인으로 적힌 호스트의 **현재 해석 IP로 TCP 443만**. 나머지(모든 DNS 포함)는 `drop`.
   - 호스트 목록이 비어 있으면 **전면 차단(FAIL_CLOSED)**.
   - 클라이언트 샌드박스에는 `/etc/resolv.conf`를 넣지 않고, 승인 호스트를 런타임에 미리 해석한 `/etc/hosts`만 넣는다 → DNS 기반 우회·외부 질의 불가.
3. **클라이언트 존 (Option A)**: 호스트 네트워크(`--share-net`, `opc` 권한) → **egress 허용목록이 강제되지 않는다(잔여 위험으로 명시)**.
4. 롤백: `sudo nft delete table inet iaas_egress` 한 줄.

### 2.3 ENV-06 — 독립 수집기·증거 저장소 (EB-04·EB-05)

새 증거 시스템을 만들지 않고 Astra §11.2 지시대로 **기존 계약(`DurableStore` 해시체인) 재사용 + 권한 분리**만 한다.

1. **로컬 수집기(Option B)**: `/usr/local/sbin/iaas-collector`(root:root 0755, python3).
   - 원장: `/var/lib/iaas-evidence/<case>.jsonl` (`root:iaas-audit`, 파일 0640, 디렉터리 0750).
   - 레코드 형식은 `src/store.py`의 `append_evidence`와 **동일 필드·동일 정규 JSON sha256 규칙**(`seq`, `case_id`, `prev_sha256`, `event`, `data`, `recorded_at`, `sha256`). 기존 `verify_evidence`가 그대로 검증 가능.
   - `iaas-audit`는 sudoers의 `iaas-collector append *` 한 줄로 **append만** root 권한으로 호출, 읽기·검증(`verify`/`head`)은 그룹 읽기 권한으로 직접. append는 이전 체인이 깨져 있으면 기록 거부(FAIL_CLOSED). 로컬 `/tmp` 시험에서 append 2건 → verify OK, 변조 시 `EVIDENCE_HASH_MISMATCH`·append 거부 확인(`02-SCRIPTS-DRAFT/LOCAL-LOGIC-TEST.log`).
   - `opc` 비-root 프로세스(DART·`codex-watch`·runner)는 이 디렉터리에 접근할 수 없다. 단 `opc`는 sudo가 가능하므로 **root-capable `opc`에는 tamper-proof가 아니라 tamper-evident**(해시체인)다.
2. **외부 저장소**: `rhk103-iaas-lab/iaas-evidence`(private).
   - 실행 시점 **Pickle App 일시중지**(TRACK A 별도 승인) 후에는 HK만 write한다.
   - **GitHub Free 현실(이번 API·문서 확인)**: private org 저장소는 rulesets·protected branches 불가(API 403 "Upgrade…"), required signed commits·force-push 차단·태그 보호를 플랫폼이 강제하지 못한다. → 외부 저장소는 "접근 통제(App 일시중지) + 사본 보관"이지 "불변 append-only"가 아니다.
3. **변조 탐지 보강(선택)**: 체인 head 해시를 **공개 저장소**(예: 새 공개 저장소, `rhk103/DART-`는 D-03과 충돌하므로 지양)에 기록하고, 공개 저장소는 Free에서도 rulesets 사용 가능(GitHub Docs + DART- rulesets 조회 가능 확인)하므로 "signed commits required(bypass 없음)·force push/delete 금지"를 켜면 **HK 서명 커밋만 허용하는 외부 witness 원장**이 된다. 공개되는 것은 해시·건수·케이스 ID뿐(민감 데이터 없음). 새 저장소 생성·ruleset 적용은 **별도 HK 승인**이며 이 초안은 아무것도 만들지 않았다.
4. **증거 보존**: 롤백 스크립트조차 `/var/lib/iaas-evidence`·`/srv/iaas/input`을 기본 보존한다(삭제는 별도 `--purge-evidence` + 전용 토큰 필요).

### 2.4 ENV-07 — 실제 HK 결정 권위 (EB-06)

**설계: HK 본인 기기 전용 ed25519 키로 서명한 `iaas.hk_decision.1` 결정 레코드** — `02-SCRIPTS-DRAFT/hk-decision.schema.json`, `verify-hk-decision.sh`

- 키: HK **본인 기기에서만** `ssh-keygen -t ed25519` 생성(권장 passphrase). **개인키는 워크스페이스·VM·GitHub에 절대 넣지 않는다.** 공개키 한 줄만 `allowed_signers`(예: `hk namespaces="iaas-decision" ssh-ed25519 <HK_PUBLIC_KEY>`)로 고정한다. (기기 생성 명령은 `ssh-keygen -t ed25519 -C "iaas-hk-decision" -f <키파일>` 형태. 이 패키지는 어떤 키도 생성·포함하지 않았다.)
- 레코드: `schema`, `decision_id`, `decision_type`, `action(ISSUE|REVOKE)`, `case_id`, `authority:"HK"`, `issued_by_non_hk:false`, `issued_at`, `valid_from`, `valid_until`, `revoked`, `decision_scope`, `target`, `evidence_refs`, (ACCEPTANCE면) `authority_proof`(기존 `iaas.hk_authority_proof.1`과 동일 필드·값, `decision:"ACCEPT"`).
- 서명: 파일 **바이트 전체**에 대해 `ssh-keygen -Y sign -f <키> -n iaas-decision <레코드.json>` → `<레코드.json>.sig`. 검증은 `ssh-keygen -Y verify …` + 스키마·권한·유효시간·철회 조회(`verify-hk-decision.sh`, 오프라인).
- **4개 결정 유형 매핑 (Astra가 지목한 4가지 + §12.2 기능 구분)**

| 결정 유형 (`decision_type`) | 의미 | Astra §12.2 대응 | 누가 발급 |
|---|---|---|---|
| `EXECUTION_APPROVAL` | 이 실행/구축을 시작해도 되는가 | 실행 승인 기록 | **HK 서명만** |
| `POLICY_WAIVER` | 정책 완화·면제(예: App 일시중지, 한도 조정) | HK 정책 결정 | **HK 서명만** |
| `ACCEPTANCE` | 해당 결과 버전을 인수했는가 (`authority_proof` 내장) | 최종 인수 결정 | **HK 서명만** |
| `RESTORATION` | 중지/회수한 접근의 복원 (예: App 복원) | 접근 복원 별도 결정 | **HK 서명만** |

  별도로 **HK 발급이 아닌 기록**을 분리한다: `APPROVAL_CONSUMPTION`(실행기 소비 기록), `INDEPENDENT_AUDIT_RECORD`(Astra), `EVIDENCE_APPEND`(수집기). 승인 발급·소비·감사 기록·인수를 혼용하지 않는다.
- **저장**: `iaas-evidence` 저장소의 `decisions/<case>/<decision_id>.json` + `.json.sig`, 철회는 `revocations/revoke-<decision_id>.json` + `.sig`(같은 키로 서명, `action:"REVOKE"`, `revokes`).
- **저마찰 절차**: ① Pickle/Astra가 서명 없는 레코드 초안 작성 → ② HK가 본인 기기에서 한 줄 서명 → ③ `.sig` 전달/업로드 → ④ 누구나 `verify-hk-decision.sh --decision … --signature … --allowed-signers … --expect-type … --revocations-dir …`로 오프라인 검증.
- **중요 한계**: 기존 `src/budget_guard.py`의 `resolve_hk_authority_proof`는 아직 실환경 원장을 받지 않으므로(합성 원장만) **런타임 연결은 후속 구현·승인 전까지 `HK_AUTHORITY_LEDGER = NOT_AVAILABLE_IN_REAL_ENV`·`FAIL_CLOSED` 유지**다. 이 초안은 원장 형식·검증기·절차를 준비한 것이지 런타임 코드를 바꾼 것이 아니다.

---

## 3. Option A vs Option B 의사결정 매트릭스

| 항목 | Option A: bwrap만 | Option B: `iaas-audit` + uid nft + root 수집기 (**권장**) |
|---|---|---|
| 새 OS 사용자 | 없음 | 시스템 사용자·그룹 `iaas-audit`(nologin, 홈 없음) |
| `opc` sudo 변경 | 없음 | **없음** |
| sudoers 변경 | 없음 | **새 파일 1개**(`iaas-audit` 전용 명령 2개만; `opc` 무관) |
| nft/방화벽 변경 | 없음 | 새 테이블 `inet iaas_egress` 1개(uid `iaas-audit`만 매칭, policy accept). firewalld 존·`ip filter`·`ip6 filter` **무변경** |
| DART 서비스·SSH·runner 무영향 | 예 | 예 |
| 툴 존 외부 통신 차단 | 예(루프백만) | 예(루프백만 + uid nft 이중) |
| 클라이언트 존 egress 허용목록 강제 | **아니오(잔여)** | **예**(TCP 443·승인 IP만, DNS 차단) |
| 감사 프로세스 → DART DB·소스·자격증명 차단 | 예 | 예 |
| 비-root `opc` 프로세스 → 감사 산출물·원장 차단 | 아니오(같은 소유자) | **예**(`iaas-audit`/root 소유) |
| root 소유 append-only 수집기 | 아니오 | **예**(`/var/lib/iaas-evidence`, 해시체인) |
| compromised root-capable `opc` 방어 | **불가** | **불가(동일)** |
| 소요(승인 후) | 수 분 | 약 15~30분(721 MB CLI 복사 포함) |
| 롤백 | run 디렉터리 삭제(설치물 0) | §4.4 명령(추가물 삭제, 증거 보존) |
| 디스크 | 실행 산출물만 | 약 721 MB(`/opt/iaas/codex-cli`) + 증거 원장 |

---

## 4. DART 영향 (Blast Radius)

### 4.1 절대 변경하지 않는 것 (A/B 공통)
- `opc` 계정·그룹·`/etc/sudoers.d/90-cloud-init-users`·`opc`의 `NOPASSWD:ALL`
- systemd 유닛: `dart-monitor`, `dart-collab`, `codex-watch`, runner `oracle-dart2`(`actions.runner.rhk103-dart.oracle-dart2`), 비활성 `dart-collab-ghsync`, `sshd`, `firewalld`, `postgresql` 등 **시작·중지·재시작·수정 0**
- `firewalld` 존·서비스·rich rule, 기존 `iptables`/nft `ip filter`·`ip6 filter` 테이블
- `/home/opc/dart*`, `/opt/dart-collab`, `/opt/dart-monitor`, 운영 DB, `/home/opc/.codex/auth.json` **원본 쓰기 0**
- GitHub: `rhk103/dart`·`rhk103/DART-`·`rhk103-iaas-lab` 설정 변경 0, push 0, App 변경 0
- 외부 AI 모델 호출 0, 비밀값 출력 0

### 4.2 Option A가 만드는 것
- `~/iaas-run/<run-id>/` (0700, `opc`) — 실행 산출물·메타만. 그 외 설치물 0.

### 4.3 Option B가 만드는 것 (추가만; 기존 파일 수정은 sudoers 새 파일 1개뿐)
- 사용자·그룹: `iaas-audit`(system, nologin)
- 디렉터리: `/srv/iaas`(root 0750), `/srv/iaas/input`(root:iaas-audit 0750), `/srv/iaas/run`(iaas-audit 0700), `/var/lib/iaas-evidence`(root:iaas-audit 0750), `/etc/iaas`(root 0750), `/opt/iaas`(root 0755)
- 파일: `/usr/local/sbin/iaas-collector`, `iaas-egress-allow`, `iaas-run-isolated-audit`, `iaas-verify-boundary-negatives`, `iaas-verify-hk-decision`(전부 root:root 0755)
- `/opt/iaas/codex-cli`(root:root, 721 MB 읽기 전용 복사 — `go-w`)
- `/etc/iaas/codex-auth.json`(root:iaas-audit 0440 — `--allow-auth-mirror` 명시 시에만)
- `/etc/iaas/egress-allowlist.conf`(root:root 0644, 기본 빈 목록 = 전면 차단)
- `/etc/sudoers.d/90-iaas-collector`(root:root 0440, `iaas-audit`용 2개 명령만; `visudo -c -f` 통과 못 하면 자동 삭제)
- nft 테이블 `inet iaas_egress`(chain policy `accept`, uid `iaas-audit`만 매칭)
- 실패해도 DART에 미치는 영향: nft 규칙은 `opc` 패킷을 매칭하지 않으며, sudoers는 `iaas-audit`에만 적용된다. 서비스 재시작이 없어 순단 없음.

### 4.4 롤백 (초안 `rollback.sh`, 기본 dry-run)
```text
# Option A
rm -rf ~/iaas-run/run-* ~/iaas-run/verify-input-*        # --purge-run-data 명시 시

# Option B (run as opc, 기존 sudo 사용; 증거는 기본 보존)
sudo nft delete table inet iaas_egress
sudo rm -f /etc/sudoers.d/90-iaas-collector
sudo rm -f /etc/iaas/codex-auth.json
sudo rm -f /usr/local/sbin/iaas-collector /usr/local/sbin/iaas-egress-allow \
           /usr/local/sbin/iaas-run-isolated-audit \
           /usr/local/sbin/iaas-verify-boundary-negatives /usr/local/sbin/iaas-verify-hk-decision
sudo rm -rf /srv/iaas/run /opt/iaas/codex-cli
sudo pkill -u iaas-audit ; sudo userdel iaas-audit ; sudo groupdel iaas-audit
# 보존: /var/lib/iaas-evidence, /srv/iaas/input (삭제는 별도 --purge-evidence + 전용 토큰)
```
롤백 후 확인(스크립트가 자동 실행): `systemctl is-active dart-monitor dart-collab codex-watch actions.runner.rhk103-dart.oracle-dart2`, 22번 포트 리스너, `opc`의 `sudo -n true`, `iaas-audit` 부재, `inet iaas_egress` 부재.

---

## 5. 추가 비용 0 검증 (`ZERO EXTRA COST`)

| 항목 | 결과 |
|---|---|
| 필요한 도구 설치 | 없음 — bwrap 0.6.3·nft 1.0.9·ssh-keygen 9.9p1·python3·jq·git·gpg·setpriv·systemd-run·timeout 모두 VM에 이미 존재(이번 읽기 전용 확인) |
| 새 클라우드 리소스 | 없음(기존 dart2 재사용) |
| GitHub 유료 업그레이드 | 불필요 — 공개 저장소 규칙(ruleset)은 Free에서 사용 가능(문서·API 확인), private org 저장소는 Free에서 ruleset 불가(403 확인)이므로 **유료 업그레이드 없이 설계에 반영**(private은 접근 통제+해시체인, 불변 witness는 공개 저장소로) |
| HK 서명 키 | 로컬 `ssh-keygen` ed25519, 무료 |
| 계정 비용 | `BILLING-EVIDENCE-01`: 크레딧 잔액 `0 / US$0.00`, 자동 충전 `OFF`, 월 지출 한도 `없음(None)`, 주간 2%·5시간 10% 사용(잔여 98%/90%), `credits_used 0` → **추가 과금 0 통제 근거 확보**(단 서버측 결제 수단 등록 여부는 화면 잘림으로 미확인, 하드 지출 상한 미관측) |
| 총 추가 비용 | **US$0** |

---

## 6. 승인 후 실행 순서 (권장: Option B) — 지금은 실행 금지

1. **HK 결정 레코드 서명**: `EXECUTION_APPROVAL`(`decision_type`), `case_id=IAAS-FIELD-ENV-BOUNDARY-01`, `decision_scope`에 선택 옵션·승인 호스트·최대 실행시간·출력 상한을 명시. `verify-hk-decision.sh`로 검증(rc=0).
2. **(TRACK A 별도 승인)** `rhk103-iaas-lab`에서 Pickle App 일시중지 적용·확인. 복원은 별도 `RESTORATION` 결정.
3. `apply-option-b.sh --execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B --allow-auth-mirror` (기본 dry-run으로 먼저 계획 확인).
4. `iaas-verify-boundary-negatives --mode option-b --blocked-probe-ip <미승인 주소> --approved-host <승인 호스트> --report <경로>` → **FAIL 0** 확인(툴/클라이언트 격리 12종 + DART 무영향 4종). SKIP 항목은 이유 기록.
5. 결과 JSON을 `iaas-collector append IAAS-FIELD-ENV-BOUNDARY-01 <파일>`로 원장 기록(`verify`로 체인 확인) → HK가 `iaas-evidence`에 사본 게시.
6. 되돌릴 때: `rollback.sh --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01`.

**중단 조건**: 3~4단계에서 DART 유닛 비-active·22번 포트 소실·`opc` sudo 변화·경계 음성검사 FAIL이 하나라도 나오면 그 자리에서 중단하고 `rollback.sh` 실행 후 보고.

---

## 7. 이 초안이 하지 않은 것 (명시)
- 운영 VM 파일·사용자·sudoers·방화벽·systemd 변경 **0회** (읽기 전용 SSH 확인만)
- `rhk103/DART-` push **0회**(동시 D-03 작업자 충돌 방지), GitHub 쓰기·App 변경 **0회**
- `codex exec` 실모델/실DB 실행 **0회**
- 초안 스크립트 운영 VM 실행 **0회** — 로컬 `bash -n` 6종 OK·`py_compile` OK·스키마 JSON 파싱 OK, `/tmp` 로직 시험(수집기 append/verify/tamper, HK 결정 검증 4시나리오)만 수행
- 실환경 `FIELD-PILOT` 승인·`PILOT_ACCEPTED` 전이·실제 감사 없음 (`EXECUTION = BLOCKED` 유지)
- 원본 스크린샷·실명·이메일·워크스페이스 ID **0건** (BILLING-EVIDENCE-01 익명화 사실만)

---

## 8. 남은 HK 확인·승인 항목
→ **`03-HK-APPROVAL-CARD-DRAFT.md`** (단일 체크리스트: BILLING-EVIDENCE-01 반영, Option 선택, Pickle App Suspend 실행 시점 확인란, HK 서명 키, `codex-watch` 동시 사용, witness 저장소, 착수 승인).

## 9. 정직한 한계
→ **`04-HONEST-LIMITS.md`** (compromised `opc`·GitHub Free private 보호 부재·자격증명 공유·DNS/TLS 잔여·HK 키 신뢰 전제·런타임 미연결·개별 미검증 항목).
