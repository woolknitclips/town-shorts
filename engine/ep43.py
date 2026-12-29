# STORY SPINE (episode 039, mood: EXCITING) -- category: SCALE (every sneeze doubles whatever you're looking at)
# RULE: in this town, every time you sneeze, whatever you're looking at doubles in size. Ripples: the mayor sneezed at
#   his own portrait, so town hall is mostly forehead now; snowmen double when people catch colds; the bank has a
#   NO LOOKING sign; a goldfish is bigger than its bowl.
# HERO: Rafi, 15, the narrator's grandson, sneezes on command (pepper shaker in his hoodie pocket) and aura-farms
#   doubled stuff for chat. WANT: ten million viewers. FLAW: he sees everything through his phone - he forgot his
#   little brother Teo's 7th birthday because he was filming a waffle.
# OTHER SIDE: Teo, 7, still saved his birthday cupcake (one candle) for Rafi; the town just wants Snow Day.
# STAKES: Teo and the fair at the bottom of Sled Hill; for Rafi, his biggest live stream ever (nine million watching).
# EXCITING: Snow Day; a clip-sneeze at a snowball, the pepper lid falls off, the snowball doubles and doubles, rolls down
#   Sled Hill toward the Snow Day Fair; everyone who sees it sneezes (cold season) -> bigger; Rafi chases it on a sled.
# THE TURN (10-11): his fix (sneeze at a fence so it blocks the ball) backfires - it eats the fence; at the bottom stands
#   Teo, alone at a table, with the cupcake he saved for Rafi.
# THE CHOICE (12-13): Rafi drops the phone - the live stream and his ten million gone - and looks at the tiny candle
#   with his own eyes (not through a screen) and sneezes: the candle doubles until it's a tower; the snowball melts.
# CHANGE (15): Teo holds the camera now; Rafi's hands are free.
# PLANTS: (1) the pepper shaker (2, 6) -> the lid (6) and "one sneeze left" (15); (2) Teo's birthday cupcake with one
#   candle (4) -> the candle saves the fair (13) and the button wish (15). (3) the bank's NO LOOKING sign (1) -> the
#   candle is taller than the bank (14).
# THEME (never said): the small things are the ones worth looking at with your own eyes.
# SETUP/JOKE: 0 S (hook), 1 J (forehead), 2 S, 3 J (aura farming, goldfish), 4 J (waffle), 5 S, 6 J (pepper lid),
#   7 S/J (chat, bus-sized), 8 J (bigger), 9 S (stakes), 10 J (it ate the fence), 11 S (turn), 12 CHOICE, 13 CHOICE +
#   held beat, 14 J (puddle), 15 J button (one sneeze left).
# TRENDS (Dec 2026 search): "aura farming", "chat" asides.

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

OUT = 'ep43'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ["In this town, every time you sneeze, whatever you're looking at doubles.",
         "The mayor sneezed at his portrait. Town hall is mostly forehead.",
         "My grandson Rafi sneezes on command.",
         "He aura farms for chat. One confused goldfish.",
         "He forgot Teo's birthday. He was filming a waffle.",
         "Snow Day. Rafi sneezed at a snowball for the clip.",
         "Then the pepper lid came off.",
         "Chat, it got bus-sized. Rolling for the fair.",
         "Everyone who saw it sneezed. Bigger.",
         "Rafi chased it, live. Nine million watching.",
         "He sneezed at a fence to stop it. It ate the fence.",
         "At the bottom: Teo, with a cupcake saved for Rafi.",
         "Rafi dropped the phone. Ten million, gone.",
         "He looked at that tiny candle with his own eyes. And sneezed.",
         "The candle's taller than the bank. The snowball? Puddle.",
         "Teo wished for a bigger cupcake. Rafi had one sneeze left."]
N = len(LINES)
SPLIT = {0: 6, 1: 5, 2: 2, 3: 4, 4: 3, 5: 4, 7: 3, 8: 4, 9: 3, 10: 7, 11: 3, 12: 3, 13: 9, 14: 5, 15: 5}



def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {13: 0.9}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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



# ---------------------------------------------------------------- episode 039: winter look (snow on the island)
SNOW = '#e3eaf3'
_orig_island = island


def snow_island(sc, G=None):
    _orig_island(sc, SNOW)


import blocks as _blocks
_blocks.island = snow_island
island = snow_island


class Glow(list):
    pass


def mark_glow(sc):
    for k, p in enumerate(sc.p):
        if p[1] == yarn3d.EMIT and not isinstance(p[2], Glow):
            sc.p[k] = (p[0], p[1], Glow(p[2])) + tuple(p[3:])


def glow(sc, p, r=0.4, col=(1.0, 0.85, 0.5), a=0.5):
    if not hasattr(sc, 'glows'):
        sc.glows = []
    sc.glows.append((tuple(p), r, col, a))


VS = vc.VOX_SCALE


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def pop_scale(t, t0, a=1.0, b=2.0, d=0.22):
    """value that jumps a -> b at t0 with a little overshoot (the 'doubling' pop)."""
    if t < t0:
        return a
    k = min(1.0, (t - t0) / d)
    o = 1 + 0.18 * math.sin(k * math.pi) if k < 1 else 1.0
    return (a + (b - a) * ease(k)) * o


# ---------------------------------------------------------------- cast
RAFI = dict(skin='#c98a5c', shirt='#e8322b', jacket='#2a2a30', pants='#2b3f5c', hat='hair', hair='#1a1410')
TEO = dict(skin='#c98a5c', shirt='#ffd23f', jacket='#2f7fd6', pants='#2b3f5c', hat='beanie', hatcol='#ff8c1a', hair='#1a1410')
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22', hair='#9a9a9a')
DALE = dict(skin='#e2a873', shirt='#2ecc71', jacket='#5a3d2b', pants='#3a3a3a', hat='beanie', hatcol='#e8322b', hair='#6b4226')
TS = 0.68          # Teo's size


def sneeze_kw(t, t0, base='flat'):
    """kwargs for a sneeze: wind-up (eyes squint, mouth open, rising), the sneeze (eyes shut, snap), then recover."""
    if t < t0 - 0.45:
        return dict(mood=base, lid=0.0, talk=0.0)
    if t < t0:
        k = (t - (t0 - 0.45)) / 0.45
        return dict(mood='shock', lid=0.3 + 0.5 * k, talk=0.3 + 0.5 * k, jump=0.05 * k)
    if t < t0 + 0.3:
        return dict(mood='flat', lid=1.0, talk=0.9, jump=0.0)
    return dict(mood=base, lid=0.15, talk=0.0)


def puff(sc, p, d, t, t0, s=1.0):
    """small white sneeze cloud bursting forward (direction d) for 0.5 s after t0."""
    if not (t0 <= t < t0 + 0.55):
        return
    k = (t - t0) / 0.55
    d = np.array(d, float); d /= np.linalg.norm(d) + 1e-9
    for j in range(7):
        a = j * 2.4
        q = np.array(p, float) + d * (0.15 + 0.55 * k) * s + np.array([0.08 * math.cos(a), 0.08 * math.sin(a), 0.05 * math.sin(a * 1.3)]) * k * 2 * s
        r = (0.05 + 0.06 * k) * s * (1 - 0.6 * k)
        sc.ell(tuple(q), (r, r, r), '#ffffff', SMOOTH)


def pepper(sc, p, s=1.0, lid=True, tilt=0.0):
    R = rotm(0, 0, tilt)
    sc.cyl(p, 0.055 * s, 0.09 * s, '#f4f2ec', SMOOTH, round_=0.02 * s, R=R)
    sc.cyl(tuple(np.array(p) + R @ np.array([0, 0.03 * s, 0])), 0.057 * s, 0.02 * s, '#3a3a3a', SMOOTH, round_=0.005, R=R)
    if lid:
        sc.cyl(tuple(np.array(p) + R @ np.array([0, 0.11 * s, 0])), 0.05 * s, 0.025 * s, '#b0b0b8', SMOOTH, round_=0.01 * s, R=R)


def pepper_cloud(sc, p, t, n=14, r=0.5, k=1.0):
    rng = np.random.default_rng(4)
    for j in range(n):
        a, b, sp = rng.uniform(0, 6.3), rng.uniform(0, 1), rng.uniform(0.5, 1.2)
        rr = r * ((t * sp + b) % 1.0)
        q = (p[0] + rr * math.cos(a), p[1] + 0.2 * rr + 0.1 * math.sin(t * 3 + j), p[2] + rr * math.sin(a) * 0.6)
        sc.ell(q, (0.018 * k, 0.018 * k, 0.018 * k), '#4a4038', SMOOTH)


