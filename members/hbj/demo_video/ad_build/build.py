"""TradePilot 유튜브 광고 영상 합성.

원본(TradePilot_시연영상_최종.mp4)은 읽기만 한다. 결과는 새 파일로 만든다.
사용: python build.py plan            -> plan.json (음성·효과음 배치)
      python build.py preview t1 t2..  -> 지정 시각 프레임 PNG
      python build.py render           -> 영상(소리 없음) 중간 파일
"""
import json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO_DIR = os.path.dirname(HERE)
SRC = os.path.join(DEMO_DIR, 'TradePilot_시연영상_최종.mp4')
WORK = os.environ.get('TP_WORK', r'C:/Users/user/AppData/Local/Temp/claude/s/294504659903/scratchpad')
VO_DIR = os.path.join(WORK, 'vo')
FF = r'C:/Users/user/AppData/Local/Programs/Python/Python312/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe'
FD = r'C:/Users/user/AppData/Local/Microsoft/Windows/Fonts/'
FONT = {k: FD + v for k, v in dict(r='Pretendard-Regular.otf', m='Pretendard-Medium.otf', sb='Pretendard-SemiBold.otf',
                                     b='Pretendard-Bold.otf', eb='Pretendard-ExtraBold.otf').items()}
W, H, FPS = 2552, 1182, 60
SWS = 'accurate_rnd+full_chroma_int+bitexact'  # RGB<->YUV 왕복 손실 최소화

# ---------------------------------------------------------------- 색 (BGR)
def bgr(hexs):
    hexs = hexs.lstrip('#'); r, g, b = int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16)
    return (b, g, r)

C_PURPLE = bgr('5B5BF6'); C_VIOLET = bgr('8B5CF6'); C_RED = bgr('EF4444'); C_GREEN = bgr('10B981')
C_YELLOW = bgr('FFD166'); C_NAVY = bgr('1E1B4B'); C_WHITE = (255, 255, 255); C_ORANGE = bgr('F59E0B')

# ---------------------------------------------------------------- 대본·시간표
SCRIPT = json.load(open(os.path.join(HERE, 'script.json'), encoding='utf-8'))
LINES = {l['id']: l for l in SCRIPT['lines']}
WORDS = {k: json.load(open(os.path.join(VO_DIR, k + '.words.json'), encoding='utf-8')) for k in LINES}
BRK = dict(i4=[2], d1=[4], d3=[4, 8, 13], d4=[7, 13], d5=[7], d6=[9], d7=[5], d8=[10], d9=[5], d9b=[6], d11b=[4])
HIL = ['3,656.84 GBP', '3,665.84 GBP', '9 GBP 차이', '한 번에', '쉬운 한국어', '원문의 어느 위치', '‘정확한 금액 확인 뒤 송금하기’',
       '사내 서버 보관함', '송금 요청 메일', '전송 한 번', '바로 도착', '원문 이미지', '검산부터 쉬운 해설, 할 일까지',
       '코드가 금액을 다시 계산', '용어집 기준', '틀린 칸으로 곧장', '마우스만 올려도', '금액·기한·계좌', '거래처 이름 하나', '바로 대조']

T_I = 22.8                       # 도입부 길이 (이후 시연 시작)
HOLD_SRC, HOLD_DUR = 35.0, 7.6   # 금액 검산 장면 정지 연출
SRC_END = 122.33
DEMO_DUR = SRC_END + HOLD_DUR
T_O = T_I + DEMO_DUR             # 마무리 시작
OUT_DUR = 12.5
TOTAL = T_O + OUT_DUR


def src_of_demo(d):
    """시연 구간 시간(d) -> 원본 시각"""
    if d < HOLD_SRC: return d
    if d < HOLD_SRC + HOLD_DUR: return HOLD_SRC
    return d - HOLD_DUR


def demo_of_src(s):
    return s if s <= HOLD_SRC else s + HOLD_DUR


# 대사 배치 (도입·마무리는 출력 시각, 시연은 원본 시각)
VO_INTRO = dict(i1=0.6, i2=5.3, i3=10.2, i4=15.4)
VO_DEMO_SRC = dict(d1=0.9, d2=10.0, d3=17.4, d4=30.9, d4b=38.3, d5=46.5, d6=54.5, d7=62.5, d8=71.0,
                   d9=84.5, d9b=92.0, d10=98.9, d11a=106.0, d11b=110.8)
VO_OUTRO = dict(o1=0.8, o2=6.4)


def vo_out_time(k):
    if k in VO_INTRO: return VO_INTRO[k]
    if k in VO_OUTRO: return T_O + VO_OUTRO[k]
    return T_I + demo_of_src(VO_DEMO_SRC[k])


def word_t(k, i):
    return vo_out_time(k) + WORDS[k][i]['t']


def line_end(k):
    w = WORDS[k][-1]; return vo_out_time(k) + w['t'] + w['d']


# 자막 덩어리 (시연 구간만 자막 막대 사용) — 출력 시각
CHUNKS = []
for k in VO_DEMO_SRC:
    caps = LINES[k]['cap']; br = BRK.get(k, [])
    starts = [0] + br
    for j, c in enumerate(caps):
        s = word_t(k, starts[j]) - 0.12
        e = word_t(k, starts[j + 1]) - 0.12 if j + 1 < len(caps) else line_end(k) + 0.45
        CHUNKS.append(dict(s=s, e=e, text=c))
CHUNKS.sort(key=lambda c: c['s'])

# 원본 자막 막대 위치(가릴 곳) — 원본 시각
_segs = json.load(open(os.path.join(HERE, 'segs.json')))
OLD = [(s['start'] - 0.3, s['end'] + 0.3, s['bb']) for s in _segs if s['bb']]
OLD += [(103.25, 106.4, (994, 1560)), (106.25, 110.45, (961, 1592)), (109.9, 115.8, (980, 1572)), (115.3, 121.0, (800, 1750))]


def old_cover(src_t):
    bb = None
    for a, b, x in OLD:
        if a <= src_t <= b:
            bb = x if bb is None else (min(bb[0], x[0]), max(bb[1], x[1]))
    return bb


# ---------------------------------------------------------------- 그리기 도구
_font_cache = {}


def font(k, size):
    key = (k, size)
    if key not in _font_cache: _font_cache[key] = ImageFont.truetype(FONT[k], size)
    return _font_cache[key]


def to_bgra(im):
    a = np.array(im.convert('RGBA')); return a[..., [2, 1, 0, 3]].copy()


def text_spr(segs, size, fk='b', pad=6, tracking=0):
    """segs: [(text, bgr)] -> BGRA"""
    if isinstance(segs, str): segs = [(segs, C_WHITE)]
    f = font(fk, size); asc, desc = f.getmetrics()
    widths = [f.getlength(t) + tracking * len(t) for t, _ in segs]
    w = int(sum(widths)) + pad * 2; h = asc + desc + pad * 2
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = pad
    for (t, c), wd in zip(segs, widths):
        col = (c[2], c[1], c[0], 255)
        if tracking:
            for ch in t:
                d.text((x, pad), ch, font=f, fill=col); x += f.getlength(ch) + tracking
        else:
            d.text((x, pad), t, font=f, fill=col); x += wd
    return to_bgra(im)


