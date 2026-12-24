# STORY SPINE (episode 030, mood: SPOOKY) -- category: KID-FRIENDLY MAGIC / OBJECTS (lost things walk home)
# RULE: in this town, every time you lose something, it walks home by itself.
#   Ripples: lost boots hop home, car keys jog, socks migrate in flocks; the mayor's lost 1998 election knocks on town
#   hall every night and he never opens (unclaimed things never stop walking).
# HERO: Ezra, 15, the narrator's grandson. WANT: aura / to look cool in front of his squad. FLAW: denies anything
#   embarrassing ("Not mine.") - including who he used to be.
# STAKES: his old bear Captain Crumbs (lost at 13 on purpose-ish, "Big W") - and the kid he was.
# SPOOKY: Christmas week, something small limps out of the woods; each night closer (bridge, streetlight); Christmas Eve,
#   three knocks; fog, one button eye.
# THE TURN (9-10): it's Captain Crumbs, and Ezra, in front of the squad, says "Not mine." The bear turns around: unclaimed
#   things never stop walking (like the mayor's election). The monster was his own past, and Ezra just disowned it.
# THE CHOICE (11-12): he sees his name stitched on its foot (at five, badly), runs into the fog in his socks yelling
#   "He's mine!" in front of everyone - it costs him a thousand aura and the cool he spent two years on.
# CHANGE: Christmas morning the bear has a chair at the table and Ezra claims everything ("mine"); he opens doors now.
# PLANTS: (1) "Not mine" -> "He's mine!" -> everything's "mine". (2) the mayor's election that knocks and nobody opens ->
#   the rule bites (unclaimed never stop) -> button: it knocks on our door, Ezra lets it in. (3) socks -> he runs in socks.
# THEME (never said): owning who you were is braver than looking cool.
# SETUP/JOKE: 0 S, 1 J, 2 J, 3 J, 4 J (Big W), 5 S, 6 J (chat, I locked the door), 7 S, 8 S/reveal, 9 J+TURN (chopped / Not
#   mine), 10 TURN, 11 J (badly), 12 CHOICE + held beat, 13 J (-1000 aura / mine), 14 J button.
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

OUT = 'ep34'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ["In this town, every time you lose something, it walks home.",
         "Socks migrate in flocks.",
         "The mayor's lost election knocks every night. He doesn't open.",
         'My grandson Ezra denies everything. "Not mine." Plus aura.',
         "At thirteen, he lost his bear, Captain Crumbs. Big W.",
         "Christmas week, something small limped out of the woods.",
         "Each night, closer. Chat, I locked the door.",
         "Christmas Eve, Ezra's squad came over. Three knocks.",
         "Fog. One button eye. Captain Crumbs.",
         'The squad said, "chopped." Ezra said, "Not mine."',
         "Unclaimed things never stop walking. The bear turned around.",
         "Then Ezra saw its foot. His name, stitched at five. Badly.",
         'He ran into the fog in his socks. "He\'s mine!"',
         'Minus a thousand aura. Now everything\'s "mine."',
         "At midnight, the mayor's election knocked. Ezra let it in."]
N = len(LINES)
SPLIT = {0: 8, 2: 7, 3: 5, 4: 6, 5: 4, 6: 3, 7: 6, 8: 4, 9: 4, 10: 5, 11: 5, 12: 8, 13: 4, 14: 6}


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



def owl(sc, p, s=0.6, t=0.0, k=0, eyes=1.0):
    vc.bird(sc, p, s, 0.0, body='#8a6a4a', wing='#6b4e34', chest='#d8c4a0', beak='#f2a83a', t=t)
    bl = 1.0 if (t * 0.8 + k * 0.37) % 1.0 > 0.12 else 0.12
    for sx in (-0.07, 0.07):
        sc.ell((p[0] + sx * s * 1.3, p[1] + 0.63 * s, p[2] - 0.2 * s), (0.05 * s, 0.05 * s * bl * eyes, 0.02 * s),
               '#ffe066', yarn3d.EMIT)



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




# ---------------------------------------------------------------- night / dawn looks for this episode
TINTS['lake'] = (0.46, 0.5, 0.82)          # midnight at the lake: dark blue but readable
TINTS['dawn'] = (0.95, 0.72, 0.74)         # first light: pink-orange
_sky_night = bscene.sky


def _sky3(w, h, seed=1):
    kind = LIGHT['kind']
    if kind == 'lake':
        LIGHT['kind'] = 'night'
        try:
            return _sky_night(w, h, seed)
        finally:
            LIGHT['kind'] = 'lake'
    if kind != 'dawn':
        return _sky_night(w, h, seed)
    key = (w, h, 'dawn')
    if key in _skies:
        return _skies[key]
    y = np.linspace(0, 1, h)[:, None]
    top, mid, bot = np.array([120, 70, 60], float), np.array([150, 140, 220], float), np.array([150, 200, 255], float)
    img = np.where(y < 0.5, top * (1 - y / 0.5) + mid * (y / 0.5), mid * (1 - (y - 0.5) / 0.5) + bot * ((y - 0.5) / 0.5))
    img = np.ascontiguousarray(img[:, None, :].repeat(w, 1).reshape(h, w, 3))      # BGR
    _skies[key] = img
    return img


bscene.sky = _sky3

# ---------------------------------------------------------------- cast
MS = 0.66                                                   # Minnows (kids) scale
PJ_COLS = ['#9fc5e8', '#ffd6e0', '#c8f0c0', '#fff1a8', '#d9c7f0', '#ffcf9f']
DANA = dict(skin='#a8693f', shirt='#ffffff', jacket='#e8322b', pants='#1f2a44', hat='long', hair='#1a1410')
DANA_SWIM = dict(skin='#a8693f', shirt='#1f2a44', jacket=None, pants='#1f2a44', hat='long', hair='#1a1410')
DANA_YOUNG = dict(skin='#a8693f', shirt='#ffffff', jacket='#1f6fd6', pants='#1f6fd6', hat='long', hair='#1a1410')
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22',
             hair='#9a9a9a')
STONE = '#9a9ca3'
KIDS = [dict(skin='#f2c9a8', shirt='#ff8c1a', pants='#1f2a44', hat='beanie', hatcol='#ff8c1a', hair='#6b4226', glasses=True),  # Pip
        dict(skin='#6e4429', shirt='#ff8c1a', pants='#1f2a44', hat='beanie', hatcol='#ff8c1a', hair='#111111'),
        dict(skin='#e9b98f', shirt='#ff8c1a', pants='#1f2a44', hat='beanie', hatcol='#ff8c1a', hair='#c94d1a'),
        dict(skin='#c98a5c', shirt='#ff8c1a', pants='#1f2a44', hat='beanie', hatcol='#ff8c1a', hair='#3b2414')]
KIDS_PJ = [dict(k, shirt=c, pants=c, stripes='#ffffff', hat='hair') for k, c in zip(KIDS, ('#9fc5e8', '#ffd6e0', '#c8f0c0', '#fff1a8'))]
NAMES = ['PIP', 'MO', 'RAE', 'JUN', 'OLA', 'KIT', 'BO', 'TESS']
RED = '#e8322b'




# ---------------------------------------------------------------- template helpers used below (from ep8.py)
def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


# ---------------------------------------------------------------- cast
EZRA = dict(skin='#e9b98f', shirt='#ffffff', jacket='#e8322b', pants='#1f2a44', hat='hair', hair='#3b2414')
EZRA_SOCKS = dict(EZRA, shoes='#f4f4f4')
EZRA_KID = dict(skin='#e9b98f', shirt='#ffd23f', pants='#3a6fb0', hat='cap', hatcol='#e8322b', hair='#3b2414')
GRAMPS = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#8a5a33', pants='#4a4a52', hat='hair', hair='#e9e7e3', glasses=True)
GRAMPS_PJ = dict(GRAMPS, jacket='#5a7ab0', shirt='#9fc5e8', stripes='#ffffff', pants='#9fc5e8')
JAY = dict(skin='#6e4429', shirt='#7d3cff', pants='#2b2b33', hat='cap', hatcol='#111111', hair='#111111')
MIA = dict(skin='#f2c9a8', shirt='#ffd23f', jacket='#2e7d32', pants='#5a6f8a', hat='long', hair='#c94d1a')
TEO = dict(skin='#c98a5c', shirt='#14b8a6', pants='#2b3f5c', hat='beanie', hatcol='#ff8c1a', hair='#111111')
SQUAD = [JAY, MIA, TEO]
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22',
             hair='#9a9a9a')
