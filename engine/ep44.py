# STORY SPINE (episode 040, mood: WARMING) -- category: NATURE / FEELINGS (thoughts grow flowers)
# RULE: in this town, every time someone thinks about you, a flower grows under your feet. Ripples: popular kids wade
#   to school through tulips; the mayor's lawn is gravel (he waters it anyway); a crush is public the second a daisy pops.
# HERO: Lou, the night street sweeper, 4 a.m., 30 years, never seen once ("full NPC"). WANT: finish his last shift with
#   a perfect record - every street spotless by sunrise - and retire as invisibly as he worked.
#   FLAW: he never looks back. He ripped his mirrors off in 1994 ("never look back") and never stops for anybody.
# OTHER SIDE: Ivy, age eight, leaves cocoa on her step every night "FOR THE SWEEPER". She wants to meet him. She is
#   patient, dry and a little smug about it.
# STAKES: Lou retires tomorrow without ever knowing anyone thought about him; Ivy's cocoa goes cold forever.
# THE TURN (7-11): last shift, the hopper jams with petals. Lou climbs out and, for the first time since 1994, looks
#   back: the whole road behind him is blooming. The "litter" in his hopper every night was his own flowers - the
#   town thinks about the sweeper every morning, and he has been sweeping it up for thirty years.
# THE CHOICE (12): two minutes to sunrise, one street left (Ivy's). He cuts the engine and leaves it dirty - his perfect
#   30-year record, gone - sits on her step and drinks the cocoa. Flowers burst up around him (held beat, sunrise).
# CHANGE: (13-15) Ivy: "Took you long enough." First dirty street in thirty years - also a meadow; the town comes out.
#   Last shot: his mirrors are back on; he's late every morning because he keeps looking.
# PLANTS: (1) the ripped-off mirrors / "never look back" (3) -> he looks back (8) -> mirrors back on, "keeps looking" (15).
#   (2) petals in the hopper, "Litter." (4) -> the hopper jams with petals (7) -> his own flowers (10).
#   (3) Ivy's cocoa "for the sweeper", "a different sweeper" (5-6) -> he drinks it on her step (12) -> "took you long enough" (13).
# THEME (never said): you can't see who's thinking of you if you never look back.
# SETUP/JOKE: 0 S hook, 1 J (gravel, waters it), 2 J (NPC, never seen), 3 J (never look back / illegal sticker),
#   4 J (Litter.), 5 S, 6 J (a different sweeper), 7 S stakes+turn, 8 S, 9 reveal, 10 J/punch (his own flowers),
#   11 S, 12 CHOICE + held beat, 13 J (took you long enough), 14 J (also, a meadow), 15 J button (keeps looking).
# TRENDS (Dec 2026 search): "NPC", "chat" asides, "L"/"W" stickers (aura farming / "unc" were used recently).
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

OUT = 'ep44'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ["In this town, every time someone thinks about you, a flower grows under your feet.",
         "The mayor's lawn? Gravel. He waters it.",
         "Lou drives the night sweeper. Never seen once.",
         "He ripped his mirrors off in 1994. Never look back.",
         "Every night, his hopper filled with petals. Litter.",
         "Ivy, age eight, left cocoa out. For the sweeper.",
         "Lou figured she meant a different sweeper.",
         "Last shift. Perfect record. Then the hopper jammed.",
         "For the first time since 1994, Lou looked back.",
         "Chat, the whole road behind him was blooming.",
         "He'd been sweeping up his own flowers.",
         "Two minutes to sunrise. One street left. Ivy's.",
         "Lou cut the engine. Sat on her step. Drank the cocoa.",
         "Ivy came out in pajamas. Took you long enough.",
         "First dirty street in thirty years. Also, a meadow.",
         "Now the mirrors are back. He's late every morning. He keeps looking."]
N = len(LINES)
SPLIT = {0: 9, 1: 4, 2: 5, 3: 7, 4: 7, 5: 6, 7: 4, 8: 6, 11: 4, 12: 4, 13: 5, 14: 6, 15: 5}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {12: 1.0}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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






# ---------------------------------------------------------------- light looks (night system from ep42.py / ep16.py)
class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, headlights)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.38, 0.42, 0.76), 'predawn': (0.56, 0.54, 0.84), 'dawn': (1.0, 0.84, 0.8),
         'old': (1.0, 0.9, 0.72)}
_orig_lin, _orig_sky = bscene._lin, bscene.sky


def _lin2(c):
    v = _orig_lin(c)
    if isinstance(c, Glow):
        return v
    m = TINTS[LIGHT['kind']]
    return [v[0] * m[0], v[1] * m[1], v[2] * m[2]]


_skies = {}
SKY3 = {  # BGR top / middle / bottom
    'predawn': ((70, 34, 22), (120, 70, 90), (150, 120, 200)),
    'dawn': ((140, 90, 70), (170, 150, 235), (150, 205, 255)),
}


def _sky2(w, h, seed=1):
    kind = LIGHT['kind']
    if kind in ('day', 'old'):
        return _orig_sky(w, h, seed)
    key = (w, h, kind)
    if key in _skies:
        return _skies[key]
    y = np.linspace(0, 1, h)[:, None]
    if kind in SKY3:
        top, mid, bot = (np.array(x, float) for x in SKY3[kind])
        img = np.where(y < 0.5, top * (1 - y / 0.5) + mid * (y / 0.5), mid * (1 - (y - 0.5) / 0.5) + bot * ((y - 0.5) / 0.5))
        img = np.ascontiguousarray(img[:, None, :].repeat(w, 1).reshape(h, w, 3))
        if kind == 'predawn':
            rng = np.random.default_rng(7)
            for _ in range(int(w * h / 2600)):
                x, yy = int(rng.uniform(0, w)), int(rng.uniform(0, 0.4) * h)
                b = rng.uniform(80, 170)
                cv2.circle(img, (x, yy), 1, (b, b, b * 0.95), -1)
        _skies[key] = img
        return img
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


def flick(t, k=0):
    return 0.9 + 0.1 * math.sin(t * 23 + k * 2.1)


VS = vc.VOX_SCALE


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def lamp_glows(sc, t, a=0.3):
    for x in (-13.0, -7.8, -2.6, 2.6, 7.8, 13.0):
        glow(sc, (x, 2.8, 3.7), 0.6, (1.0, 0.85, 0.5), a * flick(t, int(x)))
    for x in (-6.5, 6.5):
        glow(sc, (x, 2.8, -2.55), 0.6, (1.0, 0.85, 0.5), a * flick(t, int(x)))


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


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def popk(u):
    """0..1 grow with a little overshoot (flowers popping up)."""
    if u <= 0:
        return 0.0
    u = min(1.0, u)
    return u * (1 + 0.35 * math.sin(math.pi * u))


# ---------------------------------------------------------------- flowers (the rule)
FLOW = ['#ff4d6d', '#ffd23f', '#ffffff', '#b06cff', '#ff8c1a', '#ff8fd1']


def flower(sc, x, z, k=0, g=1.0, h=0.32, y0=0.0):
    if g <= 0.03:
        return
    hh = h * g
    V(sc, (x, y0 + hh / 2, z), (0.035, hh, 0.035), '#3d8a35')
    r = 0.08 * g
    sc.ell((x, y0 + hh, z), (r, r * 0.75, r), FLOW[k % 6], PLASTIC)
    sc.ell((x, y0 + hh + r * 0.5, z - r * 0.35), (r * 0.42, r * 0.42, r * 0.42), '#ffd23f' if k % 6 != 1 else '#ff8c1a', PLASTIC)


def patch(sc, cx, cz, r, n, t=9.0, t0=-9.0, seed=0, y0=0.0, spread=0.6, h=0.32, radial=False):
    """a disc of flowers that pops up from t0 (radial: from the middle outward)."""
    rng = np.random.default_rng(seed)
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi); q = math.sqrt(rng.uniform(0.02, 1))
        d = q * spread if radial else rng.uniform(0, spread)
        g = popk((t - t0 - d) / 0.3)
        flower(sc, cx + r * q * math.cos(a), cz + r * q * math.sin(a) * 0.85, int(rng.integers(6)), g,
               h * rng.uniform(0.8, 1.25), y0)


