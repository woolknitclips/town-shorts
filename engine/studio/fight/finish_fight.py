"""Rebuild a Studio fight recording at exact 30 fps from its frame codes, then dress it as a vertical Short:
16:9 action band, title, health bars, move cards with explanations, winner card, glow, chromatic impact frames,
deep announcer, music and capped impact SFX."""
import json, subprocess, math, sys, os
import numpy as np, cv2
import cairocffi as cairo

SRC, CODES, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = 1080, 1920
FPS = 30
SR = 48000
d = json.load(open(CODES))
fl = d['flash']; x0, y0, x1, y1 = d['bbox']
codes = [None if c is None or c > 200 else 2 * c for c in d['codes']]
vw = x1 - x0 + 1
bh = int(round(vw * 9 / 16)); by0 = (y0 + y1) // 2 - bh // 2
BW, BH = 1080, 608
BAND_Y = 600                         # title above, health bars, band, move card below
TOTAL = max(c for c in codes if c is not None) - 0.4
N = int(TOTAL * FPS)

# output frame k -> recorded frame index (nearest code)
valid = [(c, i) for i, c in enumerate(codes) if c is not None]
cs = np.array([c for c, _ in valid]); ix = np.array([i for _, i in valid])
pick = []
for k in range(N):
    j = int(np.argmin(np.abs(cs - k / FPS)))
    pick.append(int(ix[j]) + fl)

# ---------------------------------------------------------------- timeline (real seconds)
HITS = [(2.920,4,'X'),(3.766,1,'B'),(3.897,1,'B'),(4.028,2,'B'),(4.184,2,'B'),(4.490,3,'B'),(4.796,2,'B'),(5.352,3,'A'),
 (5.498,2,'A'),(5.584,2,'A'),(5.670,3,'A'),(6.076,2,'A'),(6.282,2,'A'),(6.438,3,'A'),(6.794,3,'A'),(7.530,3,'B'),(8.126,2,'B'),
 (8.312,3,'B'),(8.538,2,'B'),(8.824,2,'B'),(9.130,1,'B'),(9.311,1,'B'),(9.492,2,'B'),(9.748,3,'B'),(10.074,4,'B'),(10.970,3,'A'),
 (11.176,3,'A'),(11.682,3,'A'),(11.998,3,'A'),(12.774,4,'A'),(13.340,3,'A'),(13.796,4,'A'),(15.492,1,'X'),(16.323,1,'X')]
HIT = {f'h{i}': h[0] for i, h in enumerate(HITS)}
SIZE = {f'h{i}': h[1] for i, h in enumerate(HITS)}
BIG = [k for k in HIT if SIZE[k] >= 4] + ['h13', 'h24', 'h25', 'h30']
INVERT = [2.920, 10.074, 12.774, 13.796]     # manga-style negative impact frames
WALL_T = 13.796
ANVIL_C, BLAZE_C = (0.25, 0.62, 1.0), (1.0, 0.45, 0.15)
MOVES = [
    (2.55, 'X', 'HEAVY CLASH', 'Hammer meets fist at full speed.'),
    (3.65, 'B', 'INFERNO RUSH', 'Four rapid hits, then a spin kick into the floor.'),
    (5.20, 'A', 'FAULT LINE', 'Slams the ground and sends a shockwave racing out.'),
    (5.95, 'A', 'IRON CYCLONE', 'Two spins, then a home run into the wall.'),
    (7.40, 'B', 'OVERDRIVE', 'Blaze powers up. Every hit gets faster.'),
    (8.00, 'B', 'METEOR CHAIN', 'Knee, hammer fist, launch, three air hits, drop kick.'),
    (10.85, 'A', 'RISING ANVIL', 'Bursts out of the crater with a launching swing.'),
    (11.45, 'A', 'SKYFALL DOUBLE', 'Two smashes from the sky, then into the wall.'),
]
VOICE = [(0.1, 'L0', 1.3), (3.65, 'N1', 1.15), (5.15, 'N2', 1.15), (7.4, 'N3', 1.2), (8.7, 'N4', 1.15), (10.8, 'N5', 1.15),
         (12.1, 'N6', 1.15), (13.85, 'L8', 1.0), (15.1, 'L9', 1.0)]
