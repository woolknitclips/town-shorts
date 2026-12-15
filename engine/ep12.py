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

OUT = 'ep12'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ["In this town, every time you're lonely, a rain cloud follows you.",
         'Weather report: Gary, drizzle. Again.',
         "The mayor's cloud came to his birthday. He called it a mist.",
         'Then Nia moved in next door. Her cloud had thunder.',
         'She had a ball and nobody to kick it to.',
         "I'm seventy-eight. My last kick: 1971.",
         'But I locked in. Knee brace. Lucky socks.',
         'First kick went straight into my own mailbox.',
         'Nia laughed so hard her thunder stopped.',
         "Second kick: the mayor's hat. Plus one thousand aura.",
         'We played all week. By Friday, her cloud was gone.',
         "Then she pointed up. Unc. You've got one too.",
         "I hadn't noticed. It had been there for years.",
         'It rained one last time. Then, a rainbow.',
         "Next day's report: Nia and Unc. Sunny.",
         'Gary: still drizzling. Somebody play ball with Gary.']
N = len(LINES)
SPLIT = {0: 7, 1: 2, 2: 7, 3: 6, 4: 5, 5: 2, 6: 4, 7: 4, 9: 5, 10: 4, 11: 4, 12: 3, 13: 5, 14: 3, 15: 3}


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





# ---------------------------------------------------------------- cast for this episode
UNC = dict(skin='#f0c8a8', shirt='#f4f2ec', jacket='#8a5a3a', pants='#5a6f8a', hat='cap', hatcol='#6b6b70', hair='#d9d9d9',
           glasses=True)
UNC_KICK = dict(UNC, shoes='#e8322b')                       # lucky socks
NIA = dict(skin='#8a5a3a', shirt='#ff8c1a', pants='#2b3f5c', hat='bun', hair='#1a1410')
MAYOR = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#1c1c1e', pants='#1c1c1e', hat='tophat', hatcol='#1c1c1e', hair='#9a9a9a')
MAYOR_BARE = dict(MAYOR, hat='hair')
GARY = dict(skin='#e2a873', shirt='#9aa3ad', jacket='#5a6270', pants='#3a3f48', hat='hair', hair='#3b2414')
ANCHOR = dict(skin='#c98a5c', shirt='#ffffff', jacket='#e8322b', pants='#1c1c1e', hat='long', hair='#111111')
VS = vc.VOX_SCALE
NIGHT = (0.62, 0.66, 0.78)        # (unused) grey-blue multiply


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def cloud(sc, p, t, s=1.0, dark=0.0, rain=True, bolt=False, seed=0, floor=0.12):
    """the loneliness cloud: puffy, follows the head (p = point above the head), rains straight down on its owner."""
    if s <= 0.03:
        return
    c0, c1 = np.array([0.86, 0.88, 0.92]), np.array([0.42, 0.45, 0.52])
    col = c0 * (1 - dark) + c1 * dark
    hx = '#%02x%02x%02x' % tuple(int(v * 255) for v in col)
    bob = 0.04 * math.sin(t * 2.1 + seed)
    x, y, z = p[0], p[1] + bob, p[2]
    for k, (dx, dy, r) in enumerate(((-0.22, 0.0, 0.2), (0.0, 0.08, 0.26), (0.24, 0.01, 0.19), (-0.1, -0.06, 0.18),
                                     (0.12, -0.06, 0.18))):
        sc.ell((x + dx * s, y + dy * s, z + 0.03 * (k % 2) * s), (r * s, r * 0.85 * s, r * 0.9 * s), hx, SMOOTH)
    if rain:
        rng = np.random.default_rng(seed)
        top, bot = y - 0.12 * s, floor
        span = max(0.2, top - bot)
        for k in range(int(10 + 8 * s)):
            dx, dz, ph = rng.uniform(-0.32, 0.32) * s, rng.uniform(-0.2, 0.2) * s, rng.uniform(0, span)
            yy = top - ((t * 4.5 + ph) % span)
            sc.box((x + dx, yy, z + dz), (0.012, 0.06, 0.012), '#8cc4ff', SMOOTH, round_=0.01)
    if bolt and (t * 6 + seed) % 1.0 < 0.55:
        pts = [(0.0, -0.1), (-0.1, -0.3), (0.06, -0.32), (-0.06, -0.56)]
        for a, b in zip(pts[:-1], pts[1:]):
            m = ((a[0] + b[0]) / 2 * s + x, (a[1] + b[1]) / 2 * s + y, z - 0.25 * s)
            L = math.hypot(b[0] - a[0], b[1] - a[1]) * s / 2
            ang = math.atan2(b[0] - a[0], -(b[1] - a[1]))
            sc.box(m, (0.03 * s, L, 0.02 * s), '#ffe14d', EMIT, round_=0.005, R=rotm(0, 0, ang))


def ball(sc, p, t=0.0, r=0.17, spin=0.0):
    sc.ell(p, (r, r, r), '#f7f7f4', PLASTIC)
    R = rotm(spin, spin * 0.6, 0)
    for d in ((0, 0, -1), (0.8, 0.5, -0.3), (-0.8, 0.5, -0.3), (0.6, -0.7, -0.4), (-0.6, -0.7, -0.4), (0, 1, 0.2),
              (0, -0.2, 1), (0.9, -0.1, 0.5)):
        v = R @ (np.array(d, float) / np.linalg.norm(d))
        sc.ell(tuple(np.array(p) + v * r * 0.93), (r * 0.3, r * 0.3, r * 0.3), '#1c1c22', PLASTIC)


def umbrella(sc, hand, col='#ff4d6d', s=1.0):
    x, y, z = hand
    sc.box((x, y + 0.45 * s, z), (0.015, 0.5 * s, 0.015), '#2a2a30', SMOOTH, round_=0.01)
    sc.ell((x, y + 0.95 * s, z), (0.62 * s, 0.3 * s, 0.62 * s), col, PLASTIC)
    sc.ell((x, y + 0.88 * s, z), (0.6 * s, 0.22 * s, 0.6 * s), '#ffffff', PLASTIC)