def snowman(sc, p, s=1.0, t=0.0):
    x, y, z = p
    sc.sph((x, y + 0.28 * s, z), 0.3 * s, '#f6f9fc', SMOOTH)
    sc.sph((x, y + 0.68 * s, z), 0.22 * s, '#f6f9fc', SMOOTH)
    sc.sph((x, y + 0.98 * s, z), 0.16 * s, '#f6f9fc', SMOOTH)
    for sx in (-0.05, 0.05):
        sc.sph((x + sx * s, y + 1.02 * s, z - 0.14 * s), 0.022 * s, '#1c1c22', SMOOTH)
    sc.cap((x, y + 0.98 * s, z - 0.14 * s), (x, y + 0.96 * s, z - 0.3 * s), 0.025 * s, '#ff8c1a', r2=0.006 * s)
    sc.box((x, y + 0.86 * s, z), (0.2 * s, 0.035 * s, 0.17 * s), '#e8322b', SMOOTH, round_=0.02 * s)       # scarf
    for sy in (0.6, 0.72):
        sc.sph((x, y + sy * s, z - 0.21 * s), 0.02 * s, '#1c1c22', SMOOTH)


def snowball(sc, p, r, t, roll=0.0, slats=0, table=False):
    """the snowball: a big lumpy white ball with packed-snow dents that roll with it; slats = fence slats it ate."""
    x, y, z = p
    sc.sph((x, y, z), r, '#f4f8fc', SMOOTH)
    rng = np.random.default_rng(9)
    for j in range(10):
        a, b = rng.uniform(0, 6.3), rng.uniform(-1.2, 1.2)
        aa = a + roll
        q = (x + 0.92 * r * math.cos(b) * math.sin(aa) * 0.35, y + 0.92 * r * math.cos(b) * math.cos(aa), z + 0.92 * r * math.sin(b) * 0.3)
        q = (x + 0.95 * r * math.sin(b) * 0.9, y + 0.95 * r * math.cos(aa) * math.cos(b * 0.5), z - 0.95 * r * math.sin(aa) * math.cos(b * 0.5))
        rr = r * rng.uniform(0.16, 0.28)
        sc.ell(q, (rr, rr * 0.8, rr), '#dfe8f2', SMOOTH)
    for j in range(slats):
        aa = roll + j * 0.9
        b = (j - slats / 2) * 0.35
        c = np.array([x + r * 0.85 * math.sin(b), y + r * 0.85 * math.cos(aa), z - r * 0.85 * math.sin(aa)])
        dirv = np.array([0.2 * math.sin(b), math.cos(aa), -math.sin(aa)])
        sc.box(tuple(c + dirv * 0.25), (0.06, 0.32, 0.03), '#f4f2ec', SMOOTH, round_=0.01,
               R=rotm(0, -aa, 0.2 * b))
    if table:
        aa = roll + 2.2
        c = (x - r * 0.4, y + r * 0.9 * math.cos(aa), z - r * 0.9 * math.sin(aa))
        sc.box(c, (0.4, 0.04, 0.25), '#c94d4d', SMOOTH, round_=0.01, R=rotm(0.4, -aa, 0.3))


def cupcake(sc, p, s=1.0, candle=1.0, flame=True, t=0.0):
    """pink-frosted cupcake with one striped candle; candle = candle size multiplier (the doubling)."""
    x, y, z = p
    sc.cyl((x, y + 0.06 * s, z), 0.08 * s, 0.06 * s, '#7fd3e6', SMOOTH, round_=0.01 * s)              # paper cup
    sc.ell((x, y + 0.14 * s, z), (0.095 * s, 0.07 * s, 0.095 * s), '#ff8fd1', SMOOTH)                    # frosting
    sc.ell((x, y + 0.19 * s, z), (0.05 * s, 0.04 * s, 0.05 * s), '#ffb8e4', SMOOTH)
    for j in range(5):
        a = j * 1.25
        sc.ell((x + 0.06 * s * math.cos(a), y + 0.17 * s, z + 0.06 * s * math.sin(a)), (0.012 * s, 0.006 * s, 0.006 * s),
               ['#ffd23f', '#2f7fd6', '#2ecc71'][j % 3], SMOOTH, R=rotm(a, 0, 0))
    cs = s * candle
    h = 0.09 * cs
    yb = y + 0.2 * s
    sc.cyl((x, yb + h, z), 0.012 * cs, h, '#f4f4f8', SMOOTH, round_=0.004 * cs)
    for j in range(3):
        sc.cyl((x, yb + h * (0.4 + 0.6 * j), z), 0.0125 * cs, 0.012 * cs, '#e8322b', SMOOTH, round_=0.003 * cs)
    if flame:
        fy = yb + 2 * h + 0.03 * cs
        fl = 1 + 0.12 * math.sin(t * 19)
        sc.ell((x, fy, z), (0.018 * cs, 0.034 * cs * fl, 0.018 * cs), '#ffb02e', yarn3d.EMIT)
        sc.ell((x, fy - 0.006 * cs, z - 0.004 * cs), (0.01 * cs, 0.018 * cs * fl, 0.01 * cs), '#fff6c8', yarn3d.EMIT)
        glow(sc, (x, fy, z), 0.09 * cs, (1.0, 0.7, 0.3), 0.45)
    return yb + 2 * h + 0.03 * cs


def party_hat(sc, top, s=1.0):
    x, y, z = top
    for j in range(5):
        r = (0.13 - 0.025 * j) * s
        sc.cyl((x, y - 0.42 * s + 0.07 * j * s, z), r, 0.035 * s, ['#ff8fd1', '#ffd23f'][j % 2], SMOOTH, round_=0.01 * s)
    sc.sph((x, y - 0.42 * s + 0.38 * s, z), 0.035 * s, '#ffffff', SMOOTH)


def phone_screen(sc, h, txt=None, s=1.6, yaw=0.0, up=0.12, fwd=-0.12):
    p = (h[0], h[1] + up, h[2] + fwd)
    phone(sc, p, yaw, s, 0.9)
    if txt:
        label(sc, (p[0], p[1] + 0.03 * s, p[2] - 0.03), txt, 0.035 * s, (1.0, 0.25, 0.25))
    return p


def sled(sc, x, y, z, yaw=0.0, col='#e8322b', pitch=0.0):
    sc.push((x, y, z), rotm(yaw, pitch, 0), 1.0)
    V(sc, (0, 0.09, 0), (0.62, 0.07, 1.3), col, 'plank')
    V(sc, (0, 0.2, -0.68), (0.62, 0.22, 0.08), col, 'plank', R=rotm(0, 0.5, 0))
    for sx in (-0.27, 0.27):
        V(sc, (sx, 0.03, 0.0), (0.05, 0.05, 1.35), '#b0b0b8', 'metal')
    sc.pop()


def flag_banner(sc, x0, x1, y, z, text, col='#2f7fd6'):
    for x in (x0, x1):
        V(sc, (x, y / 2, z), (0.1, y, 0.1), '#6b4226', 'plank')
    V(sc, ((x0 + x1) / 2, y - 0.3, z), (x1 - x0, 0.55, 0.04), col, 'clean')
    label(sc, ((x0 + x1) / 2, y - 0.3, z - 0.05), text, 0.38, (1, 1, 1))


# ---------------------------------------------------------------- the hill, the fair, the bank
HX, HY, HZ, HRX, HRY, HRZ = 0.0, -2.0, 9.0, 17.0, 6.2, 10.5


def hill_y(x, z):
    q = 1 - ((x - HX) / HRX) ** 2 - ((z - HZ) / HRZ) ** 2
    return max(0.0, HY + HRY * math.sqrt(max(0.0, q)))


TOP_Z = 7.6


def sb_path(k):
    """snowball centre on its run (k 0 = hilltop, 1 = the fair) for radius r: returns (x, z)."""
    z = TOP_Z - 0.3 + (-2.3 - TOP_Z + 0.3) * k
    x = 0.4 - 0.5 * k
    return x, z


def sb_at(k, r, t, slats=0, table=False, sc=None):
    x, z = sb_path(k)
    y = hill_y(x, z) + r * 0.92
    snowball(sc, (x, y, z), r, t, roll=k * 14.0 + t * 2.0, slats=slats, table=table)
    return (x, y, z)