WIN_T = 15.05
# damage: weighted by hit size; Blaze is out at the wall, Anvil survives on a sliver
_w = {'A': 0.0, 'B': 0.0}
for t_, s_, w_ in HITS:
    if w_ in _w: _w[w_] += s_ ** 1.5
DMG = [(w_, t_, (100.0 if w_ == 'A' else 78.0) * s_ ** 1.5 / _w[w_]) for t_, s_, w_ in HITS if w_ in _w]

def hp(who, t):
    v = 100.0
    for att, ht, dmg in DMG:
        if att != who and t >= ht:
            v -= dmg * min(1, (t - ht) / 0.2)
    return max(0.0, v)

def lag_hp(who, t):  # white "recent damage" bar that drains after a delay
    return hp(who, t - 0.45)

# ---------------------------------------------------------------- drawing helpers
def font(ctx, face, size, bold=True):
    ctx.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)

def text(ctx, s, x, y, size, col, face='Anton', align='c', stroke=10, alpha=1.0, italic_skew=0.0):
    font(ctx, face, size)
    e = ctx.text_extents(s)
    if align == 'c': x -= e[4] / 2
    elif align == 'r': x -= e[4]
    ctx.save()
    if italic_skew:
        ctx.translate(x, y); ctx.transform(cairo.Matrix(1, 0, -italic_skew, 1, 0, 0)); ctx.move_to(0, 0)
    else:
        ctx.move_to(x, y)
    ctx.text_path(s)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if stroke:
        ctx.set_source_rgba(0, 0, 0, alpha); ctx.set_line_width(stroke); ctx.stroke_preserve()
    ctx.set_source_rgba(*col, alpha); ctx.fill()
    ctx.restore()
    return e[4]

def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()

def back_out(u):
    c = 1.70158
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2

def overlay(ctx, t):
    # title
    a = min(1, t / 0.5)
    text(ctx, 'ANVIL', W / 2 - 60, 250, 132, ANVIL_C, align='r', stroke=14, alpha=a, italic_skew=0.12)
    text(ctx, 'VS', W / 2, 238, 70, (1, 1, 1), stroke=10, alpha=a)
    text(ctx, 'BLAZE', W / 2 + 60, 250, 132, BLAZE_C, align='l', stroke=14, alpha=a, italic_skew=0.12)
    text(ctx, 'who wins?', W / 2, 330, 40, (0.8, 0.8, 0.85), face='Poppins', stroke=0, alpha=a * 0.9)
    # health bars just above the band
    yb = BAND_Y - 70
    for who, col, left in (('A', ANVIL_C, True), ('B', BLAZE_C, False)):
        bw, bh2 = 440, 30
        bx = 60 if left else W - 60 - bw
        ctx.set_source_rgba(0, 0, 0, 0.75); rrect(ctx, bx - 4, yb - 4, bw + 8, bh2 + 8, 10); ctx.fill()
        ctx.set_source_rgba(0.2, 0.2, 0.24, 1); rrect(ctx, bx, yb, bw, bh2, 7); ctx.fill()
        lv, v = lag_hp(who, t) / 100, hp(who, t) / 100
        def bar(frac, rgb):
            if frac <= 0: return
            w = bw * frac
            x = bx if left else bx + bw - w
            ctx.set_source_rgb(*rgb); rrect(ctx, x, yb, max(w, 14), bh2, 7); ctx.fill()
        bar(lv, (1, 1, 1)); bar(v, col)
        text(ctx, 'ANVIL' if who == 'A' else 'BLAZE', bx if left else bx + bw, yb - 14, 38, col,
             align='l' if left else 'r', stroke=7)
    # move cards
    for mi, (st, who, name, expl) in enumerate(MOVES):
        age = t - st
        life = 1.75
        if mi + 1 < len(MOVES): life = min(life, MOVES[mi + 1][0] - st)
        if 0 <= age < life:
            u = min(1, age / 0.22); s = back_out(u)
            fade = 1 if age < life - 0.25 else (life - age) / 0.25
            col = ANVIL_C if who == 'A' else (BLAZE_C if who == 'B' else (1, 1, 1))
            cy = BAND_Y + BH + 150
            ctx.save(); ctx.translate(W / 2, cy); ctx.scale(s, s); ctx.translate(-W / 2, -cy)
            ctx.set_source_rgba(0.05, 0.05, 0.07, 0.85 * fade); rrect(ctx, 70, cy - 120, W - 140, 220, 26); ctx.fill()
            ctx.set_source_rgba(*col, fade); rrect(ctx, 70, cy - 120, 16, 220, 8); ctx.fill()
            tag = {'A': "ANVIL'S MOVE", 'B': "BLAZE'S MOVE", 'X': 'BOTH'}[who]
            text(ctx, tag, 120, cy - 70, 32, (0.75, 0.75, 0.8), face='Poppins', align='l', stroke=0, alpha=fade)
            text(ctx, name, 120, cy + 26, 84, col, align='l', stroke=10, alpha=fade, italic_skew=0.1)
            text(ctx, expl, 120, cy + 74, 32, (1, 1, 1), face='Poppins', align='l', stroke=0, alpha=fade)
            ctx.restore()
    for it in INVERT:
        if 0.0 <= t - it < 0.1:
            text(ctx, 'IMPACT', W / 2, BAND_Y + BH - 30, 46, (1, 1, 1), face='Poppins', stroke=6)
    # K.O. stamp over the band at the wall slam
    age = t - WALL_T
    if 0.05 <= age < 1.5:
        u = min(1, (age - 0.05) / 0.18); s = 2.2 - 1.2 * back_out(u)
        fade = 1 if age < 1.25 else (1.5 - age) / 0.25
        ctx.save(); ctx.translate(W / 2, BAND_Y + BH / 2); ctx.scale(s, s); ctx.rotate(-0.08)
        text(ctx, 'K.O.', 0, 70, 220, (1, 0.85, 0.15), stroke=22, alpha=fade, italic_skew=0.12)
        ctx.restore()
    # winner card
    age = t - WIN_T
    if age >= 0:
        u = min(1, age / 0.3); s = back_out(u)
        cy = BAND_Y + BH + 170
        ctx.save(); ctx.translate(W / 2, cy); ctx.scale(s, s); ctx.translate(-W / 2, -cy)
        ctx.set_source_rgba(0.05, 0.05, 0.07, 0.9); rrect(ctx, 90, cy - 150, W - 180, 290, 30); ctx.fill()
        text(ctx, 'WINNER', W / 2, cy - 72, 64, (1, 0.85, 0.2), stroke=9)
        text(ctx, 'ANVIL', W / 2, cy + 100, 150, ANVIL_C, stroke=16, italic_skew=0.1)
        ctx.restore()

