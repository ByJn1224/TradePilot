"""결과보고서 v2에 미리캔버스 '회색 깔끔 제안서 기획' 템플릿 스타일만 입히기 (글자는 한 글자도 안 바꿈).

템플릿 특징
  - 바탕: 아주 옅은 웜 그레이, 카드: 흰 바탕 + 얇은 회색 선
  - 포인트 색: 채도 낮은 세이지(회녹색) 한 가지, 글자: 진한 회색
  - 표지·간지·끝장: 가운데 정렬, 작은 라벨 → 큰 굵은 제목 → 가는 선 → 알약 모양 배지
원본의 주황(경고·강조) 색은 의미가 있어 지우지 않고, 템플릿에 어울리는 차분한 흙색으로만 바꿈.

쓰는 법:
  1) python restyle_template.py <원본.pptx> <결과.pptx>
  2) 글꼴(Pretendard)을 파일 안에 넣고 PDF 도 만들기 — 이 PC 의 Pretendard 는 OTF 라 PowerPoint 가
     PDF·pptx 에 넣지 못함(맑은 고딕으로 바뀜). TrueType 으로 바꿔서 올린 뒤 PowerPoint 로 다시 저장한다.
       python pretendard_otf2ttf.py <TTF 만들 폴더>
       powershell -File export_embed.ps1 <결과.pptx> <미리보기 폴더> <결과.pdf> <글꼴포함.pptx> <TTF 폴더>
     (PowerPoint 가 저장 경로에 따라 실패할 수 있어 임시 폴더에 저장한 뒤 복사하는 편이 안전)
"""
from __future__ import annotations

import re
import sys
import zipfile

FONT = "Pretendard"  # 템플릿 글꼴. 이 글꼴이 없는 PC 에서는 맑은 고딕으로 보임 → 발표·제출은 같이 만든 PDF 권장

BG = "F3F3F0"        # 바탕
SAGE = "66735E"      # 포인트 (표 머리, 숫자, 라벨)
SAGE_TINT = "E6E9E0"  # 알약 배지·옅은 강조 칸

SRGB = {
    # 글자·선 (슬레이트 → 웜 그레이)
    "0F172A": "333333", "1E293B": "3A3A3A", "334155": "4A4A4A", "475569": "5E5E5B",
    "64748B": "7A7A75", "94A3B8": "A6A8A0", "CBD5E1": "D3D3CC", "E2E8F0": "DEDED8",
    "F8FAFC": BG,
    # 청록(포인트) → 세이지
    "0D9488": SAGE, "0F766E": "56614F", "2DD4BF": "8F9A86", "5EEAD4": "AAB3A1",
    "99F6E4": "CBD1C2", "CCFBF1": "E3E7DC", "F0FDFA": "EFF1EA",
    # 주황(경고·강조) → 차분한 흙색
    "C2410C": "A0613F", "B45309": "8E5B3C", "FFF7ED": "F6F0EA", "FED7AA": "E4D2C3",
    # 파랑(그래프 막대) → 블루 그레이
    "0284C7": "7D8995",
}
THEME = {"dk2": "333333", "lt2": BG, "accent1": SAGE, "accent2": "A0613F", "accent3": "8F9A86",
         "accent4": "7A7A75", "accent5": "7D8995", "accent6": "56614F", "hlink": SAGE, "folHlink": "7A7A75"}

SLIDE_W = 12192000

# ---------------------------------------------------------------- 그림(22·23장 그래프)의 색
IMG_EXTRA = {"38BDF8": "A9B4BF", "F1F5F9": "EBEBE7", "FFFFFF": "FFFFFF"}


def _rgb(h: str):
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def recolor_image(data: bytes) -> bytes:
    """원본 색 팔레트 두 색 사이(글자 가장자리의 섞인 색 포함)에 있는 화소를 같은 비율로 새 색에 옮김."""
    import io
    import numpy as np
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    mode = im.mode
    a = np.array(im.convert("RGBA")).astype(np.float32)
    px = a[..., :3].reshape(-1, 3)
    cmap = {**SRGB, **IMG_EXTRA}
    src = np.array([_rgb(k) for k in cmap], np.float32)
    dst = np.array([_rgb(v) for v in cmap.values()], np.float32)
    n = len(src)
    best = np.full(len(px), np.inf, np.float32)
    out = px.copy()
    for i in range(n):
        for j in range(i, n):
            d = src[j] - src[i]
            dd = float((d * d).sum())
            t = np.zeros(len(px), np.float32) if dd == 0 else np.clip(((px - src[i]) @ d) / dd, 0, 1)
            proj = src[i] + t[:, None] * d
            r = ((px - proj) ** 2).sum(1)
            m = r < best
            best[m] = r[m]
            out[m] = (dst[i] + t[:, None] * (dst[j] - dst[i]))[m]
    keep = best > 12.0 ** 2          # 팔레트로 설명 안 되는 색(사진 등)은 그대로
    out[keep] = px[keep]
    a[..., :3] = out.reshape(a.shape[0], a.shape[1], 3)
    res = Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGBA")
    if mode != "RGBA":
        res = res.convert(mode if mode in ("RGB", "L") else "RGB")
    b = io.BytesIO()
    res.save(b, "PNG", optimize=True)
    return b.getvalue()


