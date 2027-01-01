# 02 — DRAFT 스크립트 (전부 미실행 · 승인 후에만 실행)

- 작업 ID: `IAAS-FIELD-ENV-BOUNDARY-01`
- 상태: **DRAFT / NOT EXECUTED ON PRODUCTION VM / approval_issued=false / real_execution=BLOCKED**
- 검증: 각 스크립트는 `bash -n`(또는 `python3 -m py_compile`) 문법 검사만 수행했다. 운영 VM 실행 0회.
- 경계: 이 초안은 `opc`의 sudo, DART systemd 유닛, firewalld 존, 기존 `ip filter`/`ip6 filter` 테이블을 변경하지 않는다.

| 파일 | 역할 | 실행 주체 | 기본 동작 |
|---|---|---|---|
| `run-isolated-audit.sh` | 감사 프로세스를 bubblewrap 샌드박스에서 실행 (`tool` 존: 네트워크 완전 차단·루프백만 / `client` 존: 승인 클라이언트, 읽기 전용 auth·승인 입력만) | `opc`(Option A) / `iaas-audit`(Option B) | `--execute` 없으면 dry-run(argv만 출력) |
| `verify-boundary-negatives.sh` | 음성 경계 검사 12종 + DART 무영향 확인, JSON 리포트 생성 | `opc`(A) / `iaas-audit`(B) | 읽기 전용 프로브, 실패 시 비0 종료 |
| `apply-option-b.sh` | Option B 설치(전용 비특권 사용자·디렉터리·root 헬퍼·CLI 읽기 전용 복사·auth 미러·nft 테이블·sudoers 2줄) | `opc`(기존 sudo 사용) | `--execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B` 필요, 기본 dry-run |
| `rollback.sh` | Option A/B 되돌리기. 증거 원장은 기본 보존 | `opc` | `--execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01` 필요, 기본 dry-run |
| `iaas-egress-allow.sh` | root 헬퍼: uid `iaas-audit` 한정 nft 테이블 `inet iaas_egress` 생성·호스트이름 재해석·상태 출력 | root (via sudo) | `init`/`refresh`/`status` |
| `iaas-collector.py` | root 소유 append-only 증거 수집기(기존 `DurableStore` 해시체인 레코드 형식과 바이트 호환) | root(`append`) / `iaas-audit`(`verify`,`head`) | append는 root만, 깨진 체인은 FAIL_CLOSED |
| `verify-hk-decision.sh` | HK 서명 결정 레코드 오프라인 검증(`ssh-keygen -Y verify` + 스키마 + 유효시간 + 인수 증명 + 철회 조회) | 누구나(비밀값 불필요) | 통과 시 exit 0, 실패 시 이유 코드 JSON |
| `sudoers-iaas-audit` | `iaas-audit`에 허용할 명령 2개만 담은 sudoers 조각(설치 시 `visudo -c -f` 검증) | 적용 스크립트가 설치 | `/etc/sudoers.d/90-iaas-collector` |
| `egress-allowlist.conf.template` | root 소유 승인 호스트 목록 템플릿(빈 목록 = uid `iaas-audit` 전면 차단) | 적용 스크립트가 설치 | `/etc/iaas/egress-allowlist.conf` |
| `hk-decision.schema.json` | `iaas.hk_decision.1` 결정 레코드 스키마(4결정 유형·ISSUE/REVOKE·ACCEPTANCE의 `iaas.hk_authority_proof.1` 내장) | 문서 | — |
| `SYNTAX-CHECK.log` | `bash -n` / `py_compile` / JSON 파싱 결과 기록 | 로컬 검증 | — |

## 절대 하지 않는 것 (초안 공통)
- DART 서비스(`dart-monitor`, `dart-collab`, `codex-watch`, runner `oracle-dart2`(`actions.runner.rhk103-dart.oracle-dart2`), 비활성 유닛 `dart-collab-ghsync` 포함) 시작·중지·재시작·유닛 수정
- `opc`의 sudoers 변경, `/etc/sudoers.d/90-cloud-init-users` 수정
- firewalld 존/서비스 변경, 기존 iptables(`ip filter`)·`ip6 filter` 테이블 수정
- 운영 DB·`/home/opc/dart*`·`/home/opc/.codex/auth.json` 원본 쓰기
- 외부 AI 모델 호출, GitHub 쓰기·App 변경
- 증거 원장 자동 삭제(별도 `--purge-evidence` + 전용 토큰 없이는 보존)

## 실행 순서(승인 후 — 아직 실행 금지)
1. HK가 `EXECUTION_APPROVAL` 결정 레코드를 서명 → `verify-hk-decision.sh`로 검증.
2. (TRACK A 별도 승인) `rhk103-iaas-lab`에서 Pickle App 일시중지 확인.
3. `apply-option-b.sh --execute --confirm-token APPLY-IAAS-ENV-BOUNDARY-01-B --allow-auth-mirror`
4. `iaas-verify-boundary-negatives --mode option-b --blocked-probe-ip <미승인 주소> --approved-host <승인 호스트> --report <경로>`
5. 결과 JSON을 증거 원장에 `iaas-collector append`로 기록.
6. 되돌릴 때: `rollback.sh --execute --confirm-token ROLLBACK-IAAS-ENV-BOUNDARY-01`
