import math, sys, os
import numpy as np, cv2
import cairocffi as cairo
import yarn3d
import bscene, rbxcast                 # Blender backend + Roblox-style cast (patches the cast functions)
from yarn3d import Scene, rotm, W, H
from bscene import render_scene
from blocks import *
from blocks import FRONT_Z, BACK_Z, YARD_Z, LANES, ROAD_C
from r15 import avatar, town_life, WHITE, flowers, balloon, bench, car, bird, lamp, mailbox
import voxcast as vc
noob = avatar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from knit import load_wav, boing, write_wav, finish, SR, pluck
yarn3d.RENDERER = 'block'
yarn3d.BLOOM = True

OUT = 'ep14'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, when the clock strikes thirteen, everyone freezes for a minute.',
         'Cars stop. The mayor freezes mid-sneeze. Since 1994.',
         'Chat, insurance has a form for it.',
         'Dot bakes nights. Frozen at her window, she can still see.',
         'Night one, something moved. Out in the fog.',
         'By morning, every gnome faced her bakery.',
         'Night two, closer. A shadow twelve feet tall.',
         'Her croissants were gone. Lowkey personal.',
         'Night three, Dot locked in.',
         'Thirteen. Freeze. The door creaked open.',
         'The shadow filled the wall.',
         'Then it stepped into the light.',
         'It was Biscuit. My cat.',
         "Cats don't freeze. She's had a bonus minute every night for eleven years.",
         'She spends it on gnomes. And croissants.',
         'Dot whispered, twin, you could have asked.',
         'Now Biscuit works night security. She clocks out at thirteen.']
N = len(LINES)
SPLIT = {0: 8, 1: 2, 3: 3, 4: 4, 5: 4, 6: 3, 7: 4, 9: 2, 13: 3, 14: 5, 16: 5}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS


def word_times(i):
    s, e = VB[i]
    words = LINES[i].split()
    w = np.array([len(x) + 2 for x in words], float)
    cum = np.concatenate([[0], np.cumsum(w)]) / w.sum()
    dur = e - s
    return [(words[k], LEAD + dur * cum[k], LEAD + dur * cum[k + 1]) for k in range(len(words))]


WT = [word_times(i) for i in range(N)]


# ---------------------------------------------------------------- lip-sync (mouths follow the real voice)
def _mouth_env(i):
    d = load_wav(f'{OUT}/vo2/p{i}.wav')
    d = d[int(VB[i][0] * SR):]
    hop = SR // 100
    n = len(d) // hop
    e = np.sqrt(np.array([np.mean(d[k * hop:(k + 1) * hop] ** 2) for k in range(n)]) + 1e-9)
    e = np.convolve(e, np.ones(4) / 4, 'same')                       # ~40 ms smoothing
    ref = np.percentile(e, 92) + 1e-6
    return np.clip(e / ref, 0, 1) ** 0.8


MOUTH = [_mouth_env(i) for i in range(N)]


def lipsync(i, lt):
    """mouth opening 0..1 for line i at line-time lt (seconds from the start of the line's shots)."""
    k = (lt - LEAD) * 100
    m = MOUTH[i]
    if k < 0 or k >= len(m) - 1:
        return 0.0
    k0 = int(k); f = k - k0
    return float(m[k0] * (1 - f) + m[k0 + 1] * f)


def shot_off(i, part):
    if part == 0 or i not in SPLIT:
        return 0.0
    return round((WT[i][SPLIT[i]][1] - 0.05) * FPS) / FPS


def tk(t, ph=0.0, r=19):
    return abs(math.sin(t * r + ph))


SHIRTS = ['#1f8fff', '#ff4d4d', '#ffd23f', '#7d3cff', '#2ecc71', '#ff8fd1', '#ffffff', '#222222', '#ff8c1a', '#14b8a6']
HAIRS = ['#3b2414', '#6b4226', '#111111', '#e8c26a', '#c94d1a', '#9a9a9a', '#5a3a22']
JACKETS = [None, None, '#1c1c1e', '#3a6fb0', '#5a3d2b', '#2e7d32', None]
SKINS15 = [WHITE, WHITE, WHITE, '#f5cd8f', '#a8693f', '#6e4429', WHITE]
GOLD, GOLD2 = '#f5c518', '#e0a500'
ME = dict(skin=WHITE, shirt='#14b8a6', pants='#2b3f5c', hat='hair', hair='#6b4226')
WEN = dict(skin='#e2a873', shirt='#f4f4f2', jacket=None, pants='#5a6f8a', hat='beanie', hatcol='#ffffff', hair='#9a9a9a')
CHU = dict(skin=WHITE, shirt='#ffd23f', stripes=True, pants='#7d3cff', hat='bun', hair=['#ff3b3b', '#ff8c1a', '#ff3b3b'])
GRAN = dict(skin=WHITE, shirt='#a05ad6', pants='#6a5a8a', hat='long', hair='#e9e7e3', jacket='#d9c7f0', glasses=True)


def rperson(rng):
    return dict(skin=SKINS15[rng.integers(len(SKINS15))], shirt=SHIRTS[rng.integers(len(SHIRTS))],
                pants=['#2b3f5c', '#1f2a44', '#7a2a3a', '#3a3a3a', '#5a6f8a', '#22301c'][rng.integers(6)],
                hat=['hair', 'hair', 'bun', 'long', 'hair', 'cap', 'hair'][rng.integers(7)],
                hair=HAIRS[rng.integers(len(HAIRS))], hatcol=SHIRTS[rng.integers(len(SHIRTS))],
                jacket=JACKETS[rng.integers(len(JACKETS))], stripes=bool(rng.random() < 0.3))


def laugh(t, k=0, big=1.0):
    """kwargs for a person laughing hard"""
    return dict(mood='shock', lid=0.55, talk=0.5 + 0.4 * tk(t, k, 16), jump=abs(math.sin(t * 8 + k * 1.3)) * 0.12 * big,
                arm=0.35 + 0.15 * math.sin(t * 10 + k), arm2=2.2 + 0.4 * math.sin(t * 9 + k) if k % 2 else 0.4, hold=0.1,
                look=(0, 0.5))


# ---------------------------------------------------------------- labels (signs / bubbles drawn crisply in 2D)
def label(sc, pos, text, h=0.3, col=(1, 1, 1), kind='sign', outline=None):
    if not hasattr(sc, 'labels'):
        sc.labels = []
    sc.labels.append((pos, text, h, col, kind, outline))


def signboard(sc, c, hw, hh, col, text, tcol=(1, 1, 1), th=None, z_off=-0.035):
    sc.box(c, (hw, hh, 0.03), col, SMOOTH, round_=0.02)
    label(sc, (c[0], c[1], c[2] + z_off), text, th or hh * 1.1, tcol)



def face_off(head, s, yaw, d):
    return tuple(np.array(head) + rotm(yaw, 0, 0) @ np.array(d) * s)

def coin(sc, p, t=0.0, k=0, s=1.0, flat=False):
    if flat:
        sc.cyl(p, 0.085 * s, 0.014 * s, GOLD, PLASTIC, round_=0.01 * s, R=rotm(k, 0.15 * math.sin(k * 3), 0))
    else:
        sc.cyl(p, 0.09 * s, 0.016 * s, GOLD, PLASTIC, round_=0.012 * s, R=rotm(t * 7 + k, math.pi / 2, 0.3 * math.sin(k)))


def coin_rain(sc, t, n=30, xr=(-2, 2), zr=(-1, 1), top=4.0, seed=0, sp=2.4, s=1.0):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, z, v, ph = rng.uniform(*xr), rng.uniform(*zr), rng.uniform(0.8, 1.2) * sp, rng.uniform(0, top)
        y = top - ((t * v + ph) % top)
        coin(sc, (x + 0.05 * math.sin(t * 3 + k), y, z), t, k, s)


def coin_pile(sc, x, z, r=0.6, h=0.35, y=0.0, seed=0, n=10):
    sc.ell((x, y, z), (r, h, r * 0.8), GOLD2, PLASTIC)
    rng = np.random.default_rng(seed)
    for k in range(n):
        a, rr = rng.uniform(0, 2 * math.pi), rng.uniform(0, 0.85)
        px, pz = x + r * rr * math.cos(a), z + r * 0.8 * rr * math.sin(a)
        py = y + h * math.sqrt(max(0, 1 - rr * rr)) + 0.005
        coin(sc, (px, py, pz), 0, k + seed, 1.0, flat=True)


def phone(sc, p, yaw=0.0, s=1.0, tilt=0.5):
    R = rotm(yaw, -tilt, 0)
    sc.box(p, (0.07 * s, 0.13 * s, 0.012 * s), '#1c1c22', PLASTIC, round_=0.015 * s, R=R)
    off = R @ np.array([0, 0, -0.013 * s])
    sc.box(tuple(np.array(p) + off), (0.06 * s, 0.115 * s, 0.003 * s), '#9fe3ff', EMIT, round_=0.008 * s, R=R)


def confetti(sc, t, n=40, xr=(-2, 2), zr=(-1.5, 1.5), top=4.5, seed=3):
    rng = np.random.default_rng(seed)
    cols = ['#ff3b3b', '#ffd23f', '#3f7fe0', '#2ecc71', '#ff8fd1', '#ffffff']
    for k in range(n):
        x0, z0, sp, ph = rng.uniform(*xr), rng.uniform(*zr), rng.uniform(0.7, 1.3), rng.uniform(0, top)
        y = top - ((t * sp + ph) % top)
        sc.box((x0 + 0.15 * math.sin(t * 3 + k), y, z0), (0.05, 0.035, 0.006), cols[k % 6], SMOOTH, round_=0.005,
               R=rotm(t * 4 + k, k, t * 3))