def bank(sc, x, z, face=1):
    """small stone bank (front faces +z, toward the hill) with columns and a NO LOOKING sign."""
    zf = z + 1.0 * face
    V(sc, (x, 1.7, z), (3.2, 3.4, 2.0), '#e9e2d0', 'brick', '#dcd3bd')
    V(sc, (x, 3.55, z), (3.5, 0.3, 2.3), '#d8cfb8', 'clean')
    for j in range(3):
        V(sc, (x, 3.85 + 0.18 * j, z), (2.8 - 0.8 * j, 0.18, 1.6), '#d8cfb8', 'clean')
    for cx in (-1.1, -0.4, 0.4, 1.1):
        sc.cyl((x + cx, 1.6, zf + 0.15 * face), 0.13, 1.5, '#f6f2e6', SMOOTH, round_=0.02)
    label(sc, (x, 3.55, zf + 0.2 * face), 'BANK', 0.32, (0.35, 0.28, 0.15))
    V(sc, (x, 0.9, zf + 0.02 * face), (0.7, 1.4, 0.04), '#6b4226', 'plank')
    signboard(sc, (x + 1.25, 0.9, zf + 0.5 * face), 0.42, 0.2, '#c0392b', 'NO LOOKING', (1, 1, 1), 0.11, z_off=0.035 * face)


def cocoa_stand(sc, x, z):
    """booth facing +z (toward the hill): counter, striped awning, COCOA sign, steaming mugs."""
    V(sc, (x, 0.5, z), (1.8, 1.0, 0.7), '#8a5a33', 'plank')
    V(sc, (x, 1.03, z), (1.9, 0.06, 0.8), '#f4f1ea', 'clean')
    for sx in (-0.85, 0.85):
        V(sc, (x + sx, 1.4, z - 0.3), (0.08, 2.8, 0.08), '#f4f1ea', 'clean')
    for j in range(6):
        V(sc, (x - 0.82 + j * 0.33, 2.75, z + 0.0), (0.33, 0.12, 1.1), ['#e8322b', '#f4f1ea'][j % 2], 'clean',
          R=rotm(0, -0.25, 0))
    signboard(sc, (x, 2.3, z - 0.28), 0.6, 0.18, '#5a3d2b', 'COCOA', (1, 0.95, 0.85), 0.2, z_off=0.035)
    for j in range(3):
        sc.cyl((x - 0.5 + 0.5 * j, 1.13, z + 0.1), 0.06, 0.07, ['#ffffff', '#2f7fd6', '#ff8fd1'][j], SMOOTH, round_=0.01)


def bake_table(sc, x, z, sign=True):
    V(sc, (x, 0.45, z), (1.6, 0.06, 0.7), '#c94d4d', 'stripe', '#f4f1ea')
    for sx in (-0.7, 0.7):
        V(sc, (x + sx, 0.22, z), (0.06, 0.44, 0.06), '#6b4226')
    for j in range(4):
        sc.ell((x - 0.55 + 0.37 * j, 0.53, z), (0.12, 0.06, 0.12), ['#d8a05a', '#ff8fd1', '#c47a3a', '#ffd23f'][j], SMOOTH)
    if sign:
        signboard(sc, (x, 0.95, z + 0.36), 0.55, 0.15, '#f4f1ea', 'BAKE SALE', (0.6, 0.2, 0.2), 0.13, z_off=0.035)
        V(sc, (x, 0.7, z + 0.36), (0.04, 0.4, 0.04), '#6b4226')


def bistro(sc, x, z):
    sc.cyl((x, 0.5, z), 0.03, 0.5, '#2a2a30', SMOOTH, round_=0.01)
    sc.cyl((x, 1.0, z), 0.3, 0.025, '#f4f1ea', SMOOTH, round_=0.01)
    sc.cyl((x, 0.02, z), 0.2, 0.02, '#2a2a30', SMOOTH, round_=0.01)


def string_lights(sc, t, x0, x1, y, z):
    n = int((x1 - x0) / 0.45)
    for j in range(n):
        x = x0 + j * 0.45
        u = (j / max(1, n - 1))
        yy = y - 0.3 * math.sin(u * math.pi)
        V(sc, (x, yy, z), (0.08, 0.1, 0.08), ['#ff4d6d', '#ffd23f', '#3f7fe0', '#2ecc71'][j % 4], glow=True)


FAIR_PEOPLE = [(-3.6, -2.6), (-2.4, -3.2), (-4.4, -4.6), (3.4, -2.8), (4.4, -3.8), (-1.6, -6.0), (2.0, -6.4),
               (-3.0, -7.0), (3.6, -6.0), (-5.2, -3.4), (5.4, -2.6), (0.2, -7.2)]


def fair_people(sc, t, seed, mode='calm', avoid=(), look_up=True, k_off=0):
    """townspeople at the fair facing the hill (+z). mode: calm / sneeze / run / cheer."""
    rng = np.random.default_rng(seed)
    for k, (x, z) in enumerate(FAIR_PEOPLE):
        p = rperson(rng)
        if (mode in ('sneeze', 'run') and abs(x) > 3.9) or (x < -4.8 and z > -4.0) or any(abs(x - ax) < aw and abs(z - az) < 1.2 for ax, aw, az in avoid):
            continue
        yaw = math.pi + 0.3 * math.sin(k * 1.7)
        if mode == 'sneeze':
            kw = sneeze_kw((t + k * 0.23) % 1.2, 0.6, 'shock')
            noob(sc, (x, 0.0, z), 0.82, yaw, arm=0.3, look=(0, 0.6), **kw, **p)
            a_head = (x, 2.0, z)
            puff(sc, (x, 1.75, z + 0.25), (0, 0.1, 1), (t + k * 0.23) % 1.2, 0.6, 0.8)
        elif mode == 'run':
            dirn = 1 if x > 0 else -1
            xx = x + dirn * 0.9 * t
            noob(sc, (xx, 0.0, z), 0.82, dirn * math.pi / 2 + math.pi, walk=t * 16 + k, swing=1.3, mood='shock',
                 arm=0.3, look=(0, 0.4), **p)
        elif mode == 'cheer':
            noob(sc, (x, 0.0, z), 0.82, yaw, mood='smile', look=(0, 0.3), pose='cheer' if k % 2 == 0 else 'dance', **p)
        else:
            noob(sc, (x, 0.0, z), 0.82, yaw, mood='smile', arm=0.1, look=(0.3 * math.sin(k), 0.3), talk=0.4 * tk(t, k, 7) if k % 3 == 0 else 0, **p)
        if k % 4 == 1:
            vc.dog(sc, (x + 0.6, 0.0 + (abs(math.sin(t * 8 + k)) * 0.12 if mode in ('run', 'cheer') else 0), z + 0.2), 0.55,
                   yaw, fur=['#c98a4b', '#f2f2f2', '#3b2a20', '#d9b27c'][k % 4], t=t * 2)


def sledders(sc, t, seed, n=5, zr=(1.0, 7.0), xr=(-8, 8), avoid_x=None):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x0, ph, sp = rng.uniform(*xr), rng.uniform(0, 1), rng.uniform(0.25, 0.4)
        if avoid_x is not None and abs(x0 - avoid_x) < 2.2:
            x0 += 4.4 * (1 if x0 >= avoid_x else -1)
        k_ = (t * sp + ph) % 1.0
        z = zr[1] - (zr[1] - zr[0]) * k_
        y = hill_y(x0, z)
        pitch = 0.32
        sled(sc, x0, y + 0.03, z, math.pi, ['#2f7fd6', '#ffd23f', '#2ecc71', '#ff8fd1', '#7d3cff'][k % 5], pitch)
        p = rperson(rng)
        noob(sc, (x0, y + 0.12, z + 0.1), 0.6, math.pi, sit=True, mood='smile', pose='cheer' if k % 2 else None,
             arm=0.4, look=(0, -0.2), **p)


def hill_trees(sc, seed=3):
    rng = np.random.default_rng(seed)
    for k in range(16):
        x = rng.choice([rng.uniform(-14, -5), rng.uniform(5, 14)])
        z = rng.uniform(1.5, 16)
        y = hill_y(x, z)
        if y <= 0:
            continue
        sc.push((0, y - 0.05, 0), None, 1.0)
        vtree(sc, x, z, rng.uniform(0.9, 1.3), k)
        sc.pop()
        sc.ell((x, y + 1.9 * 1.1, z), (0.55, 0.12, 0.55), '#f6f9fc', SMOOTH)          # snow cap


