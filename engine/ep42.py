# STORY SPINE (episode 038, mood: SPOOKY) -- category: SCHOOL & WORK / CHORES (skipped chores get done overnight)
# RULE: in this town, every time you skip a chore, it's done by morning anyway - by "the Night Shift", which nobody has
#   ever seen. Ripples: nobody has mowed since 1974 (the last mower sits in a glass case at town hall); the mayor calls the
#   clean streets "leadership"; manners say you leave out a glass of milk, and by sunrise it's gone.
# HERO: Pearl, 11, the narrator's granddaughter, a detective with a podcast. WANT: to solve her first case (the mayor's
#   $500 bounty on the Night Shift). FLAW: she needs to be right and to win, and has never lifted a finger (leaf piles,
#   trash bags, laundry - "the Night Shift's got it").
# OTHER SIDE: the narrator (Gramps) - and, secretly, forty grandparents - want the town's kids to never notice.
# STAKES: for Pearl, her first solved case, the bounty and her pride; for Gramps, the secret he's kept for decades.
# SPOOKY: midnight, fog, a lantern bobbing toward the porch, squeak... squeak..., a hood raking our lawn; eyes in the hedge.
# THE TURN (10-12): Pearl yanks the hood: it's the narrator ("Chat, it was me."). Behind him, forty grandparents in hoods,
#   with rakes, brooms and lanterns. Every clue was him: his knee squeaks, the peppermints are his.
# THE CHOICE (13-14): the mayor's flashlight comes through the hedge; Pearl steps into the light herself and says
#   "It was the raccoon." - giving up the bounty, her first solved case, and taking her first public L.
# CHANGE (15): Pearl, in a tiny hood, rakes beside Gramps at night (she does chores now).
# PLANTS: (1) the milk glass + glowing eyes in the hedge (3), (2) the raccoon as "prime suspect, no alibi" (7)
#   -> she blames the raccoon (14) and the button: the milk really is the raccoon (16).
#   (3) clues: squeaks + peppermint wrappers (6) -> "My knee squeaks. The peppermints? Mine." (12).
# THEME (never said): the people who love you most do the work you never see.
# SETUP/JOKE: 0 S, 1 S (eerie), 2 J (leadership), 3 S (eerie plant), 4 J (zero cases), 5 S, 6 J-ish (locked in),
#   7 J (no alibi), 8 J (the whole town in our hedges), 9 S (spooky peak), 10 TURN + J (chat, it was me), 11 S/reveal,
#   12 J (mine), 13 S, 14 CHOICE + held beat, 15 J (her first L), 16 J button (that's the raccoon).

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

OUT = 'ep42'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ["In this town, every time you skip a chore, it's done by morning.",
         "The Night Shift does it. Nobody's seen it.",
         "No mowing since 1974. The mayor calls it leadership.",
         "You leave out milk. By sunrise, it's gone.",
         "Pearl, my granddaughter. Detective. Zero cases solved.",
         "The mayor posted a five hundred dollar bounty.",
         "Pearl locked in. Clues: squeaks. Peppermint wrappers.",
         "Prime suspect: the raccoon. No alibi.",
         "Midnight. The town hid in our hedges.",
         "Fog. A lantern. Squeak. Squeak. Raking our yard.",
         "Pearl yanked the hood. Chat, it was me.",
         "Behind me: forty grandparents. Every night.",
         "My knee squeaks. The peppermints? Mine.",
         "Then the mayor's flashlight hit the hedge.",
         'Pearl stepped into the light. "It was the raccoon."',
         "No bounty. Her first L. She works nights now.",
         "Milk's still gone every morning. That's the raccoon."]
N = len(LINES)
SPLIT = {0: 9, 1: 5, 2: 4, 3: 4, 4: 4, 5: 3, 6: 3, 7: 4, 9: 3, 10: 4, 11: 4, 12: 3, 13: 4, 14: 5, 15: 5, 16: 5}



def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {14: 0.9}                # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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



# ---------------------------------------------------------------- night looks (from ep38.py / ep16.py)
class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, phone screens)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.36, 0.4, 0.74), 'dark': (0.3, 0.32, 0.62), 'rink': (0.44, 0.5, 0.84),
         'dawn': (0.95, 0.72, 0.74), 'cozy': (0.62, 0.48, 0.6)}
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
    if kind == 'day':
        return _orig_sky(w, h, seed)
    key = (w, h, kind)
    if key in _skies:
        return _skies[key]
    y = np.linspace(0, 1, h)[:, None]
    if kind == 'dawn':
        top, mid, bot = np.array([120, 70, 60], float), np.array([150, 140, 220], float), np.array([150, 200, 255], float)
        img = np.where(y < 0.5, top * (1 - y / 0.5) + mid * (y / 0.5), mid * (1 - (y - 0.5) / 0.5) + bot * ((y - 0.5) / 0.5))
        img = np.ascontiguousarray(img[:, None, :].repeat(w, 1).reshape(h, w, 3))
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


def beam(sc, p0, p1, r0=0.06, r1=0.6, a=0.28):
    if not hasattr(sc, 'beams'):
        sc.beams = []
    sc.beams.append((tuple(p0), tuple(p1), r0, r1, a))


def flick(t, k=0):
    v = 0.8 + 0.2 * math.sin(t * 23 + k * 2.1)
    if (t * 1.1 + k * 0.37) % 1.0 < 0.12:
        v *= 0.35
    return v


VS = vc.VOX_SCALE


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)

def flashlight(sc, h, tgt, on=1.0, a=0.26, r1=0.7):
    d = np.array(tgt, float) - np.array(h, float); d /= np.linalg.norm(d) + 1e-9
    p0 = np.array(h, float) + d * 0.12
    sc.cap(tuple(np.array(h) - d * 0.02), tuple(np.array(h) + d * 0.1), 0.035, '#ffd23f', mat=SMOOTH)
    sc.ell(tuple(p0), (0.04, 0.04, 0.04), '#fff6d0', yarn3d.EMIT)
    if on > 0:
        beam(sc, p0, tgt, 0.05, r1, a * on)
        glow(sc, tuple(tgt), r1 * 0.9, (1.0, 0.95, 0.8), 0.18 * on)


def owl(sc, p, s=0.6, t=0.0, k=0):
    vc.bird(sc, p, s, 0.0, body='#8a6a4a', wing='#6b4e34', chest='#d8c4a0', beak='#f2a83a', t=t)
    bl = 1.0 if (t * 0.8 + k * 0.37) % 1.0 > 0.12 else 0.12
    for sx in (-0.07, 0.07):
        sc.ell((p[0] + sx * s * 1.3, p[1] + 0.63 * s, p[2] - 0.2 * s), (0.05 * s, 0.05 * s * bl, 0.02 * s), '#ffe066', yarn3d.EMIT)

def lamp_glows(sc, t):
    for x in (-13.0, -7.8, -2.6, 2.6, 7.8, 13.0):
        glow(sc, (x, 2.8, 3.7), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, int(x)))
    for x in (-6.5, 6.5):
        glow(sc, (x, 2.8, -2.55), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, int(x)))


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


# ---------------------------------------------------------------- props + cast for episode 038
def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


PEARL = dict(skin='#c98a5c', shirt='#f4f1ea', jacket='#c9a66b', pants='#3a3a52', hat='long', hair='#2a1a10')
PEARL_HOOD = dict(PEARL, jacket='#4a3f5c', shirt='#4a3f5c')
GRAMPS = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#8a5a33', pants='#4a4a52', hat='hair', hair='#e9e7e3', glasses=True)
GRAMPS_ROBE = dict(GRAMPS, shirt='#9fc5e8', jacket='#6a7fa8', pants='#9fc5e8')
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22', hair='#9a9a9a')
CLOAK = '#4a3f5c'
GRANNIES = [dict(skin='#f0c8a8', shirt=CLOAK, jacket=None, pants='#4a4a52', hat='bun', hair='#e9e7e3', glasses=True),
            dict(skin='#a8693f', shirt=CLOAK, jacket=None, pants='#3a3a40', hat='hair', hair='#d8d8d8'),
            dict(skin='#e2a873', shirt=CLOAK, jacket=None, pants='#5a4a6a', hat='long', hair='#cfcfcf', glasses=True),
            dict(skin='#6e4429', shirt=CLOAK, jacket=None, pants='#2b3f5c', hat='bun', hair='#e9e7e3'),
            dict(skin='#f5cd8f', shirt=CLOAK, jacket=None, pants='#3a3a40', hat='hair', hair='#bdbdbd', glasses=True)]
LEAVES = ['#e8742a', '#d9482b', '#f2b134', '#c9622a']


