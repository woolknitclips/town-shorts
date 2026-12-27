# STORY SPINE (episode 034, mood: SPOOKY) -- category: BODIES AND ABILITIES (your shadow clocks out at midnight)
# RULE: in this town, every time it hits midnight, your shadow clocks out and walks around on its own. Shadows do what
#   you're too scared to do (mostly karaoke). Ripples: shadows run the 24/7 karaoke stage; owners in pajamas wave them off;
#   street sign HOME BY SUNRISE - a shadow that isn't home by sunrise is gone for good.
# HERO: Ruby, the narrator's granddaughter. WANT: to go viral / be seen (eleven followers, four are Gramps).
#   FLAW: she films and posts everything, including other people's business.
# OTHER SIDE: Mrs. Pell next door, curtains shut since 1979, "no phones". She wants to be left alone; secretly she still
#   wants to skate - but only where nobody watches.
# STAKES: Mrs. Pell's shadow (and the one thing she still loves). For Ruby: the only viral moment she's ever had.
# SPOOKY: midnight, fog, scraping from the rink that closed in 1979; a shadow skating alone, nobody attached.
# THE TURN (9-10): Ruby's "haunted rink" video goes viral; the whole town floods the rink with flashlights and phones;
#   nothing skates, and at 4 a.m. Mrs. Pell has no shadow - "It only skates when nobody's watching." Ruby caused it.
# THE CHOICE (11): Ruby posts "It was fake" - giving up her two million views and a thousand aura - so the town goes home.
# PAYOFF (12-14): no phone; she walks Mrs. Pell to the dark rink; Mrs. Pell laces the old skates, skates, and her shadow
#   skates beside her (held beat) and makes it home at sunrise. Barely.
# CHANGE: Mrs. Pell's curtains are open and she waves; Ruby walks by with her phone in her pocket.
# PLANTS: (1) "Eleven followers" -> button: back to eleven... twelve, the shadow made an account (and followed Ruby).
#   (2) the old skates on the hook + "since 1979" on both the curtains and the rink sign -> she laces them up.
#   (3) "Home by sunrise" -> "It got home at sunrise. Barely."
# THEME (never said): not everything you love has to be seen to be real.
# SETUP/JOKE: 0 S, 1 J (karaoke), 2 S, 3 J (four are me), 4 J (since 1979), 5 S, 6 S/reveal, 7 J-ish, 8 J (lamp),
#   9 TURN, 10 TURN, 11 CHOICE + J (minus a thousand aura), 12 S, 13 PEAK + held beat, 14 J (barely), 15 J button.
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

OUT = 'ep38'
FPS = 30
RFPS = int(os.environ.get('RFPS', '30'))
LINES = ["In this town, every time it hits midnight, your shadow clocks out.",
         "Shadows do what you're scared to. Mostly karaoke.",
         "Home by sunrise, or it's gone for good.",
         "Ruby films everything. Eleven followers. Four are me.",
         "Next door, Mrs. Pell. Curtains shut since 1979.",
         "Midnight. Scraping. The rink, closed since 1979.",
         "A shadow was skating. Nobody attached.",
         "Ruby posted it. Two million views.",
         "Next night, the whole town came. The mayor brought a lamp.",
         "Nothing skated. Mrs. Pell had no shadow.",
         '"It only skates when nobody\'s watching."',
         'Ruby posted, "It was fake." Minus a thousand aura.',
         "Everyone left. Ruby took Mrs. Pell to the rink.",
         "She laced up. Something skated with her.",
         "It got home at sunrise. Barely.",
         "Back to eleven followers. Twelve. The shadow made an account."]
N = len(LINES)
SPLIT = {0: 6, 1: 5, 3: 4, 4: 3, 5: 1, 6: 3, 7: 2, 8: 5, 9: 1, 10: 2, 11: 4, 12: 1, 13: 2, 14: 4, 15: 4}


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




# ---------------------------------------------------------------- night looks (helpers adapted from ep34.py / ep16.py)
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


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- cast
VS = vc.VOX_SCALE


def V(sc, c, size, col, pattern='plain', accent=None, R=None, glow=False):
    sc.vox(c, size, col, pattern, accent, R=R, glow=glow)


def sparkle(sc, p, t, n=6, r=0.35, s=1.0):
    for k in range(n):
        a = k / n * 2 * math.pi + t * 2
        q = (p[0] + r * math.cos(a), p[1] + r * math.sin(a) * 0.8, p[2] - 0.05)
        V(sc, q, (0.05 * s, 0.05 * s, 0.01), '#fff2a0', R=rotm(0, 0, math.pi / 4 + t * 3), glow=True)


RUBY = dict(skin='#c98a5c', shirt='#ff8fd1', jacket='#7d3cff', pants='#1f2a44', hat='long', hair='#3b2414')
PELL = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#3f7a6a', pants='#5a4a6a', hat='bun', hair='#e9e7e3', glasses=True)
PELL_SK = dict(PELL, shoes='#ffffff')
GRAMPS = dict(skin='#f0c8a8', shirt='#f4f1ea', jacket='#8a5a33', pants='#4a4a52', hat='hair', hair='#e9e7e3', glasses=True)
MAYOR = dict(skin='#f2c9a8', shirt='#f4f1ea', jacket='#2a2a3a', pants='#2a2a3a', hat='tophat', hatcol='#1c1c22', hair='#9a9a9a')
SHADE = '#191b2e'
LEAF = ['#2f7a34', '#3f8f3a', '#2a6a2e', '#4a9a3c']


def shadow(sc, pos, s=0.95, yaw=0.0, hat='hair', **kw):
    """a walking shadow: a midnight-blue avatar with white painted eyes (no person attached)."""
    old = rbxcast.INK
    rbxcast.INK = '#eef4ff'
    kk = dict(skin=SHADE, shirt=SHADE, pants=SHADE, jacket=None, hat=hat, hair=SHADE, hatcol=SHADE, shoes=SHADE)
    kk.update(kw)
    try:
        a = noob(sc, pos, s, yaw, **kk)
    finally:
        rbxcast.INK = old
    return a


def hand_mic(sc, a):
    h = a['hand1']
    sc.cap((h[0], h[1] + 0.02, h[2] - 0.02), (h[0], h[1] + 0.2, h[2] - 0.1), 0.025, '#2a2a30', mat=SMOOTH)
    sc.ell((h[0], h[1] + 0.24, h[2] - 0.12), (0.055, 0.055, 0.055), '#9a9aa2', SMOOTH)


def flat_shadow(sc, foot, length=1.6, ang=0.6, s=1.0, k=1.0):
    """a cast shadow drawn on the ground (for shots where we need to SEE who has one)."""
    dx, dz = math.sin(ang) * length * k, math.cos(ang) * length * k
    c = (foot[0] + dx / 2, foot[1] + 0.012, foot[2] + dz / 2)
    sc.ell(c, (0.26 * s, 0.006, max(0.05, length * k / 2)), '#101220', SMOOTH, R=rotm(ang, 0, 0))
    sc.ell((foot[0] + dx, foot[1] + 0.013, foot[2] + dz), (0.2 * s, 0.006, 0.2 * s), '#101220', SMOOTH)