def meadow(sc, x0, x1, z0, z1, n, seed=0, y0=0.0, h=0.34, t=9.0, t0=-9.0, spread=0.0):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        g = popk((t - t0 - rng.uniform(0, spread)) / 0.3) if spread else 1.0
        flower(sc, x, z, int(rng.integers(6)), g, h * rng.uniform(0.8, 1.3), y0)


def petals_fly(sc, src, t, n=30, sp=(1.0, 3.2, 1.0), seed=2, life=1.2, g=4.0, s=1.0):
    rng = np.random.default_rng(seed)
    for k in range(n):
        ph = rng.uniform(0, life)
        tau = (t + ph) % life
        vx, vy, vz = rng.uniform(-sp[0], sp[0]), rng.uniform(0.6, 1.0) * sp[1], rng.uniform(-sp[2], sp[2])
        p = (src[0] + vx * tau, src[1] + vy * tau - g * tau * tau, src[2] + vz * tau)
        if p[1] < 0.02:
            continue
        sc.ell(p, (0.06 * s, 0.015 * s, 0.045 * s), FLOW[k % 6], PLASTIC, R=rotm(k + t * 5, k * 0.7, t * 3 + k))


def petals_fall(sc, c, t, n=40, w=(3, 2), top=3.2, seed=4, sp=0.7):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x0, z0 = c[0] + rng.uniform(-w[0], w[0]) / 2, c[2] + rng.uniform(-w[1], w[1]) / 2
        y = top - ((t * sp + rng.uniform(0, top)) % top)
        sc.ell((x0 + 0.15 * math.sin(t * 2 + k), y, z0), (0.06, 0.015, 0.045), FLOW[k % 6], PLASTIC,
               R=rotm(k + t * 2, 0.5 * math.sin(t * 3 + k), k))


def petal_pile(sc, x, z, r=0.5, n=24, seed=5, y0=0.0):
    rng = np.random.default_rng(seed)
    for k in range(n):
        a, q = rng.uniform(0, 6.3), r * math.sqrt(rng.uniform(0, 1))
        sc.ell((x + q * math.cos(a), y0 + 0.02 + rng.uniform(0, 0.05), z + q * math.sin(a)), (0.06, 0.015, 0.045),
               FLOW[k % 6], PLASTIC, R=rotm(rng.uniform(0, 6), 0.3, 0))


LEAVES = ['#d9622a', '#e8a33a', '#b5452a', '#c98a3a']


def litter(sc, n, seed=4, xr=(-6, 6), zr=(-4.8, -2.6), y0=0.02):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, z = rng.uniform(*xr), rng.uniform(*zr)
        if k % 5 == 0:
            sc.cyl((x, y0 + 0.05, z), 0.05, 0.07, '#f4f2ec', PLASTIC, R=rotm(rng.uniform(0, 3), math.pi / 2, 0))  # paper cup
        else:
            sc.ell((x, y0, z), (0.09, 0.012, 0.06), LEAVES[k % 4], SMOOTH, R=rotm(rng.uniform(0, 3), 0, 0))


# ---------------------------------------------------------------- cast for episode 040
LOU = dict(skin='#c98a5c', shirt='#8a8f99', jacket='#ff8c1a', pants='#2b3f5c', hat='cap', hatcol='#2b3f5c', hair='#d8d8d8')
LOU94 = dict(LOU, hair='#3b2414')
IVY = dict(skin='#8a5a3a', shirt='#ffd6e0', stripes='#ffffff', pants='#ffd6e0', hat='bun', hair='#1a1410')
IS = 0.66                                   # Ivy's scale (she's eight)
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22', hair='#9a9a9a')
STAR = dict(skin='#f2c9a8', shirt='#ff8fd1', pants='#ffffff', hat='long', hair='#e8c26a')
KID = dict(skin='#a8693f', shirt='#2ecc71', pants='#1f2a44', hat='hair', hair='#111111')
READER = dict(skin='#f5cd8f', shirt='#7d3cff', pants='#5a6f8a', hat='bun', hair='#c94d1a', glasses=True)
PJ_COLS = ['#9fc5e8', '#ffd6e0', '#c8f0c0', '#fff1a8', '#d9c7f0', '#ffcf9f']


def pj(rng):
    c = PJ_COLS[rng.integers(len(PJ_COLS))]
    p = rperson(rng)
    p.update(shirt=c, pants=c, stripes='#ffffff', jacket=None)
    if p['hat'] == 'cap':
        p['hat'] = 'beanie'
    return p


def lou(sc, pos, s=0.95, yaw=0.0, young=False, stache=True, vest=True, **kw):
    kk = dict(LOU94 if young else LOU); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    R = rotm(yaw, 0, 0)
    if stache:
        V(sc, face_off(a['head'], s, yaw, (0, -0.045, -0.3)), (0.2 * s, 0.045 * s, 0.04 * s),
          '#3b2414' if young else '#e4e4e4', R=R)
    if vest and not kw.get('sit'):
        for sx in (-0.2, 0.2):
            V(sc, tuple(np.array(pos) + R @ np.array([sx * s, 1.38 * s, -0.24 * s])), (0.1 * s, 0.9 * s, 0.01), '#f4f4c0', R=R)
    return a


def ivy(sc, pos, s=IS, yaw=0.0, **kw):
    kk = dict(IVY); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    slippers(sc, pos, s, yaw, vc.T)
    return a


def slippers(sc, pos, s, yaw=0.0, t=0.0):
    """pink bunny slippers over a person's shoes."""
    sc.push(pos, rotm(yaw, 0, 0), s)
    for sx in (-0.23, 0.23):
        V(sc, (sx, 0.08, -0.08), (0.5, 0.18, 0.62), '#f6b8c8', 'fur')
        for ex in (-0.09, 0.09):
            V(sc, (sx + ex, 0.3 + 0.02 * math.sin(t * 6 + sx * 9), -0.26), (0.08, 0.26, 0.05), '#f6b8c8', 'fur')
            V(sc, (sx + ex, 0.13, -0.395), (0.05, 0.06, 0.01), '#1d1d22')
    sc.pop()


def thermos(sc, p, s=1.0, note=True, yaw=0.0):
    sc.cyl((p[0], p[1] + 0.17 * s, p[2]), 0.085 * s, 0.17 * s, '#d9342b', PLASTIC, round_=0.02 * s)
    sc.cyl((p[0], p[1] + 0.37 * s, p[2]), 0.075 * s, 0.04 * s, '#f4f2ec', PLASTIC, round_=0.01 * s)
    V(sc, (p[0], p[1] + 0.2 * s, p[2] - 0.087 * s), (0.1 * s, 0.05 * s, 0.01), '#f4f2ec')
    if note:
        nx = p[0] - 0.28 * s
        V(sc, (nx, p[1] + 0.13 * s, p[2] - 0.02), (0.36 * s, 0.24 * s, 0.02), '#fffbe8', R=rotm(yaw, -0.25, 0))
        label(sc, (nx, p[1] + 0.17 * s, p[2] - 0.06), 'FOR THE', 0.055 * s, (0.1, 0.1, 0.25))
        label(sc, (nx, p[1] + 0.1 * s, p[2] - 0.07), 'SWEEPER', 0.065 * s, (0.1, 0.1, 0.25))
        sc.ell((nx + 0.13 * s, p[1] + 0.21 * s, p[2] - 0.05), (0.025 * s, 0.025 * s, 0.01), '#ff4d6d', PLASTIC)


