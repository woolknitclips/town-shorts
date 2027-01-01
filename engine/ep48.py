# STORY SPINE (episode 044, mood: WARMING) -- category: SCHOOL / KNOWLEDGE (teaching someone makes you forget it)
# RULE: in this town, every time you teach someone something, you forget it. Ripples: teachers forget everything by
#   June (summer is relearning); driving instructors take the bus; a dad teaches juggling and stares at his own hands.
# HERO: Hank next door, 70s, has ridden his red bike every morning for sixty years (ding ding). WANT: keep the one thing
#   he's proud of. FLAW: he hoards it - "never teach, never lose", a NO LESSONS sign; says "tomorrow" every day.
# OTHER SIDE: his granddaughter Mina, eight, the last kid on training wheels. She wants him, specifically, to teach her.
# STAKES: Mina stops asking (she puts the bike away) - he is losing her, not the bike.
# THE TURN (8-11): his loophole (ride by slowly, she'll learn by watching) fails - she just becomes an elite watcher;
#   she stops asking. In the garage he finds a 1962 photo: his grandpa holding his seat, running. Grandpa never rode
#   again after that day - and he was grinning. Teaching was never losing.
# THE CHOICE (12): Hank holds her seat, runs, lets go - and gives away his sixty years of riding (held beat).
# CHANGE (13-15): Mina reaches the corner; Hank can't ride anymore (tips gently into a hedge, smiling). Now they ride a
#   tandem: she steers, he rings the bell. NO LESSONS sign gone.
# PLANTS: (1) the bell, "ding ding" (2) -> he rings it on the tandem (14). (2) Mina taught the dog to sit, so she eats
#   dinner standing (5) -> she rides standing on the pedals; the dog sits in the basket - "somebody has to" (15).
#   (3) grandpa holding the seat in the photo (10) -> Hank holds Mina's seat (12).
# THEME (never said): what you give away is the part of you that keeps going.
# SETUP/JOKE: 0 S, 1 J, 2 J (ding ding), 3 J, 4 S, 5 J, 6 J (unc), 7 S, 8 J, 9 S (turn), 10 S, 11 J/heart (chat), 12 CHOICE
#   + held beat, 13 J, 14 J, 15 J button.
# TRENDS (Dec 2026 search): "unc" (an old guy acting old), "chat" (narrator talks to chat), "aura" (+1000 AURA sticker).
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

OUT = 'ep48'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time you teach someone something, you forget it.',
         'Teachers forget everything by June. Driving instructors take the bus.',
         'Hank next door rides his red bike every morning. Ding ding.',
         'His motto: never teach, never lose.',
         'His granddaughter Mina, eight, still has training wheels.',
         'She taught the dog to sit. Now she eats dinner standing.',
         'Every day she asked. Unc said tomorrow.',
         "His loophole: ride by slowly. She'd just watch.",
         "Now she's the best watcher in town.",
         'Then she stopped asking.',
         "In the garage, a photo. 1962. Grandpa, holding Hank's seat.",
         'Grandpa never rode again. Chat, he was grinning.',
         'So Hank held the seat. Ran. Let go.',
         'Mina reached the corner. Hank forgot how to ride.',
         'Now they ride a tandem. She steers. He rings the bell.',
         'The dog sits in the basket. Somebody has to.']
N = len(LINES)
SPLIT = {0: 8, 1: 5, 2: 9, 3: 2, 4: 4, 5: 6, 6: 4, 7: 5, 10: 5, 11: 4, 12: 5, 13: 4, 14: 7, 15: 6}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {12: 0.9}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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
HANK = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#2e5a88', pants='#6b5a48', hat='cap', hatcol='#c0392b', hair='#e9e7e3',
            glasses=True)
MINA = dict(skin='#a8693f', shirt='#ffd23f', pants='#7d3cff', hat='bun', hair='#1a1410')
GRAMPS = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#5a3d2b', pants='#3a3a3a', hat='hair', hair='#9a9a9a', glasses=True)
LIL_HANK = dict(skin='#f0c8a8', shirt='#f4f1ea', stripes='#c0392b', pants='#2b3f5c', hat='cap', hatcol='#c0392b', hair='#6b4226')
MOM = dict(skin='#a8693f', shirt='#14b8a6', pants='#2b3f5c', hat='long', hair='#1a1410')
DAD = dict(skin='#f0c8a8', shirt='#ff8c1a', pants='#3a3a3a', hat='hair', hair='#6b4226')
TEACH = dict(skin='#e2a873', shirt='#7d3cff', pants='#2a2a30', hat='bun', hair='#c94d1a', glasses=True)
INSTR = dict(skin='#6e4429', shirt='#1f8fff', pants='#2a2a30', hat='cap', hatcol='#ffffff', hair='#111111')
JDAD = dict(skin='#f5cd8f', shirt='#2ecc71', pants='#1f2a44', hat='hair', hair='#3b2414')
JKID = dict(skin='#f5cd8f', shirt='#ff4d4d', pants='#1f4fa8', hat='cap', hatcol='#ffd23f', hair='#3b2414')
DOGC = dict(fur='#c98a4b', belly='#f3dcb8', ear='#7c4f28')
RED = '#d62828'
KS = 0.72                         # kid scale
VS = vc.VOX_SCALE
SEPIA = (1.0, 0.84, 0.6)
EVE = (1.0, 0.8, 0.66)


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


def tube(sc, a, b, col, r=0.026):
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0)
    L = math.hypot(b[0] - a[0], b[1] - a[1]) / 2
    sc.box(m, (L, r, r), col, PLASTIC, round_=r * 0.5, R=rotm(0, 0, math.atan2(b[1] - a[1], b[0] - a[0])))


def wheel(sc, wx, r, spin, wy=None):
    wy = r if wy is None else wy
    sc.cyl((wx, wy, 0), r, 0.028, '#1c1c1e', PLASTIC, round_=0.02, R=rotm(0, math.pi / 2, 0))
    sc.cyl((wx, wy, 0), r * 0.72, 0.032, '#d0d4da', PLASTIC, round_=0.01, R=rotm(0, math.pi / 2, 0))
    for k in range(3):
        sc.box((wx, wy, 0), (r * 0.68, 0.008, 0.008), '#7a7f88', PLASTIC, round_=0.004, R=rotm(0, 0, spin + k * math.pi / 3))
    sc.cyl((wx, wy, 0), 0.035, 0.045, '#5a5f68', PLASTIC, round_=0.01, R=rotm(0, math.pi / 2, 0))


