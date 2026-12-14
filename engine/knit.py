"""Knitted-style short video engine.
Draw a scene with cairo at full size (1080x1920), it is turned into knitted stitches,
then 'button' eyes / stitched mouths / captions are drawn on top.
"""
import math, os, subprocess, random, wave
import numpy as np, cv2
import cairocffi as cairo

W, H = 1080, 1920
CW, CH = 12, 12                 # stitch cell size
GW, GH = W // CW, H // CH       # 90 x 160 stitches
FPS = 15                        # stop-motion feel (encoded at 30)
FONT = "Poppins"

# ---------- knit texture ----------
def _make_tile():
    t = np.zeros((CH, CW), np.float32)
    for y in range(CH):
        for x in range(CW):
            best = 0.42
            for cx, ang in ((3.2, 0.45), (8.8, -0.45)):
                dx, dy = x + 0.5 - cx, y + 0.5 - 6.0
                ca, sa = math.cos(ang), math.sin(ang)
                u = dx * ca - dy * sa
                v = dx * sa + dy * ca
                d = (u / 2.9) ** 2 + (v / 6.6) ** 2
                if d < 1:
                    b = 0.70 + 0.50 * (1 - d) - 0.10 * (v / 6.6)
                    best = max(best, b)
            t[y, x] = best
    return t

_TILE = _make_tile()
_TILEIMG = np.clip(np.tile(_TILE / _TILE.mean() * 1.04, (GH, GW)) * 128, 0, 255).astype(np.uint8)
_TILEIMG3 = cv2.merge([_TILEIMG] * 3)
_rng = np.random.default_rng(7)
_CELLVAR = (_rng.normal(1.0, 0.05, (GH, GW, 1))).astype(np.float32)
# yarn fuzz: fine noise
_FUZZ = (_rng.normal(0, 7, (H, W, 1))).astype(np.int16)
_FUZZP = np.clip(np.repeat(_FUZZ, 3, axis=2), 0, 255).astype(np.uint8)
_FUZZN = np.clip(-np.repeat(_FUZZ, 3, axis=2), 0, 255).astype(np.uint8)


