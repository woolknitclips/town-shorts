# STORY SPINE (episode 024, mood: WARMING)  -- category: SKY AND SPACE (stars over houses)
# RULE: in this town, every time someone tells you goodnight, a star lights up over your house. Ripples: popular kids'
#   houses glow like noon so their neighbors sleep in sunglasses; the mayor says "goodnight, everybody" at breakfast.
# HERO: Walt, 78, across the street from little Ivy. WANT: to see the comet that passes once every sixty years (his
#   last chance). FLAW: he shuts everyone out - hasn't told anyone goodnight since 1987, shuts the curtain on Ivy's
#   flashlight every night. Certified unc.
# STAKES: the comet is invisible through the town's goodnight stars; if he can't darken the town he misses it for good.
# PLAN: he goes door to door - "nobody say goodnight" - and at eleven the town goes dark. It works: there it is.
# THE TURN (lines 8-9): Ivy's window. Her mom works nights; the flashlight she blinks at him every night was her
#   goodnight - to him. Nobody has told HER goodnight either (her roof is as dark as his).
# THE CHOICE (10-11): he opens his window and says it. Thirty-nine years of saved-up goodnights come out at once: a
#   giant star turns the street to noon - and the comet is gone. He gives up the comet for her.
# CHANGE: Ivy says it back - the first star ever over Walt's roof (held beat); he waits sixty years for the comet,
#   happily, and now says goodnight to everyone every night.
# PLANTS: (1) "neighbors sleep in sunglasses" -> Ivy sleeps in sunglasses. (2) the flashlight / shut curtain -> the
#   reveal, then he opens the window. (3) "since 1987" -> "thirty-nine years of goodnights at once". (4) the mayor's
#   goodnights -> "Mayor: 'see ya.'" (5) the telescope / comet -> "He'll wait."
# THEME (never said): the light that matters is the one you give, not the one you were waiting to see.
# SETUP/JOKE: 0 S, 1 J, 2 J, 3 J, 4 J (Curtain.), 5 S+J (all that love), 6 S, 7 J (see ya), 8 TURN, 9 TURN (held beat),
#   10 CHOICE, 11 J (comet gone), 12 peak + held beat, 13 J (he'll wait), 14 J button (callback).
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

OUT = 'ep28'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, when someone tells you goodnight, a star lights up over your house.',
         'Popular kids glow like noon. Neighbors sleep in sunglasses.',
         "The mayor says 'goodnight' at breakfast.",
         'Walt: no goodnights since 1987. Certified unc.',
         'Every night, Ivy across the street blinks a flashlight at him. Curtain.',
         "Tonight, a comet. Problem: you can't see it through all that love.",
         "Walt went door to door. 'Nobody say goodnight.'",
         "At eleven, the town went dark. Mayor: 'see ya.'",
         "There it was. Then he saw Ivy's window.",
         'Mom works nights. The flashlight was her goodnight. To him.',
         "Walt opened his window. 'Goodnight, Ivy.'",
         'Thirty-nine years of goodnights at once. The comet? Gone.',
         "Then a tiny voice said, 'Goodnight, Walt.'",
         "The comet's back in sixty years. He'll wait.",
         'Now he says it every night. Ivy sleeps in sunglasses.']
N = len(LINES)
# word indexes where a new shot starts; a negative number = that many seconds before the end of the line (held beats)
SPLIT = {0: 8, 1: 5, 3: 5, 4: [6, 11], 5: 3, 6: 5, 7: 6, 8: 3, 9: [3, 8], 10: 4, 11: 6, 12: -1.5, 14: 6}


def splits(i):
    sp = SPLIT.get(i, [])
    return sp if isinstance(sp, list) else [sp]


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.05) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.85) * FPS) / FPS
PAUSE = {9: 0.6, 12: 1.2}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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



def shot_off(i, part):
    if part == 0:
        return 0.0
    v = splits(i)[part - 1]
    x = D[i] + v if v < 0 else WT[i][v][1] - 0.05
    return round(x * FPS) / FPS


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
WS, IS = 0.95, 0.62                                        # Walt / Ivy scale
WALT = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#b5651d', pants='#4a4a52', hat='hair', hair='#e9e7e3', glasses=True)
IVY = dict(skin='#8a5a3a', shirt='#ffd6e0', stripes='#ffffff', pants='#ffd6e0', hat='bun', hair='#1a1410')
POP = dict(skin='#f2c9a8', shirt='#ff8fd1', jacket='#ffffff', pants='#7d3cff', hat='long', hair='#e8c26a')
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#c8102e',
             hair='#9a9a9a')
MAYOR_PJ = dict(skin='#f2c9a8', shirt='#9fc5e8', stripes='#ffffff', pants='#9fc5e8', hat='hair', hair='#9a9a9a')
NEIGH = dict(skin='#a8693f', shirt='#c8f0c0', stripes='#ffffff', pants='#c8f0c0', hat='hair', hair='#1a1410')
SUNNY = dict(skin='#f5cd8f', shirt='#fff1a8', stripes='#ffffff', pants='#fff1a8', hat='messy', hair='#c94d1a')
PJ_COLS = ['#9fc5e8', '#ffd6e0', '#c8f0c0', '#fff1a8', '#d9c7f0', '#ffcf9f']
WALT_WALL, WALT_ROOF = '#b8d8a8', '#4a4a52'
IVY_WALL, IVY_ROOF = '#f6d77a', '#7a3b2e'
STAR = '#ffe58a'
VS = vc.VOX_SCALE
NIGHT = (0.42, 0.48, 0.82)

# sunglasses: glasses='shades' draws dark lenses (the template's glasses stay as they were)
_hw = rbxcast.headwear


def _headwear(sc, Hh, hat, hair, hc, hatc, glasses):
    _hw(sc, Hh, hat, hair, hc, hatc, bool(glasses) and glasses != 'shades')
    if glasses == 'shades':
        for sx in (-1, 1):
            rbxcast.rbox(sc, (sx * 0.105, 0.035, -Hh - 0.014), (0.17, 0.12, 0.024), '#111114', 0.025)
        rbxcast.rbox(sc, (0, 0.06, -Hh - 0.012), (0.07, 0.025, 0.02), '#111114', 0.006)


rbxcast.headwear = _headwear


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def pj(rng):
    c = PJ_COLS[rng.integers(len(PJ_COLS))]
    p = rperson(rng)
    p.update(shirt=c, pants=c, stripes='#ffffff', jacket=None)
    if p['hat'] == 'cap':
        p['hat'] = 'hair'
    return p


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


