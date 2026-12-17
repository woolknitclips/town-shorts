"""Engagement pass on a finished episode: hook title, zoom punches, shake, flash, SFX."""
import math, subprocess, sys, os
import numpy as np, cv2
import cairocffi as cairo
sys.argv = ['x', 'none']
exec(open('ep18.py').read().split("if __name__")[0])

SRC, OUTF = 'ep18/final.mp4', 'ep18/final_post.mp4'

starts = np.concatenate([[0], np.cumsum(D)])


def wt(line, word):
    return starts[line] + WT[line][word][1]


# events (global seconds)
PUNCH = [wt(2, 7), wt(3, 7), wt(8, 4), wt(9, 8), wt(15, 7)]
SHAKE = [(wt(4, 7), 0.25)]
FLASH = []
IMPACT = [wt(9, 8)]          # black-and-white impact frame on the reveal (the oak hums)
HOOK = ('if nobody sings, the FOREST walks in', 0.0, 2.0)


def punch_scale(t):
    s = 1.0
    for p in PUNCH:
        d = t - p
        if 0 <= d < 0.08:
            s = max(s, 1.0 + 0.16 * d / 0.08)
        elif 0.08 <= d < 0.6:
            s = max(s, 1.0 + 0.16 * (1 - (d - 0.08) / 0.52) ** 2)
    return s


def shake(t):
    for st, du in SHAKE:
        if st <= t < st + du:
            a = 14 * (1 - (t - st) / du)
            return a * math.sin(t * 71), a * math.cos(t * 53)
    return 0, 0


def hook(ctx, t):
    txt, a, b = HOOK
    if not (a <= t < b):
        return
    pop = min(1, (t - a) / 0.12)
    ctx.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    size = 82 * (0.85 + 0.15 * pop)
    ctx.set_font_size(size)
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
        x, y = (W - e[4]) / 2, 300 + k * size * 1.2
        ctx.move_to(x, y); ctx.text_path(l)
        ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(16); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
        ctx.set_source_rgb(1, 0.86, 0.1) if 'FOREST' in l else ctx.set_source_rgb(1, 1, 1)
        ctx.fill()


def video():
    dec = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', SRC, '-f', 'rawvideo', '-pix_fmt', 'bgra', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', '30',
                            '-i', '-', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', OUTF + '.v.mp4'],
                           stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    i = 0
    while True:
        raw = dec.stdout.read(W * H * 4)
        if len(raw) < W * H * 4:
            break
        t = i / 30
        fr = np.frombuffer(raw, np.uint8).reshape(H, W, 4)
        s = punch_scale(t); dx, dy = shake(t)
        if s != 1.0 or dx or dy:
            M = np.float32([[s, 0, (1 - s) * W / 2 + dx], [0, s, (1 - s) * H * 0.45 + dy]])
            fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        buf[:] = fr
        for f0 in IMPACT:
            if 0 <= t - f0 < 0.1:
                g = cv2.cvtColor(np.ascontiguousarray(buf[:, :, :3]), cv2.COLOR_BGR2GRAY)
                bw = np.where(g > 150, 255, 0).astype(np.uint8)
                buf[:, :, 0] = bw; buf[:, :, 1] = bw; buf[:, :, 2] = bw
        for f0 in FLASH:
            d = t - f0
            if 0 <= d < 0.25:
                a = int(255 * 0.8 * (1 - d / 0.25))
                buf[:, :, :3] = cv2.addWeighted(buf[:, :, :3], 1 - a / 255, np.full_like(buf[:, :, :3], 255), a / 255, 0)
        surf.mark_dirty()
        ctx = cairo.Context(surf); hook(ctx, t); surf.flush()
        buf[:, :, 3] = 255
        enc.stdin.write(buf.tobytes())
        i += 1
    enc.stdin.close(); enc.wait(); dec.wait()


# ---------------- SFX ----------------
def env(n, a=0.005, d=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def boom():
    n = int(SR * 1.2); t = np.arange(n) / SR
    f = 60 + 90 * np.exp(-t * 18)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.35)
    x += 0.4 * np.tanh(3 * x)
    return (x * 0.55).astype(np.float32)


def ding():
    n = int(SR * 0.9); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * w for f, w in ((1568, 1), (2093, 0.6), (3136, 0.3)))
    return (x * env(n, 0.002, 0.25) * 0.18).astype(np.float32)


def rimshot():
    out = np.zeros(int(SR * 1.3), np.float32)
    rng = np.random.default_rng(4)
    for k, tt in enumerate((0.0, 0.18, 0.42)):
        n = int(SR * 0.25); t = np.arange(n) / SR
        snare = (rng.normal(0, 1, n) * 0.6 + np.sin(2 * np.pi * 190 * t)) * env(n, 0.001, 0.06) * 0.3
        a = int(tt * SR); out[a:a + n] += snare
    n = int(SR * 0.85); cym = np.random.default_rng(5).normal(0, 1, n)
    cym = (cym - np.convolve(cym, np.ones(6) / 6, 'same')) * env(n, 0.001, 0.3) * 0.25
    a = int(0.42 * SR); out[a:a + n] += cym
    return out


def sting():
    n = int(SR * 1.4); t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) for f in (110, 130.8, 155.6, 220)) * env(n, 0.01, 0.7) * 0.12
    return x.astype(np.float32)