# ---------------------------------------------------------------- crowds
def crowd(sc, t, seed, n=14, xr=(-6, 6), pets=0.5, near=-2.2, far=4.5, walking=True, look_at=None, mood=None, cheer=False,
          jump=False, avoid=None, gap=1.5, laughing=False):
    rng = np.random.default_rng(seed)
    lo = xr[0] - 2
    span = xr[1] - xr[0] + 4
    slots = max(1, int(span // gap))
    lane_sp = [rng.uniform(0.75, 1.0) if walking else 0.0, rng.uniform(0.75, 1.0) if walking else 0.0, 0.0]
    lane_dir = [1, -1, 1]
    yard_z = list(YARD_Z) + [7.0]
    used = [set(), set(), set()]
    for k in range(n):
        p = rperson(rng)
        lane = int(rng.integers(3))
        slot = int(rng.integers(slots))
        row = int(rng.integers(len(yard_z))) if lane == 2 else 0
        m = mood or ['smile', 'smile', 'flat', 'smug'][rng.integers(4)]
        petr, petc, pett = rng.random(), rng.integers(4), rng.random()
        key = (slot, row)
        if key in used[lane]:
            continue
        used[lane].add(key)
        z = [FRONT_Z, BACK_Z, yard_z[row]][lane]
        if z < near or z > far + 0.7:
            continue
        dirn, sp = lane_dir[lane], lane_sp[lane]
        x = (slot * gap + (row % 2) * gap / 2 + dirn * sp * t) % span + lo
        if avoid is not None and abs(x - avoid[0]) < avoid[1] and z < avoid[2]:
            continue
        lk = (dirn * 0.8, 0) if look_at is None else look_at
        arm = 2.5 + 0.4 * math.sin(t * 12 + k) if cheer else 0.08
        j = abs(math.sin(t * 6 + k * 1.7)) * 0.4 if jump else 0.0
        yaw = dirn * 0.5 if (sp > 0 and lane < 2) else 0.0
        y0 = 0.12 if lane < 2 else 0.0
        kw = dict(mood=m, talk=0.0, arm=arm, jump=j, look=lk)
        if laughing:
            kw = laugh(t, k)
        noob(sc, (x, y0, z), 0.8, yaw, walk=t * 8 * sp + k, swing=1.0 if sp > 0 else 0.0, **kw, **p)
        if petr < pets:
            px = x + dirn * 0.62
            if pett < 0.5:
                dog(sc, (px, y0, z - 0.3), 0.55, col=['#c98a4b', '#f2f2f2', '#3b2a20', '#d9b27c'][petc], t=t,
                    talk=tk(t, k) if laughing else 0.0)
            else:
                cat(sc, (px, y0, z - 0.3), 0.55, col=['#f4f1ec', '#ff9a3c', '#555555', '#e6d3b3'][petc], t=t)


def flank(sc, t, seed, xs, z=1.9, laughing=True, s=0.82, facing=0.0, fall=False):
    """townspeople standing at fixed spots (both sides of the main characters), facing the camera, reacting."""
    rng = np.random.default_rng(seed)
    for k, x in enumerate(xs):
        p = rperson(rng)
        yaw = facing * (-1 if x > 0 else 1)
        zz = z + (0.25 if k % 2 else 0.0)
        if fall and k % 2 == 0:
            sc.push((x, 0.2, zz - 0.3), rotm(0, -1.45, 0.4 * (1 if x > 0 else -1)), 1.0)
            noob(sc, (0, 0, 0), s, 0.0, **laugh(t, k, 0.0), **p)
            sc.pop()
            continue
        kw = laugh(t, k) if laughing else dict(mood='smile', arm=0.1, look=(-x * 0.3, 0))
        noob(sc, (x, 0.12, zz), s, yaw, **kw, **p)
        if k % 3 == 1:
            dog(sc, (x + 0.55, 0.12 + abs(math.sin(t * 9 + k)) * 0.2 * laughing, zz - 0.25), 0.5, t=t * 2,
                talk=tk(t, k) if laughing else 0.0, col=['#c98a4b', '#f2f2f2', '#3b2a20'][k % 3])


def cam(c, g, t, dur, push=0.15, shake=0.012, fov=50):
    c, g = np.array(c, float), np.array(g, float)
    k = push * (t / max(dur, 0.1))
    c = c + (g - c) * k
    j = shake * np.array([math.sin(t * 13.1), math.sin(t * 17.3), 0])
    return tuple(c + j), tuple(g + j * 0.5), fov


def swoop(c0, c1, g0, g1, t, dur, fov=50, shake=0.008):
    k = min(1, t / max(dur, 0.1)); k = k * k * (3 - 2 * k)
    c = np.array(c0, float) * (1 - k) + np.array(c1, float) * k
    g = np.array(g0, float) * (1 - k) + np.array(g1, float) * k
    j = shake * np.array([math.sin(t * 13.1), math.sin(t * 17.3), 0])
    return tuple(c + j), tuple(g + j * 0.5), fov


def zoom_in(t, dur, end_c, end_g, start_c=(-7, 40, -28), start_g=(0, -1, 6), fov=50, hold=0.12):
    k = max(0.0, (t / max(dur, 0.1) - hold) / (1 - hold))
    k = 1 - (1 - min(1, k)) ** 3
    c = np.array(start_c, float) * (1 - k) + np.array(end_c, float) * k
    g = np.array(start_g, float) * (1 - k) + np.array(end_g, float) * k
    return tuple(c), tuple(g), fov


def street(sc, t, seed, cars=True, kids=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=kids)


def room(sc, wall, floor, w=3.4, d=3.0):
    sc.box((0, -0.05, 0), (w + 1, 0.05, d + 3), floor, SMOOTH, round_=0.0)
    sc.box((0, 2.2, d), (w, 2.2, 0.1), wall, SMOOTH, round_=0.0)
    sc.box((w, 2.2, 0), (0.1, 2.2, d), wall, SMOOTH, round_=0.0)
    sc.box((-w, 2.2, 0), (0.1, 2.2, d), wall, SMOOTH, round_=0.0)
    sc.box((0, 0.1, d - 0.1), (w, 0.1, 0.02), '#ffffff', SMOOTH, round_=0.0)


def audience(sc, t, seed, laughing=True):
    rng = np.random.default_rng(seed)
    for k, (x, z) in enumerate(((-2.0, 0.4), (-2.6, -0.4), (2.0, 0.4), (2.6, -0.4), (-1.6, -1.2), (1.6, -1.2), (-3.2, 0.6), (3.2, 0.6))):
        p = rperson(rng)
        yaw = 0.7 if x < 0 else -0.7
        kw = laugh(t, k) if laughing else dict(mood='smile', arm=0.1)
        noob(sc, (x, 0.0, z), 0.8, -yaw, **kw, **p)



# ---------------------------------------------------------------- cast for this episode (Roblox style)
# Episode 010 "Thirteen o'clock" [spooky]: when the clock strikes thirteen the whole town freezes for a minute.
# Night baker Dot, frozen at her window, sees something moving out in the fog. Three nights of gnomes, missing
# croissants and a twelve-foot shadow later, it steps into her flashlight: Biscuit, the narrator's cat.
GOLD, GOLD2 = '#f5c518', '#e0a500'
VS = vc.VOX_SCALE
NIGHT = (0.42, 0.48, 0.82)
SHC = '#14141c'
FZ = 4.0                                            # frozen time (vc.T) during the thirteen o'clock minute
DOT = dict(skin='#a8693f', shirt='#ffffff', jacket='#e8708a', pants='#4a3a5a', hat='chef', hatcol='#ffffff', hair='#2a1a10')
MAYOR = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22',
             hair='#9a9a9a', glasses=True)
AGENT = dict(skin='#6e4429', shirt='#9fc5e8', jacket='#3a5a7a', pants='#2b3f5c', hat='hair', hair='#111111', glasses=True)
OLD = dict(skin='#e9b98f', shirt='#f4f1ea', jacket='#8a5a3a', pants='#5a5a62', hat='hair', hair='#dcdcdc', glasses=True)
BIS = dict(fur='#ff9a3c', stripes='#c0682a')         # Biscuit, orange tabby
DS = 0.95


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


# ---------------------------------------------------------------- night lighting (from ep10's spooky system)
class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, glowing eyes)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.22, 0.26, 0.58), 'dawn': (1.0, 0.72, 0.5), 'dim': (0.42, 0.36, 0.72),
         'lamp': (0.85, 0.66, 0.52)}
_orig_lin, _orig_sky = bscene._lin, bscene.sky


def _lin2(c):
    v = _orig_lin(c)
    if isinstance(c, Glow):
        return v
    m = TINTS[LIGHT['kind']]
    return [v[0] * m[0], v[1] * m[1], v[2] * m[2]]


_skies = {}


def _sky2(w, h, seed=1):
    kind = LIGHT['kind']
    if kind not in ('night', 'dim'):
        return _orig_sky(w, h, seed)
    key = (w, h, kind)
    if key in _skies:
        return _skies[key]
    y = np.linspace(0, 1, h)[:, None]
    top, bot = np.array([62, 22, 10], float), np.array([120, 66, 40], float)
    img = np.ascontiguousarray((top * (1 - y) + bot * y)[:, None, :].repeat(w, 1).reshape(h, w, 3))
    rng = np.random.default_rng(5)
    for _ in range(int(w * h / 900)):
        x, yy = int(rng.uniform(0, w)), int(rng.uniform(0, 0.55) * h)
        b = rng.uniform(120, 255)
        cv2.circle(img, (x, yy), 1 if rng.random() < 0.85 else 2, (b, b, b * 0.95), -1)
    moon = np.zeros((h, w), np.float32)
    cv2.circle(moon, (int(0.76 * w), int(0.13 * h)), int(0.075 * w), 1.0, -1)
    halo = cv2.GaussianBlur(moon, (0, 0), w * 0.05)
    img = img * (1 - moon[..., None]) + np.array([200, 235, 250]) * moon[..., None] + 90 * halo[..., None]
    img = np.clip(img, 0, 255)
    _skies[key] = img
    return img


bscene._lin, bscene.sky = _lin2, _sky2


def mark_glow(sc):
    for k, p in enumerate(sc.p):
        if p[1] == yarn3d.EMIT and not isinstance(p[2], Glow):
            sc.p[k] = (p[0], p[1], Glow(p[2])) + tuple(p[3:])


def untint(sc, n0):
    """everything drawn since n0 ignores the night tint (a warmly lit interior seen from the dark street)."""
    for k in range(n0, len(sc.p)):
        p = sc.p[k]
        if not isinstance(p[2], Glow):
            sc.p[k] = (p[0], p[1], Glow(p[2])) + tuple(p[3:])


def glow(sc, p, r=0.4, col=(1.0, 0.85, 0.5), a=0.5):
    if not hasattr(sc, 'glows'):
        sc.glows = []
    sc.glows.append((tuple(p), r, col, a))


def beam(sc, p0, p1, w=0.5, a=0.22):
    if not hasattr(sc, 'beams'):
        sc.beams = []
    sc.beams.append((tuple(p0), tuple(p1), w, a))


def flick(t, k=0, hard=False):
    v = 0.75 + 0.25 * math.sin(t * 23 + k * 2.1)
    if (t * (2.6 if hard else 1.7) + k * 0.37) % 1.0 < (0.25 if hard else 0.12):
        v *= 0.15
    return v


def house_lights(sc, seed, on=1.0, xr=(-20, 20)):
    if on <= 0:
        return
    rng = np.random.default_rng(seed)
    for k, x in enumerate(np.arange(-15.4, 15.5, 4.4)):
        z = HOUSE_Z + rng.uniform(-0.2, 0.3)
        if not (xr[0] < x < xr[1]):
            continue
        kk = k + seed
        dx = -0.45 if kk % 2 else 0.45
        zf = z - 1.2
        V(sc, (x - dx * 0.95, 1.15, zf - 0.055), (0.46, 0.4, 0.01), '#ffd77a', glow=True)
        V(sc, (x - dx * 0.2, 1.59, zf - 0.055), (0.3, 0.2, 0.01), '#ffd77a', glow=True)
        V(sc, (x + dx, 1.3, zf - 0.12), (0.14, 0.18, 0.14), '#fff1c0', glow=True)
        glow(sc, (x + dx, 1.3, zf - 0.2), 0.6, (1.0, 0.85, 0.5), 0.35)


def lamp_glows(sc, t, zs=(3.7, -2.55), hard=False):
    for z in zs:
        for k, x in enumerate(np.arange(-15.6, 16, 5.2) + 2.6 if z > 3 else (-6.5, 6.5)):
            glow(sc, (x, 2.8, z), 0.9, (1.0, 0.85, 0.5), 0.45 * flick(t, k + int(z), hard))


def front_houses(sc, seed=40):
    """a row of houses across the street (seen when looking out of the bakery window)."""
    sc.push((0, 0, 0), rotm(math.pi, 0, 0), 1.0)
    rng = np.random.default_rng(seed)
    for k, x in enumerate(np.arange(-8.8, 9, 4.4)):
        vhouse(sc, x, 6.4 + rng.uniform(-0.2, 0.2), k + seed)
    sc.pop()


def night_street(sc, t, seed, frozen=True, lights=1.0, hard=False, cars=False):
    tt = FZ if frozen else t
    suburb(sc, tt, seed)
    town_life(sc, tt, seed, cars=cars, kids=False, benches=True, sky=True)
    house_lights(sc, seed, lights)
    lamp_glows(sc, t, hard=hard)


