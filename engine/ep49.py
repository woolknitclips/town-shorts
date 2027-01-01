# STORY SPINE (episode 045, mood: FUNNY) -- category: GOVERNMENT & LAWS (+ animals): cats make the laws
# RULE: in this town, every time a cat knocks something off a table, it becomes illegal. Ripples: a cat swatted a mug
#   at the cafe (gasps); the mayor's cat knocked off his glasses, so glasses are illegal and he reads his speeches off a
#   billboard; a DEPT. OF CAT LAW keeps a BANNED TODAY board (spoons, Tuesday socks...); kitchens post "no cats on table".
# HERO: Otto, 16, the narrator's grandson. WANT: never do anything hard again (and farm aura). FLAW: lazy shortcut guy -
#   he bans whatever is hard instead of doing it, and never thinks about who else a ban hits.
# OTHER SIDE: his little sister Dot, 7, has circled ONE day on her calendar: her birthday party (a Monday).
# STAKES: Dot's party, and her - she stops expecting anything from him.
# THE TURN (6-9): Otto bans Mondays (he hates them) -> her party is cancelled by law. His fix (beg the cat to undo it)
#   backfires: Meatball swats the PLEASE sign, begging is now illegal too. Dot puts the hat away and doesn't even cry.
# THE CHOICE (10): he writes RULES on a card and lets Meatball swat it - giving up every law he won (homework back,
#   bedtime back, all his aura) to un-ban one Monday. Held beat on the swat.
# CHANGE (11-12): homework lands back on the table; Dot gets her party; Otto now does his math AT the table (where he
#   used to ban it) with Meatball loafing beside him, not swatting.
# PLANTS: (1) the mayor's glasses knocked off (1) -> he gets them back, reads his own speeches, knocks them off himself
#   (13, button). (2) the circled calendar day (5) -> Monday ban (7) -> "Monday, back" / the party (11-12).
#   (3) "on the table" (3) -> RULES on the table (10) -> math at the table (12).
# THEME (never said): a shortcut for you is usually a detour for someone you love.
# SETUP/JOKE: 0 S, 1 J, 2 S, 3 J, 4 J (chat), 5 S, 6 J, 7 J (turn), 8 J, 9 J/heart (worse), 10 CHOICE + held beat,
#   11 J, 12 J (callback), 13 J button.
# TRENDS (Jan 2027 search): "aura" (+1000 / -1000 AURA stickers), "locked in", "chat", "W", "king" ("pls king").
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

OUT = 'ep49'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time a cat knocks something off a table, it becomes illegal.',
         "The mayor's cat knocked off his glasses. Now he reads off a billboard.",
         'My grandson Otto found a loophole. His cat, Meatball.',
         'Homework on the table. One swat. Homework, illegal.',
         'Math. Bedtime. Broccoli. Chat, he was locked in.',
         'His sister Dot circled one day. Her birthday. A Monday.',
         'Otto hated Mondays. Swat.',
         'Mondays, illegal. Her party, cancelled by law.',
         "Otto begged Meatball for a week. Now begging's illegal too.",
         "Dot put her party hat away. Didn't cry. Worse.",
         'So Otto wrote one word on a card. Rules. On the table.',
         'Every cat law, gone. Homework, back. Monday, back.',
         'Dot got her party. Otto does math now. At the table.',
         'The mayor got his glasses back. Read his speeches. Knocked them off himself.']
N = len(LINES)
SPLIT = {0: 12, 1: 7, 2: 6, 3: 4, 4: 3, 5: 6, 6: 3, 7: 2, 8: 6, 9: 6, 10: 8, 11: 4, 12: 4, 13: 9}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {10: 0.9}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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






# ---------------------------------------------------------------- cast for this episode
OTTO = dict(skin='#f2c9a8', shirt='#1f8fff', jacket='#1c1c1e', pants='#2a2a30', hat='hair', hair='#3b2414')
DOT = dict(skin='#f2c9a8', shirt='#ff8fd1', pants='#7d3cff', hat='bun', hair='#3b2414')
MAYOR = dict(skin='#e2a873', shirt='#f4f4f2', jacket='#1f2a44', pants='#1f2a44', hat='tophat', hatcol='#1c1c22', hair='#9a9a9a')
CLERK = dict(skin='#6e4429', shirt='#f4f1ea', jacket='#5a3d2b', pants='#3a3a3a', hat='bun', hair='#111111', glasses=True)
GRAMPS = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#7a5232', pants='#5a6f8a', hat='hair', hair='#e9e7e3', glasses=True)
MEAT = dict(fur='#ff9a3c', stripes='#d9722a', belly='#fbeedd')          # Meatball, Otto's cat
MCAT = dict(fur='#8a8a92', stripes='#5f5f68', belly='#e6e6ea')          # the mayor's cat
WCAT = dict(fur='#f4f1ec', stripes=None, belly='#ffffff')
KS = 0.72                          # kid scale
TOP = 0.78                         # table-top height
VS = vc.VOX_SCALE
NIGHT = (0.5, 0.56, 0.9)
EVE = (1.0, 0.82, 0.68)
RED = '#d62828'


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, k):
    return tuple(np.array(a, float) * (1 - k) + np.array(b, float) * k)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def bub(sc, p, text, dy=0.5):
    label(sc, (p[0], p[1] + dy, p[2]), text, 0.2, kind='bubble')


def chair(sc, x, z, yaw=0.0, col='#8a5a33'):
    sc.push((x, 0, z), rotm(yaw, 0, 0), 1.0)
    sc.box((0, 0.45, 0), (0.24, 0.03, 0.24), col, SMOOTH, round_=0.01)
    sc.box((0, 0.85, 0.22), (0.24, 0.38, 0.03), col, SMOOTH, round_=0.01)
    for sx in (-0.2, 0.2):
        for sz in (-0.2, 0.2):
            sc.box((sx, 0.22, sz), (0.025, 0.22, 0.025), col, SMOOTH, round_=0.005)
    sc.pop()


def table(sc, x, z, hw=0.8, hd=0.45, top=TOP, col='#c49a6c', leg='#6b4226'):
    sc.box((x, top - 0.03, z), (hw, 0.03, hd), col, SMOOTH, round_=0.015)
    for sx in (-hw + 0.08, hw - 0.08):
        for sz in (-hd + 0.08, hd - 0.08):
            sc.box((x + sx, (top - 0.06) / 2, z + sz), (0.035, (top - 0.06) / 2, 0.035), leg, SMOOTH, round_=0.008)


def round_table(sc, x, z, r=0.42, top=TOP, col='#f4f1ea'):
    sc.cyl((x, top - 0.025, z), r, 0.025, col, SMOOTH, round_=0.01)
    sc.cyl((x, top / 2, z), 0.04, top / 2, '#2a2a30', SMOOTH, round_=0.01)
    sc.cyl((x, 0.03, z), 0.22, 0.03, '#2a2a30', SMOOTH, round_=0.01)


# ---------------------------------------------------------------- the cat swat + falling things
def paw_k(t, ts, tease=True):
    """paw extension 0..1: a little tap-tap before, a fast swipe at ts, then back."""
    if ts is None:
        return 0.0
    if t < ts - 0.14:
        if tease and ts - 0.9 < t:
            return 0.18 * abs(math.sin((t - ts) * 11))
        return 0.0
    if t < ts:
        return (t - (ts - 0.14)) / 0.14
    return max(0.0, 1.0 - (t - ts) / 0.3)


