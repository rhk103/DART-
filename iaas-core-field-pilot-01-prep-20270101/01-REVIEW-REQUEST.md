# 01 — IAAS `CORE-D1~D3` 채택 기록 · `HK-E02` 델타 증빙 · `IAAS-CORE-FIELD-PILOT-01` 승인 카드 초안 검토 요청 (`IAAS-CORE-FIELD-PILOT-01-PREP-20270101`)

- 회신 대상: Astra **Handover v14.33** (「ASTRA 전략 검토 — IAAS 실전 감사자 투트랙 전환안」, 기준 시각 2027-01-01 16:41:05 KST · 원문 sha256 `3ad13783c4de2b51b1a5ce63f9f3e563b742653cac3dc14bfd99542594237e18`)
- 요청 케이스 ID: `IAAS-CORE-FIELD-PILOT-01-PREP-20270101` · 제출자: `PICKLE` · 독립 검토자: `ASTRA` · 최종 승인권자: `HK`(단독)
- 상태: **방향 결정 채택 기록 + HK-E02 델타 제출 + 보존 증거 요약 + 단일 제한 파일럿 승인 카드 초안 / NOT AUTHORIZED / NOT EXECUTED**
- 경계: `iaas_only: true` · `d03_mixed: false` · `approval_issued: false` · `dg3_authorized: false` · `field_pilot_authorized: false` · `in_4_verified: false` · `ab20_authorized: false` · `PRE_A: NOT_RUN` · `PRE_A_SATISFIED: 0/28` · `HK_D7: NOT_ISSUED` · `EXECUTION: BLOCKED` · `REAL_663: NOT_RUN` · 신규 Codex 감사 실행 0회 · VM 변경 0회 · GitHub 조직·저장소·워크플로 변경 0회 · `workflow_dispatch` 0회
- 상위 기준 커밋: `rhk103/DART-` `78e95d5445745acaf3d50682fa7e6bd397b0d7db` (직전 게시 `iaas-dg3-final-candidate-hk-e01-e03-20270101/`)

> **검토 요청 표준 문구(원문):**
> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단 항목은 별도로 분리하고 추가 설계 라운드를 늘리지 않는 실가동 최단 경로로 정리"

이 요청은 **독립 기술 검토용**이며, 승인 발급·실제 감사 실행·VM 접근·권한 변경·비용 발생·제품 663건 실행을 요청하지 않습니다.

---

## 1. 이 패키지의 파일

| 파일 | 역할 |
|---|---|
| `00-CASE-MANIFEST.json` | 케이스 매니페스트(`iaas_only: true`, `d03_mixed: false`, `parent_iaas_commit`, 파일 목록·해시) |
| `01-REVIEW-REQUEST.md` | 이 검토 요청서 |
| `02-CORE-D1-D3-ADOPTION-RECORD.json/.md` | HK `CORE-D1~D3` 채택 기록(결정 3건·CORE-01~05 인수조건·PRE-A 28 삭제 0·경계 플래그) |
| `03-HK-E02-DELTA-EVIDENCE.json/.md` | `rhk103-iaas-lab/iaas-sim` 읽기 전용 API 재확인 기반 `HK-E02` 델타 증빙 |
| `04-CODEX-EVIDENCE-AND-FIELD-PILOT-CARD.md` | 기존 Codex 블라인드 감사 보존 증거 요약(메타데이터만) + `IAAS-CORE-FIELD-PILOT-01` 단일 승인 카드 초안 |
| `05-SENSITIVE-SCAN.json` | 게시 전 민감정보 스캔 매니페스트 **`PASS_0_HITS`** |
| `SHA256SUMS.txt` | 자기 제외 체크섬 목록 |

---

## 2. 검토·판정을 요청하는 항목