FUR, FUR2, SNOUT = '#9a6a3a', '#7a5028', '#e0c08a'
SCARF = '#2f8a45'
LEAF = ['#2f7a34', '#3f8f3a', '#2a6a2e', '#4a9a3c']


def bear(sc, pos, s=1.0, yaw=0.0, t=0.0, walk=0.0, look=(0, 0), sad=0.0, arms=0.0, mud=True):
    """Captain Crumbs: an old, patched teddy bear (~0.9 tall at s=1). One black button eye, the other an X stitch,
    a green scarf, a shorter left leg (he limps). walk = phase; arms 0..1 raises both arms (reaching up)."""
    lim = math.sin(walk) if walk else 0.0
    bob = abs(lim) * 0.05 + (0.03 if walk and lim < 0 else 0.0)
    tilt = 0.12 * lim if walk else 0.0
    sc.push((pos[0], pos[1] + bob * s, pos[2]), rotm(yaw, 0, tilt), s)
    for sx, ln in ((-0.13, 0.17), (0.13, 0.22)):                                    # legs (left one shorter)
        ph = walk * (1 if sx > 0 else -1)
        sc.push((sx, ln, 0), rotm(0, 0.5 * math.sin(ph) if walk else 0.0, 0), 1.0)
        sc.ell((0, -ln * 0.45, 0), (0.1, ln * 0.6, 0.1), FUR, SMOOTH)
        sc.ell((0, -ln + 0.03, -0.04), (0.1, 0.05, 0.12), FUR2, SMOOTH)            # foot pad
        sc.pop()
    sc.ell((0, 0.42, 0), (0.22, 0.24, 0.18), FUR, SMOOTH)                             # body
    sc.ell((0, 0.38, -0.14), (0.13, 0.15, 0.05), SNOUT, SMOOTH)                       # tummy
    sc.ell((0.08, 0.48, -0.16), (0.05, 0.04, 0.02), '#c0392b', SMOOTH)                # patch
    for sx in (-1, 1):                                                              # arms
        a = 0.3 + arms * 2.2 + (0.25 * math.sin(walk + sx) if walk else 0.0)
        sc.push((sx * 0.2, 0.55, 0), rotm(0, 0, -sx * a), 1.0)
        sc.ell((sx * 0.02, -0.12, 0), (0.07, 0.15, 0.07), FUR, SMOOTH)
        sc.pop()
    sc.box((0, 0.66, 0), (0.17, 0.045, 0.15), SCARF, SMOOTH, round_=0.03)              # scarf
    sc.box((0.1, 0.56, -0.13), (0.04, 0.1, 0.02), SCARF, SMOOTH, round_=0.01, R=rotm(0, 0, 0.3))
    hy = 0.86
    sc.push((0, hy, 0), rotm(look[0] * 0.5, look[1] * 0.4 + sad * 0.25, 0), 1.0)
    sc.ell((0, 0, 0), (0.2, 0.18, 0.17), FUR, SMOOTH)                                 # head
    for sx in (-1, 1):
        sc.ell((sx * 0.15, 0.15, 0.02), (0.07, 0.07, 0.04), FUR, SMOOTH)               # ears
        sc.ell((sx * 0.15, 0.15, -0.01), (0.04, 0.04, 0.02), SNOUT, SMOOTH)
    sc.ell((0, -0.05, -0.14), (0.08, 0.06, 0.05), SNOUT, SMOOTH)                      # muzzle
    sc.ell((0, -0.03, -0.19), (0.03, 0.02, 0.015), '#1c1c22', SMOOTH)                 # nose
    sc.ell((-0.07, 0.04, -0.155), (0.03, 0.03, 0.012), '#111111', SMOOTH)             # the one button eye
    sc.ell((-0.075, 0.05, -0.168), (0.008, 0.008, 0.004), '#ffffff', SMOOTH)
    for sg in (-1, 1):                                                              # X-stitch eye
        sc.box((0.07, 0.04, -0.158), (0.03, 0.005, 0.005), '#1c1c22', SMOOTH, round_=0.002, R=rotm(0, 0, sg * 0.8))
    sc.box((0, -0.1 - 0.01 * sad, -0.165), (0.03, 0.004, 0.004), '#1c1c22', SMOOTH, round_=0.002)   # stitched mouth
    sc.pop()
    sc.pop()


def bear_foot(sc, p, s=1.0, t=0.0):
    """big insert: the bear's foot pad with EZRA stitched on it by a five-year-old."""
    sc.ell(p, (0.5 * s, 0.6 * s, 0.25 * s), FUR, SMOOTH)
    sc.ell((p[0], p[1], p[2] - 0.12 * s), (0.42 * s, 0.5 * s, 0.16 * s), SNOUT, SMOOTH)
    for k in range(9):                                                              # wobbly stitch border
        a = k / 9 * 2 * math.pi
        sc.box((p[0] + 0.36 * s * math.cos(a), p[1] + 0.44 * s * math.sin(a), p[2] - 0.27 * s), (0.03 * s, 0.008 * s, 0.006 * s),
               '#c0392b', SMOOTH, round_=0.002, R=rotm(0, 0, a + 1.57))
    label(sc, (p[0], p[1] + 0.05 * s, p[2] - 0.3 * s), 'EZRA', 0.2 * s, (0.75, 0.12, 0.1))


def ballot(sc, pos, s=1.0, yaw=0.0, t=0.0, knock=0.0, hop=0.0):
    """the mayor's lost 1998 election: a ballot box on little legs. knock 0..1 leans it into the door."""
    lean = -0.25 * knock
    jy = abs(math.sin(hop)) * 0.12 if hop else 0.0
    sc.push((pos[0], pos[1] + jy * s, pos[2]), rotm(yaw, lean, 0), s)
    for sx in (-0.18, 0.18):
        sc.box((sx, 0.15, 0), (0.035, 0.15, 0.035), '#2a2a30', SMOOTH, round_=0.01)
        sc.box((sx, 0.03, -0.04), (0.06, 0.03, 0.08), '#2a2a30', SMOOTH, round_=0.01)
    sc.box((0, 0.62, 0), (0.33, 0.33, 0.28), '#f4f2ec', SMOOTH, round_=0.03)
    sc.box((0, 0.62, -0.283), (0.33, 0.06, 0.005), '#1f4fa8', SMOOTH, round_=0.0)
    sc.box((0, 0.955, 0), (0.18, 0.012, 0.03), '#2a2a30', SMOOTH, round_=0.005)       # slot
    sc.box((0, 1.0, 0.02), (0.1, 0.05, 0.004), '#ffffff', SMOOTH, round_=0.0, R=rotm(0, 0, 0.1 * math.sin(t * 3)))
    sc.pop()
    label(sc, (pos[0], pos[1] + (jy + 0.8) * s, pos[2] - 0.4 * s), 'VOTE', 0.11 * s, (0.12, 0.25, 0.6), kind='free')
    label(sc, (pos[0], pos[1] + (jy + 0.46) * s, pos[2] - 0.4 * s), '1998', 0.13 * s, (0.75, 0.12, 0.1), kind='free')


def sock(sc, p, k=0, t=0.0, s=1.0, flap=0.0):
    cols = ['#e8322b', '#ffd23f', '#3f7fe0', '#2ecc71', '#ff8fd1', '#ffffff', '#7d3cff']
    c = cols[k % len(cols)]
    sc.push(p, rotm(0.3 * math.sin(k), 0.0, 0.45 * math.sin(flap)), s)
    sc.box((0, 0.12, 0), (0.06, 0.13, 0.035), c, SMOOTH, round_=0.02)
    sc.box((0.06, -0.02, 0), (0.11, 0.05, 0.035), c, SMOOTH, round_=0.02)
    sc.box((0, 0.22, 0), (0.065, 0.025, 0.04), '#ffffff' if c != '#ffffff' else '#e8322b', SMOOTH, round_=0.01)
    sc.pop()


def sock_flock(sc, t, c0=(-6, 3.2, 1.0), v=(1.6, 0.15, 0.0), n=16, s=1.6, seed=1):
    """socks migrating in a V formation."""
    for k in range(n):
        row = (k + 1) // 2
        side = 1 if k % 2 else -1
        p = (c0[0] + v[0] * t - row * 0.45, c0[1] + v[1] * t + 0.08 * math.sin(t * 5 + k), c0[2] + side * row * 0.4)
        sock(sc, p, k + seed, t, s, flap=t * 11 + k)


