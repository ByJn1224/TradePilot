"""광고 오디오: 배경음악 합성 + 음성 후처리 + 효과음 배치 + 덕킹 -> ad_mix.wav (48kHz 스테레오)"""
import json, os, subprocess, sys
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, sawtooth, lfilter
from scipy.io import wavfile

SR = 48000
WORK = os.environ.get('TP_WORK', r'C:/Users/user/AppData/Local/Temp/claude/s/294504659903/scratchpad')
FF = r'C:/Users/user/AppData/Local/Programs/Python/Python312/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v9.0.2.exe'
plan = json.load(open(os.path.join(WORK, 'plan.json')))
TOTAL = plan['total']; N = int(TOTAL * SR) + SR
rng = np.random.default_rng(11)


def sos(kind, f, order=2): return butter(order, f, kind, fs=SR, output='sos')
def lp(x, f, o=2): return sosfilt(sos('low', f, o), x, axis=0)
def hp(x, f, o=2): return sosfilt(sos('high', f, o), x, axis=0)
def bp(x, lo, hi, o=2): return sosfilt(sos('band', [lo, hi], o), x, axis=0)


def peaking(x, f0, gain_db, q=1.0):
    A = 10 ** (gain_db / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q)
    b = [1 + al * A, -2 * np.cos(w), 1 - al * A]; a = [1 + al / A, -2 * np.cos(w), 1 - al / A]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0)


def ir(dur, decay, bright, seed, pre=0.015):
    r = np.random.default_rng(seed); n = int(SR * dur); t = np.arange(n) / SR
    L = lp(r.standard_normal(n), bright) * np.exp(-t * decay); R = lp(r.standard_normal(n), bright) * np.exp(-t * decay)
    L[:int(pre * SR)] = 0; R[:int((pre + 0.007) * SR)] = 0
    s = np.stack([L, R], 1); return s / np.sqrt((s ** 2).sum() / 2)


def verb(st, wet, **kw):
    h = ir(**kw); out = st.copy()
    for c in range(2): out[:, c] += wet * fftconvolve(st[:, c], h[:, c])[:len(st)]
    return out


def place(buf, x, t, g=1.0):
    s = int(t * SR)
    if s >= len(buf): return
    if s < 0: x = x[-s:]; s = 0
    n = min(len(x), len(buf) - s); buf[s:s + n] += x[:n] * g


def midi(n): return 440.0 * 2 ** ((n - 69) / 12)


# ------------------------------------------------------------------ 음악
def pad_chord(notes, dur, cutoff=2200, att=0.35, rel=0.8, gain=0.08):
    n = int((dur + rel) * SR); t = np.arange(n) / SR
    x = np.zeros((n, 2))
    for i, m in enumerate(notes):
        f = midi(m)
        for d, p in ((-7, -0.6), (0, 0.0), (7, 0.6)):
            ff = f * 2 ** (d / 1200)
            v = sawtooth(2 * np.pi * ff * t + rng.uniform(0, 6.28)) * 0.33
            x[:, 0] += v * (1 - p) / 2; x[:, 1] += v * (1 + p) / 2
    x = lp(x, cutoff, 2)
    env = np.minimum(1, t / att) * np.where(t > dur, np.exp(-(t - dur) / rel * 3), 1)
    return x * env[:, None] * gain / len(notes) * 2


def pluck(m, dur=0.45, gain=0.12, bright=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; f = midi(m)
    x = np.zeros(n)
    for k in range(1, 8):
        if f * k > 9000: break
        x += np.sin(2 * np.pi * f * k * t + k) / k ** 1.1 * np.exp(-t * (6 + k * 3.2 / bright))
    x *= np.minimum(1, t / 0.002)
    return x * gain


def kick(g=0.9):
    t = np.arange(int(0.45 * SR)) / SR
    f = 45 + 110 * np.exp(-t * 32)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)
    x += hp(rng.standard_normal(len(t)), 3000) * np.exp(-t * 300) * 0.25
    return np.tanh(x * 1.6) * g


def clap(g=0.35):
    t = np.arange(int(0.35 * SR)) / SR
    n = bp(rng.standard_normal(len(t)), 900, 5500)
    e = np.zeros(len(t))
    for d in (0, 0.009, 0.018):
        e += (t >= d) * np.exp(-(t - d).clip(0) * 60)
    e += np.exp(-t * 14) * 0.35
    tone = np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30) * 0.4
    return (n * e + tone) * g


def hat(g=0.08, open_=False):
    t = np.arange(int((0.25 if open_ else 0.06) * SR)) / SR
    return hp(rng.standard_normal(len(t)), 7500) * np.exp(-t * (14 if open_ else 80)) * g


def crash(g=0.22):
    t = np.arange(int(2.8 * SR)) / SR
    x = hp(rng.standard_normal(len(t)), 4000) * np.exp(-t * 1.6)
    return np.stack([x, hp(rng.standard_normal(len(t)), 4000) * np.exp(-t * 1.6)], 1) * g