# ---------------------------------------------------------------- night lighting (ep16 / ep22 system)
class Glow(list):
    """a colour that ignores the night tint (stars, lit windows, lamps, flashlights)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.32, 0.36, 0.68), 'eve': (0.46, 0.46, 0.78), 'dark': (0.26, 0.28, 0.56),
         'cozy': (0.62, 0.5, 0.62), 'warm': (0.66, 0.56, 0.66), 'gold': (1.02, 0.88, 0.66)}
NIGHT_SKY = ('night', 'eve', 'dark', 'cozy', 'warm')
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
    if kind not in NIGHT_SKY:
        return _orig_sky(w, h, seed)
    key = (w, h, kind)
    if key in _skies:
        return _skies[key]
    y = np.linspace(0, 1, h)[:, None]
    top, bot = np.array([78, 30, 16], float), np.array([150, 82, 60], float)          # BGR: deep blue -> violet
    if kind == 'warm':
        bot = np.array([140, 96, 120], float)
    img = np.ascontiguousarray((top * (1 - y) + bot * y)[:, None, :].repeat(w, 1).reshape(h, w, 3))
    rng = np.random.default_rng(5)
    n = int(w * h / (600 if kind == 'dark' else 1400))                                 # blackout: the real stars come out
    for _ in range(n):
        x, yy = int(rng.uniform(0, w)), int(rng.uniform(0, 0.6) * h)
        b = rng.uniform(110, 235) if kind == 'dark' else rng.uniform(80, 170)
        cv2.circle(img, (x, yy), 1, (b, b, b * 0.95), -1)
    moon = np.zeros((h, w), np.float32)
    cv2.circle(moon, (int(0.8 * w), int(0.09 * h)), int(0.05 * w), 1.0, -1)
    halo = cv2.GaussianBlur(moon, (0, 0), w * 0.04)
    img = img * (1 - moon[..., None]) + np.array([200, 235, 250]) * moon[..., None] + 70 * halo[..., None]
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
    sc.glows.append((tuple(sc._w(p)), r * sc.S[-1], col, a))


def beam(sc, p0, p1, r0=0.06, r1=0.6, a=0.28):
    if not hasattr(sc, 'beams'):
        sc.beams = []
    sc.beams.append((tuple(p0), tuple(p1), r0, r1, a))


def comet(sc, p, a=1.0):
    if not hasattr(sc, 'comets'):
        sc.comets = []
    sc.comets.append((tuple(p), a))


def flick(t, k=0):
    return 0.85 + 0.15 * math.sin(t * 7 + k * 2.1)


def yaw_to(sx, sz, tx, tz):
    """yaw that turns a person at (sx, sz) to face (tx, tz) (people face -z at yaw 0)."""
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


def back_out(q):
    q = max(0.0, min(1.0, q))
    return 1 + 2.70158 * (q - 1) ** 3 + 1.70158 * (q - 1) ** 2


# ---------------------------------------------------------------- props
def star(sc, p, s=0.3, t=0.0, k=0, pop=1.0, col=STAR, halo=0.42):
    """a goodnight star: glowing five-point star with a soft halo; pop 0..1 scales it in (ease-out-back)."""
    if pop <= 0:
        return
    ss = s * back_out(pop) * (1 + 0.07 * math.sin(t * 3.1 + k * 1.7))
    if ss <= 0.01:
        return
    sc.push(p, rotm(0, 0, 0.12 * math.sin(t * 0.8 + k)), 1.0)
    sc.ell((0, 0, 0), (0.36 * ss, 0.36 * ss, 0.12 * ss), col, yarn3d.EMIT)
    for j in range(5):
        a = math.pi / 2 + j * 2 * math.pi / 5
        sc.box((math.cos(a) * 0.52 * ss, math.sin(a) * 0.52 * ss, 0), (0.15 * ss, 0.44 * ss, 0.08 * ss), col, yarn3d.EMIT,
               round_=0.07 * ss, R=rotm(0, 0, a - math.pi / 2))
    if halo > 0:
        glow(sc, (0, 0, -0.05), 2.4 * ss, (1.0, 0.9, 0.55), halo)
    sc.pop()


def roof_stars(sc, t, seed, counts, s=0.2, pops=None):
    """stars over the front-row houses of suburb(seed). counts: one number per house (8 houses, x = -15.4 .. 15.4)."""
    rng = np.random.default_rng(seed)
    zs = [HOUSE_Z + rng.uniform(-0.2, 0.3) for _ in range(8)]
    r2 = np.random.default_rng(seed + 50)
    for k, x in enumerate(np.arange(-15.4, 15.5, 4.4)):
        n = counts[k]
        for j in range(n):
            px, py = x + r2.uniform(-1.3, 1.3), 3.3 + r2.uniform(0, 0.5 + 0.05 * n)
            pop = 1.0 if pops is None else pops(k, j)
            star(sc, (px, py, zs[k] - 0.4), s * r2.uniform(0.75, 1.2), t, j + 7 * k, pop, halo=0.3)


def flashlight(sc, h, tgt, on=0.0, a=0.3, r1=0.6):
    d = np.array(tgt, float) - np.array(h, float); d /= np.linalg.norm(d) + 1e-9
    p0 = np.array(h, float) + d * 0.12
    V(sc, tuple(np.array(h) + d * 0.04), (0.08, 0.08, 0.08), '#ff5a8a', 'metal')
    if on > 0:
        V(sc, tuple(p0), (0.07, 0.07, 0.07), '#fff6d0', glow=True)
        beam(sc, p0, tgt, 0.04, r1, a * on)
        glow(sc, tuple(p0), 0.35, (1.0, 0.95, 0.8), 0.5 * on)
    else:
        V(sc, tuple(p0), (0.07, 0.07, 0.07), '#3a3a40', 'metal')


def blink(t, rate=2.4):
    return 1.0 if (t * rate) % 1.0 < 0.55 else 0.0


def telescope(sc, p, yaw=0.0, pitch=0.8, s=1.0):
    """white telescope on a black tripod (points along -z, tilted up by pitch, then turned by yaw)."""
    sc.push(p, rotm(yaw, 0, 0), s)
    for j in range(3):
        a = j * 2 * math.pi / 3 + 0.5
        sc.cap((0, 1.05, 0), (0.42 * math.cos(a), 0.0, 0.42 * math.sin(a)), 0.03, '#2a2a30', mat=SMOOTH)
    sc.box((0, 1.08, 0), (0.07, 0.05, 0.07), '#2a2a30', SMOOTH, round_=0.02)
    sc.push((0, 1.18, 0), rotm(0, pitch, 0), 1.0)
    R = rotm(0, math.pi / 2, 0)
    sc.cyl((0, 0, -0.18), 0.095, 0.55, '#f4f1ea', SMOOTH, round_=0.03, R=R)
    sc.cyl((0, 0, -0.76), 0.115, 0.06, '#d4af37', PLASTIC, round_=0.02, R=R)
    sc.cyl((0, 0, -0.8), 0.085, 0.02, '#1c2a4a', SMOOTH, round_=0.01, R=R)
    sc.cyl((0, 0, 0.42), 0.045, 0.1, '#2a2a30', SMOOTH, round_=0.01, R=R)
    sc.cyl((0, 0.13, -0.05), 0.03, 0.18, '#2a2a30', SMOOTH, round_=0.01, R=R)          # finder scope
    sc.pop(); sc.pop()


def rocker(sc, p, yaw=0.0, rock=0.0):
    sc.push(p, rotm(yaw, rock, 0), 1.0)
    for sx in (-0.45, 0.45):
        V(sc, (sx, 0.08, 0.0), (0.08, 0.08, 1.2), '#7a4a2a', 'plank', R=rotm(0, 0, 0))
        V(sc, (sx, 0.5, -0.3), (0.08, 0.8, 0.08), '#8a5a33', 'plank')
        V(sc, (sx, 0.9, 0.3), (0.08, 1.6, 0.08), '#8a5a33', 'plank')
        V(sc, (sx, 1.0, -0.05), (0.08, 0.06, 0.7), '#8a5a33', 'plank')
    V(sc, (0, 0.9, 0.0), (0.98, 0.1, 0.75), '#8a5a33', 'plank')
    V(sc, (0, 1.6, 0.35), (0.98, 1.2, 0.08), '#8a5a33', 'ribs')
    V(sc, (0, 1.0, 0.0), (0.85, 0.08, 0.65), '#c0392b', 'stripe', '#e8d8b0')                # cushion
    sc.pop()


def flyer(sc, h, s=1.0, n=1):
    for k in range(n):
        V(sc, (h[0], h[1] + 0.06 + 0.012 * k, h[2] - 0.1 - 0.004 * k), (0.32 * s, 0.42 * s, 0.02), '#fbfaf4',
          R=rotm(0, 0, 0.05 * k))


def pancakes(sc, x, z, y=0.9, n=5):
    sc.cyl((x, y + 0.01, z), 0.3, 0.012, '#f4f2ec', SMOOTH, round_=0.005)
    for k in range(n):
        sc.cyl((x, y + 0.05 + 0.055 * k, z), 0.22, 0.026, '#d8a05a', SMOOTH, round_=0.02)
    V(sc, (x, y + 0.08 + 0.055 * n, z), (0.12, 0.05, 0.12), '#fff1a8')


def table(sc, x, z, w=1.6, cloth='#f4f2ec'):
    V(sc, (x, 0.42, z), (w, 0.84, 0.8), '#8a5a33', 'plank')
    V(sc, (x, 0.86, z), (w + 0.1, 0.06, 0.9), cloth, 'stripe', '#ff8fa8')


def note(sc, c, lines, col='#ffe066', w=0.7, h=0.55, tcol=(0.25, 0.18, 0.05), th=0.1, tilt=0.06):
    V(sc, c, (w, h, 0.02), col, R=rotm(0, 0, tilt))
    for k, ln in enumerate(lines):
        label(sc, (c[0], c[1] + (len(lines) - 1) * th * 0.65 - k * th * 1.3, c[2] - 0.02), ln, th, tcol)


# ---------------------------------------------------------------- sets
def facade(sc, t, pos, yaw=0.0, wall=WALT_WALL, roof=WALT_ROOF, inside='#232a40', door='#2f5a7a', wx=-1.2,
           curtain=0.0, curt='#8a3a4a', sash=0.0, lamp=0.0, porch=0.8, stars=0, seed=0, pop0=None, sx=(-4.5, 4.5),
           star_s=0.32, bed=False, inner=None, door_open=0.0, hall='#3a3040', fence=True, blaze=0.0):
    """a house front sized for the cast (front wall in the local z = 0 plane, facing local -z): a window you can see
    into (curtain / sliding sash), a door, porch light, bushes, picket fence and goodnight stars over the roof.
    inner(sc) draws whoever is inside, in local coordinates; its return value is returned."""
    sc.push(pos, rotm(yaw, 0, 0), 1.0)
    X0, X1, Y0, Y1 = wx - 0.75, wx + 0.75, 1.3, 2.6
    D0, D1, DH = 1.75, 2.85, 2.6
    for x0, x1, y0, y1 in [(sx[0], X0, 0, 3.6), (X0, X1, 0, Y0), (X0, X1, Y1, 3.6), (X1, D0, 0, 3.6), (D0, D1, DH, 3.6),
                           (D1, sx[1], 0, 3.6)]:
        if x1 - x0 > 0.01:
            V(sc, ((x0 + x1) / 2, (y0 + y1) / 2, 0), (x1 - x0, y1 - y0, 0.14), wall, 'plank')
    cx, w = (sx[0] + sx[1]) / 2, sx[1] - sx[0] + 0.5
    for sg in (-1, 1):
        V(sc, (cx, 3.95, 0.6 + sg * 0.5), (w, 0.14, 1.4), roof, 'tiles', R=rotm(0, sg * 0.5, 0))
    V(sc, (cx, 3.75, 0.75), (w - 0.5, 0.4, 1.3), wall, 'plank')
    # room behind the window
    V(sc, (wx, 1.8, 1.7), (2.0, 3.6, 0.1), inside)
    V(sc, (wx, 0.02, 0.9), (1.8, 0.04, 1.6), '#5a4a3a')
    for x in (X0 - 0.1, X1 + 0.1):
        V(sc, (x, 1.8, 0.9), (0.08, 3.6, 1.6), inside)
    if blaze > 0:                                                                        # gold starlight pouring in
        V(sc, (wx, 1.95, 1.62), (1.6, 1.4, 0.02), '#fff3b0', glow=True)
    if lamp > 0:
        V(sc, (wx + 0.6, 2.9, 1.4), (0.22, 0.14, 0.22), '#fff1c0', glow=True)
        glow(sc, (wx + 0.6, 2.8, 1.2), 0.9, (1.0, 0.82, 0.5), 0.25 * lamp)
    if bed:
        V(sc, (wx, 0.3, 1.0), (1.7, 0.6, 1.2), '#7a5232', 'plank')
        V(sc, (wx, 0.62, 1.0), (1.6, 0.08, 1.1), '#5a8ad6', 'stripe', '#3a6ab6')
    out = inner(sc) if inner else None
    # window trim, sill, shutters, sash, curtains
    for x in (X0, X1):
        V(sc, (x, (Y0 + Y1) / 2, -0.09), (0.1, Y1 - Y0 + 0.1, 0.1), '#f4f2ec')
    for y in (Y0, Y1):
        V(sc, (wx, y, -0.09), (X1 - X0 + 0.1, 0.1, 0.1), '#f4f2ec')
    V(sc, (wx, Y0 - 0.05, -0.2), (1.7, 0.08, 0.3), '#f4f2ec')
    if sash < 1.0:
        sy = Y0 + 0.05 + sash * 0.62
        for x in (X0 + 0.05, X1 - 0.05):
            V(sc, (x, sy + 0.32, 0.03), (0.05, 0.64, 0.05), '#f4f2ec')
        for y in (sy, sy + 0.64):
            V(sc, (wx, y, 0.03), (1.5, 0.05, 0.05), '#f4f2ec')
    for sg in (-1, 1):
        V(sc, (wx + sg * 1.05, (Y0 + Y1) / 2, -0.09), (0.3, 1.3, 0.04), roof, 'ribs')       # shutters
    wc = 0.75 * max(0.14, min(1.0, curtain))
    for sg in (-1, 1):
        V(sc, (wx + sg * (0.75 - wc / 2), 1.95, 0.14), (wc, 1.4, 0.04), curt, 'ribs')
    # door (swings inward when open)
    V(sc, ((D0 + D1) / 2, 1.3, 1.0), (D1 - D0, 2.6, 0.1), hall)
    V(sc, ((D0 + D1) / 2, 0.02, 0.5), (D1 - D0, 0.04, 1.0), '#5a4a3a')
    for x in (D0 - 0.05, D1 + 0.05):
        V(sc, (x, DH / 2, -0.09), (0.1, DH, 0.1), '#f4f2ec')
    V(sc, ((D0 + D1) / 2, DH, -0.09), (D1 - D0 + 0.2, 0.1, 0.1), '#f4f2ec')
    sc.push((D0, 0, 0.0), rotm(-1.35 * door_open, 0, 0), 1.0)
    V(sc, ((D1 - D0) / 2, DH / 2, 0.0), (D1 - D0 - 0.04, DH - 0.04, 0.06), door, 'plank')
    V(sc, (D1 - D0 - 0.14, 1.25, -0.05), (0.07, 0.07, 0.04), '#f4c430', 'metal')
    sc.pop()
    V(sc, ((D0 + D1) / 2, 0.08, -0.5), (1.4, 0.16, 0.9), '#d8d2c6', 'plank')             # step
    if porch > 0:
        V(sc, (D1 + 0.45, 2.3, -0.12), (0.16, 0.22, 0.16), '#fff1c0', glow=True)
        glow(sc, (D1 + 0.45, 2.3, -0.3), 0.6, (1.0, 0.85, 0.5), 0.3 * porch * flick(t, int(seed)))
    for bx in (sx[0] + 0.9, X0 - 0.55):
        V(sc, (bx, 0.4, -0.45), (0.9 if bx < X0 - 0.6 else 0.5, 0.8, 0.6), '#3f8f3a', 'fur')
    V(sc, (sx[1] - 0.7, 0.4, -0.45), (0.9, 0.8, 0.6), '#3f8f3a', 'fur')
    if fence:
        for x0, x1 in ((sx[0], D0 - 0.3), (D1 + 0.3, sx[1])):
            V(sc, ((x0 + x1) / 2, 0.32, -2.4), (x1 - x0, 0.5, 0.05), '#f4f2ec', 'ribs')
            V(sc, ((x0 + x1) / 2, 0.42, -2.42), (x1 - x0, 0.07, 0.03), '#f4f2ec')
        V(sc, ((D0 + D1) / 2, 0.015, -1.2), (1.0, 0.02, 2.4), '#d8d2c6', 'tiles')
    rng = np.random.default_rng(seed)
    for j in range(stars):
        x, y = rng.uniform(sx[0] + 0.7, sx[1] - 0.7), 4.9 + rng.uniform(0, 1.7)
        sj = star_s * rng.uniform(0.8, 1.2)
        pop = 1.0 if pop0 is None else (t - pop0 - j * 0.05) / 0.25
        star(sc, (x, y, 0.35), sj, t, j, pop)
    sc.pop()
    return out


def lamp_glows(sc, t, xs, z):
    for x in xs:
        street_lamp(sc, x, z)
        glow(sc, (x, 2.8, z), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, int(x)))


IVYX = 0.0      # Ivy's house x (across the street, facing +z); its window is at world x = IVYX + 1.2
NB_COLS = [('#9fc5e8', '#3e5a6e'), ('#f4b6a6', '#6b4a3a'), ('#d9c2ea', '#5a4a6a'), ('#f2c49b', '#2f5a4a')]


def two_houses(sc, t, walt=None, ivy=None, nb_stars=(9, 7, 6, 10), nb_pop=None, cars=True):
    """Walt's house (z = +4.5, facing the street) and Ivy's house right across it (z = -4.5), with starry neighbors."""
    island(sc, '#2f7a2a')
    V(sc, (0, 0.01, 0), (34, 0.02, 3.6), '#4e515a', 'clean')
    for z in (-2.3, 2.3):
        V(sc, (0, 0.06, z), (34, 0.12, 1.0), '#cdc7bc', 'clean')
    for x in np.arange(-15, 16, 2.0):
        V(sc, (x, 0.025, 0), (0.9, 0.004, 0.1), '#f4f4f0', 'clean')
    lamp_glows(sc, t, (-5.5, 5.5), 2.95)
    lamp_glows(sc, t, (-6.5, 6.5), -2.95)
    w = dict(walt or {})
    w.setdefault('wall', WALT_WALL); w.setdefault('roof', WALT_ROOF); w.setdefault('seed', 3)
    out_w = facade(sc, t, (0, 0, 4.5), 0.0, **w)
    v = dict(ivy or {})
    v.setdefault('wall', IVY_WALL); v.setdefault('roof', IVY_ROOF); v.setdefault('door', '#c0392b')
    v.setdefault('curt', '#6a8ad6'); v.setdefault('seed', 5)
    out_i = facade(sc, t, (IVYX, 0, -4.5), math.pi, **v)
    for k, (x, z, yw) in enumerate(((-9.8, 4.5, 0.0), (9.8, 4.5, 0.0), (9.8, -4.5, math.pi), (-9.8, -4.5, math.pi))):
        wl, rf = NB_COLS[k]
        facade(sc, t, (x, 0, z), yw, wall=wl, roof=rf, lamp=1.0, stars=nb_stars[k], seed=20 + k, star_s=0.3,
               pop0=None if nb_pop is None else nb_pop[k], inside='#5a4a40', curtain=0.3, curt='#c94d4d')
    return out_w, out_i


def walt_in_yard(sc, t, pos=(-0.7, 0, 3.0), yaw=None, scope=(0.6, 0, 3.0), scope_yaw=math.pi, pitch=0.75, cat=True, **kw):
    kk = dict(WALT); kk.update(kw)
    a = noob(sc, pos, WS, 0.0 if yaw is None else yaw, **kk)
    telescope(sc, scope, scope_yaw, pitch, 1.0)
    if cat:
        vc.cat(sc, (pos[0] - 0.9, 0.0, pos[2] - 0.4), 0.55, 0.4, fur='#9a9a9a', t=t, look=(0.3, 0.3))
    return a


def walt_room(sc, t, sash=0.0, curtain=0.3, sky_stars=True, gold=False):
    room(sc, '#41584a', '#7a5a3a')
    V(sc, (0, 3.6, 2.9), (6.8, 0.2, 0.15), '#2f3f34')
    wx0, wy = 0.9, 2.0
    V(sc, (wx0, wy, 2.97), (1.7, 1.5, 0.04), '#fff3b0' if gold else '#1a2348', glow=gold)          # outside
    if sky_stars and not gold:
        rng = np.random.default_rng(4)
        for k in range(7):
            V(sc, (wx0 - 0.7 + rng.uniform(0, 1.4), wy - 0.4 + rng.uniform(0, 1.0), 2.94), (0.05, 0.05, 0.01),
              '#ffe58a', glow=True)
    for x in (wx0 - 0.85, wx0 + 0.85):
        V(sc, (x, wy, 2.9), (0.1, 1.6, 0.1), '#f4f2ec')
    for y in (wy - 0.75, wy + 0.75):
        V(sc, (wx0, y, 2.9), (1.8, 0.1, 0.1), '#f4f2ec')
    sy = wy - 0.7 + sash * 0.7
    for y in (sy, sy + 0.7):
        V(sc, (wx0, y, 2.86), (1.6, 0.06, 0.05), '#f4f2ec')
    V(sc, (wx0, sy + 0.35, 2.86), (0.05, 0.7, 0.05), '#f4f2ec')
    wc = 0.85 * max(0.15, curtain)
    for sg in (-1, 1):
        V(sc, (wx0 + sg * (0.95 + 0.1 - wc / 2 + 0.0), wy + 0.05, 2.78), (wc, 1.8, 0.05), '#8a3a4a', 'ribs')
    V(sc, (wx0, wy + 1.0, 2.78), (2.4, 0.08, 0.08), '#5a3a22', 'metal')
    # the 1966 clipping, framed
    V(sc, (-1.5, 2.25, 2.93), (1.0, 1.2, 0.06), '#5a3a22', 'plank')
    V(sc, (-1.5, 2.25, 2.89), (0.85, 1.05, 0.02), '#efe6cf')
    label(sc, (-1.5, 2.6, 2.86), 'COMET!', 0.17, (0.12, 0.1, 0.08))
    label(sc, (-1.5, 2.38, 2.86), '1966', 0.12, (0.4, 0.2, 0.1))
    sc.ell((-1.5, 2.05, 2.87), (0.1, 0.1, 0.01), '#3a3a40', SMOOTH)
    V(sc, (-1.38, 1.95, 2.87), (0.3, 0.03, 0.01), '#3a3a40', R=rotm(0, 0, 0.5))
    # armchair + cat, little lamp, bookshelf
    V(sc, (-2.4, 0.4, 1.6), (1.1, 0.8, 1.0), '#7a3b2e', 'fur')
    V(sc, (-2.4, 1.05, 2.0), (1.1, 1.0, 0.25), '#7a3b2e', 'fur')
    vc.cat(sc, (-2.4, 0.82, 1.45), 0.55, 0.3, fur='#9a9a9a', t=t, lid=0.5 + 0.4 * math.sin(t), look=(0.4, 0.1))
    V(sc, (2.7, 1.2, 2.5), (0.9, 2.4, 0.6), '#5a3a22', 'plank')
    for k in range(4):
        for j in range(5):
            V(sc, (2.42 + j * 0.14, 0.4 + 0.55 * k, 2.3), (0.1, 0.36, 0.3), ['#c0392b', '#2f5a7a', '#d4af37', '#2e7d32'][(j + k) % 4])
    V(sc, (-1.2, 0.55, 2.3), (0.4, 1.1, 0.4), '#5a3a22', 'plank')
    V(sc, (-1.2, 1.25, 2.3), (0.3, 0.3, 0.3), '#fff1c0', glow=True)
    glow(sc, (-1.2, 1.3, 2.1), 0.7, (1.0, 0.82, 0.5), 0.3)


def ivy_room(sc, t, window_gold=False, mood_dog=0.6):
    """Ivy's room: bed under the window (left wall), mom's note, a photo of mom in scrubs, nightlight, sleepy dog."""
    room(sc, '#e8a8c0', '#8a6a4a')
    wz = 1.4
    V(sc, (-3.32, 2.1, wz), (0.04, 1.3, 1.5), '#fff3b0' if window_gold else '#1a2348', glow=window_gold)
    for zz in (wz - 0.8, wz + 0.8):
        V(sc, (-3.28, 2.1, zz), (0.1, 1.4, 0.1), '#f4f2ec')
    for y in (1.4, 2.8):
        V(sc, (-3.28, y, wz), (0.1, 0.1, 1.7), '#f4f2ec')
    if not window_gold:
        rng = np.random.default_rng(8)
        for k in range(5):
            V(sc, (-3.29, 1.7 + rng.uniform(0, 0.9), wz - 0.6 + rng.uniform(0, 1.2)), (0.01, 0.05, 0.05), '#ffe58a', glow=True)
    V(sc, (-2.3, 0.3, wz), (1.6, 0.6, 2.2), '#7a5232', 'plank')                                  # bed
    V(sc, (-2.3, 0.65, wz), (1.5, 0.12, 2.1), '#ffd6e0', 'stripe', '#ffffff')
    V(sc, (-2.4, 0.78, wz + 0.85), (0.9, 0.16, 0.4), '#ffffff')
    note(sc, (-0.5, 2.3, 2.92), ['NIGHT SHIFT.', 'LOVE, MOM'], w=0.95, h=0.62, th=0.12)
    V(sc, (0.8, 2.35, 2.93), (0.7, 0.85, 0.05), '#d4af37', 'metal')                              # photo of mom
    V(sc, (0.8, 2.35, 2.9), (0.58, 0.72, 0.02), '#9fd3f5')
    V(sc, (0.8, 2.2, 2.88), (0.26, 0.3, 0.01), '#2fb5a0')
    sc.ell((0.8, 2.48, 2.88), (0.09, 0.1, 0.01), '#8a5a3a', SMOOTH)
    V(sc, (1.7, 0.4, 2.4), (0.6, 0.8, 0.5), '#ffffff', 'plank')                                  # nightstand
    V(sc, (1.7, 0.86, 2.3), (0.12, 0.08, 0.1), '#f4f1ea')
    sc.ell((1.7, 0.98, 2.28), (0.09, 0.09, 0.05), '#ffe9a0', yarn3d.EMIT)
    glow(sc, (1.7, 0.98, 2.2), 0.5, (1.0, 0.86, 0.5), 0.4)
    vc.dog(sc, (-2.0, 0.72, wz + 0.6), 0.5, 0.5, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, lid=mood_dog)
    for k in range(3):
        V(sc, (2.2 - k * 0.35, 3.0, 2.92), (0.25, 0.3, 0.02), ['#ffd23f', '#7dd3fc', '#ff8fd1'][k], R=rotm(0, 0, 0.1 * (k - 1)))


def bed_room(sc, t, wall='#4a3f6a', blaze=1.0, note_txt=None):
    room(sc, wall, '#7a5a4a')
    V(sc, (0.2, 0.3, 1.7), (2.0, 0.6, 2.2), '#7a5232', 'plank')
    V(sc, (0.2, 0.65, 1.7), (1.9, 0.14, 2.1), '#f4f1ea')
    V(sc, (0.2, 1.3, 2.75), (2.1, 1.4, 0.12), '#7a5232', 'plank')
    V(sc, (0.2, 0.8, 2.45), (1.2, 0.2, 0.4), '#ffffff')
    V(sc, (1.75, 2.45, 2.88), (1.2, 1.15, 0.06), '#f4f2ec')                                       # window, blazing
    V(sc, (1.75, 2.45, 2.84), (1.05, 1.0, 0.02), '#fff3b0', glow=True)
    V(sc, (1.75, 2.45, 2.82), (0.05, 1.0, 0.01), '#f4f2ec')
    glow(sc, (1.75, 2.45, 2.6), 1.6, (1.0, 0.9, 0.55), 0.55 * blaze)
    beam(sc, (1.75, 2.45, 2.7), (0.4, 0.9, 1.2), 0.5, 1.1, 0.22 * blaze)
    if note_txt:
        note(sc, (1.45, 2.75, 2.8), note_txt, col='#fbfaf4', w=0.5, h=0.34, th=0.08, tilt=-0.08)
    V(sc, (-1.5, 0.45, 2.2), (0.6, 0.9, 0.6), '#8a5a33', 'plank')
    V(sc, (-1.5, 1.0, 2.2), (0.24, 0.2, 0.16), '#e8322b')


def sleeper(sc, kw, t, mood='smile', shades=True, s=0.9, blanket_col='#5a8ad6'):
    a = noob(sc, (0.2, 0.72 - 0.92 * s, 2.05), s, 0.0, sit=True, mood=mood, lid=1.0, look=(0, -0.1), arm=0.1, arm2=0.1,
             glasses='shades' if shades else False, **kw)
    V(sc, (0.2, 0.98 + 0.02 * math.sin(t * 2.2), 1.3), (1.9, 0.34, 1.6), blanket_col, 'stripe', vc.shade(blanket_col, 0.8))
    return a


def breakfast(sc, t):
    suburb(sc, t, 11, plaza=True)
    town_life(sc, t, 11, cars=False, kids=True, benches=True, sky=True)
    crowd(sc, t, 12, n=12, xr=(-8, 8), pets=0.6, near=3.0, far=6.5)
    signboard(sc, (0, 3.75, 2.4), 2.0, 0.3, '#c0392b', 'PANCAKE BREAKFAST', (1, 0.95, 0.8), 0.32)
    for x in (-1.95, 1.95):
        V(sc, (x, 1.9, 2.4), (0.1, 3.8, 0.1), '#8a5a33', 'plank')
    V(sc, (0, 0.6, 0.9), (1.1, 1.2, 0.6), '#6b4226', 'plank')                                    # podium
    V(sc, (0, 0.62, 0.58), (0.6, 0.4, 0.02), '#d4af37', 'metal')
    V(sc, (0.0, 1.35, 0.78), (0.04, 0.35, 0.04), '#2a2a30', 'metal')
    sc.ell((0.0, 1.55, 0.72), (0.06, 0.08, 0.06), '#2a2a30', SMOOTH)
    for x in (-2.7, 2.7):
        table(sc, x, 0.2)
        for k, dx in enumerate((-0.5, 0.5)):
            pancakes(sc, x + dx, 0.2, 0.9, 4 + k)
        V(sc, (x, 1.02, 0.35), (0.12, 0.25, 0.12), '#c47a3a')                                      # syrup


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


# ---------------------------------------------------------------- shot plan
KIND, DIST, DARKEN = {}, {}, {}
for _k in [(0, 0), (0, 1), (1, 0), (5, 1), (6, 0), (6, 1), (14, 0)]:
    KIND[_k] = 'eve'
for _k in [(3, 0), (3, 1), (4, 0), (4, 1), (4, 2), (8, 1), (9, 1), (9, 2), (10, 1)]:
    KIND[_k] = 'night'
for _k in [(7, 0), (7, 1), (8, 0)]:
    KIND[_k] = 'eve' if _k == (7, 0) else 'dark'
for _k in [(1, 1), (5, 0), (9, 0), (10, 0), (14, 1)]:
    KIND[_k] = 'cozy'
for _k in [(11, 0), (11, 1)]:
    KIND[_k] = 'gold'
for _k in [(12, 0), (12, 1), (13, 0)]:
    KIND[_k] = 'warm'
DIST.update({(1, 1): 1.7, (2, 0): 1.4, (3, 1): 1.3, (4, 0): 1.5, (4, 1): 1.3, (5, 0): 1.4, (6, 0): 1.4,
             (6, 1): 1.5, (7, 1): 1.3, (9, 0): 1.0, (9, 2): 1.4, (10, 0): 1.6, (13, 0): 1.6, (14, 0): 1.2, (14, 1): 1.7})
DARKEN[(7, 0)] = lambda u: 0.55 * ease((u - 0.3) / 0.6)            # the town switches off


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


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; sc.glows = []; sc.beams = []; sc.comets = []; u = t / max(dur, 0.1)
        key = (i, part)
        wl = lambda w: WT[i][w][1] - off                                       # word start in shot time
        # ------------------------------------------------ 0: the rule
        if key == (0, 0):                   # island at dusk, stars over every roof -> two friends say goodnight
            suburb(sc, t, 7); town_life(sc, t, 7, cars=True, kids=False, benches=True, sky=False)
            roof_stars(sc, t, 7, (3, 5, 2, 6, 0, 4, 7, 3))
            crowd(sc, t, 8, n=16, xr=(-8, 8), pets=0.6, near=1.0, far=6.5)
            rng = np.random.default_rng(31)
            g1 = rperson(rng); g2 = rperson(rng)
            noob(sc, (-0.75, 0.12, -1.9), 0.9, 0.55, mood='smile', look=(0.6, 0.1), pose='wave', talk=0.0, **g1)
            noob(sc, (0.95, 0.12, -1.9), 0.9, -0.5, mood='smile', look=(-0.6, 0.1), arm=0.1, arm2=1.9 + 0.3 * math.sin(t * 9), **g2)
            vc.dog(sc, (1.9, 0.12, -2.1), 0.6, -0.4, fur='#f2f2f2', t=t)
            return (sc,) + zoom_in(t, dur, (0.1, 2.1, -6.9), (0.1, 1.4, -1.9))
        if key == (0, 1):                   # the friend walks home; a star pops over her roof
            suburb(sc, t + off, 7); town_life(sc, t + off, 7, cars=False, kids=False, benches=True, sky=False)
            roof_stars(sc, t, 7, (3, 5, 2, 6, 0, 4, 7, 3), pops=lambda k, j: (t - 0.35) / 0.3 if (k, j) == (3, 5) else 1.0)
            rng = np.random.default_rng(31); rperson(rng); g2 = rperson(rng)
            a = noob(sc, (-2.2, 0.12, BACK_Z), 0.85, math.pi * 0.0, mood='shock' if t < 0.6 else 'smile', look=(0.2, 0.7),
                     arm=0.1, arm2=0.2 if t < 0.6 else 1.6, **g2)
            crowd(sc, t + off, 9, n=8, xr=(-9, 9), pets=0.5, near=3.0, far=6.5, avoid=(-2.2, 1.5, 9))
            sparkle(sc, (-2.2, 4.1, 8.1), t, 6, 0.5, 1.2) if t > 0.35 else None
            return (sc,) + cam((-1.6, 1.9, -1.6), (-2.1, 2.6, 6.0), t, dur, 0.15, 0.005, 50)
        # ------------------------------------------------ 1: ripples
        if key == (1, 0):                   # the popular kid's house: forty stars, everyone saying goodnight
            suburb(sc, t, 3); town_life(sc, t, 3, cars=False, kids=False, benches=True, sky=False)
            roof_stars(sc, t, 3, (2, 3, 1, 4, 40, 2, 3, 1), s=0.22)
            glow(sc, (2.2, 4.5, 8.0), 3.5, (1.0, 0.9, 0.55), 0.45)
            noob(sc, (1.5, 0.12, BACK_Z), 0.9, 0.0, mood='smug', look=(0, 0.1), pose='wave', **POP)
            rng = np.random.default_rng(41)
            for k, x in enumerate((-1.4, -0.1, 4.1, 5.4)):
                p = rperson(rng)
                noob(sc, (x, 0.12, BACK_Z - 0.3 * (k % 2)), 0.8, 0.5 if x < 2 else -0.5, mood='smile', look=(0.5 if x < 2 else -0.5, 0.1),
                     pose='wave', **p)
            crowd(sc, t, 42, n=8, xr=(-8, 8), pets=0.6, near=-2.5, far=1.0)
            return (sc,) + cam((1.2, 2.3, -3.6), (1.6, 2.6, 5.5), t, dur, 0.18, 0.006, 50)
        if key == (1, 1):                   # the neighbor sleeps in sunglasses
            bed_room(sc, t, '#4a3f6a')
            sleeper(sc, SUNNY, t)
            vc.cat(sc, (-0.75, 0.72, 1.4), 0.5, 0.4, fur='#ff9a3c', t=t, lid=1.0)
            return (sc,) + cam((0.5, 2.6, -0.4), (0.3, 1.9, 1.9), t, dur, 0.2, 0.004, 48)
        # ------------------------------------------------ 2: the mayor
        if key == (2, 0):
            breakfast(sc, t)
            noob(sc, (0.0, 0.12, 1.45), 0.95, 0.0, mood='smile', talk=speak(t), arm=0.1, arm2=2.0 + 0.25 * math.sin(t * 6),
                 look=(0, 0.05), **MAYOR)
            label(sc, (0.0, 3.25, 1.45), 'goodnight, everybody.', 0.17, kind='bubble')
            rng = np.random.default_rng(52)
            for k, x in enumerate((-3.4, -2.0, 2.0, 3.4)):
                p = rperson(rng)
                a = noob(sc, (x, 0.12, 0.95), 0.85, 0.35 if x < 0 else -0.35, mood=['flat', 'shock', 'flat', 'smug'][k],
                         look=(-0.4 * math.copysign(1, x), 0.0), arm=0.1, arm2=0.9, hold=0.3, **p)
            vc.dog(sc, (-1.2, 0.12, -0.4), 0.6, 0.4, fur='#c98a4b', t=t, look=(0.4, 0.4))
            return (sc,) + cam((0.4, 2.3, -4.4), (0.0, 1.9, 1.2), t, dur, 0.2, 0.006, 50)
        # ------------------------------------------------ 3: Walt
        if key == (3, 0):                   # Walt's dark roof between starry neighbors
            suburb(sc, t, 7); town_life(sc, t, 7, cars=False, kids=False, benches=True, sky=False)
            roof_stars(sc, t, 7, (3, 5, 2, 9, 0, 8, 7, 3), s=0.22)
            house_lights(sc, 7, 0.8)
            crowd(sc, t, 33, n=8, xr=(-8, 8), pets=0.5, near=3.0, far=6.5, avoid=(2.2, 1.6, 9))
            walt_in_yard(sc, t, pos=(0.95, 0.12, BACK_Z), scope=(-0.2, 0.12, BACK_Z - 0.1), cat=False, mood='angry',
                         look=(0.3, 0.1), arm=0.1, arm2=0.1, yaw=0.25)
            vc.cat(sc, (1.4, 0.12, BACK_Z - 0.3), 0.5, -0.4, fur='#9a9a9a', t=t)
            return (sc,) + cam((1.0, 2.6, -3.6), (1.7, 3.3, 6.0), t, dur, 0.12, 0.004, 58)
        if key == (3, 1):                   # certified unc
            two_houses(sc, t)
            walt_in_yard(sc, t, mood='smug', look=(0.15, 0.0), pose='shrug')
            return (sc,) + cam((-0.3, 2.35, -0.4), (-0.6, 2.15, 3.0), t, dur, 0.2, 0.004, 46)
        # ------------------------------------------------ 4: Ivy's flashlight, the curtain
        if key == (4, 0):                   # Ivy at her window across the street
            def ivy_in(sc_):
                return noob(sc_, (-1.2, 0.62, 0.75), IS, 0.0, mood='smile', look=(0, 0.1), arm=0.1, arm2=0.3, hold=0.75, **IVY)
            _, a = two_houses(sc, t, ivy=dict(bed=True, sash=1.0, inner=ivy_in, lamp=0.5, curtain=0.2))
            flashlight(sc, a['hand1'], (-1.2, 2.2, 4.5), blink(t))
            return (sc,) + cam((IVYX + 1.0, 2.1, -1.3), (IVYX + 1.2, 1.95, -4.5), t, dur, 0.15, 0.003, 46)
        if key in ((4, 1), (4, 2)):         # the light dances on Walt's window ... he shuts the curtain
            cur = 0.2 if key == (4, 1) else ease(t / 0.45)

            def walt_in(sc_):
                return noob(sc_, (-1.2, 0.0, 0.8), WS, 0.0, mood='angry', look=(0, 0.0), lid=0.3, arm=0.1,
                            arm2=0.1 if key == (4, 1) else 1.2, **WALT)
            two_houses(sc, t, walt=dict(inner=walt_in, curtain=cur))
            if key == (4, 1) and blink(t + off) > 0:
                glow(sc, (-1.0 + 0.15 * math.sin(t * 5), 2.2 + 0.1 * math.sin(t * 7), 4.3), 0.5, (1.0, 0.96, 0.82), 0.55)
            if key == (4, 1):
                return (sc,) + cam((-1.0, 2.1, 1.3), (-1.2, 2.05, 4.5), t, dur, 0.12, 0.003, 46)
            return (sc,) + cam((-1.1, 2.1, 2.0), (-1.2, 2.05, 4.5), t, dur, 0.1, 0.003, 46)
        # ------------------------------------------------ 5: the comet
        if key == (5, 0):                   # the 1966 clipping, Walt polishing his telescope
            walt_room(sc, t)
            telescope(sc, (0.6, 0.0, 2.1), math.pi, 0.5, 1.0)
            a = noob(sc, (-0.4, 0.0, 1.7), WS, 0.5, mood='smile', look=(0.5, 0.0), arm=0.1, arm2=0.2, hold=0.65 + 0.06 * math.sin(t * 8), **WALT)
            V(sc, (a['hand1'][0], a['hand1'][1], a['hand1'][2] - 0.05), (0.16, 0.12, 0.05), '#ffd23f')     # polishing cloth
            return (sc,) + cam((0.1, 2.0, -1.8), (-0.5, 1.95, 1.9), t, dur, 0.18, 0.004, 50)
        if key == (5, 1):                   # can't see a thing through all that love
            suburb(sc, t + off, 7); town_life(sc, t + off, 7, cars=False, kids=False, benches=True, sky=False)
            roof_stars(sc, t, 7, (9, 12, 8, 14, 0, 11, 13, 9), s=0.22)
            crowd(sc, t + off, 18, n=10, xr=(-8, 8), pets=0.5, near=3.0, far=6.5, avoid=(-0.4, 1.5, 9))
            walt_in_yard(sc, t, pos=(-0.8, 0.12, -1.9), yaw=math.pi - 0.6, scope=(0.4, 0.12, -1.8), scope_yaw=math.pi - 0.2,
                         pitch=0.9, cat=False, mood='angry', look=(0, 0.6), arm=0.1, arm2=0.1, hold=0.5)
            return (sc,) + swoop((0.9, 1.7, -6.6), (0.3, 2.2, -6.9), (-0.5, 2.0, 0.0), (-0.5, 3.2, 6.0), t, dur, 52, 0.004)
        # ------------------------------------------------ 6: door to door
        if key == (6, 0):                   # Walt walks the street with a stack of flyers
            suburb(sc, t + off, 15); town_life(sc, t + off, 15, cars=True, kids=False, benches=True, sky=False)
            roof_stars(sc, t, 15, (6, 8, 5, 9, 7, 6, 8, 5), s=0.2)
            crowd(sc, t + off, 16, n=12, xr=(-8, 8), pets=0.6, near=3.0, far=6.5)
            wx_ = -1.6 + 1.3 * u
            a = noob(sc, (wx_, 0.12, -1.9), WS, 1.2, mood='angry', walk=t * 7, swing=1.0, look=(-0.4, 0), hold=0.0, **WALT)
            flyer(sc, a['hand1'], 1.0, 4)
            V(sc, (1.6, 1.1, -2.55), (0.08, 2.2, 0.08), '#2a2a30', 'metal')                       # notice pole + flyer
            V(sc, (1.6, 1.65, -2.6), (0.55, 0.7, 0.02), '#fbfaf4')
            label(sc, (1.6, 1.85, -2.62), 'NO', 0.12, (0.8, 0.1, 0.1))
            label(sc, (1.6, 1.68, -2.62), 'GOODNIGHTS', 0.07, (0.1, 0.1, 0.1))
            label(sc, (1.6, 1.54, -2.62), 'TONIGHT', 0.07, (0.1, 0.1, 0.1))
            return (sc,) + swoop((wx_ - 2.4, 1.9, -6.2), (wx_ + 0.3, 2.0, -6.0), (wx_, 1.5, -1.9), (wx_ + 0.6, 1.5, -1.9), t, dur, 50, 0.006)
        if key == (6, 1):                   # 'Nobody say goodnight.' at a neighbor's door
            island(sc, '#2f7a2a')
            V(sc, (0, 0.02, 0.0), (20, 0.04, 4.0), '#3f8f3a', 'fur')

            def nb_in(sc_):
                return None
            facade(sc, t, (0, 0, 4.5), 0.0, wall='#d9c2ea', roof='#5a4a6a', door='#2f6a3a', lamp=1.0, curtain=0.3,
                   curt='#c94d4d', stars=7, seed=9, door_open=1.0, inside='#5a4a40', hall='#6a5040')
            n_ = noob(sc, (2.3, 0.0, 4.75), 0.9, 0.0, mood='shock' if t < 0.5 else 'flat', look=(-0.4, 0.0), arm=0.1, arm2=0.6, hold=0.2, **NEIGH)
            vc.dog(sc, (3.3, 0.0, 4.2), 0.5, -0.3, fur='#3b2a20', t=t, look=(-0.5, 0.2))
            a = noob(sc, (1.0, 0.0, 3.4), WS, yaw_to(1.0, 3.4, 2.3, 4.7), mood='angry', talk=speak(t), arm=0.1, arm2=0.2, hold=0.8, **WALT)
            flyer(sc, a['hand1'], 1.0, 2)
            label(sc, (2.3, 3.0, 4.75), 'ok unc.', 0.16, kind='bubble') if t > 0.5 else None
            return (sc,) + cam((0.2, 2.1, -0.2), (1.7, 1.9, 4.2), t, dur, 0.18, 0.004, 48)
        # ------------------------------------------------ 7: blackout
        if key == (7, 0):                   # star by star, the whole town switches off
            suburb(sc, t + off, 7); town_life(sc, t + off, 7, cars=False, kids=False, benches=True, sky=False)
            cut = lambda k, j: 1.0 if t < 0.4 + k * 0.16 else 0.0
            roof_stars(sc, t, 7, (9, 12, 8, 14, 0, 11, 13, 9), s=0.22, pops=cut)
            house_lights(sc, 7, 1.0 - ease((u - 0.3) / 0.6))
            crowd(sc, t + off, 19, n=6, xr=(-8, 8), pets=0.4, near=3.0, far=6.5)
            return (sc,) + cam((0.0, 6.0, -7.6), (0.0, 2.6, 5.0), t, dur, 0.1, 0.003, 52)
        if key == (7, 1):                   # the mayor, in pajamas, at his door: "see ya."
            island(sc, '#2f7a2a')
            V(sc, (0, 0.02, 0.0), (20, 0.04, 4.0), '#3f8f3a', 'fur')
            facade(sc, t, (0, 0, 4.5), 0.0, wall='#f2efe6', roof='#2a2a3a', door='#7a1a2a', porch=1.0, door_open=1.0,
                   inside='#1c1a2a', hall='#2a2430', seed=12)
            noob(sc, (2.3, 0.0, 4.75), 0.95, 0.0, mood='smile', talk=speak(t), look=(-0.5, 0.0), arm=0.1, pose='wave', **MAYOR_PJ)
            rng = np.random.default_rng(71)
            noob(sc, (-0.6, 0.0, 2.2), 0.8, 2.6, mood='flat', walk=t * 7, swing=1.0, **pj(rng))
            label(sc, (2.3, 3.1, 4.75), 'see ya.', 0.17, kind='bubble')
            return (sc,) + cam((0.9, 2.1, 0.3), (2.0, 2.1, 4.5), t, dur, 0.18, 0.004, 48)
        # ------------------------------------------------ 8: there it was / Ivy's window
        if key == (8, 0):                   # the comet, at last
            two_houses(sc, t, nb_stars=(0, 0, 0, 0))
            walt_in_yard(sc, t, pos=(-0.7, 0, 3.0), yaw=math.pi - 0.4, scope_yaw=math.pi - 0.3, pitch=0.9,
                         mood='shock' if u < 0.4 else 'smile', look=(0, 0.7), arm=0.1, arm2=0.1)
            comet(sc, (-9.0, 17.0, 30.0), 1.0)
            return (sc,) + swoop((0.6, 1.8, -0.6), (0.4, 2.0, -1.4), (-0.6, 2.2, 3.0), (-2.5, 6.5, 14.0), t, dur, 54, 0.003)
        if key == (8, 1):                   # over Walt's shoulder: Ivy's little window across the street
            def ivy_in(sc_):
                return noob(sc_, (-1.2, 0.62, 0.75), IS, 0.0, mood='sad', look=(0, 0.1), arm=0.1, arm2=0.3, hold=0.75, **IVY)
            _, a = two_houses(sc, t, nb_stars=(0, 0, 0, 0), ivy=dict(bed=True, sash=1.0, inner=ivy_in, lamp=0.4, curtain=0.2))
            flashlight(sc, a['hand1'], (-1.2, 2.2, 4.5), blink(t + off, 1.6))
            walt_in_yard(sc, t, pos=(-2.6, 0, 2.6), yaw=yaw_to(-2.6, 2.6, IVYX + 1.2, -4.5), scope=(-3.6, 0, 2.8),
                         scope_yaw=math.pi - 0.3, pitch=0.9, cat=False, mood='flat', look=(0, 0.0), arm=0.1, arm2=0.1)
            return (sc,) + cam((-0.9, 2.3, 2.6), (IVYX + 1.2, 1.9, -4.5), t, dur, 0.3, 0.003, 44)
        # ------------------------------------------------ 9: the reveal
        if key == (9, 0):                   # mom's note; Ivy alone at the window with her flashlight
            ivy_room(sc, t)
            a = noob(sc, (-2.25, 0.72, 1.3), IS, -math.pi / 2 + 0.3, mood='sad', look=(0.3, 0.1), arm=0.1, arm2=0.3, hold=0.75, **IVY)
            flashlight(sc, a['hand1'], (-3.4, 2.1, 1.4), blink(t, 1.4) * 0.8)
            return (sc,) + cam((0.9, 2.2, -2.6), (-1.5, 1.6, 1.5), t, dur, 0.2, 0.003, 50)
        if key == (9, 1):                   # the flashlight was her goodnight
            def ivy_in(sc_):
                return noob(sc_, (-1.2, 0.62, 0.75), IS, 0.0, mood='sad', look=(0, 0.15), arm=0.1, arm2=0.3, hold=0.75, **IVY)
            _, a = two_houses(sc, t, nb_stars=(0, 0, 0, 0), ivy=dict(bed=True, sash=1.0, inner=ivy_in, lamp=0.4, curtain=0.2))
            flashlight(sc, a['hand1'], (-1.2, 2.2, 4.5), blink(t + off, 1.4))
            return (sc,) + cam((IVYX + 1.15, 2.0, -2.4), (IVYX + 1.2, 1.95, -4.5), t, dur, 0.3, 0.002, 46)
        if key == (9, 2):                   # to him.  (held beat: Walt's face softens)
            two_houses(sc, t, nb_stars=(0, 0, 0, 0))
            walt_in_yard(sc, t, pos=(-0.6, 0, 3.1), yaw=0.15, scope_yaw=math.pi - 0.3, pitch=0.9, cat=False,
                         mood='sad' if u < 0.55 else 'smile', look=(0.05, 0.0), arm=0.1, arm2=0.1)
            return (sc,) + cam((-0.45, 2.3, 1.0), (-0.6, 2.25, 3.1), t, dur, 0.22, 0.002, 44)
        # ------------------------------------------------ 10: the choice
        if key == (10, 0):                  # Walt opens his window
            walt_room(sc, t, sash=ease((t - 0.3) / 0.9), curtain=0.15)
            telescope(sc, (-0.4, 0.0, 2.2), math.pi - 0.3, 0.6, 1.0)
            noob(sc, (0.9, 0.0, 2.15), WS, math.pi, mood='flat', look=(0, 0.1), arm=0.3, arm2=0.3, hold=1.3, **WALT)
            return (sc,) + cam((-0.4, 2.0, -1.2), (0.8, 2.0, 2.6), t, dur, 0.18, 0.003, 50)
        if key == (10, 1):                  # 'Goodnight, Ivy.'
            def walt_in(sc_):
                return noob(sc_, (-1.2, 0.0, 0.55), WS, 0.0, mood='smile', talk=speak(t), look=(0, 0.1), arm=0.1, arm2=1.7 + 0.2 * math.sin(t * 5), **WALT)
            two_houses(sc, t, nb_stars=(0, 0, 0, 0), walt=dict(inner=walt_in, curtain=0.15, sash=1.0, lamp=0.6))
            return (sc,) + cam((-1.0, 2.15, 1.6), (-1.2, 2.2, 4.5), t, dur, 0.15, 0.003, 46)
        # ------------------------------------------------ 11: 39 years at once
        if key == (11, 0):                  # a giant star over Ivy's house turns the street to noon
            def ivy_in(sc_):
                return noob(sc_, (-1.2, 0.62, 0.75), IS, 0.0, mood='shock' if u < 0.5 else 'smile', look=(0, 0.5),
                            arm=0.1, arm2=0.1, pose='cheer' if u > 0.5 else None, **IVY)
            two_houses(sc, t, nb_stars=(0, 0, 0, 0), ivy=dict(bed=True, sash=1.0, inner=ivy_in, lamp=0.4, curtain=0.2, blaze=1.0))
            gs = 1.7 * back_out(t / 0.5)
            star(sc, (IVYX + 0.2, 7.6, -5.0), gs, t, 0, 1.0, halo=0.7)
            sparkle(sc, (IVYX + 0.2, 7.6, -5.2), t, 10, 2.2 * min(1, t / 0.5), 2.0)
            rng = np.random.default_rng(81)
            for k, x in enumerate((-4.2, 5.0)):
                noob(sc, (x, 0.12, -2.3), 0.82, 0.0, mood='shock', look=(0, 0.6), glasses='shades', arm=0.1, arm2=1.3, **pj(rng))
            return (sc,) + cam((-0.6, 2.4, 3.6), (IVYX + 0.6, 4.6, -4.5), t, dur, 0.1, 0.006, 56)
        if key == (11, 1):                  # the comet? gone. (the sky is just ... day now)
            def walt_in(sc_):
                return noob(sc_, (-1.2, 0.0, 0.55), WS, 0.0, mood='flat', look=(0, 0.5), pose='shrug', **WALT)
            two_houses(sc, t, nb_stars=(0, 0, 0, 0), walt=dict(inner=walt_in, curtain=0.15, sash=1.0, lamp=0.6))
            return (sc,) + cam((-0.9, 1.5, 0.2), (-1.2, 3.3, 4.5), t, dur, 0.12, 0.003, 54)
        # ------------------------------------------------ 12: 'Goodnight, Walt.'  (peak)
        if key == (12, 0):
            def ivy_in(sc_):
                return noob(sc_, (-1.2, 0.62, 0.6), IS, 0.0, mood='smile', talk=speak(t), look=(0, 0.1), arm=0.1, pose='wave', **IVY)
            two_houses(sc, t, nb_stars=(0, 0, 0, 0), ivy=dict(bed=True, sash=1.0, inner=ivy_in, lamp=0.5, curtain=0.2, blaze=0.6,
                                                              stars=1, star_s=1.0))
            label(sc, (IVYX + 1.2, 3.25, -4.0), 'goodnight, walt.', 0.15, kind='bubble') if t > wl(5) - 0.1 else None
            return (sc,) + cam((IVYX + 1.05, 2.0, -2.0), (IVYX + 1.2, 2.0, -4.5), t, dur, 0.2, 0.002, 46)
        if key == (12, 1):                  # held beat: the first star ever over Walt's roof
            def walt_in(sc_):
                return noob(sc_, (-1.2, 0.0, 0.55), WS, 0.0, mood='shock' if t < 0.45 else 'smile', look=(0, 0.6),
                            arm=0.1, arm2=0.1, **WALT)
            two_houses(sc, t, nb_stars=(0, 0, 0, 0), walt=dict(inner=walt_in, curtain=0.15, sash=1.0, lamp=0.6))
            star(sc, (-0.9, 5.4, 4.9), 0.6, t, 3, (t - 0.1) / 0.3, halo=0.55)
            sparkle(sc, (-0.9, 5.4, 4.8), t, 7, 0.9 * min(1, max(0, t - 0.1) / 0.3), 1.3)
            return (sc,) + cam((-0.8, 2.6, -0.6), (-1.0, 3.9, 4.5), t, dur, 0.18, 0.002, 54)
        # ------------------------------------------------ 13: he'll wait
        if key == (13, 0):
            two_houses(sc, t, nb_stars=(6, 5, 7, 6), walt=dict(lamp=0.8), ivy=dict(stars=1, star_s=1.0))
            star(sc, (-0.9, 5.4, 4.9), 0.6, t, 3, 1.0, halo=0.5)
            rocker(sc, (-0.6, 0.0, 3.2), 0.25, 0.05 * math.sin(t * 2.2))
            a = noob(sc, (-0.6, 0.42 + 0.0, 3.05), WS, 0.25, sit=True, mood='smile', look=(0.1, 0.4), lid=0.35, arm=0.1, arm2=0.1, **WALT)
            vc.cat(sc, (-0.55, 1.05, 2.75), 0.42, 0.25, fur='#9a9a9a', t=t, lid=0.8)
            telescope(sc, (0.7, 0, 2.9), math.pi - 0.3, 0.9, 1.0)
            return (sc,) + cam((0.2, 2.0, -0.6), (-0.4, 2.0, 3.1), t, dur, 0.25, 0.002, 50)
        # ------------------------------------------------ 14: the button
        if key == (14, 0):                  # he says it to everybody now; stars pop all down the street
            suburb(sc, t + off, 7); town_life(sc, t + off, 7, cars=True, kids=False, benches=True, sky=False)
            roof_stars(sc, t, 7, (5, 6, 4, 7, 1, 5, 6, 4), s=0.22, pops=lambda k, j: (t - 0.15 - 0.12 * k - 0.03 * j) / 0.25)
            crowd(sc, t + off, 22, n=12, xr=(-8, 8), pets=0.6, near=3.0, far=6.5)
            noob(sc, (-0.3, 0.12, -1.9), WS, 0.3, mood='smile', talk=0.4 * tk(t, 0, 9), look=(0.4, 0.1), pose='wave', **WALT)
            rng = np.random.default_rng(91)
            for k, x in enumerate((1.4, 2.9)):
                noob(sc, (x, 0.12, -1.9), 0.85, -0.4, mood='shock' if t < 0.5 + 0.3 * k else 'smile', look=(-0.5, 0.1),
                     walk=0.0, arm=0.1, arm2=0.2 if t < 0.6 else 1.8, **rperson(rng))
            vc.cat(sc, (-1.2, 0.12, -2.1), 0.5, 0.5, fur='#9a9a9a', t=t)
            return (sc,) + cam((0.6, 2.2, -6.6), (0.6, 1.9, -1.9), t, dur, 0.15, 0.006, 50)
        if key == (14, 1):                  # Ivy sleeps in sunglasses
            bed_room(sc, t, '#e8a8c0', 1.0, note_txt=['GOODNIGHT,', 'IVY - W.'])
            sleeper(sc, IVY, t, s=0.66, blanket_col='#ff8fd1')
            vc.dog(sc, (-0.6, 0.72, 1.3), 0.45, 0.5, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, lid=1.0)
            return (sc,) + cam((0.5, 2.3, -0.2), (0.3, 1.35, 1.9), t, dur, 0.22, 0.003, 48)
        raise ValueError((i, part))
    return b


VIO, GRN, RED, YEL, CYA, GRY = (0.78, 0.5, 1.0), (0.3, 0.95, 0.5), (1.0, 0.3, 0.3), (1.0, 0.86, 0.1), (0.45, 0.85, 1.0), (0.75, 0.75, 0.8)
STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (3, 0): [('0 STARS', 0.5, 0.17, 0.3, 9, GRY, 140, -0.06)],
    (3, 1): [('CERTIFIED UNC', 0.5, 0.17, 0.1, 9, YEL, 100, 0.06)],
    (5, 0): [('1 IN 60 YEARS', 0.5, 0.17, 0.2, 9, CYA, 100, -0.05)],
    (11, 0): [('+39 YEARS', 0.5, 0.17, 0.35, 9, YEL, 130, -0.07)],
    (12, 1): [('HEART', 0.76, 0.33, 0.45, 9, (1.0, 0.35, 0.5), 120, 0.0)],
    (14, 1): [('W', 0.8, 0.2, 0.4, 9, GRN, 240, -0.1)],
}


def shots():
    out = []
    for i in range(N):
        n = len(splits(i))
        bs = [0.0] + [shot_off(i, p + 1) for p in range(n)] + [D[i]]
        for p in range(len(bs) - 1):
            out.append((i, p, bs[p], bs[p + 1] - bs[p]))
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
    """soft additive halos (stars, lamps, windows), flashlight cones and the comet."""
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
        gr.add_color_stop_rgba(0, 1.0, 0.95, 0.8, a); gr.add_color_stop_rgba(1, 1.0, 0.95, 0.8, a * 0.2)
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
    for p, a in getattr(sc, 'comets', []):
        px, py, z = project(p, c, g, fov)
        if z < 0.5:
            continue
        L = W * 0.42
        ang = math.radians(-152)                                # tail streams up and to the left
        tx, ty = px + math.cos(ang) * L, py + math.sin(ang) * L
        nx, ny = -math.sin(ang), math.cos(ang)
        gr = cairo.LinearGradient(px, py, tx, ty)
        gr.add_color_stop_rgba(0, 0.75, 0.9, 1.0, 0.75 * a); gr.add_color_stop_rgba(1, 0.75, 0.9, 1.0, 0.0)
        ctx.set_source(gr)
        ctx.move_to(px + nx * 10, py + ny * 10); ctx.line_to(tx + nx * 70, ty + ny * 70)
        ctx.line_to(tx - nx * 40, ty - ny * 40); ctx.line_to(px - nx * 10, py - ny * 10); ctx.close_path(); ctx.fill()
        for R, al in ((90, 0.35), (34, 0.8), (14, 1.0)):
            rg = cairo.RadialGradient(px, py, 0, px, py, R)
            rg.add_color_stop_rgba(0, 0.95, 0.98, 1.0, al * a); rg.add_color_stop_rgba(1, 0.7, 0.85, 1.0, 0)
            ctx.set_source(rg); ctx.arc(px, py, R, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def overlay(i, part, off, build, dur):
    def f(ctx, t):
        sc, c, g, fov = build(t)
        dk = DARKEN.get((i, part))
        if dk:
            k = dk(t / max(dur, 0.1))
            if k > 0:
                ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
                ctx.set_source_rgba(1 - (1 - NIGHT[0]) * k, 1 - (1 - NIGHT[1]) * k, 1 - (1 - NIGHT[2]) * k, 1.0)
                ctx.paint(); ctx.restore()
        draw_fx(ctx, sc, c, g, fov, t)
        draw_labels(ctx, sc, c, g, fov, t)
        for (txt, x, y, t0, t1, col, size, ang) in STICKERS.get((i, part), []):
            if t0 <= t < min(t1, dur):
                sticker(ctx, txt, x, y, t - t0, min(t1, dur) - t, col, size, ang)
        word_caption(ctx, i, t + off)
    return f


# ---------------------------------------------------------------- audio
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
        half = os.environ.get('HALF')                            # HALF=0/1: render only every other shot (two processes, two cores)
        for n_, (i, part, off, dur) in enumerate(SH):
            f = f'{OUT}/shot{n_:02d}.mp4'
            if half and n_ % 2 != int(half):
                continue
            if not os.path.exists(f):
                b = build_shot(i, part, dur)
                render_scene(f, dur, b, overlay(i, part, off, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        if half:
            sys.exit(0)
        total = sum(D)
        pay = sum(D[:12]) + shot_off(12, 1)                     # the first star over Walt's roof: music swells here
        a = music(total, pay) * 0.9
        tt = np.arange(len(a)) / SR                             # a soft hush from Ivy's window to the goodnight
        t8 = sum(D[:8]) + shot_off(8, 1)
        a *= np.interp(tt, [0, t8, t8 + 0.6, pay - 0.2, pay + 0.3], [1, 1, 0.7, 0.7, 1.0]).astype(np.float32)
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
