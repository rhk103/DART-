# 04 — `R2-M01~M03` 비차단 MINOR 3건 교정 (`IAAS-CORE-FIELD-PILOT-01-EXEC-READY-20270101`)

- 대상: Astra Handover v14.35 §10 신규 비차단 MINOR 3건 (`R2-M01`, `R2-M02`, `R2-M03`)
- 원칙: 기존 제출본 `iaas-core-field-pilot-01-r2-20270101/`은 **원본 무수정 유지**하고, 이 패키지에 교정 문안만 싣는다. 추가 설계 라운드 없음.
- 시험: `tests/test_minor_corrections.py`가 아래 교정 문안의 존재와 금지 문안의 부재를 기계 검증한다.

---

## R2-M01 — 전체 입력(total input) vs 비캐시 입력(uncached input) 용어 구분

**이전(잘못된 표기)** — `04-FIELD-PILOT-01-CARD-R2.md` A.2 표(35행):

> `| 토큰 사용량 | input **4,417,695** (cached **4,281,416**) · output **54,384** · reasoning 1,001 |`

**이전(잘못된 표기)** — 같은 카드 B.3.2 실측 참고(191행):

> `1회 codex exec가 20분 15초, input 신규 4,417,695(캐시 4,281,416)·output 54,384·reasoning 1,001, jsonl 210이벤트(turn.completed 1)`

**교정 문안**:

> `| 토큰 사용량 | 전체 입력 **4,417,695** · 캐시 입력 **4,281,416** · 비캐시 입력 **136,279**(캐시 비중 **96.92%**) · 출력 **54,384** · 추론 **1,001** |`
>
> `1회 codex exec가 20분 15초, 전체 입력 4,417,695 중 캐시 입력 4,281,416·비캐시 입력 136,279(캐시 비중 96.92%), 출력 54,384·추론 1,001, jsonl 210이벤트(turn.completed 1)`

**규칙(코드 집행: `src/budget_guard.py::token_breakdown`)**:

- `비캐시 입력 = 전체 입력 − 캐시 입력 = 4,417,695 − 4,281,416 = 136,279` (캐시 비중 96.92%)
- **전체 입력을 신규(비캐시) 입력으로 사용 금지**. `max_total_usage` 한도 산정은 **비캐시 입력 기준**으로만 한다 시험 B03-N26.
- 새 감사 사건에서 캐시가 동일하게 적용된다는 가정 금지(기존 1회 실험의 소비량을 다음 실행 한도 근거로 사용 금지).
- 이 교정은 표기·산정 기준 교정이며, 기존 감사의 기술적 가치나 실제 청구액(`actual_billing_microusd = null`)을 바꾸지 않는다.

---

## R2-M02 — 비밀값 패턴 수(8종) vs JSON boolean 키 수(7종) 1:1 정합

**이전(잘못된 표기)** — `02-CODEX-WATCH-AND-CLI-SAFETY-CHECK.md` 75행:

> `비밀값 패턴 8종 전부 false`

JSON `02-CODEX-WATCH-AND-CLI-SAFETY-CHECK.json`의 `sensitive_file_check_in_snapshot.pattern_boolean_check`에는 파일당 **불리언 키 7개**만 있었다:
`auth_token_assignment`, `openai_style_key`, `bearer_token`, `github_token`, `private_key_block`, `ipv4_literal`, `email_address`.

**교정 문안**:

> `비밀값 패턴 7종(auth_token_assignment, openai_style_key, bearer_token, github_token, private_key_block, ipv4_literal, email_address) 전부 false — 02-CODEX-WATCH-AND-CLI-SAFETY-CHECK.json 패턴 불리언 키 7개와 1:1 일치. 이전 '8종' 표기는 JSON 명시 키보다 1종 많아 정정한다. 별도의 8번째 패턴은 검증 기록이 없으므로 완료로 표기하지 않는다(UNVERIFIED).`

**이 패키지 스캔(`05-SENSITIVE-SCAN.json`)의 1:1 강제**:

- `patterns_checked` **20종** = `pattern_boolean_check` 불리언 키 **20개** (이름 목록 완전 일치, `pattern_count_boolean_keys_one_to_one: true`).
- 보고 문구의 패턴 수와 JSON 불리언 키 수를 항상 같게 생성한다(`src/sensitive_scan.py`).

---

## R2-M03 — 카드 `M04` 추적표의 요청서 섹션 참조 정정

**이전(잘못된 참조)** — `04-FIELD-PILOT-01-CARD-R2.md` 부록 추적 매트릭스(401행):

> `| M04 메타데이터 스캔과 실제 입력 안전성 범위 분리 | `01` §5 · `05-SENSITIVE-SCAN.json` `scope_note` | 정정 |`

**사실 확인**: `01-REVIEW-REQUEST.md`는 `§1 이 패키지의 파일` · `§2 검토·판정을 요청하는 항목` · `§3 경계 상태` · `§4 회신 형식`의 4개 절 구성이며 **`§5`는 존재하지 않는다**. 스캔 범위 분리 문구는 **`§2` 검토 요청 항목 5(스캔·체크섬)**에 있다.

**교정 문안**:

> `| M04 메타데이터 스캔과 실제 입력 안전성 범위 분리 | `01` §2 항목 5(스캔·체크섬) · `05-SENSITIVE-SCAN.json` `scope_note` | 정정 |`

**이 패키지 반영**: `01-REVIEW-REQUEST.md`에 같은 취지의 범위 문구를 `§2` 항목으로 두고, `05-SENSITIVE-SCAN.json`의 `scope_note`에 실제 감사 입력 스캔 `UNVERIFIED`를 명시한다.
