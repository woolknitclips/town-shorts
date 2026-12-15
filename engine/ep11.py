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

OUT = 'ep11'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time the noon bell rings, gravity clocks out.',
         'The mayor eats lunch in a seatbelt.',
         'The dog park becomes a dog sky.',
         'Today: a wedding. My cake. Nine tiers.',
         'My van died. Chat, I was cooked.',
         'So I called Juno. Fastest courier in town.',
         'Through the market. Over three lawns. Through a goat parade.',
         'Town hall in sight. Then the bell rang.',
         'The cake lifted off. Heading for space.',
         'Juno kicked off a lamppost and flew.',
         'Past a pigeon. Past the mayor, still seatbelted.',
         'She caught it at the top. Plus a thousand aura.',
         'Then gravity clocked back in.',
         'She landed. Not one sprinkle lost.',
         'The bride cried. The goat cried.',
         'Turns out the bell was on time. My watch is five minutes slow.']
N = len(LINES)
# word index where each extra shot of a line starts (EXCITING: fast cuts, up to 3 shots per line)
SPLIT = {0: [9], 1: [4], 2: [3], 3: [3], 4: [3], 5: [4], 6: [3, 6], 7: [4], 8: [4], 9: [5], 10: [3], 11: [6], 12: [2],
         13: [2], 14: [3], 15: [7]}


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
    return round((WT[i][SPLIT[i][part - 1]][1] - 0.05) * FPS) / FPS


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
VS = vc.VOX_SCALE
ME = dict(skin='#f0c8a8', shirt='#f4f4f0', pants='#2a2a30', hat='chef', hatcol='#ffffff', hair='#e9e7e3', glasses=True)
JUNO = dict(skin='#a8693f', shirt='#ffd23f', jacket='#ff4d4d', pants='#1f2a44', hat='cap', hatcol='#14b8a6', hair='#111111')
MAYOR = dict(skin='#f5cd8f', shirt='#ffffff', jacket='#1c1c1e', pants='#1c1c1e', hat='tophat', hatcol='#1c1c1e', hair='#9a9a9a')
BRIDE = dict(skin='#c98a5c', shirt='#ffffff', pants='#ffffff', hat='long', hair='#3b2414')
GROOM = dict(skin='#e9b98f', shirt='#ffffff', jacket='#2b3f5c', pants='#2b3f5c', hat='hair', hair='#6b4226')
CAKE_W, CAKE_P = '#fbf6ee', '#ffc8dc'


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def fwd(yaw):
    return np.array([-math.sin(yaw), 0.0, -math.cos(yaw)])


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def aura_glow(sc, p, t, r=0.6, n=10):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 1.5
        sc.ell((p[0] + r * math.cos(a), p[1] + 0.25 * math.sin(t * 3 + k), p[2] + r * 0.6 * math.sin(a)),
               (0.05, 0.05, 0.05), '#d9a6ff', yarn3d.EMIT)


def bob(t, k=0, a=0.08):
    return a * math.sin(t * 2.2 + k * 1.7)


def cake(sc, p, s=1.0, t=0.0, tilt=0.0):
    """nine-tier wedding cake (white / pink), sprinkles, gold star on top. p = bottom centre."""
    sc.push(p, rotm(0.3 * t, 0, tilt), s)
    y = 0.0
    for k in range(9):
        r = 0.34 - k * 0.028
        hh = 0.05
        col = CAKE_W if k % 2 == 0 else CAKE_P
        sc.cyl((0, y + hh, 0), r, hh, col, SMOOTH, round_=0.012)
        sc.cyl((0, y + 2 * hh - 0.005, 0), r + 0.006, 0.008, '#ffffff' if k % 2 else '#ff8fb8', SMOOTH, round_=0.006)
        for j in range(5):
            a = j * 1.26 + k
            sc.box((r * 0.98 * math.cos(a), y + hh, r * 0.98 * math.sin(a)), (0.012, 0.012, 0.012),
                   ['#ff3b3b', '#3f7fe0', '#2ecc71', '#ffd23f', '#b06cff'][(j + k) % 5], SMOOTH, round_=0.004)
        y += 2 * hh
    sc.ell((0, y + 0.07, 0), (0.06, 0.07, 0.03), GOLD, PLASTIC)
    sc.pop()


def cargo_bike(sc, pos, yaw, t, s=1.0, cake_on=True, spin=True):
    """cargo bike, front platform carries the cake. pos = ground under the pedals; rider faces yaw."""
    R = rotm(yaw, 0, 0)
    sc.push(pos, R, s)
    wr = 0.34
    for wz in (0.62, -1.05):                                  # rear / front wheel (forward is -z)
        sc.cyl((0, wr, wz), wr, 0.035, '#1c1c1e', SMOOTH, round_=0.03, R=rotm(0, 0, math.pi / 2))
        sc.cyl((0, wr, wz), wr * 0.72, 0.038, '#b0b0b8', SMOOTH, round_=0.01, R=rotm(0, 0, math.pi / 2))
        sc.cyl((0, wr, wz), wr * 0.6, 0.04, '#2a2a30', SMOOTH, round_=0.01, R=rotm(0, 0, math.pi / 2))
        a = t * 14 * spin
        for j in range(3):
            sc.box((0, wr, wz), (0.012, wr * 0.6, 0.012), '#d0d0d8', SMOOTH, round_=0.004, R=rotm(0, a + j * 1.05, 0))
    col = '#14b8a6'
    sc.cap((0, wr, 0.62), (0, 0.42, 0.0), 0.035, col, mat=SMOOTH)              # chain stay
    sc.cap((0, wr, 0.62), (0, 0.95, 0.35), 0.035, col, mat=SMOOTH)             # seat stay
    sc.cap((0, 0.42, 0.0), (0, 0.98, 0.33), 0.04, col, mat=SMOOTH)             # seat tube
    sc.cap((0, 0.42, 0.0), (0, 0.95, -0.42), 0.04, col, mat=SMOOTH)            # down tube
    sc.cap((0, 0.92, 0.3), (0, 0.98, -0.42), 0.035, col, mat=SMOOTH)           # top tube
    sc.cap((0, 0.95, -0.42), (0, 0.5, -0.62), 0.035, col, mat=SMOOTH)          # to the platform
    sc.cap((0, 0.95, -0.42), (0, 1.22, -0.4), 0.03, '#2a2a30', mat=SMOOTH)     # stem
    sc.cap((-0.3, 1.24, -0.38), (0.3, 1.24, -0.38), 0.025, '#2a2a30', mat=SMOOTH)   # handlebar
    sc.box((0, 1.04, 0.36), (0.07, 0.03, 0.14), '#1c1c1e', SMOOTH, round_=0.02)  # saddle
    sc.box((0, 0.48, -0.9), (0.33, 0.03, 0.32), '#8a5a33', SMOOTH, round_=0.01)   # cargo platform
    for sx in (-0.33, 0.33):
        sc.box((sx, 0.6, -0.9), (0.015, 0.12, 0.32), '#2a2a30', SMOOTH, round_=0.005)
    sc.cap((0, wr, -1.05), (0, 0.5, -0.62), 0.03, '#2a2a30', mat=SMOOTH)        # fork
    a = t * 9 * spin
    for sg in (1, -1):                                                         # pedals
        q = (sg * 0.13, 0.42 + 0.16 * math.sin(a + (sg > 0) * math.pi), 0.16 * math.cos(a + (sg > 0) * math.pi))
        sc.box(q, (0.06, 0.015, 0.05), '#2a2a30', SMOOTH, round_=0.01)
    sc.pop()
    if cake_on:
        cp = np.array(pos) + R @ np.array([0, 0.51, -0.9]) * s
        cake(sc, tuple(cp), 0.8 * s, 0.0)


