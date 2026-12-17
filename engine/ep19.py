# STORY SPINE (episode 015, mood: EXCITING)
# HERO: Bea, the town's Late Officer (the narrator's daughter). WANT: keep her perfect record - 31 years, never late - and
#   watch the winter fireworks with her dad on the hill, like every year.
# FLAW: rigid and proud; she tickets everyone who is late (grandmas, a turtle) and never reads texts on duty.
# STAKES: the fireworks only work in the dark; if anyone is late the sun waits, so the whole town (and Bea and her dad)
#   miss them.
# THE TURN (lines 7-9): she chases the last late dot across town - it is always right where she is. Dad's unread text:
#   "Hill. 8:30." The late one is her; the whole sky has been waiting on Bea.
# THE CHOICE (10-11): she grabs the megaphone and admits it to the town she ticketed - "It's me. I'm late. Help." -
#   giving up the record and her pride.
# CHANGE: the people she ticketed carry her (grandmas, the baker, the mayor, and the turtle for the last three feet);
#   she sits down next to Dad, the sun goes home, fireworks. She is still herself (the turtle gets a speeding ticket),
#   but now she is laughing.
# PLANTS: (1) "ticketed grandmas, and a turtle" -> the grandmas and the turtle carry her; the turtle's speeding ticket.
#   (2) "Bea and me watch from the hill" + the empty navy chair -> Dad's text, she sits in that chair.
#   (3) "never late once" / 31 years -> the cost of the megaphone line.
# THEME (never said): being on time for people matters more than being on time.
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

OUT = 'ep19'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time someone is late, the sun waits for them.',
         'Uncle Ray was late to Thanksgiving. Noon lasted nine hours.',
         'Teens are late on purpose. Aura farming daylight.',
         'Our Late Officer, my daughter Bea, has ticketed grandmas. And a turtle.',
         'Tonight: fireworks at nine. Bea and me watch from the hill.',
         "Eight fifty-five. Sun's still up. One person late.",
         'Bea locked in. Market. Town hall. Dog park.',
         'The dot was always right where she was. She assumed it was fast.',
         'Then she read my text. Hill. Eight-thirty.',
         'Chat. The late one was her.',
         'Thirty-one years, never late. She grabbed the megaphone.',
         "It's me. I'm late. Help.",
         "Grandmas she'd ticketed. The baker's van. The mayor's golf cart.",
         'And for the last three feet, the turtle.',
         'She sat down next to me. The sun finally went home.',
         'She still gave the turtle a ticket. Speeding.']
N = len(LINES)
SPLIT = {0: 8, 1: 6, 2: 5, 3: [6, 9], 4: 4, 5: 5, 6: [3, 4, 6], 7: 8, 8: 5, 10: 4, 12: [3, 6], 14: 6, 15: 7}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {14: 0.85}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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





# ---------------------------------------------------------------- cast for this episode
VS = vc.VOX_SCALE
NIGHT = (0.42, 0.48, 0.82)
BEA = dict(skin='#a8693f', shirt='#ffd23f', jacket='#1f3a6e', pants='#1f2a44', hat='cap', hatcol='#1f3a6e', hair='#111111')
DAD = dict(skin='#e9b98f', shirt='#c0392b', pants='#3a3a40', hat='cap', hatcol='#6b4a3a', hair='#bdbdbd', glasses=True)
RAY = dict(skin='#f2c9a8', shirt='#ff8c1a', pants='#5a6f8a', hat='cap', hatcol='#2e7d32', hair='#6b4226')
MAYOR = dict(skin='#f5cd8f', shirt='#ffffff', jacket='#1c1c1e', pants='#1c1c1e', hat='tophat', hatcol='#1c1c1e', hair='#9a9a9a')
BAKER = dict(skin='#d99a6c', shirt='#f4f2ec', pants='#2a2a30', hat='chef', hatcol='#ffffff', hair='#3b2414')
GRANS = [dict(skin='#f0c8a8', shirt='#d9c7f0', stripes='#ffffff', pants='#6a5a8a', hat='bun', hair='#e9e7e3', glasses=True),
         dict(skin='#c98a5c', shirt='#ff8fd1', pants='#5a6f8a', hat='bun', hair='#d0d0d0', glasses=True)]
TEENS = [dict(skin='#f2c9a8', shirt='#7d3cff', pants='#1f2a44', hat='hair', hair='#e8c26a'),
         dict(skin='#8a5a3a', shirt='#2ecc71', pants='#2a2a30', hat='cap', hatcol='#ff4d4d', hair='#111111'),
         dict(skin='#e9b98f', shirt='#ff8fd1', pants='#3a6fb0', hat='long', hair='#c94d1a')]
FAMILY = [dict(skin='#f0c8a8', shirt='#d9c7f0', pants='#6a5a8a', hat='bun', hair='#e9e7e3', glasses=True),
          dict(skin='#c98a5c', shirt='#3a6fb0', pants='#2a2a30', hat='hair', hair='#111111'),
          dict(skin='#e9b98f', shirt='#2ecc71', pants='#5a6f8a', hat='long', hair='#6b4226'),
          dict(skin='#f2c9a8', shirt='#ff4d4d', pants='#1f2a44', hat='hair', hair='#3b2414')]
SHELL, SHELL2, TSKIN = '#4f8a3a', '#3a6a2a', '#9cc75a'


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def fwd(yaw):
    return np.array([-math.sin(yaw), 0.0, -math.cos(yaw)])


def Ry(yaw):
    return rotm(yaw, 0, 0)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


def aura_glow(sc, p, t, r=0.6, n=10):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 1.5
        sc.ell((p[0] + r * math.cos(a), p[1] + 0.25 * math.sin(t * 3 + k), p[2] + r * 0.6 * math.sin(a)),
               (0.05, 0.05, 0.05), '#d9a6ff', yarn3d.EMIT)


def bob(t, k=0, a=0.08):
    return a * math.sin(t * 2.2 + k * 1.7)


# ---------------------------------------------------------------- light + sky (a sun with a face lives in the sky layer)
class Glow(list):
    """a colour that ignores the evening/night tint (lamps, siren lights, lit windows)."""


LIGHT = {'kind': 'day', 'mix': None}
TINTS = {'day': (1, 1, 1), 'gold': (1.0, 0.84, 0.72), 'night': (0.34, 0.38, 0.7)}
SKY = {'sun': None, 'fw': None}
_orig_lin, _orig_sky = bscene._lin, bscene.sky


def _tint():
    m = LIGHT['mix']
    if m is not None:
        a, b = TINTS['gold'], TINTS['night']
        return [a[k] * (1 - m) + b[k] * m for k in range(3)]
    return TINTS[LIGHT['kind']]


def _lin2(c):
    v = _orig_lin(c)
    if isinstance(c, Glow):
        return v
    m = _tint()
    return [v[0] * m[0], v[1] * m[1], v[2] * m[2]]


_skies = {}


def _cloudsky(w, h, seed, top, bot, ccol, ca=0.8):
    y = np.linspace(0, 1, h)[:, None]
    img = (np.array(top, float) * (1 - y) + np.array(bot, float) * y)[:, None, :].repeat(w, 1)
    img = np.ascontiguousarray(img.reshape(h, w, 3))
    rng = np.random.default_rng(seed)
    cl = np.zeros((h, w), np.float32)
    for _ in range(8):
        cx, cy = rng.uniform(0, w), rng.uniform(0.05, 0.45) * h
        for _ in range(7):
            r = rng.uniform(0.04, 0.09) * w
            cv2.circle(cl, (int(cx + rng.uniform(-1, 1) * w * 0.1), int(cy + rng.uniform(-0.4, 0.4) * r)), int(r), 1.0, -1)
    cl = cv2.GaussianBlur(cl, (0, 0), w * 0.012)
    return img * (1 - cl[..., None] * ca) + np.array(ccol, float) * cl[..., None] * ca


def _night(w, h):
    y = np.linspace(0, 1, h)[:, None]
    top, bot = np.array([70, 28, 14], float), np.array([120, 60, 50], float)
    img = np.ascontiguousarray((top * (1 - y) + bot * y)[:, None, :].repeat(w, 1).reshape(h, w, 3))
    rng = np.random.default_rng(5)
    for _ in range(int(w * h / 1400)):
        x, yy = int(rng.uniform(0, w)), int(rng.uniform(0, 0.55) * h)
        b = rng.uniform(90, 200)
        cv2.circle(img, (x, yy), 1, (b, b, b * 0.95), -1)
    return img


def base_sky(w, h, seed):
    kind, m = LIGHT['kind'], LIGHT['mix']
    key = (w, h, kind, None if m is None else round(m, 2))
    if key in _skies:
        return _skies[key]
    if kind == 'day' and m is None:
        img = _orig_sky(w, h, seed)
    else:
        gold = _cloudsky(w, h, 4, (120, 140, 250), (170, 215, 255), (200, 225, 255), 0.7)    # BGR: warm late-evening sky
        if m is None and kind == 'gold':
            img = gold
        elif m is None:
            img = _night(w, h)
        else:
            img = gold * (1 - m) + _night(w, h) * m
    _skies[key] = img
    return img