def bike(sc, pos, yaw, s=1.0, col=RED, spin=0.0, training=False, tandem=False, basket=False, bell=True, roll=0.0):
    """a bicycle along local +x (front). Returns world positions of seats (front first) and the bell."""
    sc.push(pos, rotm(yaw, 0, roll), s)
    out = {}
    if not tandem:
        R_, BB, S, Hd, F = (-0.42, 0.3), (0.0, 0.32), (-0.15, 0.62), (0.3, 0.62), (0.42, 0.3)
        segs = [(R_, BB), (BB, Hd), (S, Hd), (R_, S), (BB, S), (Hd, F)]
        seats = [(-0.18, 0.72)]
        bar = (0.36, 0.94)
        bbs = [BB]
    else:
        R_, B1, B2, S1, S2, Hd, F = (-0.85, 0.3), (-0.3, 0.32), (0.3, 0.32), (-0.45, 0.62), (0.15, 0.62), (0.65, 0.62), (0.85, 0.3)
        segs = [(R_, B1), (B1, B2), (B2, Hd), (S1, S2), (S2, Hd), (R_, S1), (B1, S1), (B2, S2), (Hd, F)]
        seats = [(0.12, 0.72), (-0.48, 0.72)]
        bar = (0.71, 0.94)
        bbs = [B1, B2]
        tube(sc, S2, (0.2, 0.92), col)                                                # rear rider's bar stem
        sc.box((0.2, 0.92, 0), (0.025, 0.025, 0.2), '#1c1c1e', SMOOTH, round_=0.01)
    for wx in (R_[0], F[0]):
        wheel(sc, wx, 0.3, spin)
    for a, b in segs:
        tube(sc, a, b, col)
    tube(sc, Hd, bar, col)
    sc.box((bar[0], bar[1], 0), (0.025, 0.025, 0.24), '#1c1c1e', SMOOTH, round_=0.01)          # handlebar
    for sz in (-0.22, 0.22):
        sc.box((bar[0], bar[1], sz), (0.03, 0.03, 0.05), '#f4f1ea', SMOOTH, round_=0.01)
    for sx, sy in seats:
        sc.box((sx, sy, 0), (0.12, 0.03, 0.06), '#1c1c1e', SMOOTH, round_=0.025)
    out['seats'] = [sc._w((sx, sy + 0.03, 0)) for sx, sy in seats]
    for bb in bbs:                                                                          # cranks + pedals
        a = spin * 0.6
        for sg, sz in ((1, -0.08), (-1, 0.08)):
            dx, dy = 0.13 * math.cos(a) * sg, 0.13 * math.sin(a) * sg
            sc.box((bb[0] + dx / 2, bb[1] + dy / 2, sz), (0.07, 0.015, 0.015), '#5a5f68', PLASTIC, round_=0.006,
                   R=rotm(0, 0, a))
            sc.box((bb[0] + dx, bb[1] + dy, sz * 1.6), (0.05, 0.015, 0.04), '#2a2a30', SMOOTH, round_=0.006)
    if bell:
        sc.ell((bar[0], bar[1] + 0.04, -0.13), (0.045, 0.035, 0.045), '#d8dde4', PLASTIC)
        out['bell'] = sc._w((bar[0], bar[1] + 0.1, -0.13))
    if basket:
        bx = F[0] - 0.02
        sc.box((bx, 0.86, 0), (0.16, 0.1, 0.15), '#c8a46a', SMOOTH, round_=0.02)
        for k in range(3):
            sc.box((bx, 0.8 + 0.06 * k, -0.152), (0.16, 0.008, 0.004), '#8a6a3a', SMOOTH, round_=0.002)
        out['basket'] = sc._w((bx, 0.92, 0))
    if training:
        for sz in (-0.22, 0.22):
            sc.box((R_[0], 0.22, sz * 0.6), (0.02, 0.02, abs(sz) * 0.5), '#8a8f98', PLASTIC, round_=0.006)
            sc.cyl((R_[0] - 0.02, 0.11, sz), 0.11, 0.02, '#1c1c1e', PLASTIC, round_=0.01, R=rotm(0, math.pi / 2, 0))
            sc.cyl((R_[0] - 0.02, 0.11, sz), 0.05, 0.024, '#f4f1ea', PLASTIC, round_=0.006, R=rotm(0, math.pi / 2, 0))
    sc.pop()
    return out


def ride(sc, who, x, z, yp, s=0.95, t=0.0, spin=None, col=RED, training=False, stand=False, pedal=True, roll=0.0,
         basket=False, **kw):
    """a person riding a bike that points where they face (yaw yp)."""
    bs = s * 1.42
    yb = yp + math.pi / 2
    sp = t * 9 if spin is None else spin
    if roll:                                                                                 # tipping sideways
        sc.push((x, 0.0, z), rotm(yb, roll, 0), 1.0)
        b = bike(sc, (0, 0, 0), 0.0, bs, col, sp, training=training, basket=basket)
        kk = dict(who); kk.update(dict(walk=sp * 0.6 if pedal else 0.0, swing=0.22 if pedal else 0.0, hold=0.62, arm=0.05, arm2=0.05))
        kk.update(kw)
        a = noob(sc, (-0.18 * bs, 0.75 * bs - 0.92 * s, 0.0), s, -math.pi / 2, **kk)
        sc.pop()
    else:
        b = bike(sc, (x, 0.0, z), yb, bs, col, sp, training=training, basket=basket)
        st = b['seats'][0]
        y = st[1] - 0.92 * s + (0.1 * s if stand else 0.0)
        kk = dict(who); kk.update(dict(walk=sp * 0.6 if pedal else 0.0, swing=0.22 if pedal else 0.0, hold=0.62, arm=0.05, arm2=0.05))
        kk.update(kw)
        a = noob(sc, (st[0], y, st[2]), s, yp, **kk)
    a['bell'] = b.get('bell')
    a['basket'] = b.get('basket')
    return a


def tandem(sc, x, z, yp, t, s=1.0, hank_kw=None, mina_kw=None, dog_on=True, spin=None):
    bs = 1.32 * s
    yb = yp + math.pi / 2
    sp = t * 8 if spin is None else spin
    b = bike(sc, (x, 0.0, z), yb, bs, RED, sp, tandem=True, basket=True)
    f, r = b['seats']
    mk = dict(MINA); mk.update(dict(walk=sp * 0.6, swing=0.22, hold=0.62, arm=0.05, arm2=0.05, mood='smile')); mk.update(mina_kw or {})
    m = noob(sc, (f[0], f[1] - 0.92 * KS * s + 0.16, f[2]), KS * s, yp, **mk)                 # standing on the pedals
    hk = dict(HANK); hk.update(dict(walk=sp * 0.6 + 1.5, swing=0.22, hold=0.55, arm=0.05, arm2=0.05, mood='smile')); hk.update(hank_kw or {})
    h = noob(sc, (r[0], r[1] - 0.92 * 0.95 * s, r[2]), 0.95 * s, yp, **hk)
    if dog_on:
        bp = b['basket']
        vc.dog(sc, (bp[0], bp[1] - 0.06, bp[2]), 0.42 * s, yp, t=t, mood='smile', look=(0.3, 0.2), **DOGC)
    return m, h, b


