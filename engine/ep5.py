import math, sys, os
import numpy as np, cv2
import cairocffi as cairo
import yarn3d
from yarn3d import Scene, render_scene, rotm, W, H
from blocks import *
from r15 import avatar, town_life, WHITE, flowers, balloon, bench, car, bird, lamp
noob = avatar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from knit import load_wav, boing, write_wav, finish, SR, pluck
yarn3d.RENDERER = 'block'
yarn3d.BLOOM = True

OUT = 'ep5'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ["In this town, every time you make someone laugh, a coin falls from the sky.",
         "One good joke? Clink! Ten coins.",
         "That's why Chuckles the clown is the richest guy in town.",
         "He tells one joke and buys a brand new car.",
         "But Mister Wendell the baker is kind, and not funny at all.",
         "His jokes get crickets. His tip jar stays empty.",
         "One afternoon, I saw him counting his last three coins.",
         "Not enough to keep his little bakery open.",
         "So I texted the whole town a secret plan.",
         "Tomorrow, laugh at everything Wendell says.",
         "The next morning, he said, good morning.",
         "The whole town burst out laughing.",
         "Coins poured down like rain!",
         "He said, the bread is fresh. People fell over.",
         "By lunch, his bakery was full of gold.",
         "He cried happy tears and gave everyone free cookies.",
         "Now he thinks he's hilarious.",
         "He is not. But we're still laughing."]
N = len(LINES)
SPLIT = {0: 9, 1: 3, 2: 6, 3: 5, 4: 7, 5: 4, 6: 5, 8: 3, 10: 5, 13: 6, 15: 5, 17: 3}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 1.2) * FPS) / FPS


def word_times(i):
    s, e = VB[i]
    words = LINES[i].split()
    w = np.array([len(x) + 2 for x in words], float)
    cum = np.concatenate([[0], np.cumsum(w)]) / w.sum()
    dur = e - s
    return [(words[k], LEAD + dur * cum[k], LEAD + dur * cum[k + 1]) for k in range(len(words))]


WT = [word_times(i) for i in range(N)]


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


# ---------------------------------------------------------------- props
def face_off(head, s, yaw, d):
    return tuple(np.array(head) + rotm(yaw, 0, 0) @ np.array(d) * s)


def brows(sc, a, s, yaw=0.0, kind='worry'):
    for sx in (-1, 1):
        roll = (0.4 if kind == 'worry' else -0.4) * (-sx)
        sc.box(face_off(a['head'], s, yaw, (sx * 0.09, 0.11, -0.29)), (0.055 * s, 0.013 * s, 0.01 * s), '#2a1a12', SMOOTH,
               round_=0.006, R=rotm(yaw, 0, roll))


def tears(sc, a, s, t, yaw=0.0):
    for sx in (-1, 1):
        for k in range(2):
            ph = (t * 1.6 + k * 0.5) % 1
            sc.ell(face_off(a['head'], s, yaw, (sx * 0.1, 0.0 - ph * 0.2, -0.295)), (0.022 * s, 0.035 * s, 0.01 * s), '#6fd0ff', EMIT)


def wendell(sc, pos, s=0.95, yaw=0.0, cry=False, worry=False, t=0.0, **kw):
    kw = dict(WEN, **kw)
    a = noob(sc, pos, s, yaw, **kw)
    top = np.array(a['top'])
    sc.cyl(tuple(top + np.array([0, -0.05 * s, 0])), 0.25 * s, 0.13 * s, '#ffffff', SMOOTH, round_=0.05 * s)       # chef hat
    sc.sph(tuple(top + np.array([0, 0.16 * s, 0])), 0.27 * s, '#ffffff', SMOOTH)
    sc.box(face_off(a['head'], s, yaw, (0, -0.075, -0.292)), (0.12 * s, 0.028 * s, 0.015 * s), '#7a7a7a', SMOOTH,
           round_=0.02 * s, R=rotm(yaw, 0, 0))                                                                       # moustache
    sc.box(face_off(a['head'], s, yaw, (0, -0.62, -0.236)), (0.36 * s, 0.4 * s, 0.01 * s), '#ffffff', SMOOTH, round_=0.01,
           R=rotm(yaw, 0, 0))                                                                                         # apron
    if worry:
        brows(sc, a, s, yaw, 'worry')
    if cry:
        tears(sc, a, s, t, yaw)
    return a


def chuckles(sc, pos, s=0.95, yaw=0.0, **kw):
    kw = dict(CHU, **kw)
    a = noob(sc, pos, s, yaw, **kw)
    sc.sph(face_off(a['head'], s, yaw, (0, -0.02, -0.31)), 0.075 * s, '#ff2030', PLASTIC)       # red nose
    pts = [face_off(a['head'], s, yaw, (x, y, -0.25)) for x, y in ((-0.22, -0.42), (-0.12, -0.62), (0, -0.7), (0.12, -0.62), (0.22, -0.42))]
    sc.chain(pts, 0.025 * s, GOLD, mat=PLASTIC)                                                  # gold chain
    sc.sph(face_off(a['head'], s, yaw, (0, -0.74, -0.26)), 0.06 * s, GOLD, PLASTIC)
    return a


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


def loaf(sc, p, s=1.0, k=0):
    sc.ell(p, (0.17 * s, 0.085 * s, 0.1 * s), ['#c8843a', '#b06d2b', '#d89a4f'][k % 3], SMOOTH, R=rotm(0.2 * k, 0, 0))
    for j in (-1, 0, 1):
        sc.box((p[0] + j * 0.07 * s, p[1] + 0.07 * s, p[2]), (0.012 * s, 0.01 * s, 0.07 * s), '#f2d29a', SMOOTH, round_=0.005)


