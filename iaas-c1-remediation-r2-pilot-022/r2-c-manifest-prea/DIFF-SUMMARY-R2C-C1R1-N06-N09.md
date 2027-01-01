# DIFF-SUMMARY — R2-C 변경 차이표 (R1 → R2-C · `C1R1-N06` · `C1R1-N09`)

| 구분 | 내용 |
|---|---|
| 비교 대상 | R1 패키지(`/workspace/downloads/iaas-c1-remediation-design-r1-20261231/`) → R2-C 패키지(`/workspace/downloads/iaas-c1-r2-c-manifest-prea-20261231/`) |
| 범위 | **R2-C만**: `C1R1-N06`, `C1R1-N09`. R2-A(N01·N03·N07)·R2-B(N02·N04·N05·N08) 변경은 이 표에 없다 |
| 성격 | R2-C 설계·검증 초안 차이표 — 승인 기록 아님. R1 원본 무변경 |

## 1. 지적별 변경점 (R1 → R2-C)

| 지적 | R1 상태(Pilot-021 Round 2 판정) | R2-C 변경 |
|---|---|---|
| **C1R1-N06** (High) | manifest 445개 `destination_absolute_path`가 `/downloads/...`로 생성돼 실행 계약 `/workspace/downloads/...`와 불일치. 126 최소안이 RV-15 445 검증과 충돌. `bridge_phase_evidence.py` 정확 문자열 0. 동적 폐쇄성·제품 미실행 경계 미명시 | ① 445 목적지 절대경로 **445/445 정정**(`/workspace/...`) + 경로 계약 전수 검증(1:1·중복 0·심볼릭 0·alias 0·argv 14참조 커버·expected-id 2·결과 루트 분리·음성 12/12) ② 신규 C1 의존성 **14종** 목록(별도 manifest) ③ 동결 모듈 **6종** 폐쇄·반입 계획(실측 292,677 B, import 스모크 6/6) ④ **126 최소안 동등성 주장 철회·보류**(126엔 361 90/361·26 9/26·112 90/112·30 0/30) ⑤ **361+26·112+30 검증 가능성 확인표**(445 가능 / 126 불가) ⑥ 예산 재계산(**465 / 24,739,206 B 상한** ≤ 500 / 30,000,000) ⑦ **정적 폐쇄성 확인 범위** 명시(확정 12·불가 6·DG-4 이월) |
| **C1R1-N09** (High) | R1 설계·DG-5는 직접 호출 금지이나 **PRE-A JSON #01 `measurement_method`가 승인 결과 슬롯으로의 legacy 직접 호출을 그대로 기술**(JSON·MD) | ① #01 `check`·`measurement_method`·`expected_value_or_meaning`·`stop_if_unmet`·`rollback_or_recovery`·`c1_remediation_note`를 **`c1_precheck_runner.py` 경유 경계**로 교체(JSON·MD) ② 단계별 호출 경계 8단계 ③ **의미 불변조건 4종** ④ **승인 결과 슬롯 직접 legacy 호출 0건 기계 검사**(0건·R1 양성 대조 9검출) ⑤ **28개 체크리스트 의미상 정합성 검사 35/35** ⑥ #06 경로 레이아웃 승인 범위에 precheck 일회성 scratch 추가 |

## 2. 파일별 변경 요약

| R1 파일 (sha256 앞 12) | R2-C 대응 | 주요 변경 |
|---|---|---|
| `inputs/execution-input-manifest.json` (`69a08f22a528…`) | `execution-input-manifest.json` (`194cb339aaea…`) | record_type/schema R2C. `entries[*].destination_absolute_path` 445건만 정정(`/workspace/...`)·나머지 필드 동일. `supersedes`·`path_contract`·`transport_plan_r2c`(기본 ALL_445, 126 보류)·`correction_summary` 추가 |
| `01-PRE-A-28-CHECKLIST-R1.json` (`254325dace1d…`) | `01-PRE-A-28-CHECKLIST-R2.json` (`e22b0358ec99…`) | record_type/schema R2. **#01**(`ELR1-F07-G1-PR-01`) runner 경유 경계·불변조건·8단계 경계 추가. **#06**(`ELR1-F07-G2-PR-01`) precheck scratch·정정 manifest 참조 추가. 나머지 26항목 값 동일. `r2c_remediation_meta`·`semantic_invariants`·`precheck_safe_call_path_contract`·`r2c_verification_scope` 추가. 상태 4/24/0·담당 17/7/4·HK 참조 23·HK-D7 0 유지 |
| `01-PRE-A-28-CHECKLIST-R1.md` (`5ed15856d9a6…`) | `01-PRE-A-28-CHECKLIST-R2.md` (`fdd66efa532e…`) | JSON R2에서 재생성. #01·#06 상세·단계별 호출 경계·불변조건 반영 |
| (없음 — R1 설계 §3.1·§4.3·§5.4 서술) | `c1-new-dependency-manifest.json` | 신규 C1 14종 의존성 목록·동결 6종 반입 계획·AST import 그래프·Closure·파일 의존 2종 |
| (없음 — R1 §3.1·폐쇄성 분석 서술) | `126-minimal-deferred-spec.json` | 126 최소안 철회·보류 명세 |
| (없음 — R1 체크리스트 §5.2 서술) | `verifiability-361-26-112-30.json` | 361+26·112+30 검증 가능성 확인표·aggregate 4종 재산출 |
| (없음) | `evidence/budget-recalculation-r2c.json` | 예산 재계산(465 / 24,739,206 B 상한) |
| (없음) | `static-closure-scope-r2c.json` | 정적 폐쇄성 확인 범위 |
| (없음) | `evidence/manifest-r2c-validation-result.json` | 경로 계약 전수 검증 결과 |
| (없음) | `evidence/frozen-module-static-import-result.json` | 동결 6종 격리 import 스모크 |
| (없음) | `evidence/pre-a-direct-legacy-call-check-result.json` | legacy 직접 호출 0건 검사 결과 |
| (없음) | `pre-a-semantic-consistency-results.json` | 28항목 의미상 정합성 35/35 |

## 3. 변경하지 않은 것

- R1 원본 디렉터리 전체(무변경) · Pilot-021 게시 원문 · 905 보존 기준선.
- 28개 PRE-A ID·순서·상태 집계(4/24/0)·담당(17/7/4)·HK 결정 참조 분포(23, HK-D7 0)·`all_blocks_dispatch=true` · PRE-B 2개 제외 · #25·#26 Mailbox 복원(R1) 유지.
- R2-A/R2-B 소관 항목(C1R1-N01·N02·N03·N04·N05·N07·N08)은 수정하지 않음.
- 모든 미승인 경계(`approval_issued=false`, `PRE_A=NOT_RUN`, `REAL_663=NOT_RUN`, `EXECUTION=BLOCKED`, `D-03` 분리).

## 4. R2-C 산출물 체크섬

R2-C 패키지 전체 파일 목록·SHA-256은 `SHA256SUMS.txt`(자기 제외) 참조. 패키지 디렉터리에서 `sha256sum -c SHA256SUMS.txt` 전수 `OK`.