def sled_hill(sc, t, seed=0, sledding=True, fair=True, bank_on=True, people=None, avoid=()):
    island(sc)
    sc.ell((HX, HY, HZ), (HRX, HRY, HRZ), '#eef3f9', SMOOTH)
    hill_trees(sc, seed + 3)
    yv = hill_y(-3.2, TOP_Z + 0.4)
    signboard(sc, (-3.2, yv + 1.4, TOP_Z + 0.4), 0.7, 0.2, '#2f7fd6', 'SLED HILL', (1, 1, 1), 0.22, z_off=-0.035)
    V(sc, (-3.2, yv + 0.7, TOP_Z + 0.45), (0.08, 1.4, 0.08), '#6b4226')
    if sledding:
        sledders(sc, t, seed + 5)
    if fair:
        flag_banner(sc, -3.4, 3.4, 3.4, -6.3, 'SNOW DAY FAIR', '#2f7fd6')
        string_lights(sc, t, -5.5, -3.5, 2.6, -2.2)
        string_lights(sc, t, 3.5, 5.5, 2.6, -2.2)
        cocoa_stand(sc, 1.9, -5.0)
        bake_table(sc, -2.2, -4.6)
        for x in (-6.5, -5.2, 5.6, 6.8):
            snowman(sc, (x, 0.0, -2.4 - abs(x) * 0.1), 0.8 + 0.1 * (x > 0), t)
        if bank_on:
            bank(sc, 5.6, -7.0)
        if people:
            fair_people(sc, t, seed + 11, people, avoid=avoid)
    for x in np.arange(-15, 15.1, 3.0):                                   # far edge of the fair: little houses
        vhouse(sc, x, -8.4, int(x * 3 + 20) % 8, s=0.75, porch=False) if abs(x - 5.6) > 2.5 else None


# ---------------------------------------------------------------- town hall, street, kitchen
def town_hall(sc, t, seed=5, sneezed=1.0):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=False, kids=True, benches=True)
    z0 = 5.2
    V(sc, (0, 1.8, z0 + 1.0), (9.0, 3.6, 2.0), '#efe4cc', 'brick', '#e2d6bc')
    for x in (-3.8, -2.9, 2.9, 3.8):
        sc.cyl((x, 1.8, z0 - 0.1), 0.18, 1.7, '#f8f4ea', SMOOTH, round_=0.03)
    V(sc, (0, 3.75, z0 + 0.9), (9.4, 0.3, 2.3), '#e2d6bc', 'clean')
    label(sc, (-3.35, 3.75, z0 - 0.28), 'TOWN HALL', 0.26, (0.35, 0.25, 0.15))
    # the portrait: a gold frame that burst through the roof, and the mayor's painted bust, mostly forehead
    k = sneezed
    fw, fh = 2.0 * (1 + 0.55 * k), 1.6 + 4.4 * k
    yb = 0.6
    for sx in (-1, 1):
        V(sc, (sx * fw, yb + fh / 2, z0 - 0.15), (0.25, fh, 0.25), '#d4af37', 'metal')
    for y in (yb, yb + fh):
        V(sc, (0, y, z0 - 0.15), (2 * fw + 0.25, 0.25, 0.25), '#d4af37', 'metal')
    V(sc, (0, yb + fh / 2, z0 - 0.05), (2 * fw, fh, 0.05), '#2f4a6a', 'clean')
    s = 0.9 + 2.6 * k
    sc.push((0, yb + fh * 0.5 - 2.11 * s + fh * 0.12, z0 - 0.12), None, 1.0)
    noob(sc, (0, 0, 0), s, 0.0, mood='smug', look=(0, 0.2), **MAYOR)
    sc.pop()
    V(sc, (0, yb + 0.05, z0 - 0.35), (2 * fw + 0.3, 1.3, 0.25), '#efe4cc', 'brick', '#e2d6bc')   # sill hides the shirt
    for j in range(6):                                                                       # roof rubble
        sc.box((-fw - 0.3 + j * 0.15 * fw, 3.98, z0 + 0.4), (0.25, 0.12, 0.2), '#c9bfa6', SMOOTH, round_=0.03,
               R=rotm(j, 0.2, 0.3)) if k > 0.5 else None


def snow_street(sc, t, seed, cars=True, kids=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=kids)
    rng = np.random.default_rng(seed)
    for j in range(8):
        x = rng.uniform(-9, 9)
        snowman(sc, (x, 0.0, rng.choice([5.4, 6.4])), rng.uniform(0.6, 1.0), t)


def kitchen(sc, t, teo_party=True):
    room(sc, '#f6e3c0', '#b98d62')
    V(sc, (1.7, 0.5, 2.55), (3.2, 1.0, 0.8), '#e8e0cc', 'tiles')                               # counter
    V(sc, (1.7, 1.03, 2.55), (3.3, 0.06, 0.9), '#8a5a33', 'plank')
    for j in range(3):                                                                         # cabinets
        V(sc, (0.7 + j * 1.0, 2.3, 2.85), (0.9, 0.9, 0.3), '#9fc5e8', 'plank')
    V(sc, (-1.8, 2.2, 2.92), (1.4, 1.1, 0.06), '#f4f2ec')                                       # window: snow outside
    V(sc, (-1.8, 2.2, 2.88), (1.2, 0.9, 0.02), '#cfe6f8', 'clean')
    V(sc, (-1.8, 2.2, 2.86), (0.05, 0.9, 0.01), '#f4f2ec')
    V(sc, (-3.0, 1.0, 1.6), (0.7, 2.0, 0.7), '#f4f4f8', 'clean')                               # fridge
    # Teo's table
    V(sc, (-1.2, 0.72, 1.2), (1.6, 0.08, 1.0), '#c47a3a', 'plank')
    for sx in (-0.7, 0.7):
        for sz in (-0.4, 0.4):
            V(sc, (-1.2 + sx, 0.36, 1.2 + sz), (0.07, 0.72, 0.07), '#8a5a33')
    if teo_party:
        V(sc, (-1.2, 2.75, 2.88), (2.6, 0.38, 0.03), '#ff8fd1', 'clean')
        label(sc, (-1.2, 2.75, 2.84), 'HAPPY 7TH TEO', 0.22, (1, 1, 1))
        for j in range(3):
            balloon(sc, -2.6 + 0.25 * j, 2.2 + 0.15 * j, 2.4, ['#ff4d6d', '#ffd23f', '#2f7fd6'][j], t, j)
    vc.cat(sc, (-3.0, 2.0, 1.5), 0.55, 0.3, fur='#ff9a3c', t=t, lid=0.3 + 0.3 * math.sin(t * 2))


def waffle(sc, p, s=1.0):
    x, y, z = p
    V(sc, (x, y + 0.04 * s, z), (0.7 * s, 0.08 * s, 0.7 * s), '#e0a24a', 'tiles', '#c8862e')
    sc.box((x + 0.05 * s, y + 0.1 * s, z), (0.08 * s, 0.025 * s, 0.06 * s), '#fff2b0', SMOOTH, round_=0.02 * s)


def burger(sc, p, s=1.0):
    x, y, z = p
    sc.ell((x, y + 0.05 * s, z), (0.3 * s, 0.07 * s, 0.3 * s), '#d8a05a', SMOOTH)
    sc.cyl((x, y + 0.13 * s, z), 0.29 * s, 0.04 * s, '#5a3420', SMOOTH, round_=0.02 * s)
    sc.box((x, y + 0.18 * s, z), (0.3 * s, 0.012 * s, 0.3 * s), '#ffd23f', SMOOTH, round_=0.01, R=rotm(0.7, 0, 0))
    sc.cyl((x, y + 0.2 * s, z), 0.31 * s, 0.015 * s, '#4caf50', SMOOTH, round_=0.01 * s)
    sc.ell((x, y + 0.27 * s, z), (0.3 * s, 0.16 * s, 0.3 * s), '#e0a24a', SMOOTH)
    for j in range(6):
        a = j * 1.05
        sc.ell((x + 0.15 * s * math.cos(a), y + 0.4 * s, z + 0.15 * s * math.sin(a)), (0.02 * s, 0.01 * s, 0.012 * s), '#fff5d6', SMOOTH)


def ring_light(sc, p):
    x, y, z = p
    sc.cyl((x, y / 2, z), 0.02, y / 2, '#2a2a30', SMOOTH, round_=0.01)
    sc.cyl((x, y + 0.2, z), 0.22, 0.02, '#fff6e0', yarn3d.EMIT, round_=0.01, R=rotm(0, math.pi / 2, 0))
    sc.cyl((x, y + 0.2, z + 0.005), 0.17, 0.025, '#3a3a40', SMOOTH, round_=0.01, R=rotm(0, math.pi / 2, 0))


def big_candle(sc, base, h, r, t):
    """the doubled candle: a striped tower with a big warm flame."""
    x, y, z = base
    sc.cyl((x, y + h / 2, z), r, h / 2, '#f4f4f8', SMOOTH, round_=r * 0.3)
    for j in range(6):
        sc.cyl((x, y + h * (0.12 + 0.16 * j), z), r * 1.02, h * 0.035, '#e8322b', SMOOTH, round_=r * 0.1)
    fl = 1 + 0.1 * math.sin(t * 13)
    fy = y + h + r * 2.2
    sc.ell((x, fy, z), (r * 1.4, r * 2.8 * fl, r * 1.4), '#ffb02e', yarn3d.EMIT)
    sc.ell((x, fy - r * 0.6, z - r * 0.3), (r * 0.8, r * 1.5 * fl, r * 0.8), '#fff6c8', yarn3d.EMIT)
    glow(sc, (x, fy, z), r * 4.5, (1.0, 0.7, 0.3), 0.4)
    return fy


