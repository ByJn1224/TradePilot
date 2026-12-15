"""6~9번 장표를 '표 안 줄글' 대신 도식(박스→화살표→강조 박스, 번호 단계, 짝 맞춤 줄)으로 다시 짬.
줄글은 발표 메모로 말함. 도식 방식은 종호 초안(members/jongho/TradePilot_20-44장_구현과정.pptx)을 참고.

사용: python rebuild_69.py 원본.pptx 결과.pptx 아이콘폴더
  아이콘폴더 안에 sage/ clay/ white/ (icons.py 로 색별로 만든 PNG)
  결과 pptx 는 export_embed.ps1 로 다시 저장해야 Pretendard 가 파일에 들어감
"""
import os
import sys

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Pt

FONT = "Pretendard"
SAGE, SAGE_D, SAGE_T, SAGE_L = "66735E", "56614F", "E6E9E0", "EFF1EA"
CLAY, CLAY_T = "A0613F", "F6F0EA"
TEXT, TEXT2, MUTED, LINE = "333333", "4A4A4A", "7A7A75", "DEDED8"
X0, WALL = 609600, 10972800  # 본문 왼쪽 끝, 본문 폭
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
ICON = ""


def rgb(h):
    return RGBColor.from_string(h)


def clear(slide, keep_text=("프로젝트 개요 ·",), keep=()):
    """제목·소제목·제목 아래 선·쪽 번호만 남기고 지움."""
    for sh in list(slide.shapes):
        t = sh.text_frame.text if sh.has_text_frame else ""
        if sh.is_placeholder or any(t.startswith(k) for k in keep_text) or sh.shape_id in keep:
            continue
        if sh.name == "Rectangle 1" and sh.height < 20000:
            continue
        if sh.has_text_frame and sh.top < 1100000:  # 큰 제목
            continue
        sh._element.getparent().remove(sh._element)


