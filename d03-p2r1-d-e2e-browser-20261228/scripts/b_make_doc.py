#!/usr/bin/env python3
"""D-03 P2-R1-D — Telegram B안 시안: current vs proposed 차이 문서·diff·HTML 생성."""
import difflib, html, json, os

OUT = "/workspace/downloads/d03-p2r1-d-e2e-browser-20261228"
TB = f"{OUT}/results/telegram-b"
cur = json.load(open(f"{TB}/current.json"))
prop = json.load(open(f"{TB}/proposed.json"))

SCEN = [
    ("S1_partial_sum_provable", "S1 정상 A·C + HELD B — 부분합 산출 조건 충족(INDIVIDUAL·동일 사건·중복 없음)"),
    ("S2_conflict_included", "S2 정상 A + CONFLICT B — 금액 충돌 포함 부분합"),
    ("S3_group_total_not_provable", "S3 HELD 후보 소유권 GROUP_TOTAL — 부분합 조건 미충족(금액 미표시)"),
    ("S4_duplicate_name_not_provable", "S4 원천 이름 중복 — 부분합 조건 미충족(금액 미표시)"),
    ("S5_single_held_only", "S5 HELD 단독 — 확정 금액 행 없음(합계 미표시)"),
    ("S6_normal_only_control", "S6 정상만(대조군) — 전체 메시지 바이트 동일"),
]

# ---- unified diff txt ----
diff_lines = []
for sid, _ in SCEN:
    c, p = cur["scenarios"][sid], prop["scenarios"][sid]
    diff_lines.append(f"### {sid}\n")
    for field in ("renderDisclosure", "formatInvestorSummary"):
        a = str(c[field]).splitlines(keepends=True)
        b = str(p[field]).splitlines(keepends=True)
        d = list(difflib.unified_diff([x if x.endswith("\n") else x + "\n" for x in a],
                                      [x if x.endswith("\n") else x + "\n" for x in b],
                                      fromfile=f"current/{sid}/{field}", tofile=f"proposed/{sid}/{field}", n=1))
        diff_lines.append("".join(d) if d else f"(변화 없음: {field})\n")
    diff_lines.append("\n")
open(f"{TB}/telegram-b-before-after.diff", "w").write("".join(diff_lines))

# ---- markdown doc ----
md = []
md.append("# 📨 D-03 P2-R1-D — 텔레그램·요약 B안 시안 (기존 골든 무수정)\n")
md.append("- 작성: 2026-12-28 (Asia/Seoul)")
md.append("- 성격: **격리 시안** — 제품 트리(`r1d-from-p2g.patch`)·기존 동결 골든에는 포함하지 않았다.")
md.append("- 근거 패치(동결 원본, 무수정): `downloads/d03-p2c-identity-evidence-20261228/policy/p2c-policy-telegram-b-isolated.patch` (sha256 `2dc7cfa5…` 계열, 9,431 B) — `renderers/index.ts`·`renderers/shared.ts` 2파일만 변경.")
md.append("- 격리 적용 트리: `/workspace/.tmp/d03_r1d/dart-b` (R1D 트리 `4526c61` + B 패치 1회, 로컬 커밋 `7a9530c`). 빌드: `node ./build.mjs` exit 0, `tsc -p tsconfig.json --noEmit`(admin) exit 0.")
md.append("- 캡처: `results/telegram-b/current.json`(현행 렌더러) · `results/telegram-b/proposed.json`(B안 렌더러) · `results/telegram-b/telegram-b-before-after.diff` · `results/telegram-b/before-after.html` · 스크린샷 `d03-p2r1-d-telegram-b-before-after.png`")
md.append("- **기존 골든 무수정 확인**: R1D 트리 `test/dart-golden.test.mjs` → `# 골든 14/14 · diff 0` / B안 트리에서도 `# 골든 14/14 · diff 0` — B안 패치는 골든 파일을 건드리지 않으며, 정상만 있는 대조군(S6)은 `renderDisclosure` 전체 문자열이 **바이트 동일**하다.\n")
md.append("## 1. B안 규칙 요약 (상태 라벨 중심·조건부 부분합)\n")
md.append("1. 보류(`HELD`)·충돌(`CONFLICT`) 행은 금액·비율을 표시하지 않고 **상태 라벨**을 붙인다: `(금액 보류 · …)`, `(금액 충돌 · …)`.")
md.append("2. 보류·충돌 행이 하나라도 있으면 합계를 \"전체 조달규모\"처럼 표시하지 않는다.")
md.append("3. 부분합 금액은 **개별 소유권 · 동일 사건 · 중복 없음**이 모두 입증될 때만 숫자로 표시한다:")
md.append("   - 동일 사건: `extractedEventId` 가 `:CURRENT:<kind>` 로 확정")
md.append("   - 중복 없음: 원천 `recipientDetails` 정규화 이름 중복 없음")
md.append("   - 개별 소유권: 보류·충돌 행마다 대응 `amountCandidates` 의 `ownership` 이 모두 `INDIVIDUAL`(GROUP_TOTAL/EVENT_TOTAL·미상 불가), 후보 `sourceCellId` 문서 키가 한 문서")
md.append("   - 조건 충족: `확인된 금액 120.0억 원 (보류 1건 제외)` / 충돌 포함 `확인된 금액 100.0억 원 (보류 1건(금액 충돌 1건 포함) 제외)`")
md.append("   - 조건 미충족: 금액 없이 `※ 보류 N건 제외 — 부분합 산출 조건(개별 소유권·동일 사건·중복 없음)이 입증되지 않아 확인된 금액 합계를 표시하지 않습니다.`")
md.append("   - 확정 금액 행이 없으면: `※ 보류 1건 제외 — 금액이 확정된 대상자가 없어 합계를 표시하지 않습니다.`")
md.append("4. 요약(`formatInvestorSummary`)도 보류·충돌 행에 ` · 금액 보류` / ` · 금액 충돌` 라벨을 붙인다.\n")