def kcat(sc, p, s, yaw, t, coat=MEAT, paw=0.0, side=1, look=(0, 0), lid=0.0, **kw):
    """a cat (faces -z at yaw 0) with an optional swiping front paw on side (+1 right of the cat = its left)."""
    rbxcast.cat(sc, p, s, yaw, t=t, look=look, lid=lid, **coat, **kw)
    if paw > 0.02:
        sc.push(p, rotm(yaw, 0, 0), s)
        sh = (side * 0.1, 0.4, -0.22)
        tip = (side * (0.12 + 0.42 * paw), 0.4 - 0.3 * paw, -0.3 - 0.06 * paw)
        sc.cap(sh, tip, 0.06, coat['fur'], 0.055, mat=SMOOTH)
        sc.ell(tip, (0.07, 0.055, 0.075), coat['belly'], SMOOTH)
        sc.pop()


def fall_pos(t, ts, p0, dirx=1.0, edge=0.35, floor=0.04, v=2.4, spin=1.0):
    """where a thing pushed off a table at ts is at time t: slides `edge` to the table's rim, then drops and tumbles.
    returns (pos, roll)."""
    x0, y0, z0 = p0
    if ts is None or t < ts:
        return p0, 0.0
    dt = t - ts
    te = edge / v
    tl = te + math.sqrt(max(0.0, y0 - floor) / 4.9)
    dtx = min(dt, tl + 0.05)
    x = x0 + dirx * v * dtx * (1.0 if dt < te else 0.75)
    if dt < te:
        return (x, y0, z0), 0.0
    d2 = dt - te
    y = max(floor, y0 - 4.9 * d2 * d2)
    roll = -dirx * spin * min(d2 * 9, 1.57)
    return (x, y, z0 - 0.15 * min(d2, 0.3)), roll


def card(sc, p, text, roll=0.0, hw=0.17, hh=0.12, col='#ffffff', tcol=(0.1, 0.1, 0.12), th=None, lean=-0.2, yaw=0.0):
    """an upright card / sheet standing on its bottom edge at p, with a word on it."""
    R = rotm(yaw, lean, roll)
    c = tuple(np.array(p) + R @ np.array([0, hh, 0]))
    sc.box(c, (hw, hh, 0.006), col, SMOOTH, round_=0.004, R=R)
    if text and abs(roll) < 1.0:
        tp = tuple(np.array(c) + R @ np.array([0, 0, -0.02]))
        label(sc, tp, text, th or hh * 0.55, tcol)


def broccoli(sc, p, roll=0.0):
    sc.push(p, rotm(0, 0, roll), 1.0)
    sc.cap((0, 0, 0), (0, 0.14, 0), 0.03, '#7cc25a', mat=SMOOTH)
    for k, (x, y, z) in enumerate(((0, 0.2, 0), (-0.06, 0.17, 0.02), (0.06, 0.17, -0.01), (0.0, 0.16, -0.06), (0.02, 0.24, 0.03))):
        sc.ell((x, y, z), (0.06, 0.05, 0.06), '#2e8b3a' if k % 2 else '#3aa04a', SMOOTH)
    sc.pop()


def clock(sc, p, roll=0.0):
    sc.push(p, rotm(0, 0, roll), 1.0)
    sc.box((0, 0.09, 0), (0.1, 0.08, 0.05), '#e8322b', PLASTIC, round_=0.03)
    sc.box((0, 0.09, -0.052), (0.075, 0.05, 0.003), '#7dff9a', EMIT, round_=0.01)
    for sx in (-0.07, 0.07):
        sc.ell((sx, 0.19, 0), (0.035, 0.025, 0.035), '#d8dde4', PLASTIC)
    sc.pop()
    if abs(roll) < 0.8:
        label(sc, (p[0], p[1] + 0.09, p[2] - 0.06), '9:00', 0.045, (0.1, 0.35, 0.1))


def book(sc, p, text='MATH', col='#2f7fd6', roll=0.0):
    sc.push(p, rotm(0, 0, roll), 1.0)
    sc.box((0, 0.13, 0), (0.1, 0.13, 0.035), col, SMOOTH, round_=0.01)
    sc.box((0.0, 0.13, 0.03), (0.095, 0.125, 0.01), '#f4f1ea', SMOOTH, round_=0.005)
    sc.pop()
    if abs(roll) < 0.8:
        label(sc, (p[0], p[1] + 0.15, p[2] - 0.05), text, 0.05, (1, 1, 1))


def glasses_obj(sc, p, roll=0.0):
    sc.push(p, rotm(0, 0, roll), 1.0)
    for sx in (-0.055, 0.055):
        sc.cyl((sx, 0.04, 0), 0.042, 0.006, '#1c1c22', SMOOTH, round_=0.004, R=rotm(0, math.pi / 2, 0))
        sc.cyl((sx, 0.04, -0.004), 0.033, 0.004, '#cfe8f5', SMOOTH, round_=0.002, R=rotm(0, math.pi / 2, 0))
    sc.box((0, 0.045, 0), (0.02, 0.006, 0.005), '#1c1c22', SMOOTH, round_=0.003)
    for sx in (-0.095, 0.095):
        sc.box((sx, 0.04, 0.06), (0.004, 0.005, 0.06), '#1c1c22', SMOOTH, round_=0.002)
    sc.pop()


def mug(sc, p, roll=0.0, col='#f4f1ea'):
    sc.push(p, rotm(0, 0, roll), 1.0)
    sc.cyl((0, 0.06, 0), 0.05, 0.06, col, PLASTIC, round_=0.01)
    sc.cyl((0, 0.115, 0), 0.042, 0.006, '#6b4226', SMOOTH, round_=0.002)
    sc.box((0.06, 0.06, 0), (0.02, 0.03, 0.008), col, PLASTIC, round_=0.008)
    sc.pop()


def party_hat(sc, head_top, s=1.0, col='#ffd23f', tilt=0.15):
    x, y, z = head_top
    sc.push((x, y - 0.02, z), rotm(0, 0, tilt), s)
    sc.cap((0, 0, 0), (0, 0.34, 0), 0.13, col, 0.01, mat=SMOOTH)
    for k in range(3):
        sc.ell((0, 0.07 + 0.09 * k, -0.11 + 0.03 * k), (0.03, 0.03, 0.01), ['#ff4d6d', '#2f7fd6', '#2ecc71'][k], SMOOTH)
    sc.ell((0, 0.36, 0), (0.05, 0.05, 0.05), '#ff4d6d', SMOOTH)
    sc.pop()


def marker(sc, hand, col='#e8322b'):
    sc.cap((hand[0], hand[1] + 0.02, hand[2] - 0.06), (hand[0] + 0.02, hand[1] + 0.16, hand[2] - 0.1), 0.018, col, mat=SMOOTH)


