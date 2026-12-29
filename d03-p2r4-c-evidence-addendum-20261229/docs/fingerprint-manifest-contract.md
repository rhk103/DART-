# 지문 매니페스트 생성 계약 — `final-single-fingerprint-*.manifest.sha256` (D-03 P2-R4-C · EXT-R3-01)

- 작성일: 2026-12-29 (Asia/Seoul)
- 대상 파일: `d03-p2r3-g-final-integrated-20261229/results/final-single-fingerprint-{first,final,normalized}.manifest.sha256`
- 목적: 외부 감사 v8.34 `EXT-R3-01` 지적(매니페스트 생성 계약 미문서화·독립 재현 미완)에 대해, **1,776줄 매니페스트를 바이트 단위로 기계 재현 가능한 명세**와 독립 검증 스크립트·실측 결과를 제공한다.
- 검증 스크립트: `scripts/verify_manifest_sha256.py` (표준 라이브러리만 사용)
- 실측 결과 JSON: `results/manifest-contract-analysis.json`, `results/verify-{final,first,normalized}.json`

---

## 0. 한눈에 보는 계약

| 항목 | 계약 값 |
|---|---|
| 파일 수 | **1,776줄** = 소스 추적파일 **1,482** + api dist **190** + admin dist **104** |
| 바이트 수 | **210,998 B** (세 파일 모두) |
| 레코드 문법 | `^[0-9a-f]{64}␠␠(.+)$` — 소문자 hex sha256 64자 + **공백 2칸(0x20 0x20)** + 경로 |
| 인코딩 | UTF-8, **BOM 없음** (실제 경로 1,776개 전부 ASCII) |
| 줄바꿈 | **LF(0x0A)만**, CR 0개 |
| EOF 개행 | 마지막 줄 뒤 **LF 정확히 1개** |
| 정렬 기준 | **전체 줄의 UTF-8 바이트 오름차순** (= sha256 hex 오름차순 → 같은 sha 안에서 경로 바이트 오름차순). **경로 순 정렬이 아니다** |
| 경로 접두어 | 소스: **접두어 없음**(저장소 상대경로 그대로) · api dist: `api-dist/` · admin dist: `admin-dist/` |
| 경로 유일성 | 경로 **1,776개 전부 유일** |
| 동일 sha 중복 | **허용·제거 안 함** — 10개 그룹·20줄(같은 내용의 서로 다른 경로) |
| 파일 종류 | 일반 파일만. 심볼릭 링크·비정규 파일 제외. 소스는 `git ls-files` 추적 목록(모드 비트 미기재) |
| 지문 정의 | **매니페스트 파일 자체의 sha256** |

### 기록된 파일 지문

| 파일 | sha256 | 비고 |
|---|---|---|
| `final-single-fingerprint-final.manifest.sha256` | `d9f8c1289b80de6fea499683d3889847bcebc2abea0f268c604b15cc80c54d30` | 클린 재빌드 raw |
| `final-single-fingerprint-first.manifest.sha256` | `77e434086f9e2059f57ed18c6406754b2a1ba8d4392f6f503fdd362bed3634d5` | 최초 빌드 raw |
| `final-single-fingerprint-normalized.manifest.sha256` | `77e434086f9e2059f57ed18c6406754b2a1ba8d4392f6f503fdd362bed3634d5` | 최초 빌드 raw와 **바이트 동일**(스탬프 2토큰 정규화) |
| `source-files-final.sha256` (1,482줄, 179,368 B) | `4ffbf7bef118711236b053cf67562e4d351bcbe70db7a7820544d540575caf16` | 소스 구성 매니페스트 |
| `api-dist-files-first.sha256` (190줄, 18,932 B) | `a3e9f043873d51f42ef324e6caafc65c715b8b7d6d3edd2fdc00921ff3340eb1` | 최초 빌드 api dist |
| `api-dist-files-final.sha256` (190줄, 18,932 B) | `bb7f79c60618421dfb63e03a96be8e3a3a9b829608d13f4d61b8815c3c960087` | 클린 재빌드 api dist |
| `admin-dist-files-final.sha256` (104줄, 9,844 B) | `8a77ed4058f6d445d995b9609e1bce146c45b2bc62478ab5829f96a378032d79` | admin dist (R3-B와 동일) |

---

## 1. 구성 매니페스트 3종의 형식

