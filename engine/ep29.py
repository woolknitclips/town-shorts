# STORY SPINE (episode 025, mood: FUNNY)  -- category: WEATHER (complaining makes it rain on you)
# RULE: in this town, every time you complain, it rains on you. Ripples: dads in traffic live in hurricanes; the mayor
#   said "nice hat" once and town hall has been a desert ever since (cactus, tumbleweed, mayor in shades).
# HERO: Marco, 15, next door. Certified hater - grey hoodie, black beanie, his own raincloud; no sun since kindergarten.
#   WANT: number one on the town's Rain Leaderboard (Grandma Edna has held it since 1979).
#   FLAW: he hates on everything and has never said one nice thing.
# STAKES: the crown - the only thing he's ever been good at; losing it in public is the worst L there is.
# SIDE CHARACTERS WITH A POINT OF VIEW: Gary the mailman (never complains, so his yard is bone dry; he just wants his
#   one sad sunflower to win the flower show). Edna (the champ; complaining is her art form - "this tea is too wet").
# THE TURN (lines 8-9): at the Complaint-Off finals Marco sees where his rain goes: off the stage, out the door, into a
#   flowerpot. Gary's. The late mail he complains about every day was late ON PURPOSE - for two years Gary has stood
#   under Marco's cloud. Marco wasn't a hater. He was a sprinkler.
# THE CHOICE (10-11): the sunflower is wilting at the noon flower show and Marco is one complaint from the crown. He
#   walks off the stage; Edna wins. A public L - he gives up the only title he wants.
# PAYOFF: he complains over the sunflower all morning ("My knees hurt. I'm fifteen."); it wins first place and grows
#   past the post office (held beat).
# CHANGE: Marco says the first nice thing of his life ("Nice flower.") and the sun hits him for the first time since
#   kindergarten.
# PLANTS: (1) the late mail (line 5) -> the reveal (9) -> the button (15: late again, Marco complains, Gary says thanks).
#   (2) the sad sunflower in Gary's bag (6) -> the flowerpot (8) -> wilting (10) -> first place (13).
#   (3) "no sun since kindergarten" (3) -> "first sun since kindergarten" (14).
# THEME (never said): whatever you put out lands on somebody - you might as well aim it.
# SETUP/JOKE: 0 S, 1 J, 2 J, 3 J, 4 S+J (Edna), 5 S (plant), 6 J (bone dry), 7 J (mid/wet), 8 TURN, 9 J (sprinkler),
#   10 S (stakes), 11 CHOICE + J (public L), 12 J (I'm fifteen), 13 peak + held beat, 14 CHANGE, 15 J button (callback).
# TRENDS (Dec 2026 search): "mid", "chopped"-style hater talk, "chat", "a public L", "locked in", "certified".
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

OUT = 'ep29'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, when you complain, it rains on you.',
         'Dads in traffic? Hurricane.',
         "The mayor said 'nice hat' once. Desert.",
         'Marco next door: certified hater. No sun since kindergarten.',
         'Goal: beat Grandma Edna for number one in rain.',
         'Top complaint? The mailman. Late. Every day.',
         'Gary never complains. Bone dry. Carries a sad sunflower.',
         "Complaint-Off finals. 'Clouds are mid. Soup is wet.'",
         "Then he saw where his rain went. Gary's flowerpot.",
         'The late mail? On purpose. Marco was a sprinkler.',
         'His sunflower was wilting. Marco: one complaint from the crown.',
         'He walked off. Edna won. Chat, a public L.',
         "He complained over it all morning. 'My knees hurt. I'm fifteen.'",
         'First place.',
         "Marco said, 'Nice flower.' First sun since kindergarten.",
         'Next day the mail was late. Marco complained. Gary said thanks.']
N = len(LINES)
# word indexes where a new shot starts; a negative number = that many seconds before the end of the line (held beats)
SPLIT = {0: 6, 2: 6, 3: [3, 5], 4: 3, 5: 4, 6: [3, 5], 7: 2, 8: 7, 9: [3, 5], 10: 4, 11: 3, 12: 6, 13: -1.25, 14: 4,
         15: [6, 8]}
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
PAUSE = {13: 1.25}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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
TINTS.update(rain=(0.8, 0.84, 0.96), memory=(1.0, 0.88, 0.7))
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


# ---------------------------------------------------------------- cast for this episode
MS, GS = 0.92, 0.95                                        # Marco / Gary scale
MARCO = dict(skin='#e2a873', shirt='#2a2a33', jacket='#6b7a8f', pants='#1f2a44', hat='beanie', hatcol='#1c1c22',
             hair='#111111')
GARY = dict(skin='#a8693f', shirt='#9fc5e8', pants='#1f3a6a', hat='mail', hatcol='#1f3a6a', hair='#2a1a10')
EDNA = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#7d3cff', pants='#6a5a8a', hat='bun', hair='#e9e7e3', glasses=True)
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#c8102e',
             hair='#9a9a9a')
HATLADY = dict(skin='#6e4429', shirt='#ffd23f', pants='#7a2a3a', hat='long', hair='#1a1410')
DAD = dict(skin='#f5cd8f', shirt='#ff8c1a', pants='#3a3a3a', hat='hair', hair='#5a3a22', glasses=True)
JUDGE = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#2e7d32', pants='#2a2a30', hat='hair', hair='#9a9a9a', glasses=True)
TERRA, SAND = '#c96a3a', '#ead29a'
GRN, RED, YEL, CYA, GRY, BLU = (0.3, 0.95, 0.5), (1.0, 0.3, 0.3), (1.0, 0.86, 0.1), (0.45, 0.85, 1.0), (0.75, 0.75, 0.8), (0.4, 0.7, 1.0)


# ---------------------------------------------------------------- props
def cloud(sc, p, t, s=1.0, dark=0.0, rain=True, bolt=False, seed=0, floor=0.12, wide=1.0):
    """a personal raincloud: puffy, bobbing, rains straight down on whoever complained."""
    if s <= 0.03:
        return
    c0, c1 = np.array([0.88, 0.9, 0.94]), np.array([0.36, 0.39, 0.47])
    col = c0 * (1 - dark) + c1 * dark
    hx = '#%02x%02x%02x' % tuple(int(v * 255) for v in col)
    bob = 0.04 * math.sin(t * 2.1 + seed)
    x, y, z = p[0], p[1] + bob, p[2]
    for k, (dx, dy, r) in enumerate(((-0.24, 0.0, 0.21), (0.0, 0.09, 0.27), (0.25, 0.01, 0.2), (-0.1, -0.06, 0.19),
                                     (0.13, -0.06, 0.19), (0.38, -0.04, 0.14), (-0.38, -0.04, 0.14))):
        sc.ell((x + dx * s * wide, y + dy * s, z + 0.03 * (k % 2) * s), (r * s, r * 0.82 * s, r * 0.9 * s), hx, SMOOTH)
    if rain:
        rng = np.random.default_rng(seed)
        top, bot = y - 0.12 * s, floor
        span = max(0.2, top - bot)
        for k in range(int((12 + 10 * s) * wide)):
            dx, dz, ph = rng.uniform(-0.4, 0.4) * s * wide, rng.uniform(-0.22, 0.22) * s, rng.uniform(0, span)
            yy = top - ((t * 4.8 + ph) % span)
            sc.box((x + dx, yy, z + dz), (0.013, 0.07, 0.013), '#7fb8ff', SMOOTH, round_=0.01)
    if bolt and (t * 5 + seed) % 1.0 < 0.5:
        pts = [(0.0, -0.1), (-0.12, -0.32), (0.07, -0.35), (-0.07, -0.6)]
        for a, b in zip(pts[:-1], pts[1:]):
            m = ((a[0] + b[0]) / 2 * s + x + 0.42 * s, (a[1] + b[1]) / 2 * s + y, z - 0.1 * s)
            L = math.hypot(b[0] - a[0], b[1] - a[1]) * s / 2
            ang = math.atan2(b[0] - a[0], -(b[1] - a[1]))
            sc.box(m, (0.032 * s, L, 0.02 * s), '#ffe14d', EMIT, round_=0.005, R=rotm(0, 0, ang))


