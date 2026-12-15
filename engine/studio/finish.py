"""Finish a Studio recording of the hair episode into a 9:16 Short.
usage: python3 studio/finish.py RAW.mp4 OUT.mp4 START_SEC CROP_W:CROP_H:X:Y
START_SEC = flash start + 0.5 s (episode t=0). CROP = 9:16 box inside the Studio viewport.
Adds word captions, a few stickers, voice (studio/hair/vo2), soft music and quiet SFX (capped at 30% of voice peak).
"""
import os, sys, math, subprocess
import numpy as np, cv2
import cairocffi as cairo
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from knit import load_wav, write_wav, pluck, boing, SR
import hair
from hair import LINES, N, LEAD

W, H = 1080, 1920
VB, D, WT, SH = hair.timing()
starts = np.concatenate([[0], np.cumsum(D)])
TOTAL = float(sum(D))


def wt(line, word):
    return starts[line] + WT[line][word][1]


HOOK = ('everyone here has the SAME haircut', 0.0, 1.8)
# (text, x, y, start, end, rgb, size, angle)
STICKERS = [
    ('FREE!', 0.72, 0.30, wt(1, 2), wt(1, 2) + 1.2, (1, 0.85, 0.1), 96, 0.15),
    ('"the usual"', 0.5, 0.28, wt(2, 9), wt(2, 9) + 1.4, (1, 1, 1), 88, -0.08),
    ('BLUE?!', 0.5, 0.30, wt(4, 3), wt(4, 3) + 1.3, (0.25, 0.65, 1), 120, 0.1),
    ('NEW RULE', 0.5, 0.26, wt(7, 0), wt(7, 1) + 1.0, (1, 0.3, 0.3), 104, -0.06),
    ('weird hair only', 0.5, 0.28, wt(11, 7), wt(11, 7) + 1.5, (0.4, 1, 0.5), 84, 0.07),
    ('HE HAS HAIR??', 0.5, 0.27, wt(12, 13), wt(12, 13) + 1.2, (0.8, 0.5, 1), 92, -0.1),
    ('9 COLORS', 0.5, 0.27, wt(17, 11), TOTAL, (1, 0.85, 0.1), 120, 0.08),
]


def font(ctx, size):
    ctx.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)


def outlined(ctx, txt, x, y, col, lw):
    ctx.move_to(x, y); ctx.text_path(txt)
    ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(lw); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.set_source_rgb(*col); ctx.fill()


def word_caption(ctx, t):
    i = int(np.searchsorted(starts, t, 'right') - 1)
    if not (0 <= i < N):
        return
    tl = t - starts[i]
    cur = None
    for wd, a, b in WT[i]:
        if a <= tl < b + 0.1:
            cur = (wd, a)
    if cur is None:
        return
    wd, a = cur
    size = 128 * (0.8 + 0.2 * min(1, (tl - a) / 0.06))
    font(ctx, size); e = ctx.text_extents(wd)
    while e[4] > W - 80:
        size *= 0.9; font(ctx, size); e = ctx.text_extents(wd)
    outlined(ctx, wd, (W - e[4]) / 2, H * 0.72, (1, 1, 1), 18)


def hook(ctx, t):
    txt, a, b = HOOK
    if not (a <= t < b):
        return
    size = 80 * (0.85 + 0.15 * min(1, (t - a) / 0.12))
    font(ctx, size)
    words, lines, cur = txt.split(), [], ''
    for w in words:
        tt = (cur + ' ' + w).strip()
        if ctx.text_extents(tt)[4] > W - 140 and cur:
            lines.append(cur); cur = w
        else:
            cur = tt
    lines.append(cur)
    for k, l in enumerate(lines):
        e = ctx.text_extents(l)
        outlined(ctx, l, (W - e[4]) / 2, 300 + k * size * 1.2, (1, 0.86, 0.1) if 'SAME' in l else (1, 1, 1), 16)


def sticker(ctx, text, x, y, age, life, col, size, ang):
    k = min(1.0, age / 0.22)
    s = max(0.05, 1 + 1.70158 * (k - 1) ** 3 + 0.70158 * (k - 1) ** 2) if k < 1 else 1.0
    alpha = 1.0 if life > 0.25 else max(0.0, life / 0.25)
    ctx.save(); ctx.translate(x * W, y * H); ctx.rotate(ang + 0.07 * math.sin(age * 9)); ctx.scale(s, s)
    ctx.push_group()
    font(ctx, size); e = ctx.text_extents(text)
    outlined(ctx, text, -e[4] / 2 - e[0], e[3] / 2, col, size * 0.16)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha); ctx.restore()


