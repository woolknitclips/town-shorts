# STORY SPINE (episode 029, mood: FUNNY)  -- category: HOLIDAYS & SEASONS (the gift-doubling rule, Christmas Eve)
# RULE: in this town, every gift you get, you owe one back, twice as big (the Gift Bureau keeps the ledger and repossesses).
#   Ripples: kids give Dad a sticker and get a bike; the mayor took a mug in 2019 and owes the baker a cruise ship;
#   nobody makes eye contact in December.
# HERO: Hugo, the narrator's son, a dad. WANT: to win the gift war against the new neighbour. FLAW: competitive and reads
#   nothing (signs, instructions, cards) - he assumes everything is an attack and never looks at what people actually say.
# STAKES: owe two boats by midnight or the Bureau takes everything he owns (his recliner first).
# THE TURN (lines 6-8): for once he reads the card on the boat: "Wanna hang out?" - every gift had one, fourteen of them,
#   all in his recycling. Dev was never at war; he picked a paperclip, the smallest gift there is, to be nice.
# THE CHOICE (9-10): at midnight, in front of the street, Hugo gives back the paperclip - smaller, an instant public L,
#   the Bureau starts loading his recliner - with one word on its card: "Yes."
# CHANGE: Hugo reads now (final shot: the grill finally opens upward, he asks Dev if he read the manual); the two dads hang
#   out every day.
# PLANTS: (1) the paperclip (line 3) -> given back at midnight (9). (2) Hugo reads nothing / the cards (2, 3) -> he reads
#   one (6), the fourteen cards (7), Dev reads his card "Yes." (11). (3) the rule's doubling (0) -> button: a "thanks" is
#   legally a gift, so Hugo owes two (13-14). (4) the grill opens downward (2) -> opens upward at the end.
# THEME (never said): what a gift says matters more than how big it is.
# SETUP/JOKE: 0 S, 1 J (cruise ship), 2 J (grill downward), 3 J (paperclip. War.), 4 J (cow), 5 S/stakes, 6 S, 7 J (in the
#   recycling), 8 J (glazing), 9 S/choice, 10 J (instant L, recliner), 11 peak + held beat, 12 J (bigger than boats),
#   13 J (legally a gift), 14 J button (owes him two).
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

OUT = 'ep33'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every gift you get, you owe one back, twice as big.',
         'The mayor took a mug in 2019. He owes the baker a cruise ship.',
         'My son Hugo reads nothing. His grill opens downward.',
         'Monday, new neighbor Dev gave him a paperclip. War.',
         'Mug. Bike. Hot tub. Chat, Dev sent a cow.',
         'Christmas Eve, a boat. Owe two by midnight, or lose everything.',
         'Then, for once, Hugo read the card.',
         '"Wanna hang out?" Every gift had one. Fourteen, in the recycling.',
         "Dev was never at war. He'd been glazing Hugo all week.",
         'Midnight. Hugo gave back the paperclip.',
         'Smaller. Instant L. The Bureau started loading his recliner.',
         'Then Dev read the card on it. It said, "Yes."',
         'The inspector measured. A dad making a friend? Bigger than boats.',
         'Then Dev said thanks. Legally, a gift.',
         'Hugo owes him two. They hang out every day now.']
N = len(LINES)
SPLIT = {0: 7, 1: 7, 2: 5, 3: (3, 8), 4: (2, 4), 5: 4, 6: 3, 7: (3, 7), 8: 5, 9: 1, 10: (1, 3), 11: 7, 12: (3, 8), 13: 4, 14: 4}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.45) * FPS) / FPS
PAUSE = {11: 1.0}                     # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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



# ---------------------------------------------------------------- cast for this episode
GOLD = '#f5c518'
HUGO = dict(skin='#f2c9a8', shirt='#d62828', stripes='#ffffff', pants='#b08d5a', hat='hair', hair='#5a3a22')
DEV = dict(skin='#a8693f', shirt='#2e7d32', pants='#2b3f5c', hat='hair', hair='#111111', glasses=True)
INSP = dict(skin='#e9b98f', shirt='#ffffff', jacket='#6b7280', pants='#4b5563', hat='cap', hatcol='#374151',
            hair='#9a9a9a', glasses=True)
MAYOR = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#1c1c1e', pants='#1c1c1e', hat='tophat', hatcol='#1c1c1e', hair='#6b4226')
BAKER = dict(skin='#d99a6c', shirt='#f4f2ec', pants='#2a2a30', hat='chef', hatcol='#ffffff', hair='#3b2414')
KID = dict(skin='#f5cd8f', shirt='#ffd23f', pants='#1f4fa8', hat='cap', hatcol='#e8322b', hair='#6b4226')
KDAD = dict(skin='#6e4429', shirt='#3f7fe0', pants='#22301c', hat='beanie', hatcol='#ff4d4d', hair='#111111')
WORK = dict(skin='#c98a5c', shirt='#6b7280', pants='#4b5563', hat='cap', hatcol='#374151', hair='#111111')
PJ_COLS = ['#9fc5e8', '#ffd6e0', '#c8f0c0', '#fff1a8', '#d9c7f0', '#ffcf9f']
KS = 0.7
VS = vc.VOX_SCALE
HX, DX, HZ = -2.6, 2.6, 3.7          # Hugo's house x, Dev's house x, house z (front wall at z = 2.5)
HP = (-1.7, 0.0, 0.3)                # Hugo's spot on his lawn
DP = (1.7, 0.0, 0.3)                 # Dev's spot on his lawn


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def yaw_to(sx, sz, tx, tz):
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


def bub(sc, p, text, dy=0.45):
    label(sc, (p[0], p[1] + dy, p[2]), text, 0.2, kind='bubble')


def pj(rng):
    c = PJ_COLS[rng.integers(len(PJ_COLS))]
    p = rperson(rng)
    p.update(shirt=c, pants=c, stripes='#ffffff', jacket=None)
    if p['hat'] == 'cap':
        p['hat'] = 'beanie'
    return p


def snow(sc, t, c, n=50, r=4.0, seed=5):
    """light snowfall in a box around point c."""
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, z, ph, sp = rng.uniform(-r, r), rng.uniform(-r * 0.6, r * 0.6), rng.uniform(0, 4.5), rng.uniform(0.35, 0.6)
        y = 4.5 - ((t * sp + ph) % 4.5)
        sc.ell((c[0] + x + 0.12 * math.sin(t * 1.3 + k), y, c[2] + z), (0.028, 0.028, 0.028), '#ffffff', SMOOTH)


def bow(sc, p, s=1.0, col='#e8322b'):
    for sg in (-1, 1):
        sc.ell((p[0] + sg * 0.13 * s, p[1], p[2]), (0.14 * s, 0.08 * s, 0.05 * s), col, PLASTIC, R=rotm(0, 0, sg * 0.4))
    sc.ell(p, (0.05 * s, 0.05 * s, 0.05 * s), col, PLASTIC)
    for sg in (-1, 1):
        sc.box((p[0] + sg * 0.06 * s, p[1] - 0.12 * s, p[2]), (0.025 * s, 0.1 * s, 0.01 * s), col, SMOOTH, round_=0.005,
               R=rotm(0, 0, sg * 0.35))


