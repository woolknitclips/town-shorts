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
HIT = {'slam': 4.300, 'kick': 5.214, 'spin': 6.898, 'p1': 8.282, 'p2': 8.578, 'p3': 8.874, 'back': 9.270,
       'upper': 10.344, 'smash': 11.758, 'wall': 12.232, 'land': 12.746, 'drop': 14.276, 'down': 15.276}
BIG = ['slam', 'upper', 'smash', 'wall']
ANVIL_C, BLAZE_C = (0.25, 0.62, 1.0), (1.0, 0.45, 0.15)
MOVES = [  # start, who, name, explanation
    (4.25, 'A', 'QUAKE DROP', 'Leaps in and slams the floor hard enough to crack it.'),
    (5.18, 'B', 'BLAZE KICK', 'Jumps the hammer and kicks before it can lift again.'),
    (6.05, 'A', 'IRON CYCLONE', 'A full spin that turns the hammer into a wall.'),
    (7.95, 'B', 'TRIPLE TAP', 'Three punches in half a second.'),
    (9.22, 'B', 'TAIL WHIP', 'A spinning back kick that knocks weapons aside.'),
    (10.25, 'A', 'SPARK LAUNCHER', 'Drags the hammer for speed, then swings up.'),
    (11.35, 'A', 'SKYFALL SMASH', 'Chases you into the air and ends it.'),
]
DMG = [('B', 'kick', 15), ('A', 'spin', 10), ('B', 'p1', 3), ('B', 'p2', 3), ('B', 'p3', 3), ('B', 'back', 10),
       ('A', 'upper', 30), ('A', 'smash', 32), ('A', 'wall', 28)]   # attacker, hit, damage
VOICE = [(0.15, 'L0', 1.12), (4.25, 'L1', 1.1), (5.2, 'L2', 1.12), (6.05, 'L3', 1.12), (7.95, 'L4', 1.15),
         (9.25, 'L5', 1.12), (10.3, 'L6', 1.12), (11.32, 'L7', 1.15), (12.95, 'L8', 1.0), (14.55, 'L9', 1.0)]
WIN_T = 14.5

def hp(who, t):
    v = 100.0
    for att, h, dmg in DMG:
        if att != who and t >= HIT[h]:
            v -= dmg * min(1, (t - HIT[h]) / 0.25)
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
    text(ctx, 'hammer  vs  fists', W / 2, 330, 40, (0.8, 0.8, 0.85), face='Poppins', stroke=0, alpha=a * 0.9)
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
            col = ANVIL_C if who == 'A' else BLAZE_C
            cy = BAND_Y + BH + 150
            ctx.save(); ctx.translate(W / 2, cy); ctx.scale(s, s); ctx.translate(-W / 2, -cy)
            ctx.set_source_rgba(0.05, 0.05, 0.07, 0.85 * fade); rrect(ctx, 70, cy - 120, W - 140, 220, 26); ctx.fill()
            ctx.set_source_rgba(*col, fade); rrect(ctx, 70, cy - 120, 16, 220, 8); ctx.fill()
            tag = ('ANVIL' if who == 'A' else 'BLAZE') + "'S MOVE"
            text(ctx, tag, 120, cy - 70, 32, (0.75, 0.75, 0.8), face='Poppins', align='l', stroke=0, alpha=fade)
            text(ctx, name, 120, cy + 26, 84, col, align='l', stroke=10, alpha=fade, italic_skew=0.1)
            text(ctx, expl, 120, cy + 74, 32, (1, 1, 1), face='Poppins', align='l', stroke=0, alpha=fade)
            ctx.restore()
    # K.O. stamp over the band at the wall slam
    age = t - HIT['wall']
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
    power = {'slam': 0.9, 'kick': 0.5, 'spin': 0.6, 'p1': 0.25, 'p2': 0.25, 'p3': 0.3, 'back': 0.55, 'upper': 0.8,
             'smash': 1.0, 'wall': 1.0, 'land': 0.6, 'drop': 0.25, 'down': 0.2}
    for k, ht in HIT.items():
        add(fx, thump(power[k]), ht)
        if k in ('slam', 'wall', 'smash'):
            add(fx, rumble(1.2), ht, 0.5)
    for at, dur in ((3.85, 0.4), (6.15, 0.7), (9.95, 0.4), (11.3, 0.45)):   # soft swings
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
