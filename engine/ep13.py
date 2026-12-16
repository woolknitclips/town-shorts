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

OUT = 'ep13'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time someone says no, a marching band shows up behind them.',
         'Kids say no to broccoli. Tubas in the kitchen.',
         'Rush hour is just drummers.',
         "The mayor hasn't said no since 2019. Just, let's circle back.", "Then the parade band quit. Parade's Saturday.", 'Theo locked in. One side quest: make the mayor say no.',
         "Can my goat be deputy mayor? Let's circle back.", 'Can we rename the river Kevin? Circle back.',
         'Can the parade go through your living room? Circle back.',
         'Then Theo asked, Mayor, do you hate this town?',
         'He panicked. No.',
         'Two hundred trombones. A drumline. A triangle guy.',
         'Biggest parade in town history. The mayor was washed.',
         'Small problem. Circle back legally means yes.',
         'So the goat is deputy mayor now.',
         'He says no to everything. Chat, four bands.']
N = len(LINES)
SPLIT = {0: 8, 1: 5, 3: 7, 4: 5, 5: 3, 6: 6, 7: 6, 8: 8, 9: 3, 11: 5, 12: 5, 13: 2, 15: 5}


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
# Episode 009 "Circle back" [funny]: every time someone says no, a marching band shows up behind them.
VS = vc.VOX_SCALE
NIGHT = (0.42, 0.48, 0.82)
TINT = {}
THEO = dict(skin='#a8693f', shirt='#ffd23f', pants='#1f4fa8', hat='cap', hatcol='#e8322b', hair='#111111')
MAYOR = dict(skin='#f0c8a8', shirt='#ffffff', jacket='#2b2f4a', pants='#2b2f4a', hat='hair', hair='#9a9a9a', glasses=True)
KID = dict(skin='#f2c9a8', shirt='#7d3cff', pants='#2b3f5c', hat='hair', hair='#c94d1a')
CLERK = dict(skin='#6e4429', shirt='#9fc5e8', pants='#3a3a3a', hat='bun', hair='#111111', glasses=True)
BAND_COLS = ['#c8102e', '#1f4fa8', '#2e7d32', '#7d3cff']
SHT = 0.03                                   # plaza paving height


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def face_yaw(dx, dz):
    """yaw that makes a person (facing -z at yaw 0) face along (dx, dz)."""
    return math.atan2(-dx, -dz)


def fvec(yaw):
    return np.array([-math.sin(yaw), 0.0, -math.cos(yaw)]), np.array([math.cos(yaw), 0.0, -math.sin(yaw)])


# ---------------------------------------------------------------- band members + instruments
def instrument(sc, a, s, yaw, t, inst, k=0):
    f, r = fvec(yaw)
    up = np.array([0, 1.0, 0])
    head = np.array(a['head'], float)
    if inst == 'trombone':
        m = head + f * 0.26 * s - up * 0.07 * s
        e = m + f * 0.9 * s
        sc.cap(tuple(m), tuple(e), 0.028 * s, GOLD, mat=PLASTIC)
        sl = 0.12 * s * (1 + math.sin(t * 7 + k))                      # the slide moves
        lo = m - up * 0.13 * s + f * 0.2 * s
        sc.cap(tuple(lo), tuple(lo + f * (0.55 * s + sl)), 0.024 * s, GOLD, mat=PLASTIC)
        sc.cap(tuple(lo + f * (0.55 * s + sl)), tuple(lo + f * (0.55 * s + sl) + up * 0.13 * s), 0.024 * s, GOLD, mat=PLASTIC)
        sc.cyl(tuple(e + f * 0.05 * s), 0.13 * s, 0.07 * s, GOLD2, PLASTIC, round_=0.02 * s, R=rotm(yaw, math.pi / 2, 0))
    elif inst == 'tuba':
        b = head - up * 0.72 * s + r * 0.12 * s + f * 0.22 * s
        sc.ell(tuple(b), (0.24 * s, 0.34 * s, 0.2 * s), GOLD, PLASTIC)
        sc.cap(tuple(b + up * 0.2 * s), tuple(b + up * 0.62 * s + r * 0.25 * s), 0.07 * s, GOLD, 0.16 * s, mat=PLASTIC)
        sc.cyl(tuple(b + up * 0.68 * s + r * 0.28 * s), 0.28 * s, 0.05 * s, GOLD2, PLASTIC, round_=0.02 * s,
               R=rotm(yaw, 0, -0.5))
    elif inst == 'drum':
        c = head - up * 1.05 * s + f * 0.36 * s
        sc.cyl(tuple(c), 0.28 * s, 0.14 * s, '#f4f4f0', SMOOTH, round_=0.02 * s)
        sc.cyl(tuple(c - up * 0.02 * s), 0.29 * s, 0.1 * s, '#c8102e' if k % 2 else '#1f4fa8', SMOOTH, round_=0.02 * s)
        for side in (-1, 1):
            hb = 0.08 * s * abs(math.sin(t * 12 + k + side))
            p0 = c + up * (0.16 * s + hb) + r * side * 0.12 * s
            sc.cap(tuple(p0 - f * 0.25 * s + up * 0.08 * s), tuple(p0), 0.015 * s, '#e8d2a0', mat=SMOOTH)
    elif inst == 'triangle':
        c = head - up * 0.5 * s + f * 0.45 * s + r * 0.15 * s
        pts = [c + up * 0.18 * s, c - up * 0.1 * s - r * 0.16 * s, c - up * 0.1 * s + r * 0.16 * s]
        for j in range(3):
            sc.cap(tuple(pts[j]), tuple(pts[(j + 1) % 3]), 0.012 * s, '#c8c8d0', mat=PLASTIC)
        sc.cap(tuple(c + r * 0.3 * s), tuple(c + r * 0.05 * s + up * 0.04 * s * math.sin(t * 9)), 0.01 * s, '#9a9aa2', mat=PLASTIC)


INST_ARMS = {'trombone': dict(hold=0.95, arm=0.12, arm2=0.12), 'tuba': dict(hold=0.55, arm=0.25, arm2=0.15),
             'drum': dict(hold=0.6, arm=0.2, arm2=0.2), 'triangle': dict(hold=0.7, arm=0.15, arm2=0.15)}


def bandie(sc, pos, s, yaw, t, inst='trombone', col='#c8102e', k=0, march=True, jump=0.0, mood='flat'):
    kw = dict(skin=SKINS15[k % len(SKINS15)], shirt='#ffffff', jacket=col, stripes='#f5c518', pants='#1d1d24',
              hat='tophat', hatcol='#f5c518', hair='#3b2414')
    arms = dict(INST_ARMS[inst])
    if inst == 'drum':
        arms['arm'] += 0.15 * abs(math.sin(t * 12 + k)); arms['arm2'] += 0.15 * abs(math.sin(t * 12 + k + 1))
    a = noob(sc, pos, s, yaw, mood=mood, walk=(t * 8 + k) if march else 0.0, swing=0.35 if march else 0.0,
             jump=jump, look=(0, 0), **arms, **kw)
    instrument(sc, a, s, yaw, t, inst, k)
    return a


