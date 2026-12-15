"""17·18번(1. 파이프라인) 장표를 6~9번과 같은 도식(종호 초안 방식)으로 다시 짬. 줄글은 발표 메모로 말함.

  17번: 입력 → 화면(Frontend) → 진한 서버(Backend: AI·코드·지식) → 업무 활용
  18번: 8단계 번호 단계(ㄹ자 흐름, AI 단계는 진하게·코드 단계는 흙색) + 아래 핵심 숫자 카드

사용: python rebuild_1718.py 원본.pptx 결과.pptx 아이콘폴더
  rebuild_69.py 의 도우미(text·box·arrow·num·pill)를 그대로 씀. 결과는 export_embed.ps1 로 다시 저장.
"""
import sys

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Emu

import rebuild_69 as R
from rebuild_69 import (CLAY, DARK, LINE, MUTED, SAGE, SAGE_L, TEXT, TEXT2, WALL, X0, arrow, box, clear, num, pill,
                        rgb, text)


def shape_arrow(s, kind, x, y, w, h):
    a = s.shapes.add_shape(kind, Emu(x), Emu(y), Emu(w), Emu(h))
    a.fill.solid()
    a.fill.fore_color.rgb = rgb(R.ARROW)
    a.line.fill.background()
    a.shadow.inherit = False
    return a


