# STORY SPINE (episode 021, mood: FUNNY)
# Rule: in this town, every time you do something cringe, you pay for it (money leaves your account; the bank has a
#   public CRINGE BOARD). Ripple: dad jokes cost $20 so dads are broke; the mayor waved back at the wrong guy -> recession.
# HERO: Priya, 16, the richest girl in town. WANT: to dance in the winter talent show.
# FLAW: terrified of looking cringe - she hasn't smiled since 2019 (smiling is a risk), never tries anything.
# PARTNER (own POV): Doug, the town duck mascot, the poorest man in town (one cringe from rock bottom, -999,998) and
#   the happiest; he just loves making kids laugh. Unlikely two-hander: the richest girl and the poorest duck.
# STAKES: she loses the one thing she wants to do; being "perfect" keeps her alone.
# THE TURN: her careful, flawless, zero-cringe routine lands with nobody ("chat, nobody felt a thing" - NPC). Backstage,
#   Doug's silly duck dance makes one sad kid laugh.
# THE CHOICE: she grabs the spare duck head and does the duck dance on the big screen - her whole fortune drains live.
# CHANGE: she smiles for the first time since 2019; at the end she smiles daily even though it costs $40 a pop.
# PLANTS: (1) Doug is one cringe from rock bottom (-$999,998) -> he hits -999,999 and the 1971 six-digit board flips
#   him to +$999,999. (2) no smiles since 2019 -> she smiles. (3) the mayor's wave caused a recession -> the mayor tries
#   the duck dance: recession again (final line callback).
# THEME: the things worth doing usually look silly (never said aloud).
# BUTTON: "The mayor tried the duck dance. Recession."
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

OUT = 'ep25'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = [
 "In this town, every time you do something cringe, you pay for it.",
 "Dad jokes cost twenty bucks. Dads are broke.",
 "The mayor waved back at the wrong guy. Recession.",
 "Priya's the richest girl in town. No smiles since 2019.",
 "Doug, the town duck, is one cringe from rock bottom.",
 "Priya secretly wanted to dance. Doug taught her at midnight.",
 "Every stumble cost her. She lost a car on one spin.",
 "Show night, she was flawless. Chat, nobody felt a thing.",
 "Backstage, Doug was duck dancing for one sad kid.",
 "So Priya grabbed the duck head.",
 "Two ducks. Big screen. Her fortune drained live.",
 "And for the first time since 2019, she smiled.",
 "Then Doug hit rock bottom, and the scoreboard flipped.",
 "It's from 1971. Six digits.",
 "Doug's rich now. Priya smiles daily.",
 "The mayor tried the duck dance. Recession.",
]
N = len(LINES)
SPLIT = {0: 8, 1: 4, 2: 7, 3: 5, 4: 3, 5: 4, 6: 3, 7: 4, 8: 4, 10: [1, 3], 11: 6, 12: 4, 13: 2, 14: 2, 15: 5}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.8) * FPS) / FPS
PAUSE = {11: 0.9}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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
    sp = SPLIT[i] if isinstance(SPLIT[i], (list, tuple)) else [SPLIT[i]]
    return round((WT[i][sp[part - 1]][1] - 0.05) * FPS) / FPS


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





# ================================================================ EPISODE 021 — story section
# Episode 021 "Six digits" [funny]: every time you do something cringe, you pay for it.
PRIYA = dict(skin='#a8693f', shirt='#ffffff', jacket='#f5c518', pants='#f4f2ec', hat='long', hair='#1a1410')
DOUGF = dict(skin='#ffd23f', shirt='#ffd23f', pants='#ffd23f', shoes='#f2932a', hat='beanie', hatcol='#ffd23f', hair='#ffd23f')
MAYOR = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#1c1c1e', pants='#1c1c1e', hat='tophat', hatcol='#1c1c1e', hair='#9a9a9a')
KIDG = dict(skin='#f2c9a8', shirt='#2ecc71', pants='#1f4fa8', hat='cap', hatcol='#ff4d4d', hair='#6b4226')
DAD = dict(skin='#e2a873', shirt='#ff8c1a', pants='#2b3f5c', hat='cap', hatcol='#3a6fb0', hair='#3b2414', jacket='#5a3d2b')
FINGER = dict(skin='#f2c9a8', shirt='#7d3cff', pants='#1f2a44', hat='hair', hair='#e8c26a', glasses=True)
YEL, BILL_ = '#ffd23f', '#f2932a'
CASH, CASH2 = '#5fae4f', '#9fdc86'
VS = vc.VOX_SCALE
TINT = {}
NIGHT = (0.42, 0.48, 0.82)


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def Ry(yaw):
    return rotm(yaw, 0, 0)


def fwd(yaw):
    return Ry(yaw) @ np.array([0.0, 0.0, -1.0])


def at(pos, yaw, s, d):
    return tuple(np.array(pos, float) + Ry(yaw) @ np.array(d, float) * s)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def in_hand(a, dy=0.06, dz=-0.1, side=1):
    h = a['hand%d' % side]
    return (h[0], h[1] + dy, h[2] + dz)


def bub(sc, a, text, dy=0.25):
    tp = a['top']
    label(sc, (tp[0], tp[1] + dy, tp[2]), text, 0.17, kind='bubble')


def clear_area(sc, x0, x1, z0, z1, ymin=0.15):
    """remove small scenery (trees, lamps) from a box so a set piece can stand there."""
    keep = []
    for e in sc.p:
        c = e[4]
        try:
            big = max(np.asarray(e[6], float).ravel()[:3]) > 2.0
        except Exception:
            big = False
        if (not big) and len(c) == 3 and x0 < c[0] < x1 and z0 < c[2] < z1 and c[1] > ymin:
            continue
        keep.append(e)
    sc.p = keep


# ---------------------------------------------------------------- props
def duck_head(sc, pos, s=1.0, yaw=0.0, t=0.0, k=0):
    """the town duck's foam head (big round yellow head, orange bill, googly eyes, a tuft)."""
    c = np.array(pos, float) + np.array([0, 0.06 * s + 0.015 * math.sin(t * 9 + k), 0])
    R = Ry(yaw); f = fwd(yaw); rt = R @ np.array([1.0, 0, 0])
    sc.ell(tuple(c), (0.37 * s, 0.35 * s, 0.35 * s), YEL, SMOOTH, R=R)
    sc.ell(tuple(c + f * 0.33 * s - np.array([0, 0.07 * s, 0])), (0.21 * s, 0.075 * s, 0.17 * s), BILL_, SMOOTH, R=R)
    for sx in (-1, 1):
        e = c + f * 0.27 * s + rt * sx * 0.13 * s + np.array([0, 0.1 * s, 0])
        sc.ell(tuple(e), (0.095 * s, 0.11 * s, 0.06 * s), '#ffffff', SMOOTH, R=R)
        wob = 0.02 * s * math.sin(t * 7 + sx + k)
        sc.ell(tuple(e + f * 0.05 * s + rt * wob - np.array([0, 0.02 * s, 0])), (0.045 * s, 0.05 * s, 0.02 * s), '#1a1a1e', SMOOTH, R=R)
    for j, dx in enumerate((-0.05, 0.03)):
        sc.ell(tuple(c + np.array([0, 0.36 * s, 0]) + rt * dx * s), (0.04 * s, 0.1 * s, 0.03 * s), YEL, SMOOTH,
               R=R @ rotm(0, 0, 0.4 - j * 0.7))