def juno(sc, pos, s=0.85, yaw=0.0, t=0.0, bag=True, **kw):
    kk = dict(JUNO); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    if bag:                                                                    # courier bag on the back
        f = fwd(yaw)
        c = np.array(pos) + np.array([0, 1.45 * s, 0]) - f * 0.36 * s
        sc.box(tuple(c), (0.26 * s, 0.22 * s, 0.1 * s), '#ffd23f', SMOOTH, round_=0.04, R=rotm(yaw, 0, 0))
    return a


def ride(sc, x, z, yaw, t, y=0.0, s=0.85, cake_on=True, mood='smug', look=(0, 0), talk=0.0, pedal=True, **kw):
    """Juno standing on the pedals of the cargo bike."""
    cargo_bike(sc, (x, y, z), yaw, t, 1.0, cake_on, spin=pedal)
    f = fwd(yaw)
    p = np.array([x, y + 0.34, z]) + f * 0.05
    return juno(sc, tuple(p), s, yaw, t, mood=mood, hold=0.85, arm=0.15, arm2=0.15, walk=t * 9 if pedal else 0,
                swing=0.35 if pedal else 0, look=look, talk=talk, **kw)


def me(sc, pos, s=0.92, yaw=0.0, **kw):
    kk = dict(ME); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    f = fwd(yaw)
    c = np.array(pos) + np.array([0, 1.05 * s, 0]) + f * 0.25 * s                 # apron
    sc.box(tuple(c), (0.4 * s, 0.42 * s, 0.01), '#f8e7c8', SMOOTH, round_=0.01, R=rotm(yaw, 0, 0))
    return a


def mayor(sc, pos, s=0.9, yaw=0.0, belt=True, **kw):
    kk = dict(MAYOR); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    f = fwd(yaw)
    R = rotm(yaw, 0, 0)
    sash = np.array(pos) + R @ np.array([0, 1.33 * s, -0.24 * s])
    if belt:                                                                   # seatbelt across the chest
        sc.box(tuple(sash + R @ np.array([0, 0, -0.01])), (0.09 * s, 0.62 * s, 0.015), '#8a8f9c', SMOOTH, round_=0.005, R=R @ rotm(0, 0, 0.75))
        sc.box(tuple(sash + R @ np.array([0.0, -0.05, -0.015]) * s), (0.12 * s, 0.09 * s, 0.02), '#e8e8f0', PLASTIC,
               round_=0.01, R=R)
    return a


def chair(sc, x, y, z, yaw=0.0, col='#c0392b'):
    sc.push((x, y, z), rotm(yaw, 0, 0), 1.0)
    sc.box((0, 0.52, 0), (0.3, 0.04, 0.28), col, SMOOTH, round_=0.02)
    sc.box((0, 0.95, 0.27), (0.3, 0.4, 0.035), col, SMOOTH, round_=0.02)
    for sx in (-0.25, 0.25):
        for sz in (-0.22, 0.22):
            sc.box((sx, 0.25, sz), (0.025, 0.25, 0.025), '#2a2a30', SMOOTH, round_=0.01)
    sc.pop()


def seated_mayor(sc, x, y, z, yaw, t, s=0.85, **kw):
    """mayor strapped into his café chair (seat at y + 0.56)."""
    chair(sc, x, y, z, yaw, '#c0392b')
    f = fwd(yaw)
    p = np.array([x, y + 0.56 - 3 * 0.23 * s + 0.02, z]) - f * 0.05
    a = mayor(sc, tuple(p), s, yaw, sit=True, **kw)
    sc.box((x, y + 0.56 + 0.28, z + 0.29 * math.cos(yaw)), (0.04, 0.3, 0.02), '#3a3a40', SMOOTH, round_=0.005)
    return a


def sandwich(sc, p, s=1.0, t=0.0):
    sc.push(p, rotm(t * 0.8, 0.2, 0.1), s)
    sc.box((0, 0, 0), (0.16, 0.025, 0.11), '#e8c27a', SMOOTH, round_=0.02)
    sc.box((0, 0.03, 0), (0.17, 0.012, 0.12), '#5fbf4a', SMOOTH, round_=0.01)
    sc.box((0, 0.05, 0), (0.16, 0.015, 0.11), '#e8604a', SMOOTH, round_=0.01)
    sc.box((0, 0.08, 0), (0.16, 0.025, 0.11), '#e8c27a', SMOOTH, round_=0.02)
    sc.pop()


def cafe_table(sc, x, z, t, floating=0.0):
    sc.cyl((x, 0.38, z), 0.05, 0.36, '#2a2a30', SMOOTH, round_=0.01)
    sc.cyl((x, 0.76, z), 0.5, 0.03, '#f4f1ea', SMOOTH, round_=0.02)
    sc.cyl((x - 0.15, 0.8 + floating * 0.7 + bob(t, 1, 0.04) * floating, z - 0.1), 0.18, 0.01, '#ffffff', SMOOTH, round_=0.005)
    sc.cyl((x + 0.25, 0.86 + floating * 1.0 + bob(t, 2, 0.05) * floating, z), 0.06, 0.07, '#e8322b', SMOOTH, round_=0.01,
           R=rotm(0, 0.6 * floating * math.sin(t), 0.5 * floating))


def clock_face(sc, c, r, hour=12.0, minute=0.0, R=None):
    R = np.eye(3) if R is None else R
    sc.push(c, R, 1.0)
    sc.cyl((0, 0, 0), r, 0.04, '#fffdf4', SMOOTH, round_=0.02, R=rotm(0, math.pi / 2, 0))
    sc.cyl((0, 0, 0.01), r * 1.1, 0.03, GOLD, PLASTIC, round_=0.02, R=rotm(0, math.pi / 2, 0))
    for k in range(12):
        a = k / 12 * 2 * math.pi
        sc.box((r * 0.82 * math.sin(a), r * 0.82 * math.cos(a), -0.05), (0.025 * r, 0.07 * r, 0.01), '#1c1c1e', SMOOTH,
               round_=0.003, R=rotm(0, 0, -a))
    for ang, L, w in ((-(hour % 12 + minute / 60) / 12 * 2 * math.pi, 0.5, 0.05), (-minute / 60 * 2 * math.pi, 0.78, 0.035)):
        sc.push((0, 0, -0.06), rotm(0, 0, ang), 1.0)
        sc.box((0, r * L / 2, 0), (w * r, r * L / 2, 0.01), '#1c1c1e', SMOOTH, round_=0.005)
        sc.pop()
    sc.ell((0, 0, -0.07), (0.05 * r, 0.05 * r, 0.02), '#1c1c1e', SMOOTH)
    sc.pop()


