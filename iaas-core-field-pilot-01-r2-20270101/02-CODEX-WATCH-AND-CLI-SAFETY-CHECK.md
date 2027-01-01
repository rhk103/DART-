# 02 — `codex-watch.service`·`codex-cli` 분석 전송·격리 읽기 전용 점검 (`IAAS-CORE-FIELD-PILOT-01-R2-20270101`)

- **일시**: 2027-01-01 17:48 KST · **범위**: `IAAS` 전용 · `d03_mixed: false`
- **점검 방식**: Oracle Cloud VM `dart2`에 기존 SSH 설정으로 **읽기 전용** 접속(`systemctl show/cat`, 파일 읽기, `sha256sum`)만 수행. **서비스 정지·재시작·수정 0회 · `codex exec` 신규 실행 0회 · VM 파일 쓰기 0회.**
- **기계 판독용 원문**: `02-CODEX-WATCH-AND-CLI-SAFETY-CHECK.json`
- **연계**: Astra Handover v14.34 §7 `FIELD-PREP-N01`(4개 질문) · `FIELD-PREP-N02`(사용량 계측) · 2026-12-30 OpenAI Codex 데스크톱 앱 Git 변경분 분석 전송 버그 대응(codex-cli 분석 전송·비Git 격리 확인)

---

## 1. `codex-watch.service` 실측 (읽기 전용)

| 항목 | 실측 값 |
|---|---|
| Unit 경로 / SHA-256 | `/etc/systemd/system/codex-watch.service` · `1aec86fe506519a3b43c7b916fa6108a27f1388504f45d0c4515c646b7908afc` (375 B) |
| 상태 | `loaded` · `active (running)` · `enabled` · `MainPID 3644645` · 2026-12-18 16:09:14 UTC부터 가동 |
| 실행 주체 | `User=opc` · `WorkingDirectory=/home/opc/codex-collab` · `ExecStart=/usr/bin/python3 /home/opc/codex-collab/watch.py` |
| 재시작 정책 | `Restart=always`, `RestartSec=5` |
| 별도 트리거 | systemd timer 0 · crontab(codex/watch) 0 · 실행 중 `watch.py` 프로세스 1개(단일 `flock`) |
| 스크립트 | `watch.py` 22,023 B / 411줄 · SHA-256 `ae608321a7126c5d4b507cf684590a1884c7d8ae85b946bd53f5428d883b7eab` (2026-12-18 16:09:02 UTC) |
| 감시 디렉터리 | `/home/opc/dart-collab/to-codex/`, `/home/opc/dart-collab/from-muse/` — **최상위 일반 파일만**(하위 디렉터리·숨김 파일·`status.json`·`*.tgz`·`LIMIT_ALERT.md` 제외) |
| 상태 파일 | `seen.json` 1,092항목 · SHA-256 `f683f7ba1dc9cc39f89300a842fe1eb542ff83dfdd5723e2c860e40858aefcb6` (최대 mtime 2026-12-26 14:42:12 UTC) |
| 마지막 활동 | `watch.log` 2026-12-26 14:43:13 UTC `seq=362 rc=0` · 누적 `detected` 435회 · **2026-12-26 이후 로그 0줄** |
| 로그 핀 | `watch.log` SHA-256 `190837664269e726b4767e4b0660efd404a8c69635cef7347f9e799f9433dcec` (190,848 B) |

- `watch.py`가 `codex exec`로 실행할 때의 인자: `--skip-git-repo-check --sandbox workspace-write --config approval_policy="never" -C /home/opc/dart-collab --add-dir /home/opc/codex-collab --add-dir /home/opc/.codex/skills --add-dir /home/opc/dart -c model_reasoning_effort="high" -c sandbox_workspace_write.network_access=true --json -o <last>` (타임아웃 900초, 실패 시 270초 백오프).
- `from-muse/status.json`은 2027-01-01 08:47:48 UTC에도 갱신됐으나 `scan()` 제외 대상이라 `watch.log`에 웨이크업 0건(실측 일치).

### Astra `FIELD-PREP-N01` 4개 질문에 대한 답

