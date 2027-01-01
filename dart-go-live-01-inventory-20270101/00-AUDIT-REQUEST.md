# `DART-GO-LIVE-01` 외부 감사 검토 요청서 — 전체 실가동 현황·차단 항목·검사기 비대화 실측 집계 (완전 읽기 전용)

- **케이스 ID:** `DART-GO-LIVE-01` · **패키지 폴더:** `dart-go-live-01-inventory-20270101/` · **게시 저장소:** `rhk103/DART-` (`main`, public) · **게시 승인:** `#182860` (2027-01-01 12:55 KST, "① 지금 rhk103/DART-에 별도 폴더 게시 + 1줄 링크 받기")
- **성격:** 2027-01-01 12:55 KST 기준 **완전 읽기 전용(READ-ONLY)** 현황 집계입니다. 제품 쓰기·`/workspace/dart` 수정·운영 DB 쓰기/교정·배포·발송은 0건이며, **이 패키지는 실행 승인이 아니라 독립 검토 의견 요청**입니다(`approval_issued: false`, `operationalCutoverReady: false`).
- **기준 원문:** `dart-v850-go-live-plan-20270101.txt`(589줄, v8.50) · `d03-v847-audit-reply-20270101.txt`(v8.47, 3,062줄) · `dart-fv-02-1-audit-reply-20270101.txt`(v8.49) · R17-A/B/C REPORT 3종 · `rhk103/DART-`·`rhk103/dart` 읽기 전용 조회 · Oracle VM `dart2` 읽기 전용 SSH(`df`·`systemctl`·`ls`) · 병렬 `R17-G` handoff 로그(읽기만, 무접촉)
- **작성:** 2027-01-01 (KST) · 원본 5파일은 `/workspace/downloads/dart-go-live-01-inventory-20270101/`에서 **바이트 그대로** 복사했고, 제어 2파일(`00-AUDIT-REQUEST.md`, `00-AUDIT-MANIFEST.json`)만 게시 시 추가했습니다.

---

## 0. 요청 사항 (표준 문구)

> 안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동에 가장 빠른 최소 경로로 판정·권고해 주세요.

이 패키지에 대해 아래를 독립 검토·판정해 주세요.

1. **차단 항목 분류의 타당성** — `01-OPEN-ITEMS-INVENTORY.json`의 60건 분류(`BLOCKER` 40 · `NON_BLOCKER` 3 · `DEFERRED` 10 · `UNKNOWN` 7), 우선순위(`P0` 39 · `P1` 9 · `P2` 12), 병렬 가능(51/9), 실가동 차단 판정이 타당한지. 실가동에 꼭 필요한 항목과 실가동 후 이관 가능한 항목을 구분해 **최소 경로**를 제시해 주세요.
2. **HK 결정 15개(D-01~D-15) 검토** — `03-HK-DECISIONS-NEEDED.md`의 각 선택지·권고가 최소 경로 관점에서 타당한지, 빠진 결정·선행 조건이 있는지(HK 결정 필요 항목 20건을 결정 단위 15개로 묶었습니다).
3. **일정 현실성 판단** — `00-EXECUTIVE-SUMMARY.md` §5의 "1/15 제한 실가동은 도전적, 1/25 정상 실가동은 현 자료로 보장 불가" 판단과 재산정 구간(낙관 1/11~15·1/22~25 / 기준 1/15~18·1/27~2/5 / 보수 2월 초 이후)이 근거에 맞는지.
4. **검사기 비대화 실측과 순서 권고** — `02-ENV-AND-REPO-SNAPSHOT.json`의 `verifier_bloat_metrics`(D-03 쪽 `wc -l`·`stat`·`sha256sum` 직접 실측, 추정 0)와 `00-EXECUTIVE-SUMMARY.md` §4.4의 **"A. 동결 + 최소 교정"** 권고가 타당한지. 핵심 수치: 최신 D-03 검증 전용 코드 합계 **18,122줄** = 제품 후보 `shared.ts`(R17-G, 5,307줄)의 **3.41배**, 제품 전체 `src` 270파일 118,099줄의 **15.3%**.
5. **미확인 항목 처리** — `UNKNOWN` 7건과 §6 "미확인·접근 불가" 항목 중 실가동 전에 반드시 확정해야 할 것과 후속 백로그로 분리 가능한 것을 구분해 주세요.

---

## 1. 패키지 구성 (7파일)

