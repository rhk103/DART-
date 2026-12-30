# D-03 P2-R8-C 부록 — 롤백 가드 운영 전환 원자성 계약 (EXT-R7-14, v8.38 §12.5)

- 작성: 2026-12-30 (Asia/Seoul) · D-03 P2-R8-C
- 대상: `scripts/rollback_guard.mjs` (`r8c-1`) 실행 결과의 `atomicity`·`rollbackAllowed`·`rollbackAllowedScope` 필드
- 근거 원문: 외부 독립 기술감사 의견서 `v8.38` §12.5 (EXT-R7-14) · §12.6 (RB-27)
- **이 문서는 운영 절차 계약서이며, 실제 운영 쓰기 중지·롤백을 지시하지 않는다.**

## 1. 감사 지적과 우리의 확인

v8.38 §12.5 의 지적은 정확하다.

- 가드의 `LOCK TABLE ... IN EXCLUSIVE MODE` 와 advisory lock 은 **가드 트랜잭션이 살아 있는 동안**만 유효하다.
- `COMMIT` 순간 트랜잭션이 끝나면 잠금이 풀리고, 그 뒤 구버전 코드로 전환되기까지의 구간에는 새 코드가 다시 v2 봉투를 기록할 수 있다.
- 따라서 `rollbackAllowed: true` 는 "**그 검사·커밋 시점의 DB 상태가 구버전과 호환됨**" 만 말한다. "지금부터 구버전 전환 완료까지 어떤 신규 비호환 데이터도 생기지 않음" 을 보장하지 않는다.

R7-C 보고서 §4.5 가 이 잔여 위험을 이미 공개했고, R8-C 는 그것을 **결과 구조와 계약 문구로 분리**해 숨기지 않는다.

## 2. R8-C 가 결과에 남기는 두 원자성

`--mode downgrade` / `--mode restore-backup` 결과 JSON 의 `atomicity` 필드:

```json
{
  "database": {
    "atomic": true,
    "singleTransaction": true,
    "lockScope": "transaction-only (released at COMMIT/ROLLBACK)",
    "commitOutcome": "COMMITTED | ROLLED_BACK | COMMIT_OUTCOME_UNKNOWN | COMMITTED_RECHECK_FAILED | NOT_STARTED"
  },
  "operationalCutover": {
    "atomic": false,
    "guaranteed": false,
    "requiresOperatorProcedure": true,
    "note": "가드가 보장하는 것은 검사·커밋 시점의 DB 상태가 구버전과 호환된다는 사실뿐이다. ...",
    "requiredControls": [
      "관리자 정정·복원 쓰기 중지(관리자 트래픽 드레인)",
      "이력 작성자 전체 목록 확인(관리자 정정·자동 정정·백필·복구 작업)",
      "실행 중 기존 프로세스·큐·예약 작업 확인",
      "구버전 기동 전 --mode check rc 0 최종 재확인",
      "전환 중 중복 실행 방지 및 원복 순서 문서화"
    ]
  }
}
```

`rollbackAllowedScope` 는 항상 다음 고정 문구를 싣는다.

```text
CHECK_TIME_ONLY — 검사/커밋 시점의 DB 상태가 구버전과 호환됨만 의미한다(운영 전환 원자성 보장 아님)
```

`check` 모드도 같은 필드를 `commitOutcome: "NOT_STARTED"`, `databaseChanged: false` 로 채워 반환한다(RB-34).

## 3. `commitOutcome` 5값 계약 (EXT-R7-12 연동)

| 값 | 의미 | `databaseChanged` | `rollbackAllowed` | `reconciliationRequired` | rc |
|---|---|---|---|---|---|
| `NOT_STARTED` | 커밋을 시도하지 않았다(차단·검사·백업 실패) | `false` | `false`(차단 시) / `true`(check rc 0) | `false` | 0·2·3·4·1 |
| `ROLLED_BACK` | 서버가 COMMIT 을 거부했거나 예외로 트랜잭션이 원복됐다 | `false` | `false` | `false` | 1 |
| `COMMITTED` | 커밋 성공 + 별도 연결 재확인 성공 | `true` | 재확인 결과에 따름 | `false` | 0 |
| `COMMITTED_RECHECK_FAILED` | 커밋은 성공했으나 별도 연결 재확인이 실패했다 | `true` | `false` | `true` | 5 |
| `COMMIT_OUTCOME_UNKNOWN` | COMMIT 결과를 알 수 없다(연결 단절·응답 유실) | **`null`** | `false` | `true` | 5 |

- `COMMIT_OUTCOME_UNKNOWN` 에서 도구는 절대 `dbChanged: 0` 을 보고하지 않는다(`dbChanged`·`databaseChanged` 모두 `null`).
- 같은 출력의 `reconciliation` 필드가 별도 연결 재대조 결과를 담는다: `apparentState` = `COMMITTED` | `ROLLED_BACK` | `MIXED_OR_UNEXPECTED` | `UNREACHABLE`, `rowStates[]`, `envelopesAfter`, `error`.
- **주의**: `apparentState` 는 참고 정보다. 운영자는 재대조가 `COMMITTED` 인지 `ROLLED_BACK` 인지에 따라 다음 행동(재실행 여부·백업 선택·구버전 기동)을 정해야 하며, 도구는 자동 재실행하지 않는다.

## 4. 운영자가 따라야 하는 순서 (요약)

1. 관리자 정정·복원 쓰기 중지(드레인) 및 자동 정정·백필·복구 작업 정지. **이 단계 없이는 어떤 결과도 "전환 완료까지 안전" 이 아니다.**
2. `--mode check` → rc 0 이면 다운그레이드 불필요, rc 2 면 3번으로.
3. `--mode downgrade --backup <고유경로> --work-id <작번> --environment <운영라벨>` → `commitOutcome: COMMITTED` + `externalRecheck.ok: true` 확인.
   - `COMMIT_OUTCOME_UNKNOWN` (rc 5) 이면 **재실행 금지**. `reconciliation.apparentState` 와 별도 SQL 재조회로 실제 상태를 확정한다.
4. 구버전 코드 배포·전환. 전환 직전에 `--mode check` rc 0 을 다시 확인한다(RB-27·RB-30).
5. 재전진 필요 시 `--mode restore-backup --backup <같은 파일> --environment <같은 라벨>`.

## 5. 이 계약으로도 닫히지 않는 것(정직 공개)

- 이력 작성자 목록·큐·예약 작업의 전수 파악은 **운영 설계 검토** 항목이며 도구가 자동으로 하지 않는다.
- 다중 인스턴스가 동시에 뜨는 배포에서 "전환 직전 신규 봉투 0" 은 마지막 `check` 와 배포 사이의 시간 창에 의존한다.
- 봉투 v2 를 모르는 구버전 바이너리가 이미 실행 중이었다면, 그 프로세스가 남긴 초안은 판정 대상이 아니다(레거시).