def doug(sc, pos, s=0.95, yaw=0.0, t=0.0, head=True, k=0, **kw):
    """Doug in the duck suit (yellow body, orange feet, white belly, tail feather)."""
    kk = dict(DOUGF); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    V(sc, at(pos, yaw, s, (0, 1.32, -0.235)), (0.6 * s, 0.62 * s, 0.01), '#fff6d0', R=Ry(yaw))          # belly patch
    sc.ell(at(pos, yaw, s, (0, 1.0, 0.3)), (0.18 * s, 0.12 * s, 0.12 * s), YEL, SMOOTH, R=Ry(yaw))     # tail
    if head:
        duck_head(sc, a['head'], s, yaw, t, k)
    return a


def priya(sc, pos, s=0.9, yaw=0.0, t=0.0, duckhead=False, shades=False, **kw):
    kk = dict(PRIYA); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    V(sc, at(pos, yaw, s, (0, 1.7, -0.245)), (0.26 * s, 0.05 * s, 0.01), GOLD, R=Ry(yaw))           # gold chain
    if shades:
        V(sc, at(a['head'], yaw, s, (0, 0.05, -0.27)), (0.48 * s, 0.1 * s, 0.03 * s), '#1c1c22', 'metal', R=Ry(yaw))
    if duckhead:
        duck_head(sc, a['head'], s * 0.97, yaw, t, 3)
    return a


def bill(sc, p, k=0, t=0.0, s=1.0, spin=True):
    R = rotm(t * 5 + k, 0.6 * math.sin(t * 4 + k), 0.4 * math.sin(t * 3 + k * 2)) if spin else rotm(k, 0, 0)
    sc.box(p, (0.12 * s, 0.006 * s, 0.06 * s), CASH, SMOOTH, round_=0.004, R=R)
    sc.box(tuple(np.array(p) + R @ np.array([0, 0.007 * s, 0])), (0.035 * s, 0.002, 0.03 * s), CASH2, SMOOTH, round_=0.002, R=R)


def cash_fly(sc, p, t, n=8, seed=0, t0=0.0, sp=1.0, life=1.3):
    """bills bursting out of someone and fluttering away (money leaving the account)."""
    if t < t0:
        return
    rng = np.random.default_rng(seed)
    for k in range(n):
        d0 = k * life / n
        age = ((t - t0) * sp + d0) % life if (t - t0) > d0 else None
        if age is None:
            rng.random(); rng.random(); continue
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0.5, 1.1)
        q = (p[0] + math.cos(a) * r * age, p[1] + 1.3 * age - 0.35 * age * age, p[2] + math.sin(a) * r * 0.5 * age)
        bill(sc, q, k, t, 1.1)


def money_rain(sc, t, n=40, xr=(-3, 3), zr=(-2, 2), top=5.0, seed=0, sp=1.4):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, z, v, ph = rng.uniform(*xr), rng.uniform(*zr), rng.uniform(0.8, 1.2) * sp, rng.uniform(0, top)
        y = top - ((t * v + ph) % top)
        bill(sc, (x + 0.2 * math.sin(t * 2 + k), y, z), k, t, 1.4)


def scooter(sc, x, y, z, yaw=0.0):
    sc.push((x, y, z), rotm(yaw, 0, 0), 1.0)
    V(sc, (0, 0.14, 0), (1.2, 0.07, 0.34), GOLD, 'metal')
    for wx in (-0.5, 0.5):
        V(sc, (wx, 0.08, 0), (0.18, 0.18, 0.12), '#2a2a30', 'ribs')
    V(sc, (0.55, 0.65, 0), (0.07, 1.05, 0.07), GOLD, 'metal')
    V(sc, (0.55, 1.18, 0), (0.07, 0.07, 0.62), GOLD, 'metal')
    for sz in (-0.3, 0.3):
        V(sc, (0.55, 1.18, sz), (0.09, 0.09, 0.12), '#2a2a30')
    sc.pop()


def money(v):
    v = int(round(v))
    return ('-$' if v < 0 else '$') + f'{abs(v):,}'


def board_rows(state='normal', u=0.0):
    """rows on the town's cringe scoreboard: (name, value, colour)."""
    G, Rd, W_ = (0.45, 1.0, 0.45), (1.0, 0.3, 0.3), (1.0, 0.86, 0.3)
    rows = [('PRIYA', money(988400), G), ('MAYOR', money(1204), W_), ('DADS', money(3), W_), ('DOUG', money(-999998), Rd)]
    if state == 'recession':
        rows[1] = ('MAYOR', money(1204 - 1150 * min(1, u * 2)), Rd)
    if state == 'bottom':
        rows[0] = ('PRIYA', money(0), W_); rows[3] = ('DOUG', money(-999999), Rd)
    if state == 'flip':
        rows[0] = ('PRIYA', money(0), W_)
        rows[3] = ('DOUG', money(-999999) if u < 0.25 else money(999999), Rd if u < 0.25 else G)
    if state == 'after_rec':
        rows = [('DOUG', money(999999), G), ('MAYOR', money(54 - 50 * min(1, u * 2)), Rd), ('PRIYA', money(320), W_), ('DADS', money(3), W_)]
    if state == 'after':
        rows = [('DOUG', money(999999), G), ('MAYOR', money(54), Rd), ('PRIYA', money(320), W_), ('DADS', money(3), W_)]
    return rows


def scoreboard(sc, c, rows, hw=2.0, hh=1.25, title='CRINGE BOARD', tcol=(1.0, 0.86, 0.3), est=True, hl=None, t=0.0):
    x, y, z = c
    sc.box((x, y, z + 0.06), (hw + 0.1, hh + 0.1, 0.06), '#3a3a42', SMOOTH, round_=0.03)
    sc.box((x, y, z), (hw, hh, 0.02), '#121418', SMOOTH, round_=0.01)
    for bx in (-1, 1):
        for by in (-1, 1):
            sc.cyl((x + bx * (hw + 0.03), y + by * (hh + 0.03), z - 0.03), 0.035, 0.02, '#b08d57', SMOOTH, R=rotm(0, math.pi / 2, 0))
    label(sc, (x, y + hh * 0.72, z - 0.04), title, hh * 0.2, tcol)
    n = len(rows)
    for k, (name, val, col) in enumerate(rows):
        yy = y + hh * 0.3 - k * (hh * 1.25 / max(n, 1))
        if hl == k:
            sc.box((x, yy, z - 0.025), (hw * 0.95, hh * 0.13, 0.004), '#3a1418' if col[1] < 0.5 else '#123a18', SMOOTH, round_=0.01)
        label(sc, (x - hw * 0.55, yy, z - 0.04), name, hh * 0.16, (0.9, 0.9, 0.92))
        label(sc, (x + hw * 0.38, yy, z - 0.04), val, hh * 0.17, col)
    if est:
        sc.box((x + hw * 0.62, y - hh - 0.2, z - 0.02), (0.36, 0.09, 0.015), '#c9a24a', SMOOTH, round_=0.01)
        label(sc, (x + hw * 0.62, y - hh - 0.2, z - 0.045), 'EST. 1971', 0.11, (0.3, 0.2, 0.05))