def card(sc, p, s=1.0, text='', R=None, col='#fff8e8', th=None):
    """a small folded gift card (the cards Hugo never reads)."""
    R = np.eye(3) if R is None else R
    sc.box(p, (0.1 * s, 0.07 * s, 0.006 * s), col, SMOOTH, round_=0.004 * s, R=R)
    sc.box(tuple(np.array(p) + R @ np.array([0, 0.05 * s, -0.007 * s])), (0.1 * s, 0.006 * s, 0.002 * s), '#e8322b', SMOOTH,
           round_=0.001, R=R)
    if text:
        label(sc, tuple(np.array(p) + R @ np.array([0, -0.008 * s, -0.009 * s])), text, th or 0.028 * s, (0.15, 0.2, 0.45))


def paperclip(sc, p, s=1.0, R=None):
    R = np.eye(3) if R is None else R
    col = '#c8ccd4'
    def seg(a, b):
        a, b = np.array(a) * s, np.array(b) * s
        m = (a + b) / 2; L = np.linalg.norm(b - a) / 2
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        sc.box(tuple(np.array(p) + R @ m), (L + 0.006 * s, 0.006 * s, 0.006 * s), col, PLASTIC, round_=0.005 * s,
               R=R @ rotm(0, 0, ang))
    pts = [(-0.06, -0.03), (0.07, -0.03), (0.07, 0.03), (-0.04, 0.03), (-0.04, -0.015), (0.05, -0.015)]
    for a, b in zip(pts[:-1], pts[1:]):
        seg(a + (0,), b + (0,))


def mug(sc, p, s=1.0, col='#ff8fd1'):
    sc.cyl(p, 0.07 * s, 0.08 * s, col, PLASTIC, round_=0.01 * s)
    sc.ell((p[0] + 0.08 * s, p[1], p[2]), (0.035 * s, 0.045 * s, 0.015 * s), col, PLASTIC)
    sc.cyl((p[0], p[1] + 0.07 * s, p[2]), 0.058 * s, 0.012 * s, '#6b3f22', SMOOTH)


def bike(sc, x, z, s=1.0, col='#3f7fe0', yaw=0.0):
    sc.push((x, 0.0, z), rotm(yaw, 0, 0), s)
    for wx in (-0.42, 0.42):
        sc.cyl((wx, 0.3, 0), 0.3, 0.025, '#1c1c1e', PLASTIC, round_=0.02, R=rotm(0, math.pi / 2, 0))
        sc.cyl((wx, 0.3, 0), 0.2, 0.03, '#d0d4da', PLASTIC, round_=0.01, R=rotm(0, math.pi / 2, 0))
    for (a, b) in (((-0.42, 0.3), (0.0, 0.32)), ((0.0, 0.32), (0.3, 0.62)), ((-0.15, 0.62), (0.3, 0.62)),
                   ((-0.42, 0.3), (-0.15, 0.62)), ((0.0, 0.32), (-0.15, 0.62)), ((0.3, 0.62), (0.42, 0.3))):
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0)
        L = math.hypot(b[0] - a[0], b[1] - a[1]) / 2
        sc.box(m, (L, 0.025, 0.025), col, PLASTIC, round_=0.012, R=rotm(0, 0, math.atan2(b[1] - a[1], b[0] - a[0])))
    sc.box((-0.17, 0.7, 0), (0.1, 0.03, 0.05), '#1c1c1e', SMOOTH, round_=0.02)
    sc.box((0.33, 0.78, 0), (0.025, 0.025, 0.2), '#1c1c1e', SMOOTH, round_=0.01)
    bow(sc, (0.06, 0.82, -0.05), 0.9)
    sc.pop()


def hot_tub(sc, x, z, s=1.0):
    sc.box((x, 0.32 * s, z), (0.75 * s, 0.32 * s, 0.6 * s), '#8a5a33', SMOOTH, round_=0.08)
    for k in range(7):
        sc.box((x - 0.6 * s + k * 0.2 * s, 0.32 * s, z - 0.605 * s), (0.008, 0.3 * s, 0.004), '#6b4226', SMOOTH, round_=0.002)
    sc.box((x, 0.6 * s, z), (0.66 * s, 0.05 * s, 0.51 * s), '#4fc3f7', SMOOTH, round_=0.05)
    bow(sc, (x, 0.75 * s, z - 0.62 * s), 1.4)
    sc.box((x, 0.64 * s, z - 0.6 * s), (0.04 * s, 0.32 * s, 0.01), '#e8322b', SMOOTH, round_=0.005)


def boat(sc, x, z, s=1.0):
    """a cabin cruiser on a trailer, with a giant bow."""
    sc.push((x, 0.0, z), None, s)
    for wx in (-0.6, 0.6):
        sc.cyl((wx, 0.2, -0.55), 0.2, 0.06, '#1c1c1e', PLASTIC, round_=0.02, R=rotm(0, math.pi / 2, 0))
    sc.box((0, 0.42, 0), (1.5, 0.06, 0.45), '#9aa0a8', SMOOTH, round_=0.01)
    sc.box((0, 0.85, 0), (1.55, 0.38, 0.55), '#ffffff', SMOOTH, round_=0.12)
    sc.ell((1.55, 0.88, 0), (0.6, 0.36, 0.54), '#ffffff', SMOOTH)
    sc.box((0.1, 0.62, -0.56), (1.6, 0.05, 0.01), '#1f4fa8', SMOOTH, round_=0.01)
    sc.box((-0.3, 1.45, 0), (0.75, 0.25, 0.42), '#f4f4f4', SMOOTH, round_=0.06)
    sc.box((-0.25, 1.48, -0.43), (0.6, 0.13, 0.01), '#8fc3e6', SMOOTH, round_=0.02)
    sc.box((0.4, 0.85, -0.57), (0.06, 0.4, 0.01), '#e8322b', SMOOTH, round_=0.005)
    bow(sc, (0.4, 1.35, -0.6), 2.6)
    sc.pop()


def recliner(sc, p, yaw=0.0, s=1.0):
    sc.push(p, rotm(yaw, 0, 0), s)
    sc.box((0, 0.28, 0), (0.42, 0.18, 0.4), '#7a4a2a', SMOOTH, round_=0.08)
    sc.box((0, 0.68, 0.33), (0.42, 0.38, 0.12), '#7a4a2a', SMOOTH, round_=0.08)
    for sx in (-0.42, 0.42):
        sc.box((sx, 0.45, 0), (0.1, 0.16, 0.42), '#6a3e22', SMOOTH, round_=0.06)
    sc.pop()


def grill(sc, x, z, down=True, t=0.0):
    sc.cyl((x, 0.38, z), 0.025, 0.38, '#2a2a30', PLASTIC, round_=0.01)
    sc.ell((x, 0.8, z), (0.36, 0.18, 0.36), '#1c1c1e', PLASTIC)
    sc.cyl((x, 0.82, z), 0.32, 0.015, '#8a8a92', PLASTIC)
    if down:                                    # lid hinged the wrong way: hangs under the grill
        sc.ell((x, 0.52, z - 0.05), (0.34, 0.17, 0.34), '#1c1c1e', PLASTIC, R=rotm(0, 0, math.pi))
        sc.box((x, 0.3, z - 0.3), (0.12, 0.02, 0.02), '#c8ccd4', PLASTIC, round_=0.01)
    else:
        sc.ell((x, 1.0, z + 0.25), (0.34, 0.17, 0.34), '#1c1c1e', PLASTIC, R=rotm(0, -1.3, 0))
    for k in range(3):
        sc.cyl((x - 0.15 + k * 0.15, 0.86, z - 0.05), 0.03, 0.1, '#a0522d', SMOOTH, round_=0.02, R=rotm(0, 0, math.pi / 2))
    for k in range(3):                          # smoke
        y = 1.0 + ((t * 0.5 + k * 0.33) % 1.0) * 0.8
        sc.ell((x + 0.1 * math.sin(t * 2 + k), y, z), (0.07, 0.07, 0.07), '#e8e8e8', SMOOTH)