def puddle(sc, x, z, r=0.7, y=0.125, t=0.0, k=0):
    sc.ell((x, y, z), (r, 0.006, r * 0.7), '#6fa8e8', SMOOTH)
    for j in range(3):                                              # rain rings
        q = ((t * 1.3 + j / 3 + k * 0.17) % 1.0)
        rr = 0.05 + 0.18 * q
        sc.ell((x + r * 0.5 * math.cos(j * 2.1 + k), y + 0.004, z + r * 0.35 * math.sin(j * 2.1 + k)), (rr, 0.003, rr * 0.7),
               '#bfe0ff', SMOOTH)


def umbrella(sc, hand, col='#ff4d6d', s=1.0):
    x, y, z = hand
    sc.box((x, y + 0.45 * s, z), (0.015, 0.5 * s, 0.015), '#2a2a30', SMOOTH, round_=0.01)
    sc.ell((x, y + 0.95 * s, z), (0.62 * s, 0.3 * s, 0.62 * s), col, PLASTIC)
    sc.ell((x, y + 0.88 * s, z), (0.6 * s, 0.22 * s, 0.6 * s), '#ffffff', PLASTIC)


def pot(sc, p, s=1.0):
    x, y, z = p
    sc.cyl((x, y + 0.15 * s, z), 0.2 * s, 0.15 * s, TERRA, PLASTIC, round_=0.03 * s)
    sc.cyl((x, y + 0.31 * s, z), 0.23 * s, 0.04 * s, '#b85a2e', PLASTIC, round_=0.02 * s)
    sc.cyl((x, y + 0.33 * s, z), 0.19 * s, 0.015 * s, '#4a2e1a', SMOOTH, round_=0.01 * s)


def sunflower(sc, base, h=1.0, droop=0.0, s=1.0, t=0.0, with_pot=True, yaw=0.0, k=0):
    """an original sunflower: terracotta pot, green stem, two leaves, brown disc with yellow petals.
    droop 0..1 bends the head down (wilting); h = stem height in metres."""
    x, y, z = base
    if with_pot:
        pot(sc, base, s)
        y += 0.3 * s
    hs = s * (1 + max(0.0, h - 1.2) * 0.22)                         # a giant flower gets a giant head
    sw = 0.03 * math.sin(t * 1.7 + k) * (1 - droop)
    sc.push((x, y, z), rotm(yaw, 0, sw), 1.0)
    th = 0.035 * hs
    sc.box((0, h / 2, 0), (th, h / 2, th), '#3f8f3a', SMOOTH, round_=0.01)
    for j, (ly, sd) in enumerate(((0.35, 1), (0.6, -1))):
        sc.ell((sd * 0.13 * hs, h * ly, 0), (0.14 * hs, 0.05 * hs, 0.08 * hs), '#4a9a3c', SMOOTH,
               R=rotm(0, 0, sd * (0.5 + 0.6 * droop)))
    sc.push((0, h, 0), rotm(0, -1.3 * droop, 0), 1.0)              # head (droop pitches it down)
    sc.push((0, 0.08 * hs, -0.02 * hs), None, 1.0)
    pcol = '#ffd23f' if droop < 0.5 else '#e8b83a'
    for j in range(12):
        a = j / 12 * 2 * math.pi
        sc.ell((0.2 * hs * math.cos(a), 0.2 * hs * math.sin(a), 0.0), (0.11 * hs, 0.05 * hs, 0.02 * hs), pcol, SMOOTH,
               R=rotm(0, 0, a))
    sc.ell((0, 0, -0.025 * hs), (0.14 * hs, 0.14 * hs, 0.04 * hs), '#6b3d1e', SMOOTH)
    if droop < 0.35:                                                # a happy little face appears when it perks up
        for sx in (-1, 1):
            sc.ell((sx * 0.05 * hs, 0.03 * hs, -0.06 * hs), (0.018 * hs, 0.026 * hs, 0.01 * hs), '#141414', SMOOTH)
    sc.pop(); sc.pop(); sc.pop()


def watch_label(sc, pos, text):
    label(sc, pos, text, 0.17, kind='bubble')


def mailbag(sc, a, pos, s, yaw, flower=True, droop=0.35, t=0.0):
    R = rotm(yaw, 0, 0)
    q = np.array(pos) + R @ np.array([-0.26 * s, 0.92 * s, -0.33 * s])
    sc.box(tuple(q), (0.17 * s, 0.2 * s, 0.09 * s), '#8a5a33', SMOOTH, round_=0.02, R=R)
    sc.box(tuple(q + R @ np.array([0, 0.12 * s, -0.095 * s])), (0.17 * s, 0.08 * s, 0.01 * s), '#6b4226', SMOOTH,
           round_=0.01, R=R)
    for j in range(3):                                              # letters poking out
        sc.box(tuple(q + R @ np.array([-0.06 * s + j * 0.05 * s, 0.22 * s, 0.0])), (0.04 * s, 0.05 * s, 0.006 * s),
               '#f4f1ea', SMOOTH, round_=0.002, R=R)
    sc.box(tuple(np.array(pos) + R @ np.array([0.0, 1.38 * s, -0.25 * s])), (0.03 * s, 0.46 * s, 0.01 * s), '#6b4226',
           SMOOTH, round_=0.005, R=R @ rotm(0, 0, 0.75))           # strap
    if flower:
        sunflower(sc, tuple(q + R @ np.array([0.06 * s, 0.18 * s, 0.0])), 0.42 * s, droop, 0.55 * s, t, with_pot=False)


def marco(sc, pos, s=MS, yaw=0.0, cloud_s=1.25, dark=0.62, rain=True, wet=True, seed=1, bolt=False, t=0.0, **kw):
    kk = dict(MARCO); kk.update(kw)
    kk.setdefault('mood', 'angry')
    a = noob(sc, pos, s, yaw, **kk)
    if cloud_s > 0.03:
        tp = a['top']
        cloud(sc, (tp[0], tp[1] + 0.32, tp[2]), vc.T, cloud_s, dark, rain, bolt, seed, floor=pos[1] + 0.02)
        if rain and wet:
            puddle(sc, pos[0], pos[2], 0.55 * cloud_s, pos[1] + 0.006, vc.T, seed)
    return a


def gary(sc, pos, s=GS, yaw=0.0, bag=True, flower=True, droop=0.35, t=0.0, **kw):
    kk = dict(GARY); kk.update(kw)
    kk.setdefault('mood', 'smile')
    a = noob(sc, pos, s, yaw, **kk)
    if bag:
        mailbag(sc, a, pos, s, yaw, flower, droop, t)
    return a


def edna(sc, pos, s=0.85, yaw=0.0, cloud_s=1.6, t=0.0, **kw):
    kk = dict(EDNA); kk.update(kw)
    kk.setdefault('mood', 'smug')
    a = noob(sc, pos, s, yaw, **kk)
    if cloud_s > 0.03:
        tp = a['top']
        cloud(sc, (tp[0], tp[1] + 0.4, tp[2]), vc.T, cloud_s, 0.85, True, True, 7, floor=pos[1] + 0.02)
        puddle(sc, pos[0], pos[2], 0.75, pos[1] + 0.006, vc.T, 3)
    return a


def teacup(sc, h):
    sc.cyl((h[0], h[1] + 0.06, h[2] - 0.08), 0.06, 0.05, '#f4f1ea', PLASTIC, round_=0.01)
    sc.cyl((h[0], h[1] + 0.1, h[2] - 0.08), 0.05, 0.005, '#8a5a33', SMOOTH, round_=0.003)


