# D-03 v8.21 C+D+E 검증 재현 안내

- 승인 `#173058` · 2026-12-27 KST · Node v22.14.0(`/workspace/.tools/node22/bin/node`) · ESM
- 동결 기준선(무수정): v226 `dist-v226.mjs` `249bc732…`, v227 `dist-v227.mjs` `aadce063…`, 교정 T3 키트
  `/workspace/downloads/d03-v227-t3-kit-20261227`, `/workspace/dart` HEAD `2d06f523…`.
- 임시 작업 디렉터리 `/workspace/.tmp/d03_v821_cde/` 는 검증 종료 시 삭제했다. 아래 재현은 임시 폴더를 다시 만든다.

## 트랙 C — 반례·34시험 선동결
```sh
export PATH=/workspace/.tools/node22/bin:$PATH
python3 scripts/make_frozen_v821_spec.py "$PWD/frozen-v821-spec.json"   # 선동결 스펙(구현 전 고정)
# 소스 조사용 v227 트리 복원(임시): v226 트리 + 동결 patch → 재빌드 지문 = aadce063…
#   mkdir -p /workspace/.tmp/d03_v821_cde/v227 && cp -a /workspace/.tmp/d03_v226_impl/dart /workspace/.tmp/d03_v821_cde/v227/dart
#   cd /workspace/.tmp/d03_v821_cde/v227/dart && git apply <동결 v226-to-v227.patch>
#   cd artifacts/api-server && node ./build.mjs && sha256sum dist/dart-bot/dart-client.mjs  # = aadce063…
node scripts/track_c_counterexamples.mjs "$PWD/01-counterexamples-ext05-07.json"
```
- `frozen-v821-spec.json` 은 v227 에 맞춰 수정하지 않는다(34건: OWN 8·EVT 8·PRF 10·CONT 8).

## 트랙 D — T3 v227 교차 실행·변이 19
```sh
export PATH=/workspace/.tools/node22/bin:$PATH
# 사전 고정: scripts/v821-t3-crosscheck-precommit.json (sha256 49e4d18c…)
node scripts/v821_t3_v227_crosscheck.mjs evidence/
node /workspace/downloads/d03-v227-t3-kit-20261227/scripts/classify-golden-diff.mjs \
  --dist=/workspace/downloads/d03-v227-impl-20261227/dist-v227.mjs \
  --baseline-dist=/workspace/downloads/d03-v226-impl-20261227/dist-v226.mjs \
  --fixtures=/workspace/dart/tests/fixtures/parse --label=v227 \
  --out=evidence/golden63-v227-8way-summary.json \
  --expect-baseline-sha=249bc7328d75b91c71e9c6a818aa2301be2eda74160a80ec5d9b6b50757bfcb7 \
  --expect-candidate-sha=aadce063d3ee749f1f69a9421ddd866b78c66a0d504e40849a0c9d30cd1d3608
node /workspace/downloads/d03-v227-t3-kit-20261227/tests/run-tg.mjs \
  --kit=/workspace/downloads/d03-v227-t3-kit-20261227 --out=evidence/tg-v227-rerun.json --label=v227-rerun
node /workspace/downloads/d03-v227-t3-kit-20261227/tests/selftest.mjs
node /workspace/downloads/d03-v227-t3-kit-20261227/tests/selftest.mjs --dist=/workspace/.tmp/d03_v225_impl/dist-v225.mjs
# 변이 19 — 위 임시 v227 트리에서만 실행(원복·지문 검증 포함)
node scripts/v821_mutation19_v227_runner.mjs \
  /workspace/.tmp/d03_v821_cde/v227/dart/artifacts/api-server \
  /workspace/downloads/d03-v227-impl-20261227/dist-v227.mjs 03-mutation19-v227.json
python3 scripts/build_02_crosscheck.py     # 02-t3-v227-crosscheck.json 조립
```

## 트랙 E — 하류 JSON 왕복·오염 객체·날짜/요약
```sh
export PATH=/workspace/.tools/node22/bin:$PATH
# 웹 표시 예정 모델 번들(v227 dart-admin 소스, 읽기 전용)
cd /workspace/.tmp/d03_v821_cde/v227/dart/artifacts/dart-admin
/workspace/.tmp/d03_v821_cde/v227/dart/artifacts/api-server/node_modules/.bin/esbuild \
  src/lib/inspector-model.ts --bundle --format=esm --platform=node --alias:@=./src \
  --outfile=/workspace/.tmp/d03_v821_cde/inspector-model.bundle.mjs
cd /workspace
NODE_ENV=production DATABASE_URL="postgres://golden:golden@127.0.0.1:5432/golden" \
  node scripts/track_e_downstream_audit.mjs "$PWD/04-downstream-roundtrip-audit.json"
```
- `service-v227.mjs` import 는 `NODE_ENV=production` 으로 pino-pretty 워커 스레드를 비활성하고 더미 `DATABASE_URL` 을 쓰지만, DB 질의·쓰기·외부 API·발송·Gemini 함수는 호출하지 않는다.

## 체크섬
```sh
sha256sum -c SHA256SUMS.txt   # 비순환 — SHA256SUMS.txt 자신 제외
```