def clipboard(sc, h, yaw=0.0):
    R = rotm(yaw, -0.6, 0)
    c = np.array(h) + rotm(yaw, 0, 0) @ np.array([0, 0.12, -0.08])
    sc.box(tuple(c), (0.13, 0.17, 0.012), '#8a5a33', SMOOTH, round_=0.01, R=R)
    sc.box(tuple(c + R @ np.array([0, -0.01, -0.014])), (0.11, 0.14, 0.003), '#ffffff', SMOOTH, round_=0.003, R=R)
    sc.box(tuple(c + R @ np.array([0, 0.16, -0.016])), (0.05, 0.02, 0.01), '#c8ccd4', PLASTIC, round_=0.005, R=R)


def tape(sc, h, L, yaw=0.0):
    """a tape measure in hand h, tape running L along local +x."""
    R = rotm(yaw, 0, 0)
    sc.box(tuple(h), (0.07, 0.07, 0.04), '#ffd23f', PLASTIC, round_=0.02, R=R)
    if L > 0.05:
        c = np.array(h) + R @ np.array([L / 2, -0.03, 0])
        sc.box(tuple(c), (L / 2, 0.004, 0.025), '#f5d000', SMOOTH, round_=0.002, R=R)


def roof_lights(sc, x, z, t, s=1.0):
    cols = ['#ff4d4d', '#ffd23f', '#2ecc71', '#3f7fe0', '#ff8fd1']
    zf = z - 1.2 * s - 0.08
    for k in range(13):
        xx = x - 1.35 * s + k * 0.225 * s
        V(sc, (xx, 1.98 * s + 0.05 * (k % 2), zf), (0.07, 0.09, 0.07), cols[k % 5], glow=((k + int(t * 3)) % 3 != 0))


def wreath(sc, x, z, k=0, s=1.0):
    dx = -0.45 * s if k % 2 else 0.45 * s
    zf = z - 1.2 * s
    sc.cyl((x + dx, 1.0, zf - 0.07), 0.13, 0.025, '#2e7d32', SMOOTH, round_=0.02, R=rotm(0, math.pi / 2, 0))
    sc.cyl((x + dx, 1.0, zf - 0.08), 0.07, 0.03, ['#c0392b', '#2f5a7a', '#2f6a3a', '#6b4226'][k % 4], SMOOTH,
           R=rotm(0, math.pi / 2, 0))
    sc.ell((x + dx, 0.9, zf - 0.11), (0.04, 0.04, 0.02), '#e8322b', SMOOTH)


