"""Python side of the yarn-craft 3D renderer: build primitives per frame, render with ./yarn,
overlay crisp captions, encode."""
import math, os, subprocess, sys
import numpy as np, cv2
import cairocffi as cairo

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
FPS = 15
ELL, CAP, BOX, CYL = 0, 1, 2, 3
WRAP, KNIT, FELT, PLASTIC, SPIRAL, FLAT, GRASS, SMOOTH, EMIT, STRIPE, DENIM, HAIR, PIXEL = range(13)
PATTERNS = dict(plain=0, fur=1, feather=2, scale=3, plank=4, brick=5, stripe=6, metal=7, band=8, spots=9, ribs=10, tiles=11, clean=12)


def hexc(h):
    h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def rotm(yaw=0, pitch=0, roll=0):
    """local->world rotation; yaw about Y, pitch about X, roll about Z"""
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return Ry @ Rx @ Rz


class Scene:
    def __init__(self):
        self.p = []
        self.T = [np.eye(3)]   # group transform stack (rotation)
        self.O = [np.zeros(3)]
        self.S = [1.0]

    # --- group transforms (for whole characters)
    def push(self, pos=(0, 0, 0), R=None, s=1.0):
        R = np.eye(3) if R is None else R
        self.O.append(self.O[-1] + self.S[-1] * (self.T[-1] @ np.array(pos, float)))
        self.T.append(self.T[-1] @ R)
        self.S.append(self.S[-1] * s)

    def pop(self):
        self.O.pop(); self.T.pop(); self.S.pop()

    def _w(self, p):
        return self.O[-1] + self.S[-1] * (self.T[-1] @ np.array(p, float))

    def ell(self, c, r, col, mat=WRAP, freq=40, R=None):
        R = (np.eye(3) if R is None else R)
        s = self.S[-1]
        self.p.append((ELL, mat, hexc(col), freq / s, self._w(c), (0, 0, 0), np.array(r, float) * s, self.T[-1] @ R))

    def sph(self, c, r, col, mat=WRAP, freq=40, R=None):
        self.ell(c, (r, r, r), col, mat, freq, R)

    def cap(self, a, b, r1, col, r2=None, mat=WRAP, freq=40):
        s = self.S[-1]
        r2 = r1 if r2 is None else r2
        self.p.append((CAP, mat, hexc(col), freq / s, self._w(a), self._w(b), (r1 * s, r2 * s, 0), np.eye(3)))

    def box(self, c, half, col, mat=KNIT, freq=12, round_=0.04, R=None):
        R = (np.eye(3) if R is None else R)
        s = self.S[-1]
        self.p.append((BOX, mat, hexc(col), freq / s, self._w(c), (round_ * s, 0, 0), np.array(half, float) * s, self.T[-1] @ R))

    def vox(self, c, size, col, pattern='plain', accent=None, R=None, px=None, glow=False):
        """Blockbench-style block: sharp box, size = FULL (x, y, z) extents in local units, snapped to whole
        texture pixels; painted with the 5-shade pixel ramp + edge shading + pattern (see PATTERNS).
        px = meters per texture pixel (default VOX_PX, the same everywhere in a scene)."""
        px = px or VOX_PX
        R = (np.eye(3) if R is None else R)
        s = self.S[-1]
        half = np.array([max(px, round(v / px) * px) / 2 for v in size], float)
        pk = 0.0
        if accent:
            a = hexc(accent)
            pk = float(int(round(a[0] * 255)) * 65536 + int(round(a[1] * 255)) * 256 + int(round(a[2] * 255)) + 1)
        self.p.append((BOX, EMIT if glow else PIXEL, hexc(col), (1.0 / px) / s, self._w(c),
                       (0.0, float(PATTERNS.get(pattern, 0)), pk), half * s, self.T[-1] @ R))

    def vchain(self, pts, w0, w1, col, pattern='band', accent=None, depth=1.0, px=None):
        """Tail / horn / ear / neck: tapering square blocks joined along points (each block's local y runs
        along its segment)."""
        n = len(pts) - 1
        for i in range(n):
            a, b = np.array(pts[i], float), np.array(pts[i + 1], float)
            d = b - a; L = np.linalg.norm(d)
            if L < 1e-6:
                continue
            yv = d / L
            ref = np.array([0, 0, 1.0]) if abs(yv[2]) < 0.9 else np.array([1.0, 0, 0])
            xv = np.cross(yv, ref); xv /= np.linalg.norm(xv); zv = np.cross(xv, yv)
            w = w0 + (w1 - w0) * (i + 0.5) / n
            self.vox(tuple((a + b) / 2), (w, L + w * 0.5, w * depth), col, pattern, accent,
                     R=np.stack([xv, yv, zv], axis=1), px=px)

    def cyl(self, c, r, hh, col, mat=7, round_=0.05, R=None):
        R = (np.eye(3) if R is None else R)
        s = self.S[-1]
        self.p.append((CYL, mat, hexc(col), 1.0, self._w(c), (round_ * s, 0, 0), np.array((r, hh, 0), float) * s, self.T[-1] @ R))

    def chain(self, pts, r, col, mat=WRAP, freq=40, r_end=None):
        n = len(pts) - 1
        for i in range(n):
            ra = r if r_end is None else r + (r_end - r) * i / n
            rb = r if r_end is None else r + (r_end - r) * (i + 1) / n
            self.cap(pts[i], pts[i + 1], ra, col, rb, mat, freq)

    def dump(self, f, cam, target, fov):
        f.write(f"F {len(self.p)} {cam[0]:.4f} {cam[1]:.4f} {cam[2]:.4f} {target[0]:.4f} {target[1]:.4f} {target[2]:.4f} {fov:.3f}\n")
        for (t, m, c, fr, a, b, r, R) in self.p:
            Rc = np.asarray(R)
            f.write(f"{t} {m} {c[0]:.3f} {c[1]:.3f} {c[2]:.3f} {fr:.3f} "
                    f"{a[0]:.4f} {a[1]:.4f} {a[2]:.4f} {b[0]:.4f} {b[1]:.4f} {b[2]:.4f} {r[0]:.4f} {r[1]:.4f} {r[2]:.4f} "
                    + ' '.join(f"{Rc[j, k]:.5f}" for k in range(3) for j in range(3)) + "\n")


