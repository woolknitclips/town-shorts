# STORY SPINE (episode 032, mood: WARMING) -- category: TECH & THE INTERNET (love powers the Wi-Fi)
# RULE: in this town, every time you sit next to someone who loves you, your Wi-Fi gets one bar stronger.
#   Ripples: couples on benches stream in HD; the library is teens squeezed next to their grandmas to load one video;
#   the mayor hugs his router on the town hall steps - zero bars (it knows).
# HERO: Jules, 16, the narrator's grandson, best gamer in town. WANT: win the Winter Cup final on Christmas night.
#   FLAW: shuts his family out (door locked, sign "DO NOT PERCEIVE ME"), too proud to ask anyone for anything -
#   asking family for help is "an L", he'd rather lag.
# STAKES: the final (his team, his title) - and, without him knowing, the one person who has been there all year.
# THE TURN (lines 7-10): final round, the narrator goes to bed - zero bars. Jules opens his door for the first time
#   since summer: a chair, a blanket, half a crossword. Grandpa had sat outside his door every night for a year so he
#   would always have exactly one bar.
# THE CHOICE (11-12): one round from winning he takes off his headset (forfeits the final, his team's W) and knocks
#   on Grandpa's door, sits next to him, and asks what eight down is.
# CHANGE: (13-15) five bars nobody uses; the door stays open, the sign now says "PERCEIVE ME, A LITTLE"; he sits in
#   the living room with the family.
# PLANTS: (1) "somehow, always exactly one bar" (3) -> the chair outside the door (9-10). (2) "Cats love no one" (5)
#   -> "The cat sits next to me now. Six bars. Cats love one guy." (15). (3) the crossword (9-10) -> "what eight down
#   was" (12). (4) the door sign (2) -> "perceive me, a little" (14). The armchair is visible beside his door in 2.
# THEME (never said): the connection you ignore is usually the one keeping you online.
# SETUP/JOKE: 0 S, 1 J (hugs router, zero bars), 2 J (do not perceive me), 3 S/plant, 4 S, 5 J (cats love no one),
#   6 J (that's an L, rather lag), 7 TURN, 8 S, 9 reveal, 10 J (terrible at crosswords), 11 CHOICE, 12 peak + held
#   beat, 13 J (didn't use them), 14 J (perceive me, a little), 15 J button (cats love one guy).
# TRENDS (Dec 2026 search): "chat" asides, "L", "aura"/"locked in", "do not perceive me".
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

OUT = 'ep36'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time you sit next to someone who loves you, your Wi-Fi gets a bar.',
         'The mayor hugs his router. Zero bars.',
         'My grandson Jules. Door locked. Sign: do not perceive me.',
         'Somehow, he always had exactly one bar.',
         "Tonight: the Winter Cup final. One bar won't cut it.",
         'The dog: one bar. The cat: zero. Cats love no one.',
         "Ask family for help? That's an L. He'd rather lag.",
         'Final round. I went to bed. Zero bars.',
         'He opened his door for the first time since summer.',
         'A chair. A blanket. Half a crossword.',
         "Chat, it was me. Every night, for a year. I'm terrible at crosswords.",
         'One round from winning, he took off his headset.',
         'He knocked, sat next to me, and asked what eight down was.',
         "Five bars. We didn't use them.",
         'His sign says: perceive me, a little.',
         'The cat sits next to me now. Six bars. Cats love one guy.']
N = len(LINES)
SPLIT = {0: (9, 13), 1: 5, 2: 5, 3: 4, 4: 5, 5: (4, 7), 6: 4, 7: (2, 5), 8: 4, 9: (2, 4), 10: (4, 9), 11: 4,
         12: 2, 13: 2, 14: 3, 15: (7, 9)}   # index = first word of the next part

def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.45) * FPS) / FPS
PAUSE = {12: 1.0}                     # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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
JULES = dict(skin='#e9b98f', shirt='#2b2b33', jacket='#6b4fc8', pants='#1f2a44', hat='hair', hair='#1a1410')
GRAMPS = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#8a5a33', pants='#5a5a62', hat='hair', hair='#e9e7e3', glasses=True)
GRAMPS_PJ = dict(GRAMPS, shirt='#9fc5e8', stripes='#ffffff', pants='#9fc5e8', jacket='#8a5a33')
MOM = dict(skin='#e9b98f', shirt='#e8322b', pants='#2b3f5c', hat='long', hair='#3b2414')
DAD = dict(skin='#e9b98f', shirt='#2e7d32', stripes='#ffffff', pants='#5a6f8a', hat='hair', hair='#3b2414', glasses=True)
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#c8102e',
             hair='#9a9a9a')
GRAN2 = dict(skin='#f0c8a8', shirt='#d9c7f0', pants='#6a5a8a', hat='bun', hair='#e9e7e3', glasses=True)
GRAN3 = dict(skin='#a8693f', shirt='#ff8fd1', pants='#3a3a3a', hat='long', hair='#d8d8d8', glasses=True)
TEEN1 = dict(skin='#f5cd8f', shirt='#1f8fff', pants='#1f2a44', hat='cap', hatcol='#ff8c1a', hair='#3b2414')
TEEN2 = dict(skin='#6e4429', shirt='#ffd23f', pants='#7a2a3a', hat='hair', hair='#111111')
CAT_COL = dict(fur='#555555', stripes='#3a3a3a', belly='#d8d8d8')
DOG_COL = dict(fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33')
GREEN, PURPLE = '#4dff88', '#9b6bff'
NIGHT = (0.42, 0.48, 0.82)


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def flick(t, k=0):
    return 0.85 + 0.15 * math.sin(t * 9 + k * 2.1)


class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, nightlights, phone screens)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.32, 0.36, 0.68), 'dim': (0.42, 0.38, 0.74), 'dark': (0.28, 0.29, 0.58),
         'dusk': (0.9, 0.66, 0.66), 'dream': (0.98, 0.88, 1.05), 'cozy': (0.62, 0.48, 0.6),
         'warm': (0.86, 0.76, 0.8), 'gamer': (0.62, 0.58, 0.88), 'hall': (0.66, 0.64, 0.84)}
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
    if kind not in ('night', 'dim', 'dark', 'cozy'):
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


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def bub(sc, p, text, dy=0.45):
    label(sc, (p[0], p[1] + dy, p[2]), text, 0.17, kind='bubble')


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
        sc.ell((p[0] + 0.2 * s * math.cos(a), p[1] + 0.2 * s * math.sin(a), p[2]), (0.08 * s, 0.08 * s, 0.05 * s),
               '#2a7a34', SMOOTH)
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


def snow(sc, t, c, n=50, r=4.0, seed=5, top=4.5):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, z, ph, sp = rng.uniform(-r, r), rng.uniform(-r * 0.6, r * 0.6), rng.uniform(0, top), rng.uniform(0.35, 0.6)
        y = top - ((t * sp + ph) % top)
        sc.ell((c[0] + x + 0.12 * math.sin(t * 1.3 + k), y, c[2] + z), (0.03, 0.03, 0.03), '#ffffff', SMOOTH)