def rainbow(sc, c, R, k=1.0, depth=0.0):
    cols = ['#ff3b3b', '#ff8c1a', '#ffd23f', '#2ecc71', '#2f7fd6', '#7d3cff']
    n = 34
    for j, col in enumerate(cols):
        rr = R - j * 0.16
        for q in range(n):
            a = math.pi * q / (n - 1)
            if q / (n - 1) > k:
                break
            sc.ell((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), c[2] + depth), (0.12, 0.09, 0.05), col, EMIT)


def knee_brace(sc, pos, s, yaw=0.0):
    R = rotm(yaw, 0, 0)
    for sx in (-0.23, 0.23):
        q = np.array(pos) + R @ np.array([sx * s, 0.45 * s, 0])
        sc.box(tuple(q), (0.25 * s, 0.1 * s, 0.25 * s), '#1c1c22', SMOOTH, round_=0.02, R=R)
        sc.box(tuple(q + R @ np.array([0, 0, -0.25 * s])), (0.06 * s, 0.06 * s, 0.01), '#f4f2ec', SMOOTH, round_=0.01, R=R)


def sash(sc, pos, s, yaw=0.0):
    R = rotm(yaw, 0, 0)
    q = np.array(pos) + R @ np.array([0, 1.38 * s, -0.25 * s])
    sc.box(tuple(q), (0.07 * s, 0.55 * s, 0.01), '#e8322b', SMOOTH, round_=0.005, R=R @ rotm(0, 0, 0.7))


def tophat(sc, p, R=None, s=1.0):
    R = np.eye(3) if R is None else R
    sc.cyl(p, 0.2 * s, 0.2 * s, '#1c1c1e', SMOOTH, round_=0.02, R=R)
    sc.cyl(tuple(np.array(p) + R @ np.array([0, -0.19 * s, 0])), 0.3 * s, 0.02 * s, '#1c1c1e', SMOOTH, round_=0.01, R=R)
    sc.cyl(tuple(np.array(p) + R @ np.array([0, -0.13 * s, 0])), 0.205 * s, 0.04 * s, '#e8322b', SMOOTH, round_=0.01, R=R)


