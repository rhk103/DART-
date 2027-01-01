# `D-03` 실데이터 익명화 집계본 — `v8.51-GO-LIVE-AUDIT` 최우선 권고 후속 회신 자료

- **패키지 폴더:** `d03-realdata-audit-dryrun-anonymized-20270101/` · **저장소:** `rhk103/DART-` (`main`, public)
- **대상 감사:** `v8.51-GO-LIVE-AUDIT` (`DART-GO-LIVE-01`, 감사 기준 시각 2027-01-01 13:03:52 KST, 고정 커밋 `c8daac24d385839629a27b3fe89388ec033a4e0f`)의 **최우선 권고(타 금융 모듈·오염 데이터 조사 병렬 착수, 독립 제품 재구성·드라이런 실측)**
- **직전 D-03 게시 커밋(`parent_d03_commit`):** `2d4c6670dc2a5aa5fff72f84f902737aa62e4d90` (P2-R17 감사 팩, `d03-p2r17-*`)
- **이 게시 커밋의 git 부모:** `12e5ea897b6df8d26a8a82204aee14ec2e551493` (`rhk103/DART-` 게시 시점 `main` HEAD)
- **성격:** 로컬 격리 샌드박스에서 수행한 실데이터 감사·R17-G 드라이런 결과의 **완전 익명화·집계본**입니다. 운영 DB 접촉 0 · 텔레그램 발송 0 · 제품 저장소(`rhk103/dart`) 무수정 · `IAAS` 무접촉(`iaas_mixed: false`) · 승인 발급 아님(`approval_issued: false`, `operationalCutoverReady: false`).
- **작성:** 2027-01-01 (Asia/Seoul)

---

## 0. 요청 사항 (표준 문구)

> "안전 경계(금액·데이터 손상·보안/격리 위반)는 절대 낮추지 않되, 비차단·문서/메타 지적은 MINOR/후속 백로그로 분리하고 실가동에 가장 빠른 최소 경로로 판정·권고해 주세요."

이 익명화·집계본에 대해 아래를 독립 검토·판정해 주세요.

1. **실데이터 오염 집계 검토** — `01-ANONYMIZED-REAL-DATA-AUDIT-REPORT.md` / `02-CONTAMINATION-SUMMARY-ANON.json`의 C-01~C-17 집계(고위험 3계열 34행 = C-01 4 · C-02 1 · C-03 29, medium 6계열, low 1계열, info 7계열)와 교정 권고가 v8.51 D-13 트랙 D의 최소 조사 산출물에 부합하는지, 누락·과대·재분류·우선순위 의견을 주세요. 특히 C-02의 `23↔32` 연도 전위 추정(2032-10-21)과 원문 미대조 한계, C-01/C-03의 기준선 영향 차단 상태를 검토해 주세요.
2. **R17-G 실데이터 드라이런 해석** — 복원 DB에서 꺼낸 실 `extracted` JSON **23,582건**에 R16-G(기준)와 R17-G 후보(`d98fa61f`)를 무발송·비파괴 실행한 결과(**상태·경고 신원·분모·금액·searchSteps 변경 0**, 317건은 **신규 증거 필드 8종만 추가**, 1.344%)의 해석과 잔여 리스크를 검토해 주세요. `app.ts` 413 핸들러·텔레그램·DB 쓰기 경로는 이 드라이런에서 미실행이라는 범위 한계를 포함해 판정해 주세요.
3. **타 금융 모듈·공시 유형 분포의 추가 조사 우선순위** — `dart_disclosures` 17,702건의 유형·상태·영향도·파서 버전 분포, 자본이벤트·트랜치·기준선 분포, `dart_collection_runs`·`dart_events`·`dart_power_map_*` 분포를 보고 v8.51 트랙 B/D에서 다음으로 조사할 우선순위를 제안해 주세요.
4. **익명화·집계 처리의 감사 가능성** — `04-ANONYMIZATION-SCAN.json`의 `PASS_0_HITS`와 제거·보존 범위를 확인하고, 독립 검토에 추가로 필요한 **비식별 집계**가 있는지 의견을 주세요(원본 덤프·raw JSON은 로컬 전용이라 게시하지 않았습니다).

**회신 형식:** 상세한 검토 보고서 본문(표·근거·C-01~C-17 ID 인용·판정 근거 포함)을 생략 없이 전부 작성해 주시고, 맨 마지막에 기계 검증용 요약 JSON 블록 하나를 붙여 주세요. (권장 스키마: `D03-REALDATA-AUDIT-REPLY-V1` — `package`, `auditor`, `verdict` [PASS | CONDITIONAL | FAIL | BLOCK], `findings[]` [id·severity·summary·recommendation], `contamination_review`, `dryrun_review`, `module_priority_review`, `anonymization_review`, `approval_issued: false`, `issued_at_utc`.)

---

## 1. 패키지 구성 (7파일)