def cactus(sc, x, z, s=1.0, k=0):
    g = ['#3f8f3a', '#4a9a3c'][k % 2]
    V(sc, (x, 0.75 * s, z), (0.3 * s, 1.5 * s, 0.3 * s), g, 'ribs')
    for sd, hh in ((-1, 0.7), (1, 0.95)):
        V(sc, (x + sd * 0.28 * s, hh * s, z), (0.3 * s, 0.14 * s, 0.2 * s), g, 'ribs')
        V(sc, (x + sd * 0.38 * s, (hh + 0.25) * s, z), (0.16 * s, 0.5 * s, 0.16 * s), g, 'ribs')
    V(sc, (x, 1.55 * s, z), (0.12 * s, 0.1 * s, 0.12 * s), '#ff6f91', 'clean')


def tumbleweed(sc, x, z, t, s=1.0):
    r = 0.3 * s
    sc.ell((x, r + 0.12 + 0.08 * abs(math.sin(t * 6)), z), (r, r, r), '#a8834f', FELT, R=rotm(0, 0, -t * 5))


def desert(sc, t):
    V(sc, (0, 0.13, 2.5), (14, 0.03, 9.5), SAND, 'clean')
    for k, (x, z, s) in enumerate(((-4.3, 2.0, 1.1), (3.9, 1.2, 0.9), (-2.8, 3.6, 0.8), (5.2, 3.4, 1.2), (-5.6, 0.0, 0.9))):
        cactus(sc, x, z, s, k)
    for k in range(4):
        sc.ell((-3 + k * 2.1, 0.16, 0.3 + (k % 2) * 1.6), (0.25, 0.08, 0.2), '#c9b07a', SMOOTH)   # rocks


def town_hall(sc, z=4.9, door_open=False):
    """a small civic building with columns, steps and a sign (the front faces the camera)."""
    V(sc, (0, 1.9, z + 1.1), (6.4, 3.6, 2.2), '#f2e6cf', 'brick', '#e6d6b8')
    V(sc, (0, 3.9, z + 0.05), (6.8, 0.36, 0.3), '#f8f2e4', 'clean')
    for j in range(3):                                              # pediment steps
        V(sc, (0, 4.25 + 0.22 * j, z + 0.2), (5.6 - 1.8 * j, 0.22, 0.4), '#f8f2e4', 'clean')
    signboard(sc, (0, 3.9, z - 0.13), 1.6, 0.17, '#2a3a5a', 'TOWN HALL', (1, 0.95, 0.8), 0.24)
    for x in (-2.2, -1.0, 1.0, 2.2):
        sc.cyl((x, 2.0, z - 0.35), 0.16, 1.75, '#fbf7ee', PLASTIC, round_=0.03)
    V(sc, (0, 1.0, z - 0.02), (1.1, 1.8, 0.06), '#fff3c8' if door_open else '#5a3d2b', 'clean' if door_open else 'plank',
      glow=door_open)
    for j in range(3):                                              # steps
        V(sc, (0, 0.06 + 0.05 * j, z - 0.7 + 0.22 * j), (5.4 - 0.4 * j, 0.12 + 0.1 * j, 0.5), '#e9e3d6', 'clean')


def leaderboard(sc, c, marco_rank='2', t=0.0, edna_txt='1. EDNA   since 1979', marco_txt='2. MARCO'):
    x, y, z = c
    for sx in (-1.45, 1.45):
        V(sc, (x + sx, y / 2, z + 0.05), (0.14, y, 0.14), '#2a2a30', 'metal')
    V(sc, (x, y, z), (3.2, 2.0, 0.12), '#1f2a44', 'clean')
    V(sc, (x, y + 1.06, z - 0.02), (3.3, 0.16, 0.14), '#ffd23f', 'clean')
    label(sc, (x, y + 0.72, z - 0.07), 'RAIN LEADERBOARD', 0.26, (1.0, 0.86, 0.2))
    label(sc, (x, y + 0.25, z - 0.07), edna_txt, 0.2, (1, 1, 1))
    label(sc, (x, y - 0.2, z - 0.07), marco_txt, 0.2, (0.6, 0.85, 1.0))
    label(sc, (x, y - 0.62, z - 0.07), '3. THE DENTIST', 0.17, (0.7, 0.7, 0.75))
    cloud(sc, (x - 1.25, y + 0.25, z - 0.12), t, 0.35, 0.8, False, seed=2)


def hall_room(sc, t, stream=0.0, puddles=True):
    """town hall auditorium: stage with red curtain, banner, bunting, two mics, exit door at the back right."""
    room(sc, '#e3d2b0', '#9a744e', w=3.6, d=3.0)
    stage(sc, z=1.2)
    V(sc, (0, 2.85, 2.86), (3.8, 0.42, 0.04), '#fff4d6', 'clean')
    label(sc, (0, 2.85, 2.83), 'COMPLAINT-OFF FINALS', 0.28, (0.65, 0.08, 0.1))
    for k in range(9):                                              # bunting
        V(sc, (-2.4 + k * 0.6, 3.55 - 0.08 * abs(math.sin(k)), 2.85), (0.26, 0.3, 0.02),
          ['#ff4d4d', '#ffd23f', '#3f7fe0'][k % 3], 'clean', R=rotm(0, 0, math.pi / 4))
    V(sc, (3.0, 0.95, 2.94), (0.8, 1.8, 0.04), '#fff6d8', 'clean', glow=True)          # exit door, daylight outside
    V(sc, (3.0, 2.0, 2.9), (0.5, 0.18, 0.03), '#2ecc71', 'clean', glow=True)
    label(sc, (3.0, 2.0, 2.87), 'EXIT', 0.13, (1, 1, 1))
    for x in (-0.85, 0.95):
        mic(sc, (x, 1.95, 1.35), 1.3)
    if puddles:
        sc.ell((-0.85, 0.615, 1.75), (0.55, 0.006, 0.4), '#6fa8e8', SMOOTH)
    if stream > 0:                                                  # the runoff: stage -> floor -> out the exit door
        pts = [(-0.85, 0.62, 1.5), (0.2, 0.62, 1.05), (2.3, 0.62, 1.0), (2.6, 0.03, 0.85), (2.9, 0.03, 2.0), (3.0, 0.03, 2.9)]
        L = len(pts) - 1
        for j in range(L):
            if j / L > stream:
                break
            a, b = np.array(pts[j]), np.array(pts[j + 1])
            for q in np.linspace(0, 1, 9):
                p = a + (b - a) * q
                wob = 0.03 * math.sin(t * 9 + q * 7 + j)
                sc.ell((p[0], p[1] + 0.015, p[2] + wob), (0.16, 0.02, 0.12), '#4f9cff', SMOOTH)


def audience(sc, t, seed, mood='smile', facing=math.pi, umbrellas=True, react=None, xs=None, z0=-0.3):
    rng = np.random.default_rng(seed)
    cols = ['#ff4d6d', '#ffd23f', '#3f7fe0', '#2ecc71']
    pos = xs or [(-2.7, z0), (-1.5, z0 - 0.4), (1.6, z0 - 0.4), (2.8, z0), (-3.1, z0 - 1.4), (-1.9, z0 - 1.6),
                 (2.0, z0 - 1.6), (3.2, z0 - 1.4)]
    for k, (x, z) in enumerate(pos):
        p = rperson(rng)
        kw = dict(mood=mood, arm=0.1, arm2=0.1, look=(0, 0.3))
        if react == 'shock':
            kw = dict(mood='shock', arm=0.4, arm2=0.4 + 0.2 * (k % 2), look=(0.3, 0.2))
        elif react == 'cheer':
            kw = dict(mood='smile', pose='cheer')
        elif react == 'laugh':
            kw = laugh(t, k)
        a = noob(sc, (x, 0.0, z), 0.8, facing + (0.25 if x < 0 else -0.25), **kw, **p)
        if umbrellas and k % 3 == 0 and react != 'cheer':
            h = a['hand1']
            umbrella(sc, (h[0], h[1] + 0.1, h[2]), cols[k % 4], 0.6)