md.append("## 2. 시나리오별 전후 차이 (발행대상 블록 · 요약)\n")
for sid, title in SCEN:
    c, p = cur["scenarios"][sid], prop["scenarios"][sid]
    md.append(f"### {title}  (`{sid}`)\n")
    md.append("**현행(제품 렌더러)**\n```text")
    md.append(c["recipientBlock"])
    md.append("요약: " + c["formatInvestorSummary"])
    md.append("```\n**B안(제안)**\n```text")
    md.append(p["recipientBlock"])
    md.append("요약: " + p["formatInvestorSummary"])
    md.append("```")
    same = c["renderDisclosure"] == p["renderDisclosure"]
    md.append(f"\n- `renderDisclosure` 전체 문자열 동일 여부: **{'동일(변화 0)' if same else '변경'}**\n")

md.append("## 3. 골든·경계\n")
md.append("- 제품 트리(R1D) `renderers/*`는 B안 패치로 수정하지 않았다 → `r1d-from-p2g.patch`에 포함 0.")
md.append("- B안을 채택하려면 보류·충돌 표본(S1~S5)의 메시지 골든을 **별도 승인과 함께** 갱신해야 한다(동결 골든 무수정 원칙 유지).")
md.append("- B안 보조 스크린샷: `d03-p2r1-d-telegram-b-before-after.png` (동일 캡처 JSON으로 생성한 좌우 비교 이미지).")
open(f"{OUT}/03-telegram-b-proposal.md", "w").write("\n".join(md) + "\n")

# ---- HTML for screenshot ----
def esc(t):
    return html.escape(str(t))
cards = []
for sid, title in SCEN:
    c, p = cur["scenarios"][sid], prop["scenarios"][sid]
    same = c["renderDisclosure"] == p["renderDisclosure"]
    badge = "변화 없음 · renderDisclosure 바이트 동일" if same else "변경"
    cards.append(f"""
    <section class="card">
      <h3>{esc(title)} <span class="tag">{esc(badge)}</span></h3>
      <div class="cols">
        <div class="col before"><div class="h">현행 (A)</div><pre>{esc(c['recipientBlock'])}</pre><div class="sum">요약: {esc(c['formatInvestorSummary'])}</div></div>
        <div class="col after"><div class="h">B안 (제안)</div><pre>{esc(p['recipientBlock'])}</pre><div class="sum">요약: {esc(p['formatInvestorSummary'])}</div></div>
      </div>
    </section>""")
page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><style>
body {{ font-family: "Noto Sans CJK KR", "Noto Sans KR", sans-serif; background:#f7f7f5; color:#1c1c1a; margin:0; padding:28px 32px; width:1400px; }}
h1 {{ font-size: 22px; margin: 0 0 4px; }} .sub {{ color:#5c5c58; font-size:12.5px; margin-bottom:14px; }}
.note {{ background:#fff; border:1px solid #e6e4dd; border-radius:10px; padding:10px 14px; font-size:12px; color:#3c3c38; margin-bottom:16px; }}
.card {{ background:#fff; border:1px solid #e6e4dd; border-radius:14px; padding:14px 16px; margin-bottom:14px; }}
.card h3 {{ font-size:14px; margin:0 0 10px; }} .tag {{ font-size:10.5px; font-weight:600; color:#11693a; background:#e9f7ee; border-radius:99px; padding:2px 8px; margin-left:6px; }}
.cols {{ display:flex; gap:12px; }} .col {{ flex:1; border-radius:10px; padding:10px 12px; font-size:12px; }}
.before {{ background:#f6f6f4; border:1px solid #e6e4dd; }} .after {{ background:#eef7f1; border:1px solid #cfe8d7; }}
.col .h {{ font-size:11px; font-weight:700; color:#5c5c58; margin-bottom:6px; }} pre {{ font-family:"Noto Sans Mono CJK KR", monospace; font-size:11.5px; white-space:pre-wrap; margin:0 0 8px; line-height:1.5; }}
.sum {{ font-size:11.5px; color:#3c3c38; border-top:1px dashed #d8d6cf; padding-top:6px; }}
</style></head><body>
<h1>Telegram/요약 B안 시안 — 현행 vs 제안 (기존 골든 무수정)</h1>
<div class="sub">D-03 P2-R1-D · 2026-12-28 · 캡처: results/telegram-b/current.json vs proposed.json · 골든 14/14 diff 0 (제품·B안 트리 모두)</div>
<div class="note">규칙: 보류(HELD)·충돌(CONFLICT) 행은 금액 대신 상태 라벨. 부분합은 <b>개별 소유권 · 동일 사건 · 중복 없음</b>이 모두 입증될 때만 숫자로 표시하고, 아니면 금액 없이 사유만 적는다. 정상만 있는 대조군(S6)은 전체 메시지가 바이트 동일하다.</div>
{''.join(cards)}
</body></html>"""
open(f"{TB}/before-after.html", "w").write(page)
print("written", f"{OUT}/03-telegram-b-proposal.md", f"{TB}/telegram-b-before-after.diff", f"{TB}/before-after.html")
