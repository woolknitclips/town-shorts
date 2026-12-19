# STORY SPINE (episode 018, mood: SPOOKY)
# HERO: Kip, 13, the town's biggest rule-breaker. WANT: to stay the most-stared-at kid in town (he farms the stone
#   stares for chat - "infinite aura"). FLAW: everything he does is for the camera; he looks at people only to film them.
# STAKES: his title - one midnight every statue in town turns toward the museum: someone is out-breaking him.
# THE TURN (lines 8-9): the scraping thing with the lantern is the museum's oldest statue, a little stone girl who has
#   faced a wall since 1891 - every midnight she sneaks to the window just to see the town. Not a monster; lonely.
# THE CHOICE (10-11): he has the biggest clip of his life on his phone; posting it gets her put in a gift shop. He
#   deletes it - and gives up the clip AND his rule-breaking: he fills out a form (the most Kip-un-like thing).
# CHANGE: he follows the rules now, so no statue stares at him - zero aura, and he is fine with it; he waits at the
#   crosswalk. He has stopped filming and started looking.
# PLANTS: (1) "farms the stares for chat. Infinite aura." -> he deletes the clip; "Nobody stares at Kip anymore."
#   (2) "the oldest statue has faced a wall since 1891" -> the empty pedestal, the small footprints, she faces the window.
#   (3) "every statue turns to stare" -> "Except one. She waves."
# THEME (never said): being looked at is not the same as seeing someone.
# SETUP/JOKE: 0 S, 1 J, 2 J, 3 S(plant), 4 S, 5 J, 6 S, 7 J, 8 S(peak scare), 9 TURN, 10 S, 11 J+CHOICE, 12 J, 13 S(peak), 14 J
import math, sys, os
import numpy as np, cv2
import cairocffi as cairo
import yarn3d
import bscene, rbxcast                 # Blender backend + Roblox-style cast (patches the cast functions)
from yarn3d import Scene, rotm, W, H
from bscene import render_scene
from blocks import *
from blocks import FRONT_Z, BACK_Z, YARD_Z, LANES, ROAD_C, HOUSE_Z, vhouse, vtree, street_lamp, island
from r15 import avatar, town_life, WHITE, flowers, balloon, bench, car, bird, lamp, mailbox
import voxcast as vc
noob = avatar
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from knit import load_wav, boing, write_wav, finish, SR, pluck
yarn3d.RENDERER = 'block'
yarn3d.BLOOM = True

OUT = 'ep22'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time you break a rule, every statue turns to stare.',
         'Jaywalk, and forty stone pigeons give you the look.',
         'Kip, thirteen, farms the stares for chat. Infinite aura.',
         "The museum's oldest statue has faced a wall since 1891.",
         'Then, at midnight, every statue in town turned to the museum.',
         'Someone was out-breaking Kip. He took it personally.',
         'He snuck in. Stone dust. Footprints. Small ones.',
         "Something scraped down the hall. Chat, it's giving haunted.",
         'Then a lantern came around the corner.',
         'The wall statue, nose on the glass. She just wanted to see the town.',
         'Kip filmed it all. Biggest clip of his life.',
         "They'd put her in a gift shop. He deleted it.",
         'Next day, he did something scarier. He filled out a form.',
         'Now she faces the window.',
         'Nobody stares at Kip anymore. Except one. She waves.']
N = len(LINES)
SPLIT = {0: 9, 1: 2, 2: 2, 3: 5, 4: 7, 5: 4, 6: 3, 7: 5, 9: 7, 10: 4, 11: 7, 12: 6, 14: 5}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {13: 1.0}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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




# ---------------------------------------------------------------- cast for this episode (Roblox-style, rbxcast)
VS = vc.VOX_SCALE
NIGHT = (0.42, 0.48, 0.82)
KS = 0.74                                                  # kid scale
KIP = dict(skin='#e2a873', shirt='#1c1c22', jacket='#ff5a1f', pants='#2b3f5c', hat='cap', hatcol='#1f8fff',
           hair='#3b2414')
CLERK = dict(skin='#a8693f', shirt='#f4f1ea', jacket='#5a6f8a', pants='#2a2a30', hat='bun', hair='#111111',
             glasses=True)
JAY = dict(skin='#f2c9a8', shirt='#ffd23f', pants='#3a3a3a', hat='hair', hair='#c94d1a')
WADER = dict(skin='#f5cd8f', shirt='#2ecc71', stripes=True, pants='#22301c', hat='cap', hatcol='#ff4d4d', hair='#6b4226')
STONE, STONE2, STONE3, PED = '#b3b0a8', '#97948c', '#a6a39b', '#cfcac0'
GIRL_S = 0.66


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


# ---------------------------------------------------------------- night lighting (ep16 / ep18 system)
class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, lanterns, phone screens)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.3, 0.34, 0.66), 'dim': (0.42, 0.38, 0.74), 'dark': (0.27, 0.28, 0.56),
         'dusk': (0.86, 0.6, 0.62), 'dream': (0.95, 0.85, 1.05)}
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
    if kind not in ('night', 'dim', 'dark'):
        return _orig_sky(w, h, seed)
    key = (w, h, kind)
    if key in _skies:
        return _skies[key]
    y = np.linspace(0, 1, h)[:, None]
    top, bot = np.array([70, 28, 14], float), np.array([130, 70, 52], float)
    img = np.ascontiguousarray((top * (1 - y) + bot * y)[:, None, :].repeat(w, 1).reshape(h, w, 3))
    rng = np.random.default_rng(5)
    for _ in range(int(w * h / 1400)):
        x, yy = int(rng.uniform(0, w)), int(rng.uniform(0, 0.55) * h)
        b = rng.uniform(90, 200)
        cv2.circle(img, (x, yy), 1, (b, b, b * 0.95), -1)
    moon = np.zeros((h, w), np.float32)
    cv2.circle(moon, (int(0.78 * w), int(0.1 * h)), int(0.06 * w), 1.0, -1)
    halo = cv2.GaussianBlur(moon, (0, 0), w * 0.05)
    img = img * (1 - moon[..., None]) + np.array([200, 235, 250]) * moon[..., None] + 80 * halo[..., None]
    img = np.clip(img, 0, 255)
    _skies[key] = img
    return img


bscene._lin, bscene.sky = _lin2, _sky2


def mark_glow(sc):
    for k, p in enumerate(sc.p):
        if p[1] == yarn3d.EMIT and not isinstance(p[2], Glow):
            sc.p[k] = (p[0], p[1], Glow(p[2])) + tuple(p[3:])


def glow(sc, p, r=0.4, col=(1.0, 0.85, 0.5), a=0.5):
    if not hasattr(sc, 'glows'):
        sc.glows = []
    sc.glows.append((tuple(p), r, col, a))


def beam(sc, p0, p1, r0=0.06, r1=0.6, a=0.28):
    """flashlight cone (drawn in 2D, additive)."""
    if not hasattr(sc, 'beams'):
        sc.beams = []
    sc.beams.append((tuple(p0), tuple(p1), r0, r1, a))


def flick(t, k=0):
    v = 0.8 + 0.2 * math.sin(t * 23 + k * 2.1)
    if (t * 1.1 + k * 0.37) % 1.0 < 0.12:
        v *= 0.35
    return v


def yaw_to(sx, sz, tx, tz):
    """yaw that makes a person/statue at (sx, sz) face the point (tx, tz)."""
    dx, dz = tx - sx, tz - sz
    n = math.hypot(dx, dz) + 1e-9
    for cand in (math.atan2(dx, -dz), math.atan2(-dx, -dz), math.atan2(dx, dz), math.atan2(-dx, dz)):
        f = rotm(cand, 0, 0) @ np.array([0, 0, -1.0])
        if (f[0] * dx + f[2] * dz) / n > 0.999:
            return cand
    return 0.0


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- statues & props
def pedestal(sc, x, y, z, h=0.55, w=0.95, plaque=None):
    V(sc, (x, y + h / 2, z), (w, h, w), PED, 'clean')
    V(sc, (x, y + h + 0.04, z), (w + 0.12, 0.08, w + 0.12), PED, 'clean')
    V(sc, (x, y + 0.04, z), (w + 0.12, 0.08, w + 0.12), PED, 'clean')
    if plaque:
        V(sc, (x, y + h * 0.55, z - w / 2 - 0.01), (w * 0.7, 0.2, 0.02), '#c9a227', 'metal')
        label(sc, (x, y + h * 0.55, z - w / 2 - 0.03), plaque, 0.085, (0.25, 0.18, 0.05))


