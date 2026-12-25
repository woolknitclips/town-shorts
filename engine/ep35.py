# STORY SPINE (episode 031, mood: EXCITING) -- category: TIME (every sorry rewinds the whole town one minute)
# RULE: in this town, every time you say sorry, the whole town rewinds one minute.
#   Ripples: the mayor apologised mid-speech in 2019 and keeps apologising, so the speech is still going (day 2,555);
#   the Sorry Board in the plaza ranks everyone; spilled parcels jump back into your arms.
# HERO: Tess, 16, the fastest go-kart racer in town. WANT: win the Christmas Grand Prix. FLAW: pride - she never says
#   sorry, only "my bad" (which doesn't count; Sorry Board: zero, she calls it aura).
# STAKES: Bo, her old co-pilot and best friend - last year she crashed their two-seater and blamed him; he quit and now
#   races alone in a bathtub he built. If nothing changes she wins alone and keeps losing him.
# THE TURN (lines 7-10): at the last turn she cuts Bo off (old habits); his bathtub hits the hay and comes apart. One
#   foot from the finish she tries "my bad" - nothing. A real sorry would rewind the whole town one minute: her win too.
# THE CHOICE (11): she stops one foot from the line, turns around and says "Sorry, Bo. For last year too." - it costs
#   her the win she was a foot from (held beat as the town rewinds).
# CHANGE: second time through she waves Bo onto the inside line; they tie and hold the trophy together; she apologises
#   for everything now (even to dogs).
# PLANTS: (1) "my bad" (line 2) -> fails at the finish (9) -> the real sorry (11). (2) the trophy has two handles (5) ->
#   a tie, good thing it has two handles (14). (3) the mayor's never-ending speech (1) -> karts race past it (6) -> the
#   rewind un-eats his hot dog (12). Button: so many sorries that it's day six of Christmas (callback to the rule).
# THEME (never said): a win you take alone isn't worth keeping.
# SETUP/JOKE: 0 S, 1 J, 2 J (my bad), 3 S (plant), 4 J (bathtub), 5 J (two handles), 6 J (car wash, the speech),
#   7 J (old habits), 8 J (tub was not), 9 TURN + J (nothing), 10 TURN (chat), 11 CHOICE + held beat, 12 J (un-ate),
#   13 change + payoff, 14 J callback, 15 J button.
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

OUT = 'ep35'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time you say sorry, the whole town rewinds one minute.',
         "The mayor's 2019 speech is still going.",
         'Tess, fastest kart in town, never says sorry. Just "my bad."',
         'Last year she crashed their kart and blamed Bo.',
         'Now Bo races alone. In a bathtub.',
         'The Christmas Grand Prix trophy has two handles.',
         "Go. Tess locked in. Car wash. The mayor's speech.",
         'Last turn. She cut Bo off. Old habits.',
         'Bo hit the hay bales. Bo was fine. The tub was not.',
         'At the finish, Tess said "my bad." Nothing.',
         'Chat, a real sorry would rewind her win too.',
         'She turned around. "Sorry, Bo. For last year too."',
         'One minute back. The tub rebuilt. The mayor un-ate a hot dog.',
         'This time she gave Bo the inside line. A tie.',
         'Good thing the trophy has two handles.',
         "She says sorry constantly now. It's day six of Christmas."]
N = len(LINES)
SPLIT = {0: 8, 1: 4, 2: (5, 8), 3: 6, 4: 4, 5: 4, 6: (1, 4, 6), 7: (2, 6), 8: (5, 8), 9: 7, 10: 5, 11: 3,
         12: (3, 6), 13: (4, 8), 14: 5, 15: 5}   # index = first word of the next part




def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.07) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.3) * FPS) / FPS
PAUSE = {11: 0.8}                     # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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
TESS = dict(skin='#c98a5c', shirt='#ffffff', jacket='#e8322b', stripes='#ffffff', pants='#1c1c1e', hat='cap',
            hatcol='#1c1c1e', hair='#3b2414')
BO = dict(skin='#f2c9a8', shirt='#ffd23f', pants='#1f4fa8', hat='beanie', hatcol='#2ecc71', hair='#c94d1a', glasses=True)
MAYOR = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#1c1c1e', pants='#1c1c1e', hat='tophat', hatcol='#1c1c1e', hair='#9a9a9a')
REF = dict(skin='#8a5a3a', shirt='#ffffff', stripes='#111111', pants='#111111', hat='cap', hatcol='#ffffff', hair='#1a1410')
MAIL = dict(skin='#e9b98f', shirt='#3a6fb0', pants='#2b3f5c', hat='cap', hatcol='#3a6fb0', hair='#6b4226')
PJ_COLS = ['#9fc5e8', '#ffd6e0', '#c8f0c0', '#fff1a8', '#d9c7f0', '#ffcf9f']
RED, TUB = '#e8322b', '#f7f7f4'
VS = vc.VOX_SCALE
FIN = 6.0                     # finish line x
TURN_X = -3.0                 # the last turn (hay chicane)
PILE = (-0.9, 0.55)           # the hay pile Bo hits (x, z)
ZT, ZB = -0.75, 0.3           # Tess's lane / Bo's (inside) lane


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, k):
    return tuple(np.array(a, float) * (1 - k) + np.array(b, float) * k)


def pj(rng):
    c = PJ_COLS[rng.integers(len(PJ_COLS))]
    p = rperson(rng)
    p.update(shirt=c, pants=c, stripes='#ffffff', jacket=None)
    if p['hat'] == 'cap':
        p['hat'] = 'beanie'
    return p


# ---------------------------------------------------------------- props
def wheel(sc, p, r=0.22, spin=0.0, R=None):
    R0 = rotm(0, 0, math.pi / 2) if R is None else R
    sc.cyl(p, r, 0.09, '#1c1c1e', SMOOTH, round_=0.03, R=R0)
    sc.cyl(p, r * 0.45, 0.1, '#c8c8d0', SMOOTH, round_=0.01, R=R0)


def kart(sc, x, z, t, col=RED, num='7', yaw=-math.pi / 2, drv=None, dkw=None, s=0.82, roll=0.0, pitch=0.0, wide=False,
         drv2=None, dkw2=None, y=0.0):
    """go-kart, local forward = -z (yaw=-pi/2 drives toward +x). Driver sits in it (sit=True)."""
    sc.push((x, y, z), rotm(yaw, pitch, roll), 1.0)
    w = 1.35 if wide else 0.95
    V(sc, (0, 0.28, 0), (w, 0.16, 1.9), col, 'clean')                                  # chassis
    V(sc, (0, 0.38, -0.92), (w * 0.82, 0.22, 0.34), col, 'clean')                     # nose
    V(sc, (0, 0.3, -1.12), (w + 0.15, 0.08, 0.16), '#1c1c22', 'clean')                # bumper
    V(sc, (0, 0.4, -0.75), (w * 0.4, 0.05, 0.3), '#ffffff', 'clean')                  # racing stripe
    V(sc, (0, 0.66, 0.6), (w * 0.75, 0.55, 0.12), '#1c1c22', 'clean')                 # seat back
    V(sc, (0, 1.0, 0.88), (w + 0.1, 0.06, 0.3), col, 'clean')                         # rear wing
    for sx in (-0.38, 0.38):
        V(sc, (sx * w / 0.95, 0.75, 0.88), (0.05, 0.45, 0.05), '#1c1c22', 'metal')
    for sx in (-1, 1):
        for sz in (-0.68, 0.68):
            wheel(sc, (sx * (w / 2 + 0.12), 0.22, sz))
    sc.cap((0, 0.42, -0.62), (0, 0.78, -0.35), 0.025, '#2a2a30', mat=SMOOTH)          # steering column
    sc.cyl((0, 0.8, -0.33), 0.15, 0.02, '#1c1c22', SMOOTH, round_=0.01, R=rotm(0, -0.9, 0))
    label(sc, sc._w((w / 2 + 0.02, 0.32, 0.0)), num, 0.26, (1, 1, 1))
    for k, (d, dk) in enumerate(((drv, dkw), (drv2, dkw2))):
        if d is None:
            continue
        kw = dict(d); kw.update(dict(arm=0.12, hold=0.55, mood='smile'))
        kw.update(dk or {})
        xo = 0.0 if not wide else (-0.33 if k == 0 else 0.33)
        noob(sc, (xo, 0.46 - 0.92 * s, 0.28), s, 0.0, sit=True, **kw)
    sc.pop()


def rubber_duck(sc, p, s=1.0, R=None):
    sc.push(p, R, s)
    sc.ell((0, 0.08, 0), (0.12, 0.09, 0.15), '#ffd23f', SMOOTH)
    sc.ell((0, 0.2, -0.07), (0.075, 0.075, 0.075), '#ffd23f', SMOOTH)
    sc.ell((0, 0.19, -0.15), (0.04, 0.02, 0.04), '#ff8c1a', SMOOTH)
    for sx in (-1, 1):
        sc.ell((sx * 0.04, 0.23, -0.13), (0.012, 0.016, 0.01), '#141416', SMOOTH)
    sc.pop()