def cup(sc, h, t=0.0, steam=True, s=1.0):
    sc.cyl((h[0], h[1] + 0.06 * s, h[2]), 0.075 * s, 0.07 * s, '#f4f2ec', PLASTIC, round_=0.01)
    sc.cyl((h[0], h[1] + 0.125 * s, h[2]), 0.062 * s, 0.006, '#6b3a1e', PLASTIC, round_=0.0)
    if steam:
        for k in range(3):
            u = (t * 0.6 + k / 3) % 1
            sc.ell((h[0] + 0.04 * math.sin(t * 3 + k * 2), h[1] + 0.2 + 0.45 * u, h[2]), (0.04 * (1 - u * 0.5),) * 3,
                   '#ffffff', SMOOTH)


def watering_can(sc, h, t, pour=1.0):
    V(sc, (h[0] + 0.1, h[1] - 0.12, h[2] - 0.05), (0.34, 0.26, 0.2), '#2e8b57', 'metal')
    sc.cap((h[0] + 0.25, h[1] - 0.15, h[2] - 0.05), (h[0] + 0.55, h[1] - 0.02 - 0.1 * pour, h[2] - 0.05), 0.025, '#2e8b57', mat=SMOOTH)
    for k in range(6):
        u = (t * 2.2 + k / 6) % 1
        sc.ell((h[0] + 0.58 + 0.05 * u, h[1] - 0.1 - 1.4 * u, h[2] - 0.05), (0.025, 0.04, 0.025), '#8fd0ff', SMOOTH)


def sweeper(sc, x, z, t, on=1.0, mirrors=False, night=False, jam=0.0, lou_kw=None, lid=0.0, beacon=1.0, mirror_view=False):
    """the town street sweeper, cab toward +x, open driver window on the -z (camera) side; Lou drives."""
    OR, WH = '#ff8c1a', '#f4f2ec'
    cx0 = 0.95
    sc.push((x, 0, z), None, 1.0)
    for wx in (-1.3, 1.15):
        for sz in (-0.7, 0.7):
            V(sc, (wx, 0.3, sz), (0.6, 0.6, 0.16), '#1c1c1e', 'ribs')
            V(sc, (wx, 0.3, sz * 1.07), (0.22, 0.22, 0.03), '#b0b0b8', 'metal')
    V(sc, (0.0, 0.66, 0), (3.6, 0.3, 1.45), '#3a3a40', 'metal')                          # chassis
    V(sc, (-0.85, 1.5, 0), (1.9, 1.4, 1.6), WH, 'clean')                                   # hopper
    V(sc, (-0.85, 1.05, -0.81), (1.9, 0.14, 0.01), OR)
    V(sc, (-0.85, 2.05, -0.81), (1.9, 0.08, 0.01), OR)
    label(sc, (-0.85, 1.55, -0.83), 'TOWN SWEEPER', 0.17, (0.15, 0.15, 0.18))
    sc.push((-1.8, 2.22, 0), rotm(0, 0, -lid), 1.0)                                       # hopper lid (pops on a jam)
    V(sc, (0.95, 0.0, 0), (1.95, 0.08, 1.65), '#d8d4cc', 'metal')
    sc.pop()
    V(sc, (cx0, 2.3, 0), (1.55, 0.12, 1.55), OR, 'clean')                                 # cab roof
    V(sc, (cx0 - 0.72, 1.55, 0), (0.1, 1.4, 1.55), OR, 'clean')                           # back wall
    V(sc, (cx0, 1.02, -0.74), (1.5, 0.42, 0.08), OR, 'clean')                             # door (lower half)
    V(sc, (cx0, 1.55, 0.74), (1.5, 1.4, 0.08), OR, 'clean')                               # far wall
    V(sc, (cx0 + 0.74, 1.02, 0), (0.08, 0.42, 1.55), OR, 'clean')                          # front (lower)
    for px in (cx0 - 0.72, cx0 + 0.74):
        V(sc, (px, 1.78, -0.74), (0.1, 0.98, 0.1), OR)
    V(sc, (cx0 + 0.74, 1.78, 0.74), (0.1, 0.98, 0.1), OR)
    V(sc, (cx0 - 0.05, 0.8, -0.1), (0.5, 0.1, 0.5), '#2a2a30')                            # seat
    V(sc, (cx0 - 0.4, 1.15, -0.1), (0.1, 0.7, 0.5), '#2a2a30')
    sc.cyl((cx0 + 0.5, 1.3, -0.15), 0.14, 0.02, '#1c1c1e', PLASTIC, round_=0.01, R=rotm(0, 0, 1.1))   # wheel
    for sz in (-0.55, 0.55):                                                               # headlights
        V(sc, (cx0 + 0.79, 0.98, sz), (0.03, 0.16, 0.24), '#fff6c8', glow=True)
    V(sc, (cx0, 2.46, 0), (0.24, 0.2, 0.24), '#ffb02e' if beacon > 0 else '#a86a20', glow=beacon > 0)   # beacon
    if mirrors:
        V(sc, (cx0 + 0.72, 1.95, -0.95), (0.05, 0.05, 0.3), '#3a3a40', 'metal')
        V(sc, (cx0 + 0.76, 1.72, -1.12), (0.07, 0.44, 0.28), '#3a3a40', 'metal')
        V(sc, (cx0 + 0.72, 1.72, -1.12), (0.01, 0.38, 0.22), '#cfe8f5', 'clean')
        if mirror_view:                                                                     # flowers in the mirror
            for k in range(9):
                sc.ell((cx0 + 0.712, 1.58 + 0.04 * (k % 3), -1.2 + 0.075 * (k // 3) + 0.02 * (k % 2)), (0.005, 0.022, 0.022),
                       FLOW[k % 6], PLASTIC)
    else:
        V(sc, (cx0 + 0.74, 1.95, -0.8), (0.06, 0.06, 0.06), '#9a9aa2', 'metal')           # bolt stubs (1994)
        V(sc, (cx0 + 0.74, 1.75, -0.8), (0.06, 0.06, 0.06), '#9a9aa2', 'metal')
    for sz in (-0.72, 0.72):                                                               # gutter brooms
        sc.cyl((cx0 + 0.75, 0.09, sz), 0.3, 0.04, '#e8b13a', PLASTIC, round_=0.02)
        for k in range(6):
            a = k / 6 * math.pi + t * 9 * on
            V(sc, (cx0 + 0.75, 0.14, sz), (0.6, 0.03, 0.05), '#b5822a', R=rotm(a, 0, 0))
    sc.pop()
    wx_ = x + cx0
    if beacon > 0:
        glow(sc, (wx_, 2.5, z - 0.05), 0.5 if night else 0.3, (1.0, 0.65, 0.2), (0.45 if night else 0.2) * (0.6 + 0.4 * abs(math.sin(t * 6))) * beacon)
    if night:
        for sz in (-0.55, 0.55):
            glow(sc, (x + cx0 + 0.85, 0.98, z + sz), 0.45, (1.0, 0.95, 0.75), 0.35)
    if jam > 0:
        petals_fly(sc, (x - 0.85, 2.3, z), t, int(45 * jam), sp=(1.2, 3.6, 0.9), seed=3)
    a = None
    if lou_kw is not None:
        kw = dict(yaw=-math.pi / 2 + 0.3, mood='flat', look=(0.3, 0.0), arm=0.1, arm2=0.1, hold=0.0)
        kw.update(lou_kw)
        yaw = kw.pop('yaw')
        a = lou(sc, (x + cx0 - 0.05, 0.85 - 0.69 * 0.68, z - 0.12), 0.68, yaw, sit=True, **kw)
    return a


def gravel(sc, cx, cz, w, d, seed=1):
    V(sc, (cx, 0.04, cz), (w, 0.04, d), '#a8a39a', 'tiles')
    rng = np.random.default_rng(seed)
    for k in range(40):
        sc.ell((cx + rng.uniform(-w, w) / 2, 0.07, cz + rng.uniform(-d, d) / 2), (0.05, 0.025, 0.04),
               ['#8a857c', '#c2bdb2', '#6f6b64'][k % 3], SMOOTH)


def town_hall(sc, t, seed=5, cars=True):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=cars, kids=False, benches=False)
    V(sc, (0, 1.9, 5.2), (8.0, 3.8, 0.6), '#efe6d2', 'plank')
    V(sc, (0, 4.0, 5.0), (8.6, 0.4, 1.0), '#c9b89a', 'clean')
    for x in (-3.2, -1.6, 1.6, 3.2):
        V(sc, (x, 1.9, 4.75), (0.36, 3.6, 0.36), '#f8f4ea', 'clean')
    V(sc, (0, 1.3, 4.86), (1.4, 2.4, 0.08), '#6b4426', 'plank')
    signboard(sc, (0, 3.45, 4.66), 1.6, 0.26, '#2f4a6a', 'TOWN HALL', (1, 0.95, 0.8), 0.3)
    for k in range(6):
        sc.box((-3.5 + 1.4 * k, 3.1 + 0.15 * (k % 2), 4.5), (0.35, 0.22, 0.01), ['#e8322b', '#ffffff', '#2f7fd6'][k % 3],
               SMOOTH, round_=0.0, R=rotm(0, 0, 0.1 * math.sin(t * 2 + k)))


def depot(sc, t):
    island(sc, '#2f7a2a')
    V(sc, (0, 0.01, 0.5), (24, 0.02, 9), '#4e515a', 'clean')
    for x in np.arange(-10, 10, 2.2):
        V(sc, (x, 0.025, -2.4), (0.12, 0.01, 1.2), '#f4d23a', 'clean')
    V(sc, (0, 1.9, 3.4), (16, 3.8, 0.3), '#b5653e', 'tiles')
    signboard(sc, (0.6, 3.1, 3.22), 1.6, 0.3, '#2f4a6a', 'TOWN DEPOT', (1, 0.95, 0.8), 0.32)
    V(sc, (-4.8, 1.4, 3.22), (2.6, 2.8, 0.06), '#6a6a72', 'ribs')                         # roll-up door
    V(sc, (-3.0, 0.6, 0.5), (1.4, 1.2, 1.6), '#2f7a4a', 'ribs')                           # dumpster
    V(sc, (-3.0, 1.22, 0.5), (1.5, 0.06, 1.65), '#25603a', 'metal')
    label(sc, (-3.0, 0.75, -0.32), 'COMPOST', 0.16, (1, 1, 1))
    for x in (-6.5, 3.5):
        street_lamp(sc, x, -1.6)
        glow(sc, (x, 2.8, -1.6), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, int(x)))
    V(sc, (-1.8, 2.4, 3.22), (0.7, 0.5, 0.04), '#f4f2ec')
    V(sc, (-1.8, 2.4, 3.2), (0.6, 0.4, 0.02), '#ffd77a', glow=True)
    for k, x in enumerate((-9, 8.5)):
        vtree(sc, x, 2.0, 1.3, k)