def statue(sc, pos, s=0.9, yaw=0.0, k=0, ped=0.55, plaque=None, look=(0, 0), mood='flat', arm=0.08, arm2=None,
           hold=0.0, pose=None, live=False):
    """a stone statue of a townsperson on a pedestal. live=False freezes the idle motion (stone)."""
    x, y, z = pos
    if ped > 0:
        pedestal(sc, x, y, z, ped, 0.95 * s / 0.9, plaque)
    hats = ['tophat', 'hair', 'bun', 'cap', 'long', 'hair']
    T0 = vc.T
    if not live:
        vc.T = 1.7 + 0.37 * k
    try:
        a = noob(sc, (x, y + (ped + 0.08 if ped > 0 else 0), z), s, yaw, skin=STONE, shirt=STONE3, pants=STONE2,
                 hat=hats[k % 6], hair=STONE2, hatcol=STONE2, mood=mood, look=look, arm=arm, arm2=arm2, hold=hold,
                 pose=pose, lid=0.0)
    finally:
        vc.T = T0
    return a


def lantern(sc, p, s=1.0, on=1.0):
    x, y, z = p
    V(sc, (x, y + 0.16 * s, z), (0.04 * s, 0.1 * s, 0.04 * s), STONE2)
    V(sc, (x, y, z), (0.2 * s, 0.05 * s, 0.2 * s), STONE2)
    if on > 0:
        V(sc, (x, y - 0.14 * s, z), (0.14 * s, 0.22 * s, 0.14 * s), '#ffe6a0', glow=True)
        glow(sc, (x, y - 0.14 * s, z - 0.05), 0.55 * s, (1.0, 0.8, 0.45), 0.42 * on)
    else:
        V(sc, (x, y - 0.14 * s, z), (0.14 * s, 0.22 * s, 0.14 * s), STONE)
    V(sc, (x, y - 0.28 * s, z), (0.22 * s, 0.05 * s, 0.22 * s), STONE2)


def girl(sc, pos, yaw=0.0, ped=0.55, plaque=None, lit=0.0, live=False, look=(0, 0), mood='flat', wave=0.0, t=0.0,
         lid=0.0):
    """the museum's oldest statue: a little stone girl holding a lantern (1891)."""
    x, y, z = pos
    if ped > 0:
        pedestal(sc, x, y, z, ped, 0.7, plaque)
    T0 = vc.T
    if not live:
        vc.T = 2.3
    try:
        arm2 = 2.2 + 0.35 * math.sin(t * 9) if wave > 0 else 0.25
        a = noob(sc, (x, y + (ped + 0.08 if ped > 0 else 0), z), GIRL_S, yaw, skin=STONE, shirt=STONE3, pants=STONE3,
                 hat='bun', hair=STONE2, hatcol=STONE2, mood=mood, look=look, arm=0.12, arm2=arm2,
                 hold=0.55 if wave <= 0 else 0.0, lid=lid)
    finally:
        vc.T = T0
    R = rotm(yaw, 0, 0)
    sp = np.array([x, y + (ped + 0.08 if ped > 0 else 0), z])
    V(sc, tuple(sp + R @ np.array([0, 0.62, 0]) * GIRL_S / 0.66), (0.62 * GIRL_S / 0.66, 0.5, 0.5 * GIRL_S / 0.66),
      STONE3, R=R)                                                               # little stone dress
    h = a['hand-1'] if wave > 0 else a['hand1']
    lantern(sc, (h[0], h[1] - 0.02, h[2]), 0.8, lit)
    return a


def pigeon(sc, pos, yaw=0.0, s=0.4, k=0):
    T0 = vc.T; vc.T = 1.1 + k * 0.3
    try:
        vc.bird(sc, pos, s, yaw, body=STONE, wing=STONE2, chest=STONE3, beak='#8f8c84', t=0.0)
    finally:
        vc.T = T0


def flashlight(sc, h, tgt, on=1.0, a=0.3, r1=0.7):
    d = np.array(tgt, float) - np.array(h, float); d /= np.linalg.norm(d) + 1e-9
    p0 = np.array(h, float) + d * 0.12
    V(sc, tuple(np.array(h) + d * 0.05), (0.07, 0.07, 0.07), '#2a2a30', 'metal')
    V(sc, tuple(p0), (0.06, 0.06, 0.06), '#fff6d0', glow=True)
    if on > 0:
        beam(sc, p0, tgt, 0.05, r1, a * on)
        glow(sc, tuple(tgt), r1 * 0.9, (1.0, 0.95, 0.8), 0.22 * on)


def skateboard(sc, x, y, z, yaw=0.0):
    sc.push((x, y, z), rotm(yaw, 0, 0), 1.0)
    V(sc, (0, 0.1, 0), (0.34, 0.04, 1.0), '#7d3cff', 'clean')
    for sz in (-0.35, 0.35):
        for sx in (-0.12, 0.12):
            V(sc, (sx, 0.04, sz), (0.06, 0.08, 0.08), '#ffd23f')
    sc.pop()


def kip(sc, pos, s=KS, yaw=0.0, phone_up=False, torch=None, board=False, **kw):
    if board:
        skateboard(sc, pos[0], pos[1], pos[2], yaw)
        pos = (pos[0], pos[1] + 0.13, pos[2])
    kk = dict(KIP); kk.update(kw)
    if phone_up:
        kk.setdefault('arm2', 1.0); kk.setdefault('hold', 0.85)
    if torch is not None:
        kk.setdefault('hold', 0.6)
    a = noob(sc, pos, s, yaw, **kk)
    if phone_up:
        h = a['hand1']
        phone(sc, (h[0], h[1] + 0.1, h[2] - 0.08), yaw, 1.4, 0.9)
        glow(sc, (h[0], h[1] + 0.1, h[2] - 0.12), 0.25, (0.6, 0.85, 1.0), 0.3)
    if torch is not None:
        h = a['hand-1']
        flashlight(sc, h, torch)
    return a


def fountain(sc, x, z, t):
    sc.cyl((x, 0.25, z), 1.15, 0.25, '#cfcac0', SMOOTH, round_=0.05)
    sc.cyl((x, 0.36, z), 1.0, 0.16, '#5fb8e8', SMOOTH, round_=0.02)
    sc.cyl((x, 0.8, z), 0.18, 0.5, '#cfcac0', SMOOTH, round_=0.04)
    sc.cyl((x, 1.3, z), 0.5, 0.06, '#cfcac0', SMOOTH, round_=0.03)
    for k in range(8):
        a = k / 8 * 2 * math.pi + t
        ph = (t * 1.6 + k / 8) % 1
        sc.ell((x + 0.35 * math.cos(a) * (0.5 + ph), 1.35 + 0.4 * math.sin(math.pi * ph), z + 0.35 * math.sin(a) * (0.5 + ph)),
               (0.05, 0.07, 0.05), '#bfe8ff', SMOOTH)


def sign_post(sc, x, z, text, col='#c0392b', tcol=(1, 1, 1), y=1.5, w=0.5):
    V(sc, (x, y / 2, z), (0.06, y, 0.06), '#5a5a62', 'metal')
    signboard(sc, (x, y + 0.12, z - 0.04), w, 0.16, col, text, tcol, 0.14)


def carousel(sc, x, z, t, s=1.0):
    sc.push((x, 0, z), rotm(t * 0.6, 0, 0), s)
    sc.cyl((0, 0.15, 0), 1.6, 0.15, '#f4e1c0', SMOOTH, round_=0.04)
    for k in range(8):
        a = k / 8 * 2 * math.pi
        px, pz = 1.2 * math.cos(a), 1.2 * math.sin(a)
        V(sc, (px, 1.1, pz), (0.05, 1.9, 0.05), '#d4af37', 'metal')
        sc.ell((px, 0.8 + 0.15 * math.sin(t * 3 + k), pz), (0.28, 0.2, 0.12), ['#f4f1ea', '#ff8fd1', '#9fc5e8'][k % 3], SMOOTH,
               R=rotm(a + math.pi / 2, 0, 0))
    sc.cyl((0, 2.15, 0), 1.75, 0.12, '#e8322b', SMOOTH, round_=0.05)
    sc.ell((0, 2.4, 0), (1.6, 0.55, 1.6), '#ffd23f', SMOOTH)
    for k in range(14):
        a = k / 14 * 2 * math.pi
        sc.ell((1.75 * math.cos(a), 2.05, 1.75 * math.sin(a)), (0.06, 0.06, 0.06), ['#fff1a8', '#ffb0d0', '#a8e0ff'][k % 3],
               yarn3d.EMIT)
    sc.pop()


# ---------------------------------------------------------------- sets
def statues_plaza(sc, t, look=None, k0=0, turn=1.0, front=True):
    """statues on pedestals around the town square. look = (x, z) point they stare at (blended by turn)."""
    spots = [(-2.3, 2.9), (2.3, 2.9), (-2.9, 0.3), (2.9, 0.3)] + ([(-2.9, -2.35)] if front else [])
    for k, (x, z) in enumerate(spots):
        y0 = 0.12 if z < -1.3 else 0.03
        yw = 0.0
        if look is not None:
            yw = yaw_to(x, z, look[0], look[1]) * turn
        statue(sc, (x, y0, z), 0.82, yw, k + k0, 0.5)


