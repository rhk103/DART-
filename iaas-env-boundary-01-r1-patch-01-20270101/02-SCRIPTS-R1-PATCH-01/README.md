# 02-SCRIPTS-R1-PATCH-01 — `IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01` 패치 스크립트 (전부 오프라인 시험 완료 · 운영 VM 미실행)

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01-R1-PATCH-01` (R1 `36340c64` 잔여 차단 `EB-R1-01~04` 단일 통합 패치)
- 성격: `TARGETED_OFFLINE_PATCH_AND_INTEGRATED_REGRESSION` — **실행 승인이 아니다.** `approval_issued=false`, `approval_consumed=false`, `field_pilot_authorized=false`, `real_execution=BLOCKED`
- 기준: Astra `Handover v14.42` (`iaas-interop/inbox/IAAS-FIELD-ENV-BOUNDARY-01-R1/reply-raw.txt` §§6–9, §11–12, §15, §18)
- 방향: **Option B 단일 유지** (`R2` 재설계·`EXEC-READY R1.2` 재개·Option A 재비교 없음)
- 검증: 로컬 오프라인 시험 **128/128 PASS**, `bash -n` OK, `py_compile` OK, JSON 파싱 OK (`logs/`). 운영 VM 실행 0회.

## 이번 패치에서 바뀐 것 (EB-R1-01 ~ EB-R1-04)

| 파일 | EB-R1-01 (실제 신원·권한 계약) | EB-R1-02 (측정 대상·시간·상한 결합) | EB-R1-03 (보존·복구) | EB-R1-04 (음성검사·증거 결합) |
|---|---|---|---|---|
| `verify-hk-decision.sh` | 소비는 **실제 uid 0**만 허용(`id -u` 기준). 소비 원장은 **root 소유 + mode & 0077 == 0**만 허용(소유권 완화 금지). 소비 레코드 v2가 decision_sha256·case·type·action·execution_id·host·commit·측정 manifest sha를 결합 | `execution_limits` 8필드 필수·비null·정수·범위·금지 0값 검증(`max_elapsed_seconds` 1..86400, `min_free_disk_bytes` ≥ 2 GiB, 모델·유료·인증정보·운영DB = 0). `approved_hosts`가 target_host 포함. production 프로필은 `--now`·`IAAS_SSH_KEYGEN` 오버라이드 거부 | – | 소비 레코드에 수집기 대조용 결합 필드 기록 |
| `apply-option-b.sh` | 승인 소비를 `sudo -n`(root)으로 수행하고 **root 전용 원장에서 소비 레코드를 재판독**(decision sha·execution id·host·commit·측정 manifest sha·case 일치)해 필수 조건화. 소비 원장 경로 고정(`/var/lib/iaas-decisions/consumed`), `IAAS_CONSUME_DIR`·다른 `--hk-consume-ledger` 거부 | `ARTIFACT-MANIFEST.sha256`로 **실제 설치 파일 10종을 재해시**(변조·누락·초과 시 rc28, 소비·변경 0; `.git` 있으면 HEAD==expected-commit). `/etc/machine-id`로 **호스트 신원 측정**(`iaas-host-v1-<sha256[:32]>`). production 프로필은 `--hk-now`·`--verifier`·`--scripts-dir`·비어있지 않은 `IAAS_ROOT_PREFIX` 거부. 상한 집행: 경과시간·증거 출력량·임시 저장·최소 여유 디스크(한도 초과 시 롤백 rc24/거부 rc27) | 최종 적용 보고서 저장 실패를 무시하지 않고 롤백(rc24). DART 무영향은 명시 게이트(유닛 4/4 + sshd 22 + postgres 5432)로 실패 시 rc28, 상태 토큰 분리(`APPLY_STATE` / `APPLY_EVIDENCE_COMPLETE` / `DART_UNAFFECTED_VERIFIED` / `BOUNDARY_ACCEPTED=false`) | – |
| `rollback.sh` | 매니페스트는 **`sudo -n python3`(real root)로만** 판독 — opc 사전 `-r` 조건 삭제 | 매니페스트 `target_host` == 측정 호스트, 생성 자원이 **고정 허용 범위** 밖이면 rc5 | 아카이브 **검증 후에만** 원본 삭제: 복사 후 파일별 sha256 매니페스트 대조 → 파일/디렉터리 fsync → `sync` 성공 → `chown root:root` → `chmod go-rwx`. 복사·부분복사·체크섬 불일치·sync·chown·chmod·디스크 가드 실패 시 **원본 보존 + 보호 유지 중단(rc33)**. 생성 디렉터리는 `rmdir`만(예상 밖 내용은 보존·중단, rc32). 자원 신원(owner/group/mode) 변경 시 삭제 금지(rc32). **`--purge-evidence` 전면 거부(rc2)**. 블록 마커 작성 실패도 무시하지 않음 | – |
| `iaas-collector.py` | 실효 uid=`id -u`, 소유/모드는 `stat`(다른 스크립트와 동일 신원 소스). `sudo -n iaas-collector append …`가 테스트 전용 env 없이 root 검사 통과. 증거·소비 원장 경로는 `IAAS_ROOT_PREFIX` 기준(운영은 기본 경로와 동일) | – | `os.write` 예외(ENOSPC/EIO)·부분쓰기 후 ENOSPC·fsync 실패·디렉터리 sync 실패·복구(ftruncate) 실패 처리. 회복 불가 시 `EVIDENCE_STATE_UNCERTAIN`, 부분 행이 남아 자동 재시도가 **fail-closed**(중복 append 없음) | `approval_ref`·`execution_ref`·`target_version`·`issued_at`을 **권위 소비 원장 레코드와 대조**(decision sha, execution id, case, type, action, host, commit, 측정 manifest sha). 거버넌스 이벤트(`NEGATIVE_CHECKS_RESULT`)의 `aggregate`를 `raw_result`에서 **의미 재계산 대조**. `verify`/`head`도 저장된 제출 이벤트의 결합을 재검증(원장 변조 시 탐지) |
| `verify-boundary-negatives.sh` | – | – | – | 시간초과·경로없음·DNS 실패를 단독 PASS로 인정하지 않음: PASS는 ① 실행 전·후 정책 관측(`iaas-egress-allow verify` = `verified=yes` + `drop_packets`) ② 커널 drop 카운터 증가(≥1)가 모두 확인될 때만. 불명확은 **INCOMPLETE**(집계기 신규 상태, PASS 아님). DNS는 샌드박스에 `/etc/resolv.conf` 부재 확인과 함께만 PASS. 합성 인증정보를 공용 입력에서 분리(`verify-credential-*`, `--auth-file` 전용, 종료 시 삭제), 신규 검사 `tool_synthetic_auth_not_visible` |
| `run-isolated-audit.sh` | – | – | – | `--auth-file`이 `--input-dir` 내부면 rc8 `E_AUTH_SEPARATION` 거부 |
| `iaas-egress-allow.sh` | – | – | – | drop 규칙에 `counter` 문장 추가(`meta skuid <uid> counter drop`), `verify` 출력에 `drop_packets=N`, 카운터 없는 테이블은 구조 불일치 rc8 |
| `expected-ids.manifest.json` | – | – | – | build 24 / field-egress 26 (신규 `tool_synthetic_auth_not_visible`) |
| `ARTIFACT-MANIFEST.sha256` | – | 설치 파일 10종 측정 기준 SSOT(이 파일의 sha256이 서명 대상 `target_manifest_sha256`) | – | – |
| `hk-decision.schema.json` | – | execution_limits 완전 스키마(`additionalProperties:false`), approved_hosts 필수, target_host 패턴 | – | – |
| `sudoers-iaas-audit` | 변경 없음: `iaas-audit ALL=(root) NOPASSWD: iaas-egress-allow refresh|verify, iaas-collector append *` — 승인 카드도 `sudo -n` 경로로 통일 | – | – | – |

## 실행 프로필 (EB-R1-02 §7.2)

```text
IAAS_EXECUTION_PROFILE=production  (기본값)
  - --hk-now / --verifier / --scripts-dir / 비어 있지 않은 IAAS_ROOT_PREFIX 거부
  - IAAS_SSH_KEYGEN 오버라이드 거부(/usr/bin/ssh-keygen 고정)
  - 서명 유효기간은 신뢰된 시스템 시각으로만 검사