def tub_kart(sc, x, z, t, yaw=-math.pi / 2, drv=True, dkw=None, brk=0.0, s=0.8, roll=0.0):
    """Bo's bathtub on wheels. brk 0..1 = came apart (pieces fly to their crash spots; the rewind runs it backward)."""
    k = ease(brk)
    sc.push((x, 0.0, z), rotm(yaw, 0, roll), 1.0)
    tc = lerp((0, 0.55, 0), (0.25, 0.5, -1.1), k)
    TR = rotm(0.5 * k, 0.0, math.pi * 0.92 * k)
    sc.push(tc, TR, 1.0)
    sc.box((0, 0, 0), (0.5, 0.3, 0.92), TUB, SMOOTH, round_=0.22)                       # the tub
    sc.box((0, 0.27, 0), (0.42, 0.04, 0.82), '#bfe0ee', SMOOTH, round_=0.15)            # inside / water line
    sc.box((0, 0.3, 0), (0.52, 0.03, 0.94), '#ffffff', SMOOTH, round_=0.03)             # rim
    sc.cap((0, 0.3, 0.8), (0, 0.55, 0.8), 0.03, '#c8c8d0', mat=SMOOTH)                  # tap
    sc.cap((0, 0.55, 0.8), (0, 0.52, 0.62), 0.03, '#c8c8d0', mat=SMOOTH)
    for sx in (-0.12, 0.12):
        sc.ell((sx, 0.42, 0.8), (0.045, 0.03, 0.045), '#e8322b' if sx < 0 else '#2f7fd6', SMOOTH)
    label(sc, sc._w((0.51, 0.02, 0.0)), '2', 0.26, (0.1, 0.35, 0.8))
    sc.pop()
    for j, (sx, sz) in enumerate(((-1, -0.62), (1, -0.62), (-1, 0.62), (1, 0.62))):     # wheels roll away
        p0 = (sx * 0.58, 0.2, sz)
        p1 = (sx * (0.9 + 0.7 * (j % 2)) + 0.3 * j, 0.2, sz - 1.4 - 0.6 * (j % 3))
        wheel(sc, lerp(p0, p1, k), 0.2, R=rotm(0.9 * k * (j + 1), 0, math.pi / 2))
    sc.push(lerp((0, 0.95, -0.48), (-0.8, 0.1, -0.4), k), rotm(0, -0.9 + 1.5 * k, 0), 1.0)   # steering wheel on a stick
    sc.cyl((0, 0, 0), 0.15, 0.02, '#1c1c22', SMOOTH, round_=0.01)
    sc.pop()
    if k < 0.98:
        sc.cap((0, 0.6, -0.5), lerp((0, 0.6, -0.5), (0, 0.95, -0.48), 1 - k), 0.025, '#2a2a30', mat=SMOOTH)
    rubber_duck(sc, lerp((0.3, 0.85, -0.7), (-0.9, 0.0, -1.9), k), 1.0, rotm(math.pi * 2 * k, 0, 0))
    if drv:
        kw = dict(BO); kw.update(dict(arm=0.12, hold=0.55, mood='smile')); kw.update(dkw or {})
        noob(sc, (0, 0.6 - 0.92 * s, 0.2), s, 0.0, sit=True, **kw)
    sc.pop()


def hay(sc, x, z, yaw=0.0, y=0.25):
    V(sc, (x, y, z), (1.0, 0.5, 0.6), '#e3c25a', 'plank', R=rotm(yaw, 0, 0))
    for o in (-0.28, 0.28):
        c = np.array([x, y, z]) + rotm(yaw, 0, 0) @ np.array([o, 0, 0])
        V(sc, tuple(c), (0.05, 0.52, 0.62), '#b08a3a', R=rotm(yaw, 0, 0))


def hay_pile(sc, x, z, burst=0.0, seed=4):
    rng = np.random.default_rng(seed)
    spots = [(-0.55, 0, 0.25, 0), (0.55, 0, 0.25, 0.1), (0, 0.45, 0.25, -0.1), (0, 0, 0.75, 0.05), (-0.5, 0.45, 0.75, 0.2)]
    for k, (dx, dz, y, yw) in enumerate(spots):
        b = ease(burst)
        off = np.array([rng.uniform(-1.2, 1.2), rng.uniform(0.2, 0.6), rng.uniform(-0.4, 1.0)]) * b
        hay(sc, x + dx + off[0], z + dz + off[2], yw + b * rng.uniform(-1, 1), y + off[1] * (1 - b) * 0 + (0 if y < 0.5 else -0.5 * b))
    if burst > 0:
        for k in range(26):                                                             # loose straw
            a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0.3, 1.6) * ease(burst)
            V(sc, (x + r * math.cos(a), 0.05 + rng.uniform(0, 1.4) * math.sin(math.pi * min(1, burst)) + 0.02, z + r * math.sin(a) * 0.7),
              (0.22, 0.03, 0.03), '#f0d070', R=rotm(rng.uniform(0, 3), 0, rng.uniform(-1, 1)))


def flag(sc, h, t, col='#2ecc71'):
    sc.cap(h, (h[0], h[1] + 0.9, h[2]), 0.02, '#2a2a30', mat=SMOOTH)
    for j in range(4):
        w = 0.08 * math.sin(t * 12 + j)
        V(sc, (h[0] + 0.12 + 0.12 * j, h[1] + 0.75, h[2] + w), (0.12, 0.3, 0.02), col)


def trophy(sc, p, s=1.0, t=0.0):
    x, y, z = p
    V(sc, (x, y + 0.1 * s, z), (0.4 * s, 0.2 * s, 0.4 * s), '#5a3520')
    sc.cap((x, y + 0.2 * s, z), (x, y + 0.45 * s, z), 0.06 * s, '#f4c430', mat=SMOOTH)
    sc.cap((x, y + 0.5 * s, z), (x, y + 0.9 * s, z), 0.13 * s, '#f4c430', 0.27 * s, mat=SMOOTH)
    for sx in (-1, 1):
        sc.cap((x + sx * 0.22 * s, y + 0.86 * s, z), (x + sx * 0.46 * s, y + 0.74 * s, z), 0.04 * s, '#f4c430', mat=SMOOTH)
        sc.cap((x + sx * 0.46 * s, y + 0.74 * s, z), (x + sx * 0.16 * s, y + 0.5 * s, z), 0.04 * s, '#f4c430', mat=SMOOTH)
    sparkle(sc, (x, y + 0.75 * s, z - 0.3), t, 6, 0.55 * s, 1.2)


def hotdog(sc, p, k=1.0, R=None):
    """k = how much hot dog is left (the rewind grows it back)."""
    if k <= 0.02:
        return
    sc.push(p, R, 1.0)
    L = 0.2 * k
    sc.cap((-L, 0, 0), (L, 0, 0), 0.055, '#e3a85a', mat=SMOOTH)
    sc.cap((-L - 0.04, 0.035, 0), (L + 0.04, 0.035, 0), 0.03, '#b8432e', mat=SMOOTH)
    sc.cap((-L * 0.8, 0.068, -0.005), (L * 0.8, 0.068, -0.005), 0.008, '#ffd23f', mat=SMOOTH)
    sc.pop()


def wrench(sc, h, R=None):
    sc.push(h, R, 1.0)
    V(sc, (0, -0.12, 0), (0.05, 0.36, 0.03), '#b0b0b8', 'metal')
    V(sc, (0, -0.32, 0), (0.12, 0.08, 0.03), '#b0b0b8', 'metal')
    sc.pop()


def parcel(sc, p, s=1.0, R=None, col='#c89a5a'):
    V(sc, p, (0.36 * s, 0.28 * s, 0.3 * s), col, R=R)
    V(sc, p, (0.37 * s, 0.05 * s, 0.31 * s), '#e8d8a0', R=R)


def clock_face(sc, c, r, hh, mm, R=None):
    x, cy, zf = c
    RR = rotm(0, math.pi / 2, 0)
    sc.cyl((x, cy, zf), r * 1.12, 0.05, '#7a3b2e', SMOOTH, R=RR); sc.cyl((x, cy, zf - 0.05), r, 0.03, '#fffdf2', SMOOTH, R=RR)
    for k in range(12):
        a = k / 12 * 2 * math.pi
        V(sc, (x + 0.84 * r * math.sin(a), cy + 0.84 * r * math.cos(a), zf - 0.1), (0.07 * r, 0.16 * r, 0.02), '#2a2a30', R=rotm(0, 0, -a))
    for a, L, w, col in (((hh % 12 + mm / 60) / 12 * 2 * math.pi, 0.5, 0.06, '#2a2a30'), (mm / 60 * 2 * math.pi, 0.8, 0.045, '#e8322b')):
        sc.cap((x, cy, zf - 0.13), (x + L * r * math.sin(a), cy + L * r * math.cos(a), zf - 0.13), w * r, col, mat=SMOOTH)


