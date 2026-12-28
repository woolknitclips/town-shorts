# STORY SPINE (episode 037, mood: FUNNY) -- category: SKY & SPACE (laughing pulls the moon down)
# RULE: in this town, every time someone laughs, the moon gets one foot closer. Groans push it back up.
#   Ripples: comedy clubs are boarded up by law; tall guys duck; the Dept. of Moon keeps a height board on the plaza.
# HERO: Hal, the least funny man alive, hired as the town's Official Groan Officer (his puns push the moon up twelve
#   feet a day). WANT: one real laugh - he has a notebook of "real jokes" he's never told. FLAW: vanity - he thinks
#   his real jokes are genius and the groan job is beneath him ("too powerful").
# SIDE: Junie, his daughter, the only one who laughs at him (quietly, for safety). She wants her dad happy - and the
#   town still standing.
# STAKES: his dream (thirty years waiting for one laugh) vs. the moon landing on the laundromat.
# PLAN: he signs up for Friday open mic at the laundromat with the real jokes.
# THE TURN (8-11): it works - he's actually funny, the whole laundromat loses it, his first laugh in thirty years -
#   and it gets dark: the moon is in the parking lot. The crowd is glazing him; one more joke and it lands.
# THE CHOICE (12-13): he looks at Junie (the only one not laughing, staring at the window), tears up the notebook
#   and tells his worst pun on purpose: "Why did the moon skip dinner? It was full." - giving up his dream laugh.
# PEAK (14): the biggest groan in history, the moon goes home (held beat).
# CHANGE (15): he wears the Groan Officer badge proudly now - washed, also a hero.
# PLANTS: (1) the REAL JOKES notebook (5) -> brought to the open mic (7) -> torn up (12).
#   (2) Junie laughs quietly, one foot at a time (6) -> she's the one he looks at (12) -> button: she laughed at the
#   full one, one foot, worth it (16). (3) the moon height board (0, 4) -> "3 FT" (11) -> "-1 FT" (16).
# THEME (never said): the laugh you want isn't always the one you're for.
# SETUP/JOKE: 0 S, 1 J (tall guys duck), 2 S, 3 J (least funny man alive), 4 J (he hates it), 5 J (too powerful),
#   6 J (quietly), 7 S, 8 J (chat, he was funny), 9 S/turn, 10 J (parking lot), 11 J (glazing), 12 CHOICE,
#   13 J (the pun), 14 PEAK + held beat, 15 J (washed, also a hero), 16 J button.
# TRENDS (Dec 2026 search): "washed", "glazing", "chat" asides, "+1000 aura" / "W" stickers.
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


OUT = 'ep41'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ["In this town, every time someone laughs, the moon gets one foot closer.",
         "Comedy's illegal. Tall guys duck.",
         "Groans push it back. So the town hired Hal.",
         "Least funny man alive. Official Groan Officer.",
         "His puns push the moon up twelve feet. He hates it.",
         "His real jokes? In a notebook. Too powerful.",
         "Only his daughter Junie laughs. Quietly.",
         "Friday, laundromat open mic. He brought the notebook.",
         "Chat, he was funny. The whole laundromat lost it.",
         "Thirty years, first laugh. Then it got dark.",
         "The moon was in the parking lot.",
         "The crowd was glazing. One more joke, and it lands.",
         "Hal looked at Junie. Then he tore up the notebook.",
         "Why did the moon skip dinner? It was full.",
         "The biggest groan in history. The moon went home.",
         "Hal's washed. Also, a hero. Badge and all.",
         "Junie laughed at the full one. One foot. Worth it."]
N = len(LINES)
SPLIT = {0: 7, 1: 2, 2: 4, 3: 4, 4: 8, 5: 3, 6: 5, 7: 4, 8: 4, 9: 4, 11: 4, 12: 4, 13: 6, 14: 5, 15: (2, 5),
         16: 6}   # index = first word of the next part

def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.45) * FPS) / FPS
PAUSE = {14: 1.0}                     # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
for _k, _v in PAUSE.items():
    D[_k] = round((D[_k] + _v) * FPS) / FPS


def _gaps(i):
    """silences (>= 90 ms) inside line i, seconds from the start of its speech"""
    d = load_wav(f'{OUT}/vo2/p{i}.wav'); s, e = VB[i]
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')[int(s * SR):int(e * SR)][::441] < 0.012
    out, st = [], None
    for k, q in enumerate(env):
        if q and st is None:
            st = k
        if not q and st is not None:
            if k - st >= 9 and st > 5:
                out.append((st / 100, k / 100))
            st = None
    return out


def word_times(i):
    """word (text, start, end): letters give a first guess, then sentence ends snap to the real pauses in the voice."""
    s, e = VB[i]
    words = LINES[i].split()
    w = np.array([len(x) + 2 for x in words], float)
    cum = np.concatenate([[0], np.cumsum(w)]) / w.sum() * (e - s)
    ends = [k for k, x in enumerate(words[:-1]) if x.strip("'\"")[-1] in '.,:!?']
    gaps, used, anchors = _gaps(i), -1, [(0.0, 0.0, 0.0)]
    for k in ends:
        prev = anchors[-1]
        est = prev[2] + (cum[k + 1] - prev[0]) * (e - s - prev[2]) / max(1e-6, e - s - prev[0])
        c = [(abs((g[0] + g[1]) / 2 - est), j) for j, g in enumerate(gaps) if j > used]
        if c and min(c)[0] < 0.45:
            j = min(c)[1]; used = j
            anchors.append((cum[k + 1], gaps[j][0], gaps[j][1]))
    anchors.append((e - s, e - s, e - s))
    out = []
    for k in range(len(words)):
        for (c0, _, t0), (c1, t1, _) in zip(anchors[:-1], anchors[1:]):
            if c0 - 1e-6 <= cum[k] < c1 - 1e-6:
                f = lambda c: t0 + (c - c0) / (c1 - c0) * (t1 - t0)
                out.append((words[k], LEAD + f(cum[k]), LEAD + f(min(c1, cum[k + 1])))); break
    return out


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


def splits(i):
    v = SPLIT.get(i)
    return [] if v is None else (list(v) if isinstance(v, (list, tuple)) else [v])


def part_starts(i):
    return [0.0] + [round((WT[i][w][1] - 0.05) * FPS) / FPS for w in splits(i)]


def shot_off(i, part):
    return part_starts(i)[part]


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




NIGHT = (0.42, 0.48, 0.82)


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def flick(t, k=0):
    return 0.85 + 0.15 * math.sin(t * 9 + k * 2.1)


class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, porch lights)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.34, 0.38, 0.7), 'dusk': (0.92, 0.7, 0.68), 'warm': (1.0, 0.93, 0.86)}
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
    if kind not in ('night',):
        img = _orig_sky(w, h, seed)
        if kind == 'dusk':
            key = (w, h, kind)
            if key not in _skies:
                y = np.linspace(0, 1, h)[:, None, None]
                tint = np.array([150, 160, 255], float) * (1 - y) + np.array([170, 200, 255], float) * y
                _skies[key] = np.clip(img * tint / 255, 0, 255)
            return _skies[key]
        return img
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


def sparkle(sc, p, t, n=6, r=0.35, s=1.0, col='#fff2a0'):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), col, R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def bub(sc, p, text, dy=0.45):
    label(sc, (p[0], p[1] + dy, p[2]), text, 0.17, kind='bubble')


# ---------------------------------------------------------------- props