def rrect(w, h, r, fill, border=None, bw=0, ss=3, grad=None):
    """fill: (b,g,r,a); grad: ((b,g,r),(b,g,r)) 대각선 그라데이션"""
    W2, H2 = w * ss, h * ss
    mask = Image.new('L', (W2, H2), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W2 - 1, H2 - 1], r * ss, fill=255)
    mask = np.array(mask.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
    out = np.zeros((h, w, 4), np.uint8)
    if grad:
        yy, xx = np.mgrid[0:h, 0:w]; k = ((xx / w + yy / h) / 2)[..., None]
        out[..., :3] = (np.array(grad[0]) * (1 - k) + np.array(grad[1]) * k).astype(np.uint8)
        a = 255
    else:
        out[..., :3] = fill[:3]; a = fill[3]
    out[..., 3] = (mask * a).astype(np.uint8)
    if border is not None and bw > 0:
        inner = Image.new('L', (W2, H2), 0)
        ImageDraw.Draw(inner).rounded_rectangle([bw * ss, bw * ss, W2 - 1 - bw * ss, H2 - 1 - bw * ss], max(1, (r - bw)) * ss, fill=255)
        inner = np.array(inner.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
        ring = np.clip(mask - inner, 0, 1)[..., None]
        out[..., :3] = (out[..., :3] * (1 - ring) + np.array(border[:3]) * ring).astype(np.uint8)
        out[..., 3] = np.maximum(out[..., 3], (ring[..., 0] * 255).astype(np.uint8))
    return out


def with_shadow(spr, blur=28, off=(0, 18), op=0.35, pad=70):
    h, w = spr.shape[:2]
    H2, W2 = h + pad * 2, w + pad * 2
    sa = spr[..., 3].astype(np.float32) / 255.0
    sh = np.zeros((H2, W2), np.float32)
    oy, ox = pad + off[1], pad + off[0]
    sh[oy:oy + h, ox:ox + w] = sa
    sh = cv2.GaussianBlur(sh, (0, 0), blur) * op
    A = sh.copy(); C = np.zeros((H2, W2, 3), np.float32)
    A[pad:pad + h, pad:pad + w] = sa + sh[pad:pad + h, pad:pad + w] * (1 - sa)
    C[pad:pad + h, pad:pad + w] = spr[..., :3].astype(np.float32) * sa[..., None] / np.maximum(A[pad:pad + h, pad:pad + w, None], 1e-4)
    out = np.zeros((H2, W2, 4), np.uint8)
    out[..., :3] = np.clip(C, 0, 255).astype(np.uint8); out[..., 3] = np.clip(A * 255, 0, 255).astype(np.uint8)
    return out


def round_corners(img_bgr, r):
    h, w = img_bgr.shape[:2]
    m = rrect(w, h, r, (255, 255, 255, 255))[..., 3]
    return np.dstack([img_bgr, m])


def blit(dst, spr, x, y, a=1.0):
    h, w = spr.shape[:2]; x = int(round(x)); y = int(round(y))
    x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0 or a <= 0.001: return
    s = spr[y0 - y:y1 - y, x0 - x:x1 - x]
    al = s[..., 3:4].astype(np.float32) * (a / 255.0)
    d = dst[y0:y1, x0:x1]
    if d.shape[2] == 4:
        da = d[..., 3:4].astype(np.float32) / 255
        oa = al + da * (1 - al)
        col = (s[..., :3] * al + d[..., :3] * da * (1 - al)) / np.maximum(oa, 1e-4)
        d[..., :3] = np.clip(col, 0, 255).astype(np.uint8)
        d[..., 3:4] = (oa * 255).astype(np.uint8)
        return
    d[:] = (s[..., :3] * al + d * (1 - al)).astype(np.uint8)


def blit_c(dst, spr, cx, cy, a=1.0):
    blit(dst, spr, cx - spr.shape[1] / 2, cy - spr.shape[0] / 2, a)


def blit_tf(dst, spr, cx, cy, scale=1.0, rot=0.0, a=1.0):
    if a <= 0.001 or scale <= 0.01: return
    if abs(scale - 1) < 1e-3 and abs(rot) < 1e-3: return blit_c(dst, spr, cx, cy, a)
    h, w = spr.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
    corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ M.T
    bw = int(math.ceil(corners[:, 0].max() - corners[:, 0].min())) + 2
    bh = int(math.ceil(corners[:, 1].max() - corners[:, 1].min())) + 2
    M[0, 2] += bw / 2 - w / 2; M[1, 2] += bh / 2 - h / 2
    interp = cv2.INTER_AREA if scale < 0.8 else cv2.INTER_LINEAR
    if scale < 0.8 and abs(rot) < 1e-3:
        out = cv2.resize(spr, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
        return blit_c(dst, out, cx, cy, a)
    out = cv2.warpAffine(spr, M, (bw, bh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    blit_c(dst, out, cx, cy, a)


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def e_out(x): return 1 - (1 - x) ** 3
def e_inout(x): return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def e_back(x, s=1.70158):
    x -= 1; return x * x * ((s + 1) * x + s) + 1
def lerp(a, b, k): return a + (b - a) * k


def rr_points(x0, y0, x1, y1, r, n=360):
    pts = []
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    segs = [((x0 + r, y0), (x1 - r, y0)), ('arc', x1 - r, y0 + r, -90), ((x1, y0 + r), (x1, y1 - r)), ('arc', x1 - r, y1 - r, 0),
            ((x1 - r, y1), (x0 + r, y1)), ('arc', x0 + r, y1 - r, 90), ((x0, y1 - r), (x0, y0 + r)), ('arc', x0 + r, y0 + r, 180)]
    for s in segs:
        if s[0] == 'arc':
            _, cx, cy, a0 = s
            for i in range(1, 13):
                a = math.radians(a0 + 90 * i / 12); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        else:
            (ax, ay), (bx, by) = s
            for i in range(0, 24):
                pts.append((ax + (bx - ax) * i / 24, ay + (by - ay) * i / 24))
    pts.append(pts[0])
    return np.array(pts, np.float32)


def draw_ring(dst, box, color, p=1.0, a=1.0, th=5, r=16, pad=10, glow=True):
    if a <= 0.01 or p <= 0: return
    x0, y0, x1, y1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    m = 40
    rx0, ry0 = max(0, int(x0 - m)), max(0, int(y0 - m)); rx1, ry1 = min(dst.shape[1], int(x1 + m)), min(dst.shape[0], int(y1 + m))
    pts = rr_points(x0, y0, x1, y1, r)
    n = max(2, int(len(pts) * p))
    pl = ((pts[:n] - [rx0, ry0]) * 4).astype(np.int32)
    mask = np.zeros((ry1 - ry0, rx1 - rx0), np.uint8)
    cv2.polylines(mask, [pl], False, 255, th, cv2.LINE_AA, shift=2)
    al = mask.astype(np.float32) / 255
    if glow:
        g = cv2.GaussianBlur(al, (0, 0), 10) * 1.4
        al = np.clip(np.maximum(al, g * 0.55), 0, 1)
    al = (al * a)[..., None]
    d = dst[ry0:ry1, rx0:rx1]
    d[:] = (np.array(color, np.float32) * al + d * (1 - al)).astype(np.uint8)


_chip_cache = {}


def chip(text, bgcol, fg=C_WHITE, size=30, fk='b', padx=26, h=None, dot=None):
    key = (text, bgcol, fg, size, fk, dot)
    if key in _chip_cache: return _chip_cache[key]
    t = text_spr([(text, fg)], size, fk, pad=0)
    hh = h or (t.shape[0] + 26)
    extra = 30 if dot else 0
    w = t.shape[1] + padx * 2 + extra
    base = rrect(w, hh, hh // 2, (*bgcol, 245))
    if dot:
        cv2.circle(base, (padx + 9, hh // 2), 9, (*dot, 255), -1, cv2.LINE_AA)
    blit(base, t, padx + extra, (hh - t.shape[0]) / 2)
    base[..., 3] = np.maximum(base[..., 3], 0)
    s = with_shadow(base, blur=14, off=(0, 8), op=0.28, pad=30)
    _chip_cache[key] = s
    return s


def pop_in(t, t0, d=0.35):
    k = prog(t, t0, t0 + d)
    return (e_back(k, 2.2) if k < 1 else 1.0), e_out(k)


# ---------------------------------------------------------------- 시연 위 강조
CALL = []  # (src_start, src_end, kind, args)
def ring(s0, s1, box, col, label=None, lpos=None, lcol=None):
    CALL.append(dict(s0=s0, s1=s1, box=box, col=col, label=label, lpos=lpos, lcol=lcol or col))

ring(31.0, 34.9, (1306, 100, 1878, 164), C_RED, '총액 불일치', (1592, 205), C_RED)
ring(39.65, 44.6, (2108, 986, 2456, 1138), C_RED, '틀린 칸으로 바로 이동', (2282, 930), C_RED)
ring(49.4, 53.6, (1558, 920, 1662, 960), C_PURPLE)
ring(56.3, 61.6, (1300, 796, 1534, 874), C_PURPLE, '원문 위치와 연결', (1418, 740), C_PURPLE)
ring(56.6, 61.6, (1012, 556, 1146, 598), C_PURPLE)
ring(64.0, 69.6, (1290, 818, 2490, 922), C_ORANGE, '검산 결과가 할 일에 반영', (1890, 765), C_ORANGE)
ring(72.2, 75.7, (488, 258, 2042, 452), C_PURPLE)
ring(75.9, 78.2, (1616, 166, 2042, 236), C_PURPLE)
ring(78.3, 80.0, (504, 656, 2052, 770), C_PURPLE)
ring(99.1, 102.7, (2262, 486, 2464, 544), C_GREEN, '발송 완료', (2363, 430), C_GREEN)

LINKS = [(56.6, 61.6, (1300, 835), (1146, 577))]


def stopwatch_spr(sec, done):
    txt = f'분석 완료 · {sec:.1f}초' if done else f'AI 분석 중 · {sec:.1f}초'
    col = C_GREEN if done else C_PURPLE
    return chip(txt, col, size=34, h=72, padx=30, dot=(255, 255, 255))


def draw_caption(frame, d_out):
    """d_out: 출력 시각. 원본 자막 막대를 새 자막으로 덮는다."""
    src_t = src_of_demo(d_out - T_I)
    cov = old_cover(src_t)
    act = None
    for c in CHUNKS:
        if c['s'] <= d_out < c['e']: act = c
    if act is None and cov is not None:
        prev = [c for c in CHUNKS if c['e'] <= d_out]
        nxt = [c for c in CHUNKS if c['s'] > d_out]
        if prev and (d_out - prev[-1]['e'] < 8.0): act = prev[-1]
        elif nxt: act = nxt[0]
    if act is None: return
    spr, tw = caption_text(act['text'])
    # 이 덩어리가 떠 있는 동안 가려야 할 가장 넓은 폭
    need = 0
    for tt in np.arange(act['s'], act['e'] + 0.6, 0.25):
        cb = old_cover(src_of_demo(tt - T_I))
        if cb: need = max(need, cb[1] - cb[0])
    if cov: need = max(need, cov[1] - cov[0])
    w = int(max(tw + 104, need + 24)); w = min(w, 1700)
    h = 98; cx = 1276; y0 = 1042
    pill = pill_spr(w, h)
    blit(frame, pill, cx - pill.shape[1] / 2, y0 - 24)
    k = prog(d_out, act['s'], act['s'] + 0.22)
    a = e_out(k) if act['s'] > 0 else 1
    blit(frame, spr, cx - spr.shape[1] / 2, y0 + (h - spr.shape[0]) / 2 + 10 * (1 - e_out(k)), a if cov is None or k > 0 else 1)


_pill_cache = {}


def pill_spr(w, h):
    key = (w, h)
    if key not in _pill_cache:
        base = rrect(w, h, 20, (*bgr('16182A'), 255))
        # 위쪽 살짝 밝은 테두리
        hl = rrect(w, h, 20, (0, 0, 0, 0), border=(*bgr('3A3D5C'), 255), bw=2)
        blit(base, hl, 0, 0)
        base[..., 3] = rrect(w, h, 20, (255, 255, 255, 255))[..., 3]
        _pill_cache[key] = with_shadow(base, blur=12, off=(0, 6), op=0.35, pad=24)
    return _pill_cache[key]


_cap_cache = {}


def caption_text(text):
    if text in _cap_cache: return _cap_cache[text]
    segs = [(text, C_WHITE)]
    for hl in HIL:
        new = []
        for t, c in segs:
            if c == C_WHITE and hl in t:
                a, b = t.split(hl, 1); new += [(a, C_WHITE), (hl, C_YELLOW), (b, C_WHITE)]
            else: new.append((t, c))
        segs = [s for s in new if s[0]]
    spr = text_spr(segs, 42, 'b', pad=4)
    _cap_cache[text] = (spr, spr.shape[1])
    return _cap_cache[text]


def demo_overlays(frame, d_out):
    """frame: 원본 프레임(복사본) — 원본 좌표계에 그린다."""
    d = d_out - T_I
    src_t = src_of_demo(d)
    # 금액 검산 정지 연출
    if HOLD_SRC <= d < HOLD_SRC + HOLD_DUR + 0.6:
        hold_fx(frame, d - HOLD_SRC)
    # 분석 시간 칩
    if 16.85 <= src_t <= 31.6:
        sec = min(src_t, 30.37) - 16.8
        done = src_t >= 30.3
        sp = stopwatch_spr(round(sec, 1), done)
        s, a = pop_in(src_t, 16.9, 0.4)
        fade = 1 - prog(src_t, 31.1, 31.6)
        blit_tf(frame, sp, 1276, 150, s, 0, a * fade)
    for c in CALL:
        if c['s0'] - 0.01 <= d - (HOLD_DUR if d > HOLD_SRC + HOLD_DUR else 0) <= c['s1'] + 0.4 and not (HOLD_SRC <= d < HOLD_SRC + HOLD_DUR):
            st = src_t
            p = e_out(prog(st, c['s0'], c['s0'] + 0.45))
            a = 1 - prog(st, c['s1'], c['s1'] + 0.35)
            pulse = 0.85 + 0.15 * math.sin((st - c['s0']) * 5)
            draw_ring(frame, c['box'], c['col'], p, a * pulse)
            if c['label']:
                sp = chip(c['label'], c['lcol'], size=30)
                sc, al = pop_in(st, c['s0'] + 0.25, 0.35)
                blit_tf(frame, sp, c['lpos'][0], c['lpos'][1], sc, 0, al * a)
    for s0, s1, p0, p1 in LINKS:
        if s0 <= src_t <= s1 + 0.4 and not (HOLD_SRC <= d < HOLD_SRC + HOLD_DUR):
            k = e_out(prog(src_t, s0 + 0.3, s0 + 0.9)); a = 1 - prog(src_t, s1, s1 + 0.35)
            draw_link(frame, p0, p1, k, a)
    draw_caption(frame, d_out)


def draw_link(frame, p0, p1, k, a):
    # 곡선 점선
    n = 60; pts = []
    cx, cy = (p0[0] + p1[0]) / 2, min(p0[1], p1[1]) - 120
    for i in range(int(n * k) + 1):
        u = i / n
        x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * cx + u * u * p1[0]
        y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * cy + u * u * p1[1]
        pts.append((x, y))
    ov = frame.copy()
    for i in range(0, len(pts) - 1, 2):
        cv2.line(ov, tuple(int(v * 4) for v in pts[i]), tuple(int(v * 4) for v in pts[i + 1]), C_PURPLE, 4, cv2.LINE_AA, shift=2)
    if k >= 1:
        cv2.circle(ov, (int(p1[0]), int(p1[1])), 8, C_PURPLE, -1, cv2.LINE_AA)
        cv2.circle(ov, (int(p0[0]), int(p0[1])), 8, C_PURPLE, -1, cv2.LINE_AA)
    cv2.addWeighted(ov, a, frame, 1 - a, 0, frame)


_hold_cache = {}


def hold_fx(frame, h):
    """h: 정지 시작부터 경과(초). frame은 원본 35초 프레임."""
    D = HOLD_DUR
    if 'mag' not in _hold_cache:
        crop = frame[392:500, 1352:2072].copy()
        sc = 1.65
        big = cv2.resize(crop, None, fx=sc, fy=sc, interpolation=cv2.INTER_LANCZOS4)
        blur = cv2.GaussianBlur(big, (0, 0), 1.0)
        big = cv2.addWeighted(big, 1.5, blur, -0.5, 0)
        bh, bw = big.shape[:2]
        card = rrect(bw + 16, bh + 16, 26, (255, 255, 255, 255))
        inner = round_corners(big, 20)
        blit(card, inner, 8, 8)
        _hold_cache['mag'] = with_shadow(card, blur=30, off=(0, 22), op=0.45, pad=80)
        _hold_cache['sc'] = sc
        mask = np.zeros((H, W), np.float32)
        cv2.rectangle(mask, (1284, 186), (2490, 510), 1, -1)
        _hold_cache['spot'] = cv2.GaussianBlur(mask, (0, 0), 18)[..., None]
    dim = e_inout(prog(h, 0.0, 0.5)) * (1 - e_inout(prog(h, D - 0.5, D + 0.3)))
    if dim > 0:
        sp = _hold_cache['spot']
        mul = 1 - 0.62 * dim * (1 - sp)
        frame[:] = (frame * mul).astype(np.uint8)
    # 확대창
    mag = _hold_cache['mag']; sc = _hold_cache['sc']
    s_in = prog(h, 0.45, 0.95); s_out = prog(h, D - 0.55, D - 0.1)
    if s_in > 0 and s_out < 1:
        s = e_back(s_in, 1.6) * (1 - e_inout(s_out) * 0.3)
        a = e_out(s_in) * (1 - s_out)
        cx, cy = 1700, 760
        blit_tf(frame, mag, cx, cy, s, 0, a)
        if s_in >= 1 and s_out <= 0:
            # 확대창 안 카드 좌표 (원본 → 확대): 문서 총액 1360-1584, 계산 1600-1820, 차이 1838-2062 (y 404-488)
            ox = cx - (2072 - 1352) * sc / 2; oy = cy - (500 - 392) * sc / 2
            def mbox(x0, x1):
                return (ox + (x0 - 1352) * sc, oy + (402 - 392) * sc, ox + (x1 - 1352) * sc, oy + (490 - 392) * sc)
            draw_ring(frame, mbox(1362, 1586), C_RED, e_out(prog(h, 1.2, 1.6)), 1, th=6, r=20, pad=6)
            draw_ring(frame, mbox(1600, 1822), C_GREEN, e_out(prog(h, 1.0, 1.4)), 1, th=6, r=20, pad=6)
            draw_ring(frame, mbox(1838, 2062), C_YELLOW, e_out(prog(h, 5.1, 5.5)), 1, th=6, r=20, pad=6)
            sc2, al = pop_in(h, 1.35, 0.35)
            blit_tf(frame, chip('문서에 적힌 값', C_RED, size=30), mbox(1362, 1586)[0] + 185, oy - 40, sc2, 0, al)
            sc3, al3 = pop_in(h, 1.1, 0.35)
            blit_tf(frame, chip('코드가 계산한 값', C_GREEN, size=30), (mbox(1600, 1822)[0] + mbox(1600, 1822)[2]) / 2 + 30, oy + (500 - 392) * sc + 46, sc3, 0, al3)
            # 도장
            k = prog(h, 5.2, 5.38)
            if k > 0:
                st = stamp_spr()
                s2 = lerp(2.3, 1.0, e_out(k)); a2 = e_out(k)
                blit_tf(frame, st, mbox(1838, 2062)[2] - 40, oy - 30, s2, -8, a2)


def stamp_spr():
    if 'stamp' not in _hold_cache:
        t = text_spr([('차이 9.00 GBP 감지', C_WHITE)], 40, 'eb', pad=0)
        w, h = t.shape[1] + 60, t.shape[0] + 36
        b = rrect(w, h, 16, (*C_RED, 255))
        blit(b, t, 30, 18)
        _hold_cache['stamp'] = with_shadow(b, blur=16, off=(0, 10), op=0.4, pad=40)
    return _hold_cache['stamp']


# ---------------------------------------------------------------- 배경·브랜드
def make_bg_dark():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top = np.array(bgr('0B1022'), np.float32); bot = np.array(bgr('141033'), np.float32)
    k = (yy / H)[..., None]
    img = top * (1 - k) + bot * k
    # 격자
    g = ((xx % 80 < 1.2) | (yy % 80 < 1.2)).astype(np.float32)[..., None] * 0.045
    img = img * (1 - g) + 255 * g * 0.6
    return img.astype(np.uint8)


def make_bg_light():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top = np.array(bgr('F3F2FF'), np.float32); bot = np.array(bgr('E9E7FB'), np.float32)
    k = (yy / H)[..., None]
    img = top * (1 - k) + bot * k
    for (cx, cy, r, col, s) in [(600, 200, 700, bgr('C7D2FE'), 0.55), (2000, 150, 800, bgr('DDD6FE'), 0.6), (1300, 1100, 900, bgr('E0E7FF'), 0.5)]:
        d = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))[..., None] * s
        img = img * (1 - d) + np.array(col, np.float32) * d
    return img.astype(np.uint8)


def glow_spr(r, col, a=0.5):
    s = int(r * 2.4)
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    d = np.exp(-(((xx - s / 2) ** 2 + (yy - s / 2) ** 2) / (2 * (r / 1.6) ** 2)))
    out = np.zeros((s, s, 4), np.uint8); out[..., :3] = col; out[..., 3] = (d * 255 * a).astype(np.uint8)
    return out


def logo_icon(size):
    ss = 4; S = size * ss
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    base = rrect(size, size, int(size * 0.26), (0, 0, 0, 255), grad=(bgr('6366F1'), bgr('8B5CF6')))
    pl = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(pl)
    P = lambda x, y: (x * S, y * S)
    d.polygon([P(0.22, 0.47), P(0.78, 0.22), P(0.55, 0.79), P(0.46, 0.55)], fill=(255, 255, 255, 255))
    d.line([P(0.46, 0.55), P(0.78, 0.22)], fill=(214, 210, 255, 255), width=int(S * 0.028))
    pl = to_bgra(pl.resize((size, size), Image.LANCZOS))
    blit(base, pl, 0, 0)
    base[..., 3] = rrect(size, size, int(size * 0.26), (0, 0, 0, 255))[..., 3]
    return base


def logo_lockup(icon=180, word=150, dark=True):
    ic = logo_icon(icon)
    wm = text_spr([('TradePilot', C_NAVY if dark else C_WHITE)], word, 'eb', pad=4, tracking=-2)
    gap = int(icon * 0.22)
    w = ic.shape[1] + gap + wm.shape[1]; h = max(ic.shape[0], wm.shape[0])
    out = np.zeros((h, w, 4), np.uint8)
    blit(out, ic, 0, (h - ic.shape[0]) / 2)
    blit(out, wm, ic.shape[1] + gap, (h - wm.shape[0]) / 2 - word * 0.04)
    return out


# ---------------------------------------------------------------- 원본 읽기
class Src:
    def __init__(self):
        self.p = subprocess.Popen([FF, '-v', 'error', '-i', SRC, '-f', 'rawvideo', '-sws_flags', SWS, '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
        self.idx = -1; self.cur = None

    def get(self, t):
        want = min(int(round(t * FPS)), 7340)
        while self.idx < want:
            b = self.p.stdout.read(W * H * 3)
            if len(b) < W * H * 3: break
            self.cur = np.frombuffer(b, np.uint8).reshape(H, W, 3); self.idx += 1
        return self.cur


def src_frame_at(t):
    p = subprocess.run([FF, '-v', 'error', '-i', SRC, '-ss', f'{min(t, 7340 / FPS):.4f}', '-frames:v', '1', '-f', 'rawvideo', '-sws_flags', SWS,
                        '-pix_fmt', 'bgr24', '-'], capture_output=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(H, W, 3).copy()


# ---------------------------------------------------------------- 도입부
class Intro:
    def __init__(self):
        self.bg = make_bg_dark(); self.bgl = make_bg_light()
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        v = 1 - 0.55 * (((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)
        self.vig = np.clip(v, 0.35, 1)[..., None].astype(np.float32)
        f33 = src_frame_at(33.0); f101 = src_frame_at(101.0)
        self.inv_b = with_shadow(round_corners(f33[192:1040, 72:1210].copy(), 18), blur=40, off=(0, 30), op=0.55, pad=110)
        self.inv_c = with_shadow(round_corners(f101[184:1040, 72:1212].copy(), 18), blur=40, off=(0, 30), op=0.55, pad=110)
        self.glow1 = glow_spr(700, bgr('6D5BFF'), 0.45); self.glow2 = glow_spr(600, bgr('2F6BFF'), 0.30)
        self.glow_red = glow_spr(800, bgr('FF2E4D'), 0.35)
        T = lambda s, size=92, fk='eb', col=C_WHITE: text_spr([(s, col)], size, fk, pad=6)
        self.s1 = [T('영문 송장 한 장,'), T('확인하는 데'), T('얼마나 걸리세요?', col=C_YELLOW)]
        self.s2 = [T('낯선 무역 용어에,'), T('계산기로 다시 맞춰 보는'), T('합계까지.', col=C_YELLOW)]
        self.terms = [('Net 30 days', (1330, 300)), ('Due date', (2290, 250)), ('Freight', (1270, 690)), ('Tax 8.2%', (2350, 640)),
                      ('Subtotal', (1400, 990)), ('IBAN · SWIFT', (2240, 1000))]
        self.term_spr = [self.term_chip(t) for t, _ in self.terms]
        self.s3a = T('숫자 하나만 잘못 봐도,', 88); self.s3b = T('돈은 그대로 나갑니다.', 88)
        self.num = text_spr([('3,665.84', C_WHITE), (' GBP', bgr('FCA5A5'))], 230, 'eb', pad=10)
        st = text_spr([('송금 완료', C_RED)], 110, 'eb', pad=0)
        sw, sh = st.shape[1] + 90, st.shape[0] + 60
        stb = rrect(sw, sh, 22, (0, 0, 0, 0), border=(*C_RED, 255), bw=12)
        blit(stb, st, 45, 30)
        self.stamp = stb
        self.s4 = T('그래서 만들었습니다.', 86, 'b')
        self.tag_words_dark = [text_spr([(w, bgr('C7C9E8'))], 62, 'sb', pad=4) for w in ['영문', '무역', '문서', 'AI', '비서']]
        self.tag_light = text_spr([('영문 무역 문서 ', bgr('5B5F86')), ('AI 비서', C_PURPLE)], 64, 'sb', pad=4)
        self.logo = logo_lockup(190, 160)
        self.logo_w = logo_lockup(190, 160, dark=False)
        self.calc_bg = with_shadow(rrect(1020, 170, 28, (*bgr('1B1F3B'), 235), border=(*bgr('34385F'), 255), bw=2), blur=24, off=(0, 16), op=0.5, pad=60)
        self.home = None

    def term_chip(self, t):
        tx = text_spr([(t, C_WHITE)], 44, 'sb', pad=0)
        q = text_spr([('?', bgr('1B1F3B'))], 40, 'eb', pad=0)
        h = tx.shape[0] + 34; w = tx.shape[1] + 40 + 62
        b = rrect(w, h, h // 2, (*bgr('262B52'), 235), border=(*bgr('4B4F80'), 255), bw=2)
        blit(b, tx, 30, (h - tx.shape[0]) / 2)
        cx = w - 38
        cv2.circle(b, (cx, h // 2), 22, (*C_YELLOW, 255), -1, cv2.LINE_AA)
        blit_c(b, q, cx, h / 2 + 1)
        return with_shadow(b, blur=18, off=(0, 10), op=0.5, pad=40)

    def text_stack(self, fr, sprs, times, t, x, y0, gap=120, out_t=None):
        for i, (sp, t0) in enumerate(zip(sprs, times)):
            k = e_out(prog(t, t0, t0 + 0.45))
            if k <= 0: continue
            a = k
            if out_t is not None:
                ko = prog(t, out_t, out_t + 0.3); a *= 1 - ko
            blit(fr, sp, x, y0 + i * gap + 40 * (1 - k) - (30 * prog(t, out_t, out_t + 0.3) if out_t else 0), a)

    def frame(self, t, home_frame):
        if t < 10.0: fr = self.bg.copy()
        elif t < 15.0: fr = self.bg.copy()
        else: fr = (self.bg * 0.0).astype(np.uint8)
        if t < 15.0:
            blit_c(fr, self.glow1, 900 + 260 * math.sin(t * 0.35), 420 + 120 * math.cos(t * 0.5))
            blit_c(fr, self.glow2, 1900 + 200 * math.cos(t * 0.3), 820 + 100 * math.sin(t * 0.45))
        if t < 10.0: self.sc12(fr, t)
        elif t < 15.0: self.sc3(fr, t)
        else: fr = self.sc4(fr, t, home_frame)
        if t < 15.0:
            fr[:] = (fr * self.vig).astype(np.uint8)
            # 장면 전환 번쩍임
            for ft in (10.0,):
                k = 1 - prog(t, ft, ft + 0.18)
                if ft <= t < ft + 0.18:
                    fr[:] = (fr * (1 - k * 0.8) + 255 * k * 0.8).astype(np.uint8)
            if t >= 14.2:
                k = e_inout(prog(t, 14.2, 15.0)); fr[:] = (fr * (1 - k)).astype(np.uint8)
            if t < 0.5:
                fr[:] = (fr * e_out(prog(t, 0, 0.5))).astype(np.uint8)
        return fr

    def sc12(self, fr, t):
        out = prog(t, 9.6, 10.0)
        # 서류 카드
        k = e_back(prog(t, 0.3, 1.2), 1.3); kc = e_back(prog(t, 0.1, 1.0), 1.3)
        push = 0.74 + 0.05 * (t / 10)
        zoom2 = e_inout(prog(t, 5.0, 6.0))
        blit_tf(fr, self.inv_c, lerp(2300, 2050, kc), lerp(H + 700, 640, kc), push * 0.9, lerp(18, 7, kc), 0.85 * (1 - out))
        blit_tf(fr, self.inv_b, lerp(1700, 1800, k) - 40 * zoom2, lerp(H + 800, 610, k), push + 0.05 * zoom2, lerp(-16, -3, k), 1 - out)
        if t < 5.2:
            self.text_stack(fr, self.s1, [0.6, 2.35, 2.75], t, 170, 300, 125, out_t=4.95)
            # 초시계
            k = e_out(prog(t, 2.9, 3.3)); fade = 1 - prog(t, 4.95, 5.25)
            if k > 0:
                secs = int(lerp(0, 17 * 60 + 40, e_inout(prog(t, 3.0, 4.9))))
                sp = chip(f'{secs // 60:02d}:{secs % 60:02d}', bgr('2A2F5A'), fg=C_WHITE, size=56, fk='b', padx=40, dot=C_RED)
                blit(fr, sp, 170 - 30, 700 + 20 * (1 - k), k * fade)
        else:
            self.text_stack(fr, self.s2, [5.3, 7.1, 8.0], t, 170, 280, 125, out_t=9.6)
            for i, ((tx, (x, y)), sp) in enumerate(zip(self.terms, self.term_spr)):
                s, a = pop_in(t, 5.55 + 0.22 * i, 0.4)
                bob = 8 * math.sin(t * 2.2 + i)
                blit_tf(fr, sp, x, y + bob, s, 0, a * (1 - out))
            k = e_out(prog(t, 7.0, 7.4))
            if k > 0:
                blit(fr, self.calc_bg, 170 - 60, 690 - 60 + 30 * (1 - k), k * (1 - out))
                full = '3,101.37 + 299.61 + 255.86 = '
                n = int(len(full) * prog(t, 7.3, 8.7))
                s = full[:n]
                segs = [(s, bgr('E5E7FF'))]
                if n == len(full) and int(t * 3) % 2 == 0: segs.append(('?', C_YELLOW))
                sp = text_spr(segs, 60, 'b', pad=4)
                blit(fr, sp, 170, 690 + 52 + 30 * (1 - k), k * (1 - out))

    def sc3(self, fr, t):
        k_red = e_out(prog(t, 10.0, 10.5))
        blit_c(fr, self.glow_red, W / 2, H / 2 + 60, k_red)
        if t < 12.25:
            k = e_out(prog(t, 10.25, 10.65)); blit_c(fr, self.s3a, W / 2, 300 + 30 * (1 - k), k * (1 - prog(t, 12.0, 12.25)))
        else:
            k = e_out(prog(t, 12.3, 12.7)); blit_c(fr, self.s3b, W / 2, 300 + 30 * (1 - k), k)
        if t >= 11.35:
            k = e_out(prog(t, 11.35, 11.6))
            s = lerp(1.25, 1.0, k)
            shake = 0
            if 13.24 <= t < 13.6:
                shake = (1 - prog(t, 13.24, 13.6)) * 18
            ox = shake * math.sin(t * 90); oy = shake * math.cos(t * 77)
            num = self.num
            gl = (11.35 <= t < 11.85) or (12.9 <= t < 13.0) or (13.24 <= t < 13.4)
            cx, cy = W / 2 + ox, 640 + oy
            if gl:
                rng = np.random.default_rng(int(t * 60))
                off = int(rng.integers(8, 26))
                r = num.copy(); r[..., 0] = 0; r[..., 1] = 0
                c = num.copy(); c[..., 2] = 0
                blit_tf(fr, r, cx - off, cy, s, 0, 0.7 * k)
                blit_tf(fr, c, cx + off, cy, s, 0, 0.7 * k)
            blit_tf(fr, num, cx, cy, s, 0, k)
            if gl:
                rng = np.random.default_rng(int(t * 60) + 1)
                for _ in range(5):
                    y = int(rng.integers(480, 800)); hh = int(rng.integers(6, 30)); dx = int(rng.integers(-40, 40))
                    fr[y:y + hh] = np.roll(fr[y:y + hh], dx, axis=1)
            # 도장
            ks = prog(t, 13.24, 13.4)
            if ks > 0:
                s2 = lerp(2.4, 1.0, e_out(ks))
                blit_tf(fr, self.stamp, cx + 360, cy + 150, s2, -12, e_out(ks))

    def sc4(self, fr, t, home_frame):
        hit = 15.4 + WORDS['i4'][7]['t']  # '트레이드파일럿'
        lt = e_inout(prog(t, hit - 0.05, hit + 0.25))
        if lt > 0:
            fr = (fr * (1 - lt) + self.bgl * lt).astype(np.uint8)
        # 그래서 만들었습니다
        k = e_out(prog(t, 15.45, 16.0)); ko = prog(t, 17.3, 17.65)
        if k > 0 and ko < 1:
            blit_c(fr, self.s4, W / 2, H / 2 - 10 + 20 * (1 - k) - 20 * ko, k * (1 - ko))
        # 태그라인 (어두운 배경, 단어별)
        if t < hit + 0.1:
            ws = self.tag_words_dark; times = [15.4 + WORDS['i4'][i]['t'] for i in range(2, 7)]
            total = sum(w.shape[1] for w in ws) + 14 * (len(ws) - 1)
            x = W / 2 - total / 2
            for w, t0 in zip(ws, times):
                kk = e_out(prog(t, t0 - 0.05, t0 + 0.3))
                blit(fr, w, x, H / 2 - w.shape[0] / 2 + 16 * (1 - kk), kk * (1 - lt))
                x += w.shape[1] + 14
        # 로고
        trans = e_inout(prog(t, 21.55, 22.8))
        if t >= hit - 0.02:
            kk = prog(t, hit - 0.02, hit + 0.35)
            s = lerp(1.45, 1.0, e_out(kk))
            up = -trans * 260
            blit_tf(fr, self.logo, W / 2, H / 2 - 70 + up, s, 0, e_out(kk) * (1 - prog(t, 21.6, 22.1)))
            kt = e_out(prog(t, hit + 0.25, hit + 0.7))
            blit_c(fr, self.tag_light, W / 2, H / 2 + 130 + 20 * (1 - kt) + up, kt * (1 - prog(t, 21.6, 22.0)))
            # 반짝임
            fl = 1 - prog(t, hit, hit + 0.25)
            if fl > 0 and t >= hit:
                fr[:] = (fr * (1 - fl * 0.7) + 255 * fl * 0.7).astype(np.uint8)
        # 홈 화면이 카드로 들어와 전체 화면이 됨
        if trans > 0:
            s = lerp(0.5, 1.0, trans)
            cy = lerp(H + 120, H / 2, e_out(prog(t, 21.55, 22.3))) if trans < 1 else H / 2
            cy = lerp(cy, H / 2, trans)
            if s < 0.999:
                small = cv2.resize(home_frame, (int(W * s), int(H * s)), interpolation=cv2.INTER_AREA)
                r = int(lerp(40, 0, trans)) + 1
                card = with_shadow(round_corners(small, r), blur=36, off=(0, 26), op=0.4 * (1 - trans), pad=90)
                blit_c(fr, card, W / 2, cy)
            else:
                fr = home_frame.copy()
        return fr


# ---------------------------------------------------------------- 마무리
class Outro:
    def __init__(self):
        self.bgl = make_bg_light()
        items = ['AI가 문서를 읽고', '코드가 금액을 검산하고', '쉬운 해설로 정리하고', '송금 요청 메일까지']
        self.items = []
        for s in items:
            tx = text_spr([(s, C_NAVY)], 66, 'b', pad=4)
            h = tx.shape[0] + 40; w = tx.shape[1] + 150
            b = rrect(w, h, 26, (255, 255, 255, 235), border=(*bgr('E0E0F5'), 255), bw=2)
            cv2.circle(b, (52, h // 2), 26, (*C_GREEN, 255), -1, cv2.LINE_AA)
            cv2.polylines(b, [np.array([[40, h // 2], [49, h // 2 + 10], [66, h // 2 - 10]], np.int32)], False, (255, 255, 255, 255), 6, cv2.LINE_AA)
            blit(b, tx, 100, (h - tx.shape[0]) / 2)
            self.items.append(with_shadow(b, blur=20, off=(0, 12), op=0.18, pad=50))
        self.logo = logo_lockup(200, 170)
        self.tag = text_spr([('영문 무역 문서, 이제 ', bgr('4B4F7A')), ('TradePilot에 맡기세요', C_PURPLE)], 66, 'b', pad=4)
        feats = ['AI 문서 읽기', '금액 자동 검산', '쉬운 한국어 해설', '할 일 · 송금 메일']
        self.feats = [chip(f, bgr('FFFFFF'), fg=bgr('4338CA'), size=36, fk='sb', padx=34) for f in feats]
        self.small = text_spr([('사내 GPU 서버에서 돌아가는 무역 문서 AI 비서', bgr('7A7EA8'))], 38, 'm', pad=4)

    def frame(self, o, last):
        fr = self.bgl.copy()
        k = e_inout(prog(o, 0.0, 1.0))
        out = e_inout(prog(o, 5.8, 6.4))
        if out < 1:
            s = lerp(1.0, 0.5, k)
            cx = lerp(W / 2, 720, k) - out * 1600; cy = lerp(H / 2, H / 2 + 10, k)
            if s > 0.999:
                fr = last.copy()
            else:
                small = cv2.resize(last, (int(W * s), int(H * s)), interpolation=cv2.INTER_AREA)
                card = with_shadow(round_corners(small, int(lerp(0, 30, k)) + 1), blur=36, off=(0, 26), op=0.35 * k, pad=90)
                blit_c(fr, card, cx, cy)
            ot = T_O + VO_OUTRO['o1']
            for i, sp in enumerate(self.items):
                t0 = VO_OUTRO['o1'] + WORDS['o1'][i]['t'] - 0.05
                kk = e_out(prog(o, t0, t0 + 0.4))
                blit(fr, sp, 1440 + 60 * (1 - kk) - out * 1600, 250 + i * 175, kk * (1 - out))
        if o >= 6.1:
            kl = prog(o, 6.1, 6.55)
            s = e_back(kl, 1.4)
            blit_tf(fr, self.logo, W / 2, 440, lerp(0.7, 1.0, s), 0, e_out(kl))
            kt = e_out(prog(o, 6.45, 6.9))
            blit_c(fr, self.tag, W / 2, 640 + 20 * (1 - kt), kt)
            total = sum(f.shape[1] for f in self.feats) - 40 * len(self.feats)
            x = W / 2 - total / 2
            for i, f in enumerate(self.feats):
                sc, al = pop_in(o, 7.0 + 0.12 * i, 0.35)
                blit_tf(fr, f, x + f.shape[1] / 2 - 20, 800, sc, 0, al)
                x += f.shape[1] - 40
            ks = e_out(prog(o, 7.7, 8.2))
            blit_c(fr, self.small, W / 2, 930, ks)
            # 로고 광택
            g = prog(o, VO_OUTRO['o2'] + WORDS['o2'][-1]['t'] + 0.5, VO_OUTRO['o2'] + WORDS['o2'][-1]['t'] + 1.3)
            if 0 < g < 1:
                lx = int(W / 2 - 700 + 1400 * g)
                band = fr[300:580, max(0, lx - 90):lx + 90].astype(np.float32)
                band = band * 0.75 + 255 * 0.25
                fr[300:580, max(0, lx - 90):lx + 90] = band.astype(np.uint8)
        return fr


# ---------------------------------------------------------------- 실행
def build_plan():
    vo = [dict(id=k, t=round(vo_out_time(k), 3)) for k in LINES]
    S = lambda s: T_I + demo_of_src(s)
    sfx = []
    def add(n, t, g=1.0): sfx.append(dict(n=n, t=round(t, 3), g=g))
    # 도입
    add('whoosh_long', 0.15, 0.7); add('whoosh', 0.35, 0.5)
    for i in range(int((4.9 - 3.0) / 0.12)): add('tick', 3.0 + i * 0.12, 0.35)
    for i in range(6): add('pop', 5.55 + 0.22 * i, 0.55)
    add('typing', 7.3, 0.6); add('typing', 7.95, 0.55)
    add('riser', 10.0 - 4.0 + 0.2, 0.55)
    add('whoosh', 9.85, 0.6); add('impact', 10.0, 0.45)
    add('glitch', 11.35, 0.7); add('glitch', 12.9, 0.4)
    add('stamp', 13.24, 0.9); add('impact', 13.24, 0.85)
    add('reverse', 15.4 + WORDS['i4'][7]['t'] - 1.95, 0.6)
    hit = 15.4 + WORDS['i4'][7]['t']
    add('impact', hit, 0.75); add('shimmer', hit, 0.6)
    add('whoosh_long', 21.5, 0.6)
    # 시연
    for s in [10.45, 13.0, 16.6, 39.4, 45.95, 53.9, 61.8, 70.55, 79.7, 81.85, 84.0, 98.15, 109.45]: add('click', S(s), 0.8)
    for s in [10.55, 16.75, 46.0, 54.0, 61.9, 70.65, 79.8, 84.1, 103.25, 116.95]: add('whoosh_soft', S(s), 0.5)
    for s in [27.1, 28.1, 29.67]: add('pop_hi', S(s), 0.45)
    add('ding', S(30.3), 0.55); add('pop', S(16.9), 0.4)
    add('error', S(31.0), 0.5)
    hb = T_I + HOLD_SRC
    add('whoosh', hb + 0.4, 0.55); add('pop', hb + 1.1, 0.5); add('pop', hb + 1.35, 0.5); add('stamp', hb + 5.2, 0.7)
    add('whoosh_soft', hb + HOLD_DUR - 0.5, 0.45)
    for c in CALL:
        if c['label']: add('pop_hi', S(c['s0'] + 0.25), 0.35)
    add('typing', S(75.9), 0.6)
    add('send', S(98.25), 0.75); add('ding', S(99.1), 0.5)
    add('pop', S(103.35), 0.4); add('ding', S(106.0), 0.4)
    # 마무리
    add('whoosh_long', T_O + 0.0, 0.55)
    for i in range(4): add('pop_hi', T_O + VO_OUTRO['o1'] + WORDS['o1'][i]['t'] - 0.05, 0.55)
    add('whoosh', T_O + 5.8, 0.6); add('impact', T_O + 6.1, 0.55); add('shimmer', T_O + 6.15, 0.45)
    add('shimmer', T_O + VO_OUTRO['o2'] + WORDS['o2'][-1]['t'] + 0.5, 0.35)
    plan = dict(total=TOTAL, T_I=T_I, T_O=T_O, hit=hit, hold=[hb, HOLD_DUR], vo=vo, sfx=sfx,
                music=dict(tension=[0.0, 13.3], logo=hit, end=T_O + VO_OUTRO['o2'] + WORDS['o2'][-1]['t'] + 0.6))
    json.dump(plan, open(os.path.join(WORK, 'plan.json'), 'w'), indent=1)
    print('total', round(TOTAL, 2), 'T_O', round(T_O, 2), 'hit', round(hit, 2))


class Renderer:
    def __init__(self):
        self.intro = Intro(); self.outro = Outro(); self.src = Src()
        f0 = src_frame_at(0.0).copy()
        demo_overlays(f0, T_I + 0.0)
        self.home = f0
        self.last = None

    def frame(self, t):
        if t < T_I:
            return self.intro.frame(t, self.home)
        if t < T_O:
            d = t - T_I
            f = self.src.get(src_of_demo(d)).copy()
            demo_overlays(f, t)
            self.last = f
            return f
        if self.last is None:
            f = src_frame_at(SRC_END).copy(); self.last = f
        return self.outro.frame(t - T_O, self.last)


def main():
    cmd = sys.argv[1]
    if cmd == 'plan':
        build_plan(); return
    if cmd == 'preview':
        ts = [float(x) for x in sys.argv[2:]]
        R = Renderer()
        os.makedirs(os.path.join(WORK, 'prev'), exist_ok=True)
        for t in sorted(ts):
            f = R.frame(t)
            cv2.imwrite(os.path.join(WORK, 'prev', f'{t:07.2f}.jpg'), cv2.resize(f, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
        return
    if cmd == 'render':
        out = os.path.join(WORK, 'ad_video_noaudio.mp4')
        n = int(round(TOTAL * FPS))
        start = int(sys.argv[2]) if len(sys.argv) > 2 else 0
        R = Renderer()
        p = subprocess.Popen([FF, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-sws_flags', SWS, '-c:v', 'libx264', '-preset', 'slow', '-crf', '12', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                              '-movflags', '+faststart', out],
                             stdin=subprocess.PIPE)
        import time; t0 = time.time()
        for i in range(n):
            f = R.frame(i / FPS)
            p.stdin.write(np.ascontiguousarray(f).tobytes())
            if i % 600 == 0: print(i, n, round(time.time() - t0), flush=True)
        p.stdin.close(); p.wait(); print('done', out)


if __name__ == '__main__':
    main()
