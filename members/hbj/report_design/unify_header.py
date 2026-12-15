"""본문 장의 머리글(소제목 · 제목 · 제목 아래 가로선 · 오른쪽 위 알약)을 한 자리로 맞춤.

종호 장(20~37, '04 | …' 소제목 + 점 3개 + 28pt 제목, 가로선 없음)도 1~19번 모양으로 바꾸고 가로선을 넣는다.
표지 · 목차 외 단락 표지(SECTION) · 감사합니다 장처럼 머리글이 없는 장은 건드리지 않는다.

사용: python unify_header.py 원본.pptx 결과.pptx   (그 뒤 export_embed.ps1 로 다시 저장)
"""
import copy
import re
import sys

from pptx import Presentation
from pptx.util import Emu, Pt

X0, WALL = 609600, 10972800
SUB_Y, SUB_H = 419100, 228600
TITLE_Y, TITLE_H = 723900, 419100
RULE_Y = 1314450
PILL_H = 380000
PILL_Y = SUB_Y + SUB_H // 2 - PILL_H // 2      # 알약은 소제목 줄 높이 가운데


def is_rule(sh):
    return sh.height < 20000 and sh.width > 10000000 and sh.top < 1500000


def set_size(sh, pt):
    for p in sh.text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(pt)


def text_of(sh):
    return sh.text_frame.text if sh.has_text_frame else ""


def unify(s, rule_tpl):
    shapes = list(s.shapes)
    # 종호 장: 점 3개 지우기
    for sh in shapes:
        if sh.name.startswith("Oval") and sh.width < 100000 and sh.top < 400000:
            sh._element.getparent().remove(sh._element)
    shapes = list(s.shapes)
    rule = next((sh for sh in shapes if is_rule(sh)), None)
    heads = [sh for sh in shapes if sh.has_text_frame and text_of(sh).strip() and sh.top < 1100000
             and not sh.is_placeholder and not sh.name.startswith("!!pill")]
    cand = sorted((sh for sh in heads if not sh.name.startswith("Rounded")), key=lambda x: x.top)
    sub = next((sh for sh in cand if sh.height < 300000), None)
    title = next((sh for sh in cand if sh.height >= 300000), None)
    pill = next((sh for sh in heads if sh.name.startswith("Rounded")), None)  # 종호 장 알약(글자 든 도형)
    if not (sub and title):
        if rule is not None:  # 목차처럼 모양이 다른 장은 가로선 높이만 맞춤
            rule.top = Emu(RULE_Y)
        return False
    # 소제목
    for p in sub.text_frame.paragraphs:
        for r in p.runs:
            r.text = re.sub(r"^\d\d \| ", "", r.text)
    sub.left, sub.top, sub.height = Emu(X0), Emu(SUB_Y), Emu(SUB_H)
    sub.width = Emu(WALL + 609600)
    set_size(sub, 13.5)
    # 제목
    title.left, title.top, title.width, title.height = Emu(X0), Emu(TITLE_Y), Emu(WALL + 609600), Emu(TITLE_H)
    set_size(title, 24)
    # 알약 (6~9 는 상자 + 글자 두 개, 종호 장은 글자 든 상자 하나)
    pills = [sh for sh in s.shapes if sh.name in ("!!pill", "!!pill_t")] or ([pill] if pill else [])
    for sh in pills:
        right = X0 + WALL
        sh.left, sh.top, sh.height = Emu(right - sh.width), Emu(PILL_Y), Emu(PILL_H)
        if sh.has_text_frame:
            set_size(sh, 11.5)
    # 가로선
    if rule is None:
        el = copy.deepcopy(rule_tpl._element)
        s.shapes._spTree.append(el)
        rule = s.shapes[-1]
    rule.left, rule.top, rule.width = Emu(X0), Emu(RULE_Y), Emu(WALL)
    return True


def main(src, dst):
    prs = Presentation(src)
    tpl = next(sh for sh in prs.slides[4].shapes if is_rule(sh))  # 5번 장 가로선을 본으로
    done = [i for i, s in enumerate(prs.slides, 1) if unify(s, tpl)]
    prs.save(dst)
    print("맞춘 장:", done)


if __name__ == "__main__":
    main(*sys.argv[1:3])
