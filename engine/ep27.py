# STORY SPINE (episode 023, mood: EXCITING)  -- category: kid-friendly MAGIC / geography (doors)
# RULE: in this town, every time you slam a door, it opens somewhere else. Ripples: teens crash out and land on a farm;
#   the mayor slammed his bathroom door and has only sent postcards since; the doors lock at six every night.
# HERO: Frankie, 16, the goalie next door. WANT: to win tonight's hockey final. FLAW: she shuts everybody out ("nothing
#   gets in, including her brother") - her answer to everything is a slammed door.
# STAKES: her little brother Arlo is loose in the doors with her lucky glove, and at six they lock.
# CHASE: she slams her way across town (bank vault, car wash, goat birthday), always one door behind.
# THE TURN (line 9): he isn't lost - he's looking for HER. Every door she slams moves her further from him.
# THE CHOICE (10-12): with a minute left a door opens onto the final. One step from champion, she closes it - softly, for the
#   first time ever - gives the final up, stays put, and knocks the way he always does.
# CHANGE: the slammer closes softly, knocks, and her own door stays open (puck as a doorstop).
# PLANTS: (1) "every door in town hears" five knocks -> five knocks come back. (2) goalie / nothing gets in -> "best save of
#   her career". (3) the lucky glove -> in the hug, and offered to the mayor. (4) postcards begging for a towel -> the button.
# THEME (never said): you find people by staying and knocking, not by slamming and running.
# SETUP/JOKE: 0 S, 1 J, 2 J, 3 J, 4 J (she doesn't), 5 J, 6 S, 7 S (clock), 8 J (goat birthday), 9 TURN + J (goat's mom),
#   10 S, 11 CHOICE + J, 12 held beat, 13 peak + held beat, 14 J (save), 15 S, 16 J button.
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

OUT = 'ep27'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time you slam a door, it opens somewhere else.',
         'Teens crash out and land on a farm.',
         'The mayor slammed his bathroom door. We get postcards.',
         'Frankie next door is a goalie. Nothing gets in. Including her brother.',
         "Every night, Arlo knocks. Every door in town hears it. She doesn't.",
         'Finals day, she opened it just to slam it.',
         'He opened it anyway, with her lucky glove.',
         "Now he's lost in the doors. At six, they lock.",
         'She locked in. Slam. Bank vault. Slam. Car wash. Slam. Goat birthday.',
         "'You just missed him,' said the goat's mom. 'He's looking for you.'",
         'One minute left. Slam. The rink. One step from champion.',
         'She closed it. Softly. First time ever.',
         'Then she knocked. Five times.',
         'Somewhere in town, five knocks came back.',
         'They missed the final. Best save of her career.',
         'Her door stays open now. Last night, somebody knocked.',
         'The mayor. He needs a towel.']
N = len(LINES)
# word indexes where a new shot starts; a negative number = that many seconds before the end of the line (held beats)
SPLIT = {0: 9, 1: 4, 2: 6, 3: [6, 9], 4: [4, 10], 5: 5, 6: 4, 7: 6, 8: [3, 6, 9], 9: 8, 10: [3, 6], 11: 4, 12: 3,
         13: [3, -1.75], 14: 4, 15: 5, 16: 2}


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
PAUSE = {2: 0.15, 4: 0.2, 12: 0.75, 13: 1.3}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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
import rbxcast
FRANKIE = dict(skin='#f2c9a8', shirt='#7d3cff', stripes='#ffffff', pants='#f1efe8', hat='long', hair='#d1541f', shoes='#2a2a30')
ARLO = dict(skin='#f2c9a8', shirt='#ffd23f', pants='#2f6fd0', hat='beanie', hatcol='#ff5a3c', hair='#d1541f', shoes='#e8322b')
MAYOR = dict(skin='#e9b98f', shirt='#8fd6ea', jacket='#fbfaf4', pants='#fbfaf4', hat='tophat', hatcol='#c8102e', hair='#e9e7e3', shoes='#ff8fd1')
TEEN = dict(skin='#a8693f', shirt='#2ecc71', jacket='#222228', pants='#3a3a3a', hat='hair', hair='#1a1410')
GOATMOM = dict(skin='#c98a5c', shirt='#ff8fd1', jacket='#2f6a3a', pants='#5a6f8a', hat='bun', hair='#3b2414', glasses=True)
GRAN = dict(skin='#f0c8a8', shirt='#d9c7f0', stripes='#ffffff', pants='#d9c7f0', hat='bun', hair='#e9e7e3', glasses=True)
GUARD = dict(skin='#8a5a3a', shirt='#2f4f8f', pants='#1f2a44', hat='mail', hatcol='#1f3a7a', hair='#1a1410')
WASHER = dict(skin='#f0c8a8', shirt='#ff8c1a', pants='#2b3f5c', hat='cap', hatcol='#ffffff', hair='#6b4226')
TEAM = [dict(FRANKIE, hair=h, hat=ht, skin=sk) for h, ht, sk in
        (('#1a1410', 'bun', '#8a5a3a'), ('#e8c26a', 'long', '#f2c9a8'), ('#3b2414', 'hair', '#c98a5c'), ('#111111', 'long', '#e2a873'))]
NIGHT = (0.42, 0.48, 0.82)
TOWN_G = '#3f9a3a'


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def PL(sc, p, text, h, col=(1, 1, 1), kind='sign'):
    """label at a point given in the current pushed frame"""
    label(sc, tuple(sc._w(p)), text, h, col, kind)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def fvec(yaw):
    return np.array([-math.sin(yaw), 0.0, -math.cos(yaw)]), np.array([math.cos(yaw), 0.0, -math.sin(yaw)])


def goat(sc, pos, s=0.7, yaw=0.0, t=0.0, talk=0.0, look=(0, 0), hat='#ff4d6d', fur='#f4f1ea'):
    """original goat: small horned quad with a beard and a party hat."""
    rbxcast.quad(sc, pos, s * 1.4, yaw, 'cow', fur=fur, belly='#ffffff', ear='#d9cdb8', talk=talk, look=look, t=t, spots=None)
    S = s * 1.4
    f, r = fvec(yaw); base = np.array(pos, float)
    sc.ell(tuple(base + np.array([0, 0.78 * S, 0]) + f * 0.78 * S), (0.05 * S, 0.1 * S, 0.05 * S), '#d9cdb8', SMOOTH)
    if hat:
        hp = base + np.array([0, 1.2 * S, 0]) + f * 0.42 * S
        sc.cap(tuple(hp), tuple(hp + np.array([0, 0.27 * S, 0])), 0.1 * S, hat, 0.012 * S, mat=SMOOTH)
        sc.ell(tuple(hp + np.array([0, 0.3 * S, 0])), (0.045 * S,) * 3, '#ffd23f', SMOOTH)


def party_hat(sc, a, s, col='#ffd23f'):
    h = np.array(a['head'], float)
    sc.cap(tuple(h + [0, 0.3 * s, 0]), tuple(h + [0, 0.68 * s, 0]), 0.16 * s, col, 0.015 * s, mat=SMOOTH)
    sc.ell(tuple(h + [0, 0.72 * s, 0]), (0.06 * s,) * 3, '#ff4d6d', SMOOTH)


def glove(sc, p, s=1.0, yaw=0.0, up=0.0):
    """Frankie's lucky goalie glove: a huge red mitt with a cream web and a gold star."""
    sc.push(p, rotm(yaw, up, 0), s)
    sc.ell((0, 0, 0), (0.26, 0.3, 0.13), '#d62839', SMOOTH)
    sc.ell((-0.2, 0.1, -0.02), (0.1, 0.2, 0.1), '#d62839', SMOOTH, R=rotm(0, 0, 0.5))
    for k in range(4):
        sc.ell((-0.07 + 0.09 * k, 0.26 - 0.02 * abs(k - 1.5), 0), (0.055, 0.14, 0.08), '#d62839', SMOOTH)
    sc.ell((0.0, 0.0, -0.09), (0.17, 0.2, 0.06), '#f6e3bf', SMOOTH)
    V(sc, (0, 0.0, -0.155), (0.13, 0.13, 0.02), '#ffc93c', R=rotm(0, 0, math.pi / 4))
    V(sc, (0, 0.0, -0.157), (0.13, 0.13, 0.02), '#ffc93c')
    V(sc, (0, -0.27, 0), (0.36, 0.13, 0.22), '#ffffff')
    sc.pop()


def pads(sc, pos, s=0.95, yaw=0.0):
    """goalie leg pads (only for shots where the legs stand still)"""
    sc.push(pos, rotm(yaw, 0, 0), s)
    for sx in (-0.24, 0.24):
        sc.box((sx, 0.5, -0.29), (0.21, 0.46, 0.09), '#ffffff', SMOOTH, round_=0.05)
        sc.box((sx, 0.78, -0.385), (0.2, 0.05, 0.02), '#7d3cff', SMOOTH, round_=0.01)
        sc.box((sx, 0.35, -0.385), (0.2, 0.05, 0.02), '#7d3cff', SMOOTH, round_=0.01)
    sc.pop()


def frankie(sc, pos, s=0.95, yaw=0.0, pad=False, num=False, **kw):
    kk = dict(FRANKIE); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    if pad:
        pads(sc, pos, s, yaw)
    return a


def arlo(sc, pos, s=0.62, yaw=0.0, gl=False, gs=0.95, **kw):
    kk = dict(ARLO); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    if gl:
        h = np.array(a['hand1'], float); f, r = fvec(yaw)
        glove(sc, tuple(h + f * 0.12 + np.array([0, 0.12, 0])), gs, yaw)
    return a