def ivy_home(sc, t, night=False, porch_lit=1.0, thermos_on=True, door=0.0, leaves=0, seed=0, fence=True):
    """Ivy's house: mint siding, porch with two steps, a lawn and the street in front (road at z -3.7)."""
    island(sc, '#2f7a2a')
    V(sc, (0, 0.01, -3.7), (40, 0.02, 2.6), '#4e515a', 'clean')
    for x in np.arange(-18, 18, 2.4):
        V(sc, (x, 0.025, -3.7), (1.0, 0.01, 0.12), '#f4f1ea', 'clean')
    V(sc, (0, 0.06, -1.8), (40, 0.12, 1.0), '#cdc7bc', 'clean')
    V(sc, (0, 0.02, 0.6), (1.1, 0.04, 3.8), '#d8d0c0', 'tiles')
    wall = '#bfe8cf'
    for x0, x1, y0, y1 in [(-5, -0.8, 0.4, 4.2), (0.8, 5, 0.4, 4.2), (-0.8, 0.8, 3.15, 4.2)]:
        V(sc, ((x0 + x1) / 2, (y0 + y1) / 2, 4.8), (x1 - x0, y1 - y0, 0.14), wall, 'plank')
    V(sc, (0, 1.8, 4.86), (1.6, 2.8, 0.06), '#3a2a2a')                                     # dark doorway
    sc.push((-0.8, 0, 4.72), rotm(-1.4 * door, 0, 0), 1.0)                                 # door (hinged left)
    V(sc, (0.8, 1.8, 0), (1.6, 2.8, 0.1), '#ff6f91', 'plank')
    V(sc, (1.35, 1.75, -0.07), (0.08, 0.08, 0.05), '#f4c430', 'metal')
    sc.pop()
    V(sc, (0, 0.2, 3.9), (4.2, 0.4, 1.8), '#d8d2c6', 'plank')                             # porch (front edge z=3.0)
    V(sc, (0, 0.27 / 2, 2.85), (1.8, 0.27, 0.3), '#cfc8bb', 'clean')                       # steps
    V(sc, (0, 0.14 / 2, 2.55), (1.8, 0.14, 0.3), '#cfc8bb', 'clean')
    V(sc, (0, 4.3, 4.3), (10.6, 0.16, 1.8), '#5a4a7a', 'tiles')
    for sx in (-1.9, 1.9):
        V(sc, (sx, 2.35, 3.1), (0.14, 3.9, 0.14), '#f4f2ec')
    for wx in (-3.0, 3.0):
        V(sc, (wx, 2.1, 4.72), (1.3, 1.1, 0.04), '#f4f2ec')
        V(sc, (wx, 2.1, 4.70), (1.1, 0.9, 0.02), '#ffd77a' if night else '#cfe8ff', glow=night)
        V(sc, (wx, 2.1, 4.68), (0.05, 0.9, 0.01), '#f4f2ec')
        if night:
            glow(sc, (wx, 2.1, 4.6), 0.5, (1.0, 0.8, 0.45), 0.14)
    if night and porch_lit > 0:
        V(sc, (1.15, 2.9, 4.68), (0.16, 0.22, 0.12), '#fff1c0', glow=True)
        glow(sc, (1.15, 2.9, 4.55), 0.7, (1.0, 0.85, 0.5), 0.3 * porch_lit * flick(t, 1))
    if thermos_on:
        thermos(sc, (0.55, 0.27, 2.86), 1.0)
    if fence:
        for sx in (-1, 1):
            for k in range(9):
                V(sc, (sx * (1.1 + 0.42 * k), 0.38, -1.15), (0.12, 0.76, 0.06), '#f4f2ec')
            V(sc, (sx * (1.1 + 0.42 * 4), 0.55, -1.13), (3.6, 0.08, 0.04), '#f4f2ec')
    V(sc, (3.4, 0.55, 3.5), (0.9, 1.1, 0.9), '#2f6a2e', 'fur')                              # bushes by the porch
    V(sc, (-3.4, 0.55, 3.5), (0.9, 1.1, 0.9), '#2f6a2e', 'fur')
    if leaves:
        litter(sc, leaves, seed + 4)
    mailbox(sc, -2.6, -1.45)
    label(sc, (-2.6, 0.92, -1.67), 'NO. 9', 0.09, (1, 1, 1))
    street_lamp(sc, 4.9, -1.6)
    if night:
        glow(sc, (4.9, 2.8, -1.6), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, 4))
    for k, x in enumerate((-10.5, 10.5)):
        vhouse(sc, x, 5.4, k + 2 + seed)
    for k, (x, z) in enumerate(((-6.4, 6.8), (6.6, 7.2), (-7.6, 2.0), (7.8, 1.6), (-5.6, 3.4), (5.8, 3.8))):
        vtree(sc, x, z, 1.4, k)
    if not night:
        for k in range(2):
            bird(sc, -3 + 6 * ((t * 0.12 + k * 0.5) % 1), 4.6 + 0.3 * k, 2.0, t, k)


