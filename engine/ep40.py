# STORY SPINE (episode 036, mood: WARMING) -- category: NATURE & GEOGRAPHY (silence makes rivers)
# RULE: in this town, every time two people stop talking, a river opens up between them. Ripples: leave someone on
#   read and you get a creek; the council stopped speaking, so town hall is a lagoon (each member on their own
#   island); the ducks are thriving (aura).
# HERO: the narrator himself, an old man ("unc"). WANT: to finally win the 1986 argument - make Ozzie admit he stole
#   his checkers king. FLAW: pride - he has not said one word to the man across the street in 39 years.
# OTHER SIDE: Ozzie, across the river. He flicks his porch light every night at nine (I call it spite). He wants
#   his friend back, and he wants his basement dry.
# PIP: age nine, runs the ferry across our river. One dollar. No opinions. (Unlikely partner / truth-teller.)
# STAKES: Ozzie's house is SOLD - once somebody moves away, a river is forever. The friendship ends for good.
# THE TURN (9-11): paying Pip to deliver the letter "ADMIT IT", I reach into my sweater - my king is in the pocket.
#   Same sweater since 1986: I was the thief. And the porch light, Pip says, means "your move".
# THE CHOICE (12-13): I do not ride ferries (riding admits the river exists). I get in, in front of the whole street,
#   and say it: "Ozzie. I had it the whole time." - giving up 39 years of being right.
# PEAK (14): the river drains in seconds, the boat lands on the old road; Ozzie says "Your move." (held beat)
# CHANGE: (15-16) he was only moving because our river flooded his basement - SOLD becomes STAYING; we play on my
#   porch, the street is a street again, Pip runs a lemonade stand. I'm a little less proud (and a little suspicious).
# PLANTS: (1) the stolen king + the empty chalk square on my board (4) -> found in my sweater (9) -> "I checked his
#   sweater" (16). (2) the porch light / spite (6) -> "it means your move" (11) -> "Your move." (14).
#   (3) Pip's "no opinions" ferry (5) -> the facepalm (10) -> lemonade stand "NO OPINIONS" (16).
# THEME (never said): being right is a lonely place to live.
# SETUP/JOKE: 0 S, 1 J (creek), 2 J (lagoon, ducks aura), 3 S, 4 J (biggest river), 5 J (no opinions), 6 J (spite),
#   7 S stakes, 8 J (two words), 9 TURN, 10 J (I was the thief), 11 J/reveal (unc), 12 CHOICE J, 13 peak line,
#   14 PEAK + held beat, 15 J (basement), 16 J button.
# TRENDS (Dec 2026 search): "unc", "left on read", "aura", "chat"-style dry asides, "L"/"W" stickers.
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

OUT = 'ep40'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ["In this town, when two people stop talking, a river opens between them.",
         "Leave someone on read? Creek.",
         "Town hall's a lagoon. Ducks have aura now.",
         "Me and Ozzie haven't talked since 1986.",
         "He stole my checkers king. Biggest river in town.",
         "Pip, age nine, runs the ferry. No opinions.",
         "Every night, Ozzie flicks his porch light. Spite.",
         "Then his lawn said sold. Once you move, rivers are forever.",
         "So I wrote him two words: admit it.",
         "Paying Pip, I reached in my sweater. Found my king.",
         "Same sweater since 1986. I was the thief.",
         "The porch light? Pip shrugged. It means your move, unc.",
         "I don't ride ferries. I got in.",
         "I said, Ozzie. I had it the whole time.",
         "The river drained. He said, your move.",
         "Turns out our river flooded his basement. He's staying.",
         "We finished the game. He won. I checked his sweater."]
N = len(LINES)
SPLIT = {0: 8, 2: 4, 3: 2, 4: 5, 5: 6, 6: 6, 7: 5, 8: 6, 9: 7, 10: 4, 11: 3, 12: 4, 13: 2, 14: 3, 15: 7,
         16: (4, 6)}   # index = first word of the next part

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


# ---------------------------------------------------------------- cast for this episode
ME = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#4f7a4a', pants='#5a5a62', hat='hair', hair='#e9e7e3', glasses=True)
OZZIE = dict(skin='#a8693f', shirt='#f4f1ea', jacket='#c0392b', pants='#3a3a44', hat='cap', hatcol='#2f5a7a',
             hair='#9a9a9a')
PIP = dict(skin='#e9b98f', shirt='#ffd23f', pants='#1f4fa8', hat='bun', hair='#c94d1a')
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#c8102e',
             hair='#9a9a9a')
TEEN1 = dict(skin='#f5cd8f', shirt='#1f8fff', pants='#1f2a44', hat='cap', hatcol='#ff8c1a', hair='#3b2414')
TEEN2 = dict(skin='#6e4429', shirt='#ff8fd1', pants='#7a2a3a', hat='long', hair='#111111')
NB1 = dict(skin='#f2c9a8', shirt='#2ecc71', pants='#2b3f5c', hat='hair', hair='#6b4226')
NB2 = dict(skin='#c98a5c', shirt='#7d3cff', pants='#3a3a3a', hat='bun', hair='#3b2414')
WATER = '#3d9be0'
RED_K, BLK_K = '#d63a3a', '#1c1c22'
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
def king(sc, p, s=1.0, col=RED_K):
    """a checkers king: two stacked discs with a little gold crown."""
    sc.cyl(p, 0.06 * s, 0.016 * s, col, PLASTIC, round_=0.008 * s)
    sc.cyl((p[0], p[1] + 0.034 * s, p[2]), 0.06 * s, 0.016 * s, col, PLASTIC, round_=0.008 * s)
    for k in range(3):
        a = k * 2.1
        V(sc, (p[0] + 0.025 * s * math.cos(a), p[1] + 0.06 * s, p[2] + 0.025 * s * math.sin(a)),
          (0.02 * s, 0.03 * s, 0.02 * s), GOLD, 'metal')


def board(sc, c, s=1.0, missing=True, seed=4, empty=False):
    """checkers board (red/black) with a game in progress; one red king's square is empty since 1986."""
    sc.push(c, None, s)
    V(sc, (0, 0.0, 0), (0.62, 0.04, 0.62), '#7a4a2a', 'plank')
    for i in range(8):
        for j in range(8):
            V(sc, (-0.2625 + 0.075 * i, 0.022, -0.2625 + 0.075 * j), (0.074, 0.006, 0.074),
              '#c0392b' if (i + j) % 2 else '#1c1c22', 'clean')
    if not empty:
        rng = np.random.default_rng(seed)
        spots = [(i, j) for i in range(8) for j in range(8) if (i + j) % 2 == 0]
        rng.shuffle(spots)
        for k, (i, j) in enumerate(spots[:11]):
            col = RED_K if k % 2 else '#f4f1ea'
            sc.cyl((-0.2625 + 0.075 * i, 0.034, -0.2625 + 0.075 * j), 0.028, 0.008, col, PLASTIC, round_=0.004)
        if missing:                                                  # the empty king's square, outlined in chalk
            for sx, sz, w, d in ((0, -0.034, 0.07, 0.006), (0, 0.034, 0.07, 0.006), (-0.034, 0, 0.006, 0.07),
                                 (0.034, 0, 0.006, 0.07)):
                V(sc, (0.0375 + sx, 0.027, 0.0375 + sz), (w, 0.004, d), '#ffffff', 'clean')
    sc.pop()