def boot(sc, p, t, k=0, yaw=0.0):
    """a lost red rain boot hopping home."""
    jy = abs(math.sin(t * 7 + k)) * 0.18
    sc.push((p[0], p[1] + jy, p[2]), rotm(yaw, 0, 0.2 * math.sin(t * 7 + k)), 1.0)
    sc.box((0, 0.22, 0), (0.09, 0.2, 0.09), '#e8322b', SMOOTH, round_=0.03)
    sc.box((0, 0.05, -0.07), (0.09, 0.05, 0.15), '#e8322b', SMOOTH, round_=0.03)
    sc.box((0, 0.42, 0), (0.1, 0.03, 0.1), '#c0392b', SMOOTH, round_=0.01)
    sc.pop()


def keys_jog(sc, p, t, k=0):
    jy = abs(math.sin(t * 9 + k)) * 0.1
    sc.ell((p[0], p[1] + 0.12 + jy, p[2]), (0.06, 0.06, 0.015), '#d4af37', SMOOTH)
    sc.box((p[0] + 0.09, p[1] + 0.1 + jy, p[2]), (0.06, 0.015, 0.01), '#d4af37', SMOOTH, round_=0.004)


def ftree(sc, x, z, t, k=0, s=1.5, dark=False):
    sc.push((x, 0, z), rotm(0, 0, 0.03 * math.sin(t * 1.1 + k)), s)
    V(sc, (0, 0.55, 0), (0.26, 1.1, 0.26), '#5a3a20', 'plank')
    g = LEAF[k % 4]
    V(sc, (0, 1.55, 0), (1.2, 1.0, 1.2), g, 'fur')
    V(sc, (0.08, 2.2, -0.05), (0.75, 0.45, 0.75), g, 'fur')
    sc.pop()


def xmas_lights(sc, x0, x1, y, z, t, n=12, sag=0.12):
    cols = ['#ff4d4d', '#ffd23f', '#4dff88', '#4da6ff']
    for k in range(n):
        u = k / (n - 1)
        x = x0 + (x1 - x0) * u
        yy = y - sag * math.sin(math.pi * ((u * 3) % 1))
        on = 1.0 if (t * 2 + k) % 3 > 0.4 else 0.6
        sc.ell((x, yy, z), (0.04 * on + 0.01, 0.05, 0.04), cols[k % 4], yarn3d.EMIT)


def wreath(sc, p, s=1.0):
    for k in range(10):
        a = k / 10 * 2 * math.pi
        sc.ell((p[0] + 0.2 * s * math.cos(a), p[1] + 0.2 * s * math.sin(a), p[2]), (0.08 * s, 0.08 * s, 0.05 * s), '#2a7a34', SMOOTH)
    sc.box((p[0], p[1] - 0.2 * s, p[2] - 0.05), (0.07 * s, 0.05 * s, 0.02), '#e8322b', SMOOTH, round_=0.01)


def xmas_tree(sc, p, t, s=1.0):
    sc.push(p, None, s)
    V(sc, (0, 0.15, 0), (0.2, 0.3, 0.2), '#5a3a20', 'plank')
    for j, (w, y) in enumerate(((1.1, 0.6), (0.85, 1.1), (0.6, 1.55), (0.35, 1.95))):
        V(sc, (0, y, 0), (w, 0.5, w), '#2a7a34', 'fur')
        for k in range(5):
            a = k / 5 * 2 * math.pi + j
            sc.ell((w / 2 * math.cos(a), y - 0.1, w / 2 * math.sin(a) - 0.02), (0.045, 0.045, 0.045),
                   ['#ff4d4d', '#ffd23f', '#4da6ff', '#ff8fd1'][(k + j) % 4], yarn3d.EMIT)
    sc.ell((0, 2.3, 0), (0.1, 0.1, 0.05), '#ffd23f', yarn3d.EMIT)
    sc.pop()


# ---------------------------------------------------------------- sets
def dusk_street(sc, t, seed, people=True, lights=1.0):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=True, kids=False, benches=True)
    house_lights(sc, seed, lights)
    if people:
        crowd(sc, t, seed + 1, n=14, xr=(-8, 8), pets=0.6, near=1.0, far=6.5)


def night_street(sc, t, seed, people=0, lamps=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=False, kids=False, benches=True)
    house_lights(sc, seed, 1.0)
    if lamps:
        lamp_glows(sc, t)
    if people:
        crowd(sc, t, seed + 1, n=people, xr=(-8, 8), pets=0.4, near=3.0, far=6.0, walking=False, mood='shock')


def town_hall_ext(sc, t, knock=0.0, mayor_peek=0.0, crowd_on=False):
    island(sc, '#2f7a2a')
    V(sc, (0, 0.01, -2.5), (34, 0.02, 3.0), '#9a9aa0', 'tiles')                     # plaza
    wall = '#e8e0cc'
    V(sc, (0, 2.2, 2.6), (12, 4.4, 0.4), wall, 'brick', '#d8cfb8')                    # facade
    V(sc, (0, 4.6, 2.5), (12.4, 0.4, 0.6), '#c9bfa6', 'clean')
    for k in range(3):                                                              # steps
        V(sc, (0, 0.1 + 0.2 * k, 1.6 + 0.3 * k), (5.0 - 0.4 * k, 0.2, 0.6), '#cfc8bb', 'clean')
    for x in (-3.4, -1.6, 1.6, 3.4):                                                # columns
        V(sc, (x, 2.3, 2.1), (0.42, 3.8, 0.42), '#f4f1ea', 'ribs')
    V(sc, (0, 1.75, 2.38), (1.6, 2.3, 0.05), '#5a3a20', 'plank')                       # big double door
    V(sc, (0, 1.75, 2.35), (0.04, 2.3, 0.02), '#3a2410')
    for sx in (-0.15, 0.15):
        V(sc, (sx, 1.7, 2.33), (0.06, 0.06, 0.03), '#f4c430', 'metal')
    signboard(sc, (0, 3.65, 2.36), 1.5, 0.3, '#2f3a5a', 'TOWN HALL', (1, 0.95, 0.8), 0.36)
    for x in (-2.5, 2.5):                                                           # upstairs windows
        V(sc, (x, 3.3, 2.38), (0.9, 0.8, 0.04), '#f4f2ec')
        V(sc, (x, 3.3, 2.36), (0.76, 0.66, 0.02), '#ffd77a', glow=True)
    if mayor_peek > 0:                                                              # the mayor peeking through the curtain
        noob(sc, (2.5, 1.85, 2.1), 0.62, 0.0, mood='shock', look=(-0.5, -0.3), arm=0.1, **MAYOR)
        V(sc, (2.5, 2.75, 2.15), (1.0, 0.45, 0.3), '#c9bfa6', 'clean')                 # window ledge
    for sx in (-1, 1):
        V(sc, (2.5 + sx * 0.3, 3.3, 2.33), (0.18, 0.66, 0.02), '#c94d4d', 'ribs')
    for x in (-4.8, 4.8):
        street_lamp(sc, x, 0.6)
        glow(sc, (x, 2.8, 0.6), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, int(x)))
    ballot(sc, (0.0, 0.6, 1.55), 1.0, 0.0, t, knock)
    vc.cat(sc, (-2.6, 0.0, 0.6), 0.6, 0.5, fur='#555555', t=t, look=(0.6, 0.1))
    owl(sc, (3.4, 4.25, 1.8), 0.5, t, 1)
    if crowd_on:
        for k, x in enumerate((-5.6, 5.8)):
            noob(sc, (x, 0.0, -0.6), 0.8, 0.5 if x < 0 else -0.5, mood='flat', look=(-x * 0.1, 0.2),
                 **rperson(np.random.default_rng(70 + k)))