def skates(sc, p, s=1.0, yaw=0.0, hang=False):
    """a pair of old white figure skates (laces tied together when hanging)."""
    sc.push(p, rotm(yaw, 0, 0), s)
    for k, sx in enumerate((-0.11, 0.11)):
        dy = -0.05 * k if hang else 0.0
        V(sc, (sx, 0.12 + dy, 0), (0.12, 0.22, 0.14), '#f8f6f0', 'clean')
        V(sc, (sx, 0.04 + dy, -0.06), (0.12, 0.08, 0.26), '#f8f6f0', 'clean')
        V(sc, (sx, -0.04 + dy, -0.04), (0.02, 0.05, 0.34), '#c8ccd4', 'metal')
        V(sc, (sx, 0.18 + dy, -0.071), (0.06, 0.1, 0.005), '#d85a68')
    if hang:
        sc.cap((-0.11, 0.24, 0), (0, 0.42, 0), 0.008, '#f4f1ea', mat=SMOOTH)
        sc.cap((0.11, 0.19, 0), (0, 0.42, 0), 0.008, '#f4f1ea', mat=SMOOTH)
    sc.pop()


def phone(sc, p, yaw=0.0, s=1.0, tilt=0.5):
    R = rotm(yaw, -tilt, 0)
    sc.box(p, (0.07 * s, 0.13 * s, 0.012 * s), '#1c1c22', PLASTIC, round_=0.015 * s, R=R)
    off = R @ np.array([0, 0, -0.013 * s])
    sc.box(tuple(np.array(p) + off), (0.06 * s, 0.115 * s, 0.003 * s), '#9fe3ff', EMIT, round_=0.008 * s, R=R)


def phone_up(sc, a, s=1.3, glow_a=0.0):
    """phone held up in the right hand (screen to the holder, back to the camera)."""
    h = a['hand1']
    p = (h[0], h[1] + 0.12, h[2] - 0.05)
    phone(sc, p, math.pi, s, 0.15)
    if glow_a:
        glow(sc, (p[0], p[1], p[2] + 0.05), 0.25, (0.6, 0.9, 1.0), glow_a)


def flashlight(sc, h, tgt, on=1.0, a=0.26, r1=0.7):
    d = np.array(tgt, float) - np.array(h, float); d /= np.linalg.norm(d) + 1e-9
    p0 = np.array(h, float) + d * 0.12
    V(sc, tuple(np.array(h) + d * 0.05), (0.08, 0.08, 0.08), '#ffd23f', 'metal')
    V(sc, tuple(p0), (0.07, 0.07, 0.07), '#fff6d0', glow=True)
    if on > 0:
        beam(sc, p0, tgt, 0.05, r1, a * on)
        glow(sc, tuple(tgt), r1 * 0.9, (1.0, 0.95, 0.8), 0.18 * on)


def owl(sc, p, s=0.6, t=0.0, k=0):
    vc.bird(sc, p, s, 0.0, body='#8a6a4a', wing='#6b4e34', chest='#d8c4a0', beak='#f2a83a', t=t)
    bl = 1.0 if (t * 0.8 + k * 0.37) % 1.0 > 0.12 else 0.12
    for sx in (-0.07, 0.07):
        sc.ell((p[0] + sx * s * 1.3, p[1] + 0.63 * s, p[2] - 0.2 * s), (0.05 * s, 0.05 * s * bl, 0.02 * s), '#ffe066', yarn3d.EMIT)


def ftree(sc, x, z, t, k=0, s=1.5):
    sc.push((x, 0, z), rotm(0, 0, 0.03 * math.sin(t * 1.1 + k)), s)
    V(sc, (0, 0.55, 0), (0.26, 1.1, 0.26), '#5a3a20', 'plank')
    g = LEAF[k % 4]
    V(sc, (0, 1.55, 0), (1.2, 1.0, 1.2), g, 'fur')
    V(sc, (0.08, 2.2, -0.05), (0.75, 0.45, 0.75), g, 'fur')
    V(sc, (0.08, 2.44, -0.05), (0.6, 0.06, 0.6), '#f4f6fa', 'clean')            # snow cap
    sc.pop()


def string_lights(sc, x0, x1, y, z, t, n=12, sag=0.14, dim=1.0):
    cols = ['#fff1c0', '#ffd77a', '#fff1c0', '#ffe9a8']
    for k in range(n):
        u = k / (n - 1)
        x = x0 + (x1 - x0) * u
        yy = y - sag * math.sin(math.pi * ((u * 3) % 1))
        on = flick(t, k) * dim
        if on > 0.4:
            sc.ell((x, yy, z), (0.045, 0.055, 0.045), cols[k % 4], yarn3d.EMIT)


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


def snow(sc, seed=3, xr=(-10, 10), zr=(-2.5, 9), n=26):
    rng = np.random.default_rng(seed)
    for k in range(n):
        x, z = rng.uniform(*xr), rng.uniform(*zr)
        sc.ell((x, 0.0, z), (rng.uniform(0.4, 1.0), 0.09, rng.uniform(0.3, 0.7)), '#eef2f8', SMOOTH)


def night_street(sc, t, seed, people=0, look_at=None):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=False, kids=False, benches=True, sky=False)
    house_lights(sc, seed, 1.0)
    lamp_glows(sc, t)
    if people:
        crowd(sc, t, seed + 1, n=people, xr=(-8, 8), pets=0.4, near=3.0, far=6.0, walking=False, look_at=look_at)


def day_street(sc, t, seed, n=16, near=1.0, avoid=None, cars=True):
    suburb(sc, t, seed)
    town_life(sc, t, seed, cars=cars, kids=True)
    crowd(sc, t, seed + 1, n=n, xr=(-8, 8), pets=0.6, near=near, far=6.5, avoid=avoid)


def floor_lamp(sc, p, t, on=1.0):
    """the mayor's living-room floor lamp (fringed shade, glowing bulb)."""
    V(sc, (p[0], p[1] + 0.05, p[2]), (0.36, 0.06, 0.36), '#c9a24a', 'metal')
    V(sc, (p[0], p[1] + 0.8, p[2]), (0.05, 1.5, 0.05), '#c9a24a', 'metal')
    sc.cyl((p[0], p[1] + 1.65, p[2]), 0.3, 0.2, '#f6e3b0', SMOOTH, round_=0.02)
    for k in range(10):
        a = k / 10 * 2 * math.pi
        V(sc, (p[0] + 0.3 * math.cos(a), p[1] + 1.42, p[2] + 0.3 * math.sin(a)), (0.03, 0.08, 0.03), '#d85a68')
    sc.ell((p[0], p[1] + 1.5, p[2]), (0.09, 0.11, 0.09), '#fff6d0', yarn3d.EMIT)
    glow(sc, (p[0], p[1] + 1.55, p[2] - 0.1), 0.7, (1.0, 0.9, 0.6), 0.35 * on)


# ---------------------------------------------------------------- sets
RINK_X, RINK_Z0, RINK_Z1 = 4.4, 0.0, 4.4