def hedge(sc, x, z, w=1.4, h=0.7):
    for k in range(int(w / 0.35) + 1):
        sc.ell((x - w / 2 + k * 0.35, h * 0.6, z), (0.32, h * 0.6, 0.38), '#2f8a3a' if k % 2 else '#3a9a44', SMOOTH)


def photo(sc, p, yaw=0.0, s=1.0):
    sc.push(p, rotm(yaw, 0, 0), s)
    sc.box((0, 0, 0), (0.2, 0.15, 0.015), '#6b4226', SMOOTH, round_=0.01)
    sc.box((0, 0, -0.016), (0.16, 0.115, 0.003), '#c9a77a', SMOOTH, round_=0.002)
    sc.box((-0.04, -0.02, -0.02), (0.03, 0.06, 0.003), '#6b5136', SMOOTH, round_=0.002)
    sc.box((0.06, -0.05, -0.02), (0.05, 0.03, 0.003), '#6b5136', SMOOTH, round_=0.002)
    sc.pop()


def garage(sc, t, door_light=True):
    room(sc, '#b8bcc4', '#7a7e86', w=3.2, d=3.0)
    signboard(sc, (0.0, 3.4, 2.86), 1.0, 0.25, RED, "HANK'S GARAGE", (1, 1, 1), 0.24)
    V(sc, (-1.7, 2.2, 2.86), (1.8, 1.1, 0.04), '#c8a46a', 'plank')                                   # pegboard
    for k, (x, y) in enumerate(((-2.3, 2.4), (-1.9, 2.1), (-1.4, 2.45), (-1.1, 2.0))):
        V(sc, (x, y, 2.82), (0.08, 0.45, 0.04), ['#e8322b', '#2a2a30', '#2f7fd6', '#2a2a30'][k], 'metal')
    sc.box((-0.6, 0.5, 2.4), (1.3, 0.5, 0.45), '#6b4226', SMOOTH, round_=0.02)                       # workbench
    sc.box((-0.6, 1.02, 2.4), (1.4, 0.03, 0.5), '#8a5a33', SMOOTH, round_=0.01)
    sc.box((2.3, 0.6, 2.4), (0.4, 0.6, 0.3), '#2f7fd6', SMOOTH, round_=0.03)                         # bins
    sc.box((2.3, 1.3, 2.4), (0.4, 0.1, 0.3), '#2f7fd6', SMOOTH, round_=0.03)
    for k in range(4):                                                                               # boxes
        sc.box((2.9, 0.25 + 0.5 * k, 1.4), (0.28, 0.24, 0.28), '#c9a06a', SMOOTH, round_=0.01)
    sc.box((0, 3.9, 0), (0.6, 0.04, 0.12), '#fff6d8', EMIT, round_=0.01)                             # ceiling lamp
    sc.box((-1.2, 3.35, 2.84), (0.1, 0.1, 0.02), '#2a2a30', SMOOTH)                                   # hook


def dining(sc, t):
    room(sc, '#f3d9b5', '#a8794e', w=3.4, d=3.0)
    sc.box((1.8, 2.3, 2.86), (0.55, 0.45, 0.03), '#6b4226', SMOOTH, round_=0.02)                     # window
    sc.box((1.8, 2.3, 2.83), (0.47, 0.37, 0.01), '#9fd3f5', SMOOTH, round_=0.01)
    sc.box((-1.6, 2.3, 2.86), (0.4, 0.3, 0.02), '#ffffff', SMOOTH, round_=0.01)
    label(sc, (-1.6, 2.3, 2.82), 'HOME', 0.18, (0.8, 0.3, 0.2))
    sc.box((0, 0.78, 1.2), (1.7, 0.04, 0.6), '#f4f2ec', SMOOTH, round_=0.01)                         # table
    for sx in (-1.55, 1.55):
        for sz in (0.7, 1.7):
            sc.box((sx, 0.38, sz), (0.04, 0.38, 0.04), '#6b4226', SMOOTH, round_=0.01)
    for k, x in enumerate((-1.1, -0.35, 0.4, 1.15)):                                                 # plates + food
        sc.cyl((x, 0.83, 0.95), 0.16, 0.01, '#ffffff', SMOOTH, round_=0.005)
        sc.ell((x, 0.86, 0.95), (0.08, 0.03, 0.07), ['#d8a05a', '#2ecc71', '#e8322b', '#d8a05a'][k], SMOOTH)
    sc.cyl((0.0, 0.92, 1.45), 0.18, 0.1, '#e8c27a', SMOOTH, round_=0.04)                             # pie


def chair(sc, x, z, yaw=0.0, col='#8a5a33'):
    sc.push((x, 0, z), rotm(yaw, 0, 0), 1.0)
    sc.box((0, 0.45, 0), (0.24, 0.03, 0.24), col, SMOOTH, round_=0.01)
    sc.box((0, 0.85, 0.22), (0.24, 0.38, 0.03), col, SMOOTH, round_=0.01)
    for sx in (-0.2, 0.2):
        for sz in (-0.2, 0.2):
            sc.box((sx, 0.22, sz), (0.025, 0.22, 0.025), col, SMOOTH, round_=0.005)
    sc.pop()


def sitting_dog(sc, p, s, yaw, t, **kw):
    sc.push(p, rotm(yaw, -0.55, 0), 1.0)
    vc.dog(sc, (0, 0, 0), s, 0.0, t=t, **DOGC, **kw)
    sc.pop()


def classroom(sc, t):
    room(sc, '#f3e7c9', '#a8794e', w=4.0, d=3.0)
    sc.box((0, 2.0, 2.88), (1.7, 0.7, 0.04), '#ffffff', SMOOTH, round_=0.01)
    label(sc, (0, 2.15, 2.82), '2 + 2 = ?', 0.42, (0.2, 0.35, 0.85))
    signboard(sc, (0, 3.2, 2.86), 1.0, 0.22, '#2e7d32', 'ROOM 4', (1, 1, 1), 0.24)
    label(sc, (-2.6, 2.5, 2.84), 'JUNE', 0.2, (0.85, 0.2, 0.2))
    for k in range(5):
        sc.ell((-3.0 + k * 0.3, 1.5, 2.83), (0.08, 0.08, 0.01), ['#ff4d4d', '#ffd23f', '#2ecc71', '#3f7fe0', '#ff8fd1'][k], SMOOTH)
    sc.box((2.6, 0.9, 2.5), (0.5, 0.9, 0.3), '#8a5a33', SMOOTH, round_=0.02)                          # bookshelf
    for k in range(6):
        sc.box((2.3 + 0.12 * k, 1.35, 2.35), (0.05, 0.16, 0.12), ['#e8322b', '#2f7fd6', '#ffd23f'][k % 3], SMOOTH, round_=0.01)


