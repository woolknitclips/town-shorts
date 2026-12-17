# STORY SPINE (episode 014, mood: SPOOKY)
# HERO: Ivy, Gramps' granddaughter. WANT: to never be heard singing. FLAW: stage fright - she has lip-synced in choir
#   for five years and plans to fake her night-singing turn with Gramps' old tape.
# STAKES: Gramps (the narrator, night singer for fifty years) lost his singing voice; if nobody sings, the forest
#   walks in - starting with the old oak at their fence, and Gramps' fifty-year job ends with a fake.
# THE TURN (lines 7-11): the forest can tell a tape; branches scrape, eyes blink (owls); the oak leans to the window -
#   and hums Gramps' song, his exact off-key. Reveal: it was never attacking, it was leaning in to hear.
# THE CHOICE (13-14): Ivy opens the window, where the whole street can hear, and sings for real - loud and wrong.
#   It costs her the secret she has protected for five years.
# CHANGE: next day she sings out loud in choir (the teacher drops her clipboard); the oak stays as a fan.
# PLANTS: (1) Ivy lip-syncs in choir -> she sings in choir. (2) the oak with the tire swing at the fence -> it stays,
#   with a song-requests sign; she swings on the tire. (3) "my old tape" -> "the forest can tell a tape".
# THEME (never said): being heard is scarier than the dark - and the only way anyone gets to listen.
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

OUT = 'ep18'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time nobody sings, the forest walks closer.',
         'The mayor sang once. The dentist works in a birch now.',
         'Fifty years, the night singer was me. Pure aura.',
         "Then my voice went quiet. Chat, I'm washed.",
         'And the oak with the tire swing hit our fence.',
         "Ivy's turn. She lip-syncs in choir.",
         'Her plan: my old tape, and the curtains shut.',
         'Midnight. Fog. The forest can tell a tape.',
         'Something scraped the glass. Eyes blinked in the leaves.',
         'Then the oak leaned to the window, and hummed my song.',
         'Off-key. My exact off-key.',
         "It wasn't attacking. It was leaning in to hear.",
         'A tree. Glazing me. For fifty years.',
         'Ivy opened the window. The whole street could hear.',
         'She sang. Loud. Wrong. Every word.',
         'Next day at choir, she sang. Teacher dropped her clipboard.',
         'The oak stayed, though. It requests Tuesdays.']
N = len(LINES)
SPLIT = {0: 7, 1: 4, 2: 5, 3: 5, 5: 2, 6: 5, 7: 2, 8: 4, 9: 7, 11: 3, 12: 2, 13: 4, 14: 2, 15: 6, 16: 4}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {14: 1.0}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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





# ---------------------------------------------------------------- cast for this episode (Roblox-style, rbxcast)
VS = vc.VOX_SCALE
NIGHT = (0.42, 0.48, 0.82)
KS = 0.68                                                  # kid scale
GRAMPS = dict(skin='#e9b98f', shirt='#f4f1ea', jacket='#3e6b4a', pants='#5a5a62', hat='cap', hatcol='#6b5a48',
              hair='#dcdcdc', glasses=True)
GRAMPS_PJ = dict(GRAMPS, shirt='#c8d8f0', stripes='#ffffff', pants='#c8d8f0', hat='hair')
IVY = dict(skin='#c98a5c', shirt='#ffd23f', pants='#3a6fb0', hat='bun', hair='#2a1a12')
IVY_PJ = dict(IVY, shirt='#d9c7f0', stripes='#ffffff', pants='#d9c7f0')
MAYOR = dict(skin='#f2c9a8', shirt='#ffffff', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22',
             hair='#9a9a9a')
DENT = dict(skin='#a8693f', shirt='#9fe3ff', jacket='#ffffff', pants='#5a6f8a', hat='hair', hair='#111111', glasses=True)
TEACH = dict(skin='#f2c9a8', shirt='#c0392b', jacket='#f4f1ea', pants='#2a2a30', hat='long', hair='#c94d1a',
             glasses=True)
NEIGH = [dict(skin='#f2c9a8', shirt='#ffd6e0', stripes='#ffffff', pants='#ffd6e0', hat='hair', hair='#c94d1a'),
         dict(skin='#6e4429', shirt='#9fc5e8', stripes='#ffffff', pants='#9fc5e8', hat='bun', hair='#111111'),
         dict(skin='#e2a873', shirt='#c8f0c0', stripes='#ffffff', pants='#c8f0c0', hat='hair', hair='#9a9a9a',
              glasses=True)]
LEAF = ['#2f7a34', '#3f8f3a', '#2a6a2e', '#4a9a3c']
NOTE = '#bfe6ff'


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


# ---------------------------------------------------------------- night lighting (ep16's system)
class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, eyes, notes)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.3, 0.34, 0.66), 'dim': (0.42, 0.38, 0.74), 'dark': (0.3, 0.3, 0.6),
         'dusk': (0.86, 0.6, 0.62)}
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
    if kind not in ('night', 'dim', 'dark'):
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


# ---------------------------------------------------------------- props
def note(sc, p, s=1.0, k=0, col=NOTE):
    """a chunky glowing music note."""
    x, y, z = p
    sc.ell((x, y, z), (0.07 * s, 0.055 * s, 0.03 * s), col, yarn3d.EMIT, R=rotm(0, 0, 0.4))
    sc.box((x + 0.06 * s, y + 0.13 * s, z), (0.012 * s, 0.13 * s, 0.012 * s), col, yarn3d.EMIT, round_=0.005)
    if k % 2:
        sc.box((x + 0.1 * s, y + 0.23 * s, z), (0.045 * s, 0.014 * s, 0.012 * s), col, yarn3d.EMIT, round_=0.005,
               R=rotm(0, 0, -0.5))


def notes(sc, src, t, n=5, dirn=(-1, 0.6, 0), spread=0.5, s=1.0, speed=0.6, col=NOTE, life=2.0, seed=0):
    rng = np.random.default_rng(seed)
    for k in range(n):
        ph = (t * speed + k / n) % 1.0
        d = ph * life
        x = src[0] + dirn[0] * d + spread * math.sin(k * 2.3 + t * 2) * ph
        y = src[1] + dirn[1] * d + 0.1 * math.sin(t * 4 + k)
        z = src[2] + dirn[2] * d + rng.uniform(-0.1, 0.1)
        note(sc, (x, y, z), s * (0.6 + 0.6 * math.sin(math.pi * ph)), k, col)


def lantern(sc, p, s=1.0, on=1.0):
    x, y, z = p
    V(sc, (x, y + 0.16 * s, z), (0.04 * s, 0.1 * s, 0.04 * s), '#2a2a30', 'metal')
    V(sc, (x, y, z), (0.2 * s, 0.05 * s, 0.2 * s), '#2a2a30', 'metal')
    V(sc, (x, y - 0.14 * s, z), (0.14 * s, 0.22 * s, 0.14 * s), '#ffe6a0', glow=True)
    V(sc, (x, y - 0.28 * s, z), (0.22 * s, 0.05 * s, 0.22 * s), '#2a2a30', 'metal')
    glow(sc, (x, y - 0.14 * s, z - 0.05), 0.45 * s, (1.0, 0.85, 0.5), 0.4 * on)


def boombox(sc, p, s=1.0, t=0.0, on=True):
    x, y, z = p
    sc.push(p, None, s)
    V(sc, (0, 0, 0), (0.8, 0.42, 0.26), '#2a2a30', 'metal')
    for sx in (-0.24, 0.24):
        pul = 1 + (0.06 * math.sin(t * 18) if on else 0)
        sc.cyl((sx, -0.01, -0.13), 0.12 * pul, 0.02, '#55555e', PLASTIC, R=rotm(0, math.pi / 2, 0))
        sc.cyl((sx, -0.01, -0.145), 0.05, 0.02, '#1c1c1e', PLASTIC, R=rotm(0, math.pi / 2, 0))
    V(sc, (0, 0.06, -0.135), (0.2, 0.12, 0.01), '#8fe3ff', glow=on)
    V(sc, (0, 0.28, 0), (0.6, 0.05, 0.06), '#2a2a30', 'metal')
    for sx in (-0.28, 0.28):
        V(sc, (sx, 0.24, 0), (0.05, 0.1, 0.06), '#2a2a30', 'metal')
    sc.pop()