# ---------------------------------------------------------------- props
def eyes_glow(sc, p, s=1.0, a=0.6, col='#ffe066'):
    for sx in (-1, 1):
        sc.ell((p[0] + sx * 0.09 * s, p[1], p[2]), (0.045 * s, 0.032 * s, 0.012), col, yarn3d.EMIT)
    glow(sc, p, 0.38 * s, (1.0, 0.9, 0.35), a)


def creature(sc, pos, s, yaw, t, walk=True):
    """the mystery in the fog: a dark cat shape with two glowing eyes (Biscuit, unlit)."""
    T0 = vc.T
    vc.T = t
    vc.cat(sc, pos, s, yaw, fur=SHC, stripes=SHC, belly='#1d1d26', t=t, walk=t * 9 if walk else 0, swing=1.0 if walk else 0)
    vc.T = T0
    R = rotm(yaw, 0, 0)
    e = np.array(pos) + R @ (np.array([0, 0.79, -0.56]) * s)
    sc.push(tuple(e), R, 1.0)
    eyes_glow(sc, (0, 0, 0), s * 1.0, 0.55)
    sc.pop()
    glow(sc, tuple(e), 0.4 * s, (1.0, 0.9, 0.35), 0.5)


def croissant(sc, p, s=1.0, yaw=0.0):
    sc.push(p, rotm(yaw, 0, 0), s)
    for j, a in enumerate((-1.0, -0.5, 0.0, 0.5, 1.0)):
        r = 0.055 if j in (0, 4) else (0.085 if j == 2 else 0.075)
        sc.ell((0.13 * math.sin(a), 0, 0.13 - 0.13 * math.cos(a)), (r, r * 0.75, r * 0.95), '#d8913f', SMOOTH)
    sc.pop()


def gnome(sc, pos, yaw=0.0, s=1.3, k=0):
    sc.push(pos, rotm(yaw, 0, 0), s)
    body = ['#2f6fd6', '#2e9a52', '#7d3cff', '#2f6fd6'][k % 4]
    for sx in (-1, 1):
        sc.box((sx * 0.06, 0.035, -0.02), (0.05, 0.035, 0.075), '#5a3a22', SMOOTH, round_=0.02)
    sc.ell((0, 0.2, 0), (0.14, 0.17, 0.12), body, SMOOTH)
    sc.box((0, 0.19, 0), (0.142, 0.02, 0.122), '#2a1a10', SMOOTH, round_=0.01)
    sc.ell((0, 0.41, 0), (0.09, 0.09, 0.09), '#f2c9a8', SMOOTH)
    sc.ell((0, 0.33, -0.05), (0.095, 0.1, 0.06), '#f4f4f2', SMOOTH)
    sc.ell((0, 0.4, -0.09), (0.03, 0.028, 0.03), '#f08a9a', SMOOTH)
    for sx in (-1, 1):
        sc.ell((sx * 0.035, 0.445, -0.08), (0.014, 0.018, 0.008), '#1d1d22', SMOOTH)
    for j in range(6):
        sc.cyl((0, 0.49 + 0.055 * j, 0.01 * j), 0.105 * (1 - j / 6.5), 0.03, '#e8322b', SMOOTH, round_=0.01)
    sc.pop()


def cat_shadow(sc, c, s, t, eyes=True):
    """a giant flat cat silhouette on a wall (facing -z), with glowing eyes."""
    col = '#0c0c14'
    sc.push(c, None, s)
    sc.ell((0, 0.5, 0), (0.75, 0.42, 0.012), col, SMOOTH)
    hx = -0.8 + 0.04 * math.sin(t * 1.3)
    sc.ell((hx, 1.0, -0.004), (0.36, 0.32, 0.012), col, SMOOTH)
    for ex in (-0.22, 0.22):
        sc.box((hx + ex, 1.27, -0.006), (0.12, 0.12, 0.012), col, SMOOTH, round_=0.01, R=rotm(0, 0, 0.785))
    for lx in (-0.55, -0.3, 0.35, 0.6):
        sc.box((lx, 0.08, -0.002), (0.08, 0.2, 0.012), col, SMOOTH, round_=0.03)
    for j in range(9):
        u = j / 8
        sc.ell((0.72 + 0.35 * u, 0.55 + 0.75 * u + 0.12 * math.sin(t * 2 + u * 3) * u, -0.003), (0.09, 0.09, 0.012), col, SMOOTH)
    if eyes:
        for ex in (-0.13, 0.13):
            sc.ell((hx + ex, 1.03, -0.02), (0.07, 0.045, 0.008), '#ffe066', yarn3d.EMIT)
    sc.pop()
    if eyes:
        glow(sc, (c[0] + hx * s, c[1] + 1.03 * s, c[2] - 0.05), 0.5 * s, (1.0, 0.9, 0.35), 0.45)


def flashlight(sc, a, t, aim=(0.0, -0.3, -1.0), on=True, L=3.2):
    h = np.array(a['hand1'], float)
    d = np.array(aim, float); d /= np.linalg.norm(d)
    p = h + d * 0.08
    yaw = math.atan2(d[0], d[2])
    sc.cyl(tuple(p), 0.05, 0.13, '#3a3a44', PLASTIC, round_=0.02, R=rotm(yaw, math.pi / 2, 0))
    tip = p + d * 0.14
    sc.ell(tuple(tip), (0.055, 0.055, 0.02), '#fff6c8', yarn3d.EMIT, R=rotm(yaw, 0, 0))
    if on:
        glow(sc, tip, 0.22, (1, 0.95, 0.75), 0.55)
        beam(sc, tip, tip + d * L, 0.9, 0.2)
        glow(sc, tip + d * L, 0.7, (1, 0.95, 0.75), 0.22)


def tissue(sc, a):
    h = a['hand1']
    sc.box((h[0], h[1] + 0.05, h[2] - 0.08), (0.11, 0.13, 0.02), '#ffffff', SMOOTH, round_=0.02, R=rotm(0.2, 0, 0.3))


def mayor_sneeze(sc, pos, s=0.95, yaw=0.0):
    a = noob(sc, pos, s, yaw, mood='shock', lid=1.0, talk=0.85, arm=0.15, arm2=1.15, hold=0.55, look=(0, 0.3), **MAYOR)
    tissue(sc, a)
    sc.box((a['head'][0] + 0.28 * s, a['head'][1] - 0.02, a['head'][2] - 0.1), (0.1 * s, 0.11 * s, 0.03), '#ffffff', SMOOTH,
           round_=0.03) if False else None
    return a


def clock_tower(sc, x, z, t, k13=1.0, night=True):
    V(sc, (x, 3.5, z), (2.0, 7.0, 2.0), '#c9b08a', 'brick', '#b59a74')
    V(sc, (x, 7.1, z), (2.3, 0.25, 2.3), '#8a6a4a', 'clean')
    V(sc, (x, 7.9, z), (1.8, 1.4, 1.8), '#b59a74', 'brick', '#a08660')
    for sx in (-0.45, 0.45):
        V(sc, (x + sx, 7.9, z - 0.91), (0.5, 0.9, 0.04), '#2a1f2a')
    sc.ell((x, 7.75, z - 0.6), (0.32, 0.36, 0.32), '#d4af37', PLASTIC)                   # bell
    for j in range(5):
        V(sc, (x, 8.75 + 0.28 * j, z), (2.1 - 0.42 * j, 0.3, 2.1 - 0.42 * j), '#5a3a4a', 'tiles')
    V(sc, (x, 10.4, z), (0.08, 0.8, 0.08), '#d4af37', 'metal')
    cy, cz = 5.5, z - 1.02
    sc.cyl((x, cy, cz + 0.01), 0.86, 0.03, '#3a2a2a', PLASTIC, round_=0.01, R=rotm(0, math.pi / 2, 0))
    sc.cyl((x, cy, cz - 0.02), 0.78, 0.03, '#fff3cf' if night else '#f4f1ea', yarn3d.EMIT if night else SMOOTH,
           round_=0.01, R=rotm(0, math.pi / 2, 0))
    for j in range(13):
        a = j / 13 * 2 * math.pi
        sc.box((x + 0.66 * math.sin(a), cy + 0.66 * math.cos(a), cz - 0.06), (0.025, 0.07, 0.01), '#2a1f2a', SMOOTH,
               round_=0.005, R=rotm(0, 0, -a))
    label(sc, (x, cy + 0.46, cz - 0.07), '13', 0.17, (0.6, 0.08, 0.08))
    am = -0.35 * (1 - k13)                                                               # minute hand -> 13
    ah = -0.05 * (1 - k13)
    for a, L, w in ((am, 0.62, 0.03), (ah, 0.42, 0.045)):
        sc.box((x + L / 2 * math.sin(a), cy + L / 2 * math.cos(a), cz - 0.08), (w, L / 2, 0.012), '#1c1418', SMOOTH,
               round_=0.008, R=rotm(0, 0, -a))
    sc.ell((x, cy, cz - 0.09), (0.06, 0.06, 0.02), '#d4af37', PLASTIC)
    V(sc, (x, 1.0, z - 1.02), (0.9, 1.8, 0.06), '#5a3a2a', 'plank')
    signboard(sc, (x, 2.3, z - 1.06), 0.9, 0.17, '#2f3a5a', 'TOWN CLOCK', (1, 0.95, 0.8), 0.17)
    if night:
        glow(sc, (x, cy, cz - 0.1), 1.6, (1.0, 0.92, 0.65), 0.35)


def square(sc, t, seed, frozen=True, night=True, k13=1.0):
    tt = FZ if frozen else t
    suburb(sc, tt, seed, plaza=True)
    town_life(sc, tt, seed, cars=False, kids=not night, benches=True)
    clock_tower(sc, 0.0, 6.2, t, k13, night)
    if night:
        house_lights(sc, seed, 1.0)
        lamp_glows(sc, t)


# ---------------------------------------------------------------- the bakery
BX = 2.6                    # storefront centre x (between the tree-lawn trees at x=0 and x=5.2)
BZ = 4.95                   # facade front plane