def camp(sc, t):
    island(sc, '#3f8f3a')
    V(sc, (0, 0.012, -1.0), (1.4, 0.02, 9.0), '#9a7a58', 'clean')
    rng = np.random.default_rng(3)
    for row, z in enumerate((2.6, 4.2, 6.0, 8.0)):
        for x in np.arange(-11, 11.1, 2.2):
            xx = x + rng.uniform(-0.5, 0.5) + (row % 2)
            if abs(xx) < 1.8 and z < 3:
                continue
            ftree(sc, xx, z + rng.uniform(-0.3, 0.3), t, int(abs(xx) * 3) + row, rng.uniform(1.3, 1.8))
    for sx in (-1, 1):                                                              # tent
        V(sc, (2.3 + sx * 0.45, 0.6, 1.6), (0.12, 1.4, 1.6), '#ff8c1a', 'clean', R=rotm(0, 0, sx * 0.62))
    V(sc, (2.3, 0.4, 0.82), (0.4, 0.8, 0.02), '#5a3a20')
    V(sc, (-1.2, 0.18, 0.4), (1.3, 0.3, 0.32), '#7a5232', 'plank')                     # log
    for k in range(3):                                                              # campfire
        V(sc, (0.6, 0.06, -0.3), (0.6, 0.08, 0.1), '#5a3a20', 'plank', R=rotm(k * 1.05, 0, 0))
    sc.ell((0.6, 0.25 + 0.03 * math.sin(t * 9), -0.3), (0.12, 0.2, 0.12), '#ff8c1a', yarn3d.EMIT)
    sc.ell((0.6, 0.22, -0.3), (0.07, 0.12, 0.07), '#ffe066', yarn3d.EMIT)
    vc.bird(sc, (-3.0, 2.6, 2.2), 0.5, 0.4, t=t)
    vc.bunny(sc, (-3.0, 0.0, 1.3), 0.5, 0.6, t=t)


def woods_night(sc, t, path=True):
    island(sc, '#2a5e26')
    if path:
        V(sc, (0, 0.012, 0.0), (1.2, 0.02, 14.0), '#6a5640', 'clean')
    rng = np.random.default_rng(12)
    for row, z in enumerate((-2.5, -0.8, 1.0, 2.8, 4.6, 6.4, 8.2)):
        for x in np.arange(-12, 12.1, 2.0):
            xx = x + rng.uniform(-0.5, 0.5) + (row % 2) * 0.9
            zz = z + rng.uniform(-0.3, 0.3)
            if abs(xx) < 1.6:
                continue
            ftree(sc, xx, zz, t, int(abs(xx) * 3) + row, rng.uniform(1.4, 2.0))
    for k, (x, y, z) in enumerate(((-2.4, 3.4, 0.4), (2.6, 3.7, 2.4), (-3.3, 3.2, 4.6))):
        owl(sc, (x, y, z - 0.7), 0.5, t, k)
    for k in range(8):                                                              # fireflies
        a = rng.uniform(0, 6.28)
        p = (rng.uniform(-3, 3) + 0.2 * math.sin(t * 1.3 + k), rng.uniform(0.6, 2.2) + 0.15 * math.sin(t * 2 + a),
             rng.uniform(-1.0, 4.0))
        if (t * 0.7 + k * 0.29) % 1.0 < 0.6:
            sc.ell(p, (0.025, 0.025, 0.025), '#e8ff8a', yarn3d.EMIT)


def bridge_set(sc, t):
    island(sc, '#2a5e26')
    V(sc, (0, 0.005, 0.5), (34, 0.01, 2.2), '#2a4a7a', 'clean')                      # the creek (dark water)
    for k in range(6):
        V(sc, (-8 + 3.3 * k + (t * 0.4) % 3.3, 0.012, 0.3 + 0.4 * (k % 3)), (0.6, 0.004, 0.04), '#8fb0e0', 'clean')
    V(sc, (0, 0.25, 0.5), (1.6, 0.12, 2.8), '#8a6a4a', 'plank')                        # bridge deck
    for sx in (-0.8, 0.8):
        V(sc, (sx, 0.7, 0.5), (0.08, 0.08, 2.8), '#6b4e34', 'plank')                    # rails
        for z in (-0.8, 0.5, 1.8):
            V(sc, (sx, 0.48, z), (0.1, 0.5, 0.1), '#6b4e34', 'plank')
    V(sc, (0, 0.012, -3.0), (1.2, 0.02, 4.0), '#6a5640', 'clean')
    V(sc, (0, 0.012, 4.0), (1.2, 0.02, 4.0), '#6a5640', 'clean')
    street_lamp(sc, 1.5, -1.2)
    glow(sc, (1.5, 2.8, -1.2), 0.7, (1.0, 0.85, 0.5), 0.35 * flick(t, 3))
    rng = np.random.default_rng(5)
    for row, z in enumerate((3.4, 5.2, 7.0)):
        for x in np.arange(-12, 12.1, 2.2):
            xx = x + rng.uniform(-0.5, 0.5)
            if abs(xx) < 1.5:
                continue
            ftree(sc, xx, z, t, int(abs(xx) * 3) + row, rng.uniform(1.4, 1.9))
    for k, x in enumerate((-10.0, -5.6, 5.4, 9.8)):
        vhouse(sc, x, 10.0, k + 2, porch=False)


def hall_set(sc, t, door_op=0.0, outside='street', bear_out=False, wall='#cfe0d0', front=False):
    """the hallway inside our house, front door in the back wall (z = 3). Behind it: the porch at night in the fog."""
    sc.box((0, -0.05, 0), (4.4, 0.05, 6.0), '#8a6a4a', SMOOTH, round_=0.0)
    for x0, x1, y0, y1 in [(-3.4, -0.8, 0, 4.4), (0.8, 3.4, 0, 4.4), (-0.8, 0.8, 2.75, 4.4)]:
        sc.box(((x0 + x1) / 2, (y0 + y1) / 2, 3.0), ((x1 - x0) / 2, (y1 - y0) / 2, 0.1), wall, SMOOTH, round_=0.0)
    for sx in (-1, 1):
        sc.box((3.4 * sx, 2.2, 0), (0.1, 2.2, 3.0), wall, SMOOTH, round_=0.0)
    for sx in (-0.85, 0.85):
        V(sc, (sx, 1.38, 2.9), (0.14, 2.76, 0.26), '#f7f4ea')
    V(sc, (0, 2.82, 2.9), (1.84, 0.16, 0.28), '#f7f4ea')
    # the door (hinge on the left, swings into the hall)
    sc.push((-0.75, 0, 2.86), rotm(-door_op, 0, 0), 1.0)
    sc.box((0.75, 1.37, 0), (0.74, 1.36, 0.05), '#2f5a7a', SMOOTH, round_=0.02)
    sc.box((0.75, 2.05, -0.06), (0.4, 0.35, 0.01), '#16213e', SMOOTH, round_=0.01)     # little window in the door
    sc.ell((1.35, 1.25, -0.08), (0.06, 0.06, 0.06), '#f4c430', SMOOTH)
    sc.ell((1.35, 1.45, -0.08), (0.05, 0.05, 0.05), '#b0b0b8', SMOOTH)                 # the deadbolt
    sc.pop()
    # outside: porch, fog, the street lamp
    V(sc, (0, 0.05, 4.2), (6, 0.1, 2.4), '#8a8a80', 'plank')
    V(sc, (0, 1.8, 9.0), (30, 3.6, 0.1), '#16213e', 'clean')
    street_lamp(sc, 1.6, 6.0)
    glow(sc, (1.6, 2.8, 6.0), 0.8, (1.0, 0.85, 0.5), 0.35 * flick(t, 2))
    for k, x in enumerate((-3.0, 3.5)):
        ftree(sc, x, 7.5, t, k, 1.6)
    if bear_out:
        bear(sc, (0.0, 0.1, 3.6), 1.0, 0.0, t, look=(0, 0.35))
    # hallway stuff: coat hooks, shoes, a family photo, a cat
    for k, x in enumerate((-2.4, -2.0, -1.6)):
        V(sc, (x, 2.0, 2.88), (0.06, 0.06, 0.12), '#5a3a20')
        V(sc, (x, 1.6, 2.83), (0.28, 0.7, 0.12), ['#e8322b', '#3a6fb0', '#2e7d32'][k], 'fur')
    V(sc, (2.2, 2.0, 2.88), (0.8, 0.6, 0.04), '#d4af37', 'metal')
    V(sc, (2.2, 2.0, 2.86), (0.66, 0.46, 0.02), '#8fc3e6')
    V(sc, (2.2, 1.9, 2.85), (0.66, 0.2, 0.01), '#57b04a')
    wreath(sc, (2.2, 2.65, 2.85), 0.7)
    vc.cat(sc, (2.0, 0.0, 1.6), 0.6, -0.5, fur='#ff9a3c', t=t, look=(-0.5, 0.2))
    xmas_lights(sc, -3.3, 3.3, 4.2, 2.86, t, 16)
    if front:                                                                       # the hall's other end (reverse shots)
        sc.box((0, 2.2, -1.8), (3.4, 2.2, 0.1), wall, SMOOTH, round_=0.0)
        sc.box((0, 4.45, 0.6), (3.5, 0.05, 2.6), '#e8e4dc', SMOOTH, round_=0.0)
        for k in range(6):                                                          # stairs going up on the left
            V(sc, (-2.2, 0.15 + 0.3 * k, -1.5 + 0.0 * k), (1.4, 0.3, 0.5 + 0.0 * k), '#8a5a33', 'plank')
        V(sc, (-2.2, 1.0, -1.25), (1.4, 2.0, 0.05), '#8a5a33', 'plank')
        V(sc, (1.2, 2.0, -1.68), (0.9, 0.7, 0.04), '#d4af37', 'metal')
        V(sc, (1.2, 2.0, -1.66), (0.76, 0.56, 0.02), '#f4c8a0')
        V(sc, (2.5, 2.9, -1.66), (0.2, 0.28, 0.12), '#fff1c0', glow=True)
        glow(sc, (2.5, 2.9, -1.5), 0.6, (1.0, 0.85, 0.5), 0.25)
        xmas_lights(sc, -3.3, 3.3, 4.1, -1.66, t, 16)