def town_hall(sc, t, minute=0.0, ring=0.0, deco=False):
    """big civic building behind the plaza with a clock tower and a swinging bell. Front face at z = 5.0."""
    z0 = 6.4
    V(sc, (0, 1.9, z0), (8.0, 3.8, 2.8), '#f1e6cf', 'clean')
    V(sc, (0, 3.95, z0), (8.4, 0.3, 3.0), '#d9c9a8', 'clean')
    V(sc, (0, 4.4, z0 - 0.4), (7.6, 0.6, 2.0), '#e8dcc0', 'clean')
    for x in (-3.1, -2.1, -1.1, 1.1, 2.1, 3.1):                                # columns
        sc.cyl((x, 1.95, 4.75), 0.2, 1.75, '#ffffff', SMOOTH, round_=0.05)
        V(sc, (x, 3.72, 4.75), (0.55, 0.16, 0.55), '#ffffff', 'clean')
    V(sc, (0, 3.55, 4.75), (6.4, 0.25, 0.6), '#ffffff', 'clean')
    label(sc, (0, 3.55, 4.43), 'TOWN HALL', 0.32, (0.25, 0.2, 0.15))
    for k in range(3):                                                         # steps (top at y 0.40, z 4.5..5.0)
        zf = 4.0 + 0.25 * k
        V(sc, (0, (0.16 + 0.12 * k) / 2, (zf + 5.0) / 2), (7.0 - 0.3 * k, 0.16 + 0.12 * k, 5.0 - zf), '#e2dccf', 'clean')
    V(sc, (0, 1.2, 5.02), (1.6, 2.4, 0.1), '#7a4a2a', 'plank')                 # door
    for x in (-3.4, 3.4):                                                      # windows
        for y in (1.2, 2.7):
            V(sc, (x, y, 5.0), (0.7, 0.9, 0.06), '#8fc3e6', 'clean')
    # clock tower
    V(sc, (0, 6.6, z0), (2.2, 4.0, 2.2), '#e8dcc0', 'clean')
    V(sc, (0, 8.75, z0), (2.5, 0.3, 2.5), '#d9c9a8', 'clean')
    clock_face(sc, (0, 7.1, z0 - 1.14), 0.82, 12 if minute >= 0 else 11, minute % 60)
    for sx in (-0.85, 0.85):                                                   # open belfry: four pillars
        for sz in (-0.85, 0.85):
            V(sc, (sx, 9.95, z0 + sz), (0.3, 2.1, 0.3), '#e8dcc0', 'clean')
    sw = ring * 0.55 * math.sin(t * 7)
    sc.push((0, 10.75, z0), rotm(0, 0, sw), 1.0)
    sc.cap((0, 0, 0), (0, -0.25, 0), 0.03, '#5a4a3a', mat=SMOOTH)
    sc.ell((0, -0.55, 0), (0.42, 0.42, 0.42), GOLD, PLASTIC)
    sc.cyl((0, -0.82, 0), 0.46, 0.06, GOLD2, PLASTIC, round_=0.04)
    sc.ell((0, -0.95, 0), (0.08, 0.08, 0.08), '#5a4a3a', SMOOTH)
    sc.pop()
    for k in range(4):                                                         # roof
        V(sc, (0, 11.05 + 0.32 * k, z0), (2.3 - 0.55 * k, 0.32, 2.3 - 0.55 * k), '#3f6fb0', 'clean')
    V(sc, (0, 12.5, z0), (0.08, 0.6, 0.08), GOLD, 'metal')
    if deco:
        for k, x in enumerate((-3.4, -2.9, 2.9, 3.4)):                         # balloons
            balloon(sc, x, 2.8 + 0.3 * (k % 2), 4.5, ['#ffffff', '#ff8fd1', '#ffffff', '#ff8fd1'][k], t, k)
        for k in range(9):                                                     # flower arch
            a = math.pi * k / 8
            sc.ell((1.3 * math.cos(a), 0.4 + 2.4 * math.sin(a) ** 0.8, 4.1), (0.2, 0.2, 0.2),
                   ['#ffffff', '#ff8fd1', '#ffd6e0'][k % 3], SMOOTH)


def clear_lawn(sc, xr=(-4.0, 4.0), zr=(3.25, 4.15)):
    """remove the tree-lawn trees / lamps (z ~ 3.7) in front of a building so they don't block the view."""
    sc.p = [q for q in sc.p if not (xr[0] < q[4][0] < xr[1] and zr[0] < q[4][2] < zr[1] and q[4][1] > 0.14)]


def plaza(sc, t, seed, minute=0.0, ring=0.0, deco=False, cars=False):
    suburb(sc, t, seed, plaza=True)
    clear_lawn(sc, (-4.6, 4.6))
    town_life(sc, t, seed, cars=cars, kids=True)
    town_hall(sc, t, minute, ring, deco)


def floaters(sc, t, seed, n=8, xr=(-5, 5), zr=(0.0, 3.5), y0=0.6, y1=3.5, dogs=True, avoid=None):
    """townspeople (and pets) drifting up off the plaza, arms flailing, calm faces."""
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, z = rng.uniform(*xr), rng.uniform(*zr)
        y = rng.uniform(y0, y1) + bob(t, k, 0.15) + 0.25 * t
        if avoid is not None and abs(x - avoid[0]) < avoid[1]:
            continue
        sp = rng.uniform(-0.5, 0.5)
        sc.push((x, y, z), rotm(sp, 0.2 * math.sin(t + k), 0.3 * math.sin(t * 0.7 + k)), 1.0)
        noob(sc, (0, 0, 0), 0.8, 0.0, mood=['smile', 'flat', 'smug', 'shock'][k % 4], arm=1.2 + 0.4 * math.sin(t * 4 + k),
             arm2=1.4 + 0.4 * math.sin(t * 4.4 + k), walk=t * 3 + k, swing=0.6, look=(0, -0.3), **rperson(rng))
        sc.pop()
        if dogs and k % 3 == 1:
            vc.dog(sc, (x + 0.9, y + 0.3, z - 0.2), 0.55, 0.5 * math.sin(t + k), fur=['#c98a4b', '#f2f2f2', '#3b2a20'][k % 3], t=t,
                   walk=t * 10, swing=1.0)


def market(sc, t, seed):
    suburb(sc, t, seed, plaza=True)
    clear_lawn(sc, (-9, 9))
    town_life(sc, t, seed, cars=False, kids=False)
    rng = np.random.default_rng(seed)
    cols = ['#ff4d4d', '#3f7fe0', '#2ecc71', '#ffd23f', '#ff8fd1']
    for k, x in enumerate(np.arange(-8, 9, 2.6)):
        for z, face in ((4.6, -1),):
            c = cols[(k + (z > 0)) % 5]
            V(sc, (x, 0.55, z), (2.0, 0.9, 0.8), '#b07a4a', 'plank')                    # counter
            for j in range(4):                                                         # produce
                sc.ell((x - 0.7 + j * 0.46, 1.08, z + face * 0.1), (0.2, 0.12, 0.2),
                       ['#e8322b', '#ffb02e', '#7ac74f', '#ffd23f'][(j + k) % 4], SMOOTH)
            for sx in (-0.95, 0.95):
                V(sc, (x + sx, 1.4, z + face * 0.25), (0.08, 2.0, 0.08), '#5a3a22', 'plank')
            for j in range(5):                                                         # striped awning
                V(sc, (x - 0.8 + j * 0.4, 2.45, z), (0.4, 0.08, 1.1), [c, '#ffffff'][j % 2], 'clean',
                  R=rotm(0, -face * 0.2, 0))
            if z > 0:
                noob(sc, (x, 0.12, z + 0.75), 0.8, 0.0, mood='shock' if k % 2 else 'smile', arm=0.1,
                     arm2=2.0 + 0.3 * math.sin(t * 8 + k) if k % 3 == 0 else 0.2, look=(-0.6, 0), **rperson(rng))
    for sx in (-1.2, 7.0):                                                               # banner poles
        V(sc, (sx - 2.2, 2.0, -1.45), (0.1, 3.8, 0.1), '#5a3a22', 'plank')
    sc.box((0.5, 3.45, -1.45), (2.7, 0.3, 0.03), '#ffd23f', SMOOTH, round_=0.02)
    label(sc, (0.5, 3.45, -1.49), 'MARKET DAY', 0.34, (0.6, 0.15, 0.1))


def goat(sc, pos, s=0.7, yaw=0.0, t=0.0, hat=None, walk=True, cry=False, look=(0, 0)):
    rbxcast.quad(sc, pos, s, yaw, 'cow', '#ece6da', '#f4f1ea', '#d9cfc0', 0.0, look, t, walk=t * 8 if walk else 0,
         swing=0.6 if walk else 0, spots=None)
    R = rotm(yaw, 0, 0)
    hy, hz = 0.99, -0.415
    beard = np.array(pos) + R @ np.array([0, hy - 0.3, hz - 0.18]) * s
    sc.ell(tuple(beard), (0.05 * s, 0.11 * s, 0.05 * s), '#d9cfc0', SMOOTH)
    if hat:
        hp = np.array(pos) + R @ np.array([0, hy + 0.32, hz + 0.05]) * s
        sc.cap(tuple(hp), tuple(hp + np.array([0, 0.3 * s, 0])), 0.11 * s, hat, 0.01, mat=SMOOTH)
        sc.ell(tuple(hp + np.array([0, 0.32 * s, 0])), (0.04 * s,) * 3, '#ffffff', SMOOTH)
    if cry:
        for sx in (-1, 1):
            for j in range(2):
                ph = (t * 1.6 + j * 0.5 + (sx > 0) * 0.25) % 1.0
                q = np.array(pos) + R @ np.array([sx * 0.13, hy + 0.0 - ph * 0.4, hz - 0.24]) * s
                sc.ell(tuple(q), (0.03 * s, 0.045 * s, 0.03 * s), '#7fd0ff', EMIT)