# ---------------------------------------------------------------- band post-processing
vig = None
def post_band(band, t):
    global vig
    if vig is None:
        yy, xx = np.mgrid[0:BH, 0:BW]
        r = np.sqrt(((xx - BW / 2) / (BW / 2)) ** 2 + ((yy - BH / 2) / (BH / 2)) ** 2)
        vig = np.clip(1 - 0.32 * np.clip(r - 0.55, 0, 1) ** 1.6, 0, 1).astype(np.float32)
        vig = cv2.merge([vig, vig, vig])
    # glow: bright parts blurred at quarter size and added back
    small = cv2.resize(band, (BW // 4, BH // 4), interpolation=cv2.INTER_AREA)
    br = cv2.subtract(small, (175, 175, 175, 0))
    br = cv2.GaussianBlur(br, (0, 0), 6)
    glow = cv2.resize(br, (BW, BH), interpolation=cv2.INTER_LINEAR)
    band = cv2.addWeighted(band, 1.0, glow, 1.6, 0)
    # chromatic split + white flash right after impacts
    ca, fl_ = 0.0, 0.0
    for k, ht in HIT.items():
        a = t - ht
        if 0 <= a < 0.22:
            ca = max(ca, (14 if k in BIG else 7) * (1 - a / 0.22))
        if k in BIG and 0 <= a < 0.07:
            fl_ = max(fl_, 0.55 * (1 - a / 0.07))
    if ca > 0.5:
        b, g, r = cv2.split(band)
        s = int(round(ca))
        M1 = np.float32([[1 + s / BW, 0, -s / 2], [0, 1, 0]]); M2 = np.float32([[1 - s / BW, 0, s / 2], [0, 1, 0]])
        r = cv2.warpAffine(r, M1, (BW, BH), borderMode=cv2.BORDER_REPLICATE)
        b = cv2.warpAffine(b, M2, (BW, BH), borderMode=cv2.BORDER_REPLICATE)
        band = cv2.merge([b, g, r])
    band = (band.astype(np.float32) * vig).astype(np.uint8)
    for it in INVERT:
        a = t - it
        if 0.0 <= a < 0.1:
            g = cv2.cvtColor(band, cv2.COLOR_BGR2GRAY)
            g = cv2.normalize(g, None, 0, 255, cv2.NORM_MINMAX)
            _, g = cv2.threshold(g, 150, 255, cv2.THRESH_BINARY)
            band = cv2.cvtColor(255 - g, cv2.COLOR_GRAY2BGR)
    if fl_ > 0:
        band = cv2.addWeighted(band, 1 - fl_, np.full_like(band, 255), fl_, 0)
    return band

def video(tmp):
    need = {}
    for k, fi in enumerate(pick): need.setdefault(fi, []).append(k)
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-vf', f'crop={vw}:{bh}:{x0}:{by0},scale={BW}:{BH}:flags=lanczos',
                            '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    frames = {}
    i = 0; last = max(pick)
    fs = BW * BH * 3
    while i <= last:
        b = dec.stdout.read(fs)
        if len(b) < fs: break
        if i in need: frames[i] = np.frombuffer(b, np.uint8).reshape(BH, BW, 3).copy()
        i += 1
    dec.stdout.close(); dec.wait()
    enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS),
                            '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp],
                           stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    bgtop = np.zeros((H, W, 3), np.uint8); bgtop[:] = (14, 12, 12)
    for k in range(N):
        t = k / FPS
        band = post_band(frames[pick[k]], t)
        canvas = bgtop.copy()
        canvas[BAND_Y:BAND_Y + BH] = band
        buf[:, :, :3] = canvas; buf[:, :, 3] = 255
        surf.mark_dirty()
        ctx = cairo.Context(surf); overlay(ctx, t); surf.flush()
        enc.stdin.write(buf.tobytes())
    enc.stdin.close(); enc.wait()

# ---------------------------------------------------------------- audio
def load(path):
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(out, np.float32).copy()

def announcer(name, tempo):
    # deeper (-2.5 semitones, same length), a touch faster, arena echo
    f = 2 ** (-2.5 / 12)
    af = (f'asetrate={int(24000 * f)},aresample=48000,atempo={1 / f:.4f},atempo={tempo},'
          'highpass=f=70,acompressor=threshold=-18dB:ratio=4:attack=5:release=80,'
          'aecho=0.85:0.55:55|110|190:0.28|0.18|0.1,volume=1.4')
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'vo/{name}.wav', '-af', af, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True).stdout
    return np.frombuffer(out, np.float32).copy()

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)

