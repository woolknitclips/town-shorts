# STORY SPINE (episode 022, mood: SPOOKY)  -- category: SOUND (whispers / the fog repeats them)
# RULE: in this town, every time you whisper a secret, the fog repeats it out loud at midnight. Ripples: midnight is
#   basically a podcast; a dad's donut confession; the mayor whispers his into pickle jars, lid on tight (a whole shelf).
# HERO: Wren, 15, the narrator's granddaughter. WANT: to never be exposed again (and, underneath, her best friend back).
#   FLAW: she trusts no one and refuses to admit she is scared - walks home through the fog with her flashlight OFF.
# STAKES: her oldest friendship. Five years ago the fog told the town she slept with a nightlight; she blamed Ada.
# MYSTERY: every midnight the fog repeats a new whisper, "I didn't tell," from the old treehouse nobody visits.
# THE TURN (lines 9-11): the "ghost" is Ada, whispering it into the dark every night - and Wren was the leak: she
#   whispered it herself in the treehouse ("you whisper when you're scared"). Wren was wrong for five years.
# THE CHOICE (12-13): at 11:59 Wren whispers ON PURPOSE - her secret AND her apology - knowing the whole town will hear
#   it at midnight. It costs her the "unbothered" image she built for five years.
# CHANGE: she walks home with the flashlight ON, next to Ada, who carries the nightlight (shown in the held beat).
# PLANTS: (1) the nightlight (fifth grade) -> the glow in the treehouse -> Ada carries it -> "three nightlights".
#   (2) the flashlight she keeps off -> on at the end. (3) the mayor's sealed pickle jars -> "Me too. Three nightlights."
#   (4) the flashback shows little Wren whispering in the treehouse (fair clue for the turn).
# THEME (never said): admitting you're scared takes more nerve than pretending you're not.
# SETUP/JOKE: 0 S, 1 J, 2 S, 3 S(plant), 4 J ("Was."), 5 J (lowkey terrified), 6 S, 7 J (chat), 8 S, 9 S(reveal),
#   10 TURN, 11 J (the leak), 12 CHOICE, 13 peak + held beat, 14 J button (callback to jar + nightlight).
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

OUT = 'ep26'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ['In this town, every time you whisper a secret, the fog repeats it at midnight.',
         'The mayor whispers into a pickle jar. Lid on tight.',
         'My granddaughter Wren never whispers.',
         'In fifth grade, the fog told everyone she slept with a nightlight.',
         "She'd only told Ada. Best friend. Was.",
         'She walks home in the fog, flashlight off. Lowkey terrified.',
         'Then, every midnight, the fog said: "I didn\'t tell."',
         'It came from the old treehouse. Chat, nobody goes there.',
         'Wren went. Flashlight off. Mud on the ladder.',
         'Up top, a nightlight. And behind it, Ada.',
         '"You whispered it," said Ada. "You whisper when you\'re scared."',
         'Five years of beef. Wren was the leak.',
         'At 11:59, she whispered. On purpose.',
         'At midnight, the town heard: "I\'m scared of the dark. Sorry, Ada."',
         'Next midnight, the fog found the mayor\'s jar. "Me too. Three nightlights."']
N = len(LINES)
SPLIT = {0: 9, 1: 7, 3: 3, 4: 4, 5: 6, 6: 3, 7: 6, 8: 2, 9: 4, 10: 3, 11: 4, 12: 2, 13: 5, 14: 8}


def bounds(path):
    d = load_wav(path)
    env = np.convolve(np.abs(d), np.ones(441) / 441, 'same')
    idx = np.where(env > 0.004)[0]
    return max(0, idx[0] / SR - 0.02), idx[-1] / SR + 0.03


VB = [bounds(f'{OUT}/vo2/p{i}.wav') for i in range(N)]
LEAD = 0.04
D = [round((VB[i][1] - VB[i][0] + LEAD + 0.09) * FPS) / FPS for i in range(N)]
D[-1] = round((D[-1] + 0.9) * FPS) / FPS
PAUSE = {13: 1.0}                       # {line: seconds} - a held, line-free beat after that line (STORY DEPTH: let the peak breathe)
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
VS = vc.VOX_SCALE
NIGHT = (0.42, 0.48, 0.82)
TS = 0.86                                                  # teen scale
LS = 0.62                                                  # fifth-grade scale (flashbacks)
WREN = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#6b4fc8', pants='#2b3f5c', hat='long', hair='#3b2414')
ADA = dict(skin='#8a5a3a', shirt='#ffd23f', jacket='#2e7d32', pants='#3a3a3a', hat='bun', hair='#111111', glasses=True)
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22',
             hair='#9a9a9a')
MAYOR_PJ = dict(skin='#f2c9a8', shirt='#9fc5e8', stripes='#ffffff', pants='#9fc5e8', hat='beanie', hatcol='#9fc5e8',
                hair='#9a9a9a')
PJ_COLS = ['#9fc5e8', '#ffd6e0', '#c8f0c0', '#fff1a8', '#d9c7f0', '#ffcf9f']
LEAF = ['#2f7a34', '#3f8f3a', '#2a6a2e', '#4a9a3c']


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


# ---------------------------------------------------------------- night lighting (ep16 / ep18 / ep22 system)
class Glow(list):
    """a colour that ignores the night tint (lamps, lit windows, nightlights, phone screens)."""


LIGHT = {'kind': 'day'}
TINTS = {'day': (1, 1, 1), 'night': (0.32, 0.36, 0.68), 'dim': (0.42, 0.38, 0.74), 'dark': (0.28, 0.29, 0.58),
         'dusk': (0.9, 0.66, 0.66), 'dream': (0.98, 0.88, 1.05), 'cozy': (0.62, 0.48, 0.6)}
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


def beam(sc, p0, p1, r0=0.06, r1=0.6, a=0.28):
    if not hasattr(sc, 'beams'):
        sc.beams = []
    sc.beams.append((tuple(p0), tuple(p1), r0, r1, a))


def flick(t, k=0):
    v = 0.8 + 0.2 * math.sin(t * 23 + k * 2.1)
    if (t * 1.1 + k * 0.37) % 1.0 < 0.12:
        v *= 0.35
    return v


def yaw_to(sx, sz, tx, tz):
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


# ---------------------------------------------------------------- props
def flashlight(sc, h, tgt, on=0.0, a=0.3, r1=0.7):
    d = np.array(tgt, float) - np.array(h, float); d /= np.linalg.norm(d) + 1e-9
    p0 = np.array(h, float) + d * 0.12
    V(sc, tuple(np.array(h) + d * 0.05), (0.08, 0.08, 0.08), '#ffd23f', 'metal')
    if on > 0:
        V(sc, tuple(p0), (0.07, 0.07, 0.07), '#fff6d0', glow=True)
        beam(sc, p0, tgt, 0.05, r1, a * on)
        glow(sc, tuple(tgt), r1 * 0.9, (1.0, 0.95, 0.8), 0.22 * on)
    else:
        V(sc, tuple(p0), (0.07, 0.07, 0.07), '#3a3a40', 'metal')


def nightlight(sc, p, s=1.0, on=1.0, kind='moon'):
    """a little plug-in nightlight: white base + a glowing moon (or star / duck)."""
    x, y, z = p
    V(sc, (x, y, z), (0.16 * s, 0.1 * s, 0.1 * s), '#f4f1ea')
    col = {'moon': '#ffe9a0', 'star': '#fff3b0', 'duck': '#ffe066'}[kind]
    if on > 0:
        if kind == 'star':
            for r in (0, math.pi / 4):
                V(sc, (x, y + 0.13 * s, z - 0.01), (0.15 * s, 0.15 * s, 0.05 * s), col, glow=True, R=rotm(0, 0, r))
        else:
            sc.ell((x, y + 0.14 * s, z - 0.01), (0.1 * s, 0.1 * s, 0.05 * s), col, yarn3d.EMIT)
            if kind == 'duck':
                sc.ell((x + 0.07 * s, y + 0.2 * s, z - 0.01), (0.06 * s, 0.05 * s, 0.04 * s), col, yarn3d.EMIT)
        glow(sc, (x, y + 0.14 * s, z - 0.08), 0.55 * s, (1.0, 0.86, 0.5), 0.45 * on)
    else:
        sc.ell((x, y + 0.14 * s, z - 0.01), (0.1 * s, 0.1 * s, 0.05 * s), '#d8d4c8', SMOOTH)


