# 04 — 정직한 한계 (`IAAS-FIELD-ENV-BOUNDARY-01` 초안)

이 문서는 이 구축안이 **보장하는 것**과 **보장하지 못하는 것**을 분리해, Astra가 과대 주장(overclaim)으로 판정할 여지를 없애기 위해 작성했다.

---

## 1. 가장 큰 한계 — 단일 VM·root 승격 가능한 `opc`

- `opc`는 `/etc/sudoers.d/90-cloud-init-users`의 `opc ALL=(ALL) NOPASSWD:ALL`로 root 승격이 가능하다.
- 따라서 **Option A·Option B 모두, 침해된 root-capable `opc`는 막지 못한다**:
  - 로컬 증거 원장(`/var/lib/iaas-evidence`), 래퍼 스크립트, 수집기, nft 규칙(`sudo nft`), sudoers 파일, auth 미러, `/srv/iaas`를 읽거나 변경·삭제할 수 있다.
  - `sudo -u iaas-audit`로 감사 사용자로 전환해 감사 경계 안쪽에 접근할 수도 있다.
- 따라서 로컬 원장은 **tamper-proof가 아니라 tamper-evident(해시체인)**다. root-capable `opc`가 과거 레코드를 고치면 체인이 깨져 탐지되지만, 체인 전체를 다시 계산해 덮어쓰는 것까지 막지 못한다.
- 이 한계를 없애려면 (a) `opc` sudo 축소/분리(높은 운영 영향, **이 초안 범위 밖**), (b) 별도 호스트 또는 별도 계정(영향 낮음, **별도 HK 결정·구축 필요**), (c) 유료 GitHub 플랜 또는 별도 신뢰 계정(비용/계정 변경) 중 하나가 필요하다. 이 초안은 이를 해결한 척하지 않는다.

## 2. Option B가 실제로 보장하는 것 (정확히)

1. **비-root `opc` 프로세스**(DART 서비스·`codex-watch`·runner가 평소 `opc` 권한으로 실행됨)는 `/srv/iaas/run`(0700 `iaas-audit`), `/var/lib/iaas-evidence`(0750 `root:iaas-audit`), `/etc/iaas`(0750 `root:root`)에 접근할 수 없다.
2. **감사 프로세스**(샌드박스 안, uid 1000 매핑 `opc` 또는 `iaas-audit`)는 `/home/opc`, `/home/opc/dart*`, `/opt/dart-*`, `/var/lib/postgresql`, `.codex/auth.json`(원본)이 마운트되지 않아 읽을 수 없다. 샌드박스 안에는 `/etc/sudoers`도 없다.
3. **툴 존**은 `--unshare-all`로 루프백만 보이는 네트워크 네임스페이스에서 실행된다(이번 프로브 확인).
4. **클라이언트 존(Option B)**은 nft `inet iaas_egress`로 uid `iaas-audit` 패킷 중 loopback과 승인 호스트 IP의 TCP 443만 허용하고 나머지(모든 DNS 포함)를 drop한다. 샌드박스에는 `/etc/resolv.conf`가 없어 DNS 질의 자체가 불가하다.
5. **수집기 append는 root만 가능**하고, 이전 체인이 깨져 있으면 append를 거부한다.

## 3. bwrap 래퍼의 본질적 한계

- bubblewrap은 사용자 공간 래퍼이며 하이퍼바이저가 아니다. **래퍼를 실행하는 주체(`opc`)가 악의적이면 래퍼를 건너뛰거나 다른 플래그로 실행할 수 있다.** 경계는 "승인된 실행 경로(`run-isolated-audit.sh`)를 실제로 사용할 때" 성립한다.
- 따라서 프로세스 규율(승인된 래퍼만 사용)과 실행 로그(`run-meta.json`)·검증 스크립트가 함께 있어야 의미가 있다. 강제는 host kernel/apaparat의 것이 아니라 root-capable `opc`의 협조에 의존한다.

