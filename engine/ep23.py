# STORY SPINE (episode 019, mood: EXCITING)
# Rule: in this town, every time you lie, you float one inch (truth brings you back down).
# HERO: Dex, 13, the narrator's grandson. WANT: to look cool (to his friends and to his little brother Benny).
#   FLAW: he lies to look bigger ("met a shark", "basically six feet") - so he lives in ankle weights.
# STAKES: Benny (never lied, "built like a fridge") tells his first lie on the Ferris wheel ("I'm not scared"),
#   pops off and drifts toward the edge of the floating island. Dex's little brother.
# THE TURN: Dex lies his way up (his flaw as a superpower) and catches Benny - but lies only go up; small truths
#   don't work ("I love soup" - up two inches). They're both stuck rising.
# THE CHOICE: Dex straps HIS ankle weights onto Benny (Benny sinks home safe, Dex shoots toward the edge), then
#   says the truest thing he has, the thing he'd never admit: "I'm scared too." (it costs him his cool + his safety)
# CHANGE: no more ankle weights; he tells his friends his real height ("I'm five-one") and stays on the ground.
# PLANTS: (1) ankle weights -> given to Benny, then gone for good. (2) "Chat, he's five-one" -> "He's five-one.
#   He says so." (3) Benny's lie "I'm not scared" -> Dex's truth "I'm scared too."
# THEME: the truth is what keeps you grounded.
# BUTTON: the narrator claims "every word of this is true" - and floats an inch off his rocking chair.
import math, sys, os
import numpy as np, cv2
import cairocffi as cairo
import yarn3d
import bscene, rbxcast                 # Blender backend + Roblox-style cast (patches the cast functions)
from yarn3d import Scene, rotm, W, H
from bscene import render_scene
from blocks import *
from blocks import FRONT_Z, BACK_Z, YARD_Z, LANES, ROAD_C, HOUSE_Z
from r15 import avatar, town_life, WHITE, flowers, balloon, bench, car, bird, lamp, mailbox
import voxcast as vc
noob = avatar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from knit import load_wav, boing, write_wav, finish, SR, pluck
yarn3d.RENDERER = 'block'
yarn3d.BLOOM = True

OUT = 'ep23'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = [
 "In this town, every time you lie, you float one inch.",
 "The mayor lives on a blimp.",
 "My grandson Dex lies to look cool. Hence, the ankle weights.",
 "He's 'met a shark.' Chat, he's five-one.",
 "His brother Benny never lies. Built like a fridge.",
 "Top of the Ferris wheel, Benny said, 'I'm not scared.'",
 "First lie ever. He popped off like a cork, toward the edge.",
 "Dex lied: 'I'm a pilot. I own the moon. I've read a book.'",
 "Plus a thousand aura. He caught Benny above the geese.",
 "But lies only go up. Coming down takes the truth.",
 "'I love soup.' Up two inches.",
 "So Dex strapped his ankle weights onto Benny.",
 "Benny sank home. Dex shot toward the edge.",
 "So he said the truest thing he had. 'I'm scared too.'",
 "He came down slow, right next to Benny.",
 "No more ankle weights. He's five-one. He says so.",
 "Anyway, chat. Every word of this is true."
]
N = len(LINES)
SPLIT = {0: 7, 2: 7, 3: 4, 4: 5, 5: 5, 6: [3, 9], 7: [5, 9], 8: 4, 9: 5, 10: 3, 12: 3, 13: 8, 15: 4, 16: 2}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {13: 0.9}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
for _k, _v in PAUSE.items():
    D[_k] = round((D[_k] + _v) * FPS) / FPS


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
    sp = SPLIT[i] if isinstance(SPLIT[i], (list, tuple)) else [SPLIT[i]]
    return round((WT[i][sp[part - 1]][1] - 0.05) * FPS) / FPS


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
GOLD = '#f5c518'
DEX = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#e8322b', pants='#2b3f5c', hat='cap', hatcol='#111111', hair='#3b2414')
BENNY = dict(skin='#f2c9a8', shirt='#ffd23f', stripes='#ff8c1a', pants='#3f7fe0', hat='hair', hair='#3b2414')
GRAMPS = dict(skin='#f0c8a8', shirt='#f4f2ec', jacket='#7a5232', pants='#5a5a62', hat='hair', hair='#e9e7e3', glasses=True)
MAYOR = dict(skin='#e2a873', shirt='#ffffff', jacket='#1f3a6e', pants='#1f3a6e', hat='tophat', hatcol='#111111', hair='#9a9a9a')
FRIEND1 = dict(skin='#a8693f', shirt='#2ecc71', pants='#1f2a44', hat='beanie', hatcol='#ffd23f', hair='#111111')
FRIEND2 = dict(skin='#f5cd8f', shirt='#7d3cff', pants='#3a3a3a', hat='long', hair='#c94d1a')
VS = vc.VOX_SCALE
DS, BS = 0.95, 0.68                 # Dex / Benny scale


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def Ry(yaw):
    return rotm(yaw, 0, 0)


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


def ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def bob(t, k=0, a=0.06):
    return a * math.sin(t * 2.4 + k * 1.7)


def ankle_weights(sc, pos, s, yaw=0.0, col='#1c1c22'):
    """chunky black ankle weights (with a yellow '8 LB' tag) on a standing / dangling person."""
    u = 0.23
    sc.push(pos, Ry(yaw), s)
    for side in (-1, 1):
        V(sc, (side * u, 0.95 * u, 0), (2.35 * u, 0.95 * u, 2.35 * u), col, 'ribs')
        V(sc, (side * u, 0.95 * u, -1.2 * u), (1.2 * u, 0.5 * u, 0.05), '#ffd23f')
    sc.pop()
    R = Ry(yaw)
    for side in (-1, 1):
        p = np.array(pos) + R @ (np.array([side * u, 0.95 * u, -1.24 * u]) * s)
        label(sc, tuple(p), '8LB', 0.07 * s, (0.1, 0.1, 0.1))


def dex(sc, pos, s=DS, yaw=0.0, weights=True, fly=False, t=0.0, **kw):
    kk = dict(DEX); kk.update(kw)
    if fly:
        kk.setdefault('walk', t * 5); kk.setdefault('swing', 0.3)
    a = noob(sc, pos, s, yaw, **kk)
    if weights:
        ankle_weights(sc, pos, s, yaw)
    return a


def benny(sc, pos, s=BS, yaw=0.0, weights=False, fly=False, t=0.0, **kw):
    kk = dict(BENNY); kk.update(kw)
    if fly:
        kk.setdefault('walk', t * 6 + 1); kk.setdefault('swing', 0.4)
    a = noob(sc, pos, s, yaw, **kk)
    if weights:
        ankle_weights(sc, pos, s, yaw)
    return a


def gramps(sc, pos, s=0.9, yaw=0.0, **kw):
    kk = dict(GRAMPS); kk.update(kw)
    return noob(sc, pos, s, yaw, **kk)


def tears(sc, a, s, t, yaw=0.0):
    for sx in (-1, 1):
        for k in range(2):
            ph = (t * 1.4 + k / 2 + (sx > 0) * 0.17) % 1.0
            p = face_off(a['head'], s, yaw, (sx * 0.12, -0.02 - ph * 0.45, -0.27))
            sc.ell(p, (0.03 * s, 0.045 * s, 0.03 * s), '#7fd4ff', yarn3d.EMIT)


def rope(sc, a, b, col='#f4f2ec'):
    sc.cap(tuple(a), tuple(b), 0.018, col, mat=SMOOTH)