def rink(sc, t, lights=1.0, seed=2, crowd_lights=False):
    """the old Starlight Rink in the woods: ice, white boards with a red rail, string lights, a warming hut, snow."""
    island(sc, '#2a5e26')
    snow(sc, seed, xr=(-12, 12), zr=(-3, 12), n=30)
    cz = (RINK_Z0 + RINK_Z1) / 2
    V(sc, (0, 0.03, cz), (2 * RINK_X, 0.06, RINK_Z1 - RINK_Z0), '#cfe6f2', 'clean')                    # ice
    for k in range(7):                                                                                    # old skate marks
        a = k * 0.9
        sc.ell((1.2 * math.cos(a), 0.065, cz + 0.9 * math.sin(a)), (1.4, 0.002, 0.03), '#b4d2e4', SMOOTH, R=rotm(a + 1.5, 0, 0))
    for z in (RINK_Z0 - 0.08, RINK_Z1 + 0.08):                                                           # boards
        V(sc, (0, 0.3, z), (2 * RINK_X + 0.3, 0.6, 0.12), '#f4f2ec', 'plank')
        V(sc, (0, 0.62, z), (2 * RINK_X + 0.34, 0.06, 0.16), '#c0392b', 'clean')
    for x in (-RINK_X - 0.08, RINK_X + 0.08):
        V(sc, (x, 0.3, cz), (0.12, 0.6, RINK_Z1 - RINK_Z0 + 0.3), '#f4f2ec', 'plank')
        V(sc, (x, 0.62, cz), (0.16, 0.06, RINK_Z1 - RINK_Z0 + 0.34), '#c0392b', 'clean')
    for x in (-RINK_X - 0.3, RINK_X + 0.3):                                                              # light poles
        for z in (RINK_Z0 - 0.3, RINK_Z1 + 0.3):
            V(sc, (x, 1.6, z), (0.1, 3.2, 0.1), '#3a3a40', 'metal')
    string_lights(sc, -RINK_X - 0.3, RINK_X + 0.3, 3.1, RINK_Z1 + 0.3, t, 16, 0.2, lights)
    string_lights(sc, -RINK_X - 0.3, RINK_X + 0.3, 3.1, RINK_Z0 - 0.3, t + 0.5, 16, 0.2, lights)
    # warming hut (right, back)
    V(sc, (6.6, 1.0, 5.6), (2.4, 2.0, 1.8), '#7a4a32', 'plank')
    for sg in (-1, 1):
        V(sc, (6.6, 2.25, 5.6 + sg * 0.5), (2.6, 0.12, 1.2), '#4a3a4a', 'tiles', R=rotm(0, sg * 0.5, 0))
    V(sc, (6.6, 2.25, 5.6), (2.6, 0.5, 0.2), '#f4f6fa', 'clean')
    V(sc, (6.1, 0.8, 4.69), (0.6, 1.4, 0.04), '#3a2a20', 'plank')
    signboard(sc, (6.6, 1.75, 4.66), 0.9, 0.16, '#f4f1ea', 'SKATE RENTAL', (0.3, 0.15, 0.1), 0.17)
    bench(sc, -5.6, 1.2)
    rng = np.random.default_rng(seed + 4)
    for row, z in enumerate((6.4, 8.0, 9.6, 11.4)):
        for x in np.arange(-13, 13.1, 2.2):
            xx = x + rng.uniform(-0.5, 0.5) + (row % 2)
            if abs(xx - 6.6) < 1.8 and z < 7:
                continue
            ftree(sc, xx, z + rng.uniform(-0.3, 0.3), t, int(abs(xx) * 3) + row, rng.uniform(1.3, 1.8))
    for x in (-8.5, 8.8):
        ftree(sc, x, 1.5, t, int(x), 1.7)
    owl(sc, (-4.9, 3.25, RINK_Z1 + 0.25), 0.45, t, 1)


def rink_gate(sc, t):
    """the entrance: a wooden arch, the old sign, a chain across the gap and a CLOSED plank."""
    rink(sc, t, lights=0.7)
    for sx in (-1.3, 1.3):
        V(sc, (sx, 1.4, -1.4), (0.24, 2.8, 0.24), '#6b4426', 'plank')
    V(sc, (0, 2.85, -1.4), (3.2, 0.5, 0.18), '#6b4426', 'plank')
    label(sc, (0, 2.85, -1.51), 'STARLIGHT RINK', 0.34, (1, 0.92, 0.7))
    sc.cap((-1.2, 1.0, -1.45), (0, 0.8, -1.45), 0.025, '#9a9aa2', mat=SMOOTH)
    sc.cap((0, 0.8, -1.45), (1.2, 1.0, -1.45), 0.025, '#9a9aa2', mat=SMOOTH)
    V(sc, (0, 0.72, -1.48), (1.1, 0.34, 0.05), '#a8885a', 'plank', R=rotm(0, 0, 0.06))
    label(sc, (0, 0.72, -1.52), 'CLOSED SINCE 1979', 0.12, (0.25, 0.1, 0.05))
    string_lights(sc, -1.5, 1.5, 3.15, -1.5, t, 10, 0.12)


def pell_house(sc, t, night=False, curtains=True, peek=0.0, porch_lit=1.0, pell_sit=False, open_wave=False):
    """Mrs. Pell's house from the sidewalk: shut curtains, wreath, old skates on a hook by the door."""
    island(sc, '#2f7a2a')
    V(sc, (0, 0.01, -3.4), (34, 0.02, 2.6), '#4e515a', 'clean')
    V(sc, (0, 0.06, -1.6), (34, 0.12, 1.0), '#cdc7bc', 'clean')
    snow(sc, 8, xr=(-9, 9), zr=(-0.8, 2.6), n=10)
    wall = '#cfe0d0'
    for x0, x1, y0, y1 in [(-5, -0.8, 0.4, 4.2), (0.8, 5, 0.4, 4.2), (-0.8, 0.8, 3.15, 4.2)]:
        V(sc, ((x0 + x1) / 2, (y0 + y1) / 2, 2.4), (x1 - x0, y1 - y0, 0.14), wall, 'plank')
    V(sc, (0, 1.8, 2.4), (1.6, 2.8, 0.1), '#2f4a5a', 'plank')                                       # door
    V(sc, (0.55, 1.75, 2.33), (0.08, 0.08, 0.05), '#f4c430', 'metal')
    V(sc, (0, 0.2, 1.4), (4.0, 0.4, 2.2), '#d8d2c6', 'plank')                                         # porch
    for k in range(2):
        V(sc, (0, 0.1 + 0.13 * k, 0.15 - 0.2 * k), (1.8, 0.13, 0.35), '#cfc8bb', 'clean')
    V(sc, (0, 4.3, 1.8), (10.4, 0.16, 1.6), '#5a4a6a', 'tiles')
    V(sc, (0, 4.42, 1.8), (10.4, 0.1, 1.5), '#f4f6fa', 'clean')                                       # snow on the roof
    for sx in (-1.8, 1.8):
        V(sc, (sx, 2.35, 0.45), (0.14, 3.9, 0.14), '#f4f2ec')
    for sx in (-0.85, 0.85):
        V(sc, (sx, 1.78, 2.3), (0.14, 2.76, 0.26), '#f7f4ea')
    V(sc, (0, 3.2, 2.3), (1.84, 0.16, 0.28), '#f7f4ea')
    for k in range(10):                                                                               # wreath
        a = k / 10 * 2 * math.pi
        sc.ell((0.2 * math.cos(a), 2.45 + 0.2 * math.sin(a), 2.3), (0.08, 0.08, 0.05), '#2a7a34', SMOOTH)
    V(sc, (-1.25, 2.3, 2.3), (0.06, 0.06, 0.12), '#5a3a20')                                           # hook + skates
    skates(sc, (-1.25, 1.78, 2.22), 1.1, 0.0, hang=True)
    for wx in (-3.0, 3.0):
        V(sc, (wx, 2.1, 2.32), (1.3, 1.1, 0.04), '#f4f2ec')
        if curtains:
            V(sc, (wx, 2.1, 2.3), (1.12, 0.92, 0.02), '#8a3a4a', 'ribs')                              # shut curtains
            if night:
                glow(sc, (wx, 2.1, 2.2), 0.4, (1.0, 0.6, 0.4), 0.12)
        else:
            V(sc, (wx, 2.1, 2.3), (1.1, 0.9, 0.02), '#ffd77a' if night else '#cfe8ff', glow=night)
            for sx in (-0.48, 0.48):
                V(sc, (wx + sx, 2.1, 2.28), (0.16, 0.92, 0.02), '#8a3a4a', 'ribs')                    # tied back
        V(sc, (wx, 2.1, 2.27), (0.05, 0.9, 0.01), '#f4f2ec')
    if peek > 0:                                                                                      # Mrs. Pell peeking
        noob(sc, (3.0 - 0.1, 1.05, 2.25), 0.6, 0.0, mood='angry', look=(-0.8, -0.2), **PELL)
        V(sc, (3.0 + 0.3, 2.1, 2.2), (0.6, 0.92, 0.03), '#8a3a4a', 'ribs')
    if open_wave:
        noob(sc, (-3.0, 1.0, 2.25), 0.62, 0.0, mood='smile', look=(0.6, -0.2), pose='wave', **PELL)
    if night and porch_lit > 0:
        V(sc, (1.15, 2.9, 2.2), (0.16, 0.22, 0.12), '#fff1c0', glow=True)
        glow(sc, (1.15, 2.9, 2.1), 0.8, (1.0, 0.85, 0.5), 0.3 * porch_lit * flick(t, 1))
    for sx in (-3.4, 3.4):
        V(sc, (sx, 0.55, 0.0), (1.0, 0.7, 0.6), '#2f6a2e', 'fur')
        V(sc, (sx, 0.92, 0.0), (0.9, 0.1, 0.5), '#f4f6fa', 'clean')
    mailbox(sc, -2.4, -1.4)
    label(sc, (-2.4, 0.92, -1.62), 'PELL', 0.09, (1, 1, 1))
    street_lamp(sc, 3.6, -2.0)
    if night:
        glow(sc, (3.6, 2.8, -2.0), 0.6, (1.0, 0.85, 0.5), 0.3 * flick(t, 4))
    for k, x in enumerate((-9.5, 9.5)):
        vhouse(sc, x, 3.6, k + 5)
    vc.cat(sc, (3.4, 0.9, 0.0), 0.55, -0.4, fur='#555555', t=t, look=(-0.6, 0.2))