def draw_sun(img, x, y, r, mood, t):
    h, w = img.shape[:2]
    cx, cy, R = int(x * w), int(y * h), max(4, int(r * w))
    halo = np.zeros((h, w), np.float32)
    cv2.circle(halo, (cx, cy), int(R * 1.35), 1.0, -1, cv2.LINE_AA)
    halo = cv2.GaussianBlur(halo, (0, 0), R * 0.35 + 1)
    img[:] = img * (1 - 0.45 * halo[..., None]) + np.array([150, 235, 255]) * 0.45 * halo[..., None]
    for k in range(12):                                                      # chunky rays, slowly turning
        a = k / 12 * 2 * math.pi + t * 0.4
        p1 = (int(cx + math.cos(a) * R * 1.12), int(cy + math.sin(a) * R * 1.12))
        p2 = (int(cx + math.cos(a) * R * 1.42), int(cy + math.sin(a) * R * 1.42))
        cv2.line(img, p1, p2, (40, 190, 255), max(2, R // 7), cv2.LINE_AA)
    cv2.circle(img, (cx, cy), R, (30, 185, 255), -1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), int(R * 0.86), (70, 215, 255), -1, cv2.LINE_AA)
    ink = (40, 30, 30)
    ex, ey = int(R * 0.33), int(cy - R * 0.12)
    er = (max(2, int(R * 0.11)), max(3, int(R * 0.17)))
    lw = max(2, R // 14)
    if mood == 'happy':
        for sx in (-1, 1):
            cv2.ellipse(img, (cx + sx * ex, ey + er[1] // 2), (er[0] + 2, er[1]), 0, 200, 340, ink, lw, cv2.LINE_AA)
            cv2.circle(img, (cx + sx * int(R * 0.55), int(cy + R * 0.18)), max(2, R // 8), (150, 150, 255), -1, cv2.LINE_AA)
        cv2.ellipse(img, (cx, int(cy + R * 0.2)), (int(R * 0.34), int(R * 0.24)), 0, 10, 170, ink, lw + 1, cv2.LINE_AA)
        return
    look = {'stare': (0.0, 0.5), 'wait': (-0.5, 0.2), 'annoyed': (0.4, 0.0)}.get(mood, (0, 0))
    for sx in (-1, 1):
        c = (cx + sx * ex, ey)
        cv2.ellipse(img, c, er, 0, 0, 360, ink, -1, cv2.LINE_AA)
        cv2.circle(img, (c[0] - er[0] // 3 + int(look[0] * er[0] * 0.3), c[1] - er[1] // 3), max(1, er[0] // 3),
                   (255, 255, 255), -1, cv2.LINE_AA)
        if mood in ('wait', 'annoyed'):                                     # heavy lids
            cv2.rectangle(img, (c[0] - er[0] - 2, c[1] - er[1] - 2), (c[0] + er[0] + 2, c[1] - int(er[1] * 0.1)),
                          (70, 215, 255), -1)
            cv2.line(img, (c[0] - er[0] - 2, c[1] - int(er[1] * 0.1)), (c[0] + er[0] + 2, c[1] - int(er[1] * 0.1)), ink, lw,
                     cv2.LINE_AA)
        if mood == 'annoyed':
            cv2.line(img, (c[0] - sx * er[0] * 2, c[1] - int(er[1] * 1.6)), (c[0] + sx * er[0], c[1] - int(er[1] * 1.0)), ink,
                     lw + 1, cv2.LINE_AA)
    my = int(cy + R * 0.32)
    if mood == 'stare':
        cv2.ellipse(img, (cx, my), (max(2, int(R * 0.08)), max(2, int(R * 0.1))), 0, 0, 360, ink, -1, cv2.LINE_AA)
    else:
        cv2.line(img, (int(cx - R * 0.22), my), (int(cx + R * 0.22), my + (int(R * 0.03) if mood == 'annoyed' else 0)), ink,
                 lw + 1, cv2.LINE_AA)


FW_COLS = [(90, 90, 255), (80, 220, 255), (255, 170, 80), (120, 255, 140), (255, 120, 230), (255, 255, 255)]


def draw_fireworks(img, age_all, seed=3):
    h, w = img.shape[:2]
    add = np.zeros_like(img, dtype=np.float32)
    rng = np.random.default_rng(seed)
    for k in range(14):
        t0 = k * 0.28 + rng.uniform(0, 0.12)
        x, y, R = rng.uniform(0.15, 0.85), rng.uniform(0.08, 0.32), rng.uniform(0.12, 0.2)
        col = FW_COLS[k % len(FW_COLS)]
        age = age_all - t0
        if age < -0.35 or age > 1.7:
            continue
        if age < 0:                                                          # rising trail
            yy = y + (-age) / 0.35 * 0.25
            cv2.circle(add, (int(x * w), int(yy * h)), max(1, w // 220), (200, 220, 255), -1, cv2.LINE_AA)
            continue
        rr = R * w * (1 - (1 - min(1, age / 0.7)) ** 3)
        fade = max(0.0, 1 - max(0, age - 0.6) / 1.1)
        n = 26
        for j in range(n):
            a = j / n * 2 * math.pi + k
            px, py = x * w + math.cos(a) * rr, y * h + math.sin(a) * rr + age * age * 0.04 * h
            qx, qy = x * w + math.cos(a) * rr * 0.72, y * h + math.sin(a) * rr * 0.72 + age * age * 0.04 * h
            cv2.line(add, (int(qx), int(qy)), (int(px), int(py)), tuple(c * fade for c in col), max(1, w // 260), cv2.LINE_AA)
            cv2.circle(add, (int(px), int(py)), max(1, w // 170), tuple(min(255, c * 1.1) * fade for c in col), -1, cv2.LINE_AA)
    glow_ = cv2.GaussianBlur(add, (0, 0), w * 0.012)
    img[:] = np.clip(img + add + glow_ * 1.6, 0, 255)


def _sky2(w, h, seed=1):
    img = base_sky(w, h, seed)
    if SKY['sun'] is None and SKY['fw'] is None:
        return img
    img = img.copy()
    if SKY['sun'] is not None:
        draw_sun(img, *SKY['sun'])
    if SKY['fw'] is not None:
        draw_fireworks(img, SKY['fw'])
    return img


bscene._lin, bscene.sky = _lin2, _sky2


def mark_glow(sc):
    for k, p in enumerate(sc.p):
        if p[1] == yarn3d.EMIT and not isinstance(p[2], Glow):
            sc.p[k] = (p[0], p[1], Glow(p[2])) + tuple(p[3:])


# ---------------------------------------------------------------- props
def shades(sc, a, s, yaw):
    V(sc, face_off(a['head'], s, yaw, (0, 0.05, -0.27)), (0.46 * s, 0.1 * s, 0.03 * s), '#1c1c22', 'metal', R=Ry(yaw))


def badge(sc, pos, s, yaw):
    R = Ry(yaw)
    p = np.array(pos) + R @ np.array([0.13, 1.55, -0.245]) * s
    sc.box(tuple(p), (0.05 * s, 0.06 * s, 0.01), GOLD, PLASTIC, round_=0.01, R=R)


def bea(sc, pos, s=0.95, yaw=0.0, **kw):
    kk = dict(BEA); kk.update(kw)
    a = noob(sc, pos, s, yaw, **kk)
    badge(sc, pos, s, yaw)
    return a


def dad(sc, pos, s=0.92, yaw=0.0, **kw):
    kk = dict(DAD); kk.update(kw)
    return noob(sc, pos, s, yaw, **kk)


def ticket_book(sc, h, yaw=0.0, s=1.0):
    sc.box((h[0], h[1] + 0.05, h[2] - 0.08), (0.09 * s, 0.12 * s, 0.015 * s), '#ffffff', SMOOTH, round_=0.01, R=rotm(yaw, -0.5, 0))
    sc.box((h[0], h[1] + 0.13, h[2] - 0.1), (0.09 * s, 0.03 * s, 0.017 * s), '#e8322b', SMOOTH, round_=0.005, R=rotm(yaw, -0.5, 0))


def megaphone(sc, h, d, s=1.0):
    d = np.array(d, float); d /= np.linalg.norm(d)
    a = np.array(h) + np.array([0, 0.05, 0]) + d * 0.02
    b = a + d * 0.42 * s
    sc.cap(tuple(a), tuple(b), 0.05 * s, '#f4f4f0', r2=0.17 * s, mat=SMOOTH)
    sc.cap(tuple(b - d * 0.04), tuple(b), 0.175 * s, '#e8322b', r2=0.185 * s, mat=SMOOTH)
    sc.box(tuple(a - np.array([0, 0.1, 0])), (0.03, 0.08, 0.03), '#2a2a30', SMOOTH, round_=0.01)


def scooter(sc, x, y, z, yaw=0.0, t=0.0, siren=True):
    """Bea's patrol scooter: navy deck, siren bar on the column; column toward the rider's front."""
    sc.push((x, y, z), Ry(yaw + math.pi / 2), 1.0)
    V(sc, (0, 0.14, 0), (1.2, 0.07, 0.34), '#1f3a6e', 'metal')
    V(sc, (0, 0.19, 0), (1.1, 0.02, 0.3), '#ffd23f', 'clean')
    for wx in (-0.5, 0.5):
        V(sc, (wx, 0.09, 0), (0.2, 0.2, 0.12), '#2a2a30', 'ribs')
    V(sc, (0.55, 0.65, 0), (0.07, 1.05, 0.07), '#c8c8d0', 'metal')
    V(sc, (0.55, 1.18, 0), (0.07, 0.07, 0.62), '#c8c8d0', 'metal')
    for sz in (-0.3, 0.3):
        V(sc, (0.55, 1.18, sz), (0.09, 0.09, 0.12), '#2a2a30')
    if siren:
        on = int(t * 6) % 2
        V(sc, (0.55, 1.3, -0.1), (0.12, 0.12, 0.14), '#ff3030' if on else '#7a2020', glow=bool(on))
        V(sc, (0.55, 1.3, 0.1), (0.12, 0.12, 0.14), '#3070ff' if not on else '#20307a', glow=not on)
    sc.pop()


def bea_ride(sc, x, z, yaw, t, y=0.12, s=0.95, siren=True, **kw):
    scooter(sc, x, y, z, yaw, t, siren)
    return bea(sc, (x, y + 0.2, z), s, yaw, **kw)


def turtle(sc, pos, s=1.0, yaw=0.0, t=0.0, walk=0.0, mood='flat', ticket=False, look=(0, 0)):
    """Gerald: a big, slow, very calm tortoise (Blender-smooth shell, stubby legs). Faces -z. Shell top ~1.05*s."""
    sc.push(pos, Ry(yaw), s)
    sc.ell((0, 0.36, 0), (0.82, 0.14, 0.98), '#c9b37a', SMOOTH)                       # under-rim
    sc.ell((0, 0.5, 0), (0.76, 0.55, 0.92), SHELL, SMOOTH)
    for (px, pz) in ((0, 0), (0.38, 0.32), (-0.38, 0.32), (0.38, -0.32), (-0.38, -0.32), (0, 0.6), (0, -0.6)):
        q = 1 - (px / 0.76) ** 2 - (pz / 0.92) ** 2
        py = 0.5 + 0.55 * math.sqrt(max(0.0, q))
        sc.ell((px, py - 0.03, pz), (0.2, 0.07, 0.22), SHELL2, SMOOTH)
    for k, (lx, lz) in enumerate(((-0.55, -0.55), (0.55, -0.55), (-0.55, 0.55), (0.55, 0.55))):
        sw = 0.14 * math.sin(walk + k * math.pi / 2 * (1 if k % 2 else -1))
        sc.ell((lx, 0.2, lz + sw), (0.17, 0.22, 0.17), TSKIN, SMOOTH)
    nod = 0.04 * math.sin(t * 1.6) + 0.03 * math.sin(walk * 0.5)
    hx, hy, hz = 0.06 * look[0], 0.66 + nod, -1.12
    sc.cap((0, 0.45, -0.72), (hx, hy - 0.05, hz + 0.08), 0.14, TSKIN, mat=SMOOTH)
    sc.ell((hx, hy, hz), (0.21, 0.18, 0.23), TSKIN, SMOOTH)
    big = 1.35 if mood == 'shock' else 1.0
    for sx in (-1, 1):
        e = (hx + sx * 0.09, hy + 0.05, hz - 0.2)
        sc.ell(e, (0.045 * big, 0.055 * big, 0.02), '#1c1c22', SMOOTH)
        sc.ell((e[0] - 0.012, e[1] + 0.02, e[2] - 0.012), (0.013, 0.013, 0.006), '#ffffff', SMOOTH)
        if mood != 'shock':
            sc.ell((e[0], e[1] + 0.035, e[2] - 0.003), (0.055, 0.03, 0.022), TSKIN, SMOOTH)    # sleepy lids
    if mood == 'shock':
        sc.ell((hx, hy - 0.09, hz - 0.21), (0.045, 0.04, 0.01), '#4a1a1a', SMOOTH)
    else:
        sc.box((hx, hy - 0.08, hz - 0.215), (0.06, 0.008, 0.005), '#2a3a1a', SMOOTH, round_=0.003)
    sc.cap((0, 0.35, 0.9), (0, 0.3, 1.1), 0.07, TSKIN, r2=0.02, mat=SMOOTH)
    if ticket:
        sc.box((0.18, 1.03, -0.12), (0.17, 0.008, 0.11), '#ffffff', SMOOTH, round_=0.005, R=rotm(0.3, 0.12, 0))
        sc.box((0.2, 1.037, -0.2), (0.17, 0.006, 0.03), '#e8322b', SMOOTH, round_=0.003, R=rotm(0.3, 0.12, 0))
    sc.pop()


def chair(sc, x, y, z, yaw=0.0, col='#c0392b'):
    sc.push((x, y, z), Ry(yaw), 1.0)
    sc.box((0, 0.52, 0), (0.3, 0.04, 0.28), col, SMOOTH, round_=0.02)
    sc.box((0, 0.95, 0.27), (0.3, 0.4, 0.035), col, SMOOTH, round_=0.02)
    for sx in (-0.25, 0.25):
        for sz in (-0.22, 0.22):
            sc.box((sx, 0.25, sz), (0.025, 0.25, 0.025), '#2a2a30', SMOOTH, round_=0.01)
    sc.pop()


def seated(sc, fn, x, y, z, yaw, s=0.9, col='#3a6fb0', chair_on=True, **kw):
    if chair_on:
        chair(sc, x, y, z, yaw, col)
    p = np.array([x, y + 0.56 - 3 * 0.23 * s + 0.02, z]) - fwd(yaw) * 0.05
    return fn(sc, tuple(p), s, yaw, sit=True, **kw)


def person(sc, pos, s=0.9, yaw=0.0, **kw):
    return noob(sc, pos, s, yaw, **kw)


def clock_face(sc, c, r, hour=12.0, minute=0.0, R=None):
    R = np.eye(3) if R is None else R
    sc.push(c, R, 1.0)
    sc.cyl((0, 0, 0), r, 0.04, '#fffdf4', SMOOTH, round_=0.02, R=rotm(0, math.pi / 2, 0))
    sc.cyl((0, 0, 0.01), r * 1.1, 0.03, GOLD, PLASTIC, round_=0.02, R=rotm(0, math.pi / 2, 0))
    for k in range(12):
        a = k / 12 * 2 * math.pi
        sc.box((r * 0.82 * math.sin(a), r * 0.82 * math.cos(a), -0.05), (0.025 * r, 0.07 * r, 0.01), '#1c1c1e', SMOOTH,
               round_=0.003, R=rotm(0, 0, -a))
    for ang, L, w in ((-(hour % 12 + minute / 60) / 12 * 2 * math.pi, 0.5, 0.05), (-minute / 60 * 2 * math.pi, 0.78, 0.035)):
        sc.push((0, 0, -0.06), rotm(0, 0, ang), 1.0)
        sc.box((0, r * L / 2, 0), (w * r, r * L / 2, 0.01), '#1c1c1e', SMOOTH, round_=0.005)
        sc.pop()
    sc.ell((0, 0, -0.07), (0.05 * r, 0.05 * r, 0.02), '#1c1c1e', SMOOTH)
    sc.pop()


def town_hall(sc, t, hour=8, minute=55, fireworks_deco=True):
    """civic building behind the plaza with a clock tower. Front face at z = 5.0."""
    z0 = 6.4
    V(sc, (0, 1.9, z0), (8.0, 3.8, 2.8), '#f1e6cf', 'clean')
    V(sc, (0, 3.95, z0), (8.4, 0.3, 3.0), '#d9c9a8', 'clean')
    V(sc, (0, 4.4, z0 - 0.4), (7.6, 0.6, 2.0), '#e8dcc0', 'clean')
    for x in (-3.1, -2.1, -1.1, 1.1, 2.1, 3.1):
        sc.cyl((x, 1.95, 4.75), 0.2, 1.75, '#ffffff', SMOOTH, round_=0.05)
        V(sc, (x, 3.72, 4.75), (0.55, 0.16, 0.55), '#ffffff', 'clean')
    V(sc, (0, 3.55, 4.75), (6.4, 0.25, 0.6), '#ffffff', 'clean')
    label(sc, (0, 3.55, 4.43), 'TOWN HALL', 0.32, (0.25, 0.2, 0.15))
    for k in range(3):
        zf = 4.0 + 0.25 * k
        V(sc, (0, (0.16 + 0.12 * k) / 2, (zf + 5.0) / 2), (7.0 - 0.3 * k, 0.16 + 0.12 * k, 5.0 - zf), '#e2dccf', 'clean')
    V(sc, (0, 1.2, 5.02), (1.6, 2.4, 0.1), '#7a4a2a', 'plank')
    for x in (-3.4, 3.4):
        for y in (1.2, 2.7):
            V(sc, (x, y, 5.0), (0.7, 0.9, 0.06), '#8fc3e6', 'clean')
    V(sc, (0, 6.6, z0), (2.2, 4.0, 2.2), '#e8dcc0', 'clean')
    V(sc, (0, 8.75, z0), (2.5, 0.3, 2.5), '#d9c9a8', 'clean')
    clock_face(sc, (0, 7.1, z0 - 1.14), 0.82, hour, minute)
    for k in range(4):
        V(sc, (0, 9.05 + 0.32 * k, z0), (2.3 - 0.55 * k, 0.32, 2.3 - 0.55 * k), '#3f6fb0', 'clean')
    V(sc, (0, 10.5, z0), (0.08, 0.6, 0.08), GOLD, 'metal')
    if fireworks_deco:                                           # banner + launch tubes for tonight
        for sx in (-4.4, 4.4):
            V(sc, (sx, 1.7, 3.0), (0.1, 3.4, 0.1), '#5a3a22', 'plank')
        sc.box((0, 3.2, 3.0), (4.3, 0.36, 0.03), '#1f3a6e', SMOOTH, round_=0.02)
        label(sc, (0, 3.2, 2.96), 'WINTER FIREWORKS  9:00 PM', 0.36, (1, 0.85, 0.2))
        for k, x in enumerate((-2.0, -1.3, 1.3, 2.0)):
            sc.cyl((x, 0.45, 3.9), 0.16, 0.4, ['#e8322b', '#3f7fe0', '#ffd23f', '#2ecc71'][k], SMOOTH, round_=0.03,
                   R=rotm(0, 0.15 * (1 if x > 0 else -1), 0))


def late_board(sc, x, z, text='LATE: 1', time_txt='8:55 PM', yaw=0.0, alarm=0.0, t=0.0):
    sc.push((x, 0, z), Ry(yaw), 1.0)
    for sx in (-0.95, 0.95):
        V(sc, (sx, 1.1, 0.05), (0.1, 2.2, 0.1), '#3a3a40', 'metal')
    sc.box((0, 2.2, 0), (1.15, 0.72, 0.06), '#1c1c22', SMOOTH, round_=0.03)
    sc.box((0, 2.78, -0.07), (1.05, 0.12, 0.01), '#ff4d4d' if (alarm and int(t * 5) % 2) else '#1f3a6e', SMOOTH, round_=0.01)
    sc.pop()
    R = Ry(yaw)
    def L(dx, dy, txt, hh, col):
        p = np.array([x, 0, z]) + R @ np.array([dx, dy, -0.09])
        label(sc, tuple(p), txt, hh, col)
    L(0, 2.78, 'LATE BOARD', 0.16, (1, 1, 1))
    L(0, 2.28, text, 0.42, (1, 0.3, 0.25))
    L(0, 1.75, time_txt, 0.22, (1, 0.85, 0.2))


def clear_lawn(sc, xr=(-4.0, 4.0), zr=(3.25, 4.15)):
    sc.p = [q for q in sc.p if not (xr[0] < q[4][0] < xr[1] and zr[0] < q[4][2] < zr[1] and q[4][1] > 0.14)]


def plaza(sc, t, seed, hour=8, minute=55, deco=True, cars=False):
    suburb(sc, t, seed, plaza=True)
    clear_lawn(sc, (-4.6, 4.6))
    town_life(sc, t, seed, cars=cars, kids=True)
    town_hall(sc, t, hour, minute, deco)


def market(sc, t, seed):
    suburb(sc, t, seed, plaza=True)
    clear_lawn(sc, (-9, 9))
    town_life(sc, t, seed, cars=False, kids=False)
    rng = np.random.default_rng(seed)
    cols = ['#ff4d4d', '#3f7fe0', '#2ecc71', '#ffd23f', '#ff8fd1']
    for k, x in enumerate(np.arange(-8, 9, 2.6)):
        z = 4.6
        c = cols[k % 5]
        V(sc, (x, 0.55, z), (2.0, 0.9, 0.8), '#b07a4a', 'plank')
        for j in range(4):
            sc.ell((x - 0.7 + j * 0.46, 1.08, z - 0.1), (0.2, 0.12, 0.2), ['#e8322b', '#ffb02e', '#7ac74f', '#ffd23f'][(j + k) % 4],
                   SMOOTH)
        for sx in (-0.95, 0.95):
            V(sc, (x + sx, 1.4, z - 0.25), (0.08, 2.0, 0.08), '#5a3a22', 'plank')
        for j in range(5):
            V(sc, (x - 0.8 + j * 0.4, 2.45, z), (0.4, 0.08, 1.1), [c, '#ffffff'][j % 2], 'clean', R=rotm(0, 0.2, 0))
        noob(sc, (x, 0.12, z + 0.75), 0.8, 0.0, mood='shock' if k % 2 else 'smile', arm=0.1,
             arm2=2.0 + 0.3 * math.sin(t * 8 + k) if k % 3 == 0 else 0.2, look=(-0.6, 0), **rperson(rng))
    for sx in (-1.2, 7.0):
        V(sc, (sx - 2.2, 2.0, 5.6), (0.1, 3.8, 0.1), '#5a3a22', 'plank')
    sc.box((0.5, 3.45, 5.6), (2.7, 0.3, 0.03), '#ffd23f', SMOOTH, round_=0.02)
    label(sc, (0.5, 3.45, 5.56), 'MARKET', 0.34, (0.6, 0.15, 0.1))


def dog_park(sc, t, seed):
    suburb(sc, t, seed)
    clear_lawn(sc, (-6, 6))
    town_life(sc, t, seed, cars=False, kids=False)
    for x in np.arange(-5, 5.1, 0.5):
        V(sc, (x, 0.6, 4.55), (0.08, 0.9, 0.06), '#ffffff', 'clean')
    V(sc, (0, 0.9, 4.55), (10, 0.08, 0.05), '#ffffff', 'clean')
    signboard(sc, (-1.3, 1.15, 4.5), 0.55, 0.17, '#2e7d32', 'DOG PARK', (1, 1, 1), 0.2)


def puffs(sc, p, t, n=5, col='#9a9aa2', rise=1.0, s=1.0):
    for k in range(n):
        ph = (t * 0.7 + k / n) % 1.0
        sc.ell((p[0] + 0.15 * math.sin(k * 2.1) + 0.3 * ph * math.sin(k), p[1] + ph * rise, p[2]),
               ((0.12 + 0.2 * ph) * s,) * 3, col, SMOOTH)


def van(sc, x, z, t, dirn=1):
    """the baker's van, cab toward +x*dirn."""
    sc.push((x, 0, z), Ry(0 if dirn > 0 else math.pi), 1.0)
    V(sc, (-0.3, 1.05, 0), (2.4, 1.5, 1.4), '#f4f4f0', 'clean')
    V(sc, (1.25, 0.8, 0), (0.8, 1.0, 1.38), '#f4f4f0', 'clean')
    V(sc, (1.2, 1.2, 0), (0.6, 0.45, 1.4), '#8fc3e6', 'clean')
    V(sc, (-0.3, 0.95, -0.71), (2.2, 0.14, 0.01), '#ff8fd1')
    label(sc, tuple(sc._w((-0.3, 1.4, -0.72))), 'BAKERY', 0.3, (0.85, 0.25, 0.45))
    for wx in (-1.0, 1.1):
        for sz in (-0.72, 0.72):
            sc.cyl((wx, 0.3, sz), 0.3, 0.07, '#1c1c1e', SMOOTH, round_=0.03, R=rotm(0, math.pi / 2, 0))
    sc.pop()


def golf_cart(sc, x, z, yaw, t):
    """mayor's golf cart, forward = local -z (so yaw works like a person's)."""
    sc.push((x, 0, z), Ry(yaw), 1.0)
    sc.box((0, 0.42, 0), (0.5, 0.16, 0.95), '#ffffff', SMOOTH, round_=0.06)
    sc.box((0, 0.58, -0.75), (0.48, 0.14, 0.22), '#ffffff', SMOOTH, round_=0.06)
    sc.box((0, 0.66, 0.05), (0.46, 0.06, 0.32), '#2e7d32', SMOOTH, round_=0.03)
    sc.box((0, 0.92, 0.38), (0.46, 0.26, 0.05), '#2e7d32', SMOOTH, round_=0.03)
    label(sc, tuple(sc._w((0, 0.6, -0.98))), 'MAYOR', 0.12, (0.2, 0.2, 0.25))
    for sx in (-0.5, 0.5):
        for sz in (-0.62, 0.6):
            sc.cyl((sx, 0.2, sz), 0.2, 0.06, '#1c1c1e', SMOOTH, round_=0.03, R=rotm(0, 0, math.pi / 2))
    sc.cap((0.2, 0.75, -0.42), (0.2, 0.95, -0.32), 0.02, '#2a2a30', mat=SMOOTH)
    sc.cyl((0.2, 0.97, -0.3), 0.11, 0.015, '#2a2a30', SMOOTH, round_=0.005, R=rotm(0, 0.9, 0))
    sc.pop()


def shopping_cart(sc, x, z, yaw):
    """forward = local -z."""
    sc.push((x, 0, z), Ry(yaw), 1.0)
    V(sc, (0, 0.75, 0), (0.7, 0.5, 0.95), '#c8c8d0', 'ribs')
    V(sc, (0, 0.5, 0), (0.6, 0.04, 0.85), '#a8a8b0', 'metal')
    V(sc, (0, 1.08, 0.6), (0.72, 0.06, 0.06), '#e8322b', 'clean')
    for sx in (-0.3, 0.3):
        V(sc, (sx, 0.9, 0.55), (0.04, 0.36, 0.2), '#a8a8b0', 'metal')
        for sz in (-0.4, 0.4):
            V(sc, (sx, 0.25, sz), (0.04, 0.5, 0.04), '#a8a8b0', 'metal')
            V(sc, (sx, 0.07, sz), (0.06, 0.12, 0.12), '#2a2a30')
    sc.pop()


def grans_cart(sc, x, z, t, run=1.0):
    """two grandmas sprinting behind a shopping cart with Bea in it, heading toward +x."""
    yaw = -math.pi / 2
    shopping_cart(sc, x, z, yaw)
    bea(sc, (x - 0.05, 0.38, z), 0.85, yaw, sit=True, pose='lunge', mood='shock', look=(0, 0.2))
    for k, dz in enumerate((-0.42, 0.42)):
        a = noob(sc, (x - 1.05 - 0.15 * k, 0.12, z + dz), 0.82, yaw, walk=t * 16 * run + k, swing=1.0 * run, hold=0.9,
                 mood='smug' if k == 0 else 'smile', look=(0, 0.1), **GRANS[k])


def hill_y(x, z):
    q = 1 - (x / 7.0) ** 2 - ((z + 5.6) / 3.6) ** 2
    return -1.55 + 2.7 * math.sqrt(max(0.0, q))


HTOP = hill_y(0, -5.6)


def hill_set(sc, t, seed, cars=True, chairs=True, lights=0.0):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=False)
    sc.ell((0, -1.55, -5.6), (7.0, 2.7, 3.6), '#4caf3c', SMOOTH)
    for k, (x, z) in enumerate(((-3.4, -6.0), (3.6, -6.4))):
        sc.push((0, hill_y(x, z) - 0.05, 0), None, 1.0); vtree(sc, x, z, 1.1, k); sc.pop()
    for k, (x, z) in enumerate(((-1.8, -4.6), (2.0, -4.4), (-2.6, -7.0), (1.4, -7.2))):
        sc.push((0, hill_y(x, z) - 0.02, 0), None, 1.0); flowers(sc, x, z, 5, seed=k); sc.pop()
    if chairs:
        chair(sc, -0.65, HTOP - 0.02, -5.6, 0.0, '#c0392b')
        chair(sc, 0.65, HTOP - 0.02, -5.6, 0.0, '#1f3a6e')
        sc.cyl((1.05, HTOP + 0.15, -5.7), 0.07, 0.15, '#c0392b', SMOOTH, round_=0.02)      # thermos
    if lights > 0:
        house_lights(sc, seed, lights)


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
        V(sc, (x + dx, 1.3, zf - 0.12), (0.14, 0.18, 0.14), '#fff1c0', glow=True)


def tday_table(sc, t, empty=True):
    """Thanksgiving on the front lawn: long table, turkey, four very patient relatives."""
    sc.box((0, 0.74, -3.5), (1.9, 0.04, 0.55), '#f4f1ea', SMOOTH, round_=0.02)
    sc.box((0, 0.62, -3.5), (1.92, 0.1, 0.57), '#c0392b', SMOOTH, round_=0.01)
    for sx in (-1.7, 1.7):
        for sz in (-3.9, -3.1):
            sc.box((sx, 0.36, sz), (0.04, 0.36, 0.04), '#6b4226', SMOOTH, round_=0.01)
    sc.ell((0, 0.92, -3.55), (0.32, 0.2, 0.24), '#b8742e', SMOOTH)                    # turkey
    for sx in (-1, 1):
        sc.cap((sx * 0.18, 0.95, -3.7), (sx * 0.3, 1.08, -3.82), 0.06, '#c98a4b', mat=SMOOTH)
        sc.ell((sx * 0.31, 1.1, -3.84), (0.05, 0.05, 0.05), '#ffffff', SMOOTH)
    sc.cyl((0, 0.79, -3.55), 0.4, 0.015, '#ffffff', SMOOTH, round_=0.01)
    for k, x in enumerate((-1.45, -0.75, 0.75, 1.45)):
        sc.cyl((x, 0.79, -3.65), 0.16, 0.012, '#ffffff', SMOOTH, round_=0.005)
        sc.ell((x + 0.2, 0.86, -3.5), (0.04, 0.07, 0.04), '#cfe8f5', SMOOTH)
        if k == 1:
            sc.ell((x, 0.83, -3.65), (0.08, 0.04, 0.08), '#e8a040', SMOOTH)
    chair(sc, 2.35, 0.0, -3.5, math.pi / 2, '#6b4226')                                # Ray's chair (empty)
    sc.box((2.35, 1.42, -3.5), (0.18, 0.08, 0.01), '#ffffff', SMOOTH, round_=0.01, R=Ry(math.pi / 2))
    label(sc, (2.32, 1.42, -3.5), 'RAY', 0.1, (0.2, 0.2, 0.2))


def speed_lines(ctx, t, a=0.5, dirn=1):
    rng = np.random.default_rng(int(t * 30) % 7 + 1)
    ctx.save()
    for k in range(14):
        y = rng.uniform(0.08, 0.95) * H
        L = rng.uniform(0.15, 0.35) * W
        x = rng.uniform(-0.2, 1.0) * W
        if 0.62 * H < y < 0.76 * H:
            continue
        ctx.set_source_rgba(1, 1, 1, a * rng.uniform(0.3, 0.7))
        ctx.set_line_width(rng.uniform(3, 7))
        ctx.move_to(x, y); ctx.line_to(x + L * dirn, y); ctx.stroke()
    ctx.restore()


def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def phone_ui(ctx, t, kind):
    """big phone screen insert (upper half of the frame): the late tracker map, or Dad's text."""
    k = min(1.0, t / 0.18)
    s = 0.6 + 0.4 * (1 - (1 - k) ** 3)
    pw, ph = 560 * s, 860 * s
    x0, y0 = (W - pw) / 2, 120 + (1 - s) * 200
    ctx.save()
    rrect(ctx, x0 - 18, y0 - 18, pw + 36, ph + 36, 70 * s); ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.fill()
    rrect(ctx, x0, y0, pw, ph, 54 * s); ctx.clip()
    ctx.select_font_face('Poppins', 0, 1)
    if kind == 'map':
        ctx.set_source_rgb(0.95, 0.93, 0.86); ctx.paint()
        pan = t * 60
        ctx.set_source_rgb(0.72, 0.88, 0.62)
        for (bx, by, bw, bh) in ((40, 300, 180, 160), (330, 520, 200, 220), (60, 700, 150, 120), (360, 180, 160, 120)):
            ctx.rectangle(x0 + (bx * s - pan) % (pw + 200) - 100, y0 + by * s, bw * s, bh * s); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(26 * s)
        for k2 in range(5):
            xx = x0 + ((k2 * 170 - pan) % (pw + 200)) - 100
            ctx.move_to(xx, y0); ctx.line_to(xx + 80 * s, y0 + ph); ctx.stroke()
        for yy in (260, 480, 680):
            ctx.move_to(x0, y0 + yy * s); ctx.line_to(x0 + pw, y0 + yy * s + 40 * s); ctx.stroke()
        ctx.set_source_rgb(0.12, 0.23, 0.43); ctx.rectangle(x0, y0, pw, 120 * s); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); ctx.set_font_size(44 * s)
        e = ctx.text_extents('LATE TRACKER'); ctx.move_to(x0 + (pw - e[4]) / 2, y0 + 80 * s); ctx.show_text('LATE TRACKER')
        cx, cy = x0 + pw / 2, y0 + ph * 0.56
        pr = (t * 1.6) % 1.0
        ctx.set_source_rgba(1, 0.2, 0.2, 0.5 * (1 - pr)); ctx.arc(cx, cy, (30 + 90 * pr) * s, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(0.2, 0.45, 1.0); ctx.arc(cx + 10 * s, cy + 6 * s, 26 * s, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(6 * s); ctx.arc(cx + 10 * s, cy + 6 * s, 26 * s, 0, 2 * math.pi); ctx.stroke()
        ctx.set_source_rgb(0.95, 0.15, 0.15); ctx.arc(cx, cy, 24 * s, 0, 2 * math.pi); ctx.fill()
        for txt, dy, col in (('LATE: 1', -70, (0.9, 0.1, 0.1)), ('YOU', 80, (0.15, 0.35, 0.9))):
            ctx.set_font_size(36 * s); e = ctx.text_extents(txt)
            rrect(ctx, cx - e[4] / 2 - 16 * s, cy + dy * s - 34 * s, e[4] + 32 * s, 50 * s, 20 * s)
            ctx.set_source_rgb(1, 1, 1); ctx.fill()
            ctx.move_to(cx - e[4] / 2, cy + dy * s); ctx.set_source_rgb(*col); ctx.show_text(txt)
    else:
        ctx.set_source_rgb(0.96, 0.96, 0.98); ctx.paint()
        ctx.set_source_rgb(0.9, 0.9, 0.93); ctx.rectangle(x0, y0, pw, 130 * s); ctx.fill()
        ctx.set_source_rgb(0.75, 0.3, 0.25); ctx.arc(x0 + 80 * s, y0 + 70 * s, 38 * s, 0, 2 * math.pi); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); ctx.set_font_size(36 * s); ctx.move_to(x0 + 62 * s, y0 + 84 * s); ctx.show_text('D')
        ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.set_font_size(42 * s); ctx.move_to(x0 + 140 * s, y0 + 86 * s); ctx.show_text('Dad')
        ctx.set_font_size(26 * s); ctx.set_source_rgb(0.5, 0.5, 0.55)
        ctx.move_to(x0 + pw / 2 - 60 * s, y0 + 200 * s); ctx.show_text('Today 7:02 PM')
        msgs = ['Fireworks tonight!', 'Hill. 8:30.', "Don't be late :)"]
        for k2, m in enumerate(msgs):
            tt = t - 0.12 * k2
            if tt < 0:
                continue
            a2 = min(1, tt / 0.12)
            ctx.set_font_size(40 * s); e = ctx.text_extents(m)
            by = y0 + (260 + k2 * 110) * s
            rrect(ctx, x0 + 36 * s, by, e[4] + 60 * s, 86 * s, 36 * s)
            ctx.set_source_rgba(0.88, 0.88, 0.92, a2); ctx.fill()
            ctx.move_to(x0 + 66 * s, by + 58 * s); ctx.set_source_rgba(0.1, 0.1, 0.12, a2); ctx.show_text(m)
        ctx.set_font_size(28 * s); ctx.set_source_rgb(0.85, 0.2, 0.2)
        ctx.move_to(x0 + pw - 250 * s, y0 + 630 * s); ctx.show_text('Read 8:56 PM')
    ctx.restore()


# ---------------------------------------------------------------- shots
TINT = {}
GOLDK = {(i, p) for i in range(5, 14) for p in range(4)} | {(14, 0)}
SUN = {(0, 1): (0.5, 0.2, 0.15, 'wait'), (1, 1): (0.8, 0.1, 0.08, 'annoyed'), (2, 0): (0.2, 0.1, 0.075, 'annoyed'),
       (5, 0): (0.8, 0.18, 0.11, 'annoyed'), (9, 0): (0.5, 0.085, 0.1, 'stare'), (14, 0): (0.8, 0.32, 0.09, 'happy'),
       (15, 0): (0.82, 0.09, 0.075, 'happy'), (15, 1): (0.82, 0.09, 0.075, 'happy'), (13, 0): (0.8, 0.25, 0.09, 'stare')}
PHONE = {(7, 0): 'map', (8, 1): 'text'}
SPEED = {(6, 1): 1, (6, 2): 1, (6, 3): 1, (12, 0): 1, (12, 1): 1, (12, 2): 1}
DIST = {(0, 0): 1.0, (0, 1): 1.0, (2, 0): 1.65, (2, 1): 1.6, (3, 2): 1.6, (1, 0): 1.2, (1, 1): 1.25, (5, 0): 1.0, (4, 1): 1.0, (13, 0): 1.0, (14, 0): 1.0,
        (14, 1): 1.0, (12, 2): 1.3, (7, 0): 1.3, (8, 1): 1.3, (9, 0): 1.35, (4, 0): 1.2, (6, 1): 1.3, (6, 2): 1.3, (6, 3): 1.3,
        (12, 0): 1.35, (12, 1): 1.35}
SUNSET_T = 1.25                     # in shot (14, 1): when the sun is gone and the fireworks start


def sun_for(i, part, t):
    if (i, part) == (14, 1):
        k = min(1.0, t / SUNSET_T)
        y = 0.3 + 0.42 * k * k
        return (0.62, y, 0.1, 'happy') if k < 1 else None
    if (i, part) in SUN:
        return SUN[(i, part)]
    if (i, part) in GOLDK:
        return (0.8, 0.22, 0.085, 'annoyed')
    return (0.82, 0.09, 0.075, 'wait')


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.5)

    def b(t):
        LIGHT['kind'] = 'gold' if (i, part) in GOLDK else 'day'
        LIGHT['mix'] = None
        SKY['fw'] = None
        if (i, part) == (14, 1):
            LIGHT['kind'] = 'gold'
            LIGHT['mix'] = min(1.0, max(0.0, (t - 0.45) / 1.1))
            SKY['fw'] = t - SUNSET_T if t > SUNSET_T - 0.4 else None
        SKY['sun'] = sun_for(i, part, t)
        if SKY['sun'] is not None:
            SKY['sun'] = tuple(SKY['sun'][:4]) + (t + i,)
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
        sc = Scene(); sc.labels = []; u = t / max(dur, 0.1)
        key = (i, part)
        # ---------------- 0: the rule
        if key == (0, 0):
            plaza(sc, t, 0, hour=3, minute=10, deco=False)
            crowd(sc, t, 1, n=22, xr=(-8, 8), pets=0.6, far=6, avoid=(0.3, 2.4, 0))
            a = bea_ride(sc, 0.6, -1.9, 0.35, t, mood='smug', look=(-0.6, 0.1), arm=0.1, arm2=1.6, hold=0.6)
            rx = -2.6 + 1.4 * u
            noob(sc, (rx, 0.12, -2.1), 0.9, -math.pi / 2 + 0.3, walk=t * 15, swing=1.0, mood='shock', look=(0.5, 0.2),
                 skin='#f2c9a8', shirt='#ffffff', jacket='#3a3a40', pants='#3a3a40', hat='hair', hair='#3b2414')
            return (sc,) + zoom_in(t, dur, (0.2, 2.2, -6.6), (0.2, 1.5, -1.9))
        if key == (0, 1):
            street(sc, t, 2); crowd(sc, t, 3, n=16, xr=(-7, 7), pets=0.5, near=1.0, look_at=(0, 0.8))
            rx = -1.6 + 2.2 * u
            a = noob(sc, (rx, 0.12, -1.9), 0.95, -math.pi / 2 + 0.5, walk=t * 16, swing=1.0, mood='shock', look=(0.5, 0.3),
                     skin='#f2c9a8', shirt='#ffffff', jacket='#3a3a40', pants='#3a3a40', hat='hair', hair='#3b2414', hold=0.3)
            h = a['hand-1']
            sc.box((h[0], h[1] - 0.12, h[2]), (0.18, 0.13, 0.05), '#6b4226', SMOOTH, round_=0.02)
            for k, x in enumerate((-2.6, 2.4)):
                p = noob(sc, (x, 0.12, -1.7), 0.85, 0.4 * (1 if x < 0 else -1), mood='flat', look=(0, 0.9), lid=0.3,
                         **rperson(np.random.default_rng(40 + k)))
                shades(sc, p, 0.85, 0.4 * (1 if x < 0 else -1))
            return (sc,) + cam((0.0, 1.15, -7.4), (0.0, 3.4, 3.5), t, dur, 0.12, 0.006, 52)
        # ---------------- 1: Uncle Ray
        if key in ((1, 0), (1, 1)):
            street(sc, t, 5, kids=False); crowd(sc, t, 6, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            tday_table(sc, t)
            signboard(sc, (-2.7, 1.35, -3.2), 0.45, 0.18, '#ffffff', 'DINNER 2PM', (0.75, 0.2, 0.15), 0.17)
            V(sc, (-2.7, 0.6, -3.15), (0.06, 1.2, 0.06), '#6b4226', 'plank')
            ray_on = key == (1, 1)
            for k, x in enumerate((-1.45, -0.75, 0.75, 1.45)):
                if ray_on:
                    kw = dict(mood='angry' if k == 0 else 'flat', look=(0.9, 0.1), lid=0.2)
                    if k == 0:
                        kw.update(arm2=1.5, hold=0.0)
                else:
                    kw = dict(mood='flat', lid=0.55, look=(0.3 * math.sin(k), 0.2))
                    if k == 2:
                        kw.update(pose='facepalm')
                p = seated(sc, person, x, 0.0, -2.95, 0.0, 0.85, ['#6b4226', '#8a5a33'][k % 2], **kw, **FAMILY[k])
                if k in (1, 3):
                    shades(sc, p, 0.85, 0.0)
            vc.dog(sc, (0.4, 0.0, -4.3), 0.6, 0.5, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, mood='smile', talk=tk(t, 1, 9) * 0.3)
            if ray_on:
                rx = 3.8 - 1.0 * min(1, u * 1.6)
                a = noob(sc, (rx, 0.0, -3.4), 0.92, math.pi / 2 - 0.4, walk=t * 10 * (1 if u < 0.6 else 0), swing=1.0 if u < 0.6 else 0,
                         mood='smile', look=(-0.4, 0.2), pose='wave' if u > 0.55 else None, hold=0.7, **RAY)
                h = a['hand-1']
                sc.cyl((h[0], h[1] + 0.1, h[2] - 0.1), 0.2, 0.04, '#d8954a', SMOOTH, round_=0.03)
                label(sc, (-1.45, 2.5, -2.95), 'finally.', 0.17, kind='bubble')
                return (sc,) + cam((2.6, 2.4, -6.9), (1.0, 1.35, -3.2), t, dur, 0.12, 0.006, 50)
            return (sc,) + cam((0.3, 2.5, -7.4), (0.1, 1.35, -3.2), t, dur, 0.12, 0.005, 50)
        # ---------------- 2: teens
        if key == (2, 0):
            street(sc, t, 9); crowd(sc, t, 10, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            signboard(sc, (-2.6, 1.7, -2.45), 0.6, 0.2, '#1f3a6e', 'CURFEW: SUNSET', (1, 1, 1), 0.17)
            V(sc, (-2.6, 0.8, -2.4), (0.07, 1.6, 0.07), '#3a3a40', 'metal')
            for k, x0 in enumerate((-1.2, 0.1, 1.4)):
                x = x0 + 0.12 * t
                p = noob(sc, (x, 0.12, -1.9 - 0.15 * (k % 2)), 0.9, -math.pi / 2 + 0.9, walk=t * 2.2 + k, swing=0.5, mood='smug',
                         look=(-0.3, -0.2) if k == 1 else (-0.5, 0.1), arm=0.1, arm2=1.0 if k == 1 else 0.1, hold=0.8 if k == 1 else 0,
                         **TEENS[k])
                shades(sc, p, 0.9, -math.pi / 2 + 0.9)
                if k == 1:
                    h = p['hand1']; phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 0.9, 1.3, 0.9)
            return (sc,) + cam((0.4, 2.0, -5.0), (0.2, 1.55, -1.9), t, dur, 0.15, 0.006, 50)
        if key == (2, 1):
            street(sc, t, 11, kids=False); crowd(sc, t, 12, n=12, xr=(-7, 7), pets=0.5, near=1.0, cheer=True)
            for k, x in enumerate((-1.25, 0.0, 1.25)):
                p = noob(sc, (x, 0.12, -1.9), 0.9, 0.25 * (1 - k), mood='smug', look=(0, 0.2),
                         pose=['dance', 'cheer', 'dance'][k], **TEENS[k])
                shades(sc, p, 0.9, 0.25 * (1 - k))
                aura_glow(sc, (x, 1.3, -1.9), t + k, 0.65, 9)
            return (sc,) + cam((0.0, 1.2, -4.8), (0.0, 1.85, -1.9), t, dur, 0.15, 0.008, 52)
        # ---------------- 3: Bea
        if key == (3, 0):
            street(sc, t, 13); crowd(sc, t, 14, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            k = min(1.0, u / 0.55); k = 1 - (1 - k) ** 2
            bx = -2.2 + 2.2 * k
            bea_ride(sc, bx, -1.9, -math.pi / 2 + 1.3 * k, t, mood='smug', look=(0, 0.2), arm=0.1, arm2=0.15, lid=0.2)
            return (sc,) + cam((0.7, 0.85, -5.0), (0.0, 1.8, -1.9), t, dur, 0.12, 0.006, 50)
        if key == (3, 1):
            street(sc, t, 15); crowd(sc, t, 16, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            a = bea(sc, (-0.55, 0.12, -1.9), 0.95, -0.9, mood='smug', look=(0.4, -0.3), arm2=0.9, hold=0.9)
            ticket_book(sc, a['hand1'], -0.9)
            noob(sc, (0.85, 0.12, -1.9), 0.85, 0.9, mood='shock', look=(-0.4, 0.2), arm=0.1, arm2=1.2, hold=0.4, **GRANS[0])
            return (sc,) + cam((0.2, 1.9, -5.4), (0.2, 1.4, -1.9), t, dur, 0.15, 0.005, 50)
        if key == (3, 2):
            street(sc, t, 17); crowd(sc, t, 18, n=12, xr=(-7, 7), pets=0.5, near=1.0, look_at=(-0.6, 0))
            bea(sc, (-0.75, 0.12, -1.9), 0.95, -0.7, mood='smug', look=(0.4, -0.5), pose='point')
            turtle(sc, (0.75, 0.12, -2.1), 0.75, 0.5, t, walk=t * 2, mood='flat', ticket=True, look=(-0.3, 0))
            label(sc, (2.2, 2.6, 4.25), 'a turtle??', 0.17, kind='bubble')
            return (sc,) + cam((0.2, 1.6, -5.0), (0.2, 1.15, -1.9), t, dur, 0.12, 0.005, 50)
        # ---------------- 4: fireworks tonight / the hill
        if key == (4, 0):
            plaza(sc, t, 19, hour=7, minute=40)
            crowd(sc, t, 20, n=18, xr=(-7, 7), pets=0.6, near=-2.2, far=4.6, walking=True, look_at=(0, 0.6), avoid=(0, 2.5, -1))
            return (sc,) + swoop((-1.2, 2.0, -5.5), (0.8, 2.6, -4.8), (0, 2.6, 3.0), (0, 2.9, 3.0), t, dur, 52, 0.006)
        if key == (4, 1):
            hill_set(sc, t, 21)
            seated(sc, dad, -0.65, HTOP - 0.02, -5.6, 0.0, 0.92, chair_on=False, mood='smile', talk=speak(t), look=(0.2, 0.1),
                   pose='wave')
            vc.dog(sc, (1.25, hill_y(1.25, -5.3), -5.3), 0.55, 0.4, fur='#c98a4b', belly='#f0d7b2', ear='#7c4f28', t=t, lid=0.3)
            return (sc,) + cam((0.4, HTOP + 1.75, -9.8), (0.15, HTOP + 1.3, -5.6), t, dur, 0.08, 0.004, 62)
        # ---------------- 5: 8:55
        if key == (5, 0):
            plaza(sc, t, 22, hour=8, minute=55)
            crowd(sc, t, 23, n=12, xr=(-7, 7), pets=0.5, near=1.0, look_at=(0, 0.8))
            return (sc,) + cam((2.2, 4.6, -2.0), (0.0, 7.4, 5.3), t, dur, 0.18, 0.004, 46)
        if key == (5, 1):
            plaza(sc, t, 24, hour=8, minute=55, deco=True)
            late_board(sc, -0.7, 1.4, 'LATE: 1', '8:55 PM')
            crowd(sc, t, 25, n=12, xr=(-7, 7), pets=0.5, near=1.5, walking=False, look_at=(-0.5, 0.3), mood='angry')
            rng = np.random.default_rng(26)
            for k, (x, z) in enumerate(((-2.9, -0.4), (0.3, 0.1), (2.2, -0.2))):
                yaw = 2.4 if x > -1.3 else -2.4
                p = noob(sc, (x, 0.12, z), 0.85, yaw * 0.35, mood=['angry', 'flat', 'shock'][k], look=(-0.6 * (1 if x > -1.3 else -1), 0.2),
                         **rperson(rng))
                shades(sc, p, 0.85, yaw * 0.35)
            bea(sc, (1.5, 0.12, -1.0), 0.95, 0.7, mood='angry', look=(-0.3, 0.1), pose='point')
            label(sc, (2.2, 2.35, -0.2), 'who is it??', 0.17, kind='bubble')
            return (sc,) + cam((0.6, 2.1, -4.6), (0.1, 1.9, 0.4), t, dur, 0.12, 0.005, 50)
        # ---------------- 6: the chase
        if key == (6, 0):
            street(sc, t, 27); crowd(sc, t, 28, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            bea_ride(sc, 0.0, -1.9, -0.25, t, mood='angry', look=(0.2, 0.1), pose='lunge')
            return (sc,) + cam((0.4, 1.7, -4.0), (0.0, 1.75, -1.9), t, dur, 0.3, 0.012, 48)
        if key == (6, 1):
            market(sc, t, 29); crowd(sc, t, 30, n=10, xr=(-8, 8), pets=0.4, near=1.0, look_at=(-0.6, 0), mood='shock')
            bx = -3.0 + 6.0 * u
            bea_ride(sc, bx, -1.9, -math.pi / 2 + 0.35, t, mood='angry', look=(-0.3, 0), pose='lunge')
            return (sc,) + swoop((bx - 2.8, 1.6, -5.6), (bx - 1.2, 1.9, -5.4), (bx, 1.4, -1.9), (bx, 1.4, -1.9), t, dur, 52, 0.012)
        if key == (6, 2):
            plaza(sc, t, 31, hour=8, minute=57)
            crowd(sc, t, 32, n=14, xr=(-7, 7), pets=0.5, near=1.0, jump=True, mood='shock', walking=False, look_at=(0.5, 0))
            bx = -3.2 + 6.4 * u
            bea_ride(sc, bx, 0.2, -math.pi / 2 + 0.3, t, mood='angry', look=(-0.3, 0), pose='lunge')
            return (sc,) + swoop((bx + 1.5, 1.4, -4.2), (bx - 1.5, 1.8, -4.4), (bx, 1.3, 0.2), (bx, 1.3, 0.2), t, dur, 54, 0.012)
        if key == (6, 3):
            dog_park(sc, t, 33); crowd(sc, t, 34, n=8, xr=(-7, 7), pets=0.3, near=3.0)
            bx = -2.8 + 5.6 * u
            bea_ride(sc, bx, -0.3, -math.pi / 2 + 0.3, t, mood='shock', look=(-0.6, 0.1), pose='lunge')
            for k in range(4):
                dx = -1.3 - 0.8 * k
                vc.dog(sc, (bx + dx, 0.0 + abs(math.sin(t * 11 + k)) * 0.15, -0.3 + 0.5 * math.sin(k * 2.3)), 0.6, -math.pi / 2,
                       fur=['#c98a4b', '#f2f2f2', '#3b2a20', '#ffb02e'][k], t=t, walk=t * 16, swing=1.0, talk=tk(t, k, 12) * 0.5)
            return (sc,) + swoop((bx + 2.0, 1.5, -4.6), (bx - 0.5, 1.8, -4.8), (bx - 0.8, 1.0, -0.3), (bx - 0.8, 1.0, -0.3), t, dur, 54,
                                 0.012)
        # ---------------- 7: the dot
        if key == (7, 0):
            street(sc, t, 35); crowd(sc, t, 36, n=10, xr=(-7, 7), pets=0.5, near=1.0)
            a = bea_ride(sc, 0.0, -1.9, 0.0, t, mood='angry', look=(0.0, -0.5), arm=0.1, arm2=1.0, hold=0.8)
            h = a['hand1']; phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 0.0, 1.4, 0.9)
            return (sc,) + cam((0.2, 1.5, -4.6), (0.0, 1.7, -1.9), t, dur, 0.15, 0.005, 50)
        if key == (7, 1):
            street(sc, t, 37); crowd(sc, t, 38, n=12, xr=(-7, 7), pets=0.5, near=1.0, laughing=True, walking=False)
            bea_ride(sc, 0.3 * math.sin(t * 4), -1.9, t * 5.0, t, mood='shock', look=(0.6 * math.sin(t * 6), 0.1), pose='shrug')
            label(sc, (2.3, 2.5, 4.25), "she's lapping herself", 0.17, kind='bubble')
            return (sc,) + cam((0.0, 2.6, -5.8), (0.0, 1.3, -1.9), t, dur, 0.12, 0.006, 50)
        # ---------------- 8: the text
        if key in ((8, 0), (8, 1)):
            street(sc, t, 39); crowd(sc, t, 40, n=10, xr=(-7, 7), pets=0.5, near=1.0)
            mood = 'flat' if key == (8, 0) else ('flat' if t < 0.5 else 'shock')
            a = bea(sc, (0.0, 0.12, -1.9), 0.95, 0.0, mood=mood, look=(0.0, -0.45), arm=0.1, arm2=1.0, hold=0.8)
            h = a['hand1']; phone(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 0.0, 1.4, 0.9)
            if key == (8, 0):
                return (sc,) + cam((0.5, 2.1, -4.3), (0.0, 1.9, -1.9), t, dur, 0.25, 0.004, 48)
            return (sc,) + cam((0.0, 1.9, -3.9), (0.0, 1.95, -1.9), t, dur, 0.2, 0.004, 48)
        # ---------------- 9: it was her
        if key == (9, 0):
            plaza(sc, t, 41, hour=8, minute=56)
            late_board(sc, 1.3, 1.0, 'LATE: BEA', '8:56 PM', alarm=1.0, t=t)
            crowd(sc, t, 42, n=14, xr=(-7, 7), pets=0.5, near=1.5, walking=False, look_at=(0, 0.1), mood='shock')
            bea(sc, (-0.4, 0.12, -1.0), 0.95, 0.15, mood='shock', look=(0.2, 0.3))
            return (sc,) + cam((-0.2, 1.7, -4.6), (-0.3, 2.0, -1.0), t, dur, 0.35, 0.004, 50)
        # ---------------- 10-11: the choice
        if key == (10, 0):
            street(sc, t, 43); crowd(sc, t, 44, n=10, xr=(-7, 7), pets=0.5, near=1.0, walking=False)
            a = bea_ride(sc, 0.0, -1.9, -0.3, t, siren=False, mood='sad', look=(0.3, -0.6), arm=0.1, arm2=0.9, hold=0.9)
            ticket_book(sc, a['hand1'], -0.3)
            sc.box((0.45, 0.95, -2.25), (0.16, 0.1, 0.01), '#ffd23f', SMOOTH, round_=0.01)
            label(sc, (0.45, 0.95, -2.27), '31 YRS ON TIME', 0.045, (0.12, 0.2, 0.4))
            return (sc,) + cam((0.9, 1.7, -3.9), (0.15, 1.6, -1.9), t, dur, 0.22, 0.003, 46)
        if key in ((10, 1), (11, 0)):
            street(sc, t, 45)
            crowd(sc, t, 46, n=14, xr=(-7, 7), pets=0.5, near=1.0, walking=False, look_at=(0, 0.2),
                  mood='shock' if key == (11, 0) else None)
            k = min(1.0, t / 0.4) if key == (10, 1) else 1.0
            a = bea_ride(sc, 0.0, -1.9, -0.15, t, mood='angry', look=(0.1, 0.2), arm=0.1, arm2=0.3 + 0.6 * k, hold=0.9 * k,
                         talk=speak(t) if key == (11, 0) else 0.0)
            h = np.array(a['hand1'])
            megaphone(sc, tuple(h), (0.75, 0.2 * k, -0.65), 0.7)
            if key == (11, 0):
                for k2, x in enumerate((-1.8, 1.9)):
                    noob(sc, (x, 0.12, -1.3), 0.85, 0.5 * (1 if x < 0 else -1), mood='shock', look=(-0.3 * x, 0.3),
                         **rperson(np.random.default_rng(47 + k2)))
                return (sc,) + cam((-0.9, 1.2, -4.3), (0.1, 2.05, -1.9), t, dur, 0.2, 0.01, 50)
            return (sc,) + cam((-0.8, 1.1, -4.6), (0.1, 1.9, -1.9), t, dur, 0.15, 0.006, 50)
        # ---------------- 12: the relay
        if key == (12, 0):
            street(sc, t, 49, cars=False); crowd(sc, t, 50, n=12, xr=(-8, 8), pets=0.5, near=1.0, cheer=True)
            x = -2.6 + 4.6 * u
            grans_cart(sc, x, -0.3, t)
            label(sc, (x - 1.1, 2.55, -0.72), 'hop in, officer', 0.17, kind='bubble')
            return (sc,) + swoop((x + 2.4, 1.5, -4.9), (x + 1.2, 1.7, -5.0), (x - 0.3, 1.0, -0.3), (x - 0.3, 1.0, -0.3), t, dur, 52, 0.012)
        if key == (12, 1):
            street(sc, t, 51, cars=False); crowd(sc, t, 52, n=12, xr=(-8, 8), pets=0.5, near=1.0, cheer=True)
            x = -3.0 + 6.0 * u
            van(sc, x, -0.3, t)
            bea(sc, (x - 0.4, 1.8 - 0.69 * 0.85 + 0.02, -0.3), 0.85, -math.pi / 2 + 0.6, sit=True, mood='shock', look=(0, 0.2), pose='cheer')
            noob(sc, (x + 1.55, 0.55, -0.95), 0.75, -0.3, mood='smile', look=(0.3, 0.2), arm=0.1, arm2=2.3, **BAKER)
            return (sc,) + swoop((x + 1.0, 2.4, -6.2), (x - 0.4, 2.7, -6.0), (x, 1.9, -0.3), (x, 1.9, -0.3), t, dur, 52, 0.012)
        if key == (12, 2):
            hill_set(sc, t, 53, cars=False, chairs=False)
            crowd(sc, t, 54, n=10, xr=(-8, 8), pets=0.4, near=3.0, cheer=True)
            x = -3.4 + 4.0 * u
            yaw = -math.pi / 2
            golf_cart(sc, x, 0.4, yaw, t)
            sc.push((x, 0, 0.4), Ry(yaw), 1.0)
            for sx, fn, kw in ((0.2, person, dict(MAYOR, mood='smug', look=(0, 0.1), arm=0.4, arm2=0.4, hold=0.9)),
                               (-0.22, bea, dict(mood='angry', look=(0.4, 0.1), pose='point'))):
                s_ = 0.8
                fn(sc, (sx, 0.69 - 3 * 0.23 * s_ + 0.02, 0.12), s_, 0.0, sit=True, **kw)
            sc.pop()
            return (sc,) + swoop((x + 3.0, 1.5, -3.6), (x + 2.2, 1.8, -4.0), (x, 1.2, 0.4), (x, 1.3, 0.4), t, dur, 52, 0.01)
        # ---------------- 13: the turtle, last three feet
        if key == (13, 0):
            hill_set(sc, t, 55)
            tx = 2.0 - 0.4 * u
            ty = hill_y(tx, -5.45)
            turtle(sc, (tx, ty, -5.45), 0.8, math.pi / 2 - 0.25, t, walk=t * 2.2, mood='flat')
            bea(sc, (tx, ty + 0.84 - 0.69 * 0.82 + 0.02, -5.45), 0.82, math.pi / 2 - 0.5, sit=True, mood='smile', look=(-0.5, 0.2),
                arm=0.1, arm2=1.4)
            seated(sc, dad, -0.65, HTOP - 0.02, -5.6, 0.0, 0.92, chair_on=False, mood='smile', look=(0.7, 0.1), pose='cheer')
            return (sc,) + cam((0.55, HTOP + 1.9, -9.9), (0.55, HTOP + 1.3, -5.6), t, dur, 0.06, 0.004, 70)
        # ---------------- 14: sat down; the sun goes home
        if key == (14, 0):
            hill_set(sc, t, 57)
            seated(sc, dad, -0.65, HTOP - 0.02, -5.6, 0.0, 0.92, chair_on=False, mood='smile', look=(0.8, 0.0), talk=speak(t) * 0.7)
            k = min(1.0, t / 0.6)
            seated(sc, bea, 0.65, HTOP - 0.02 + 0.25 * (1 - k), -5.6, 0.0, 0.92, chair_on=False, mood='smile', look=(-0.7, 0.1), lid=0.3)
            turtle(sc, (2.0, hill_y(2.0, -5.5), -5.5), 0.75, 0.5, t, mood='flat', look=(-0.4, 0))
            return (sc,) + cam((0.3, HTOP + 1.7, -9.8), (0.2, HTOP + 1.3, -5.6), t, dur, 0.1, 0.003, 60)
        if key == (14, 1):
            mix = LIGHT['mix'] or 0.0
            hill_set(sc, t, 59, lights=mix)
            seated(sc, dad, -0.65, HTOP - 0.02, -5.6, 0.0, 0.92, chair_on=False, mood='smile', look=(0.2, 0.7))
            seated(sc, bea, 0.65, HTOP - 0.02, -5.6, 0.0, 0.92, chair_on=False, mood='smile', look=(-0.2, 0.7),
                   pose='cheer' if t > SUNSET_T + 0.4 else None)
            turtle(sc, (2.0, hill_y(2.0, -5.5), -5.5), 0.75, 0.5, t, mood='flat', look=(-0.2, 0.6))
            return (sc,) + cam((0.25, HTOP + 0.8, -9.8), (0.25, HTOP + 1.95, -5.0), t, dur, 0.06, 0.003, 64)
        # ---------------- 15: speeding
        if key == (15, 0):
            street(sc, t, 61); crowd(sc, t, 62, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            a = bea(sc, (-0.6, 0.12, -1.9), 0.95, -0.8, mood='smile', look=(0.4, -0.4), arm2=0.9, hold=0.9)
            ticket_book(sc, a['hand1'], -0.8)
            turtle(sc, (0.75, 0.12, -2.0), 0.75, 0.6, t, walk=0.0, mood='flat', ticket=True, look=(-0.4, 0))
            dad(sc, (2.0, 0.12, -1.7), 0.9, -0.4, **laugh(t, 1, 0.5))
            return (sc,) + cam((0.4, 1.9, -5.4), (0.4, 1.2, -1.9), t, dur, 0.15, 0.005, 50)
        if key == (15, 1):
            street(sc, t, 61); crowd(sc, t, 62, n=12, xr=(-7, 7), pets=0.5, near=1.0)
            bea(sc, (-0.6, 0.12, -1.9), 0.95, -0.8, mood='smug', look=(0.4, -0.4), arm2=0.4)
            turtle(sc, (0.75, 0.12, -2.0), 0.75, 0.6, t, walk=0.0, mood='shock', ticket=True, look=(-0.6, 0))
            dad(sc, (2.0, 0.12, -1.7), 0.9, -0.4, **laugh(t, 1, 0.5))
            return (sc,) + cam((-0.3, 1.05, -4.7), (0.3, 0.75, -2.55), t, dur, 0.25, 0.005, 46)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (1, 1): [('+9 HRS', 0.7, 0.24, 0.35, 9, (1.0, 0.85, 0.2), 140, -0.1)],
    (2, 1): [('+1000 AURA', 0.5, 0.22, 0.05, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (6, 0): [('LOCKED IN', 0.5, 0.3, 0.05, 9, (0.3, 0.95, 0.5), 130, -0.05)],
    (9, 0): [("IT'S HER", 0.5, 0.32, 0.6, 9, (1.0, 0.3, 0.3), 140, 0.06)],
    (13, 0): [('0:01', 0.78, 0.2, 0.05, 9, (1.0, 0.3, 0.3), 150, 0.08)],
    (15, 1): [('SPEEDING', 0.5, 0.28, 0.05, 9, (1.0, 0.3, 0.3), 140, -0.08)],
}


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
        draw_labels(ctx, sc, c, g, fov, t)
        if (i, part) in SPEED:
            speed_lines(ctx, t, 0.45)
        if (i, part) in PHONE:
            phone_ui(ctx, t, PHONE[(i, part)])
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
            if k % 2 == 0 or (k in (11, 15)) or (late and k % 4 == 3) or bpm > 100:          # EXCITING: busier hats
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
        a = music(total, sum(D[:14]) + shot_off(14, 1) + 0.6, bpm=104) * 0.9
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