def boxes(sc, x, z, seed=0):
    rng = np.random.default_rng(seed)
    for k in range(5):
        bx, bz = x + (k % 3) * 0.5 - 0.5, z + (k // 3) * 0.45
        h = rng.uniform(0.3, 0.45)
        y = 0.0 if k < 3 else 0.0
        V(sc, (bx, h / 2, bz), (0.44, h, 0.4), '#c89a62', 'plain')
        V(sc, (bx, h + 0.005, bz), (0.08, 0.01, 0.4), '#e8d9b0', 'plain')
    V(sc, (x, 0.62, z), (0.42, 0.3, 0.38), '#c89a62', 'plain')
    label(sc, (x, 0.62, z - 0.2), 'FRAGILE', 0.07, (0.5, 0.15, 0.1))


def walkers(sc, t, seed, n=6, z=-1.3, xr=(-7, 7), avoid=None, cheer=False, wave=False):
    """townspeople walking along the front sidewalk of the home set, some with dogs."""
    rng = np.random.default_rng(seed)
    span = xr[1] - xr[0]
    for k in range(n):
        p = rperson(rng); dirn = 1 if k % 2 == 0 else -1
        sp = rng.uniform(0.6, 0.9)
        x = (k * span / n + dirn * sp * t) % span + xr[0]
        zz = z + (0.25 if dirn < 0 else -0.15)
        if avoid is not None and abs(x - avoid[0]) < avoid[1]:
            continue
        kw = dict(mood='smile', arm=0.1)
        if cheer:
            kw = dict(mood='smile', pose='cheer')
        elif wave and k % 2:
            kw = dict(mood='smile', pose='wave')
        noob(sc, (x, 0.12, zz), 0.78, dirn * math.pi / 2 * (0 if (cheer or wave) else 1), walk=t * 8 * sp + k,
             swing=0.0 if (cheer or wave) else 1.0, look=(0.3, 0), **kw, **p)
        if k % 3 == 0:
            vc.dog(sc, (x + dirn * 0.6, 0.12, zz - 0.2), 0.5, dirn * math.pi / 2, fur=['#c98a4b', '#f2f2f2', '#3b2a20'][k % 3],
                   t=t * 2)


def home(sc, t, seed=0, life=True, walk=0, cheer=False, avoid=None):
    """our two houses side by side: mine (left, cream) and Nia's (right, yellow), front lawns, sidewalk, mailboxes."""
    island(sc, '#2f7a2a')
    V(sc, (0, 0.06, -1.3), (2 * IX, 0.12, 0.84), '#cdc7bc', 'clean')                     # sidewalk
    V(sc, (0, 0.01, -3.0), (2 * IX, 0.02, 2.4), '#4e515a', 'clean')                     # road behind the camera
    vhouse(sc, -2.6, 3.2, 4)
    vhouse(sc, 2.6, 3.2, 1)
    for k, x in enumerate((-7.4, 7.4)):
        vhouse(sc, x, 3.4, 2 + 3 * k)
    for x in (-0.05,):                                                                  # hedge between the yards
        for z in (0.9, 1.5, 2.1):
            V(sc, (x, 0.25, z), (0.35, 0.5, 0.5), '#3f8f3a', 'fur')
    mailbox(sc, -1.3, -0.65)
    mailbox(sc, 1.3, -0.65)
    label(sc, (-1.3, 0.94, -0.88), 'UNC', 0.08, (1, 1, 1))
    for x, z in ((-5.0, 0.8), (5.0, 0.6), (-10.5, 2.5), (10.5, 2.4)):
        vtree(sc, x, z, 1.0, int(abs(x)))
    for k, x in enumerate(np.arange(-12.0, 12.5, 4.4)):
        vhouse(sc, x, 11.0, k + 2, s=0.85, porch=False)
    for x in (-3.9, 3.9):
        street_lamp(sc, x, -0.75)
    flowers(sc, -2.6, 1.0, seed=seed); flowers(sc, 2.6, 1.0, seed=seed + 1)
    if life:
        town_life(sc, t, seed, xr=(-9, 9), cars=False, kids=True, benches=False)
        rng = np.random.default_rng(seed + 9)
        noob(sc, (-6.0, 0.0, 0.6), 0.8, 0.5, mood='smile', arm=0.1, arm2=1.0 + 0.2 * math.sin(t * 3), hold=0.6,
             **rperson(rng))                                                            # neighbour watering plants
        vc.cat(sc, (6.2, 0.0, 0.2), 0.6, -0.4, fur='#555555', t=t)
    if walk:
        walkers(sc, t, seed + 3, n=walk, avoid=avoid, cheer=cheer)


def studio(sc, t, rows, hi=None):
    """TV weather studio: big blue board with a list of names and their clouds."""
    room(sc, '#22304f', '#3a3a44', w=3.6, d=3.0)
    sc.box((0.9, 2.1, 2.86), (1.5, 1.25, 0.04), '#1f6fd6', SMOOTH, round_=0.02)
    sc.box((0.9, 3.15, 2.82), (1.5, 0.2, 0.02), '#ffd23f', SMOOTH, round_=0.01)
    label(sc, (0.9, 3.15, 2.79), 'TOWN WEATHER', 0.22, (0.1, 0.12, 0.2))
    for k, (name, kind) in enumerate(rows):
        y = 2.65 - k * 0.55
        on = hi is None or hi == k
        label(sc, (0.5, y, 2.8), name, 0.2, (1, 1, 1) if on else (0.7, 0.78, 0.95))
        if kind == 'sun':
            sc.ell((1.8, y + 0.02, 2.78), (0.15, 0.15, 0.04), '#ffd23f', EMIT)
            for a in range(8):
                ang = a * math.pi / 4 + t
                sc.box((1.8 + 0.23 * math.cos(ang), y + 0.02 + 0.23 * math.sin(ang), 2.79), (0.045, 0.02, 0.01), '#ffd23f',
                       EMIT, round_=0.005, R=rotm(0, 0, ang))
        else:
            cloud(sc, (1.8, y + 0.06, 2.75), t, 0.5, 0.6 if kind == 'rain' else 0.2, rain=False, seed=k)
            if kind == 'rain':
                for j in range(4):
                    sc.box((1.66 + 0.09 * j, y - 0.12 - 0.04 * ((t * 3 + j * 0.3) % 1), 2.75), (0.01, 0.04, 0.01),
                           '#8cc4ff', SMOOTH, round_=0.005)
    V(sc, (-2.9, 0.8, 1.6), (0.25, 1.6, 0.25), '#2a2a30', 'metal')                     # studio light
    V(sc, (-2.9, 1.75, 1.6), (0.5, 0.4, 0.4), '#2a2a30', 'metal')
    V(sc, (-2.9, 1.75, 1.39), (0.4, 0.3, 0.02), '#fff6c8', glow=True)


def bus_stop(sc, t, seed=0):
    street(sc, t, seed, cars=True, kids=True)
    V(sc, (1.6, 1.3, -2.15), (0.07, 2.6, 0.07), '#2a2a30', 'metal')
    V(sc, (1.6, 2.5, -2.15), (0.6, 0.4, 0.04), '#2f7fd6', 'clean')
    label(sc, (1.6, 2.5, -2.18), 'BUS 4', 0.15, (1, 1, 1))
    bench(sc, 0.4, -2.25)


def party(sc, t, seed=0):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=False, kids=True, benches=False)
    V(sc, (0, 0.45, 0.2), (2.2, 0.08, 0.9), '#ffffff', 'clean')                         # table
    for sx in (-0.9, 0.9):
        V(sc, (sx, 0.22, 0.2), (0.08, 0.44, 0.08), '#8a5a33', 'plank')
    V(sc, (0.0, 0.68, 0.2), (0.7, 0.36, 0.7), '#ff8fd1', 'plain')                      # cake
    V(sc, (0.0, 0.93, 0.2), (0.5, 0.16, 0.5), '#f4f1ea', 'plain')
    for k in range(4):
        V(sc, (-0.18 + 0.12 * k, 1.1, 0.2), (0.03, 0.14, 0.03), '#ffd23f')
    sc.box((0, 3.1, 1.6), (2.0, 0.28, 0.03), '#2f7fd6', SMOOTH, round_=0.02)
    label(sc, (0, 3.1, 1.56), 'HAPPY BIRTHDAY MAYOR', 0.24, (1, 1, 1))
    for sx in (-2.1, 2.1):
        V(sc, (sx, 1.6, 1.6), (0.08, 3.2, 0.08), '#e8e0cc', 'metal')
    for k in range(6):
        balloon(sc, -2.4 + k * 0.96, 2.3 + 0.2 * (k % 2), 1.3, ['#ff4d6d', '#ffd23f', '#2f7fd6'][k % 3], t, k)


# ---------------------------------------------------------------- shots
TINT = {}


def night(k=1.0):
    return lambda t, dur: k