def clock_tower(sc, x, z, t, hh, mm, y=3.6, s=0.75):
    V(sc, (x, y / 2, z), (2.4 * s, y, 2.0 * s), '#d8b48a', 'brick', '#c49a70'); V(sc, (x, y + 1.3 * s, z), (2.8 * s, 2.9 * s, 2.3 * s), '#e8c8a0')
    V(sc, (x, y + 2.85 * s, z), (3.2 * s, 0.25 * s, 2.7 * s), '#7a3b2e')
    sc.cap((x, y + 2.95 * s, z), (x, y + 4.4 * s, z), 1.5 * s, '#7a3b2e', 0.05, mat=SMOOTH)
    clock_face(sc, (x, y + 1.4 * s, z - 1.18 * s), 1.05 * s, hh, mm)
    wreath(sc, (x, y + 0.3 * s, z - 1.02 * s), 1.4 * s)


def scoreboard(sc, c, rows, hw=1.6, hh=1.0, title='SORRY BOARD', tcol=(1.0, 0.86, 0.3), hl=None):
    x, y, z = c
    for sx in (-1, 1):
        V(sc, (x + sx * (hw - 0.2), y / 2, z + 0.1), (0.12, y, 0.12), '#3a3a42', 'metal')
    sc.box((x, y, z + 0.06), (hw + 0.1, hh + 0.1, 0.06), '#3a3a42', SMOOTH, round_=0.03)
    sc.box((x, y, z), (hw, hh, 0.02), '#121418', SMOOTH, round_=0.01)
    label(sc, (x, y + hh * 0.7, z - 0.04), title, hh * 0.22, tcol)
    n = len(rows)
    for k, (name, val, col) in enumerate(rows):
        yy = y + hh * 0.28 - k * (hh * 1.2 / max(n, 1))
        if hl == k:
            sc.box((x, yy, z - 0.025), (hw * 0.95, hh * 0.15, 0.004), '#4a1418', SMOOTH, round_=0.01)
        label(sc, (x - hw * 0.45, yy, z - 0.04), name, hh * 0.18, (0.9, 0.9, 0.92))
        label(sc, (x + hw * 0.5, yy, z - 0.04), val, hh * 0.2, col)


SORRY_ROWS = [('THE MAYOR', '9,140', (0.4, 1.0, 0.5)), ('GRANNY JO', '1,203', (0.4, 1.0, 0.5)), ('TESS', '0', (1.0, 0.35, 0.35))]


def xmas_lights(sc, x0, x1, y, z, t, n=12, sag=0.12):
    cols = ['#ff4d4d', '#ffd23f', '#4dff88', '#4da6ff']
    for k in range(n):
        u = k / (n - 1)
        x = x0 + (x1 - x0) * u
        yy = y - sag * math.sin(math.pi * ((u * 3) % 1))
        on = 1.0 if (t * 2 + k) % 3 > 0.4 else 0.6
        sc.ell((x, yy, z), (0.04 * on + 0.01, 0.05, 0.04), cols[k % 4], yarn3d.EMIT)


def wreath(sc, p, s=1.0):
    for k in range(10):
        a = k / 10 * 2 * math.pi
        sc.ell((p[0] + 0.2 * s * math.cos(a), p[1] + 0.2 * s * math.sin(a), p[2]), (0.08 * s, 0.08 * s, 0.05 * s), '#2a7a34', SMOOTH)
    sc.box((p[0], p[1] - 0.2 * s, p[2] - 0.05), (0.07 * s, 0.05 * s, 0.02), '#e8322b', SMOOTH, round_=0.01)


def xmas_tree(sc, p, t, s=1.0):
    sc.push(p, None, s)
    V(sc, (0, 0.15, 0), (0.2, 0.3, 0.2), '#5a3a20', 'plank')
    for j, (w, y) in enumerate(((1.1, 0.6), (0.85, 1.1), (0.6, 1.55), (0.35, 1.95))):
        V(sc, (0, y, 0), (w, 0.5, w), '#2a7a34', 'fur')
        for k in range(5):
            a = k / 5 * 2 * math.pi + j
            sc.ell((w / 2 * math.cos(a), y - 0.1, w / 2 * math.sin(a) - 0.02), (0.045, 0.045, 0.045),
                   ['#ff4d4d', '#ffd23f', '#4da6ff', '#ff8fd1'][(k + j) % 4], yarn3d.EMIT)
    sc.ell((0, 2.3, 0), (0.1, 0.1, 0.05), '#ffd23f', yarn3d.EMIT)
    sc.pop()


def present(sc, p, s=1.0, col='#e8322b', rib='#ffd23f', R=None):
    V(sc, p, (0.4 * s, 0.32 * s, 0.4 * s), col, R=R)
    V(sc, p, (0.42 * s, 0.33 * s, 0.07 * s), rib, R=R)
    V(sc, p, (0.07 * s, 0.33 * s, 0.42 * s), rib, R=R)


def speed_lines(sc, t, c, n=14, seed=0, dirn=(-1, 0, 0), span=6.0):
    rng = np.random.default_rng(seed)
    d = np.array(dirn, float)
    for k in range(n):
        off = np.array([0.0, rng.uniform(0.2, 2.2), rng.uniform(-1.6, 1.6)])
        a = (t * 3.0 + rng.uniform(0, 1)) % 1.0
        p = np.array(c, float) + off + d * (span * (0.5 - a))
        q = p + d * 0.9
        sc.cap(tuple(p), tuple(q), 0.012, '#ffffff', mat=yarn3d.EMIT)


def podium(sc, x, z, t, banner='SPEECH: DAY 2,555'):
    V(sc, (x, 0.55, z), (0.9, 1.1, 0.6), '#7a4a2a', 'plank')
    V(sc, (x, 1.12, z - 0.05), (1.0, 0.06, 0.7), '#5a3418', 'plank')
    V(sc, (x, 0.7, z - 0.31), (0.5, 0.36, 0.02), '#f5c518')
    V(sc, (x + 0.1, 1.35, z - 0.25), (0.03, 0.45, 0.03), '#2a2a30', 'metal', R=rotm(0, -0.4, 0))
    sc.ell((x + 0.1, 1.58, z - 0.36), (0.06, 0.06, 0.06), '#3a3a40', SMOOTH)
    signboard(sc, (x, 3.3, z + 1.6), 1.9, 0.32, '#1c3a6e', banner, (1, 0.9, 0.4), 0.3)
    for sx in (-1.85, 1.85):
        V(sc, (x + sx, 1.6, z + 1.62), (0.08, 3.2, 0.08), '#2a2a30', 'metal')


def mayor_at_podium(sc, x, z, t, talk=0.0, dog_k=None, mood='smile', pose=None, look=(0, 0.1)):
    podium(sc, x, z, t)
    a = noob(sc, (x, 0.0, z + 0.55), 0.95, 0.0, mood=mood, talk=talk, arm=0.2, arm2=0.9 + 0.3 * math.sin(t * 3), look=look,
             pose=pose, **MAYOR)
    for k in range(2):                                                                  # a bird nesting on the hat
        bird(sc, x - 0.08 + 0.16 * k, a['top'][1] + 0.12, z + 0.55, t, k)
    if dog_k is not None:
        hd = a['head']
        hotdog(sc, (hd[0] + 0.12, hd[1] - 0.12, hd[2] - 0.34), dog_k * 1.3, rotm(0.2, 0, 0.25))
    return a