# ---------------------------------------------------------------- cast for this episode
HAL = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#8e2b3a', pants='#2a2a30', hat='hair', hair='#9a9a9a')
JUNIE = dict(skin='#f0c8a8', shirt='#ffd23f', pants='#7d3cff', hat='bun', hair='#6b4226')
MOONC = '#f3efe0'
DAYMOON = ((4.0, 15.0, 62.0), 8.0)
TINTS['dim'] = (0.4, 0.44, 0.78)
import blocks as _blk
_orig_vtree = _blk.vtree
SKIPT = []                                         # (x, z) of suburb trees to leave out in this frame (storefront shots)


def _vtree2(sc, x, z, *a, **k):
    if any(abs(x - sx) < 0.8 and abs(z - sz) < 0.8 for sx, sz in SKIPT):
        return
    return _orig_vtree(sc, x, z, *a, **k)


_blk.vtree = _vtree2


def _sky3(w, h, seed=1):
    """night sky without the painted moon (this episode has a real 3D moon); dim = a darker dusk."""
    kind = LIGHT['kind']
    if kind not in ('night', 'dim'):
        return _sky2(w, h, seed)
    key = (w, h, 'night3')
    if key not in _skies:
        y = np.linspace(0, 1, h)[:, None]
        top, bot = np.array([70, 28, 14], float), np.array([130, 70, 52], float)
        img = np.ascontiguousarray((top * (1 - y) + bot * y)[:, None, :].repeat(w, 1).reshape(h, w, 3))
        rng = np.random.default_rng(5)
        for _ in range(int(w * h / 1400)):
            x, yy = int(rng.uniform(0, w)), int(rng.uniform(0, 0.55) * h)
            b = rng.uniform(90, 200)
            cv2.circle(img, (x, yy), 1, (b, b, b * 0.95), -1)
        _skies[key] = np.clip(img, 0, 255)
    return _skies[key]


bscene.sky = _sky3


def moon(sc, c, r, mood='flat', t=0.0, look=(0.0, 0.0)):
    """the moon: a big pale sphere with craters and a deadpan face (it has opinions)."""
    c = np.array(c, float)
    sc.ell(tuple(c), (r, r, r), MOONC, yarn3d.EMIT)
    for dx, dy, rr in ((-0.5, 0.42, 0.13), (0.55, -0.35, 0.16), (0.12, -0.62, 0.1), (-0.62, -0.3, 0.09),
                       (0.6, 0.5, 0.08), (-0.15, 0.7, 0.07), (0.78, 0.05, 0.07)):
        n = np.array([dx, dy, -math.sqrt(max(0.05, 1 - dx * dx - dy * dy))])
        sc.ell(tuple(c + n * (r - 0.55 * rr * r)), (rr * r, rr * r, rr * r), '#d9d3c0', yarn3d.EMIT)
    lx, ly = look
    def at(dx, dy, out=1.0):
        n = np.array([dx + lx * 0.08, dy + ly * 0.08, 0.0]); n[2] = -math.sqrt(max(0.05, 1 - n[0] ** 2 - n[1] ** 2))
        return tuple(c + n * r * out)
    ink = '#2a2630'
    blink = (t * 0.7) % 3.3 < 0.12
    for sx in (-1, 1):
        if mood == 'sleepy' or blink:
            sc.box(at(sx * 0.24, 0.15, 1.0), (0.09 * r, 0.018 * r, 0.02 * r), ink, SMOOTH, round_=0.01 * r)
        else:
            ey = 0.13 if mood == 'shock' else 0.1
            sc.ell(at(sx * 0.24, 0.15, 0.99), (0.07 * r, ey * r, 0.05 * r), ink, SMOOTH)
            sc.ell(at(sx * 0.24 - 0.02, 0.19, 1.02), (0.022 * r, 0.03 * r, 0.02 * r), '#ffffff', yarn3d.EMIT)
        if mood in ('smug', 'angry'):                           # brows
            sc.box(at(sx * 0.24, 0.3, 1.0), (0.1 * r, 0.018 * r, 0.02 * r), ink, SMOOTH, round_=0.01 * r,
                   R=rotm(0, 0, -sx * (0.25 if mood == 'smug' else -0.35)))
    if mood == 'shock':
        sc.ell(at(0.0, -0.2, 0.99), (0.07 * r, 0.09 * r, 0.05 * r), ink, SMOOTH)
    elif mood in ('smile', 'sleepy'):
        for k in range(7):
            a = (k / 6 - 0.5) * 1.6
            sc.ell(at(0.16 * math.sin(a), -0.2 - 0.05 * math.cos(a) + 0.05, 1.0), (0.025 * r,) * 3, ink, SMOOTH)
    else:
        sc.box(at(0.03, -0.2, 1.0), (0.12 * r, 0.018 * r, 0.02 * r), ink, SMOOTH, round_=0.01 * r,
               R=rotm(0, 0, 0.12 if mood == 'smug' else 0.0))


def moon_board(sc, c, text, post=True):
    """the Dept. of Moon height board."""
    if post:
        for sx in (-0.9, 0.9):
            V(sc, (c[0] + sx, c[1] / 2, c[2] + 0.05), (0.1, c[1], 0.1), '#c8c8d0', 'metal')
    sc.box(c, (1.05, 0.5, 0.04), '#1f2a44', SMOOTH, round_=0.03)
    label(sc, (c[0], c[1] + 0.25, c[2] - 0.05), 'DEPT. OF MOON', 0.15, (1, 0.85, 0.35))
    label(sc, (c[0], c[1] - 0.1, c[2] - 0.05), text, 0.3, (1, 1, 1))


def badge(sc, pos, s, yaw, big=1.0):
    R = rotm(yaw, 0, 0)
    p = np.array(pos) + R @ np.array([0.2 * s, 1.62 * s, -0.255 * s])
    V(sc, tuple(p), (0.15 * s * big, 0.15 * s * big, 0.02), GOLD, 'metal', R=R @ rotm(0, 0, math.pi / 4))
    V(sc, tuple(p + R @ np.array([0, 0, -0.012])), (0.07 * s * big, 0.07 * s * big, 0.01), '#e0a500', R=R @ rotm(0, 0, math.pi / 4))


def notebook(sc, p, yaw=0.0, s=1.0, tilt=-0.35, text='REAL JOKES', col='#c0392b'):
    R = rotm(yaw, tilt, 0)
    sc.box(p, (0.13 * s, 0.17 * s, 0.025 * s), col, SMOOTH, round_=0.01 * s, R=R)
    sc.box(tuple(np.array(p) + R @ np.array([0.0, 0, 0.004 * s])), (0.122 * s, 0.162 * s, 0.024 * s), '#f4f1ea', SMOOTH,
           round_=0.008 * s, R=R)
    off = R @ np.array([0, 0.06 * s, -0.028 * s])
    label(sc, tuple(np.array(p) + off), text, 0.045 * s, (1, 0.92, 0.6))


def hal(sc, pos, s=0.95, yaw=0.0, has_badge=False, book=False, mic_=False, **kw):
    kk = dict(HAL); kk.update(kw)
    if book or mic_:
        kk.setdefault('arm2', 1.0); kk.setdefault('hold', 0.8)
    a = noob(sc, pos, s, yaw, **kk)
    R = rotm(yaw, 0, 0)
    for sx in (-1, 1):                                          # little bow tie
        V(sc, tuple(np.array(pos) + R @ np.array([sx * 0.06 * s, 1.86 * s, -0.26 * s])), (0.1 * s, 0.08 * s, 0.03),
          '#1c1c22', R=R)
    if has_badge and not kk.get('sit'):
        badge(sc, pos, s, yaw)
    h = a['hand1']
    if book:
        notebook(sc, (h[0], h[1] + 0.14, h[2] - 0.1), yaw, 1.4 * s / 0.95)
    if mic_:
        top = np.array(h) + np.array([0, 0.2, -0.08])
        sc.cap(tuple(h), tuple(top), 0.025, '#2a2a30', mat=PLASTIC)
        sc.ell(tuple(top), (0.06, 0.06, 0.06), '#7a7a82', PLASTIC)
    return a