세 구성 매니페스트는 모두 같은 레코드 문법(`sha␠␠경로␤`)을 쓰되 정렬만 다르다.

| 구성 | 루트 | 경로 | 줄 수 | 정렬 |
|---|---|---|---:|---|
| `source-files-{first,final}.sha256` | 저장소 루트 | `git ls-files` 추적 경로(접두어 없음) | 1,482 | 경로 UTF-8 바이트 오름차순 |
| `api-dist-files-{first,final}.sha256` | `artifacts/api-server/dist` | 디렉터리 내 상대경로(접두어 없음) | 190 | 경로 UTF-8 바이트 오름차순 |
| `admin-dist-files-{first,final}.sha256` | `artifacts/dart-admin/dist/public` | 디렉터리 내 상대경로(접두어 없음) | 104 | 경로 UTF-8 바이트 오름차순 |

`api-dist-files-*`의 경로는 `api-dist/` 접두어가 **없는** 상대경로다. 결합 매니페스트를 만들 때만 `api-dist/`·`admin-dist/`를 붙인다.

### 접두어 매핑 규칙 (v8.34 지적 답변)

- **소스 경로에는 별도 `src/` 접두어가 없다.** 제품 저장소 상대경로 그대로다: 예 `artifacts/api-server/src/dart-bot/correction-evidence.ts`, `lib/api-zod/src/generated/types/...`, `tests/fixtures/...`, `docs/templates/...`, `deploy/Dockerfile`, `.replit`. (1,482줄)
- **api dist** = `artifacts/api-server/dist` 아래 일반 파일의 상대경로 앞에 `api-dist/` 를 붙인다. (190줄)
- **admin dist** = `artifacts/dart-admin/dist/public` 아래 일반 파일의 상대경로 앞에 `admin-dist/` 를 붙인다. (104줄)

---

## 2. 생성 알고리즘 (원문 구현과 동치, 기계 재현용)

아래는 R3-G가 실제로 사용한 `scripts/fp_util_r3g.py`의 규칙을 그대로 옮긴 것이다. R4-C는 같은 규칙을 독립 구현해 재현했다.

```python
import hashlib, os, subprocess

def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def walk_lines(root, prefix):
    lines = []
    for dp, _dn, fn in os.walk(root):                 # 순회 순서는 무관(뒤에서 전체 정렬)
        for f in fn:
            p = os.path.join(dp, f)
            if os.path.islink(p) or not os.path.isfile(p):  # 심볼릭 링크·비정규 파일 제외
                continue
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            lines.append((prefix + rel, sha_file(p)))
    return lines

# 1) 소스: git 추적파일 목록 (경로 바이트 순)
files = sorted(set(subprocess.check_output(["git", "ls-files"]).decode().splitlines()),
               key=lambda s: s.encode())
src = [(rel, sha_file(os.path.join(TREE, rel))) for rel in files]

# 2) api dist / admin dist
api = walk_lines(f"{TREE}/artifacts/api-server/dist", "")          # 결합 시 "api-dist/" 부착
adm = walk_lines(f"{TREE}/artifacts/dart-admin/dist/public", "")   # 결합 시 "admin-dist/" 부착

# 3) 개별 매니페스트: 경로 바이트 순
def emit(entries):
    entries.sort(key=lambda x: x[0].encode())
    return "".join(f"{h}  {rel}\n" for rel, h in entries)

# 4) 결합 매니페스트: '전체 줄(sha␠␠경로␤)' 바이트 순으로 정렬 후 이어붙임
combined = (
    [f"{h}  {rel}\n" for rel, h in src]
    + [f"{h}  api-dist/{rel}\n" for rel, h in api]
    + [f"{h}  admin-dist/{rel}\n" for rel, h in adm]
)
combined.sort(key=lambda s: s.encode())
blob = "".join(combined).encode("utf-8")   # 1,776줄 · 210,998 B
assert len(combined) == 1776 and len(blob) == 210998
fingerprint = hashlib.sha256(blob).hexdigest()
```

### 정렬에 대한 주의

- 결합 매니페스트는 **경로가 아니라 줄 전체 문자열**(`sha 64자 + 공백2 + 경로 + \n`)의 바이트 순으로 정렬한다. 때문에 화면상 **sha256 hex 순서로 보인다**(감사 관찰과 일치).
- 서로 다른 경로가 같은 sha를 가질 수 있다(아래 3.4절 10그룹). 그 그룹 안에서는 경로 바이트 오름차순이 된다(전체 줄 정렬의 부산물, 실측 확인).

