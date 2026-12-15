"""효과음 합성 (48kHz 스테레오 float32 npy + wav). 외부 음원 없이 직접 만든다."""
import numpy as np, sys, os
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile

SR = 48000
rng = np.random.default_rng(7)


def t_(d):
    return np.arange(int(SR * d)) / SR


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, 'low', fs=SR, output='sos'), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, 'high', fs=SR, output='sos'), x)


def env_ad(n, a, d, curve=4.0):
    t = np.arange(n) / SR
    e = np.where(t < a, (t / max(a, 1e-4)), np.exp(-(t - a) / max(d, 1e-4) * curve / 4))
    return e


def reverb_ir(dur=1.6, decay=3.0, bright=6000, seed=1):
    r = np.random.default_rng(seed)
    n = int(SR * dur)
    t = np.arange(n) / SR
    irL = lp(r.standard_normal(n), bright) * np.exp(-t * decay)
    irR = lp(r.standard_normal(n), bright) * np.exp(-t * decay)
    irL[:int(0.012 * SR)] = 0; irR[:int(0.017 * SR)] = 0
    return np.stack([irL, irR], 1) / np.sqrt((irL ** 2).sum())


def add_verb(st, wet=0.2, **kw):
    ir = reverb_ir(**kw)
    n = len(st) + len(ir) - 1
    out = np.zeros((n, 2))
    out[:len(st)] += st
    for c in range(2):
        out[:, c] += wet * fftconvolve(st[:, c], ir[:, c])
    return out


def pan(mono, p=0.0):
    l = np.cos((p + 1) * np.pi / 4); r = np.sin((p + 1) * np.pi / 4)
    return np.stack([mono * l, mono * r], 1) * 1.414


def norm(st, peak=0.9):
    m = np.abs(st).max()
    return st / m * peak if m > 0 else st


def whoosh(d=0.55, lo=300, hi=5000, rev=False, seed=0):
    r = np.random.default_rng(seed)
    n = int(SR * d); t = np.arange(n) / n
    noise = r.standard_normal(n)
    # 시간에 따라 움직이는 대역통과: 짧은 블록 단위로 필터
    out = np.zeros(n)
    blk = 512
    for i in range(0, n, blk):
        k = i / n
        fc = lo * (hi / lo) ** (np.sin(k * np.pi) if not rev else k)
        seg = noise[max(0, i - 2048):i + blk]
        y = bp(seg, max(60, fc * 0.6), min(20000, fc * 1.6))
        out[i:i + blk] = y[-len(noise[i:i + blk]):]
    e = np.sin(np.pi * np.clip(t, 0, 1)) ** 1.6
    if rev:
        e = t ** 2.2 * (t < 0.97) + (t >= 0.97) * (1 - (t - 0.97) / 0.03)
    m = out * e
    p = np.linspace(-0.6, 0.6, n)
    st = np.stack([m * np.cos((p + 1) * np.pi / 4), m * np.sin((p + 1) * np.pi / 4)], 1)
    return norm(add_verb(st, 0.15, dur=0.8, decay=6), 0.8)


def click(seed=0):
    r = np.random.default_rng(seed)
    n = int(SR * 0.05)
    x = hp(r.standard_normal(n), 2500) * np.exp(-np.arange(n) / SR * 260)
    tone = np.sin(2 * np.pi * 2100 * np.arange(n) / SR) * np.exp(-np.arange(n) / SR * 400) * 0.6
    return norm(add_verb(pan(x * 0.7 + tone), 0.08, dur=0.4, decay=10), 0.55)


def pop(f0=900, f1=320, d=0.12):
    t = t_(d)
    f = f1 + (f0 - f1) * np.exp(-t * 40)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t * 28)
    return norm(add_verb(pan(x), 0.12, dur=0.6, decay=8), 0.7)


def tick():
    n = int(SR * 0.03)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 3200 * t) + 0.5 * np.sin(2 * np.pi * 5300 * t)) * np.exp(-t * 300)
    return norm(add_verb(pan(x), 0.1, dur=0.3, decay=12), 0.5)


def impact(d=2.2):
    t = t_(d)
    f = 38 + 70 * np.exp(-t * 9)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.4)
    nb = lp(rng.standard_normal(len(t)), 2500) * np.exp(-t * 18) * 0.7
    body = bp(rng.standard_normal(len(t)), 80, 400) * np.exp(-t * 6) * 0.6
    st = pan(np.tanh((sub + nb + body) * 1.6))
    return norm(add_verb(st, 0.35, dur=2.5, decay=2.2, bright=3000), 0.95)


def riser(d=2.5):
    t = t_(d); k = t / d
    n = hp(rng.standard_normal(len(t)), 800)
    out = np.zeros(len(t)); blk = 1024
    for i in range(0, len(t), blk):
        fc = 600 * (9000 / 600) ** k[i]
        seg = n[max(0, i - 2048):i + blk]
        out[i:i + blk] = bp(seg, fc * 0.7, min(20000, fc * 1.4))[-len(n[i:i + blk]):]
    f = 180 * (4) ** k
    tone = sum(np.sin(2 * np.pi * np.cumsum(f * m) / SR + m) for m in (1, 1.005, 2.0)) * 0.12
    x = (out * 0.9 + tone) * k ** 2.5
    st = np.stack([x, np.roll(x, 240)], 1)
    return norm(add_verb(st, 0.3, dur=1.5, decay=4), 0.75)


