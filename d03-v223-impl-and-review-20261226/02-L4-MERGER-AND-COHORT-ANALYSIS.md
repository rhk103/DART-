# 02. L4 — 합병보정 판정 경로 대조(읽기 전용 재현) · 코호트/L5 분석

## 1. 왜 세 경로가 갈라지는가 (REV222-m01)

같은 합병보정 행 집합에 대해 세 곳이 **각자 판정**한다.

| 경로 | 위치 | 판정 | 변경 여부 |
|---|---|---|---|
| ① 파서 내부 | `patched/src/dart-bot/dart-client.ts` → 이번에 `capital-actions.resolveMergerAdjustment` 로 통일 | `roundKey` 일치 · 의미키 `distinct` 1 → 후보 채택(자료형 가드 통과 시 적용), distinct > 1 → **미적용** | **교정**(행동 동일) |
| ② 공개 객체 | `structured.mergerAdjustment.rows` | 자료형 가드(`isPlausibleMergerRow`) 통과 행 전부 노출 — 경합 여부와 무관 | **변경 없음**(공개 계약) |
| ③ 원장 소비 | `capital-actions.ts:extractCorporateAction` | `wanted = Number(String(round).replace(/\D/g,""))` → `rows.find(r.round === wanted) ?? rows[0]` | **변경 없음**(원장 경로) |

- `resolveMergerAdjustment(rows, roundKey)` 는 파서 내부 단일 판정만 담당한다. ②③ 은 금지 경계(공개 계약·원장 소비자)라
  손대지 않고, 아래 격리 재현으로 차이를 증명해 **별도 승인 후보**로 남긴다.

## 2. 격리 합성 재현 (`tests/l4_merger_reproduction.mjs` → `results/l4-merger-reproduction.json`)

읽기 전용 — `capital-actions.ts` 를 esbuild 로 번들한 사본(`.tmp/d03_v223_impl/dbg/l4.mjs`)을 실행했고 원장 코드는
수정하지 않았다.

| 시나리오 | 파서 `postMergerAdjustment` | 공개 `mergerAdjustment.rows` | 원장 `extractCorporateAction` |
|---|---|---|---|
| L4-A 같은 회차 경합 90 vs 200 | **null(미적용)** | **1행(200, ratio 0.5)** | **200 적용** (wanted=10) |
| L4-B 같은 입력 순서 반전 200 vs 90 | null | 1행(200) | 200 적용 (순서 무관) |
| L4-C 상세 회차 317-1 문서 + 행 317-1(20,001)·318-1(30,001) | 20,001 적용 | 2행 | wanted=**3171** → 일치 행 없음 → `rows[0]` = 20,001 (우연히 일치) |
| L4-D 상세 회차 318-1 문서 | **30,001 적용** | 2행 | wanted=**3181** → 일치 없음 → `rows[0]` = **20,001 (다른 회차 행 오적용)** |
| L4-E 단일 행 100 | 100 적용 | 1행(100) | 100 적용 (정상 대조) |

### 승인 후보(변경 없음)

1. **공개 `mergerAdjustment.rows` (IND222-41)** — 미적용(경합)인데 자료형 가드를 통과한 1행이 노출된다.
   제안(승인 시): `resolveMergerAdjustment` 판정을 공개 객체 생성에도 적용해 경합이면 `rows: []`(또는 `null`) + `conflict` 표식.
2. **원장 `extractCorporateAction`** — (a) 상세 회차 문자열의 숫자 결합(`"317-1회" → 3171`)이 `round`(317)와 맞지 않아
   항상 `find` 실패 → `rows[0]` 폴백, (b) 폴백 자체가 다른 회차 행을 적용(L4-D: 30,001 대신 20,001).
   제안(승인 시): `resolveMergerAdjustment` 를 원장 경로에도 적용하고 회차 일치는 정규화된 회차 키(상세 회차 포함)로만.
3. **평가기 처리** — `v223-enhanced-eval` 의 `adv222` 스위트에서 IND222-41 은 `deferredFails` 로 **분리 표시**(숨기지 않음):
   종료 코드에는 넣지 않되 결과 JSON `suites.adv222.deferredFails` 에 사유와 함께 남긴다.

## 3. 33코호트 — L5 재확인 (읽기 전용, 로컬 보존 zip만)

- `cohort33-v223-full.jsonl` sha256 `408fd34af472cdbc53664186339ee5e5321e6c4107fca2176d9f313c75c672e5` — v2.2.2 와 **바이트 동일**, diff 0필드
  (`results/cohort33-diff-v222-v223.json`).
- v2.2→v2.2.1 51필드 분류(v2.2.2 `02-COHORT-51FIELD-GROUND-TRUTH.md`)에 대한 이번 판본의 재확인:
  - **`bondName` 7건 재분류** (`results/l5-evidence.json` `bondName7`): 7문서 모두
    · 원문 명칭 실재(행 일치 2~11행): 유지
    · 자기사채 취득 라벨 `취득 대상 사채`·`만기전 취득`·`취득 후 사채의 권면`·`매각 대상 사채`·`만기전취득사유` **각 0건** → 취득 사건 없음
    · 객체 생성 경로: `parse/structured-fields/treasury-bond.ts` `readTreasuryBonds` — 109행에서 `treasuryBondAcquisition = { issueRound, bondName: exactIssuanceName, … }`
      생성 후, 786행에서 취득 게이트(`acquisitionGateOpen`) 닫힘 시 **다른 필드만 null 로 비우고 `issueRound`·`bondName` 은 남긴다**
    · 분류: **원문 명칭 존재 · 객체 귀속 미확정**(정상 복원 아님 · 오염 아님)
  - **`20201014000275`** (`receipt20201014000275`): 11행 일치 — `합병 전 제1회, 제2회, 제3회차 이디지씨헬스케어(주) 무기명식 사모 전환사채… 합병 후 제4회, 제5회, 제6회차로 회차가 변경`(9행) ·
    `제3회차 무기명 무보증 공모 전환사채 발행의 건`(3행 + 정정 2행). 문서 표제 `증권신고서(채무증권)`.
    ⇒ 공모 제3회차(현재 신고서 발행 대상)와 합병 승계 4~6회차(타 법인 사모)는 **역할이 다르다**. 최상위 `issueRound=3회` 가
    공모 현재 사건을 가리킬 근거는 있으나 v2.2.1+ 는 상호 정합으로 null 유지 → **미결 정책 후보**.
  - **`20261105000517`** (`receipt20261105000517`): 문서 전체 `(?<![0-9.,])50\s*%` 16행. `지급보증` + `%` 동시 출현 **0행**,
    `50% 이내` **0행** → v2.2.1 보고서의 인용 문구는 원문에 없다. v2.2 `matchCallOptionLimitRate` 4패턴을 원문에 직접 대조하면
    1번 패턴 `(\d+)%\s*(?:를|을)?\s*초과하지\s*않` 이 **32,552행**(`지분율이 50%를 초과하지 않지만 … 종속기업투자로 분류`)·
    **55,531행**(동일 문구)에서 일치한다. 2번 패턴은 `전자등록 총액의 100%`(483·591·2408행) 등 더 앞선 다른 값.
    ⇒ 50% 는 **지분율(종속기업 판단) 각주**가 한도율 패턴 1 로 오채택된 것. `50% × 780,000,000,000 = 390,000,000,000`(보고된 maxAmount)과 일치.
- 정정은 `04-ERRATA-V222-REPORTS.md` 에 원본 무수정 부록으로 기록했다(기존 보고서 미수정).