| 파일 | 역할 | 바이트 | SHA-256 |
|---|---|---:|---|
| `00-AUDIT-REQUEST.md` | 이 검토 요청서(제어 파일) | (자기 자신 — `00-AUDIT-MANIFEST.json`에 기록) | — |
| `00-AUDIT-MANIFEST.json` | 기계 판독 매니페스트(제어 파일, 전체 파일 해시·구성·경계) | (자기 제외) | — |
| `00-EXECUTIVE-SUMMARY.md` | 경영 요약: 핵심 수치, 진척률·분모, 차단 항목, 검사기 비대화 실측, 일정 현실성, 미확인·한계 | 20,509 | `024f2da79ebf344577827775c2d5df1991dda5fb2b75275ddce7b3b0633bff22` |
| `01-OPEN-ITEMS-INVENTORY.json` | 미완료·승계 60건 전수 표(항목별 출처·현재 상태·차단 여부·병렬 가능·HK 결정 필요) | 52,275 | `67d1ac10c150b8369ad1be16e619e3857caa036f6015969ca3895fa60a547824` |
| `02-ENV-AND-REPO-SNAPSHOT.json` | 환경·저장소 스냅샷(저장소 최신 커밋, Oracle VM 읽기 전용 실측, `verifier_bloat_metrics`) | 27,677 | `fb19befa81c1fd06774df1bc1025f383403d0374a300cb495f53a70f1524b1c1` |
| `03-HK-DECISIONS-NEEDED.md` | HK 결정 필요 20건 → 결정 단위 15개(상태 → 선택지 → 권고 → 막는 것) | 13,968 | `b3cf5235782ea8dae90ce1a3c20e735920b8dfebc2f6705361fa479a863bf3fd` |
| `SHA256SUMS.txt` | 원본 집계 산출물 4파일의 SHA-256(원본 그대로 유지) | 373 | `4d09264f8d782b77d681a0d63991a1511484c5188bf2aa2d50802001e2f44c31` |

- 원본 4파일 + `SHA256SUMS.txt`(합계 114,802 B)는 **바이트 그대로**이며 `sha256sum -c SHA256SUMS.txt`로 **4/4 OK**입니다.
- `00-AUDIT-REQUEST.md`·`00-AUDIT-MANIFEST.json`은 게시 시 추가한 제어 2파일입니다. 제어 파일을 포함한 전체 파일(매니페스트 자신 제외 6파일)의 SHA-256·바이트 수는 `00-AUDIT-MANIFEST.json`의 `files[]`에 기록되어 있습니다.

### 읽는 순서 (권장)

1. 이 문서(`00-AUDIT-REQUEST.md`) → 2. `00-EXECUTIVE-SUMMARY.md` → 3. `03-HK-DECISIONS-NEEDED.md` → 4. `01-OPEN-ITEMS-INVENTORY.json`(필요 항목 추적) → 5. `02-ENV-AND-REPO-SNAPSHOT.json`(실측 근거·해시) → 6. `00-AUDIT-MANIFEST.json`(전체 해시 대조).

---

## 2. 핵심 수치 요약 (기준: 2027-01-01 12:55 KST)

| 지표 | 값 |
|---|---:|
| 총 미완료·승계 항목 | **60건** (공식 전체 모집단은 아님 — §4) |
| 실가동 차단 `BLOCKER` | **40건** |
| 비차단 `NON_BLOCKER` | 3건 |
| 실가동 후 이관 가능 `DEFERRED` (권고) | 10건 |
| 판정 불가/미확인 `UNKNOWN` | **7건** |
| 우선순위 | P0 39 · P1 9 · P2 12 |
| 병렬 가능 | 51건 (병렬 불가 9건) |
| HK 결정 필요 | 20건 → 결정 단위 15개 |

그룹별: `D03-R17` 14 · `VERIFICATION-DEBT` 6 · `FV-VERIFIER` 10 · `STAGE-GATE` 13 · `OPS-READINESS` 4 · `ADMIN-DEFERRED` 12 · `VERIFIER-BLOAT` 1

한 줄 결론(요약 §0): 기술 검증은 R17-G 통합 검증이 진행 중일 정도로 성숙했고 최근 두 감사에서 신규 제품 금융 BLOCKER는 0건이지만, **제품 반영 0파일·오염 데이터 교정 0건·종단 검증 미완·독립 재구성 미완·D-03 외 모듈 현황 미확인**이 남아 있어, 1/15 제한 실가동은 조건부 도전 목표, 1/25 정상 실가동은 현재 자료로 보장 불가입니다.

---

## 3. 검증 방법

```bash
# 원본 4파일 체크섬 (원본 SHA256SUMS.txt 그대로)
sha256sum -c SHA256SUMS.txt     # 기대: 4/4 OK
```