def tears(sc, a, s, yaw, t):
    head = np.array(a['head'])
    R = rotm(yaw, 0, 0)
    for sx in (-1, 1):
        for j in range(2):
            ph = (t * 1.8 + j * 0.5 + (sx > 0) * 0.3) % 1.0
            q = head + R @ np.array([sx * 0.1, -0.03 - ph * 0.35, -0.27]) * s
            sc.ell(tuple(q), (0.028 * s, 0.04 * s, 0.02 * s), '#7fd0ff', EMIT)


def veil(sc, a, s, yaw):
    head = np.array(a['head'])
    sc.box(tuple(head + rotm(yaw, 0, 0) @ np.array([0, -0.1, 0.27]) * s), (0.3 * s, 0.5 * s, 0.02 * s), '#f4f6ff', SMOOTH,
           round_=0.04, R=rotm(yaw, 0.15, 0))


def puffs(sc, p, t, n=5, col='#9a9aa2', rise=1.0, s=1.0):
    for k in range(n):
        ph = (t * 0.7 + k / n) % 1.0
        sc.ell((p[0] + 0.15 * math.sin(k * 2.1) + 0.3 * ph * math.sin(k), p[1] + ph * rise, p[2]),
               ((0.12 + 0.2 * ph) * s,) * 3, col, SMOOTH)


def van(sc, x, z, t, broken=True):
    sc.push((x, 0, z), None, 1.0)
    V(sc, (-0.3, 1.05, 0), (2.4, 1.5, 1.4), '#f4f4f0', 'clean')
    V(sc, (1.25, 0.8, 0), (0.8, 1.0, 1.38), '#f4f4f0', 'clean')
    V(sc, (1.2, 1.2, 0), (0.6, 0.45, 1.4), '#8fc3e6', 'clean')
    V(sc, (-0.3, 0.95, -0.71), (2.2, 0.14, 0.01), '#ff8fd1')
    label(sc, tuple(sc._w((-0.3, 1.4, -0.72))), 'CAKES', 0.3, (0.85, 0.25, 0.45))
    for wx in (-1.0, 1.1):
        for sz in (-0.72, 0.72):
            V(sc, (wx, 0.3, sz), (0.6, 0.6, 0.12), '#1c1c1e', 'ribs')
    if broken:
        sc.box((1.85, 1.45, 0), (0.42, 0.03, 0.66), '#f4f4f0', SMOOTH, round_=0.01, R=rotm(0, 0, 1.1))   # hood up
        puffs(sc, (1.9, 1.3, 0), t, 6, '#8a8a92', 1.6, 1.2)
    sc.pop()


def bakery_front(sc, t, seed):
    suburb(sc, t, seed)
    clear_lawn(sc, (-4.0, 4.0))
    town_life(sc, t, seed, cars=False, kids=False)
    V(sc, (0, 1.7, 5.2), (5.0, 3.4, 0.6), '#e8a0a8', 'clean')
    V(sc, (0, 1.2, 4.88), (1.0, 2.0, 0.05), '#7a4a2a', 'plank')
    for x in (-1.6, 1.6):
        V(sc, (x, 1.4, 4.88), (1.3, 1.1, 0.05), '#cfe8f5', 'clean')
        for k in range(3):
            sc.cyl((x - 0.4 + 0.4 * k, 1.0, 4.82), 0.13, 0.08 + 0.04 * k, [CAKE_W, CAKE_P, '#e8c27a'][k], SMOOTH, round_=0.02)
    for j in range(10):
        V(sc, (-2.25 + j * 0.5, 2.55, 4.6), (0.5, 0.1, 0.7), ['#ff8fd1', '#ffffff'][j % 2], 'clean', R=rotm(0, 0.25, 0))
    signboard(sc, (0, 3.05, 4.85), 1.6, 0.3, '#ffffff', 'BAKERY', (0.85, 0.25, 0.45), 0.42)


def bakery_in(sc, t):
    room(sc, '#f6d7b0', '#cfb08a')
    signboard(sc, (0, 3.4, 2.86), 1.5, 0.33, '#c0392b', 'BAKERY', (1, 0.95, 0.85), 0.4)
    for k in range(3):
        V(sc, (0, 1.6 + 0.55 * k, 2.75), (5.0, 0.06, 0.4), '#8a5a33', 'plank')
        for j in range(9):
            V(sc, (-2.2 + j * 0.55, 1.75 + 0.55 * k, 2.72), (0.42, 0.2, 0.26), ['#d8a05a', '#c47a3a', '#e8c27a'][(j + k) % 3])
    V(sc, (0, 0.5, 1.4), (4.4, 1.0, 0.7), '#e8e0cc', 'tiles')
    V(sc, (0, 1.02, 1.4), (4.5, 0.06, 0.8), '#8a5a33', 'plank')
    vc.cat(sc, (-2.4, 1.05, 1.5), 0.8, 0.4, fur='#ff9a3c', t=t, lid=0.4 + 0.3 * math.sin(t * 2))


def dog_park(sc, t, seed, sky=False):
    suburb(sc, t, seed)
    clear_lawn(sc, (-6, 6))
    clear_lawn(sc, (-6, 6), (5.0, 7.4))
    town_life(sc, t, seed, cars=True, kids=False)
    V(sc, (0, 0.13, 6.0), (10, 0.02, 3.0), '#5cc04a', 'fur')
    for x in np.arange(-5, 5.1, 0.5):                                          # fence
        V(sc, (x, 0.6, 4.55), (0.08, 0.9, 0.06), '#ffffff', 'clean')
    V(sc, (0, 0.9, 4.55), (10, 0.08, 0.05), '#ffffff', 'clean')
    signboard(sc, (-1.3, 1.15, 4.5), 0.55, 0.17, '#2e7d32', 'DOG PARK', (1, 1, 1), 0.2)
    cols = ['#c98a4b', '#f2f2f2', '#3b2a20', '#d9b27c', '#ffb02e']
    for k in range(6):
        x = -3.5 + k * 1.4
        if sky:
            y = 1.2 + 0.9 * (k % 3) + bob(t, k, 0.25) + 0.3 * t
            vc.dog(sc, (x, y, 5.6 + 0.4 * (k % 2)), 0.6, 0.4 * math.sin(t + k), fur=cols[k % 5], t=t, walk=t * 11, swing=1.0,
                   mood='smile')
        else:
            xx = x + 0.6 * math.sin(t * 2 + k)
            vc.dog(sc, (xx, 0.14 + abs(math.sin(t * 7 + k)) * 0.15, 5.6 + 0.4 * (k % 2)), 0.6, -math.pi / 2 * (1 if k % 2 else -1),
                   fur=cols[k % 5], t=t, walk=t * 11, swing=1.0)


def fence_jump(sc, x, z):
    for k in range(7):
        V(sc, (x, 0.45, z - 0.9 + k * 0.3), (0.07, 0.8, 0.12), '#ffffff', 'clean')
        V(sc, (x, 0.88, z - 0.9 + k * 0.3), (0.05, 0.06, 0.08), '#ffffff', 'clean')
    V(sc, (x, 0.6, z), (0.05, 0.07, 2.0), '#ffffff', 'clean')