def band(sc, t, x0, z0, cols=3, rows=2, dx=1.5, dz=1.15, yaw=0.0, col='#c8102e', seed=0, march=True, move=0.0,
         jumpy=0.0, s=0.82, insts=('trombone', 'drum', 'tuba', 'trombone'), skip=None):
    """a little marching band block. move = metres/s along the facing direction."""
    f, r = fvec(yaw)
    for j in range(rows):
        for i in range(cols):
            k = seed + j * cols + i
            if skip and (i, j) in skip:
                continue
            off = r * (i - (cols - 1) / 2) * dx - f * j * dz + f * move * t
            p = (x0 + off[0], 0.12 if z0 < -1.4 or z0 > 3.5 else SHT, z0 + off[2])
            bandie(sc, p, s, yaw, t, insts[(i + j) % len(insts)], col, k, march,
                   jump=abs(math.sin(t * 6 + k)) * 0.12 * jumpy)


# ---------------------------------------------------------------- props + places
def mic(sc, a, yaw, s=1.0):
    f, r = fvec(yaw)
    h = np.array(a['hand1'], float)
    top = h + np.array([0, 0.2, 0]) * s + f * 0.12 * s
    sc.cap(tuple(h), tuple(top), 0.025 * s, '#2a2a30', mat=PLASTIC)
    sc.ell(tuple(top), (0.06 * s, 0.06 * s, 0.06 * s), '#7a7a82', PLASTIC)


def held_sign(sc, a, text, col='#ffffff', tcol=(0.1, 0.1, 0.12), w=0.62, h=0.36, up=0.75, th=None):
    hnd = np.array(a['hand1'], float)
    sc.cap(tuple(hnd), tuple(hnd + np.array([0, up, 0])), 0.022, '#8a5a33', mat=SMOOTH)
    c = hnd + np.array([0, up + h * 0.6, -0.04])
    signboard(sc, tuple(c), w, h, col, text, tcol, th or h * 0.55, z_off=-0.04)


def goat(sc, pos, s=0.7, yaw=0.0, t=0.0, talk=0.0, look=(0, 0), sash=False, walk=0.0, swing=0.0, hat=False):
    """original goat: a small white horned quad with a beard (and later a DEPUTY sash and a tiny top hat)."""
    rbxcast.quad(sc, pos, s * 1.4, yaw, 'cow', fur='#f4f1ea', belly='#ffffff', ear='#d9cdb8', talk=talk, look=look,
                 t=t, walk=walk, swing=swing, spots=None)
    S = s * 1.4
    f, r = fvec(yaw)
    base = np.array(pos, float)
    beard = base + np.array([0, 0.78 * S, 0]) + f * 0.78 * S
    sc.ell(tuple(beard), (0.05 * S, 0.1 * S, 0.05 * S), '#d9cdb8', SMOOTH)
    if sash:
        c = base + np.array([0, 0.62 * S, 0]) - f * 0.0
        sc.box(tuple(c + r * 0.0), (0.27 * S, 0.06 * S, 0.4 * S), '#c8102e', SMOOTH, round_=0.02, R=rotm(yaw, 0, 0.5))
    if hat:
        hp = base + np.array([0, 1.25 * S, 0]) + f * 0.42 * S
        sc.cyl(tuple(hp), 0.11 * S, 0.012 * S, '#1d1d24', SMOOTH, round_=0.005)
        sc.cyl(tuple(hp + np.array([0, 0.09 * S, 0])), 0.07 * S, 0.09 * S, '#1d1d24', SMOOTH, round_=0.01)


def town_hall(sc, z=3.3):
    V(sc, (0, 2.6, z + 0.3), (7.6, 5.2, 0.5), '#f1ead8', 'clean')
    V(sc, (0, 5.35, z + 0.1), (8.2, 0.4, 0.8), '#d8cdb4', 'clean')
    V(sc, (0, 6.0, z + 0.2), (5.0, 1.0, 0.5), '#d8cdb4', 'clean', R=None)
    for x in (-3.0, -1.8, -0.6, 0.6, 1.8, 3.0):
        sc.cyl((x, 2.5, z - 0.15), 0.2, 2.5, '#ffffff', SMOOTH, round_=0.03)
    for k in range(3):
        V(sc, (0, 0.06 + 0.1 * k, z - 0.3 - 0.35 * k), (7.0, 0.12, 0.4), '#d8d2c4', 'clean')
    V(sc, (0, 1.2, z + 0.03), (1.2, 2.2, 0.06), '#7a4a2a', 'plank')
    signboard(sc, (0, 4.75, z - 0.12), 2.6, 0.38, '#2b2f4a', 'TOWN HALL', (1, 0.92, 0.6), 0.5)
    for x in (-4.2, 4.2):                                       # flags
        V(sc, (x, 2.5, z - 0.4), (0.07, 5.0, 0.07), '#c8c8d0', 'metal')
        V(sc, (x + 0.5, 4.6, z - 0.4), (0.9, 0.55, 0.03), ['#3f7fe0', '#ffd23f'][x > 0], 'clean')


def podium(sc, x, z, text='MAYOR'):
    V(sc, (x, 0.6, z), (0.9, 1.15, 0.55), '#7a4a2a', 'plank')
    V(sc, (x, 1.2, z - 0.05), (1.05, 0.08, 0.7), '#5a3520', 'plank')
    signboard(sc, (x, 0.75, z - 0.29), 0.38, 0.12, '#2b2f4a', text, (1, 0.92, 0.6), 0.13)
    sc.cap((x, 1.25, z - 0.15), (x, 1.55, z - 0.32), 0.02, '#2a2a30', mat=PLASTIC)
    sc.ell((x, 1.57, z - 0.34), (0.05, 0.05, 0.05), '#7a7a82', PLASTIC)


def press(sc, t, seed, xs=(-2.6, -1.2, 1.4, 2.8), z=0.2, mood=None, shock=False, laughing=False):
    """reporters with their backs to the camera, phones up."""
    rng = np.random.default_rng(seed)
    for k, x in enumerate(xs):
        p = rperson(rng)
        zz = z + (0.35 if k % 2 else 0.0)
        if laughing:
            noob(sc, (x, SHT, zz), 0.82, math.pi + 0.15 * x, **laugh(t, k), **p)
            continue
        a = noob(sc, (x, SHT, zz), 0.82, math.pi + 0.12 * x, mood='shock' if shock else 'flat', arm=0.1,
                 arm2=1.0 if k % 2 == 0 else 0.1, hold=0.75 if k % 2 == 0 else 0.0,
                 jump=abs(math.sin(t * 7 + k)) * 0.08 * shock, **p)
        if k % 2 == 0:
            h = a['hand1']
            phone(sc, (h[0], h[1] + 0.12, h[2] + 0.08), math.pi, 1.2, -0.3)