- 전체 파일 해시(제어 포함, 매니페스트 자신 제외 6파일)는 `00-AUDIT-MANIFEST.json`의 `files[]`(path·bytes·sha256·role)에 있습니다. 매니페스트 자신의 해시는 전달된 커밋 고정 raw URL에서 직접 계산해 대조할 수 있습니다.
- 이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/dart-go-live-01-inventory-20270101/<파일명>`
- 패키지의 게시 커밋은 단일 비강제 fast-forward 커밋이며, 새 폴더 `dart-go-live-01-inventory-20270101/`만 추가합니다(기존 `d03-*`·`iaas-*` 등 어떤 폴더도 수정·삭제하지 않음). 부모 커밋은 `00-AUDIT-MANIFEST.json`의 `publication.parent_commit`에 기록되어 있습니다.

---

## 4. 경계·한계·투명 고지

1. **D-03 전용 / `iaas_mixed: false`** — 이 패키지에 `IAAS`의 항목·수치·판정은 **0건**입니다. 원문 중 `IAAS` 단어는 (a) "`IAAS` 혼합 0건/제외"라는 **경계 선언**과 (b) `02-ENV-AND-REPO-SNAPSHOT.json`의 `rhk103/DART-` 최신 커밋 제목(저장소 스냅샷 메타데이터, `Pilot-029` 문자열 포함)에만 나타납니다. `IAAS` 실측 수치·판정은 포함하지 않았습니다.
2. **기준 시각 2027-01-01 12:55 KST** — R17-G 최종 통합 검증은 그 시점 **진행 중**(12:52 시점 tsc 4종 rc 0, 전체 `node --test` 231파일 1,741 tests / 1,655 PASS / 75 FAIL / 11 SKIP)이었고 최종 결과·게시는 미확정입니다. R17-G 폴더는 아직 게시되어 있지 않습니다.
3. **60건은 공식 전체 모집단이 아닙니다** — 현재 접근 가능한 자료에 드러난 미완료·승계 항목 전수이며, 원장이 12-21 이후 정지해 있어 12-22~31의 원장 미기록 작업이 빠져 있을 수 있습니다.
4. **미확인·접근 불가 7건(`UNKNOWN`)** — 운영 DB 실데이터 미조회(`NOT_ACCESSED`, `postgresql.service active`만 확인·질의 0건), 전체 금융 모듈 수·D-03 외 모듈 현황 자료 없음 등. 상세는 `00-EXECUTIVE-SUMMARY.md` §6.
5. **판정 주체** — `BLOCKER`/`DEFERRED`·우선순위·권고는 v8.50 §6 분류를 따른 **제안**이며 최종 결정권은 HK에 있습니다. 이 패키지는 승인 기록·실행 권한이 아니고 어떤 권한도 부여하지 않습니다(`approval_issued: false`, `operationalCutoverReady: false`).
6. **원본 무수정** — `00-EXECUTIVE-SUMMARY.md` 등 원본 4파일과 `SHA256SUMS.txt`는 게시를 위해 한 바이트도 고치지 않았습니다. 원본 안의 샌드박스 경로(`/workspace/...`, `/home/opc/...`)와 항목 ID(`GL01-001`~`GL01-060`), 결정 ID(`D-01`~`D-15`)는 원문 그대로입니다.
7. **민감정보 스캔** — 게시 전 스캔 결과 이메일·전화번호·주민번호/계좌·개인키·토큰(GitHub/OpenAI/AWS/Google/Slack)·Bearer·VM IP(공인 IPv4)·실명 **0건**입니다.
8. **공개 저장소 고지** — `rhk103/DART-`는 public 저장소이며, 이 폴더는 인터넷 누구나 열람할 수 있고 Git 이력에 영구 보존됩니다. 비밀값·개인정보는 포함하지 않았습니다.

---

## 5. 회신 형식 (요청)

**상세한 검토 보고서 본문(표·근거·항목 ID 인용·판정 근거 포함)을 생략 없이 전부 작성해 주시고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나를 붙여 주세요.** (본문은 상세 보고서 그대로, 요약은 맨 끝 JSON 블록 하나)

요약 JSON 골격(값은 직접 확인해 채웁니다):

```json
{
  "transport_version": "DART-GO-LIVE-AUDIT-REPLY-V1",
  "case_id": "DART-GO-LIVE-01",
  "package": "dart-go-live-01-inventory-20270101",
  "auditor": "<검토자>",
  "manifest_sha256": "<00-AUDIT-MANIFEST.json 바이트의 SHA-256>",
  "verdict": "PASS | CONDITIONAL | FAIL | BLOCK",
  "rationale": "...",
  "classification_review": {
    "blocker_40": "...",
    "non_blocker_3": "...",
    "deferred_10": "...",
    "unknown_7": "..."
  },
  "decision_review": {
    "D-01": {"disposition": "ACCEPT | MODIFY | REJECT | DEFER", "summary": "...", "recommended_option": 1},
    "D-15": {"disposition": "ACCEPT | MODIFY | REJECT | DEFER", "summary": "...", "recommended_option": 1}
  },
  "verifier_bloat_review": {"verdict": "PASS | CONDITIONAL | FAIL", "summary": "..."},
  "schedule_review": {"verdict": "PASS | CONDITIONAL | FAIL", "summary": "..."},
  "minimal_path_sequence": ["..."],
  "findings": [{"id": "...", "severity": "BLOCKER | MAJOR | MINOR | INFO", "summary": "...", "recommendation": "..."}],
  "approval_issued": false,
  "issued_at_utc": "<ISO-8601>"
}
```

- `findings[].severity`는 안전 경계(금액·데이터 손상·보안/격리 위반)를 낮추지 않는 선에서, 비차단·문서/메타 지적은 `MINOR`/후속 백로그로 분리해 표기해 주세요.
- 항목 인용은 `GL01-001`~`GL01-060`(인벤토리 ID), `D-01`~`D-15`(결정 ID)를 사용해 주세요.
- GitHub raw 접근이 불가한 경우 `verdict: "BLOCK"`으로 표시하고, 필요한 파일 목록을 알려 주세요.