def jar(sc, p, s=1.0, lid=0.0, t=0.0, label_on=True):
    """a pickle jar (the mayor keeps his secrets in them). lid 0 = screwed on, 1 = popped off and floating."""
    x, y, z = p
    sc.cyl((x, y, z), 0.12 * s, 0.17 * s, '#7fb069', SMOOTH, round_=0.03 * s)
    for k in range(3):
        sc.ell((x - 0.05 * s + 0.05 * k * s, y - 0.03 * s + 0.04 * (k % 2) * s, z - 0.1 * s), (0.03 * s, 0.09 * s, 0.02 * s),
               '#4f7a2a', SMOOTH)
    if label_on:
        V(sc, (x, y, z - 0.118 * s), (0.17 * s, 0.1 * s, 0.01), '#f4f1ea')
    ly = y + 0.19 * s + lid * (0.4 + 0.1 * math.sin(t * 5)) * s
    sc.cyl((x + lid * 0.1 * s, ly, z), 0.125 * s, 0.03 * s, '#d4af37', PLASTIC, round_=0.01,
           R=rotm(t * 6 * lid, 0.5 * lid, 0))


def fog_voice(sc, p, t, s=1.0, a=1.0):
    """the fog 'speaking': a swirl of pale glowing wisps with a soft halo."""
    for k in range(8):
        ang = t * 1.8 + k * 0.8
        r = 0.28 * s * (1 + 0.3 * math.sin(t * 2 + k))
        sc.ell((p[0] + r * math.cos(ang), p[1] + 0.16 * s * math.sin(ang * 1.3 + k), p[2] + r * 0.6 * math.sin(ang)),
               (0.08 * s, 0.05 * s, 0.05 * s), '#dfe6ff', yarn3d.EMIT)
    glow(sc, p, 0.7 * s, (0.75, 0.8, 1.0), 0.32 * a)


def wisp_trail(sc, p0, p1, t, n=6, s=0.6):
    for k in range(n):
        u = ((t * 0.5 + k / n) % 1.0)
        q = np.array(p0, float) * (1 - u) + np.array(p1, float) * u
        q[1] += 0.15 * math.sin(u * 6 + t * 3)
        sc.ell(tuple(q), (0.05 * s, 0.035 * s, 0.035 * s), '#dfe6ff', yarn3d.EMIT)


def headphones(sc, a, s, yaw):
    R = rotm(yaw, 0, 0)
    hd = a['head']
    for sx in (-1, 1):
        V(sc, face_off(hd, s, yaw, (sx * 0.33, 0.0, 0.0)), (0.1 * s, 0.22 * s, 0.2 * s), '#f4f1ea', R=R)
    V(sc, face_off(hd, s, yaw, (0, 0.33, 0)), (0.7 * s, 0.06 * s, 0.08 * s), '#f4f1ea', R=R)


def wren(sc, pos, s=TS, yaw=0.0, torch=None, torch_on=0.0, phones=False, **kw):
    kk = dict(WREN); kk.update(kw)
    if torch is not None:
        kk.setdefault('hold', 0.6)
    a = noob(sc, pos, s, yaw, **kk)
    if phones:
        headphones(sc, a, s, yaw)
    if torch is not None:
        flashlight(sc, a['hand-1'], torch, on=torch_on)
    return a


def ada(sc, pos, s=TS, yaw=0.0, light=None, **kw):
    kk = dict(ADA); kk.update(kw)
    if light is not None:
        kk.setdefault('hold', 0.7)
    a = noob(sc, pos, s, yaw, **kk)
    if light is not None:
        h = a['hand-1']
        nightlight(sc, (h[0], h[1] + 0.02, h[2] - 0.05), 1.0, light)
    return a


def owl(sc, p, s=0.6, t=0.0, k=0, eyes=1.0):
    vc.bird(sc, p, s, 0.0, body='#8a6a4a', wing='#6b4e34', chest='#d8c4a0', beak='#f2a83a', t=t)
    bl = 1.0 if (t * 0.8 + k * 0.37) % 1.0 > 0.12 else 0.12
    for sx in (-0.07, 0.07):
        sc.ell((p[0] + sx * s * 1.3, p[1] + 0.63 * s, p[2] - 0.2 * s), (0.05 * s, 0.05 * s * bl * eyes, 0.02 * s),
               '#ffe066', yarn3d.EMIT)


def ftree(sc, x, z, t, k=0, s=1.5):
    sc.push((x, 0, z), rotm(0, 0, 0.03 * math.sin(t * 1.1 + k)), s)
    V(sc, (0, 0.55, 0), (0.26, 1.1, 0.26), '#5a3a20', 'plank')
    g = LEAF[k % 4]
    V(sc, (0, 1.55, 0), (1.2, 1.0, 1.2), g, 'fur')
    V(sc, (0.08, 2.2, -0.05), (0.75, 0.45, 0.75), g, 'fur')
    sc.pop()


# ---------------------------------------------------------------- sets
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
        V(sc, (x + dx, 1.3, zf - 0.12), (0.14, 0.18, 0.14), '#fff1c0', glow=True)


def night_street(sc, t, seed, lights=0.7):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=False, kids=False, benches=True, sky=False)
    house_lights(sc, seed, lights)
    lamp_glows(sc, t)


def porch_people(sc, t, seed, spots, look_up=True, mood='shock', s=0.82):
    rng = np.random.default_rng(seed)
    for k, (x, z) in enumerate(spots):
        p = pj(rng)
        noob(sc, (x, 0.12, z), s, 0.25 * math.sin(k * 2.3), mood=mood, look=(0.2 * math.sin(t + k), 0.5 if look_up else 0),
             arm=0.1, arm2=0.1 if k % 2 else 0.8, lid=0.0)


def town_square(sc, t, seed, avoid=None):
    suburb(sc, t, seed, plaza=True)
    town_life(sc, t, seed, cars=True, kids=True, benches=True, sky=True)
    crowd(sc, t, seed + 1, n=16, xr=(-8, 8), pets=0.6, near=-2.2, far=6.5, avoid=avoid)


SCH_W, SCH_D = 3.4, 3.0


def school_hall(sc, t, little=False):
    room(sc, '#efe6cf', '#c9bfa8')
    for k in range(-4, 5):
        V(sc, (k * 0.8, 0.002, 0), (0.02, 0.004, 9), '#b8ae96')
    cols = ['#3a6fb0', '#3a6fb0', '#2f5f9a'] if not little else ['#e8322b', '#ff8c1a', '#ffd23f']
    for k, x in enumerate(np.arange(-3.1, 3.2, 0.52)):
        c = cols[k % 3]
        V(sc, (x, 1.05, 2.78), (0.48, 2.0, 0.3), c, 'metal')
        V(sc, (x, 1.75, 2.62), (0.3, 0.16, 0.01), '#1f3a66' if not little else '#8a1a1a', 'ribs')
        V(sc, (x + 0.15, 1.1, 2.62), (0.04, 0.12, 0.02), '#d0d0d8', 'metal')
    signboard(sc, (0, 2.75, 2.88), 1.4 if not little else 1.7, 0.22, '#c0392b',
              'TOWN HIGH' if not little else 'TOWN ELEMENTARY', (1, 1, 1), 0.24)
    V(sc, (-3.3, 1.7, 0.6), (0.03, 0.9, 1.4), '#c9a26a', 'plank')                       # bulletin board
    for k in range(4):
        V(sc, (-3.27, 1.5 + 0.35 * (k % 2), 0.2 + 0.35 * k), (0.01, 0.26, 0.22), ['#ff8fd1', '#9fc5e8', '#fff1a8', '#c8f0c0'][k])
    V(sc, (3.25, 0.6, 0.5), (0.25, 0.5, 0.5), '#b0b0b8', 'metal')                       # water fountain
    V(sc, (0, 4.35, 0), (3.5, 0.05, 3.1), '#f4f2ec')                                   # ceiling
    for z in (-0.5, 1.5):
        V(sc, (0, 4.28, z), (1.6, 0.04, 0.3), '#fffbe8', glow=True)