def mono2(x, p=0.0):
    return np.stack([x * (1 - p) / 1, x * (1 + p) / 1], 1) * 0.5 if False else np.stack([x * np.cos((p + 1) * np.pi / 4), x * np.sin((p + 1) * np.pi / 4)], 1) * 1.41


def music():
    M = np.zeros((N, 2)); P = np.zeros((N, 2)); D = np.zeros((N, 2))  # 음악 본체 / 잔향 버스 / 드럼
    bpm = 110; beat = 60 / bpm; bar = beat * 4
    hit = plan['hit']; T_I = plan['T_I']; T_O = plan['T_O']; end = plan['music']['end']
    # A. 긴장 (0~13.3): A단조 드론 + 8분 펄스 베이스 + 심장 박동 킥
    tens_end = 13.24
    n = int(tens_end * SR); t = np.arange(n) / SR
    drone = sum(sawtooth(2 * np.pi * midi(m) * t * (1 + d)) for m in (33, 40, 45) for d in (-0.002, 0.002)) / 6
    cut = 180 + 900 * (t / tens_end) ** 2
    # 시간에 따라 열리는 필터: 블록 처리
    out = np.zeros(n); blk = 4800
    for i in range(0, n, blk):
        out[i:i + blk] = lp(drone[max(0, i - 9600):i + blk], cut[i])[-len(drone[i:i + blk]):]
    out *= np.minimum(1, t / 1.5) * 0.35
    M[:n] += mono2(out)
    tb = 0.6
    k = 0
    while tb < tens_end - 0.05:
        f = midi(33)
        ln = int(0.22 * SR); tt = np.arange(ln) / SR
        b = lp(sawtooth(2 * np.pi * f * tt), 400 + 1400 * (tb / tens_end)) * np.exp(-tt * 9) * (0.18 + 0.25 * tb / tens_end)
        place(M, mono2(b), tb)
        if k % 2 == 0 and tb > 4.8:
            place(D, mono2(kick(0.35 + 0.5 * (tb - 4.8) / 8.4)), tb)
        tb += beat / 2; k += 1
    # B. 여백 (13.3 ~ hit): 공기 같은 패드 (F add9)
    pad_b = pad_chord([53, 60, 64, 67, 69], hit - 13.6, cutoff=1500, att=1.5, rel=0.4, gain=0.07)
    place(P, pad_b, 13.6)
    # C. 메인 그루브: C - G - Am - F (마디마다), hit에 첫 마디
    prog = [[48, 55, 60, 64, 67], [43, 55, 59, 62, 67], [45, 57, 60, 64, 69], [41, 57, 60, 65, 69]]
    roots = [36, 31, 33, 29]
    arp_pat = [0, 2, 3, 4, 3, 2, 1, 2]
    groove_end = T_O + 6.1  # 끝 카드 충격음에서 마지막 화음
    tb = hit; bar_i = 0
    while tb < groove_end - 0.01:
        ch = prog[bar_i % 4]; rt = roots[bar_i % 4]
        L = min(bar, groove_end - tb)
        place(P, pad_chord(ch[1:], L, cutoff=2400, att=0.25, rel=0.5, gain=0.075), tb)
        full = tb >= T_I - 0.05
        # 아르페지오 (16분음표)
        for s in range(16):
            ts = tb + s * beat / 4
            if ts >= groove_end: break
            m = ch[1:][arp_pat[s % 8] % 4] + 12
            g = 0.055 if full else 0.065
            p = pluck(m, 0.4, g * (1.0 if s % 4 == 0 else 0.75))
            place(P, mono2(p, -0.35 if s % 2 else 0.35), ts)
        if full:
            # 베이스 8분
            for s in range(8):
                ts = tb + s * beat / 2
                if ts >= groove_end: break
                ln = int(beat / 2 * 0.92 * SR); tt = np.arange(ln) / SR
                f = midi(rt + (12 if s in (3, 7) else 0))
                b = lp(sawtooth(2 * np.pi * f * tt) * 0.6 + np.sin(2 * np.pi * f * tt), 320) * np.minimum(1, tt / 0.004) * np.exp(-tt * 3) * 0.20
                place(M, mono2(b), ts)
            for s in range(4):
                ts = tb + s * beat
                if ts >= groove_end: break
                if s in (0, 2): place(D, mono2(kick(0.55)), ts)
                if s == 1 and True: place(D, mono2(kick(0.3)), ts + beat / 2)
                if s in (1, 3): place(D, mono2(clap(0.22), 0.05), ts)
            for s in range(8):
                ts = tb + s * beat / 2
                if ts >= groove_end: break
                place(D, mono2(hat(0.05 if s % 2 == 0 else 0.075), 0.3), ts)
            for s in range(16):
                ts = tb + s * beat / 4
                if ts >= groove_end: break
                if s % 2: place(D, mono2(hat(0.022), -0.4), ts)
        tb += bar; bar_i += 1
    # 마지막 화음 + 크래시
    place(P, pad_chord([48, 55, 60, 64, 67, 72], 4.5, cutoff=3000, att=0.02, rel=2.0, gain=0.11), groove_end)
    place(M, mono2(kick(0.7)), groove_end)
    place(D, crash(0.16), groove_end)
    for i, m in enumerate([72, 76, 79, 84]):
        place(P, mono2(pluck(m, 1.2, 0.06, bright=2.0), (-0.4, 0.4, -0.2, 0.2)[i]), groove_end + i * 0.06)
    # 잔향: 패드·플럭 버스
    P = verb(P, 0.55, dur=2.6, decay=2.0, bright=6000, seed=3)
    # 스테레오 딜레이 (점8분)
    dl = int(beat * 0.75 * SR)
    Pd = np.zeros_like(P); Pd[dl:, 0] = P[:-dl, 1] * 0.22; Pd[dl * 2:, 1] = P[:-dl * 2, 0] * 0.15
    mus = M + P + lp(Pd, 5000) + D * 0.9
    mus = verb(mus, 0.08, dur=1.0, decay=5, bright=7000, seed=9)
    # 페이드 아웃 (끝)
    tt = np.arange(N) / SR
    mus *= np.clip((TOTAL - tt) / 1.2, 0, 1)[:, None]
    return mus