def junie(sc, pos, s=0.72, yaw=0.0, **kw):
    kk = dict(JUNIE); kk.update(kw)
    return noob(sc, pos, s, yaw, **kk)


def chair(sc, x, y, z, yaw=0.0, col='#c0392b'):
    sc.push((x, y, z), rotm(yaw, 0, 0), 1.0)
    sc.box((0, 0.52, 0), (0.3, 0.04, 0.28), col, SMOOTH, round_=0.02)
    sc.box((0, 0.95, 0.27), (0.3, 0.4, 0.035), col, SMOOTH, round_=0.02)
    for sx in (-0.25, 0.25):
        for sz in (-0.22, 0.22):
            sc.box((sx, 0.22, sz), (0.025, 0.22, 0.025), '#2a2a30', SMOOTH, round_=0.01)
    sc.pop()


def seated(sc, x, y, z, yaw=0.0, s=0.82, col='#3a6fb0', chair_on=True, who=None, **kw):
    if chair_on:
        chair(sc, x, y, z, yaw, col)
    p = (x - math.sin(yaw) * 0.05 * 0, y + 0.56 - 3 * 0.23 * s + 0.02, z - 0.05 * math.cos(yaw))
    if who is None:
        who = lambda sc_, p_, s_, y_, **k: noob(sc_, p_, s_, y_, **k)
    return who(sc, p, s, yaw, sit=True, **kw)


def mic_stand(sc, x, y, z):
    sc.cyl((x, y + 0.02, z), 0.18, 0.02, '#2a2a30', PLASTIC, round_=0.01)
    sc.cap((x, y, z), (x, y + 1.5, z - 0.12), 0.022, '#3a3a42', mat=PLASTIC)
    sc.ell((x, y + 1.53, z - 0.15), (0.055, 0.07, 0.055), '#7a7a82', PLASTIC)


def paper_burst(sc, t, c, n=26, seed=4, sp=1.6):
    rng = np.random.default_rng(seed)
    for k in range(n):
        a, e, v = rng.uniform(0, 2 * math.pi), rng.uniform(0.2, 1.2), rng.uniform(0.6, 1.2) * sp
        tt = t
        x = c[0] + math.cos(a) * v * tt * 0.8
        z = c[2] + math.sin(a) * v * tt * 0.5 - 0.2
        y = c[1] + e * v * tt - 1.2 * tt * tt
        if y < 0.05:
            y = 0.05
        sc.box((x, y, z), (0.07, 0.09, 0.004), '#f7f5ee', SMOOTH, round_=0.004, R=rotm(t * 5 + k, k, t * 3 + k))


def room_win(sc, wall, floor, win=(-1.3, 1.3, 1.5, 3.0), w=3.4, d=3.0, h=4.4, trim='#ffffff'):
    """room with an opening in the back wall (the moon shows through it)."""
    x0, x1, y0, y1 = win
    sc.box((0, -0.05, 0), (w + 1, 0.05, d + 3), floor, SMOOTH, round_=0.0)
    for sx in (-1, 1):
        sc.box((sx * w, h / 2, 0), (0.1, h / 2, d), wall, SMOOTH, round_=0.0)
    sc.box(((-w + x0) / 2, h / 2, d), ((x0 + w) / 2, h / 2, 0.1), wall, SMOOTH, round_=0.0)
    sc.box(((w + x1) / 2, h / 2, d), ((w - x1) / 2, h / 2, 0.1), wall, SMOOTH, round_=0.0)
    sc.box(((x0 + x1) / 2, y0 / 2, d), ((x1 - x0) / 2, y0 / 2, 0.1), wall, SMOOTH, round_=0.0)
    sc.box(((x0 + x1) / 2, (h + y1) / 2, d), ((x1 - x0) / 2, (h - y1) / 2, 0.1), wall, SMOOTH, round_=0.0)
    for (cx, cy, hx, hy) in (((x0 + x1) / 2, y0, (x1 - x0) / 2 + 0.08, 0.06), ((x0 + x1) / 2, y1, (x1 - x0) / 2 + 0.08, 0.06),
                             (x0, (y0 + y1) / 2, 0.06, (y1 - y0) / 2), (x1, (y0 + y1) / 2, 0.06, (y1 - y0) / 2),
                             ((x0 + x1) / 2, (y0 + y1) / 2, 0.035, (y1 - y0) / 2)):
        sc.box((cx, cy, d - 0.1), (hx, hy, 0.05), trim, SMOOTH, round_=0.01)
    sc.box((0, 0.1, d - 0.1), (w, 0.1, 0.02), '#ffffff', SMOOTH, round_=0.0)


def washer(sc, x, y, z, k=0, t=0.0, spin=True):
    V(sc, (x, y + 0.45, z), (0.82, 0.9, 0.6), '#f4f4f2', 'clean')
    V(sc, (x, y + 0.84, z - 0.31), (0.7, 0.08, 0.02), '#cfd6dc')
    sc.cyl((x, y + 0.4, z - 0.3), 0.27, 0.02, '#9aa3ab', PLASTIC, round_=0.01, R=rotm(0, math.pi / 2, 0))
    sc.cyl((x, y + 0.4, z - 0.315), 0.21, 0.02, ['#6fb7e8', '#3a4a5a', '#8fd0ff'][k % 3], PLASTIC, round_=0.01,
           R=rotm(0, math.pi / 2, 0))
    if spin:
        a = t * 9 + k
        sc.box((x + 0.1 * math.cos(a), y + 0.4 + 0.1 * math.sin(a), z - 0.33), (0.07, 0.05, 0.01),
               ['#ff8fd1', '#ffd23f', '#2ecc71', '#ff4d4d'][k % 4], SMOOTH, round_=0.01)
    V(sc, (x + 0.25, y + 0.84, z - 0.33), (0.08, 0.04, 0.01), '#7dff9a', glow=True)


def laundromat(sc, t, night=0.0, moon_z=14.0, moon_mood='flat', audience_view=False):
    room_win(sc, '#bfe3ec', '#e9e6df', win=(-1.3, 1.3, 1.45, 3.0))
    V(sc, (0, 0.01, 0.5), (6.6, 0.02, 4.8), '#e9e6df', 'tiles', '#d6d2c8')
    for k, x in enumerate((-3.0, -2.15, 2.15, 3.0)):           # washers + dryers along the back wall
        washer(sc, x, 0.0, 2.55, k, t)
        washer(sc, x, 0.92, 2.55, k + 1, t, spin=False)
    signboard(sc, (0, 3.6, 2.86), 1.75, 0.3, '#2f7fd6', 'SUDS LAUNDROMAT', (1, 1, 1), 0.3)
    V(sc, (-3.28, 2.4, 0.9), (0.04, 0.9, 1.2), '#ff8fd1', 'clean')           # posters on the side walls
    label(sc, (-3.25, 2.55, 0.9), 'LOST SOCK', 0.1, (0.3, 0.1, 0.2))
    V(sc, (3.28, 2.4, 0.6), (0.04, 0.9, 1.2), '#ffd23f', 'clean')
    label(sc, (3.25, 2.55, 0.6), 'NO LAUGHING', 0.1, (0.5, 0.1, 0.1))
    for sx in (-1, 1):                                          # string lights over the stage
        for k in range(7):
            x = sx * (0.4 + k * 0.4)
            V(sc, (x, 4.0 - 0.12 * math.sin(k * 0.9), 2.7), (0.08, 0.1, 0.08),
              ['#ffd77a', '#ff8fd1', '#8fd0ff'][k % 3], glow=True)
    if not audience_view:
        V(sc, (0, 0.13, 1.9), (2.8, 0.26, 1.3), '#5a3520', 'plank')              # tiny stage
        signboard(sc, (0, 0.14, 1.23), 0.6, 0.1, '#c0392b', 'OPEN MIC', (1, 0.95, 0.8), 0.12)
    m = (0.0, 2.6 + 1.6 * (1 - night) * 0, moon_z)
    moon(sc, m, 4.2, moon_mood, t)
    if night > 0:
        glow(sc, (0, 2.3, 3.0), 1.2, (0.9, 0.95, 1.0), 0.35 * night)


