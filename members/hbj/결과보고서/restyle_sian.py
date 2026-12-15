"""발표 자료(세이지 템플릿 적용본)에 12-09 시안 디자인(서비스 화면 스타일)을 입힌 복사본 만들기.

글·글꼴(Pretendard)·배치는 그대로 두고 색·배경·카드 그림자만 바꾼다. 1번 장만 시안처럼
'왼쪽 글 + 오른쪽 서비스 예시 화면' 표지로 만든다(cover_shot.py 배치를 시안 색으로).

  - 색: 강조 #3F5BD9(인디고) · 보조 #6D4FF0(보라) · 글자 #0F172A · 선 #E4E9F2 · 바탕 #F6F8FC
  - 배경: 위쪽 오로라 빛 + 옅은 격자 (restyle.py 의 background())
  - 표 머리: 짙은 남색 #1E2A5E, 카드: 흰 바탕 + 얇은 선 + 부드러운 그림자

사용: python restyle_sian.py 원본.pptx 결과.pptx 결과화면.png 첫화면.png
  그 뒤 export_embed.ps1 로 다시 저장해야 Pretendard 가 파일 안에 들어간다.
"""
import io
import re
import sys
import zipfile

import numpy as np
from PIL import Image

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from restyle import background  # noqa: E402  오로라 배경 그림

MAP = {  # 세이지 템플릿 색 → 시안 색
    "333333": "0F172A", "262626": "0F172A", "3A3A3A": "1E293B", "4A4A4A": "334155", "5E5E5B": "475569",
    "7A7A75": "64748B", "A6A8A0": "94A3B8", "D3D3CC": "CFD7E6", "DEDED8": "E4E9F2", "F3F3F0": "F6F8FC",
    "66735E": "3F5BD9", "4A6B3D": "3F5BD9", "56614F": "1E2A5E", "8F9A86": "7C8FE8", "AAB3A1": "A5B4F5",
    "CBD1C2": "C9D4F4", "E3E7DC": "E3E8FB", "EFF1EA": "EEF2FB", "E6E9E0": "E6EBFB",
    "BFC4B6": "C3CDEB", "F7F7F4": "F4F6FB", "A0613F": "6D4FF0", "8E5B3C": "5B3FD6", "F6F0EA": "F3EFFE", "E4D2C3": "D9CFFC", "7D8995": "2A86C8",
}
IMG_MAP = {**MAP, "A9B4BF": "8CC3E8", "EBEBE7": "EEF1F6", "FFFFFF": "FFFFFF"}
SHADOW = ('<a:effectLst><a:outerShdw blurRad="190500" dist="38100" dir="5400000" algn="t" rotWithShape="0">'
          '<a:srgbClr val="1E2A6E"><a:alpha val="9000"/></a:srgbClr></a:outerShdw></a:effectLst>')
A = "http://schemas.openxmlformats.org/drawingml/2006/main"


def recolor(t: str) -> str:
    return re.sub(r'(srgbClr val=")([0-9A-Fa-f]{6})', lambda m: m.group(1) + MAP.get(m.group(2).upper(), m.group(2)), t)


def _rgb(h):
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def recolor_image(data: bytes) -> bytes:
    """팔레트 두 색 사이 화소를 같은 비율로 새 색에 옮김 (restyle_template.recolor_image 와 같은 방식)."""
    im = Image.open(io.BytesIO(data))
    a = np.array(im.convert("RGBA")).astype(np.float32)
    px = a[..., :3].reshape(-1, 3)
    src = np.array([_rgb(k) for k in IMG_MAP], np.float32)
    dst = np.array([_rgb(v) for v in IMG_MAP.values()], np.float32)
    best = np.full(len(px), np.inf, np.float32)
    out = px.copy()
    for i in range(len(src)):
        for j in range(i, len(src)):
            d = src[j] - src[i]
            dd = float((d * d).sum())
            t = np.zeros(len(px), np.float32) if dd == 0 else np.clip(((px - src[i]) @ d) / dd, 0, 1)
            r = ((px - (src[i] + t[:, None] * d)) ** 2).sum(1)
            m = r < best
            best[m] = r[m]
            out[m] = (dst[i] + t[:, None] * (dst[j] - dst[i]))[m]
    keep = best > 12.0 ** 2
    out[keep] = px[keep]
    a[..., :3] = out.reshape(a.shape[0], a.shape[1], 3)
    b = io.BytesIO()
    Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGBA").convert(im.mode if im.mode in ("RGB", "RGBA") else "RGB").save(b, "PNG", optimize=True)
    return b.getvalue()


def slide_xml(t: str) -> str:
    # 표 머리 안 세로 구분선(세이지 가는 막대)은 남색 머리에 맞춰 조금 밝은 남색
    t = re.sub(r'(<a:ext cx="9525" cy="\d+"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:solidFill><a:srgbClr val=")66735E',
               r"\g<1>34407A", t)
    t = recolor(t)

    def card(m):  # 흰 둥근 카드에 그림자
        sp = m.group(0)
        if re.search(r'prst="roundRect".*?</a:prstGeom>\s*<a:solidFill><a:srgbClr val="FFFFFF"', sp, re.S) and "<a:effectLst" not in sp:
            sp = sp.replace("</p:spPr>", SHADOW + "</p:spPr>", 1)
        return sp
    t = re.sub(r"<p:spPr>.*?</p:spPr>", card, t, flags=re.S)
    return t