def hall_students(sc, t, seed, n=4, s=TS, xs=(-2.6, -1.2, 1.6, 2.8), z=0.9, little=False):
    rng = np.random.default_rng(seed)
    for k in range(n):
        p = rperson(rng)
        d = 1 if k % 2 == 0 else -1
        x = (xs[k % len(xs)] + d * 0.6 * t + 4) % 8 - 4
        noob(sc, (x, 0.0, z + 0.4 * (k % 2)), s, d * math.pi / 2 * 0.9, walk=t * 7 + k, swing=1.0, mood='smile',
             look=(0, 0.1), **p)


def tree_int(sc, t, lit=1.0, little=False, drawings=True):
    """inside the old treehouse: plank walls, a window in the back wall (foggy night outside), a crate with the
    nightlight, a blanket, kid drawings and 'W + A' carved into the wall."""
    W_, D_, Hc = 2.6, 1.6, 3.9
    plank, dark = '#9a6a3e', '#6b4226'
    sc.box((0, -0.05, 0), (W_ + 0.2, 0.05, D_ + 1.2), '#7a5232', SMOOTH, round_=0.0)
    for k in range(-6, 7):
        V(sc, (k * 0.42, 0.002, 0), (0.02, 0.004, 2 * D_ + 2), '#5a3a20')
    wx0, wx1, wy0, wy1 = -0.6, 0.6, 1.25, 2.15
    for x0, x1, y0, y1 in [(-W_, wx0, 0, Hc), (wx0, wx1, 0, wy0), (wx0, wx1, wy1, Hc), (wx1, W_, 0, Hc)]:
        sc.box(((x0 + x1) / 2, (y0 + y1) / 2, D_), ((x1 - x0) / 2, (y1 - y0) / 2, 0.08), plank, SMOOTH, round_=0.0)
    for x in np.arange(-2.4, 2.5, 0.4):
        if wx0 - 0.05 < x < wx1 + 0.05:
            continue
        V(sc, (x, Hc / 2, D_ - 0.09), (0.02, Hc, 0.01), '#7a5232')
    for sx in (-1, 1):
        sc.box((sx * W_, Hc / 2, 0), (0.08, Hc / 2, D_), plank, SMOOTH, round_=0.0)
    sc.box((0, Hc, 0), (W_ + 0.1, 0.06, D_ + 0.1), dark, SMOOTH, round_=0.0)
    for x in (wx0, wx1):
        V(sc, (x, (wy0 + wy1) / 2, D_ - 0.1), (0.08, wy1 - wy0 + 0.1, 0.12), '#f4f2ec')
    for y in (wy0, wy1):
        V(sc, (0, y, D_ - 0.1), (wx1 - wx0 + 0.1, 0.08, 0.12), '#f4f2ec')
    for k, x in enumerate((-2.2, 1.5, 3.2, -1.0)):                                     # foggy trees outside
        ftree(sc, x, D_ + 2.6 + 0.8 * (k % 2), t, k, 1.6)
    label(sc, (1.5, 1.55, D_ - 0.1), 'W + A', 0.22, (0.35, 0.18, 0.06))
    sc.ell((1.5, 1.85, D_ - 0.095), (0.08, 0.06, 0.005), '#5a2a14', SMOOTH)
    if drawings:
        for k, (x, y, c) in enumerate(((-1.9, 1.9, '#fff1a8'), (-1.3, 2.1, '#c8f0c0'), (-1.6, 1.4, '#9fc5e8'))):
            V(sc, (x, y, D_ - 0.09), (0.36, 0.28, 0.01), c, R=rotm(0, 0, 0.08 * (k - 1)))
            V(sc, (x, y, D_ - 0.1), (0.14, 0.14, 0.005), ['#ffd23f', '#e8322b', '#6b4fc8'][k])
    V(sc, (1.15, 0.3, 1.05), (0.6, 0.6, 0.5), '#a07a4a', 'plank')                       # crate
    nightlight(sc, (1.15, 0.66, 0.92), 1.1, lit)
    V(sc, (-1.3, 0.04, 0.7), (1.4, 0.06, 1.0), '#c94d4d', 'stripe', '#e8c26a')          # blanket
    V(sc, (-1.8, 0.12, 1.05), (0.45, 0.14, 0.3), '#f4f1ea')                             # pillow
    for k in range(3):                                                                  # comics
        V(sc, (-0.4 + 0.05 * k, 0.03 + 0.02 * k, 0.5), (0.3, 0.015, 0.4), ['#e8322b', '#3a6fb0', '#ffd23f'][k],
          R=rotm(0.3 * k, 0, 0))
    if lit > 0:
        glow(sc, (1.15, 0.9, 0.7), 1.0, (1.0, 0.8, 0.45), 0.25 * lit)


TX, TZ = 0.6, 2.6                                     # the treehouse tree in the woods
HUT_Y0, HUT_Y1 = 2.69, 5.0


def treehouse(sc, t, lit=0.0, mud=True, inner=None):
    x, z = TX, TZ
    V(sc, (x, 2.6, z), (0.8, 5.2, 0.8), '#6b4226', 'plank')                          # trunk
    for rx, rz in ((-0.5, 0), (0.5, 0.05), (0, -0.46), (0.05, 0.46)):
        V(sc, (x + rx, 0.12, z + rz), (0.42, 0.24, 0.42), '#5a3a20', 'plank')
    for k, (cx, cy, cz, sx, sy, sz) in enumerate(((0, 6.0, 0.3, 3.6, 1.6, 3.0), (-1.6, 5.6, 0.6, 1.8, 1.2, 2.0),
                                                  (1.7, 5.7, 0.4, 1.8, 1.3, 2.0), (0.2, 6.8, 0.5, 2.2, 0.9, 1.8))):
        V(sc, (x + cx, cy + 0.04 * math.sin(t * 1.3 + k), z + cz), (sx, sy, sz), LEAF[k % 4], 'fur')
    V(sc, (x, 2.62, z), (2.8, 0.14, 2.6), '#8a5a33', 'plank')                          # platform
    for sx in (-1, 1):                                                                # braces
        V(sc, (x + sx * 0.8, 2.1, z - 0.2), (0.12, 1.1, 0.12), '#6b4226', 'plank', R=rotm(0, 0, -sx * 0.6))
    wc, hy = '#a8784a', (HUT_Y0 + HUT_Y1) / 2
    zb, zf = z + 1.0, z - 1.0
    V(sc, (x, hy, zb), (2.2, HUT_Y1 - HUT_Y0, 0.1), wc, 'plank')
    for sx in (-1, 1):
        V(sc, (x + sx * 1.1, hy, z), (0.1, HUT_Y1 - HUT_Y0, 2.1), wc, 'plank')
    WY0, WY1 = 3.85, 4.75
    V(sc, (x - 0.8, hy, zf), (0.6, HUT_Y1 - HUT_Y0, 0.1), wc, 'plank')
    V(sc, (x + 0.8, hy, zf), (0.6, HUT_Y1 - HUT_Y0, 0.1), wc, 'plank')
    V(sc, (x, (HUT_Y0 + WY0) / 2, zf), (1.0, WY0 - HUT_Y0, 0.1), wc, 'plank')
    V(sc, (x, (WY1 + HUT_Y1) / 2, zf), (1.0, HUT_Y1 - WY1, 0.1), wc, 'plank')
    V(sc, (x, hy, z + 0.95), (2.0, HUT_Y1 - HUT_Y0, 0.02), '#3a2614')                  # dark inside
    for sg in (-1, 1):                                                                # roof
        V(sc, (x, HUT_Y1 + 0.3, z + sg * 0.62), (2.7, 0.12, 1.5), '#5a3a20', 'plank', R=rotm(0, sg * 0.45, 0))
    V(sc, (x, WY0 - 0.04, zf - 0.08), (1.1, 0.06, 0.14), '#f4f2ec')                    # sill
    V(sc, (x, 3.3, zf - 0.07), (1.0, 0.36, 0.03), '#d8b884', 'plank')                  # hand-painted sign
    label(sc, (x, 3.3, zf - 0.1), 'W + A ONLY', 0.17, (0.6, 0.12, 0.1))
    for k in range(8):                                                                # ladder
        y = 0.35 + 0.29 * k
        V(sc, (x, y, z - 0.45), (0.52, 0.06, 0.07), '#c09a66', 'plank')
        if mud and k in (0, 1, 3, 5):
            sc.ell((x - 0.06 + 0.1 * (k % 2), y + 0.035, z - 0.46), (0.08, 0.015, 0.05), '#4a3018', SMOOTH)
    if lit > 0:
        V(sc, (x + 0.3, 3.95, z + 0.9), (0.14, 0.14, 0.04), '#ffe9a0', glow=True)
        glow(sc, (x + 0.2, 4.2, zf - 0.1), 0.7, (1.0, 0.82, 0.45), 0.35 * lit)