def hood(sc, a, s, yaw, col=CLOAK):
    """a cloak hood around a person's head (front open so the face reads) + a long robe skirt."""
    R = rotm(yaw, 0, 0)
    h = np.array(a['head'], float)
    r = 0.25 * s
    def P(d):
        return tuple(h + R @ np.array(d) * 1.0)
    for sx in (-1, 1):
        sc.box(P((sx * (r + 0.045 * s), 0.02 * s, 0.03 * s)), (0.04 * s, 0.33 * s, 0.29 * s), col, SMOOTH, round_=0.03 * s, R=R)
    sc.box(P((0, 0.3 * s, 0.02 * s)), (r + 0.085 * s, 0.05 * s, 0.31 * s), col, SMOOTH, round_=0.04 * s, R=R)
    sc.box(P((0, 0.02 * s, r + 0.05 * s)), (r + 0.085 * s, 0.33 * s, 0.05 * s), col, SMOOTH, round_=0.03 * s, R=R)
    sc.box(P((0, 0.31 * s, -0.27 * s)), (r + 0.09 * s, 0.06 * s, 0.05 * s), vc.shade(col, 0.8), SMOOTH, round_=0.03 * s, R=R)
    sc.ell(P((0, 0.22 * s, 0.33 * s)), (0.13 * s, 0.2 * s, 0.1 * s), col, SMOOTH, R=R)        # hood tip


def robe(sc, pos, s, yaw, col=CLOAK):
    R = rotm(yaw, 0, 0)
    u = 0.23 * s
    c = np.array(pos, float) + R @ np.array([0, 2.1 * u, 0])
    sc.box(tuple(c), (2.15 * u, 2.05 * u, 1.15 * u), col, SMOOTH, round_=0.04 * s, R=R)


def hooded(sc, pos, s, yaw, who, hood_up=True, col=CLOAK, **kw):
    kk = dict(who); kk.update(jacket=col, shirt=col if hood_up else kk.get('shirt')); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    robe(sc, pos, s, yaw, col)
    if hood_up:
        hood(sc, a, s, yaw, col)
    else:                                                    # hood pushed back on the shoulders
        R = rotm(yaw, 0, 0)
        c = np.array(a['head'], float) + R @ np.array([0, -0.33 * s, 0.3 * s])
        sc.ell(tuple(c), (0.3 * s, 0.14 * s, 0.14 * s), col, SMOOTH, R=R)
    return a


def lantern(sc, p, t, on=1.0, k=0, s=1.0):
    x, y, z = p
    V(sc, (x, y + 0.2 * s, z), (0.04 * s, 0.1 * s, 0.04 * s), '#2a2a30', 'metal')            # handle
    V(sc, (x, y, z), (0.2 * s, 0.26 * s, 0.2 * s), '#3a3a40', 'metal')
    sc.ell((x, y, z - 0.03 * s), (0.08 * s, 0.11 * s, 0.08 * s), '#ffd77a', yarn3d.EMIT)
    V(sc, (x, y - 0.15 * s, z), (0.22 * s, 0.04 * s, 0.22 * s), '#2a2a30', 'metal')
    if on > 0:
        glow(sc, (x, y, z - 0.05), 0.55 * s, (1.0, 0.8, 0.45), 0.42 * on * flick(t * 0.4, k))


def rake(sc, h, ang=0.0, yaw=0.0, L=1.55, sweep=0.0):
    """rake held in hand h, head on the ground in front (toward -z rotated by yaw), sweeping sideways."""
    R = rotm(yaw + sweep, 0, 0)
    end = np.array([h[0], 0.05, h[2]]) + R @ np.array([0.25 + ang, 0, -1.1])
    sc.cap(tuple(h), tuple(end), 0.025, '#a8784a', mat=SMOOTH)
    side = R @ np.array([1, 0, 0])
    a0, a1 = end - side * 0.3, end + side * 0.3
    sc.cap(tuple(a0), tuple(a1), 0.03, '#5a5a62', mat=SMOOTH)
    for k in range(7):
        q = a0 + (a1 - a0) * k / 6
        sc.cap(tuple(q), tuple(q + np.array([0, -0.05, 0]) + R @ np.array([0, 0, -0.08])), 0.012, '#5a5a62', mat=SMOOTH)


def broom(sc, h, yaw=0.0, sweep=0.0):
    R = rotm(yaw + sweep, 0, 0)
    end = np.array([h[0], 0.12, h[2]]) + R @ np.array([0.3, 0, -0.7])
    sc.cap(tuple(h), tuple(end), 0.025, '#c9a24a', mat=SMOOTH)
    sc.ell(tuple(end - np.array([0, 0.05, 0])), (0.22, 0.12, 0.08), '#d9b25a', SMOOTH, R=R)


def magnifier(sc, h, s=1.0, up=0.12):
    c = (h[0], h[1] + up * s, h[2] - 0.12 * s)
    sc.cap((h[0], h[1] - 0.02, h[2]), c, 0.02 * s, '#5a3a20', mat=SMOOTH)
    sc.cyl((c[0], c[1] + 0.1 * s, c[2]), 0.11 * s, 0.015 * s, '#c9a24a', SMOOTH, round_=0.01, R=rotm(0, math.pi / 2, 0))
    sc.cyl((c[0], c[1] + 0.1 * s, c[2] - 0.004), 0.09 * s, 0.006 * s, '#cfeeff', yarn3d.EMIT, round_=0.004,
           R=rotm(0, math.pi / 2, 0))


def peppermint(sc, p, k=0, s=1.0):
    sc.ell(p, (0.09 * s, 0.025 * s, 0.09 * s), '#f8f6f0', SMOOTH)
    for j in range(3):
        a = j * 2.1 + k
        sc.ell((p[0] + 0.045 * s * math.cos(a), p[1] + 0.012 * s, p[2] + 0.045 * s * math.sin(a)), (0.035 * s, 0.018 * s, 0.02 * s),
               '#e8322b', SMOOTH, R=rotm(a, 0, 0))
    for sx in (-1, 1):                                       # twisted wrapper ends
        sc.ell((p[0] + sx * 0.13 * s, p[1], p[2]), (0.05 * s, 0.02 * s, 0.05 * s), '#f4f4f8', SMOOTH)


def slipper_print(sc, x, z, k=0):
    sc.ell((x, 0.012, z), (0.1, 0.004, 0.17), '#6b4a2f', SMOOTH, R=rotm(0.3 * math.sin(k), 0, 0))


def milk_glass(sc, p, level=1.0):
    x, y, z = p
    sc.cyl((x, y + 0.12, z), 0.07, 0.12, '#dfeefa', SMOOTH, round_=0.01)
    if level > 0:
        sc.cyl((x, y + 0.02 + 0.1 * level, z - 0.002), 0.072, 0.1 * level, '#fbfbf6', SMOOTH, round_=0.01)


def trash_can(sc, x, z, lid_off=False):
    V(sc, (x, 0.45, z), (0.55, 0.9, 0.55), '#6a6a72', 'ribs')
    if not lid_off:
        V(sc, (x, 0.93, z), (0.62, 0.07, 0.62), '#5a5a62', 'metal')


def leaf_piles(sc, n, seed=4, xr=(-2.9, 2.9), zr=(-0.4, 2.6), pile=None):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, z = rng.uniform(*xr), rng.uniform(*zr)
        sc.ell((x, 0.02, z), (0.09, 0.012, 0.06), LEAVES[k % 4], SMOOTH, R=rotm(rng.uniform(0, 3), 0, 0))
    if pile:
        sc.ell((pile[0], 0.0, pile[1]), (0.55, 0.32, 0.45), '#d9622a', SMOOTH)
        for k in range(10):
            a = k * 0.63
            sc.ell((pile[0] + 0.4 * math.cos(a), 0.2 + 0.08 * (k % 3), pile[1] + 0.3 * math.sin(a)), (0.1, 0.015, 0.07),
                   LEAVES[k % 4], SMOOTH, R=rotm(a, 0.4, 0))


HEDGE_X = 2.7