def karaoke(sc, t):
    """the plaza at midnight: the 24-hour karaoke stage, run entirely by shadows."""
    suburb(sc, t, 5, plaza=True)
    house_lights(sc, 5, 1.0)
    lamp_glows(sc, t)
    V(sc, (0, 0.3, 2.2), (4.6, 0.6, 2.0), '#6b4426', 'plank')                                         # stage
    V(sc, (0, 1.9, 3.15), (4.8, 2.6, 0.1), '#3a1a4a', 'ribs')                                         # backdrop
    signboard(sc, (0, 3.45, 3.05), 1.6, 0.3, '#ff4d9d', 'KARAOKE 24/7', (1, 1, 1), 0.34)
    for k in range(8):
        x = -2.2 + 0.63 * k
        on = 0.5 + 0.5 * math.sin(t * 6 + k)
        if on > 0.3:
            sc.ell((x, 3.0, 3.05), (0.06, 0.06, 0.03), ['#ff4d9d', '#4dd2ff', '#ffd23f', '#7dff9a'][k % 4], yarn3d.EMIT)
    V(sc, (1.8, 0.75, 1.6), (0.5, 0.3, 0.3), '#2a2a30', 'ribs')                                       # speaker
    sc.ell((0, 0.62, 2.0), (0.9, 0.004, 0.6), '#fff2b8', yarn3d.EMIT)                                 # spotlight pool
    glow(sc, (0, 0.8, 2.0), 0.9, (1.0, 0.9, 0.7), 0.18)


# ---------------------------------------------------------------- shot plan
KIND, FOG, DIST, NOSHADOW = {}, {}, {}, set()
for _k in [(0, 0), (0, 1), (1, 0), (1, 1), (15, 1)]:
    KIND[_k] = 'night'
for _k in [(5, 0), (5, 1), (9, 1), (10, 0), (10, 1), (12, 1)]:
    KIND[_k] = 'dark'
for _k in [(6, 0), (6, 1), (7, 0), (8, 0), (8, 1), (9, 0), (11, 1), (13, 0), (13, 1)]:
    KIND[_k] = 'rink'
for _k in [(2, 0), (14, 0), (14, 1)]:
    KIND[_k] = 'dawn'
KIND[(11, 0)] = 'cozy'
FOG.update({(5, 0): 0.7, (5, 1): 0.6, (6, 0): 0.45, (6, 1): 0.5, (7, 0): 0.4, (9, 1): 0.45, (10, 0): 0.4, (10, 1): 0.4,
            (12, 1): 0.6, (13, 0): 0.35, (13, 1): 0.3, (0, 1): 0.2, (15, 1): 0.25})
NOSHADOW.update({(9, 1), (10, 0)})
DIST.update({(0, 0): 1.0, (3, 1): 1.35, (4, 1): 1.3, (5, 1): 1.25, (6, 1): 1.8, (8, 0): 1.1, (9, 0): 1.2, (12, 0): 1.2,
             (15, 1): 1.35, (6, 0): 1.3, (0, 1): 1.15, (1, 0): 1.2, (2, 0): 1.25, (4, 0): 1.1, (7, 1): 1.25,
             (11, 1): 1.25, (14, 0): 1.25, (15, 0): 1.2, (2, 0): 1.3, (3, 1): 1.6, (10, 0): 2.0, (10, 1): 1.9,
             (11, 0): 1.9, (12, 1): 1.8, (13, 0): 2.2, (13, 1): 1.3, (14, 1): 1.9, (1, 1): 1.4})