def clipboard(sc, p, R=None):
    V(sc, p, (0.3, 0.4, 0.03), '#a0723a', 'plank', R=R)
    off = (R if R is not None else np.eye(3)) @ np.array([0, -0.02, -0.02])
    V(sc, tuple(np.array(p) + off), (0.24, 0.3, 0.01), '#f8f8f4', R=R)


def mic(sc, p):
    sc.ell(p, (0.06, 0.06, 0.06), '#2a2a30', PLASTIC)
    sc.cap((p[0], p[1] - 0.05, p[2]), (p[0], p[1] - 0.25, p[2]), 0.025, '#1c1c22', mat=PLASTIC)


# ---------------------------------------------------------------- trees
def oak(sc, x, z, t, lean=0.0, face=0.0, hum=0.0, lid=0.0, sway=0.0, smile=0.0, blush=0.0, s=1.0, tire=True,
        swing_kid=None, sign=False, pitch=0.0):
    """the big old oak (an original walking tree): thick trunk, chunky canopy, tire swing on the right branch.
    lean > 0 bends it toward -x (toward the house window). face: 0..1 knothole face appears. hum: mouth 0..1."""
    rl = lean + sway * 0.05 * math.sin(t * 1.6)
    sc.push((x, 0.0, z), rotm(0, pitch, rl), s)
    V(sc, (0, 1.15, 0), (0.72, 2.3, 0.72), '#6b4226', 'plank')
    for k, (rx, rz) in enumerate(((-0.45, 0), (0.45, 0.05), (0, -0.42), (0.05, 0.42))):
        V(sc, (rx, 0.12, rz), (0.4, 0.24, 0.4), '#5a3a20', 'plank')
    V(sc, (0.6, 2.25, 0), (1.1, 0.2, 0.2), '#6b4226', 'plank', R=rotm(0, 0, 0.35))       # swing branch
    V(sc, (-0.55, 2.4, 0), (0.9, 0.18, 0.18), '#6b4226', 'plank', R=rotm(0, 0, -0.45))
    for k, (cx, cy, cz, sx, sy, sz) in enumerate(((0, 3.15, 0, 2.7, 1.5, 2.2), (-1.1, 2.85, 0.15, 1.4, 1.1, 1.5),
                                                  (1.15, 2.95, -0.1, 1.5, 1.2, 1.6), (0.1, 3.95, 0.1, 1.7, 0.8, 1.5),
                                                  (-0.4, 3.3, -0.85, 1.3, 1.0, 0.6))):
        V(sc, (cx, cy + 0.04 * math.sin(t * 1.3 + k), cz), (sx, sy, sz), LEAF[k % 4], 'fur')
    if face > 0:
        zf = -0.37
        ey = 1.65
        for sx in (-0.16, 0.16):
            h = 0.13 * face * max(0.12, 1 - lid)
            sc.ell((sx, ey, zf), (0.085, h, 0.03), '#2a170c', SMOOTH)
            if lid < 0.7:
                sc.ell((sx + 0.025, ey + 0.035, zf - 0.025), (0.022, 0.022 * face, 0.01), '#fff6d0', yarn3d.EMIT)
            V(sc, (sx, ey + 0.2, zf), (0.18, 0.04, 0.02), '#3a2312', R=rotm(0, 0, -sx * (1.2 - smile * 2)))
        mh = 0.03 + 0.1 * hum
        if smile > 0.5 and hum < 0.3:
            for k in range(5):
                a = (k - 2) / 2
                V(sc, (a * 0.12, 1.22 + 0.04 * a * a, zf), (0.08, 0.04, 0.02), '#2a170c')
        else:
            sc.ell((0, 1.22, zf), (0.08 + 0.02 * hum, mh * face, 0.03), '#2a170c', SMOOTH)
        if blush > 0:
            for sx in (-0.27, 0.27):
                sc.ell((sx, 1.45, zf - 0.005), (0.08, 0.04, 0.01), '#ff8fa8', yarn3d.EMIT if blush > 0.5 else SMOOTH)
    if tire:
        a = 0.35 * math.sin(t * 2.4) if swing_kid else 0.05 * math.sin(t * 1.5)
        L = 1.35
        px, py = 1.05, 2.45
        tx, ty = px + math.sin(a) * L, py - math.cos(a) * L
        for rz in (-0.1, 0.1):
            sc.cap((px, py, rz), (tx, ty + 0.25, rz), 0.015, '#c8b08a', mat=SMOOTH)
        sc.cyl((tx, ty, 0), 0.28, 0.09, '#1c1c1e', PLASTIC, R=rotm(0, math.pi / 2, 0))
        sc.cyl((tx, ty, -0.005), 0.15, 0.1, '#3a3a3e', PLASTIC, R=rotm(0, math.pi / 2, 0))
        if swing_kid:
            noob(sc, (tx, ty - 0.35, -0.05), KS, 0.0, sit=True, **swing_kid)
    if sign:
        V(sc, (0.0, 0.85, -0.37), (0.62, 0.3, 0.03), '#d8b884', 'plank')
        Rw = rotm(0, pitch, rl)
        for txt, ly, hh, cc in (('SONG REQUESTS', 0.9, 0.065, (0.25, 0.15, 0.05)), ('TUESDAYS', 0.79, 0.08, (0.6, 0.1, 0.1))):
            label(sc, tuple(np.array([x, 0, z]) + Rw @ np.array([0.0, ly, -0.42]) * s), txt, hh * s, cc)
    sc.pop()
    c = np.array([x, 0, z]) + rotm(0, pitch, rl) @ np.array([0, 3.0, 0]) * s
    return dict(canopy=tuple(c), mouth=tuple(np.array([x, 0, z]) + rotm(0, pitch, rl) @ np.array([0, 1.22, -0.4]) * s))


def ftree(sc, x, z, t, k=0, s=1.5, lean=0.0, walk=0.0, pitch=0.0, eyes=False):
    """a forest tree; walk > 0 makes it step (bob + rock); lean tips it toward -x, pitch toward the camera."""
    bob = abs(math.sin(t * 5 + k)) * 0.18 * walk
    rock = 0.07 * walk * math.sin(t * 5 + k)
    sc.push((x, bob, z), rotm(0, pitch, lean + rock), s)
    V(sc, (0, 0.55, 0), (0.26, 1.1, 0.26), '#5a3a20', 'plank')
    g = LEAF[k % 4]
    V(sc, (0, 1.55, 0), (1.2, 1.0, 1.2), g, 'fur')
    V(sc, (0.08, 2.2, -0.05), (0.75, 0.45, 0.75), g, 'fur')
    if walk > 0:
        for sx in (-0.13, 0.13):                                              # root "feet"
            V(sc, (sx, 0.06 + 0.06 * math.sin(t * 5 + k + sx * 20), -0.05), (0.18, 0.12, 0.3), '#5a3a20', 'plank')
    if eyes:
        bl = 1.0 if (t * 0.9 + k * 0.31) % 1.0 > 0.1 else 0.15
        for sx in (-0.12, 0.12):
            sc.ell((sx, 1.55, -0.62), (0.05, 0.05 * bl, 0.02), '#ffe066', yarn3d.EMIT)
    sc.pop()


def owl(sc, p, s=0.6, t=0.0, k=0, eyes=1.0):
    vc.bird(sc, p, s, 0.0, body='#8a6a4a', wing='#6b4e34', chest='#d8c4a0', beak='#f2a83a', t=t)
    bl = 1.0 if (t * 0.8 + k * 0.37) % 1.0 > 0.12 else 0.12
    for sx in (-0.07, 0.07):
        sc.ell((p[0] + sx * s * 1.3, p[1] + 0.63 * s, p[2] - 0.2 * s), (0.05 * s, 0.05 * s * bl * eyes, 0.02 * s),
               '#ffe066', yarn3d.EMIT)


# ---------------------------------------------------------------- the house set (edge of the forest)
OAK_X, OAK_Z = 2.7, 0.2
WIN = (0.43, 1.2, 1.36)                     # Ivy's window on the front of the house