def recycling(sc, x, z, full=True, t=0.0):
    sc.box((x, 0.32, z), (0.26, 0.32, 0.22), '#1f6fd6', SMOOTH, round_=0.03)
    label(sc, (x, 0.32, z - 0.235), 'RECYCLE', 0.07, (1, 1, 1))
    if full:
        for k in range(9):
            card(sc, (x - 0.18 + (k % 3) * 0.17, 0.66 + 0.06 * (k // 3), z - 0.05 + 0.05 * (k % 2)), 1.0,
                 R=rotm(0.3 * k, -1.1 + 0.2 * (k % 3), 0.4 * math.sin(k)))


def truck(sc, x, z, t=0.0, open_=True):
    """the Gift Bureau box truck (cab toward -x)."""
    sc.push((x, 0, z), None, 1.0)
    sc.box((0.5, 1.25, 0), (1.5, 1.05, 0.85), '#f4f4f0', SMOOTH, round_=0.04)
    sc.box((-1.35, 0.95, 0), (0.45, 0.75, 0.82), '#374151', SMOOTH, round_=0.06)
    sc.box((-1.55, 1.25, 0), (0.28, 0.28, 0.84), '#8fc3e6', SMOOTH, round_=0.03)
    for wx in (-1.3, 0.2, 1.4):
        for sz in (-0.86, 0.86):
            sc.cyl((wx, 0.3, sz), 0.3, 0.08, '#1c1c1e', SMOOTH, round_=0.03, R=rotm(0, math.pi / 2, 0))
    sc.box((0.5, 1.6, -0.86), (1.3, 0.28, 0.01), '#374151', SMOOTH, round_=0.02)
    label(sc, (0.5, 1.6, -0.88), 'GIFT BUREAU', 0.26, (1, 0.85, 0.3))
    label(sc, (0.5, 1.15, -0.87), 'repossessions', 0.15, (0.25, 0.27, 0.32))
    if open_:
        sc.box((2.0, 0.25, 0), (0.6, 0.03, 0.75), '#9aa0a8', SMOOTH, round_=0.01, R=rotm(0, 0, -0.35))
    sc.pop()


def bakery(sc, t):
    room(sc, '#f6d7b0', '#cfb08a')
    signboard(sc, (0, 3.2, 2.86), 1.5, 0.33, '#c0392b', 'BAKERY', (1, 0.95, 0.85), 0.4)
    for k in range(3):
        V(sc, (0, 1.6 + 0.55 * k, 2.75), (5.0, 0.06, 0.4), '#8a5a33', 'plank')
        for j in range(9):
            V(sc, (-2.2 + j * 0.55, 1.75 + 0.55 * k, 2.72), (0.42, 0.2, 0.26), ['#d8a05a', '#c47a3a', '#e8c27a'][(j + k) % 3], 'plain')
    V(sc, (0, 0.55, 1.2), (4.4, 1.1, 0.7), '#e8e0cc', 'tiles')
    V(sc, (0, 1.12, 1.2), (4.5, 0.06, 0.8), '#8a5a33', 'plank')
    for k, x in enumerate((-1.6, 1.3, 1.8)):
        V(sc, (x, 1.27, 1.1), (0.36, 0.24, 0.36), ['#ff8fd1', '#d8a05a', '#ffd23f'][k], 'plain')
        V(sc, (x, 1.42, 1.1), (0.08, 0.08, 0.08), '#e8322b')
    for k in range(6):                                                              # garland
        sc.ell((-2.5 + k, 3.6 - 0.1 * (k % 2), 2.8), (0.2, 0.08, 0.05), '#2e7d32', SMOOTH)
    vc.cat(sc, (-2.4, 1.15, 1.3), 0.8, 0.4, fur='#ff9a3c', t=t, lid=0.4 + 0.3 * math.sin(t * 2))


def iou_poster(sc, x, y, z):
    sc.box((x, y, z), (0.75, 0.55, 0.02), '#fffdf2', SMOOTH, round_=0.01)
    label(sc, (x, y + 0.33, z - 0.03), 'I.O.U.', 0.22, (0.75, 0.1, 0.1))
    label(sc, (x, y + 0.05, z - 0.03), '1 CRUISE SHIP', 0.15, (0.1, 0.1, 0.1))
    label(sc, (x, y - 0.22, z - 0.03), 'signed: the mayor (2019)', 0.07, (0.3, 0.3, 0.3))
    sc.box((x, y - 0.38, z - 0.025), (0.45, 0.06, 0.005), '#3f7fe0', SMOOTH, round_=0.01)   # little ship drawing
    sc.box((x - 0.05, y - 0.29, z - 0.025), (0.18, 0.04, 0.005), '#ffffff', SMOOTH, round_=0.01)


def yards(sc, t, seed=0, stage=0, night=False, crowd_spots=None, react='idle', look=(0, 0), avoid_x=None):
    """Hugo's house (left) and Dev's house (right) side by side, lawns in front, sidewalk and road toward the camera.
    stage: how far the gift war has gone (1 bike, 2 hot tub, 3 cow, 4 boat)."""
    island(sc, '#2f7a2a')
    V(sc, (0, 0.06, -1.2), (34, 0.12, 0.84), '#cdc7bc', 'clean')
    V(sc, (0, 0.01, -3.6), (34, 0.02, 3.6), '#4e515a', 'clean')
    V(sc, (0, 0.06, -1.7), (34, 0.12, 0.12), '#c9c9c4', 'clean')
    houses = [(HX, HZ, 5, 1.0), (DX, HZ, 2, 1.0), (-7.6, HZ + 0.3, 8, 1.0), (7.6, HZ + 0.2, 7, 1.0),
              (-5.0, 9.6, 3, 0.85), (0.0, 9.9, 9, 0.85), (5.0, 9.6, 4, 0.85)]
    for (x, z, k, s) in houses:
        vhouse(sc, x, z, k, s=s, porch=s > 0.9)
        if s > 0.9:
            roof_lights(sc, x, z, t, s)
            wreath(sc, x, z, k, s)
            if night:
                dx = (-0.45 if k % 2 else 0.45) * s
                V(sc, (x - dx * 0.95, 1.15, z - 1.2 * s - 0.055), (0.46, 0.4, 0.01), '#ffd77a', glow=True)
    for x, z in ((-10.6, 1.5), (10.8, 1.2), (-11.0, 6.0), (11.2, 6.5), (-2.5, 13.5), (3.0, 13.8)):
        vtree(sc, x, z, 1.0, int(x))
    V(sc, (0.0, 0.25, 1.0), (0.4, 0.5, 2.6), '#3f8f3a', 'fur')                          # hedge between the lawns
    for x in (-5.2, 5.2):
        street_lamp(sc, x, -1.75)
    if stage >= 1:
        bike(sc, -3.9, 0.9, 0.9, '#3f7fe0', 0.3)
    if stage >= 2:
        hot_tub(sc, 3.9, 0.9, 1.0)
    if stage >= 3:
        rbxcast.cow(sc, (-3.2, 0.0, 1.2), 0.75, 0.5, t=t, look=(0.4, 0.0))
        bow(sc, (-3.0, 1.15, 0.75), 0.9)
    if stage >= 4:
        boat(sc, -5.6, 0.6, 0.95)
    if crowd_spots:
        rng = np.random.default_rng(seed + 50)
        for k, (x, z) in enumerate(crowd_spots):
            p = pj(rng) if night else rperson(rng)
            y0 = 0.12 if -1.65 < z < -0.75 else 0.0
            r = react if isinstance(react, str) else react[k % len(react)]
            if r == 'cheer':
                kw = dict(mood='smile', pose='cheer', look=look)
            elif r == 'shock':
                kw = dict(mood='shock', arm=0.7 + 0.1 * math.sin(t * 9 + k), arm2=0.7, look=look)
            elif r == 'laugh':
                kw = laugh(t, k)
            elif r == 'aww':
                kw = dict(mood='smile', arm=0.3, arm2=0.3, hold=0.5, lid=0.35, look=look)
            elif r == 'walk':
                kw = dict(mood='smile', walk=t * 7 + k, swing=1.0, look=look)
            elif r == 'point':
                kw = dict(mood='shock', pose='point', look=look)
            else:
                kw = dict(mood=['smile', 'smile', 'flat', 'smug'][k % 4], arm=0.1, look=look)
            xx = x + (0.5 * t * (1 if k % 2 else -1) if r == 'walk' else 0.0)
            noob(sc, (xx, y0, z), 0.82, 0.25 * math.sin(k * 2.1) if r != 'walk' else (-1.2 if k % 2 else 1.2), **kw, **p)
            if k % 3 == 1:
                vc.dog(sc, (xx + 0.6, y0 + abs(math.sin(t * 7 + k)) * 0.1, z - 0.25), 0.48, 0.0,
                       fur=['#c98a4b', '#f2f2f2', '#3b2a20', '#d9b27c'][k % 4], t=t * 2, mood='smile')
    if night:
        snow(sc, t, (0, 0, 0), 70, 6.0, seed)


SIDE = [(-6.4, -1.2), (6.3, -1.25), (-7.6, 0.4), (7.7, 0.5), (-9.0, -1.1), (9.2, -1.2), (-6.8, 1.6), (6.9, 1.7)]
MID = [(-4.6, -1.25), (4.5, -1.2), (-5.9, -0.3), (5.8, -0.2), (-3.6, -1.3), (3.5, -1.3), (-7.4, 0.9), (7.4, 0.9), (-8.6, -1.2), (8.6, -1.2)]


def hugo(sc, pos, yaw=0.0, s=0.95, **kw):
    kk = dict(HUGO); kk.update(kw)
    return noob(sc, pos, s, yaw, **kk)


def dev(sc, pos, yaw=0.0, s=0.95, **kw):
    kk = dict(DEV); kk.update(kw)
    return noob(sc, pos, s, yaw, **kk)


def insp(sc, pos, yaw=0.0, s=0.92, board=True, **kw):
    kk = dict(INSP); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    if board:
        clipboard(sc, a['hand1'], yaw)
    return a


def hand_mid(a, yaw, fwd=0.1, up=0.08):
    return tuple(np.array(a['hand1']) + rotm(yaw, 0, 0) @ np.array([0, up, -fwd]))


TINT = {}
TCOL = {}
NIGHT = (0.42, 0.48, 0.82)
EVE = (0.98, 0.66, 0.55)
DIST = {(0, 0): 1.0, (0, 1): 1.1, (2, 0): 1.0, (9, 0): 1.0, (13, 0): 1.0, (7, 0): 1.6, (7, 1): 1.6, (8, 1): 1.6, (6, 1): 3.0, (11, 0): 3.0,
        (3, 2): 1.6, (1, 0): 1.5, (1, 1): 1.5, (12, 2): 1.2, (14, 1): 1.3, (10, 2): 1.0}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.7)

    def b(t):
        sc, c, g, fov = inner(t)
        c, g = np.array(c, float), np.array(g, float)
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        # ---------------------------------------------------------- 0: the rule (sticker -> bike)
        if i == 0 and part == 0:
            street(sc, t, 0); crowd(sc, t, 1, n=22, xr=(-8, 8), pets=0.7, far=6, avoid=(0.0, 2.4, 0))
            give = ease((t - dur * 0.55) / 0.5)
            a = noob(sc, (-0.6, 0.12, -1.9), KS, -0.7, mood='smile', look=(0.6, 0.2), arm=0.1, arm2=0.4 + 1.0 * give, **KID)
            sc.box(tuple(np.array(a['hand1']) + np.array([0.04, 0.06, -0.05])), (0.06, 0.06, 0.004), '#ffd23f', SMOOTH,
                   round_=0.02)
            noob(sc, (0.6, 0.12, -1.9), 0.92, 0.7, mood='shock' if give > 0.5 else 'smile', look=(-0.6, -0.3), arm=0.1, **KDAD)
            return (sc,) + zoom_in(t, dur, (0.0, 1.9, -6.0), (0.0, 1.1, -1.9))
        if i == 0 and part == 1:
            street(sc, t, 0, cars=False); crowd(sc, t, 2, n=10, xr=(-7, 7), pets=0.5, near=1.0)
            bike(sc, -0.2, -2.0, 0.85, '#ff4d4d')
            noob(sc, (-1.4, 0.12, -1.9), KS, 0.4, mood='smile', pose='cheer', **KID)
            noob(sc, (1.2, 0.12, -1.85), 0.92, -0.4, mood='flat', lid=0.3, arm=0.1, arm2=0.6, look=(-0.5, 0), talk=0.0, **KDAD)
            if t > 0.4:
                bub(sc, (1.2, 2.3, -1.85), 'rules are rules.', 0.1)
            return (sc,) + cam((0.0, 1.5, -6.4), (0.0, 1.0, -1.9), t, dur, 0.15, 0.008, 48)
        # ---------------------------------------------------------- 1: mayor + mug, owes a cruise ship
        if i == 1 and part == 0:
            bakery(sc, t)
            a = noob(sc, (0.6, 0.0, 1.85), 0.95, 0.2, mood='smile', arm=0.1, arm2=1.2, look=(-0.5, 0), **BAKER)
            yw = yaw_to(-0.9, 0.5, 0.6, 1.6)
            m = noob(sc, (-0.9, 0.0, 0.5), 0.95, yw * 0.6, mood='smile', arm=0.1, arm2=0.55, hold=0.8, look=(0.5, 0.1), **MAYOR)
            mug(sc, hand_mid(m, yw * 0.6), 1.2)
            return (sc,) + cam((0.2, 2.0, -3.0), (-0.1, 1.6, 1.0), t, dur, 0.15, 0.006, 50)
        if i == 1 and part == 1:
            bakery(sc, t)
            iou_poster(sc, 0.9, 2.3, 1.48)
            noob(sc, (1.7, 0.0, 1.85), 0.95, -0.3, mood='smug', pose='point', look=(-0.4, 0), **BAKER)
            m = noob(sc, (-0.6, 0.0, 0.4), 0.95, 0.2, mood='shock', arm=0.1, arm2=0.55, hold=0.8, look=(0.5, 0.3), **MAYOR)
            mug(sc, hand_mid(m, 0.2), 1.2)
            return (sc,) + cam((0.3, 2.0, -2.6), (0.3, 1.9, 1.2), t, dur, 0.18, 0.004, 50)
        # ---------------------------------------------------------- 2: Hugo reads nothing; grill opens downward
        if i == 2 and part == 0:
            yards(sc, t, 3, crowd_spots=SIDE, react='walk')
            grill(sc, -0.9, 0.9, True, t)
            toss = ease((t - 0.6) / 0.5)
            a = hugo(sc, HP, 0.3, mood='smug', arm=0.1, arm2=0.5 + 2.0 * toss, look=(0.3, 0.1))
            if toss < 0.95:
                sc.box(hand_mid(a, 0.3), (0.12, 0.16, 0.01), '#ffffff', SMOOTH, round_=0.005, R=rotm(0.3, -0.5 + 2 * toss, 0))
                label(sc, hand_mid(a, 0.3, 0.13), 'READ ME', 0.05, (0.8, 0.1, 0.1))
            else:
                sc.box((HP[0] - 0.3, 0.02, HP[2] + 0.6), (0.12, 0.01, 0.16), '#ffffff', SMOOTH, round_=0.005)
            return (sc,) + zoom_in(t, dur, (-1.3, 2.0, -4.4), (-1.3, 1.3, 0.4))
        if i == 2 and part == 1:
            yards(sc, t, 3, crowd_spots=SIDE[:4], react='idle')
            grill(sc, -0.9, 0.6, True, t)
            hugo(sc, (-2.1, 0.0, 0.3), 0.5, mood='smile', pose='cheer')
            label(sc, (-2.1, 2.55, 0.3), 'nailed it.', 0.2, kind='bubble')
            return (sc,) + cam((-0.9, 1.5, -2.6), (-1.3, 0.9, 0.5), t, dur, 0.18, 0.004, 50)
        # ---------------------------------------------------------- 3: new neighbor Dev, paperclip, war
        if i == 3 and part == 0:
            yards(sc, t, 4, crowd_spots=SIDE, react='walk')
            for k in range(3):
                sc.box((3.4 + 0.5 * (k % 2), 0.2 + 0.4 * (k // 2), 1.2), (0.22, 0.2, 0.2), '#c9a06a', SMOOTH, round_=0.01)
            dev(sc, DP, -0.2, mood='smile', pose='wave', talk=speak(t) * 0)
            return (sc,) + cam((1.4, 1.9, -3.6), (1.9, 1.4, 0.6), t, dur, 0.15, 0.006, 50)
        if i == 3 and part == 1:
            yards(sc, t, 4)
            hp, dp = (-0.75, 0.0, 0.1), (0.75, 0.0, 0.1)
            give = ease(u * 1.6)
            d = dev(sc, dp, yaw_to(dp[0], dp[2], hp[0], hp[2]) * 0.6, mood='smile', arm=0.1, arm2=0.6 + 0.7 * give, look=(-0.5, 0))
            h = hugo(sc, hp, yaw_to(hp[0], hp[2], dp[0], dp[2]) * 0.6, mood='flat', arm=0.1, arm2=0.2, look=(0.5, -0.2))
            pc = np.array(d['hand1']) + np.array([-0.05, 0.08, -0.08])
            paperclip(sc, tuple(pc), 1.6, rotm(0, 0, 0.3))
            card(sc, tuple(pc + np.array([0.0, -0.13, -0.01])), 0.8)
            return (sc,) + cam((0.0, 1.85, -2.4), (0.0, 1.65, 0.2), t, dur, 0.15, 0.004, 48)
        if i == 3 and part == 2:
            yards(sc, t, 4)
            hugo(sc, (-0.75, 0.0, 0.1), 0.35, mood='angry', arm=0.1, arm2=0.6, look=(0.6, 0.0))
            return (sc,) + cam((-1.25, 2.05, -1.2), (-0.8, 1.95, 0.1), t, dur, 0.35, 0.006, 46)
        # ---------------------------------------------------------- 4: mug, bike, hot tub, cow
        if i == 4 and part == 0:
            yards(sc, t, 5, stage=1, crowd_spots=SIDE[:4], react='shock', look=(0.5, 0))
            mug(sc, (2.2, 0.27, 1.25), 2.0)
            bow(sc, (2.2, 0.55, 1.1), 0.6)
            hugo(sc, (-2.6, 0.0, 0.2), 0.3, mood='angry', arm=0.1, arm2=0.4, look=(-0.4, 0.1))
            return (sc,) + swoop((0.8, 1.7, -3.4), (-1.2, 1.7, -3.6), (1.0, 0.8, 0.8), (-2.8, 0.9, 0.7), t, dur, 50, 0.006)
        if i == 4 and part == 1:
            yards(sc, t, 5, stage=2, crowd_spots=SIDE[:4], react='shock', look=(0.5, 0))
            dev(sc, (2.7, 0.0, 0.0), -0.3, mood='shock', arm=0.8, arm2=0.8, look=(0.4, 0))
            return (sc,) + cam((2.2, 1.6, -3.0), (3.4, 0.9, 0.6), t, dur, 0.2, 0.006, 50)
        if i == 4 and part == 2:
            yards(sc, t, 6, stage=3, crowd_spots=MID[:6], react=['point', 'laugh', 'shock'], look=(-0.5, 0))
            hugo(sc, (-1.9, 0.0, 0.2), -0.4, mood='shock', arm=0.9, arm2=0.9, look=(-0.5, 0.1))
            label(sc, (-4.6, 2.5, -1.25), 'a COW??', 0.2, kind='bubble')
            return (sc,) + cam((-1.6, 1.7, -3.6), (-2.6, 1.0, 0.7), t, dur, 0.18, 0.008, 50)
        # ---------------------------------------------------------- 5: Christmas Eve: a boat. owe two by midnight
        if i == 5 and part == 0:
            yards(sc, t, 7, stage=4, crowd_spots=SIDE, react='shock', look=(-0.6, 0))
            hugo(sc, (-3.0, 0.0, -0.2), 0.2, mood='shock', arm=0.2, arm2=0.2, look=(-0.3, 0.6))
            return (sc,) + swoop((-1.0, 0.9, -3.0), (-2.2, 2.4, -5.0), (-4.2, 1.3, 0.6), (-4.4, 1.0, 0.4), t, dur, 52, 0.006)
        if i == 5 and part == 1:
            yards(sc, t, 7, stage=4)
            ip = (-0.6, 0.0, -0.3)
            a = insp(sc, ip, yaw_to(ip[0], ip[2], -2.0, 0.1) * 0.5, mood='flat', lid=0.35, talk=0.0, arm=0.1, arm2=0.55, hold=0.6,
                     look=(-0.4, 0))
            hugo(sc, (-2.0, 0.0, 0.1), 0.4, mood='sad', arm=0.1, look=(0.5, 0))
            if t > 0.3:
                bub(sc, a['top'], 'two boats. midnight.', 0.1)
            return (sc,) + cam((-0.6, 1.8, -3.0), (-1.3, 1.5, -0.1), t, dur, 0.15, 0.004, 48)
        # ---------------------------------------------------------- 6: for once, Hugo read the card
        if i == 6 and part == 0:
            yards(sc, t, 8, stage=4, night=True)
            a = hugo(sc, (-3.3, 0.0, -0.3), 0.5, mood='sad', arm=0.1, arm2=1.2 * ease(u * 2), look=(-0.3, 0.5))
            card(sc, (-3.15, 1.25, -0.06), 1.4, R=rotm(0, 0, 0.2 * math.sin(t * 3)))
            return (sc,) + cam((-2.2, 1.6, -2.8), (-3.4, 1.3, 0.0), t, dur, 0.15, 0.004, 48)
        if i == 6 and part == 1:
            yards(sc, t, 8, stage=4, night=True)
            a = hugo(sc, (-3.3, 0.0, -0.3), 0.3, mood='flat', arm=0.1, arm2=0.2, look=(0.0, -0.4), lid=0.25)
            card(sc, (-3.3 - 0.13, 1.45, -0.3 - 0.5), 2.2, R=rotm(0.3, -0.45, 0))
            return (sc,) + cam((-2.75, 1.95, -1.3), (-3.25, 1.6, -0.3), t, dur, 0.25, 0.003, 46)
        # ---------------------------------------------------------- 7: "Wanna hang out?" x14, in the recycling
        if i == 7 and part == 0:
            yards(sc, t, 8, stage=4, night=True)
            card(sc, (-3.0, 1.7, -0.4), 4.0, 'Wanna hang out? - Dev', R=rotm(0, 0.15, 0.04 * math.sin(t * 2)), th=0.062)
            return (sc,) + cam((-3.0, 1.75, -1.55), (-3.0, 1.7, -0.4), t, dur, 0.2, 0.003, 44)
        if i == 7 and part == 1:
            yards(sc, t, 8, stage=4, night=True)
            for k, (x, y, txt) in enumerate(((-3.4, 1.5, 'Wanna hang out?'), (-2.9, 0.75, 'Wanna hang out?'),
                                             (-2.4, 1.5, 'Wanna hang out??'))):
                if t > 0.15 + k * 0.3:
                    card(sc, (x, y, -0.6), 2.2, txt, R=rotm(0, 0.1, 0.12 * (k - 1)), th=0.05)
            hugo(sc, (-2.9, 0.0, 0.3), 0.0, mood='shock', arm=0.8, arm2=0.8, look=(0, 0.3))
            return (sc,) + cam((-2.9, 1.7, -2.6), (-2.9, 1.5, -0.3), t, dur, 0.15, 0.004, 48)
        if i == 7 and part == 2:
            yards(sc, t, 8, stage=4, night=True)
            recycling(sc, -1.0, -0.2, True, t)
            for k in range(5):
                card(sc, (-1.4 + 0.2 * k, 0.03, -0.55 + 0.1 * (k % 2)), 1.0, R=rotm(k, -math.pi / 2, 0))
            hugo(sc, (-1.9, 0.0, 0.0), 0.5, mood='sad', arm=0.1, arm2=0.35, hold=0.2, look=(0.5, -0.5))
            vc.cat(sc, (-0.5, 0.0, -0.45), 0.6, -0.4, fur='#555555', t=t, lid=0.5)
            return (sc,) + cam((-0.7, 1.4, -2.4), (-1.3, 0.8, -0.1), t, dur, 0.2, 0.003, 48)
        # ---------------------------------------------------------- 8: Dev was never at war. glazing.
        if i == 8 and part == 0:
            yards(sc, t, 9, stage=4, night=True)
            hot_tub(sc, 3.9, 0.9, 1.0)
            a = dev(sc, (2.3, 0.18, 1.55), 0.15, mood='sad', arm=0.1, arm2=0.45, hold=0.3, look=(-0.6, 0.0), lid=0.3)
            mug(sc, hand_mid(a, 0.15), 1.2, '#ffd23f')
            return (sc,) + cam((1.5, 1.8, -1.6), (2.25, 1.5, 1.4), t, dur, 0.2, 0.003, 48)
        if i == 8 and part == 1:
            yards(sc, t, 9, stage=4, night=True)
            hugo(sc, (-2.9, 0.0, 0.3), 0.0, mood='shock', arm=0.4, arm2=0.4, look=(0, 0.2), lid=0.0)
            for k, (x, y, txt) in enumerate(((-3.4, 1.5, 'nice lawn.'), (-2.9, 0.75, 'grill goes hard.'),
                                             (-2.4, 1.5, 'love the sweater.'))):
                if t > 0.1 + k * 0.35:
                    card(sc, (x, y, -0.6), 2.2, txt, R=rotm(0, 0.1, 0.12 * (k - 1)), th=0.045)
            return (sc,) + cam((-2.9, 1.7, -2.6), (-2.9, 1.5, -0.3), t, dur, 0.18, 0.004, 48)
        # ---------------------------------------------------------- 9: midnight, Hugo gives back the paperclip
        if i == 9 and part == 0:
            yards(sc, t, 10, stage=4, night=True, crowd_spots=MID, react='idle', look=(0, 0.1))
            truck(sc, 2.5, -3.0, t)
            insp(sc, (0.0, 0.0, -0.4), 0.0, mood='flat', arm=0.1, arm2=0.55, hold=0.6)
            return (sc,) + cam((0.0, 3.4, -7.4), (0.0, 1.0, 0.0), t, dur, 0.12, 0.004, 50)
        if i == 9 and part == 1:
            yards(sc, t, 10, stage=4, night=True, crowd_spots=MID[2:8], react='shock', look=(0, 0))
            hp, dp = (-0.75, 0.0, 0.0), (0.75, 0.0, 0.0)
            give = ease(u * 1.5)
            h = hugo(sc, hp, yaw_to(hp[0], hp[2], dp[0], dp[2]) * 0.6, mood='flat', arm=0.1, arm2=0.5 + 0.8 * give,
                     look=(0.5, 0))
            dev(sc, dp, yaw_to(dp[0], dp[2], hp[0], hp[2]) * 0.6, mood='shock', arm=0.1, arm2=0.2, look=(-0.5, -0.2))
            pc = np.array(h['hand1']) + np.array([0.05, 0.08, -0.08])
            paperclip(sc, tuple(pc), 1.6, rotm(0, 0, -0.3))
            card(sc, tuple(pc + np.array([0.0, -0.13, -0.01])), 0.8)
            return (sc,) + cam((0.0, 1.85, -2.6), (0.0, 1.6, 0.0), t, dur, 0.15, 0.004, 48)
        # ---------------------------------------------------------- 10: smaller. instant L. recliner.
        if i == 10 and part == 0:
            yards(sc, t, 10, stage=4, night=True)
            ip = (0.0, 0.0, 0.45)
            a = insp(sc, ip, 0.0, board=False, mood='shock', arm=0.9, arm2=0.9, look=(0.0, -0.3))
            tape(sc, a['hand1'], 0.0)
            paperclip(sc, tuple(np.array(a['hand-1']) + np.array([0, 0.08, -0.06])), 1.6)
            return (sc,) + cam((0.0, 2.0, -1.4), (0.0, 1.75, 0.45), t, dur, 0.25, 0.003, 46)
        if i == 10 and part == 1:
            yards(sc, t, 10, stage=4, night=True, crowd_spots=MID[:6], react='shock', look=(0.3, 0))
            dev(sc, (1.2, 0.0, 0.2), -0.3, mood='shock', arm=0.6, arm2=0.6, look=(-0.4, 0))
            hugo(sc, (-1.2, 0.0, 0.2), 0.3, mood='flat', lid=0.3, arm=0.1)
            return (sc,) + cam((0.0, 1.6, -4.4), (0.0, 1.2, 0.0), t, dur, 0.2, 0.01, 50)
        if i == 10 and part == 2:
            yards(sc, t, 10, stage=4, night=True)
            truck(sc, 6.6, -2.7, t)
            cx = 2.6 + 1.2 * ease(u)
            for k, dxw in enumerate((-0.55, 0.55)):
                noob(sc, (cx + dxw, 0.0, -1.2), 0.9, math.pi / 2 if k == 0 else -math.pi / 2, mood='flat', arm=2.7, arm2=2.7,
                     walk=t * 6, swing=0.5, **WORK)
            recliner(sc, (cx, 2.25, -1.2), 0.0, 1.1)
            hugo(sc, (0.4, 0.0, 0.2), -0.6, mood='flat', lid=0.4, arm=0.1, look=(0.6, 0))
            return (sc,) + cam((-0.6, 2.3, -6.2), (3.4, 1.0, -1.4), t, dur, 0.12, 0.005, 50)
        # ---------------------------------------------------------- 11: Dev reads the card: "Yes." (peak + held beat)
        if i == 11 and part == 0:
            yards(sc, t, 10, stage=4, night=True)
            a = dev(sc, (0.75, 0.0, 0.0), -0.3, mood='flat', arm=0.1, arm2=0.2, look=(0.0, -0.4), lid=0.2)
            card(sc, (0.75 + 0.13, 1.45, -0.5), 2.2, R=rotm(-0.3, -0.45, 0))
            return (sc,) + cam((0.3, 1.95, -1.0), (0.75, 1.6, 0.0), t, dur, 0.25, 0.003, 46)
        if i == 11 and part == 1:
            yards(sc, t, 10, stage=4, night=True, crowd_spots=MID[2:8], react='aww' if t > 1.2 else 'shock', look=(0, 0))
            if t < 1.0:
                card(sc, (0.0, 1.7, -1.2), 4.0, 'Yes.', R=rotm(0, 0.15, 0), th=0.15)
                return (sc,) + cam((0.0, 1.75, -2.35), (0.0, 1.7, -1.2), t, 1.0, 0.15, 0.002, 44)
            hp, dp = (-0.65, 0.0, 0.0), (0.65, 0.0, 0.0)
            sm = t > 1.15
            hugo(sc, hp, yaw_to(hp[0], hp[2], dp[0], dp[2]) * 0.7, mood='smile' if sm else 'flat', look=(0.5, 0), pose='hug' if t > 1.5 else None, arm=0.1)
            dev(sc, dp, yaw_to(dp[0], dp[2], hp[0], hp[2]) * 0.7, mood='smile' if sm else 'shock', look=(-0.5, 0), pose='hug' if t > 1.5 else None, arm=0.1)
            sparkle(sc, (0.0, 2.3, 0.0), t, 8, 0.8, 1.0)
            tt = t - 1.0
            return (sc,) + cam((0.0, 1.9, -3.6), (0.0, 1.5, 0.0), tt, dur - 1.0, 0.3, 0.002, 48)
        # ---------------------------------------------------------- 12: inspector measures. bigger than boats. approved.
        if i == 12 and part == 0:
            yards(sc, t, 11, stage=4, night=True, crowd_spots=MID[2:8], react='idle', look=(0, 0))
            hugo(sc, (-1.2, 0.0, 0.3), 0.3, mood='smile', arm=0.1)
            dev(sc, (1.3, 0.0, 0.3), -0.3, mood='smile', arm=0.1)
            a = insp(sc, (0.0, 0.0, -0.5), math.pi / 2 * 0.0, board=False, mood='flat', arm=0.1, arm2=1.6, look=(0.5, 0))
            tape(sc, a['hand1'], 3.5 * ease(u * 1.3), 0.0)
            return (sc,) + cam((0.4, 1.7, -4.0), (0.4, 1.2, -0.2), t, dur, 0.15, 0.004, 50)
        if i == 12 and part == 1:
            yards(sc, t, 11, stage=4, night=True)
            a = insp(sc, (0.0, 0.0, -0.3), 0.0, mood='shock', arm=0.1, arm2=0.55, hold=0.6, lid=0.0, look=(0, 0.1))
            bub(sc, a['top'], 'a dad. making a friend?', 0.1)
            return (sc,) + cam((0.0, 2.0, -2.2), (0.0, 1.8, -0.3), t, dur, 0.2, 0.004, 48)
        if i == 12 and part == 2:
            yards(sc, t, 11, stage=4, night=True, crowd_spots=MID, react='cheer', look=(0, 0.2))
            insp(sc, (0.0, 0.0, -0.4), 0.0, board=False, mood='smile', pose='point')
            hugo(sc, (-1.6, 0.0, 0.3), 0.3, mood='smile', pose='cheer')
            dev(sc, (1.6, 0.0, 0.3), -0.3, mood='smile', pose='cheer')
            confetti(sc, t, 50, (-3, 3), (-1.5, 1.0))
            return (sc,) + cam((0.0, 1.9, -5.0), (0.0, 1.3, 0.0), t, dur, 0.15, 0.008, 50)
        # ---------------------------------------------------------- 13: Christmas morning: Dev says thanks. legally a gift.
        if i == 13 and part == 0:
            yards(sc, t, 12, stage=4, crowd_spots=SIDE, react='walk')
            hp, dp = (-0.75, 0.0, 0.2), (0.75, 0.0, 0.2)
            hugo(sc, hp, yaw_to(hp[0], hp[2], dp[0], dp[2]) * 0.6, mood='smile', arm=0.1, look=(0.5, 0))
            d = dev(sc, dp, yaw_to(dp[0], dp[2], hp[0], hp[2]) * 0.6, mood='smile', arm=0.1, arm2=0.5, talk=speak(t), look=(-0.5, 0))
            if t > 0.4:
                bub(sc, d['top'], 'thanks.', 0.1)
            return (sc,) + zoom_in(t, dur, (0.0, 1.9, -3.2), (0.0, 1.5, 0.2), start_c=(-3, 22, -18))
        if i == 13 and part == 1:
            yards(sc, t, 12, stage=4)
            up = ease(u * 2.5)
            a = insp(sc, (0.0, -1.6 + 1.6 * up, 1.25), 0.0, board=False, mood='smug', pose='point', look=(0, 0))
            clipboard(sc, a['hand-1'], 0.0)
            hugo(sc, (-1.2, 0.0, 0.2), 0.6, mood='shock', arm=0.6, arm2=0.6, look=(0.5, 0))
            dev(sc, (1.2, 0.0, 0.2), -0.6, mood='shock', arm=0.6, arm2=0.6, look=(-0.5, 0))
            if up > 0.9:
                bub(sc, a['top'], "that's a gift.", 0.1)
            return (sc,) + cam((0.0, 1.8, -3.4), (0.0, 1.4, 0.6), t, dur, 0.15, 0.004, 50)
        # ---------------------------------------------------------- 14: Hugo owes him two. they hang out daily
        if i == 14 and part == 0:
            yards(sc, t, 13, stage=4)
            a = hugo(sc, (-0.6, 0.0, 0.2), 0.3, mood='smile', pose='shrug', talk=0.5 * tk(t, 0, 8))
            bub(sc, a['top'], 'thanks. thanks.', 0.1)
            dev(sc, (1.0, 0.0, 0.3), -0.4, mood='smile', arm=0.1, look=(-0.5, 0))
            return (sc,) + cam((0.1, 1.9, -2.9), (0.1, 1.5, 0.2), t, dur, 0.18, 0.004, 48)
        if i == 14 and part == 1:
            yards(sc, t, 14, stage=2, crowd_spots=SIDE, react='walk')
            grill(sc, 1.4, 0.9, False, t)
            boat(sc, -5.6, 0.6, 0.95)
            rbxcast.cow(sc, (-2.5, 0.0, 1.5), 0.75, 0.3, t=t, look=(0.4, 0.0))
            hp, dp = (3.55, 0.25, 0.85), (4.35, 0.25, 0.85)
            for p, who, lk in ((hp, hugo, (0.4, 0)), (dp, dev, (-0.4, 0))):
                a = who(sc, p, 0.0, s=0.82, mood='smile', sit=True, arm=0.1, arm2=0.55, hold=0.7, look=lk, talk=0.4 * tk(t, p[0], 7))
                mug(sc, hand_mid(a, 0.0), 1.0, '#ff8fd1')
            book = (2.6, 1.0, -0.3)
            label(sc, (3.95, 2.35, 0.85), 'did you read the manual?', 0.18, kind='bubble') if t > 0.8 else None
            return (sc,) + cam((1.6, 2.0, -3.2), (3.2, 1.1, 0.5), t, dur, 0.15, 0.004, 50)
        raise ValueError((i, part))
    return b


for k_ in [(6, 0), (6, 1), (7, 0), (7, 1), (7, 2), (8, 0), (8, 1)]:
    TINT[k_] = lambda t, dur: 0.6
    TCOL[k_] = NIGHT
for k_ in [(9, 0), (9, 1), (10, 0), (10, 1), (10, 2), (11, 0), (11, 1), (12, 0), (12, 1), (12, 2)]:
    TINT[k_] = lambda t, dur: 0.8
    TCOL[k_] = NIGHT
TINT[(5, 1)] = lambda t, dur: 0.3
TCOL[(5, 1)] = EVE

STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('x2', 0.72, 0.26, 0.15, 9, (1.0, 0.85, 0.2), 220, 0.1)],
    (1, 1): [('IOU', 0.28, 0.42, 0.2, 9, (1.0, 0.35, 0.35), 150, -0.12)],
    (3, 2): [('WAR', 0.5, 0.24, 0.05, 9, (1.0, 0.3, 0.3), 220, -0.08)],
    (4, 2): [('MOO', 0.25, 0.25, 0.3, 9, (1.0, 1.0, 1.0), 140, -0.1)],
    (5, 1): [('OWES: 2 BOATS', 0.5, 0.22, 0.2, 9, (0.4, 0.8, 1.0), 100, 0.05)],
    (8, 1): [('GLAZED', 0.5, 0.2, 0.25, 9, (1.0, 0.75, 0.9), 140, -0.06)],
    (10, 1): [('L', 0.72, 0.26, 0.05, 9, (1.0, 0.3, 0.3), 260, 0.12)],
    (11, 1): [('HEART', 0.5, 0.22, 1.55, 9, (1.0, 0.35, 0.5), 120, 0.0)],
    (12, 2): [('APPROVED', 0.5, 0.24, 0.05, 9, (0.35, 0.95, 0.5), 130, -0.1)],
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

def overlay(i, part, build, dur):
    off = shot_off(i, part)

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        tf = TINT.get((i, part))
        if tf:
            k = tf(t, dur); col = TCOL.get((i, part), NIGHT)
            if k > 0:
                ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
                ctx.set_source_rgba(1 - (1 - col[0]) * k, 1 - (1 - col[1]) * k, 1 - (1 - col[2]) * k, 1.0)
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
            st = render_scene(f'{OUT}/st.png', 0, b, overlay(i, part, b, dur), rw=rw, rh=rw * 16 // 9,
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
                render_scene(f, dur, b, overlay(i, part, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        if half:
            sys.exit(0)
        total = sum(D)
        a = music(total, sum(D[:12]) + 0.2) * 0.9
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
