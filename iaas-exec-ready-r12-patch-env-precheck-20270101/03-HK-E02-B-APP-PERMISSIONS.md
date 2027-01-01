# 03 — `HK-E02-B` Pickle App 실제 설치 권한 관측 (`IAAS-CORE-FIELD-PILOT-01-EXEC-READY-20270101`)

- 관측 시각: **2027-01-01 ~18:22 KST** · 관측자: **HK 직접 UI 캡처** (`HK_DIRECT_UI_ATTESTATION`)
- 경로: `Settings > Installed GitHub Apps > Pickle > Configure` (조직 `rhk103-iaas-lab`)
- 원본 스크린샷: **미포함**(익명화된 관측 사실만 기록)
- 경계: `iaas_only: true` · `d03_mixed: false` · `approval_issued: false` · 설정 변경 요청 0 · GitHub 변경 0

## 1. 관측 사실

| 항목 | 관측값 |
|---|---|
| App | **`Pickle`** · `Installed 2 hours ago` · Developed by `pickle-com` |
| Read access | `checks`, `commit statuses`, `metadata` |
| **Read and write access** | **`actions`, `code`, `issues`, `pull requests`** |
| Repository access | **`All repositories`** (현재 및 향후 조직 내 모든 저장소 + 공개 저장소 읽기) |

## 2. 정직한 의미 해석

1. 이전 `HK-E02-B` 관측(설치 App `Pickle` 1건뿐, pending 0건)은 **목록**일 뿐 **실제 쓰기 권한**을 증명하지 않았다(Handover v14.35 §1.2·§3.2 그대로).
2. 이번 관측으로 **`Pickle` App 자체가 조직 수준에서 `actions`·`code`·`issues`·`pull requests` 쓰기 권한을 보유**한다는 사실이 확인됐다.
3. 따라서 "비-HK 쓰기 권한 0"이라는 전제로는 `HK-E02-B`를 닫을 수 없다 → **`HK-E02-B = PARTIAL / MITIGATION_REQUIRED`**.
4. 이는 조직 `Actions: Disable` 정책과 **별개**다(`Actions: Disable`은 워크플로 실행을 막을 뿐, App의 `code`·`issues`·`pull requests` 쓰기 권한을 없애지 않는다).
5. 남는 통제 선택지는 ① Pickle 내부 통제(도구 승인·브랜치 보호 등)로 실행 시점 쓰기 차단 확인, ② 향후 GitHub App 저장소 범위·권한 축소(읽기 전용 또는 특정 저장소 한정), ③ 실행 직전 실제 권한 재확인(`HK-E04` 연계)이다. **결정은 HK 몫이며 이 패키지는 설정 변경을 요청하지 않는다.**
6. 이 패키지에서는 PICKLE 독립 API 재조회를 수행하지 않았고(이전 HTTP 403 이력), 설정 변경·GitHub 쓰기·워크플로 실행은 0회다.

## 3. 상태 반영

```text
HK_E02-B = PARTIAL_MITIGATION_REQUIRED — Pickle App 실제 쓰기 권한(actions·code·issues·pull requests, All repositories) 관측
HK_E02   = PARTIAL — 잔여 범주 1개(HK-E02-B)
HK_E04   = PENDING_AFTER_AUTHORIZATION
approval_issued = false
```