def fence(sc, broken=0.0):
    for x0, x1 in ((-3.6, -0.85), (-0.05, 2.0)):
        V(sc, ((x0 + x1) / 2, 0.3, -0.55), (x1 - x0, 0.5, 0.05), '#f4f2ec', 'ribs')
        V(sc, ((x0 + x1) / 2, 0.42, -0.57), (x1 - x0, 0.07, 0.03), '#f4f2ec')
    V(sc, (2.45, 0.3 - 0.1 * broken, -0.6 - 0.1 * broken), (0.9, 0.5, 0.05), '#f4f2ec', 'ribs',
      R=rotm(0.5 * broken, -0.7 * broken, 0.2 * broken))
    V(sc, (3.6, 0.3, -0.55), (1.0, 0.5, 0.05), '#f4f2ec', 'ribs')


def window_glow(sc, on=1.0, curtains=False, wide=False):
    x, y, z = WIN
    w, h = (0.9, 0.8) if wide else (0.6, 0.54)
    V(sc, (x, y, z), (w + 0.08, h + 0.08, 0.04), '#f4f2ec')
    if on > 0:
        V(sc, (x, y, z - 0.03), (w, h, 0.02), '#ffd77a', glow=True)
        glow(sc, (x, y, z - 0.2), 0.7 if wide else 0.5, (1.0, 0.82, 0.45), 0.35 * on)
    else:
        V(sc, (x, y, z - 0.03), (w, h, 0.02), '#2a3a5a')
    if curtains:
        for sx in (-1, 1):
            V(sc, (x + sx * w * 0.28, y, z - 0.045), (w * 0.44, h, 0.01), '#c94d4d', 'ribs')


def neighbor_window(sc, x, zf, k, t, on=1.0, person=None, mood='shock'):
    V(sc, (x, 1.2, zf - 0.03), (0.9, 0.8, 0.04), '#f4f2ec')
    V(sc, (x, 1.2, zf - 0.06), (0.8, 0.7, 0.02), '#ffd77a', glow=True)
    glow(sc, (x, 1.2, zf - 0.25), 0.55, (1.0, 0.82, 0.45), 0.3)
    if person is not None:
        noob(sc, (x, 0.05, zf - 0.2), 0.8, 0.0, mood=mood, look=(0.6 if x < 0 else -0.6, 0.1), arm=0.1, **person)
        V(sc, (x, 0.82, zf - 0.32), (1.0, 0.16, 0.28), '#8a5a33', 'plank')                 # sill / flower box
        for fx in (-0.3, 0.0, 0.3):
            V(sc, (x + fx, 0.95, zf - 0.32), (0.14, 0.12, 0.14), ['#ff4d6d', '#ffd23f', '#ffffff'][int(fx * 10 + 3) % 3])


def forest(sc, t, adv=0.0, walk=0.0, lean=0.0, back=True, eyes=False, xr=(-13, 13)):
    """forest behind and beside the houses. adv moves it toward the street (z), walk makes the trees step."""
    rng = np.random.default_rng(4)
    if back:
        for row, z in enumerate((6.2, 7.6, 9.0, 10.6)):
            for x in np.arange(xr[0], xr[1], 1.7):
                xx = x + (row % 2) * 0.85 + rng.uniform(-0.3, 0.3)
                ftree(sc, xx, z - adv + rng.uniform(-0.3, 0.3), t, int(abs(xx) * 3) + row, rng.uniform(1.4, 1.9),
                      lean=lean * (-1 if xx > 0.4 else 1) * 0.6, walk=walk, eyes=eyes and (row == 0) and (int(xx) % 3 == 0))
    for x in (-7.2, -8.6, -10.2, 7.4, 8.9, 10.4):
        for z in (0.0, 1.8, 3.6):
            ftree(sc, x + 0.3 * math.sin(z), z - adv * 0.5, t, int(abs(x) + z), 1.5,
                  lean=lean * (1 if x < 0 else -1) * 0.5, walk=walk)


def house_set(sc, t, kind='night', win=1.0, curtains=False, wide=False, broken=1.0, adv=0.0, walk=0.0, lean=0.0,
              neighbors=(0.0, 0.0), npeople=(None, None), lamps=True, eyes=False):
    island(sc, '#2f7a2a')
    V(sc, (0, 0.06, -1.2), (34, 0.12, 0.84), '#cdc7bc', 'clean')                       # sidewalk
    V(sc, (0, 0.01, -3.6), (34, 0.02, 3.6), '#4e515a', 'clean')                        # road
    V(sc, (0, 0.06, -1.7), (34, 0.12, 0.12), '#c9c9c4', 'clean')
    for x in np.arange(-15, 16, 2.0):
        V(sc, (x, 0.025, -3.6), (0.9, 0.01, 0.1), '#f4f1c8', 'clean')
    vhouse(sc, 0, 2.6, 5, s=1.0, porch=True)
    vhouse(sc, -4.6, 2.9, 8, s=1.0, porch=True)
    vhouse(sc, 4.6, 2.8, 10, s=1.0, porch=True)
    V(sc, (0, 0.3, 4.4), (14, 0.6, 0.05), '#8a6a4a', 'plank')                          # back fence line
    window_glow(sc, win, curtains, wide)
    if neighbors[0] > 0:
        neighbor_window(sc, -5.03, 1.7, 0, t, neighbors[0], npeople[0])
    if neighbors[1] > 0:
        neighbor_window(sc, 4.17, 1.6, 1, t, neighbors[1], npeople[1])
    fence(sc, broken)
    mailbox(sc, -1.6, -0.85)
    if lamps:
        for x in (-2.9, 6.2):
            street_lamp(sc, x, -1.75)
            if kind in ('night', 'dusk'):
                glow(sc, (x, 2.8, -1.75), 0.7, (1.0, 0.85, 0.5), 0.3 * flick(t, int(x)))
    forest(sc, t, adv, walk, lean, eyes=eyes)


def flick(t, k=0):
    v = 0.8 + 0.2 * math.sin(t * 23 + k * 2.1)
    if (t * 1.1 + k * 0.37) % 1.0 < 0.12:
        v *= 0.35
    return v


# ---------------------------------------------------------------- interiors
def bedroom(sc, t, kind='ivy', curtains=False, scrape=0.0, owls=0.0, hum_notes=0.0, open_=False, lamp_on=True):
    wall = '#3c4f7a' if kind == 'ivy' else '#5a4a3a'
    room(sc, wall, '#8a6a4a')
    V(sc, (-1.0, 0.3, 1.6), (2.2, 0.6, 1.4), '#7a5232', 'plank')                       # bed
    V(sc, (-1.0, 0.65, 1.6), (2.1, 0.14, 1.3), '#f4f1ea')
    V(sc, (-1.0, 0.75, 1.45), (2.0, 0.12, 1.0), '#b06cff' if kind == 'ivy' else '#5a8ad6', 'stripe',
      '#8a4ad6' if kind == 'ivy' else '#3a6ab6')
    V(sc, (-1.9, 0.8, 2.0), (0.5, 0.18, 0.4), '#ffffff')
    V(sc, (-1.0, 1.3, 2.25), (2.2, 1.2, 0.1), '#7a5232', 'plank')
    wx, wy, wz = 1.4, 2.0, 2.88                                                      # window
    V(sc, (wx, wy, wz), (1.5, 1.3, 0.06), '#f4f2ec')
    V(sc, (wx, wy, wz - 0.04), (1.3, 1.1, 0.02), '#16213e', 'clean')
    V(sc, (wx, wy, wz - 0.06), (0.05, 1.1, 0.01), '#f4f2ec')
    V(sc, (wx, wy, wz - 0.06), (1.3, 0.05, 0.01), '#f4f2ec')
    for k in range(5):
        V(sc, (wx - 0.45 + 0.22 * k, wy + 0.3 + 0.12 * (k % 2), wz - 0.05), (0.03, 0.03, 0.01), '#fff6c8', glow=True)
    if scrape > 0:                                                                  # a branch scraping the glass
        sx = 0.3 * math.sin(t * 3.2)
        V(sc, (wx + sx, wy + 0.1, wz - 0.07), (1.2, 0.09, 0.01), '#0c0f1c', R=rotm(0, 0, 0.35 + 0.1 * math.sin(t * 3.2)))
        V(sc, (wx + sx + 0.3, wy + 0.25, wz - 0.075), (0.5, 0.06, 0.01), '#0c0f1c', R=rotm(0, 0, -0.5))
        for k in range(4):
            V(sc, (wx + sx - 0.4 + 0.25 * k, wy - 0.05 + 0.1 * k, wz - 0.08), (0.16, 0.12, 0.01), '#0c0f1c',
              R=rotm(0, 0, k))
    if owls > 0:
        V(sc, (wx, wy - 0.25, wz - 0.07), (1.3, 0.08, 0.01), '#0c0f1c')
        for k, ox in enumerate((-0.35, 0.05, 0.4)):
            bl = 1.0 if (t * 0.8 + k * 0.37) % 1.0 > 0.12 else 0.12
            for ex in (-0.06, 0.06):
                sc.ell((wx + ox + ex, wy + 0.0, wz - 0.09), (0.04, 0.04 * bl * owls, 0.01), '#ffe066', yarn3d.EMIT)
            if owls > 0.5:
                sc.ell((wx + ox, wy - 0.05, wz - 0.075), (0.13, 0.17, 0.01), '#2a2030', SMOOTH)
    if hum_notes > 0:
        notes(sc, (wx - 0.3, wy, wz - 0.15), t, 4, dirn=(-0.9, 0.1, -0.5), spread=0.3, s=0.9, seed=3)
    for sx in (-1, 1):                                                              # curtains
        cx = wx + sx * (0.36 if curtains else 0.85)
        V(sc, (cx, 2.0, wz - 0.1), (0.72 if curtains else 0.3, 1.45, 0.04), '#c94d4d', 'ribs')
    V(sc, (1.0, 0.4, 1.9) if kind == 'ivy' else (0.9, 0.4, 1.9), (0.6, 0.8, 0.6), '#8a5a33', 'plank')   # nightstand
    if lamp_on:
        V(sc, (1.12, 0.95, 1.95), (0.18, 0.22, 0.18), '#ffe6a0', glow=True)
        glow(sc, (1.12, 0.95, 1.85), 0.5, (1.0, 0.85, 0.5), 0.3)
    if kind == 'ivy':
        V(sc, (-2.6, 1.9, 2.86), (0.8, 0.5, 0.02), '#ffd23f')                       # poster
        label(sc, (-2.6, 1.92, 2.83), 'CHOIR', 0.16, (0.3, 0.2, 0.05))
    else:
        V(sc, (-2.4, 2.0, 2.86), (0.7, 0.55, 0.03), '#d4af37', 'metal')             # old photo frame
        V(sc, (-2.4, 2.0, 2.84), (0.56, 0.42, 0.01), '#7a8a9a')