def tent(sc, z=2.0, w=2.4):
    for sx in (-w, w):
        for sz in (z - 0.9, z + 0.9):
            V(sc, (sx, 1.25, sz), (0.08, 2.5, 0.08), '#f4f2ec', 'metal')
    for k in range(8):                                              # striped canopy
        x = -w + (k + 0.5) * (2 * w / 8)
        V(sc, (x, 2.58, z), (2 * w / 8 + 0.01, 0.14, 2.0), ['#ff4d4d', '#ffffff'][k % 2], 'clean')
        V(sc, (x, 2.42, z - 1.0), (2 * w / 8 + 0.01, 0.2, 0.04), ['#ff4d4d', '#ffffff'][k % 2], 'clean')
    V(sc, (0, 2.95, z - 1.02), (2.6, 0.42, 0.05), '#2a3a5a', 'clean')
    label(sc, (0, 2.95, z - 1.06), 'FLOWER SHOW', 0.3, (1, 0.9, 0.4))
    V(sc, (0, 0.42, z + 0.2), (3.8, 0.84, 0.9), '#f4f2ec', 'stripe', '#dfe8f4')     # judging table
    rng = np.random.default_rng(4)
    for k, x in enumerate((-1.5, -0.9, -0.3, 0.6, 1.2, 1.7)):
        pot(sc, (x, 0.84, z + 0.2), 0.55)
        for j in range(3):
            sc.ell((x + (j - 1) * 0.07, 1.14 + 0.04 * j, z + 0.2), (0.07, 0.07, 0.07),
                   ['#ff4d6d', '#b06cff', '#ffffff', '#ff8c1a'][(k + j) % 4], SMOOTH)


def post_office(sc, x=4.6, z=6.2):
    V(sc, (x, 1.9, z), (3.6, 3.8, 2.4), '#d9e4f0', 'brick', '#c8d4e2')
    V(sc, (x, 3.95, z), (3.8, 0.3, 2.6), '#3a5a8a', 'clean')
    signboard(sc, (x, 3.35, z - 1.24), 1.4, 0.2, '#3a5a8a', 'POST OFFICE', (1, 1, 1), 0.26)
    V(sc, (x, 1.0, z - 1.22), (0.9, 1.8, 0.05), '#5a3d2b', 'plank')
    for sx in (-1.2, 1.2):
        V(sc, (x + sx, 1.9, z - 1.22), (0.7, 0.7, 0.04), '#8fc3e6', 'clean')
    V(sc, (x + 1.7, 3.0, z - 1.4), (0.06, 6.0, 0.06), '#c9c9c4', 'metal')               # flag pole
    V(sc, (x + 2.05, 5.6, z - 1.4), (0.66, 0.4, 0.03), '#3f7fe0', 'clean')


def show_set(sc, t, seed, post=True, tent_on=True, crowd_n=10):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=False, kids=True, benches=True)
    if post:
        post_office(sc)
    if tent_on:
        tent(sc)
    crowd(sc, t, seed + 1, n=crowd_n, xr=(-8, 8), pets=0.6, near=3.0, far=6.5, avoid=(4.6, 2.2, 9))


def ribbon(sc, p, s=1.0):
    sc.cyl(p, 0.1 * s, 0.015 * s, '#3f7fe0', PLASTIC, round_=0.01, R=rotm(0, math.pi / 2, 0))
    for sx in (-1, 1):
        sc.box((p[0] + sx * 0.04 * s, p[1] - 0.14 * s, p[2]), (0.03 * s, 0.08 * s, 0.008 * s), '#3f7fe0', SMOOTH,
               round_=0.004, R=rotm(0, 0, sx * 0.2))
    label(sc, (p[0], p[1], p[2] - 0.02), '1ST', 0.07, (1, 1, 1))


def crown_cushion(sc, p, s=1.0):
    sc.box(p, (0.25 * s, 0.05 * s, 0.2 * s), '#c8102e', SMOOTH, round_=0.04)
    x, y, z = p
    sc.cyl((x, y + 0.11 * s, z), 0.12 * s, 0.06 * s, GOLD, PLASTIC, round_=0.01)
    for k in range(5):
        a = k / 5 * 2 * math.pi
        sc.box((x + 0.11 * s * math.cos(a), y + 0.2 * s, z + 0.11 * s * math.sin(a)), (0.02 * s, 0.04 * s, 0.02 * s), GOLD,
               PLASTIC, round_=0.01)


def porch_set(sc, t, seed=21, cars=True, mail=True):
    """the front sidewalk in front of Marco's place: busy sunny street behind, his blue mailbox."""
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=True, benches=True)
    crowd(sc, t, seed + 1, n=12, xr=(-8, 8), pets=0.6, near=1.0, far=6.5)
    if mail:
        mailbox(sc, -1.75, -1.5)
        label(sc, (-1.75, 1.0, -1.71), 'MARCO', 0.07, (1, 1, 1))


# ---------------------------------------------------------------- shot plan
KIND, DIST, DARKEN = {}, {}, {}
DIST.update({(0, 1): 1.35})
for _k in [(0, 1), (3, 1), (5, 1), (7, 1), (9, 2), (12, 1), (15, 1)]:
    KIND[_k] = 'rain'
for _k in [(9, 0), (9, 1)]:
    KIND[_k] = 'memory'
