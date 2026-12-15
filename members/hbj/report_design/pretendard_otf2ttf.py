# fontTools 공식 예제(snippets/otf2ttf.py)와 같은 방식: CFF 곡선 → TrueType 곡선
import sys, os
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

def conv(src, dst):
    font = TTFont(src)
    gs = font.getGlyphSet()
    glyf = {}
    for name in font.getGlyphOrder():
        pen = TTGlyphPen(gs)
        gs[name].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        glyf[name] = pen.glyph()
    font["loca"] = newTable("loca")
    font["glyf"] = t = newTable("glyf"); t.glyphOrder = font.getGlyphOrder(); t.glyphs = glyf
    del font["CFF "]
    if "VORG" in font: del font["VORG"]
    font["maxp"] = m = newTable("maxp"); m.tableVersion = 0x00010000
    for k in ("maxZones","maxTwilightPoints","maxStorage","maxFunctionDefs","maxInstructionDefs","maxStackElements","maxSizeOfInstructions","maxComponentElements"):
        setattr(m, k, 0)
    m.maxZones = 1
    font["head"].glyphDataFormat = 0
    font["post"].formatType = 2.0
    font["post"].extraNames = []; font["post"].mapping = {}
    font.sfntVersion = "\x00\x01\x00\x00"
    font.save(dst)

d = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts")
for w in ("Regular", "Medium", "SemiBold", "Bold", "ExtraBold"):
    conv(os.path.join(d, f"Pretendard-{w}.otf"), os.path.join(sys.argv[1], f"Pretendard-{w}.ttf"))
    print(w, "ok")