def room(sc, wall, floor, w=3.4, d=3.0):
    sc.box((0, -0.05, 0), (w + 1, 0.05, d + 3), floor, SMOOTH, round_=0.0)
    sc.box((0, 2.2, d), (w, 2.2, 0.1), wall, SMOOTH, round_=0.0)
    sc.box((w, 2.2, 0), (0.1, 2.2, d), wall, SMOOTH, round_=0.0)
    sc.box((-w, 2.2, 0), (0.1, 2.2, d), wall, SMOOTH, round_=0.0)
    sc.box((0, 0.1, d - 0.1), (w, 0.1, 0.02), '#ffffff', SMOOTH, round_=0.0)


CHOIR_KIDS = [(-1.5, 1.2), (-0.5, 1.2), (0.5, 1.2), (1.5, 1.2), (-1.0, 1.9), (0.0, 1.9), (1.0, 1.9),
              (-1.5, 2.55), (1.5, 2.55)]


def choir_room(sc, t, ivy_sings=0.0, look_ivy=0.0, seed=30):
    room(sc, '#e8dcc0', '#b08a5a')
    signboard(sc, (0, 3.45, 2.86), 1.1, 0.28, '#2f5a7a', 'CHOIR', (1, 1, 1), 0.36)
    V(sc, (2.4, 2.3, 2.86), (1.4, 0.9, 0.02), '#f8f8f4')                                # whiteboard
    for k in range(5):
        V(sc, (2.4, 2.0 + 0.12 * k, 2.84), (1.2, 0.012, 0.005), '#3a3a3a')
    note(sc, (2.1, 2.25, 2.83), 1.2, 1, '#2a2a30'); note(sc, (2.6, 2.4, 2.83), 1.2, 0, '#2a2a30')
    for k, (z, y) in enumerate(((1.2, 0.0), (1.9, 0.25), (2.55, 0.5))):                 # risers
        if y > 0:
            V(sc, (0, y / 2, z), (4.2, y, 0.7), '#8a5a33', 'plank')
    V(sc, (-2.7, 0.55, 1.6), (0.9, 1.1, 0.5), '#1c1c1e', 'clean')                        # piano
    V(sc, (-2.7, 1.12, 1.4), (0.85, 0.06, 0.2), '#f4f4f0', 'ribs')
    rng = np.random.default_rng(seed)
    for k, (x, z) in enumerate(CHOIR_KIDS):
        y = 0.0 if z < 1.5 else (0.25 if z < 2.2 else 0.5)
        if k == 5:
            sing = ivy_sings
            noob(sc, (x, y, z), KS, 0.0, mood='smile' if sing > 0.5 else 'flat', talk=(0.6 + 0.4 * tk(t, 1, 11)) * sing
                 + (1 - sing) * 0.12 * tk(t, 2, 7), look=(0, 0.2) if sing > 0.5 else (0.4 * math.sin(t * 2), 0.0),
                 arm=0.1, pose='cheer' if sing > 0.8 else None, **IVY)
            continue
        p = rperson(rng)
        lk = ((0.0 - x) * 0.7, 0.1) if look_ivy > 0 else (0, 0.2)
        noob(sc, (x, y, z), KS, 0.0, mood='shock' if look_ivy > 0 else 'smile', talk=0.55 + 0.35 * tk(t, k, 10),
             look=lk, arm=0.1, **p)


def dentist_office(sc, t):
    room(sc, '#bfe3ea', '#d8d2c6')
    signboard(sc, (-1.6, 3.3, 2.86), 1.0, 0.26, '#2f7fd6', 'DENTIST', (1, 1, 1), 0.3)
    # the birch: straight through the floor and the ceiling
    V(sc, (0.55, 2.2, 1.6), (0.42, 4.4, 0.42), '#f2f0ea', 'plain')
    for k in range(9):
        V(sc, (0.55 + (0.12 if k % 2 else -0.1), 0.4 + 0.45 * k, 1.38), (0.16, 0.05, 0.02), '#2a2a2a')
    V(sc, (0.95, 3.1, 1.6), (0.9, 0.08, 0.08), '#f2f0ea', R=rotm(0, 0, 0.5))
    for k, (lx, ly) in enumerate(((1.35, 3.4), (1.1, 3.75), (0.2, 3.6), (-0.2, 3.95))):
        V(sc, (lx, ly + 0.03 * math.sin(t * 2 + k), 1.5), (0.5, 0.36, 0.4), ['#9acd32', '#b8e04a', '#8abf2a'][k % 3], 'fur')
    # chair
    V(sc, (-0.5, 0.35, 1.3), (0.5, 0.2, 0.5), '#9a9aa2', 'metal')
    V(sc, (-0.5, 0.6, 1.2), (0.7, 0.14, 1.3), '#2f8a8a', 'clean', R=rotm(0, -0.25, 0))
    V(sc, (-0.5, 1.05, 1.85), (0.7, 0.8, 0.14), '#2f8a8a', 'clean', R=rotm(0, -0.5, 0))
    V(sc, (-1.4, 1.9, 1.0), (0.4, 0.06, 0.4), '#f4f4f0')                                  # lamp arm
    V(sc, (-1.4, 1.84, 1.0), (0.24, 0.04, 0.24), '#fff6c8', glow=True)
    vc.bird(sc, (1.1, 2.95, 1.45), 0.45, 0.4, t=t)                                          # a bird nests in it now


# ---------------------------------------------------------------- shots
TINT = {}
KIND = {(1, 0): 'day', (1, 1): 'day', (0, 0): 'dusk', (4, 0): 'dusk', (5, 1): 'day', (6, 0): 'dim', (6, 1): 'dim',
        (8, 0): 'dark', (8, 1): 'dark', (10, 0): 'dim', (15, 0): 'day', (15, 1): 'day', (16, 0): 'day', (16, 1): 'day'}