| # | 질문 | 답 | 실측 근거 |
|---|---|---|---|
| ① | 파일럿 요청/결과를 자동 소비하는지 | **아니오** | 감시 경로는 `/home/opc/dart-collab/{to-codex,from-muse}` 두 곳뿐. 기존 블라인드 감사 디렉터리 `/tmp/codex-blind-audit-20270101`도, 계획된 파일럿 입력·결과 위치도 그 아래가 아님. 단, 두 감시 디렉터리에 파일을 쓰면 소비되므로 **파일럿은 해당 두 디렉터리에 쓰기 금지** |
| ② | 동일 사건 중복 실행 가능성 | **있음(설계상)** | 상태 키가 경로+(mtime,size). 파일이 바뀔 때마다 새 실행, `rc≠0`이면 `seen.json` 미갱신 → 270초 백오프로 같은 사건 재시도. `event_id`/멱등 키 없음. 단일 `flock`으로 동시 2인스턴스는 차단. 2026-12-26 14:43:13 UTC 이후 대기 중 변경 0 |
| ③ | 감사 대상/결과 위치 변경 가능성 | **감시기 자체는 없음 / 감시기가 띄운 codex는 4개 루트에 write 가능** | 감시기는 감사 디렉터리를 수정하지 않음. 다만 감시기 `codex exec`는 `--sandbox workspace-write`에 `--add-dir`로 `/home/opc/dart-collab`, `/home/opc/codex-collab`, `/home/opc/.codex/skills`, `/home/opc/dart` 4곳을 열고 `network_access=true`를 켬 → 그 4개 루트(특히 `/home/opc/dart`)는 쓰기 가능. `/tmp/codex-blind-audit-20270101`나 별도 파일럿 보관소는 그 권한 밖이라 쓰기 불가 |
| ④ | 사용량 계측이 다른 작업과 혼합되는지 | **예(계정 단위)** | 같은 `opc` 사용자·같은 `~/.codex/auth.json`(ChatGPT Business)을 공유. `watch.log`에 실행별 토큰 카운터는 남지만 **별도 계정·별도 할당량 없음**. 감시 디렉터리에 변경이 없으면 모델 호출 0. 변경이 생기면 `high` 추론의 codex 호출이 파일럿과 같은 Business 사용량을 소비 |

### 파일럿에 적용할 제약 (카드 `04`에 반영)

- 파일럿 기간 `/home/opc/dart-collab/to-codex/`·`from-muse/`에 파일 생성·수정·삭제 0건.
- `codex-watch.service`는 정지·재시작·수정하지 않음.
- 파일럿 전후 `watch.log`·`seen.json` SHA-256을 기록하고 **전후 `watch.log` 신규 줄 0**을 확인.
- 사용량 회계(P11)에 `watch.log` 델타를 포함해 Business 계정 공유 사용량임을 명시.
- 파일럿 codex에는 `--add-dir` 0, `workspace-write` 금지, `network_access` 미부여.

---

## 2. `codex-cli` 버전·분석 전송·격리 점검

### 2.1 버전·설정 (비밀값 미출력)

| 항목 | 실측 |
|---|---|
| 버전 | `codex-cli 0.178.0` · npm `@openai/codex@0.178.0` · 바이너리 `/home/opc/.npm-global/bin/codex` |
| `~/.codex/config.toml` | **존재하지 않음** (`exists=False`) |
| `/etc/codex` | **존재하지 않음** |
| `~/.codex/config*` 파일 | 0개 |
| 환경변수 이름 중 `codex/openai/otel/telemetry/analytics` | 0개 |
| analytics / telemetry / otel 키 | **발견 0건** (설정 파일 자체가 없음) |
| `model_reasoning_effort` 영구 저장 | 없음(미저장) — 기존 실행은 `-c model_reasoning_effort="medium"`으로 **회차별 인자만** 전달 |
| 결론 | 로컬에 분석·텔레메트리·OTel을 켜거나 끄는 영구 설정이 없음. 새 파일럿에서도 해당 키·환경변수를 추가하지 않고, 실행 환경을 최소 allowlist로 세척해 확인한다 |

### 2.2 기존 `codex-blind-audit-20270101` 격리 재확인

