"""발표 자료용 선 아이콘(PNG, 투명 배경)을 직접 그림. 덱 색(세이지·흙색)에 맞춤.

사용: python icons.py <출력 폴더> [색 hex]
  4배 크게 그린 뒤 줄여서 선 가장자리를 매끄럽게 함. 모든 아이콘은 512px 정사각형.
"""
import math
import os
import sys

from PIL import Image, ImageDraw

S = 4            # 확대 배율
N = 512 * S      # 그릴 캔버스 크기
W = 30 * S       # 선 굵기


def _c(hexs):
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


class Pen:
    def __init__(self, color):
        self.im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.c = _c(color)

    def p(self, x, y):
        return (x * S, y * S)

    def line(self, *pts, w=W):
        pts = [self.p(*q) for q in pts]
        self.d.line(pts, fill=self.c, width=w, joint="curve")
        for q in pts:  # 둥근 끝
            self.d.ellipse((q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2), fill=self.c)

    def rrect(self, x0, y0, x1, y1, r=40, w=W, fill=None):
        self.d.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), radius=r * S, outline=self.c, width=w,
                                 fill=fill)

    def circle(self, cx, cy, r, w=W, fill=False):
        box = ((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S)
        if fill:
            self.d.ellipse(box, fill=self.c)
        else:
            self.d.ellipse(box, outline=self.c, width=w)

    def arc(self, cx, cy, r, a0, a1, w=W):
        self.d.arc(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S), a0, a1, fill=self.c, width=w)
        for a in (a0, a1):  # 둥근 끝
            x, y = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
            self.circle(x, y, W / S / 2, fill=True)

    def bez(self, p0, p1, p2, n=40):  # 2차 곡선 점들
        return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                 (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]

    def poly(self, pts, w=W):
        self.line(*(list(pts) + [pts[0]]), w=w)

    def fillpoly(self, pts):
        self.d.polygon([self.p(*q) for q in pts], fill=self.c)

    def save(self, path):
        self.im.resize((512, 512), Image.LANCZOS).save(path)


