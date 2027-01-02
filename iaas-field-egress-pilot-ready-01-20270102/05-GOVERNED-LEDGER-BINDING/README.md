# 05-GOVERNED-LEDGER-BINDING — 실제 결과 → 지배 이벤트 원장 결속 (`G-FIELD-03`)

> **오프라인 검증 완료 / 실제 VM 실행 없음.** 이 도구는 다음 단계(FIELD-EGRESS 실행 후)에서 실제 26검사(또는 build 24검사) 보고서를 지배 이벤트 `NEGATIVE_CHECKS_RESULT`로 원장에 기록하기 위한 **연결 스크립트**다. 이 패키지에서는 fake 훅·합성 소비 기록·합성 apply report로만 시험했다(실제 VM·실제 원장 변경 0).

## 파일

| 파일 | 내용 |
|---|---|
| `iaas-governed-bind.py` | 결속 스크립트(단독 실행, 표준 라이브러리만) |
| `README.md` | 이 문서 |

## v14.47 §G-FIELD-03 흐름과의 대응

```text
실제 검사 원본 (verify-boundary-negatives.sh --stage build|field-egress 산출 negative_checks.3)
    │  --report
    ▼
독립 판정 재계산 (신뢰 기대 ID 집합: 설치된 expected-ids.manifest.json, 스테이지별 24/26)
    │  불일치(누락·중복·미기대·FAIL을 PASS 주장 등) → rc5, append 안 함
    ▼
실제 소비 레코드·호스트·실행 ID 결합
    │  <consume>/<decision_id>.consumed.json (decision_sha·execution_id·target_host·target_commit·manifest_sha)
    │  + <evidence>/prestate/apply-report-<execution_id>.json (소비파일 sha·APPLIED·boundary_accepted=false)
    │  + 실측 호스트 sha256(/etc/machine-id)[:32]
    │  불일치 → rc4, append 안 함
    ▼
ledger head 확인 (collector head; 원장 없음 = GENESIS 0^64)
    ▼
iaas.event_envelope.1 생성 (event=NEGATIVE_CHECKS_RESULT, evidence_kind=SUBMITTER_ASSERTED_EVENT)
    │  접수 디렉터리 안에 0600으로 배치
    ▼
sudo -n /usr/local/sbin/iaas-collector append  →  verify  →  head
    │  append rc≠0 → rc6 (수집기 reason_codes 그대로 출력)
    │  verify/head 불일치 → rc7
    ▼
독립 보관 가능한 증거 추출 (원장에 실제 기록된 레코드 1줄 readback == 제출 봉투 canonical sha256)
```

## 사용법(다음 실행 단계 — 승인 후)

```text
sudo -n python3 iaas-governed-bind.py \
  --report /path/to/negative-checks-report-field-egress.json \
  --decision-id HK-DEC-... \
  --package iaas-env-boundary-01-os-val-r6r9-20270102 \
  [--case-id IAAS-FIELD-ENV-BOUNDARY-01] \
  [--evidence-dir /var/lib/iaas-evidence] [--intake-dir /srv/iaas/intake] \
  [--consume-ledger /var/lib/iaas-decisions/consumed] \
  [--expected-manifest /usr/local/lib/iaas/expected-ids.manifest.json] \
  [--collector-cmd "sudo -n /usr/local/sbin/iaas-collector"] \
  [--issued-at 2027-...Z] [--event-id EVT-GOV-...] [--run-id ...] \
  [--result-out bind-result.json] [--extract-out evidence-extract.json] \
  [--no-append]          # 봉투만 생성(원장 쓰기 없음), head는 읽는다
```

- 소비 원장·prestate apply report는 root 전용이므로 `sudo -n python3 …`로 실행한다(도구는 스스로 판단하지 않고, 읽기 실패 시 `ACCESS_DENIED` rc4로 fail-closed).
- 수집기 검증(collector `validate_envelope`: `validate_approval_binding` + `semantic_event_reasons`)을 통과해야만 append 된다. 이 도구는 **같은 규칙을 사전에 한 번 더** 계산해 거부 사유를 미리 보여줄 뿐, 수집기의 독립 재계산을 대체하지 않는다.
- 결과 JSON에는 `independent_pass_promoted=false`, `governed_result_classification`(`PASS_CLAIM_INDEPENDENTLY_VERIFIED` / `FAIL_EVIDENCE_PRESERVED` / `INCOMPLETE_EVIDENCE_PRESERVED`), `envelope_sha256`, `append`, `verify`, `head`, `evidence_extract`(원장 레코드·head·count)가 담긴다. `independent_pass_promoted`는 수집기가 항상 `false`로 유지한다.

## 종료 코드

```text
0  결속 완료(append→verify→head 확인, 또는 --no-append 봉투 생성)
2  인자 오류
3  입력 파일 오류(보고서/매니페스트/소비 기록/apply report 없음·손상)
4  결속 불일치(호스트·실행·결정·manifest sha·소비파일 sha·APPLIED 아님·boundary_accepted)
5  독립 판정 불일치(검사 누락·중복·미기대 ID를 PASS로 주장, counts/overall/verdict/expected_ids 불일치)
6  collector append 실패
7  collector verify/head 실패 또는 원장 readback 불일치
```

## 오프라인 검증 (`tests/cases/test_n16_governed_ledger_binding.py` — 5건 PASS)

| 시험 | 확인 내용 |
|---|---|
| `governed_pass_result_appends_verifies_and_extracts` | field-egress 26검사 PASS 보고서 → 독립 재계산 PASS → append seq1 → verify ok → head 일치 → 추출 레코드 == 제출 봉투, 원장 체인이 canonical sha256과 일치 |
| `consistent_fail_result_is_preserved_not_promoted` | 일관된 FAIL(22P/2F 형상) 보고서는 `FAIL_EVIDENCE_PRESERVED`로 보존, PASS 승격 없음(`independent_pass_promoted=false`) |
| `forged_pass_and_missing_check_rejected_before_append` | 검사 1건 누락 PASS 주장, FAIL 위에 덮은 위조 PASS 모두 rc5 `PASS_CLAIM_REJECTED`로 거부, 원장·intake 무변경 |
| `foreign_host_or_other_execution_reference_rejected` | 다른 호스트 소비 레코드(rc4 `EVIDENCE_CONSUME_HOST_MISMATCH`), 다른 결정의 apply report(rc4 `EVIDENCE_APPLY_REPORT_MISMATCH:decision_id`) 거부 |
| `two_governed_events_chain_on_the_ledger_head` | build FAIL(seq1) → field-egress PASS(seq2)가 이전 head 위에 체인, `--no-append`는 현재 head만 읽음 |

## 한계·주의

- 이 패키지의 시험은 **합성 소비 기록·합성 apply report·fake 머신 ID**로 실행한 오프라인 검증이다. 실제 VM의 실제 소비 원장·실제 적용 보고서·실제 원장 head와의 결속은 FIELD-EGRESS 실행 단계에서 이 도구로 처음 수행한다.
- 보고서의 `raw_result`는 있는 그대로 봉투에 들어가며, 수집기가 trusted 기대 ID 집합과 독립 재계산한다. 도구가 보고서의 `checks[].detail` 등을 재작성하지 않는다.
- 원장은 여전히 `SUBMITTER_ASSERTED_EVENT`·`external_anchor=NOT_CONFIGURED`이며 독립 감사 최종 승인 근거가 아니다(IN-4 자동 충족 없음).