def liar(sc, x, z, h, t, k, seed, s=0.8, tether=True):
    """a townsperson hovering at height h, tied to a mailbox by a rope, paddling a little."""
    rng = np.random.default_rng(seed + k)
    p = rperson(rng)
    y = 0.12 + h + bob(t, k, 0.08)
    a = noob(sc, (x, y, z), s, 0.3 * math.sin(k * 2.1), mood=['smug', 'flat', 'smile'][k % 3], walk=t * 4 + k, swing=0.25,
             arm=0.1, arm2=1.6 if tether else 0.1, look=(0.3 * math.sin(k), -0.3), **p)
    if tether:
        mailbox(sc, x + 0.3, z - 0.05)
        h1 = a['hand1']
        rope(sc, h1, (x + 0.3, 0.9, z - 0.05))
    return a


def cloud(sc, p, s=1.0, k=0):
    rng = np.random.default_rng(k + 11)
    for j in range(6):
        dx, dy, dz = rng.uniform(-1.2, 1.2), rng.uniform(-0.2, 0.35), rng.uniform(-0.5, 0.5)
        r = rng.uniform(0.55, 0.95)
        sc.ell((p[0] + dx * s, p[1] + dy * s, p[2] + dz * s), (r * s, r * 0.75 * s, r * 0.8 * s), '#ffffff', SMOOTH)


def clouds(sc, t, y0, seed=0, n=8, xr=(-9, 9), zr=(-14, 4), drift=0.25, clear=None):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x = rng.uniform(*xr) + drift * t * (1 if k % 2 else -1)
        y, z, s_ = y0 + rng.uniform(-3, 3), rng.uniform(*zr), rng.uniform(0.7, 1.4)
        if clear is not None and abs(x - clear[0]) < 4.5 and abs(y - clear[1]) < 4.5 and z < clear[2] + 2.0:
            continue                                   # never put a cloud between the camera and the hero
        cloud(sc, (x, y, z), s_, k + seed)


def goose(sc, p, t, k=0, yaw=0.0, look=(0, 0), s=1.5):
    rbxcast.bird(sc, p, s, yaw, body='#f4f2ec', wing='#cfcac0', chest='#ffffff', beak='#f2a83a',
         flap=0.5 + 0.5 * math.sin(t * 14 + k * 1.3), look=look)


def geese(sc, t, c, n=7, yaw=-math.pi / 2, look=(0, 0), spread=1.0):
    for k in range(n):
        row = (k + 1) // 2
        side = 1 if k % 2 else -1
        goose(sc, (c[0] - row * 0.9 * spread * math.cos(yaw + math.pi / 2) * 0 + side * row * 0.75 * spread,
                   c[1] + 0.12 * math.sin(t * 3 + k), c[2] + row * 0.8 * spread), t, k, yaw, look)


def blimp(sc, pos, t, mayor=True):
    x, y, z = pos
    y += 0.15 * math.sin(t * 1.3)
    sc.ell((x, y, z), (3.4, 1.15, 1.15), '#c9d6e3', SMOOTH)
    for sx in (-1, 1):
        sc.ell((x, y, z + sx * 0.02), (3.3, 0.18, 1.18), '#1f3a6e', SMOOTH) if False else None
    sc.ell((x, y - 0.02, z - 1.05), (2.2, 0.32, 0.06), '#1f3a6e', SMOOTH)                       # side stripe
    label(sc, (x, y - 0.02, z - 1.13), 'MAYOR', 0.42, (1, 1, 1))
    for (fy, fz) in ((0.75, 0.0), (-0.75, 0.0)):
        V(sc, (x + 3.0, y + fy * 0.9, z), (0.8, 0.6, 0.08), '#e8322b', 'clean')
    V(sc, (x + 3.0, y, z), (0.8, 0.08, 1.3), '#e8322b', 'clean')
    gx, gy = x - 0.2, y - 2.3
    V(sc, (gx, gy, z), (1.6, 0.55, 0.9), '#f4f2ec', 'clean')                                    # gondola
    V(sc, (gx, gy + 0.05, z - 0.46), (1.3, 0.22, 0.02), '#8fc3e6', 'clean')
    for sx in (-0.6, 0.6):
        rope(sc, (gx + sx, gy + 0.27, z), (x + sx, y - 1.05, z), '#5a5a62')
    if mayor:
        noob(sc, (gx - 0.25, gy - 0.35, z - 0.62), 0.62, 0.0, mood='smug', arm=0.1,
             arm2=2.2 + 0.4 * math.sin(t * 8), look=(0, -0.4), **MAYOR)
        V(sc, (gx + 0.45, gy + 0.35, z - 0.62), (0.12, 0.12, 0.3), '#ffd23f', 'clean', R=rotm(0, 0.2, 0))   # megaphone


def height_chart(sc, x, z, marks=True):
    V(sc, (x, 1.4, z), (1.1, 2.8, 0.06), '#f4f2ec', 'clean')
    V(sc, (x, 2.86, z), (1.2, 0.12, 0.08), '#3f7fe0', 'clean')
    for k in range(14):
        y = 0.4 + k * 0.18
        V(sc, (x - 0.38, y, z - 0.04), (0.3 if k % 2 == 0 else 0.15, 0.025, 0.01), '#1c1c22', 'clean')
    for txt, y in (("6'0", 2.62), ("5'6", 2.4), ("5'1", 2.2), ("4'6", 1.95)):
        label(sc, (x + 0.2, y, z - 0.05), txt, 0.12, (0.15, 0.15, 0.2))
    label(sc, (x, 2.86, z - 0.06), 'HOW TALL?', 0.1, (1, 1, 1))


def seesaw(sc, x, z, tilt):
    V(sc, (x, 0.3, z), (0.3, 0.6, 0.5), '#e8322b', 'clean')
    sc.push((x, 0.62, z), rotm(0, 0, tilt), 1.0)
    V(sc, (0, 0, 0), (3.4, 0.1, 0.42), '#ffd23f', 'plank')
    for sx in (-1.45, 1.45):
        V(sc, (sx, 0.3, 0), (0.06, 0.5, 0.3), '#3a3a40', 'metal')
        V(sc, (sx, 0.55, 0), (0.06, 0.06, 0.5), '#3a3a40', 'metal')
    sc.pop()


def seesaw_seat(x, z, tilt, side):
    """world position of a seat end."""
    return (x + side * 1.3 * math.cos(tilt), 0.62 + side * 1.3 * math.sin(tilt) + 0.05, z)


def cracks(sc, x, z):
    for k, a in enumerate((0.3, 1.4, 2.5, 3.6, 4.9)):
        L = 0.35 + 0.1 * (k % 2)
        V(sc, (x + L / 2 * math.cos(a), 0.125, z + L / 2 * math.sin(a)), (L, 0.01, 0.025), '#5a5248', 'clean', R=rotm(-a, 0, 0))


def cotton_candy(sc, h):
    V(sc, (h[0], h[1] - 0.02, h[2]), (0.03, 0.35, 0.03), '#f4f2ec', 'clean')
    sc.ell((h[0], h[1] + 0.28, h[2]), (0.17, 0.2, 0.17), '#ff9fd0', SMOOTH)


# ---------------------------------------------------------------- the winter fair (plaza + booths + Ferris wheel)
WHEEL_C = (0.0, 5.4, 6.4)
WHEEL_R = 4.3
CAB_COLS = ['#e8322b', '#3f7fe0', '#ffd23f', '#2ecc71', '#ff8fd1', '#ff8c1a']