def audience_rows(sc, t, seed, mode='laugh', junie_mode=None, n_back=3):
    """seated laundromat crowd facing the camera (the stage is behind the camera)."""
    rng = np.random.default_rng(seed)
    cols = ['#c0392b', '#2f7fd6', '#2ecc71', '#ffd23f']
    for k, x in enumerate((-2.4, -0.8, 0.8, 2.4)):
        if junie_mode is not None and k == 1:
            continue
        p = rperson(rng)
        kw = person_mode(t, k, mode, x)
        seated(sc, x, 0.0, 0.3, 0.0, 0.82, cols[k], **kw, **p)
    for k, x in enumerate((-1.6, 0.0, 1.6)[:n_back]):
        p = rperson(rng)
        kw = person_mode(t, k + 4, mode, x)
        seated(sc, x, 0.25, 1.6, 0.0, 0.82, cols[(k + 2) % 4], **kw, **p)
        V(sc, (x, 0.12, 1.6), (0.9, 0.25, 0.8), '#cfc8b8')     # riser
    if junie_mode is not None:
        seated(sc, -0.8, 0.0, 0.3, 0.0, 0.62, '#ff8fd1', who=lambda s_, p_, z_, y_, **k: junie(s_, p_, z_, y_, **k),
               **person_mode(t, 9, junie_mode, -0.8))


def person_mode(t, k, mode, x=0.0):
    if mode == 'laugh':
        return laugh(t, k)
    if mode == 'cheer':
        return dict(mood='smile', talk=0.4 * tk(t, k, 9), arm=2.4 + 0.3 * math.sin(t * 11 + k),
                    arm2=2.4 + 0.3 * math.sin(t * 11 + k + 1.4), jump=abs(math.sin(t * 6 + k)) * 0.05, look=(0, 0.4))
    if mode == 'shock':
        return dict(mood='shock', talk=0.6, arm=0.5, arm2=0.5, look=(0.0, 0.7), lid=0.0)
    if mode == 'groan':
        return dict(mood='sad' if k % 2 else 'angry', pose='facepalm' if k % 3 != 1 else 'shrug', look=(0, -0.2))
    if mode == 'worried':
        return dict(mood='sad', arm=0.1, look=(0.5, 0.35))
    if mode == 'still':
        return dict(mood='smile', arm=0.1, look=(0.3, 0.1))
    return dict(mood='flat', arm=0.1)


def living_room(sc, t, moon_y=4.6, moon_mood='flat', lamp_on=False):
    room_win(sc, '#f2dcb8', '#a07850', win=(-0.2, 2.4, 1.3, 3.1))
    V(sc, (0.0, 0.02, 1.0), (3.4, 0.02, 2.0), '#5a8ad6', 'stripe', '#3a6ab6')      # rug
    V(sc, (-1.6, 0.35, 2.3), (2.4, 0.5, 0.9), '#2e7d32', 'ribs')                  # couch (left)
    V(sc, (-1.6, 0.85, 2.7), (2.4, 0.7, 0.25), '#2e7d32', 'ribs')
    for sx in (-1, 1):
        V(sc, (-1.6 + sx * 1.25, 0.6, 2.3), (0.25, 0.75, 0.9), '#25662a', 'ribs')
    V(sc, (-2.2, 0.75, 2.2), (0.5, 0.35, 0.2), '#ff8fd1')                          # pillow
    V(sc, (2.4, 0.6, 1.9), (1.6, 0.08, 0.8), '#7a4a2a', 'plank')                  # desk
    for sx in (-0.7, 0.7):
        V(sc, (2.4 + sx, 0.3, 1.9), (0.08, 0.6, 0.7), '#5a3520', 'plank')
    sc.cyl((3.0, 0.66, 1.9), 0.1, 0.02, '#2a2a30', PLASTIC, round_=0.01)            # desk lamp
    sc.cap((3.0, 0.66, 1.9), (2.85, 1.15, 1.85), 0.02, '#2a2a30', mat=PLASTIC)
    sc.ell((2.75, 1.15, 1.85), (0.14, 0.09, 0.14), '#ffd23f' if not lamp_on else '#fff1c0',
           yarn3d.EMIT if lamp_on else PLASTIC)
    V(sc, (-2.9, 2.6, 2.86), (0.9, 0.7, 0.04), '#d4af37', 'metal')                # framed picture: Hal + Junie
    V(sc, (-2.9, 2.6, 2.83), (0.75, 0.55, 0.02), '#8fd0ff', 'clean')
    signboard(sc, (-1.6, 3.5, 2.86), 0.85, 0.16, '#8e2b3a', 'WORLD\'S OKAYEST DAD', (1, 0.92, 0.6), 0.14)
    vc.cat(sc, (-0.6, 0.62, 2.2), 0.6, 0.3, fur='#555555', t=t, lid=0.3 + 0.3 * math.sin(t * 1.5))
    moon(sc, (1.1, moon_y, 30.0), 6.0, moon_mood, t)


def comedy_club(sc, t, seed=5):
    SKIPT.extend([(0.0, 3.7), (2.2, 1.0), (-3.0, 1.0)])
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=True, kids=False, benches=False)
    V(sc, (0, 1.9, 5.9), (5.4, 3.8, 1.4), '#4a2a5a', 'clean')                     # building
    V(sc, (0, 3.95, 5.9), (5.6, 0.3, 1.5), '#2a1a34', 'clean')
    V(sc, (0, 2.95, 5.1), (3.6, 0.7, 0.2), '#1c1c22', 'clean')                    # marquee
    label(sc, (0, 2.95, 4.98), 'COMEDY CLUB', 0.42, (1, 0.85, 0.35))
    for k in range(16):
        V(sc, (-1.7 + k * 0.227, 3.32, 5.0), (0.07, 0.07, 0.05), '#fff1c0' if k % 3 else '#7a6a50', glow=k % 3 > 0)
    V(sc, (0, 1.1, 5.15), (1.4, 2.0, 0.08), '#2a1a34', 'clean')                   # door
    for sg in (-1, 1):                                                           # boards over the door
        V(sc, (0, 1.15, 5.08), (1.9, 0.22, 0.06), '#c8a26a', 'plank', R=rotm(0, 0, sg * 0.75))
    sc.box((1.85, 1.35, 5.06), (0.55, 0.38, 0.02), '#e8322b', SMOOTH, round_=0.02)
    label(sc, (1.85, 1.48, 5.03), 'CLOSED', 0.18, (1, 1, 1))
    label(sc, (1.85, 1.24, 5.03), 'BY LAW', 0.14, (1, 1, 1))
    for x in (-2.0, 2.0):
        V(sc, (x, 1.5, 5.15), (0.9, 1.0, 0.06), '#8fd0ff', 'clean')