## 4. GitHub Free 현실 확인 (실측)

| 확인 | 결과 |
|---|---|
| GitHub Docs — protected branches | GitHub Free(개인·조직)는 **공개 저장소**에서만 protected branches 제공. private은 GitHub Pro/Team/Enterprise 필요 |
| GitHub Docs — rulesets | 공개 저장소는 GitHub Free·Free for organizations에서 사용 가능. private은 Pro/Team/Enterprise 필요. org 수준 rulesets는 Team/Enterprise |
| GitHub Docs — push rulesets | GitHub Team 전용(internal/private) |
| `rhk103-iaas-lab/iaas-evidence` rulesets 조회(이번 API) | `HTTP 403 — Upgrade to GitHub Pro or make this repository public to enable this feature.` |
| `rhk103-iaas-lab/iaas-evidence` branch protection 조회 | `HTTP 403 Resource not accessible by integration`(통합 권한 한계로 읽기 불가; Docs상 private Free 미제공) |
| `rhk103/DART-` | **public** 저장소. `protected=false`, `rulesets=[]`(기능 자체는 사용 가능) |
| `rhk103/dart` | private 개인 저장소 |

**결론(과대 주장 금지)**:
- Free 플랜의 `iaas-evidence`(private org 저장소)에는 **플랫폼 강제 branch protection·required signed commits·force push 차단·tag protection이 없다.**
- 그러므로 "비공개 저장소 + Pickle App 일시중지"는 **쓰기 주체 축소(접근 통제)**일 뿐, 불변(append-only) 보장이 아니다. 불변성은 ① 수집기 해시체인(탐지) ② HK 서명 결정 ③ (선택) 공개 witness 저장소의 Free ruleset(플랫폼 강제)으로 보강해야 한다.
- 공개 witness는 해시·건수·케이스 ID만 올린다(민감 데이터 없음). 공개 저장소는 Free에서 ruleset 가능하지만, **Hash는 공개돼도 원문은 비공개**라는 전제이며, 새 저장소 생성·ruleset 설정은 별도 HK 승인이다.
- GitHub 서명 검증 배지("Verified")는 GitHub 계정에 등록된 키 기준이다. 우리 검증기는 GitHub 배지가 아니라 **`allowed_signers`에 고정한 HK 공개키**로 `ssh-keygen -Y verify`를 수행하므로, GitHub web-flow 자동 서명 커밋은 HK 결정으로 인정되지 않는다.

## 5. Pickle App 일시중지와 신원의 한계

- 관측상 Pickle App은 `rhk103-iaas-lab`에서 `actions`·`code`·`issues`·`pull requests` 쓰기(All repositories)를 가진다(ENV-PRECHECK-01·`03-HK-E02-B`).
- **조직에서 App을 일시중지해도**, GitHub의 사용자 계정 `rhk103` 신원 자체는 HK 본인이다. 즉 GitHub 계정 소유만으로는 "HK 행위"와 "Pickle이 연결 계정으로 행한 행위"를 구분할 수 없다.
  - 이 초안에서 HK-only 결정성을 만드는 것은 GitHub 계정이 아니라 **HK 본인 기기 전용 ed25519 개인키**다.
  - App 일시중지는 "조직 저장소에 대한 자동화 쓰기 경로 제거"로 한정해 주장한다(개인 네임스페이스 `rhk103/*`의 쓰기 경로는 이 조치로 변경되지 않는다).
- Pickle App의 개인 계정 설치 권한 범위(특히 개인 저장소 전체 여부)는 이 초안에서 독립 확인하지 않았다(미확인).

## 6. 자격증명 공유·동시 사용