def bakery_ext(sc, t, lit=True, door=0.0, interior=True):
    n0 = len(sc.p)
    wall, trim = '#f2c49b', '#8a4a3a'
    # facade around a window hole (x 1.0..2.3, y 0.8..2.3) and a door hole (x 3.0..3.9, y 0.12..2.2)
    def fb(x0, x1, y0, y1):
        V(sc, ((x0 + x1) / 2, (y0 + y1) / 2, BZ + 0.08), (x1 - x0, y1 - y0, 0.16), wall, 'brick', '#e0b088')
    fb(0.7, 1.0, 0.12, 3.5); fb(2.3, 3.0, 0.12, 3.5); fb(3.9, 4.5, 0.12, 3.5)
    fb(1.0, 2.3, 0.12, 0.8); fb(1.0, 2.3, 2.3, 3.5); fb(3.0, 3.9, 2.2, 3.5)
    for (x0, x1, y0, y1) in ((1.0, 2.3, 0.8, 2.3), (3.0, 3.9, 0.12, 2.2)):             # white frames
        V(sc, ((x0 + x1) / 2, y1 + 0.04, BZ - 0.01), (x1 - x0 + 0.16, 0.08, 0.06), '#f4f2ec')
        for xx in (x0, x1):
            V(sc, (xx, (y0 + y1) / 2, BZ - 0.01), (0.08, y1 - y0, 0.06), '#f4f2ec')
    V(sc, (1.65, 0.8, BZ - 0.06), (1.42, 0.08, 0.2), '#f4f2ec')                         # sill
    V(sc, (BX, 3.55, BZ + 1.2), (4.0, 0.12, 2.6), trim, 'tiles')                        # roof
    for j in range(6):                                                                  # striped awning
        V(sc, (1.08 + j * 0.23, 2.62, BZ - 0.28), (0.23, 0.05, 0.6), ['#e8322b', '#ffffff'][j % 2], 'clean', R=rotm(0, -0.45, 0))
    signboard(sc, (BX, 3.0, BZ - 0.05), 1.45, 0.24, '#c0392b', "DOT'S BAKERY", (1, 0.95, 0.85), 0.27)
    sc.push((3.0, 0, BZ), rotm(-door * 1.25, 0, 0), 1.0)                                # door (hinge at x=3.0)
    V(sc, (0.45, 1.16, 0.02), (0.86, 2.06, 0.06), '#7a3a2a', 'plank')
    V(sc, (0.45, 1.6, -0.02), (0.5, 0.6, 0.02), '#ffe2a8' if lit else '#8fc3e6', glow=lit)
    V(sc, (0.78, 1.1, -0.04), (0.05, 0.05, 0.04), '#d4af37', 'metal')
    signboard(sc, (0.45, 0.9, -0.05), 0.3, 0.09, '#f4f2ec', 'OPEN' if lit else 'OPEN 1AM', (0.7, 0.1, 0.1), 0.09)
    sc.pop()
    # interior (warm, seen through the window)
    ni = len(sc.p)
    if interior:
        inner = '#f6d7b0' if lit else '#d8c0a0'
        V(sc, (BX, 0.11, BZ + 1.2), (3.8, 0.02, 2.3), '#cfb08a', 'tiles')
        V(sc, (BX, 1.8, BZ + 2.3), (3.8, 3.4, 0.1), inner, 'plank')
        for sx in (0.75, 4.45):
            V(sc, (sx, 1.8, BZ + 1.2), (0.1, 3.4, 2.3), inner, 'plank')
        V(sc, (BX, 3.45, BZ + 1.2), (3.8, 0.08, 2.3), '#e8c8a0')
        for k in range(3):
            V(sc, (BX, 1.0 + 0.55 * k, BZ + 2.15), (3.6, 0.06, 0.3), '#8a5a33', 'plank')
            for j in range(6):
                V(sc, (1.05 + j * 0.6, 1.13 + 0.55 * k, BZ + 2.12), (0.42, 0.2, 0.22), ['#d8a05a', '#c47a3a', '#e8c27a'][(j + k) % 3])
        V(sc, (BX, 2.9, BZ + 1.6), (0.3, 0.04, 0.3), '#fff1c0', glow=True)               # ceiling lamp
        if lit:
            untint(sc, ni)
            glow(sc, (1.65, 1.6, BZ + 0.6), 1.3, (1.0, 0.8, 0.5), 0.3)
            glow(sc, (BX, 2.9, BZ + 1.6), 1.0, (1.0, 0.85, 0.55), 0.35)


def rolling_pin(sc, a):
    h0, h1 = np.array(a['hand-1']), np.array(a['hand1'])
    m = (h0 + h1) / 2 + np.array([0, -0.05, -0.12])
    sc.cyl(tuple(m), 0.06, 0.32, '#d9a066', SMOOTH, round_=0.02, R=rotm(0, 0, math.pi / 2))