BANK_Z = 5.55


def bank(sc, t, rows=None, title='CRINGE BOARD', tcol=(1.0, 0.86, 0.3), hl=None):
    sc.box((0, 2.85, BANK_Z + 0.6), (3.4, 2.85, 0.6), '#efe6d2', SMOOTH, round_=0.02)            # facade
    sc.box((0, 5.8, BANK_Z + 0.5), (3.6, 0.22, 0.75), '#d8ccb2', SMOOTH, round_=0.02)          # cornice
    label(sc, (0, 5.2, BANK_Z - 0.08), 'TOWN BANK', 0.36, (0.35, 0.28, 0.15))
    for x in (-3.0, 3.0):
        sc.cyl((x, 2.8, BANK_Z - 0.25), 0.2, 2.8, '#f8f3e8', SMOOTH, round_=0.02)
    sc.box((0, 0.12, BANK_Z - 0.35), (3.6, 0.12, 0.4), '#d6cdbb', SMOOTH, round_=0.01)          # steps
    sc.box((0, 0.9, BANK_Z - 0.02), (0.6, 0.9, 0.04), '#6a4a2a', SMOOTH, round_=0.02)           # door
    scoreboard(sc, (0, 3.45, BANK_Z - 0.06), rows or board_rows(), 2.2, 1.3, title, tcol, hl=hl, t=t)


def plaza(sc, t, seed, rows=None, title='CRINGE BOARD', tcol=(1.0, 0.86, 0.3), hl=None, kids=True):
    suburb(sc, t, seed, plaza=True)
    clear_area(sc, -4.0, 4.0, 3.2, 4.15)
    town_life(sc, t, seed, cars=False, kids=kids, benches=False)
    clear_area(sc, -4.0, 4.0, 4.6, 7.0, ymin=-1)
    bank(sc, t, rows, title, tcol, hl)


def bench_dads(sc, x, z, t):
    bench(sc, x, z)


def wall(sc, c, half, col):
    sc.box(c, half, col, SMOOTH, round_=0.0)


def gym(sc, t):
    wall(sc, (0, -0.05, 0), (7, 0.05, 6), '#d9a565')                                   # wood floor
    for k in range(-6, 7):
        V(sc, (k * 0.9, 0.003, 0), (0.02, 0.004, 11.5), '#c08f52')
    V(sc, (0, 0.006, 1.0), (6.0, 0.004, 0.06), '#ffffff'); V(sc, (0, 0.006, -3.5), (6.0, 0.004, 0.06), '#ffffff')
    sc.ell((0, 0.006, 1.0), (1.3, 0.003, 1.3), '#e8322b', SMOOTH)
    sc.ell((0, 0.008, 1.0), (1.2, 0.003, 1.2), '#d9a565', SMOOTH)
    wall(sc, (0, 3.0, 3.6), (7, 3.0, 0.1), '#c9d3e0')                                  # back wall
    wall(sc, (0, 0.6, 3.48), (7, 0.6, 0.02), '#3a6fb0')                                # wainscot
    for x in (-6.0, 6.0):
        wall(sc, (x, 3.0, 0), (0.1, 3.0, 6), '#c9d3e0')
    signboard(sc, (-2.6, 4.2, 3.45), 1.0, 0.32, '#1f4fa8', 'GYM', (1, 1, 1), 0.42)
    signboard(sc, (2.4, 4.3, 3.45), 1.5, 0.36, YEL, 'GO DUCKS', (0.2, 0.15, 0.05), 0.36)
    sc.box((0, 3.3, 3.3), (0.9, 0.6, 0.04), '#ffffff', SMOOTH, round_=0.02)              # hoop board
    sc.cyl((0, 2.8, 2.95), 0.32, 0.02, '#ff6a1a', SMOOTH, round_=0.01)
    sc.cyl((3.3, 2.4, 3.42), 0.36, 0.03, '#ffffff', SMOOTH, R=rotm(0, math.pi / 2, 0))   # clock
    label(sc, (3.3, 2.4, 3.36), '12:00', 0.14, (0.1, 0.1, 0.1))
    for k in range(3):                                                                 # bleachers (left)
        wall(sc, (-4.6, 0.25 + k * 0.4, 1.0 + k * 0.6), (1.0, 0.25 + k * 0.4, 0.3), '#8a6a4a')
    for k, x in enumerate((-2.0, 1.6, 2.6)):
        sc.ell((x, 0.18, 2.6 - k * 0.3), (0.18, 0.18, 0.18), '#ff7a1a', SMOOTH)              # balls
    sc.box((-1.5, 4.9, 3.4), (0.5, 0.4, 0.02), '#11182a', SMOOTH, round_=0.0)            # high windows (night)
    sc.box((1.5, 4.9, 3.4), (0.5, 0.4, 0.02), '#11182a', SMOOTH, round_=0.0)
    for k in range(5):
        V(sc, (-1.8 + 0.15 * k, 5.0 + 0.1 * (k % 2), 3.37), (0.03, 0.03, 0.01), '#fff6c8', glow=True)


def priya_room(sc, t):
    room(sc, '#f3c9d8', '#c8a27a', w=3.4, d=3.0)
    V(sc, (-1.9, 0.3, 2.0), (2.0, 0.6, 1.4), '#ffffff', 'plank')                        # bed
    V(sc, (-1.9, 0.68, 1.9), (1.9, 0.16, 1.2), '#f5c518', 'stripe', '#e0a500')
    V(sc, (-2.6, 0.8, 2.4), (0.5, 0.18, 0.4), '#ffffff')
    V(sc, (1.9, 1.6, 2.92), (1.2, 2.2, 0.06), GOLD, 'metal')                            # mirror
    V(sc, (1.9, 1.6, 2.88), (1.0, 2.0, 0.02), '#cfe8f5', 'clean')
    signboard(sc, (0.0, 2.6, 2.95), 0.6, 0.4, '#ffffff', 'TALENT SHOW', (0.8, 0.2, 0.4), 0.13)
    label(sc, (0.0, 2.45, 2.9), 'sign up: ???', 0.09, (0.3, 0.3, 0.3))
    for k in range(3):                                                                 # money stacks
        V(sc, (2.8, 0.15 + 0.12 * k, 1.6), (0.5, 0.12, 0.3), CASH, 'plain')
    V(sc, (-0.6, 0.5, 2.6), (0.6, 1.0, 0.4), '#ffffff', 'plank')                        # dresser
    V(sc, (-0.6, 1.2, 2.6), (0.18, 0.4, 0.18), GOLD, 'metal')                           # trophy