def recolor(t: str) -> str:
    return re.sub(r'(srgbClr val=")([0-9A-Fa-f]{6})', lambda m: m.group(1) + SRGB.get(m.group(2).upper(), m.group(2)), t)


KEEP_FONT = ("No: INV-26-1204",)  # 4장 송장 그림: 글꼴이 좁아지면 줄이 바뀌어 'INVOICE'와 겹침 → 원래 글꼴 유지


def fonts(t: str) -> str:
    if not FONT:
        return t

    def one(m):
        sp = m.group(0)
        if any(k in text_of(sp) for k in KEEP_FONT):
            return sp
        return sp.replace('<a:latin typeface="Malgun Gothic"/>', f'<a:latin typeface="{FONT}"/><a:ea typeface="{FONT}"/>')
    return SP.sub(one, t)


def theme_xml(t: str) -> str:
    for k, v in THEME.items():
        t = re.sub(rf"(<a:{k}>\s*<a:srgbClr val=\")[0-9A-Fa-f]{{6}}", rf"\g<1>{v}", t)
    if FONT:
        t = t.replace('<a:latin typeface="Calibri"/>', f'<a:latin typeface="{FONT}"/>')
        t = t.replace('<a:font script="Hang" typeface="맑은 고딕"/>', f'<a:font script="Hang" typeface="{FONT}"/>')
    return t


# ---------------------------------------------------------------- 도형 손보기 (위치·정렬·색만)
SP = re.compile(r"<p:sp>.*?</p:sp>", re.S)


def text_of(sp: str) -> str:
    return "".join(re.findall(r"<a:t>([^<]*)</a:t>", sp))


def set_xfrm(sp: str, x=None, y=None, w=None, h=None) -> str:
    m = re.search(r'<a:off x="(\d+)" y="(\d+)"/><a:ext cx="(\d+)" cy="(\d+)"/>', sp)
    ox, oy, cx, cy = (int(v) for v in m.groups())
    x, y, w, h = (ox if x is None else x), (oy if y is None else y), (cx if w is None else w), (cy if h is None else h)
    return sp[:m.start()] + f'<a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/>' + sp[m.end():]


def xfrm(sp: str):
    m = re.search(r'<a:off x="(\d+)" y="(\d+)"/><a:ext cx="(\d+)" cy="(\d+)"/>', sp)
    return tuple(int(v) for v in m.groups()) if m else None


def center_text(sp: str, x: int, w: int) -> str:
    sp = set_xfrm(sp, x=x, w=w)
    sp = re.sub(r'<a:pPr algn="l"', '<a:pPr algn="ctr"', sp)
    sp = sp.replace("<a:p><a:r>", '<a:p><a:pPr algn="ctr"/><a:r>')
    return sp


def run_color(sp: str, color: str) -> str:
    return re.sub(r'(<a:rPr[^>]*>\s*<a:solidFill><a:srgbClr val=")\w{6}', rf"\g<1>{color}", sp)


def thin_rule(sp: str, cx_center: int, y: int, w: int) -> str:
    sp = set_xfrm(sp, x=cx_center - w // 2, y=y, w=w, h=12700)
    return re.sub(r'(<p:spPr>.*?<a:solidFill><a:srgbClr val=")\w{6}', rf"\g<1>{SAGE}", sp, count=1, flags=re.S)


def pill(x: int, y: int, w: int, h: int, sid: int) -> str:
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="Pill {sid}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
            f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val 50000"/></a:avLst></a:prstGeom>'
            f'<a:solidFill><a:srgbClr val="{SAGE_TINT}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr/></a:p></p:txBody></p:sp>')


def text_width(text: str, pt: float, bold=False) -> int:
    """글자 폭(EMU) 어림: Pretendard 로 실제로 재 봄."""
    from PIL import ImageFont
    import os
    d = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts")
    f = ImageFont.truetype(os.path.join(d, "Pretendard-Bold.otf" if bold else "Pretendard-Regular.otf"), 200)
    return int(f.getlength(text) / 200 * pt * 12700)


def set_bg(t: str, color: str) -> str:
    return re.sub(r'(<p:bg><p:bgPr><a:solidFill><a:srgbClr val=")\w{6}', rf"\g<1>{color}", t, count=1)


def insert_before_first_text(t: str, xml: str) -> str:
    i = t.index("<p:sp>", t.index("</p:grpSpPr>"))
    return t[:i] + xml + t[i:]