# ---------------------------------------------------------------- props
def bars(sc, p, n, s=1.0, total=5, yaw=0.0, lit=GREEN, halo=0.0):
    """a Wi-Fi strength icon: `total` ascending bars, the first n lit (n may be fractional: the next bar fades in)."""
    sc.push(p, rotm(yaw, 0, 0), s)
    w = 0.13
    x0 = -(total - 1) * w * 1.25 / 2
    for k in range(total):
        h = 0.12 + 0.1 * k
        on = max(0.0, min(1.0, n - k))
        c = (x0 + k * w * 1.25, h / 2, 0)
        if on > 0.5:
            V(sc, c, (w, h, 0.06), lit, glow=True)
        else:
            V(sc, c, (w, h, 0.06), '#5a6270')
    sc.pop()
    if halo > 0:
        glow(sc, (p[0], p[1] + 0.3 * s, p[2] - 0.1), 0.9 * s, (0.4, 1.0, 0.6), halo)


def headset(sc, a, s, yaw=0.0):
    R = rotm(yaw, 0, 0)
    hd = a['head']
    for sx in (-1, 1):
        V(sc, face_off(hd, s, yaw, (sx * 0.34, 0.0, 0.0)), (0.1 * s, 0.24 * s, 0.24 * s), '#1c1c22', R=R)
        V(sc, face_off(hd, s, yaw, (sx * 0.395, 0.0, 0.0)), (0.012 * s, 0.12 * s, 0.12 * s), PURPLE, R=R, glow=True)
    V(sc, face_off(hd, s, yaw, (0, 0.36, 0)), (0.74 * s, 0.07 * s, 0.09 * s), '#1c1c22', R=R)
    V(sc, face_off(hd, s, yaw, (-0.25, -0.12, -0.2)), (0.04 * s, 0.04 * s, 0.26 * s), '#1c1c22', R=R)


def headset_in_hand(sc, h, s=1.0):
    V(sc, (h[0], h[1] + 0.12, h[2] - 0.05), (0.5 * s, 0.06 * s, 0.08 * s), '#1c1c22')
    for sx in (-1, 1):
        V(sc, (h[0] + sx * 0.25 * s, h[1] - 0.02, h[2] - 0.05), (0.08 * s, 0.2 * s, 0.2 * s), '#1c1c22')
        V(sc, (h[0] + sx * 0.25 * s, h[1] - 0.02, h[2] - 0.16 * s), (0.1 * s, 0.1 * s, 0.01), PURPLE, glow=True)


def phone(sc, p, yaw=0.0, s=1.0, tilt=0.5, on=True):
    R = rotm(yaw, -tilt, 0)
    sc.box(p, (0.07 * s, 0.13 * s, 0.012 * s), '#1c1c22', PLASTIC, round_=0.015 * s, R=R)
    off = R @ np.array([0, 0, -0.013 * s])
    sc.box(tuple(np.array(p) + off), (0.06 * s, 0.115 * s, 0.003 * s), '#9fe3ff' if on else '#2a2a30',
           EMIT if on else SMOOTH, round_=0.008 * s, R=R)


def crossword(sc, c, s=1.0, R=None, filled=0.5):
    sc.push(c, R, s)
    V(sc, (0, 0, 0), (0.5, 0.5, 0.012), '#f8f6ee')
    rng = np.random.default_rng(7)
    for r in range(6):
        for q in range(6):
            x, y = -0.19 + q * 0.076, 0.19 - r * 0.076
            v = rng.random()
            if v < 0.22:
                V(sc, (x, y, -0.008), (0.066, 0.066, 0.004), '#1c1c22')
            elif v < 0.22 + 0.78 * filled and q < 4:
                V(sc, (x, y, -0.008), (0.03, 0.04, 0.003), '#3a3a40')
    sc.pop()


def pencil(sc, p, ang=0.5):
    V(sc, p, (0.03, 0.03, 0.34), '#ffd23f', R=rotm(ang, 0, 0))


def mug(sc, p):
    sc.cyl(p, 0.08, 0.1, '#e8322b', SMOOTH, round_=0.01)


def armchair(sc, x, z, yaw=0.0, col='#7a4a52', blanket=True, dent=False):
    sc.push((x, 0, z), rotm(yaw, 0, 0), 1.0)
    V(sc, (0, 0.3, 0), (0.95, 0.42, 0.85), col, 'fur')
    V(sc, (0, 0.95, 0.36), (0.95, 0.9, 0.22), col, 'fur')
    for sx in (-0.42, 0.42):
        V(sc, (sx, 0.6, 0.02), (0.16, 0.32, 0.85), vc.shade(col, 0.9), 'fur')
    if blanket:
        V(sc, (0.4, 0.8, 0.05), (0.26, 0.12, 0.8), '#e8c26a', 'stripe', '#c94d4d')
        V(sc, (0.42, 0.55, -0.4), (0.22, 0.5, 0.06), '#e8c26a', 'stripe', '#c94d4d')
    if dent:
        V(sc, (0, 0.52, 0.0), (0.6, 0.04, 0.5), vc.shade(col, 0.8), 'fur')
    sc.pop()


def side_table(sc, x, z, t, cw=True, lamp_on=True):
    V(sc, (x, 0.55, z), (0.55, 0.06, 0.5), '#8a5a33', 'plank')
    for sx in (-0.22, 0.22):
        for sz in (-0.18, 0.18):
            V(sc, (x + sx, 0.27, z + sz), (0.05, 0.54, 0.05), '#6b4426')
    if cw:
        crossword(sc, (x - 0.02, 0.59, z - 0.02), 0.8, rotm(0.2, -math.pi / 2, 0), 0.5)
        pencil(sc, (x + 0.12, 0.6, z - 0.15), 0.6)
    mug(sc, (x - 0.18, 0.63, z + 0.15))
    if lamp_on is not None:
        sc.cyl((x + 0.12, 0.75, z + 0.15), 0.03, 0.18, '#d4af37', SMOOTH, round_=0.01)
        sc.cyl((x + 0.12, 1.05, z + 0.15), 0.16, 0.12, '#fff1c0' if lamp_on else '#d8cfb8',
               EMIT if lamp_on else SMOOTH, round_=0.03)
        if lamp_on:
            glow(sc, (x + 0.12, 1.05, z + 0.05), 0.7, (1.0, 0.85, 0.5), 0.28)


def router(sc, p, s=1.0, yaw=0.0, leds=0):
    sc.push(p, rotm(yaw, 0, 0), s)
    V(sc, (0, 0, 0), (0.5, 0.12, 0.34), '#f4f4f2')
    for sx in (-0.18, 0.0, 0.18):
        V(sc, (sx, 0.22, 0.12), (0.035, 0.34, 0.035), '#2a2a30', R=rotm(0, 0, 0.25 * sx * 4))
    for k in range(4):
        V(sc, (-0.15 + 0.1 * k, 0.0, -0.172), (0.04, 0.03, 0.01), GREEN if k < leds else '#ff3b3b', glow=True)
    sc.pop()