def bakery_int(sc, t, night=False, door=0.0, croissants=True, crumbs=False, clock='12:59', sign=None):
    """inside Dot's bakery: shelves on the left, counter, back wall with the shop window and the front door."""
    room(sc, '#f6d7b0', '#cfb08a', w=3.4, d=3.0)
    sc.box((0, 4.45, 0.5), (3.5, 0.05, 3.6), '#e8c8a0', SMOOTH, round_=0.0)
    outside = '#1a2550' if night else '#bfe3ff'
    # shop window (left of centre) and front door (right) in the back wall
    V(sc, (-1.6, 1.75, 2.88), (2.2, 1.6, 0.02), outside, glow=True)
    for (cx, cy, w, h) in ((-1.6, 1.75, 2.2, 1.6),):
        V(sc, (cx, cy + h / 2 + 0.05, 2.86), (w + 0.2, 0.1, 0.06), '#f4f2ec')
        V(sc, (cx, cy - h / 2 - 0.05, 2.86), (w + 0.2, 0.1, 0.06), '#f4f2ec')
        for xx in (cx - w / 2 - 0.05, cx + w / 2 + 0.05):
            V(sc, (xx, cy, 2.86), (0.1, h + 0.2, 0.06), '#f4f2ec')
    label(sc, (-1.6, 2.25, 2.84), 'BAKERY', 0.26, (0.75, 0.2, 0.15))
    V(sc, (2.1, 1.1, 2.88), (0.96, 2.2, 0.02), outside, glow=True)                       # doorway
    sc.push((1.62, 0, 2.86), rotm(door * 1.3, 0, 0), 1.0)
    V(sc, (0.48, 1.1, -0.02), (0.92, 2.16, 0.06), '#7a3a2a', 'plank')
    V(sc, (0.48, 1.55, -0.06), (0.5, 0.6, 0.02), outside, glow=True)
    V(sc, (0.82, 1.05, -0.08), (0.05, 0.05, 0.04), '#d4af37', 'metal')
    sc.pop()
    if night:
        glow(sc, (-1.6, 1.75, 2.8), 1.4, (0.35, 0.45, 0.9), 0.25)
        if door > 0.05:
            glow(sc, (2.1, 1.1, 2.7), 0.6 + 1.0 * door, (0.6, 0.7, 1.0), 0.15 + 0.3 * door)
    for k in range(3):                                                                    # shelves on the left wall
        V(sc, (-3.15, 1.2 + 0.6 * k, 0.8), (0.4, 0.06, 3.2), '#8a5a33', 'plank')
        for j in range(5):
            V(sc, (-3.12, 1.34 + 0.6 * k, -0.4 + j * 0.6), (0.26, 0.2, 0.42), ['#d8a05a', '#c47a3a', '#e8c27a'][(j + k) % 3])
    V(sc, (0, 0.55, 1.2), (4.4, 1.1, 0.7), '#e8e0cc', 'tiles')                            # counter
    V(sc, (0, 1.12, 1.2), (4.5, 0.06, 0.8), '#8a5a33', 'plank')
    V(sc, (-1.1, 1.17, 1.15), (1.1, 0.04, 0.6), '#b0b0b8', 'metal')                       # tray
    if croissants:
        for k in range(7):
            croissant(sc, (-1.5 + (k % 4) * 0.26, 1.24 + 0.08 * (k // 4), 1.05 + 0.18 * (k // 4)), 0.9, 0.3 * k)
    if crumbs:
        for k in range(9):
            sc.ell((-1.5 + 0.11 * k, 1.2, 1.1 + 0.05 * math.sin(k * 2.3)), (0.025, 0.012, 0.02), '#c47a3a', SMOOTH)
    V(sc, (1.5, 1.27, 1.1), (0.36, 0.24, 0.36), '#ff8fd1')                                # cake
    V(sc, (1.5, 1.42, 1.1), (0.08, 0.08, 0.08), '#e8322b')
    V(sc, (1.6, 3.4, 2.92), (0.5, 0.5, 0.03), '#f4f2ec')                                  # wall clock
    label(sc, (1.6, 3.4, 2.88), clock, 0.12, (0.6, 0.08, 0.08))
    if sign:
        signboard(sc, (-1.6, 3.35, 2.86), 1.15, 0.22, '#2f3a5a', sign, (1, 0.95, 0.6), 0.2)
    V(sc, (0, 3.9, 1.0), (0.4, 0.06, 0.4), '#fff1c0', glow=True)
    if night:
        glow(sc, (0, 3.85, 1.0), 1.2, (1.0, 0.85, 0.55), 0.25)


def office(sc, t):
    room(sc, '#e6eef5', '#a89a88', w=3.4, d=3.0)
    signboard(sc, (0, 3.35, 2.86), 1.8, 0.3, '#2f5a7a', 'TOWN INSURANCE', (1, 1, 1), 0.34)
    V(sc, (-2.1, 2.0, 2.9), (1.2, 0.9, 0.03), '#ffffff')
    label(sc, (-2.1, 2.2, 2.86), "13 O'CLOCK", 0.16, (0.75, 0.1, 0.1))
    label(sc, (-2.1, 1.85, 2.86), 'CLAIMS', 0.16, (0.15, 0.15, 0.2))
    V(sc, (1.9, 2.2, 2.92), (0.5, 0.5, 0.03), '#f4f2ec')
    label(sc, (1.9, 2.2, 2.88), '13:00', 0.11, (0.1, 0.1, 0.1))
    for k in range(2):
        V(sc, (2.8, 0.7, 1.6 + 0.62 * k), (0.6, 1.4, 0.58), '#8a96a8', 'metal')
    V(sc, (0, 0.5, 1.0), (2.6, 1.0, 0.9), '#8a5a33', 'plank')                             # desk
    V(sc, (0, 1.02, 1.0), (2.7, 0.06, 1.0), '#6a4226', 'plank')
    for k in range(4):
        V(sc, (-0.7 + 0.03 * k, 1.07 + 0.03 * k, 0.9), (0.42, 0.02, 0.55), '#f8f8f4')      # paper stack
    V(sc, (0.8, 1.15, 0.95), (0.34, 0.22, 0.04), '#1c1c22', 'metal')                     # monitor
    V(sc, (-2.9, 0.45, 0.4), (0.4, 0.9, 0.4), '#c87a4a')                                  # plant
    V(sc, (-2.9, 1.15, 0.4), (0.7, 0.6, 0.7), '#3f8f3a', 'fur')


TINT = {}


# ---------------------------------------------------------------- shots
def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)

    F = DIST.get((i, part), 1.55)

    def b(t):
        sc, c, g, fov = inner(t)
        mark_glow(sc)
        c, g = np.array(c, float), np.array(g, float)
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


DIST = {(0, 0): 1.0, (3, 0): 1.0, (4, 0): 1.0, (6, 0): 1.0, (5, 0): 1.0, (9, 0): 1.0, (12, 0): 1.0, (13, 0): 1.0,
        (14, 1): 1.15, (16, 1): 1.0, (11, 0): 1.3, (13, 1): 1.25, (14, 0): 1.2, (2, 0): 1.6, (1, 0): 1.4,
        (8, 0): 1.6, (15, 0): 1.45, (16, 0): 1.35, (7, 1): 1.5, (4, 1): 1.45, (3, 1): 1.45, (6, 1): 1.1}


def frozen_crowd(sc, seed, n=14, xr=(-7, 7), near=-2.2, far=4.6, avoid=None, pets=0.6):
    T0 = vc.T
    vc.T = FZ
    crowd(sc, FZ + seed * 0.37, seed, n=n, xr=xr, pets=pets, near=near, far=far, avoid=avoid)
    vc.T = T0


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; sc.glows = []; sc.beams = []; sc.fog = 0.0; u = t / max(dur, 0.1)
        L = LIGHT
        L['kind'] = 'night'
        # ---------------- 0: the rule
        if i == 0 and part == 0:                       # zoom down onto the town square at 12:59, Dot walking to work
            sc.fog = 0.25
            square(sc, t, 0, frozen=False, k13=min(1.0, u * 0.6))
            crowd(sc, t, 1, n=16, xr=(-8, 8), pets=0.6, far=4.6, avoid=(0.0, 1.6, 0))
            x = -0.9 + 0.35 * t
            a = noob(sc, (x, 0.12, -1.9), DS, 0.9, mood='smile', walk=t * 6, swing=0.8, look=(0.5, 0.1), **DOT)
            h = a['hand1']
            sc.box((h[0], h[1] - 0.02, h[2] - 0.12), (0.06, 0.06, 0.32), '#d8913f', SMOOTH, round_=0.05, R=rotm(0.3, 0.4, 0))
            vc.dog(sc, (x + 1.4, 0.12, -2.1), 0.6, 0.8, fur='#f2f2f2', belly='#ffffff', ear='#c98a4b', t=t, walk=t * 9, swing=1)
            return (sc,) + zoom_in(t, dur, (0.6, 2.5, -7.2), (0.2, 2.6, -1.9))
        if i == 0 and part == 1:                       # thirteen: everyone frozen mid-step
            sc.fog = 0.3
            square(sc, t, 0, frozen=True)
            frozen_crowd(sc, 1, n=16, xr=(-8, 8), avoid=(0.0, 1.6, 0))
            T0 = vc.T; vc.T = FZ
            a = noob(sc, (0.0, 0.12, -1.9), DS, 0.9, mood='shock', walk=1.2, swing=0.8, look=(0.5, 0.1), **DOT)
            vc.dog(sc, (1.5, 0.62, -2.1), 0.6, 0.8, fur='#f2f2f2', belly='#ffffff', ear='#c98a4b', t=FZ, walk=1.0, swing=1)
            bird(sc, -1.3, 2.6, -2.4, FZ, 1)
            bird(sc, 1.9, 3.1, -1.2, FZ, 2)
            vc.T = T0
            return (sc,) + swoop((-2.4, 2.0, -6.6), (2.0, 2.2, -6.4), (0.0, 2.2, -1.9), (0.2, 2.4, -1.9), t, dur, 50, 0.0)
        # ---------------- 1: ripple effects
        if i == 1 and part == 0:                       # cars stopped in the road, frozen pedestrians
            sc.fog = 0.25
            night_street(sc, t, 3, frozen=True)
            for k, (x, z, col, d) in enumerate(((-1.2, LANES[0], '#e8322b', 1), (2.6, LANES[0], '#2f7fd6', 1),
                                                (6.2, LANES[0], '#f4c430', 1), (0.8, LANES[1], '#ffffff', -1),
                                                (4.6, LANES[1], '#2ecc71', -1))):
                car(sc, x, z, col, d, FZ)
                hx = x + d * 1.0
                glow(sc, (hx, 0.5, z - 0.3), 0.35, (1, 0.95, 0.7), 0.5)
                glow(sc, (hx, 0.5, z + 0.3), 0.35, (1, 0.95, 0.7), 0.5)
            frozen_crowd(sc, 4, n=14, xr=(-6, 9), near=-2.2, avoid=(-3.2, 1.0, 0))
            return (sc,) + cam((-5.2, 1.5, -2.6), (1.5, 0.9, 0.6), t, dur, 0.18, 0.004, 48)
        if i == 1 and part == 1:                       # the mayor, mid-sneeze
            sc.fog = 0.2
            night_street(sc, t, 5, frozen=True)
            frozen_crowd(sc, 6, n=10, xr=(-7, 7), near=1.0)
            T0 = vc.T; vc.T = FZ
            mayor_sneeze(sc, (0.0, 0.12, -1.9), DS, 0.15)
            bird(sc, 1.2, 2.9, -2.2, FZ, 3)
            vc.T = T0
            label(sc, (0.0, 3.35, -1.9), 'AH-', 0.2, kind='bubble')
            return (sc,) + cam((0.4, 2.4, -5.0), (0.05, 2.0, -1.9), t, dur, 0.25, 0.003, 46)
        if i == 2:                                     # insurance has a form for it (daytime, busy office)
            L['kind'] = 'day'
            office(sc, t)
            a = noob(sc, (0.1, 0.0, 1.85), 1.0, 0.0, mood='smug', arm=0.1, arm2=0.9 + 0.5 * abs(math.sin(t * 7)), hold=0.3,
                     look=(-0.3, -0.2), **AGENT)
            h = a['hand1']
            sc.box((h[0], h[1] - 0.06, h[2] - 0.05), (0.07, 0.08, 0.07), '#c0392b', SMOOTH, round_=0.02)
            rng = np.random.default_rng(21)
            noob(sc, (-1.5, 0.0, 0.15), 0.95, math.pi - 0.5, mood='flat', arm=0.1, arm2=0.2, **rperson(rng))
            b2 = noob(sc, (2.0, 0.0, -0.2), 0.9, -0.4, mood='flat', arm=0.1, arm2=1.0, hold=0.8, look=(0, -0.4), lid=0.3, **rperson(rng))
            h = b2['hand1']
            phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 0.0, 1.3, 0.9)
            vc.dog(sc, (1.1, 0.0, -0.4), 0.6, -0.3, fur='#c98a4b', t=t)
            label(sc, (0.9, 2.75, 1.85), 'form 13-B.', 0.17, kind='bubble')
            return (sc,) + cam((0.5, 2.3, -2.6), (0.0, 1.7, 1.3), t, dur, 0.2, 0.006, 50)
        # ---------------- 3: Dot
        if i == 3 and part == 0:                       # zoom onto the bakery: Dot rolling dough in the window
            sc.fog = 0.2
            night_street(sc, t, 7, frozen=False, lights=1.0)
            bakery_ext(sc, t, lit=True)
            n0 = len(sc.p)
            a = noob(sc, (1.65, 0.12, BZ + 0.75), DS, 0.0, mood='smile', arm=0.6 + 0.15 * math.sin(t * 7), arm2=0.6 + 0.15 * math.sin(t * 7),
                     hold=0.6, look=(0, -0.5), **DOT)
            rolling_pin(sc, a)
            untint(sc, n0)
            vc.cat(sc, (-1.8, 0.12, 4.25), 0.6, 0.6, fur='#555555', t=t)
            return (sc,) + zoom_in(t, dur, (1.5, 2.1, 1.2), (1.65, 1.7, BZ + 0.7))
        if i == 3 and part == 1:                       # frozen at the window, eyes still moving
            sc.fog = 0.3
            night_street(sc, t, 7, frozen=True)
            bakery_ext(sc, t, lit=True)
            n0 = len(sc.p)
            T0 = vc.T; vc.T = FZ
            a = noob(sc, (1.65, 0.12, BZ + 0.75), DS, 0.0, mood='flat', arm=0.6, arm2=0.6, hold=0.6,
                     look=(0.9 * math.sin(t * 2.6), -0.1), **DOT)
            vc.T = T0
            rolling_pin(sc, a)
            untint(sc, n0)
            return (sc,) + cam((1.5, 2.15, 1.9), (1.65, 1.95, BZ + 0.7), t, dur, 0.22, 0.003, 44)
        # ---------------- 4: night one
        if i == 4 and part == 0:                       # over Dot's shoulder: something moves out in the fog
            sc.fog = 0.45
            night_street(sc, t, 7, frozen=True)
            front_houses(sc)
            bakery_ext(sc, t, lit=True)
            frozen_crowd(sc, 8, n=10, xr=(-5, 6), near=-2.2, far=3.5)
            sc.labels = []
            creature(sc, (0.6 + 0.9 * t, 0.12, -1.9), 0.7, math.pi / 2, t)
            return (sc,) + cam((1.65, 1.85, BZ + 1.9), (1.5, 0.9, -1.9), t, dur, 0.12, 0.002, 46)
        if i == 4 and part == 1:                       # her eyes dart
            sc.fog = 0.5
            night_street(sc, t, 7, frozen=True)
            bakery_ext(sc, t, lit=True)
            n0 = len(sc.p)
            T0 = vc.T; vc.T = FZ
            a = noob(sc, (1.65, 0.12, BZ + 0.75), DS, 0.0, mood='scared', arm=0.6, arm2=0.6, hold=0.6,
                     look=(-0.9 if (t * 3) % 2 < 1 else 0.7, 0.0), **DOT)
            vc.T = T0
            rolling_pin(sc, a)
            untint(sc, n0)
            label(sc, (1.65, 3.15, BZ + 0.75), '...a raccoon?', 0.15, kind='bubble')
            return (sc,) + cam((1.6, 2.25, 2.5), (1.65, 2.15, BZ + 0.7), t, dur, 0.3, 0.002, 40)
        # ---------------- 5: gnomes (morning)
        if i == 5 and part == 0:                       # every gnome on the block now faces the bakery
            L['kind'] = 'day'
            suburb(sc, t, 9)
            town_life(sc, t, 9, cars=True, kids=False, benches=False)
            bakery_ext(sc, t, lit=False)
            for k, (x, z) in enumerate(((-3.6, 4.0), (-2.5, 4.5), (-1.5, 3.95), (-0.6, 4.45), (0.2, 3.9), (-4.6, 4.45))):
                gnome(sc, (x, 0.12, z), 1.45 + 0.05 * math.sin(k), 1.3, k)
            rng = np.random.default_rng(10)
            noob(sc, (-5.6, 0.12, 4.25), 0.9, 0.9, mood='shock', pose='point', **rperson(rng))
            noob(sc, (-2.0, 0.12, -1.9), 0.85, 2.6, mood='shock', walk=t * 7, swing=0.6, **rperson(rng))
            vc.dog(sc, (-6.6, 0.12, 4.0), 0.55, 1.2, fur='#3b2a20', t=t, talk=tk(t, 1) * 0.6)
            label(sc, (-5.6, 2.85, 4.25), 'they moved again', 0.15, kind='bubble')
            return (sc,) + cam((-6.2, 1.5, 0.9), (0.6, 0.9, 4.6), t, dur, 0.15, 0.006, 46)
        if i == 5 and part == 1:                       # Dot in the doorway, gnomes staring at her
            L['kind'] = 'day'
            suburb(sc, t, 9)
            bakery_ext(sc, t, lit=False, door=1.0)
            noob(sc, (3.45, 0.12, BZ + 0.15), DS, 0.0, mood='shock', pose='shrug', **DOT)
            for k, x in enumerate((2.2, 2.9, 3.6, 4.3)):
                gnome(sc, (x, 0.12, 3.95 + 0.25 * (k % 2)), math.pi + 0.25 * (3.45 - x), 1.3, k)
            crowd(sc, t, 11, n=8, xr=(-6, 9), near=-2.2, far=3.0, pets=0.5)
            return (sc,) + cam((3.2, 1.6, 0.9), (3.4, 1.55, BZ), t, dur, 0.2, 0.006, 48)
        # ---------------- 6: night two
        if i == 6 and part == 0:                       # closer: the eyes on the bakery's own sidewalk
            sc.fog = 0.6
            night_street(sc, t, 7, frozen=True, hard=True)
            front_houses(sc)
            bakery_ext(sc, t, lit=True)
            frozen_crowd(sc, 12, n=8, xr=(-5, 6), near=-2.2, far=3.5)
            sc.labels = []
            creature(sc, (1.0 + 0.5 * t, 0.12, 2.3), 0.75, math.pi / 2, t)
            return (sc,) + cam((1.65, 1.85, BZ + 1.9), (1.4, 0.8, 1.0), t, dur, 0.18, 0.002, 46)
        if i == 6 and part == 1:                       # a twelve-foot cat shadow slides over a house
            sc.fog = 0.45
            night_street(sc, t, 13, frozen=True, hard=True)
            cat_shadow(sc, (-3.0 + 1.1 * t, 0.3, 7.3), 2.0, t)
            T0 = vc.T; vc.T = FZ
            rng = np.random.default_rng(14)
            noob(sc, (-1.4, 0.12, BACK_Z), 0.9, 0.3, mood='scared', walk=0.8, swing=0.9, look=(-0.8 * math.sin(t * 2), 0.1), **rperson(rng))
            vc.dog(sc, (-0.6, 0.12, BACK_Z - 0.2), 0.55, 0.5, fur='#d9b27c', t=FZ, walk=0.5, swing=1)
            vc.T = T0
            return (sc,) + cam((-1.8, 1.9, -1.2), (-2.0, 2.0, 7.0), t, dur, 0.18, 0.003, 52)
        # ---------------- 7: croissants gone (morning)
        if i == 7 and part == 0:
            L['kind'] = 'day'
            bakery_int(sc, t, croissants=False, crumbs=True, clock='7:00')
            a = noob(sc, (-0.9, 0.0, 1.9), 1.0, 0.1, mood='shock', arm=0.4, arm2=1.1, hold=0.9, look=(0, -0.3), **DOT)
            rng = np.random.default_rng(15)
            noob(sc, (1.4, 0.0, -0.3), 0.95, math.pi - 0.4, mood='flat', arm=0.1, **rperson(rng))
            noob(sc, (2.6, 0.0, -1.0), 0.9, math.pi - 0.6, mood='smile', arm=0.1, arm2=1.0, hold=0.8, **rperson(rng))
            vc.dog(sc, (0.4, 0.0, -0.7), 0.6, 0.5, fur='#f2f2f2', t=t)
            return (sc,) + cam((-0.5, 2.3, -2.4), (-0.7, 1.7, 1.4), t, dur, 0.2, 0.006, 50)
        if i == 7 and part == 1:
            L['kind'] = 'day'
            bakery_int(sc, t, croissants=False, crumbs=True, clock='7:00')
            noob(sc, (-0.9, 0.0, 1.9), 1.0, 0.0, mood='sad', pose='facepalm', **DOT)
            return (sc,) + cam((-0.8, 2.45, -0.6), (-0.9, 2.1, 1.9), t, dur, 0.25, 0.004, 46)
        # ---------------- 8: night three, locked in
        if i == 8:
            L['kind'] = 'dim'
            bakery_int(sc, t, night=True, clock='12:59')
            a = noob(sc, (0.4, 0.0, 1.9), 1.0, -0.15, mood='angry', arm=0.1, arm2=1.25, hold=0.6, look=(0.2, 0), **DOT)
            flashlight(sc, a, t, aim=(0.35, -0.25, -1.0), L=2.6)
            return (sc,) + cam((0.1, 2.0, -2.0), (0.3, 2.0, 1.9), t, dur, 0.3, 0.003, 46)
        # ---------------- 9: thirteen
        if i == 9 and part == 0:                       # the clock strikes thirteen
            sc.fog = 0.35
            square(sc, t, 0, frozen=True, k13=min(1.0, u * 1.6))
            if u > 0.6:
                sparkle(sc, (0.0, 7.75, 5.2), t, 10, 0.9 + (u - 0.6) * 2.0, 1.6)
            return (sc,) + swoop((0.8, 2.6, -1.2), (0.5, 3.4, 0.2), (0.0, 5.2, 6.0), (0.0, 5.6, 6.0), t, dur, 48, 0.0)
        if i == 9 and part == 1:                       # the door creaks open behind frozen Dot
            L['kind'] = 'night'; sc.fog = 0.25
            bakery_int(sc, t, night=True, door=min(1.0, u * 0.9), clock='13:00')
            T0 = vc.T; vc.T = FZ
            a = noob(sc, (0.4, 0.0, 1.9), 1.0, -0.15, mood='shock', arm=0.1, arm2=1.25, hold=0.6,
                     look=(0.6 * math.sin(t * 2), 0), **DOT)
            vc.T = T0
            flashlight(sc, a, t, aim=(0.35, -0.25, -1.0), L=2.6)
            return (sc,) + cam((0.9, 1.7, -2.4), (1.0, 1.8, 2.4), t, dur, 0.2, 0.002, 50)
        # ---------------- 10-12: the shadow, the light, the cat
        if i == 10:
            L['kind'] = 'night'; sc.fog = 0.2
            bakery_int(sc, t, night=True, door=0.9, clock='13:00')
            cat_shadow(sc, (1.0, 0.7, 2.84), 1.8 + 0.4 * u, t)
            T0 = vc.T; vc.T = FZ
            a = noob(sc, (0.4, 0.0, 1.6), 1.0, -0.15, mood='shock', arm=0.1, arm2=1.25, hold=0.6,
                     look=(-0.9, 0.2), **DOT)
            vc.T = T0
            flashlight(sc, a, t, aim=(0.35, -0.25, -1.0), L=2.6)
            return (sc,) + cam((0.5, 1.2, -2.9), (0.2, 2.4, 2.4), t, dur, 0.25, 0.002, 54)
        if i == 11:                                    # a paw steps into the flashlight's circle
            L['kind'] = 'night'
            bakery_int(sc, t, night=True, door=0.9, clock='13:00')
            spotlight(sc, 0.9, 0.01, -0.3, 0.6)
            glow(sc, (0.9, 0.05, -0.3), 0.9, (1, 0.95, 0.75), 0.35)
            beam(sc, (0.55, 1.6, 1.4), (0.9, 0.05, -0.3), 0.6, 0.18)
            x = -0.6 + 1.2 * min(1.0, u * 1.2)
            vc.cat(sc, (x, 0.0, -0.3), 0.75, math.pi / 2 - 0.2, t=t, walk=t * 7, swing=1.0 if u < 0.85 else 0.0, mood='smile', **BIS)
            return (sc,) + cam((1.5, 0.55, -2.2), (0.6, 0.35, -0.3), t, dur, 0.15, 0.002, 46)
        if i == 12:                                    # reveal: Biscuit, croissant in mouth
            L['kind'] = 'night'
            bakery_int(sc, t, night=True, door=0.9, clock='13:00')
            spotlight(sc, 0.9, 0.01, -0.3, 0.6)
            glow(sc, (0.9, 0.5, -0.4), 1.0, (1, 0.95, 0.75), 0.4)
            n0 = len(sc.p)
            vc.cat(sc, (0.9, 0.0, -0.3), 0.8, 0.0, t=t, lid=0.35, mood='smug', **BIS)
            croissant(sc, (0.9, 0.52, -0.78), 0.9, 0.0)
            untint(sc, n0)
            return (sc,) + cam((0.75, 0.85, -2.0), (0.9, 0.5, -0.4), t, dur, 0.3, 0.002, 44)
        # ---------------- 13: cats don't freeze
        if i == 13 and part == 0:                      # Biscuit strolls through the frozen town
            sc.fog = 0.3
            night_street(sc, t, 17, frozen=True)
            frozen_crowd(sc, 18, n=14, xr=(-7, 7), near=-2.2, avoid=(-0.6 + 0.8 * t, 1.0, -1.0))
            x = -1.4 + 0.8 * t
            vc.cat(sc, (x, 0.12, -1.75), 0.75, -math.pi / 2 + 0.3, t=t, walk=t * 7, swing=1.0, mood='smug', **BIS)
            return (sc,) + swoop((x - 2.2, 0.9, -4.4), (x + 0.6, 1.1, -4.2), (x, 0.5, -1.75), (x + 0.3, 0.5, -1.75), t, dur, 46, 0.003)
        if i == 13 and part == 1:                      # sitting on the mayor's hat, mid-sneeze
            sc.fog = 0.2
            night_street(sc, t, 5, frozen=True)
            frozen_crowd(sc, 6, n=10, xr=(-7, 7), near=1.0)
            T0 = vc.T; vc.T = FZ
            a = mayor_sneeze(sc, (0.0, 0.12, -1.9), DS, 0.15)
            vc.T = T0
            tp = a['top']
            vc.cat(sc, (tp[0], tp[1] + 0.02, tp[2] + 0.05), 0.42, -0.3, t=t, lid=0.4, mood='smug', **BIS)
            return (sc,) + cam((0.5, 2.6, -5.4), (0.05, 2.4, -1.9), t, dur, 0.2, 0.003, 46)
        # ---------------- 14: gnomes and croissants
        if i == 14 and part == 0:                      # nudging a gnome around
            sc.fog = 0.35
            night_street(sc, t, 9, frozen=True)
            bakery_ext(sc, t, lit=True)
            gy = math.pi * min(1.0, u * 1.3)
            gnome(sc, (-0.6, 0.12, 4.2), gy, 1.3, 1)
            gnome(sc, (-1.7, 0.12, 4.0), 1.5, 1.3, 2)
            vc.cat(sc, (-0.6 + 0.5 * math.sin(gy), 0.12, 4.2 + 0.5 * math.cos(gy) * -1), 0.6, gy + math.pi, t=t, mood='smug', **BIS)
            return (sc,) + cam((-0.3, 1.2, 1.4), (-0.7, 0.6, 4.2), t, dur, 0.2, 0.003, 46)
        if i == 14 and part == 1:                      # croissants, at 1 a.m.
            L['kind'] = 'dim'
            bakery_int(sc, t, night=True, clock='13:00')
            vc.cat(sc, (-1.1, 1.15, 1.2), 0.6, 0.2, t=t, talk=tk(t, 0, 14), lid=0.5, mood='smile', **BIS)
            sparkle(sc, (-1.1, 1.7, 1.0), t, 5, 0.4, 0.7)
            return (sc,) + cam((-0.8, 1.9, -0.6), (-1.1, 1.5, 1.2), t, dur, 0.25, 0.003, 46)
        # ---------------- 15: "twin, you could have asked"
        if i == 15:
            L['kind'] = 'lamp'
            bakery_int(sc, t, night=True, clock='13:01')
            noob(sc, (0.3, 0.0, 1.9), 1.0, -0.35, mood='smile', lid=0.3, arm=0.1, arm2=0.9, hold=0.5, look=(-0.5, -0.4),
                 talk=speak(t) * 0.25, **DOT)
            vc.cat(sc, (-0.7, 1.15, 1.25), 0.6, 0.9, t=t, lid=0.4, mood='smile', look=(0.5, 0.3), **BIS)
            croissant(sc, (-0.95, 1.22, 1.0), 0.8, 0.4)
            label(sc, (0.3, 3.1, 1.9), 'twin. you could have asked.', 0.13, kind='bubble')
            return (sc,) + cam((-0.6, 2.1, -1.3), (-0.2, 1.75, 1.6), t, dur, 0.18, 0.003, 48)
        # ---------------- 16: night security
        if i == 16 and part == 0:                      # next day: Biscuit on duty, a badge and a cap
            L['kind'] = 'day'
            bakery_int(sc, t, croissants=True, clock='9:00', sign='NIGHT SECURITY')
            n0 = len(sc.p)
            vc.cat(sc, (0.3, 1.15, 1.2), 0.6, 0.0, t=t, lid=0.3, mood='smug', **BIS)
            sc.box((0.3, 1.78, 0.98), (0.17, 0.05, 0.17), '#2f3a8a', SMOOTH, round_=0.04)       # tiny cap
            sc.box((0.3, 1.74, 0.8), (0.13, 0.015, 0.08), '#2f3a8a', SMOOTH, round_=0.01)
            sc.cyl((0.3, 1.4, 0.92), 0.05, 0.012, GOLD, PLASTIC, round_=0.01, R=rotm(0, math.pi / 2, 0))   # badge
            noob(sc, (1.4, 0.0, 1.95), 1.0, -0.3, mood='smug', arm=0.1, arm2=0.1, look=(-0.5, -0.2), **DOT)
            rng = np.random.default_rng(23)
            noob(sc, (-1.2, 0.0, 0.0), 0.95, math.pi - 0.6, mood='shock', pose='point', **rperson(rng))
            noob(sc, (2.4, 0.0, -0.4), 0.9, -0.3, pose='shrug', mood='smile', **OLD)
            label(sc, (-1.2, 2.9, 0.0), 'she has a badge??', 0.15, kind='bubble')
            return (sc,) + cam((0.4, 2.2, -2.6), (0.4, 1.6, 1.3), t, dur, 0.2, 0.006, 50)
        if i == 16 and part == 1:                      # thirteen again: she clocks out through the frozen square
            sc.fog = 0.3
            square(sc, t, 0, frozen=True)
            frozen_crowd(sc, 1, n=16, xr=(-8, 8), avoid=(0.0, 1.6, 0))
            x = -0.3 + 0.5 * t
            vc.cat(sc, (x, 0.12, -1.0), 0.75, -math.pi / 2 - 0.6, t=t, walk=t * 6, swing=1.0, mood='smug', **BIS)
            R = rotm(-math.pi / 2 - 0.6, 0, 0)
            croissant(sc, tuple(np.array((x, 0.12, -1.0)) + R @ np.array([0, 0.52, -0.6])), 0.75, -math.pi / 2 - 0.6)
            return (sc,) + swoop((x - 0.5, 1.0, -4.2), (x - 0.2, 3.4, -6.8), (x, 0.6, -1.0), (x + 0.4, 2.6, 2.0), t, dur, 50, 0.0)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('FROZEN', 0.5, 0.26, 0.1, 9, (0.6, 0.9, 1.0), 150, -0.08)],
    (6, 1): [('12 FT', 0.7, 0.3, 0.3, 9, (1.0, 0.85, 0.3), 150, 0.1)],
    (7, 1): [('0 CROISSANTS', 0.5, 0.24, 0.05, 9, (1.0, 0.35, 0.3), 110, -0.06)],
    (8, 0): [('LOCKED IN', 0.5, 0.25, 0.6, 9, (0.3, 0.95, 0.5), 130, -0.05)],
    (12, 0): [('IT WAS THE CAT', 0.5, 0.24, 0.5, 9, (1.0, 0.7, 0.25), 100, 0.06)],
    (13, 1): [('+1 MIN', 0.72, 0.22, 0.2, 9, (0.78, 0.5, 1.0), 130, 0.1)],
}