# ---------------------------------------------------------------- doors
def view(sc, kind, t=0.0):
    """what is on the other side: a tiny layered diorama filling the 1.4 x 2.66 opening (door-local coords)."""
    def P(c, size, col, glow=False):
        V(sc, c, size, col, glow=glow)
    def bg(sky, ground, h=0.95):
        P((0, 1.33, 0.07), (1.42, 2.66, 0.02), sky, True)
        P((0, h / 2, 0.055), (1.42, h, 0.02), ground)
    if kind == 'farm':
        bg('#8fd3ff', '#57b04a'); P((0.2, 1.2, 0.04), (0.7, 0.6, 0.02), '#c0392b'); P((0.2, 1.05, 0.03), (0.22, 0.32, 0.02), '#ffffff')
        P((0.2, 1.55, 0.04), (0.5, 0.16, 0.02), '#7a2a22')
    elif kind == 'beach':
        bg('#8fe0ff', '#f3dca0', 0.8); P((0, 1.0, 0.045), (1.42, 0.5, 0.02), '#2fa8d8')
        for k in range(3):
            P((-0.4 + 0.4 * k + 0.06 * math.sin(t * 3 + k), 0.86 + 0.1 * k, 0.034), (0.34, 0.04, 0.01), '#ffffff')
        sc.ell((0.4, 2.2, 0.05), (0.18, 0.18, 0.02), '#ffd23f', EMIT)
    elif kind == 'desert':
        bg('#ffb85c', '#e8b765'); P((0.3, 1.1, 0.04), (0.14, 0.8, 0.02), '#3f8f3a'); P((0.12, 1.2, 0.04), (0.24, 0.1, 0.02), '#3f8f3a')
        sc.ell((-0.35, 2.1, 0.05), (0.2, 0.2, 0.02), '#fff2b0', EMIT)
    elif kind == 'snow':
        bg('#bfe4ff', '#ffffff'); sc.ell((0.2, 1.0, 0.055), (0.6, 0.6, 0.01), '#dbe9f5', SMOOTH)
        for k in range(8):
            P((-0.6 + 0.17 * k, 2.6 - ((t * 0.8 + k * 0.37) % 1.8), 0.03), (0.05, 0.05, 0.01), '#ffffff', True)
    elif kind == 'rink':
        P((0, 1.33, 0.07), (1.42, 2.66, 0.02), '#eaf8ff', True); P((0, 0.45, 0.05), (1.42, 0.9, 0.02), '#ffffff', True)
        P((0, 1.0, 0.04), (1.42, 0.12, 0.02), '#e8322b')
    elif kind == 'barn':
        bg('#b5563f', '#d8b25e')
        for k in range(6):
            sc.ell((-0.6 + 0.24 * k, 2.3 - 0.1 * math.sin(k * 1.2), 0.03), (0.05, 0.05, 0.02), '#fff1b0', EMIT)
    elif kind == 'hall':
        bg('#f2dca8', '#a8703f')
    elif kind == 'light':
        P((0, 1.33, 0.07), (1.42, 2.66, 0.02), '#fff6d8', True)
    else:
        P((0, 1.33, 0.07), (1.42, 2.66, 0.02), '#2a2430')


def door(sc, x, z, op=0.0, col='#c0392b', vw=None, yaw=0.0, y=0.0, t=0.0, hinge=-1, frame='#f7f4ea', shake=0.0, sign=None,
         back=True, s=1.0):
    """a door in a chunky white frame. op = 0..1.6 (radians, swings toward -z); vw = view() kind behind it."""
    sc.push((x + 0.03 * shake * math.sin(t * 60), y, z), rotm(yaw, 0, 0), s)
    for sx in (-0.79, 0.79):
        V(sc, (sx, 1.38, 0.0), (0.17, 2.76, 0.24), frame)
    V(sc, (0, 2.76, 0.0), (1.75, 0.18, 0.26), frame)
    if back:
        view(sc, vw, t)
    sc.push((hinge * 0.7, 0, -0.06), rotm(-hinge * op, 0, 0), 1.0)
    cx = -hinge * 0.7
    sc.box((cx, 1.33, 0), (0.69, 1.31, 0.045), col, SMOOTH, round_=0.02)
    for py, ph in ((1.95, 0.42), (0.72, 0.5)):
        sc.box((cx, py, -0.05), (0.5, ph, 0.012), vc.shade(col, 0.86), SMOOTH, round_=0.02)
        sc.box((cx, py, 0.05), (0.5, ph, 0.012), vc.shade(col, 0.86), SMOOTH, round_=0.02)
    for sz in (-0.1, 0.1):
        sc.ell((cx - hinge * 0.55, 1.25, sz), (0.07, 0.07, 0.07), '#f4c430', SMOOTH)
    if sign and op < 0.5:
        for k, (txt, bc, tc) in enumerate(sign):
            V(sc, (cx, 2.32 - 0.33 * k, -0.08), (1.02, 0.28, 0.03), bc)
            PL(sc, (cx, 2.32 - 0.33 * k, -0.11), txt, 0.125, tc)
    sc.pop()
    sc.pop()


def knocks(t, t0, n=5, per=0.2):
    if t0 <= t < t0 + n * per:
        return abs(math.sin(math.pi * (t - t0) / per))
    return 0.0


def slam_op(t, t0, a=1.5, d=0.12):
    """door angle that is open until t0 then slams shut"""
    return a * (1 - min(1, max(0, (t - t0) / d)))


def open_op(t, t0, a=1.5, d=0.18):
    k = min(1, max(0, (t - t0) / d))
    return a * (1 - (1 - k) ** 2)


# ---------------------------------------------------------------- sets
def frame_pic(sc, x, y, z, w=0.6, h=0.5, col='#8fd3ff'):
    V(sc, (x, y, z), (w, h, 0.05), '#8a5a33')
    V(sc, (x, y, z - 0.03), (w - 0.12, h - 0.12, 0.02), col)
    V(sc, (x, y - h * 0.18, z - 0.042), (w - 0.12, h * 0.3, 0.01), '#57b04a')


SIGN0 = [('NO ENTRY', '#e8322b', (1, 1, 1)), ('NO BROTHERS', '#ffffff', (0.8, 0.1, 0.1))]
SIGN1 = [('NO ENTRY', '#e8322b', (1, 1, 1)), ('OK FINE, ARLO', '#7dff9a', (0.05, 0.35, 0.1))]
FCOL = '#5a3fc0'


def hallway(sc, t):
    room(sc, '#f4dfae', '#a8703f', 3.4, 2.6)
    V(sc, (0, 0.012, 0.0), (1.7, 0.02, 5.0), '#c94d4d')
    V(sc, (0, 0.016, 0.0), (1.4, 0.02, 5.0), '#e07a5f')
    frame_pic(sc, -1.75, 2.15, 2.44); frame_pic(sc, 1.75, 2.3, 2.44, 0.7, 0.6, '#ffd9a0')
    V(sc, (1.9, 0.5, 2.2), (0.9, 1.0, 0.45), '#8a5a33')                       # side table + trophies
    for k, x in enumerate((1.65, 1.95, 2.2)):
        sc.cyl((x, 1.12, 2.2), 0.07, 0.03, '#5a3520', SMOOTH); sc.cap((x, 1.15, 2.2), (x, 1.3, 2.2), 0.03, '#f4c430', 0.09, mat=SMOOTH)
    V(sc, (-1.75, 0.3, 2.2), (0.36, 0.6, 0.36), '#c0673a'); sc.ell((-1.75, 0.95, 2.2), (0.36, 0.45, 0.32), '#3f9a3a', SMOOTH)
    for k in range(3):                                                          # hockey sticks in the corner
        sc.cap((-2.6 + 0.16 * k, 0.05, 1.9), (-2.75 + 0.2 * k, 1.9, 2.3), 0.03, ['#c98a4b', '#222228', '#e8c26a'][k], mat=SMOOTH)


def bedroom(sc, t):
    room(sc, '#7f8fd8', '#8a6a4a', 3.4, 2.8)
    V(sc, (0, 0.3, 1.4), (2.6, 0.6, 1.5), '#7a5232'); V(sc, (0, 0.68, 1.4), (2.5, 0.2, 1.4), '#f4f1ea')
    V(sc, (0.35, 0.8, 1.35), (1.75, 0.12, 1.42), '#7d3cff'); V(sc, (-1.05, 0.86, 1.5), (0.4, 0.2, 0.9), '#ffffff')
    V(sc, (0, 1.25, 2.2), (2.7, 1.3, 0.12), '#7a5232')
    V(sc, (-0.85, 3.05, 2.68), (1.1, 0.75, 0.04), '#ffffff'); V(sc, (-0.85, 3.05, 2.65), (1.0, 0.65, 0.02), '#7d3cff')
    label(sc, (-0.85, 3.05, 2.6), 'GOALIE #1', 0.17)
    V(sc, (1.2, 2.6, 2.68), (1.3, 1.1, 0.05), '#f4f2ec'); V(sc, (1.2, 2.6, 2.65), (1.1, 0.9, 0.02), '#30406a')
    for k in range(5):
        V(sc, (0.8 + 0.2 * k, 2.7 + 0.15 * (k % 2), 2.63), (0.05, 0.05, 0.01), '#fff6c8', glow=True)
    V(sc, (2.1, 0.4, 1.9), (0.7, 0.8, 0.6), '#8a5a33')
    sc.cyl((2.1, 0.95, 1.9), 0.05, 0.15, '#f4c430', SMOOTH); sc.cap((2.1, 1.1, 1.9), (2.1, 1.4, 1.9), 0.26, '#fff1c0', 0.15, mat=EMIT)


def big_ground(sc, col):
    sc.box((0, -0.5, 14), (30, 0.5, 34), col, SMOOTH, round_=0.0)


def farm(sc, t):
    big_ground(sc, TOWN_G)
    V(sc, (0.0, 1.7, 8.0), (5.0, 3.4, 3.0), '#c0392b')
    for sg in (-1, 1):
        V(sc, (sg * 1.35, 3.9, 8.0), (3.2, 0.2, 3.3), '#6b3a2e', R=rotm(0, 0, -sg * 0.55))
    V(sc, (0, 3.6, 7.6), (2.6, 1.0, 2.2), '#c0392b')
    V(sc, (0, 1.1, 6.46), (1.6, 2.2, 0.06), '#ffffff'); V(sc, (0, 1.1, 6.42), (1.4, 2.0, 0.06), '#8a2a20')
    label(sc, (-0.45, 3.75, 6.3), 'FARM', 0.6, (1, 1, 1))
    for x in np.arange(-6, 7, 1.0):
        V(sc, (x, 0.5, 4.6), (0.12, 1.0, 0.12), '#f4f2ec')
    for y in (0.4, 0.8):
        V(sc, (0, y, 4.6), (13, 0.12, 0.06), '#f4f2ec')
    for x, z in ((-2.7, 3.2), (2.9, 1.6), (-3.2, 0.8)):
        V(sc, (x, 0.35, z), (1.0, 0.7, 0.7), '#e8c25a')
        V(sc, (x, 0.35, z), (0.1, 0.72, 0.72), '#c0392b')
    vtree(sc, -4.5, 8, 1.5, 1); vtree(sc, 6.2, 9, 1.4, 2); vtree(sc, -7, 11, 1.6, 0)


def cactus(sc, x, z, s=1.0):
    g = '#3f9a4a'
    sc.cap((x, 0, z), (x, 1.9 * s, z), 0.22 * s, g, mat=SMOOTH)
    sc.cap((x, 0.9 * s, z), (x + 0.6 * s, 0.9 * s, z), 0.14 * s, g, mat=SMOOTH); sc.cap((x + 0.6 * s, 0.9 * s, z), (x + 0.6 * s, 1.5 * s, z), 0.14 * s, g, mat=SMOOTH)
    sc.cap((x, 1.2 * s, z), (x - 0.5 * s, 1.2 * s, z), 0.13 * s, g, mat=SMOOTH); sc.cap((x - 0.5 * s, 1.2 * s, z), (x - 0.5 * s, 1.7 * s, z), 0.13 * s, g, mat=SMOOTH)