def build_shot(i, part, dur):
    off = shot_off(i, part)
    inner = _build(i, part, dur, off)
    F = DIST.get((i, part), 1.55)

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
        # ---------------- 0-2: the rule and the town
        if i == 0 and part == 0:            # island at midnight -> a guy on his porch steps; his shadow peels off
            night_street(sc, t, 0, people=6)
            a = noob(sc, (-0.6, 0.12, -1.9), 0.95, 0.35, mood='flat', look=(0.7, 0), pose='wave', **rperson(np.random.default_rng(31)))
            sx = 0.4 + 0.9 * ease(u * 1.3 - 0.2)
            shadow(sc, (sx, 0.12, -1.8), 0.95, -0.4 - 0.6 * ease(u), walk=t * 7, swing=0.9 * ease(u), look=(-0.6, 0), mood='smug')
            vc.dog(sc, (-1.7, 0.12, -2.1), 0.65, 0.6, fur='#d9b27c', belly='#fbe6c0', ear='#8a5a33', t=t, look=(0.8, -0.2))
            return (sc,) + zoom_in(t, dur, (0.0, 2.0, -6.6), (0.0, 1.4, -1.9))
        if i == 0 and part == 1:            # shadows strolling the street at midnight, owners in pajamas waving bye
            night_street(sc, t, 2)
            for k, x in enumerate((-3.2, -1.0, 1.4, 3.6)):
                shadow(sc, (x + 0.9 * t, 0.12, -1.9 + 0.3 * (k % 2)), 0.9, -math.pi / 2 + 0.3, walk=t * 8 + k, swing=1.0,
                       hat=['hair', 'bun', 'cap', 'long'][k], look=(0.3, 0))
            vc.cat(sc, (0.2 + 0.9 * t, 0.12, -2.3), 0.55, -math.pi / 2, fur=SHADE, t=t)               # even the cat's shadow
            rng = np.random.default_rng(12)
            for k, x in enumerate((-2.6, 2.4)):
                noob(sc, (x, 0.12, BACK_Z), 0.8, 0.0, mood='flat', look=(0.4, 0), pose='wave',
                     **dict(rperson(rng), shirt='#9fc5e8', stripes='#ffffff', pants='#9fc5e8'))
            label(sc, (2.4, 2.4, BACK_Z), 'be safe', 0.15, kind='bubble')
            return (sc,) + cam((0.6, 2.2, -7.6), (0.6, 1.2, -1.2), t, dur, 0.14, 0.006, 50)
        if i == 1 and part == 0:            # karaoke: a shadow belts it out; shadows dance below
            karaoke(sc, t)
            a = shadow(sc, (0.0, 0.6, 2.0), 0.95, 0.0, arm2=1.3, hold=0.9, talk=0.5 + 0.5 * tk(t, 0, 9),
                       mood='smile', look=(0, 0.4))
            hand_mic(sc, a)
            for k, x in enumerate((-3.0, -1.9, 1.9, 3.0)):
                shadow(sc, (x, 0.12, 0.0 - 0.4 * (k % 2)), 0.85, math.pi + 0.3 * (1 if x < 0 else -1), pose='dance',
                       hat=['bun', 'hair', 'cap', 'long'][k])
            return (sc,) + cam((0.0, 2.9, -5.6), (0.0, 1.6, 1.6), t, dur, 0.18, 0.006, 50)
        if i == 1 and part == 1:            # "mostly karaoke": close on the singer, the owner asleep in his window
            karaoke(sc, t)
            a = shadow(sc, (0.0, 0.6, 2.0), 0.95, 0.0, arm2=1.3, hold=0.9, arm=2.3 + 0.3 * math.sin(t * 8),
                       talk=0.6 + 0.4 * tk(t, 0, 7), mood='smile', look=(0, 0.5))
            hand_mic(sc, a)
            label(sc, (0.0, 3.6, 2.0), 'la la LAAA', 0.16, kind='bubble')
            return (sc,) + cam((0.4, 2.3, -1.6), (0.0, 2.0, 2.0), t, dur, 0.2, 0.004, 46)
        if i == 2:                          # dawn: a shadow sprints home and dives into its owner's feet
            suburb(sc, t, 6)
            town_life(sc, t, 6, cars=False, kids=False, sky=False)
            V(sc, (-1.2, 0.9, -1.4), (0.06, 1.8, 0.06), '#5a5a62', 'metal')
            signboard(sc, (-1.2, 1.95, -1.43), 0.75, 0.32, '#f4f1ea', 'HOME BY SUNRISE', (0.6, 0.1, 0.1), 0.15)
            owner = noob(sc, (0.75, 0.12, -2.0), 0.95, -0.4, mood='shock' if u < 0.7 else 'smile', look=(-0.7, 0),
                         pose='point' if u < 0.6 else 'cheer', **dict(rperson(np.random.default_rng(40)), shirt='#ffd6e0',
                                                                     stripes='#ffffff', pants='#ffd6e0'))
            if u < 0.78:
                sx = -3.0 + 3.3 * ease(u / 0.78)
                shadow(sc, (sx, 0.12, -1.55), 0.9, -math.pi / 2, walk=t * 13, swing=1.3, mood='shock', look=(0.5, 0))
            else:
                flat_shadow(sc, (0.75, 0.12, -2.0), 1.2, 0.5, 1.0, ease((u - 0.78) / 0.15))
            return (sc,) + cam((0.4, 3.4, -6.0), (0.4, 1.3, -1.9), t, dur, 0.14, 0.008, 50)
        # ---------------- 3-4: Ruby, the narrator, Mrs. Pell
        if i == 3 and part == 0:            # Ruby films everything (a dog's nap, a man's sandwich)
            day_street(sc, t, 9, n=14, avoid=(0.0, 2.0, 0))
            a = noob(sc, (-0.7, 0.12, -1.9), 0.95, 0.55, mood='smug', arm=0.1, arm2=1.0, hold=0.85, look=(0.6, 0.0), **RUBY)
            phone_up(sc, a, 1.4)
            vc.dog(sc, (0.9, 0.12, -2.0), 0.75, -0.4, fur='#c98a4b', t=t, lid=0.8, look=(-0.4, -0.3))
            noob(sc, (1.9, 0.12, -1.7), 0.9, -0.3, mood='flat', look=(-0.8, 0), pose='shrug',
                 **rperson(np.random.default_rng(44)))
            label(sc, (1.9, 2.6, -1.7), 'ma\'am this is a nap', 0.15, kind='bubble')
            return (sc,) + cam((-0.2, 1.9, -6.2), (0.1, 1.3, -1.9), t, dur, 0.15, 0.006, 50)
        if i == 3 and part == 1:            # "Four are me": Gramps on the porch bench with four phones
            day_street(sc, t, 13, n=12, near=3.0, cars=True)
            bench(sc, 0.0, -1.7)
            a = noob(sc, (-0.25, 0.12, -1.7), 0.95, 0.0, sit=True, mood='smug', arm=0.1, arm2=0.1, hold=0.8, look=(0, -0.3),
                     **GRAMPS)
            for k, hk in enumerate(('hand1', 'hand-1')):
                h = a[hk]
                phone(sc, (h[0], h[1] + 0.1, h[2] - 0.08), 0.0, 1.2, 0.6)
            for k, x in enumerate((-0.45, -0.05)):
                phone(sc, (x, 0.62 + 0.12, -1.98), 0.0, 1.0, 1.35)
            vc.cat(sc, (0.75, 0.62, -1.7), 0.5, -0.4, fur='#ff9a3c', t=t, lid=0.5, look=(-0.5, -0.2))
            return (sc,) + cam((0.1, 1.8, -4.4), (-0.1, 1.5, -1.7), t, dur, 0.22, 0.004, 46)
        if i == 4 and part == 0:            # Mrs. Pell's house: curtains shut, skates on a hook; Ruby filming it
            pell_house(sc, t)
            a = noob(sc, (1.2, 0.12, -1.6), 0.95, math.pi - 0.2, mood='smug', arm=0.1, arm2=1.0, hold=0.85, look=(0, 0.2), **RUBY)
            phone_up(sc, a, 1.4)
            for k, x in enumerate((-7.0, 6.4)):
                noob(sc, (x + 0.8 * t * (1 if k else -1), 0.12, -1.6), 0.8, (math.pi / 2) * (1 if k else -1) * -1,
                     walk=t * 8 + k, swing=1.0, mood='smile', **rperson(np.random.default_rng(50 + k)))
            return (sc,) + cam((2.6, 2.6, -6.6), (-0.4, 1.9, 1.6), t, dur, 0.15, 0.005, 50)
        if i == 4 and part == 1:            # the curtain twitches: Mrs. Pell glares at the phone
            pell_house(sc, t, peek=1.0)
            label(sc, (3.0, 3.1, 2.2), 'no phones.', 0.16, kind='bubble')
            return (sc,) + cam((2.2, 2.2, -1.2), (2.8, 2.0, 2.2), t, dur, 0.22, 0.004, 44)
        # ---------------- 5-7: midnight, the rink, the shadow
        if i == 5 and part == 0:            # Ruby in the fog with a flashlight, following the scraping
            night_street(sc, t, 14)
            a = noob(sc, (-0.4 + 0.5 * u, 0.12, -1.9), 0.95, 0.4, mood='scared', arm=0.1, arm2=0.9, hold=0.9, look=(0.8, 0.1),
                     walk=t * 4, swing=0.4, **RUBY)
            h = a['hand1']
            flashlight(sc, h, (2.6, 0.4, 0.6), 1.0, 0.24, 0.7)
            owl(sc, (1.6, 3.2, -2.55), 0.45, t, 2)
            label(sc, (-0.2, 2.75, -1.9), 'hello??', 0.15, kind='bubble')
            return (sc,) + cam((0.0, 1.8, -5.4), (0.2, 1.3, -1.9), t, dur, 0.2, 0.004, 48)
        if i == 5 and part == 1:            # the gate: STARLIGHT RINK, CLOSED SINCE 1979, flickering lights
            rink_gate(sc, t)
            return (sc,) + cam((0.3, 1.7, -6.4), (0.0, 1.9, -1.4), t, dur, 0.3, 0.004, 50)
        if i == 6 and part == 0:            # a shadow skating alone on the ice
            rink(sc, t, 0.6)
            w = t * 1.6 + 0.6
            px, pz = 1.9 * math.cos(w), 2.2 + 1.1 * math.sin(w)
            shadow(sc, (px, 0.06, pz), 0.95, -w + math.pi, arm=1.3, arm2=1.3, walk=t * 3, swing=0.5, mood='smile',
                   hat='bun', look=(0, 0.2))
            return (sc,) + cam((0.0, 2.6, -4.4), (0.0, 0.9, 2.2), t, dur, 0.16, 0.004, 50)
        if i == 6 and part == 1:            # Ruby peeks over the back boards. Nobody attached.
            rink(sc, t, 0.6)
            w = (t + wt_local(6, 3, 0)) * 1.6 + 0.6
            px, pz = -1.3 + 0.9 * math.cos(w), 3.4 + 0.5 * math.sin(w)
            shadow(sc, (px, 0.06, pz), 0.95, -w + math.pi, arm=1.3, arm2=1.3, walk=t * 3, swing=0.5, hat='bun')
            a = noob(sc, (0.7, 0.0, RINK_Z1 + 0.55), 0.95, 0.0, mood='shock', arm=0.1, arm2=0.9, hold=0.9, look=(0.3 * math.sin(w), 0.1), **RUBY)
            flashlight(sc, a['hand1'], (px, 0.3, pz), 1.0, 0.2, 0.6)
            return (sc,) + cam((-0.4, 2.3, -0.9), (-0.4, 1.4, RINK_Z1 + 0.5), t, dur, 0.18, 0.004, 46)
        if i == 7 and part == 0:            # Ruby films it, phone glowing (over the shoulder)
            rink(sc, t, 0.6)
            w = (t + 3.0) * 1.6
            px, pz = 1.9 * math.cos(w), 2.2 + 1.1 * math.sin(w)
            shadow(sc, (px, 0.06, pz), 0.95, -w + math.pi, arm=1.3, arm2=1.3, walk=t * 3, swing=0.5, hat='bun')
            a = noob(sc, (-0.9, 0.0, -0.7), 0.95, math.pi + 0.15, mood='smug', arm=0.1, arm2=1.0, hold=0.85, **RUBY)
            h = a['hand1']
            phone(sc, (h[0], h[1] + 0.14, h[2] + 0.05), math.pi, 1.5, 0.1)
            sc.box((h[0], h[1] + 0.14, h[2] + 0.075), (0.08, 0.15, 0.002), '#ff4d4d', EMIT, round_=0.01) if (t * 2) % 1 < 0.5 else None
            return (sc,) + cam((-1.9, 2.1, -2.6), (0.2, 0.9, 2.2), t, dur, 0.14, 0.004, 50)
        if i == 7 and part == 1:            # two million views: next day, the whole street watching Ruby's video
            day_street(sc, t, 17, n=10, near=3.0)
            a = noob(sc, (0.0, 0.12, -1.9), 0.95, 0.0, mood='smile', look=(0, 0.3), pose='cheer', **RUBY)
            rng = np.random.default_rng(18)
            for k, x in enumerate((-1.9, 1.9)):
                p = noob(sc, (x, 0.12, -1.7), 0.9, 0.35 * (1 if x < 0 else -1), mood='shock', arm=0.1, arm2=1.0, hold=0.85,
                         look=(0, -0.4), **rperson(rng))
                h = p['hand1']; phone(sc, (h[0], h[1] + 0.12, h[2] - 0.1), 0.0, 1.3, 0.9)
            return (sc,) + cam((0.0, 2.0, -6.4), (0.0, 1.4, -1.9), t, dur, 0.16, 0.006, 50)
        # ---------------- 8-9: the whole town comes; the turn
        if i == 8 and part == 0:            # the whole town at the rink: flashlights and phones everywhere
            rink(sc, t, 1.0)
            rng = np.random.default_rng(21)
            for k, (x, z) in enumerate(((-3.6, -0.7), (-2.2, -0.9), (-0.8, -0.7), (0.8, -0.9), (2.2, -0.7), (3.6, -0.9),
                                        (-3.0, -2.2), (-1.5, -2.3), (0.0, -2.2), (1.5, -2.3), (3.0, -2.2))):
                p = noob(sc, (x, 0.0, z), 0.82, math.pi + 0.1 * math.sin(k), mood='smile', arm=0.1, arm2=1.1, hold=0.9,
                         jump=abs(math.sin(t * 4 + k)) * 0.05, **rperson(rng))
                if k % 2:
                    flashlight(sc, p['hand1'], (0.6 * (x * 0.3), 0.1, 2.2), 1.0, 0.1, 0.5)
                else:
                    h = p['hand1']; phone(sc, (h[0], h[1] + 0.14, h[2] + 0.05), math.pi, 1.3, 0.1)
            vc.dog(sc, (4.3, 0.0, -1.6), 0.6, math.pi, fur='#f2f2f2', t=t)
            return (sc,) + swoop((-2.4, 5.2, -7.4), (2.4, 4.8, -7.0), (0.0, 0.6, 1.6), (0.0, 0.6, 1.9), t, dur, 50, 0.004)
        if i == 8 and part == 1:            # the mayor brought a floor lamp
            rink(sc, t, 1.0)
            a = noob(sc, (0.0, 0.0, -1.0), 0.95, 0.25, mood='smug', arm=0.1, arm2=0.2, look=(0.3, 0.2), **MAYOR)
            floor_lamp(sc, (0.75, 0.0, -1.0), t)
            rng = np.random.default_rng(23)
            for k, x in enumerate((-1.7, 2.1)):
                p = noob(sc, (x, 0.0, -0.6), 0.85, 0.4 * (1 if x < 0 else -1), mood='flat', look=(0.6 if x < 0 else -0.6, 0),
                         pose='facepalm' if k else None, arm=0.1, arm2=1.1, hold=0.9, **rperson(rng))
                if not k:
                    flashlight(sc, p['hand1'], (0.0, 1.0, 1.5), 1.0, 0.12, 0.4)
            label(sc, (0.0, 2.75, -1.0), 'for the ambiance', 0.15, kind='bubble')
            return (sc,) + cam((0.2, 1.8, -4.8), (0.2, 1.4, -1.0), t, dur, 0.18, 0.004, 48)
        if i == 9 and part == 0:            # nothing skated: bright empty ice, everyone shrugging
            rink(sc, t, 1.0)
            for k in range(6):
                x = -3.0 + 1.2 * k
                glow(sc, (x * 0.6, 0.1, 1.6 + 0.4 * (k % 2)), 0.6, (1.0, 0.95, 0.8), 0.16)
            rng = np.random.default_rng(25)
            for k, x in enumerate((-3.0, -1.5, 0.0, 1.5, 3.0)):
                noob(sc, (x, 0.0, RINK_Z1 + 0.6), 0.85, 0.0, mood='flat', pose='shrug', look=(0.2 * math.sin(k), 0), **rperson(rng))
            label(sc, (1.5, 2.6, RINK_Z1 + 0.6), 'scam', 0.15, kind='bubble')
            return (sc,) + cam((0.0, 2.6, -3.8), (0.0, 0.8, 2.6), t, dur, 0.15, 0.004, 50)
        if i == 9 and part == 1:            # 4 a.m.: Mrs. Pell on her porch steps. Ruby has a shadow. She doesn't.
            pell_house(sc, t, night=True)
            noob(sc, (-0.35, 0.36, 0.0), 0.92, 0.0, sit=True, mood='sad', arm=0.1, arm2=0.1, look=(0, -0.4), **PELL)
            noob(sc, (1.0, 0.12, -1.5), 0.95, -0.4, mood='scared', arm=0.1, look=(-0.6, -0.2), **RUBY)
            flat_shadow(sc, (1.0, 0.12, -1.5), 1.6, -2.5, 1.0)
            return (sc,) + cam((0.4, 2.0, -5.0), (0.3, 1.0, -0.2), t, dur, 0.2, 0.004, 48)
        if i == 10 and part == 0:           # Mrs. Pell, close: "It only skates when nobody's watching."
            pell_house(sc, t, night=True)
            noob(sc, (-0.35, 0.36, 0.0), 0.92, 0.25, sit=True, mood='sad', talk=speak(t), arm=0.1, arm2=0.1, look=(0.4, 0.1), **PELL)
            return (sc,) + cam((0.4, 1.6, -2.4), (-0.3, 1.45, 0.0), t, dur, 0.22, 0.003, 44)
        if i == 10 and part == 1:           # Ruby gets it (shock -> sad), phone in hand
            pell_house(sc, t, night=True)
            a = noob(sc, (1.4, 0.12, -1.5), 0.95, -0.25, mood='shock' if u < 0.45 else 'sad', arm=0.1, arm2=0.7, hold=0.6,
                     look=(-0.3, -0.4), **RUBY)
            h = a['hand1']; phone(sc, (h[0], h[1] + 0.1, h[2] - 0.12), 0.0, 1.3, 0.9)
            return (sc,) + cam((0.6, 2.0, -4.2), (1.35, 1.85, -1.5), t, dur, 0.25, 0.003, 44)
        # ---------------- 11-13: the choice, the walk, the skate
        if i == 11 and part == 0:           # Ruby types "It was fake." (phone glow on her face)
            pell_house(sc, t, night=True)
            a = noob(sc, (1.4, 0.12, -1.5), 0.95, -0.15, mood='sad', arm=0.1, arm2=1.1, hold=0.95, look=(0, -0.5), **RUBY)
            h = a['hand1']
            phone(sc, (h[0], h[1] + 0.18, h[2] - 0.18), 0.0, 1.6, 0.6)
            glow(sc, (h[0], h[1] + 0.25, h[2] - 0.25), 0.4, (0.6, 0.9, 1.0), 0.25)
            label(sc, (1.4, 2.75, -1.5), 'it was fake. i edited it.', 0.15, kind='bubble')
            return (sc,) + cam((1.1, 2.1, -3.6), (1.35, 1.9, -1.5), t, dur, 0.2, 0.003, 44)
        if i == 11 and part == 1:           # the crowd at the rink reads it and leaves; lights go off
            rink(sc, t, max(0.0, 1.0 - u))
            rng = np.random.default_rng(27)
            for k, x in enumerate((-2.6, -1.0, 0.6, 2.2)):
                p = noob(sc, (x - 1.2 * u * (1 if k % 2 else -1), 0.0, -1.0 - 0.3 * (k % 2)), 0.85,
                         (math.pi / 2) * (1 if k % 2 else -1) * 0.6, mood='angry' if k % 2 else 'flat', arm=0.1, arm2=1.0,
                         hold=0.85, look=(0, -0.4), walk=t * 6 + k, swing=0.6, **rperson(rng))
                h = p['hand1']; phone(sc, (h[0], h[1] + 0.12, h[2] - 0.1), 0.0, 1.3, 0.9)
            noob(sc, (1.2, 0.0, -2.2), 0.85, 0.3, mood='smug', look=(-0.5, 0), **MAYOR)
            floor_lamp(sc, (1.95, 0.0, -2.2), t, 0.8)
            label(sc, (-2.6, 2.5, -1.0), 'ratio', 0.15, kind='bubble')
            return (sc,) + cam((0.0, 2.2, -6.2), (0.0, 1.2, -1.0), t, dur, 0.16, 0.004, 50)
        if i == 12 and part == 0:           # empty rink, last flashlight walking off
            rink(sc, t, 0.0)
            p = noob(sc, (-1.0 - 2.0 * u, 0.0, -1.0), 0.82, math.pi / 2, walk=t * 7, swing=1.0, mood='flat', arm=0.1, arm2=0.9,
                     hold=0.9, **rperson(np.random.default_rng(29)))
            flashlight(sc, p['hand1'], (-4.0 - 2 * u, 0.1, -1.0), 1.0, 0.14, 0.4)
            owl(sc, (2.0, 0.75, RINK_Z0 - 0.08), 0.45, t, 3)
            return (sc,) + cam((0.0, 2.4, -5.2), (0.0, 0.9, 1.4), t, dur, 0.12, 0.004, 50)
        if i == 12 and part == 1:           # Ruby walks Mrs. Pell through the fog, hands empty, no phone
            night_street(sc, t, 30)
            x0 = -0.9 + 0.6 * u
            noob(sc, (x0, 0.12, -1.9), 0.95, -math.pi / 2 + 0.5, walk=t * 6, swing=0.7, mood='flat', look=(0.5, 0), **RUBY)
            noob(sc, (x0 + 1.5, 0.12, -1.9), 0.92, -math.pi / 2 + 0.5, walk=t * 5, swing=0.6, mood='sad', look=(-0.5, 0),
                 arm=0.1, arm2=0.6, hold=0.5, **PELL)
            a_h = (x0 + 1.5 + 0.35, 0.95, -2.0)
            skates(sc, (a_h[0], a_h[1] - 0.45, a_h[2]), 0.9, -math.pi / 2, hang=True)
            return (sc,) + cam((0.4, 1.8, -5.4), (0.4, 1.3, -1.9), t, dur, 0.18, 0.004, 48)
        if i == 13 and part == 0:           # she laces up on the bench
            rink(sc, t, 0.3)
            noob(sc, (-5.85, 0.0, 1.2), 0.92, math.pi / 2 + 0.5, sit=True, mood='flat', arm=0.3, arm2=0.3, hold=0.9 + 0.1 * math.sin(t * 6),
                 look=(0.3, -0.5), **PELL_SK)
            for k in range(2):
                V(sc, (-5.85 - 0.75 + 0.0 * k, 0.12, 1.2 - 0.12 + 0.24 * k), (0.3, 0.1, 0.14), '#c8ccd4', 'metal')
            return (sc,) + cam((-3.4, 1.8, 2.9), (-5.6, 1.0, 1.2), t, dur, 0.22, 0.003, 46)
        if i == 13 and part == 1:           # PEAK: she skates, and her shadow skates beside her (held beat)
            rink(sc, t, 0.6 + 0.4 * ease(u * 2))
            w = t * 1.1 + 2.4
            px, pz = 1.7 * math.cos(w), 2.1 + 1.0 * math.sin(w)
            yaw = -w + math.pi
            noob(sc, (px, 0.06, pz), 0.92, yaw, arm=1.2, arm2=1.2, walk=t * 3, swing=0.4, mood='smile', look=(0.4, 0.2), **PELL_SK)
            w2 = w - 0.8
            sx, sz = 1.7 * math.cos(w2) * 0.75, 2.1 + 1.0 * math.sin(w2) * 0.75
            shadow(sc, (sx, 0.06, sz), 0.92, -w2 + math.pi, arm=1.2, arm2=1.2, walk=t * 3, swing=0.4, mood='smile', hat='bun',
                   glasses=True)
            noob(sc, (2.9, 0.0, RINK_Z0 - 0.55), 0.95, math.pi + 0.5, mood='smile', arm=0.1, **RUBY)
            sparkle(sc, (px, 1.4, pz), t, 6, 0.6, 0.8)
            return (sc,) + cam((-3.4, 2.4, -3.2), (0.0, 1.0, 2.1), t, dur, 0.1, 0.003, 48)
        # ---------------- 14-15: sunrise, the change, the button
        if i == 14 and part == 0:           # dawn: the two of them walk home; the shadow races the sun
            pell_house(sc, t)
            noob(sc, (0.0, 0.12, -1.5), 0.92, 0.2, mood='smile', look=(0.6, 0.1), pose='cheer' if u > 0.5 else None, **PELL_SK)
            noob(sc, (-1.6, 0.12, -1.55), 0.95, 0.3, mood='smile', look=(0.5, 0), **RUBY)
            if u < 0.85:
                sx = 3.8 - 3.6 * ease(u / 0.85)
                shadow(sc, (sx, 0.12, -1.4), 0.9, math.pi / 2, walk=t * 13, swing=1.3, mood='shock', hat='bun', glasses=True)
            return (sc,) + cam((0.4, 1.9, -6.2), (0.2, 1.4, -1.4), t, dur, 0.16, 0.006, 50)
        if i == 14 and part == 1:           # "Barely." it dives flat to her feet as the sun peeks out
            pell_house(sc, t)
            noob(sc, (0.0, 0.12, -1.5), 0.92, 0.0, mood='shock' if u < 0.4 else 'smile', look=(0.3, -0.4), pose='shrug', **PELL_SK)
            flat_shadow(sc, (0.0, 0.12, -1.5), 1.6, -2.5, 1.0, ease(u * 2.5))
            return (sc,) + cam((0.3, 1.7, -4.2), (0.0, 1.1, -1.6), t, dur, 0.2, 0.004, 46)
        if i == 15 and part == 0:           # day: curtains open, Mrs. Pell waves; Ruby walks by, phone in her pocket
            pell_house(sc, t, curtains=False, open_wave=True)
            noob(sc, (1.6 - 0.8 * u, 0.12, -1.55), 0.95, -0.3, walk=t * 6, swing=0.6, mood='smile', look=(-0.6, 0.2), pose='wave', **RUBY)
            for k, x in enumerate((-6.0, 5.6)):
                noob(sc, (x + 0.8 * t * (1 if k else -1), 0.12, -1.6), 0.8, (math.pi / 2) * (-1 if k else 1),
                     walk=t * 8 + k, swing=1.0, mood='smile', **rperson(np.random.default_rng(60 + k)))
            vc.dog(sc, (-1.6, 0.12, -1.6), 0.6, 0.5, fur='#d9b27c', t=t)
            return (sc,) + cam((0.6, 2.2, -6.0), (0.3, 1.7, 0.2), t, dur, 0.16, 0.005, 50)
        if i == 15 and part == 1:           # midnight: Mrs. Pell's shadow on her porch, scrolling, smug
            pell_house(sc, t, night=True, curtains=False)
            a = shadow(sc, (0.2, 0.4, 0.9), 0.92, 0.1, mood='smug', arm=0.1, arm2=1.0, hold=0.85, look=(0, -0.4), hat='bun', glasses=True)
            h = a['hand1']; phone(sc, (h[0], h[1] + 0.12, h[2] - 0.1), 0.0, 1.4, 0.9)
            glow(sc, (h[0], h[1] + 0.2, h[2] - 0.2), 0.3, (0.6, 0.9, 1.0), 0.25)
            skates(sc, (-1.25, 1.78, 2.22), 1.1, 0.0, hang=True)
            label(sc, (0.2, 3.0, 0.9), 'followed ruby', 0.15, kind='bubble')
            return (sc,) + cam((0.5, 1.9, -3.4), (0.2, 1.5, 0.9), t, dur, 0.2, 0.003, 46)
        raise ValueError((i, part))
    return b