def porch_table(sc, x, z, y=0.2, missing=True, empty=False):
    V(sc, (x, y + 0.28, z), (0.75, 0.05, 0.75), '#8a5a33', 'plank')
    V(sc, (x, y + 0.13, z), (0.1, 0.26, 0.1), '#5a3a20', 'plank')
    V(sc, (x, y + 0.01, z), (0.4, 0.02, 0.4), '#5a3a20', 'plank')
    board(sc, (x, y + 0.33, z), 1.0, missing, empty=empty)


def rocker(sc, x, z, y=0.2, yaw=math.pi, t=0.0, rock=True):
    """rocking chair (seat height matches a seated person at feet level y)."""
    a = 0.06 * math.sin(t * 2.2) if rock else 0.0
    sc.push((x, y, z), rotm(yaw, a, 0), 1.0)
    V(sc, (0, 0.34, 0), (0.62, 0.07, 0.56), '#7a4a2a', 'plank')                 # seat
    V(sc, (0, 0.85, 0.28), (0.62, 0.9, 0.07), '#7a4a2a', 'plank')               # back
    for sx in (-0.29, 0.29):
        V(sc, (sx, 0.17, -0.2), (0.06, 0.32, 0.06), '#5a3a20')
        V(sc, (sx, 0.17, 0.2), (0.06, 0.32, 0.06), '#5a3a20')
        V(sc, (sx, 0.02, 0), (0.06, 0.05, 0.8), '#5a3a20')                      # runners
        V(sc, (sx, 0.56, -0.02), (0.06, 0.05, 0.5), '#5a3a20')                  # arms
    sc.pop()


def rowboat(sc, x, y, z, t=0.0, yaw=0.0, oars=0.0, sign=True, bob=True):
    """Pip's ferry: a little wooden rowboat (bow toward +z), oars, and a flag sign above the bow."""
    yb = y + (0.02 * math.sin(t * 2.0 + x) if bob else 0.0)
    sc.push((x, yb, z), rotm(yaw, 0, 0.03 * math.sin(t * 1.6) if bob else 0), 1.0)
    sc.box((0, 0.13, 0), (0.44, 0.15, 0.92), '#b0643a', SMOOTH, round_=0.12)
    sc.box((0, 0.2, 0), (0.36, 0.1, 0.84), '#7a4224', SMOOTH, round_=0.08)      # inside
    sc.ell((0, 0.13, 0.9), (0.44, 0.15, 0.32), '#b0643a', SMOOTH)               # bow
    sc.box((0, 0.2, -0.0), (0.45, 0.025, 0.93), '#f4f1ea', SMOOTH, round_=0.02)  # white rim
    for zz in (-0.45, 0.3):
        V(sc, (0, 0.24, zz), (0.8, 0.04, 0.2), '#d8a868', 'plank')              # seats
    for sx in (-1, 1):                                                        # oars
        ang = 0.5 * math.sin(oars) if oars else 0.25
        sc.push((sx * 0.44, 0.3, -0.05), rotm(0, ang, sx * 0.35), 1.0)
        V(sc, (sx * 0.45, 0, 0), (0.95, 0.035, 0.035), '#d8a868', 'plank')
        V(sc, (sx * 0.95, -0.02, 0), (0.25, 0.02, 0.12), '#d8a868', 'plank')
        sc.pop()
    if sign:
        V(sc, (0.3, 0.8, 0.78), (0.04, 1.2, 0.04), '#5a3a20', 'plank')
        signboard(sc, (0.3, 1.5, 0.75), 0.36, 0.2, '#2f7fd6', 'FERRY $1', (1, 1, 1), 0.15)
        signboard(sc, (0.3, 1.18, 0.75), 0.36, 0.1, '#ffd23f', 'NO OPINIONS', (0.12, 0.12, 0.14), 0.095)
    sc.pop()
    return yb


def letter(sc, p, yaw=0.0, s=1.0, text='ADMIT IT.'):
    R = rotm(yaw, 0, 0)
    sc.box(p, (0.16 * s, 0.21 * s, 0.004), '#fbf8ef', SMOOTH, round_=0.004, R=R)
    off = R @ np.array([0, 0.02 * s, -0.012])
    label(sc, tuple(np.array(p) + off), text, 0.07 * s, (0.15, 0.15, 0.2))


def pencil(sc, p, ang=0.5):
    V(sc, p, (0.03, 0.03, 0.22), '#ffd23f', R=rotm(0.3, ang, 0))


def sold_sign(sc, x, z, text='SOLD', col=(0.85, 0.1, 0.1), tilt=0.0):
    sc.push((x, 0, z), rotm(0, 0, tilt), 1.0)
    V(sc, (0, 0.55, 0), (0.08, 1.1, 0.08), '#f4f1ea', 'plank')
    V(sc, (0, 1.12, 0), (1.0, 0.06, 0.06), '#f4f1ea', 'plank')
    sc.pop()
    signboard(sc, (x, 0.85, z - 0.06), 0.42, 0.22, '#ffffff', text, col, 0.25)


def van(sc, x, z):
    V(sc, (x, 1.05, z), (2.2, 1.6, 1.2), '#f4f4f0', 'clean')
    V(sc, (x + 1.45, 0.75, z), (0.8, 1.0, 1.15), '#2f7fd6', 'clean')
    V(sc, (x + 1.6, 1.0, z), (0.5, 0.4, 1.17), '#8fc3e6', 'clean')
    for wx in (-0.6, 1.4):
        for sz in (-0.6, 0.6):
            V(sc, (x + wx, 0.28, z + sz), (0.52, 0.52, 0.14), '#1c1c1e', 'ribs')
    label(sc, (x, 1.25, z - 0.62), 'MOVERS', 0.3, (0.2, 0.4, 0.8))
    for k, bx in enumerate((-1.6, -2.1)):
        V(sc, (x + bx, 0.2 + 0.4 * (k == 1) * 0, z - 0.2 * k), (0.42, 0.38, 0.42), '#c8a06a', 'plank')


def cardbox(sc, a):
    h1, h2 = np.array(a['hand1']), np.array(a['hand-1'])
    m = (h1 + h2) / 2
    V(sc, (m[0], m[1] - 0.1, m[2] - 0.12), (0.5, 0.34, 0.4), '#c8a06a', 'plank')
    label(sc, (m[0], m[1] - 0.08, m[2] - 0.33), 'CHECKERS', 0.06, (0.3, 0.2, 0.1))


def held_king(sc, a, s=1.6, up=0.12, fwd=(0.0, 0.42), dy=-0.38):
    """the king held up in front of the face (toward +z / the camera), placed relative to the head."""
    h = a['head']
    king(sc, (h[0] + fwd[0], h[1] + dy, h[2] + fwd[1]), s)
    return (h[0] + fwd[0], h[1] + dy, h[2] + fwd[1])


def lemonade(sc, x, z, t):
    V(sc, (x, 0.45, z), (1.3, 0.9, 0.5), '#ffd23f', 'plank')
    V(sc, (x, 0.92, z), (1.4, 0.06, 0.6), '#f4f1ea', 'clean')
    for k in range(3):
        sc.cyl((x - 0.4 + 0.4 * k, 1.02, z), 0.06, 0.06, '#fff27a', PLASTIC, round_=0.01)
    V(sc, (x - 0.6, 1.4, z + 0.2), (0.05, 1.0, 0.05), '#f4f1ea')
    V(sc, (x + 0.6, 1.4, z + 0.2), (0.05, 1.0, 0.05), '#f4f1ea')
    signboard(sc, (x, 1.75, z + 0.18), 0.7, 0.16, '#ff8fd1', 'LEMONADE $1', (1, 1, 1), 0.16)
    signboard(sc, (x, 0.55, z - 0.27), 0.55, 0.1, '#f4f1ea', 'NO OPINIONS', (0.2, 0.2, 0.25), 0.09)