def town_square(sc, t, seed, night=False, people=True, avoid=None, fountain_on=True):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=not night, kids=not night, benches=True, sky=True)
    if fountain_on:
        fountain(sc, 0.0, 1.0, t)
    if people and not night:
        crowd(sc, t, seed + 1, n=16, xr=(-8, 8), pets=0.6, near=3.0, far=6.5, avoid=avoid)


def museum_ext(sc, t, kind='day', door_sign=False, girl_window=False, girl_wave=0.0, win_glow=0.0, people=True, seed=3):
    island(sc, '#2f7a2a')
    V(sc, (0, 0.01, -0.6), (34, 0.02, 3.6), '#4e515a', 'clean')                         # road
    for x in np.arange(-15, 16, 2.0):
        V(sc, (x, 0.025, -0.6), (0.9, 0.01, 0.1), '#f4f1c8', 'clean')
    V(sc, (0, 0.06, -2.9), (34, 0.12, 0.9), '#cdc7bc', 'clean')                         # front sidewalk
    V(sc, (0, 0.04, 2.6), (34, 0.08, 2.8), '#d2c8b8', 'clean')                          # museum square
    FZ = 5.0
    # facade with an opening for the right window (girl_window)
    V(sc, (0, 1.95, FZ + 1.6), (8.4, 3.6, 3.2), '#efe9dc', 'clean') if not girl_window else None
    if girl_window:
        V(sc, (-1.2, 1.95, FZ + 1.6), (6.0, 3.6, 3.2), '#efe9dc', 'clean')
        V(sc, (3.6, 1.95, FZ + 1.6), (1.2, 3.6, 3.2), '#efe9dc', 'clean')
        V(sc, (2.4, 0.7, FZ + 1.6), (1.2, 1.1, 3.2), '#efe9dc', 'clean')
        V(sc, (2.4, 3.35, FZ + 1.6), (1.2, 0.8, 3.2), '#efe9dc', 'clean')
        V(sc, (2.4, 1.95, FZ + 1.8), (1.2, 1.7, 2.8), '#5a4a3a', 'clean')               # dim room behind
        girl(sc, (2.4, 0.0, FZ + 0.45), 0.0, ped=1.15, live=True, mood='smile', wave=girl_wave, t=t,
             look=(-0.3, -0.2))
    V(sc, (0, 3.95, FZ + 1.4), (9.0, 0.4, 3.6), '#e2dccd', 'clean')                     # cornice
    V(sc, (0, 4.45, FZ + 1.2), (7.0, 0.6, 3.0), '#e8e2d4', 'clean')                     # pediment block
    V(sc, (0, 4.9, FZ + 1.0), (4.6, 0.4, 2.6), '#e8e2d4', 'clean')
    for k, x in enumerate((-3.4, -2.0, -0.7, 0.7, 2.0, 3.4)):                           # columns
        if girl_window and abs(x - 2.4) < 1.0:
            continue
        sc.cyl((x, 1.95, FZ - 0.35), 0.24, 1.8, '#f6f1e6', SMOOTH, round_=0.04)
        V(sc, (x, 3.7, FZ - 0.35), (0.62, 0.16, 0.62), '#e2dccd', 'clean')
    for k in range(3):                                                                  # steps
        V(sc, (0, 0.1 + 0.1 * k, FZ - 1.3 + 0.3 * k), (6.0 - 0.3 * k, 0.2, 0.6), '#ddd6c8', 'clean')
    V(sc, (0, 1.2, FZ - 0.02), (1.3, 2.2, 0.06), '#6b4226', 'plank')                    # door
    signboard(sc, (0, 4.45, FZ - 0.32), 2.1, 0.3, '#2f3a5a', 'TOWN MUSEUM', (1, 0.95, 0.8), 0.36)
    if door_sign:
        V(sc, (0, 1.5, FZ - 0.07), (0.6, 0.24, 0.02), '#f4f1ea')
        label(sc, (0, 1.5, FZ - 0.09), 'CLOSED', 0.13, (0.75, 0.1, 0.1))
    if win_glow > 0:                                                                    # a faint lit window (night)
        V(sc, (-2.7, 2.2, FZ - 0.04), (0.7, 1.0, 0.02), '#ffd77a', glow=True)
        glow(sc, (-2.7, 2.2, FZ - 0.3), 0.6, (1.0, 0.8, 0.45), 0.3 * win_glow * flick(t, 3))
    else:
        V(sc, (-2.7, 2.2, FZ - 0.04), (0.7, 1.0, 0.02), '#2a3a5a' if kind != 'day' else '#8fc3e6')
    for x in (-10.0, 9.5):
        vhouse(sc, x, 6.6, int(abs(x)), s=1.0, porch=True)
    for x, z in ((-6.4, 4.5), (6.4, 4.6), (-7.2, 8.5), (7.5, 8.8), (-12.5, 3.6), (12.5, 3.8)):
        vtree(sc, x, z, 1.1, int(x))
    for x in (-5.2, 5.2):
        street_lamp(sc, x, -2.2)
        if kind != 'day':
            glow(sc, (x, 2.8, -2.2), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, int(x)))
    if people and kind == 'day':
        crowd(sc, t, seed, n=12, xr=(-8, 8), pets=0.6, near=-4.0, far=-1.0, avoid=(0, 2.2, 0))
        rng = np.random.default_rng(seed + 9)
        for k, (x, z) in enumerate(((-2.2, 3.4), (1.8, 3.2), (-4.6, 2.2), (4.4, 2.0))):
            noob(sc, (x, 0.08, z), 0.82, 0.4 * math.sin(k * 2), mood='smile', walk=t * 7 + k, swing=0.7,
                 look=(0.3, 0.3), **rperson(rng))


HALL_W, HALL_D = 3.4, 3.0
WIN_X = (-1.75, -0.25)
WIN_Y = (1.25, 2.75)
DOOR_X = (1.05, 2.05)


