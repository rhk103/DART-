#!/usr/bin/env python3
"""FIND-07 A안 격리 시안 PNG 렌더(PIL) — HTML 시안(find07-preview.html)과 같은 내용."""
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
MONO = "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.ttf"
def f(size, mono=False):
    return ImageFont.truetype(MONO if mono else FONT, size)

W, H = 1400, 1000
BG = "#f7f7f5"; CARD = "#ffffff"; BORDER = "#e6e4dd"; T1 = "#1c1c1a"; T2 = "#5c5c58"; T3 = "#8a8a84"
AMBER = "#9a5b06"; AMBER_BG = "#fdf3e2"; RED = "#b42318"; RED_BG = "#fdeceb"; GREEN = "#11693a"; GREEN_BG = "#e9f7ee"

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

def text(xy, s, size=13, color=T1, mono=False, anchor=None):
    d.text(xy, s, font=f(size, mono), fill=color, anchor=anchor)

def pill(x, y, label, color, bg):
    w = d.textlength(label, font=f(11)) + 14
    d.rounded_rectangle([x, y, x + w, y + 20], radius=10, fill=bg)
    text((x + 7, y + 2), label, 11, color)
    return x + w

def card(x, y, w, h):
    d.rounded_rectangle([x, y, x + w, y + h], radius=16, fill=CARD, outline=BORDER, width=1)

# Title
text((36, 28), "FIND-07 A안 격리 시안 — 관리자 인스펙터의 금액 상태 5구분", 22, T1)
tw = d.textlength("FIND-07 A안 격리 시안 — 관리자 인스펙터의 금액 상태 5구분", font=f(22))
pill(int(36 + tw + 14), 34, "정책 제안 · 제품 미반영 · 골든 무수정", T2, "#ffffff")
text((36, 64), "정상 금액 · 0원(명시) · 미기재 · HELD(금액 보류) · CONFLICT(금액 충돌)을 구분하고, 보류·충돌 행을 '미기재'로 뭉뚱그리지 않는다. 합계는 '확인된 금액'으로 표기하고 제외 건수를 함께 적는다.", 13, T2)

# Left card
lx, ly, lw, lh = 36, 100, 650, 850
card(lx, ly, lw, lh)
text((lx + 22, ly + 18), "발행 대상", 15, T1)
text((lx + lw - 22, ly + 20), "원문 8행 · 6곳", 12, T3, anchor="ra")
text((lx + 22, ly + 44), "관리자 인스펙터 발행대상 블록 (disclosure-inspector.tsx · RecipientList)", 12, T3)

rows = [
    ("정상투자조합A", "정상 금액", GREEN, GREEN_BG, "관계: 계열회사", "100억", T2, ""),
    ("정상투자조합C", "정상 금액", GREEN, GREEN_BG, "", "20억", T2, ""),
    ("명시영투자조합", "0원 (명시)", T2, "#f0f3f7", "원문에 투자금액 0원이 명시됨", "0원 (명시)", T2, ""),
    ("미기재투자조합", "미기재", T3, "#f4f4f2", "금액 열 없음 · 발행가액 없음", "미기재", T3, ""),
    ("보류투자조합", "금액 보류", AMBER, AMBER_BG, "관계: 계열회사 · 원문 후보 76.5억 보존(내부)", "금액 보류", AMBER, "bold"),
    ("충돌투자조합", "금액 충돌", RED, RED_BG, "명시 50억 vs 주식수×발행가 40억", "금액 충돌", RED, "bold"),
]
ry = ly + 78
for name, label, col, bg, meta, amount, acol, emph in rows:
    text((lx + 22, ry), name, 14, T1)
    nw = d.textlength(name, font=f(14))
    pill(int(lx + 22 + nw + 8), ry + 1, label, col, bg)
    if meta:
        text((lx + 22, ry + 22), meta, 11.5, T3)
    text((lx + lw - 22, ry + 2), amount, 14, acol, anchor="ra")
    d.line([lx + 22, ry + 48, lx + lw - 22, ry + 48], fill="#f0eee8", width=1)
    ry += 58

text((lx + 22, ry + 8), "확인된 금액 120억 원", 12.5, T2)
text((lx + 22 + d.textlength("확인된 금액 120억 원", font=f(12.5)) + 6, ry + 8), "(금액 보류 1건· 금액 충돌 1건 제외), 1곳 미기재", 12.5, T3)
text((lx + lw - 22, ry + 8), "외 1곳 더 보기", 12, T3, anchor="ra")