def plaza(sc, t, seed, hall=True, fountain_on=False):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=False, kids=True, benches=True)
    if hall:
        town_hall(sc)


def fountain(sc, x, z, t, burst=0.0):
    sc.cyl((x, 0.25, z), 1.25, 0.25, '#cfc8bc', SMOOTH, round_=0.05)
    sc.cyl((x, 0.47, z), 1.1, 0.04, '#6fc3ee', SMOOTH, round_=0.02)
    sc.cyl((x, 0.9, z), 0.22, 0.5, '#cfc8bc', SMOOTH, round_=0.05)
    sc.cyl((x, 1.42, z), 0.55, 0.06, '#cfc8bc', SMOOTH, round_=0.03)
    for k in range(10):                                           # water drops arcs
        a = k / 10 * 2 * math.pi + t * 0.5
        ph = (t * 1.6 + k * 0.37) % 1.0
        rr = 0.5 * ph * (1 + 2.5 * burst)
        y = 1.5 + (1.0 + 2.0 * burst) * 4 * ph * (1 - ph)
        sc.ell((x + rr * math.cos(a), y, z + rr * math.sin(a)), (0.06, 0.08, 0.06), '#9fdcff', SMOOTH)


def kitchen(sc, t):
    room(sc, '#ffe7a8', '#c9a77c')
    V(sc, (-1.9, 1.0, 2.75), (2.6, 0.9, 0.5), '#f4f4f0', 'clean')          # counter + cupboards
    V(sc, (-1.9, 1.48, 2.75), (2.7, 0.06, 0.56), '#8a5a33', 'plank')
    V(sc, (-1.9, 2.6, 2.85), (2.6, 0.8, 0.3), '#9fc5e8', 'clean')
    V(sc, (2.3, 1.0, 2.6), (0.9, 2.0, 0.7), '#d8dde4', 'metal')            # fridge
    for k in range(3):
        V(sc, (2.05 + 0.18 * k, 1.5 - 0.1 * k, 2.24), (0.12, 0.12, 0.01), ['#ff4d4d', '#2ecc71', '#ffd23f'][k])
    V(sc, (0.0, 2.6, 2.88), (1.2, 0.9, 0.04), '#f4f2ec')                  # window
    V(sc, (0.0, 2.6, 2.85), (1.0, 0.7, 0.02), '#8fd0ff', 'clean')
    V(sc, (0, 0.72, 0.6), (2.2, 0.08, 1.2), '#e8e0cc', 'clean')           # table
    for sx in (-1, 1):
        for sz in (-1, 1):
            V(sc, (sx * 0.95, 0.36, 0.6 + sz * 0.45), (0.08, 0.72, 0.08), '#8a5a33')


def broccoli(sc, p, s=1.0):
    sc.cyl((p[0], p[1], p[2]), 0.28 * s, 0.015 * s, '#ffffff', SMOOTH, round_=0.01)
    for k in range(3):
        q = (p[0] - 0.1 * s + 0.1 * s * k, p[1] + 0.06 * s, p[2] + 0.04 * (k % 2))
        sc.cap((q[0], q[1], q[2]), (q[0], q[1] + 0.07 * s, q[2]), 0.025 * s, '#8bc34a', mat=SMOOTH)
        sc.ell((q[0], q[1] + 0.11 * s, q[2]), (0.07 * s, 0.06 * s, 0.07 * s), '#2e8b3a', SMOOTH)


def living_room(sc, t):
    room(sc, '#c9e4d6', '#a07850')
    V(sc, (0.6, 0.35, 2.2), (2.6, 0.5, 0.9), '#7a2a3a', 'ribs')          # couch
    V(sc, (0.6, 0.85, 2.6), (2.6, 0.7, 0.25), '#7a2a3a', 'ribs')
    for sx in (-1, 1):
        V(sc, (0.6 + sx * 1.35, 0.6, 2.2), (0.25, 0.75, 0.9), '#6a2232', 'ribs')
    V(sc, (0.6, 2.6, 2.88), (1.3, 1.0, 0.05), '#d4af37', 'metal')          # portrait of the mayor
    V(sc, (0.6, 2.6, 2.85), (1.1, 0.8, 0.02), '#2b2f4a', 'clean')
    sc.ell((0.6, 2.7, 2.83), (0.18, 0.2, 0.01), '#f0c8a8', SMOOTH)
    V(sc, (0.6, 0.02, 1.2), (3.0, 0.02, 1.8), '#e8c26a', 'stripe', '#c94d1a')  # rug
    V(sc, (-2.4, 1.2, 2.4), (0.25, 2.4, 0.25), '#2e7d32', 'fur')            # plant
    V(sc, (0.6, 0.3, 1.1), (1.2, 0.05, 0.6), '#5a3520', 'plank')          # coffee table
    sc.cyl((0.3, 0.4, 1.1), 0.06, 0.06, '#ffffff', SMOOTH, round_=0.01)


def office(sc, t, goat_on=False):
    room(sc, '#e8dcc4', '#6a4a3a')
    V(sc, (0, 0.55, 1.6), (2.6, 1.0, 0.9), '#5a3520', 'plank')            # big desk
    V(sc, (0, 1.07, 1.6), (2.75, 0.06, 1.0), '#3e2416', 'plank')
    signboard(sc, (0, 0.6, 1.13), 0.75, 0.16, '#d4af37', 'DEPUTY MAYOR' if goat_on else 'THE MAYOR', (0.15, 0.1, 0.05), 0.15)
    V(sc, (0, 1.35, 2.3), (0.9, 1.6, 0.25), '#2b2f4a', 'ribs')            # chair back
    for x in (-2.6, 2.6):                                               # flags
        V(sc, (x, 1.4, 2.6), (0.06, 2.8, 0.06), '#c8c8d0', 'metal')
        V(sc, (x + 0.4 * (1 if x < 0 else -1), 2.4, 2.6), (0.75, 0.5, 0.03), ['#3f7fe0', '#ffd23f'][x > 0], 'clean')
    signboard(sc, (0, 3.2, 2.86), 1.3, 0.3, '#2b2f4a', "MAYOR'S OFFICE", (1, 0.92, 0.6), 0.3)
    V(sc, (-1.7, 2.0, 2.88), (0.9, 1.2, 0.04), '#f4f2ec')
    V(sc, (-1.7, 2.0, 2.85), (0.75, 1.0, 0.02), '#8fd0ff', 'clean')
    V(sc, (0.9, 1.15, 1.5), (0.5, 0.06, 0.35), '#f4f1ea')                 # papers
    sc.cyl((-0.8, 1.17, 1.5), 0.08, 0.06, '#c8102e', SMOOTH, round_=0.01)   # stamp