def clouds(sc, t, seed, n=6, xr=(-8, 8), y=(10, 16), zr=(4, 12)):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, yy, z = rng.uniform(*xr) + 0.2 * t, rng.uniform(*y), rng.uniform(*zr)
        for j in range(4):
            sc.ell((x + (j - 1.5) * 0.7, yy + 0.25 * (j % 2), z), (0.7, 0.45, 0.55), '#ffffff', SMOOTH)


def watch(sc, c, s=1.0, R=None):
    R = np.eye(3) if R is None else R
    sc.push(c, R, s)
    sc.cap((-0.9, -0.5, 0.15), (0.0, 0.0, 0.1), 0.2, ME['skin'], mat=SMOOTH)    # wrist
    sc.box((0.0, 0.0, 0.1), (0.24, 0.22, 0.21), '#6b4226', SMOOTH, round_=0.05, R=rotm(0, 0, 0.5))   # strap
    clock_face(sc, (0.0, 0.0, -0.13), 0.22, 11, 55)
    sc.pop()


def guests(sc, t, seed, xs, z=2.6, cheer=True, s=0.82):
    rng = np.random.default_rng(seed)
    for k, x in enumerate(xs):
        p = rperson(rng)
        noob(sc, (x, 0.12, z + 0.35 * (k % 2)), s, 0.15 * math.sin(k), mood='smile' if cheer else 'shock',
             pose='cheer' if (cheer and k % 2 == 0) else None, arm=0.1, arm2=2.2 + 0.3 * math.sin(t * 9 + k) if cheer else 0.2,
             look=(0, 0.3), **p)


# ---------------------------------------------------------------- shots
TINT = {}
NIGHT = (0.42, 0.48, 0.82)


