# EXT-RC1-08 정정 부록 — 파일 수·`git diff --name-status` 실측 자동 산출 (D-03 v2.2.8-RC2)

- RC1 보고서(`d03-v228-rc1-impl-20261227/00-V228-RC1-IMPLEMENTATION-REPORT.md`)와 RC1 패치 원본은 **무수정 보존**한다. 이 파일은 별도 정정 부록이다.
- 산출 근거: `v228-to-v228-rc1.patch`(동결) · `rc1-to-v228-rc2.patch`(RC2) · `results/rc1-to-v228-rc2.name-status.txt`(자동 산출) — 모두 실제 diff 에서 뽑았고 손으로 고치지 않았다.

## 1. 정정 대상 (RC1 보고서 문구)

| 위치 | RC1 보고서 기재 | 실측 | 판정 |
|---|---|---|---|
| RC1 보고서 §1 산출물 표 `v228-to-v228-rc1.patch` 행 | "v228→RC1 소스 패치(**16수정+3신규, 17파일**, 1,713줄)" | **수정 14 + 신규 3 = 17파일**, 1,114줄 추가 / 118줄 삭제 / 패치 파일 1,713줄 | **산술 오류 정정** — 16+3=19≠17. 실제는 14수정+3신규=17. "1,713줄"은 패치 파일 줄 수로 맞음 |

## 2. RC1 패치(`v228-to-v228-rc1.patch`) 실제 `git diff --name-status` — 17파일 (M 14 · A 3 · D 0)

| 상태 | 파일 | + / − |
|---|---|---|
| M | `artifacts/api-server/build.mjs` | +4 / −0 |
| M | `artifacts/api-server/src/dart-bot/dart-client.ts` | +47 / −2 |
| M | `artifacts/api-server/src/dart-bot/extracted-store-guards.ts` | +4 / −1 |
| A | `artifacts/api-server/src/dart-bot/parse/event-attribution.ts` | +204 / −0 |
| M | `artifacts/api-server/src/dart-bot/parse/internal-decisions.ts` | +15 / −0 |
| A | `artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts` | +311 / −0 |
| A | `artifacts/api-server/src/dart-bot/parse/recipient-row-identity.ts` | +41 / −0 |
| M | `artifacts/api-server/src/dart-bot/parse/structured-fields/funding.ts` | +20 / −1 |
| M | `artifacts/api-server/src/dart-bot/parse/structured-fields/recipients.ts` | +18 / −1 |
| M | `artifacts/api-server/src/dart-bot/parse/structured-readers.ts` | +146 / −26 |
| M | `artifacts/api-server/src/dart-bot/parse/table-role-boundary.ts` | +3 / −1 |
| M | `artifacts/api-server/src/dart-bot/parse/target-allocation.ts` | +11 / −4 |
| M | `artifacts/api-server/src/dart-bot/renderers/index.ts` | +4 / −1 |
| M | `artifacts/api-server/src/dart-bot/service.ts` | +250 / −75 |
| M | `artifacts/api-server/src/dart-bot/types.ts` | +6 / −0 |
| M | `artifacts/api-server/src/routes/public.ts` | +21 / −1 |
| M | `artifacts/dart-admin/src/lib/inspector-model.ts` | +9 / −5 |
| **합계** | **17파일 = 수정 14 · 신규 3 · 삭제 0** | **+1,114 / −118** |

## 3. RC2 패치(`rc1-to-v228-rc2.patch`) 실제 `git diff --name-status` — 5파일 (M 5 · A 0 · D 0)

| 상태 | 파일 | + / − |
|---|---|---|
| M | `artifacts/api-server/src/dart-bot/parse/recipient-projection-authority.ts` | +188 / −25 |
| M | `artifacts/api-server/src/dart-bot/parse/recipient-row-identity.ts` | +26 / −1 |
| M | `artifacts/api-server/src/dart-bot/service.ts` | +331 / −122 |
| M | `artifacts/api-server/src/routes/public.ts` | +18 / −8 |
| M | `artifacts/dart-admin/src/lib/inspector-model.ts` | +10 / −7 |
| **합계** | **5파일 = 수정 5 · 신규 0 · 삭제 0** | **+573 / −163** (패치 파일 1,018줄, sha256 `8f33b3dbc95027c2db90b66cf703048f3e8be80da69df1437a3f2006b0a971d9`) |

- RC2 패치 적용 확인: RC1 기준 트리(`v226 + v226-to-v227 + v227-to-v228 + v228-to-v228-rc1` 재구성)에 `git apply --check` OK → `git apply` → 바뀐 5파일이 RC2 소스와 **바이트 동일**(`cmp -s` 5/5 OK).
- `v228 → RC2` 누적: **17파일 (수정 14 + 신규 3)** — RC2 는 RC1 이 만든 17파일 안의 5파일만 고친다(새 파일·삭제 없음).

## 4. 재현 명령

```sh
# RC1 기준 트리 재구성
cp -a <v226 dart tree> patchwork && cd patchwork
git apply /workspace/downloads/d03-v227-impl-20261227/v226-to-v227.patch
git apply /workspace/downloads/d03-v228-impl-20261227/v227-to-v228.patch
git apply /workspace/downloads/d03-v228-rc1-impl-20261227/v228-to-v228-rc1.patch
git init -q && printf 'node_modules/\n**/node_modules/\ndist/\n**/dist/\n**/*.tsbuildinfo\n' > .gitignore
git add -A . && git commit -qm rc1-baseline
# RC2 5파일 복사 후
git add -A . && git diff --cached --name-status   # → results/rc1-to-v228-rc2.name-status.txt
git diff --cached > rc1-to-v228-rc2.patch
```

## 5. 59실패 ID별 분류표 (같은 EXT-RC1-08 항)

- 파일: `results/59-failures-classification-rc2.md` (1건=1행, 59행) · 원자료 `results/59-failures-classification-rc2.json`
- 생성기: `tests/classify-59-failures.py` (RC1·v228·RC2 실패 로그 3개에서 자동 파싱)
- 집계: **기존 5 · 신규 0 · 기대충돌 0 · 실제 미해결 0 · 정책미결 0 · 범위외 54** — 59건 전부 v228·RC1 에서도 동일하게 실패했고, RC1 대비 실패 원인 변화 **0건**(경로만 정규화해 비교).
  - 범위외 54 = 운영 DB 미연결 54건 (`DATABASE_URL` 미설정으로 `dist/app.mjs` db 모듈 로드 실패 47 · `ECONNREFUSED 127.0.0.1:5432` 6 · `127.0.0.1:5499` 1).
  - 기존 5 = 베이스라인 실패(스냅샷 88건 불일치 1 · v2.1 V21-12 1 · v227 A/D 2 · R3 블루엠텍 1) — v228·RC1·RC2 값 동일, RC2 변경 무관.
  - 참고: frozen-v821 `CONT-03` 기대 충돌은 위 `node --test` 59건이 아니라 별도 frozen-v821 스펙 트랙(§대조표 `results/cont03-abcd-observation.json`)에 있다.