def laundro_ext(sc, t, seed=11, cars=True, moonc=None, moon_mood='flat', moon_r=5.5):
    SKIPT.extend([(0.0, 3.7), (2.2, 1.0), (-3.0, 1.0)])
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=False, benches=False)
    V(sc, (0, 1.6, 6.0), (6.0, 3.2, 1.4), '#7fc8e8', 'clean')                     # laundromat building
    V(sc, (0, 3.3, 6.0), (6.2, 0.25, 1.5), '#2f7fd6', 'clean')
    V(sc, (0, 2.75, 5.25), (3.8, 0.55, 0.12), '#ffffff', 'clean')
    label(sc, (0, 2.75, 5.17), 'SUDS LAUNDROMAT', 0.34, (0.12, 0.4, 0.8))
    V(sc, (0.0, 1.05, 5.28), (1.1, 2.0, 0.06), '#2f7fd6', 'clean')                # door
    V(sc, (0.0, 1.2, 5.24), (0.8, 1.2, 0.02), '#fff1c0', glow=True)
    for x in (-2.0, 2.0):                                                         # windows with washers inside
        V(sc, (x, 1.45, 5.26), (1.9, 1.1, 0.04), '#fff1c0', glow=True)
        for k in range(3):
            sc.cyl((x - 0.6 + k * 0.6, 1.3, 5.22), 0.2, 0.01, '#9aa3ab', PLASTIC, round_=0.005, R=rotm(0, math.pi / 2, 0))
    sc.box((1.6, 0.55, 4.75), (0.38, 0.5, 0.03), '#1f2a1f', SMOOTH, round_=0.02, R=rotm(0, -0.15, 0))   # chalkboard
    label(sc, (1.6, 0.72, 4.71), 'OPEN MIC', 0.13, (1, 1, 1))
    label(sc, (1.6, 0.5, 4.71), 'TONIGHT', 0.12, (1, 0.85, 0.35))
    if moonc is not None:
        moon(sc, moonc, moon_r, moon_mood, t)


def plaza(sc, t, seed=7, board='MOON: 400 FT'):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=False, kids=False, benches=False)
    stage(sc, z=1.2)
    signboard(sc, (0, 2.85, 2.86), 1.6, 0.3, '#1f2a44', 'DEPT. OF MOON', (1, 0.85, 0.35), 0.34)
    V(sc, (0, 0.6 + 0.55, 1.6), (0.9, 1.1, 0.55), '#7a4a2a', 'plank')              # podium on the stage
    V(sc, (0, 0.6 + 1.13, 1.55), (1.05, 0.07, 0.7), '#5a3520', 'plank')
    signboard(sc, (0, 1.25, 1.31), 0.4, 0.13, '#1f2a44', 'GROAN OFFICER', (1, 0.85, 0.35), 0.1)
    sc.cap((0, 1.76, 1.45), (0, 2.0, 1.32), 0.02, '#2a2a30', mat=PLASTIC)
    sc.ell((0, 2.02, 1.3), (0.05, 0.05, 0.05), '#7a7a82', PLASTIC)
    moon_board(sc, (3.3, 2.0, 1.8), board)


def groaners(sc, t, seed, xs, z=-0.2, facing_cam=True, n_dogs=1, mode='groan'):
    rng = np.random.default_rng(seed)
    for k, x in enumerate(xs):
        p = rperson(rng)
        zz = z + (0.35 if k % 2 else 0.0)
        yaw = (0.15 * (-1 if x > 0 else 1)) if facing_cam else math.pi + 0.1 * math.sin(k)
        noob(sc, (x, 0.0, zz), 0.82, yaw, **person_mode(t, k, mode, x), **p)
        if k == 2 and n_dogs:
            vc.dog(sc, (x + 0.6, 0.0, zz - 0.3), 0.5, 0.2, fur='#c98a4b', belly='#f0d7b2', ear='#7c4f28', t=t,
                   lid=0.6 if mode == 'groan' else 0.0)


# ---------------------------------------------------------------- shots
TINT = {}
KIND = {(7, 0): 'dusk', (9, 1): 'dim', (10, 0): 'night', (11, 0): 'dim', (11, 1): 'dim', (12, 0): 'dim',
        (12, 1): 'dim', (13, 0): 'dim', (13, 1): 'dim', (14, 0): 'dim', (14, 1): 'dusk', (16, 0): 'warm', (16, 1): 'dusk'}