def cookie(sc, p, s=1.0):
    sc.cyl(p, 0.07 * s, 0.014 * s, '#c98a4b', SMOOTH, round_=0.01 * s, R=rotm(0, math.pi / 2, 0))
    for dx, dy in ((-0.03, 0.02), (0.025, 0.03), (0.0, -0.03)):
        sc.sph((p[0] + dx * s, p[1] + dy * s, p[2] - 0.016 * s), 0.012 * s, '#4a2a17', SMOOTH)


def letter(sc, p, s=1.0):
    sc.box(p, (0.16 * s, 0.21 * s, 0.006), '#fafafa', SMOOTH, round_=0.005, R=rotm(0, -0.3, 0))
    label(sc, (p[0], p[1] + 0.06 * s, p[2] - 0.02), 'RENT DUE', 0.07 * s, (0.85, 0.1, 0.1))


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
    yard_z = [2.75, 3.55, 4.35, 5.15]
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
        z = [-1.9, 1.9, yard_z[row]][lane]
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


# ---------------------------------------------------------------- locations
def street(sc, t, seed, cars=True, kids=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=kids)


def shopfront(sc, t, closing=False, gold=0.0):
    """Wendell's bakery: a pink storefront on the back sidewalk (front face at z=2.15)."""
    sc.box((0, 1.9, 2.8), (2.6, 1.9, 0.65), '#ffc2d1', SMOOTH, round_=0.02)
    sc.box((0, 3.85, 2.75), (2.75, 0.1, 0.72), '#ffffff', SMOOTH, round_=0.03)
    sc.box((0, 2.55, 1.9), (2.5, 0.05, 0.3), '#e8322b', 9, freq=10, round_=0.02, R=rotm(0, 0.35, 0))      # striped awning
    for x in (-1.55, 1.55):
        sc.box((x, 1.25, 2.13), (0.8, 0.62, 0.03), '#ffffff', SMOOTH, round_=0.02)
        sc.box((x, 1.25, 2.11), (0.7, 0.53, 0.02), '#bfe3f5', PLASTIC, round_=0.01)
        for k in range(4):
            loaf(sc, (x - 0.45 + 0.3 * k, 0.82, 2.05), 0.9, k)
        if closing and x > 0:
            sc.box((x, 1.45, 2.08), (0.45, 0.2, 0.01), '#fff7c2', SMOOTH, round_=0.01)
            label(sc, (x, 1.45, 2.06), 'CLOSING SOON?', 0.13, (0.75, 0.1, 0.1))
    sc.box((0, 0.98, 2.12), (0.45, 0.98, 0.03), '#ffffff', SMOOTH, round_=0.01)
    sc.box((0, 0.95, 2.1), (0.38, 0.92, 0.02), '#8a5a33', SMOOTH, round_=0.01)
    sc.box((0, 1.25, 2.08), (0.25, 0.35, 0.01), '#bfe3f5', PLASTIC, round_=0.01)
    sc.sph((0.28, 0.9, 2.06), 0.04, GOLD, PLASTIC)
    signboard(sc, (0, 3.35, 2.12), 1.9, 0.3, '#5a3220', "WENDELL'S BAKERY", (1, 0.93, 0.75), 0.32)
    for x in (-2.35, 2.35):                                                                     # flower pots
        sc.box((x, 0.2, 1.95), (0.18, 0.2, 0.18), '#c2703d', SMOOTH, round_=0.03)
        sc.sph((x, 0.55, 1.95), 0.25, '#2f8a35', SMOOTH)
        for k in range(4):
            sc.sph((x - 0.15 + 0.1 * k, 0.7 + 0.05 * (k % 2), 1.82), 0.05, ['#ff4d6d', '#ffd23f', '#ffffff', '#b06cff'][k], SMOOTH)
    if gold > 0:
        coin_pile(sc, -1.2, 1.75, 0.55 * gold, 0.3 * gold, 0.12, 4)
        coin_pile(sc, 1.3, 1.7, 0.6 * gold, 0.35 * gold, 0.12, 5)


def shop_ext(sc, t, seed=3, cars=False, closing=False, gold=0.0):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars)
    shopfront(sc, t, closing, gold)


def room(sc, wall, floor, w=3.4, d=3.0):
    sc.box((0, -0.05, 0), (w + 1, 0.05, d + 3), floor, SMOOTH, round_=0.0)
    sc.box((0, 2.2, d), (w, 2.2, 0.1), wall, SMOOTH, round_=0.0)
    sc.box((w, 2.2, 0), (0.1, 2.2, d), wall, SMOOTH, round_=0.0)
    sc.box((-w, 2.2, 0), (0.1, 2.2, d), wall, SMOOTH, round_=0.0)
    sc.box((0, 0.1, d - 0.1), (w, 0.1, 0.02), '#ffffff', SMOOTH, round_=0.0)