FOG = {(0, 1): 0.5, (4, 0): 0.25, (7, 0): 0.75, (7, 1): 0.7, (9, 0): 0.6, (9, 1): 0.45, (11, 0): 0.7, (11, 1): 0.45,
       (12, 0): 0.45, (12, 1): 0.35, (13, 0): 0.35, (13, 1): 0.5, (14, 0): 0.3, (2, 0): 0.25, (2, 1): 0.2, (3, 0): 0.3,
       (3, 1): 0.25, (5, 0): 0.3}
DIST = {(0, 0): 1.0, (0, 1): 1.0, (4, 0): 1.0, (7, 0): 1.0, (13, 1): 1.0, (14, 1): 1.0, (16, 0): 1.0,
        (11, 0): 1.0, (9, 0): 1.1, (7, 1): 1.0, (8, 1): 1.0, (16, 1): 1.0, (1, 0): 1.35, (9, 1): 1.3, (11, 1): 1.3,
        (12, 1): 1.3, (13, 0): 1.3, (14, 0): 1.3}


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.55)

    def b(t):
        LIGHT['kind'] = KIND.get((i, part), 'night')
        sc, c, g, fov = inner(t)
        mark_glow(sc)
        c, g = np.array(c, float), np.array(g, float)
        return sc, tuple(g + (c - g) * F), tuple(g), fov
    return b


def wt_local(i, w, off):
    return WT[i][w][1] - off


def walkers(sc, t, seed, xs=(-5, -2.5, 3.5, 6), z=-1.2, sp=0.7):
    rng = np.random.default_rng(seed)
    for k, x0 in enumerate(xs):
        d = 1 if k % 2 == 0 else -1
        x = (x0 + d * sp * t + 9) % 18 - 9
        p = rperson(rng)
        noob(sc, (x, 0.12, z - 0.15 * (k % 2)), 0.85, d * 0.5 * math.pi * 0.9, walk=t * 8 * sp + k, swing=1.0,
             mood='smile', look=(0, 0.2), **p)
        if k % 2 == 0:
            vc.dog(sc, (x + d * 0.6, 0.12, z - 0.3), 0.5, d * math.pi / 2, fur=['#c98a4b', '#f2f2f2', '#3b2a20'][k % 3], t=t)