def woods(sc, t, lit=0.0, mud=True, owls=True, houses=True, bugs=True):
    island(sc, '#2a5e26')
    V(sc, (0, 0.012, -2.6), (1.3, 0.02, 8.0), '#7a6448', 'clean')                    # dirt path
    rng = np.random.default_rng(12)
    spots = []
    for row, z in enumerate((-4.5, -2.5, -0.6, 1.4, 4.0, 5.8, 7.6, 9.4)):
        for x in np.arange(-14, 14.1, 2.1):
            xx, zz = x + rng.uniform(-0.6, 0.6) + (row % 2) * 1.0, z + rng.uniform(-0.4, 0.4)
            if abs(xx) < 2.4 and zz < 1.8:
                continue
            if abs(xx - TX) < 2.6 and abs(zz - TZ) < 2.4:
                continue
            spots.append((xx, zz))
    for k, (xx, zz) in enumerate(spots):
        ftree(sc, xx, zz, t, k, rng.uniform(1.4, 2.0))
    if houses:
        for k, x in enumerate((-9.0, -4.5, 5.0, 9.5)):
            vhouse(sc, x, 11.2, k + 3, s=1.0, porch=False)
    if owls:
        for k, (x, y, z) in enumerate(((-2.9, 3.4, -0.4), (3.2, 3.6, 1.2), (-3.6, 3.2, 4.2))):
            owl(sc, (x, y, z - 0.7), 0.5, t, k)
    if bugs:
        for k in range(10):
            a = rng.uniform(0, 6.28)
            p = (rng.uniform(-3.5, 3.5) + 0.2 * math.sin(t * 1.3 + k), rng.uniform(0.6, 2.4) + 0.15 * math.sin(t * 2 + a),
                 rng.uniform(-3.0, 2.0))
            if (t * 0.7 + k * 0.29) % 1.0 < 0.6:
                sc.ell(p, (0.025, 0.025, 0.025), '#e8ff8a', yarn3d.EMIT)
    treehouse(sc, t, lit, mud)


def wren_house(sc, t, wisp=True):
    """the front of Wren's house at night, close: her bedroom window, porch light, bushes, a cat on the fence."""
    island(sc, '#2f7a2a')
    V(sc, (0, 0.01, -3.2), (34, 0.02, 2.4), '#4e515a', 'clean')
    V(sc, (0, 0.06, -1.5), (34, 0.12, 1.0), '#cdc7bc', 'clean')
    wall, zw = '#d9c2ea', 1.0
    X0, X1, WY0, WY1 = -0.65, 0.65, 1.45, 2.55
    for x0, x1, y0, y1 in [(-4.5, X0, 0, 3.6), (X0, X1, 0, WY0), (X0, X1, WY1, 3.6), (X1, 4.5, 0, 3.6)]:
        V(sc, ((x0 + x1) / 2, (y0 + y1) / 2, zw), (x1 - x0, y1 - y0, 0.14), wall, 'plank')
    for sg in (-1, 1):
        V(sc, (0, 3.95, zw + 0.6 + sg * 0.5), (9.4, 0.14, 1.4), '#5a4a6a', 'tiles', R=rotm(0, sg * 0.5, 0))
    V(sc, (0, 1.6, 2.7), (2.4, 3.2, 0.1), '#3c4f7a')                                  # bedroom inside
    V(sc, (0, 0.25, 1.9), (2.4, 0.05, 1.8), '#8a6a4a')
    V(sc, (0.7, 2.0, 2.62), (0.5, 0.7, 0.02), '#7d3cff')                              # poster inside
    V(sc, (-0.7, 2.5, 2.5), (0.2, 0.12, 0.2), '#fff1c0', glow=True)                   # dim lamp
    glow(sc, (0, 2.0, zw - 0.2), 0.8, (1.0, 0.82, 0.5), 0.22)
    for x in (X0, X1):
        V(sc, (x, (WY0 + WY1) / 2, zw - 0.09), (0.1, WY1 - WY0 + 0.1, 0.1), '#f4f2ec')
    for y in (WY0, WY1):
        V(sc, (0, y, zw - 0.09), (X1 - X0 + 0.1, 0.1, 0.1), '#f4f2ec')
    V(sc, (0, WY0 - 0.05, zw - 0.2), (1.5, 0.08, 0.3), '#f4f2ec')
    for sx in (-1, 1):
        V(sc, (sx * 0.95, 2.0, zw - 0.09), (0.28, 1.2, 0.04), '#5a4a8a', 'ribs')         # shutters
        V(sc, (sx * 2.4, 0.4, zw - 0.45), (1.2, 0.8, 0.6), '#3f8f3a', 'fur')             # bushes
    V(sc, (2.6, 2.2, zw - 0.15), (0.16, 0.22, 0.16), '#fff1c0', glow=True)             # porch light
    glow(sc, (2.6, 2.2, zw - 0.4), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, 2))
    V(sc, (-2.4, 0.35, -0.9), (3.4, 0.5, 0.05), '#f4f2ec', 'ribs')                    # picket fence
    vc.cat(sc, (-2.9, 0.62, -0.9), 0.5, 0.4, fur='#555555', t=t, look=(0.6, 0.4), lid=0.0)
    mailbox(sc, 1.7, -0.95)
    for x in (-6.0, 6.0):
        vtree(sc, x, 0.2, 1.3, int(x))


def mayor_office(sc, t, night=False):
    room(sc, '#dfe8f0', '#8a6a4a')
    signboard(sc, (-1.2, 3.55, 2.86), 1.3, 0.26, '#2f3a5a', "MAYOR'S OFFICE", (1, 0.95, 0.8), 0.24)
    V(sc, (-1.6, 2.3, 2.88), (0.9, 1.1, 0.06), '#d4af37', 'metal')                    # portrait of himself
    V(sc, (-1.6, 2.3, 2.84), (0.76, 0.96, 0.02), '#7aa0c8')
    sc.ell((-1.6, 2.4, 2.82), (0.16, 0.18, 0.01), '#f2c9a8', SMOOTH)
    V(sc, (-1.6, 2.68, 2.82), (0.26, 0.2, 0.01), '#1c1c22')
    V(sc, (-2.9, 1.3, 2.4), (0.05, 2.6, 0.05), '#d4af37', 'metal')                    # flag
    V(sc, (-2.65, 2.3, 2.4), (0.5, 0.35, 0.02), '#3a6fb0', R=rotm(0, 0, 0.03 * math.sin(t * 2)))
    V(sc, (0, 0.5, 1.0), (2.4, 1.0, 0.9), '#6b4226', 'plank')                          # desk
    V(sc, (0, 1.03, 1.0), (2.5, 0.06, 1.0), '#8a5a33', 'plank')
    V(sc, (-0.7, 1.15, 0.62), (0.6, 0.18, 0.06), '#d4af37', 'metal')
    label(sc, (-0.7, 1.15, 0.585), 'THE MAYOR', 0.07, (0.2, 0.12, 0.02))
    V(sc, (0.8, 1.08, 0.9), (0.5, 0.03, 0.36), '#f8f8f4')
    for r in range(4):                                                                # the jar shelf
        y = 0.55 + 0.6 * r
        V(sc, (2.1, y, 2.72), (2.3, 0.06, 0.45), '#8a5a33', 'plank')
        for k in range(6):
            jar(sc, (1.18 + 0.37 * k, y + 0.2, 2.72), 0.75, label_on=False)
    signboard(sc, (2.1, 3.15, 2.92), 0.75, 0.13, '#c0392b', 'DO NOT OPEN', (1, 1, 1), 0.13)
    vc.dog(sc, (-2.1, 0.0, 0.3), 0.55, 0.7, fur='#f2f2f2', t=t, lid=0.8 if night else 0.0, look=(0.5, 0.2))
    if night:
        V(sc, (-3.32, 2.2, 0.8), (0.03, 1.2, 1.0), '#1a2340', 'clean')                 # dark window
    else:
        V(sc, (-3.32, 2.2, 0.8), (0.03, 1.2, 1.0), '#9fd3f5', 'clean')