# ---------------------------------------------------------------- 아이콘
def docs_stack(p):      # 양식이 서로 다른 문서 두 장 (뒷 장은 보이는 부분만)
    p.line((180, 130), (180, 90), (200, 66), (380, 66), (404, 90), (404, 356), (380, 380), (350, 380))
    p.line((262, 115), (350, 115))
    p.rrect(108, 140, 340, 448, 28)
    p.line((158, 210), (290, 210))
    p.rrect(158, 258, 290, 330, 10, w=W * 3 // 4)
    p.line((158, 388), (240, 388))


def doc_scan(p):        # 문서 + 스캔 모서리
    p.rrect(150, 110, 362, 402, 24)
    p.line((195, 175), (317, 175))
    p.line((195, 235), (317, 235))
    p.line((195, 295), (280, 295))
    for (x, y, dx, dy) in ((80, 60, 1, 1), (432, 60, -1, 1), (80, 452, 1, -1), (432, 452, -1, -1)):
        p.line((x, y + 70 * dy), (x, y), (x + 70 * dx, y))
    p.line((60, 340), (452, 340), w=W * 3 // 4)


def book(p):            # 펼친 책 (용어집)
    p.line((256, 140), (256, 420))
    p.line((256, 140), (200, 110), (70, 110), (70, 390), (200, 390), (256, 420))
    p.line((256, 140), (312, 110), (442, 110), (442, 390), (312, 390), (256, 420))
    p.line((120, 190), (205, 190))
    p.line((120, 250), (205, 250))
    p.line((307, 190), (392, 190))
    p.line((307, 250), (392, 250))


def signpost(p):        # 갈림길 표지판 (상황별 판단)
    p.line((256, 70), (256, 450))
    p.poly([(256, 120), (410, 120), (450, 160), (410, 200), (256, 200)])
    p.poly([(256, 250), (102, 250), (62, 290), (102, 330), (256, 330)])
    p.line((190, 450), (322, 450))


def shield_lock(p):     # 방패 + 자물쇠 (정확성·보안)
    pts = [(256, 62), (420, 118), (420, 240)] + p.bez((420, 240), (420, 390), (256, 452))[1:] \
        + p.bez((256, 452), (92, 390), (92, 240))[1:] + [(92, 118)]
    p.poly(pts)
    p.rrect(196, 240, 316, 340, 16, w=W * 3 // 4)
    p.arc(256, 240, 40, 180, 360)


def shield_check(p):    # 방패 + 체크 (데이터 검증)
    pts = [(256, 62), (420, 118), (420, 240)] + p.bez((420, 240), (420, 390), (256, 452))[1:] \
        + p.bez((256, 452), (92, 390), (92, 240))[1:] + [(92, 118)]
    p.poly(pts)
    p.line((186, 262), (240, 316), (336, 210))


def checklist(p):       # 체크리스트
    p.rrect(110, 80, 402, 440, 30)
    p.rrect(196, 56, 316, 112, 20, w=W * 3 // 4)
    for y in (190, 280, 370):
        p.line((160, y), (182, y + 22), (222, y - 22))
        p.line((262, y), (352, y))


def calculator(p):      # 계산기 (금액 검산)
    p.rrect(120, 60, 392, 452, 36)
    p.rrect(170, 110, 342, 190, 14, w=W * 3 // 4)
    for r in range(3):
        for c in range(3):
            p.circle(185 + c * 71, 255 + r * 70, 17, fill=True)


def _font(size):
    from PIL import ImageFont
    for f in (os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts\Pretendard-Bold.otf"),
              r"C:\Windows\Fonts\malgunbd.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def translate(p):       # 번역 (가 → A), 글자는 Pretendard 굵게
    p.rrect(50, 60, 250, 260, 30)
    p.rrect(262, 252, 462, 452, 30)
    f = _font(120 * S)
    p.d.text((150 * S, 162 * S), "가", font=f, fill=p.c, anchor="mm")
    p.d.text((362 * S, 354 * S), "A", font=f, fill=p.c, anchor="mm")
    p.line((330, 110), (400, 110), (400, 180))     # 화살표
    p.line((375, 155), (400, 180), (425, 155))

def eye(p):             # 눈 (컴퓨터 비전)
    p.line(*p.bez((60, 256), (256, 60), (452, 256)))
    p.line(*p.bez((60, 256), (256, 452), (452, 256)))
    p.circle(256, 256, 66)
    p.circle(256, 256, 24, fill=True)


def chat(p):            # 말풍선 (LLM)
    p.rrect(70, 90, 442, 360, 50)
    p.line((150, 360), (130, 440), (230, 360))
    for x in (176, 256, 336):
        p.circle(x, 225, 22, fill=True)


def database(p):        # 데이터베이스 (RAG·데이터)
    p.d.ellipse((110 * S, 70 * S, 402 * S, 160 * S), outline=p.c, width=W)
    p.line((110, 115), (110, 397))
    p.line((402, 115), (402, 397))
    for y in (210, 300, 397):
        p.d.arc((110 * S, (y - 45) * S, 402 * S, (y + 45) * S), 0, 180, fill=p.c, width=W)


def server(p):          # 서버 랙 (배포·사내 서버)
    for y in (80, 200, 320):
        p.rrect(90, y, 422, y + 100, 20)
        p.circle(150, y + 50, 16, fill=True)
        p.line((300, y + 50), (370, y + 50))


def server_lock(p):     # 사내 서버 + 자물쇠
    for y in (70, 180):
        p.rrect(70, y, 360, y + 90, 18)
        p.circle(122, y + 45, 15, fill=True)
        p.line((240, y + 45), (300, y + 45))
    p.line((215, 270), (215, 330))
    p.rrect(300, 300, 450, 440, 16, w=W * 3 // 4)
    p.arc(375, 300, 46, 180, 360)


def code(p):            # 코드 { }
    p.line((190, 110), (150, 110), (130, 140), (130, 220), (90, 256), (130, 292), (130, 372), (150, 402), (190, 402))
    p.line((322, 110), (362, 110), (382, 140), (382, 220), (422, 256), (382, 292), (382, 372), (362, 402), (322, 402))
    p.line((280, 150), (232, 362))


def mail(p):            # 메일 (MCP 송금 메일)
    p.rrect(66, 120, 446, 392, 30)
    p.line((90, 150), (256, 280), (422, 150))


def check(p):           # 체크 표시
    p.line((110, 266), (210, 366), (402, 160), w=W * 4 // 3)


def cross(p):           # X 표시
    p.line((140, 140), (372, 372), w=W * 4 // 3)
    p.line((372, 140), (140, 372), w=W * 4 // 3)


def brain_chip(p):      # AI 칩
    p.rrect(140, 140, 372, 372, 30)
    for k in (200, 256, 312):
        p.line((k, 70), (k, 140))
        p.line((k, 372), (k, 442))
        p.line((70, k), (140, k))
        p.line((372, k), (442, k))
    p.line((206, 320), (256, 196), (306, 320))
    p.line((226, 276), (286, 276))


ICONS = {f.__name__: f for f in (docs_stack, doc_scan, book, signpost, shield_lock, shield_check, checklist,
                                 calculator, translate, eye, chat, database, server, server_lock, code, mail,
                                 check, cross, brain_chip)}


def main(out, color="66735E"):
    os.makedirs(out, exist_ok=True)
    for name, f in ICONS.items():
        p = Pen(color)
        f(p)
        p.save(os.path.join(out, f"{name}.png"))
    print(len(ICONS), "개 →", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