def thump(power):
    n = int(SR * (0.5 + 0.4 * power)); t = np.arange(n) / SR
    f = 48 + 120 * np.exp(-t * 22)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.12 + 0.15 * power)
    noise = np.random.default_rng(int(power * 100)).normal(0, 1, n)
    crack = (noise - np.convolve(noise, np.ones(6) / 6, 'same')) * env(n, 0.0005, 0.02 + 0.02 * power) * 0.5
    y = np.tanh(2.2 * (x + crack)) * (0.5 + 0.5 * power)
    return y.astype(np.float32)

def rumble(dur):
    n = int(SR * dur); rng = np.random.default_rng(9)
    x = np.convolve(rng.normal(0, 1, n), np.ones(220) / 220, 'same') * 6
    return (x * env(n, 0.01, dur / 3)).astype(np.float32)

def swish(dur):
    n = int(SR * dur); t = np.arange(n) / SR; rng = np.random.default_rng(3)
    x = rng.normal(0, 1, n); x = np.convolve(x, np.ones(18) / 18, 'same') - np.convolve(x, np.ones(90) / 90, 'same')
    return (x * np.sin(np.pi * t / dur) ** 2 * 0.6).astype(np.float32)

def music(total):
    bpm = 140; beat = 60 / bpm
    n = int(SR * (total + 1)); out = np.zeros(n, np.float32)
    def add(x, at, g=1.0):
        s = int(at * SR); e = min(n, s + len(x)); out[s:e] += x[:e - s] * g
    kick_n = int(SR * 0.3); tk = np.arange(kick_n) / SR
    kick = np.sin(2 * np.pi * np.cumsum(45 + 90 * np.exp(-tk * 30)) / SR) * env(kick_n, 0.001, 0.12)
    hat_n = int(SR * 0.05); hn = np.random.default_rng(1).normal(0, 1, hat_n)
    hat = (hn - np.convolve(hn, np.ones(4) / 4, 'same')) * env(hat_n, 0.0005, 0.012)
    roots = [55.0, 55.0, 65.41, 49.0]          # A A C G (minor, driving)
    b = 0
    t = 2.0                                    # drums enter after the intro call
    while t < total - 0.6:
        bar = b // 4
        r = roots[bar % 4]
        add(kick, t, 0.55)
        add(hat, t + beat / 2, 0.12)
        bn = int(SR * beat); tb = np.arange(bn) / SR
        bass = (np.sign(np.sin(2 * np.pi * r * tb)) * 0.5 + np.sin(2 * np.pi * r * tb)) * env(bn, 0.004, beat * 0.6)
        add(np.convolve(bass, np.ones(20) / 20, 'same').astype(np.float32), t, 0.16)
        for k in range(2):
            an = int(SR * beat / 2); ta = np.arange(an) / SR
            fr = r * 4 * (1.5 if (b + k) % 3 == 0 else (1.2 if (b + k) % 3 == 1 else 2))
            add((np.sin(2 * np.pi * fr * ta) * env(an, 0.002, 0.08)).astype(np.float32), t + k * beat / 2, 0.05)
        t += beat; b += 1
    # intro: low drone + riser
    dn = int(SR * 2.2); td = np.arange(dn) / SR
    drone = (np.sin(2 * np.pi * 55 * td) + 0.5 * np.sin(2 * np.pi * 82.4 * td)) * np.minimum(1, td / 0.6) * 0.12
    add(drone.astype(np.float32), 0)
    fade = np.ones(n, np.float32); fe = int((total - 0.2) * SR); fade[fe:] = np.linspace(1, 0, n - fe)
    # duck the music under the winner call
    return out * fade