---

## 3. 형식 세부 명세

### 3.1 레코드

```
^([0-9a-f]{64})  (.+)$
```

- sha256은 **소문자** hex 64자.
- 구분자는 **정확히 공백 2칸**(`0x20 0x20`) — GNU `sha256sum` 기본 출력과 같은 형태. 탭·1칸 불가.
- 경로는 `/` 구분 상대경로. 선행 `/`·`./` 없음, `..` 없음, `\` 없음.
- 빈 줄 없음.

### 3.2 바이트 수준

- UTF-8(BOM 없음). 이 매니페스트의 경로 1,776개는 전부 ASCII.
- 줄바꿈은 LF만(CR 0개).
- 마지막 줄에도 LF가 붙어 파일은 `\n`으로 끝난다(EOF newline 1개, 연속 빈 줄 없음).
- 210,998 B = 1,776줄의 바이트 합.

### 3.3 파일 종류·모드·심볼릭 링크

- 디렉터리 walk는 **일반 파일만** 수록한다: `os.path.islink(p)`이거나 `not os.path.isfile(p)`이면 제외.
- 소스는 `git ls-files` 추적 목록만(미추적 파일·`node_modules`·빌드 산출물 제외). git 파일 모드(100644/100755)는 매니페스트에 넣지 않는다.
- 경로는 UTF-8 NFC/NFD 변환 없이 파일시스템 상대경로 그대로(`os.sep` → `/`).

### 3.4 중복

- **경로 중복 없음**(1,776 고유 경로 — 실측).
- **동일 sha256 허용·제거 안 함**: 10개 그룹·20줄(실측). 그룹 내 경로 순서는 바이트 오름차순.

| sha256 앞 12자 | 같은 내용인 두 경로 |
|---|---|
| `0991283be0f8` | `admin-dist/theme-init.js` ↔ `artifacts/dart-admin/public/theme-init.js` |
| `1e289038f574` | `admin-dist/sitemap.xml` ↔ `artifacts/dart-admin/public/sitemap.xml` |
| `422dfdd67770` | `admin-dist/favicon.svg` ↔ `artifacts/dart-admin/public/favicon.svg` |
| `524601770f3a` | `admin-dist/og-image.png` ↔ `artifacts/dart-admin/public/og-image.png` |
| `671fa158d48e` | `api-dist/cli-collector.mjs` ↔ `api-dist/dart-bot/cli-collector.mjs` |
| `7f6dfeb5f8d9` | `admin-dist/robots.txt` ↔ `artifacts/dart-admin/public/robots.txt` |
| `a5b491a60b81` | `admin-dist/apple-touch-icon.png` ↔ `artifacts/dart-admin/public/apple-touch-icon.png` |
| `b92184444133` | `admin-dist/favicon.ico` ↔ `artifacts/dart-admin/public/favicon.ico` |
| `e3b0c44298fc` | `artifacts/api-server/src/lib/.gitkeep` ↔ `artifacts/api-server/src/middlewares/.gitkeep` (빈 파일) |
| `fc3c4d878133` | `api-dist/cli-collector.mjs.map` ↔ `api-dist/dart-bot/cli-collector.mjs.map` |

---

## 4. 정규화 계약 (`normalized`)

### 4.1 원인 — raw가 빌드마다 달라지는 바이트

빌드 스탬프 2토큰이 `api dist` 3파일에 들어간다(R3-G 실측, `fingerprint-separation.json`):

| 파일 | 최초 빌드 | 클린 재빌드 |
|---|---|---|
| `api-dist/app.mjs` | `version: "20261229-0129"`, `buildTime: "2026-12-29T01:29:04+09:00"` | `version: "20261229-0213"`, `buildTime: "2026-12-29T02:13:02+09:00"` |
| `api-dist/index.mjs` | 〃 | 〃 |
| `api-dist/routes/health.mjs` | 〃 | 〃 |

- 두 토큰만 다르고 나머지 바이트는 같다. `/api/healthz` 표시용 메타데이터이며 가격·금액·수량·권한·게이트·분기·fixture·병합 로직·테스트 단언은 치환하지 않는다.
- `commit` 토큰은 최초·재빌드 모두 `32c3afa` 로 같아 정규화 대상이 아니다.

### 4.2 정규화 매니페스트 생성 방법

**매니페스트 텍스트를 고치는 것이 아니다.** api dist 3파일의 스탬프 2토큰을 최초 빌드 값으로 바꿔 **sha256을 다시 계산**하고, 그 해시로 결합 매니페스트를 **다시 정렬**해 만든다.

```text
N1  version=<final>   → version=<first>      (3파일)
N2  buildTime=<final> → buildTime=<first>    (3파일)
→ 세 파일의 sha를 다시 계산 · source/admin 해시는 그대로
→ 1,776줄을 전체 줄 바이트 순으로 재정렬 → 결합 → sha256
```

- 그 결과 위치가 바뀐 줄은 544줄이지만, 파일 sha256은 **최초 빌드 raw와 바이트 동일**(`77e43408…`)이다.
- 정규화 범위는 이 2토큰뿐이다. 파일 내용 일반 텍스트 치환이 아니다.

### 4.3 재빌드 **위치** 의존성 (독립 재현 시 반드시 알아야 할 점)

`api dist` **58개 파일**(`app.mjs`·`index.mjs`·`routes/health.mjs` 등)이 esbuild/pino worker 경로 해석용으로 **빌드 트리의 절대 dist 디렉터리 경로**를 문자열에 포함한다.

- R3-G 기록값의 경로: `/workspace/.tmp/d03_r3g/dart` (dist 디렉터리 `/workspace/.tmp/d03_r3g/dart/artifacts/api-server/dist`)
- 따라서 다른 디렉터리에서 재빌드하면 그 58파일 raw 해시가 달라진다. 매니페스트를 raw 그대로 재현하려면 **같은 경로에서 빌드**하거나, 그 경로 토큰을 치환해 비교해야 한다.
- R4-C는 다른 경로(`/workspace/.tmp/d03_r4c/build_r3g`)에서 빌드했고, **경로 토큰 + 스탬프 2토큰**을 치환해 190/190 파일 일치를 확인했다.
- `admin dist` 104파일과 소스 1,482파일은 경로 독립적이어서 R4-C 다른 경로 재빌드에서도 **raw 그대로** 일치했다.

---

## 5. 독립 검증 절차

### 5.1 스크립트 사용법

```bash
python3 scripts/verify_manifest_sha256.py \
  --manifest <.../final-single-fingerprint-final.manifest.sha256> --role final \
  --components-dir <.../results> --tag final \
  --tree <재구성 R3-G 빌드 트리> \
  --norm-from-path <빌드 트리 경로> --norm-to-path /workspace/.tmp/d03_r3g/dart \
  --stamp-from "version=<빌드버전>,buildTime=<빌드시각>" \
  --stamp-to "version=20261229-0213,buildTime=2026-12-29T02:13:02+09:00" \
  --package-root /workspace/downloads \
  --json-out results/verify-final.json