def desert(sc, t):
    big_ground(sc, '#ecc070')
    for x, z, r, h in ((-6, 12, 7, 2.2), (5, 15, 9, 3.0), (0, 22, 14, 4)):
        sc.ell((x, -0.2, z), (r, h, 4), '#e2b05c', SMOOTH)
    cactus(sc, 2.3, 4.0, 1.2); cactus(sc, -3.0, 6.5, 1.5); cactus(sc, 3.8, 8.0, 1.6)
    for x, z in ((-1.9, 1.0), (1.8, 0.2), (-2.6, 3.0)):
        sc.ell((x, 0.05, z), (0.3, 0.2, 0.25), '#b98a55', SMOOTH)


def pine(sc, x, z, s=1.0):
    V(sc, (x, 0.4 * s, z), (0.25 * s, 0.8 * s, 0.25 * s), '#6b4226')
    for k in range(3):
        sc.cap((x, (0.9 + 0.65 * k) * s, z), (x, (1.5 + 0.7 * k) * s, z), (0.75 - 0.2 * k) * s, '#2f7a4a', 0.05, mat=SMOOTH)
        sc.cyl((x, (0.95 + 0.65 * k) * s, z), (0.62 - 0.18 * k) * s, 0.05 * s, '#ffffff', SMOOTH, round_=0.02)


def snowland(sc, t, n=60):
    big_ground(sc, '#f4f8ff')
    for x, z, r, h in ((-6, 17, 5, 7), (4, 20, 6, 9), (10, 17, 5, 6)):
        sc.cap((x, 0, z), (x, h, z), r, '#8ea4c0', 0.3, mat=SMOOTH); sc.cap((x, h * 0.62, z), (x, h + 0.1, z), r * 0.42, '#ffffff', 0.3, mat=SMOOTH)
    for x, z, s in ((-2.8, 4, 1.1), (2.7, 5, 1.3), (-4.5, 8, 1.5), (4.8, 9, 1.4), (0.3, 10, 1.2)):
        pine(sc, x, z, s)
    rng = np.random.default_rng(4)
    for k in range(n):
        x, z, ph = rng.uniform(-3, 3), rng.uniform(-2.5, 4), rng.uniform(0, 5)
        V(sc, (x + 0.2 * math.sin(t * 2 + k), 5 - ((t * 1.6 + ph) % 5), z), (0.06, 0.06, 0.06), '#ffffff')


def bank(sc, t):
    room(sc, '#9fb0bf', '#c9ccd2', 3.4, 3.0)
    R = rotm(0, math.pi / 2, 0)
    sc.cyl((1.0, 1.95, 2.8), 1.35, 0.12, '#6a7682', SMOOTH, round_=0.05, R=R)
    sc.cyl((1.0, 1.95, 2.66), 1.1, 0.08, '#b9c4ce', SMOOTH, round_=0.05, R=R)
    for k in range(3):
        a = k * math.pi / 3 + t * 1.2
        sc.cap((1.0 - 0.5 * math.cos(a), 1.95 - 0.5 * math.sin(a), 2.5), (1.0 + 0.5 * math.cos(a), 1.95 + 0.5 * math.sin(a), 2.5), 0.045, '#f4c430', mat=SMOOTH)
    sc.cyl((1.0, 1.95, 2.48), 0.16, 0.05, '#f4c430', SMOOTH, R=R)
    signboard(sc, (0.0, 3.95, 2.86), 1.7, 0.3, '#1f3a5a', 'TOWN BANK', (1, 0.9, 0.5), 0.36)
    for bx, bz, n in ((2.5, 1.2, 4), (-2.7, 1.9, 3)):                           # gold bar stacks
        for r in range(n):
            for k in range(n - r):
                V(sc, (bx + (k - (n - r - 1) / 2) * 0.36, 0.1 + 0.19 * r, bz), (0.32, 0.17, 0.5), '#f4c430')


def carwash(sc, t):
    room(sc, '#7fd0e8', '#8a97a5', 3.4, 3.0)
    for k in range(6):
        V(sc, (-2.9 + 1.16 * k, 2.2, 2.85), (0.5, 4.2, 0.04), '#ffffff' if k % 2 else '#4fb0d8')
    signboard(sc, (0.0, 3.95, 2.8), 1.7, 0.3, '#ff5a3c', 'CAR WASH', (1, 1, 1), 0.38)
    for x, c in ((-2.4, '#ff4d6d'), (2.5, '#2f7fd6')):                          # spinning brushes
        sc.cyl((x, 1.4, 1.5), 0.42, 1.4, c, SMOOTH, round_=0.05)
        for k in range(10):
            a = k / 10 * 2 * math.pi + t * 9
            sc.cap((x + 0.55 * math.cos(a), 0.1, 1.5 + 0.55 * math.sin(a)), (x + 0.55 * math.cos(a), 2.7, 1.5 + 0.55 * math.sin(a)), 0.07, vc.shade(c, 1.15), mat=SMOOTH)
    rng = np.random.default_rng(5)
    for k in range(34):                                                         # foam
        x, z = rng.uniform(-3, 3), rng.uniform(-0.6, 2.6)
        r = rng.uniform(0.12, 0.3)
        if abs(x) < 0.9 and z < 1.2:
            continue
        sc.ell((x, r * 0.5, z), (r, r * 0.8, r), '#ffffff', SMOOTH)
    for k in range(14):                                                         # bubbles
        x, z, ph = rng.uniform(-2, 2), rng.uniform(-0.8, 1.8), rng.uniform(0, 4)
        sc.ell((x + 0.1 * math.sin(t * 3 + k), (t * 0.9 + ph) % 4, z), (0.08,) * 3, '#dff6ff', SMOOTH)


def barn(sc, t, guests=True, wall=True, cake=True, seed=0):
    """goat birthday: red plank barn, hay, bunting, fairy lights, a cake and goats in party hats."""
    if wall:
        room(sc, '#b5563f', '#d8b25e', 3.4, 2.8)
        for k in range(9):
            V(sc, (-3.2 + 0.8 * k, 2.2, 2.69), (0.05, 4.4, 0.03), '#94432f')
        signboard(sc, (0.0, 4.1, 2.62), 1.75, 0.27, '#ffffff', 'HAPPY 3rd, DENISE', (0.85, 0.2, 0.35), 0.26)
    for k in range(13):                                                         # fairy lights
        x = -3.1 + 0.52 * k
        sc.ell((x, 3.35 - 0.28 * math.sin((k % 6) / 6 * math.pi), 2.5), (0.07, 0.09, 0.07), '#fff1b0' if (int(t * 3) + k) % 3 else '#ffb84d', EMIT)
    for x, z in ((-2.75, 1.9), (2.8, 1.9), (-2.9, 0.4)):
        V(sc, (x, 0.35, z), (0.95, 0.7, 0.8), '#e8c25a'); V(sc, (x, 0.35, z), (0.96, 0.08, 0.82), '#c79a35')
    V(sc, (2.75, 0.95, 1.9), (0.8, 0.5, 0.7), '#e8c25a')
    for k, (x, z, c) in enumerate(((-2.6, 1.8, '#ff4d6d'), (-2.3, 2.1, '#ffd23f'), (2.5, 2.2, '#2f7fd6'))):
        balloon(sc, x, 2.6 + 0.15 * k, z, c, t, k)


def cake_table(sc, x, z, t):
    V(sc, (x, 0.45, z), (1.0, 0.9, 0.7), '#ffffff'); V(sc, (x, 0.82, z), (1.06, 0.12, 0.76), '#ff8fd1')
    sc.cyl((x, 1.05, z), 0.34, 0.14, '#fff1e0', SMOOTH, round_=0.03); sc.cyl((x, 1.28, z), 0.24, 0.1, '#ff8fd1', SMOOTH, round_=0.03)
    for k in range(3):
        cx = x - 0.13 + 0.13 * k
        sc.cap((cx, 1.38, z), (cx, 1.55, z), 0.02, '#2f7fd6', mat=SMOOTH)
        sc.ell((cx, 1.61, z), (0.03, 0.05 + 0.01 * math.sin(t * 20 + k), 0.03), '#ffb030', EMIT)


def ice(sc, t, z0=0.0, back=9.0, crowd_=True, sign='THE FINAL'):
    """hockey rink: white ice, red line, boards with a purple/yellow crowd behind."""
    sc.box((0, -0.05 - 0.0, z0 + back / 2 - 3), (9, 0.05, back / 2 + 4), '#eef8ff', SMOOTH, round_=0.0)
    V(sc, (0, 0.005, z0 + 2.4), (18, 0.01, 0.16), '#e8322b'); V(sc, (0, 0.005, z0 + 5.0), (18, 0.01, 0.2), '#2f7fd6')
    V(sc, (0, 0.55, z0 + back), (18, 1.1, 0.16), '#ffffff'); V(sc, (0, 1.12, z0 + back), (18, 0.1, 0.2), '#e8322b'); V(sc, (0, 0.12, z0 + back), (18, 0.24, 0.18), '#ffd23f')
    rng = np.random.default_rng(9)
    for r in range(3):
        V(sc, (0, 0.6 + 0.6 * r, z0 + back + 1.0 + 0.95 * r), (18, 1.2, 0.95), '#5a6a86')
        if crowd_:
            for k in range(11):
                p = rperson(rng)
                p['shirt'] = ['#7d3cff', '#ffd23f', '#ffffff'][rng.integers(3)]; p['jacket'] = None
                noob(sc, (-6.0 + 1.2 * k + 0.6 * (r % 2), 1.2 + 0.6 * r, z0 + back + 0.95 + 0.95 * r), 0.7, 0, mood='smile',
                     arm=2.4 + 0.3 * math.sin(t * 11 + k), arm2=2.4 + 0.3 * math.sin(t * 10 + k * 2), jump=abs(math.sin(t * 6 + k + r)) * 0.15, **p)
    sc.box((0, 3.6, z0 + back + 4.2), (12, 3.6, 0.1), '#2b3358', SMOOTH, round_=0.0)
    if sign:
        signboard(sc, (0, 4.7, z0 + back + 0.6), 2.1, 0.4, '#7d3cff', sign, (1, 1, 1), 0.44)