def home(sc, t, night=False, leaves=0, bags=False, milk=None, mowed=False, seed=0, porch_lit=1.0, chair=True):
    """our house: lawn between two tall side hedges, porch, rocking chair, trash cans; the street in front."""
    island(sc, '#2f7a2a')
    V(sc, (0, 0.01, -3.7), (40, 0.02, 2.6), '#4e515a', 'clean')                                      # road
    for x in np.arange(-18, 18, 2.4):
        V(sc, (x, 0.025, -3.7), (1.0, 0.01, 0.12), '#f4f1ea', 'clean')
    V(sc, (0, 0.06, -1.8), (40, 0.12, 1.0), '#cdc7bc', 'clean')                                       # sidewalk
    V(sc, (0, 0.02, 0.85), (1.1, 0.04, 4.3), '#d8d0c0', 'tiles')                                      # path
    if mowed:
        for k in range(-5, 6):
            if k:
                V(sc, (k * 0.6, 0.012, 1.2), (0.3, 0.01, 3.6), '#3f9a3a', 'clean')
    wall = '#f2d9a8'
    for x0, x1, y0, y1 in [(-5, -0.8, 0.4, 4.2), (0.8, 5, 0.4, 4.2), (-0.8, 0.8, 3.15, 4.2)]:
        V(sc, ((x0 + x1) / 2, (y0 + y1) / 2, 4.8), (x1 - x0, y1 - y0, 0.14), wall, 'plank')
    V(sc, (0, 1.8, 4.8), (1.6, 2.8, 0.1), '#7a3b2e', 'plank')                                         # door
    V(sc, (0.55, 1.75, 4.73), (0.08, 0.08, 0.05), '#f4c430', 'metal')
    V(sc, (0, 0.2, 3.9), (4.2, 0.4, 1.8), '#d8d2c6', 'plank')                                         # porch
    for k in range(2):
        V(sc, (0, 0.1 + 0.13 * k, 2.88 - 0.2 * k + 0.2), (1.8, 0.13, 0.35), '#cfc8bb', 'clean')
    V(sc, (0, 4.3, 4.3), (10.6, 0.16, 1.8), '#3e5a6e', 'tiles')                                       # roof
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
    if chair:                                                                                          # rocking chair
        rk = 0.12 * math.sin(t * 2.0)
        sc.push((-1.3, 0.4, 3.9), rotm(0.2, rk, 0), 1.0)
        V(sc, (0, 0.45, 0), (0.6, 0.08, 0.55), '#8a5a33', 'plank')
        V(sc, (0, 0.95, 0.26), (0.6, 0.9, 0.08), '#8a5a33', 'plank')
        for sx in (-0.28, 0.28):
            V(sc, (sx, 0.2, 0), (0.06, 0.4, 0.06), '#8a5a33', 'plank')
            V(sc, (sx, 0.02, 0), (0.06, 0.05, 0.8), '#6b4426', 'plank')
        sc.pop()
    for sx in (-1, 1):                                                                                 # tall side hedges
        V(sc, (sx * HEDGE_X, 0.7, 1.2), (0.8, 1.4, 4.4), '#2f6a2e', 'fur')
        V(sc, (sx * HEDGE_X, 1.42, 1.2), (0.7, 0.08, 4.3), '#3f7f36', 'fur')
    trash_can(sc, 1.75, 2.55); trash_can(sc, 1.75, 1.95)
    if bags:
        for k, (x, z) in enumerate(((1.05, 2.45), (1.2, 2.0), (0.95, 1.55))):
            V(sc, (x, 0.22, z), (0.42, 0.44, 0.36), '#1c1c22', 'ribs')
            V(sc, (x, 0.48, z), (0.12, 0.1, 0.1), '#1c1c22')
    if leaves:
        leaf_piles(sc, leaves, seed + 4)
    if milk is not None:
        milk_glass(sc, (0.65, 0.4, 3.05 - 0.05), milk)
    mailbox(sc, -1.2, -1.3)
    label(sc, (-1.2, 0.92, -1.52), 'GRAMPS', 0.09, (1, 1, 1))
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


def hedge_heads(sc, t, seed, sides=(-1, 1), zs=(-0.3, 0.8, 1.9), mayor=False, scared=False):
    """townspeople hiding behind the side hedges, only heads above the top, peeking at the lawn."""
    rng = np.random.default_rng(seed)
    for sx in sides:
        for k, z in enumerate(zs):
            p = rperson(rng)
            if mayor and sx == 1 and k == 1:
                p = dict(MAYOR)
            p['jacket'] = None
            yaw = sx * 0.95
            bob = 0.04 * math.sin(t * 2 + k * 1.7 + sx)
            noob(sc, (sx * (HEDGE_X + 0.75), -0.05 + bob, z), 0.8, yaw, mood='scared' if scared else ['flat', 'smile', 'shock'][k % 3],
                 look=(-sx * 0.7, 0.0), arm=0.1, **p)


def night_street2(sc, t, seed):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=False, kids=False, benches=True, sky=False)
    house_lights(sc, seed, 1.0)
    lamp_glows(sc, t)


def town_hall(sc, t, seed=5, case=True, poster=None, podium=False):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=True, kids=False, benches=False)
    V(sc, (0, 1.9, 5.2), (8.0, 3.8, 0.6), '#efe6d2', 'plank')                                         # town hall front
    V(sc, (0, 4.0, 5.0), (8.6, 0.4, 1.0), '#c9b89a', 'clean')
    for x in (-3.2, -1.6, 1.6, 3.2):
        V(sc, (x, 1.9, 4.75), (0.36, 3.6, 0.36), '#f8f4ea', 'clean')
    V(sc, (0, 1.3, 4.86), (1.4, 2.4, 0.08), '#6b4426', 'plank')
    signboard(sc, (0, 3.45, 4.66), 1.6, 0.26, '#2f4a6a', 'TOWN HALL', (1, 0.95, 0.8), 0.3)
    if case:                                                                                           # the last lawn mower, in a case
        cx, cz = -2.1, 1.6
        V(sc, (cx, 0.3, cz), (1.5, 0.6, 1.0), '#e8e0cc', 'tiles')
        V(sc, (cx, 0.78, cz), (0.8, 0.3, 0.55), '#d9342b', 'clean')
        for wx in (-0.32, 0.32):
            for wz in (-0.24, 0.24):
                V(sc, (cx + wx, 0.66, cz + wz), (0.16, 0.16, 0.06), '#1c1c22', 'ribs')
        sc.cap((cx + 0.3, 0.9, cz + 0.2), (cx + 0.75, 1.45, cz + 0.2), 0.025, '#3a3a40', mat=SMOOTH)
        sc.cap((cx + 0.3, 0.9, cz - 0.2), (cx + 0.75, 1.45, cz - 0.2), 0.025, '#3a3a40', mat=SMOOTH)
        sc.cap((cx + 0.75, 1.45, cz - 0.22), (cx + 0.75, 1.45, cz + 0.22), 0.03, '#3a3a40', mat=SMOOTH)
        for x0 in (-0.75, 0.75):                                                                       # glass case frame
            for z0 in (-0.5, 0.5):
                V(sc, (cx + x0, 1.25, cz + z0), (0.05, 1.3, 0.05), '#c9a24a', 'metal')
        for y0 in (0.6, 1.9):
            V(sc, (cx, y0, cz - 0.5), (1.55, 0.05, 0.05), '#c9a24a', 'metal')
            V(sc, (cx, y0, cz + 0.5), (1.55, 0.05, 0.05), '#c9a24a', 'metal')
        V(sc, (cx, 0.36, cz - 0.52), (1.0, 0.22, 0.02), '#c9a24a', 'metal')
        label(sc, (cx, 0.36, cz - 0.55), 'LAST MOWED: 1974', 0.1, (0.2, 0.12, 0.05))
    if poster is not None:                                                                             # notice board
        px, pz = poster
        for sx in (-0.95, 0.95):
            V(sc, (px + sx, 1.0, pz), (0.12, 2.0, 0.12), '#6b4426', 'plank')
        V(sc, (px, 1.7, pz), (2.1, 1.5, 0.1), '#8a5a33', 'plank')
    if podium:
        V(sc, (1.8, 0.55, 2.0), (0.9, 1.1, 0.6), '#6b4426', 'plank')
        V(sc, (1.8, 0.75, 1.69), (0.6, 0.3, 0.02), '#f4c430', 'metal')
        mic(sc, (1.8, 1.45, 1.85), 0.5)
        for k in range(6):
            sc.box((-3.5 + 1.4 * k, 3.1 + 0.15 * (k % 2), 4.5), (0.35, 0.22, 0.01), ['#e8322b', '#ffffff', '#2f7fd6'][k % 3],
                   SMOOTH, round_=0.0, R=rotm(0, 0, 0.1 * math.sin(t * 2 + k)))                         # bunting


def wanted_poster(sc, px, pz, closed=False, s=1.0):
    z = pz - 0.07
    V(sc, (px, 1.75, z), (1.3 * s, 1.25 * s, 0.02), '#f4e6c4', 'clean')
    if not closed:
        label(sc, (px, 1.75 + 0.48 * s, z - 0.02), 'WANTED', 0.22 * s, (0.5, 0.12, 0.08))
        sc.ell((px, 1.72, z - 0.02), (0.22 * s, 0.26 * s, 0.01), '#2a2433', SMOOTH)                       # hooded silhouette
        sc.ell((px, 1.5, z - 0.02), (0.34 * s, 0.14 * s, 0.01), '#2a2433', SMOOTH)
        sc.ell((px, 1.72, z - 0.03), (0.1 * s, 0.12 * s, 0.005), '#f4e6c4', SMOOTH)
        label(sc, (px, 1.75 - 0.42 * s, z - 0.02), 'THE NIGHT SHIFT  $500', 0.12 * s, (0.2, 0.12, 0.05))
    else:
        label(sc, (px, 1.75 + 0.42 * s, z - 0.02), 'CASE CLOSED', 0.2 * s, (0.1, 0.4, 0.15))
        rbxcast.raccoon(sc, (px - 0.2, 1.15, z - 0.05), 0.5 * s, 0.0, t=0.0)
        label(sc, (px, 1.75 - 0.5 * s, z - 0.02), 'IT WAS THE RACCOON', 0.1 * s, (0.2, 0.12, 0.05))