def knitify(bgr, frame_i):
    small = cv2.resize(bgr, (GW, GH), interpolation=cv2.INTER_AREA).astype(np.float32)
    boil = np.random.default_rng(frame_i // 2).normal(1.0, 0.018, (GH, GW, 1)).astype(np.float32)
    small = np.clip(small * _CELLVAR * boil, 0, 255).astype(np.uint8)
    up = cv2.resize(small, (W, H), interpolation=cv2.INTER_NEAREST)
    out = cv2.multiply(up, _TILEIMG3, scale=1 / 128)
    out = cv2.subtract(cv2.add(out, _FUZZP), _FUZZN)
    return out


# ---------- cairo helpers ----------
def hexc(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def fill(ctx, col):
    ctx.set_source_rgb(*hexc(col)); ctx.fill()


def ell(ctx, x, y, rx, ry, col, rot=0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(rx, ry)
    ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); fill(ctx, col)


def line(ctx, pts, col, w):
    ctx.set_source_rgb(*hexc(col)); ctx.set_line_width(w)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.stroke()


def curve(ctx, p0, p1, p2, p3, col, w):
    ctx.set_source_rgb(*hexc(col)); ctx.set_line_width(w); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(*p0); ctx.curve_to(*p1, *p2, *p3); ctx.stroke()


def rrect(ctx, x, y, w, h, r, col):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path(); fill(ctx, col)


def poly(ctx, pts, col):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path(); fill(ctx, col)


# ---------- overlay items (drawn crisp on top of the knit) ----------
# Each overlay: (kind, args...). The camera transform is applied to them too.
class Frame:
    def __init__(self):
        self.ov = []

    def eye(self, x, y, r, look=(0, 0), lid=0.0, col='#1b1b1f'):
        self.ov.append(('eye', x, y, r, look, lid, col))

    def mouth(self, x, y, w, style='grin', col='#5a1620'):
        self.ov.append(('mouth', x, y, w, style, col))

    def shades(self, x, y, w):
        self.ov.append(('shades', x, y, w))

    def sweat(self, x, y, s):
        self.ov.append(('sweat', x, y, s))

    def brow(self, x, y, w, ang):
        self.ov.append(('brow', x, y, w, ang))


def draw_overlays(ctx, ov):
    for o in ov:
        k = o[0]
        if k == 'eye':
            _, x, y, r, look, lid, col = o
            # felt white + big shiny button pupil (googly-ish)
            ell(ctx, x, y, r, r, '#f7f3ea')
            ctx.set_source_rgba(0, 0, 0, .35); ctx.set_line_width(max(2, r * .08))
            ctx.arc(x, y, r, 0, 2 * math.pi); ctx.stroke()
            px, py = x + look[0] * r * .35, y + look[1] * r * .35
            ell(ctx, px, py, r * .55, r * .55, col)
            for a in (0.8, 2.4, 3.9, 5.5):   # button holes
                ell(ctx, px + math.cos(a) * r * .2, py + math.sin(a) * r * .2, r * .07, r * .07, '#55555e')
            ell(ctx, px - r * .22, py - r * .25, r * .12, r * .09, '#ffffff')
            if lid > 0:
                ctx.save(); ctx.arc(x, y, r * 1.04, 0, 2 * math.pi); ctx.clip()
                ctx.rectangle(x - r * 1.1, y - r * 1.1, r * 2.2, r * 2.2 * lid)
                fill(ctx, '#c98b6b'); ctx.restore()
                line(ctx, [(x - r, y - r + 2 * r * lid), (x + r, y - r + 2 * r * lid)], '#7a4a35', max(3, r * .12))
        elif k == 'mouth':
            _, x, y, w, style, col = o
            lw = max(5, w * .09)
            if style == 'grin':
                ctx.move_to(x - w / 2, y); ctx.curve_to(x - w / 4, y + w * .55, x + w / 4, y + w * .55, x + w / 2, y)
                ctx.close_path(); fill(ctx, col)
                ctx.rectangle(x - w * .22, y + 1, w * .2, w * .14); fill(ctx, '#fffaf0')
                ctx.rectangle(x + w * .02, y + 1, w * .2, w * .14); fill(ctx, '#fffaf0')
            elif style == 'flat':
                _stitch(ctx, [(x - w / 2, y + w * .05), (x + w / 2, y - w * .03)], col, lw)
            elif style == 'sad':
                _stitch(ctx, [(x - w / 2, y + w * .15), (x - w / 4, y - w * .02), (x + w / 4, y - w * .02), (x + w / 2, y + w * .15)], col, lw)
            elif style == 'smug':
                _stitch(ctx, [(x - w / 2, y), (x, y + w * .1), (x + w / 2, y - w * .18)], col, lw)
            elif style == 'scream':
                ell(ctx, x, y + w * .2, w * .32, w * .42, col)
                ell(ctx, x, y + w * .4, w * .18, w * .14, '#d0505f')
        elif k == 'shades':
            _, x, y, w = o
            ctx.set_source_rgb(.05, .05, .07)
            rrect(ctx, x - w * .52, y - w * .14, w * .46, w * .3, w * .1, '#101014')
            rrect(ctx, x + w * .06, y - w * .14, w * .46, w * .3, w * .1, '#101014')
            line(ctx, [(x - w * .1, y - w * .05), (x + w * .1, y - w * .05)], '#101014', w * .05)
            line(ctx, [(x - w * .42, y - w * .07), (x - w * .3, y + w * .05)], '#ffffff', w * .035)
            line(ctx, [(x + w * .16, y - w * .07), (x + w * .28, y + w * .05)], '#ffffff', w * .035)
        elif k == 'sweat':
            _, x, y, s = o
            ctx.move_to(x, y - s); ctx.curve_to(x + s * .8, y, x + s * .6, y + s * .9, x, y + s * .9)
            ctx.curve_to(x - s * .6, y + s * .9, x - s * .8, y, x, y - s); fill(ctx, '#7cc7ff')
            ell(ctx, x - s * .2, y + s * .2, s * .15, s * .22, '#e8f6ff')
        elif k == 'brow':
            _, x, y, w, ang = o
            ctx.save(); ctx.translate(x, y); ctx.rotate(ang)
            line(ctx, [(-w / 2, 0), (w / 2, 0)], '#3b2318', w * .22); ctx.restore()


def _stitch(ctx, pts, col, lw):
    """running-stitch style yarn line"""
    ctx.set_dash([lw * 2.2, lw * 0.9])
    line(ctx, pts, col, lw)
    ctx.set_dash([])


# ---------- caption ----------
def caption(ctx, text, y=230, size=58, alpha=1.0):
    if alpha <= 0:
        return
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    words, lines, cur = text.split(), [], ''
    for wd in words:
        t = (cur + ' ' + wd).strip()
        if ctx.text_extents(t)[4] > W - 220 and cur:
            lines.append(cur); cur = wd
        else:
            cur = t
    lines.append(cur)
    lh = size * 1.28
    bw = max(ctx.text_extents(l)[4] for l in lines) + 90
    bh = lh * len(lines) + 50
    bx = (W - bw) / 2
    ctx.push_group()
    rrect(ctx, bx + 8, y + 10, bw, bh, 34, '#2a1d14')
    rrect(ctx, bx, y, bw, bh, 34, '#fffaf0')
    for i, l in enumerate(lines):
        tw = ctx.text_extents(l)[4]
        ctx.move_to((W - tw) / 2, y + 25 + lh * (i + 0.78))
        ctx.set_source_rgb(.1, .08, .07); ctx.show_text(l)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)


# ---------- rendering ----------
def render_scene(path, dur, draw_fn, cap_fn=None):
    """draw_fn(ctx, t, frame:Frame) draws the knitted world (camera applied inside) and
    must return the camera matrix used (cairo.Matrix) or None.
    cap_fn(ctx, t) draws crisp UI (captions) on top."""
    n = int(round(dur * FPS))
    tmp = path[:-4] + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra',
                          '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', 'fps=30,format=yuv420p',
                          '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', tmp], stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    for i in range(n):
        t = i / FPS
        ctx = cairo.Context(surf)
        ctx.set_source_rgb(1, 1, 1); ctx.paint()
        fr = Frame()
        ctx.save()
        draw_fn(ctx, t, fr)
        m = ctx.get_matrix()
        ctx.restore()
        surf.flush()
        k = knitify(np.ascontiguousarray(buf[:, :, :3]), i + hash(path) % 1000)
        buf[:, :, :3] = k; buf[:, :, 3] = 255
        surf.mark_dirty()
        ctx = cairo.Context(surf)
        ctx.set_matrix(m)
        draw_overlays(ctx, fr.ov)
        ctx.identity_matrix()
        if cap_fn:
            cap_fn(ctx, t)
        surf.flush()
        p.stdin.write(buf.tobytes())
    p.stdin.close(); p.wait()
    assert p.returncode == 0
    os.replace(tmp, path)