def puddle(sc, x, z, r=2.4, slats=True):
    sc.ell((x, 0.005, z), (r, 0.02, r * 0.7), '#a9d4f0', SMOOTH)
    sc.ell((x - 0.3, 0.012, z + 0.1), (r * 0.6, 0.015, r * 0.4), '#c6e4f7', SMOOTH)
    if slats:
        for j in range(5):
            sc.box((x - 1.2 + 0.6 * j, 0.03, z + 0.4 * math.sin(j * 2.1)), (0.06, 0.02, 0.32), '#f4f2ec', SMOOTH, round_=0.01,
                   R=rotm(j * 0.8, 0, 0))


def fence(sc, x0, x1, z, y_of, h=0.55, k=1.0):
    """picket fence across the slope (y_of(x) gives the ground), k = height multiplier (the doubling)."""
    n = int((x1 - x0) / 0.22)
    for j in range(n):
        x = x0 + j * 0.22
        y = y_of(x)
        V(sc, (x, y + h * k / 2, z), (0.12, h * k, 0.05), '#f4f2ec', 'clean')
    for rail in (0.3, 0.75):
        xm = (x0 + x1) / 2
        V(sc, (xm, y_of(xm) + h * k * rail, z + 0.04), (x1 - x0, 0.06 * k, 0.03), '#f4f2ec', 'clean')


# ---------------------------------------------------------------- shots
DIST = {(0, 0): 1.0, (5, 0): 1.0, (1, 0): 1.3, (2, 0): 1.6, (2, 1): 1.5, (4, 1): 1.5, (9, 1): 1.7, (11, 1): 1.7,
        (12, 0): 1.0, (13, 0): 1.4, (13, 1): 1.0, (14, 0): 1.0, (15, 0): 1.4, (15, 1): 1.3, (7, 1): 1.0, (11, 0): 1.0, (1, 1): 1.0, (14, 1): 1.0, (12, 0): 1.25, (8, 0): 1.0, (8, 1): 1.0, (10, 1): 1.0}
TEO_P, TABLE_P, RAFI_P = (0.2, 0.0, -3.4), (1.2, -3.4), (-1.1, 0.0, -3.2)
CUP_Y = 1.025


def wst(i, w, off):
    """start time of word w of line i, local to the shot."""
    return WT[i][w][1] - off


