# 02-SCRIPTS-R1 — `IAAS-FIELD-ENV-BOUNDARY-01-R1` 수정 스크립트 (전부 오프라인 시험 완료 · 운영 VM 미실행)

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01-R1` (`IAAS-FIELD-ENV-BOUNDARY-01` EB-N01~06 수정 패키지)
- 성격: `OFFLINE_REMEDIATION_AND_REGRESSION` — **실행 승인이 아니다.** `approval_issued=false`, `approval_consumed=false`, `field_pilot_authorized=false`, `real_execution=BLOCKED`
- 기준: Astra `Handover v14.41` (`reply-raw.txt` §§6–11, §16, §17–18) · 베이스라인 `241c8b02`(`iaas-env-boundary-01-plan-20270101/02-SCRIPTS-DRAFT/`)
- 구현 방향: **Option B 단일** (A/B 재비교 없음)
- 검증: 로컬 오프라인 시험 96건 전부 PASS(`logs/results.json`), `bash -n` 6/6, `py_compile` OK, JSON 파싱 OK. 운영 VM 실행 0회.

## 파일 목록

| 파일 | 역할 | 변경(대비 `241c8b02`) |
|---|---|---|
| `verify-boundary-negatives.sh` | 음성 경계 검사 23(build)/25(field-egress)종 + 원자적 집계·리포트 | **EB-N01**: 결과를 stdin 파이프로 넘기지 않고 JSONL 파일 경로로 집계(heredoc 충돌 제거), 예상 ID 매니페스트 강제, 빈 결과/누락/중복/예상 밖 ID/알 수 없는 상태/SKIP/FAIL/PROBE_ERROR/집계 오류를 모두 비-PASS 처리, `FAIL==0`만으로 PASS 불가, build=`OFFLINE_BOUNDARY_TEST_PASS` vs field-egress=`FIELD_EGRESS_VERIFIED` 분리, 프로브 오류와 정책 차단 구분(`DENIED_*`/`REFUSED`/`PROBE_ERROR`), 리포트는 temp+rename 원자적 쓰기(이전 PASS 잔존 불가), `--aggregate-only`/`--verify-report` 모드 |
| `expected-ids.manifest.json` | (신규) 예상 ID 명세 SSOT | build 23종 / field-egress 25종. 카운트·누락 판정은 이 명세에서 산출(EB-M03) |
| `verify-hk-decision.sh` | HK 결정 검증 + 일회성 소비 | **EB-N02**: 결정 유형 엄격 분리(`EXECUTION_APPROVAL`/`ACCEPTANCE`/`RESTORATION`/`POLICY_WAIVER`), `target_commit`·`target_manifest_sha256`·`target_host`·`option`·`allowed_actions`·`forbidden_actions`·`execution_limits`·`single_use` 결합 검증, 철회 원장 조회 **필수화**(원장 부재/손상/서명 불가 = rc13 FAIL_CLOSED, 유효 REVOKE = rc12), 원자적 1회 소비(`O_CREAT\|O_EXCL`+flock, 재소비 rc14), 모든 검사 완료 후에만 단일 성공 JSON 출력 |
| `apply-option-b.sh` | 트랜잭션형 Option B 설치기 | **EB-N02**: `--execute` 시 HK 결정 인자 필수 + 검증 후 소비 필수(소비 실패 rc23 무변경, 선검증 실패 rc20 무변경). **EB-N04**: `/srv/iaas`·`/etc/iaas` 0750 root:iaas-audit, egress 설정 0640 root:iaas-audit, `/srv/iaas/intake` 1730, prestate/consumed 0700 root, 부모 traverse 사전검사. **EB-N05**: 변경 전 prestate 매니페스트 선기록, 기존 사용자/그룹/파일/디렉터리/nft/sudoers 충돌 시 rc21 중단(재사용 0), 디스크 `2 GiB + worst-case` 가드(rc22), 모든 생성 자원 기록, 실패 시 동일 매니페스트로 자동 rollback(rc24). **EB-N03**: 721MB CLI 복사·실제 인증정보 미러는 R1에서 플래그 거부(rc25/26) |
| `rollback.sh` | 매니페스트 기반 복구 | **EB-N05**: `신규 실행 차단(marker+chmod 000) → TERM/KILL → 종료 확인(잔존 시 rc30 ROLLBACK_FAILED, nft/sudoers/helpers 보존 = stop-before-unprotect) → 증거 보존·아카이브·sync → 인증정보 접근 제거 → 실행 권한 제거 → nft 정책 제거 → 이번 적용이 만든 자원만 역순 제거·보존 파일 root:root 재소유 → 사후 상태 검증` 및 `ROLLBACK_VERIFIED/PARTIAL/FAILED`(rc0/31/32) 구분. 증거 원장·승인 소비 원장 기본 보존 |
| `run-isolated-audit.sh` | bwrap 샌드박스 래퍼 | **EB-N03**: 툴 존 `--unshare-all`만(비밀값·CLI·`/etc/iaas` 마운트 없음), 클라이언트 존 엄격 허용목록(형식 오류·미해석·비전역 주소 rc12), 빈 허용목록 rc12 거부(`--negative-probe`만 예외), 실행 전·실행 중 nft 상태 검증(불일치 rc13, 실행 중 소실 시 샌드박스 종료 rc70), DNS 차단, 읽기 전용 auth를 임시 tmpfs에 바인드 후 `--remount-ro`, 종료 후 정리 확인(`cleanup_confirmed`). 롤백 마커 시 rc14. `--without-cli`(첫 경계 시험 CLI 제외) |
| `iaas-egress-allow.sh` | root egress 허용목록 헬퍼 | **EB-N03**: loopback accept 제거(호스트 내부·루프백도 uid 한정 drop), IPv4·IPv6 동등 규칙, `init`은 기존 테이블 있으면 충돌 rc8, `refresh`/`verify`는 기존 테이블의 구조(hook/uid/규칙 순서/추가 규칙·chain·set 없음)와 set 내용이 허용목록 해석 결과와 **정확히 일치**해야 성공(불일치 rc8 FAIL_CLOSED), 비전역/형식오류/미해석 허용목록 rc9/10/11 무변경 실패 |
| `iaas-collector.py` | root 소유 append-only 수집기 | **EB-N06**: 증거 종류 분리(제출=`SUBMITTER_ASSERTED_EVENT`만, `COLLECTOR_OBSERVED_EVENT`는 `observe`가 직접 해시), 승인된 intake 경로만(외부 경로·심링크·비정규파일·world-readable·과대 파일 거부), 봉투 `iaas.event_envelope.1`이 `approval_ref`·`execution_ref`·`target_version`·`raw_result_sha256`·`aggregate_sha256`·`ledger_head_sha256` 결합 검증, 중복/충돌 event_id 거부, 부분 쓰기 ftruncate 롤백, 기록 후 재조회(readback)·헤드 대조, `independent_pass_promoted=false` |
| `hk-decision.schema.json` | `iaas.hk_decision.1` 스키마 v2 | `single_use`, `target{package,option,target_commit,target_manifest_sha256,target_host}`, `decision_scope{option,allowed_actions,forbidden_actions,execution_limits}`, 파생 상태(`revocation_state`/`consumption_state`) 명시 |
| `sudoers-iaas-audit` | sudoers 조각 | `iaas-egress-allow refresh|verify`, `iaas-collector append *` 3명령만(읽기 검증 `verify` 추가) |
| `egress-allowlist.conf.template` | 허용목록 템플릿 | 비어 있으면 전면 차단, 전역 유니캐스트만 허용, 루프백/사설/링크로컬 차단 명시 |

## 새 CLI 요약

```text
verify-hk-decision.sh --decision F --signature F --allowed-signers F \
  --decision-type EXECUTION_APPROVAL --case ID \
  --target-commit HEX40 --target-manifest-sha256 HEX64 --target-host ID \
  --option option-b --action-required apply-option-b \
  --revocations-dir DIR [--now ISO] [--consume-ledger DIR --execution-id EXEC-...]