def bedroom2(sc, t):
    room(sc, '#4a5a86', '#8a6a4a')
    V(sc, (0.9, 0.75, 1.9), (2.4, 0.08, 1.0), '#8a5a33', 'plank')                                    # desk
    for sx in (-0.2, 2.0):
        V(sc, (sx, 0.37, 1.9), (0.08, 0.74, 0.9), '#8a5a33', 'plank')
    V(sc, (1.5, 0.82, 2.1), (0.7, 0.04, 0.5), '#2a2a30', 'metal')                                    # laptop
    V(sc, (1.5, 1.05, 2.33), (0.7, 0.45, 0.04), '#2a2a30', 'metal')
    V(sc, (1.5, 1.05, 2.3), (0.62, 0.38, 0.01), '#9fe3ff', glow=True)
    signboard(sc, (0.9, 2.9, 2.85), 0.9, 0.2, '#2a2a3a', 'PEARL INVESTIGATES', (1, 0.85, 0.3), 0.15)
    on = 0.75 + 0.25 * math.sin(t * 5)
    V(sc, (2.6, 2.3, 2.86), (0.7, 0.28, 0.04), '#e8322b' if on > 0.6 else '#a8221b', glow=True)
    label(sc, (2.6, 2.3, 2.82), 'ON AIR', 0.15, (1, 1, 1))
    V(sc, (-1.7, 1.9, 2.87), (1.9, 1.3, 0.05), '#b8865a', 'plank')                                   # corkboard
    rng = np.random.default_rng(3)
    pins = []
    for k in range(6):
        x, y = -2.4 + 0.5 * (k % 3) * 1.4 + rng.uniform(-0.1, 0.1), 1.6 + 0.6 * (k // 3) + rng.uniform(-0.05, 0.05)
        V(sc, (x, y, 2.83), (0.36, 0.3, 0.01), '#f4f1ea')
        V(sc, (x, y + 0.13, 2.82), (0.05, 0.05, 0.02), '#e8322b')
        label(sc, (x, y - 0.03, 2.81), 'UNSOLVED', 0.055, (0.75, 0.1, 0.1))
        pins.append((x, y + 0.13, 2.81))
    for a, b in ((0, 4), (1, 3), (2, 4), (3, 5)):
        sc.cap(pins[a], pins[b], 0.008, '#d82a2a', mat=SMOOTH)
    V(sc, (-3.25, 1.6, 1.6), (0.05, 0.8, 0.6), '#f4f1ea')                                            # chore chart (side wall)
    label(sc, (-3.2, 1.75, 1.6), 'CHORES', 0.08, (0.2, 0.2, 0.3))
    for k in range(5):                                                                                 # laundry piles
        sc.ell((-2.9 + 0.15 * (k % 2), 0.1, 0.9 + 0.45 * k), (0.3, 0.13, 0.25), ['#ff8fd1', '#1f8fff', '#ffd23f', '#2ecc71', '#f4f1ea'][k],
               SMOOTH)
    vc.cat(sc, (-1.4, 0.32, 0.6), 0.55, 0.4, fur='#555555', t=t, lid=0.5)


def alley(sc, t):
    suburb(sc, t, 9)
    town_life(sc, t, 9, cars=False, kids=False, benches=False)
    V(sc, (0, 1.7, 1.8), (12, 3.4, 0.3), '#b5653e', 'tiles')                                          # brick wall
    V(sc, (-1.6, 1.15, 1.63), (1.2, 2.3, 0.06), '#5a3a2a', 'plank')
    signboard(sc, (-1.6, 2.65, 1.6), 1.0, 0.22, '#f4f1ea', 'BAKERY - STAFF ONLY', (0.5, 0.15, 0.1), 0.12)
    V(sc, (2.4, 0.6, 1.2), (1.8, 1.2, 1.0), '#2f7a4a', 'ribs')                                        # dumpster
    V(sc, (2.4, 1.24, 1.2), (1.9, 0.08, 1.05), '#25603a', 'metal')
    trash_can(sc, 0.6, 1.1)
    for k in range(5):
        V(sc, (3.8 + 0.3 * (k % 2), 0.2 + 0.4 * (k // 2), 1.25), (0.5, 0.4, 0.5), '#c9a26b', 'plank')   # boxes
    V(sc, (-4.5, 2.4, 1.62), (0.7, 0.5, 0.04), '#f4f2ec')
    V(sc, (-4.5, 2.4, 1.6), (0.6, 0.4, 0.02), '#ffd77a', glow=True)


# ---------------------------------------------------------------- shot plan
KIND, FOG, DIST, NOSHADOW = {}, {}, {}, set()
for _k in [(1, 0), (1, 1), (3, 0), (8, 0), (13, 0), (13, 1), (14, 0), (14, 1), (15, 1)]:
    KIND[_k] = 'night'
for _k in [(9, 0), (9, 1), (10, 0), (10, 1), (11, 0), (11, 1), (12, 0), (12, 1)]:
    KIND[_k] = 'dark'
for _k in [(0, 1), (3, 1), (16, 0), (16, 1)]:
    KIND[_k] = 'dawn'
FOG.update({(1, 0): 0.35, (1, 1): 0.25, (3, 0): 0.25, (8, 0): 0.25, (9, 0): 0.4, (9, 1): 0.3, (10, 0): 0.25, (10, 1): 0.2,
            (11, 0): 0.3, (11, 1): 0.22, (12, 0): 0.18, (12, 1): 0.15, (13, 0): 0.2, (13, 1): 0.25, (14, 0): 0.2,
            (14, 1): 0.15, (15, 1): 0.3, (16, 0): 0.1})
DIST.update({(1, 0): 1.2, (1, 1): 2.0, (3, 1): 1.9, (12, 0): 2.2, (4, 1): 1.6, (6, 1): 1.5, (13, 0): 1.2, (16, 0): 2.0, (9, 0): 1.3, (9, 1): 1.8, (0, 0): 1.0, (3, 0): 1.0, (7, 1): 1.15, (10, 1): 1.15, (12, 1): 1.1, (14, 1): 1.25, (16, 1): 1.0,
             (8, 0): 1.0, (11, 0): 1.25, })


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.6)

    def b(t):
        LIGHT['kind'] = KIND.get((i, part), 'day')
        try:
            bscene._scene().display.shading.show_shadows = (i, part) not in NOSHADOW
        except Exception:
            pass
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
        sc = Scene(); sc.labels = []; sc.glows = []; sc.beams = []; u = t / max(dur, 0.1)
        sc.fog = FOG.get((i, part), 0.0)
        # ---------------- 0-3: the rule and the town
        if i == 0 and part == 0:            # island -> our yard: leaves everywhere, trash bags, Pearl kicks a leaf
            home(sc, t, leaves=40, bags=True)
            noob(sc, (0.9, 0.0, 0.9), 0.78, -0.35, mood='smug', arm=0.1, arm2=1.0, hold=0.85, look=(-0.4, -0.3), **PEARL)
            a = noob(sc, (-1.3, 0.4, 3.85), 0.95, 0.2, sit=True, mood='smile', arm=0.1, arm2=0.6, hold=0.6, look=(0.6, 0), **GRAMPS)
            h = a['hand1']; sc.cyl((h[0], h[1] + 0.06, h[2] - 0.08), 0.06, 0.07, '#f4f1ea', SMOOTH, round_=0.01)
            vc.dog(sc, (-0.9, 0.0, 0.6), 0.6, 0.6, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, look=(0.6, 0))
            crowd(sc, t, 2, n=6, xr=(-7, 7), pets=0.5, near=-2.2, far=-1.5, avoid=(0.5, 2.5, 0))
            return (sc,) + zoom_in(t, dur, (0.6, 2.4, -5.4), (0.3, 1.2, 1.4))
        if i == 0 and part == 1:            # dawn: spotless striped lawn, bags gone; Pearl strolls out, unbothered
            home(sc, t, mowed=True)
            noob(sc, (0.9 - 0.3 * u, 0.0, 1.4), 0.78, -0.2, walk=t * 5, swing=0.4, mood='smug', look=(0.3, 0.2), pose='shrug' if u > 0.4 else None,
                 **PEARL)
            vc.dog(sc, (-0.6, 0.0, 1.0), 0.6, 0.5, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, look=(0.5, 0.1))
            sparkle(sc, (2.6, 1.1, 2.9), t, 6, 0.4, 1.0)
            return (sc,) + cam((0.3, 1.9, -4.0), (0.4, 1.0, 1.6), t, dur, 0.15, 0.004, 50)
        if i == 1 and part == 0:            # night fog: far down the street, a hooded figure drags a trash can by lantern
            night_street2(sc, t, 12)
            x = 0.5 + 0.35 * t
            a = hooded(sc, (x, 0.12, BACK_Z), 0.92, -math.pi / 2 - 0.4, GRANNIES[1], walk=t * 4, swing=0.5, arm=0.1, arm2=0.9, hold=0.9)
            V(sc, (x - 0.9, 0.45, BACK_Z + 0.1), (0.5, 0.9, 0.5), '#6a6a72', 'ribs', R=rotm(0, 0, 0.35))
            lantern(sc, (a['hand1'][0], a['hand1'][1] - 0.25, a['hand1'][2]), t, 1.0, 1, 0.9)
            owl(sc, (-2.6, 3.25, -2.55), 0.45, t, 1)
            vc.cat(sc, (-1.2, 0.12, -1.9), 0.55, 0.6, fur='#ff9a3c', t=t, look=(0.8, 0.1))
            return (sc,) + cam((-0.3, 1.8, -3.2), (0.7, 1.3, 4.0), t, dur, 0.12, 0.004, 46)
        if i == 1 and part == 1:            # a man in pajamas sweeps a flashlight: just a rake leaning on the lamp post
            night_street2(sc, t, 14)
            p = dict(rperson(np.random.default_rng(15)), shirt='#9fc5e8', stripes='#ffffff', pants='#9fc5e8', jacket=None)
            a = noob(sc, (-0.3, 0.12, -1.9), 0.95, 0.5, mood='scared', arm=0.1, arm2=0.9, hold=0.9, look=(0.8, 0.1), **p)
            sweep = 0.6 * math.sin(t * 1.4)
            tgt = (0.9 + 0.5 * sweep, 0.6, -1.6)
            flashlight(sc, a['hand1'], tgt, 1.0, 0.22, 0.6)
            rake(sc, (1.05, 1.6, -2.3), 0.0, math.pi * 0.85)
            label(sc, (-0.3, 2.75, -1.9), 'hello?', 0.15, kind='bubble')
            return (sc,) + cam((0.1, 1.9, -5.0), (0.0, 1.4, -1.8), t, dur, 0.16, 0.004, 48)
        if i == 2 and part == 0:            # town hall: the last lawn mower, in a glass case. LAST MOWED: 1974
            town_hall(sc, t)
            rng = np.random.default_rng(21)
            for k, (x, z) in enumerate(((-3.4, 1.4), (-0.8, 1.6))):
                noob(sc, (x, 0.12, z), 0.78, 0.6 if x < -2 else -0.6, mood='shock', look=(0.5 if x < -2 else -0.5, -0.2),
                     pose='point' if k == 0 else None, **rperson(rng))
            vc.dog(sc, (-1.1, 0.12, 0.2), 0.55, -0.3, fur='#f2f2f2', t=t, look=(-0.6, 0.2))
            crowd(sc, t, 22, n=10, xr=(-7, 7), pets=0.4, near=3.0)
            return (sc,) + cam((-1.6, 1.9, -2.6), (-2.1, 1.0, 1.5), t, dur, 0.2, 0.004, 48)
        if i == 2 and part == 1:            # the mayor at his podium, very proud of the lawns. "leadership."
            town_hall(sc, t, case=True, podium=True)
            noob(sc, (1.8, 0.12, 2.55), 0.95, 0.0, mood='smug', talk=0.0, arm=0.1, look=(0.0, 0.2),
                 arm2=2.0 + 0.3 * math.sin(t * 5), **MAYOR)
            rng = np.random.default_rng(23)
            for k, x in enumerate((-0.4, 3.9)):
                noob(sc, (x, 0.12, 0.6), 0.82, math.pi + 0.4 * (1 if x < 1 else -1), mood='flat', pose='cheer' if k else None,
                     **rperson(rng))
            label(sc, (1.8, 3.45, 2.55), 'leadership.', 0.16, kind='bubble')
            return (sc,) + cam((1.3, 1.6, -2.4), (1.8, 2.2, 2.4), t, dur, 0.18, 0.004, 48)
        if i == 3 and part == 0:            # night: a glass of milk on our step; two eyes glint in the hedge
            home(sc, t, night=True, milk=1.0, chair=True)
            bl = 1.0 if (t * 0.7) % 1.0 > 0.12 else 0.1
            for sx in (-0.07, 0.07):
                sc.ell((1.0 + sx, 0.6, 2.7), (0.03, 0.03 * bl, 0.02), '#ffe066', yarn3d.EMIT)
            glow(sc, (0.65, 0.6, 2.95), 0.3, (1.0, 1.0, 0.9), 0.12)
            return (sc,) + cam((0.5, 0.85, 0.9), (0.85, 0.55, 2.85), t, dur, 0.22, 0.003, 46)
        if i == 3 and part == 1:            # dawn: empty glass. Gramps (robe) picks it up. "noted."
            home(sc, t, milk=0.0, mowed=True)
            a = noob(sc, (0.0, 0.4, 3.55), 0.95, 0.15, mood='smug', arm=0.1, arm2=1.0, hold=0.8, look=(0.4, -0.4), **GRAMPS_ROBE)
            h = a['hand1']; milk_glass(sc, (h[0], h[1] - 0.02, h[2] - 0.12), 0.0)
            label(sc, (0.0, 3.0, 3.55), 'noted.', 0.15, kind='bubble')
            vc.cat(sc, (-1.0, 0.4, 3.4), 0.5, 0.4, fur='#555555', t=t, look=(0.4, 0))
            return (sc,) + cam((0.4, 1.7, 0.2), (0.1, 1.5, 3.4), t, dur, 0.16, 0.004, 48)
        # ---------------- 4-7: Pearl, the bounty, the clues
        if i == 4 and part == 0:            # Pearl's podcast studio: mic, ON AIR, magnifier
            bedroom2(sc, t)
            a = noob(sc, (0.6, 0.0, 1.3), 0.82, 0.25, mood='smug', arm=0.1, arm2=1.0, hold=0.7, look=(0.2, 0.1), **PEARL)
            magnifier(sc, a['hand1'], 1.0)
            mic(sc, (0.95, 1.42, 1.62), 0.45)
            return (sc,) + cam((0.2, 1.8, -1.6), (0.6, 1.5, 1.4), t, dur, 0.2, 0.004, 48)
        if i == 4 and part == 1:            # the corkboard: every case UNSOLVED; Pearl shrugs
            bedroom2(sc, t)
            noob(sc, (-0.75, 0.0, 1.2), 0.82, 0.3, mood='flat', look=(0.4, 0), pose='shrug', **PEARL)
            return (sc,) + cam((-1.0, 1.7, -1.4), (-1.2, 1.7, 2.0), t, dur, 0.18, 0.004, 48)
        if i == 5 and part == 0:            # the mayor pins up a WANTED poster at town hall
            town_hall(sc, t, case=False, poster=(0.6, 1.8))
            wanted_poster(sc, 0.6, 1.8)
            noob(sc, (-0.95, 0.12, 1.5), 0.95, -0.4, mood='smug', arm=0.1, look=(0.6, 0.1), pose='point', **MAYOR)
            rng = np.random.default_rng(26)
            for k, x in enumerate((-2.6, 2.4)):
                noob(sc, (x, 0.12, 0.6), 0.82, 0.5 if x < 0 else -0.5, mood='shock', look=(0.5 if x < 0 else -0.5, 0.1), **rperson(rng))
            vc.dog(sc, (1.6, 0.12, 0.3), 0.55, -0.4, fur='#c98a4b', t=t, look=(-0.4, 0.3))
            crowd(sc, t, 27, n=8, xr=(-7, 7), pets=0.4, near=3.0)
            return (sc,) + cam((-0.2, 1.9, -3.6), (0.0, 1.5, 1.6), t, dur, 0.15, 0.005, 50)
        if i == 5 and part == 1:            # Pearl in front of the poster: shock -> smug, magnifier up
            town_hall(sc, t, case=False, poster=(0.6, 1.8))
            wanted_poster(sc, 0.6, 1.8)
            a = noob(sc, (-0.3, 0.12, 0.9), 0.82, 0.35, mood='shock' if u < 0.4 else 'smug', arm=0.1, arm2=1.1, hold=0.8,
                     look=(0.5, 0.1), **PEARL)
            magnifier(sc, a['hand1'], 1.0)
            return (sc,) + cam((-0.6, 1.6, -1.4), (0.0, 1.55, 1.2), t, dur, 0.2, 0.004, 46)
        if i == 6 and part == 0:            # Pearl locked in: crouched over the lawn with the magnifier; Gramps rocks, innocent
            home(sc, t, mowed=True)
            a = noob(sc, (0.4, -0.22, 0.4), 0.78, 0.4, mood='angry', arm=0.1, arm2=1.3, hold=0.9, look=(0.2, -0.6), **PEARL)
            magnifier(sc, a['hand1'], 1.0, 0.0)
            noob(sc, (-1.3, 0.4, 3.85), 0.95, 0.2, sit=True, mood='smile', arm=0.1, look=(0.6, -0.2), **GRAMPS)
            for k in range(4):
                slipper_print(sc, -0.6 + 0.45 * k, 0.2 + 0.5 * k, k)
            vc.dog(sc, (1.6, 0.0, 0.8), 0.6, -0.5, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, look=(-0.6, -0.2))
            return (sc,) + cam((0.1, 1.6, -2.6), (0.2, 0.9, 1.0), t, dur, 0.18, 0.004, 48)
        if i == 6 and part == 1:            # clues, close and low: slipper prints and peppermint wrappers
            home(sc, t, mowed=True)
            for k in range(4):
                slipper_print(sc, -0.6 + 0.4 * k, -0.2 + 0.45 * k, k)
            peppermint(sc, (0.15, 0.03, 0.1), 0, 1.3); peppermint(sc, (0.65, 0.03, 0.55), 1, 1.3)
            if t > wt_local(6, 4, off):
                sparkle(sc, (0.4, 0.15, 0.3), t, 6, 0.4, 0.7)
            a = noob(sc, (1.0, -0.25, 1.7), 0.78, -0.4, mood='shock', arm=0.1, arm2=1.2, hold=0.9, look=(-0.5, -0.6), **PEARL)
            magnifier(sc, a['hand1'], 1.0, 0.0)
            return (sc,) + cam((0.2, 1.3, -1.6), (0.5, 0.5, 0.8), t, dur, 0.2, 0.003, 46)
        if i == 7 and part == 0:            # behind the bakery: the raccoon on a trash can; Pearl points
            alley(sc, t)
            rbxcast.raccoon(sc, (0.6, 0.97, 1.1), 0.7, 0.2, t=t, look=(0.4, 0))
            noob(sc, (-0.5, 0.12, 0.2), 0.8, -0.6, mood='angry', look=(0.6, 0.1), pose='point', **PEARL)
            bird(sc, 3.0, 2.2, 1.3, t, 1)
            vc.cat(sc, (3.8, 1.2, 1.25), 0.5, -0.3, fur='#f4f1ec', t=t, look=(-0.6, 0))
            return (sc,) + cam((-0.2, 1.6, -3.4), (0.1, 1.1, 0.8), t, dur, 0.16, 0.005, 48)
        if i == 7 and part == 1:            # the raccoon, close: looks away. No alibi.
            alley(sc, t)
            look = (0.9 * ease(u * 2), 0.1)
            rbxcast.raccoon(sc, (0.6, 0.97, 1.1), 0.7, 0.2 - 0.6 * ease(u * 2), t=t, look=look)
            return (sc,) + cam((0.4, 1.5, -0.6), (0.6, 1.3, 1.1), t, dur, 0.15, 0.003, 46)
        # ---------------- 8-12: midnight stakeout, the hood, the reveal
        if i == 8:                          # midnight: half the town hiding behind our hedges, heads peeking out
            home(sc, t, night=True, leaves=30)
            hedge_heads(sc, t, 31, mayor=True)
            a = noob(sc, (-HEDGE_X - 0.6, 0.0, -1.45), 0.78, -0.6, mood='angry', arm=0.1, look=(0.6, 0), **PEARL)
            label(sc, (HEDGE_X + 0.75, 2.3, -0.3), 'did you hear that?', 0.15, kind='bubble')
            return (sc,) + swoop((1.0, 1.8, -2.4), (-1.0, 1.8, -2.4), (-3.3, 1.3, 1.0), (3.3, 1.3, 1.0), t, dur, 50, 0.004)
        if i == 9 and part == 0:            # fog. a lantern, deep in the yard by the porch
            home(sc, t, night=True, leaves=30, porch_lit=0.0)
            x = -1.4 + 0.8 * u
            a = hooded(sc, (x, 0.0, 3.0), 0.92, -math.pi / 2 - 0.3, GRAMPS, walk=t * 3, swing=0.4, arm=0.1, arm2=0.9, hold=0.9)
            lantern(sc, (a['hand-1'][0], a['hand-1'][1] - 0.25, a['hand-1'][2]), t, 1.0, 2, 0.9)
            return (sc,) + cam((-0.3, 1.2, -2.6), (-0.6, 1.0, 2.8), t, dur, 0.15, 0.003, 46)
        if i == 9 and part == 1:            # squeak. squeak. the hood rakes our lawn; Pearl peeks from the hedge
            home(sc, t, night=True, leaves=int(30 * (1 - u * 0.5)), porch_lit=0.0)
            sw_ = 0.35 * math.sin(t * 3)
            a = hooded(sc, (0.35, 0.0, 1.6), 0.92, 2.6, GRAMPS, arm=0.1, arm2=0.2, hold=1.0)
            rake(sc, a['hand1'], 0.0, 2.6, sweep=sw_)
            lantern(sc, (0.95, 0.15, 1.2), t, 1.0, 3, 0.9)
            leaf_piles(sc, 0, pile=(-0.1, 0.9))
            noob(sc, (-0.85, 0.0, 0.5), 0.78, -0.9, mood='scared', arm=0.1, look=(0.7, 0), **PEARL)
            return (sc,) + cam((-0.5, 1.4, -2.6), (-0.1, 1.0, 0.8), t, dur, 0.16, 0.003, 46)
        if i == 10 and part == 0:           # Pearl lunges and yanks the hood
            home(sc, t, night=True, porch_lit=0.0)
            k = ease(u * 1.6)
            a = hooded(sc, (0.8, 0.0, 1.8), 0.92, 2.6 - 1.2 * k, GRAMPS, hood_up=u < 0.62, arm=0.1, arm2=0.2, hold=1.0,
                       mood='shock' if u > 0.6 else 'flat')
            px = -2.0 + 1.9 * k
            noob(sc, (px, 0.0, 1.5), 0.78, -1.2, mood='angry', look=(0.6, 0.1), pose='lunge', **PEARL)
            lantern(sc, (1.4, 0.15, 1.4), t, 1.0, 3, 0.9)
            leaf_piles(sc, 0, pile=(0.2, 1.0))
            return (sc,) + cam((-0.3, 1.6, -2.6), (0.2, 1.1, 1.6), t, dur, 0.14, 0.006, 48)
        if i == 10 and part == 1:           # Chat, it was me: Gramps in lantern light, caught, glasses and all
            home(sc, t, night=True, porch_lit=0.0)
            a = hooded(sc, (0.4, 0.0, 1.8), 0.95, 0.0, GRAMPS, hood_up=False, mood='shock' if u < 0.35 else 'smile',
                       arm=0.1, arm2=0.2, hold=1.0, look=(0, 0.1))
            rake(sc, a['hand1'], 0.0, 0.0)
            lantern(sc, (1.2, 0.15, 1.3), t, 1.0, 3, 1.0)
            glow(sc, (0.4, 2.2, 1.6), 0.45, (1.0, 0.8, 0.5), 0.12)
            return (sc,) + cam((0.4, 2.1, -0.4), (0.4, 1.95, 1.8), t, dur, 0.18, 0.003, 44)
        if i == 11 and part == 0:           # behind him: forty grandparents in hoods with lanterns, rakes, brooms, a mower
            home(sc, t, night=True, porch_lit=0.4)
            hooded(sc, (0.4, 0.0, 1.6), 0.95, 0.2, GRAMPS, hood_up=False, mood='smile', arm=0.1, look=(0.3, 0))
            noob(sc, (-1.5, 0.0, 0.5), 0.78, -0.4, mood='shock', look=(0.8, 0.1), **PEARL)
            spots = ((-2.4, 2.6), (-1.1, 3.0), (1.9, 2.6), (2.9, 1.4), (-2.6, 1.2), (1.6, 0.4), (-0.4, 3.3))
            for k, (x, z) in enumerate(spots):
                g = GRANNIES[k % 5]
                yaw = 0.3 * math.sin(k * 1.7)
                a = hooded(sc, (x, 0.0, z), 0.88, yaw, g, hood_up=k % 3 != 0, mood='smile', arm=0.1, arm2=0.9, hold=0.9,
                           look=(-x * 0.2, 0))
                if k % 3 == 0:
                    lantern(sc, (a['hand1'][0], a['hand1'][1] - 0.25, a['hand1'][2]), t, 1.0, k, 0.8)
                elif k % 3 == 1:
                    rake(sc, a['hand1'], 0.0, yaw, sweep=0.3 * math.sin(t * 3 + k))
                else:
                    broom(sc, a['hand1'], yaw, sweep=0.3 * math.sin(t * 3 + k))
            for k, x in enumerate((-7.0, -5.6, 5.8, 7.2)):                                             # more down the street
                a = hooded(sc, (x, 0.12, -1.8), 0.85, 0.3 * (1 if x < 0 else -1), GRANNIES[(k + 2) % 5], arm=0.1, arm2=0.9, hold=0.9)
                lantern(sc, (a['hand1'][0], a['hand1'][1] - 0.25, a['hand1'][2]), t, 1.0, k + 5, 0.75)
            return (sc,) + swoop((0.0, 1.8, -3.6), (0.0, 3.4, -5.6), (0.0, 1.2, 1.6), (0.0, 1.0, 1.8), t, dur, 50, 0.004)
        if i == 11 and part == 1:           # every night: a granny sweeps the porch steps, another hauls the trash, one waves
            home(sc, t, night=True, porch_lit=1.0)
            a = hooded(sc, (-0.9, 0.4, 3.5), 0.88, 0.3, GRANNIES[0], hood_up=False, mood='smile', arm=0.1, arm2=0.2, hold=1.0, look=(0.3, 0))
            broom(sc, a['hand1'], 0.3, sweep=0.35 * math.sin(t * 4))
            hooded(sc, (1.6, 0.0, 2.6), 0.88, -0.5, GRANNIES[3], hood_up=False, mood='smile', pose='wave', look=(-0.4, 0.1))
            hooded(sc, (0.3, 0.0, 1.4), 0.88, 0.1, GRANNIES[2], mood='smile', arm=0.1, arm2=1.3, hold=0.9, look=(0.0, -0.2))
            sc.ell((0.38, 0.7, 1.05), (0.28, 0.06, 0.2), '#f4f1ea', SMOOTH)                              # folded laundry stack
            sc.ell((0.38, 0.8, 1.05), (0.26, 0.05, 0.19), '#9fc5e8', SMOOTH)
            lantern(sc, (-0.3, 0.55, 3.0), t, 1.0, 7, 0.8)
            return (sc,) + cam((0.2, 1.8, -1.8), (0.3, 1.4, 2.2), t, dur, 0.16, 0.004, 48)
        if i == 12 and part == 0:           # my knee squeaks: Gramps bends; Pearl stares at the knee
            home(sc, t, night=True, porch_lit=0.4)
            bend = 0.5 + 0.5 * math.sin(t * 5)
            hooded(sc, (0.5, -0.06 * bend, 1.6), 0.95, -0.35, GRAMPS, hood_up=False, mood='flat', arm=0.1, look=(-0.4, -0.2),
                   pose='shrug')
            noob(sc, (-0.9, 0.0, 1.2), 0.78, 0.5, mood='shock', look=(0.5, -0.6), **PEARL)
            lantern(sc, (1.3, 0.15, 1.2), t, 1.0, 3, 0.9)
            return (sc,) + cam((-0.2, 1.5, -1.9), (-0.2, 1.15, 1.4), t, dur, 0.18, 0.004, 46)
        if i == 12 and part == 1:           # the peppermints? mine. He pops one, winks: "shh."
            home(sc, t, night=True, porch_lit=0.4)
            a = hooded(sc, (0.4, 0.0, 1.6), 0.95, -0.2, GRAMPS, hood_up=False, mood='smug', arm=0.1, arm2=1.6 if u < 0.5 else 1.1,
                       hold=0.9, look=(-0.3, 0), lid=0.5 if u > 0.6 else 0.0)
            h = a['hand1']
            peppermint(sc, (h[0], h[1] + 0.08, h[2] - 0.1), 2, 0.9)
            lantern(sc, (1.3, 0.15, 1.2), t, 1.0, 3, 0.9)
            label(sc, (0.4, 2.95, 1.6), 'shh.', 0.16, kind='bubble')
            return (sc,) + cam((0.2, 2.0, -0.6), (0.35, 1.85, 1.6), t, dur, 0.2, 0.003, 44)
        # ---------------- 13-14: the mayor's flashlight; the choice
        if i == 13 and part == 0:           # the mayor shoves through the hedge with a huge flashlight
            home(sc, t, night=True, porch_lit=0.4)
            push = ease(u * 1.3)
            a = noob(sc, (HEDGE_X + 0.4 - 1.2 * push, 0.0, -1.45), 0.95, 1.0, mood='angry', arm=0.1, arm2=1.1, hold=0.9, look=(-0.4, 0.1), **MAYOR)
            flashlight(sc, a['hand1'], (0.0, 0.5, 1.6), 1.0, 0.3, 0.8)
            for k in range(6):
                sc.ell((HEDGE_X - 0.5 + 0.1 * math.sin(k), 0.6 + 0.2 * k, -1.05 + 0.05 * k), (0.1, 0.02, 0.07), '#3f7f36', SMOOTH,
                       R=rotm(t * 3 + k, 0.5, 0))
            return (sc,) + cam((1.0, 0.8, -3.6), (2.3, 1.7, -1.2), t, dur, 0.15, 0.006, 48)
        if i == 13 and part == 1:           # the beam sweeps the lawn; the grandparents drop behind the porch rail; Gramps frozen
            home(sc, t, night=True, porch_lit=0.4)
            sweep = -1.8 + 2.6 * ease(u)
            tgt = (sweep, 0.3, 1.8)
            beam(sc, (HEDGE_X + 0.2, 1.4, 0.6), tgt, 0.06, 0.8, 0.3)
            glow(sc, tgt, 0.7, (1.0, 0.95, 0.8), 0.2)
            for k, x in enumerate((-1.2, 1.4, 2.4)):
                g = GRANNIES[k + 1]
                hooded(sc, (x, 0.4 - 0.9 * ease(u * 2 - 0.2 * k), 3.6), 0.88, 0.0, g, mood='scared', arm=0.1)
            V(sc, (0, 0.65, 3.0), (4.2, 0.5, 0.08), '#f4f2ec', 'plank')                                   # porch rail
            hooded(sc, (0.9, 0.0, 1.9), 0.95, -0.3, GRAMPS, hood_up=False, mood='scared', arm=0.1, look=(0.6, 0))
            return (sc,) + cam((0.0, 1.9, -3.4), (0.4, 1.1, 2.0), t, dur, 0.12, 0.004, 50)
        if i == 14 and part == 0:           # Pearl steps into the light, in front of Gramps
            home(sc, t, night=True, porch_lit=0.4)
            px = -1.3 + 1.6 * ease(u * 1.4)
            noob(sc, (px, 0.0, 1.3), 0.78, -0.2, walk=t * 6, swing=0.6 * (1 - ease(u * 1.4)), mood='flat', look=(0.6, 0.1), **PEARL)
            beam(sc, (HEDGE_X + 0.2, 1.4, 0.6), (0.3, 0.8, 1.3), 0.06, 0.7, 0.3)
            glow(sc, (0.3, 1.0, 1.25), 0.6, (1.0, 0.95, 0.8), 0.2)
            hooded(sc, (0.9, 0.0, 2.4), 0.95, -0.3, GRAMPS, hood_up=False, mood='scared', arm=0.1, look=(-0.5, 0))
            return (sc,) + cam((-0.6, 1.6, -2.4), (0.3, 1.1, 1.6), t, dur, 0.15, 0.004, 48)
        if i == 14 and part == 1:           # PEAK: "It was the raccoon." close on Pearl in the beam (held beat), Gramps behind
            home(sc, t, night=True, porch_lit=0.4)
            a = noob(sc, (0.3, 0.0, 1.3), 0.78, -0.25, mood='flat' if t < 1.5 else 'smile', talk=speak(t), arm=0.1, look=(0.6, 0.15), **PEARL)
            beam(sc, (HEDGE_X + 0.2, 1.4, 0.6), (0.3, 1.0, 1.3), 0.06, 0.6, 0.28)
            glow(sc, (0.3, 1.5, 1.2), 0.5, (1.0, 0.95, 0.8), 0.18)
            hooded(sc, (1.2, 0.0, 2.6), 0.95, -0.3, GRAMPS, hood_up=False, mood='smile' if t > 1.2 else 'scared', arm=0.1, look=(-0.5, -0.1))
            return (sc,) + cam((0.0, 1.55, -0.9), (0.5, 1.4, 1.6), t, dur, 0.25, 0.002, 46)
        # ---------------- 15-16: the change, the button
        if i == 15 and part == 0:           # next day: CASE CLOSED poster, Pearl takes the L (shrug), townsfolk
            town_hall(sc, t, case=False, poster=(0.6, 1.8))
            wanted_poster(sc, 0.6, 1.8, closed=True)
            noob(sc, (-0.6, 0.12, 0.9), 0.82, 0.3, mood='flat', look=(0.3, 0), pose='shrug', **PEARL)
            noob(sc, (2.1, 0.12, 1.2), 0.95, -0.5, mood='smug', look=(-0.6, 0), arm=0.1, **MAYOR)
            label(sc, (2.1, 3.0, 1.2), 'case closed', 0.15, kind='bubble')
            crowd(sc, t, 41, n=8, xr=(-7, 7), pets=0.5, near=3.0)
            return (sc,) + cam((0.4, 1.8, -2.8), (0.6, 1.5, 1.3), t, dur, 0.16, 0.004, 48)
        if i == 15 and part == 1:           # she works nights now: tiny hood, raking beside Gramps in the fog
            home(sc, t, night=True, porch_lit=0.6, leaves=12)
            a = hooded(sc, (-0.5, 0.0, 1.4), 0.78, 0.25, PEARL, mood='smile', arm=0.1, arm2=0.2, hold=1.0, look=(0.5, 0))
            rake(sc, a['hand1'], -0.1, 0.25, L=1.2, sweep=0.3 * math.sin(t * 3.4))
            b2 = hooded(sc, (0.9, 0.0, 1.6), 0.95, -0.2, GRAMPS, mood='smile', arm=0.1, arm2=0.2, hold=1.0, look=(-0.5, 0))
            rake(sc, b2['hand1'], 0.0, -0.2, sweep=0.3 * math.sin(t * 3 + 1))
            lantern(sc, (0.2, 0.15, 1.0), t, 1.0, 4, 0.9)
            leaf_piles(sc, 0, pile=(1.8, 2.4))
            return (sc,) + cam((0.2, 1.7, -2.2), (0.2, 1.1, 1.5), t, dur, 0.15, 0.004, 48)
        if i == 16 and part == 0:           # dawn: the two of them on the porch steps, mugs; a full glass of milk on the step
            home(sc, t, milk=1.0, mowed=True)
            noob(sc, (-0.55, 0.28, 2.75), 0.78, 0.25, sit=True, mood='smile', arm=0.1, look=(0.6, 0.1), lid=0.3, **PEARL)
            noob(sc, (0.25, 0.4, 3.05), 0.95, -0.2, sit=True, mood='smile', arm=0.1, look=(-0.5, 0), **GRAMPS)
            return (sc,) + cam((-0.2, 1.6, -0.4), (-0.15, 1.4, 2.9), t, dur, 0.15, 0.003, 48)
        if i == 16 and part == 1:           # that's the raccoon: slurping the milk, then a look at the camera
            home(sc, t, milk=max(0.0, 1.0 - u * 1.2), mowed=True)
            look = (0.0, -0.6) if u < 0.55 else (0.0, 0.2)
            rbxcast.raccoon(sc, (1.05, 0.4, 2.85), 0.55, 0.9 if u < 0.55 else 0.0, t=t, look=look)
            noob(sc, (-0.5, 0.28, 2.8), 0.78, 0.4, sit=True, mood='smile', arm=0.1, look=(0.8, -0.2), **PEARL)
            noob(sc, (0.15, 0.4, 3.0), 0.95, 0.3, sit=True, mood='smug', arm=0.1, look=(0.8, -0.2), **GRAMPS)
            return (sc,) + cam((0.55, 0.95, 1.3), (0.95, 0.7, 2.85), t, dur, 0.18, 0.003, 46)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (5, 1): [('$500', 0.72, 0.26, 0.1, 9, (0.3, 0.95, 0.5), 170, 0.1)],
    (6, 0): [('LOCKED IN', 0.5, 0.22, 0.1, 9, (1.0, 0.85, 0.3), 120, -0.06)],
    (7, 1): [('NO ALIBI', 0.5, 0.22, 0.4, 9, (1.0, 0.4, 0.4), 120, 0.06)],
    (10, 1): [('!!', 0.76, 0.27, 0.15, 9, (1.0, 0.85, 0.3), 200, 0.12)],
    (12, 0): [('SQUEAK', 0.32, 0.5, 0.15, 9, (1.0, 1.0, 1.0), 110, -0.12)],
    (15, 0): [('L', 0.74, 0.28, 0.4, 9, (1.0, 0.3, 0.3), 260, 0.12)],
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
    """soft additive halos (lamps, phones) and flashlight cones."""
    th = 2 * math.tan(math.radians(fov) / 2)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for p0, p1, r0, r1, a in getattr(sc, 'beams', []):
        x0, y0, z0 = project(p0, c, g, fov)
        x1, y1, z1 = project(p1, c, g, fov)
        if z0 < 0.15 or z1 < 0.15:
            continue
        R0, R1 = r0 / (z0 * th) * H, min(r1 / (z1 * th) * H, W * 0.35)
        dx, dy = x1 - x0, y1 - y0
        L_ = math.hypot(dx, dy) + 1e-6
        nx, ny = -dy / L_, dx / L_
        gr = cairo.LinearGradient(x0, y0, x1, y1)
        gr.add_color_stop_rgba(0, 1.0, 0.95, 0.8, a); gr.add_color_stop_rgba(1, 1.0, 0.95, 0.8, a * 0.25)
        ctx.set_source(gr)
        ctx.move_to(x0 + nx * R0, y0 + ny * R0); ctx.line_to(x1 + nx * R1, y1 + ny * R1)
        ctx.line_to(x1 - nx * R1, y1 - ny * R1); ctx.line_to(x0 - nx * R0, y0 - ny * R0); ctx.close_path(); ctx.fill()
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


def draw_fog(ctx, a, t):
    """SPOOKY: low drifting fog banks over the lower part of the frame (a = 0..1)."""
    if a <= 0:
        return
    ctx.save()
    gr = cairo.LinearGradient(0, H * 0.42, 0, H)
    gr.add_color_stop_rgba(0, 0.72, 0.78, 0.95, 0.0); gr.add_color_stop_rgba(0.5, 0.72, 0.78, 0.95, 0.22 * a)
    gr.add_color_stop_rgba(1, 0.72, 0.78, 0.95, 0.42 * a)
    ctx.set_source(gr); ctx.rectangle(0, 0, W, H); ctx.fill()
    rng = np.random.default_rng(11)
    for k in range(9):
        y = H * rng.uniform(0.5, 0.95)
        rx, ry = W * rng.uniform(0.35, 0.6), H * rng.uniform(0.035, 0.06)
        x = (rng.uniform(0, 1) * (W + 2 * rx) + t * W * rng.uniform(0.03, 0.08) * (1 if k % 2 else -1)) % (W + 2 * rx) - rx
        ctx.save(); ctx.translate(x, y); ctx.scale(rx, ry)
        rg = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        rg.add_color_stop_rgba(0, 0.8, 0.85, 0.98, 0.3 * a); rg.add_color_stop_rgba(1, 0.8, 0.85, 0.98, 0)
        ctx.set_source(rg); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.fill(); ctx.restore()
    ctx.restore()


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        draw_fog(ctx, getattr(sc, 'fog', 0.0), t + off + i * 2.3)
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



def music(total, swell_at, spooky_at=None, bpm=80):
    """SPOOKY version of the template's original hip-hop beat: C minor, 80 bpm. A light beat for the town montage,
    then (from spooky_at, the midnight rink) the claps drop out: a low 808 pulse, sparse ticking hats and slow minor keys.
    At the peak (swell_at, she skates with her shadow) it swells gently (x1.25) into warm chords with the plucky hook."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81
    minor = [(8, [0, 4, 7, 11]), (5, [0, 3, 7, 10]), (3, [0, 4, 7, 11]), (7, [0, 3, 7, 10])]
    warm = [(8, [0, 4, 7, 11]), (10, [0, 4, 7, 9]), (3, [0, 4, 7, 11]), (0, [0, 3, 7, 10])]
    hook = [12, 15, 19, 17, 15, 12, 10, 12]
    spooky_at = swell_at if spooky_at is None else spooky_at
    def put(x, t, g=1.0):
        a = int(t * SR)
        if a < len(out):
            out[a:a + len(x)] += x[:len(out) - a] * g
    def sw(k):
        return k * s16 + (0.28 * s16 if k % 2 else 0.0)
    t0, b = 0.0, 0
    while t0 < total:
        late = t0 >= swell_at - 0.05
        spooky = (t0 >= spooky_at - 0.05) and not late
        g = 1.25 if late else 1.0
        rt, ch = (warm if late else minor)[b % 4]
        f_root = root * 2 ** ((rt - 12) / 12)
        if spooky:
            put(_kick(0.32), t0, 0.8)
            put(_bass808(f_root, beat * 3.2, 0.2), t0)
            put(_bass808(f_root, beat * 1.5, 0.12), t0 + 2.5 * beat)
            for k in (2, 6, 10, 14):
                put(_hat(0.016, 0.02, seed=k), t0 + sw(k))
            for n_ in ch[:3]:
                put(_keys(root * 2 ** ((rt + n_ - 12) / 12), bar * 0.98, 0.04), t0 + 0.02)
            put(pluck(root * 2 ** ((ch[1] + rt + 12) / 12), beat * 1.5, 0.018), t0 + 3 * beat)
        else:
            for k in (0, 7, 10):
                put(_kick(0.5), t0 + k * s16, 0.8 * g)
            if not late:
                for k in (4, 12):
                    put(_clap(0.12, seed=b + k), t0 + k * s16, g)
            for k in range(16):
                if k % 2 == 0 or k in (11, 15):
                    put(_hat(0.04 if k % 4 == 0 else 0.028, seed=k), t0 + sw(k), g)
            if b % 2 == 1 and not late:
                for j in range(6):
                    put(_hat(0.02 + 0.004 * j, 0.012, seed=40 + j), t0 + 14 * s16 + j * s16 / 3, g)
            put(_bass808(f_root, beat * 1.7, 0.18), t0, g)
            put(_bass808(f_root * 1.5, beat * 0.9, 0.14, glide_from=f_root), t0 + 10 * s16, g)
            for n_ in ch:
                put(_keys(root * 2 ** ((rt + n_) / 12), bar * 0.95, 0.032), t0 + 0.02, g)
            if b % 2 == 1 or late:
                for k, n_ in enumerate(hook):
                    put(pluck(root * 2 ** (n_ / 12), s16 * 1.8, 0.032), t0 + sw(2 * k), g)
        t0 += bar; b += 1
    out = out[:int(SR * total)]
    fade = np.minimum(1, (len(out) - np.arange(len(out))) / (SR * 1.0)) * np.minimum(1, np.arange(len(out)) / (SR * 0.05))
    out = out * fade
    return (out / max(1e-6, np.abs(out).max()) * 0.22).astype(np.float32)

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
        a = music(total, sum(D[:14]) + shot_off(14, 1) + 1.2, spooky_at=sum(D[:8])) * 0.9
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