# READY-09 — 실행 전·실행 중·실행 후 게이트 분리 (`EX-10 5게이트` + `TR-GATE-01~05`)

- 승인 단위: `IAAS-INDEPENDENT-EXECUTION-READINESS-01` (READY-09)
- 목적: 실행 후에만 얻을 수 있는 증거를 실행 전 선행조건으로 요구해 실행 자체를 영구히 막는 **순환 차단**. 기존 Gate 요구 수준은 유지하되 확인 가능한 시점에 맞게 평가한다(Pilot-005 회신 §22.3 권고).
- 상태: **분류 완료(설계). 게이트 상태 값 자체는 변경하지 않는다 — 전 게이트 `UNCONFIRMED` 유지, 실행 권한 없음.**
- 단계 정의: `PRE_EXEC`(실행 전) / `IN_EXEC`(승인된 CONTROLLED RUN 실행 중) / `POST_EXEC`(실행 종료 후 판정).

## 1. 순환 차단 규칙

1. **PRE_EXEC 확정은 PRE_EXEC 관측 항목만으로 판정**한다. 실행 중·실행 후에만 관측 가능한 항목은 PRE_EXEC에서 `UNCONFIRMED`가 아니라 `SCHEDULED_IN_EXEC` 또는 `SCHEDULED_POST_EXEC`로 표기한다(미확인 결함이 아니라 시점 미도래).
2. **게이트 `CONFIRMED`는 3단계 항목이 모두 PASS일 때만** 성립한다. PRE_EXEC 통과는 게이트 완료도, 실행 승인도 아니다.
3. **실행 착수 조건**: PRE_EXEC 항목 전부 PASS + hk의 `IAAS_APPROVAL_RECORD`(APPROVED, execution_id, 유효 창, 후보·명령 핀, 래퍼 해시 핀) 발급. 자동 승격 0.
4. **IN_EXEC PASS는 POST_EXEC 최종 판정 전에는 `IN_EXEC_PASSED_PENDING_POST`**로 표기한다. 최종 판정은 POST_EXEC에서만.
5. 실행 중 중대 이탈(동결 원본 변경·외부 쓰기·래퍼 가드 위반·원장 관측 실패) → 즉시 중단·후보 결과 무효·`BLOCKED`.
6. 실제 청구·OS 전체 쓰기 감사처럼 이 환경에서 관측 불가한 항목은 `null`(미관측)로 유지하며, `0`으로 승격하지 않는다.

## 2. `EX-10` 실행 준비 게이트 5종 (`ELR1-F07-G1~G5`)