- 승인된 감사 클라이언트(`codex`)는 `opc`의 ChatGPT Business `auth.json`을 사용해야 한다. 옵션:
  - Option A: 원본 `auth.json`을 샌드박스 안 tmpfs `CODEX_HOME`에 **읽기 전용**으로 바인드.
  - Option B: root가 `/etc/iaas/codex-auth.json`(0440 `root:iaas-audit`)으로 **복사본**을 설치(`--allow-auth-mirror` 명시 시) 후 동일하게 읽기 전용 바인드.
- 읽기 전용 마운트이므로 감사 클라이언트가 **토큰을 회전·수정해 `codex-watch`를 깨뜨리지 않는다**(설계 의도). 반대로 액세스 토큰이 만료돼 있으면 클라이언트는 실패한다(FAIL_CLOSED; 자동 갱신 없음).
- 이 자격증명은 **감사 클라이언트 프로세스에 노출**된다. 자격증명 자체를 감사자로부터 분리하는 것은 이 설계로 불가능하다(승인된 모델 호출에 필요).
- `codex-watch`는 같은 계정을 계속 사용한다. 감사 실행과 동시에 소비되면 남은 사용량(관측 시 주간 98%/5시간 90%)이 함께 줄어든다. 이 초안은 `codex-watch`를 중지·수정하지 않는다(별도 HK 결정).

## 7. 비용 증빙(BILLING-EVIDENCE-01)의 한계

- HK UI 스크린샷 2장에 대한 **HK 직접 확인 서술만** 존재하며, Pickle·Astra가 독립 재측정하지 않았다(원본 스크린샷 패키지 미포함).
- 관측은 2027-01-01 시점의 **스냅샷**이며 실시간 잔여량이 아니다.
- **화면 하단 잘림**으로 OpenAI 서버측 결제 수단 등록 여부는 미확인(UNVERIFIED)이다.
- 시트별 지출 한도가 `없음(None)`이므로 "하드 지출 상한"은 관측되지 않았다. 현재 추가 과금 차단 근거는 `유료 크레딧 잔액 0 + 자동 충전 OFF`다.
- `additional_charge_ceiling_microusd = 0`은 소프트웨어 가드 값이고 계정 결제 한도의 증명이 아니다(ENV-PRECHECK-01 승계).

## 8. egress 설계의 잔여 위험

- nft 규칙은 **IP·포트(443)** 기준이다. TLS SNI/호스트 이름을 검증하지 않으므로, 승인 호스트의 IP가 공유 CDN·멀티테넌트라면 같은 IP의 다른 서비스와도 연결될 수 있다.
- 승인된 모델 API 엔드포인트로는 (감사에 필요한 범위의) 데이터 전송이 허용된다. 민감정보 경계는 별도 통제(승인된 비민감 입력만 제공)로 지켜야 하며 egress 규칙이 대신하지 않는다.
- 호스트 이름 해석은 실행 시점의 host resolver 결과를 쓴다. resolver가 오염되면 승인 목록이 잘못된 IP로 채워질 수 있다(신뢰 전제).
- Option A 클라이언트 존은 호스트 네트워크(`opc` 권한)이므로 egress 허용목록이 **전혀 강제되지 않는다**.
- nft 테이블은 root 소유이지만, root-capable `opc`는 변경할 수 있다(§1).

## 9. HK 결정 권위(ENV-07)의 한계