def video(raw, out, start, crop):
    cw, ch, cx, cy = crop
    vf = f'crop={cw}:{ch}:{cx}:{cy},scale={W}:{H}:flags=lanczos,unsharp=5:5:0.6'
    dec = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-ss', f'{start:.3f}', '-i', raw, '-t', f'{TOTAL:.3f}', '-vf', vf,
                            '-r', '30', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', '30',
                            '-i', '-', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out],
                           stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    i = 0
    while True:
        raw_ = dec.stdout.read(W * H * 4)
        if len(raw_) < W * H * 4:
            break
        t = i / 30
        buf[:] = np.frombuffer(raw_, np.uint8).reshape(H, W, 4)
        surf.mark_dirty()
        ctx = cairo.Context(surf)
        hook(ctx, t)
        for (txt, x, y, t0, t1, col, size, ang) in STICKERS:
            if t0 <= t < t1:
                sticker(ctx, txt, x, y, t - t0, t1 - t, col, size, ang)
        word_caption(ctx, t)
        surf.flush(); buf[:, :, 3] = 255
        enc.stdin.write(buf.tobytes()); i += 1
    enc.stdin.close(); enc.wait(); dec.wait()
    return i


# ---------------- audio ----------------
def env(n, a=0.005, d=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def ding():
    n = int(SR * 0.9); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * w for f, w in ((1568, 1), (2093, 0.6), (3136, 0.3)))
    return (x * env(n, 0.002, 0.25) * 0.18).astype(np.float32)


def pop(f0=900, vol=0.09):
    n = int(SR * 0.09); t = np.arange(n) / SR
    f = f0 * (1 + 1.5 * np.exp(-t * 60))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.025) * vol).astype(np.float32)


def blip():
    n = int(SR * 0.18); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * (880 + 900 * (t > 0.08)) * t) * env(n, 0.002, 0.07) * 0.18).astype(np.float32)


def pad_note(freq, dur, vol):
    n = int(SR * dur); t = np.arange(n) / SR
    e = np.minimum(1, t / 0.35) * np.minimum(1, (dur - t) / 0.5)
    x = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2.003 * t) + 0.15 * np.sin(2 * np.pi * freq * 0.5 * t)
    return (x * (1 + 0.08 * np.sin(2 * np.pi * 4.5 * t)) * e * vol).astype(np.float32)


def music(total, swell_at, bpm=96):
    out = np.zeros(int(SR * (total + 2)), np.float32)
    bar = 4 * 60 / bpm
    prog = [[0, 4, 7], [-5, -1, 2], [-3, 0, 4], [-7, -3, 0]]
    base = 261.63
    t, b = 0.0, 0

    def add(s, at):
        a = int(at * SR); out[a:a + len(s)] += s[:len(out) - a]
    while t < total:
        ch = prog[b % 4]; g = 1.0 if t < swell_at else 1.25
        for n_ in ch:
            add(pad_note(base * 2 ** (n_ / 12) / 2, bar + 0.4, 0.035 * g), t)
        add(pad_note(base * 2 ** (ch[0] / 12) / 4, bar, 0.06 * g), t)
        arp = ch + [ch[1] + 12, ch[2], ch[1] + 12, ch[0] + 12, ch[1]]
        for k in range(8):
            add(pluck(base * 2 ** (arp[k % len(arp)] / 12), bar / 4, 0.045 * g), t + k * bar / 8)
        if t >= swell_at:
            for k in (0, 3, 6):
                add(pluck(base * 4 * 2 ** (arp[k % len(arp)] / 12), bar / 2, 0.03), t + k * bar / 8)
        t += bar; b += 1
    out = out[:int(SR * total)]
    return out * np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0))


def audio(out):
    a = music(TOTAL, starts[11]) * 0.9
    vpk = 0
    for i in range(N):
        v = load_wav(f'{hair.OUT}/vo2/p{i}.wav')[int(VB[i][0] * SR):]
        vpk = max(vpk, np.abs(v).max() * 1.15)
        p = int((starts[i] + LEAD) * SR); a[p:p + len(v)] += v[:len(a) - p] * 1.15
    fx = np.zeros_like(a)

    def put(x, t, g=1.0):
        s = int(t * SR); fx[s:s + len(x)] += x[:len(fx) - s] * g
    for (txt, x, y, t0, *_r) in STICKERS:
        put(pop(1000, 0.06), t0)
    put(ding(), wt(4, 3), 0.25)
    put(boing(0.3, 220, 480, 0.045), wt(5, 4))
    put(blip(), wt(10, 2), 0.35)
    put(ding(), wt(17, 11), 0.3)
    cap = 0.3 * vpk
    if np.abs(fx).max() > cap:
        fx *= cap / np.abs(fx).max()
    a = a + fx
    a /= max(1, np.abs(a).max() / 0.95)
    write_wav(out, a)


if __name__ == '__main__':
    raw, out, start = sys.argv[1], sys.argv[2], float(sys.argv[3])
    crop = [int(v) for v in sys.argv[4].split(':')]
    tmpv, tmpa = out + '.v.mp4', out + '.a.wav'
    n = video(raw, tmpv, start, crop)
    audio(tmpa)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmpv, '-i', tmpa, '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', out + '.tmp.mp4'], check=True)
    os.replace(out + '.tmp.mp4', out)
    os.remove(tmpv); os.remove(tmpa)
    print('frames', n, 'total', round(TOTAL, 2))