# ---------------------------------------------------------------- sets
def kitchen(sc, t, night=False):
    room(sc, '#cfe8d8' if not night else '#9fb8c8', '#d9c7a8', w=3.4, d=3.0)
    for k in range(9):                                                           # checker floor strip
        sc.box((-3.0 + 0.75 * k, 0.003, 2.2), (0.37, 0.004, 0.37), '#f4f1ea' if k % 2 else '#e3d4b8', SMOOTH, round_=0.0)
    sc.box((-1.6, 0.5, 2.6), (1.5, 0.5, 0.35), '#f4f1ea', SMOOTH, round_=0.02)                 # counter
    sc.box((-1.6, 1.02, 2.6), (1.55, 0.03, 0.4), '#8a8f98', SMOOTH, round_=0.01)
    for k in range(3):
        sc.box((-2.6 + k * 1.0, 2.7, 2.75), (0.45, 0.35, 0.2), '#e8f0ea', SMOOTH, round_=0.02)   # cabinets
        sc.ell((-2.6 + k * 1.0 + 0.3, 2.55, 2.54), (0.03, 0.03, 0.02), '#8a8f98', SMOOTH)
    sc.box((2.5, 1.05, 2.4), (0.5, 1.05, 0.45), '#f4f4f2', SMOOTH, round_=0.05)                # fridge
    sc.box((2.1, 1.3, 1.94), (0.02, 0.35, 0.02), '#8a8f98', SMOOTH, round_=0.01)
    sc.box((2.5, 1.5, 1.94), (0.2, 0.15, 0.005), '#fff6a8', SMOOTH, round_=0.005)              # note on the fridge
    label(sc, (2.5, 1.55, 1.92), 'HOUSE RULES', 0.05, (0.7, 0.15, 0.15))
    label(sc, (2.5, 1.45, 1.92), 'NO CATS ON TABLE', 0.035, (0.2, 0.2, 0.25))
    sky = '#9fd3f5' if not night else '#1c2a55'
    sc.box((0.7, 2.3, 2.9), (0.6, 0.5, 0.03), '#f4f1ea', SMOOTH, round_=0.02)                  # window
    sc.box((0.7, 2.3, 2.87), (0.52, 0.42, 0.01), sky, SMOOTH if not night else EMIT, round_=0.01)
    if night:
        sc.ell((0.95, 2.5, 2.85), (0.08, 0.08, 0.01), '#fff6c8', EMIT)
        sc.box((0.0, 3.6, 1.0), (0.3, 0.03, 0.3), '#fff1c0', EMIT, round_=0.02)               # lamp over the table
        sc.cap((0.0, 3.6, 1.0), (0.0, 4.4, 1.0), 0.01, '#2a2a30', mat=SMOOTH)
    sc.cyl((-2.6, 2.1, 2.9), 0.22, 0.02, '#ffffff', SMOOTH, round_=0.01, R=rotm(0, math.pi / 2, 0))   # wall clock
    sc.box((-2.6, 2.15, 2.86), (0.01, 0.12, 0.005), '#1c1c22', SMOOTH, round_=0.003)


def ktable(sc, chairs=True):
    table(sc, 0.0, 1.0, 0.95, 0.55, TOP, '#f4f2ec', '#8a5a33')
    if chairs:
        chair(sc, -1.35, 1.0, math.pi / 2, '#c0392b'); chair(sc, 1.35, 1.0, -math.pi / 2, '#c0392b')


def bedroom_dot(sc, t, eve=False):
    room(sc, '#f6c6d8', '#b08a62', w=3.4, d=3.0)
    sc.box((-1.8, 0.3, 1.9), (1.0, 0.3, 0.8), '#f4f1ea', SMOOTH, round_=0.04)                 # bed
    sc.box((-1.8, 0.66, 1.9), (0.95, 0.08, 0.75), '#b06cff', SMOOTH, round_=0.05)
    sc.box((-2.5, 0.8, 2.3), (0.25, 0.1, 0.3), '#ffffff', SMOOTH, round_=0.06)
    sc.box((-1.8, 1.0, 2.75), (1.0, 0.5, 0.06), '#f4f1ea', SMOOTH, round_=0.03)
    sc.box((1.2, 2.0, 2.92), (0.62, 0.55, 0.02), '#ffffff', SMOOTH, round_=0.01)              # calendar
    sc.box((1.2, 2.47, 2.9), (0.62, 0.09, 0.01), RED, SMOOTH, round_=0.005)
    label(sc, (1.2, 2.47, 2.88), 'JANUARY', 0.08, (1, 1, 1))
    for r in range(4):
        for c in range(5):
            x, y = 0.78 + c * 0.21, 2.25 - r * 0.2
            sc.box((x, y, 2.9), (0.085, 0.075, 0.004), '#e8e8ee', SMOOTH, round_=0.004)
    label(sc, (0.78, 2.37, 2.88), 'MON', 0.045, (0.2, 0.2, 0.25))
    for k in range(10):                                                          # the circled day (week 2, Monday)
        a = k / 10 * 2 * math.pi
        sc.box((0.78 + 0.11 * math.cos(a), 2.05 + 0.095 * math.sin(a), 2.885), (0.025, 0.012, 0.003), RED, SMOOTH,
               round_=0.003, R=rotm(0, 0, a + math.pi / 2))
    label(sc, (0.78, 2.05, 2.87), 'BDAY', 0.04, (0.85, 0.1, 0.1))
    sc.box((2.3, 2.4, 2.9), (0.35, 0.45, 0.02), '#ffd23f', SMOOTH, round_=0.02)              # poster
    label(sc, (2.3, 2.45, 2.87), 'DOT', 0.2, (0.85, 0.2, 0.5))
    sc.box((-0.2, 2.3, 2.9), (0.5, 0.45, 0.03), '#f4f1ea', SMOOTH, round_=0.02)              # window
    sc.box((-0.2, 2.3, 2.87), (0.42, 0.37, 0.01), '#ffb27a' if eve else '#9fd3f5', SMOOTH, round_=0.01)
    for k, (x, y) in enumerate(((-3.0, 2.6), (-2.7, 2.9), (-3.1, 3.1))):                     # balloons on the ceiling line
        sc.ell((x, y, 2.6), (0.16, 0.2, 0.16), ['#ff4d6d', '#ffd23f', '#2f7fd6'][k], PLASTIC)


def party_box(sc, p, open_=1.0):
    x, y, z = p
    sc.box((x, 0.18, z), (0.28, 0.18, 0.22), '#ff8fd1', SMOOTH, round_=0.02)
    sc.box((x, 0.18, z - 0.225), (0.05, 0.18, 0.005), '#ffd23f', SMOOTH, round_=0.002)
    sc.box((x - 0.2, 0.38 + 0.1 * open_, z + 0.05), (0.28, 0.02, 0.22), '#ff8fd1', SMOOTH, round_=0.01,
           R=rotm(0, 0.9 * open_, 0))
    label(sc, (x, 0.2, z - 0.24), 'PARTY', 0.07, (1, 1, 1))


def catlaw(sc, t, board=('SPOONS', 'GLASSES', 'TUESDAY SOCKS'), chaos=0.0):
    room(sc, '#e8dcc0', '#8a6a4a', w=3.6, d=3.0)
    signboard(sc, (0.0, 3.5, 2.86), 1.6, 0.3, '#1f3a6b', 'DEPT. OF CAT LAW', (1, 0.92, 0.6), 0.3)
    for k in range(4):                                                           # binder shelves
        sc.box((-2.4, 0.6 + 0.6 * k, 2.75), (0.9, 0.03, 0.22), '#6b4226', SMOOTH, round_=0.01)
        for j in range(8):
            sc.box((-3.1 + 0.2 * j, 0.78 + 0.6 * k, 2.72), (0.07, 0.15, 0.16), ['#2f7fd6', '#e8322b', '#2ecc71', '#ffd23f'][(j + k) % 4],
                   SMOOTH, round_=0.01)
    sc.box((1.9, 2.1, 2.9), (0.95, 0.85, 0.03), '#1f4a2a', SMOOTH, round_=0.02)              # BANNED board
    label(sc, (1.9, 2.75, 2.86), 'BANNED TODAY', 0.13, (1, 0.9, 0.5))
    for k, w in enumerate(board):
        label(sc, (1.9, 2.45 - 0.24 * k, 2.86), w, 0.12, (1, 1, 1) if w != 'MONDAYS' else (1, 0.45, 0.45))
    sc.box((0.0, 0.55, 1.5), (2.2, 0.55, 0.35), '#8a5a33', SMOOTH, round_=0.02)              # counter
    sc.box((0.0, 1.12, 1.5), (2.3, 0.03, 0.42), '#c49a6c', SMOOTH, round_=0.01)
    label(sc, (0.0, 0.7, 1.13), 'LAWS: ALL OF THEM', 0.12, (1, 0.92, 0.6))
    sc.box((-0.9, 1.2, 1.45), (0.35, 0.05, 0.25), '#f4f1ea', SMOOTH, round_=0.02, R=rotm(0, 0, 0.08))    # giant law book
    sc.box((-0.9, 1.19, 1.45), (0.36, 0.04, 0.26), '#7a2a3a', SMOOTH, round_=0.02)
    if chaos > 0:
        rng = np.random.default_rng(4)
        for k in range(26):                                                      # law pages flying everywhere
            x0, z0, ph = rng.uniform(-2.6, 2.6), rng.uniform(0.2, 2.4), rng.uniform(0, 3)
            y = 0.4 + ((t * 1.6 * rng.uniform(0.7, 1.3) + ph) % 3.4)
            sc.box((x0 + 0.2 * math.sin(t * 3 + k), y, z0), (0.1, 0.13, 0.004), '#ffffff', SMOOTH, round_=0.004,
                   R=rotm(t * 3 + k, k, t * 2 + k))