def mayor_bed(sc, t):
    room(sc, '#4a3f6a', '#7a5a4a')
    V(sc, (0.2, 0.3, 1.7), (2.0, 0.6, 2.2), '#7a5232', 'plank')                      # bed
    V(sc, (0.2, 0.65, 1.7), (1.9, 0.14, 2.1), '#f4f1ea')
    V(sc, (0.2, 1.3, 2.75), (2.1, 1.4, 0.12), '#7a5232', 'plank')                     # headboard
    V(sc, (0.2, 0.8, 2.45), (1.2, 0.2, 0.4), '#ffffff')                               # pillow
    V(sc, (1.2, 2.5, 2.88), (1.1, 1.0, 0.06), '#f4f2ec')                              # window
    V(sc, (1.2, 2.5, 2.84), (0.95, 0.85, 0.02), '#16213e', 'clean')
    V(sc, (-1.5, 0.45, 2.2), (0.6, 0.9, 0.6), '#8a5a33', 'plank')                     # nightstands
    V(sc, (1.9, 0.45, 2.2), (0.6, 0.9, 0.6), '#8a5a33', 'plank')
    nightlight(sc, (-1.5, 0.95, 2.1), 1.3, 1.0, 'moon')
    nightlight(sc, (0.2, 2.1, 2.66), 1.1, 1.0, 'star')
    nightlight(sc, (-2.6, 0.55, 2.86), 1.2, 1.0, 'duck')
    jar(sc, (1.9, 1.08, 2.1), 0.8, lid=0.0, label_on=True)
    V(sc, (2.3, 0.9, 2.1), (0.2, 0.02, 0.2), '#d4af37')                               # its lid, off
    V(sc, (-2.8, 1.9, 2.86), (0.7, 0.5, 0.02), '#d4af37', 'metal')
    label(sc, (-2.8, 1.9, 2.83), 'BRAVE', 0.13, (0.25, 0.15, 0.02))


def pj_mayor_in_bed(sc, t, mood='shock', blanket=0.0, look=(0, 0)):
    a = noob(sc, (0.2, 0.72, 2.0), 0.9, 0.0, sit=True, mood=mood, lid=0.0, look=look, arm=0.1,
             arm2=0.1, hold=0.0, **MAYOR_PJ)
    V(sc, (0.2, 0.86 + 0.25 * blanket, 1.35), (1.9, 0.22, 1.5), '#5a8ad6', 'stripe', '#3a6ab6')   # blanket
    return a


# ---------------------------------------------------------------- shot plan
KIND, FOG, DIST = {}, {}, {}
KIND[(0, 0)] = 'dusk'
for _k in [(0, 1), (3, 1), (5, 0), (5, 1), (6, 1), (13, 0), (13, 1)]:
    KIND[_k] = 'night'
for _k in [(6, 0), (7, 0), (7, 1), (8, 0), (8, 1), (9, 0), (12, 1), (14, 0), (14, 1)]:
    KIND[_k] = 'dark'
for _k in [(9, 1), (10, 0), (10, 1), (11, 0), (11, 1), (12, 0)]:
    KIND[_k] = 'cozy'
for _k in [(3, 0), (4, 0)]:
    KIND[_k] = 'dream'
FOG.update({(0, 1): 0.55, (3, 1): 0.7, (5, 0): 0.6, (5, 1): 0.45, (6, 1): 0.5, (7, 0): 0.5, (7, 1): 0.55,
            (8, 0): 0.6, (8, 1): 0.35, (12, 1): 0.6, (13, 0): 0.55, (13, 1): 0.45})
