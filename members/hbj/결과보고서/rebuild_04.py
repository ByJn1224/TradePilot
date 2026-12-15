"""4번 장(서비스 한눈에 보기)을 '영문 송장 → 한글 결과 3가지' 화면 예시로 다시 짬.

  왼쪽: 가짜 영문 송장(Atlas Cycles, 기존 예시와 같은 숫자)
  오른쪽 위: 1. 쉬운 한글 해설 (점선 밑줄 용어 + 뜻 말풍선, 실제 화면처럼)
  오른쪽 아래: 2. 거래정보(실제 결과 화면 '거래정보' 탭 구성: 상태 칩 · 문서 정보 · 당사자 · 결제 조건 · 금액)
             3. 부서별 할 일(체크박스 · 부서 · 기한)
  발표 메모는 그대로 둔다.

사용: python rebuild_04.py 원본.pptx 결과.pptx   (그 뒤 export_embed.ps1 로 다시 저장)
"""
import sys

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE

from rebuild_69 import (CLAY, CLAY_T, LINE, MUTED, SAGE, SAGE_D, SAGE_L, SAGE_T, TEXT, TEXT2, WALL, X0, arrow, box,
                        clear, text)

W = "FFFFFF"
TOP, BOT = 1760000, 6100000


def tag(s, x, y, label, fill, fg, size=8.5, h=220000, right=False):
    """작은 알약 꼬리표. right=True 면 x 가 오른쪽 끝."""
    w = int(len(label) * size * 11000) + 180000
    if right:
        x -= w
    box(s, x, y, w, h, fill, radius=h // 2)
    text(s, x, y, w, h, label, size, fg, True, "c", "m")
    return w


def card_head(s, x, y, w, title, color=SAGE, aside=None):
    text(s, x + 200000, y + 150000, w - 400000, 260000, title, 13, color, True, "l", "m")
    if aside:
        tag(s, x + w - 200000, y + 170000, aside, SAGE_L, SAGE_D, right=True)


def hline(s, x, y, w, col=LINE, h=9525):
    box(s, x, y, w, h, col, shape=MSO_SHAPE.RECTANGLE)


# ---------------------------------------------------------------- 왼쪽: 영문 송장
def invoice(s, x, y, w, h):
    box(s, x, y, w, h, W, LINE, 120000)
    p = 220000
    ix, iw = x + p, w - 2 * p
    text(s, ix, y + 220000, iw, 230000, "ATLAS CYCLES LTD", 12, TEXT, True, "l", "m")
    text(s, ix, y + 450000, iw, 170000, "Manchester, United Kingdom", 8, MUTED, False, "l", "m")
    text(s, ix, y + 230000, iw, 300000, "INVOICE", 16, TEXT, True, "r", "m")
    hline(s, ix, y + 720000, iw, SAGE_D, 19050)
    # 받는 곳 · 문서 정보
    my = y + 840000
    text(s, ix, my, iw // 2, 150000, "BILL TO", 7.5, MUTED, True, "l", "m")
    text(s, ix, my + 170000, iw // 2, 180000, "Hanbit Bike Co.", 9.5, TEXT, True, "l", "m")
    text(s, ix, my + 360000, iw // 2, 160000, "Busan, Korea", 8, TEXT2, False, "l", "m")
    meta = [("Invoice No", "INV-26-1204"), ("Date", "04 Dec 2026"), ("Due", "03 Jan 2027"), ("Terms", "Net 30")]
    mx = ix + iw // 2
    for k, (lab, val) in enumerate(meta):
        yy = my + k * 165000
        text(s, mx, yy, iw // 4, 160000, lab, 7.5, MUTED, False, "l", "m")
        text(s, mx + iw // 4 - 100000, yy, iw // 4 + 100000, 160000, val, 8, TEXT, True, "r", "m")
    # 품목 표
    ty = my + 780000
    rh = 270000
    c1, c2 = int(iw * 0.58), int(iw * 0.14)
    box(s, ix, ty, iw, rh, SAGE_D, shape=MSO_SHAPE.RECTANGLE)
    for lab, cx, cw, al in [("DESCRIPTION", ix + 90000, c1, "l"), ("QTY", ix + c1, c2, "c"), ("AMOUNT", ix + c1 + c2, iw - c1 - c2 - 90000, "r")]:
        text(s, cx, ty, cw, rh, lab, 7.5, W, True, al, "m")
    rows = [("Touring Bike TR-900", "11", "11,319.54", TEXT2), ("Alloy Pedals PD-220 (+3 items)", "16", "1,252.10", TEXT2),
            ("Discount / Freight / VAT", "-", "3,120.29", MUTED)]
    for k, (d, q, a, col) in enumerate(rows):
        yy = ty + rh * (k + 1)
        if k % 2:
            box(s, ix, yy, iw, rh, "F7F7F4", shape=MSO_SHAPE.RECTANGLE)
        hline(s, ix, yy + rh - 9525, iw)
        text(s, ix + 90000, yy, c1, rh, d, 8, col, False, "l", "m")
        text(s, ix + c1, yy, c2, rh, q, 8, col, False, "c", "m")
        text(s, ix + c1 + c2, yy, iw - c1 - c2 - 90000, rh, a, 8, col, False, "r", "m")
    # 합계 · 은행
    yy = ty + rh * 4 + 120000
    hline(s, ix, yy, iw, TEXT, 19050)
    text(s, ix, yy + 90000, iw, 280000, "", 11, align="r", anchor="m",
         runs=[("Total  ", MUTED, True), ("15,691.93 GBP", TEXT, True)])
    by = yy + 520000
    text(s, ix, by, iw, 150000, "PAYMENT", 7.5, MUTED, True, "l", "m")
    text(s, ix, by + 170000, iw, 170000, "Bank: NatWest, London", 8.5, TEXT, True, "l", "m")
    text(s, ix, by + 350000, iw, 170000, "Please pay within 30 days of the invoice date.", 7.5, TEXT2, False, "l", "m")


# ---------------------------------------------------------------- 1. 쉬운 한글 해설
def explain(s, x, y, w, h):
    box(s, x, y, w, h, W, LINE, 120000)
    card_head(s, x, y, w, "1. 쉬운 한글 해설", aside="AI 작성")
    tw = w - 2700000
    tb = text(s, x + 200000, y + 440000, tw, 420000, "", 10.5, align="l", anchor="t",
              runs=[("영국 Atlas Cycles가 자전거 11대 등을 판매한 송장이에요. 결제 조건은 ", TEXT2, False),
                    ("30일 이내 지급(Net 30)", SAGE_D, True),
                    ("이라 2027.01.03까지 15,691.93 GBP를 보내야 해요.", TEXT2, False)])
    tb.text_frame.paragraphs[0].runs[1]._r.get_or_add_rPr().set("u", "dotted")
    # 용어 뜻 말풍선
    bx, bw = x + w - 2350000, 2150000
    box(s, bx, y + 400000, bw, 440000, SAGE_L, radius=90000)
    text(s, bx + 150000, y + 430000, bw - 300000, 200000, "", 8.5, align="l", anchor="m",
         runs=[("Net 30", SAGE_D, True), ("  · 무역 용어집", MUTED, False)])
    text(s, bx + 150000, y + 620000, bw - 300000, 200000, "송장 날짜부터 30일 안에 대금 지급", 8.5, TEXT2, False, "l", "m")


# ---------------------------------------------------------------- 2. 거래정보
def field(s, x, y, w, lab, val, sub=None, val_col=TEXT):
    text(s, x, y, w, 150000, lab, 7.5, MUTED, False, "l", "m")
    text(s, x, y + 150000, w, 190000, val, 9.5, val_col, True, "l", "m")
    if sub:
        text(s, x, y + 340000, w, 140000, sub, 7.5, MUTED, False, "l", "m")


def trade_info(s, x, y, w, h):
    box(s, x, y, w, h, W, SAGE, 120000, lw=19050)
    card_head(s, x, y, w, "2. 표준화된 무역 거래 정보", aside="거래정보")
    ix, iw = x + 200000, w - 400000
    cx = ix
    for lab, fill, fg in [("✓ 문서에서 읽은 칸 14", SAGE_L, SAGE_D), ("✓ 총액 검산 일치", SAGE_L, SAGE_D), ("AI 번역 2", CLAY_T, CLAY)]:
        cx += tag(s, cx, y + 470000, lab, fill, fg, 8) + 70000
    groups = [
        ("문서 정보", [("송장 번호", "INV-26-1204", None), ("발행일", "2026.12.04", None), ("통화", "영국 파운드(GBP)", None)]),
        ("당사자", [("발행자", "Atlas Cycles Ltd", "영국 · Manchester"), ("청구처", "Hanbit Bike Co.", "한국 · 부산"), None]),
        ("결제 조건", [("결제 기한", "2027.01.03", None), ("결제 조건", "30일 이내 지급", "Net 30"), ("입금 은행", "NatWest", "London")]),
    ]
    gy = y + 760000
    col_w = iw // 3
    for title, fields in groups:
        hline(s, ix, gy, iw)
        text(s, ix, gy + 50000, iw, 160000, title, 8, SAGE, True, "l", "m")
        for k, f in enumerate(fields):
            if f:
                field(s, ix + k * col_w, gy + 220000, col_w - 60000, *f)
        gy += 700000
    # 금액 줄
    box(s, ix, gy + 20000, iw, 300000, SAGE_L, radius=60000)
    text(s, ix + 130000, gy + 20000, iw // 2, 300000, "품목 5개 · 총액", 9, TEXT2, True, "l", "m")
    text(s, ix + iw // 2, gy + 20000, iw // 2 - 130000, 300000, "", 10.5, align="r", anchor="m",
         runs=[("15,691.93 GBP", TEXT, True), ("  ✓ 계산 일치", SAGE, True)])


# ---------------------------------------------------------------- 3. 부서별 할 일
def todos(s, x, y, w, h):
    box(s, x, y, w, h, W, LINE, 120000)
    card_head(s, x, y, w, "3. 부서별 할 일", color=CLAY)
    ix, iw = x + 200000, w - 400000
    text(s, ix, y + 480000, iw, 180000, "", 8.5, align="l", anchor="m", runs=[("3개 중 0개 완료", TEXT2, True)])
    box(s, ix, y + 700000, iw, 60000, SAGE_T, radius=30000)
    items = [("15,691.93 GBP 송금하기", "재무", "01.03까지", True), ("입고 일정 잡기", "물류", "선적 후", False),
             ("품목·수량 대조하기", "구매", "입고 시", False)]
    iy = y + 900000
    ih, g = 700000, 110000
    for title, dept, due, hot in items:
        box(s, ix, iy, iw, ih, CLAY_T if hot else "F7F7F4", radius=80000)
        box(s, ix + 130000, iy + 140000, 170000, 170000, W, CLAY if hot else MUTED, 30000, lw=12700)
        text(s, ix + 400000, iy + 110000, iw - 480000, 230000, title, 9.5, TEXT, True, "l", "m")
        tw = tag(s, ix + 400000, iy + 390000, dept, CLAY if hot else SAGE, W, 7.5, 190000)
        text(s, ix + 400000 + tw + 90000, iy + 390000, iw - tw - 600000, 190000, due, 8, CLAY if hot else MUTED, hot, "l", "m")
        iy += ih + g


def slide4(s):
    clear(s, keep_text=("프로젝트 개요 ·",))
    lw = 3600000
    text(s, X0, TOP - 300000, lw, 220000, "입력 · 영문 송장 (PDF / 스캔 / 사진)", 10.5, MUTED, True, "l", "m")
    invoice(s, X0, TOP, lw, BOT - TOP)
    ax = X0 + lw + 110000
    arrow(s, ax, (TOP + BOT) // 2 - 160000, 380000, 320000)
    rx = ax + 380000 + 110000
    rw = X0 + WALL - rx
    text(s, rx, TOP - 300000, rw, 220000, "출력 · 사내 서버에서 만든 한글 결과 3가지", 10.5, MUTED, True, "l", "m")
    eh = 920000
    explain(s, rx, TOP, rw, eh)
    y2 = TOP + eh + 120000
    iw = 4050000
    trade_info(s, rx, y2, iw, BOT - y2)
    todos(s, rx + iw + 130000, y2, rw - iw - 130000, BOT - y2)


def main(src, dst):
    prs = Presentation(src)
    s = prs.slides[3]
    assert any(sh.has_text_frame and sh.text_frame.text.startswith("영문 무역 서류 한 장으로") for sh in s.shapes)
    slide4(s)
    prs.save(dst)
    print("저장:", dst)


if __name__ == "__main__":
    main(*sys.argv[1:3])