def door(sc, x, z, op=0.0, col='#f4f1ea', sign=None, hinge=-1):
    """a door in the back wall at (x, z); op = 0..1.6 swings into the hall (toward -z). sign = list of
    (text, board colour, text colour)."""
    sc.push((x, 0, z), None, 1.0)
    for sx in (-0.82, 0.82):
        V(sc, (sx, 1.38, 0.0), (0.14, 2.76, 0.26), '#f7f4ea')
    V(sc, (0, 2.82, 0.0), (1.8, 0.16, 0.28), '#f7f4ea')
    sc.push((hinge * 0.75, 0, -0.06), rotm(-hinge * op, 0, 0), 1.0)
    cx = -hinge * 0.75
    sc.box((cx, 1.37, 0), (0.74, 1.36, 0.05), col, SMOOTH, round_=0.02)
    for py, ph in ((1.95, 0.42), (0.72, 0.5)):
        sc.box((cx, py, -0.055), (0.52, ph, 0.012), vc.shade(col, 0.9), SMOOTH, round_=0.02)
    sc.ell((cx - hinge * 0.58, 1.25, -0.08), (0.06, 0.06, 0.06), '#f4c430', SMOOTH)
    if sign:
        for k, (txt, bc, tc) in enumerate(sign):
            V(sc, (cx, 1.95 - 0.3 * k, -0.075), (1.12, 0.26, 0.02), bc)
            if op < 0.3:
                label(sc, (x + hinge * 0.75 + cx, 1.95 - 0.3 * k, z - 0.06 - 0.1), txt, 0.12, tc)
    sc.pop()
    sc.pop()


# ---------------------------------------------------------------- sets
SIGN_OLD = [('DO NOT', '#1c1c22', (1, 0.3, 0.3)), ('PERCEIVE ME', '#1c1c22', (1, 0.3, 0.3))]
SIGN_NEW = [('PERCEIVE ME,', '#ffd23f', (0.12, 0.12, 0.14)), ('A LITTLE', '#ffd23f', (0.12, 0.12, 0.14))]
JX, GX = -1.4, 2.2               # hallway: Jules' door, Grandpa's door (both in the back wall z = 3)
CX = 0.35                        # the armchair


def hallway(sc, t, jdoor=0.0, gdoor=0.0, sign=SIGN_OLD, chair=True, lamp_on=True, jlight=True, glight=False,
            dent=False):
    wall = '#d8e4d0'
    sc.box((0, -0.05, 0), (4.4, 0.05, 5.0), '#8a6a4a', SMOOTH, round_=0.0)
    for k in range(-8, 9):
        V(sc, (k * 0.45, 0.002, 0), (0.02, 0.004, 9.0), '#6b4e34')
    xs = sorted([(JX - 0.75, JX + 0.75), (GX - 0.75, GX + 0.75)])
    segs = [(-3.6, xs[0][0]), (xs[0][1], xs[1][0]), (xs[1][1], 3.6)]
    for x0, x1 in segs:
        sc.box(((x0 + x1) / 2, 2.2, 3.0), ((x1 - x0) / 2, 2.2, 0.1), wall, SMOOTH, round_=0.0)
    for (x0, x1) in xs:
        sc.box(((x0 + x1) / 2, 3.6, 3.0), ((x1 - x0) / 2, 0.8, 0.1), wall, SMOOTH, round_=0.0)
    for sx in (-1, 1):
        sc.box((3.6 * sx, 2.2, 0), (0.1, 2.2, 3.0), wall, SMOOTH, round_=0.0)
    V(sc, (0, 0.1, 2.88), (7.2, 0.2, 0.04), '#ffffff')
    # behind the doors: Jules' room (purple LED glow) and Grandpa's room (warm lamp)
    V(sc, (JX, 1.8, 3.9), (1.8, 3.6, 0.1), '#3a2f6a' if jlight else '#1a1a2a', glow=False)
    V(sc, (JX, 2.6, 3.85), (1.6, 0.06, 0.02), PURPLE, glow=jlight)
    V(sc, (GX, 1.8, 3.9), (1.8, 3.6, 0.1), '#f2d9a0' if glight else '#3a3428')
    door(sc, JX, 3.0, jdoor, '#f4f1ea', sign)
    door(sc, GX, 3.0, gdoor, '#c9a06a', None, hinge=1)
    if jdoor > 0.2 and jlight:
        glow(sc, (JX, 1.4, 2.6), 1.0, (0.6, 0.45, 1.0), 0.25 * min(1, jdoor))
    if chair:
        armchair(sc, CX, 2.35, 0.0, blanket=True, dent=dent)
        side_table(sc, CX + 0.95, 2.45, t, cw=True, lamp_on=lamp_on)
    for k, x in enumerate((-3.0, 0.4)):                                                     # family photos
        V(sc, (x, 2.3 + 0.15 * k, 2.88), (0.6, 0.45, 0.04), '#d4af37', 'metal')
        V(sc, (x, 2.3 + 0.15 * k, 2.86), (0.5, 0.35, 0.02), ['#8fc3e6', '#f4c8a0'][k])
    wreath(sc, (-3.0, 3.0, 2.86), 0.6)
    xmas_lights(sc, -3.5, 3.5, 3.8, 2.86, t, 18)
    vc.T  # noqa


def jules_room(sc, t, screen='WINTER CUP', nb=1.0, front=False, lag=0.0, msg=None):
    room(sc, '#2e3560', '#5a4a6a')
    V(sc, (0, 3.4, 2.86), (6.6, 0.06, 0.03), PURPLE, glow=True)                            # LED strip
    V(sc, (-2.2, 2.2, 2.88), (1.2, 1.0, 0.06), '#f4f2ec')                                  # window: snowy night
    V(sc, (-2.2, 2.2, 2.84), (1.0, 0.8, 0.02), '#1c2448', 'clean')
    for k in range(5):
        V(sc, (-2.55 + 0.17 * k, 2.0 + 0.3 * ((k * 7) % 3) / 2, 2.82), (0.04, 0.04, 0.01), '#ffffff')
    V(sc, (0.9, 2.3, 2.88), (0.8, 1.1, 0.03), '#ff3b6b')                                   # poster
    label(sc, (0.9, 2.5, 2.85), 'LOCKED', 0.15, (1, 1, 1))
    label(sc, (0.9, 2.25, 2.85), 'IN', 0.2, (1, 1, 1))
    V(sc, (2.4, 0.3, 1.9), (1.6, 0.6, 2.0), '#5a3a22', 'plank')                            # bed
    V(sc, (2.4, 0.65, 1.9), (1.5, 0.14, 1.9), '#3a3a5a', 'stripe', '#6b4fc8')
    # desk + monitors (screens face the gamer, +z)
    V(sc, (0, 0.74, 0.55), (2.0, 0.07, 0.7), '#222228')
    for sx in (-0.9, 0.9):
        V(sc, (sx, 0.37, 0.55), (0.07, 0.74, 0.6), '#222228')
    for k, (mx, w) in enumerate(((0.0, 1.05), (-0.95, 0.55))):
        yw = 0.0 if k == 0 else -0.45
        R = rotm(yw, 0, 0)
        c = np.array((mx, 1.25 if k == 0 else 1.15, 0.45))
        V(sc, tuple(c), (w, w * 0.58, 0.05), '#111114', R=R)
        scr = c + R @ np.array([0, 0, 0.03])
        sc.box(tuple(scr), (w / 2 * 0.92, w * 0.29 * 0.9, 0.004), '#3a2a7a' if k == 0 else '#1f6f4a', EMIT, round_=0.0, R=R)
        V(sc, (mx, 0.88, 0.45), (0.06, 0.24, 0.06), '#111114')
    if front:
        sc.box((0, 2.2, -1.6), (3.4, 2.2, 0.1), '#2e3560', SMOOTH, round_=0.0)
        V(sc, (-1.0, 2.2, -1.48), (1.2, 2.4, 0.06), '#f4f1ea')                              # his door from inside
        V(sc, (1.6, 2.4, -1.48), (1.0, 0.7, 0.03), '#2ecc71')
    # screen contents (drawn on the monitor face as labels / bars; visible from behind the gamer)
    if front and screen:
        label(sc, (0.0, 1.45, 0.5), screen, 0.065, (1, 0.85, 0.2))
    bars(sc, (-0.28, 1.04, 0.53), nb, 0.35, 5, yaw=math.pi, lit=GREEN)
    if msg and front:
        label(sc, (0.15, 1.2, 0.5), msg, 0.07, (1, 1, 1))
    glow(sc, (0.0, 1.25, 0.6), 1.1, (0.6, 0.5, 1.0), 0.22)
    if front:
        return
    # gaming chair
    V(sc, (0, 0.5, 1.55), (0.7, 0.12, 0.6), '#1c1c22')
    V(sc, (0, 1.2, 1.9), (0.7, 1.2, 0.14), '#1c1c22')
    V(sc, (0, 1.4, 1.83), (0.4, 0.6, 0.02), PURPLE)
    V(sc, (0, 0.25, 1.55), (0.08, 0.4, 0.08), '#555555')


