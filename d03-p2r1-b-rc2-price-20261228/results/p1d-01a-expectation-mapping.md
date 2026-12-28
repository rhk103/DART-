# P1D-01a 기대 변경 대응표 (v8.31 §7.2)

- 시험: `P1D-01a: NEW_RECORD 에서 본문 유래 회차(body)는 사건 정체성·현재 회차로 저장·공개되지 않는다`
- 파일: `artifacts/api-server/test/d03-p1d-structural-fixes.test.mjs` (테스트 파일 의도적 변경 1건 — 제품 테스트 기대값)
- 변경 유입: P2-C `p2c-from-p1d.patch` → P2-G 통합 패치 `p2g-from-p1d.patch` L1517~1526 (`9921772afd6b4c4525de4da6867530ee562e7d83e587a9a77d74ecb1b7c44688`)

## 1. 원본(P1-D) ↔ 변경 기대(P2-C/P2-G)

| 구분 | 기대값 | 의미 |
|---|---|---|
| P1-D 원본 (`p1d-from-auths.patch` 기준 L108) | `assert.equal(draft.exactIssuanceName, null);` | 본문 유래(body, 미입증) 회차 `3회`가 발행명칭에 포함되면 **발행명칭 전체를 null 로 삭제** |
| P2-C/P2-G 변경 기대 (L108~110) | `assert.equal(draft.exactIssuanceName, "무기명식 이권부 전환사채");` | 보류된 회차와 **같은 회차 표기(`제3회`)만** 분리 제거하고 정상 증권 성격(`무기명식 이권부 전환사채`)은 **보존** |

원문 diff (`p2g-from-p1d.patch`):
```diff
   assert.equal(draft.issueRound, null);
-  assert.equal(draft.exactIssuanceName, null);
+  // P2-C(EXT-P1-04) 계약 변경: 회차 근거와 발행명칭 근거를 분리한다 — 보류 회차와 같은 회차 표기(`제3회`)만
+  //   발행명칭에서 분리 제거하고 정상 증권 성격(`무기명식 이권부 전환사채`)은 삭제하지 않는다(v8.30 §6.2).
+  assert.equal(draft.exactIssuanceName, "무기명식 이권부 전환사채");
   assert.match(draft.extractedEventId, /:unknown-round:CURRENT:cb$/);
```

## 2. 시험 입력과 판정 경로

- 입력 `cbHtml({ bodyMid: "<P>당사는 2024년 3월 15일 제3회 무기명식 이권부 전환사채를 발행한 바 있으며 해당 사채는 상환 완료되었습니다.</P>", tables: [allocRows(["투자자B"])] })`
- 실제 판독기: `structured.issueRound = "3회"`, `internalDecisions.roundProvenance = "body"` (제목·회차 정본이 아닌 **본문 서술 fallback**).
- 저장: `recordLifecycle = "NEW_RECORD"` → `roundAuthority.mayEstablishIdentity === false` → `withholdNewRecordRoundIdentity` 경로.
  - `issueRound` → `null` (유지, 변경 없음)
  - `extractedEventId` → `...:unknown-round:CURRENT:cb` (유지, 변경 없음)
  - `marker.withheldRoundIdentity = "3회"`, `roundEvidence.confidence = "UNPROVEN"` (유지, 변경 없음)
  - `exactIssuanceName` 기대만 변경.

## 3. 정상 증권명 보존 사유 (계약 근거)

1. **회차 정체성 보류 ≠ 증권 성격 삭제**: `body` 출처 회차는 현재 사건 회차로 확정할 수 없어 `3회` 표기와 `issueRound`를 보류하지만, `무기명식 이권부 전환사채`는 회차와 독립된 **정상 확인된 증권 종류·발행명칭 정보**다. 미입증 회차 하나 때문에 정상 금융정보 전체를 지우는 것은 과잉 삭제다(v8.30 §6.2·v8.31 §7.2 방향 수용).
2. **같은 회차 표기만 경계 일치로 제거**: `stripWithheldRoundFromIssuanceName(name, roundToken)`는 회차 숫자를 정규화(`1회` ↔ `01회`)한 **같은 회차 표기만** 분리 제거한다. `1회` ↔ `제11회`, `2회` ↔ `제12회`, `3회` ↔ `제23회`, `1` ↔ `제10회` 같은 문자열 부분 일치로 다른 회차 표기·정상 이름을 지우지 않는다.
3. **기존 정상 이름·보류 동작 보존**: 회차 표기가 없는 이름, 다른 회차 표기의 이름, 정상 데이터(대상자·문서 정체성·marker 권한)는 그대로 보존한다.

## 4. 검증 기록 구분 (무변경 14/14 표기 금지)

- **기존 시험 13건**: 기대 무변경·통과.
- **의미 계약 변경 1건**: `P1D-01a` (위 대응표).
- 변경된 기대 기준 `d03-p1d-structural-fixes.test.mjs` **14/14 PASS** (P2-G 동결 보고 및 본 작업 재실행 `logs/baseline-d03-p1d-structural-fixes.log`·`logs/postfix-d03-p1d-structural-fixes.log`).
- v8.31 감사 권고대로 "P1-D 기존 원본 `14/14 무변경 통과`"로 표기하지 않는다.
