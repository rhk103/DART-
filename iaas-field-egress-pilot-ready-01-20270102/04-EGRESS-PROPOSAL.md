# 04 — 최소 허용 FIELD-EGRESS 목적지 제안서 (`G-FIELD-02`)

> **제안 문서 — 실행 아님.** 이 패키지는 외부 연결·DNS 해석·모델 호출을 **0회** 수행했다.
> `FIELD-EGRESS`는 **HK가 목적지를 명시 승인하기 전까지 `NOT_RUN`**이며, 실행은 다음 승인 단위에서만 한다.
> 여기 적힌 호스트 이름은 **HK 선택용 후보**이며, 이 패키지에서 실제 조회·해석·연결로 확인한 값이 아니다.

- 연계: Astra Handover v14.47 §G-FIELD-02, §12 ③
- 기준 패키지: `iaas-env-boundary-01-os-val-r6r9-20270102/` (`175/175 PASS`, R9 기술 프로브 PASS · FIELD-EGRESS NOT_RUN)
- 이번 패키지 경계: 외부 AI 모델 호출 0 · 유료 사용 0 · 운영 `dart2`/운영 DB 접촉 0 · 실제 인증정보 미사용 · GitHub App 변경 0

---

## 1. 이미 실증된 egress 통제(무변경 승계)

R1~R9에서 실제 Linux VM(`iaas-osval-01`)으로 확인한 현재 통제를 **완화하지 않는다**.

| 통제 | 실측 근거 |
|---|---|
| nft 테이블 `inet iaas_egress` — uid `iaas-audit`만 매칭 | R9: skuid 987 룰·drop counter·approved4/6 set·output hook 확인, `verify` `verified=yes` |
| 승인 호스트의 **TCP 443**만 허용(IPv4/IPv6 글로벌 유니캐스트 주소 set) | `iaas-egress-allow.sh` 구조 검증 · 기본거부 |
| loopback·호스트 내부 서비스·사설/링크로컬·멀티캐스트·DNS·기타 프로토콜 차단 | R9 drop delta: audit→TEST-NET `+2`, audit→loopback:22 `+2`, **opc 둘 다 +0** |
| allowlist는 호스트 **FQDN 목록**만 보관(`/etc/iaas/egress-allowlist.conf`, root:iaas-audit 0640) | 해석은 root 헬퍼 `refresh` 시점의 **호스트 resolver**에서만; 감사 uid는 DNS 불가 |
| 샌드박스 내부는 resolver 없음(`resolv.conf` 부재) + 승인 호스트는 `/etc/hosts` 핀 | R1 빌드 검사 `client_dns_blocked` PASS, `client_approved_host_pinned` 검사 존재 |
| 빈/주석뿐인 allowlist = **전면 차단(FAIL_CLOSED)** · 일반 실행 거부 | `run-isolated-audit.sh` |
| 정책 소실/변조 시 fail-closed | `verify` 구조·set 불일치 rc8 `E_TABLE_STATE_UNVERIFIED` 계열 · `init` 충돌 rc8 |
| opc(운영 트래픽)·firewalld·`ip/ip6 filter` 무영향 | `opc` drop delta 0, R1~R9 무변경 |

---

## 2. 실제 사용 예정 클라이언트

기록으로 확인된 사실만 적는다(이 패키지에서 새로 실행·측정하지 않음).

| 항목 | 확인된 값 | 출처 |
|---|---|---|
| 클라이언트 | `codex-cli 0.178.0` (npm `@openai/codex@0.178.0`), `node` v22.23.5, 트리 721 MB | 01-01 읽기 전용 점검(`02-CODEX-WATCH-AND-CLI-SAFETY-CHECK.md`) |
| 인증 | `opc`의 ChatGPT **Business** `auth.json`을 샌드박스 tmpfs `CODEX_HOME`에 **읽기 전용** 바인드(원본 수정·토큰 회전 없음) | `04-HONEST-LIMITS.md` §6 |
| 실행 형태(기존 블라인드 감사 선례) | `codex exec --skip-git-repo-check --sandbox read-only -C <audit dir> -m gpt-6.3-astra -c model_reasoning_effort="medium" -c approval_policy="never" --json -o <report>` + stdin 프롬프트, 2027-01-01 실행 1,215초 | 같은 문서 §2.2 |
| 금지 유지 | `--add-dir` 0, `workspace-write` 금지, 분석/텔레메트리/OTel 설정 0, `network_access` 미부여 | 같은 문서 §2.3 |