def wheel(sc, t, rot=0.0, top_cabin=True):
    cx, cy, cz = WHEEL_C
    for sz in (-0.55, 0.55):                                              # A-frame legs
        for sx in (-1, 1):
            p0 = np.array([sx * 2.6, 0.0, cz + sz * 1.6]); p1 = np.array([0.0, cy, cz + sz * 0.5])
            m = (p0 + p1) / 2; L = np.linalg.norm(p1 - p0)
            ang = math.atan2(p1[0] - p0[0], p1[1] - p0[1])
            V(sc, tuple(m), (0.22, L, 0.22), '#f4f2ec', 'metal', R=rotm(0, 0, -ang))
    sc.cyl((cx, cy, cz), 0.35, 0.7, '#3a3a40', SMOOTH, round_=0.05, R=rotm(0, math.pi / 2, 0))
    n = 28
    for side in (-0.42, 0.42):                                            # two rims
        for k in range(n):
            a = 2 * math.pi * k / n + rot
            p = (cx + WHEEL_R * math.cos(a), cy + WHEEL_R * math.sin(a), cz + side)
            V(sc, p, (0.12, 2 * math.pi * WHEEL_R / n + 0.05, 0.12), '#e8322b' if side < 0 else '#f4f2ec', 'metal',
              R=rotm(0, 0, a))
    for k in range(12):                                                   # spokes + lights + cabins
        a = 2 * math.pi * k / 12 + rot
        for side in (-0.42, 0.42):
            m = (cx + WHEEL_R / 2 * math.cos(a), cy + WHEEL_R / 2 * math.sin(a), cz + side)
            V(sc, m, (WHEEL_R, 0.07, 0.07), '#f4f2ec', 'metal', R=rotm(0, 0, a))
        rp = (cx + WHEEL_R * math.cos(a), cy + WHEEL_R * math.sin(a), cz)
        sc.ell((rp[0], rp[1], cz - 0.5), (0.09, 0.09, 0.09), ['#fff1a8', '#ff9fd0', '#9fe3ff'][k % 3], yarn3d.EMIT)
        if top_cabin is False and abs(((a - math.pi / 2 + math.pi) % (2 * math.pi)) - math.pi) < 0.1:
            continue
        cabin(sc, (rp[0], rp[1] - 0.75, cz), CAB_COLS[k % 6], sway=0.05 * math.sin(t * 1.5 + k))
    V(sc, (0, 0.06, cz), (6.6, 0.12, 2.6), '#cdc7bc', 'clean')
    sc.box((0, 1.4, cz - 1.5), (1.6, 0.32, 0.03), '#1f3a6e', SMOOTH, round_=0.02)
    label(sc, (0, 1.4, cz - 1.54), 'WINTER FAIR', 0.36, (1, 0.85, 0.2))
    V(sc, (-1.5, 0.7, cz - 1.5), (0.1, 1.4, 0.1), '#3a3a40', 'metal'); V(sc, (1.5, 0.7, cz - 1.5), (0.1, 1.4, 0.1), '#3a3a40', 'metal')


def cabin(sc, p, col, sway=0.0, s=1.0):
    sc.push(p, rotm(0, 0, sway), s)
    V(sc, (0, 0.75, 0), (0.08, 0.5, 0.08), '#3a3a40', 'metal')
    V(sc, (0, -0.15, 0), (1.3, 0.5, 0.95), col, 'clean')                  # tub
    V(sc, (0, 0.12, -0.46), (1.32, 0.06, 0.06), '#f4f2ec', 'metal')       # safety bar
    V(sc, (0, 0.5, 0), (1.45, 0.08, 1.05), col, 'clean')                  # canopy
    for sx in (-0.6, 0.6):
        V(sc, (sx, 0.22, 0.4), (0.05, 0.56, 0.05), '#f4f2ec', 'metal')
    sc.pop()


def top_cabin_pos():
    cx, cy, cz = WHEEL_C
    return (cx, cy + WHEEL_R - 0.75, cz)


def string_lights(sc, y=2.6, z=4.9, xr=(-9, -3.4)):
    for x in np.arange(xr[0], xr[1], 0.5):
        yy = y - 0.25 * math.sin((x - xr[0]) / (xr[1] - xr[0]) * math.pi)
        sc.ell((x, yy, z), (0.07, 0.07, 0.07), ['#fff1a8', '#ff9fd0', '#9fe3ff', '#b8ff9f'][int(x * 2) % 4], yarn3d.EMIT)


def booths(sc, t, seed):
    rng = np.random.default_rng(seed)
    cols = ['#ff4d4d', '#3f7fe0', '#2ecc71', '#ffd23f', '#ff8fd1']
    names = ['COCOA', 'PRETZELS', 'GAMES', 'COTTON CANDY', 'HATS', 'COCOA']
    for k, x in enumerate((-9.6, -7.0, 7.0, 9.6, -12.2, 12.2)):
        z = 4.7
        c = cols[k % 5]
        V(sc, (x, 0.55, z), (2.0, 0.9, 0.8), '#b07a4a', 'plank')
        for sx in (-0.95, 0.95):
            V(sc, (x + sx, 1.4, z - 0.25), (0.08, 2.0, 0.08), '#5a3a22', 'plank')
        for j in range(5):
            V(sc, (x - 0.8 + j * 0.4, 2.45, z), (0.4, 0.08, 1.1), [c, '#ffffff'][j % 2], 'clean', R=rotm(0, 0.2, 0))
        sc.box((x, 1.75, z - 0.42), (0.85, 0.16, 0.02), '#ffffff', SMOOTH, round_=0.01)
        label(sc, (x, 1.75, z - 0.45), names[k], 0.16, (0.7, 0.15, 0.1))
        noob(sc, (x, 0.12, z + 0.75), 0.8, 0.0, mood='smile', arm=0.1,
             arm2=2.0 + 0.3 * math.sin(t * 8 + k) if k % 3 == 0 else 0.2, look=(-0.6, 0), **rperson(rng))
    string_lights(sc, 2.7, 4.2, (-11, -3.6)); string_lights(sc, 2.7, 4.2, (3.6, 11))


def clear_lawn(sc, xr=(-4.0, 4.0), zr=(3.25, 4.15)):
    sc.p = [q for q in sc.p if not (xr[0] < q[4][0] < xr[1] and zr[0] < q[4][2] < zr[1] and q[4][1] > 0.14)]


def clear_box(sc, xr, yr, zr):
    sc.p = [q for q in sc.p if not (xr[0] < q[4][0] < xr[1] and yr[0] < q[4][1] < yr[1] and zr[0] < q[4][2] < zr[1])]


def fair(sc, t, seed, rot=None, top_cabin=True, people=True):
    suburb(sc, t, seed, plaza=True)
    clear_lawn(sc, (-5.0, 5.0))
    clear_box(sc, (-5.5, 5.5), (0.13, 12), (6.0, 9.6))                    # front-row houses behind the wheel
    town_life(sc, t, seed, cars=False, kids=True)
    clear_box(sc, (-5.5, 5.5), (0.13, 12), (4.3, 9.6))
    booths(sc, t, seed)
    wheel(sc, t, 0.0 if rot is None else rot, top_cabin)


def fair_crowd(sc, t, seed, n=14, look_at=(0, 0.9), cheer=False, point=False, avoid=None, near=-2.6, far=3.6,
               xr=(-6, 6), shock=False):
    """fairgoers standing around the plaza in winter hats, looking up at the wheel."""
    rng = np.random.default_rng(seed)
    for k in range(n):
        x = xr[0] + (k * 1.55 + rng.uniform(0, 0.4)) % (xr[1] - xr[0])
        z = near + ((k * 0.83) % 1.0) * (far - near)
        if avoid is not None and abs(x - avoid[0]) < avoid[1] and z < avoid[2]:
            continue
        p = rperson(rng)
        if rng.random() < 0.5:
            p.update(hat='beanie', hatcol=['#e8322b', '#3f7fe0', '#ffd23f', '#2ecc71'][k % 4])
        pose = None
        kw = dict(mood='shock' if shock else 'smile', arm=0.1, look=look_at)
        if cheer:
            kw.update(arm=2.4 + 0.3 * math.sin(t * 11 + k), arm2=2.4 + 0.3 * math.sin(t * 10 + k + 1),
                      jump=abs(math.sin(t * 6 + k)) * 0.12)
        elif point and k % 2 == 0:
            pose = 'point'
        noob(sc, (x, 0.12, z), 0.8, -0.5 * math.copysign(1, x) * (0.3 + 0.2 * (k % 2)), pose=pose, **kw, **p)
        if k % 5 == 2:
            vc.dog(sc, (x + 0.6, 0.12 + (abs(math.sin(t * 7 + k)) * 0.15 if cheer else 0), z - 0.3), 0.5, 0.3,
                   fur=['#c98a4b', '#f2f2f2', '#3b2a20'][k % 3], t=t * 2)