DIST = {(0, 0): 1.1, (2, 0): 1.35, (4, 0): 1.15, (5, 1): 1.2, (7, 1): 1.3,
        (8, 1): 1.25, (12, 0): 1.5, (15, 0): 1.35, (15, 1): 1.2, (16, 1): 1.2}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.0)

    def b(t):
        LIGHT['kind'] = KIND.get((i, part), 'day')
        sc, c, g, fov = inner(t)
        mark_glow(sc)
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
        SKIPT.clear()
        if key == (0, 0):                                      # zoom onto a guy laughing at a phone; the moon dips
            street(sc, t, 0); crowd(sc, t, 1, n=22, xr=(-8, 8), pets=0.7, far=6, avoid=(0.0, 2.2, 0))
            rng = np.random.default_rng(2)
            noob(sc, (0.6, 0.12, -1.9), 0.95, -0.3, **laugh(t, 1), **rperson(rng))
            a = noob(sc, (-0.8, 0.12, -1.9), 0.95, 0.3, mood='smug', arm=0.1, arm2=1.0, hold=0.8, look=(0.5, 0.0),
                     **rperson(rng))
            h = a['hand1']; phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 0.3, 1.4, 0.9)
            vc.dog(sc, (1.7, 0.12, -2.1), 0.7, -0.4, fur='#f2f2f2', belly='#ffffff', ear='#c98a4b', t=t)
            moon(sc, DAYMOON[0], DAYMOON[1], 'smug', t)
            return (sc,) + zoom_in(t, dur, (-0.6, 1.5, -7.4), (0.6, 2.9, -1.9), start_c=(-5, 40, -12))
        if key == (0, 1):                                      # low angle: the moon over the rooftops, board ticks
            SKIPT.extend([(0.0, 3.7), (2.2, 1.0), (-3.0, 1.0)])
            street(sc, t, 3, kids=False); crowd(sc, t, 4, n=14, xr=(-7, 7), pets=0.5, near=1.0)
            moon(sc, (1.5, 13.5 - 0.6 * u, 40.0), 7.0, 'smug', t, look=(0, -0.6))
            moon_board(sc, (-1.3, 2.0, 4.9), 'MOON: 400 FT' if t < dur * 0.55 else 'MOON: 399 FT')
            return (sc,) + cam((-0.6, 1.3, -4.6), (0.4, 5.0, 12.0), t, dur, 0.1, 0.006, 58)
        if key == (1, 0):                                      # boarded-up comedy club
            comedy_club(sc, t, 5)
            rng = np.random.default_rng(6)
            for k, x in enumerate((-3.2, 2.9)):
                xx = x + (0.4 * t if k == 0 else -0.35 * t)
                noob(sc, (xx, 0.12, BACK_Z), 0.82, (-1.3 if k == 0 else 1.3), walk=t * 7 + k, swing=1.0,
                     mood='flat', look=(0.4 * (1 if k else -1), 0.1), **rperson(rng))
            return (sc,) + cam((0.3, 2.3, -2.8), (0.0, 2.2, 5.0), t, dur, 0.12, 0.006, 50)
        if key == (1, 1):                                      # tall guys duck
            street(sc, t, 8, kids=False); crowd(sc, t, 9, n=14, xr=(-7, 7), pets=0.6, near=1.0)
            x = -0.9 + 0.7 * u
            sc.push((x, 0.12, -1.9), rotm(-1.2, -0.38, 0), 1.0)
            noob(sc, (0, 0, 0), 1.18, 0.0, walk=t * 6, swing=0.8, mood='shock', look=(0, 0.8),
                 skin='#a8693f', shirt='#2ecc71', pants='#1f2a44', hat='cap', hatcol='#2f7fd6', hair='#111111')
            sc.pop()
            a = noob(sc, (x + 1.5, 0.12, -1.9), 0.7, -1.0, walk=t * 7, swing=1.0, mood='smug', look=(-0.5, 0.3),
                     skin='#f2c9a8', shirt='#ff8c1a', pants='#3a3a3a', hat='hair', hair='#c94d1a')
            moon(sc, (2.0, 12.0, 38.0), 7.0, 'smug', t)
            bub(sc, a['top'], 'watch your head', 0.3)
            return (sc,) + cam((x + 0.2, 1.6, -7.6), (x + 0.4, 2.4, -1.9), t, dur, 0.1, 0.006, 52)
        if key == (2, 0):                                      # plaza crowd groans; the moon zips up
            plaza(sc, t, 7)
            groaners(sc, t, 10, (-2.6, -1.3, 0.0, 1.3, 2.6), z=-0.6)
            moon(sc, (1.0, 15.0 + 4.0 * ease(u * 1.4), 52.0), 7.0, 'shock', t)
            return (sc,) + cam((0.2, 2.2, -5.6), (0.0, 2.6, 2.0), t, dur, 0.12, 0.006, 52)
        if key == (2, 1):                                      # ...so the town hired Hal
            plaza(sc, t, 7)
            hal(sc, (0.0, 0.6, 2.05), 0.95, 0.0, mood='flat', arm=0.1, look=(0, 0.1))
            groaners(sc, t, 12, (-2.4, 2.4), z=-0.4, facing_cam=False, n_dogs=0, mode='still')
            moon(sc, DAYMOON[0], DAYMOON[1], 'flat', t)
            return (sc,) + cam((0.5, 1.4, -3.4), (0.0, 2.6, 2.0), t, dur, 0.18, 0.005, 48)
        if key == (3, 0):                                      # least funny man alive (crickets)
            plaza(sc, t, 7)
            hal(sc, (0.0, 0.6, 2.05), 0.95, 0.0, mood='flat', talk=speak(t) * 0.6, look=(0, 0.0), arm=0.1, arm2=0.1)
            bub(sc, (0.6, 3.1, 2.0), 'knock knock.', 0.0)
            return (sc,) + cam((0.4, 2.7, -0.9), (0.0, 2.55, 2.0), t, dur, 0.15, 0.004, 44)
        if key == (3, 1):                                      # Official Groan Officer (badge)
            plaza(sc, t, 7)
            hal(sc, (0.0, 0.6, 2.05), 0.95, 0.0, has_badge=True, mood='flat', pose='shrug', look=(0, 0.1))
            return (sc,) + cam((-0.3, 2.3, -1.2), (0.0, 2.1, 2.0), t, dur, 0.15, 0.004, 46)
        if key == (4, 0):                                      # wide: puns push the moon up twelve feet
            plaza(sc, t, 7, board='MOON: +12 FT' if t > 0.6 else 'MOON: 388 FT')
            hal(sc, (0.0, 0.6, 2.05), 0.95, 0.0, has_badge=True, mood='smug', talk=0.0, look=(0, 0.2), arm=0.1,
                arm2=1.2)
            groaners(sc, t, 14, (-2.8, -1.4, 1.4, 2.8), z=-0.9, facing_cam=False)
            moon(sc, (2.0, 16.0 + 6.0 * ease(u), 55.0), 7.0, 'shock', t)
            return (sc,) + swoop((-1.6, 2.6, -6.2), (0.8, 3.0, -5.6), (0.0, 3.2, 2.0), (0.6, 3.6, 2.0), t, dur, 52, 0.005)
        if key == (4, 1):                                      # he hates it
            plaza(sc, t, 7)
            hal(sc, (0.0, 0.6, 2.05), 0.95, 0.0, has_badge=True, mood='angry', arm=0.15, arm2=0.15, look=(-0.3, -0.2))
            return (sc,) + cam((0.2, 2.45, -0.6), (0.0, 2.5, 2.0), t, dur, 0.2, 0.004, 44)
        if key == (5, 0):                                      # at home, writing the real jokes
            living_room(sc, t, lamp_on=True)
            seated(sc, 2.4, 0.0, 2.45, 0.0, 0.95, '#5a3520',
                   who=lambda s_, p_, z_, y_, **k: hal(s_, p_, z_, y_, **k), mood='smug', look=(0, -0.5), arm=0.5,
                   arm2=0.6, talk=0.0)
            notebook(sc, (2.3, 0.69, 1.8), 0.0, 1.6, tilt=-1.5)
            return (sc,) + cam((1.7, 2.2, -1.4), (2.3, 1.5, 2.0), t, dur, 0.15, 0.004, 48)
        if key == (5, 1):                                      # REAL JOKES. too powerful.
            living_room(sc, t, lamp_on=True)
            a = hal(sc, (1.6, 0.0, 1.3), 0.95, 0.0, book=False, mood='smug', arm=0.45, arm2=0.45, hold=0.9,
                    look=(0.0, -0.1))
            h = (1.6, 1.5, 0.7)
            notebook(sc, h, 0.0, 2.4, tilt=-0.05)
            sparkle(sc, (h[0], h[1], h[2] - 0.1), t, 8, 0.55, 1.2)
            glow(sc, (h[0], h[1], h[2] - 0.1), 0.5, (1.0, 0.85, 0.4), 0.3)
            return (sc,) + cam((1.5, 2.1, -1.6), (1.6, 1.8, 1.3), t, dur, 0.18, 0.004, 46)
        if key == (6, 0):                                      # Junie laughs. Quietly.
            living_room(sc, t)
            seated(sc, -1.2, 0.0, 2.0, 0.0, 0.66, '#2e7d32', chair_on=False,
                   who=lambda s_, p_, z_, y_, **k: junie(s_, p_, z_, y_, **k), mood='smile', lid=0.6,
                   pose='facepalm', talk=0.2)
            hal(sc, (1.0, 0.0, 1.6), 0.95, 0.6, book=True, mood='smile', look=(-0.6, -0.2))
            return (sc,) + cam((-0.9, 1.7, -1.0), (-1.0, 1.3, 1.9), t, dur, 0.15, 0.004, 48)
        if key == (6, 1):                                      # ...the moon dips one foot in the window
            living_room(sc, t, moon_y=4.6 - 0.3 * ease(u), moon_mood='smug')
            junie(sc, (0.4, 0.0, 1.9), 0.72, math.pi - 0.3, mood='smile', look=(0.4, 0.4))
            return (sc,) + cam((0.2, 1.9, -1.8), (1.0, 2.0, 3.0), t, dur, 0.12, 0.004, 50)
        if key == (7, 0):                                      # zoom to the laundromat at dusk
            laundro_ext(sc, t, 11, moonc=(5.0, 16.0, 60.0))
            crowd(sc, t, 12, n=14, xr=(-7, 7), pets=0.5, near=1.0, avoid=(-0.8, 2.0, 5))
            hal(sc, (-0.8 + 0.5 * u, 0.12, BACK_Z), 0.95, -1.2, book=True, walk=t * 7, swing=1.0, mood='smug',
                look=(0.3, 0.1))
            junie(sc, (-1.9 + 0.5 * u, 0.12, BACK_Z - 0.2), 0.72, -1.2, walk=t * 8, swing=1.0, mood='smile')
            return (sc,) + zoom_in(t, dur, (-0.6, 2.4, -3.2), (-0.3, 1.9, 4.3))
        if key == (7, 1):                                      # Hal on the tiny stage with the notebook
            laundromat(sc, t, moon_z=40.0)
            hal(sc, (0.0, 0.26, 1.9), 0.95, 0.0, book=True, mood='shock', lid=0.0, look=(0, 0.0))
            mic_stand(sc, 0.55, 0.26, 1.5)
            rng = np.random.default_rng(20)
            for k, x in enumerate((-1.5, 1.5)):
                seated(sc, x, 0.0, -0.5, math.pi + 0.2 * (1 if x > 0 else -1), 0.82, '#2f7fd6', mood='smile',
                       **rperson(rng))
            return (sc,) + cam((0.3, 2.2, -2.6), (0.0, 1.9, 1.9), t, dur, 0.18, 0.004, 48)
        if key == (8, 0):                                      # chat, he was funny
            laundromat(sc, t, moon_z=40.0)
            hal(sc, (0.0, 0.26, 1.9), 0.95, 0.0, book=True, mood='smile', pose='point', talk=speak(t), look=(-0.2, 0.0))
            mic_stand(sc, 0.55, 0.26, 1.5)
            return (sc,) + cam((-0.6, 2.4, -1.0), (0.0, 2.2, 1.9), t, dur, 0.18, 0.006, 46)
        if key == (8, 1):                                      # the whole laundromat lost it
            laundromat(sc, t, moon_z=40.0, audience_view=True)
            audience_rows(sc, t, 21, 'laugh', junie_mode='laugh')
            label(sc, (2.4, 2.6, 0.3), 'LMAOOO', 0.17, kind='bubble')
            return (sc,) + cam((0.0, 2.5, -3.6), (0.0, 1.5, 1.0), t, dur, 0.12, 0.012, 50)
        if key == (9, 0):                                      # thirty years, first laugh
            laundromat(sc, t, moon_z=26.0)
            hal(sc, (0.0, 0.26, 1.9), 0.95, 0.0, book=True, mood='smile', lid=0.3, arm=2.3 + 0.2 * math.sin(t * 8),
                look=(0, 0.3))
            sparkle(sc, (0.0, 3.0, 1.8), t, 8, 0.7, 1.2)
            return (sc,) + cam((0.0, 2.5, -0.9), (0.0, 2.45, 1.9), t, dur, 0.22, 0.004, 44)
        if key == (9, 1):                                      # then it got dark
            laundromat(sc, t, night=1.0, moon_z=22.0 - 8.0 * ease(u), moon_mood='flat', audience_view=True)
            audience_rows(sc, t, 21, 'shock', junie_mode='shock')
            return (sc,) + cam((0.0, 2.0, -3.6), (0.0, 1.9, 2.0), t, dur, 0.1, 0.004, 50)
        if key == (10, 0):                                     # the moon is in the parking lot
            laundro_ext(sc, t, 11, moonc=(0.5, 6.4 - 0.2 * u, 13.5), moon_mood='smug', moon_r=5.6)
            crowd(sc, t, 22, n=12, xr=(-7, 7), pets=0.6, near=3.0, walking=False, mood='shock', look_at=(0, 0.9))
            glow(sc, (0.5, 6.4, 8.0), 4.0, (0.85, 0.9, 1.0), 0.22)
            return (sc,) + cam((-0.5, 1.3, -3.6), (0.2, 4.4, 8.0), t, dur, 0.12, 0.008, 56)
        if key == (11, 0):                                     # the crowd was glazing
            laundromat(sc, t, night=1.0, moon_z=13.0, moon_mood='smug', audience_view=True)
            audience_rows(sc, t, 21, 'cheer', junie_mode='worried')
            label(sc, (0.8, 2.5, 0.3), 'MORE', 0.17, kind='bubble')
            return (sc,) + cam((0.3, 2.1, -3.2), (0.0, 1.6, 1.2), t, dur, 0.12, 0.01, 50)
        if key == (11, 1):                                     # one more joke and it lands
            laundromat(sc, t, night=1.0, moon_z=12.5 - 0.6 * u, moon_mood='smug')
            hal(sc, (0.0, 0.26, 1.9), 0.95, 0.0, book=True, mood='shock', lid=0.0, look=(0.0, -0.3))
            return (sc,) + cam((0.4, 2.0, -1.3), (0.0, 2.3, 1.9), t, dur, 0.2, 0.004, 46)
        if key == (12, 0):                                     # Hal looks at Junie: she isn't laughing
            laundromat(sc, t, night=1.0, moon_z=12.0, moon_mood='smug', audience_view=True)
            audience_rows(sc, t, 21, 'cheer', junie_mode='worried', n_back=3)
            return (sc,) + cam((-0.7, 1.7, -1.6), (-0.8, 1.45, 0.3), t, dur, 0.2, 0.004, 48)
        if key == (12, 1):                                     # he tears up the notebook
            laundromat(sc, t, night=1.0, moon_z=12.0, moon_mood='shock')
            a = hal(sc, (0.0, 0.26, 1.9), 0.95, 0.0, mood='angry', arm=1.1 + 0.6 * ease(u * 2), arm2=1.1 + 0.6 * ease(u * 2),
                    hold=0.8, look=(0, 0.1))
            for hk, sg in (('hand-1', -1), ('hand1', 1)):
                h = a[hk]
                V(sc, (h[0], h[1] + 0.12, h[2] - 0.1), (0.14, 0.32, 0.04), '#c0392b', R=rotm(0, 0, sg * 0.3))
            if t > 0.25:
                paper_burst(sc, t - 0.25, (0.0, 2.3, 1.7), 30, 4, 1.4)
            return (sc,) + cam((0.3, 2.2, -1.6), (0.0, 2.2, 1.9), t, dur, 0.15, 0.008, 46)
        if key == (13, 0):                                     # why did the moon skip dinner?
            laundromat(sc, t, night=1.0, moon_z=12.0, moon_mood='flat')
            hal(sc, (0.0, 0.26, 1.9), 0.95, 0.0, mood='flat', talk=speak(t), look=(0, 0.0), arm=0.1, arm2=0.1)
            mic_stand(sc, 0.0, 0.26, 1.45)
            paper_burst(sc, 1.6, (0.0, 2.3, 1.7), 30, 4, 1.4)
            return (sc,) + cam((0.0, 2.35, -0.7), (0.0, 2.35, 1.9), t, dur, 0.18, 0.003, 44)
        if key == (13, 1):                                     # it was full.
            laundromat(sc, t, night=1.0, moon_z=12.0, moon_mood='angry')
            hal(sc, (0.0, 0.26, 1.9), 0.95, 0.0, mood='smug', talk=speak(t), pose='shrug', look=(0, 0.1))
            mic_stand(sc, 0.0, 0.26, 1.45)
            paper_burst(sc, 1.6, (0.0, 2.3, 1.7), 30, 4, 1.4)
            return (sc,) + cam((0.3, 2.3, -1.5), (0.0, 2.2, 1.9), t, dur, 0.12, 0.003, 46)
        if key == (14, 0):                                     # the biggest groan in history
            laundromat(sc, t, night=1.0, moon_z=12.0 + 14 * ease(u * 1.3), moon_mood='shock', audience_view=True)
            audience_rows(sc, t, 21, 'groan', junie_mode='laugh')
            label(sc, (2.4, 2.4, 0.3), 'boooo', 0.17, kind='bubble')
            return (sc,) + cam((0.0, 2.2, -3.0), (0.0, 1.5, 1.2), t, dur, 0.15, 0.012, 50)
        if key == (14, 1):                                     # the moon went home (held beat)
            laundro_ext(sc, t, 11, moonc=(0.5 + 3 * ease(u), 8.0 + 16.0 * ease(u * 1.2), 15.0 + 45.0 * ease(u * 1.2)),
                        moon_mood='sleepy', moon_r=5.6)
            crowd(sc, t, 22, n=12, xr=(-7, 7), pets=0.6, near=3.0, walking=False, cheer=True, look_at=(0, 0.8),
                  avoid=(-0.2, 1.8, 5))
            hal(sc, (-0.9, 0.12, BACK_Z - 0.2), 0.95, 0.25, mood='smile', look=(0.2, 0.7), arm=0.1)
            junie(sc, (0.4, 0.12, BACK_Z - 0.3), 0.72, -0.2, mood='smile', pose='cheer', look=(0, 0.7))
            return (sc,) + cam((-0.3, 1.9, -1.0), (-0.2, 2.7, 6.0), t, dur, 0.12, 0.005, 58)
        if key == (15, 0):                                     # Hal's washed (a pun, a groan)
            street(sc, t, 30, kids=False); crowd(sc, t, 31, n=14, xr=(-7, 7), pets=0.5, near=1.0, avoid=(0, 2, 0))
            hal(sc, (-0.3, 0.12, -1.9), 0.95, 0.4, has_badge=True, mood='smug', talk=0.0, look=(0.6, 0.1), arm=0.1,
                arm2=1.3)
            rng = np.random.default_rng(32)
            noob(sc, (1.0, 0.12, -1.9), 0.9, -0.5, pose='facepalm', mood='angry', **rperson(rng))
            moon(sc, DAYMOON[0], DAYMOON[1], 'sleepy', t)
            return (sc,) + cam((0.4, 2.0, -6.4), (0.2, 1.9, -1.9), t, dur, 0.15, 0.006, 48)
        if key == (15, 1):                                     # also, a hero
            street(sc, t, 33); crowd(sc, t, 34, n=16, xr=(-8, 8), pets=0.6, near=1.0, cheer=True, avoid=(0, 2.5, 0))
            hal(sc, (0.0, 0.12, -1.9), 0.95, 0.0, has_badge=True, mood='smile', pose='wave', look=(0, 0.1))
            rng = np.random.default_rng(35)
            for k, x in enumerate((-1.6, 1.6)):
                noob(sc, (x, 0.12, -1.7), 0.8, 0.4 * (1 if x < 0 else -1), pose='cheer', mood='smile', **rperson(rng))
            confetti(sc, t, 30, (-2.5, 2.5), (-2.5, -1.0), 4.0, 5)
            moon(sc, DAYMOON[0], DAYMOON[1], 'smile', t)
            return (sc,) + swoop((-1.2, 1.6, -6.4), (0.8, 1.9, -6.0), (0.0, 1.9, -1.9), (0.0, 1.9, -1.9), t, dur, 50, 0.005)
        if key == (15, 2):                                     # badge and all
            street(sc, t, 33); crowd(sc, t, 34, n=12, xr=(-8, 8), pets=0.6, near=1.0, avoid=(0, 2.5, 0))
            hal(sc, (0.0, 0.12, -1.9), 0.95, 0.0, has_badge=True, mood='smug', pose='point', look=(0.2, -0.3))
            sparkle(sc, (0.2, 1.68, -2.2), t, 6, 0.22, 0.8)
            return (sc,) + cam((0.15, 1.85, -4.4), (0.1, 1.85, -1.9), t, dur, 0.2, 0.004, 44)
        if key == (16, 0):                                     # Junie laughs at the full one
            living_room(sc, t, moon_y=4.6, lamp_on=True)
            seated(sc, -1.2, 0.0, 2.0, 0.0, 0.66, '#2e7d32', chair_on=False,
                   who=lambda s_, p_, z_, y_, **k: junie(s_, p_, z_, y_, **k), **laugh(t, 2, 0.3))
            hal(sc, (1.0, 0.0, 1.6), 0.95, 0.6, has_badge=True, mood='smile', pose='shrug', look=(-0.6, -0.2))
            return (sc,) + cam((-1.0, 1.7, -1.2), (-0.95, 1.35, 1.9), t, dur, 0.15, 0.004, 48)
        if key == (16, 1):                                     # one foot. worth it.
            living_room(sc, t, moon_y=4.6 - 0.4 * ease(u * 1.5), moon_mood='smile', lamp_on=True)
            hal(sc, (0.3, 0.0, 1.5), 0.95, math.pi - 0.15, has_badge=False, mood='smile', look=(0, 0.4), arm=0.1)
            junie(sc, (1.9, 0.0, 1.5), 0.72, math.pi + 0.15, mood='smile', look=(0, 0.5), arm=0.1)
            return (sc,) + cam((1.1, 2.7, -2.0), (1.1, 2.2, 3.0), t, dur, 0.1, 0.004, 50)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('-1 FT', 0.72, 0.42, 0.9, 9, (1.0, 0.85, 0.3), 140, 0.1)],
    (4, 0): [('+12 FT', 0.5, 0.22, 0.6, 9, (0.3, 0.95, 0.5), 140, -0.06)],
    (9, 0): [('FIRST LAUGH', 0.5, 0.2, 0.2, 9, (1.0, 0.85, 0.3), 110, -0.05)],
    (11, 1): [('3 FT', 0.75, 0.24, 0.4, 9, (1.0, 0.3, 0.3), 170, 0.12)],
    (15, 1): [('+1000 AURA', 0.5, 0.22, 0.1, 9, (0.78, 0.5, 1.0), 120, 0.06)],
    (16, 1): [('-1 FT', 0.72, 0.24, 0.9, 9, (1.0, 0.85, 0.3), 140, 0.1)],
}


def shots():
    out = []
    for i in range(N):
        st = part_starts(i) + [D[i]]
        for p in range(len(st) - 1):
            out.append((i, p, st[p], st[p + 1] - st[p]))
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


def overlay(i, off, build, dur, part=0):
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
        draw_fx(ctx, sc, c, g, fov, t)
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
        if (c[2] < -8.6 or abs(c[0]) > 16.0) and c[1] < 6.0:   # high above the island (zoom-ins) is clear of the rim rocks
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
            st = render_scene(f'{OUT}/st.png', 0, b, overlay(i, off, b, dur, part), rw=rw, rh=rw * 16 // 9,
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
        half = os.environ.get('HALF')                            # HALF=0/1: render only every other shot (two processes)
        for n_, (i, part, off, dur) in enumerate(SH):
            f = f'{OUT}/shot{n_:02d}.mp4'
            if half and n_ % 2 != int(half):
                continue
            if not os.path.exists(f):
                b = build_shot(i, part, dur)
                render_scene(f, dur, b, overlay(i, off, b, dur, part), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        if half:
            sys.exit(0)
        total = sum(D)
        a = music(total, sum(D[:15]) - PAUSE[14] - 0.15) * 0.9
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