for _k in [(14, 1)]:
    KIND[_k] = 'gold'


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
        T = vc.T
        # ------------------------------------------------ 0: the rule
        if key == (0, 0):                   # island -> a sunny street; one guy complains and gets his own cloud
            porch_set(sc, t, 3, mail=False)
            rng = np.random.default_rng(5)
            g1, g2 = rperson(rng), rperson(rng)
            g1.update(shirt='#ff4d4d', hat='cap', hatcol='#222222')
            k = ease((t - wl(4)) / 0.4)
            a = noob(sc, (-0.6, 0.12, -1.9), 0.92, 0.35, mood='angry' if t > wl(3) else 'flat', pose='shrug' if t > wl(3) else None,
                     look=(0.4, 0.1), talk=0.5 * tk(t) if wl(3) < t < wl(5) else 0.0, **g1)
            tp = a['top']
            cloud(sc, (tp[0], tp[1] + 0.32, tp[2]), T, 1.2 * k, 0.55, k > 0.6, seed=4)
            noob(sc, (0.8, 0.12, -1.9), 0.9, -0.4, mood='smile', look=(-0.5, 0.1), arm=0.1, arm2=0.2, **g2)
            vc.dog(sc, (1.55, 0.12, -2.1), 0.6, -0.4, fur='#f2f2f2', t=t)
            label(sc, (-0.6, 3.4, -1.9), 'ugh, mondays.', 0.17, kind='bubble') if t > wl(3) else None
            return (sc,) + zoom_in(t, dur, (0.1, 2.0, -6.8), (0.1, 1.6, -1.9))
        if key == (0, 1):                   # close: rain pours on him; everyone else is in the sun
            porch_set(sc, t + off, 3, mail=False)
            rng = np.random.default_rng(5)
            g1, g2 = rperson(rng), rperson(rng)
            g1.update(shirt='#ff4d4d', hat='cap', hatcol='#222222')
            a = noob(sc, (-0.3, 0.12, -1.9), 0.92, 0.1, mood='sad', look=(0, 0.6), arm=0.3, arm2=0.3, **g1)
            tp = a['top']
            cloud(sc, (tp[0], tp[1] + 0.32, tp[2]), T, 1.2, 0.6, True, seed=4)
            puddle(sc, -0.3, -1.9, 0.6, 0.126, T, 1)
            noob(sc, (1.1, 0.12, -1.9), 0.9, -0.5, mood='smile', look=(-0.6, 0.2), pose='point', **g2)
            return (sc,) + cam((0.35, 2.0, -6.2), (0.35, 1.7, -1.9), t, dur, 0.18, 0.006, 48)
        # ------------------------------------------------ 1: dads in traffic
        if key == (1, 0):
            suburb(sc, t, 9); town_life(sc, t, 9, cars=False, kids=False, benches=True)
            for k, x in enumerate((-4.6, -2.3, 2.3, 4.6)):                    # a traffic jam (nobody moves)
                car(sc, x, LANES[0], ['#e8322b', '#2f7fd6', '#f4c430', '#2ecc71'][k], 1, t)
            car(sc, 0.0, LANES[0], '#ffffff', 1, t)
            V(sc, (-0.62, 0.85, LANES[0] - 0.42), (0.5, 0.32, 0.02), '#9fc6dd', 'clean')
            a = noob(sc, (0.15, 0.12, -1.85), 0.92, -0.25, mood='angry', pose='facepalm' if t > 0.7 else 'shrug', **DAD)
            cloud(sc, (0.0, 3.2, -0.9), T, 2.3, 0.9, True, True, seed=6, floor=0.05, wide=1.5)
            puddle(sc, 0.0, -0.9, 1.2, 0.03, T, 2)
            crowd(sc, t, 10, n=10, xr=(-8, 8), pets=0.5, near=3.0, far=6.5)
            label(sc, (3.0, 1.7, LANES[0]), 'beep', 0.14, kind='bubble') if t > 0.9 else None
            return (sc,) + swoop((-2.0, 2.0, -7.6), (1.4, 2.6, -8.0), (0.0, 1.8, -1.2), (0.0, 1.9, -1.2), t, dur, 50, 0.01)
        # ------------------------------------------------ 2: the mayor
        if key == (2, 0):                   # the mayor compliments a hat (no rain), the lady beams
            suburb(sc, t, 12, plaza=True); town_life(sc, t, 12, cars=False, kids=True)
            town_hall(sc)
            noob(sc, (-0.65, 0.12, -1.2), 0.95, yaw_to(-0.65, -1.2, 0.8, -1.3) * 0.6, mood='smile', talk=0.6 * tk(t, 0, 12) if t < 0.9 else 0,
                 pose='point', look=(0.6, 0.1), **MAYOR)
            a = noob(sc, (0.75, 0.12, -1.3), 0.88, yaw_to(0.75, -1.3, -0.75, -1.2) * 0.6, mood='smile', look=(-0.6, 0.1), arm=0.1,
                     arm2=2.0, **HATLADY)
            tp = a['top']
            sc.cyl((tp[0], tp[1] - 0.2, tp[2]), 0.42, 0.03, '#ff8fd1', PLASTIC, round_=0.02)          # her big hat
            sc.cyl((tp[0], tp[1] - 0.1, tp[2]), 0.2, 0.11, '#ff8fd1', PLASTIC, round_=0.04)
            for k in range(4):
                sc.ell((tp[0] - 0.16 + 0.1 * k, tp[1] - 0.04, tp[2] - 0.16), (0.06, 0.06, 0.06), ['#ffd23f', '#ffffff'][k % 2], SMOOTH)
            label(sc, (-0.65, 3.2, -1.2), 'nice hat.', 0.17, kind='bubble')
            crowd(sc, t, 13, n=10, xr=(-8, 8), pets=0.6, near=3.5, far=6.5, avoid=(0, 3.5, 9))
            return (sc,) + cam((0.05, 2.1, -6.8), (0.05, 1.8, -1.25), t, dur, 0.15, 0.006, 48)
        if key == (2, 1):                   # ...town hall has been a desert since: cactus, tumbleweed, mayor in shades
            suburb(sc, t, 12, plaza=True)
            desert(sc, t)
            town_hall(sc)
            tumbleweed(sc, -3.0 + 3.2 * u, -0.6, t)
            noob(sc, (0.5, 0.14, -0.6), 0.95, -0.15, mood='flat', arm=0.1, arm2=1.2, hold=0.4, glasses='shades',
                 **{k: v for k, v in MAYOR.items() if k != 'glasses'})
            sc.ell((2.8, 6.6, 9.0), (0.9, 0.9, 0.2), '#fff2a0', EMIT)                                   # big sun
            glow(sc, (2.8, 6.6, 9.0), 2.0, (1.0, 0.9, 0.5), 0.45)
            vc.cat(sc, (-1.2, 0.14, -0.9), 0.6, 0.4, fur='#e6d3b3', t=t, lid=0.7)
            return (sc,) + cam((1.0, 2.2, -7.6), (0.3, 2.0, 0.8), t, dur, 0.16, 0.006, 50)
        # ------------------------------------------------ 3: Marco
        if key == (3, 0):                   # zoom down onto Marco by his mailbox - the only cloud on the block
            porch_set(sc, t, 21)
            marco(sc, (-0.5, 0.12, -1.9), MS, 0.15, look=(0.2, 0.1), arm=0.1, arm2=0.1)
            vc.cat(sc, (1.6, 0.12, -2.1), 0.55, -0.4, fur='#555555', t=t)
            return (sc,) + zoom_in(t, dur, (0.0, 2.1, -6.2), (-0.1, 1.8, -1.9), start_c=(-3, 22, -18), start_g=(0, 0, 2))
        if key == (3, 1):                   # close: certified hater
            porch_set(sc, t + off, 21)
            marco(sc, (-0.3, 0.12, -1.9), MS, 0.0, look=(0.5, 0.0), pose='point' if t > 0.3 else None, arm=0.1)
            label(sc, (-0.3, 3.3, -1.9), 'mid.', 0.17, kind='bubble') if t > 0.35 else None
            return (sc,) + cam((0.2, 2.15, -4.9), (-0.1, 2.0, -1.9), t, dur, 0.2, 0.004, 46)
        if key == (3, 2):                   # wide-ish: his house is the only grey one; a duck swims in his yard
            suburb(sc, t, 21); town_life(sc, t, 21, cars=True, kids=False)
            cloud(sc, (2.2, 5.2, 8.0), T, 3.6, 0.7, True, seed=9, floor=0.05, wide=1.6)
            puddle(sc, 2.2, 6.0, 1.5, 0.02, T, 4)
            vc.duck(sc, (2.0 + 0.3 * math.sin(t * 1.5), 0.02, 6.0), 0.7, 0.4, t=t)
            crowd(sc, t, 23, n=10, xr=(-8, 8), pets=0.5, near=-2.5, far=1.0)
            return (sc,) + cam((0.2, 3.0, -3.2), (1.6, 2.4, 7.0), t, dur, 0.14, 0.006, 50)
        # ------------------------------------------------ 4: the leaderboard
        if key == (4, 0):                   # over-the-shoulder: Marco looks up at the Rain Leaderboard
            suburb(sc, t, 25, plaza=True); town_life(sc, t, 25, cars=False, kids=True)
            leaderboard(sc, (0.4, 3.0, 2.4), t=t)
            marco(sc, (-1.6, 0.12, -1.6), MS, math.pi - 0.3, look=(0, 0.5), arm=0.1, arm2=0.1, cloud_s=0.85)
            crowd(sc, t, 26, n=10, xr=(-8, 8), pets=0.6, near=3.6, far=6.5)
            return (sc,) + cam((-2.4, 3.0, -5.4), (0.4, 2.9, 2.4), t, dur, 0.16, 0.006, 48)
        if key == (4, 1):                   # low angle: Grandma Edna, the champ, a storm all her own
            suburb(sc, t, 25, plaza=True); town_life(sc, t, 25, cars=False, kids=False)
            leaderboard(sc, (2.6, 2.3, 3.4), t=t)
            a = edna(sc, (-0.2, 0.12, -1.0), 0.88, 0.2, mood='smug', arm=0.1, arm2=1.0, hold=0.5, look=(0.3, 0.2))
            teacup(sc, a['hand1'])
            label(sc, (-0.2, 3.65, -1.0), 'this tea is too wet.', 0.17, kind='bubble') if t > 0.3 else None
            crowd(sc, t, 27, n=8, xr=(-8, 8), pets=0.6, near=3.6, far=6.5)
            return (sc,) + cam((0.3, 1.2, -5.6), (-0.1, 2.6, -1.0), t, dur, 0.15, 0.005, 50)
        # ------------------------------------------------ 5: the mailman is late
        if key == (5, 0):                   # Marco at the mailbox, pointing down the street at Gary strolling up
            porch_set(sc, t, 21)
            marco(sc, (-0.9, 0.12, -1.9), MS, -0.5, look=(0.7, 0.0), pose='point')
            gx = 2.4 - 0.7 * u
            gary(sc, (gx, 0.12, -1.9), GS, 0.9, walk=t * 5, swing=0.6, look=(-0.4, 0.1), t=t)
            return (sc,) + cam((0.4, 2.2, -8.2), (0.4, 1.6, -1.9), t, dur, 0.06, 0.006, 60)
        if key == (5, 1):                   # LATE. the clock on the mailbox says so
            porch_set(sc, t + off, 21)
            marco(sc, (-0.6, 0.12, -1.9), MS, -0.35, look=(0.6, 0.1), pose='shrug', talk=0.0)
            gary(sc, (0.8, 0.12, -1.95), GS, 0.5, mood='smile', look=(-0.5, 0.1), pose='wave', t=t)
            label(sc, (-0.6, 3.3, -1.9), 'you\'re late.', 0.17, kind='bubble')
            return (sc,) + cam((0.1, 2.1, -7.0), (0.1, 1.85, -1.9), t, dur, 0.18, 0.005, 48)
        # ------------------------------------------------ 6: Gary
        if key == (6, 0):                   # Gary waves to everyone, sunny, not a complaint in him
            porch_set(sc, t, 31, mail=False)
            gary(sc, (0.0, 0.12, -1.9), GS, 0.0, mood='smile', pose='wave', look=(0.3, 0.2), t=t)
            rng = np.random.default_rng(33)
            noob(sc, (-1.5, 0.12, -1.7), 0.85, 0.6, mood='smile', pose='wave', **rperson(rng))
            vc.dog(sc, (1.3, 0.12, -2.1), 0.6, -0.5, fur='#c98a4b', t=t, talk=tk(t, 1) * 0.5)
            label(sc, (0.0, 3.2, -1.9), 'lovely day.', 0.17, kind='bubble')
            return (sc,) + cam((0.0, 2.1, -7.2), (-0.1, 1.8, -1.9), t, dur, 0.15, 0.006, 48)
        if key == (6, 1):                   # bone dry: Gary's yard is cracked dirt and one cactus
            suburb(sc, t, 34); town_life(sc, t, 34, cars=True, kids=False)
            V(sc, (1.3, 0.03, 6.2), (3.0, 0.04, 2.0), '#c9a56a', 'clean')
            for k in range(7):
                V(sc, (-0.1 + k * 0.45, 0.055, 6.0 + 0.4 * math.sin(k * 2.3)), (0.5, 0.005, 0.03), '#8a6a3a', 'clean',
                  R=rotm(0.6 * math.sin(k * 1.7), 0, 0))
            cactus(sc, 0.4, 6.6, 0.8, 1)
            gary(sc, (1.3, 0.0, 5.6), GS, 0.0, mood='smile', look=(0, 0.2), arm=0.1, arm2=0.1, t=t)
            sc.ell((-0.5, 6.0, 12.0), (0.9, 0.9, 0.2), '#fff2a0', EMIT)
            crowd(sc, t, 35, n=8, xr=(-8, 8), pets=0.5, near=-2.5, far=1.0)
            return (sc,) + cam((1.3, 2.2, -1.4), (1.3, 1.5, 5.6), t, dur, 0.2, 0.005, 46)
        if key == (6, 2):                   # close on the bag: one sad little sunflower
            porch_set(sc, t + off, 31, mail=False)
            gary(sc, (0.2, 0.12, -1.9), GS, 0.0, mood='smile', look=(-0.6, -0.5), arm=0.1, arm2=0.1, droop=0.55, t=t)
            return (sc,) + cam((-0.1, 1.8, -4.6), (0.0, 1.55, -1.9), t, dur, 0.15, 0.004, 44)
        # ------------------------------------------------ 7: the Complaint-Off
        if key == (7, 0):                   # wide: the finals, the crowd under umbrellas
            hall_room(sc, t)
            marco(sc, (-0.85, 0.6, 1.65), MS, 0.0, look=(0, 0.1), arm=0.1, arm2=0.1, wet=False, dark=0.7)
            edna(sc, (0.95, 0.6, 1.65), 0.85, 0.0, arm=0.1, arm2=0.1, look=(-0.4, 0.1))
            audience(sc, t, 41, mood='smile')
            return (sc,) + cam((0.0, 2.5, -6.0), (0.0, 2.1, 1.5), t, dur, 0.12, 0.006, 50)
        if key == (7, 1):                   # close: Marco at the mic, locked in
            hall_room(sc, t)
            marco(sc, (-0.85, 0.6, 1.65), MS, 0.0, look=(0, 0.1), talk=speak(t), pose='point' if t > 1.0 else None,
                  arm=0.1, arm2=1.2, wet=False, dark=0.8, cloud_s=1.4, bolt=True)
            return (sc,) + cam((-0.35, 2.7, -1.6), (-0.85, 2.55, 1.65), t, dur, 0.2, 0.005, 46)
        # ------------------------------------------------ 8: the turn
        if key == (8, 0):                   # his rain runs off the stage, across the floor, out the exit door
            hall_room(sc, t, stream=0.35 + 0.65 * u)
            marco(sc, (-0.85, 0.6, 1.65), MS, -0.7, look=(0.8, -0.3), mood='shock', arm=0.3, arm2=0.3, wet=False)
            edna(sc, (0.95, 0.6, 1.65), 0.85, 0.0, arm=0.1, arm2=0.1, look=(-0.4, 0.1))
            return (sc,) + swoop((-0.6, 2.4, -4.6), (0.6, 2.4, -4.4), (0.0, 1.8, 1.6), (1.0, 1.2, 1.6), t, dur, 58, 0.004)
        if key == (8, 1):                   # outside: the stream runs down the steps into a flowerpot. Gary's.
            suburb(sc, t, 12, plaza=True)
            desert(sc, t)
            town_hall(sc, door_open=True)
            for q in np.linspace(0, 1, 18):                                    # runoff: door -> steps -> pot
                z = 4.85 - 1.6 * q
                y = 0.36 * (1 - min(1, q * 1.6)) + 0.15
                sc.ell((0.15 * math.sin(q * 5 + t * 6), y, z), (0.12, 0.01, 0.1), '#6fa8e8', SMOOTH)
            sunflower(sc, (0.1, 0.14, 3.05), 0.5, 0.15, 0.7, t)
            gary(sc, (0.75, 0.14, 3.1), GS, 0.6, mood='smile', lid=0.9, look=(-0.6, -0.4), arm=0.1, arm2=0.1, bag=True,
                 flower=False, t=t)
            sparkle(sc, (0.1, 1.2, 2.9), t, 5, 0.3, 0.8)
            return (sc,) + cam((0.4, 1.9, -1.4), (0.45, 1.2, 3.1), t, dur, 0.18, 0.005, 50)
        # ------------------------------------------------ 9: the reveal (memory tint)
        if key == (9, 0):                   # every day: Marco yells "late", Gary holds the pot under Marco's cloud
            porch_set(sc, t, 21, cars=False)
            marco(sc, (-0.5, 0.12, -1.9), MS, -0.35, look=(0.6, 0.1), talk=0.6 * tk(t, 0, 14), pose='point', cloud_s=1.7,
                  dark=0.65)
            gary(sc, (0.55, 0.12, -1.95), GS, 0.4, mood='smile', look=(-0.5, 0.3), arm=0.1, arm2=1.0, hold=0.7, bag=True,
                 flower=False, t=t)
            sunflower(sc, (0.05, 0.9, -2.2), 0.35, 0.3, 0.5, t)
            return (sc,) + cam((0.05, 2.1, -6.8), (0.05, 1.8, -1.9), t, dur, 0.15, 0.005, 48)
        if key == (9, 1):                   # on purpose: Gary waits around the corner on a bench, watch, sandwich
            porch_set(sc, t + off, 37, cars=False, mail=False)
            bench(sc, 0.0, -1.75)
            gary(sc, (-0.25, 0.12, -1.75), GS * 0.92, 0.0, sit=True, mood='smug', look=(-0.3, -0.2), arm=0.1, arm2=1.3,
                 hold=0.6, bag=False, t=t)
            sunflower(sc, (0.6, 0.58, -1.75), 0.35, 0.3, 0.5, t)
            sc.box((-0.05, 1.12, -2.05), (0.12, 0.04, 0.09), '#e0b070', SMOOTH, round_=0.02)     # his sandwich
            sc.box((-0.05, 1.15, -2.05), (0.125, 0.012, 0.095), '#5ab046', SMOOTH, round_=0.005)
            label(sc, (-0.25, 2.65, -1.75), '...two more minutes.', 0.17, kind='bubble')
            return (sc,) + cam((0.3, 1.7, -5.2), (0.15, 1.4, -1.75), t, dur, 0.18, 0.004, 46)
        if key == (9, 2):                   # Marco realises: he's a sprinkler
            porch_set(sc, t + off, 21)
            marco(sc, (-0.2, 0.12, -1.9), MS, 0.0, mood='shock', look=(0, 0.2), arm=0.5, arm2=0.5, cloud_s=1.4)
            return (sc,) + cam((0.0, 2.2, -4.0), (-0.15, 2.05, -1.9), t, dur, 0.25, 0.004, 44)
        # ------------------------------------------------ 10: stakes
        if key == (10, 0):                  # the flower show: Gary's sunflower is wilting, Gary looks at the clock
            show_set(sc, t, 51, post=False)
            V(sc, (0.0, 0.3, 0.5), (0.7, 0.6, 0.7), '#f4f2ec', 'clean')
            sunflower(sc, (0.0, 0.6, 0.5), 0.6, 0.85 + 0.1 * u, 0.75, t)
            gary(sc, (0.95, 0.12, 0.4), GS, 0.6, mood='sad', look=(-0.6, -0.4), arm=0.1, arm2=0.1, bag=True, flower=False, t=t)
            signboard(sc, (-0.95, 1.5, 0.3), 0.55, 0.22, '#ffd23f', 'JUDGING: NOON', (0.2, 0.15, 0.05), 0.12)
            V(sc, (-0.95, 0.7, 0.33), (0.08, 1.4, 0.08), '#8a5a33', 'plank')
            return (sc,) + cam((0.3, 1.9, -4.8), (0.3, 1.3, 0.5), t, dur, 0.18, 0.005, 48)
        if key == (10, 1):                  # back at the finals: the crown on its cushion, Marco hesitates
            hall_room(sc, t)
            marco(sc, (-0.85, 0.6, 1.65), MS, 0.15, mood='flat', look=(-0.5, -0.2), arm=0.1, arm2=0.1, wet=False, dark=0.7)
            edna(sc, (0.95, 0.6, 1.65), 0.85, 0.0, arm=0.1, arm2=0.1, look=(-0.4, 0.1))
            noob(sc, (0.05, 0.6, 2.2), 0.85, 0.0, mood='flat', arm=0.1, arm2=0.1, hold=0.9, **JUDGE)
            crown_cushion(sc, (0.05, 1.6, 1.85), 1.0)
            return (sc,) + cam((-0.2, 2.3, -3.4), (-0.2, 2.0, 1.7), t, dur, 0.18, 0.004, 48)
        # ------------------------------------------------ 11: the choice
        if key == (11, 0):                  # he walks off the stage; the crowd gasps
            hall_room(sc, t)
            mx = -0.85 - 2.0 * ease(u * 1.1)
            marco(sc, (mx, 0.6 if mx > -2.3 else 0.0, 1.6), MS, math.pi / 2, mood='flat', walk=t * 7, swing=0.8,
                  look=(0, 0), wet=False, dark=0.7)
            edna(sc, (0.95, 0.6, 1.65), 0.85, 0.3, mood='shock', arm=0.2, arm2=0.2, look=(-0.6, 0.1))
            audience(sc, t, 41, react='shock', facing=math.pi, umbrellas=False, xs=[(-3.0, -0.4), (3.0, -0.4), (-2.9, -1.6), (2.9, -1.6)])
            label(sc, (3.0, 2.4, -0.4), 'no way', 0.15, kind='bubble')
            return (sc,) + cam((0.0, 2.6, -6.4), (-0.8, 1.7, 1.4), t, dur, 0.12, 0.006, 50)
        if key == (11, 1):                  # Edna wins the crown
            hall_room(sc, t)
            a = edna(sc, (0.1, 0.6, 1.65), 0.88, 0.0, mood='smile', pose='cheer', cloud_s=1.4)
            tp = a['top']
            crown_cushion(sc, (tp[0], tp[1] - 0.2, tp[2]), 0.8)
            confetti(sc, t, 40, (-2.5, 2.5), (0.5, 2.5), 4.0)
            audience(sc, t, 43, react='cheer', facing=math.pi)
            return (sc,) + cam((0.3, 2.0, -3.0), (0.1, 2.0, 1.65), t, dur, 0.2, 0.006, 48)
        # ------------------------------------------------ 12: complaining for good
        if key == (12, 0):                  # flower show: Marco complains over the sunflower, it starts to drink
            show_set(sc, t, 51, post=False)
            V(sc, (0.0, 0.3, 0.5), (0.7, 0.6, 0.7), '#f4f2ec', 'clean')
            sunflower(sc, (0.0, 0.6, 0.5), 0.6 + 0.2 * u, 0.85 - 0.45 * u, 0.75, t)
            marco(sc, (-0.7, 0.12, 0.55), MS, -0.6, look=(0.6, -0.3), talk=0.5 * tk(t, 0, 13), pose='shrug', wet=False,
                  cloud_s=1.5)
            gary(sc, (0.85, 0.12, 0.4), GS, 0.6, mood='shock', look=(-0.6, 0.0), arm=0.1, arm2=0.1, bag=True, flower=False, t=t)
            return (sc,) + cam((0.05, 2.1, -5.6), (0.05, 1.6, 0.5), t, dur, 0.16, 0.005, 48)
        if key == (12, 1):                  # close: "my knees hurt. I'm fifteen."
            show_set(sc, t + off, 51, post=False)
            V(sc, (0.0, 0.3, 0.5), (0.7, 0.6, 0.7), '#f4f2ec', 'clean')
            sunflower(sc, (0.0, 0.6, 0.5), 0.8 + 0.15 * u, 0.4 - 0.3 * u, 0.75, t)
            marco(sc, (-0.75, 0.12, 0.55), MS, -0.35, look=(0.3, 0.0), talk=speak(t), pose='facepalm' if t > 1.2 else 'shrug',
                  wet=False, cloud_s=1.5)
            return (sc,) + cam((-0.3, 2.3, -2.2), (-0.5, 2.0, 0.55), t, dur, 0.2, 0.005, 46)
        # ------------------------------------------------ 13: first place (held beat)
        if key == (13, 0):                  # the judge pins a blue ribbon; Gary and the crowd cheer
            show_set(sc, t, 51, post=True)
            V(sc, (0.0, 0.3, 0.5), (0.7, 0.6, 0.7), '#f4f2ec', 'clean')
            sunflower(sc, (0.0, 0.6, 0.5), 1.0, 0.0, 0.8, t)
            ribbon(sc, (0.0, 1.35, 0.32), 1.2)
            noob(sc, (-1.0, 0.12, 0.6), 0.88, -0.5, mood='smile', arm=0.1, arm2=1.6, look=(0.5, 0.1), **JUDGE)
            gary(sc, (1.0, 0.12, 0.4), GS, 0.5, mood='smile', pose='cheer', bag=True, flower=False, t=t)
            return (sc,) + cam((0.0, 2.0, -4.8), (0.0, 1.6, 0.5), t, dur, 0.16, 0.006, 48)
        if key == (13, 1):                  # it grows past the post office (camera tilts up the giant stem)
            show_set(sc, t + off, 51, post=True, crowd_n=8)
            hh = 1.0 + 5.4 * ease(u * 1.15)
            sunflower(sc, (2.0, 0.12, 2.6), hh, 0.0, 1.3, t)
            ribbon(sc, (2.0, 1.4 + hh * 0.3, 2.45), 1.6)
            rng = np.random.default_rng(61)
            for k, x in enumerate((-0.6, 0.6, 3.4, 4.6)):
                noob(sc, (x, 0.12, 0.6 + 0.3 * (k % 2)), 0.82, yaw_to(x, 0.6, 2.0, 2.6) + math.pi, pose='cheer', mood='smile',
                     **rperson(rng))
            gy = 1.6 + 4.6 * ease(u * 1.05)
            return (sc,) + swoop((0.6, 1.8, -4.6), (0.6, 3.6, -6.6), (1.8, 1.8, 2.6), (2.4, gy, 3.6), t, dur, 52, 0.004)
        # ------------------------------------------------ 14: the change
        if key == (14, 0):                  # Marco, small smile: "Nice flower." Gary turns, stunned
            show_set(sc, t, 51, post=True, tent_on=True)
            V(sc, (0.0, 0.3, 0.5), (0.7, 0.6, 0.7), '#f4f2ec', 'clean')
            marco(sc, (-0.5, 0.12, -0.3), MS, -0.45, mood='smile' if t > 0.4 else 'flat', look=(0.5, 0.1), talk=speak(t),
                  arm=0.1, arm2=0.1, wet=False, cloud_s=1.25 * (1 - 0.5 * ease(u)), rain=False)
            gary(sc, (0.9, 0.12, -0.35), GS, 0.5, mood='shock' if t < 0.9 else 'smile', look=(-0.6, 0.1), arm=0.1, arm2=0.1,
                 bag=True, flower=False, t=t)
            return (sc,) + cam((0.2, 2.1, -5.6), (0.2, 1.85, -0.3), t, dur, 0.18, 0.005, 46)
        if key == (14, 1):                  # the cloud breaks; sunlight hits him for the first time since kindergarten
            show_set(sc, t + off, 51, post=True, tent_on=True)
            k = ease(u * 1.6)
            a = marco(sc, (-0.2, 0.12, -0.3), MS, 0.0, mood='smile', lid=0.75, look=(0, 0.5), pose='cheer' if u > 0.55 else None,
                      arm=0.2, arm2=0.2, wet=False, cloud_s=0.9 * (1 - k), rain=False)
            tp = a['top']
            for j in range(4):                                                 # cloud puffs drift apart
                sc.ell((tp[0] + (j - 1.5) * (0.3 + 1.6 * k), tp[1] + 0.4 + 0.4 * k, tp[2] + 0.2), (0.2 * (1 - k) + 0.02,) * 3,
                       '#d8dbe4', SMOOTH) if k < 0.95 else None
            beam(sc, (tp[0] + 0.6, tp[1] + 4.0, tp[2] + 0.5), (tp[0], tp[1] - 2.0, tp[2]), 0.3, 1.0, 0.25 * k)
            sparkle(sc, (tp[0], tp[1] - 0.3, tp[2] - 0.2), t, 6, 0.5, 1.0) if k > 0.5 else None
            return (sc,) + cam((0.1, 2.2, -3.6), (-0.15, 2.05, -0.3), t, dur, 0.22, 0.004, 46)
        # ------------------------------------------------ 15: button
        if key == (15, 0):                  # next day: sunny, Marco waits at the mailbox; Gary strolls up late
            porch_set(sc, t, 21)
            a = marco(sc, (-0.9, 0.12, -1.9), MS, -0.4, mood='flat', look=(0.6, 0.0), arm=0.1, arm2=1.0, hold=0.7, cloud_s=0.0)
            h = a['hand1']
            phone(sc, (h[0], h[1] + 0.1, h[2] - 0.1), -0.4, 1.4, 0.9)
            gary(sc, (2.2 - 0.7 * u, 0.12, -1.9), GS, 0.9, walk=t * 5, swing=0.6, look=(-0.4, 0.1), t=t, flower=True, droop=0.0)
            return (sc,) + cam((0.35, 2.2, -8.2), (0.35, 1.6, -1.9), t, dur, 0.06, 0.006, 60)
        if key == (15, 1):                  # Marco complains - the cloud pops back
            porch_set(sc, t + off, 21)
            k = ease(t / 0.35)
            marco(sc, (-0.6, 0.12, -1.9), MS, -0.35, mood='angry', look=(0.6, 0.1), pose='shrug', cloud_s=1.4 * k, wet=k > 0.8)
            gary(sc, (0.8, 0.12, -1.95), GS, 0.5, mood='smile', look=(-0.5, 0.1), arm=0.1, arm2=0.1, t=t, droop=0.0)
            label(sc, (-0.6, 3.4, -1.9), "you're late.", 0.17, kind='bubble')
            return (sc,) + cam((0.1, 2.1, -7.0), (0.1, 1.85, -1.9), t, dur, 0.18, 0.005, 48)
        if key == (15, 2):                  # Gary holds his new sunflower under the rain: "thanks."
            porch_set(sc, t + off, 21)
            marco(sc, (-0.45, 0.12, -1.9), MS, -0.35, mood='smug', look=(0.6, 0.1), arm=0.1, arm2=0.1, cloud_s=1.7, wet=True)
            gary(sc, (0.6, 0.12, -1.95), GS, 0.45, mood='smile', look=(-0.5, 0.2), arm=0.1, arm2=1.0, hold=0.7, bag=True,
                 flower=False, t=t)
            sunflower(sc, (0.1, 0.9, -2.2), 0.4, 0.0, 0.55, t)
            label(sc, (0.6, 3.2, -1.95), 'thanks.', 0.17, kind='bubble')
            vc.cat(sc, (1.8, 0.12, -2.1), 0.55, -0.4, fur='#555555', t=t)
            return (sc,) + cam((0.1, 2.1, -6.8), (0.1, 1.8, -1.9), t, dur, 0.16, 0.005, 48)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (3, 1): [('HATER', 0.5, 0.17, 0.2, 9, GRY, 150, -0.06)],
    (4, 0): [('#2', 0.78, 0.2, 0.3, 9, BLU, 200, 0.1)],
    (9, 2): [('SPRINKLER', 0.5, 0.17, 0.15, 9, CYA, 120, -0.06)],
    (11, 1): [('L', 0.78, 0.22, 0.25, 9, RED, 260, 0.12)],
    (13, 1): [('1ST PLACE', 0.5, 0.15, 0.35, 9, YEL, 120, -0.05)],
    (14, 1): [('W', 0.8, 0.2, 0.5, 9, GRN, 240, -0.1)],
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
        pay = sum(D[:13])                                       # first place: music swells here
        a = music(total, pay) * 0.9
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