```

- `--role {final,first,normalized}`: 형식 계약 + 파일 sha256 기대값(§0 표) 대조.
- `--components-dir/--tag`: `source-files-{tag}`·`api-dist-files-{tag}`·`admin-dist-files-{tag}` 세 구성으로 전체 줄 집합을 정확히 재구성·대조.
- `--tree`(+ 정규화 인자): 재구성 트리의 실제 1,776파일을 대조하고, 정규화 후 결합 매니페스트를 다시 만들어 sha256이 기대값과 같은지 확인.
- `--package-root`: R3 3증거폴더 + 감사팩 = **552파일 자체 재측정**(§7).

### 5.2 R4-C가 실제 실행한 명령·결과

| 실행 | exit | 결과 |
|---|---:|---|
| final 매니페스트 + 구성 + 트리 재구성 + 552패키지 | 0 | `allPass=true` · 재구성 결합 sha256 `d9f8c128…` 일치 |
| first 매니페스트 + 구성 + 트리(first 스탬프 정규화) | 0 | `allPass=true` · 재구성 결합 sha256 `77e43408…` 일치 |
| normalized 매니페스트 형식+sha | 0 | `allPass=true` · `77e43408…` · first와 바이트 동일 |

### 5.3 독립 재구성 실측 (R4-C)

- 트리: `git -C /workspace/dart archive HEAD`(2d06f523, 1,440파일) + `cumulative-r3-from-head.patch`(87파일) → 1,482 추적파일
- 빌드: api `node ./build.mjs`(GIT_COMMIT=32c3afa) → 190파일 · admin `vite build --config vite.config.ts` → 104파일
- 대조 결과:
  - 소스 **1,482 / 1,482 raw 일치**
  - admin dist **104 / 104 raw 일치**
  - api dist **132 raw 일치 + 58 정규화 후 일치 = 190 / 190** (불일치 0)
  - 경로 토큰 치환 58파일 · 스탬프 토큰 치환 3파일(`app.mjs`·`index.mjs`·`routes/health.mjs`)
  - 재구성 결합 매니페스트: final `d9f8c128…` · first `77e43408…` (둘 다 1,776줄·210,998 B)

---

## 6. v8.34 EXT-R3-01 체크리스트 답변

| 감사 항목 | 답 |
|---|---|
| 소스 파일 경로의 접두어 유무 | 접두어 없음 — 저장소 상대경로(§1). `src/` 접두어 아님 |
| API·관리자 dist 별도 경로 | api `artifacts/api-server/dist` → `api-dist/…`, admin `artifacts/dart-admin/dist/public` → `admin-dist/…` |
| SHA와 경로 사이 구분자 | 공백 2칸(`0x20 0x20`) |
| 전체 레코드 정렬 기준 | 전체 줄 바이트 오름차순(= sha256 hex → 경로 바이트). 경로 순 아님 |
| 줄바꿈 방식 | LF만 |
| 마지막 줄바꿈 유무 | 있음(정확히 1개) |
| 문자 인코딩 | UTF-8, BOM 없음 |
| 동일 경로·중복 항목 처리 | 경로 유일. 동일 sha는 허용·제거 안 함(10그룹/20줄), 그룹 내 경로 바이트 순 |
| 파일 모드·심볼릭 링크 처리 | 일반 파일만, 심볼릭 링크·비정규 제외, 모드 비트 미기재, 소스는 `git ls-files` |
| 독립 재구성 | **완료** — 1,776/1,776 파일 일치, 최종 raw·최초 raw·정규화 지문 재현 (§5.3) |

---

## 7. 552파일 자체 재측정 (M04 수량 구분 포함)

`--package-root /workspace/downloads` 실행 결과 (R4-C):

| 폴더 | 실제 파일 | 바이트 | SHA256SUMS 항목 | 항목 해시 일치 | 항목≠파일 집합 |
|---|---:|---:|---:|---:|---|
| `d03-p2r3-a-attribution-fix-20261228` | 34 | 912,979 | 33 | 33/33 OK | 일치 |
| `d03-p2r3-b-admin-integrity-20261228` | 166 | 4,153,929 | 165 | 165/165 OK | 일치 |
| `d03-p2r3-g-final-integrated-20261229` | 349 | 15,495,140 | 348 | 348/348 OK | 일치 |
| `d03-p2r3-audit-pack-20261229` | 3 | 61,874 | 2 | 2/2 OK | 일치 |
| **합계** | **552** | **20,623,922** | **548** | **548/548 OK** | — |

- 수량 관계: **증거 3폴더 549 + 감사팩 3 = 552** · **SHA256SUMS 항목 548 + 자기 제외 `SHA256SUMS.txt` 4 = 552**.
- "549파일"은 **증거 3폴더만**을 뜻하고, "552파일"은 **감사팩 포함 전체 패키지**를 뜻한다. 혼용하지 않는다.

---

## 8. 한계

1. 이 계약은 **매니페스트 생성 규칙**의 재현 가능성을 정의한다. 매니페스트 sha256은 파일 내용의 무결성 지문이며, 그 자체로 누가 언제 만들었는지에 대한 서명은 아니다.
2. 재빌드 결과의 원시 바이트는 빌드 도구 버전과 **빌드 경로**(§4.3, api dist 58파일)에 의존한다. R4-C 재현은 같은 소스·같은 로컬 `node_modules`(제품 저장소 사본)·같은 Node v22.14.0·경로/스탬프 정규화 하에서 이뤄졌다.
3. `normalized` 매니페스트는 정규화 결과의 정본이며, `first` 파일과 바이트까지 동일하다.
4. 소스 1,482파일은 제품 HEAD `2d06f523`의 `git archive` + R3-G 누적 패치로 재구성했다. 제품 저장소는 읽기만 했다(무변경).