def net(sc, x, z, s=1.0):
    sc.push((x, 0, z), None, s)
    for sx in (-1.15, 1.15):
        sc.cap((sx, 0, 0), (sx, 1.75, 0), 0.06, '#e8322b', mat=SMOOTH); sc.cap((sx, 0, 0.9), (sx, 1.75, 0), 0.03, '#e8e8f0', mat=SMOOTH)
    sc.cap((-1.15, 1.75, 0), (1.15, 1.75, 0), 0.06, '#e8322b', mat=SMOOTH)
    for k in range(9):
        x_ = -1.0 + 0.25 * k
        sc.cap((x_, 0, 0.9), (x_, 1.75, 0), 0.012, '#ffffff', mat=SMOOTH)
    for k in range(6):
        y = 0.28 * k + 0.1
        sc.cap((-1.15, y, 0.9 * (1 - y / 1.75)), (1.15, y, 0.9 * (1 - y / 1.75)), 0.012, '#ffffff', mat=SMOOTH)
    sc.pop()


def trophy(sc, p, s=1.0, t=0.0):
    x, y, z = p
    V(sc, (x, y + 0.1 * s, z), (0.4 * s, 0.2 * s, 0.4 * s), '#5a3520')
    sc.cap((x, y + 0.2 * s, z), (x, y + 0.45 * s, z), 0.06 * s, '#f4c430', mat=SMOOTH)
    sc.cap((x, y + 0.5 * s, z), (x, y + 0.9 * s, z), 0.13 * s, '#f4c430', 0.27 * s, mat=SMOOTH)
    for sx in (-1, 1):
        sc.cap((x + sx * 0.2 * s, y + 0.85 * s, z), (x + sx * 0.38 * s, y + 0.7 * s, z), 0.035 * s, '#f4c430', mat=SMOOTH)
        sc.cap((x + sx * 0.38 * s, y + 0.7 * s, z), (x + sx * 0.14 * s, y + 0.5 * s, z), 0.035 * s, '#f4c430', mat=SMOOTH)
    sparkle(sc, (x, y + 0.75 * s, z - 0.3), t, 6, 0.5 * s, 1.2)


def puck(sc, p, t=0.0):
    sc.cyl(p, 0.11, 0.04, '#1c1c22', SMOOTH, round_=0.01, R=rotm(t * 9, 0.6, 0.3))


def bathroom(sc, t):
    room(sc, '#a8e0e8', '#eef4f6', 3.4, 2.8)
    for k in range(8):
        V(sc, (-3.1 + 0.88 * k, 2.0, 2.69), (0.03, 4.0, 0.02), '#ffffff')
    for k in range(5):
        V(sc, (0, 0.5 + 0.8 * k, 2.69), (6.8, 0.03, 0.02), '#ffffff')
    sc.box((-1.9, 0.45, 1.6), (0.95, 0.42, 0.55), '#ffffff', SMOOTH, round_=0.15)
    for k in range(9):
        sc.ell((-2.6 + 0.18 * k, 0.92 + 0.05 * math.sin(t * 4 + k), 1.5 + 0.12 * (k % 3)), (0.17, 0.15, 0.17), '#ffffff', SMOOTH)
    vc.duck(sc, (-1.7, 0.98, 1.2), 0.45, 0.2, body='#ffd23f', t=t)
    V(sc, (2.4, 0.9, 2.3), (0.9, 0.15, 0.6), '#ffffff'); V(sc, (2.4, 0.4, 2.3), (0.3, 0.8, 0.3), '#ffffff')
    V(sc, (2.4, 2.2, 2.62), (0.8, 1.0, 0.05), '#dff3ff')


def mayor(sc, pos, s=0.98, yaw=0.0, ducky=True, **kw):
    kk = dict(MAYOR); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    if ducky:
        h = np.array(a['hand-1'], float); f, r = fvec(yaw)
        vc.duck(sc, tuple(h + f * 0.15 + np.array([0, -0.05, 0])), 0.42, yaw, body='#ffd23f')
    return a


def postcard(sc, x, y, z, kind, t, tilt=0.0, k=0):
    sc.push((x, y, z), rotm(0, 0, tilt), 1.0)
    V(sc, (0, 0, 0), (1.3, 1.0, 0.03), '#ffffff')
    sky_, gr = {'desert': ('#ffd9a0', '#e8b765'), 'snow': ('#a8d8ff', '#ffffff'), 'beach': ('#8fe0ff', '#f3dca0')}[kind]
    V(sc, (0, 0.08, -0.025), (1.18, 0.74, 0.02), sky_); V(sc, (0, -0.18, -0.04), (1.18, 0.24, 0.02), gr)
    if kind == 'desert':
        sc.cap((0.4, -0.12, -0.06), (0.4, 0.25, -0.06), 0.045, '#3f9a4a', mat=SMOOTH); sc.cap((0.4, 0.05, -0.06), (0.52, 0.12, -0.06), 0.03, '#3f9a4a', mat=SMOOTH)
    elif kind == 'snow':
        sc.cap((0.35, -0.08, -0.045), (0.35, 0.3, -0.045), 0.22, '#8ea4c0', 0.02, mat=SMOOTH)
    else:
        V(sc, (0, -0.02, -0.045), (1.18, 0.12, 0.02), '#2fa8d8'); sc.ell((0.4, 0.3, -0.04), (0.1, 0.1, 0.01), '#ffd23f', EMIT)
    noob(sc, (-0.2, -0.24, -0.17), 0.24, 0.0, **dict(MAYOR, mood=['flat', 'sad', 'smile'][k % 3], pose=['shrug', None, 'wave'][k % 3]))
    PL(sc, (0, -0.4, -0.05), ['SEND TOWEL', 'TOWEL??', 'STILL NO TOWEL'][k % 3], 0.115, (0.75, 0.1, 0.15))
    sc.ell((0, 0.46, -0.05), (0.05, 0.05, 0.05), '#e8322b', SMOOTH)
    sc.pop()


def clock_tower(sc, x, z, t, hh, mm, y=5.0, s=1.0):
    V(sc, (x, y / 2, z), (2.4 * s, y, 2.0 * s), '#d8b48a'); V(sc, (x, y + 1.3 * s, z), (2.8 * s, 2.9 * s, 2.3 * s), '#e8c8a0')
    V(sc, (x, y + 2.85 * s, z), (3.2 * s, 0.25 * s, 2.7 * s), '#7a3b2e')
    sc.cap((x, y + 2.95 * s, z), (x, y + 4.4 * s, z), 1.5 * s, '#7a3b2e', 0.05, mat=SMOOTH)
    zf = z - 1.18 * s; cy = y + 1.4 * s
    R = rotm(0, math.pi / 2, 0)
    sc.cyl((x, cy, zf), 1.18 * s, 0.05, '#7a3b2e', SMOOTH, R=R); sc.cyl((x, cy, zf - 0.05), 1.05 * s, 0.03, '#fffdf2', SMOOTH, R=R)
    for k in range(12):
        a = k / 12 * 2 * math.pi
        V(sc, (x + 0.88 * s * math.sin(a), cy + 0.88 * s * math.cos(a), zf - 0.1), (0.07 * s, 0.17 * s, 0.02), '#2a2a30', R=rotm(0, 0, -a))
    for a, L, w in (((hh % 12 + mm / 60) / 12 * 2 * math.pi, 0.5, 0.06), (mm / 60 * 2 * math.pi, 0.8, 0.045)):
        sc.cap((x, cy, zf - 0.13), (x + L * s * math.sin(a), cy + L * s * math.cos(a), zf - 0.13), w * s, '#e8322b' if L > 0.6 else '#2a2a30', mat=SMOOTH)


def padlock(sc, p, s=1.0, tilt=0.0):
    sc.push(p, rotm(0, 0, tilt), s)
    pts = [(-0.28, 0.2, 0), (-0.28, 0.55, 0), (-0.14, 0.75, 0), (0.14, 0.75, 0), (0.28, 0.55, 0), (0.28, 0.2, 0)]
    for a, b in zip(pts[:-1], pts[1:]):
        sc.cap(a, b, 0.07, '#b9c4ce', mat=SMOOTH)
    sc.box((0, 0, 0), (0.45, 0.33, 0.14), '#f4c430', SMOOTH, round_=0.07)
    sc.ell((0, 0.04, -0.15), (0.08, 0.08, 0.02), '#2a2a30', SMOOTH); V(sc, (0, -0.08, -0.15), (0.06, 0.18, 0.02), '#2a2a30')
    sc.pop()


# ---------------------------------------------------------------- shots
TINT, SPEED = {}, {(10, 0): 1, (8, 0): 1}
for key in [(4, 0), (4, 1), (4, 2), (15, 1), (16, 0), (16, 1)]:
    TINT[key] = 0.62