def night_street(sc, t, seed, lights=1.0):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=False, kids=False, benches=True, sky=False)
    house_lights(sc, seed, lights)
    lamp_glows(sc, t)


def neighbors(sc, t, seed, spots, moods=None, look=(0.0, 0.0), pajamas=True, mugs=True, y=0.12):
    rng = np.random.default_rng(seed)
    for k, (x, z, yaw) in enumerate(spots):
        p = pj(rng) if pajamas else rperson(rng)
        m = (moods or ['shock', 'smile', 'smile'])[k % len(moods or [0, 0, 0])]
        a = noob(sc, (x, y, z), 0.82, yaw, mood=m, look=look, arm=0.1, arm2=1.3 if mugs else 0.1,
                 hold=0.6 if mugs else 0.0, talk=0.0, **p)
        if mugs:
            h = a['hand1']
            cup(sc, (h[0], h[1] - 0.02, h[2] - 0.05), t + k, steam=False, s=0.8)
        if k % 3 == 1:
            vc.dog(sc, (x + 0.6, y + abs(math.sin(t * 6 + k)) * 0.1, z - 0.25), 0.5, yaw,
                   fur=['#c98a4b', '#f2f2f2', '#3b2a20'][k % 3], t=t * 2)


# ---------------------------------------------------------------- shot plan
KIND, DIST = {}, {}
for _k in [(2, 0), (2, 1), (3, 1), (4, 0), (4, 1), (5, 0), (5, 1), (6, 0), (7, 0)]:
    KIND[_k] = 'night'
for _k in [(7, 1), (8, 0), (8, 1), (9, 0), (10, 0), (11, 0), (11, 1), (12, 0)]:
    KIND[_k] = 'predawn'
for _k in [(12, 1), (13, 0), (13, 1)]:
    KIND[_k] = 'dawn'
KIND[(3, 0)] = 'old'
DIST.update({(0, 1): 1.9, (1, 0): 1.6, (1, 1): 2.2, (2, 1): 2.0, (3, 0): 1.5, (3, 1): 1.8, (4, 0): 1.3, (4, 1): 1.8,
             (5, 0): 1.3, (5, 1): 1.6, (6, 0): 1.8, (7, 0): 2.0, (7, 1): 1.2, (8, 0): 1.6, (8, 1): 1.6, (10, 0): 1.7,
             (11, 0): 2.0, (12, 0): 1.3, (12, 1): 1.5, (13, 0): 1.6, (13, 1): 2.1, (15, 0): 1.3})
LOU_X = 0.0                 # sweeper position on the street shots (lane LANES[0])
LZ = LANES[0]