STICKERS = {  # (line, part): [(text, x, y, t0, t1, rgb, size, angle)]
    (0, 1): [('CLOCKED OUT', 0.5, 0.2, 0.15, 9, (0.6, 0.7, 1.0), 110, -0.06)],
    (3, 0): [('11 FOLLOWERS', 0.5, 0.2, WT[3][3][1], 9, (1.0, 0.55, 0.85), 110, 0.06)],
    (3, 1): [('x4', 0.72, 0.3, 0.3, 9, (1.0, 0.85, 0.3), 170, 0.12)],
    (7, 1): [('2,000,000 VIEWS', 0.5, 0.22, 0.05, 9, (0.3, 0.95, 0.5), 96, -0.05)],
    (9, 1): [('NO SHADOW', 0.5, 0.2, 0.3, 9, (0.75, 0.8, 1.0), 120, 0.05)],
    (11, 1): [('-1000 AURA', 0.5, 0.22, 0.2, 9, (1.0, 0.3, 0.3), 120, -0.08)],
    (15, 1): [('12', 0.74, 0.28, 0.3, 9, (1.0, 0.55, 0.85), 220, 0.12)],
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
        a = music(total, sum(D[:13]) + shot_off(13, 1), spooky_at=sum(D[:5])) * 0.9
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