def auditorium(sc, t, screen_rows=None, screen_title='LIVE', screen_col=(1.0, 0.3, 0.3)):
    wall(sc, (0, -0.05, -1.0), (7, 0.05, 8), '#5a2a2e')                                # carpet
    wall(sc, (0, 0.3, 1.8), (4.2, 0.3, 1.4), '#8b5a2b')                                # stage platform
    wall(sc, (0, 0.61, 1.8), (4.2, 0.01, 1.4), '#a3703a')
    wall(sc, (0, 3.2, 3.3), (5.0, 3.2, 0.1), '#a3161a')                                # curtain backdrop
    for k in range(-9, 10):
        V(sc, (k * 0.5, 3.2, 3.18), (0.06, 6.3, 0.02), '#8a1014')
    for x in (-4.4, 4.4):
        wall(sc, (x, 3.2, 1.4), (0.5, 3.2, 0.15), '#a3161a')                           # side curtains
    wall(sc, (0, 6.2, 2.6), (5, 0.4, 0.15), '#7a0c10')                                 # valance
    wall(sc, (0, 3.0, -8.5), (7, 3.0, 0.1), '#3a2a3a')                                 # back wall
    for x in (-6.5, 6.5):
        wall(sc, (x, 3.0, -2.5), (0.1, 3.0, 6), '#4a3040')
    signboard(sc, (0, 5.6, 3.15), 1.6, 0.3, YEL, 'WINTER TALENT SHOW', (0.3, 0.1, 0.05), 0.24)
    if screen_rows is not None:
        scoreboard(sc, (0, 3.7, 3.05), screen_rows, 1.55, 0.95, screen_title, screen_col, est=False)
    sc.ell((0, 0.625, 1.7), (1.6, 0.004, 1.0), '#fff2b8', EMIT)                       # spotlight pool


def audience(sc, t, seed, mood='flat', z0=-1.2, rows=3, react=None, cols=(-3.0, -1.8, -0.6, 0.6, 1.8, 3.0), skip=()):
    rng = np.random.default_rng(seed)
    for r in range(rows):
        z = z0 - r * 1.25
        for j, x in enumerate(cols):
            p = rperson(rng)
            if (r, j) in skip:
                continue
            kw = dict(mood=mood, arm=0.1, look=(-x * 0.08, 0.2))
            if react:
                kw = react(t, r * 7 + j)
            seated(sc, noob, x + 0.25 * (r % 2), 0.0, z, math.pi, s=0.8, col='#7a1f2b', **kw, **p)


def chair(sc, x, y, z, yaw=0.0, col='#c0392b'):
    sc.push((x, y, z), Ry(yaw), 1.0)
    sc.box((0, 0.52, 0), (0.3, 0.04, 0.28), col, SMOOTH, round_=0.02)
    sc.box((0, 0.95, 0.27), (0.3, 0.4, 0.035), col, SMOOTH, round_=0.02)
    for sx in (-0.25, 0.25):
        for sz in (-0.22, 0.22):
            sc.box((sx, 0.22, sz), (0.025, 0.22, 0.025), '#2a2a30', SMOOTH, round_=0.01)
    sc.pop()


def seated(sc, fn, x, y, z, yaw, s=0.9, col='#3a6fb0', chair_on=True, seat=0.56, **kw):
    if chair_on:
        chair(sc, x, y, z, yaw, col)
    p = np.array([x, y + seat - 3 * 0.23 * s + 0.02, z]) - fwd(yaw) * 0.05
    return fn(sc, tuple(p), s, yaw, sit=True, **kw)


def backstage(sc, t):
    wall(sc, (0, -0.05, 0), (6, 0.05, 6), '#4a3a30')
    wall(sc, (0, 3.0, 2.6), (6, 3.0, 0.1), '#6e4a3c')                                  # brick wall
    for r in range(12):
        for k in range(-12, 13):
            V(sc, (k * 0.5 + (0.25 if r % 2 else 0), 0.2 + r * 0.42, 2.49), (0.46, 0.38, 0.01), '#7c5444')
    wall(sc, (-3.2, 3.0, 0.4), (0.4, 3.0, 2.2), '#a3161a')                             # curtain edge (stage side)
    for k in range(5):
        V(sc, (-2.82, 3.0, -1.6 + k * 0.9), (0.04, 6.0, 0.08), '#8a1014')
    for k, (x, z, w_) in enumerate(((1.6, 1.6, 0.5), (2.5, 1.9, 0.4), (2.0, 2.0, 0.35))):
        V(sc, (x, w_, z), (w_ * 2, w_ * 2, w_ * 2), '#a0784a', 'plank')                 # crates
    V(sc, (-1.4, 1.2, 2.2), (0.06, 2.4, 0.06), '#2a2a30', 'metal')                      # costume rack
    V(sc, (-0.6, 2.3, 2.2), (1.7, 0.05, 0.05), '#2a2a30', 'metal')
    for k, c_ in enumerate(('#7d3cff', '#2ecc71', '#ff8fd1')):
        V(sc, (-1.1 + k * 0.45, 1.75, 2.2), (0.36, 1.0, 0.2), c_)
    signboard(sc, (0.9, 3.4, 2.47), 1.0, 0.25, '#1c1c1e', 'BACKSTAGE  -  QUIET', (1, 0.9, 0.4), 0.17)
    for k in range(4):
        V(sc, (2.6 + 0.3 * k, 4.0, 2.46), (0.2, 0.2, 0.01), '#fff6c8', glow=True)       # mirror bulbs