> ⚠️ 토큰은 읽기 전용이라 **만료 시 갱신 실패 → FAIL_CLOSED**(자동 재발급 없음). `auth.json` 자체는 감사 클라이언트 프로세스에 노출된다(기존 정직한 한계 승계).
> `codex-watch.service`(운영 `dart2`)는 같은 Business 계정·같은 사용 한도를 공유한다. 이 패키지는 `codex-watch`를 건드리지 않는다.

---

## 3. HK 선택용 목적지 후보 표

후보는 "실제 사용 예정 클라이언트(codex-cli, ChatGPT Business 로그인)"가 추론 요청에 쓰는 공개 엔드포인트에 대한 **일반적으로 알려진 후보**다. **이 패키지에서 라이브 조회·연결로 확인하지 않았으므로**, FIELD-EGRESS 실행 시 ① 실제 해석 주소 ② 인증서 SAN/호스트명 일치 ③ 리다이렉트 부재를 그때 실측해 승인 목록과 대조한다.

| # | FQDN 후보 | 포트/프로토콜 | 용도(추정) | 필요성 | 권고 |
|---|---|---|---|---|---|
| H1 | `chatgpt.com` | TCP 443 (HTTPS) | ChatGPT 계정 로그인 Codex CLI의 추론 백엔드 경로 | **필수**(ChatGPT Business 인증 사용 시) | **승인 권장** |
| H2 | `auth.openai.com` | TCP 443 | 토큰 갱신/인증 | 선택 — `auth.json` 읽기 전용이라 샌드박스 내 갱신은 설계상 불가(만료 = fail-closed) | **미승인 권장** |
| H3 | `api.openai.com` | TCP 443 | API 키 모드(Responses API) | ChatGPT 로그인 모드에서는 불필요 | **미승인 권장** |
| — | 그 밖의 모든 호스트(업데이트·텔레메트리·CDN·DNS 등) | — | — | 불필요 | **차단 유지** |

### 승인 옵션(택1)

| 옵션 | 승인 목적지 | 성격 | 비고 |
|---|---|---|---|
| **① (권장·최소)** | `chatgpt.com` 1개 | 최소 단일 목적지 | 추론 1개 호스트만 허용. 갱신이 필요하면 실패로 드러나고 유료 전환 없음 |
| ② | `chatgpt.com`, `auth.openai.com` | 갱신 허용 | 읽기 전용 인증과 충돌(갱신 저장 불가) · 목적지 최소화 원칙에 불리 |
| ③ | `api.openai.com` | API 키 모드 | 현 Business `auth.json` 방식과 다름 · 비권장 |
| ④ | 승인 안 함 | `NOT_RUN` 유지 | FIELD-PILOT 진입 불가 |

- **IPv6**: 후보 호스트가 AAAA를 반환하면 글로벌 유니캐스트 v6도 set에 들어간다(현행). v4만 허용할지는 HK 선택 사항이며, 기본은 **현행 헬퍼 동작(해석된 글로벌 유니캐스트 v4+v6)** 유지다.
- 목록에 없는 이름은 `iaas-egress-allow.sh` 파싱 단계에서 형식 오류/미해석 시 **fail-closed**(아무것도 변경하지 않음).

---

## 4. FIELD-EGRESS 실행 시 검증 항목과 합격 조건 (v14.47 표 승계)

| 검증 | 합격 조건 | 현재 26검사 커버 | 비고 |
|---|---|---|---|
| 승인 목적지 | HK가 명시한 호스트만 allowlist에 존재 | `host_egress_allowlist_verified` | 목록 외 0 |
| 승인 통신 | 필요한 포트·프로토콜(TCP 443)만 | 구조 verify | — |
| 승인 목적지 도달 | 클라이언트 샌드박스에서 **실제 연결 성공** | `client_approved_host_reachable` | connect_probe `RESULT=ALLOWED` |
| 호스트명 핀 | 샌드박스 `/etc/hosts` 핀·resolver 부재 | `client_approved_host_pinned` | `HOSTS_PINNED` |
| **서비스 신원** | TLS 인증서 SAN에 승인 호스트명 일치(핀 IP 대상 검증) | **미포함** | 실행 단계에서 **추가 증거**로 수집(아래 §5) |
| **리다이렉트 통제** | 승인 호스트 → 비승인 호스트로 전환 불가(3xx 추종 시도 시 차단) | **미포함** | 아래 §5 |
| 비승인 목적지 | 실제 차단 근거(drop counter 증가·연결 실패) | `client_unapproved_egress_blocked` | TEST-NET-1 고정 IP |
| 호스트 내부 서비스 | loopback 차단 유지 | `client_host_loopback_blocked` | — |
| DNS | 샌드박스 내부 DNS 불가 | `client_dns_blocked` | — |
| 정책 소실 | 테이블/구조 변조 시 중단 | `verify` rc8 | — |
| 실제 자격증명 | **미사용**(프로브는 인증정보를 보내지 않음) | — | 실행 기록에 명시 |
| 실제 감사 입력 | **미사용** | — | — |
| 실제 모델 호출 | **0** | — | 연결·TLS 핸드셰이크까지만 |
| 유료 사용 | **0** (`0 microusd`) | — | — |