def sky_scene(sc, t, seed=0, town=True, cl_y=14.0, ncl=8, zr=(-16, 4), clear=None):
    if town:
        suburb(sc, t, seed)
        town_life(sc, t, seed, cars=True, kids=False, benches=False)
    clouds(sc, t, cl_y, seed, ncl, zr=zr, clear=clear)


def free_box(sc, x, z, label_txt='FREE'):
    V(sc, (x, 0.32, z), (0.8, 0.4, 0.55), '#c8a06a', 'plank')
    V(sc, (x, 0.53, z - 0.28), (0.82, 0.06, 0.02), '#b08a55')
    label(sc, (x, 0.34, z - 0.29), label_txt, 0.16, (0.2, 0.1, 0.05))
    for sx in (-0.18, 0.18):
        V(sc, (x + sx, 0.58, z), (0.24, 0.2, 0.24), '#1c1c22', 'ribs')


def rocking_chair(sc, x, y, z, yaw=0.0, rock=0.0):
    sc.push((x, y, z), rotm(yaw, rock, 0), 1.0)
    for sx in (-0.3, 0.3):
        V(sc, (sx, 0.05, 0.0), (0.06, 0.06, 0.9), '#6b4226', 'plank')
        for sz in (-0.25, 0.25):
            V(sc, (sx, 0.3, sz), (0.06, 0.5, 0.06), '#6b4226', 'plank')
    V(sc, (0, 0.55, 0), (0.7, 0.07, 0.6), '#8a5a33', 'plank')
    V(sc, (0, 1.05, 0.3), (0.7, 1.0, 0.07), '#8a5a33', 'plank')
    V(sc, (0, 0.6, 0.05), (0.6, 0.06, 0.5), '#c0392b', 'ribs')           # cushion
    sc.pop()


PORCH_X, PORCH_Z = -2.65, 6.05


def porch_scene(sc, t, seed=0):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=True, kids=False)
    clear_box(sc, (-3.3, -2.0), (0.0, 3), (5.4, 6.8))
    clear_box(sc, (-3.8, -1.4), (0.13, 4), (3.2, 4.3))
    V(sc, (PORCH_X, 0.03, PORCH_Z), (2.0, 0.06, 1.6), '#d8d2c6', 'plank')  # little deck in the yard
    vc.cat(sc, (PORCH_X + 0.9, 0.06, PORCH_Z - 0.3), 0.6, -0.4, fur='#ff9a3c', t=t, lid=0.5 + 0.3 * math.sin(t * 2))