legend = [
    ("정상 금액", "숫자 확정 — 그대로 표시"),
    ("0원 (명시)", "원문에 0원이 실제로 적힘"),
    ("미기재", "금액 키 · 환산 근거 없음"),
    ("금액 보류", "HELD — 후보 근거 내부 보존"),
    ("금액 충돌", "CONFLICT — 후보 근거 내부 보존"),
]
lx0 = lx + 22
bw = (lw - 44 - 32) // 5
for i, (t, sub) in enumerate(legend):
    bx = lx0 + i * (bw + 8)
    d.rounded_rectangle([bx, ry + 44, bx + bw, ry + 44 + 62], radius=10, fill="#fcfcfa", outline=BORDER)
    text((bx + 8, ry + 52), t, 11.5, T1)
    # wrap sub roughly
    words = sub.split(" ")
    line = ""
    yy = ry + 70
    for wd in words:
        if d.textlength((line + " " + wd).strip(), font=f(10.5)) > bw - 16:
            text((bx + 8, yy), line, 10.5, T2); yy += 14; line = wd
        else:
            line = (line + " " + wd).strip()
    if line: text((bx + 8, yy), line, 10.5, T2)

# Right card
rx, ryw, rw, rh = 714, 100, 650, 850
card(rx, ryw, rw, rh)
text((rx + 22, ryw + 18), "추출값 정정 편집기 — 필드별 오류 안내", 15, T1)
text((rx + rw - 22, ryw + 20), "detail.tsx", 12, T3, anchor="ra")
text((rx + 22, ryw + 44), "400 응답의 amountStatusIssues를 토스트 한 줄이 아니라 편집기 안의 필드별 목록으로 보여 준다.", 12, T3)

# JSON block
jx, jy, jw, jh = rx + 22, ryw + 76, rw - 44, 168
d.rounded_rectangle([jx, jy, jx + jw, jy + jh], radius=10, fill="#faf9f6", outline=BORDER)
json_lines = [
    "{",
    '  "recipientDetails": [',
    '    { "name": "정상투자조합A", "investmentAmount": 10000000000 },',
    '    { "name": "보류투자조합", "investmentAmount": 7654321000, "amountStatus": "HELD" }',
    '  ],',
    '  "amountCandidates": [',
    '    { "index": 1, "name": "보류투자조합", "amountStatus": "HELD", "candidateAmount": 7654321000 }',
    "  ]",
    "}",
]
for i, line in enumerate(json_lines):
    col = "#3a3a37"
    if "7654321000, \"amountStatus\"" in line:
        # highlight bad fragment
        pre = '    { "name": "보류투자조합", '
        text((jx + 12, jy + 12 + i * 16), pre, 11.5, col, mono=True)
        x0 = jx + 12 + d.textlength(pre, font=f(11.5, True))
        bad = '"investmentAmount": 7654321000, "amountStatus": "HELD"'
        bw2 = d.textlength(bad, font=f(11.5, True))
        d.rectangle([x0, jy + 11 + i * 16, x0 + bw2, jy + 28 + i * 16], fill="#fde2df")
        text((x0, jy + 12 + i * 16), bad, 11.5, "#7a160f", mono=True)
    else:
        text((jx + 12, jy + 12 + i * 16), line, 11.5, col, mono=True)

# Error box
ex, ey, ew, eh = rx + 22, jy + jh + 16, rw - 44, 345
d.rounded_rectangle([ex, ey, ex + ew, ey + eh], radius=12, fill="#fff7f6", outline="#f0b8b3")
text((ex + 16, ey + 14), "저장하지 않았습니다 — 금액 상태 일관성 오류 3건", 13, RED)
issues = [
    "• recipientDetails[1](보류투자조합): amountStatus=HELD 행의 investmentAmount는",
    "   null이어야 합니다(현재 7654321000)",
    "• amountCandidates[0](보류투자조합): 물리 행 키(allocationRowKey)와 일치하는",
    "   recipientDetails 행이 없습니다 — 키 불일치를 index·이름으로 대체 연결하지 않습니다",
    "• recipientDetails[0](정상투자조합A): amountStatus가 있으나 대응하는 amountCandidates",
    "   근거가 없습니다",
]
for i, line in enumerate(issues):
    text((ex + 16, ey + 42 + i * 19), line, 12, T1)
d.line([ex + 16, ey + 160, ex + ew - 16, ey + 160], fill="#f0b8b3")
guide = [
    "안내: 금액 보류(HELD)·충돌(CONFLICT) 상태는 investmentAmount를 null로 두고 amountCandidates에",
    "같은 상태의 대응 후보 근거를 남깁니다. 행에 allocationRowKey가 있으면 키가 일치하는 행에만",
    "후보를 연결하세요. 저장 버튼은 그대로 두고(최종 거부는 서버가 한다), 거부된 400 응답을",
    "이 목록에 그대로 띄운다.",
]
for i, line in enumerate(guide):
    text((ex + 16, ey + 172 + i * 19), line, 12, T2)

text((rx + 22, ey + eh + 20), "※ 격리 사본(policy-iso) 컴포넌트·모델 변경: 관리자 tsc --noEmit 통과, 관리자 단위시험 347/348(기존 1건 실패 유지).", 11, T3)
text((rx + 22, ey + eh + 38), "   제품 저장소·기존 동결 골든은 수정하지 않았다(격리 시안).", 11, T3)

out = "/workspace/.tmp/d03_p2c/find07-admin-preview.png"
img.save(out)
print("saved", out)