> 기존 `verify-boundary-negatives.sh --stage field-egress`의 26검사(expected-ids manifest `option-b|field-egress`)는 ① 도달성 ② 핀까지만 덮는다. v14.47이 지적한 대로 "승인 호스트 도달 + 핀"만으로 **실제 TLS 신원·비승인 전환 차단이 자동 증명되지는 않는다** → 아래 §5의 추가 증거를 같은 실행에서 수집해 26검사 PASS와 **별도** 제출한다(26검사 ID를 임의 변경하지 않음).

---

## 5. 실행 단계에서 추가로 수집할 신원·리다이렉트 증거(제안)

실행은 HK 승인 뒤이며, 아래는 그때 **실제 연결 1회 세트**로 기록할 증거의 설계다. 이 패키지에서는 실행하지 않는다.

1. **승인 호스트 해석 고정**: 호스트에서 `getent ahostsv4/ahostsv6 <H>` 결과와 allowlist `verify`의 set 내용을 대조(해석 시각·주소 목록·글로벌 유니캐스트 여부).
2. **TLS 신원**: 샌드박스에서 승인 호스트의 핀 IP로 TCP 443 연결 후 `server_hostname=<H>`로 TLS 핸드셰이크 → 인증서 SAN/CN에 `<H>` 일치, 체인 검증 결과, 만료일, 프로토콜 버전, cipher를 기록. 불일치 = FAIL.
3. **리다이렉트 통제**: 같은 TLS 세션에서 `HEAD /` 대신 API 경로에 대한 **비파괴 GET 1회**(인증 헤더 없음)로 3xx 응답 여부만 관찰 — 3xx의 Location이 비승인 호스트면 ① 클라이언트가 따라가지 않도록 base URL 고정 ② nft가 비승인 IP를 drop(별도 drop counter delta로 확인). 리다이렉트 본문·데이터는 저장하지 않는다.
4. **비승인 전환 시도 차단**: 승인 호스트의 다른 포트(예: 80)와 비승인 호스트:443 연결이 드롭되고 drop counter가 증가하는지 확인(R9 방식).
5. **인증정보 미사용 증명**: 프로브 스크립트에 인증 헤더·`auth.json` 참조가 0임을 스크립트 해시와 함께 기록. 모델 요청 0(요청 본문에 모델 API 호출 없음).
6. **사후 정책 유지**: 프로브 후 `verify` `verified=yes`, allowlist 파일·테이블 불변, 테스트 종료 후 원상 유지.

### 예상 실행 규모(승인 카드용)

| 항목 | 값 |
|---|---|
| 목적지 | HK 승인 호스트만(옵션 ① 기준 1개) |
| 포트/프로토콜 | TCP 443 (TLS), 필요 시 차단 확인용 TCP 80·비승인 IP:443 각 1회 |
| 연결 횟수 | 승인 호스트 ≤ 6회(해석 대조·TCP 연결·TLS 핸드셰이크·경로 GET·핀 확인·사후 verify), 비승인 차단 확인 ≤ 3회 |
| 예상 전송량 | 수십 KB 이하(핸드셰이크·헤더·리다이렉트 헤더만, 본문 미저장) |
| 예상 소요 | 5~15분(수동 절차 포함) |
| 자격증명 | **미사용** (프로브에 인증 헤더 없음) |
| 모델 호출 | **0** |
| 유료 사용 | **0** (`0 microusd`) |

---

## 6. HK가 결정해야 할 것 (최소 항목)

1. **목적지 옵션 선택**: ① `chatgpt.com`만(권장) / ② +`auth.openai.com` / ③ `api.openai.com` / ④ 승인 안 함.
2. **IPv6 허용 여부**: 현행(해석된 글로벌 유니캐스트 v4+v6) 유지 여부.
3. **실행 창**: FIELD-EGRESS를 수행할 날짜·시간대(예: 승인 후 24시간 내 1회).
4. (후속) 승인 목록으로 FIELD-EGRESS 실행 후 결과를 `G-FIELD-03` 지배 이벤트로 원장에 기록.

> 목적지가 정해지지 않으면 FIELD-EGRESS는 계속 `NOT_RUN`이다. 이 패키지는 어떤 호스트도 승인 목록에 넣지 않았다(`/etc/iaas/egress-allowlist.conf`는 빈 템플릿 그대로).