def office(sc, t, chair_x=0.0):
    room(sc, '#dfe6f0', '#6b4226', w=3.4, d=3.0)
    sc.box((0.0, 2.5, 2.9), (0.5, 0.6, 0.04), '#d4af37', SMOOTH, round_=0.02)                 # portrait of himself
    sc.box((0.0, 2.5, 2.86), (0.42, 0.52, 0.01), '#9fc5e8', SMOOTH, round_=0.01)
    sc.ell((0.0, 2.45, 2.84), (0.18, 0.2, 0.01), '#e2a873', SMOOTH)
    sc.box((0.0, 2.72, 2.84), (0.2, 0.1, 0.01), '#1c1c22', SMOOTH, round_=0.01)
    label(sc, (0.0, 1.98, 2.86), 'THE MAYOR', 0.09, (0.3, 0.2, 0.05))
    sc.cap((2.3, 0.0, 2.4), (2.3, 2.6, 2.4), 0.03, '#d4af37', mat=SMOOTH)                   # flag
    sc.box((2.62, 2.25, 2.4), (0.32, 0.22, 0.01), '#2f7fd6', SMOOTH, round_=0.01)
    sc.box((2.62, 2.25, 2.39), (0.32, 0.07, 0.005), '#ffffff', SMOOTH, round_=0.002)
    sc.box((-2.2, 2.3, 2.9), (0.55, 0.55, 0.03), '#f4f1ea', SMOOTH, round_=0.02)              # window
    sc.box((-2.2, 2.3, 2.87), (0.47, 0.47, 0.01), '#9fd3f5', SMOOTH, round_=0.01)
    table(sc, 0.0, 1.35, 1.1, 0.5, TOP, '#7a4a2a', '#5a3420')                                # desk
    sc.box((0.0, 0.42, 0.84), (1.05, 0.36, 0.02), '#6b3e22', SMOOTH, round_=0.01)
    sc.box((0.0, 0.55, 0.81), (0.3, 0.07, 0.005), '#d4af37', SMOOTH, round_=0.005)
    label(sc, (0.0, 0.55, 0.79), 'MAYOR', 0.08, (0.25, 0.15, 0.05))
    chair(sc, chair_x, 2.05, math.pi, '#7a2a3a')
    sc.cyl((0.85, TOP + 0.06, 1.45), 0.06, 0.06, '#2ecc71', SMOOTH, round_=0.01)             # tiny plant
    sc.ell((0.85, TOP + 0.2, 1.45), (0.1, 0.1, 0.1), '#2e8b3a', SMOOTH)


def papers(sc, p, n=3, roll=0.0):
    for k in range(n):
        sc.box((p[0] + 0.02 * k, p[1] + 0.006 + 0.007 * k, p[2] - 0.01 * k), (0.15, 0.004, 0.2), '#ffffff', SMOOTH, round_=0.003,
               R=rotm(0.1 * k, 0, roll))


def billboard(sc, x, z, lines):
    for sx in (-2.2, 2.2):
        sc.box((x + sx, 2.0, z), (0.1, 2.0, 0.1), '#5a5f68', SMOOTH, round_=0.02)
    sc.box((x, 4.4, z), (2.8, 1.3, 0.08), '#ffffff', SMOOTH, round_=0.03)
    sc.box((x, 4.4, z + 0.02), (2.9, 1.4, 0.06), '#1f3a6b', SMOOTH, round_=0.03)
    for k, ln in enumerate(lines):
        label(sc, (x, 5.0 - 0.6 * k, z - 0.1), ln, 0.46, (0.1, 0.12, 0.2))


def podium(sc, x, z):
    sc.box((x, 0.6, z), (0.45, 0.6, 0.3), '#7a4a2a', SMOOTH, round_=0.03)
    sc.box((x, 1.24, z), (0.5, 0.04, 0.35), '#5a3420', SMOOTH, round_=0.02)


def party_set(sc, t, seed, cancelled=False, cake=True, crowd_cheer=True, avoid=None):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=False, kids=True)
    for sx in (-2.0, 2.0):                                                        # banner posts
        sc.box((sx, 1.4, 1.2), (0.05, 1.4, 0.05), '#f4f1ea', SMOOTH, round_=0.02)
    sc.box((0.0, 2.55, 1.2), (2.0, 0.28, 0.03), '#ff8fd1', SMOOTH, round_=0.02)
    label(sc, (0.0, 2.55, 1.15), 'HAPPY BDAY DOT', 0.3, (1, 1, 1))
    for k, x in enumerate((-2.0, -2.2, 2.0, 2.25)):
        balloon(sc, x, 3.2 + 0.2 * (k % 2), 1.15, ['#ff4d6d', '#ffd23f', '#2f7fd6', '#2ecc71'][k], t, k)
    if cancelled:
        sc.box((0.0, 1.95, 1.1), (1.2, 0.2, 0.02), RED, SMOOTH, round_=0.01, R=rotm(0, 0, 0.1))
        label(sc, (0.0, 1.95, 1.05), 'CANCELLED', 0.24, (1, 1, 1))
    table(sc, 0.9, -1.2, 0.75, 0.42, TOP, '#ffffff', '#8a8f98')
    if cake:
        sc.cyl((0.9, TOP + 0.14, -1.2), 0.3, 0.14, '#ffe0ec', SMOOTH, round_=0.04)
        sc.cyl((0.9, TOP + 0.35, -1.2), 0.2, 0.08, '#ff8fd1', SMOOTH, round_=0.03)
        for k in range(7):
            sc.cap((0.9 - 0.15 + 0.05 * k, TOP + 0.43, -1.2), (0.9 - 0.15 + 0.05 * k, TOP + 0.55, -1.2), 0.012, ['#2f7fd6', '#ffd23f'][k % 2], mat=SMOOTH)
            sc.ell((0.9 - 0.15 + 0.05 * k, TOP + 0.59, -1.2), (0.015, 0.03, 0.015), '#ffd23f', EMIT)


def life(sc, t, seed, n=14, near=1.0, look_at=None, cheer=False, mood=None, avoid=None, pets=0.6, cars=True, xr=(-7, 7)):
    street(sc, t, seed, cars=cars)
    crowd(sc, t, seed + 1, n=n, xr=xr, pets=pets, near=near, look_at=look_at, cheer=cheer, mood=mood, avoid=avoid)