# ---------------------------------------------------------------- shots
TINT = {}
SPEED = {(7, 2): 1, (8, 0): 1, (6, 1): 1, (12, 1): 1}
DIST = {(0, 0): 1.0, (1, 0): 1.0, (5, 0): 1.0, (6, 1): 1.0, (7, 1): 1.0, (6, 2): 1.2, (7, 2): 1.3, (8, 0): 1.3,
        (9, 0): 1.0, (12, 0): 1.15, (12, 1): 1.0, (13, 0): 1.3, (13, 1): 1.2, (14, 0): 1.5, (2, 1): 1.3, (3, 1): 1.4,
        (15, 1): 1.35, (16, 0): 1.3, (16, 1): 1.3, (4, 1): 1.3, (2, 0): 1.4, (15, 0): 1.0, (4, 0): 1.75, (3, 0): 1.6, (5, 1): 1.8, (6, 0): 1.6,
        (7, 0): 1.7}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.55)

    def b(t):
        sc, c, g, fov = inner(t)
        c, g = np.array(c, float), np.array(g, float)
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def wt_local(i, w, off):
    return WT[i][w][1] - off


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        key = (i, part)
        TC = top_cabin_pos()
        # ---------------- 0: the rule
        if key == (0, 0):
            street(sc, t, 0); crowd(sc, t, 1, n=20, xr=(-8, 8), pets=0.6, far=6, avoid=(0.0, 2.6, 0))
            for k, (x, z, h) in enumerate(((-4.5, 4.25, 1.6), (3.8, 4.25, 2.4), (6.5, -1.9, 1.2), (-6.8, -1.9, 2.0))):
                liar(sc, x, z, h, t, k, 30)
            blimp(sc, (-3.0, 9.5, 6.0), t)
            dex(sc, (0.2, 0.12, -1.9), DS, 0.3, mood='smug', look=(0.5, 0.1), arm=0.1, arm2=0.3)
            benny(sc, (-1.2, 0.12, -1.9), BS, 0.4, mood='smile', look=(0.6, 0.4))
            return (sc,) + zoom_in(t, dur, (-0.3, 2.3, -7.2), (-0.4, 1.4, -1.9))
        if key == (0, 1):
            street(sc, t, 2); crowd(sc, t, 3, n=14, xr=(-7, 7), pets=0.5, near=1.0, look_at=(0, 0.6))
            rise = ease((t - 0.25) / 0.9) * 0.45
            a = noob(sc, (-0.6, 0.12 + rise, -1.9), 0.95, -0.5, mood='smug', talk=0.5 * tk(t, 0, 12) if t < 0.6 else 0,
                     look=(0.6, 0.1), arm=0.1, arm2=1.2 + 0.3 * math.sin(t * 6), walk=t * 4, swing=0.2 * (rise > 0.05),
                     skin='#e2a873', shirt='#ffffff', jacket='#5a3d2b', pants='#3a3a3a', hat='hair', hair='#111111')
            noob(sc, (1.0, 0.12, -1.85), 0.95, 0.5, mood='flat', look=(-0.6, 0.4), arm=0.1, lid=0.3,
                 skin='#f2c9a8', shirt='#ff8fd1', pants='#2b3f5c', hat='bun', hair='#e8c26a')
            if t < 0.9:
                label(sc, (-0.6, 2.95 + rise, -1.9), 'love the haircut!', 0.17, kind='bubble')
            liar(sc, 3.2, 4.25, 1.8, t, 5, 31)
            return (sc,) + cam((0.2, 1.9, -6.0), (0.2, 1.6, -1.9), t, dur, 0.18, 0.006, 48)
        # ---------------- 1: the mayor's blimp
        if key == (1, 0):
            street(sc, t, 4); crowd(sc, t, 5, n=16, xr=(-8, 8), pets=0.5, near=1.0, look_at=(0, 0.9))
            bx = 1.0 - 0.8 * u
            blimp(sc, (bx, 6.4, 3.0), t)
            for k, (x, z, h) in enumerate(((-3.5, 4.25, 1.4), (4.5, 4.25, 2.2))):
                liar(sc, x, z, h, t, k + 2, 32)
            return (sc,) + cam((0.0, 1.2, -6.5), (0.4, 4.6, 3.0), t, dur, 0.12, 0.006, 55)
        # ---------------- 2: Dex lies to look cool
        if key == (2, 0):
            street(sc, t, 6); crowd(sc, t, 7, n=14, xr=(-7, 7), pets=0.5, near=1.0)
            hov = 0.18 + bob(t, 0, 0.04)
            dex(sc, (0.0, 0.12 + hov, -1.9), DS, 0.0, mood='smug', talk=speak(t) * 0 + 0.5 * tk(t, 0, 11) * (t < 1.2),
                look=(0, 0.1), pose='dance' if t > 1.3 else None, arm=0.1, arm2=0.6)
            noob(sc, (-1.6, 0.12, -1.8), 0.9, 0.55, mood='shock', look=(0.7, 0.3), arm=0.1, **FRIEND1)
            noob(sc, (1.6, 0.12, -1.8), 0.9, -0.55, mood='flat', look=(-0.7, 0.3), arm=0.1, lid=0.35, **FRIEND2)
            if t < 1.6:
                label(sc, (0.0, 3.05 + hov, -1.9), 'I have a jet ski.', 0.17, kind='bubble')
            return (sc,) + cam((0.0, 1.9, -6.4), (0.0, 1.5, -1.9), t, dur, 0.16, 0.006, 48)
        if key == (2, 1):
            street(sc, t, 6); crowd(sc, t, 8, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            hov = 0.1 + bob(t, 0, 0.03)
            dex(sc, (0.0, 0.12 + hov, -1.9), DS, 0.0, mood='smug', look=(0, -0.5), arm=0.1, arm2=0.2)
            return (sc,) + cam((0.35, 0.55, -4.3), (0.0, 0.45, -1.9), t, dur, 0.22, 0.004, 45)
        # ---------------- 3: shark / five-one
        if key == (3, 0):
            street(sc, t, 9); crowd(sc, t, 10, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            hov = 0.22 + 0.08 * u
            dex(sc, (0.4, 0.12 + hov, -1.9), DS, -0.35, mood='smug', look=(-0.5, 0.1), pose='point')
            noob(sc, (-1.2, 0.12, -1.8), 0.9, 0.5, mood='shock', look=(0.6, 0.3), arm=0.1, **FRIEND1)
            label(sc, (-1.2, 2.75, -1.8), 'no way', 0.17, kind='bubble')
            return (sc,) + cam((-0.6, 1.8, -5.6), (-0.2, 1.55, -1.9), t, dur, 0.15, 0.006, 48)
        if key == (3, 1):
            street(sc, t, 11, cars=False); crowd(sc, t, 12, n=10, xr=(-7, 7), pets=0.4, near=1.0)
            height_chart(sc, 0.0, -1.45)
            dex(sc, (0.0, 0.12, -1.85), DS, 0.0, mood='flat', look=(0, 0.4), arm=0.1, lid=0.25, pose='shrug' if t > 0.5 else None)
            return (sc,) + cam((0.0, 1.9, -5.0), (0.0, 1.75, -1.6), t, dur, 0.15, 0.004, 46)
        # ---------------- 4: Benny never lies / fridge
        if key == (4, 0):
            street(sc, t, 13); crowd(sc, t, 14, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            cracks(sc, -0.3, -1.95)
            benny(sc, (-0.3, 0.12, -1.95), BS, 0.25, mood='smile', talk=0.5 * tk(t, 0, 10) * (t < 1.0), look=(0.5, 0.4),
                  arm=0.1, arm2=0.4)
            V(sc, (-0.75, 0.3, -2.05), (0.28, 0.28, 0.28), '#f4f2ec', 'plain')                     # soccer ball
            noob(sc, (1.1, 0.12, -1.8), 0.95, -0.5, mood='angry' if t < 0.8 else 'shock', look=(-0.7, -0.3), arm=0.25, arm2=0.25,
                 skin='#e2a873', shirt='#3f7fe0', pants='#3a3a3a', hat='hair', hair='#9a9a9a', glasses=True)
            V(sc, (1.6, 0.6, -1.45), (0.8, 0.9, 0.06), '#8fc3e6', 'clean')                         # cracked garden window
            for a in (0.4, 1.3, 2.4):
                V(sc, (1.6 + 0.15 * math.cos(a), 0.65 + 0.15 * math.sin(a), -1.48), (0.32, 0.02, 0.01), '#1c1c22', R=rotm(0, 0, a))
            if t < 1.3:
                label(sc, (-0.3, 2.05, -1.95), 'that was me.', 0.15, kind='bubble')
            return (sc,) + cam((0.2, 1.5, -5.0), (0.2, 1.1, -1.9), t, dur, 0.15, 0.005, 46)
        if key == (4, 1):
            street(sc, t, 15, cars=False); crowd(sc, t, 16, n=12, xr=(-7, 7), pets=0.5, near=1.0, look_at=(0, 0.5))
            tilt = 0.42 + 0.02 * math.sin(t * 9)
            seesaw(sc, 0.0, -1.9, tilt)
            pb = seesaw_seat(0.0, -1.9, tilt, -1); pd = seesaw_seat(0.0, -1.9, tilt, 1)
            benny(sc, (pb[0], pb[1] - 0.45, pb[2] + 0.05), BS, 0.0, sit=True, mood='smile', look=(0.6, 0.3), arm=0.1, arm2=0.3)
            a = dex(sc, (pd[0], pd[1] - 0.6, pd[2] + 0.05), DS, 0.0, sit=True, mood='flat', look=(-0.6, -0.4), lid=0.3,
                    pose='shrug')
            return (sc,) + cam((0.0, 1.8, -6.6), (0.0, 1.3, -1.9), t, dur, 0.1, 0.005, 72)
        # ---------------- 5: the Ferris wheel
        if key == (5, 0):
            fair(sc, t, 17, rot=0.25 * t)
            fair_crowd(sc, t, 18, n=16, look_at=(0, 0.6))
            return (sc,) + zoom_in(t, dur, (2.2, 4.6, -6.2), (0.0, 5.0, 4.0))
        if key == (5, 1):
            fair(sc, t, 17, top_cabin=False)
            cabin(sc, TC, '#3f7fe0', sway=0.04 * math.sin(t * 2))
            benny(sc, (TC[0] - 0.32, TC[1] - 0.55, TC[2] - 0.05), BS, 0.0, sit=True, mood='scared', talk=speak(t),
                  look=(0, -0.6), arm=0.2, arm2=0.2, hold=0.6)
            dex(sc, (TC[0] + 0.33, TC[1] - 0.72, TC[2] + 0.05), 0.8, 0.0, weights=False, sit=True, mood='smile',
                look=(-0.6, 0.2), arm=0.1, arm2=0.1)
            label(sc, (TC[0] - 0.32, TC[1] + 1.2, TC[2]), "I'm not scared.", 0.15, kind='bubble')
            return (sc,) + cam((0.4, TC[1] + 0.6, TC[2] - 3.3), (0.0, TC[1] + 0.1, TC[2]), t, dur, 0.18, 0.004, 46)
        # ---------------- 6: pop! toward the edge
        if key == (6, 0):
            fair(sc, t, 17, top_cabin=False)
            cabin(sc, TC, '#3f7fe0', sway=0.08 * math.sin(t * 5))
            up = ease((t - 0.15) / 0.8) * 1.3
            benny(sc, (TC[0] - 0.32, TC[1] - 0.55 + up, TC[2] - 0.05), BS, 0.0, sit=up < 0.2, fly=up >= 0.2, t=t,
                  mood='shock', look=(0, -0.7), arm=1.2, arm2=1.2)
            dex(sc, (TC[0] + 0.33, TC[1] - 0.72, TC[2] + 0.05), 0.8, 0.0, weights=False, sit=True, mood='shock',
                look=(-0.4, 0.7), arm=0.1, arm2=2.0)
            return (sc,) + cam((-0.3, TC[1] + 0.3, TC[2] - 3.8), (0.0, TC[1] + 0.5, TC[2]), t, dur, 0.1, 0.008, 50)
        if key == (6, 1):
            fair(sc, t, 17, top_cabin=False)
            cabin(sc, TC, '#3f7fe0', sway=0.08 * math.sin(t * 5))
            fair_crowd(sc, t, 19, n=16, look_at=(0, 0.9), point=True, shock=True)
            by = TC[1] - 0.5 + 2.2 * u
            benny(sc, (0.6 - 0.8 * u, by, TC[2] - 1.0 - 1.2 * u), BS, 0.0, fly=True, t=t, mood='shock', look=(0, -0.6), arm=1.6, arm2=1.6)
            label(sc, (-3.0, 2.8, -1.6), 'is that Benny?!', 0.2, kind='bubble')
            return (sc,) + cam((-1.0, 1.6, -5.2), (0.0, 6.8, 4.0), t, dur, 0.08, 0.008, 62)
        if key == (6, 2):
            sky_scene(sc, t, 20, cl_y=15.0, ncl=7, clear=(0, 17, -6))
            bz = -6.0 - 1.2 * u
            benny(sc, (0.0, 17.0 + 0.3 * u, bz), BS * 1.1, 0.3, fly=True, t=t, mood='scared', look=(0.6, -0.6), arm=1.3, arm2=1.3)
            return (sc,) + cam((2.2, 18.6, bz - 4.2), (0.0, 17.4, bz + 1.0), t, dur, 0.05, 0.01, 55)
        # ---------------- 7: Dex lies his way up
        if key == (7, 0):
            fair(sc, t, 17, top_cabin=False)
            cabin(sc, TC, '#3f7fe0', sway=0.06 * math.sin(t * 4))
            up = ease((t - 0.3) / 0.8) * 0.7
            dex(sc, (TC[0] + 0.1, TC[1] - 0.45 + up, TC[2] - 0.05), 0.8, 0.0, mood='angry', talk=speak(t), look=(0, 0.5),
                pose='lunge', fly=up > 0.1, t=t)
            label(sc, (TC[0] + 0.1, TC[1] + 1.75 + up, TC[2]), "I'm a pilot.", 0.15, kind='bubble')
            return (sc,) + cam((0.5, TC[1] + 0.5, TC[2] - 3.6), (0.0, TC[1] + 0.6, TC[2]), t, dur, 0.15, 0.008, 48)
        if key == (7, 1):
            fair(sc, t, 17, top_cabin=False)
            cabin(sc, TC, '#3f7fe0')
            fair_crowd(sc, t, 21, n=16, look_at=(0, 0.9), cheer=True)
            dy = TC[1] - 0.5 + 2.4 * u
            dex(sc, (0.3, dy, TC[2] - 0.6), DS, 0.0, mood='smug', talk=speak(t), look=(0, 0.6), pose='cheer', fly=True, t=t)
            label(sc, (0.3, dy + 2.6, TC[2] - 0.6), 'I own the moon.', 0.45, kind='bubble')
            return (sc,) + cam((1.0, 5.5, -2.5), (0.2, 9.5, 5.0), t, dur, 0.08, 0.01, 55)
        if key == (7, 2):
            sky_scene(sc, t, 22, cl_y=13.0, ncl=9, zr=(-10, 6), clear=(0, 15, -2))
            dy = 14.0 + 2.5 * u
            dex(sc, (0.0, dy, -2.0), DS, 0.0, mood='smug', talk=speak(t), look=(0, 0.7), pose='cheer', fly=True, t=t)
            aura_glow(sc, (0.0, dy + 1.2, -2.0), t, 0.9, 12)
            label(sc, (0.0, dy + 3.0, -2.0), "I've read a book.", 0.2, kind='bubble')
            return (sc,) + cam((0.6, dy + 3.0, -6.2), (0.0, dy + 0.7, -2.0), t, dur, 0.05, 0.012, 55)
        # ---------------- 8: aura / catches Benny above the geese
        if key == (8, 0):
            sky_scene(sc, t, 23, cl_y=15.0, ncl=6, clear=(0.5, 17, -3.5))
            dy = 16.5 + 1.6 * u
            geese(sc, t, (-0.4, 16.8, -3.5), n=7, yaw=-math.pi / 2 + 0.3, look=(0.8, 0.8))
            a = dex(sc, (0.9, dy, -4.2), DS, 0.0, mood='smug', look=(-0.4, 0.5), pose='cheer', fly=True, t=t)
            aura_glow(sc, (0.9, dy + 1.2, -4.2), t, 0.9, 12)
            return (sc,) + cam((1.8, 17.6, -9.8), (0.4, 17.6, -3.8), t, dur, 0.1, 0.012, 52)
        if key == (8, 1):
            sky_scene(sc, t, 24, cl_y=17.0, ncl=8, clear=(0, 19.5, -7))
            cl = ease(t / 0.6)
            bx = 0.75 - 0.15 * cl
            dex(sc, (-0.55, 19.0 + bob(t, 1), -7.0), DS, 0.45, mood='smile', look=(0.6, -0.2), arm=0.1, arm2=1.4 + 0.2 * cl, fly=True, t=t)
            benny(sc, (bx, 19.55 + bob(t, 2), -7.1), BS, -0.5, fly=True, t=t, mood='shock' if cl < 0.9 else 'smile',
                  look=(-0.6, 0.0), arm=1.6, arm2=0.2)
            return (sc,) + cam((0.2, 20.2, -11.6), (0.1, 19.9, -7.0), t, dur, 0.15, 0.008, 46)
        # ---------------- 9: lies only go up
        if key == (9, 0):
            sky_scene(sc, t, 25, cl_y=16.0, ncl=8, clear=(0, 21, -7))
            dy = 20.0 + 0.6 * u
            dex(sc, (-0.4, dy, -7.0), DS, 0.3, mood='scared', look=(0.3, -0.9), arm=0.1, arm2=1.3, fly=True, t=t)
            benny(sc, (0.5, dy + 0.5, -7.0), BS, -0.3, fly=True, t=t, mood='scared', look=(-0.3, -0.9), arm=1.3, arm2=0.3)
            return (sc,) + cam((1.5, dy + 6.0, -12.5), (0.0, dy, -7.0), t, dur, 0.1, 0.006, 50)
        if key == (9, 1):
            sky_scene(sc, t, 26, cl_y=18.0, ncl=8, clear=(0, 21, -7))
            dy = 20.8 + 0.3 * u
            dex(sc, (-0.2, dy, -7.0), DS, 0.15, mood='flat', look=(0.3, 0.4), lid=0.2, fly=True, t=t,
                pose='facepalm' if t > 0.8 else None)
            benny(sc, (0.85, dy + 0.5, -7.1), BS, -0.4, fly=True, t=t, mood='scared', look=(-0.6, 0.0), arm=0.2, arm2=0.2)
            return (sc,) + cam((0.3, dy + 1.85, -10.4), (0.2, dy + 1.4, -7.0), t, dur, 0.2, 0.005, 46)
        # ---------------- 10: I love soup
        if key == (10, 0):
            sky_scene(sc, t, 27, cl_y=19.0, ncl=8, clear=(0, 21.5, -7))
            dy = 21.0
            dex(sc, (-0.2, dy, -7.0), DS, 0.0, mood='smile', talk=speak(t), look=(0, 0.2), fly=True, t=t, arm=0.1, arm2=0.6)
            benny(sc, (0.95, dy + 0.5, -7.1), BS, -0.5, fly=True, t=t, mood='flat', look=(-0.6, 0.0), arm=0.2, arm2=0.2, lid=0.3)
            label(sc, (-0.2, dy + 2.95, -7.0), 'I love soup.', 0.18, kind='bubble')
            return (sc,) + cam((0.3, dy + 1.8, -10.6), (0.3, dy + 1.4, -7.0), t, dur, 0.15, 0.005, 46)
        if key == (10, 1):
            sky_scene(sc, t, 27, cl_y=19.0, ncl=8, clear=(0, 21.5, -7))
            dy = 21.0 + 0.9 * ease(t / 0.4)
            dex(sc, (-0.2, dy, -7.0), DS, 0.0, mood='shock', look=(0, 0.6), fly=True, t=t, arm=0.6, arm2=0.6)
            benny(sc, (0.95, dy + 0.5, -7.1), BS, -0.5, fly=True, t=t, mood='flat', look=(-0.6, 0.0), pose='facepalm')
            return (sc,) + cam((0.3, 22.6, -11.4), (0.3, 22.4, -7.0), t, dur, 0.1, 0.01, 48)
        # ---------------- 11: the ankle weights go on Benny
        if key == (11, 0):
            sky_scene(sc, t, 28, cl_y=20.0, ncl=8, clear=(0, 22, -7))
            dy = 22.0
            moved = t > dur * 0.45
            dex(sc, (-0.45, dy, -7.0), DS, 0.5, weights=not moved, mood='flat', look=(0.6, -0.4), fly=True, t=t,
                arm=0.1, arm2=0.1, hold=0.75)
            benny(sc, (0.6, dy + 0.15, -7.1), BS, -0.6, weights=moved, fly=True, t=t, mood='shock' if not moved else 'smile',
                  look=(-0.6, -0.4), arm=1.4, arm2=1.4)
            if moved:
                sparkle(sc, (0.6, dy + 0.35, -7.3), t, 6, 0.35, 0.8)
            return (sc,) + cam((0.4, dy + 1.0, -10.4), (0.1, dy + 0.75, -7.0), t, dur, 0.22, 0.004, 46)
        # ---------------- 12: Benny sinks home, Dex shoots toward the edge
        if key == (12, 0):
            fair(sc, t, 17)
            fair_crowd(sc, t, 29, n=16, look_at=(0, 0.9), cheer=t > dur * 0.6, avoid=(0.0, 1.6, 0.5))
            by = 0.12 + 5.5 * (1 - ease(t / (dur * 0.85)))
            benny(sc, (0.0, by, -1.4), BS, 0.0, weights=True, fly=by > 0.2, t=t, mood='smile', look=(0, 0.5), arm=1.8, arm2=1.8)
            return (sc,) + cam((0.4, 1.4, -6.0), (0.0, 2.6, -1.4), t, dur, 0.1, 0.006, 55)
        if key == (12, 1):
            sky_scene(sc, t, 30, cl_y=17.0, ncl=6, zr=(-6, 6), clear=(0, 19, -11.5))
            dy = 18.5 + 1.0 * u
            dz = -11.0 - 0.8 * u
            dex(sc, (0.0, dy, dz), DS, math.pi - 0.3, weights=False, mood='scared', look=(0.3, -0.9), fly=True, t=t, arm=1.4, arm2=1.4)
            return (sc,) + cam((-2.6, dy + 2.4, dz - 5.0), (0.0, dy + 0.4, dz + 1.0), t, dur, 0.08, 0.012, 55)
        # ---------------- 13: the truest thing
        if key == (13, 0):
            sky_scene(sc, t, 31, cl_y=19.0, ncl=6, zr=(-6, 6), clear=(0, 20, -12))
            dy, dz = 19.6, -12.0
            a = dex(sc, (0.0, dy, dz), DS, 0.0, weights=False, mood='scared', look=(0, 0.1), fly=True, t=t * 0.4, arm=0.1, arm2=0.1)
            tears(sc, a, DS, t)
            return (sc,) + cam((0.15, dy + 1.95, dz - 3.2), (0.0, dy + 1.85, dz), t, dur, 0.3, 0.003, 42)
        if key == (13, 1):
            sky_scene(sc, t, 31, cl_y=19.0, ncl=6, zr=(-6, 6), clear=(0, 20, -12))
            down = ease((t - 0.9) / 1.6) * 0.8
            dy, dz = 19.6 - down, -12.0
            talking = t < 1.0
            a = dex(sc, (0.0, dy, dz), DS, 0.0, weights=False, mood='scared' if t < 1.3 else 'smile', talk=speak(t), look=(0, 0.1),
                    fly=True, t=t * 0.4, arm=0.1, arm2=0.1)
            if t < 1.2:
                tears(sc, a, DS, t)
            label(sc, (0.0, dy + 3.0, dz), "I'm scared too.", 0.17, kind='bubble')
            return (sc,) + cam((0.3, dy + 2.0, dz - 4.0), (0.0, dy + 1.6, dz), t, dur, -0.15, 0.003, 44)
        # ---------------- 14: he comes down next to Benny
        if key == (14, 0):
            fair(sc, t, 17)
            fair_crowd(sc, t, 33, n=16, look_at=(0, 0.9), cheer=t > dur * 0.55, avoid=(0.3, 2.0, 0.5))
            dyy = 0.12 + 3.6 * (1 - ease(t / (dur * 0.75)))
            dex(sc, (0.75, dyy, -1.4), DS, -0.3, weights=False, mood='smile', look=(-0.5, 0.3), fly=dyy > 0.2, t=t, arm=0.6, arm2=0.6)
            benny(sc, (-0.55, 0.12, -1.45), BS, 0.4, weights=True, mood='smile', look=(0.6, 0.6), arm=2.2, arm2=2.2,
                  jump=abs(math.sin(t * 6)) * 0.1)
            if t > dur * 0.6:
                confetti(sc, t, 30, (-3, 3), (-2.5, 0.5), 5.0)
            c0 = (0.6, 4.6, -5.8); c1 = (0.2, 1.7, -5.6)
            return (sc,) + swoop(c0, c1, (0.3, 3.0, -1.4), (0.1, 1.3, -1.4), t, dur, 50)
        # ---------------- 15: no more ankle weights
        if key == (15, 0):
            street(sc, t, 34, cars=False); crowd(sc, t, 35, n=10, xr=(-7, 7), pets=0.5, near=1.0)
            dex(sc, (0.0, 0.12, -1.9), DS, 0.0, weights=False, mood='smile', look=(0, -0.3), arm=0.1)
            free_box(sc, 1.0, -2.1)
            return (sc,) + cam((1.6, 1.1, -7.2), (0.7, 0.7, -1.9), t, dur, 0.12, 0.004, 46)
        if key == (15, 1):
            street(sc, t, 11, cars=False); crowd(sc, t, 36, n=10, xr=(-7, 7), pets=0.4, near=1.0)
            height_chart(sc, 0.0, -1.45)
            dex(sc, (0.0, 0.12, -1.85), DS, 0.0, weights=False, mood='smile', talk=speak(t), look=(0.2, 0.1), arm=0.1, arm2=0.3)
            noob(sc, (-1.5, 0.12, -1.8), 0.9, 0.5, mood='smile', look=(0.6, 0.3), arm=0.1, pose='cheer' if t > 0.9 else None, **FRIEND1)
            noob(sc, (1.55, 0.12 + 0.35 + bob(t, 3), -1.8), 0.9, -0.5, mood='smug', look=(-0.6, 0.3), arm=0.1, walk=t * 4, swing=0.2,
                 **FRIEND2)
            label(sc, (0.0, 3.0, -1.85), "I'm five-one.", 0.17, kind='bubble')
            return (sc,) + cam((0.0, 1.85, -6.0), (0.0, 1.5, -1.8), t, dur, 0.12, 0.005, 48)
        # ---------------- 16: every word is true
        if key == (16, 0):
            porch_scene(sc, t, 0)
            rk = 0.08 * math.sin(t * 2.2)
            rocking_chair(sc, PORCH_X, 0.06, PORCH_Z, 0.0, rk)
            gramps(sc, (PORCH_X, 0.06 + 0.56 - 3 * 0.23 * 0.9 + 0.02, PORCH_Z - 0.05), 0.9, 0.0, sit=True, mood='smug',
                   talk=speak(t), look=(0, 0.1))
            return (sc,) + cam((PORCH_X + 0.3, 1.65, PORCH_Z - 3.4), (PORCH_X, 1.45, PORCH_Z), t, dur, 0.15, 0.004, 46)
        if key == (16, 1):
            porch_scene(sc, t, 0)
            rk = 0.08 * math.sin(t * 2.2)
            rocking_chair(sc, PORCH_X, 0.06, PORCH_Z, 0.0, rk)
            up = ease((t - 0.9) / 1.4) * 0.55
            gramps(sc, (PORCH_X, 0.06 + 0.56 - 3 * 0.23 * 0.9 + 0.02 + up, PORCH_Z - 0.05), 0.9, 0.0, sit=True,
                   mood='smug' if up < 0.3 else 'shock', talk=speak(t), look=(0, 0.1 + up))
            return (sc,) + cam((PORCH_X + 0.3, 1.75, PORCH_Z - 3.7), (PORCH_X, 1.6, PORCH_Z), t, dur, -0.08, 0.004, 46)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('+1 INCH', 0.68, 0.27, 0.45, 9, (0.4, 0.85, 1.0), 130, -0.1)],
    (6, 2): [('EDGE: 300 FT', 0.5, 0.2, 0.05, 9, (1.0, 0.3, 0.3), 110, 0.06)],
    (8, 0): [('+1000 AURA', 0.5, 0.22, 0.05, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (10, 1): [('+2 INCHES', 0.5, 0.24, 0.1, 9, (0.4, 0.85, 1.0), 120, 0.08)],
    (12, 1): [('EDGE: 10 FT', 0.5, 0.2, 0.05, 9, (1.0, 0.3, 0.3), 115, -0.06)],
    (16, 1): [('+1 INCH', 0.5, 0.25, 1.05, 9, (0.4, 0.85, 1.0), 140, 0.1)],
}


def splits(i):
    s = SPLIT.get(i)
    if s is None:
        return []
    return list(s) if isinstance(s, (list, tuple)) else [s]


def shots():
    out = []
    for i in range(N):
        bs = [0.0] + [shot_off(i, p + 1) for p in range(len(splits(i)))] + [D[i]]
        for p in range(len(bs) - 1):
            out.append((i, p, bs[p], bs[p + 1] - bs[p]))
    return out


def speed_lines(ctx, t, a=0.5, dirn=1, vertical=True):
    rng = np.random.default_rng(int(t * 30) % 7 + 1)
    ctx.save()
    for k in range(14):
        x = rng.uniform(0.04, 0.96) * W
        L = rng.uniform(0.12, 0.3) * H
        y = rng.uniform(-0.2, 1.0) * H
        if 0.3 * W < x < 0.7 * W and 0.2 * H < y < 0.8 * H:
            continue
        ctx.set_source_rgba(1, 1, 1, a * rng.uniform(0.3, 0.7))
        ctx.set_line_width(rng.uniform(3, 7))
        ctx.move_to(x, y); ctx.line_to(x, y + L); ctx.stroke()
    ctx.restore()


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
        if (i, part) in SPEED:
            speed_lines(ctx, t, 0.45)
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
            if k % 2 == 0 or (k in (11, 15)) or k % 4 == 3:   # EXCITING: busier hats all the way
                put(_hat(0.045 if k % 4 == 0 else 0.032, seed=k), t0 + sw(k), g)
        if True:                                                 # trap roll into the next bar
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


def check_cam(build, dur, n=7):
    """POLISH: sample the camera across the whole shot and flag cameras that are underground, past the island rim,
    or right on top of their target (they show up as brown/blurry frames that a single mid-shot still misses)."""
    out = []
    for k in range(n):
        t = dur * k / (n - 1)
        _, c, g, _ = build(t)
        c, g = np.array(c, float), np.array(g, float)
        if c[1] < 0.3:
            out.append(f't={t:.2f}s camera height {c[1]:.2f} (underground / in the grass)')
        if c[1] < 5.0 and (c[2] < -8.6 or abs(c[0]) > 16.0):
            out.append(f't={t:.2f}s camera at x={c[0]:.1f} z={c[2]:.1f} is at the island rim (cliff rocks)')
        if np.linalg.norm(c - g) < 0.9:
            out.append(f't={t:.2f}s camera only {np.linalg.norm(c - g):.2f} from its target')
    return sorted(set(out))[:4]


def duck(music_track, voice_track, depth=0.45):
    """POLISH: dip the music ~5 dB under the narration and let it swell back in the gaps (smooth, ~0.25 s)."""
    hop = SR // 50
    n = len(voice_track) // hop
    env = np.array([np.abs(voice_track[k * hop:(k + 1) * hop]).max() if k * hop < len(voice_track) else 0 for k in range(n)])
    on = (env > 0.02).astype(float)
    on = np.convolve(on, np.ones(13) / 13, 'same')
    g = 1 - depth * np.clip(on * 1.5, 0, 1)
    g = np.interp(np.arange(len(music_track)), np.arange(n) * hop, g, right=1.0)
    return (music_track * g).astype(np.float32)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    mode = sys.argv[1]
    SH = shots()
    print('total', round(sum(D), 2), 'shots', len(SH))
    if mode == 'stills':
        rw = int(sys.argv[2]) if len(sys.argv) > 2 else 270
        only = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
        os.environ['SPP'] = '1'
        ims, ends = [], []
        for n_, (i, part, off, dur) in enumerate(SH):
            if only and n_ not in only:
                continue
            b = build_shot(i, part, dur)
            for w in check_cam(b, dur):
                print(f'CAMERA WARN shot {n_} (line {i} part {part}): {w}')
            st = render_scene(f'{OUT}/st.png', 0, b, overlay(i, part, off, b, dur), rw=rw, rh=rw * 16 // 9,
                              times=[dur * 0.6, min(0.08, dur * 0.1), dur * 0.95])
            im = cv2.resize(st[0], (270, 480))
            cv2.putText(im, str(n_), (8, 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
            ims.append(im)
            pair = [cv2.resize(x, (135, 240)) for x in st[1:3]]
            e = np.hstack(pair)
            cv2.putText(e, f'{n_} start|end', (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            ends.append(e)
        while len(ims) % 8:
            ims.append(np.zeros_like(ims[0])); ends.append(np.zeros_like(ends[0]))
        cv2.imwrite(f'{OUT}/sheet.jpg', np.vstack([np.hstack(ims[k:k + 8]) for k in range(0, len(ims), 8)]))
        # POLISH: the first and last frame of every shot (a pushing camera can start inside a tree or a cliff)
        cv2.imwrite(f'{OUT}/sheet_ends.jpg', np.vstack([np.hstack(ends[k:k + 8]) for k in range(0, len(ends), 8)]))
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
        a = music(total, sum(D[:13]) + shot_off(13, 1) + 1.0, bpm=104) * 0.9
        st = 0.0
        vt = np.zeros_like(a)
        for i in range(N):
            v = load_wav(f'{OUT}/vo2/p{i}.wav'); s0 = int(VB[i][0] * SR)
            v = v[s0:]
            p = int((st + LEAD) * SR); vt[p:p + len(v)] += v[:len(vt) - p] * 1.15
            st += D[i]
        a = duck(a, vt) * 1.25 + vt          # music sits under the voice, swells in the pauses
        # no whooshes on cuts (user: no loud/noisy sound effects)
        a /= max(1, np.abs(a).max() / 0.95)
        write_wav(f'{OUT}/audio.wav', a)
        finish(files, f'{OUT}/audio.wav', f'{OUT}/final.mp4')