def shots():
    out = []
    for i in range(N):
        if i in SPLIT:
            ts = WT[i][SPLIT[i]][1] - 0.05
            ts = round(ts * FPS) / FPS
            out += [(i, 0, 0.0, ts), (i, 1, ts, D[i] - ts)]
        else:
            out.append((i, 0, 0.0, D[i]))
    return out


# ---------------------------------------------------------------- 2D overlays
def word_caption(ctx, i, t):
    cur = None
    for wd, a, b in WT[i]:
        if a <= t < b + 0.1:
            cur = (wd, a)
    if cur is None:
        return
    wd, a = cur
    pop = min(1, (t - a) / 0.06)
    size = 128 * (0.8 + 0.2 * pop)
    ctx.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ext = ctx.text_extents(wd)
    while ext[4] > W - 80:
        size *= 0.9; ctx.set_font_size(size); ext = ctx.text_extents(wd)
    x, y = (W - ext[4]) / 2, H * 0.7
    ctx.move_to(x, y); ctx.text_path(wd)
    ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(18); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.set_source_rgb(1, 1, 1); ctx.fill()


def project(p, c, g, fov):
    c = np.array(c, float)
    fw = np.array(g, float) - c; fw /= np.linalg.norm(fw)
    rt = np.cross([0, 1, 0], fw); rt /= np.linalg.norm(rt); up = np.cross(fw, rt)
    th = math.tan(math.radians(fov) / 2)
    d = np.array(p, float) - c; z = d @ fw
    return ((d @ rt / z) / (th * W / H) + 1) / 2 * W, (1 - (d @ up / z) / th) / 2 * H, z