apply-option-b.sh [--execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B \
  --hk-decision F --hk-signature F --hk-allowed-signers F \
  --hk-revocations-dir DIR --hk-consume-ledger DIR --execution-id EXEC-... \
  --expected-case ID --expected-commit HEX40 --expected-manifest-sha256 HEX64 \
  --expected-host ID] [--hk-now ISO]

verify-boundary-negatives.sh --mode option-b --stage build|field-egress \
  --run-root DIR --input-dir DIR --runner PATH --expected-manifest FILE \
  --report FILE --blocked-probe-ip IP [--approved-host HOST]

rollback.sh --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01 \
  --mode option-b --prestate-manifest FILE [--report FILE] [--grace-seconds N]

run-isolated-audit.sh --zone tool|client ... [--negative-probe] [--without-cli]

iaas-egress-allow.sh init|refresh|verify|status

iaas-collector.py append <case> <envelope.json> | observe <case> <intake-file> | verify <case> | head <case>
```

## 절대 하지 않는 것
- DART 서비스(`dart-monitor`·`dart-collab`·`codex-watch`·runner `oracle-dart2`) 시작·중지·재시작·유닛 수정
- `opc` sudoers 변경, firewalld 존, 기존 `ip filter`/`ip6 filter` 테이블 수정
- 운영 DB·`/home/opc/dart*`·`/home/opc/.codex/auth.json` 원본 접근/쓰기, 실제 인증정보 미러, 721MB CLI 복사(R1에서 플래그 거부)
- 외부 AI 모델 호출, GitHub 쓰기·푸시·App 변경
- 증거 원장·승인 소비 원장 자동 삭제(별도 `--purge-evidence` + 전용 토큰 없이는 보존)