def _build(i, part, dur, off):
    def speak(t):
        return lipsync(i, t + off)

    def b(t):
        vc.T = t + off + 3.7 * i
        sc = Scene(); sc.labels = []; sc.glows = []; u = t / max(dur, 0.1)
        sc.fog = FOG.get((i, part), 0.0)
        # ---------------- 0: the rule
        if i == 0 and part == 0:            # island -> zoom onto Gramps singing to the forest at dusk
            house_set(sc, t, 'dusk', win=1.0)
            a = noob(sc, (-0.4, 0.12, -1.25), 0.95, 0.35, mood='smile', talk=0.4 + 0.4 * tk(t, 0, 8), lid=0.4,
                     arm=0.1, arm2=1.1, hold=0.5, look=(0.4, 0.5), **GRAMPS)
            lantern(sc, (a['hand1'][0], a['hand1'][1] + 0.05, a['hand1'][2] - 0.1), 1.0)
            notes(sc, (a['head'][0] + 0.2, a['head'][1] + 0.3, a['head'][2]), t, 5, dirn=(0.8, 0.5, 1.2), seed=1)
            vc.cat(sc, (0.7, 0.12, -1.3), 0.55, -0.3, fur='#555555', t=t, look=(0.3, 0.5))
            walkers(sc, t, 2, xs=(-6, 5.5))
            return (sc,) + zoom_in(t, dur, (0.4, 1.8, -5.0), (0.1, 1.7, 0.0), start_c=(-6, 36, -30), start_g=(0, 0, 6))
        if i == 0 and part == 1:            # nobody sang: the trees step out of the forest into the street
            house_set(sc, t, 'night', win=0.0, lamps=True, neighbors=(1.0, 0.0), npeople=(NEIGH[0], None))
            for k, (x, z) in enumerate(((-3.0, -2.7), (-0.4, -3.1), (2.2, -2.6), (4.6, -3.0))):
                ftree(sc, x + 0.15 * t, z + 0.45 * t, t, k, 1.1, walk=1.0, pitch=-0.05)
            label(sc, (-5.03, 2.25, 1.4), 'not again.', 0.17, kind='bubble')
            return (sc,) + cam((-0.4, 2.0, -8.5), (0.2, 1.5, -0.5), t, dur, 0.12, 0.006, 52)
        # ---------------- 1: the mayor sang once / dentist in a birch
        if i == 1 and part == 0:
            suburb(sc, t, 6, plaza=True)
            town_life(sc, t, 6, cars=False, kids=False, benches=True, sky=True)
            V(sc, (0, 0.2, 0.4), (3.4, 0.4, 1.6), '#8a5a33', 'plank')                       # stage
            signboard(sc, (0, 3.6, 1.35), 1.4, 0.26, '#7d3cff', 'OPEN MIC', (1, 1, 1), 0.3)
            a = noob(sc, (0.0, 0.4, 0.4), 1.0, 0.0, mood='smug', talk=0.5 + 0.5 * tk(t, 0, 9), lid=0.6, arm=0.1,
                     arm2=1.3, hold=0.6, look=(0, 0.4), pose='cheer' if (t % 1.2) > 0.8 else None, **MAYOR)
            mic(sc, (a['hand1'][0], a['hand1'][1] + 0.15, a['hand1'][2] - 0.12))
            notes(sc, (0.3, 2.6, 0.2), t, 5, dirn=(1.0, 0.4, -0.3), seed=2, col='#7a7a8a')
            rng = np.random.default_rng(12)
            for k, x in enumerate((-3.0, -1.9, 1.9, 3.0)):
                noob(sc, (x, 0.12, -1.3 + 0.3 * (k % 2)), 0.85, math.pi + 0.3 * (1 if x < 0 else -1), mood='shock',
                     lid=0.6, arm=2.7, arm2=2.7, look=(0, 0.3), **rperson(rng))
            vc.dog(sc, (-0.6, 0.12, -2.0), 0.55, math.pi, fur='#3b2a20', t=t, lid=0.8)
            ftree(sc, -4.0 + 0.3 * t, 4.2 - 0.4 * t, t, 1, 1.3, walk=1.0)
            ftree(sc, 4.4 - 0.3 * t, 4.6 - 0.4 * t, t, 2, 1.4, walk=1.0)
            crowd(sc, t, 13, n=10, xr=(-8, 8), pets=0.5, near=3.0, far=6, walking=False, mood='shock')
            label(sc, (-1.9, 2.6, -1.3), 'my ears.', 0.17, kind='bubble')
            return (sc,) + cam((0.9, 1.6, -5.6), (0.0, 1.7, 0.4), t, dur, 0.18, 0.006, 52)
        if i == 1 and part == 1:
            dentist_office(sc, t)
            noob(sc, (-0.55, 0.45, 1.35), 0.9, 0.0, mood='shock', sit=True, talk=0.7, arm=0.1, look=(0.3, 0.3),
                 **rperson(np.random.default_rng(7)))
            a = noob(sc, (-1.25, 0.0, 0.8), 0.95, 0.9, mood='flat', talk=speak(t) * 0.0, arm=0.1, arm2=1.4, hold=0.5,
                     look=(0.5, -0.2), **DENT)
            V(sc, (a['hand1'][0] + 0.05, a['hand1'][1] + 0.05, a['hand1'][2]), (0.03, 0.25, 0.03), '#c0c0c8', 'metal',
              R=rotm(0, 0, -0.8))
            label(sc, (-1.25, 2.7, 0.8), 'open wider.', 0.15, kind='bubble')
            return (sc,) + cam((0.2, 1.8, -2.9), (-0.3, 1.6, 1.3), t, dur, 0.18, 0.004, 52)
        # ---------------- 2: Gramps, night singer for fifty years
        if i == 2 and part == 0:
            house_set(sc, t, 'night', win=1.0, adv=-0.5)
            a = noob(sc, (-0.45, 0.24, 0.75), 0.95, 0.0, mood='smile', talk=0.5 + 0.4 * tk(t, 0, 8), lid=0.5, arm=0.1,
                     arm2=1.2, hold=0.5, look=(0, 0.6), **GRAMPS)
            lantern(sc, (a['hand1'][0], a['hand1'][1] + 0.05, a['hand1'][2] - 0.1), 1.0)
            notes(sc, (a['head'][0], a['head'][1] + 0.3, a['head'][2]), t, 6, dirn=(0.6, 0.8, 1.0), seed=3)
            oak(sc, OAK_X + 1.0, OAK_Z + 2.0, t, lean=0.0, sway=1.0, tire=True)
            label(sc, (-3.6, 2.4, 1.4), 'W singer', 0.15, kind='bubble') if t > 0.3 else None
            return (sc,) + cam((0.4, 1.4, -4.6), (-0.2, 1.9, 0.6), t, dur, 0.15, 0.005, 50)
        if i == 2 and part == 1:
            house_set(sc, t, 'night', win=1.0, adv=-0.5)
            a = noob(sc, (-0.45, 0.24, 0.75), 0.95, 0.15, mood='smug', talk=0.6 + 0.4 * tk(t, 0, 8), lid=0.3,
                     look=(0.2, 0.4), pose='cheer', **GRAMPS)
            notes(sc, (a['head'][0], a['head'][1] + 0.4, a['head'][2]), t, 7, dirn=(0.5, 0.9, 0.8), seed=4, s=1.2)
            sparkle(sc, (a['head'][0], a['head'][1] + 0.2, a['head'][2] - 0.3), t, 8, 0.7, 1.2)
            return (sc,) + cam((0.2, 1.3, -2.6), (-0.4, 1.7, 0.75), t, dur, 0.2, 0.005, 50)
        # ---------------- 3: his voice went quiet
        if i == 3 and part == 0:
            house_set(sc, t, 'night', win=1.0)
            a = noob(sc, (-0.45, 0.24, 0.75), 0.95, 0.0, mood='shock' if t > 0.5 else 'smile',
                     talk=0.7 if t > 0.3 else 0.3, arm=0.1, arm2=1.2, hold=0.5, look=(0, 0.3), **GRAMPS)
            lantern(sc, (a['hand1'][0], a['hand1'][1] + 0.05, a['hand1'][2] - 0.1), 1.0)
            label(sc, (-0.45, 2.75, 0.75), '...squeak', 0.15, kind='bubble') if t > 0.35 else None
            return (sc,) + cam((0.0, 1.8, -2.4), (-0.45, 1.9, 0.75), t, dur, 0.25, 0.004, 48)
        if i == 3 and part == 1:
            house_set(sc, t, 'night', win=1.0)
            noob(sc, (-0.45, 0.24, 0.75), 0.95, 0.0, mood='sad', look=(0, -0.3), pose='facepalm', **GRAMPS)
            vc.cat(sc, (0.4, 0.3, 0.6), 0.5, -0.4, fur='#555555', t=t, look=(-0.6, 0.4))
            return (sc,) + cam((0.3, 1.4, -2.2), (-0.35, 1.6, 0.75), t, dur, 0.18, 0.004, 48)
        # ---------------- 4: the oak hits the fence
        if i == 4:
            k = min(1.0, t / 0.9)
            house_set(sc, t, 'dusk', win=1.0, broken=k)
            oak(sc, OAK_X + 0.3 * (1 - k), OAK_Z + 0.9 * (1 - k), t, lean=0.05, pitch=-0.12 * k, sway=1.0)
            noob(sc, (-0.45, 0.24, 0.75), 0.95, 0.4, mood='shock' if k > 0.8 else 'flat', look=(0.8, 0.5),
                 pose='shrug' if t > 1.4 else None, **GRAMPS)
            vc.cat(sc, (1.2, 0.12, -1.25), 0.55, -0.9, fur='#555555', t=t, look=(0.6, 0.6))
            return (sc,) + cam((0.4, 1.7, -6.4), (1.0, 2.0, 0.3), t, dur, 0.15, 0.008, 52)
        # ---------------- 5: Ivy's turn / she lip-syncs in choir
        if i == 5 and part == 0:
            house_set(sc, t, 'night', win=1.0)
            a = noob(sc, (-0.95, 0.24, 0.75), 0.95, 0.5, mood='smile', arm=0.1, arm2=1.3, hold=0.4, look=(0.6, -0.2),
                     **GRAMPS)
            lantern(sc, (a['hand1'][0] + 0.15, a['hand1'][1] + 0.05, a['hand1'][2] - 0.1), 1.0)
            noob(sc, (0.15, 0.24, 0.65), KS, -0.5, mood='shock', look=(-0.6, 0.4), arm=0.1, pose='shrug' if t > 0.6 else None,
                 **IVY)
            return (sc,) + cam((-0.3, 1.4, -2.6), (-0.35, 1.5, 0.7), t, dur, 0.18, 0.004, 50)
        if i == 5 and part == 1:
            choir_room(sc, t, ivy_sings=0.0)
            return (sc,) + cam((0.0, 1.5, -1.6), (0.0, 1.45, 1.9), t, dur, 0.22, 0.004, 50)
        # ---------------- 6: the plan: the old tape, curtains shut
        if i == 6 and part == 0:
            bedroom(sc, t, 'ivy', curtains=False)
            boombox(sc, (1.0, 0.98, 1.85), 0.8, t, on=True)
            notes(sc, (1.0, 1.25, 1.7), t, 4, dirn=(-0.3, 0.5, -0.4), spread=0.2, s=0.7, seed=6)
            noob(sc, (0.1, 0.0, 1.1), KS, -0.3, mood='smug', look=(0.5, 0.0), pose='point', **IVY_PJ)
            label(sc, (1.0, 1.35, 1.7), 'GRAMPS 1979', 0.06, (1, 1, 1))
            return (sc,) + cam((0.2, 1.3, -1.0), (0.5, 1.1, 1.6), t, dur, 0.18, 0.004, 50)
        if i == 6 and part == 1:
            bedroom(sc, t, 'ivy', curtains=t > 0.5)
            boombox(sc, (1.0, 0.98, 1.85), 0.8, t, on=True)
            noob(sc, (1.4, 0.0, 2.2), KS, math.pi, mood='smug', arm=2.6, arm2=2.6, look=(0, 0.3), **IVY_PJ)
            return (sc,) + cam((0.3, 1.6, -1.2), (1.1, 1.4, 2.0), t, dur, 0.15, 0.004, 50)
        # ---------------- 7: midnight, fog; the forest can tell a tape
        if i == 7 and part == 0:
            house_set(sc, t, 'night', win=1.0, curtains=True, adv=1.0 + 0.4 * u, walk=0.4)
            notes(sc, (WIN[0], WIN[1] + 0.3, WIN[2] - 0.3), t, 3, dirn=(0.2, 0.5, -0.6), s=0.5, seed=7, col='#7a9ab0')
            vc.cat(sc, (-2.2, 0.12, -1.2), 0.55, 0.6, fur='#555555', t=t, look=(0.8, 0.5))
            return (sc,) + cam((0.3, 3.2, -8.0), (0.4, 1.6, 1.0), t, dur, 0.2, 0.004, 50)
        if i == 7 and part == 1:
            house_set(sc, t, 'night', win=1.0, curtains=True, adv=1.6, walk=0.4)
            for k, (x, z) in enumerate(((-2.2, -1.9), (-0.4, -2.4), (1.4, -2.0), (3.2, -2.5))):
                ftree(sc, x + 0.2 * math.sin(k), z + 0.35 * t, t, k + 2, 1.3, walk=1.0)
            notes(sc, (WIN[0], WIN[1] + 0.3, WIN[2] - 0.3), t, 3, dirn=(0.0, 0.4, -0.8), s=0.5, seed=8, col='#7a9ab0')
            return (sc,) + cam((1.0, 1.5, -8.5), (0.4, 1.5, -0.5), t, dur, 0.12, 0.006, 52)
        # ---------------- 8: something scraped the glass / eyes in the leaves (owls)
        if i == 8 and part == 0:
            bedroom(sc, t, 'ivy', curtains=False, scrape=1.0, lamp_on=False)
            boombox(sc, (1.0, 0.98, 1.85), 0.8, t, on=True)
            noob(sc, (-0.9, 0.55, 1.5), KS, 0.0, mood='shock', sit=True, arm=0.1, look=(0.7, 0.3), lid=0.0, **IVY_PJ)
            label(sc, (-0.9, 2.15, 1.5), 'did you hear that?', 0.13, kind='bubble') if t > 0.3 else None
            return (sc,) + cam((-0.5, 1.5, -1.6), (-0.3, 1.5, 1.8), t, dur, 0.2, 0.004, 52)
        if i == 8 and part == 1:
            bedroom(sc, t, 'ivy', curtains=False, owls=min(1.0, t / 0.4) * (0.4 if t < 0.9 else 1.0), lamp_on=False)
            noob(sc, (-0.6, 0.55, 1.4), KS, 0.5, mood='shock', sit=True, arm=0.1, look=(0.8, 0.4), **IVY_PJ)
            label(sc, (-0.6, 2.05, 1.4), "chat, we're cooked.", 0.12, kind='bubble') if t > 0.6 else None
            return (sc,) + cam((-0.6, 1.4, -0.6), (1.0, 1.7, 2.6), t, dur, 0.25, 0.004, 50)
        # ---------------- 9: the oak leans to the window and hums
        if i == 9 and part == 0:
            house_set(sc, t, 'night', win=1.0, curtains=True, adv=1.6)
            lk = 0.42 * min(1.0, u * 1.3)
            oak(sc, OAK_X, OAK_Z, t, lean=lk, face=min(1.0, max(0.0, (u - 0.6) * 3)), sway=0.5)
            for k, (x, z) in enumerate(((-2.2, -0.2), (4.6, 0.0))):
                ftree(sc, x, z, t, k, 1.4, lean=0.2 * (1 if x > 0 else -1) * min(1.0, u * 1.3))
            return (sc,) + cam((1.6, 2.0, -7.6), (1.2, 2.0, 0.6), t, dur, 0.15, 0.004, 52)
        if i == 9 and part == 1:
            house_set(sc, t, 'night', win=1.0, curtains=True, adv=1.6)
            o = oak(sc, OAK_X, OAK_Z, t, lean=0.42, face=1.0, hum=0.5 + 0.5 * tk(t, 0, 5), lid=0.3, sway=0.3)
            notes(sc, o['mouth'], t, 5, dirn=(-0.8, 0.4, -0.2), seed=9)
            return (sc,) + cam((1.2, 1.6, -2.6), (1.95, 1.6, -0.3), t, dur, 0.2, 0.004, 50)
        # ---------------- 10: Gramps hears it: his exact off-key
        if i == 10:
            bedroom(sc, t, 'gramps', curtains=False, hum_notes=1.0)
            noob(sc, (-0.9, 0.55, 1.5), 0.9, 0.2, mood='shock' if t < 1.0 else 'smile', sit=True, arm=0.1,
                 look=(0.6, 0.3), pose='point' if t > 1.0 else None, **GRAMPS_PJ)
            return (sc,) + cam((-0.1, 1.6, -1.6), (-0.3, 1.6, 1.6), t, dur, 0.2, 0.004, 50)
        # ---------------- 11: it wasn't attacking; it was leaning in to hear
        if i == 11 and part == 0:
            house_set(sc, t, 'night', win=1.0, curtains=True, adv=1.6, lean=0.25)
            o = oak(sc, OAK_X, OAK_Z, t, lean=0.42, face=1.0, hum=0.5 + 0.5 * tk(t, 0, 5), lid=0.6, sway=0.3)
            for k, (x, z) in enumerate(((-2.4, -0.3), (-1.4, 0.2), (4.8, 0.1), (5.8, -0.3))):
                ftree(sc, x, z, t, k + 4, 1.4, lean=0.25 * (1 if x > 0 else -1))
            notes(sc, o['mouth'], t, 4, dirn=(-0.8, 0.4, -0.2), seed=10)
            return (sc,) + swoop((0.4, 7.0, -8.4), (0.4, 5.0, -7.8), (0.4, 1.2, 2.0), (0.4, 1.5, 2.0), t, dur, 52, 0.003)
        if i == 11 and part == 1:
            house_set(sc, t, 'night', win=1.0, curtains=True, adv=1.6, lean=0.25)
            o = oak(sc, OAK_X, OAK_Z, t, lean=0.42, face=1.0, hum=0.4 + 0.4 * tk(t, 0, 4), lid=0.85, sway=0.4,
                    smile=0.3)
            notes(sc, (WIN[0], WIN[1] + 0.2, WIN[2] - 0.3), t, 3, dirn=(0.4, 0.5, -0.4), s=0.5, seed=11, col='#7a9ab0')
            return (sc,) + cam((2.6, 1.5, -2.7), (1.95, 1.6, -0.3), t, dur, 0.2, 0.004, 50)
        # ---------------- 12: a tree, glazing him for fifty years
        if i == 12 and part == 0:
            house_set(sc, t, 'night', win=1.0, curtains=True, adv=1.6)
            oak(sc, OAK_X, OAK_Z, t, lean=0.42, face=1.0, hum=0.5 * tk(t, 0, 4), lid=0.5, sway=0.3)
            noob(sc, (-0.45, 0.24, 0.75), 0.95, 0.4, mood='shock', look=(0.8, 0.7), arm=0.1, **GRAMPS_PJ)
            return (sc,) + cam((-1.4, 1.0, -2.2), (0.0, 2.0, 0.8), t, dur, 0.15, 0.004, 52)
        if i == 12 and part == 1:
            house_set(sc, t, 'night', win=1.0, curtains=True, adv=1.6)
            oak(sc, OAK_X, OAK_Z, t, lean=0.42, face=1.0, hum=0.0, lid=0.2, sway=0.3, smile=1.0, blush=1.0)
            label(sc, (1.6, 2.15, -0.5), 'hm-hm-hmm', 0.14, kind='bubble')
            return (sc,) + cam((1.4, 1.5, -2.6), (1.95, 1.6, -0.3), t, dur, 0.18, 0.004, 50)
        # ---------------- 13: Ivy opens the window; the whole street could hear
        if i == 13 and part == 0:
            house_set(sc, t, 'night', win=1.0, curtains=False, wide=True, adv=1.6)
            oak(sc, OAK_X, OAK_Z, t, lean=0.15, face=1.0, lid=0.2, sway=0.3, smile=0.6)
            noob(sc, (WIN[0], 0.2, WIN[2] - 0.2), KS, 0.0, mood='sad', look=(0.6, 0.3), arm=0.6 + 0.6 * u, arm2=0.6 + 0.6 * u,
                 **IVY_PJ)
            V(sc, (WIN[0], 0.84, WIN[2] - 0.3), (1.05, 0.18, 0.3), '#8a5a33', 'plank')
            for sx in (-1, 1):                                                              # shutters swing open
                ang = sx * (0.3 + 1.2 * min(1.0, u * 1.5))
                V(sc, (WIN[0] + sx * (0.48 + 0.2 * math.sin(abs(ang))), WIN[1], WIN[2] - 0.15 - 0.2 * math.sin(abs(ang))),
                  (0.45, 0.82, 0.04), '#3e5a6e', 'ribs', R=rotm(ang, 0, 0))
            return (sc,) + cam((0.1, 1.5, -2.2), (0.43, 1.75, 1.2), t, dur, 0.2, 0.004, 50)
        if i == 13 and part == 1:
            house_set(sc, t, 'night', win=1.0, curtains=False, wide=True, adv=1.6,
                      neighbors=(1.0, 1.0), npeople=(NEIGH[0], NEIGH[1]))
            oak(sc, OAK_X, OAK_Z, t, lean=0.15, face=1.0, lid=0.2, sway=0.3, smile=0.6)
            noob(sc, (WIN[0], 0.2, WIN[2] - 0.2), KS, 0.0, mood='sad', look=(0, 0.3), arm=0.3, **IVY_PJ)
            V(sc, (WIN[0], 0.84, WIN[2] - 0.3), (1.05, 0.18, 0.3), '#8a5a33', 'plank')
            vc.dog(sc, (-3.3, 0.12, -1.2), 0.55, 0.4, fur='#d9b27c', t=t, look=(0.5, 0.5))
            return (sc,) + cam((0.0, 2.2, -8.2), (0.0, 1.5, 1.0), t, dur, 0.15, 0.004, 50)
        # ---------------- 14: she sang (the peak, then a held beat)
        if i == 14 and part == 0:
            house_set(sc, t, 'night', win=1.0, curtains=False, wide=True, adv=1.6)
            oak(sc, OAK_X, OAK_Z, t, lean=0.15 - 0.05 * u, face=1.0, lid=0.6, sway=1.0, smile=1.0)
            a = noob(sc, (WIN[0], 0.2, WIN[2] - 0.2), KS, 0.0, mood='smile', talk=0.6 + 0.4 * tk(t, 0, 9), lid=0.4,
                     look=(0, 0.5), pose='cheer', **IVY_PJ)
            V(sc, (WIN[0], 0.84, WIN[2] - 0.3), (1.05, 0.18, 0.3), '#8a5a33', 'plank')
            notes(sc, (a['head'][0], a['head'][1] + 0.2, a['head'][2] - 0.2), t, 8, dirn=(0.5, 0.7, -0.6), seed=14,
                  s=1.1, col='#ffe6a0')
            return (sc,) + cam((0.0, 1.5, -2.4), (0.43, 1.8, 1.2), t, dur, 0.3, 0.004, 48)
        if i == 14 and part == 1:
            k = min(1.0, u * 1.2)
            house_set(sc, t, 'night', win=1.0, curtains=False, wide=True, adv=1.6 - 2.0 * k, walk=1.0 - 0.6 * k,
                      neighbors=(1.0, 1.0), npeople=(NEIGH[0], NEIGH[1]))
            sc.fog = 0.45 * (1 - k)
            oak(sc, OAK_X, OAK_Z, t, lean=0.1 * (1 - k), face=1.0, lid=0.6, sway=1.0, smile=1.0)
            a = noob(sc, (WIN[0], 0.2, WIN[2] - 0.2), KS, 0.0, mood='smile', talk=0.6 + 0.4 * tk(t, 0, 9), lid=0.4,
                     look=(0, 0.5), pose='cheer', **IVY_PJ)
            V(sc, (WIN[0], 0.84, WIN[2] - 0.3), (1.05, 0.18, 0.3), '#8a5a33', 'plank')
            notes(sc, (a['head'][0], a['head'][1] + 0.2, a['head'][2] - 0.2), t, 8, dirn=(0.6, 0.9, -0.3), seed=15,
                  s=1.1, col='#ffe6a0')
            return (sc,) + swoop((0.6, 1.6, -6.0), (0.6, 2.6, -8.0), (0.4, 1.5, 0.8), (0.4, 1.9, 1.5), t, dur, 52, 0.003)
        # ---------------- 15: next day at choir, she sang; the teacher dropped her clipboard
        if i == 15 and part == 0:
            choir_room(sc, t, ivy_sings=1.0, look_ivy=1.0 if t > 0.6 else 0.0)
            notes(sc, (0.0, 1.9, 1.6), t, 6, dirn=(0.0, 0.6, -0.8), spread=0.8, seed=16, col='#ffd23f')
            return (sc,) + cam((0.0, 1.4, -1.4), (0.0, 1.5, 1.9), t, dur, 0.2, 0.004, 50)
        if i == 15 and part == 1:
            choir_room(sc, t, ivy_sings=1.0, look_ivy=1.0)
            drop = max(0.0, t - 0.25)
            a = noob(sc, (0.3, 0.0, 0.2), 0.95, 0.0, mood='shock', look=(0, 0.2), arm=0.4, arm2=0.9 - 0.6 * min(1, drop * 3),
                     **TEACH)
            h = a['hand1']
            cy = max(0.05, h[1] - 4.9 * drop * drop)
            clipboard(sc, (h[0] + 0.05 * drop, cy, h[2] - 0.15), R=rotm(0, -0.6 - 2.5 * min(1, drop * 2), 0.5 * drop))
            return (sc,) + cam((0.1, 1.9, -1.9), (0.25, 1.5, 0.4), t, dur, 0.18, 0.004, 50)
        # ---------------- 16: the oak stayed; it requests Tuesdays
        if i == 16 and part == 0:
            house_set(sc, t, 'day', win=0.0, broken=1.0, lamps=True)
            oak(sc, OAK_X, OAK_Z, t, lean=0.0, face=1.0, smile=1.0, sway=1.0, swing_kid=IVY, sign=True)
            noob(sc, (-0.45, 0.24, 0.75), 0.95, 0.3, mood='smile', look=(0.7, 0.3), pose='wave', **GRAMPS)
            walkers(sc, t, 17, xs=(-6, -3, 5.5))
            vc.cat(sc, (0.6, 0.3, 0.6), 0.5, -0.3, fur='#555555', t=t, look=(0.5, 0.5))
            return (sc,) + cam((0.6, 1.8, -6.2), (1.2, 1.9, 0.3), t, dur, 0.15, 0.006, 52)
        if i == 16 and part == 1:
            house_set(sc, t, 'day', win=0.0, broken=1.0, lamps=True)
            oak(sc, OAK_X, OAK_Z, t, lean=0.0, face=1.0, smile=1.0, sway=1.0, swing_kid=IVY, sign=True)
            label(sc, (2.3, 1.95, -0.5), 'tuesdays.', 0.14, kind='bubble') if t > 0.4 else None
            return (sc,) + cam((2.2, 1.3, -2.4), (2.6, 1.3, 0.0), t, dur, 0.18, 0.004, 50)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (2, 1): [('+1000 AURA', 0.5, 0.24, 0.6, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (3, 1): [('WASHED', 0.5, 0.25, 0.15, 9, (0.6, 0.6, 0.65), 140, 0.06)],
    (5, 1): [('LIP SYNC', 0.5, 0.22, 0.2, 9, (1.0, 0.55, 0.2), 130, -0.05)],
    (8, 1): [('OWLS.', 0.68, 0.24, 0.9, 9, (1.0, 0.88, 0.3), 140, 0.08)],
    (12, 1): [('HEART', 0.3, 0.28, 0.2, 9, (1.0, 0.45, 0.6), 70, -0.1), ('HEART', 0.72, 0.22, 0.45, 9, (1.0, 0.45, 0.6), 55, 0.12)],
    (15, 1): [('W', 0.25, 0.3, 0.5, 9, (0.3, 0.95, 0.5), 260, 0.1)],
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
    """soft additive halos for lamps, lit windows, lanterns (ep16)."""
    th = 2 * math.tan(math.radians(fov) / 2)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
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
        tf = TINT.get((i, part))
        if tf:
            k = tf(t, dur)
            if k > 0:
                ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
                ctx.set_source_rgba(1 - (1 - NIGHT[0]) * k, 1 - (1 - NIGHT[1]) * k, 1 - (1 - NIGHT[2]) * k, 1.0)
                ctx.paint(); ctx.restore()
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
    """SPOOKY version of the template's original hip-hop beat: C minor, slower (80 bpm). Up front a lighter beat
    (soft kick, quiet clap, swung hats). From the midnight scenes (spooky_at) the claps drop out: only a low 808 pulse,
    sparse ticking hats and slow minor keys. At the peak (swell_at, Ivy sings) it swells gently (x1.25) into warm
    major chords with the plucky hook every bar."""
    out = np.zeros(int(SR * (total + 2)), np.float32)
    beat = 60 / bpm; bar = 4 * beat; s16 = beat / 4
    root = 130.81                                               # C
    minor = [(8, [0, 4, 7, 11]), (5, [0, 3, 7, 10]), (3, [0, 4, 7, 11]), (7, [0, 3, 7, 10])]   # Abmaj7 Fm7 Ebmaj7 Gm7
    warm = [(8, [0, 4, 7, 11]), (10, [0, 4, 7, 9]), (3, [0, 4, 7, 11]), (0, [0, 3, 7, 10])]    # Abmaj7 Bb6 Ebmaj7 Cm7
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
            for k in (4, 12):
                put(_clap(0.12 if not late else 0.13, seed=b + k), t0 + k * s16, g)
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
        for n_, (i, part, off, dur) in enumerate(SH):
            f = f'{OUT}/shot{n_:02d}.mp4'
            if not os.path.exists(f):
                b = build_shot(i, part, dur)
                render_scene(f, dur, b, overlay(i, off, b, dur), rw=576, rh=1024, fps=RFPS)
                print('shot', n_, 'done', flush=True)
            files.append(f)
        total = sum(D)
        a = music(total, sum(D[:14]) + 0.1, sum(D[:7])) * 0.9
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