def desk(sc, x, z):
    sc.box((x, 0.62, z - 0.25), (0.42, 0.03, 0.28), '#c49a6c', SMOOTH, round_=0.01)
    for sx in (-0.36, 0.36):
        sc.box((x + sx, 0.31, z - 0.25), (0.03, 0.31, 0.03), '#5a5a62', SMOOTH, round_=0.005)


BUS_Y = '#f5b81a'


def bus(sc, x, z, t):
    sc.push((x, 0, z), None, 1.0)
    L, Wd = 5.4, 1.7
    body = BUS_Y
    V(sc, (0, 0.75, 0), (L, 0.9, Wd), body, 'clean')
    V(sc, (0, 2.3, 0), (L, 0.3, Wd), body, 'clean')
    V(sc, (0, 2.48, 0), (L - 0.2, 0.08, Wd - 0.1), '#e9e9e4', 'clean')
    V(sc, (0, 1.6, Wd / 2 - 0.02), (L, 1.4, 0.04), '#e8eef2', 'clean')
    for k, px in enumerate(np.arange(-L / 2 + 0.05, L / 2, 0.9)):
        V(sc, (px, 1.6, -Wd / 2 + 0.03), (0.1, 1.4, 0.06), body, 'clean')
    V(sc, (L / 2 - 0.02, 1.6, 0), (0.05, 1.4, Wd), '#9fd0ea', 'clean')
    V(sc, (-L / 2 + 0.02, 1.6, 0), (0.05, 1.4, Wd), body, 'clean')
    V(sc, (0, 0.95, -Wd / 2 - 0.01), (L, 0.1, 0.01), '#1f3a6b')
    for sz in (-0.6, 0.6):
        V(sc, (L / 2 + 0.02, 0.75, sz), (0.03, 0.14, 0.24), '#fff6c8', glow=True)
    for wx in (-1.7, 1.7):
        for sz in (-Wd / 2, Wd / 2):
            V(sc, (wx, 0.32, sz), (0.66, 0.66, 0.14), '#1c1c1e', 'ribs')
            V(sc, (wx, 0.32, sz * 1.06), (0.26, 0.26, 0.03), '#b0b0b8', 'metal')
    label(sc, sc._w((-0.2, 0.62, -Wd / 2 - 0.05)), 'TOWN BUS', 0.26, (0.12, 0.23, 0.42))
    rng = np.random.default_rng(5)
    for k, rx in enumerate((-1.8, -0.6, 0.8, 2.1)):
        noob(sc, (rx, 0.3, 0.2), 0.78, -0.3, mood='smile', arm=0.1, look=(-0.3, 0), **rperson(rng))
    sc.pop()


def juggle(sc, a, t, n=3, r=0.32, h=0.7, col=('#ff4d4d', '#ffd23f', '#2f7fd6')):
    h1, h2 = np.array(a['hand1']), np.array(a['hand-1'])
    for k in range(n):
        ph = (t * 1.6 + k / n) % 1.0
        side = (int(t * 1.6 + k / n)) % 2
        p0, p1 = (h1, h2) if side == 0 else (h2, h1)
        p = p0 * (1 - ph) + p1 * ph
        y = p[1] + 0.12 + h * 4 * ph * (1 - ph)
        sc.ell((p[0], y, p[2] - 0.12), (0.07, 0.07, 0.07), col[k % 3], PLASTIC)


def lessons_sign(sc, x, z):
    sc.box((x, 0.55, z), (0.03, 0.55, 0.03), '#8a5a33', SMOOTH, round_=0.01)
    sc.box((x, 1.15, z - 0.04), (0.42, 0.2, 0.02), '#f4f1ea', SMOOTH, round_=0.02)
    label(sc, (x, 1.2, z - 0.07), 'NO LESSONS', 0.1, (0.8, 0.15, 0.15))
    label(sc, (x, 1.07, z - 0.07), '(EVER)', 0.07, (0.2, 0.2, 0.25))


def street(sc, t, seed, cars=True, kids=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=kids)


def life(sc, t, seed, n=14, near=1.0, look_at=None, cheer=False, mood=None, avoid=None, pets=0.6, cars=True, xr=(-7, 7)):
    street(sc, t, seed, cars=cars)
    crowd(sc, t, seed + 1, n=n, xr=xr, pets=pets, near=near, look_at=look_at, cheer=cheer, mood=mood, avoid=avoid)


TINT = {}
for key in [(10, 1), (11, 0), (11, 1)]:
    TINT[key] = (SEPIA, lambda t, dur: 1.0)
