#!/usr/bin/env bash
# D-03 P2-R5-D / EXT-R4-01 — R4-G 1,779파일 독립 재구성 (읽기 전용 입력, 임시 트리만 사용)
# 제품 HEAD(2d06f523) 깨끗한 git archive + cumulative-r4-from-head.patch(88파일) → api/admin 빌드 → 해시 목록 생성.
# 완료 후 트리는 삭제한다(결과 JSON/로그만 보존).
set -euo pipefail

BASE=/workspace/.tmp/d03_r5d
DART=/workspace/dart
PATCH=/workspace/downloads/d03-p2r4-g-final-integrated-20261229/cumulative-r4-from-head.patch
OUT=/workspace/downloads/d03-p2r5-d-evidence-lineage-20261229
NODE_DIR=/workspace/.node/bin

rm -rf "$BASE"
mkdir -p "$BASE/dart" "$BASE/logs" "$BASE/results"

# 0) 제품 기준선 확인 (무변경: 읽기만)
git -C "$DART" rev-parse HEAD > "$BASE/logs/product-head.txt"
git -C "$DART" rev-parse 'HEAD^{tree}' > "$BASE/logs/product-tree.txt"
sha256sum "$PATCH" | tee "$BASE/logs/patch-sha256.txt"

# 1) 깨끗한 HEAD archive
( cd "$DART" && git archive HEAD ) | tar -x -C "$BASE/dart"
cd "$BASE/dart"
git init -q
git config user.email v@local
git config user.name v
git add -A
git -c core.hooksPath=/dev/null commit -q -m "p0: product HEAD archive"
echo "p0 tracked: $(git ls-files | wc -l)" | tee "$BASE/logs/tree-counts.txt"

# 2) cumulative R4 패치 적용
git apply --check "$PATCH" 2> "$BASE/logs/apply-check.log"
echo "apply --check rc=$?" | tee -a "$BASE/logs/apply-check.log"
git apply "$PATCH" 2>> "$BASE/logs/apply-check.log"
echo "changed vs p0: $(git status --porcelain | wc -l)" | tee -a "$BASE/logs/tree-counts.txt"
echo "tracked after patch: $(git ls-files | wc -l)" | tee -a "$BASE/logs/tree-counts.txt"

# 3) 빌드 의존성 복사(제품 디렉터리 무변경, 복사본만)
for nm in node_modules scripts/node_modules lib/db/node_modules lib/api-client-react/node_modules lib/api-zod/node_modules lib/api-spec/node_modules artifacts/dart-admin/node_modules artifacts/api-server/node_modules artifacts/mockup-sandbox/node_modules; do
  if [ -d "$DART/$nm" ]; then
    mkdir -p "$(dirname "$BASE/dart/$nm")"
    cp -a "$DART/$nm" "$BASE/dart/$nm"
    echo "copied $nm" >> "$BASE/logs/node-modules-copy.log"
  fi
done

export PATH="$NODE_DIR:$PATH"
# 4) api 빌드 (GIT_COMMIT=f0fb8a4 — R4-G 최종 커밋 태그와 같은 빌드 스탬프 커밋 값)
( cd "$BASE/dart/artifacts/api-server" && GIT_COMMIT=f0fb8a4 node ./build.mjs ) > "$BASE/logs/build-api.log" 2>&1
echo "api build rc=$? dist files: $(find "$BASE/dart/artifacts/api-server/dist" -type f | wc -l)" | tee -a "$BASE/logs/tree-counts.txt"

# 5) admin 빌드 (vite)
( cd "$BASE/dart/artifacts/dart-admin" && ./node_modules/.bin/vite build --config vite.config.ts ) > "$BASE/logs/build-admin.log" 2>&1
echo "admin build rc=$? dist files: $(find "$BASE/dart/artifacts/dart-admin/dist/public" -type f | wc -l)" | tee -a "$BASE/logs/tree-counts.txt"

# 6) 해시 목록 생성
python3 - "$BASE" <<'PY'
import hashlib, sys, subprocess
from pathlib import Path
base = Path(sys.argv[1]); root = base / "dart"
def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()
tracked = subprocess.check_output(["git", "-C", str(root), "ls-files"], text=True).splitlines()
src = [(sha(root / t), t) for t in sorted(tracked)]
(base / "results/source-files-reconstructed.sha256").write_text("".join(f"{h}  {p}\n" for h, p in src))
api_dist = root / "artifacts/api-server/dist"
api = sorted((sha(p), p.relative_to(api_dist).as_posix()) for p in api_dist.rglob("*") if p.is_file())
(base / "results/api-dist-files-reconstructed.sha256").write_text("".join(f"{h}  {p}\n" for h, p in api))
adm_dist = root / "artifacts/dart-admin/dist/public"
adm = sorted((sha(p), p.relative_to(adm_dist).as_posix()) for p in adm_dist.rglob("*") if p.is_file())
(base / "results/admin-dist-files-reconstructed.sha256").write_text("".join(f"{h}  {p}\n" for h, p in adm))
print("source", len(src), "api", len(api), "admin", len(adm))
PY

# 7) 빌드 스탬프 실측 기록
grep -aoE "version=[0-9]{8}-[0-9]{4} commit=[0-9a-z]+ buildTime=[0-9T:+-]+" "$BASE/dart/artifacts/api-server/dist/app.mjs" | sort -u > "$BASE/results/observed-stamp.txt" || true
cat "$BASE/results/observed-stamp.txt"
# 빌드 경로 토큰 출현 확인
grep -rlaF "$BASE/dart" "$BASE/dart/artifacts/api-server/dist" > "$BASE/results/api-dist-path-dependent-files.txt" || true
echo "path-dependent api dist files: $(wc -l < "$BASE/results/api-dist-path-dependent-files.txt")"

cp "$BASE"/logs/*.log "$BASE"/logs/*.txt "$OUT/logs/" 2>/dev/null || true
cp "$BASE/results/observed-stamp.txt" "$BASE/results/api-dist-path-dependent-files.txt" "$OUT/results/" 2>/dev/null || true
