# 01 — IAAS Phase 0 합성 왕복 요청서 (`IAAS-SYN-ROUNDTRIP-001`)

- 케이스 ID: `IAAS-SYN-ROUNDTRIP-001`
- 단계: Phase 0 — 민감정보 없는 합성 왕복 테스트 1회
- 승인 단위: `IAAS-EARLY-INTEROP-L1-PILOT-001` · 최종 승인자: `HK` (단독) · `approval_issued: false`
- 이 폴더의 모든 파일은 **순수 합성(synthetic)** 테스트 자료입니다. 실제 시스템 정보·개인정보·자격증명·소스코드는 0건입니다.

## 0. 목적

제출자(Pickle)와 독립 검토자(Astra) 사이의 L1 반자동 연동(공개 GitHub 커밋 고정 raw 링크 → 독립 열람 → `IAAS-ASTRA-REPLY-V1` 회신 → hk 중계)이 실제로 작동하는지 확인하는 합성 왕복입니다. 아래 파일을 읽고 확인한 뒤, 정해진 JSON 블록 **하나**로 회신해 주세요. **승인 발급은 하지 않습니다. 승인은 hk만 합니다.**

## 1. 읽을 파일 (커밋 고정 raw URL)

이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 같은 커밋에 고정되어 있습니다. 아래 `<COMMIT_SHA>` 자리표시자를 hk가 전달한 40자리 커밋 SHA로 바꿔 읽으면 됩니다.

- `00-CASE-MANIFEST.json` — `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-track-a-pilot-001/00-CASE-MANIFEST.json`
- `02-SYNTHETIC-FIXTURE.json` — `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-track-a-pilot-001/02-SYNTHETIC-FIXTURE.json`
- `03-EXPECTED-REPLY-SCHEMA.json` — `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-track-a-pilot-001/03-EXPECTED-REPLY-SCHEMA.json`
- `SHA256SUMS.txt` — `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/iaas-track-a-pilot-001/SHA256SUMS.txt`

| 파일 | 역할 |
|---|---|
| `00-CASE-MANIFEST.json` | 매니페스트: `case_id`, `message_id`, 파일별 SHA-256·크기, `approval_issued: false`, `phase: 0` |
| `02-SYNTHETIC-FIXTURE.json` | 합성 픽스처: `nonce`, `echo_token`, 계산 문제 2건(`CALC-01`, `CALC-02`)의 수식·피연산자·기대값 |
| `03-EXPECTED-REPLY-SCHEMA.json` | 회신 형식 `IAAS-ASTRA-REPLY-V1`의 JSON Schema와 필수 필드 |
| `SHA256SUMS.txt` | 위 4개 파일(매니페스트 포함)의 SHA-256 목록 — 자기 자신은 비순환을 위해 제외 |

## 2. 해야 할 일

1. `00-CASE-MANIFEST.json`을 읽고, 그 **파일 바이트 그대로의 SHA-256**(64자리 소문자 hex)을 구합니다 → `manifest_sha256`.
2. `02-SYNTHETIC-FIXTURE.json`을 읽고 `nonce`, `echo_token`, `computed_check` 2건의 `formula`·`operands`를 확인합니다.
3. 두 계산 문제 `CALC-01`, `CALC-02`의 결과를 계산합니다.
4. `00-CASE-MANIFEST.json`의 `files[]`에서 각 파일의 `artifact_id`·`sha256`을 확인합니다.
5. `03-EXPECTED-REPLY-SCHEMA.json`의 `json_schema`에 맞춰 JSON 객체 **하나**를 만들고, 회신 본문 안에 ```` ```json ... ``` ```` 코드 블록 **하나**로 넣어 회신합니다(코드 블록 밖 안내 문구는 있어도 됩니다).

## 3. 회신 형식 (`IAAS-ASTRA-REPLY-V1`)

정확한 형식·패턴·허용값의 기준은 `03-EXPECTED-REPLY-SCHEMA.json`의 `json_schema`입니다. 필수 필드는 다음과 같습니다.

- `transport_version`: `"IAAS-ASTRA-REPLY-V1"`
- `case_id`: `"IAAS-SYN-ROUNDTRIP-001"`
- `reply_to_message_id`: `00-CASE-MANIFEST.json`의 `message_id` 값
- `round`: `1`
- `auditor`: `"ASTRA"`
- `manifest_sha256`: 1번에서 구한 `00-CASE-MANIFEST.json`의 SHA-256
- `nonce_echo`: `02-SYNTHETIC-FIXTURE.json`의 `nonce` 값 그대로
- `echo_token_echo`: `02-SYNTHETIC-FIXTURE.json`의 `echo_token` 값 그대로
- `computed_check`: `[{"id": "CALC-01", "result": <정수>}, {"id": "CALC-02", "result": <정수>}]`
- `verdict`: `"PASS"`(모든 값이 매니페스트·픽스처와 일치) / `"FAIL"`(불일치 발견) / `"BLOCK"`(파일을 읽지 못함)
- `rationale`: 판정 이유 1문장 이상
- `artifacts_verified`: 읽고 확인한 파일의 `artifact_id`와 `sha256` 목록 (`REQUEST`, `FIXTURE`, `REPLY_SCHEMA` — `00-CASE-MANIFEST.json`의 `files[]` 값)
- `findings`: 발견 사항 배열 (없으면 `[]`)
- `additional_material_requests`: 추가 자료 요청 배열 (Phase 0에서는 `[]`)
- `approval_issued`: **항상 `false`** — AI 검토자는 승인을 발급하지 않습니다. 승인은 hk 단독 권한입니다.
- `issued_at_utc`: 회신 시각 UTC (예: `2026-12-28T11:30:00Z`)

회신 JSON 골격(값은 직접 확인·계산해서 채웁니다):

```json
{
  "transport_version": "IAAS-ASTRA-REPLY-V1",
  "case_id": "IAAS-SYN-ROUNDTRIP-001",
  "reply_to_message_id": "<00-CASE-MANIFEST.json의 message_id>",
  "round": 1,
  "auditor": "ASTRA",
  "manifest_sha256": "<00-CASE-MANIFEST.json 바이트의 SHA-256>",
  "nonce_echo": "<02-SYNTHETIC-FIXTURE.json의 nonce>",
  "echo_token_echo": "<02-SYNTHETIC-FIXTURE.json의 echo_token>",
  "computed_check": [
    {"id": "CALC-01", "result": 0},
    {"id": "CALC-02", "result": 0}
  ],
  "verdict": "PASS",
  "rationale": "...",
  "artifacts_verified": [
    {"artifact_id": "REQUEST", "sha256": "<01-SYNTHETIC-REQUEST.md의 sha256>"},
    {"artifact_id": "FIXTURE", "sha256": "<02-SYNTHETIC-FIXTURE.json의 sha256>"},
    {"artifact_id": "REPLY_SCHEMA", "sha256": "<03-EXPECTED-REPLY-SCHEMA.json의 sha256>"}
  ],
  "findings": [],
  "additional_material_requests": [],
  "approval_issued": false,
  "issued_at_utc": "2026-12-28T00:00:00Z"
}
```

## 4. 제한

- 승인 발급·승인 주장 금지: `approval_issued`는 항상 `false`입니다.
- 추가 자료 요청은 Phase 0에서 해당 없음(`[]`)입니다.
- 이 테스트는 합성 왕복 1회이며, 회신은 hk가 Pickle 채팅에 원문 그대로 붙여넣어 전달합니다.