# ------------------------------------------------------------------ 음성
def load_mp3(path):
    p = subprocess.run([FF, '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True)
    return np.frombuffer(p.stdout, np.float32).astype(np.float64)


def compress(x, thr_db=-22, ratio=3.0, att=0.004, rel=0.12, makeup_db=4):
    env = np.abs(x); a1 = np.exp(-1 / (att * SR)); r1 = np.exp(-1 / (rel * SR))
    # 빠른 포락선 (벡터화 근사: 이동 RMS)
    w = int(0.01 * SR)
    rms = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, 'same') + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    over = np.maximum(0, db - thr_db)
    gr = -over * (1 - 1 / ratio)
    # 부드럽게
    gr = lfilter([1 - r1], [1, -r1], gr)
    return x * 10 ** ((gr + makeup_db) / 20)


def vo_chain(x):
    x = hp(x, 75, 2)
    x = peaking(x, 180, 1.5, 0.8)    # 따뜻함
    x = peaking(x, 3200, 2.5, 0.9)   # 또렷함
    x = peaking(x, 7200, -1.5, 1.5)  # 치찰음 약간 줄임
    x = compress(x)
    st = np.stack([x, x], 1)
    st = verb(st, 0.06, dur=0.45, decay=11, bright=5500, seed=21)  # 작은 방 울림
    return st


def main():
    vo_bus = np.zeros((N, 2)); sfx_bus = np.zeros((N, 2))
    for v in plan['vo']:
        x = load_mp3(os.path.join(WORK, 'vo', v['id'] + '.mp3'))
        place(vo_bus, vo_chain(x), v['t'])
    pk = np.abs(vo_bus).max(); vo_bus *= 0.7 / pk
    for s in plan['sfx']:
        a = np.load(os.path.join(WORK, 'sfx', s['n'] + '.npy')).astype(np.float64)
        place(sfx_bus, a, s['t'], s['g'] * 0.55)
    mus = music()
    mus *= 0.6 / max(1e-9, np.percentile(np.abs(mus), 99.9))
    # 덕킹: 음성이 나오는 동안 음악을 낮춤
    e = np.abs(vo_bus[:, 0])
    w = int(0.03 * SR); e = np.sqrt(np.convolve(e ** 2, np.ones(w) / w, 'same'))
    on = (e > 0.02).astype(np.float64)
    a = np.exp(-1 / (0.06 * SR)); r = np.exp(-1 / (0.45 * SR))
    g = np.zeros_like(on); cur = 0.0
    # 공격/해제 따로 (블록 단위 근사)
    blk = 240
    for i in range(0, len(on), blk):
        target = on[i:i + blk].max()
        k = (1 - a ** blk) if target > cur else (1 - r ** blk)
        cur = cur + (target - cur) * k
        g[i:i + blk] = cur
    duck = 1 - 0.58 * g
    mix = vo_bus + sfx_bus + mus * 0.48 * duck[:, None]
    mix = mix[:int(TOTAL * SR)]
    mix = np.tanh(mix * 1.1) / 1.1
    out = os.path.join(WORK, 'ad_mix.wav')
    wavfile.write(out, SR, (np.clip(mix, -1, 1) * 32767).astype(np.int16))
    wavfile.write(os.path.join(WORK, 'music_only.wav'), SR, (np.clip(mus[:int(TOTAL * SR)] * 0.55, -1, 1) * 32767).astype(np.int16))
    print('wrote', out, round(len(mix) / SR, 2))


if __name__ == '__main__':
    main()