| 항목 | 실측 |
|---|---|
| 디렉터리 | `/tmp/codex-blind-audit-20270101` · `chmod 700`(`opc:opc`) · 721 MB |
| Git 저장소 여부 | **비-Git** — `git rev-parse --is-inside-work-tree` → `fatal: not a git repository` |
| 소스 스냅샷 | `dart-src-2d06f523/` (mode 555, `.git` 없는 아카이브 추출) · 아카이브 SHA-256 `d7771e2ce8cd4f6ee19ff6393331351ea70f045e58ab1ed158a02fc0d51c2772` |
| DB 스냅샷 | `dart-ro-20270101.sqlite` (mode 400, 712 MB) |
| 실행 스크립트 | `run_audit.sh` SHA-256 `4734bb4e94add4cd356b8bbdf92bca7f60786f0e14ad3e3115d5566e8e9c2cb6` |
| 프롬프트 핀 | `prompt.md` SHA-256 `b851776b448ef56e6ed1d7f5d9c096a586d65e12eb1970ba3e3ecb0f6704bbaf` (내용 미수록) |
| 실행 인자 | `codex exec --skip-git-repo-check --sandbox read-only -C <audit dir> -m gpt-6.3-astra -c model_reasoning_effort="medium" -c approval_policy="never" --json -o <report>` + stdin 프롬프트 |
| `--add-dir` / `network_access` | **0건 / 미부여** (`run_audit.sh` 내 해당 인자 0) |
| 실행 결과 | `rc=0` · 2027-01-01 06:02:01Z → 06:22:16Z (**1,215초**) · jsonl 210줄 · 보고서 SHA-256 `467ee09f…`(기존 기록 일치) |
| 민감 파일 재확인 | 실제 `.env` **0건** · `*.pem`/`*.key`/`id_*`/`auth.json`/`*.p12`/`.netrc` **0건** · 현존 2파일은 `.npmrc`(56 B)와 `deploy/.env.example`(675 B)이며 **파일명만 확인, 내용 미출력** — 비밀값 패턴 8종 전부 `false` |
| 산출물 | `codex_blind_report.md` SHA-256 `467ee09f62122dbc7ee5c154a79c9949b9224a61f37657462c23b6fb78305e30` · `codex_run.jsonl` SHA-256 `f1edbf8a046a5077f390f279f97e3bdc773f8eb41a12e5c66af43680ac144f3c` |

### 2.3 2026-12-30 데스크톱 앱 Git 변경분 분석 전송 버그 대응 — 신규 파일럿 격리·분석 전송 통제 항목

1. **스냅샷은 항상 비-Git 아카이브 추출**: `.git` 미포함, 실행 전 `git rev-parse` 실패 확인, `--skip-git-repo-check` 명시. 스냅샷 안의 `.gitignore`는 정적 데이터로만 존재.
2. **분석·텔레메트리·OTel 영구 설정 없음 확인**: 실행 전 `~/.codex/config.toml` 부재(또는 analytics/telemetry/otel 키 0)와 관련 환경변수 0을 기록. 파일럿이 해당 키를 새로 추가하지 않음.
3. **`-c` 오버라이드 화이트리스트**: `model_reasoning_effort`·`approval_policy`만(모델은 `-m`). 그 외 설정 오버라이드 0.
4. **실행 환경 세척**: `env -i` 또는 최소 allowlist(`HOME`, `PATH`, `TERM=dumb`, `NO_COLOR=1`)로 실행하고 OTEL/analytics 계열 변수 부재 확인.
5. **읽기 전용 샌드박스**: `--sandbox read-only`, `--add-dir` 0, `network_access` 미부여, 홈 협업 디렉터리·`/home/opc/dart` 접근 불가.
6. **사전 비밀값 스캔**: 스냅샷 내 실제 `.env`·키 파일 0건(또는 비밀값 패턴 0) 확인, 파일명만 기록·내용 비출력.
7. **전후 무결성**: 스냅샷·결과 슬롯 전후 SHA-256 manifest 대조, 허용된 결과 슬롯 밖 쓰기 0 확인, 결과·로그 비밀값 재스캔 후 보존.

---

## 3. 이번 점검의 경계

```text
service_stop_restart_edit = 0
codex_exec_runs = 0
vm_file_writes = 0
vm_config_changes = 0
secrets_read_or_printed = 0
d03_mixed = false
iaas_only = true
```