TINT = {}
for key in [(10, 0), (10, 1)]:
    TINT[key] = (NIGHT, lambda t, dur: 0.5)
for key in [(9, 0), (9, 1)]:
    TINT[key] = (EVE, lambda t, dur: 0.7)
DIST = {(0, 0): 1.0, (2, 0): 1.0, (0, 1): 1.55, (1, 1): 1.15, (4, 1): 1.35, (7, 1): 1.6, (12, 0): 1.3, (10, 0): 1.15}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F0 = DIST.get((i, part), 1.7)

    def b(t):
        sc, c, g, fov = inner(t)
        c, g = np.array(c, float), np.array(g, float)
        F = F0
        if F > 1.0 and g[2] + (c[2] - g[2]) * F < -8.3 and c[2] < g[2]:
            F = max(1.0, (-8.3 - g[2]) / (c[2] - g[2]))
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        # ---------------- 0: the rule. zoom down onto a cafe table, a cat, a mug. then: swat, gasps
        if i == 0 and part == 0:
            life(sc, t, 0, n=18, near=1.0, avoid=(0.5, 2.4, 0))
            round_table(sc, 0.6, -1.95)
            kcat(sc, (0.42, TOP, -1.95), 0.62, 0.35, t, coat=WCAT, look=(0.6, -0.2), paw=0.18 * abs(math.sin(t * 6)) if t > dur * 0.6 else 0.0)
            mug(sc, (0.82, TOP, -2.0))
            rng = np.random.default_rng(3)
            noob(sc, (-0.9, 0.12, -1.8), 0.92, 0.4, mood='flat', arm=0.1, look=(0.7, -0.2), **rperson(rng))
            noob(sc, (2.0, 0.12, -1.7), 0.92, -0.4, mood='flat', arm=0.1, look=(-0.6, -0.2), **rperson(rng))
            sc.box((-2.0, 0.45, -2.1), (0.3, 0.33, 0.02), '#2a2a30', SMOOTH, round_=0.02, R=rotm(0, -0.2, 0))  # A-frame sign
            label(sc, (-2.0, 0.5, -2.16), 'CAFE', 0.14, (1, 1, 1))
            return (sc,) + zoom_in(t, dur, (0.5, 2.0, -6.6), (0.5, 1.15, -1.9))
        if i == 0 and part == 1:
            life(sc, t, 0, n=14, near=1.0, avoid=(0.5, 2.4, 0), look_at=(0.3, -0.2))
            round_table(sc, 0.6, -1.95)
            ts = 0.2
            kcat(sc, (0.42, TOP, -1.95), 0.62, 0.35, t, coat=WCAT, look=(0.6, -0.2), paw=paw_k(t, ts, False))
            p, r = fall_pos(t, ts, (0.82, TOP, -2.0), 1.0, 0.28)
            mug(sc, p, r)
            rng = np.random.default_rng(3)
            a = noob(sc, (-0.45, 0.12, -1.75), 0.92, 0.4, mood='shock' if t > 0.45 else 'flat', arm=0.1,
                     arm2=2.0 if t > 0.5 else 0.1, look=(0.7, -0.2), **rperson(rng))
            noob(sc, (1.65, 0.12, -1.7), 0.92, -0.4, mood='shock' if t > 0.45 else 'flat', pose='facepalm' if t > 0.6 else None,
                 look=(-0.6, -0.2), **rperson(rng))
            if t > 0.55:
                bub(sc, a['top'], 'not the mug', 0.35)
            return (sc,) + cam((0.6, 1.9, -5.4), (0.6, 1.35, -1.9), t, dur, 0.18, 0.008, 50)
        # ---------------- 1: the mayor's cat knocked off his glasses; he reads off a billboard
        if i == 1 and part == 0:
            office(sc, t)
            ts = 1.05
            a = noob(sc, (0.0, 0.0, 2.05), 0.95, 0.0, sit=True, mood='flat' if t < ts + 0.2 else 'shock',
                     lid=0.0 if t < ts + 0.2 else 0.35, arm=0.35, arm2=0.35, hold=0.6, look=(-0.4, -0.3), **MAYOR)
            papers(sc, (0.15, TOP, 1.25))
            kcat(sc, (0.45, TOP, 1.3), 0.6, -0.3, t, coat=MCAT, look=(0.5, -0.3), paw=paw_k(t, ts))
            p, r = fall_pos(t, ts, (0.85, TOP, 1.2), 1.0, 0.3, v=2.0)
            glasses_obj(sc, p, r)
            return (sc,) + cam((0.35, 2.05, -1.2), (0.3, 1.25, 1.3), t, dur, 0.18, 0.005, 46)
        if i == 1 and part == 1:
            suburb(sc, t, 4, plaza=True); town_life(sc, t, 4, cars=False)
            billboard(sc, 0.0, 6.2, ['MY FELLOW', 'CITIZENS...'])
            rng = np.random.default_rng(5)
            for k, (x, z) in enumerate(((-2.6, 2.0), (-1.2, 2.4), (1.4, 2.2), (2.8, 1.8), (-3.8, 2.8), (3.9, 2.7), (0.2, 3.0))):
                noob(sc, (x, 0.03, z), 0.85, math.pi + 0.15 * (x > 0) - 0.15 * (x < 0), mood='flat', lid=0.3, arm=0.1,
                     look=(0, 0.6), **rperson(rng))
            podium(sc, 0.9, -0.9)
            a = noob(sc, (0.9, 0.03, -0.55), 0.95, math.pi - 0.35, mood='flat', lid=0.55, arm=0.3, arm2=0.3, hold=0.5,
                     talk=speak(t), look=(0.2, 0.8), **MAYOR)
            label(sc, (-1.2, 3.2, 2.4), "he can't see lol", 0.2, kind='bubble')
            return (sc,) + cam((2.6, 2.3, -3.6), (0.3, 3.0, 4.0), t, dur, 0.12, 0.006, 52)
        # ---------------- 2: my grandson Otto found a loophole. his cat, Meatball.
        if i == 2 and part == 0:
            life(sc, t, 7, n=16, near=1.0, avoid=(0.4, 2.2, 0))
            table(sc, 1.0, -1.95, 0.45, 0.3, 0.7, '#f4f4f2', '#8a8f98')
            kcat(sc, (1.0, 0.7, -1.95), 0.6, -0.3, t, look=(-0.4, 0.0), lid=0.4)
            o = noob(sc, (-0.35, 0.12, -1.9), 0.95, 0.35, mood='smug', pose='point' if t > dur * 0.6 else None,
                     look=(0.6, 0.0), **OTTO)
            return (sc,) + zoom_in(t, dur, (0.3, 2.0, -6.3), (0.35, 1.2, -1.9))
        if i == 2 and part == 1:
            kitchen(sc, t); ktable(sc)
            kcat(sc, (0.1, TOP, 0.9), 0.72, 0.0, t, look=(0.0, 0.2), lid=0.45)
            o = noob(sc, (0.35, 0.0, 2.15), 0.95, -0.1, mood='smug', arm=0.1, look=(-0.3, -0.2), **OTTO)
            sparkle(sc, (0.1, TOP + 0.9, 0.85), t, 6, 0.35, 0.9)
            return (sc,) + cam((0.15, 1.5, -1.3), (0.15, 1.25, 1.2), t, dur, 0.2, 0.004, 46)
        # ---------------- 3: homework on the table. one swat. homework, illegal.
        if i == 3 and part == 0:
            kitchen(sc, t); ktable(sc)
            kcat(sc, (-0.25, TOP, 0.95), 0.7, 0.25, t, look=(0.6, -0.2))
            hx = 0.2 + 0.0 * u
            o = noob(sc, (0.55, 0.0, 1.95), 0.95, -0.15, mood='smug', arm=0.1, arm2=1.1, hold=0.5, look=(-0.4, -0.5), **OTTO)
            card(sc, (hx, TOP, 0.8), 'HOMEWORK', 0.0, 0.16, 0.2, '#ffffff', (0.2, 0.25, 0.6), 0.055)
            return (sc,) + cam((0.2, 1.9, -1.9), (0.1, 1.2, 1.2), t, dur, 0.18, 0.005, 48)
        if i == 3 and part == 1:
            kitchen(sc, t); ktable(sc)
            ts = 0.25
            kcat(sc, (-0.25, TOP, 0.95), 0.7, 0.25, t, look=(0.6, -0.2), paw=paw_k(t, ts, False))
            p, r = fall_pos(t, ts, (0.2, TOP, 0.8), 1.0, 0.75, v=2.2)
            card(sc, p, 'HOMEWORK', r, 0.16, 0.2, '#ffffff', (0.2, 0.25, 0.6), 0.055)
            o = noob(sc, (0.55, 0.0, 1.95), 0.95, -0.15, mood='shock' if t < 0.6 else 'smile', pose='cheer' if t > 0.55 else None,
                     arm=0.1, look=(0.2, -0.3), **OTTO)
            return (sc,) + cam((0.3, 1.75, -1.6), (0.15, 1.35, 1.2), t, dur, 0.22, 0.007, 48)
        # ---------------- 4: math. bedtime. broccoli. chat, he was locked in.
        if i == 4 and part == 0:
            kitchen(sc, t); ktable(sc)
            T1, T2, T3 = 0.15, 0.62, 1.1
            side = 1 if (t < 0.4 or t > 0.9) else -1
            ts = T1 if t < 0.4 else (T2 if t < 0.9 else T3)
            kcat(sc, (0.0, TOP, 0.95), 0.7, 0.0, t, look=(0.5 * side, -0.2), paw=paw_k(t, ts, False), side=side)
            p, r = fall_pos(t, T1, (0.45, TOP, 0.85), 1.0, 0.45); book(sc, p, 'MATH', '#2f7fd6', r)
            p, r = fall_pos(t, T2, (-0.45, TOP, 0.85), -1.0, 0.45); clock(sc, p, r)
            p, r = fall_pos(t, T3, (0.42, TOP, 1.12), 1.0, 0.48); broccoli(sc, p, r)
            noob(sc, (-0.5, 0.0, 2.2), 0.95, 0.2, mood='smug', pose='dance', look=(0.4, -0.2), **OTTO)
            return (sc,) + cam((0.05, 1.5, -1.25), (0.0, 1.15, 1.1), t, dur, 0.15, 0.006, 46)
        if i == 4 and part == 1:
            life(sc, t, 11, n=16, near=1.0, cheer=True, look_at=(0.0, 0.2), avoid=(0.0, 2.2, 0))
            o = noob(sc, (0.0, 0.12, -1.9), 0.95, 0.0, mood='smug', pose='cheer', look=(0.0, 0.1), **OTTO)
            top = o['top']
            kcat(sc, (top[0], top[1] - 0.05, top[2] + 0.05), 0.42, 0.0, t, look=(0.2, -0.3), lid=0.5)
            rng = np.random.default_rng(12)
            for k, x in enumerate((-1.45, 1.5)):
                kk = rperson(rng)
                noob(sc, (x, 0.12, -1.75), KS, 0.5 if x < 0 else -0.5, mood='smile', pose='cheer', jump=abs(math.sin(t * 7 + k)) * 0.15,
                     look=(-x * 0.4, 0.3), **kk)
            label(sc, (1.5, 2.2, -1.75), 'W otto', 0.2, kind='bubble')
            return (sc,) + swoop((-1.2, 1.5, -5.6), (0.9, 1.9, -5.2), (0.0, 1.35, -1.9), (0.1, 1.45, -1.9), t, dur, 50)
        # ---------------- 5: his sister Dot circled one day. her birthday. a Monday.
        if i == 5 and part == 0:
            bedroom_dot(sc, t)
            d = noob(sc, (0.55, 0.0, 2.35), KS, math.pi - 0.75, mood='smile', arm=0.1,
                     arm2=2.0 + 0.25 * math.sin(t * 9), look=(-0.5, 0.2), **DOT)
            marker(sc, d['hand1'])
            party_box(sc, (-0.5, 0, 2.2), 0.0)
            return (sc,) + cam((-0.4, 1.9, -0.4), (0.7, 1.55, 2.5), t, dur, 0.18, 0.005, 48)
        if i == 5 and part == 1:
            bedroom_dot(sc, t)
            sparkle(sc, (0.78, 2.05, 2.8), t, 6, 0.2, 0.6)
            return (sc,) + cam((0.85, 2.1, 0.9), (0.9, 2.08, 2.9), t, dur, 0.3, 0.004, 44)
        # ---------------- 6: Otto hated Mondays. swat.
        if i == 6 and part == 0:
            kitchen(sc, t); ktable(sc)
            kcat(sc, (-0.25, TOP, 0.95), 0.7, 0.25, t, look=(0.6, -0.1))
            o = noob(sc, (0.6, 0.0, 1.95), 0.95, -0.2, mood='smug', lid=0.3, arm=0.1, arm2=1.2, hold=0.5, look=(-0.4, -0.4), **OTTO)
            card(sc, (0.2, TOP, 0.8), 'MONDAY', 0.0, 0.15, 0.18, '#ffffff', (0.85, 0.1, 0.1), 0.06)
            return (sc,) + cam((0.3, 1.85, -1.7), (0.15, 1.3, 1.2), t, dur, 0.2, 0.005, 48)
        if i == 6 and part == 1:
            kitchen(sc, t); ktable(sc)
            ts = 0.12
            kcat(sc, (-0.25, TOP, 0.95), 0.7, 0.25, t, look=(0.6, -0.2), paw=paw_k(t, ts, False))
            p, r = fall_pos(t, ts, (0.2, TOP, 0.8), 1.0, 0.75, v=2.2)
            card(sc, p, 'MONDAY', r, 0.15, 0.18, '#ffffff', (0.85, 0.1, 0.1), 0.06)
            return (sc,) + cam((0.05, 1.45, -0.6), (0.0, 1.05, 1.0), t, dur, 0.15, 0.007, 46)
        # ---------------- 7: Mondays, illegal. her party, cancelled by law.
        if i == 7 and part == 0:
            catlaw(sc, t, ('SPOONS', 'HOMEWORK', 'BEDTIME', 'MONDAYS'))
            stamp = ease(abs(math.sin(t * 5))) if t > 0.15 else 0.0
            c = noob(sc, (0.4, 0.0, 2.15), 0.95, 0.0, mood='flat', lid=0.35, arm=0.1, arm2=1.2 - 0.7 * stamp, hold=0.6,
                     look=(-0.3, -0.4), **CLERK)
            h = c['hand1']
            sc.box((h[0], h[1] - 0.05, h[2] - 0.1), (0.07, 0.05, 0.07), RED, SMOOTH, round_=0.01)   # stamp
            kcat(sc, (-0.6, 1.15, 1.45), 0.5, 0.2, t, coat=WCAT, look=(0.3, -0.2), lid=0.3)
            return (sc,) + cam((0.6, 2.0, -1.4), (0.8, 1.9, 2.0), t, dur, 0.15, 0.005, 50)
        if i == 7 and part == 1:
            party_set(sc, t, 14, cancelled=True, cake=False)
            crowd(sc, t, 15, n=10, xr=(-7, 7), near=3.5, mood='flat')
            d = noob(sc, (-0.5, 0.03, -1.6), KS, 0.3, mood='shock', arm=0.1, arm2=0.2, look=(0.5, 0.4), **DOT)
            party_hat(sc, d['top'], KS)
            c = noob(sc, (0.85, 0.03, -1.7), 0.95, -0.35, mood='flat', lid=0.3, arm=0.1, arm2=0.9, hold=0.6, look=(-0.5, -0.2), **CLERK)
            h = c['hand1']
            sc.box((h[0], h[1] + 0.05, h[2] - 0.1), (0.13, 0.17, 0.01), '#c8a46a', SMOOTH, round_=0.01)
            sc.box((h[0], h[1] + 0.05, h[2] - 0.115), (0.1, 0.13, 0.003), '#ffffff', SMOOTH, round_=0.005)
            if t > 0.35:
                bub(sc, c['top'], 'by law.', 0.3)
            return (sc,) + cam((0.2, 1.7, -5.2), (0.2, 1.3, -1.6), t, dur, 0.15, 0.005, 48)
        # ---------------- 8: Otto begged Meatball for a week. now begging's illegal too.
        if i == 8 and part == 0:
            kitchen(sc, t); ktable(sc)
            kcat(sc, (-0.3, TOP, 0.8), 0.7, 0.7, t, look=(0.8, 0.3), lid=0.55)
            o = noob(sc, (0.45, 0.0, 1.85), 0.95, -0.35, mood='sad', pose='hug', look=(-0.4, -0.3), **OTTO)
            label(sc, (0.45, 2.6, 1.85), 'pls king', 0.2, kind='bubble')
            return (sc,) + cam((0.1, 1.7, -1.6), (0.1, 1.3, 1.3), t, dur, 0.18, 0.005, 50)
        if i == 8 and part == 1:
            kitchen(sc, t); ktable(sc)
            ts = 0.3
            kcat(sc, (-0.25, TOP, 0.95), 0.7, 0.25, t, look=(0.6, -0.2), paw=paw_k(t, ts))
            p, r = fall_pos(t, ts, (0.2, TOP, 0.8), 1.0, 0.75, v=2.2)
            card(sc, p, 'PLEASE', r, 0.16, 0.13, '#fff6a8', (0.6, 0.2, 0.2), 0.07)
            noob(sc, (0.6, 0.0, 1.95), 0.95, -0.2, mood='sad' if t < 0.5 else 'shock', pose='facepalm' if t > 0.6 else None, arm=0.1,
                 look=(-0.3, -0.3), **OTTO)
            return (sc,) + cam((0.3, 1.65, -1.4), (0.15, 1.3, 1.2), t, dur, 0.2, 0.006, 48)
        # ---------------- 9: Dot put her party hat away. didn't cry. worse.
        if i == 9 and part == 0:
            bedroom_dot(sc, t, eve=True)
            k = ease(u * 1.3)
            d = noob(sc, (-0.5, 0.0, 1.55), KS, 0.0, mood='sad', arm=0.1, arm2=1.4 - 0.9 * k, hold=0.5, look=(0.0, -0.6), **DOT)
            h = d['hand1']
            party_hat(sc, (h[0], h[1] - 0.05, h[2] - 0.12), KS * 0.9, tilt=0.6)
            party_box(sc, (-0.35, 0, 1.05), 1.0 - 0.6 * k)
            return (sc,) + cam((-0.2, 3.6, -1.6), (-0.4, 0.6, 1.4), t, dur, 0.12, 0.004, 48)
        if i == 9 and part == 1:
            bedroom_dot(sc, t, eve=True)
            d = noob(sc, (0.3, 0.0, 1.6), KS, -0.15, mood='flat', lid=0.35, arm=0.1, look=(0.0, -0.1), **DOT)
            noob(sc, (-1.3, 0.0, 2.5), 0.95, 0.5, mood='sad', arm=0.1, look=(0.8, -0.2), **OTTO)
            if t > 0.2:
                bub(sc, d['top'], "it's fine.", 0.3)
            return (sc,) + cam((-0.1, 1.65, -0.9), (-0.45, 1.35, 1.9), t, dur, 0.2, 0.004, 48)
        # ---------------- 10: so Otto wrote one word on a card. rules. on the table. (held beat: swat)
        if i == 10 and part == 0:
            kitchen(sc, t, night=True); ktable(sc)
            o = noob(sc, (0.0, -0.3, 2.1), 0.95, 0.0, sit=True, mood='flat', lid=0.15, arm=0.1, arm2=0.75 + 0.06 * math.sin(t * 14),
                     hold=0.4, look=(0.0, -0.7), **OTTO)
            chair(sc, 0.0, 2.15, math.pi, '#c0392b')
            marker(sc, o['hand1'], '#1c1c22')
            sc.box((0.05, TOP + 0.004, 0.75), (0.2, 0.004, 0.14), '#ffffff', SMOOTH, round_=0.004)
            label(sc, (0.05, TOP + 0.01, 0.75), 'RULES'[:max(0, min(5, int(u * 7)))], 0.09, (0.1, 0.1, 0.12))
            kcat(sc, (-0.6, TOP, 1.0), 0.6, 0.5, t, look=(0.6, -0.3), lid=0.4)
            return (sc,) + cam((0.3, 2.2, -0.9), (0.0, 1.05, 1.3), t, dur, 0.2, 0.004, 46)
        if i == 10 and part == 1:
            kitchen(sc, t, night=True); ktable(sc)
            ts = dur - 0.75
            noob(sc, (0.55, 0.0, 1.95), 0.95, -0.2, mood='flat' if t < ts + 0.1 else 'shock', lid=0.2 if t < ts else 0.0, arm=0.1,
                 look=(-0.5, -0.4), **OTTO)
            kcat(sc, (-0.25, TOP, 0.95), 0.7, 0.25, t, look=(0.6, -0.2), paw=paw_k(t, ts))
            p, r = fall_pos(t, ts, (0.2, TOP, 0.8), 1.0, 0.75, v=1.6)
            card(sc, p, 'RULES', r, 0.18, 0.13, '#ffffff', (0.1, 0.1, 0.12), 0.09)
            return (sc,) + cam((0.35, 1.5, -1.0), (0.1, 1.1, 1.0), t, dur, 0.3, 0.003, 46)
        # ---------------- 11: every cat law, gone. homework, back. Monday, back.
        if i == 11 and part == 0:
            catlaw(sc, t, (), chaos=1.0)
            noob(sc, (0.4, 0.0, 2.15), 0.95, 0.0, mood='shock', pose='cheer', look=(0.0, 0.4), **CLERK)
            kcat(sc, (-0.6, 1.15, 1.45), 0.5, 0.2, t, coat=WCAT, look=(0.3, 0.3))
            kcat(sc, (1.5, 1.15, 1.4), 0.5, -0.3, t, coat=MCAT, look=(-0.3, 0.3))
            return (sc,) + cam((0.3, 2.1, -1.8), (0.4, 1.9, 2.0), t, dur, 0.15, 0.008, 50)
        if i == 11 and part == 1:
            kitchen(sc, t); ktable(sc)
            drop = ease(t / 0.3)
            for k in range(5):
                sc.box((0.2 + 0.01 * k, TOP + 0.03 + 0.05 * k + 2.5 * (1 - drop), 0.9), (0.2, 0.024, 0.26), '#ffffff' if k % 2 else '#f4f1ea',
                       SMOOTH, round_=0.005, R=rotm(0.06 * k, 0, 0))
            label(sc, (0.2, TOP + 0.35, 0.62), 'HOMEWORK', 0.07, (0.2, 0.25, 0.6))
            noob(sc, (0.5, 0.0, 1.95), 0.95, -0.15, mood='shock' if t < 0.5 else 'smile', pose='shrug', look=(-0.3, -0.3), **OTTO)
            d = noob(sc, (-1.2, 0.0, 2.35), KS, 0.3, mood='smile', pose='cheer', jump=abs(math.sin(t * 7)) * 0.18, look=(0.4, 0.2), **DOT)
            party_hat(sc, d['top'], KS)
            if t > 0.3:
                bub(sc, d['top'], 'MONDAY', 0.45)
            return (sc,) + cam((-0.1, 1.75, -1.5), (-0.15, 1.35, 1.6), t, dur, 0.15, 0.006, 50)
        # ---------------- 12: Dot got her party. Otto does math now. at the table.
        if i == 12 and part == 0:
            party_set(sc, t, 20, cake=True)
            confetti(sc, t, 40, (-2.5, 2.5), (-2.4, 0.8), 4.0)
            flank(sc, t, 21, (-2.6, 2.9, -3.6, 3.8), z=-0.3, laughing=False)
            crowd(sc, t, 22, n=10, xr=(-7, 7), near=3.5, cheer=True)
            d = noob(sc, (-0.6, 0.03, -1.55), KS, 0.25, mood='smile', pose='cheer', jump=abs(math.sin(t * 6)) * 0.2, look=(0.3, 0.3), **DOT)
            party_hat(sc, d['top'], KS)
            o = noob(sc, (1.8, 0.03, -1.3), 0.95, -0.45, mood='smile', arm=0.1, arm2=0.2, look=(-0.6, -0.2), **OTTO)
            kcat(sc, (0.35, TOP, -1.2), 0.5, 0.4, t, look=(0.6, -0.1), paw=0.2 * abs(math.sin(t * 5)), lid=0.2)
            noob(sc, (-1.9, 0.03, -1.0), 0.92, 0.4, mood='smile', pose='wave', look=(0.5, 0.2), **GRAMPS)
            return (sc,) + cam((-0.1, 1.9, -5.9), (0.0, 1.3, -1.3), t, dur, 0.15, 0.007, 50)
        if i == 12 and part == 1:
            kitchen(sc, t); ktable(sc)
            chair(sc, 0.0, 2.15, math.pi, '#c0392b')
            o = noob(sc, (0.0, -0.3, 2.1), 0.95, 0.0, sit=True, mood='flat', lid=0.15, arm=0.1, arm2=0.75 + 0.06 * math.sin(t * 12),
                     hold=0.4, look=(0.0, -0.7), **OTTO)
            marker(sc, o['hand1'], '#ffd23f')
            sc.box((0.05, TOP + 0.004, 0.85), (0.24, 0.004, 0.17), '#ffffff', SMOOTH, round_=0.004)
            book(sc, (-0.45, TOP, 0.95), 'MATH', '#2f7fd6')
            sc.push((0.65, TOP, 0.95), rotm(-0.4, 0, 0), 1.0)                          # Meatball loafing, not swatting
            kcat(sc, (0, 0, 0), 0.6, 0.0, t, look=(-0.4, -0.2), lid=0.6)
            sc.pop()
            return (sc,) + cam((0.45, 1.9, -1.1), (0.25, 1.2, 1.3), t, dur, 0.2, 0.004, 48)
        # ---------------- 13: the mayor got his glasses back. read his speeches. knocked them off himself.
        if i == 13 and part == 0:
            office(sc, t)
            a = noob(sc, (0.0, 0.0, 2.05), 0.95, 0.0, sit=True, mood='flat' if t < 1.0 else 'shock', glasses=True, arm=0.35, arm2=0.35,
                     hold=0.5, look=(0.0, -0.4), **MAYOR)
            h1, h2 = np.array(a['hand1']), np.array(a['hand-1'])
            mp = (h1 + h2) / 2 + np.array([0, -0.05, -0.14])
            sc.box(tuple(mp), (0.2, 0.2, 0.004), '#ffffff', SMOOTH, round_=0.004, R=rotm(0, -0.9, 0))
            label(sc, (mp[0], mp[1] + 0.05, mp[2] - 0.05), 'MY SPEECH', 0.05, (0.2, 0.2, 0.3))
            kcat(sc, (-0.6, TOP, 1.3), 0.6, 0.4, t, coat=MCAT, look=(0.5, 0.2), lid=0.3)
            return (sc,) + cam((0.1, 1.95, -0.8), (0.0, 1.55, 1.8), t, dur, 0.2, 0.004, 46)
        if i == 13 and part == 1:
            office(sc, t, chair_x=-1.0)
            ts = 0.45
            sw = ease((t - ts + 0.15) / 0.2)
            a = noob(sc, (0.3, 0.0, 2.05), 0.95, 0.0, mood='smug' if t > ts + 0.2 else 'flat', glasses=True, arm=0.1,
                     arm2=0.6 + 0.9 * sw, look=(0.3, -0.3), **MAYOR)
            for k in range(3):
                p, r = fall_pos(t, ts + 0.03 * k, (0.35 + 0.05 * k, TOP + 0.01 * k, 1.25 - 0.04 * k), 1.0, 0.75, v=2.4)
                sc.box((p[0], p[1] + 0.006, p[2]), (0.15, 0.004, 0.2), '#ffffff', SMOOTH, round_=0.003, R=rotm(0.2 * k, 0, r + 0.3 * k * (r != 0)))
            kcat(sc, (-0.6, TOP, 1.3), 0.6, 0.4, t, coat=MCAT, look=(0.6, 0.1), lid=0.2 if t < ts + 0.2 else 0.0)
            if t > ts + 0.35:
                bub(sc, (-0.6, TOP + 0.6, 1.3), 'respect.', 0.25)
            return (sc,) + cam((0.25, 1.95, -1.3), (0.15, 1.3, 1.5), t, dur, 0.15, 0.005, 48)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('ILLEGAL', 0.5, 0.14, 0.45, 9, (1.0, 0.3, 0.3), 150, -0.12)],
    (3, 1): [('+1000 AURA', 0.5, 0.2, 0.55, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (4, 1): [('LOCKED IN', 0.5, 0.2, 0.05, 9, (0.3, 0.95, 0.5), 130, 0.05)],
    (7, 0): [('ILLEGAL', 0.5, 0.33, 0.2, 9, (1.0, 0.3, 0.3), 150, 0.1)],
    (8, 1): [('BEGGING: ILLEGAL', 0.5, 0.2, 0.55, 9, (1.0, 0.3, 0.3), 88, -0.06)],
    (11, 1): [('-1000 AURA', 0.5, 0.33, 0.3, 9, (0.6, 0.6, 0.65), 120, 0.06)],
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


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        tf = TINT.get((i, part))
        if tf:
            rgb, fn = tf
            k = fn(t, dur)
            if k > 0:
                ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
                ctx.set_source_rgba(1 - (1 - rgb[0]) * k, 1 - (1 - rgb[1]) * k, 1 - (1 - rgb[2]) * k, 1.0)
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
        a = music(total, sum(D[:11])) * 0.9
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