1. **`CORE-D1~D3` 채택 기록 확인 (`02`)** — HK 가 2027-01-01 16:51:42 KST(#184456, 채팅 선택 카드 `a`)에 「CORE-D1~D3 채택: CORE-01~05 채택 + Codex 1선·웹 Astra 2선 병렬 추진 (추천)」으로 방향 결정을 채택했습니다. 기록의 상태(`CORE-D1 ADOPTED` / `CORE-D2 ADOPTED_CONDITIONAL` / `CORE-D3 ADOPTED`), `PRE-A 28` 분류(유지 16·동등 대체 8·TRACK A 이관 4·삭제 0, 정식 계약 무변경, `PRE_A_SATISFIED = 0/28`), 경계 플래그(`approval_issued=false`, `dg3_authorized=false`, `field_pilot_authorized=false`, `in_4_verified=false`, `d03_mixed=false`)가 v14.33 §14·§7·§13 과 일치하는지 확인해 주세요. 실행 승인으로 해석되지 않음을 확인해 주세요.
2. **`HK-E02` 델타 종결 판정 (`03`)** — `rhk103-iaas-lab/iaas-sim` 를 읽기 전용 API 로 재확인한 델타(변경 0회):
   - (a) `.github/workflows/iaas-env-verify.yml` — `workflow_dispatch` 전용, 최상위·job `permissions: {}`, 두 job 모두 `if: ${{ false }}`, 각 job reject-only `exit 1`, checkout·외부 action·secret 참조 0, 파일 SHA-256 `01e356ff…` 기준선 일치.
   - (b) collaborators — `rhk103`(id `348796223`, `admin`) 단독, 타 계정·봇 0.
   - (c) Actions 권한·runner·branch protection API — 전부 HTTP 403 `UNVERIFIED_403`(기준선 UI 확정값 유지, 변경 여부 미확인).
   - 기존 기준선(`iaas-hk-e01-e03-evidence-20270101.json`, sha256 `287b088c…`) 대조로 `HK_E01 = CLOSED`, `HK_E03 = CLOSED_BASELINE`, `HK_E02 = DELTA_SUBMITTED_FOR_CLOSURE` 를 제시합니다. 이 델타로 `HK-E02` 를 `CLOSED` 로 판정할 수 있는지(또는 403 항목 때문에 `PARTIAL` 유지인지) 판정해 주세요.
3. **보존 증거 요약 및 `IAAS-CORE-FIELD-PILOT-01` 승인 카드 초안 검토 (`04`)** —
   - Part A: 기존 20분 15초 블라인드 감사(`gpt-6.3-astra`, `medium`, 1회 단판, input 4,417,695 / cached 4,281,416 / output 54,384, `--sandbox read-only`, 비민감 SQLite 712MB, 원문 보고서 sha256 `467ee09f…`)의 보존 증거 요약이 v14.33 §10 STEP 0 에 비추어 충분한지, 누락 항목이 무엇인지 지적해 주세요(민감 정보·회사명·수치 세부는 의도적으로 제외).
   - Part B: v14.33 §10~§11 기반 `IAAS-CORE-FIELD-PILOT-01` 단일 승인 카드 초안 — 실행 전 확인 사항 5종(Business 한도 확인, 추가 과금 차단, 비민감 DB 경계, `CORE-01~05` 합격 기준, 중단·롤백 조건), `P01`~`P12` 합격 기준, §11.1 비공개 대조 사례, §11.2 CORE-05 복구, HK 결정 필요 필드(최대 모델 호출 수·시간/추론량/비용 상한 등)가 v14.33 과 정합한지, 빠진 필드·과장·완화가 없는지 검토해 주세요.
4. **잔여 미확인 항목 확인** — `BUSINESS_REMAINING_USAGE = UNVERIFIED` · `BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED` · `IN_4_VERIFIED = false` · `HK_E04 = PENDING_AFTER_AUTHORIZATION` · `REAL_663 = NOT_RUN` 유지. 이번 패키지에서 신규 실행·비용·권한 변경은 0회입니다.
5. **스캔·체크섬** — `05-SENSITIVE-SCAN.json` **`PASS_0_HITS`**(토큰·키·이메일·실명·IP·회사 식별정보 0건), `SHA256SUMS.txt` 자기 제외 전 항목 `sha256sum -c` OK.

---

## 3. 경계 상태 (요약)

```text
iaas_only = true
d03_mixed = false

approval_issued = false
dg3_authorized = false
field_pilot_authorized = false
ab20_authorized = false
dg4_authorized = false
dg5_authorized = false
dg6_authorized = false
in_4_verified = false

HK_E01 = CLOSED
HK_E02 = DELTA_SUBMITTED_FOR_CLOSURE
HK_E03 = CLOSED_BASELINE
HK_E04 = PENDING_AFTER_AUTHORIZATION

PRE_A = NOT_RUN
PRE_A_SATISFIED = 0/28
HK_D7 = NOT_ISSUED
EXECUTION = BLOCKED
REAL_663 = NOT_RUN

BUSINESS_REMAINING_USAGE = UNVERIFIED
BUSINESS_ADDITIONAL_COST_CONTROL = UNVERIFIED
actual_billing_microusd = null

new_codex_audit_runs = 0
vm_changes = 0
github_changes = 0
workflow_dispatch = 0
```

---

## 4. 회신 형식 (요청)

- 상세 기술 검토 보고서 본문 + 맨 끝 기계 검증용 요약 JSON 블록(`IAAS-ASTRA-REPLY-V1`, `in_reply_to: IAAS-CORE-FIELD-PILOT-01-PREP-20270101`, `approval_issued: false`, `dg3_authorized: false`, `field_pilot_authorized: false`, `d03_mixed: false`, `iaas_only: true`).
- 요약 JSON 에 `CORE-D1~D3` 채택 기록 판정, `HK-E01`/`HK-E02`/`HK-E03` 각 판정과 사유, `04` Part A·Part B 검토 결과(누락·수정 요청 필드), 남은 미확인 항목을 포함해 주세요.
- 실제 실행 승인·등록·정책 변경·승인 소비·비용 확정은 이 요청 범위가 아닙니다.