def wst(i, w, off):
    """start time of word w of line i, local to the shot."""
    return WT[i][w][1] - off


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
        sc = Scene(); sc.labels = []; sc.glows = []; u = t / max(dur, 0.1)
        # ---------------- 0-1: the rule and the town
        if i == 0 and part == 0:            # island -> street: a popular girl wading through her own flower carpet
            street(sc, t, 0); crowd(sc, t, 1, n=22, xr=(-8, 8), pets=0.7, far=6, avoid=(0.3, 2.4, 0))
            sx = -0.5 + 0.5 * u
            noob(sc, (sx, 0.12, -1.9), 0.95, -0.35, walk=t * 6, swing=0.5, mood='smug', look=(0.2, 0.2), arm=0.1, arm2=0.1, **STAR)
            V(sc, face_off((sx, 2.05, -1.9), 0.95, -0.35, (0, 0.05, -0.31)), (0.5, 0.1, 0.03), '#1c1c22', 'metal', R=rotm(-0.35, 0, 0))
            patch(sc, sx, -1.9, 1.05, 46, seed=1, y0=0.12)
            meadow(sc, -9, sx - 0.6, -2.25, -1.55, 40, seed=2, y0=0.12)              # her trail
            for k, (fx, fz) in enumerate(((-3.6, 4.25), (2.8, 4.25), (5.2, 4.25), (-6.0, 4.25))):
                patch(sc, fx, fz, 0.35, 5 + 3 * k, seed=10 + k, y0=0.12)
            return (sc,) + zoom_in(t, dur, (0.5, 2.1, -6.6), (0.1, 1.4, -1.9))
        if i == 0 and part == 1:            # a boy thinks about the girl with the book: one daisy pops under her
            street(sc, t, 2, cars=False); crowd(sc, t, 3, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            tp = 0.35
            k = ease((t - tp - 0.25) / 0.3)
            noob(sc, (-0.95, 0.12, -1.9), 0.9, 0.7, mood='smile' if t < tp + 0.4 else 'shock', look=(0.7, 0.1), lid=0.2 * (t < tp + 0.4),
                 arm=0.1, arm2=0.1, **KID)
            a = noob(sc, (0.9, 0.12, -1.9), 0.9, -0.35 if t < tp + 0.5 else -0.1, mood='flat' if t < tp + 0.3 else ('shock' if t < tp + 0.9 else 'smile'),
                     look=(0.0, -0.6) if t < tp + 0.9 else (-0.7, 0.1), arm=0.1, arm2=1.2, hold=0.7, **READER)
            h = a['hand1']
            V(sc, (h[0], h[1] + 0.08, h[2] - 0.12), (0.34, 0.26, 0.06), '#2f7fd6', R=rotm(-0.35, 0.6, 0))   # book
            flower(sc, 0.9, -2.22, 2, popk((t - tp) / 0.3), 0.5, 0.12)
            if t > tp:
                sparkle(sc, (0.9, 0.75, -2.25), t, 6, 0.25, 0.7)
            return (sc,) + cam((0.0, 1.85, -5.0), (0.0, 1.25, -1.9), t, dur, 0.15, 0.006, 48)
        if i == 1 and part == 0:            # town hall: everybody in flowers, the mayor on gravel
            town_hall(sc, t, 5)
            gravel(sc, 1.6, 2.4, 3.0, 2.0)
            noob(sc, (1.6, 0.08, 2.4), 0.95, -0.2, mood='smug', look=(-0.2, 0.2), pose='wave', **MAYOR)
            rng = np.random.default_rng(6)
            for k, (x, z) in enumerate(((-1.4, 1.8), (-2.9, 1.4), (-1.9, 3.2))):
                noob(sc, (x, 0.05, z), 0.85, 0.4, mood='smile', talk=0.4 * tk(t, k, 7) if k == 0 else 0.0, look=(0.6, 0), arm=0.1, **rperson(rng))
                patch(sc, x, z, 0.55, 16, seed=20 + k, y0=0.05)
            vc.dog(sc, (-0.4, 0.05, 1.2), 0.55, 0.5, fur='#d9b27c', t=t)
            patch(sc, -0.4, 1.2, 0.4, 10, seed=31, y0=0.05)
            return (sc,) + cam((-0.2, 2.5, -3.4), (0.0, 1.4, 2.2), t, dur, 0.15, 0.006, 50)
        if i == 1 and part == 1:            # the mayor waters his gravel
            town_hall(sc, t, 5, cars=False)
            gravel(sc, 1.6, 2.4, 3.0, 2.0)
            a = noob(sc, (1.6, 0.08, 2.4), 0.95, 0.5, mood='flat', look=(0.4, -0.5), arm=0.1, arm2=1.1, hold=0.5, **MAYOR)
            watering_can(sc, a['hand1'], t)
            return (sc,) + cam((0.5, 2.2, -0.1), (1.5, 1.5, 2.4), t, dur, 0.2, 0.005, 48)
        # ---------------- 2-6: Lou, the night sweeper; Ivy's cocoa
        if i == 2 and part == 0:            # night island -> the sweeper rolling down an empty street
            night_street(sc, t, 3)
            x = -2.4 + 2.2 * u
            sweeper(sc, x, LZ, t, night=True, lou_kw=dict())
            meadow(sc, x - 12, x - 1.8, -1.2, 0.5, 0) if False else None
            return (sc,) + zoom_in(t, dur, (-0.6, 2.6, -6.8), (0.1, 1.4, -0.3))
        if i == 2 and part == 1:            # in the cab: Lou, full NPC
            night_street(sc, t, 4)
            sweeper(sc, LOU_X, LZ, t, night=True, lou_kw=dict(mood='flat', look=(0.5, 0.0)))
            return (sc,) + cam((2.2, 1.9, -3.0), (1.1, 1.65, -0.5), t, dur, 0.18, 0.005, 46)
        if i == 3 and part == 0:            # 1994: Lou rips the mirror off. Never look back.
            street(sc, t, 5, cars=False, kids=False)
            sweeper(sc, 0.3, LZ, 0.0, on=0.0, beacon=0.0)
            yank = ease(t / 0.35)
            a = lou(sc, (1.0, 0.02, -1.7), 0.95, -0.7, young=True, mood='smug', look=(0.3, 0.2), arm=0.1, arm2=1.6 + 0.8 * yank, hold=0.2)
            h = a['hand1']
            V(sc, (h[0], h[1] + 0.2, h[2] - 0.05), (0.07, 0.44, 0.28), '#3a3a40', 'metal', R=rotm(0.3, 0, 0.4))
            V(sc, (h[0] - 0.04, h[1] + 0.2, h[2] - 0.05), (0.01, 0.38, 0.22), '#cfe8f5', 'clean', R=rotm(0.3, 0, 0.4))
            if t < 0.5:
                sparkle(sc, (h[0], h[1] + 0.2, h[2]), t, 5, 0.3, 0.7)
            return (sc,) + cam((0.2, 2.0, -4.9), (1.0, 1.55, -1.3), t, dur, 0.15, 0.006, 50)
        if i == 3 and part == 1:            # night: eyes forward, bolt stubs where the mirrors were
            night_street(sc, t, 6)
            sweeper(sc, LOU_X, LZ, t, night=True, lou_kw=dict(mood='smug', look=(0.9, 0.1), yaw=-math.pi / 2 + 0.3))
            label(sc, (LOU_X + 1.3, 2.75, LZ - 0.6), 'never look back.', 0.17, kind='bubble')
            return (sc,) + cam((3.4, 2.1, -3.0), (1.3, 1.7, -0.6), t, dur, 0.15, 0.005, 46)
        if i == 4 and part == 0:            # the depot: the hopper empties a river of petals into the compost
            depot(sc, t)
            sweeper(sc, 0.2, 0.5, t, on=0.0, night=True, lid=0.5)
            for k in range(36):
                q = ((t * 0.9 + k / 36) % 1)
                p = (-1.6 - 1.3 * q, 2.3 + 0.5 * q - 1.6 * q * q, 0.5 + 0.5 * math.sin(k * 2.3))
                sc.ell(p, (0.06, 0.015, 0.045), FLOW[k % 6], PLASTIC, R=rotm(k + t * 4, k, t * 3))
            petal_pile(sc, -3.0, 0.5, 0.6, 26, y0=1.22)
            lou(sc, (-1.1, 0.02, -1.0), 0.95, 0.8, mood='flat', look=(-0.4, 0.4), arm=0.1, arm2=0.1)
            return (sc,) + cam((0.3, 2.3, -5.4), (-1.6, 1.4, 0.0), t, dur, 0.15, 0.005, 48)
        if i == 4 and part == 1:            # "Litter."
            depot(sc, t)
            sweeper(sc, 0.2, 0.5, t, on=0.0, night=True, lid=0.5)
            a = lou(sc, (-1.1, 0.02, -1.0), 0.95, 0.2, mood='angry', look=(0.3, 0.2), lid=0.35, arm=0.1, arm2=1.5, hold=0.6)
            h = a['hand1']
            sc.ell((h[0], h[1] + 0.12, h[2] - 0.1), (0.08, 0.02, 0.06), '#ff4d6d', PLASTIC, R=rotm(0.3, 1.2, 0))
            label(sc, (-0.4, 3.0, -1.0), 'kids these days.', 0.17, kind='bubble')
            return (sc,) + cam((-0.5, 2.1, -3.6), (-1.0, 1.85, -1.0), t, dur, 0.2, 0.004, 46)
        if i == 5 and part == 0:            # Ivy leaves cocoa on her step, every night
            ivy_home(sc, t, night=True, thermos_on=t > 1.0)
            place = t < 1.0
            ivy(sc, (0.55, 0.27 if place else 0.4, 2.95 if place else 3.45), IS, 0.0, mood='smile', look=(0.2, -0.3 if place else 0.1),
                arm=0.1, arm2=0.9 if place else 0.1, hold=0.9 if place else 0.0, pose=None if place else 'wave')
            if place:
                thermos(sc, (0.72, 0.62, 2.62), 0.8, note=False)
            vc.cat(sc, (-1.2, 0.4, 3.6), 0.6, 0.5, fur='#555555', t=t)
            return (sc,) + cam((0.4, 1.9, -1.3), (0.4, 1.0, 3.0), t, dur, 0.2, 0.004, 46)
        if i == 5 and part == 1:            # close: the thermos and the note, a sweeper beacon sweeping past
            ivy_home(sc, t, night=True)
            glow(sc, (0.55 + 2.0 - 4.0 * u, 0.8, 2.6), 0.9, (1.0, 0.6, 0.2), 0.35 * abs(math.sin(t * 6)))
            return (sc,) + cam((0.25, 0.95, 1.3), (0.4, 0.4, 2.85), t, dur, 0.2, 0.003, 44)
        if i == 6:                          # Lou drives past it. A different sweeper.
            night_street(sc, t, 7)
            sh = t > 0.8
            sweeper(sc, LOU_X, LZ, t, night=True,
                    lou_kw=dict(mood='flat', look=(-0.2, -0.3) if not sh else (0.6, 0.1), pose='shrug' if sh else None,
                                talk=0.0, yaw=-math.pi / 2 + (0.8 if not sh else 0.35)))
            thermos(sc, (LOU_X + 1.4, 0.12, -1.75), 1.0, note=False)
            if sh:
                label(sc, (LOU_X + 1.4, 2.8, LZ - 0.5), 'not me.', 0.17, kind='bubble')
            return (sc,) + cam((2.6, 1.9, -3.4), (1.2, 1.4, -0.9), t, dur, 0.15, 0.005, 48)
        # ---------------- 7-11: last shift, the jam, he looks back
        if i == 7 and part == 0:            # last shift. perfect record.
            night_street(sc, t, 8, lights=0.6)
            sweeper(sc, LOU_X, LZ, t, night=True, lou_kw=dict(mood='smile', look=(0.6, 0.1), lid=0.15))
            signboard(sc, (LOU_X + 0.95, 1.05, LZ - 0.8), 0.34, 0.1, '#f4f2ec', 'LAST SHIFT', (0.8, 0.1, 0.1), 0.09)
            return (sc,) + cam((2.0, 2.1, -2.9), (1.25, 1.75, -0.5), t, dur, 0.2, 0.004, 46)
        if i == 7 and part == 1:            # the hopper jams: petals everywhere
            suburb(sc, t, 9); town_life(sc, t, 9, cars=False, kids=False, benches=True, sky=False)
            jam = ease(t / 0.3)
            sweeper(sc, LOU_X, LZ, t, on=1 - jam, night=True, jam=jam, lid=0.9 * jam,
                    lou_kw=dict(mood='shock', look=(0.2, 0.4), lid=0.0))
            petal_pile(sc, LOU_X - 1.0, LZ - 1.0, 0.8, 30)
            return (sc,) + cam((-1.6, 2.5, -6.2), (0.1, 1.6, -0.3), t, dur, 0.15, 0.01, 50)
        if i == 8 and part == 0:            # Lou climbs out into the petal rain
            suburb(sc, t, 9); town_life(sc, t, 9, cars=False, kids=False, benches=True, sky=False)
            sweeper(sc, LOU_X, LZ, t, on=0.0, night=True, jam=0.5, lid=0.9)
            petals_fall(sc, (LOU_X + 1.0, 0, -1.4), t, 30, (3, 1.6), 3.2)
            petal_pile(sc, LOU_X - 1.0, LZ - 1.0, 0.8, 30)
            lou(sc, (LOU_X + 1.1, 0.02, -1.45), 0.95, 0.1, mood='shock', look=(0.0, 0.7), arm=0.5, arm2=0.5)
            return (sc,) + cam((1.5, 1.9, -4.7), (1.1, 1.5, -1.3), t, dur, 0.15, 0.005, 48)
        if i == 8 and part == 1:            # ...and for the first time since 1994, he turns around
            suburb(sc, t, 9); town_life(sc, t, 9, cars=False, kids=False, benches=True, sky=False)
            sweeper(sc, LOU_X, LZ, t, on=0.0, night=True, lid=0.9)
            turn = ease(t / max(dur, 0.1) * 1.2)
            lou(sc, (LOU_X + 1.1, 0.02, -1.45), 0.95, 0.1 + 1.45 * turn, mood='flat', look=(0.0, 0.1), arm=0.2, arm2=0.2)
            return (sc,) + cam((3.6, 2.0, -3.2), (1.0, 1.6, -1.4), t, dur, 0.2, 0.003, 46)
        if i == 9:                          # REVEAL: the whole road behind him is blooming
            suburb(sc, t, 9); town_life(sc, t, 9, cars=False, kids=False, benches=False, sky=False)
            sweeper(sc, LOU_X, LZ, t, on=0.0, night=True, lid=0.9)
            meadow(sc, -15.5, LOU_X - 1.9, -1.3, 0.6, 300, seed=7)
            meadow(sc, -15.5, LOU_X - 1.0, -2.25, -1.55, 90, seed=8, y0=0.12)
            meadow(sc, -15.5, 6, 1.4, 3.3, 80, seed=9)
            lou(sc, (LOU_X + 1.1, 0.02, -1.45), 0.95, 1.55, mood='shock', look=(0.0, 0.1), arm=0.3, arm2=0.3)
            sparkle(sc, (-3.0, 0.8, -0.4), t, 8, 0.9, 1.2)
            return (sc,) + swoop((3.8, 2.7, -3.8), (3.6, 4.4, -4.0), (-0.5, 1.4, -0.8), (-5.0, 0.4, -0.3), t, dur, 50, 0.004)
        if i == 10:                         # he'd been sweeping up his own flowers
            suburb(sc, t, 9); town_life(sc, t, 9, cars=False, kids=False, benches=False, sky=False)
            sweeper(sc, LOU_X, LZ, t, on=0.0, night=True, lid=0.9)
            meadow(sc, -15.5, LOU_X - 1.9, -1.3, 0.6, 200, seed=7)
            patch(sc, LOU_X + 1.1, -1.45, 0.8, 26, t=t, t0=0.2, seed=12, y0=0.02, spread=1.2, radial=True)
            soft = t > 1.0
            a = lou(sc, (LOU_X + 1.1, 0.02, -1.45), 0.95, 1.4, mood='smile' if soft else 'shock', lid=0.35 if soft else 0.0,
                    look=(0.0, -0.4), arm=0.4, arm2=0.4, hold=0.9)
            for hh in (a['hand1'], a['hand-1']):
                sc.ell((hh[0], hh[1] + 0.08, hh[2]), (0.06, 0.015, 0.045), '#ff8fd1', PLASTIC)
            return (sc,) + cam((-1.9, 1.9, -2.9), (0.9, 1.75, -1.4), t, dur, 0.25, 0.003, 44)
        if i == 11 and part == 0:           # 5:58. two minutes to sunrise
            night_street(sc, t, 10, lights=0.4)
            a = sweeper(sc, LOU_X, LZ, t, night=True, lou_kw=dict(mood='shock', look=(0.6, -0.3), arm2=1.0, hold=0.3))
            return (sc,) + cam((2.0, 2.0, -2.9), (1.2, 1.7, -0.5), t, dur, 0.2, 0.004, 46)
        if i == 11 and part == 1:           # one street left. Ivy's.
            ivy_home(sc, t, night=True, porch_lit=1.0, leaves=40)
            x = -5.5 + 3.5 * ease(u * 1.2)
            sweeper(sc, x, -3.7, t, night=True, lou_kw=dict())
            return (sc,) + zoom_in(t, dur, (-1.2, 2.6, -7.6), (-0.4, 1.3, -0.5))
        # ---------------- 12-13: the choice + the held beat
        if i == 12 and part == 0:           # he cuts the engine
            ivy_home(sc, t, night=True, porch_lit=1.0, leaves=40)
            off_ = t > 0.55
            sweeper(sc, -1.5, -3.7, t, on=0.0 if off_ else 1.0, night=True, beacon=0.0 if off_ else 1.0,
                    lou_kw=dict(mood='flat', look=(0.2, -0.2) if not off_ else (0.9, 0.2), lid=0.2))
            return (sc,) + cam((3.2, 2.1, -6.6), (-0.6, 1.5, -3.9), t, dur, 0.2, 0.003, 46)
        if i == 12 and part == 1:           # he sits on her step, drinks the cocoa, the flowers burst up (held beat)
            ivy_home(sc, t, night=False, thermos_on=False, leaves=0)
            patch(sc, 0.0, 1.0, 3.2, 150, t=t, t0=0.9, seed=14, y0=0.02, spread=1.8, radial=True)
            sip = t < 1.4
            a = lou(sc, (-0.25, 0.4 - 0.69 * 0.95, 3.2), 0.95, 0.15, sit=True, mood='smile', lid=0.3 if not sip else 0.6,
                    look=(0.1, -0.1), arm=0.3, arm2=1.9 if sip else 1.2, hold=0.9)
            h = a['hand1']
            cup(sc, (h[0], h[1] + 0.02, h[2] - 0.08), t)
            thermos(sc, (0.55, 0.27, 2.86), 1.0, note=True)
            return (sc,) + cam((0.15, 1.7, -0.9), (0.0, 1.2, 3.0), t, dur, 0.35, 0.002, 46)
        if i == 13 and part == 0:           # Ivy comes out in pajamas
            ivy_home(sc, t, night=False, thermos_on=False, door=ease(t / 0.5))
            patch(sc, 0.0, 1.0, 3.2, 150, seed=14, y0=0.02)
            walk_ = ease((t - 0.3) / 0.8)
            ivy(sc, (0.6, 0.4, 4.5 - 0.9 * walk_), IS, 0.15, walk=t * 7 * (walk_ < 1), swing=0.6 * (walk_ < 1), mood='smug', look=(-0.4, -0.3))
            lou(sc, (-0.25, 0.4 - 0.69 * 0.95, 3.2), 0.95, 0.15 + 0.5 * walk_, sit=True, mood='smile', lid=0.2,
                look=(0.5, 0.3), arm=0.3, arm2=1.2, hold=0.9)
            thermos(sc, (0.55, 0.27, 2.86), 1.0, note=True)
            return (sc,) + cam((1.6, 1.7, 0.1), (0.3, 1.3, 3.4), t, dur, 0.2, 0.003, 46)
        if i == 13 and part == 1:           # "Took you long enough."
            ivy_home(sc, t, night=False, thermos_on=False, door=1.0)
            patch(sc, 0.0, 1.0, 3.2, 150, seed=14, y0=0.02)
            ivy(sc, (0.75, 0.4, 3.55), IS, -0.25, mood='smug', talk=speak(t), look=(-0.6, -0.3), arm=0.1, arm2=0.1)
            a = lou(sc, (-0.25, 0.4 - 0.69 * 0.95, 3.2), 0.95, 0.6, sit=True, mood='smile', talk=0.4 * tk(t, 0, 9) if t > 1.0 else 0.0,
                    look=(0.6, 0.3), arm=0.3, arm2=1.2, hold=0.9)
            cup(sc, (a['hand1'][0], a['hand1'][1] + 0.02, a['hand1'][2] - 0.08), t)
            label(sc, (0.95, 2.35, 3.55), 'took you long enough.', 0.17, kind='bubble')
            return (sc,) + cam((0.35, 1.55, 0.7), (0.3, 1.15, 3.3), t, dur, 0.2, 0.003, 46)
        # ---------------- 14-15: morning; the change
        if i == 14 and part == 0:           # first dirty street in thirty years (the town comes out in pajamas)
            ivy_home(sc, t, night=False, thermos_on=False, door=1.0, leaves=70, fence=False)
            patch(sc, 0.0, 1.0, 3.2, 150, seed=14, y0=0.02)
            neighbors(sc, t, 40, ((-2.3, 0.3, 0.5), (-3.3, 1.1, 0.3), (2.3, 0.3, -0.5), (3.3, 1.1, -0.3)),
                      moods=['shock', 'smile', 'shock'], look=(0.0, 0.3), y=0.0)
            lou(sc, (-0.25, 0.4 - 0.69 * 0.95, 3.2), 0.95, 0.3, sit=True, mood='smile', look=(0, 0.2), arm=0.3, arm2=0.3)
            ivy(sc, (0.75, 0.4, 3.55), IS, -0.2, mood='smile', look=(0, 0.2), pose='wave')
            label(sc, (-2.3, 2.7, 0.3), 'is that the sweeper guy?', 0.17, kind='bubble')
            return (sc,) + cam((-0.8, 2.5, -6.0), (0.0, 1.0, 0.8), t, dur, 0.18, 0.005, 50)
        if i == 14 and part == 1:           # also, a meadow
            ivy_home(sc, t, night=False, thermos_on=False, door=1.0, leaves=40, fence=False)
            patch(sc, 0.0, 1.0, 3.2, 150, seed=14, y0=0.02)
            meadow(sc, -14, 14, -0.9, 2.2, 120, seed=15)
            meadow(sc, -14, 14, -2.3, -1.3, 60, seed=16, y0=0.12)
            crowd(sc, t, 41, n=16, xr=(-8, 8), pets=0.8, near=-2.4, far=-1.0, cheer=True, avoid=(0, 1.0, -5))
            lou(sc, (-0.25, 0.4 - 0.69 * 0.95, 3.2), 0.95, 0.3, sit=True, mood='smile', look=(0, 0.3), arm=0.3, arm2=2.4)
            ivy(sc, (0.75, 0.4, 3.55), IS, -0.2, mood='smile', look=(0, 0.3), pose='cheer')
            return (sc,) + swoop((0.0, 4.0, -7.6), (0.0, 6.2, -8.1), (0.0, 1.0, 0.6), (0.0, 0.4, 1.2), t, dur, 50, 0.004)
        if i == 15 and part == 0:           # the mirrors are back
            street(sc, t, 11, cars=False); crowd(sc, t, 12, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            sweeper(sc, LOU_X, LZ, t, on=0.4, mirrors=True, mirror_view=True,
                    lou_kw=dict(mood='smile', look=(0.9, 0.2), yaw=-math.pi / 2 + 0.8, lid=0.2))
            meadow(sc, -15, LOU_X - 1.9, -1.3, 0.6, 140, seed=17)
            return (sc,) + cam((0.1, 1.95, -3.9), (1.5, 1.65, -0.8), t, dur, 0.15, 0.004, 46)
        if i == 15 and part == 1:           # late every morning: he keeps looking
            ivy_home(sc, t, night=False, thermos_on=True, door=1.0, fence=True)
            patch(sc, 0.0, 1.0, 3.2, 150, seed=14, y0=0.02)
            meadow(sc, -15, -4.7, -4.8, -2.6, 130, seed=18)
            sweeper(sc, -2.8, -3.7, t, on=0.0, mirrors=True,
                    lou_kw=dict(mood='smile', look=(0.9, 0.3), pose='wave', yaw=-math.pi / 2 + 0.6))
            a = ivy(sc, (0.6, 0.4, 3.4), IS, 0.0, mood='smile', look=(-0.5, 0.2), arm=0.1, arm2=1.3, hold=0.7)
            cup(sc, (a['hand1'][0], a['hand1'][1], a['hand1'][2] - 0.06), t, s=0.8)
            vc.cat(sc, (-1.3, 0.4, 3.7), 0.6, 0.5, fur='#555555', t=t)
            return (sc,) + cam((1.4, 3.4, -8.3), (-1.4, 1.3, -1.6), t, dur, 0.12, 0.004, 54)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('+1 FLOWER', 0.7, 0.3, 0.45, 9, (1.0, 0.55, 0.8), 110, -0.1)],
    (1, 1): [('0 FLOWERS', 0.5, 0.22, 0.05, 9, (0.65, 0.65, 0.7), 120, 0.07)],
    (2, 1): [('NPC', 0.3, 0.26, 0.15, 9, (0.85, 0.85, 0.9), 170, -0.1)],
    (3, 0): [('1994', 0.72, 0.18, 0.1, 9, (1.0, 0.85, 0.35), 150, 0.08)],
    (3, 1): [('VERY ILLEGAL', 0.62, 0.34, 0.5, 9, (1.0, 0.3, 0.3), 80, -0.08)],
    (11, 0): [('5:58', 0.5, 0.24, 0.1, 9, (1.0, 0.75, 0.3), 190, -0.05)],
    (13, 1): [('HEART', 0.22, 0.24, 1.0, 9, (1.0, 0.35, 0.5), 70, 0.1)],
    (15, 1): [('LATE', 0.72, 0.2, 0.9, 9, (1.0, 0.75, 0.3), 140, 0.1)],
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
    """soft additive halos (lamps, headlights, the beacon)."""
    th = 2 * math.tan(math.radians(fov) / 2)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for p, r, col, a in getattr(sc, 'glows', []):
        px, py, z = project(p, c, g, fov)
        if z < 0.15:
            continue
        R = min(r / (z * th) * H, W * 0.3)                    # POLISH: no halo bigger than ~a quarter of the frame
        if R < 2 or px < -R or px > W + R or py < -R or py > H + R:
            continue
        gr = cairo.RadialGradient(px, py, 0, px, py, R)
        gr.add_color_stop_rgba(0, col[0], col[1], col[2], a); gr.add_color_stop_rgba(0.35, col[0], col[1], col[2], a * 0.45)
        gr.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        ctx.set_source(gr); ctx.arc(px, py, R, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def sunrise(ctx, k):
    """WARMING peak: a soft warm wash of sunrise light from the top of the frame (k = 0..1)."""
    if k <= 0:
        return
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    gr = cairo.LinearGradient(0, 0, 0, H)
    gr.add_color_stop_rgba(0, 1.0, 0.7, 0.35, 0.28 * k); gr.add_color_stop_rgba(0.6, 1.0, 0.75, 0.45, 0.08 * k)
    gr.add_color_stop_rgba(1, 1.0, 0.8, 0.5, 0.0)
    ctx.set_source(gr); ctx.rectangle(0, 0, W, H); ctx.fill()
    ctx.restore()


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        draw_fx(ctx, sc, c, g, fov, t)
        if (i, part) == (12, 1):
            sunrise(ctx, ease((t - 0.9) / 1.6))
        elif (i, part) in ((13, 0), (13, 1)):
            sunrise(ctx, 1.0)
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
            if os.environ.get('HALF') and n_ % 2 != int(os.environ['HALF']):
                continue
            if not os.path.exists(f):
                b = build_shot(i, part, dur)
                render_scene(f, dur, b, overlay(i, off, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        if os.environ.get('HALF'):
            sys.exit(0)
        total = sum(D)
        a = music(total, sum(D[:12]) + shot_off(12, 1) + 0.9) * 0.9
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