def sleepy_audience(sc, t, seed, x0, z0, n=6, wake=False):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x = x0 + (k % 3) * 1.45 - 1.45
        z = z0 - (k // 3) * 1.2
        p = rperson(rng)
        if wake and k == 1:
            noob(sc, (x, 0.0, z), 0.8, math.pi, mood='shock', arm=0.2, look=(0.6, 0.2), **p)
        else:
            noob(sc, (x, 0.0, z), 0.8, math.pi + 0.2 * math.sin(k), mood='flat', lid=0.85, arm=0.05, look=(0, -0.5), **p)
        sc.box((x, 0.25, z + 0.25), (0.3, 0.25, 0.25), '#8a5a33', SMOOTH, round_=0.02)        # folding chair


def bleachers(sc, t, seed, x0=-7.0, x1=7.0, z0=4.9, rows=3, react='cheer', avoid=None, sign='CHRISTMAS GRAND PRIX'):
    rng = np.random.default_rng(seed)
    for r in range(rows):
        y, z = 0.25 + 0.5 * r, z0 + 0.75 * r
        V(sc, (0.5 * (x0 + x1), y - 0.12, z), (x1 - x0 + 1.0, 0.25 + 0.5 * r * 2, 0.75), ['#e8e8ea', '#e8322b', '#e8e8ea'][r % 3], 'plank')
        for k, x in enumerate(np.arange(x0 + 0.4 + 0.5 * (r % 2), x1, 1.25)):
            if avoid is not None and abs(x - avoid[0]) < avoid[1]:
                continue
            p = rperson(rng)
            kk = k + 5 * r
            if react == 'cheer':
                noob(sc, (x, y + 0.13, z), 0.78, 0.0, mood=['smile', 'shock', 'smile'][kk % 3], pose='cheer' if kk % 3 else None,
                     arm=0.2, arm2=2.2 + 0.4 * math.sin(t * 9 + kk), look=(0.5 * math.sin(kk), 0.2), **p)
            elif react == 'shock':
                noob(sc, (x, y + 0.13, z), 0.78, 0.0, mood='shock', arm=0.3, arm2=0.3, look=(-0.4, 0.1), **p)
            else:
                noob(sc, (x, y + 0.13, z), 0.78, 0.0, mood='flat', arm=0.1, look=(0.6, 0), **p)
            if kk % 5 == 2:
                vc.dog(sc, (x + 0.55, y + 0.13 + abs(math.sin(t * 8 + kk)) * 0.12 * (react == 'cheer'), z - 0.2), 0.45, 0.0,
                       fur=['#c98a4b', '#f2f2f2', '#3b2a20'][kk % 3], t=t)
    if sign:
        signboard(sc, (0.5 * (x0 + x1), 0.25 + 0.5 * rows + 1.1, z0 + 0.75 * rows), 2.9, 0.4, '#c0392b', sign, (1, 0.95, 0.4), 0.46)


def race_street(sc, t, seed, react='cheer', finish=True, start=False, chicane=True, pile=True, pile_burst=0.0, bx=(-7.0, 9.0),
                crowd_n=10, walking=True, avoid=None):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=False, kids=False, benches=False)
    sc.p = [q for q in sc.p if not (2.6 < q[4][2] < 4.15 and q[4][1] > 0.14)]          # clear the tree lawn for the stands
    sc.p = [q for q in sc.p if not (abs(abs(q[4][0]) - 6.5) < 0.6 and -2.95 < q[4][2] < -2.15 and q[4][1] > 0.02)]   # front lamps
    bleachers(sc, t, seed + 1, bx[0], bx[1], react=react, avoid=avoid)
    crowd(sc, t if walking else 0.0, seed + 2, n=crowd_n, xr=(-9, 11), pets=0.6, near=1.0, far=4.6, walking=walking,
          mood='shock' if react == 'shock' else None, cheer=react == 'cheer')
    for x in np.arange(-13, 14, 1.1):                                                   # hay along the far curb
        hay(sc, x, 3.1, 0.0, 0.2)
    for k, x in enumerate(np.arange(-12, 13, 4.0)):
        xmas_tree(sc, (x + 1.0, 0.12, BACK_Z + 0.05), t, 0.8)
        lamp_y = 2.6
        xmas_lights(sc, x - 1.0, x + 3.0, lamp_y, 3.55, t, 10)
    if finish:
        for k, z in enumerate(np.arange(-0.95, 3.4, 0.3)):                              # checkered finish line
            for j in range(2):
                V(sc, (FIN + 0.15 * j, 0.025, z), (0.15, 0.01, 0.3), '#111111' if (k + j) % 2 else '#ffffff')
        for z in (-1.5, 3.55):
            V(sc, (FIN, 1.6, z), (0.12, 3.2, 0.12), '#ffffff', 'clean')
        V(sc, (FIN, 3.25, 1.0), (0.14, 0.5, 5.2), '#111111', 'clean')
        label(sc, (FIN - 0.1, 3.25, -1.0), 'FINISH', 0.32, (1, 1, 1))
    if start:
        for k, z in enumerate(np.arange(-0.95, 0.8, 0.3)):
            V(sc, (-8.0, 0.025, z), (0.08, 0.01, 0.3), '#ffffff')
    if chicane:
        for z in (-0.95, -0.35):                                                        # outside wall of the last turn
            hay(sc, TURN_X - 1.6, z, 0.3, 0.25)
        if pile:
            hay_pile(sc, PILE[0], PILE[1], pile_burst)
        signboard(sc, (TURN_X - 1.6, 1.0, -1.25), 0.6, 0.15, '#ffd23f', 'LAST TURN', (0.1, 0.1, 0.1), 0.17)


def plaza(sc, t, seed, hh=9, mm=30, board=True, crowd_rev=False, tree=True, pajamas=False, n=12):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=False, kids=True, benches=True)
    clock_tower(sc, -4.2, 5.6, t, hh, mm)
    if tree:
        xmas_tree(sc, (3.4, 0.0, 4.4), t, 1.5)
        rng = np.random.default_rng(seed)
        for k in range(5):
            present(sc, (3.0 + 0.3 * k, 0.17, 3.6 + 0.2 * (k % 2)), 0.8, ['#e8322b', '#2f7fd6', '#2ecc71', '#ff8fd1', '#ffd23f'][k],
                    R=rotm(rng.uniform(-0.5, 0.5), 0, 0))
    if board:
        scoreboard(sc, (0.4, 2.3, 4.9), SORRY_ROWS, hl=2)
    if pajamas:
        rng = np.random.default_rng(seed + 7)
        for k in range(n):
            x = -8 + (k * 1.6 + 0.4 * (k % 2)) % 16
            z = [BACK_Z, 2.2, 0.0][k % 3]
            if abs(x) < 2.2 and z < 1:
                continue
            noob(sc, (x, 0.12 if z == BACK_Z else 0.03, z), 0.8, 0.3 * math.sin(k), mood='smile', walk=t * 6 + k, swing=0.6,
                 arm=0.1, look=(0.3 * math.sin(k), 0.2), **pj(rng))
    else:
        tt = -t if crowd_rev else t
        crowd(sc, tt, seed + 3, n=n, xr=(-8, 8), pets=0.6, near=1.0, far=4.6)


def garage(sc, t):
    room(sc, '#b8bcc4', '#7a7e86')
    signboard(sc, (0.0, 3.3, 2.86), 1.2, 0.27, '#2ecc71', "BO'S GARAGE", (1, 1, 1), 0.32)
    V(sc, (-1.9, 2.1, 2.86), (2.0, 1.2, 0.04), '#c8a46a', 'plank')            # pegboard
    for k, (x, y) in enumerate(((-2.5, 2.3), (-2.1, 2.0), (-1.6, 2.35), (-1.3, 1.9))):
        V(sc, (x, y, 2.82), (0.08, 0.45, 0.04), ['#e8322b', '#2a2a30', '#2f7fd6', '#2a2a30'][k], 'metal')
    V(sc, (2.3, 0.5, 2.3), (1.6, 1.0, 0.8), '#6b4226', 'plank')               # workbench
    V(sc, (2.3, 1.02, 2.3), (1.7, 0.06, 0.9), '#8a5a33', 'plank')
    for k in range(3):
        wheel(sc, (1.8 + 0.5 * k, 1.27, 2.3), 0.2)
    sc.box((-2.6, 0.6, 2.2), (0.4, 0.6, 0.3), '#2f7fd6', SMOOTH, round_=0.03)  # bins
    V(sc, (1.6, 2.3, 2.86), (1.4, 0.9, 0.04), '#f4f2ec')                       # old photo: the two of them, last year
    V(sc, (1.6, 2.3, 2.83), (1.25, 0.75, 0.02), '#9fc5e8', 'clean')
    label(sc, (1.6, 2.0, 2.8), 'TEAM T+B', 0.12, (0.2, 0.2, 0.25))
    vc.cat(sc, (-2.6, 1.2, 2.2), 0.6, 0.4, fur='#555555', t=t, lid=0.4)


def carwash(sc, t):
    room(sc, '#7fd0e8', '#8a97a5', 3.4, 3.0)
    for k in range(6):
        V(sc, (-2.9 + 1.16 * k, 2.2, 2.85), (0.5, 4.2, 0.04), '#ffffff' if k % 2 else '#4fb0d8')
    signboard(sc, (0.0, 3.95, 2.8), 1.7, 0.3, '#ff5a3c', 'CAR WASH', (1, 1, 1), 0.38)
    for x, c in ((-2.6, '#ff4d6d'), (2.7, '#2f7fd6')):                          # spinning brushes
        sc.cyl((x, 1.4, 1.2), 0.42, 1.4, c, SMOOTH, round_=0.05)
        for k in range(10):
            a = k / 10 * 2 * math.pi + t * 9
            sc.cap((x + 0.55 * math.cos(a), 0.1, 1.2 + 0.55 * math.sin(a)), (x + 0.55 * math.cos(a), 2.7, 1.2 + 0.55 * math.sin(a)), 0.07, vc.shade(c, 1.15), mat=SMOOTH)
    rng = np.random.default_rng(5)
    for k in range(30):                                                         # foam
        x, z = rng.uniform(-3, 3), rng.uniform(1.4, 2.7)
        r = rng.uniform(0.12, 0.3)
        sc.ell((x, r * 0.5, z), (r, r * 0.8, r), '#ffffff', SMOOTH)
    for k in range(18):                                                         # bubbles
        x, z, ph = rng.uniform(-2.5, 2.5), rng.uniform(-0.8, 1.8), rng.uniform(0, 4)
        sc.ell((x + 0.1 * math.sin(t * 3 + k), (t * 0.9 + ph) % 4, z), (0.08,) * 3, '#dff6ff', SMOOTH)