def bubble(ctx, x, y, text, size=40):
    ctx.select_font_face('Poppins', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    e = ctx.text_extents(text)
    w, h = e[4] + size * 1.0, size * 1.55
    x = min(max(x, w / 2 + 20), W - w / 2 - 20)
    bx, by = x - w / 2, y - h - size * 0.45
    r = h / 2.2
    ctx.new_sub_path()
    ctx.arc(bx + w - r, by + r, r, -math.pi / 2, 0); ctx.arc(bx + w - r, by + h - r, r, 0, math.pi / 2)
    ctx.line_to(x + size * 0.3, by + h); ctx.line_to(x, by + h + size * 0.4); ctx.line_to(x - size * 0.3, by + h)
    ctx.arc(bx + r, by + h - r, r, math.pi / 2, math.pi); ctx.arc(bx + r, by + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, 0.95); ctx.fill_preserve()
    ctx.set_source_rgba(0, 0, 0, 0.25); ctx.set_line_width(3); ctx.stroke()
    ctx.move_to(x - e[4] / 2, by + h / 2 + e[3] / 2 - 2)
    ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.show_text(text)



def occluders(sc):
    """arrays of the small primitives (people, props) used to hide sign text that is behind them."""
    if hasattr(sc, '_occ'):
        return sc._occ
    bx, el = [], []
    for (t, m, c, fr, a, b, r, R) in sc.p:
        if t == 2 and max(r) < 1.2:
            bx.append((a, np.array(r) + r[0] * 0, R))
        elif t == 0 and max(r) < 1.2:
            el.append((a, np.array(r), R))
        elif t == 1:
            mid = (np.array(a) + np.array(b)) / 2; hl = np.linalg.norm(np.array(b) - np.array(a)) / 2 + max(r[0], r[1])
            if hl < 1.2:
                el.append((mid, np.array([max(r[0], r[1])] * 3) + 0, np.eye(3)))
        elif t == 3 and max(r[0], r[1]) < 1.2:
            el.append((a, np.array([r[0], r[1], r[0]]), R))
    def pack(L):
        if not L:
            return None
        return (np.array([x[0] for x in L], float), np.array([x[1] for x in L], float), np.array([np.asarray(x[2]) for x in L], float))
    sc._occ = (pack(bx), pack(el))
    return sc._occ


def blocked(sc, o, p):
    """is the segment camera->p hit by a small primitive before reaching p?"""
    bx, el = occluders(sc)
    o = np.array(o, float); d = np.array(p, float) - o
    for kind, pk in (('b', bx), ('e', el)):
        if pk is None:
            continue
        C, Hh, R = pk
        lo = np.einsum('nji,nj->ni', R, o[None] - C)          # R^T (o - c)
        ld = np.einsum('nji,j->ni', R, d)
        if kind == 'b':
            with np.errstate(divide='ignore', invalid='ignore'):
                t1 = (-Hh - lo) / ld; t2 = (Hh - lo) / ld
            tn = np.nanmax(np.minimum(t1, t2), axis=1); tf = np.nanmin(np.maximum(t1, t2), axis=1)
            hit = (tn <= tf) & (tf > 0) & (tn < 0.97)
        else:
            lo2, ld2 = lo / Hh, ld / Hh
            A = (ld2 * ld2).sum(1); B = 2 * (lo2 * ld2).sum(1); Cc = (lo2 * lo2).sum(1) - 1
            disc = B * B - 4 * A * Cc
            tn = (-B - np.sqrt(np.maximum(disc, 0))) / (2 * A)
            hit = (disc > 0) & (tn > 0) & (tn < 0.97)
        if hit.any():
            return True
    return False


def draw_labels(ctx, sc, c, g, fov, t):
    for pos, text, h, col, kind, outline in getattr(sc, 'labels', []):
        px, py, z = project(pos, c, g, fov)
        if z < 0.2:
            continue
        size = h / (2 * z * math.tan(math.radians(fov) / 2)) * H
        if kind == 'bubble':
            k = min(1, t / 0.15)
            bubble(ctx, px, py, text, size=max(34, min(62, size * 1.0)) * (0.6 + 0.4 * k))
            continue
        if size < 6:
            continue
        ctx.select_font_face('Poppins', 0, 1)
        ctx.set_font_size(size)
        e = ctx.text_extents(text)
        # hide the parts of the sign text that are behind people/props
        cc = np.array(c, float); fw = np.array(g, float) - cc; fw /= np.linalg.norm(fw)
        rt = np.cross([0, 1, 0], fw); rt /= np.linalg.norm(rt)
        wworld = e[4] / H * 2 * z * math.tan(math.radians(fov) / 2)
        ns = 14
        ctx.save(); ctx.new_path(); any_vis = False
        for j in range(ns):
            sx = (j + 0.5) / ns - 0.5
            p = np.array(pos, float) + rt * sx * wworld
            if not blocked(sc, cc, p):
                x0 = px - e[4] / 2 + j * e[4] / ns
                ctx.rectangle(x0 - 1, py - size * 1.2, e[4] / ns + 2, size * 2.4); any_vis = True
        if any_vis:
            ctx.clip()
            ctx.move_to(px - e[4] / 2 - e[0], py + e[3] / 2)
            ctx.set_source_rgb(*col); ctx.show_text(text)
        ctx.restore()


def heart_path(ctx, s):
    ctx.move_to(0, s * 0.35)
    ctx.curve_to(-s * 1.0, -s * 0.3, -s * 0.45, -s * 0.95, 0, -s * 0.45)
    ctx.curve_to(s * 0.45, -s * 0.95, s * 1.0, -s * 0.3, 0, s * 0.35)
    ctx.close_path()


def sticker(ctx, text, x, y, age, life, col, size, ang):
    if age < 0:
        return
    k = min(1.0, age / 0.22)
    sc_ = 1 + 1.70158 * (k - 1) ** 3 + 0.70158 * (k - 1) ** 2 * 1.0 if k < 1 else 1.0   # ease-out-back
    sc_ = max(0.05, sc_)
    alpha = 1.0 if life > 0.25 else max(0.0, life / 0.25)
    ctx.save()
    ctx.translate(x * W, y * H - (age * 30 if text == 'HEART' else 0))
    ctx.rotate(ang + 0.07 * math.sin(age * 9))
    ctx.scale(sc_, sc_)
    ctx.push_group()
    if text == 'HEART':
        heart_path(ctx, size)
        ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(16); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
        ctx.set_source_rgb(*col); ctx.fill()
    else:
        ctx.select_font_face('Poppins', 0, 1); ctx.set_font_size(size)
        e = ctx.text_extents(text)
        ctx.move_to(-e[4] / 2 - e[0], e[3] / 2); ctx.text_path(text)
        ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(size * 0.16); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
        ctx.set_source_rgb(*col); ctx.fill()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)
    ctx.restore()


def window_frame(ctx):
    ctx.save()
    ctx.set_source_rgb(0.95, 0.94, 0.9)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    ctx.rectangle(0, 0, W, H); ctx.rectangle(90, 260, W - 180, H - 640); ctx.fill()
    ctx.rectangle(W / 2 - 14, 260, 28, H - 640); ctx.fill()
    ctx.rectangle(90, 260 + (H - 640) / 2 - 14, W - 180, 28); ctx.fill()
    ctx.set_source_rgb(0.62, 0.22, 0.24)
    ctx.rectangle(0, 0, 150, H); ctx.fill(); ctx.rectangle(W - 150, 0, 150, H); ctx.fill()
    ctx.set_source_rgba(0, 0, 0, 0.18)
    for x in range(20, 150, 40):
        ctx.rectangle(x, 0, 6, H); ctx.fill(); ctx.rectangle(W - x, 0, 6, H); ctx.fill()
    ctx.restore()