def hall(sc, t, kind='day', door_glow=0.0, outside=True, exhibits=True, empty_ped=False, girl_home=True,
         gift_shop=False, visitors=0):
    """museum hall: back wall with a window (left) and a doorway (right); exhibits on pedestals."""
    W_, D_ = HALL_W, HALL_D
    wall, trim = '#e9e2d0', '#c9b896'
    sc.box((0, -0.05, 0), (W_ + 1, 0.05, D_ + 3), '#b89a72', SMOOTH, round_=0.0)            # floor
    for k in range(-4, 5):
        V(sc, (k * 0.8, 0.002, 0), (0.02, 0.004, 2 * D_ + 5), '#a8885e')
    sc.box((W_, 2.2, 0), (0.1, 2.2, D_), wall, SMOOTH, round_=0.0)
    sc.box((-W_, 2.2, 0), (0.1, 2.2, D_), wall, SMOOTH, round_=0.0)
    sc.box((0, 4.45, 0), (W_ + 0.1, 0.05, D_), '#f4efe2', SMOOTH, round_=0.0)                # ceiling
    segs = [(-W_, WIN_X[0], 0, 4.4), (WIN_X[0], WIN_X[1], 0, WIN_Y[0]), (WIN_X[0], WIN_X[1], WIN_Y[1], 4.4),
            (WIN_X[1], DOOR_X[0], 0, 4.4), (DOOR_X[0], DOOR_X[1], 2.45, 4.4), (DOOR_X[1], W_, 0, 4.4)]
    for x0, x1, y0, y1 in segs:
        sc.box(((x0 + x1) / 2, (y0 + y1) / 2, D_), ((x1 - x0) / 2, (y1 - y0) / 2, 0.1), wall, SMOOTH, round_=0.0)
    V(sc, (0, 0.1, D_ - 0.11), (2 * W_, 0.2, 0.02), trim)
    wx = (WIN_X[0] + WIN_X[1]) / 2; wy = (WIN_Y[0] + WIN_Y[1]) / 2
    V(sc, (wx, WIN_Y[0] - 0.05, D_ - 0.14), (1.7, 0.1, 0.3), '#f4f2ec')                      # sill
    V(sc, (wx, wy, D_ - 0.02), (0.06, 1.5, 0.05), '#f4f2ec')                                  # mullions
    V(sc, (wx, wy, D_ - 0.02), (1.5, 0.06, 0.05), '#f4f2ec')
    for x in WIN_X:
        V(sc, (x, wy, D_ - 0.02), (0.08, 1.6, 0.22), '#f4f2ec')
    for y in WIN_Y:
        V(sc, (wx, y, D_ - 0.02), (1.6, 0.08, 0.22), '#f4f2ec')
    for x in DOOR_X:                                                                          # door frame
        V(sc, (x, 1.25, D_ - 0.12), (0.12, 2.5, 0.28), '#8a5a33', 'plank')
    V(sc, ((DOOR_X[0] + DOOR_X[1]) / 2, 2.5, D_ - 0.12), (1.2, 0.12, 0.28), '#8a5a33', 'plank')
    dx = (DOOR_X[0] + DOOR_X[1]) / 2
    sc.box((dx, 1.3, D_ + 1.6), (1.5, 1.3, 0.1), '#2a2a34' if kind != 'day' else '#d9d0bc', SMOOTH, round_=0.0)  # corridor
    sc.box((dx - 0.62, 1.3, D_ + 0.8), (0.05, 1.3, 0.8), '#2a2a34' if kind != 'day' else '#d9d0bc', SMOOTH, round_=0.0)
    sc.box((dx + 0.62, 1.3, D_ + 0.8), (0.05, 1.3, 0.8), '#2a2a34' if kind != 'day' else '#d9d0bc', SMOOTH, round_=0.0)
    if door_glow > 0:
        V(sc, (dx + 0.45, 1.2, D_ + 0.6), (0.06, 2.0, 0.9), '#ffcf80', glow=True)
        glow(sc, (dx + 0.3, 1.2, D_ + 0.3), 0.6 + 0.6 * door_glow, (1.0, 0.78, 0.4), 0.45 * door_glow)
    signboard(sc, (-1.6, 3.7, D_ - 0.12), 1.2, 0.24, '#2f3a5a', 'HALL OF TOWN HISTORY', (1, 0.95, 0.8), 0.17)
    # exhibits
    if exhibits:
        V(sc, (2.6, 2.6, D_ - 0.14), (1.0, 0.8, 0.06), '#d4af37', 'metal')                    # painting
        V(sc, (2.6, 2.6, D_ - 0.18), (0.86, 0.66, 0.02), '#7aa0c8')
        V(sc, (2.6, 2.45, D_ - 0.19), (0.86, 0.3, 0.01), '#4a9a3c')
        pedestal(sc, 2.4, 0.0, 1.2, 0.9, 0.6, 'VASE, 1902')
        sc.ell((2.4, 1.32, 1.2), (0.22, 0.3, 0.22), '#3a6fb0', SMOOTH)
        sc.cyl((2.4, 1.66, 1.2), 0.09, 0.06, '#3a6fb0', SMOOTH)
        V(sc, (-3.28, 2.5, -0.6), (0.06, 0.8, 1.0), '#d4af37', 'metal')                        # painting, left wall
        V(sc, (-3.24, 2.5, -0.6), (0.02, 0.66, 0.86), '#c98a5c')
        for x in (1.1, 3.0):                                                                   # rope stanchions
            V(sc, (x, 0.45, 0.4), (0.06, 0.9, 0.06), '#d4af37', 'metal')
        V(sc, (2.05, 0.8, 0.4), (1.9, 0.05, 0.05), '#a3161a')
    # the girl's original spot: left wall, facing the wall
    if girl_home:
        girl(sc, (-2.65, 0.0, 0.9), yaw_to(-2.65, 0.9, -3.5, 0.9), ped=0.55, plaque='GIRL WITH LANTERN, 1891')
    elif empty_ped:
        pedestal(sc, -2.65, 0.0, 0.9, 0.55, 0.7, 'GIRL WITH LANTERN, 1891')
    if gift_shop:
        signboard(sc, (1.6, 3.3, D_ - 0.13), 0.9, 0.22, '#c0392b', 'GIFT SHOP', (1, 1, 1), 0.22)
        V(sc, (2.3, 0.55, 2.4), (1.6, 1.1, 0.5), '#8a5a33', 'plank')                          # shelf with figurines
        for k in range(6):
            x = 1.7 + 0.24 * k
            V(sc, (x, 1.18, 2.35), (0.1, 0.16, 0.1), STONE)
            V(sc, (x, 1.31, 2.35), (0.09, 0.09, 0.09), STONE3)
        label(sc, (2.3, 0.75, 2.13), '$19.99', 0.12, (1, 1, 0.8))
    if outside:
        sc.box((0, -0.02, D_ + 7), (12, 0.05, 6), '#2f7a2a', SMOOTH, round_=0.0)
        carousel(sc, -1.2, 9.5, t, 1.0)
        for k, x in enumerate((-6.0, 3.2, 6.8)):
            vhouse(sc, x, 11.0 + 0.6 * (k % 2), k + 2, s=1.0, porch=False)
        for x, z in ((-3.8, 7.5), (2.0, 7.0), (4.6, 13.5)):
            vtree(sc, x, z, 1.1, int(x))
        if kind != 'day':
            for k in range(10):
                glow(sc, (-1.2 + 1.75 * math.cos(k / 10 * 6.28 + t * 0.6), 2.05, 9.5 + 1.75 * math.sin(k / 10 * 6.28 + t * 0.6)),
                     0.3, [(1, 0.9, 0.6), (1, 0.6, 0.8), (0.6, 0.85, 1)][k % 3], 0.35)
    rng = np.random.default_rng(41)
    for k in range(visitors):
        x, z = [(2.5, 0.3), (-1.4, -2.4), (2.9, -1.7), (-2.4, -1.2), (1.6, -2.6)][k]
        p = rperson(rng)
        noob(sc, (x, 0.0, z), 0.8 if k % 2 else KS, [math.pi, 0.6, math.pi - 0.4, 0.9, -0.5][k], mood='smile',
             look=(0.3, 0.3), walk=t * 6 + k, swing=0.4 if k in (1, 3) else 0.0, **p)


def footprints(sc, t, n=7, x0=-2.0, z0=0.6, x1=0.4, z1=2.2):
    for k in range(n):
        u = k / (n - 1)
        x = x0 + (x1 - x0) * u + (0.08 if k % 2 else -0.08)
        z = z0 + (z1 - z0) * u
        sc.ell((x, 0.006, z), (0.09, 0.006, 0.14), '#f4f0e6', SMOOTH)
        sc.ell((x, 0.008, z - 0.1), (0.06, 0.006, 0.05), '#f4f0e6', SMOOTH)
    rng = np.random.default_rng(3)
    for k in range(20):
        sc.ell((rng.uniform(x0, x1), 0.006, rng.uniform(z0, z1)), (0.02, 0.004, 0.02), '#cfcac0', SMOOTH)


def house_lights(sc, seed, on=1.0, xr=(-20, 20)):
    """warm porch lights and windows on the front-row houses of suburb(seed) (on = 0..1)."""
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


def bedroom(sc, t):
    room(sc, '#3c4f7a', '#8a6a4a')
    V(sc, (-1.6, 0.3, 1.6), (2.0, 0.6, 1.4), '#7a5232', 'plank')
    V(sc, (-1.6, 0.65, 1.6), (1.9, 0.14, 1.3), '#f4f1ea')
    V(sc, (-1.6, 0.75, 1.45), (1.8, 0.12, 1.0), '#ff5a1f', 'stripe', '#c94d1a')
    wx, wy, wz = 1.2, 2.0, 2.88
    V(sc, (wx, wy, wz), (1.5, 1.3, 0.06), '#f4f2ec')
    V(sc, (wx, wy, wz - 0.04), (1.3, 1.1, 0.02), '#16213e', 'clean')
    V(sc, (wx, wy, wz - 0.06), (0.05, 1.1, 0.01), '#f4f2ec')
    for k in range(5):
        V(sc, (wx - 0.45 + 0.22 * k, wy + 0.3 + 0.12 * (k % 2), wz - 0.05), (0.03, 0.03, 0.01), '#fff6c8', glow=True)
    V(sc, (wx + 0.25, wy - 0.25, wz - 0.055), (0.12, 0.34, 0.01), '#0c0f1c')              # a statue silhouette, turning
    V(sc, (wx + 0.25, wy - 0.02, wz - 0.055), (0.12, 0.12, 0.01), '#0c0f1c')
    V(sc, (-2.6, 2.0, 2.86), (0.9, 0.6, 0.02), '#7d3cff')                                    # poster
    label(sc, (-2.6, 2.0, 2.83), 'NO RULES', 0.14, (1, 1, 1))
    V(sc, (2.4, 0.4, 2.2), (0.6, 0.8, 0.6), '#8a5a33', 'plank')
    V(sc, (2.4, 0.92, 2.2), (0.36, 0.24, 0.16), '#1c1c22')
    V(sc, (2.4, 0.92, 2.11), (0.28, 0.12, 0.01), '#ff4d4d', glow=True)
    label(sc, (2.4, 0.92, 2.09), '12:00', 0.08, (0.3, 0.05, 0.05))
    skateboard(sc, 2.6, 0.0, 0.8, 0.9)
    vc.cat(sc, (-1.2, 0.82, 1.4), 0.55, 0.3, fur='#555555', t=t, lid=0.0, look=(0.5, 0.3))