def living_set(sc, t):
    room(sc, '#7a4a52', '#8a6a4a')
    V(sc, (0.0, 0.3, 1.9), (3.6, 0.6, 0.9), '#2f5a7a', 'fur')                         # couch
    V(sc, (0.0, 0.85, 2.3), (3.6, 0.7, 0.3), '#2f5a7a', 'fur')
    for sx in (-1.9, 1.9):
        V(sc, (sx, 0.55, 1.9), (0.3, 0.5, 0.9), '#284e6a', 'fur')
    xmas_tree(sc, (-2.7, 0.0, 2.2), t, 1.1)
    for k, (x, c) in enumerate(((-2.2, '#e8322b'), (-2.9, '#ffd23f'), (-2.5, '#3f7fe0'))):    # presents
        V(sc, (x, 0.18, 1.5 + 0.2 * k), (0.34, 0.34, 0.34), c, 'clean')
        V(sc, (x, 0.18, 1.5 + 0.2 * k - 0.172), (0.06, 0.34, 0.01), '#ffffff')
    V(sc, (2.6, 1.9, 2.88), (1.0, 0.8, 0.06), '#f4f2ec')                               # window
    V(sc, (2.6, 1.9, 2.84), (0.84, 0.64, 0.02), '#16213e', 'clean')
    xmas_lights(sc, -3.3, 3.3, 3.9, 2.86, t, 16)
    sc.ell((0.4, 0.03, 0.6), (1.4, 0.02, 0.8), '#c94d4d', SMOOTH)                      # rug
    V(sc, (0.4, 0.25, 0.4), (1.2, 0.08, 0.5), '#8a5a33', 'plank')                        # coffee table
    for x in (-0.1, 0.9):
        V(sc, (x, 0.12, 0.4), (0.08, 0.22, 0.4), '#8a5a33')
    V(sc, (0.6, 0.38, 0.4), (0.4, 0.15, 0.3), '#f4f1ea')                                 # pizza box
    vc.dog(sc, (1.8, 0.0, 0.6), 0.6, -0.6, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, look=(-0.4, 0.2))
    glow(sc, (-2.7, 1.4, 2.0), 0.9, (1.0, 0.8, 0.5), 0.22)


def porch_ext(sc, t, door_op=0.0, lit=1.0, fog_people=True):
    """the front of our house at night from the street: porch light, wreath, string lights, steps, fog."""
    island(sc, '#2f7a2a')
    V(sc, (0, 0.01, -3.4), (34, 0.02, 2.6), '#4e515a', 'clean')                        # road
    V(sc, (0, 0.06, -1.6), (34, 0.12, 1.0), '#cdc7bc', 'clean')                        # sidewalk
    wall = '#cdb8e0'
    for x0, x1, y0, y1 in [(-5, -0.8, 0.4, 4.2), (0.8, 5, 0.4, 4.2), (-0.8, 0.8, 3.15, 4.2)]:
        V(sc, ((x0 + x1) / 2, (y0 + y1) / 2, 2.4), (x1 - x0, y1 - y0, 0.14), wall, 'plank')
    V(sc, (0, 1.8, 3.4), (1.6, 2.8, 0.1), '#7a4a52')                                     # hall seen through the door
    V(sc, (0, 0.2, 1.4), (4.0, 0.4, 2.2), '#d8d2c6', 'plank')                           # porch
    for k in range(2):
        V(sc, (0, 0.1 + 0.13 * k, 0.15 - 0.2 * k), (1.8, 0.13, 0.35), '#cfc8bb', 'clean')
    V(sc, (0, 4.3, 1.8), (10.4, 0.16, 1.6), '#5a4a6a', 'tiles')                          # porch roof
    for sx in (-1.8, 1.8):
        V(sc, (sx, 2.35, 0.45), (0.14, 3.9, 0.14), '#f4f2ec')
    for sx in (-0.85, 0.85):
        V(sc, (sx, 1.78, 2.3), (0.14, 2.76, 0.26), '#f7f4ea')
    V(sc, (0, 3.2, 2.3), (1.84, 0.16, 0.28), '#f7f4ea')
    sc.push((-0.75, 0.4, 2.26), rotm(door_op, 0, 0), 1.0)
    sc.box((0.75, 1.37, 0), (0.74, 1.36, 0.05), '#2f5a7a', SMOOTH, round_=0.02)
    wreath(sc, (0.75, 2.05, -0.08), 1.0)
    sc.ell((1.35, 1.25, -0.08), (0.06, 0.06, 0.06), '#f4c430', SMOOTH)
    sc.pop()
    for wx in (-3.0, 3.0):                                                          # lit windows
        V(sc, (wx, 2.1, 2.32), (1.3, 1.1, 0.04), '#f4f2ec')
        V(sc, (wx, 2.1, 2.3), (1.1, 0.9, 0.02), '#ffd77a', glow=True)
        V(sc, (wx, 2.1, 2.28), (0.05, 0.9, 0.01), '#f4f2ec')
    xmas_lights(sc, -4.8, 4.8, 4.1, 0.95, t, 20)
    if lit > 0:
        V(sc, (1.15, 2.9, 2.2), (0.16, 0.22, 0.12), '#fff1c0', glow=True)
        glow(sc, (1.15, 2.9, 2.1), 0.8, (1.0, 0.85, 0.5), 0.3 * lit * flick(t, 1))
    for sx in (-3.4, 3.4):
        V(sc, (sx, 0.55, 0.0), (1.0, 0.7, 0.6), '#2f6a2e', 'fur')                       # bushes
    mailbox(sc, -2.4, -1.4)
    street_lamp(sc, 3.6, -2.0)
    glow(sc, (3.6, 2.8, -2.0), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, 4))
    for k, x in enumerate((-9.5, 9.5)):
        vhouse(sc, x, 3.6, k + 5)
    vc.cat(sc, (-3.4, 0.9, 0.0), 0.55, 0.4, fur='#555555', t=t, look=(0.6, 0.2))


def table_set(sc, t):
    """Christmas morning: the kitchen table, bright."""
    room(sc, '#f6e7b0', '#cfb08a')
    V(sc, (0, 0.55, 1.3), (3.4, 0.08, 1.2), '#8a5a33', 'plank')                          # table
    V(sc, (0, 0.6, 1.3), (3.2, 0.02, 1.0), '#e8322b', 'stripe', '#ffffff')
    for x in (-1.5, 1.5):
        V(sc, (x, 0.27, 1.3), (0.1, 0.5, 0.9), '#6b4426')
    for k, x in enumerate((-1.0, 0.0, 1.0)):                                            # plates
        sc.cyl((x, 0.64, 0.95), 0.2, 0.012, '#ffffff', SMOOTH, round_=0.005)
    V(sc, (0.0, 0.72, 0.95), (0.28, 0.14, 0.2), '#c47a3a', 'plain')                      # leftovers
    V(sc, (0.0, 0.81, 0.95), (0.22, 0.05, 0.14), '#f4e2b0', 'plain')
    V(sc, (1.6, 2.0, 2.88), (1.4, 1.2, 0.06), '#f4f2ec')                                 # window, snowy morning
    V(sc, (1.6, 2.0, 2.84), (1.2, 1.0, 0.02), '#cfe8ff', 'clean')
    xmas_tree(sc, (-2.7, 0.0, 2.3), t, 0.9)
    wreath(sc, (-0.6, 2.4, 2.88), 0.8)
    vc.dog(sc, (2.3, 0.0, 0.5), 0.6, -0.6, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, look=(-0.6, 0.3))