# ---------------------------------------------------------------- shots
DIST = {(0, 0): 1.0, (0, 1): 1.5, (1, 0): 1.7, (1, 1): 1.6, (2, 0): 1.45, (2, 1): 1.3, (3, 0): 1.4, (3, 1): 2.0,
        (4, 0): 1.45, (4, 1): 1.3, (5, 0): 1.4, (5, 1): 1.3, (6, 0): 1.5, (6, 1): 1.0, (7, 0): 1.0, (7, 1): 1.0,
        (8, 0): 1.4, (8, 1): 1.6, (9, 0): 1.6, (10, 0): 1.0, (10, 1): 1.3, (10, 2): 1.3, (11, 0): 1.7, (11, 1): 1.6,
        (12, 0): 1.6, (12, 1): 1.3, (13, 0): 2.2, (13, 1): 1.0, (14, 0): 1.5, (14, 1): 2.0, (15, 0): 1.6, (15, 1): 1.4}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.0)

    def b(t):
        sc, c, g, fov = inner(t)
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
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        key = (i, part)
        F = FRONT_Z
        # ---------------- 0: the rule
        if key == (0, 0):
            plaza(sc, t, 0)
            crowd(sc, t, 1, n=22, xr=(-8, 8), pets=0.6, far=4.5, avoid=(0.6, 1.8, 0))
            priya(sc, (0.9, 0.12, F), 0.92, -0.25, t, shades=True, mood='flat', arm=0.1, look=(-0.3, 0.1))
            return (sc,) + zoom_in(t, dur, (0.4, 2.6, -8.2), (0.3, 2.4, 1.5))
        if key == (0, 1):
            street(sc, t, 2); crowd(sc, t, 3, n=14, xr=(-7, 7), pets=0.5, near=1.0)
            a = noob(sc, (-0.4, 0.12, F), 0.95, 0.25, mood='smug', lid=0.4 if (t * 3) % 1 < 0.4 else 0.0,
                     look=(0.3, 0.1), pose='point', **FINGER)
            cash_fly(sc, (a['head'][0], 1.2, F - 0.2), t, 9, 4, 0.15)
            rng = np.random.default_rng(5)
            noob(sc, (1.3, 0.12, F + 0.1), 0.9, -0.5, mood='flat', look=(-0.6, 0), pose='facepalm', **rperson(rng))
            return (sc,) + cam((0.3, 2.0, -6.2), (0.3, 1.6, F), t, dur, 0.15, 0.008, 48)
        # ---------------- 1: dad jokes
        if key == (1, 0):
            street(sc, t, 6); crowd(sc, t, 7, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            a = noob(sc, (-0.5, 0.12, F), 0.95, 0.35, mood='smile', talk=speak(t), look=(0.5, 0.1), arm=0.1, arm2=1.3, **DAD)
            noob(sc, (0.9, 0.12, F - 0.1), 0.72, -0.4, mood='flat', lid=0.4, look=(-0.5, 0.2),
                 pose='facepalm' if t > 0.5 else None, **KIDG)
            cash_fly(sc, (-0.5, 1.1, F - 0.2), t, 8, 8, 0.6)
            if t > 0.2:
                bub(sc, a, 'ducks watch... duckumentaries')
            return (sc,) + cam((0.2, 2.0, -5.6), (0.2, 1.6, F), t, dur, 0.18, 0.008, 48)
        if key == (1, 1):
            street(sc, t, 9, kids=False); crowd(sc, t, 10, n=10, xr=(-7, 7), pets=0.5, near=1.0)
            V(sc, (0.0, 0.5, F + 0.45), (4.2, 0.08, 0.5), '#8a5a33', 'plank')
            V(sc, (0.0, 0.88, F + 0.68), (4.2, 0.3, 0.06), '#8a5a33', 'plank')
            for lx in (-1.9, 1.9):
                V(sc, (lx, 0.3, F + 0.45), (0.08, 0.36, 0.4), '#2a2a30', 'metal')
            for k, x in enumerate((-1.3, 0.0, 1.3)):
                p = dict(DAD, shirt=['#3a6fb0', '#ff8c1a', '#2ecc71'][k], hatcol=['#e8322b', '#3a6fb0', '#222222'][k],
                         jacket=[None, '#5a3d2b', '#1c1c1e'][k], skin=['#f2c9a8', '#e2a873', '#8a5a3a'][k])
                seated(sc, noob, x, 0.0, F + 0.45, 0.0, s=0.88, chair_on=False, mood='sad', arm=0.35, arm2=0.35,
                       look=(0.15 * math.sin(t * 2 + k), -0.3), **p)
                for sx in (-1, 1):                                                  # empty pockets turned out
                    V(sc, (x + sx * 0.3, 0.68, F + 0.2), (0.1, 0.14, 0.04), '#f4f2ec')
            sc.cyl((0.0, 0.25, F - 0.35), 0.16, 0.2, '#cfe8f5', SMOOTH)                     # tip jar
            label(sc, (0.0, 0.28, F - 0.52), 'DAD FUND', 0.07, (0.2, 0.2, 0.2))
            bill(sc, (0.02, 0.1, F - 0.35), 0, 0, 1.0, spin=False)
            vc.dog(sc, (2.3, 0.12, F - 0.1), 0.7, -0.4, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, mood='sad')
            return (sc,) + cam((0.0, 1.6, -5.4), (0.0, 1.45, F), t, dur, 0.15, 0.006, 46)
        # ---------------- 2: the mayor's wave
        if key == (2, 0):
            plaza(sc, t, 12); crowd(sc, t, 13, n=12, xr=(-8, 8), pets=0.5, near=1.0)
            rng = np.random.default_rng(14)
            noob(sc, (-1.6, 0.12, F), 0.9, -0.9, mood='smile', look=(0.6, 0.1), pose='wave', **rperson(rng))
            m = noob(sc, (0.3, 0.12, F + 0.2), 0.95, 0.5, mood='smile', look=(-0.7, 0.1), pose='wave', **MAYOR)
            V(sc, at((0.3, 0.12, F + 0.2), 0.5, 0.95, (0, 1.35, -0.245)), (0.12, 0.62, 0.01), '#d62828', R=rotm(0.5, 0, 0.5))
            noob(sc, (2.0, 0.12, F + 0.5), 0.9, 0.8, mood='smile', look=(-0.7, 0.1), pose='wave', **rperson(rng))
            if t > 0.3:
                label(sc, (2.0, 2.75, F + 0.5), 'not you, sir', 0.17, kind='bubble')
            return (sc,) + cam((0.1, 2.1, -6.4), (0.1, 1.7, F + 0.2), t, dur, 0.15, 0.008, 50)
        if key == (2, 1):
            plaza(sc, t, 12, board_rows('recession', u), 'RECESSION', (1.0, 0.3, 0.3), hl=1)
            crowd(sc, t, 15, n=14, xr=(-8, 8), pets=0.4, near=1.0, far=4.5, mood='shock', walking=False)
            m = noob(sc, (0.2, 0.03, 2.4), 0.95, 0.0, mood='shock', look=(0, 0.2), pose='facepalm', **MAYOR)
            V(sc, at((0.2, 0.03, 2.4), 0, 0.95, (0, 1.35, -0.245)), (0.12, 0.62, 0.01), '#d62828', R=rotm(0, 0, 0.5))
            return (sc,) + cam((0.4, 2.5, -2.6), (0.3, 2.8, 4.0), t, dur, 0.12, 0.006, 50)
        # ---------------- 3: Priya, the richest girl
        if key == (3, 0):
            street(sc, t, 16); crowd(sc, t, 17, n=14, xr=(-8, 8), pets=0.6, near=1.0, look_at=(-0.6, 0.1))
            px = -1.6 + 2.6 * u
            scooter(sc, px, 0.0, F, 0.0)
            priya(sc, (px - 0.1, 0.2, F), 0.92, -math.pi / 2 + 0.7, t, shades=True, mood='flat', arm=0.6, arm2=0.6,
                  hold=0.6, look=(-0.3, 0.1))
            sparkle(sc, (px, 1.6, F), t, 8, 0.9, 1.2)
            return (sc,) + swoop((px - 2.6, 1.8, -6.6), (px + 1.2, 2.1, -6.0), (px, 1.5, F), (px, 1.5, F), t, dur, 50, 0.006)
        if key == (3, 1):
            street(sc, t, 18, cars=False); crowd(sc, t, 19, n=10, xr=(-7, 7), pets=0.5, near=1.0)
            priya(sc, (0.25, 0.12, F), 0.92, -0.15, t, mood='flat', lid=0.3, arm=0.1, look=(-0.3, 0.0))
            rng = np.random.default_rng(20)
            k_ = noob(sc, (-1.2, 0.12, F + 0.1), 0.72, 0.5, mood='shock', talk=0.6 + 0.3 * tk(t), look=(0.5, 0.2),
                      pose='dance', **KIDG)
            if t > 0.4:
                bub(sc, k_, 'bro. nothing?')
            return (sc,) + cam((0.0, 2.0, -4.6), (-0.2, 1.75, F), t, dur, 0.22, 0.004, 46)
        # ---------------- 4: Doug, the town duck
        if key == (4, 0):
            street(sc, t, 21); crowd(sc, t, 22, n=12, xr=(-8, 8), pets=0.6, near=1.0)
            doug(sc, (0.0, 0.12, F), 0.98, 0.0, t, mood='smile', pose='dance')
            rng = np.random.default_rng(23)
            for k, (x, z) in enumerate(((-1.5, F + 0.2), (1.5, F + 0.1), (-2.6, F + 0.6), (2.5, F + 0.6))):
                kk = rperson(rng); kk.update(hat='cap' if k % 2 else 'hair')
                a = noob(sc, (x, 0.12, z), 0.7, 0.5 if x > 0 else -0.5, mood='smile', look=(-x * 0.3, 0.2),
                         pose='cheer' if k % 2 else 'dance', **kk)
                if k == 0 and t > 0.3:
                    bub(sc, a, 'duck time')
            vc.dog(sc, (0.95, 0.12 + abs(math.sin(t * 8)) * 0.25, F - 0.4), 0.6, -0.3, fur='#f2f2f2', belly='#ffffff',
                   ear='#c98a4b', t=t * 2)
            return (sc,) + swoop((-1.6, 1.7, -6.2), (1.2, 2.1, -6.0), (0, 1.5, F), (0, 1.6, F), t, dur, 50, 0.006)
        if key == (4, 1):
            plaza(sc, t, 24, hl=3)
            crowd(sc, t, 25, n=12, xr=(-8, 8), pets=0.5, near=1.0, far=4.5, walking=True)
            doug(sc, (-0.2, 0.03, 2.8), 0.95, math.pi - 0.25, t, mood='smile', pose='wave')
            return (sc,) + cam((0.4, 1.8, -1.2), (0.8, 2.4, 5.0), t, dur, 0.15, 0.006, 50)
        # ---------------- 5: the secret / midnight lessons
        if key == (5, 0):
            priya_room(sc, t)
            priya(sc, (0.6, 0.0, 1.3), 0.95, 0.0, t, mood='smile' if (t % 1.2) < 0.6 else 'flat', look=(0.1, 0.1),
                  pose='dance' if t < dur * 0.65 else None, arm=0.1)
            return (sc,) + cam((0.3, 2.2, -2.6), (0.4, 1.8, 1.4), t, dur, 0.18, 0.004, 48)
        if key == (5, 1):
            gym(sc, t)
            doug(sc, (-0.9, 0.0, 1.2), 0.98, 0.35, t, mood='smile', pose='dance')
            priya(sc, (1.0, 0.0, 1.0), 0.92, -0.35, t, mood='flat', look=(-0.5, 0.1), pose='dance' if t > 0.4 else 'point')
            return (sc,) + swoop((-1.8, 2.4, -4.6), (0.8, 2.2, -4.0), (0.0, 1.5, 1.1), (0.0, 1.6, 1.1), t, dur, 50, 0.006)
        # ---------------- 6: every stumble cost her
        if key == (6, 0):
            gym(sc, t)
            k = min(1, t / 0.5)
            a = priya(sc, (0.4, 0.0, 1.0), 0.92, -0.2, t, mood='shock', look=(0.2, -0.3), pose='lunge')
            cash_fly(sc, (0.4, 1.3, 0.8), t, 10, 26, 0.25)
            doug(sc, (-1.4, 0.0, 1.4), 0.98, 0.5, t, mood='smile', pose='shrug')
            return (sc,) + cam((0.0, 1.9, -3.4), (-0.2, 1.4, 1.1), t, dur, 0.2, 0.006, 48)
        if key == (6, 1):
            street(sc, t, 27, cars=False, kids=False)
            car(sc, 2.4 + 5.0 * u * u, LANES[0], '#f5c518', 1, t)
            sparkle(sc, (2.4 + 5.0 * u * u, 1.1, LANES[0]), t, 6, 0.9, 1.0)
            priya(sc, (0.3, 0.12, F), 0.92, t * 9, t, mood='flat', arm=1.4, arm2=1.4)
            return (sc,) + cam((0.8, 2.0, -7.0), (0.6, 1.5, -1.2), t, dur, 0.12, 0.006, 50)
        # ---------------- 7: show night
        if key == (7, 0):
            auditorium(sc, t, [('PRIYA', money(612000), (0.45, 1.0, 0.45))], 'LIVE', (1.0, 0.86, 0.3))
            priya(sc, (0.0, 0.62, 1.6), 0.95, 0.0, t, mood='flat', look=(0, 0.1), pose='dance')
            audience(sc, t, 30, 'flat', z0=-1.4, rows=2)
            return (sc,) + cam((0.3, 2.4, -6.0), (0.0, 2.2, 1.6), t, dur, 0.15, 0.005, 46)
        if key == (7, 1):
            auditorium(sc, t)
            def react(t_, k):
                d = dict(mood='flat', lid=0.45, arm=0.1, look=(0.1 * math.sin(k), -0.1))
                if k % 5 == 2:
                    d.update(arm2=1.0, hold=0.8, look=(0, -0.5))
                return d
            audience(sc, t, 31, react=react, z0=-1.4, rows=3)
            rng = np.random.default_rng(32)
            if t > 0.3:
                label(sc, (0.6, 2.4, -1.4), '...mid?', 0.17, kind='bubble')
            return (sc,) + cam((0.4, 2.3, 1.2), (0.2, 1.1, -3.0), t, dur, 0.15, 0.005, 50)
        # ---------------- 8: backstage
        if key == (8, 0):
            backstage(sc, t)
            doug(sc, (0.4, 0.0, 0.8), 0.98, -0.5, t, mood='smile', pose='dance')
            noob(sc, (1.75, 1.0 - 0.69 * 0.7 + 0.02, 1.3), 0.7, -0.4, sit=True, mood='sad', look=(-0.5, -0.2), **KIDG)
            return (sc,) + cam((-0.4, 2.0, -3.2), (0.9, 1.4, 1.0), t, dur, 0.15, 0.006, 48)
        if key == (8, 1):
            backstage(sc, t)
            happy = t > dur * 0.35
            noob(sc, (1.75, 1.0 - 0.69 * 0.7 + 0.02, 1.3), 0.7, -0.4, sit=True, mood='shock' if happy else 'sad',
                 talk=0.5 + 0.4 * tk(t, 0, 16) if happy else 0.0, look=(-0.5, 0.0), arm=0.1,
                 arm2=2.2 + 0.4 * math.sin(t * 9) if happy else 0.1, **KIDG)
            doug(sc, (-0.7, 0.0, 1.2), 0.98, 0.6, t, mood='smile', pose='dance', head=True)
            return (sc,) + cam((0.4, 1.7, -1.6), (1.6, 1.3, 1.3), t, dur, 0.2, 0.004, 46)
        # ---------------- 9: she grabs the duck head
        if key == (9, 0):
            backstage(sc, t)
            a = priya(sc, (-0.6, 0.0, 0.6), 0.95, 0.4 - 0.4 * u, t, mood='flat', look=(-0.4 + 0.5 * u, 0.1), arm=0.1,
                      arm2=0.1 + 0.5 * min(1, u * 2), hold=min(1, u * 2) * 0.5)
            h = in_hand(a, -0.3, -0.12) if u > 0.5 else (1.0, 1.45, 1.6)
            duck_head(sc, h, 0.85, -0.3, 0)
            doug(sc, (2.6, 0.0, 0.4), 0.98, -0.8, t, mood='smile', pose='dance')
            return (sc,) + cam((-0.6, 1.9, -2.6), (-0.1, 1.6, 0.8), t, dur, 0.3, 0.004, 46)
        # ---------------- 10: two ducks, big screen, fortune drains
        if key in ((10, 0), (10, 1), (10, 2)):
            T0 = off
            val = 612000 * max(0.0, 1 - (t + off) / D[10]) ** 1.3
            rows = [('PRIYA', money(val), (1.0, 0.3, 0.3))]
            auditorium(sc, t, rows, 'LIVE', (1.0, 0.3, 0.3))
            doug(sc, (-0.95, 0.62, 1.6), 0.95, 0.15, t, mood='smile', pose='dance')
            priya(sc, (0.95, 0.62, 1.6), 0.92, -0.15, t, duckhead=True, mood='flat', pose='dance')
            if part == 0:
                audience(sc, t, 33, 'shock', z0=-1.4, rows=2)
                confetti(sc, t, 20, (-3, 3), (0.5, 2.5), 5.5, 4)
                return (sc,) + cam((0.2, 2.3, -5.6), (0.0, 2.0, 1.6), t, dur, 0.15, 0.006, 46)
            if part == 1:
                return (sc,) + cam((0.0, 1.5, -1.6), (0.0, 2.6, 2.6), t, dur, 0.15, 0.006, 52)
            audience(sc, t, 34, 'shock', z0=-1.0, rows=1, cols=(-1.2, 1.2))
            return (sc,) + cam((0.0, 2.6, -3.6), (0.0, 3.6, 3.0), t, dur, 0.25, 0.006, 40)
        # ---------------- 11: she smiled (the peak)
        if key == (11, 0):
            auditorium(sc, t)
            a = priya(sc, (0.3, 0.62, 1.5), 0.95, -0.1, t, mood='flat', look=(0.1, 0.1), arm=0.1, arm2=0.5, hold=0.3)
            duck_head(sc, in_hand(a, -0.25, -0.05), 0.8, 0.4, t)
            doug(sc, (-1.4, 0.62, 1.8), 0.95, 0.4, t, mood='smile', arm=0.1, arm2=0.1)
            return (sc,) + cam((0.2, 2.2, -1.9), (0.25, 2.1, 1.5), t, dur, 0.15, 0.003, 44)
        if key == (11, 1):
            auditorium(sc, t)
            sm = t > 0.35
            a = priya(sc, (0.3, 0.62, 1.5), 0.95, -0.1, t, mood='smile' if sm else 'flat', look=(0.1, 0.15), arm=0.1,
                      arm2=0.5, hold=0.3)
            duck_head(sc, in_hand(a, -0.25, -0.05), 0.8, 0.4, t)
            doug(sc, (-1.4, 0.62, 1.8), 0.95, 0.4, t, mood='smile', pose='cheer' if t > 0.9 else None)
            if t > 0.9:
                confetti(sc, t - 0.9, 30, (-2.5, 2.5), (0.2, 2.6), 5.0, 6)
            return (sc,) + cam((0.25, 2.3, -1.6), (0.3, 2.25, 1.5), t, dur, 0.3, 0.002, 40)
        # ---------------- 12: rock bottom -> flip
        if key == (12, 0):
            auditorium(sc, t, board_rows('bottom')[0::3], 'CRINGE BOARD', (1.0, 0.86, 0.3))
            doug(sc, (-0.6, 0.62, 1.7), 0.95, 0.2, t, mood='shock', look=(0, 0.8), arm=0.1)
            priya(sc, (0.9, 0.62, 1.7), 0.92, -0.2, t, mood='smile', look=(-0.3, 0.6), arm=0.1)
            return (sc,) + cam((0.0, 1.3, -2.4), (0.0, 2.8, 2.4), t, dur, 0.15, 0.008, 50)
        if key == (12, 1):
            plaza(sc, t, 35, board_rows('flip', u), hl=3)
            crowd(sc, t, 36, n=16, xr=(-8, 8), pets=0.5, near=1.0, far=4.5, walking=False,
                  mood='shock' if u < 0.3 else None, cheer=u > 0.3, jump=u > 0.3)
            if u > 0.25:
                sparkle(sc, (1.0, 2.5, BANK_Z - 0.3), t, 10, 1.4, 1.6)
            return (sc,) + swoop((-1.6, 2.0, -3.4), (0.8, 2.6, -2.0), (0.2, 2.6, 4.5), (0.6, 2.8, 4.5), t, dur, 50, 0.008)
        # ---------------- 13: from 1971, six digits
        if key == (13, 0):
            plaza(sc, t, 35, board_rows('after'), hl=0)
            vc.bird(sc, (1.6, 4.9, BANK_Z - 0.1), 0.5, -0.3, t=t)
            return (sc,) + cam((1.0, 2.3, 2.2), (1.35, 2.2, BANK_Z), t, dur, 0.2, 0.004, 44)
        if key == (13, 1):
            plaza(sc, t, 37, board_rows('after'), hl=0)
            crowd(sc, t, 38, n=18, xr=(-8, 8), pets=0.6, near=-2.5, far=4.5, cheer=True, jump=True, walking=False,
                  avoid=(0.0, 1.4, 0))
            doug(sc, (0.0, 0.03, -0.6), 0.98, 0.0, t, mood='shock', pose='cheer')
            money_rain(sc, t, 46, (-4, 4), (-3, 2), 5.5, 9)
            return (sc,) + cam((0.2, 2.4, -6.8), (0.0, 2.0, 0.5), t, dur, 0.15, 0.01, 50)
        # ---------------- 14: Doug rich, Priya smiles daily
        if key == (14, 0):
            street(sc, t, 40); crowd(sc, t, 41, n=12, xr=(-8, 8), pets=0.6, near=1.0)
            px = -1.0 + 1.8 * u
            scooter(sc, px, 0.0, F, 0.0)
            doug(sc, (px - 0.1, 0.2, F), 0.95, -math.pi / 2 + 0.7, t, mood='smile', arm=0.6, arm2=2.3 + 0.3 * math.sin(t * 9))
            V(sc, at((px - 0.1, 0.2, F), -math.pi / 2 + 0.7, 0.95, (0, 1.7, -0.245)), (0.3, 0.06, 0.01), GOLD,
              R=Ry(-math.pi / 2 + 0.7))
            for k in range(3):
                vc.dog(sc, (px - 1.0 - 0.7 * k, 0.12 + abs(math.sin(t * 8 + k)) * 0.2, F - 0.1), 0.5, -math.pi / 2,
                       fur=['#d9b27c', '#f2f2f2', '#3b2a20'][k], t=t * 2)
            return (sc,) + swoop((px - 2.0, 1.8, -6.0), (px + 1.0, 2.0, -5.6), (px, 1.5, F), (px, 1.5, F), t, dur, 50, 0.006)
        if key == (14, 1):
            street(sc, t, 42, cars=False); crowd(sc, t, 43, n=12, xr=(-8, 8), pets=0.6, near=1.0)
            a = priya(sc, (0.2, 0.12, F), 0.92, 0.15, t, mood='smile', look=(0.4, 0.1), pose='wave')
            cash_fly(sc, (0.2, 1.4, F - 0.2), t, 5, 44, 0.3, 0.8, 1.6)
            k_ = noob(sc, (1.6, 0.12, F + 0.1), 0.72, -0.5, mood='smile', look=(-0.5, 0.2), pose='wave', **KIDG)
            return (sc,) + cam((0.4, 2.0, -5.0), (0.6, 1.7, F), t, dur, 0.18, 0.006, 46)
        # ---------------- 15: the mayor tries it
        if key == (15, 0):
            plaza(sc, t, 45, board_rows('after'))
            crowd(sc, t, 46, n=16, xr=(-8, 8), pets=0.5, near=-2.5, far=4.5, walking=False, mood='shock', avoid=(0.0, 1.6, 0))
            m = noob(sc, (0.0, 0.12, F), 0.95, 0.0, mood='smug', pose='dance', **MAYOR)
            duck_head(sc, m['head'], 0.95, 0.0, t)
            return (sc,) + cam((0.3, 2.1, -5.8), (0.0, 1.8, F), t, dur, 0.15, 0.008, 50)
        if key == (15, 1):
            plaza(sc, t, 45, board_rows('after_rec', u), 'RECESSION', (1.0, 0.3, 0.3), hl=1)
            crowd(sc, t, 47, n=12, xr=(-8, 8), pets=0.5, near=1.0, far=4.5, walking=False, mood='shock')
            noob(sc, (0.0, 0.03, 2.4), 0.95, 0.0, mood='shock', pose='facepalm', **MAYOR)
            doug(sc, (-1.6, 0.03, 0.4), 0.95, 0.4, t, **laugh(t, 1))
            priya(sc, (1.6, 0.03, 0.4), 0.92, -0.4, t, **laugh(t, 2))
            return (sc,) + cam((0.0, 2.2, -4.2), (0.0, 2.6, 3.0), t, dur, 0.15, 0.006, 50)
        raise ValueError((i, part))
    return b


def splits(i):
    s = SPLIT.get(i)
    if s is None:
        return []
    return list(s) if isinstance(s, (list, tuple)) else [s]


def shots():
    out = []
    for i in range(N):
        bs = [0.0] + [shot_off(i, p + 1) for p in range(len(splits(i)))] + [D[i]]
        for p in range(len(bs) - 1):
            out.append((i, p, bs[p], bs[p + 1] - bs[p]))
    return out


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('-$40', 0.7, 0.24, 0.1, 9, (1.0, 0.3, 0.3), 160, 0.1)],
    (1, 0): [('-$20', 0.28, 0.26, 0.9, 9, (1.0, 0.3, 0.3), 150, -0.1)],
    (1, 1): [('BROKE', 0.5, 0.22, 0.15, 9, (1.0, 0.85, 0.2), 150, -0.06)],
    (3, 0): [('$$$', 0.5, 0.22, 0.3, 9, (0.45, 1.0, 0.45), 170, 0.06)],
    (4, 1): [('-$999,998', 0.5, 0.2, 0.2, 9, (1.0, 0.3, 0.3), 120, -0.05)],
    (6, 0): [('-$5', 0.72, 0.24, 0.3, 9, (1.0, 0.3, 0.3), 150, 0.1)],
    (6, 1): [('-1 CAR', 0.5, 0.22, 0.3, 9, (1.0, 0.3, 0.3), 140, -0.06)],
    (7, 1): [('NPC', 0.5, 0.22, 0.2, 9, (0.6, 0.85, 1.0), 180, -0.06)],
    (11, 1): [('HEART', 0.74, 0.22, 0.5, 9, (1.0, 0.35, 0.5), 110, 0.1)],
    (13, 1): [('+$999,999', 0.5, 0.2, 0.1, 9, (0.45, 1.0, 0.45), 120, -0.05)],
    (14, 0): [('W', 0.74, 0.24, 0.3, 9, (0.45, 1.0, 0.45), 240, 0.12)],
    (14, 1): [('-$40', 0.72, 0.26, 0.3, 9, (1.0, 0.3, 0.3), 120, 0.1)],
    (15, 1): [('L', 0.74, 0.24, 0.3, 9, (1.0, 0.3, 0.3), 240, 0.12)],
}


def night(k=1.0):
    return lambda t, dur: k


TINT[(5, 1)] = night(0.55)
TINT[(6, 0)] = night(0.55)
TINT[(6, 1)] = night(0.9)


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
        tl = t + off
        sc, c, g, fov = build(t)
        tf = TINT.get((i, part))
        if tf:
            k = tf(t, dur)
            if k > 0:
                ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
                ctx.set_source_rgba(1 - (1 - NIGHT[0]) * k, 1 - (1 - NIGHT[1]) * k, 1 - (1 - NIGHT[2]) * k, 1.0)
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
        for n_, (i, part, off, dur) in enumerate(SH):
            f = f'{OUT}/shot{n_:02d}.mp4'
            if not os.path.exists(f):
                b = build_shot(i, part, dur)
                render_scene(f, dur, b, overlay(i, part, off, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        total = sum(D)
        a = music(total, sum(D[:11]) + shot_off(11, 1)) * 0.9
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