def town_hall(sc, t):
    room(sc, '#e8e0cc', '#9a7a5a')
    signboard(sc, (0, 3.6, 2.86), 1.3, 0.3, '#2f3a5a', 'TOWN HALL', (1, 0.95, 0.8), 0.36)
    signboard(sc, (-2.2, 2.9, 2.86), 0.6, 0.2, '#c0392b', 'FORMS', (1, 1, 1), 0.2)
    V(sc, (0, 0.55, 1.2), (3.2, 1.1, 0.6), '#8a5a33', 'plank')                            # counter
    V(sc, (0, 1.12, 1.2), (3.3, 0.06, 0.7), '#c9b896')
    for k, (x, n) in enumerate(((-1.3, 9), (1.3, 14), (-2.0, 5))):                        # form stacks
        for j in range(n):
            V(sc, (x + 0.01 * math.sin(j), 1.17 + 0.03 * j, 1.15), (0.42, 0.025, 0.3), '#f8f8f4')
    V(sc, (2.6, 1.0, 2.6), (0.7, 2.0, 0.5), '#6a6a72', 'metal')                           # filing cabinet
    for j in range(3):
        V(sc, (2.6, 0.5 + 0.6 * j, 2.34), (0.6, 0.5, 0.02), '#7a7a82', 'metal')
    statue(sc, (-2.7, 0.0, 2.3), 0.7, 0.0, 0, 0.5)                                         # mayor bust, unimpressed
    pedestal(sc, 2.0, 0.0, -0.2, 0.8, 0.5)
    vc.dog(sc, (-1.6, 0.0, 0.1), 0.6, 0.6, fur='#c98a4b', t=t, look=(0.6, 0.3))           # someone's dog in line


# ---------------------------------------------------------------- shots
TINT = {}
KIND = {}
for _k in [(4, 0), (4, 1), (5, 1), (6, 0)]:
    KIND[_k] = 'night'
for _k in [(5, 0), (6, 1), (7, 0), (7, 1), (8, 0), (9, 0), (9, 1), (10, 0), (10, 1), (11, 1)]:
    KIND[_k] = 'dark'
KIND[(11, 0)] = 'dream'
FOG = {(4, 0): 0.6, (4, 1): 0.7, (5, 1): 0.5, (6, 0): 0.65, (6, 1): 0.25, (7, 0): 0.3, (8, 0): 0.35}
DIST = {(14, 1): 1.0, (10, 0): 1.0, (0, 0): 1.0, (3, 0): 1.0, (9, 1): 1.0, (12, 1): 1.15, (1, 1): 1.2}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.5)

    def b(t):
        LIGHT['kind'] = KIND.get((i, part), 'day')
        sc, c, g, fov = inner(t)
        mark_glow(sc)
        c, g = np.array(c, float), np.array(g, float)
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def wt_local(i, w, off):
    return WT[i][w][1] - off