def chair(sc, x, z, yaw=0.0):
    sc.push((x, 0, z), rotm(yaw, 0, 0), 1.0)
    V(sc, (0, 0.45, 0), (0.55, 0.07, 0.55), '#8a5a33', 'plank')
    V(sc, (0, 0.85, 0.26), (0.55, 0.8, 0.07), '#8a5a33', 'plank')
    for sx in (-0.22, 0.22):
        for sz in (-0.22, 0.22):
            V(sc, (sx, 0.22, sz), (0.06, 0.44, 0.06), '#6b4426')
    sc.pop()


# ---------------------------------------------------------------- shot plan
KIND, FOG, DIST = {}, {}, {}
for _k in [(0, 0), (0, 1), (1, 0)]:
    KIND[_k] = 'dusk'
for _k in [(2, 0), (2, 1), (8, 0), (10, 0), (11, 1), (13, 0), (14, 0)]:
    KIND[_k] = 'night'
for _k in [(5, 0), (5, 1), (6, 0), (8, 1), (10, 1), (11, 0), (12, 0), (12, 1)]:
    KIND[_k] = 'dark'
for _k in [(6, 1), (7, 0), (7, 1), (9, 0), (9, 1), (14, 1)]:
    KIND[_k] = 'cozy'
KIND[(4, 0)] = KIND[(4, 1)] = 'dream'
FOG.update({(5, 0): 0.7, (5, 1): 0.6, (6, 0): 0.55, (8, 0): 0.45, (8, 1): 0.6, (10, 1): 0.6, (11, 1): 0.3,
            (12, 0): 0.65, (12, 1): 0.5, (13, 0): 0.4, (14, 0): 0.45, (2, 0): 0.25, (2, 1): 0.2, (10, 0): 0.3})