def law_board(sc, c, text1, text2):
    sc.box(c, (1.25, 0.65, 0.03), '#f4ecd0', SMOOTH, round_=0.02)
    sc.box((c[0], c[1], c[2] + 0.02), (1.32, 0.72, 0.03), '#8a5a33', SMOOTH, round_=0.02)
    label(sc, (c[0], c[1] + 0.3, c[2] - 0.04), 'TOWN LAW 12', 0.16, (0.45, 0.1, 0.1))
    label(sc, (c[0], c[1] + 0.02, c[2] - 0.04), text1, 0.17, (0.1, 0.1, 0.12))
    label(sc, (c[0], c[1] - 0.26, c[2] - 0.04), text2, 0.22, (0.1, 0.45, 0.15))


def river(sc, t):
    V(sc, (0, 0.06, (ROAD_Z0 + ROAD_Z1) / 2 + 0.2), (2 * IX, 0.06, ROAD_Z1 - ROAD_Z0 + 1.2), '#3fa9e8', 'clean')
    for k in range(14):                                                # ripples
        x = -9 + (k * 1.37 + t * 0.6) % 18
        z = -0.9 + (k * 0.71) % 4.0
        V(sc, (x, 0.1, z), (0.5, 0.01, 0.05), '#bfe8ff', 'clean')


def float_(sc, x, z, t):
    sc.push((x, 0, z), None, 1.0)
    V(sc, (0, 0.65, 0), (3.6, 0.9, 1.6), '#ff8fd1', 'clean')
    V(sc, (0, 1.15, 0), (3.7, 0.12, 1.7), '#ffd23f', 'clean')
    for wx in (-1.3, 1.3):
        for sz in (-0.8, 0.8):
            V(sc, (wx, 0.25, sz), (0.45, 0.45, 0.12), '#1c1c1e', 'ribs')
    for k in range(7):                                                  # flower trim
        sc.ell((-1.6 + k * 0.53, 1.18, -0.86), (0.14, 0.14, 0.08), ['#ff3b3b', '#ffffff', '#3f7fe0'][k % 3], SMOOTH)
    label(sc, (0, 0.7, -0.84), 'TOWN PARADE', 0.32, (1, 1, 1))
    sc.pop()


def honk_cars(sc, t, seed, z=LANES[1]):
    for k, x in enumerate((-6.5, -3.0, 3.6, 7.0)):
        car(sc, x, z, ['#ff4d4d', '#ffd23f', '#3f7fe0', '#2ecc71'][(k + seed) % 4], 1, 0.0)


def street(sc, t, seed, cars=True, kids=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=kids)