def living(sc, t, armchair_on=True):
    room(sc, '#7a4a52', '#8a6a4a')
    V(sc, (-0.5, 0.3, 1.9), (3.2, 0.6, 0.9), '#2f5a7a', 'fur')                            # couch
    V(sc, (-0.5, 0.85, 2.3), (3.2, 0.7, 0.3), '#2f5a7a', 'fur')
    for sx in (-2.15, 1.15):
        V(sc, (sx, 0.55, 1.9), (0.3, 0.5, 0.9), '#284e6a', 'fur')
    xmas_tree(sc, (-2.9, 0.0, 2.2), t, 1.1)
    for k, (x, c) in enumerate(((-2.4, '#e8322b'), (-3.0, '#ffd23f'), (-2.7, '#3f7fe0'))):
        V(sc, (x, 0.18, 1.3 + 0.2 * k), (0.34, 0.34, 0.34), c, 'clean')
        V(sc, (x, 0.18, 1.3 + 0.2 * k - 0.172), (0.06, 0.34, 0.01), '#ffffff')
    V(sc, (2.6, 2.1, 2.88), (1.0, 0.8, 0.06), '#f4f2ec')
    V(sc, (2.6, 2.1, 2.84), (0.84, 0.64, 0.02), '#16213e', 'clean')
    xmas_lights(sc, -3.3, 3.3, 3.9, 2.86, t, 16)
    wreath(sc, (-0.5, 2.8, 2.86), 0.8)
    sc.ell((0.0, 0.03, 0.6), (1.6, 0.02, 0.8), '#c94d4d', SMOOTH)
    V(sc, (-0.4, 0.25, 0.5), (1.2, 0.08, 0.5), '#8a5a33', 'plank')                        # coffee table
    for x in (-0.9, 0.1):
        V(sc, (x, 0.12, 0.5), (0.08, 0.22, 0.4), '#8a5a33')
    V(sc, (-0.6, 0.33, 0.5), (0.5, 0.06, 0.4), '#f4f1ea')                                 # a board game
    for k in range(4):
        sc.ell((-0.75 + 0.1 * k, 0.4, 0.45), (0.03, 0.05, 0.03), ['#e8322b', '#ffd23f', '#2ecc71', '#3f7fe0'][k], SMOOTH)
    if armchair_on:
        armchair(sc, 2.3, 1.5, -0.5, col='#8a5a33', blanket=False)
    glow(sc, (-2.9, 1.4, 2.0), 0.9, (1.0, 0.8, 0.5), 0.22)


def gramps_room(sc, t, lamp_on=True):
    room(sc, '#e8d3a0', '#8a6a4a')
    V(sc, (0.0, 0.3, 1.9), (2.6, 0.6, 1.6), '#7a5232', 'plank')                           # bed
    V(sc, (0.0, 0.65, 1.9), (2.5, 0.14, 1.5), '#f4f1ea')
    V(sc, (0.0, 0.75, 2.0), (2.4, 0.12, 1.2), '#2e7d32', 'stripe', '#c94d4d')               # quilt
    V(sc, (0.0, 1.3, 2.75), (2.6, 1.2, 0.1), '#7a5232', 'plank')
    side_table(sc, 1.8, 2.2, t, cw=False, lamp_on=lamp_on)
    V(sc, (-2.4, 2.1, 2.88), (1.1, 0.9, 0.06), '#f4f2ec')                                  # window
    V(sc, (-2.4, 2.1, 2.84), (0.9, 0.7, 0.02), '#16213e', 'clean')
    for k in range(4):
        V(sc, (-2.7 + 0.2 * k, 2.0 + 0.2 * (k % 2), 2.82), (0.04, 0.04, 0.01), '#ffffff')
    for k, x in enumerate((-0.9, 0.9)):                                                    # old photos
        V(sc, (x, 2.5, 2.88), (0.5, 0.4, 0.04), '#d4af37', 'metal')
        V(sc, (x, 2.5, 2.86), (0.4, 0.3, 0.02), ['#f4c8a0', '#8fc3e6'][k])
    xmas_lights(sc, -3.3, 3.3, 3.9, 2.86, t, 14)


def library(sc, t):
    room(sc, '#e6d8c0', '#9a7a5a', w=3.6)
    signboard(sc, (0, 3.6, 2.86), 1.3, 0.28, '#2f5a7a', 'LIBRARY', (1, 1, 1), 0.34)
    rng = np.random.default_rng(2)
    for r in range(4):
        V(sc, (0, 0.5 + 0.7 * r, 2.75), (7.0, 0.06, 0.4), '#7a5232', 'plank')
        x = -3.3
        while x < 3.3:
            w = rng.uniform(0.08, 0.16)
            V(sc, (x + w / 2, 0.5 + 0.7 * r + 0.25, 2.72), (w, rng.uniform(0.36, 0.46), 0.3),
              ['#c0392b', '#2f7fd6', '#2e7d32', '#ffd23f', '#7d3cff', '#ff8c1a'][int(rng.integers(6))])
            x += w + 0.01
    V(sc, (0.0, 0.32, 1.3), (5.0, 0.12, 0.7), '#8a5a33', 'plank')                          # long bench
    V(sc, (0.0, 0.62, 1.62), (5.0, 0.5, 0.1), '#8a5a33', 'plank')
    for x in (-2.3, 0.0, 2.3):
        V(sc, (x, 0.14, 1.3), (0.1, 0.28, 0.6), '#5a3a22')
    label(sc, (2.6, 3.0, 2.85), 'WI-FI: SIT CLOSER', 0.13, (0.15, 0.15, 0.2))


def town_hall(sc, t, seed=20):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=False, kids=True)
    V(sc, (0, 1.9, 3.2), (6.0, 3.8, 0.5), '#e8e0cc', 'brick', '#d8cfb8')
    V(sc, (0, 3.95, 3.1), (6.4, 0.3, 0.7), '#c9bfa6', 'clean')
    for sx in (-2.4, -0.8, 0.8, 2.4):
        V(sc, (sx, 1.9, 2.75), (0.35, 3.6, 0.35), '#f4f1ea', 'clean')
    signboard(sc, (0, 3.45, 2.9), 1.4, 0.26, '#1f4fa8', 'TOWN HALL', (1, 1, 1), 0.3)
    for k in range(3):
        V(sc, (0, 0.08 + 0.16 * k, 2.3 - 0.3 * k), (4.0, 0.16, 0.5), '#d8d2c6', 'clean')