def cheer(dur=2.4):
    n = int(SR * dur); rng = np.random.default_rng(8)
    x = rng.normal(0, 1, n)
    x = np.convolve(x, np.ones(12) / 12, 'same') - np.convolve(x, np.ones(80) / 80, 'same')
    am = 0.6 + 0.4 * np.abs(np.sin(np.arange(n) / SR * 9))
    shape = np.minimum(1, np.arange(n) / (SR * 0.3)) * np.minimum(1, (n - np.arange(n)) / (SR * 0.6))
    out = x * am * shape * 0.9
    for k in range(10):  # whoops
        a = int(rng.uniform(0.1, dur - 0.6) * SR); m = int(SR * 0.35); tt = np.arange(m) / SR
        f = rng.uniform(500, 900) + 300 * np.sin(tt * 9)
        out[a:a + m] += np.sin(2 * np.pi * np.cumsum(f) / SR) * env(m, 0.03, 0.12) * 0.05
    return out.astype(np.float32)


def crickets(dur=1.6):
    n = int(SR * dur); t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for k in range(5):
        st = 0.1 + k * 0.3
        m = (t >= st) & (t < st + 0.16)
        x[m] += (np.sin(2 * np.pi * 4300 * t[m]) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 45 * t[m])))).astype(np.float32) * 0.05
    return x


def coin_shower(dur=1.4, n=14, seed=3):
    out = np.zeros(int(SR * (dur + 1)), np.float32); rng = np.random.default_rng(seed)
    for k in range(n):
        d = ding() * rng.uniform(0.3, 0.7)
        a = int(rng.uniform(0, dur) * SR); out[a:a + len(d)] += d[:len(out) - a]
    return out


def blip():
    n = int(SR * 0.18); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * (880 + 900 * (t > 0.08)) * t) * env(n, 0.002, 0.07) * 0.18).astype(np.float32)


def pop(f0=900, vol=0.09):
    n = int(SR * 0.09); t = np.arange(n) / SR
    f = f0 * (1 + 1.5 * np.exp(-t * 60))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.025) * vol).astype(np.float32)


def soft_boing(vol=0.08):
    return boing(0.3, 220, 480, vol)


def snore(vol=0.05):
    n = int(SR * 1.2); t = np.arange(n) / SR
    x = np.random.default_rng(6).normal(0, 1, n)
    x = np.convolve(x, np.ones(60) / 60, 'same')
    return (x * np.sin(np.pi * np.clip(t / 1.2, 0, 1)) ** 2 * vol * 6).astype(np.float32)


def jingle(vol=0.06):
    """the new truck's little horn song: five soft plucked notes."""
    notes = [523.25, 659.25, 783.99, 659.25, 1046.5]
    out = np.zeros(int(SR * 1.3), np.float32)
    for k, f in enumerate(notes):
        x = pluck(f, 0.3, vol); p = int(k * 0.16 * SR); out[p:p + len(x)] += x[:len(out) - p]
    return out


def hum(vol=0.07):
    """the oak humming Gramps' song: soft low sine notes, the third one a little flat (his exact off-key)."""
    notes_ = [196.0, 220.0, 239.0, 207.0, 196.0]
    out = np.zeros(int(SR * 2.2), np.float32)
    for k, f in enumerate(notes_):
        n = int(SR * 0.42); t = np.arange(n) / SR
        ff = f * (1 + 0.006 * np.sin(2 * np.pi * 5 * t))
        x = np.sin(2 * np.pi * np.cumsum(ff) / SR) + 0.25 * np.sin(4 * np.pi * np.cumsum(ff) / SR)
        x *= np.minimum(1, t / 0.06) * np.minimum(1, (0.42 - t) / 0.1)
        p = int(k * 0.4 * SR); out[p:p + n] += (x * vol).astype(np.float32)[:len(out) - p]
    return out


def audio():
    """small, quiet SFX only (user request): soft pops, boings, light dings and blips. No booms, no noise bursts
    (no whooshes, crowd cheers or snores). The whole SFX layer is capped well below the narration."""
    base = load_wav('ep18/audio.wav')
    base = np.concatenate([base, np.zeros(int(SR * 0.5), np.float32)])
    fx = np.zeros_like(base)

    def put(x, t, g=1.0):
        s = int(t * SR); fx[s:s + len(x)] += x[:len(fx) - s] * g
    put(ding(), wt(2, 7), 0.22)                       # +1000 AURA
    put(soft_boing(0.04), wt(3, 7))                   # washed
    put(pop(700, 0.05), wt(4, 7))                     # the oak hits the fence (a small knock)
    put(blip(), wt(5, 3), 0.3)                        # LIP SYNC
    put(crickets(1.4), starts[7] + 0.1, 0.4)          # midnight
    put(crickets(1.0), starts[8] + 0.2, 0.3)
    put(blip(), starts[8] + shot_off(8, 1) + 0.9, 0.25)   # OWLS.
    put(hum(), wt(9, 8), 0.8)                         # the oak hums his song, off-key
    put(hum(), starts[10] + 0.1, 0.6)
    put(pop(1200, 0.05), starts[12] + shot_off(12, 1) + 0.2)   # hearts
    put(pop(1300, 0.045), starts[12] + shot_off(12, 1) + 0.45)
    put(soft_boing(0.04), wt(15, 7))                  # clipboard drop
    put(ding(), starts[15] + shot_off(15, 1) + 0.5, 0.2)   # W
    voice_peak = max(np.abs(load_wav(f'ep18/vo2/p{k}.wav')).max() for k in range(N)) * 1.15
    cap = 0.3 * voice_peak                    # SFX peaks stay under ~30% of the loudest narration peak
    if np.abs(fx).max() > cap:
        fx *= cap / np.abs(fx).max()
    a = base + fx
    a /= max(1, np.abs(a).max() / 0.97)
    write_wav('ep18/audio_post.wav', a)


if __name__ == '__main__':
    if not os.path.exists(OUTF + '.v.mp4'):
        video()
    audio()
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', OUTF + '.v.mp4', '-i', 'ep18/audio_post.wav', '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', OUTF], check=True)
    print('done')