def draw_fx(ctx, sc, c, g, fov, t):
    th = 2 * math.tan(math.radians(fov) / 2)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for p0, p1, w, a in getattr(sc, 'beams', []):
        x0, y0, z0 = project(p0, c, g, fov); x1, y1, z1 = project(p1, c, g, fov)
        if z0 < 0.15 or z1 < 0.15:
            continue
        r1 = w / (z1 * th) * H / 2
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) + 1e-6; nx, ny = -dy / L, dx / L
        r0 = max(6, 0.06 / (z0 * th) * H)
        gr = cairo.LinearGradient(x0, y0, x1, y1)
        gr.add_color_stop_rgba(0, 1, 0.95, 0.75, a); gr.add_color_stop_rgba(1, 1, 0.95, 0.75, 0.0)
        ctx.move_to(x0 + nx * r0, y0 + ny * r0); ctx.line_to(x1 + nx * r1, y1 + ny * r1)
        ctx.line_to(x1 - nx * r1, y1 - ny * r1); ctx.line_to(x0 - nx * r0, y0 - ny * r0); ctx.close_path()
        ctx.set_source(gr); ctx.fill()
    for p, r, col, a in getattr(sc, 'glows', []):
        px, py, z = project(p, c, g, fov)
        if z < 0.15:
            continue
        R = r / (z * th) * H
        if R < 2 or px < -R or px > W + R or py < -R or py > H + R:
            continue
        gr = cairo.RadialGradient(px, py, 0, px, py, R)
        gr.add_color_stop_rgba(0, col[0], col[1], col[2], a); gr.add_color_stop_rgba(0.35, col[0], col[1], col[2], a * 0.45)
        gr.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        ctx.set_source(gr); ctx.arc(px, py, R, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def fog(ctx, t, k):
    if k <= 0:
        return
    ctx.save()
    gr = cairo.LinearGradient(0, H * 0.35, 0, H)
    gr.add_color_stop_rgba(0, 0.7, 0.75, 0.9, 0); gr.add_color_stop_rgba(0.5, 0.7, 0.75, 0.9, 0.16 * k)
    gr.add_color_stop_rgba(1, 0.7, 0.75, 0.9, 0.26 * k)
    ctx.set_source(gr); ctx.paint()
    for j in range(8):
        x = ((j * 0.41 + t * 0.035 * (1 + j % 3)) % 1.6 - 0.3) * W
        y = H * (0.5 + 0.065 * j)
        ctx.save(); ctx.translate(x, y); ctx.scale(1.0, 0.32)
        R = W * (0.45 + 0.08 * (j % 3))
        gr = cairo.RadialGradient(0, 0, 0, 0, 0, R)
        gr.add_color_stop_rgba(0, 0.78, 0.82, 0.95, 0.2 * k); gr.add_color_stop_rgba(1, 0.78, 0.82, 0.95, 0)
        ctx.set_source(gr); ctx.arc(0, 0, R, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.restore()



def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        draw_fx(ctx, sc, c, g, fov, t)
        fog(ctx, t + 3 * i, getattr(sc, 'fog', 0.0))
        draw_labels(ctx, sc, c, g, fov, t)
        for (txt, x, y, t0, t1, col, size, ang) in STICKERS.get((i, part), []):
            if t0 <= t < min(t1, dur):
                sticker(ctx, txt, x, y, t - t0, min(t1, dur) - t, col, size, ang)
        word_caption(ctx, i, tl)
    return f


# ---------------------------------------------------------------- audio
def whoosh(dur=0.25, vol=0.12):
    n = int(SR * dur); t = np.arange(n) / SR
    noise = np.random.default_rng(1).normal(0, 1, n)
    k = np.exp(-((t - dur * 0.4) / (dur * 0.25)) ** 2)
    a = np.convolve(noise, np.ones(8) / 8, 'same') - np.convolve(noise, np.ones(40) / 40, 'same')
    return (a * k * vol).astype(np.float32)


def pad_note(freq, dur, vol):
    n = int(SR * dur); t = np.arange(n) / SR
    env = np.minimum(1, t / 0.35) * np.minimum(1, (dur - t) / 0.5)
    x = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2.003 * t) + 0.15 * np.sin(2 * np.pi * freq * 0.5 * t)
    x *= 1 + 0.08 * np.sin(2 * np.pi * 4.5 * t)
    return (x * env * vol).astype(np.float32)


def _env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def _hp(x, k=6):
    return x - np.convolve(x, np.ones(k) / k, 'same')


def _kick(vol=0.55):
    n = int(SR * 0.45); t = np.arange(n) / SR
    f = 46 + 110 * np.exp(-t * 32)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.16)
    x += 0.25 * np.tanh(4 * x)
    return (x * vol).astype(np.float32)


def _clap(vol=0.16, seed=0):
    n = int(SR * 0.3); rng = np.random.default_rng(seed)
    x = _hp(rng.normal(0, 1, n), 4) * 0.7 + np.sin(2 * np.pi * 210 * np.arange(n) / SR) * 0.3
    e = np.zeros(n)
    for k, o in enumerate((0.0, 0.011, 0.022)):              # three quick hand hits
        s = int(o * SR); e[s:] += _env(n - s, 0.001, 0.012 if k < 2 else 0.09)
    return (x * e * vol).astype(np.float32)


def _hat(vol=0.05, d=0.025, seed=1):
    n = int(SR * 0.12); rng = np.random.default_rng(seed)
    return (_hp(rng.normal(0, 1, n), 2) * _env(n, 0.0005, d) * vol).astype(np.float32)


def _bass808(f0, dur, vol=0.22, glide_from=None):
    n = int(SR * dur); t = np.arange(n) / SR
    f = np.full(n, f0, float)
    if glide_from:
        f = f0 + (glide_from - f0) * np.exp(-t * 18)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR)
    x = np.tanh(1.6 * x) * np.minimum(1, t / 0.005) * np.exp(-t / (dur * 0.9)) * np.minimum(1, (dur - t) / 0.03)
    return (x * vol).astype(np.float32)


def _keys(freq, dur, vol):
    """soft electric-piano: sine + bell partial, tremolo, gentle decay."""
    n = int(SR * dur); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 6) + \
        0.12 * np.sin(2 * np.pi * freq * 7.0 * t) * np.exp(-t * 18)
    x *= (1 + 0.15 * np.sin(2 * np.pi * 5.0 * t)) * np.minimum(1, t / 0.01) * np.exp(-t / 1.2) * np.minimum(1, (dur - t) / 0.08)
    return (x * vol).astype(np.float32)



def music(total, bright_at, dark_at, bpm=80):
    """SPOOKY version of the template's original hip-hop beat: C minor, slower and sparser (no claps, quiet hats,
    a low 808 pulse, soft keys and a music-box bell). The Thursday-skate payoff (bright_at..dark_at) brings the full
    beat back (kick, clap, swung hats, hook) and the last beat drops back to the eerie version."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81
    prog = [(0, [0, 3, 7, 10]), (8, [0, 4, 7, 11]), (5, [0, 3, 7, 10]), (7, [0, 4, 7, 10])]   # Cm7 Abmaj7 Fm7 G7
    bell = [24, 27, 31, 30, 27, 26]
    hook = [12, 15, 19, 17, 15, 12, 10, 12]

    def put(x, t, g=1.0):
        a = int(t * SR)
        if a < len(out):
            out[a:a + len(x)] += x[:len(out) - a] * g

    def sw(k):
        return k * s16 + (0.28 * s16 if k % 2 else 0.0)
    t0, b = 0.0, 0
    while t0 < total:
        bright = bright_at - 0.2 <= t0 < dark_at - 0.5
        rt, ch = prog[b % 4]
        f_root = root * 2 ** ((rt - 12) / 12)
        if bright:
            for k in (0, 7, 10):
                put(_kick(), t0 + k * s16, 0.85)
            for k in (4, 12):
                put(_clap(seed=b + k), t0 + k * s16)
            for k in range(16):
                if k % 2 == 0 or k in (11, 15):
                    put(_hat(0.045 if k % 4 == 0 else 0.032, seed=k), t0 + sw(k))
            for j in range(6):
                put(_hat(0.022 + 0.004 * j, 0.012, seed=40 + j), t0 + 14 * s16 + j * s16 / 3)
            put(_bass808(f_root, beat * 1.7, 0.2), t0)
            put(_bass808(f_root * 1.5, beat * 0.9, 0.16, glide_from=f_root), t0 + 10 * s16)
            for n_ in ch:
                put(_keys(root * 2 ** ((rt + n_) / 12), bar * 0.95, 0.03), t0 + 0.02)
            for k, n_ in enumerate(hook):
                put(pluck(root * 2 ** (n_ / 12), s16 * 1.8, 0.035), t0 + sw(2 * k))
        else:
            put(_kick(0.4), t0, 0.8)                                       # low pulse only
            if b % 2 == 1:
                put(_kick(0.3), t0 + 10 * s16, 0.7)
            for k in (0, 4, 8, 12):
                put(_hat(0.018, seed=k), t0 + k * s16)
            put(_bass808(f_root, beat * 3.2, 0.2), t0)
            for n_ in ch:
                put(_keys(root * 2 ** ((rt + n_) / 12), bar * 0.98, 0.026), t0 + 0.02)
            if b % 2 == 0:                                                  # music-box bell
                for k, n_ in enumerate(bell):
                    put(pluck(root * 2 ** ((n_ + rt % 12 * 0) / 12) * 0.5, beat * 1.2, 0.028), t0 + k * beat * 0.5 + beat)
        t0 += bar; b += 1
    out = out[:int(SR * total)]
    fade = np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0)) * np.minimum(1, np.arange(len(out)) / (SR * 0.05))
    out = out * fade
    return (out / max(1e-6, np.abs(out).max()) * 0.22).astype(np.float32)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1]
    SH = shots()
    print('total', round(sum(D), 2), 'shots', len(SH))
    if mode == 'stills':
        rw = int(sys.argv[2]) if len(sys.argv) > 2 else 270
        only = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
        os.environ['SPP'] = '1'
        ims = []
        for n_, (i, part, off, dur) in enumerate(SH):
            if only and n_ not in only:
                continue
            b = build_shot(i, part, dur)
            st = render_scene(f'{OUT}/st.png', 0, b, overlay(i, off, b, dur), rw=rw, rh=rw * 16 // 9, times=[dur * 0.6])
            im = cv2.resize(st[0], (270, 480))
            cv2.putText(im, str(n_), (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
            ims.append(im)
        while len(ims) % 8:
            ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(f'{OUT}/sheet.jpg', np.vstack([np.hstack(ims[k:k + 8]) for k in range(0, len(ims), 8)]))
    else:
        os.environ['SPP'] = os.environ.get('SPP', '2')
        files = []
        for n_, (i, part, off, dur) in enumerate(SH):
            f = f'{OUT}/shot{n_:02d}.mp4'
            if not os.path.exists(f):
                b = build_shot(i, part, dur)
                render_scene(f, dur, b, overlay(i, off, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        total = sum(D)
        a = music(total, sum(D[:15]), sum(D[:16]) + shot_off(16, 1)) * 0.9
        st = 0.0
        for i in range(N):
            v = load_wav(f'{OUT}/vo2/p{i}.wav'); s0 = int(VB[i][0] * SR)
            v = v[s0:]
            p = int((st + LEAD) * SR); a[p:p + len(v)] += v[:len(a) - p] * 1.15
            st += D[i]
        # no whooshes on cuts (user: no loud/noisy sound effects)
        a /= max(1, np.abs(a).max() / 0.95)
        write_wav(f'{OUT}/audio.wav', a)
        finish(files, f'{OUT}/audio.wav', f'{OUT}/final.mp4')