def house_ext(sc, t, seed=31, big=0.0, nb=5):
    """our street at night: front-row house at x = 2.2 is ours (purple upstairs window, Christmas lights)."""
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=False, kids=False, benches=True)
    house_lights(sc, seed, 1.0)
    hz = HOUSE_Z - 1.27
    V(sc, (2.2 - 0.45 * 0.95, 1.15, hz), (0.5, 0.42, 0.01), PURPLE, glow=True)
    xmas_lights(sc, 0.6, 3.8, 2.15, hz - 0.05, t, 14, 0.08)
    snow(sc, t, (1.5, 0, 2.0), 70, 5.0, 9, 5.0)
    if big > 0:
        bars(sc, (2.2, 3.4 + 0.15 * math.sin(t * 2), hz - 0.3), big * nb, 2.2, 5, lit=GREEN, halo=0.35)


# ---------------------------------------------------------------- crowds (outdoor)
def walkers(sc, t, seed, n=14, near=1.0, far=6.0, avoid=None):
    crowd(sc, t, seed, n=n, xr=(-8, 8), pets=0.6, near=near, far=far, avoid=avoid)


TINT = {}
DIST = {(0, 2): 1.35, (0, 1): 1.5, (1, 0): 1.3, (1, 1): 1.4, (2, 1): 1.5, (3, 0): 1.8, (4, 0): 1.6, (5, 0): 1.7, (5, 1): 1.7,
        (5, 2): 1.6, (6, 0): 1.5, (6, 1): 1.6, (7, 0): 1.7, (7, 1): 1.9, (7, 2): 1.6, (8, 0): 1.5, (8, 1): 1.6,
        (10, 0): 1.4, (10, 1): 1.2, (10, 2): 1.5, (11, 1): 1.6, (12, 0): 1.4, (12, 1): 1.5, (13, 1): 1.5,
        (14, 0): 1.2, (14, 1): 1.5, (15, 0): 2.0, (15, 1): 1.0, (15, 2): 1.2, (13, 1): 1.8, (1, 1): 1.6}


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
        # ---------------------------------------------------------- 0: the rule (day) - zoom, library, bench couple
        if i == 0 and part == 0:
            street(sc, t, 0); walkers(sc, t, 1, n=20, near=-2.2, avoid=(0.0, 2.0, 0))
            bench(sc, 0.0, -2.05)
            noob(sc, (-0.3, 0.12, -1.95), 0.85, 0.0, sit=True, mood='smile', arm=0.1, arm2=1.0, hold=0.8, look=(0.4, -0.2),
                 **MOM)
            a = noob(sc, (0.32, 0.12, -1.95), 0.85, 0.0, sit=True, mood='smile', arm=1.0, hold=0.8, arm2=0.1,
                     look=(-0.4, -0.2), **DAD)
            h = a['hand-1']
            phone(sc, (h[0], h[1] + 0.1, h[2] - 0.1), 0.0, 1.3, 0.8)
            bars(sc, (0.0, 2.55, -1.95), 5 * ease((t - dur * 0.55) / 0.6), 0.9, 5, halo=0.2)
            return (sc,) + zoom_in(t, dur, (0.4, 1.9, -5.6), (0.0, 1.3, -1.95))
        if i == 0 and part == 1:
            library(sc, t)
            pairs = ((-1.9, TEEN1, GRAN2), (0.6, TEEN2, GRAN3))
            for k, (x, tn, gr) in enumerate(pairs):
                a = noob(sc, (x, 0.0, 1.35), 0.85, 0.0, sit=True, mood='smug', arm=0.1, arm2=1.0, hold=0.8,
                         look=(0, -0.4), lid=0.2, **tn)
                h = a['hand1']
                phone(sc, (h[0], h[1] + 0.1, h[2] - 0.1), 0.0, 1.2, 0.9)
                noob(sc, (x + 0.72, 0.0, 1.35), 0.85, -0.2, sit=True, mood='smile', arm=0.1, arm2=0.3, look=(-0.6, 0.1),
                     **gr)
                bars(sc, (x + 0.36, 2.45, 1.35), 3 + k, 0.7, 5)
            a = noob(sc, (2.6, 0.0, 0.9), 0.85, -0.5, mood='sad', arm=0.1, arm2=1.6 + 0.3 * math.sin(t * 5), hold=0.9,
                     look=(-0.2, 0.3), **rperson(np.random.default_rng(8)))
            bub(sc, (2.6, 2.5, 0.9), 'grandma, scoot', 0.0)
            vc.cat(sc, (-0.4, 0.0, 0.6), 0.6, 0.5, **CAT_COL, t=t)
            return (sc,) + cam((0.2, 1.7, -3.0), (0.2, 1.2, 1.2), t, dur, 0.15, 0.005, 50)
        if i == 0 and part == 2:
            street(sc, t, 2, cars=True); walkers(sc, t, 3, n=12, near=1.0)
            bench(sc, -0.6, -2.05); bench(sc, 1.05, -2.05)
            for k, (x, p) in enumerate(((-0.9, GRAN2), (-0.3, TEEN1))):
                noob(sc, (x, 0.12, -1.95), 0.85, 0.2 * (1 - 2 * k), sit=True, mood='smile', arm=0.1,
                     arm2=1.0 if k else 0.2, hold=0.8 if k else 0.0, look=((-1) ** k * 0.4, -0.1), **p)
            bars(sc, (-0.6, 2.45, -1.95), 4.0 + ease(t / 0.6), 0.8, 5, halo=0.15)
            a = noob(sc, (1.05, 0.12, -1.95), 0.85, 0.0, sit=True, mood='sad', arm=0.1, arm2=1.4, hold=0.9,
                     look=(0, 0.3), **TEEN2)
            h = a['hand1']
            phone(sc, (h[0], h[1] + 0.15, h[2] - 0.1), 0.0, 1.2, -0.2)
            bars(sc, (1.05, 2.45, -1.95), 0.0, 0.8, 5)
            return (sc,) + cam((0.0, 1.6, -6.4), (0.0, 1.3, -1.95), t, dur, 0.12, 0.006, 50)
        # ---------------------------------------------------------- 1: the mayor hugs his router
        if i == 1 and part == 0:
            town_hall(sc, t)
            crowd(sc, t, 21, n=12, xr=(-8, 8), pets=0.6, near=-2.2, far=1.5, avoid=(0.0, 3.5, 1.0), walking=True)
            a = noob(sc, (0.0, 0.48, 1.7), 0.95, 0.0, mood='sad', pose='hug', look=(0, -0.2), lid=0.3, **MAYOR)
            router(sc, (0.0, 1.55, 1.38), 1.0, 0.0, 0)
            bub(sc, (0.0, 3.4, 1.7), 'pls', 0.0)
            return (sc,) + cam((0.5, 2.0, -3.6), (0.0, 1.6, 1.7), t, dur, 0.2, 0.006, 48)
        if i == 1 and part == 1:
            town_hall(sc, t)
            a = noob(sc, (0.0, 0.48, 1.7), 0.95, 0.0, mood='sad', pose='hug', look=(0, -0.3), lid=0.5, **MAYOR)
            router(sc, (0.0, 1.55, 1.38), 1.0, 0.0, 0)
            bars(sc, (0.0, 2.95, 1.4), 0.0, 0.55, 5)
            return (sc,) + cam((0.25, 2.3, -0.4), (0.0, 2.25, 1.5), t, dur, 0.25, 0.003, 44)
        # ---------------------------------------------------------- 2: Jules, door locked, the sign (Christmas night)
        if i == 2 and part == 0:
            house_ext(sc, t)
            return (sc,) + zoom_in(t, dur, (2.0, 2.8, -0.6), (1.9, 1.5, HOUSE_Z - 1.3))
        if i == 2 and part == 1:
            hallway(sc, t, lamp_on=False)
            vc.cat(sc, (-0.2, 0.0, 1.6), 0.6, 0.5, **CAT_COL, t=t, look=(-0.5, 0.2))
            return (sc,) + cam((-0.4, 1.8, -1.6), (-1.0, 1.75, 2.9), t, dur, 0.3, 0.003, 46)
        # ---------------------------------------------------------- 3: always exactly one bar
        if i == 3 and part == 0:
            jules_room(sc, t, 'RANKED', 1.0)
            a = noob(sc, (0.0, 0.0, 1.45), 0.92, 0.0, sit=True, mood='smug', arm=0.9 + 0.05 * math.sin(t * 20),
                     hold=0.6, look=(0, 0.05), lid=0.25, **JULES)
            headset(sc, a, 0.92)
            return (sc,) + cam((0.7, 1.75, -1.4), (0.0, 1.45, 1.4), t, dur, 0.15, 0.003, 46)
        if i == 3 and part == 1:
            jules_room(sc, t, 'RANKED', 1.0, front=True)
            return (sc,) + cam((0.15, 1.4, 2.25), (0.0, 1.25, 0.45), t, dur, 0.2, 0.003, 48)
        # ---------------------------------------------------------- 4: Winter Cup final, one bar won't cut it
        if i == 4 and part == 0:
            jules_room(sc, t, 'WINTER CUP FINAL', 1.0)
            a = noob(sc, (0.0, 0.0, 1.45), 0.92, 0.0, sit=True, mood='angry', arm=0.95 + 0.06 * math.sin(t * 25),
                     hold=0.6, look=(0, 0.0), lid=0.1, **JULES)
            headset(sc, a, 0.92)
            return (sc,) + cam((-0.3, 1.5, -0.9), (0.0, 1.7, 1.45), t, dur, 0.3, 0.002, 44)
        if i == 4 and part == 1:
            jules_room(sc, t, 'WINTER CUP FINAL', 1.0, front=True, msg='LAG')
            return (sc,) + cam((-0.15, 1.4, 2.25), (0.0, 1.25, 0.45), t, dur, 0.2, 0.003, 48)
        # ---------------------------------------------------------- 5: the dog, the cat
        if i == 5 and part == 0:
            living(sc, t)
            a = noob(sc, (-0.9, 0.0, 1.85), 0.9, 0.2, sit=True, mood='flat', arm=0.1, arm2=1.0, hold=0.8, look=(0.3, -0.3),
                     **JULES)
            headset(sc, a, 0.9)
            h = a['hand1']; phone(sc, (h[0], h[1] + 0.1, h[2] - 0.1), 0.0, 1.2, 0.9)
            vc.dog(sc, (-0.1, 0.62, 1.8), 0.62, -0.4, **DOG_COL, t=t * 2, mood='smile', look=(-0.5, 0.2))
            bars(sc, (-0.5, 2.5, 1.8), 1.0, 0.7, 5)
            return (sc,) + cam((-0.3, 1.6, -1.6), (-0.5, 1.3, 1.8), t, dur, 0.2, 0.004, 46)
        if i == 5 and part == 1:
            living(sc, t)
            a = noob(sc, (-0.9, 0.0, 1.85), 0.9, 0.2, sit=True, mood='flat', arm=0.1, arm2=1.0, hold=0.8, look=(0.4, -0.1),
                     **JULES)
            headset(sc, a, 0.9)
            h = a['hand1']; phone(sc, (h[0], h[1] + 0.1, h[2] - 0.1), 0.0, 1.2, 0.9)
            vc.cat(sc, (-0.1, 0.62, 1.8), 0.62, math.pi * 0.8, **CAT_COL, t=t, lid=0.5, look=(0.4, 0.2))
            bars(sc, (-0.5, 2.5, 1.8), 0.0, 0.7, 5)
            return (sc,) + cam((-0.6, 1.5, -1.3), (-0.5, 1.25, 1.8), t, dur, 0.2, 0.004, 46)
        if i == 5 and part == 2:
            living(sc, t)
            cx = 0.2 + 1.2 * u
            vc.cat(sc, (cx, 0.0, 0.9), 0.75, math.pi / 2 + 0.3, **CAT_COL, t=t * 2, lid=0.55, mood='smug', look=(0.3, 0.2))
            noob(sc, (-0.9, 0.0, 1.85), 0.9, 0.5, sit=True, mood='flat', arm=0.1, look=(0.7, -0.2), **JULES)
            return (sc,) + cam((cx - 0.4, 0.9, -1.4), (cx, 0.55, 0.9), t, dur, 0.15, 0.004, 44)
        # ---------------------------------------------------------- 6: ask family? that's an L
        if i == 6 and part == 0:
            living(sc, t)
            for k, (x, p) in enumerate(((-1.6, MOM), (-0.5, DAD), (0.6, GRAMPS))):
                a = noob(sc, (x, 0.0, 1.85), 0.9, -0.3, sit=True, mood='smile', arm=0.1,
                         arm2=2.2 + 0.4 * math.sin(t * 8 + k) if k == 0 else 0.2, look=(0.6, 0.1),
                         talk=0.4 * tk(t, k, 8) if k == 0 else 0.0, **p)
            bub(sc, (-1.6, 2.6, 1.85), 'join us?', 0.0)
            vc.dog(sc, (0.5, 0.0, 0.8), 0.6, -0.6, **DOG_COL, t=t * 2, mood='smile')
            return (sc,) + cam((1.6, 1.7, -1.6), (-0.4, 1.3, 1.85), t, dur, 0.15, 0.004, 48)
        if i == 6 and part == 1:
            hallway(sc, t, jdoor=1.2 * (1 - ease((t - dur * 0.55) / 0.2)), lamp_on=False)
            jx = JX + 0.6 - 0.6 * ease(u * 1.4)
            noob(sc, (jx, 0.0, 2.2), 0.92, math.pi if u > 0.55 else 0.4, mood='smug', pose='shrug' if u < 0.55 else None,
                 look=(0, 0), **JULES)
            return (sc,) + cam((-0.8, 1.7, -1.2), (-1.2, 1.5, 2.6), t, dur, 0.2, 0.004, 46)
        # ---------------------------------------------------------- 7: final round, I went to bed, zero bars
        if i == 7 and part == 0:
            jules_room(sc, t, 'FINAL ROUND', 1.0)
            a = noob(sc, (0.0, 0.0, 1.45), 0.92, 0.0, sit=True, mood='angry', arm=0.95 + 0.07 * math.sin(t * 28),
                     hold=0.6, look=(0, 0.0), lid=0.15, **JULES)
            headset(sc, a, 0.92)
            return (sc,) + cam((0.0, 1.55, -0.6), (0.0, 1.75, 1.45), t, dur, 0.3, 0.002, 44)
        if i == 7 and part == 1:
            hallway(sc, t, gdoor=1.3 * (1 - ease((t - dur * 0.6) / 0.3)), chair=False, glight=True)
            gx = GX - 0.3 + 0.35 * ease(u * 1.5)
            if u < 0.75:
                noob(sc, (gx, 0.0, 2.6), 0.9, math.pi - 0.4, mood='smile', lid=0.6, arm=0.1, arm2=2.3,
                     **GRAMPS_PJ)
            return (sc,) + cam((1.6, 1.9, -0.2), (2.1, 1.85, 2.8), t, dur, 0.15, 0.003, 46)
        if i == 7 and part == 2:
            jules_room(sc, t, 'FINAL ROUND', 0.0, msg='NO CONNECTION')
            a = noob(sc, (0.0, 0.0, 1.45), 0.92, 0.0, sit=True, mood='shock', arm=0.4, arm2=2.4, look=(0, 0.1), **JULES)
            headset(sc, a, 0.92)
            return (sc,) + cam((0.4, 1.6, -0.4), (0.0, 1.7, 1.45), t, dur, 0.35, 0.006, 44)
        # ---------------------------------------------------------- 8: opens his door for the first time since summer
        if i == 8 and part == 0:
            jules_room(sc, t, '', 0.0)
            a = noob(sc, (1.05, 0.0, 1.1), 0.92, 0.5 - 0.6 * ease(u * 2), mood='flat', arm=0.1, arm2=0.2, look=(-0.6, 0.0),
                     walk=t * 6, swing=0.4, **JULES)
            headset(sc, a, 0.92)
            return (sc,) + cam((0.2, 1.8, -1.4), (0.8, 1.5, 1.1), t, dur, 0.2, 0.003, 46)
        if i == 8 and part == 1:
            hallway(sc, t, jdoor=1.4 * ease(u * 2.5), lamp_on=False)
            noob(sc, (JX, 0.0, 2.75 - 0.4 * ease(u * 2)), 0.92, 0.0, mood='flat', look=(0.4, -0.2), arm=0.1, **JULES)
            return (sc,) + cam((-0.9, 1.6, -0.8), (-1.2, 1.5, 2.6), t, dur, 0.25, 0.003, 46)
        # ---------------------------------------------------------- 9: a chair, a blanket, half a crossword
        if i == 9 and part == 0:
            hallway(sc, t, jdoor=1.4, lamp_on=False, dent=True)
            return (sc,) + cam((CX - 1.2, 1.7, -0.9), (CX + 0.2, 0.9, 2.35), t, dur, 0.25, 0.002, 44)
        if i == 9 and part == 1:
            hallway(sc, t, jdoor=1.4, lamp_on=False, dent=True)
            return (sc,) + cam((CX + 1.3, 1.5, 0.6), (CX + 0.4, 0.75, 2.2), t, dur, 0.25, 0.002, 44)
        if i == 9 and part == 2:
            hallway(sc, t, jdoor=1.4, lamp_on=False, dent=True)
            return (sc,) + cam((CX + 0.95, 2.0, 1.2), (CX + 0.93, 0.6, 2.43), t, dur, 0.25, 0.002, 44)
        # ---------------------------------------------------------- 10: chat, it was me
        if i == 10 and part == 0:
            hallway(sc, t, jdoor=0.0, lamp_on=True)
            a = noob(sc, (CX, 0.0, 2.25), 0.9, 0.0, sit=True, mood='smile', talk=speak(t), arm=0.1,
                     arm2=1.9 + 0.3 * math.sin(t * 7), look=(0, 0), **GRAMPS_PJ)
            return (sc,) + cam((CX + 0.2, 1.55, -0.3), (CX, 1.5, 2.3), t, dur, 0.25, 0.003, 44)
        if i == 10 and part == 1:
            hallway(sc, t, jdoor=0.0, lamp_on=True)
            a = noob(sc, (CX, 0.0, 2.25), 0.9, 0.0, sit=True, mood='flat', lid=0.75 + 0.2 * math.sin(t * 2), arm=0.1,
                     arm2=0.7, hold=0.5, look=(0, -0.3), **GRAMPS_PJ)
            h = a['hand1']
            crossword(sc, (h[0], h[1] + 0.1, h[2] - 0.12), 0.6, rotm(0, -0.6, 0), 0.3)
            bars(sc, (JX, 3.15, 2.85), 1.0, 0.45, 5)
            vc.cat(sc, (CX - 1.1, 0.0, 1.9), 0.55, 0.4, **CAT_COL, t=t, lid=0.6)
            return (sc,) + swoop((-0.8, 1.9, -1.4), (0.9, 1.7, -1.0), (-0.4, 1.5, 2.5), (0.2, 1.4, 2.5), t, dur, 46, 0.003)
        if i == 10 and part == 2:
            hallway(sc, t, jdoor=0.0, lamp_on=True)
            a = noob(sc, (CX, 0.0, 2.25), 0.9, 0.0, sit=True, mood='sad', pose='facepalm', **GRAMPS_PJ)
            crossword(sc, (CX + 0.05, 0.85, 1.8), 0.7, rotm(0, -0.9, 0), 0.25)
            label(sc, (CX - 0.9, 2.55, 2.2), '8 DOWN: ????', 0.0, kind='bubble')
            return (sc,) + cam((CX + 0.5, 1.5, 0.2), (CX, 1.35, 2.25), t, dur, 0.3, 0.002, 44)
        # ---------------------------------------------------------- 11: one round from winning, headset off
        if i == 11 and part == 0:
            jules_room(sc, t, 'ROUND 5: 1 WIN TO GO', 1.0, front=True, msg='bro??')
            return (sc,) + cam((0.15, 1.4, 2.25), (0.0, 1.25, 0.45), t, dur, 0.2, 0.003, 48)
        if i == 11 and part == 1:
            jules_room(sc, t, 'ROUND 5: 1 WIN TO GO', 1.0)
            k = ease((t - 0.15) / 0.5)
            a = noob(sc, (0.0, 0.0, 1.45), 0.92, 0.0, sit=True, mood='sad' if k < 0.5 else 'smile', arm=0.1,
                     arm2=2.8 - 1.6 * k, hold=0.3 * k, look=(0.3, 0.0), **JULES)
            if k < 0.35:
                headset(sc, a, 0.92)
            else:
                headset_in_hand(sc, a['hand1'], 0.9)
            return (sc,) + cam((0.2, 1.6, -0.5), (0.0, 1.75, 1.45), t, dur, 0.3, 0.002, 44)
        # ---------------------------------------------------------- 12: knocks, sits next to me, asks 8 down (+ held beat)
        if i == 12 and part == 0:
            hallway(sc, t, jdoor=1.4, chair=True, lamp_on=False, glight=False)
            rbxcast.KNOCK = abs(math.sin(t * 9)) if t < 0.9 else 0.0
            noob(sc, (GX - 0.55, 0.0, 2.25), 0.92, math.pi - 0.5, mood='flat', pose='knock', **JULES)
            return (sc,) + cam((0.4, 1.7, -0.8), (GX - 0.3, 1.6, 2.6), t, dur, 0.2, 0.003, 46)
        if i == 12 and part == 1:
            gramps_room(sc, t)
            k = ease((t - 0.3) / 0.6)
            g = noob(sc, (0.45, 0.0, 1.5), 0.9, -0.25, sit=True, mood='shock' if t < 0.8 else 'smile', arm=0.1,
                     arm2=0.3, look=(-0.6, 0.1), **GRAMPS_PJ)
            a = noob(sc, (-0.45, 0.0, 1.5), 0.92, 0.25, sit=True, mood='smile', talk=0.5 * tk(t, 0, 9) if 0.4 < t < 1.5 else 0,
                     arm=0.1, arm2=0.9, hold=0.6, look=(0.6, -0.1), **JULES)
            h = a['hand1']
            crossword(sc, (h[0] + 0.1, h[1] + 0.12, h[2] - 0.15), 0.7, rotm(0.25, -0.5, 0), 0.5)
            if 0.4 < t < 2.2:
                bub(sc, (-0.45, 2.45, 1.5), "what's 8 down?", 0.0)
            bars(sc, (0.0, 2.75, 1.6), 1.0 + 4.0 * ease((t - (dur - 1.4)) / 1.0), 0.6, 5, halo=0.25 * ease((t - dur + 1.4)))
            return (sc,) + cam((0.1, 1.7, -2.0), (0.0, 1.55, 1.5), t, dur, 0.35, 0.002, 46)
        # ---------------------------------------------------------- 13: five bars, we didn't use them
        if i == 13 and part == 0:
            house_ext(sc, t, big=1.0)
            return (sc,) + cam((2.0, 2.4, -1.0), (2.2, 2.6, HOUSE_Z - 1.4), t, dur, 0.15, 0.004, 50)
        if i == 13 and part == 1:
            gramps_room(sc, t)
            noob(sc, (0.45, 0.0, 1.5), 0.9, -0.25, sit=True, **laugh(t, 1, 0.3), **GRAMPS_PJ)
            a = noob(sc, (-0.45, 0.0, 1.5), 0.92, 0.25, sit=True, **laugh(t, 2, 0.3), **JULES)
            crossword(sc, (0.0, 0.83, 1.15), 0.8, rotm(0, -1.2, 0), 0.7)
            phone(sc, (1.72, 0.6, 2.05), 0.3, 1.2, 1.5708, on=False)
            phone(sc, (1.9, 0.6, 2.3), -0.2, 1.2, 1.5708, on=False)
            return (sc,) + cam((0.6, 1.6, -1.1), (0.4, 1.2, 1.6), t, dur, 0.2, 0.003, 48)
        # ---------------------------------------------------------- 14: perceive me, a little
        if i == 14 and part == 0:
            hallway(sc, t, jdoor=0.0, sign=SIGN_NEW, lamp_on=True)
            vc.dog(sc, (-0.4, 0.0, 1.8), 0.6, 0.5, **DOG_COL, t=t * 2, mood='smile')
            return (sc,) + cam((-1.0, 1.85, 0.4), (JX, 1.8, 2.9), t, dur, 0.3, 0.003, 44)
        if i == 14 and part == 1:
            living(sc, t)
            for k, (x, p) in enumerate(((-1.6, MOM), (-0.5, JULES), (0.6, DAD))):
                noob(sc, (x, 0.0, 1.85), 0.9, 0.2 * (1 - k), sit=True, **(laugh(t, k, 0.2) if k != 1 else
                     dict(mood='smile', pose='cheer')), **p)
            vc.dog(sc, (0.6, 0.0, 0.8), 0.6, -0.6, **DOG_COL, t=t * 2, mood='smile')
            return (sc,) + cam((0.0, 1.6, -1.9), (-0.5, 1.3, 1.85), t, dur, 0.15, 0.004, 48)
        # ---------------------------------------------------------- 15: the cat sits next to me. six bars.
        if i == 15 and part == 0:
            living(sc, t)
            noob(sc, (2.3, 0.0, 1.5), 0.9, -0.5, sit=True, mood='smile', arm=0.1, arm2=0.5, look=(-0.4, -0.2), **GRAMPS)
            k = ease(u * 1.3)
            vc.cat(sc, (1.2 + 0.55 * k, 0.0 + 0.62 * ease(u * 1.6 - 0.4), 1.1 + 0.25 * k), 0.6, math.pi / 2 + 0.6,
                   **CAT_COL, t=t * 2, lid=0.4, mood='smile')
            return (sc,) + cam((1.0, 1.6, -1.2), (2.0, 1.2, 1.4), t, dur, 0.2, 0.003, 46)
        if i == 15 and part == 1:
            living(sc, t)
            noob(sc, (2.3, 0.0, 1.5), 0.9, -0.5, sit=True, mood='smug', arm=0.1, arm2=0.1, look=(-0.2, 0.0), **GRAMPS)
            vc.cat(sc, (1.85, 0.62, 1.32), 0.6, math.pi / 2 + 0.6, **CAT_COL, t=t, lid=0.8, mood='smile')
            bars(sc, (2.15, 2.75, 1.4), 6.0, 0.6, 6, halo=0.2)
            return (sc,) + cam((0.5, 1.9, -2.0), (1.9, 1.5, 1.4), t, dur, 0.2, 0.002, 44)
        if i == 15 and part == 2:
            living(sc, t)
            noob(sc, (-0.9, 0.0, 1.85), 0.9, 0.5, sit=True, mood='smile', pose='facepalm', **JULES)
            vc.dog(sc, (-0.1, 0.62, 1.8), 0.62, -0.4, **DOG_COL, t=t * 2, mood='smile', look=(-0.5, 0.2))
            noob(sc, (2.3, 0.0, 1.5), 0.9, -0.5, sit=True, mood='smug', arm=0.1, arm2=0.5, **GRAMPS)
            vc.cat(sc, (1.85, 0.62, 1.32), 0.6, math.pi / 2 + 0.6, **CAT_COL, t=t, lid=0.8)
            return (sc,) + cam((-0.5, 1.7, -2.0), (-0.6, 1.3, 1.8), t, dur, 0.15, 0.004, 50)
        raise ValueError((i, part))
    return b