| Gate | 요구 조건 | PRE_EXEC (실행 전) | IN_EXEC (실행 중) | POST_EXEC (실행 후) | 현재 상태 |
|---|---|---|---|---|---|
| `ELR1-F07-G1` | 동결 원본 무변경 | ① `readonly_precheck.py` 361+26 전수 SHA-256 대조(기준선 `fddf421e…`, 361/19,449,397B + 26/1,822,768B) ② 실행자 호스트 L3 가능성 실측(불가 시 `UNSUPPORTED_MEASURED`) ③ L1 채택 시 원래 모드 기록+`chmod a-w`(READY-03 §2) ④ 래퍼 L2 쓰기 거부 활성 | 후보 경계마다 해시 샘플, `deliverables_write_events=0`, 래퍼 `frozen_write_violations=0` | `readonly_precheck` 재실행 → aggregate 동일·changed/missing/added 0, L1 모드 원복 후 재해시 동일, L3 채택 시 마운트 `ro` 기록 | `UNCONFIRMED` (설계·스크립트 완비; 실행 전 적용·실측 대기) |
| `ELR1-F07-G2` | 전용 출력 위치 확정 | ① hk가 경로 레이아웃 승인(`/workspace/.tmp/iaas_real_exec_02/`, `/workspace/downloads/iaas-real-exec-02/`, 원장 위치) ② 빈 디렉터리·권한 초기화 ③ Adapter CLI `--out/--sandbox`·Mailbox `--results/--trace`·E2E 래퍼·Runtime stdout 캡처 경로가 전용 경로만 가리킴 확인 ④ 기본 경로 미지정 차단 확인 | 실제 쓰기 경로 전수 기록 → 전용 경로 밖 쓰기 0 | 결과·증거·원장 파일 위치 전수 대조, 임시 루트 정리 후 원장·스냅샷 잔존 확인 | `UNCONFIRMED` (레이아웃 확정, hk 경로 승인 대기) |
| `ELR1-F07-G3` | E2E 109개 ID 전수 확보 | ① hk가 후보 B 래퍼(또는 후보 A) 계약 승인 + 래퍼 해시 핀 ② 래퍼 동결 핀(4파일)·정책 remap 1필드 사본 계약 확인 ③ 합성 픽스처 기계장치 검증 완료(READY-05 §4) | E2E 실행 시 `checks[]` 109행 수집, 감사 분류 `approved_output` 기록 | `collected=109`, `set_equal=true`, `missing/unexpected/duplicates=[]`, `id_list_sha256=046e48f5…`, `all_pass`, `manifest_ok=true`, 동결 폴더 무변경 | `UNCONFIRMED` (계약·초안·합성검증 완료; 제품 실행 실측 대기) |
| `ELR1-F07-G4` | readback 검증 보존 | 래퍼·경로가 readback 코드 경로를 우회하지 않음 정적 확인 완료(READY-06) · `--no-out` 금지 계약 승인 | 각 후보 저장 직후 readback 수행·`artifact_readback`/`final_results_integrity` 생성 | 디스크 문서 재검증: `readback.ok=true`, `recomputed_integrity_ok`, 해시 일치(첫 기록·최종), 결과 파일 sha256 결속 | `UNCONFIRMED` (정적 확인 완료; 실제 실행 대기) |
| `ELR1-F07-G5` | 이전 의존성 고정 | ① hk가 26파일 보호 범위 승인(`legacy-26-dependencies.json`, 26/1,822,768B, aggregate `e9591cc2…`) ② PRE_EXEC 26파일 SHA-256 대조 일치 | 후보 경계마다 26파일 해시 대조(쓰기 0) | POST_EXEC 26파일 재대조 changed/missing/added 0 | `UNCONFIRMED` (핀 목록·실측 완료; 보호 범위 승인 대기) |

## 3. `TR-GATE-01~05` 시점 분리