DIST.update({(0, 0): 1.0, (0, 1): 1.8, (1, 0): 1.7, (1, 1): 1.3, (2, 0): 1.6, (3, 0): 1.7, (4, 0): 1.8, (4, 1): 1.8,
             (6, 0): 1.3, (7, 0): 1.0, (9, 0): 1.3, (9, 1): 1.4, (10, 0): 1.3, (10, 1): 1.9, (11, 0): 1.9, (11, 1): 1.9,
             (12, 0): 1.0, (13, 0): 1.3, (13, 1): 2.3, (14, 0): 1.15, (14, 1): 1.6, (6, 1): 1.3, (8, 1): 1.4, (12, 1): 1.5})


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.5)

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
        sc = Scene(); sc.labels = []; sc.glows = []; sc.beams = []; u = t / max(dur, 0.1)
        sc.fog = FOG.get((i, part), 0.0)
        # ---------------- 0: the rule
        if i == 0 and part == 0:            # island -> town square at dusk: two teens whisper, a wisp floats up
            town_square(sc, t, 0, avoid=(0.1, 2.4, 0))
            rng = np.random.default_rng(31)
            g1, g2 = rperson(rng), rperson(rng)
            g1.update(shirt='#ff8fd1', hat='long', hair='#c94d1a'); g2.update(shirt='#1f8fff', hat='cap')
            noob(sc, (-0.55, 0.12, -1.9), TS, -0.6, mood='smug', talk=0.25 * tk(t, 0, 9), look=(0.6, 0), arm=0.1,
                 arm2=1.3, hold=0.9, **g1)
            noob(sc, (0.85, 0.12, -1.9), TS, 0.5, mood='shock' if t > dur * 0.6 else 'flat', lid=0.0, look=(-0.5, 0.1),
                 **g2)
            k = ease((t - dur * 0.45) / (dur * 0.5))
            if k > 0:
                fog_voice(sc, (-0.2 + 0.4 * k, 2.2 + 1.4 * k, -1.9), t, 0.5)
            return (sc,) + zoom_in(t, dur, (0.2, 2.1, -6.0), (0.15, 1.6, -1.9), start_c=(-6, 38, -30), start_g=(0, 0, 4))
        if i == 0 and part == 1:            # midnight: the fog announces it; a dad in pajamas facepalms
            night_street(sc, t, 2)
            rng = np.random.default_rng(4)
            noob(sc, (-0.7, 0.12, -1.9), 0.9, 0.25, mood='flat', pose='facepalm', **pj(rng))
            noob(sc, (1.1, 0.12, -1.9), 0.9, -0.35, mood='angry', arm=0.6, arm2=0.6, look=(-0.6, 0.1), **pj(rng))
            vc.dog(sc, (2.1, 0.12, -2.1), 0.6, -0.4, fur='#c98a4b', t=t, talk=tk(t, 0, 7), look=(-0.2, 0.6))
            fog_voice(sc, (0.3, 3.1, -1.2), t, 0.8)
            label(sc, (0.3, 3.4, -1.2), 'i ate the last donut.', 0.15, kind='bubble')
            return (sc,) + cam((0.4, 2.0, -5.2), (0.2, 2.2, -1.9), t, dur, 0.15, 0.005, 50)
        # ---------------- 1: the mayor whispers into a pickle jar
        if i == 1 and part == 0:
            mayor_office(sc, t)
            a = noob(sc, (0.0, 0.0, 1.75), 0.95, 0.0, mood='smug', talk=0.2 * tk(t, 0, 8), lid=0.3, look=(0.3, -0.1),
                     arm=0.1, arm2=1.25, hold=0.95, **MAYOR)
            h = a['hand1']
            jar(sc, (h[0], h[1] + 0.12, h[2] - 0.12), 1.1, t=t)
            return (sc,) + cam((0.5, 2.2, -1.4), (0.0, 1.9, 1.4), t, dur, 0.2, 0.004, 48)
        if i == 1 and part == 1:            # the shelf: years of sealed jars. He adds one. Lid on tight.
            mayor_office(sc, t)
            a = noob(sc, (0.45, 0.0, 2.0), 0.95, -0.35, mood='smug', lid=0.2, look=(0.4, 0.1), arm=0.1, arm2=0.1,
                     hold=0.0, **MAYOR)
            jar(sc, (1.5, 2.36 + 0.06 * math.sin(t * 6), 2.4), 0.8, t=t)
            sparkle(sc, (1.5, 2.6, 2.3), t, 5, 0.25, 0.6)
            return (sc,) + cam((-0.4, 2.1, -0.8), (0.7, 1.9, 2.2), t, dur, 0.18, 0.004, 46)
        # ---------------- 2: Wren never whispers
        if i == 2:
            school_hall(sc, t)
            hall_students(sc, t, 5, n=2, xs=(-3.6, 3.6), z=1.1)
            rng = np.random.default_rng(8)
            s1, s2 = rperson(rng), rperson(rng)
            s1.update(shirt='#ffd23f'); s2.update(shirt='#ff4d4d')
            noob(sc, (-2.0, 0.0, 2.0), TS, -0.7, mood='smug', talk=0.2 * tk(t, 0, 9), look=(0.6, 0), arm2=1.3, hold=0.9,
                 **s1)
            noob(sc, (-1.0, 0.0, 2.0), TS, 0.6, mood='shock', lid=0.0, look=(-0.6, 0), **s2)
            label(sc, (-1.5, 2.45, 2.0), 'psst...', 0.15, kind='bubble')
            wren(sc, (0.9, 0.0, 2.2), yaw=-0.2, phones=True, mood='flat', arm=0.6, arm2=0.6, hold=1.0,
                 look=(-0.6 * ease(t / 0.8), 0), lid=0.35)
            return (sc,) + cam((0.4, 1.9, -1.6), (0.2, 1.6, 2.0), t, dur, 0.18, 0.004, 48)
        # ---------------- 3: fifth grade - the fog told everyone
        if i == 3 and part == 0:            # flashback: little Wren whispers to little Ada in the treehouse
            tree_int(sc, t, 1.0)
            wren(sc, (-0.45, 0.0, 0.8), s=LS, yaw=-0.7, mood='smile', talk=0.25 * tk(t, 0, 9), look=(0.5, 0), arm2=1.3,
                 hold=0.9)
            ada(sc, (0.5, 0.0, 0.8), s=LS, yaw=0.7, mood='smile', look=(-0.5, 0.1))
            wisp_trail(sc, (-0.25, 1.5, 0.8), (0.0, 1.7, 1.9), t, 5, 0.6)
            return (sc,) + cam((0.1, 1.4, -1.6), (0.0, 1.05, 1.0), t, dur, 0.2, 0.003, 46)
        if i == 3 and part == 1:            # midnight over the rooftops: the whole street hears it
            night_street(sc, t, 6)
            porch_people(sc, t, 7, ((-2.2, -1.9), (2.0, -1.9), (-4.4, 4.25), (4.0, 4.25)))
            vc.dog(sc, (-1.2, 0.12, -2.2), 0.55, 0.3, fur='#f2f2f2', t=t, talk=tk(t, 0, 7), look=(0.2, 0.7))
            fog_voice(sc, (0.0, 3.4, 0.5), t, 1.0)
            label(sc, (0.0, 3.8, 0.5), 'wren sleeps with a nightlight.', 0.15, kind='bubble')
            return (sc,) + cam((0.0, 1.6, -5.2), (0.0, 2.3, 0.5), t, dur, 0.15, 0.004, 50)
        # ---------------- 4: she'd only told Ada
        if i == 4 and part == 0:            # flashback hallway: little Wren blames little Ada
            school_hall(sc, t, little=True)
            hall_students(sc, t, 9, n=3, s=LS, xs=(-3.0, 2.6, 3.4), z=2.0)
            wren(sc, (-0.6, 0.0, 1.0), s=LS, yaw=-0.6, mood='angry', pose='point', look=(0.4, 0))
            ada(sc, (0.6, 0.0, 1.0), s=LS, yaw=0.6, mood='shock', lid=0.0, look=(0.5 * math.sin(t * 9), 0))
            return (sc,) + cam((0.2, 1.3, -1.6), (0.0, 1.0, 1.0), t, dur, 0.2, 0.004, 46)
        if i == 4 and part == 1:            # now: Ada looks up hopefully at her locker; Wren walks past, headphones on
            school_hall(sc, t)
            hall_students(sc, t, 10, n=2, xs=(-3.2, 3.3), z=0.0)
            wx = -1.3 + 1.4 * u
            wren(sc, (wx, 0.0, 1.0), yaw=-math.pi / 2 * 0.85, phones=True, mood='flat', walk=t * 7, swing=0.8,
                 look=(0, 0), lid=0.3)
            ada(sc, (1.4, 0.0, 2.15), yaw=-0.5, mood='smile' if u < 0.45 else 'sad', look=(-0.6, 0), arm=0.1,
                arm2=1.6 if u < 0.45 else 0.2)
            return (sc,) + swoop((-0.6, 1.9, -1.8), (0.4, 1.9, -1.6), (0.0, 1.6, 1.4), (0.4, 1.6, 1.6), t, dur, 48, 0.004)
        # ---------------- 5: she walks home in the fog, flashlight off
        if i == 5 and part == 0:
            night_street(sc, t, 11, 0.5)
            wx = -1.2 + 1.3 * u
            wren(sc, (wx, 0.12, -1.9), yaw=-math.pi / 2 * 0.8, torch=(wx + 1.5, 0.3, -2.0), torch_on=0.0, mood='flat',
                 walk=t * 7, swing=0.7, look=(0.0, 0.0), lid=0.0)
            vc.cat(sc, (wx + 2.6, 0.12, -2.3), 0.5, -0.6, fur='#222222', t=t, look=(-0.6, 0.2), lid=0.0)
            return (sc,) + swoop((wx - 2.0, 1.8, -5.2), (wx + 0.6, 1.7, -5.0), (wx + 0.3, 1.4, -1.9), (wx + 0.6, 1.4, -1.9), t, dur,
                                 48, 0.004)
        if i == 5 and part == 1:            # close: eyes darting at every shadow
            night_street(sc, t, 11, 0.5)
            wx = 0.3 + 0.3 * u
            wren(sc, (wx, 0.12, -1.9), yaw=-math.pi / 2 * 0.35, torch=(wx + 1.0, 0.3, -2.2), torch_on=0.0, mood='scared',
                 walk=t * 5, swing=0.4, look=(0.7 * math.sin(t * 5), 0.15), lid=0.0)
            sc.ell((wx + 2.2, 0.9, 1.8), (0.04, 0.04, 0.02), '#ffe066', yarn3d.EMIT)       # eyes in the hedge (the cat)
            sc.ell((wx + 2.32, 0.9, 1.8), (0.04, 0.04, 0.02), '#ffe066', yarn3d.EMIT)
            return (sc,) + cam((wx + 0.2, 1.95, -3.6), (wx, 1.8, -1.9), t, dur, 0.22, 0.004, 44)
        # ---------------- 6: every midnight: "I didn't tell."
        if i == 6 and part == 0:            # Wren's room: 12:00, wide awake
            room(sc, '#3c4f7a', '#8a6a4a')
            V(sc, (-1.0, 0.3, 1.6), (2.2, 0.6, 1.4), '#7a5232', 'plank')
            V(sc, (-1.0, 0.65, 1.6), (2.1, 0.14, 1.3), '#f4f1ea')
            V(sc, (-1.0, 0.75, 1.5), (2.0, 0.12, 1.0), '#6b4fc8', 'stripe', '#4a35a0')
            V(sc, (-1.0, 1.3, 2.3), (2.2, 1.2, 0.1), '#7a5232', 'plank')
            V(sc, (1.4, 2.1, 2.88), (1.3, 1.1, 0.06), '#f4f2ec')
            V(sc, (1.4, 2.1, 2.84), (1.1, 0.9, 0.02), '#16213e', 'clean')
            V(sc, (1.0, 0.4, 0.6), (0.6, 0.8, 0.6), '#8a5a33', 'plank')
            V(sc, (1.0, 0.92, 0.6), (0.4, 0.26, 0.18), '#1c1c22')
            V(sc, (1.0, 0.92, 0.5), (0.32, 0.14, 0.01), '#ff4d4d', glow=True)
            label(sc, (1.0, 0.92, 0.48), '12:00', 0.1, (0.3, 0.05, 0.05))
            glow(sc, (1.0, 0.92, 0.4), 0.35, (1.0, 0.3, 0.3), 0.3)
            flashlight(sc, (0.85, 0.85, 0.7), (0.4, 0.8, 0.7), 0.0)
            wren(sc, (-0.2, 0.0, 1.0), yaw=0.35, mood='scared', lid=0.0, look=(0.6, 0.3), arm=0.2, arm2=0.2)
            vc.cat(sc, (-1.5, 0.82, 1.5), 0.5, 0.4, fur='#555555', t=t, lid=0.0, look=(0.6, 0.3))
            return (sc,) + cam((1.0, 1.6, -2.0), (0.2, 1.4, 1.0), t, dur, 0.22, 0.003, 46)
        if i == 6 and part == 1:            # outside her window: the fog speaks
            wren_house(sc, t)
            wren(sc, (0.0, 0.25, 1.6), yaw=0.0, mood='shock', lid=0.0, look=(0.3, 0.2), arm=0.1)
            fog_voice(sc, (0.9, 1.9, -0.6), t, 0.8)
            label(sc, (0.9, 2.25, -0.6), "i didn't tell.", 0.15, kind='bubble')
            return (sc,) + cam((0.5, 1.9, -2.6), (0.2, 2.0, 0.8), t, dur, 0.18, 0.003, 48)
        # ---------------- 7: it came from the old treehouse
        if i == 7 and part == 0:
            woods(sc, t, lit=0.0)
            fog_voice(sc, (TX + 0.2, 4.4, TZ - 1.6), t, 0.7)
            return (sc,) + zoom_in(t, dur, (1.0, 3.4, -4.2), (TX, 3.4, TZ), start_c=(-6, 36, -28), start_g=(0, 0, 4))
        if i == 7 and part == 1:            # KEEP OUT, and owls watching
            woods(sc, t, lit=0.0)
            V(sc, (-1.6, 1.4, -0.1), (0.08, 2.8, 0.08), '#5a3a20', 'plank')
            V(sc, (-1.6, 1.7, -0.16), (0.8, 0.32, 0.04), '#d8b884', 'plank', R=rotm(0, 0, 0.12))
            label(sc, (-1.6, 1.7, -0.2), 'KEEP OUT', 0.16, (0.6, 0.1, 0.1))
            owl(sc, (-1.6, 2.86, -0.1), 0.55, t, 4)
            return (sc,) + cam((-1.2, 1.9, -2.6), (-1.5, 2.0, 0.0), t, dur, 0.2, 0.003, 46)
        # ---------------- 8: Wren went. Flashlight off. Mud on the ladder.
        if i == 8 and part == 0:
            woods(sc, t, lit=0.0)
            wz = -2.8 + 1.0 * u
            wren(sc, (0.1, 0.02, wz), yaw=math.pi + 0.15, torch=(0.3, 0.3, wz + 1.5), torch_on=0.0, mood='scared',
                 walk=t * 6, swing=0.6, look=(0.4 * math.sin(t * 3), 0.2))
            return (sc,) + cam((1.4, 1.6, -5.6), (0.3, 1.6, wz + 1.0), t, dur, 0.15, 0.004, 48)
        if i == 8 and part == 1:            # low on the ladder: fresh mud; her hand on the rung
            woods(sc, t, lit=0.0, owls=False)
            owl(sc, (TX - 0.9, 2.3, TZ - 0.9), 0.5, t, 7)
            return (sc,) + cam((TX + 1.1, 1.0, TZ - 2.3), (TX, 1.1, TZ - 0.45), t, dur, 0.2, 0.003, 46)
        # ---------------- 9: up top, a nightlight. And behind it, Ada.
        if i == 9 and part == 0:            # in the dark: only the nightlight glows on the crate
            tree_int(sc, t, 1.0)
            wren(sc, (-1.0, 0.0, -0.6), yaw=math.pi - 0.6, mood='scared', lid=0.0, torch=(0.2, 0.3, 0.6), torch_on=0.0)
            return (sc,) + cam((-1.6, 1.9, -2.2), (0.9, 0.9, 0.9), t, dur, 0.25, 0.003, 46)
        if i == 9 and part == 1:            # Ada steps into the glow
            tree_int(sc, t, 1.0)
            k = ease(t / 0.6)
            ada(sc, (1.25, 0.0, 1.35 - 0.05 * k), yaw=-0.35, mood='sad', lid=0.0, look=(-0.4, 0))
            glow(sc, (1.25, 1.85, 1.05), 0.7, (1.0, 0.8, 0.45), 0.25 * k)
            wren(sc, (-0.7, 0.0, -0.4), yaw=math.pi - 0.5, mood='shock', lid=0.0)
            return (sc,) + cam((-0.6, 1.8, -1.2), (1.1, 1.6, 1.2), t, dur, 0.3, 0.002, 44)
        # ---------------- 10: "You whispered it. You whisper when you're scared."
        if i == 10 and part == 0:
            tree_int(sc, t, 1.0)
            ada(sc, (0.9, 0.0, 1.0), yaw=-0.6, mood='sad', talk=speak(t), look=(-0.5, 0))
            wren(sc, (-0.6, 0.0, 0.2), yaw=math.pi - 0.7, mood='angry', look=(0.4, 0))
            glow(sc, (0.9, 1.8, 0.8), 0.6, (1.0, 0.8, 0.45), 0.2)
            return (sc,) + cam((-0.3, 1.85, -1.0), (0.8, 1.75, 1.0), t, dur, 0.2, 0.002, 44)
        if i == 10 and part == 1:
            tree_int(sc, t, 1.0)
            ada(sc, (0.7, 0.0, 0.9), yaw=0.5, mood='sad', talk=speak(t), look=(-0.5, 0), pose='shrug' if u > 0.5 else None)
            wren(sc, (-0.5, 0.0, 0.9), yaw=-0.5, mood='shock', lid=0.0, look=(0.5, 0))
            return (sc,) + cam((0.1, 1.75, -1.4), (0.1, 1.5, 0.9), t, dur, 0.18, 0.002, 46)
        # ---------------- 11: five years of beef. Wren was the leak.
        if i == 11 and part == 0:
            tree_int(sc, t, 1.0)
            wren(sc, (-0.5, 0.0, 0.9), yaw=-0.25, mood='sad', pose='facepalm')
            ada(sc, (0.9, 0.0, 1.0), yaw=0.5, mood='flat', look=(-0.5, 0))
            return (sc,) + cam((-0.2, 1.75, -1.3), (-0.1, 1.55, 0.9), t, dur, 0.2, 0.003, 46)
        if i == 11 and part == 1:
            tree_int(sc, t, 1.0)
            wren(sc, (-0.5, 0.0, 0.9), yaw=-0.35, mood='sad', pose='shrug', look=(0.4, 0))
            ada(sc, (0.7, 0.0, 1.0), yaw=0.5, mood='smile', look=(-0.5, 0))
            return (sc,) + cam((0.1, 1.75, -1.4), (0.1, 1.5, 0.9), t, dur, 0.15, 0.003, 46)
        # ---------------- 12: 11:59 - she whispered, on purpose
        if i == 12 and part == 0:            # Ada's phone: 11:59
            tree_int(sc, t, 1.0)
            a = ada(sc, (0.4, 0.0, 1.0), yaw=0.0, mood='flat', look=(0, -0.4), arm=0.1, arm2=1.1, hold=0.9)
            h = a['hand1']
            pp = (h[0], h[1] + 0.12, h[2] - 0.12)
            phone(sc, pp, 0.0, 1.8, 0.35)
            label(sc, (pp[0], pp[1] + 0.02, pp[2] - 0.08), '11:59', 0.075, (0.08, 0.12, 0.25))
            glow(sc, (pp[0], pp[1], pp[2] - 0.1), 0.3, (0.6, 0.85, 1.0), 0.3)
            return (sc,) + cam((pp[0] + 0.15, pp[1] + 0.25, pp[2] - 1.2), pp, t, dur, 0.12, 0.002, 38)
        if i == 12 and part == 1:            # she leans out of the window and whispers into the fog
            woods(sc, t, lit=1.0, owls=True)
            wren(sc, (TX - 0.1, HUT_Y0, TZ - 0.8), yaw=0.0, mood='flat', lid=0.4, arm=0.1, arm2=0.1, hold=0.0,
                 talk=0.25 * tk(t, 0, 9), look=(0, -0.2))
            ada(sc, (TX + 0.55, HUT_Y0, TZ - 0.4), yaw=-0.3, mood='smile', look=(-0.5, 0))
            wisp_trail(sc, (TX - 0.1, 4.45, TZ - 1.2), (TX - 1.6, 4.0, TZ - 3.4), t, 6, 0.8)
            return (sc,) + cam((TX - 1.1, 3.2, TZ - 4.0), (TX, 4.2, TZ - 1.0), t, dur, 0.15, 0.003, 46)
        # ---------------- 13: midnight - the whole town heard it
        if i == 13 and part == 0:           # windows light up, neighbors on the sidewalks look up
            night_street(sc, t, 14, 0.4 + 0.6 * ease(t / 1.2))
            porch_people(sc, t, 15, ((-3.0, -1.9), (-1.3, -1.9), (1.6, -1.9), (3.3, -1.9), (-2.0, 4.25), (2.4, 4.25)),
                         mood='smile')
            vc.cat(sc, (0.2, 0.12, -2.2), 0.5, 0.2, fur='#ff9a3c', t=t, look=(0, 0.6))
            fog_voice(sc, (0.1, 3.6, 0.8), t, 1.1)
            label(sc, (-3.0, 2.45, -1.9), 'wait... wren?', 0.15, kind='bubble')
            return (sc,) + swoop((-1.2, 3.4, -6.0), (0.8, 2.4, -5.4), (0.0, 2.0, 0.0), (0.0, 1.8, -1.0), t, dur, 50, 0.004)
        if i == 13 and part == 1:           # (held beat) they walk home: flashlight ON, Ada carries the nightlight
            night_street(sc, t, 16, 0.8)
            x0 = -1.0 + 0.9 * u
            wren(sc, (x0, 0.12, -1.85), yaw=-math.pi / 2 * 0.75, torch=(x0 + 2.4, 0.12, -1.9), torch_on=1.0, mood='smile',
                 walk=t * 6, swing=0.6, look=(0.2, 0))
            ada(sc, (x0 - 1.35, 0.12, -1.9), yaw=-math.pi / 2 * 0.7, light=1.0, mood='smile', walk=t * 6 + 1.0, swing=0.6,
                look=(0.5, 0))
            fog_voice(sc, (x0 - 0.6, 3.3, -1.0), t, 0.8, 0.8)
            if t < 2.6:
                label(sc, (x0 - 0.6, 3.6, -1.0), "i'm scared of the dark. sorry, ada.", 0.14, kind='bubble')
            return (sc,) + swoop((x0 - 0.4, 1.9, -4.6), (x0 + 0.3, 1.85, -4.3), (x0 - 0.7, 1.75, -1.9),
                                 (x0 - 0.65, 1.75, -1.9), t, dur, 48, 0.003)
        # ---------------- 14: next midnight, the fog found the mayor's jar
        if i == 14 and part == 0:
            mayor_office(sc, t, night=True)
            k = ease((t - 0.5) / 0.6)
            jar(sc, (1.55, 1.75 + 0.2, 2.45), 0.9, lid=k, t=t)
            wisp_trail(sc, (-3.0, 2.2, 0.8), (1.55, 2.0, 2.4), t, 7, 0.8)
            fog_voice(sc, (1.2, 2.3, 2.0), t, 0.6)
            return (sc,) + cam((0.2, 1.9, -0.6), (1.6, 1.9, 2.4), t, dur, 0.25, 0.003, 44)
        if i == 14 and part == 1:           # his bedroom: three nightlights
            mayor_bed(sc, t)
            pj_mayor_in_bed(sc, t, mood='shock' if u < 0.5 else 'smile', blanket=ease((t - 0.6) / 0.5),
                            look=(0.5, 0.2))
            fog_voice(sc, (1.2, 2.5, 2.5), t, 0.5)
            label(sc, (1.2, 2.85, 2.5), 'me too.', 0.15, kind='bubble')
            return (sc,) + cam((0.4, 2.3, -1.8), (0.2, 1.75, 1.8), t, dur, 0.2, 0.003, 48)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (4, 1): [('BLOCKED', 0.5, 0.27, 0.3, 9, (1.0, 0.35, 0.35), 130, -0.07)],
    (5, 0): [('NOT SCARED', 0.5, 0.26, 0.6, 9, (0.9, 0.9, 1.0), 110, 0.06)],
    (7, 1): [('NOPE', 0.7, 0.25, 0.2, 9, (1.0, 0.85, 0.3), 170, 0.12)],
    (11, 0): [('5 YEARS', 0.5, 0.25, 0.15, 9, (1.0, 0.6, 0.3), 140, -0.06)],
    (11, 1): [('THE LEAK', 0.5, 0.25, 0.1, 9, (0.5, 0.8, 1.0), 130, 0.06)],
    (14, 1): [('3 NIGHTLIGHTS', 0.5, 0.13, 1.0, 9, (1.0, 0.9, 0.45), 105, -0.06)],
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
    """soft additive halos (lamps, lantern, phone) and flashlight cones."""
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
        gr.add_color_stop_rgba(0, 1.0, 0.95, 0.8, a); gr.add_color_stop_rgba(1, 1.0, 0.95, 0.8, a * 0.25)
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