def build_shot(i, part, dur):
    off = shot_off(i, part)

    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        rbxcast.KNOCK = 0.0
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        key = (i, part)
        wl = lambda w: WT[i][w][1] - off                                       # word start in shot time
        # ------------------------------------------------ 0: the rule
        if key in ((0, 0), (0, 1)):
            street(sc, t + off, 0)
            crowd(sc, t + off, 1, n=20, xr=(-8, 8), pets=0.6, far=6, near=1.0)
            V(sc, (0.0, 1.75, -1.02), (3.3, 3.3, 0.5), '#ffb04d'); V(sc, (0.0, 3.5, -1.1), (3.6, 0.22, 0.8), '#7a3b2e')     # little shop
            signboard(sc, (0.0, 3.13, -1.34), 1.3, 0.2, '#7a3b2e', 'SNACKS', (1, 0.92, 0.6), 0.28)
            for sx in (-1.28, 1.28):
                V(sc, (sx, 1.6, -1.29), (0.55, 1.1, 0.04), '#dff3ff')
                V(sc, (sx, 1.0, -1.4), (0.6, 0.12, 0.2), '#8a5a33')
            man = dict(skin='#e2a873', shirt='#2f7fd6', pants='#3a3a3a', hat='hair', hair='#3b2414')
            if part == 0:
                op = slam_op(t, wl(6) + 0.05, 1.35)
                door(sc, 0.0, -1.42, op, '#2fa86a', 'hall', t=t, y=0.12, shake=1.0 if wl(6) + 0.15 < t < wl(6) + 0.45 else 0)
                noob(sc, (0.95, 0.12, -2.25), 0.95, 0.3, mood='angry', pose='point' if t < wl(6) + 0.35 else None, look=(-0.4, 0), **man)
                return (sc,) + zoom_in(t, dur, (0.1, 2.0, -7.9), (0.15, 1.6, -1.8))
            op = open_op(t, 0.1, 1.55)
            door(sc, 0.0, -1.42, op, '#2fa86a', 'beach', t=t, y=0.12)
            noob(sc, (1.05, 0.12, -2.3), 0.95, 0.75, mood='shock', arm=0.7, arm2=0.7, look=(-0.5, 0.1), **man)
            if t > 0.17:                                                        # it walks out once the door is open
                k = min(1, (t - 0.17) / 0.3)
                vc.duck(sc, (0.1, 0.12, -1.6 - 0.7 * k), 0.8, 0.1, t=t, talk=tk(t, 0, 12))
                label(sc, (0.1, 1.25, -2.2), 'oh. hello.', 0.16, kind='bubble')
            return (sc,) + cam((-0.6, 1.9, -8.3), (0.35, 1.65, -1.8), t, dur, 0.14, 0.008, 47)
        # ------------------------------------------------ 1: teens
        if key == (1, 0):
            room(sc, '#ffe3b0', '#d8d2c4', 3.4, 2.8)
            V(sc, (-2.0, 0.5, 2.2), (2.4, 1.0, 0.8), '#f4f1ea'); V(sc, (-2.0, 1.04, 2.2), (2.5, 0.08, 0.9), '#6b4226')
            V(sc, (2.5, 1.1, 2.2), (0.95, 2.2, 0.8), '#9fd8d0'); V(sc, (-2.0, 2.5, 2.5), (2.2, 0.8, 0.4), '#f4f1ea')
            sc.cyl((-1.6, 1.2, 2.0), 0.2, 0.12, '#e8322b', SMOOTH)
            door(sc, 0.55, 2.55, open_op(t, 0.05, 1.3), '#e8322b', 'farm', t=t, hinge=1)
            noob(sc, (-1.75, 0, 0.9), 0.95, -0.7, mood='shock', arm=0.5, arm2=0.5, look=(0.4, 0), **dict(TEEN, shirt='#ffd23f', jacket=None, hat='long', hair='#1a1410'))
            z = 0.6 + 1.1 * u
            noob(sc, (0.4, 0, 0.2 + 0.5 * u), 0.95, 0.15, mood='angry', arm=2.3 + 0.4 * math.sin(t * 15), arm2=2.3 + 0.4 * math.sin(t * 15 + 2), talk=tk(t, 0, 15), **TEEN)
            return (sc,) + cam((0.3, 1.9, -5.8), (0.2, 1.6, 1.0), t, dur, 0.16, 0.012, 46)
        if key == (1, 1):
            farm(sc, t)
            door(sc, 0.9, 1.9, 1.2, '#e8322b', 'hall', t=t, hinge=1)
            noob(sc, (0.1, 0, -0.1), 0.95, 0.0, mood='shock' if t < 0.7 else 'flat', arm=0.2, arm2=0.2, look=(0.4 * math.sin(t * 5), 0), **TEEN)
            vc.cow(sc, (-1.15, 0, 0.5), 0.95, -0.7, t=t, talk=tk(t, 0, 7)); vc.pig(sc, (1.25, 0, -0.5), 0.8, 0.5, t=t)
            vc.cow(sc, (-2.6, 0, 3.6), 0.9, -0.3, t=t); vc.duck(sc, (-0.9, 0, -1.2), 0.6, -0.3, t=t)
            label(sc, (0.75, 2.5, -0.1), 'mom?', 0.17, kind='bubble')
            return (sc,) + cam((0.2, 1.7, -6.6), (0.0, 1.5, 0.2), t, dur, 0.15, 0.008, 47)
        # ------------------------------------------------ 2: the mayor
        if key == (2, 0):
            bathroom(sc, t)
            s0 = wl(2)
            op = slam_op(t, s0 + 0.1, 1.3)
            door(sc, 0.75, 2.5, op, '#2f7fd6', 'hall', t=t, hinge=1, shake=1.0 if s0 + 0.2 < t < s0 + 0.55 else 0)
            mayor(sc, (0.2, 0, 0.9), 0.98, -0.35 if t < s0 + 0.3 else 0.1, mood='angry', talk=0.0, arm=0.2,
                  pose='point' if t < s0 + 0.35 else None, arm2=0.6, look=(0.2, 0))
            label(sc, (0.2, 2.95, 0.9), 'I SAID NO CALLS', 0.17, kind='bubble')
            return (sc,) + cam((-0.3, 1.9, -4.6), (0.1, 1.6, 1.0), t, dur, 0.16, 0.008, 47)
        if key == (2, 1):
            room(sc, '#cfd8e6', '#8a6a4a', 3.4, 2.4)
            V(sc, (0, 2.1, 2.2), (3.3, 3.2, 0.08), '#8a5a33'); V(sc, (0, 2.1, 2.15), (3.1, 3.0, 0.06), '#d9a866')
            signboard(sc, (0, 3.45, 2.08), 1.25, 0.17, '#1f3a5a', "WHERE'S THE MAYOR?", (1, 0.92, 0.6), 0.19)
            postcard(sc, -0.72, 2.72, 2.06, 'desert', t, 0.07, 0); postcard(sc, 0.75, 2.55, 2.06, 'snow', t, -0.06, 1)
            k = min(1, t / 0.35); postcard(sc, 0.1, 1.45 - 0.5 * (1 - k), 2.02 - 0.5 * (1 - k), 'beach', t, 0.04, 2)
            noob(sc, (-1.05, 0, 0.9), 0.9, math.pi - 0.6, mood='flat', arm=0.1, arm2=2.0 * k, **dict(GRAN, shirt='#2f6a3a', stripes=False, pants='#2a2a30'))
            return (sc,) + cam((0.25, 2.25, -4.0), (0.0, 2.15, 2.0), t, dur, 0.12, 0.005, 46)
        # ------------------------------------------------ 3: Frankie
        if key == (3, 0):
            ice(sc, t, 0, 7.0, sign='GO FRANKIE'); net(sc, 0, 0.9, 1.15)
            k = min(1, t / 0.75)
            a = frankie(sc, (0.05, 0, 0.0), 0.95, 0.0, pad=True, mood='angry', arm=0.6, arm2=0.6 + 0.85 * k, look=(0.5, 0.1))
            h = np.array(a['hand1'], float); glove(sc, tuple(h + [0, 0.1, -0.2]), 1.25)
            if t < 0.8:
                p0 = np.array([-1.0, 0.6, -5.0]); puck(sc, tuple(p0 * (1 - k) + (h + [0, 0.1, -0.35]) * k), t)
            else:
                sparkle(sc, tuple(h + [0, 0.1, -0.45]), t, 8, 0.42, 1.2)
            return (sc,) + cam((0.5, 1.5, -6.9), (0.5, 1.5, 0), t, dur, 0.18, 0.01, 47)
        if key == (3, 1):
            ice(sc, t, 0, 7.0, sign=None); net(sc, 0, 0.9, 1.15)
            a = frankie(sc, (0.0, 0, 0.0), 0.95, 0.0, mood='smug', pad=True, arm=0.9 + 0.5 * math.sin(t * 9), arm2=1.25 + 0.35 * math.sin(t * 9 + 2), look=(0, 0))
            h = np.array(a['hand1'], float); glove(sc, tuple(h + [0, 0.1, -0.12]), 1.1)
            for k in range(7):                                                  # pucks bouncing off
                kk = ((t * 1.5 + k * 0.31) % 1.0)
                sx = -1 if k % 2 else 1
                puck(sc, (sx * (0.4 + 1.3 * kk), 0.8 + 0.25 * k * 0.6 + 1.0 * kk - 1.6 * kk * kk, -0.6 - 1.4 * kk), t + k)
            return (sc,) + cam((-0.6, 1.0, -6.3), (0.35, 1.5, 0), t, dur, 0.14, 0.01, 47)
        if key == (3, 2):
            hallway(sc, t)
            door(sc, 0, 2.42, 0.0, FCOL, sign=SIGN0, t=t)
            arlo(sc, (0.05, 0, 0.75), 0.66, 0.1 if t > 0.5 else 0.6, mood='sad', arm=0.1, arm2=0.1, look=(0.1, 0.2))
            vc.dog(sc, (1.05, 0, 0.7), 0.62, 0.5, fur='#e8b85a', belly='#fbe6c0', ear='#a8703f', t=t)
            return (sc,) + cam((0.3, 1.55, -4.2), (0.1, 1.35, 1.2), t, dur, 0.16, 0.005, 46)
        # ------------------------------------------------ 4: five knocks
        if key == (4, 0):
            hallway(sc, t)
            rbxcast.KNOCK = knocks(t, 0.35, 5, 0.19)
            door(sc, 0, 2.42, 0.0, FCOL, sign=SIGN0, t=t, shake=0.5 * rbxcast.KNOCK)
            arlo(sc, (0.3, 0, 1.75), 0.66, math.pi + 0.75, mood='smile', pose='knock', look=(0, 0.2), **dict(shirt='#9fc5e8', pants='#9fc5e8', stripes='#ffffff'))
            vc.dog(sc, (-0.95, 0, 0.9), 0.62, -0.5, fur='#e8b85a', belly='#fbe6c0', ear='#a8703f', t=t)
            return (sc,) + cam((1.9, 1.5, -2.9), (0.1, 1.2, 1.9), t, dur, 0.16, 0.005, 46)
        if key == (4, 1):
            room(sc, '#d9b0c8', '#8a5a43', 3.4, 2.6)
            rbxcast.KNOCK = knocks(t, 0.05, 5, 0.19); kk = rbxcast.KNOCK
            door(sc, 0.75, 2.42, 0.0, '#e08a3c', t=t, shake=kk, hinge=1)
            frame_pic(sc, -1.2, 2.6 + 0.02 * kk, 2.44, 0.8, 0.6)
            V(sc, (-1.2, 0.45, 1.5), (1.2, 0.5, 1.0), '#6a4fa0'); V(sc, (-1.2, 1.0, 1.95), (1.2, 0.9, 0.25), '#6a4fa0')
            for sx in (-0.65, 0.65):
                V(sc, (-1.2 + sx, 0.65, 1.5), (0.2, 0.7, 1.0), '#5a3f90')
            noob(sc, (-1.05, -0.3 + 0.12 * kk, 1.25), 0.88, -0.3, sit=True, mood='flat', lid=0.4, arm=0.1, arm2=0.1, look=(0.6, 0.1), **GRAN)
            vc.cat(sc, (0.45, 0.35 * kk, 0.7), 0.85, -0.2, fur='#f4f1ec', stripes='#e8a04c', t=t)
            label(sc, (-0.8, 2.35, 1.2), 'there he goes', 0.17, kind='bubble')
            return (sc,) + cam((0.0, 1.8, -5.2), (-0.35, 1.45, 1.4), t, dur, 0.14, 0.006, 47)
        if key == (4, 2):
            bedroom(sc, t)
            a = frankie(sc, (0.1, 0.02, 0.55), 0.95, 0.12, sit=True, mood='smug', arm=0.1, arm2=-0.12, hold=0.55, look=(0, -0.4), lid=0.25)
            h = np.array(a['head'], float)                                      # headphones
            for sx in (-1, 1):
                sc.ell(tuple(h + [sx * 0.29, 0.0, 0]), (0.08, 0.14, 0.14), '#ff4d6d', SMOOTH)
            sc.cap(tuple(h + [-0.29, 0.1, 0]), tuple(h + [-0.17, 0.37, 0]), 0.04, '#ff4d6d', mat=SMOOTH); sc.cap(tuple(h + [-0.17, 0.37, 0]), tuple(h + [0.17, 0.37, 0]), 0.04, '#ff4d6d', mat=SMOOTH); sc.cap(tuple(h + [0.17, 0.37, 0]), tuple(h + [0.29, 0.1, 0]), 0.04, '#ff4d6d', mat=SMOOTH)
            hh = a['hand1']; phone(sc, (hh[0], hh[1] + 0.14, hh[2] - 0.08), math.pi, 1.5, 0.5)
            return (sc,) + cam((0.5, 1.9, -3.9), (0.1, 1.45, 0.8), t, dur, 0.18, 0.005, 46)
        # ------------------------------------------------ 5: the slam
        if key == (5, 0):
            hallway(sc, t)
            op = open_op(t, 0.05, 1.45)
            door(sc, 0, 2.42, op, FCOL, 'light', t=t)
            frankie(sc, (0.05, 0, 1.75), 0.95, 0.1, mood='angry', talk=0.4 + 0.5 * tk(t), arm=0.35, arm2=0.5 + 0.2 * math.sin(t * 9), look=(0, -0.5))
            arlo(sc, (0.55, 0, 0.35), 0.66, math.pi - 0.5, mood='smile', arm=0.1, arm2=0.3)
            return (sc,) + cam((-0.6, 1.7, -4.0), (0.15, 1.45, 1.5), t, dur, 0.18, 0.008, 47)
        if key == (5, 1):
            hallway(sc, t)
            s0 = 0.0
            op = slam_op(t, wl(7) - 0.12, 1.45)
            sh = 1.0 if wl(7) < t < wl(7) + 0.4 else 0
            door(sc, 0, 2.42, op, FCOL, 'light', sign=SIGN0, t=t, shake=sh)
            if op > 0.7:
                frankie(sc, (0.05, 0, 1.95), 0.95, 0.0, mood='angry', pose='point')
            arlo(sc, (0.1, 0, 0.6), 0.7, 0.35, mood='shock' if t > wl(7) - 0.1 else 'smile', arm=0.4, arm2=0.4, look=(-0.2, 0.2), jump=0.25 * max(0, math.sin(min(1, max(0, t - wl(7)) / 0.3) * math.pi)))
            return (sc,) + cam((0.4, 1.4, -3.2), (0.1, 1.25, 1.0), t, dur, 0.16, 0.012, 46)
        # ------------------------------------------------ 6: he opens it anyway
        if key == (6, 0):
            hallway(sc, t)
            op = open_op(t, 0.12, 1.5, 0.45)
            door(sc, 0, 2.42, op, FCOL, 'desert', t=t)
            z = 1.0 + 0.75 * u
            arlo(sc, (0.15, 0, z), 0.68, math.pi + 0.25, gl=True, gs=1.0, mood='smile', arm=0.2, arm2=0.5, walk=t * 8, swing=0.5)
            return (sc,) + cam((1.0, 1.5, -3.6), (0.05, 1.3, 1.6), t, dur, 0.18, 0.006, 47)
        if key == (6, 1):
            desert(sc, t)
            door(sc, -0.55, 1.9, 1.3, FCOL, 'hall', t=t)
            a = arlo(sc, (0.0, 0, 0.0), 0.72, -0.1, mood='flat', arm=0.15, arm2=1.5, look=(0.5 * math.sin(t * 4), 0.1))
            h = np.array(a['hand1'], float); glove(sc, tuple(h + [0.0, 0.15, -0.12]), 1.25)
            sparkle(sc, tuple(h + [0, 0.2, -0.3]), t, 6, 0.4, 0.9)
            vc.bird(sc, (1.35, 0.0, 0.9), 0.8, 0.6, t=t)
            label(sc, (0.0, 2.05, 0), 'Frankie?', 0.17, kind='bubble')
            return (sc,) + cam((0.6, 1.15, -4.9), (0.42, 1.25, 0.3), t, dur, 0.15, 0.006, 47)
        # ------------------------------------------------ 7: lost / the deadline
        if key == (7, 0):
            snowland(sc, t)
            door(sc, 0.7, 2.0, 0.0, '#e8322b', t=t)
            x = -0.65 + 0.6 * u
            a = arlo(sc, (x, 0, 0.2), 0.7, -0.5, gl=True, gs=1.1, mood='sad', arm=0.2, arm2=0.7, walk=t * 7, swing=0.7, look=(0.5, 0))
            label(sc, (x, 2.0, 0.2), 'not here either', 0.17, kind='bubble')
            vc.bunny(sc, (-1.3, 0, 1.6), 0.8, -0.4, t=t, hop=t * 6)
            return (sc,) + cam((0.2, 1.6, -5.2), (0.0, 1.35, 0.6), t, dur, 0.14, 0.006, 47)
        if key == (7, 1):
            suburb(sc, t, 3)
            clock_tower(sc, 0, 1.2, t, 5, 30 + 6 * u, 3.6, 0.95)
            signboard(sc, (0, 3.05, 0.0), 1.45, 0.25, '#c8102e', 'DOORS LOCK AT 6', (1, 1, 1), 0.29)
            padlock(sc, (0.72, 4.05 + 0.05 * math.sin(t * 4), -0.6), 0.85, 0.15 * math.sin(t * 5))
            for k in range(3):
                vc.bird(sc, (-0.85 + 0.38 * k, 3.31, -0.1), 0.5, 0.3 - 0.3 * k, t=t)
            for k in range(4):
                bird(sc, -3 + 2.0 * k + t * 1.5, 7.0 + 0.3 * k, 5, t, k)
            return (sc,) + cam((-1.1, 1.8, -7.0), (0, 3.75, 0.6), t, dur, 0.14, 0.006, 50)
        # ------------------------------------------------ 8: locked in
        if key == (8, 0):
            hallway(sc, t)
            door(sc, 0, 2.42, 0.0, FCOL, sign=SIGN0, t=t)
            frankie(sc, (0.0, 0, 0.7), 0.95, -0.1, mood='angry', arm=0.15, arm2=1.1, hold=0.7, look=(0, 0))
            return (sc,) + cam((0.35, 1.75, -2.9), (0.0, 1.8, 0.7), t, dur, 0.3, 0.012, 44)
        if key == (8, 1):
            bank(sc, t)
            door(sc, -1.0, 1.9, open_op(t, 0.0, 1.5), '#e08a3c', 'hall', t=t)
            frankie(sc, (-0.75, 0, 0.6 - 0.2 * u), 0.95, -0.35, mood='shock', pose='lunge' if t < 0.35 else None, arm=0.5, arm2=0.5, look=(0.5, 0))
            noob(sc, (0.95, 0, 0.4), 0.92, 0.4, mood='flat', pose='shrug', look=(-0.5, 0), **GUARD)
            label(sc, (0.7, 2.7, 0.4), 'just missed him', 0.17, kind='bubble')
            return (sc,) + cam((0.4, 1.7, -5.3), (0.05, 1.6, 0.8), t, dur, 0.16, 0.012, 48)
        if key == (8, 2):
            carwash(sc, t)
            door(sc, 1.0, 1.9, open_op(t, 0.0, 1.5), '#e8322b', 'hall', t=t, hinge=1)
            a = frankie(sc, (0.65, 0, 0.5), 0.95, 0.35, mood='shock', arm=0.8, arm2=0.8, look=(-0.5, 0))
            h = np.array(a['head'], float)
            for k in range(6):
                sc.ell(tuple(h + [0.2 * math.cos(k), 0.33 + 0.07 * (k % 2), 0.17 * math.sin(k)]), (0.15, 0.13, 0.15), '#ffffff', SMOOTH)
            noob(sc, (-0.95, 0, 0.35), 0.92, -0.4, mood='smile', arm=0.1, arm2=2.0 + 0.3 * math.sin(t * 10), look=(0.4, 0), **WASHER)
            label(sc, (-0.6, 2.7, 0.3), 'just missed him', 0.17, kind='bubble')
            return (sc,) + cam((-0.4, 1.7, -5.3), (-0.1, 1.6, 0.8), t, dur, 0.16, 0.012, 48)
        if key == (8, 3):
            barn(sc, t)
            door(sc, 0.0, 2.5, open_op(t, 0.0, 1.5), '#2f7fd6', 'hall', t=t)
            frankie(sc, (0.1, 0, 1.45), 0.95, 0.0, mood='shock', arm=0.6, arm2=0.6, look=(0, -0.2))
            goat(sc, (-0.95, 0, 0.1), 0.72, -0.5, t, talk=tk(t, 0, 8)); goat(sc, (1.0, 0, 0.0), 0.72, 0.5, t, hat='#2f7fd6', talk=tk(t, 2, 7), fur='#c9a27a')
            goat(sc, (1.9, 0, 1.3), 0.7, 0.7, t, hat='#ffd23f', fur='#8a8a92')
            confetti(sc, t, 36, (-1.8, 1.8), (-0.5, 2.2), 3.6)
            return (sc,) + cam((0.2, 1.9, -5.2), (0.05, 1.85, 1.0), t, dur, 0.16, 0.012, 48)
        # ------------------------------------------------ 9: the turn
        if key == (9, 0):
            barn(sc, t); cake_table(sc, -1.45, 1.5, t)
            door(sc, 1.55, 2.5, 0.0, '#2f7fd6', t=t, hinge=1)
            a = noob(sc, (0.05, 0, 0.5), 0.95, 0.12, mood='smile', talk=speak(t), arm=0.2, arm2=0.2, hold=0.0, look=(0.2, 0), **GOATMOM)
            party_hat(sc, a, 0.95)
            goat(sc, (1.1, 0, 0.3), 0.72, 0.35, t, talk=0.0); goat(sc, (-1.05, 0, 0.0), 0.62, -0.4, t, hat='#2f7fd6', fur='#c9a27a')
            return (sc,) + cam((0.2, 1.9, -3.4), (0.1, 1.7, 0.5), t, dur, 0.16, 0.005, 46)
        if key == (9, 1):
            barn(sc, t)
            door(sc, 0.0, 2.5, 0.0, '#2f7fd6', t=t)
            frankie(sc, (0.0, 0, 0.6), 0.95, 0.05, mood='shock' if t < wl(11) + 0.15 else 'sad', arm=0.1, arm2=0.1, look=(0, 0))
            goat(sc, (-1.15, 0, 1.2), 0.7, -0.6, t, fur='#8a8a92', hat='#ffd23f'); goat(sc, (1.25, 0, 1.3), 0.7, 0.6, t)
            return (sc,) + cam((0.15, 1.95, -3.0), (0.0, 1.85, 0.6), t, dur, 0.34, 0.004, 44)
        # ------------------------------------------------ 10: the rink
        if key == (10, 0):
            suburb(sc, t, 3)
            clock_tower(sc, 0, 1.2, t, 5, 59, 3.6, 0.95)
            signboard(sc, (0, 3.05, 0.0), 1.45, 0.25, '#c8102e', 'DOORS LOCK AT 6', (1, 1, 1), 0.29)
            for k in range(4):
                bird(sc, -3 + 2.0 * k + t * 3, 7.0 + 0.3 * k, 5, t, k)
            return (sc,) + cam((0.8, 4.0, -4.2), (0, 5.15, 0.4), t, dur, 0.25, 0.02, 50)
        if key == (10, 1):
            # over Frankie's shoulder: the barn wall has a real opening and the rink is on the other side
            zw = 2.6
            sc.box((0, -0.035, 0.0), (5, 0.05, zw), '#d8b25e', SMOOTH, round_=0.0)
            for sx in (-1, 1):
                V(sc, (sx * 2.7, 2.6, zw), (3.8, 5.2, 0.16), '#a04a36')
                V(sc, (sx * 0.8, 1.42, zw - 0.02), (0.17, 2.84, 0.3), '#f7f4ea')
            V(sc, (0, 4.1, zw), (1.7, 2.4, 0.16), '#a04a36'); V(sc, (0, 2.86, zw - 0.02), (1.77, 0.18, 0.32), '#f7f4ea')
            sc.push((-0.72, 0, zw - 0.1), rotm(1.9, 0, 0), 1.0); sc.box((0.7, 1.33, 0), (0.69, 1.31, 0.045), '#2f7fd6', SMOOTH, round_=0.02); sc.pop()
            for k in range(9):
                sc.ell((-1.9 + 0.48 * k, 3.35 - 0.2 * math.sin(k * 1.3), zw - 0.2), (0.06, 0.08, 0.06), '#fff1b0', EMIT)
            sc.push((0, 0, zw + 0.1), None, 1.0)
            ice(sc, t, 0, 9.0, sign=None)
            sc.pop()
            for k, (x, z) in enumerate(((-0.35, 6.2), (1.0, 6.6), (-0.9, 9.0), (2.2, 8.6))):
                noob(sc, (x, 0, z), 0.95, 0.0, mood='smile', pose='cheer' if k % 2 else 'wave', arm=0.2, **TEAM[k])
            trophy(sc, (0.35, 0.9, 8.0), 1.5, t); V(sc, (0.35, 0.45, 8.0), (0.8, 0.9, 0.8), '#7d3cff')
            frankie(sc, (0.95, 0, 1.1 + 0.3 * u), 0.95, math.pi + 0.35, mood='shock', arm=0.35, arm2=0.35)
            return (sc,) + cam((-0.55, 1.9, -3.6), (0.2, 1.6, 3.0), t, dur, 0.22, 0.008, 48)
        if key == (10, 2):
            ice(sc, t, 0, 3.0, crowd_=False, sign=None)
            sc.box((0, 2.4, 2.9), (6, 2.4, 0.1), '#dfe9f5', SMOOTH, round_=0.0); V(sc, (0, 0.3, 2.75), (12, 0.6, 0.1), '#7d3cff'); V(sc, (0, 0.64, 2.75), (12, 0.08, 0.12), '#ffd23f')
            signboard(sc, (0, 3.6, 2.76), 1.5, 0.27, '#7d3cff', 'HOME TEAM', (1, 1, 1), 0.34)
            door(sc, 0, 2.7, 1.55, '#2f7fd6', 'barn', t=t)
            frankie(sc, (0.05, 0.0, 1.9), 0.95, 0.0, mood='smile' if t < dur * 0.45 else 'sad', arm=0.15, arm2=0.3, look=(0.0 if t < dur * 0.45 else -0.8, 0))
            for k, x in enumerate((-1.35, 1.35)):
                noob(sc, (x, 0, 0.5), 0.95, math.pi * (1 if k else 1) + (0.5 if k else -0.5), mood='smile', arm=[0.2, 2.3 + 0.35 * math.sin(t * 11)][k], arm2=[0.2, 2.3 + 0.35 * math.sin(t * 10 + 1)][1 - k], **TEAM[k])
            return (sc,) + cam((0.15, 1.8, -4.4), (0.0, 1.6, 1.9), t, dur, 0.26, 0.005, 46)
        # ------------------------------------------------ 11: softly
        if key == (11, 0):
            barn(sc, t)
            k = min(1, max(0, (t - 0.1) / max(0.4, dur - 0.35))); k = k * k * (3 - 2 * k)
            op = 1.45 * (1 - k)
            door(sc, 0.0, 2.5, op, '#2f7fd6', 'rink', t=t)
            frankie(sc, (0.75, 0, 1.55), 0.95, 1.25 - 0.3 * k, mood='sad', arm=0.1, arm2=0.7, hold=0.75, look=(-0.3, -0.2))
            goat(sc, (-1.45, 0, 0.7), 0.7, -1.0, t, fur='#8a8a92', hat='#ffd23f')
            return (sc,) + cam((0.3, 1.8, -3.4), (0.2, 1.6, 1.8), t, dur, 0.2, 0.003, 46)
        if key == (11, 1):
            barn(sc, t); cake_table(sc, -1.5, 1.6, t)
            a = noob(sc, (0.0, 0, 0.9), 0.95, -0.1, mood='shock', arm=0.3, arm2=0.3, look=(0.3, 0), **GOATMOM); party_hat(sc, a, 0.95)
            goat(sc, (-0.95, 0, -0.1), 0.75, -0.25, t, talk=0.9, fur='#c9a27a', hat='#2f7fd6'); goat(sc, (0.95, 0, -0.1), 0.75, 0.25, t, talk=0.9)
            label(sc, (0.0, 2.95, 0.9), 'growth.', 0.17, kind='bubble')
            return (sc,) + cam((0.1, 1.7, -5.0), (0.0, 1.75, 0.6), t, dur, 0.18, 0.004, 46)
        # ------------------------------------------------ 12: she knocks
        if key == (12, 0):
            barn(sc, t)
            door(sc, 0.0, 2.5, 0.0, '#2f7fd6', t=t)
            frankie(sc, (0.0, 0, 1.45 + 0.1 * u), 0.95, math.pi + 0.8, mood='flat', lid=0.25, arm=0.1, arm2=0.2 + 0.4 * u, look=(0, -0.2))
            return (sc,) + cam((3.1, 1.85, 0.35), (0.25, 1.6, 1.65), t, dur, 0.16, 0.003, 46)
        if key == (12, 1):
            barn(sc, t)
            rbxcast.KNOCK = knocks(t, KN12, 5, 0.22)
            door(sc, 0.0, 2.5, 0.0, '#2f7fd6', t=t, shake=0.4 * rbxcast.KNOCK)
            frankie(sc, (0.0, 0, 1.55), 0.95, math.pi + 0.75, mood='flat', lid=0.25, pose='knock', look=(0, 0))
            goat(sc, (-1.3, 0, 0.9), 0.66, -2.0, t, fur='#8a8a92', hat='#ffd23f')
            return (sc,) + cam((3.0, 1.9, 0.5), (0.3, 1.75, 1.75), t, dur, 0.16, 0.002, 44)
        # ------------------------------------------------ 13: five knocks came back
        if key == (13, 0):
            snowland(sc, t)
            door(sc, 0.75, 1.5, 0.0, '#e8322b', t=t)
            arlo(sc, (-0.25, 0, 0.35), 0.72, -0.7 if t > 0.45 else 0.3, gl=True, gs=1.1, mood='shock' if t > 0.4 else 'sad', arm=0.2, arm2=0.5, look=(0.6, 0.1))
            return (sc,) + cam((-0.1, 1.4, -4.0), (0.15, 1.3, 0.6), t, dur, 0.2, 0.004, 46)
        if key == (13, 1):
            barn(sc, t)
            kk = knocks(t, 0.03, 5, 0.16)
            door(sc, 0.0, 2.5, 0.0, '#2f7fd6', t=t, shake=1.2 * kk)
            frankie(sc, (0.15, 0, 1.0), 0.95, math.pi - 0.0 if t < 0.12 else (0.55 if t < 9 else 0), mood='shock', arm=0.3, arm2=0.3, look=(-0.7, 0))
            goat(sc, (-1.2, 0, 0.9), 0.7, -0.9, t, fur='#8a8a92', hat='#ffd23f'); goat(sc, (1.4, 0, 1.0), 0.7, 0.9, t)
            return (sc,) + cam((0.1, 1.85, -3.0), (0.05, 1.75, 1.2), t, dur, 0.2, 0.004, 46)
        if key == (13, 2):
            barn(sc, t)
            op = open_op(t, 0.0, 1.5, 0.22)
            door(sc, 0.0, 2.5, op, '#2f7fd6', 'snow', t=t)
            k = min(1, max(0, (t - 0.25) / 0.45)); k = k * k * (3 - 2 * k)
            hug = k > 0.95
            arlo(sc, (0.42 - 0.12 * k, 0.0, 2.05 - 0.75 * k), 0.72, 0.0 + 1.35 * k, gl=not hug, gs=1.0, mood='smile', arm=0.6, arm2=0.9, pose='hug' if hug else None,
                 walk=t * 14, swing=0.0 if hug else 0.8)
            frankie(sc, (-0.62 + 0.18 * k, -0.42 * k, 1.3), 0.95, -1.15 - 0.2 * k, mood='smile', lid=0.9 if hug else 0, pose='hug' if k > 0.5 else None, arm=0.5, arm2=0.5, look=(0, -0.3))
            if hug:
                glove(sc, (0.35, 0.3, 0.35), 1.1, 0.2, -0.5)
            goat(sc, (1.5, 0, 1.2), 0.7, 0.9, t)
            return (sc,) + cam((0.15, 1.6, -3.4), (-0.02, 1.3, 1.4), t, dur, 0.26, 0.002, 46)
        # ------------------------------------------------ 14: missed the final
        if key == (14, 0):
            ice(sc, t, 0, 7.0, sign='HOME 1   AWAY 9', crowd_=True); net(sc, 0, 0.9, 1.2)
            sc.cyl((0, 0.05, 0.0), 0.36, 0.05, '#ff7a1a', SMOOTH, round_=0.02)      # backup goalie: a traffic cone
            sc.cap((0, 0.1, 0), (0, 1.0, 0), 0.26, '#ff7a1a', 0.05, mat=SMOOTH); sc.cyl((0, 0.5, 0), 0.19, 0.08, '#ffffff', SMOOTH)
            V(sc, (0, 1.12, 0), (0.42, 0.26, 0.42), '#7d3cff')
            kk = (t * 1.4) % 1.0; puck(sc, (0.65 - 0.1 * kk, 0.3 + 0.5 * kk, -4 + 4.8 * kk), t)
            for k, x in enumerate((-1.5, 1.5)):
                noob(sc, (x, 0, 0.3), 0.95, 0.5 if k else -0.5, mood='sad', pose='facepalm' if k else 'shrug', **TEAM[k])
            label(sc, (0, 1.75, -0.1), 'backup goalie', 0.17, kind='bubble')
            return (sc,) + cam((0.3, 1.8, -7.8), (0.0, 1.9, 0.4), t, dur, 0.16, 0.006, 47)
        if key == (14, 1):
            barn(sc, t); cake_table(sc, 1.5, 1.7, t)
            V(sc, (-0.1, 0.3, 1.0), (2.1, 0.6, 0.8), '#e8c25a')                    # hay bale bench
            a = frankie(sc, (-0.5, -0.18, 0.75), 0.95, -0.3, sit=True, mood='smile', arm=0.1, arm2=-0.12, hold=0.12, look=(0.5, -0.4))
            h = np.array(a['hand1'], float); glove(sc, tuple(h + [0.0, 0.1, -0.1]), 1.1, -0.2)
            c = arlo(sc, (0.5, 0.05, 0.8), 0.72, 0.3, sit=True, mood='smile', arm=0.3, arm2=0.5 + 0.2 * math.sin(t * 8), hat='hair', talk=0.3 * tk(t, 0, 9), look=(-0.4, 0.3))
            party_hat(sc, c, 0.72, '#ff4d6d')
            goat(sc, (1.25, 0, -0.2), 0.66, 0.7, t, talk=tk(t, 0, 9)); goat(sc, (-1.5, 0, 0.2), 0.7, -0.6, t, fur='#8a8a92', hat='#ffd23f')
            confetti(sc, t, 30, (-1.8, 1.8), (-0.3, 2.2), 3.6)
            return (sc,) + cam((0.1, 1.7, -3.8), (0.0, 1.35, 0.8), t, dur, 0.2, 0.003, 46)
        # ------------------------------------------------ 15: the door stays open
        if key == (15, 0):
            hallway(sc, t)
            door(sc, 0, 2.42, 1.35, FCOL, 'light', t=t)
            V(sc, (-1.05, 1.95, 1.15), (0.03, 0.3, 0.9), '#ffffff')
            sc.cyl((-0.75, 0.06, 0.95), 0.2, 0.06, '#1c1c22', SMOOTH, round_=0.02)           # puck doorstop
            V(sc, (0.0, 3.1, 2.42), (1.5, 0.3, 0.05), '#7dff9a'); label(sc, (0, 3.1, 2.37), 'OPEN. YES, ARLO.', 0.16, (0.05, 0.35, 0.1))
            frankie(sc, (0.32, 0, 1.85), 0.95, 0.35, mood='smile', arm=0.15, arm2=2.2 + 0.3 * math.sin(t * 10), look=(-0.3, -0.2))
            arlo(sc, (-0.15 - 0.0 * u, 0, -0.1 + 0.9 * u), 0.68, math.pi - 0.2, mood='smile', walk=t * 13, swing=1.0, arm=0.4, arm2=0.4)
            vc.dog(sc, (0.95, 0, 0.2 + 0.8 * u), 0.62, math.pi + 0.2, fur='#e8b85a', belly='#fbe6c0', ear='#a8703f', t=t, walk=t * 14, swing=1.0)
            return (sc,) + cam((0.5, 1.8, -4.5), (0.05, 1.5, 1.4), t, dur, 0.16, 0.006, 47)
        if key == (15, 1):
            hallway(sc, t)
            kk = knocks(t, max(0.1, wl(8) - 0.15), 3, 0.24)
            door(sc, 0, 2.42, 0.0, '#2f7fd6', t=t, shake=1.2 * kk)
            frankie(sc, (-0.65, 0, 0.75), 0.95, -0.5, mood='shock' if kk > 0 or t > wl(8) else 'flat', arm=0.15, arm2=0.2, look=(0.6, 0), **dict(shirt='#b79aff', stripes='#ffffff', pants='#b79aff'))
            arlo(sc, (0.7, 0, 0.6), 0.7, 0.5, mood='shock' if t > wl(8) else 'smile', arm=0.2, arm2=0.3, look=(-0.5, 0.2), **dict(shirt='#9fc5e8', pants='#9fc5e8', stripes='#ffffff'))
            label(sc, (0.7, 1.95, 0.6), 'not me', 0.17, kind='bubble')
            return (sc,) + cam((0.1, 1.75, -4.6), (0.0, 1.55, 1.0), t, dur, 0.18, 0.004, 46)
        # ------------------------------------------------ 16: the towel
        if key in ((16, 0), (16, 1)):
            hallway(sc, t + off)
            door(sc, 0, 2.42, open_op(t, 0.0, 1.5) if part == 0 else 1.5, '#2f7fd6', 'snow', t=t)
            m = mayor(sc, (0.05, 0, 1.65), 0.98, 0.0, mood='flat', arm=0.5, arm2=0.15, talk=0, lid=0.15 if part else 0, look=(0, 0) if part == 0 else (0.4, -0.3), hold=0.25)
            hd = np.array(m['head'], float)
            for k in range(5):                                                      # snow on the hat brim and shoulders
                sc.ell(tuple(hd + [-0.3 + 0.15 * k, 0.4, -0.2 + 0.05 * (k % 2)]), (0.09, 0.045, 0.08), '#ffffff', SMOOTH)
            for sx in (-0.5, 0.5):
                pass
            if part == 0:
                return (sc,) + cam((0.2, 1.8, -2.6), (0.05, 1.65, 1.7), t, dur, 0.2, 0.004, 46)
            a = arlo(sc, (0.95, 0, 0.75), 0.7, 1.9, mood='smile', arm=0.1, arm2=0.2, hold=0.95, look=(-0.3, 0.4), **dict(shirt='#9fc5e8', pants='#9fc5e8', stripes='#ffffff'))
            h = np.array(a['hand1'], float)
            glove(sc, tuple(h + [-0.12, 0.1, 0.0]), 1.0, 0.4)
            frankie(sc, (-1.0, 0, 0.8), 0.95, -1.0, mood='smug', arm=0.1, arm2=0.1, look=(0.4, 0), **dict(shirt='#b79aff', stripes='#ffffff', pants='#b79aff'))
            label(sc, (0.95, 1.95, 0.75), 'we have this', 0.17, kind='bubble')
            return (sc,) + cam((0.1, 1.75, -5.0), (0.0, 1.55, 1.2), t, dur, 0.16, 0.004, 46)
        raise ValueError((i, part))
    return b