def still(draw_fn, t, out, cap_fn=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    ctx = cairo.Context(surf); ctx.set_source_rgb(1, 1, 1); ctx.paint()
    fr = Frame(); ctx.save(); draw_fn(ctx, t, fr); m = ctx.get_matrix(); ctx.restore(); surf.flush()
    buf[:, :, :3] = knitify(np.ascontiguousarray(buf[:, :, :3]), 0); surf.mark_dirty()
    ctx = cairo.Context(surf); ctx.set_matrix(m); draw_overlays(ctx, fr.ov); ctx.identity_matrix()
    if cap_fn:
        cap_fn(ctx, t)
    surf.flush()
    cv2.imwrite(out, buf[:, :, :3])


# ---------- audio ----------
SR = 44100


def tts(text, out, pitch=55, speed=150, voice='en-us+m3'):
    subprocess.run(['espeak-ng', '-v', voice, '-p', str(pitch), '-s', str(speed), '-w', out, text], check=True)
    with wave.open(out) as w:
        return w.getnframes() / w.getframerate()


def load_wav(path):
    with wave.open(path) as w:
        sr = w.getframerate(); d = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2:
            d = d.reshape(-1, 2).mean(1)
    if sr != SR:
        idx = np.arange(0, len(d), sr / SR); d = np.interp(idx, np.arange(len(d)), d)
    return d


def pluck(freq, dur, vol=0.3):
    t = np.arange(int(SR * dur)) / SR
    env = np.exp(-t * 6) * np.minimum(1, t * 400)
    s = np.sin(2 * np.pi * freq * t) + .4 * np.sin(4 * np.pi * freq * t) + .15 * np.sin(6 * np.pi * freq * t)
    return (s * env * vol).astype(np.float32)


def music(total, seed=0, bpm=118):
    rng = random.Random(seed)
    roots = [[0, 4, 7], [5, 9, 12], [7, 11, 14], [0, 4, 7]]
    base = 261.6 * 2 ** (rng.choice([-3, -2, 0, 2]) / 12)
    beat = 60 / bpm
    out = np.zeros(int(SR * (total + 1)), np.float32)
    i = 0; tt = 0.0
    while tt < total:
        ch = roots[(i // 8) % 4]
        n = rng.choice(ch) + rng.choice([0, 0, 12])
        s = pluck(base * 2 ** (n / 12), beat * 1.5, 0.14)
        a = int(tt * SR); out[a:a + len(s)] += s[:len(out) - a]
        if i % 2 == 0:
            b = pluck(base / 2 * 2 ** (ch[0] / 12), beat * 2, 0.22)
            out[a:a + len(b)] += b[:len(out) - a]
        tt += beat / 2; i += 1
    return out[:int(SR * total)]


def boing(dur=0.35, f0=180, f1=520, vol=.25):
    t = np.arange(int(SR * dur)) / SR
    f = f0 + (f1 - f0) * np.sin(t / dur * np.pi / 2)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t * 5) * vol * (1 + .3 * np.sin(t * 60))).astype(np.float32)


def write_wav(path, d):
    d = np.clip(d, -1, 1)
    with wave.open(path, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((d * 32767).astype(np.int16).tobytes())


def finish(scene_files, audio_wav, out):
    lst = out + '.txt'
    with open(lst, 'w') as f:
        for s in scene_files:
            f.write(f"file '{os.path.abspath(s)}'\n")
    tmp = out[:-4] + '.tmp.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-i', audio_wav,
                    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', tmp], check=True)
    os.replace(tmp, out)