def podium_win(sc, t, seed):
    plaza(sc, t, seed, board=False, n=8)
    for k, (x, h, c) in enumerate(((-2.4, 0.4, '#c0c0c8'), (0.0, 0.7, GOLD), (2.4, 0.3, '#c98a4b'))):
        V(sc, (x, h / 2, 1.6), (2.2 if k else 2.6, h, 1.2), c, 'clean')
        label(sc, (x, h * 0.55, 0.98), ['2', '1', '3'][k], 0.36, (1, 1, 1))
    signboard(sc, (0, 3.4, 3.0), 2.4, 0.36, '#c0392b', 'CHRISTMAS GRAND PRIX', (1, 0.95, 0.4), 0.4)


# ---------------------------------------------------------------- shots
TINT, TCOL = {}, {}
NIGHT = (0.42, 0.48, 0.82)
SEPIA = (1.0, 0.8, 0.55)
for key in [(3, 0), (3, 1)]:
    TINT[key] = (lambda t, dur: 1.0); TCOL[key] = SEPIA
REW = {(11, 1): None, (12, 0): 0.0, (12, 1): 0.0, (12, 2): 0.0}   # rewind overlay (start time; None = after the line)
DIST = {(0, 1): 1.5, (1, 0): 1.3, (1, 1): 1.2, (2, 0): 1.7, (2, 1): 1.5, (2, 2): 1.6, (3, 0): 1.5, (3, 1): 1.6,
        (4, 0): 1.4, (4, 1): 1.5, (5, 1): 1.6, (6, 0): 1.3, (6, 1): 1.3, (6, 2): 1.6, (6, 3): 1.4, (7, 0): 1.5,
        (7, 1): 1.6, (7, 2): 1.4, (8, 0): 1.5, (8, 1): 1.8, (8, 2): 1.4, (9, 0): 1.6, (9, 1): 1.4, (10, 0): 1.2,
        (10, 1): 1.4, (11, 0): 1.3, (11, 1): 1.2, (12, 0): 1.2, (12, 1): 1.4, (12, 2): 1.55, (13, 0): 1.6, (13, 1): 1.6,
        (13, 2): 1.3, (14, 0): 1.3, (14, 1): 1.2, (15, 0): 1.6, (15, 1): 1.2}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.0)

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
        sc.fx = []
        L = WT[i]
        # ------------------------------------------------ 0: the rule
        if (i, part) == (0, 0):
            plaza(sc, t, 0, n=16)
            kart(sc, 1.5, -0.5, t, yaw=-math.pi / 2 + 0.3)
            noob(sc, (0.0, 0.03, -1.0), 0.95, 0.35, mood='smug', arm=0.1, look=(0.4, 0.1), **TESS)
            vc.dog(sc, (-1.3, 0.03, -1.1), 0.7, 0.5, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t)
            return (sc,) + zoom_in(t, dur, (0.4, 2.1, -6.0), (0.3, 1.5, -1.0))
        if (i, part) == (0, 1):
            k = ease((t - 0.35) / 0.4)
            plaza(sc, t, 2, hh=9, mm=31 - k, crowd_rev=t > 0.6, n=14)
            rng = np.random.default_rng(5)
            p1, p2 = rperson(rng), rperson(rng)
            bump = t < 0.6
            noob(sc, (-0.8, 0.03, -0.9), 0.92, -0.6, mood='shock' if bump else 'smile', pose='shrug' if bump else None,
                 talk=0.6 * tk(t) if t < 0.5 else 0.0, look=(0.5, 0.1), **p1)
            noob(sc, (0.8, 0.03, -0.9), 0.92, 0.6, mood='smile', arm=0.1, look=(-0.5, 0.1), **p2)
            parcel(sc, (0.15 + 0.4 * (1 - k), 0.17 + 0.6 * k, -1.2), 0.9, rotm(2.5 * (1 - k), 0.3, 0.2))
            if t < 0.6:
                label(sc, (-0.8, 2.75, -0.9), 'sorry!', 0.17, kind='bubble')
            return (sc,) + swoop((0.2, 1.8, -5.6), (-1.6, 2.8, -6.6), (0.0, 1.5, -0.9), (-2.0, 3.0, 2.0), t, dur, 50, 0.006)
        # ------------------------------------------------ 1: the mayor's speech
        if (i, part) == (1, 0):
            plaza(sc, t, 4, board=False, n=8)
            a = mayor_at_podium(sc, 0.0, 1.6, t, talk=0.4 + 0.4 * tk(t, 0, 9), pose=None)
            return (sc,) + cam((0.6, 1.2, -1.9), (0.0, 2.3, 2.0), t, dur, 0.18, 0.004, 48)
        if (i, part) == (1, 1):
            plaza(sc, t, 4, board=False, n=8)
            a = mayor_at_podium(sc, 0.0, 1.6, t, talk=0.4 + 0.4 * tk(t, 0, 9), pose='point')
            sleepy_audience(sc, t, 6, 0.0, 0.1, 6)
            label(sc, (0.0, a['top'][1] + 0.55, 2.1), 'sorry, one more thing...', 0.16, kind='bubble')
            return (sc,) + cam((-1.6, 3.7, -4.2), (0.0, 2.0, 1.6), t, dur, 0.12, 0.004, 50)
        # ------------------------------------------------ 2: Tess
        if (i, part) == (2, 0):
            race_street(sc, t, 8, finish=False, chicane=False, crowd_n=12)
            x = -3.0 + 7.0 * u
            kart(sc, x, ZT, t, drv=TESS, dkw=dict(mood='smug', look=(-0.3, 0.1)))
            speed_lines(sc, t, (x - 1.5, 0, ZT), 10, 3)
            return (sc,) + swoop((x - 2.6, 1.0, ZT - 3.2), (x + 0.6, 1.3, ZT - 3.6), (x, 0.8, ZT), (x, 0.9, ZT), t, dur, 50, 0.01)
        if (i, part) == (2, 1):
            plaza(sc, t, 10, n=10)
            kart(sc, 1.3, -0.4, t, yaw=-math.pi / 2 - 0.4)
            noob(sc, (-0.4, 0.03, -0.9), 0.95, 0.25, mood='smug', arm=0.1, arm2=0.1, look=(0.2, 0.2), lid=0.3, **TESS)
            return (sc,) + cam((-0.1, 1.9, -4.9), (0.2, 1.9, 2.0), t, dur, 0.14, 0.004, 48)
        if (i, part) == (2, 2):
            plaza(sc, t, 10, n=10)
            k = ease(t / 0.4)
            noob(sc, (-0.7, 0.03, -0.9), 0.95, 0.3, mood='smug', pose='shrug', talk=speak(t) * 0.0 + 0.5 * tk(t, 0, 8) * (t < 0.8),
                 look=(0.4, 0.1), **TESS)
            noob(sc, (1.0, 0.03, -0.9), 0.95, -0.4, mood='shock', arm=0.5, arm2=0.5, look=(-0.4, -0.3), **MAIL)
            for j in range(4):
                parcel(sc, (0.5 + 0.35 * j - 0.3 * k, 1.3 * (1 - k) + 0.17, -1.1 - 0.15 * j * k), 0.8, rotm(j + 2 * k, 0.4 * k, 0.6 * k),
                       ['#c89a5a', '#b8865a', '#d8aa6a', '#c89a5a'][j])
            label(sc, (-0.7, 2.7, -0.9), 'my bad.', 0.17, kind='bubble')
            return (sc,) + cam((0.2, 1.9, -4.4), (0.2, 1.5, -0.9), t, dur, 0.14, 0.006, 48)
        # ------------------------------------------------ 3: last year (sepia)
        if (i, part) == (3, 0):
            race_street(sc, t, 12, finish=False, chicane=False, crowd_n=8, react='shock')
            k = ease(t / 0.6)
            x = -1.0 + 1.0 * k
            hay_pile(sc, 1.2, -0.2, burst=k, seed=9)
            kart(sc, x, -0.2, t, col='#2f7fd6', num='T+B', yaw=-math.pi / 2 + 0.5 * k, roll=0.25 * k, wide=True,
                 drv=TESS, dkw=dict(mood='shock'), drv2=BO, dkw2=dict(mood='shock'))
            return (sc,) + cam((-1.4, 1.6, -4.4), (0.2, 0.9, -0.2), t, dur, 0.12, 0.02 * (1 - k) + 0.004, 50)
        if (i, part) == (3, 1):
            race_street(sc, t, 12, finish=False, chicane=False, crowd_n=8, react='flat')
            hay_pile(sc, 1.2, -0.2, burst=1.0, seed=9)
            kart(sc, 0.0, 0.2, t, col='#2f7fd6', num='T+B', yaw=-math.pi / 2 + 0.5, roll=0.25, wide=True)
            noob(sc, (-0.9, 0.03, -0.75), 0.95, 0.6, mood='angry', pose='point', look=(0.6, 0.0), **TESS)
            a = noob(sc, (0.9, 0.03, -0.75), 0.95, -0.4, mood='sad', arm=0.3, arm2=0.9, hold=0.5, look=(-0.5, -0.2), **BO)
            h = a['hand1']
            sc.cyl((h[0], h[1] + 0.05, h[2] - 0.1), 0.15, 0.02, '#1c1c22', SMOOTH, round_=0.01, R=rotm(0, 1.2, 0))   # the wheel came off
            return (sc,) + cam((0.0, 1.7, -4.6), (0.0, 1.5, -0.75), t, dur, 0.16, 0.004, 48)
        # ------------------------------------------------ 4: Bo alone, in a bathtub
        if (i, part) == (4, 0):
            garage(sc, t)
            a = noob(sc, (-0.6, 0.0, 1.0), 0.95, 0.5, mood='flat', arm=0.1, arm2=1.0 + 0.4 * math.sin(t * 7), hold=0.4,
                     look=(0.6, -0.4), **BO)
            wrench(sc, a['hand1'], rotm(0, 0.8, 0.3 * math.sin(t * 7)))
            tub_kart(sc, 0.9, 1.1, t, yaw=-math.pi / 2 - 0.3, drv=False)
            return (sc,) + cam((-1.3, 1.8, -2.4), (-0.4, 1.7, 1.0), t, dur, 0.15, 0.004, 48)
        if (i, part) == (4, 1):
            garage(sc, t)
            tub_kart(sc, 0.2, 1.0, t, yaw=-math.pi / 2 - 0.35, drv=True, dkw=dict(mood='smug', look=(-0.3, 0.1)))
            sparkle(sc, (0.2, 1.3, 0.4), t, 8, 1.1, 1.3)
            return (sc,) + swoop((2.2, 1.7, -2.6), (0.9, 1.7, -2.4), (0.3, 1.2, 1.0), (0.2, 1.3, 1.0), t, dur, 46, 0.004)
        # ------------------------------------------------ 5: the Grand Prix, the trophy
        if (i, part) == (5, 0):
            race_street(sc, t, 14, finish=True, chicane=False, start=False)
            kart(sc, FIN - 3.0, ZT, t, drv=TESS, dkw=dict(mood='smug', look=(0.4, 0.2)))
            tub_kart(sc, FIN - 3.0, ZB + 0.35, t, dkw=dict(mood='smile', look=(-0.4, 0.2)))
            return (sc,) + zoom_in(t, dur, (FIN - 3.0, 2.2, -5.4), (FIN - 2.6, 1.0, 0.0))
        if (i, part) == (5, 1):
            podium_win(sc, t, 16)
            V(sc, (0, 0.5, -0.4), (1.2, 1.0, 0.8), '#c0392b', 'clean')                     # table with a red cloth
            trophy(sc, (0.0, 1.0, -0.4), 1.25, t)
            return (sc,) + cam((0.0, 2.0, -2.6), (0.0, 1.6, -0.4), t, dur, 0.22, 0.003, 46)
        # ------------------------------------------------ 6: the race
        if (i, part) == (6, 0):
            race_street(sc, t, 18, finish=False, chicane=False, start=True)
            x = -7.6 + 1.2 * u ** 2
            kart(sc, x, ZT, t, drv=TESS, dkw=dict(mood='angry', look=(0.3, 0)))
            tub_kart(sc, x, ZB + 0.35, t, dkw=dict(mood='shock'))
            a = noob(sc, (-9.4, 0.0, -1.4), 0.9, 0.5, mood='shock', pose='cheer', **REF)
            flag(sc, a['hand1'], t)
            return (sc,) + cam((-4.8, 1.1, -3.6), (-7.8, 0.9, -0.2), t, dur, 0.1, 0.012, 52)
        if (i, part) == (6, 1):
            race_street(sc, t, 20, finish=False, chicane=False)
            x = -2.0 + 2.4 * u
            kart(sc, x, ZT, t, drv=TESS, dkw=dict(mood='angry', look=(0.6, 0.0), lid=0.2))
            speed_lines(sc, t, (x - 1.0, 0, ZT), 12, 5)
            return (sc,) + cam((x + 1.9, 1.3, ZT - 1.6), (x, 1.15, ZT + 0.1), t, dur, 0.1, 0.014, 46)
        if (i, part) == (6, 2):
            carwash(sc, t)
            x = -2.4 + 4.8 * u
            kart(sc, x, 0.8, t, drv=TESS, dkw=dict(mood='shock', look=(-0.4, 0.2)))
            for k in range(8):
                sc.ell((x - 0.8 - 0.3 * k, 0.4 + 0.25 * math.sin(k * 2.1 + t * 4), 0.8 + 0.3 * math.sin(k)), (0.18,) * 3, '#ffffff', SMOOTH)
            return (sc,) + cam((x * 0.5, 1.4, -2.9), (x * 0.8, 0.9, 0.8), t, dur, 0.05, 0.016, 52)
        if (i, part) == (6, 3):
            race_street(sc, t, 22, finish=False, chicane=False)
            mayor_at_podium(sc, 1.0, BACK_Z - 0.1, t, talk=0.4 + 0.4 * tk(t, 0, 9))
            x = -3.0 + 6.5 * u
            kart(sc, x, ZT, t, drv=TESS, dkw=dict(mood='angry'))
            tub_kart(sc, x - 1.4, ZB + 0.35, t, dkw=dict(mood='smile', pose=None, look=(0.5, 0.3)))
            speed_lines(sc, t, (x - 1.0, 0, ZT), 10, 7)
            return (sc,) + cam((-0.6, 1.4, -4.6), (0.6, 1.3, 1.6), t, dur, 0.12, 0.012, 50)
        # ------------------------------------------------ 7: the last turn
        if (i, part) == (7, 0):
            race_street(sc, t, 24, finish=False)
            x = TURN_X - 4.0 + 2.2 * u
            kart(sc, x, ZT, t, drv=TESS, dkw=dict(mood='angry', look=(0.5, 0)))
            tub_kart(sc, x + 0.2, ZB + 0.1, t, dkw=dict(mood='smile', look=(0.5, 0)))
            return (sc,) + swoop((TURN_X - 2.6, 3.4, -4.6), (TURN_X - 1.6, 2.6, -4.2), (TURN_X - 2.4, 0.6, 0.0), (TURN_X - 1.6, 0.6, 0.0), t, dur, 50, 0.01)
        if (i, part) == (7, 1):
            race_street(sc, t, 24, finish=False)
            x = TURN_X - 1.4 + 1.6 * u
            k = ease(u * 1.3)
            kart(sc, x + 0.5, ZT + (ZB + 0.1 - ZT) * k, t, yaw=-math.pi / 2 - 0.45 * math.sin(math.pi * min(1, u * 1.3)),
                 drv=TESS, dkw=dict(mood='smug', look=(0.6, 0)))
            tub_kart(sc, x - 0.2, ZB + 0.1 + 0.3 * k, t, yaw=-math.pi / 2 - 0.35 * k, dkw=dict(mood='shock', arm=1.2, arm2=1.2))
            return (sc,) + cam((x - 0.6, 1.4, -3.4), (x, 0.7, 0.0), t, dur, 0.1, 0.014, 50)
        if (i, part) == (7, 2):
            race_street(sc, t, 26, finish=False, chicane=False)
            x = -1.0 + 1.6 * u
            kart(sc, x, ZB, t, drv=TESS, dkw=dict(mood='smug', look=(-0.5, 0.15), lid=0.35))
            speed_lines(sc, t, (x - 1.0, 0, ZB), 10, 9)
            return (sc,) + cam((x + 1.6, 1.25, ZB - 1.6), (x, 1.2, ZB + 0.1), t, dur, 0.12, 0.01, 46)
        # ------------------------------------------------ 8: the crash
        if (i, part) == (8, 0):
            k = ease((t - 0.35) / 0.5)
            race_street(sc, t, 28, finish=False, pile_burst=k)
            x = PILE[0] - 2.4 + 2.2 * min(1, t / 0.45)
            tub_kart(sc, x, PILE[1] - 0.1, t, yaw=-math.pi / 2 - 0.2, brk=k, drv=k < 0.3, dkw=dict(mood='shock', arm=1.4, arm2=1.4))
            if k >= 0.3:
                noob(sc, (PILE[0] + 0.2, 0.05 + 0.5 * math.sin(math.pi * min(1, (k - 0.3) / 0.7)), PILE[1]), 0.8, 0.3,
                     mood='shock', pose='cheer', **BO)
            return (sc,) + cam((PILE[0] - 2.4, 1.5, -3.6), (PILE[0] - 0.4, 0.8, PILE[1]), t, dur, 0.1, 0.01 + 0.04 * k * (1 - k), 50)
        if (i, part) == (8, 1):
            race_street(sc, t, 28, finish=False, pile_burst=1.0, react='shock')
            a = noob(sc, (PILE[0] + 0.1, -0.33, PILE[1] - 0.6), 0.9, 0.2, sit=True, mood='smile', arm=0.3, arm2=1.9, lid=0.3,
                     look=(0.0, 0.2), **BO)
            rubber_duck(sc, (a['hand1'][0], a['hand1'][1] + 0.05, a['hand1'][2] - 0.05), 1.2)
            sparkle(sc, (a['head'][0], a['head'][1] + 0.35, a['head'][2]), t, 5, 0.35, 0.9)
            return (sc,) + cam((PILE[0] - 0.2, 1.3, PILE[1] - 3.3), (PILE[0] + 0.1, 0.9, PILE[1] - 0.6), t, dur, 0.15, 0.004, 48)
        if (i, part) == (8, 2):
            race_street(sc, t, 28, finish=False, pile_burst=1.0, react='shock')
            tub_kart(sc, PILE[0] - 0.2, PILE[1] - 0.1, t, yaw=-math.pi / 2 - 0.2, brk=1.0, drv=False)
            return (sc,) + cam((PILE[0] - 1.6, 1.9, -3.2), (PILE[0] + 0.3, 0.4, PILE[1] - 1.0), t, dur, 0.2, 0.004, 48)
        # ------------------------------------------------ 9: "my bad" at the finish
        if (i, part) == (9, 0):
            race_street(sc, t, 30, react='shock', walking=False)
            kart(sc, FIN - 1.25, ZT, t, drv=TESS, dkw=dict(mood='smug', pose='shrug', look=(-0.6, 0.1)))
            label(sc, (FIN - 1.1, 2.3, ZT), 'my bad.', 0.17, kind='bubble')
            return (sc,) + cam((FIN - 0.4, 1.4, ZT - 3.6), (FIN - 1.0, 1.0, ZT), t, dur, 0.15, 0.004, 48)
        if (i, part) == (9, 1):
            race_street(sc, t, 30, react='flat', walking=False)
            kart(sc, FIN - 1.25, ZT, t, drv=TESS, dkw=dict(mood='flat', look=(-0.8, 0.1)))
            for k in range(3):
                vc.dog(sc, (FIN - 2.6 + 0.8 * k, 0.03, -1.6 + 0.1 * k), 0.6, 0.3, fur=['#f2f2f2', '#c98a4b', '#3b2a20'][k], t=0.0,
                       look=(0.6, 0))
            return (sc,) + cam((FIN - 3.2, 1.0, ZT - 3.0), (FIN - 1.4, 0.9, ZT), t, dur, 0.1, 0.002, 50)
        # ------------------------------------------------ 10: the dilemma
        if (i, part) == (10, 0):
            race_street(sc, t, 30, react='flat', walking=False)
            kart(sc, FIN - 1.25, ZT, t, drv=TESS, dkw=dict(mood='sad', look=(-0.9 + 0.6 * math.sin(t * 2), 0.0)))
            return (sc,) + cam((FIN - 0.1, 1.45, ZT - 1.6), (FIN - 1.25, 1.25, ZT + 0.2), t, dur, 0.15, 0.004, 44)
        if (i, part) == (10, 1):
            race_street(sc, t, 30, react='flat', walking=False)
            kart(sc, FIN - 1.25, ZT, t, drv=TESS, dkw=dict(mood='sad', look=(0.6, 0.0)))
            V(sc, (FIN + 2.0, 0.5, 0.4), (1.0, 1.0, 0.8), '#c0392b', 'clean')
            trophy(sc, (FIN + 2.0, 1.0, 0.4), 1.0, t)
            return (sc,) + cam((FIN - 1.6, 0.7, ZT - 1.9), (FIN + 0.4, 0.5, ZT + 0.4), t, dur, 0.12, 0.003, 46)
        # ------------------------------------------------ 11: the choice
        if (i, part) == (11, 0):
            race_street(sc, t, 30, react='flat', walking=False)
            k = ease(t / max(0.4, dur))
            kart(sc, FIN - 1.25, ZT, t)
            noob(sc, (FIN - 1.9, 0.03, ZT - 0.9), 0.95, -math.pi / 2 + (math.pi / 2 + 1.0) * k, mood='sad', arm=0.1, look=(0, 0), walk=t * 5, swing=0.4, **TESS)
            return (sc,) + cam((FIN - 4.8, 1.6, ZT - 2.9), (FIN - 1.9, 1.4, ZT - 0.9), t, dur, 0.1, 0.004, 48)
        if (i, part) == (11, 1):
            race_street(sc, t, 30, react='flat', walking=False)
            kart(sc, FIN - 1.25, ZT, t)
            sp = speak(t)
            noob(sc, (FIN - 1.9, 0.03, ZT - 0.9), 0.95, 1.0, mood='sad' if t < 2.0 else 'smile', talk=sp,
                 arm=0.1, look=(0.2, 0.1), **TESS)
            tub_kart(sc, PILE[0] - 0.2, PILE[1] - 0.1, t, yaw=-math.pi / 2 - 0.2, brk=1.0, drv=False)
            noob(sc, (PILE[0] + 0.1, -0.33, PILE[1] - 0.6), 0.9, -0.9, sit=True, mood='shock', arm=0.3, look=(0.6, 0.1), **BO)
            return (sc,) + cam((FIN - 3.8, 1.75, ZT - 2.7), (FIN - 1.9, 1.8, ZT - 0.9), t, dur, 0.25, 0.002, 44)
        # ------------------------------------------------ 12: the rewind
        if (i, part) == (12, 0):
            race_street(sc, -t, 32, crowd_n=12)
            x = FIN - 1.25 - 3.2 * u
            kart(sc, x, ZT, t, drv=TESS, dkw=dict(mood='shock', look=(0.4, 0.2)))
            return (sc,) + cam((x + 0.6, 3.0, -5.6), (x - 0.4, 0.8, 0.2), t, dur, 0.08, 0.008, 52)
        if (i, part) == (12, 1):
            k = 1 - ease(t / max(0.3, dur * 0.85))
            race_street(sc, -t, 34, pile_burst=k)
            tub_kart(sc, PILE[0] - 0.2 - 1.2 * (1 - k), PILE[1] - 0.1, t, yaw=-math.pi / 2 - 0.2, brk=k, drv=k < 0.3,
                     dkw=dict(mood='shock', look=(-0.3, 0.2)))
            if k >= 0.3:
                noob(sc, (PILE[0] + 0.1, -0.33 + 0.4 * (1 - k), PILE[1] - 0.6), 0.9, -0.3, sit=True, mood='shock', arm=0.4, arm2=1.6, **BO)
            return (sc,) + cam((PILE[0] - 2.2, 1.6, -3.4), (PILE[0] - 0.6, 0.7, PILE[1] - 0.6), t, dur, 0.1, 0.006, 50)
        if (i, part) == (12, 2):
            plaza(sc, -t, 4, board=False, n=8)
            kk = min(1.0, 0.15 + u * 1.1)
            mayor_at_podium(sc, 0.0, 1.6, t, talk=0.5 * tk(t, 0, 7), dog_k=kk, mood='shock' if kk > 0.9 else 'smile',
                            look=(0.2, -0.1))
            return (sc,) + cam((1.0, 2.5, -0.9), (0.35, 2.0, 2.1), t, dur, 0.18, 0.004, 46)
        # ------------------------------------------------ 13: the inside line, a tie
        if (i, part) == (13, 0):
            race_street(sc, t, 36, finish=False)
            x = TURN_X - 1.6 + 1.0 * u
            kart(sc, x + 0.3, ZT, t, drv=TESS, dkw=dict(mood='smile', pose='wave', look=(0.6, 0.1)))
            tub_kart(sc, x - 0.4, ZB + 0.1, t, dkw=dict(mood='shock', look=(-0.6, 0.1)))
            return (sc,) + cam((x + 1.2, 1.5, -3.6), (x, 0.9, 0.0), t, dur, 0.12, 0.008, 48)
        if (i, part) == (13, 1):
            race_street(sc, t, 36, finish=False, pile=True)
            x = TURN_X + 0.2 + 2.8 * u
            tub_kart(sc, x, ZB + 0.1, t, dkw=dict(mood='smile', pose='cheer', look=(-0.3, 0.2)))
            kart(sc, x - 1.6, ZT, t, drv=TESS, dkw=dict(mood='smile', look=(0.6, 0.1)))
            speed_lines(sc, t, (x - 1.0, 0, ZB), 10, 11)
            return (sc,) + swoop((x - 2.6, 1.2, -3.0), (x - 0.4, 1.4, -3.4), (x - 0.6, 0.8, 0.0), (x - 0.2, 0.8, 0.0), t, dur, 50, 0.01)
        if (i, part) == (13, 2):
            race_street(sc, t, 38)
            x = FIN - 1.2 + 2.4 * u
            kart(sc, x, ZT, t, drv=TESS, dkw=dict(mood='smile', pose='cheer'))
            tub_kart(sc, x, ZB + 0.35, t, dkw=dict(mood='smile', pose='cheer'))
            confetti(sc, t, 40, (FIN - 2, FIN + 2), (-1.5, 1.5), 4.0)
            return (sc,) + cam((FIN + 2.8, 1.0, -3.4), (FIN - 0.2, 0.8, 0.2), t, dur, 0.05, 0.006, 54)
        # ------------------------------------------------ 14: two handles
        if (i, part) == (14, 0):
            podium_win(sc, t, 40)
            a = noob(sc, (-0.55, 0.7, 1.6), 0.95, 0.15, mood='smile', arm=0.1, arm2=2.9, look=(0.3, 0.3), **TESS)
            b2 = noob(sc, (0.55, 0.7, 1.6), 0.95, -0.15, mood='smile', arm=2.9, arm2=0.1, look=(-0.3, 0.3), **BO)
            trophy(sc, (0.0, 3.35, 1.45), 1.0, t)
            confetti(sc, t, 50, (-3, 3), (-1.0, 2.0), 4.5)
            return (sc,) + cam((0.0, 2.6, -3.9), (0.0, 2.6, 1.6), t, dur, 0.12, 0.006, 50)
        if (i, part) == (14, 1):
            podium_win(sc, t, 40)
            a = noob(sc, (-0.55, 0.7, 1.6), 0.95, 0.15, mood='smile', arm=0.1, arm2=2.9, look=(0.3, 0.3), **TESS)
            b2 = noob(sc, (0.55, 0.7, 1.6), 0.95, -0.15, mood='smile', arm=2.9, arm2=0.1, look=(-0.3, 0.3), **BO)
            trophy(sc, (0.0, 3.35, 1.45), 1.0, t)
            confetti(sc, t, 40, (-2, 2), (-1.0, 2.0), 4.5)
            return (sc,) + cam((0.0, 2.9, -2.9), (0.0, 2.75, 1.45), t, dur, 0.2, 0.004, 46)
        # ------------------------------------------------ 15: day six of Christmas
        if (i, part) == (15, 0):
            plaza(sc, t, 42, n=10)
            noob(sc, (-0.6, 0.03, -0.9), 0.95, 0.5, mood='smile', pose='shrug', talk=0.5 * tk(t, 0, 8) * (t < 1.0), look=(0.6, -0.3), **TESS)
            vc.dog(sc, (0.6, 0.03, -1.0), 0.75, -0.6, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, look=(-0.6, 0.3))
            label(sc, (-0.6, 2.75, -0.9), 'sorry!', 0.17, kind='bubble')
            return (sc,) + cam((0.2, 1.7, -4.4), (0.0, 1.3, -0.9), t, dur, 0.14, 0.004, 48)
        if (i, part) == (15, 1):
            plaza(sc, t, 44, hh=9, mm=0, pajamas=True, n=14)
            noob(sc, (0.0, 0.03, -0.3), 0.95, 0.4, mood='smile', pose='wave', look=(0.4, 0.2), **TESS)
            vc.dog(sc, (1.0, 0.03, -0.5), 0.7, -0.4, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t)
            label(sc, (0.0, 2.75, -0.3), 'sorry!', 0.17, kind='bubble')
            label(sc, (-4.2, 1.6, 4.42), 'DEC 25', 0.3, (0.95, 0.95, 0.9))
            return (sc,) + swoop((0.4, 1.8, -4.4), (-1.4, 3.4, -6.6), (0.0, 1.5, -0.3), (-1.6, 3.4, 4.0), t, dur, 50, 0.004)
        raise ValueError((i, part))
    return b