def mop(sc, a):
    h = np.array(a['hand1'])
    V(sc, (h[0], h[1] - 0.35, h[2] - 0.05), (0.04, 1.3, 0.04), '#d8a868', 'plank', R=rotm(0, 0, 0.25))
    V(sc, (h[0] + 0.22, h[1] - 1.0, h[2] - 0.05), (0.3, 0.14, 0.22), '#f4f1ea', 'fur')


def bucket(sc, x, y, z):
    sc.cyl((x, y + 0.18, z), 0.18, 0.18, '#9aa0a8', PLASTIC, round_=0.02)
    sc.cyl((x, y + 0.34, z), 0.15, 0.01, WATER, PLASTIC, round_=0.005)


def ripples(sc, t, top, zr=(-1.3, 4.5), xr=(-9, 9), n=34, seed=2, sp=0.5):
    rng = np.random.default_rng(seed)
    span = xr[1] - xr[0]
    for k in range(n):
        x0, z, w = rng.uniform(0, span), rng.uniform(*zr), rng.uniform(0.25, 0.7)
        x = (x0 + sp * t) % span + xr[0]
        V(sc, (x, top + 0.004, z), (w, 0.004, 0.035), '#cfeaff', 'clean')


def water_slab(sc, top, z0, z1, x0=None, x1=None):
    x0 = -IX if x0 is None else x0
    x1 = IX if x1 is None else x1
    sc.box(((x0 + x1) / 2, top / 2, (z0 + z1) / 2), ((x1 - x0) / 2, top / 2, (z1 - z0) / 2), WATER, SMOOTH, round_=0.0)


# ---------------------------------------------------------------- the river street (my porch on the camera side)
RZ0, RZ1 = -1.45, 4.65           # river banks (z)
OZ = (0.45, 0.24, 6.75)          # Ozzie's porch spot
OLIGHT = (1.07, 1.25, 7.12)      # Ozzie's porch light
CHAIR = (-0.6, -2.95)            # my rocker
TABLE = (0.3, -2.95)
DOCK_X = -3.3


def water_top(level):
    return 0.02 + 0.26 * level


def river_street(sc, t, seed=0, level=1.0, night=False, light_on=0.0, sold=None, van_on=False, porch=True,
                 table=True, missing=True, stain=False, lemon=False, birds=True, front_lamps=True):
    island(sc, '#2f7a2a')
    _v = lambda c, sz, cl, pat='clean': sc.vox(c, sz, cl, pat)
    _v((0, 0.01, (RZ0 + RZ1) / 2), (2 * IX, 0.02, RZ1 - RZ0), '#4e515a')                  # the old road under it
    for zc in (RZ0, RZ1):
        _v((0, 0.15, zc), (2 * IX, 0.3, 0.14), '#b8b0a4', 'brick')                          # stone banks
    _v((0, 0.06, FRONT_Z), (2 * IX, 0.12, 0.84), '#cdc7bc')                                # my sidewalk
    _v((0, 0.06, 5.0), (2 * IX, 0.12, 0.6), '#cdc7bc')                                     # Ozzie's sidewalk
    top = water_top(level)
    if level > 0.02:
        water_slab(sc, top, RZ0 + 0.07, RZ1 - 0.07)
        ripples(sc, t, top)
    else:
        for k, (px, pz, r) in enumerate(((-1.5, 0.4, 0.5), (1.8, 2.2, 0.7), (4.2, 1.0, 0.4), (-4.6, 2.6, 0.6),
                                         (0.4, 3.5, 0.35))):
            sc.ell((px, 0.021, pz), (r, 0.004, r * 0.6), '#6fa8d8', SMOOTH)
    for k, x in enumerate(np.arange(-15.6, 16, 5.2)):                                       # far bank: trees + lamps
        if abs(x) > 1.9 and abs(x - DOCK_X) > 1.0:
            vtree(sc, x, 5.55, 1.0, k + seed)
        if abs(x + 2.6) < 1.9 or abs(x + 2.6 - DOCK_X) < 1.0:
            continue
        street_lamp(sc, x + 2.6, 5.55)
        if night:
            glow(sc, (x + 2.6, 2.8, 5.55), 0.7, (1, 0.85, 0.5), 0.3 * flick(t, k))
    if front_lamps:
        for x in (-6.5, 6.5):
            street_lamp(sc, x, -2.55)
    for k, x in enumerate((-13.2, -8.8, -4.4, 0.0, 4.4, 8.8, 13.2)):
        vhouse(sc, x, 8.4, 4 if x == 0 else k + seed)
        if k % 2:
            vtree(sc, x + 2.2, 6.6, 0.9, k)
        if night and x != 0:
            dx = 0.45 if k % 2 == 0 else -0.45
            V(sc, (x - dx * 0.95, 1.15, 7.145), (0.46, 0.4, 0.01), '#ffd77a', glow=True)
    for k, x in enumerate(np.arange(-13.2, 13.5, 4.4)):                                     # back row
        vhouse(sc, x, 14.5, k + seed + 3, s=0.85, porch=False)
    for x, z in ((-12, 11.5), (-3.5, 11.8), (5.2, 11.4), (13, 11.8)):
        vtree(sc, x, z, 1.2, int(x))
    # Ozzie's porch light
    if light_on > 0:
        V(sc, OLIGHT, (0.16, 0.2, 0.16), '#fff1a0', glow=True)
        glow(sc, OLIGHT, 0.9 if night else 0.4, (1, 0.85, 0.45), 0.55 * light_on if night else 0.25 * light_on)
    else:
        V(sc, OLIGHT, (0.16, 0.2, 0.16), '#8a8478', 'clean')
    if stain:                                                                                # the flood line
        V(sc, (0.0, 0.62, 7.17), (2.62, 0.05, 0.02), '#5a6a72', 'clean')
        V(sc, (0.0, 0.45, 7.17), (2.62, 0.3, 0.015), '#9aa8a8', 'clean')
    if sold:
        sold_sign(sc, -0.9, 6.3, sold, (0.85, 0.1, 0.1) if sold == 'SOLD' else (0.1, 0.55, 0.2))
    if van_on:
        van(sc, -3.2, 6.2)
    # my side: porch deck, posts, rocker, table, ferry dock
    if porch:
        V(sc, (0.0, 0.1, -3.05), (3.4, 0.2, 1.5), '#a87a4a', 'plank')
        if table:
            porch_table(sc, TABLE[0], TABLE[1], missing=missing)
    V(sc, (DOCK_X, 0.32, -0.95), (0.9, 0.06, 1.3), '#a87a4a', 'plank')                      # ferry dock
    for sz in (-1.5, -0.35):
        for sx in (-0.42, 0.42):
            V(sc, (DOCK_X + sx, 0.25, sz), (0.1, 0.55, 0.1), '#6b4226', 'plank')
    V(sc, (DOCK_X, 0.32, 4.05), (0.9, 0.06, 1.2), '#a87a4a', 'plank')                       # Ozzie's side dock
    if lemon:
        lemonade(sc, 2.6, 1.6, t)
    if birds:
        rng = np.random.default_rng(seed + 100)
        for k in range(5):
            bx = (rng.uniform(-8, 8) + t * 1.2) % 16 - 8
            bird(sc, bx, 5.0 + rng.uniform(0, 1.5) + 0.1 * math.sin(t * 3 + k), 8 + rng.uniform(-1, 3), t, k)