IAAS_EXECUTION_PROFILE=offline-test
  - 오프라인 회귀 하네스 전용: 고정 시각·테스트 ssh-keygen·합성 루트·테스트 원장 허용
```

## 새 CLI 요약

```text
apply-option-b.sh --execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B \
  --hk-decision F --hk-signature F --hk-allowed-signers F \
  --hk-revocations-dir DIR --hk-consume-ledger /var/lib/iaas-decisions/consumed \
  --execution-id EXEC-... --expected-case ID --expected-commit HEX40 \
  --expected-manifest-sha256 <sha256 of ARTIFACT-MANIFEST.sha256> \
  --expected-host <measured host id>
  (production에서 --hk-now/--verifier/--scripts-dir 금지)

verify-hk-decision.sh ... [--consume-ledger DIR --execution-id EXEC-...]
  (소비는 실제 uid 0만: installer가 sudo -n으로 호출)

sudo -n /usr/local/sbin/iaas-collector append <case> <envelope.json>   (iaas-audit, sudoers 3명령)
/usr/local/sbin/iaas-collector verify <case>                           (읽기, iaas-audit 직접)

/usr/local/sbin/iaas-verify-boundary-negatives --mode option-b --stage build \
  --blocked-probe-ip <미승인 주소> --report <리포트 경로>

rollback.sh --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01 \
  --mode option-b --prestate-manifest F [--report FILE]
  (--purge-evidence 거부)
```

## 절대 하지 않는 것
- DART 서비스(`dart-monitor`·`dart-collab`·`codex-watch`·runner `oracle-dart2`) 시작·중지·재시작·유닛 수정
- `opc` sudoers 변경, firewalld 존, 기존 `ip filter`/`ip6 filter` 테이블 수정
- 운영 DB·`/home/opc/dart*`·`/home/opc/.codex/auth.json` 원본 접근/쓰기, 실제 인증정보 미러, 721MB CLI 복사(플래그 거부)
- 증거 영구 삭제(이 패키지 범위에서 제외), 소비 원장 소유권·권한 완화
- 외부 AI 모델 호출, GitHub 쓰기·푸시·App 변경