DIST.update({(0, 0): 1.0, (1, 0): 1.2, (8, 1): 1.0, (11, 1): 1.0, (16, 0): 1.0, (5, 0): 1.1, (5, 1): 1.1, (8, 0): 1.0, (12, 1): 1.2,
             (7, 0): 1.25, (7, 1): 1.3, (9, 0): 1.0, (9, 1): 1.4, (11, 0): 1.2, (13, 1): 1.3, (14, 1): 1.4, (6, 1): 1.1,
             (10, 1): 1.15, (2, 1): 1.2, (14, 0): 1.3, (10, 0): 1.4})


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
        # ---------------- 0-2: the rule and the town
        if i == 0 and part == 0:            # island at dusk -> our street: a lost boot hopping home
            dusk_street(sc, t, 0)
            boot(sc, (-0.6 + 0.5 * u, 0.12, -1.9), t, 0, -1.2)
            boot(sc, (-0.25 + 0.5 * u, 0.12, -1.95), t, 1, -1.2)
            noob(sc, (1.4, 0.12, -1.9), 0.95, -0.5, mood='shock', look=(-0.6, -0.3), pose='point', **rperson(np.random.default_rng(9)))
            vc.dog(sc, (-1.6, 0.12, -2.1), 0.7, 0.8, fur='#c98a4b', t=t, look=(0.7, -0.3))
            return (sc,) + zoom_in(t, dur, (0.2, 1.8, -6.6), (0.2, 1.0, -1.9))
        if i == 0 and part == 1:            # it walks home: boots hop up to their owner, who cheers; keys jog by
            dusk_street(sc, t, 2)
            boot(sc, (-0.9 + 0.4 * u, 0.12, -1.9), t, 0, -1.4)
            boot(sc, (-0.6 + 0.4 * u, 0.12, -1.95), t, 1, -1.4)
            noob(sc, (0.9, 0.12, -1.8), 0.95, -0.4, mood='smile', look=(-0.5, -0.3), pose='cheer', talk=0.3,
                 shoes='#f4f4f4', **{k: v for k, v in rperson(np.random.default_rng(11)).items()})
            for k in range(3):
                keys_jog(sc, (-2.4 + 1.2 * u + 0.35 * k, 0.12, -1.6), t, k)
            label(sc, (0.9, 2.75, -1.8), 'welcome back', 0.15, kind='bubble')
            return (sc,) + cam((0.3, 1.8, -5.2), (0.3, 1.4, -1.9), t, dur, 0.18, 0.006, 48)
        if i == 1:                          # socks migrate in flocks over the street
            dusk_street(sc, t, 4)
            sock_flock(sc, t, c0=(-3.2, 2.5, -0.6), v=(2.0, 0.25, 0.0), n=18, s=2.6)
            rng = np.random.default_rng(5)
            for k, x in enumerate((-1.4, 1.2)):
                noob(sc, (x, 0.12, -1.9), 0.92, 0.3 * (1 if x < 0 else -1), mood='smile', look=(0.3, 0.7),
                     pose='point' if k == 0 else None, arm=0.1, **rperson(rng))
            return (sc,) + swoop((-1.0, 1.2, -6.0), (0.8, 1.4, -6.2), (-0.5, 2.4, 0.0), (0.8, 2.8, 0.0), t, dur, 52)
        if i == 2 and part == 0:            # the mayor's lost election knocking at town hall
            k = abs(math.sin(t * 7)) if (t % 1.2) < 0.6 else 0.0
            town_hall_ext(sc, t, knock=k, crowd_on=True)
            label(sc, (0, 1.6, 1.4), 'knock knock', 0.13, kind='bubble') if t > 0.6 else None
            return (sc,) + cam((-1.6, 1.6, -3.4), (0.0, 1.1, 1.6), t, dur, 0.2, 0.005, 46)
        if i == 2 and part == 1:            # he doesn't open: the mayor peeks from upstairs, ducks
            k = abs(math.sin(t * 7)) if (t % 1.2) < 0.6 else 0.0
            town_hall_ext(sc, t, knock=k, mayor_peek=1.0)
            return (sc,) + cam((1.6, 3.0, -1.6), (2.4, 2.9, 2.5), t, dur, 0.15, 0.004, 44)
        # ---------------- 3-4: Ezra
        if i == 3 and part == 0:            # Gramps holds up the knitted EZRA sweater; Ezra, with the squad, denies it
            suburb(sc, t, 6); town_life(sc, t, 6, cars=True, kids=True)
            crowd(sc, t, 7, n=12, xr=(-8, 8), pets=0.6, near=1.0, far=6.5)
            a = noob(sc, (-1.2, 0.12, -1.9), 0.95, 0.5, mood='smile', look=(0.6, 0.0), arm=1.4, arm2=1.4, hold=0.6,
                     talk=speak(t), **GRAMPS)
            V(sc, (-0.75, 1.55, -2.25), (0.7, 0.6, 0.05), '#2e7d32', 'stripe', '#e8322b')       # the sweater
            label(sc, (-0.75, 1.6, -2.29), 'EZRA', 0.16, (1, 1, 1), kind='free')
            noob(sc, (0.6, 0.12, -1.9), 0.95, -0.4, mood='flat', look=(-0.6, 0.1), pose='shrug' if t > 0.8 else None,
                 arm=0.1, **EZRA)
            noob(sc, (1.7, 0.12, -1.6), 0.9, -0.5, mood='smug', look=(-0.6, 0.1), arm=0.1, **JAY)
            return (sc,) + cam((-0.2, 1.7, -6.0), (-0.1, 1.5, -1.9), t, dur, 0.15, 0.006, 48)
        if i == 3 and part == 1:            # "Not mine." Plus aura: Ezra cool, the squad cheers
            suburb(sc, t, 6); town_life(sc, t, 6, cars=True, kids=True)
            crowd(sc, t, 8, n=10, xr=(-8, 8), pets=0.6, near=3.0, far=6.5)
            a = noob(sc, (0.0, 0.12, -1.9), 1.0, 0.0, mood='smug', look=(0, 0.1), lid=0.35, arm=0.1, arm2=0.1, **EZRA)
            for k, (x, p) in enumerate(((-1.6, JAY), (1.6, MIA))):
                noob(sc, (x, 0.12, -1.6), 0.9, 0.4 * (1 if x < 0 else -1), mood='smile', pose='cheer', look=(-x * 0.3, 0.2), **p)
            label(sc, (0.0, 2.85, -1.9), 'not mine.', 0.16, kind='bubble')
            aura_glow(sc, (0.0, 1.4, -1.9), t, 0.8, 10)
            return (sc,) + cam((0.0, 1.4, -5.0), (0.0, 1.5, -1.9), t, dur, 0.2, 0.004, 46)
        if i == 4 and part == 0:            # flashback: camping, age 13 (well... smaller), Captain Crumbs on the log
            camp(sc, t)
            bear(sc, (-1.2, 0.33, 0.4), 0.9, 0.0, t, look=(0.4, 0.1))
            noob(sc, (0.2, 0.0, -0.2), 0.8, -0.6, mood='smile', look=(-0.6, -0.3), arm=0.1, arm2=0.3, **EZRA_KID)
            return (sc,) + cam((-0.3, 1.4, -3.6), (-0.4, 0.8, 0.2), t, dur, 0.2, 0.005, 48)
        if i == 4 and part == 1:            # he walks off without it. Big W.
            camp(sc, t)
            bear(sc, (-1.2, 0.33, 0.4), 0.9, 0.0, t, look=(0.6, 0.0), sad=0.6)
            ex = 0.4 + 0.9 * u
            noob(sc, (ex, 0.0, -0.5), 0.8, -1.2, mood='smile', walk=t * 8, swing=1.0, pose='cheer' if u > 0.4 else None,
                 look=(0.3, 0.2), **EZRA_KID)
            return (sc,) + swoop((-1.5, 1.2, -3.4), (0.4, 1.4, -4.0), (-0.8, 0.8, 0.3), (0.5, 0.9, 0.0), t, dur, 48)
        # ---------------- 5-6: something walks out of the woods
        if i == 5 and part == 0:            # night woods, fog, owl eyes; a small shape far down the path
            woods_night(sc, t)
            bear(sc, (0.0, 0.0, 6.5 - 0.8 * u), 0.9, 0.0, t, walk=t * 6)
            return (sc,) + cam((0.4, 1.5, -4.0), (0.0, 1.0, 4.0), t, dur, 0.25, 0.004, 44)
        if i == 5 and part == 1:            # limping closer: low angle on the bear
            woods_night(sc, t)
            bz = 1.6 - 0.6 * u
            bear(sc, (0.0, 0.0, bz), 1.0, 0.0, t, walk=t * 6, look=(0, 0.2))
            return (sc,) + cam((0.5, 0.75, bz - 2.6), (0.0, 0.7, bz), t, dur, 0.15, 0.004, 44)
        if i == 6 and part == 0:            # each night closer: crossing the bridge; two neighbors with flashlights
            bridge_set(sc, t)
            bz = 1.6 - 1.0 * u
            bear(sc, (0.0, 0.31, bz), 0.9, 0.0, t, walk=t * 6, look=(0.3, 0.1))
            for k, (x, z) in enumerate(((-2.2, -1.3), (2.4, -1.6))):
                a = noob(sc, (x, 0.0, z), 0.85, 0.9 if x < 0 else -0.9, mood='shock', look=(-x * 0.3, 0.1), arm=0.1, arm2=1.2,
                         hold=0.8, **rperson(np.random.default_rng(40 + k)))
                flashlight(sc, a['hand1'], (0.0, 0.7, bz), on=1.0, a=0.22, r1=0.5)
            label(sc, (-2.2, 2.6, -1.3), 'did you see that?', 0.13, kind='bubble')
            return (sc,) + cam((0.6, 1.6, -4.6), (0.0, 0.8, 0.6), t, dur, 0.2, 0.004, 48)
        if i == 6 and part == 1:            # Chat, I locked the door. (the bear in the door window, under the lamp)
            hall_set(sc, t)
            a = noob(sc, (-0.2, 0.0, 2.35), 0.95, 0.7, mood='shock', look=(-0.4, 0.0), arm=0.1, arm2=2.0,
                     hold=0.9, **GRAMPS_PJ)
            return (sc,) + cam((0.9, 1.8, -0.9), (-0.1, 1.7, 2.4), t, dur, 0.2, 0.004, 46)
        # ---------------- 7-9: Christmas Eve, three knocks
        if i == 7 and part == 0:            # the squad on the couch, phones, pizza, tree
            living_set(sc, t)
            for k, (x, p) in enumerate(((-1.1, JAY), (0.0, EZRA), (1.1, MIA))):
                a = noob(sc, (x, 0.0, 1.85), 0.9, 0.0, sit=True, mood='smile' if k != 1 else 'smug', arm=0.1, arm2=1.1,
                         hold=0.8, look=(0, -0.4), lid=0.2, **p)
                h = a['hand1']
                phone(sc, (h[0], h[1] + 0.1, h[2] - 0.1), 0.0, 1.2, 0.9)
            noob(sc, (2.6, 0.0, 1.0), 0.9, -0.9, mood='smile', pose='dance', look=(-0.6, 0.1), **TEO)
            return (sc,) + cam((0.3, 1.7, -2.6), (0.0, 1.2, 1.8), t, dur, 0.15, 0.005, 50)
        if i == 7 and part == 1:            # three knocks: everyone freezes and turns
            living_set(sc, t)
            for k, (x, p) in enumerate(((-1.1, JAY), (0.0, EZRA), (1.1, MIA))):
                noob(sc, (x, 0.0, 1.85), 0.9, -0.7, sit=True, mood='shock', arm=0.1, arm2=0.2, look=(-0.8, 0.1), **p)
            noob(sc, (2.6, 0.0, 1.0), 0.9, -1.2, mood='shock', look=(-0.7, 0.1), arm=0.1, **TEO)
            return (sc,) + cam((0.0, 1.4, -1.6), (-0.1, 1.3, 1.8), t, dur, 0.3, 0.003, 46)
        if i == 8 and part == 0:            # Fog. One button eye. The door swings open (from inside, low)
            hall_set(sc, t, door_op=1.3 * ease(u * 1.6), bear_out=True)
            return (sc,) + cam((0.3, 1.3, -0.2), (0.0, 0.9, 3.6), t, dur, 0.2, 0.003, 44)
        if i == 8 and part == 1:            # Captain Crumbs, close: one eye, scarf, mud
            hall_set(sc, t, door_op=1.3, bear_out=True)
            return (sc,) + cam((0.15, 0.95, 1.9), (0.0, 0.85, 3.6), t, dur, 0.25, 0.002, 40)
        if i == 9 and part == 0:            # the bear's view through the open door: the squad in the hall, "chopped."
            hall_set(sc, t, door_op=1.6, front=True)
            for k, (x, p) in enumerate(((-1.0, JAY), (0.0, MIA), (1.0, TEO))):
                noob(sc, (x, 0.0, 0.9 + 0.25 * (k % 2)), 0.88, math.pi - 0.25 * x, mood='smug' if k == 0 else 'shock',
                     look=(0, -0.4), talk=speak(t) if k == 0 else 0.0, arm=0.1, pose='point' if k == 0 else None, **p)
            label(sc, (-1.0, 2.6, 0.9), 'chopped.', 0.15, kind='bubble')
            return (sc,) + cam((0.15, 1.0, 5.2), (0.0, 1.45, 0.9), t, dur, 0.12, 0.004, 56)
        if i == 9 and part == 1:            # Ezra, arms crossed: "Not mine."
            hall_set(sc, t, door_op=1.3, front=True)
            noob(sc, (0.0, 0.0, 2.0), 1.0, math.pi, mood='smug', lid=0.3, look=(0.3, -0.2), pose='shrug',
                 talk=speak(t), **EZRA)
            noob(sc, (-1.4, 0.0, 1.4), 0.9, math.pi + 0.4, mood='flat', look=(0.4, -0.1), arm=0.1, **JAY)
            return (sc,) + cam((0.3, 1.9, 4.6), (0.0, 1.9, 2.0), t, dur, 0.2, 0.004, 46)
        # ---------------- 10-12: the turn and the choice
        if i == 10 and part == 0:           # meanwhile: the mayor's election, still knocking (unclaimed never stop)
            k = abs(math.sin(t * 7)) if (t % 1.2) < 0.6 else 0.0
            town_hall_ext(sc, t, knock=k)
            return (sc,) + cam((0.8, 1.2, -1.0), (0.0, 1.0, 1.6), t, dur, 0.2, 0.004, 44)
        if i == 10 and part == 1:           # the bear turns and limps down the porch steps into the fog
            porch_ext(sc, t, door_op=1.2)
            bz = 1.4 - 1.8 * u
            bear(sc, (0.3, 0.42 if bz > 0.35 else 0.12, bz), 0.95, math.pi * min(1, u * 3), t, walk=t * 6 if u > 0.3 else 0.0,
                 sad=0.8)
            noob(sc, (0.0, 0.4, 2.0), 0.95, 0.0, mood='flat', look=(0.2, -0.4), arm=0.1, **EZRA)
            return (sc,) + cam((1.4, 1.6, -3.4), (0.2, 1.0, 0.6), t, dur, 0.18, 0.004, 46)
        if i == 11 and part == 0:           # Ezra looks down... and freezes
            porch_ext(sc, t, door_op=1.2)
            noob(sc, (0.0, 0.4, 1.9), 1.0, 0.0, mood='shock' if u > 0.4 else 'flat', look=(0.2, -0.6), arm=0.1, **EZRA)
            bear(sc, (0.4, 0.12, -0.5), 0.95, math.pi, t, sad=0.8)
            return (sc,) + cam((0.8, 1.2, -2.0), (0.1, 2.0, 1.9), t, dur, 0.25, 0.003, 42)
        if i == 11 and part == 1:           # insert: EZRA stitched on the foot. Badly.
            porch_ext(sc, t, door_op=1.2)
            bear(sc, (0.3, 0.12, -0.5), 0.95, math.pi, t, sad=0.8)
            bear_foot(sc, (0.0, 1.0, -2.4), 0.5, t)
            sparkle(sc, (0.0, 1.0, -2.6), t, 6, 0.32, 0.7)
            return (sc,) + cam((0.0, 1.05, -3.9), (0.0, 1.0, -2.4), t, dur, 0.15, 0.002, 40)
        if i == 12 and part == 0:           # he runs into the fog in his socks
            night_street(sc, t, 13, people=4)
            ex = -2.0 + 3.0 * u
            noob(sc, (ex, 0.12, -1.9), 0.95, -math.pi / 2 + 0.3, mood='shock', walk=t * 13, swing=1.0, pose='lunge',
                 look=(0.4, 0.0), **EZRA_SOCKS)
            return (sc,) + swoop((ex - 2.0, 1.4, -5.6), (ex + 0.6, 1.3, -5.2), (ex, 1.2, -1.9), (ex + 0.4, 1.2, -1.9), t, dur, 50)
        if i == 12 and part == 1:           # "He's mine!" - the hug under the street lamp (held beat)
            night_street(sc, t, 13, people=3)
            noob(sc, (0.0, 0.12, -1.9), 0.95, 0.0, mood='sad' if u < 0.3 else 'smile', lid=0.5 if u > 0.5 else 0.0,
                 look=(0, -0.3), pose='hug', talk=speak(t), **EZRA_SOCKS)
            bear(sc, (0.0, 1.05, -2.35), 0.75, 0.0, t, arms=0.7, look=(0, -0.3))
            glow(sc, (0.0, 2.2, -2.0), 1.0, (1.0, 0.85, 0.55), 0.22)
            if u > 0.6:
                sparkle(sc, (0.0, 1.6, -2.3), t, 6, 0.6, 0.9)
            return (sc,) + cam((0.4, 1.7, -5.0), (0.0, 1.5, -1.9), t, dur, 0.35, 0.002, 44)
        # ---------------- 13-14: change and the button
        if i == 13 and part == 0:           # the squad on the porch saw everything (-1000 aura)
            porch_ext(sc, t, door_op=1.2)
            for k, (x, p) in enumerate(((-1.3, JAY), (0.0, MIA), (1.3, TEO))):
                noob(sc, (x, 0.4, 1.5 + 0.2 * (k % 2)), 0.9, 0.0, mood='shock' if k != 1 else 'smile', look=(0.0, -0.3),
                     arm=0.1, pose='facepalm' if k == 2 else ('point' if k == 0 else None), **p)
            label(sc, (1.3, 2.9, 1.7), 'we saw that', 0.13, kind='bubble')
            return (sc,) + cam((0.0, 1.5, -3.4), (0.0, 1.4, 1.5), t, dur, 0.2, 0.004, 48)
        if i == 13 and part == 1:           # Christmas morning: Captain at the table; everything is "mine" (even the leftovers)
            table_set(sc, t)
            chair(sc, -0.9, 1.8, 0.0)
            bear(sc, (-0.9, 0.5, 1.75), 0.9, 0.0, t, look=(0.4, 0.1))
            noob(sc, (0.2, 0.0, 1.95), 0.95, 0.0, mood='smile', look=(-0.2, -0.3), pose='point', talk=speak(t), **EZRA)
            noob(sc, (1.5, 0.0, 1.9), 0.95, -0.4, mood='flat', look=(-0.5, -0.2), pose='facepalm' if u > 0.5 else None,
                 arm=0.1, **GRAMPS_PJ)
            label(sc, (0.2, 3.0, 1.95), 'mine.', 0.15, kind='bubble')
            return (sc,) + cam((0.0, 1.6, -2.4), (0.1, 1.2, 1.5), t, dur, 0.15, 0.004, 52)
        if i == 14 and part == 0:           # midnight: the mayor's election knocks on OUR door
            k = abs(math.sin(t * 7)) if (t % 1.2) < 0.6 else 0.0
            porch_ext(sc, t)
            ballot(sc, (0.0, 0.4, 1.75), 1.0, 0.0, t, k)
            label(sc, (0.0, 1.7, 1.6), 'knock knock', 0.13, kind='bubble') if t > 0.5 else None
            return (sc,) + cam((-0.8, 1.2, -1.8), (0.0, 1.0, 1.6), t, dur, 0.2, 0.004, 46)
        if i == 14 and part == 1:           # Ezra (bear on his arm) opens up and lets it in
            hall_set(sc, t, door_op=1.3)
            bz = 3.7 - 1.6 * min(1, u * 1.3)
            ballot(sc, (0.0, 0.1 if bz > 2.95 else 0.0, bz), 0.95, math.pi * 0 + 0.0, t, hop=t * 8)
            a = noob(sc, (-1.2, 0.0, 1.6), 0.95, yaw_to(-1.2, 1.6, 0.6, 0.4), mood='smile', look=(0.5, -0.4), arm=0.1, pose='wave',
                     talk=speak(t), **EZRA)
            bear(sc, (-1.45, 0.95, 1.35), 0.55, 0.6, t, look=(0.4, -0.2))
            label(sc, (0.0, 2.0, bz), 'thank you', 0.13, kind='bubble') if u > 0.5 else None
            return (sc,) + cam((0.3, 1.6, -1.4), (-0.6, 1.2, 2.0), t, dur, 0.15, 0.004, 50)
        raise ValueError((i, part))
    return b