def banks(sc, t, seed, front=True, back=True, n=10, react=None, avoid=None, xr=(-8, 8), walking=True, s=0.82):
    """neighbors walking (with pets) on both banks; react: 'point' / 'shock' / 'cheer' / 'watch'."""
    rng = np.random.default_rng(seed)
    span = xr[1] - xr[0]
    for k in range(n):
        lane = k % 2
        p = rperson(rng); ph = rng.uniform(0, span); petr = rng.random()
        if (lane == 0 and not front) or (lane == 1 and not back):
            continue
        z = FRONT_Z if lane == 0 else 5.0
        dirn = 1 if lane == 0 else -1
        sp = 0.8 if (walking and react is None) else 0.0
        x = (k * span / n * 1.0 + ph * 0.15 + dirn * sp * t) % span + xr[0]
        if avoid is not None and lane == avoid[2] and abs(x - avoid[0]) < avoid[1]:
            continue
        yaw = dirn * 0.5 if sp > 0 else (0.0 if lane == 1 else math.pi)
        kw = dict(mood='smile', arm=0.08, look=(dirn * 0.6, 0))
        if react == 'point':
            kw = dict(mood='shock', pose='point' if k % 3 else None, look=(0, 0.1))
        elif react == 'shock':
            kw = dict(mood='shock', arm=0.6, arm2=0.6, hold=0.4, jump=0.0, look=(0, 0.1))
        elif react == 'cheer':
            kw = dict(mood='smile', pose='cheer' if k % 2 else 'wave', look=(0, 0.1))
        elif react == 'watch':
            kw = dict(mood='flat', arm=0.08, look=(0.3 * math.sin(k), 0.1))
        noob(sc, (x, 0.12, z), s, yaw, walk=t * 8 * sp + k, swing=1.0 if sp > 0 else 0.0, **kw, **p)
        if petr < 0.45:
            px = x + dirn * 0.6
            if k % 4 < 2:
                vc.dog(sc, (px, 0.12, z - 0.25), 0.5, yaw, fur=['#c98a4b', '#f2f2f2', '#3b2a20', '#d9b27c'][k % 4], t=t * 2)
            else:
                vc.cat(sc, (px, 0.12, z - 0.25), 0.5, yaw, fur=['#f4f1ec', '#ff9a3c', '#555555'][k % 3], t=t)


def me(sc, pos, s=0.95, yaw=math.pi, **kw):
    kk = dict(ME); kk.update(kw)
    return noob(sc, pos, s, yaw, **kk)


def ozzie(sc, pos, s=0.95, yaw=0.0, **kw):
    kk = dict(OZZIE); kk.update(kw)
    return noob(sc, pos, s, yaw, **kk)


def pip(sc, pos, s=0.72, yaw=0.0, **kw):
    kk = dict(PIP); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    return a


def seated_in_boat(yb):
    return yb - 0.12


# ---------------------------------------------------------------- other sets
def creek_street(sc, t, seed, w=0.0, length=4.0):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=False, kids=True)
    if w > 0.01:
        sc.box((0, 0.135, -1.9 + length / 2 - 0.45), (w / 2, 0.03, length / 2), WATER, SMOOTH, round_=0.0)
        for k in range(4):
            zz = -2.2 + ((k * 0.9 + t * 0.8) % length)
            V(sc, (0, 0.17, zz), (w * 0.5, 0.004, 0.03), '#cfeaff', 'clean')


def lagoon(sc, t, seed=20):
    """town hall, now a lagoon: the council sits on three separate little islands, facing away from each other."""
    island(sc, '#2f7a2a')
    sc.vox((0, 0.06, FRONT_Z - 0.2), (2 * IX, 0.12, 1.2), '#cdc7bc', 'clean')
    top = 0.22
    water_slab(sc, top, -1.4, 3.0)
    ripples(sc, t, top, zr=(-1.2, 2.8), seed=7)
    V(sc, (0, 1.9, 3.6), (6.0, 3.8, 0.5), '#e8e0cc', 'brick', '#d8cfb8')
    V(sc, (0, 3.95, 3.5), (6.4, 0.3, 0.7), '#c9bfa6', 'clean')
    for sx in (-2.4, -0.8, 0.8, 2.4):
        V(sc, (sx, 1.9, 3.15), (0.35, 3.6, 0.35), '#f4f1ea', 'clean')
    signboard(sc, (0, 3.45, 3.3), 1.4, 0.26, '#1f4fa8', 'TOWN HALL', (1, 1, 1), 0.3)
    V(sc, (0, 0.3, 3.0), (6.2, 0.4, 0.4), '#d8d2c6', 'clean')
    for x in (-5.5, 5.5):
        vtree(sc, x, 3.4, 1.1, int(x))
    for x in (-9.5, 9.5, -13.5, 13.5):
        vhouse(sc, x, 5.0, int(abs(x)))
    for x, z in ((-8, 9), (8, 9.5), (0, 10), (-3.5, 8.5), (4, 8.6)):
        vtree(sc, x, z, 1.3, int(x))
    rng = np.random.default_rng(seed)
    for k, (x, z, yaw) in enumerate(((-2.3, 1.3, 0.9), (0.0, 1.0, math.pi), (2.3, 1.3, -0.9))):
        sc.cyl((x, 0.18, z), 0.62, 0.12, '#6fae3c', PLASTIC, round_=0.08)
        sc.cyl((x, 0.08, z), 0.68, 0.06, '#d9c48a', PLASTIC, round_=0.03)
        p = MAYOR if k == 1 else rperson(rng)
        a = noob(sc, (x, 0.3, z), 0.78, yaw + 0.25 * math.sin(t * 0.7 + k) * 0, mood='angry', arm=-0.15, arm2=-0.15,
                 hold=0.55, look=(0.3 * math.sin(t + k), 0.2), **p)
    signboard(sc, (0, 2.6, 2.6), 1.3, 0.16, '#c0392b', 'COUNCIL: NOT SPEAKING', (1, 1, 1), 0.17)


def shades_duck(sc, pos, s, yaw, t, k=0, aura=True):
    vc.duck(sc, pos, s, yaw)
    R = rotm(yaw, 0, 0)
    eye = np.array(pos) + R @ (np.array([0, 0.62, -0.42]) * s)
    V(sc, tuple(eye), (0.42 * s, 0.09 * s, 0.05 * s), '#111114', 'metal', R=R)
    if aura:
        sparkle(sc, (pos[0], pos[1] + 0.8 * s, pos[2]), t + k, 5, 0.3 * s, 0.8, '#d9a6ff')