def wen(i, w, off):
    return WT[i][w][2] - off


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.45)

    def b(t):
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
        hy = hill_y(-1.9, TOP_Z)
        # ---------------- 0-1: the rule and the town
        if i == 0 and part == 0:            # island -> snowy street: Dale and a little snowman
            snow_street(sc, t, 0); crowd(sc, t, 1, n=22, xr=(-8, 8), pets=0.7, far=6, near=1.0)
            noob(sc, (-0.5, 0.12, -1.9), 0.95, -1.1, mood='smile', look=(0.6, 0.1), arm=0.1, **DALE)
            snowman(sc, (0.8, 0.12, -1.9), 0.9, t)
            vc.dog(sc, (-1.6, 0.12, -2.1), 0.7, 0.4, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t)
            return (sc,) + zoom_in(t, dur, (0.4, 2.0, -6.6), (0.2, 1.3, -1.9))
        if i == 0 and part == 1:            # Dale sneezes at it -> it doubles
            snow_street(sc, t, 0); crowd(sc, t, 2, n=18, xr=(-8, 8), pets=0.6, far=6, near=1.0, look_at=(0.6, 0.2))
            t0 = wst(0, 11, off) - 0.15
            noob(sc, (-0.7, 0.12, -1.9), 0.95, -1.1, look=(0.6, 0.1), arm=0.2, **sneeze_kw(t, t0), **DALE)
            puff(sc, (-0.35, 2.05, -2.05), (1, -0.1, 0), t, t0)
            s = pop_scale(t, t0 + 0.08, 0.9, 1.8)
            snowman(sc, (0.75, 0.12, -1.8), s, t)
            vc.dog(sc, (-1.7, 0.12 + (0.15 * abs(math.sin(t * 9)) if t > t0 else 0), -2.1), 0.7, 0.4, fur='#d9b27c',
                   belly='#fbe6c0', ear='#8a5a33', t=t)
            return (sc,) + cam((0.6, 1.9, -6.0), (0.1, 1.5, -1.9), t, dur, 0.15, 0.008, 50)
        if i == 1 and part == 0:            # the mayor sneezes at his portrait
            t0 = 0.75
            k = 0.0 if t < t0 else min(1.0, (t - t0) / 0.35)
            town_hall(sc, t, 5, sneezed=ease(k))
            crowd(sc, t, 6, n=10, xr=(-7, 7), near=3.0, far=4.6, look_at=(0, 0.4))
            noob(sc, (1.6, 0.04, 1.6), 0.95, math.pi - 0.5, arm=0.2, look=(0, 0.6), **sneeze_kw(t, t0, 'smug'), **MAYOR)
            puff(sc, (1.4, 2.0, 2.0), (-0.3, 0.2, 1), t, t0)
            return (sc,) + swoop((5.2, 2.0, -2.8), (5.0, 2.6, -3.6), (0.8, 2.0, 3.4), (0.4, 2.8, 3.8), t, dur, 52)
        if i == 1 and part == 1:            # town hall: mostly forehead
            town_hall(sc, t, 5, sneezed=1.0)
            crowd(sc, t, 7, n=14, xr=(-8, 8), near=-2.3, far=4.6, look_at=(0, 0.6), avoid=(1.6, 1.5, 3))
            noob(sc, (1.7, 0.04, 0.6), 0.95, 0.3, mood='smug', look=(0, 0.3), pose='point', talk=0.0, **MAYOR)
            label(sc, (1.7, 3.0, 0.6), 'stunning.', 0.2, kind='bubble') if t > 0.4 else None
            return (sc,) + cam((-0.8, 1.2, -8.0), (0.2, 3.4, 4.0), t, dur, 0.1, 0.006, 58)
        # ---------------- 2-4: Rafi
        if i == 2 and part == 0:            # Rafi walks the snowy street, filming himself
            snow_street(sc, t, 9); crowd(sc, t, 10, n=20, xr=(-8, 8), pets=0.6, far=6, near=1.0)
            rx = -0.8 + 0.9 * t
            a = noob(sc, (rx, 0.12, -1.9), 0.95, -1.4, walk=t * 7, swing=0.8, mood='smug', arm=0.1, arm2=1.5, hold=0.6,
                     look=(0.3, 0.0), talk=0.0, **RAFI)
            phone_screen(sc, a['hand1'], None, 1.5, -1.4, 0.1, -0.05)
            return (sc,) + cam((rx + 0.4, 1.9, -5.6), (rx, 1.6, -1.9), t, dur, 0.15, 0.01, 50)
        if i == 2 and part == 1:            # pepper from the hoodie pocket -> sneeze on command
            snow_street(sc, t, 9); crowd(sc, t, 11, n=16, xr=(-8, 8), pets=0.6, far=6, near=1.0)
            t0 = dur - 0.55
            a = noob(sc, (0.0, 0.12, -1.9), 1.0, 0.15, arm=0.1, arm2=1.3, hold=0.5, look=(0.1, 0.1),
                     **sneeze_kw(t, t0, 'smug'), **RAFI)
            h = a['hand1']
            pepper(sc, (h[0], h[1] + 0.08, h[2] - 0.08), 1.3, True, 0.4 * math.sin(t * 18) if t < t0 - 0.5 else 0.0)
            pepper_cloud(sc, (h[0], h[1] + 0.3, h[2] - 0.1), t, 8, 0.25)
            puff(sc, (0.0, 2.1, -2.2), (0, -0.1, -1), t, t0)
            return (sc,) + cam((0.3, 2.1, -4.7), (0.0, 1.9, -1.9), t, dur, 0.2, 0.006, 46)
        if i == 3 and part == 0:            # the doubled burger, ring light, phone up: aura farming
            kitchen(sc, t, teo_party=False)
            burger(sc, (-1.2, 0.76, 1.2), 2.2)
            ring_light(sc, (-0.2, 1.3, 1.9))
            a = noob(sc, (0.7, 0.0, 0.9), 1.0, 1.1, mood='smug', arm=0.1, arm2=1.4, hold=0.7, look=(-0.4, 0.0),
                     talk=0.0, **RAFI)
            phone_screen(sc, a['hand1'], None, 1.6, 1.1, 0.1, -0.05)
            return (sc,) + cam((0.2, 1.8, -2.2), (-0.2, 1.3, 1.2), t, dur, 0.18, 0.006, 52)
        if i == 3 and part == 1:            # one confused goldfish (bigger than its bowl)
            kitchen(sc, t, teo_party=False)
            vc.fishbowl(sc, (-1.2, 0.76, 1.2), 0.9, t=t)
            vc.goldfish(sc, (-1.2, 1.25 + 0.03 * math.sin(t * 3), 1.0), 2.3, 0.2 * math.sin(t * 1.5), t=t, look=(0.3, 0.4))
            label(sc, (-1.2, 2.0, 1.2), '?', 0.25, kind='bubble') if t > 0.5 else None
            a = noob(sc, (0.4, 0.0, 1.6), 0.95, 1.2, mood='smug', arm=0.1, arm2=1.4, hold=0.7, look=(-0.4, -0.2), **RAFI)
            phone_screen(sc, a['hand1'], None, 1.5, 1.2, 0.1, -0.05)
            return (sc,) + cam((-0.6, 1.5, -1.0), (-1.1, 1.25, 1.2), t, dur, 0.2, 0.005, 48)
        if i == 4 and part == 0:            # Teo's birthday: party hat, one candle, alone
            kitchen(sc, t)
            a = noob(sc, (-1.2, 0.0, 2.0), TS * 1.25, 0.0, sit=True, mood='sad', arm=0.5, look=(0.6, -0.2), **TEO)
            party_hat(sc, a['top'], 0.6)
            cupcake(sc, (-1.2, 0.76, 1.35), 1.6, 1.0, True, t)
            return (sc,) + cam((-0.9, 2.0, -1.3), (-1.2, 1.35, 1.6), t, dur, 0.25, 0.004, 46)
        if i == 4 and part == 1:            # ...he was filming a waffle
            kitchen(sc, t)
            a2 = noob(sc, (-1.2, 0.0, 2.0), TS * 1.25, 0.0, sit=True, mood='sad', arm=0.5, look=(1.0, 0.0), **TEO)
            party_hat(sc, a2['top'], 0.6)
            cupcake(sc, (-1.2, 0.76, 1.35), 1.6, 1.0, True, t)
            waffle(sc, (2.5, 1.06, 2.4), 1.9)
            a = noob(sc, (1.0, 0.0, 1.5), 1.0, -1.15, mood='smug', arm=0.1, arm2=1.5, hold=0.7, look=(0.3, -0.2),
                     **RAFI)
            phone_screen(sc, a['hand1'], None, 1.6, -1.15, 0.1, 0.05)
            return (sc,) + cam((0.4, 1.8, -1.9), (0.6, 1.4, 1.7), t, dur, 0.15, 0.005, 56)
        # ---------------- 5-7: Snow Day, the snowball
        if i == 5 and part == 0:            # island -> Sled Hill
            sled_hill(sc, t, 0, people='calm')
            noob(sc, (-1.9, hy, TOP_Z), 0.95, 0.4, mood='smug', arm=0.1, arm2=1.4, hold=0.6, look=(0.5, -0.2), **RAFI)
            sb_at(0, 0.25, 0, sc=sc)
            return (sc,) + zoom_in(t, dur, (-0.4, hy + 1.9, TOP_Z - 4.4), (-0.7, hy + 1.2, TOP_Z))
        if i == 5 and part == 1:            # sneeze at a snowball for the clip -> x2
            sled_hill(sc, t, 0, people='calm')
            t0 = wst(5, 8, off) + 0.1
            a = noob(sc, (-1.9, hy, TOP_Z), 0.95, 0.5, arm=0.1, arm2=1.4, hold=0.6, look=(0.6, -0.3), **sneeze_kw(t, t0, 'smug'), **RAFI)
            phone_screen(sc, a['hand1'], None, 1.5, 0.5, 0.1, -0.05)
            puff(sc, (-1.6, hy + 2.0, TOP_Z - 0.4), (1, -0.4, -0.3), t, t0)
            sb_at(0, pop_scale(t, t0 + 0.1, 0.25, 0.5), 0, sc=sc)
            return (sc,) + cam((-1.2, hy + 1.8, TOP_Z - 4.0), (-1.0, hy + 1.1, TOP_Z), t, dur, 0.15, 0.008, 52)
        if i == 6:                          # the pepper lid came off: sneeze, sneeze, sneeze
            sled_hill(sc, t, 0, people='calm')
            n_ = int(max(0, t - 0.3) / 0.42)
            tt = (t - 0.3) % 0.42 + 0.3 if t > 0.3 else t
            a = noob(sc, (-1.9, hy, TOP_Z), 0.95, 0.5, arm=0.1, arm2=1.4, hold=0.6, look=(0.6, -0.1),
                     **sneeze_kw(tt, 0.5, 'shock'), **RAFI)
            h = a['hand1']
            pepper(sc, (h[0], h[1] + 0.1, h[2] - 0.1), 1.3, False, 0.6)
            sc.cyl((h[0] + 0.25, max(hy + 0.03, h[1] + 0.3 - 2.5 * t * t), h[2] - 0.2), 0.065, 0.03, '#b0b0b8', SMOOTH,
                   round_=0.01, R=rotm(0, t * 6, t * 4))
            pepper_cloud(sc, (-1.6, hy + 2.0, TOP_Z - 0.3), t, 30, 0.7, 1.4)
            puff(sc, (-1.6, hy + 2.0, TOP_Z - 0.4), (1, -0.3, -0.3), tt, 0.5)
            r = 0.5 * 1.45 ** n_
            sb_at(0, min(1.4, r), t, sc=sc)
            return (sc,) + cam((-0.5, hy + 1.9, TOP_Z - 3.6), (-0.8, hy + 1.5, TOP_Z), t, dur, 0.2, 0.02, 50)
        if i == 7 and part == 0:            # bus-sized
            sled_hill(sc, t, 0, people='calm')
            noob(sc, (-2.2, hy, TOP_Z - 0.2), 0.95, 0.9, mood='shock', arm=0.4, arm2=0.4, look=(0.5, 0.8), **RAFI)
            sb_at(min(0.04, 0.04 * u), 1.6, t, sc=sc)
            sb_x, _ = sb_path(0)
            label(sc, (-2.2, hy + 2.8, TOP_Z - 0.2), 'uh oh', 0.18, kind='bubble') if t > 0.3 else None
            return (sc,) + cam((-4.4, hy + 0.9, TOP_Z - 4.4), (-0.6, hy + 1.6, TOP_Z), t, dur, 0.12, 0.012, 54)
        if i == 7 and part == 1:            # rolling for the fair
            sled_hill(sc, t, 0, people='calm')
            k = 0.05 + 0.2 * u
            p = sb_at(k, 1.6 + 0.4 * u, t, sc=sc)
            noob(sc, (-2.2, hy, TOP_Z - 0.2), 0.95, 2.6, mood='shock', arm=0.4, arm2=2.4, look=(0, 0.3), **RAFI)
            return (sc,) + swoop((3.4, hy + 4.2, TOP_Z + 3.2), (2.6, hy + 3.0, TOP_Z + 1.4), (p[0], 1.6, p[2] - 3.0),
                                 (p[0], 1.0, -2.6), t, dur, 54)
        # ---------------- 8-10: everybody sneezes, the chase, the fence
        if i == 8 and part == 0:            # everyone who saw it sneezed
            sled_hill(sc, t, 0, people='sneeze', sledding=False)
            p = sb_at(0.28 + 0.05 * u, 2.2, t, sc=sc)
            label(sc, (-2.4, 2.9, -3.2), 'ACHOO', 0.2, kind='bubble') if t > 0.3 else None
            return (sc,) + cam((-6.6, 3.4, -6.2), (0.4, 2.2, 1.0), t, dur, 0.12, 0.012, 56)
        if i == 8 and part == 1:            # bigger. people run
            sled_hill(sc, t, 0, people='run', sledding=False)
            p = sb_at(0.33 + 0.07 * u, pop_scale(t, 0.15, 2.2, 2.6), t, sc=sc)
            return (sc,) + cam((6.4, 4.2, -6.4), (-0.2, 2.6, 1.0), t, dur, 0.18, 0.02, 56)
        if i == 9 and part == 0:            # Rafi sleds after it, live
            sled_hill(sc, t, 0, people='calm', sledding=False)
            rz = 6.2 - 2.6 * u; rx = -2.2
            ry = hill_y(rx, rz)
            sled(sc, rx, ry + 0.03, rz, math.pi, '#e8322b', 0.3)
            a = noob(sc, (rx, ry + 0.12, rz + 0.1), 0.85, 0.2, sit=True, mood='smug', arm=0.4, arm2=1.5, hold=0.6,
                     look=(0.4, 0.0), **RAFI)
            phone_screen(sc, a['hand1'], None, 1.4, 0.2, 0.1, -0.05)
            sb_at(0.42 + 0.04 * u, 2.3, t, sc=sc)
            cz = rz - 3.2
            return (sc,) + swoop((rx - 2.8, hill_y(rx - 2.8, cz) + 1.6, cz), (rx - 1.8, hill_y(rx - 1.8, cz - 0.6) + 1.4, cz - 0.6),
                                 (rx + 0.6, ry + 1.0, rz), (rx + 0.6, ry + 1.0, rz - 0.6), t, dur, 54, 0.02)
        if i == 9 and part == 1:            # 9.0M watching
            sled_hill(sc, t, 0, people='calm', sledding=False)
            rx, rz = -2.2, 3.4
            ry = hill_y(rx, rz)
            sled(sc, rx, ry + 0.03, rz, math.pi, '#e8322b', 0.3)
            a = noob(sc, (rx, ry + 0.12, rz + 0.1), 0.85, 0.0, sit=True, mood='smug', arm=0.4, arm2=1.6, hold=0.8,
                     look=(0.0, -0.1), talk=0.3 * tk(t, 0, 9), **RAFI)
            p = phone_screen(sc, a['hand1'], 'LIVE 9.0M', 2.2, math.pi, 0.15, -0.1)
            return (sc,) + cam((rx + 0.1, ry + 1.6, rz - 2.0), (rx, ry + 1.25, rz), t, dur, 0.2, 0.02, 48)
        if i == 10 and part == 0:           # he sneezes at a fence to stop it
            sled_hill(sc, t, 0, people='calm', sledding=False)
            t0 = wst(10, 4, off)
            fk = pop_scale(t, t0 + 0.1, 1.0, 2.0)
            fence(sc, -1.6, 2.6, 1.2, lambda x: hill_y(x, 1.2), 0.55, fk)
            rx, rz = -3.2, 2.2
            ry = hill_y(rx, rz)
            sled(sc, rx, ry + 0.03, rz, -math.pi / 2 - 0.3, '#e8322b', 0.0)
            a = noob(sc, (rx, ry + 0.12, rz), 0.85, -math.pi / 2 - 0.3, sit=True, arm=0.3, arm2=0.3, look=(0.3, -0.2),
                     **sneeze_kw(t, t0, 'angry'), **RAFI)
            puff(sc, (rx + 0.3, ry + 1.75, rz - 0.1), (1, -0.2, -0.2), t, t0)
            sb_at(0.47 + 0.04 * u, 2.3, t, sc=sc)
            return (sc,) + cam((-6.4, hill_y(-6.4, -0.4) + 1.8, -0.4), (-1.2, 2.6, 2.0), t, dur, 0.12, 0.015, 54)
        if i == 10 and part == 1:           # it ate the fence
            sled_hill(sc, t, 0, people='calm', sledding=False)
            k = 0.51 + 0.12 * u
            x, z = sb_path(k)
            if z > 1.6:
                fence(sc, -1.6, 2.6, 1.2, lambda x: hill_y(x, 1.2), 0.55, 2.0)
            p = sb_at(k, 2.35, t, slats=0 if z > 1.6 else 6, table=False, sc=sc)
            return (sc,) + cam((2.6, 2.2, -2.0), (0.6, 2.4, 1.6), t, dur, 0.1, 0.02, 56)
        # ---------------- 11-15: Teo, the choice, the candle
        if i == 11 and part == 0:           # at the bottom: Teo, alone at a table
            sled_hill(sc, t, 0, people='run', sledding=False, avoid=((0.6, 1.4, -3.3),))
            bistro(sc, *TABLE_P)
            noob(sc, TEO_P, TS, math.pi, mood='scared', arm=0.3, look=(0, 0.6), **TEO)
            cupcake(sc, (TABLE_P[0], CUP_Y, TABLE_P[1]), 1.0, 1.0, True, t)
            sb_at(0.6 + 0.05 * u, 2.4, t, slats=6, sc=sc)
            return (sc,) + cam((-5.4, 2.3, -7.8), (0.3, 1.6, -1.6), t, dur, 0.2, 0.02, 54)
        if i == 11 and part == 1:           # with a cupcake saved for Rafi
            sled_hill(sc, t, 0, people=None, sledding=False)
            bistro(sc, *TABLE_P)
            noob(sc, TEO_P, TS, math.pi - 0.5, mood='sad', arm=0.6, hold=0.5, look=(0.6, 0.1), **TEO)
            cupcake(sc, (TABLE_P[0], CUP_Y, TABLE_P[1]), 1.0, 1.0, True, t)
            return (sc,) + cam((0.4, 1.6, -0.9), (0.7, 1.15, -3.4), t, dur, 0.3, 0.004, 46)
        if i == 12 and part == 0:           # Rafi drops the phone
            sled_hill(sc, t, 0, people=None, sledding=False)
            bistro(sc, *TABLE_P)
            noob(sc, TEO_P, TS, math.pi + 0.6, mood='sad', arm=0.3, look=(-0.6, 0.3), **TEO)
            cupcake(sc, (TABLE_P[0], CUP_Y, TABLE_P[1]), 1.0, 1.0, True, t)
            t0 = wst(12, 1, off)
            drop = t > t0
            a = noob(sc, RAFI_P, 0.95, math.pi - 0.6, mood='sad' if drop else 'smug', arm=0.1,
                     arm2=1.4 if not drop else 0.3, hold=0.6 if not drop else 0.0, look=(0.6, -0.3), **RAFI)
            if not drop:
                phone_screen(sc, a['hand1'], None, 1.4, math.pi - 0.6, 0.1, 0.05)
            else:
                k = min(1.0, (t - t0) / 0.35)
                h = a['hand1']
                phone(sc, (h[0], max(0.04, h[1] + 0.1 - 1.4 * k), h[2]), 0.3, 1.4, 0.9 + 0.7 * k)
            sb_at(0.68, 2.4, t, slats=6, sc=sc)
            return (sc,) + cam((-3.0, 1.9, -1.2), (-0.3, 1.3, -3.2), t, dur, 0.18, 0.008, 50)
        if i == 12 and part == 1:           # ten million, gone
            sled_hill(sc, t, 0, people=None, sledding=False)
            phone(sc, (-0.9, 0.03, -2.6), 0.4, 2.0, 1.57)
            label(sc, (-0.9, 0.05, -2.6), 'LIVE 9.9M', 0.07, (1.0, 0.25, 0.25))
            for j in range(4):
                sc.ell((-0.9 + 0.2 * math.cos(j * 1.6), 0.02, -2.6 + 0.15 * math.sin(j * 1.6)), (0.12, 0.05, 0.08), '#f6f9fc', SMOOTH)
            noob(sc, (-1.2 + 0.5 * u, 0.0, -3.4), 0.95, -1.2, walk=t * 7, swing=0.6, mood='flat', arm=0.1, **RAFI)
            return (sc,) + cam((-0.6, 0.75, -1.1), (-0.9, 0.2, -2.8), t, dur, 0.18, 0.004, 50)
        if i == 13 and part == 0:           # with his own eyes
            sled_hill(sc, t, 0, people=None, sledding=False)
            bistro(sc, *TABLE_P)
            noob(sc, TEO_P, TS, math.pi + 0.7, mood='scared', arm=0.3, look=(-0.5, 0.5), **TEO)
            cupcake(sc, (TABLE_P[0], CUP_Y, TABLE_P[1]), 1.0, 1.0, True, t)
            noob(sc, (0.0 - 0.3, 0.0, -2.4), 0.95, math.pi * 0.62, mood='flat', arm=0.1, look=(0.4, -0.6), **RAFI)
            sb_at(0.7, 2.4, t, slats=6, sc=sc)
            return (sc,) + cam((2.2, 1.7, -0.7), (0.9, 1.3, -3.2), t, dur, 0.3, 0.004, 48)
        if i == 13 and part == 1:           # and sneezed: the candle doubles and doubles; the snowball melts (held beat)
            sled_hill(sc, t, 0, people=None, sledding=False)
            bistro(sc, *TABLE_P)
            t0 = 0.35
            g = 0.0 if t < t0 else ease((t - t0) / 0.9)
            noob(sc, TEO_P, TS, math.pi + 0.7, mood='shock' if t > t0 else 'scared', arm=0.3, look=(0.3, 0.8), **TEO)
            noob(sc, (-0.3, 0.0, -2.4), 0.95, math.pi * 0.62, arm=0.2, look=(0.4, 0.2 + 0.6 * g), **sneeze_kw(t, t0, 'shock'), **RAFI)
            puff(sc, (0.1, 2.1, -2.6), (1, -0.5, -0.6), t, t0)
            cupcake(sc, (TABLE_P[0], CUP_Y, TABLE_P[1]), 1.0, 0.001 if g > 0.02 else 1.0, g <= 0.02, t)
            if g > 0.02:
                h = 0.2 + 5.8 * g
                big_candle(sc, (TABLE_P[0], CUP_Y + 0.2, TABLE_P[1]), h, 0.03 + 0.2 * g, t)
            mk = 0.0 if t < t0 + 0.5 else ease((t - t0 - 0.5) / 1.4)
            x, z = sb_path(0.7)
            if mk < 0.98:
                r = 2.4 * (1 - 0.85 * mk)
                snowball(sc, (x, hill_y(x, z) + r * 0.92 - 0.2 * mk, z), r, t, roll=10.0, slats=int(6 * (1 - mk)))
            puddle(sc, x, z - 0.4, 2.6 * mk + 0.01, slats=mk > 0.6)
            return (sc,) + swoop((-4.0, 1.9, -0.8), (-4.6, 2.4, -0.6), (0.4, 1.6, -3.0), (0.8, 3.8, -3.2), t, dur, 58, 0.004)
        if i == 14 and part == 0:           # taller than the bank
            sled_hill(sc, t, 0, people='cheer', sledding=False, avoid=((0.0, 2.0, -3.3),))
            bistro(sc, *TABLE_P)
            cupcake(sc, (TABLE_P[0], CUP_Y, TABLE_P[1]), 1.0, 0.001, False, t)
            big_candle(sc, (TABLE_P[0], CUP_Y + 0.2, TABLE_P[1]), 6.0, 0.23, t)
            noob(sc, TEO_P, TS, math.pi, mood='smile', look=(0, 0.6), pose='cheer', **TEO)
            noob(sc, (-0.9, 0.0, -2.8), 0.95, math.pi, mood='smile', look=(0, 0.5), **RAFI)
            x, z = sb_path(0.7)
            puddle(sc, x, z - 0.4, 2.6, True)
            return (sc,) + cam((-2.6, 5.4, 5.6), (1.6, 2.6, -4.6), t, dur, 0.12, 0.008, 54)
        if i == 14 and part == 1:           # the snowball? puddle.
            sled_hill(sc, t, 0, people='cheer', sledding=False, avoid=((0.0, 2.0, -3.3),))
            bistro(sc, *TABLE_P)
            cupcake(sc, (TABLE_P[0], CUP_Y, TABLE_P[1]), 1.0, 0.001, False, t)
            big_candle(sc, (TABLE_P[0], CUP_Y + 0.2, TABLE_P[1]), 6.0, 0.23, t)
            x, z = sb_path(0.7)
            puddle(sc, x, z - 0.4, 2.6, True)
            noob(sc, TEO_P, TS, math.pi + 0.5, mood='smile', look=(-0.5, 0.3), pose='dance', **TEO)
            noob(sc, (-0.9, 0.0, -2.8), 0.95, math.pi - 0.5, mood='smile', look=(0.5, -0.2), pose='cheer', **RAFI)
            confetti(sc, t, 30, (-2.5, 2.5), (-4.0, -1.5), 4.0)
            label(sc, (-2.4, 2.9, -3.4), 'W brother', 0.2, kind='bubble') if t > 0.3 else None
            return (sc,) + cam((1.4, 2.5, 0.0), (-0.3, 1.3, -3.2), t, dur, 0.15, 0.006, 56)
        if i == 15 and part == 0:           # Teo films now; he made a wish
            sled_hill(sc, t, 0, people='calm', sledding=False, avoid=((0.0, 2.0, -3.3),))
            bistro(sc, *TABLE_P)
            cupcake(sc, (TABLE_P[0], CUP_Y, TABLE_P[1]), 1.0, 0.001, False, t)
            big_candle(sc, (TABLE_P[0], CUP_Y + 0.2, TABLE_P[1]), 6.0, 0.23, t)
            a = noob(sc, TEO_P, TS, math.pi + 0.3, mood='smile', lid=1.0, arm=0.1, arm2=1.5, hold=0.7, look=(0, 0.2), **TEO)
            phone_screen(sc, a['hand1'], None, 1.3, math.pi + 0.3, 0.08, 0.05)
            noob(sc, (-1.1, 0.0, -3.6), 0.95, math.pi - 0.4, mood='smile', arm=0.1, look=(0.5, -0.4), **RAFI)
            return (sc,) + cam((0.2, 2.0, -0.2), (-0.2, 1.5, -3.4), t, dur, 0.2, 0.005, 54)
        if i == 15 and part == 1:           # one sneeze left -> the cupcake doubles
            sled_hill(sc, t, 0, people='calm', sledding=False, avoid=((0.0, 2.0, -3.3),))
            bistro(sc, *TABLE_P)
            t0 = wst(15, 10, off) + 0.15
            cs = pop_scale(t, t0 + 0.08, 1.0, 2.0)
            cupcake(sc, (TABLE_P[0], CUP_Y, TABLE_P[1]), cs, 0.001, False, t)
            big_candle(sc, (TABLE_P[0], CUP_Y + 0.2 * cs, TABLE_P[1]), 6.0, 0.23, t)
            a = noob(sc, TEO_P, TS, math.pi + 0.3, mood='smile', arm=0.1, arm2=1.5, hold=0.7, look=(0.3, 0.2),
                     jump=0.15 * abs(math.sin(t * 8)) if t > t0 else 0.0, **TEO)
            phone_screen(sc, a['hand1'], None, 1.3, math.pi + 0.3, 0.08, 0.05)
            ra = noob(sc, (-1.1, 0.0, -3.6), 0.95, math.pi - 0.9, arm=0.1, arm2=1.2, hold=0.4, look=(0.6, -0.3),
                      **sneeze_kw(t, t0, 'smug'), **RAFI)
            h = ra['hand1']
            pepper(sc, (h[0], h[1] + 0.08, h[2]), 1.3, True)
            puff(sc, (-0.8, 2.05, -3.8), (1, -0.4, 0.3), t, t0)
            return (sc,) + cam((0.1, 2.0, -0.2), (-0.2, 1.5, -3.4), t, dur, 0.18, 0.006, 56)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('x2', 0.7, 0.3, 1.5, 9, (0.4, 0.85, 1.0), 220, 0.1)],
    (3, 0): [('+1000 AURA', 0.5, 0.22, 0.2, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (6, 0): [('x32', 0.7, 0.24, 0.6, 9, (0.4, 0.85, 1.0), 200, 0.12)],
    (8, 1): [('x64', 0.3, 0.24, 0.15, 9, (0.4, 0.85, 1.0), 200, -0.1)],
    (9, 1): [('LIVE 9.0M', 0.5, 0.2, 0.1, 9, (1.0, 0.3, 0.3), 120, -0.05)],
    (11, 0): [('00:05', 0.5, 0.2, 0.15, 9, (1.0, 0.4, 0.35), 150, -0.04)],
    (12, 1): [('-10M', 0.7, 0.26, 0.1, 9, (1.0, 0.3, 0.3), 170, 0.1)],
    (15, 1): [('x2', 0.72, 0.28, 0.0, 9, (0.4, 0.85, 1.0), 220, 0.1)],
}

STICKERS[(0, 1)][0] = ('x2', 0.7, 0.3, wst(0, 11, shot_off(0, 1)) + 0.05, 9, (0.4, 0.85, 1.0), 220, 0.1)
STICKERS[(15, 1)][0] = ('x2', 0.72, 0.28, wst(15, 10, shot_off(15, 1)) + 0.3, 9, (0.4, 0.85, 1.0), 220, 0.1)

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
    """soft additive halos (candle flames)."""
    th = 2 * math.tan(math.radians(fov) / 2)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    for p, r, col, a in getattr(sc, 'glows', []):
        px, py, z = project(p, c, g, fov)
        if z < 0.15:
            continue
        R = min(r / (z * th) * H, W * 0.3)
        if R < 2 or px < -R or px > W + R or py < -R or py > H + R:
            continue
        gr = cairo.RadialGradient(px, py, 0, px, py, R)
        gr.add_color_stop_rgba(0, col[0], col[1], col[2], a); gr.add_color_stop_rgba(0.35, col[0], col[1], col[2], a * 0.45)
        gr.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        ctx.set_source(gr); ctx.arc(px, py, R, 0, 2 * math.pi); ctx.fill()
    ctx.restore()


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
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


def music(total, swell_at, bpm=102):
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
            if True:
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
        a = music(total, sum(D[:14]) - 0.6) * 0.9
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