CD = (1.0, 0.85, 0.2)
STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('-1:00', 0.72, 0.27, 0.4, 9, (0.4, 0.85, 1.0), 150, 0.12)],
    (1, 0): [('DAY 2,555', 0.5, 0.22, 0.3, 9, (1.0, 0.85, 0.2), 120, -0.06)],
    (2, 0): [('#1', 0.75, 0.25, 0.2, 9, (1.0, 0.85, 0.2), 200, 0.12)],
    (2, 1): [('0 SORRIES', 0.5, 0.22, 0.1, 9, (1.0, 0.35, 0.35), 120, -0.05)],
    (3, 0): [('LAST YEAR', 0.5, 0.2, 0.05, 9, (1.0, 0.9, 0.7), 120, -0.04)],
    (6, 1): [('LOCKED IN', 0.5, 0.2, 0.05, 9, (0.3, 0.95, 0.5), 130, -0.05)],
    (8, 0): [('!!', 0.72, 0.28, 0.4, 9, (1.0, 0.35, 0.35), 200, 0.1)],
    (9, 1): [('...', 0.5, 0.25, 0.1, 9, (0.9, 0.9, 0.95), 220, 0.0)],
    (10, 1): [('1 FT', 0.5, 0.22, 0.2, 9, (1.0, 0.85, 0.2), 150, -0.06)],
    (13, 2): [('TIE', 0.5, 0.22, 0.1, 9, (0.3, 0.95, 0.5), 220, -0.06)],
    (14, 1): [('+1000 AURA', 0.5, 0.2, 0.05, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (15, 1): [('DAY 6', 0.5, 0.2, 0.4, 9, (1.0, 0.35, 0.35), 160, 0.06)],
}


def draw_fx(ctx, sc, c, g, fov, t, i, part):
    """VCR rewind overlay: scanlines, a cool tint, a jittering band and a big << -1:00 badge."""
    if (i, part) not in REW:
        return
    t0 = REW[(i, part)]
    if t0 is None:
        t0 = WT[i][-1][2] - shot_off(i, part) + 0.15
    if t < t0:
        return
    a = min(1.0, (t - t0) / 0.2)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_MULTIPLY)
    ctx.set_source_rgba(1 - 0.18 * a, 1 - 0.08 * a, 1.0, 1.0); ctx.paint()
    ctx.set_operator(cairo.OPERATOR_OVER)
    ctx.set_source_rgba(0, 0, 0, 0.12 * a)
    for y in range(0, H, 8):
        ctx.rectangle(0, y, W, 3)
    ctx.fill()
    by = (t * 900) % (H + 200) - 100                                                  # tracking band
    ctx.set_source_rgba(1, 1, 1, 0.18 * a); ctx.rectangle(0, by, W, 46); ctx.fill()
    x0, y0, s = 90, 230, 62
    ctx.set_source_rgba(1, 1, 1, a)
    for k in range(2):
        ox = x0 + k * s * 0.9
        ctx.move_to(ox + s, y0 - s / 2); ctx.line_to(ox, y0); ctx.line_to(ox + s, y0 + s / 2); ctx.close_path()
    ctx.set_line_width(10); ctx.set_source_rgba(0, 0, 0, a); ctx.stroke_preserve()
    ctx.set_source_rgba(1, 1, 1, a); ctx.fill()
    ctx.select_font_face('Poppins', 0, 1); ctx.set_font_size(84)
    ctx.move_to(x0 + 2 * s + 40, y0 + 30); ctx.text_path('REWIND')
    ctx.set_source_rgba(0, 0, 0, a); ctx.set_line_width(12); ctx.stroke_preserve()
    ctx.set_source_rgba(1, 1, 1, a); ctx.fill()
    ctx.restore()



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


def overlay(i, off, build, dur):
    part = part_starts(i).index(off)

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        tf = TINT.get((i, part))
        if tf:
            k = tf(t, dur)
            if k > 0:
                ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
                TC = TCOL.get((i, part), NIGHT)
                ctx.set_source_rgba(1 - (1 - TC[0]) * k, 1 - (1 - TC[1]) * k, 1 - (1 - TC[2]) * k, 1.0)
                ctx.paint(); ctx.restore()
        draw_fx(ctx, sc, c, g, fov, t, i, part)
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


def music(total, swell_at, bpm=102):  # EXCITING: full energy, busier hats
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
            if k % 2 == 0 or (k in (3, 11, 15)) or (k % 4 == 3):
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
        half = os.environ.get('HALF')                            # HALF=0/1: render only every other shot (two processes)
        for n_, (i, part, off, dur) in enumerate(SH):
            f = f'{OUT}/shot{n_:02d}.mp4'
            if half and n_ % 2 != int(half):
                continue
            if not os.path.exists(f):
                b = build_shot(i, part, dur)
                render_scene(f, dur, b, overlay(i, off, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        if half:
            sys.exit(0)
        total = sum(D)
        a = music(total, sum(D[:12])) * 0.9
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