# ---------------------------------------------------------------- 17. 4계층 구조
def slide17(s):
    clear(s)
    pill(s, "화면은 보여 주기만, 판단·계산은 서버가")
    top, bot = 1820000, 5750000
    aw, g = 320000, 80000
    ws = [2100000, 2250000, 3050000]
    ws.append(WALL - sum(ws) - 3 * (aw + 2 * g))
    xs = [X0]
    for w in ws[:-1]:
        xs.append(xs[-1] + w + aw + 2 * g)
    heads = ["01  입력", "02  화면 (Frontend · React)", "03  서버 (Backend · FastAPI · GPU)", "04  업무 활용"]
    for x, w, hd in zip(xs, ws, heads):
        text(s, x, top - 330000, w, 230000, hd, 11, MUTED, True, "l")
    h = bot - top

    def chips(x, w, items, title=None, fill=SAGE_L, fg=TEXT2, card="FFFFFF", line=LINE):
        box(s, x, top, w, h, card, line, 140000)
        y0 = top + 200000
        if title:
            text(s, x + 200000, top + 200000, w - 400000, 500000, title, 15, TEXT, True, "l", "m")
            y0 = top + 850000
        ch = 620000
        gap = (bot - 200000 - y0 - 3 * ch) // 2
        for k, it in enumerate(items):
            yy = y0 + k * (ch + gap)
            box(s, x + 160000, yy, w - 320000, ch, fill, radius=100000)
            text(s, x + 300000, yy, w - 600000, ch, it, 12, fg, True, "l", "m")

    chips(xs[0], ws[0], ["영문 송장 (Invoice)", "영문 발주서 (PO)", "전자 PDF · 스캔 · 사진"], "비정형 무역 문서")
    chips(xs[1], ws[1], ["4단계 분석 상태 표시", "원문 위치 하이라이트 뷰어", "검산 경고 · 용어 뜻 팝업"], "보여 주기만")
    # 서버: 진한 상자 안에 AI·코드·지식 세 칸
    bx, bw = xs[2], ws[2]
    box(s, bx, top, bw, h, DARK, radius=140000)
    text(s, bx + 220000, top + 200000, bw - 440000, 500000, "판단 · 계산", 15, "FFFFFF", True, "l", "m")
    parts = [("AI", "AI 이해", "VLM 추출 · LLM 번역·해설", DARK),
             ("코드", "코드 통제", "금액 검산 · 숫자 검증", CLAY),
             ("지식", "지식 주입", "용어집 RAG · 규칙 매칭", DARK)]
    y0, ch = top + 850000, 860000
    gap = (bot - 200000 - y0 - 3 * ch) // 2
    for k, (tag, name, desc, col) in enumerate(parts):
        yy = y0 + k * (ch + gap)
        box(s, bx + 160000, yy, bw - 320000, ch, "6E7A66" if col == DARK else CLAY, radius=110000)
        tw = 560000 if len(tag) > 1 else 440000
        box(s, bx + 300000, yy + (ch - 280000) // 2, tw, 280000, "FFFFFF", radius=140000)
        text(s, bx + 300000, yy + (ch - 280000) // 2, tw, 280000, tag, 10.5, col, True, "c", "m")
        tx = bx + 300000 + tw + 180000
        text(s, tx, yy + 130000, bx + bw - tx - 200000, 320000, name, 14, "FFFFFF", True, "l", "m")
        text(s, tx, yy + 450000, bx + bw - tx - 200000, 280000, desc, 10.5, "E6E9E0" if col == DARK else "F6F0EA", False, "l", "m")
    chips(xs[3], ws[3], ["쉬운 해설 · 표준 거래표", "재무·구매·물류 할 일", "보관함 · 송금 메일 (MCP)"], "결과 활용")
    for i in range(3):
        arrow(s, xs[i] + ws[i] + g, (top + bot) // 2 - 150000, aw)


# ---------------------------------------------------------------- 18. 8단계 처리
def slide18(s):
    clear(s)
    pill(s, "평균 11.2초 · 목표 30초 대비 약 63% 단축")
    steps = [("입력 · PDF 변환", "ingest.py", None, None), ("이미지 선명도 검사", "quality.py", None, None),
             ("VLM 필드 추출", "extraction.py", "AI", "8.0s"), ("코드 검산 · 보안 방어", "validation.py", "코드", None),
             ("키워드 RAG 검색", "retrieval.py", None, None), ("용어 고정 번역", "translation.py", "AI", "0.3s"),
             ("해설 · 체크리스트 생성", "generation.py", "AI", None), ("반환 · 보관 · 메일 발송", "app.py · DB · MCP", None, None)]
    aw, g = 380000, 90000
    bw = (WALL - 3 * (aw + 2 * g)) // 4
    bh = 1050000
    rows = [1500000, 1500000 + bh + 380000]
    for i, (name, file, kind, sec) in enumerate(steps):
        r = i // 4
        c = i % 4 if r == 0 else 3 - i % 4         # 둘째 줄은 오른쪽에서 왼쪽 (ㄹ자)
        x = X0 + c * (bw + aw + 2 * g)
        y = rows[r]
        fill, fg, sub = ("FFFFFF", TEXT, MUTED)
        if kind == "AI":
            fill, fg, sub = DARK, "FFFFFF", "E6E9E0"
        elif kind == "코드":
            fill, fg, sub = CLAY, "FFFFFF", "F6F0EA"
        box(s, x, y, bw, bh, fill, LINE if fill == "FFFFFF" else None, 130000)
        num(s, x + 360000, y + 330000, i + 1, d=360000, fill="FFFFFF" if kind else SAGE)
        if kind:
            s.shapes[-1].text_frame.paragraphs[0].runs[0].font.color.rgb = rgb(fill)
        if kind:  # 오른쪽 위 꼬리표: 종류(AI·코드)와 걸린 시간
            tag = f"{kind} · {sec}" if sec else kind
            tw = 960000 if sec else 640000
            box(s, x + bw - tw - 180000, y + 180000, tw, 300000, "FFFFFF", radius=150000)
            text(s, x + bw - tw - 180000, y + 180000, tw, 300000, tag, 10.5, fill, True, "c", "m")
        text(s, x + 220000, y + 580000, bw - 360000, 280000, name, 13.5, fg, True, "l", "m")
        text(s, x + 220000, y + 830000, bw - 360000, 180000, file, 9.5, sub, False, "l", "m")
        # 화살표
        if i in (0, 1, 2):
            arrow(s, x + bw + g, y + (bh - 300000) // 2, aw)
        elif i in (4, 5, 6):
            shape_arrow(s, MSO_SHAPE.LEFT_ARROW, x - g - aw, y + (bh - 300000) // 2, aw, 300000)
        elif i == 3:
            shape_arrow(s, MSO_SHAPE.DOWN_ARROW, x + bw // 2 - 150000, y + bh + 40000, 300000, 300000)
    # 아래: 핵심 숫자 카드 (마지막은 진하게)
    cards = [("11.2초", "평균 처리 시간 (목표 30초)"), ("8.0초", "VLM 필드 추출"),
             ("0.3초", "용어 고정 번역"), ("1개 × 2회", "A.X 4.0 하나로 번역·해설 (Temp 0)")]
    cy, chh = rows[1] + bh + 350000, 1250000
    cw = (WALL - 3 * 228600) // 4
    for k, (big, cap) in enumerate(cards):
        x = X0 + k * (cw + 228600)
        last = k == 3
        box(s, x, cy, cw, chh, DARK if last else "FFFFFF", None if last else LINE, 130000)
        text(s, x + 260000, cy + 200000, cw - 400000, 560000, big, 26, "FFFFFF" if last else SAGE, True, "l", "m")
        text(s, x + 260000, cy + 800000, cw - 400000, 280000, cap, 11, "E6E9E0" if last else MUTED, False, "l", "m")


def main(src, dst, icon_dir):
    R.ICON = icon_dir
    prs = Presentation(src)
    sl = prs.slides
    for n, head in {17: "입력·표현(Frontend)", 18: "단일 업로드 요청을"}.items():
        assert any(sh.has_text_frame and sh.text_frame.text.startswith(head) for sh in sl[n - 1].shapes), (n, head)
    slide17(sl[16])
    slide18(sl[17])
    prs.save(dst)
    print("저장:", dst)


if __name__ == "__main__":
    main(*sys.argv[1:4])