# ---------------------------------------------------------------- shots
def build_shot(i, part, dur):
    off = shot_off(i, part)

    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        if i == 0 and part == 0:                  # far-away island -> Theo and a guy at a lemonade stand
            street(sc, t, 0); crowd(sc, t, 1, n=22, xr=(-8, 8), pets=0.7, far=6, avoid=(0.0, 2.4, 0))
            V(sc, (1.3, 0.6, -2.15), (1.2, 0.9, 0.5), '#ffd23f', 'plank')                       # lemonade stand
            signboard(sc, (1.3, 1.25, -2.42), 0.55, 0.13, '#ff4d6d', 'LEMONADE', (1, 1, 1), 0.14)
            noob(sc, (1.3, 0.12, -1.6), 0.9, math.pi, mood='smile', arm=0.1, arm2=1.0, look=(0, 0), **KID)
            a = noob(sc, (-0.5, 0.12, -1.9), 0.95, -0.6, mood='flat', arm=0.1, talk=speak(t) * 0.3, look=(0.7, 0),
                     **rperson(np.random.default_rng(5)))
            noob(sc, (-2.0, 0.12, -1.9), 0.78, 0.4, mood='smile', look=(0.5, 0), **THEO)
            vc.dog(sc, (-2.8, 0.12, -2.1), 0.7, 0.4, fur='#c98a4b', t=t)
            return (sc,) + zoom_in(t, dur, (-0.3, 2.0, -6.6), (-0.3, 1.5, -1.9))
        if i == 0 and part == 1:                  # he says no -> a band pops up behind him
            street(sc, t, 0); crowd(sc, t, 2, n=14, xr=(-8, 8), pets=0.6, near=3.0, look_at=(0, 0))
            a = noob(sc, (-0.4, 0.12, -1.9), 0.95, -0.3, mood='shock', arm=0.1, look=(-0.6, 0.2), **rperson(np.random.default_rng(5)))
            label(sc, (-0.4, 2.7, -1.9), 'no thanks.', 0.17, kind='bubble')
            rise = min(1.0, u * 2.5)
            band(sc, t, -0.4, 0.2, cols=4, rows=2, dx=1.5, yaw=0.0, col=BAND_COLS[0], seed=3, march=True, jumpy=1.0 * rise)
            confetti(sc, t, 25, (-3, 3), (-1, 1.5), 4.0)
            return (sc,) + cam((0.2, 2.6, -9.6), (-0.3, 1.9, -0.4), t, dur, 0.12, 0.01, 50)
        if i == 1 and part == 0:                  # kid at the table: no to broccoli
            kitchen(sc, t)
            a = noob(sc, (0, 0.0, 1.3), 0.82, 0.0, mood='angry', arm=0.6, arm2=0.6, talk=0.4 * tk(t, 0, 9), look=(0, -0.2), **KID)
            broccoli(sc, (0, 0.78, 0.5), 1.4)
            label(sc, (0, 2.45, 1.3), 'no.', 0.17, kind='bubble')
            vc.cat(sc, (-1.4, 0.0, 0.2), 0.6, 0.6, fur='#555555', t=t)
            return (sc,) + cam((0.3, 2.3, -3.0), (0, 1.5, 1.0), t, dur, 0.2, 0.006, 46)
        if i == 1 and part == 1:                  # tubas in the kitchen
            kitchen(sc, t)
            noob(sc, (0, 0.0, 1.3), 0.82, 0.0, mood='flat', lid=0.5, arm=0.1, look=(0, -0.3), **KID)
            broccoli(sc, (0, 0.78, 0.5), 1.4)
            for k, x in enumerate((-1.7, 1.6)):
                bandie(sc, (x, 0.0, 1.9), 0.82, -0.25 * x, t, 'tuba', BAND_COLS[0], k, march=False,
                       jump=abs(math.sin(t * 6 + k)) * 0.06)
            bandie(sc, (0.0, 0.0, 2.45), 0.82, 0.0, t, 'tuba', BAND_COLS[0], 5, march=False)
            return (sc,) + cam((0.0, 2.3, -4.6), (0, 1.8, 1.6), t, dur, -0.1, 0.008, 54)
        if i == 2:                                # rush hour: drummers in the road, cars stuck
            street(sc, t, 4, cars=False, kids=True); crowd(sc, t, 5, n=12, xr=(-8, 8), near=3.0, look_at=(0, 0))
            honk_cars(sc, t, 1)
            band(sc, t, -1.0, LANES[0] + 0.5, cols=3, rows=2, dx=1.5, dz=1.1, yaw=-math.pi / 2 * 0.75, col=BAND_COLS[1],
                 seed=7, insts=('drum',), move=0.5)
            car(sc, -5.2, LANES[0], '#ff8c1a', 1, 0.0)
            noob(sc, (-4.6, 0.12, -1.9), 0.85, -0.3, mood='flat', pose='facepalm', **rperson(np.random.default_rng(9)))
            return (sc,) + swoop((-5.0, 2.0, -8.8), (2.0, 2.8, -9.2), (-1.5, 1.4, 0.3), (0.3, 1.4, 0.3), t, dur, 52, 0.006)
        if i == 3 and part == 0:                  # zoom to town hall: the mayor at his podium
            plaza(sc, t, 6); press(sc, t, 7)
            podium(sc, 0, 1.6)
            noob(sc, (0, SHT, 2.05), 0.95, 0.0, mood='smug', talk=0.2 * tk(t, 0, 7), arm=0.1, arm2=0.4, look=(0, 0), **MAYOR)
            return (sc,) + zoom_in(t, dur, (0.4, 2.3, -3.0), (0, 2.0, 2.0))
        if i == 3 and part == 1:                  # close: "let's circle back"
            plaza(sc, t, 6); press(sc, t, 7, xs=(-2.6, 2.8))
            podium(sc, 0, 1.6)
            noob(sc, (0, SHT, 2.05), 0.95, 0.0, mood='smug', talk=0.4 * tk(t, 0, 8), pose='shrug', look=(0.2, 0), **MAYOR)
            label(sc, (0.0, 3.05, 2.05), "let's circle back.", 0.16, kind='bubble')
            return (sc,) + cam((0.4, 2.35, -1.6), (0, 2.25, 2.05), t, dur, 0.15, 0.004, 44)
        if i == 4 and part == 0:                  # the parade band quits: walking off with their instruments
            street(sc, t, 8, cars=False); crowd(sc, t, 9, n=10, xr=(-8, 8), near=3.0)
            for k, x in enumerate((-1.6, 0.0, 1.6)):
                bandie(sc, (x + 1.2 * u, 0.12, -1.9), 0.9, -0.9, t, ['tuba', 'drum', 'trombone'][k], BAND_COLS[2], k,
                       march=True, mood='angry')
            signboard(sc, (-3.0, 1.0, -2.3), 0.7, 0.3, '#ffffff', 'WE QUIT', (0.8, 0.1, 0.1), 0.24)
            sc.cap((-3.0, 0.12, -2.28), (-3.0, 0.75, -2.28), 0.03, '#8a5a33', mat=SMOOTH)
            return (sc,) + cam((-0.6, 2.3, -9.6), (0.2, 1.5, -1.9), t, dur, 0.12, 0.008, 50)
        if i == 4 and part == 1:                  # parade poster; Theo shrugs
            street(sc, t, 10, cars=True); crowd(sc, t, 11, n=12, xr=(-8, 8), near=3.0)
            signboard(sc, (0.55, 2.2, -1.5), 0.75, 0.5, '#3f7fe0', 'PARADE SAT', (1, 1, 1), 0.26)
            label(sc, (0.55, 1.95, -1.55), 'band: ???', 0.16, (1, 0.9, 0.3))
            sc.cap((0.55, 0.12, -1.48), (0.55, 1.7, -1.48), 0.04, '#5a5a62', mat=SMOOTH)
            noob(sc, (-0.45, 0.12, -1.9), 0.8, 0.25, mood='sad', pose='shrug', look=(0.4, -0.1), **THEO)
            return (sc,) + cam((0.0, 2.1, -6.6), (0.05, 1.6, -1.7), t, dur, 0.15, 0.004, 48)
        if i == 5 and part == 0:                  # Theo locked in (low angle)
            street(sc, t, 12, cars=True); crowd(sc, t, 13, n=12, xr=(-8, 8), near=3.0)
            noob(sc, (0.0, 0.12, -1.9), 0.8, 0.0, mood='angry', pose='point', look=(0, 0), **THEO)
            goat(sc, (1.2, 0.12, -2.0), 0.55, -0.4, t)
            return (sc,) + cam((-0.3, 0.9, -5.6), (-0.15, 1.5, -1.9), t, dur, 0.2, 0.006, 50)
        if i == 5 and part == 1:                  # side quest: the mayor's poster, Theo points
            plaza(sc, t, 14); crowd(sc, t, 15, n=8, xr=(-8, 8), near=3.0)
            signboard(sc, (0.6, 2.6, 0.2), 0.95, 0.7, '#ffffff', '', (0, 0, 0))
            label(sc, (0.6, 3.0, 0.15), 'SIDE QUEST', 0.2, (0.85, 0.15, 0.15))
            label(sc, (0.6, 2.55, 0.15), 'make mayor', 0.2, (0.1, 0.1, 0.12))
            label(sc, (0.6, 2.2, 0.15), 'say NO', 0.28, (0.1, 0.1, 0.12))
            sc.cap((0.6, SHT, 0.22), (0.6, 1.9, 0.22), 0.04, '#5a5a62', mat=SMOOTH)
            noob(sc, (-0.5, SHT, -1.0), 0.8, face_yaw(1.0, -0.6), mood='smug', pose='point', look=(0.5, 0), **THEO)
            goat(sc, (-1.2, SHT, -1.6), 0.5, 0.4, t)
            return (sc,) + cam((-0.1, 2.2, -6.8), (0.0, 1.9, -0.6), t, dur, 0.15, 0.006, 48)
        if i in (6, 7, 8, 9) and part == 0:
            if i == 7:                            # riverside: the road is a river today
                street(sc, t, 16, cars=False, kids=False); river(sc, t)
                for k, x in enumerate((-2.5, 2.2, 3.4)):
                    vc.duck(sc, (x + 0.2 * math.sin(t + k), 0.1, 0.4 + 0.8 * k), 0.6, 0.6 * k, t=t)
                a = noob(sc, (-0.75, 0.12, -1.9), 0.8, face_yaw(1.0, -0.7), mood='smile', arm=0.1, arm2=2.0, hold=0.0,
                         talk=speak(t), look=(0.5, 0), **THEO)
                held_sign(sc, a, 'KEVIN?', '#ffffff', (0.15, 0.35, 0.8), up=0.35)
                noob(sc, (0.75, 0.12, -1.9), 0.95, face_yaw(-1.0, -0.7), mood='flat', arm=0.1, look=(-0.5, 0), **MAYOR)
                goat(sc, (-1.3, 0.12, -2.2), 0.45, 0.5, t)
                return (sc,) + cam((0.0, 2.2, -8.0), (0.0, 1.6, -1.9), t, dur, 0.12, 0.006, 48)
            if i == 8:                            # the mayor's living room: Theo with the parade route
                living_room(sc, t)
                noob(sc, (0.6, 0.0, 2.05), 0.95, 0.0, mood='flat', sit=True, arm=0.1, arm2=0.5, look=(-0.6, 0), **MAYOR)
                a = noob(sc, (-0.9, 0.0, 1.0), 0.8, face_yaw(1.2, -0.6), mood='smile', arm=0.1, arm2=2.0, hold=0.0,
                         talk=speak(t), look=(0.5, 0), **THEO)
                held_sign(sc, a, 'PARADE ->', '#ffffff', (0.8, 0.15, 0.15), up=0.3)
                goat(sc, (-0.1, 0.0, 0.5), 0.45, -0.3, t)
                bandie(sc, (-1.9, 0.0, 2.3), 0.75, 0.5, t, 'drum', BAND_COLS[2], 2, march=False)   # a drummer peeking in
                return (sc,) + cam((0.0, 2.3, -4.2), (-0.1, 1.6, 1.4), t, dur, 0.12, 0.006, 54)
            # plaza Q&A (6 and 9): Theo with a mic, goat beside him, press around
            plaza(sc, t, 18); press(sc, t, 19, xs=(-3.0, 2.6, 3.6))
            podium(sc, 0.9, 1.7)
            noob(sc, (0.9, SHT, 2.15), 0.95, 0.0, mood='smug' if i == 6 else 'flat', arm=0.1, look=(-0.4, 0), **MAYOR)
            if i == 6:
                a = noob(sc, (-0.9, SHT, 0.4), 0.8, face_yaw(1.2, 0.3), mood='smile', arm=0.1, arm2=1.0, hold=0.7,
                         talk=speak(t), look=(0.4, 0.3), **THEO)
                mic(sc, a, face_yaw(1.2, 0.3), 0.8)
                goat(sc, (-1.9, SHT, 0.0), 0.5, face_yaw(1.0, -0.3), t, look=(0.3, 0.2))
                return (sc,) + cam((-0.7, 2.3, -5.6), (-0.1, 1.7, 1.2), t, dur, 0.15, 0.006, 50)
            a = noob(sc, (-0.9, SHT, 0.4), 0.8, face_yaw(1.2, 0.3), mood='smug', arm=0.1, arm2=1.0, hold=0.7,
                     look=(0.4, 0.3), **THEO)
            mic(sc, a, face_yaw(1.2, 0.3), 0.8)
            goat(sc, (-1.9, SHT, 0.0), 0.5, face_yaw(1.0, -0.3), t)
            return (sc,) + cam((-0.9, 1.1, -3.6), (-0.4, 1.8, 1.0), t, dur, 0.2, 0.006, 50)
        if i in (6, 7, 8) and part == 1:          # mayor close-ups: "circle back" x3, getting sweatier
            if i == 8:
                living_room(sc, t)
                noob(sc, (0.6, 0.0, 2.05), 0.95, 0.0, mood='sad', sit=True, arm=0.1, arm2=0.5,
                     talk=0.3 * tk(t, 0, 7), look=(-0.4, 0), **MAYOR)
                for k in range(3):                                  # sweat drops
                    ph = (t * 1.5 + k * 0.33) % 1.0
                    sc.ell((0.6 + 0.3 * (k - 1), 2.05 - 0.4 * ph, 1.75), (0.03, 0.045, 0.03), '#8fd0ff', SMOOTH)
                label(sc, (0.6, 2.75, 2.05), 'circle... back.', 0.15, kind='bubble')
                return (sc,) + cam((0.8, 2.0, -0.9), (0.6, 1.9, 2.0), t, dur, 0.18, 0.004, 44)
            if i == 7:
                street(sc, t, 16, cars=False, kids=False); river(sc, t)
                vc.duck(sc, (1.8, 0.1, 0.6), 0.6, 0.4, t=t)
                noob(sc, (0.8, 0.12, -1.9), 0.95, face_yaw(-0.4, -1.0), mood='flat', pose='shrug', look=(-0.3, 0), **MAYOR)
                label(sc, (0.8, 2.8, -1.9), 'circle back.', 0.16, kind='bubble')
                return (sc,) + cam((0.6, 2.4, -5.0), (0.8, 2.2, -1.9), t, dur, 0.15, 0.004, 44)
            plaza(sc, t, 18); press(sc, t, 19, xs=(-3.0, 3.6))
            podium(sc, 0.9, 1.7)
            noob(sc, (0.9, SHT, 2.15), 0.95, 0.0, mood='smug', pose='shrug', look=(-0.2, 0), **MAYOR)
            label(sc, (0.9, 3.15, 2.15), "let's circle back.", 0.16, kind='bubble')
            return (sc,) + cam((0.6, 2.5, -1.4), (0.9, 2.4, 2.1), t, dur, 0.15, 0.004, 44)
        if i == 9 and part == 1:                  # "Mayor, do you hate this town?" Theo lunges in, the press gasps
            plaza(sc, t, 18); press(sc, t, 19, xs=(-3.0, 2.6, 3.6), shock=True)
            podium(sc, 0.9, 1.7)
            noob(sc, (0.9, SHT, 2.15), 0.95, 0.0, mood='shock', arm=0.2, look=(-0.4, 0), **MAYOR)
            a = noob(sc, (-0.6, SHT, 0.6), 0.8, face_yaw(1.3, 0.2), mood='smug', pose='lunge', talk=speak(t), look=(0.4, 0.3), **THEO)
            goat(sc, (-1.8, SHT, 0.3), 0.5, face_yaw(1.0, -0.3), t)
            label(sc, (3.1, 2.6, 0.4), 'oh he went there', 0.15, kind='bubble')
            return (sc,) + swoop((-2.0, 1.8, -4.2), (-0.6, 2.2, -3.8), (0.0, 1.7, 1.2), (0.3, 1.9, 1.4), t, dur, 50, 0.006)
        if i == 10:                               # he panicked: "No."
            plaza(sc, t, 18)
            podium(sc, 0.9, 1.7)
            noob(sc, (0.9, SHT, 2.15), 0.95, 0.0, mood='shock', arm=0.4, arm2=0.4, talk=0.5 if t > dur * 0.5 else 0.0,
                 jump=0.05 * abs(math.sin(t * 20)), look=(0, 0), **MAYOR)
            if t > dur * 0.5:
                label(sc, (0.9, 3.0, 2.15), 'NO.', 0.2, kind='bubble')
            return (sc,) + cam((0.9, 2.25, 0.0), (0.9, 2.3, 2.15), t, dur, 0.35, 0.01, 40)
        if i == 11 and part == 0:                 # two hundred trombones and a drumline out of the fountain
            plaza(sc, t, 20)
            fountain(sc, 0.0, 1.6, t, burst=1.0)
            for ring, (rr, n) in enumerate(((2.0, 6), (3.4, 9))):
                for k in range(n):
                    a_ = k / n * 2 * math.pi + 0.3 * ring
                    x, z = rr * math.cos(a_), 1.6 + rr * 0.7 * math.sin(a_)
                    if z < 0.1 and abs(x) < 1.2:
                        continue
                    bandie(sc, (x, SHT, z), 0.78, face_yaw(x, z - 1.6), t,
                           ['trombone', 'trombone', 'drum'][k % 3], BAND_COLS[(k + ring) % 4], k + 10 * ring, march=False,
                           jump=abs(math.sin(t * 6 + k)) * 0.18, mood='smile')
            bandie(sc, (0.0, 1.5, 1.6), 0.7, 0.0, t, 'trombone', BAND_COLS[0], 30, march=False, mood='smile',
                   jump=0.25 * abs(math.sin(t * 5)))
            confetti(sc, t, 45, (-4, 4), (-1, 4), 5.0)
            noob(sc, (-3.4, SHT, -0.9), 0.95, -0.4, mood='shock', arm=0.3, arm2=0.3, look=(0.6, 0.3), **MAYOR)
            return (sc,) + swoop((-1.5, 1.2, -6.0), (1.8, 3.6, -6.8), (0, 1.6, 1.6), (0, 1.4, 1.6), t, dur, 54, 0.008)
        if i == 11 and part == 1:                 # ...and one guy with a triangle, dead serious
            plaza(sc, t, 20)
            fountain(sc, 2.6, 2.6, t, burst=0.6)
            bandie(sc, (-0.2, SHT, 0.0), 0.95, 0.0, t, 'triangle', BAND_COLS[3], 4, march=False, mood='flat')
            bandie(sc, (-2.0, SHT, 1.4), 0.8, 0.3, t, 'trombone', BAND_COLS[0], 5, march=False, mood='smile',
                   jump=abs(math.sin(t * 6)) * 0.15)
            bandie(sc, (1.6, SHT, 1.3), 0.8, -0.3, t, 'drum', BAND_COLS[1], 6, march=False, mood='smile',
                   jump=abs(math.sin(t * 6 + 1)) * 0.15)
            confetti(sc, t, 25, (-3, 3), (-1, 3), 4.5)
            return (sc,) + cam((0.1, 2.0, -3.8), (-0.2, 1.7, 0.0), t, dur, 0.15, 0.004, 46)
        if i == 12 and part == 0:                 # biggest parade: float with Theo, band in front, crowd cheering
            street(sc, t, 22, cars=False, kids=True)
            crowd(sc, t, 23, n=26, xr=(-9, 9), pets=0.6, near=-2.2, far=6, walking=False, cheer=True, jump=True,
                  avoid=(0, 20, -1.0))
            fx = -2.5 + 1.2 * t
            float_(sc, fx, 0.4, t)
            noob(sc, (fx, 1.27, 0.4), 0.8, -0.3, mood='smile', pose='cheer', **THEO)
            goat(sc, (fx + 1.1, 1.27, 0.5), 0.5, -0.5, t, hat=True)
            band(sc, t, fx + 4.0, 0.9, cols=2, rows=2, dx=1.4, dz=1.1, yaw=-math.pi / 2 * 0.7, col=BAND_COLS[0], seed=40)
            confetti(sc, t, 35, (-5, 5), (-1.5, 2.5), 5.0)
            return (sc,) + swoop((-3.0, 2.6, -6.6), (1.0, 3.2, -6.2), (-1.0, 1.4, 0.4), (1.5, 1.4, 0.4), t, dur, 54, 0.006)
        if i == 12 and part == 1:                 # the mayor dances. badly. with the drumline behind him
            street(sc, t, 22, cars=False)
            crowd(sc, t, 24, n=14, xr=(-9, 9), pets=0.5, near=3.0, walking=False, laughing=True)
            noob(sc, (0.0, 0.12, -1.9), 0.95, 0.0, mood='smile', lid=0.4, pose='dance', **MAYOR)
            band(sc, t, 0.0, 0.3, cols=3, rows=1, dx=1.6, yaw=0.0, col=BAND_COLS[1], seed=50, march=True, jumpy=0.6,
                 insts=('drum',))
            return (sc,) + cam((0.4, 2.4, -7.6), (0.0, 1.8, -1.4), t, dur, 0.12, 0.008, 48)
        if i == 13 and part == 0:                 # small problem: the clerk at the office
            office(sc, t)
            noob(sc, (0.9, 0.0, 0.5), 0.9, 0.5, mood='flat', arm=0.1, arm2=1.0, hold=0.7, talk=0.3 * tk(t, 0, 7), **CLERK)
            noob(sc, (-0.4, 0.0, 2.0), 0.95, 0.0, mood='smile', arm=0.1, look=(0.5, 0), **MAYOR)
            a = noob(sc, (-0.9, 0.0, 0.6), 0.8, -0.4, mood='smile', arm=0.1, look=(0.6, 0), **THEO)
            return (sc,) + cam((0.0, 2.2, -4.0), (0.0, 1.6, 1.2), t, dur, 0.12, 0.006, 52)
        if i == 13 and part == 1:                 # TOWN LAW 12: "circle back" = yes. mayor facepalms
            office(sc, t)
            law_board(sc, (0.0, 2.55, 2.7), '"circle back"', '= YES')
            noob(sc, (-0.5, 0.0, 2.0), 0.9, 0.3, mood='sad', pose='facepalm', **MAYOR)
            return (sc,) + cam((0.1, 2.3, -2.4), (0.0, 2.1, 2.2), t, dur, 0.15, 0.004, 48)
        if i == 14:                               # the goat is deputy mayor now
            office(sc, t, goat_on=True)
            V(sc, (0, 1.12, 1.95), (0.9, 0.08, 0.6), '#2b2f4a', 'ribs')       # booster seat on the chair
            goat(sc, (0.0, 1.13, 2.0), 0.5, 0.0, t, sash=True, hat=True)
            noob(sc, (-1.05, 0.0, 0.8), 0.8, 0.3, mood='smile', pose='cheer', **THEO)
            noob(sc, (1.15, 0.0, 0.9), 0.9, -0.3, mood='sad', pose='facepalm', **MAYOR)
            return (sc,) + cam((0.0, 2.0, -4.0), (0.0, 1.7, 1.4), t, dur, 0.18, 0.006, 52)
        if i == 15 and part == 0:                 # he says no to everything (a band pops up behind his desk)
            office(sc, t, goat_on=True)
            goat(sc, (0.0, 1.13, 2.0), 0.5, 0.25 * math.sin(t * 9), t, sash=True, hat=True, talk=0.5 * tk(t, 0, 8))
            label(sc, (0.0, 2.25, 2.0), 'no.', 0.15, kind='bubble')
            noob(sc, (1.4, 0.0, 0.7), 0.9, face_yaw(-1.0, -0.5), mood='shock', arm=0.1, arm2=1.0, hold=0.7, **CLERK)
            for k, x in enumerate((-1.6, 1.7)):
                bandie(sc, (x, 0.0, 2.55), 0.8, 0.0, t, ['trombone', 'tuba'][k], BAND_COLS[3], 60 + k, march=False,
                       jump=abs(math.sin(t * 6 + k)) * 0.1)
            return (sc,) + cam((0.2, 1.75, -1.6), (0.0, 1.6, 1.8), t, dur, 0.2, 0.006, 50)
        if i == 15 and part == 1:                 # chat, four bands: the goat trots down main street with four bands behind
            street(sc, t, 26, cars=False)
            crowd(sc, t, 27, n=12, xr=(-9, 9), pets=0.4, near=3.0, walking=False, look_at=(0, 0), mood='shock')
            gx = -1.0 + 0.6 * t
            goat(sc, (gx, 0.12, -1.9), 0.6, -0.9, t, sash=True, hat=True, walk=t * 9, swing=0.8)
            noob(sc, (gx - 1.8, 0.12, -1.95), 0.78, -0.9, mood='smile', walk=t * 8, swing=0.6, **THEO)
            for k in range(4):
                band(sc, t, gx - 3.2 - k * 3.1, 0.2 + (k % 2) * 1.6, cols=2, rows=2, dx=1.4, dz=1.1,
                     yaw=-math.pi / 2 * 0.7, col=BAND_COLS[k], seed=70 + 10 * k)
            label(sc, (gx + 2.6, 2.2, BACK_Z), 'not again', 0.15, kind='bubble')
            return (sc,) + swoop((gx + 2.8, 1.6, -6.2), (gx + 2.0, 3.6, -7.4), (gx - 1.0, 1.2, -0.5),
                                 (gx - 2.8, 1.0, 0.4), t, dur, 54, 0.006)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('NO = BAND', 0.5, 0.2, 0.15, 9, (1.0, 0.85, 0.2), 130, -0.08)],
    (1, 1): [('+3 TUBAS', 0.5, 0.22, 0.05, 9, (1.0, 0.85, 0.2), 130, 0.08)],
    (4, 1): [('L', 0.75, 0.25, 0.3, 9, (1.0, 0.3, 0.3), 260, 0.12)],
    (5, 0): [('LOCKED IN', 0.5, 0.22, 0.1, 9, (0.3, 0.95, 0.5), 130, -0.05)],
    (8, 1): [('x3', 0.78, 0.22, 0.1, 9, (1.0, 0.85, 0.2), 200, 0.12)],
    (11, 0): [('+200 TROMBONES', 0.5, 0.2, 0.1, 9, (1.0, 0.85, 0.2), 105, -0.06)],
    (12, 1): [('WASHED', 0.5, 0.22, 0.2, 9, (0.6, 0.8, 1.0), 140, 0.06)],
    (14, 0): [('W', 0.78, 0.24, 0.3, 9, (0.3, 0.95, 0.5), 260, -0.12)],
    (15, 1): [('x4 BANDS', 0.5, 0.22, 0.1, 9, (1.0, 0.85, 0.2), 140, -0.06)],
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
        if (i, part) == (8, 1):
            window_frame(ctx)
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