def bez(p0, p1, p2, p3, n=6):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append(tuple(u ** 3 * np.array(p0) + 3 * u * u * t * np.array(p1) + 3 * u * t * t * np.array(p2) + t ** 3 * np.array(p3)))
    return out


# ---------------- caption ----------------
def caption(ctx, text, y=200, size=60, alpha=1.0):
    if alpha <= 0:
        return
    ctx.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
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

    def rr(x, y, w, h, r, c):
        ctx.new_sub_path()
        ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        ctx.close_path(); ctx.set_source_rgb(*c); ctx.fill()
    ctx.push_group()
    rr(bx + 8, y + 10, bw, bh, 34, (.16, .11, .08))
    rr(bx, y, bw, bh, 34, (1, .98, .94))
    # stitched border
    ctx.set_dash([14, 10]); ctx.set_line_width(4); ctx.set_source_rgb(.85, .35, .3)
    ctx.new_sub_path()
    x, yy, w, h, r = bx + 14, y + 14, bw - 28, bh - 28, 24
    ctx.arc(x + w - r, yy + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, yy + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, yy + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, yy + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path(); ctx.stroke(); ctx.set_dash([])
    for i, l in enumerate(lines):
        tw = ctx.text_extents(l)[4]
        ctx.move_to((W - tw) / 2, y + 25 + lh * (i + 0.78))
        ctx.set_source_rgb(.1, .08, .07); ctx.show_text(l)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)


# ---------------- render ----------------
RENDERER = 'yarn'
VOX_PX = 0.035
BLOOM = False
def ensure_binary():
    exe = os.path.join(HERE, RENDERER)
    src = os.path.join(HERE, RENDERER + '.c')
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
        subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', src, '-o', exe, '-lm'], check=True)
    return exe


def render_scene(path, dur, build_fn, cap_fn=None, rw=720, rh=1280, fps=FPS, times=None):
    """build_fn(t) -> (Scene, cam, target, fov). Renders frames, overlays captions, encodes to path."""
    exe = ensure_binary()
    times = times if times is not None else [i / fps for i in range(int(round(dur * fps)))]
    sf = path + '.scene.txt'
    with open(sf, 'w') as f:
        for t in times:
            sc, cam, tgt, fov = build_fn(t)
            sc.dump(f, cam, tgt, fov)
    tmp = path[:-4] + '.tmp.mp4'
    enc = None
    if path.endswith('.mp4'):
        enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}',
                                '-r', str(fps), '-i', '-', '-vf', f'fps=30,format=yuv420p', '-c:v', 'libx264', '-crf', '19',
                                '-preset', 'veryfast', tmp], stdin=subprocess.PIPE)
    r = subprocess.Popen([exe, sf, str(rw), str(rh)], stdout=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    stills = []
    for t in times:
        raw = r.stdout.read(rw * rh * 3)
        img = np.frombuffer(raw, np.uint8).reshape(rh, rw, 3)
        img = cv2.resize(img, (W, H), interpolation=cv2.INTER_CUBIC)
        if BLOOM:
            sm = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
            br = cv2.subtract(sm, np.full_like(sm, 222))
            br = cv2.GaussianBlur(br, (0, 0), 9)
            img = cv2.add(img, cv2.resize(cv2.multiply(br, np.full_like(br, 3)), (W, H), interpolation=cv2.INTER_LINEAR))
        buf[:, :, 0] = img[:, :, 2]; buf[:, :, 1] = img[:, :, 1]; buf[:, :, 2] = img[:, :, 0]; buf[:, :, 3] = 255
        surf.mark_dirty()
        if cap_fn:
            ctx = cairo.Context(surf); cap_fn(ctx, t)
        surf.flush()
        if enc:
            enc.stdin.write(buf.tobytes())
        else:
            stills.append(buf[:, :, :3].copy())
    r.wait()
    if enc:
        enc.stdin.close(); enc.wait(); assert enc.returncode == 0
        os.replace(tmp, path)
    os.remove(sf)
    return stills