TINT[(15, 1)] = (EVE, lambda t, dur: min(1.0, 0.4 + t / max(dur, 0.1)))
TINT[(12, 1)] = (EVE, lambda t, dur: 0.6 * ease((t - 1.0) / 1.0))
DIST = {(0, 0): 1.0, (2, 1): 1.7, (7, 1): 1.8, (10, 0): 1.7, (11, 1): 1.8, (14, 1): 1.7, (15, 0): 1.8, (3, 1): 1.9,
        (1, 0): 1.8, (5, 1): 1.7, (9, 0): 1.5, (12, 1): 1.0}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F0 = DIST.get((i, part), 2.2)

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
        T = t + off
        # ---------------- 0: the rule. zoom down onto Hank riding past Mina; then a dad who just taught juggling
        if i == 0 and part == 0:
            life(sc, t, 0, n=18, near=1.0, avoid=(0.0, 2.6, 0))
            hx = -1.6 + 1.2 * u
            ride(sc, HANK, hx, -1.95, -math.pi / 2 + 0.45, t=t, mood='smile', look=(0.4, 0.1))
            ride(sc, MINA, 1.3, -1.75, 0.35, s=KS, t=0, training=True, pedal=False, mood='smile', look=(-0.6, 0.1))
            vc.dog(sc, (2.0, 0.12, -2.0), 0.6, -0.4, t=t, look=(-0.5, 0.1), **DOGC)
            return (sc,) + zoom_in(t, dur, (0.0, 2.4, -8.3), (0.0, 1.1, -1.9))
        if i == 0 and part == 1:
            life(sc, t, 2, n=12, near=1.0, avoid=(0.0, 2.4, 0))
            k = noob(sc, (-0.6, 0.12, -1.9), KS * 1.05, 0.35, mood='smile', arm=0.45, arm2=0.45, hold=0.55, look=(0.2, 0.4), **JKID)
            juggle(sc, k, t)
            noob(sc, (0.75, 0.12, -1.85), 0.92, -0.45, mood='shock', arm=0.25, arm2=0.25, hold=0.55, look=(0.0, -0.5), **JDAD)
            return (sc,) + cam((0.1, 1.6, -5.4), (0.05, 1.15, -1.9), t, dur, 0.18, 0.008, 48)
        # ---------------- 1: teachers forget by June; driving instructors take the bus
        if i == 1 and part == 0:
            classroom(sc, t)
            noob(sc, (0.6, 0.0, 2.1), 0.95, -0.15, mood='shock', pose='shrug', look=(-0.3, 0.2), **TEACH)
            rng = np.random.default_rng(4)
            for k, (x, z) in enumerate(((-2.4, 0.2), (-1.3, 0.9), (1.9, 0.9), (2.9, 0.2))):
                desk(sc, x, z)
                hand = k % 2 == 0
                noob(sc, (x, 0.0, z + 0.25), 0.78, math.pi, sit=True, mood='smile', arm=0.1,
                     arm2=2.4 + 0.3 * math.sin(t * 8 + k) if hand else 0.1, **rperson(rng))
            return (sc,) + cam((0.0, 2.1, -2.6), (0.2, 1.6, 2.0), t, dur, 0.2, 0.006, 50)
        if i == 1 and part == 1:
            life(sc, t, 5, n=10, near=3.0, cars=False)
            signboard(sc, (-2.2, 2.4, 4.9), 1.5, 0.3, '#1f8fff', 'DRIVING SCHOOL', (1, 1, 1), 0.3)
            V(sc, (1.9, 1.2, -2.25), (0.07, 2.4, 0.07), '#8a8a92', 'metal')
            V(sc, (1.9, 2.35, -2.27), (0.5, 0.36, 0.04), '#2f7fd6', 'clean')
            label(sc, (1.9, 2.35, -2.31), 'BUS', 0.18, (1, 1, 1))
            bx = -9.5 + 9.2 * ease(u * 1.15)
            bus(sc, bx, LANES[0] - 0.1, t)
            a = noob(sc, (1.1, 0.12, -1.95), 0.92, -0.25, mood='flat', lid=0.3, arm=0.1, arm2=0.6, hold=0.6, look=(-0.6, 0.1), **INSTR)
            h = a['hand1']
            sc.box((h[0], h[1] + 0.05, h[2] - 0.1), (0.13, 0.17, 0.01), '#c8a46a', SMOOTH, round_=0.01)   # clipboard
            sc.box((h[0], h[1] + 0.05, h[2] - 0.115), (0.1, 0.13, 0.003), '#ffffff', SMOOTH, round_=0.005)
            label(sc, (1.1, 1.55, -2.2), 'INSTRUCTOR', 0.07, (1, 1, 1))
            return (sc,) + cam((0.4, 1.9, -6.3), (0.5, 1.3, -1.9), t, dur, 0.15, 0.008, 50)
        # ---------------- 2: Hank and his red bike, every morning; ding ding
        if i == 2 and part == 0:
            life(sc, t, 7, n=14, near=1.0)
            hx = -1.8 + 2.6 * u
            ride(sc, HANK, hx, -1.95, -math.pi / 2 + 0.45, t=t, mood='smile', look=(0.5, 0.1))
            rng = np.random.default_rng(8)
            noob(sc, (2.3, 0.12, -1.7), 0.9, -0.5, mood='smile', pose='wave', look=(-0.5, 0.1), **rperson(rng))
            return (sc,) + swoop((hx - 2.0, 1.7, -6.0), (hx + 0.4, 1.9, -5.6), (hx, 1.3, -1.95), (hx + 0.2, 1.3, -1.95), t, dur, 50)
        if i == 2 and part == 1:
            life(sc, t, 7, n=10, near=1.0)
            hx = 0.2 + 0.5 * u
            ring = abs(math.sin(t * 14)) if t < 0.9 else 0.0
            a = ride(sc, HANK, hx, -1.95, -math.pi / 2 + 0.7, t=t, mood='smile', talk=0.0, look=(0.6, 0.2), arm2=0.15 + 0.2 * ring)
            if a['bell'] is not None and t < 1.0:
                sparkle(sc, a['bell'], t, 5, 0.12, 0.6)
            hd = a['head']
            return (sc,) + cam((hx + 0.6, hd[1] - 0.1, -4.2), (hx + 0.15, hd[1] - 0.35, -1.95), t, dur, 0.15, 0.006, 46)
        # ---------------- 3: his motto: never teach, never lose
        if i == 3 and part == 0:
            life(sc, t, 9, n=10, near=1.0)
            ride(sc, HANK, 0.6, -1.85, 0.4, t=0, pedal=False, spin=0.0, mood='smug', look=(-0.3, 0.1))
            lessons_sign(sc, -0.8, -2.2)
            return (sc,) + cam((-0.2, 1.7, -5.6), (0.0, 1.2, -1.9), t, dur, 0.2, 0.006, 48)
        if i == 3 and part == 1:
            life(sc, t, 9, n=10, near=1.0)
            a = noob(sc, (0.15, 0.12, -1.9), 0.95, 0.1, mood='smug', pose='point', talk=0.0, look=(0, 0.1), **HANK)
            lessons_sign(sc, -1.1, -2.2)
            if t > 0.3:
                bub(sc, a['top'], 'nope.')
            return (sc,) + cam((0.2, 2.2, -4.6), (0.0, 1.8, -1.9), t, dur, 0.22, 0.006, 46)
        # ---------------- 4: Mina, eight, still has training wheels
        if i == 4 and part == 0:
            life(sc, t, 11, n=12, near=1.0)
            mx = -0.8 + 0.5 * u
            ride(sc, MINA, mx, -1.95, -math.pi / 2 + 0.5, s=KS, t=t * 0.6, training=True, mood='smile', look=(0.5, 0.1))
            return (sc,) + cam((mx + 0.1, 1.3, -4.4), (mx + 0.1, 0.8, -1.95), t, dur, 0.15, 0.006, 48)
        if i == 4 and part == 1:
            street(sc, t, 12, cars=False); crowd(sc, t, 13, n=8, near=4.0, xr=(-7, 7))
            rng = np.random.default_rng(14)
            for k in range(3):
                kx = -4.0 + ((t * 3.2 + k * 2.6) % 9.0)
                ride(sc, rperson(rng) | dict(hat='cap'), kx, 1.6 + 0.9 * k, -math.pi / 2, s=KS, t=t * 2, col=['#2f7fd6', '#2ecc71', '#ff8c1a'][k],
                     mood='smile', look=(0.3, 0.1))
            ride(sc, MINA, 0.1, -1.95, -math.pi / 2 + 0.9, s=KS, t=t * 0.4, training=True, mood='sad', look=(0.4, 0.2))
            return (sc,) + cam((-0.3, 2.6, -4.6), (0.3, 0.9, -1.0), t, dur, 0.15, 0.005, 50)
        # ---------------- 5: she taught the dog to sit; dinner standing up
        if i == 5 and part == 0:
            life(sc, t, 15, n=10, near=1.0)
            m = noob(sc, (-0.5, 0.12, -1.9), KS, 0.5, mood='smile', pose='point', look=(0.6, -0.3), **MINA)
            sitting_dog(sc, (0.55, 0.2, -1.95), 0.75, -0.5, t, mood='smile', look=(-0.6, 0.3))
            if t > 0.25:
                bub(sc, m['top'], 'sit.', 0.35)
            return (sc,) + cam((0.1, 1.4, -4.4), (0.05, 0.85, -1.9), t, dur, 0.18, 0.006, 48)
        if i == 5 and part == 1:
            dining(sc, t)
            chair(sc, -1.9, 1.2, math.pi / 2); chair(sc, 1.9, 1.2, -math.pi / 2); chair(sc, -0.8, 1.95, 0.0); chair(sc, 0.15, 1.95, 0.0)
            noob(sc, (-1.9, 0.0, 1.2), 0.9, math.pi / 2 - 0.4, sit=True, mood='smile', arm=0.1, arm2=0.5, hold=0.5, look=(0.4, 0.1), **MOM)
            noob(sc, (1.9, 0.0, 1.2), 0.9, -math.pi / 2 + 0.4, sit=True, mood='smile', arm=0.1, look=(-0.4, 0.1), **HANK)
            noob(sc, (-0.8, 0.0, 1.95), 0.9, 0.0, sit=True, mood='smile', arm=0.1, arm2=0.5, hold=0.6, look=(0.3, 0.1), **DAD)
            m = noob(sc, (1.0, 0.0, 2.15), KS, 0.0, mood='flat', lid=0.25, arm=0.1, arm2=0.55, hold=0.7, look=(0.0, 0.0), **MINA)
            sitting_dog(sc, (0.15, 0.5, 1.95), 0.85, 0.0, t, mood='smile', look=(0.0, 0.2))
            sc.box((0.15, 1.05, 1.62), (0.12, 0.09, 0.01), '#ffffff', SMOOTH, round_=0.01)                 # napkin
            if t > 0.4:
                bub(sc, m['top'], "i'm good.", 0.3)
            return (sc,) + cam((0.2, 1.9, -2.2), (0.2, 1.1, 1.2), t, dur, 0.15, 0.005, 52)
        # ---------------- 6: every day she asked; unc said tomorrow
        if i == 6 and part == 0:
            life(sc, t, 17, n=10, near=1.0)
            bench(sc, 0.75, -2.25)
            h = noob(sc, (0.75, 0.0, -2.05), 0.95, -0.3, sit=True, mood='flat', lid=0.3, arm=0.2, arm2=0.2, hold=0.8, look=(0, -0.3), **HANK)
            hh1, hh2 = np.array(h['hand1']), np.array(h['hand-1'])
            mp = (hh1 + hh2) / 2 + np.array([0, 0.12, -0.12])
            sc.box(tuple(mp), (0.3, 0.2, 0.01), '#f4f1ea', SMOOTH, round_=0.005)                         # newspaper
            label(sc, (mp[0], mp[1] + 0.1, mp[2] - 0.02), 'TOWN NEWS', 0.06, (0.15, 0.15, 0.2))
            m = noob(sc, (-0.65, 0.12, -1.9), KS, 0.45, mood='smile', arm=0.1, arm2=0.8, hold=0.4, talk=0.0, look=(0.6, 0.2), **MINA)
            sc.ell((m['hand1'][0], m['hand1'][1] + 0.05, m['hand1'][2] - 0.05), (0.13, 0.1, 0.15), '#ff8fd1', PLASTIC)   # helmet
            if t > 0.2:
                bub(sc, m['top'], 'teach me?', 0.35)
            return (sc,) + cam((0.0, 1.5, -4.6), (0.05, 1.0, -1.95), t, dur, 0.18, 0.006, 48)
        if i == 6 and part == 1:
            life(sc, t, 17, n=10, near=1.0)
            bench(sc, 0.2, -2.25)
            h = noob(sc, (0.2, 0.0, -2.05), 0.95, -0.1, sit=True, mood='smug', pose='shrug', look=(-0.2, 0.2), **HANK)
            if t > 0.15:
                bub(sc, h['top'], 'tomorrow.', 0.3)
            return (sc,) + cam((0.1, 1.75, -4.0), (0.15, 1.35, -2.0), t, dur, 0.2, 0.006, 46)
        # ---------------- 7: the loophole: ride by slowly, she just watches
        if i == 7 and part == 0:
            life(sc, t, 19, n=10, near=1.0, avoid=(1.5, 1.2, 0))
            hx = -1.6 + 1.6 * u
            ride(sc, HANK, hx, -1.4, -math.pi / 2 + 0.25, t=t * 0.35, mood='smug', look=(0.7, 0.1))
            noob(sc, (1.5, 0.12, -2.1), KS, 0.0 - 0.35 * (1 - u), mood='smile', arm=0.05, look=(-0.8 + 0.6 * u, 0.1), **MINA)
            return (sc,) + cam((0.2, 1.6, -6.0), (0.1, 1.0, -1.7), t, dur, 0.12, 0.006, 48)
        if i == 7 and part == 1:
            life(sc, t, 19, n=8, near=1.0)
            m = noob(sc, (0.0, 0.12, -1.9), KS, 0.0, mood='flat', lid=0.15, arm=0.05, look=(math.sin(t * 2.2) * 0.9, 0.0), **MINA)
            hd = m['head']
            return (sc,) + cam((0.05, hd[1] + 0.05, -3.4), (0.0, hd[1] - 0.15, -1.9), t, dur, 0.25, 0.004, 44)
        # ---------------- 8: best watcher in town
        if i == 8:
            life(sc, t, 21, n=12, near=1.0, avoid=(0.0, 2.0, 0))
            ride(sc, MINA, 0.9, -1.75, 0.0, s=KS, t=0, spin=0.0, training=True, pedal=False, mood='flat')  # parked
            m = noob(sc, (-0.4, 0.12, -1.95), KS, 0.25, mood='smug', arm=0.6, arm2=0.6, hold=0.95, look=(-0.4, 0.3), **MINA)
            h1, h2 = np.array(m['hand1']), np.array(m['hand-1'])
            for hp in (h1, h2):                                                                       # binoculars
                sc.cyl((hp[0], hp[1] + 0.12, hp[2] - 0.12), 0.06, 0.08, '#2a2a30', PLASTIC, round_=0.02, R=rotm(0, math.pi / 2, 0))
            for k in range(6):
                sc.box((0.6 + 0.1 * k, 0.75 + 0.03 * (k % 2), -1.8), (0.05, 0.01, 0.04), ['#c47a3a', '#e8a33a'][k % 2], SMOOTH, round_=0.01,
                       R=rotm(k, 0, 0.3))                                                                        # leaves on the seat
            return (sc,) + cam((0.2, 1.4, -4.8), (0.25, 0.85, -1.9), t, dur, 0.18, 0.006, 48)
        # ---------------- 9: she stopped asking (pushes the bike into the garage)
        if i == 9:
            garage(sc, t)
            mx = 0.9 - 0.9 * ease(u)
            bike(sc, (mx + 0.55, 0.0, 1.45), math.pi - 0.15, KS * 1.42, RED, -t * 3, training=True, bell=True)
            noob(sc, (mx - 0.35, 0.0, 1.25), KS, math.pi / 2 - 0.25, mood='sad', arm=0.05, arm2=0.05, hold=0.55, walk=t * 5, swing=0.4,
                 look=(0, -0.5), **MINA)
            return (sc,) + cam((0.3, 3.0, -1.6), (0.2, 0.6, 1.4), t, dur, 0.12, 0.004, 50)
        # ---------------- 10: in the garage, a photo. 1962. (then the photo, full frame, sepia)
        if i == 10 and part == 0:
            garage(sc, t)
            bike(sc, (1.5, 0.0, 2.2), math.pi - 0.1, KS * 1.42, RED, 0.0, training=True)
            a = noob(sc, (-0.6, 0.0, 1.7), 0.95, 0.15, mood='shock', arm=0.2, arm2=0.2, hold=0.85, look=(0, -0.45), **HANK)
            h1, h2 = np.array(a['hand1']), np.array(a['hand-1'])
            mp = (h1 + h2) / 2 + np.array([0, 0.14, -0.14])
            photo(sc, tuple(mp), 0.0, 1.4)
            hd = a['head']
            return (sc,) + cam((-0.4, hd[1] - 0.15, -1.1), (-0.6, hd[1] - 0.45, 1.7), t, dur, 0.22, 0.004, 48)
        if i == 10 and part == 1:
            suburb(sc, t, 31); town_life(sc, t, 31, cars=False, kids=False)
            hx = -1.0 + 1.0 * u
            ride(sc, LIL_HANK, hx, -1.95, -math.pi / 2 + 0.45, s=KS, t=t, mood='shock', look=(0.4, 0.1))
            noob(sc, (hx - 1.05, 0.12, -1.85), 0.95, -math.pi / 2 + 0.5, mood='smile', walk=t * 9, swing=0.8, arm=0.05,
                 arm2=0.3, hold=0.7, look=(0.5, 0.0), **GRAMPS)
            return (sc,) + cam((hx - 0.3, 1.5, -5.6), (hx - 0.4, 1.0, -1.9), t, dur, 0.1, 0.005, 48)
        # ---------------- 11: grandpa never rode again. chat, he was grinning
        if i == 11 and part == 0:
            suburb(sc, t, 31); town_life(sc, t, 31, cars=False, kids=False)
            hx = 0.2 + 1.8 * u
            ride(sc, LIL_HANK, hx, -1.95, -math.pi / 2 + 0.45, s=KS, t=t, mood='smile', look=(0.4, 0.1))
            noob(sc, (-0.6 + 0.3 * u, 0.12, -1.85), 0.95, -math.pi / 2 + 0.6, mood='smile', walk=t * 4 * (1 - u), swing=0.5 * (1 - u),
                 arm=0.1, arm2=0.4 + 1.6 * ease(u * 2), look=(0.6, 0.1), **GRAMPS)
            return (sc,) + cam((0.0, 1.6, -6.0), (0.4, 1.0, -1.9), t, dur, 0.1, 0.005, 48)
        if i == 11 and part == 1:
            suburb(sc, t, 31); town_life(sc, t, 31, cars=False, kids=False)
            a = noob(sc, (0.0, 0.12, -1.9), 0.95, 0.3, mood='smile', pose='cheer', look=(0.5, 0.2), **GRAMPS)
            hd = a['head']
            return (sc,) + cam((-0.1, hd[1] - 0.05, -4.2), (0.0, hd[1] - 0.25, -1.9), t, dur, 0.3, 0.004, 44)
        # ---------------- 12: so Hank held the seat. ran. let go. (held beat: she rides off)
        if i == 12 and part == 0:
            life(sc, t, 33, n=12, near=1.0, look_at=(0.5, 0.1), avoid=(0.0, 2.4, 0))
            ride(sc, MINA, 0.35, -1.95, -math.pi / 2 + 0.55, s=KS, t=t * 0.3, mood='shock', look=(-0.5, 0.2))
            noob(sc, (-0.85, 0.12, -1.85), 0.95, -math.pi / 2 + 0.75, mood='smile', arm=0.1, arm2=0.35, hold=0.6, look=(0.6, 0.2), **HANK)
            for k, sz in enumerate((-0.15, 0.15)):                                                     # training wheels, off
                sc.cyl((-1.6 + 0.25 * k, 0.04, -2.3), 0.11, 0.02, '#1c1c1e', PLASTIC, round_=0.01)
            return (sc,) + cam((-0.2, 1.5, -4.8), (-0.15, 1.0, -1.9), t, dur, 0.2, 0.006, 48)
        if i == 12 and part == 1:
            life(sc, t, 33, n=14, near=1.0, look_at=(0.8, 0.2), avoid=(-1.0, 3.0, 0))
            go = ease((t - 0.55) / 0.3)
            mx = -1.0 + 1.5 * t + 0.15 * t * t
            ride(sc, MINA, mx, -1.95, -math.pi / 2 + 0.45, s=KS, t=t * 1.4, mood='shock' if t < 1.2 else 'smile', look=(0.4, 0.1))
            hx = -1.75 + min(t, 0.9) * 1.4
            run = 1.0 - ease((t - 0.7) / 0.5)
            noob(sc, (hx, 0.12, -1.8), 0.95, -math.pi / 2 + 0.6, mood='smile', walk=t * 9, swing=0.8 * run, arm=0.05,
                 arm2=(0.3 + 2.0 * go) if go < 0.99 else 2.3 + 0.2 * math.sin(t * 6), hold=0.7 * (1 - go), look=(0.6, 0.1), **HANK)
            return (sc,) + swoop((-2.4, 1.8, -6.4), (0.2, 2.2, -8.0), (-1.4, 1.1, -1.9), (1.3, 1.1, -1.9), t, dur, 50)
        # ---------------- 13: Mina reached the corner (cheers); Hank forgot how to ride (tips into the hedge)
        if i == 13 and part == 0:
            life(sc, t, 35, n=16, near=1.0, cheer=True, look_at=(0.0, 0.2), avoid=(0.0, 2.2, 0))
            mx = -0.6 + 0.8 * u
            ride(sc, MINA, mx, -1.95, -math.pi / 2 + 0.6, s=KS, t=t, mood='smile', look=(0.5, 0.2), arm2=1.6 + 0.3 * math.sin(t * 9))
            signboard(sc, (1.9, 2.3, -2.2), 0.4, 0.12, '#2e7d32', 'CORNER ST', (1, 1, 1), 0.1)
            V(sc, (1.9, 1.1, -2.2), (0.05, 2.2, 0.05), '#8a8a92', 'metal')
            return (sc,) + cam((mx - 0.1, 1.4, -4.8), (mx + 0.1, 0.95, -1.9), t, dur, 0.15, 0.007, 48)
        if i == 13 and part == 1:
            life(sc, t, 37, n=10, near=1.0, avoid=(0.0, 2.2, 0))
            hedge(sc, 0.9, -2.25, 1.6, 0.75)
            tip = ease((u - 0.35) / 0.45)
            wob = 0.25 * math.sin(t * 9) * (1 - tip)
            ride(sc, HANK, -0.2 + 0.5 * tip, -1.8, -math.pi / 2 + 0.3, t=t * 0.5, roll=-(wob + 1.05 * tip), mood='shock' if tip < 0.9 else 'smile',
                 look=(0.4, 0.2))
            return (sc,) + cam((0.1, 1.5, -5.0), (0.2, 1.0, -1.9), t, dur, 0.15, 0.006, 48)
        # ---------------- 14: now they ride a tandem. she steers. he rings the bell.
        if i == 14 and part == 0:
            life(sc, t, 39, n=14, near=1.0, look_at=(0.0, 0.1), avoid=(0.0, 3.0, 0))
            tx = -1.5 + 2.4 * u
            tandem(sc, tx, -1.95, -math.pi / 2 + 0.4, t)
            return (sc,) + swoop((tx - 1.8, 1.6, -6.4), (tx + 0.6, 1.9, -6.0), (tx, 1.1, -1.95), (tx + 0.2, 1.1, -1.95), t, dur, 50)
        if i == 14 and part == 1:
            life(sc, t, 39, n=10, near=1.0, avoid=(0.0, 3.0, 0))
            tx = 0.4 + 0.4 * u
            ring = abs(math.sin(t * 14))
            m, h, bk = tandem(sc, tx, -1.95, -math.pi / 2 + 0.6, t, hank_kw=dict(arm2=0.4 + 0.25 * ring, look=(0.5, 0.2)))
            if bk.get('bell') is not None:
                sparkle(sc, bk['bell'], t, 5, 0.12, 0.6)
            hd = h['head']
            return (sc,) + cam((hd[0] + 0.3, hd[1] - 0.05, -4.3), (hd[0] + 0.35, hd[1] - 0.35, -1.95), t, dur, 0.15, 0.006, 46)
        # ---------------- 15: the dog sits in the basket. somebody has to.
        if i == 15 and part == 0:
            life(sc, t, 41, n=10, near=1.0, avoid=(0.0, 3.0, 0))
            tx = 0.0 + 0.3 * u
            m, h, bk = tandem(sc, tx, -1.95, -math.pi / 2 + 0.75, t)
            bp = bk['basket']
            return (sc,) + cam((bp[0] - 0.1, bp[1] + 0.25, -3.3), (bp[0] - 0.05, bp[1] + 0.05, -1.95), t, dur, 0.18, 0.005, 44)
        if i == 15 and part == 1:
            life(sc, t, 43, n=16, near=1.0, look_at=(0.4, 0.1), avoid=(0.0, 3.5, 0))
            tx = -0.8 + 1.4 * u
            tandem(sc, tx, -1.95, -math.pi / 2 + 0.25, t, hank_kw=dict(arm2=0.4 + 0.25 * abs(math.sin(t * 12))))
            rng = np.random.default_rng(44)
            for k, x in enumerate((-2.6, 2.8)):
                noob(sc, (x, 0.12, -1.5), 0.9, 0.4 if x < 0 else -0.4, mood='smile', pose='wave', look=(0.3, 0.1), **rperson(rng))
            return (sc,) + cam((-0.6, 2.2, -6.6), (0.2, 1.2, -1.9), t, dur, 0.1, 0.006, 50)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('??', 0.72, 0.3, 0.3, 9, (1.0, 0.85, 0.25), 200, 0.12)],
    (2, 1): [('DING DING', 0.5, 0.24, 0.0, 9, (1.0, 0.85, 0.25), 130, -0.08)],
    (6, 1): [('TOMORROW x365', 0.5, 0.2, 0.3, 9, (0.6, 0.85, 1.0), 104, 0.06)],
    (8, 0): [('ELITE WATCHER', 0.5, 0.22, 0.5, 9, (0.78, 0.5, 1.0), 110, -0.06)],
    (13, 0): [('+1000 AURA', 0.5, 0.22, 0.3, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (14, 1): [('DING DING', 0.5, 0.24, 0.0, 9, (1.0, 0.85, 0.25), 130, 0.08)],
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


FLASH = {(10, 1), (11, 0), (11, 1)}


def photo_border(ctx):
    """an old photo's cream border with rounded corners, a soft vignette and '1962' written on it."""
    ctx.save()
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    ctx.set_source_rgb(0.95, 0.91, 0.82)
    m, r = 46, 26
    ctx.rectangle(0, 0, W, H)
    ctx.new_sub_path()
    ctx.arc(W - m - r, m + r, r, -math.pi / 2, 0); ctx.arc(W - m - r, H - m * 3.2 - r, r, 0, math.pi / 2)
    ctx.arc(m + r, H - m * 3.2 - r, r, math.pi / 2, math.pi); ctx.arc(m + r, m + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path(); ctx.fill()
    g = cairo.RadialGradient(W / 2, H * 0.45, H * 0.25, W / 2, H * 0.45, H * 0.62)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0.25, 0.15, 0.05, 0.35)
    ctx.set_source(g); ctx.paint()
    ctx.select_font_face('Poppins', 0, 1); ctx.set_font_size(64)
    ctx.set_source_rgb(0.35, 0.25, 0.18)
    e = ctx.text_extents('1962')
    ctx.move_to(W - m - e[4] - 20, H - m * 1.2); ctx.show_text('1962')
    ctx.restore()


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        tf = TINT.get((i, part))
        sepia = (i, part) in FLASH
        if sepia:                                                    # 1962 flashback: desaturate first
            ctx.save(); ctx.set_operator(cairo.OPERATOR_HSL_SATURATION)
            ctx.set_source_rgba(0.5, 0.5, 0.5, 0.85); ctx.paint(); ctx.restore()
        if tf:
            rgb, fn = tf
            k = fn(t, dur)
            if k > 0:
                ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
                ctx.set_source_rgba(1 - (1 - rgb[0]) * k, 1 - (1 - rgb[1]) * k, 1 - (1 - rgb[2]) * k, 1.0)
                ctx.paint(); ctx.restore()
        if sepia:
            photo_border(ctx)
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
        a = music(total, sum(D[:12]) + shot_off(12, 1) + 0.3) * 0.9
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