| Gate | 검증 대상 | PRE_EXEC | IN_EXEC | POST_EXEC | 현재 상태 |
|---|---|---|---|---|---|
| `TR-GATE-01` | 실행 소스·실제 메모리 코드 동일성, 실행자 독립성 | 실행자 신원·독립성 증빙(`executor_kind=INDEPENDENT_VERIFIER`, `independence_basis`), 호스트·권한 경계 확인, 361+26 SHA-256 독립 재산출 | 실행 중 메모리 코드-디스크 소스 동일성 관측(`/proc/<pid>/maps`·`smaps_rollup` 존재 확인됨; 실제 관측) | 실행 후 코드/파일 SHA-256 재대조, 증거 독립성 최종 판정 | `UNCONFIRMED` (실행자 미지정) |
| `TR-GATE-02` | 승인 단일사용·영속성·다중 실행자 원자성 | hk 승인 채널 진본성 확인, 원장 영속 위치(비임시·실행자 소유) 승인, 합성 sqlite 원장 시험 결과 대조 | 실제 승인 레코드 단일사용·원자적 dispatch 소유권·재시작 재사용 차단 시험 | 원장·소비 행·자식 생성 관측 최종 대조 | `UNCONFIRMED` (합성 시험 PASS, 실제 승인·원장 위치 미확인) |
| `TR-GATE-03` | 실제 시간·CPU·메모리·비용 관측 | 관측 기능·자원 한도 집행 설정 확인, 합성 관측으로 계측기 검증, 실행자 호스트 ulimit 실측 | 후보별 wall-clock·CPU·peak RSS·임시 파일/용량 실측, OS 자원 제한 집행 결과 관측 | 실측 분포·한도 준수 최종 판정, 실제 과금 관측 단위 별도 판정(미관측이면 `null` 유지) | `UNCONFIRMED` (실측은 IN_EXEC 필요) |
| `TR-GATE-04` | 실제 Mailbox 저장소 내구성·원자성 | 내구성 시험 설계·저장소 위치(전용 temp remap 경로) 확인, 합성 내구성 시험 범위 확인 | 실제 Mailbox 대상 내구성·재시작 원자성·ENOSPC 조건 계측 | 내구성 관측 증거·제한 사항 최종 판정 | `UNCONFIRMED` (MBL-04~06 잔여, ENOSPC 재확인 제한 유지) |
| `TR-GATE-05` | 실제 송수신자 인증·세션 권한 독립성·hk 승인 진본성 | hk 승인 채널 진본성(서명/채널 증빙), 실제 인증·권한 경계 독립 확인, 개발자/실행자 권한 분리 | 제한된 실제 실행 중 권한 경계 유지 관측 | 세션·권한 독립성 최종 판정 | `UNCONFIRMED` (구조 검증만) |

## 4. 단계별 요약표 (게이트 × 단계)

| 단계 | 해당 항목(요약) | 통과 의미 | 실행 착수 가능? |
|---|---|---|---|
| `PRE_EXEC` | EX-10: G1①②③④, G2①~④, G3①②③, G4(정적·계약), G5①. TR: 01-PRE, 02-PRE, 03-PRE, 04-PRE, 05-PRE | 준비 완료(준비 게이트) | **아니오** — hk 승인 레코드 별도 발급 전까지 BLOCKED |
| `IN_EXEC` (`CONTROLLED_RUN`) | EX-10: G1 해시 샘플·쓰기 0, G2 경로 기록, G3 109행 수집, G4 readback 수행, G5 해시 대조. TR: 01-동일성 관측, 02-단일사용 시험, 03-자원 실측, 04-내구성 계측, 05-권한 경계 관측 | 제한 실행 실측 진행 | hk 승인 필요(TR-GATE-02 PRE의 실제 승인) |
| `POST_EXEC` | 위 각 게이트의 최종 대조·판정(해시 재대조, 109 대조, readback 재검증, 자원 분포 판정, 독립성 최종 판정) | 게이트 `CONFIRMED` 후보 → hk 최종 판정 | — (실행 종료 후) |

## 5. 순환 제거 효과(예시)

- 이전 초안(`ex10`의 `tr_gate_phase_policy`)은 "PRE 통과 ≠ 게이트 완료"를 선언했지만, 각 준비 게이트의 `must_confirm` 문구에는 실행 후 관측("실행 전·중·후 해시")이 섞여 있어 PRE 단계에서 확정 불가로 남았다.
- 본 분리로:
  - `G1`: PRE = 기준선 대조 + 보호 계층 적용 실측 / IN = 샘플 관측 / POST = 최종 무변경 대조.
  - `G3·G4`: PRE = 계약·래퍼 승인 + 정적·합성 검증 / IN·POST = 109 수집·readback 실측.
  - `TR-GATE-03`: PRE = 계측기·한도 설정 검증 / IN = 실측 / POST = 한도 준수 판정(과금은 `null` 유지).
- 어느 게이트도 "실행 후 증거"를 PRE에서 요구하지 않는다. 동시에 PRE 통과만으로 실행이 자동 승인되지 않는다(hk 승인 레코드 필요).
- 게이트 상태값은 현재 전부 `UNCONFIRMED` 그대로이며, 어떤 자동 승격도 없다.