KN12 = 0.35          # first knock in shot (12, 1)
VIO, GRN, RED, YEL, CYA = (0.78, 0.5, 1.0), (0.3, 0.95, 0.5), (1.0, 0.3, 0.3), (1.0, 0.86, 0.1), (0.45, 0.85, 1.0)
STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (1, 0): [('CRASHING OUT', 0.5, 0.2, 0.15, 9, RED, 105, -0.07)],
    (3, 1): [('DENIED', 0.5, 0.17, 0.05, 9, RED, 150, 0.08)],
    (4, 0): [('KNOCK x5', 0.5, 0.17, 0.4, 9, YEL, 130, -0.06)],
    (4, 2): [('0% HEARD', 0.5, 0.17, 0.2, 9, (0.75, 0.75, 0.8), 120, 0.05)],
    (8, 0): [('LOCKED IN', 0.5, 0.17, 0.1, 9, GRN, 140, -0.06)],
    (10, 0): [('00:59', 0.5, 0.17, 0.05, 9, RED, 200, 0.05)],
    (14, 0): [('L', 0.85, 0.38, 0.2, 9, RED, 240, 0.12)],
    (14, 1): [('W', 0.8, 0.19, 0.2, 9, GRN, 240, -0.1)],
}


def shots():
    out = []
    for i in range(N):
        n = len(splits(i))
        bs = [0.0] + [shot_off(i, p + 1) for p in range(n)] + [D[i]]
        for p in range(len(bs) - 1):
            out.append((i, p, bs[p], bs[p + 1] - bs[p]))
    return out