def shimmer(d=2.0):
    t = t_(d)
    x = np.zeros(len(t))
    for i, f in enumerate([1568, 2093, 2637, 3136, 4186]):
        x += np.sin(2 * np.pi * f * t + i) * np.exp(-t * (2.2 + i * 0.4)) * (0.9 ** i) * (1 + 0.3 * np.sin(2 * np.pi * (6 + i) * t))
    x *= np.minimum(1, t / 0.01)
    st = np.stack([x, np.roll(x, 380)], 1)
    return norm(add_verb(st, 0.5, dur=2.5, decay=2.5, bright=9000), 0.6)


def ding(notes=(1318.5, 1975.5), gap=0.09):
    d = 1.6; t = t_(d); x = np.zeros(len(t))
    for i, f in enumerate(notes):
        s = int(i * gap * SR); tt = t[:len(t) - s]
        tone = (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(2 * np.pi * 2 * f * tt) + 0.1 * np.sin(2 * np.pi * 3.01 * f * tt)) * np.exp(-tt * 4)
        x[s:] += tone * np.minimum(1, tt / 0.003)
    return norm(add_verb(pan(x), 0.3, dur=1.8, decay=3.5, bright=8000), 0.6)


def error_buzz():
    d = 0.42; t = t_(d); x = np.zeros(len(t))
    for s0 in (0.0, 0.2):
        m = (t >= s0) & (t < s0 + 0.15)
        tt = t[m] - s0
        x[m] = lp(np.sign(np.sin(2 * np.pi * 220 * tt)) * 0.5 + np.sin(2 * np.pi * 110 * tt), 1800) * np.minimum(1, (0.15 - tt) / 0.02) * np.minimum(1, tt / 0.004)
    return norm(add_verb(pan(x), 0.15, dur=0.6, decay=8), 0.55)


def typing(n=8, d=0.9, seed=3):
    r = np.random.default_rng(seed)
    out = np.zeros(int(SR * d) + SR // 10)
    for i in range(n):
        s = int((i / n * d + r.uniform(-0.02, 0.02)) * SR); s = max(0, s)
        k = int(SR * 0.025)
        x = bp(r.standard_normal(k), 1500, 7000) * np.exp(-np.arange(k) / SR * 220) * r.uniform(0.5, 1)
        out[s:s + k] += x
    return norm(add_verb(pan(out, 0.1), 0.08, dur=0.3, decay=12), 0.45)


def glitch(d=0.35, seed=5):
    r = np.random.default_rng(seed)
    n = int(SR * d); x = np.zeros(n); i = 0
    while i < n:
        L = int(r.uniform(0.01, 0.05) * SR)
        f = r.choice([180, 360, 720, 1440, 90])
        tt = np.arange(min(L, n - i)) / SR
        seg = np.sign(np.sin(2 * np.pi * f * tt)) if r.random() < 0.5 else r.standard_normal(len(tt))
        seg = np.round(seg * 4) / 4
        x[i:i + len(tt)] = seg * r.uniform(0.3, 1)
        i += L + int(r.uniform(0, 0.02) * SR)
    return norm(pan(lp(x, 6000)), 0.45)


def send_swoosh():
    a = whoosh(0.7, 400, 7000, rev=True, seed=11)
    b = ding((1760, 2637), 0.07)
    out = np.zeros((max(len(a), int(0.62 * SR) + len(b)), 2))
    out[:len(a)] += a; out[int(0.62 * SR):int(0.62 * SR) + len(b)] += b * 0.6
    return norm(out, 0.75)


def stamp():
    t = t_(0.5)
    thud = np.sin(2 * np.pi * (70 + 120 * np.exp(-t * 30)) * t) * np.exp(-t * 14)
    crack = hp(rng.standard_normal(len(t)), 1200) * np.exp(-t * 60) * 0.6
    return norm(add_verb(pan(np.tanh(2 * (thud + crack))), 0.2, dur=0.9, decay=6), 0.85)


def counter_tick():
    t = t_(0.025)
    x = np.sin(2 * np.pi * 4200 * t) * np.exp(-t * 500)
    return norm(pan(x), 0.25)


ALL = dict(whoosh=lambda: whoosh(0.55), whoosh_long=lambda: whoosh(0.9, 200, 6000, seed=2),
           whoosh_soft=lambda: whoosh(0.45, 500, 3500, seed=4) * 0.6, click=click, pop=pop,
           pop_hi=lambda: pop(1400, 600, 0.09), tick=tick, impact=impact, riser=riser,
           shimmer=shimmer, ding=ding, error=error_buzz, typing=typing, glitch=glitch,
           send=send_swoosh, stamp=stamp, ctick=counter_tick,
           reverse=lambda: whoosh(1.2, 300, 9000, rev=True, seed=9))

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for k, f in ALL.items():
        a = f().astype(np.float32)
        np.save(f'{out}/{k}.npy', a)
        wavfile.write(f'{out}/{k}.wav', SR, (a * 32767).astype(np.int16))
        print(k, round(len(a) / SR, 2))