def aura_glow(sc, p, t, r=0.6, n=10):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 1.5
        sc.ell((p[0] + r * math.cos(a), p[1] + 0.25 * math.sin(t * 3 + k), p[2] + r * 0.6 * math.sin(a)),
               (0.05, 0.05, 0.05), '#d9a6ff', yarn3d.EMIT)


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (1, 0): [('MIGRATING', 0.5, 0.2, 0.2, 9, (1.0, 0.85, 0.3), 110, -0.08)],
    (3, 1): [('+1000 AURA', 0.5, 0.22, 0.6, 9, (0.78, 0.5, 1.0), 120, -0.06)],
    (4, 1): [('W', 0.72, 0.26, 0.4, 9, (0.3, 0.95, 0.5), 260, 0.12)],
    (7, 1): [('KNOCK', 0.3, 0.24, 0.0, 9, (1, 1, 1), 100, -0.15), ('KNOCK', 0.62, 0.3, 0.3, 9, (1, 1, 1), 100, 0.1),
             ('KNOCK', 0.45, 0.4, 0.6, 9, (1, 1, 1), 100, -0.05)],
    (11, 1): [('BADLY', 0.68, 0.2, 0.5, 9, (1.0, 0.4, 0.4), 120, 0.1)],
    (12, 1): [('HEART', 0.5, 0.24, 1.6, 9, (1.0, 0.35, 0.45), 90, 0.0)],
    (13, 0): [('-1000 AURA', 0.5, 0.22, 0.2, 9, (0.6, 0.6, 0.65), 120, -0.06)],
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
            if kind == 'free' or not blocked(sc, cc, p):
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
        half = os.environ.get('HALF')                            # HALF=0/1: render only every other shot (two processes, two cores)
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
        a = music(total, sum(D[:12]) + shot_off(12, 1) + 0.1, spooky_at=sum(D[:5])) * 0.9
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