def bakery_in(sc, t, gold=0.0, jar_full=False, seed=0):
    room(sc, '#ffd9c2', '#e9d5b5')
    for k in range(9):                                                         # floor tiles
        sc.box((-3 + k * 0.75, 0.003, 0.5), (0.36, 0.003, 3.5), '#dcc29a' if k % 2 else '#e9d5b5', SMOOTH, round_=0.0)
    for y in (1.15, 1.7, 2.25):                                                # bread shelves
        sc.box((0, y, 2.75), (2.3, 0.04, 0.22), '#8a5a33', SMOOTH, round_=0.01)
        for k in range(8):
            loaf(sc, (-2.0 + k * 0.57, y + 0.12, 2.72), 1.0, k + int(y * 3))
    signboard(sc, (0, 3.05, 2.86), 1.8, 0.33, '#5a3220', "WENDELL'S BAKERY", (1, 0.93, 0.75), 0.34)
    sc.box((3.28, 1.8, 0.8), (0.03, 0.7, 0.9), '#bfe3f5', EMIT, round_=0.01)  # window on the right wall
    sc.box((3.27, 1.8, 0.8), (0.04, 0.75, 0.04), '#ffffff', SMOOTH, round_=0.01)
    for x in (-1.9, 1.9):                                                      # pendant lamps
        sc.cap((x, 4.4, 1.0), (x, 3.35, 1.0), 0.012, '#333333', mat=SMOOTH)
        sc.ell((x, 3.3, 1.0), (0.22, 0.12, 0.22), '#2e7d5b', SMOOTH)
        sc.sph((x, 3.2, 1.0), 0.07, '#fff3c4', EMIT)
    # counter
    sc.box((0, 0.5, 0.9), (2.1, 0.5, 0.35), '#8a5a33', SMOOTH, round_=0.02)
    sc.box((0, 1.02, 0.9), (2.2, 0.03, 0.42), '#f6f1e6', SMOOTH, round_=0.01)
    for k in range(5):
        sc.box((-1.6 + k * 0.8, 0.5, 0.53), (0.3, 0.3, 0.02), '#a56b3c', SMOOTH, round_=0.01)
    sc.box((1.45, 1.2, 0.95), (0.25, 0.16, 0.2), '#3a3a40', PLASTIC, round_=0.03)    # register
    sc.box((1.45, 1.38, 0.85), (0.18, 0.06, 0.02), '#7dff9a', EMIT, round_=0.01)
    # tip jar
    sc.cyl((-1.0, 1.2, 0.75), 0.13, 0.15, '#cfe8f5', PLASTIC, round_=0.04)
    sc.cyl((-1.0, 1.37, 0.75), 0.1, 0.02, '#8a5a33', SMOOTH, round_=0.01)
    label(sc, (-1.0, 1.18, 0.6), 'TIPS', 0.08, (0.2, 0.2, 0.25))
    if jar_full:
        for k in range(9):
            coin(sc, (-1.0 + 0.11 * math.cos(k * 2.3), 1.42 + 0.03 * (k % 3), 0.75 + 0.08 * math.sin(k * 2.3)), 0, k, 1.0, flat=True)
    # cake stand + sleepy cat on the counter
    sc.cyl((0.6, 1.12, 0.8), 0.18, 0.07, '#ff8fd1', SMOOTH, round_=0.04)
    sc.sph((0.6, 1.24, 0.8), 0.04, '#e8322b', SMOOTH)
    cat(sc, (-1.75, 1.05, 0.85), 0.45, col='#ff9a3c', mood='flat', lid=0.95, t=t)
    if gold > 0:
        coin_pile(sc, -2.2, 0.2, 0.9 * gold, 0.9 * gold, 0.0, 11, 14)
        coin_pile(sc, 2.3, 0.4, 0.8 * gold, 0.8 * gold, 0.0, 12, 14)
        coin_pile(sc, 0.0, 2.0, 1.5 * gold, 1.75 * gold, 0.0, 13, 16)


def bedroom(sc, t):
    room(sc, '#a9c8f0', '#c9a27a')
    sc.box((-2.0, 0.35, 1.9), (1.0, 0.35, 0.9), '#ffffff', SMOOTH, round_=0.05)          # bed
    sc.box((-2.0, 0.75, 1.9), (1.02, 0.08, 0.92), '#ff8c1a', SMOOTH, round_=0.06)
    sc.box((-2.0, 0.9, 2.6), (0.5, 0.12, 0.2), '#ffffff', SMOOTH, round_=0.08)
    sc.box((-1.2, 2.4, 2.89), (0.45, 0.6, 0.02), '#7d3cff', SMOOTH, round_=0.01)        # poster
    sc.sph((-1.2, 2.5, 2.86), 0.22, '#ffd23f', SMOOTH)
    sc.box((1.2, 2.3, 2.88), (0.7, 0.55, 0.03), '#ffffff', SMOOTH, round_=0.01)          # window
    sc.box((1.2, 2.3, 2.86), (0.62, 0.47, 0.02), '#9fd3ff', EMIT, round_=0.01)
    sc.box((1.5, 0.75, 2.3), (0.9, 0.04, 0.45), '#8a5a33', SMOOTH, round_=0.01)          # desk
    for dx in (-0.8, 0.8):
        sc.box((1.5 + dx, 0.37, 2.3), (0.04, 0.37, 0.4), '#6b4226', SMOOTH, round_=0.01)
    sc.cap((2.1, 0.79, 2.4), (2.1, 1.25, 2.4), 0.02, '#333333', mat=SMOOTH)            # desk lamp
    sc.ell((2.1, 1.3, 2.35), (0.14, 0.08, 0.14), '#fff3c4', EMIT)
    sc.box((2.8, 0.25, 1.0), (0.25, 0.25, 0.25), '#e8322b', SMOOTH, round_=0.04)         # toy box
    dog(sc, (-1.4, 0.83, 1.6), 0.55, col='#d9b27c', t=t, mood='smile')


def joke_stage(sc, t, seed=2):
    suburb(sc, t, seed)
    town_life(sc, t, seed, xr=(4.5, 14), cars=False)
    town_life(sc, t, seed + 1, xr=(-14, -4.5), cars=False, sky=False)
    stage(sc, 1.2)
    for x in (-1.5, 1.5):
        sc.box((x, 3.5, 2.92), (0.05, 0.4, 0.05), '#5a3220', SMOOTH, round_=0.01)
    signboard(sc, (0, 3.85, 2.85), 1.7, 0.3, '#fff4d6', 'JOKE STAGE', (0.85, 0.1, 0.35), 0.38)
    for k, x in enumerate((-2.2, -1.7, 1.7, 2.2)):
        balloon(sc, x, 2.7, 1.8, ['#ff4d6d', '#ffd23f', '#2f7fd6', '#2ecc71'][k], t, k)
    for k in range(14):
        sc.box((-2.4 + k * 0.37, 3.3 - 0.08 * math.sin(k / 13 * math.pi), 2.75), (0.1, 0.1, 0.01),
               ['#ff3b3b', '#ffd23f', '#3f7fe0', '#2ecc71', '#ff8fd1'][k % 5], SMOOTH, round_=0.01, R=rotm(0, 0, math.pi / 4))