| 파일 | 역할 |
|---|---|
| `00-AUDIT-REQUEST.md` | 이 후속 회신 요청서(제어 파일) |
| `01-ANONYMIZED-REAL-DATA-AUDIT-REPORT.md` | 실데이터 감사·R17-G 드라이런 익명화·집계 보고서(§1 복원 검증, §2 오염 집계, §3 C-02 상세, §4 모듈 분포·잔여 리스크, §5 드라이런) |
| `02-CONTAMINATION-SUMMARY-ANON.json` | 오염·이상치 C-01~C-17 기계 판독 집계 + 모듈 분포·복원 대조 |
| `03-DRYRUN-DIFF-SUMMARY-ANON.md` | R17-G 드라이런 diff 설명·판정·재현 방법 |
| `03-DRYRUN-DIFF-SUMMARY-ANON.json` | 드라이런 diff 기계 판독 집계 |
| `04-ANONYMIZATION-SCAN.json` | 익명화·민감정보 정규식·디나일리스트 스캔 결과(`PASS_0_HITS`) 및 스캔 대상 파일 해시 |
| `SHA256SUMS.txt` | 위 6파일의 SHA-256(자기 자신 제외, 비순환) |

### 읽는 순서 (권장)

1. 이 문서(`00-AUDIT-REQUEST.md`) → 2. `01-ANONYMIZED-REAL-DATA-AUDIT-REPORT.md` → 3. `02-CONTAMINATION-SUMMARY-ANON.json` → 4. `03-DRYRUN-DIFF-SUMMARY-ANON.md` → 5. `03-DRYRUN-DIFF-SUMMARY-ANON.json` → 6. `04-ANONYMIZATION-SCAN.json` → 7. `SHA256SUMS.txt`.

---

## 2. 핵심 수치 요약 (2027-01-01, 원본 작성 13:40~13:45 KST)

| 지표 | 값 |
|---|---:|
| 복원 성공 (PG 18.7 격리 샌드박스) | public **54테이블** · metadata 대조 **11/11 정확 일치** · `pg_restore` rc 0(20.2초) |
| 복원 대상 최신 시점 | `report_date` 2026-12-31 · 최신 수집 run 2027-01-01 12:43:12 KST success |
| 오염·이상치 전수 | **17계열(C-01~C-17)** — high 3계열 **34행** · medium 6계열 · low 1계열 · info 7계열 |
| 고위험(C-01~C-03) | C-01 **4** · C-02 **1** · C-03 **29** (기준선 영향: C-01 1개사 `pending_review` 차단, C-02 1개사 `verified`로 이미 반영) |
| C-02 패턴 | 미래 날짜 **2032-10-21** 1행 · 같은 접수번호 54행 중 유일 · **23↔32 연도 전위 추정** · 기준선 +2,172주(0.017%) 이중 계상 추정 |
| 공시 유형 분포 | 전환사채 6,753 · 유상증자 6,374 · 기타 공시 2,257 · 기타 자금조달 529 · 신주인수권부사채 492 · 교환사채 346 · 그 외 |
| 자본 원장/트랜치/기준선 | capital events **32,822** · tranches **3,492** (CB 2,981·EB 250·BW 246·RCPS 15) · baselines **1,150** |
| 수집 실패율 | `dart_collection_runs` 9,913 중 실패 계열 **3,796(38.3%)** — api_error 1,446·failed 937·rate_limited 861·empty 552 |
| **R17-G 드라이런** | 실 `extracted` **23,582건** 전수 평가 · changed **317건(1.344%)** · **state 변경 0 · warning 코드 변경 0 · 분모·금액 변경 0 · 기존 필드 값 변경 0 · 입력 변형 0** |
| 드라이런 차이 | **신규 증거·계측 필드 8종 추가뿐** (317건 전부 `feasibleMinStatus=EXACT`, `minimumExactnessBasis=NO_ARITHMETIC_EXCLUSION`, `unprovenArithmeticExclusionCount=0`, `searchSteps` 합 317 양측 동일) |
| 드라이런 상태 분포(양측 동일) | CONSISTENT 13,695 · MISSING_DENOMINATOR 9,552 · CONFLICT 315 · UNVERIFIED_SCOPE 20 · 경고 526개/335레코드 |

**신규 8필드 목록(정확)**

1. `arithmeticExclusionDispositions`
2. `unprovenArithmeticExclusionCount`
3. `minimumExactnessBasis`
4. `selectedAmountSetEntryCount`
5. `sameAmountCandidateProbeCount`
6. `candidateKeyCanonicalizationEntryCount`
7. `maximumBestUpdateCount`
8. `maximumBestUpdateCopiedEntryCount`

**드라이런 판단 요약:** 실데이터 23,582건에서 R17-G 후보는 기존 계산·판정을 바꾸지 않았다(**behavior-preserving**). 원천 데이터 오염(C-01~C-03)은 별개 원인이며 R17-G 적용으로 해소되지 않으므로 데이터 교정 과제로 분리했다. `app.ts`의 413(payload 512KB) 처리 변경과 텔레그램·DB 쓰기 경로는 이 데이터 드라이런에서 실행하지 않았다(HTTP 전송 계층은 R17-A F16-14 시험으로 검증된 범위).