def main(src, dst, big_png, small_png):
    zin = zipfile.ZipFile(src)
    files = {n: zin.read(n) for n in zin.namelist()}
    order = re.findall(r'r:id="(rId\d+)"', files["ppt/presentation.xml"].decode().split("sldIdLst")[1])
    rels = dict(re.findall(r'Id="(rId\d+)"[^>]*Target="slides/(slide\d+\.xml)"', files["ppt/_rels/presentation.xml.rels"].decode()))
    first = "ppt/slides/" + rels[order[0]]
    files["ppt/media/tp_bg_content.png"] = background(False)
    files["ppt/media/tp_bg_cover.png"] = background(True)
    for n in list(files):
        if re.match(r"ppt/(theme|slideMasters|slideLayouts)/[^/]+\.xml$", n):
            files[n] = recolor(files[n].decode("utf8")).encode("utf8")
        elif re.match(r"ppt/slides/slide\d+\.xml$", n):
            t = slide_xml(files[n].decode("utf8"))
            img = "tp_bg_cover.png" if n == first else "tp_bg_content.png"
            rn = n.replace("slides/", "slides/_rels/") + ".rels"
            files[rn] = files[rn].decode("utf8").replace(
                "</Relationships>", f'<Relationship Id="rIdTpBg" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{img}"/></Relationships>').encode("utf8")
            bg = ('<p:bg><p:bgPr><a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="rIdTpBg"/><a:srcRect/>'
                  '<a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>')
            t = re.sub(r"<p:bg>.*?</p:bg>", bg, t, count=1, flags=re.S)
            files[n] = t.encode("utf8")
        elif re.match(r"ppt/media/image\d+\.png$", n):
            files[n] = recolor_image(files[n])
    ct = files["[Content_Types].xml"].decode("utf8")
    if 'Extension="png"' not in ct:
        files["[Content_Types].xml"] = ct.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1).encode("utf8")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in files.items():
            z.writestr(n, d)
    cover(dst, big_png, small_png)
    print("저장:", dst)


def cover(path, big_png, small_png):
    """1번 장: 왼쪽 글(왼쪽 정렬) + 오른쪽 결과 화면 액자 + 왼쪽 아래 첫 화면. 제목은 인디고→보라 그라데이션."""
    from lxml import etree
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Emu

    prs = Presentation(path)
    s = prs.slides[0]

    def place(sh, x, y, w, h):
        sh.left, sh.top, sh.width, sh.height = Emu(x), Emu(y), Emu(w), Emu(h)

    L, W = 731520, 5300000
    for sh in list(s.shapes):
        t = sh.text_frame.text if sh.has_text_frame else ""
        if t.startswith("K-Digital"):
            place(sh, L, 1900000, W, 257175)
        elif t == "TradePilot":
            place(sh, L, 2250000, W, 744735)
            for r in sh.text_frame.paragraphs[0].runs:
                rpr = r._r.get_or_add_rPr()
                for f in rpr.findall(f"{{{A}}}solidFill"):
                    rpr.remove(f)
                rpr.insert(0, etree.fromstring(
                    f'<a:gradFill xmlns:a="{A}" rotWithShape="1"><a:gsLst><a:gs pos="0"><a:srgbClr val="3F5BD9"/></a:gs>'
                    f'<a:gs pos="100000"><a:srgbClr val="7C4DFF"/></a:gs></a:gsLst><a:lin ang="0" scaled="0"/></a:gradFill>'))
        elif t.startswith("VLM"):
            place(sh, L, 3120000, 5000000, 640000)
            sh.text_frame.word_wrap = True
        elif t.startswith("TEAM"):
            place(sh, L + 180000, 4565000, 5600000, 247650)
            for r in sh.text_frame.paragraphs[0].runs:
                r.font.size = Emu(13 * 12700)
        elif sh.name.startswith("Pill"):
            place(sh, L, 4450000, 5480000, 467650)
        elif sh.name == "Rectangle 1":
            place(sh, L, 4050000, 685800, 12700)
        else:
            continue
        if sh.has_text_frame:
            for p in sh.text_frame.paragraphs:
                p.alignment = PP_ALIGN.LEFT

    def shadow(spPr, alpha):
        spPr.append(etree.fromstring(
            f'<a:effectLst xmlns:a="{A}"><a:outerShdw blurRad="381000" dist="114300" dir="5400000" algn="t" rotWithShape="0">'
            f'<a:srgbClr val="1E2A6E"><a:alpha val="{int(alpha * 100000)}"/></a:srgbClr></a:outerShdw></a:effectLst>'))

    fx, fy, fw = 6900000, 1450000, 4700000
    pad = 109728
    iw = fw - 2 * pad
    ih = iw * 1350 // 2160
    frame = s.shapes.add_shape(5, Emu(fx), Emu(fy), Emu(fw), Emu(ih + 2 * pad))
    frame.adjustments[0] = 0.045
    frame.fill.solid()
    frame.fill.fore_color.rgb = RGBColor.from_string("C7D4EE")
    frame.line.fill.background()
    shadow(frame._element.spPr, 0.16)
    big = s.shapes.add_picture(big_png, Emu(fx + pad), Emu(fy + pad), Emu(iw), Emu(ih))
    sw = 2350000
    sh_ = sw * 1350 // 2160
    small = s.shapes.add_picture(small_png, Emu(fx - 280000), Emu(fy + ih + 2 * pad - sh_ * 2 // 5), Emu(sw), Emu(sh_))
    for pic in (big, small):
        pic._element.spPr.append(etree.fromstring(
            f'<a:ln xmlns:a="{A}" w="12700"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:ln>'))
    shadow(small._element.spPr, 0.22)
    prs.save(path)


if __name__ == "__main__":
    main(*sys.argv[1:5])