def walkers(sc, t, seed, xs=(-5, -2.5, 3.5, 6), z=-1.2, sp=0.7, s=0.85):
    rng = np.random.default_rng(seed)
    for k, x0 in enumerate(xs):
        d = 1 if k % 2 == 0 else -1
        x = (x0 + d * sp * t + 9) % 18 - 9
        p = rperson(rng)
        noob(sc, (x, 0.12, z - 0.15 * (k % 2)), s, d * 0.5 * math.pi * 0.9, walk=t * 8 * sp + k, swing=1.0,
             mood='smile', look=(0, 0.2), **p)
        if k % 2 == 0:
            vc.dog(sc, (x + d * 0.6, 0.12, z - 0.3), 0.5, d * math.pi / 2, fur=['#c98a4b', '#f2f2f2', '#3b2a20'][k % 3], t=t)


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; sc.glows = []; sc.beams = []; u = t / max(dur, 0.1)
        sc.fog = FOG.get((i, part), 0.0)
        # ---------------- 0: the rule
        if i == 0 and part == 0:            # island -> the town square: statues, fountain, people
            town_square(sc, t, 0, avoid=(0, 2.0, 0))
            statues_plaza(sc, t)
            walkers(sc, t, 2, xs=(-6.5, -3.2, 3.0, 6.2), z=-1.95, s=0.82)
            return (sc,) + zoom_in(t, dur, (0.6, 2.6, -7.4), (0.0, 1.3, 1.0), start_c=(-6, 38, -30), start_g=(0, 0, 4))
        if i == 0 and part == 1:            # a man wades into the fountain ("NO WADING") - every statue turns
            town_square(sc, t, 0, avoid=(0, 2.0, 0))
            tgt = (0.0, 1.0)
            statues_plaza(sc, t, look=(0.0, 1.0), turn=ease(t / 0.6))
            noob(sc, (0.15, 0.28, 0.55), 0.85, 0.0, mood='shock' if t > 0.5 else 'smile', arm=1.0 if t > 0.5 else 0.2,
                 arm2=1.0 if t > 0.5 else 0.2, look=(-0.6 * math.sin(t * 3), 0.2), **WADER)
            sign_post(sc, 1.5, 0.0, 'NO WADING', '#c0392b')
            vc.duck(sc, (-0.5, 0.45, 1.3), 0.45, 0.6, t=t)
            return (sc,) + cam((1.4, 2.0, -5.4), (0.1, 1.2, 0.8), t, dur, 0.18, 0.006, 50)
        # ---------------- 1: jaywalk -> forty stone pigeons
        if i == 1 and part == 0:
            street(sc, t, 4, cars=False)
            crowd(sc, t, 5, n=12, xr=(-8, 8), pets=0.5, near=3.0, far=6.5)
            jx = -1.4 + 1.6 * u
            noob(sc, (jx, 0.0, 0.2), 0.88, -math.pi / 2 + 0.4, mood='smug', walk=t * 7, swing=1.0, look=(-0.5, 0.2), **JAY)
            car(sc, -3.6, LANES[0], '#e8322b', 1, 0.0)
            car(sc, 3.4, LANES[1], '#3a6fb0', -1, 0.0)
            sign_post(sc, 1.9, -2.4, "DON'T WALK", '#2a2a30', (1, 0.4, 0.2), 1.8, 0.55)
            return (sc,) + cam((0.6, 2.2, -6.8), (0.0, 1.0, 0.0), t, dur, 0.15, 0.006, 50)
        if i == 1 and part == 1:            # a ledge full of stone pigeons, all turned to stare at him
            street(sc, t, 4, cars=False)
            V(sc, (0, 0.5, -2.45), (6.0, 0.9, 0.5), '#cfcac0', 'clean')                     # low stone wall
            jx = 0.2 + 0.6 * u
            noob(sc, (jx, 0.0, 0.8), 0.88, -0.3, mood='shock', arm=0.4, arm2=0.4, look=(0, 0.3), lid=0.0, **JAY)
            k = 0
            for row, (y, z) in enumerate(((0.95, -2.35), (0.95, -2.6))):
                for x in np.arange(-2.4, 2.5, 0.55):
                    xx = x + 0.27 * row
                    pigeon(sc, (xx, y, z), yaw_to(xx, z, jx, 0.8), 0.42, k); k += 1
            for x in (-1.6, 1.4):                                                           # more on a lamp arm
                pigeon(sc, (x, 2.4, -1.6), yaw_to(x, -1.6, jx, 0.8), 0.38, k); k += 1
            V(sc, (0, 2.3, -1.6), (4.0, 0.08, 0.12), '#2a2a30', 'metal')
            return (sc,) + swoop((-1.6, 1.25, -4.6), (1.2, 1.35, -4.4), (0.0, 1.0, -2.2), (0.3, 1.0, -1.8), t, dur, 46, 0.004)
        # ---------------- 2: Kip farms the stares
        if i == 2 and part == 0:
            town_square(sc, t, 6, avoid=(0, 2.0, 0))
            statues_plaza(sc, t, look=(-0.4, -1.0))
            kip(sc, (-0.4, 0.12, -1.0), yaw=0.15, phone_up=True, mood='smug', talk=speak(t), board=True,
                look=(0.0, 0.3))
            return (sc,) + cam((0.2, 1.4, -3.6), (-0.4, 1.1, -1.0), t, dur, 0.18, 0.006, 46)
        if i == 2 and part == 1:            # skating the fountain rim ("NO SKATING"), every statue staring
            town_square(sc, t, 6, avoid=(0, 2.5, 0))
            a = -2.4 + 2.2 * u
            kx, kz = 1.25 * math.cos(a), 1.0 + 1.25 * math.sin(a)
            statues_plaza(sc, t, look=(kx, kz))
            kip(sc, (kx, 0.5, kz), yaw=a + math.pi, phone_up=True, mood='smug', board=True, pose=None, look=(0, 0.3))
            sign_post(sc, -1.9, -0.6, 'NO SKATING', '#c0392b')
            rng = np.random.default_rng(66)
            for k, (x, z) in enumerate(((-2.6, -1.9), (2.4, -1.9))):
                noob(sc, (x, 0.12, z), 0.82, yaw_to(x, z, kx, kz), mood='flat', arm=0.1, look=(0, 0.2), **rperson(rng))
            label(sc, (-2.6, 2.2, -1.9), 'not again.', 0.17, kind='bubble')
            return (sc,) + swoop((-2.4, 2.4, -5.6), (1.6, 2.2, -5.4), (kx, 1.2, kz), (kx, 1.2, kz), t, dur, 50, 0.006)
        # ---------------- 3: the museum's oldest statue faces a wall
        if i == 3 and part == 0:
            museum_ext(sc, t, 'day')
            pedestal(sc, -3.2, 0.08, 3.6, 0.5, 0.85); pedestal(sc, 3.2, 0.08, 3.6, 0.5, 0.85)
            statue(sc, (-3.2, 0.08, 3.6), 0.8, 0.0, 1, 0); statue(sc, (3.2, 0.08, 3.6), 0.8, 0.0, 2, 0)
            return (sc,) + zoom_in(t, dur, (0.0, 2.6, -6.2), (0.0, 2.2, 3.0), start_c=(-4, 34, -26), start_g=(0, 0, 5))
        if i == 3 and part == 1:
            hall(sc, t, 'day', visitors=3)
            return (sc,) + cam((-0.2, 1.9, -2.6), (-2.5, 1.0, 1.0), t, dur, 0.22, 0.004, 48)
        # ---------------- 4: midnight - every statue turns toward the museum
        if i == 4 and part == 0:            # a statue on the night street slowly turning its head
            street(sc, t, 8, cars=False, kids=False)
            house_lights(sc, 8, 0.6)
            yw = 2.0 * ease((t - 0.3) / 1.6)
            statue(sc, (0.0, 0.12, -2.0), 0.95, yw * 0.55, 0, 0.6, look=(0.6 * ease((t - 0.3) / 1.6), 0))
            for x in (-6.5, 6.5):
                glow(sc, (x, 2.8, -2.55), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, int(x)))
            vc.cat(sc, (-1.4, 0.12, -2.2), 0.55, 0.6, fur='#555555', t=t, look=(0.7, 0.3), lid=0.0)
            return (sc,) + cam((-0.8, 2.0, -5.2), (0.0, 1.9, -2.0), t, dur, 0.25, 0.003, 46)
        if i == 4 and part == 1:            # behind a row of statues, all facing the museum; one window glows
            museum_ext(sc, t, 'night', win_glow=1.0, people=False)
            for k, (x, z) in enumerate(((-2.6, -2.9), (2.4, -2.9), (-5.4, 0.8), (5.2, 0.9), (0.0, 1.6))):
                statue(sc, (x, 0.12 if z < -2 else 0.06, z), 0.82, yaw_to(x, z, -2.7, 5.0), k + 1, 0.5)
            return (sc,) + cam((0.4, 2.6, -7.6), (-0.6, 2.0, 3.0), t, dur, 0.14, 0.003, 50)
        # ---------------- 5: someone was out-breaking Kip
        if i == 5 and part == 0:
            bedroom(sc, t)
            kip(sc, (0.4, 0.0, 0.9), yaw=0.0, phone_up=True, mood='shock', lid=0.0, look=(0.3, -0.2))
            return (sc,) + cam((0.5, 1.9, -1.9), (0.4, 1.5, 0.9), t, dur, 0.2, 0.003, 48)
        if i == 5 and part == 1:            # night street: Kip points at the museum; the statue beside him ignores him
            street(sc, t, 9, cars=False, kids=False)
            house_lights(sc, 9, 0.6)
            kip(sc, (-0.5, 0.12, -1.9), yaw=-0.35, mood='angry', talk=0.0, pose='point', look=(-0.3, 0.1))
            statue(sc, (1.2, 0.12, -2.0), 0.85, yaw_to(1.2, -2.0, 9.0, 3.0), 3, 0.5)
            label(sc, (-0.5, 2.3, -1.9), 'out-breaking ME?', 0.17, kind='bubble')
            for x in (-6.5, 6.5):
                glow(sc, (x, 2.8, -2.55), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, int(x)))
            return (sc,) + cam((0.6, 1.7, -5.2), (0.2, 1.3, -1.9), t, dur, 0.2, 0.005, 48)
        # ---------------- 6: he sneaks in - stone dust, footprints, small ones
        if i == 6 and part == 0:            # up the museum steps; the two door statues turn to stare at HIM
            museum_ext(sc, t, 'night', door_sign=True, people=False)
            kz = 3.4 + 0.9 * u
            kip(sc, (0.4, 0.12 + 0.25 * u, kz), yaw=math.pi + 0.3, mood='sad', walk=t * 6, swing=0.6,
                torch=(0.0, 1.0, 5.0), look=(0, 0))
            for k, x in enumerate((-3.2, 3.2)):
                statue(sc, (x, 0.08, 3.6), 0.8, yaw_to(x, 3.6, 0.4, kz) * ease(t / 0.8), k + 1, 0.5)
            return (sc,) + cam((1.6, 2.4, -1.6), (0.3, 1.2, 4.0), t, dur, 0.2, 0.004, 50)
        if i == 6 and part == 1:            # low: the footprints in the flashlight
            hall(sc, t, 'dark', girl_home=False, empty_ped=True, outside=False)
            footprints(sc, t)
            kip(sc, (-0.9, 0.0, -0.6), yaw=0.3, mood='shock', torch=(-0.9 + 0.8 * u, 0.0, 1.2), look=(0.1, -0.5),
                lid=0.0)
            return (sc,) + cam((0.6, 1.3, -2.4), (-0.6, 0.3, 1.0), t, dur, 0.2, 0.004, 48)
        # ---------------- 7: something scraped down the hall
        if i == 7 and part == 0:            # the empty pedestal in the flashlight beam
            hall(sc, t, 'dark', girl_home=False, empty_ped=True, outside=False)
            footprints(sc, t, x0=-2.4, z0=0.7, x1=1.4, z1=2.6)
            kip(sc, (0.4, 0.0, -0.9), yaw=0.6, mood='shock', torch=(-2.6, 0.7, 0.9), look=(-0.5, 0), lid=0.0)
            return (sc,) + cam((1.8, 1.9, -3.0), (-1.0, 1.0, 1.0), t, dur, 0.15, 0.004, 50)
        if i == 7 and part == 1:            # selfie whisper to chat
            hall(sc, t, 'dark', girl_home=False, empty_ped=True, outside=False)
            a = kip(sc, (0.3, 0.0, 0.4), yaw=0.1, phone_up=True, mood='shock', talk=0.25 * tk(t, 0, 9), lid=0.0,
                    look=(0.4 * math.sin(t * 2.5), 0.1))
            glow(sc, (a['head'][0], a['head'][1], a['head'][2] - 0.4), 0.5, (0.6, 0.85, 1.0), 0.25)
            label(sc, (0.3, 2.35, 0.4), 'chat... u hear that?', 0.15, kind='bubble')
            return (sc,) + cam((0.5, 1.75, -1.4), (0.3, 1.55, 0.4), t, dur, 0.15, 0.004, 46)
        # ---------------- 8: a lantern came around the corner
        if i == 8:
            hall(sc, t, 'dark', girl_home=False, empty_ped=True, outside=False, door_glow=ease(t / 1.2))
            dx = (DOOR_X[0] + DOOR_X[1]) / 2
            gx = DOOR_X[1] + 0.25 - 0.55 * ease((t - 0.4) / 1.4)
            girl(sc, (gx, 0.0, HALL_D + 0.55), math.pi * 0.0 + 0.4, ped=0, lit=1.0, live=True)
            kip(sc, (-0.9, 0.0, -0.4), yaw=math.pi + 0.5, mood='shock', torch=(dx, 1.0, HALL_D), lid=0.0)
            return (sc,) + cam((-0.2, 2.1, -2.2), (1.3, 1.1, 2.8), t, dur, 0.3, 0.003, 46)
        # ---------------- 9: the reveal - nose on the glass, looking at the town
        if i == 9 and part == 0:
            hall(sc, t, 'dark', girl_home=False, empty_ped=True)
            wx = (WIN_X[0] + WIN_X[1]) / 2
            girl(sc, (wx, 0.0, HALL_D - 0.45), math.pi, ped=0, lit=1.0, live=True)
            kip(sc, (1.2, 0.0, 0.6), yaw=yaw_to(1.2, 0.6, wx, HALL_D) , mood='shock', lid=0.0, look=(-0.3, 0))
            return (sc,) + cam((0.4, 1.7, -2.4), (-0.6, 1.4, 2.4), t, dur, 0.2, 0.003, 48)
        if i == 9 and part == 1:            # her face in profile at the window, carousel lights beyond
            hall(sc, t, 'dark', girl_home=False, empty_ped=True)
            wx = (WIN_X[0] + WIN_X[1]) / 2
            girl(sc, (wx, 0.0, HALL_D - 0.5), yaw_to(wx, HALL_D - 0.5, wx + 1.4, HALL_D - 1.0), ped=0, lit=1.0,
                 live=True, mood='smile', look=(0.4, 0.3))
            return (sc,) + cam((wx + 1.0, 1.4, 0.5), (wx - 0.1, 1.15, HALL_D - 0.4), t, dur, 0.2, 0.002, 44)
        # ---------------- 10: Kip filmed it all
        if i == 10 and part == 0:
            hall(sc, t, 'dark', girl_home=False, empty_ped=True)
            wx = (WIN_X[0] + WIN_X[1]) / 2
            girl(sc, (wx, 0.0, HALL_D - 0.45), math.pi, ped=0, lit=1.0, live=True)
            kip(sc, (1.0, 0.0, 0.5), yaw=math.pi - 0.5, phone_up=True, mood='smug', look=(0, 0))
            return (sc,) + cam((2.2, 1.7, -2.0), (0.0, 1.3, 1.8), t, dur, 0.18, 0.004, 48)
        if i == 10 and part == 1:
            hall(sc, t, 'dark', girl_home=False, empty_ped=True)
            a = kip(sc, (0.6, 0.0, 0.4), yaw=0.2, phone_up=True, mood='smug', look=(0.2, -0.3), lid=0.3)
            glow(sc, (a['head'][0], a['head'][1], a['head'][2] - 0.4), 0.5, (0.6, 0.85, 1.0), 0.3)
            return (sc,) + cam((0.75, 1.75, -1.2), (0.6, 1.55, 0.4), t, dur, 0.2, 0.004, 46)
        # ---------------- 11: a gift shop (daydream) -> he deletes it
        if i == 11 and part == 0:
            hall(sc, t, 'day', girl_home=False, gift_shop=True, visitors=4)
            girl(sc, (-0.6, 0.0, 1.6), 0.0, ped=0.6, plaque='PHOTOS $5', mood='sad')
            for sx in (-1, 1):                                                              # glass box edges
                for sz in (-1, 1):
                    V(sc, (-0.6 + sx * 0.45, 1.25, 1.6 + sz * 0.45), (0.04, 2.5, 0.04), '#cfe8f5', 'clean')
            for y in (0.68, 2.5):
                for sz in (-1, 1):
                    V(sc, (-0.6, y, 1.6 + sz * 0.45), (0.94, 0.04, 0.04), '#cfe8f5', 'clean')
                for sx in (-1, 1):
                    V(sc, (-0.6 + sx * 0.45, y, 1.6), (0.04, 0.04, 0.94), '#cfe8f5', 'clean')
            return (sc,) + cam((0.3, 1.9, -2.6), (-0.3, 1.4, 1.4), t, dur, 0.18, 0.004, 50)
        if i == 11 and part == 1:           # back in the dark: he deletes it; she turns to look at him
            hall(sc, t, 'dark', girl_home=False, empty_ped=True)
            wx = (WIN_X[0] + WIN_X[1]) / 2
            girl(sc, (wx, 0.0, HALL_D - 0.45), math.pi - 0.9 * ease((t - 0.5) / 0.8) - 0.3, ped=0, lit=1.0, live=True,
                 mood='smile', look=(0.5, 0))
            kip(sc, (0.9, 0.0, 0.4), yaw=-0.4, phone_up=True, mood='flat', look=(-0.3, -0.3))
            return (sc,) + cam((1.9, 1.7, -1.6), (0.3, 1.3, 1.4), t, dur, 0.2, 0.004, 48)
        # ---------------- 12: he filled out a form
        if i == 12 and part == 0:
            town_hall(sc, t)
            noob(sc, (0.6, 0.0, 1.9), 0.9, 0.0, mood='shock', lid=0.0, arm=0.3, arm2=0.3, look=(-0.4, -0.1), **CLERK)
            kip(sc, (-0.5, 0.0, 0.5), yaw=math.pi - 0.5, mood='flat', look=(0, 0))
            label(sc, (0.6, 2.75, 1.9), 'are you... Kip?', 0.15, kind='bubble')
            return (sc,) + cam((-1.4, 1.8, -2.2), (0.2, 1.5, 1.4), t, dur, 0.18, 0.004, 48)
        if i == 12 and part == 1:           # close on the form, pen moving, the clerk's stamp
            town_hall(sc, t)
            V(sc, (0.0, 1.17, 0.95), (0.6, 0.01, 0.8), '#fbfbf6')
            label(sc, (0.0, 1.19, 1.22), 'FORM 9B', 0.07, (0.15, 0.15, 0.2))
            label(sc, (0.0, 1.19, 1.08), 'TURN A STATUE AROUND', 0.05, (0.15, 0.15, 0.2))
            for k in range(4):
                V(sc, (0.0, 1.176, 0.98 - 0.08 * k), (0.42, 0.003, 0.01), '#8a8a92')
            px = -0.15 + 0.3 * ((t * 1.3) % 1)
            V(sc, (px, 1.25, 0.8), (0.03, 0.2, 0.03), '#1f8fff', R=rotm(0, 0.5, 0.3))
            noob(sc, (0.0, 0.0, 1.95), 0.9, 0.0, mood='smile', arm=0.1, arm2=1.2 + 0.5 * abs(math.sin(t * 5)),
                 hold=0.5, look=(0, -0.6), **CLERK)
            return (sc,) + cam((0.0, 2.3, -0.4), (0.0, 1.15, 1.0), t, dur, 0.2, 0.004, 46)
        # ---------------- 13: now she faces the window (held beat)
        if i == 13:
            hall(sc, t, 'day', girl_home=False, visitors=3)
            wx = (WIN_X[0] + WIN_X[1]) / 2
            girl(sc, (wx, 0.0, HALL_D - 0.65), math.pi, ped=0.55, plaque='GIRL WITH LANTERN, 1891', mood='smile',
                 lit=0.0)
            sparkle(sc, (wx, 2.0, HALL_D - 0.8), t, 6, 0.5, 0.9)
            return (sc,) + cam((0.6, 1.8, -2.4), (-0.8, 1.6, 2.2), t, dur, 0.3, 0.002, 48)
        # ---------------- 14: nobody stares at Kip anymore. Except one.
        if i == 14 and part == 0:           # Kip waits for the WALK sign; a kid jaywalks and gets the pigeons
            street(sc, t, 12, cars=True)
            crowd(sc, t, 13, n=12, xr=(-8, 8), pets=0.6, near=3.0, far=6.5)
            kip(sc, (-0.6, 0.12, -1.9), yaw=-0.2, mood='smile', pose='shrug' if t > 0.6 else None, look=(0.2, 0.2))
            sign_post(sc, 0.6, -2.35, 'WAIT', '#2a2a30', (1, 0.5, 0.2), 1.8, 0.4)
            statue(sc, (-2.4, 0.12, -2.1), 0.8, yaw_to(-2.4, -2.1, 2.0, 0.4), 4, 0.5)
            jx = 1.4 + 0.8 * u
            noob(sc, (jx, 0.0, 0.4), KS, -math.pi / 2 + 0.3, mood='shock', walk=t * 7, swing=1.0, look=(-0.5, 0.2),
                 **rperson(np.random.default_rng(14)))
            return (sc,) + cam((0.2, 1.7, -5.4), (0.0, 1.3, -1.6), t, dur, 0.16, 0.005, 48)
        if i == 14 and part == 1:           # the museum window: she waves
            museum_ext(sc, t, 'day', girl_window=True, girl_wave=1.0, people=False)
            walkers(sc, t, 21, xs=(-5, -1.5, 4.5), z=-2.7, s=0.8)
            kip(sc, (0.3, 0.08, 3.0), yaw=math.pi - 0.3, mood='smile', pose='wave')
            return (sc,) + cam((-0.4, 1.5, -1.2), (1.7, 1.9, 4.6), t, dur, 0.25, 0.004, 46)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (2, 1): [('INFINITE AURA', 0.5, 0.33, 0.9, 9, (0.78, 0.5, 1.0), 110, -0.06)],
    (6, 1): [('!!', 0.72, 0.3, 0.15, 9, (1.0, 0.85, 0.3), 200, 0.12)],
    (10, 1): [('100M VIEWS?', 0.5, 0.25, 0.1, 9, (0.4, 0.9, 1.0), 120, -0.05)],
    (11, 1): [('DELETED', 0.5, 0.27, 0.35, 9, (1.0, 0.35, 0.35), 130, 0.06)],
    (12, 1): [('APPROVED', 0.5, 0.25, 0.6, 9, (0.3, 0.95, 0.5), 130, -0.08)],
    (14, 0): [('0 AURA', 0.5, 0.25, 0.4, 9, (0.7, 0.7, 0.75), 140, -0.06)],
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
    """soft additive halos (lamps, lantern, phone) and flashlight cones."""
    th = 2 * math.tan(math.radians(fov) / 2)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for p0, p1, r0, r1, a in getattr(sc, 'beams', []):
        x0, y0, z0 = project(p0, c, g, fov)
        x1, y1, z1 = project(p1, c, g, fov)
        if z0 < 0.15 or z1 < 0.15:
            continue
        R0, R1 = r0 / (z0 * th) * H, min(r1 / (z1 * th) * H, W * 0.35)
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / L, dx / L
        gr = cairo.LinearGradient(x0, y0, x1, y1)
        gr.add_color_stop_rgba(0, 1.0, 0.95, 0.8, a); gr.add_color_stop_rgba(1, 1.0, 0.95, 0.8, a * 0.25)
        ctx.set_source(gr)
        ctx.move_to(x0 + nx * R0, y0 + ny * R0); ctx.line_to(x1 + nx * R1, y1 + ny * R1)
        ctx.line_to(x1 - nx * R1, y1 - ny * R1); ctx.line_to(x0 - nx * R0, y0 - ny * R0); ctx.close_path(); ctx.fill()
    for p, r, col, a in getattr(sc, 'glows', []):
        px, py, z = project(p, c, g, fov)
        if z < 0.15:
            continue
        R = r / (z * th) * H
        R = min(R, W * 0.3)                                   # POLISH: no halo bigger than ~a quarter of the frame
        if R < 2 or px < -R or px > W + R or py < -R or py > H + R:
            continue
        gr = cairo.RadialGradient(px, py, 0, px, py, R)
        gr.add_color_stop_rgba(0, col[0], col[1], col[2], a); gr.add_color_stop_rgba(0.35, col[0], col[1], col[2], a * 0.45)
        gr.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        ctx.set_source(gr); ctx.arc(px, py, R, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def draw_fog(ctx, a, t):
    """SPOOKY: low drifting fog banks over the lower part of the frame (a = 0..1)."""
    if a <= 0:
        return
    ctx.save()
    gr = cairo.LinearGradient(0, H * 0.42, 0, H)
    gr.add_color_stop_rgba(0, 0.72, 0.78, 0.95, 0.0); gr.add_color_stop_rgba(0.5, 0.72, 0.78, 0.95, 0.22 * a)
    gr.add_color_stop_rgba(1, 0.72, 0.78, 0.95, 0.42 * a)
    ctx.set_source(gr); ctx.rectangle(0, 0, W, H); ctx.fill()
    rng = np.random.default_rng(11)
    for k in range(9):
        y = H * rng.uniform(0.5, 0.95)
        rx, ry = W * rng.uniform(0.35, 0.6), H * rng.uniform(0.035, 0.06)
        x = (rng.uniform(0, 1) * (W + 2 * rx) + t * W * rng.uniform(0.03, 0.08) * (1 if k % 2 else -1)) % (W + 2 * rx) - rx
        ctx.save(); ctx.translate(x, y); ctx.scale(rx, ry)
        rg = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        rg.add_color_stop_rgba(0, 0.8, 0.85, 0.98, 0.3 * a); rg.add_color_stop_rgba(1, 0.8, 0.85, 0.98, 0)
        ctx.set_source(rg); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.restore()


def dream_frame(ctx, t):
    """daydream: soft lilac vignette with a dotted cloud edge."""
    ctx.save()
    gr = cairo.RadialGradient(W / 2, H / 2, W * 0.35, W / 2, H / 2, H * 0.62)
    gr.add_color_stop_rgba(0, 0.85, 0.75, 1.0, 0.0); gr.add_color_stop_rgba(1, 0.85, 0.75, 1.0, 0.75)
    ctx.set_source(gr); ctx.rectangle(0, 0, W, H); ctx.fill()
    ctx.restore()


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        draw_fog(ctx, getattr(sc, 'fog', 0.0), t + off + i * 2.3)
        draw_fx(ctx, sc, c, g, fov, t)
        if KIND.get((i, part)) == 'dream':
            dream_frame(ctx, t)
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

def music(total, swell_at, spooky_at=None, bpm=80):  # spooky beat (minor, sparse) -> warm at the reveal
    """SPOOKY version of the template's original hip-hop beat: C minor, slower (80 bpm). Up front a lighter beat
    (soft kick, quiet clap, swung hats). From the midnight scenes (spooky_at) the claps drop out: only a low 808 pulse,
    sparse ticking hats and slow minor keys. At the peak (swell_at, Ivy sings) it swells gently (x1.25) into warm
    major chords with the plucky hook every bar."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81                                               # C
    minor = [(8, [0, 4, 7, 11]), (5, [0, 3, 7, 10]), (3, [0, 4, 7, 11]), (7, [0, 3, 7, 10])]   # Abmaj7 Fm7 Ebmaj7 Gm7
    warm = [(8, [0, 4, 7, 11]), (10, [0, 4, 7, 9]), (3, [0, 4, 7, 11]), (0, [0, 3, 7, 10])]    # Abmaj7 Bb6 Ebmaj7 Cm7
    hook = [12, 15, 19, 17, 15, 12, 10, 12]
    spooky_at = swell_at if spooky_at is None else spooky_at
    def put(x, t, g=1.0):
        a = int(t * SR)
        if a < len(out):
            out[a:a + len(x)] += x[:len(out) - a] * g
    def sw(k):
        return k * s16 + (0.28 * s16 if k % 2 else 0.0)
    t0, b = 0.0, 0
    while t0 < total:
        late = t0 >= swell_at - 0.05
        spooky = (t0 >= spooky_at - 0.05) and not late
        g = 1.25 if late else 1.0
        rt, ch = (warm if late else minor)[b % 4]
        f_root = root * 2 ** ((rt - 12) / 12)
        if spooky:
            put(_kick(0.32), t0, 0.8)
            put(_bass808(f_root, beat * 3.2, 0.2), t0)
            put(_bass808(f_root, beat * 1.5, 0.12), t0 + 2.5 * beat)
            for k in (2, 6, 10, 14):
                put(_hat(0.016, 0.02, seed=k), t0 + sw(k))
            for n_ in ch[:3]:
                put(_keys(root * 2 ** ((rt + n_ - 12) / 12), bar * 0.98, 0.04), t0 + 0.02)
            put(pluck(root * 2 ** ((ch[1] + rt + 12) / 12), beat * 1.5, 0.018), t0 + 3 * beat)
        else:
            for k in (0, 7, 10):
                put(_kick(0.5), t0 + k * s16, 0.8 * g)
            for k in (4, 12):
                put(_clap(0.12 if not late else 0.13, seed=b + k), t0 + k * s16, g)
            for k in range(16):
                if k % 2 == 0 or k in (11, 15):
                    put(_hat(0.04 if k % 4 == 0 else 0.028, seed=k), t0 + sw(k), g)
            if b % 2 == 1 and not late:
                for j in range(6):
                    put(_hat(0.02 + 0.004 * j, 0.012, seed=40 + j), t0 + 14 * s16 + j * s16 / 3, g)
            put(_bass808(f_root, beat * 1.7, 0.18), t0, g)
            put(_bass808(f_root * 1.5, beat * 0.9, 0.14, glide_from=f_root), t0 + 10 * s16, g)
            for n_ in ch:
                put(_keys(root * 2 ** ((rt + n_) / 12), bar * 0.95, 0.032), t0 + 0.02, g)
            if b % 2 == 1 or late:
                for k, n_ in enumerate(hook):
                    put(pluck(root * 2 ** (n_ / 12), s16 * 1.8, 0.032), t0 + sw(2 * k), g)
        t0 += bar; b += 1
    out = out[:int(SR * total)]
    fade = np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0)) * np.minimum(1, np.arange(len(out)) / (SR * 0.05))
    out = out * fade
    return (out / max(1e-6, np.abs(out).max()) * 0.22).astype(np.float32)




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
        if c[2] < -8.6 or abs(c[0]) > 16.0:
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
            st = render_scene(f'{OUT}/st.png', 0, b, overlay(i, off, b, dur), rw=rw, rh=rw * 16 // 9,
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
                render_scene(f, dur, b, overlay(i, off, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        total = sum(D)
        a = music(total, sum(D[:9]), spooky_at=sum(D[:4])) * 0.9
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