def build_shot(i, part, dur):
    off = shot_off(i, part)

    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        tl = t + off
        if (i, part) == (0, 0):                                   # island -> plaza, the clock tower near noon
            plaza(sc, t, 0, minute=59, cars=True); crowd(sc, t, 1, n=22, xr=(-8, 8), pets=0.6, far=4.6, avoid=(-0.6, 2.4, 0))
            me(sc, (-1.2, 0.12, -1.9), 0.92, 0.3, mood='smile', look=(0.4, 0.5), talk=speak(t), arm=0.1, arm2=0.2)
            noob(sc, (0.6, 0.12, -1.8), 0.85, -0.3, mood='flat', look=(-0.3, 0.6), arm=0.1, arm2=0.1, pose='point', **CAST_GIRL)
            return (sc,) + zoom_in(t, dur, (-0.2, 2.6, -7.2), (-0.1, 2.4, -1.9))
        if (i, part) == (0, 1):                                   # noon: everybody lifts off
            plaza(sc, t, 2, minute=0, ring=1.0)
            floaters(sc, t, 3, n=10, xr=(-3.0, 3.0), zr=(-1.0, 2.0), y0=1.2, y1=3.2)
            sc.push((2.4, 1.0 + 0.3 * t, -1.6), rotm(0.3, 0.2, 0.25), 1.0); bench(sc, 0, 0); sc.pop()
            return (sc,) + swoop((0.0, 0.9, -5.4), (0.6, 1.1, -5.0), (0.0, 2.4, 0.5), (0.0, 3.0, 1.0), t, dur, 58, 0.01)
        if (i, part) == (1, 0):                                   # the mayor eats lunch
            plaza(sc, t, 4); crowd(sc, t, 5, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            cafe_table(sc, 0.0, -1.55, t)
            a = seated_mayor(sc, 0.0, 0.12, -0.6, 0.0, t, 0.85, mood='smug', look=(0, 0.1), arm=0.1, arm2=0.9, hold=0.6,
                             talk=0.0, belt=False)
            h = a['hand1']; sandwich(sc, (h[0], h[1] + 0.05, h[2] - 0.05), 1.0, 0)
            return (sc,) + cam((-0.9, 2.0, -5.6), (0.0, 1.3, -0.8), t, dur, 0.2, 0.006, 46)
        if (i, part) == (1, 1):                                   # ... in a seatbelt (noon, his plate floats)
            plaza(sc, t, 4, minute=0); crowd(sc, t, 5, n=8, xr=(-7, 7), pets=0.3, near=1.5)
            floaters(sc, t, 6, n=5, xr=(-4, 4), zr=(1.5, 3.5), y0=1.0, y1=3.0, dogs=False, avoid=(0, 1.6))
            cafe_table(sc, 0.0, -1.55, t, floating=min(1, t / 0.6))
            a = seated_mayor(sc, 0.0, 0.12 + 0.03 * math.sin(t * 6), -0.6, 0.0, t, 0.85, mood='flat', lid=0.35,
                             look=(0, -0.2), arm=0.1, arm2=0.5, hold=0.1)
            h = a['hand1']; sandwich(sc, (h[0], h[1] + 0.12 + 0.5 * min(1, t / 0.8), h[2] - 0.05), 1.0, t)
            label(sc, (0.6, 2.6, -0.6), 'noted.', 0.17, kind='bubble')
            return (sc,) + cam((0.3, 2.0, -5.2), (0.0, 1.4, -0.6), t, dur, 0.22, 0.005, 44)
        if (i, part) == (2, 0):                                   # dog park
            dog_park(sc, t, 7)
            rng = np.random.default_rng(8)
            for k, x in enumerate((-2.2, 2.4)):
                noob(sc, (x, 0.13, 6.6), 0.8, 0.4 * (1 if x < 0 else -1), mood='smile', arm=0.1, arm2=2.2 + 0.3 * math.sin(t * 8 + k),
                     look=(0.3, 0), **rperson(rng))
            return (sc,) + cam((0.3, 2.3, 1.4), (0.0, 0.6, 6.0), t, dur, 0.15, 0.008, 50)
        if (i, part) == (2, 1):                                   # ... becomes a dog sky (owners hold leashes like balloons)
            dog_park(sc, t, 7, sky=True)
            rng = np.random.default_rng(9)
            for k, x in enumerate((-0.9, 0.9)):
                a = noob(sc, (x, 0.12, 4.0), 0.85, math.pi * 0.0, mood='flat', arm=0.1, arm2=2.4, look=(0.0, 0.8), **rperson(rng))
                h = a['hand1']
                dy = 2.2 + bob(t, k, 0.2)
                sc.cap(h, (h[0] + 0.3, h[1] + dy, h[2] + 0.4), 0.012, '#e8322b', mat=SMOOTH)
                vc.dog(sc, (h[0] + 0.3, h[1] + dy - 0.1, h[2] + 0.4), 0.55, 0.3, fur=['#ffb02e', '#f2f2f2'][k], t=t, walk=t * 12,
                       swing=1.0, mood='smile')
            label(sc, (0.9, 2.3, 4.0), "he's thriving", 0.17, kind='bubble')
            return (sc,) + swoop((0.0, 1.6, -2.4), (0.0, 1.4, -2.0), (0.0, 1.9, 5.0), (0.0, 2.8, 5.0), t, dur, 52, 0.008)
        if (i, part) == (3, 0):                                   # wedding at the town hall
            plaza(sc, t, 10, minute=40, deco=True)
            a = noob(sc, (-0.6, 0.40, 4.65), 0.85, 0.0, mood='smile', look=(0.5, 0.1), arm=0.1, arm2=0.1, **BRIDE); veil(sc, a, 0.85, 0)
            noob(sc, (0.6, 0.40, 4.65), 0.88, 0.0, mood='smile', look=(-0.5, 0.1), arm=0.1, arm2=0.1, **GROOM)
            guests(sc, t, 11, (-3.2, -2.0, 2.0, 3.2), z=2.4, cheer=False)
            goat(sc, (3.8, 0.12, 2.6), 0.6, -0.4, t, hat='#ff8fd1', walk=False)
            confetti(sc, t, 30, (-3, 3), (2, 4.5), 4.0)
            return (sc,) + zoom_in(t, dur, (0.0, 2.4, -3.0), (0.0, 1.8, 4.0))
        if (i, part) == (3, 1):                                   # my cake. nine tiers. (low angle, proud)
            bakery_in(sc, t)
            sc.cyl((0.6, 1.2, 1.4), 0.4, 0.15, '#ffffff', SMOOTH, round_=0.02)
            cake(sc, (0.6, 1.35, 1.4), 1.15, 0.0)
            me(sc, (-0.55, 0.0, 1.1), 0.95, 0.3, mood='smug', look=(0.6, 0.4), pose='point')
            sparkle(sc, (0.6, 2.8, 1.2), t, 7, 0.4, 1.0)
            return (sc,) + cam((-0.1, 1.1, -3.0), (0.0, 2.0, 1.2), t, dur, 0.18, 0.005, 50)
        if (i, part) == (4, 0):                                   # my van died
            bakery_front(sc, t, 12); crowd(sc, t, 13, n=8, xr=(-7, 7), pets=0.5, near=3.0, avoid=(-1.5, 1.5, 5))
            van(sc, 2.3, LANES[1] + 0.3, t)
            me(sc, (-0.6, 0.12, 4.25), 0.92, 0.3, mood='sad', look=(0.6, 0), pose='facepalm' if t > 0.4 else 'shrug')
            return (sc,) + cam((0.0, 2.0, -3.6), (0.2, 1.3, 3.4), t, dur, 0.18, 0.008, 50)
        if (i, part) == (4, 1):                                   # chat, I was cooked
            bakery_front(sc, t, 12)
            van(sc, 1.5, LANES[1] + 0.3, t)
            me(sc, (-0.6, 0.12, 4.0), 0.92, 0.1, mood='shock', look=(0, 0.2), talk=speak(t))
            return (sc,) + cam((-0.5, 2.25, 1.8), (-0.6, 2.0, 4.0), t, dur, 0.3, 0.012, 46)
        if (i, part) == (5, 0):                                   # so I called Juno
            bakery_front(sc, t, 14)
            a = me(sc, (-0.6, 0.12, 4.0), 0.92, 0.1, mood='smug', look=(0.3, -0.3), arm=0.1, arm2=1.1, hold=0.9, talk=speak(t))
            h = a['hand1']; phone(sc, (h[0], h[1] + 0.12, h[2] - 0.1), 0.1, 1.5, 0.9)
            van(sc, 1.5, LANES[1] + 0.3, t, broken=True)
            label(sc, (0.1, 2.75, 4.0), 'JUNO. URGENT.', 0.17, kind='bubble')
            return (sc,) + cam((0.4, 2.1, 1.6), (-0.5, 1.9, 4.0), t, dur, 0.2, 0.006, 46)
        if (i, part) == (5, 1):                                   # fastest courier in town: skids in, low angle
            bakery_front(sc, t, 14); crowd(sc, t, 15, n=8, xr=(-7, 7), pets=0.4, near=3.0, avoid=(0, 2.5, 5))
            x = -3.0 + 3.0 * min(1, (t / 0.6)) ** 0.5
            ride(sc, x, LANES[0] + 0.4, -math.pi / 2, t, mood='smug', look=(0.6, 0.1), pedal=t < 0.6)
            puffs(sc, (x - 0.6, 0.1, LANES[0] + 0.4), t, 4, '#e8e0d0', 0.5, 0.8) if t < 1.0 else None
            return (sc,) + cam((2.6, 1.1, -4.2), (-0.6, 1.4, 0.2), t, dur, 0.15, 0.01, 50)
        if (i, part) == (6, 0):                                   # through the market (camera tracks ahead)
            x = -4.0 + 4.5 * u
            market(sc, t, 16)
            ride(sc, x, LANES[0] + 0.4, -math.pi / 2, t, mood='smug', look=(0.4, 0))
            return (sc,) + swoop((x + 3.4, 1.7, -3.2), (x + 2.8, 2.0, -3.8), (x, 1.3, 0.1), (x, 1.3, 0.1), t, dur, 52, 0.012)
        if (i, part) == (6, 1):                                   # over three lawns (airborne over a fence)
            suburb(sc, t, 18); clear_lawn(sc, (-6, 6)); town_life(sc, t, 18, cars=False, kids=True)
            fence_jump(sc, 0.0, 6.0)
            x = -2.4 + 4.8 * u
            y = max(0.0, 1.4 * (1 - ((x) / 2.0) ** 2)) + 0.13
            ride(sc, x, 6.0, -math.pi / 2, t, y=y, mood='smug', look=(0.3, -0.2), pedal=False)
            noob(sc, (2.2, 0.13, 6.9), 0.7, -0.6, mood='shock', pose='cheer', **CAST_KID)
            vc.dog(sc, (-2.6, 0.13, 6.6), 0.6, -0.8, fur='#d9b27c', t=t, walk=t * 10, swing=1.0)
            return (sc,) + cam((0.5 * x, 2.3, -0.8), (0.5 * x, 2.0, 6.0), t, dur, 0.1, 0.012, 54)
        if (i, part) == (6, 2):                                   # through a goat parade
            suburb(sc, t, 19, plaza=True); town_life(sc, t, 19, cars=False, kids=False)
            crowd(sc, t, 20, n=14, xr=(-8, 8), pets=0.3, near=3.5, cheer=True, walking=False)
            hats = ['#ff4d4d', '#3f7fe0', '#ffd23f', '#2ecc71', '#b06cff', '#ff8fd1']
            for k in range(6):
                gx = 3.5 - k * 1.3 - 0.6 * t
                goat(sc, (gx, 0.05, 0.1 + 2.1 * (k % 2)), 0.6, math.pi / 2, t + k, hat=hats[k], look=(0.6, 0) if k == 2 else (0, 0))
            for sx in (-1.4, 1.4):
                noob(sc, (sx + 5.5 - 0.6 * t, 0.02, LANES[1] + 1.0), 0.8, math.pi / 2, mood='smile', arm=0.1, arm2=2.4,
                     walk=t * 6, swing=0.5, **rperson(np.random.default_rng(int(sx * 10) + 50)))
            sc.box((5.5 - 0.6 * t, 2.35, LANES[1] + 1.0), (1.4, 0.28, 0.03), '#ffffff', SMOOTH, round_=0.02)
            label(sc, (5.5 - 0.6 * t, 2.35, LANES[1] + 0.96), 'GOAT PARADE', 0.3, (0.8, 0.2, 0.3))
            x = -3.5 + 6.0 * u
            ride(sc, x, 1.15 + 0.35 * math.sin(u * 6), -math.pi / 2 - 0.3 * math.cos(u * 6), t, y=0.05, mood='shock', look=(0.5, 0))
            return (sc,) + cam((x + 1.0, 3.0, -4.8), (x + 0.5, 1.0, 1.0), t, dur, 0.1, 0.012, 54)
        if (i, part) == (7, 0):                                   # town hall in sight
            plaza(sc, t, 21, minute=59, deco=True); crowd(sc, t, 22, n=14, xr=(-8, 8), pets=0.5, near=-2.0, avoid=(0, 2.0, 5))
            z = -1.8 + 2.5 * u
            ride(sc, 0.2, z, math.pi, t, mood='smug', look=(0, 0.3))
            return (sc,) + swoop((1.0, 2.0, z - 5.0), (0.5, 2.6, z - 4.2), (0.2, 1.8, z + 3.0), (0.0, 4.5, 6.0), t, dur, 54, 0.014)
        if (i, part) == (7, 1):                                   # then the bell rang
            plaza(sc, t, 21, minute=0, ring=1.0, deco=True)
            for k in range(5):
                bird(sc, 1.5 * math.sin(k * 2) + 0.8 * t, 10.0 + 0.6 * k + 0.5 * t, 5.0, t, k)
            return (sc,) + cam((0.6, 7.8, 0.8), (0.0, 9.0, 6.4), t, dur, 0.25, 0.03, 48)
        if (i, part) == (8, 0):                                   # the cake lifted off
            plaza(sc, t, 23, minute=0, deco=True)
            a = ride(sc, 0.0, 2.0, -math.pi / 2, t, cake_on=False, mood='shock', look=(0.4, 0.9), pedal=False)
            cp = np.array([0, 0.51, 2.0]) + fwd(-math.pi / 2) * 0.9
            cake(sc, (cp[0], cp[1] + 0.9 * u * u + 0.1, cp[2]), 0.8, t, 0.15 * math.sin(t * 3))
            floaters(sc, t, 24, n=4, xr=(-4, -2), zr=(3.0, 4.0), y0=0.4, y1=1.6, dogs=True)
            return (sc,) + cam((2.0, 1.9, -2.4), (0.6, 1.6, 2.0), t, dur, 0.15, 0.01, 50)
        if (i, part) == (8, 1):                                   # heading for space (bride points up)
            plaza(sc, t, 23, minute=0, deco=True)
            cake(sc, (0.4, 6.0 + 2.0 * u, 3.0), 0.8, t, 0.2 * math.sin(t * 2))
            a = noob(sc, (-0.9, 0.12, 0.0), 0.85, 0.3, mood='shock', look=(0.4, 1.0), pose='point', talk=0.4, **BRIDE)
            veil(sc, a, 0.85, 0.3)
            noob(sc, (0.6, 0.12, 0.4), 0.88, -0.2, mood='shock', look=(-0.2, 1.0), pose='facepalm', **GROOM)
            label(sc, (-0.9, 2.65, 0.0), 'MY CAKE', 0.17, kind='bubble')
            return (sc,) + swoop((0.0, 0.8, -4.4), (0.1, 0.7, -4.1), (0.0, 2.2, 1.0), (0.2, 5.0, 2.5), t, dur, 56, 0.008)
        if (i, part) == (9, 0):                                   # Juno kicks off a lamppost
            plaza(sc, t, 25, minute=0, deco=True)
            street_lamp(sc, -0.9, 1.2)
            y = 1.3 + 1.2 * u
            juno(sc, (-0.2, y, 1.2), 0.85, -math.pi / 2 + 0.3, t, mood='angry', look=(0.3, 0.8), pose='lunge')
            sc.push((1.0, 0.4 + 0.5 * u, 2.0), rotm(0.3, 0.3 * u, 0.4 * u), 1.0); cargo_bike(sc, (0, 0, 0), -math.pi / 2, t, cake_on=False, spin=False); sc.pop()
            return (sc,) + cam((0.4, 2.0, -3.4), (-0.2, 2.4, 1.2), t, dur, 0.15, 0.015, 50)
        if (i, part) == (9, 1):                                   # ... and flew (camera swoops up with her)
            plaza(sc, t, 25, minute=0, deco=True)
            y = 3.0 + 3.2 * u
            juno(sc, (0.0, y, 2.0), 0.85, 0.2, t, mood='smug', look=(0, 0.8), arm=0.25, arm2=2.9, walk=t * 5, swing=0.3)
            return (sc,) + swoop((1.8, y - 1.8, -1.2), (1.2, y + 0.6, -1.4), (0.0, y + 0.8, 2.0), (0.0, y + 1.2, 2.0), t, dur, 54, 0.01)
        if (i, part) == (10, 0):                                  # past a pigeon
            plaza(sc, t, 26, minute=0)
            clouds(sc, t, 1, 4, (-6, 6), (8, 11), (6, 12))
            vc.bird(sc, (0.55, 8.6 + bob(t, 1, 0.05), 1.6), 1.1, -0.3, flap=abs(math.sin(t * 14)), look=(-0.8, 0))
            label(sc, (0.6, 9.4, 1.6), '??', 0.17, kind='bubble')
            x = -2.5 + 4.5 * u
            juno(sc, (x, 8.6 + 0.5 * u, 3.0), 0.85, -math.pi / 2, t, mood='smug', arm=0.25, arm2=2.9, look=(0, 0.3))
            return (sc,) + cam((0.2, 9.9, -1.6), (0.2, 9.6, 2.5), t, dur, 0.15, 0.01, 50)
        if (i, part) == (10, 1):                                  # past the mayor, still seatbelted
            plaza(sc, t, 26, minute=1)
            clouds(sc, t, 2, 4, (-6, 6), (9, 12), (6, 12))
            sc.push((0.0, 9.0 + bob(t, 2, 0.12), 1.6), rotm(0.3, 0.1, 0.25 * math.sin(t * 0.8)), 1.0)
            a = seated_mayor(sc, 0.0, 0.0, 0.0, math.pi * 0.95 + math.pi, t, 0.85, mood='flat', lid=0.35, look=(0.2, 0),
                             arm=0.1, arm2=0.9, hold=0.6)
            sc.pop()
            sandwich(sc, (0.35, 10.35, 1.25), 1.0, t)
            label(sc, (0.7, 11.4, 1.6), 'afternoon.', 0.17, kind='bubble')
            x = 2.6 - 5.0 * u
            juno(sc, (x, 9.6, 4.0), 0.85, math.pi / 2, t, mood='smug', arm=0.25, arm2=2.9, look=(0, 0.3))
            return (sc,) + cam((0.8, 10.3, -2.2), (0.2, 10.1, 1.6), t, dur, 0.12, 0.01, 50)
        if (i, part) == (11, 0):                                  # she caught it at the top
            plaza(sc, t, 27, minute=1)
            clouds(sc, t, 3, 6, (-8, 8), (12, 16), (5, 14))
            cake(sc, (0.5, 13.2 + 0.1 * u, 3.0), 0.8, t * 0.4, 0.1)
            juno(sc, (-0.3, 11.8 + 0.6 * min(1, u * 1.5), 3.0), 0.85, -0.5, t, mood='smile', look=(0.4, 0.9), arm=0.2, arm2=2.6)
            return (sc,) + swoop((-2.0, 12.8, -2.2), (-1.2, 13.2, -2.0), (0.2, 13.2, 3.0), (0.2, 13.4, 3.0), t, dur, 50, 0.01)
        if (i, part) == (11, 1):                                  # plus a thousand aura
            plaza(sc, t, 27, minute=1)
            clouds(sc, t, 3, 6, (-8, 8), (12, 16), (5, 14))
            a = juno(sc, (0.0, 12.6, 3.0), 0.85, 0.0, t, mood='smile', look=(0, 0.1), arm=0.6, arm2=0.6, hold=0.9)
            cake(sc, (0.0, 13.0, 2.55), 0.7, 0.0)
            aura_glow(sc, (0.0, 13.6, 3.0), t, 1.0, 14)
            sparkle(sc, (0.0, 14.5, 2.6), t, 8, 0.6, 1.2)
            return (sc,) + cam((0.0, 13.9, -1.0), (0.0, 13.6, 3.0), t, dur, 0.2, 0.008, 50)
        if (i, part) == (12, 0):                                  # then gravity... (face drops)
            plaza(sc, t, 28, minute=5)
            clouds(sc, t, 3, 6, (-8, 8), (12, 16), (5, 14))
            a = juno(sc, (0.0, 12.6, 3.0), 0.85, 0.0, t, mood='shock', look=(0, -0.9), arm=0.6, arm2=0.6, hold=0.9)
            cake(sc, (0.0, 13.0, 2.55), 0.7, 0.0)
            return (sc,) + cam((0.0, 14.3, 1.1), (0.0, 14.1, 3.0), t, dur, 0.15, 0.02, 46)
        if (i, part) == (12, 1):                                  # ... clocked back in (falls toward town hall)
            plaza(sc, t, 28, minute=5, deco=True); crowd(sc, t, 29, n=12, xr=(-7, 7), pets=0.5, near=-2.0, look_at=(0, 1.0),
                                                       mood='shock', walking=False)
            y = 9.0 - 7.0 * u * u
            a = juno(sc, (0.0, y, 3.0), 0.85, 0.0, t, mood='shock', look=(0, -0.5), arm=0.6, arm2=2.9, hold=0.0)
            h = a['hand1']; cake(sc, (h[0], h[1] + 0.05, h[2]), 0.6, 0.0)
            return (sc,) + cam((0.0, 1.0, -4.8), (0.0, 4.6, 3.0), t, dur, 0.1, 0.01, 58)
        if (i, part) == (13, 0):                                  # she landed (superhero landing on the steps)
            plaza(sc, t, 30, minute=5, deco=True)
            guests(sc, t, 31, (-3.0, -1.8, 1.8, 3.0), z=2.2, cheer=True)
            land = max(0.0, 0.6 - t * 3)
            a = juno(sc, (0.0, 0.40 + land, 4.65), 0.85, 0.0, t, mood='smug', look=(0, 0.2), arm=0.5, arm2=2.9)
            h = a['hand1']
            sc.cyl((h[0], h[1] + 0.06, h[2]), 0.3, 0.02, '#ffffff', SMOOTH, round_=0.01)
            cake(sc, (h[0], h[1] + 0.08, h[2]), 0.6, 0.0)
            if t < 0.8:
                puffs(sc, (0.0, 0.45, 4.4), t * 2, 6, '#e8e0d0', 0.4, 1.3)
            return (sc,) + cam((0.0, 1.5, -1.2), (0.0, 2.3, 4.4), t, dur, 0.2, 0.025 * max(0, 1 - t * 2), 54)
        if (i, part) == (13, 1):                                  # not one sprinkle lost
            plaza(sc, t, 30, minute=5, deco=True)
            juno(sc, (-0.75, 0.40, 4.65), 0.85, 0.3, t, mood='smug', look=(0.6, 0.2), arm=0.1, arm2=0.1)
            sc.cyl((0.4, 0.9, 3.7), 0.06, 0.55, '#ffffff', SMOOTH, round_=0.01)
            sc.cyl((0.4, 1.45, 3.7), 0.36, 0.02, '#ffffff', SMOOTH, round_=0.01)
            cake(sc, (0.4, 1.47, 3.7), 0.8, 0.0)
            sparkle(sc, (0.4, 2.2, 3.5), t, 8, 0.55, 1.2)
            return (sc,) + cam((-0.1, 2.0, 0.8), (0.0, 1.8, 4.0), t, dur, 0.22, 0.004, 46)
        if (i, part) == (14, 0):                                  # the bride cried
            plaza(sc, t, 32, minute=8, deco=True)
            a = noob(sc, (-0.55, 0.40, 4.65), 0.85, 0.15, mood='smile', look=(0.3, 0.2), lid=0.5, pose='cheer', **BRIDE)
            veil(sc, a, 0.85, 0.15); tears(sc, a, 0.85, 0.15, t)
            g = noob(sc, (0.75, 0.40, 4.65), 0.88, -0.2, mood='smile', look=(-0.4, 0.2), lid=0.5, arm=0.1, arm2=0.4, **GROOM)
            tears(sc, g, 0.88, -0.2, t + 0.3)
            confetti(sc, t, 40, (-2.5, 2.5), (2, 4.5), 4.5)
            return (sc,) + cam((0.1, 2.5, -1.4), (0.1, 2.2, 4.6), t, dur, 0.2, 0.005, 46)
        if (i, part) == (14, 1):                                  # the goat cried
            plaza(sc, t, 32, minute=8, deco=True)
            guests(sc, t, 33, (-2.4, -1.2, 1.2, 2.4), z=3.4, cheer=True, s=0.8)
            goat(sc, (0.0, 0.12, 1.6), 0.75, -0.15, t, hat='#ff8fd1', walk=False, cry=True, look=(0, 0.2))
            confetti(sc, t, 30, (-2, 2), (0.5, 3), 3.5)
            return (sc,) + cam((0.2, 1.4, -1.5), (0.0, 1.1, 1.8), t, dur, 0.25, 0.004, 44)
        if (i, part) == (15, 0):                                  # turns out the bell was on time
            plaza(sc, t, 34, minute=8, deco=True); crowd(sc, t, 35, n=8, xr=(-7, 7), pets=0.4, near=2.0, walking=False)
            m = me(sc, (-0.6, 0.12, 0.6), 0.92, 0.25, mood='smile', look=(0.3, -0.5), arm=0.1, arm2=1.3, hold=0.7, talk=speak(t))
            juno(sc, (0.9, 0.12, 1.0), 0.85, -0.4, t, mood='smug', look=(-0.6, 0.0), arm=0.1, arm2=0.1)
            goat(sc, (1.9, 0.12, 0.6), 0.6, -0.6, t, hat='#ff8fd1', walk=False, look=(-0.5, 0))
            return (sc,) + cam((0.2, 2.4, -5.0), (0.1, 1.7, 0.8), t, dur, 0.18, 0.005, 48)
        if (i, part) == (15, 1):                                  # my watch is five minutes slow
            plaza(sc, t, 34, minute=8, deco=True)
            me(sc, (-0.7, 0.12, 1.2), 0.92, 0.2, mood='flat', look=(0.4, -0.2), pose='shrug' if t > 1.2 else None, arm=0.1, arm2=0.1)
            juno(sc, (0.7, 0.12, 1.4), 0.85, -0.3, t, mood='angry', look=(-0.6, 0.0), arm=0.1, arm2=0.1)
            goat(sc, (1.7, 0.12, 1.0), 0.6, -0.6, t, hat='#ff8fd1', walk=False, look=(-0.6, 0))
            watch(sc, (-0.55, 1.5, -0.6), 0.6, rotm(0.15, 0, -0.25))
            return (sc,) + cam((-0.1, 2.1, -3.8), (0.0, 1.75, 0.8), t, dur, 0.12, 0.004, 50)
        raise ValueError((i, part))
    return b


CAST_GIRL = dict(skin='#c98a5c', shirt='#ff8fd1', pants='#7a2a3a', hat='long', hair='#3b2414')
CAST_KID = dict(skin='#f2c9a8', shirt='#ffd23f', pants='#1f4fa8', hat='cap', hatcol='#e8322b', hair='#6b4226')

STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (4, 1): [('COOKED', 0.5, 0.25, 0.15, 9, (1.0, 0.45, 0.2), 150, -0.1)],
    (5, 1): [('LOCKED IN', 0.5, 0.24, 0.35, 9, (0.3, 0.95, 0.5), 130, -0.05)],
    (7, 0): [('COUNT', 0.5, 0.2, 0.05, 9, (1.0, 0.3, 0.3), 170, 0.0)],
    (11, 1): [('+1000 AURA', 0.5, 0.12, 0.05, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (13, 1): [('W', 0.74, 0.26, 0.2, 9, (0.3, 0.95, 0.5), 260, 0.1)],
    (15, 1): [('L', 0.74, 0.25, 1.1, 9, (1.0, 0.3, 0.3), 260, 0.12)],
}


def shots():
    out = []
    for i in range(N):
        cuts = [0.0] + [shot_off(i, p + 1) for p in range(len(SPLIT.get(i, [])))] + [D[i]]
        for p in range(len(cuts) - 1):
            out.append((i, p, cuts[p], cuts[p + 1] - cuts[p]))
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
    if text == 'COUNT':                                        # countdown sticker 00:03 -> 00:00
        text = '00:0%d' % max(0, 3 - int(age / 0.4))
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


def overlay(i, part, off, build, dur):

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


def music(total, swell_at, bpm=102):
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
            if True:                                             # EXCITING: every 16th
                put(_hat(0.045 if k % 4 == 0 else 0.032, seed=k), t0 + sw(k), g)
        if True:                                                 # trap roll into every bar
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
            st = render_scene(f'{OUT}/st.png', 0, b, overlay(i, part, off, b, dur), rw=rw, rh=rw * 16 // 9, times=[dur * 0.6])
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
                render_scene(f, dur, b, overlay(i, part, off, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        total = sum(D)
        a = music(total, sum(D[:13])) * 0.9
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