- `ssh-keygen -Y` ed25519 서명은 **HK 개인키 소유 증명**이다. 개인키가 HK 기기에서 유출되거나 워크스페이스/VM에 복사되면 HK-only 속성은 즉시 깨진다. 하드웨어 토큰·HSM은 강제하지 않는다(무료 요건).
- 키 회수·교체 절차는 공개키 교체 커밋(HK 서명)으로만 가능하며, 자동 만료 알림은 없다.
- **런타임 미연결**: 기존 `src/budget_guard.py`의 `resolve_hk_authority_proof`는 실환경 원장 목록을 공급받지 못하면 `HK_AUTHORITY_LEDGER_UNAVAILABLE`로 FAIL_CLOSED다. 이 초안은 형식(`hk-decision.schema.json`)·검증기(`verify-hk-decision.sh`)·절차만 준비했고 **런타임 코드는 변경하지 않았다** → 실환경 `PILOT_ACCEPTED`는 여전히 차단이며 `HK_AUTHORITY_LEDGER = NOT_AVAILABLE_IN_REAL_ENV` 유지.
- `verify-hk-decision.sh`의 실제 OpenSSH 서명/검증은 로컬 셸에 `ssh-keygen`이 없어 **로직 시험은 mock으로만** 수행했다. VM의 OpenSSH 9.9p1은 `-Y`를 지원하지만 실제 HK 서명·검증은 승인 후 HK 기기에서 처음 수행된다.
- 채팅 발화·GitHub `rhk103` 계정 커밋은 계속 **보조 증거**일 뿐 권위 증명이 아니다.

## 10. 감시기(`codex-watch`) 관련

- 이 초안은 `codex-watch.service`·`watch.py`·감시 디렉터리·`network_access=true`를 **변경하지 않는다.**
- 달성한 것은 "감사 프로세스가 `codex-watch` 자원에 닿지 못함"뿐이다. `codex-watch` 자체의 침해·오용·동시 사용은 별도 위험으로 남는다(ENV-01/02·ENV-03 잔여).

## 11. 시간·출력·사용량 강제(EB-07) 관련

- 래퍼는 선택적 `timeout`(초 단위, `--timeout`)만 제공한다. 모델 요청 수·토큰·출력량 상한은 기존 소프트웨어 가드(`budget_guard`)의 영역이며, 승인 상한 4종(`max_model_service_requests`, `max_total_usage`, `max_elapsed_seconds`, `max_output_volume`)은 **여전히 `null`**이다 → 실행 전 `preflight` FAIL_CLOSED.
- 이 초안은 상한 4종을 확정하지 않는다(`FIELD-PILOT` 승인 단위).

## 12. 별도 호스트/계정·유료 기능 없이 해결되지 않는 것

- root-capable `opc`에 대한 진정한 독립성(IN-4)은 이 VM 안에서 완결되지 않는다.
- 선택지(모두 별도 HK 결정, 이 초안 미이행):
  - Oracle Always Free 한도 내 별도 VM(계정·용량 조건은 미확인, 비용 0 가능성 있음) — 검증·구축 필요
  - `opc` sudo 축소(높은 운영 영향: DART 배포·runner·서비스 관리가 sudo에 의존하는지 전수 확인 필요)
  - GitHub Team 등 유료 플랜(private 저장소 ruleset) — **추가 비용 발생, 현재 비용 경계상 제외**
- 이 초안은 위 어느 것도 "이미 가능"하다고 주장하지 않는다(Astra §8.2의 "기존 별도 관리 환경 활용 가능성"은 아직 확인되지 않음).

## 13. 실행·검증 범위에 대한 정직한 기록

- 초안 스크립트 **운영 VM 실행 0회**. 검증은 로컬 `bash -n` 6종 OK, `python3 -m py_compile` OK, JSON 파싱 OK, `/tmp` 로직 시험(수집기·HK 결정 검증기 mock)만.
- 운영 VM에서 한 것은 **읽기 전용** 확인뿐: 도구 목록·경로/권한, bwrap 조합 프로브(임시 네임스페이스, 호스트 파일 쓰기 없음), `sudo nft -c -f -` 문법검사(적용 아님; 검사 후 `nft list tables` 무변경 확인).
- `iaas-audit` 사용자로의 프로브는 사용자가 아직 없어 미수행.
- nft 규칙의 실제 커널 적재·컨테이너 기능(`ct` 미사용)·set 갱신 동작은 적용 후 `verify-boundary-negatives.sh`에서 처음 실측된다.
- 실환경 `FIELD-PILOT`·실제 AI 감사·운영 DB 접근·실제 입력 생성은 수행하지 않았다.