def text(slide, x, y, w, h, s, size, color=TEXT, bold=False, align="c", anchor="t", runs=None):
    tb = slide.shapes.add_textbox(Emu(x), Emu(y), Emu(w), Emu(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    lines = [runs] if runs else [[(ln, color, bold)] for ln in s.split("\n")]  # \n 은 정해 둔 줄바꿈
    for k, line in enumerate(lines):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = {"c": PP_ALIGN.CENTER, "l": PP_ALIGN.LEFT, "r": PP_ALIGN.RIGHT}[align]
        for part, col, b in line:
            r = p.add_run()
            r.text = part
            f = r.font
            f.size, f.bold, f.name = Pt(size), b, FONT
            f.color.rgb = rgb(col)
            rpr = r._r.get_or_add_rPr()
            ea = etree.SubElement(rpr, f"{{{A}}}ea")
            ea.set("typeface", FONT)
    return tb


def box(slide, x, y, w, h, fill, line=None, radius=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, lw=9525):
    sp = slide.shapes.add_shape(shape, Emu(x), Emu(y), Emu(w), Emu(h))
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sp.adjustments[0] = min(0.5, radius / min(w, h))
    sp.fill.solid()
    sp.fill.fore_color.rgb = rgb(fill)
    if line:
        sp.line.color.rgb = rgb(line)
        sp.line.width = Emu(lw)
    else:
        sp.line.fill.background()
    sp.shadow.inherit = False
    if sp.has_text_frame:
        sp.text_frame.text = ""
    return sp


def icon(slide, name, color, cx, cy, size, bg=None, bg_size=None):
    circ = None
    if bg:
        d = bg_size or int(size * 1.6)
        circ = box(slide, cx - d // 2, cy - d // 2, d, d, bg, shape=MSO_SHAPE.OVAL)
    pic = slide.shapes.add_picture(os.path.join(ICON, color, name + ".png"), Emu(cx - size // 2), Emu(cy - size // 2),
                                   Emu(size), Emu(size))
    return circ, pic


def nm(sh, name):
    """모핑 전환이 6·7번에서 같은 도형으로 짝짓도록 '!!이름'을 붙임."""
    sh.name = "!!" + name
    return sh


def cols(n, gap, x=X0, w=WALL):
    cw = (w - gap * (n - 1)) // n
    return [(x + i * (cw + gap), cw) for i in range(n)]


# ---------------------------------------------------------------- 종호 초안(20~44장)의 도식 방식
# 박스 → 굵은 화살표 → 진한 강조 박스, 번호 원 단계, 왼쪽 → 오른쪽 짝 맞춤 줄. 색은 이 덱의 세이지로.
ARROW = "BFC4B6"   # 굵은 화살표 색
DARK = SAGE_D      # 강조 박스 (종호 초안의 남색 자리)


def arrow(s, x, y, w=420000, h=300000, name=None):
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Emu(x), Emu(y), Emu(w), Emu(h))
    a.fill.solid()
    a.fill.fore_color.rgb = rgb(ARROW)
    a.line.fill.background()
    a.shadow.inherit = False
    if name:
        nm(a, name)
    return a


def num(s, cx, cy, n, d=380000, fill=SAGE, name=None):
    c = box(s, cx - d // 2, cy - d // 2, d, d, fill, shape=MSO_SHAPE.OVAL)
    t = text(s, cx - d // 2, cy - d // 2, d, d, str(n), 12, "FFFFFF", True, "c", "m")
    if name:
        nm(c, name + "_o")
        nm(t, name + "_n")


def pill(s, msg, name="pill"):
    """오른쪽 위 핵심 문구 알약 (종호 초안처럼). 제목이 길어 소제목 줄 오른쪽에 둠."""
    w = 3600000
    x = X0 + WALL - w
    nm(box(s, x, 300000, w, 380000, "FFFFFF", LINE, 190000), name)
    nm(text(s, x, 300000, w, 380000, msg, 11.5, SAGE, True, "c", "m"), name + "_t")


# ---------------------------------------------------------------- 6·7. 문제 정의 → 해결 방안 (모핑)
# 같은 4줄(난제)을 같은 자리·같은 '!!이름'으로 두고 7번에 모핑 전환을 건다.
# 넘어갈 때: 6번의 흙색 '한계' 상자가 줄어들며 진한 '적용 기술' 상자로 바뀌고, 오른쪽에 화살표와 '검증 결과'가 나타남.
PROB = ["비정형 양식 차이", "전문 용어 해석", "상황별 맥락 판단", "정산 정확성 · 보안"]
ROW_Y, ROW_H, ROW_G = 1820000, 860000, 150000
C1_W, GAP, AR_W = 3000000, 90000, 0  # 줄마다 화살표는 두지 않음(반복돼 어수선) → 열 사이는 좁은 틈만
C2_X = X0 + C1_W + GAP + AR_W + GAP


def header_same(s):
    """제목·소제목·선 자리를 6번과 똑같이 맞추고 이름을 붙임 (넘어갈 때 흔들리지 않게)."""
    for sh in s.shapes:
        t = sh.text_frame.text if sh.has_text_frame else ""
        if t.startswith("프로젝트 개요 ·"):
            sh.top = Emu(381000)
            nm(sh, "sub")
        elif sh.has_text_frame and sh.top < 1100000 and t:
            sh.top = Emu(666750)
            nm(sh, "title")
        elif sh.name == "Rectangle 1" and sh.height < 20000:
            sh.top = Emu(1219200)
            nm(sh, "rule")


def row_y(i):
    return ROW_Y + i * (ROW_H + ROW_G)


HEAD_PT = 13  # 상자 위 열 제목 글자 크기 (6·7·9번 같게)


def col_head(s, x, w, label, name, lead=False):
    """열 제목. lead=True 면 앞에 작은 화살표(→)로 흐름만 한 번 보여 줌."""
    runs = ([("→  ", "A6A8A0", True)] if lead else []) + [(label, MUTED, True)]
    nm(text(s, x, ROW_Y - 360000, w, 260000, "", HEAD_PT, align="l", runs=runs), name)


def prob_cell(s, i):
    y = row_y(i)
    nm(box(s, X0, y, C1_W, ROW_H, "FFFFFF", LINE, 120000), f"r{i}_box")
    num(s, X0 + 380000, y + ROW_H // 2, i + 1, name=f"r{i}_num")
    nm(text(s, X0 + 720000, y, C1_W - 820000, ROW_H, PROB[i], 16, TEXT, True, "l", "m"), f"r{i}_prob")


def slide6(s):
    scope = [sh for sh in s.shapes if sh.has_text_frame and (sh.text_frame.text.startswith(("대상 범위", "처리:", "제외:")))]
    bar = [sh for sh in s.shapes if sh.name.startswith("Rounded") and abs(sh.top - 2352675) < 5000]
    clear(s, keep={sh.shape_id for sh in scope + bar})
    header_same(s)
    # 대상 범위 줄은 아래 띠로 (종호 초안의 아래 요약 띠 자리)
    by = row_y(4) + 60000
    for sh in scope:
        sh.top = sh.top + (by + (430000 - 428625) // 2) - 2352675
    bar[0].top = Emu(by)
    bar[0].fill.solid()
    bar[0].fill.fore_color.rgb = rgb(SAGE_L)
    bar[0].line.fill.background()
    nm(bar[0], "strip")
    pill(s, "기존 방식으로는 풀리지 않는 4가지")
    col_head(s, X0, C1_W, "무역 난제", "h1")
    col_head(s, C2_X, 3000000, "기존 방식의 한계", "h2", lead=True)
    limits = ["고정 규칙·단순 OCR은 누락·오인식", "매번 검색, 일반 번역기는 문맥 무시",
              "고정 체크리스트는 문서 성격 판단 불가", "생성 AI는 숫자 변조, 클라우드는 기밀 반출"]
    w2 = X0 + WALL - C2_X
    for i in range(4):
        y = row_y(i)
        prob_cell(s, i)
        nm(box(s, C2_X, y, w2, ROW_H, CLAY_T, radius=120000), f"r{i}_tech")
        _, mark = icon(s, "cross", "clay", C2_X + 380000, y + ROW_H // 2, 260000)
        nm(mark, f"r{i}_x")
        nm(text(s, C2_X + 700000, y, w2 - 900000, ROW_H, limits[i], 15, CLAY, True, "l", "m"), f"r{i}_techt")


def slide7(s):
    clear(s)
    header_same(s)
    pill(s, "난제마다 맞춤 기술 + 정량 검증")
    tech = [("AI", "VLM 파인튜닝", "Qwen2.5-VL-7B · 5,000건 학습"),
            ("AI", "용어집 RAG + A.X 4.0", "관세청·Incoterms 용어 고정 후 번역"),
            ("AI", "LLM 해설 + 대응 규칙 60개", "사실 목록 기반 해설·부서별 할 일"),
            ("코드", "코드 검산 + 사내 4bit GPU", "총액 재계산 · 숫자 바뀌면 재생성")]
    res = [("80.5% → 98.4%", "신규 양식 정확도"), ("100%", "무역 용어 적중률 (1,090건)"),
           ("95.1%", "해설·체크리스트 팀원 평가"), ("52 / 52", "금액 오류 탐지 · 숫자 보존 100%")]
    w2 = 4300000
    x3 = C2_X + w2 + GAP + AR_W + GAP
    w3 = X0 + WALL - x3
    col_head(s, X0, C1_W, "무역 난제", "h1")
    col_head(s, C2_X, w2, "적용 기술", "h2", lead=True)
    col_head(s, x3, w3, "검증 결과", "h3", lead=True)
    for i in range(4):
        y = row_y(i)
        code = tech[i][0] == "코드"
        fill = CLAY if code else DARK
        prob_cell(s, i)
        nm(box(s, C2_X, y, w2, ROW_H, fill, radius=120000), f"r{i}_tech")
        tag_w = 560000 if code else 440000
        box(s, C2_X + 220000, y + (ROW_H - 280000) // 2, tag_w, 280000, "FFFFFF", radius=140000)
        text(s, C2_X + 220000, y + (ROW_H - 280000) // 2, tag_w, 280000, tech[i][0], 10.5, fill, True, "c", "m")
        tx = C2_X + 220000 + tag_w + 200000
        nm(text(s, tx, y + 150000, C2_X + w2 - tx - 150000, 320000, tech[i][1], 15, "FFFFFF", True, "l", "m"), f"r{i}_techt")
        text(s, tx, y + 470000, C2_X + w2 - tx - 150000, 250000, tech[i][2], 10.5, "E6E9E0" if not code else "F6F0EA", False, "l", "m")
        box(s, x3, y, w3, ROW_H, "FFFFFF", LINE, 120000)
        text(s, x3, y + 110000, w3, 420000, res[i][0], 20 if len(res[i][0]) < 8 else 17, CLAY if code else SAGE, True, "c", "m")
        text(s, x3 + 80000, y + 530000, w3 - 160000, 240000, res[i][1], 10, MUTED, False, "c", "m")


# ---------------------------------------------------------------- 8. 핵심 기능(번호 단계) · 교육 연관(짝 맞춤 줄)
def slide8(s):
    clear(s)
    header_same(s)
    pill(s, "교육 4개 영역 → 기능 4개로 구현")
    fr = [("FR-01", "필드 추출", "JSON 파싱 오류 0건"),
          ("FR-02", "데이터 검증", "금액 오류 52/52 탐지"),
          ("FR-03", "번역 · 구조화", "숫자 보존율 100%"),
          ("FR-04", "해설 · 체크리스트", "적절성 평가 95.1%")]
    y, h = 1480000, 1500000
    aw, g = 0, 90000  # 번호 원이 순서를 보여 주므로 화살표 없음
    bw = (WALL - 3 * (aw + 2 * g)) // 4
    for i, (code, title, metric) in enumerate(fr):
        x = X0 + i * (bw + aw + 2 * g)
        last = i == 3
        fill, fg, sub = (DARK, "FFFFFF", "E6E9E0") if last else ("FFFFFF", TEXT, SAGE)
        box(s, x, y, bw, h, fill, None if last else LINE, 140000)
        num(s, x + 400000, y + 400000, i + 1, fill="FFFFFF" if last else SAGE)
        if last:  # 흰 원 위 숫자는 진한 색
            s.shapes[-1].text_frame.paragraphs[0].runs[0].font.color.rgb = rgb(DARK)
        text(s, x + 700000, y + 290000, bw - 800000, 230000, code, 10.5, "E6E9E0" if last else CLAY, True, "l", "m")
        text(s, x + 230000, y + 720000, bw - 400000, 330000, title, 16, fg, True, "l", "m")
        text(s, x + 230000, y + 1080000, bw - 400000, 260000, metric, 11.5, sub, True, "l", "m")
    # 아래: 교육 → 실전 적용 짝 맞춤 줄
    text(s, X0, 3230000, WALL, 260000, "", 12, align="l",
         runs=[("K-Digital Training 훈련 내용", SAGE, True), ("   →   TradePilot 실전 적용", TEXT2, True)])
    edu = [("컴퓨터 비전 · 멀티모달", "Qwen2.5-VL-7B 파인튜닝 · 4bit 양자화 온프레미스 서비스"),
           ("자연어 처리 · LLM", "A.X 4.0 Light 프롬프트 · 출력 숫자·주어 자동 검사기"),
           ("RAG · 데이터 엔지니어링", "관세청·Incoterms 용어집 검색 · 합성 발주서 · 누수 없는 평가셋"),
           ("서비스 · MLOps 배포", "FastAPI · React 원문 대조 뷰어 · MCP 메일 · Docker Compose")]
    ry, rh, rg = 3600000, 520000, 110000
    lw = 3000000
    rx = X0 + lw + GAP + AR_W + GAP
    for i, (area, use) in enumerate(edu):
        yy = ry + i * (rh + rg)
        box(s, X0, yy, lw, rh, "FFFFFF", LINE, 100000)
        text(s, X0 + 250000, yy, lw - 300000, rh, area, 13, TEXT, True, "l", "m")
        box(s, rx, yy, X0 + WALL - rx, rh, SAGE_L, radius=100000)
        text(s, rx + 280000, yy, X0 + WALL - rx - 400000, rh, use, 12.5, SAGE_D, True, "l", "m")


# ---------------------------------------------------------------- 9. 차별화 (기존 → TradePilot → 강점)
def slide9(s):
    clear(s)
    header_same(s)
    pill(s, "부분 기능 서비스 → 전 과정 통합")
    comp = [("Affinda", "문서 필드 추출 · ERP 연동", "무역 해설 · 할 일 없음"),
            ("Adobe Acrobat AI", "범용 PDF 요약 · 질의응답", "용어집·검산 없음 · 외부 클라우드"),
            ("n8n 인보이스 템플릿", "메일 첨부 필드 자동 추출", "직접 구성 필요 · 무역 해설 없음")]
    top, bot = 1820000, 5750000
    lw = 3500000
    text(s, X0, top - 360000, lw, 260000, "기존 서비스", HEAD_PT, MUTED, True, "l")
    ch, cg = 1180000, (bot - top - 3 * 1180000) // 2
    for i, (name, offer, gap) in enumerate(comp):
        y = top + i * (ch + cg)
        box(s, X0, y, lw, ch, "FFFFFF", LINE, 120000)
        text(s, X0 + 250000, y + 150000, lw - 400000, 300000, name, 14.5, TEXT, True, "l", "m")
        text(s, X0 + 250000, y + 470000, lw - 400000, 250000, offer, 11, TEXT2, False, "l", "m")
        icon(s, "cross", "clay", X0 + 250000 + 90000, y + 880000, 170000)
        text(s, X0 + 250000 + 250000, y + 760000, lw - 650000, 250000, gap, 11, CLAY, True, "l", "m")
    cx = X0 + lw + GAP + AR_W + GAP
    cw = 3000000
    box(s, cx, top, cw, bot - top, DARK, radius=160000)
    text(s, cx, top + 1200000, cw, 500000, "TradePilot", 22, "FFFFFF", True, "c", "m")
    text(s, cx + 150000, top + 1800000, cw - 300000, 700000, "추출 → 검산 → 해설 → 할 일\n사내 서버에서 한 흐름으로", 11.5, "E6E9E0", False, "c", "m")
    sx = cx + cw + GAP + AR_W + GAP
    sw = X0 + WALL - sx
    feats = [("무역 문서 특화 VLM", "5,000건 학습 Qwen2.5-VL"), ("코드 기반 금액 검산", "품목·세금·총액 재계산"),
             ("용어집 고정 번역", "용어는 용어집대로 · 숫자는 원문대로"), ("사내 단독 서버 운영", "외부 API 없이 사내 GPU")]
    text(s, sx, top - 360000, sw, 260000, "TradePilot만의 강점", HEAD_PT, MUTED, True, "l")
    fh, fg_ = 860000, (bot - top - 4 * 860000) // 3
    for i, (title, desc) in enumerate(feats):
        y = top + i * (fh + fg_)
        box(s, sx, y, sw, fh, SAGE_L, radius=110000)
        icon(s, "check", "sage", sx + 330000, y + fh // 2, 260000)
        text(s, sx + 620000, y + 140000, sw - 700000, 320000, title, 13.5, SAGE_D, True, "l", "m")
        text(s, sx + 620000, y + 470000, sw - 700000, 250000, desc, 10.5, TEXT2, False, "l", "m")


def morph(slide):
    """이 장으로 들어올 때 모핑 전환 (모핑이 없는 PowerPoint 는 페이드)."""
    el = slide._element
    for old in el.findall("{http://schemas.openxmlformats.org/presentationml/2006/main}transition"):
        el.remove(old)
    xml = ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
           '<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
           '<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
           'xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" spd="fast" p14:dur="700">'
           '<p159:morph option="byObject"/></p:transition></mc:Choice>'
           '<mc:Fallback><p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="slow">'
           '<p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
    node = etree.fromstring(xml)
    # 순서: cSld, clrMapOvr 다음, timing 앞
    after = el.find("{http://schemas.openxmlformats.org/presentationml/2006/main}clrMapOvr")
    if after is None:
        after = el.find("{http://schemas.openxmlformats.org/presentationml/2006/main}cSld")
    after.addnext(node)


def main(src, dst, icon_dir):
    global ICON
    ICON = icon_dir
    prs = Presentation(src)
    sl = prs.slides
    expect = {6: "무역 서류 자동화의 4대 난제", 7: "이해는 AI에게", 8: "구현한 핵심 기능 4가지", 9: "추출·검산·해설·할 일"}
    for n, head in expect.items():
        assert any(sh.has_text_frame and sh.text_frame.text.startswith(head) for sh in sl[n - 1].shapes), (n, head)
    slide6(sl[5])
    slide7(sl[6])
    morph(sl[6])
    slide8(sl[7])
    slide9(sl[8])
    prs.save(dst)
    print("저장:", dst)


if __name__ == "__main__":
    main(*sys.argv[1:4])