def speed_lines(ctx, t, a=0.5):
    rng = np.random.default_rng(int(t * 30) % 7 + 1)
    ctx.save()
    for k in range(26):
        an = rng.uniform(0, 2 * math.pi)
        r0, r1 = rng.uniform(0.75, 0.95), 1.4
        cx, cy = W / 2, H * 0.42
        ctx.set_source_rgba(1, 1, 1, a * rng.uniform(0.3, 0.7)); ctx.set_line_width(rng.uniform(4, 11))
        ctx.move_to(cx + math.cos(an) * W * r0 * 0.75, cy + math.sin(an) * H * r0 * 0.5)
        ctx.line_to(cx + math.cos(an) * W * r1, cy + math.sin(an) * H * r1 * 0.7); ctx.stroke()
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
        sc, c, g, fov = build(t)
        k = TINT.get((i, part), 0)
        if k > 0:
            ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
            ctx.set_source_rgba(1 - (1 - NIGHT[0]) * k, 1 - (1 - NIGHT[1]) * k, 1 - (1 - NIGHT[2]) * k, 1.0)
            ctx.paint(); ctx.restore()
        draw_labels(ctx, sc, c, g, fov, t)
        if (i, part) in SPEED:
            speed_lines(ctx, t, 0.5)
        for (txt, x, y, t0, t1, col, size, ang) in STICKERS.get((i, part), []):
            if t0 <= t < min(t1, dur):
                sticker(ctx, txt, x, y, t - t0, min(t1, dur) - t, col, size, ang)
        word_caption(ctx, i, t + off)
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
        pay = sum(D[:13]) + shot_off(13, 2)                     # the door opens: music swells here
        a = music(total, pay, bpm=108) * 0.9
        tt = np.arange(len(a)) / SR                             # EXCITING at full energy, then a hush from the soft close to the knocks
        a *= np.interp(tt, [0, sum(D[:11]), sum(D[:11]) + 0.8, pay - 0.15, pay + 0.25], [1, 1, 0.25, 0.25, 1.0]).astype(np.float32)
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