def audience(sc, t, seed, laughing=True):
    rng = np.random.default_rng(seed)
    for k, (x, z) in enumerate(((-2.0, 0.4), (-2.6, -0.4), (2.0, 0.4), (2.6, -0.4), (-1.6, -1.2), (1.6, -1.2), (-3.2, 0.6), (3.2, 0.6))):
        p = rperson(rng)
        yaw = 0.7 if x < 0 else -0.7
        kw = laugh(t, k) if laughing else dict(mood='smile', arm=0.1)
        noob(sc, (x, 0.0, z), 0.8, -yaw, **kw, **p)


# ---------------------------------------------------------------- shots
def build_shot(i, part, dur):
    def b(t):
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        # 0 ---- hook: laugh -> coin falls
        if i == 0 and part == 0:
            street(sc, t, 0); crowd(sc, t, 1, n=28, xr=(-8, 8), pets=0.6, far=6, avoid=(0, 1.7, 0))
            noob(sc, (-0.75, 0.12, -1.9), 0.95, 0.3, mood='smile', talk=tk(t), arm=1.2 + 0.3 * math.sin(t * 8), look=(0.6, 0), **ME)
            a = noob(sc, (0.75, 0.12, -1.9), 0.95, -0.3, **laugh(t, 1), **rperson(np.random.default_rng(5)))
            coin_rain(sc, t, 8, (0.45, 1.05), (-2.1, -1.7), 3.5, seed=1, sp=2.0)
            return (sc,) + zoom_in(t, dur, (0.2, 2.1, -6.4), (0, 1.5, -1.9))
        if i == 0 and part == 1:
            street(sc, t, 0); crowd(sc, t, 2, n=16, xr=(-5, 5), pets=0.7, near=1.0)
            a = noob(sc, (0.1, 0.12, -1.9), 1.0, 0.0, **dict(laugh(t, 0), arm2=1.0, hold=0.15), **rperson(np.random.default_rng(5)))
            y = max(a['hand1'][1] + 0.12, 3.4 - 3.2 * t)
            coin(sc, (a['hand1'][0], y, a['hand1'][2] - 0.1), t * 2, 0, 1.6)
            noob(sc, (-1.2, 0.12, -1.6), 0.85, 0.4, mood='smile', look=(1, 0.5), arm=0.2, **ME)
            return (sc,) + cam((-0.45, 2.3, -6.6), (-0.55, 1.85, -1.9), t, dur, 0.2, 0.01, 48)
        # 1 ---- one good joke? clink! ten coins
        if i == 1 and part == 0:
            street(sc, t, 4); crowd(sc, t, 3, n=16, xr=(-5, 5), pets=0.6, near=1.0)
            rng = np.random.default_rng(31)
            noob(sc, (-0.65, 0.12, -1.9), 0.9, 0.35, mood='smug', talk=tk(t), arm=1.4 + 0.4 * math.sin(t * 9), look=(0.7, 0),
                 **rperson(rng))
            noob(sc, (0.75, 0.12, -1.9), 0.9, -0.35, mood='flat', look=(-0.7, 0), arm=0.1, **rperson(rng))
            label(sc, (-0.65, 2.75, -1.9), 'knock knock!', 0.2, kind='bubble')
            return (sc,) + cam((0.0, 2.2, -7.2), (0.0, 1.65, -1.9), t, dur, 0.2, 0.01, 48)
        if i == 1 and part == 1:
            street(sc, t, 4); crowd(sc, t, 4, n=16, xr=(-5, 5), pets=0.6, near=1.0, look_at=(0, 0.5))
            rng = np.random.default_rng(31)
            noob(sc, (-0.65, 0.12, -1.9), 0.9, 0.35, mood='smile', arm=2.4, arm2=2.4, look=(0, 0.6), **rperson(rng))
            noob(sc, (0.75, 0.12, -1.9), 0.9, -0.35, **laugh(t, 2), **rperson(rng))
            coin_rain(sc, t, 14, (-1.4, 1.4), (-2.3, -1.6), 3.6, seed=2, sp=2.6)
            coin_pile(sc, 0.05, -1.85, 0.25 + 0.15 * u, 0.12 + 0.08 * u, 0.12, 2, 6)
            return (sc,) + cam((0.1, 2.5, -7.0), (0.0, 1.6, -1.9), t, dur, 0.25, 0.02, 50)
        # 2 ---- Chuckles the clown is the richest
        if i == 2 and part == 0:
            joke_stage(sc, t); audience(sc, t, 5)
            chuckles(sc, (0, 0.6, 1.6), 0.95, 0.0, talk=tk(t), arm=2.0 + 0.4 * math.sin(t * 7), look=(0, 0))
            mic(sc, (0.45, 1.85, 1.4), 0.9)
            coin_rain(sc, t, 26, (-3.2, 3.2), (-1.2, 0.8), 4.0, seed=3, sp=2.2)
            return (sc,) + swoop((-1.8, 2.0, -5.2), (-0.6, 2.3, -4.6), (0, 1.7, 0.8), (0, 1.9, 1.2), t, dur, 52, 0.01)
        if i == 2 and part == 1:
            joke_stage(sc, t); audience(sc, t, 6)
            chuckles(sc, (0, 0.6, 1.6), 1.0, 0.0, mood='smug', arm=2.6, arm2=0.3, look=(0, 0.3), jump=abs(math.sin(t * 5)) * 0.08)
            coin_pile(sc, -1.0, 1.3, 0.55, 0.55, 0.6, 7, 12)
            coin_pile(sc, 1.05, 1.35, 0.5, 0.45, 0.6, 8, 10)
            coin_rain(sc, t, 18, (-1.6, 1.6), (0.9, 1.4), 4.2, seed=4, sp=2.0)
            return (sc,) + cam((0.0, 1.0, -2.8), (0.0, 2.3, 1.6), t, dur, 0.2, 0.01, 54)       # low angle: the winner
        # 3 ---- one joke, new car
        if i == 3 and part == 0:
            street(sc, t, 6); crowd(sc, t, 7, n=16, xr=(-5, 5), pets=0.6, near=1.0)
            chuckles(sc, (-0.6, 0.12, -1.9), 0.9, 0.35, talk=tk(t), arm=1.6 + 0.3 * math.sin(t * 9), look=(0.7, 0))
            noob(sc, (0.8, 0.12, -1.9), 0.9, -0.35, **laugh(t, 3), **GRAN)
            coin_rain(sc, t, 16, (-1.6, 1.6), (-2.3, -1.6), 3.6, seed=5, sp=2.6)
            return (sc,) + cam((0.4, 2.2, -7.3), (0.1, 1.65, -1.9), t, dur, 0.2, 0.012, 48)
        if i == 3 and part == 1:
            street(sc, t, 6, cars=False); crowd(sc, t, 8, n=18, xr=(-6, 6), pets=0.6, near=1.0, mood='shock', walking=False,
                                                 look_at=(0, 0))
            sc.push((0.9, 0.0, -0.9), rotm(0.25, 0, 0), 1.25); car(sc, 0, 0, GOLD, 1, t); sc.pop()
            sc.box((0.75, 1.32, -0.9), (0.05, 0.08, 0.6), '#e8322b', SMOOTH, round_=0.02)          # bow
            sc.sph((0.75, 1.45, -0.9), 0.15, '#e8322b', SMOOTH)
            chuckles(sc, (-1.0, 0.12, -1.95), 0.95, 0.2, mood='smile', arm=2.6, arm2=2.6, jump=abs(math.sin(t * 7)) * 0.3, look=(0.5, 0.3))
            label(sc, (-2.6, 2.6, 1.9), 'show-off...', 0.17, kind='bubble')
            return (sc,) + swoop((-1.8, 1.8, -8.0), (-0.9, 2.4, -7.4), (0.0, 1.2, -1.3), (-0.1, 1.4, -1.4), t, dur, 54, 0.01)
        # 4 ---- Mister Wendell the baker: kind, not funny
        if i == 4 and part == 0:
            shop_ext(sc, t, 3, cars=True); crowd(sc, t, 9, n=22, xr=(-7, 7), pets=0.6, far=2.0, avoid=(0, 1.6, 2.0))
            wendell(sc, (0, 0.12, 1.85), 0.95, 0.0, mood='smile', arm=0.3 + 0.3 * math.sin(t * 6), look=(0, 0))
            return (sc,) + zoom_in(t, dur, (0.3, 2.0, -3.2), (0, 1.7, 1.9))
        if i == 4 and part == 1:
            bakery_in(sc, t)
            a = wendell(sc, (0.2, 0.0, 1.5), 0.95, 0.0, mood='smile', hold=0.6, arm=0.2, look=(-0.4, -0.6))
            loaf(sc, (a['hand1'][0] - 0.1, a['hand1'][1], a['hand1'][2] - 0.25), 1.1, 1)
            kid = noob(sc, (-0.95, 0.0, 0.2), 0.6, 0.6, mood='smile', arm=2.3 + 0.3 * math.sin(t * 9), look=(0.5, 0.6), hat='cap',
                       hatcol='#2f7fd6', shirt='#ff8c1a', hair='#3b2414', jump=abs(math.sin(t * 6)) * 0.15)
            return (sc,) + cam((0.3, 2.1, -3.6), (-0.4, 1.6, 0.9), t, dur, 0.2, 0.008, 50)
        # 5 ---- jokes get crickets; tip jar empty
        if i == 5 and part == 0:
            bakery_in(sc, t)
            wendell(sc, (0.1, 0.0, 1.5), 0.95, 0.0, mood='smile', talk=tk(t), arm=1.3 + 0.2 * math.sin(t * 7), look=(-0.6, -0.3))
            rng = np.random.default_rng(12)
            noob(sc, (-0.95, 0.0, 0.0), 0.85, 2.6, mood='flat', lid=0.5, arm=0.1, look=(0, 0), **rperson(rng))
            label(sc, (0.1, 3.05, 1.4), 'why did the bread nap?', 0.17, kind='bubble')
            return (sc,) + cam((0.5, 2.1, -3.8), (-0.2, 1.75, 1.1), t, dur, 0.15, 0.006, 52)
        if i == 5 and part == 1:
            bakery_in(sc, t)
            wendell(sc, (0.5, 0.0, 1.6), 0.95, -0.2, mood='flat', lid=0.35, worry=True, arm=0.05, look=(-0.6, -0.8))
            return (sc,) + cam((-1.3, 2.3, -0.2), (-0.95, 1.2, 0.75), t, dur, 0.3, 0.004, 44)     # high angle on the empty jar
        # 6 ---- I saw him counting his last three coins
        if i == 6 and part == 0:
            shop_ext(sc, t, 3, closing=True); crowd(sc, t, 10, n=18, xr=(-7, 7), pets=0.6, far=2.0, avoid=(0, 2.0, 2.0),
                                                    near=1.0)
            noob(sc, (-1.1, 0.12, 1.3), 0.85, math.pi - 0.5, mood='flat', arm=0.1, **ME)      # me, from behind, peeking in
            dog(sc, (-1.9, 0.12, 1.3), 0.5, col='#d9b27c', t=t, look=(0.4, 0))
            return (sc,) + swoop((-2.6, 2.3, -2.6), (-2.0, 2.2, -2.1), (0.5, 1.6, 2.1), (1.0, 1.6, 2.1), t, dur, 50, 0.006)
        if i == 6 and part == 1:
            bakery_in(sc, t)
            wendell(sc, (0.0, 0.0, 1.45), 0.95, 0.0, mood='flat', lid=0.4, worry=True, hold=0.7, arm=0.15, look=(0, -0.9))
            for k in range(3):
                coin(sc, (-0.18 + 0.18 * k, 1.07, 0.75), 0, k, 1.2, flat=True)
            return (sc,) + cam((0.15, 3.2, -1.6), (0.0, 1.6, 1.1), t, dur, 0.3, 0.004, 48)
        # 7 ---- not enough to keep his bakery open
        if i == 7:
            bakery_in(sc, t)
            a = wendell(sc, (0.0, 0.0, 1.45), 1.0, 0.0, mood='flat', lid=0.45, worry=True, hold=0.75, arm=0.1, look=(0, -0.7))
            letter(sc, (0.0, a['hand1'][1] + 0.1, a['hand1'][2] - 0.2), 1.3)
            return (sc,) + cam((0.3, 2.0, -1.4), (0.0, 1.95, 1.4), t, dur, 0.3, 0.003, 46)
        # 8 ---- I texted the whole town a secret plan
        if i == 8 and part == 0:
            bedroom(sc, t)
            a = noob(sc, (0.3, 0.0, 1.0), 1.0, 0.0, mood='smug', hold=0.75, arm=0.15, look=(0, -0.8), **ME)
            phone(sc, (a['hand1'][0] + 0.15, a['hand1'][1] + 0.12, a['hand1'][2] - 0.1), 0.0, 1.3)
            return (sc,) + swoop((1.6, 2.2, -2.2), (0.9, 2.1, -1.6), (0.2, 1.8, 1.0), (0.3, 1.9, 1.0), t, dur, 50, 0.006)
        if i == 8 and part == 1:
            street(sc, t, 5); crowd(sc, t, 11, n=20, xr=(-6, 6), pets=0.6, near=1.0, walking=False, look_at=(0, -0.6))
            rng = np.random.default_rng(80)
            for k, x in enumerate((-1.5, 0.0, 1.5)):
                p = rperson(rng) if k != 1 else GRAN
                a = noob(sc, (x, 0.12, -1.9 + 0.25 * (k == 1)), 0.9, -x * 0.15, mood='shock', hold=0.7, arm=0.15, look=(0, -0.7), **p)
                phone(sc, (a['hand1'][0] + 0.12, a['hand1'][1] + 0.12, a['hand1'][2] - 0.12), 0.0, 1.2)
            label(sc, (0.0, 2.85, -1.65), 'SECRET PLAN', 0.2, kind='bubble')
            return (sc,) + cam((0.0, 2.3, -8.4), (0.0, 1.75, -1.9), t, dur, 0.2, 0.012, 50)
        # 9 ---- laugh at everything Wendell says
        if i == 9:
            joke_stage(sc, t); audience(sc, t, 14, laughing=False)
            a = chuckles(sc, (-0.4, 0.6, 1.6), 0.95, 0.15, mood='smile', hold=0.7, arm=0.15, arm2=2.6, look=(0, -0.6))
            phone(sc, (a['hand1'][0] + 0.12, a['hand1'][1] + 0.12, a['hand1'][2] - 0.12), 0.15, 1.2)
            label(sc, (-0.4, 3.35, 1.6), 'DEAL! lol', 0.2, kind='bubble')
            dog(sc, (0.9, 0.6, 1.5), 0.6, t=t, talk=tk(t), look=(-0.5, 0.3))
            label(sc, (0.95, 1.65, 1.5), 'me too!', 0.15, kind='bubble')
            return (sc,) + cam((0.2, 2.6, -3.3), (-0.1, 2.3, 1.6), t, dur, 0.2, 0.01, 50)
        # 10 ---- next morning: "good morning"
        if i == 10 and part == 0:
            shop_ext(sc, t, 3, cars=True); crowd(sc, t, 15, n=24, xr=(-7, 7), pets=0.6, far=2.0, avoid=(0, 1.6, 2.0))
            flank(sc, t, 16, (-2.4, -1.6, 1.6, 2.4), laughing=False)
            wendell(sc, (0, 0.12, 1.85), 0.95, 0.0, mood='smile', arm=0.3, look=(0, 0))
            return (sc,) + zoom_in(t, dur, (0.3, 2.0, -3.4), (0, 1.7, 1.9))
        if i == 10 and part == 1:
            shop_ext(sc, t, 3); flank(sc, t, 16, (-2.4, -1.6, 1.6, 2.4), laughing=False)
            wendell(sc, (0, 0.12, 1.85), 1.0, 0.0, mood='smile', talk=tk(t), arm=2.3 + 0.4 * math.sin(t * 10), look=(0, 0))
            label(sc, (0.55, 2.85, 1.6), 'good morning!', 0.2, kind='bubble')
            return (sc,) + cam((0.2, 2.35, -2.1), (0, 2.15, 1.85), t, dur, 0.25, 0.004, 48)
        # 11 ---- the whole town burst out laughing
        if i == 11:
            shop_ext(sc, t, 3); crowd(sc, t, 17, n=26, xr=(-7, 7), pets=0.7, far=2.0, avoid=(0, 2.6, 2.0), walking=False,
                                      laughing=True)
            flank(sc, t, 18, (-3.2, -2.3, -1.4, 1.4, 2.3, 3.2), laughing=True)
            wendell(sc, (0, 0.12, 1.85), 0.95, 0.0, mood='shock', arm=0.4, look=(0.5, 0))
            return (sc,) + swoop((-0.8, 2.6, -4.2), (0.4, 2.2, -3.6), (0, 1.6, 1.9), (0, 1.5, 1.9), t, dur, 54, 0.02)
        # 12 ---- coins poured down like rain
        if i == 12:
            shop_ext(sc, t, 3, gold=0.5 * u); flank(sc, t, 18, (-3.2, -2.3, -1.4, 1.4, 2.3, 3.2), laughing=True)
            wendell(sc, (0, 0.12, 1.85), 1.0, 0.0, mood='shock', arm=2.5, arm2=2.5, look=(0, 0.9))
            coin_rain(sc, t, 70, (-3.6, 3.6), (0.6, 2.1), 4.5, seed=9, sp=3.0)
            return (sc,) + cam((0.0, 1.1, -1.8), (0.0, 2.3, 1.9), t, dur, 0.15, 0.03, 54)
        # 13 ---- "the bread is fresh." people fell over
        if i == 13 and part == 0:
            shop_ext(sc, t, 3, gold=0.6); flank(sc, t, 18, (-2.3, -1.4, 1.4, 2.3), laughing=False)
            a = wendell(sc, (0, 0.12, 1.85), 1.0, 0.0, mood='smile', talk=tk(t), hold=0.7, arm=0.2, look=(0, 0))
            loaf(sc, (a['hand1'][0] - 0.15, a['hand1'][1] + 0.05, a['hand1'][2] - 0.3), 1.4, 0)
            label(sc, (0.5, 2.85, 1.6), 'the bread is fresh.', 0.18, kind='bubble')
            return (sc,) + cam((0.4, 2.3, -2.3), (0, 2.0, 1.85), t, dur, 0.25, 0.004, 48)
        if i == 13 and part == 1:
            shop_ext(sc, t, 3, gold=0.7); flank(sc, t, 19, (-3.0, -2.0, -1.0, 1.0, 2.0, 3.0), z=0.6, fall=True)
            coin_rain(sc, t, 40, (-3.2, 3.2), (0.0, 1.6), 4.5, seed=10, sp=3.0)
            wendell(sc, (0, 0.12, 1.85), 0.9, 0.0, mood='smile', arm=0.2, look=(0, -0.6))
            return (sc,) + swoop((2.6, 3.4, -3.2), (1.4, 3.0, -2.8), (0, 0.6, 0.9), (0, 0.7, 0.9), t, dur, 54, 0.01)
        # 14 ---- bakery full of gold
        if i == 14:
            bakery_in(sc, t, gold=1.0, jar_full=True)
            wendell(sc, (0.0, 1.7, 1.9), 0.95, 0.0, mood='shock', arm=2.4, arm2=2.4, look=(0, 0.3), jump=abs(math.sin(t * 6)) * 0.1)
            coin_rain(sc, t, 30, (-2.5, 2.5), (-0.5, 2.0), 4.2, seed=11, sp=2.2)
            return (sc,) + swoop((-1.5, 2.0, -3.8), (0.5, 2.9, -3.5), (0, 1.8, 1.4), (0, 2.6, 1.6), t, dur, 58, 0.008)
        # 15 ---- happy tears, free cookies
        if i == 15 and part == 0:
            bakery_in(sc, t, gold=1.0, jar_full=True)
            wendell(sc, (0.0, 0.0, 1.45), 1.0, 0.0, mood='smile', lid=0.3, cry=True, t=t, arm=0.3 + 0.2 * math.sin(t * 5), look=(0, 0))
            return (sc,) + cam((0.15, 2.05, -0.5), (0.0, 2.1, 1.45), t, dur, 0.25, 0.003, 44)
        if i == 15 and part == 1:
            shop_ext(sc, t, 3, gold=0.8); flank(sc, t, 21, (-3.0, -2.2, 2.2, 3.0), laughing=False)
            a = wendell(sc, (-0.1, 0.12, 1.85), 0.95, 0.0, mood='smile', hold=0.75, arm=0.3, look=(0.3, -0.3))
            sc.box((a['hand1'][0] - 0.1, a['hand1'][1] + 0.02, a['hand1'][2] - 0.25), (0.35, 0.015, 0.2), '#d0d0d0', PLASTIC, round_=0.01)
            for k in range(5):
                cookie(sc, (a['hand1'][0] - 0.35 + 0.13 * k, a['hand1'][1] + 0.08, a['hand1'][2] - 0.3), 0.9)
            rng = np.random.default_rng(90)
            for k, x in enumerate((-1.05, 1.0)):
                p = ME if k else rperson(rng)
                b_ = noob(sc, (x, 0.12, 0.9), 0.7, 0.4 * (1 if x < 0 else -1), mood='smile', arm=2.4, arm2=0.5,
                          jump=abs(math.sin(t * 7 + k)) * 0.3, look=(-x * 0.4, 0.4), **p)
                cookie(sc, (b_['hand-1'][0], b_['hand-1'][1] + 0.05, b_['hand-1'][2] - 0.1), 1.2)
            return (sc,) + cam((0.2, 2.2, -3.8), (0, 1.7, 1.4), t, dur, 0.2, 0.01, 50)
        # 16 ---- now he thinks he's hilarious
        if i == 16:
            joke_stage(sc, t); audience(sc, t, 22)
            wendell(sc, (0, 0.6, 1.6), 0.95, 0.0, mood='smug', lid=0.3, talk=tk(t), arm=2.2 + 0.3 * math.sin(t * 8), look=(0, 0))
            mic(sc, (0.45, 1.85, 1.4), 0.9)
            return (sc,) + swoop((1.4, 1.5, -2.4), (0.5, 1.4, -1.8), (0, 2.3, 1.6), (0, 2.5, 1.6), t, dur, 50, 0.006)
        # 17 ---- he is not. but we're still laughing
        if i == 17 and part == 0:
            joke_stage(sc, t); audience(sc, t, 23, laughing=False)
            noob(sc, (0.0, 0.0, -1.2), 1.0, 0.0, mood='flat', lid=0.4, arm=0.08, look=(0, 0), **ME)
            return (sc,) + cam((0.0, 2.25, -4.6), (0.0, 2.15, -1.2), t, dur, 0.3, 0.003, 44)
        if i == 17 and part == 1:
            joke_stage(sc, t); audience(sc, t, 24)
            wendell(sc, (0, 0.6, 1.6), 0.95, 0.0, mood='smile', talk=tk(t), arm=2.2 + 0.3 * math.sin(t * 8), look=(0, 0))
            mic(sc, (0.45, 1.85, 1.4), 0.9)
            noob(sc, (0.0, 0.0, -0.9), 0.9, 0.0, **laugh(t, 5), **ME)
            chuckles(sc, (-1.0, 0.0, -0.6), 0.85, 0.3, **laugh(t, 6))
            coin_rain(sc, t, 50, (-3.2, 3.2), (-1.6, 1.4), 4.5, seed=12, sp=2.4)
            confetti(sc, t, 30, (-3, 3), (-1.5, 1.5))
            return (sc,) + swoop((0.0, 2.0, -4.6), (0.3, 2.6, -5.8), (0, 1.6, 0.0), (0, 1.7, 0.4), t, dur, 54, 0.015)
        raise ValueError((i, part))
    return b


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


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]   x/y as fractions of the frame
    (1, 1): [('+10', 0.72, 0.3, 0.05, 9, (1.0, 0.82, 0.1), 190, -0.15)],
    (3, 1): [('$$$', 0.72, 0.42, 0.1, 9, (0.2, 0.85, 0.35), 180, 0.12)],
    (5, 0): [('chirp... chirp...', 0.5, 0.57, 0.15, 9, (0.75, 0.75, 0.78), 86, -0.06)],
    (6, 1): [('3 coins left', 0.5, 0.52, 0.1, 9, (1.0, 0.4, 0.35), 90, 0.05)],
    (12, 0): [('+$$$$$', 0.5, 0.24, 0.0, 9, (1.0, 0.82, 0.1), 170, -0.1)],
    (15, 0): [('HEART', 0.27, 0.3, 0.1, 9, (1.0, 0.3, 0.45), 150, -0.2), ('HEART', 0.75, 0.25, 0.3, 9, (1.0, 0.45, 0.6), 120, 0.2)],
    (17, 1): [('HA HA HA!', 0.5, 0.22, 0.1, 9, (1.0, 0.85, 0.15), 150, -0.08)],
}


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


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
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