def build_shot(i, part, dur):
    off = shot_off(i, part)

    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        if i == 0 and part == 0:                     # far-away island -> a lonely guy with his cloud on a busy street
            street(sc, t, 0); crowd(sc, t, 1, n=24, xr=(-8, 8), pets=0.7, far=6, avoid=(0.2, 1.6, 0))
            gx = -0.6 + 0.5 * u
            a = noob(sc, (gx, 0.12, -1.9), 0.95, -math.pi / 2 + 0.5, mood='sad', walk=t * 6, swing=0.7, look=(0.3, -0.2), **GARY)
            cloud(sc, (a['top'][0], a['top'][1] + 0.35, a['top'][2]), t, 1.0, 0.5, seed=1)
            vc.dog(sc, (1.5, 0.12, -2.1), 0.7, -0.4, fur='#f2f2f2', belly='#ffffff', ear='#c98a4b', t=t)
            return (sc,) + zoom_in(t, dur, (0.2, 2.2, -6.6), (0.2, 1.7, -1.9))
        if i == 0 and part == 1:                     # close: drizzle on him while everyone else walks past dry
            street(sc, t, 2); crowd(sc, t, 3, n=16, xr=(-7, 7), pets=0.6, near=1.0)
            a = noob(sc, (0.0, 0.12, -1.9), 0.95, 0.1, mood='flat', arm=0.1, look=(0.0, 0.5), **GARY)
            cloud(sc, (a['top'][0], a['top'][1] + 0.3, a['top'][2]), t, 1.0, 0.5, seed=1)
            noob(sc, (-1.7, 0.12, -1.6), 0.85, -0.4, mood='smile', arm=0.1, pose='wave', **CAST_GIRL)
            return (sc,) + cam((0.3, 2.1, -6.6), (0.0, 1.8, -1.9), t, dur, 0.18, 0.006, 48)
        if i == 1 and part == 0:                     # weather studio
            studio(sc, t, [('GARY', 'rain'), ('BRENDA', 'sun'), ('THE MAYOR', 'mist'), ('DOG #4', 'sun')], hi=0)
            noob(sc, (-0.7, 0.0, 1.0), 1.0, 0.45, mood='smile', talk=0.0, look=(0.5, 0.1), pose='point', **ANCHOR)
            return (sc,) + cam((-0.2, 2.3, -5.8), (0.2, 2.0, 1.8), t, dur, 0.15, 0.005, 50)
        if i == 1 and part == 1:                     # Gary at the bus stop, drizzling
            bus_stop(sc, t, 5); crowd(sc, t, 6, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            a = noob(sc, (0.4, 0.33, -2.2), 0.95, 0.0, mood='flat', sit=True, arm=0.1, arm2=0.9, hold=0.7, look=(0, -0.1), **GARY)
            cloud(sc, (a['top'][0], a['top'][1] + 0.3, a['top'][2]), t, 1.0, 0.55, seed=2, floor=0.4)
            vc.bird(sc, (-0.6, 0.6, -2.3), 0.5, 0.6, t=t)
            return (sc,) + cam((0.3, 2.4, -7.0), (0.4, 2.0, -2.2), t, dur, 0.18, 0.005, 46)
        if i == 2 and part == 0:                     # the mayor's birthday party: his cloud rains on the cake
            party(sc, t, 7)
            flank(sc, t, 8, (-3.2, -2.2, 2.2, 3.2), z=0.9, laughing=False)
            a = noob(sc, (0.0, 0.12, 0.95), 1.0, 0.0, mood='smug', arm=0.1, pose='wave', **MAYOR)
            sash(sc, (0.0, 0.12, 0.95), 1.0)
            cloud(sc, (0.0, a['top'][1] + 0.35, 0.3), t, 1.0, 0.35, seed=3, floor=1.1)
            return (sc,) + swoop((-2.5, 2.4, -4.6), (0.6, 2.3, -4.2), (0.0, 1.6, 0.6), (0.0, 1.8, 0.6), t, dur, 50, 0.005)
        if i == 2 and part == 1:                     # mayor close-up, wet, insisting it's a mist
            party(sc, t, 7)
            a = noob(sc, (0.0, 0.12, 0.95), 1.0, 0.0, mood='smug', talk=0.0, arm=0.1, pose='shrug', **MAYOR)
            sash(sc, (0.0, 0.12, 0.95), 1.0)
            cloud(sc, (0.0, a['top'][1] + 0.3, 0.95), t, 1.0, 0.35, seed=3)
            label(sc, (0.7, 3.4, 0.95), "it's a mist.", 0.2, kind='bubble')
            flank(sc, t, 9, (-2.4, 2.4), z=1.6, laughing=False)
            return (sc,) + cam((0.0, 2.7, -4.0), (0.0, 2.3, 0.95), t, dur, 0.18, 0.005, 48)
        if i == 3 and part == 0:                     # zoom to our street: Nia moves in next door
            home(sc, t, 10, walk=8, avoid=(1.2, 1.5, 0))
            boxes(sc, 3.2, 0.4, 1)
            a = noob(sc, (1.6, 0.0, 0.2), 0.75, -0.3, mood='flat', arm=1.0, arm2=1.0, hold=0.9, look=(-0.3, 0), **NIA)
            V(sc, (1.6, 0.95, -0.15), (0.5, 0.35, 0.36), '#c89a62', 'plain')            # box in her arms
            cloud(sc, (a['top'][0], a['top'][1] + 0.3, a['top'][2]), t, 0.8, 0.85, bolt=True, seed=4, floor=0.0)
            noob(sc, (-2.1, 0.24, 1.5), 0.95, 0.4, mood='smile', arm=0.1, look=(0.6, 0), **UNC)
            return (sc,) + zoom_in(t, dur, (0.6, 2.1, -4.6), (0.6, 1.4, 0.4))
        if i == 3 and part == 1:                     # Nia close-up: thunder
            home(sc, t, 10)
            boxes(sc, 2.6, 0.8, 1)
            a = noob(sc, (1.4, 0.0, 0.2), 0.75, 0.0, mood='sad', arm=0.1, look=(0, 0.4), **NIA)
            cloud(sc, (a['top'][0], a['top'][1] + 0.28, a['top'][2]), t, 0.85, 0.9, bolt=True, seed=4, floor=0.0)
            vc.cat(sc, (2.2, 0.0, 0.0), 0.55, -0.5, fur='#ff9a3c', t=t, lid=0.2)
            return (sc,) + cam((1.2, 1.8, -3.7), (1.4, 1.5, 0.2), t, dur, 0.2, 0.006, 46)
        if i == 4 and part == 0:                     # sitting on her porch with a ball (high angle)
            home(sc, t, 11, walk=6, avoid=(1.9, 1.6, 0))
            a = noob(sc, (2.15, 0.24, 1.2), 0.75, 0.0, mood='sad', sit=True, arm=0.4, arm2=0.4, hold=0.5, look=(0, -0.3), **NIA)
            ball(sc, (2.15, 0.62, 0.8), t, 0.16, 0.3)
            cloud(sc, (a['top'][0], a['top'][1] + 0.28, a['top'][2]), t, 0.8, 0.85, bolt=True, seed=5, floor=0.25)
            return (sc,) + cam((0.6, 4.0, -4.0), (2.0, 1.0, 1.0), t, dur, 0.15, 0.005, 46)
        if i == 4 and part == 1:                     # nobody to kick it to: the ball rolls out, kids walk past
            home(sc, t, 11, walk=8, avoid=(1.6, 1.0, 0))
            a = noob(sc, (2.15, 0.24, 1.2), 0.75, 0.0, mood='sad', sit=True, arm=0.1, look=(-0.4, -0.2), **NIA)
            bx = 1.7 - 0.35 * u
            ball(sc, (bx, 0.16, 0.3 - 0.3 * u), t, 0.16, -t * 4)
            cloud(sc, (a['top'][0], a['top'][1] + 0.28, a['top'][2]), t, 0.8, 0.85, bolt=False, seed=5, floor=0.25)
            label(sc, (0.0, 2.5, -0.6), 'is that the new kid?', 0.16, kind='bubble')
            return (sc,) + cam((0.2, 1.7, -4.6), (1.2, 1.1, 0.4), t, dur, 0.15, 0.006, 50)
        if i == 5 and part == 0:                     # me on my porch with coffee, watching
            home(sc, t, 12)
            a = noob(sc, (-2.1, 0.24, 1.3), 0.95, 0.5, mood='flat', arm=0.1, arm2=1.0, hold=0.8, look=(0.8, 0), **UNC)
            h = a['hand1']
            sc.cyl((h[0], h[1] + 0.05, h[2] - 0.08), 0.07, 0.08, '#f4f2ec', PLASTIC, round_=0.01)   # mug
            vc.dog(sc, (-1.4, 0.24, 1.0), 0.6, 0.6, fur='#8a5a33', belly='#d9b27c', ear='#5a3a22', t=t, lid=0.5)
            return (sc,) + cam((-3.6, 2.2, -2.9), (-2.0, 1.9, 1.3), t, dur, 0.18, 0.005, 46)
        if i == 5 and part == 1:                     # "my last kick: 1971"
            home(sc, t, 12)
            noob(sc, (-2.1, 0.24, 1.3), 0.95, 0.2, mood='flat', look=(0, 0), pose='facepalm', **UNC)
            vc.dog(sc, (-1.4, 0.24, 1.0), 0.6, 0.6, fur='#8a5a33', belly='#d9b27c', ear='#5a3a22', t=t, lid=0.0)
            return (sc,) + cam((-1.5, 2.3, -2.7), (-2.1, 2.0, 1.3), t, dur, 0.2, 0.004, 46)
        if i == 6 and part == 0:                     # locked in: stretching on the lawn
            home(sc, t, 13)
            noob(sc, (-0.8, 0.0, 0.2), 0.95, 0.3, mood='angry', look=(0.4, 0), pose='lunge', **UNC_KICK)
            ball(sc, (0.2, 0.17, -0.1), t, 0.17)
            vc.dog(sc, (-1.8, 0.0, 0.5), 0.6, 0.6, fur='#8a5a33', belly='#d9b27c', ear='#5a3a22', t=t * 2)
            return (sc,) + swoop((-3.4, 1.7, -4.6), (0.8, 1.9, -4.8), (-0.8, 1.3, 0.2), (-0.6, 1.3, 0.2), t, dur, 50, 0.006)
        if i == 6 and part == 1:                     # knee brace, lucky socks (low angle on the legs)
            home(sc, t, 13)
            noob(sc, (-0.8, 0.0, 0.2), 0.95, 0.0, mood='smug', arm=0.1, look=(0, -0.3), pose='cheer', **UNC_KICK)
            knee_brace(sc, (-0.8, 0.0, 0.2), 0.95)
            ball(sc, (-0.1, 0.17, -0.1), t, 0.17)
            noob(sc, (1.9, 0.24, 1.2), 0.75, -0.3, mood='shock', sit=True, arm=0.1, look=(-0.6, 0), **NIA)
            cloud(sc, (1.9, 2.25, 1.2), t, 0.8, 0.8, bolt=True, seed=6, floor=0.25)
            return (sc,) + cam((-0.2, 0.8, -4.2), (-0.5, 1.4, 0.3), t, dur, 0.15, 0.006, 52)
        if i == 7 and part == 0:                     # the kick
            home(sc, t, 14)
            noob(sc, (0.0, 0.0, 0.3), 0.95, -math.pi / 2 + 0.4, mood='angry', look=(-0.5, 0), pose='lunge', **UNC_KICK)
            k = min(1, u * 1.6)
            bp = (-0.4 - 0.9 * k, 0.17 + 1.0 * math.sin(math.pi * k) * 0.8, 0.1 - 0.75 * k)
            ball(sc, bp, t, 0.17, -t * 12)
            return (sc,) + cam((2.2, 1.8, -4.6), (-0.6, 1.2, 0.0), t, dur, 0.12, 0.01, 50)
        if i == 7 and part == 1:                     # into my own mailbox
            home(sc, t, 14)
            ball(sc, (-1.3, 0.94, -0.9), t, 0.12)
            noob(sc, (-0.2, 0.0, 0.4), 0.95, -0.2, mood='shock', look=(-0.6, 0), pose='shrug', **UNC_KICK)
            vc.dog(sc, (-2.1, 0.0, -0.3), 0.6, 0.7, fur='#8a5a33', belly='#d9b27c', ear='#5a3a22', t=t * 2, mood='smile')
            return (sc,) + cam((-2.0, 1.7, -3.6), (-0.8, 1.3, -0.2), t, dur, 0.18, 0.008, 48)
        if i == 8:                                   # Nia laughs so hard her thunder stops
            home(sc, t, 15)
            a = noob(sc, (2.15, 0.24, 1.2), 0.75, -0.2, sit=True, **laugh(t, 1, 0.6), **{k_: v for k_, v in NIA.items()})
            s_ = 0.8 - 0.25 * u
            cloud(sc, (a['top'][0], a['top'][1] + 0.28, a['top'][2]), t, s_, 0.85 - 0.5 * u, bolt=u < 0.35, seed=7, floor=0.25)
            vc.cat(sc, (2.9, 0.24, 1.3), 0.5, -0.4, fur='#ff9a3c', t=t, talk=tk(t, 2))
            return (sc,) + cam((0.8, 1.9, -2.9), (2.0, 1.4, 1.2), t, dur, 0.2, 0.006, 46)
        if i == 9 and part == 0:                     # second kick knocks off the mayor's hat
            home(sc, t, 16)
            mx = -2.5 + 1.2 * u
            a = noob(sc, (mx, 0.12, -1.3), 0.95, -math.pi / 2, mood='shock' if u > 0.45 else 'smug', walk=t * 6, swing=0.6,
                     **MAYOR_BARE)
            sash(sc, (mx, 0.12, -1.3), 0.95, -math.pi / 2)
            cloud(sc, (a['top'][0], a['top'][1] + 0.35, a['top'][2]), t, 0.6, 0.25, seed=8)
            h = a['head']
            if u < 0.45:
                tophat(sc, (h[0], h[1] + 0.42, h[2]), s=0.95)
                k = u / 0.45
                ball(sc, (1.5 - (1.5 - h[0]) * k, 0.4 + (h[1] + 0.4) * k * 0.9, 0.0 - 1.3 * k), t, 0.17, -t * 12)
            else:
                k = (u - 0.45) / 0.55
                tophat(sc, (h[0] - 0.8 * k, h[1] + 0.42 + 1.0 * k, h[2] + 0.3 * k), R=rotm(0, 0, 2.5 * k), s=0.95)
                ball(sc, (h[0] - 0.6 - 0.9 * k, h[1] + 0.3 + 0.5 * k, h[2] - 0.2), t, 0.17, -t * 12)
            return (sc,) + cam((-0.4, 2.0, -6.4), (-1.4, 1.7, -1.3), t, dur, 0.12, 0.008, 50)
        if i == 9 and part == 1:                     # +1000 aura: Nia and me cheering
            home(sc, t, 16)
            noob(sc, (-0.7, 0.0, 0.2), 0.95, 0.2, mood='smile', look=(0.5, 0.2), pose='cheer', **UNC_KICK)
            a = noob(sc, (0.9, 0.0, 0.2), 0.75, -0.3, mood='smile', look=(-0.5, 0.2), pose='dance', **NIA)
            cloud(sc, (a['top'][0], a['top'][1] + 0.28, a['top'][2]), t, 0.5, 0.3, rain=True, seed=9, floor=0.0)
            sparkle(sc, (-0.7, 2.6, 0.2), t, 8, 0.4, 1.0)
            return (sc,) + cam((0.1, 1.8, -4.9), (0.1, 1.5, 0.2), t, dur, 0.15, 0.008, 50)
        if i == 10 and part == 0:                    # playing all week (dog joins, cloud shrinking)
            home(sc, t, 17)
            px = 0.6 * math.sin(t * 2.2)
            noob(sc, (-1.3, 0.0, 0.3), 0.95, 0.9, mood='smile', walk=t * 7, swing=0.5, look=(0.6, -0.2), **UNC_KICK)
            a = noob(sc, (1.3, 0.0, 0.3), 0.75, -0.9, mood='smile', walk=t * 8, swing=0.6, look=(-0.6, -0.2), **NIA)
            ball(sc, (px, 0.17 + abs(math.sin(t * 4.4)) * 0.3, 0.2), t, 0.17, t * 8)
            vc.dog(sc, (px + 0.5, 0.0, 0.7), 0.6, -math.pi / 2 * math.copysign(1, math.cos(t * 2.2)), fur='#8a5a33',
                   belly='#d9b27c', ear='#5a3a22', t=t * 2, mood='smile')
            cloud(sc, (a['top'][0], a['top'][1] + 0.25, a['top'][2]), t, 0.35, 0.1, rain=False, seed=10)
            return (sc,) + swoop((-2.6, 2.5, -5.6), (2.2, 2.3, -5.4), (0, 1.1, 0.3), (0, 1.1, 0.3), t, dur, 50, 0.006)
        if i == 10 and part == 1:                    # Friday: no cloud, big smile
            home(sc, t, 18)
            a = noob(sc, (2.0, 0.0, 0.2), 0.75, -0.2, mood='smile', look=(-0.2, 0.5), pose='cheer', **NIA)
            ball(sc, (1.5, 0.17, 0.0), t, 0.17)
            sparkle(sc, (2.0, 2.2, 0.2), t, 8, 0.45, 1.1)
            vc.dog(sc, (2.8, 0.0, 0.1), 0.6, -0.4, fur='#8a5a33', belly='#d9b27c', ear='#5a3a22', t=t * 2, mood='smile')
            return (sc,) + cam((2.1, 1.6, -3.5), (2.0, 1.5, 0.2), t, dur, 0.18, 0.006, 48)
        if i == 11 and part == 0:                    # she points up at me
            home(sc, t, 19)
            noob(sc, (1.0, 0.0, 0.2), 0.75, -0.7, mood='shock', look=(-0.4, 0.5), pose='point', **NIA)
            a = noob(sc, (-0.7, 0.0, 0.4), 0.95, 0.6, mood='smile', arm=0.1, look=(0.6, -0.2), **UNC)
            cloud(sc, (a['top'][0], a['top'][1] + 0.3, a['top'][2]), t, 0.6, 0.55, seed=11, rain=False)
            return (sc,) + cam((2.3, 1.8, -3.9), (0.1, 1.5, 0.3), t, dur, 0.15, 0.005, 48)
        if i == 11 and part == 1:                    # low angle: there is a little cloud over me
            home(sc, t, 19)
            a = noob(sc, (-0.7, 0.0, 0.4), 0.95, 0.0, mood='shock', arm=0.1, look=(0.0, 0.6), **UNC)
            cloud(sc, (a['top'][0], a['top'][1] + 0.3, a['top'][2]), t, 0.6, 0.55, seed=11)
            label(sc, (0.6, 1.9, 0.3), 'unc. look up.', 0.16, kind='bubble')
            return (sc,) + cam((-0.3, 0.6, -2.2), (-0.7, 2.2, 0.4), t, dur, 0.18, 0.005, 52)
        if i == 12 and part == 0:                    # I hadn't noticed
            home(sc, t, 20)
            a = noob(sc, (-0.7, 0.0, 0.4), 0.95, 0.0, mood='sad', arm=0.1, look=(0.0, 0.7), lid=0.2, **UNC)
            cloud(sc, (a['top'][0], a['top'][1] + 0.3, a['top'][2]), t, 0.6, 0.6, seed=12, floor=1.8)
            return (sc,) + cam((-0.6, 2.3, -2.9), (-0.7, 2.1, 0.4), t, dur, 0.2, 0.004, 46)
        if i == 12 and part == 1:                    # high angle: years of drizzle on the cap
            home(sc, t, 20)
            a = noob(sc, (-0.7, 0.0, 0.4), 0.95, 0.0, mood='flat', arm=0.1, look=(0.0, -0.3), **UNC)
            cloud(sc, (a['top'][0], a['top'][1] + 0.3, a['top'][2]), t, 0.6, 0.6, seed=12, floor=0.0)
            vc.dog(sc, (0.2, 0.0, 0.2), 0.6, -0.6, fur='#8a5a33', belly='#d9b27c', ear='#5a3a22', t=t, lid=0.3, look=(-0.6, 0.4))
            return (sc,) + cam((-0.3, 4.2, -2.4), (-0.6, 1.4, 0.4), t, dur, 0.15, 0.004, 46)
        if i == 13 and part == 0:                    # one last rain: she holds her umbrella over me on my porch
            home(sc, t, 21)
            a = noob(sc, (-2.45, 0.24, 1.25), 0.95, 0.1, mood='smile', sit=True, arm=0.1, look=(0.5, -0.1), **UNC)
            n = noob(sc, (-1.65, 0.24, 1.15), 0.75, -0.1, mood='smile', sit=True, arm=0.1, arm2=2.2, look=(-0.5, 0.2), **NIA)
            cloud(sc, (a['top'][0] + 0.2, a['top'][1] + 0.75, a['top'][2]), t, 0.75, 0.55, seed=13, floor=0.25)
            h = n['hand1']
            umbrella(sc, (h[0] - 0.35, h[1] + 0.35, h[2]), '#ff4d6d', 0.65)
            vc.dog(sc, (-0.9, 0.0, 0.6), 0.6, -0.4, fur='#8a5a33', belly='#d9b27c', ear='#5a3a22', t=t)
            return (sc,) + cam((-1.2, 1.9, -3.5), (-2.0, 1.6, 1.2), t, dur, 0.15, 0.004, 48)
        if i == 13 and part == 1:                    # then, a rainbow
            home(sc, t, 21)
            noob(sc, (-2.45, 0.24, 1.25), 0.95, 0.1, mood='smile', sit=True, arm=0.1, look=(0.3, 0.6), **UNC)
            noob(sc, (-1.65, 0.24, 1.15), 0.75, -0.1, mood='smile', sit=True, arm=0.1, arm2=2.3, look=(-0.2, 0.6), **NIA)
            rainbow(sc, (-2.0, 1.9, 2.2), 2.4, min(1, u * 2.2 + 0.1))
            vc.dog(sc, (-0.9, 0.0, 0.6), 0.6, -0.4, fur='#8a5a33', belly='#d9b27c', ear='#5a3a22', t=t * 2, mood='smile')
            return (sc,) + cam((-1.2, 2.0, -4.6), (-2.0, 2.4, 1.2), t, dur, 0.2, 0.004, 52)
        if i == 14 and part == 0:                    # next day's report
            studio(sc, t, [('NIA', 'sun'), ('UNC', 'sun'), ('THE MAYOR', 'mist'), ('GARY', 'rain')], hi=None)
            noob(sc, (-0.7, 0.0, 1.0), 1.0, 0.45, mood='smile', look=(0.5, 0.1), pose='point', **ANCHOR)
            return (sc,) + cam((0.0, 2.3, -5.4), (0.3, 2.1, 2.0), t, dur, 0.15, 0.005, 50)
        if i == 14 and part == 1:                    # sunny: the whole street out, waving
            home(sc, t, 22, walk=8, avoid=(0.0, 2.6, 0))
            noob(sc, (-0.8, 0.0, 0.3), 0.95, 0.3, mood='smile', look=(0.5, 0.2), pose='wave', **UNC)
            noob(sc, (0.8, 0.0, 0.3), 0.75, -0.3, mood='smile', look=(-0.4, 0.2), pose='dance', **NIA)
            ball(sc, (0.0, 0.17, 0.0), t, 0.17)
            label(sc, (3.2, 2.5, -1.2), 'W weather', 0.16, kind='bubble')
            return (sc,) + swoop((0.0, 3.4, -6.0), (0.0, 1.9, -4.0), (0, 1.4, 0.3), (0, 1.5, 0.3), t, dur, 50, 0.005)
        if i == 15 and part == 0:                    # Gary: still drizzling
            bus_stop(sc, t, 23); crowd(sc, t, 24, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            a = noob(sc, (0.4, 0.33, -2.2), 0.95, 0.0, mood='sad', sit=True, arm=0.1, look=(0, -0.3), **GARY)
            cloud(sc, (a['top'][0], a['top'][1] + 0.3, a['top'][2]), t, 1.0, 0.6, seed=2, floor=0.4)
            return (sc,) + cam((0.3, 2.5, -6.6), (0.4, 2.1, -2.2), t, dur, 0.18, 0.004, 46)
        if i == 15 and part == 1:                    # a ball rolls up to Gary's feet; Nia and Unc wave from across
            bus_stop(sc, t, 23); crowd(sc, t, 24, n=10, xr=(-7, 7), pets=0.5, near=1.0)
            a = noob(sc, (0.4, 0.33, -2.2), 0.95, 0.0, mood='shock' if u > 0.4 else 'sad', sit=True, arm=0.1,
                     look=(-0.3, -0.5), **GARY)
            cloud(sc, (a['top'][0], a['top'][1] + 0.3, a['top'][2]), t, 1.0 - 0.3 * u, 0.6 - 0.3 * u, seed=2, floor=0.4)
            k = min(1, u * 1.8)
            ball(sc, (-0.9 + 1.0 * k, 0.29, -2.2), t, 0.17, -t * 6 * (1 - k))
            noob(sc, (-1.5, 0.12, -1.4), 0.95, 0.5, mood='smile', look=(0.6, 0), pose='wave', **UNC)
            noob(sc, (-0.7, 0.12, -1.9), 0.75, 0.5, mood='smile', look=(0.6, 0), pose='point', **NIA)
            return (sc,) + cam((0.0, 2.2, -8.0), (0.0, 1.5, -2.0), t, dur, 0.12, 0.005, 50)
        raise ValueError((i, part))
    return b


CAST_GIRL = dict(skin='#c98a5c', shirt='#ff8fd1', pants='#7a2a3a', hat='long', hair='#3b2414')

STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (1, 1): [('AGAIN.', 0.68, 0.27, 0.3, 9, (0.62, 0.75, 1.0), 150, -0.1)],
    (3, 1): [('THUNDER', 0.5, 0.22, 0.05, 9, (1.0, 0.88, 0.25), 140, 0.08)],
    (6, 0): [('LOCKED IN', 0.5, 0.25, 0.15, 9, (0.3, 0.95, 0.5), 130, -0.06)],
    (9, 1): [('+1000 AURA', 0.5, 0.22, 0.05, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (10, 1): [('W', 0.24, 0.26, 0.2, 9, (0.3, 0.95, 0.5), 240, -0.12)],
    (13, 1): [('HEART', 0.78, 0.2, 0.4, 9, (1.0, 0.35, 0.5), 90, 0.1)],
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


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        tf = TINT.get((i, part))
        if tf:
            k = tf(t, dur)
            if k > 0:
                ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
                ctx.set_source_rgba(1 - (1 - NIGHT[0]) * k, 1 - (1 - NIGHT[1]) * k, 1 - (1 - NIGHT[2]) * k, 1.0)
                ctx.paint(); ctx.restore()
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


def music(total, swell_at, bpm=84):
    """WARMING version of the template's original hip-hop beat: slower, softer drums (soft kick on 1 and 3&, a quiet
    rim instead of the clap, sparse swung hats), warm electric-piano chords in C major up front, a gentle 808 and the
    plucky hook every other bar. Swells gently (x1.25) at the rainbow: claps come in and the hook plays every bar."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81                                               # C
    prog = [(5, [0, 4, 7, 11]), (4, [0, 3, 7, 10]), (2, [0, 3, 7, 10]), (0, [0, 4, 7, 11])]   # Fmaj7 Em7 Dm7 Cmaj7
    hook = [16, 19, 21, 19, 16, 14, 12, 14]
    def put(x, t, g=1.0):
        a = int(t * SR)
        if a < len(out):
            out[a:a + len(x)] += x[:len(out) - a] * g
    def sw(k):
        return k * s16 + (0.28 * s16 if k % 2 else 0.0)
    t0, b = 0.0, 0
    while t0 < total:
        late = t0 >= swell_at
        g = 1.0 if not late else 1.25
        rt, ch = prog[b % 4]
        f_root = root * 2 ** ((rt - 12) / 12)
        put(_kick(0.38), t0, 0.8 * g)
        put(_kick(0.3), t0 + 10 * s16, 0.8 * g)
        for k in (4, 12):
            put(_clap(0.16 if late else 0.07, seed=b + k), t0 + k * s16, g)
        for k in range(0, 16, 2):
            put(_hat(0.028 if k % 4 == 0 else 0.018, seed=k), t0 + sw(k), g)
        put(_bass808(f_root, beat * 1.8, 0.14), t0, g)
        put(_bass808(f_root * 1.5, beat * 0.9, 0.1, glide_from=f_root), t0 + 10 * s16, g)
        for n_ in ch:
            put(_keys(root * 2 ** ((rt + n_) / 12), bar * 0.98, 0.045), t0 + 0.02, g)
            put(_keys(root * 2 ** ((rt + n_) / 12), beat * 1.2, 0.02), t0 + 2 * beat + 0.02, g)
        if b % 2 == 1 or late:
            for k, n_ in enumerate(hook):
                put(pluck(root * 2 ** (n_ / 12), s16 * 2.2, 0.03), t0 + sw(2 * k), g)
        t0 += bar; b += 1
    out = out[:int(SR * total)]
    fade = np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0)) * np.minimum(1, np.arange(len(out)) / (SR * 0.05))
    out = out * fade
    return (out / max(1e-6, np.abs(out).max()) * 0.2).astype(np.float32)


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
        a = music(total, sum(D[:13]) + 0.3) * 0.9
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