def music(total, swell_at, bpm=94):
    """original hip-hop / trap-style beat (user request: "make the music more hip"): kick, clap, swung hats with
    trap rolls, gliding 808, electric-piano chords and a plucky hook. Sits under the narration; a little busier
    (extra hat rolls, a high hook) after the payoff."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81                                               # C
    prog = [(8, [0, 4, 7, 11]), (5, [0, 3, 7, 10]), (10, [0, 4, 7, 9]), (7, [0, 4, 7, 10])]   # Abmaj7 Fm7 Bb6 G7 (C minor)
    hook = [12, 15, 19, 17, 15, 12, 10, 12]
    def put(x, t, g=1.0):
        a = int(t * SR)
        if a < len(out):
            out[a:a + len(x)] += x[:len(out) - a] * g
    def sw(k):                                                  # swing the off 16ths
        return k * s16 + (0.28 * s16 if k % 2 else 0.0)
    t0, b = 0.0, 0
    while t0 < total:
        late = t0 >= swell_at
        g = 1.0 if not late else 1.25
        rt, ch = prog[b % 4]
        f_root = root * 2 ** ((rt - 12) / 12)
        # drums
        for k in (0, 7, 10):                                     # kick: 1, the "a" of 2, 3&
            put(_kick(), t0 + k * s16, 0.85 * g)
        if b % 2 == 1:
            put(_kick(0.4), t0 + 14 * s16, 0.8 * g)
        for k in (4, 12):
            put(_clap(seed=b + k), t0 + k * s16, g)
        for k in range(16):
            if k % 2 == 0 or (k in (11, 15)) or (late and k % 4 == 3):
                put(_hat(0.045 if k % 4 == 0 else 0.032, seed=k), t0 + sw(k), g)
        if b % 2 == 1 or late:                                   # trap roll into the next bar
            for j in range(6):
                put(_hat(0.022 + 0.004 * j, 0.012, seed=40 + j), t0 + 14 * s16 + j * s16 / 3, g)
        # 808
        put(_bass808(f_root, beat * 1.7, 0.2), t0, g)
        put(_bass808(f_root * 1.5, beat * 0.9, 0.16, glide_from=f_root), t0 + 10 * s16, g)
        # chords
        for n_ in ch:
            put(_keys(root * 2 ** ((rt + n_) / 12), bar * 0.95, 0.03), t0 + 0.02, g)
        # hook every other bar (and every bar after the payoff)
        if b % 2 == 1 or late:
            for k, n_ in enumerate(hook):
                put(pluck(root * 2 ** (n_ / 12), s16 * 1.8, 0.035), t0 + sw(2 * k), g)
        t0 += bar; b += 1
    out = out[:int(SR * total)]
    fade = np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0)) * np.minimum(1, np.arange(len(out)) / (SR * 0.05))
    out = out * fade
    return (out / max(1e-6, np.abs(out).max()) * 0.22).astype(np.float32)   # music peak well under the voice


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
        a = music(total, sum(D[:max(1, N - 6)]) + 0.5) * 0.9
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