def music(total, swell_at, bpm=92):
    """soft original backing track: warm pads + gentle arpeggio, swells at the payoff."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    bar = 4 * 60 / bpm
    prog = [[0, 4, 7], [-5, -1, 2], [-3, 0, 4], [-7, -3, 0]]       # C  G  Am  F
    base = 261.63
    t, b = 0.0, 0
    while t < total:
        ch = prog[b % 4]
        g = 1.0 if t < swell_at else 1.7
        for n_ in ch:
            s = pad_note(base * 2 ** (n_ / 12) / 2, bar + 0.4, 0.035 * g)
            a = int(t * SR); out[a:a + len(s)] += s[:len(out) - a]
        bs = pad_note(base * 2 ** (ch[0] / 12) / 4, bar, 0.06 * g)
        a = int(t * SR); out[a:a + len(bs)] += bs[:len(out) - a]
        arp = ch + [ch[1] + 12, ch[2], ch[1] + 12, ch[0] + 12, ch[1]]
        for k in range(8):
            s = pluck(base * 2 ** (arp[k % len(arp)] / 12), bar / 4, 0.045 * g)
            a = int((t + k * bar / 8) * SR); out[a:a + len(s)] += s[:len(out) - a]
        if t >= swell_at:            # sparkle bells on the payoff
            for k in (0, 3, 6):
                s = pluck(base * 4 * 2 ** (arp[k % len(arp)] / 12), bar / 2, 0.03)
                a = int((t + k * bar / 8) * SR); out[a:a + len(s)] += s[:len(out) - a]
        t += bar; b += 1
    out = out[:int(SR * total)]
    fade = np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0))
    return out * fade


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
        a = music(total, sum(D[:14])) * 0.9
        st = 0.0
        for i in range(N):
            v = load_wav(f'{OUT}/vo2/p{i}.wav'); s0 = int(VB[i][0] * SR)
            v = v[s0:]
            p = int((st + LEAD) * SR); a[p:p + len(v)] += v[:len(a) - p] * 1.15
            st += D[i]
        cut = 0.0
        for (i, part, off, dur) in SH:
            if cut > 0:
                w = whoosh(); s = int(max(0, cut - 0.1) * SR); a[s:s + len(w)] += w[:len(a) - s]
            cut += dur
        a /= max(1, np.abs(a).max() / 0.95)
        write_wav(f'{OUT}/audio.wav', a)
        finish(files, f'{OUT}/audio.wav', f'{OUT}/final.mp4')