---

## 3. 검증 방법

```bash
# 폴더 안에서 무결성 확인 (자기 제외 6항목, 기대: 6/6 OK)
sha256sum -c SHA256SUMS.txt
```

- 이 폴더의 모든 파일은 `rhk103/DART-` 저장소의 **같은 커밋 하나**에 고정되어 있습니다: `https://raw.githubusercontent.com/rhk103/DART-/<COMMIT_SHA>/d03-realdata-audit-dryrun-anonymized-20270101/<파일명>` (`main` 최신 대신 반드시 전달받은 커밋 SHA로 고정).
- 이 커밋은 새 폴더 `d03-realdata-audit-dryrun-anonymized-20270101/`만 추가하는 단일 비강제 fast-forward 커밋이며, 기존 `d03-*`·`iaas-*` 등 어떤 폴더도 수정·삭제하지 않습니다.
- `04-ANONYMIZATION-SCAN.json`의 `files[]`에 스캔 대상 5개 파일(00~03)의 바이트·SHA-256을, `rules[]`에 규칙별 hits 0을 기록했습니다. 04 자신과 `SHA256SUMS.txt`는 스캔 대상에서 자기 참조를 피하기 위해 제외했습니다.

---

## 4. 익명화·경계·한계 (투명 고지)

1. **완전 익명화·집계본** — 이 패키지에는 개별 회사명, `corp_code`, `rcept_no`/접수번호, DB 행 ID, 텔레그램 메시지 ID, 종목코드, 내부 호스트명이 **0건**입니다(회사·행·접수는 `CORP_*`·`ROW_*`·`RECEIPT_*` 라벨로 치환, 회사 단위 세부 금액은 비율·패턴으로 일반화). **원본 덤프·raw `extracted` JSON·DB 스냅샷·로컬 전용 `chmod 700` 원본 폴더는 게시하지 않았고 커밋에도 포함되지 않았습니다.**
2. **민감정보 미수집** — `dart_bot_settings`, `dart_auth_codes`, `dart_admin_sessions` 등 민감 테이블은 덤프에 존재하나 내용을 조회·덤프하지 않았습니다(행 수만 통계로 확인). 설정값·토큰·키·이메일·VM IP·실명은 수집·기재하지 않았습니다. 스캔 판정 **`PASS_0_HITS`**.
3. **D-03 전용 / `iaas_mixed: false`** — 이 패키지에 `IAAS`의 항목·수치·판정은 0건입니다. `IAAS`라는 단어는 무접촉·미혼합 경계 선언에만 쓰였습니다.
4. **드라이런 범위 한계** — 실데이터 입력 23,582건에 대한 `assessFinancialConsistency` 비교만 수행했습니다. `app.ts` 413 핸들러, 텔레그램 발송 경로, DB 쓰기 경로는 호출하지 않았습니다(발송 0·쓰기 0). 이 문서는 R17-G 통합 검증 전체나 제품 합격 판정을 대체하지 않습니다.
5. **원문 대조 한계** — C-02(`2032-10-21`)는 로컬 덤프에 원문 raw 문서가 없어 **가설 단계**이며, `23↔32` 연도 전위 추정은 주변 행 순서·동일 단가·접수일 대비 미래 날짜 근거에 기반합니다. 운영 DB·DART 원문 재확인과 교정은 별도 승인이 필요합니다.
6. **승인 아님** — `approval_issued: false`, `operationalCutoverReady: false`. 이 패키지는 외부 독립 검토 의견 요청을 위한 자료이며 어떤 기술 승인·제품 반영·운영 전환 권한도 부여하지 않습니다. 운영 DB 교정·제품 반영·실제 발송은 0건입니다.
7. **공개 저장소 고지** — `rhk103/DART-`는 public 저장소이며 이 폴더는 인터넷 누구나 열람할 수 있고 Git 이력에 영구 보존됩니다. 비밀값·개인정보·원본 실데이터는 포함하지 않았습니다.

---

## 5. 참고 — 원본 로컬 전용 산출물과의 관계

- 이 게시본은 로컬 전용 원본 감사 산출물 4파일(`00-REAL-DATA-AUDIT-REPORT.md`, `01-CONTAMINATION-SUMMARY.json`, `02-DRYRUN-DIFF-SUMMARY.md/.json`)을 기반으로 **익명화·집계 재작성**한 별도 문서입니다. 원본 파일 자체는 게시하지 않았고 수정하지 않았습니다(로컬 `chmod 700/600` 유지).
- 원본과 게시본의 집계 수치·비율·심각도·유형·패턴·필드명은 동일하며, 식별자·회사 단위 세부값만 제거·일반화했습니다. 원본 SHA-256은 `SHA256SUMS.txt`가 아니라 로컬에만 보관합니다.