def audio(path):
    total = N / FPS
    n = int(SR * (total + 0.5))
    voice = np.zeros(n, np.float32); fx = np.zeros(n, np.float32)
    def add(buf, x, at, g=1.0):
        s = int(at * SR); e = min(len(buf), s + len(x)); buf[s:e] += x[:e - s] * g
    for at, name, tempo in VOICE:
        add(voice, announcer(name, tempo), at)
    vpk = np.abs(voice).max()
    voice *= 0.9 / vpk
    for ht, sz, who in HITS:
        add(fx, thump(min(1.0, 0.2 + 0.2 * sz)), ht)
        if sz >= 4:
            add(fx, rumble(1.2), ht, 0.5)
    for at, dur in ((2.6, 0.35), (5.2, 0.15), (5.9, 0.5), (7.75, 0.3), (10.85, 0.2), (11.4, 0.3), (12.5, 0.3), (13.1, 0.25)):   # soft swings
        add(fx, swish(dur), at, 0.25)
    fx *= (0.5 * 0.9) / max(1e-6, np.abs(fx).max())      # SFX peaks stay at half the announcer's peak
    mus = music(total)[:n]
    mus = np.pad(mus, (0, n - len(mus)))
    mus *= 0.32 / max(1e-6, np.abs(mus).max())
    # sidechain-ish ducking of music under the announcer
    venv = np.convolve(np.abs(voice), np.ones(2400) / 2400, 'same')
    mus *= 1 - 0.45 * np.clip(venv / 0.15, 0, 1)
    mix = voice + fx + mus
    mix /= max(1, np.abs(mix).max() / 0.97)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', path],
                   input=mix.astype(np.float32).tobytes(), check=True)

if __name__ == '__main__':
    tmpv, tmpa = OUT + '.v.mp4', OUT + '.a.wav'
    if '--stills' in sys.argv:
        pass
    video(tmpv)
    audio(tmpa)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', tmpv, '-i', tmpa, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', OUT + '.tmp.mp4'], check=True)
    os.replace(OUT + '.tmp.mp4', OUT)
    print('done', N, 'frames')