# ---------------------------------------------------------------- shots
TINT = {}
KIND = {(6, 0): 'night', (6, 1): 'night', (11, 0): 'night'}
DIST = {}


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
        rbxcast.KNOCK = 0.0
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        top = water_top(1.0)
        yb = top - 0.05
        # ---------------------------------------------------------- 0: the rule
        if i == 0 and part == 0:
            river_street(sc, t, 0, light_on=0.0)
            banks(sc, t, 1, n=14, xr=(-9, 9))
            rowboat(sc, -1.4, yb, 0.6 + 1.6 * u, t, oars=t * 5)
            pip(sc, (-1.4, seated_in_boat(yb) - 0.0, 0.25 + 1.6 * u), sit=True, mood='flat', arm=0.3, arm2=0.3, hold=0.6)
            me(sc, (CHAIR[0], 0.2, CHAIR[1]), sit=True, mood='flat', look=(0, 0.1))
            rocker(sc, CHAIR[0], CHAIR[1], t=t)
            ozzie(sc, OZ, mood='flat', arm=-0.15, arm2=-0.15, hold=0.55)
            return (sc,) + zoom_in(t, dur, (-2.4, 3.6, -7.6), (0.0, 1.0, 3.0))
        if i == 0 and part == 1:
            w = 1.5 * ease((t - 0.15) / 0.9)
            creek_street(sc, t, 3, w, 4.5)
            crowd(sc, t, 4, n=12, xr=(-7, 7), pets=0.5, near=1.0, look_at=(0, 0))
            turned = t > 0.35
            noob(sc, (-0.85 - 0.2 * ease(t / 1.0), 0.12, -1.9), 0.92, (-0.6 if not turned else 0.9), mood='angry',
                 pose='point' if not turned else None, arm=-0.15, arm2=-0.15, hold=0.55 if turned else 0.0,
                 look=(0.5, 0.1), **NB1)
            noob(sc, (0.85 + 0.2 * ease(t / 1.0), 0.12, -1.9), 0.92, (0.6 if not turned else -0.9), mood='angry',
                 arm=-0.15, arm2=-0.15, hold=0.55, look=(-0.5, 0.1), **NB2)
            vc.dog(sc, (2.0, 0.12, -2.1), 0.55, -0.4, fur='#c98a4b', t=t)
            return (sc,) + cam((0.0, 2.2, -8.4), (0.0, 1.3, -1.9), t, dur, 0.12, 0.006, 50)
        # ---------------------------------------------------------- 1: left on read -> creek
        if i == 1:
            creek_street(sc, t, 5, 0.28 * ease((t - 0.6) / 0.5), 3.5)
            crowd(sc, t, 6, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            a = noob(sc, (-0.7, 0.12, -1.9), 0.9, 0.25, mood='smug', arm=0.1, arm2=1.0, hold=0.8, look=(0.1, -0.4),
                     lid=0.3, **TEEN1)
            h = a['hand1']
            phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 0.25, 1.3, 0.9)
            b2 = noob(sc, (0.7, 0.12, -1.9), 0.9, -0.25, mood='sad', arm=0.1, arm2=1.0, hold=0.8, look=(-0.4, 0.0), **TEEN2)
            h = b2['hand1']
            phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), -0.25, 1.3, 0.9)
            if t > 0.3:
                bub(sc, b2['top'], 'seen 2h ago', 0.15)
            if t > 0.9:
                vc.duck(sc, (0.0, 0.16, -2.3 + 0.3 * (t - 0.9)), 0.35, 0.0)
            return (sc,) + cam((0.0, 1.9, -7.4), (0.0, 1.5, -1.9), t, dur, 0.15, 0.004, 48)
        # ---------------------------------------------------------- 2: town hall lagoon / ducks with aura
        if i == 2 and part == 0:
            lagoon(sc, t)
            for k in range(6):
                x = -4 + ((k * 1.5 + 0.6 * t) % 8)
                vc.duck(sc, (x, 0.22, -0.8 + 0.5 * (k % 3)), 0.45, -math.pi / 2)
            rng = np.random.default_rng(9)
            for k, x in enumerate((-3.6, 3.4)):
                noob(sc, (x, 0.12, -2.1), 0.85, math.pi - 0.2 * x / abs(x), mood='flat', look=(0, 0.1), **rperson(rng))
            return (sc,) + swoop((-1.5, 3.2, -7.4), (1.0, 2.6, -6.6), (0, 1.2, 1.2), (0, 1.0, 1.0), t, dur, 50, 0.005)
        if i == 2 and part == 1:
            lagoon(sc, t)
            for k, (x, z) in enumerate(((-0.42, -1.2), (0.0, -1.45), (0.42, -1.2), (-0.8, -0.8), (0.85, -0.85))):
                shades_duck(sc, (x + 0.05 * math.sin(t * 2 + k), 0.22 + 0.015 * math.sin(t * 3 + k), z), 0.6, 0.15 * math.sin(k),
                            t, k)
            return (sc,) + cam((0.0, 0.8, -3.9), (0.0, 0.62, -1.1), t, dur, 0.15, 0.004, 42)
        # ---------------------------------------------------------- 3: me and Ozzie, 1986
        if i == 3 and part == 0:
            river_street(sc, t, 0)
            banks(sc, t, 7, n=10, front=False)
            rocker(sc, CHAIR[0], CHAIR[1], t=t)
            me(sc, (CHAIR[0], 0.2, CHAIR[1]), sit=True, mood='angry', look=(0.2, 0.1), arm=-0.15, arm2=-0.15, hold=0.55)
            ozzie(sc, OZ, mood='angry', arm=-0.15, arm2=-0.15, hold=0.55)
            rowboat(sc, DOCK_X + 0.9, yb, -0.4, t, sign=True)
            return (sc,) + zoom_in(t, dur, (-2.5, 3.3, -7.4), (0.2, 1.4, 4.5), start_c=(-7, 30, -24))
        if i == 3 and part == 1:
            river_street(sc, t, 0)
            banks(sc, t, 8, n=10, front=False, avoid=(0.45, 2.0, 1))
            ozzie(sc, OZ, mood='angry', arm=-0.15, arm2=-0.15, hold=0.55, look=(0, -0.1))
            vc.cat(sc, (1.4, 0.24, 6.6), 0.6, -0.3, fur='#555555', t=t)
            return (sc,) + cam((0.3, 2.5, 2.9), (0.45, 2.15, 6.75), t, dur, 0.15, 0.004, 46)
        # ---------------------------------------------------------- 4: the stolen king / biggest river in town
        if i == 4 and part == 0:
            river_street(sc, t, 0)
            rocker(sc, CHAIR[0], CHAIR[1], t=0)
            me(sc, (CHAIR[0], 0.2, CHAIR[1]), yaw=math.pi + 0.0, sit=True, mood='angry', pose='point', look=(0.3, 0.4))
            return (sc,) + cam((0.8, 2.8, 0.4), (-0.4, 1.8, -2.95), t, dur, 0.15, 0.003, 48)
        if i == 4 and part == 1:
            river_street(sc, t, 0)
            banks(sc, t, 9, n=14, xr=(-9, 9), avoid=(2.4, 1.2, 0))
            V(sc, (2.4, 0.6, -1.75), (0.08, 1.2, 0.08), '#5a3a20', 'plank')
            signboard(sc, (2.4, 1.35, -1.8), 0.9, 0.26, '#2f5a3a', 'BIGGEST RIVER', (1, 0.95, 0.8), 0.22)
            signboard(sc, (2.4, 0.98, -1.8), 0.6, 0.1, '#f4f1ea', 'IN TOWN - EST. 1986', (0.3, 0.2, 0.1), 0.1)
            rocker(sc, CHAIR[0], CHAIR[1], t=t)
            me(sc, (CHAIR[0], 0.2, CHAIR[1]), sit=True, mood='smug', look=(0, 0.1))
            ozzie(sc, OZ, mood='angry', arm=-0.15, arm2=-0.15, hold=0.55)
            for k in range(3):
                vc.duck(sc, (-5 + ((k * 2.2 + t * 0.7) % 9), top, 1.2 + k), 0.45, -math.pi / 2)
            return (sc,) + swoop((3.8, 6.5, -6.5), (2.2, 5.2, -6.0), (0.5, 0.5, 2.0), (0.3, 0.8, 2.2), t, dur, 52, 0.004)
        # ---------------------------------------------------------- 5: Pip's ferry
        if i == 5 and part == 0:
            river_street(sc, t, 0)
            banks(sc, t, 10, n=12, xr=(-9, 9), front=False)
            bz = 2.9 - 1.6 * u
            rowboat(sc, -1.6, yb, bz, t, yaw=math.pi, oars=t * 5)
            pip(sc, (-1.6, seated_in_boat(yb), bz - 0.3), sit=True, yaw=0.0, mood='flat', arm=0.3, arm2=0.3, hold=0.6,
                lid=0.3)
            return (sc,) + cam((-0.6, 2.1, -4.4), (-1.6, 1.0, 2.0), t, dur, 0.12, 0.004, 48)
        if i == 5 and part == 1:
            river_street(sc, t, 0)
            banks(sc, t, 11, n=10, front=False)
            rowboat(sc, -1.6, yb, 0.3, t)
            pip(sc, (-1.6, seated_in_boat(yb), -0.05), sit=True, mood='flat', arm=0.3, arm2=0.3, hold=0.6, lid=0.35)
            a = noob(sc, (-1.6, seated_in_boat(yb), 0.75), 0.78, 0.0, sit=True, mood='angry',
                     talk=0.5 * tk(t, 1, 9), arm=0.1, arm2=1.6 + 0.3 * math.sin(t * 7), look=(0, 0), **NB1)
            if t > 0.2:
                bub(sc, (-1.15, 2.05, 0.9), 'and ANOTHER thing-', 0.0)
            return (sc,) + cam((-1.1, 1.75, -3.5), (-1.6, 1.15, 0.3), t, dur, 0.12, 0.004, 46)
        # ---------------------------------------------------------- 6: night, the porch light (spite)
        if i == 6 and part == 0:
            on = 1.0 if (t * 2.2) % 1.0 < 0.5 else 0.0
            river_street(sc, t, 0, night=True, light_on=on)
            rocker(sc, CHAIR[0], CHAIR[1], t=t)
            me(sc, (CHAIR[0], 0.2, CHAIR[1]), sit=True, mood='angry', look=(0.2, 0.1), arm=-0.15, arm2=-0.15, hold=0.55)
            ozzie(sc, OZ, mood='flat', arm=0.1, arm2=1.3, hold=0.2, look=(0, 0))
            return (sc,) + cam((-2.3, 3.1, -7.2), (0.3, 1.3, 6.0), t, dur, 0.12, 0.003, 46)
        if i == 6 and part == 1:
            on = 1.0 if (t * 2.2) % 1.0 < 0.5 else 0.0
            river_street(sc, t, 0, night=True, light_on=on)
            rocker(sc, CHAIR[0], CHAIR[1], t=t)
            a = me(sc, (CHAIR[0], 0.2, CHAIR[1]), sit=True, mood='angry', lid=0.35, look=(0, 0), arm=-0.15, arm2=-0.15,
                   hold=0.55)
            glow(sc, (CHAIR[0] + 0.2, 1.8, CHAIR[1] + 0.6), 0.5, (1, 0.85, 0.45), 0.25 * on)
            vc.cat(sc, (0.25, 0.73, -2.95), 0.5, math.pi, fur='#ff9a3c', t=t, lid=0.5)
            return (sc,) + cam((-0.35, 2.05, -0.3), (-0.6, 1.9, -2.95), t, dur, 0.15, 0.003, 46)
        # ---------------------------------------------------------- 7: SOLD / rivers are forever
        if i == 7 and part == 0:
            river_street(sc, t, 0, sold='SOLD', van_on=True)
            banks(sc, t, 12, n=8, front=False, avoid=(0, 4.0, 1))
            oz = (0.3 - 0.5 * u, 0.12, 5.9)
            a = ozzie(sc, oz, yaw=0.4, mood='sad', arm=-0.2, arm2=-0.2, hold=0.55, walk=t * 6, swing=0.3, look=(0.2, -0.2))
            cardbox(sc, a)
            return (sc,) + cam((0.6, 2.3, 1.6), (-0.3, 1.5, 6.0), t, dur, 0.12, 0.004, 48)
        if i == 7 and part == 1:
            river_street(sc, t, 0, sold='SOLD', van_on=True)
            rocker(sc, CHAIR[0], CHAIR[1], t=0)
            me(sc, (CHAIR[0] + 0.5, 0.2, -2.45), mood='sad', look=(0.2, 0.3), arm=0.2, arm2=0.2, hold=0.2)
            return (sc,) + cam((-0.2, 2.2, 0.2), (-0.1, 1.95, -2.45), t, dur, 0.15, 0.003, 46)
        # ---------------------------------------------------------- 8: the letter
        if i == 8 and part == 0:
            river_street(sc, t, 0, missing=True)
            rocker(sc, CHAIR[0], CHAIR[1], t=0)
            a = me(sc, (CHAIR[0], 0.2, CHAIR[1]), sit=True, mood='angry', lid=0.3, arm=-0.1, arm2=-0.1, hold=0.7,
                   look=(0, -0.6))
            h = a['head']
            sc.push((h[0], h[1] - 0.95, h[2] + 0.5), rotm(0, -1.1, 0), 1.0)
            V(sc, (0, 0, 0), (0.46, 0.56, 0.03), '#8a5a33', 'plank')
            sc.pop()
            letter(sc, (h[0], h[1] - 0.93, h[2] + 0.53), math.pi, 1.0)
            pencil(sc, (h[0] + 0.1 + 0.04 * math.sin(t * 14), h[1] - 0.82, h[2] + 0.6), 0.6)
            return (sc,) + cam((-0.45, 2.7, -0.2), (-0.55, 1.75, -2.9), t, dur, 0.12, 0.003, 46)
        if i == 8 and part == 1:
            river_street(sc, t, 0)
            rocker(sc, CHAIR[0], CHAIR[1], t=t)
            a = me(sc, (CHAIR[0], 0.2, CHAIR[1]), sit=True, mood='smug', lid=0.2, arm=-0.1, arm2=-0.1, hold=0.95,
                   look=(0.1, 0))
            h = a['head']
            letter(sc, (h[0], h[1] - 0.78, h[2] + 0.5), math.pi, 1.5)
            return (sc,) + cam((-0.45, 2.0, -0.4), (-0.55, 1.8, -2.9), t, dur, 0.12, 0.003, 46)
        # ---------------------------------------------------------- 9-10: found my king
        if i == 9 and part == 0:
            river_street(sc, t, 0)
            banks(sc, t, 13, n=8, front=False)
            rowboat(sc, DOCK_X + 0.95, yb, -0.6, t)
            pip(sc, (DOCK_X + 0.95, seated_in_boat(yb), -0.95), sit=True, yaw=-0.6, mood='flat', arm=0.1, arm2=1.3,
                hold=0.4, lid=0.3)
            a = me(sc, (DOCK_X - 0.1, 0.38, -0.9), yaw=math.pi + 0.7, mood='flat', arm=0.1, arm2=0.1 + 0.3 * u,
                   hold=0.25 + 0.2 * u, look=(0, -0.4))
            letter(sc, (a['hand-1'][0], a['hand-1'][1] + 0.05, a['hand-1'][2]), 1.2, 0.7)
            return (sc,) + cam((-4.4, 2.5, 2.6), (-3.0, 1.6, -0.9), t, dur, 0.12, 0.004, 46)
        if i == 9 and part == 1:
            river_street(sc, t, 0)
            a = me(sc, (DOCK_X - 0.1, 0.38, -0.9), yaw=math.pi + 0.4, mood='shock', arm=0.1, arm2=0.25, hold=1.05,
                   look=(0.2, 0.15))
            kp = held_king(sc, a, 1.7, fwd=(-0.05, 0.45), dy=-0.3)
            sparkle(sc, (kp[0], kp[1] + 0.06, kp[2] + 0.05), t, 7, 0.22, 0.8)
            return (sc,) + cam((-2.8, 2.5, 1.3), (-3.3, 2.25, -0.9), t, dur, 0.15, 0.003, 44)
        if i == 10 and part == 0:
            river_street(sc, t, 0)
            a = me(sc, (DOCK_X - 0.1, 0.38, -0.9), yaw=math.pi + 0.4, mood='shock', arm=0.1, arm2=0.2, hold=0.6,
                   look=(0, -0.6))
            held_king(sc, a, 1.5, fwd=(0.0, 0.4), dy=-0.6)
            return (sc,) + cam((-2.7, 2.4, 1.5), (-3.25, 2.1, -0.9), t, dur, 0.15, 0.003, 46)
        if i == 10 and part == 1:
            river_street(sc, t, 0)
            rowboat(sc, DOCK_X + 0.95, yb, -0.6, t, sign=False)
            pip(sc, (DOCK_X + 0.95, seated_in_boat(yb), -0.95), sit=True, yaw=math.pi - 0.4, mood='flat', pose='facepalm')
            a = me(sc, (DOCK_X - 0.35, 0.38, -1.1), yaw=math.pi + 0.7, mood='sad', arm=0.1, arm2=0.2, hold=0.6,
                   look=(0, -0.5))
            return (sc,) + cam((-1.4, 1.9, 2.4), (-2.6, 1.3, -0.8), t, dur, 0.12, 0.003, 46)
        # ---------------------------------------------------------- 11: the porch light means "your move"
        if i == 11 and part == 0:
            on = 1.0 if (t * 2.0) % 1.0 < 0.55 else 0.0
            river_street(sc, t, 0, night=True, light_on=on)
            ozzie(sc, (OZ[0] + 0.2, OZ[1], OZ[2] + 0.1), yaw=-0.2, mood='smile', arm=0.1, arm2=1.4, hold=0.3,
                  look=(-0.2, 0.1))
            V(sc, (OLIGHT[0] - 0.12, 1.1, OLIGHT[2] - 0.01), (0.08, 0.12, 0.02), '#f4f1ea', 'clean')
            return (sc,) + cam((1.2, 2.4, 3.6), (0.7, 2.15, 6.85), t, dur, 0.15, 0.003, 46)
        if i == 11 and part == 1:
            river_street(sc, t, 0)
            rowboat(sc, DOCK_X + 0.95, yb, -0.6, t, sign=False)
            pip(sc, (DOCK_X + 0.95, seated_in_boat(yb), -0.95), sit=True, yaw=math.pi - 0.4, mood='flat', pose='shrug', lid=0.3,
                talk=speak(t))
            me(sc, (DOCK_X - 0.35, 0.38, -1.1), yaw=math.pi + 0.7, mood='shock', arm=0.1, arm2=0.2, hold=0.6,
               look=(0.3, 0))
            return (sc,) + cam((-1.4, 1.9, 2.4), (-2.5, 1.3, -0.9), t, dur, 0.12, 0.003, 46)
        # ---------------------------------------------------------- 12: I don't ride ferries. I got in.
        if i == 12 and part == 0:
            river_street(sc, t, 0)
            banks(sc, t, 14, n=10, front=False, react='watch')
            rowboat(sc, DOCK_X + 0.95, yb, -0.6, t, sign=False)
            pip(sc, (DOCK_X + 0.95, seated_in_boat(yb), -0.95), sit=True, yaw=math.pi - 0.5, mood='flat', arm=0.3, arm2=0.3,
                hold=0.6, lid=0.3)
            me(sc, (DOCK_X - 0.1, 0.38, -1.2), yaw=math.pi + 0.5, mood='shock', pose='shrug', look=(0.4, -0.2))
            return (sc,) + cam((-1.2, 2.5, 3.0), (-2.9, 1.6, -0.9), t, dur, 0.12, 0.004, 48)
        if i == 12 and part == 1:
            river_street(sc, t, 0)
            banks(sc, t, 15, n=16, xr=(-9, 9), react='point', front=False)
            bz = 0.2 + 1.6 * u
            rowboat(sc, -2.4, yb, bz, t, oars=t * 5)
            pip(sc, (-2.4, seated_in_boat(yb), bz - 0.45), sit=True, yaw=0.0, mood='flat', arm=0.3, arm2=0.3, hold=0.6)
            a = me(sc, (-2.4, seated_in_boat(yb), bz + 0.3), sit=True, yaw=math.pi, mood='flat', arm=0.1, arm2=0.2,
                   hold=0.9, look=(0, 0.1))
            held_king(sc, a, 1.2, fwd=(0.0, 0.4), dy=-0.55)
            if t > 0.3:
                bub(sc, (-5.0, 2.1, 5.0), 'is he in a BOAT?', 0.0)
            return (sc,) + swoop((1.6, 3.2, -4.0), (0.4, 2.6, -3.0), (-2.4, 1.0, 1.2), (-2.4, 1.0, 2.2), t, dur, 50, 0.004)
        # ---------------------------------------------------------- 13: "I had it the whole time."
        if i == 13 and part == 0:
            river_street(sc, t, 0, sold='SOLD')
            banks(sc, t, 16, n=12, xr=(-9, 9), front=False, react='watch', avoid=(-3.3, 1.5, 1))
            bz = 2.2 + 0.5 * ease(u)
            rowboat(sc, -3.3, yb, bz, t, oars=t * 4 * (1 - u), sign=False)
            pip(sc, (-3.3, seated_in_boat(yb), bz - 0.45), sit=True, mood='flat', arm=0.3, arm2=0.3, hold=0.6)
            me(sc, (-3.3, seated_in_boat(yb), bz + 0.3), sit=True, yaw=math.pi, mood='flat', look=(0, 0.2))
            ozzie(sc, (-3.3, 0.38, 4.2), mood='shock', look=(0, -0.2))
            return (sc,) + cam((-1.6, 3.3, -1.8), (-3.3, 1.6, 3.8), t, dur, 0.12, 0.004, 48)
        if i == 13 and part == 1:
            river_street(sc, t, 0, sold='SOLD')
            rowboat(sc, -3.3, yb, 2.7, t, sign=False)
            a = me(sc, (-3.3, seated_in_boat(yb), 3.0), sit=True, yaw=math.pi, mood='sad', arm=0.1, arm2=0.25, hold=1.1,
                   talk=speak(t), look=(0, 0.25))
            held_king(sc, a, 1.6, fwd=(0.0, 0.42), dy=-0.42)
            return (sc,) + cam((-2.6, 2.2, 5.4), (-3.3, 1.75, 3.0), t, dur, 0.15, 0.003, 46)
        # ---------------------------------------------------------- 14: the river drains. "Your move." (held beat)
        if i == 14 and part == 0:
            lv = 1.0 - ease((t - 0.2) / 1.1)
            tp = water_top(lv)
            ybb = max(0.05, tp - 0.05)
            river_street(sc, t, 0, level=lv, sold='SOLD')
            banks(sc, t, 17, n=16, xr=(-9, 9), react='shock', avoid=(-3.3, 1.6, 1))
            rowboat(sc, -3.3, ybb, 2.7, t, sign=False, bob=lv > 0.1)
            pip(sc, (-3.3, seated_in_boat(ybb), 2.25), sit=True, mood='shock', arm=0.4, arm2=0.4)
            me(sc, (-3.3, seated_in_boat(ybb), 3.0), sit=True, yaw=math.pi, mood='shock', look=(0, 0.2))
            ozzie(sc, (-3.3, 0.38, 4.2), mood='shock', look=(0, -0.2))
            return (sc,) + cam((0.8, 2.6, -1.5), (-2.6, 0.9, 2.8), t, dur, 0.12, 0.004, 50)
        if i == 14 and part == 1:
            river_street(sc, t, 0, level=0.0, sold='SOLD')
            banks(sc, t, 18, n=12, xr=(-9, 9), front=False, react='cheer' if t > 1.4 else 'watch', avoid=(-3.3, 1.6, 1))
            rowboat(sc, -3.3, 0.05, 2.7, t, sign=False, bob=False)
            a = ozzie(sc, (-3.3, 0.38, 4.2), mood='smile', talk=speak(t), arm=0.1, arm2=0.6, hold=0.8, look=(0, -0.3))
            me(sc, (-3.3, seated_in_boat(0.05), 3.0), sit=True, yaw=math.pi, mood='smile', look=(0, 0.3))
            if t > 0.25:
                bub(sc, a['top'], 'your move.', 0.1)
            return (sc,) + swoop((-1.6, 2.9, 1.6), (-1.0, 3.1, 0.2), (-3.3, 2.2, 4.2), (-3.3, 1.8, 3.6), t, dur, 46, 0.003)
        # ---------------------------------------------------------- 15: the basement / he's staying
        if i == 15 and part == 0:
            river_street(sc, t, 0, level=0.0, sold='SOLD', stain=True)
            a = ozzie(sc, (-0.9, 0.12, 5.9), mood='shock' if t < 0.3 else 'smile', arm=0.1, arm2=0.3, hold=0.6,
                      talk=0.4 * tk(t, 0, 9), look=(0.3, 0))
            mop(sc, a)
            bucket(sc, -1.7, 0.0, 5.9)
            me(sc, (0.7, 0.12, 5.9), yaw=-0.3, **laugh(t, 1, 0.5))
            for k, (px, pz) in enumerate(((-1.8, 6.4), (0.2, 6.6), (1.6, 6.2))):
                sc.ell((px, 0.012, pz), (0.35, 0.004, 0.22), '#6fa8d8', SMOOTH)
            return (sc,) + cam((-0.1, 2.4, 1.2), (-0.1, 1.5, 6.0), t, dur, 0.12, 0.004, 48)
        if i == 15 and part == 1:
            flip = t > 0.35
            river_street(sc, t, 0, level=0.0, sold='STAYING' if flip else 'SOLD')
            banks(sc, t, 19, n=10, front=False, react='cheer', avoid=(-0.9, 2.2, 1))
            ozzie(sc, (-0.1, 0.12, 6.0), yaw=-0.2, mood='smile', pose='cheer' if flip else 'point', look=(-0.3, 0))
            return (sc,) + cam((-1.7, 2.2, 1.9), (-0.65, 1.5, 6.1), t, dur, 0.12, 0.004, 52)
        # ---------------------------------------------------------- 16: we finished the game
        if i == 16:
            river_street(sc, t, 0, level=0.0, lemon=True, sold='STAYING', missing=False)
            mx, ox = -0.55, 1.15
            if part != 2:
                pip(sc, (2.6, 0.02, 2.2), yaw=0.0, mood='flat', arm=0.1, arm2=0.2, lid=0.3)
            banks(sc, t, 20, n=8, front=False)
            king(sc, (TABLE[0] + 0.04, 0.585, TABLE[1] + 0.04), 1.0)
            zb = TABLE[1] - 0.5
            mx, ox = -0.2, 0.85
            if part == 0:
                me(sc, (mx, 0.2, zb), yaw=math.pi - 0.3, mood='smile', pose='point', look=(0.3, -0.5))
                ozzie(sc, (ox, 0.2, zb), yaw=math.pi + 0.3, mood='smug', arm=-0.15, arm2=-0.15, hold=0.55, look=(-0.3, -0.4))
                return (sc,) + cam((0.35, 2.6, 1.3), (0.35, 1.75, -3.2), t, dur, 0.12, 0.003, 54)
            if part == 1:
                me(sc, (mx, 0.2, zb), yaw=math.pi - 0.3, mood='sad', pose='facepalm')
                ozzie(sc, (ox + 0.1, 0.2, zb), yaw=math.pi + 0.2, mood='smile', pose='cheer')
                return (sc,) + cam((0.45, 2.6, 1.5), (0.45, 1.8, -3.2), t, dur, 0.12, 0.003, 50)
            me(sc, (mx + 0.1, 0.2, zb), yaw=math.pi - 0.7, mood='smug', lid=0.45, pose='point', look=(0.4, 0.1))
            a = ozzie(sc, (ox + 0.15, 0.2, zb), yaw=math.pi + 0.4, mood='shock' if t > 0.7 else 'smile',
                      pose='shrug', look=(-0.3, 0))
            if t > 0.5:
                fy = max(0.24, 1.3 - 8.0 * (t - 0.5) ** 2)
                sc.cyl((ox + 0.15, fy, zb + 0.3), 0.07, 0.018, BLK_K, PLASTIC, round_=0.008, R=rotm(0, t * 6, 0))
            return (sc,) + cam((0.5, 2.6, 1.2), (0.5, 1.8, -3.2), t, dur, 0.15, 0.003, 50)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (1, 0): [('LEFT ON READ', 0.5, 0.4, 0.6, 9, (0.4, 0.75, 1.0), 110, -0.06)],
    (2, 1): [('+1000 AURA', 0.5, 0.25, 0.1, 9, (0.78, 0.5, 1.0), 120, 0.06)],
    (4, 0): [('1986', 0.72, 0.24, 0.2, 9, (1.0, 0.85, 0.3), 140, 0.1)],
    (7, 1): [('FOREVER', 0.5, 0.24, 0.15, 9, (0.4, 0.75, 1.0), 130, -0.06)],
    (10, 1): [('L', 0.75, 0.26, 0.2, 9, (1.0, 0.3, 0.3), 260, 0.12)],
    (11, 1): [('YOUR MOVE, UNC', 0.5, 0.24, 0.5, 9, (1.0, 0.85, 0.3), 100, -0.05)],
    (14, 1): [('HEART', 0.5, 0.2, 2.3, 9, (1.0, 0.35, 0.5), 110, 0.0)],
    (15, 1): [('W', 0.75, 0.26, 0.4, 9, (0.3, 0.95, 0.5), 260, -0.1)],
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