KIND = {}
for key in [(2, 0), (13, 0)]:
    KIND[key] = 'night'
for key in [(2, 1), (6, 1), (7, 1), (8, 1), (9, 0), (9, 1), (9, 2), (12, 0), (14, 0), (10, 0), (10, 1), (10, 2)]:
    KIND[key] = 'hall'
for key in [(3, 0), (3, 1), (4, 0), (4, 1), (7, 0), (7, 2), (8, 0), (11, 0), (11, 1)]:
    KIND[key] = 'gamer'
for key in [(5, 0), (5, 1), (5, 2), (6, 0), (12, 1), (13, 1), (14, 1), (15, 0), (15, 1), (15, 2)]:
    KIND[key] = 'warm'
KIND[(10, 1)] = 'dim'

STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 2): [('+1 BAR', 0.3, 0.27, 0.2, 9, (0.3, 1.0, 0.55), 130, -0.08)],
    (1, 1): [('0 BARS', 0.5, 0.22, 0.15, 9, (1.0, 0.35, 0.35), 140, 0.06)],
    (6, 1): [('L', 0.74, 0.26, 0.3, 9, (1.0, 0.3, 0.3), 260, 0.12)],
    (10, 1): [('DAY 1', 0.5, 0.2, 0.05, 0.75, (1.0, 0.9, 0.4), 120, -0.05),
              ('DAY 365', 0.5, 0.2, 0.8, 9, (1.0, 0.9, 0.4), 130, 0.05)],
    (12, 1): [('HEART', 0.5, 0.2, 2.6, 9, (1.0, 0.35, 0.5), 110, 0.0)],
    (15, 1): [('6 BARS', 0.4, 0.22, 0.2, 9, (0.3, 1.0, 0.55), 140, -0.07)],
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
        a = music(total, sum(D[:12]) + 0.3) * 0.9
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