def dream_frame(ctx, t):
    """daydream: soft lilac vignette with a dotted cloud edge."""
    ctx.save()
    gr = cairo.RadialGradient(W / 2, H / 2, W * 0.35, W / 2, H / 2, H * 0.62)
    gr.add_color_stop_rgba(0, 0.85, 0.75, 1.0, 0.0); gr.add_color_stop_rgba(1, 0.85, 0.75, 1.0, 0.75)
    ctx.set_source(gr); ctx.rectangle(0, 0, W, H); ctx.fill()
    ctx.restore()


def overlay(i, off, build, dur):
    part = 0 if off == 0 else 1

    def f(ctx, t):
        tl = t + off
        sc, c, g, fov = build(t)
        draw_fog(ctx, getattr(sc, 'fog', 0.0), t + off + i * 2.3)
        draw_fx(ctx, sc, c, g, fov, t)
        if KIND.get((i, part)) == 'dream':
            dream_frame(ctx, t)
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


def music(total, swell_at, spooky_at=None, bpm=80):  # spooky beat (minor, sparse) -> warm at the reveal
    """SPOOKY version of the template's original hip-hop beat: C minor, slower (80 bpm). Up front a lighter beat
    (soft kick, quiet clap, swung hats). From the midnight scenes (spooky_at) the claps drop out: only a low 808 pulse,
    sparse ticking hats and slow minor keys. At the peak (swell_at, the midnight confession) it swells gently (x1.25) into warm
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
        a = music(total, sum(D[:13]), spooky_at=sum(D[:5])) * 0.9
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