def cover(t: str) -> str:
    """1장: 어두운 남색 표지 → 템플릿처럼 밝은 바탕, 가운데 정렬, 알약 배지."""
    t = set_bg(t, BG)
    out = []
    pill_xml = ""
    for m in SP.finditer(t):
        sp = m.group(0)
        tx = text_of(sp)
        if tx.startswith("K-Digital"):
            sp = run_color(center_text(sp, 0, SLIDE_W), "7A7A75")
        elif tx == "TradePilot":
            sp = run_color(center_text(sp, 0, SLIDE_W), SAGE)
        elif tx.startswith("VLM"):
            sp = run_color(center_text(sp, 0, SLIDE_W), "5E5E5B")
        elif tx.startswith("TEAM"):
            sp = run_color(center_text(sp, 0, SLIDE_W), "4A4A4A")
            x, y, w, h = xfrm(sp)
            tw = text_width(tx, 14.25) + 2 * 330000
            ph = h + 2 * 110000
            pill_xml = pill(SLIDE_W // 2 - tw // 2, y - 110000, tw, ph, 90)
        elif 'name="Rectangle 1"' in sp:
            sp = thin_rule(sp, SLIDE_W // 2, 4100000, 685800)
        out.append((m.span(), sp))
    for (a, b), sp in reversed(out):
        t = t[:a] + sp + t[b:]
    return insert_before_first_text(t, pill_xml) if pill_xml else t


def ending(t: str) -> str:
    """38장(감사합니다): 밝은 바탕, 위 라벨을 알약 배지로."""
    t = set_bg(t, BG)
    out = []
    pill_xml = ""
    for m in SP.finditer(t):
        sp = m.group(0)
        tx = text_of(sp)
        if tx.startswith("TEAM"):
            sp = run_color(center_text(sp, 0, SLIDE_W), SAGE)
            x, y, w, h = xfrm(sp)
            tw = text_width(tx, 15, True) + 2 * 300000
            pill_xml = pill(SLIDE_W // 2 - tw // 2, y - 100000, tw, h + 200000, 90)
        elif tx == "감사합니다":
            sp = run_color(center_text(sp, 0, SLIDE_W), SAGE)
        elif tx.startswith("이해는"):
            sp = run_color(center_text(sp, 0, SLIDE_W), "5E5E5B")
        elif 'name="Rectangle 1"' in sp:
            x, y, w, h = xfrm(sp)
            sp = thin_rule(sp, SLIDE_W // 2, y, 685800)
        out.append((m.span(), sp))
    for (a, b), sp in reversed(out):
        t = t[:a] + sp + t[b:]
    return insert_before_first_text(t, pill_xml) if pill_xml else t


def section(t: str) -> str:
    """간지(SECTION 0X): 템플릿 표지처럼 가운데 정렬. 상자 폭·위치는 그대로(이미 가운데)."""
    out = []
    for m in SP.finditer(t):
        sp = m.group(0)
        tx = text_of(sp)
        g = xfrm(sp)
        if g and "txBox=\"1\"" in sp and tx and g[2] > 10000000:   # 줄 전체 폭 글만 (16장 작은 카드는 그대로)
            box_x, box_w = 685800, SLIDE_W - 2 * 685800
            sp = center_text(sp, box_x, box_w)
            if re.search(r'sz="(\d+)"', sp) and int(re.search(r'sz="(\d+)"', sp).group(1)) >= 3000:
                sp = run_color(sp, SAGE)          # 간지 큰 제목: 템플릿 표지 제목처럼 세이지
        elif g and 'name="Rectangle 1"' in sp:      # 제목 아래 선 → 짧은 가는 선
            sp = thin_rule(sp, SLIDE_W // 2, g[1], 685800)
        elif g and 'name="Rounded Rectangle 2"' in sp:   # 요약 상자: 바탕과 같은 색이 되므로 흰 카드로
            sp = re.sub(r'(<p:spPr>.*?<a:solidFill><a:srgbClr val=")\w{6}', r"\g<1>FFFFFF", sp, count=1, flags=re.S)
        out.append((m.span(), sp))
    for (a, b), sp in reversed(out):
        t = t[:a] + sp + t[b:]
    return t


SECTION_SLIDES = {3, 12, 14, 16, 34}


def main(src: str, dst: str) -> None:
    zin = zipfile.ZipFile(src)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for info in zin.infolist():
            n, data = info.filename, zin.read(info.filename)
            if n == "ppt/theme/theme1.xml":
                data = theme_xml(data.decode("utf8")).encode("utf8")
            elif m := re.match(r"ppt/slides/slide(\d+)\.xml$", n):
                k = int(m.group(1))
                t = data.decode("utf8")
                t = set_bg(t, BG)   # 흰 바탕이던 2·3·12장 등도 템플릿 바탕으로 통일
                if k == 1:
                    t = cover(t)
                elif k == 38:
                    t = ending(t)
                elif k in SECTION_SLIDES:
                    t = section(t)
                data = fonts(recolor(t)).encode("utf8")
            elif re.match(r"ppt/media/image\d+\.png$", n):
                data = recolor_image(data)
            elif re.match(r"ppt/(slideLayouts|slideMasters)/[^/]+\.xml$", n):
                data = fonts(recolor(data.decode("utf8"))).encode("utf8")
            z.writestr(info, data)
    print("저장:", dst)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
